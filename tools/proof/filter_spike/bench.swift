// The written-filter trial's bench (#903, spec §11 WF-1), compiled as main.swift:
//
//     filter_bench <job.json>
//
// reads one job, draws its stack of filters into rgba16Float textures and prints one JSON line.
// The job's keys and the answer's are in this folder's README.md. It never waits on the graphics
// card without a bound: a frame gets 20 s, the stall mode's one buffer 30 s.

import CryptoKit
import Foundation
import ImageIO
import Metal
import UniformTypeIdentifiers
import simd

/// The wall clock's whole milliseconds when the process started, below 2^24: what the
/// `time-clock` mutant hands a filter in place of the frame number.
let benchClock = Int(Date().timeIntervalSince1970 * 1000) % (1 << 24)

struct BenchError: Error, CustomStringConvertible { var description: String }

struct BenchPass: Decodable { var entry: String; var scale: Double }

struct BenchFilter: Decodable {
    var msl: String
    var vertex: String
    var passes: [BenchPass]
    var settings: [Float]
}

struct BenchJob: Decodable {
    var mode: String
    var width: Int
    var height: Int
    var clip_size: [Int]?
    var picture: String?
    var route: String?
    var stack: [BenchFilter]
    var frame: Int?
    var seed: Int?
    /// `render` draws this many frames, the last of them `frame`; `time` samples this many.
    var frames: Int?
    var warmup: Int?
    var runs: Int?
    var mutant: String?
    var out: String?
    /// The names of what `render` writes under `out`: `<name>.raw`, and `<name>.png` with `png`.
    var name: String?
    var png: Bool?
    /// `Baseline.metal`, for the region pass of a route.
    var host: String?
}

struct FrameUniform { var size: SIMD2<Float>; var frame: Float; var seed: Float }

typealias Texel = SIMD4<Float16>

/// One filter of the stack ready to draw.
struct BenchLoaded {
    var states: [MTLRenderPipelineState]
    var scales: [Double]
    var settings: [Float]
    var libraryMs: Double
    var pipelineMs: Double
}

final class Bench {
    let device: MTLDevice
    let queue: MTLCommandQueue
    let sampler: MTLSamplerState
    let job: BenchJob
    let clip: (width: Int, height: Int)
    let source: MTLTexture
    var pool: [String: [MTLTexture]] = [:]
    var filters: [BenchLoaded] = []
    var obscure: MTLRenderPipelineState?

    init(_ job: BenchJob) throws {
        guard let device = MTLCreateSystemDefaultDevice(), let queue = device.makeCommandQueue() else {
            throw BenchError(description: "no Metal device")
        }
        let descriptor = MTLSamplerDescriptor()
        descriptor.minFilter = .linear
        descriptor.magFilter = .linear
        descriptor.sAddressMode = .clampToEdge
        descriptor.tAddressMode = .clampToEdge
        guard let sampler = device.makeSamplerState(descriptor: descriptor) else {
            throw BenchError(description: "no sampler")
        }
        let size = job.clip_size ?? [job.width, job.height]
        guard size.count == 2, size[0] > 0, size[1] > 0, job.width > 0, job.height > 0 else {
            throw BenchError(description: "the job's sizes are not sizes")
        }
        guard job.stack.count <= 4 else { throw BenchError(description: "a stack holds at most 4 filters") }
        self.device = device
        self.queue = queue
        self.sampler = sampler
        self.job = job
        clip = (size[0], size[1])
        let texels = try benchPicture(job.picture ?? "detail", width: size[0], height: size[1])
        source = try Bench.texture(device, size[0], size[1], target: false)
        guard let staging = texels.withUnsafeBytes({
            device.makeBuffer(bytes: $0.baseAddress!, length: $0.count, options: .storageModeShared)
        }), let buffer = queue.makeCommandBuffer(), let blit = buffer.makeBlitCommandEncoder() else {
            throw BenchError(description: "no staging buffer")
        }
        blit.copy(from: staging, sourceOffset: 0, sourceBytesPerRow: size[0] * 8,
                  sourceBytesPerImage: size[0] * size[1] * 8,
                  sourceSize: MTLSize(width: size[0], height: size[1], depth: 1), to: source,
                  destinationSlice: 0, destinationLevel: 0, destinationOrigin: MTLOrigin(x: 0, y: 0, z: 0))
        blit.endEncoding()
        try benchFinish(buffer)
    }

