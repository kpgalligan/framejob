// A number field writes only what was typed in it (spec §11 #746, #728, #729), on the real
// inspector and the real sheets. Built by `number_fields_proof.py` over app/Sources through
// swift_build.py; it prints one JSON object per row and decides nothing.
//
// Runs: number_fields_probe <scratch folder> [R1,S1,…]
//
// Typing goes through the window's own field editor, a character at a time
// (`insertText`), which is what sends `controlTextDidChange`; leaving a field is
// `makeFirstResponder(nil)`, which is what Tab and a click elsewhere come to; a
// button or a popup is its own action sent to its own target. It names no symbol
// the base lacks, so the same source builds against the base tree.
import AppKit

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

let scratch = URL(fileURLWithPath: CommandLine.arguments[1])
let wanted = Set(
    CommandLine.arguments.count > 2 ? CommandLine.arguments[2].split(separator: ",").map(String.init) : [])

func say(_ row: String, _ fields: [String: Any]) {
    var line = fields
    line["row"] = row
    let data = try! JSONSerialization.data(withJSONObject: line, options: [.sortedKeys])
    print(String(decoding: data, as: UTF8.self))
    fflush(stdout)
}
func spin(_ seconds: Double) { RunLoop.main.run(until: Date().addingTimeInterval(seconds)) }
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

// MARK: - The editor

/// A 30 fps project: tracks 1–4 hold clips V (a 10 s film with sound), W (another), M and N
/// (microphones), each at 2 s. No file exists; nothing here reads one.
final class Editor {
    let doc = ProjectDocument()
    let controller: EditorViewController
    let window: NSWindow
    private let keep: NSWindowController
    var clips: [UInt32] = []

