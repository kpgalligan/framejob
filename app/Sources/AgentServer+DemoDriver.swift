import AppKit

#if FRAMEJOB_DEV_TOOLS
/// `demo_prepare`, `demo_run` and `demo_status` — dev tools (spec §11 FV-1…FV-12, §7.9m): the
/// demo driver's three tools, ported from Doctored's under the same names.
///
/// | Handler | UI path it mirrors |
/// |---|---|
/// | `demoPrepare` | none: sizes, centres and fronts the project's window for a take |
/// | `demoRun` | none: drives the UI itself, posting the events a person's hands would |
/// | `demoStatus` | none: the run's progress and, once it ends, its pointer and key log |
///
/// They mirror no UI path because they ARE the UI's input: a run's edits happen through the
/// controls it clicks, so their undo steps and dirty count are the UI's own. Each refuses with
/// `DemoDriver.disabledMessage` unless the launch passed `-RCDevDemoDriver YES` (FV-1).
///
/// `demo_prepare` and `demo_run` run on MAIN and answer at once; `demo_status` runs on the
/// SERVER thread (`devOffMainTools`) and reads `DemoRunBoard`, so it never waits for a live
/// gesture, a tracking loop or a modal loop (FV-3).
extension AgentServer {

    /// The project's editor window; main thread.
    private func demoWindow(_ a: [String: Any]) throws -> NSWindow {
        guard DemoDriver.isEnabled else { throw ToolError(message: DemoDriver.disabledMessage) }
        let document = try target(a)
        guard let window = editor(document)?.view.window else {
            throw ToolError(message: "That project has no editor window.")
        }
        return window
    }

    func demoPrepare(_ a: [String: Any]) throws -> String {
        let window = try demoWindow(a)
        let width = try doubleArg(a, "width") ?? 1280, height = try doubleArg(a, "height") ?? 720
        guard (320...4096).contains(width), (240...4096).contains(height) else {
            throw ToolError(message: "width is 320…4096 and height 240…4096 points.")
        }
        do {
            var result = try DemoDriver.prepare(window, contentSize: NSSize(width: width,
                                                                            height: height))
            result["ok"] = true
            return try jsonResult(result)
        } catch let error as DemoDriverError {
            throw ToolError(message: error.message)
        }
    }

    func demoRun(_ a: [String: Any]) throws -> String {
        let window = try demoWindow(a)
        do {
            let steps = try DemoStep.parse(a["steps"])
            // The argument's own sentence, never a step's: `start` is no step.
            let start = try a["start"].map { raw -> CGPoint in
                guard let point = try? DemoTarget.point(raw, step: 0, name: "start") else {
                    throw ToolError(message: "start is [x, y] in global points.")
                }
                return point
            }
            let run = try DemoRun.start(steps: steps, window: window, start: start)
            return try jsonResult(["ok": true, "run": run.id, "steps": steps.count,
                                   "started": run.startedAt])
        } catch let error as DemoDriverError {
            throw ToolError(message: error.message)
        }
    }

    /// Off main: the board's copy, with `host_now` read now.
    func demoStatus(_ a: [String: Any]) throws -> String {
        guard DemoDriver.isEnabled else { throw ToolError(message: DemoDriver.disabledMessage) }
        guard let id = try intArg(a, "run"), var status = DemoRunBoard.shared.status(of: id) else {
            throw ToolError(message: "No run has that id. demo_run answers one.")
        }
        status["host_now"] = DemoDriver.hostNow()
        status["ok"] = true
        return try jsonResult(status)
    }

    // MARK: - Catalog

    private static let demoGate = "DEV TOOL (absent from Distribution builds). Video takes only: "
        + "refuses unless the launch passed -RCDevDemoDriver YES. "

    func demoPrepareTool() -> [String: Any] {
        tool(
            "demo_prepare",
            Self.demoGate + "Sizes the project window's content to width × height points, "
                + "centers it on the first Retina screen it fits, brings it to the front and "
                + "activates the app: the one call that brings Frame Job forward. Answers the "
                + "window's number (its CGWindowID), frame, content rect and screen in global "
                + "points (top-left origin, y down), host_now, and whether the app is active "
                + "and the window key. The stored pane sizes are applied again after the window "
                + "is sized, and panes answers them: {timeline: its height, inspector: its "
                + "width, 0 while hidden} in points.",
            [
                "width": ["type": "number", "description": "Content width in points, 320…4096 "
                    + "(1280 by default)."],
                "height": ["type": "number", "description": "Content height in points, 240…4096 "
                    + "(720 by default)."],
            ])
    }

