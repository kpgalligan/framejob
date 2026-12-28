import AppKit

/// The question a person is asked before a speed change takes a clip with
/// sound above the core's audio ceiling (#212, spec §11 #190's "The
/// question"), and the sentence an agent reads instead.
///
/// **A crossing is read off the core's answer, never predicted.** The ops are
/// applied to the immutable handle (the trial the Speed sheet's readout
/// already runs, spec §11 D4-6) and the two snapshots are compared: a clip
/// that plays at or below `audio_max` before and above it after, with its
/// audio enabled and media that has sound. No rate is computed here (D2-1),
/// and no Swift file types the ceiling — it is `ReelSpeed.limits.audioMax`.
///
/// A clip that is new in the answer (a split's half, a duplicate, a detach)
/// never counts, and one already above the ceiling is not asked about again.
/// A `retime_range` (Clip ▸ Retime Range…, spec §11 CU-90 (c)) is read on a
/// BASELINE instead of the project: the project with `split` at its `from`
/// and then its `to` applied, so a half the retime takes past the ceiling is
/// already in the "before" under the id the core will mint, and counts.
/// A clip's rate here is its PEAK (`peakSpeed`): a speed ramp (spec §11
/// SR-10) leaves the audio out when any rate it names is above the
/// ceiling, as the core's plan does (SR-19 (d)).
/// Nothing here is a refusal: Set Speed applies the edit exactly as it would
/// have been applied without the question.
enum SpeedAudioDrop {
    /// A clip the edit takes above the ceiling. `name` is the after
    /// snapshot's `name(of:)`; `speed` is the clip's NEW peak rate as the
    /// core answered it.
    struct Clip: Equatable {
        let id: UInt32
        let name: String
        let speed: Double
    }

    /// True when any op is one that can change a speed: `set_speed`,
    /// `rate_stretch`, or a `set_action_end` whose patch names `speed` — the
    /// Speed section's Rate inside an action (spec §11 SR-21 (e)) — or an
    /// `add_speed_ramp`, Clip ▸ Speed Ramp… (SR-24 (e)), or a `retime_range`,
    /// Clip ▸ Retime Range… (CU-90 (c)).
    /// `set_action` and `remove_action` cannot raise the rate a clip names.
    static func mayCross(_ ops: [ReelOp]) -> Bool {
        ops.contains {
            $0.name == "set_speed" || $0.name == "rate_stretch"
                || $0.name == "add_speed_ramp" || $0.name == "retime_range"
                || ($0.name == "set_action_end"
                    && ($0.args["patch"] as? [String: Any])?["speed"] != nil)
        }
    }

    /// Every clip, on the timeline or in a nest, whose audio `after` leaves
    /// out and `before` did not. Sorted by id.
    static func crossing(
        from before: ProjectSnapshot, to after: ProjectSnapshot,
        limits: SpeedLimits = ReelSpeed.limits
    ) -> [Clip] {
        var earlier: [UInt32: Double] = [:]
        for clip in before.clips + before.nests.flatMap(\.clips) {
            earlier[clip.id] = peakSpeed(of: clip, limits: limits)
        }
        var found: [Clip] = []
        for clip in after.clips + after.nests.flatMap(\.clips) {
            let peak = peakSpeed(of: clip, limits: limits)
            guard clip.source.hasSourceBound, clip.enabled.audio,
                after.media(for: clip)?.hasAudio == true,
                peak > limits.audioMax,
                let was = earlier[clip.id], was <= limits.audioMax
            else { continue }
            found.append(Clip(id: clip.id, name: after.name(of: clip), speed: peak))
        }
        return found.sorted { $0.id < $1.id }
    }

    /// The greatest rate a clip names: its speed, or any action's end
    /// rate (spec §11 SR-10, SR-19 (d)), never computed. As the core's plan reads it,
    /// only a `media` clip ramps, and an end rate is clamped to the speed
    /// limits (a hand-written one may lie outside them).
    static func peakSpeed(
        of clip: ClipSnapshot, limits: SpeedLimits = ReelSpeed.limits
    ) -> Double {
        guard clip.source.hasSourceBound else { return clip.speed }
        return clip.actions.compactMap(\.end.speed)
            .filter(\.isFinite)
            .map { Swift.min(Swift.max($0, limits.min), limits.max) }
            .reduce(clip.speed, Swift.max)
    }

    /// The crossing `ops` would make on `project`: [] unless the core answers
    /// `.applied` (an identity, a refusal and a throw all change nothing).
    /// Read on `baseline(for:on:)`, which is `project` itself unless an op is
    /// a `retime_range`.
    static func crossing(
        applying ops: [ReelOp], to project: ReelProject,
        limits: SpeedLimits = ReelSpeed.limits
    ) -> [Clip] {
        let base = baseline(for: ops, on: project)
        guard case .applied(let after)? = try? base.applying(ops) else { return [] }
        return crossing(from: base.snapshot, to: after.snapshot, limits: limits)
    }

    /// `project` with `split` (every unlocked clip, as `split_under_playhead`
    /// cuts) at each `retime_range` op's `from` and then its `to`, in order,
    /// on the op's own scope — the cuts the core makes first, so the halves
    /// carry the ids it mints (CU-90 (c)). `project` itself when nothing
    /// applies. No rate is computed here (D2-1).
    static func baseline(for ops: [ReelOp], on project: ReelProject) -> ReelProject {
        var base = project
        for op in ops where op.name == "retime_range" {
            for key in ["from", "to"] {
                guard let at = (op.args[key] as? NSNumber)?.int64Value else { continue }
                var split = ReelOp.split(clips: nil, at: at)
                split.scope = op.scope
                if case .applied(let next)? = try? base.applying(split) { base = next }
            }
        }
        return base
    }

