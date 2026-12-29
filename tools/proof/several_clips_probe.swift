// Several clips selected, and a clip whose picture is off (spec §11 #730, #658, #758, #750, #751,
// #769, #772, #782, #776), on the real inspector, timeline and menus. Built by
// `several_clips_proof.py` over app/Sources through swift_build.py; it prints one JSON object per
// row and decides nothing.
//
// Runs: several_clips_probe <scratch folder> <rows> under a scratch CFFIXED_USER_HOME.
//
// Typing goes through the window's own field editor, a character at a time (`insertText`, which is
// what sends `controlTextDidChange`); leaving a field is `makeFirstResponder(nil)`, which is what
// Tab and a click elsewhere come to; a button is pressed with its own `mouseDown`.
import AppKit
import UniformTypeIdentifiers

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

let scratch = URL(fileURLWithPath: CommandLine.arguments[1])
let wanted = Set(CommandLine.arguments[2].split(separator: ",").map(String.init))

func row(_ name: String, _ body: () -> [String: Any]) {
    guard wanted.contains(name) else { return }
    var line = body()
    line["row"] = name
    let data = try! JSONSerialization.data(withJSONObject: line, options: [.sortedKeys])
    print(String(decoding: data, as: UTF8.self))
    fflush(stdout)
}
func spin(_ seconds: Double) { RunLoop.main.run(until: Date().addingTimeInterval(seconds)) }
@discardableResult
func waitUntil(_ limit: Double, _ condition: () -> Bool) -> Bool {
    let end = Date().addingTimeInterval(limit)
    while !condition(), Date() < end { RunLoop.main.run(until: Date().addingTimeInterval(0.01)) }
    return condition()
}
func walk(_ view: NSView) -> [NSView] { [view] + view.subviews.flatMap(walk) }
func T(_ seconds: Double) -> Ticks { Ticks((seconds * 600_000).rounded()) }

final class OffWindow: NSWindow {
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }
}
_ = try! AgentServer.shared.prepareCatalog()

// MARK: - The editor

/// A 640 × 360, 30 fps project in a window off the screen. No media file exists.
final class Editor {
    let doc = ProjectDocument()
    let controller: EditorViewController
    let window: NSWindow
    var clips: [UInt32] = []

