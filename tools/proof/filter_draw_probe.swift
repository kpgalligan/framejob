// The written filters' stage, drawn as `encodeLayers` draws a layer (FE3b part 2, phase 2b-2; spec §11
// WF-28): `uniforms(for:)`, a `PreparedLayer` made by hand, `hideFirst`, `blurFirst`, `filterFirst`,
// `drawLayer` onto a 16-bit-float target, which is read back.
//
// Compiled AS `main.swift` over every file in `app/Sources` but the app's own, by
// `filter_draw_proof.py`, as `filter-draw-probe`, with the tree's shader beside it as
// `default.metallib`. It measures; the script scores the one JSON object it prints:
//
//   filter-draw-probe row ROW <own texts> <project's filters> <scratch>
//   filter-draw-probe frames WIDTH HEIGHT <own texts> <project's filters> <scratch>
//   filter-draw-probe bench WIDTH HEIGHT FRAMES ROUNDS <own texts> <project's filters> <scratch>
//
// The cache's own texts are the first folder's. No text the check refuses is in either.

import Foundation
import Metal

func stop(_ why: String) -> Never {
    FileHandle.standardError.write(Data("filter-draw-probe: \(why)\n".utf8))
    exit(1)
}

let arguments = Array(CommandLine.arguments.dropFirst())
guard arguments.count >= 5, let renderer = MetalRenderer() else {
    stop("usage: row|frames|bench … <own> <project> <scratch>; is default.metallib beside me?")
}
let device = renderer.device
guard let queue = device.makeCommandQueue() else { stop("no command queue") }
let folders = arguments.suffix(3).map { URL(fileURLWithPath: $0, isDirectory: true) }
let own = folders[0], project = folders[1], scratch = folders[2]

/// `body` off main, the main run loop turning meanwhile.
func offMain<T>(_ body: @escaping () -> T) -> T {
    var answer: T?
    DispatchQueue.global(qos: .userInitiated).async {
        let made = body()
        DispatchQueue.main.async { answer = made }
    }
    while answer == nil { _ = RunLoop.main.run(mode: .default, before: Date(timeIntervalSinceNow: 0.02)) }
    return answer!
}

/// Every own text compiled, so no frame meets one still compiling.
let programs: WrittenFilterPrograms = {
    guard let names = try? FilterFiles.names(in: own) else { stop("no own texts") }
    let texts = names.compactMap { FilterFiles.bytes(of: $0, in: own) }
    let programs = WrittenFilterPrograms(own: texts)
    for (name, text) in zip(names, texts) {
        guard case .ready = offMain({ programs.wait(for: text, device: device) })
        else { stop("\(name) has no program") }
    }
    return programs
}()
renderer.filterPrograms = programs

// ---- pictures ----

/// Four channels a pixel, 0 to 1.
struct Picture {
    let width: Int, height: Int
    var values: [Float]

    init(_ width: Int, _ height: Int, _ pixel: (Int, Int) -> SIMD4<Float>) {
        self.width = width
        self.height = height
        values = []
        values.reserveCapacity(width * height * 4)
        for y in 0..<height {
            for x in 0..<width {
                let p = pixel(x, y)
                values += [p.x, p.y, p.z, p.w]
            }
        }
    }

    /// As a video frame has it, 8 bits, or `deep` at 16.
    func texture(deep: Bool = false) -> MTLTexture {
        let format: MTLPixelFormat = deep ? .rgba16Unorm : .rgba8Unorm
        if deep {
            return upload(values.map { UInt16(($0 * 65535).rounded()) }, width, height, format, 8)
        }
        return upload(values.map { UInt8(($0 * 255).rounded()) }, width, height, format, 4)
    }
}

