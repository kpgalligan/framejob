import Metal

/// Bloom on a 3D level (road map "stage-3d" ST6, spec §11 ST-13 as amended at ST6 (c)): the
/// filmed picture's light above `bloom.threshold` reference whites, softly kneed and weighed by
/// its coverage, run down a chain of half-size levels — `stageBloomLevels` of them, so the halo's
/// radius is the same share of the frame at every size — and back up by a tent, each level added
/// and the sum divided by the level count, so the halo keeps the light it took. The result is
/// the destination-sized B the composite mixes in at `bloom.strength` and spills outside the card
/// (`framejob_stage_composite_fragment`). The threshold and the mix are the core's
/// (`recipe_stage.rs`); nothing here derives one. Every level comes from `stage.surfaces` and is
/// given back before this returns, but B, which the caller gives back.
extension MetalRenderer {
    /// The chain's level count for a target `height` pixels tall: `max(1, floor(log₂ height) −
    /// 4)` — 7 at 2160, 6 at 1080, 5 at 540 (ST-13).
    static func stageBloomLevels(height: Int) -> Int {
        let octaves = Int(log2(Double(max(1, height))).rounded(.down))
        return max(1, octaves - 4)
    }

    /// B for `filmed`, the level's filmed picture (premultiplied, over reference white): the
    /// threshold, the down steps and the up steps (module doc). Every throw leaves every pass it
    /// opened suspended and gives back every texture it took.
    func encodeStageBloom(
        _ look: RecipeStageLook, filmed: MTLTexture, buffer: MTLCommandBuffer
    ) throws -> MTLTexture {
        var taken: [MTLTexture] = []
        defer { taken.forEach { stage.surfaces.give($0) } }
        func take(_ width: Int, _ height: Int) throws -> MTLTexture {
            guard let texture = stage.surfaces.take(width: width, height: height, mipmapped: false)
            else { throw StageError.noSurface }
            taken.append(texture)
            return texture
        }

        // The light kept above the threshold, at the filmed picture's size.
        let kept = try take(filmed.width, filmed.height)
        var u = StageBloomUniforms()
        u.threshold = Float(max(look.bloom.threshold, 0))
        try bloomDraw(into: kept, pipeline: stage.bloom.threshold, buffer: buffer) { encoder in
            encoder.setFragmentBytes(&u, length: MemoryLayout<StageBloomUniforms>.stride, index: 0)
            encoder.setFragmentTexture(filmed, index: 0)
        }

        // Down: n half-size levels, each four bilinear taps at ±1 texel of the one above.
        let n = Self.stageBloomLevels(height: filmed.height)
        var levels: [MTLTexture] = []
        var source = kept
        for _ in 0..<n {
            let next = try take(max(1, (source.width + 1) / 2), max(1, (source.height + 1) / 2))
            var d = StageBloomUniforms()
            d.texelX = 1 / Float(source.width)
            d.texelY = 1 / Float(source.height)
            let from = source
            try bloomDraw(into: next, pipeline: stage.bloom.down, buffer: buffer) { encoder in
                encoder.setFragmentBytes(
                    &d, length: MemoryLayout<StageBloomUniforms>.stride, index: 0)
                encoder.setFragmentTexture(from, index: 0)
            }
            levels.append(next)
            source = next
        }

        // Up: from the smallest, each level plus the tent of the one below it.
        var upper = levels[n - 1]
        for k in stride(from: n - 2, through: 0, by: -1) {
            let own = levels[k]
            let sum = try take(own.width, own.height)
            var up = StageBloomUniforms()
            up.texelX = 1 / Float(upper.width)
            up.texelY = 1 / Float(upper.height)
            up.add = 1
            let smaller = upper
            try bloomDraw(into: sum, pipeline: stage.bloom.up, buffer: buffer) { encoder in
                encoder.setFragmentBytes(
                    &up, length: MemoryLayout<StageBloomUniforms>.stride, index: 0)
                encoder.setFragmentTexture(smaller, index: 0)
                encoder.setFragmentTexture(own, index: 1)
            }
            upper = sum
        }

        // B at the filmed picture's size: the last tent over the level count.
        guard
            let result = stage.surfaces.take(
                width: filmed.width, height: filmed.height, mipmapped: false)
        else { throw StageError.noSurface }
        var last = StageBloomUniforms()
        last.texelX = 1 / Float(upper.width)
        last.texelY = 1 / Float(upper.height)
        last.divisor = Float(n)
        let smallest = upper
        do {
            try bloomDraw(into: result, pipeline: stage.bloom.up, buffer: buffer) { encoder in
                encoder.setFragmentBytes(
                    &last, length: MemoryLayout<StageBloomUniforms>.stride, index: 0)
                encoder.setFragmentTexture(smallest, index: 0)
                encoder.setFragmentTexture(filmed, index: 1)
            }
        } catch {
            stage.surfaces.give(result)
            throw error
        }
        return result
    }

    /// One full-frame draw of `pipeline` into `target`, cleared, with the renderer's
    /// clamp-to-edge sampler; `bind` sets its inputs.
    private func bloomDraw(
        into target: MTLTexture, pipeline: MTLRenderPipelineState, buffer: MTLCommandBuffer,
        bind: (MTLRenderCommandEncoder) -> Void
    ) throws {
        var pass = DestinationPass(
            buffer: buffer, target: target, clear: MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0),
            pipeline: pipeline, sampler: sampler)
        guard let encoder = pass.open() else { throw StageError.noSurface }
        bind(encoder)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        pass.suspend()
    }
}
