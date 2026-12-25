// Synchronize Audio on a detached pair, a file whose reader ends early, one whose sound cannot be
// read, and what a stale paid transcription says (spec §11 #733, #736, #737, #738). Built by
// `sound_timing_proof.py` over app/Sources through swift_build.py; it prints one JSON object per
// row and decides nothing.
//
// Runs: sound_timing_probe <scratch folder> <short.m4a> <corrupt.m4a> <tone.wav> [K1,…], under a
// scratch CFFIXED_USER_HOME. The plans are made from synthetic features over a real project, and
// their ops applied to it, so what a row reads is where the core put the clips.
import AVFoundation
import AppKit

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

let scratch = URL(fileURLWithPath: CommandLine.arguments[1])
let shortFile = URL(fileURLWithPath: CommandLine.arguments[2])
let corruptFile = URL(fileURLWithPath: CommandLine.arguments[3])
let toneFile = URL(fileURLWithPath: CommandLine.arguments[4])
let wanted = Set(
    CommandLine.arguments.count > 5 ? CommandLine.arguments[5].split(separator: ",").map(String.init) : [])

func say(_ row: String, _ fields: [String: Any]) {
    var line = fields
    line["row"] = row
    let data = try! JSONSerialization.data(withJSONObject: line, options: [.sortedKeys])
    print(String(decoding: data, as: UTF8.self))
    fflush(stdout)
}
func waitUntil(_ limit: Double, _ condition: () -> Bool) -> Bool {
    let end = Date().addingTimeInterval(limit)
    while !condition(), Date() < end { RunLoop.main.run(until: Date().addingTimeInterval(0.05)) }
    return condition()
}
func T(_ seconds: Double) -> Ticks { Ticks((seconds * 600_000).rounded()) }
let fps = Fps(num: 30, den: 1)
let frame = fps.frameDuration

// MARK: - Synthetic features

struct LCG {
    var state: UInt64
    mutating func next() -> Double {
        state = state &* 6364136223846793005 &+ 1442695040888963407
        return Double(state >> 11) / Double(UInt64(1) << 53)
    }
}
let width = SyncFeatures.coefficients
func noise(_ frames: Int, seed: UInt64) -> [Float] {
    var lcg = LCG(state: seed)
    return (0..<(frames * width)).map { _ in Float(lcg.next() * 2 - 1) }
}
/// The mover's file: its frame m is the anchor's m + shift, noise elsewhere.
func shifted(_ anchor: [Float], by shift: Int, seed: UInt64) -> [Float] {
    var out = noise(anchor.count / width, seed: seed)
    for m in 0..<(anchor.count / width) where m + shift >= 0 && m + shift < anchor.count / width {
        for k in 0..<width { out[m * width + k] = anchor[(m + shift) * width + k] }
    }
    return out
}
/// Smooth features read on a clock running k times as fast (`audio_sync_probe.swift`'s).
func bumps(count: Int, k: Double, c: Double) -> [Float] {
    var out = [Float](repeating: 0, count: count * width)
    for q in 0..<width {
        var lcg = LCG(state: 171 + UInt64(q))
        var column = [Double](repeating: 0, count: count)
        var t = 0.0
        let step = 1.6 * k
        while t < 20_100 {
            t += 4 + lcg.next() * 16
            let height = 0.2 + lcg.next()
            let centre = Int((t - c) / step), reach = Int(36 / step) + 1
            let from = max(0, centre - reach), to = min(count - 1, centre + reach)
            guard from <= to else { continue }
            for m in from...to {
                let d = Double(m) * step + c - t
                column[m] += height * exp(-d * d / 72)
            }
        }
        let mean = column.reduce(0, +) / Double(count)
        for m in 0..<count { out[m * width + q] = Float(column[m] - mean) }
    }
    return out
}

// MARK: - The project

/// Tracks 1–3 hold films V and W and a microphone M, each 10 s; `detach` splits V's sound off.
final class Stage {
    let doc = ProjectDocument()
    var v: UInt32 = 0, m: UInt32 = 0, sound: UInt32 = 0
    /// By id: Detach Audio puts a track of its own among them.
    let tracks: [UInt32]
    init() {
        doc.performGroupedEdit("Tracks", [.addTrack(index: 1), .addTrack(index: 2)])
        doc.performGroupedEdit(
            "Media",
            ["V", "W", "M"].map { name in
                .addMedia(
                    descriptor: MediaDescriptor(
                        path: "/nowhere/\(name).mov", kind: name == "M" ? .audio : .video,
                        duration: T(10), width: name == "M" ? 0 : 1920,
                        height: name == "M" ? 0 : 1080, fps: .thirty, hasVideo: name != "M",
                        hasAudio: true))
            })
        tracks = doc.project.snapshot.tracks.map(\.id)
    }
    var now: ProjectSnapshot { doc.project.snapshot }
    func clip(_ id: UInt32) -> ClipSnapshot { now.clip(id)! }
    func edit(_ ops: ReelOp...) { doc.performGroupedEdit("Edit", ops) }