func upload<T>(_ bytes: [T], _ width: Int, _ height: Int, _ format: MTLPixelFormat, _ stride: Int) -> MTLTexture {
    let descriptor = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: format, width: width, height: height, mipmapped: false)
    descriptor.usage = [.shaderRead, .renderTarget]
    descriptor.storageMode = .shared
    guard let texture = device.makeTexture(descriptor: descriptor) else { stop("no picture") }
    texture.replace(
        region: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0, withBytes: bytes,
        bytesPerRow: width * stride)
    return texture
}

let W = 320, H = 180

/// One-pixel lines both ways, a checker and a ramp, in bands of 20 rows.
func lines(_ x: Int, _ y: Int) -> SIMD4<Float> {
    switch y / 20 % 3 {
    case 0: return SIMD4(Float(x % 2), Float(y % 2), Float(1 - x % 2), 1)
    case 1:
        let on = Float((x + y) % 2)
        return SIMD4(on, 1 - on, on, 1)
    default:
        let along = Float(x) / Float(W - 1)
        return SIMD4(along, Float(y) / Float(H - 1), 1 - along, 1)
    }
}

/// `lines` on the left half; the right half clear and holding its mirror inverted, so across the line
/// the hidden color is the edge's turned over. `premultiplied`, each color times its alpha.
func halves(premultiplied: Bool) -> Picture {
    Picture(W, H) { x, y in
        if x < W / 2 { return lines(x, y) }
        if premultiplied { return .zero }
        let mirrored = lines(W - 1 - x, y)
        return SIMD4(1 - mirrored.x, 1 - mirrored.y, 1 - mirrored.z, 0)
    }
}

/// A frame or a target read back.
struct Image {
    let width: Int, height: Int, format: MTLPixelFormat
    let bits: [UInt16]

    var values: [Float] {
        format == .rgba16Float
            ? bits.map { Float(Float16(bitPattern: $0)) } : bits.map { Float($0) / 65535 }
    }

    func pixel(_ x: Int, _ y: Int) -> [Double] {
        let at = (y * width + x) * 4
        return values[at..<at + 4].map(Double.init)
    }
}

// ---- a layer, drawn ----

typealias JSON = [String: Any]

func custom(_ name: String, _ settings: JSON = [:]) -> JSON {
    ["kind": "custom", "filter": name, "settings": settings]
}

func builtIn(_ kind: String, _ amount: Double = 1) -> JSON { ["kind": kind, "amount": amount] }

struct Scene {
    var picture: MTLTexture
    /// The layer's recipe keys but its filters.
    var layer: JSON = [:]
    var filters: [JSON] = []
    var premultiplied = true
    var slate = false
    var canvas = RecipeCanvas(width: 400, height: 260)
    var clock: JSON = ["frame": 45, "time": 1.5, "seed": 40000, "unit": 0.5]

    func filtered(_ filters: [JSON]) -> Scene {
        var scene = self
        scene.filters = filters
        return scene
    }
}

struct Drawn {
    let image: Image
    /// The stage's own result, asked for.
    let result: Image?
    /// What the stage threw, when it did.
    let thrown: String?
    let gpu: Double, encode: Double
}

func decoded(_ scene: Scene) -> RecipeLayer {
    var keys = scene.layer
    keys["filters"] = scene.filters
    // As the core writes it: only for a layer with a written filter.
    if scene.filters.contains(where: { $0["kind"] as? String == "custom" }) { keys["filter_frame"] = scene.clock }
    guard let data = try? JSONSerialization.data(withJSONObject: keys),
        let layer = try? ReelJSON.decoder().decode(RecipeLayer.self, from: data),
        layer.filters.count == scene.filters.count
    else { stop("no layer") }
    return layer
}

/// Targets are kept by size, so a bench makes one.
var targets: [Int: MTLTexture] = [:]

func target(_ width: Int, _ height: Int) -> MTLTexture {
    if let made = targets[width << 16 | height] { return made }
    let descriptor = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: MetalRenderer.workingFormat, width: width, height: height, mipmapped: false)
    descriptor.usage = [.renderTarget, .shaderRead]
    descriptor.storageMode = .private
    guard let texture = device.makeTexture(descriptor: descriptor) else { stop("no target") }
    targets[width << 16 | height] = texture
    return texture
}

