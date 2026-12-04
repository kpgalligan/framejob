// The stage-3d look spike's binary (compiled as main.swift):
//
//     stage3d-spike <job.json>
//
// reads the job, runs its mode (video, stills, passes, sheet, timings) and
// prints one JSON line on stdout and exits 0, or writes the reason to stderr
// and exits 1. tools/proof/stage3d_spike/README.md has the job's keys.

import Foundation
import Metal
import simd

struct Stage3DJobError: Error, CustomStringConvertible {
    var description: String
}

func stage3dJobString(_ job: [String: Any], _ key: String) throws -> String {
    guard let value = job[key] as? String else { throw Stage3DJobError(description: "the job has no \(key)") }
    return value
}

func stage3dJobInt(_ job: [String: Any], _ key: String) throws -> Int {
    guard let value = job[key] as? NSNumber else { throw Stage3DJobError(description: "the job has no \(key)") }
    return value.intValue
}

func stage3dJobFloat(_ job: [String: Any], _ key: String) -> Float? {
    (job[key] as? NSNumber).map { $0.floatValue }
}

func stage3dRound(_ x: Double, _ places: Double = 1e6) -> Double { (x * places).rounded() / places }

func stage3dMakeRenderer(_ job: [String: Any], width: Int? = nil, height: Int? = nil) throws -> Stage3DRenderer {
    let stageURL = URL(fileURLWithPath: try stage3dJobString(job, "stage"))
    let stage = try JSONDecoder().decode(Stage3DStage.self, from: Data(contentsOf: stageURL))
    try stage3dValidate(stage)
    let scale = (job["picture_scale"] as? NSNumber)?.doubleValue ?? 2
    return try Stage3DRenderer(
        metallib: URL(fileURLWithPath: try stage3dJobString(job, "metallib")),
        picture: URL(fileURLWithPath: try stage3dJobString(job, "picture")), pictureScale: scale, stage: stage,
        width: try width ?? stage3dJobInt(job, "width"), height: try height ?? stage3dJobInt(job, "height"))
}

func stage3dOptions(_ job: [String: Any]) -> Stage3DOptions {
    Stage3DOptions(lensSamples: (job["lens_samples"] as? NSNumber)?.intValue ?? 256,
                   gatherTaps: (job["gather_taps"] as? NSNumber)?.intValue ?? 256,
                   fNumber: nil, bloomStrength: nil, bloomThreshold: nil, emissionGain: nil)
}

/// One result row for a rendered frame: its PNG, digest, luma and the focus read-back.
func stage3dShotRow(_ renderer: Stage3DRenderer, _ frame: Stage3DFrame, name: String, png: URL) throws
    -> [String: Any] {
    let bytes = try renderer.readBGRA(frame.final)
    try stage3dWritePNG(bgra: bytes, width: renderer.width, height: renderer.height, to: png)
    let focus = frame.camera.pose.focusUV
    var row: [String: Any] = [
        "name": name, "png": png.path, "sha256": stage3dSHA256(bytes),
        "mean_luma": stage3dRound(stage3dMeanLuma(bytes)),
        "method": frame.method.rawValue, "frame": frame.frame,
        "f_number": stage3dRound(Double(frame.camera.pose.focalMM / frame.camera.aperture), 1e4),
        "focus_uv": [Double(focus.x), Double(focus.y)].map { stage3dRound($0) },
        "gpu_ms": frame.gpuMilliseconds.mapValues { stage3dRound($0, 1e3) },
    ]
    if let readback = try renderer.focusReadback(frame) {
        row["focus_px"] = [readback.pixel.x, readback.pixel.y]
        row["focus_uv_at_px"] = [Double(readback.uvAtPixel.x), Double(readback.uvAtPixel.y)].map { stage3dRound($0) }
        row["focus_coc_px"] = stage3dRound(Double(readback.cocPx), 1e4)
        row["max_coc_px"] = stage3dRound(Double(readback.maxCocPx), 1e4)
    } else {
        for key in ["focus_px", "focus_uv_at_px", "focus_coc_px", "max_coc_px"] { row[key] = NSNull() }
    }
    if let projected = stage3dProject(frame.camera, uv: focus, cardSizeMM: renderer.cardSizeMM,
                                      width: renderer.width, height: renderer.height) {
        row["focus_projected"] = [Double(projected.x), Double(projected.y)].map { stage3dRound($0, 1e3) }
    }
    return row
}

