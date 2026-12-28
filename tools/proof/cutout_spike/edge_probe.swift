// Road map "creator-jobs" CO-S3 on S-KEY1 (#439): the edge candidates, standalone.
//
//   edge_probe quality <movie> <masks> <mask_w> <mask_h> <truth> <band> <stride> <phase>
//                      <out.json> <variant>…
//   edge_probe cover   <movie> <masks> <mask_w> <mask_h> <frame> <out> - - - <variant>…
//   edge_probe cost    <movie> <masks> <mask_w> <mask_h> <width> <height> <frames> <runs>
//                      <out.json> <variant>…
//
// A variant is one of (numbers are `edge_probe.metal`'s parameters):
//   raw                      the mask itself, bilinear, no remap
//   r0:<edge>:<feather>      bilinear, then the app's remap (`cutoutCover`)
//   r1:<space>:<colour>      a joint bilateral upsample in the layer stage: 3 × 3 mask texels,
//                            weighted by a Gaussian of `space` texels and one of the picture's
//                            colour distance, `colour` in 0…1 of an sRGB-coded channel; then r0
//   r2m:<radius>:<eps>       a guided filter (He, Sun, Tang; the colour guide) at twice the
//                            mask's size, `radius` in its pixels: the filtered mask, bilinear;
//                            then r0
//   r2c:<radius>:<eps>       the same pass, its two coefficient maps read bilinearly and applied
//                            to the picture's own pixel; then r0
//   r2g:<radius>:<eps>       r2c with the picture's luma as the guide: one texture of moments
//                            instead of four, so about a quarter of the pass
//
// `quality` draws each variant's coverage at the picture's size on every frame n with
// n % stride == phase and answers, per variant, each frame's B (the mean |coverage − truth|
// over the band) and J (the IoU of coverage > 0.5 against truth > 0.5), summed on the GPU.
// `s` is each frame's shimmer: the mean |coverage − the last frame's| over the band, for the
// steadiness of an edge on the still segment (truth's own is the row `truth`); −1 when the
// last frame was not read.
// `cover` writes one frame's coverage, an 8-bit plane at the picture's size a variant, to look
// at. `truth` and `band` are 8-bit planes at the picture's size, one a frame (`skey1.py`).
//
// `cost` draws one layer (the picture over a background, premultiplied) at width × height with
// each variant's coverage, `frames` command buffers a sample, `runs` runs with the variants
// interleaved frame by frame, r0 always among them; answers each run's median GPU
// milliseconds, the pre-pass included. The picture, mask and target are the same for all.
import AVFoundation
import CoreVideo
import Foundation
import Metal

func die(_ message: String) -> Never {
    FileHandle.standardError.write(Data("edge_probe: \(message)\n".utf8))
    exit(1)
}

struct Params {
    var kind: UInt32 = 0  // 0 raw, 1 r0, 2 r1, 3 r2m, 4 r2c, 5 r2g
    var radius: Int32 = 0
    var edge: Float = 0
    var feather: Float = 0
    var space: Float = 0
    var colour: Float = 0
    var eps: Float = 0
    var pad: Float = 0
}

func variant(_ name: String) -> Params {
    let parts = name.split(separator: ":").map(String.init)
    func number(_ i: Int) -> Float {
        guard parts.count > i, let v = Float(parts[i]) else { die("variant \(name)") }
        return v
    }
    var p = Params()
    switch parts[0] {
    case "raw": p.kind = 0
    case "r0":
        p.kind = 1
        p.edge = number(1)
        p.feather = number(2)
    case "r1":
        p.kind = 2
        p.space = number(1)
        p.colour = number(2)
    case "r2m", "r2c", "r2g":
        p.kind = parts[0] == "r2m" ? 3 : parts[0] == "r2c" ? 4 : 5
        p.radius = Int32(number(1))
        guard p.radius % 2 == 0 else { die("an even radius: \(name)") }  // the box's paired taps
        p.eps = number(2)
    default: die("variant \(name)")
    }
    return p
}

let device: MTLDevice = {
    guard let device = MTLCreateSystemDefaultDevice() else { die("no GPU") }
    return device
}()
let queue: MTLCommandQueue = {
    guard let queue = device.makeCommandQueue() else { die("no queue") }
    return queue
}()
let sourceURL = URL(fileURLWithPath: CommandLine.arguments[0]).deletingLastPathComponent()
    .appendingPathComponent("edge_probe.metal")
let library: MTLLibrary = {
    do {
        return try device.makeLibrary(
            source: String(contentsOf: sourceURL, encoding: .utf8), options: nil)
    } catch { die("the shaders: \(error)") }
}()

func compute(_ name: String) -> MTLComputePipelineState {
    guard let function = library.makeFunction(name: name),
        let state = try? device.makeComputePipelineState(function: function)
    else { die("no kernel \(name)") }
    return state
}

