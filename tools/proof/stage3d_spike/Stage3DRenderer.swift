// The stage-3d look spike's renderer: the device, the pipelines, the targets,
// the passes and their GPU times. Linear light in `rgba16Float` throughout,
// but the accumulation (`rgba32Float`), the tiles (`r16Float`) and the final
// (`bgra8Unorm`).

import Foundation
import Metal
import simd

enum Stage3DMethod: String {
    case accumulated, gathered
}

struct Stage3DOptions {
    var lensSamples: Int
    var gatherTaps: Int
    var fNumber: Float?
    var bloomStrength: Float?
    var bloomThreshold: Float?
    var emissionGain: Float?
}

struct Stage3DFrame {
    /// The finished picture (`bgra8Unorm`); valid until this method's next render.
    var final: MTLTexture
    /// The intermediate textures by pass name (`coc` among them for both methods).
    var textures: [String: MTLTexture]
    var camera: Stage3DCamera
    var gpuMilliseconds: [String: Double]
    var frame: Int
    var method: Stage3DMethod
    var cocCapPx: Float
}

struct Stage3DFocusReadback {
    var pixel: SIMD2<Int>
    var uvAtPixel: SIMD2<Float>
    var cocPx: Float
    var maxCocPx: Float
}

/// Stage3D.metal's `Stage3DUniforms`, field for field.
struct Stage3DUniforms {
    var eye = SIMD4<Float>()
    var right = SIMD4<Float>()
    var up = SIMD4<Float>()
    var forward = SIMD4<Float>()
    var lens = SIMD4<Float>()
    var view = SIMD4<Float>()
    var card = SIMD4<Float>()
    var light = SIMD4<Float>()
    var glass = SIMD4<Float>()
    var misc = SIMD4<Float>()
}

/// Stage3D.metal's `Stage3DPost`.
struct Stage3DPost {
    var p0 = SIMD4<Float>()
    var p1 = SIMD4<Float>()
    var p2 = SIMD4<Float>()
    var p3 = SIMD4<Float>()
    var p4 = SIMD4<Float>()
}

enum Stage3DRenderError: Error, CustomStringConvertible {
    case failed(String)
    var description: String {
        switch self {
        case .failed(let why): return why
        }
    }
}

/// One method's targets.
final class Stage3DTargets {
    var accumulation: MTLTexture?
    let dof: MTLTexture
    let pinhole: MTLTexture
    let coc: MTLTexture
    let tiles: MTLTexture
    let dilated: MTLTexture
    let threshold: MTLTexture
    let levels: [MTLTexture]   // bloom levels 1…n (index 0 is level 1)
    let ups: [MTLTexture]      // the up chain's sums at levels 1…n−1
    let bloom: MTLTexture
    let final: MTLTexture

    init(device: MTLDevice, width: Int, height: Int, tile: Int, accumulate: Bool) throws {
        func make(_ format: MTLPixelFormat, _ w: Int, _ h: Int, mipmapped: Bool = false) throws -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: w, height: h,
                                                             mipmapped: mipmapped)
            d.usage = [.renderTarget, .shaderRead]
            d.storageMode = .private
            guard let t = device.makeTexture(descriptor: d) else {
                throw Stage3DRenderError.failed("no \(format) texture at \(w) × \(h)")
            }
            return t
        }
        accumulation = accumulate ? try make(.rgba32Float, width, height) : nil
        dof = try make(.rgba16Float, width, height)
        pinhole = try make(.rgba16Float, width, height, mipmapped: true)
        coc = try make(.rgba16Float, width, height)
        let tw = (width + tile - 1) / tile, th = (height + tile - 1) / tile
        tiles = try make(.r16Float, tw, th)
        dilated = try make(.r16Float, tw, th)
        threshold = try make(.rgba16Float, width, height)
        let count = max(1, Int(floor(log2(Double(height)))) - 4)
        var levels: [MTLTexture] = []
        for k in 1...count {
            levels.append(try make(.rgba16Float, max(1, width >> k), max(1, height >> k)))
        }
        self.levels = levels
        var ups: [MTLTexture] = []
        for k in stride(from: 1, to: count, by: 1) {
            ups.append(try make(.rgba16Float, max(1, width >> k), max(1, height >> k)))
        }
        self.ups = ups
        bloom = try make(.rgba16Float, width, height)
        final = try make(.bgra8Unorm, width, height)
    }
}

