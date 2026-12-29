import AppKit

/// Clip ▸ Remove Filler Words… — road map "cut-by-transcript" CT-3 (spec §11
/// TR-4, TR-7, TR-10): `detect_fillers`' answer as a count, the same spans
/// washed onto the timeline behind the sheet, and one `ripple_delete_ranges`
/// op when Remove is pressed.
///
/// **`SilenceSheetController`'s shape, without its controls.** TR-9 has no
/// threshold, padding or length to tune, so there is nothing to change and
/// `refresh()` runs only when the input does: at open, after a Transcribe run
/// lands a filler transcript, and when the project changes under the sheet,
/// which an agent can do (spec §11 #748), as Remove Silences does.
///
/// **The media with no filler transcript** (TR-7: the fillers come only from
/// an AssemblyAI transcript that asked for them) get a section of their own:
/// the cloud-only note, where the audio goes (R6-2), and one row per media
/// with its estimate and a Transcribe button
/// (`FillerSheetController+Transcribe.swift`). A run is one media's paid
/// upload, so Remove is disabled while it goes: Return cannot cut, and Cancel
/// is the only default-key path left, which stops the run.
final class FillerSheetController: NSViewController {
    /// Weak, like every sheet's back-reference: the document must be free to
    /// close even with a dialog mid-air.
    weak var document: ProjectDocument?
    /// Weak too. The candidate wash is the sheet's own view state, so the
    /// sheet sets it and the sheet clears it.
    weak var timeline: TimelineView?

    /// Everything a detection reads, taken off the document at open and again
    /// when a Transcribe run lands or the project changes.
    var input: FillerDetector.Input
    /// The clips the sheet was opened over, nil for every clip: an edit under
    /// the sheet never widens what one Return would cut.
    private let chosen: [UInt32]?
    /// Where the transcript cache lives; nil for a document that has none. The
    /// document's present folder, which an agent's first save moves.
    var cacheDirectory: URL? { openedCache.map { document?.cacheDirectory ?? $0 } }
    private let openedCache: URL?
    /// Where the AssemblyAI key, the region and the endpoint come from —
    /// `TranscribeSheetController`'s injection points, for the probe.
    let store: any SecretStore
    let defaults: UserDefaults
    let environment: [String: String]

    /// What the sheet currently describes. Remove sends exactly these spans,
    /// so the readout and the edit cannot disagree.
    private(set) var outcome: FillerDetector.Outcome
    /// The media a Transcribe run is going for, or nil when none is.
    private(set) var runningMedia: UInt32?
    /// What its row last said, for the row built again under it.
    var runningText = ""
    /// What the last run had to say, shown in the note until the next run.
    private var runSaid: String?
    /// Why the last run's media still has no words here, shown while it has none.
    private var unread: (media: UInt32, removed: Bool, why: String)?
    /// Why the last press started no run, shown until the next run.
    var lastError: String?
    /// The run in flight, held for its whole life: `CloudTranscriber.run`
    /// hops onto its own queue under `[weak self]`, and a transcriber nobody
    /// retains never completes.
    var cloud: CloudTranscriber?
    /// The running run's Stop.
    var token: Transcriber.CancelToken?
    /// Set by Remove and whenever the sheet leaves the screen, so neither the
    /// sheet's own cut nor a run that answers meanwhile can put the wash back.
    var tornDown = false

    let summaryLabel = NSTextField(labelWithString: "")
    let noteLabel = NSTextField(wrappingLabelWithString: "")
    /// The TR-7 section's second line: R6-2's where, which region, and the
    /// deletion, set before any Transcribe button can be enabled.
    let hintLabel = NSTextField(wrappingLabelWithString: "")
    let cloudNoteLabel = NSTextField(wrappingLabelWithString: FillerSheetController.cloudOnlyNote)
    /// The TR-7 section: the note, the hint and the rows; hidden when every
    /// media in scope already has a filler transcript.
    let transcribeSection = NSStackView()
    let rowsStack = NSStackView()
    /// Set in `loadView`; the only implicitly-unwrapped optional here.
    private(set) var applyButton: NSButton!
    /// One per `outcome.needsTranscript`, in order.
    var mediaRows: [MediaRow] = []
    /// The rows' media a press could run: a cache directory and at least one
    /// clip that plays it from its file.
    var runnable: Set<UInt32> = []

