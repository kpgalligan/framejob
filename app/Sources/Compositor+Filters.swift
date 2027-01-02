import Foundation
import Metal
import simd

/// The written filters' stage (spec §11 WF-28): a layer's picture drawn upright and alone at its own
/// size (PREPARE), each of its written filters run over that, and the result drawn where the layer
/// goes (PLACE). PREPARE and PLACE are the layer pass itself under a rewritten block. `hideBound` 3
/// says the texture is the cropped picture alone: the vertex stage then samples `local`.

/// What the stage draws for one layer, worked out with no Metal.
struct FilterStagePlan {
    enum Step {
        /// An index into the layer's first four `filters`.
        case filter(Int)
        /// A point filter between two written ones: a draw of its own.
        case between(FilterProps)
    }

    /// The longest side of a target, in pixels (WF-5 (d)).
    static let maxSide = 6144

    /// Every target's size.
    let width: Int
    let height: Int
    /// The filters' `Frame`.
    let frame: FilterFrameBlock
    /// What the four slots hold in PREPARE and in PLACE.
    let prepareFilters: [FilterProps]
    let placeFilters: [FilterProps]
    /// The first and the last are `.filter`.
    let steps: [Step]

    /// Nil for a slate, and when none is drawn. `drawn` holds the written filters that can be, by
    /// their index in the layer's first four `filters`.
    init?(layer: RecipeLayer, uniforms: LayerUniforms, drawn: Set<Int>, quality: Double) {
        guard uniforms.slate < 0.5, let clock = layer.filterFrame, let first = drawn.min(),
            let last = drawn.max()
        else { return nil }
        let cropped = Self.croppedSize(uniforms)
        let share = min(1, Double(Self.maxSide) / Double(max(cropped.x, cropped.y))) * quality
        width = max(1, Int((Double(cropped.x) * share).rounded()))
        height = max(1, Int((Double(cropped.y) * share).rounded()))
        frame = FilterFrameBlock(
            size: cropped, origin: SIMD2(uniforms.cropL, uniforms.cropT), unit: Float(clock.unit),
            frame: Float(clock.frame), time: Float(clock.time), seed: Float(clock.seed),
            white: uniforms.hlgOutput > 0.5 ? uniforms.liftedWhite : 1)

        let filters = Array(layer.filters.prefix(FilterProps.max))
        var steps: [Step] = []
        for (index, filter) in filters.enumerated() where index >= first && index <= last {
            if drawn.contains(index) {
                steps.append(.filter(index))
            } else if filter.isPoint {
                steps.append(.between(filter))
            }
        }
        self.steps = steps
        prepareFilters = filters.enumerated().map { index, filter in
            !filter.isPoint || index < first ? filter : .emptySlot
        }
        placeFilters = filters.enumerated().map { index, filter in
            filter.isPoint && index > last ? filter : .emptySlot
        }
    }

    /// PREPARE's block: `u` drawn at scale 1 into a target of `width` × `height` that its cropped
    /// picture fills, with nothing of where it goes or how it is laid there.
    static func prepare(_ u: LayerUniforms, filters: [FilterProps], width: Int, height: Int)
        -> LayerUniforms
    {
        var u = u
        let cropped = croppedSize(u)
        u.canvasWidth = cropped.x
        u.canvasHeight = cropped.y
        u.canvasPerDestX = cropped.x / Float(max(1, width))
        u.canvasPerDestY = cropped.y / Float(max(1, height))
        u.anchorX = u.sourceWidth / 2 - u.cropL
        u.anchorY = u.sourceHeight / 2 - u.cropT
        u.scale = 1
        u.rotation = 0
        u.cornerRadius = 0
        u.opacity = 1
        u.blendMode = 0
        u.clipEnabled = 0
        u.spotDim = 0
        u.linearLight = 0
        u.transitionKind = 0
        u.partnerAlpha = 0
        u.shadowMask = 0
        u.reflectionPass = 0
        u.fill(filters)
        return u
    }

    /// PLACE's block: `u` with every step PREPARE ran off, its texture the cropped picture, upright
    /// and premultiplied.
    static func place(_ u: LayerUniforms, filters: [FilterProps]) -> LayerUniforms {
        var u = u
        u.hideBound = 3
        u.premultiplied = 1
        u.sourceQuarterTurns = 0
        u.sourceMirrored = 0
        u.chromaEnabled = 0
        u.brightness = 0
        u.contrast = 0
        u.saturation = 0
        u.hue = 0
        u.toneEnabled = 0
        u.wheelsEnabled = 0
        u.curvesEnabled = 0
        u.hueCurvesEnabled = 0
        u.lookEnabled = 0
        u.obscureEnabled = 0
        u.cutoutEnabled = 0
        u.cursorEnabled = 0
        u.cursorSamples = 0
        u.spotZoom = 1
        u.fill(filters)
        return u
    }

    /// The block of a point filter drawn between two written ones: that filter alone, from one
    /// target to another of the same size (WF-28 (d)).
    static func between(_ u: LayerUniforms, filter: FilterProps, width: Int, height: Int)
        -> LayerUniforms
    {
        var u = place(
            prepare(u, filters: [], width: width, height: height), filters: [filter])
        u.spotEnabled = 0
        return u
    }

    /// The cropped picture in the layer's own units, as the vertex stage has it.
    private static func croppedSize(_ u: LayerUniforms) -> SIMD2<Float> {
        SIMD2(max(u.sourceWidth - u.cropL - u.cropR, 1), max(u.sourceHeight - u.cropT - u.cropB, 1))
    }
}

extension FilterProps {
    /// Shader code 0: a slot the layer pass passes over.
    fileprivate static let emptySlot = FilterProps(custom: "", settings: [:])

