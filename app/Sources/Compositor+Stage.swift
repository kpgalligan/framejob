import AVFoundation
import CoreVideo
import Metal

/// A 3D level (road map "stage-3d" ST2, ST3, spec §11 ST-7, ST-8, ST-10): the run of layers
/// whose `stage` names a level is drawn flat onto a surface of its own — the level's container
/// canvas at the pass's scale, doubled when the level says `surface` 2 — exactly as the canvas
/// draws its layers (`encodeLayers`, one stage depth deeper, so a level inside it is filmed onto
/// it and a dissolve inside it is mixed on it), and every 2D key, shadow and blur keeps its
/// meaning on the card; that surface is decoded into a mipmapped twin in linear light over
/// reference white; the twin is filmed by the level's pinhole camera into a target the pass's
/// size, a push, slide or wipe played there; and the filmed picture is laid on the pass once
/// with the level's opacity, blend mode, matte cut and fade. Which layers are filmed, and every
/// number of the camera, are the core's (`recipe_stage_walk.rs`, `recipe_stage.rs`,
/// `stage_camera.rs`); nothing here re-derives one. `encodeLayers` sends a run here.
extension MetalRenderer {
    /// The longest edge a surface may take (ST-10).
    static let maxStageSurface = 8192.0

    /// `run`, filmed in `level`, laid on `pass`; `depth` and `filmed` are the dissolve and stage
    /// depths `encodeLayers` reached it at. Every throw leaves every pass it opened, and `pass`,
    /// suspended.
    func encodeStage(
        _ run: [RecipeLayer], level: RecipeStage, depth: Int, filmed: Int,
        among all: [RecipeLayer], coverage: MatteCoverage, canvas: RecipeCanvas,
        pass: inout DestinationPass, request: AVAsynchronousVideoCompositionRequest,
        instruction: RecipeInstruction?, live: inout [CVMetalTexture]
    ) throws {
        // (a) The mattes cutting the filmed picture, resolved before the pass opened.
        guard let cut = coverage.texture(cut: level.matte) else {
            pass.suspend()
            throw MatteError.unordered
        }
        pass.suspend()

        // (b) The card: the run drawn flat on a cleared surface of the container's size at the
        // pass's scale, times `surface`, its long edge capped keeping the aspect.
        let container = level.sizeCG
        let ratio = Double(pass.target.width) / Double(max(1, canvas.width))
        var width = (container.width * ratio).rounded() * Double(max(1, level.surface))
        var height = (container.height * ratio).rounded() * Double(max(1, level.surface))
        let long = max(width, height)
        if long > Self.maxStageSurface {
            width = (width * Self.maxStageSurface / long).rounded()
            height = (height * Self.maxStageSurface / long).rounded()
        }
        let surfaceSize = CGSize(width: max(1, width), height: max(1, height))
        guard
            let surface = stage.surfaces.take(
                width: Int(surfaceSize.width), height: Int(surfaceSize.height), mipmapped: false)
        else { throw StageError.noSurface }
        defer { stage.surfaces.give(surface) }
        let card = Self.cardCanvas(level, like: canvas)
        let clear = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        var drawn = DestinationPass(
            buffer: pass.buffer, target: surface, clear: clear, pipeline: pipeline,
            sampler: sampler)
        guard drawn.open() != nil else { throw StageError.noSurface }
        do {
            try encodeLayers(
                run, depth: depth, filmed: filmed + 1, among: all, coverage: coverage,
                canvas: card, pass: &drawn, request: request, instruction: instruction,
                live: &live)
        } catch {
            drawn.suspend()
            throw error
        }
        drawn.suspend()

        // (c) Decoded into a mipmapped twin, its mips made from light.
        guard
            let linear = stage.surfaces.take(
                width: surface.width, height: surface.height, mipmapped: true)
        else { throw StageError.noSurface }
        defer { stage.surfaces.give(linear) }
        var decoded = DestinationPass(
            buffer: pass.buffer, target: linear, clear: clear, pipeline: stage.decode,
            sampler: sampler)
        guard let decoder = decoded.open() else { throw StageError.noSurface }
        var d = StageDecodeUniforms()
        d.hlg = canvas.output == .hlg ? 1 : 0
        d.linear = canvas.blending == .linear ? 1 : 0
        decoder.setFragmentBytes(&d, length: MemoryLayout<StageDecodeUniforms>.stride, index: 0)
        decoder.setFragmentTexture(surface, index: 0)
        decoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        decoded.suspend()
        if linear.mipmapLevelCount > 1 {
            guard let blit = pass.buffer.makeBlitCommandEncoder() else {
                throw StageError.noSurface
            }
            blit.generateMipmaps(for: linear)
            blit.endEncoding()
        }

        // (d) Filmed into a target the pass's size: through the lens when the level has an
        // aperture (ST-7 as amended at ST4) or, accumulated, sub-frame cameras (ST-12 as
        // amended at ST5), one block per camera; else by the pinhole.
        guard let filmed = takeScratch(like: pass.target) else { throw StageError.noSurface }
        defer { giveScratch(filmed) }
        var f = Self.filmUniforms(level, canvas: canvas, destination: pass.target)
        let shutter = level.dof == .accumulated && level.cameras.count > 1
        if level.aperture > 0 || shutter {
            let films =
                shutter
                ? level.cameras.indices.map {
                    Self.filmUniforms(level, camera: $0, canvas: canvas, destination: pass.target)
                } : [f]
            let open = !shutter || level.cameras.contains { ($0.aperture ?? level.aperture) > 0 }
            let rule = Self.stageSamples(
                destinationWidth: pass.target.width, canvasWidth: canvas.width)
            try encodeStageDepth(
                level, films: films, linear: linear, into: filmed,
                samples: Self.stageShutterSamples(rule, cameras: films.count, open: open),
                buffer: pass.buffer)
        } else {
            var shot = DestinationPass(
                buffer: pass.buffer, target: filmed, clear: clear, pipeline: stage.film,
                sampler: stage.sampler)
            guard let film = shot.open() else { throw StageError.noSurface }
            film.setFragmentBytes(&f, length: MemoryLayout<StageFilmUniforms>.stride, index: 0)
            film.setFragmentTexture(linear, index: 0)
            film.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            shot.suspend()
        }

        // (e) Laid on the pass once.
        guard let out = pass.open() else { throw StageError.noSurface }
        out.setRenderPipelineState(stage.composite)
        var c = StageCompositeUniforms()
        c.blendMode = Float(level.blend.shaderCode)
        c.opacity = Float(min(max(level.opacity, 0), 1))
        c.hlg = d.hlg
        c.linear = d.linear
        c.destWidth = Float(max(1, pass.target.width))
        c.destHeight = Float(max(1, pass.target.height))
        // A fade through black or white plays at the composite (ST-8 as amended at ST3).
        if let transition = level.transition {
            c.transitionKind = TransitionCode.code(transition.kind)
            c.transitionProgress = Float(min(max(transition.progress, 0), 1))
            c.transitionIncoming = transition.isIncoming ? 1 : 0
            if canvas.output == .hlg {
                c.liftedWhite = InputConversions.liftSDR(SIMD3<Float>(1, 1, 1)).x
            }
        }
        out.setFragmentBytes(&c, length: MemoryLayout<StageCompositeUniforms>.stride, index: 0)
        out.setFragmentTexture(filmed, index: 0)
        out.setFragmentTexture(cut, index: 1)
        out.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        // Back to the pass's own pipeline, so the next layer inherits the state
        // `DestinationPass.open()` promises.
        out.setRenderPipelineState(pass.pipeline)
    }

