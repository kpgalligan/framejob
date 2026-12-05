import Metal

/// Bloom's pipelines (road map "stage-3d" ST6, spec §11 ST-13 as amended at ST6 (c)), owned by
/// `StagePipelines` so `MetalRenderer` takes no line: the threshold of the filmed picture, the
/// half-size down steps and the tent up steps, all on `framejob_shadow_vertex`'s full-frame quad
/// and all in `Compositor.metal` (ST-8 as amended at ST2: `MetalRenderer.init?` guards on every
/// pipeline and a probe's `default.metallib` is that file alone), blending off, each
/// overwriting its target. Drawn by `Compositor+StageBloom.swift`.

/// The bloom block at `buffer(0)` of the three passes, mirroring `StageBloomUniforms` in
/// `Compositor.metal` FIELD FOR FIELD under `LayerUniforms`' layout contract: 8 floats, 32 bytes.
/// `threshold` is in reference whites (the threshold pass); `texelX`, `texelY` the texture read's
/// texel in uv (a down step's source, an up step's smaller level); `divisor` what an up step's
/// sum is divided by (n on the last, else 1); `add` 1 when an up step adds its own level.
struct StageBloomUniforms {
    var threshold: Float = 1
    var texelX: Float = 1
    var texelY: Float = 1
    var divisor: Float = 1
    var add: Float = 0
    var reserved0: Float = 0
    var reserved1: Float = 0
    var reserved2: Float = 0
}

final class StageBloomPipelines {
    /// The filmed picture's light above the threshold, premultiplied by its coverage.
    let threshold: MTLRenderPipelineState
    /// One half-size step: four bilinear taps at ±1 source texel.
    let down: MTLRenderPipelineState
    /// One up step: a nine-tap tent of the smaller level, plus this level when `add` is 1,
    /// over `divisor`.
    let up: MTLRenderPipelineState

    init?(device: MTLDevice, library: MTLLibrary) {
        func state(_ label: String, _ fragment: String) -> MTLRenderPipelineState? {
            guard let quad = library.makeFunction(name: "framejob_shadow_vertex"),
                let function = library.makeFunction(name: fragment)
            else { return nil }
            return try? device.makeRenderPipelineState(
                descriptor: MetalRenderer.pipelineDescriptor(
                    label: label, vertex: quad, fragment: function, blending: false))
        }
        guard
            let threshold = state(
                "Frame Job 3D, bloom threshold", "framejob_stage_bloom_threshold_fragment"),
            let down = state("Frame Job 3D, bloom down", "framejob_stage_bloom_down_fragment"),
            let up = state("Frame Job 3D, bloom up", "framejob_stage_bloom_up_fragment")
        else { return nil }
        self.threshold = threshold
        self.down = down
        self.up = up
    }
}