    /// Media `index`, 10 s long, on track `track` at `at`.
    func place(_ index: Int, on track: Int, at: Double) -> UInt32 {
        let before = Set(now.clips.map(\.id))
        edit(.addClip(track: tracks[track], media: now.media[index].id, at: T(at)))
        return now.clips.map(\.id).first { !before.contains($0) }!
    }
    /// V at `at` with its sound detached onto a track of its own, and the microphone at 0.
    func pair(at: Double) {
        m = place(2, on: 2, at: 0)
        v = place(0, on: 0, at: at)
        edit(.detachAudio(clip: v))
        sound = clip(v).linked!
    }
    /// What `AudioSync.read` makes of a clip, with these features for its file.
    func reading(_ id: UInt32, _ features: [Float], video: Bool = false) -> AudioSync.Reading {
        let clip = clip(id)
        guard case .media(let media, let sourceIn, _) = clip.source else { fatalError() }
        return AudioSync.Reading(
            clip: id, media: media, trackIndex: now.tracks.firstIndex { $0.id == clip.track }!,
            start: clip.start, end: clip.start + clip.duration, zero: clip.start - sourceIn,
            hasVideo: video, samples: [], features: features, speech: nil,
            neighbours: AudioSync.neighbours(of: clip, in: now), speed: 1, sourceIn: sourceIn,
            linked: clip.linked, partner: AudioSync.partner(of: clip, in: now))
    }
    func plan(_ movers: [AudioSync.Reading]) -> AudioSync.Plan {
        AudioSync.plan(
            AudioSync.Input(
                readings: [reading(m, heard, video: true)] + movers, problems: [], anchor: m,
                fps: fps))
    }
    /// The plan as a row reads it; its ops applied to the project, and where each clip is then.
    func told(_ plan: AudioSync.Plan) -> [String: Any] {
        switch plan {
        case .refused(let problems):
            return ["refused": problems.map(\.description), "clips": placed()]
        case .planned(_, let synced, let ops):
            let before = doc.project
            if !ops.isEmpty { doc.performGroupedEdit("Synchronize Audio", ops) }
            return [
                "ops": ops.map(\.name), "applied": doc.project !== before, "clips": placed(),
                "rows": synced.map { row in
                    ["clip": Int(row.clip), "start": row.start, "trimmed": row.trimmed,
                     "delta": row.delta, "speed": row.speed,
                     "follow": row.follow.map {
                         ["clip": Int($0.clip), "start": $0.start, "trimmed": $0.trimmed] as Any
                     } ?? NSNull()] as [String: Any]
                },
            ]
        }
    }
    /// {clip: [start, in, duration, linked or 0]}
    func placed() -> [String: [Int]] {
        var out: [String: [Int]] = [:]
        for clip in now.clips {
            var sourceIn: Ticks = -1
            if case .media(_, let from, _) = clip.source { sourceIn = from }
            let name = clip.id == v ? "picture" : clip.id == sound ? "sound"
                : clip.id == m ? "anchor" : "other"
            out[name] = [Int(clip.start), Int(sourceIn), Int(clip.duration), Int(clip.linked ?? 0)]
        }
        return out
    }
}
/// The anchor's file, 10 s; `early` and `late` hear it about 0.96 s later and sooner.
let heard = noise(625, seed: 11)
let early = shifted(heard, by: -60, seed: 12)
let late = shifted(heard, by: 60, seed: 13)
/// Heard 5 s sooner.
let later = shifted(heard, by: 313, seed: 14)

// MARK: - K, the detached pair