    /// `films` movies with sound, then `sounds` files of sound alone, 10 s each, one track each, at 0.
    init(films: Int = 0, sounds: Int = 0, sized: Bool = true) {
        doc.performGroupedEdit("Canvas", [.setCanvas(width: 640, height: 360)])
        doc.startGraphicStore()
        controller = EditorViewController(document: doc)
        window = OffWindow(
            contentRect: NSRect(x: -20000, y: -20000, width: 1440, height: 1400),
            styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
        window.contentViewController = controller
        window.setFrame(NSRect(x: -20000, y: -20000, width: 1440, height: 1400), display: false)
        doc.addWindowController(NSWindowController(window: window))
        NSDocumentController.shared.addDocument(doc)
        for index in 0..<(films + sounds) {
            clips.append(add(media: media("m\(index)", film: index < films), track: track(index), at: 0))
        }
        spin(0.3)
        doc.undoManager?.removeAllActions()
    }

    var snapshot: ProjectSnapshot { doc.editedProject.snapshot }
    var undo: String { doc.undoManager?.canUndo == true ? doc.undoManager!.undoActionName : "" }
    /// A fixture's edit; one the core refuses is said on stderr, so no row rests on it unknowingly.
    func edit(_ ops: ReelOp...) {
        do { try doc.tryEdit(ops) } catch { FileHandle.standardError.write(Data("REFUSED \(error.localizedDescription)\n".utf8)) }
        doc.performGroupedEdit("Agent", ops)
    }
    func clip(_ index: Int) -> ClipSnapshot { snapshot.clip(clips[index])! }
    func video(_ index: Int) -> VideoProps { clip(index).videoProps }

    func track(_ index: Int) -> UInt32 {
        while doc.project.snapshot.tracks.count <= index {
            edit(.addTrack(index: doc.project.snapshot.tracks.count))
        }
        return doc.project.snapshot.tracks[index].id
    }
    func media(_ name: String, film: Bool) -> UInt32 {
        edit(.addMedia(descriptor: MediaDescriptor(
            path: "/nowhere/\(name).mov", kind: film ? .video : .audio, duration: T(10),
            width: film ? 640 : 0, height: film ? 360 : 0, fps: .thirty, hasVideo: film,
            hasAudio: true)))
        return doc.project.snapshot.media.map(\.id).max()!
    }
    /// The id `op` makes.
    func made(_ op: ReelOp) -> UInt32 {
        let known = Set(snapshot.clips.map(\.id))
        doc.performGroupedEdit("Agent", [op])
        return snapshot.clips.map(\.id).first { !known.contains($0) } ?? 0
    }
    func add(media: UInt32, track: UInt32, at: Double) -> UInt32 {
        made(.addClip(track: track, media: media, at: T(at)))
    }

    func select(_ ids: [UInt32]) {
        doc.selection = Set(ids)
        controller.inspector!.select(.clip)
        controller.viewStateDidChange()
        spin(0.1)
    }
    /// The section `id`, open, on whichever sub-tab has it.
    func section(_ id: String) -> InspectorSection? {
        func here() -> InspectorSection? {
            walk(controller.inspector!.view).compactMap { $0 as? InspectorSection }
                .first { $0.id == id }
        }
        for tab in [nil] + ClipSubTab.allCases.map(Optional.some) {
            if let tab { controller.inspector!.selectClipSubTab(tab); spin(0.05) }
            guard let found = here() else { continue }
            found.reveal()
            spin(0.05)
            return found
        }
        return nil
    }
    /// The row labelled `label`, or the one holding a checkbox so labelled.
    func rowView(_ label: String, _ id: String) -> InspectorRowView? {
        section(id).flatMap { section in
            walk(section).compactMap { $0 as? InspectorRowView }.first { row in
                row.arrangedSubviews.contains { ($0 as? InspectorRowLabel)?.stringValue == label }
            }
        }
    }
    func field(_ label: String, _ id: String, _ index: Int = 0) -> NSTextField? {
        rowView(label, id).flatMap { input($0, index) }
    }
    func header(_ id: String) -> [String] {
        guard let header = section(id)?.header else { return ["no section"] }
        return [header.buttonTitle ?? "none", summary(header),
                header.summaryInk == DS.textMuted ? "strong" : "faint"]
    }
    func end() {
        if let sheet = window.attachedSheet { window.endSheet(sheet) }
        NSColorPanel.shared.orderOut(nil)
        doc.undoManager?.removeAllActions()
        doc.updateChangeCount(.changeCleared)
        doc.close()
        spin(0.05)
    }

    /// A tool's answer; `render_frame` runs on the server's thread.
    func tool(_ name: String, _ arguments: [String: Any]) -> [String: Any] {
        let text = String(
            decoding: try! JSONSerialization.data(withJSONObject: arguments), as: UTF8.self)
        var answer = ""
        if AgentServer.offMainTools.contains(name) {
            var done = false
            Thread.detachNewThread {
                let got = AgentServer.shared.execute(tool: name, argumentsJSON: text)
                DispatchQueue.main.async { (answer, done) = (got, true) }
            }
            waitUntil(30) { done }
        } else {
            answer = AgentServer.shared.execute(tool: name, argumentsJSON: text)
        }
        let whole = try? JSONSerialization.jsonObject(with: Data(answer.utf8)) as? [String: Any]
        let said = (whole?["content"] as? [[String: Any]] ?? []).compactMap { $0["text"] as? String }
            .last ?? answer
        return (try? JSONSerialization.jsonObject(with: Data(said.utf8)) as? [String: Any])
            ?? ["text": said]
    }
}

// MARK: - Hands

func input(_ view: NSView, _ index: Int = 0) -> NSTextField? {
    let all = walk(view).compactMap { $0 as? NSTextField }.filter(\.isEditable)
    return all.indices.contains(index) ? all[index] : nil
}
func summary(_ header: InspectorSectionHeader) -> String {
    Mirror(reflecting: header).children.first { $0.label == "lastSummary" }
        .flatMap { $0.value as? String } ?? "nil"
}
func badge(_ row: NSView?) -> Bool {
    walk(row ?? NSView()).contains { ($0 as? InspectorMixedBadge)?.isHidden == false }
}
func type(_ text: String, in field: NSTextField?) {
    guard let field else { return }
    if field.currentEditor() == nil { field.window?.makeFirstResponder(field) }
    guard let editor = field.currentEditor() as? NSTextView else { return }
    editor.selectAll(nil)
    for character in text {
        editor.insertText(
            String(character), replacementRange: NSRange(location: NSNotFound, length: 0))
    }
}
func leave(_ field: NSTextField?) { field?.window?.makeFirstResponder(nil); spin(0.05) }
func command(_ selector: Selector, _ field: NSTextField?) {
    (field?.currentEditor() as? NSTextView)?.doCommand(by: selector)
    spin(0.05)
}
let esc = #selector(NSResponder.cancelOperation(_:))
let ret = #selector(NSResponder.insertNewline(_:))
func retype(_ text: String, _ field: NSTextField?) { type(text, in: field); leave(field) }
/// The text an unfocused field would show once clicked: its rest text less the unit.
func bare(_ field: NSTextField?) -> String {
    guard let field else { return "no field" }
    field.window?.makeFirstResponder(field)
    let text = field.currentEditor()?.string ?? field.stringValue
    leave(field)
    return text
}
let click = NSEvent.mouseEvent(
    with: .leftMouseDown, location: .zero, modifierFlags: [], timestamp: 0, windowNumber: 0,
    context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
func press(_ button: NSView?) { button?.mouseDown(with: click); spin(0.05) }
func pressHeader(_ section: InspectorSection?) {
    press(section?.header.subviews.compactMap { $0 as? OptionButtonControl }.first { !$0.isHidden })
}
func menuItem(_ row: InspectorRowView?) -> NSMenuItem? {
    row?.contextMenu()?.items.first { $0.title == "Reset to default" }
}
/// The row's Reset to default, chosen when it is live.
func reset(_ row: InspectorRowView?) -> Bool {
    guard let item = menuItem(row), item.isEnabled else { return false }
    _ = (item.target as? NSObject)?.perform(item.action, with: item)
    spin(0.05)
    return true
}
func swatch(_ row: NSView?) -> OptionSwatchControl? {
    row.flatMap { walk($0).compactMap { $0 as? OptionSwatchControl }.first }
}
/// A swatch clicked, the color panel kept out of sight.
func open(_ swatch: OptionSwatchControl?) {
    NSColorPanel.shared.alphaValue = 0
    swatch?.mouseDown(with: click)
    spin(0.05)
}
/// A color picked in the open panel, as AppKit sends it.
func pick(_ color: NSColor) {
    let panel = NSColorPanel.shared
    panel.color = color
    if let target = panel.value(forKey: "target") as? NSObject {
        _ = target.perform(Selector(("colorChanged:")), with: panel)
    }
    spin(0.05)
}
func patch(_ e: Editor, _ index: Int, _ patch: VideoPatch) {
    e.edit(.setVideo(clips: [e.clips[index]], patch: patch))
}
func sound(_ e: Editor, _ index: Int, _ patch: AudioPatch) {
    e.edit(.setAudio(clips: [e.clips[index]], patch: patch))
}
func fresh(_ e: Editor) { e.doc.undoManager?.removeAllActions() }

/// Two adjustment clips selected, each with a hue range on a center of `centers` (none for 0).
func adjustments(_ centers: [Double]) -> Editor {
    let e = Editor()
    for (index, center) in centers.enumerated() {
        e.clips.append(e.made(.addAdjustmentClip(track: e.track(index), at: 0, duration: T(5))))
        guard center > 0 else { continue }
        patch(e, index, VideoPatch(qualifier: ColorQualifierPatch(
            hue: .set(QualifierHue(center: center, width: 40, softness: 10)))))
    }
    fresh(e)
    e.select(e.clips)
    return e
}

// MARK: - M a mixed row takes the value it shows

row("M1") {
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 1, VideoPatch(x: 100))
    fresh(e)
    e.select(e.clips)
    let was = badge(e.rowView("Position X", "video.transform"))
    let field = e.field("Position X", "video.transform")
    retype("0", field)
    let first = [e.video(0).x, e.video(1).x]
    let (undo, now) = (e.undo, badge(e.rowView("Position X", "video.transform")))
    e.doc.undoManager?.undo()
    return ["was": was, "now": now, "x": first,
            "undo": undo, "back": e.video(1).x, "one": e.undo == ""]
}
row("M2") {
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 1, VideoPatch(x: 100))
    fresh(e)
    e.select(e.clips)
    let field = e.field("Position X", "video.transform")
    e.window.makeFirstResponder(field)
    leave(field)
    e.window.makeFirstResponder(field)
    command(ret, field)
    type("0", in: field)
    leave(nil)
    command(esc, field)
    // A visit after a typed one that Esc ended: what was typed then counts for nothing.
    e.window.makeFirstResponder(field)
    leave(field)
    type("abc", in: field)
    leave(field)
    return ["x": e.video(1).x, "undo": e.undo]
}
row("M3") {
    // Esc in each field that takes the mixed test.
    let e = Editor(films: 2)
    defer { e.end() }
    e.edit(.trimEnd(clip: e.clips[1], to: T(4)))
    // One module, two clips of it.
    for from in ["template", "project"] {
        _ = e.tool("insert_graphic", ["name": "lower-third", "from": from])
    }
    let graphics = e.snapshot.clips.filter { $0.graphic != nil }.map(\.id)
    guard graphics.count == 2 else { return ["failed": "no graphics"] }
    e.edit(.setGraphicRaw(clips: [graphics[0]], patch: ["props": ["title": "Bob"]]))
    e.edit(.setGraphicRaw(clips: [graphics[1]], patch: ["props": ["title": "Ann"]]))
    fresh(e)
    e.select(e.clips)
    let fit = e.field("Fit to", "video.speed")
    let shown = bare(fit)
    type("5", in: fit)
    command(esc, fit)
    let lengths = [e.clip(0).duration, e.clip(1).duration] == [T(10), T(4)] && e.undo == ""
    e.select(graphics)
    let title = e.field("Title", "graphic.properties")
    let named = bare(title)
    type("X", in: title)
    command(esc, title)
    let kept = e.snapshot.clip(graphics[0])?.graphic?.props["title"] == .string("Bob")
        && e.snapshot.clip(graphics[1])?.graphic?.props["title"] == .string("Ann") && e.undo == ""
    // The same fields, the text shown typed again.
    retype(named, title)
    let titled = graphics.map { id -> String in
        if case .string(let text)? = e.snapshot.clip(id)?.graphic?.props["title"] { return text }
        return "none"
    }
    e.select(e.clips)
    let again = e.field("Fit to", "video.speed")
    retype(shown, again)
    return ["named": named, "lengths": lengths, "kept": kept, "titled": titled, "shown": shown,
            "fitted": [e.clip(0).duration, e.clip(1).duration] == [T(10), T(10)], "undo": e.undo]
}
row("M4") {
    // CONTROL: clips that agree.
    let e = Editor(films: 2)
    defer { e.end() }
    e.select(e.clips)
    retype("0", e.field("Position X", "video.transform"))
    retype(bare(e.field("Fit to", "video.speed")), e.field("Fit to", "video.speed"))
    let quiet = e.undo
    retype("7", e.field("Position X", "video.transform"))
    return ["quiet": quiet, "x": [e.video(0).x, e.video(1).x]]
}
row("M5") {
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 1, VideoPatch(opacity: 0.5))
    fresh(e)
    e.select(e.clips)
    guard let control = e.rowView("Opacity", "video.transform").flatMap({ row in
        walk(row).compactMap { $0 as? OptionFieldControl }.first
    }) else { return ["failed": "no field"] }
    func quick(_ tag: Int) {
        let item = NSMenuItem()
        item.tag = tag
        _ = control.perform(Selector(("quickPicked:")), with: item)
        spin(0.05)
    }
    let picks = Mirror(reflecting: control).children.first { $0.label == "quick" }?.value as? [Double] ?? []
    guard let whole = picks.firstIndex(of: 100) else { return ["failed": "no 100%"] }
    quick(whole)
    let once = [e.video(0).opacity, e.video(1).opacity]
    let undo = e.undo
    fresh(e)
    quick(whole)
    return ["opacity": once, "undo": undo, "again": e.undo]
}
row("M6") {
    let e = Editor(films: 2)
    defer { e.end() }
    e.edit(.setSpeed(clip: e.clips[0], duration: T(30)))
    let rate = e.clip(0).speed
    fresh(e)
    e.select(e.clips)
    retype("0.33", e.field("Rate", "video.speed"))
    return ["rate": rate, "first": e.clip(0).speed == rate, "second": e.clip(1).speed == rate,
            "undo": e.undo]
}
row("M7") {
    let e = Editor(films: 2)
    defer { e.end() }
    let red: RGBA = [1, 0, 0, 1], blue: RGBA = [0, 0, 1, 1]
    patch(e, 0, VideoPatch(shadow: .some(ShadowProps(color: red))))
    patch(e, 1, VideoPatch(shadow: .some(ShadowProps(color: blue))))
    fresh(e)
    e.select(e.clips)
    let well = swatch(e.rowView("Color", "video.shadow"))
    open(well)
    open(well)
    let visited = e.undo == "" && e.video(1).shadow?.color == blue
    pick(NSColorPanel.shared.color)
    let both = [e.video(0).shadow?.color, e.video(1).shadow?.color] == [red, red]
    let undo = e.undo
    fresh(e)
    pick(NSColorPanel.shared.color)  // the panel's repeat
    return ["visited": visited, "both": both, "undo": undo, "repeat": e.undo]
}
row("M8") {
    // One clip, two swatches: the second is pressed while the panel is open for the first.
    let e = Editor(films: 1)
    defer { e.end() }
    let red: RGBA = [1, 0, 0, 1]
    patch(e, 0, VideoPatch(
        shadow: .some(ShadowProps(color: red)), chroma: .some(ChromaProps(key: [0, 1, 0]))))
    fresh(e)
    e.select(e.clips)
    guard let section = e.section("video.shadow"), section.isExpanded,
        let first = swatch(e.rowView("Color", "video.shadow")),
        let other = e.section("video.chroma").flatMap({ swatch($0) })
    else { return ["failed": "no two swatches"] }
    open(first)
    open(other)
    let kept = e.video(0).shadow?.color == red && e.video(0).chroma?.key == [0, 1, 0]
    let undo = e.undo
    pick(NSColor(srgbRed: 0, green: 0, blue: 1, alpha: 1))
    return ["kept": kept, "undo": undo, "key": e.video(0).chroma?.key ?? [],
            "shadow": e.video(0).shadow?.color == red]
}
row("M9") {
    // A row's badge that speaks for more than the field writes: a wheel's master.
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 1, VideoPatch(wheels: ColorWheelsPatch(lift: ColorWheelPatch(x: 0.3))))
    fresh(e)
    e.select(e.clips)
    func master() -> NSTextField? {
        e.section("video.wheels").flatMap { section in
            walk(section).compactMap { $0 as? OptionFieldControl }.first.flatMap { input($0) }
        }
    }
    let was = badge(e.section("video.wheels"))
    retype("0.00", master())
    let quiet = e.undo
    patch(e, 1, VideoPatch(wheels: ColorWheelsPatch(lift: ColorWheelPatch(master: 0.5))))
    fresh(e)
    spin(0.1)
    retype("0.00", master())
    return ["was": was, "quiet": quiet, "undo": e.undo, "master": e.video(1).wheels.lift.master,
            "x": e.video(1).wheels.lift.x]
}
row("M10") {
    // Words nobody meant to change: a letter typed in Content and deleted again.
    let e = Editor()
    defer { e.end() }
    let track = e.track(0)
    for (index, words) in ["one", "two"].enumerated() {
        e.clips.append(e.made(.addTextClip(
            track: track, at: T(Double(index) * 6), duration: T(5), text: TextPatch(content: words))))
    }
    fresh(e)
    e.select(e.clips)
    guard let section = e.section("text.content"),
        let area = walk(section).compactMap({ $0 as? NSTextView }).first
    else { return ["failed": "no Content"] }
    e.window.makeFirstResponder(area)
    let shown = area.string
    area.setSelectedRange(NSRange(location: area.string.utf16.count, length: 0))
    area.insertText("x", replacementRange: NSRange(location: NSNotFound, length: 0))
    let typed = area.string
    area.deleteBackward(nil)
    e.window.makeFirstResponder(nil)
    spin(0.1)
    return ["shown": shown, "typed": typed, "undo": e.undo,
            "words": e.clips.map { e.snapshot.clip($0)?.text?.content ?? "" }]
}
row("M11") {
    // The hand-built fields: a region's center, a gradient stop, a qualifier range, a curve point.
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 0, VideoPatch(
        obscure: [ObscureProps(x: 10, y: 20)],
        curves: ColorCurvesPatch().setting(
            .master, .some([CurvePoint(x: 0, y: 0), CurvePoint(x: 0.5, y: 0.7), CurvePoint(x: 1, y: 1)]))))
    patch(e, 1, VideoPatch(
        obscure: [ObscureProps(x: 90, y: 20)],
        curves: ColorCurvesPatch().setting(
            .master, .some([CurvePoint(x: 0, y: 0), CurvePoint(x: 0.5, y: 0.2), CurvePoint(x: 1, y: 1)]))))
    fresh(e)
    e.select(e.clips)
    retype("10", e.field("Center", "video.obscure"))
    let region = e.video(1).obscure.first?.x ?? -1
    guard let curves = e.section("video.curves"),
        let view = walk(curves).compactMap({ $0 as? CurvesView }).first
    else { return ["failed": "no curves"] }
    let state = Mirror(reflecting: view).children.first { $0.label == "state" }?.value as? CurveEditorState
    state?.selected = 1
    refreshOptionControls(in: curves)
    let out = walk(view).compactMap { $0 as? CurvePointField }.last
    let visible = out.flatMap { field in
        walk(field).compactMap { $0 as? OptionFieldControl }.first { !$0.isHidden }.flatMap { input($0) }
    }
    let shown = bare(visible)
    let quiet = e.video(1).curves.points(.master)[1].y
    retype(shown, visible)
    let grades = adjustments([100, 200])
    defer { grades.end() }
    let hue = grades.section("video.qualifier").flatMap { section in
        walk(section).compactMap { $0 as? OptionFieldControl }.first.flatMap { input($0) }
    }
    retype("100", hue)
    let center = grades.video(1).qualifier.hue?.center ?? -1
    let shapes = Editor()
    defer { shapes.end() }
    for (index, at) in [0.25, 0.75].enumerated() {
        shapes.clips.append(shapes.made(.addShapeClip(
            track: shapes.track(index), at: 0, duration: T(5),
            shape: ShapePatch(kind: .rectangle, gradient: .some(Gradient(stops: [
                GradientStop(at: at, color: [1, 0, 0, 1]), GradientStop(at: 1, color: [0, 0, 1, 1])]))))))
    }
    fresh(shapes)
    shapes.select(shapes.clips)
    retype("25", shapes.field("Stop 1", "shape.gradient"))
    return ["region": region, "hue": center, "shown": shown, "visit": quiet,
            "curve": e.video(1).curves.points(.master)[1].y,
            "stop": shapes.clip(1).shape?.gradient?.stops.first?.at ?? -1]
}
row("M12") {
    // The value shown, typed on clips that agree, and the field left only after another clip was
    // selected with them, or one of them changed.
    let e = Editor(films: 3)
    defer { e.end() }
    patch(e, 0, VideoPatch(x: 100))
    fresh(e)
    e.select([e.clips[0]])
    type("100", in: e.field("Position X", "video.transform"))
    let focused = e.window.firstResponder is NSTextView
    e.select(e.clips)
    leave(nil)
    e.window.makeFirstResponder(nil)
    spin(0.1)
    let grown = [e.video(1).x, e.video(2).x, e.undo == "" ? 0 : 1]
    patch(e, 1, VideoPatch(x: 100))
    fresh(e)
    e.select([e.clips[0], e.clips[1]])
    let field = e.field("Position X", "video.transform")
    type("100", in: field)
    patch(e, 1, VideoPatch(x: 300))
    e.controller.viewStateDidChange()
    fresh(e)
    leave(field)
    e.window.makeFirstResponder(nil)
    spin(0.1)
    let changed = e.video(1).x
    // A pair that disagreed, its value typed, and a third clip selected before the field was left.
    patch(e, 2, VideoPatch(x: 500))
    e.select([e.clips[0], e.clips[1]])
    fresh(e)
    type("100", in: e.field("Position X", "video.transform"))
    e.select(e.clips)
    e.window.makeFirstResponder(nil)
    spin(0.1)
    let third = e.video(2).x
    // Fit to, and a graphic's one-line string: the clips agree while it is typed, then one changes.
    e.select([e.clips[0], e.clips[1]])
    let fit = e.field("Fit to", "video.speed")
    type(bare(fit), in: fit)
    e.edit(.trimEnd(clip: e.clips[1], to: T(4)))
    leave(fit)
    let length = e.clip(1).duration == T(4)
    for from in ["template", "project"] {
        _ = e.tool("insert_graphic", ["name": "lower-third", "from": from])
    }
    let graphics = e.snapshot.clips.filter { $0.graphic != nil }.map(\.id)
    e.select(graphics)
    let title = e.field("Title", "graphic.properties")
    type(bare(title), in: title)
    e.edit(.setGraphicRaw(clips: [graphics[1]], patch: ["props": ["title": "Ann"]]))
    leave(title)
    let name = e.snapshot.clip(graphics[1])?.graphic?.props["title"] == .string("Ann")
    // A gradient stop's swatch, the color it shows picked.
    let shapes = Editor()
    defer { shapes.end() }
    for (index, green) in [0.0, 1.0].enumerated() {
        shapes.clips.append(shapes.made(.addShapeClip(
            track: shapes.track(index), at: 0, duration: T(5),
            shape: ShapePatch(kind: .rectangle, gradient: .some(Gradient(stops: [
                GradientStop(at: 0, color: [1, green, 0, 1]), GradientStop(at: 1, color: [0, 0, 1, 1])]))))))
    }
    fresh(shapes)
    shapes.select(shapes.clips)
    open(swatch(shapes.rowView("Stop 1", "shape.gradient")))
    let visited = shapes.undo == ""
    pick(NSColorPanel.shared.color)
    return ["third": third, "length": length, "name": name, "focused": focused, "grown": grown, "changed": changed, "visited": visited,
            "stop": shapes.clip(1).shape?.gradient?.stops.first?.color ?? []]
}

