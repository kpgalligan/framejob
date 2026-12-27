import AVFoundation
import Foundation

// The live loudness meter's probe (road map "audio" AP7, spec §11 AU-70..AU-78),
// compiled as main.swift over app/Sources by audio_ap7_proof.py. Signals are
// written into sinks' rings (`LevelMeterSink.capture`, the tap's own call, and
// `measure`, for the per-track bars) as two or three tracks whose writes lead by
// 0, 2.7 and 13.4 ms, in chunks cycling 1920/512/4096 frames, and consumed by
// `LiveLoudness` at rate 1 after every cycle. Each row prints `ok|FAIL <row> …`.

func say(_ row: String, _ good: Bool, _ detail: String) {
    print("\(good ? "ok  " : "FAIL") \(row) \(detail)")
}

func fmt(_ value: Double?) -> String {
    guard let value else { return "nil" }
    return value.isFinite ? String(format: "%.4f", value) : "\(value)"
}

func near(_ value: Double?, _ wanted: Double, _ tolerance: Double) -> Bool {
    guard let value, value.isFinite else { return false }
    return abs(value - wanted) <= tolerance
}

func ramps(_ json: String) -> [PlanRamp] {
    // swiftlint:disable:next force_try
    try! JSONDecoder().decode([PlanRamp].self, from: Data(json.utf8))
}

/// A signal: (left, right) at a frame; mono uses left.
typealias Signal = (Int64) -> (Float, Float)

func sine(_ hz: Double, amplitude: Double, rate: Int, phase: Double = 0) -> Signal {
    { f in
        let x = Float(amplitude * sin(2 * Double.pi * hz * Double(f) / Double(rate) + phase))
        return (x, x)
    }
}

func dbfs(_ db: Double) -> Double { pow(10, db / 20) }

/// Tech 3341's stepped stereo 1 kHz tones: (seconds, dBFS) in order.
func steps(_ parts: [(Double, Double)], rate: Int) -> (Signal, Int64) {
    var bounds: [(Int64, Double)] = []
    var at: Int64 = 0
    for (seconds, db) in parts {
        at += Int64((seconds * Double(rate)).rounded())
        bounds.append((at, dbfs(db)))
    }
    let signal: Signal = { f in
        let amplitude = bounds.first { f < $0.0 }?.1 ?? 0
        let x = Float(amplitude * sin(2 * Double.pi * 1000 * Double(f) / Double(rate)))
        return (x, x)
    }
    return (signal, at)
}

/// One probe track: its sink and meter, its signal, where it writes, how far.
final class ProbeTrack {
    var sink = LevelMeterSink()
    let ramps: [PlanRamp]?
    let sounding: [Range<Ticks>]
    let signal: Signal
    let channels: Int
    let lead: Int64
    /// The frames its tap delivers (nil: every frame).
    let delivers: [Range<Int64>]?
    var cursor: Int64 = 0
    var stalledAt: Int64?
    let rate: Int

    init(_ signal: @escaping Signal, channels: Int = 2, lead: Int64 = 0, ramps: [PlanRamp]? = nil,
         sounding: [Range<Int64>], delivers: [Range<Int64>]? = nil, rate: Int) {
        self.signal = signal
        self.channels = channels
        self.lead = lead
        self.ramps = ramps
        self.rate = rate
        self.sounding = sounding.map {
            ($0.lowerBound * ReelTime.perSecond / Int64(rate))..<($0.upperBound * ReelTime.perSecond / Int64(rate))
        }
        self.delivers = delivers
    }

    var meter: LevelMeterTrack { LevelMeterTrack(id: 0, ramps: ramps, sounding: sounding, sink: sink) }

    func sample(_ f: Int64) -> (Float, Float) {
        if let delivers, !delivers.contains(where: { $0.contains(f) }) { return (0, 0) }
        return signal(f)
    }

    /// Writes [cursor, to) as the tap would: one chunk, split where it delivers nothing.
    func write(to end: Int64) {
        let to = stalledAt.map { min($0, end) } ?? end
        guard to > cursor else { return }
        var runs: [Range<Int64>] = [cursor..<to]
        if let delivers {
            runs = delivers.compactMap { r in
                let lo = max(r.lowerBound, cursor), hi = min(r.upperBound, to)
                return lo < hi ? lo..<hi : nil
            }
        }
        for run in runs { put(run) }
        cursor = to
    }

    func put(_ run: Range<Int64>) {
        let n = Int(run.count)
        let l = UnsafeMutablePointer<Float>.allocate(capacity: n)
        let r = UnsafeMutablePointer<Float>.allocate(capacity: n)
        defer { l.deallocate(); r.deallocate() }
        for i in 0..<n {
            let (a, b) = signal(run.lowerBound + Int64(i))
            l[i] = a
            r[i] = b
        }
        var pointers: [UnsafeMutablePointer<Float>?] = channels == 2 ? [l, r] : [l]
        pointers.withUnsafeMutableBufferPointer { p in
            sink.measure(p, count: channels, frames: n)
            sink.capture(p, count: channels, frames: n, start: run.lowerBound, sampleRate: rate)
        }
    }
}

/// The tracks, the meter, and a clock.
final class Rig {
    let rate: Int
    var tracks: [ProbeTrack]
    let live = LiveLoudness()
    var t: Int64 = 0
    var cycle = 0
    var now: TimeInterval = 100
    var playRate: Float = 1
    var readings = 0

    init(rate: Int, _ tracks: [ProbeTrack]) {
        self.rate = rate
        self.tracks = tracks
        live.onReading = { [weak self] _ in self?.readings += 1 }
    }

    var meters: [LevelMeterTrack] { tracks.map(\.meter) }

    /// Writes cycle by cycle up to `end`, consuming after each (unless `consume` is false).
    func run(to end: Int64, consume: Bool = true, each: ((LiveLoudness) -> Void)? = nil) {
        while t < end {
            let size = Int64([1920, 512, 4096][cycle % 3])
            cycle += 1
            t = min(t + size, end)
            for track in tracks { track.write(to: min(t + track.lead, end)) }
            now += Double(size) / Double(rate)
            if consume {
                live.consume(meters, rate: playRate, now: now)
                each?(live)
            }
        }
        // A leading track stops at `end` too, so the last consume sees all of it.
        if consume { live.consume(meters, rate: playRate, now: now); each?(live) }
    }

    /// Writes continue from `frame` (a seek, a restart).
    func moveTo(_ frame: Int64, newSinks: Bool = false) {
        t = frame
        for track in tracks {
            track.cursor = frame
            if newSinks { track.sink = LevelMeterSink() }
        }
    }

    func seconds(_ s: Double) -> Int64 { Int64((s * Double(rate)).rounded()) }
}

/// A fresh meter fed Σ env·x over [from, to), silence where a track delivers nothing.
func reference(_ tracks: [ProbeTrack], rate: Int, from: Int64, to: Int64) -> LoudnessMeter {
    let meter = LoudnessMeter(sampleRate: Double(rate), channelCount: 2)!
    var f = from
    while f < to {
        let n = Int(min(1013, to - f))
        var buffer = [Float](repeating: 0, count: n * 2)
        for i in 0..<n {
            let frame = f + Int64(i)
            for track in tracks {
                let g = Float(MediaPeaks.envelope(track.ramps, at: frame * ReelTime.perSecond / Int64(rate)))
                let (a, b) = track.sample(frame)
                buffer[2 * i] += a * g
                buffer[2 * i + 1] += (track.channels == 2 ? b : a) * g
            }
        }
        buffer.withUnsafeBufferPointer { meter.feed($0.baseAddress!, frames: n) }
        f += Int64(n)
    }
    return meter
}

let leads: [Int64] = [0, 130, 643]  // 0, 2.7 and 13.4 ms at 48 kHz

/// A signal split over three tracks at 0.5, 0.3 and 0.2, unity envelopes.
func split(_ signal: @escaping Signal, frames: Int64, rate: Int) -> Rig {
    let weights: [Float] = [0.5, 0.3, 0.2]
    let tracks = weights.enumerated().map { index, w in
        ProbeTrack({ f in let (a, b) = signal(f); return (a * w, b * w) },
                   lead: leads[index] * Int64(rate) / 48000, sounding: [0..<frames], rate: rate)
    }
    return Rig(rate: rate, tracks)
}

// MARK: - T1–T7: EBU Tech 3341

func steady(_ row: String, _ db: Double, rate: Int = 48000) -> Double? {
    let (signal, frames) = steps([(20, db)], rate: rate)
    let rig = split(signal, frames: frames, rate: rate)
    rig.run(to: frames)
    let r = rig.live.reading
    let wanted = db
    say(row, near(r.momentaryLUFS, wanted, 0.1) && near(r.shortTermLUFS, wanted, 0.1)
        && near(r.integratedLUFS, wanted, 0.1),
        "\(rate) Hz: M \(fmt(r.momentaryLUFS)) S \(fmt(r.shortTermLUFS)) I \(fmt(r.integratedLUFS)) (want \(wanted) ±0.1)")
    return r.integratedLUFS
}

func gated(_ row: String, _ parts: [(Double, Double)]) {
    let (signal, frames) = steps(parts, rate: 48000)
    let rig = split(signal, frames: frames, rate: 48000)
    rig.run(to: frames)
    let i = rig.live.reading.integratedLUFS
    say(row, near(i, -23, 0.1), "I \(fmt(i)) (want -23.0 ±0.1)")
}