let kRows: [(String, () -> [String: Any])] = [
    ("K1", {
        let s = Stage()
        s.pair(at: 3)
        let other = s.place(1, on: 0, at: 20)
        let free = AudioSync.partner(of: s.clip(s.sound), in: s.now)
        s.edit(.setTrack(track: s.clip(s.v).track, locked: true))
        return [
            "partner": free.map { [Int($0.clip), Int($0.start), Int($0.end)] } ?? [],
            "want": [Int(s.v), Int(T(3)), Int(T(13))],
            "neighbours": free?.neighbours.map { Int($0.clip) } ?? [], "other": Int(other),
            "locked": AudioSync.partner(of: s.clip(s.sound), in: s.now) == nil,
            "unlinked": AudioSync.partner(of: s.clip(s.m), in: s.now) == nil,
        ]
    }),
    // The sound starts 2 s after its picture, and has to move by more than the picture's start.
    ("K2", {
        let s = Stage()
        s.pair(at: 3)
        s.edit(.trimStart(clip: s.sound, to: T(5), alone: true))
        return s.told(s.plan([s.reading(s.sound, early)]))
    }),
    ("K3", {
        func at(_ end: Ticks) -> [String: Any] {
            let s = Stage()
            s.pair(at: 14)
            let w = s.place(1, on: 0, at: 0)
            s.edit(.trimEnd(clip: w, to: end))
            var told = s.told(s.plan([s.reading(s.sound, late)]))
            told["names"] = [Int(s.sound), Int(s.v), Int(w)]
            told["transition"] = s.clip(s.v).transitionIn != nil
            return told
        }
        return ["over": at(T(1)), "touching": at(29 * frame)]
    }),
    ("K4", {
        func both(at start: Double, _ features: [Float]) -> [String: Any] {
            let s = Stage()
            s.pair(at: start)
            // A picture has no sound of its own until an agent turns it on.
            var told = s.told(
                s.plan([s.reading(s.sound, features), s.reading(s.v, features, video: true)]))
            told["names"] = [Int(s.sound), Int(s.v)]
            return told
        }
        return ["moving": both(at: 3, early), "still": both(at: 0, heard)]
    }),
    // Two moves that land on each other on the picture's track, and on neither's old place.
    ("K5", {
        let s = Stage()
        s.pair(at: 20)
        let q = s.place(1, on: 0, at: 40)
        var told = s.told(s.plan([s.reading(s.sound, late), s.reading(q, heard)]))
        told["names"] = [Int(s.v), Int(q)]
        return told
    }),
    ("K6", {
        // 200 s of sound; the mover's clock runs 1000 ppm fast.
        let s = Stage()
        s.pair(at: 3)
        let c = 4_000.0
        let anchor = bumps(count: 12_500, k: 1, c: 0)
        let mover = bumps(count: 9_000, k: 1.001, c: c)
        func plan(_ linked: UInt32?) -> AudioSync.Plan {
            AudioSync.plan(
                AudioSync.Input(
                    readings: [
                        AudioSync.Reading(
                            clip: s.m, media: 1, trackIndex: 0, start: T(100), end: T(300),
                            zero: T(100), hasVideo: true, samples: [], features: anchor,
                            speech: nil, neighbours: [], speed: 1, sourceIn: 0),
                        AudioSync.Reading(
                            clip: s.sound, media: 2, trackIndex: 1, start: 0, end: T(144), zero: 0,
                            hasVideo: false, samples: [], features: mover, speech: nil,
                            neighbours: [], speed: 1, sourceIn: 0, linked: linked),
                    ], problems: [], anchor: nil, fps: fps))
        }
        func told(_ plan: AudioSync.Plan) -> [String: Any] {
            guard case .planned(_, let synced, let ops) = plan, let row = synced.first else {
                return ["plan": "\(plan)"]
            }
            var note = "", drift = 0.0, applied = false
            switch row.correction {
            case .apply: applied = true
            case .leave(let said): note = said ?? ""
            }
            if case .measured(let fit) = row.drift { drift = fit.milliseconds }
            let notice = AudioSync.notice(synced, in: s.now)
            return [
                "applied": applied, "note": note, "drift": drift, "speed": row.speed,
                "ops": ops.map(\.name), "held": Int(row.heldByLink ?? 0), "delta": row.delta,
                "duration": row.duration, "notice": notice?.text ?? "",
            ]
        }
        return ["linked": told(plan(s.v)), "free": told(plan(nil)),
                "names": [Int(s.sound), Int(s.v)]]
    }),
    ("K7", {
        func ending(_ end: Ticks) -> [String: Any] {
            let s = Stage()
            s.pair(at: 3)
            s.edit(.trimStart(clip: s.sound, to: T(5), alone: true),
                   .trimEnd(clip: s.v, to: end, alone: true))
            var told = s.told(s.plan([s.reading(s.sound, early)]))
            told["names"] = [Int(s.sound), Int(s.v)]
            return told
        }
        return ["gone": ending(T(4) - frame), "one": ending(T(4))]
    }),
    ("K8", {
        let s = Stage()
        s.pair(at: 3)
        s.edit(.trimStart(clip: s.sound, to: T(5), alone: true),
               .setTrack(track: s.clip(s.v).track, locked: true))
        return s.told(s.plan([s.reading(s.sound, early)]))
    }),
    ("K9", {
        let s = Stage()
        s.pair(at: 3)
        return s.told(s.plan([s.reading(s.sound, early)]))
    }),
    ("K10", {
        // Weak: the words of a move that trims both halves.
        let row = AudioSync.Synced(
            clip: 9, media: 1, lag: 0, coarseLag: 0, refinement: nil, delta: -T(4), start: 0,
            confidence: 5, search: .played, chosenBy: .placement, matchedOn: .sound,
            candidates: [], drift: .notMeasured("no"), speed: 1, duration: T(6),
            correction: .leave(note: nil), trimmed: T(1),
            follow: AudioSync.Follow(clip: 8, start: 0, trimmed: T(2)))
        return ["question": AudioSync.weakQuestion([row], anchor: 1, names: [:]).message]
    }),
    // The picture and its sound on one track, one after the other: they move as one.
    ("K11", {
        func moved(by shift: Int) -> [String: Any] {
            let s = Stage()
            s.pair(at: 3)
            s.edit(.trimEnd(clip: s.v, to: T(5), alone: true),
                   .trimStart(clip: s.sound, to: T(5), alone: true))
            s.edit(.moveClip(clips: [s.sound], delta: 0, track: s.clip(s.v).track))
            var told = s.told(s.plan([s.reading(s.sound, shifted(heard, by: shift, seed: 15))]))
            told["track"] = s.clip(s.v).track == s.clip(s.sound).track
            return told
        }
        return ["later": moved(by: 213), "earlier": moved(by: 162)]
    }),
    // A half that has to lose its head, and dissolves into the next clip on its track.
    ("K12", {
        func dissolving(_ sound: Bool, by overlap: Double) -> [String: Any] {
            let s = Stage()
            s.pair(at: 3)
            if sound {
                s.edit(.trimStart(clip: s.v, to: T(5), alone: true),
                       .trimEnd(clip: s.sound, to: T(8), alone: true))
            } else {
                s.edit(.trimStart(clip: s.sound, to: T(5), alone: true),
                       .trimEnd(clip: s.v, to: T(5), alone: true))
            }
            let half = sound ? s.sound : s.v
            let before = Set(s.now.clips.map(\.id))
            s.edit(.addClip(track: s.clip(half).track, media: s.now.media[1].id,
                            at: T((sound ? 8 : 5) - overlap)))
            let next = s.now.clips.map(\.id).first { !before.contains($0) }!
            var told = s.told(s.plan([s.reading(s.sound, early)]))
            told["names"] = [Int(s.sound), Int(s.v), Int(next)]
            return told
        }
        return ["picture": dissolving(false, by: 1), "sound": dissolving(true, by: 2.4),
                "short": dissolving(false, by: 0.5)]
    }),
    // The picture would land where another clip of the command stands.
    ("K13", {
        let s = Stage()
        s.pair(at: 14)
        let q = s.place(1, on: 0, at: 0)
        var told = s.told(s.plan([s.reading(s.sound, late), s.reading(q, later)]))
        told["names"] = [Int(s.sound), Int(s.v), Int(q)]
        return told
    }),
    // A drift whose correction shortens a clip that has a transition out of the one before it.
    ("K14", {
        let anchor = bumps(count: 12_500, k: 1, c: 0)
        let mover = bumps(count: 9_000, k: 0.999, c: 4_000)
        func after(_ overlap: Double) -> [String: Any] {
            let plan = AudioSync.plan(
                AudioSync.Input(
                    readings: [
                        AudioSync.Reading(
                            clip: 1, media: 1, trackIndex: 0, start: T(400), end: T(600),
                            zero: T(400), hasVideo: true, samples: [], features: anchor,
                            speech: nil, neighbours: [], speed: 1, sourceIn: 0),
                        AudioSync.Reading(
                            clip: 2, media: 2, trackIndex: 1, start: T(200), end: T(344),
                            zero: T(200), hasVideo: false, samples: [], features: mover,
                            speech: nil,
                            neighbours: [.init(clip: 3, start: 0, end: T(200 + overlap))],
                            speed: 1, sourceIn: 0),
                    ], problems: [], anchor: nil, fps: fps))
            switch plan {
            case .refused(let problems): return ["refused": problems.map(\.description)]
            case .planned(_, let synced, let ops):
                return ["ops": ops.map(\.name), "duration": synced[0].duration]
            }
        }
        return ["limit": after(72), "less": after(60)]
    }),
]
for (row, body) in kRows where wanted.contains(row) { say(row, body()) }

