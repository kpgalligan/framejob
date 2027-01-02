// The written filters' check through the app's own wrapper (FE3a, spec §11 WF-9, WF-11), and the
// timing command's drawing half (WF-9 (w)).
//
// Compiled AS `main.swift` over every file in `app/Sources` but the app's own, by
// `filter_check_proof.py`'s `build`, as `filter-check-probe`. It MEASURES and prints JSON; the two
// scripts score it.
//
//   filter-check-probe check <file.fjfilter>…
//     one object {"ok","max_bytes","empty","files"}: each file's two texts or its refusal
//   filter-check-probe draw <job.json>
//     {"width","height","warmup","frames","limit_ms","files":[path…]} → one line a file, or a line
//     with "stopped" and exit 3
//
// `check` never touches the graphics card. `draw` is given PATHS and never a text: each library is
// built from what `ReelFilter` answered for the file in this process, so no text the check did not
// write can reach the card, and it ends the process at the first thing that goes wrong.

import Foundation
import Metal
import simd

func write(_ object: [String: Any]) {
    let data = (try? JSONSerialization.data(
        withJSONObject: object, options: [.sortedKeys, .withoutEscapingSlashes])) ?? Data("{}".utf8)
    FileHandle.standardOutput.write(data + Data("\n".utf8))
}

func complain(_ text: String) -> Never {
    FileHandle.standardError.write(Data((text + "\n").utf8))
    exit(2)
}

func contents(_ path: String) -> Data {
    guard let data = try? Data(contentsOf: URL(fileURLWithPath: path)) else {
        complain("\(path) could not be read")
    }
    return data
}

/// The filter, or the one error `compile` may throw.
func compiled(_ text: Data) -> Result<ReelFilter, FilterRefusal> {
    do {
        return .success(try ReelFilter.compile(text))
    } catch let refusal as FilterRefusal {
        return .failure(refusal)
    } catch {
        complain("ReelFilter.compile threw \(type(of: error)): \(error)")
    }
}

// ---- check ----

func refusalJSON(_ refusal: FilterRefusal) -> [String: Any] {
    ["stage": refusal.stage, "message": refusal.message, "line": refusal.line ?? NSNull(),
     "column": refusal.column ?? NSNull()]
}

func checked(_ path: String) -> [String: Any] {
    let text = contents(path)
    var row: [String: Any] = ["file": path, "accepted": false, "describe": NSNull(),
                              "metal": NSNull(), "refusal": NSNull(), "again": NSNull()]
    switch compiled(text) {
    case .failure(let refusal):
        row["refusal"] = refusalJSON(refusal)
    case .success(let filter):
        let (describe, metal) = (filter.describeJSON(), filter.metal())
        row["accepted"] = true
        row["describe"] = describe
        row["metal"] = metal
        if case .success(let second) = compiled(text) {
            row["again"] = second.describeJSON() == describe && second.metal() == metal
        } else {
            row["again"] = false
        }
    }
    return row
}

func check(_ paths: [String]) {
    var empty: Any = NSNull()
    if case .failure(let refusal) = compiled(Data()) { empty = refusalJSON(refusal) }
    write(["ok": true, "max_bytes": ReelFilter.maxBytes, "empty": empty,
           "files": paths.map(checked)])
}

// ---- draw ----

struct Job: Decodable {
    let width: Int
    let height: Int
    let warmup: Int
    let frames: Int
    let limit_ms: Double
    let files: [String]
}

/// Why the drawing ends, and nothing more is drawn.
struct Stop: Error {
    let kind: String
    let detail: String
}

/// What a filter's description says that drawing it needs.
struct DescribedFilter {
    let vertex: String
    let work: Int
    let settings: Data
    let passes: [(entry: String, scale: Double)]

    init(_ json: String) throws {
        guard let said = (try? JSONSerialization.jsonObject(with: Data(json.utf8))) as? [String: Any],
              let vertex = said["vertex"] as? String, let work = said["work"] as? Int,
              let size = said["settings_size"] as? Int,
              let settings = said["settings"] as? [[String: Any]],
              let passes = said["passes"] as? [[String: Any]]
        else { throw Stop(kind: "error", detail: "the description is not one: \(json.prefix(200))") }
        self.vertex = vertex
        self.work = work
        var block = Data(count: size)
        for setting in settings {
            guard let offset = setting["offset"] as? Int else { continue }
            let values = DescribedFilter.values(setting)
            guard !values.isEmpty, offset >= 0, offset + values.count * 4 <= size else {
                throw Stop(kind: "error", detail: "a setting does not fit its block: \(setting)")
            }
            block.replaceSubrange(offset..<offset + values.count * 4,
                                  with: values.withUnsafeBytes { Data($0) })
        }
        self.settings = block
        self.passes = try passes.map { pass in
            guard let entry = pass["entry"] as? String, let scale = pass["scale"] as? Double else {
                throw Stop(kind: "refused", detail: "it has a blur step, and the check writes no "
                           + "Metal for one")
            }
            return (entry, scale)
        }
    }