func render(_ fragment: String, _ format: MTLPixelFormat) -> MTLRenderPipelineState {
    let d = MTLRenderPipelineDescriptor()
    d.vertexFunction = library.makeFunction(name: "corner")
    d.fragmentFunction = library.makeFunction(name: fragment)
    d.colorAttachments[0].pixelFormat = format
    if fragment == "layer" {
        d.colorAttachments[0].isBlendingEnabled = true
        d.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
        d.colorAttachments[0].destinationAlphaBlendFactor = .oneMinusSourceAlpha
    }
    do { return try device.makeRenderPipelineState(descriptor: d) } catch { die("\(error)") }
}

func texture(_ format: MTLPixelFormat, _ w: Int, _ h: Int, shared: Bool = false) -> MTLTexture {
    let d = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: format, width: w, height: h, mipmapped: false)
    d.usage = [.shaderRead, .shaderWrite, .renderTarget]
    d.storageMode = shared ? .shared : .private
    guard let t = device.makeTexture(descriptor: d) else { die("no texture") }
    return t
}

/// r2's pre-pass and the textures it keeps, at twice the mask's size.
final class Guided {
    let down, moments, blur, solve: MTLComputePipelineState
    let guide: MTLTexture
    let stats: [MTLTexture], across: [MTLTexture], coefficients: MTLTexture, half: MTLTexture
    let result: MTLTexture
    let w: Int, h: Int

    init(maskW: Int, maskH: Int) {
        w = maskW * 2
        h = maskH * 2
        down = compute("guide_down")
        moments = compute("guide_moments")
        blur = compute("box4")
        solve = compute("guide_solve")
        guide = texture(.rgba16Float, w, h)
        // Half floats: the guide is stored less its middle grey, so a covariance is not the
        // small difference of two large means, and a linear sampler can read two texels at once.
        stats = (0..<4).map { [w, h] _ in texture(.rgba16Float, w, h) }
        across = (0..<4).map { [w, h] _ in texture(.rgba16Float, w, h) }
        coefficients = texture(.rgba16Float, w, h)
        half = texture(.rgba16Float, w, h)
        result = texture(.rgba16Float, w, h)
    }

    func encode(_ buffer: MTLCommandBuffer, picture: MTLTexture, mask: MTLTexture, _ p: Params) {
        guard let e = buffer.makeComputeCommandEncoder() else { die("no encoder") }
        var p = p
        let grid = MTLSize(width: w, height: h, depth: 1)
        func run(_ state: MTLComputePipelineState, _ textures: [MTLTexture], axis: Int32 = 0) {
            var axis = axis
            e.setComputePipelineState(state)
            for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
            e.setBytes(&p, length: MemoryLayout<Params>.stride, index: 0)
            e.setBytes(&axis, length: 4, index: 1)
            e.dispatchThreads(grid, threadsPerThreadgroup: MTLSize(width: 16, height: 16, depth: 1))
        }
        if p.kind == 5 {
            run(greyMoments, [picture, mask, stats[0]])
            run(compute1, [stats[0], across[0]], axis: 0)
            run(compute1, [across[0], stats[0]], axis: 1)
            run(greySolve, [stats[0], coefficients])
            run(compute1, [coefficients, half], axis: 0)
            run(compute1, [half, result], axis: 1)
            e.endEncoding()
            return
        }
        run(down, [picture, guide])
        run(moments, [guide, mask] + stats)
        run(blur, stats + across, axis: 0)
        run(blur, across + stats, axis: 1)
        run(solve, stats + [coefficients])
        let one = compute1
        run(one, [coefficients, half], axis: 0)
        run(one, [half, result], axis: 1)
        e.endEncoding()
    }
    lazy var compute1 = compute("box1")
    lazy var greyMoments = compute("grey_moments")
    lazy var greySolve = compute("grey_solve")
}

// MARK: - Input

let args = CommandLine.arguments
guard args.count >= 11, let maskW = Int(args[4]), let maskH = Int(args[5]) else { die("arguments") }

final class Plane {
    let handle: FileHandle
    let size: Int
    init(_ path: String, _ size: Int) {
        guard let h = FileHandle(forReadingAtPath: path) else { die("no \(path)") }
        handle = h
        self.size = size
    }
    func load(_ n: Int, into texture: MTLTexture) {
        try? handle.seek(toOffset: UInt64(n) * UInt64(size))
        guard let data = try? handle.read(upToCount: size), data.count == size else {
            die("no plane \(n)")
        }
        data.withUnsafeBytes {
            texture.replace(
                region: MTLRegionMake2D(0, 0, texture.width, texture.height), mipmapLevel: 0,
                withBytes: $0.baseAddress!, bytesPerRow: texture.width)
        }
    }
}