/// One frame of `scene`, delivered at `quality` of its canvas.
func draw(
    _ scene: Scene, quality: Double = 1, folder: URL? = project, result wanted: Bool = false,
    read: Bool = true
) -> Drawn {
    let layer = decoded(scene)
    let size = CGSize(
        width: (Double(scene.canvas.width) * quality).rounded(),
        height: (Double(scene.canvas.height) * quality).rounded())
    guard var uniforms = renderer.uniforms(for: layer, canvas: scene.canvas, destination: size),
        let buffer = queue.makeCommandBuffer()
    else { stop("no block") }
    uniforms.sourceWidth = Float(scene.picture.width)
    uniforms.sourceHeight = Float(scene.picture.height)
    uniforms.premultiplied = scene.premultiplied ? 1 : 0
    uniforms.slate = scene.slate ? 1 : 0
    uniforms.lookEnabled = 0
    uniforms.curvesEnabled = 0
    uniforms.hueCurvesEnabled = 0
    var prepared = PreparedLayer(
        uniforms: uniforms, texture: scene.picture, original: scene.picture,
        hidden: renderer.placeholder, pixelHidden: scene.picture, blurred: renderer.placeholder,
        look: renderer.looks.placeholder, curves: renderer.looks.curves.placeholder,
        cursor: renderer.placeholder, cutout: renderer.placeholder)
    let output = target(Int(size.width), Int(size.height))
    var pass = DestinationPass(
        buffer: buffer, target: output, clear: MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0),
        pipeline: renderer.pipeline, sampler: renderer.sampler)
    guard pass.open() != nil else { stop("no encoder") }

    let started = DispatchTime.now().uptimeNanoseconds
    renderer.hidePool.beginFrame()
    renderer.blurPool.beginFrame()
    renderer.filterPool.beginFrame(quality: Double(size.width) / Double(scene.canvas.width))
    var thrown: String?
    var kept: MTLTexture?
    do {
        try renderer.hideFirst(layer, &prepared, pass: &pass)
        try renderer.blurFirst(layer, &prepared, pass: &pass)
        let before = prepared.texture
        try renderer.filterFirst(layer, &prepared, folder: folder, pass: &pass)
        if prepared.texture !== before { kept = prepared.texture }
        try renderer.drawLayer(
            layer, prepared, matte: renderer.placeholder, canvas: scene.canvas, pass: &pass)
    } catch { thrown = "\(error)" }
    pass.suspend()
    let image = read ? copy(output, buffer) : nil
    let result = wanted ? kept.map { copy($0, buffer) } : nil
    let encode = Double(DispatchTime.now().uptimeNanoseconds - started) / 1e6
    buffer.commit()
    buffer.waitUntilCompleted()
    renderer.hidePool.endFrame()
    renderer.blurPool.endFrame()
    renderer.filterPool.endFrame()
    if let error = buffer.error { stop("\(error)") }
    return Drawn(
        image: image?() ?? Image(width: 0, height: 0, format: output.pixelFormat, bits: []),
        result: result?(), thrown: thrown, gpu: (buffer.gpuEndTime - buffer.gpuStartTime) * 1000,
        encode: encode)
}

/// `texture` blitted out on `buffer`; its bits once that has completed.
func copy(_ texture: MTLTexture, _ buffer: MTLCommandBuffer) -> () -> Image {
    let width = texture.width, height = texture.height
    guard let out = device.makeBuffer(length: width * height * 8, options: .storageModeShared),
        let blit = buffer.makeBlitCommandEncoder()
    else { stop("no read-back") }
    blit.copy(
        from: texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(),
        sourceSize: MTLSize(width: width, height: height, depth: 1), to: out, destinationOffset: 0,
        destinationBytesPerRow: width * 8, destinationBytesPerImage: width * height * 8)
    blit.endEncoding()
    let format = texture.pixelFormat
    return {
        let words = out.contents().bindMemory(to: UInt16.self, capacity: width * height * 4)
        return Image(
            width: width, height: height, format: format,
            bits: Array(UnsafeBufferPointer(start: words, count: width * height * 4)))
    }
}

