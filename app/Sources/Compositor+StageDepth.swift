import Metal

/// Depth of field (road map "stage-3d" ST4, spec §11 ST-10 and ST-11 as amended at ST4): a level
/// whose `aperture` is above 0 is filmed through the lens instead of the pinhole, by its `dof`
/// method, into the filmed target `encodeStage` composites. The aperture, the focus distance and
/// the method are the core's (`stage_camera.rs`, `recipe_stage.rs`); nothing here derives one.
/// Every target comes from `stage.surfaces` and is given back before this returns, and every
/// sum is premultiplied.
///
/// - *Accumulated*: N lens samples on a golden-angle disc of the aperture's radius, each a draw
///   of `framejob_stage_lens_fragment` added at 1/N into an `rgba32Float` target, then resolved
///   into `filmed` rounded to the nearest half. A level with sub-frame cameras (ST-12 as amended
///   at ST5) draws sample i from camera i mod C, so its camera's move blurs in the same samples.
/// - *Gathered*: the pinhole picture (clip and wipe off) into a mipmapped surface, each tile's
///   largest circle of confusion, their 9 × 9 dilation, and N taps gathered per pixel into
///   `filmed`, the clip and the wipe applied there.
extension MetalRenderer {
    /// N, the lens samples and the taps (ST-10 as amended at ST4): `min(256, max(32,
    /// round(256 × r²)))`, r the pass's width over its canvas's width, so a disc's samples keep
    /// their spacing in output pixels at every Preview Quality.
    static func stageSamples(destinationWidth: Int, canvasWidth: Int) -> Int {
        let r = Double(max(1, destinationWidth)) / Double(max(1, canvasWidth))
        return min(256, max(32, Int((256 * r * r).rounded())))
    }

    /// The accumulated method's sample count over `cameras` sub-frame cameras (ST-10 as amended at
    /// ST5): the rule's `samples` with one camera; one per camera when no camera's opening is
    /// `open` (each sample a pinhole); else `samples` rounded up to a multiple of `cameras`, so
    /// every camera draws as many lens samples.
    static func stageShutterSamples(_ samples: Int, cameras: Int, open: Bool) -> Int {
        guard cameras > 1 else { return samples }
        guard open else { return cameras }
        return (samples + cameras - 1) / cameras * cameras
    }

    /// Lens point `index` of `count` on the unit disc: radius `√((i + 0.5) ÷ N)` at angle
    /// `i × π(3 − √5)`, the golden-angle spiral, so N points cover the disc evenly.
    static func stageLensPoint(_ index: Int, of count: Int) -> SIMD2<Float> {
        let radius = (Double(index) + 0.5) / Double(max(1, count))
        let angle = Double(index) * Double.pi * (3 - 5.0.squareRoot())
        return SIMD2(Float(radius.squareRoot() * cos(angle)), Float(radius.squareRoot() * sin(angle)))
    }

    /// `level`, its decoded twin `linear`, filmed through the lens into `filmed` (the pass's size)
    /// with `films`, the pinhole's block per camera — one, or one per sub-frame camera (ST-12 as
    /// amended at ST5) — and `light`, the stage's light on each sample (ST-13 as amended at ST6),
    /// by the level's method. Every throw leaves every pass it opened suspended.
    func encodeStageDepth(
        _ level: RecipeStage, films: [StageFilmUniforms], light: StageLightUniforms,
        linear: MTLTexture, into filmed: MTLTexture, samples: Int, buffer: MTLCommandBuffer
    ) throws {
        guard let film = films.first else { return }
        var lens = StageLensUniforms()
        lens.focus = Float(max(level.cameras.first?.focus ?? 1, 1e-6))
        lens.aperture = Float(max(level.aperture, 0))
        lens.pxPerFrame = film.sizeWidth * film.frameScale / max(film.canvasPerDestX, 1e-6)
        lens.cocCap = 0.04 * lens.pxPerFrame
        lens.taps = Float(max(1, samples))
        lens.tile = max(1, (lens.cocCap / 4).rounded(.up))
        switch level.dof {
        case .accumulated:
            try encodeAccumulated(
                level, films: films, lens: lens, light: light, linear: linear, into: filmed,
                samples: samples, buffer: buffer)
        case .gathered:
            try encodeGathered(
                film: film, lens: lens, light: light, linear: linear, into: filmed, buffer: buffer)
        }
    }

