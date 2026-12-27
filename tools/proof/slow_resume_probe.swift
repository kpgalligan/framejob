// tools/proof/slow_resume_probe.swift — the in-process instrument behind
// `slow_resume_proof.py` (#835, spec §11 AU-171). Compiled with every file in
// `app/Sources` but `main.swift`, copied in as `main.swift`, `Blank.mp4` beside.
//
//     slow_resume_probe <work-dir> [still]      `still`: no R row, so nothing plays
//
// The rows are described in `slow_resume_proof.py`. R rows drive a real
// `Playback` (so a real `AVPlayer`, its taps and the live meter) over documents
// made from ops; their sound is noise at −60 dBFS. One line `ANSWER {json}`.
import AVFoundation
import AppKit

_ = NSApplication.shared
NSApplication.shared.setActivationPolicy(.prohibited)

let SEC: Ticks = 600_000
var rows: [[String: Any]] = []

func row(_ id: String, _ ok: Bool, _ detail: String) {
    rows.append(["id": id, "ok": ok, "detail": detail])
}

func finish() -> Never {
    let data = (try? JSONSerialization.data(withJSONObject: ["rows": rows], options: [.sortedKeys]))
        ?? Data("{}".utf8)
    print("ANSWER " + String(decoding: data, as: UTF8.self))
    exit(0)
}

func fail(_ ids: [String], _ why: String) { for id in ids { row(id, false, why) } }

let still = CommandLine.arguments.count > 2
let work = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
try? FileManager.default.createDirectory(at: work, withIntermediateDirectories: true)

func pump(_ seconds: Double) { RunLoop.main.run(until: Date().addingTimeInterval(seconds)) }

func pump(upTo seconds: Double, until done: () -> Bool) -> Bool {
    let end = Date().addingTimeInterval(seconds)
    while !done() {
        if Date() > end { return false }
        pump(0.005)
    }
    return true
}

func dB(_ x: Double?) -> String { x.map { String(format: "%.2f", $0) } ?? "nil" }

func s(_ t: Ticks) -> String { String(format: "%.2f", Double(t) / Double(SEC)) }

// MARK: - The fixture

let noise = work.appendingPathComponent("noise.wav")
do {
    let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 1)!
    let frames = 48000 * 40
    let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(frames))!
    buffer.frameLength = AVAudioFrameCount(frames)
    var seed: UInt64 = 9
    for i in 0..<frames {
        seed = seed &* 6_364_136_223_846_793_005 &+ 1_442_695_040_888_963_407
        buffer.floatChannelData![0][i] = 0.001 * (Float(seed >> 40) / Float(1 << 23) - 1)
    }
    try AVAudioFile(forWriting: noise, settings: format.settings).write(from: buffer)
} catch {
    fail(["D2", "R1", "R2", "R3", "R4", "R5", "R6"], "the noise: \(error)")
    finish()
}

/// The noise at ×1 from 0 on one track (unless `beside` is false), and on
/// another a clip of it at `speed`, starting at `at` seconds.
func fixture(speed: Double, at start: Ticks, beside: Bool = true) -> ProjectDocument? {
    let document = ProjectDocument()
    document.performGroupedEdit("Media", [
        .addMedia(descriptor: MediaDescriptor(
            path: noise.path, kind: .audio, duration: 40 * SEC, hasVideo: false, hasAudio: true))
    ])
    guard let media = document.project.snapshot.media.first?.id,
        var track = document.project.snapshot.tracks.first?.id
    else { return nil }
    if beside {
        document.performGroupedEdit("Clip", [.addClip(track: track, media: media, at: 0)])
        document.performGroupedEdit("Track", [.addTrack(index: 0)])
        guard let other = document.project.snapshot.tracks.first(where: { $0.id != track })?.id
        else { return nil }
        track = other
    }
    document.performGroupedEdit("Slow", [.addClip(track: track, media: media, at: start)])
    guard let clip = document.project.snapshot.clips.first(where: { $0.track == track })?.id
    else { return nil }
    if speed != 1 {
        document.performGroupedEdit("Speed", [.setSpeed(clip: clip, rate: speed, keepPitch: true)])
    }
    return document
}