final class Stage3DRenderer {
    let device: MTLDevice
    let queue: MTLCommandQueue
    let stage: Stage3DStage
    let width: Int
    let height: Int
    let cardSizeMM: SIMD2<Float>
    let picture: MTLTexture
    let tile: Int
    let cocCapPx: Float
    private let pictureSampler: MTLSamplerState
    private let linearSampler: MTLSamplerState
    private let scenePipeline: MTLRenderPipelineState
    private let accumulatePipeline: MTLRenderPipelineState
    private let resolvePipeline: MTLRenderPipelineState
    private let cocPipeline: MTLRenderPipelineState
    private let tilePipeline: MTLRenderPipelineState
    private let dilatePipeline: MTLRenderPipelineState
    private let gatherPipeline: MTLRenderPipelineState
    private let prefilterPipeline: MTLRenderPipelineState
    private let downPipeline: MTLRenderPipelineState
    private let upPipeline: MTLRenderPipelineState
    private let finishPipeline: MTLRenderPipelineState
    private let viewPipeline: MTLRenderPipelineState
    private let targets: [Stage3DMethod: Stage3DTargets]

    init(metallib: URL, picture: URL, pictureScale: Double, stage: Stage3DStage, width: Int,
         height: Int) throws {
        guard let device = MTLCreateSystemDefaultDevice(), let queue = device.makeCommandQueue() else {
            throw Stage3DRenderError.failed("no Metal device")
        }
        self.device = device
        self.queue = queue
        self.stage = stage
        self.width = width
        self.height = height
        let library = try device.makeLibrary(URL: metallib)
        self.picture = try stage3dLoadPicture(device: device, queue: queue, url: picture)
        let points = SIMD2<Float>(Float(Double(self.picture.width) / pictureScale),
                                  Float(Double(self.picture.height) / pictureScale))
        cardSizeMM = points * stage.card.mm_per_point
        tile = max(1, width / 120)
        cocCapPx = stage.dof.max_blur * Float(width)

        let ps = MTLSamplerDescriptor()
        ps.minFilter = .linear
        ps.magFilter = .linear
        ps.mipFilter = .linear
        ps.maxAnisotropy = 16
        ps.sAddressMode = .clampToEdge
        ps.tAddressMode = .clampToEdge
        pictureSampler = device.makeSamplerState(descriptor: ps)!
        let ls = MTLSamplerDescriptor()
        ls.minFilter = .linear
        ls.magFilter = .linear
        ls.mipFilter = .linear
        ls.sAddressMode = .clampToEdge
        ls.tAddressMode = .clampToEdge
        linearSampler = device.makeSamplerState(descriptor: ls)!

        func pipeline(_ fragment: String, _ format: MTLPixelFormat, additive: Bool = false) throws
            -> MTLRenderPipelineState {
            guard let vertex = library.makeFunction(name: "stage3d_fullscreen_vertex"),
                  let frag = library.makeFunction(name: fragment) else {
                throw Stage3DRenderError.failed("the library has no \(fragment)")
            }
            let d = MTLRenderPipelineDescriptor()
            d.label = fragment
            d.vertexFunction = vertex
            d.fragmentFunction = frag
            let attachment = d.colorAttachments[0]!
            attachment.pixelFormat = format
            if additive {
                attachment.isBlendingEnabled = true
                attachment.rgbBlendOperation = .add
                attachment.alphaBlendOperation = .add
                attachment.sourceRGBBlendFactor = .one
                attachment.destinationRGBBlendFactor = .one
                attachment.sourceAlphaBlendFactor = .one
                attachment.destinationAlphaBlendFactor = .one
            }
            do {
                return try device.makeRenderPipelineState(descriptor: d)
            } catch {
                throw Stage3DRenderError.failed("the device refuses the \(fragment) pipeline into \(format)"
                                                + (additive ? " with additive blending" : "") + ": \(error)")
            }
        }
        scenePipeline = try pipeline("stage3d_scene_fragment", .rgba16Float)
        accumulatePipeline = try pipeline("stage3d_scene_fragment", .rgba32Float, additive: true)
        resolvePipeline = try pipeline("stage3d_resolve_fragment", .rgba16Float)
        cocPipeline = try pipeline("stage3d_coc_fragment", .rgba16Float)
        tilePipeline = try pipeline("stage3d_coc_tile_fragment", .r16Float)
        dilatePipeline = try pipeline("stage3d_coc_dilate_fragment", .r16Float)
        gatherPipeline = try pipeline("stage3d_gather_fragment", .rgba16Float)
        prefilterPipeline = try pipeline("stage3d_bloom_prefilter_fragment", .rgba16Float)
        downPipeline = try pipeline("stage3d_bloom_down_fragment", .rgba16Float)
        upPipeline = try pipeline("stage3d_bloom_up_fragment", .rgba16Float)
        finishPipeline = try pipeline("stage3d_finish_fragment", .bgra8Unorm)
        viewPipeline = try pipeline("stage3d_view_fragment", .bgra8Unorm)
        targets = [
            .accumulated: try Stage3DTargets(device: device, width: width, height: height, tile: tile,
                                             accumulate: true),
            .gathered: try Stage3DTargets(device: device, width: width, height: height, tile: tile,
                                          accumulate: false),
        ]
    }

