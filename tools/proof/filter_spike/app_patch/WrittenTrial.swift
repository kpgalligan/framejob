import AVFoundation
import CoreVideo
import CryptoKit
import Foundation
import Metal

/// The written-filter trial inside a COPY of the app (#903, spec §11 WF-2, WF-4). This file is copied into
/// the copy's `app/Sources/` by `tools/proof/filter_spike/filter_in_app.py` and is never compiled in
/// the tree. A job, one JSON file named by the launch argument `-FJWrittenTrialJob`, lists for each
/// clip a stack of filters that part 1's crate translated to Metal; `drawWritten` draws them after
/// the layer's own pass, `rendered` logs every frame the compositor finishes, and with the job's
/// `passes` every render pass `sample` is handed carries a timestamp at its fragment stage's start
/// and end. With no job every call does nothing and the copy draws as the tree does.

/// The wall clock's whole milliseconds when the trial was first asked, below 2^24: what the
/// `time-clock` mutant hands a filter in place of the frame number.
private let writtenClock = Int(Date().timeIntervalSince1970 * 1000) % (1 << 24)

struct WrittenPass {
    let state: MTLRenderPipelineState
    let scale: Double
}

struct WrittenFilter {
    let passes: [WrittenPass]
    /// Padded to a multiple of 4 floats, at least 4.
    let settings: [Float]
}

struct WrittenStack {
    let filters: [WrittenFilter]
    let start: Ticks
    let frameTicks: Ticks
    let seed: Float
    let mutant: String?
}

/// The filters' `Frame` block, 16 bytes.
struct WrittenFrame {
    var size: SIMD2<Float>
    var frame: Float
    var seed: Float
}

struct WrittenTrialError: Error, CustomStringConvertible {
    var description: String
}

final class WrittenTrial: @unchecked Sendable {
    static let shared = WrittenTrial()

    private struct Job: Decodable {
        struct Pass: Decodable {
            let entry: String
            let scale: Double
        }
        struct Filter: Decodable {
            let msl: String
            let vertex: String
            let passes: [Pass]
            let settings: [Float]
        }
        struct Clip: Decodable {
            let start: Ticks
            let seed: Int
            let stack: [Filter]
        }
        let log: String
        let raw_dir: String?
        let raw_n: [Int]
        let digest: Bool
        let frame_ticks: Ticks
        let clip_frames: Ticks
        let mutant: String?
        let passes: Bool?
        let clips: [String: Clip]
    }

    /// One frame's sampled passes, kept by command buffer: two renderers' frames may interleave.
    /// It holds the buffer, so no other can take its identity meanwhile.
    private struct Sampled {
        struct Pass {
            let width: Int
            let height: Int
            let load: String
        }
        let buffer: MTLCommandBuffer
        let samples: MTLCounterSampleBuffer?
        var passes: [Pass] = []
        var why: String?
    }
    private static let mostPasses = 32

    /// Everything below is guarded by `lock`.
    private let lock = NSLock()
    private let path = UserDefaults.standard.string(forKey: "FJWrittenTrialJob")
    private var seen: (seconds: Int, nanoseconds: Int, size: Int64)?
    private var job: Job?
    private var stacks: [UInt32: WrittenStack] = [:]
    private var pipelines: [String: [MTLRenderPipelineState]] = [:]
    private var sequence = 0
    private var sampled: [ObjectIdentifier: Sampled] = [:]
    private var spare: [MTLCounterSampleBuffer] = []
    /// The two clocks when a pass was first sampled, the base every later reading is scaled from.
    private var clocks: (cpu: MTLTimestamp, gpu: MTLTimestamp)?

    private init() {}

    /// The stack to draw on `clip`, or nil: no job, a clip it does not list, an empty stack, one
    /// that did not compile, or the mutant `stack-ignored`.
    func stack(for clip: UInt32, device: MTLDevice) -> WrittenStack? {
        guard path != nil else { return nil }
        lock.lock()
        defer { lock.unlock() }
        reload(device)
        return job?.mutant == "stack-ignored" ? nil : stacks[clip]
    }