// MARK: - C, the caches

func media(_ url: URL, _ id: UInt32, seconds: Double) -> MediaSnapshot {
    MediaSnapshot(id: id, path: url.path, kind: .audio, duration: T(seconds), hasVideo: false,
                  hasAudio: true)
}

if wanted.contains("C1") {
    let asset = AVURLAsset(url: shortFile)
    let track = asset.tracks(withMediaType: .audio)[0]
    let range = track.timeRange
    let packet = MediaImporter.packetSeconds(track.formatDescriptions as! [CMFormatDescription])
    func decoded() -> (MediaImporter.PeakBuckets, Double, AVAssetReader.Status) {
        let reader = try! AVAssetReader(asset: asset)
        let output = AVAssetReaderTrackOutput(
            track: track,
            outputSettings: [
                AVFormatIDKey: kAudioFormatLinearPCM, AVLinearPCMBitDepthKey: 32,
                AVLinearPCMIsFloatKey: true, AVLinearPCMIsBigEndianKey: false,
                AVLinearPCMIsNonInterleaved: false,
            ])
        reader.add(output)
        reader.startReading()
        var buckets = MediaImporter.PeakBuckets(duration: T(2.4386))
        var end = 0.0
        while let sample = output.copyNextSampleBuffer() {
            _ = buckets.add(sample)
            end = CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(sample))
                + Double(CMSampleBufferGetNumSamples(sample)) / 44_100
        }
        return (buckets, end, reader.status)
    }
    let (buckets, end, status) = decoded()
    let short = CMTimeGetSeconds(range.end) - end
    func time(_ seconds: Double) -> CMTime { CMTime(seconds: seconds, preferredTimescale: 44_100) }
    let inside = CMTimeRange(start: time(0.5), end: time(1))
    let longer = CMTimeRange(start: .zero, end: time(end + 2 * packet + 0.001))
    let folder = scratch.appendingPathComponent("finish", isDirectory: true)
    func publishes(_ status: AVAssetReader.Status) -> Bool {
        MediaImporter.finishPeaks(
            buckets, status: status, expectedRanges: [range], packet: packet,
            for: media(shortFile, 1, seconds: 2.4386),
            stamp: MediaImporter.CacheStamp.stamp(
                for: media(shortFile, 1, seconds: 2.4386), url: shortFile),
            into: folder)
    }
    let failed = publishes(.failed)
    say("C1", [
        "completed": status == .completed, "shortFrames": (short * 44_100).rounded(),
        "packetFrames": (packet * 44_100).rounded(), "without": buckets.covers([range]),
        "with": buckets.covers([range], packet: packet),
        "earlierEnd": buckets.covers([range, inside], packet: packet),
        "lastEnd": buckets.covers([inside, range], packet: packet),
        "twoPackets": buckets.covers([longer], packet: packet),
        "failedReader": failed, "publishes": publishes(.completed),
    ])
}
if wanted.contains("C2") {
    func packets(_ url: URL) -> Double {
        let formats = AVURLAsset(url: url).tracks(withMediaType: .audio)[0].formatDescriptions
        return MediaImporter.packetSeconds(formats as! [CMFormatDescription])
    }
    var opus = AudioStreamBasicDescription(
        mSampleRate: 48_000, mFormatID: kAudioFormatOpus, mFormatFlags: 0, mBytesPerPacket: 0,
        mFramesPerPacket: 0, mBytesPerFrame: 0, mChannelsPerFrame: 1, mBitsPerChannel: 0,
        mReserved: 0)
    var made: CMFormatDescription?
    CMAudioFormatDescriptionCreate(
        allocator: nil, asbd: &opus, layoutSize: 0, layout: nil, magicCookieSize: 0,
        magicCookie: nil, extensions: nil, formatDescriptionOut: &made)
    say("C2", ["aac": packets(shortFile) * 44_100, "pcm": packets(toneFile) * 48_000,
               "opus": MediaImporter.packetSeconds([made!])])
}

