import Foundation

/// A clip at a constant speed with Keep pitch on, in the live loudness meter
/// (spec §11 AU-170). Its tap is handed the sound before AVFoundation's speed
/// change, so n samples cover n ÷ speed of the timeline: the chunk is fitted
/// to those frames before the sum places it.
///
/// **Whole pieces at their own pitch, not a resample.** The K-weighting and
/// the true peak are functions of frequency, so a varispeed fit would read a
/// voice at ×1.5 through the filter a fifth away. The first piece starts at
/// the chunk's first sample and the last ends at its last, so two chunks
/// join as the tap handed them over and only the inside is cut or repeated.
///
/// It stays approximate: the speed change itself moves the level and the
/// peaks (AU-162), and it is after every tap.
extension MixChunk {
    /// About how long a piece is, and the crossfade between two.
    static let pieceFrames = 1024
    static let joinFrames = 64

    func fitted(to covers: Int) -> MixChunk {
        guard frames > 0, covers > 0, covers != frames else { return self }
        let pieces = Self.pieces(of: frames, over: covers)
        var out = MixChunk(
            start: start, frames: covers, channels: channels, sampleRate: sampleRate,
            left: Self.fit(left, to: covers, pieces: pieces),
            right: right.isEmpty ? [] : Self.fit(right, to: covers, pieces: pieces))
        out.retimed = true
        return out
    }

    /// Where each piece begins in the fitted sound and in the tap's; nil when
    /// the chunk is too short to cut (a sliver at a speed's edge).
    static func pieces(of frames: Int, over covers: Int) -> [(out: Int, source: Int)]? {
        // Shorter pieces of a short chunk, which a cut into a slow clip leaves.
        let piece = max(1, min(pieceFrames, frames / 2))
        let count = max(2, Int((Double(covers) / Double(piece)).rounded()))
        let last = covers - covers * (count - 1) / count
        let longest = covers / count + 1 + joinFrames
        guard covers / count > joinFrames, longest <= frames else { return nil }
        return (0..<count).map { i in
            let source = i * (frames - last) / (count - 1)
            return (covers * i / count, i == count - 1 ? source : min(source, frames - longest))
        }
    }

    static func fit(_ x: [Float], to covers: Int, pieces: [(out: Int, source: Int)]?) -> [Float] {
        guard let pieces else {
            // Nearest samples: under three milliseconds of the tap's sound.
            return (0..<covers).map { x[min($0 * x.count / covers, x.count - 1)] }
        }
        var out = [Float](repeating: 0, count: covers)
        for (i, piece) in pieces.enumerated() {
            let end = i + 1 < pieces.count ? pieces[i + 1].out + joinFrames : covers
            for o in piece.out..<end {
                let k = o - piece.out
                let sample = x[piece.source + k]
                if i > 0, k < joinFrames {
                    // Equal gain: two sounds under a ceiling stay under it.
                    let w = (Float(k) + 0.5) / Float(joinFrames)
                    out[o] += (sample - out[o]) * w
                } else {
                    out[o] = sample
                }
            }
        }
        return out
    }
}

extension LiveLoudness {
    /// The longest stretch of timeline one retimed chunk lately covered, in
    /// frames: a slow clip's tap delivers in lumps, 0.34 s at ×0.25, so the
    /// reading is live by that much longer.
    var lump: Int64 { allLanes.map(\.lump).max() ?? 0 }

    /// How far a retimed track may run ahead of the others beside it: the
    /// player holds about four blocks of each ready, whatever they cover
    /// (measured 3.4 to 4 lumps), and one more for the block being handed
    /// over. A track that far behind is waited for, not stalled.
    var lead: Int64 { 5 * lump }

    /// How recently the sum must have moved for the reading to be live.
    func liveWindow(rate: Int?) -> TimeInterval {
        max(Self.liveWindow, 1.5 * Double(lump) / Double(max(1, rate ?? 48_000)))
    }
}
