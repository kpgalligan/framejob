import Metal

/// Depth of field's pipelines (road map "stage-3d" ST4, spec §11 ST-11 as amended at ST4), owned
/// by `StagePipelines` so `MetalRenderer` takes no line: the accumulated method's lens samples
/// and their resolve, and the gathered method's tiles, dilation and gather, all on
/// `framejob_shadow_vertex`'s full-frame quad and all in `Compositor.metal` (ST-8 as amended at
/// ST2: `MetalRenderer.init?` guards on every pipeline and a probe's `default.metallib` is that
/// file alone). The gathered method's pinhole picture is drawn by `StagePipelines.film`. Drawn
/// by `Compositor+StageDepth.swift`.

/// The lens block at `buffer(1)` of the depth-of-field passes, mirroring `StageLensUniforms` in
/// `Compositor.metal` FIELD FOR FIELD under `LayerUniforms`' layout contract: 8 floats, 32
/// bytes.
struct StageLensUniforms {
    /// This sample's lens point in card mm along the camera's right and up.
    var lensX: Float = 0
    var lensY: Float = 0
    /// The focus distance, card mm.
    var focus: Float = 1
    /// The lens opening's radius, card mm.
    var aperture: Float = 0
    /// Destination pixels across one frame width.
    var pxPerFrame: Float = 1
    /// The largest circle of confusion, destination pixels (4 % of the frame's width).
    var cocCap: Float = 0
    /// N, the gather's taps.
    var taps: Float = 1
    /// The tile's side, destination pixels.
    var tile: Float = 1
}

final class StageDepthPipelines {
    /// One lens sample added at the encoder's blend colour (1/N) into an `rgba32Float`
    /// accumulation: `MotionBlurPipelines.accumulating`'s factors.
    let accumulate: MTLRenderPipelineState
    /// The accumulation rounded into the filmed target; blending off.
    let resolve: MTLRenderPipelineState
    /// Each tile's largest circle of confusion, into an `r16Float` target; blending off.
    let tiles: MTLRenderPipelineState
    /// The tiles' 9 × 9 maximum, into an `r16Float` target; blending off.
    let dilate: MTLRenderPipelineState
    /// The gathered picture into the filmed target; blending off.
    let gather: MTLRenderPipelineState

    init?(device: MTLDevice, library: MTLLibrary) {
        func state(
            _ label: String, _ fragment: String, format: MTLPixelFormat, adding: Bool = false
        ) -> MTLRenderPipelineState? {
            guard let quad = library.makeFunction(name: "framejob_shadow_vertex"),
                let function = library.makeFunction(name: fragment)
            else { return nil }
            let descriptor = MetalRenderer.pipelineDescriptor(
                label: label, vertex: quad, fragment: function, blending: adding)
            let attachment = descriptor.colorAttachments[0]!
            attachment.pixelFormat = format
            if adding {
                attachment.sourceRGBBlendFactor = .blendColor
                attachment.sourceAlphaBlendFactor = .blendAlpha
                attachment.destinationRGBBlendFactor = .one
                attachment.destinationAlphaBlendFactor = .one
            }
            return try? device.makeRenderPipelineState(descriptor: descriptor)
        }
        let working = MetalRenderer.workingFormat
        guard
            let accumulate = state(
                "Frame Job 3D, lens samples", "framejob_stage_lens_fragment",
                format: .rgba32Float, adding: true),
            let resolve = state(
                "Frame Job 3D, resolve", "framejob_stage_resolve_fragment", format: working),
            let tiles = state(
                "Frame Job 3D, tiles", "framejob_stage_tiles_fragment", format: .r16Float),
            let dilate = state(
                "Frame Job 3D, dilate", "framejob_stage_dilate_fragment", format: .r16Float),
            let gather = state(
                "Frame Job 3D, gather", "framejob_stage_gather_fragment", format: working)
        else { return nil }
        self.accumulate = accumulate
        self.resolve = resolve
        self.tiles = tiles
        self.dilate = dilate
        self.gather = gather
    }

    @available(*, unavailable) required init?(coder: NSCoder) {
        fatalError("StageDepthPipelines does not support NSCoder")
    }
}