func reader(_ path: String) -> (AVAssetReader, AVAssetReaderTrackOutput, Int, Int) {
    let asset = AVURLAsset(url: URL(fileURLWithPath: path))
    guard let track = asset.tracks(withMediaType: .video).first,
        let reader = try? AVAssetReader(asset: asset)
    else { die("no \(path)") }
    let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
        kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
        kCVPixelBufferMetalCompatibilityKey as String: true,
    ])
    reader.add(output)
    guard reader.startReading() else { die("\(path): \(String(describing: reader.error))") }
    return (reader, output, Int(track.naturalSize.width), Int(track.naturalSize.height))
}

var cache: CVMetalTextureCache?
CVMetalTextureCacheCreate(nil, nil, device, nil, &cache)

func picture(_ sample: CMSampleBuffer) -> (MTLTexture, CVMetalTexture) {
    guard let buffer = CMSampleBufferGetImageBuffer(sample), let cache else { die("no picture") }
    var made: CVMetalTexture?
    CVMetalTextureCacheCreateTextureFromImage(
        nil, cache, buffer, nil, .bgra8Unorm, CVPixelBufferGetWidth(buffer),
        CVPixelBufferGetHeight(buffer), 0, &made)
    guard let made, let t = CVMetalTextureGetTexture(made) else { die("no picture texture") }
    return (t, made)
}

func write(_ object: Any, _ path: String) {
    let data = try! JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
    try! data.write(to: URL(fileURLWithPath: path))
}

let mask = texture(.r8Unorm, maskW, maskH, shared: true)
let guided = Guided(maskW: maskW, maskH: maskH)

func draw(
    _ buffer: MTLCommandBuffer, _ state: MTLRenderPipelineState, _ target: MTLTexture,
    _ source: MTLTexture, _ p: Params
) {
    var p = p
    if p.kind >= 3 { guided.encode(buffer, picture: source, mask: mask, p) }
    let pass = MTLRenderPassDescriptor()
    pass.colorAttachments[0].texture = target
    pass.colorAttachments[0].loadAction = .clear
    pass.colorAttachments[0].clearColor = MTLClearColorMake(0.2, 0.3, 0.4, 1)
    pass.colorAttachments[0].storeAction = .store
    guard let e = buffer.makeRenderCommandEncoder(descriptor: pass) else { die("no pass") }
    e.setRenderPipelineState(state)
    e.setFragmentTexture(source, index: 0)
    e.setFragmentTexture(mask, index: 1)
    e.setFragmentTexture(guided.result, index: 2)
    e.setFragmentBytes(&p, length: MemoryLayout<Params>.stride, index: 0)
    e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
    e.endEncoding()
}