// MARK: - D what differs, and what a reset writes

row("D1") {
    var out: [String: Any] = [:]
    for (key, scales) in [("later", [1.0, 0.5]), ("first", [0.5, 1.0]), ("neither", [1.0, 1.0])] {
        let e = Editor(films: 2)
        for index in 0..<2 where scales[index] != 1 { patch(e, index, VideoPatch(scale: scales[index])) }
        fresh(e)
        e.select(e.clips)
        let before = e.header("video.transform")
        if before[0] == "Reset" { pressHeader(e.section("video.transform")) }
        out[key] = ["before": before, "after": e.header("video.transform"), "undo": e.undo,
                    "scales": [e.video(0).scale, e.video(1).scale]] as [String: Any]
        e.end()
    }
    return out
}
row("D2") {
    let e = Editor(films: 2)
    defer { e.end() }
    // Only the second differs: the first is not written.
    patch(e, 0, VideoPatch(x: 5))
    patch(e, 1, VideoPatch(x: 9, scale: 0.5))
    fresh(e)
    e.select(e.clips)
    let first = e.clip(0)
    let live = reset(e.rowView("Scale", "video.transform"))
    return ["live": live, "scale": e.video(1).scale, "x": [e.video(0).x, e.video(1).x],
            "untouched": e.clip(0) == first, "undo": e.undo,
            "grey": menuItem(e.rowView("Scale", "video.transform"))?.isEnabled == false]
}
row("D3") {
    // A shadow's Blur over a clip with no shadow and one with.
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 1, VideoPatch(shadow: .some(ShadowProps(color: [1, 0, 0, 1], blur: 20))))
    fresh(e)
    e.select(e.clips)
    let live = reset(e.rowView("Blur", "video.shadow"))
    return ["live": live, "none": e.video(0).shadow == nil,
            "shadow": e.video(1).shadow == ShadowProps(color: [1, 0, 0, 1])]
}
row("D4") {
    // Spotlights off their own centers, which two crops put in two places.
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 0, VideoPatch(crop: CropInsets(l: 100), spotlight: .some(SpotlightProps(x: 5))))
    patch(e, 1, VideoPatch(crop: CropInsets(r: 60), spotlight: .some(SpotlightProps(x: 7))))
    fresh(e)
    e.select(e.clips)
    let live = reset(e.rowView("Center X", "video.spotlight"))
    return ["live": live, "x": [e.video(0).spotlight?.x ?? -1, e.video(1).spotlight?.x ?? -1],
            "want": [e.video(0).crop.regionShift.dx, e.video(1).crop.regionShift.dx],
            "grey": menuItem(e.rowView("Center X", "video.spotlight"))?.isEnabled == false]
}
/// Every key a movie's sections reset, off its default.
func busy(_ e: Editor, _ index: Int) {
    patch(e, index, VideoPatch(
        x: 12, y: 8, scale: 0.5, rotation: 5, opacity: 0.5, crop: CropInsets(l: 10), cornerRadius: 9,
        shadow: .some(ShadowProps(blur: 20)), color: ColorPatch(saturation: 0.4, exposure: 0.5),
        chroma: .some(ChromaProps(tolerance: 0.4)), filters: [FilterProps(kind: .sepia, amount: 0.4)],
        reflection: .some(ReflectionProps(gap: 6)), spotlight: .some(SpotlightProps(x: 4)),
        obscure: [ObscureProps(x: 9)], blend: .screen,
        motion: .some(MotionProps(inEdge: MotionEdge(kind: .pop, duration: T(1)))),
        look: .some(LookPatch(kind: .vivid)),
        wheels: ColorWheelsPatch(gain: ColorWheelPatch(master: 0.3)),
        curves: ColorCurvesPatch().setting(.red, .some([CurvePoint(x: 0, y: 0.1), CurvePoint(x: 1, y: 1)])),
        motionBlur: 0.4))
    patch(e, index, VideoPatch(stage: .some(StagePatch())))
    patch(e, index, VideoPatch(stage: .some(StagePatch(look: StageLookPatch(brightness: 2)))))
    patch(e, index, VideoPatch(hideSilent: .some(HideSilentProps(media: e.snapshot.media[0].id, preRoll: T(1)))))
    sound(e, index, AudioPatch(
        volume: 0.5, fadeIn: T(1), pan: 0.5, compressor: .some(CompressorProps()), noiseReduction: 0.4,
        fadeInShape: .sCurve, limiter: .some(LimiterProps()), isolation: 0.5,
        eq: .some(EqProps(band1: EqBandProps(gainDb: 4))), hum: .some(HumProps()), channels: .left,
        gate: .some(GateProps()), deEsser: .some(DeEsserProps()), voice: .some(VoiceProps(kind: VoiceKind.allCases[0])),
        leveller: .some(LevellerProps())))
    sound(e, index, AudioPatch(duck: .some(DuckProps())))
    patch(e, index, VideoPatch(cutout: .some(CutoutProps())))
    e.edit(.setSpeed(clip: e.clips[index], rate: 2, keepPitch: nil))
}
row("D5") {
    // Every section of two movies, only the second off its defaults: each Reset ends its own work.
    let e = Editor(films: 2)
    defer { e.end() }
    // The spans Hide While Silent reads, so a gate is taken.
    e.edit(.setMediaSpeech(media: e.snapshot.media[0].id, spans: [[T(1), T(2)]]))
    busy(e, 1)
    e.select(e.clips)
    var ids: [String] = []
    for tab in ClipSubTab.allCases {
        e.controller.inspector!.selectClipSubTab(tab)
        spin(0.05)
        ids += walk(e.controller.inspector!.view).compactMap { $0 as? InspectorSection }
            .filter { $0.header.subviews.contains { ($0 as? OptionButtonControl)?.toolTip != nil } }
            .map(\.id)
    }
    var shown: [String] = [], left: [String] = [], plain: [String] = []
    for id in Array(Set(ids)).sorted(by: >) {
        guard let section = e.section(id) else { continue }
        guard section.header.buttonTitle == "Reset" else { plain.append(id); continue }
        shown.append(id)
        pressHeader(section)
        if let after = e.section(id), after.header.buttonTitle != nil { left.append(id) }
    }
    // The one section an adjustment clip alone has.
    let grades = adjustments([0, 200])
    defer { grades.end() }
    let before = grades.header("video.qualifier")
    let live = menuItem(grades.section("video.qualifier").flatMap { section in
        walk(section).compactMap { $0 as? InspectorRowView }.first { menuItem($0) != nil }
    })?.isEnabled ?? false
    pressHeader(grades.section("video.qualifier"))
    return ["shown": shown, "left": left, "plain": plain, "grade": before, "grade_row": live,
            "grade_after": grades.header("video.qualifier")]
}
row("D6") {
    // The words where the first clip has nothing and the second something, and where a section
    // already speaks for them all.
    let e = Editor(films: 2)
    defer { e.end() }
    e.edit(.setMediaSpeech(media: e.snapshot.media[0].id, spans: [[T(1), T(2)]]))
    patch(e, 1, VideoPatch(
        filters: [FilterProps()], obscure: [ObscureProps()], hideSilent: .some(HideSilentProps(media: e.snapshot.media[0].id))))
    patch(e, 1, VideoPatch(cutout: .some(CutoutProps())))
    e.select(e.clips)
    var out: [String: Any] = [:]
    for id in ["video.filters", "video.obscure", "video.hide_silent", "video.cutout", "video.crop"] {
        out[id] = e.header(id)
    }
    return out
}
row("D7") {
    // 3D Look with one of the two filmed.
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 0, VideoPatch(stage: .some(StagePatch())))
    patch(e, 0, VideoPatch(stage: .some(StagePatch(look: StageLookPatch(brightness: 2)))))
    fresh(e)
    e.select(e.clips)
    let before = e.header("video.stage_look")
    pressHeader(e.section("video.stage_look"))
    return ["before": before, "after": e.header("video.stage_look"), "undo": e.undo,
            "brightness": e.video(0).stage?.brightness ?? -1, "unfilmed": e.video(1).stage == nil]
}
row("D8") {
    // One clip: Hide While Silent's Pre-roll goes back, and a row at its default still answers ops.
    let e = Editor(films: 1)
    defer { e.end() }
    e.edit(.setMediaSpeech(media: e.snapshot.media[0].id, spans: [[T(1), T(2)]]))
    patch(e, 0, VideoPatch(hideSilent: .some(HideSilentProps(media: e.snapshot.media[0].id, preRoll: T(1)))))
    fresh(e)
    e.select(e.clips)
    let live = reset(e.rowView("Pre-roll", "video.hide_silent"))
    return ["live": live, "back": e.video(0).hideSilent?.preRoll == HideSilentProps.defaultPreRoll,
            "on": e.video(0).hideSilent != nil,
            "grey": menuItem(e.rowView("Pre-roll", "video.hide_silent"))?.isEnabled == false,
            "ops": e.rowView("Scale", "video.transform")?.gutter.default?.ops().count ?? -1]
}
row("D9") {
    // The curve channel's own Reset, live for a later clip's channel.
    let e = Editor(films: 2)
    defer { e.end() }
    patch(e, 1, VideoPatch(curves: ColorCurvesPatch().setting(
        .red, .some([CurvePoint(x: 0, y: 0.1), CurvePoint(x: 1, y: 1)]))))
    e.select(e.clips)
    guard let picker = e.section("video.curves").flatMap({
        walk($0).compactMap { $0 as? CurveChannelPicker }.first
    }) else { return ["failed": "no picker"] }
    func enabled(_ index: Int) -> Bool {
        let box = picker.cellRect(index)
        let event = NSEvent.mouseEvent(
            with: .rightMouseDown, location: picker.convert(NSPoint(x: box.midX, y: box.midY), to: nil),
            modifierFlags: [], timestamp: 0, windowNumber: e.window.windowNumber, context: nil,
            eventNumber: 0, clickCount: 1, pressure: 1)!
        return picker.menu(for: event)?.items.first?.isEnabled ?? false
    }
    return ["channels": (0..<4).map(enabled)]
}
row("D10") {
    // Two rectangles, the second alone with a corner radius and a stroke of its own.
    let e = Editor()
    defer { e.end() }
    for index in 0..<2 {
        e.clips.append(e.made(.addShapeClip(
            track: e.track(index), at: 0, duration: T(5),
            shape: index == 0 ? ShapePatch(kind: .rectangle)
                : ShapePatch(kind: .rectangle, stroke: .some(StrokeProps(width: 9)), radius: 20))))
    }
    e.select(e.clips)
    var out: [String: Any] = [:]
    for id in ["shape.kind", "shape.stroke"] {
        let before = e.header(id)[0]
        pressHeader(e.section(id))
        out[id] = [before, e.header(id)[0]]
    }
    return out
}
row("F1") {
    func fades(_ patches: [AudioPatch], alsoShape: Bool = false) -> [String: Any] {
        let e = Editor(films: patches.count)
        defer { e.end() }
        for (index, one) in patches.enumerated() where !one.dictionary.isEmpty { sound(e, index, one) }
        fresh(e)
        e.select(e.clips)
        let before = e.header("audio.fades")
        if before[0] == "Reset" { pressHeader(e.section("audio.fades")) }
        return ["before": before, "after": e.header("audio.fades"), "undo": e.undo,
                "lengths": e.clips.indices.flatMap { [e.clip($0).audioProps.fadeIn, e.clip($0).audioProps.fadeOut] },
                "shapes": e.clips.indices.map { e.clip($0).audioProps.fadeInShape == .sCurve },
                "row": reset(e.rowView("In shape", "audio.fades")),
                "linear": e.clips.indices.allSatisfy { e.clip($0).audioProps.fadeInShape == .linear }]
    }
    return [
        "shape": fades([AudioPatch(fadeInShape: .sCurve)]),
        "both": fades([AudioPatch(fadeIn: T(1), fadeInShape: .sCurve)]),
        "out": fades([AudioPatch(fadeOut: T(1))]),
        "later": fades([AudioPatch(), AudioPatch(fadeOut: T(1))])]
}

