import Foundation
import Metal

/// HIDE (spec §11 WF-6): a clip's hidden regions hidden before anything else reads its picture.
/// Blur, Sharpen and Pixelate sample the source around a pixel, and a Blur region's own gather
/// does, so each could carry what a region hides out past its edge. For a clip with a region and
/// one of those filters, or with regions of both kinds, `hideFirst` copies the source and draws
/// what the regions hide into the copy, in two passes: what Pixelate wins, then what Blur wins,
/// read from the first pass's picture. The layer pass reads the copies at today's coordinates
/// (`LayerUniforms.hideBound`, `texture(0)`, `(6)`, `(7)` and `(8)`), so the crop, the lens and
/// Pixelate's blocks work as they did. Every other clip is drawn from its source alone.

extension RecipeLayer {
    /// A region, and a filter that reads around a pixel: Blur, Sharpen or Pixelate above 0.
    var hidesForFilters: Bool {
        !obscure.isEmpty
            && filters.prefix(FilterProps.max).contains {
                ($0.kind == .blur || $0.kind == .sharpen || $0.kind == .pixelate) && $0.amount > 0
            }
    }

    /// A Blur region and a Pixelate region, both above 0: the Blur's own gather must not read
    /// what the Pixelate hides, with or without a filter.
    var hidesForRegions: Bool {
        hidesWithBlur
            && obscure.prefix(ObscureProps.max).contains { $0.kind == .pixelate && $0.amount > 0 }
    }

    var needsHide: Bool {
        hidesForFilters || hidesForRegions
    }

    /// A Blur region above 0.
    fileprivate var hidesWithBlur: Bool {
        obscure.prefix(ObscureProps.max).contains { $0.kind == .blur && $0.amount > 0 }
    }
}

/// Why a clip's hidden copy could not be made. The frame then fails: drawing on without HIDE
/// would show what the regions hide.
enum HideError: LocalizedError {
    case noTarget

    var errorDescription: String? {
        switch self {
        case .noTarget: return "A clip's hidden copy could not be made."
        }
    }
}

/// HIDE's two pipelines for each pixel format a source comes in, built on first use: the copy is
/// in the source's own format, so a texel no region hides keeps its bits.
final class HidePipelines {
    private struct Key: Hashable {
        let format: MTLPixelFormat
        let blur: Bool
    }

    private let device: MTLDevice
    private let vertex: MTLFunction
    private let pixel: MTLFunction
    private let blur: MTLFunction
    private var states: [Key: MTLRenderPipelineState] = [:]

    init?(device: MTLDevice, library: MTLLibrary) {
        guard let vertex = library.makeFunction(name: "framejob_shadow_vertex"),
            let pixel = library.makeFunction(name: "framejob_hide_fragment"),
            let blur = library.makeFunction(name: "framejob_hide_blur_fragment")
        else { return nil }
        self.device = device
        self.vertex = vertex
        self.pixel = pixel
        self.blur = blur
    }

    /// Pass 1, what Pixelate hides; nil when `format` cannot be drawn into.
    func pixelState(for format: MTLPixelFormat) -> MTLRenderPipelineState? {
        state(Key(format: format, blur: false))
    }

    /// Pass 2, what Blur hides.
    func blurState(for format: MTLPixelFormat) -> MTLRenderPipelineState? {
        state(Key(format: format, blur: true))
    }

    private func state(_ key: Key) -> MTLRenderPipelineState? {
        if let made = states[key] { return made }
        let descriptor = MTLRenderPipelineDescriptor()
        descriptor.label = key.blur ? "Frame Job hide, Blur" : "Frame Job hide, Pixelate"
        descriptor.vertexFunction = vertex
        descriptor.fragmentFunction = key.blur ? blur : pixel
        descriptor.colorAttachments[0].pixelFormat = key.format
        descriptor.colorAttachments[1].pixelFormat = HidePool.coverFormat
        guard let made = try? device.makeRenderPipelineState(descriptor: descriptor)
        else { return nil }
        states[key] = made
        return made
    }
}

/// HIDE's textures, on `InputStage`'s policy: keyed by format and size, every one free at the
/// start of a frame, and at its end the pool keeps, for each key, the most any of the last
/// `MattePool.keepFrames` frames held. `render` waits for its command buffer, so a texture is
/// never reused while the GPU still reads it.
final class HidePool {
    /// Two channels: the winner's cover, and the Pixelate's where Pixelate won.
    static let coverFormat: MTLPixelFormat = .rg8Unorm
    /// `-RCDevHideFault YES`: no texture can be made, so a proof can see the frame fail rather
    /// than draw unhidden. Read only under `FRAMEJOB_DEV_TOOLS`.
    static let devFaultKey = "RCDevHideFault"

    private static let devFault: Bool = {
        #if FRAMEJOB_DEV_TOOLS
        return UserDefaults.standard.bool(forKey: devFaultKey)
        #else
        return false
        #endif
    }()

    private struct Key: Hashable {
        let format: MTLPixelFormat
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

