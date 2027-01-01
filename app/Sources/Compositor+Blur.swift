import Foundation
import Metal

/// BLUR (spec §11 WF-7): the Blur filter, drawn smooth. Its thirteen samples stand apart once they
/// reach more than about two source pixels, and fine detail then shows through as ghost copies. So
/// for a clip whose Blur filters reach further than `BlurPlan.smoothFrom`, `blurFirst` draws the
/// clip's picture keyed and coloured, at its own size while the Blur is slight and at half size from
/// `BlurPlan.fullSizeTo` up, and blurs it across and then down; the layer pass reads that once, at
/// `texture(9)`, at today's coordinates, so the crop, the lens and Pixelate's blocks work as they
/// did. It is as soft as the thirteen samples are. At half size an edge's softness depends a little
/// on the column it falls on, which a slight Blur of small text shows and a stronger one does not.
/// It reads what HIDE left (`Compositor+Hide.swift`), never the source, so nothing a region hides
/// gets into it. Every other clip is drawn without it.

/// How far a clip's Blur filters reach together, and how wide BLUR's two passes then are.
struct BlurPlan: Equatable {
    /// The shader's `kBlurMaxRadius`: the reach of one Blur at 100 %, in source pixels.
    static let maxRadius = 24.0
    /// The shader's `kBlurSmoothFrom` and `kBlurSmoothFull`.
    static let smoothFrom = 2.25
    static let smoothFull = 2.75
    /// Source pixels of reach: below it BLUR is the texture's own size, from it up half (WF-7 (m)).
    static let fullSizeTo = 8.0
    /// The thirteen samples' variance along one axis over their radius squared: (2 × 6 × ½² ÷ 2 +
    /// 6 ÷ 2) ÷ 22.
    static let spreadSquared = 9.0 / 44.0
    /// What BLUR at half size adds of its own, in the texture's texels²: ¼ for the two texels
    /// averaged into one, and ¾ for the one read of the half-size picture, which falls a quarter of a
    /// half-size texel from a centre (¼ × ¾ half-size texels²). The mean of an edge on an even and on
    /// an odd column.
    static let ownVariance = 1.0
    /// The most of BLUR's texels a pass reaches to each side.
    static let maxReach = 33

    /// Source pixels as the clip is shown, the shader's `filterPlan`'s `blurRadius`.
    let radius: Double

    /// Nil when the thirteen samples draw the Blur alone. The margin is the two sides' rounding: a
    /// plan is made wherever the shader may read BLUR.
    init?(filters: [FilterProps]) {
        let squared = filters.prefix(FilterProps.max).filter { $0.kind == .blur }
            .map { min(max($0.amount, 0), 1) * Self.maxRadius }
            .reduce(0) { $0 + $1 * $1 }
        radius = squared.squareRoot()
        guard radius > Self.smoothFrom - 0.01 else { return nil }
    }

    /// Whether BLUR is drawn at the texture's own size. The layer pass is not told: it compares the
    /// two textures, so no rounding can have it read one size as the other.
    var fullSize: Bool { radius < Self.fullSizeTo }

    /// The variance a pass must add along one axis of the texture, in BLUR's own texels², where one
    /// of the texture's texels is `displayPerTexel` source pixels long. Full size adds none itself.
    func variance(displayPerTexel: Double) -> Double {
        let wanted = radius * radius * Self.spreadSquared / (displayPerTexel * displayPerTexel)
        if fullSize { return wanted }
        return max(0, wanted - Self.ownVariance) / 4
    }

    /// Source pixels, as shown, a texel along each axis of `texture`: 1 and 1 but for a video whose
    /// pixels are not square, whose texture is its coded frame. A quarter-turned video's texture
    /// lies on its side.
    static func displayPerTexel(
        _ uniforms: LayerUniforms, _ texture: MTLTexture
    ) -> (x: Double, y: Double) {
        let turned = Int(uniforms.sourceQuarterTurns + 0.5) & 1 == 1
        let across = turned ? uniforms.sourceHeight : uniforms.sourceWidth
        let down = turned ? uniforms.sourceWidth : uniforms.sourceHeight
        return (
            Double(max(across, 1)) / Double(max(texture.width, 1)),
            Double(max(down, 1)) / Double(max(texture.height, 1))
        )
    }