var nextKey = 8350
func player(_ document: ProjectDocument) -> Playback? {
    nextKey += 1
    let playback = Playback(recipeKey: nextKey)
    playback.update(
        project: document.project, urls: [document.project.snapshot.media[0].id: noise], isLive: false)
    guard pump(upTo: 20, until: { playback.built != nil && !playback.isSeeking }) else { return nil }
    return playback
}

func park(_ playback: Playback, at t: Ticks) {
    playback.seek(to: t)
    _ = pump(upTo: 5) { !playback.isSeeking }
    pump(0.15)
}

extension Playback {
    /// How many tracks' streams stand at the playhead or before it: what the clearing does to
    /// the meter, and what a player reading ahead never leaves.
    var wound: Int {
        let at = Int64(Double(currentTime) * 48000 / Double(SEC)) + 2
        return loudness.allLanes.filter { ($0.stream ?? .max) <= at }.count
    }
    /// How far past the playhead the furthest track has delivered, in seconds.
    var furthest: Double {
        let at = Double(currentTime) / Double(SEC)
        return loudness.allLanes.compactMap(\.stream).map { Double($0) / 48000 - at }.max() ?? 99
    }
}

/// Counts the changes of an item's pitch algorithm: two for each clearing.
final class Clearings {
    private var watch: NSKeyValueObservation?
    private(set) var changes = 0
    var count: Int { changes / 2 }
    init(_ playback: Playback) {
        watch = playback.currentItem!.observe(\.audioTimePitchAlgorithm, options: [.new]) { [weak self] _, _ in
            self?.changes += 1
        }
    }
}

// MARK: - D: which spans, and which builds

do {
    func span(_ speed: Double) -> AudioRetimedSpan {
        AudioRetimedSpan(start: SEC, end: SEC + Ticks(1_000_000 / speed), source: 1_000_000)
    }
    let slow = [0.1, 0.25, 0.5, 0.9, 0.97], near = [0.98, 0.9995, 1.0005, 1.02, 1.1, 4]
    let kept = BuiltComposition.slowedSound(in: (slow + near).map(span), audioTracks: 2)
    let alone = BuiltComposition.slowedSound(in: slow.map(span), audioTracks: 1)
    row("D1", kept == slow.map { SEC..<(SEC + Ticks(1_000_000 / $0)) } && alone.isEmpty,
        "\(kept.count) spans kept of \(slow.count) below ×0.98 and \(near.count) at or above it; one track alone \(alone.count)")
}

if let two = fixture(speed: 0.25, at: 6 * SEC), let one = fixture(speed: 0.25, at: 6 * SEC, beside: false),
    let fast = fixture(speed: 2, at: 6 * SEC), let a = player(two), let b = player(one), let c = player(fast)
{
    let spans = a.built!.slowedSound
    row("D2", spans.count == 1 && spans[0].lowerBound == 6 * SEC && spans[0].count == Int(160 * SEC)
        && b.built!.slowedSound.isEmpty && c.built!.slowedSound.isEmpty,
        "built: ×0.25 beside ×1 \(spans.map { "\(s($0.lowerBound))–\(s($0.upperBound))" }), alone \(b.built!.slowedSound.count), ×2 beside ×1 \(c.built!.slowedSound.count)")
    // MARK: D3: how near
    var wrong: [String] = []
    for (t, rate, wanted) in [(3.9, 1.0, false), (4.1, 1, true), (30, 1, true), (167.9, 1, true), (168.1, 1, false),
        (-1.9, 4, true), (-2.1, 4, false), (0, 4, true), (2.1, 2, true), (1.9, 2, false), (4.1, -1, true), (169.9, -2, true)] as [(Double, Float, Bool)] {
        a.reachedSlowed = false
        a.noteSlowedSound(at: Ticks(t * Double(SEC)), rate: rate)
        if a.reachedSlowed != wanted { wrong.append("\(t) s at ×\(rate)") }
    }
    a.reachedSlowed = false
    row("D3", wrong.isEmpty, "12 places and rates about a slowed clip at 6–166 s, wrong: \(wrong)")
    for p in [a, b, c] { p.shutDown() }
} else { fail(["D2", "D3"], "the fixtures did not build") }