    /// A pass about to be encoded on `buffer`: nothing at all unless the job says `passes`.
    func sample(_ descriptor: MTLRenderPassDescriptor, on buffer: MTLCommandBuffer) {
        guard path != nil else { return }
        lock.lock()
        defer { lock.unlock() }
        reload(buffer.device)
        guard job?.passes == true else { return }
        let id = ObjectIdentifier(buffer)
        var frame = sampled[id] ?? begin(buffer)
        defer { sampled[id] = frame }
        guard let samples = frame.samples else { return }
        guard frame.passes.count < Self.mostPasses, let slot = descriptor.sampleBufferAttachments[0],
            let target = descriptor.colorAttachments[0].texture
        else {
            frame.why = "more than \(Self.mostPasses) passes, or one with no target"
            return
        }
        slot.sampleBuffer = samples
        slot.startOfVertexSampleIndex = MTLCounterDontSample
        slot.endOfVertexSampleIndex = MTLCounterDontSample
        slot.startOfFragmentSampleIndex = 2 * frame.passes.count
        slot.endOfFragmentSampleIndex = 2 * frame.passes.count + 1
        let load: String
        switch descriptor.colorAttachments[0].loadAction {
        case .clear: load = "clear"
        case .load: load = "load"
        default: load = "dontCare"
        }
        frame.passes.append(Sampled.Pass(width: target.width, height: target.height, load: load))
    }

    /// A frame's first pass: a sample buffer of its own, or why there is none. Under `lock`.
    private func begin(_ buffer: MTLCommandBuffer) -> Sampled {
        func none(_ why: String) -> Sampled { Sampled(buffer: buffer, samples: nil, why: why) }
        let device = buffer.device
        guard device.supportsCounterSampling(.atStageBoundary) else {
            return none("\(device.name) has no counters at the stage boundaries")
        }
        guard let set = device.counterSets?.first(where: { $0.name == MTLCommonCounterSet.timestamp.rawValue })
        else { return none("\(device.name) has no timestamp counter set") }
        if clocks == nil { clocks = device.sampleTimestamps() }
        if let samples = spare.popLast() { return Sampled(buffer: buffer, samples: samples) }
        let wanted = MTLCounterSampleBufferDescriptor()
        wanted.counterSet = set
        wanted.storageMode = .shared
        wanted.sampleCount = 2 * Self.mostPasses
        do {
            return Sampled(buffer: buffer, samples: try device.makeCounterSampleBuffer(descriptor: wanted))
        } catch {
            return none("no counter sample buffer: \(error)")
        }
    }

    /// The finished frame's passes for the log, or why there are none. Under `lock`.
    private func timed(_ buffer: MTLCommandBuffer) -> (passes: [[String: Any]]?, why: String?) {
        guard let frame = sampled.removeValue(forKey: ObjectIdentifier(buffer)) else {
            return (nil, "no pass of this frame was sampled")
        }
        guard let samples = frame.samples else { return (nil, frame.why) }
        defer { spare.append(samples) }
        if let why = frame.why { return (nil, why) }
        let now = buffer.device.sampleTimestamps()
        guard let clocks, now.gpu > clocks.gpu else { return (nil, "the counters' clock did not move") }
        // `gpuStartTime` is host time; the counters' processor clock has to be the same one.
        guard abs(Double(DispatchTime.now().uptimeNanoseconds) - Double(now.cpu)) < 1e9 else {
            return (nil, "the counters' clock is not the host's")
        }
        guard let data = try? samples.resolveCounterRange(0..<(2 * frame.passes.count)) else {
            return (nil, "the samples did not resolve")
        }
        let found = data.withUnsafeBytes { Array($0.bindMemory(to: MTLCounterResultTimestamp.self)) }
        guard found.count >= 2 * frame.passes.count,
            !found.contains(where: { $0.timestamp == MTLCounterErrorValue || $0.timestamp == 0 })
        else { return (nil, "a sample failed") }
        let rate = Double(now.cpu - clocks.cpu) / Double(now.gpu - clocks.gpu)
        func place(_ sample: MTLCounterResultTimestamp) -> Double {
            let cpu = Double(now.cpu) - (Double(now.gpu) - Double(sample.timestamp)) * rate
            return (cpu / 1e9 - buffer.gpuStartTime) * 1000
        }
        return (
            frame.passes.enumerated().map { index, pass in
                [
                    "width": pass.width, "height": pass.height, "load": pass.load,
                    "fragment": [place(found[2 * index]), place(found[2 * index + 1])],
                ]
            }, nil
        )
    }