    func demoRunTool() -> [String: Any] {
        let target = "A target holds exactly one kind key: id (an accessibility or interface "
            + "identifier; with at: [x, y] beside it, fractions 0…1 of that view's bounds from "
            + "its top left), button (an enabled button's title, an inspector button's title or "
            + "an inspector checkbox's label), slider (the label on a slider's row), label (the "
            + "first control right of that label on its row, or the inspector checkbox it "
            + "labels), row (a visible table row's first label, or a whole index, negative "
            + "from the end) or tab (an inspector tab's title); in: an inspector section's "
            + "title or id beside id, button, slider or label looks only inside that open "
            + "section. The editor's own: clip (a clip's shown name or whole id, with track: a "
            + "track's name or index, 0 the back-most, nth: 0-based in start order, at: 0…1 "
            + "along it); edge {clip, track, nth, side: start or end}; timeline {time: "
            + "seconds, track}; ruler (seconds); playhead (true); action {clip, track, nth, "
            + "number: 1…, edge: start or end}; inspector (a tab's or a Clip sub-tab's title, "
            + "Clip/<title> a sub-tab); section (an inspector section's title or id: its "
            + "header); viewer ([x, y] in canvas pixels); handle {clip, track, nth, which: "
            + "top-left, top, top-right, right, bottom-right, bottom, bottom-left, left, "
            + "rotation or center}; media (a media row's name, with nth); word (a transcript "
            + "word, with nth); wheel (lift, gamma or gain, with at: [x, y], a push inside the "
            + "unit disc); strip (lift, gamma or gain, with at: -1…1); curve ([input] or "
            + "[input, output] on the curve being edited); channel (Master, Red, Green, Blue, "
            + "Hue or Sat: a Curves channel cell); marker (a marker's name or whole id: its "
            + "flag on the ruler; with field: name, its name field in the Document tab); header "
            + "{track, switch: hide, mute, lock, solo or mix} (a track header's switch); look (a "
            + "Look tile's name, as the gallery shows it). Any other key beside a kind is "
            + "refused. Looked up in the modal window's sheets, the project window's sheets, "
            + "the visible floating panels, the Export Queue and Settings, and the window, in "
            + "that order, when the step begins; a target not on screen within 3 s fails the "
            + "run, and a failed check or an ambiguity fails it at once."
        let step = "action: move {target}; click {target, count 1…3, state: true or false "
            + "makes a checkbox or a section header end so, drawing the click without posting "
            + "it when it already is (read on a sheet's, Settings' or a panel's checkbox and "
            + "on a section's header; a click with state on an inspector checkbox fails the "
            + "run: click it without state and set its starting value over MCP first), "
            + "modifiers}; slide {target: {slider} or a slider's {id}, value, seconds}; drag "
            + "{from, to: a target or by: [dx, dy] points, seconds, modifiers; from a media "
            + "row the drag is drawn, not posted, and lands as its drop}; choose {target: {id} "
            + "or {label} of a pop-up, item: a row's title; the click is drawn, not posted; or "
            + "of a button that opens a menu (timelinebar.addshape): the click is posted, the "
            + "menu opens on screen and the pointer is drawn to the item and clicks it; or a "
            + "{media} row: a secondary click is drawn and the item of the row's own menu runs, "
            + "the menu never shown}; scroll {target, by: [dx, dy] points, x right and y down, "
            + "seconds: the scroll view holding the target moves until the target sits just "
            + "inside its top (on the timeline also 24 pt right of the header column), whether "
            + "or not it showed, or by the offset}; key {keys: e.g. cmd+z}; type {text: 1…200 "
            + "printable "
            + "characters, no Return; rate 1…40 a second}; menu {path: titles, e.g. "
            + "[\"Clip\", \"Split\"]; state: a toggle's checkmark the step leaves}; wait "
            + "{seconds} or wait {until: \"idle\" (no export or analysis running), "
            + "\"no-sheet\" (no sheet on the window and no modal window) or a target, timeout: "
            + "seconds, 20 by default, at most 300}; place {window: a window's title, at: [x, "
            + "y] fractions of the project window's content}; panel {answer: cancel, seconds: "
            + "the open or save panel in front gets its own Cancel}, panel {answer: open, file: "
            + "an absolute path, ahead: true: the next open panel (File > Open…, Add Media…, a "
            + "media row's Relink…, the Missing media sheet's Locate… or Add Background > "
            + "Image…) opens that file and shows none} or panel {answer: save, file: an "
            + "absolute path, ahead: true: the next "
            + "export or Save Frame writes that file and shows no panel}; a plain save answer "
            + "and a choose answer are refused; pick {target: {id} or {label} of a color "
            + "swatch, color: \"#rrggbb\": the click is drawn, not posted, the swatch's own "
            + "press and the color panel's action set the color as one undo step, and the "
            + "Colors panel is never shown}. Each also takes glide (seconds of pointer travel) "
            + "and settle (seconds after, 0.3 by default); any other key is refused."
        return tool(
            "demo_run",
            Self.demoGate + "Starts a scripted run over the project's window and answers its id "
                + "at once. Each step's events are posted to the app's own event queue in real "
                + "time, so the controls and the menus respond as they do to a person's hands; "
                + "the real pointer never moves. Poll demo_status until it ends. One run at a "
                + "time. " + target,
            [
                "steps": ["type": "array", "items": ["type": "object", "description": step],
                          "description": "1…500 steps, run in order."],
                "start": ["type": "array", "items": ["type": "number"],
                          "description": "The pointer's first position, [x, y] in global "
                              + "points; the window's center by default."],
            ], required: ["steps"])
    }

    func demoStatusTool() -> [String: Any] {
        tool(
            "demo_status",
            Self.demoGate + "A run's state (running, done or failed), its step, the pointer, "
                + "host_now and the failure when it failed; answered off the main thread, so "
                + "during a drag or a modal too. Once it ends, log lists every pointer "
                + "position (posted: its post time when it was re-timed at dispatch), press and "
                + "release (drawn_only when not posted), key, typed character, menu, pop-up "
                + "choice, scroll (dx, dy), placed window, panel answer, each sheet, modal "
                + "window or panel in front once its frame holds still (kind dialog, with past: "
                + "how far it reaches past each content edge, and file_panel: a system open or "
                + "save panel) and each step, with its host time t and global point, in time "
                + "order.",
            ["run": ["type": "integer", "description": "The id demo_run answered."]],
            required: ["run"])
    }
}
#endif