func bytes(_ scene: Scene, folder: URL? = project) -> [UInt16] { draw(scene, folder: folder).image.bits }

// ---- two frames compared ----

enum Place { case inside, rim, edge }

/// The largest differences of two frames, in 255ths. `place` says which pixels are the cropped edge's
/// rim (WF-28 (i)) and which the line where a straight source's alpha changes ((j)).
func differences(_ one: Image, _ other: Image, _ place: ((Int, Int) -> Place)? = nil) -> JSON {
    let a = one.values, b = other.values
    guard a.count == b.count else { stop("two sizes") }
    var color: Float = 0, alpha: Float = 0, rim: Float = 0, edge: Float = 0, edgeAlpha: Float = 0
    var rims = 0, edges = 0, over = 0, drawn = 0
    a.withUnsafeBufferPointer { a in
        b.withUnsafeBufferPointer { b in
            for y in 0..<one.height {
                for x in 0..<one.width {
                    let at = (y * one.width + x) * 4
                    if b[at + 3] > 0 { drawn += 1 }
                    let c = max(abs(a[at] - b[at]), abs(a[at + 1] - b[at + 1]), abs(a[at + 2] - b[at + 2]))
                    let d = abs(a[at + 3] - b[at + 3])
                    guard !c.isNaN, !d.isNaN else { stop("not a number at \(x), \(y)") }
                    switch place?(x, y) ?? .inside {
                    case .inside:
                        color = max(color, c)
                        alpha = max(alpha, d)
                        if max(c, d) * 255 > 1 { over += 1 }
                    case .rim:
                        rims += 1
                        rim = max(rim, c, d)
                    case .edge:
                        edges += 1
                        edge = max(edge, c)
                        edgeAlpha = max(edgeAlpha, d)
                    }
                }
            }
        }
    }
    func levels(_ value: Float) -> Double { Double(value) * 255 }
    return ["color": levels(color), "alpha": levels(alpha), "over": over, "drawn": drawn,
            "rim": levels(rim), "rims": rims, "edge": levels(edge), "edge_alpha": levels(edgeAlpha),
            "edges": edges]
}

let crop: JSON = ["l": 120, "t": 60, "r": 90, "b": 40]
let shapes: [(String, JSON)] = [("whole", [:]), ("cropped", ["crop": crop]), ("round", ["corner_radius": 40])]
/// On whole pixels: the picture's top left corner is the canvas's (47, 35).
let placed: JSON = ["x": 7, "y": -5]
let LEFT = 47, TOP = 35

/// S1's measure: `copy` against no filter at scale 1, straight and premultiplied.
func atRest(_ canvas: RecipeCanvas) -> JSON {
    var answer: JSON = [:]
    for premultiplied in [false, true] {
        let picture = halves(premultiplied: premultiplied).texture()
        for (name, shape) in shapes {
            let plain = Scene(
                picture: picture, layer: shape.merging(placed) { a, _ in a },
                premultiplied: premultiplied, canvas: canvas)
            answer["\(name) \(premultiplied ? "premultiplied" : "straight")"] = differences(
                draw(plain.filtered([custom("copy")])).image, draw(plain).image)
        }
    }
    return answer
}

/// Where a frame's pixel reads the picture, in its own pixels; nil off the layer and its reflection.
struct Reading {
    let cropped: Bool, reflected: Bool
    let scale = 0.5, turn = 30.0 * .pi / 180, gap = 20.0, share = 0.5

    var l: Double { cropped ? 120 : 0 }
    var t: Double { cropped ? 60 : 0 }
    var wide: Double { cropped ? 110 : Double(W) }
    var tall: Double { cropped ? 80 : Double(H) }