/// A document holding one clip of each file, its cache passes run by the app's own door.
if wanted.contains("C3") || wanted.contains("C4") {
    let doc = ProjectDocument()
    doc.performGroupedEdit("Tracks", [.addTrack(index: 1), .addTrack(index: 2)])
    func descriptor(_ url: URL, _ seconds: Double) -> ReelOp {
        .addMedia(descriptor: MediaDescriptor(
            path: url.path, kind: .audio, duration: T(seconds), hasVideo: false, hasAudio: true))
    }
    doc.performGroupedEdit(
        "Media", [descriptor(shortFile, 2.4386), descriptor(corruptFile, 10)])
    let snapshot = doc.project.snapshot
    let short = snapshot.media[0].id, corrupt = snapshot.media[1].id
    doc.performGroupedEdit("Clips", [
        .addClip(track: snapshot.tracks[0].id, media: short, at: 0),
        .addClip(track: snapshot.tracks[1].id, media: corrupt, at: 0),
    ])
    let bad = doc.project.snapshot.clips.first { $0.track == snapshot.tracks[1].id }!.id
    // A gate waits for the clip's loudness, and an export for the gate's level.
    doc.performGroupedEdit(
        "Gate", [.setAudio(clips: [bad], patch: AudioPatch(gate: .some(GateProps())))])
    var posts: [String] = []
    let token = NotificationCenter.default.addObserver(
        forName: .mediaCacheDidChange, object: nil, queue: .main
    ) { note in
        if note.userInfo?[MediaImporter.mediaIDKey] as? UInt32 == corrupt {
            posts.append(note.userInfo?[MediaImporter.cacheKindKey] as? String ?? "?")
        }
    }
    func told() -> [String: Any] {
        [
            "loudness": AudioNormalize.readLoudness(from: doc, clips: [bad])?.problems.map(\.reason) ?? [],
            "peak": AudioNormalize.read(from: doc, clips: [bad])?.problems.map(\.reason) ?? [],
            "enhance": AudioEnhance.read(from: doc, clips: [bad])?.problems.map(\.reason) ?? [],
            "sync": AudioSync.read(from: doc, clips: [bad], anchor: nil)?.problems.map(\.reason) ?? [],
            "silence": SilenceDetector.read(from: doc)?.unreadable.sorted().map { Int($0) } ?? [],
            "pending": SilenceDetector.read(from: doc)?.pendingMedia.map { Int($0) } ?? [],
            "duck": [DuckSpeech.problem(
                for: [doc.project.snapshot.clip(bad)!], in: doc.project.snapshot,
                cacheDirectory: doc.cacheDirectory) ?? ""],
            "hide": [DuckSpeech.problem(
                forMedia: corrupt, in: doc.project.snapshot,
                cacheDirectory: doc.cacheDirectory) ?? ""],
            "typing": ["\(SpeedUpTyping.speech(for: [corrupt], in: doc.project.snapshot, cacheDirectory: doc.cacheDirectory, available: true, isCurrent: { _ in false }))"],
            "export": "\(AudioDynamicsLevels.shared.wait(for: [bad], in: doc.project, cache: doc.cacheDirectory, timeout: 0.3, cancelled: { false }))",
            "unread": doc.soundUnread(corrupt),
        ]
    }
    doc.generateCaches()
    let cache = doc.cacheDirectory!
    let landed = waitUntil(20) {
        MediaImporter.loadPeaks(for: short, in: cache) != nil
            && MediaImporter.loadLoudness(for: short, in: cache) != nil
    }
    say("C3", ["landed": landed, "unread": doc.soundUnread(short)])
    if wanted.contains("C4") {
        // Past the first attempt and before the retries are over.
        _ = waitUntil(4) { false }
        let during = told()
        let gave = waitUntil(40) { doc.soundUnread(corrupt) }
        _ = waitUntil(0.5) { false }
        let after = told(), posted = posts
        doc.generateCaches()
        let again = doc.soundUnread(corrupt)
        say("C4", ["during": during, "gave": gave, "after": after, "posts": posted,
                   "again": again, "corrupt": Int(corrupt)])
    }
    NotificationCenter.default.removeObserver(token)
}

