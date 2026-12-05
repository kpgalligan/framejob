import Foundation

/// `record_screen`'s polish on landing (road map "creator-jobs" CU10, spec §11 CU-100…CU-102):
/// the three arguments `auto_zoom`, `shortcut_overlays` and `speed_up_typing` and their
/// refusals, and the tool door's follow-up after `land` and any Enhance Voice — the panel's
/// "When it lands:" boxes without the panel. Every command is its tool's own body
/// (`autoZoom(document:clips:settings:)` and the two beside it) at the tools' defaults, since a
/// tool reads no `UserDefaults`, each its own undo step — but Auto Zoom's `zoom` is the
/// choice's, `auto_zoom_zoom` (spec §11 CU-140 (d), (e)), the panel's Zoom pop-up.
extension AgentServer {

    /// The three booleans (default false), in the order auto_zoom, shortcut_overlays,
    /// speed_up_typing, each refused without `place` and the last two without `keys:
    /// "shortcuts"` (CU-102 (b)); read after `enhance`, before any grant. With voice_over or
    /// camera they never reach here: the source's stranger lists refuse them by name.
    func recordingPolish(_ a: [String: Any], place: Bool, keys: RecordingKeys) throws
        -> [RecordingPolish.Command]
    {
        var asked: [RecordingPolish.Command] = []
        for command in RecordingPolish.Command.allCases {
            guard try boolArg(a, command.rawValue) ?? false else { continue }
            if !place { throw ToolError(message: Self.polishNeedsPlace(command)) }
            if command != .autoZoom, keys != .shortcuts {
                throw ToolError(message: Self.polishNeedsKeys(command))
            }
            asked.append(command)
        }
        return asked
    }

    /// `auto_zoom_zoom` (CU-140 (e)), default 2, read after the three booleans: its type, then
    /// outside 1.25…4 (or not finite), then given without `auto_zoom: true` in `asked`. A JSON
    /// null is not given (`scalarArg`'s rule).
    func recordingAutoZoomZoom(_ a: [String: Any], asked: [RecordingPolish.Command]) throws
        -> Double
    {
        guard let zoom = try doubleArg(a, "auto_zoom_zoom") else { return AutoZoomSettings().zoom }
        guard zoom.isFinite, (1.25...4).contains(zoom) else {
            throw ToolError(message: Self.autoZoomZoomOutOfRange(zoom))
        }
        guard asked.contains(.autoZoom) else {
            throw ToolError(message: Self.autoZoomZoomNeedsAutoZoom)
        }
        return zoom
    }

    /// CU-140 (e)'s range sentence.
    static func autoZoomZoomOutOfRange(_ v: Double) -> String {
        "auto_zoom_zoom is \(SpeedUpTyping.plain(v)); it runs 1.25–4."
    }

    /// CU-140 (e)'s sentence for `auto_zoom_zoom` without `auto_zoom: true`.
    static let autoZoomZoomNeedsAutoZoom =
        "auto_zoom_zoom sets how far auto_zoom zooms in, so it needs auto_zoom: true."

    /// CU-102 (b)'s `place` sentences.
    static func polishNeedsPlace(_ command: RecordingPolish.Command) -> String {
        switch command {
        case .autoZoom:
            return "auto_zoom: true plans on the landed screen clips, so it needs place: true."
        case .shortcutOverlays:
            return "shortcut_overlays: true places overlays over the landed screen clips, so it "
                + "needs place: true."
        case .speedUpTyping:
            return "speed_up_typing: true speeds up the landed screen clips' typing, so it needs "
                + "place: true."
        }
    }

    /// CU-102 (b)'s `keys` sentences (none for auto_zoom, which zooms on clicks too).
    static func polishNeedsKeys(_ command: RecordingPolish.Command) -> String {
        let what = command == .speedUpTyping ? "typing to speed up" : "shortcut to show"
        return "\(command.rawValue): true needs keys: \"shortcuts\" — without it the cursor file "
            + "records no \(what)."
    }