    func source(_ x: Int, _ y: Int) -> SIMD2<Double>? {
        let dx = Double(x) + 0.5 - 207, dy = Double(y) + 0.5 - 105
        let c = cos(-turn), s = sin(-turn)
        let px = (c * dx - s * dy) / scale + Double(W) / 2
        let py = (s * dx + c * dy) / scale + Double(H) / 2
        guard px >= l, px <= l + wide, py >= t else { return nil }
        if py <= t + tall { return SIMD2(px, py) }
        let down = py - t - tall - gap
        guard reflected, down >= 0, down <= tall * share else { return nil }
        return SIMD2(px, t + tall - down)
    }

    /// The rim: the pixels whose four samples cross a cropped edge. The line: 1.5 pixels round where
    /// the pattern's alpha changes.
    func place(straight: Bool) -> (Int, Int) -> Place {
        { x, y in
            guard let at = source(x, y) else { return .inside }
            let near = 0.501
            if cropped, at.x < l + near || at.x > l + wide - near || at.y < t + near || at.y > t + tall - near {
                return .rim
            }
            return straight && abs(at.x - Double(W) / 2) <= 1.5 ? .edge : .inside
        }
    }
}

func turned() -> JSON {
    var answer: JSON = [:]
    let lean: JSON = ["x": 7, "y": -25, "scale": 0.5, "rotation": 30]
    for premultiplied in [false, true] {
        let picture = halves(premultiplied: premultiplied).texture()
        for (name, shape) in shapes {
            for reflected in [false, true] {
                var layer = shape.merging(lean) { a, _ in a }
                if reflected { layer["reflection"] = ["opacity": 1, "height": 0.5, "gap": 20, "falloff": 0] }
                let plain = Scene(picture: picture, layer: layer, premultiplied: premultiplied)
                let reading = Reading(cropped: name == "cropped", reflected: reflected)
                let key = "\(name)\(reflected ? " reflected" : "") \(premultiplied ? "premultiplied" : "straight")"
                answer[key] = differences(
                    draw(plain.filtered([custom("copy")])).image, draw(plain).image,
                    reading.place(straight: !premultiplied))
            }
        }
    }
    return answer
}

/// Order, and the draw between two written filters.
func order() -> JSON {
    let pattern = Picture(W, H, lines)
    let plain = Scene(picture: pattern.texture(), layer: placed)
    let invert = builtIn("invert"), half = custom("half")
    /// The most any pixel is from `formula` of the picture's own, in 255ths.
    func against(_ filters: [JSON], _ formula: (Float) -> Float) -> Double {
        let image = draw(plain.filtered(filters)).image, drawn = image.values
        var worst: Float = 0
        for y in 0..<H {
            for x in 0..<W {
                let from = (y * W + x) * 4, at = ((y + TOP) * image.width + x + LEFT) * 4
                for c in 0..<3 {
                    let shade = (pattern.values[from + c] * 255).rounded() / 255
                    worst = max(worst, abs(drawn[at + c] - formula(shade)))
                }
                worst = max(worst, abs(drawn[at + 3] - 1))
            }
        }
        return Double(worst) * 255
    }
    let linear = RecipeCanvas(width: 400, height: 260, blending: .linear)
    let round: JSON = ["x": 7, "y": -5, "corner_radius": 40, "opacity": 0.5]
    let worked = Picture(W, H) { x, y in
        let p = lines(x, y)
        func shade(_ c: Float) -> Float { 0.5 * (1 - 0.5 * (c * 255).rounded() / 255) }
        return SIMD4(shade(p.x), shade(p.y), shade(p.z), 1)
    }.texture(deep: true)
    let between = draw(
        Scene(picture: plain.picture, layer: round, filters: [half, invert, half], canvas: linear)).image
    let reference = Scene(picture: worked, layer: round, canvas: linear)
    var opaque = reference
    opaque.layer["opacity"] = 1
    let blur = builtIn("blur")
    let first = bytes(plain.filtered([blur, half]))
    return [
        "invert, half": against([invert, half]) { 0.5 * (1 - $0) },
        "half, invert": against([half, invert]) { 1 - 0.5 * $0 },
        "half, invert, half": against([half, invert, half]) { 0.5 * (1 - 0.5 * $0) },
        "blur either side": first == bytes(plain.filtered([half, blur])),
        "the blur blurs": first != bytes(plain.filtered([half])),
        "between": differences(between, draw(reference).image),
        "between, opaque": differences(between, draw(opaque).image),
    ]
}