/// A healthy file in a package whose cache cannot be written, and a file given up on whose package
/// then moves: the real document at each home.
func opened(_ file: URL, at home: URL) -> (ProjectDocument, UInt32) {
    let doc = ProjectDocument()
    doc.performGroupedEdit(
        "Media",
        [.addMedia(descriptor: MediaDescriptor(
            path: file.path, kind: .audio, duration: T(10), hasVideo: false, hasAudio: true))])
    doc.fileURL = home
    return (doc, doc.project.snapshot.media[0].id)
}
if wanted.contains("C5") {
    let files = FileManager.default
    func tried(writable: Bool) -> [String: Any] {
        let home = scratch.appendingPathComponent(writable ? "open.framejob" : "shut.framejob")
        let cache = home.appendingPathComponent("cache")
        try? files.createDirectory(at: cache, withIntermediateDirectories: true)
        if !writable { try? files.setAttributes([.posixPermissions: 0o555], ofItemAtPath: cache.path) }
        let (doc, media) = opened(toneFile, at: home)
        doc.generateCaches()
        let ended = waitUntil(80) { !MediaImporter.CacheLedger.shared.passRunning(for: media, cacheDir: cache) }
        let landed = MediaImporter.loadLoudness(for: media, in: cache) != nil
        try? files.setAttributes([.posixPermissions: 0o755], ofItemAtPath: cache.path)
        return ["ended": ended, "landed": landed, "unread": doc.soundUnread(media)]
    }
    say("C5", ["shut": tried(writable: false), "open": tried(writable: true)])
}
if wanted.contains("C6") {
    let first = scratch.appendingPathComponent("first.framejob")
    let second = scratch.appendingPathComponent("second.framejob")
    for home in [first, second] {
        try? FileManager.default.createDirectory(at: home, withIntermediateDirectories: true)
    }
    let (doc, media) = opened(corruptFile, at: first)
    doc.startGraphicStore()
    doc.generateCaches()
    let gave = waitUntil(25) { doc.soundUnread(media) }
    doc.fileURL = second
    let moved = doc.soundUnread(media)
    let again = waitUntil(25) { doc.soundUnread(media) }
    // Another project's pass over the same file leaves this one's answer alone.
    let (other, theirs) = opened(corruptFile, at: scratch.appendingPathComponent("other.framejob"))
    other.generateCaches()
    say("C6", ["gave": gave, "moved": moved, "again": again, "still": doc.soundUnread(media),
               "theirs": other.soundUnread(theirs)])
    doc.stopGraphicStore()
}