    var deviceName: String { device.name }

    func camera(frame: Int, fNumber: Float?) -> Stage3DCamera {
        stage3dCamera(stage, frame: frame, cardSizeMM: cardSizeMM, width: width, height: height,
                      fNumber: fNumber)
    }

    // ---- uniforms -------------------------------------------------------------

    private func uniforms(_ camera: Stage3DCamera, lens: SIMD2<Float>, jitter: SIMD2<Float>,
                          weight: Float, gain: Float) -> Stage3DUniforms {
        var u = Stage3DUniforms()
        u.eye = SIMD4(camera.eye, 0)
        u.right = SIMD4(camera.right, 0)
        u.up = SIMD4(camera.up, 0)
        u.forward = SIMD4(camera.forward, 0)
        u.lens = SIMD4(lens.x, lens.y, jitter.x, jitter.y)
        u.view = SIMD4(Float(width), Float(height), camera.fPx, camera.focusDistance)
        u.card = SIMD4(cardSizeMM.x, cardSizeMM.y, stage.card.corner_radius_pt * stage.card.mm_per_point,
                       camera.aperture / 2)
        let light = stage.light
        let foot = stage3dCardPoint(uv: SIMD2(light.at_uv[0], light.at_uv[1]), cardSizeMM: cardSizeMM)
        u.light = SIMD4(foot.x, foot.y, light.height_mm, light.intensity)
        u.glass = SIMD4(light.size_deg * Float.pi / 180, light.pool, light.environment,
                        0.5 * light.height_mm)
        u.misc = SIMD4(gain, weight, cocCapPx, 0)
        return u
    }

    private func post(frame: Int, camera: Stage3DCamera, strength: Float = 0, threshold: Float = 0,
                      taps: Int = 0) -> Stage3DPost {
        var p = Stage3DPost()
        p.p0 = SIMD4(Float(width), Float(height), camera.fPx, Float(frame))
        p.p1 = SIMD4(stage.film.exposure_ev, stage.film.shoulder_knee, stage.film.vignette, stage.film.grain)
        p.p2 = SIMD4(strength, threshold, cocCapPx, Float(taps))
        p.p3 = SIMD4(Float(tile), 0, 0, 0)
        p.p4 = SIMD4(Float(width), Float(height), 1, 0)
        return p
    }

    // ---- encoding ---------------------------------------------------------------

    private func pass(_ buffer: MTLCommandBuffer, into texture: MTLTexture, clear: Bool = false,
                      _ body: (MTLRenderCommandEncoder) -> Void) {
        let d = MTLRenderPassDescriptor()
        d.colorAttachments[0].texture = texture
        d.colorAttachments[0].loadAction = clear ? .clear : .dontCare
        d.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        d.colorAttachments[0].storeAction = .store
        let encoder = buffer.makeRenderCommandEncoder(descriptor: d)!
        body(encoder)
        encoder.endEncoding()
    }