    struct MediaRow {
        let media: UInt32
        let name: NSTextField
        let estimate: NSTextField
        let button: NSButton
    }

    /// TR-7's sentence.
    static let cloudOnlyNote =
        "Filler words are found only in an AssemblyAI transcript made with filler words — "
        + "transcription on this Mac does not report them. These files have none yet:"

    /// Generate Captions…' AssemblyAI sentence with "Transcribe" for
    /// "Generate" (R6-2, kept by TR-10).
    static func uploadHint(region: AssemblyAIConfiguration.Region) -> String {
        "The audio of these files is uploaded to AssemblyAI (\(region.displayName)), "
            + "transcribed with Universal-3.5 Pro, and deleted from AssemblyAI once the "
            + "words have been read back. Nothing is uploaded until Transcribe is pressed."
    }

    init(
        document: ProjectDocument, timeline: TimelineView?, input: FillerDetector.Input,
        cacheDirectory: URL?, store: any SecretStore = AssemblyAIConfiguration.store(),
        defaults: UserDefaults = .standard,
        environment: [String: String] = ProcessInfo.processInfo.environment
    ) {
        self.document = document
        self.timeline = timeline
        self.input = input
        self.openedCache = cacheDirectory
        self.chosen = input.scope == .selected ? document.selection.sorted() : nil
        self.store = store
        self.defaults = defaults
        self.environment = environment
        self.outcome = FillerDetector.detect(input)
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("FillerSheetController does not support NSCoder")
    }

    // MARK: - View

