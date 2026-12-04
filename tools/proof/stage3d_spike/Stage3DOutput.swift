// The stage-3d look spike's input and output: the picture's load, PNG writes,
// the movie writers (driven synchronously), labelled sheets and SHA-256.

import AVFoundation
import CoreGraphics
import CoreText
import CoreVideo
import CryptoKit
import Foundation
import ImageIO
import Metal
import UniformTypeIdentifiers

enum Stage3DOutputError: Error, CustomStringConvertible {
    case failed(String)
    var description: String {
        switch self {
        case .failed(let why): return why
        }
    }
}

/// A picture decoded by ImageIO, drawn into an 8-bit sRGB BGRA bitmap and
/// uploaded as `bgra8Unorm_srgb` with a full mip chain.
func stage3dLoadPicture(device: MTLDevice, queue: MTLCommandQueue, url: URL) throws -> MTLTexture {
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        throw Stage3DOutputError.failed("ImageIO could not decode \(url.path)")
    }
    let width = image.width, height = image.height
    let rowBytes = width * 4
    var pixels = [UInt8](repeating: 0, count: rowBytes * height)
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    let info = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
    let drawn: Bool = pixels.withUnsafeMutableBytes { raw in
        guard let context = CGContext(data: raw.baseAddress, width: width, height: height,
                                      bitsPerComponent: 8, bytesPerRow: rowBytes, space: space,
                                      bitmapInfo: info) else { return false }
        context.interpolationQuality = .none
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        return true
    }
    guard drawn else { throw Stage3DOutputError.failed("no bitmap context for the picture") }
    let levels = Int(floor(log2(Double(max(width, height))))) + 1
    let descriptor = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .bgra8Unorm_srgb, width: width, height: height, mipmapped: true)
    descriptor.mipmapLevelCount = levels
    descriptor.usage = [.shaderRead]
    descriptor.storageMode = .private
    guard let texture = device.makeTexture(descriptor: descriptor) else {
        throw Stage3DOutputError.failed("no texture for the picture")
    }
    let staging = device.makeBuffer(bytes: pixels, length: pixels.count, options: .storageModeShared)!
    let buffer = queue.makeCommandBuffer()!
    let blit = buffer.makeBlitCommandEncoder()!
    blit.copy(from: staging, sourceOffset: 0, sourceBytesPerRow: rowBytes,
              sourceBytesPerImage: rowBytes * height, sourceSize: MTLSize(width: width, height: height, depth: 1),
              to: texture, destinationSlice: 0, destinationLevel: 0,
              destinationOrigin: MTLOrigin(x: 0, y: 0, z: 0))
    blit.generateMipmaps(for: texture)
    blit.endEncoding()
    buffer.commit()
    buffer.waitUntilCompleted()
    if let error = buffer.error { throw Stage3DOutputError.failed("picture upload: \(error)") }
    return texture
}

/// A texture's level-0 bytes, rows packed tight.
func stage3dReadBytes(device: MTLDevice, queue: MTLCommandQueue, texture: MTLTexture,
                      bytesPerPixel: Int) throws -> [UInt8] {
    let rowBytes = texture.width * bytesPerPixel
    let length = rowBytes * texture.height
    guard let buffer = device.makeBuffer(length: length, options: .storageModeShared) else {
        throw Stage3DOutputError.failed("no read-back buffer")
    }
    let command = queue.makeCommandBuffer()!
    let blit = command.makeBlitCommandEncoder()!
    blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(x: 0, y: 0, z: 0),
              sourceSize: MTLSize(width: texture.width, height: texture.height, depth: 1),
              to: buffer, destinationOffset: 0, destinationBytesPerRow: rowBytes,
              destinationBytesPerImage: length)
    blit.endEncoding()
    command.commit()
    command.waitUntilCompleted()
    if let error = command.error { throw Stage3DOutputError.failed("read-back: \(error)") }
    return [UInt8](UnsafeRawBufferPointer(start: buffer.contents(), count: length))
}

/// An `rgba16Float` texture as floats, four per texel.
func stage3dReadHalf4(device: MTLDevice, queue: MTLCommandQueue, texture: MTLTexture) throws -> [Float] {
    let bytes = try stage3dReadBytes(device: device, queue: queue, texture: texture, bytesPerPixel: 8)
    return bytes.withUnsafeBytes { raw in
        raw.bindMemory(to: Float16.self).map { Float($0) }
    }
}