/// What a region hides, under a filter that reads 40 pixels away.
func hidden() -> JSON {
    func picture(_ name: String) -> MTLTexture {
        guard let rgb = try? Data(contentsOf: scratch.appendingPathComponent(name)), rgb.count == 1280 * 720 * 3
        else { stop("no \(name)") }
        var rgba = [UInt8](repeating: 255, count: 1280 * 720 * 4)
        for i in 0..<1280 * 720 {
            for c in 0..<3 { rgba[i * 4 + c] = rgb[i * 3 + c] }
        }
        return upload(rgba, 1280, 720, .rgba8Unorm, 4)
    }
    guard let text = try? Data(contentsOf: scratch.appendingPathComponent("region.json")),
        let region = try? JSONSerialization.jsonObject(with: text)
    else { stop("no region.json") }
    let pair = [picture("noise.rgb"), picture("raised.rgb")]
    let smear = custom("smear")
    func same(_ layer: JSON, _ filters: [JSON]) -> Bool {
        let drawn = pair.map { picture in
            bytes(Scene(
                picture: picture, layer: layer, filters: filters,
                canvas: RecipeCanvas(width: 1280, height: 720),
                clock: ["frame": 0, "time": 0, "seed": 1, "unit": 1]))
        }
        return drawn[0] == drawn[1]
    }
    var answer: JSON = [:]
    for (name, filters) in [("smear", [smear]), ("blur, smear", [builtIn("blur"), smear])] {
        answer[name] = ["region on": same(["obscure": [region]], filters), "region off": same([:], filters)]
    }
    return answer
}

func said(_ held: [(width: Int, height: Int, format: MTLPixelFormat)]) -> [String] {
    held.map { "\($0.width)x\($0.height) \($0.format == .rgba16Float ? "float" : "unorm")" }.sorted()
}

func wide() -> MTLTexture { Picture(7000, 100) { x, _ in SIMD4(Float(x % 2), 0.5, 0.5, 1) }.texture() }

/// `frame`'s numbers as `show` answers them, and `grid`'s lines.
func numbers() -> JSON {
    let pattern = Picture(W, H, lines).texture()
    let hlg = RecipeCanvas(width: 400, height: 260, output: .hlg)
    func shown(_ scene: Scene, quality: Double = 1) -> [Double] {
        ["Size", "Origin", "Clock", "Rest"].flatMap { which -> [Double] in
            guard let result = draw(
                scene.filtered([custom("show", ["which": which])]), quality: quality, result: true).result
            else { stop("no result") }
            return Array(result.pixel(result.width / 2, result.height / 2).prefix(3))
        }
    }
    let cropped = Scene(picture: pattern, layer: ["crop": crop])
    var bright = cropped
    bright.canvas = hlg
    var columns: [String: [Int]] = [:], sizes: [[Int]] = [], made: [Int] = []
    for left in [60, 120] {
        let moved = Scene(
            picture: pattern, layer: ["crop": ["l": left, "t": 60, "r": 210 - left, "b": 40]],
            filters: [custom("grid")])
        guard let result = draw(moved, result: true).result else { stop("no grid") }
        columns["\(left)"] = (0..<result.width).filter { result.pixel($0, 40)[0] > 0.5 }.map { $0 + left }
        sizes.append([result.width, result.height])
        made.append(renderer.filterPool.made)
    }
    return [
        "cropped": shown(cropped), "hlg": shown(bright), "half": shown(cropped, quality: 0.5),
        "wide": shown(Scene(picture: wide())), "columns": columns, "grid sizes": sizes, "made": made,
        "lifted": Double(InputConversions.liftSDR(SIMD3<Float>(1, 1, 1)).x),
    ]
}