switch args[1] {
case "quality":
    guard args.count >= 12, let stride = Int(args[8]), let phase = Int(args[9]) else {
        die("quality's arguments")
    }
    let names = Array(args[11...])
    let variants = names.map(variant)
    let (assetReader, output, w, h) = reader(args[2])
    let masks = Plane(args[3], maskW * maskH)
    let truths = Plane(args[6], w * h), bands = Plane(args[7], w * h)
    let truth = texture(.r8Unorm, w, h, shared: true), band = texture(.r8Unorm, w, h, shared: true)
    // The truth is scored as the last row, so its own shimmer is beside the variants'.
    let covers = (0..<(2 * (variants.count + 1))).map { _ in texture(.r16Float, w, h) }
    let coverage = render("coverage", .r16Float), score = compute("score"), copy = compute("copy_truth")
    guard let sums = device.makeBuffer(
        length: 20 * (variants.count + 1), options: .storageModeShared)
    else { die("no buffer") }
    var index = -1
    var frames: [Int] = [], b = [[Double]](repeating: [], count: names.count + 1), j = b, s = b
    while let sample = output.copyNextSampleBuffer() {
        guard CMSampleBufferGetImageBuffer(sample) != nil else { continue }
        index += 1
        guard index % stride == phase else { continue }
        let (source, hold) = picture(sample)
        masks.load(index, into: mask)
        truths.load(index, into: truth)
        bands.load(index, into: band)
        memset(sums.contents(), 0, sums.length)
        guard let buffer = queue.makeCommandBuffer() else { die("no buffer") }
        let size = MTLSize(width: w, height: h, depth: 1)
        let group = MTLSize(width: 32, height: 32, depth: 1)
        for i in 0...variants.count {
            let cover = covers[2 * i + frames.count % 2], last = covers[2 * i + 1 - frames.count % 2]
            if i < variants.count { draw(buffer, coverage, cover, source, variants[i]) }
            guard let e = buffer.makeComputeCommandEncoder() else { die("no encoder") }
            if i == variants.count {
                e.setComputePipelineState(copy)
                e.setTexture(truth, index: 0)
                e.setTexture(cover, index: 1)
                e.dispatchThreads(size, threadsPerThreadgroup: group)
            }
            e.setComputePipelineState(score)
            for (n, t) in [cover, truth, band, last].enumerated() { e.setTexture(t, index: n) }
            e.setBuffer(sums, offset: 20 * i, index: 0)
            e.dispatchThreads(size, threadsPerThreadgroup: group)
            e.endEncoding()
        }
        buffer.commit()
        buffer.waitUntilCompleted()
        guard buffer.status == .completed else { die("the GPU: \(String(describing: buffer.error))") }
        _ = hold
        let follows = frames.last == index - 1
        frames.append(index)
        let u = sums.contents().bindMemory(to: UInt32.self, capacity: 5 * (variants.count + 1))
        for i in 0...variants.count {
            let (total, count) = (Double(u[5 * i]), Double(u[5 * i + 1]))
            let (both, either) = (Double(u[5 * i + 2]), Double(u[5 * i + 3]))
            b[i].append(count == 0 ? -1 : total / 1000 / count)
            j[i].append(either == 0 ? -1 : both / either)
            s[i].append(count == 0 || !follows ? -1 : Double(u[5 * i + 4]) / 1000 / count)
        }
    }
    guard assetReader.status == .completed else { die("the reader stopped") }
    var rows: [String: Any] = [:]
    for (i, name) in (names + ["truth"]).enumerated() {
        rows[name] = ["b": b[i], "j": j[i], "s": s[i]]
    }
    write(["frames": frames, "rows": rows], args[10])
    print("ANSWER {\"frames\": \(frames.count)}")

case "cover":
    guard args.count >= 12, let wanted = Int(args[6]) else { die("cover's arguments") }
    let (_, output, w, h) = reader(args[2])
    let masks = Plane(args[3], maskW * maskH)
    let coverage = render("coverage", .r8Unorm)
    let target = texture(.r8Unorm, w, h, shared: true)
    var index = -1, out = Data()
    while let sample = output.copyNextSampleBuffer(), index < wanted {
        guard CMSampleBufferGetImageBuffer(sample) != nil else { continue }
        index += 1
        guard index == wanted else { continue }
        let (source, hold) = picture(sample)
        masks.load(index, into: mask)
        for p in args[11...].map(variant) {
            guard let buffer = queue.makeCommandBuffer() else { die("no buffer") }
            draw(buffer, coverage, target, source, p)
            buffer.commit()
            buffer.waitUntilCompleted()
            var bytes = [UInt8](repeating: 0, count: w * h)
            target.getBytes(
                &bytes, bytesPerRow: w, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
            out.append(contentsOf: bytes)
        }
        _ = hold
    }
    guard !out.isEmpty, (try? out.write(to: URL(fileURLWithPath: args[7]))) != nil else {
        die("no frame \(wanted)")
    }
    print("ANSWER {\"frame\": \(wanted)}")

case "cost":
    guard args.count >= 12, let w = Int(args[6]), let h = Int(args[7]), let count = Int(args[8]),
        let runs = Int(args[9])
    else { die("cost's arguments") }
    let names = Array(args[11...])
    let variants = names.map(variant)
    let (assetReader, output, _, _) = reader(args[2])
    guard let sample = output.copyNextSampleBuffer() else { die("no frame") }
    let (source, hold) = picture(sample)
    assetReader.cancelReading()
    Plane(args[3], maskW * maskH).load(0, into: mask)
    let target = texture(.rgba16Float, w, h)
    let layer = render("layer", .rgba16Float)
    var medians = [[Double]](repeating: [], count: names.count)
    for run in 0...runs {  // run 0 warms the GPU up and is not kept
        var times = [[Double]](repeating: [], count: names.count)
        for _ in 0..<(run == 0 ? 40 : count) {
            for (i, p) in variants.enumerated() {
                guard let buffer = queue.makeCommandBuffer() else { die("no buffer") }
                draw(buffer, layer, target, source, p)
                buffer.commit()
                buffer.waitUntilCompleted()
                times[i].append((buffer.gpuEndTime - buffer.gpuStartTime) * 1000)
            }
        }
        guard run > 0 else { continue }
        for i in names.indices {
            let sorted = times[i].sorted()
            medians[i].append(sorted[sorted.count / 2])
        }
    }
    _ = hold
    var rows: [String: Any] = [:]
    for (i, name) in names.enumerated() { rows[name] = medians[i] }
    write(["rows": rows, "gpu": device.name, "source": [source.width, source.height]], args[10])
    print("ANSWER {\"variants\": \(names.count)}")

default: die("quality, cover or cost")
}
exit(0)
