// Road map "creator-jobs" CO-S1 on S-KEY1 (#439): one candidate's masks of a whole movie,
// read as the app reads it. Built with every `app/Sources` file but `main.swift`
// (`skey1_spike.py`, through `swift_build.build`), so the frames come from CJ-23's own reader
// (`AnalysisFrames.read`: upright, at a long side) and Standard's request is
// `AnalysisMasks.makeRequest`. That is what makes rule (e), the read size, and rule (f), the
// rotated file, statements about the app and not about a second reader.
//
//   mask_frames <movie> <candidate> <source|1920> <cpu|gpu|neural_engine> <out>
//
// Candidates: `person-balanced`, `person-accurate`, `instance-scaled`, a fresh request per
// frame. Writes every frame's mask to `out`, 8-bit, row-packed, in order; the last stdout line
// is `ANSWER ` and JSON {frames, mask_w, mask_h, read_w, read_h, device, revision, empty}
// (`empty`: the frames Vision answered no observation for, an all-zero mask).
import AVFoundation
import CoreVideo
import Foundation
import Vision

func die(_ message: String) -> Never {
    FileHandle.standardError.write(Data("mask_frames: \(message)\n".utf8))
    exit(1)
}

/// A one-component buffer as row-packed bytes; floats as round(v × 255).
func bytes(of buffer: CVPixelBuffer) -> ([UInt8], Int, Int) {
    CVPixelBufferLockBaseAddress(buffer, .readOnly)
    defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
    let w = CVPixelBufferGetWidth(buffer), h = CVPixelBufferGetHeight(buffer)
    let stride = CVPixelBufferGetBytesPerRow(buffer)
    guard let base = CVPixelBufferGetBaseAddress(buffer) else { die("a mask with no bytes") }
    var out = [UInt8](repeating: 0, count: w * h)
    switch CVPixelBufferGetPixelFormatType(buffer) {
    case kCVPixelFormatType_OneComponent8:
        out.withUnsafeMutableBytes { to in
            for y in 0..<h { memcpy(to.baseAddress! + y * w, base + y * stride, w) }
        }
    case kCVPixelFormatType_OneComponent32Float:
        for y in 0..<h {
            let row = (base + y * stride).assumingMemoryBound(to: Float32.self)
            for x in 0..<w { out[y * w + x] = UInt8(max(0, min(255, (row[x] * 255).rounded()))) }
        }
    default:
        die("an unhandled mask format \(CVPixelBufferGetPixelFormatType(buffer))")
    }
    return (out, w, h)
}

let arguments = CommandLine.arguments
guard arguments.count == 6, let device = AnalysisVision.Device(rawValue: arguments[4]) else {
    die("<movie> <candidate> <source|1920> <cpu|gpu|neural_engine> <out>")
}
let movie = URL(fileURLWithPath: arguments[1])
let candidate = arguments[2]
guard let descriptor = try? MediaImporter.probeBlocking(url: movie),
    let blank = ReelProject.new(width: 1920, height: 1080, fps: Fps(num: 30, den: 1)),
    let project = (try? blank.applying(.addMedia(descriptor: descriptor)))?.project,
    let media = project.snapshot.media.last
else { die("\(movie.lastPathComponent) did not import") }

let grid = AnalysisGrid(media: media)
let long = max(media.width, media.height)
let longSide = arguments[3] == "source" ? long : min(long, 1920)
let read = AnalysisFrames.size(of: media, longSide: longSide)
FileManager.default.createFile(atPath: arguments[5], contents: nil)
guard let out = FileHandle(forWritingAtPath: arguments[5]) else { die("cannot write \(arguments[5])") }

var size: (Int, Int)?
var frames = 0, empty = 0, revision = 0, named = ""