    /// A number or an angle at its most; a switch, a choice or a color at its default.
    static func values(_ setting: [String: Any]) -> [Float] {
        switch setting["type"] as? String {
        case "number", "angle":
            return (setting["max"] as? Double).map { [Float($0)] } ?? []
        case "switch":
            return (setting["default"] as? Bool).map { [$0 ? 1 : 0] } ?? []
        case "choice":
            guard let options = setting["options"] as? [String],
                  let place = options.firstIndex(of: setting["default"] as? String ?? "")
            else { return [] }
            return [Float(place)]
        case "color":
            let digits = Array((setting["default"] as? String ?? "").dropFirst())
            guard digits.count == 6 || digits.count == 8 else { return [] }
            let parts = stride(from: 0, to: digits.count, by: 2).compactMap {
                UInt8(String(digits[$0...$0 + 1]), radix: 16)
            }
            let color = parts.map { Float($0) / 255 }
            return color.count == 3 ? color + [1] : color
        default:
            return []
        }
    }
}

/// `Frame` as the postlude declares it: 40 bytes, its fields at 0, 8, 16, 20, 24, 28 and 32.
struct ProbeFrame {
    var size: SIMD2<Float>
    var origin = SIMD2<Float>(0, 0)
    var unit: Float
    var frame: Float = 12
    var time: Float = 0.4
    var seed: Float = 7
    var white: Float = 1
}

final class Drawer {
    let job: Job
    let device: MTLDevice
    let queue: MTLCommandQueue
    let sampler: MTLSamplerState
    private var pictures: [String: MTLTexture] = [:]

    init(_ job: Job) throws {
        self.job = job
        let linear = MTLSamplerDescriptor()
        linear.minFilter = .linear
        linear.magFilter = .linear
        linear.sAddressMode = .clampToEdge
        linear.tAddressMode = .clampToEdge
        guard let device = MTLCreateSystemDefaultDevice(), let queue = device.makeCommandQueue(),
              let sampler = device.makeSamplerState(descriptor: linear)
        else { throw Stop(kind: "error", detail: "no graphics card") }
        self.device = device
        self.queue = queue
        self.sampler = sampler
    }

