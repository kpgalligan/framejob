import AppKit

/// Clip ▸ Speed…: the playback rate for the selected clips, whether pitch is
/// preserved, and the length that results (spec §6's `set_speed`).
///
/// Only `media` clips are offered. `set_speed` is an ERROR, not a refusal, on
/// any other source kind (§6), so a still or a text clip in the selection is
/// filtered out here rather than being sent and coming back as an alert —
/// `EditorViewController+Export.swift` refuses to open the sheet at all when
/// nothing in the selection qualifies.
///
/// **The duration readout is the CORE's answer, not a copy of it** (spec §11,
/// D4-6). It applies the sheet's own ops to the immutable handle and reads the
/// durations back: an edit is pure (§5.5), so asking costs a discarded handle
/// and needs no new export. A quotient in Swift could not say what `set_speed`
/// really writes — the duration is snapped to the nearest frame and then held
/// to what the FILE holds at the new rate (D4-3), and a clip slowed into its
/// neighbour is either APPLIED at its full new length, the neighbour gaining a
/// minted cross dissolve, or REFUSED by the overlap rule and left as it was.
/// `applying` runs past a refusal, so a mixed selection reads the applied
/// clips' new lengths beside the refused clips' old ones, which is exactly
/// what Apply will write.
///
/// The sheet follows the project (spec §11 #832 (e)): an agent can change a
/// selected clip under it, so the readout is worked out again at every change,
/// and a rate or a Preserve pitch nobody touched follows the clips' own.
final class SpeedSheetController: NSViewController, NSTextFieldDelegate {
    /// Weak, like every sheet's back-reference: the document must be free to
    /// close even with a dialog mid-air.
    private weak var document: ProjectDocument?
    /// Clip ids, not snapshots: a `ClipSnapshot` captured at open time would
    /// be a stale copy of a value the document replaces wholesale on every
    /// edit (the inspector rule, and the same reasoning applies here).
    private let opened: [UInt32]
    /// Those of `opened` that are still media clips here.
    private var clips: [UInt32] {
        guard let snapshot = document?.editedProject.snapshot else { return [] }
        return opened.filter { snapshot.clip($0)?.source.hasSourceBound == true }
    }

    /// The rate the selection has — 1 when the clips disagree — so
    /// "changed nothing" can be told from "set them all to what one of them
    /// already was".
    private var originalRate: Double = 1
    private var originalKeepPitch = true
    /// True when the selection did not agree on a rate. Then ×1 IS a change —
    /// it normalises them — even though it equals `originalRate`.
    private var ratesDiffer = false
    /// Whether the person has set the rate, or Preserve pitch, themselves.
    private var rateTouched = false
    private var pitchTouched = false
    private var finished = false

    private let rateField = SheetNumberField()
    private let presetPopup = NSPopUpButton(frame: .zero, pullsDown: true)
    private let pitchCheckbox = NSButton(
        checkboxWithTitle: "Preserve pitch", target: nil, action: nil)
    private let durationLabel = NSTextField(wrappingLabelWithString: "")

    /// §6 clamps the rate to the core's `ReelSpeed.limits`; the field pulls a
    /// typed number to the nearest of them rather than letting the core clamp
    /// it silently.
    static let rateRange = ReelSpeed.limits.range
    /// The rates the pull-down offers: the common editing rates, then ×10 and ×100
    /// for a long recording (spec §11 #190).
    static let presets: [Double] = [0.25, 0.5, 1, 1.5, 2, 4, 10, 100]

    init(document: ProjectDocument, clips: [UInt32]) {
        self.document = document
        self.opened = clips
        super.init(nibName: nil, bundle: nil)
        measure()
    }

    /// What the clips have now.
    private func measure() {
        // The EDITED project: this sheet is opened on the SELECTION, and with
        // a nest open the selection is the nest's clips (road map 2's phase
        // 9). At the top level it is `document.project` as before.
        guard let snapshot = document?.editedProject.snapshot else { return }
        let speeds = clips.compactMap { snapshot.clip($0)?.speed }
        let first = speeds.first ?? 1
        let uniform = speeds.allSatisfy { $0 == first } && first > 0
        ratesDiffer = !uniform
        originalRate = uniform ? first : 1
        originalKeepPitch =
            clips.compactMap { snapshot.clip($0)?.audioProps.keepPitch }.first ?? true
    }