// MARK: - T one current track

/// Two or three clips on their own tracks; what each command that takes the current track does.
func currents(_ e: Editor, _ ids: [UInt32], media: UInt32) -> [String: Any] {
    let names = Dictionary(uniqueKeysWithValues: e.snapshot.tracks.enumerated().map { ($1.id, $0) })
    func again() { e.doc.selection = Set(ids); e.controller.viewStateDidChange() }
    var out: [String: Any] = [:]
    again()
    let blank = NSMenuItem()
    e.controller.toggleTrackLocked(blank)
    out["lock"] = e.snapshot.tracks.first(where: \.locked).flatMap { names[$0.id] } ?? -1
    e.doc.undoManager?.undo()
    again()
    e.controller.selectAllClipsOnTrack(blank)
    out["all"] = Set(e.snapshot.clips.filter { e.doc.selection.contains($0.id) }.map { names[$0.track]! })
        .sorted()
    for (key, act) in [
        ("insert", { e.controller.insertMediaAtPlayhead(blank) }),
        ("overwrite", { e.controller.overwriteMediaAtPlayhead(blank) }),
        ("media_row", { (e.controller.inspector!.view as NSView).window?.makeFirstResponder(nil)
            e.controller.inspector!.select(.media)
            spin(0.05)
            let pane = Mirror(reflecting: e.controller.inspector!).children
                .compactMap { $0.value as? MediaPane }.first
                ?? (Mirror(reflecting: e.controller.inspector!).children.first { $0.label == "panes" }?
                    .value as? [InspectorTab: InspectorPane])?.values.compactMap { $0 as? MediaPane }.first
            pane?.place(media, insert: true) })
    ] as [(String, () -> Void)] {
        again()
        e.doc.selectedMedia = media
        e.doc.playhead = T(30)
        let known = Set(e.snapshot.clips.map(\.id))
        act()
        spin(0.05)
        out[key] = e.snapshot.clips.first { !known.contains($0.id) }.map { names[$0.track]! } ?? -1
        if out[key] as? Int != -1 { e.doc.undoManager?.undo() }
    }
    return out
}
row("T1") {
    let e = Editor()
    defer { e.end() }
    let film = e.media("film", film: true)
    // Added first, later on the timeline, behind.
    let late = e.add(media: film, track: e.track(0), at: 12)
    let early = e.add(media: film, track: e.track(1), at: 1)
    _ = e.track(2)
    fresh(e)
    var out = currents(e, [late, early], media: film)
    e.doc.selection = [late, early]
    e.doc.playhead = 0
    e.controller.closeGapAtPlayhead(nil)
    out["gap"] = [Double(e.snapshot.clip(late)!.start) / 600_000, Double(e.snapshot.clip(early)!.start) / 600_000]
    out["one"] = currents(e, [late], media: film)["lock"]!
    out["none"] = currents(e, [], media: film)["lock"]!
    return out
}
row("T2") {
    // Two that start together, the one behind made first.
    let e = Editor()
    defer { e.end() }
    let film = e.media("film", film: true)
    let back = e.add(media: film, track: e.track(0), at: 0)
    let front = e.add(media: film, track: e.track(2), at: 0)
    fresh(e)
    let out = currents(e, [back, front], media: film)
    // The same in an open nest.
    e.edit(.nest(clips: [back, front]))
    let nest = e.snapshot.nests[0]
    _ = e.tool("set_scope", ["nest": Int(nest.id)])
    let inside = e.snapshot
    e.doc.selection = Set(inside.clips.map(\.id))
    return out.merging([
        "nested": e.doc.scope != nil,
        "nest": inside.tracks.firstIndex { $0.id == e.doc.targetTrack } ?? -1,
        "nest_front": inside.tracks.lastIndex { track in inside.clips.contains { $0.track == track.id } } ?? -2,
    ]) { $1 }
}