func windowed(_ row: String, _ parts: [(Double, Double)], repeats: Int, from start: Double,
              short: Bool) {
    let (signal, frames) = steps(Array(Array(repeating: parts, count: repeats).joined()), rate: 48000)
    let rig = split(signal, frames: frames, rate: 48000)
    var worst = 0.0
    var reads = 0
    var lastHop: Int64 = -1
    rig.run(to: frames) { live in
        let r = live.reading
        guard let to = r.toFrame, let from = r.fromFrame else { return }
        let hop = (to - from) / 4800
        guard Double(to - from) >= start * 48000, hop != lastHop else { return }
        lastHop = hop
        let value = short ? r.shortTermLUFS : r.momentaryLUFS
        reads += 1
        worst = max(worst, value.map { abs($0 + 23) } ?? .infinity)
    }
    say(row, reads > 0 && worst <= 0.1,
        "\(short ? "S" : "M") at \(reads) 100 ms reads from \(start) s: worst |Δ| \(String(format: "%.4f", worst)) LU (≤ 0.1)")
}

let i48 = steady("T1", -23)
_ = steady("T2", -33)
gated("T3", [(10, -36), (60, -23), (10, -36)])
gated("T4", [(10, -72), (10, -36), (60, -23), (10, -36), (10, -72)])
gated("T5", [(20, -26), (20.1, -20), (20, -26)])
windowed("T6", [(1.34, -20), (1.66, -30)], repeats: 5, from: 3, short: true)
windowed("T7", [(0.18, -20), (0.22, -30)], repeats: 25, from: 0.4, short: false)

// MARK: - T8, T9: true peak

func truePeak(_ row: String, rate: Int, divisor: Double, degrees: Double, amplitude: Double,
              wanted: Double) {
    let frames = Int64(rate)
    let tone = sine(Double(rate) / divisor, amplitude: amplitude, rate: rate,
                    phase: degrees * Double.pi / 180)
    // A 20 ms raised-cosine fade-in: a sine switched on from silence rings
    // the interpolator past its own peak, which is the onset's, not the tone's.
    let fade = Int64(rate / 50)
    let signal: Signal = { f in
        let (a, b) = tone(f)
        guard f < fade else { return (a, b) }
        let g = Float(0.5 - 0.5 * cos(Double.pi * Double(f) / Double(fade)))
        return (a * g, b * g)
    }
    let rig = split(signal, frames: frames, rate: rate)
    rig.run(to: frames)
    let tp = rig.live.reading.truePeakDBTP
    let good = tp.map { $0 <= wanted + 0.2 && $0 >= wanted - 0.4 } ?? false
    let text = "\(rate) Hz fs/\(Int(divisor)) at \(degrees)°: TP \(fmt(tp)) dBTP (want \(String(format: "%.2f", wanted)) +0.2/-0.4)"
    if row.isEmpty { print("info \(text)") } else { say(row, good, text) }
}

// Tech 3341 cases 15–18 pair the frequencies and the phases; the rest of the
// grid is printed, not scored (the Annex 2 filter's own ripple near fs/4).
let tech3341: Set<String> = ["4.0/0.0", "4.0/45.0", "6.0/60.0", "8.0/67.5"]
for divisor in [4.0, 6.0, 8.0] {
    for degrees in [0.0, 45.0, 60.0, 67.5] {
        truePeak(tech3341.contains("\(divisor)/\(degrees)") ? "T8" : "", rate: 48000,
                 divisor: divisor, degrees: degrees, amplitude: 0.5, wanted: 20 * log10(0.5))
    }
}
// fs/4 at 45°: every sample at ±1.0 (0 dBFS), the peak between them at √2.
truePeak("T8", rate: 48000, divisor: 4, degrees: 45, amplitude: 2.0.squareRoot(),
         wanted: 20 * log10(2.0.squareRoot()))

let i44 = steady("T9", -23, rate: 44100)
say("T9", near(i44, i48 ?? .nan, 0.02),
    "44.1 kHz I \(fmt(i44)) against 48 kHz I \(fmt(i48)) (≤ 0.02 LU)")
truePeak("T9", rate: 44100, divisor: 4, degrees: 45, amplitude: 0.5, wanted: 20 * log10(0.5))

// MARK: - T10: the mix against Σ env·x