    /// An edit under the sheet, or another nest (spec §11 #832 (e)).
    @objc private func projectChanged(_ note: Notification) {
        guard !finished, view.window != nil else { return }
        guard !clips.isEmpty else {
            durationLabel.stringValue = ""
            closeIfEmpty()
            return
        }
        let was = originalRate
        measure()
        if !rateTouched, originalRate != was { rateField.value = originalRate }
        if !pitchTouched { pitchCheckbox.state = originalKeepPitch ? .on : .off }
        syncReadout()
    }

    /// Asked again once the question on the sheet has been answered.
    private func closeIfEmpty() {
        if !finished, clips.isEmpty, isSheetFree { closeOvertakenSheet() }
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("SpeedSheetController does not support NSCoder")
    }

    // MARK: - View

    override func loadView() {
        SpeedRateControls.styleRateField(rateField, initial: originalRate, delegate: self)
        SpeedRateControls.fillPresets(
            presetPopup, target: self, action: #selector(presetChosen(_:)))

        pitchCheckbox.state = originalKeepPitch ? .on : .off
        pitchCheckbox.font = DS.sans(13)
        pitchCheckbox.target = self
        pitchCheckbox.action = #selector(pitchChanged(_:))

        durationLabel.font = DS.mono(11)
        durationLabel.textColor = DS.textMuted
        durationLabel.preferredMaxLayoutWidth = sheetWidth - sheetInset * 2

        let rateRow = SpeedRateControls.rateRow(field: rateField, presets: presetPopup)

        let grid = makeSheetGrid([
            [fieldLabel("Rate:"), rateRow],
            [NSGridCell.emptyContentView, pitchCheckbox],
        ])

        let content = sheetColumn([grid, durationLabel])

        let cancelButton = sheetCancelButton(target: self, action: #selector(cancelClicked(_:)))
        let applyButton = sheetApplyButton(target: self, action: #selector(applyClicked(_:)))
        view = makeSheetView(
            title: "Speed",
            hint: "Faster clips can leave gaps; slower clips can overlap. Later clips stay in "
                + "place. A clip an allowed overlap reaches gains a transition, named below. "
                + "If an overlap is not allowed, that clip stays unchanged; other selected "
                + "clips can still change.",
            content: content,
            buttonRow: makeButtonRow(
                cancel: cancelButton, apply: applyButton,
                leading: [SpeedRateControls.rangeFootnote()]))
        NotificationCenter.default.addObserver(
            self, selector: #selector(projectChanged(_:)), name: .projectDocumentDidChange,
            object: document)
        syncReadout()
    }

    static func title(for rate: Double) -> String {
        String(format: rate < 1 ? "%.2f×" : "%g×", rate)
    }

    // MARK: - Values

    /// The rate the controls describe, always inside §6's clamp: the clips' own
    /// rate to its last decimal until another is typed or picked (§11 #746).
    private var rate: Double {
        rateField.value
    }

    private var keepPitch: Bool { pitchCheckbox.state == .on }

    /// The ops Apply sends — one `set_speed` per clip, in the selection's own
    /// order — so what the readout asks about and what Apply writes are one
    /// list and cannot drift. `applyClicked` calls it.
    static func ops(for clips: [UInt32], rate: Double, keepPitch: Bool) -> [ReelOp] {
        clips.map { .setSpeed(clip: $0, rate: rate, keepPitch: keepPitch) }
    }

    /// A clip whose transition a trial makes play (#109), or makes longer or
    /// shorter (#184), and that transition's length after the trial.
    struct TransitionChange: Equatable {
        enum Change: Equatable { case gains, grows, shrinks }
        let clip: UInt32
        let kind: TransitionKind
        let change: Change
        /// The overlap with its predecessor after the trial.
        let duration: Ticks
    }

    /// The project once the sheet's ops have run — the ONE `applying` every
    /// line of the readout is read off. A refusal still answers the project
    /// with the refused clips as they were.
    static func trial(
        of clips: [UInt32], rate: Double, keepPitch: Bool, in project: ReelProject
    ) -> ProjectSnapshot {
        let ops = Self.ops(for: clips, rate: rate, keepPitch: keepPitch)
        return ((try? project.applying(ops)).project ?? project).snapshot
    }

    /// What the selection measures now, and what it measures once those ops
    /// have run — the two numbers the readout prints, both read off a project.
    ///
    /// `after` is summed from the handle the ops make, not from arithmetic
    /// here, which is the whole of the type doc's claim. A clip the core
    /// refused is absent from nothing — it is still in the applied snapshot,
    /// at the length it had — so a refusal reads as "no change" for that clip
    /// and the rest of the selection still counts.
    static func lengths(
        of clips: [UInt32], rate: Double, keepPitch: Bool, in project: ReelProject
    ) -> (before: Ticks, after: Ticks) {
        lengths(
            of: clips, before: project.snapshot,
            after: trial(of: clips, rate: rate, keepPitch: keepPitch, in: project))
    }

    static func lengths(
        of clips: [UInt32], before snapshot: ProjectSnapshot, after applied: ProjectSnapshot
    ) -> (before: Ticks, after: Ticks) {
        var before: Ticks = 0
        var after: Ticks = 0
        for id in clips {
            guard let clip = snapshot.clip(id), clip.speed > 0 else { continue }
            before += clip.duration
            after += applied.clip(id)?.duration ?? clip.duration
        }
        return (before, after)
    }

    /// Every clip, on a track holding one of `clips`, whose transition plays
    /// in `after` and either did not in `before` (`.gains` — a minted cross
    /// dissolve, or a transition set earlier that an overlap now reaches) or
    /// did at a smaller or larger overlap (`.grows`, `.shrinks`). A transition
    /// plays when the clip has one and overlaps its predecessor
    /// (`VideoPane.overlap(before:)`'s idiom). One that plays in both at the
    /// same overlap is absent. Ordered by start, then id.
    static func transitionChanges(
        of clips: [UInt32], before: ProjectSnapshot, after: ProjectSnapshot
    ) -> [TransitionChange] {
        func overlap(_ id: UInt32, in snapshot: ProjectSnapshot) -> Ticks {
            guard let clip = snapshot.clip(id) else { return 0 }
            let earlier = snapshot.clips(onTrack: clip.track).filter { $0.start < clip.start }
            guard let previous = earlier.last else { return 0 }
            return previous.end - clip.start
        }
        func effective(_ id: UInt32, in snapshot: ProjectSnapshot) -> Bool {
            snapshot.clip(id)?.transitionIn != nil && overlap(id, in: snapshot) > 0
        }
        let tracks = Set(clips.compactMap { before.clip($0)?.track })
        var changes: [(start: Ticks, change: TransitionChange)] = []
        for clip in after.clips where tracks.contains(clip.track) {
            let id = clip.id
            let had = effective(id, in: before)
            guard effective(id, in: after), let kind = clip.transitionIn?.kind else { continue }
            let now = overlap(id, in: after)
            let was = overlap(id, in: before)
            guard !had || now != was else { continue }
            let change: TransitionChange.Change = !had ? .gains : now > was ? .grows : .shrinks
            changes.append(
                (clip.start, TransitionChange(clip: id, kind: kind, change: change, duration: now)))
        }
        return changes.sorted { ($0.start, $0.change.clip) < ($1.start, $1.change.clip) }
            .map(\.change)
    }

    /// "clip 7 gains a 0.67 s cross dissolve", "clip 7's cross dissolve grows
    /// to 1.50 s", "clip 7's cross dissolve shrinks to 0.67 s".
    static func changeLine(_ change: TransitionChange) -> String {
        let seconds = String(format: "%.2f", ReelTime.seconds(change.duration))
        let kind = change.kind.displayName.lowercased()
        switch change.change {
        case .gains: return "clip \(change.clip) gains a \(seconds) s \(kind)"
        case .grows: return "clip \(change.clip)'s \(kind) grows to \(seconds) s"
        case .shrinks: return "clip \(change.clip)'s \(kind) shrinks to \(seconds) s"
        }
    }

    /// The readout's last line when a selected clip ramps its speed: Apply
    /// sets the base rate and scales the ramp with it (rule L, spec §11
    /// SR-19 (a), SR-21 (f)).
    static let rampLine =
        "Each speed ramp keeps its shape: the rates it names scale with the base rate."

    /// "3 clips · 00:00:12:00 → 00:00:06:00", then one `changeLine` per clip
    /// whose transition the trial makes play, grow or shrink — every line
    /// read off one trial handle — then `rampLine` when a selected clip is
    /// ramped (the core's `sourceMap`).
    static func readout(
        of clips: [UInt32], rate: Double, keepPitch: Bool, in project: ReelProject
    ) -> String {
        let before = project.snapshot
        let after = trial(of: clips, rate: rate, keepPitch: keepPitch, in: project)
        let (from, to) = lengths(of: clips, before: before, after: after)
        let fps = before.canvas.fps
        let frames = before.canvas.timecodeFrames
        let count = clips.count == 1 ? "1 clip" : "\(clips.count) clips"
        let summary =
            count + " · " + ReelTime.format(from, fps: fps, frames: frames) + " → "
            + ReelTime.format(to, fps: fps, frames: frames)
        let changes = transitionChanges(of: clips, before: before, after: after)
        let ramp = clips.contains { project.sourceMap($0)?.ramped == true } ? [rampLine] : []
        return ([summary] + changes.map(changeLine) + ramp).joined(separator: "\n")
    }

    private func syncReadout() {
        guard let project = document?.editedProject else {
            durationLabel.stringValue = ""
            return
        }
        durationLabel.stringValue = Self.readout(
            of: clips, rate: rate, keepPitch: keepPitch, in: project)
    }

    // MARK: - Controls

    @objc private func presetChosen(_ sender: Any?) {
        guard let preset = SpeedRateControls.preset(of: presetPopup) else { return }
        rateTouched = true
        rateField.value = preset
        // The pull-down always shows its own title, so put it back.
        presetPopup.selectItem(at: 0)
        syncReadout()
    }

    @objc private func pitchChanged(_ sender: Any?) {
        pitchTouched = true
        syncReadout()
    }

    func controlTextDidChange(_ obj: Notification) {
        rateTouched = true
    }

    func controlTextDidEndEditing(_ obj: Notification) {
        rateField.settle()
        syncReadout()
    }

    // MARK: - Commit

    @objc private func cancelClicked(_ sender: Any?) {
        dismiss(self)
    }

    /// One `set_speed` per clip, committed as ONE undo step. A rate that is
    /// already what every clip has is not an edit — the core would return
    /// identity and `applyEdit` would beep at a dialog the user just
    /// confirmed, which reads as a refusal rather than as "nothing to do".
    ///
    /// A rate that takes a clip with sound above the audio ceiling asks first
    /// (`SpeedAudioDrop`, #212), on this sheet's own window: Set Speed closes
    /// the sheet and applies, Cancel leaves the sheet up with nothing applied.
    @objc private func applyClicked(_ sender: Any?) {
        guard endSheetFieldEditing() else { return }
        let rate = self.rate
        let keepPitch = self.keepPitch
        let clips = self.clips
        guard ratesDiffer || rate != originalRate || keepPitch != originalKeepPitch else {
            dismiss(self)
            return
        }
        guard let document = self.document, !clips.isEmpty else {
            dismiss(self)
            return
        }
        SpeedAudioDrop.commit(
            "Set Speed", Self.ops(for: clips, rate: rate, keepPitch: keepPitch), to: document,
            asking: view.window,
            stands: { [weak self] in
                guard let self else { return true }
                DispatchQueue.main.async { self.closeIfEmpty() }
                return self.clips == clips && self.rate == rate && self.keepPitch == keepPitch
            },
            before: { [weak self] in
                self?.finished = true
                if let self { self.dismiss(self) }
            },
            declined: { [weak self] in DispatchQueue.main.async { self?.closeIfEmpty() } })
    }
}