// MARK: - S a selection set after an edit is on the screen

row("S1") {
    func switched(pieces: Bool) -> [String: Any] {
        let e = Editor(films: 2)
        defer { e.end() }
        let shot = e.clips[1], camera = e.snapshot.tracks[0].id
        if pieces { e.edit(.split(clips: [e.clips[0]], at: T(4))) }
        fresh(e)
        e.select([shot])
        let item = NSMenuItem()
        item.representedObject = NSNumber(value: camera)
        e.controller.switchAngle(item)
        spin(0.1)
        return ["count": e.doc.selection.count, "gone": e.snapshot.clip(shot) == nil,
                "timeline": e.controller.timeline!.selection == e.doc.selection,
                // With nothing selected it holds a sentence and no section.
                "inspector": walk(e.controller.inspector!.view).contains { $0 is InspectorSection },
                "undo": e.undo]
    }
    return ["one": switched(pieces: false), "two": switched(pieces: true)]
}

// MARK: - P a clip whose picture is off

func paint(_ e: Editor) -> Data {
    let view = e.controller.timeline!
    e.doc.selection = []
    e.controller.viewStateDidChange()
    e.window.layoutIfNeeded()
    let rep = view.bitmapImageRepForCachingDisplay(in: view.bounds)!
    view.cacheDisplay(in: view.bounds, to: rep)
    return rep.tiffRepresentation!
}
let presets = MotionProps(
    inEdge: MotionEdge(kind: .fade, duration: T(1)), out: MotionEdge(kind: .pop, duration: T(1)),
    during: MotionDuring(kind: .pulse))
