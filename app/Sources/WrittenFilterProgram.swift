import Foundation
import Metal
import simd

/// The postlude's `Frame`, field for field (`filter/src/postlude.rs`): 40 bytes.
struct FilterFrameBlock {
    var size: SIMD2<Float>, origin: SIMD2<Float>
    var unit: Float, frame: Float, time: Float, seed: Float, white: Float, pad: Float = 0
}

enum FilterDrawError: LocalizedError {
    case noTarget
    var errorDescription: String? { "A clip's filtered copy could not be made." }
}

/// One written filter as the graphics card runs it (spec §11 WF-27): its description, its settings
/// laid out as its `Settings` block, and its passes drawn from one texture to another. Immutable:
/// read it from any thread. Made only by `WrittenFilterPrograms`.
final class WrittenFilterProgram {
    enum Kind: Equatable {
        case number(min: Double, max: Double, fallback: Double), angle(min: Double, max: Double, fallback: Double)
        case flag(fallback: Bool), choice(options: [String], fallback: Int), color(fallback: SIMD4<Float>)
    }
    struct Setting {
        let name: String
        let kind: Kind
        let offset: Int
    }
    struct Pass {
        let state: MTLRenderPipelineState
        let scale: Double
    }
    /// The `Settings` block's bytes, and whether the filter does nothing at them (`amount` at 0).
    struct Block {
        let bytes: [UInt8]
        let skips: Bool
    }

    /// WF-27 (f): between its own passes a filter's values may go over or under. The last pass's
    /// target cuts them to 0…1, and a value that is not a number to 0, as they are stored.
    static let passFormat: MTLPixelFormat = .rgba16Float
    static let resultFormat: MTLPixelFormat = .rgba16Unorm

    let digest: String, title: String, settings: [Setting], settingsSize: Int, passes: [Pass], work: Int

    /// Compiles `checked`'s Metal, so never on the main thread. Throws for a filter with a blur
    /// step, and what Metal or the description's reading throws.
    init(checked: ReelFilter, digest: String, device: MTLDevice) throws {
        let described = try ReelJSON.decoder().decode(
            Described.self, from: Data(checked.describeJSON().utf8))
        var steps: [(entry: String, scale: Double)] = []
        for pass in described.passes {
            guard let entry = pass.entry else {
                throw ReelCoreError(message: WrittenFilterPrograms.blurStepSentence)
            }
            steps.append((entry, pass.scale ?? 1))
        }
        let options = MTLCompileOptions()
        options.languageVersion = .version3_1
        let library = try device.makeLibrary(source: checked.metal(), options: options)
        func function(_ name: String) throws -> MTLFunction {
            guard let function = library.makeFunction(name: name) else {
                throw ReelCoreError(message: "its Metal has no \(name)")
            }
            return function
        }
        let vertex = try function(described.vertex)
        passes = try steps.enumerated().map { index, step in
            let isLast = index == steps.count - 1
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.label = "filter \(described.name) \(index)"
            descriptor.vertexFunction = vertex
            descriptor.fragmentFunction = try function(step.entry)
            descriptor.colorAttachments[0].pixelFormat = isLast ? Self.resultFormat : Self.passFormat
            descriptor.colorAttachments[0].isBlendingEnabled = false
            return Pass(state: try device.makeRenderPipelineState(descriptor: descriptor), scale: step.scale)
        }
        settings = try described.settings.map {
            Setting(name: $0.name, kind: try $0.kind(), offset: $0.offset)
        }
        self.digest = digest
        title = described.name
        settingsSize = described.settingsSize
        work = described.work
    }

    // MARK: - The settings

    /// `entry`'s settings as the filter reads them (WF-27 (d)); `hlg` lifts a color into an HLG
    /// project.
    func block(for entry: [String: FilterSetting]?, hlg: Bool) -> Block {
        var bytes = [UInt8](repeating: 0, count: max(16, (settingsSize + 15) / 16 * 16))
        var skips = false
        for setting in settings {
            let floats = Self.floats(of: setting.kind, entry?[setting.name], hlg: hlg)
            floats.withUnsafeBytes { raw in
                guard setting.offset >= 0, setting.offset + raw.count <= bytes.count else { return }
                bytes.replaceSubrange(setting.offset..<setting.offset + raw.count, with: raw)
            }
            if setting.name == "amount", floats[0] <= 0 { skips = true }
        }
        return Block(bytes: bytes, skips: skips)
    }

