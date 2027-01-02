// A written filter's program: the cache that makes it, the blocks it is handed and the passes it
// draws (FE3b part 2, phase 2b-1; spec §11 WF-27).
//
// Compiled AS `main.swift` over every file in `app/Sources` but the app's own, by
// `filter_programs_proof.py`, as `filter-programs-probe`. It measures and prints one JSON object, which
// the script scores:
//
//   filter-programs-probe cache|waits|blocks|drawing|undrawn <own texts> <app/Resources/Filters> <other texts> <scratch>
//
// Its cache's own texts are the first two folders'. No text the check refuses is in any of them.

import Foundation
import Metal

func stop(_ why: String) -> Never {
    FileHandle.standardError.write(Data("\(why)\n".utf8))
    exit(1)
}

let arguments = CommandLine.arguments
guard arguments.count == 6, let device = MTLCreateSystemDefaultDevice() else {
    stop("usage: filter-programs-probe cache|waits|blocks|drawing|undrawn <own> <bundled> <others> <scratch>")
}
let folders = arguments[2...].map { URL(fileURLWithPath: $0, isDirectory: true) }

func texts(_ folder: URL) throws -> [String: Data] {
    var found: [String: Data] = [:]
    for name in try FilterFiles.names(in: folder) { found[name] = FilterFiles.bytes(of: name, in: folder) }
    return found
}
let mine = try texts(folders[0]), bundled = try texts(folders[1]), others = try texts(folders[2])
let programs = WrittenFilterPrograms(own: Array(bundled.values) + Array(mine.values))

/// `body` off main, the main run loop turning meanwhile.
func offMain<T>(_ body: @escaping () -> T) -> T {
    var answer: T?
    DispatchQueue.global(qos: .userInitiated).async {
        let made = body()
        DispatchQueue.main.async { answer = made }
    }
    while answer == nil { turn(0.02) }
    return answer!
}

func turn(_ seconds: TimeInterval) {
    _ = RunLoop.main.run(mode: .default, before: Date(timeIntervalSinceNow: seconds))
}

func said(_ state: WrittenFilterPrograms.State?) -> String {
    switch state {
    case nil: return "nil"
    case .notOwn?: return "notOwn"
    case .compiling?: return "compiling"
    case .ready(let program)?: return "ready \(program.title)"
    case .failed(let reason)?: return "failed \(reason)"
    }
}

func waited(_ text: Data) -> WrittenFilterPrograms.State {
    offMain { programs.wait(for: text, device: device) }
}

func program(_ name: String) -> WrittenFilterProgram {
    guard let text = mine[name] ?? bundled[name] else { stop("no text \(name)") }
    guard case .ready(let made) = waited(text) else { stop("\(name): \(said(waited(text)))") }
    return made
}

// ---- the cache ----

func cache() throws -> [String: Any] {
    var posts = 0, postsOnMain = 0
    let observer = NotificationCenter.default.addObserver(
        forName: WrittenFilterPrograms.didChange, object: programs, queue: nil
    ) { _ in
        posts += 1
        if Thread.isMainThread { postsOnMain += 1 }
    }
    defer { NotificationCenter.default.removeObserver(observer) }
    let posterize = bundled["posterize"]!
    var out: [String: Any] = ["first": said(programs.state(of: posterize, device: device))]
    out["waited"] = said(waited(posterize))
    out["bundled"] = bundled.mapValues { said(waited($0)) }
    out["blur"] = said(waited(mine["soft-glow"]!))

    let before = programs.checks
    out["others"] = others.mapValues { said(waited($0)) }
    out["checks_moved"] = programs.checks - before

    let folder = folders[3]
    func put(_ text: Data, _ name: String) throws {
        try text.write(to: FilterFiles.url(of: name, in: folder))
    }
    func named(_ name: String) -> String {
        said(programs.state(named: name, in: folder, device: device))
    }
    try put(posterize, "any-name")
    try put(others["grain"]!, "another")
    try put(bundled["threshold"]!, "replaced")
    var files = ["any-name": named("any-name"), "absent": named("absent"), "another": named("another"),
                 "replaced": named("replaced")]
    try put(bundled["solarize"]!, "replaced")
    files["replaced again"] = named("replaced")
    out["files"] = files

    let end = Date(timeIntervalSinceNow: 5)
    while posts < programs.checks, Date() < end { turn(0.02) }
    for _ in 0..<10 { turn(0.02) }
    out["checks"] = programs.checks
    out["checks_on_main"] = programs.checksOnMain
    out["posts"] = posts
    out["posts_on_main"] = postsOnMain
    return out
}

// ---- the waits (WF-29), each on a cache of its own holding Frame Job's texts ----