    static func texture(_ device: MTLDevice, _ width: Int, _ height: Int, target: Bool) throws -> MTLTexture {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: width,
                                                         height: height, mipmapped: false)
        d.usage = target ? [.renderTarget, .shaderRead] : .shaderRead
        d.storageMode = .private
        guard let texture = device.makeTexture(descriptor: d) else {
            throw BenchError(description: "no \(width)x\(height) texture")
        }
        return texture
    }

    // ---- compiling ----

    func pipeline(_ library: MTLLibrary, vertex: String, fragment: String) throws -> MTLRenderPipelineState {
        guard let v = library.makeFunction(name: vertex), let f = library.makeFunction(name: fragment) else {
            throw BenchError(description: "the library has no \(vertex) or no \(fragment)")
        }
        let d = MTLRenderPipelineDescriptor()
        d.vertexFunction = v
        d.fragmentFunction = f
        d.colorAttachments[0].pixelFormat = .rgba16Float
        return try device.makeRenderPipelineState(descriptor: d)
    }

    func load(_ filter: BenchFilter) throws -> BenchLoaded {
        let text = try String(contentsOfFile: filter.msl, encoding: .utf8)
        let started = DispatchTime.now().uptimeNanoseconds
        let library = try device.makeLibrary(source: text, options: nil)
        let middle = DispatchTime.now().uptimeNanoseconds
        let states = try filter.passes.map { try pipeline(library, vertex: filter.vertex, fragment: $0.entry) }
        let ended = DispatchTime.now().uptimeNanoseconds
        // The Settings block is padded to 16 bytes, and holds one unused float with no settings.
        var settings = filter.settings
        while settings.isEmpty || settings.count % 4 != 0 { settings.append(0) }
        return BenchLoaded(states: states, scales: filter.passes.map(\.scale), settings: settings,
                           libraryMs: Double(middle - started) / 1e6, pipelineMs: Double(ended - middle) / 1e6)
    }

    func loadAll() throws {
        filters = try job.stack.map(load)
        if (job.route ?? "none") != "none" {
            guard let host = job.host else { throw BenchError(description: "a route needs the job's host") }
            let library = try device.makeLibrary(source: String(contentsOfFile: host, encoding: .utf8), options: nil)
            obscure = try pipeline(library, vertex: "base_vertex", fragment: "host_obscure")
        }
    }

    // ---- drawing ----

    /// A target of this size that is neither texture the pass reads.
    func target(_ width: Int, _ height: Int, not held: [MTLTexture]) throws -> MTLTexture {
        let key = "\(width)x\(height)"
        if let free = pool[key]?.first(where: { t in !held.contains { $0 === t } }) { return free }
        let made = try Bench.texture(device, width, height, target: true)
        pool[key, default: []].append(made)
        return made
    }

    func draw(_ buffer: MTLCommandBuffer, _ state: MTLRenderPipelineState, into target: MTLTexture,
              _ bind: (MTLRenderCommandEncoder) -> Void) throws {
        let d = MTLRenderPassDescriptor()
        d.colorAttachments[0].texture = target
        d.colorAttachments[0].loadAction = .clear
        d.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        d.colorAttachments[0].storeAction = .store
        guard let encoder = buffer.makeRenderCommandEncoder(descriptor: d) else {
            throw BenchError(description: "no render encoder")
        }
        encoder.setRenderPipelineState(state)
        encoder.setFragmentSamplerState(sampler, index: 0)
        bind(encoder)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        encoder.endEncoding()
    }

    func hide(_ buffer: MTLCommandBuffer, _ input: MTLTexture) throws -> MTLTexture {
        let output = try target(job.width, job.height, not: [input])
        var region = benchRegion(width: job.width, height: job.height)
        try draw(buffer, obscure!, into: output) {
            $0.setFragmentTexture(input, index: 0)
            $0.setFragmentBytes(&region, length: MemoryLayout<SIMD4<UInt32>>.stride, index: 0)
        }
        return output
    }

    /// The whole stack for one frame; answers the texture that holds the picture.
    func encode(_ buffer: MTLCommandBuffer, frame: Int) throws -> MTLTexture {
        let route = job.route ?? "none"
        var uniform = FrameUniform(
            size: SIMD2(Float(clip.width), Float(clip.height)),
            frame: Float(job.mutant == "time-clock" ? benchClock : frame), seed: Float(job.seed ?? 0))
        var input = source
        if route == "regions_first" || route == "both" { input = try hide(buffer, input) }
        for filter in filters {
            var previous = input
            for (state, scale) in zip(filter.states, filter.scales) {
                let output = try target(max(1, Int((Double(job.width) * scale).rounded(.up))),
                                        max(1, Int((Double(job.height) * scale).rounded(.up))),
                                        not: [input, previous])
                try draw(buffer, state, into: output) {
                    $0.setFragmentTexture(input, index: 0)
                    $0.setFragmentTexture(previous, index: 1)
                    $0.setFragmentBytes(&uniform, length: MemoryLayout<FrameUniform>.stride, index: 0)
                    $0.setFragmentBytes(filter.settings, length: filter.settings.count * 4, index: 1)
                }
                previous = output
            }
            input = previous
        }
        if route == "filter_first" || route == "both" { input = try hide(buffer, input) }
        return input
    }

    func commandBuffer() throws -> MTLCommandBuffer {
        guard let buffer = queue.makeCommandBuffer() else { throw BenchError(description: "no command buffer") }
        return buffer
    }

    // ---- the modes ----

    func compile() throws -> [String: Any] {
        // The first and the second time in this process, for each filter of the stack.
        var rows: [[String: Double]] = []
        for filter in job.stack {
            for _ in 0..<2 { rows.append(benchCompileRow(try load(filter))) }
        }
        return ["compile_ms": rows]
    }

    func render() throws -> [String: Any] {
        try loadAll()
        let last = job.frame ?? 0
        var bytes = Data()
        for frame in (last - (job.frames ?? 1) + 1)...last {
            let buffer = try commandBuffer()
            let picture = try encode(buffer, frame: frame)
            let length = picture.width * picture.height * 8
            guard let back = device.makeBuffer(length: length, options: .storageModeShared),
                  let blit = buffer.makeBlitCommandEncoder() else {
                throw BenchError(description: "no read-back buffer")
            }
            blit.copy(from: picture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(x: 0, y: 0, z: 0),
                      sourceSize: MTLSize(width: picture.width, height: picture.height, depth: 1), to: back,
                      destinationOffset: 0, destinationBytesPerRow: picture.width * 8,
                      destinationBytesPerImage: length)
            blit.endEncoding()
            try benchFinish(buffer)
            if frame == last { bytes = Data(bytes: back.contents(), count: length) }
        }
        var answer: [String: Any] = ["compile_ms": filters.map(benchCompileRow),
                                     "sha256": SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()]
        if let out = job.out {
            let folder = URL(fileURLWithPath: out)
            let raw = folder.appendingPathComponent("\(job.name ?? "render").raw")
            try bytes.write(to: raw)
            answer["raw"] = raw.path
            if job.png == true {
                let png = folder.appendingPathComponent("\(job.name ?? "render").png")
                let size = job.stack.isEmpty && (job.route ?? "none") == "none"
                    ? clip : (width: job.width, height: job.height)
                try benchPNG(bytes, width: size.width, height: size.height, to: png)
                answer["png"] = png.path
            }
        }
        return answer
    }

    func time() throws -> [String: Any] {
        try loadAll()
        let first = job.frame ?? 0
        func sample(_ frame: Int) throws -> Double {
            let buffer = try commandBuffer()
            _ = try encode(buffer, frame: frame)
            try benchFinish(buffer)
            return (buffer.gpuEndTime - buffer.gpuStartTime) * 1000
        }
        var medians: [Double] = [], all: [Double] = []
        for _ in 0..<(job.runs ?? 1) {
            for k in 0..<(job.warmup ?? 5) { _ = try sample(first + k) }
            let times = try (0..<(job.frames ?? 200)).map { try sample(first + $0) }
            medians.append(benchMedian(times))
            all += times
        }
        return ["compile_ms": filters.map(benchCompileRow),
                "gpu_ms": ["runs": medians, "median": benchMedian(medians), "min": all.min()!, "max": all.max()!]]
    }

    /// One command buffer, waited on for at most 30 s and never with `waitUntilCompleted`.
    func stall() throws -> [String: Any] {
        guard job.width == 64, job.height == 64 else { throw BenchError(description: "a stall is 64x64") }
        try loadAll()
        let buffer = try commandBuffer()
        _ = try encode(buffer, frame: job.frame ?? 0)
        let done = DispatchSemaphore(value: 0)
        buffer.addCompletedHandler { _ in done.signal() }
        let started = DispatchTime.now().uptimeNanoseconds
        buffer.commit()
        let expired = done.wait(timeout: .now() + 30) == .timedOut
        let seconds = Double(DispatchTime.now().uptimeNanoseconds - started) / 1e9
        return ["status": benchStatus(buffer.status), "seconds": seconds, "timed_out": expired,
                "error": buffer.error.map { "\($0)" } ?? NSNull()]
    }
}

