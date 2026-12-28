import AppKit

/// Clip ▸ Auto Zoom… (road map "creator-jobs" CU7, spec §11 CU-76): zooms planned from the
/// selected clips' cursor files — Zoom, Arrive before the click, Stay after the last activity,
/// Follow the cursor while zoomed, Zoom on typing, Replace existing zooms, and Motion blur
/// (CU11b, spec §11 CU-118 (d): the zoomed clips given the owner's 50 % shutter) — applied as
/// one undo step "Auto Zoom". `auto_zoom` (`AgentServer+AutoZoom.swift`) plans through the same
/// `AutoZoom.plan`.
///
/// The sheet opens with the remembered values (`AutoZoomSettings.remembered`), reads the files
/// off the main thread ("Reading cursor files…", Zoom disabled), then plans on main at every
/// control change and says what it would do, or the refusal. Zoom applies the plan, then writes
/// only the keys whose value changed. Zoom on typing is on, and enabled, only when a file has
/// typing stretches, and is never remembered. An edit made under the sheet plans again (spec §11
/// #832 (g)).
///
/// **The dev accept** (`-RCDevAutoZoomAccept YES`, dev tools only): the sheet presses Zoom once
/// its first plan exists, with its controls as set (AU-128's precedent).
final class AutoZoomSheetController: NSViewController, NSTextFieldDelegate {
    /// The dev-only launch default that presses Zoom.
    static let devAcceptKey = "RCDevAutoZoomAccept"

    private weak var document: ProjectDocument?
    private let clipIDs: [UInt32]
    private let opened: AutoZoomSettings
    /// The files `tracks` was, or is being, read from; nil until the sheet is up.
    private var files: [UInt32: URL]?
    private var tracks: [UInt32: ReelCursor]?
    private var plan: AutoZoomPlan?
    private var accepted = false
    private var finished = false

    private let zoomField = SheetNumberField()
    private let leadField = SheetNumberField()
    private let stayField = SheetNumberField()
    private let followBox = NSButton(
        checkboxWithTitle: "Follow the cursor while zoomed", target: nil, action: nil)
    private let typingBox = NSButton(
        checkboxWithTitle: "Zoom on typing", target: nil, action: nil)
    private let replaceBox = NSButton(
        checkboxWithTitle: "Replace existing zooms", target: nil, action: nil)
    private let motionBlurBox = NSButton(
        checkboxWithTitle: "Motion blur", target: nil, action: nil)
    private let summaryLabel = NSTextField(wrappingLabelWithString: "")
    private var zoomButton: NSButton?

    init(document: ProjectDocument, clips: [UInt32]) {
        self.document = document
        self.clipIDs = clips
        self.opened = AutoZoomSettings.remembered(.standard)
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("AutoZoomSheetController does not support NSCoder")
    }

    // MARK: - View