func waits() throws -> [String: Any] {
    let folder = folders[1], names = try FilterFiles.names(in: folder)
    func fresh(hold: TimeInterval = 0, faults: Int = 0) -> WrittenFilterPrograms {
        let made = WrittenFilterPrograms(own: Array(bundled.values))
        made.compileHold = hold
        made.compileFaults = faults
        return made
    }
    func ask(_ programs: WrittenFilterPrograms, _ seconds: TimeInterval, retrying: Bool = false) -> String {
        said(offMain {
            programs.wait(
                named: names[0], in: folder, device: device, until: Date(timeIntervalSinceNow: seconds),
                retrying: retrying)
        })
    }
    func undrawn(
        _ names: [String], _ programs: WrittenFilterPrograms, retrying: Bool, limit: TimeInterval
    ) -> [String: String] {
        let left = offMain {
            try? Exporter.waitForFilters(
                names, in: folder, retrying: retrying, limit: limit, programs: programs)
        } ?? []
        return Dictionary(uniqueKeysWithValues: left.map { ($0.name, said($0.state)) })
    }

    let now = fresh()
    var out: [String: Any] = ["names": names, "now": [ask(now, 0), ask(now, 10)]]

    let held = fresh(hold: 0.6), start = Date()
    out["left"] = undrawn(names, held, retrying: false, limit: 1)
    out["took"] = Date().timeIntervalSince(start)

    let once = fresh(faults: 1)
    let first = ask(once, 10), checks = once.checks
    let plain = ask(once, 10), moved = once.checks - checks
    out["once"] = [first, plain, ask(once, 10, retrying: true)]
    out["moved"] = moved
    let twice = fresh(faults: 2)
    out["twice"] = [
        ask(twice, 10), ask(twice, 10, retrying: true), ask(twice, 10, retrying: true),
    ]

    for (key, retrying) in [("running asked", true), ("running plain", false)] {
        let programs = fresh(hold: 0.6, faults: 1)
        let left = undrawn([names[0]], programs, retrying: retrying, limit: 10)
        out[key] = ["left": left, "checks": programs.checks] as [String: Any]
    }
    return out
}

// ---- the blocks ----

func blocks() -> [String: Any] {
    let every = program("every-type"), posterize = program("posterize"), copy = program("copy")
    func answer(
        _ program: WrittenFilterProgram, _ entry: [String: FilterSetting]?, hlg: Bool = false
    ) -> [String: Any] {
        let block = program.block(for: entry, hlg: hlg)
        return ["bytes": block.bytes.map(Int.init), "skips": block.skips]
    }
    let tint: [Double] = [0.25, 0.5, 0.75, 0.4]
    let lifted = InputConversions.liftSDR(SIMD3(0.25, 0.5, 0.75))
    return [
        "offsets": Dictionary(uniqueKeysWithValues: every.settings.map { ($0.name, $0.offset) }),
        "size": every.settingsSize,
        "set": answer(every, [
            "amount": .number(0.25), "tilt": .number(30), "invert": .flag(true), "mode": .text("Off"),
            "tint": .color(tint), "width": .number(12),
        ]),
        "empty": answer(every, [:]),
        "none": answer(every, nil),
        "wrong": answer(every, [
            "amount": .text("0.25"), "tilt": .number(.infinity), "invert": .number(1),
            "mode": .text("Nowhere"), "tint": .color([0.1, 0.2, 0.3]), "width": .number(.nan),
            "unknown": .number(3),
        ]),
        "outside": answer(every, [
            "amount": .number(7), "tilt": .number(-10), "tint": .color([2, -1, 0.5, 0.5]),
            "width": .number(100),
        ]),
        "skips": [
            "0": answer(posterize, ["amount": .number(0)]), "-1": answer(posterize, ["amount": .number(-1)]),
            "0.5": answer(posterize, ["amount": .number(0.5)]), "copy": answer(copy, nil),
        ],
        "hlg": answer(every, ["tint": .color(tint)], hlg: true),
        "lifted": [lifted.x, lifted.y, lifted.z].map { Int($0.bitPattern) },
    ]
}

// ---- the drawing ----

struct Case: Decodable {
    let name: String, text: String, width: Int, height: Int
    /// The input's texels as half floats' bits, four a texel.
    let texels: [UInt16]
    let settings: [String: Double]
    /// size, origin, unit, frame, time, seed, white.
    let frame: [Float]
}

