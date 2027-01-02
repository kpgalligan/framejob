import AppKit

// MARK: - Frame recipe (spec §7.3)

/// The canvas facts a recipe carries, so the compositor never needs the
/// project to clear a frame.
struct RecipeCanvas: Codable, Equatable {
    let width: Int
    let height: Int
    let background: RGBA
    /// The project's dynamic range (spec §11 HD-2); `.sdr` when absent.
    let output: CanvasOutput
    /// The output pass's arm (spec §11 HD-14 (b)): `.sdr` or `.pq` on an HLG
    /// canvas whose key asked for it, nil otherwise (`OutputTransform`).
    let dynamicRange: DynamicRange?
    /// How the layers blend (spec §11 HD-16); `.encoded` when absent.
    let blending: CanvasBlending

    init(
        width: Int = 1920, height: Int = 1080, background: RGBA = [0, 0, 0, 1],
        output: CanvasOutput = .sdr, dynamicRange: DynamicRange? = nil,
        blending: CanvasBlending = .encoded
    ) {
        self.width = width
        self.height = height
        self.background = background
        self.output = output
        self.dynamicRange = dynamicRange
        self.blending = blending
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        width = c.lenient(.width, 1920)
        height = c.lenient(.height, 1080)
        background = c.lenient(.background, [0, 0, 0, 1])
        output = c.lenient(.output, .sdr)
        dynamicRange = c.lenient(.dynamicRange)
        blending = c.lenient(.blending, .encoded)
    }

    var size: CGSize { CGSize(width: width, height: height) }
}

/// A transition the compositor draws as ONE pass over a pair of adjacent
/// layers: both carry the same `kind` and `progress`, one with role "out",
/// one with role "in" (§7.3).
struct RecipeTransition: Codable, Equatable {
    let kind: TransitionKind
    /// 0…1 across the overlap.
    let progress: Double
    /// "in" or "out".
    let role: String
    /// The other clip of the pair.
    let partner: UInt32

    init(kind: TransitionKind, progress: Double, role: String, partner: UInt32) {
        self.kind = kind
        self.progress = progress
        self.role = role
        self.partner = partner
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        kind = c.lenient(.kind, TransitionKind.crossDissolve)
        progress = c.lenient(.progress, 0)
        role = c.lenient(.role, "in")
        partner = c.lenient(.partner, 0)
    }

    var isIncoming: Bool { role == "in" }
}

/// The rotated canvas rectangle a layer is clipped to (§7.3 `clip_rect`).
///
/// Only a nest ever sets one — a layer flattened out of a nest is clipped to
/// that nest's canvas rect (the innermost one, `nest.rs`) — so a layer from
/// the top-level timeline carries `null` here. The compositor implements the
/// clip once, against this one recipe shape, however deep the nesting.
struct RecipeClipRect: Codable, Equatable {
    let x: Double
    let y: Double
    let w: Double
    let h: Double
    /// Degrees, about the rectangle's centre, like a layer's own rotation.
    let rotation: Double

    init(x: Double, y: Double, w: Double, h: Double, rotation: Double = 0) {
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.rotation = rotation
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        x = c.lenient(.x, 0)
        y = c.lenient(.y, 0)
        w = c.lenient(.w, 0)
        h = c.lenient(.h, 0)
        rotation = c.lenient(.rotation, 0)
    }

    /// The unrotated rectangle, centred on `(x, y)` in canvas pixels.
    var rect: CGRect { CGRect(x: x - w / 2, y: y - h / 2, width: w, height: h) }
}

/// The outermost nest clip around a layer in the view asked (spec §7.3): its
/// id and its own placement, evaluated and moved by `video.motion`. A nest
/// clip never draws itself, so this is what `CanvasLayerBox` builds its box
/// from.
struct RecipeNest: Codable, Equatable {
    let clip: UInt32
    let x: Double
    let y: Double
    let scale: Double
    let rotation: Double
    let crop: CropInsets
}

