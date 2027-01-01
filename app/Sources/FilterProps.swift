import Foundation

// A filter of the read-only mirror (spec §5.2's `video.filters`): a pure move out of
// `ProjectSnapshot.swift` (filters-engine FE3b), whose decoding rules (`lenient`, snake-case)
// are stated at that file's head.

/// The image filters of spec §4.2 (M3). Every one is a few lines in
/// `Compositor.metal`'s single pass — a filter needing its own render target
/// is not one of these, but for `custom`, a filter in a file of its own (format
/// version 49, spec §11 WF-16).
enum FilterKind: String, Codable, CaseIterable {
    case blur, sharpen, pixelate, sepia, noir, vignette, invert, custom

    /// The seven the compositor's own pass draws, in the model's order: what a
    /// kind pop-up and `set_video`'s prose offer.
    static let builtIn: [FilterKind] = allCases.filter { $0 != .custom }

    var displayName: String {
        switch self {
        case .blur: return "Blur"
        case .sharpen: return "Sharpen"
        case .pixelate: return "Pixelate"
        case .sepia: return "Sepia"
        case .noir: return "Noir"
        case .vignette: return "Vignette"
        case .invert: return "Invert"
        case .custom: return "Custom"
        }
    }

    /// The code the shader's uniform block carries. 0 means "no filter", so
    /// these count from 1 and the order is the model's declaration order —
    /// `Compositor.metal` reads them, so it must not be re-ordered here. A
    /// written filter has no code there: 0.
    var shaderCode: Int {
        FilterKind.builtIn.firstIndex(of: self).map { $0 + 1 } ?? 0
    }
}

/// One setting's value of a written filter, told by its JSON kind alone (spec
/// §11 WF-16 (c)): a choice is its option's name, a colour its four channels.
enum FilterSetting: Codable, Equatable {
    case number(Double), flag(Bool), text(String), color([Double])

    init(from decoder: Decoder) throws {
        let c = try decoder.singleValueContainer()
        if let flag = try? c.decode(Bool.self) {
            self = .flag(flag)
        } else if let number = try? c.decode(Double.self) {
            self = .number(number)
        } else if let text = try? c.decode(String.self) {
            self = .text(text)
        } else {
            self = .color(try c.decode([Double].self))
        }
    }

    func encode(to encoder: Encoder) throws {
        var c = encoder.singleValueContainer()
        switch self {
        case .number(let value): try c.encode(value)
        case .flag(let value): try c.encode(value)
        case .text(let value): try c.encode(value)
        case .color(let value): try c.encode(value)
        }
    }

    /// As a patch carries it. A whole number may leave as `1`: the spelling is
    /// the core's (`model_filter.rs`'s `float_spelled`).
    var json: Any {
        switch self {
        case .number(let value): return value
        case .flag(let value): return value
        case .text(let value): return value
        case .color(let value): return value
        }
    }
}

/// One image filter and how much of it, or one a person can write with its
/// settings: the two shapes of a `video.filters` entry (spec §11 WF-16). Both
/// must read and write back WHOLE, since the inspector sends the list whole. The compositor applies Sepia, Noir,
/// Vignette and Invert in `VideoProps.filters`' order, after Blur, Sharpen
/// and Pixelate, which apply first wherever they sit.
struct FilterProps: Codable, Equatable {
    let kind: FilterKind
    /// 0 = present but doing nothing, 1 = full effect. A written filter has
    /// none and holds 0.
    let amount: Double
    /// A written filter's name, the stem of its file in `filters/`.
    let filter: String?
    /// A written filter's settings by name. Their order is the core's to keep.
    let settings: [String: FilterSetting]?

    /// The most one layer may carry — `MAX_FILTERS` in `model.rs`. A shader
    /// budget, not taste: the uniform block holds four (kind, amount) pairs.
    static let max = 4

    /// What a row calls it: a written filter's saved name, else its kind's.
    var title: String { filter ?? kind.displayName }

    init(kind: FilterKind = .blur, amount: Double = 0.5) {
        self.kind = kind
        self.amount = amount
        filter = nil
        settings = nil
    }

    init(custom filter: String, settings: [String: FilterSetting]) {
        kind = .custom
        amount = 0
        self.filter = filter
        self.settings = settings
    }

    private enum CodingKeys: String, CodingKey {
        case kind, amount, filter, settings
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        let kind: FilterKind = c.lenient(.kind, .blur)
        if kind == .custom {
            self.init(custom: c.lenient(.filter, ""), settings: c.lenient(.settings, [:]))
        } else {
            self.init(kind: kind, amount: c.lenient(.amount, 0.5))
        }
    }

    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(kind, forKey: .kind)
        if kind == .custom {
            try c.encode(filter ?? "", forKey: .filter)
            try c.encode(settings ?? [:], forKey: .settings)
        } else {
            try c.encode(amount, forKey: .amount)
        }
    }
}