// MARK: - R: the real player

if still {} else if let document = fixture(speed: 0.25, at: 0), let playback = player(document) {
    let own = playback.currentItem!.audioTimePitchAlgorithm
    let clearings = Clearings(playback)
    var notes: [String] = [], good = true, far: [Double] = []
    park(playback, at: SEC)
    playback.loudness.reset(.manual)
    let resets = playback.loudness.reading.resets
    playback.play()
    pump(1.3)
    let from = playback.loudness.reading.fromFrame
    let started = playback.reachedSlowed
    for k in 0..<8 {
        let before = playback.loudness.reading.toFrame ?? 0
        playback.pause()
        let cleared = !playback.reachedSlowed && playback.wound == 2 && clearings.changes == 2 * (k + 1)
            && playback.currentItem!.audioTimePitchAlgorithm == own
        pump([0, 0.05, 0.4, 0.9][k % 4])
        playback.play()
        pump(1.1 + 0.07 * Double(k))
        let r = playback.loudness.reading
        far.append(playback.furthest)
        let right = cleared && playback.reachedSlowed && playback.furthest < 3.5
            && r.resets == resets && r.fromFrame == from && (r.toFrame ?? 0) > before
        good = good && right
        if !right {
            notes.append("pause \(k + 1): cleared \(cleared), \(String(format: "%.2f", playback.furthest)) s ahead, resets +\(r.resets - resets), to \(before) → \(r.toFrame ?? -1)")
        }
    }
    let live = playback.loudness
    row("R1", good && started,
        "×0.25 beside ×1, 8 pauses: the furthest a track had delivered past the playhead \(String(format: "%.2f", far.max() ?? 0)) s (want under 3.5), "
            + "each cleared, its own algorithm back, both streams wound back, no reset; wrong: \(notes)")
    // A pause while paused, and a step, have nothing to clear.
    playback.pause()
    pump(0.3)
    let before = clearings.changes
    for lane in live.allLanes { lane.stream = 100 * 48000 }
    playback.pause()
    playback.stepFrames(1, fps: document.project.snapshot.canvas.fps)
    pump(0.3)
    playback.stepFrames(-1, fps: document.project.snapshot.canvas.fps)
    pump(0.3)
    row("R2", clearings.changes == before && live.allLanes.allSatisfy { $0.stream == 100 * 48000 } && !playback.reachedSlowed,
        "paused, then a pause and two steps: \(clearings.changes - before) changes of the algorithm, \(playback.wound) streams wound back (want 0 and 0)")
    // Played out: the note goes, and nothing is asked of an item at its end.
    let end = CompositionBuilder.ticks(playback.built!.composition.duration)
    park(playback, at: end - 6 * SEC / 5)
    playback.play()
    let ends = clearings.changes
    let ran = pump(upTo: 5) { playback.isPlaying && playback.currentTime > end - SEC }
    let noted = playback.reachedSlowed
    let out = pump(upTo: 5) { !playback.isPlaying }
    pump(0.2)
    row("R6", ran && noted && out && playback.currentTime >= end && !playback.reachedSlowed && clearings.changes == ends,
        "played out at \(s(playback.currentTime)) of \(s(end)) s: noted \(noted) then \(playback.reachedSlowed), \(clearings.changes - ends) changes of the algorithm (want 0)")
    playback.shutDown()
} else { fail(["R1", "R2", "R6"], "the fixture did not build") }

