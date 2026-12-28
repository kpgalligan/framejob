import Metal

/// The guided filter's uniform block, mirroring `CutoutGuideUniforms` in `Compositor.metal`
/// field for field under `LayerUniforms`' layout contract: scalars only, a multiple of 16 bytes.
struct CutoutGuideUniforms {
    var quarterTurns: Float = 0
    var mirrored: Float = 0
    var premultiplied: Float = 0
    var hlgOutput: Float = 0
    var keyReading: Float = 0
    /// The box's axis: 0 across, 1 down.
    var axis: Float = 0
    var reserved0: Float = 0
    var reserved1: Float = 0
}

/// A video cutout's mask made to follow the picture's edges (spec §11 CO-44, CO-S3's pick): a
/// guided filter with the picture's luma as the guide, over nine pixels at twice the mask's size.
/// Its answer is not a mask but the two coefficients `cutoutCover` applies to each pixel's own
/// guide, so the outline is as sharp as the picture and not as the mask.
///
/// `MetalRenderer.encodeCutouts` fills it once a frame, before the mattes and the destination
/// pass, and `cutoutMask` reads `masks` for every draw of that track. One per `MetalRenderer`,
/// on its render queue only. `render` waits for its command buffer, so a texture is never
/// written again while the GPU still reads it.
final class CutoutGuide {
    /// One track's cut-out media this frame.
    struct Key: Hashable {
        let track: Int
        let media: UInt32
    }

    /// What `texture(4)` gets: CO-44's coefficients, or the mask itself where they could not
    /// be made.
    struct Mask {
        let texture: MTLTexture
        let guided: Bool
    }

    private struct Size: Hashable {
        let width: Int
        let height: Int
    }

    private let device: MTLDevice
    private let moments: MTLComputePipelineState
    private let box: MTLComputePipelineState
    private let solve: MTLComputePipelineState
    /// The two textures the passes write in turn, shared by every filter of one size.
    private var scratch: [Size: (MTLTexture, MTLTexture)] = [:]
    private var answers: [Size: [MTLTexture]] = [:]
    private var taken: [Size: Int] = [:]
    /// This frame's masks; a key looked up and not found is absent.
    private(set) var masks: [Key: Mask] = [:]

    init?(device: MTLDevice, library: MTLLibrary) {
        func pipeline(_ name: String) -> MTLComputePipelineState? {
            library.makeFunction(name: name).flatMap {
                try? device.makeComputePipelineState(function: $0)
            }
        }
        guard let moments = pipeline("framejob_cutout_moments"),
            let box = pipeline("framejob_cutout_box"),
            let solve = pipeline("framejob_cutout_solve")
        else { return nil }
        self.device = device
        self.moments = moments
        self.box = box
        self.solve = solve
    }

    func beginFrame() {
        taken = [:]
        masks = [:]
    }

    /// Ends the frame and lets go of every texture it did not use.
    func endFrame() {
        scratch = scratch.filter { taken[$0.key] != nil }
        answers = answers.reduce(into: [:]) { kept, row in
            if let used = taken[row.key] { kept[row.key] = Array(row.value.prefix(used)) }
        }
        taken = [:]
        masks = [:]
    }

    /// Records `mask` for `key`, filtered on `buffer` against `picture`, whose layout `uniforms`
    /// says; as it stands when the filter cannot be encoded.
    func record(
        _ mask: MTLTexture, for key: Key, picture: MTLTexture, uniforms: CutoutGuideUniforms,
        sampler: MTLSamplerState, buffer: MTLCommandBuffer
    ) {
        let answer = encode(
            mask, picture: picture, uniforms: uniforms, sampler: sampler, buffer: buffer)
        masks[key] = Mask(texture: answer ?? mask, guided: answer != nil)
    }

    private func encode(
        _ mask: MTLTexture, picture: MTLTexture, uniforms: CutoutGuideUniforms,
        sampler: MTLSamplerState, buffer: MTLCommandBuffer
    ) -> MTLTexture? {
        let size = Size(width: mask.width * 2, height: mask.height * 2)
        guard let (a, b) = pair(size), let answer = answer(size),
            let encoder = buffer.makeComputeCommandEncoder()
        else { return nil }
        encoder.label = "Frame Job cutout guide"
        encoder.setSamplerState(sampler, index: 0)
        func run(_ pipeline: MTLComputePipelineState, _ textures: [MTLTexture], axis: Float = 0) {
            var u = uniforms
            u.axis = axis
            encoder.setComputePipelineState(pipeline)
            encoder.setTextures(textures, range: 0..<textures.count)
            encoder.setBytes(&u, length: MemoryLayout<CutoutGuideUniforms>.stride, index: 0)
            encoder.dispatchThreadgroups(
                MTLSize(width: (size.width + 15) / 16, height: (size.height + 15) / 16, depth: 1),
                threadsPerThreadgroup: MTLSize(width: 16, height: 16, depth: 1))
        }
        run(moments, [picture, mask, a])
        run(box, [a, b])
        run(box, [b, a], axis: 1)
        run(solve, [a, b])
        run(box, [b, a])
        run(box, [a, answer], axis: 1)
        encoder.endEncoding()
        return answer
    }

    private func pair(_ size: Size) -> (MTLTexture, MTLTexture)? {
        if let held = scratch[size] { return held }
        guard let a = make(size), let b = make(size) else { return nil }
        scratch[size] = (a, b)
        return (a, b)
    }

    private func answer(_ size: Size) -> MTLTexture? {
        let index = taken[size] ?? 0
        if index >= answers[size]?.count ?? 0 {
            guard let made = make(size) else { return nil }
            answers[size, default: []].append(made)
        }
        taken[size] = index + 1
        return answers[size]?[index]
    }

    /// Half floats: the guide is centred on 0, so its covariances keep their precision.
    private func make(_ size: Size) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba16Float, width: size.width, height: size.height, mipmapped: false)
        descriptor.usage = [.shaderRead, .shaderWrite]
        descriptor.storageMode = .private
        return device.makeTexture(descriptor: descriptor)
    }
}