    /// A copy's texture, in `source`'s format and size; nil when Metal cannot make one.
    func picture(like source: MTLTexture) -> MTLTexture? {
        take(format: source.pixelFormat, like: source)
    }

    /// The cover's texture, `source`'s size.
    func cover(like source: MTLTexture) -> MTLTexture? {
        take(format: Self.coverFormat, like: source)
    }

    private func take(format: MTLPixelFormat, like source: MTLTexture) -> MTLTexture? {
        guard !Self.devFault else { return nil }
        let key = Key(format: format, width: source.width, height: source.height)
        let index = taken[key] ?? 0
        if index >= held[key]?.count ?? 0 {
            let descriptor = MTLTextureDescriptor.texture2DDescriptor(
                pixelFormat: format, width: key.width, height: key.height, mipmapped: false)
            descriptor.usage = [.renderTarget, .shaderRead]
            descriptor.storageMode = .private
            guard let made = device.makeTexture(descriptor: descriptor) else { return nil }
            made.label = format == Self.coverFormat ? "Frame Job hide cover" : "Frame Job hide"
            held[key, default: []].append(made)
        }
        taken[key] = index + 1
        return held[key]?[index]
    }
}

extension MetalRenderer {
    /// Draws `layer`'s hidden copies, when it needs them, and points `prepared` at them: its
    /// `pixelHidden` and `hidden` always, and its `texture` when a filter must read hidden
    /// picture only. A slate shows no picture and is left alone. On the frame's own command
    /// buffer, because a converted source (step 0) is written there. Every throw leaves `pass`
    /// suspended.
    func hideFirst(
        _ layer: RecipeLayer, _ prepared: inout PreparedLayer, pass: inout DestinationPass
    ) throws {
        guard layer.needsHide, prepared.uniforms.slate < 0.5 else { return }
        pass.suspend()
        let source = prepared.original
        guard let pixelHidden = hidePool.picture(like: source),
            let cover = hidePool.cover(like: source),
            let pixelState = hidePipelines.pixelState(for: source.pixelFormat)
        else { throw HideError.noTarget }
        try copy(source, to: pixelHidden, buffer: pass.buffer)
        try encodeHide(
            pixelState, from: source, into: pixelHidden, cover: cover, clears: true,
            uniforms: prepared.uniforms, buffer: pass.buffer)
        var picture = pixelHidden
        if layer.hidesForFilters, layer.hidesWithBlur {
            guard let hidden = hidePool.picture(like: source),
                let blurState = hidePipelines.blurState(for: source.pixelFormat)
            else { throw HideError.noTarget }
            try copy(pixelHidden, to: hidden, buffer: pass.buffer)
            try encodeHide(
                blurState, from: pixelHidden, into: hidden, cover: cover, clears: false,
                uniforms: prepared.uniforms, buffer: pass.buffer)
            picture = hidden
        }
        prepared.pixelHidden = pixelHidden
        prepared.hidden = cover
        prepared.uniforms.hideBound = 1
        if layer.hidesForFilters {
            prepared.texture = picture
            prepared.uniforms.hideBound = 2
        }
    }

    private func copy(
        _ source: MTLTexture, to target: MTLTexture, buffer: MTLCommandBuffer
    ) throws {
        guard let blit = buffer.makeBlitCommandEncoder() else { throw HideError.noTarget }
        blit.label = "Frame Job hide, copy"
        blit.copy(
            from: source, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(),
            sourceSize: MTLSize(width: source.width, height: source.height, depth: 1),
            to: target, destinationSlice: 0, destinationLevel: 0, destinationOrigin: MTLOrigin())
        blit.endEncoding()
    }

    /// One pass over `target`, which already holds the picture the unhidden texels keep.
    private func encodeHide(
        _ state: MTLRenderPipelineState, from picture: MTLTexture, into target: MTLTexture,
        cover: MTLTexture, clears: Bool, uniforms: LayerUniforms, buffer: MTLCommandBuffer
    ) throws {
        let descriptor = MTLRenderPassDescriptor()
        descriptor.colorAttachments[0].texture = target
        descriptor.colorAttachments[0].loadAction = .load
        descriptor.colorAttachments[0].storeAction = .store
        descriptor.colorAttachments[1].texture = cover
        descriptor.colorAttachments[1].loadAction = clears ? .clear : .load
        descriptor.colorAttachments[1].storeAction = .store
        descriptor.colorAttachments[1].clearColor = MTLClearColor(
            red: 0, green: 0, blue: 0, alpha: 0)
        guard let encoder = buffer.makeRenderCommandEncoder(descriptor: descriptor)
        else { throw HideError.noTarget }
        encoder.label = state.label
        encoder.setRenderPipelineState(state)
        var u = uniforms
        encoder.setFragmentBytes(&u, length: MemoryLayout<LayerUniforms>.stride, index: 0)
        encoder.setFragmentTexture(picture, index: 0)
        encoder.setFragmentSamplerState(sampler, index: 0)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        encoder.endEncoding()
    }
}