func stage3dRunVideo(_ job: [String: Any]) throws -> [String: Any] {
    let renderer = try stage3dMakeRenderer(job)
    let out = URL(fileURLWithPath: try stage3dJobString(job, "out"))
    let options = stage3dOptions(job)
    let w = renderer.width, h = renderer.height, fps = renderer.stage.fps
    let accURL = out.appendingPathComponent("move-accumulated.mov")
    let gatURL = out.appendingPathComponent("move-gathered.mov")
    let cmpURL = out.appendingPathComponent("move-compare.mov")
    let compare = h <= 1080
    let acc = try Stage3DMovieWriter(url: accURL, width: w, height: h, fps: fps)
    let gat = try Stage3DMovieWriter(url: gatURL, width: w, height: h, fps: fps)
    let cmp = compare ? try Stage3DMovieWriter(url: cmpURL, width: 2 * w, height: h, fps: fps) : nil
    var gpu: [String: Double] = [:]
    let frames = renderer.stage.frameCount
    for f in 0..<frames {
        let a = try renderer.render(frame: f, method: .accumulated, options: options)
        let aBytes = try renderer.readBGRA(a.final)
        let g = try renderer.render(frame: f, method: .gathered, options: options)
        let gBytes = try renderer.readBGRA(g.final)
        for (k, v) in a.gpuMilliseconds { gpu["accumulated." + k, default: 0] += v }
        for (k, v) in g.gpuMilliseconds { gpu["gathered." + k, default: 0] += v }
        try acc.append { Stage3DMovieWriter.copy(aBytes, width: w, height: h, x: 0, into: $0, rowBytes: $1) }
        try gat.append { Stage3DMovieWriter.copy(gBytes, width: w, height: h, x: 0, into: $0, rowBytes: $1) }
        try cmp?.append { base, rowBytes in
            Stage3DMovieWriter.copy(aBytes, width: w, height: h, x: 0, into: base, rowBytes: rowBytes)
            Stage3DMovieWriter.copy(gBytes, width: w, height: h, x: w, into: base, rowBytes: rowBytes)
        }
    }
    try acc.finish()
    try gat.finish()
    try cmp?.finish()
    let files = [accURL, gatURL] + (compare ? [cmpURL] : [])
    return ["device": renderer.deviceName, "files": files.map(\.path), "frames": frames,
            "gpu_ms_mean": gpu.mapValues { stage3dRound($0 / Double(frames), 1e3) }]
}

func stage3dRunStills(_ job: [String: Any]) throws -> [String: Any] {
    let renderer = try stage3dMakeRenderer(job)
    let out = URL(fileURLWithPath: try stage3dJobString(job, "out"))
    guard let shots = job["shots"] as? [[String: Any]] else { throw Stage3DJobError(description: "the job has no shots") }
    var rows: [[String: Any]] = []
    for shot in shots {
        let name = try stage3dJobString(shot, "name")
        let method = Stage3DMethod(rawValue: try stage3dJobString(shot, "method"))
        guard let method else { throw Stage3DJobError(description: "shot \(name): no such method") }
        var options = stage3dOptions(job)
        options.fNumber = stage3dJobFloat(shot, "f_number")
        options.bloomStrength = stage3dJobFloat(shot, "bloom_strength")
        options.bloomThreshold = stage3dJobFloat(shot, "bloom_threshold")
        options.emissionGain = stage3dJobFloat(shot, "emission_gain")
        let frame = try renderer.render(frame: try stage3dJobInt(shot, "frame"), method: method, options: options)
        rows.append(try stage3dShotRow(renderer, frame, name: name, png: out.appendingPathComponent("\(name).png")))
    }
    return ["device": renderer.deviceName, "files": rows.map { $0["png"]! }, "shots": rows]
}

