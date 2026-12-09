// tools/proof/insert_flash_probe.swift — the in-process instrument behind
// `insert_flash_probe.py` (#654). Compiled with every file in `app/Sources` but
// `main.swift` over `swift_build.py`'s line, copied in as `main.swift`, with the
// app's `Fonts`, `Blank.mp4` and a `default.metallib` of the app's own shader
// beside it — `media_less_playback_probe.swift`'s build.
//
//     insert_flash_probe <sdr.framejob> <hlg.framejob> <card.js>
//
// Each package is opened in a real editor window, and the editor's OWN player
// layer is sampled in 1 ms run-loop slices around an edit: the current item,
// `Playback.isSeeking`, `AVPlayerLayer.displayedPixelBuffer()` (its 40 × 40
// mean and IOSurface id) and the hold — the sublayer named
// "FrameJobPreviewHold" beside the player layer, found by name so this file
// names no symbol the unfixed tree lacks. Held rebuilds use
// `scope_playhead_probe.swift`'s `arm` / `waitHeld` / `release` over
// `Playback.rebuildHop`. The answer is one line, `ANSWER <json>`.
import AppKit
import AVFoundation
import IOSurface

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
NSApplication.shared.setActivationPolicy(.accessory)
UserDefaults.standard.setVolatileDomain(
    ["FrameJobPreviewQuality": 0], forName: UserDefaults.argumentDomain)

let holdName = "FrameJobPreviewHold"

/// `media_less_playback_probe.swift`'s grid mean: (r + g + b) / 3 over a 40 × 40
/// grid, each channel 0…255, of a 32BGRA or 64RGBAHalf buffer; nil means otherwise.
func gridMean(_ buffer: CVPixelBuffer) -> (format: String, mean: Int?, exact: Double?) {
    let type = CVPixelBufferGetPixelFormatType(buffer)
    let format = String(bytes: [24, 16, 8, 0].map { UInt8((type >> UInt32($0)) & 0xFF) },
                        encoding: .ascii) ?? "\(type)"
    guard type == kCVPixelFormatType_32BGRA || type == kCVPixelFormatType_64RGBAHalf,
        CVPixelBufferLockBaseAddress(buffer, .readOnly) == kCVReturnSuccess
    else { return (format, nil, nil) }
    defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
    let w = CVPixelBufferGetWidth(buffer), h = CVPixelBufferGetHeight(buffer)
    let row = CVPixelBufferGetBytesPerRow(buffer)
    guard let base = CVPixelBufferGetBaseAddress(buffer) else { return (format, nil, nil) }
    var sum = 0, exact = 0.0, n = 0
    for y in stride(from: 0, to: h, by: max(h / 40, 1)) {
        for x in stride(from: 0, to: w, by: max(w / 40, 1)) {
            var channels = [0, 0, 0]
            if type == kCVPixelFormatType_32BGRA {
                let p = (base + y * row).assumingMemoryBound(to: UInt8.self) + x * 4
                channels = [Int(p[0]), Int(p[1]), Int(p[2])]
            } else {
                let p = (base + y * row).assumingMemoryBound(to: Float16.self) + x * 4
                channels = (0..<3).map { Int((Float(p[$0]) * 255).rounded()) }
            }
            sum += (channels[0] + channels[1] + channels[2]) / 3
            exact += Double(channels[0] + channels[1] + channels[2]) / 3
            n += 1
        }
    }
    return (format, sum / max(n, 1), exact / Double(max(n, 1)))
}

func spin(_ seconds: Double) {
    let deadline = Date().addingTimeInterval(seconds)
    while Date() < deadline {
        RunLoop.main.run(mode: .default, before: Date().addingTimeInterval(0.02))
    }
}

let args = CommandLine.arguments
guard args.count == 4 else {
    print("usage: insert_flash_probe <sdr.framejob> <hlg.framejob> <card.js>")
    exit(2)
}
let cardURL = URL(fileURLWithPath: args[3])

// MARK: - Surfaces

func surface(of buffer: CVPixelBuffer) -> IOSurfaceRef? {
    CVPixelBufferGetIOSurface(buffer)?.takeUnretainedValue()
}

