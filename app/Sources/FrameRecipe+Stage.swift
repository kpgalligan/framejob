import Foundation

// Film in 3D in the recipe (format 45, road map "stage-3d" ST2, spec §11 ST-7): the recipe's
// `stages` and each layer's `stage`, decoded leniently, as the rest of the recipe is. The core
// decides every number — which layers are filmed, each level's camera, its surface and its
// outline (`core/src/recipe_stage.rs`, `stage_camera.rs`) — and Swift draws what they say
// (`Compositor+Stage.swift`), never re-deriving any.

/// One camera of a level (ST-7), in card millimetres: the eye, its unit right, up and forward
/// axes (+X the picture's right, +Y its up, +Z toward a head-on camera) and the focus distance.
/// A sub-frame camera (ST-12 as amended at ST5) also carries its own `focal`, `aperture` and,
/// on a level that entered a nest clip, `frame`; nil means the level's own.
struct RecipeStageCamera: Codable, Equatable {
    let eye: [Double]
    let right: [Double]
    let up: [Double]
    let forward: [Double]
    let focus: Double
    let focal: Double?
    let aperture: Double?
    let frame: RecipeStageFrame?

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        eye = c.lenient(.eye, [0, 0, 1])
        right = c.lenient(.right, [1, 0, 0])
        up = c.lenient(.up, [0, 1, 0])
        forward = c.lenient(.forward, [0, 0, -1])
        focus = c.lenient(.focus, 1)
        focal = c.lenient(.focal)
        aperture = c.lenient(.aperture)
        frame = c.lenient(.frame)
    }
}

/// Where a level's container sits in the destination: the container's centre as an offset from
/// the canvas centre, its scale and rotation, and the rectangle it is clipped to — a nest's
/// fold, `null` on the timeline.
struct RecipeStageFrame: Codable, Equatable {
    let x: Double
    let y: Double
    let scale: Double
    let rotation: Double
    let clipRect: RecipeClipRect?

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        x = c.lenient(.x, 0)
        y = c.lenient(.y, 0)
        scale = c.lenient(.scale, 1)
        rotation = c.lenient(.rotation, 0)
        clipRect = c.lenient(.clipRect)
    }
}

/// A level's light at the instant (ST-7 as amended at ST6): the unit vector toward it in the
/// card's frame, its lobe's width in radians, its strength and its colour (RGBA, the alpha
/// scaling the strength).
struct RecipeStageLight: Codable, Equatable {
    let direction: [Double]
    let sigma: Double
    let strength: Double
    let color: [Double]

    init(direction: [Double] = [0, 0, 1], sigma: Double = 0, strength: Double = 0,
         color: [Double] = [1, 1, 1, 1]) {
        self.direction = direction
        self.sigma = sigma
        self.strength = strength
        self.color = color
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        direction = c.lenient(.direction, [0, 0, 1])
        sigma = c.lenient(.sigma, 0)
        strength = c.lenient(.strength, 0)
        color = c.lenient(.color, [1, 1, 1, 1])
    }
}

/// A level's bloom: its mix and its threshold in reference whites.
struct RecipeStageBloom: Codable, Equatable {
    let strength: Double
    let threshold: Double

    init(strength: Double = 0, threshold: Double = 1) {
        self.strength = strength
        self.threshold = threshold
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        strength = c.lenient(.strength, 0)
        threshold = c.lenient(.threshold, 1)
    }
}

/// A level's look at the instant (ST-7 as amended at ST6): the light, the screen's
/// brightness, bloom, the exposure's gain (`2^exposure`) and the shoulder, every number the
/// core's. A level that does not carry one reads as no look: no light, brightness 1, no
/// bloom, gain 1, no shoulder.
struct RecipeStageLook: Codable, Equatable {
    let light: RecipeStageLight
    let brightness: Double
    let bloom: RecipeStageBloom
    let gain: Double
    let shoulder: Double