if still {} else if let document = fixture(speed: 0.25, at: 8 * SEC), let playback = player(document) {
    let clearings = Clearings(playback)
    // A play that stops short of the clip's reach resumes at once, from what is held.
    park(playback, at: SEC)
    playback.play()
    pump(1.2)
    playback.pause()
    let near = playback.reachedSlowed
    let at = playback.currentTime
    pump(0.4)
    let pressed = Date()
    playback.play()
    let moved = pump(upTo: 3) { playback.currentTime > at + SEC / 200 }
    let quick = Date().timeIntervalSince(pressed)
    playback.pause()
    row("R3", clearings.changes == 0 && !near && moved && quick < 0.3,
        "a play from 1 s to \(s(at)) s, the slowed clip at 8 s: changes of the algorithm \(clearings.changes) (want 0), the next one moving after \(String(format: "%.0f", quick * 1000)) ms (want under 300)")
    // One that runs into it, then is sent away while playing: the stop still clears.
    park(playback, at: Ticks(5.4 * Double(SEC)))
    playback.play()
    let early = playback.reachedSlowed
    _ = pump(upTo: 4) { playback.currentTime > Ticks(6.3 * Double(SEC)) }
    let late = playback.reachedSlowed
    playback.seek(to: SEC)
    // Until the meter has the sound there.
    let heard = pump(upTo: 5) {
        !playback.isSeeking && (48000..<(4 * 48000)).contains(playback.loudness.reading.toFrame ?? 0)
    }
    let kept = playback.reachedSlowed
    playback.pause()
    row("R4", !early && late && heard && kept && playback.wound == 1 && clearings.changes == 2 && !playback.reachedSlowed,
        "a play from 5.4 s past 6 s: noted at its start \(early) (want false), after 6 s \(late), after a seek away while playing \(kept); the stop made \(clearings.changes) changes of the algorithm and wound \(playback.wound) stream back (want 2 and 1: the slowed clip is all ahead)")
    // A rebuild is a new item, holding nothing.
    playback.reachedSlowed = true
    document.performGroupedEdit("Move", [.addTrack(index: 0)])
    let media = document.project.snapshot.media[0].id
    document.performGroupedEdit("Clip", [.addClip(track: document.project.snapshot.tracks[0].id, media: media, at: 39 * SEC)])
    let item = playback.currentItem
    playback.update(project: document.project, urls: [media: noise], isLive: false)
    let landed = pump(upTo: 20) { playback.currentItem !== item && !playback.isSeeking }
    row("R5", landed && !playback.reachedSlowed, "a structural edit: a new item \(landed), still noted \(playback.reachedSlowed) (want false)")
    playback.shutDown()
} else { fail(["R3", "R4", "R5"], "the fixture did not build") }

// MARK: - M: the meter's restart

/// One 4,096-sample chunk of a tone at timeline frame `at` over `covers`: −20 dBFS, or
/// 60 dB under it when `quiet`.
func lay(_ sink: LevelMeterSink, _ at: Int64, covers: Int = 4096, quiet: Bool = false) {
    var x = (0..<4096).map { Float((quiet ? 0.0001 : 0.1) * sin(2 * Double.pi * 997 * Double(at + Int64($0)) / 48000)) }
    x.withUnsafeMutableBufferPointer { p in
        var pointers: [UnsafeMutablePointer<Float>?] = [p.baseAddress]
        pointers.withUnsafeMutableBufferPointer {
            sink.capture($0, count: 1, frames: 4096, start: at, sampleRate: 48000, covers: covers)
        }
    }
}

