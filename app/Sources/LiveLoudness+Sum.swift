import Foundation

/// One composition track: its chunks not yet summed and how far it has
/// delivered since the reset.
final class LiveLoudnessLane {
    let track: LevelMeterTrack
    var pending: [MixChunk] = []
    var end: Int64?
    /// Where its last chunk ended, whether summed or not; kept across a
    /// reset (but an overrun's), so a chunk that continues it is not a move.
    var stream: Int64?
    /// Frames dropped while awaiting its move; nil when not awaiting.
    var awaiting: Int64?
    /// Stopped, and no audio delivered since: what continues its stream is a
    /// resume wherever the sum stood (spec §11 AU-161).
    var resuming = false
    /// The timeline its last few chunks of audio covered, 0 for one at ×1
    /// (AU-170): the player goes on at a slow clip's pace past its end, until
    /// what it holds ready is played.
    private var lumps: [Int64] = []
    var lump: Int64 { lumps.max() ?? 0 }

    func note(_ chunk: MixChunk) {
        lumps.append(chunk.retimed ? Int64(chunk.frames) : 0)
        if lumps.count > Self.lumpsKept { lumps.removeFirst() }
    }

    static let lumpsKept = 8
    private var spanRate = 0
    private var spanFrames: [Range<Int64>] = []

    /// `lump` is the longest one of the build this one replaces, so an edit made
    /// while a slow clip plays is judged by how far that clip had run ahead.
    init(_ track: LevelMeterTrack, lump: Int64 = 0) {
        self.track = track
        lumps = [lump]
    }

    /// Its `sounding` spans on the frame grid: f is in one when f's tick
    /// (`f·600000/rate`, rounded down) is.
    func spans(rate: Int) -> [Range<Int64>] {
        if rate != spanRate {
            spanRate = rate
            spanFrames = track.sounding.map { LiveLoudness.frames($0, rate: rate) }
        }
        return spanFrames
    }

    /// The first frame at or after `f` this track sounds at, or nil.
    func firstSounding(from f: Int64, rate: Int) -> Int64? {
        spans(rate: rate).filter { $0.upperBound > f }.map { max($0.lowerBound, f) }.min()
    }

    func sounds(in range: Range<Int64>, rate: Int) -> Bool {
        !range.isEmpty && spans(rate: rate).contains { $0.overlaps(range) }
    }
}

/// `LiveLoudness`'s sum (road map "audio" AP7, spec §11 AU-70, AU-72): what a
/// drained chunk does to the measurement, and the frame-by-frame sum. Its own
/// file under the 400-line rule; the state it reads is `LiveLoudness`'s.
extension LiveLoudness {
    /// [⌈a·rate/600000⌉, ⌈b·rate/600000⌉): the frames whose ticks fall in `span`.
    static func frames(_ span: Range<Ticks>, rate: Int) -> Range<Int64> {
        func up(_ t: Ticks) -> Int64 {
            let n = t * Int64(rate)
            return n >= 0 ? (n + ReelTime.perSecond - 1) / ReelTime.perSecond : n / ReelTime.perSecond
        }
        let low = up(span.lowerBound)
        return low..<max(low, up(span.upperBound))
    }