    init() {
        doc.performGroupedEdit(
            "Tracks", [.addTrack(index: 1), .addTrack(index: 2), .addTrack(index: 3)])
        doc.performGroupedEdit(
            "Media",
            ["V", "W", "M", "N"].map { name in
                let film = name == "V" || name == "W"
                return .addMedia(
                    descriptor: MediaDescriptor(
                        path: "/nowhere/\(name).mov", kind: film ? .video : .audio,
                        duration: T(10), width: film ? 1920 : 0, height: film ? 1080 : 0,
                        fps: .thirty, hasVideo: film, hasAudio: true))
            })
        let made = doc.project.snapshot
        doc.performGroupedEdit(
            "Clips",
            zip(made.tracks, made.media).map { .addClip(track: $0.id, media: $1.id, at: T(2)) })
        let placed = doc.project.snapshot.clips
        clips = made.tracks.compactMap { track in placed.first { $0.track == track.id }?.id }
        controller = EditorViewController(document: doc)
        window = OffWindow(
            contentRect: NSRect(x: -20000, y: -20000, width: 1440, height: 900),
            styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
        window.contentViewController = controller
        window.setFrame(NSRect(x: -20000, y: -20000, width: 1440, height: 900), display: false)
        keep = NSWindowController(window: window)
        doc.addWindowController(keep)
        // Never ordered in: a sheet then attaches at once, and no window is seen.
        spin(0.4)
    }

    var clip: ClipSnapshot { doc.project.snapshot.clip(clips[0])! }
    var undo: String { doc.undoManager?.canUndo == true ? doc.undoManager!.undoActionName : "" }
    func clearUndo() { doc.undoManager?.removeAllActions() }
    func edit(_ name: String, _ op: ReelOp) { doc.performGroupedEdit(name, [op]) }

    /// `clips[0]` selected, the Clip tab's `sectionID` open: its row labelled `label`.
    func inspectorRow(_ label: String, in sectionID: String) -> NSView? {
        doc.selection = [clips[0]]
        controller.inspector!.select(.clip)
        controller.viewStateDidChange()
        spin(0.2)
        for tab in [ClipSubTab.picture, .clip] {
            controller.inspector!.selectClipSubTab(tab)
            spin(0.2)
            guard let section = walk(controller.inspector!.view)
                .compactMap({ $0 as? InspectorSection }).first(where: { $0.id == sectionID })
            else { continue }
            section.reveal()
            spin(0.2)
            return walk(section).compactMap { $0 as? InspectorRowView }.first { row in
                row.arrangedSubviews.contains { ($0 as? InspectorRowLabel)?.stringValue == label }
            }
        }
        return nil
    }

    /// The sheet `make` presents, once it is attached.
    func sheet<S: NSViewController>(_ made: S) -> (S, NSWindow)? {
        controller.presentAsSheet(made)
        guard waitUntil(3, { self.window.attachedSheet?.contentViewController === made }),
            let window = window.attachedSheet
        else { return nil }
        return (made, window)
    }

    func end() {
        if let sheet = window.attachedSheet { window.endSheet(sheet) }
        doc.undoManager?.removeAllActions()
        doc.removeWindowController(keep)
    }
}

// MARK: - Hands

func input(_ view: NSView) -> NSTextField? {
    walk(view).compactMap { $0 as? NSTextField }.first { $0.isEditable }
}
/// A sheet's own number fields, top to bottom.
func fields(_ sheet: NSViewController) -> [NSTextField] {
    walk(sheet.view).compactMap { $0 as? NSTextField }.filter { $0.isEditable }
}
func editorText(_ field: NSTextField) -> String { field.currentEditor()?.string ?? field.stringValue }

/// `text` typed over all the field holds; what it reads after each character.
@discardableResult
func type(_ text: String, in field: NSTextField) -> [String] {
    if field.currentEditor() == nil { field.window?.makeFirstResponder(field) }
    guard let editor = field.currentEditor() as? NSTextView else { return ["no field editor"] }
    editor.selectAll(nil)
    if text.isEmpty { editor.insertText("", replacementRange: editor.selectedRange()) }
    return text.map { character in
        editor.insertText(
            String(character), replacementRange: NSRange(location: NSNotFound, length: 0))
        return editorText(field)
    }
}
@discardableResult
func leave(_ field: NSTextField) -> Bool { field.window?.makeFirstResponder(nil) ?? false }

func press(_ action: String, _ sheet: NSViewController) -> Bool {
    guard let button = walk(sheet.view).compactMap({ $0 as? NSButton })
        .first(where: { $0.action == NSSelectorFromString(action) }), button.isEnabled
    else { return false }
    return NSApp.sendAction(button.action!, to: button.target, from: button)
}
/// Popup `index` set to its next item and back: two changes of another control.
func flip(_ sheet: NSViewController, popup index: Int) -> Bool {
    let popups = walk(sheet.view).compactMap { $0 as? NSPopUpButton }
        .filter { !$0.pullsDown && $0.numberOfItems > 1 }
    guard popups.indices.contains(index) else { return false }
    let popup = popups[index], was = popup.indexOfSelectedItem
    for item in [was == 0 ? 1 : 0, was] {
        popup.selectItem(at: item)
        _ = NSApp.sendAction(popup.action!, to: popup.target, from: popup)
    }
    return true
}
func tick(_ sheet: NSViewController, _ title: String) -> Bool {
    guard let box = walk(sheet.view).compactMap({ $0 as? NSButton }).first(where: { $0.title == title })
    else { return false }
    box.state = box.state == .on ? .off : .on
    return NSApp.sendAction(box.action!, to: box.target, from: box)
}
func labels(_ sheet: NSViewController) -> String {
    walk(sheet.view).compactMap { $0 as? NSTextField }.filter { !$0.isEditable }
        .map(\.stringValue).joined(separator: " | ")
}

func row(_ name: String, _ body: (Editor) -> [String: Any]) {
    guard wanted.isEmpty || wanted.contains(name) else { return }
    let editor = Editor()
    guard editor.clips.count == 4 else { return say(name, ["failed": "the fixture has no clips"]) }
    editor.clearUndo()
    say(name, body(editor))
    editor.end()
}

// MARK: - The inspector

/// Rate on a clip fitted to 30 s (×0.3333…), and `act` done to it.
func rate(_ e: Editor, _ act: (NSTextField) -> Void) -> [String: Any] {
    e.edit("Fit", .setSpeed(clip: e.clips[0], duration: T(30)))
    e.clearUndo()
    let before = e.clip
    guard let row = e.inspectorRow("Rate", in: "video.speed"), let field = input(row) else {
        return ["failed": "no Rate field"]
    }
    let rest = field.stringValue
    e.window.makeFirstResponder(field)
    let focused = editorText(field)
    act(field)
    spin(0.1)
    return [
        "rest": rest, "focused": focused, "after": field.stringValue, "before_speed": before.speed,
        "speed": e.clip.speed, "before_duration": before.duration, "duration": e.clip.duration,
        "undo": e.undo,
    ]
}
row("R1") { e in rate(e) { leave($0) } }
row("R2") { e in
    rate(e) { field in
        let editor = field.currentEditor() as! NSTextView
        editor.doCommand(by: #selector(NSResponder.insertNewline(_:)))
    }
}
row("R3") { e in rate(e) { type("0.5", in: $0); leave($0) } }
row("R4") { e in rate(e) { type("0.33", in: $0); type("0.3", in: $0); leave($0) } }
// A second visit after a typed value: the first visit's text is not remembered.
row("R5") { e in
    rate(e) { field in
        leave(field)
        type("0.25", in: field)
        leave(field)
        type("0.33", in: field)
        leave(field)
    }
}
// X, then the clip moved by something else while the field has the focus.
row("R6") { e in
    guard let row = e.inspectorRow("Position X", in: "video.transform"), let field = input(row) else {
        return ["failed": "no X field"]
    }
    e.window.makeFirstResponder(field)
    let focused = editorText(field)
    e.edit("Drag", .setVideo(clips: [e.clips[0]], patch: VideoPatch(x: 240)))
    spin(0.1)
    let held = field.currentEditor() != nil
    leave(field)
    spin(0.1)
    return [
        "focused": focused, "held": held, "x": e.clip.videoProps.x, "undo": e.undo,
        "after": field.stringValue,
    ]
}
// In, the same: the clip moved a second later.
func timing(_ e: Editor, _ act: (NSTextField) -> Void) -> [String: Any] {
    guard let row = e.inspectorRow("In", in: "clip.timing"), let field = input(row) else {
        return ["failed": "no In field"]
    }
    e.window.makeFirstResponder(field)
    let focused = editorText(field)
    act(field)
    leave(field)
    spin(0.1)
    return [
        "focused": focused, "start": e.clip.start, "duration": e.clip.duration, "undo": e.undo,
        "after": field.stringValue,
    ]
}
row("R7") { e in
    // Trimmed at the front first, so the file has something before the clip to be pulled back to.
    e.edit("Trim", .trimStart(clip: e.clips[0], to: T(3)))
    e.clearUndo()
    return timing(e) { _ in
        e.edit("Drag", .moveClip(clips: [e.clips[0]], delta: T(1)))
        spin(0.1)
    }
}
row("R8") { e in timing(e) { type("3", in: $0) } }

// MARK: - Speed, Retime Range and Speed Ramp

/// The Speed sheet on a clip fitted to 7 s (×1.428571…), its field focused as it opens.
func speed(_ e: Editor, _ act: (SpeedSheetController, NSTextField) -> [String: Any]) -> [String: Any] {
    e.edit("Fit", .setSpeed(clip: e.clips[0], duration: T(7)))
    e.clearUndo()
    let before = e.clip
    guard let (sheet, window) = e.sheet(
        SpeedSheetController(document: e.doc, clips: [e.clips[0]])),
        let field = fields(sheet).first
    else { return ["failed": "no Speed sheet"] }
    window.makeFirstResponder(field)
    var out: [String: Any] = ["shown": editorText(field)]
    out.merge(act(sheet, field)) { _, new in new }
    out["pressed"] = press("applyClicked:", sheet)
    spin(0.1)
    out["text_after"] = editorText(field)
    out["before_speed"] = before.speed
    out["before_duration"] = before.duration
    out["speed"] = e.clip.speed
    out["duration"] = e.clip.duration
    out["keep_pitch"] = e.clip.audioProps.keepPitch
    out["undo"] = e.undo
    return out
}
row("S1") { e in speed(e) { _, _ in [:] } }
row("S2") { e in speed(e) { _, field in ["left": leave(field), "text": field.stringValue] } }
row("S3") { e in speed(e) { sheet, _ in ["ticked": tick(sheet, "Preserve pitch")] } }
row("S4") { e in speed(e) { _, field in ["typed": type("1.25", in: field)] } }
row("S5") { e in
    speed(e) { sheet, field in
        type("2000", in: field)
        let left = leave(field)
        let text = field.stringValue
        type("", in: field)
        let blank = leave(field)
        type("abc", in: field)
        return ["left": left, "text": text, "left_blank": blank, "left_words": leave(field)]
    }
}
// Too fast for the clip's sound, so Apply asks and the sheet stays up: the field says what it asks.
row("S6") { e in speed(e) { _, field in ["typed": type("2000", in: field)] } }
row("S7") { e in speed(e) { _, field in ["typed": type("0.5x", in: field)] } }
row("S8") { e in speed(e) { _, field in ["typed": type("1.23456", in: field)] } }

func retime(_ e: Editor) -> [String: Any] {
    e.doc.inOutRange = (start: T(4), end: T(8))
    guard let (sheet, _) = e.sheet(
        RetimeSheetController(document: e.doc, range: (from: T(4), to: T(8)))),
        let field = fields(sheet).first
    else { return ["failed": "no Retime sheet"] }
    let typed = type("0.5", in: field)
    let pressed = press("applyClicked:", sheet)
    spin(0.1)
    return [
        "typed": typed, "pressed": pressed, "undo": e.undo,
        "speeds": e.doc.project.snapshot.clips.filter { $0.start == T(4) }.map(\.speed),
        "decimal": Locale.current.decimalSeparator ?? "",
    ]
}
row("T1", retime)
row("L1", retime)

/// The Speed Ramp sheet over the whole clip, `text` typed in Rate.
func ramp(_ e: Editor, _ text: String, shape: String? = nil) -> [String: Any] {
    guard let (sheet, _) = e.sheet(
        SpeedRampSheetController(document: e.doc, clip: e.clips[0], span: nil)),
        let field = fields(sheet).first
    else { return ["failed": "no Speed Ramp sheet"] }
    if let shape, let popup = walk(sheet.view).compactMap({ $0 as? NSPopUpButton })
        .first(where: { $0.itemArray.contains { $0.representedObject as? String == shape } })
    {
        popup.select(popup.itemArray.first { $0.representedObject as? String == shape })
        _ = NSApp.sendAction(popup.action!, to: popup.target, from: popup)
    }
    let typed = type(text, in: field)
    let readout = labels(sheet)
    let pressed = press("applyClicked:", sheet)
    spin(0.1)
    return [
        "typed": typed, "readout": readout, "pressed": pressed, "undo": e.undo,
        "end": e.clip.actions.sorted { $0.start < $1.start }.first?.end.speed ?? -1,
    ]
}
row("U1") { e in ramp(e, "0.5") }
row("U2") { e in ramp(e, ".25") }
row("U3") { e in
    // Trimmed to 2 s, so the file has enough left to play faster.
    e.edit("Trim", .trimEnd(clip: e.clips[0], to: T(4)))
    e.clearUndo()
    return ramp(e, "1.5", shape: "speed_burst")
}

// MARK: - The sheets that pull a number back

/// `text` typed in field `index`, the field left, popup `popup` changed twice.
func pulled(_ e: Editor, _ made: NSViewController, field index: Int, _ text: String, popup: Int?)
    -> [String: Any]
{
    guard let (sheet, _) = e.sheet(made), fields(sheet).indices.contains(index) else {
        return ["failed": "no sheet or field"]
    }
    let field = fields(sheet)[index]
    let shown = field.stringValue
    type(text, in: field)
    // Another control first, while the field is still being typed in.
    let flipped = popup.map { flip(sheet, popup: $0) } ?? true
    let kept = editorText(field)
    let left = leave(field)
    let after = field.stringValue
    if let popup { _ = flip(sheet, popup: popup) }
    return [
        "shown": shown, "kept": kept, "flipped": flipped, "left": left, "after": after,
        "again": field.stringValue,
    ]
}
row("P1") { e in
    e.doc.selection = Set(e.clips)
    return pulled(e, SwitchSpeakerSheetController(document: e.doc), field: 0, "45", popup: 0)
}
row("P2") { e in
    pulled(
        e, FollowSubjectSheetController(document: e.doc, clips: [e.clips[0]]) { _, _ in },
        field: 0, "900", popup: 0)
}
row("P3") { e in
    pulled(e, VerticalVersionSheetController(document: e.doc) { _ in }, field: 0, "900", popup: 0)
}
row("P4") { e in
    pulled(e, AutoZoomSheetController(document: e.doc, clips: [e.clips[0]]), field: 0, "9", popup: nil)
}
row("P5") { e in
    pulled(
        e, SpeedUpTypingSheetController(document: e.doc, clips: [e.clips[0]]), field: 0, "50",
        popup: nil)
}
// Follow Subject, Center (which analyses nothing), 900 typed, another control changed twice, then
// the button with the field still being typed in: the scale it stores.
row("P6") { e in
    guard let (sheet, _) = e.sheet(
        FollowSubjectSheetController(document: e.doc, clips: [e.clips[0]]) { _, _ in }),
        let field = fields(sheet).first
    else { return ["failed": "no sheet"] }
    let popups = walk(sheet.view).compactMap { $0 as? NSPopUpButton }
    popups[0].selectItem(withTitle: "Center")
    _ = NSApp.sendAction(popups[0].action!, to: popups[0].target, from: popups[0])
    type("900", in: field)
    _ = flip(sheet, popup: 0)
    let pressed = press("followClicked:", sheet)
    spin(0.1)
    return ["pressed": pressed, "scale": e.clip.videoProps.scale, "undo": e.undo]
}

// MARK: - The sheets that hold it

row("H1") { e in
    guard let input = SilenceDetector.read(from: e.doc), let (sheet, _) = e.sheet(
        SilenceSheetController(document: e.doc, editor: e.controller, input: input)),
        let field = fields(sheet).first
    else { return ["failed": "no Remove Silences sheet"] }
    let shown = field.stringValue
    type("45", in: field)
    let left = leave(field)
    let flipped = flip(sheet, popup: 0)
    let kept = editorText(field)
    let again = leave(field)
    type("1.25", in: field)
    return [
        "shown": shown, "left": left, "flipped": flipped, "kept": kept, "left_again": again,
        "left_good": leave(field), "after": field.stringValue,
    ]
}

/// Each of `texts` typed over the last in field `index`: what the field reads once left, or
/// "refused" when it cannot be.
func readings(_ e: Editor, _ made: NSViewController, field index: Int, _ texts: [String])
    -> [String: Any]
{
    guard let (sheet, _) = e.sheet(made), fields(sheet).indices.contains(index) else {
        return ["failed": "no sheet or field"]
    }
    let field = fields(sheet)[index]
    var out: [String: String] = [:]
    for text in texts {
        type(text, in: field)
        out[text] = leave(field) ? field.stringValue : "refused"
    }
    return ["read": out]
}
let rates = [
    "0.5", "0,5", "0.333", "0,333", ".5", "1.234", "1,234", "1.500", "1,500", "1,000", "1.000",
    "2x", "×2", "3 X", "50%", "2s", "0x10", "1.2.3", "2-3", " 4 ", "+", "",
]
func ratesRead(_ e: Editor) -> [String: Any] {
    readings(e, SpeedSheetController(document: e.doc, clips: [e.clips[0]]), field: 0, rates)
}
row("N1", ratesRead)
row("L2", ratesRead)
row("L3", ratesRead)
row("N2") { e in
    e.doc.selection = Set(e.clips)
    return readings(
        e, SwitchSpeakerSheetController(document: e.doc), field: 1, ["0.3 s", "300ms", "1min"])
}
row("N3") { e in
    readings(
        e, FollowSubjectSheetController(document: e.doc, clips: [e.clips[0]]) { _, _ in },
        field: 0, ["150%", "150.5", "2x", "200 %"])
}
row("N4") { e in
    guard let input = SilenceDetector.read(from: e.doc) else { return ["failed": "no input"] }
    return readings(
        e, SilenceSheetController(document: e.doc, editor: e.controller, input: input), field: 0,
        ["0.7 s", "0,8", "45", "0.01", "1,500", "0.9 seconds"])
}

/// The Export sheet's Custom size: what it would export at after each step.
row("H2") { e in
    guard let (sheet, _) = e.sheet(ExportSheetController(editor: e.controller)) else {
        return ["failed": "no Export sheet"]
    }
    func size() -> [Int] { sheet.resolved.map { [$0.width, $0.height] } ?? [] }
    sheet.sizePopup.selectItem(at: sheet.visibleSizes.count)
    _ = NSApp.sendAction(sheet.sizePopup.action!, to: sheet.sizePopup.target, from: sheet.sizePopup)
    let opened = size()
    type("90000", in: sheet.widthField)
    let left = leave(sheet.widthField)
    sheet.resolveCard()
    sheet.resolveCard()
    let (kept, held, again) = (editorText(sheet.widthField), size(), leave(sheet.widthField))
    // Typed over it, a width that could be read two ways changes nothing.
    type("1,920", in: sheet.widthField)
    sheet.resolveCard()
    let unread = size()
    let leftUnread = leave(sheet.widthField)
    type("1000", in: sheet.widthField)
    let good = leave(sheet.widthField)
    let typed = size()
    type("", in: sheet.widthField)
    leave(sheet.widthField)
    sheet.resolveCard()
    return [
        "unread": unread, "left_unread": leftUnread, "opened": opened, "left": left, "kept": kept, "held": held, "left_again": again,
        "left_good": good, "typed": typed, "blank": size(), "said": sheet.summaryLabel.stringValue,
    ]
}
row("H3") { e in
    guard let (sheet, _) = e.sheet(ExportSheetController(editor: e.controller)) else {
        return ["failed": "no Export sheet"]
    }
    let popup = sheet.loudnessPopup
    popup.selectItem(at: popup.numberOfItems - 1)
    _ = NSApp.sendAction(popup.action!, to: popup.target, from: popup)
    type("-99", in: sheet.loudnessField)
    let left = leave(sheet.loudnessField)
    sheet.resolveCard()
    sheet.resolveCard()
    let (kept, held) = (editorText(sheet.loudnessField), sheet.currentChoice.loudness ?? 1)
    type("-17.5", in: sheet.loudnessField)
    let good = leave(sheet.loudnessField)
    let typed = sheet.currentChoice.loudness ?? 1
    type("abc", in: sheet.loudnessField)
    return [
        "words": sheet.currentChoice.loudness ?? 1, "left_words": leave(sheet.loudnessField),
        "left": left, "kept": kept, "held": held, "left_good": good,
        "typed": typed,
    ]
}