    func texture(_ width: Int, _ height: Int) throws -> MTLTexture {
        let d = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba16Float, width: width, height: height, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]
        d.storageMode = .private
        guard let made = device.makeTexture(descriptor: d) else {
            throw Stop(kind: "error", detail: "no \(width) × \(height) texture")
        }
        return made
    }

    /// The noise every filter reads, the same in every run: one tile of it laid over the picture.
    func picture(_ width: Int, _ height: Int) throws -> MTLTexture {
        let key = "\(width)x\(height)"
        if let made = pictures[key] { return made }
        let side = 512
        var state: UInt64 = 903
        let tile = (0..<side * side * 4).map { _ -> UInt16 in
            state = state &* 6_364_136_223_846_793_005 &+ 1_442_695_040_888_963_407
            return Float16(Float(state >> 40) / Float(1 << 24)).bitPattern
        }
        let made = try texture(width, height)
        guard let bytes = device.makeBuffer(bytes: tile, length: tile.count * 2, options: .storageModeShared),
              let buffer = queue.makeCommandBuffer(), let blit = buffer.makeBlitCommandEncoder()
        else { throw Stop(kind: "error", detail: "no noise picture") }
        for y in stride(from: 0, to: height, by: side) {
            for x in stride(from: 0, to: width, by: side) {
                blit.copy(
                    from: bytes, sourceOffset: 0, sourceBytesPerRow: side * 8,
                    sourceBytesPerImage: side * side * 8,
                    sourceSize: MTLSize(width: min(side, width - x), height: min(side, height - y), depth: 1),
                    to: made, destinationSlice: 0, destinationLevel: 0,
                    destinationOrigin: MTLOrigin(x: x, y: y, z: 0))
            }
        }
        blit.endEncoding()
        _ = try finish(buffer)
        pictures[key] = made
        return made
    }

    /// Commits a buffer and waits at most 10 s for it; the card's time for it in milliseconds.
    func finish(_ buffer: MTLCommandBuffer) throws -> Double {
        let done = DispatchSemaphore(value: 0)
        buffer.addCompletedHandler { _ in done.signal() }
        buffer.commit()
        guard done.wait(timeout: .now() + 10) == .success else {
            throw Stop(kind: "wait", detail: "a frame was not finished in 10 s")
        }
        if let error = buffer.error { throw Stop(kind: "error", detail: "a frame failed: \(error)") }
        guard buffer.status == .completed else {
            throw Stop(kind: "error", detail: "a frame ended with status \(buffer.status.rawValue)")
        }
        let ms = (buffer.gpuEndTime - buffer.gpuStartTime) * 1000
        guard ms <= job.limit_ms else {
            throw Stop(kind: "slow", detail: String(format: "a frame took %.1f ms of the card's time; "
                                                    + "at most %.0f", ms, job.limit_ms))
        }
        return ms
    }

    /// Every pass of one frame in one command buffer; the card's time for it in milliseconds.
    func frame(_ filter: DescribedFilter, _ states: [MTLRenderPipelineState], into targets: [MTLTexture],
               _ width: Int, _ height: Int) throws -> Double {
        let picture = try picture(width, height)
        guard let buffer = queue.makeCommandBuffer() else {
            throw Stop(kind: "error", detail: "no command buffer")
        }
        var block = ProbeFrame(size: SIMD2(Float(width), Float(height)), unit: Float(height) / 1080)
        var previous = picture
        for (state, target) in zip(states, targets) {
            let d = MTLRenderPassDescriptor()
            d.colorAttachments[0].texture = target
            d.colorAttachments[0].loadAction = .dontCare
            d.colorAttachments[0].storeAction = .store
            guard let encoder = buffer.makeRenderCommandEncoder(descriptor: d) else {
                throw Stop(kind: "error", detail: "no render encoder")
            }
            encoder.setRenderPipelineState(state)
            encoder.setFragmentTexture(picture, index: 0)
            encoder.setFragmentTexture(previous, index: 1)
            encoder.setFragmentSamplerState(sampler, index: 0)
            encoder.setFragmentBytes(&block, length: MemoryLayout<ProbeFrame>.stride, index: 0)
            filter.settings.withUnsafeBytes {
                encoder.setFragmentBytes($0.baseAddress!, length: $0.count, index: 1)
            }
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            encoder.endEncoding()
            previous = target
        }
        return try finish(buffer)
    }

    func targets(_ filter: DescribedFilter, _ width: Int, _ height: Int) throws -> [MTLTexture] {
        try filter.passes.map {
            try texture(max(1, Int((Double(width) * $0.scale).rounded(.up))),
                        max(1, Int((Double(height) * $0.scale).rounded(.up))))
        }
    }

    func pipeline(_ library: MTLLibrary, _ vertex: String, _ entry: String) throws
        -> MTLRenderPipelineState {
        guard let v = library.makeFunction(name: vertex), let f = library.makeFunction(name: entry) else {
            throw Stop(kind: "error", detail: "the library has no \(vertex) or no \(entry)")
        }
        let d = MTLRenderPipelineDescriptor()
        d.vertexFunction = v
        d.fragmentFunction = f
        d.colorAttachments[0].pixelFormat = .rgba16Float
        return try device.makeRenderPipelineState(descriptor: d)
    }

    func draw(_ path: String) throws -> [String: Any] {
        let filter: ReelFilter
        switch compiled(contents(path)) {
        case .success(let passed): filter = passed
        case .failure(let refusal): throw Stop(kind: "refused", detail: refusal.message)
        }
        let described = try DescribedFilter(filter.describeJSON())
        let options = MTLCompileOptions()
        options.languageVersion = .version3_1
        let started = DispatchTime.now().uptimeNanoseconds
        let library = try device.makeLibrary(source: filter.metal(), options: options)
        let middle = DispatchTime.now().uptimeNanoseconds
        let states = try described.passes.map { try pipeline(library, described.vertex, $0.entry) }
        let ended = DispatchTime.now().uptimeNanoseconds

        let (width, height) = (max(1, job.width / 10), max(1, job.height / 10))
        let first = try frame(described, states, into: targets(described, width, height), width, height)
        guard first * 100 <= job.limit_ms else {
            throw Stop(kind: "slow", detail: String(
                format: "a tenth of each side took %.3f ms of the card's time, so the whole would "
                    + "take over %.0f", first, job.limit_ms))
        }
        let whole = try targets(described, job.width, job.height)
        var times: [Double] = []
        for k in 0..<job.warmup + job.frames {
            let ms = try frame(described, states, into: whole, job.width, job.height)
            if k >= job.warmup { times.append(ms) }
        }
        times.sort()
        let half = times.count / 2
        let median = times.count % 2 == 1 ? times[half] : (times[half - 1] + times[half]) / 2
        return ["file": path, "work": described.work, "first_ms": first,
                "ms": ["median": median, "min": times[0], "max": times[times.count - 1]],
                "library_ms": Double(middle - started) / 1e6,
                "pipeline_ms": Double(ended - middle) / 1e6]
    }
}

func draw(_ path: String) {
    guard let job = try? JSONDecoder().decode(Job.self, from: contents(path)), job.width > 0,
          job.height > 0, job.warmup >= 0, job.frames > 0, job.limit_ms > 0
    else { complain("\(path) is not a job") }
    var file = job.files.first ?? ""
    do {
        let drawer = try Drawer(job)
        for next in job.files {
            file = next
            write(try autoreleasepool { try drawer.draw(next) })
        }
    } catch {
        let stop = error as? Stop ?? Stop(kind: "error", detail: "\(error)")
        write(["file": file, "stopped": stop.kind, "detail": stop.detail])
        exit(3)
    }
}

let arguments = CommandLine.arguments
switch arguments.dropFirst().first {
case "check" where arguments.count > 2: check(Array(arguments.dropFirst(2)))
case "draw" where arguments.count == 3: draw(arguments[2])
default: complain("usage: filter-check-probe check <file.fjfilter>… | draw <job.json>")
}
