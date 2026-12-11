import AVFoundation
import CoreVideo
import ImageIO

/// Whether a frame shows a still deeper than 8 bits a component, and how such
/// a frame is read (issue batch B97, spec §11 PR-9): the question `Exporter`
/// asks through `DeepVideoFrame.reads` when its caller's format keeps depth
/// (`render_frame` and File ▸ Save Frame… as PNG or HEIC), and the reader it
/// then reads the frame through instead of `AVAssetImageGenerator`, whose
/// image is 16-bit only when the lowest track that has video is deep (PR-14).
/// `read` also reads a frame showing a deep VP9 track (issue batch B103,
/// PR-12), one the generator answers 8-bit while it shows a deep source
/// (PR-14), and one whose recipe draws a graphic (#566, PR-20).
/// GIF and APNG never ask: ImageIO writes both at 8 bits a component.
///
/// It asks the RECIPE, not the project: a deep still elsewhere on the
/// timeline, or one Show Selection leaves out (`options`), is not on the
/// frame, and a frame that does not show one goes through the generator
/// exactly as before (PR-4's guarantee). Nests need nothing here — the core
/// flattens them into the recipe's one layer list (`core/src/recipe.rs`). A
/// still the recipe draws counts whatever its opacity, crop or cover.
///
/// Every caller is off the main thread already: `shows` reads each still's
/// file header, and `read` blocks on the compositor.
enum DeepStillFrame {

    /// True when the recipe at `max(0, t)` (with `options`) has an `image`
    /// layer whose file `isDeep`.
    static func shows(
        _ project: ReelProject, urls: [UInt32: URL], at t: Ticks, options: RecipeOptions
    ) -> Bool {
        guard let recipe = project.recipe(at: max(0, t), options: options) else { return false }
        for layer in recipe.layers {
            guard case .image(let media) = layer.source, let url = urls[media] else { continue }
            if isDeep(url) { return true }
        }
        return false
    }