func benchCompileRow(_ loaded: BenchLoaded) -> [String: Double] {
    ["library": loaded.libraryMs, "pipelines": loaded.pipelineMs]
}

func benchStatus(_ status: MTLCommandBufferStatus) -> String {
    switch status {
    case .notEnqueued: return "notEnqueued"
    case .enqueued: return "enqueued"
    case .committed: return "committed"
    case .scheduled: return "scheduled"
    case .completed: return "completed"
    case .error: return "error"
    @unknown default: return "status \(status.rawValue)"
    }
}

/// Commits a buffer and waits at most 20 s for it.
func benchFinish(_ buffer: MTLCommandBuffer) throws {
    let done = DispatchSemaphore(value: 0)
    buffer.addCompletedHandler { _ in done.signal() }
    buffer.commit()
    guard done.wait(timeout: .now() + 20) == .success else {
        throw BenchError(description: "a command buffer ran past 20 s (\(benchStatus(buffer.status)))")
    }
    if let error = buffer.error { throw BenchError(description: "a command buffer failed: \(error)") }
}

func benchMedian(_ values: [Double]) -> Double {
    let s = values.sorted()
    return s.count % 2 == 1 ? s[s.count / 2] : (s[s.count / 2 - 1] + s[s.count / 2]) / 2
}