    /// One of the layer pass's four per-pixel filters, which run in the list's order.
    fileprivate var isPoint: Bool {
        switch kind {
        case .sepia, .noir, .vignette, .invert: return true
        case .blur, .sharpen, .pixelate, .custom: return false
        }
    }
}

extension LayerUniforms {
    /// All four slots written: `filters`, then empty ones.
    fileprivate mutating func fill(_ filters: [FilterProps]) {
        let empty = Array(repeating: FilterProps.emptySlot, count: FilterProps.max)
        apply(filters: Array((filters + empty).prefix(FilterProps.max)))
    }
}

extension MetalRenderer {
    /// Draws `layer`'s written filters, when it has any that can be drawn, and points `prepared` at
    /// the result. After `hideFirst` and `blurFirst`, whose copies PREPARE reads. `folder` is the
    /// project's `filters/`; with none, nothing is drawn. On the frame's own command buffer, as HIDE
    /// is. Every throw leaves `pass` suspended.
    func filterFirst(
        _ layer: RecipeLayer, _ prepared: inout PreparedLayer, folder: @autoclosure () -> URL?,
        pass: inout DestinationPass
    ) throws {
        guard layer.filterFrame != nil, let folder = folder() else { return }
        let hlg = prepared.uniforms.hlgOutput > 0.5
        var programs: [Int: (program: WrittenFilterProgram, settings: [UInt8])] = [:]
        for (index, filter) in layer.filters.prefix(FilterProps.max).enumerated() {
            guard filter.kind == .custom, let name = filter.filter,
                case .ready(let program)? = filterPrograms.state(
                    named: name, in: folder, device: device)
            else { continue }
            let block = program.block(for: filter.settings, hlg: hlg)
            if !block.skips { programs[index] = (program, block.bytes) }
        }
        guard let plan = FilterStagePlan(
            layer: layer, uniforms: prepared.uniforms, drawn: Set(programs.keys),
            quality: filterPool.quality)
        else { return }

        filterPool.beginStage()
        pass.suspend()
        var source = prepared
        source.uniforms = FilterStagePlan.prepare(
            prepared.uniforms, filters: plan.prepareFilters, width: plan.width, height: plan.height)
        var picture = try filterTarget(plan)
        try drawStage(source, gather: layer.needsGather, into: picture, buffer: pass.buffer)
        for step in plan.steps {
            let input = picture
            var targets: [MTLTexture] = []
            switch step {
            case .filter(let index):
                guard let (program, settings) = programs[index] else { continue }
                picture = try program.encode(
                    input, frame: plan.frame, settings: settings, sampler: sampler, on: pass.buffer
                ) { width, height, format in
                    let target = filterPool.take(width, height, format)
                    if let target { targets.append(target) }
                    return target
                }
            case .between(let filter):
                picture = try filterTarget(plan)
                let block = FilterStagePlan.between(
                    prepared.uniforms, filter: filter, width: plan.width, height: plan.height)
                try drawStage(
                    filtered(prepared, input, block), gather: false, into: picture,
                    buffer: pass.buffer)
            }
            for spent in targets + [input] where spent !== picture { filterPool.give(spent) }
        }
        filterPool.endStage(keeping: picture)
        prepared = filtered(
            prepared, picture,
            FilterStagePlan.place(prepared.uniforms, filters: plan.placeFilters))
    }

    /// A target of the stage's own, for PREPARE or a point filter's draw.
    private func filterTarget(_ plan: FilterStagePlan) throws -> MTLTexture {
        guard let target = filterPool.take(plan.width, plan.height, MetalRenderer.workingFormat)
        else { throw FilterDrawError.noTarget }
        return target
    }

    /// `layer` with `picture` for its picture, under `uniforms`.
    private func filtered(
        _ layer: PreparedLayer, _ picture: MTLTexture, _ uniforms: LayerUniforms
    ) -> PreparedLayer {
        var layer = layer
        layer.uniforms = uniforms
        layer.texture = picture
        layer.original = picture
        layer.pixelHidden = picture
        layer.hidden = placeholder
        layer.blurred = placeholder
        return layer
    }

    /// One layer draw over the whole of `target`, cleared first, with no matte and no blend.
    private func drawStage(
        _ source: PreparedLayer, gather: Bool, into target: MTLTexture, buffer: MTLCommandBuffer
    ) throws {
        var drawn = DestinationPass(
            buffer: buffer, target: target,
            clear: MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0),
            pipeline: pipelineState(gather: gather, blend: false), sampler: sampler)
        guard let encoder = drawn.open() else { throw FilterDrawError.noTarget }
        // The textures every layer draw binds (`drawLayer`).
        encoder.setFragmentTexture(source.texture, index: 0)
        encoder.setFragmentTexture(placeholder, index: 1)
        encoder.setFragmentTexture(source.look, index: 2)
        encoder.setFragmentTexture(source.curves, index: 3)
        encoder.setFragmentTexture(source.cutout, index: 4)
        encoder.setFragmentTexture(source.cursor, index: 5)
        encoder.setFragmentTexture(source.original, index: 6)
        encoder.setFragmentTexture(source.hidden, index: 7)
        encoder.setFragmentTexture(source.pixelHidden, index: 8)
        encoder.setFragmentTexture(source.blurred, index: 9)
        var uniforms = source.uniforms
        encoder.setVertexBytes(&uniforms, length: MemoryLayout<LayerUniforms>.stride, index: 0)
        encoder.setFragmentBytes(&uniforms, length: MemoryLayout<LayerUniforms>.stride, index: 0)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        drawn.suspend()
    }
}