/// A layer's contents when it is an IOSurface, else nil.
func surfaceContents(_ layer: CALayer) -> IOSurfaceRef? {
    guard let contents = layer.contents else { return nil }
    let object = contents as AnyObject
    guard CFGetTypeID(object) == IOSurfaceGetTypeID() else { return nil }
    return unsafeBitCast(object, to: IOSurfaceRef.self)
}

func buffer(over surface: IOSurfaceRef) -> CVPixelBuffer? {
    var out: Unmanaged<CVPixelBuffer>?
    guard CVPixelBufferCreateWithIOSurface(nil, surface, nil, &out) == kCVReturnSuccess
    else { return nil }
    return out?.takeRetainedValue()
}

/// The colour attachments a row compares (O1).
func colour(_ buffer: CVPixelBuffer) -> [String: String] {
    var out: [String: String] = [:]
    for key in [kCVImageBufferColorPrimariesKey, kCVImageBufferTransferFunctionKey,
                kCVImageBufferYCbCrMatrixKey]
    {
        if let value = CVBufferCopyAttachment(buffer, key, nil) {
            out[key as String] = "\(value)"
        }
    }
    return out
}

/// Surface id + seed → the 40 × 40 mean, so a 1 ms slice reads a surface once per content.
var meanCache: [String: Int] = [:]
func cachedMean(_ s: IOSurfaceRef, _ make: () -> CVPixelBuffer?) -> Int {
    let key = "\(IOSurfaceGetID(s))/\(IOSurfaceGetSeed(s))"
    if let m = meanCache[key] { return m }
    let m = make().flatMap { gridMean($0).mean } ?? -1
    meanCache[key] = m
    return m
}

/// Details of a buffer for O1.
func describe(_ buffer: CVPixelBuffer?) -> [String: Any] {
    guard let buffer = buffer else { return [:] }
    let grid = gridMean(buffer)
    return [
        "surface": surface(of: buffer).map { Int(IOSurfaceGetID($0)) } ?? 0,
        "format": grid.format, "colour": colour(buffer), "mean": grid.exact ?? -1,
    ]
}

// MARK: - Items

var items: [AVPlayerItem] = []
func itemIndex(_ item: AVPlayerItem?) -> Int {
    guard let item = item else { return 0 }
    if let i = items.firstIndex(where: { $0 === item }) { return i + 1 }
    items.append(item)
    return items.count
}

func holdLayer(of layer: AVPlayerLayer) -> CALayer? {
    layer.superlayer?.sublayers?.first { $0.name == holdName }
}

/// C's test: the hold is up over the player layer.
func holdUp(_ layer: AVPlayerLayer) -> Bool {
    guard let hold = holdLayer(of: layer) else { return false }
    return !hold.isHidden && hold.opacity == 1 && surfaceContents(hold) != nil
        && hold.frame == layer.frame && hold.zPosition > 0
}

/// The fields of one sample, in order.
let fields = ["t", "item", "seeking", "shownMean", "shownSurface", "found", "hidden", "opacity",
              "holdSurface", "contents", "holdMean", "frame", "z", "anims", "serial", "status",
              "playerTicks"]

func sampleRow(_ layer: AVPlayerLayer, t: Double, seeking: Bool, playback: Playback) -> [Any] {
    var shownMean = -1, shownSurface = 0
    if let shown = layer.displayedPixelBuffer() {
        if let s = surface(of: shown) {
            shownSurface = Int(IOSurfaceGetID(s))
            shownMean = cachedMean(s) { shown }
        } else {
            shownMean = gridMean(shown).mean ?? -1
        }
    }
    let item = itemIndex(layer.player?.currentItem)
    let tail: [Any] = [
        playback.seekSerial, layer.player?.currentItem?.status.rawValue ?? -1,
        layer.player.map { CompositionBuilder.ticks($0.currentTime()) } ?? -1,
    ]
    guard let hold = holdLayer(of: layer) else {
        return [t, item, seeking, shownMean, shownSurface, false, true, 0.0, 0, false, -1,
                false, 0.0, 0] + tail
    }
    var holdSurface = 0, holdMean = -1
    if let s = surfaceContents(hold) {
        holdSurface = Int(IOSurfaceGetID(s))
        holdMean = cachedMean(s) { buffer(over: s) }
    }
    return [t, item, seeking, shownMean, shownSurface, true, hold.isHidden, Double(hold.opacity),
            holdSurface, hold.contents != nil, holdMean, hold.frame == layer.frame,
            Double(hold.zPosition), hold.animationKeys()?.count ?? 0] + tail
}