    private func draw(_ encoder: MTLRenderCommandEncoder) {
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
    }

    /// N lens samples averaged in one pass into the rgba32Float accumulation,
    /// then copied to the method's `dof`.
    func encodeAccumulate(_ buffer: MTLCommandBuffer, camera: Stage3DCamera, samples: Int, gain: Float) {
        let set = targets[.accumulated]!
        let n = max(1, samples)
        pass(buffer, into: set.accumulation!, clear: true) { e in
            e.setRenderPipelineState(accumulatePipeline)
            e.setFragmentTexture(picture, index: 0)
            e.setFragmentSamplerState(pictureSampler, index: 0)
            for i in 0..<n {
                let lens = stage3dLensPoint(i, of: n)
                let jitter = SIMD2(stage3dHalton(i + 1, base: 2) - 0.5, stage3dHalton(i + 1, base: 3) - 0.5)
                var u = uniforms(camera, lens: lens, jitter: jitter, weight: 1 / Float(n), gain: gain)
                e.setFragmentBytes(&u, length: MemoryLayout<Stage3DUniforms>.stride, index: 0)
                draw(e)
            }
        }
        pass(buffer, into: set.dof) { e in
            e.setRenderPipelineState(resolvePipeline)
            e.setFragmentTexture(set.accumulation!, index: 0)
            draw(e)
        }
    }

    /// The pinhole scene (lens point 0, no jitter), then its mip chain.
    func encodePinhole(_ buffer: MTLCommandBuffer, method: Stage3DMethod, camera: Stage3DCamera, gain: Float) {
        let set = targets[method]!
        pass(buffer, into: set.pinhole) { e in
            e.setRenderPipelineState(scenePipeline)
            e.setFragmentTexture(picture, index: 0)
            e.setFragmentSamplerState(pictureSampler, index: 0)
            var u = uniforms(camera, lens: .zero, jitter: .zero, weight: 1, gain: gain)
            e.setFragmentBytes(&u, length: MemoryLayout<Stage3DUniforms>.stride, index: 0)
            draw(e)
        }
        let blit = buffer.makeBlitCommandEncoder()!
        blit.generateMipmaps(for: set.pinhole)
        blit.endEncoding()
    }

    /// The `coc` texture from the pinhole scene.
    func encodeCoc(_ buffer: MTLCommandBuffer, method: Stage3DMethod, camera: Stage3DCamera, gain: Float) {
        let set = targets[method]!
        pass(buffer, into: set.coc) { e in
            e.setRenderPipelineState(cocPipeline)
            e.setFragmentTexture(set.pinhole, index: 0)
            var u = uniforms(camera, lens: .zero, jitter: .zero, weight: 1, gain: gain)
            e.setFragmentBytes(&u, length: MemoryLayout<Stage3DUniforms>.stride, index: 0)
            draw(e)
        }
    }

    /// Tiles, their dilation and the gather into the gathered method's `dof`.
    func encodeGather(_ buffer: MTLCommandBuffer, camera: Stage3DCamera, frame: Int, taps: Int) {
        let set = targets[.gathered]!
        var p = post(frame: frame, camera: camera, taps: max(1, taps))
        pass(buffer, into: set.tiles) { e in
            e.setRenderPipelineState(tilePipeline)
            e.setFragmentBytes(&p, length: MemoryLayout<Stage3DPost>.stride, index: 0)
            e.setFragmentTexture(set.coc, index: 0)
            draw(e)
        }
        pass(buffer, into: set.dilated) { e in
            e.setRenderPipelineState(dilatePipeline)
            e.setFragmentTexture(set.tiles, index: 0)
            draw(e)
        }
        pass(buffer, into: set.dof) { e in
            e.setRenderPipelineState(gatherPipeline)
            e.setFragmentBytes(&p, length: MemoryLayout<Stage3DPost>.stride, index: 0)
            e.setFragmentTexture(set.pinhole, index: 0)
            e.setFragmentTexture(set.coc, index: 1)
            e.setFragmentTexture(set.dilated, index: 2)
            e.setFragmentSamplerState(linearSampler, index: 0)
            draw(e)
        }
    }