/// One layer of a composed frame, every property already evaluated through
/// the clip's actions.
struct RecipeLayer: Codable, Equatable {
    let clip: UInt32
    let source: RecipeSourceRef
    /// Media pixel size, the shape box, or nil for text (the renderer
    /// measures it).
    let sourceSize: [Double]?
    let crop: CropInsets
    let x: Double
    let y: Double
    let scale: Double
    let rotation: Double
    let opacity: Double
    /// How this layer combines with what is already on the canvas, in the
    /// recipe's own key order (format version 6).
    ///
    /// **The recipe's blend is what DRAWS, and it is not always the clip's.**
    /// A layer carrying a transition is emitted as `normal` whatever the
    /// model says, because the outgoing half of a dissolve carries a weight
    /// correction that is the exact algebraic inverse of the destination
    /// factor its incoming partner is about to apply, and a non-normal blend
    /// on either half invalidates it. The CORE decides that, in
    /// `recipe.rs::layer`, so preview, `render_frame` and both export
    /// writers cannot disagree — which means nothing on this side may
    /// second-guess it. The inspector reads the MODEL's value through
    /// `clip_state`, so during an overlap the popup says `multiply` while
    /// the frame composites `normal`; both are honest, and a reader who
    /// knows about the dissolve divisor should look for the rule in
    /// `recipe.rs` rather than here or in `Compositor.swift`.
    let blend: BlendMode
    let cornerRadius: Double
    let shadow: ShadowProps?
    let color: ColorAdjust
    /// Step 4c.1's wheels (spec §11 GR-11): all nine values, each at 0 when
    /// neutral (the core always writes the key; `ungraded` writes it at 0).
    let wheels: ColorWheels
    /// Step 4c.2's curves (spec §11 GR-12, GR-32): all six, an identity one
    /// as its domain's (the core always writes the key; `ungraded` writes all
    /// six so). Absent or malformed reads as the identity. A channel blended
    /// inside an action (GR-34) is `{from, to, t}`, read as its `from` points
    /// with the blend in `blends`.
    let curves: ColorCurves
    /// Step 4d's look (spec §11 GR-7): its amount and the definition
    /// `LookTextures` bakes; nil for no look, which the core also publishes
    /// for an amount of 0 and an ungraded frame.
    let look: RecipeLook?
    let chroma: ChromaProps?
    /// Applied in order, at most `FilterProps.max` of them. A written filter's `custom` entry is
    /// among them exactly when `filterFrame` is set (spec §11 WF-25); `Compositor+Filters.swift`
    /// draws it.
    let filters: [FilterProps]
    let reflection: ReflectionProps?
    let spotlight: SpotlightProps?
    /// The obscured regions, at most `ObscureProps.max` of them.
    let obscure: [ObscureProps]
    /// The rectangle this layer is clipped to; nil unless it came out of a
    /// nest — see `RecipeClipRect`.
    let clipRect: RecipeClipRect?
    let transition: RecipeTransition?
    /// Nil for a layer no matte touches (format version 14). A layer with a
    /// non-nil `into` is never drawn on the canvas — the core also cleared
    /// its blend, shadow and reflection (MT-4) — and is drawn into its
    /// group's target only when the recipe lists that group.
    let matte: RecipeLayerMatte?
    /// The routed dissolves and zooms this layer is a half of, outermost
    /// first; empty for most layers (`null` in the recipe). A layer in one
    /// carries no `transition` for it and draws `normal` (§11 MT-8).
    let dissolve: [RecipeLayerDissolve]
    /// What step 0 converts this layer's source with — its media's Camera
    /// Log (spec §11 GR-16); nil for none, when the source's own labels
    /// decide (GR-15). Show Ungraded keeps it.
    let input: MediaColor?
    /// The media cursor this layer draws (format 38, spec §11 CU-32,
    /// `CursorProps.swift`); nil for none. Not drawn yet (CU3a2).
    let cursor: RecipeCursor?
    /// The clip's Remove Background as a draw instruction — the mask to look
    /// up and how to draw it (format 39, spec §11 CO-21,
    /// `CutoutProps.swift`); nil for none. Drawn by `Compositor+Cutout.swift`
    /// since CO2a2 (spec §11 CO-24…CO-27).
    let cutout: RecipeCutout?
    /// The layer's motion blur (format 42, spec §11 CU-114, `FrameRecipe+Blur.swift`): its N
    /// sub-frame placements, or nil when the core draws it sharp. Drawn by
    /// `Compositor+MotionBlur.swift` (CU-117).
    let blur: RecipeBlur?
    /// The nest clip this layer came out of; nil for a clip the view shows
    /// directly. The canvas's box only: nothing draws from it.
    let nest: RecipeNest?
    /// The 3D levels this layer is drawn into, outermost first (format 45, spec §11 ST-7,
    /// `FrameRecipe+Stage.swift`); empty when it is drawn flat.
    let stage: [Int]
    /// What the layer's written filters draw from (spec §11 WF-25, `FrameRecipe+Filters.swift`);
    /// nil when it has none.
    let filterFrame: RecipeFilterFrame?

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        clip = c.lenient(.clip, 0)
        source = c.lenient(.source, RecipeSourceRef.missing)
        sourceSize = c.lenient(.sourceSize)
        crop = c.lenient(.crop, CropInsets.zero)
        x = c.lenient(.x, 0)
        y = c.lenient(.y, 0)
        scale = c.lenient(.scale, 1)
        rotation = c.lenient(.rotation, 0)
        opacity = c.lenient(.opacity, 1)
        // A recipe from a core older than version 6 carries no `blend` key,
        // and reads as source-over — the picture that build drew.
        blend = c.lenient(.blend, BlendMode.normal)
        cornerRadius = c.lenient(.cornerRadius, 0)
        shadow = c.lenient(.shadow)
        color = c.lenient(.color, ColorAdjust.identity)
        wheels = c.lenient(.wheels, ColorWheels.neutral)
        curves = c.lenient(.curves, ColorCurves.identity)
        look = c.lenient(.look)
        chroma = c.lenient(.chroma)
        filters = c.lenient(.filters, [])
        reflection = c.lenient(.reflection)
        spotlight = c.lenient(.spotlight)
        obscure = c.lenient(.obscure, [])
        clipRect = c.lenient(.clipRect)
        transition = c.lenient(.transition)
        matte = c.lenient(.matte)
        dissolve = c.lenient(.dissolve, [])
        input = c.lenient(.input)
        cursor = c.lenient(.cursor)
        cutout = c.lenient(.cutout)
        blur = c.lenient(.blur)
        nest = c.lenient(.nest)
        stage = c.lenient(.stage, [])
        filterFrame = c.lenient(.filterFrame)
    }

    /// `sourceSize` as a size; nil for text, whose size only the renderer
    /// knows.
    var sourceSizeCG: CGSize? {
        guard let s = sourceSize, s.count >= 2, s[0] > 0, s[1] > 0 else { return nil }
        return CGSize(width: s[0], height: s[1])
    }

    /// The layer's properties as a `VideoProps`, so the overlay can reuse
    /// `canvasRect` on an evaluated layer instead of the base clip.
    ///
    /// Every parameter has a default, so a field left out here is dropped
    /// SILENTLY on the overlay's path with no diagnostic anywhere: pass
    /// each new one through as it lands.
    var videoProps: VideoProps {
        VideoProps(
            x: x, y: y, scale: scale, rotation: rotation, opacity: opacity, crop: crop,
            cornerRadius: cornerRadius, shadow: shadow, color: color, chroma: chroma,
            filters: filters, reflection: reflection, spotlight: spotlight,
            obscure: obscure, blend: blend, wheels: wheels, curves: curves,
            // No `cutout`: the recipe's is a draw instruction (a mask and how
            // to draw it), not the clip's props.
            cursor: cursor?.props, motionBlur: blur?.shutter ?? 0)
    }
}

/// The composed frame at one time: back-to-front layers with everything
/// resolved. Asked once per composed frame and by the canvas overlay for
/// hit-testing and handles.
struct FrameRecipe: Codable, Equatable {
    let t: Ticks
    let canvas: RecipeCanvas
    /// Back to front.
    let layers: [RecipeLayer]
    /// The mattes to draw before the destination pass, deepest container
    /// first (format version 14); empty when no matte cuts anything.
    let mattes: [RecipeMatteGroup]
    /// The 3D levels by id (format 45, spec §11 ST-7); empty when nothing is filmed.
    let stages: [RecipeStage]

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        t = c.lenient(.t, 0)
        canvas = c.lenient(.canvas, RecipeCanvas())
        layers = c.lenient(.layers, [])
        mattes = c.lenient(.mattes, [])
        stages = c.lenient(.stages, [])
    }
}