    /// One frame `render` finished: one line of the log.
    func rendered(
        key: Int, ticks: Ticks, canvas: RecipeCanvas, destination: CVPixelBuffer, buffer: MTLCommandBuffer
    ) {
        guard path != nil else { return }
        let wall = Double(DispatchTime.now().uptimeNanoseconds) / 1e6
        lock.lock()
        reload(nil)
        guard let job else {
            lock.unlock()
            return
        }
        sequence += 1
        let number = sequence
        let split = job.passes == true ? timed(buffer) : nil
        lock.unlock()

        let pid = ProcessInfo.processInfo.processIdentifier
        var line: [String: Any] = [
            "seq": number, "pid": Int(pid), "key": key, "ticks": ticks, "clip": NSNull(),
            "n": NSNull(), "width": CVPixelBufferGetWidth(destination),
            "height": CVPixelBufferGetHeight(destination),
            "arm": "\(String(describing: canvas.output))/\(String(describing: canvas.dynamicRange))",
            "sha256": NSNull(), "gpu_ms": (buffer.gpuEndTime - buffer.gpuStartTime) * 1000, "raw": NSNull(),
        ]
        if let split {
            line["wall_ms"] = wall
            line["kernel_ms"] = (buffer.kernelEndTime - buffer.kernelStartTime) * 1000
            line["passes"] = split.passes ?? NSNull()
            if let why = split.why { line["passes_why"] = why }
        }
        var wanted = false
        if let (id, clip) = job.clips.first(where: {
            ticks >= $0.value.start && ticks < $0.value.start + job.clip_frames * job.frame_ticks
        }) {
            let n = Int(Self.frame(ticks, start: clip.start, frameTicks: job.frame_ticks))
            line["clip"] = Int(id) ?? -1
            line["n"] = n
            wanted = job.raw_dir != nil && job.raw_n.contains(n)
        }
        if job.digest || wanted, let bytes = Self.pixels(destination) {
            if job.digest { line["sha256"] = GraphicStore.hex(SHA256.hash(data: bytes)) }
            if wanted, let folder = job.raw_dir {
                let raw = "\(folder)/\(pid)-\(number).raw"
                if (try? bytes.write(to: URL(fileURLWithPath: raw))) != nil { line["raw"] = raw }
            }
        }
        append(line, to: job.log)
    }

    /// The frame's number in its clip, in whole numbers.
    static func frame(_ ticks: Ticks, start: Ticks, frameTicks: Ticks) -> Ticks {
        (ticks - start + frameTicks / 2) / max(1, frameTicks)
    }

    /// Reads the job again when its modification time or size moved. Under `lock`.
    private func reload(_ device: MTLDevice?) {
        guard let path else { return }
        var status = stat()
        guard stat(path, &status) == 0 else {
            (job, seen) = (nil, nil)
            stacks = [:]
            return
        }
        let now = (seconds: status.st_mtimespec.tv_sec, nanoseconds: status.st_mtimespec.tv_nsec,
                   size: Int64(status.st_size))
        if let seen, seen == now { return }
        seen = now
        (job, stacks) = (nil, [:])
        let pid = Int(ProcessInfo.processInfo.processIdentifier)
        guard let data = try? Data(contentsOf: URL(fileURLWithPath: path)),
            let read = try? JSONDecoder().decode(Job.self, from: data)
        else {
            print("WrittenTrial: \(path) is not a job")
            return
        }
        var errors: [[String: Any]] = []
        if let device = device ?? MTLCreateSystemDefaultDevice() {
            for (id, clip) in read.clips where !clip.stack.isEmpty {
                do {
                    guard let number = UInt32(id), clip.stack.count <= 4 else {
                        throw WrittenTrialError(description: "not a clip id, or more than four filters")
                    }
                    stacks[number] = WrittenStack(
                        filters: try clip.stack.map { try filter($0, device: device) },
                        start: clip.start, frameTicks: read.frame_ticks, seed: Float(clip.seed),
                        mutant: read.mutant)
                } catch {
                    errors.append(["clip": id, "error": "\(error)"])
                }
            }
        } else {
            errors.append(["clip": "-", "error": "no Metal device"])
        }
        job = read
        append(["event": "job", "pid": pid, "clips": read.clips.count, "errors": errors], to: read.log)
    }