func stage3dRunPasses(_ job: [String: Any]) throws -> [String: Any] {
    let renderer = try stage3dMakeRenderer(job)
    let out = URL(fileURLWithPath: try stage3dJobString(job, "out"))
    let folder = out.appendingPathComponent("passes")
    let index = try stage3dJobInt(job, "frame")
    let options = stage3dOptions(job)
    let w = renderer.width, h = renderer.height
    let acc = try renderer.render(frame: index, method: .accumulated, options: options)
    let accRow = try stage3dShotRow(renderer, acc, name: "final-accumulated",
                                    png: folder.appendingPathComponent("final-accumulated.png"))
    let gat = try renderer.render(frame: index, method: .gathered, options: options)
    let gatRow = try stage3dShotRow(renderer, gat, name: "final-gathered",
                                    png: folder.appendingPathComponent("final-gathered.png"))
    // The card's nearest and farthest visible depth, over covered texels.
    let scene = try renderer.readHalf4(gat.textures["scene"]!)
    let coc = try renderer.readHalf4(gat.textures["coc"]!)
    var near = Float.greatestFiniteMagnitude, far: Float = 0
    var i = 0
    while i < scene.count {
        if coc[i + 3] >= 0.5 { near = min(near, scene[i + 3]); far = max(far, scene[i + 3]) }
        i += 4
    }
    if far <= near { near = 0; far = 1 }
    // |accumulated − gathered| over the linear depth-of-field results' rgb.
    let a = try renderer.readHalf4(acc.textures["accumulated"]!)
    let g = try renderer.readHalf4(gat.textures["gathered"]!)
    var sum = 0.0, peak: Float = 0
    i = 0
    while i < a.count {
        for c in 0..<3 {
            let d = abs(a[i + c] - g[i + c])
            sum += Double(d)
            peak = max(peak, d)
        }
        i += 4
    }
    let meanAbs = sum / Double(w * h * 3)
    let pictures: [(String, String, [UInt8])] = [
        ("scene", "Scene: pinhole, linear light, depth in alpha",
         try renderer.view(mode: 0, first: gat.textures["scene"]!)),
        ("depth", String(format: "Depth: %.0f mm (white) to %.0f mm", near, far),
         try renderer.view(mode: 1, first: gat.textures["scene"]!, second: gat.textures["coc"]!, near: near,
                           far: far)),
        ("coc", String(format: "Circle of confusion: r / %.1f px", renderer.cocCapPx),
         try renderer.view(mode: 2, first: gat.textures["coc"]!)),
        ("gathered", "Gathered: \(options.gatherTaps) taps, golden-angle spiral",
         try renderer.view(mode: 0, first: gat.textures["gathered"]!)),
        ("accumulated", "Accumulated: \(options.lensSamples) lens samples",
         try renderer.view(mode: 0, first: acc.textures["accumulated"]!)),
        ("difference", String(format: "|accumulated − gathered| × 8 (mean %.4f, max %.3f)", meanAbs, peak),
         try renderer.view(mode: 3, first: acc.textures["accumulated"]!, second: gat.textures["gathered"]!)),
        ("bloom", "Bloom alone: blur(T), accumulated",
         try renderer.view(mode: 0, first: acc.textures["bloom"]!)),
    ]
    var files: [String] = []
    var cells: [(png: URL, label: String)] = []
    for (name, label, bytes) in pictures {
        let url = folder.appendingPathComponent("\(name).png")
        try stage3dWritePNG(bgra: bytes, width: w, height: h, to: url)
        files.append(url.path)
        cells.append((url, label))
    }
    cells.append((folder.appendingPathComponent("final-accumulated.png"), "Final, accumulated"))
    cells.append((folder.appendingPathComponent("final-gathered.png"), "Final, gathered"))
    files += [accRow["png"] as! String, gatRow["png"] as! String]
    let sheet = out.appendingPathComponent("passes.png")
    try stage3dSheet(cells: cells, columns: 3, cellWidth: 720, to: sheet)
    files.append(sheet.path)
    return ["device": renderer.deviceName, "files": files, "shots": [accRow, gatRow],
            "difference": ["mean_abs": stage3dRound(meanAbs), "max_abs": stage3dRound(Double(peak))],
            "depth_mm": [Double(near), Double(far)].map { stage3dRound($0, 1e2) }]
}

func stage3dRunSheet(_ job: [String: Any]) throws -> [String: Any] {
    guard let cells = job["cells"] as? [[String: Any]] else { throw Stage3DJobError(description: "the job has no cells") }
    let png = URL(fileURLWithPath: try stage3dJobString(job, "png"))
    let list = try cells.map { (URL(fileURLWithPath: try stage3dJobString($0, "png")), try stage3dJobString($0, "label")) }
    try stage3dSheet(cells: list.map { (png: $0.0, label: $0.1) }, columns: try stage3dJobInt(job, "columns"),
                     cellWidth: try stage3dJobInt(job, "cell_width"), to: png)
    return ["files": [png.path]]
}

