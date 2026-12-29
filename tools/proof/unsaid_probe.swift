// What went unsaid (spec §11 #734, #754, #760, #764, #773, #774, #775, #791), through the app's own
// doors: the agent's tools (`AgentServer.execute`), the sheets, the inspector's rows and `Exporter`.
// Built by `unsaid_proof.py` over app/Sources through swift_build.py; it prints one JSON object per
// row and decides nothing.
//
// Runs: unsaid_probe <scratch folder> <fixtures> <rows> -RCDevDemoDriver YES -RCDevAnalysisHold 4,
// under a scratch CFFIXED_USER_HOME. The fixtures are `unsaid_proof.py`'s.
import AVFoundation
import AppKit

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

let scratch = URL(fileURLWithPath: CommandLine.arguments[1])
let fixtures = URL(fileURLWithPath: CommandLine.arguments[2])
let wanted = Set(CommandLine.arguments[3].split(separator: ",").map(String.init))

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
func texts(_ view: NSView) -> [String] { walk(view).compactMap { ($0 as? NSTextField)?.stringValue } }
func T(_ seconds: Double) -> Ticks { Ticks((seconds * 600_000).rounded()) }

final class OffWindow: NSWindow {
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }
}

var refusals: [String] = []
_ = NotificationCenter.default.addObserver(
    forName: .projectDocumentDidRefuse, object: nil, queue: nil
) { note in
    if let refusal = note.userInfo?["refusal"] as? ReelRefusal {
        refusals.append("\(refusal.op): \(refusal.reason)")
    }
}
_ = try! AgentServer.shared.prepareCatalog()

/// A 640x360 document, one track per file, each file's clip at 0; in a window off the screen
/// unless `windowed` is false.
final class Editor {
    let doc = ProjectDocument()
    private(set) var controller: EditorViewController! = nil
    private(set) var window: NSWindow! = nil
    var clips: [UInt32] = []

