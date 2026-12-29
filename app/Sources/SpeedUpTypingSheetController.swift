import AppKit

/// Clip ▸ Speed Up Typing… (road map "creator-jobs" CU9b, spec §11 CU-93): each typing stretch
/// of the selected clips' cursor files with no speech and no shortcut played at Rate, 0.3 s at
/// ×1 kept at each end, as one undo step "Speed Up Typing". `speed_up_typing`
/// (`AgentServer+SpeedUpTyping.swift`) resolves through the same `SpeedUpTyping.resolve`.
///
/// The sheet opens with the remembered values (`SpeedUpTypingSettings.remembered`), reads the
/// files off the main thread ("Reading cursor files…", Apply disabled), then plans on main at
/// every control change and says what Apply would do, or why it would change nothing, or the
/// refusal; an edit made under the sheet plans again (spec §11 #832 (g)). A media with sound under a stretch whose speech has not been detected yet makes the
/// sheet WAIT: it starts the pass once (`ProjectDocument.generateCaches()`, idempotent), plans
/// again on each `speech` cache landing, and gives up after `SpeedUpTyping.waitLimit`. Apply
/// commits the speech ops and the `retime_range` ops through `SpeedAudioDrop.commit` — its
/// question's Cancel leaves the sheet up — and only then writes the keys that changed.
///
/// **The dev accept** (`-RCDevSpeedUpTypingAccept YES`, dev tools only): the sheet presses Apply
/// once its first plan with ops exists, with its controls as set (AU-128's precedent).
final class SpeedUpTypingSheetController: NSViewController, NSTextFieldDelegate {
    /// The dev-only launch default that presses Apply.
    static let devAcceptKey = "RCDevSpeedUpTypingAccept"

    private weak var document: ProjectDocument?
    private let clipIDs: [UInt32]
    private let opened: SpeedUpTypingSettings
    /// The files `tracks` was, or is being, read from; nil until the sheet is up.
    private var files: [UInt32: URL]?
    private var tracks: [UInt32: ReelCursor]?
    private var planned: (speechOps: [ReelOp], plan: SpeedUpTypingPlan)?
    private var waitStarted: Date?
    private var passStarted = false
    private var giveUpTimer: Timer?
    private var accepted = false
    private var finished = false

    private let rateField = SheetNumberField()
    private let shortestField = SheetNumberField()
    private let pitchBox = NSButton(checkboxWithTitle: "Keep pitch", target: nil, action: nil)
    private let summaryLabel = NSTextField(wrappingLabelWithString: "")
    private var applyButton: NSButton?

    init(document: ProjectDocument, clips: [UInt32]) {
        self.document = document
        self.clipIDs = clips
        self.opened = SpeedUpTypingSettings.remembered(.standard)
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("SpeedUpTypingSheetController does not support NSCoder")
    }

    deinit {
        giveUpTimer?.invalidate()
        NotificationCenter.default.removeObserver(self)
    }

    // MARK: - View