func stage3dRunTimings(_ job: [String: Any]) throws -> [String: Any] {
    guard let sizes = job["sizes"] as? [[NSNumber]], let frames = job["frames"] as? [NSNumber],
          let lensCounts = job["lens_counts"] as? [NSNumber], let tapCounts = job["tap_counts"] as? [NSNumber] else {
        throw Stage3DJobError(description: "the timings job needs sizes, frames, lens_counts and tap_counts")
    }
    let warmup = try stage3dJobInt(job, "warmup"), samples = try stage3dJobInt(job, "samples")
    var rows: [[String: Any]] = []
    var device = ""
    for size in sizes {
        let renderer = try stage3dMakeRenderer(job, width: size[0].intValue, height: size[1].intValue)
        device = renderer.deviceName
        let options = stage3dOptions(job)
        for frameNumber in frames.map(\.intValue) {
            let f = min(frameNumber, renderer.stage.frameCount - 1)
            _ = try renderer.render(frame: f, method: .accumulated, options: options)
            _ = try renderer.render(frame: f, method: .gathered, options: options)
            let camera = renderer.camera(frame: f, fNumber: nil)
            let gain = renderer.stage.card.emission_gain
            var configs: [(String, (MTLCommandBuffer) -> Void)] = []
            for n in lensCounts.map(\.intValue) {
                configs.append(("accumulated-\(n)", { renderer.encodeAccumulate($0, camera: camera, samples: n, gain: gain) }))
            }
            configs.append(("scene", { renderer.encodePinhole($0, method: .gathered, camera: camera, gain: gain) }))
            for k in tapCounts.map(\.intValue) {
                configs.append(("gather-\(k)", {
                    renderer.encodeCoc($0, method: .gathered, camera: camera, gain: gain)
                    renderer.encodeGather($0, camera: camera, frame: f, taps: k)
                }))
            }
            configs.append(("bloom", { renderer.encodeBloom($0, method: .gathered, camera: camera, frame: f,
                                                            threshold: renderer.stage.bloom.threshold) }))
            configs.append(("finish", { renderer.encodeFinish($0, method: .gathered, camera: camera, frame: f,
                                                              strength: renderer.stage.bloom.strength) }))
            for (name, body) in configs {
                for _ in 0..<warmup { try renderer.run(body) }
                var times: [Double] = []
                for _ in 0..<samples { times.append(try renderer.run(body)) }
                times.sort()
                let median = times.count % 2 == 1 ? times[times.count / 2]
                    : (times[times.count / 2 - 1] + times[times.count / 2]) / 2
                rows.append(["size": "\(renderer.width)x\(renderer.height)", "config": name, "frame": f,
                             "median_ms": stage3dRound(median, 1e3), "min_ms": stage3dRound(times.first!, 1e3),
                             "max_ms": stage3dRound(times.last!, 1e3), "samples": samples])
            }
        }
    }
    return ["device": device, "files": [String](), "timings": rows]
}

let stage3dArguments = CommandLine.arguments
guard stage3dArguments.count == 2 else {
    FileHandle.standardError.write("usage: stage3d-spike <job.json>\n".data(using: .utf8)!)
    exit(1)
}
do {
    let data = try Data(contentsOf: URL(fileURLWithPath: stage3dArguments[1]))
    guard let job = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
        throw Stage3DJobError(description: "the job is not a JSON object")
    }
    let mode = try stage3dJobString(job, "mode")
    let result: [String: Any]
    switch mode {
    case "video": result = try stage3dRunVideo(job)
    case "stills": result = try stage3dRunStills(job)
    case "passes": result = try stage3dRunPasses(job)
    case "sheet": result = try stage3dRunSheet(job)
    case "timings": result = try stage3dRunTimings(job)
    default: throw Stage3DJobError(description: "no such mode: \(mode)")
    }
    let line = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
    FileHandle.standardOutput.write(line)
    FileHandle.standardOutput.write("\n".data(using: .utf8)!)
    exit(0)
} catch {
    FileHandle.standardError.write("stage3d-spike: \(error)\n".data(using: .utf8)!)
    exit(1)
}