    override func loadView() {
        let width = sheetWidth - sheetInset * 2
        summaryLabel.font = DS.mono(11)
        summaryLabel.textColor = DS.textMuted
        noteLabel.font = DS.sans(11)
        noteLabel.textColor = DS.textFaint
        noteLabel.preferredMaxLayoutWidth = width
        cloudNoteLabel.font = DS.sans(12)
        cloudNoteLabel.textColor = DS.textStrong
        cloudNoteLabel.preferredMaxLayoutWidth = width
        hintLabel.font = DS.sans(11)
        hintLabel.textColor = DS.textMuted
        hintLabel.preferredMaxLayoutWidth = width
        // R6-2 before any button: the sentence is set here, ahead of the
        // first `rebuildRows`, so no Transcribe can be enabled without it.
        hintLabel.stringValue = Self.uploadHint(
            region: AssemblyAIConfiguration.region(defaults: defaults))

        rowsStack.orientation = .vertical
        rowsStack.alignment = .leading
        rowsStack.spacing = 8
        // As wide as its rows (`rebuildRows`), not stretched to the section.
        rowsStack.setHuggingPriority(.defaultHigh, for: .horizontal)
        transcribeSection.orientation = .vertical
        transcribeSection.alignment = .leading
        transcribeSection.spacing = 8
        for view in [cloudNoteLabel, hintLabel, rowsStack] as [NSView] {
            transcribeSection.addArrangedSubview(view)
        }

        let content = sheetColumn([summaryLabel, noteLabel, transcribeSection])

        let cancelButton = sheetCancelButton(target: self, action: #selector(cancelClicked(_:)))
        applyButton = StickerButton(
            title: "Remove", style: .primary, target: self, action: #selector(applyClicked(_:)))
        view = makeSheetView(
            title: "Remove Filler Words",
            hint: "Each run of filler words — um, uh, er and the rest — is cut and the timeline "
                + "closes over it, as one edit. A cut is widened to the 32 ms speech grid so "
                + "the whole filler goes, but never into the words beside it, and its edges "
                + "snap inward to the frame grid. A filler that would cut into another clip's "
                + "word, a nest, or an overlap between two clips on one track or the area around "
                + "it is left in.",
            content: content,
            buttonRow: makeButtonRow(
                cancel: cancelButton, apply: applyButton,
                leading: [sheetFootnote("markers keep their place")]))
        // A key saved or removed in Settings while this sheet is up reaches
        // its rows at once (spec §11 CJ-10).
        ModelKeys.observe(self, selector: #selector(modelKeysChanged(_:)))
        NotificationCenter.default.addObserver(
            self, selector: #selector(projectChanged(_:)), name: .projectDocumentDidChange,
            object: document)
        rebuildRows()
        refresh()
    }

    /// An agent's edit, undo or change of nest under the sheet: the fillers
    /// are found again, on the timeline that is there now (spec §11 #748).
    @objc private func projectChanged(_ note: Notification) {
        guard !tornDown else { return }
        reread()
        rebuildRows()
        refresh()
    }

    /// The document as it is now, over the scope the sheet was opened with.
    private func reread() {
        guard let document = document else { return }
        input = FillerDetector.read(from: document, clips: chosen, everything: chosen == nil)
    }

    /// A key or the region changed in Settings: the hint names the region,
    /// and the rows and the note follow the key.
    @objc func modelKeysChanged(_ note: Notification) {
        hintLabel.stringValue = Self.uploadHint(
            region: AssemblyAIConfiguration.region(defaults: defaults))
        refresh()
    }

    // MARK: - Detection

    /// Re-detect and republish everything that follows from it: the readout,
    /// the rows' buttons, the note, the Remove button and the timeline's wash.
    func refresh() {
        outcome = FillerDetector.detect(input)
        summaryLabel.stringValue = summaryText()
        refreshRows()
        let note = noteText()
        noteLabel.stringValue = note
        noteLabel.isHidden = note.isEmpty
        applyButton?.isEnabled = !outcome.spans.isEmpty && runningMedia == nil
        timeline?.candidateSpans = tornDown ? [] : outcome.spans
    }

    /// "3 cuts · removes 00:00:01:12", in the app's one spelling of a time.
    private func summaryText() -> String {
        guard !outcome.spans.isEmpty else { return "No cuts" }
        let cuts = outcome.spans.count == 1 ? "1 cut" : "\(outcome.spans.count) cuts"
        return cuts + " · removes " + ReelTime.format(
            outcome.removed, fps: input.fps, frames: input.timecodeFrames)
    }

    /// The second line, joined: what the count alone would hide.
    private func noteText() -> String {
        var notes: [String] = []
        if outcome.scope == .selected {
            notes.append("Only the selected clips are read.")
        }
        let dropped = outcome.dropped.count
        if dropped > 0 {
            notes.append(
                (dropped == 1 ? "1 filler is" : "\(dropped) fillers are")
                    + " left in: too short to cut, or cutting would reach another clip's word, "
                    + "a nest, or an overlap between two clips on one track or the area around "
                    + "it.")
        }
        let locked = outcome.locked.count
        if locked > 0 {
            notes.append(
                (locked == 1 ? "1 clip is" : "\(locked) clips are")
                    + " on a locked track, which the cut neither cuts nor moves, so "
                    + (locked == 1 ? "its" : "their") + " fillers were not read.")
        }
        if outcome.clips.isEmpty, outcome.needsTranscript.isEmpty, outcome.locked.isEmpty,
            input.missing.isEmpty
        {
            notes.append("Nothing in scope plays speech from a media file, so nothing was read.")
        }
        if let note = missingNote() { notes.append(note) }
        notes.append(contentsOf: transcribeNotes())
        if let runSaid { notes.append(runSaid) }
        if let unread {
            let gone = document?.editedProject.snapshot.media(unread.media) == nil
            if unread.removed ? gone : input.needsTranscript.contains(unread.media) {
                notes.append(unread.why)
            }
        }
        if let lastError { notes.append(lastError) }
        return notes.joined(separator: " ")
    }

    // MARK: - A Transcribe run's two ends

    /// A run has started for `media`: Remove goes off and its row reads Stop.
    func runStarted(media: UInt32) {
        runningMedia = media
        runningText = "Starting…"
        runSaid = nil
        unread = nil
        lastError = nil
        rebuildRows()
        refresh()
    }

    /// A run has ended: the input is read again, so a media that now has a
    /// filler transcript leaves the list and its fillers are counted. The note
    /// gets the error, the lines Generate Captions' card has for `report`, and
    /// why a media whose transcript was fetched has no words here (spec §11 #788).
    func runEnded(
        error: (any Error)?, report: CloudTranscriber.Report = CloudTranscriber.Report(),
        carried: Bool
    ) {
        let media = runningMedia
        var names = (cloud?.media ?? [:]).mapValues(\.name)
        runningMedia = nil
        cloud = nil
        token = nil
        reread()
        for entry in document?.editedProject.snapshot.media ?? [] { names[entry.id] = entry.name }
        let failed = media.map { FillerTranscription.failure(error, media: $0, report: report) } ?? error
        // A run held back by an owed delete failed for what the report says better.
        let held = media.map(report.held.contains) ?? false
        var told = failed
        if held, case .failed? = failed as? Transcriber.TranscribeError { told = nil }
        var said = [told?.localizedDescription].compactMap { $0 }
            + TranscribeSheetController.cloudReportLines(report, names: names, detected: false)
        if failed == nil, let media {
            let name = names[media].map { "“\($0)”" } ?? "media \(media)"
            if let why = FillerTranscription.unread(
                media, name: name, report: report, carried: carried)
            {
                if document?.editedProject.snapshot.media(media) == nil {
                    unread = (media, true, FillerTranscription.removed(name))
                } else if carried {
                    unread = (media, false, why)
                } else if !hasFillers(media) {
                    said.append(why)
                }
            }
        }
        runSaid = said.isEmpty ? nil : said.joined(separator: "\n")
        lastError = nil
        rebuildRows()
        refresh()
    }

    /// Whether the folder the document reads now has the media's fillers.
    private func hasFillers(_ media: UInt32) -> Bool {
        guard let document, let cache = cacheDirectory, let url = document.mediaURLs()[media],
            let record = document.editedProject.snapshot.media(media)
        else { return false }
        return FillerDetector.fillersFile(for: record, url: url, in: cache) != nil
    }

    // MARK: - Commit

    @objc private func cancelClicked(_ sender: Any?) {
        dismiss(self)
    }

    /// ONE `ripple_delete_ranges` for however many spans — one op, one undo
    /// step. The button is disabled when there is nothing to cut and while a
    /// run goes, and AppKit skips a disabled button for Return, so the guard
    /// below should be unreachable.
    @objc private func applyClicked(_ sender: Any?) {
        guard endSheetFieldEditing() else { return }
        let (document, spans, running) = (self.document, outcome.spans, runningMedia != nil)
        tornDown = true
        dismiss(self)
        guard let document = document, !spans.isEmpty, !running else { return }
        document.applyEdit(
            "Remove Filler Words",
            [.rippleDeleteRanges(ranges: spans.map { (from: $0.start, to: $0.end) })])
    }

    /// Back on screen after a hide or a minimize: the project may have changed,
    /// or a run ended, meanwhile (spec §11 #748).
    override func viewDidAppear() {
        super.viewDidAppear()
        guard tornDown else { return }
        tornDown = false
        reread()
        rebuildRows()
        refresh()
    }

    /// The one teardown point, for Remove, Cancel, Escape and a window
    /// closing under the sheet alike: the wash comes off — it is not part of
    /// `TimelineView.update(...)` — and a run still going is stopped. A hide
    /// and a minimize send this too, and AppKit tells them apart only a turn
    /// later: the sheet is still on its window, and its paid run goes on.
    override func viewDidDisappear() {
        super.viewDidDisappear()
        tornDown = true
        timeline?.candidateSpans = []
        guard let token else { return }
        DispatchQueue.main.async {
            let open = self.document.map { !$0.windowControllers.isEmpty } ?? false
            if !open || self.view.window?.sheetParent == nil { token.cancel() }
        }
    }
}

// MARK: - The menu command

/// The command half, at the foot of the file that owns the feature —
/// `SilenceSheetController.swift`'s precedent.
extension EditorViewController {

    /// Clip ▸ Remove Filler Words… — the body of the frozen file's one-line
    /// `@objc func removeFillerWords(_:)` forward. It beeps with no clip that
    /// plays sound from a media file, the validator's own question.
    func removeFillerWordsCommand() {
        guard let document = document, view.window?.attachedSheet == nil,
            Transcriber.hasTranscribableClip(in: document.editedProject.snapshot)
        else {
            NSSound.beep()
            return
        }
        let input = FillerDetector.read(from: document, clips: nil)
        // The wash is read while the sheet is up, and a running playhead
        // repaints over it several times a second.
        playback.pause()
        let sheet = FillerSheetController(
            document: document, timeline: timeline, input: input,
            cacheDirectory: document.cacheDirectory)
        presentAsSheet(sheet)
    }

    /// The half of `validateUserInterfaceItem` this file owns. nil means "not
    /// mine" and leaves the other answers alone. Keyed (spec §11 CJ-12): off,
    /// with the AssemblyAI sentence and the title suffix, only when no key is
    /// present and no media in scope has a current filler transcript.
    func validateFillerAction(_ action: Selector, item: NSMenuItem?) -> Bool? {
        guard action == #selector(EditorViewController.removeFillerWords(_:)) else { return nil }
        guard let document = document else { return false }
        let playable = Transcriber.hasTranscribableClip(in: document.editedProject.snapshot)
        let missing: ModelKey? =
            playable && !ModelKeys.present(.assemblyAI)
                && !FillerTranscriptPresence.any(in: document) ? .assemblyAI : nil
        return ModelKeys.mark(item, missing: missing, enabled: playable && missing == nil)
    }
}

/// Whether any media in Remove Filler Words' scope has a current filler
/// transcript (spec §11 CJ-12) — the menu validator's question, asked every
/// time a menu opens. One entry, kept while the edited project's handle, the
/// selection, the cache directory and `<cache>/transcripts/`'s modification
/// date are the ones it was answered for: the transcript cache posts nothing,
/// and a transcript written or removed renames an entry in that folder.
enum FillerTranscriptPresence {
    private struct Key {
        let project: ReelProject
        let selection: Set<UInt32>
        let cache: URL?
        let stamp: Date?
    }

    private static var memo: (key: Key, answer: Bool)?

    static func any(in document: ProjectDocument) -> Bool {
        let cache = document.cacheDirectory
        let folder = cache?.appendingPathComponent(MediaImporter.transcriptsKind, isDirectory: true)
        let stamp = folder.flatMap {
            try? $0.resourceValues(forKeys: [.contentModificationDateKey]).contentModificationDate
        }
        let key = Key(
            project: document.editedProject, selection: document.selection, cache: cache,
            stamp: stamp)
        if let memo, memo.key.project === key.project, memo.key.selection == key.selection,
            memo.key.cache == key.cache, memo.key.stamp == key.stamp
        {
            return memo.answer
        }
        let answer = !FillerDetector.read(from: document, clips: nil).clips.isEmpty
        memo = (key, answer)
        return answer
    }
}