// ---- the pictures ----

/// The hidden rectangle of a W×H picture (WF-1): x, y, width, height, all multiples of 32.
func benchRegion(width: Int, height: Int) -> SIMD4<UInt32> {
    SIMD4(UInt32(32 * (width / 128)), UInt32(32 * (height / 128)),
          UInt32(32 * (3 * width / 512)), UInt32(32 * (height / 128)))
}

/// `detail`: colour bars, a zone plate, a colour field with hard discs, a ramp and fine checks,
/// opaque, 0 to 1.
func benchDetail(_ x: Int, _ y: Int, _ width: Int, _ height: Int) -> SIMD4<Float> {
    let u = (Float(x) + 0.5) / Float(width), v = (Float(y) + 0.5) / Float(height)
    if v < 0.18 {
        let bar = Int(u * 8), high: Float = v < 0.09 ? 1 : 0.75
        return SIMD4(bar & 4 == 0 ? high : 0, bar & 2 == 0 ? high : 0, bar & 1 == 0 ? high : 0, 1)
    }
    if v < 0.78 {
        let aspect = Float(width) / Float(height)
        if u < 0.5 {
            let dx = (u - 0.25) * aspect, dy = v - 0.48
            let wave = 0.5 + 0.5 * cos((dx * dx + dy * dy) * Float(height) * 1.1)
            return SIMD4(wave, wave * 0.9 + 0.05, 1 - wave, 1)
        }
        let cell = SIMD2((u - 0.5) * 2 * 6, (v - 0.18) / 0.6 * 4)
        let off = (cell - cell.rounded(.down)) - 0.5
        if (off * off).sum() < 0.06 { return SIMD4(0.95, 0.9, 0.8, 1) }
        return SIMD4((u - 0.5) * 2, (v - 0.18) / 0.6, 1 - (u - 0.5) * 2, 1)
    }
    if v < 0.89 { return SIMD4(u, u, u, 1) }
    let size = 1 << Int(u * 4)
    let on = (x / size + y / size) & 1 == 0
    return on ? SIMD4(1, 1, 1, 1) : SIMD4(0, 0, 0, 1)
}