    /// T, the down chain, the up chain and the full-size blur(T).
    func encodeBloom(_ buffer: MTLCommandBuffer, method: Stage3DMethod, camera: Stage3DCamera, frame: Int,
                     threshold: Float) {
        let set = targets[method]!
        var p = post(frame: frame, camera: camera, threshold: threshold)
        pass(buffer, into: set.threshold) { e in
            e.setRenderPipelineState(prefilterPipeline)
            e.setFragmentBytes(&p, length: MemoryLayout<Stage3DPost>.stride, index: 0)
            e.setFragmentTexture(set.dof, index: 0)
            draw(e)
        }
        var source = set.threshold
        for level in set.levels {
            var q = p
            q.p4 = SIMD4(Float(level.width), Float(level.height), 1, 0)
            pass(buffer, into: level) { e in
                e.setRenderPipelineState(downPipeline)
                e.setFragmentBytes(&q, length: MemoryLayout<Stage3DPost>.stride, index: 0)
                e.setFragmentTexture(source, index: 0)
                e.setFragmentSamplerState(linearSampler, index: 0)
                draw(e)
            }
            source = level
        }
        let n = set.levels.count
        var smaller = set.levels[n - 1]
        for k in stride(from: n - 2, through: 0, by: -1) {  // level k + 1 (index k)
            let target = set.ups[k]
            var q = p
            q.p4 = SIMD4(Float(target.width), Float(target.height), 1, 1)
            pass(buffer, into: target) { e in
                e.setRenderPipelineState(upPipeline)
                e.setFragmentBytes(&q, length: MemoryLayout<Stage3DPost>.stride, index: 0)
                e.setFragmentTexture(smaller, index: 0)
                e.setFragmentTexture(set.levels[k], index: 1)
                e.setFragmentSamplerState(linearSampler, index: 0)
                draw(e)
            }
            smaller = target
        }
        var q = p
        q.p4 = SIMD4(Float(width), Float(height), Float(n), 0)
        pass(buffer, into: set.bloom) { e in
            e.setRenderPipelineState(upPipeline)
            e.setFragmentBytes(&q, length: MemoryLayout<Stage3DPost>.stride, index: 0)
            e.setFragmentTexture(smaller, index: 0)
            e.setFragmentTexture(set.threshold, index: 1)
            e.setFragmentSamplerState(linearSampler, index: 0)
            draw(e)
        }
    }

    func encodeFinish(_ buffer: MTLCommandBuffer, method: Stage3DMethod, camera: Stage3DCamera, frame: Int,
                      strength: Float) {
        let set = targets[method]!
        var p = post(frame: frame, camera: camera, strength: strength)
        pass(buffer, into: set.final) { e in
            e.setRenderPipelineState(finishPipeline)
            e.setFragmentBytes(&p, length: MemoryLayout<Stage3DPost>.stride, index: 0)
            e.setFragmentTexture(set.dof, index: 0)
            e.setFragmentTexture(set.threshold, index: 1)
            e.setFragmentTexture(set.bloom, index: 2)
            draw(e)
        }
    }

    /// One command buffer, committed and waited; answers its GPU milliseconds.
    @discardableResult
    func run(_ body: (MTLCommandBuffer) -> Void) throws -> Double {
        let buffer = queue.makeCommandBuffer()!
        body(buffer)
        buffer.commit()
        buffer.waitUntilCompleted()
        if let error = buffer.error { throw Stage3DRenderError.failed("the GPU failed: \(error)") }
        return (buffer.gpuEndTime - buffer.gpuStartTime) * 1000
    }

    // ---- a frame ----------------------------------------------------------------