if wanted.contains("C7") {
    // An untitled project saved for the first time while its passes run.
    let home = scratch.appendingPathComponent("saved.framejob")
    try? FileManager.default.createDirectory(at: home, withIntermediateDirectories: true)
    let doc = ProjectDocument()
    doc.performGroupedEdit(
        "Media",
        [.addMedia(descriptor: MediaDescriptor(
            path: toneFile.path, kind: .audio, duration: T(10), hasVideo: false, hasAudio: true))])
    let media = doc.project.snapshot.media[0].id
    doc.startGraphicStore()
    let before = doc.cacheDirectory!
    doc.generateCaches()
    doc.fileURL = home
    let cache = home.appendingPathComponent("cache")
    let landed = waitUntil(30) { MediaImporter.loadSpeech(for: media, in: cache) != nil }
    say("C7", ["moved": before != doc.cacheDirectory, "landed": landed])
    doc.stopGraphicStore()
}
if wanted.contains("C9") {
    // A package moved in the middle of its passes.
    let first = scratch.appendingPathComponent("from.framejob")
    let second = scratch.appendingPathComponent("to.framejob")
    try? FileManager.default.createDirectory(at: first, withIntermediateDirectories: true)
    let (doc, media) = opened(toneFile, at: first)
    doc.startGraphicStore()
    doc.generateCaches()
    let old = first.appendingPathComponent("cache"), new = second.appendingPathComponent("cache")
    // The waveform has landed, and the sound features and the speech are still to come.
    let begun = waitUntil(20) { MediaImporter.loadPeaks(for: media, in: old) != nil }
    let during = MediaImporter.CacheLedger.shared.passRunning(for: media, cacheDir: old)
    try? FileManager.default.moveItem(at: first, to: second)
    doc.fileURL = second
    let ended = waitUntil(60) {
        !MediaImporter.CacheLedger.shared.passRunning(for: media, cacheDir: old)
            && MediaImporter.loadSpeech(for: media, in: new) != nil
    }
    say("C9", ["begun": begun, "during": during, "ended": ended,
               "remade": FileManager.default.fileExists(atPath: first.path)])
    doc.stopGraphicStore()
}
if wanted.contains("C8") {
    // `speed_up_typing` asked every 2 s, as its answer says to.
    let home = scratch.appendingPathComponent("asked.framejob")
    try? FileManager.default.createDirectory(at: home, withIntermediateDirectories: true)
    let (doc, media) = opened(corruptFile, at: home)
    let began = Date()
    var asked = 0
    while !doc.soundUnread(media), Date().timeIntervalSince(began) < 50 {
        doc.generateCachesUnlessRunning()
        asked += 1
        _ = waitUntil(2) { false }
    }
    say("C8", ["asked": asked, "unread": doc.soundUnread(media)])
}