/// A copy of a BGRA buffer on an IOSurface.
func surfaced(_ from: CVPixelBuffer) -> CVPixelBuffer {
    let w = CVPixelBufferGetWidth(from), h = CVPixelBufferGetHeight(from)
    var made: CVPixelBuffer?
    CVPixelBufferCreate(
        nil, w, h, kCVPixelFormatType_32BGRA,
        [kCVPixelBufferIOSurfacePropertiesKey as String: [:] as [String: Any]] as CFDictionary,
        &made)
    guard let made else { die("no surface") }
    CVPixelBufferLockBaseAddress(from, .readOnly)
    CVPixelBufferLockBaseAddress(made, [])
    defer {
        CVPixelBufferUnlockBaseAddress(made, [])
        CVPixelBufferUnlockBaseAddress(from, .readOnly)
    }
    let (a, b) = (CVPixelBufferGetBytesPerRow(from), CVPixelBufferGetBytesPerRow(made))
    guard let source = CVPixelBufferGetBaseAddress(from),
        let target = CVPixelBufferGetBaseAddress(made)
    else { die("no bytes") }
    for y in 0..<h { memcpy(target + y * b, source + y * a, w * 4) }
    return made
}

func masks(_ picture: AnalysisPicture) throws -> [UInt8] {
    var wrapped: CVPixelBuffer?
    guard CVPixelBufferCreateWithBytes(
        kCFAllocatorDefault, picture.width, picture.height, kCVPixelFormatType_32BGRA,
        UnsafeMutableRawPointer(mutating: picture.bytes), picture.bytesPerRow, nil, nil, nil,
        &wrapped) == kCVReturnSuccess, let wrapped
    else { die("a frame could not be wrapped") }
    // The instance mask's scaling refuses a buffer with no IOSurface on the GPU; the others
    // are handed the wrapped bytes, as the app hands them.
    let given = candidate == "instance-scaled" ? surfaced(wrapped) : wrapped
    let handler = VNImageRequestHandler(cvPixelBuffer: given, options: [:])
    var buffer: CVPixelBuffer?
    if candidate == "instance-scaled" {
        let request = VNGeneratePersonInstanceMaskRequest()
        named = AnalysisVision.pin(request, to: device)
        revision = request.revision
        try handler.perform([request])
        if let found = request.results?.first {
            buffer = try found.generateScaledMaskForImage(
                forInstances: found.allInstances, from: handler)
        }
        size = size ?? (picture.width, picture.height)
    } else {
        let request = AnalysisMasks.makeRequest()
        if candidate == "person-accurate" { request.qualityLevel = .accurate }
        named = AnalysisVision.pin(request, to: device)
        revision = request.revision
        try handler.perform([request])
        buffer = request.results?.first?.pixelBuffer
    }
    guard let buffer else {
        empty += 1
        guard let size else { die("no mask before any other") }
        return [UInt8](repeating: 0, count: size.0 * size.1)
    }
    let (made, w, h) = bytes(of: buffer)
    if let size, size != (w, h) { die("a \(w) × \(h) mask after \(size)") }
    size = (w, h)
    return made
}

guard ["person-balanced", "person-accurate", "instance-scaled"].contains(candidate) else {
    die("no candidate \(candidate)")
}
do {
    _ = try AnalysisFrames.read(
        range: 0...grid.lastIndex, grid: grid,
        source: AnalysisFrames.Source(media: media, url: movie, input: nil), longSide: longSide,
        cancelled: { false }
    ) { k, _, picture in
        guard k == frames else { die("frame \(k) where \(frames) was due") }
        try autoreleasepool {
            try picture.picture { out.write(Data(try masks($0))) }
        }
        frames += 1
    }
} catch { die("frame \(frames): \(error.localizedDescription)") }
try? out.close()
let answer: [String: Any] = [
    "frames": frames, "mask_w": size?.0 ?? 0, "mask_h": size?.1 ?? 0, "read_w": read.width,
    "read_h": read.height, "device": named, "revision": revision, "empty": empty,
]
let data = try! JSONSerialization.data(withJSONObject: answer, options: [.sortedKeys])
print("ANSWER " + String(decoding: data, as: UTF8.self))
exit(0)