    /// The canvas a level's card is drawn as: the level's container size, with the pass's
    /// background, dynamic range and blending.
    static func cardCanvas(_ level: RecipeStage, like canvas: RecipeCanvas) -> RecipeCanvas {
        let size = level.sizeCG
        return RecipeCanvas(
            width: Int(size.width), height: Int(size.height),
            background: canvas.background, output: canvas.output, blending: canvas.blending)
    }

    /// The film pass's block: the destination in canvas pixels, the container's placement and
    /// clip rectangle (the identity on the timeline), the card, the level's camera `index` (the
    /// first by default) with its own focal and placement when it carries them (ST-12 as amended
    /// at ST5), and its push, slide or wipe.
    static func filmUniforms(
        _ level: RecipeStage, camera index: Int = 0, canvas: RecipeCanvas,
        destination: MTLTexture
    ) -> StageFilmUniforms {
        let shot = level.cameras.indices.contains(index) ? level.cameras[index] : nil
        var u = StageFilmUniforms()
        // A push or slide moves the filmed picture by the layer stage's offset in canvas
        // pixels, a slide's outgoing half not at all; a wipe's edge is drawn in the film, in
        // the container's box (ST-8 as amended at ST3).
        if let transition = level.transition {
            let code = TransitionCode.code(transition.kind)
            let direction = TransitionCode.direction(transition.kind)
            let p = Float(min(max(transition.progress, 0), 1))
            let incoming = transition.isIncoming
            let travel: Float =
                code == 4 ? (incoming ? p - 1 : p) : code == 5 && incoming ? p - 1 : 0
            u.offsetX = direction.x * Float(max(1, canvas.width)) * travel
            u.offsetY = direction.y * Float(max(1, canvas.height)) * travel
            if code == 6 {
                u.wipe = 1
                u.wipeProgress = p
                u.wipeIncoming = incoming ? 1 : 0
                u.wipeDirX = direction.x
                u.wipeDirY = direction.y
            }
        }
        u.canvasWidth = Float(max(1, canvas.width))
        u.canvasHeight = Float(max(1, canvas.height))
        u.canvasPerDestX = u.canvasWidth / Float(max(1, destination.width))
        u.canvasPerDestY = u.canvasHeight / Float(max(1, destination.height))
        let size = level.sizeCG
        u.sizeWidth = Float(size.width)
        u.sizeHeight = Float(size.height)
        if let frame = shot?.frame ?? level.frame {
            u.frameX = Float(frame.x)
            u.frameY = Float(frame.y)
            u.frameScale = Float(max(frame.scale, 0.0001))
            u.frameRotation = Float(frame.rotation * .pi / 180)
            if let rect = frame.clipRect {
                u.clipEnabled = 1
                u.clipX = Float(rect.x)
                u.clipY = Float(rect.y)
                u.clipW = Float(max(rect.w, 0))
                u.clipH = Float(max(rect.h, 0))
                u.clipRotation = Float(rect.rotation * .pi / 180)
            }
        }
        if level.card.count >= 2 {
            u.cardWidth = Float(level.card[0])
            u.cardHeight = Float(level.card[1])
        }
        u.focal = Float(shot?.focal ?? level.focal)
        guard let camera = shot else { return u }
        let v = { (values: [Double], k: Int, fallback: Double) -> Float in
            Float(values.count > k ? values[k] : fallback)
        }
        u.eyeX = v(camera.eye, 0, 0)
        u.eyeY = v(camera.eye, 1, 0)
        u.eyeZ = v(camera.eye, 2, 1)
        u.rightX = v(camera.right, 0, 1)
        u.rightY = v(camera.right, 1, 0)
        u.rightZ = v(camera.right, 2, 0)
        u.upX = v(camera.up, 0, 0)
        u.upY = v(camera.up, 1, 1)
        u.upZ = v(camera.up, 2, 0)
        u.forwardX = v(camera.forward, 0, 0)
        u.forwardY = v(camera.forward, 1, 0)
        u.forwardZ = v(camera.forward, 2, -1)
        return u
    }

    /// A transparent-cleared scratch target the size of `target`: the matte pool's composite
    /// when `target` is the pool's size (the destination's), a `StageSurfaces` texture
    /// otherwise, so a blurred layer inside a doubled or nest-sized surface accumulates at that
    /// surface's size. Given back by `giveScratch`.
    func takeScratch(like target: MTLTexture) -> MTLTexture? {
        let pool = mattePool.size
        if target.width == pool.width, target.height == pool.height {
            return mattePool.takeComposite()
        }
        return stage.surfaces.take(width: target.width, height: target.height, mipmapped: false)
    }

    /// `texture`, taken by `takeScratch`, given back to whichever pool made it.
    func giveScratch(_ texture: MTLTexture) {
        mattePool.giveComposite(texture)
        stage.surfaces.give(texture)
    }
}
