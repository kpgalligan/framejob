import Foundation

// A clip's written filters in the recipe (spec §7.3, §11 WF-25). The core decides which layers have
// any and works the numbers out; nothing here or anywhere re-derives one. `Compositor+Filters.swift`
// draws them (WF-28).

/// A layer's `filter_frame`: what its written filters draw from at this instant.
struct RecipeFilterFrame: Codable, Equatable {
    /// Whole frames of the canvas's grid since the clip's first, 0 or more.
    let frame: Int64
    /// `frame` in seconds at the canvas's rate.
    let time: Double
    /// Below 2^24, so a `Float` holds it exactly. One for each clip, and for each time a nest shows it.
    let seed: UInt32
    /// What a filter's lengths are multiplied by: the shorter side ÷ 1080 of the picture, or of the
    /// canvas for a text, shape or graphic clip.
    let unit: Double
}

extension RecipeLayer {
    /// The written filters to draw, in the list's order; empty when the layer has none.
    var writtenFilters: [FilterProps] {
        filterFrame == nil ? [] : filters.filter { $0.kind == .custom }
    }
}