    /// `bench.swift`'s `load`: the library, a pipeline a pass, the settings padded to 16 bytes.
    private func filter(_ one: Job.Filter, device: MTLDevice) throws -> WrittenFilter {
        var states = pipelines[one.msl]
        if states == nil {
            let text = try String(contentsOfFile: one.msl, encoding: .utf8)
            let library = try device.makeLibrary(source: text, options: nil)
            states = try one.passes.map { pass in
                guard let vertex = library.makeFunction(name: one.vertex),
                    let fragment = library.makeFunction(name: pass.entry)
                else {
                    throw WrittenTrialError(
                        description: "the library has no \(one.vertex) or no \(pass.entry)")
                }
                return try device.makeRenderPipelineState(
                    descriptor: MetalRenderer.pipelineDescriptor(
                        label: "Written filter \(pass.entry)", vertex: vertex, fragment: fragment,
                        blending: false))
            }
            pipelines[one.msl] = states
        }
        var settings = one.settings
        while settings.isEmpty || settings.count % 4 != 0 { settings.append(0) }
        return WrittenFilter(
            passes: zip(states ?? [], one.passes).map { WrittenPass(state: $0, scale: $1.scale) },
            settings: settings)
    }

    /// One line, in one write.
    private func append(_ line: [String: Any], to log: String) {
        guard var data = try? JSONSerialization.data(withJSONObject: line, options: [.sortedKeys])
        else { return }
        data.append(0x0A)
        let file = open(log, O_WRONLY | O_APPEND | O_CREAT, 0o644)
        guard file >= 0 else { return }
        data.withUnsafeBytes { _ = write(file, $0.baseAddress, $0.count) }
        close(file)
    }

    /// The buffer's rows, each row's first `width × 8` bytes (`PlaybackTrials.digest`'s rule).
    private static func pixels(_ buffer: CVPixelBuffer) -> Data? {
        guard CVPixelBufferLockBaseAddress(buffer, .readOnly) == kCVReturnSuccess else { return nil }
        defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
        guard let base = CVPixelBufferGetBaseAddress(buffer) else { return nil }
        let height = CVPixelBufferGetHeight(buffer)
        let stride = CVPixelBufferGetBytesPerRow(buffer)
        let rowBytes = CVPixelBufferGetWidth(buffer) * 8
        guard rowBytes <= stride else { return nil }
        var data = Data(capacity: rowBytes * height)
        for row in 0..<height {
            data.append(
                base.advanced(by: row * stride).assumingMemoryBound(to: UInt8.self), count: rowBytes)
        }
        return data
    }
}