    /// The kernel of a pass that adds `variance`: its reach, and the variance to hand the shader.
    /// From ½ up the shader draws a Gaussian cut at `reach`, whose own weights spread less than it
    /// does, so it is given the Gaussian whose cut weights have `variance`.
    static func kernel(_ variance: Double) -> (variance: Double, reach: Int) {
        guard variance >= 0.5 else { return (variance, 1) }
        let reach = min(Int((3 * variance.squareRoot()).rounded(.up)), maxReach)
        var gaussian = variance
        for _ in 0..<4 {
            var total = 1.0
            var spread = 0.0
            for i in 1...reach {
                let square = Double(i * i)
                let weight = 2 * exp(-square / (2 * gaussian))
                total += weight
                spread += weight * square
            }
            gaussian *= variance * total / spread
        }
        return (gaussian, reach)
    }
}

/// Why a clip's blurred copy could not be made. The frame then fails, as HIDE's does.
enum BlurError: LocalizedError {
    case noTarget

    var errorDescription: String? {
        switch self {
        case .noTarget: return "A clip's blurred copy could not be made."
        }
    }
}

/// One blur pass's uniform block, mirroring `BlurUniforms` in `Compositor.metal` FIELD FOR FIELD
/// under `LayerUniforms`' layout contract: scalars only, 4 floats, 16 bytes.
struct BlurUniforms {
    var variance: Float
    var stepX: Float
    var stepY: Float
    var reach: Float
}

/// BLUR's three pipelines: the picture at its own size, the picture down to half size, and one way
/// of the blur.
final class BlurPipelines {
    let copy: MTLRenderPipelineState
    let gather: MTLRenderPipelineState
    let pass: MTLRenderPipelineState

    init?(device: MTLDevice, library: MTLLibrary) {
        func state(_ name: String, label: String) -> MTLRenderPipelineState? {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.label = label
            descriptor.vertexFunction = library.makeFunction(name: "framejob_shadow_vertex")
            descriptor.fragmentFunction = library.makeFunction(name: name)
            descriptor.colorAttachments[0].pixelFormat = BlurPool.format
            guard descriptor.vertexFunction != nil, descriptor.fragmentFunction != nil
            else { return nil }
            return try? device.makeRenderPipelineState(descriptor: descriptor)
        }
        guard let copy = state("framejob_blur_copy_fragment", label: "Frame Job blur, full size"),
            let gather = state("framejob_blur_gather_fragment", label: "Frame Job blur, to half"),
            let pass = state("framejob_blur_pass_fragment", label: "Frame Job blur")
        else { return nil }
        self.copy = copy
        self.gather = gather
        self.pass = pass
    }
}

/// BLUR's textures, on `HidePool`'s policy: keyed by size, every one free at the start of a frame,
/// and at its end the pool keeps, for each size, the most any of the last `MattePool.keepFrames`
/// frames held.
final class BlurPool {
    /// 16-bit float whatever the source is: `gatherBlur`'s sum is not clamped, nor is this.
    static let format: MTLPixelFormat = .rgba16Float
    /// `-RCDevBlurFault YES`: no texture can be made, so a proof can see the frame fail. Read only
    /// under `FRAMEJOB_DEV_TOOLS`.
    static let devFaultKey = "RCDevBlurFault"

    private static let devFault: Bool = {
        #if FRAMEJOB_DEV_TOOLS
        return UserDefaults.standard.bool(forKey: devFaultKey)
        #else
        return false
        #endif
    }()

    private struct Key: Hashable {
        let width: Int
        let height: Int
    }

    private let device: MTLDevice
    private var held: [Key: [MTLTexture]] = [:]
    /// How many of each key's textures this frame holds (the first n).
    private var taken: [Key: Int] = [:]
    /// `taken` of each of the last frames, oldest first.
    private var recent: [[Key: Int]] = []

    init(device: MTLDevice) {
        self.device = device
    }

    func beginFrame() {
        taken = [:]
    }

    func endFrame() {
        recent.append(taken)
        let keepFrames = MattePool.keepFrames
        if recent.count > keepFrames { recent.removeFirst(recent.count - keepFrames) }
        for key in Array(held.keys) {
            let keep = recent.map { $0[key] ?? 0 }.max() ?? 0
            if keep == 0 {
                held[key] = nil
            } else if let textures = held[key], textures.count > keep {
                held[key] = Array(textures.prefix(keep))
            }
        }
        taken = [:]
    }