    /// The accumulated method: N lens samples added at 1/N, sample i from camera i mod C with
    /// that camera's focus and aperture, then the resolve.
    private func encodeAccumulated(
        _ level: RecipeStage, films: [StageFilmUniforms], lens: StageLensUniforms,
        light: StageLightUniforms, linear: MTLTexture, into filmed: MTLTexture, samples: Int,
        buffer: MTLCommandBuffer
    ) throws {
        guard
            let sum = stage.surfaces.take(
                width: filmed.width, height: filmed.height, mipmapped: false,
                format: .rgba32Float)
        else { throw StageError.noSurface }
        defer { stage.surfaces.give(sum) }
        let clear = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        var added = DestinationPass(
            buffer: buffer, target: sum, clear: clear, pipeline: stage.depth.accumulate,
            sampler: stage.sampler)
        guard let encoder = added.open() else { throw StageError.noSurface }
        let n = max(1, samples)
        let weight = 1 / Float(n)
        encoder.setBlendColor(red: weight, green: weight, blue: weight, alpha: weight)
        encoder.setFragmentTexture(linear, index: 0)
        var lit = light
        encoder.setFragmentBytes(&lit, length: MemoryLayout<StageLightUniforms>.stride, index: 2)
        var l = lens
        for index in 0..<n {
            let shot = index % films.count
            var f = films[shot]
            encoder.setFragmentBytes(&f, length: MemoryLayout<StageFilmUniforms>.stride, index: 0)
            if films.count > 1, shot < level.cameras.count {
                let camera = level.cameras[shot]
                l.focus = Float(max(camera.focus, 1e-6))
                l.aperture = Float(max(camera.aperture ?? level.aperture, 0))
            }
            let point = Self.stageLensPoint(index, of: n) * l.aperture
            l.lensX = point.x
            l.lensY = point.y
            encoder.setFragmentBytes(&l, length: MemoryLayout<StageLensUniforms>.stride, index: 1)
            encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        }
        added.suspend()
        var resolved = DestinationPass(
            buffer: buffer, target: filmed, clear: clear, pipeline: stage.depth.resolve,
            sampler: stage.sampler)
        guard let resolve = resolved.open() else { throw StageError.noSurface }
        resolve.setFragmentTexture(sum, index: 0)
        resolve.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        resolved.suspend()
    }

    /// The gathered method: the pinhole picture and its mips, the tiles, their dilation, then
    /// the gather.
    private func encodeGathered(
        film: StageFilmUniforms, lens: StageLensUniforms, light: StageLightUniforms,
        linear: MTLTexture, into filmed: MTLTexture, buffer: MTLCommandBuffer
    ) throws {
        let clear = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        guard
            let pinhole = stage.surfaces.take(
                width: filmed.width, height: filmed.height, mipmapped: true)
        else { throw StageError.noSurface }
        defer { stage.surfaces.give(pinhole) }
        // The pinhole with the clip and the wipe off: both apply to the gathered pixel.
        var sharp = film
        sharp.clipEnabled = 0
        sharp.wipe = 0
        var lit = light
        try draw(
            into: pinhole, pipeline: stage.film, clear: clear, buffer: buffer
        ) { encoder in
            encoder.setFragmentBytes(&sharp, length: MemoryLayout<StageFilmUniforms>.stride, index: 0)
            encoder.setFragmentBytes(&lit, length: MemoryLayout<StageLightUniforms>.stride, index: 2)
            encoder.setFragmentTexture(linear, index: 0)
        }
        if pinhole.mipmapLevelCount > 1 {
            guard let blit = buffer.makeBlitCommandEncoder() else { throw StageError.noSurface }
            blit.generateMipmaps(for: pinhole)
            blit.endEncoding()
        }
        let side = Int(lens.tile)
        let columns = (filmed.width + side - 1) / side
        let rows = (filmed.height + side - 1) / side
        guard
            let tiles = stage.surfaces.take(
                width: columns, height: rows, mipmapped: false, format: .r16Float),
            let dilated = stage.surfaces.take(
                width: columns, height: rows, mipmapped: false, format: .r16Float)
        else { throw StageError.noSurface }
        defer {
            stage.surfaces.give(tiles)
            stage.surfaces.give(dilated)
        }
        var f = film
        var l = lens
        try draw(into: tiles, pipeline: stage.depth.tiles, clear: clear, buffer: buffer) { encoder in
            encoder.setFragmentBytes(&f, length: MemoryLayout<StageFilmUniforms>.stride, index: 0)
            encoder.setFragmentBytes(&l, length: MemoryLayout<StageLensUniforms>.stride, index: 1)
        }
        try draw(into: dilated, pipeline: stage.depth.dilate, clear: clear, buffer: buffer) {
            $0.setFragmentTexture(tiles, index: 0)
        }
        try draw(into: filmed, pipeline: stage.depth.gather, clear: clear, buffer: buffer) {
            encoder in
            encoder.setFragmentBytes(&f, length: MemoryLayout<StageFilmUniforms>.stride, index: 0)
            encoder.setFragmentBytes(&l, length: MemoryLayout<StageLensUniforms>.stride, index: 1)
            encoder.setFragmentTexture(pinhole, index: 0)
            encoder.setFragmentTexture(dilated, index: 1)
        }
    }

    /// One full-frame draw of `pipeline` into a cleared `target`, `bind` setting its inputs.
    private func draw(
        into target: MTLTexture, pipeline: MTLRenderPipelineState, clear: MTLClearColor,
        buffer: MTLCommandBuffer, bind: (MTLRenderCommandEncoder) -> Void
    ) throws {
        var pass = DestinationPass(
            buffer: buffer, target: target, clear: clear, pipeline: pipeline,
            sampler: stage.sampler)
        guard let encoder = pass.open() else { throw StageError.noSurface }
        bind(encoder)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        pass.suspend()
    }
}