    /// A chunk MOVES its track when it continues neither the track's own
    /// stream (what it delivered last, kept across resets) nor what it
    /// delivered to the measurement; a new track's first chunk moves only
    /// while a measurement is running. With no move, every chunk is summed.
    /// Otherwise the chunks before each track's first move are summed, then
    /// the moves are asked the reset rule. On a jump, or on a move with no
    /// measurement running, each track keeps what follows its own last move
    /// (the new position) and a track with none is AWAITING: the player
    /// hands each track a buffer or two of the old position after a seek or
    /// a play from elsewhere, so what continues its old stream is dropped
    /// until it moves, for at most `stallLag` of frames.
    ///
    /// A MARK (the player's filler, AU-161: a position and a length, no
    /// samples) is asked all of this as the chunk of silence it used to be:
    /// it moves or continues its track, and what follows continues its
    /// length. It is summed nowhere, so a measurement that begins at a mark
    /// begins at the first frame of audio after it. After a stop, a track's
    /// audio that continues its stream is a resume, not a move, however far
    /// the stop left the sum behind it.
    func admit(_ drained: [(lane: LiveLoudnessLane, chunks: [MixChunk])], rate: Int, now: TimeInterval) {
        var items: [(lane: LiveLoudnessLane, chunks: [MixChunk], first: Int?, last: Int?)] = []
        for (lane, all) in drained where !all.isEmpty {
            var chunks: [MixChunk] = []
            var first: Int?
            var last: Int?
            var end = lane.end
            for chunk in all {
                let moved = lane.stream.map {
                    !continues(chunk.start, after: $0, rate: rate)
                        || (!lane.resuming
                            && end.map { !continues(chunk.start, after: $0, rate: rate) } ?? false)
                } ?? (reached.map { !opens(chunk.start, at: $0, rate: rate) } ?? false)
                lane.stream = chunk.streamEnd
                end = chunk.streamEnd
                if chunk.frames > 0 {
                    lane.resuming = false
                    lane.note(chunk)
                }
                if let dropped = lane.awaiting {
                    if !moved, dropped < Self.frames(Self.stallLag, rate) {
                        lane.awaiting = dropped + Int64(chunk.frames + chunk.filler)
                        continue
                    }
                    lane.awaiting = nil
                }
                if moved {
                    first = first ?? chunks.count
                    last = chunks.count
                }
                chunks.append(chunk)
            }
            items.append((lane, chunks, first, last))
        }
        let moves = items.filter { $0.first != nil }
        guard !moves.isEmpty else {
            for item in items {
                for chunk in item.chunks { enqueue(chunk, to: item.lane, rate: rate) }
            }
            advance(rate: rate, now: now)
            return
        }
        let fresh = reached == nil
        if !fresh {
            for item in items {
                for chunk in item.chunks[..<(item.first ?? item.chunks.count)] {
                    enqueue(chunk, to: item.lane, rate: rate)
                }
            }
            advance(rate: rate, now: now)
        }
        if fresh || moves.contains(where: { isJump($0.chunks[$0.first ?? 0].start, rate: rate) }) {
            if !fresh { reset(.jump) }
            // A track that has delivered since the reset (a mark in an
            // earlier tick, with the sum not begun) has moved already: it
            // is not put back to awaiting, and what it hands over now is kept.
            let moved = Set(moves.map { ObjectIdentifier($0.lane) })
            for lane in allLanes where !moved.contains(ObjectIdentifier(lane)) && lane.end == nil {
                lane.awaiting = 0
            }
            for item in items where item.first == nil && item.lane.end != nil {
                for chunk in item.chunks { enqueue(chunk, to: item.lane, rate: rate) }
            }
            for item in moves {
                for chunk in item.chunks[(item.last ?? 0)...] {
                    enqueue(chunk, to: item.lane, rate: rate)
                }
            }
        } else {
            for item in moves {
                for chunk in item.chunks[(item.first ?? 0)...] {
                    enqueue(chunk, to: item.lane, rate: rate)
                }
            }
        }
        advance(rate: rate, now: now)
    }

    /// Whether a track's FIRST chunk joins the measurement where it stands
    /// (AU-170). Beside a slow clip the sum runs seconds ahead of the playhead,
    /// so a track that starts a little after it, or a rebuild's that starts
    /// behind it, has not moved. With no slow clip a first chunk is a move, as
    /// it was.
    func opens(_ start: Int64, at reached: Int64, rate: Int) -> Bool {
        lead > 0 && start >= reached - Self.frames(Self.behindTolerance, rate) - lead
            && start <= reached + Self.frames(Self.stallLag, rate) + lead
    }

    /// The stop cleared the sound the player held (spec §11 AU-171), so each
    /// track goes on from the playhead, `t`, and not from the end of what it
    /// had delivered. Its stream is wound back there, or to where it next
    /// sounds, and what follows is asked the rules as after any stop; none has
    /// old sound left to wait out. With nothing measured no track has a stream
    /// to go on from. Nothing is wound back when the playhead is further
    /// behind the sum than a track can run ahead: a seek back just before the
    /// stop, whose sound the meter never had, and the next play is the jump it
    /// was.
    func restarts(at t: Ticks) {
        guard let rate, let reached else {
            for lane in allLanes { lane.stream = nil }
            return
        }
        let from = Self.frames(t..<t, rate: rate).lowerBound
        guard from >= reached - Self.frames(Self.stallLag, rate) - lead - lump else { return }
        for lane in allLanes {
            // A block on its way as the stop came is the old stream's, never heard.
            _ = lane.track.sink.ring.drain()
            lane.awaiting = nil
            if let stream = lane.stream, let owed = lane.firstSounding(from: from, rate: rate) {
                lane.stream = min(stream, owed)
            }
        }
    }