/// A ×1 track, five blocks ahead, beside one at `speed`, five of its own ahead, played
/// from 0 to `stop` s and stopped; then the first chunk of each lands at `next` s (the
/// slow track's at `slowNext`), and 4 s follow. `gone`: the ×1 track ends at `stop`,
/// and `again` when it sounds once more.
struct Beside {
    let live = LiveLoudness()
    var slow: LevelMeterTrack
    var plain: LevelMeterTrack
    let covers: Int
    /// Only one track is loud, so a chunk summed twice would read 6 dB up.
    let slowIsLoud: Bool
    var now = 10.0
    var stop: Int64 = 0

    init(_ speed: Double, stop at: Double, gone: Bool = false, again: Double? = nil) {
        covers = Int(4096 / speed)
        slowIsLoud = gone
        slow = LevelMeterTrack(id: 0, ramps: nil, sounding: [0..<(60 * SEC)], sink: LevelMeterSink(), retimed: true)
        plain = LevelMeterTrack(
            id: 1, ramps: nil, sounding: [0..<(gone ? Ticks(at * Double(SEC)) : 60 * SEC)]
                + (again.map { [Ticks($0 * Double(SEC))..<(60 * SEC)] } ?? []), sink: LevelMeterSink())
        stop = Int64(at * 48000)
        run(from: 0, slowFrom: 0, to: stop)
    }

    mutating func run(from: Int64, slowFrom: Int64, to: Int64, rate: Float = 1) {
        var (p, q, t) = (from, slowFrom, from)
        while t < to {
            t += 1600
            now += 1.0 / 30
            while p < t + 5 * 4096, plain.isSounding(at: p * 600_000 / 48000) { lay(plain.sink, p, quiet: slowIsLoud); p += 4096 }
            while q < t + Int64(5 * covers) { lay(slow.sink, q, covers: covers, quiet: !slowIsLoud); q += Int64(covers) }
            live.consume([slow, plain], rate: rate, now: now)
        }
    }

    /// `told`: the stop cleared what the player held, as `Playback` says.
    mutating func pause(told: Bool, at frame: Int64? = nil) {
        live.stop()
        if told { live.restarts(at: (frame ?? stop) * 600_000 / 48000) }
    }
}

do {
    var notes: [String] = [], good = true
    for (speed, gone) in [(0.5, false), (0.25, false), (0.1, false), (0.25, true), (0.1, true)] {
        var rig = Beside(speed, stop: 6, gone: gone)
        let before = rig.live.reading
        rig.pause(told: true)
        rig.run(from: rig.stop, slowFrom: rig.stop + 200, to: rig.stop + 4 * 48000)
        let r = rig.live.reading
        let ok = before.resets == 0 && r.resets == 0 && r.fromFrame == 0 && r.toFrame! > before.toFrame!
            && abs((r.integratedLUFS ?? 9) - (before.integratedLUFS ?? -9)) <= 0.2
            && abs((r.truePeakDBTP ?? 9) - (before.truePeakDBTP ?? -9)) <= 0.2
        good = good && ok
        notes.append("×\(speed)\(gone ? ", the ×1 clip over" : ""): resets \(r.resets), to \(before.toFrame!) → \(r.toFrame!), I \(dB(before.integratedLUFS)) → \(dB(r.integratedLUFS)), TP \(dB(before.truePeakDBTP)) → \(dB(r.truePeakDBTP))")
    }
    row("M1", good, "a stop at 6 s and on from there: " + notes.joined(separator: "; "))
}