/// One opened document and the editor over it.
final class Opened {
    let document: ProjectDocument
    let editor: EditorViewController
    let layer: AVPlayerLayer
    let player: AVPlayer
    var playback: Playback { editor.playback }

    init(_ path: String) {
        let url = URL(fileURLWithPath: path)
        document = ProjectDocument()
        try! document.read(from: url, ofType: ProjectDocument.projectTypeIdentifier)
        document.fileURL = url
        NSDocumentController.shared.addDocument(document)
        document.makeWindowControllers()
        document.showWindows()
        editor = document.windowControllers.first!.contentViewController as! EditorViewController
        layer = editor.playback.playerLayer
        player = layer.player!
        spin(3)
    }

    /// The displayed buffer on settle (up to 3 s), `preview_refresh_probe.py`'s.
    func settledMean() -> [String: Any] {
        let started = Date()
        var shown = layer.displayedPixelBuffer()
        while shown == nil, Date().timeIntervalSince(started) < 3 {
            RunLoop.main.run(mode: .default, before: Date().addingTimeInterval(0.02))
            shown = layer.displayedPixelBuffer()
        }
        return [
            "playhead": document.playhead,
            "playerTicks": CompositionBuilder.ticks(player.currentTime()),
            "mean": shown.flatMap { gridMean($0).mean } ?? -1,
        ]
    }

    /// Samples `layers` (the editor's first) from `lead` s before `edit` until `seconds`
    /// after it, in 1 ms slices: `isSeeking` read at the top of each slice, then `slice`,
    /// then one row per layer.
    func record(
        _ layers: [AVPlayerLayer]? = nil, seconds: Double = 1.5, lead: Double = 0.05,
        slice: (() -> Void)? = nil, _ edit: () -> Void
    ) -> [String: Any] {
        let layers = layers ?? [layer]
        var rows: [[[Any]]] = layers.map { _ in [] }
        var pre: [String: Any] = [:]
        var held: [String: Any]?
        var editAt = 0.0
        var edited = false
        let started = CACurrentMediaTime()
        func take() {
            let seeking = playback.isSeeking
            slice?()
            let t = ((CACurrentMediaTime() - editAt) * 1000 * 100).rounded() / 100
            for (i, l) in layers.enumerated() {
                rows[i].append(sampleRow(l, t: edited ? t : -1, seeking: seeking, playback: playback))
            }
            if edited, held == nil, holdUp(layer), let hold = holdLayer(of: layer),
                let s = surfaceContents(hold)
            {
                var h = describe(buffer(over: s))
                h["surface"] = Int(IOSurfaceGetID(s))
                h["anims"] = hold.animationKeys() ?? []
                h["t"] = t
                held = h
            }
            // A slice of the run loop: it returns after the first source served, or after 1 ms.
            // (Serving every source for a full 1 ms lets Q1's no-op seeks complete two to a
            // slice, so a completion finds none queued and the scrub rests: measured.)
            RunLoop.main.run(mode: .default, before: Date().addingTimeInterval(0.001))
        }
        while CACurrentMediaTime() - started < lead { take() }
        // The pre-edit rows carry t = -1; the picture on the layer just before the edit.
        pre = describe(layer.displayedPixelBuffer())
        editAt = CACurrentMediaTime()
        edit()
        edited = true
        while CACurrentMediaTime() - editAt < seconds { take() }
        return ["layers": rows, "pre": pre, "held": held ?? [:]]
    }

    func setPlayhead(_ seconds: Double) {
        editor.setPlayhead(ReelTime.ticks(seconds: seconds))
        spin(1.5)
    }

    func insertCard() {
        do {
            try editor.insertGraphic(from: cardURL, grouped: false)
        } catch {
            FileHandle.standardError.write("insert failed: \(error)\n".data(using: .utf8)!)
        }
    }
}

// MARK: - The hold of a rebuild (`scope_playhead_probe.swift`'s seam)

final class Hold {
    let lock = NSLock()
    var block: (((any Error)?) -> Void)?
}
let hold = Hold()

func arm(_ o: Opened) {
    hold.lock.lock()
    hold.block = nil
    hold.lock.unlock()
    o.playback.rebuildHop = { block in
        hold.lock.lock()
        hold.block = block
        hold.lock.unlock()
    }
}