    /// A texture of `source`'s size, or half it with an odd side rounded up; nil when Metal cannot
    /// make one.
    func target(for source: MTLTexture, fullSize: Bool) -> MTLTexture? {
        guard !Self.devFault else { return nil }
        let key =
            fullSize
            ? Key(width: source.width, height: source.height)
            : Key(width: (source.width + 1) / 2, height: (source.height + 1) / 2)
        let index = taken[key] ?? 0
        if index >= held[key]?.count ?? 0 {
            let descriptor = MTLTextureDescriptor.texture2DDescriptor(
                pixelFormat: Self.format, width: key.width, height: key.height, mipmapped: false)
            descriptor.usage = [.renderTarget, .shaderRead]
            descriptor.storageMode = .private
            guard let made = device.makeTexture(descriptor: descriptor) else { return nil }
            made.label = "Frame Job blur"
            held[key, default: []].append(made)
        }
        taken[key] = index + 1
        return held[key]?[index]
    }
}

extension MetalRenderer {
    /// Draws `layer`'s blurred picture, when its Blur reaches far enough to need one, and points
    /// `prepared` at it. After `hideFirst`, whose copy it reads. A slate shows no picture and is left
    /// alone. On the frame's own command buffer, as HIDE is. Every throw leaves `pass` suspended.
    func blurFirst(
        _ layer: RecipeLayer, _ prepared: inout PreparedLayer, pass: inout DestinationPass
    ) throws {
        guard let plan = BlurPlan(filters: layer.filters), prepared.uniforms.slate < 0.5
        else { return }
        pass.suspend()
        try encodeBlur(plan, &prepared, buffer: pass.buffer)
    }

    /// BLUR's three passes: the picture at BLUR's size, across the texture, down it.
    func encodeBlur(
        _ plan: BlurPlan, _ prepared: inout PreparedLayer, buffer: MTLCommandBuffer
    ) throws {
        let source = prepared.texture
        let fullSize = plan.fullSize
        guard let first = blurPool.target(for: source, fullSize: fullSize),
            let second = blurPool.target(for: source, fullSize: fullSize)
        else { throw BlurError.noTarget }
        let scale = BlurPlan.displayPerTexel(prepared.uniforms, source)
        let draw = fullSize ? blurPipelines.copy : blurPipelines.gather
        try encodeBlurPass(draw, into: first, buffer: buffer) { encoder in
            var u = prepared.uniforms
            encoder.setFragmentBytes(&u, length: MemoryLayout<LayerUniforms>.stride, index: 0)
            encoder.setFragmentTexture(source, index: 0)
            encoder.setFragmentTexture(prepared.cursor, index: 5)
            encoder.setFragmentTexture(prepared.hidden, index: 7)
        }
        for (from, into, variance, across) in [
            (first, second, plan.variance(displayPerTexel: scale.x), true),
            (second, first, plan.variance(displayPerTexel: scale.y), false),
        ] {
            let kernel = BlurPlan.kernel(variance)
            var u = BlurUniforms(
                variance: Float(kernel.variance), stepX: across ? 1 / Float(from.width) : 0,
                stepY: across ? 0 : 1 / Float(from.height), reach: Float(kernel.reach))
            try encodeBlurPass(blurPipelines.pass, into: into, buffer: buffer) { encoder in
                encoder.setFragmentBytes(&u, length: MemoryLayout<BlurUniforms>.stride, index: 0)
                encoder.setFragmentTexture(from, index: 0)
            }
        }
        prepared.blurred = first
    }

    /// One pass over the whole of `target`.
    private func encodeBlurPass(
        _ state: MTLRenderPipelineState, into target: MTLTexture, buffer: MTLCommandBuffer,
        bind: (MTLRenderCommandEncoder) -> Void
    ) throws {
        let descriptor = MTLRenderPassDescriptor()
        descriptor.colorAttachments[0].texture = target
        descriptor.colorAttachments[0].loadAction = .dontCare
        descriptor.colorAttachments[0].storeAction = .store
        guard let encoder = buffer.makeRenderCommandEncoder(descriptor: descriptor)
        else { throw BlurError.noTarget }
        encoder.label = state.label
        encoder.setRenderPipelineState(state)
        encoder.setFragmentSamplerState(sampler, index: 0)
        bind(encoder)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        encoder.endEncoding()
    }
}
