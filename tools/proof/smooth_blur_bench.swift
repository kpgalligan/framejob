// tools/proof/smooth_blur_bench.swift — the bench half of `smooth_blur_proof.py --timing` (spec §11
// WF-7): graphics-card time for one full-frame layer with a Blur filter, drawn by the tree and as
// the base drew it. Compiled as `main.swift` over every other file of `app/Sources` through
// `swift_build.build(optimize=True)`, with the tree's shader beside it as `default.metallib`.
//
//   smooth_blur_bench --base BASE.metallib --width W --height H --frames N --rounds R --out JSON
//
// The tree's series is the app's own code: `MetalRenderer.uniforms`, `blurFirst` and `drawLayer`
// onto a 16-bit-float target. The base's is the same uniform block and textures on the base
// shader's own layer pipeline, one draw. Each frame is one command buffer, waited on, timed as
// `gpuEndTime − gpuStartTime`; a series is 5 warm-up frames and N timed ones, and the two are run
// by turns, the first of each pair changing, after 60 frames that wake the card. The JSON is {case: {"tree": [median ms a round], "base": [...]}}.
import Foundation
import Metal

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data("smooth_blur_bench: \(message)\n".utf8))
    exit(2)
}

var given: [String: String] = [:]
var arguments = CommandLine.arguments.dropFirst().makeIterator()
while let flag = arguments.next() {
    guard let value = arguments.next() else { fail("\(flag) takes a value") }
    given[flag] = value
}
guard let basePath = given["--base"], let width = given["--width"].flatMap(Int.init),
    let height = given["--height"].flatMap(Int.init),
    let frames = given["--frames"].flatMap(Int.init), frames > 0,
    let rounds = given["--rounds"].flatMap(Int.init), rounds > 0, let out = given["--out"]
else { fail("usage: --base --width --height --frames --rounds --out") }

guard let renderer = MetalRenderer() else { fail("no MetalRenderer: is default.metallib beside me?") }
let device = renderer.device
guard let queue = device.makeCommandQueue(),
    let baseLibrary = try? device.makeLibrary(URL: URL(fileURLWithPath: basePath)),
    let baseVertex = baseLibrary.makeFunction(name: "framejob_layer_vertex")
else { fail("the base's library would not load") }

func baseState(gather: Bool) -> MTLRenderPipelineState {
    guard let fragment = MetalRenderer.layerFragment(baseLibrary, gather: gather),
        let state = try? device.makeRenderPipelineState(
            descriptor: MetalRenderer.pipelineDescriptor(
                label: "base layer", vertex: baseVertex, fragment: fragment))
    else { fail("the base's pipeline would not build") }
    return state
}
let baseStates = [false: baseState(gather: false), true: baseState(gather: true)]

/// A video frame's stand-in: 8-bit, opaque, with detail everywhere.
let picture: MTLTexture = {
    let descriptor = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
    descriptor.usage = .shaderRead
    descriptor.storageMode = .shared
    guard let texture = device.makeTexture(descriptor: descriptor) else { fail("no picture") }
    var bytes = [UInt8](repeating: 255, count: width * height * 4)
    for y in 0..<height {
        for x in 0..<width {
            let at = (y * width + x) * 4
            bytes[at] = UInt8(x * 255 / width)
            bytes[at + 1] = UInt8(y * 255 / height)
            bytes[at + 2] = (x / 3 + y / 5) % 2 == 0 ? 40 : 210
        }
    }
    texture.replace(
        region: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0, withBytes: bytes,
        bytesPerRow: width * 4)
    return texture
}()
let target: MTLTexture = {
    let descriptor = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: MetalRenderer.workingFormat, width: width, height: height, mipmapped: false)
    descriptor.usage = [.renderTarget, .shaderRead]
    descriptor.storageMode = .private
    guard let texture = device.makeTexture(descriptor: descriptor) else { fail("no target") }
    return texture
}()
let canvas = RecipeCanvas(width: width, height: height)

struct Case {
    let name: String
    let layer: RecipeLayer
    let prepared: PreparedLayer
}