let noMotion = VideoPatch(motion: .some(nil))
/// The Clip menu's picture commands: whether each is on, and whether each changes the project.
func commands(_ e: Editor, _ ids: [UInt32]) -> [String: Any] {
    var on: [String: Bool] = [:], wrote: [String: Bool] = [:]
    for (name, selector, tag) in [
        ("in", #selector(EditorViewController.setMotionIn(_:)), 2),
        ("out", #selector(EditorViewController.setMotionOut(_:)), 2),
        ("during", #selector(EditorViewController.setMotionDuring(_:)), 1),
        ("film", #selector(EditorViewController.toggleFilmIn3D(_:)), 0),
        ("look", #selector(EditorViewController.setLook(_:)), 3),
        ("cutout", #selector(EditorViewController.toggleRemoveBackground(_:)), 0),
        ("preview", #selector(EditorViewController.previewClipMotion(_:)), 0),
    ] as [(String, Selector, Int)] {
        e.doc.selection = Set(ids)
        e.controller.viewStateDidChange()
        let item = NSMenuItem(title: name, action: selector, keyEquivalent: "")
        item.tag = tag
        on[name] = e.controller.validateUserInterfaceItem(item)
        guard name != "preview" else { continue }  // it plays
        let before = e.doc.project
        _ = e.controller.perform(selector, with: item)
        spin(0.02)
        wrote[name] = e.doc.project !== before
        if e.doc.project !== before { e.doc.undoManager?.undo() }
    }
    return ["on": on, "wrote": wrote]
}
row("P1") {
    // The strips, with the presets and without, the picture on and off.
    let e = Editor(films: 1)
    defer { e.end() }
    func pair() -> Bool {
        patch(e, 0, VideoPatch(motion: .some(presets)))
        let marked = paint(e)
        patch(e, 0, noMotion)
        return marked != paint(e)
    }
    let on = pair()
    e.edit(.setEnabled(clip: e.clips[0], video: false))
    let off = pair()
    e.edit(.setEnabled(clip: e.clips[0], video: true))
    return ["on": on, "off": off, "back": pair()]
}
row("P2") {
    // The action lane's wedges, beside a fade it keeps.
    let e = Editor(films: 1)
    defer { e.end() }
    patch(e, 0, VideoPatch(motion: .some(presets)))
    sound(e, 0, AudioPatch(fadeIn: T(1)))
    e.edit(.detachAudio(clip: e.clips[0]))
    let half = e.snapshot.clips.first { !$0.enabled.video }!
    e.select([half.id])
    guard let lane = walk(e.controller.view).compactMap({ $0 as? ActionLaneView }).first
    else { return ["failed": "no lane"] }
    let box = CGRect(x: 0, y: 0, width: 300, height: 30)
    let sound = lane.decor(half, in: box), picture = lane.decor(e.clip(0), in: box)
    return ["sound": sound.wedgeIn != nil || sound.wedgeOut != nil, "fade": sound.fadeIn != nil,
            "picture": picture.wedgeIn != nil && picture.wedgeOut != nil]
}
row("P3") {
    let e = Editor(films: 1)
    defer { e.end() }
    patch(e, 0, VideoPatch(motion: .some(presets)))
    let whole = commands(e, e.clips)
    e.edit(.detachAudio(clip: e.clips[0]))
    let half = e.snapshot.clips.first { !$0.enabled.video }!.id
    let sound = commands(e, [half])
    // Both halves: the picture's alone is written.
    e.doc.selection = [e.clips[0], half]
    let item = NSMenuItem()
    item.tag = 4
    let before = e.snapshot.clip(half)
    fresh(e)
    e.controller.setMotionIn(item)
    spin(0.05)
    let both = e.video(0).motion?.inEdge?.kind != .fade && e.snapshot.clip(half) == before
    // A title switched off.
    let title = e.made(.addTextClip(track: e.track(3), at: 0, duration: T(5), text: nil))
    let shown = commands(e, [title])["on"] as? [String: Bool]
    e.edit(.setEnabled(clip: title, video: false))
    return ["whole": whole, "sound": sound, "both": both, "undo": e.undo, "title": shown?["in"] ?? false,
            "title_off": (commands(e, [title])["on"] as? [String: Bool])?["in"] ?? true]
}
row("P4") {
    // The inspector keeps what is stored, and its own buttons.
    let e = Editor(films: 1)
    defer { e.end() }
    patch(e, 0, VideoPatch(motion: .some(presets)))
    patch(e, 0, VideoPatch(cutout: .some(CutoutProps())))
    func preview() -> Bool? {
        e.section("video.motion").flatMap { section in
            walk(section).compactMap { $0 as? OptionButtonControl }.first { button in
                button.toolTip?.hasPrefix("Play the clip in a loop") == true
            }.map { $0.alphaValue == 1 }
        }
    }
    e.select(e.clips)
    let live = preview()
    e.edit(.detachAudio(clip: e.clips[0]))
    let half = e.snapshot.clips.first { !$0.enabled.video }!.id
    e.select([half])
    let sections = ["video.motion", "video.look", "video.cutout", "video.stage_camera"].map { e.section($0) != nil }
    let dimmed = preview()
    // A picture whose one mask cannot be made (its file is not there), switched off.
    e.edit(.addMedia(descriptor: MediaDescriptor(
        path: "/nowhere/still.png", kind: .image, duration: 0, width: 640, height: 360,
        fps: .thirty, hasVideo: false, hasAudio: false)))
    let still = e.add(media: e.snapshot.media.map(\.id).max()!, track: e.track(4), at: 0)
    e.edit(.setVideo(clips: [still], patch: VideoPatch(cutout: .some(CutoutProps()))))
    e.edit(.setEnabled(clip: still, video: false))
    e.select([still])
    waitUntil(5) { if case .failed = CutoutStatus.status(of: still, in: e.doc).state { return true } else { return false } }
    let status = "\(CutoutStatus.status(of: still, in: e.doc).state)"
    let analyze = e.controller.validateUserInterfaceItem(NSMenuItem(
        title: "", action: #selector(EditorViewController.analyzeCutoutNow(_:)), keyEquivalent: ""))
    e.select([half])
    e.controller.importLUT(nil)
    waitUntil(5) { e.window.attachedSheet != nil }
    let panel = e.window.attachedSheet is NSOpenPanel
    if let sheet = e.window.attachedSheet { e.window.endSheet(sheet) }
    return ["live": live ?? false, "dimmed": dimmed ?? true, "sections": sections, "panel": panel,
            "analyze": analyze, "status": status]
}

// MARK: - B what is behind a blended clip

/// The Transform section's blend note for the clip selected.
func note(_ e: Editor, _ id: UInt32) -> String {
    e.select([id])
    guard let section = e.section("video.transform") else { return "no section" }
    return walk(section).compactMap { $0 as? InspectorNoteLabel }.filter { !$0.isHidden }
        .map(\.stringValue).first { $0.hasPrefix("Nothing behind") } ?? ""
}
/// The middle of the frame at 1 s, 0…255.
func middle(_ e: Editor) -> [Int] {
    let answer = e.tool("render_frame", ["t": Int(T(1))])
    guard let path = answer["path"] as? String ?? (answer["text"] as? String).flatMap({ text in
        text.range(of: "/").map { String(text[$0.lowerBound...]).trimmingCharacters(in: CharacterSet(charactersIn: ". \n")) }
    }), let data = try? Data(contentsOf: URL(fileURLWithPath: path)),
        let rep = NSBitmapImageRep(data: data),
        let color = rep.colorAt(x: rep.pixelsWide / 2, y: rep.pixelsHigh / 2)
    else {
        FileHandle.standardError.write(Data("NO FRAME \(answer)\n".utf8))
        return [-1]
    }
    return [color.redComponent, color.greenComponent, color.blueComponent].map { Int(($0 * 255).rounded()) }
}
/// A white rectangle over the whole black canvas, on Multiply, in front of an empty track.
func blended() -> (Editor, UInt32) {
    let e = Editor()
    let front = e.track(1)
    let id = e.made(.addShapeClip(
        track: front, at: 0, duration: T(5),
        shape: ShapePatch(kind: .rectangle, width: 640, height: 360, fill: .some([1, 1, 1, 1]))))
    e.edit(.setVideo(clips: [id], patch: VideoPatch(blend: .multiply)))
    return (e, id)
}
func plate(_ e: Editor, _ track: UInt32) -> UInt32 {
    e.made(.addShapeClip(
        track: track, at: 0, duration: T(5),
        shape: ShapePatch(kind: .rectangle, width: 640, height: 360, fill: .some([1, 1, 1, 1]))))
}
row("B1") {
    let (e, id) = blended()
    defer { e.end() }
    let back = e.track(0)
    let empty = [note(e, id), "\(middle(e))"]
    let sound = e.add(media: e.media("song", film: false), track: back, at: 0)
    let song = [note(e, id), "\(middle(e))"]
    e.edit(.delete(clips: [sound]))
    let white = plate(e, back)
    let picture = [note(e, id), "\(middle(e))"]
    e.edit(.setTrack(track: back, matte: .alpha))
    let matte = note(e, id)
    e.edit(.setTrack(track: back, matte: TrackMatte.none))
    e.edit(.setTrack(track: back, hidden: true))
    let hidden = note(e, id)
    e.edit(.setTrack(track: back, hidden: false))
    e.edit(.setEnabled(clip: white, video: false))
    return ["empty": empty, "song": song, "picture": picture, "matte": matte, "hidden": hidden,
            "off": note(e, id)]
}
row("B2") {
    // Adjustment clips: what each does to black, and what the note makes of it.
    let (e, id) = blended()
    defer { e.end() }
    let grade = e.made(.addAdjustmentClip(track: e.track(0), at: 0, duration: T(5)))
    var out: [String: Any] = [:]
    let red = ColorCurvesPatch().setting(.red, .some([CurvePoint(x: 0, y: 0.4), CurvePoint(x: 1, y: 1)]))
    let gamma = ColorCurvesPatch().setting(
        .master, .some([CurvePoint(x: 0, y: 0), CurvePoint(x: 0.5, y: 0.8), CurvePoint(x: 1, y: 1)]))
    let cases: [(String, VideoPatch)] = [
        ("neutral", VideoPatch()), ("exposure", VideoPatch(color: ColorPatch(exposure: 1))),
        ("highlights", VideoPatch(color: ColorPatch(highlights: 0.8, whites: 0.5))),
        ("contrast_up", VideoPatch(color: ColorPatch(contrast: 0.5))),
        ("temperature", VideoPatch(color: ColorPatch(temperature: 0.8, tint: 0.5))),
        ("gain", VideoPatch(wheels: ColorWheelsPatch(gain: ColorWheelPatch(master: 0.8)))),
        ("gamma", VideoPatch(wheels: ColorWheelsPatch(gamma: ColorWheelPatch(master: 0.8)))),
        ("curve", VideoPatch(curves: gamma)),
        ("sepia", VideoPatch(filters: [FilterProps(kind: .sepia, amount: 1)])),
        ("brightness", VideoPatch(color: ColorPatch(brightness: 0.3))),
        ("contrast", VideoPatch(color: ColorPatch(contrast: -0.6))),
        ("shadows", VideoPatch(color: ColorPatch(shadows: 0.9))),
        ("blacks", VideoPatch(color: ColorPatch(blacks: 0.9))),
        ("fade", VideoPatch(color: ColorPatch(fade: 1))),
        ("lift", VideoPatch(wheels: ColorWheelsPatch(lift: ColorWheelPatch(master: 0.6)))),
        ("red", VideoPatch(curves: red)),
        ("invert", VideoPatch(filters: [FilterProps(kind: .invert, amount: 1)])),
        ("faded", VideoPatch(look: .some(LookPatch(kind: .faded)))),
    ]
    for (name, change) in cases {
        if !change.dictionary.isEmpty { e.edit(.setVideo(clips: [grade], patch: change)) }
        out[name] = [note(e, id) == "" ? "no note" : "note", middle(e).allSatisfy { $0 == 0 } ? "black" : "lit"]
        if !change.dictionary.isEmpty { e.doc.undoManager?.undo() }
    }
    return out
}
row("B3") {
    // An action that ends on a grade that lifts black; one that moves something else.
    let (e, id) = blended()
    defer { e.end() }
    let grade = e.made(.addAdjustmentClip(track: e.track(0), at: 0, duration: T(5)))
    e.edit(.addAction(clip: grade, at: T(1), duration: T(1)))
    guard let action = e.snapshot.clip(grade)?.actions.first?.id else { return ["failed": "no action"] }
    e.edit(.setActionEnd(clip: grade, action: action, patch: ActionPatch(video: VideoPatch(opacity: 0.5))))
    let other = note(e, id)
    e.edit(.setActionEnd(
        clip: grade, action: action, patch: ActionPatch(video: VideoPatch(color: ColorPatch(fade: 1)))))
    return ["other": other != "", "fade": note(e, id)]
}
row("B4") {
    // Nests: one of sound alone, one with a picture, one whose picture is on a hidden track.
    func nested(_ make: (Editor) -> Void) -> String {
        let (e, id) = blended()
        defer { e.end() }
        let known = Set(e.snapshot.clips.map(\.id))
        make(e)
        e.edit(.nest(clips: e.snapshot.clips.map(\.id).filter { !known.contains($0) }))
        return e.snapshot.nests.count == 1 ? note(e, id) : "not nested"
    }
    return [
        "sound": nested { e in _ = e.add(media: e.media("song", film: false), track: e.track(0), at: 0) },
        "picture": nested { e in _ = plate(e, e.track(0)) },
        "off": nested { e in e.edit(.setEnabled(clip: plate(e, e.track(0)), video: false)) }]
}
row("B5") {
    // The blended clip not drawn itself: no note about black that nobody sees.
    let (e, id) = blended()
    defer { e.end() }
    let front = e.track(1)
    let shown = note(e, id)
    e.edit(.setTrack(track: front, hidden: true))
    let hidden = note(e, id)
    e.edit(.setTrack(track: front, hidden: false))
    e.edit(.setTrack(track: front, matte: .luma))
    let matte = note(e, id)
    e.edit(.setTrack(track: front, matte: TrackMatte.none))
    e.edit(.setEnabled(clip: id, video: false))
    return ["shown": shown, "hidden": hidden, "matte": matte, "off": note(e, id)]
}

// MARK: - O Add Media…'s panel

row("O1") {
    let e = Editor()
    defer { e.end() }
    guard let project = UTType(ProjectDocument.projectTypeIdentifier) else {
        return ["failed": "macOS does not know the project type here"]
    }
    e.controller.addMediaFiles(nil)
    waitUntil(5) { e.window.attachedSheet != nil }
    guard let panel = e.window.attachedSheet as? NSOpenPanel else { return ["failed": "no panel"] }
    let types = panel.allowedContentTypes
    e.window.endSheet(panel)
    return ["listed": types.map(\.identifier).sorted(), "project": types.contains(project),
            "parents": types.filter { project.conforms(to: $0) }.map(\.identifier),
            "opens": ProjectDocument.readableTypes.first ?? ""]
}
