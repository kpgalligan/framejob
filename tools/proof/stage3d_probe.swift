// Road map "stage-3d" ST2, ST4, ST5 and ST6 (spec §11 ST-5, ST-10, ST-12, ST-13, ST-15): the probe of `stage3d_proof.py`'s U rows,
// compiled as `main.swift` over `app/Sources` through `swift_build.build()` with
// `FRAMEJOB_DEV_TOOLS`, so every row drives the app's own `ClipPane`, `InspectorBinding`,
// `EditorViewController` and `ProjectDocument` (`co3_probe.swift` is the template).
//
//     stage3d-probe <request.json>
//
// The request names `work` (this run's folder). One JSON object on stdout, `{"rows": [{"id",
// "pass", "detail"}]}`.
//
// Rows:
// - U1 the Picture sub-tab's sections hold `video.stage_camera` directly after
//   `video.transform`, titled "3D Camera", and its checkbox, pressed on a clip with no stage,
//   commits exactly one edit, "Film in 3D", of one `set_video {stage: {}}`, after which the clip
//   holds the six defaults.
// - U2 with an action selected: on a filmed clip Tilt's quick value 30 commits one
//   `set_action_end` whose patch is exactly `{video: {stage: {tilt: 30}}}` with no `off`, and
//   the checkbox one BASE `set_video {stage: null}`; on a clip with no base stage the checkbox
//   commits one BASE `set_video {stage: {}}` and no `set_action_end`.
// - U3 Clip ▸ Film in 3D follows Remove Background with no key equivalent; over two clips its
//   state is off, mixed (one filmed) and, after the toggle, on; the toggle on the mixed
//   selection films only the clip without a stage (the other's tilt 10 kept) as one undo step,
//   "Film in 3D", which one undo takes back whole; with both filmed it writes `stage: null` to
//   both in one step.
// - U4 (ST3) with two clips selected, one put behind a subject: the checkbox is enabled and
//   commits exactly one edit, "Film in 3D", of one `set_video {stage: {}}` naming only the
//   other clip — the clips Clip ▸ Film in 3D takes; with only the behind clip selected it is
//   disabled and a press commits nothing.
// - U5 (ST4) the section's lens rows: with no action selected, Focus ▸ Point on a clip with an
//   off-centre target commits one `set_video` whose focus is the target's two numbers; with an
//   action selected, f-number's quick 5.6 commits one `set_action_end {video: {stage:
//   {f_number: 5.6}}}` and Depth of Field ▸ Gathered one BASE `set_video {stage: {dof:
//   "gathered"}}`; with an action selected over a BASE focus point and an end moving the target,
//   Follows Target commits exactly one `set_action_end` whose focus is the shown target's two
//   numbers and no `set_video`, and over a `null` base one `set_action_end {video: {stage:
//   {focus: null}}}`.
// - U6 (ST4) `MetalRenderer.stageSamples` answers 256, 64, 32 and 256 for a pass 1, ½, ¼ and 2
//   times its canvas's width (ST-10 as amended at ST4).
// - U7 (ST5) `MetalRenderer.stageShutterSamples` answers 256, 256, 128, 32 and 16 for (256, 1
//   camera, open), (256, 16, open), (114, 16, open), (32, 16, open) and (256, 16, closed)
//   (ST-10 as amended at ST5).
// - U8 (ST5) the 3D Camera section's note (`VideoPane.stageCameraNote`) is nil for a filmed clip
//   at Accumulated with Motion Blur 50 %, the sentence at Gathered with 50 %, nil at Gathered
//   with 0; `VideoPane.motionBlurApplies` is false over a flat nest, true over a filmed nest and
//   false over an adjustment clip (ST-12 as amended at ST5).
// - U9 (ST6) `MetalRenderer.stageBloomLevels` answers 7, 6, 5, 4 and 1 for heights 2160, 1080,
//   540, 270 and 32 (ST-13 as amended at ST6 (c)).
// - U10 (ST6) the 3D Look section, `video.stage_look`, directly after `video.stage_camera`,
//   titled "3D Look": on a filmed clip with an action selected Light Strength's quick 200 %
//   commits one `set_action_end {video: {stage: {light: {strength: 2}}}}`; with none selected
//   Exposure's quick 1 one `set_video {stage: {exposure: 1}}`, and then Reset one edit, "3D
//   Look", of one `set_video` whose stage is every look key at its default; on a clip with no
//   base stage (an action selected) Reset, Bloom's quick 50 % and Bloom's row default each
//   commit and answer no ops, and the clip still has no stage.