/// Waits (≤ 10 s) for the held block, then for five equal player reads 20 ms apart (≤ 3 s).
func waitHeld(_ o: Opened) -> (((any Error)?) -> Void)? {
    var block: (((any Error)?) -> Void)?
    let deadline = Date().addingTimeInterval(10)
    while block == nil && Date() < deadline {
        RunLoop.main.run(mode: .default, before: Date().addingTimeInterval(0.02))
        hold.lock.lock()
        block = hold.block
        hold.lock.unlock()
    }
    guard block != nil else {
        o.playback.rebuildHop = nil
        return nil
    }
    var last = o.player.currentTime()
    var same = 0
    let until = Date().addingTimeInterval(3)
    while same < 5 && Date() < until {
        RunLoop.main.run(mode: .default, before: Date().addingTimeInterval(0.02))
        let now = o.player.currentTime()
        if now == last { same += 1 } else { same = 0; last = now }
    }
    return block
}

func release(_ o: Opened, _ block: (((any Error)?) -> Void)?) {
    block?(nil)
    o.playback.rebuildHop = nil
}

/// The hold's state for E1.
func holdState(_ layer: AVPlayerLayer) -> [String: Any] {
    guard let h = holdLayer(of: layer) else { return ["found": false] }
    return ["found": true, "up": holdUp(layer), "hidden": h.isHidden, "contents": h.contents != nil]
}

/// The editor view as `cacheDisplay` paints it, read at the well's centre (21 × 21 px).
func cachedWellMean(_ o: Opened) -> Double {
    guard let host = o.editor.previewCanvas?.playerHost else { return -1 }
    let view = o.editor.view
    guard let rep = view.bitmapImageRepForCachingDisplay(in: view.bounds) else { return -1 }
    view.cacheDisplay(in: view.bounds, to: rep)
    let c = host.convert(NSPoint(x: host.bounds.midX, y: host.bounds.midY), to: view)
    let scale = CGFloat(rep.pixelsWide) / max(view.bounds.width, 1)
    let cx = Int(c.x * scale)
    let cy = Int((view.isFlipped ? c.y : view.bounds.height - c.y) * scale)
    var sum = 0.0, n = 0.0
    for y in (cy - 10)...(cy + 10) {
        for x in (cx - 10)...(cx + 10) {
            guard x >= 0, y >= 0, x < rep.pixelsWide, y < rep.pixelsHigh,
                let colour = rep.colorAt(x: x, y: y)?.usingColorSpace(.sRGB)
            else { continue }
            sum += Double(colour.redComponent + colour.greenComponent + colour.blueComponent) / 3 * 255
            n += 1
        }
    }
    return n > 0 ? sum / n : -1
}

// MARK: - The run

// No App Nap: an accessory process behind other windows has its timers coalesced, and the
// samples are timings.
let activity = ProcessInfo.processInfo.beginActivity(
    options: [.userInitiated, .latencyCritical], reason: "insert_flash_probe samples the preview")
var answer: [String: Any] = ["fields": fields]
let sdr = Opened(args[1])
let imageClip = sdr.document.editedProject.snapshot.clips.first!.id

// T0 — Insert ▸ Graphic's body at 0.
answer["T0"] = sdr.record { sdr.insertCard() }
// T1 — the same at 1.5 s.
sdr.setPlayhead(1.5)
answer["T1"] = sdr.record { sdr.insertCard() }
// S — Insert ▸ Shape.
spin(1)
answer["S"] = sdr.record { sdr.editor.addShapeClipAtPlayhead(nil) }
// U — undo it.
spin(1)
answer["U"] = sdr.record { sdr.document.undoManager?.undo() }
// N — a property-only edit.
spin(1)
answer["N"] = sdr.record {
    sdr.document.applyEdit("Probe", [.setVideo(clips: [imageClip], patch: VideoPatch(opacity: 0.5))])
}
spin(1)