    /// The header twin of PR-6's draw test (`LayerRenderers.renderImage`'s
    /// `image.bitsPerComponent > 8`): the depth ImageIO reports for the file's
    /// first image, `kCGImagePropertyDepth`, above 8. An unreadable file is
    /// not deep — it draws a slate, not a still.
    static func isDeep(_ url: URL) -> Bool {
        guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
            let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil)
                as? [CFString: Any],
            let depth = (properties[kCGImagePropertyDepth] as? NSNumber)?.intValue
        else { return false }
        return depth > 8
    }

    /// The frame at max(0, t) of `built`, read through AVAssetReaderVideoCompositionOutput
    /// at Compositor.outputPixelFormat; 16 bits a component, half float. `.noFrame` when no
    /// sample, or when `maxWidth` asks for a size it cannot redraw at (never an unscaled frame);
    /// `.timedOut` when no sample arrived for `limit` seconds (spec §11 #685).
    ///
    /// Export's reader (`ExportWriter.addVideo`'s two settings) over `[start ?? t, t + one
    /// frame)`: `start` is `FrameSeek.start`'s, for a frame that shows a leading picture, and
    /// the samples before `t` are passed over. The read runs on a thread of its own
    /// (`com.kgalligan.framejob.frame-read`) that owns the reader: it takes samples until one
    /// presents at `t` or later, and `cancelReading` runs there, on the thread that called
    /// `copyNextSampleBuffer`, after it returned (G-17). The caller waits `limit` seconds for
    /// each sample; past it the read is abandoned to its thread, which cancels its own reader if
    /// its read ever returns — the caller never does. The caller's `RecipeSource` key is still
    /// registered while it waits. The image owns a copy of the
    /// rows. Its space is `FrameWriter.frameSpace`, the BT.709 label every
    /// rendered frame's file carries (spec §11 PR-11) — `FrameWriter.hlgSpace`
    /// for an HLG project's composition (spec §11 HD-13 (i)) — its pixels the
    /// buffer's.
    static func read(
        _ built: BuiltComposition, at t: Ticks, from start: CMTime? = nil, maxWidth: Int?,
        limit: TimeInterval = FrameSeek.limit
    ) -> FrameRead {
        guard let reader = try? AVAssetReader(asset: built.composition) else { return .noFrame }
        let wanted = CompositionBuilder.time(max(0, t))
        let asked = CMTimeRange(
            start: CompositionBuilder.time(max(0, t)),
            duration: built.videoConfiguration.frameDuration)
        reader.timeRange = start.map { CMTimeRange(start: $0, end: asked.end) } ?? asked
        let output = AVAssetReaderVideoCompositionOutput(
            videoTracks: built.composition.tracks(withMediaType: .video),
            videoSettings: [
                kCVPixelBufferPixelFormatTypeKey as String: Int(Compositor.outputPixelFormat),
                kCVPixelBufferMetalCompatibilityKey as String: true,
            ])
        output.videoComposition = built.videoComposition
        guard reader.canAdd(output) else { return .noFrame }
        reader.add(output)
        guard reader.startReading() else { return .noFrame }
        let handoff = FrameReadHandoff()
        let thread = Thread {
            var found: CMSampleBuffer?
            while let sample = output.copyNextSampleBuffer() {
                let presented = CMSampleBufferGetPresentationTimeStamp(sample)
                handoff.condition.lock()
                handoff.samples += 1
                let abandoned = handoff.abandoned
                handoff.condition.signal()
                handoff.condition.unlock()
                if abandoned { break }
                if presented >= wanted {
                    found = sample
                    break
                }
            }
            reader.cancelReading()
            handoff.condition.lock()
            handoff.result = found
            handoff.finished = true
            handoff.condition.signal()
            handoff.condition.unlock()
        }
        thread.name = "com.kgalligan.framejob.frame-read"
        thread.start()
        guard let sample = handoff.wait(limit: limit) else {
            return handoff.timedOut ? .timedOut : .noFrame
        }
        guard let buffer = CMSampleBufferGetImageBuffer(sample) else { return .noFrame }
        let hlg =
            built.videoConfiguration.colorTransferFunction == AVVideoTransferFunction_ITU_R_2100_HLG
        let space = hlg ? FrameWriter.hlgSpace : FrameWriter.frameSpace
        guard let image = image(of: buffer, space: space) else { return .noFrame }
        guard let maxWidth = maxWidth, maxWidth > 0 else { return .image(image) }
        let size = Exporter.scaledSize(built.videoComposition.renderSize, to: maxWidth)
        let width = max(1, Int(size.width)), height = max(1, Int(size.height))
        if width == image.width && height == image.height { return .image(image) }
        guard let space = image.colorSpace,
            let context = CGContext(
                data: nil, width: width, height: height, bitsPerComponent: 16, bytesPerRow: 0,
                space: space, bitmapInfo: LayerRenderers.halfFloatBitmapInfo)
        else { return .noFrame }
        context.interpolationQuality = .high
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        return context.makeImage().map { .image($0) } ?? .noFrame
    }

    /// A CGImage owning a copy of `buffer`'s rows.
    private static func image(of buffer: CVImageBuffer, space: CGColorSpace) -> CGImage? {
        CVPixelBufferLockBaseAddress(buffer, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
        guard let base = CVPixelBufferGetBaseAddress(buffer) else { return nil }
        let width = CVPixelBufferGetWidth(buffer), height = CVPixelBufferGetHeight(buffer)
        let rowBytes = CVPixelBufferGetBytesPerRow(buffer)
        guard let provider = CGDataProvider(data: Data(bytes: base, count: rowBytes * height) as CFData)
        else { return nil }
        return CGImage(
            width: width, height: height, bitsPerComponent: 16, bitsPerPixel: 64,
            bytesPerRow: rowBytes, space: space,
            bitmapInfo: CGBitmapInfo(rawValue: LayerRenderers.halfFloatBitmapInfo),
            provider: provider, decode: nil, shouldInterpolate: true, intent: .defaultIntent)
    }
}

/// What `DeepStillFrame.read` answers: the image, no frame (every failure it had before #685),
/// or no sample for its limit (spec §11 #685), which `render_frame` and Save Frame refuse in a
/// sentence of their own.
enum FrameRead {
    case image(CGImage)
    case noFrame
    case timedOut
}

/// The frame-read thread's state and its waiter's (spec §11 #685), under one `NSCondition`:
/// the thread counts each sample and signals; the waiter gives each sample `limit` seconds.
private final class FrameReadHandoff {
    let condition = NSCondition()
    var samples = 0
    var result: CMSampleBuffer?
    var finished = false
    /// Set by the waiter when it gave up: the thread then stops at its next sample.
    var abandoned = false
    /// True once `wait` gave up, read only by the waiter.
    private(set) var timedOut = false

    /// The sample the thread found; nil when it found none, or when no sample came for
    /// `limit` seconds (`timedOut`).
    func wait(limit: TimeInterval) -> CMSampleBuffer? {
        condition.lock()
        defer { condition.unlock() }
        var seen = samples
        var deadline = Date(timeIntervalSinceNow: limit)
        while !finished {
            if samples != seen {
                seen = samples
                deadline = Date(timeIntervalSinceNow: limit)
                continue
            }
            if !condition.wait(until: deadline), samples == seen, !finished {
                abandoned = true
                timedOut = true
                return nil
            }
        }
        return result
    }
}