    func continues(_ start: Int64, after end: Int64, rate: Int) -> Bool {
        start >= end - Self.frames(Self.behindTolerance, rate)
            && start <= end + Self.frames(Self.aheadTolerance, rate)
    }

    /// AU-72's rule against the frame the sum reached.
    func isJump(_ start: Int64, rate: Int) -> Bool {
        guard let at = reached else { return false }
        if start < at - Self.frames(Self.behindTolerance, rate) { return true }
        guard start > at + Self.frames(Self.aheadTolerance, rate) else { return false }
        return allLanes.contains { $0.sounds(in: at..<start, rate: rate) }
    }

    static func frames(_ seconds: Double, _ rate: Int) -> Int64 {
        Int64((seconds * Double(rate)).rounded())
    }

    func enqueue(_ chunk: MixChunk, to lane: LiveLoudnessLane, rate: Int) {
        var chunk = chunk
        if let end = lane.end, chunk.start < end {
            if chunk.start + Int64(rate / 100) < end {
                // A restart behind its own delivery: what was pending was
                // rendered for a position the player left.
                lane.pending = []
                lane.end = nil
            } else {
                chunk = Self.dropping(chunk, before: end)
            }
        }
        lane.end = max(lane.end ?? chunk.end, chunk.end)
        // A mark ends here: the track has delivered TO its frame, nothing past it.
        guard chunk.frames > 0 else { return }
        if let reached {
            // Frames the sum already passed are not summed again.
            guard chunk.end > reached else { return }
        }
        lane.pending.append(chunk)
    }

    static func dropping(_ chunk: MixChunk, before frame: Int64) -> MixChunk {
        let skip = Int(min(max(0, frame - chunk.start), Int64(chunk.frames)))
        return MixChunk(
            start: chunk.start + Int64(skip), frames: chunk.frames - skip,
            channels: chunk.channels, sampleRate: chunk.sampleRate,
            left: Array(chunk.left[skip...]),
            right: chunk.channels == 2 ? Array(chunk.right[skip...]) : [], filler: chunk.filler)
    }

    /// Sums every frame every waited-on track has delivered past.
    func advance(rate: Int, now: TimeInterval) {
        let all = allLanes
        if reached == nil {
            guard let first = all.flatMap(\.pending).map(\.start).min() else { return }
            reached = first
        }
        guard let at = reached, let meter else { return }
        let leading = all.compactMap(\.end).max() ?? at
        var limit = leading
        for lane in all {
            let delivered = lane.end ?? at
            // The first frame it sounds at and has not delivered: none, and
            // it is not waited on.
            guard let owed = lane.firstSounding(from: delivered, rate: rate) else { continue }
            // A stalled track is silence, not waited on.
            if owed < leading - Self.frames(Self.stallLag, rate) - lead { continue }
            if let wait = lane.firstSounding(from: max(delivered, at), rate: rate) {
                limit = min(limit, wait)
            }
        }
        guard limit > at else { return }
        let count = Int(limit - at)
        var left = [Float](repeating: 0, count: count)
        var right = [Float](repeating: 0, count: count)
        for lane in all {
            let ramps = lane.track.ramps
            for chunk in lane.pending where chunk.end > at && chunk.start < limit {
                let origin = chunk.start
                for f in max(origin, at)..<min(origin + Int64(chunk.frames), limit) {
                    let gain = Float(MediaPeaks.envelope(ramps, at: f * ReelTime.perSecond / Int64(rate)))
                    let i = Int(f - origin)
                    let o = Int(f - at)
                    let x = chunk.left[i] * gain
                    left[o] += x
                    right[o] += chunk.channels == 2 ? chunk.right[i] * gain : x
                }
            }
            lane.pending.removeAll { $0.end <= limit }
        }
        var interleaved = [Float](repeating: 0, count: count * 2)
        for i in 0..<count {
            interleaved[2 * i] = left[i]
            interleaved[2 * i + 1] = right[i]
        }
        interleaved.withUnsafeBufferPointer { meter.feed($0.baseAddress!, frames: count) }
        pushBars(left, right, rate: rate)
        if measuredFrom == nil { measuredFrom = at }
        fedFrames += Int64(count)
        reached = limit
        lastAdvance = now
    }
}