if wanted.contains("P1") {
    let run = scratch.appendingPathComponent("run-cache"), home = scratch.appendingPathComponent("home")
    let options = TranscriptOptions(
        speechModels: TranscriptOptions.shippedModels, languageCode: nil, speakerLabels: false,
        keytermsPrompt: [])
    let header = MediaTranscript.Header(
        provider: MediaTranscript.provider, transcriptID: "t", requested: options,
        speechModelUsed: "universal-3-5-pro", languageCode: "en", languageConfidence: nil,
        audioDuration: 10, extractedSeconds: 10, uploadedFormat: "flac", audioTrackStartMs: 0,
        fetchedAt: "2026-10-22T00:00:00Z", remoteDeleted: true)
    let record = MediaSnapshot(
        id: 3, path: toneFile.path, kind: .audio, duration: T(10), hasVideo: false, hasAudio: true)
    let file = try! MediaTranscript.File(header: header, wordsJSON: Data("[]".utf8))
    /// Another transcript of the same media, fetched at `at`.
    func another(at: String, deleted: Bool) -> MediaTranscript.File {
        try! MediaTranscript.File(
            header: MediaTranscript.Header(
                provider: MediaTranscript.provider, transcriptID: "other", requested: options,
                speechModelUsed: "universal-3-5-pro", languageCode: "en", languageConfidence: nil,
                audioDuration: 10, extractedSeconds: 10, uploadedFormat: "flac",
                audioTrackStartMs: 0, fetchedAt: at, remoteDeleted: deleted),
            wordsJSON: Data("[]".utf8))
    }
    let source = MediaImporter.CacheStamp.stamp(for: record, url: toneFile)!
    let stamp = TranscriptStamp(source: source, options: options)
    _ = MediaTranscript.write(file, for: 3, in: run)
    _ = MediaTranscript.writeStamp(stamp, for: 3, in: run)
    func said(
        _ report: CloudTranscriber.Report, to now: URL?,
        stamp: MediaImporter.CacheStamp? = MediaImporter.CacheStamp.stamp(for: record, url: toneFile)
    ) -> String {
        AgentServer.paidThenStale(report, from: run, to: now) { _ in stamp }
    }
    /// What a folder that holds `there` holds after a run's transcript is carried to it.
    func after(_ there: MediaTranscript.File, _ name: String) -> String {
        let folder = scratch.appendingPathComponent(name)
        _ = MediaTranscript.write(there, for: 3, in: folder)
        _ = MediaTranscript.writeStamp(stamp, for: 3, in: folder)
        let kept = MediaTranscript.carry(3, from: run, to: folder)
        return "\(MediaTranscript.read(for: 3, in: folder)?.header.transcriptID ?? "") \(kept)"
    }
    func report(kept: Bool, deleted: Bool = true) -> CloudTranscriber.Report {
        var report = CloudTranscriber.Report()
        report.uploaded = [
            .init(media: 3, speechModelUsed: nil, languageCode: nil, languageConfidence: nil,
                  audioSeconds: 112, format: .flac, transcriptWritten: kept, stampWritten: kept,
                  remoteDeleted: deleted)
        ]
        return report
    }
    var refused = CloudTranscriber.Report()
    refused.refusedUndeleted = [7]
    let moved = said(report(kept: true), to: home)
    say("P1", [
        "cached": said(CloudTranscriber.Report(), to: run), "kept": said(report(kept: true), to: run),
        "lost": said(report(kept: false), to: run),
        "owed": said(report(kept: true, deleted: false), to: run),
        "moved": moved, "carried": MediaTranscript.read(for: 3, in: home) != nil
            && MediaTranscript.readStamp(for: 3, in: home) == stamp,
        "relinked": said(
            report(kept: true), to: run,
            stamp: MediaImporter.CacheStamp.stamp(for: record, url: shortFile)),
        "newer": after(another(at: "2026-11-01T00:00:00Z", deleted: true), "newer"),
        "owing": after(another(at: "2026-10-01T00:00:00Z", deleted: false), "owing"),
        "older": after(another(at: "2026-10-01T00:00:00Z", deleted: true), "older"),
        "nowhere": said(report(kept: true), to: nil), "refused": said(refused, to: run),
    ])
}
