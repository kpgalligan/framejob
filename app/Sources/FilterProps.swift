import Foundation

// A filter of the read-only mirror (spec §5.2's `video.filters`): a pure move out of
// `ProjectSnapshot.swift` (filters-engine FE3b), whose decoding rules (`lenient`, snake-case)
// are stated at that file's head.

/// The image filters of spec §4.2 (M3). Every one is a few lines in
/// `Compositor.metal`'s single pass — a filter needing its own render target
/// is not one of these.
enum FilterKind: String, Codable, CaseIterable {
    case blur, sharpen, pixelate, sepia, noir, vignette, invert

    var displayName: String {
        switch self {
        case .blur: return "Blur"
        case .sharpen: return "Sharpen"
        case .pixelate: return "Pixelate"
        case .sepia: return "Sepia"
        case .noir: return "Noir"
        case .vignette: return "Vignette"
        case .invert: return "Invert"
        }
    }

    /// The code the shader's uniform block carries. 0 means "no filter", so
    /// these count from 1 and the order is the model's declaration order —
    /// `Compositor.metal` reads them, so it must not be re-ordered here.
    var shaderCode: Int {
        (FilterKind.allCases.firstIndex(of: self) ?? 0) + 1
    }
}

/// One image filter and how much of it. The compositor applies Sepia, Noir,
/// Vignette and Invert in `VideoProps.filters`' order, after Blur, Sharpen
/// and Pixelate, which apply first wherever they sit.
struct FilterProps: Codable, Equatable {
    let kind: FilterKind
    /// 0 = present but doing nothing, 1 = full effect.
    let amount: Double

    /// The most one layer may carry — `MAX_FILTERS` in `model.rs`. A shader
    /// budget, not taste: the uniform block holds four (kind, amount) pairs.
    static let max = 4

    init(kind: FilterKind = .blur, amount: Double = 0.5) {
        self.kind = kind
        self.amount = amount
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        kind = c.lenient(.kind, FilterKind.blur)
        amount = c.lenient(.amount, 0.5)
    }
}
