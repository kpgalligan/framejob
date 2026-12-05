import Metal

/// Film in 3D's pipelines and per-frame levels (road map "stage-3d" ST2, spec §11 ST-7, ST-8),
/// a per-frame object on `MetalRenderer` as `InputStage` is: the decode, film and composite
/// pipelines on `framejob_shadow_vertex`'s full-frame quad, the trilinear anisotropic sampler
/// the film reads the card with, the surfaces' pool, and this frame's levels by id, set by
/// `beginFrame` from the recipe's `stages`, depth of field's pipelines (`depth`, ST4) and
/// bloom's (`bloom`, ST6). All
/// its fragments live in `Compositor.metal`,
/// because `MetalRenderer.init?` guards on every pipeline and a probe's `default.metallib` is
/// that file alone. Drawn by `Compositor+Stage.swift`.

/// The decode pass's uniform block, mirroring `StageDecodeUniforms` in `Compositor.metal`
/// FIELD FOR FIELD under `LayerUniforms`' layout contract: 4 floats, 16 bytes.
struct StageDecodeUniforms {
    var hlg: Float = 0
    var linear: Float = 0
    /// The level's screen brightness, × reference white (ST-13 as amended at ST6 (a)).
    var brightness: Float = 1
    var reserved1: Float = 0
}

/// The light block at `buffer(2)` of the film and lens passes (ST-13 as amended at ST6 (b)),
/// mirroring `StageLightUniforms` in `Compositor.metal` FIELD FOR FIELD: 12 floats, 48 bytes.
/// `dir` is the unit vector toward the light in the card's frame and `sigma` its lobe's width in
/// radians, both the core's; `color` the light's colour as the canvas holds it (lifted in HLG),
/// `strength` the level's strength times the colour's alpha (0 draws no sheen), and `hlg` 1 in
/// an HLG project.
struct StageLightUniforms {
    var dirX: Float = 0
    var dirY: Float = 0
    var dirZ: Float = 1
    var sigma: Float = 0
    var colorR: Float = 1
    var colorG: Float = 1
    var colorB: Float = 1
    var strength: Float = 0
    var hlg: Float = 0
    var reserved0: Float = 0
    var reserved1: Float = 0
    var reserved2: Float = 0
}

/// The film pass's uniform block, mirroring `StageFilmUniforms` in `Compositor.metal` FIELD
/// FOR FIELD: 40 floats, 160 bytes.
struct StageFilmUniforms {
    var canvasPerDestX: Float = 1
    var canvasPerDestY: Float = 1
    var canvasWidth: Float = 1
    var canvasHeight: Float = 1
    var sizeWidth: Float = 1
    var sizeHeight: Float = 1
    var frameX: Float = 0
    var frameY: Float = 0
    var frameScale: Float = 1
    /// Radians.
    var frameRotation: Float = 0
    var clipEnabled: Float = 0
    var clipX: Float = 0
    var clipY: Float = 0
    var clipW: Float = 0
    var clipH: Float = 0
    /// Radians.
    var clipRotation: Float = 0
    var cardWidth: Float = 320
    var cardHeight: Float = 180
    var focal: Float = 1
    var eyeX: Float = 0
    var eyeY: Float = 0
    var eyeZ: Float = 1
    var rightX: Float = 1
    var rightY: Float = 0
    var rightZ: Float = 0
    var upX: Float = 0
    var upY: Float = 1
    var upZ: Float = 0
    var forwardX: Float = 0
    var forwardY: Float = 0
    var forwardZ: Float = -1
    /// A push or slide's offset of the filmed picture, canvas pixels (ST-8 as amended at ST3).
    var offsetX: Float = 0
    var offsetY: Float = 0
    /// 1 for a wipe, whose edge is drawn here in the container's box; else 0.
    var wipe: Float = 0
    var wipeProgress: Float = 0
    var wipeIncoming: Float = 0
    var wipeDirX: Float = 0
    var wipeDirY: Float = 0
    var reserved0: Float = 0
    var reserved1: Float = 0
}

