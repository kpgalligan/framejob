// Playback, keys, canvas modes and timeline drags (spec §11 #747, #771, #777, #779, #780, #781), on
// the real editor. Built by `drags_and_keys_proof.py` over app/Sources through swift_build.py; it
// prints one JSON object per row and decides nothing.
//
// Runs: drags_and_keys_probe <scratch folder> <rows> under a scratch CFFIXED_USER_HOME.
//
// Keys go to the editor's own key map, drags to the timeline's gesture functions and to the canvas
// overlay's mouse handlers, and playback is the editor's player. No media file exists: a movie clip
// is drawn as its slate and a title as itself.
import AppKit
import Carbon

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
func complain(_ text: String) { FileHandle.standardError.write(Data("REFUSED \(text)\n".utf8)) }
func spin(_ seconds: Double) { RunLoop.main.run(until: Date().addingTimeInterval(seconds)) }
@discardableResult
func waitUntil(_ limit: Double, _ condition: () -> Bool) -> Bool {
    let end = Date().addingTimeInterval(limit)
    while !condition(), Date() < end { RunLoop.main.run(until: Date().addingTimeInterval(0.01)) }
    return condition()
}
func walk(_ view: NSView) -> [NSView] { [view] + view.subviews.flatMap(walk) }
func T(_ seconds: Double) -> Ticks { Ticks((seconds * 600_000).rounded()) }
func S(_ ticks: Ticks) -> Double { (Double(ticks) / 600).rounded() / 1000 }

final class OffWindow: NSWindow {
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }
}

// MARK: - The editor

final class Editor {
    let doc = ProjectDocument()
    let controller: EditorViewController
    let window: NSWindow

