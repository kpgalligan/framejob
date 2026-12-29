// Five fixes to what a person types, drags and presses (spec §11 #756, #748, #786, #749, #722),
// on the real inspector, the real sheets and the real timeline. Built by `input_fixes_proof.py`
// over app/Sources through swift_build.py; it prints one JSON object per row and decides nothing.
//
// Runs: input_fixes_probe <scratch folder> <a sound file: 0–3 s tone, 3–5 s silence, 5–10 s tone>
//       [P1,C1,…], under a scratch CFFIXED_USER_HOME, so ExportPresets.json is a scratch one.
//
// The editor, the hands and the typing are `number_fields_probe.swift`'s. Esc is a key-down event
// given to the text view being typed in, as the window gives it.
import AppKit

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

let scratch = URL(fileURLWithPath: CommandLine.arguments[1])
let wanted = Set(
    CommandLine.arguments.count > 3 ? CommandLine.arguments[3].split(separator: ",").map(String.init) : [])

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
        for tab in [ClipSubTab.picture, .clip, .sound] {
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

// MARK: - P: the presets file

let presetsURL = ExportPresetsStore.url!
let presetsFolder = presetsURL.deletingLastPathComponent()
func bytes(_ url: URL) -> String { (try? String(contentsOf: url, encoding: .utf8)) ?? "none" }
func listed() -> [String] { ExportPresetsStore.load().presets.map(\.name) }
func onDisk() -> [String] {
    ((try? FileManager.default.contentsOfDirectory(atPath: presetsFolder.path)) ?? [])
        .filter { $0.hasPrefix("ExportPresets") }.sorted()
}
/// Two presets saved, then the file's one comma between records dropped: `text`.
func damage() -> String {
    try? FileManager.default.removeItem(at: presetsFolder)
    var store = ExportPresetsStore()
    for name in ["Web", "Master"] {
        var choice = ExportChoice()
        choice.name = name
        store = store.saving(choice)
    }
    store.write()
    let text = bytes(presetsURL).replacingOccurrences(of: "  },\n  {", with: "  }\n  {")
    try! text.write(to: presetsURL, atomically: true, encoding: .utf8)
    return text
}
func named(_ name: String) -> ExportChoice {
    var choice = ExportChoice()
    choice.name = name
    return choice
}
row("P1") { e in
    let text = damage()
    guard let (sheet, _) = e.sheet(ExportSheetController(editor: e.controller)) else {
        return ["failed": "no Export sheet"]
    }
    let before = listed()
    let note = ExportSheetController.damagedNote()
    let saved = sheet.saveChoice(named("New"))
    let first = presetsFolder.appendingPathComponent("ExportPresets.damaged.json")
    let (kept, now) = (bytes(first) == text, listed())
    // Damaged once more: the first copy is not written over.
    try! "[ nonsense".write(to: presetsURL, atomically: true, encoding: .utf8)
    let again = sheet.saveChoice(named("Third"))
    return [
        "before": before, "note": note, "saved": saved, "kept": kept, "now": now, "again": again,
        "first_still": bytes(first) == text, "files": onDisk(), "after": listed(),
    ]
}
row("P2") { e in
    let text = damage()
    guard let (sheet, _) = e.sheet(ExportSheetController(editor: e.controller)) else {
        return ["failed": "no Export sheet"]
    }
    // A folder that takes no new name: the file cannot be moved aside.
    chmod(presetsFolder.path, 0o500)
    let saved = sheet.saveChoice(named("New"))
    chmod(presetsFolder.path, 0o700)
    return ["saved": saved, "kept": bytes(presetsURL) == text, "files": onDisk()]
}
row("P3") { e in
    try? FileManager.default.removeItem(at: presetsFolder)
    ExportPresetsStore().saving(named("Web")).write()
    guard let (sheet, _) = e.sheet(ExportSheetController(editor: e.controller)) else {
        return ["failed": "no Export sheet"]
    }
    let text = "[ nonsense"
    try! text.write(to: presetsURL, atomically: true, encoding: .utf8)
    let deleted = sheet.deleteChoice(named: "Web")
    return [
        "deleted": deleted, "kept": bytes(presetsURL) == text, "files": onDisk(),
        "popup": sheet.userPresets.presets.map(\.name),
    ]
}
row("P4") { e in
    try? FileManager.default.removeItem(at: presetsFolder)
    guard let (sheet, _) = e.sheet(ExportSheetController(editor: e.controller)) else {
        return ["failed": "no Export sheet"]
    }
    let saved = [sheet.saveChoice(named("Web")), sheet.saveChoice(named("Master"))]
    let note = ExportSheetController.damagedNote()
    let deleted = sheet.deleteChoice(named: "Web")
    return ["saved": saved, "note": note, "deleted": deleted, "after": listed(), "files": onDisk()]
}

// A list whose second record has lost its name: the first is listed, and the text is kept.
row("P5") { e in
    try? FileManager.default.removeItem(at: presetsFolder)
    ExportPresetsStore().saving(named("Web")).saving(named("Master")).write()
    let text = bytes(presetsURL).replacingOccurrences(
        of: "\"name\" : \"Master\"", with: "\"nme\" : \"Master\"")
    try! text.write(to: presetsURL, atomically: true, encoding: .utf8)
    guard let (sheet, _) = e.sheet(ExportSheetController(editor: e.controller)) else {
        return ["failed": "no Export sheet"]
    }
    let before = listed()
    let noted = !ExportSheetController.damagedNote().isEmpty
    let saved = sheet.saveChoice(named("New"))
    let kept = bytes(presetsFolder.appendingPathComponent("ExportPresets.damaged.json")) == text
    return ["before": before, "noted": noted, "saved": saved, "kept": kept, "after": listed()]
}

// MARK: - C: the cut sheets

let sound = URL(fileURLWithPath: CommandLine.arguments[2])
/// A document whose one clip is `sound` at 0, its caches landed.
func soundDocument() -> (doc: ProjectDocument, controller: EditorViewController, window: NSWindow, media: UInt32)? {
    guard let probed = try? MediaImporter.probeBlocking(url: sound) else { return nil }
    let doc = ProjectDocument()
    doc.performGroupedEdit("Media", [.addMedia(descriptor: probed)])
    let made = doc.project.snapshot
    guard let track = made.tracks.first?.id, let media = made.media.first?.id else { return nil }
    doc.performGroupedEdit("Clip", [.addClip(track: track, media: media, at: 0)])
    let controller = EditorViewController(document: doc)
    let window = OffWindow(
        contentRect: NSRect(x: -20000, y: -20000, width: 1440, height: 900),
        styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
    window.contentViewController = controller
    window.setFrame(NSRect(x: -20000, y: -20000, width: 1440, height: 900), display: false)
    let keep = NSWindowController(window: window)
    doc.addWindowController(keep)
    // Ordered in, far off every screen: a sheet's `viewDidDisappear` is only sent from a window
    // that is.
    window.orderBack(nil)
    doc.generateCaches()
    guard let cache = doc.cacheDirectory,
        waitUntil(40, {
            [MediaImporter.peaksMarkerURL(for: media, in: cache),
             MediaImporter.speechMarkerURL(for: media, in: cache)].allSatisfy {
                FileManager.default.fileExists(atPath: $0.path)
            }
        })
    else { return nil }
    spin(0.3)
    doc.undoManager?.removeAllActions()
    return (doc, controller, window, media)
}
func seconds(_ spans: [(Ticks, Ticks)]) -> [[Double]] {
    spans.map { [Double($0.0) / 600_000, Double($0.1) / 600_000] }
}
func wash(_ controller: EditorViewController) -> [[Double]] {
    seconds((controller.timeline?.candidateSpans ?? []).map { ($0.start, $0.end) })
}
/// What is left on the timeline: each clip's start and the source seconds it plays.
func left(_ project: ReelProject) -> [[Double]] {
    project.snapshot.clips.sorted { $0.start < $1.start }.map { clip in
        var at = 0.0
        if case .media(_, let into, _) = clip.source { at = Double(into) / 600_000 }
        return [Double(clip.start) / 600_000, at, at + Double(clip.duration) / 600_000]
    }
}
func attached<S: NSViewController>(_ window: NSWindow, _ kind: S.Type) -> S? {
    _ = waitUntil(3, { window.attachedSheet?.contentViewController is S })
    return window.attachedSheet?.contentViewController as? S
}
func cuts(_ sheet: NSViewController) -> String {
    walk(sheet.view).compactMap { ($0 as? NSTextField)?.stringValue }
        .first { $0.contains("removes") || $0 == "No cuts" } ?? "none"
}

func soundRow(
    _ name: String,
    _ body: (ProjectDocument, EditorViewController, NSWindow, UInt32) -> [String: Any]
) {
    guard wanted.isEmpty || wanted.contains(name) else { return }
    guard let made = soundDocument() else { return say(name, ["failed": "no sound document"]) }
    say(name, body(made.doc, made.controller, made.window, made.media))
    if let sheet = made.window.attachedSheet { made.window.endSheet(sheet) }
    made.doc.undoManager?.removeAllActions()
    made.doc.close()
}
// The first second cut by another edit under the sheet, then Remove; an edit after it.
soundRow("C1") { doc, controller, window, _ in
    controller.removeSilencesCommand()
    guard let sheet = attached(window, SilenceSheetController.self) else {
        return ["failed": "no Remove Silences sheet"]
    }
    let (opened, openedCuts) = (wash(controller), cuts(sheet))
    doc.performGroupedEdit("Ripple Delete", [.rippleDeleteRange(from: 0, to: T(1))])
    let (moved, movedCuts) = (wash(controller), cuts(sheet))
    let pressed = press("applyClicked:", sheet)
    spin(0.3)
    let result = left(doc.project)
    let undo = doc.undoManager?.undoActionName ?? ""
    doc.performGroupedEdit("Marker", [.addMarker(at: 0)])
    return [
        "opened": opened, "opened_cuts": openedCuts, "moved": moved, "moved_cuts": movedCuts,
        "pressed": pressed, "left": result, "undo": undo, "wash_after": wash(controller),
    ]
}
// Undone under the sheet; then the clip nested, the nest opened, and Remove inside it.
soundRow("C2") { doc, controller, window, _ in
    let clip = doc.project.snapshot.clips[0].id
    doc.performGroupedEdit("Ripple Delete", [.rippleDeleteRange(from: 0, to: T(1))])
    controller.removeSilencesCommand()
    guard let sheet = attached(window, SilenceSheetController.self) else {
        return ["failed": "no Remove Silences sheet"]
    }
    let opened = wash(controller)
    doc.undoManager?.undo()
    let undone = wash(controller)
    doc.performGroupedEdit("Nest", [.nest(clips: [clip])])
    let (nested, nestedCuts) = (wash(controller), cuts(sheet))
    let off = !press("applyClicked:", sheet)
    guard off, let nest = doc.project.snapshot.clips.first else {
        return ["opened": opened, "undone": undone, "nested": nested, "nested_cuts": nestedCuts, "off": off]
    }
    controller.enterNest(nest)
    spin(0.2)
    let inside = wash(controller)
    let pressed = press("applyClicked:", sheet)
    spin(0.3)
    return [
        "opened": opened, "undone": undone, "nested": nested, "nested_cuts": nestedCuts,
        "off": off, "inside": inside, "pressed": pressed, "left": left(doc.editedProject),
        "top": doc.project.snapshot.clips.count,
    ]
}
// Cancel with a number field focused leaves no wash, and an edit after it brings none.
soundRow("C3") { doc, controller, window, _ in
    controller.removeSilencesCommand()
    guard let sheet = attached(window, SilenceSheetController.self) else {
        return ["failed": "no Remove Silences sheet"]
    }
    let opened = wash(controller)
    let pressed = press("cancelClicked:", sheet)
    let cleared = waitUntil(5, { wash(controller).isEmpty })
    spin(0.3)
    doc.performGroupedEdit("Marker", [.addMarker(at: 0)])
    return [
        "opened": opened, "pressed": pressed, "cleared": cleared, "wash_after": wash(controller),
        "clips": doc.project.snapshot.clips.count,
    ]
}
/// A filler transcript of `sound` for `media`, with an "um" at 6–6.5 s; false when not written.
func transcribed(_ doc: ProjectDocument, _ media: UInt32) -> Bool {
    let options = TranscriptOptions(
        speechModels: TranscriptOptions.shippedModels, languageCode: nil, speakerLabels: false,
        keytermsPrompt: [])
    let words = [("Hello", 0, 1000), ("um", 6000, 6500), ("world", 7500, 8000)].map {
        #"{"text":"\#($0.0)","start":\#($0.1),"end":\#($0.2),"confidence":0.9,"speaker":null}"#
    }.joined(separator: ",")
    let header = MediaTranscript.Header(
        provider: MediaTranscript.provider, transcriptID: "t", requested: options,
        speechModelUsed: "universal-3-5-pro", languageCode: "en", languageConfidence: nil,
        audioDuration: 10, extractedSeconds: 10, uploadedFormat: "flac", audioTrackStartMs: 0,
        fetchedAt: "2026-10-22T00:00:00Z", remoteDeleted: true)
    guard let cache = doc.cacheDirectory,
        let file = try? MediaTranscript.File(header: header, wordsJSON: Data("[\(words)]".utf8)),
        let record = doc.project.snapshot.media(media),
        let source = MediaImporter.CacheStamp.stamp(for: record, url: sound)
    else { return false }
    let stamp = TranscriptStamp(source: source, options: options)
    return MediaTranscript.write(file, for: media, in: cache)
        && MediaTranscript.writeStamp(stamp, for: media, in: cache)
}
// Two clips of it, the second selected: the sheet is over that one, and stays so when an edit
// takes it away. Then a sheet over everything stays over everything when an agent selects a clip.
soundRow("C5") { doc, controller, window, media in
    guard transcribed(doc, media) else { return ["failed": "no transcript"] }
    let track = doc.project.snapshot.tracks[0].id
    doc.performGroupedEdit("Second", [.addClip(track: track, media: media, at: T(20))])
    guard let second = doc.project.snapshot.clips.first(where: { $0.start == T(20) })?.id else {
        return ["failed": "no second clip"]
    }
    doc.selection = [second]
    controller.removeFillerWordsCommand()
    guard let sheet = attached(window, FillerSheetController.self) else {
        return ["failed": "no Remove Filler Words sheet"]
    }
    let opened = wash(controller)
    doc.performGroupedEdit("Delete", [.delete(clips: [second])])
    let (gone, goneCuts) = (wash(controller), cuts(sheet))
    let pressed = press("applyClicked:", sheet)
    if !pressed { _ = press("cancelClicked:", sheet) }
    guard waitUntil(5, { window.attachedSheet == nil }) else { return ["failed": "the sheet stayed"] }
    doc.undoManager?.undo()
    doc.selection = []
    controller.removeFillerWordsCommand()
    guard let all = attached(window, FillerSheetController.self) else {
        return ["failed": "no second sheet"]
    }
    let both = wash(controller)
    doc.selection = [second]
    doc.performGroupedEdit("Marker", [.addMarker(at: 0)])
    let still = wash(controller)
    // A run going for a file no clip plays any more keeps its row and its Stop.
    all.runStarted(media: media)
    doc.performGroupedEdit("Clear", [.delete(clips: doc.project.snapshot.clips.map(\.id))])
    let rows = all.mediaRows.map { $0.button.title }
    all.runEnded(error: nil, carried: true)
    return [
        "opened": opened, "gone": gone, "gone_cuts": goneCuts, "pressed": pressed, "both": both,
        "still": still, "rows": rows, "rows_after": all.mediaRows.count,
    ]
}
// Remove Filler Words, an edit before the "um".
soundRow("C4") { doc, controller, window, media in
    guard transcribed(doc, media) else { return ["failed": "no transcript"] }
    controller.removeFillerWordsCommand()
    guard let sheet = attached(window, FillerSheetController.self) else {
        return ["failed": "no Remove Filler Words sheet"]
    }
    let (opened, openedCuts) = (wash(controller), cuts(sheet))
    doc.performGroupedEdit("Ripple Delete", [.rippleDeleteRange(from: T(2), to: T(4))])
    let moved = wash(controller)
    let pressed = press("applyClicked:", sheet)
    spin(0.3)
    let result = left(doc.project)
    let undo = doc.undoManager?.undoActionName ?? ""
    doc.performGroupedEdit("Marker", [.addMarker(at: 0)])
    return [
        "opened": opened, "opened_cuts": openedCuts, "moved": moved, "pressed": pressed,
        "left": result, "undo": undo, "wash_after": wash(controller),
    ]
}

// Both sheets taken off screen and put back, as a hide does, with an edit in between. Remove
// Silences over the one selected clip, which another selection does not change.
soundRow("C6") { doc, controller, window, media in
    guard transcribed(doc, media) else { return ["failed": "no transcript"] }
    doc.selection = [doc.project.snapshot.clips[0].id]
    controller.removeSilencesCommand()
    guard let quiet = attached(window, SilenceSheetController.self) else {
        return ["failed": "no Remove Silences sheet"]
    }
    quiet.viewDidDisappear()
    let hidden = wash(controller)
    let clip = doc.project.snapshot.clips[0].id
    doc.selection = []
    doc.performGroupedEdit("Move", [.moveClip(clips: [clip], delta: T(1))])
    let meanwhile = wash(controller)
    quiet.viewDidAppear()
    let back = wash(controller)
    _ = press("cancelClicked:", quiet)
    guard waitUntil(5, { window.attachedSheet == nil }) else { return ["failed": "the sheet stayed"] }
    controller.removeFillerWordsCommand()
    guard let sheet = attached(window, FillerSheetController.self) else {
        return ["failed": "no Remove Filler Words sheet"]
    }
    let token = Transcriber.CancelToken()
    sheet.token = token
    sheet.viewDidDisappear()
    doc.performGroupedEdit("Ripple Delete", [.rippleDeleteRange(from: 0, to: T(1))])
    spin(0.2)
    let going = !token.isCancelled
    sheet.viewDidAppear()
    let fillers = wash(controller)
    // A run that wrote its words into a folder the document has left.
    let old = scratch.appendingPathComponent("old-cache")
    var carried = false
    if let cache = doc.cacheDirectory, let file = MediaTranscript.read(for: media, in: cache),
        let stamp = MediaTranscript.readStamp(for: media, in: cache)
    {
        MediaTranscript.write(file, for: media, in: old)
        MediaTranscript.writeStamp(stamp, for: media, in: old)
        try? FileManager.default.removeItem(at: cache.appendingPathComponent("transcripts"))
        sheet.carryTranscript(of: media, from: old)
        carried = MediaTranscript.read(for: media, in: cache) != nil
            && MediaTranscript.readStamp(for: media, in: cache) == stamp
    }
    _ = press("cancelClicked:", sheet)
    let stopped = waitUntil(5, { token.isCancelled })
    return [
        "hidden": hidden, "meanwhile": meanwhile, "back": back, "going": going,
        "fillers": fillers, "carried": carried, "stopped": stopped,
    ]
}

// MARK: - T: caption times

if wanted.isEmpty || wanted.contains("T1") {
    let big = "999999999999999999"
    let times = [
        "00:00:01,000", "277:46:40,000", "277:46:41,000", "1000000", "1000001", "9999999:00:00,000",
        "\(big):00:00,000", "00:\(big):00,000", "00:00:\(big),000", "\(big):\(big):\(big)",
        "\(big):00", "00:1000001:00", "1:2:3.5",
    ]
    var read: [String: Any] = [:]
    for time in times { read[time] = CaptionImporter.ticks(fromTimestamp: time) ?? "none" }
    let file = CaptionImporter.parse(
        "1\n\(big):00:00,000 --> \(big):00:01,000\nHello\n\n2\n00:00:01,000 --> 00:00:02,000\nWorld\n")
    say("T1", [
        "read": read, "cues": file.cues.map(\.text), "problems": file.problems.map(\.reason),
    ])
}

// MARK: - E: Esc in the inspector's fields

func escape(_ text: NSTextView?) {
    guard let text, let window = text.window else { return }
    text.keyDown(
        with: NSEvent.keyEvent(
            with: .keyDown, location: .zero, modifierFlags: [], timestamp: 0,
            windowNumber: window.windowNumber, context: nil, characters: "\u{1b}",
            charactersIgnoringModifiers: "\u{1b}", isARepeat: false, keyCode: 53)!)
}
/// `typed` over what `field` holds, then Esc, then a click elsewhere; `value` read after each.
func escaped(_ e: Editor, _ field: NSTextField, _ typed: String, _ value: () -> String) -> [String: Any] {
    let before = field.stringValue
    type(typed, in: field)
    escape(field.currentEditor() as? NSTextView)
    let away = field.currentEditor() == nil && e.window.firstResponder === e.window.contentView
    let shown = field.stringValue
    e.window.makeFirstResponder(nil)
    spin(0.1)
    let (kept, undo) = (value(), e.undo)
    // CONTROL: typed again and left, it applies.
    type(typed, in: field)
    leave(field)
    spin(0.1)
    return [
        "before": before, "away": away, "shown": shown, "kept": kept, "undo": undo,
        "then": value(), "then_undo": e.undo,
    ]
}
/// Another edit of the same value while `field` has the focus and nothing is typed.
func visited(_ e: Editor, _ field: NSTextField, _ op: ReelOp, _ value: () -> String) -> [String: Any] {
    e.window.makeFirstResponder(field)
    let held = field.currentEditor() != nil
    e.edit("Other", op)
    leave(field)
    spin(0.1)
    return ["held": held, "value": value(), "undo": e.undo, "shown": field.stringValue]
}
func named(_ id: String, _ e: Editor) -> NSTextField? {
    spin(0.2)
    return walk(e.controller.inspector!.view).compactMap { $0 as? InspectorNameField }
        .first { id.isEmpty || $0.accessibilityIdentifier() == id }
}
func clipName(_ e: Editor) -> NSTextField? {
    e.doc.selection = [e.clips[0]]
    e.controller.inspector!.select(.clip)
    e.controller.viewStateDidChange()
    return named("", e)
}
func markerName(_ e: Editor) -> (NSTextField, () -> String)? {
    e.edit("Marker", .addMarker(at: 0, name: "Mark"))
    e.clearUndo()
    let id = e.doc.project.snapshot.markers[0].id
    e.controller.inspector!.select(.document)
    guard let field = named("doc.marker.\(id).name", e) else { return nil }
    return (field, { e.doc.project.snapshot.markers[0].name ?? "" })
}
row("E1") { e in
    guard let row = e.inspectorRow("In", in: "clip.timing"), let field = input(row) else {
        return ["failed": "no In field"]
    }
    return escaped(e, field, "3", { "\(e.clip.start)" })
}
row("E2") { e in
    guard let (field, value) = markerName(e) else { return ["failed": "no marker name"] }
    return escaped(e, field, "Zed", value)
}
row("E3") { e in
    guard let field = clipName(e) else { return ["failed": "no clip name"] }
    return escaped(e, field, "Zed", { e.clip.name ?? "" })
}
row("E4") { e in
    guard let (field, value) = markerName(e) else { return ["failed": "no marker name"] }
    let id = e.doc.project.snapshot.markers[0].id
    return visited(e, field, .setMarker(marker: id, name: "Theirs"), value)
}
/// The Text sub-tab's Content, over a text clip reading "Title".
func content(_ e: Editor) -> (InspectorTextArea, NSTextView, () -> String, UInt32)? {
    e.edit("Text", .addTextClip(track: e.doc.project.snapshot.tracks[0].id, at: T(20)))
    guard let clip = e.doc.project.snapshot.clips.first(where: { $0.text != nil })?.id else { return nil }
    e.edit("Words", .setText(clips: [clip], patch: TextPatch(content: "Title")))
    e.clearUndo()
    e.doc.selection = [clip]
    e.controller.inspector!.select(.clip)
    e.controller.viewStateDidChange()
    e.controller.inspector!.selectClipSubTab(.text)
    spin(0.3)
    guard let area = walk(e.controller.inspector!.view).compactMap({ $0 as? InspectorTextArea }).first,
        let text = walk(area).compactMap({ $0 as? NSTextView }).first
    else { return nil }
    return (area, text, { e.doc.project.snapshot.clip(clip)?.text?.content ?? "" }, clip)
}
row("E5") { e in
    guard let (_, text, value, _) = content(e) else { return ["failed": "no Content"] }
    func typed(_ words: String) {
        e.window.makeFirstResponder(text)
        text.selectAll(nil)
        text.insertText(words, replacementRange: text.selectedRange())
    }
    typed("Zed")
    escape(text)
    let away = e.window.firstResponder === e.window.contentView
    let shown = text.string
    e.window.makeFirstResponder(nil)
    spin(0.1)
    let (kept, undo) = (value(), e.undo)
    typed("Zed")
    e.window.makeFirstResponder(nil)
    spin(0.1)
    return [
        "before": "Title", "away": away, "shown": shown, "kept": kept, "undo": undo,
        "then": value(), "then_undo": e.undo,
    ]
}
row("E6") { e in
    guard let (_, text, value, clip) = content(e) else { return ["failed": "no Content"] }
    e.window.makeFirstResponder(text)
    e.edit("Other", .setText(clips: [clip], patch: TextPatch(content: "Theirs")))
    e.window.makeFirstResponder(nil)
    spin(0.1)
    return ["held": true, "value": value(), "undo": e.undo, "shown": text.string]
}

// MARK: - L: a drag back to its start

/// Each list of ops as one tick of a gesture begun and ended through the canvas's own closures.
row("L1") { e in
    let canvas = walk(e.controller.view).compactMap { $0 as? PreviewCanvasView }.first!
    let (clip, base) = (e.clips[0], e.doc.project)
    func x(_ value: Double) -> [ReelOp] { [.setVideo(clips: [clip], patch: VideoPatch(x: value))] }
    canvas.onLiveBegin?()
    canvas.onLiveUpdate?(x(120))
    let away = e.clip.videoProps.x
    canvas.onLiveUpdate?(x(0))
    let (back, same) = (e.clip.videoProps.x, e.doc.project === base)
    canvas.onLiveEnd?("Move")
    // A position with more decimals than a drag writes, moved and brought back.
    var session = CanvasMoveSession(
        bases: [clip: CGPoint(x: 333.33333, y: 0)], anchor: clip, anchorBounds: .zero, grab: .zero)
    func sent() -> Double { ((session.ops(to: .base).first?.args["patch"] as? [String: Any])?["x"] as? Double) ?? -1 }
    let still = sent()
    // A turn back to an angle stored outside what a drag writes.
    let turns = [-180.0, 270, 12.3456].map { angle -> Double in
        var props = VideoProps.identity
        props.rotation = angle
        var turn = CanvasRotateSession(
            clip: clip, base: props, anchor: .zero, grabAngle: 0, rotation: angle)
        turn.update(point: CGPoint(x: 0, y: 10), snapping: false)
        turn.update(point: CGPoint(x: 10, y: 0), snapping: false)
        return ((turn.ops(to: .base).first?.args["patch"] as? [String: Any])?["rotation"] as? Double) ?? -1
    }
    session.delta = CGVector(dx: 1, dy: 0)
    let moved = sent()
    let undo = e.undo
    // CONTROL: past the start and on to somewhere else, one step from the start.
    canvas.onLiveBegin?()
    for value in [120.0, 0, -40] { canvas.onLiveUpdate?(x(value)) }
    canvas.onLiveEnd?("Move")
    let on = e.clip.videoProps.x
    let step = e.undo
    e.doc.undoManager?.undo()
    return [
        "away": away, "back": back, "same": same, "undo": undo, "on": on, "step": step,
        "still": still, "moved": moved, "turns": turns,
        "undone": e.clip.videoProps.x, "dirty": e.doc.liveEditBase != nil,
    ]
}
/// The timeline's own gestures. `x` is a time's place in its content.
func drag(_ e: Editor, _ hit: TimelineHit, from: Ticks, through: [Ticks], flags: NSEvent.ModifierFlags = [.command])
    -> [[Ticks]]
{
    let timeline = e.controller.timeline!
    let clip = e.clip
    let row = timeline.layout.row(forTrackIndex: timeline.snapshot.trackIndex(of: clip.track)!)
    let y = timeline.layout.clipRect(clip, row: row).midY
    func at(_ time: Ticks) -> CGPoint { CGPoint(x: timeline.layout.x(for: time), y: y) }
    var seen: [[Ticks]] = []
    timeline.beginGesture(hit: hit, at: at(from), flags: flags, clicks: 1)
    for time in through {
        timeline.continueGesture(at: at(time), flags: flags)
        seen.append([e.clip.start, e.clip.end])
    }
    timeline.endGesture(at: at(through.last ?? from), flags: flags)
    spin(0.1)
    return seen
}
row("L2") { e in
    let hit = TimelineHit.clip(e.clips[0])
    let seen = drag(e, hit, from: T(5), through: [T(8), T(5)])
    let undo = e.undo
    let moved = drag(e, hit, from: T(5), through: [T(8), T(5), T(7)])
    return ["seen": seen, "undo": undo, "moved": moved, "step": e.undo, "start": e.clip.start]
}
/// ⌥ on the end edge: past ×0.1 it holds the last rate that fitted; back at its end it is no edit.
row("L3") { e in
    // 9 s of the film at a rate no rounded length can say again.
    e.edit("Speed", .setSpeed(clip: e.clips[0], rate: 1.2345678))
    e.clearUndo()
    let (speed, end) = (e.clip.speed, e.clip.end)
    let edge = TimelineHit.clipEdge(e.clips[0], .end)
    let flags: NSEvent.ModifierFlags = [.option, .command]
    let seen = drag(e, edge, from: end, through: [end + T(3), end], flags: flags)
    let (same, undo) = (e.clip.speed == speed && e.clip.end == end, e.undo)
    // A stretch to forty minutes is slower than the slowest rate: the last good tick stays.
    let held = drag(e, edge, from: end, through: [end + T(4), end + T(2400)], flags: flags)
    return [
        "seen": seen, "same": same, "undo": undo, "held": held, "end": end, "now": e.clip.end,
        "step": e.undo,
    ]
}
/// The inspector's live edits: Fade in from 0, dragged up and back to the rail's left end.
row("L4") { e in
    guard let row = e.inspectorRow("Fade in", in: "audio.fades"),
        let slider = walk(row).compactMap({ $0 as? InspectorSliderControl }).first
    else { return ["failed": "no Fade in slider"] }
    func mouse(_ kind: NSEvent.EventType, _ part: CGFloat) -> NSEvent {
        let point = slider.convert(
            NSPoint(x: slider.bounds.width * part, y: slider.bounds.midY), to: nil)
        return NSEvent.mouseEvent(
            with: kind, location: point, modifierFlags: [], timestamp: 0,
            windowNumber: e.window.windowNumber, context: nil, eventNumber: 0, clickCount: 1,
            pressure: 1)!
    }
    slider.mouseDown(with: mouse(.leftMouseDown, 0.5))
    let away = e.clip.audioProps.fadeIn
    slider.mouseDragged(with: mouse(.leftMouseDragged, -0.2))
    let back = e.clip.audioProps.fadeIn
    slider.mouseUp(with: mouse(.leftMouseUp, -0.2))
    return ["away": away, "back": back, "undo": e.undo]
}
/// A point added to a straight Hue vs Sat curve, dragged off it, onto it and off again.
row("L5") { e in
    e.doc.selection = [e.clips[0]]
    e.controller.inspector!.select(.clip)
    e.controller.viewStateDidChange()
    e.controller.inspector!.selectClipSubTab(.color)
    spin(0.3)
    guard let section = walk(e.controller.inspector!.view).compactMap({ $0 as? InspectorSection })
        .first(where: { $0.id == "video.curves" })
    else { return ["failed": "no Curves section"] }
    section.reveal()
    spin(0.2)
    guard let plot = walk(section).compactMap({ $0 as? CurveEditorView }).first else {
        return ["failed": "no plot"]
    }
    plot.state.channel = .hueSat
    func list() -> [[Double]] { plot.points.map { [($0.x * 10).rounded() / 10, ($0.y * 10).rounded() / 10] } }
    let straight = plot.screen(CurvePoint(x: 270, y: 1))
    let off = plot.screen(CurvePoint(x: 270, y: 1.5))
    plot.press(at: straight)
    let added = list()
    plot.drag(to: off, fine: false)
    let bent = list()
    // ⇧ held to the axis along the line: exactly on it.
    plot.drag(to: NSPoint(x: straight.x + 20, y: straight.y), fine: false, lock: true)
    let on = (list(), e.clip.videoProps.curves.isIdentity)
    plot.drag(to: off, fine: false)
    let again = list()
    plot.release()
    let (stored, undo) = (!e.clip.videoProps.curves.isIdentity, e.undo)
    // Another new point on a straight channel, let go by Esc while the button is down.
    plot.state.channel = .hueHue
    plot.press(at: plot.screen(CurvePoint(x: 270, y: 0)))
    let held = plot.points.count
    plot.deselect()
    let dropped = plot.points.count
    plot.release()
    let after = plot.points.count
    // And one dragged off the line, so it is stored, then deleted with the button still down.
    plot.press(at: plot.screen(CurvePoint(x: 270, y: 0)))
    plot.drag(to: plot.screen(CurvePoint(x: 270, y: 60)), fine: false)
    plot.deleteSelected()
    plot.release()
    let deleted = [
        plot.points.count,
        e.clip.videoProps.curves.hueHue == CurveDomain.hueShift.identity ? 0 : 1,
    ]
    return [
        "deleted": deleted, "added": added, "bent": bent, "on": on.0, "on_straight": on.1, "again": again,
        "stored": stored, "undo": undo, "held": held, "dropped": dropped,
        "after": after,
    ]
}
/// At 7 fps a clip a tick off the frame grid at each end: each edge dragged out and back, a
/// stretch, and the roll of its cut with the clip before it.
row("L6") { e in
    e.edit("Rate", .setCanvas(fps: Fps(num: 7, den: 1)))
    // The clip cut in two, so its first half's end is a cut to roll.
    e.edit("Split", .split(clips: [e.clips[0]], at: T(7)))
    func right() -> ClipSnapshot? {
        e.doc.project.snapshot.clips.first { $0.track == e.clip.track && $0.id != e.clip.id }
    }
    guard let second = right()?.id else { return ["failed": "no cut"] }
    let frames = (1...60).map { ReelTime.snapToFrame(Ticks(Double($0) * 600_000 / 7), fps: Fps(num: 7, den: 1)) }
    func offGrid() -> Bool { ReelTime.snapToFrame(e.clip.end, fps: Fps(num: 7, den: 1)) != e.clip.end }
    for at in frames where !offGrid() {
        e.edit("Move", .moveClip(clips: [e.clips[0], second], delta: at - e.clip.start))
    }
    let off = offGrid()
    e.clearUndo()
    let (start, end, speed) = (e.clip.start, e.clip.end, e.clip.speed)
    let was = right()
    _ = drag(e, .clipEdge(e.clips[0], .end), from: end, through: [end - T(2), end])
    let trimmed = e.undo
    _ = drag(e, .clipEdge(second, .start), from: end, through: [end + T(1), end])
    let started = e.undo
    _ = drag(
        e, .clipEdge(e.clips[0], .end), from: end, through: [end - T(1), end],
        flags: [.option, .shift, .command])
    let rolled = e.undo
    // CONTROL: the roll is one, when it does not come back.
    _ = drag(
        e, .clipEdge(e.clips[0], .end), from: end, through: [end - T(1)],
        flags: [.option, .shift, .command])
    let step = e.undo
    e.doc.undoManager?.undo()
    e.clearUndo()
    let stays = right()?.start == was?.start && right()?.duration == was?.duration
    _ = drag(
        e, .clipEdge(e.clips[0], .end), from: end, through: [end + T(2), end],
        flags: [.option, .command])
    return [
        "off": off, "trimmed": trimmed, "started": started, "rolled": rolled, "step": step,
        "stays": stays, "undo": e.undo,
        "same": e.clip.start == start && e.clip.end == end && e.clip.speed == speed,
    ]
}
exit(0)