    func render(frame: Int, method: Stage3DMethod, options: Stage3DOptions) throws -> Stage3DFrame {
        let camera = self.camera(frame: frame, fNumber: options.fNumber)
        let gain = options.emissionGain ?? stage.card.emission_gain
        let strength = options.bloomStrength ?? stage.bloom.strength
        let threshold = options.bloomThreshold ?? stage.bloom.threshold
        var ms: [String: Double] = [:]
        switch method {
        case .accumulated:
            ms["accumulated"] = try run { encodeAccumulate($0, camera: camera, samples: options.lensSamples,
                                                           gain: gain) }
            ms["readback"] = try run {
                encodePinhole($0, method: .accumulated, camera: camera, gain: gain)
                encodeCoc($0, method: .accumulated, camera: camera, gain: gain)
            }
        case .gathered:
            ms["scene"] = try run { encodePinhole($0, method: .gathered, camera: camera, gain: gain) }
            ms["gather"] = try run {
                encodeCoc($0, method: .gathered, camera: camera, gain: gain)
                encodeGather($0, camera: camera, frame: frame, taps: options.gatherTaps)
            }
        }
        ms["bloom"] = try run { encodeBloom($0, method: method, camera: camera, frame: frame, threshold: threshold) }
        ms["finish"] = try run { encodeFinish($0, method: method, camera: camera, frame: frame, strength: strength) }
        let set = targets[method]!
        var textures: [String: MTLTexture] = [
            method.rawValue: set.dof, "scene": set.pinhole, "coc": set.coc,
            "bloom_threshold": set.threshold, "bloom": set.bloom, "final": set.final,
        ]
        if method == .gathered {
            textures["tiles"] = set.tiles
            textures["dilated"] = set.dilated
        }
        return Stage3DFrame(final: set.final, textures: textures, camera: camera, gpuMilliseconds: ms,
                            frame: frame, method: method, cocCapPx: cocCapPx)
    }

    /// The focus point read back from the rendered `coc` texture: the texel
    /// `stage3dProject` puts the frame's focus uv on, its r and its card uv,
    /// and the largest r over the covered texels. nil when the focus point is
    /// behind the camera, off the frame or on a texel with coverage under 0.5.
    func focusReadback(_ frame: Stage3DFrame) throws -> Stage3DFocusReadback? {
        let coc = try readHalf4(frame.textures["coc"]!)
        guard let point = stage3dProject(frame.camera, uv: frame.camera.pose.focusUV, cardSizeMM: cardSizeMM,
                                         width: width, height: height) else { return nil }
        let x = Int(floor(point.x)), y = Int(floor(point.y))
        guard x >= 0, y >= 0, x < width, y < height else { return nil }
        let i = (y * width + x) * 4
        guard coc[i + 3] >= 0.5 else { return nil }
        var maxR: Float = 0
        var j = 0
        while j < coc.count {
            if coc[j + 3] >= 0.5 { maxR = max(maxR, coc[j]) }
            j += 4
        }
        return Stage3DFocusReadback(pixel: SIMD2(x, y), uvAtPixel: SIMD2(coc[i + 1], coc[i + 2]),
                                    cocPx: coc[i], maxCocPx: maxR)
    }

    // ---- read-back and pass pictures ---------------------------------------------

    func readHalf4(_ texture: MTLTexture) throws -> [Float] {
        try stage3dReadHalf4(device: device, queue: queue, texture: texture)
    }

    func readBGRA(_ texture: MTLTexture) throws -> [UInt8] {
        try stage3dReadBytes(device: device, queue: queue, texture: texture, bytesPerPixel: 4)
    }

    /// A pass picture through `stage3d_view_fragment` (modes: 0 linear, 1
    /// depth, 2 coc, 3 difference), as tight BGRA bytes.
    func view(mode: Int, first: MTLTexture, second: MTLTexture? = nil, near: Float = 0,
              far: Float = 1) throws -> [UInt8] {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: width, height: height,
                                                         mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]
        d.storageMode = .private
        guard let out = device.makeTexture(descriptor: d) else { throw Stage3DRenderError.failed("no view texture") }
        var p = Stage3DPost()
        p.p0 = SIMD4(Float(width), Float(height), 1, 0)
        p.p1 = SIMD4(stage.film.exposure_ev, 0, 0, 0)
        p.p2 = SIMD4(0, 0, cocCapPx, 0)
        p.p3 = SIMD4(Float(tile), Float(mode), near, far)
        try run { buffer in
            pass(buffer, into: out) { e in
                e.setRenderPipelineState(viewPipeline)
                e.setFragmentBytes(&p, length: MemoryLayout<Stage3DPost>.stride, index: 0)
                e.setFragmentTexture(first, index: 0)
                e.setFragmentTexture(second ?? first, index: 1)
                draw(e)
            }
        }
        return try readBGRA(out)
    }
}