    /// "×12": the ceiling as the inspector's note spells it.
    static func ceiling(_ limits: SpeedLimits) -> String {
        rate(limits.audioMax)
    }

    private static func rate(_ value: Double) -> String {
        "×" + String(format: "%g", value)
    }

    /// The alert's message and detail.
    static func question(
        _ clips: [Clip], limits: SpeedLimits = ReelSpeed.limits
    ) -> (message: String, detail: String) {
        let ceiling = Self.ceiling(limits)
        guard clips.count > 1 else {
            let name = clips.first?.name ?? ""
            let speed = clips.first.map { rate($0.speed) } ?? ceiling
            return (
                "“\(name)” will be silent at \(speed).",
                "Frame Job leaves a clip’s audio out above \(ceiling). The picture still plays."
            )
        }
        let speeds = Set(clips.map { rate($0.speed) })
        let at = speeds.count == 1 ? (speeds.first ?? "") : "their new speeds"
        return (
            "\(clips.count) clips will be silent at \(at).",
            "Frame Job leaves a clip’s audio out above \(ceiling). The pictures still play."
        )
    }

    /// The sentence an agent's answer carries in place of the question.
    static func note(_ clips: [Clip], limits: SpeedLimits = ReelSpeed.limits) -> String {
        let ceiling = Self.ceiling(limits)
        guard clips.count > 1 else {
            let id = clips.first.map { String($0.id) } ?? ""
            let name = clips.first?.name ?? ""
            return "Clip \(id) (“\(name)”) now plays above \(ceiling), so its audio is left "
                + "out: it is silent in the preview and the export."
        }
        let ids = clips.map { String($0.id) }
        let listed = ids.dropLast().joined(separator: ", ") + " and " + (ids.last ?? "")
        return "Clips \(listed) now play above \(ceiling), so their audio is left out: they "
            + "are silent in the preview and the export."
    }

    /// The keys an op tool's answer gains: none when nothing crossed.
    static func answerFields(
        from before: ProjectSnapshot, to after: ProjectSnapshot,
        limits: SpeedLimits = ReelSpeed.limits
    ) -> [String: Any] {
        answerFields(crossing(from: before, to: after, limits: limits), limits: limits)
    }

    /// The same keys for a crossing already read — `retime_range`'s tool
    /// reads its own on the baseline before the edit (CU-90 (e)).
    static func answerFields(
        _ clips: [Clip], limits: SpeedLimits = ReelSpeed.limits
    ) -> [String: Any] {
        guard !clips.isEmpty else { return [:] }
        return [
            "audio_left_out": clips.map { Int($0.id) },
            "audio_note": note(clips, limits: limits),
        ]
    }

    /// The question, as an alert sheet on `window`: "Set Speed" (the
    /// default) or "Cancel". `answer(true)` only for Set Speed. A sheet's
    /// completion is not an AppKit event, so a caller commits through
    /// `performGroupedEdit` (app/CLAUDE.md's undo pitfall).
    static func ask(
        _ clips: [Clip], on window: NSWindow, limits: SpeedLimits = ReelSpeed.limits,
        answer: @escaping (Bool) -> Void
    ) {
        let text = question(clips, limits: limits)
        let alert = NSAlert()
        alert.messageText = text.message
        alert.informativeText = text.detail
        alert.addButton(withTitle: "Set Speed")
        alert.addButton(withTitle: "Cancel")
        alert.beginSheetModal(for: window) { response in
            answer(response == .alertFirstButtonReturn)
        }
    }

    /// The one door a person's speed edit goes through — the Speed, Speed
    /// Ramp and Retime Range sheets' Apply and the inspector's commit. The captions the edit
    /// re-times ride in the same step, under its name "and Re-time Captions"
    /// (`CaptionRetime`, spec §11 SR-27). An edit that takes no
    /// clip with sound above the ceiling runs `before` and is applied at once;
    /// one that does asks on `window` first: Set Speed runs `before` and
    /// applies, Cancel runs `declined`. With no window to ask on it beeps and
    /// runs `declined`, applying nothing. A document that changed while the
    /// question was up is planned again on Set Speed (SR-27 (h)), not asked
    /// again. `stands` is a sheet's say in that: false when what was asked
    /// about is no longer what the sheet would send, and then nothing is
    /// applied and the sheet stays (spec §11 #832 (h)).
    static func commit(
        _ name: String, _ ops: [ReelOp], to document: ProjectDocument, asking window: NSWindow?,
        stands: @escaping () -> Bool = { true }, before: @escaping () -> Void = {},
        declined: @escaping () -> Void = {}
    ) {
        let (rawName, rawOps) = (name, ops)
        let handle = document.project
        let (name, ops) = CaptionRetime.withRetime(rawName, rawOps, on: document.editedProject)
        let crossing = mayCross(ops) ? Self.crossing(applying: ops, to: document.editedProject) : []
        guard !crossing.isEmpty else {
            before()
            document.applyEdit(name, ops)
            return
        }
        guard let window else {
            NSSound.beep()
            declined()
            return
        }
        ask(crossing, on: window) { [weak document] confirmed in
            guard confirmed else {
                declined()
                return
            }
            guard stands() else {
                NSSound.beep()
                return
            }
            before()
            guard let document else { return }
            let step =
                document.project === handle
                ? (name: name, ops: ops)
                : CaptionRetime.withRetime(rawName, rawOps, on: document.editedProject)
            // A sheet's completion is not an AppKit event: the grouped entry
            // point is mandatory here (app/CLAUDE.md's undo pitfall).
            document.performGroupedEdit(step.name, step.ops)
        }
    }
}