    /// SERVER THREAD. CU-101 (j): for each command the choice asks for, in order, `decide`
    /// polled through `onMain` every `RecordingPolish.checkInterval`, then the tool's body; its
    /// answer object under the command's name, or a sentence under `<name>_error`. On `.drop`,
    /// `.giveUp` or the call's cancel, every command not yet run gets its sentence. The cursor
    /// files are read here, once, for the speed-up's readiness; a read that fails counts as
    /// ready, so the body says why. `scope` is the landing's, read in `land`'s hop; the clips
    /// and cursor files are read in its container (#458).
    func polishLanded(
        _ result: RecordingResult, in document: ProjectDocument, scope: UInt32?,
        into fields: inout [String: Any]
    ) {
        var remaining = RecordingPolish.commands(of: result.choice)
        guard !remaining.isEmpty else { return }
        let stop = AgentLane.shared.callCancel
        let paths = RecordingPolish.screenPaths(of: result)
        var tracks: [UInt32: ReelCursor]?
        var started = Date()
        func fail(_ sentence: (RecordingPolish.Command) -> String) {
            for command in remaining { fields[command.rawValue + "_error"] = sentence(command) }
            remaining = []
        }
        while let command = remaining.first {
            if stop?.isCancelled == true {
                fail(RecordingPolish.stoppedSentence)
                break
            }
            if command == .speedUpTyping, tracks == nil {
                let files = onMain { () -> [UInt32: URL] in
                    let snapshot = RecordingEnhance.container(of: document, scope: scope).snapshot
                    let clips = RecordingPolish.screenClips(paths, in: document, scope: scope)
                    return (try? AutoZoom.cursorFiles(
                        clips.compactMap { snapshot.clip($0) }, in: snapshot)) ?? [:]
                }
                tracks = (try? AutoZoom.readTracks(files)) ?? [:]
            }
            let held = tracks ?? [:]
            let step = onMain { () -> RecordingPolish.Step in
                let clips = RecordingPolish.screenClips(paths, in: document, scope: scope)
                let busy = RecordingEnhance.isBusy(document, scope: scope)
                // `isReady` reads the open container, so only when it is the landing's.
                let ready =
                    !clips.isEmpty && !busy
                    && RecordingPolish.isReady(
                        command, clips: clips, tracks: held, speedUp: SpeedUpTypingSettings(),
                        in: document)
                return RecordingPolish.decide(
                    command: command, clips: clips,
                    enhancing: RecordingEnhance.isUnderWay(document), ready: ready, busy: busy,
                    elapsed: Date().timeIntervalSince(started))
            }
            switch step {
            case .wait:
                Thread.sleep(forTimeInterval: RecordingPolish.checkInterval)
            case .drop:
                fail(RecordingPolish.noScreenSentence)
            case .giveUp:
                fail { RecordingPolish.notReadySentence($0, tool: true) }
            case .run(let ran, let clips):
                do {
                    let answer = try polish(
                        ran, document: document, clips: clips, zoom: result.choice.autoZoomZoom)
                    fields[ran.rawValue] = Self.resultObject(answer) ?? answer
                } catch let error as ToolError {
                    fields[ran.rawValue + "_error"] = error.message
                } catch {
                    fields[ran.rawValue + "_error"] = error.localizedDescription
                }
                remaining.removeFirst()
                started = Date()
            }
        }
        onMain { RecordingPolish.forgetWait(document) }
    }

    /// One command through its tool's body at the tools' defaults, Auto Zoom at `zoom`, the
    /// choice's (CU-140 (d)). SERVER THREAD.
    private func polish(
        _ command: RecordingPolish.Command, document: ProjectDocument, clips: [UInt32],
        zoom: Double
    ) throws -> String {
        switch command {
        case .autoZoom:
            var settings = AutoZoomSettings()
            settings.zoom = zoom
            return try autoZoom(document: document, clips: clips, settings: settings)
        case .shortcutOverlays:
            return try addShortcutOverlays(
                document: document, clips: clips, settings: ShortcutOverlaySettings())
        case .speedUpTyping:
            return try speedUpTyping(
                document: document, clips: clips, settings: SpeedUpTypingSettings())
        }
    }
}