    /// One setting's floats: `value` where it is of the setting's kind, else the file's default.
    private static func floats(of kind: Kind, _ value: FilterSetting?, hlg: Bool) -> [Float] {
        switch kind {
        case .number(let low, let high, let fallback), .angle(let low, let high, let fallback):
            var number = fallback
            if case .number(let held)? = value, held.isFinite { number = min(max(held, low), high) }
            return [Float(number)]
        case .flag(let fallback):
            var flag = fallback
            if case .flag(let held)? = value { flag = held }
            return [flag ? 1 : 0]
        case .choice(let options, let fallback):
            var place = fallback
            if case .text(let name)? = value, let found = options.firstIndex(of: name) { place = found }
            return [Float(place)]
        case .color(let fallback):
            var color = fallback
            if case .color(let held)? = value, held.count == 4, held.allSatisfy(\.isFinite) {
                let channels = held.map { Float(min(max($0, 0), 1)) }
                color = SIMD4(channels[0], channels[1], channels[2], channels[3])
            }
            var rgb = SIMD3(color.x, color.y, color.z)
            if hlg { rgb = InputConversions.liftSDR(rgb) }
            return [rgb.x, rgb.y, rgb.z, color.w]
        }
    }

    // MARK: - The passes

    /// Encodes every pass over `input`, the whole of which is the picture (WF-27 (e)), and answers
    /// the last one's target. `take` hands out each target by width, height and format; whoever
    /// gave it takes it back. `settings` is a `Block`'s bytes.
    func encode(
        _ input: MTLTexture, frame: FilterFrameBlock, settings: [UInt8], sampler: MTLSamplerState,
        on buffer: MTLCommandBuffer, take: (Int, Int, MTLPixelFormat) -> MTLTexture?
    ) throws -> MTLTexture {
        var frame = frame
        var previous = input
        for (index, pass) in passes.enumerated() {
            let width = max(1, Int((Double(input.width) * pass.scale).rounded(.up)))
            let height = max(1, Int((Double(input.height) * pass.scale).rounded(.up)))
            let format = index == passes.count - 1 ? Self.resultFormat : Self.passFormat
            guard let output = take(width, height, format) else { throw FilterDrawError.noTarget }
            let descriptor = MTLRenderPassDescriptor()
            descriptor.colorAttachments[0].texture = output
            descriptor.colorAttachments[0].loadAction = .dontCare
            descriptor.colorAttachments[0].storeAction = .store
            guard let draw = buffer.makeRenderCommandEncoder(descriptor: descriptor)
            else { throw FilterDrawError.noTarget }
            draw.setRenderPipelineState(pass.state)
            draw.setFragmentSamplerState(sampler, index: 0)
            draw.setFragmentTexture(input, index: 0)
            draw.setFragmentTexture(previous, index: 1)
            draw.setFragmentBytes(&frame, length: MemoryLayout<FilterFrameBlock>.stride, index: 0)
            draw.setFragmentBytes(settings, length: settings.count, index: 1)
            draw.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            draw.endEncoding()
            previous = output
        }
        return previous
    }
}

/// The description (`filter/src/describe.rs`), as far as the app reads it.
private struct Described: Decodable {
    let name: String, vertex: String, settings: [Setting], settingsSize: Int, passes: [Pass], work: Int

    /// A blur step has no `entry`.
    struct Pass: Decodable {
        let entry: String?
        let scale: Double?
    }

    struct Setting: Decodable {
        let name: String, type: String, min: Double?, max: Double?, options: [String]?, offset: Int
        let `default`: FilterSetting

        func kind() throws -> WrittenFilterProgram.Kind {
            switch (type, `default`) {
            case ("number", .number(let value)):
                if let min, let max { return .number(min: min, max: max, fallback: value) }
            case ("angle", .number(let value)):
                if let min, let max { return .angle(min: min, max: max, fallback: value) }
            case ("switch", .flag(let value)):
                return .flag(fallback: value)
            case ("choice", .text(let value)):
                if let options, let place = options.firstIndex(of: value) {
                    return .choice(options: options, fallback: place)
                }
            case ("color", .text(let value)):
                if let color = Self.color(value) { return .color(fallback: color) }
            default: break
            }
            throw ReelCoreError(message: "its setting \(name) could not be read")
        }

        /// `#rrggbb` or `#rrggbbaa`.
        private static func color(_ text: String) -> SIMD4<Float>? {
            let digits = text.dropFirst()
            guard text.first == "#", digits.count == 6 || digits.count == 8,
                let code = UInt32(digits, radix: 16)
            else { return nil }
            let whole = digits.count == 8 ? code : code << 8 | 0xFF
            func channel(_ shift: UInt32) -> Float { Float(whole >> shift & 0xFF) / 255 }
            return SIMD4(channel(24), channel(16), channel(8), channel(0))
        }
    }
}