    init(light: RecipeStageLight = RecipeStageLight(), brightness: Double = 1,
         bloom: RecipeStageBloom = RecipeStageBloom(), gain: Double = 1, shoulder: Double = 0) {
        self.light = light
        self.brightness = brightness
        self.bloom = bloom
        self.gain = gain
        self.shoulder = shoulder
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        light = c.lenient(.light, RecipeStageLight())
        brightness = c.lenient(.brightness, 1)
        bloom = c.lenient(.bloom, RecipeStageBloom())
        gain = c.lenient(.gain, 1)
        shoulder = c.lenient(.shoulder, 0)
    }
}

/// One 3D level (ST-7): the layers whose `stage` names `id` drawn on a surface the size of the
/// container (`size`, doubled when `surface` is 2), filmed by `cameras` (one, or sixteen
/// sub-frame cameras across its shutter, ST-12 as amended at ST5) through a lens of
/// `focal` frame widths, and composited once with `opacity`, `blend`, `transition` and the matte
/// groups in `matte` cutting it, after the first `dissolves` of its layers' routed dissolves
/// (ST-8 as amended at ST3). `outline` is the card's corners in canvas pixels — an inner level's
/// carried through each outer level's `frame` and camera (ST-7 as amended at ST7) — nil when one
/// is behind a camera on the way; a canvas box maps through it (`CanvasLayerBox+Outline.swift`).
/// `look` is the light, bloom and finish at the instant (ST-7 as amended at ST6).
struct RecipeStage: Codable, Equatable {
    let id: Int
    let clip: UInt32
    /// Its clip's walk-level, the container's nest depth; 0 is the timeline.
    let level: Int
    /// The container canvas in pixels.
    let size: [Double]
    /// The container's placement in the space of the level outside it; nil when no nest clip
    /// was entered.
    let frame: RecipeStageFrame?
    let opacity: Double
    let blend: BlendMode
    /// The level's push, slide, wipe or fade, played on the filmed picture: in the film (a
    /// push, slide or wipe) or at the composite (a fade).
    let transition: RecipeTransition?
    /// How many of its layers' routed dissolves, outermost first, are mixed outside the level.
    let dissolves: Int
    /// The matte groups cutting the filmed picture.
    let matte: [Int]
    /// 1, or 2 when the surface is drawn at twice the destination's size (ST-10).
    let surface: Int
    /// The card's width and height in mm.
    let card: [Double]
    let focal: Double
    /// The lens opening's radius in card mm, 0 head-on: above 0 the level is filmed through the
    /// lens by `dof`'s method, else by the pinhole (ST-7 as amended at ST4).
    let aperture: Double
    let dof: StageDepth
    let cameras: [RecipeStageCamera]
    let outline: [[Double]]?
    let look: RecipeStageLook

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = c.lenient(.id, 0)
        clip = c.lenient(.clip, 0)
        level = c.lenient(.level, 0)
        size = c.lenient(.size, [1920, 1080])
        frame = c.lenient(.frame)
        opacity = c.lenient(.opacity, 1)
        blend = c.lenient(.blend, BlendMode.normal)
        transition = c.lenient(.transition)
        dissolves = c.lenient(.dissolves, 0)
        matte = c.lenient(.matte, [])
        surface = c.lenient(.surface, 1)
        card = c.lenient(.card, [320, 180])
        focal = c.lenient(.focal, 50.0 / 36.0)
        aperture = c.lenient(.aperture, 0)
        dof = c.lenient(.dof, StageDepth.accumulated)
        cameras = c.lenient(.cameras, [])
        outline = c.lenient(.outline)
        look = c.lenient(.look, RecipeStageLook())
    }

    /// The container's size in pixels, at least one pixel each way.
    var sizeCG: CGSize {
        CGSize(width: max(1, size.first ?? 1), height: max(1, size.count > 1 ? size[1] : 1))
    }
}