do {
    // Not told, the same restart at ×0.1 with nothing beside it is a jump: why the meter is told.
    var untold = Beside(0.1, stop: 6, gone: true)
    untold.pause(told: false)
    untold.run(from: untold.stop, slowFrom: untold.stop, to: untold.stop + 48000)
    var notes = ["not told: resets \(untold.live.reading.resets)"], good = untold.live.reading.resets == 1
    // A seek made while paused is still asked the reset rule: back, and past what was delivered.
    // and to a place the slow track had already delivered, with the ×1 clip going on or over.
    for (speed, to, gone) in [(0.25, 2.0, false), (0.25, 20, false), (0.1, 1, false), (0.1, 30, false), (0.1, 8, false), (0.1, 8, true)] {
        var rig = Beside(speed, stop: 6, gone: gone)
        rig.pause(told: true)
        let at = Int64(to * 48000)
        rig.run(from: at, slowFrom: at, to: at + 2 * 48000)
        let r = rig.live.reading
        good = good && r.resets == 1 && r.lastReset == .jump && r.fromFrame.map { abs($0 - at) <= 8192 } == true
        notes.append("a seek to \(to) s at ×\(speed): resets \(r.resets), from \(r.fromFrame ?? -1) (want 1, \(at))")
    }
    // A second track silent at the playhead, and a seek while paused into its gap: its next
    // clip is heard from its first frame (the −20 dBFS track is the ×1 one here: M reads it).
    var gap = Beside(0.25, stop: 6, gone: true, again: 11)
    gap.pause(told: true)
    gap.live.reset(.manual)
    let asked = gap.live.reading.resets
    gap.run(from: 10 * 48000, slowFrom: 10 * 48000, to: 11 * 48000)
    let lane = gap.live.allLanes[1]
    lay(gap.plain.sink, 11 * 48000)
    gap.now += 0.03
    gap.live.consume([gap.slow, gap.plain], rate: 1, now: gap.now)
    good = good && lane.awaiting == nil && lane.end == 11 * 48000 + 4096 && gap.live.reading.resets - asked <= 1
    notes.append("a seek into the other track's gap: its first block kept \(lane.end == 11 * 48000 + 4096)")
    row("M2", good, notes.joined(separator: "; "))

    // Only a play that was being measured where it stopped goes on.
    var fast = Beside(0.25, stop: 6)
    fast.live.stop()
    fast.live.restarts(at: 6 * SEC)
    fast.run(from: fast.stop, slowFrom: fast.stop, to: 7 * 48000)
    fast.run(from: 7 * 48000 + 5 * 4096, slowFrom: 9 * 48000, to: 20 * 48000, rate: 2)
    fast.pause(told: true, at: 20 * 48000)
    fast.run(from: 20 * 48000, slowFrom: 20 * 48000, to: 22 * 48000)
    let after = fast.live.reading
    good = after.resets == 1 && after.fromFrame == 20 * 48000
    notes = ["on at ×2 to 20 s, a stop, then ×1: resets \(after.resets), from \(after.fromFrame ?? -1) (want 1, 960000)"]
    // A seek asked just before the stop, whose sound the meter never had.
    for to in [1.0, 20] {
        var sought = Beside(0.25, stop: 6)
        let at = Int64(to * 48000)
        sought.pause(told: true, at: at)
        sought.run(from: at, slowFrom: at, to: at + 2 * 48000)
        let r = sought.live.reading
        good = good && r.resets == 1 && r.fromFrame.map { abs($0 - at) <= 8192 } == true
        notes.append("a seek to \(to) s, then the stop: resets \(r.resets), from \(r.fromFrame ?? -1) (want 1, \(at))")
    }
    // Stopped again before any sound came, then a seek back while playing.
    var twice = Beside(0.25, stop: 6)
    twice.pause(told: true)
    twice.pause(told: true)
    twice.run(from: twice.stop, slowFrom: twice.stop, to: 12 * 48000)
    let resumed = twice.live.reading.resets
    twice.run(from: twice.stop + 2400, slowFrom: twice.stop + 2400, to: 9 * 48000)
    let back = twice.live.reading.resets
    good = good && resumed == 0 && back == 1
    notes.append("stopped twice: resets \(resumed) (want 0), then a seek back while playing \(back) (want 1)")
    // A block of the old stream that came as the stop did is not the next play's: 4 s past what
    // the ×1 track had let the sum reach, it would be a jump.
    var held = Beside(0.1, stop: 6)
    held.live.stop()
    lay(held.slow.sink, held.live.allLanes[0].stream!, covers: held.covers, quiet: true)
    held.live.restarts(at: 6 * SEC)
    held.run(from: held.stop, slowFrom: held.stop, to: 9 * 48000)
    good = good && held.live.reading.resets == 0
    notes.append("an old block as the stop came: resets \(held.live.reading.resets) (want 0)")
    // A slowed track that had delivered nothing since a seek back while playing, then a stop at
    // 7 s and a play on: its first block is kept, the clip starting after the playhead or before.
    for begins in [Int64(8), 0] {
        let live = LiveLoudness()
        let slow = LevelMeterTrack(id: 0, ramps: nil, sounding: [(begins * SEC)..<(60 * SEC)], sink: LevelMeterSink(), retimed: true)
        let plain = LevelMeterTrack(id: 1, ramps: nil, sounding: [0..<(60 * SEC)], sink: LevelMeterSink())
        var now = 10.0
        func tick() { now += 1.0 / 30; live.consume([slow, plain], rate: 1, now: now) }
        func ones(_ from: Double, _ to: Double) {
            var p = Int64(from * 48000)
            while p < Int64(to * 48000) { lay(plain.sink, p); p += 4096; tick() }
        }
        lay(slow.sink, 12 * 48000, covers: 16384)
        ones(12, 12.3)
        ones(6, 7.4)
        live.stop()
        live.restarts(at: 7 * SEC)
        let block = max(begins, 7) * 48000
        ones(7, 8)
        lay(slow.sink, block, covers: 16384)
        tick()
        let lane = live.allLanes[0]
        let ok = lane.awaiting == nil && lane.end == block + 16384
        good = good && ok
        notes.append("sought back, a slowed clip \(begins == 0 ? "at" : "after") the playhead: its first block kept \(ok)")
    }
    // A slowed clip that starts 0.2 s after the playhead, four blocks of it held at the stop,
    // beside another or beside nothing: the sum had run on into it, and going on is no reset.
    for alone in [false, true] {
        let live = LiveLoudness()
        let next = LevelMeterTrack(id: 0, ramps: nil, sounding: [(8 * SEC)..<(60 * SEC)], sink: LevelMeterSink(), retimed: true)
        let other = LevelMeterTrack(
            id: 1, ramps: nil, sounding: [0..<(alone ? 7 * SEC : 60 * SEC)], sink: LevelMeterSink(), retimed: true)
        var now = 10.0
        func tick() { now += 1.0 / 30; live.consume([next, other], rate: 1, now: now) }
        func on(_ from: Int64) {
            for i in 0..<5 {
                if !alone || from + Int64(i * 40960) < 7 * 48000 { lay(other.sink, from + Int64(i * 40960), covers: 40960) }
                lay(next.sink, 8 * 48000 + Int64(i * 40960), covers: 40960)
                tick()
            }
        }
        on(6 * 48000)
        live.stop()
        live.restarts(at: 78 * SEC / 10)
        on(78 * 4800)
        good = good && live.reading.resets == 0
        notes.append("a slowed clip 0.2 s after the playhead, \(alone ? "alone" : "beside another"): resets \(live.reading.resets) (want 0)")
    }
    // Played at ×2 from the start, so nothing was measured: a stop and ×1 loses no block.
    var unmeasured = Beside(0.25, stop: 0)
    unmeasured.run(from: 0, slowFrom: 0, to: 6 * 48000, rate: 2)
    unmeasured.pause(told: true, at: 6 * 48000)
    unmeasured.run(from: 6 * 48000, slowFrom: 6 * 48000, to: 6 * 48000 + 1600)
    let whole = unmeasured.live.allLanes.allSatisfy { $0.awaiting == nil && $0.end != nil }
    good = good && whole && unmeasured.live.reading.resets == 0
    notes.append("nothing measured before the stop: both tracks heard at once \(whole)")
    row("M3", good, notes.joined(separator: "; "))
}

finish()