func drawing() throws -> [String: Any] {
    guard let queue = device.makeCommandQueue() else { stop("no command queue") }
    let sampling = MTLSamplerDescriptor()
    sampling.minFilter = .linear
    sampling.magFilter = .linear
    sampling.sAddressMode = .clampToEdge
    sampling.tAddressMode = .clampToEdge
    guard let sampler = device.makeSamplerState(descriptor: sampling) else { stop("no sampler") }

    func texture(_ width: Int, _ height: Int, _ format: MTLPixelFormat) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: format, width: width, height: height, mipmapped: false)
        descriptor.usage = [.renderTarget, .shaderRead]
        descriptor.storageMode = .shared
        return device.makeTexture(descriptor: descriptor)
    }

    func drawn(_ one: Case) throws -> [[String: Any]] {
        let program = program(one.text)
        guard let input = texture(one.width, one.height, .rgba16Float),
            let buffer = queue.makeCommandBuffer()
        else { stop("no input") }
        input.replace(
            region: MTLRegionMake2D(0, 0, one.width, one.height), mipmapLevel: 0,
            withBytes: one.texels, bytesPerRow: one.width * 8)
        let f = one.frame
        let frame = FilterFrameBlock(
            size: SIMD2(f[0], f[1]), origin: SIMD2(f[2], f[3]), unit: f[4], frame: f[5], time: f[6],
            seed: f[7], white: f[8])
        var taken: [MTLTexture] = []
        let last = try program.encode(
            input, frame: frame,
            settings: program.block(for: one.settings.mapValues { .number($0) }, hlg: false).bytes,
            sampler: sampler, on: buffer
        ) { width, height, format in
            guard let made = texture(width, height, format) else { return nil }
            taken.append(made)
            return made
        }
        buffer.commit()
        buffer.waitUntilCompleted()
        guard buffer.error == nil, last === taken.last else {
            stop("\(one.name): \(buffer.error.map(String.init(describing:)) ?? "not the last target")")
        }
        return taken.map { target in
            var values = [UInt16](repeating: 0, count: target.width * target.height * 4)
            target.getBytes(
                &values, bytesPerRow: target.width * 8,
                from: MTLRegionMake2D(0, 0, target.width, target.height), mipmapLevel: 0)
            return ["width": target.width, "height": target.height, "format": Int(target.pixelFormat.rawValue),
                    "values": values.map(Int.init)]
        }
    }

    let cases = try JSONDecoder().decode(
        [Case].self, from: Data(contentsOf: folders[3].appendingPathComponent("cases.json")))
    return Dictionary(uniqueKeysWithValues: try cases.map { ($0.name, try drawn($0)) })
}

// ---- what cannot be drawn (spec §11 WF-30) ----

struct UseCase: Decodable {
    let name: String, project: ProjectSnapshot
    /// The export's range, its end left out.
    let range: [Ticks]
}

func undrawn() throws -> [String: Any] {
    typealias State = WrittenFilterPrograms.State
    let states: [(String, State?)] = [
        ("no file", nil), ("not own", .notOwn), ("blur", .failed(WrittenFilterPrograms.blurStepSentence)),
        ("failed", .failed("the card said no.")), ("failed, no stop", .failed("line 3: no such name")),
        ("compiling", .compiling), ("ready", .ready(program("posterize"))),
    ]
    func said(_ sentence: (State?, String) -> String?) -> [String: String] {
        Dictionary(uniqueKeysWithValues: states.map { ($0.0, sentence($0.1, "warm-fade") ?? "nil") })
    }
    typealias Refused = (clip: UInt32, name: String, reason: String, late: Bool)
    let one: Refused = (12, "warm-fade", "no", false), two: Refused = (3, "a", "yes", false)
    let late: Refused = (12, "warm-fade", "slow", true), later: Refused = (20, "b", "slow", true)
    func refusal(_ refused: [Refused]) -> String {
        Exporter.ExportError.filtersUndrawn(refused).localizedDescription
    }
    let uses = try JSONDecoder().decode(
        [UseCase].self, from: Data(contentsOf: folders[3].appendingPathComponent("uses.json")))
    return [
        "clauses": said { WrittenFilterTrouble.clause($0, name: $1) },
        "rows": said { WrittenFilterTrouble.row($0, name: $1) },
        "row, no folder": WrittenFilterTrouble.row(named: "warm-fade", in: nil) ?? "nil",
        "frame": WrittenFilterTrouble.frameSentences([
            Exporter.UndrawnFilter(name: "warm-fade", state: .notOwn, clip: 12),
            Exporter.UndrawnFilter(name: "b", state: .compiling, clip: 3),
            Exporter.UndrawnFilter(name: "a", state: nil, clip: 3),
        ]),
        "one": refusal([one]),
        "two": refusal([two, one]),
        "late": refusal([late]),
        "two late": refusal([late, later]),
        "one and late": refusal([two, late]),
        "two and late": refusal([two, late, (30, "c", "no", false)]),
        "uses": Dictionary(uniqueKeysWithValues: uses.map { one in
            (one.name, [
                "range": Exporter.filterUses(in: one.project, range: one.range[0]..<one.range[1]),
                "every": Exporter.filterUses(in: one.project, range: nil),
            ])
        }),
        "work": bundled.keys.reduce(into: [String: Int]()) { $0[$1] = program($1).work },
    ]
}

let answer: [String: Any]
switch arguments[1] {
case "cache": answer = try cache()
case "waits": answer = try waits()
case "blocks": answer = blocks()
case "drawing": answer = try drawing()
case "undrawn": answer = try undrawn()
default: stop("no group \(arguments[1])")
}
FileHandle.standardOutput.write(
    try JSONSerialization.data(withJSONObject: answer, options: [.sortedKeys]))