extension MetalRenderer {
    /// `layer` drawn alone into a transparent target as `drawLayer` draws it (no shadow, no motion
    /// blur), `written`'s filters drawn over it as `bench.swift`'s `encode` does, and the result
    /// laid on `pass` once with the layer's blend by motion blur's composite, which clamps to 0…1.
    func drawWritten(
        _ layer: RecipeLayer, _ prepared: PreparedLayer, written: WrittenStack, ticks: Ticks,
        matte: MTLTexture, canvas: RecipeCanvas, pass: inout DestinationPass
    ) throws {
        pass.suspend()
        // Every scratch still out, so a throw gives each one back.
        var held: [MTLTexture] = []
        defer { held.forEach(giveScratch) }
        func give(_ texture: MTLTexture) {
            guard let index = held.firstIndex(where: { $0 === texture }) else { return }
            giveScratch(held.remove(at: index))
        }
        guard let first = takeScratch(like: pass.target) else { throw MotionBlurError.noTarget }
        held.append(first)
        var drawn = DestinationPass(
            buffer: pass.buffer, target: first,
            clear: MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0),
            pipeline: pipelineState(gather: layer.needsGather, blend: false), sampler: sampler)
        guard let encoder = drawn.open() else { throw MotionBlurError.noTarget }
        encoder.setFragmentTexture(matte, index: 1)
        encoder.setFragmentTexture(prepared.look, index: 2)
        encoder.setFragmentTexture(prepared.curves, index: 3)
        encoder.setFragmentTexture(prepared.cutout, index: 4)
        encoder.setFragmentTexture(prepared.cursor, index: 5)
        var uniforms = prepared.uniforms
        if layer.reflection != nil {
            encodeReflection(uniforms: uniforms, texture: prepared.texture, encoder: encoder)
        }
        encoder.setVertexBytes(&uniforms, length: MemoryLayout<LayerUniforms>.stride, index: 0)
        encoder.setFragmentBytes(&uniforms, length: MemoryLayout<LayerUniforms>.stride, index: 0)
        encoder.setFragmentTexture(prepared.texture, index: 0)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        drawn.suspend()

        let n = max(0, WrittenTrial.frame(ticks, start: written.start, frameTicks: written.frameTicks))
        let ofDraw = written.mutant == "size-of-draw"
        var frame = WrittenFrame(
            size: ofDraw
                ? SIMD2(Float(pass.target.width), Float(pass.target.height))
                : SIMD2(Float(canvas.width), Float(canvas.height)),
            frame: Float(written.mutant == "time-clock" ? writtenClock : Int(n)), seed: written.seed)
        var input = first
        for filter in written.filters {
            var previous = input
            for one in filter.passes {
                let width = max(1, Int((Double(pass.target.width) * one.scale).rounded(.up)))
                let height = max(1, Int((Double(pass.target.height) * one.scale).rounded(.up)))
                let whole = width == pass.target.width && height == pass.target.height
                guard
                    let output = whole
                        ? takeScratch(like: pass.target)
                        : stage.surfaces.take(width: width, height: height, mipmapped: false)
                else { throw MotionBlurError.noTarget }
                held.append(output)
                let descriptor = MTLRenderPassDescriptor()
                descriptor.colorAttachments[0].texture = output
                descriptor.colorAttachments[0].loadAction = .clear
                descriptor.colorAttachments[0].clearColor = MTLClearColor(
                    red: 0, green: 0, blue: 0, alpha: 0)
                descriptor.colorAttachments[0].storeAction = .store
                WrittenTrial.shared.sample(descriptor, on: pass.buffer)
                guard let draw = pass.buffer.makeRenderCommandEncoder(descriptor: descriptor)
                else { throw MotionBlurError.noTarget }
                draw.setRenderPipelineState(one.state)
                draw.setFragmentSamplerState(sampler, index: 0)
                draw.setFragmentTexture(input, index: 0)
                draw.setFragmentTexture(previous, index: 1)
                draw.setFragmentBytes(&frame, length: MemoryLayout<WrittenFrame>.stride, index: 0)
                draw.setFragmentBytes(filter.settings, length: filter.settings.count * 4, index: 1)
                draw.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
                draw.endEncoding()
                if previous !== input { give(previous) }
                previous = output
            }
            if previous !== input { give(input) }
            input = previous
        }

        guard let out = pass.open() else { throw MotionBlurError.noTarget }
        out.setRenderPipelineState(motionBlur.composite)
        var u = MotionBlurUniforms()
        u.blendMode = Float(layer.blend.shaderCode)
        out.setFragmentBytes(&u, length: MemoryLayout<MotionBlurUniforms>.stride, index: 0)
        out.setFragmentTexture(input, index: 0)
        out.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        out.setRenderPipelineState(pass.pipeline)
    }
}