/// What the pool holds after one frame of each.
func sizes() -> JSON {
    func held(_ scene: Scene, quality: Double = 1) -> [String] {
        renderer.filterPool = FilterPool(device: device)
        _ = draw(scene, quality: quality)
        return said(renderer.filterPool.held)
    }
    let cropped = Scene(
        picture: Picture(W, H, lines).texture(), layer: ["crop": crop], filters: [custom("copy")])
    return [
        "cropped": held(cropped), "half": held(cropped, quality: 0.5),
        "wide": held(Scene(picture: wide(), filters: [custom("copy")])),
        "two": held(cropped.filtered([custom("two")])),
        "four": held(cropped.filtered(Array(repeating: custom("half"), count: 4))),
    ]
}

func kept() -> JSON {
    let pattern = Picture(W, H, lines).texture()
    let small = Scene(picture: pattern, layer: ["crop": crop], filters: [custom("copy")])
    let large = Scene(picture: pattern, filters: [custom("copy")])
    _ = draw(small)
    let first = said(renderer.filterPool.held)
    _ = draw(large)
    let second = said(renderer.filterPool.held), made = renderer.filterPool.made
    _ = draw(large)
    return ["first": first, "second": second, "made": renderer.filterPool.made - made]
}

func faulted() -> JSON {
    let scene = Scene(picture: Picture(W, H, lines).texture(), filters: [custom("copy")])
    let sound = draw(scene)
    renderer.filterPool = FilterPool(device: device, fault: true)
    let broken = draw(scene)
    return [
        "sound": sound.thrown ?? "drawn", "broken": broken.thrown ?? "drawn",
        "nothing": broken.image.bits.allSatisfy { $0 == 0 }, "something": sound.image.bits.contains { $0 != 0 },
    ]
}

/// A layer whose written filters are none of them drawn.
func undrawn() -> JSON {
    let plain = Scene(picture: halves(premultiplied: false).texture(), layer: ["crop": crop], premultiplied: false)
    var slate = plain
    slate.slate = true
    let without = bytes(plain)
    let off = custom("posterize", ["amount": 0])
    let cases: [(String, Scene, URL?, [UInt16])] = [
        ("amount 0", plain.filtered([off]), project, without),
        ("not own", plain.filtered([custom("grain")]), project, without),
        ("missing", plain.filtered([custom("absent")]), project, without),
        ("all three", plain.filtered([off, custom("grain"), custom("absent")]), project, without),
        ("no folder", plain.filtered([custom("half")]), nil, without),
        ("slate", slate.filtered([custom("half")]), project, bytes(slate)),
    ]
    var same: [String: Bool] = [:]
    for (name, scene, folder, wanted) in cases { same[name] = bytes(scene, folder: folder) == wanted }
    let made = renderer.filterPool.made
    return ["same": same, "made": made, "control": bytes(plain.filtered([custom("half")])) != without]
}

// ---- the card, and the bench ----

func card(_ width: Int, _ height: Int) -> JSON {
    guard let rgb = try? Data(contentsOf: scratch.appendingPathComponent("card.rgb")),
        rgb.count == width * height * 3
    else { stop("no card.rgb") }
    var rgba = [UInt8](repeating: 255, count: width * height * 4)
    for i in 0..<width * height {
        for c in 0..<3 { rgba[i * 4 + c] = rgb[i * 3 + c] }
    }
    let plain = Scene(
        picture: upload(rgba, width, height, .rgba8Unorm, 4),
        canvas: RecipeCanvas(width: width, height: height))
    var frames = [("no-filter", plain)]
    for name in ["posterize", "solarize", "threshold"] {
        frames.append(("\(name)-default", plain.filtered([custom(name)])))
        frames.append(("\(name)-full", plain.filtered([custom(name, ["amount": 1])])))
    }
    for (name, scene) in frames {
        let values = draw(scene).image.values
        var out = Data(capacity: width * height * 3)
        for i in 0..<width * height {
            for c in 0..<3 { out.append(UInt8((min(max(values[i * 4 + c], 0), 1) * 255).rounded())) }
        }
        guard (try? out.write(to: scratch.appendingPathComponent("\(name).rgb"))) != nil
        else { stop("cannot write \(name)") }
    }
    return ["frames": frames.map(\.0)]
}