    init() {
        doc.performGroupedEdit("Canvas", [.setCanvas(width: 1280, height: 720)])
        controller = EditorViewController(document: doc)
        window = OffWindow(
            contentRect: NSRect(x: -20000, y: -20000, width: 1440, height: 1000),
            styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
        window.contentViewController = controller
        window.setFrame(NSRect(x: -20000, y: -20000, width: 1440, height: 1000), display: false)
        doc.addWindowController(NSWindowController(window: window))
        window.orderBack(nil)
        NSDocumentController.shared.addDocument(doc)
        spin(0.3)
    }
    var snapshot: ProjectSnapshot { doc.editedProject.snapshot }
    var timeline: TimelineView { controller.timeline! }
    var canvas: PreviewCanvasView { controller.previewCanvas! }
    var undo: String { doc.undoManager?.canUndo == true ? doc.undoManager!.undoActionName : "" }
    func fresh() { doc.undoManager?.removeAllActions() }
    func edit(_ ops: ReelOp...) {
        do { try doc.tryEdit(ops) } catch { complain(error.localizedDescription) }
        doc.performGroupedEdit("Agent", ops)
    }
    func made(_ op: ReelOp) -> UInt32 {
        let known = Set(snapshot.clips.map(\.id))
        edit(op)
        return snapshot.clips.map(\.id).first { !known.contains($0) } ?? 0
    }
    func track(_ index: Int) -> UInt32 {
        while snapshot.tracks.count <= index { edit(.addTrack(index: snapshot.tracks.count)) }
        return snapshot.tracks[index].id
    }
    func film(_ name: String, track: UInt32, at: Double, length: Double = 10, sound: Bool = false) -> UInt32 {
        edit(.addMedia(descriptor: MediaDescriptor(
            path: "/nowhere/\(name).mov", kind: .video, duration: T(length), width: 1280, height: 720,
            fps: .thirty, hasVideo: true, hasAudio: sound)))
        return made(.addClip(track: track, media: snapshot.media.map(\.id).max()!, at: T(at)))
    }
    func box(_ track: UInt32, at: Double, for seconds: Double) -> UInt32 {
        made(.addShapeClip(
            track: track, at: T(at), duration: T(seconds),
            shape: ShapePatch(kind: .rectangle, width: 400, height: 200, fill: .some([1, 0, 0, 1]))))
    }
    func select(_ ids: [UInt32]) {
        doc.selection = Set(ids)
        controller.viewStateDidChange()
        spin(0.05)
    }
    /// The preview has a frame, so canvas points map to the view.
    func ready() { waitUntil(10) { self.controller.playback.playerLayer.videoRect.width > 10 } }
    func key(_ text: String, _ code: UInt16, _ flags: NSEvent.ModifierFlags = []) -> Bool {
        let event = NSEvent.keyEvent(
            with: .keyDown, location: .zero, modifierFlags: flags, timestamp: 0,
            windowNumber: window.windowNumber, context: nil, characters: text,
            charactersIgnoringModifiers: text, isARepeat: false, keyCode: code)!
        return controller.handleEditorKey(event)
    }
    func end() {
        controller.playback.pause()
        doc.undoManager?.removeAllActions()
        doc.updateChangeCount(.changeCleared)
        doc.close()
        spin(0.05)
    }
}
func image(_ view: NSView) -> Data {
    view.layoutSubtreeIfNeeded()
    let rep = view.bitmapImageRepForCachingDisplay(in: view.bounds)!
    view.cacheDisplay(in: view.bounds, to: rep)
    return rep.tiffRepresentation!
}

// MARK: - L the loop

/// An editor with 6 s to play, a loop at 0.5–1.5 s, and the times the player reports.
func looping(_ body: (Editor, () -> [Double], () -> Void) -> [String: Any]) -> [String: Any] {
    let e = Editor()
    defer { e.end() }
    _ = e.box(e.track(0), at: 0, for: 6)
    e.ready()
    var log: [Ticks] = []
    let forward = e.controller.playback.onTimeChanged
    e.controller.playback.onTimeChanged = { t in
        log.append(t)
        forward?(t)
    }
    e.doc.inOutRange = (start: T(0.5), end: T(1.5))
    e.controller.viewStateDidChange()
    return body(e, { log.map(S) }, { log = [] })
}
func parked(_ e: Editor, _ at: Double, _ clear: () -> Void) {
    e.controller.setPlayhead(T(at))
    spin(0.6)
    clear()
}
row("L1") {
    looping { e, log, clear in
        e.controller.toggleLoop(nil)
        var out: [String: Any] = ["loop": e.controller.loopEnabled]
        for (name, at) in [("past", 4.0), ("edge", 1.5)] {
            parked(e, at, clear)
            _ = e.key("j", 38)
            spin(0.7)
            out[name] = log()
            out[name + "_rate"] = e.controller.playback.rate
            e.controller.playback.pause()
            spin(0.1)
        }
        return out
    }
}
row("L2") {
    // Loop turned on while playing backwards past the range.
    looping { e, log, clear in
        parked(e, 4, clear)
        _ = e.key("j", 38)
        spin(0.4)
        e.controller.toggleLoop(nil)
        spin(0.4)
        return ["loop": e.controller.loopEnabled, "log": log()]
    }
}
row("L3") {
    // CONTROL: from inside the range backwards past its start; forwards it wraps, at ×1 and ×2.
    looping { e, log, clear in
        e.controller.toggleLoop(nil)
        parked(e, 0.8, clear)
        _ = e.key("j", 38)
        spin(0.7)
        let back = log()
        e.controller.playback.pause()
        parked(e, 1.2, clear)
        _ = e.key("l", 37)
        spin(1.2)
        let once = log()
        _ = e.key("l", 37)
        spin(1.4)
        return ["back": back, "once": once, "twice": log(), "rate": e.controller.playback.rate]
    }
}

// MARK: - A an action band's readout

/// 10 s of media from 1.3 s in, 6 s long, with ×2 from 3 to 4 s: 8.7 s of media for it.
func ramped() -> (Editor, UInt32, UInt32) {
    let e = Editor()
    let clip = e.film("ramp", track: e.track(0), at: 0)
    e.edit(.trimStart(clip: clip, to: T(1.3)))
    e.edit(.moveClip(clips: [clip], delta: -e.snapshot.clip(clip)!.start))
    e.edit(.trimEnd(clip: clip, to: T(6)))
    e.edit(.addAction(clip: clip, at: T(3), duration: T(1)))
    let action = e.snapshot.clip(clip)!.actions.first!.id
    e.edit(.setActionEnd(clip: clip, action: action, patch: ActionPatch(speed: 2)))
    e.select([clip])
    e.fresh()
    return (e, clip, action)
}
func span(_ e: Editor, _ clip: UInt32) -> [Double] {
    e.snapshot.clip(clip)!.actions.first.map { [S($0.start), S($0.duration)] } ?? []
}
/// The band dragged left a tenth of a second at a time until the core stops it, then on a whole
/// second more, and back to where it began. `move` takes seconds of travel; `paint` is what it drew.
func pull(_ e: Editor, _ clip: UInt32, down: () -> Void, move: (Double) -> Void, up: () -> Void,
          paint: () -> Data) -> [String: Any] {
    let first = span(e, clip)
    down()
    var held = first, drawn = Data(), stopped = 0.0, steps = 0
    for tenth in 1...25 {
        let by = -Double(tenth) / 10
        move(by)
        let now = span(e, clip)
        if now == held { stopped = by; break }
        (held, drawn, steps) = (now, paint(), steps + 1)
    }
    let refused = paint()
    move(stopped - 0.5)
    let farther = paint()
    let still = span(e, clip)
    move(-0.1)
    let returned = paint()
    move(stopped - 0.5)
    up()
    spin(0.2)
    let landed = span(e, clip)
    return [
        "first": first, "held": held, "still": still == held, "steps": steps, "stopped": stopped,
        "same": refused == drawn && farther == drawn && !drawn.isEmpty, "moves": returned != drawn,
        "landed": landed, "undo": e.undo]
}
func onTimeline(_ mode: ActionDragMode) -> [String: Any] {
    let (e, clip, action) = ramped()
    defer { e.end() }
    let timeline = e.timeline, layout = timeline.layout
    let found = e.snapshot.clip(clip)!
    let rect = layout.clipRect(found, row: 0)
    let lane = TimelineContentView.actionLane(
        content: TimelineContentView.contentRect(rect), sizeIndex: timeline.trackHeightIndex)
    let band = TimelineContentView.bandRect(found.actions[0], clip: found, lane: lane, layout: layout)
    let second = layout.width(of: T(1))
    let hit: TimelineHit
    let from: CGPoint
    switch mode {
    case .move: (hit, from) = (.action(clip: clip, action: action), CGPoint(x: band.midX, y: band.midY))
    case .resize(let edge):
        hit = .actionEdge(clip: clip, action: action, edge)
        from = CGPoint(x: edge == .start ? band.minX + 1 : band.maxX - 1, y: band.midY)
    }
    var at = from
    return pull(
        e, clip, down: { timeline.beginGesture(hit: hit, at: from, flags: [.command], clicks: 1) },
        move: { by in
            at = CGPoint(x: from.x + CGFloat(by) * second, y: from.y)
            timeline.continueGesture(at: at, flags: [.command])
        }, up: { timeline.endGesture(at: at, flags: [.command]) }, paint: { image(timeline.content) })
}
func onLane(_ mode: ActionDragMode) -> [String: Any] {
    let (e, clip, _) = ramped()
    defer { e.end() }
    e.controller.inspector!.select(.clip)
    spin(0.2)
    guard let lane = walk(e.controller.view).compactMap({ $0 as? ActionLaneView }).first
    else { return ["failed": "no lane"] }
    let box = lane.laneRect
    let second = box.width / CGFloat(6)
    let start = box.minX + 3 * second
    let x: CGFloat
    switch mode {
    case .move: x = start + second / 2
    case .resize(.start): x = start + 1.5
    case .resize(.end): x = start + second - 1.5
    }
    func send(_ type: NSEvent.EventType, _ by: Double) {
        let point = CGPoint(x: x + CGFloat(by) * second, y: box.midY)
        let event = NSEvent.mouseEvent(
            with: type, location: lane.convert(point, to: nil), modifierFlags: [], timestamp: 0,
            windowNumber: e.window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
        switch type {
        case .leftMouseDown: lane.mouseDown(with: event)
        case .leftMouseDragged: lane.mouseDragged(with: event)
        default: lane.mouseUp(with: event)
        }
    }
    var last = 0.0
    return pull(
        e, clip, down: { send(.leftMouseDown, 0) }, move: { last = $0; send(.leftMouseDragged, $0) },
        up: { send(.leftMouseUp, last) }, paint: { image(lane) })
}
let grips: [(String, ActionDragMode)] = [
    ("body", .move), ("start", .resize(.start)), ("end", .resize(.end))]
row("A1") { Dictionary(uniqueKeysWithValues: grips.map { ($0.0, onTimeline($0.1)) }) }
row("A2") { Dictionary(uniqueKeysWithValues: grips.map { ($0.0, onLane($0.1)) }) }
row("A3") {
    // Every tick refused: the action already where the media ends. The readout is the one of a drag
    // that came back to its start, and nothing is there to undo.
    let (e, clip, action) = ramped()
    defer { e.end() }
    var at = 3.0
    while at > 0.2 {
        let op = ReelOp.setAction(clip: clip, action: action, start: T(at - 0.1))
        guard (try? e.doc.tryEdit([op])) != nil else { break }
        e.edit(op)
        at -= 0.1
    }
    e.fresh()
    let timeline = e.timeline, layout = timeline.layout
    let found = e.snapshot.clip(clip)!
    let lane = TimelineContentView.actionLane(
        content: TimelineContentView.contentRect(layout.clipRect(found, row: 0)),
        sizeIndex: timeline.trackHeightIndex)
    let band = TimelineContentView.bandRect(found.actions[0], clip: found, lane: lane, layout: layout)
    let from = CGPoint(x: band.midX, y: band.midY)
    let second = layout.width(of: T(1))
    let was = span(e, clip)
    timeline.beginGesture(hit: .action(clip: clip, action: action), at: from, flags: [.command], clicks: 1)
    timeline.continueGesture(at: from, flags: [.command])
    let zero = image(timeline.content)
    timeline.continueGesture(at: CGPoint(x: from.x - second, y: from.y), flags: [.command])
    let refused = image(timeline.content)
    timeline.endGesture(at: CGPoint(x: from.x - second, y: from.y), flags: [.command])
    spin(0.1)
    return ["at": was, "same": zero == refused, "stays": span(e, clip) == was, "undo": e.undo]
}
row("A4") {
    let (e, clip, action) = ramped()
    defer { e.end() }
    let found = e.snapshot.clip(clip)!
    let session = ActionDragSession(
        clip: found, action: found.actions[0], mode: .move, grabAt: T(3.5), fps: .thirty)
    let there = session.placed(in: found) != nil
    e.edit(.removeAction(clip: clip, action: action))
    return ["there": there, "gone": session.placed(in: e.snapshot.clip(clip)!) == nil]
}

// MARK: - H a dragged track header

/// Three tracks of three heights: titles, a movie, sound.
func stacked() -> Editor {
    let e = Editor()
    _ = e.box(e.track(0), at: 0, for: 4)
    _ = e.film("mid", track: e.track(1), at: 0, sound: true)
    _ = e.made(.addTextClip(track: e.track(2), at: 0, duration: T(4), text: nil))
    e.select([])
    e.fresh()
    return e
}
func painted(_ e: Editor) -> NSBitmapImageRep {
    let headers = e.timeline.headers
    let rep = headers.bitmapImageRepForCachingDisplay(in: headers.bounds)!
    headers.cacheDisplay(in: headers.bounds, to: rep)
    return rep
}
/// The y of what a drag adds to the header column, in points from its top: the middle of the pixel
/// rows that differ from `rest`, when they are one line at most 3 pt thick; nil with no difference.
func line(_ e: Editor, over rest: NSBitmapImageRep) -> Double? {
    let now = painted(e)
    guard now.pixelsHigh == rest.pixelsHigh else { return -2 }
    let scale = Double(now.pixelsHigh) / Double(e.timeline.headers.bounds.height)
    let x = now.pixelsWide / 2
    let rows = (0..<now.pixelsHigh).filter { now.colorAt(x: x, y: $0) != rest.colorAt(x: x, y: $0) }
    guard let first = rows.first, let last = rows.last else { return nil }
    return Double(last - first + 1) / scale <= 3 ? Double(first + last + 1) / 2 / scale : -3
}
func middle(_ e: Editor, _ row: Int) -> CGPoint {
    let layout = e.timeline.layout
    return CGPoint(x: 40, y: (layout.rowTop(row) + layout.rowTop(row + 1)) / 2)
}
func order(_ e: Editor) -> [UInt32] { e.snapshot.tracks.reversed().map(\.id) }  // top first
/// The top of each track's row in the header column, and the bottom of the last.
func tops(_ e: Editor) -> ([UInt32: Double], Double) {
    let layout = e.timeline.layout, ids = order(e)
    let edge = { (row: Int) in Double(layout.rowTop(row) - TimelineLayout.rulerHeight) }
    return (Dictionary(uniqueKeysWithValues: ids.enumerated().map { ($1, edge($0)) }), edge(ids.count))
}
row("H1") {
    // Every move of every track. The oracle is the drop: the line is the edge, among the rows as they
    // stood, between the tracks the moved one ends up between.
    var out: [String: Any] = [:]
    for state in ["plain", "locked", "matte"] {
        for from in 0..<3 {
            for to in 0..<3 where state == "plain" || from != to {
                let e = stacked()
                defer { e.end() }
                let ids = order(e)
                if state == "locked" { e.edit(.setTrack(track: ids[from], hidden: true, locked: true)) }
                if state == "matte" { e.edit(.setTrack(track: ids[from], matte: .alpha)) }
                spin(0.02)
                e.fresh()
                let (top, bottom) = tops(e)
                let rest = painted(e)
                e.timeline.beginGesture(hit: .header(row: from), at: middle(e, from), flags: [], clicks: 1)
                e.timeline.continueGesture(at: middle(e, to), flags: [])
                let drawn = line(e, over: rest)
                e.timeline.endGesture(at: middle(e, to), flags: [])
                spin(0.02)
                let after = order(e), place = after.firstIndex(of: ids[from])!
                out["\(state) \(from)-\(to)"] = [
                    "line": drawn ?? -1, "moved": after != ids, "left": e.timeline.trackDrag == nil, "undo": e.undo,
                    "gap": place + 1 < after.count ? top[after[place + 1]]! : bottom]
            }
        }
    }
    return out
}
row("H2") {
    // The redraw: nothing but the drag marks the headers.
    let e = stacked()
    defer { e.end() }
    e.timeline.beginGesture(hit: .header(row: 0), at: middle(e, 0), flags: [], clicks: 1)
    spin(0.3)
    e.window.displayIfNeeded()
    e.timeline.headers.layer?.displayIfNeeded()
    func marked() -> Bool { e.timeline.headers.needsDisplay || e.timeline.headers.layer?.needsDisplay() == true }
    let before = marked()
    e.timeline.continueGesture(at: middle(e, 1), flags: [])
    let after = marked()
    e.timeline.endGesture(at: middle(e, 1), flags: [])
    return ["before": before, "after": after]
}
row("H3") {
    // Past both ends of the lanes.
    let e = stacked()
    defer { e.end() }
    let layout = e.timeline.layout
    var out: [String: Any] = ["bottom_edge": Double(layout.rowTop(3) - TimelineLayout.rulerHeight),
                              "top_edge": Double(layout.rowTop(0) - TimelineLayout.rulerHeight)]
    let rest = painted(e)
    for (name, from, y) in [("below", 0, layout.rowTop(3) + 200), ("above", 2, layout.rowTop(0) - 200)] {
        e.timeline.beginGesture(hit: .header(row: from), at: middle(e, from), flags: [], clicks: 1)
        e.timeline.continueGesture(at: CGPoint(x: 40, y: y), flags: [])
        out[name] = line(e, over: rest) ?? -1
        e.timeline.continueGesture(at: middle(e, from), flags: [])
        out[name + "_back"] = line(e, over: rest) == nil
        e.timeline.endGesture(at: middle(e, from), flags: [])
    }
    out["undo"] = e.undo
    return out
}
row("H4") {
    // A track added by an agent under the drag.
    let e = stacked()
    defer { e.end() }
    let rest = painted(e)
    e.timeline.beginGesture(hit: .header(row: 0), at: middle(e, 0), flags: [], clicks: 1)
    e.timeline.continueGesture(at: middle(e, 1), flags: [])
    let shown = line(e, over: rest) != nil
    e.edit(.addTrack(index: 0))
    let now = order(e), ended = e.timeline.trackDrag == nil
    // What the headers show with the drag gone is what they show anyway.
    let after = painted(e)
    e.timeline.trackDrag = nil
    let left = line(e, over: after) == nil
    e.fresh()
    e.timeline.continueGesture(at: middle(e, 2), flags: [])
    e.timeline.endGesture(at: middle(e, 2), flags: [])
    return ["shown": shown, "ended": ended, "left": left, "kept": order(e) == now, "undo": e.undo]
}

// MARK: - K the nudge keys

/// What `code` types on a layout: alone, or with ⇧.
func typed(_ layout: TISInputSource, _ code: UInt16, shift: Bool) -> String? {
    guard let raw = TISGetInputSourceProperty(layout, kTISPropertyUnicodeKeyLayoutData) else { return nil }
    let data = Unmanaged<CFData>.fromOpaque(raw).takeUnretainedValue() as Data
    return data.withUnsafeBytes { bytes in
        var dead: UInt32 = 0, length = 0
        var characters = [UniChar](repeating: 0, count: 4)
        let status = UCKeyTranslate(
            bytes.bindMemory(to: UCKeyboardLayout.self).baseAddress!, code, UInt16(kUCKeyActionDown),
            shift ? UInt32(shiftKey >> 8) & 0xFF : 0, UInt32(LMGetKbdType()),
            OptionBits(kUCKeyTranslateNoDeadKeysMask), &dead, 4, &length, &characters)
        return status == noErr && length > 0 ? String(utf16CodeUnits: characters, count: length) : nil
    }
}
func layouts() -> [(String, TISInputSource)] {
    let filter = [kTISPropertyInputSourceType as String: kTISTypeKeyboardLayout as Any] as CFDictionary
    let all = TISCreateInputSourceList(filter, true).takeRetainedValue() as! [TISInputSource]
    return all.compactMap { source in
        guard let raw = TISGetInputSourceProperty(source, kTISPropertyInputSourceID) else { return nil }
        let id = Unmanaged<CFString>.fromOpaque(raw).takeUnretainedValue() as String
        return (id.replacingOccurrences(of: "com.apple.keylayout.", with: ""), source)
    }
}
/// What a key does: frames moved, alone and with ⇧.
func nudges(_ layout: TISInputSource, _ code: UInt16) -> [Int] {
    let alone = typed(layout, code, shift: false), shifted = typed(layout, code, shift: true)
    return [(alone, 1), (shifted, 10)].map { text, step in
        (EditorKey.nudge(typed: text, alone: alone, shifted: shifted) ?? 0) * step
    }
}
row("K1") {
    // Named layouts, over the keys right of M and the one right of L.
    let all = Dictionary(layouts(), uniquingKeysWith: { a, _ in a })
    var out: [String: Any] = [:]
    for name in ["US", "British", "German", "Spanish-ISO", "Italian-Pro", "Swedish-Pro", "French", "Belgian",
                 "Ukrainian-PC", "Azeri", "RussianWin", "Russian", "Hebrew", "Turkish-QWERTY-PC"] {
        guard let layout = all[name] else { continue }
        out[name] = Dictionary(uniqueKeysWithValues: (0..<128).compactMap { code -> (String, [Int])? in
            // The keypad's keys carry a flag `isBare` refuses.
            guard ![65, 67, 69, 71, 75, 76, 78, 81].contains(code), !(82...92).contains(code), code != 95
            else { return nil }
            let moves = nudges(layout, UInt16(code))
            guard moves != [0, 0] else { return nil }
            return ("\(typed(layout, UInt16(code), shift: false) ?? "?")\(typed(layout, UInt16(code), shift: true) ?? "?")", moves)
        })
    }
    return out
}
row("K2") {
    // Every installed layout: a typed `,` never moves later, a typed `.` never earlier, and a letter or
    // a digit pressed alone nudges only when it is one of them.
    var wrong: [String] = [], count = 0, ten = 0
    for (name, layout) in layouts() {
        count += 1
        var both = Set<Int>()
        for code in UInt16(0)..<128 {
            let texts = [typed(layout, code, shift: false), typed(layout, code, shift: true)]
            let moves = nudges(layout, code)
            for (text, move) in zip(texts, moves) {
                if text == ",", move >= 0 { wrong.append("\(name) , \(move)") }
                if text == ".", move <= 0 { wrong.append("\(name) . \(move)") }
            }
            if let first = texts[0]?.first, first.isLetter || first.isNumber, moves[0] != 0 {
                wrong.append("\(name) \(first)")
            }
            if abs(moves[1]) == 10 { both.insert(moves[1]) }
        }
        if both == [10, -10] { ten += 1 }
    }
    return ["layouts": count, "wrong": Array(wrong.prefix(8)), "both": ten]
}
/// A key of another layout, as AppKit would hand it over: what it typed, and what it types with none and
/// with ⇧. The key map reads nothing else of an event.
final class ForeignKey: NSEvent {
    var typedText = "", alone = "", shifted = "", flags: NSEvent.ModifierFlags = []
    override var type: NSEvent.EventType { .keyDown }
    override var keyCode: UInt16 { 43 }
    override var modifierFlags: NSEvent.ModifierFlags { flags }
    override var characters: String? { typedText }
    override var charactersIgnoringModifiers: String? { typedText }
    override func characters(byApplyingModifiers modifiers: NSEvent.ModifierFlags) -> String? {
        modifiers.contains(.shift) ? shifted : alone
    }
}
row("K3") {
    // The wiring, on this Mac's layout: the keys at 43 and 47, and what ⇧ makes of them elsewhere.
    let e = Editor()
    defer { e.end() }
    let clip = e.box(e.track(0), at: 5, for: 2)
    e.select([clip])
    let now = TISCopyCurrentKeyboardLayoutInputSource().takeRetainedValue()
    guard typed(now, 43, shift: false) == ",", typed(now, 47, shift: false) == "." else {
        return ["failed": "this Mac's layout has no , and . at keys 43 and 47"]
    }
    func moved(_ text: String, _ code: UInt16, _ flags: NSEvent.ModifierFlags = []) -> Int {
        let was = e.snapshot.clip(clip)!.start
        _ = e.key(text, code, flags)
        return Int((e.snapshot.clip(clip)!.start - was) / 20_000)
    }
    func french(_ shift: Bool) -> Int {
        let key = ForeignKey()
        (key.typedText, key.alone, key.shifted) = (shift ? "." : ";", ";", ".")
        key.flags = shift ? .shift : []
        let was = e.snapshot.clip(clip)!.start
        _ = e.controller.handleEditorKey(key)
        return Int((e.snapshot.clip(clip)!.start - was) / 20_000)
    }
    return ["french": [french(false), french(true)], "moves": [
        "comma": moved(",", 43), "dot": moved(".", 47), "us_comma": moved("<", 43, .shift),
        "us_dot": moved(">", 47, .shift), "de_comma": moved(";", 43, .shift),
        "de_dot": moved(":", 47, .shift), "caps": moved(",", 43, .capsLock),
        // The ISO key, the keypad and the modifiers that are no nudge.
        "iso": moved("<", 10), "iso_shift": moved(">", 10, .shift),
        "keypad": moved(".", 65, .numericPad), "command": moved(",", 43, .command),
        "option": moved(".", 47, .option)]]
}

// MARK: - W an auto-sized text's side handles

func drag(_ e: Editor, _ id: UInt32, _ handle: CanvasHandle, by dx: CGFloat, release: Bool = true) {
    guard let box = e.canvas.box(for: id) else { return complain("no box") }
    let overlay = e.canvas.overlay
    let from = box.handlePoint(handle)
    func send(_ type: NSEvent.EventType, _ x: CGFloat) {
        let point = e.canvas.canvasToView(CGPoint(x: from.x + x, y: from.y))
        let event = NSEvent.mouseEvent(
            with: type, location: overlay.convert(point, to: nil), modifierFlags: [], timestamp: 0,
            windowNumber: e.window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
        switch type {
        case .leftMouseDown: overlay.mouseDown(with: event)
        case .leftMouseDragged: overlay.mouseDragged(with: event)
        default: overlay.mouseUp(with: event)
        }
        spin(0.02)
    }
    send(.leftMouseDown, 0)
    for step in 1...4 { send(.leftMouseDragged, dx * CGFloat(step) / 4) }
    if release { send(.leftMouseUp, dx) }
    spin(0.1)
}
/// The box's width before a `dx` drag of `handle` and after it, and the stored width.
func widths(_ patch: TextPatch, _ handle: CanvasHandle = .right, dx: CGFloat = 8, scale: Double = 1)
    -> [String: Any]
{
    let e = Editor()
    defer { e.end() }
    let id = e.made(.addTextClip(track: e.track(0), at: 0, duration: T(5), text: patch))
    if scale != 1 { e.edit(.setVideo(clips: [id], patch: VideoPatch(scale: scale))) }
    e.controller.setPlayhead(T(1))
    e.ready()
    e.select([id])
    e.fresh()
    let text = e.snapshot.clip(id)!.text!
    let was = Double(e.canvas.box(for: id)?.rect.width ?? 0) / scale
    let words = Double(LayerRenderers.measuredSize(for: text).width - 2 * LayerRenderers.textInsets(text).x)
    drag(e, id, handle, by: dx)
    let now = Double(e.canvas.box(for: id)?.rect.width ?? 0) / scale
    let stored = e.snapshot.clip(id)!.text!.width
    let undo = e.undo
    e.doc.undoManager?.undo()
    return ["was": was, "now": now, "words": words, "stored": stored ?? -1, "undo": undo,
            "back": e.snapshot.clip(id)!.text!.width == nil, "insets": Double(LayerRenderers.textInsets(text).x)]
}
let title = "Twelve words of a title"
row("W1") {
    let padded = TextPatch(content: title, backdrop: .some(BackdropProps(padding: 100)))
    return ["right": widths(padded), "left": widths(padded, .left, dx: -8), "half": widths(padded, scale: 0.5),
            "outline": widths(TextPatch(content: title, outline: .some(OutlineProps(width: 40)))),
            "plain": widths(TextPatch(content: title)), "corner": widths(padded, .bottomRight)]
}
row("W2") {
    // A word caption's room, with no backdrop.
    ["pop": widths(TextPatch(
        content: title,
        words: (0..<5).map { TextWord(start: T(Double($0)), end: T(Double($0) + 1)) },
        wordStyle: .some(WordStyle(mode: .highlight, activeScale: 1.4))))]
}
row("W3") {
    // An action whose end is larger, the playhead before it: the end's width is of the end's words.
    let e = Editor()
    defer { e.end() }
    let id = e.made(.addTextClip(
        track: e.track(0), at: 0, duration: T(5),
        text: TextPatch(content: title, size: 40, backdrop: .some(BackdropProps(padding: 100)))))
    e.edit(.addAction(clip: id, at: T(2), duration: T(1)))
    let action = e.snapshot.clip(id)!.actions[0].id
    e.edit(.setActionEnd(clip: id, action: action, patch: ActionPatch(text: TextPatch(size: 80))))
    e.ready()
    e.select([id])
    e.doc.playhead = T(2.5)
    e.doc.selectAction(action)
    e.controller.setPlayhead(T(1))
    e.controller.viewStateDidChange()
    spin(0.2)
    let kept = e.doc.selectedAction == action
    drag(e, id, .right, by: 4)
    var end = e.snapshot.clip(id)!.text!
    end = InspectorBinding.decode(
        TextProps.self, e.doc.editedProject.clipState(id, at: T(3))?["text"])!
    var auto = end
    auto.width = nil
    return ["kept": kept, "stored": end.width ?? -1, "base": e.snapshot.clip(id)!.text!.width == nil,
            "words": Double(LayerRenderers.measuredSize(for: auto).width - 2 * LayerRenderers.textInsets(auto).x)]
}

// MARK: - R the canvas modes and the playhead

/// Two boxes with a gap, the first selected, the playhead inside it.
func gapped(at: Double = 1) -> (Editor, UInt32) {
    let e = Editor()
    let first = e.film("first", track: e.track(0), at: 0, length: 2)
    _ = e.film("second", track: e.track(0), at: 3, length: 3)
    e.controller.setPlayhead(T(at))
    e.ready()
    e.select([first])
    waitUntil(3) { e.canvas.box(for: first) != nil }
    e.fresh()
    return (e, first)
}
let arms: [(String, (Editor) -> Void)] = [
    ("zoom", { $0.controller.zoomToRegion(nil) }),
    ("place", { $0.controller.placeObscureRegion(nil) }),
    ("aim", { $0.controller.aimStageCamera(nil) })]
func armed(_ e: Editor) -> Bool {
    walk(e.controller.view).contains { $0 is CanvasModeOverlay }
}
row("R1") {
    var out: [String: Any] = [:]
    for (name, arm) in arms {
        for way in ["scrub", "inside", "last", "step"] {
            let (e, first) = gapped()
            defer { e.end() }
            if name == "aim" { e.edit(.setVideo(clips: [first], patch: VideoPatch(stage: .some(StagePatch())))); spin(0.2) }
            arm(e)
            let on = armed(e)
            switch way {
            case "scrub": e.controller.setPlayhead(T(2.5))
            case "inside": e.controller.setPlayhead(T(0.5))
            case "last": e.controller.setPlayhead(T(2) - 20_000)
            default:
                e.controller.setPlayhead(T(2) - 20_000)
                spin(0.2)
                e.controller.playback.stepFrames(1, fps: .thirty)
                spin(0.5)
            }
            out["\(name) \(way)"] = [on, armed(e)]
        }
    }
    return out
}
row("R2") {
    let (e, _) = gapped(at: 1.6)
    defer { e.end() }
    e.controller.zoomToRegion(nil)
    let on = armed(e)
    e.controller.playback.play()
    spin(0.15)
    let playing = armed(e) && e.controller.playback.isPlaying
    waitUntil(4) { e.doc.playhead > T(2.3) }
    e.controller.playback.pause()
    return ["on": on, "playing": playing, "past": S(e.doc.playhead) > 2.2, "armed": armed(e)]
}
row("R3") {
    // A band half drawn when the playhead goes: the release does nothing.
    let (e, first) = gapped()
    defer { e.end() }
    e.controller.zoomToRegion(nil)
    guard let region = e.controller.canvasRegion else { return ["failed": "not armed"] }
    func send(_ type: NSEvent.EventType, _ x: CGFloat, _ y: CGFloat) {
        let event = NSEvent.mouseEvent(
            with: type, location: region.convert(CGPoint(x: x, y: y), to: nil), modifierFlags: [],
            timestamp: 0, windowNumber: e.window.windowNumber, context: nil, eventNumber: 0, clickCount: 1,
            pressure: 1)!
        switch type {
        case .leftMouseDown: region.mouseDown(with: event)
        case .leftMouseDragged: region.mouseDragged(with: event)
        default: region.mouseUp(with: event)
        }
    }
    let middle = CGPoint(x: region.bounds.midX, y: region.bounds.midY)
    send(.leftMouseDown, middle.x - 60, middle.y - 40)
    send(.leftMouseDragged, middle.x + 60, middle.y + 40)
    e.controller.setPlayhead(T(2.5))
    send(.leftMouseUp, middle.x + 60, middle.y + 40)
    spin(0.1)
    return ["armed": armed(e), "actions": e.snapshot.clip(first)!.actions.count, "undo": e.undo]
}
row("R4") {
    // Who has the keys when the mode goes: whoever had them.
    var out: [String: Any] = [:]
    for name in ["mode", "field", "transcript", "nobody", "esc"] {
        let (e, first) = gapped()
        defer { e.end() }
        e.controller.zoomToRegion(nil)
        var held: NSResponder?
        switch name {
        case "field":
            e.controller.inspector!.select(.clip)
            spin(0.1)
            let field = walk(e.controller.inspector!.view).compactMap { $0 as? NSTextField }.first { $0.isEditable }
            e.window.makeFirstResponder(field)
            (field?.currentEditor() as? NSTextView)?.insertText("7", replacementRange: NSRange(location: 0, length: 0))
            held = e.window.firstResponder
        case "transcript":
            e.controller.inspector!.select(.transcript)
            spin(0.2)
            let view = walk(e.controller.inspector!.view).compactMap { $0 as? TranscriptView }.first
            e.window.makeFirstResponder(view)
            held = view
        case "nobody": e.window.makeFirstResponder(nil); held = e.window.contentView
        case "esc": held = e.canvas.overlay
        default: held = e.window.contentView
        }
        let still = armed(e)
        if name == "esc" { e.controller.endRegionMode() } else { e.controller.setPlayhead(T(2.5)) }
        spin(0.05)
        out[name] = [still, !armed(e), held != nil && e.window.firstResponder === held,
                     e.snapshot.clip(first) != nil]
    }
    return out
}
row("R5") {
    // An adjustment clip has no box, and none to come back.
    let e = Editor()
    defer { e.end() }
    _ = e.film("under", track: e.track(0), at: 0, length: 4)
    e.controller.setPlayhead(T(1))
    e.select([])
    e.ready()
    e.controller.insertAdjustmentClip(nil)
    spin(0.3)
    e.controller.pickQualifier(nil)
    let armed = e.controller.qualifierPick != nil
    e.controller.pickQualifier(nil)
    return ["armed": armed, "ended": e.controller.qualifierPick == nil, "undrawn": e.canvas.primaryBox == nil,
            "canvas": e.window.firstResponder === e.canvas.overlay]
}