func benchPicture(_ name: String, width: Int, height: Int) throws -> [Texel] {
    guard ["detail", "wide", "region_a", "region_b"].contains(name) else {
        throw BenchError(description: "no such picture: \(name)")
    }
    let region = benchRegion(width: width, height: height)
    let left = Int(region.x), top = Int(region.y)
    let right = left + Int(region.z), bottom = top + Int(region.w)
    return [Texel](unsafeUninitializedCapacity: width * height) { texels, count in
        nonisolated(unsafe) let base = texels.baseAddress!
        DispatchQueue.concurrentPerform(iterations: height) { y in
            for x in 0..<width {
                var color = benchDetail(x, y, width, height)
                if name == "wide" {
                    let v = Float(y) / Float(height)
                    color = v > 0.5 && v < 0.55 ? SIMD4(-0.05, -0.05, -0.05, 1)
                        : SIMD4(color.x * 1.5, color.y * 1.5, color.z * 1.5, 1)
                }
                let inside = x >= left && x < right && y >= top && y < bottom
                if name == "region_b" && inside && !(x % 32 == 16 && y % 32 == 16) {
                    for c in 0..<3 { color[c] += color[c] < 0.5 ? 0.4 : -0.4 }
                }
                base[y * width + x] = Texel(color)
            }
        }
        count = width * height
    }
}

/// The picture clamped to 0…1 as an 8-bit PNG, for a person to look at.
func benchPNG(_ bytes: Data, width: Int, height: Int, to url: URL) throws {
    var eight = [UInt8](repeating: 0, count: width * height * 4)
    bytes.withUnsafeBytes { raw in
        let halves = raw.bindMemory(to: Float16.self)
        for i in 0..<(width * height * 4) {
            let value = Float(halves[i])
            eight[i] = UInt8(max(0, min(1, value.isFinite ? value : 0)) * 255 + 0.5)
        }
    }
    guard let provider = CGDataProvider(data: Data(eight) as CFData),
          let space = CGColorSpace(name: CGColorSpace.sRGB),
          let image = CGImage(width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 32,
                              bytesPerRow: width * 4, space: space,
                              bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue),
                              provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent),
          let file = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else {
        throw BenchError(description: "no PNG for \(url.path)")
    }
    CGImageDestinationAddImage(file, image, nil)
    guard CGImageDestinationFinalize(file) else { throw BenchError(description: "could not write \(url.path)") }
}

// ---- main ----

func benchMain() -> Int32 {
    var answer: [String: Any] = ["ok": false]
    do {
        guard CommandLine.arguments.count == 2 else {
            throw BenchError(description: "usage: filter_bench <job.json>")
        }
        let data = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
        let job = try JSONDecoder().decode(BenchJob.self, from: data)
        let bench = try Bench(job)
        answer["device"] = bench.device.name
        let found: [String: Any]
        switch job.mode {
        case "compile": found = try bench.compile()
        case "render": found = try bench.render()
        case "time": found = try bench.time()
        case "stall": found = try bench.stall()
        default: throw BenchError(description: "no such mode: \(job.mode)")
        }
        answer.merge(found) { _, new in new }
        answer["ok"] = true
    } catch {
        answer["error"] = "\(error)"
    }
    guard let line = try? JSONSerialization.data(withJSONObject: answer, options: [.sortedKeys]) else { return 1 }
    FileHandle.standardOutput.write(line + Data("\n".utf8))
    return answer["ok"] as? Bool == true ? 0 : 1
}

exit(benchMain())