func stage3dSHA256(_ bytes: [UInt8]) -> String {
    SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
}

/// The mean of Rec. 709 luma over BGRA bytes, as encoded, 0…1.
func stage3dMeanLuma(_ bytes: [UInt8]) -> Double {
    var sum = 0.0
    var i = 0
    while i + 3 < bytes.count {
        sum += 0.0722 * Double(bytes[i]) + 0.7152 * Double(bytes[i + 1]) + 0.2126 * Double(bytes[i + 2])
        i += 4
    }
    return sum / Double(max(1, bytes.count / 4)) / 255
}

func stage3dImage(bgra: [UInt8], width: Int, height: Int) throws -> CGImage {
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    let info = CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
    guard let provider = CGDataProvider(data: Data(bgra) as CFData),
          let image = CGImage(width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 32,
                              bytesPerRow: width * 4, space: space, bitmapInfo: CGBitmapInfo(rawValue: info),
                              provider: provider, decode: nil, shouldInterpolate: false,
                              intent: .defaultIntent) else {
        throw Stage3DOutputError.failed("no image from the frame's bytes")
    }
    return image
}

func stage3dWritePNG(_ image: CGImage, to url: URL) throws {
    try FileManager.default.createDirectory(at: url.deletingLastPathComponent(),
                                            withIntermediateDirectories: true)
    guard let destination = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString,
                                                            1, nil) else {
        throw Stage3DOutputError.failed("cannot write \(url.path)")
    }
    CGImageDestinationAddImage(destination, image, nil)
    guard CGImageDestinationFinalize(destination) else {
        throw Stage3DOutputError.failed("cannot finish \(url.path)")
    }
}

func stage3dWritePNG(bgra: [UInt8], width: Int, height: Int, to url: URL) throws {
    try stage3dWritePNG(try stage3dImage(bgra: bgra, width: width, height: height), to: url)
}

/// HEVC `.mov` from BGRA frames, driven synchronously: an append waits for
/// the input to be ready, and the finish waits on a semaphore.
final class Stage3DMovieWriter {
    let writer: AVAssetWriter
    let input: AVAssetWriterInput
    let adaptor: AVAssetWriterInputPixelBufferAdaptor
    let width: Int, height: Int, fps: Int
    private var frames = 0