import AppKit

var rows: [[String: Any]] = []

func row(_ id: String, _ pass: Bool, _ detail: String) {
    rows.append(["id": id, "pass": pass, "detail": String(detail.prefix(1500))])
}

func printJSON(_ object: Any) {
    let data = (try? JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
        ?? Data("{}".utf8)
    print(String(decoding: data, as: UTF8.self))
}

let arguments = CommandLine.arguments
guard arguments.count == 2,
    let requestData = FileManager.default.contents(atPath: arguments[1]),
    let request = (try? JSONSerialization.jsonObject(with: requestData)) as? [String: Any],
    let workPath = request["work"] as? String
else {
    for id in ["U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "U9", "U10"] {
        row(id, false, "the request could not be read")
    }
    printJSON(["rows": rows])
    exit(0)
}
let work = URL(fileURLWithPath: workPath, isDirectory: true)
try? FileManager.default.createDirectory(at: work, withIntermediateDirectories: true)

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let delegate = AppDelegate()
delegate.applicationWillFinishLaunching(
    Notification(name: NSApplication.willFinishLaunchingNotification, object: app))

let second: Ticks = 600_000
var documents: [ProjectDocument] = []
var kept: [AnyObject] = []

func spin(_ seconds: Double) {
    let deadline = Date().addingTimeInterval(seconds)
    while Date() < deadline {
        RunLoop.main.run(mode: .default, before: Date().addingTimeInterval(0.02))
    }
}

func finish() -> Never {
    for document in documents { document.removeTemporaryCacheDirectory() }
    printJSON(["rows": rows])
    exit(0)
}

/// A document holding one 10 s 640 × 360 video media and `count` clips of it, each from 0 on
/// its own track; the clip ids.
func makeDocument(clips count: Int) -> (ProjectDocument, [UInt32])? {
    let movie = work.appendingPathComponent("movie.mov")
    if !FileManager.default.fileExists(atPath: movie.path) {
        try? Data("stage3d probe".utf8).write(to: movie)
    }
    let document = ProjectDocument()
    documents.append(document)
    document.performGroupedEdit("Media", [.addMedia(descriptor: MediaDescriptor(
        path: movie.path, kind: .video, duration: 10 * second, width: 640, height: 360,
        fps: .thirty, hasVideo: true, hasAudio: false))])
    guard let media = document.project.snapshot.media.first?.id else { return nil }
    var ids: [UInt32] = []
    for index in 0..<count {
        while document.project.snapshot.tracks.count <= index {
            document.performGroupedEdit(
                "Track", [.addTrack(index: document.project.snapshot.tracks.count)])
        }
        let track = document.project.snapshot.tracks[index].id
        document.performGroupedEdit("Clip", [.addClip(track: track, media: media, at: 0)])
        guard let clip = document.project.snapshot.clips.first(where: { $0.track == track })
        else { return nil }
        ids.append(clip.id)
    }
    return (document, ids)
}

/// Every commit a pane makes, recorded and, while `applying`, applied.
var sent: [(name: String, ops: [ReelOp])] = []
var applying = true

func clipPane(_ document: ProjectDocument, _ selection: Set<UInt32>, action: UInt32?) -> ClipPane {
    let inspector = InspectorViewController()
    inspector.document = document
    inspector.onEdit = { [weak document] name, ops in
        sent.append((name, ops))
        if applying { document?.applyEdit(name, ops) }
    }
    inspector.onSelectAction = { [weak document] id in document?.selectAction(id) }
    document.selection = selection
    document.selectAction(action)
    inspector.binding.invalidate()
    let pane = ClipPane(inspector: inspector)
    kept += [inspector, pane]
    pane.binding.invalidate()
    pane.choose(.picture)
    pane.rebuild()
    pane.refresh()
    return pane
}

func walk(_ view: NSView) -> [NSView] { [view] + view.subviews.flatMap(walk) }

func labelled(_ section: InspectorSection, _ label: String) -> InspectorRowView? {
    walk(section).compactMap { $0 as? InspectorRowView }.first { row in
        row.arrangedSubviews.contains { ($0 as? InspectorRowLabel)?.stringValue == label }
    }
}

func checkbox(_ pane: ClipPane) -> OptionCheckboxControl? {
    pane.sections.first { $0.id == "video.stage_camera" }.flatMap { section in
        walk(section).lazy.compactMap { $0 as? OptionCheckboxControl }.first
    }
}

func parsed(_ op: ReelOp) -> [String: Any] {
    (try? JSONSerialization.jsonObject(with: Data(op.json.utf8))) as? [String: Any] ?? [:]
}

func same(_ a: Any?, _ b: Any) -> Bool {
    guard let a else { return false }
    return (a as AnyObject).isEqual(b)
}

/// The one op of the one commit, or [:].
func only() -> [String: Any] {
    sent.count == 1 && sent[0].ops.count == 1 ? parsed(sent[0].ops[0]) : [:]
}

func commits() -> String { "\(sent.map { ($0.name, $0.ops.map(\.json)) })" }

let click = NSEvent.mouseEvent(
    with: .leftMouseDown, location: .zero, modifierFlags: [], timestamp: 0, windowNumber: 0,
    context: nil, eventNumber: 0, clickCount: 1, pressure: 1)

// ---- U1 -------------------------------------------------------------------------------------

if let (document, ids) = makeDocument(clips: 1), let event = click {
    let pane = clipPane(document, [ids[0]], action: nil)
    let order = pane.sections.map(\.id)
    let transform = order.firstIndex(of: "video.transform")
    let camera = order.firstIndex(of: "video.stage_camera")
    let title = pane.sections.first { $0.id == "video.stage_camera" }?.title
    sent = []
    checkbox(pane)?.mouseDown(with: event)
    let op = only()
    let stored = document.project.snapshot.clip(ids[0])?.video?.stage
    row("U1",
        transform != nil && camera == transform.map { $0 + 1 } && title == "3D Camera"
            && sent.count == 1 && sent.first?.name == "Film in 3D"
            && op["op"] as? String == "set_video" && same(op["clips"], [NSNumber(value: ids[0])])
            && same(op["patch"], ["stage": [String: Any]()]) && stored == StageProps(),
        "sections \(order); commits \(commits()); stored \(String(describing: stored))")
} else {
    row("U1", false, "the fixture could not be made")
}

// ---- U2 -------------------------------------------------------------------------------------

if let (document, ids) = makeDocument(clips: 2), let event = click {
    let (filmed, flat) = (ids[0], ids[1])
    document.performGroupedEdit(
        "Film", [.setVideo(clips: [filmed], patch: VideoPatch(stage: .some(StagePatch())))])
    for clip in ids {
        document.performGroupedEdit("Action", [.addAction(clip: clip, at: second, duration: second)])
    }
    var problems: [String] = []
    let action = document.project.snapshot.clip(filmed)?.actions.first?.id
    let pane = clipPane(document, [filmed], action: action)
    if action == nil || document.selectedAction != action { problems.append("no action selected") }
    let section = pane.sections.first { $0.id == "video.stage_camera" }
    sent = []
    if let section, let tilt = labelled(section, "Tilt") {
        let field = walk(tilt).lazy.compactMap { $0 as? OptionFieldControl }.first
        let item = NSMenuItem(title: "30", action: nil, keyEquivalent: "")
        item.tag = 2
        _ = field?.perform(NSSelectorFromString("quickPicked:"), with: item)
        let op = only()
        if op["op"] as? String != "set_action_end" || op["off"] != nil
            || !same(op["patch"], ["video": ["stage": ["tilt": 30]]])
        {
            problems.append("Tilt committed \(commits())")
        }
    } else {
        problems.append("no 3D Camera section or Tilt row")
    }
    pane.binding.invalidate()
    pane.refresh()
    sent = []
    applying = false
    checkbox(pane)?.mouseDown(with: event)
    applying = true
    var op = only()
    if op["op"] as? String != "set_video" || !same(op["clips"], [NSNumber(value: filmed)])
        || !((op["patch"] as? [String: Any])?["stage"] is NSNull)
    {
        problems.append("the checkbox on the filmed clip committed \(commits())")
    }
    let other = document.project.snapshot.clip(flat)?.actions.first?.id
    let flatPane = clipPane(document, [flat], action: other)
    if other == nil || document.selectedAction != other { problems.append("no second action") }
    sent = []
    applying = false
    checkbox(flatPane)?.mouseDown(with: event)
    applying = true
    op = only()
    if op["op"] as? String != "set_video" || !same(op["clips"], [NSNumber(value: flat)])
        || !same(op["patch"], ["stage": [String: Any]()])
    {
        problems.append("the checkbox on the clip with no stage committed \(commits())")
    }
    row("U2", problems.isEmpty,
        problems.isEmpty
            ? "Tilt → set_action_end {video: {stage: {tilt: 30}}}; checkbox → base null; on a "
                + "clip with none → base {}"
            : problems.joined(separator: "; "))
} else {
    row("U2", false, "the fixture could not be made")
}

// ---- U3 -------------------------------------------------------------------------------------

if let (document, ids) = makeDocument(clips: 2) {
    var problems: [String] = []
    let clipMenu = NSApp.mainMenu?.items.first { $0.title == "Clip" }?.submenu
    let titles = clipMenu?.items.map(\.title) ?? []
    let remove = titles.firstIndex(of: "Remove Background")
    let film = titles.firstIndex(of: "Film in 3D")
    let item = film.flatMap { clipMenu?.items[$0] }
    if remove == nil || film != remove.map({ $0 + 1 }) || item?.keyEquivalent != ""
        || item?.action != #selector(EditorViewController.toggleFilmIn3D(_:))
    {
        problems.append("the Clip menu \(titles), key \(String(describing: item?.keyEquivalent))")
    }
    document.selection = Set(ids)
    let controller = EditorViewController(document: document)
    kept.append(controller)
    func state() -> String {
        let probe = NSMenuItem(
            title: "Film in 3D", action: #selector(EditorViewController.toggleFilmIn3D(_:)),
            keyEquivalent: "")
        let enabled = controller.validateUserInterfaceItem(probe)
        let s = probe.state == .on ? "on" : probe.state == .mixed ? "mixed" : "off"
        return enabled ? s : "disabled \(s)"
    }
    let none = state()
    let tilted = StageProps(tilt: 10)
    document.performGroupedEdit(
        "Film", [.setVideo(clips: [ids[0]], patch: VideoPatch(stage: .some(StagePatch(tilt: 10))))])
    let some = state()
    let before = document.project.snapshot
    document.undoManager?.removeAllActions()
    controller.toggleFilmIn3D(nil)
    spin(0.2)
    let after = document.project.snapshot
    let all = state()
    let name = document.undoManager?.undoActionName ?? ""
    document.undoManager?.undo()
    spin(0.2)
    let undone = document.project.snapshot
    let canUndoMore = document.undoManager?.canUndo ?? true
    if [none, some, all] != ["off", "mixed", "on"] {
        problems.append("states none \(none), some \(some), all \(all)")
    }
    if after.clip(ids[0])?.video?.stage != tilted || after.clip(ids[1])?.video?.stage != StageProps()
    {
        problems.append(
            "after the toggle \(String(describing: after.clip(ids[0])?.video?.stage)), "
                + "\(String(describing: after.clip(ids[1])?.video?.stage))")
    }
    if name != "Film in 3D" || undone.clip(ids[1])?.video?.stage != nil
        || undone.clip(ids[0])?.video?.stage != before.clip(ids[0])?.video?.stage || canUndoMore
    {
        problems.append(
            "undo name \(name); after one undo \(String(describing: undone.clip(ids[1])?.video?.stage)), "
                + "more to undo \(canUndoMore)")
    }
    // Both filmed: one step writes null to both.
    document.performGroupedEdit(
        "Film", [.setVideo(clips: [ids[1]], patch: VideoPatch(stage: .some(StagePatch())))])
    document.undoManager?.removeAllActions()
    controller.toggleFilmIn3D(nil)
    spin(0.2)
    let cleared = document.project.snapshot
    let clearName = document.undoManager?.undoActionName ?? ""
    document.undoManager?.undo()
    spin(0.2)
    let back = document.project.snapshot
    let moreAfterClear = document.undoManager?.canUndo ?? true
    if cleared.clip(ids[0])?.video?.stage != nil || cleared.clip(ids[1])?.video?.stage != nil
        || clearName != "Film in 3D" || back.clip(ids[0])?.video?.stage != tilted
        || back.clip(ids[1])?.video?.stage != StageProps() || moreAfterClear
    {
        problems.append(
            "both filmed: after the toggle \(String(describing: cleared.clip(ids[0])?.video?.stage)), "
                + "\(String(describing: cleared.clip(ids[1])?.video?.stage)), step \(clearName), "
                + "more to undo \(moreAfterClear)")
    }
    row("U3", problems.isEmpty,
        problems.isEmpty ? "off → mixed → on, one step; both filmed → null on both, one step"
            : problems.joined(separator: "; "))
} else {
    row("U3", false, "the fixture could not be made")
}

// ---- U4 -------------------------------------------------------------------------------------

if let (document, ids) = makeDocument(clips: 2), let event = click {
    let (other, behind) = (ids[0], ids[1])
    document.performGroupedEdit(
        "Behind", [.setVideo(clips: [behind], patch: VideoPatch(behindSubject: true))])
    var problems: [String] = []
    if document.project.snapshot.clip(behind)?.video?.behindSubject != true {
        problems.append("the fixture's clip is not behind a subject")
    }
    let pane = clipPane(document, Set(ids), action: nil)
    let box = checkbox(pane)
    let enabled = box?.alphaValue == 1
    sent = []
    applying = false
    box?.mouseDown(with: event)
    applying = true
    // A press writes `!read()`: a `{}` stage is the press of a box reading off.
    let op = only()
    if !enabled || sent.first?.name != "Film in 3D"
        || op["op"] as? String != "set_video" || !same(op["clips"], [NSNumber(value: other)])
        || !same(op["patch"], ["stage": [String: Any]()])
    {
        problems.append("enabled \(enabled), commits \(commits())")
    }
    let alone = checkbox(clipPane(document, [behind], action: nil))
    sent = []
    applying = false
    alone?.mouseDown(with: event)
    applying = true
    if alone == nil || alone?.alphaValue == 1 || !sent.isEmpty {
        problems.append("with only the behind clip selected the checkbox committed \(commits())")
    }
    row("U4", problems.isEmpty,
        problems.isEmpty
            ? "one set_video {stage: {}} on the other clip; disabled on the behind clip alone"
            : problems.joined(separator: "; "))
} else {
    row("U4", false, "the fixture could not be made")
}

// ---- U5 -------------------------------------------------------------------------------------

/// Picks item `index` of the popup in `section`'s row labelled `label`.
func pick(_ section: InspectorSection?, _ label: String, _ index: Int) -> Bool {
    guard let section, let found = labelled(section, label),
        let popup = walk(found).lazy.compactMap({ $0 as? OptionPopupControl }).first
    else { return false }
    let item = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    item.tag = index
    _ = popup.perform(NSSelectorFromString("itemPicked:"), with: item)
    return true
}

func stageSection(_ pane: ClipPane) -> InspectorSection? {
    pane.sections.first { $0.id == "video.stage_camera" }
}

if let (document, ids) = makeDocument(clips: 4) {
    var problems: [String] = []
    let (plain, keyed, pointed, nulled) = (ids[0], ids[1], ids[2], ids[3])
    let offCentre = StagePatch(targetX: 0.2, targetY: -0.1, tilt: 20)
    for clip in ids {
        document.performGroupedEdit(
            "Film", [.setVideo(clips: [clip], patch: VideoPatch(stage: .some(offCentre)))])
    }
    document.performGroupedEdit(
        "Point", [.setVideo(clips: [pointed], patch: VideoPatch(
            stage: .some(StagePatch(focus: .point(x: 0.3, y: 0.2)))))])
    for clip in [keyed, pointed, nulled] {
        document.performGroupedEdit("Action", [.addAction(clip: clip, at: second, duration: second)])
    }
    func action(_ clip: UInt32) -> UInt32? { document.project.snapshot.clip(clip)?.actions.first?.id }
    if let a = action(pointed) {
        document.performGroupedEdit("End", [.setActionEnd(
            clip: pointed, action: a,
            patch: ActionPatch(video: VideoPatch(stage: .some(StagePatch(targetX: 0.25)))))])
    }
    if let a = action(nulled) {
        document.performGroupedEdit("End", [.setActionEnd(
            clip: nulled, action: a,
            patch: ActionPatch(video: VideoPatch(stage: .some(
                StagePatch(focus: .point(x: 0.1, y: 0.1))))))])
    }
    func stagePatch(_ op: [String: Any], end: Bool) -> [String: Any]? {
        let patch = op["patch"] as? [String: Any]
        return (end ? (patch?["video"] as? [String: Any]) : patch)?["stage"] as? [String: Any]
    }
    // Point, no action selected.
    applying = false
    sent = []
    var picked = pick(stageSection(clipPane(document, [plain], action: nil)), "Focus", 1)
    var op = only()
    if !picked || op["op"] as? String != "set_video"
        || !same(stagePatch(op, end: false)?["focus"], ["x": 0.2, "y": -0.1])
    {
        problems.append("Point committed \(commits())")
    }
    // f-number and Depth of Field, an action selected.
    let keyedPane = clipPane(document, [keyed], action: action(keyed))
    sent = []
    if let section = stageSection(keyedPane), let row = labelled(section, "f-number"),
        let field = walk(row).lazy.compactMap({ $0 as? OptionFieldControl }).first
    {
        let item = NSMenuItem(title: "5.6", action: nil, keyEquivalent: "")
        item.tag = 2
        _ = field.perform(NSSelectorFromString("quickPicked:"), with: item)
    }
    op = only()
    if op["op"] as? String != "set_action_end" || op["off"] != nil
        || !same(op["patch"], ["video": ["stage": ["f_number": 5.6]]])
    {
        problems.append("f-number committed \(commits())")
    }
    sent = []
    picked = pick(stageSection(keyedPane), "Depth of Field", 1)
    op = only()
    if !picked || op["op"] as? String != "set_video" || !same(op["clips"], [NSNumber(value: keyed)])
        || !same(op["patch"], ["stage": ["dof": "gathered"]])
    {
        problems.append("Depth of Field committed \(commits())")
    }
    // Follows Target over a base point: the shown target (0.25, −0.1) keyed as the point.
    sent = []
    picked = pick(stageSection(clipPane(document, [pointed], action: action(pointed))), "Focus", 0)
    op = only()
    if !picked || op["op"] as? String != "set_action_end"
        || !same(op["patch"], ["video": ["stage": ["focus": ["x": 0.25, "y": -0.1]]]])
    {
        problems.append("Follows Target over a base point committed \(commits())")
    }
    // Over a null base: the end's point removed.
    sent = []
    picked = pick(stageSection(clipPane(document, [nulled], action: action(nulled))), "Focus", 0)
    op = only()
    if !picked || op["op"] as? String != "set_action_end" || op["off"] != nil
        || !same(op["patch"], ["video": ["stage": ["focus": NSNull()]]])
    {
        problems.append("Follows Target over a null base committed \(commits())")
    }
    applying = true
    row("U5", problems.isEmpty,
        problems.isEmpty
            ? "Point → set_video focus (0.2, −0.1); f-number → set_action_end {f_number: 5.6}; "
                + "Depth of Field → base set_video {dof}; Follows Target over a base point → "
                + "set_action_end focus (0.25, −0.1); over a null base → set_action_end focus null"
            : problems.joined(separator: "; "))
} else {
    row("U5", false, "the fixture could not be made")
}

// ---- U6 -------------------------------------------------------------------------------------

do {
    let answers = [1920, 960, 480, 3840].map {
        MetalRenderer.stageSamples(destinationWidth: $0, canvasWidth: 1920)
    }
    row("U6", answers == [256, 64, 32, 256],
        "widths 1, ½, ¼ and 2 times the canvas's: \(answers) (256, 64, 32, 256)")
}

// ---- U7 -------------------------------------------------------------------------------------

do {
    let asked: [(Int, Int, Bool)] = [
        (256, 1, true), (256, 16, true), (114, 16, true), (32, 16, true), (256, 16, false),
    ]
    let answers = asked.map {
        MetalRenderer.stageShutterSamples($0.0, cameras: $0.1, open: $0.2)
    }
    row("U7", answers == [256, 256, 128, 32, 16],
        "(256, 1, open), (256, 16, open), (114, 16, open), (32, 16, open), (256, 16, closed): "
            + "\(answers) (256, 256, 128, 32, 16)")
}

// ---- U8 -------------------------------------------------------------------------------------

if let (document, ids) = makeDocument(clips: 2) {
    let filmed = ids[0]
    var problems: [String] = []
    func snapshot(_ id: UInt32) -> ClipSnapshot? {
        document.project.snapshot.clips.first { $0.id == id }
    }
    func note(_ id: UInt32) -> String? {
        guard let clip = snapshot(id) else { return "no clip" }
        return VideoPane.stageCameraNote(clips: [clip], shown: clip.videoProps)
    }
    let states: [([String: Any], String?)] = [
        (["stage": ["dof": "accumulated"], "motion_blur": 0.5], nil),
        (["stage": ["dof": "gathered"], "motion_blur": 0.5], VideoPane.gatheredBlurNote),
        (["stage": ["dof": "gathered"], "motion_blur": 0.0], nil),
    ]
    for (patch, want) in states {
        document.performGroupedEdit("Video", [.setVideoRaw(clips: [filmed], patch: patch)])
        let got = note(filmed)
        if got != want { problems.append("\(patch): note \(got ?? "nil")") }
    }
    document.performGroupedEdit("Nest", [.nest(clips: [ids[1]])])
    let nest = document.project.snapshot.clips.first { $0.source.nestID != nil }?.id
    if let nest {
        if VideoPane.motionBlurApplies(to: [snapshot(nest)].compactMap { $0 }) {
            problems.append("a flat nest takes motion blur")
        }
        document.performGroupedEdit(
            "Video", [.setVideoRaw(clips: [nest], patch: ["stage": [String: Any]()])])
        if !VideoPane.motionBlurApplies(to: [snapshot(nest)].compactMap { $0 }) {
            problems.append("a filmed nest does not take motion blur")
        }
    } else {
        problems.append("no nest clip")
    }
    let tracks = document.project.snapshot.tracks.count
    document.performGroupedEdit("Track", [.addTrack(index: tracks)])
    if let track = document.project.snapshot.tracks.last?.id {
        let before = Set(document.project.snapshot.clips.map(\.id))
        document.performGroupedEdit(
            "Adjustment", [.addAdjustmentClip(track: track, at: 0, duration: second)])
        let made = document.project.snapshot.clips.filter { !before.contains($0.id) }
        if made.count != 1 || VideoPane.motionBlurApplies(to: made) {
            problems.append("adjustment clips \(made.map(\.id)) take motion blur")
        }
    }
    row("U8", problems.isEmpty,
        problems.isEmpty
            ? "note nil at Accumulated 50 %, the sentence at Gathered 50 %, nil at Gathered 0; "
                + "Motion Blur greyed over a flat nest, enabled over a filmed nest, greyed over "
                + "an adjustment clip"
            : problems.joined(separator: "; "))
} else {
    row("U8", false, "the fixture could not be made")
}

// ---- U9 -------------------------------------------------------------------------------------

do {
    let answers = [2160, 1080, 540, 270, 32].map { MetalRenderer.stageBloomLevels(height: $0) }
    row("U9", answers == [7, 6, 5, 4, 1],
        "heights 2160, 1080, 540, 270, 32: \(answers) (7, 6, 5, 4, 1)")
}

// ---- U10 ------------------------------------------------------------------------------------

/// Picks quick value `index` of the field in `section`'s row labelled `label`.
func quick(_ section: InspectorSection?, _ label: String, _ index: Int) -> Bool {
    guard let section, let found = labelled(section, label),
        let field = walk(found).lazy.compactMap({ $0 as? OptionFieldControl }).first
    else { return false }
    let item = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    item.tag = index
    _ = field.perform(NSSelectorFromString("quickPicked:"), with: item)
    return true
}

func lookSection(_ pane: ClipPane) -> InspectorSection? {
    pane.sections.first { $0.id == "video.stage_look" }
}

func resetButton(_ section: InspectorSection?) -> OptionButtonControl? {
    section.flatMap { found in
        walk(found).lazy.compactMap { $0 as? OptionButtonControl }.first {
            $0.toolTip == "Reset this section to its defaults"
        }
    }
}

if let (document, ids) = makeDocument(clips: 2), let event = click {
    var problems: [String] = []
    let (filmed, flat) = (ids[0], ids[1])
    document.performGroupedEdit(
        "Film", [.setVideo(clips: [filmed], patch: VideoPatch(stage: .some(StagePatch())))])
    for clip in ids {
        document.performGroupedEdit("Action", [.addAction(clip: clip, at: second, duration: second)])
    }
    func action(_ clip: UInt32) -> UInt32? { document.project.snapshot.clip(clip)?.actions.first?.id }
    let keyedPane = clipPane(document, [filmed], action: action(filmed))
    let order = keyedPane.sections.map(\.id)
    let camera = order.firstIndex(of: "video.stage_camera")
    if camera == nil || order.firstIndex(of: "video.stage_look") != camera.map({ $0 + 1 })
        || lookSection(keyedPane)?.title != "3D Look"
    {
        problems.append("sections \(order)")
    }
    // Light Strength 200 % with an action selected: the end.
    applying = false
    sent = []
    var picked = quick(lookSection(keyedPane), "Light Strength", 3)
    var op = only()
    if !picked || op["op"] as? String != "set_action_end" || op["off"] != nil
        || !same(op["patch"], ["video": ["stage": ["light": ["strength": 2]]]])
    {
        problems.append("Light Strength committed \(commits())")
    }
    // Exposure 1 with none selected: the base, applied.
    applying = true
    sent = []
    let basePane = clipPane(document, [filmed], action: nil)
    picked = quick(lookSection(basePane), "Exposure (EV)", 3)
    op = only()
    if !picked || op["op"] as? String != "set_video"
        || !same(op["patch"], ["stage": ["exposure": 1]])
    {
        problems.append("Exposure committed \(commits())")
    }
    // Reset on the filmed clip: every look key at its default, one edit.
    basePane.binding.invalidate()
    basePane.refresh()
    sent = []
    applying = false
    resetButton(lookSection(basePane))?.mouseDown(with: event)
    applying = true
    op = only()
    let defaults: [String: Any] = [
        "light": ["around": 45, "height": 35, "softness": 0.3, "strength": 1,
                  "color": [1, 1, 1, 1]],
        "brightness": 1, "bloom": ["strength": 0, "threshold": 1], "exposure": 0, "shoulder": 0,
    ]
    if sent.first?.name != "3D Look" || op["op"] as? String != "set_video"
        || !same(op["patch"], ["stage": defaults])
    {
        problems.append("Reset on the filmed clip committed \(commits())")
    }
    // A clip with no base stage, an action selected: nothing from any door.
    let flatPane = clipPane(document, [flat], action: action(flat))
    let section = lookSection(flatPane)
    if section == nil { problems.append("no 3D Look section on the clip with no stage") }
    sent = []
    resetButton(section)?.mouseDown(with: event)
    if !sent.isEmpty { problems.append("Reset on the clip with no stage committed \(commits())") }
    sent = []
    picked = quick(section, "Bloom", 2)
    if !picked || !sent.isEmpty {
        problems.append("Bloom on the clip with no stage committed \(commits()) (picked \(picked))")
    }
    let gutter = section.flatMap { labelled($0, "Bloom") }.flatMap { found in
        walk(found).lazy.compactMap { $0 as? InspectorMarkGutter }.first
    }
    let defaultOps = gutter?.default?.ops()
    if gutter == nil || defaultOps?.isEmpty != true {
        problems.append("Bloom's row default answered \(defaultOps.map { $0.map(\.json) } ?? [])")
    }
    if document.project.snapshot.clip(flat)?.video?.stage != nil {
        problems.append("the clip with no stage was filmed")
    }
    row("U10", problems.isEmpty,
        problems.isEmpty
            ? "after 3D Camera; Light Strength → set_action_end {light: {strength: 2}}; Exposure "
                + "→ set_video {exposure: 1}; Reset → set_video of the defaults; on a clip with "
                + "no stage Reset, a row and a row's default write nothing"
            : problems.joined(separator: "; "))
} else {
    row("U10", false, "the fixture could not be made")
}

finish()