    init(_ files: [String] = [], windowed: Bool = true) {
        doc.performGroupedEdit("Canvas", [.setCanvas(width: 640, height: 360)])
        for (index, file) in files.enumerated() {
            let probed = try! MediaImporter.probeBlocking(url: fixtures.appendingPathComponent(file))
            doc.performGroupedEdit("Media", [.addMedia(descriptor: probed)])
            if doc.project.snapshot.tracks.count <= index {
                doc.performGroupedEdit("Track", [.addTrack(index: index)])
            }
            doc.performGroupedEdit("Clip", [
                .addClip(track: doc.project.snapshot.tracks[index].id,
                         media: doc.project.snapshot.media.last!.id, at: 0)])
            clips.append(doc.project.snapshot.clips.map(\.id).max()!)
        }
        if windowed {
            doc.startGraphicStore()
            controller = EditorViewController(document: doc)
            window = OffWindow(
                contentRect: NSRect(x: -20000, y: -20000, width: 1440, height: 900),
                styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
            window.contentViewController = controller
            window.setFrame(NSRect(x: -20000, y: -20000, width: 1440, height: 900), display: false)
            doc.addWindowController(NSWindowController(window: window))
            window.orderBack(nil)
        }
        NSDocumentController.shared.addDocument(doc)
        spin(0.3)
        doc.undoManager?.removeAllActions()
        refusals = []
    }

    var snapshot: ProjectSnapshot { doc.project.snapshot }
    var undo: String { doc.undoManager?.canUndo == true ? doc.undoManager!.undoActionName : "" }
    func edit(_ ops: ReelOp...) { doc.performGroupedEdit("Agent", ops) }
    func edits(_ ops: [ReelOp]) { doc.performGroupedEdit("Agent", ops) }
    func clip(_ id: UInt32) -> ClipSnapshot { snapshot.clip(id)! }
    /// A tool's answer as the agent reads it.
    func tool(_ name: String, _ arguments: [String: Any] = [:]) -> [String: Any] {
        let text = String(
            decoding: try! JSONSerialization.data(withJSONObject: arguments), as: UTF8.self)
        var answer = ""
        if AgentServer.creatorOffMainTools.contains(name) {  // the server's thread runs these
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
    func open(_ nest: UInt32) { _ = tool("set_scope", ["nest": Int(nest)]) }
    var sheet: NSWindow? { window.attachedSheet }
    func put<S: NSViewController>(_ sheet: S) -> S {
        controller.presentAsSheet(sheet)
        waitUntil(5) { self.sheet?.contentViewController === sheet }
        return sheet
    }
    func end() {
        if let window, let sheet = window.attachedSheet { window.endSheet(sheet) }
        doc.undoManager?.removeAllActions()
        doc.updateChangeCount(.changeCleared)
        doc.close()
        spin(0.05)
    }

    // MARK: Reversed copies

    var pending: Set<UInt32> { ReverseSource.shared.resolution(for: doc.recipeKey).pending }
    var waiting: [Int] { (tool("get_project")["pending_reverses"] as? [Int]) ?? [] }
    /// Every clip reversed, and its copy made by the app.
    func reverseAll() -> Bool {
        edits(clips.map { .setReversed(clip: $0, reversed: true) })
        return waitUntil(60) { self.pending.isEmpty && self.sheet == nil }
    }
    private var copies: URL { ReverseCache.directory(in: doc.cacheDirectory!) }
    private var away: URL { doc.cacheDirectory!.appendingPathComponent("away") }
    /// The copies taken out of the cache, with their renders refused so none starts again.
    func hideCopies() {
        try! FileManager.default.moveItem(at: copies, to: away)
        doc.refusedReverseMedia.formUnion(snapshot.media.map(\.id))
        doc.publishReverseResolution()
    }
    func returnCopies() {
        try? FileManager.default.removeItem(at: copies)
        try! FileManager.default.moveItem(at: away, to: copies)
        doc.publishReverseResolution()
    }

    // MARK: Exports

    /// `export`, then `export_status` until it ends.
    func export(_ preset: String, _ name: String, range: Bool = false) -> [String: Any] {
        let path = scratch.appendingPathComponent(name).path
        let asked = tool("export", [
            "preset": preset, "path": path, "range": range ? "in_out" : "project"])
        guard let id = asked["export_id"] as? Int else { return ["reason": "\(asked)"] }
        var got: [String: Any] = [:]
        waitUntil(90) {
            got = self.tool("export_status", ["export_id": id])
            return ["done", "failed", "cancelled"].contains(got["status"] as? String ?? "")
        }
        return got
    }
}

/// `reverse_warnings` as [clip's place in `clips`: its message], and the row's sentence.
func warned(_ e: Editor, _ got: [String: Any]) -> [String: Any] {
    var said: [String: String] = [:]
    for entry in got["reverse_warnings"] as? [[String: Any]] ?? [] {
        let place = e.clips.firstIndex { Int($0) == entry["clip"] as? Int } ?? -1
        said["\(place)"] = (entry["message"] as? String ?? "")
            .replacingOccurrences(of: "clip \(entry["clip"] ?? "?")", with: "clip N")
    }
    return ["said": said, "key": got["reverse_warnings"] != nil, "message": got["message"] ?? "",
            "status": got["status"] ?? "", "reason": got["reason"] ?? ""]
}
let three = ["talk.mp4", "mute.mp4", "tone.m4a"]

// MARK: - V reversed clips whose copy is not there

row("V1") {
    var out: [String: Any] = [:]
    let e = Editor(three)
    defer { e.end() }
    // Made now, by the window.
    let first = e.tool("set_reversed", ["clip": Int(e.clips[0]), "reversed": true])
    out["now"] = [first["reversed_copy"] ?? "", first["note"] ?? ""]
    out["listed"] = ((first["project"] as? [String: Any])?["pending_reverses"] as? [Int])
        == [Int(e.clips[0])] && e.waiting == [Int(e.clips[0])]
    out["made"] = waitUntil(60) { e.pending.isEmpty && e.sheet == nil }
    out["unlisted"] = e.waiting.isEmpty && e.tool("get_project")["pending_reverses"] == nil
    let off = e.tool("set_reversed", ["clip": Int(e.clips[0]), "reversed": false])
    out["off"] = off["reversed_copy"] == nil && off["note"] == nil && off["ok"] as? Bool == true
    let again = e.tool("set_reversed", ["clip": Int(e.clips[0]), "reversed": true])
    out["ready"] = [again["reversed_copy"] ?? "", again["note"] ?? "none"]
    // Stopped: another clip of the same file, its copy gone and its render refused.
    e.edit(.addTrack(index: 3))
    e.edit(.addClip(
        track: e.snapshot.tracks[3].id, media: e.clip(e.clips[0]).source.mediaID!, at: 0))
    let second = e.snapshot.clips.map(\.id).max()!
    e.hideCopies()
    let stopped = e.tool("set_reversed", ["clip": Int(second), "reversed": true])
    out["stopped"] = [stopped["reversed_copy"] ?? "", stopped["note"] ?? ""]
    spin(1)
    out["left"] = e.sheet == nil && e.pending == [e.clips[0], second]
    // The way round the note gives: off on every clip of the file, then on.
    for id in [e.clips[0], second] { _ = e.tool("set_reversed", ["clip": Int(id), "reversed": false]) }
    _ = e.tool("set_reversed", ["clip": Int(second), "reversed": true])
    out["restarted"] = waitUntil(60) { e.pending.isEmpty && e.sheet == nil }
        && e.doc.reverseStatus(of: e.clip(second)) == .ready
    return out
}

row("V2") {
    // Another sheet up: the note says so, nothing is made under it, and its end starts the render.
    let e = Editor(three)
    defer { e.end() }
    let other = NSWindow(
        contentRect: NSRect(x: 0, y: 0, width: 200, height: 100), styleMask: [.titled],
        backing: .buffered, defer: false)
    other.isReleasedWhenClosed = false
    e.window.beginSheet(other)
    waitUntil(5) { e.sheet === other }
    let answer = e.tool("set_reversed", ["clip": Int(e.clips[1]), "reversed": true])
    spin(1.5)
    let under = e.pending == [e.clips[1]] && e.sheet === other
    e.window.endSheet(other)
    let made = waitUntil(60) { e.pending.isEmpty && e.sheet == nil }
    return ["note": answer["note"] ?? "", "under": under, "made": made]
}

row("V3") {
    let e = Editor(three, windowed: false)
    defer { e.end() }
    let answer = e.tool("set_reversed", ["clip": Int(e.clips[2]), "reversed": true])
    spin(1)
    let listed = e.waiting == [Int(e.clips[2])]
    // Its picture off, it draws no slate; its file gone, there is nothing to copy.
    e.edit(.setEnabled(clip: e.clips[0], video: false))
    let dark = e.tool("set_reversed", ["clip": Int(e.clips[0]), "reversed": true])
    let gone = scratch.appendingPathComponent("gone.mp4")
    try! FileManager.default.copyItem(at: fixtures.appendingPathComponent("mute.mp4"), to: gone)
    e.edit(.addMedia(descriptor: try! MediaImporter.probeBlocking(url: gone)))
    e.edit(.addClip(
        track: e.snapshot.tracks[1].id, media: e.snapshot.media.last!.id, at: T(10)))
    try! FileManager.default.removeItem(at: gone)
    let missing = e.tool("set_reversed", ["clip": Int(e.snapshot.clips.map(\.id).max()!), "reversed": true])
    return ["note": answer["note"] ?? "", "copy": answer["reversed_copy"] ?? "", "listed": listed,
            "dark": dark["note"] ?? "", "gone": [missing["ok"] ?? false, missing["reversed_copy"] ?? "none",
            missing["note"] ?? "none", (missing["project"] as? [String: Any])?["missing_media"] != nil]]
}

row("V4") {
    let e = Editor(three)
    defer { e.end() }
    e.edit(.addTrack(index: 3))
    e.edit(.addTextClip(track: e.snapshot.tracks[3].id, at: T(5), duration: T(2), text: nil))
    guard e.reverseAll() else { return ["failed": "no copies"] }
    func frame(_ seconds: Double) -> String {
        let path = scratch.appendingPathComponent("v4.png").path
        var said = e.tool("render_frame", ["t": Int(T(seconds)), "path": path])["text"] as? String ?? ""
        for (place, id) in e.clips.enumerated() {
            said = said.replacingOccurrences(of: "Clip \(id) ", with: "Clip #\(place) ")
        }
        return said.replacingOccurrences(of: path, with: "PATH")
    }
    let ready = frame(1)
    e.hideCopies()
    var out: [String: Any] = ["ready": ready, "slate": frame(1), "past": frame(6)]
    e.edit(.setTrack(track: e.snapshot.tracks[1].id, hidden: true))
    out["hidden"] = frame(1)
    e.edit(.nest(clips: [e.clips[0]]))
    out["nested"] = frame(1)
    e.open(e.snapshot.nests[0].id)
    out["open"] = frame(1)
    return out
}

row("V5") {
    let e = Editor(three)
    defer { e.end() }
    e.edit(.addTrack(index: 3))
    e.edit(.addTextClip(track: e.snapshot.tracks[3].id, at: T(3), duration: T(1), text: nil))
    guard e.reverseAll() else { return ["failed": "no copies"] }
    var out: [String: Any] = ["ready": warned(e, e.export("h264", "ready.mp4"))]
    e.hideCopies()
    out["movie"] = warned(e, e.export("h264", "v5.mp4"))
    out["sound"] = warned(e, e.export("audio_wav", "v5.wav"))
    out["gif"] = warned(e, e.export("gif", "v5.gif"))
    // Past the clips' 2 s.
    e.doc.inOutRange = (start: T(3), end: T(4))
    out["range"] = warned(e, e.export("h264", "v5r.mp4", range: true))
    // The picture of one off and the sound of the others.
    e.edit(
        .setTrack(track: e.snapshot.tracks[1].id, hidden: true),
        .setTrack(track: e.snapshot.tracks[0].id, muted: true),
        .setTrack(track: e.snapshot.tracks[2].id, muted: true))
    out["muted"] = warned(e, e.export("h264", "v5m.mp4"))
    return out
}

row("V6") {
    // The export waits 4 s for another clip's masks; the copies come back in that time, or not.
    let e = Editor(["talk.mp4", "mute.mp4"])
    defer { e.end() }
    guard e.reverseAll() else { return ["failed": "no copies"] }
    e.edit(.setReversed(clip: e.clips[1], reversed: false))
    var out: [String: Any] = [:]
    for back in [false, true] {
        e.hideCopies()
        e.edit(.setVideo(clips: [e.clips[1]], patch: VideoPatch(cutout: .some(CutoutProps(
            background: .remove, edge: back ? 0.1 : 0.2)))))
        // Masks are kept per file: a second run would find the first's.
        try? FileManager.default.removeItem(
            at: e.doc.cacheDirectory!.appendingPathComponent("analysis"))
        let exporter = Exporter()
        var outcome: Result<URL, any Error>?
        let began = Date()
        exporter.export(
            project: e.doc.project, urls: e.doc.mediaURLs(),
            settings: try! ReelExport.settings(e.doc.project, preset: "h264", overrides: nil),
            to: scratch.appendingPathComponent("v6-\(back).mp4"), progress: { _ in },
            completion: { outcome = $0 })
        spin(1)
        if back { e.returnCopies() }
        waitUntil(60) { outcome != nil }
        var why = outcome == nil ? "no answer" : ""
        if case .failure(let error)? = outcome { why = error.localizedDescription }
        out[back ? "landed" : "stayed"] = [
            "why": why, "clips": exporter.reverseWarnings.map { e.clips.firstIndex(of: $0.clip) ?? -1 },
            "seconds": Date().timeIntervalSince(began)]
        if !back { e.returnCopies() }
    }
    return out
}

row("V7") {
    // Export…'s sheet and the queue's row: the count on the line, the list in the tooltip.
    let e = Editor(["talk.mp4"])
    defer { e.end() }
    guard e.reverseAll() else { return ["failed": "no copies"] }
    e.hideCopies()
    let settings = try! ReelExport.settings(e.doc.project, preset: "h264", overrides: nil)
    let sheet = e.put(ExportProgressSheetController(
        project: e.doc.project, urls: e.doc.mediaURLs(), settings: settings,
        to: scratch.appendingPathComponent("v7.mp4")))
    func line() -> NSTextField? {
        walk(sheet.view).compactMap { $0 as? NSTextField }.first { $0.stringValue.hasPrefix("Exported") }
    }
    waitUntil(60) { line() != nil }
    let queue = ExportQueueController()
    let id = queue.enqueue(
        project: e.doc.project, urls: e.doc.mediaURLs(), settings: settings,
        to: scratch.appendingPathComponent("v7q.mp4"))
    waitUntil(60) { queue.isIdle }
    let job = queue.job(id)!
    return ["line": line()?.stringValue ?? "", "tooltip": line()?.toolTip ?? "",
            "queue": ExportQueueRowView.status(job), "queue_tooltip": ExportQueueRowView.toolTip(for: job)]
}

/// talk.mp4 reversed with its copy away, and mute.mp4 waiting 4 s for its masks.
func waitingForMasks() -> Editor? {
    let e = Editor(["talk.mp4", "mute.mp4"])
    guard e.reverseAll() else { return nil }
    e.edit(.setReversed(clip: e.clips[1], reversed: false))
    e.hideCopies()
    e.edit(.setVideo(clips: [e.clips[1]], patch: VideoPatch(cutout: .some(CutoutProps(background: .remove)))))
    return e
}
row("V8") {
    // render_frame on the server's thread, the project edited while it waits.
    guard let e = waitingForMasks() else { return ["failed": "no copies"] }
    defer { e.end() }
    let path = scratch.appendingPathComponent("v8.png").path
    let asked = e.doc.project
    let text = "{\"t\": \(T(1)), \"path\": \"\(path)\"}"
    var said = ""
    let began = Date()
    Thread.detachNewThread {
        let got = AgentServer.shared.execute(tool: "render_frame", argumentsJSON: text)
        DispatchQueue.main.async { said = got }
    }
    spin(1)
    let held = ReverseSource.shared.pinnedResolution(for: asked) != nil && said.isEmpty
    e.edit(.addMarker(at: T(1)))
    waitUntil(40) { !said.isEmpty }
    return ["held": held, "named": said.contains("Clip \(e.clips[0]) is drawn as a slate"),
            "seconds": Date().timeIntervalSince(began), "moved": e.doc.project !== asked,
            "let_go": ReverseSource.shared.pinnedResolution(for: asked) == nil]
}
row("V9") {
    // Export…'s sheet, a queued job of the same project over first, and the project edited after it.
    guard let e = waitingForMasks() else { return ["failed": "no copies"] }
    defer { e.end() }
    let asked = e.doc.project
    let settings = { (preset: String) in try! ReelExport.settings(asked, preset: preset, overrides: nil) }
    let sheet = e.put(ExportProgressSheetController(
        project: asked, urls: e.doc.mediaURLs(), settings: settings("h264"),
        to: scratch.appendingPathComponent("v9.mp4")))
    let queue = ExportQueueController()
    let id = queue.enqueue(
        project: asked, urls: e.doc.mediaURLs(), settings: settings("audio_wav"),
        to: scratch.appendingPathComponent("v9.wav"))
    waitUntil(3) { queue.isIdle }
    let first = queue.job(id)?.state == .completed
        && !texts(sheet.view).contains { $0.hasPrefix("Exported") }
    e.edit(.addMarker(at: T(1)))
    waitUntil(60) { texts(sheet.view).contains { $0.hasPrefix("Exported") } }
    // A job pins at its launch what it read when queued: a copy found since stays found.
    let found = ReverseResolution(ready: [7: scratch], pending: [8])
    ReverseSource.shared.pin(found, for: asked)
    ReverseSource.shared.pin(ReverseResolution(ready: [:], pending: [7, 8]), for: asked)
    let joined = ReverseSource.shared.pinnedResolution(for: asked)
    ReverseSource.shared.unpin(asked)
    ReverseSource.shared.unpin(asked)
    return ["joined": joined?.ready[7] == scratch && joined?.pending == [8], "queued_first": first, "line": texts(sheet.view).first { $0.hasPrefix("Exported") } ?? "",
            "let_go": ReverseSource.shared.pinnedResolution(for: asked) == nil]
}

row("V10") {
    // The Look gallery's tiles of a clip that is black, then white: reversed, white first.
    let e = Editor(["halves.mp4"])
    defer { e.end() }
    guard e.reverseAll() else { return ["failed": "no copies"] }
    let folder = scratch.appendingPathComponent("looks")
    UserDefaults.standard.set(folder.path, forKey: "RCDevLookGalleryDump")
    UserDefaults.standard.set(false, forKey: InspectorSection.collapsedKeyPrefix + "video.look")
    e.doc.selection = Set(e.clips)
    e.controller.setPlayhead(T(0.5))
    e.controller.viewStateDidChange()
    let pane = ClipPane(inspector: e.controller.inspector!)
    pane.binding.invalidate()
    pane.choose(.color)
    pane.rebuild()
    pane.frame = NSRect(x: 0, y: 0, width: 300, height: 900)
    e.window.contentView!.addSubview(pane)
    pane.refresh()
    func names() -> [String] {
        (try? FileManager.default.contentsOfDirectory(atPath: folder.path))?.sorted() ?? []
    }
    waitUntil(20) {
        names().contains {
            FileManager.default.fileExists(atPath: folder.appendingPathComponent("\($0)/manifest.json").path)
        }
    }
    guard let last = names().last else { return ["failed": "no tiles"] }
    var bright: [String: Int] = [:]
    for name in ["none", "warm", "cool"] {
        let file = folder.appendingPathComponent("\(last)/\(name).png")
        guard let data = try? Data(contentsOf: file), let image = NSBitmapImageRep(data: data),
            let color = image.colorAt(x: image.pixelsWide / 2, y: image.pixelsHigh / 2)
        else { continue }
        bright[name] = Int(color.greenComponent * 100)
    }
    return ["bright": bright]
}

// MARK: - G a graphic's warnings in an image sequence

func module(_ text: String) -> String {
    "export const meta = { name: \"M\", durationInFrames: 30, width: 200, height: 100 };\n"
        + "export function render(frame, props, ctx) {\n  \(text)\n}\n"
}
func font(_ name: String) -> String {
    module("return svg(ctx, `<text x=\"10\" y=\"50\" font-family=\"'\(name)'\" font-size=\"30\" "
        + "fill=\"#ffffff\">Hi</text>`);")
}
row("G1") {
    let e = Editor()
    defer { e.end() }
    let store = e.doc.graphicStore!
    let plain = module("return svg(ctx, `<rect width=\"9\" height=\"9\" fill=\"#ffffff\"/>`);")
    for (name, text) in [("nofont", font("Nope Sans")), ("late", font("Late Sans")), ("plain", plain),
                         ("fails", module("if (frame > 3) throw new Error(\"boom\"); return svg(ctx, ``);"))] {
        try! store.write(name: name, source: text)
    }
    store.rescan()
    func only(_ names: String...) {
        e.edits(e.snapshot.clips.map { .delete(clips: [$0.id]) })
        for (index, name) in names.enumerated() {
            e.doc.playhead = T(Double(index))
            _ = e.tool("insert_graphic", ["name": name, "from": "project"])
        }
    }
    func got(_ preset: String) -> [String: Any] {
        let answer = e.export(preset, "g1.\(preset == "gif" ? "gif" : "png")")
        let warnings = answer["graphic_warnings"] as? [[String: Any]]
        return ["names": warnings?.compactMap { $0["name"] as? String } ?? [], "key": warnings != nil,
                "message": answer["message"] ?? "", "status": answer["status"] ?? "",
                "reason": answer["reason"] ?? ""]
    }
    only("nofont", "late")
    var out: [String: Any] = ["gif": got("gif"), "apng": got("apng"), "movie": got("h264")]
    only("plain")
    out["plain"] = got("gif")
    only("nofont", "fails")
    out["fails"] = got("gif")
    return out
}

// MARK: - I placing a graphic

/// Insert ▸ Graphic…'s sheet up with `title` chosen in `category`.
func browser(_ e: Editor, _ category: String, _ title: String) -> (NSButton, NSTextField)? {
    e.controller.showGraphicBrowser(nil)
    guard waitUntil(5, { e.sheet?.contentViewController is GraphicBrowserSheetController }),
        let view = e.sheet?.contentView
    else { return nil }
    func find<V: NSView>(_ id: String) -> V? {
        walk(view).first { $0.accessibilityIdentifier() == id } as? V
    }
    for (id, text) in [("graphicbrowser.categories", category), ("graphicbrowser.graphics", title)] {
        guard let table: NSTableView = find(id),
            let row = (0..<table.numberOfRows).first(where: {
                (table.view(atColumn: 0, row: $0, makeIfNecessary: true) as? NSTableCellView)?
                    .textField?.stringValue == text
            })
        else { return nil }
        table.selectRowIndexes(IndexSet(integer: row), byExtendingSelection: false)
    }
    guard let insert: NSButton = find("graphicbrowser.insert"),
        let message: NSTextField = find("graphicbrowser.message")
    else { return nil }
    return (insert, message)
}
/// What pressing Insert `times` times did.
func inserting(
    _ e: Editor, _ category: String = "Titles & Text", _ title: String = "Lower third", times: Int = 2
) -> [String: Any] {
    guard let (insert, message) = browser(e, category, title) else { return ["failed": "no browser"] }
    let before = e.doc.project
    let step = e.undo
    var said = ""
    for _ in 0..<times where e.sheet?.contentViewController is GraphicBrowserSheetController {
        _ = NSApp.sendAction(insert.action!, to: insert.target, from: insert)
        said = message.stringValue
        spin(0.4)
    }
    let stays = e.sheet?.contentViewController is GraphicBrowserSheetController
    let alert = e.sheet != nil && !stays
    let modules = e.doc.graphicStore!.scan.modules.keys.sorted()
    let out: [String: Any] = [
        "stays": stays, "alert": alert, "said": said, "modules": modules,
        "untouched": e.doc.project === before && e.undo == step,
    ]
    if let sheet = e.sheet { e.window.endSheet(sheet); waitUntil(5) { e.sheet == nil } }
    spin(0.2)
    return out
}
/// Tracks to the document's limit of 64, nests' counted, the front one full at the playhead.
func fillTracks(_ e: Editor) {
    let have = e.snapshot.tracks.count + e.snapshot.nests.reduce(0) { $0 + $1.tracks.count }
    e.edits((0..<(64 - have)).map { _ in .addTrack(index: e.snapshot.tracks.count) })
    e.edit(.addTextClip(track: e.snapshot.tracks.last!.id, at: 0, duration: T(5), text: nil))
}
/// Clips to `left` under the document's limit of 4,096, nests' counted, on a track of their own.
func fillClips(_ e: Editor, leaving left: Int) {
    let have = ShotSplit.clipCount(e.snapshot)
    let need = 4096 - left - have
    e.edit(.addTrack(index: 0))
    let track = e.snapshot.tracks[0].id
    e.edit(.addTextClip(track: track, at: T(100), duration: T(1), text: nil))
    var made = [e.snapshot.clips.first { $0.track == track }!.id]
    while made.count < need {
        let known = Set(e.snapshot.clips.map(\.id))
        let some = Array(made.prefix(need - made.count))
        e.edit(.duplicate(clips: some, delta: T(Double(made.count)), track: nil))
        made += e.snapshot.clips.map(\.id).filter { !known.contains($0) }.sorted()
    }
}

row("I1") {
    let e = Editor()
    defer { e.end() }
    e.edit(.setCanvas(width: 10000, height: 1080))
    var out: [String: Any] = ["wide": inserting(e)]
    e.edit(.setCanvas(width: 640, height: 9000))
    out["tall"] = inserting(e, times: 1)
    e.edit(.setCanvas(width: 8192, height: 1080))
    out["most"] = inserting(e, times: 1)
    out["placed"] = e.snapshot.clips.count
    return out
}

row("I2") {
    let e = Editor()
    defer { e.end() }
    fillTracks(e)
    var out: [String: Any] = ["template": inserting(e)]
    try! e.doc.graphicStore!.write(name: "mine", source: module("return svg(ctx, ``);"))
    e.doc.graphicStore!.rescan()
    out["project"] = inserting(e, "This Project", "M")
    e.edit(.removeTrack(track: e.snapshot.tracks[0].id))
    out["room"] = inserting(e, times: 1)
    return out
}

row("I3") {
    // A nest frozen 10,000 wide in a canvas that is 640 again; then a small one in a wide canvas.
    let e = Editor()
    defer { e.end() }
    e.edit(.setCanvas(width: 10000, height: 1080))
    e.edit(.addTextClip(track: e.snapshot.tracks[0].id, at: 0, duration: T(5), text: nil))
    e.edit(.nest(clips: [e.snapshot.clips[0].id]))
    e.edit(.setCanvas(width: 640, height: 360))
    e.open(e.snapshot.nests[0].id)
    var out: [String: Any] = ["wide_nest": inserting(e, times: 1)]
    _ = e.tool("set_scope")
    e.edits(e.snapshot.clips.map { .delete(clips: [$0.id]) })
    e.edit(.addTextClip(track: e.snapshot.tracks[0].id, at: 0, duration: T(5), text: nil))
    e.edit(.nest(clips: [e.snapshot.clips[0].id]))
    let small = e.snapshot.nests.first { $0.id == e.snapshot.clips[0].source.nestID }!.id
    e.edit(.setCanvas(width: 10000, height: 1080))
    e.open(small)
    out["small_nest"] = inserting(e, times: 1)
    out["inside"] = e.snapshot.nests.first { $0.id == small }!.clips.count
    return out
}

row("I4") {
    // insert_graphic, and add_graphic_clip, whose sentence is the core's own.
    let e = Editor()
    defer { e.end() }
    e.edit(.setCanvas(width: 10000, height: 1080))
    func modules() -> [String] { e.doc.graphicStore!.scan.modules.keys.sorted() }
    let template = e.tool("insert_graphic", ["name": "lower-third", "from": "template"])
    let left = modules()
    try! e.doc.graphicStore!.write(
        name: "bare", source: "export function render(f, p, ctx) { return svg(ctx, ``); }\n")
    e.doc.graphicStore!.rescan()
    let mine = e.tool("insert_graphic", ["name": "bare", "from": "project"])
    let raw = e.tool("add_graphic_clip", [
        "track": Int(e.snapshot.tracks[0].id), "at": 0, "name": "bare"])
    e.edit(.setCanvas(width: 640, height: 360))
    fillTracks(e)
    let full = e.tool("insert_graphic", ["name": "lower-third", "from": "template"])
    let out: [String: Any] = [
        "template": template["text"] ?? "\(template)", "left": left, "mine": mine["text"] ?? "\(mine)",
        "raw": raw["text"] ?? "\(raw)", "full": full["text"] ?? "\(full)", "after": modules()]
    e.edit(.removeTrack(track: e.snapshot.tracks[0].id))
    let placed = e.tool("insert_graphic", ["name": "lower-third", "from": "template"])
    return out.merging(["placed": placed["name"] ?? "\(placed)"]) { a, _ in a }
}

row("I5") {
    // Add Shortcut Overlays: the menu's and the tool's, then room made.
    let e = Editor(["screen.mov"])
    defer { e.end() }
    e.edit(.setMediaCursorRaw(
        media: e.clip(e.clips[0]).source.mediaID!,
        cursor: ["path": fixtures.appendingPathComponent("screen.fjcursor").path, "in_picture": false]))
    func modules() -> [String] { e.doc.graphicStore!.scan.modules.keys.sorted() }
    func menu() -> [String: Any] {
        e.doc.selection = [e.clips[0]]
        e.controller.viewStateDidChange()
        let (before, step) = (e.doc.project, e.undo)
        e.controller.addShortcutOverlays(nil)
        waitUntil(10) { !ShortcutOverlays.isPending(e.doc) }
        spin(0.4)
        let said = e.sheet?.contentView.map(texts) ?? []
        if let sheet = e.sheet { e.window.endSheet(sheet); waitUntil(5) { e.sheet == nil } }
        return ["said": said, "untouched": e.doc.project === before && e.undo == step, "modules": modules()]
    }
    e.edit(.setCanvas(width: 10000, height: 1080))
    var out: [String: Any] = ["wide": menu()]
    let answer = e.tool("add_shortcut_overlays", ["clip": Int(e.clips[0])])
    out["tool"] = ["said": answer["text"] ?? "\(answer)", "modules": modules()]
    e.edit(.setCanvas(width: 640, height: 360))
    fillTracks(e)
    out["full"] = menu()
    e.edit(.removeTrack(track: e.snapshot.tracks[1].id))
    let placed = menu()
    out["placed"] = placed
    out["overlays"] = e.snapshot.clips.filter { $0.graphic != nil }.count
    // The module is there now, and used again.
    e.edit(.setCanvas(width: 10000, height: 1080))
    out["reused"] = menu()
    return out
}

// MARK: - A sound

/// A `LoudnessReading` that needs nothing of the caches.
func reading(_ clip: UInt32, _ media: UInt32) -> AudioNormalize.LoudnessReading {
    AudioNormalize.LoudnessReading(clip: clip, media: media, lufs: -23, truePeak: 0.3)
}
row("A1") {
    // Match Audio's count, over hand-made inputs: a reference and two targets.
    let e = Editor(["noise1.wav", "noise2.wav", "noise3.wav"])
    defer { e.end() }
    let media = e.clips.map { e.clip($0).source.mediaID! }
    func counted(eq: Bool, loudness: Bool = true, dry: Bool = false, mute first: Bool = false) -> [String] {
        let speech = [Bool](repeating: true, count: 300)
        let targets = [1, 2].map { n in
            AudioMatch.Target(
                clip: e.clips[n], media: media[n], loudness: reading(e.clips[n], media[n]),
                speech: eq ? (first && n == 1 ? [] : speech) : nil,
                current: e.clip(e.clips[n]).audio ?? AudioProps())
        }
        let input = AudioMatch.Input(
            reference: AudioMatch.Reference(
                clip: e.clips[0], media: media[0],
                loudness: ClipLoudness.Reading(
                    lufs: -20, truePeak: 0.3, playedTicks: T(3), steps: [], stepPeaks: [], stepSources: [], stepHighs: []),
                speech: eq ? speech : nil),
            targets: targets, problems: [], loudness: loudness, eq: eq)
        let run = AudioMatchRun(document: e.doc, input: input)
        var said: [String] = []
        run.progress = { (clip: Int, count: Int) in said.append("\(clip)/\(count)") }
        var over = false
        run.start { _ in over = true }
        waitUntil(60) { over }
        run.finish()
        return over ? said : ["no answer"]
    }
    var out: [String: Any] = [
        "both": counted(eq: true), "tone": counted(eq: true, loudness: false),
        "skipped": counted(eq: true, mute: true), "plain": counted(eq: false)]
    e.edit(.setAudio(
        clips: [e.clips[1], e.clips[2]],
        patch: AudioPatch(compressor: .some(CompressorProps()))))
    out["chained"] = counted(eq: false)
    return out
}

/// The "Status" read-out of the Sound sub-tab's section `id` with `clips` selected.
func status(_ e: Editor, _ clips: [UInt32], _ id: String) -> String {
    e.doc.selection = Set(clips)
    e.controller.viewStateDidChange()
    e.controller.inspector!.binding.invalidate()
    let pane = ClipPane(inspector: e.controller.inspector!)
    pane.binding.invalidate()
    pane.choose(.sound)
    pane.rebuild()
    pane.refresh()
    guard let section = pane.sections.first(where: { $0.id == id }) else { return "no section" }
    let row = walk(section).compactMap { $0 as? InspectorRowView }.first { row in
        row.arrangedSubviews.contains { ($0 as? InspectorRowLabel)?.stringValue == "Status" }
    }
    return row.flatMap { row in walk(row).lazy.compactMap { $0 as? OptionDisplayControl }.first }?
        .text ?? "no row"
}
row("A2") {
    let e = Editor(["talk.mp4", "tone.m4a"])
    defer { e.end() }
    e.edit(.setAudio(clips: e.clips, patch: AudioPatch(isolation: 0.8)))
    e.edit(.setAudio(clips: e.clips, patch: AudioPatch(voice: .some(VoiceProps(kind: .robot)))))
    e.edit(.addTrack(index: 2))
    e.edit(.moveClip(clips: [e.clips[1]], delta: T(3)))
    e.edit(.addTextClip(track: e.snapshot.tracks[2].id, at: 0, duration: T(1), text: nil))
    let title = e.snapshot.clips.map(\.id).max()!
    var out: [String: Any] = [:]
    for id in ["audio.isolation", "audio.voice"] {
        out[id] = [
            "alone": status(e, [e.clips[1]], id), "title_first": status(e, [title, e.clips[1]], id),
            "two": status(e, e.clips, id)]
    }
    // A picture and its detached sound start together.
    e.edit(.detachAudio(clip: e.clips[0]))
    let sound = e.snapshot.clips.first { $0.linked == e.clips[0] }!.id
    for id in ["audio.isolation", "audio.voice"] {
        out[id + ".pair"] = [status(e, [sound], id), status(e, [e.clips[0], sound], id)]
    }
    return out
}

// MARK: - T Timecode in milliseconds

row("T1") {
    var out: [String: Any] = [:]
    for frames in [true, false] {
        let e = Editor(["talk.mp4", "tone.m4a"])
        e.edit(.setCanvas(timecodeFrames: frames))
        e.edit(.trimEnd(clip: e.clips[0], to: T(1.5)))
        var made: [String: Any] = [
            "speed": SpeedSheetController.readout(
                of: [e.clips[0]], rate: 2, keepPitch: true, in: e.doc.project),
            "ramp": SpeedRampSheetController.readout(
                of: .addSpeedRamp(clip: e.clips[0], shape: .speedDip, rate: 0.5), clip: e.clips[0],
                shape: .speedDip, span: nil, in: e.doc.project).lines.first ?? "",
            "voice": SilenceDetector.VoiceAnswer(
                clip: e.clips[0], media: 0, span: SilenceDetector.Span(start: T(1.5), end: T(2)),
                judgedByLevel: false, waiting: false, proposed: false).label(in: e.snapshot),
        ]
        let sheet = e.put(ExportSheetController(editor: e.controller))
        spin(0.2)
        made["export"] = sheet.summaryLabel.stringValue
        // An agent's change under the open sheet.
        e.edit(.setCanvas(timecodeFrames: !frames))
        spin(0.2)
        made["export_after"] = sheet.summaryLabel.stringValue
        e.edit(.setCanvas(timecodeFrames: frames))
        e.window.endSheet(e.sheet!)
        waitUntil(5) { e.sheet == nil }
        // Silence: half.m4a's second half has none of its tone.
        let input = try! MediaImporter.probeBlocking(url: fixtures.appendingPathComponent("half.m4a"))
        e.edits(e.clips.map { .delete(clips: [$0]) })
        e.edit(.addMedia(descriptor: input))
        e.edit(.addClip(track: e.snapshot.tracks[0].id, media: e.snapshot.media.last!.id, at: 0))
        e.doc.generateCaches()
        var said = ""
        waitUntil(30) {
            guard let read = SilenceDetector.read(from: e.doc) else { return false }
            let sheet = SilenceSheetController(document: e.doc, editor: e.controller, input: read)
            said = texts(sheet.view).first { $0.contains("removes") } ?? ""
            return !said.isEmpty
        }
        made["silence"] = said
        // A GIF's frame that can't be drawn: the clips have gone since it was asked for.
        let gif = try! ReelExport.settings(e.doc.project, preset: "gif", overrides: nil)
        e.edits(e.snapshot.clips.map { .delete(clips: [$0.id]) })
        let writer = try! ImageSequenceWriter(
            project: e.doc.project, urls: [:], settings: gif, options: .none, graphics: nil,
            to: scratch.appendingPathComponent("t1.gif"))
        var failed: String?
        writer.start { if case .failure(let error) = $0 { failed = error.localizedDescription } else { failed = "" } }
        waitUntil(20) { failed != nil }
        made["frame"] = failed ?? "no answer"
        out[frames ? "frames" : "milliseconds"] = made
        e.end()
    }
    return out
}

row("T2") {
    // The Media tab's row, drawn again when the setting changes under it.
    let e = Editor(["talk.mp4"])
    defer { e.end() }
    let pane = MediaPane(inspector: e.controller.inspector!)
    pane.binding.invalidate()
    pane.rebuild()
    pane.frame = NSRect(x: 0, y: 0, width: 300, height: 600)
    pane.layoutSubtreeIfNeeded()
    pane.refresh()
    e.window.contentView!.addSubview(pane)
    spin(0.3)
    e.window.contentView!.displayIfNeeded()
    let found = walk(pane).compactMap { $0 as? MediaRowView }.first!
    func paint() -> Data {
        let image = found.bitmapImageRepForCachingDisplay(in: found.bounds)!
        found.cacheDisplay(in: found.bounds, to: image)
        e.window.contentView!.displayIfNeeded()
        return image.tiffRepresentation!
    }
    // Read on the layer: the view's own getter reads false straight after `needsDisplay = true` (B50).
    func dirty() -> Bool { found.layer!.needsDisplay() }
    let first = paint()
    pane.binding.invalidate()
    pane.refresh()
    let still = dirty()
    e.edit(.setCanvas(timecodeFrames: false))
    pane.binding.invalidate()
    pane.refresh()
    let asked = dirty()
    let second = paint()
    e.edit(.setCanvas(timecodeFrames: true))
    pane.binding.invalidate()
    pane.refresh()
    return ["still": still, "asked": asked, "changed": first != second, "back": paint() == first]
}

// MARK: - C Consolidate Media

func saved(_ e: Editor, _ name: String) -> Bool {
    var done = false
    e.doc.save(
        to: scratch.appendingPathComponent(name + ".framejob"),
        ofType: ProjectDocument.projectTypeIdentifier, for: .saveAsOperation
    ) { done = $0 == nil }
    return waitUntil(20) { done }
}
row("C1") {
    // The sentences, over plans made by hand.
    let here = URL(fileURLWithPath: "/tmp")
    func plan(_ movies: Int, _ cursors: Int, relink: Int = 0, missing: [String] = [], gone: [String] = [])
        -> MediaConsolidator.Plan
    {
        let copy = MediaConsolidator.Copy(
            media: 1, name: "a", source: here, destination: here, bytes: 1000)
        let cursor = MediaConsolidator.CursorCopy(
            media: 1, name: "a", source: here, destination: here, bytes: 1000, inPicture: false, movie: nil)
        return MediaConsolidator.Plan(
            directory: here, copies: Array(repeating: copy, count: movies), relinks: [], aliases: [],
            missing: missing, bytes: 2000, cursorCopies: Array(repeating: cursor, count: cursors),
            cursorRelinks: Array(repeating: cursor, count: relink), missingCursors: gone)
    }
    let gone = ["A.fjcursor", "B.fjcursor", "C.fjcursor", "D.fjcursor"]
    return [
        "cursor": plan(0, 1).opening, "both": plan(2, 1).opening, "relink": plan(0, 0, relink: 1).opening,
        "none": plan(0, 0).nothingToDo, "movie": plan(0, 0, missing: ["x.mov"]).nothingToDo,
        "one": plan(0, 0, gone: [gone[0]]).nothingToDo, "four": plan(0, 0, gone: gone).nothingToDo,
        "two_kinds": plan(0, 0, missing: ["x.mov", "y.mov"], gone: Array(gone.prefix(2))).nothingToDo,
        "empty": plan(0, 0, gone: gone).isEmpty,
    ]
}
row("C2") {
    // The tool and the alert, with a cursor file that went after the movie was brought in.
    let folder = scratch.appendingPathComponent("c2")
    try! FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    let cursor = folder.appendingPathComponent("Recording.fjcursor")
    try! FileManager.default.copyItem(at: fixtures.appendingPathComponent("screen.fjcursor"), to: cursor)
    let e = Editor(["talk.mp4", "screen.mov"])
    defer { e.end() }
    let screen = e.clip(e.clips[1]).source.mediaID!
    e.edit(.setMediaCursorRaw(media: screen, cursor: ["path": cursor.path, "in_picture": false]))
    guard saved(e, "c2") else { return ["failed": "not saved"] }
    try! FileManager.default.removeItem(at: cursor)
    let first = e.tool("consolidate_media")
    let again = e.tool("consolidate_media")
    e.controller.consolidateMedia(nil)
    waitUntil(5) { e.sheet != nil }
    let alert = e.sheet?.contentView.map(texts) ?? []
    if let sheet = e.sheet { e.window.endSheet(sheet); waitUntil(5) { e.sheet == nil } }
    e.edit(.setMediaCursor(media: screen, cursor: nil))
    let clean = e.tool("consolidate_media")
    return [
        "first": [first["copied"] ?? -1, first["missing_cursors"] ?? []],
        "again": [again["copied"] ?? -1, again["missing_cursors"] ?? []], "note": again["note"] ?? "",
        "alert": alert, "clean": [clean["copied"] ?? -1, clean["note"] ?? "", clean["missing_cursors"] == nil],
    ]
}

row("C3") {
    // One missing cursor file that two media share; and a cursor file whose movie could not be copied.
    let shared = scratch.appendingPathComponent("shared.fjcursor")
    try! FileManager.default.copyItem(at: fixtures.appendingPathComponent("screen.fjcursor"), to: shared)
    let e = Editor(["talk.mp4", "screen.mov"])
    defer { e.end() }
    for media in e.snapshot.media {
        e.edit(.setMediaCursorRaw(media: media.id, cursor: ["path": shared.path, "in_picture": false]))
    }
    guard saved(e, "c3") else { return ["failed": "not saved"] }
    try! FileManager.default.removeItem(at: shared)
    let missing = (try? MediaConsolidator.plan(for: e.doc))?.missingCursors ?? []
    let folder = scratch.appendingPathComponent("c3")
    let movie = folder.appendingPathComponent("m.mov")
    let ran = MediaConsolidator.run(MediaConsolidator.Plan(
        directory: folder,
        copies: [MediaConsolidator.Copy(
            media: 1, name: "m.mov", source: scratch.appendingPathComponent("none.mov"),
            destination: movie, bytes: 1)],
        relinks: [], aliases: [], missing: [], bytes: 2,
        cursorCopies: [MediaConsolidator.CursorCopy(
            media: 1, name: "m.fjcursor", source: fixtures.appendingPathComponent("screen.fjcursor"),
            destination: folder.appendingPathComponent("m.fjcursor"), bytes: 1, inPicture: false,
            movie: movie)]))
    return ["missing": missing, "failures": ran.failures.count, "last": ran.failures.last ?? "",
            "summary": ran.summary]
}

// MARK: - N an error in a nest and out of one

row("N1") {
    /// A shot over a camera that stopped and started, `left` clips under the limit.
    func switched(nested: Bool, leaving left: Int) -> [String: Any] {
        let e = Editor(["talk.mp4", "mute.mp4"])
        defer { e.end() }
        let shot = e.clips[0]
        let camera = e.snapshot.tracks[1].id
        // Two clips of the camera meeting under the shot.
        e.edit(.split(clips: [e.clips[1]], at: T(1)))
        if nested { e.edit(.nest(clips: e.snapshot.clips.map(\.id))) }
        fillClips(e, leaving: left)
        if nested { e.open(e.snapshot.nests[0].id) }
        e.doc.selection = [shot]
        e.controller.viewStateDidChange()
        let track = e.doc.editedProject.snapshot.tracks.first { track in
            e.doc.editedProject.snapshot.clips.contains { $0.track == track.id && $0.id != shot }
                && (nested || track.id == camera)
        }!.id
        let item = NSMenuItem()
        item.representedObject = NSNumber(value: track)
        let (before, total) = (e.doc.project, ShotSplit.clipCount(e.snapshot))
        refusals = []
        e.controller.switchAngle(item)
        spin(0.5)
        return [
            "total": total, "said": refusals, "alert": e.sheet != nil,
            "untouched": e.doc.project === before, "selected": e.doc.selection == [shot],
            "real": e.doc.selection.allSatisfy { e.doc.editedProject.snapshot.clip($0) != nil },
            "pieces": e.doc.selection.count]
    }
    return [
        "timeline": switched(nested: false, leaving: 0), "nest": switched(nested: true, leaving: 0),
        "room": switched(nested: false, leaving: 1), "nest_room": switched(nested: true, leaving: 1)]
}
