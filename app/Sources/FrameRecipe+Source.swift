import AppKit

// Where a recipe layer's pixels come from — `RecipeSourceRef`: a pure move out of
// `FrameRecipe.swift` (road map stage-3d ST2, T5).

/// Where a recipe layer's pixels come from. Internally tagged by `kind`.
enum RecipeSourceRef: Codable, Equatable {
    /// A composition video track, named by the same id `CompositionBuilder`
    /// passed as `preferredTrackID` (§7.2).
    case track(Int)
    /// A still image file; Swift decodes with ImageIO and caches the texture.
    case image(UInt32)
    /// Resolved text, its computed reveal, and a stable content hash to cache
    /// the texture by — one hash over BOTH, so a half-revealed frame can
    /// never collide with the whole text's texture.
    case text(hash: String, props: TextProps, reveal: RecipeReveal)
    case shape(hash: String, props: ShapeProps)
    case graphic(name: String, hash: String, frame: Int, propsJSON: String, ctxJSON: String)
    /// The media could not be resolved — draw a slate.
    case missing
    /// An adjustment clip (spec §11 GR-6): no picture; the layer grades the
    /// destination behind it (`Compositor+Adjustment.swift`), weighted by its
    /// `qualifier` (GR-13; `.none` when the source carries none). `selection`
    /// is Show Selection's mark: the pass writes the qualifier's selection
    /// as grey instead of grading.
    case adjustment(qualifier: ColorQualifier, selection: Bool)

    private enum CodingKeys: String, CodingKey {
        case kind, media, hash, text, shape, qualifier, selection
        // `track_id` converts to `trackId`, not `trackID`; spell it the way
        // the converter does or this key silently never matches.
        case trackID = "trackId"
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        let kind = c.lenient(.kind, "missing")
        switch kind {
        case "track":
            self = .track(c.lenient(.trackID, 0))
        case "image":
            self = .image(c.lenient(.media, 0))
        case "text":
            // The amount falls back to 1 and the kind to nil, so a recipe
            // this build cannot read draws the whole text rather than none
            // of it.
            self = .text(
                hash: c.lenient(.hash, ""), props: c.lenient(.text, TextProps()),
                reveal: RecipeReveal(siblingsOf: decoder))
        case "shape":
            self = .shape(hash: c.lenient(.hash, ""), props: c.lenient(.shape, ShapeProps()))
        case "graphic": self = RecipeSourceRef.graphic(from: decoder)
        case "adjustment":
            self = .adjustment(
                qualifier: c.lenient(.qualifier, ColorQualifier.none),
                selection: c.lenient(.selection, false))
        default:
            self = .missing
        }
    }

    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        switch self {
        case .track(let id):
            try c.encode("track", forKey: .kind)
            try c.encode(id, forKey: .trackID)
        case .image(let id):
            try c.encode("image", forKey: .kind)
            try c.encode(id, forKey: .media)
        case .text(let hash, let props, let reveal):
            try c.encode("text", forKey: .kind)
            try c.encode(hash, forKey: .hash)
            try c.encode(props, forKey: .text)
            try reveal.encodeSiblings(to: encoder)
        case .shape(let hash, let props):
            try c.encode("shape", forKey: .kind)
            try c.encode(hash, forKey: .hash)
            try c.encode(props, forKey: .shape)
        case .graphic: try encodeGraphic(to: encoder)
        case .missing:
            try c.encode("missing", forKey: .kind)
        case .adjustment(let qualifier, let selection):
            try c.encode("adjustment", forKey: .kind)
            if !qualifier.isNeutral { try c.encode(qualifier, forKey: .qualifier) }
            if selection { try c.encode(true, forKey: .selection) }
        }
    }

    /// The texture-cache key for the kinds `LayerRenderers` rasterizes;
    /// nil for track sources, which come from the decoder. For text the core
    /// has already folded the reveal into this string, so it stays the WHOLE
    /// key — nothing here may append anything of its own to it.
    var cacheHash: String? {
        switch self {
        case .text(let hash, _, _), .shape(let hash, _): return hash
        case .graphic(_, let hash, _, _, _): return hash
        case .track, .image, .missing, .adjustment: return nil
        }
    }

    /// The composition track this layer samples, when it samples one.
    var trackID: Int? {
        if case .track(let id) = self { return id }
        return nil
    }
}