/// The composite's uniform block, mirroring `StageCompositeUniforms` in `Compositor.metal`
/// FIELD FOR FIELD: 16 floats, 64 bytes.
struct StageCompositeUniforms {
    /// The level's `BlendMode.shaderCode`.
    var blendMode: Float = 0
    var opacity: Float = 1
    var hlg: Float = 0
    var linear: Float = 0
    var destWidth: Float = 1
    var destHeight: Float = 1
    /// The level's transition, `TransitionCode`'s; the shader reads only the two fades.
    var transitionKind: Float = 0
    var transitionProgress: Float = 0
    var transitionIncoming: Float = 0
    /// Fade Through White's white in an HLG project (spec §11 HD-13 (f)); 0 in SDR.
    var liftedWhite: Float = 0
    /// Bloom's mix (0 skips bloom and its spill) and threshold in reference whites, the
    /// exposure's gain and the shoulder (ST-13 as amended at ST6 (c)–(e)).
    var bloom: Float = 0
    var threshold: Float = 1
    var gain: Float = 1
    var shoulder: Float = 0
    var reserved0: Float = 0
    var reserved1: Float = 0
}

/// Why a filmed layer could not be composed.
enum StageError: LocalizedError {
    /// A layer names a level the recipe's `stages` does not list.
    case noLevel
    case noSurface

    var errorDescription: String? {
        switch self {
        case .noLevel: return "A layer is filmed in a 3D level the frame does not list."
        case .noSurface: return "A 3D level's offscreen surface could not be made."
        }
    }
}

final class StagePipelines {
    /// The surface into its linear, mipmapped twin; blending off (it overwrites).
    let decode: MTLRenderPipelineState
    /// The linear surface filmed into a destination-sized target; blending off.
    let film: MTLRenderPipelineState
    /// The filmed picture laid on the pass; blending off, since the fragment reads the
    /// destination and returns the finished pixel (`MetalRenderer.pipelineDescriptor`).
    let composite: MTLRenderPipelineState
    /// Trilinear, anisotropic, transparent outside the card: the film's read of the surface.
    let sampler: MTLSamplerState
    /// Depth of field's five pipelines (ST-11 as amended at ST4).
    let depth: StageDepthPipelines
    /// Bloom's three pipelines (ST-13 as amended at ST6 (c)).
    let bloom: StageBloomPipelines
    let surfaces: StageSurfaces
    /// This frame's levels by id.
    private var levels: [Int: RecipeStage] = [:]

    init?(device: MTLDevice, library: MTLLibrary) {
        let descriptor = MTLSamplerDescriptor()
        descriptor.minFilter = .linear
        descriptor.magFilter = .linear
        descriptor.mipFilter = .linear
        descriptor.maxAnisotropy = 16
        descriptor.sAddressMode = .clampToZero
        descriptor.tAddressMode = .clampToZero
        guard let quad = library.makeFunction(name: "framejob_shadow_vertex"),
            let decodeFragment = library.makeFunction(name: "framejob_stage_decode_fragment"),
            let filmFragment = library.makeFunction(name: "framejob_stage_film_fragment"),
            let compositeFragment = library.makeFunction(
                name: "framejob_stage_composite_fragment"),
            let decode = try? device.makeRenderPipelineState(
                descriptor: MetalRenderer.pipelineDescriptor(
                    label: "Frame Job 3D, decode", vertex: quad, fragment: decodeFragment,
                    blending: false)),
            let film = try? device.makeRenderPipelineState(
                descriptor: MetalRenderer.pipelineDescriptor(
                    label: "Frame Job 3D, film", vertex: quad, fragment: filmFragment,
                    blending: false)),
            let composite = try? device.makeRenderPipelineState(
                descriptor: MetalRenderer.pipelineDescriptor(
                    label: "Frame Job 3D, composite", vertex: quad, fragment: compositeFragment,
                    blending: false)),
            let sampler = device.makeSamplerState(descriptor: descriptor),
            let depth = StageDepthPipelines(device: device, library: library),
            let bloom = StageBloomPipelines(device: device, library: library)
        else { return nil }
        self.decode = decode
        self.film = film
        self.composite = composite
        self.sampler = sampler
        self.depth = depth
        self.bloom = bloom
        self.surfaces = StageSurfaces(device: device)
    }

    /// Starts a frame: `levels` are the recipe's `stages`, and the pool ages its surfaces.
    func beginFrame(_ levels: [RecipeStage]) {
        self.levels = Dictionary(levels.map { ($0.id, $0) }, uniquingKeysWith: { first, _ in first })
        surfaces.beginFrame()
    }

    /// The level `id` of this frame, nil when the recipe lists none.
    func level(_ id: Int) -> RecipeStage? {
        levels[id]
    }
}