    override func loadView() {
        rateField.configure(
            range: SpeedUpTypingSettings.rateRange, decimals: 2, value: opened.rate,
            units: ["×", "x"], delegate: self)
        shortestField.configure(
            range: SpeedUpTypingSettings.shortestRange, decimals: 2, value: opened.shortest,
            units: ["s"], delegate: self)
        pitchBox.state = opened.keepPitch ? .on : .off
        pitchBox.font = DS.sans(13)
        pitchBox.target = self
        pitchBox.action = #selector(controlChanged(_:))
        summaryLabel.font = DS.sans(12)
        summaryLabel.textColor = DS.textMuted
        summaryLabel.preferredMaxLayoutWidth = sheetWidth - sheetInset * 2
        summaryLabel.stringValue = "Reading cursor files…"
        summaryLabel.setAccessibilityIdentifier("speeduptyping.summary")

        let grid = makeSheetGrid([
            [fieldLabel("Rate:"), sheetRow([rateField, fieldLabel("×")])],
            [fieldLabel("Shortest stretch:"), sheetRow([shortestField, fieldLabel("s")])],
            [NSGridCell.emptyContentView, pitchBox],
        ])
        let cancel = sheetCancelButton(target: self, action: #selector(cancelClicked(_:)))
        let apply = sheetApplyButton(target: self, action: #selector(applyClicked(_:)))
        apply.isEnabled = false
        applyButton = apply
        view = makeSheetView(
            title: "Speed Up Typing",
            hint: "Plays the recording's typing faster where nobody speaks and no shortcut is "
                + "shown, keeping 0.3 s at normal speed at each end. One undo step.",
            content: sheetColumn([grid, summaryLabel]),
            buttonRow: makeButtonRow(cancel: cancel, apply: apply))
        NotificationCenter.default.addObserver(
            self, selector: #selector(cacheChanged(_:)), name: .mediaCacheDidChange, object: nil)
        NotificationCenter.default.addObserver(
            self, selector: #selector(projectChanged(_:)), name: .projectDocumentDidChange,
            object: document)
    }

    override func viewDidAppear() {
        super.viewDidAppear()
        if files == nil { read() }
    }

    /// An edit under the sheet (spec §11 #832 (g)): planned again, on files read again when the
    /// clips have others now.
    @objc private func projectChanged(_ note: Notification) {
        guard !finished, files != nil else { return }
        read()
    }

    /// The clips' cursor files, off main unless they are the ones already read, then the plan.
    private func read() {
        guard let document else { return }
        let snapshot = document.editedProject.snapshot
        let clips = clipIDs.compactMap { snapshot.clip($0) }
        let now: [UInt32: URL]
        do {
            guard !clips.isEmpty else {
                throw AutoZoom.Refusal(message: ProjectDocument.sheetClipsGone)
            }
            now = try AutoZoom.cursorFiles(clips, in: snapshot)
        } catch {
            files = [:]
            tracks = nil
            planned = nil
            stopWaiting()
            applyButton?.isEnabled = false
            summaryLabel.stringValue = error.localizedDescription
            return
        }
        if now == files {
            replan()
            return
        }
        files = now
        tracks = nil
        planned = nil
        stopWaiting()
        applyButton?.isEnabled = false
        summaryLabel.stringValue = "Reading cursor files…"
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            let read = Result { try AutoZoom.readTracks(now) }
            DispatchQueue.main.async {
                guard let self, self.files == now else { return }
                self.didRead(read)
            }
        }
    }

    override func viewWillDisappear() {
        super.viewWillDisappear()
        giveUpTimer?.invalidate()
        giveUpTimer = nil
    }

    private func didRead(_ read: Result<[UInt32: ReelCursor], Error>) {
        switch read {
        case .failure(let error):
            summaryLabel.stringValue = error.localizedDescription
        case .success(let tracks):
            self.tracks = tracks
            replan()
        }
    }

    // MARK: - Values

    /// What the controls say, each number inside its range.
    private var settings: SpeedUpTypingSettings {
        var s = SpeedUpTypingSettings()
        s.rate = rateField.value
        s.shortest = shortestField.value
        s.keepPitch = pitchBox.state == .on
        return s
    }

    /// Plans again on main and says what Apply would do, or what the sheet waits for.
    private func replan() {
        guard let document, let tracks else { return }
        let snapshot = document.editedProject.snapshot
        let clips = clipIDs.compactMap { snapshot.clip($0) }
        let settings = self.settings
        do {
            switch try SpeedUpTyping.resolve(
                clips, tracks: tracks, project: document.editedProject,
                cacheDirectory: document.cacheDirectory, settings: settings, from: nil, to: nil)
            {
            case .planned(let speechOps, let plan):
                try document.tryEdit(speechOps + plan.ops)
                stopWaiting()
                planned = (speechOps, plan)
                summaryLabel.stringValue = SpeedUpTyping.summary(plan, settings: settings)
                applyButton?.isEnabled = !plan.ops.isEmpty
                #if FRAMEJOB_DEV_TOOLS
                if !plan.ops.isEmpty, !accepted,
                    UserDefaults.standard.bool(forKey: Self.devAcceptKey)
                {
                    accepted = true
                    DispatchQueue.main.async { [weak self] in self?.applyClicked(nil) }
                }
                #endif
            case .waiting(let names):
                planned = nil
                applyButton?.isEnabled = false
                wait(for: names, in: document)
            }
        } catch {
            stopWaiting()
            planned = nil
            summaryLabel.stringValue = error.localizedDescription
            applyButton?.isEnabled = false
        }
    }

    /// The wait for speech detection (CU-93): the pass started once per sheet, bounded at
    /// `SpeedUpTyping.waitLimit`, after which the sheet stops waiting.
    private func wait(for names: [String], in document: ProjectDocument) {
        let listed = names.joined(separator: ", ")
        if waitStarted == nil {
            waitStarted = Date()
            if !passStarted {
                passStarted = true
                document.generateCaches()
            }
            giveUpTimer = Timer.scheduledTimer(
                withTimeInterval: SpeedUpTyping.waitLimit, repeats: false
            ) { [weak self] _ in self?.replan() }
        }
        let elapsed = Date().timeIntervalSince(waitStarted ?? Date())
        if SpeedUpTyping.gaveUp(waitingFor: elapsed) {
            giveUpTimer?.invalidate()
            giveUpTimer = nil
            summaryLabel.stringValue = "Speech detection has not finished for \(listed). "
                + "Close this sheet and try again."
        } else {
            summaryLabel.stringValue = "Waiting for speech detection on \(listed)…"
        }
    }

    private func stopWaiting() {
        waitStarted = nil
        giveUpTimer?.invalidate()
        giveUpTimer = nil
    }

    /// A speech cache landed: plan again while waiting and not yet given up.
    @objc private func cacheChanged(_ note: Notification) {
        guard note.userInfo?[MediaImporter.cacheKindKey] as? String == MediaImporter.speechKind,
            let started = waitStarted,
            !SpeedUpTyping.gaveUp(waitingFor: Date().timeIntervalSince(started))
        else { return }
        replan()
    }

    // MARK: - Controls

    @objc private func controlChanged(_ sender: Any?) {
        replan()
    }

    func controlTextDidEndEditing(_ obj: Notification) {
        (obj.object as? SheetNumberField)?.settle()
        replan()
    }

    // MARK: - Commit

    @objc private func cancelClicked(_ sender: Any?) {
        finished = true
        dismiss(self)
    }

    @objc private func applyClicked(_ sender: Any?) {
        guard endSheetFieldEditing() else { return }
        replan()
        guard let document, let planned, !planned.plan.ops.isEmpty else { return }
        let (settings, opened) = (self.settings, self.opened)
        let ops = planned.speechOps + planned.plan.ops
        SpeedAudioDrop.commit(
            SpeedUpTyping.actionName, ops, to: document, asking: view.window,
            stands: { [weak self] in
                guard let self else { return true }
                let now = self.planned.map { $0.speechOps + $0.plan.ops } ?? []
                return now.map(\.json) == ops.map(\.json)
            },
            before: { [weak self] in
                self?.finished = true
                if let self { self.dismiss(self) }
                settings.remember(changedFrom: opened, in: .standard)
            })
    }
}