func makeCase(_ name: String, _ amounts: [Double]) -> Case {
    let filters = amounts.map { "{\"kind\": \"blur\", \"amount\": \($0)}" }.joined(separator: ",")
    guard let layer = try? JSONDecoder().decode(
        RecipeLayer.self, from: Data("{\"filters\": [\(filters)]}".utf8)),
        layer.filters.count == amounts.count,
        var uniforms = renderer.uniforms(
            for: layer, canvas: canvas, destination: CGSize(width: width, height: height))
    else { fail("no layer for \(name)") }
    uniforms.sourceWidth = Float(width)
    uniforms.sourceHeight = Float(height)
    uniforms.lookEnabled = 0
    uniforms.curvesEnabled = 0
    uniforms.hueCurvesEnabled = 0
    return Case(
        name: name, layer: layer,
        prepared: PreparedLayer(
            uniforms: uniforms, texture: picture, original: picture, hidden: renderer.placeholder,
            pixelHidden: picture, blurred: renderer.placeholder, look: renderer.looks.placeholder,
            curves: renderer.looks.curves.placeholder, cursor: renderer.placeholder,
            cutout: renderer.placeholder))
}

let cases = [
    makeCase("a plain clip", []), makeCase("Blur 9 %", [0.09]), makeCase("Blur 12 %", [0.12]),
    makeCase("Blur 20 %", [0.2]),
    makeCase("Blur under the meeting point", [BlurPlan.fullSizeTo / BlurPlan.maxRadius - 0.01]),
    makeCase("Blur 50 %", [0.5]), makeCase("Blur 100 %", [1]), makeCase("four at 100 %", [1, 1, 1, 1]),
]

/// One frame's graphics-card time, in milliseconds.
func frame(_ item: Case, tree: Bool) -> Double {
    guard let buffer = queue.makeCommandBuffer() else { fail("no command buffer") }
    let state = tree ? renderer.pipeline : baseStates[item.layer.needsGather]!
    var pass = DestinationPass(
        buffer: buffer, target: target, clear: MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1),
        pipeline: state, sampler: renderer.sampler)
    guard let encoder = pass.open() else { fail("no encoder") }
    var prepared = item.prepared
    if tree {
        renderer.blurPool.beginFrame()
        defer { renderer.blurPool.endFrame() }
        do {
            try renderer.blurFirst(item.layer, &prepared, pass: &pass)
            try renderer.drawLayer(
                item.layer, prepared, matte: renderer.placeholder, canvas: canvas, pass: &pass)
        } catch { fail("\(item.name): \(error)") }
    } else {
        for (index, texture) in [
            prepared.texture, renderer.placeholder, prepared.look, prepared.curves, prepared.cutout,
            prepared.cursor, prepared.original, prepared.hidden, prepared.pixelHidden,
        ].enumerated() {
            encoder.setFragmentTexture(texture, index: index)
        }
        let size = MemoryLayout<LayerUniforms>.stride
        encoder.setVertexBytes(&prepared.uniforms, length: size, index: 0)
        encoder.setFragmentBytes(&prepared.uniforms, length: size, index: 0)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
    }
    pass.suspend()
    buffer.commit()
    buffer.waitUntilCompleted()
    if let error = buffer.error { fail("\(item.name): \(error)") }
    return (buffer.gpuEndTime - buffer.gpuStartTime) * 1000
}

var answer: [String: [String: [Double]]] = [:]
// The card comes up to speed first, and who goes first changes with each round and case.
for _ in 0..<60 { _ = frame(cases[1], tree: false) }
for round in 0..<rounds {
    for (index, item) in cases.enumerated() {
        let order = [("tree", true), ("base", false)]
        for (tag, tree) in (round + index) % 2 == 0 ? order : order.reversed() {
            for _ in 0..<5 { _ = frame(item, tree: tree) }
            let times = (0..<frames).map { _ in frame(item, tree: tree) }.sorted()
            answer[item.name, default: [:]][tag, default: []].append(times[times.count / 2])
        }
    }
}
guard let data = try? JSONSerialization.data(withJSONObject: answer, options: .sortedKeys),
    (try? data.write(to: URL(fileURLWithPath: out))) != nil
else { fail("cannot write \(out)") }