    init(url: URL, width: Int, height: Int, fps: Int) throws {
        try? FileManager.default.removeItem(at: url)
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(),
                                                withIntermediateDirectories: true)
        self.width = width
        self.height = height
        self.fps = fps
        writer = try AVAssetWriter(outputURL: url, fileType: .mov)
        let bitRate = Double(width) * Double(height) * Double(fps) * 0.8
        let settings: [String: Any] = [
            AVVideoCodecKey: AVVideoCodecType.hevc,
            AVVideoWidthKey: width,
            AVVideoHeightKey: height,
            AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: Int(bitRate)],
            AVVideoColorPropertiesKey: [
                AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2,
                AVVideoTransferFunctionKey: AVVideoTransferFunction_IEC_sRGB,
                AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2,
            ],
        ]
        input = AVAssetWriterInput(mediaType: .video, outputSettings: settings)
        input.expectsMediaDataInRealTime = false
        adaptor = AVAssetWriterInputPixelBufferAdaptor(
            assetWriterInput: input,
            sourcePixelBufferAttributes: [
                kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
                kCVPixelBufferWidthKey as String: width,
                kCVPixelBufferHeightKey as String: height,
            ])
        guard writer.canAdd(input) else { throw Stage3DOutputError.failed("the writer refuses its input") }
        writer.add(input)
        guard writer.startWriting() else {
            throw Stage3DOutputError.failed("the writer did not start: \(String(describing: writer.error))")
        }
        writer.startSession(atSourceTime: .zero)
    }

    /// One frame; `rows` copies the frame's rows into the buffer's base address.
    func append(_ fill: (UnsafeMutableRawPointer, Int) -> Void) throws {
        guard let pool = adaptor.pixelBufferPool else {
            throw Stage3DOutputError.failed("the writer has no pixel buffer pool: \(String(describing: writer.error))")
        }
        var made: CVPixelBuffer?
        CVPixelBufferPoolCreatePixelBuffer(nil, pool, &made)
        guard let buffer = made else { throw Stage3DOutputError.failed("no pixel buffer") }
        CVPixelBufferLockBaseAddress(buffer, [])
        fill(CVPixelBufferGetBaseAddress(buffer)!, CVPixelBufferGetBytesPerRow(buffer))
        CVPixelBufferUnlockBaseAddress(buffer, [])
        while !input.isReadyForMoreMediaData {
            if writer.status == .failed {
                throw Stage3DOutputError.failed("the writer failed: \(String(describing: writer.error))")
            }
            Thread.sleep(forTimeInterval: 0.002)
        }
        let time = CMTime(value: CMTimeValue(frames), timescale: CMTimeScale(fps))
        guard adaptor.append(buffer, withPresentationTime: time) else {
            throw Stage3DOutputError.failed("append failed: \(String(describing: writer.error))")
        }
        frames += 1
    }

    /// A frame from tight BGRA bytes, placed at column `x` of the movie.
    static func copy(_ bgra: [UInt8], width: Int, height: Int, x: Int,
                     into base: UnsafeMutableRawPointer, rowBytes: Int) {
        bgra.withUnsafeBytes { raw in
            for y in 0..<height {
                memcpy(base + y * rowBytes + x * 4, raw.baseAddress! + y * width * 4, width * 4)
            }
        }
    }

    func finish() throws {
        input.markAsFinished()
        let done = DispatchSemaphore(value: 0)
        writer.finishWriting { done.signal() }
        done.wait()
        if writer.status != .completed {
            throw Stage3DOutputError.failed("the writer did not finish: \(String(describing: writer.error))")
        }
    }
}

/// Cells scaled to `cellWidth`, each with a CoreText label under it, `columns`
/// across, on a dark ground.
func stage3dSheet(cells: [(png: URL, label: String)], columns: Int, cellWidth: Int, to url: URL) throws {
    var images: [CGImage] = []
    for cell in cells {
        guard let source = CGImageSourceCreateWithURL(cell.png as CFURL, nil),
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
            throw Stage3DOutputError.failed("cannot read \(cell.png.path)")
        }
        images.append(image)
    }
    guard let first = images.first else { throw Stage3DOutputError.failed("a sheet needs cells") }
    let cellHeight = Int((Double(cellWidth) * Double(first.height) / Double(first.width)).rounded())
    let gap = 12, labelHeight = 34
    let rows = (images.count + columns - 1) / columns
    let width = gap + columns * (cellWidth + gap)
    let height = gap + rows * (cellHeight + labelHeight + gap)
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    guard let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                  bytesPerRow: 0, space: space,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue
                                      | CGBitmapInfo.byteOrder32Little.rawValue) else {
        throw Stage3DOutputError.failed("no sheet context")
    }
    context.setFillColor(CGColor(srgbRed: 0.06, green: 0.06, blue: 0.06, alpha: 1))
    context.fill(CGRect(x: 0, y: 0, width: width, height: height))
    context.interpolationQuality = .high
    let font = CTFontCreateWithName("Helvetica" as CFString, 18, nil)
    for (i, image) in images.enumerated() {
        let column = i % columns, row = i / columns
        let x = gap + column * (cellWidth + gap)
        let top = gap + row * (cellHeight + labelHeight + gap)
        let y = height - top - cellHeight  // CoreGraphics' origin is bottom-left
        context.draw(image, in: CGRect(x: x, y: y, width: cellWidth, height: cellHeight))
        let attributes: [NSAttributedString.Key: Any] = [
            NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String):
                CGColor(srgbRed: 0.88, green: 0.88, blue: 0.88, alpha: 1),
        ]
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: cells[i].label,
                                                                       attributes: attributes))
        context.textPosition = CGPoint(x: x + 2, y: y - 24)
        CTLineDraw(line, context)
    }
    guard let sheet = context.makeImage() else { throw Stage3DOutputError.failed("no sheet image") }
    try stage3dWritePNG(sheet, to: url)
}