/// Milliseconds a frame, the graphics card's and the time to encode: the median of each round.
func bench(_ width: Int, _ height: Int, _ frames: Int, _ rounds: Int) -> JSON {
    let picture = Picture(width, height) { x, y in
        SIMD4((x / 3 + y / 5) % 2 == 0 ? 0.16 : 0.82, Float(y) / Float(height), Float(x) / Float(width), 1)
    }.texture()
    let canvas = RecipeCanvas(width: width, height: height)
    let one = [custom("posterize")]
    let four = one + [custom("solarize"), custom("threshold")] + one
    let fixed: (Int) -> JSON = { _ in ["crop": ["l": 64, "t": 32, "r": 64, "b": 32]] }
    let moving: (Int) -> JSON = { ["crop": ["l": 64, "t": 32, "r": 32 + $0 % 64, "b": 32]] }
    let cases: [(String, [JSON], (Int) -> JSON)] = [
        ("a plain clip", [], { _ in [:] }), ("one filter", one, { _ in [:] }),
        ("four", four, { _ in [:] }), ("four, a fixed crop", four, fixed),
        ("four, a crop whose size changes", four, moving),
    ]
    func frame(_ item: (String, [JSON], (Int) -> JSON), _ index: Int) -> Drawn {
        draw(Scene(picture: picture, layer: item.2(index), filters: item.1, canvas: canvas), read: false)
    }
    for index in 0..<60 { _ = frame(cases[0], index) }
    var answer: [String: [String: [Double]]] = [:]
    for round in 0..<rounds {
        for turn in cases.indices {
            let item = cases[(turn + round) % cases.count]
            for index in 0..<5 { _ = frame(item, index) }
            let drawn = (0..<frames).map { frame(item, $0 + 5) }
            for (kind, times) in [("gpu", drawn.map(\.gpu)), ("encode", drawn.map(\.encode))] {
                answer[item.0, default: [:]][kind, default: []].append(times.sorted()[frames / 2])
            }
        }
    }
    return answer
}

let counts = arguments.dropFirst().compactMap(Int.init)
let answer: JSON
switch (arguments[0], arguments[1]) {
case ("row", "P1"): answer = ["block": MemoryLayout<LayerUniforms>.size, "card": device.name]
case ("row", "S1"): answer = atRest(RecipeCanvas(width: 400, height: 260))
case ("row", "S2"): answer = turned()
case ("row", "S3"): answer = order()
case ("row", "S4"): answer = hidden()
case ("row", "S5"): answer = numbers()
case ("row", "S6"): answer = sizes()
case ("row", "S7"): answer = kept()
case ("row", "S8"): answer = faulted()
case ("row", "S9"): answer = undrawn()
case ("row", "S10"):
    answer = [
        "linear": atRest(RecipeCanvas(width: 400, height: 260, blending: .linear)),
        "hlg": atRest(RecipeCanvas(width: 400, height: 260, output: .hlg)),
    ]
case ("frames", _) where counts.count == 2: answer = card(counts[0], counts[1])
case ("bench", _) where counts.count == 4 && counts.allSatisfy({ $0 > 0 }):
    answer = bench(counts[0], counts[1], counts[2], counts[3])
default: stop("no such call: \(arguments)")
}
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: answer, options: [.sortedKeys]))
