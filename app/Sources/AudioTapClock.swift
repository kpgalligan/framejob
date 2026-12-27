import Foundation

/// Where a tap's samples lie on the timeline (spec §11 AU-170).
///
/// A LIVE retimed segment (a constant speed with Keep pitch on) is scaled by
/// AVFoundation AFTER the tap, so a block of n samples inside one covers
/// n ÷ speed of the timeline and the next block starts that far on. Counting
/// it as n frames reads the next block of a slow clip as a seek, lays the
/// live meter's samples over each other or apart, and runs an automated
/// setting at the wrong rate. The block's own reported duration cannot say
/// it: AVFoundation answers n × speed there, the inverse.

/// One segment `CompositionBuilder.fill` scaled: where it lies on the
/// composition track, in ticks, and how much source it was scaled from.
struct AudioRetimedSpan: Equatable {
    let start: Ticks
    /// Exclusive.
    let end: Ticks
    let source: Ticks

    /// Timeline per source: 2 at ×0.5.
    var stretch: Double { source > 0 ? Double(end - start) / Double(source) : 1 }
}

/// The spans on one tap's own frame grid. Value arithmetic only: the tap asks
/// it on the audio thread.
struct AudioTapClock {
    /// One stretch of a block at one speed.
    struct Stretch: Equatable {
        /// Timeline frames, at the tap's rate, of its first sample.
        let start: Double
        let samples: Int
        /// Timeline frames per sample: exactly 1 outside every span.
        let step: Double
        /// Where the sample after it lies.
        let end: Double
    }

    private struct Span {
        let start: Double
        let end: Double
        let step: Double
    }

    private let spans: [Span]
    var isEmpty: Bool { spans.isEmpty }

    /// Two places closer than this are one: the starts AVFoundation reports
    /// are rounded to its own timescale.
    private static let slack = 1e-3

    init(spans: [AudioRetimedSpan], rate: Ticks) {
        let scale = Double(rate) / Double(ReelTime.perSecond)
        self.spans = spans.filter { $0.end > $0.start && $0.source > 0 }
            .sorted { $0.start < $1.start }
            .map {
                Span(start: Double($0.start) * scale, end: Double($0.end) * scale, step: $0.stretch)
            }
    }

    /// The first span ending after `at`.
    private func index(endingAfter at: Double) -> Int {
        var low = 0
        var high = spans.count
        while low < high {
            let middle = (low + high) / 2
            if spans[middle].end <= at + Self.slack { low = middle + 1 } else { high = middle }
        }
        return low
    }

    /// The samples from `at` at one speed, at most `samples` of them (at
    /// least one). A boundary that falls between two samples is crossed by
    /// the one that spans it, what is left of it at the next speed, so a
    /// place found through any number of stretches is the exact one.
    func stretch(from at: Double, samples: Int) -> Stretch {
        let k = index(endingAfter: at)
        guard k < spans.count else {
            return Stretch(start: at, samples: samples, step: 1, end: at + Double(samples))
        }
        let span = spans[k]
        let inside = at >= span.start - Self.slack
        let step = inside ? span.step : 1
        let edge = inside ? span.end : span.start
        let left = (edge - at) / step
        guard left < Double(samples) else {
            return Stretch(
                start: at, samples: samples, step: step, end: at + Double(samples) * step)
        }
        let n = min(samples, max(1, Int((left - Self.slack).rounded(.up))))
        // The speed past the edge: the span itself, or whatever follows it.
        let next = inside
            ? (k + 1 < spans.count && spans[k + 1].start <= edge + Self.slack
                ? spans[k + 1].step : 1)
            : span.step
        return Stretch(
            start: at, samples: n, step: step, end: edge + max(0, Double(n) - left) * next)
    }

    /// Where the sample `samples` after the one at `at` lies.
    func place(_ samples: Int, after at: Double) -> Double {
        var at = at
        var left = samples
        while left > 0 {
            let next = stretch(from: at, samples: left)
            at = next.end
            left -= next.samples
        }
        return at
    }
}
