// Edits and outputs that came out wrong (spec §11 #752, #753, #755, #765, #770, #778), through the
// app's own doors: the agent's tools (`AgentServer.execute`), the inspector's rows, the canvas pick
// and `Exporter`. Built by `wrong_edits_proof.py` over app/Sources through swift_build.py; it prints
// one JSON object per row and decides nothing.
//
// Runs: wrong_edits_probe <scratch folder> <fixtures> <rows> -RCDevDemoDriver YES
// -RCDevAnalysisHold 6, under a scratch CFFIXED_USER_HOME. The fixtures: G.mp4 (640x360, 10 s, green with a grey square of 120 px in the
// middle, a tone), H.mp4 (blue, a tone), two.srt and one.srt.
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

func say(_ row: String, _ fields: [String: Any]) {
    var line = fields
    line["row"] = row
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

var refusals: [String] = []
_ = NotificationCenter.default.addObserver(
    forName: .projectDocumentDidRefuse, object: nil, queue: nil
) { note in
    if let refusal = note.userInfo?["refusal"] as? ReelRefusal {
        refusals.append("\(refusal.op): \(refusal.reason)")
    }
}

_ = try! AgentServer.shared.prepareCatalog()

/// A 640x360 document in a window off the screen, one track per file, each file's clip at 0.
final class Editor {
    let doc = ProjectDocument()
    let controller: EditorViewController
    private let window: NSWindow
    var clips: [UInt32] = []

    init(_ files: [String] = []) {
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
        controller = EditorViewController(document: doc)
        window = OffWindow(
            contentRect: NSRect(x: -20000, y: -20000, width: 1440, height: 900),
            styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
        window.contentViewController = controller
        window.setFrame(NSRect(x: -20000, y: -20000, width: 1440, height: 900), display: false)
        doc.addWindowController(NSWindowController(window: window))
        NSDocumentController.shared.addDocument(doc)
        window.orderBack(nil)
        spin(0.3)
        doc.undoManager?.removeAllActions()
        refusals = []
    }

    var snapshot: ProjectSnapshot { doc.project.snapshot }
    var undo: String { doc.undoManager?.canUndo == true ? doc.undoManager!.undoActionName : "" }
    func edit(_ ops: ReelOp...) { doc.performGroupedEdit("Agent", ops) }
    func clip(_ id: UInt32) -> ClipSnapshot { snapshot.clip(id)! }
    func select(_ ids: UInt32...) {
        doc.selection = Set(ids)
        controller.viewStateDidChange()
        spin(0.05)
    }
    func playhead(_ seconds: Double) {
        controller.setPlayhead(T(seconds))
        controller.viewStateDidChange()
    }
    /// A tool's answer as the agent reads it.
    func tool(_ name: String, _ arguments: [String: Any]) -> [String: Any] {
        let text = String(
            decoding: try! JSONSerialization.data(withJSONObject: arguments), as: UTF8.self)
        let answer = AgentServer.shared.execute(tool: name, argumentsJSON: text)
        let whole = try? JSONSerialization.jsonObject(with: Data(answer.utf8)) as? [String: Any]
        let said = ((whole?["content"] as? [[String: Any]])?.first?["text"] as? String) ?? answer
        return (try? JSONSerialization.jsonObject(with: Data(said.utf8)) as? [String: Any])
            ?? ["text": said]
    }
    func end() {
        doc.undoManager?.removeAllActions()
        doc.updateChangeCount(.changeCleared)
        doc.close()
        spin(0.05)
    }
    /// The clip's Clip-tab sections, on the inspector's own binding.
    func sections(_ tab: ClipSubTab) -> [InspectorSection] {
        let pane = ClipPane(inspector: controller.inspector!)
        pane.binding.invalidate()
        pane.choose(tab)
        pane.rebuild()
        pane.refresh()
        return pane.sections
    }
}

// MARK: - S1 the Stroke row

if wanted.contains("S1") {
    let e = Editor()
    e.edit(.addShapeClip(track: e.snapshot.tracks[0].id, at: 0, duration: T(4)))
    let id = e.snapshot.clips[0].id
    e.select(id)
    func stroke() -> InspectorSection { e.sections(.shape).first { $0.id == "shape.stroke" }! }
    func menu(_ section: InspectorSection) -> NSMenu? {
        walk(section).compactMap { $0 as? InspectorRowView }.first { row in
            row.arrangedSubviews.contains { $0 is OptionCheckboxControl }
        }?.contextMenu()
    }
    func item(_ section: InspectorSection) -> NSMenuItem? { menu(section)?.items.first }
    var made: [String: Any] = [:]
    let fresh = stroke()
    let freshItem = item(fresh)
    made["fresh"] = ["title": freshItem?.title ?? "", "on": freshItem?.isEnabled ?? true,
                     "header": fresh.header.buttonTitle ?? ""]
    e.edit(.setShape(clips: [id], patch: ShapePatch(stroke: .some(nil))))
    e.controller.inspector!.binding.invalidate()
    let off = stroke()
    made["off"] = ["on": item(off)?.isEnabled ?? false, "header": off.header.buttonTitle ?? ""]
    menu(off)?.performActionForItem(at: 0)
    spin(0.05)
    made["back"] = e.clip(id).shape?.stroke == StrokeProps()
    made["default"] = e.clip(id).shape == ShapeProps()
    made["shapes"] = ["\(e.clip(id).shape!)", "\(ShapeProps())"]
    say("S1", made)
    e.end()
}

// MARK: - B Text Behind Subject

let tilted = VideoPatch(stage: .some(StagePatch(turn: 30)))
func behind(_ e: Editor, _ arguments: [String: Any]) -> [String: Any] {
    let before = e.snapshot.clips.count
    let answer = e.tool("text_behind_subject", arguments)
    let said = "\(answer)"
    let picked = answer["clip"] as? Int
    let made = ["clip": picked.map { p in e.clips.firstIndex { Int($0) == p } ?? -2 } ?? -1,
                "added": e.snapshot.clips.count - before,
                "filmed": said.contains("is filmed in 3D there"), "said": said] as [String: Any]
    if e.snapshot.clips.count > before { e.doc.undoManager?.undo(); spin(0.05) }
    return made
}

if wanted.contains("B1") {
    // H behind, G in front; G filmed, then both, then G flat with its camera on.
    let e = Editor(["H.mp4", "G.mp4"])
    let at = ["at": Int(T(1))]
    var made: [String: Any] = ["flat": behind(e, at)]
    e.edit(.setVideo(clips: [e.clips[1]], patch: tilted))
    made["passed_over"] = behind(e, at)
    made["named"] = behind(e, ["at": Int(T(1)), "clip": Int(e.clips[1])])
    e.select(e.clips[1])
    made["selected"] = behind(e, at)
    e.select(e.clips[0], e.clips[1])
    made["both_selected"] = behind(e, at)
    e.select()
    e.edit(.setVideo(clips: [e.clips[0]], patch: tilted))
    made["only"] = behind(e, at)
    e.edit(.setVideo(clips: [e.clips[1]], patch: VideoPatch(stage: .some(StagePatch(turn: 0)))))
    made["camera_flat"] = behind(e, at)
    say("B1", made)
    e.end()
}

if wanted.contains("B2") {
    // The menu item: on for a filmed clip, and it says why; off with nothing there.
    let e = Editor(["G.mp4"])
    let action = #selector(EditorViewController.insertTextBehindSubject(_:))
    func on() -> Bool { e.controller.validateBehindSubjectAction(action) ?? false }
    e.playhead(1)
    var made: [String: Any] = ["flat_on": on()]
    e.edit(.setVideo(clips: [e.clips[0]], patch: tilted))
    made["filmed_on"] = on()
    let before = e.snapshot.clips.count
    e.controller.insertTextBehindSubject(nil)
    made["added_filmed"] = e.snapshot.clips.count - before
    made["refusals"] = refusals
    e.playhead(20)
    made["empty_on"] = on()
    e.playhead(1)
    e.edit(.setVideo(clips: [e.clips[0]], patch: VideoPatch(stage: .some(nil))))
    e.controller.insertTextBehindSubject(nil)
    made["added_flat"] = e.snapshot.clips.count - before
    say("B2", made)
    e.end()
}

if wanted.contains("B3") {
    // The section's note, over a flat cut-out clip, a filmed one, and none.
    let e = Editor(["G.mp4", "H.mp4"])
    e.playhead(1)
    let title = e.clips[1]
    e.edit(.setVideo(clips: [title], patch: VideoPatch(behindSubject: true)))
    e.select(title)
    func note() -> String {
        e.controller.inspector!.binding.invalidate()
        let section = e.sections(.picture).first { $0.id == "video.behind_subject" }
        return section.map(walk)?.compactMap { $0 as? InspectorNoteLabel }.map(\.stringValue)
            .first { $0.contains("behind it") } ?? ""
    }
    var made: [String: Any] = ["uncut": note()]
    e.edit(.setVideo(clips: [e.clips[0]], patch: VideoPatch(cutout: .some(CutoutProps(background: .keep)))))
    made["cut"] = note()
    e.edit(.setVideo(clips: [e.clips[0]], patch: tilted))
    made["filmed"] = note()
    e.edit(.setVideo(clips: [e.clips[0]], patch: VideoPatch(cutout: .some(nil))))
    made["filmed_uncut"] = note()
    say("B3", made)
    e.end()
}

// MARK: - K the canvas pick

let corner = CGPoint(x: 60, y: 60)
/// What Pick from Canvas reads at `point` for `clip`, as bytes; -1 for nothing.
func pick(_ e: Editor, _ clip: UInt32, at point: CGPoint = corner, _ seconds: Double = 1) -> [Int] {
    let session = CanvasEyedropperSession(clips: [clip], base: nil)
    let project = session.bared(e.doc.editedProject, at: T(seconds))
    let frame = Exporter.renderFrame(
        project: project, urls: e.doc.mediaURLs(), at: T(seconds), maxWidth: nil)
    let color = frame.flatMap {
        CanvasEyedropperSession.keyColor(at: point, in: $0, canvas: e.snapshot.canvas)
    }
    return color.map { $0.prefix(3).map { Int(($0 * 255).rounded()) } } ?? [-1]
}

if wanted.contains("K1") {
    // Each thing that changes a colour or lets one through, on the clip itself.
    let e = Editor(["H.mp4", "G.mp4"])
    let green = e.clips[1]
    var made: [String: Any] = ["plain": pick(e, green)]
    let patches: [(String, VideoPatch)] = [
        ("invert", VideoPatch(filters: [FilterProps(kind: .invert, amount: 1)])),
        ("sepia", VideoPatch(filters: [FilterProps(kind: .sepia, amount: 1)])),
        ("noir", VideoPatch(filters: [FilterProps(kind: .noir, amount: 1)])),
        ("vignette", VideoPatch(filters: [FilterProps(kind: .vignette, amount: 1)])),
        ("key", VideoPatch(chroma: .some(ChromaProps(key: [0, 0.85, 0])))),
        ("opacity", VideoPatch(opacity: 0.4)),
        ("grade", VideoPatch(color: ColorPatch(brightness: 0.3))),
        ("blend", VideoPatch(blend: .screen)),
        ("fade", VideoPatch(motion: .some(MotionProps(inEdge: MotionEdge(kind: .fade, duration: T(4)))))),
        ("spotlight", VideoPatch(spotlight: .some(SpotlightProps(width: 80, height: 80, dim: 0.8)))),
        ("gone", VideoPatch(opacity: 0)),
        // The block round the point has its middle, which it shows, in the grey square.
        ("obscure", VideoPatch(obscure: [ObscureProps(x: -30, y: 68, width: 400, height: 200, kind: .pixelate)])),
    ]
    for (name, patch) in patches {
        e.edit(.setVideo(clips: [green], patch: patch))
        made[name] = pick(e, green, at: name == "obscure" ? CGPoint(x: 290, y: 248) : corner)
        e.doc.undoManager?.undo()
        spin(0.05)
    }
    say("K1", made)
    e.end()
}

if wanted.contains("K2") {
    // The button itself, with an action holding the key: two picks of one spot.
    let e = Editor(["H.mp4", "G.mp4"])
    let green = e.clips[1]
    e.edit(.addAction(clip: green, at: T(1), duration: T(1)))
    let action = e.clip(green).actions[0].id
    e.select(green)
    e.doc.selectAction(action)
    e.controller.viewStateDidChange()
    e.playhead(2)
    let plain = pick(e, green, 0.5)
    func click() -> [Int] {
        e.controller.pickChromaKey(nil)
        let canvas = e.controller.previewCanvas!
        let was = e.undo
        let steps = e.doc.undoManager!
        steps.removeAllActions()
        _ = was
        e.controller.chromaEyedropper?.onPick?(
            canvas.convert(canvas.canvasToView(corner), to: nil))
        waitUntil(10) { steps.canUndo }
        let end = e.clip(green).actions.first { $0.id == action }?.end.video
        guard case .some(.some(let chroma)) = end?.chroma else { return [-1] }
        return chroma.key.map { Int(($0 * 255).rounded()) }
    }
    var made: [String: Any] = ["plain": plain, "first": click(), "second": click()]
    made["on_the_clip"] = e.clip(green).video?.chroma != nil
    // Everything else an end can hold, at once.
    e.edit(.setActionEnd(
        clip: green, action: action,
        patch: ActionPatch(video: VideoPatch(
            opacity: 0.5, color: ColorPatch(brightness: 0.4),
            filters: [FilterProps(kind: .invert, amount: 1)],
            spotlight: .some(SpotlightProps(width: 80, height: 80, dim: 0.8))))))
    made["third"] = click()
    say("K2", made)
    e.end()
}

if wanted.contains("K3") {
    // An adjustment clip in front, and one that is off stays as it is.
    let e = Editor(["H.mp4", "G.mp4"])
    let green = e.clips[1]
    let plain = pick(e, green)
    e.edit(.addTrack(index: 2))
    e.edit(.addAdjustmentClip(track: e.snapshot.tracks[2].id, at: 0, duration: T(5)))
    let over = e.snapshot.clips.map(\.id).max()!
    e.edit(.setVideo(clips: [over], patch: VideoPatch(
        color: ColorPatch(brightness: 0.3), filters: [FilterProps(kind: .invert, amount: 1)])))
    say("K3", ["plain": plain, "graded": pick(e, green), "still_on": e.clip(over).enabled.video])
    e.end()
}

if wanted.contains("K4") {
    // What moves the picture stays: a spotlight's lens, and a 3D camera with a look on it.
    let e = Editor(["H.mp4", "G.mp4"])
    let green = e.clips[1]
    // 85 px right of the centre: green flat, the grey square's under a lens of 2.
    let point = CGPoint(x: 405, y: 180)
    var made: [String: Any] = ["plain": pick(e, green), "flat": pick(e, green, at: point)]
    e.edit(.setVideo(clips: [green], patch: VideoPatch(
        spotlight: .some(SpotlightProps(width: 400, height: 300, feather: 0, dim: 0.9, zoom: 2)))))
    made["lens"] = pick(e, green, at: point)
    e.doc.undoManager?.undo()
    spin(0.05)
    e.edit(.setVideo(clips: [green], patch: VideoPatch(
        stage: .some(StagePatch(
            turn: 40, look: StageLookPatch(brightness: 0.4, exposure: -1, shoulder: 0.8))))))
    let center = CGPoint(x: 250, y: 60)
    made["filmed"] = pick(e, green, at: center)
    // The card is turned away: its far corner of the canvas is bare, H behind it.
    made["beside"] = [CGPoint(x: 5, y: 5), CGPoint(x: 635, y: 5)].map { pick(e, green, at: $0) }
    say("K4", made)
    e.end()
}

if wanted.contains("K5") {
    // What the rows above can't see in a frame: read off the copy.
    let e = Editor(["G.mp4"])
    let id = e.clips[0]
    func copy() -> ClipSnapshot {
        CanvasEyedropperSession(clips: [id], base: nil).bared(e.doc.editedProject, at: T(5))
            .snapshot.clip(id)!
    }
    func bared() -> VideoProps { copy().video! }
    e.edit(.setVideo(clips: [id], patch: VideoPatch(
        x: 30, scale: 0.8, motion: .some(MotionProps(
            inEdge: MotionEdge(kind: .slideLeft, duration: T(1)),
            out: MotionEdge(kind: .fade, duration: T(1)))),
        cutout: .some(CutoutProps(background: .remove)), motionBlur: 0.5,
        hideSilent: .some(HideSilentProps(media: e.clip(id).source.mediaID!)))))
    let cut = bared()
    e.edit(.setVideo(clips: [id], patch: VideoPatch(cutout: .some(CutoutProps(background: .keep)))))
    e.edit(.addAction(clip: id, at: T(1), duration: T(1)))
    e.edit(.setActionEnd(
        clip: id, action: e.clip(id).actions[0].id,
        patch: ActionPatch(video: VideoPatch(
            x: 50, cutoutPart: CutoutPatch(background: .remove, edge: 0.5)))))
    let end = copy().actions[0].end.video?.dictionary ?? [:]
    say("K5", [
        "stored": e.clip(id).video?.motionBlur == 0.5 && e.clip(id).video?.hideSilent != nil,
        "place": [cut.x, cut.scale], "slide": cut.motion?.inEdge?.kind.rawValue ?? "",
        "fade": cut.motion?.out != nil, "cutout": cut.cutout?.background.rawValue ?? "", "blur": cut.motionBlur,
        "silent": cut.hideSilent != nil, "end": (end["cutout"] as? [String: Any])?["background"] ?? "", "end_x": end["x"] ?? 0,
    ])
    e.end()
}

if wanted.contains("K6") {
    // Two keyed clips, the front one hidden: by an action's opacity, by its own, and filmed.
    let e = Editor(["G.mp4", "H.mp4"])
    let (green, blue) = (e.clips[0], e.clips[1])
    let session = CanvasEyedropperSession(clips: [blue, green], base: nil)
    func both() -> [Int] {
        let frame = Exporter.renderFrame(
            project: session.bared(e.doc.editedProject, at: T(3)), urls: e.doc.mediaURLs(),
            at: T(3), maxWidth: nil)
        let color = frame.flatMap {
            CanvasEyedropperSession.keyColor(at: corner, in: $0, canvas: e.snapshot.canvas)
        }
        return color.map { $0.prefix(3).map { Int(($0 * 255).rounded()) } } ?? [-1]
    }
    var made: [String: Any] = ["in_front": both()]
    e.edit(.addAction(clip: blue, at: T(1), duration: T(1)))
    e.edit(.setActionEnd(
        clip: blue, action: e.clip(blue).actions[0].id, patch: ActionPatch(video: VideoPatch(opacity: 0))))
    made["by_an_action"] = both()
    e.edit(.setVideo(clips: [blue], patch: VideoPatch(stage: .some(StagePatch(turn: 10)))))
    made["filmed"] = both()
    e.edit(.setVideo(clips: [blue], patch: VideoPatch(opacity: 0, stage: .some(nil))))
    e.edit(.removeAction(clip: blue, action: e.clip(blue).actions[0].id))
    made["by_itself"] = both()
    say("K6", made)
    e.end()
}

if wanted.contains("K7") {
    // The button on a reversed clip with a key: R.mp4 is red, then green, so its first second is
    // green, from the reversed file the document has in its cache.
    let e = Editor(["R.mp4"])
    let id = e.clips[0]
    func shown(_ seconds: Double) -> [Int] {
        let frame = Exporter.renderFrame(
            project: e.doc.project, urls: e.doc.mediaURLs(), at: T(seconds), maxWidth: nil)
        let color = frame.flatMap {
            CanvasEyedropperSession.keyColor(at: corner, in: $0, canvas: e.snapshot.canvas)
        }
        return color.map { $0.prefix(3).map { Int(($0 * 255).rounded()) } } ?? [-1]
    }
    let forward = [shown(1), shown(3)]
    e.edit(
        .setReversed(clip: id, reversed: true),
        .setVideo(clips: [id], patch: VideoPatch(chroma: .some(ChromaProps(key: [1, 1, 1])))))
    e.doc.generateCaches()
    let ready = waitUntil(60) {
        let now = ReverseSource.shared.resolution(for: e.doc.recipeKey)
        return now.pending.isEmpty && now.cache != nil
    }
    let reversed = [shown(1), shown(3)]
    e.select(id)
    e.playhead(1)
    e.controller.pickChromaKey(nil)
    let canvas = e.controller.previewCanvas!
    e.doc.undoManager!.removeAllActions()
    e.controller.chromaEyedropper?.onPick?(canvas.convert(canvas.canvasToView(corner), to: nil))
    waitUntil(10) { e.doc.undoManager!.canUndo }
    let key = e.clip(id).video?.chroma?.key.map { Int(($0 * 255).rounded()) } ?? [-1]
    // The same clip in an open nest, with nothing on it to take off.
    e.edit(.setVideo(clips: [id], patch: VideoPatch(chroma: .some(nil))), .nest(clips: [id]))
    let nest = e.snapshot.nests[0]
    _ = e.tool("set_scope", ["nest": Int(nest.id)])
    let inner = nest.clips[0].id
    let inside = pick(e, inner)
    let png = scratch.appendingPathComponent("k7.png")
    let answer = e.tool("render_frame", ["t": Int(T(1)), "path": png.path])
    let image = NSImage(contentsOf: png)?.cgImage(forProposedRect: nil, context: nil, hints: nil)
    let frame = image.flatMap {
        CanvasEyedropperSession.color(at: corner, in: $0, canvas: e.snapshot.canvas)
    }
    say("K7", ["ready": ready, "forward": forward, "reversed": reversed, "key": key,
               "inside": inside, "answer": answer["text"] ?? "",
               "frame": frame.map { $0.prefix(3).map { Int(($0 * 255).rounded()) } } ?? [-1]])
    e.end()
}

// MARK: - X an audio-only export

func export(_ e: Editor, _ preset: String, _ name: String) -> [String: Any] {
    let target = scratch.appendingPathComponent(name)
    try? FileManager.default.removeItem(at: target)
    let settings = try! ReelExport.settings(e.doc.project, preset: preset, overrides: nil)
    let exporter = Exporter()
    var outcome: Result<URL, any Error>?
    let began = Date()
    exporter.export(
        project: e.doc.project, urls: e.doc.mediaURLs(), settings: settings, to: target,
        progress: { _ in }, completion: { outcome = $0 })
    waitUntil(120) { outcome != nil }
    var why = outcome == nil ? "no answer" : ""
    if case .failure(let error)? = outcome { why = error.localizedDescription }
    let written = (try? target.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? 0
    return ["why": why, "bytes": written, "cursors": exporter.cursorWarnings.count,
            "seconds": Date().timeIntervalSince(began)]
}

if wanted.contains("X1") {
    // Each analysis is held `-RCDevAnalysisHold` seconds, so no mask exists for that long.
    let e = Editor(["G.mp4"])
    e.edit(.trimEnd(clip: e.clips[0], to: T(2)))
    e.edit(.setVideo(clips: [e.clips[0]], patch: VideoPatch(cutout: .some(CutoutProps(background: .remove)))))
    say("X1", ["sound": export(e, "audio_wav", "x1.wav"), "movie": export(e, "h264", "x1.mp4")])
    e.end()
}

if wanted.contains("X2") {
    let e = Editor(["G.mp4"])
    let bad = scratch.appendingPathComponent("bad.fjcursor")
    try! Data("not a cursor file".utf8).write(to: bad)
    e.edit(
        .setMediaCursorRaw(media: e.snapshot.media[0].id, cursor: ["path": bad.path, "in_picture": false]),
        .setVideo(clips: [e.clips[0]], patch: VideoPatch(cursor: .some(CursorProps()))))
    say("X2", ["sound": export(e, "audio_wav", "x2.wav"), "movie": export(e, "h264", "x2.mp4")])
    e.end()
}

// MARK: - C import_captions onto a track

if wanted.contains("C1") {
    let e = Editor()
    let track = e.snapshot.tracks[0].id
    e.edit(.addTextClip(track: track, at: 0, duration: T(10), text: nil))
    let there = e.snapshot.clips[0].id
    let two = fixtures.appendingPathComponent("two.srt").path
    let named = e.tool("import_captions", ["path": two, "track": Int(track)])
    let landed = e.snapshot.clips.filter { $0.track == track && $0.id != there }.map { Double($0.start) / 600_000 }
    let alone = e.tool("import_captions", ["path": two])
    say("C1", [
        "cues": named["cues"] ?? -1, "captions": named["captions"] ?? -1,
        "skipped": named["skipped"] ?? [], "landed": landed,
        "want": "line 2: no room on track \(track), where clip \(there) already is",
        "alone": alone["captions"] ?? -1, "alone_skipped": alone["skipped"] ?? [],
    ])
    e.end()
}

if wanted.contains("C2") {
    let e = Editor()
    let track = e.snapshot.tracks[0].id
    e.edit(.addTextClip(track: track, at: 0, duration: T(10), text: nil))
    let before = e.snapshot
    let answer = e.tool("import_captions", [
        "path": fixtures.appendingPathComponent("one.srt").path, "track": Int(track)])
    say("C2", ["said": "\(answer)", "untouched": e.snapshot == before,
               "want": "line 2: no room on track \(track), where clip \(before.clips[0].id) already is"])
    e.end()
}

// MARK: - N1 set_range inside a nest

if wanted.contains("N1") {
    // A 5 s nest on a 12 s timeline, then a nest longer than the timeline that shows it.
    func ends(_ longer: Bool) -> [String: Any] {
        let e = Editor()
        let track = e.snapshot.tracks[0].id
        e.edit(.addTextClip(track: track, at: 0, duration: T(longer ? 12 : 5), text: nil))
        e.edit(.nest(clips: [e.snapshot.clips[0].id]))
        let nest = e.snapshot.clips[0].id
        if longer {
            e.edit(.trimEnd(clip: nest, to: T(2)))
        } else {
            e.edit(.addTextClip(track: track, at: T(5), duration: T(7), text: nil))
        }
        let whole = Double(e.snapshot.duration) / 600_000
        _ = e.tool("set_scope", ["nest": Int(e.snapshot.nests[0].id)])
        spin(0.05)
        let answer = e.tool("set_range", ["start": Int(T(longer ? 4 : 1))])
        let end = ((answer["in_out_range"] as? [String: Any])?["end"] as? Int).map { Double($0) / 600_000 }
        _ = e.tool("set_range", [:])
        e.playhead(1)
        e.controller.setInPoint(nil)
        let menu = Double(e.doc.inOutRange?.end ?? -1) / 600_000
        _ = e.tool("set_scope", [:])
        spin(0.05)
        let top = e.tool("set_range", ["start": 0])
        let outside = ((top["in_out_range"] as? [String: Any])?["end"] as? Int).map { Double($0) / 600_000 }
        e.end()
        return ["whole": whole, "end": end ?? -1, "menu": menu, "outside": outside ?? -1]
    }
    say("N1", ["shorter": ends(false), "longer": ends(true)])
}
exit(0)