// Q1 — a scrub across the swap: paused at 0.5 s, S held; from before the release until 1 s
// after the swap, two asked seeks per slice (0.5 s, then 1 s). They go through
// `Playback.seek(to:)`, the door `editor.setPlayhead` calls, not through `setPlayhead`
// itself: at this rate its timeline redraw (`timelinePlayheadMoved`) starves the swapped-in
// item, whose status stayed unknown with no seek completed for the whole second (measured on
// the unfixed tree, each of `setPlayhead`'s hooks alone; only that one stalls it). A take
// that rested is retaken.
var takes: [[String: Any]] = []
for _ in 0..<5 {
    sdr.setPlayhead(0.5)
    arm(sdr)
    sdr.editor.addShapeClipAtPlayhead(nil)
    let block = waitHeld(sdr)
    let take = sdr.record(seconds: 1.0, lead: 0.01, slice: {
        sdr.playback.seek(to: ReelTime.ticks(seconds: 0.5))
        sdr.playback.seek(to: ReelTime.ticks(seconds: 1.0))
    }) { release(sdr, block) }
    takes.append(take)
    spin(1.5)
    // Counted: `isSeeking` true at every slice top from the swap to 300 ms after the new
    // item's first displayed buffer (the Python side judges it again; this only stops retaking).
    let rows = (take["layers"] as! [[[Any]]])[0]
    let old = (rows.first?[1] as? Int) ?? 0
    var counted = false
    if let swap = rows.firstIndex(where: { ($0[0] as! Double) >= 0 && ($0[1] as! Int) != old }) {
        let item = rows[swap][1] as! Int
        if let first = rows[swap...].firstIndex(where: {
            ($0[1] as! Int) == item && ($0[3] as! Int) >= 0
        }) {
            let until = (rows[first][0] as! Double) + 300
            counted = rows[swap...].filter { ($0[0] as! Double) <= until }
                .allSatisfy { $0[2] as! Bool }
        }
    }
    if counted { break }
    sdr.document.undoManager?.undo()
    spin(1.5)
}
answer["Q1"] = takes

// O2 — an edit at the timeline's end.
sdr.editor.setPlayhead(sdr.document.editedProject.duration)
spin(1.5)
let atEnd = sdr.settledMean()
var o2 = sdr.record { sdr.editor.addShapeClipAtPlayhead(nil) }
o2["atEnd"] = atEnd
answer["O2"] = o2

// W1 — the preview window's layer has its own hold.
sdr.setPlayhead(1.0)
sdr.editor.togglePreviewWindow(nil)
spin(2)
if let panelLayer = sdr.editor.previewWindow?.window?.contentView?.layer?.sublayers?
    .compactMap({ $0 as? AVPlayerLayer }).first
{
    var w1 = sdr.record([panelLayer, sdr.layer]) { sdr.editor.addShapeClipAtPlayhead(nil) }
    w1["panel"] = true
    answer["W1"] = w1
} else {
    answer["W1"] = ["panel": false]
}
sdr.editor.togglePreviewWindow(nil)
spin(1)

// E1 — the rebuild held: after the swap the hold is up; every clip deleted in the same
// run-loop turn hides it.
sdr.setPlayhead(1.0)
arm(sdr)
sdr.editor.addShapeClipAtPlayhead(nil)
let e1Block = waitHeld(sdr)
let e1Before = itemIndex(sdr.player.currentItem)
release(sdr, e1Block)
let e1Swapped = itemIndex(sdr.player.currentItem) != e1Before
let e1Up = holdState(sdr.layer)
let e1WellMean = cachedWellMean(sdr)
let everything = sdr.document.editedProject.snapshot.clips.map(\.id)
sdr.document.applyEdit("Probe", .delete(clips: everything))
let e1After = holdState(sdr.layer)
answer["E1"] = [
    "held": e1Block != nil, "swapped": e1Swapped, "up": e1Up, "after": e1After,
    "clipsAfter": sdr.document.editedProject.snapshot.clips.count,
    "itemAfter": sdr.player.currentItem != nil, "wellMean": e1WellMean,
] as [String: Any]
spin(1)
sdr.document.close()
spin(0.5)

// H1 — an HLG composition's swap is not held.
let hlg = Opened(args[2])
answer["H1"] = hlg.record { hlg.insertCard() }
hlg.document.close()
spin(0.5)

ProcessInfo.processInfo.endActivity(activity)
let data = try! JSONSerialization.data(withJSONObject: answer, options: [.sortedKeys])
FileHandle.standardOutput.write("ANSWER ".data(using: .utf8)! + data + "\n".data(using: .utf8)!)
exit(0)