    override func loadView() {
        for (field, range, value, units) in [
            (zoomField, AutoZoomSettings.zoomRange, opened.zoom, ["×", "x"]),
            (leadField, AutoZoomSettings.leadRange, opened.lead, ["s"]),
            (stayField, AutoZoomSettings.stayRange, opened.stay, ["s"]),
        ] {
            field.configure(
                range: range, decimals: 2, value: value, units: units, delegate: self)
        }
        for (box, on) in [
            (followBox, opened.follow), (typingBox, false), (replaceBox, opened.replace),
            (motionBlurBox, opened.motionBlur > 0),
        ] {
            box.state = on ? .on : .off
            box.font = DS.sans(13)
            box.target = self
            box.action = #selector(controlChanged(_:))
        }
        typingBox.isEnabled = false
        summaryLabel.font = DS.sans(12)
        summaryLabel.textColor = DS.textMuted
        summaryLabel.preferredMaxLayoutWidth = sheetWidth - sheetInset * 2
        summaryLabel.stringValue = "Reading cursor files…"
        summaryLabel.setAccessibilityIdentifier("autozoom.summary")

        let grid = makeSheetGrid([
            [fieldLabel("Zoom:"), sheetRow([zoomField, fieldLabel("×")])],
            [fieldLabel("Arrive:"), sheetRow([leadField, fieldLabel("s before the click")])],
            [fieldLabel("Stay:"), sheetRow([stayField, fieldLabel("s after the last activity")])],
            [NSGridCell.emptyContentView, followBox],
            [NSGridCell.emptyContentView, typingBox],
            [NSGridCell.emptyContentView, replaceBox],
            [NSGridCell.emptyContentView, motionBlurBox],
        ])
        let cancel = sheetCancelButton(target: self, action: #selector(cancelClicked(_:)))
        let zoom = StickerButton(
            title: "Zoom", style: .primary, target: self, action: #selector(zoomClicked(_:)))
        zoom.isEnabled = false
        zoomButton = zoom
        view = makeSheetView(
            title: "Auto Zoom",
            hint: "Zooms in where the recording's clicks and typing are, and back out after. "
                + "Each zoom is an ordinary action. One undo step.",
            content: sheetColumn([grid, summaryLabel]),
            buttonRow: makeButtonRow(cancel: cancel, apply: zoom))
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
            plan = nil
            zoomButton?.isEnabled = false
            summaryLabel.stringValue = error.localizedDescription
            return
        }
        if now == files {
            replan()
            return
        }
        files = now
        tracks = nil
        plan = nil
        zoomButton?.isEnabled = false
        summaryLabel.stringValue = "Reading cursor files…"
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            let read = Result { try AutoZoom.readTracks(now) }
            DispatchQueue.main.async {
                guard let self, self.files == now else { return }
                self.didRead(read)
            }
        }
    }

    private func didRead(_ read: Result<[UInt32: ReelCursor], Error>) {
        switch read {
        case .failure(let error):
            summaryLabel.stringValue = error.localizedDescription
        case .success(let tracks):
            self.tracks = tracks
            let typing = AutoZoom.hasTyping(tracks)
            if typing != typingBox.isEnabled { typingBox.state = typing ? .on : .off }
            typingBox.isEnabled = typing
            replan()
            #if FRAMEJOB_DEV_TOOLS
            if plan != nil, !accepted, UserDefaults.standard.bool(forKey: Self.devAcceptKey) {
                accepted = true
                DispatchQueue.main.async { [weak self] in self?.zoomClicked(nil) }
            }
            #endif
        }
    }

    // MARK: - Values

    /// What the controls say, each number inside its range.
    private var settings: AutoZoomSettings {
        var s = AutoZoomSettings()
        s.zoom = zoomField.value
        s.lead = leadField.value
        s.stay = stayField.value
        s.follow = followBox.state == .on
        s.typing = typingBox.isEnabled && typingBox.state == .on
        s.replace = replaceBox.state == .on
        s.motionBlur = motionBlurBox.state == .on ? AutoZoomSettings.motionBlurShutter : 0
        return s
    }

    /// Plans again on main and says what Zoom would do.
    private func replan() {
        guard let document, let tracks else { return }
        let snapshot = document.editedProject.snapshot
        let clips = clipIDs.compactMap { snapshot.clip($0) }
        do {
            let plan = try AutoZoom.plan(
                clips, tracks: tracks, project: document.editedProject, settings: settings,
                from: nil, to: nil)
            self.plan = plan
            summaryLabel.stringValue = Self.summary(plan)
            zoomButton?.isEnabled = true
        } catch {
            plan = nil
            summaryLabel.stringValue = error.localizedDescription
            zoomButton?.isEnabled = false
        }
    }

    /// "N zooms in V visits", and the drops.
    static func summary(_ plan: AutoZoomPlan) -> String {
        let zooms = plan.added == 1 ? "1 zoom" : "\(plan.added) zooms"
        let visits = plan.visits == 1 ? "1 visit" : "\(plan.visits) visits"
        var text = "\(zooms) in \(visits)."
        if plan.dropped > 0 {
            text += " \(plan.dropped) dropped where an action is already set."
        }
        return text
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

    @objc private func zoomClicked(_ sender: Any?) {
        guard endSheetFieldEditing() else { return }
        replan()
        guard let document, let plan else { return }
        let settings = self.settings
        finished = true
        dismiss(self)
        if !plan.ops.isEmpty {
            document.applyEdit(AutoZoom.actionName, plan.ops)
        }
        settings.remember(changedFrom: opened, in: .standard)
    }
}