do {
    let rate = 48000
    let frames = Int64(10 * rate)
    let tone: Signal = { f in
        (Float(0.4 * sin(2 * Double.pi * 440 * Double(f) / 48000)),
         Float(0.4 * sin(2 * Double.pi * 554 * Double(f) / 48000)))
    }
    var noise: [Float] = []
    var seed: UInt32 = 12345
    for _ in 0..<frames {
        seed = seed &* 1_664_525 &+ 1_013_904_223
        noise.append((Float(seed >> 8) / Float(1 << 24) - 0.5) * 0.6)
    }
    let tracks = [
        ProbeTrack(tone, lead: leads[0],
                   ramps: ramps(#"[{"start":0,"duration":0,"from":0.5,"to":0.5}]"#),
                   sounding: [0..<frames], rate: rate),
        ProbeTrack({ f in (noise[Int(f)], noise[Int(f)]) }, channels: 1, lead: leads[1],
                   ramps: ramps(#"[{"start":0,"duration":6000000,"from":1,"to":0.25}]"#),
                   sounding: [0..<frames], rate: rate),
        ProbeTrack(tone, lead: leads[2],
                   ramps: ramps(#"[{"start":0,"duration":3000000,"from":0,"to":0},{"start":3000000,"duration":600000,"from":0,"to":0.7}]"#),
                   sounding: [0..<frames], rate: rate),
    ]
    let rig = Rig(rate: rate, tracks)
    rig.run(to: frames)
    let r = rig.live.reading
    let ref = reference(tracks, rate: rate, from: r.fromFrame ?? 0, to: r.toFrame ?? 0)
    let report = ref.finish()
    let dI = abs((r.integratedLUFS ?? .nan) - (report.integratedLUFS ?? .nan))
    let dM = abs((r.momentaryLUFS ?? .nan) - (ref.momentaryLUFS ?? .nan))
    let dS = abs((r.shortTermLUFS ?? .nan) - (ref.shortTermLUFS ?? .nan))
    say("T10", r.fromFrame == 0 && r.toFrame == frames && dI <= 0.01 && dM <= 0.01 && dS <= 0.01,
        "frames [\(r.fromFrame ?? -1), \(r.toFrame ?? -1)) of \(frames); I \(fmt(r.integratedLUFS)) vs \(fmt(report.integratedLUFS)), "
            + "|ΔI| \(fmt(dI)) |ΔM| \(fmt(dM)) |ΔS| \(fmt(dS)) LU (≤ 0.01)")
}

// MARK: - T11: continuity

func steadyPair(rate: Int, seconds: Double = 60) -> [ProbeTrack] {
    let frames = Int64(seconds * Double(rate))
    return [
        ProbeTrack(sine(997, amplitude: 0.1, rate: rate), lead: leads[0], sounding: [0..<frames], rate: rate),
        ProbeTrack(sine(311, amplitude: 0.08, rate: rate), lead: leads[2], sounding: [0..<frames], rate: rate),
    ]
}

do {
    let rate = 48000
    let tracks = steadyPair(rate: rate)
    let rig = Rig(rate: rate, tracks)
    rig.run(to: rig.seconds(3))
    let before = rig.live.reading
    // A seek 0.5 s ahead of where the writes are.
    rig.moveTo(rig.t + rig.seconds(0.5))
    rig.run(to: rig.t + rig.seconds(2))
    let jumped = rig.live.reading
    say("T11", jumped.resets == before.resets + 1 && jumped.lastReset == .jump
        && jumped.fromFrame.map { $0 >= rig.seconds(3.5) - 700 } == true,
        "a +0.5 s seek: resets \(before.resets) → \(jumped.resets), last \(jumped.lastReset?.rawValue ?? "nil"), from \(jumped.fromFrame ?? -1)")
    // An edit's rebuild: new sinks, the restore landing 0.3 s behind.
    rig.moveTo((rig.live.reading.toFrame ?? 0) - rig.seconds(0.3), newSinks: true)
    rig.run(to: rig.t + rig.seconds(2))
    // A pause, then continue from 0.2 s behind the frame reached.
    rig.live.stop()
    rig.moveTo((rig.live.reading.toFrame ?? 0) - rig.seconds(0.2))
    rig.run(to: rig.t + rig.seconds(2))
    let r = rig.live.reading
    let span = (r.toFrame ?? 0) - (r.fromFrame ?? 0)
    let ref = reference(tracks, rate: rate, from: r.fromFrame ?? 0, to: r.toFrame ?? 0).finish()
    let dI = abs((r.integratedLUFS ?? .nan) - (ref.integratedLUFS ?? .nan))
    say("T11", r.resets == jumped.resets && rig.live.fedFrames == span && dI <= 0.01,
        "a rebuild 0.3 s behind and a pause 0.2 s behind: resets \(r.resets) (want \(jumped.resets)), "
            + "frames fed \(rig.live.fedFrames) of [\(r.fromFrame ?? -1), \(r.toFrame ?? -1)) = \(span), |ΔI| \(fmt(dI)) (≤ 0.01)")

    // A seek as the player delivers it (measured, AP7): each track hands over
    // a buffer of the old position first, and one track a second one in the
    // drain after another has already moved.
    let p = rig.t + rig.seconds(2)
    for track in rig.tracks { track.put(track.cursor..<(track.cursor + 4096)) }
    rig.tracks[0].put(p..<(p + 4096))
    rig.live.consume(rig.meters, rate: 1, now: rig.now + 0.03)
    let old = rig.tracks[1].cursor + 4096
    rig.tracks[1].put(old..<(old + 4096))
    rig.tracks[1].put(p..<(p + 4096))
    rig.now += 0.06
    rig.live.consume(rig.meters, rate: 1, now: rig.now)
    rig.moveTo(p + 4096)
    rig.run(to: rig.t + rig.seconds(2))
    let s = rig.live.reading
    let sSpan = (s.toFrame ?? 0) - (s.fromFrame ?? 0)
    let sRef = reference(tracks, rate: rate, from: s.fromFrame ?? 0, to: s.toFrame ?? 0).finish()
    let sI = abs((s.integratedLUFS ?? .nan) - (sRef.integratedLUFS ?? .nan))
    say("T11", s.resets == r.resets + 1 && s.lastReset == .jump && s.fromFrame == p
        && rig.live.fedFrames == sSpan && sI <= 0.01,
        "a seek with a stale buffer per track first: resets \(r.resets) → \(s.resets) (want +1), from \(s.fromFrame ?? -1) (want \(p)), "
            + "fed \(rig.live.fedFrames) of \(sSpan), |ΔI| \(fmt(sI))")
}

// MARK: - T12: a stalled track and a track past its last span

do {
    let rate = 48000
    let tracks = steadyPair(rate: rate, seconds: 10)
    tracks[1].stalledAt = 96000
    let rig = Rig(rate: rate, tracks)
    rig.run(to: rig.seconds(2.3))
    let held = rig.live.reading.toFrame
    rig.run(to: rig.seconds(5))
    let freed = rig.live.reading.toFrame
    say("T12", held == 96000 && freed == rig.seconds(5),
        "track 2 stalls at 2.0 s: the sum at \(held ?? -1) with track 1 at 2.3 s (want 96000), at \(freed ?? -1) with it at 5 s (want 240000)")

    let past = [
        ProbeTrack(sine(997, amplitude: 0.1, rate: rate), sounding: [0..<480000], rate: rate),
        ProbeTrack(sine(311, amplitude: 0.08, rate: rate), lead: leads[2], sounding: [0..<96000],
                   delivers: [0..<96000], rate: rate),
    ]
    let rig2 = Rig(rate: rate, past)
    rig2.run(to: rig2.seconds(2.3))
    let at = rig2.live.reading.toFrame
    say("T12", at == rig2.seconds(2.3) && rig2.live.reading.resets == 0,
        "track 2's last span ends at 2.0 s: the sum at \(at ?? -1) with track 1 at 2.3 s (want 110400), resets \(rig2.live.reading.resets)")
}

// MARK: - T13: overrun

do {
    let rate = 48000
    let rig = Rig(rate: rate, steadyPair(rate: rate))
    rig.run(to: rig.seconds(1))
    rig.run(to: rig.seconds(4), consume: false)  // 3 s unread: more than the ring holds
    rig.run(to: rig.seconds(6))
    let r = rig.live.reading
    say("T13", r.resets == 1 && r.lastReset == .overrun && r.toFrame == rig.seconds(6),
        "3 s unread: resets \(r.resets), last \(r.lastReset?.rawValue ?? "nil"), measuring on to \(r.toFrame ?? -1)")
}

// MARK: - T14: rate, then stop

do {
    let rate = 48000
    let rig = Rig(rate: rate, steadyPair(rate: rate))
    rig.run(to: rig.seconds(4))
    let one = rig.live.reading
    rig.playRate = 2
    rig.run(to: rig.seconds(5))
    let two = rig.live.reading
    say("T14", two.momentaryLUFS == nil && two.shortTermLUFS == nil && !two.measuring
        && two.integratedLUFS == one.integratedLUFS && two.truePeakDBTP == one.truePeakDBTP
        && two.toFrame == one.toFrame && two.offSpeed,
        "×2: M \(fmt(two.momentaryLUFS)) S \(fmt(two.shortTermLUFS)) I \(fmt(two.integratedLUFS)) (held \(fmt(one.integratedLUFS))) "
            + "TP \(fmt(two.truePeakDBTP)) measuring \(two.measuring), to \(two.toFrame ?? -1) (held \(one.toFrame ?? -1))")
    rig.run(to: rig.seconds(5.2), consume: false)
    let fired = rig.readings
    rig.live.stop()
    let stopped = rig.live.reading
    let empty = rig.tracks.allSatisfy { $0.sink.ring.drain().chunks.isEmpty }
    say("T14", stopped.momentaryLUFS == one.momentaryLUFS && stopped.shortTermLUFS == one.shortTermLUFS
        && stopped.integratedLUFS == one.integratedLUFS && stopped.truePeakDBTP == one.truePeakDBTP
        && !stopped.measuring && rig.readings == fired + 1 && empty && rig.live.bars == nil,
        "stop: M \(fmt(stopped.momentaryLUFS)) S \(fmt(stopped.shortTermLUFS)) held, measuring \(stopped.measuring), "
            + "onReading \(rig.readings - fired) time(s), rings empty \(empty)")
    rig.playRate = 1
    rig.moveTo(stopped.toFrame ?? 0)
    rig.run(to: rig.t + rig.seconds(2))
    let resumed = rig.live.reading
    let span = (resumed.toFrame ?? 0) - (resumed.fromFrame ?? 0)
    say("T14", resumed.resets == 0 && resumed.fromFrame == one.fromFrame && rig.live.fedFrames == span
        && resumed.measuring,
        "resume at ×1 from \(stopped.toFrame ?? -1): resets \(resumed.resets), from \(resumed.fromFrame ?? -1), fed \(rig.live.fedFrames) of \(span)")
}

// MARK: - T15: the bars

do {
    let rate = 48000
    let frames = Int64(rate)
    let tone = sine(1000, amplitude: 0.5, rate: rate)
    for (name, inverse) in [("correlated", false), ("inverse", true)] {
        let second: Signal = inverse ? { f in let (a, b) = tone(f); return (-a, -b) } : tone
        let tracks = [
            ProbeTrack(tone, sounding: [0..<frames * 2], rate: rate),
            ProbeTrack(second, sounding: [0..<frames * 2], rate: rate),
        ]
        let rig = Rig(rate: rate, tracks)
        rig.run(to: frames)
        let bars = rig.live.bars
        let perTrack = LevelMeterTrack.mix(rig.meters, at: 0)
        let wanted: Float = inverse ? 0 : 1
        say("T15", bars.map { abs($0.peakLeft - wanted) <= 0.01 && abs($0.peakRight - wanted) <= 0.01 } == true
            && abs(perTrack.peakLeft - 1) <= 0.01,
            "\(name): the mix's peak \(bars.map { String(format: "%.4f", $0.peakLeft) } ?? "nil") (want \(wanted)), "
                + "the per-track sum's \(String(format: "%.4f", perTrack.peakLeft))")
    }
}

// MARK: - T16: gaps between clips

do {
    let rate = 48000
    let end: Int64 = 240000
    func gap(_ row: String, _ name: String, seconds: Double, twoTracks: Bool) {
        let resume = 96000 + Int64(seconds * Double(rate))
        let clips: [Range<Int64>] = [0..<96000, resume..<end]
        var tracks = [ProbeTrack(sine(997, amplitude: 0.1, rate: rate), sounding: clips, delivers: clips, rate: rate)]
        if twoTracks {
            tracks.append(ProbeTrack(sine(311, amplitude: 0.08, rate: rate), lead: leads[2],
                                     sounding: [0..<end], rate: rate))
        }
        let rig = Rig(rate: rate, tracks)
        rig.run(to: end)
        let r = rig.live.reading
        let span = (r.toFrame ?? 0) - (r.fromFrame ?? 0)
        let ref = reference(tracks, rate: rate, from: r.fromFrame ?? 0, to: r.toFrame ?? 0).finish()
        let dI = abs((r.integratedLUFS ?? .nan) - (ref.integratedLUFS ?? .nan))
        say(row, r.resets == 0 && r.fromFrame == 0 && r.toFrame == end && rig.live.fedFrames == span && dI <= 0.01,
            "\(name): resets \(r.resets), frames [\(r.fromFrame ?? -1), \(r.toFrame ?? -1)), fed \(rig.live.fedFrames), "
                + "I \(fmt(r.integratedLUFS)) vs \(fmt(ref.integratedLUFS)) |ΔI| \(fmt(dI)) (≤ 0.01)")
    }
    gap("T16", "a 0.3 s gap on one track", seconds: 0.3, twoTracks: false)
    gap("T16", "a 1 s gap on one track", seconds: 1, twoTracks: false)
    gap("T16", "a 0.3 s gap on one of two tracks", seconds: 0.3, twoTracks: true)
    gap("T16", "a 1 s gap on one of two tracks", seconds: 1, twoTracks: true)
}

// MARK: - T17: the tap and the player's filler (AU-161)

do {
    let sink = LevelMeterSink()
    let context = AudioTapContext(track: .inert, isolation: nil, meter: sink)
    context.prepare(
        channelCount: 2, sampleRate: 48000, maxFrames: 4096,
        formatFlags: AudioFormatFlags(kAudioFormatFlagIsFloat | kAudioFormatFlagIsNonInterleaved),
        bitsPerChannel: 32)
    let list = AudioBufferList.allocate(maximumBuffers: 2)
    let l = UnsafeMutablePointer<Float>.allocate(capacity: 4096)
    let r = UnsafeMutablePointer<Float>.allocate(capacity: 4096)
    defer { l.deallocate(); r.deallocate(); free(list.unsafeMutablePointer) }
    /// One 4096-frame buffer of 0.5 / −0.25 through the tap.
    func through(_ time: CMTime, sourced: Bool) {
        for i in 0..<4096 {
            l[i] = 0.5
            r[i] = -0.25
        }
        list[0] = AudioBuffer(mNumberChannels: 1, mDataByteSize: 4096 * 4, mData: l)
        list[1] = AudioBuffer(mNumberChannels: 1, mDataByteSize: 4096 * 4, mData: r)
        context.process(
            list.unsafeMutablePointer, frames: 4096, time: time, startOfStream: false,
            sourced: sourced)
    }
    // The filler carries samples here, which the player's never does: a mark
    // must hold none of them whatever they are.
    through(CMTime(value: 960000, timescale: 48000), sourced: false)
    let filler = sink.ring.drain()
    let mark = filler.chunks.first
    say("T17", filler.chunks.count == 1 && !filler.overran && mark?.start == 960000 && mark?.frames == 0
        && mark?.filler == 4096 && mark?.left.isEmpty == true && mark?.right.isEmpty == true
        && mark?.sampleRate == 48000 && mark?.streamEnd == 964096,
        "a buffer with no duration at 960000: \(filler.chunks.count) chunk(s), start \(mark?.start ?? -1), frames \(mark?.frames ?? -1), "
            + "length \(mark?.filler ?? -1), samples \(mark?.left.count ?? -1), overran \(filler.overran) (want 1, 960000, 0, 4096, 0, false)")
    through(CMTime(value: 963072, timescale: 48000), sourced: true)
    let audio = sink.ring.drain()
    let chunk = audio.chunks.first
    say("T17", audio.chunks.count == 1 && !audio.overran && chunk?.start == 963072 && chunk?.frames == 4096
        && chunk?.filler == 0 && chunk?.channels == 2 && chunk?.left.allSatisfy { $0 == 0.5 } == true
        && chunk?.right.allSatisfy { $0 == -0.25 } == true,
        "a sourced buffer at 963072: \(audio.chunks.count) chunk(s), start \(chunk?.start ?? -1), frames \(chunk?.frames ?? -1), "
            + "length \(chunk?.filler ?? -1), left \(chunk?.left.first ?? .nan), right \(chunk?.right.first ?? .nan)")
    through(CMTime.invalid, sourced: false)
    through(CMTime.invalid, sourced: true)
    let untimed = sink.ring.drain().chunks.count
    say("T17", untimed == 0, "a buffer with no time, filler or not: \(untimed) chunk(s) (want 0)")
    // A pause's fillers (measured: twelve a second for five seconds) cost no
    // frames, so sixty-three of them and then audio overrun nothing.
    for _ in 0..<63 { through(CMTime(value: 967168, timescale: 48000), sourced: false) }
    through(CMTime(value: 970240, timescale: 48000), sourced: true)
    let after = sink.ring.drain()
    let held = after.chunks.filter { $0.frames == 0 && $0.start == 967168 }.count
    say("T17", held == 63 && !after.overran && after.chunks.last?.frames == 4096,
        "63 fillers at one frame, then audio: \(held) marks, overran \(after.overran), the audio's frames \(after.chunks.last?.frames ?? -1)")
}

// MARK: - T18: marks in the sum (AU-161)

/// `steadyPair`'s signals with each track delivering only `delivers`: the
/// reference for a play whose tracks did not start on one frame.
func steadyReference(_ delivers: [[Range<Int64>]], rate: Int, from: Int64, to: Int64) -> LoudnessReport {
    let tracks = [
        ProbeTrack(sine(997, amplitude: 0.1, rate: rate), sounding: [0..<Int64(60 * rate)],
                   delivers: delivers[0], rate: rate),
        ProbeTrack(sine(311, amplitude: 0.08, rate: rate), sounding: [0..<Int64(60 * rate)],
                   delivers: delivers[1], rate: rate),
    ]
    return reference(tracks, rate: rate, from: from, to: to).finish()
}

do {
    let rate = 48000
    let far = Int64(60 * rate)
    func marks(_ track: ProbeTrack, at frame: Int64, _ count: Int = 1) {
        for _ in 0..<count { track.sink.mark(start: frame, frames: 4096, sampleRate: rate) }
    }
    func tick(_ rig: Rig) {
        rig.now += 0.03
        rig.live.consume(rig.meters, rate: rig.playRate, now: rig.now)
    }
    /// Audio goes on from `a` on track 1 and `b` on track 2, for `seconds`.
    func resume(_ rig: Rig, _ a: Int64, _ b: Int64, seconds: Double = 2) {
        rig.t = min(a, b)
        rig.tracks[0].cursor = a
        rig.tracks[1].cursor = b
        rig.run(to: max(a, b) + rig.seconds(seconds))
    }

    // (a) A seek as the player delivers it (measured, #405): each track's
    // fillers of the old position, track 1's at the new one, and in a later
    // tick track 2's stale filler, its own at the new position and track 1's
    // first audio; the audio 3072 and 4096 frames past the seek's frame.
    do {
        let rig = Rig(rate: rate, steadyPair(rate: rate))
        rig.run(to: rig.seconds(3))
        let before = rig.live.reading
        let old = rig.t
        let p = old + rig.seconds(2)
        marks(rig.tracks[0], at: old)
        marks(rig.tracks[1], at: old, 2)
        marks(rig.tracks[0], at: p, 2)
        tick(rig)
        let jumped = rig.live.reading
        marks(rig.tracks[1], at: old)
        marks(rig.tracks[1], at: p)
        rig.tracks[0].put((p + 3072)..<(p + 7168))
        tick(rig)
        resume(rig, p + 7168, p + 4096)
        let r = rig.live.reading
        let span = (r.toFrame ?? 0) - (r.fromFrame ?? 0)
        let ref = steadyReference([[0..<far], [(p + 4096)..<far]], rate: rate,
                                  from: r.fromFrame ?? 0, to: r.toFrame ?? 0)
        let dI = abs((r.integratedLUFS ?? .nan) - (ref.integratedLUFS ?? .nan))
        say("T18", jumped.resets == before.resets + 1 && r.resets == before.resets + 1 && r.lastReset == .jump
            && r.fromFrame == p + 3072 && rig.live.fedFrames == span && span >= rig.seconds(1.9) && dI <= 0.01,
            "a seek with fillers: resets \(before.resets) → \(jumped.resets) → \(r.resets) (want +1 once, \(r.lastReset?.rawValue ?? "nil")), "
                + "from \(r.fromFrame ?? -1) (want \(p + 3072), the first audio), fed \(rig.live.fedFrames) of \(span), |ΔI| \(fmt(dI)) (≤ 0.01)")
    }

    /// Three seconds, one more buffer per track the sum never reaches, a stop.
    func paused() -> (rig: Rig, reached: Int64, stream: Int64, reading: LiveLoudnessReading) {
        let rig = Rig(rate: rate, steadyPair(rate: rate))
        rig.run(to: rig.seconds(3))
        for track in rig.tracks {
            track.put(track.cursor..<(track.cursor + 4096))
            track.cursor += 4096
        }
        rig.live.stop()
        return (rig, rig.live.reading.toFrame ?? -1, rig.tracks[0].cursor, rig.live.reading)
    }
    func continued(_ name: String, _ rig: Rig, _ before: LiveLoudnessReading, reached: Int64,
                   _ a: Int64, _ b: Int64) {
        resume(rig, a, b)
        let r = rig.live.reading
        let span = (r.toFrame ?? 0) - (r.fromFrame ?? 0)
        let ref = steadyReference([[0..<reached, a..<far], [0..<reached, b..<far]], rate: rate,
                                  from: r.fromFrame ?? 0, to: r.toFrame ?? 0)
        let dI = abs((r.integratedLUFS ?? .nan) - (ref.integratedLUFS ?? .nan))
        say("T18", r.resets == before.resets && r.fromFrame == before.fromFrame && rig.live.fedFrames == span
            && (r.toFrame ?? 0) >= max(a, b) + rig.seconds(1.9) && dI <= 0.01,
            "\(name): resets \(before.resets) → \(r.resets) (want no reset), from \(r.fromFrame ?? -1) (kept \(before.fromFrame ?? -1)), "
                + "the sum at \(reached), audio again at \(a) and \(b), fed \(rig.live.fedFrames) of \(span), |ΔI| \(fmt(dI)) (≤ 0.01)")
    }

    // (b) Pause and continue (measured): three fillers at each stream's end,
    // then audio 3072 and 7167 frames past it.
    do {
        let (rig, reached, stream, before) = paused()
        for track in rig.tracks { marks(track, at: stream, 3) }
        continued("pause and continue", rig, before, reached: reached, stream + 3072, stream + 7167)
    }
    // (c) A pause of six seconds (measured): sixty-three fillers a track that
    // a second stop drains before the audio comes, 3072 and 2560 frames on.
    do {
        let (rig, reached, stream, before) = paused()
        for track in rig.tracks { marks(track, at: stream, 63) }
        rig.live.stop()
        continued("a long pause, its fillers drained by a stop", rig, before, reached: reached,
                  stream + 3072, stream + 2560)
    }
    // (d) The tolerance is the stream's, not wider: audio more than 0.1 s past
    // where the stream stood is a jump, stopped or not.
    do {
        let (rig, _, stream, before) = paused()
        resume(rig, stream + 5375, stream + 5375)
        let r = rig.live.reading
        say("T18", r.resets == before.resets + 1 && r.lastReset == .jump && r.fromFrame == stream + 5375,
            "a stop, then audio 5375 frames past the stream with no filler: resets \(before.resets) → \(r.resets) (\(r.lastReset?.rawValue ?? "nil")), "
                + "from \(r.fromFrame ?? -1) (want +1, jump, \(stream + 5375))")
    }
    // (f) A seek made while paused, or just before the stop: the marks at the
    // new position are drained by a stop (the second one, or the first), and
    // the audio after them is the jump, forwards and backwards (AU-161 (c)).
    for (name, secondStop, offset) in [("a seek while paused, its marks drained by a second stop", true, Int64(20)),
                                       ("a seek just before the stop", false, Int64(20)),
                                       ("a seek back while paused", true, Int64(-2))] {
        let rig: Rig, stream: Int64, before: LiveLoudnessReading
        if secondStop {
            let rest = paused()
            (rig, stream, before) = (rest.rig, rest.stream, rest.reading)
        } else {
            rig = Rig(rate: rate, steadyPair(rate: rate))
            rig.run(to: rig.seconds(3))
            (stream, before) = (rig.tracks[0].cursor, rig.live.reading)
        }
        let p = stream + rig.seconds(Double(offset))
        for track in rig.tracks { marks(track, at: p, 2) }
        rig.live.stop()
        let rested = rig.live.reading
        resume(rig, p + 3072, p + 4096)
        let r = rig.live.reading
        let span = (r.toFrame ?? 0) - (r.fromFrame ?? 0)
        let ref = steadyReference([[0..<far], [(p + 4096)..<far]], rate: rate,
                                  from: r.fromFrame ?? 0, to: r.toFrame ?? 0)
        let dI = abs((r.integratedLUFS ?? .nan) - (ref.integratedLUFS ?? .nan))
        say("T18", rested.resets == before.resets && r.resets == before.resets + 1 && r.lastReset == .jump
            && r.fromFrame == p + 3072 && rig.live.fedFrames == span && span >= rig.seconds(1.9) && dI <= 0.01,
            "\(name), to \(p): resets \(before.resets) → \(rested.resets) → \(r.resets) (\(r.lastReset?.rawValue ?? "nil")), "
                + "from \(r.fromFrame ?? -1) (want +1 at the audio, jump, \(p + 3072)), fed \(rig.live.fedFrames) of \(span), |ΔI| \(fmt(dI)) (≤ 0.01)")
    }
    // (g) A tick at rate 0 takes two buffers rendered ahead out of the rings
    // before it stops: the stream stands past them, so the pause's fillers
    // there and the audio after them are a resume.
    do {
        let rig = Rig(rate: rate, steadyPair(rate: rate))
        rig.run(to: rig.seconds(3))
        let reached = rig.live.reading.toFrame ?? -1
        for track in rig.tracks {
            track.put(track.cursor..<(track.cursor + 4096))
            track.put((track.cursor + 4096)..<(track.cursor + 8192))
            track.cursor += 8192
        }
        rig.playRate = 0
        tick(rig)
        rig.playRate = 1
        let before = rig.live.reading
        let stream = rig.tracks[0].cursor
        for track in rig.tracks { marks(track, at: stream, 3) }
        continued("a tick at rate 0 that took 8192 frames rendered ahead, then pause and continue", rig, before,
                  reached: reached, stream + 3072, stream + 2560)
    }
    // (e) A stream that ran on at another rate is not resumed: ×2 for a second
    // and a stop (and a second stop, as a tick at rate 0 makes), and a stop
    // and then ×2, each followed by ×1 where it stands.
    for stopFirst in [false, true] {
        let rig = Rig(rate: rate, steadyPair(rate: rate))
        rig.run(to: rig.seconds(3))
        let before = rig.live.reading
        if stopFirst { rig.live.stop() }
        rig.playRate = 2
        rig.run(to: rig.seconds(4))
        if !stopFirst {
            rig.live.stop()
            rig.live.stop()
        }
        rig.playRate = 1
        rig.run(to: rig.seconds(6))
        let r = rig.live.reading
        say("T18", r.resets == before.resets + 1 && r.lastReset == .jump && r.fromFrame.map { $0 >= rig.seconds(4) } == true,
            "\(stopFirst ? "a stop, then ×2 for 1 s" : "×2 for 1 s, then two stops"), then ×1: resets \(before.resets) → \(r.resets) "
                + "(\(r.lastReset?.rawValue ?? "nil")), from \(r.fromFrame ?? -1) (want +1, jump, ≥ \(rig.seconds(4)))")
    }
}

// MARK: - T19–T24: a clip AVFoundation scales after the tap (AU-170)

let TICK = ReelTime.perSecond

/// Timeline ↔ tap samples by hand: (tap samples at 48 kHz, speed) in order,
/// ×1 past the last. Never through `AudioTapClock`, which these rows check.
struct Course {
    let legs: [(samples: Double, speed: Double)]

    /// Timeline frames of tap sample `n`.
    func place(_ n: Double) -> Double {
        var left = n
        var at = 0.0
        for leg in legs {
            if left <= leg.samples { return at + left / leg.speed }
            at += leg.samples / leg.speed
            left -= leg.samples
        }
        return at + left
    }

    var spans: [AudioRetimedSpan] { spans(rate: 48000) }

    func spans(rate: Int) -> [AudioRetimedSpan] {
        let tick = Double(TICK) / Double(rate)
        var at = 0.0
        var out: [AudioRetimedSpan] = []
        for leg in legs {
            let end = at + leg.samples / leg.speed
            if leg.speed != 1 {
                out.append(AudioRetimedSpan(
                    start: Ticks((at * tick).rounded()), end: Ticks((end * tick).rounded()),
                    source: Ticks((leg.samples * tick).rounded())))
            }
            at = end
        }
        return out
    }
}

/// `input` (stereo) through a tap over `course`, each block at the time the
/// player would give it: its first sample's place, to the nearest frame.
func through(
    _ input: [[Float]], _ track: AudioTrackDSP, course: Course, told: Bool = true, sizes: [Int],
    sink: LevelMeterSink? = nil, rate: Int = 48000, isolation: AudioIsolationTrack? = nil,
    from first: Int = 0, untimed: Set<Int> = [], after: ((_ from: Double, _ to: Double) -> Void)? = nil
) -> [[Float]] {
    let context = AudioTapContext(
        track: track, isolation: isolation, meter: sink, retimed: told ? course.spans(rate: rate) : [])
    context.prepare(
        channelCount: 2, sampleRate: Double(rate), maxFrames: 4096,
        formatFlags: AudioFormatFlags(kAudioFormatFlagIsFloat | kAudioFormatFlagIsNonInterleaved),
        bitsPerChannel: 32)
    let list = AudioBufferList.allocate(maximumBuffers: 2)
    let data = (0..<2).map { _ in UnsafeMutablePointer<Float>.allocate(capacity: 4096) }
    defer { data.forEach { $0.deallocate() }; free(list.unsafeMutablePointer) }
    var out = input
    var n = 0
    var turn = 0
    while n < input[0].count {
        let frames = min(sizes[turn % sizes.count], input[0].count - n)
        turn += 1
        for c in 0..<2 {
            for i in 0..<frames { data[c][i] = input[c][n + i] }
            list[c] = AudioBuffer(mNumberChannels: 1, mDataByteSize: UInt32(frames * 4), mData: data[c])
        }
        let at = course.place(Double(first + n))
        context.process(
            list.unsafeMutablePointer, frames: frames,
            time: untimed.contains(turn - 1)
                ? .invalid : CMTime(value: Int64(at.rounded()), timescale: CMTimeScale(rate)),
            startOfStream: n == 0)
        for c in 0..<2 { for i in 0..<frames { out[c][n + i] = data[c][i] } }
        n += frames
        after?(at, course.place(Double(first + n)))
    }
    return out
}

func hiss(_ frames: Int, amplitude: Float, seed: UInt64) -> [Float] {
    var state = seed
    return (0..<frames).map { _ in
        state = state &* 6_364_136_223_846_793_005 &+ 1_442_695_040_888_963_407
        return amplitude * (Float(Int64(bitPattern: state >> 11) % 2_000_000) / 1_000_000 - 1)
    }
}

/// The schedule of one track of clips [(start s, duration s, audio JSON)].
func dsp(
    _ clips: [(Double, Double, String)], curves: [UInt32: AudioDynamicsLevels.Curves] = [:]
) -> AudioTrackDSP? {
    let list = clips.enumerated().map { i, c in
        """
        {"id": \(10 + i), "track": 2, "start": \(Int64(c.0 * 600000)), "duration": \(Int64(c.1 * 600000)),
         "source": {"kind": "media", "media": 1, "in": 0}, \(c.2)}
        """
    }.joined(separator: ",")
    let json = """
        {"version": \(RC_FORMAT_VERSION), "canvas": {"width": 320, "height": 180, "fps": [30, 1],
         "background": [0, 0, 0, 1]},
         "media": [{"id": 1, "path": "/x.wav", "kind": "audio", "duration": 120000000,
                    "has_video": false, "has_audio": true}],
         "tracks": [{"id": 2, "name": "T"}], "clips": [\(list)], "next_id": 90}
        """
    guard let p = try? ReelProject.from(json: json), let segments = p.plan?.audioTracks.first?.segments
    else { return nil }
    return AudioTrackDSP(
        segments: segments, parameters: AudioDSPParameters(snapshot: p.snapshot, curves: curves))
}

do {
    let course = Course(legs: [(48000, 1), (600_026 / 12.5, 0.5), (1_200_106 / 12.5, 2), (30000, 0.1), (20000, 1)])
    let clock = AudioTapClock(spans: course.spans, rate: 48000)
    for size in [128, 1000, 4096, 100_000] {
        var worst = 0.0, at = 0.0, n = 0, slow = 0
        while n < 260_000 {
            var left = size
            while left > 0 {
                let s = clock.stretch(from: at, samples: left)
                left -= s.samples
                n += s.samples
                at = s.end
                slow += s.step == 10 ? s.samples : 0
                worst = max(worst, abs(at - course.place(Double(n))))
            }
        }
        let jump = abs(clock.place(200_000, after: 0) - course.place(200_000))
        say("T19", worst <= 0.02 && jump <= 0.02 && abs(slow - 30000) <= 1,
            "blocks of \(size) over ×1, ×0.5, ×2, ×0.1, ×1: every stretch's end within \(fmt(worst)) frames of its place, "
                + "200,000 samples at once within \(fmt(jump)) (want ≤ 0.02); \(slow) samples at ×0.1 (want 30000)")
    }
    let none = AudioTapClock(spans: [], rate: 48000).stretch(from: 7, samples: 4096)
    say("T19", none == AudioTapClock.Stretch(start: 7, samples: 4096, step: 1, end: 4103),
        "with no span a block is one stretch at ×1")
}

// The chain keeps its state from block to block: the same samples as at ×1.
do {
    let chain = #""audio": {"volume": 4, "noise_reduction": 0.5, "compressor": {"threshold_db": -30, "ratio": 4}, "limiter": {"ceiling_db": -3}}"#
    if let track = dsp([(0, 190, chain)]) {
        let input = [hiss(96000, amplitude: 0.4, seed: 1), hiss(96000, amplitude: 0.4, seed: 2)]
        let plain = through(input, track, course: Course(legs: []), sizes: [4096])
        for speed in [0.1, 0.25, 0.4, 1.5, 8] {
            let course = Course(legs: [(1e6, speed)])
            let got = through(input, track, course: course, sizes: [4096])
            let untold = through(input, track, course: course, told: false, sizes: [4096])
            say("T20", got == plain && (speed > 0.45 || untold != plain),
                "×\(speed), 4096-sample blocks: reducer, compressor and limiter as at ×1 \(got == plain); "
                    + "without the spans \(untold == plain)" + (speed > 0.45 ? "" : " (want false: the reset this is about)"))
        }
    } else { say("T20", false, "the schedule did not build") }
}

// A seek inside a slow clip is still a seek: the chain starts afresh.
do {
    if let track = dsp([(0, 190, #""audio": {"volume": 4, "noise_reduction": 0.5, "compressor": {"threshold_db": -30, "ratio": 4}, "limiter": {"ceiling_db": -3}}"#)]) {
        let course = Course(legs: [(1e6, 0.25)])
        let context = AudioTapContext(track: track, isolation: nil, meter: nil, retimed: course.spans)
        context.prepare(
            channelCount: 1, sampleRate: 48000, maxFrames: 4096,
            formatFlags: AudioFormatFlags(kAudioFormatFlagIsFloat | kAudioFormatFlagIsNonInterleaved),
            bitsPerChannel: 32)
        func block(_ at: Double, _ seed: UInt64, _ context: AudioTapContext, start: Bool = false) -> [Float] {
            var x = hiss(4096, amplitude: 0.4, seed: seed)
            x.withUnsafeMutableBytes { raw in
                var list = AudioBufferList(mNumberBuffers: 1, mBuffers: AudioBuffer(
                    mNumberChannels: 1, mDataByteSize: 4096 * 4, mData: raw.baseAddress))
                context.process(
                    &list, frames: 4096, time: CMTime(value: Int64(at), timescale: 48000), startOfStream: start)
            }
            return x
        }
        var at = 480_000.0
        _ = block(at, 11, context, start: true)
        for (i, moved) in [0.2, -0.68, 3.6].enumerated() {
            at += 16384
            let on = block(at, 12, context)
            at += 16384 + moved * 48000
            let sought = block(at, 13, context)
            let fresh = AudioTapContext(track: track, isolation: nil, meter: nil, retimed: course.spans)
            fresh.prepare(
                channelCount: 1, sampleRate: 48000, maxFrames: 4096,
                formatFlags: AudioFormatFlags(kAudioFormatFlagIsFloat | kAudioFormatFlagIsNonInterleaved),
                bitsPerChannel: 32)
            let same = sought == block(at, 13, fresh, start: true)
            say("T20", same && on.contains { $0 != 0 }, "×0.25, a move of \(moved) s (\(i + 1)): the chain as from fresh \(same)")
        }
    } else { say("T20", false, "the schedule did not build") }
}

// An action's setting is read where each sample lies.
do {
    let moving = #""audio": {"pan": -0.5}, "actions": [{"id": 50, "start": 600000, "duration": 1200000, "curve": "linear", "end": {"audio": {"pan": 0.5}}}]"#
    if let track = dsp([(0, 60, moving)]) {
        for speed in [0.25, 0.5, 2.0] {
            let course = Course(legs: [(1e6, speed)])
            let count = Int(4 * 48000 * speed)
            let quarter = [Float](repeating: 0.25, count: count)
            let out = through([quarter, quarter], track, course: course, sizes: [4096])
            var worst = 0.0
            for n in 0..<count {
                let second = course.place(Double(n)) / 48000
                let gains = AudioPanLaw.gains(-0.5 + min(max((second - 1) / 2, 0), 1))
                worst = max(worst, abs(Double(out[0][n]) - 0.25 * Double(gains.left)),
                            abs(Double(out[1][n]) - 0.25 * Double(gains.right)))
            }
            say("T21", worst <= 2e-5, "×\(speed): an automated pan within \(worst) of its place's (want ≤ 2e-5)")
            // A block with no usable time goes on from where the last one ended.
            let blind = through([quarter, quarter], track, course: course, sizes: [1024], untimed: [40, 41, 42, 90])
            let off = zip(blind[0], out[0]).map { abs($0 - $1) }.max() ?? 9
            say("T21", off <= 2e-5, "×\(speed): the same with four blocks of no time, within \(off)")
        }
    } else { say("T21", false, "the schedule did not build") }
}

// The leveller's gain too: the curve's at each sample's own place.
do {
    let curve = AudioLevellerCurve(
        segments: [AudioLevellerCurve.Segment(start: 0, first: 0, count: 1500)],
        values: (0..<1500).map { Float(-6 + 5 * sin(Double($0) / 23)) })
    let base = #""audio": {"leveller": {"response": 1800000}}"#
    if let track = dsp([(0, 20, base)], curves: [10: .ready([1_800_000: curve])]),
        let settings = track.spans.first?.dsp.leveller
    {
        for speed in [0.25, 0.5, 2.0] {
            let course = Course(legs: [(1e6, speed)])
            let count = Int(6 * 48000 * speed)
            let quarter = [Float](repeating: 0.25, count: count)
            let out = through([quarter, quarter], track, course: course, sizes: [4096])
            var worst: Float = 0
            for n in stride(from: 0, to: count, by: 97) {
                let at = curve.position(atTick: course.place(Double(n)) * 12.5)
                let (a, b) = (settings.gain(curve.values[at.index]), settings.gain(curve.values[at.next]))
                let gain: Float = a + (b - a) * Float(at.fraction)
                worst = max(worst, abs(out[0][n] - 0.25 * gain))
            }
            say("T21", worst <= 2e-4, "×\(speed): the leveller's gain within \(worst) of its place's (want ≤ 2e-4)")
        }
    } else { say("T21", false, "the leveller's schedule did not build") }
}

// A cut between two speeds inside a block, and the track envelope over it.
do {
    let hard = (#""audio": {"pan": -1}"#, #""audio": {"pan": 1}"#)
    for (first, second) in [(1.0, 0.5), (0.5, 1.0), (2.0, 0.25)] {
        let cut = 48000 * first
        let course = Course(legs: [(cut, first), (48000 * second * 3, second)])
        guard let track = dsp([(0, 1, hard.0), (1, 3, hard.1)]) else {
            say("T22", false, "the schedule did not build")
            break
        }
        let ones = [Float](repeating: 0.25, count: Int(cut) + 9000)
        let out = through([ones, ones], track, course: course, sizes: [4096])
        let turned = out[1].firstIndex { $0 > 0.1 } ?? -1
        let clean = (0..<ones.count).allSatisfy { n in
            abs(n - Int(cut)) <= 1 || (out[0][n] > 0.1) == (n < Int(cut))
        }
        say("T22", clean, "×\(first) then ×\(second): the second clip's pan from sample \(turned) (want \(Int(cut)) ±1)")
    }
    // Two clips at ONE speed: nothing but the lookup places the cut.
    for speed in [0.25, 0.5, 2.0] {
        let course = Course(legs: [(1e6, speed)])
        guard let track = dsp([(0, 1, hard.0), (1, 3, hard.1)]) else { break }
        let ones = [Float](repeating: 0.25, count: Int(48000 * speed) + 9000)
        let turned = through([ones, ones], track, course: course, sizes: [4096])[1].firstIndex { $0 > 0.1 } ?? -1
        say("T22", abs(turned - Int(48000 * speed)) <= 1,
            "two clips at ×\(speed): the second's pan from sample \(turned) (want \(Int(48000 * speed)) ±1)")
        // The head's earlier cut on a noise-reduced track, at any block size.
        let picked = (#""audio": {"channels": "left", "noise_reduction": 0.3}"#, #""audio": {"channels": "right", "noise_reduction": 0.3}"#)
        guard let reduced = dsp([(0, 1, picked.0), (1, 3, picked.1)]) else { break }
        let pair = [hiss(ones.count, amplitude: 0.3, seed: 21), hiss(ones.count, amplitude: 0.1, seed: 22)]
        let large = through(pair, reduced, course: course, sizes: [4096])
        let small = through(pair, reduced, course: course, sizes: [64])
        let gap = zip(large[0], small[0]).map { abs($0 - $1) }.max() ?? 9
        say("T22", gap <= 1e-6, "×\(speed): the channel pick's cut before the reducer, 4096- against 64-sample blocks, within \(gap)")
    }
    let settings = AudioTrackDynamicsSettings(
        compressor: nil, limiter: LimiterProps(ceilingDb: 0, release: 60_000))!
    let legs = [
        CompositionBuilder.VolumeLeg(start: 0, duration: 4 * TICK, from: 1, to: 0.1),
        CompositionBuilder.VolumeLeg(start: 4 * TICK, duration: 40 * TICK, from: 0.1, to: 1),
    ]
    let enveloped = AudioTrackDSP(
        segments: [], parameters: .empty,
        dynamics: AudioTrackDynamics(settings: settings, envelope: AudioTrackEnvelope(legs: legs)))
    for speed in [0.25, 0.5, 3] {
        let course = Course(legs: [(48000, 1), (60000, speed)])
        let x = hiss(120_000, amplitude: 0.1, seed: 3)
        let out = through([x, x], enveloped, course: course, sizes: [4096, 512, 1920])
        var worst: Float = 0
        for n in 158..<x.count { worst = max(worst, abs(out[0][n] - x[n - 158])) }
        say("T22", worst <= 2e-6, "×1 then ×\(speed): a track limiter at rest under a moving envelope is a pure delay within \(worst) (want ≤ 2e-6)")
    }
}

// An isolated ×1 clip that begins inside a block, after a slow one.
do {
    let file = FileManager.default.temporaryDirectory.appendingPathComponent("ap7-\(UUID().uuidString).wav")
    defer { try? FileManager.default.removeItem(at: file) }
    var worst: Float = 9
    var why = ""
    do {
        let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 1)!
        let count = 48000
        let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(count))!
        buffer.frameLength = AVAudioFrameCount(count)
        for i in 0..<count { buffer.floatChannelData![0][i] = Float(i) / 65536 }
        try AVAudioFile(forWriting: file, settings: format.settings).write(from: buffer)
        let json = """
            {"version": \(RC_FORMAT_VERSION), "canvas": {"width": 320, "height": 180, "fps": [30, 1],
             "background": [0, 0, 0, 1]},
             "media": [{"id": 1, "path": "/x.wav", "kind": "audio", "duration": 120000000,
                        "has_video": false, "has_audio": true}],
             "tracks": [{"id": 2, "name": "T"}],
             "clips": [{"id": 10, "track": 2, "start": 600000, "duration": 600000,
                        "source": {"kind": "media", "media": 1, "in": 0}, "audio": {"isolation": 1}}],
             "next_id": 90}
            """
        let p = try ReelProject.from(json: json)
        let segments = p.plan?.audioTracks.first?.segments ?? []
        guard let render = IsolatedAudio(contentsOf: file), let segment = segments.first else {
            throw NSError(domain: "the render or the plan did not load", code: 1)
        }
        let isolation = AudioIsolationTrack(
            segments: segments, shift: .none, dsp: AudioDSPParameters(snapshot: p.snapshot),
            renders: [IsolationSegmentKey(segment): render])
        // 24,000 samples at ×0.5 fill the first second.
        let dry = [Float](repeating: -1, count: 24000 + 40000)
        let out = through([dry, dry], .inert, course: Course(legs: [(24000, 0.5)]), sizes: [4096], isolation: isolation)
        worst = 0
        for n in 0..<dry.count { worst = max(worst, abs(out[0][n] - (n < 24000 ? -1 : Float(n - 24000) / 65536))) }
    } catch { why = " \(error)" }
    say("T22", worst <= 1e-6, "an isolated clip at ×1 from inside a block after one at ×0.5: every sample its own, within \(worst)\(why)")
}

/// `input` through a tap over `course`, metered. The player holds blocks of
/// each track ready whatever they cover (measured: 3.4 to 4 of a slow clip's),
/// so a block is handed over `ahead` blocks before its own turn; beside it
/// `beside`, a ×1 track, at its own pace.
func metered(
    _ input: [[Float]], _ track: AudioTrackDSP, _ course: Course, ahead: Int = 4,
    rate: Int = 48000, beside: ProbeTrack? = nil
) -> (reading: LiveLoudnessReading, fed: Int64, dark: Int, quietest: Double) {
    let sink = LevelMeterSink()
    let live = LiveLoudness()
    let length = course.place(Double(input[0].count))
    let own = LevelMeterTrack(
        id: 1, ramps: nil, sounding: [0..<Ticks(length * Double(TICK) / Double(rate))], sink: sink, retimed: true)
    var now = 100.0
    var dark = 0
    var clock = 0.0
    var quietest = 0.0
    var ends: [Double] = []
    /// Every block handed over: nothing is left to measure.
    var done = false
    /// The meter's 30 Hz ticks until the timeline reaches `to`.
    func play(to: Double) {
        while clock < to {
            clock += Double(rate) / 30
            now += 1.0 / 30
            beside?.write(to: min(Int64(clock) / 4096 * 4096 + 4 * 4096, Int64(length)))
            live.consume([own] + (beside.map { [$0.meter] } ?? []), rate: 1, now: now)
            if !live.reading.measuring, !done { dark += 1 }
            if clock > Double(rate), clock < length { quietest = min(quietest, live.reading.momentaryLUFS ?? 0) }
        }
    }
    _ = through(input, track, course: course, sizes: [4096], sink: sink, rate: rate) { _, to in
        ends.append(to)
        if ends.count >= ahead { play(to: ends[ends.count - ahead]) }
    }
    done = true
    for end in ends.suffix(ahead - 1) { play(to: end) }
    live.consume([own] + (beside.map { [$0.meter] } ?? []), rate: 1, now: now)
    return (live.reading, live.fedFrames, dark, quietest)
}

func tone(_ count: Int, _ db: Double, _ hz: Double = 997, rate: Int = 48000) -> [Float] {
    (0..<count).map { Float(dbfs(db) * sin(2 * Double.pi * hz * Double($0) / Double(rate))) }
}

do {
    for speed in [0.1, 0.25, 0.4, 0.5, 1.5, 3, 8] {
        let count = Int(8 * 48000 * speed)
        // Two short pieces a block at ×8, so more of it is joins.
        let within = speed > 3 ? 0.4 : 0.25
        let x = tone(count, -23)
        let got = metered([x, x], .inert, Course(legs: [(Double(count), speed)]))
        let r = got.reading
        say("T23", near(r.integratedLUFS, -23, within) && near(r.shortTermLUFS, -23, within)
            && near(r.truePeakDBTP, -23, 0.1) && r.resets == 0 && got.dark == 0
            && got.fed == (r.toFrame ?? 0) - (r.fromFrame ?? -1)
            && abs(Double(got.fed) - Double(count) / speed) <= 2,
            "a −23 dBFS tone at ×\(speed): I \(fmt(r.integratedLUFS)) S \(fmt(r.shortTermLUFS)) TP \(fmt(r.truePeakDBTP)), "
                + "resets \(r.resets), \(got.fed) frames of \(Int(Double(count) / speed)), \(got.dark) ticks not measuring")
    }
    // Six speeds on one track, its cuts inside blocks and off the frame grid, the
    // right channel 6 dB under the left, at both rates.
    for rate in [48000, 44100] {
        let speeds = [0.5, 2, 0.25, 1, 0.1, 8]
        let course = Course(legs: speeds.map { (3 * Double(rate) * $0 + 0.4, $0) })
        let count = Int(3 * Double(rate) * speeds.reduce(0, +))
        let (l, r) = (tone(count, -20, rate: rate), tone(count, -26, rate: rate))
        let got = metered([l, r], .inert, course, rate: rate)
        let wanted = -20 + 10 * log10((1 + pow(10, -0.6)) / 2)
        let length = Int(course.place(Double(count)))
        say("T23", near(got.reading.integratedLUFS, wanted, 0.3) && near(got.reading.truePeakDBTP, -20, 0.1)
            && got.reading.resets == 0 && abs(Int(got.fed) - length) <= 14 && got.dark == 0,
            "×0.5, ×2, ×0.25, ×1, ×0.1, ×8 on one track at \(rate) Hz: I \(fmt(got.reading.integratedLUFS)) (want \(fmt(wanted))) "
                + "TP \(fmt(got.reading.truePeakDBTP)), resets \(got.reading.resets), \(got.fed) frames of \(length), \(got.dark) ticks not measuring")
    }
    // A cut off the frame grid into a very slow clip: no hole at the join.
    for ticks in [620_620.0, 640_640, 680_680, 720_720] {
        let first = ticks / 12.5
        let x = tone(Int(first) + 20_000, -1)
        let r = metered([x, x], .inert, Course(legs: [(first, 1), (20_000, 0.1)])).reading
        say("T23", near(r.truePeakDBTP, -1, 0.1) && r.resets == 0,
            "×1 for \(Int(ticks)) ticks, then ×0.1, a −1 dBFS tone: TP \(fmt(r.truePeakDBTP)) (want −1 ±0.1)")
    }
    // A limited clip's peaks stay under its ceiling through the joins.
    if let track = dsp([(0, 60, #""audio": {"volume": 1, "limiter": {"ceiling_db": -6}}"#)]) {
        for speed in [0.4, 0.5, 1.5, 3] {
            let loud = [hiss(240_000, amplitude: 0.9, seed: 5), hiss(240_000, amplitude: 0.9, seed: 6)]
            let r = metered(loud, track, Course(legs: [(240_000, speed)])).reading
            say("T23", (r.truePeakDBTP ?? 9) <= -5.98 && (r.truePeakDBTP ?? -99) > -6.5,
                "a −6 dBTP limiter at ×\(speed): the meter's true peak \(fmt(r.truePeakDBTP)) (want −6.5 … −5.98)")
        }
    } else { say("T23", false, "the schedule did not build") }
    // The short end of a block a cut leaves in a slow clip, bright sound.
    for (samples, covers) in [(1000, 2000), (500, 5000), (300, 1200), (1080, 10751)] {
        let x = tone(samples, -6, 9000)
        func peak(_ y: [Float]) -> Double {
            let meter = LoudnessMeter(sampleRate: 48000, channelCount: 1)!
            // Faded in and out: a tone switched on rings the interpolator by itself.
            let z = y.enumerated().map { i, v in v * min(1, Float(min(i, y.count - 1 - i)) / 100) } + [Float](repeating: 0, count: 64)
            z.withUnsafeBufferPointer { meter.feed($0.baseAddress!, frames: z.count) }
            return meter.finish().truePeakDBTP
        }
        let chunk = MixChunk(start: 0, frames: samples, channels: 1, sampleRate: 48000, left: x, right: [])
        let fitted = chunk.fitted(to: covers)
        let (before, after) = (peak(x), peak(fitted.left))
        say("T23", fitted.frames == covers && fitted.left.count == covers && after <= before + 0.1,
            "\(samples) samples of 9 kHz over \(covers) frames: true peak \(fmt(before)) → \(fmt(after)) (want no more than +0.1)")
    }
    // Any chunk over any stretch: every frame written, no sample read past an end.
    var bad = 0
    for samples in Array(1...300) + [511, 1000, 1087, 1088, 1089, 2048, 4095, 4096] {
        for covers in Array(1...130) + [511, 1024, 1365, 2731, 4097, 8192, 16384, 40960] {
            guard let pieces = MixChunk.pieces(of: samples, over: covers) else { continue }
            for (i, piece) in pieces.enumerated() {
                let end = i + 1 < pieces.count ? pieces[i + 1].out + MixChunk.joinFrames : covers
                if piece.source < 0 || piece.source + end - piece.out > samples || end > covers { bad += 1 }
            }
            if pieces.first?.out != 0 || pieces.first?.source != 0 { bad += 1 }
        }
    }
    say("T23", bad == 0, "\(bad) pieces outside their chunk (want 0)")
    // The track beside a slow clip is neither stalled by its lead nor lost at its end.
    let frames: Int64 = 12 * 48000
    for (name, course) in [
        ("×0.1", Course(legs: [(57_600, 0.1)])), ("×0.25", Course(legs: [(144_000, 0.25)])),
        ("×0.1 for 4 s, then ×1", Course(legs: [(19_200, 0.1)])),
        ("×0.25 for 4 s, then ×1", Course(legs: [(48_100, 0.25)])),
    ] {
        var count = 0
        while course.place(Double(count + 1)) <= Double(frames) { count += 1 }
        let quiet = hiss(count, amplitude: 0.0001, seed: 7)
        let beside = ProbeTrack(sine(997, amplitude: dbfs(-20), rate: 48000), sounding: [0..<frames], rate: 48000)
        let both = metered([quiet, quiet], .inert, course, beside: beside)
        let r = both.reading
        say("T23", near(r.integratedLUFS, -20, 0.05) && near(r.truePeakDBTP, -20, 0.1) && r.resets == 0
            && both.dark == 0 && both.quietest > -20.2,
            "a −20 dBFS tone at ×1 beside a near-silent clip at \(name): I \(fmt(r.integratedLUFS)) TP \(fmt(r.truePeakDBTP)) (want −20), "
                + "the quietest M \(fmt(both.quietest)), resets \(r.resets), \(both.dark) ticks not measuring")
    }
}

/// One 4,096-sample chunk of a −20 dBFS tone at timeline frame `at` over `covers`.
func lay(_ sink: LevelMeterSink, _ at: Int64, covers: Int) {
    var x = (0..<4096).map { Float(dbfs(-20) * sin(2 * Double.pi * 997 * Double(at + Int64($0)) / 48000)) }
    x.withUnsafeMutableBufferPointer { p in
        var pointers: [UnsafeMutablePointer<Float>?] = [p.baseAddress]
        pointers.withUnsafeMutableBufferPointer {
            sink.capture($0, count: 1, frames: 4096, start: at, sampleRate: 48000, covers: covers)
        }
    }
}

// The start of a play as the player was logged: the slow track two blocks in before
// the ×1 track's first, which begins 0.117 s on. And an edit while a slow clip plays
// alone: a new build's sinks start behind the sum by all the clip had run ahead.
do {
    let live = LiveLoudness()
    let sounding: [Range<Ticks>] = [0..<(60 * TICK)]
    let slow = LevelMeterTrack(id: 0, ramps: nil, sounding: sounding, sink: LevelMeterSink(), retimed: true)
    let plain = LevelMeterTrack(id: 1, ramps: nil, sounding: sounding, sink: LevelMeterSink())
    var now = 10.0
    func tick(_ meters: [LevelMeterTrack]) { now += 1.0 / 30; live.consume(meters, rate: 1, now: now) }
    lay(slow.sink, 0, covers: 40960)
    tick([slow, plain])
    lay(slow.sink, 40960, covers: 40960)
    var at: Int64 = 5616
    lay(plain.sink, at, covers: 4096)
    tick([slow, plain])
    var dark = 0
    for block in 1..<60 {
        at += 4096
        lay(plain.sink, at, covers: 4096)
        if block % 10 == 0 { lay(slow.sink, Int64(block / 10 + 1) * 40960, covers: 40960) }
        for _ in 0..<3 { tick([slow, plain]) }
        if !live.reading.measuring { dark += 1 }
    }
    let r = live.reading
    say("T23", r.resets == 0 && r.fromFrame == 0 && dark == 0 && live.fedFrames == at + 4096,
        "a play's start beside a clip at ×0.1, the ×1 track 0.117 s in: resets \(r.resets), from \(r.fromFrame ?? -1), "
            + "\(dark) blocks not measuring, \(live.fedFrames) frames of \(at + 4096)")

    for (speed, behind) in [(0.25, 1.42), (0.1, 3.3)] {
        let covers = Int(4096 / speed)
        let alone = LiveLoudness()
        var build = LevelMeterTrack(id: 0, ramps: nil, sounding: sounding, sink: LevelMeterSink(), retimed: true)
        var next: Int64 = 0
        for _ in 0..<12 {
            lay(build.sink, next, covers: covers)
            next += Int64(covers)
            now += 0.1
            alone.consume([build], rate: 1, now: now)
        }
        let before = alone.reading
        build = LevelMeterTrack(id: 0, ramps: nil, sounding: sounding, sink: LevelMeterSink(), retimed: true)
        next -= Int64(behind * 48000)
        for _ in 0..<12 {
            lay(build.sink, next, covers: covers)
            next += Int64(covers)
            now += 0.1
            alone.consume([build], rate: 1, now: now)
        }
        let after = alone.reading
        // A rebuild somewhere else altogether is still a jump.
        build = LevelMeterTrack(id: 0, ramps: nil, sounding: sounding, sink: LevelMeterSink(), retimed: true)
        lay(build.sink, next - 9 * 48000, covers: covers)
        now += 0.1
        alone.consume([build], rate: 1, now: now)
        say("T23", before.resets == 0 && after.resets == 0 && after.fromFrame == 0 && after.toFrame == next
            && abs((after.integratedLUFS ?? 9) - (before.integratedLUFS ?? -9)) <= 0.1 && alone.reading.resets == 1,
            "an edit under a clip at ×\(speed) alone, \(behind) s behind the sum: resets \(after.resets) (want 0), from \(after.fromFrame ?? -1), "
                + "to \(after.toFrame ?? -1) of \(next), I \(fmt(before.integratedLUFS)) → \(fmt(after.integratedLUFS)); one 9 s behind: resets \(alone.reading.resets) (want 1)")
    }
}

// The player's filler in a slow clip stands for as much timeline as a block does.
do {
    let sink = LevelMeterSink()
    let context = AudioTapContext(
        track: .inert, isolation: nil, meter: sink, retimed: Course(legs: [(1e6, 0.25)]).spans)
    context.prepare(
        channelCount: 1, sampleRate: 48000, maxFrames: 4096,
        formatFlags: AudioFormatFlags(kAudioFormatFlagIsFloat | kAudioFormatFlagIsNonInterleaved),
        bitsPerChannel: 32)
    var silence = [Float](repeating: 0, count: 4096)
    silence.withUnsafeMutableBytes { raw in
        var list = AudioBufferList(mNumberBuffers: 1, mBuffers: AudioBuffer(
            mNumberChannels: 1, mDataByteSize: 4096 * 4, mData: raw.baseAddress))
        context.process(
            &list, frames: 4096, time: CMTime(value: 48000, timescale: 48000), startOfStream: false,
            sourced: false)
    }
    let mark = sink.ring.drain().chunks.first
    say("T23", mark?.start == 48000 && mark?.frames == 0 && mark?.streamEnd == 48000 + 16384,
        "a filler at ×0.25: a mark from \(mark?.start ?? -1) to \(mark?.streamEnd ?? -1) (want 48000 to 64384)")
}

// What the builder tells the tap, and what the column says.
do {
    let file = FileManager.default.temporaryDirectory.appendingPathComponent("ap7-\(UUID().uuidString).wav")
    defer { try? FileManager.default.removeItem(at: file) }
    var spans: [AudioRetimedSpan] = []
    var why = ""
    do {
        let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 1)!
        let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 480_000)!
        buffer.frameLength = 480_000
        try AVAudioFile(forWriting: file, settings: format.settings).write(from: buffer)
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let segments = try decoder.decode([PlanSegment].self, from: Data("""
            [{"clip": 3, "media": 1, "source_in": 0, "source_duration": 600000, "start": 0, "duration": 600000},
             {"clip": 4, "media": 1, "source_in": 600000, "source_duration": 600000, "start": 600000, "duration": 2400000},
             {"clip": 5, "media": 9, "source_in": 0, "source_duration": 600000, "start": 3000000, "duration": 1200000}]
            """.utf8))
        let track = AVMutableComposition().addMutableTrack(withMediaType: .audio, preferredTrackID: 1)!
        var assets: [UInt32: AVURLAsset] = [:], reversed: [UInt32: AVURLAsset] = [:]
        spans = try CompositionBuilder.fill(
            track, segments: segments, mediaType: .audio, urls: [1: file], reverse: .none,
            assets: &assets, reversedAssets: &reversed,
            shift: CompositionBuilder.AudioShift(trackLead: 1975, scaledSourceLead: 0))
    } catch { why = " \(error)" }
    say("T24", spans == [AudioRetimedSpan(start: 598_025, end: 2_998_025, source: 600_000)],
        "a clip at ×1, one at ×0.25 and one with no file, placed 1,975 ticks early: \(spans)\(why)")
    var r = LiveLoudnessReading.empty
    let plain = LoudnessPanelView.footerNote(r)
    r.speedsApproximate = true
    let speeds = LoudnessPanelView.footerNote(r)
    r.tracksApproximate = true
    let both = LoudnessPanelView.footerNote(r)
    r.offSpeed = true
    let live = LiveLoudness()
    let sink = LevelMeterSink()
    live.consume([LevelMeterTrack(id: 0, ramps: nil, sounding: [], sink: sink, retimed: true)], rate: 1, now: 0)
    let on = live.reading.speedsApproximate
    live.consume([LevelMeterTrack(id: 0, ramps: nil, sounding: [], sink: sink)], rate: 1, now: 0.1)
    say("T24", plain == LoudnessPanelView.preMasterNote && speeds.contains("Keep pitch speed changes approximate")
        && !speeds.contains("dynamics") && both.contains("track dynamics and Keep pitch speed changes")
        && LoudnessPanelView.footerNote(r) == LoudnessPanelView.offSpeedNote && on && !live.reading.speedsApproximate,
        "the footer names Keep pitch speed changes, both when both, and off speed first; the reading takes the flag and drops it")
}
