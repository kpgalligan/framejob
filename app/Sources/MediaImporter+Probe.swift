import CoreMedia
import Foundation
import ImageIO
import UniformTypeIdentifiers

/// The await-free half of `MediaImporter`: the refusal type, the still-image
/// question, the ImageIO probe of a still, and the rate table
/// `rationalFrameRate` rounds a track's float onto. It also holds the
/// probe's synchronous faces (`probe(url:mayAsk:completion:)`,
/// `probeAllowingRewrap`, `probeBlocking`, with `withoutAsking`), which wait through `waitForProbe`. Nothing here touches
/// AVFoundation's loading API — every `await` is in `MediaImporter.swift`,
/// the one file that may (app/CLAUDE.md) — and every member keeps its
/// `MediaImporter.` spelling at every call site, so the cut is invisible from
/// outside: it exists because road map 3's held tail took the base file over
/// the ~600-line cap, and the members that owe nothing to the seam are the
/// ones that could leave. `MediaCacheFiles.swift` is the same shape for the
/// cache half.
extension MediaImporter {

    // MARK: - Errors

    /// Import refusals. Every one is shown in an alert and never crashes;
    /// `unreadable` is also what a relink of a moved file reports.
    enum ImportError: LocalizedError {
        case unreadable(URL)
        case noTracks(URL)
        case timedOut(URL)
        /// The video track's first frame will not decode here (spec §11
        /// #216); the sentence names the codec (`DecoderSupport.refusal`).
        case undecodable(URL, sentence: String)

        var errorDescription: String? {
            switch self {
            case .unreadable(let url):
                return "Could not read \(url.lastPathComponent)."
            case .noTracks(let url):
                return "\(url.lastPathComponent) has no video or audio the app can open."
            case .timedOut(let url):
                return "Timed out reading \(url.lastPathComponent)."
            case .undecodable(_, let sentence):
                return sentence
            }
        }

        /// Whether a user-installed ffmpeg is worth offering (`FFmpegRewrap`).
        ///
        /// `unreadable` is the one that matters: AVFoundation answers a
        /// Matroska or a WebM with `AVFoundationErrorDomain -11828 "Cannot
        /// Open"` on the *container*, before it has looked at the codecs
        /// inside, so a plain H.264 recording in an `.mkv` lands here and is
        /// one stream copy away from importing. `noTracks` is included
        /// because a container AVFoundation half-understands can report a
        /// duration and no tracks; `FFmpegRewrap.plan` refuses a file that
        /// genuinely has no video and no audio, so a truly empty one keeps
        /// this message. `timedOut` is not: a stalled network mount will
        /// stall ffmpeg too, and the second wait is not a kindness. Nor is
        /// `undecodable`: the refusal is final (spec §11 #216).
        var invitesFFmpeg: Bool {
            switch self {
            case .unreadable, .noTracks: return true
            case .timedOut, .undecodable: return false
            }
        }
    }

    // MARK: - Stills

    /// Still-image types ImageIO decodes and AVFoundation would refuse.
    /// Probed with ImageIO and imported as `kind: image` (§7.7).
    static let imageTypes: [UTType] =
        [.png, .jpeg, .heic, .heif, .tiff, .gif, .bmp, .webP, UTType(importedAs: "public.avif")]

    /// Whether `url` is a still picture rather than a movie. Type-based, not
    /// extension-based, so a `.heic` written by a camera and a `.jpeg` with
    /// no extension both land in the same branch.
    static func isImage(_ url: URL) -> Bool {
        guard let type = UTType(filenameExtension: url.pathExtension.lowercased()) else {
            return false
        }
        return imageTypes.contains { type.conforms(to: $0) }
    }

    /// A still's size as it is SHOWN, from ImageIO's `props`: every decode turns
    /// it by its EXIF orientation (`MediaCacheFiles.decodeImage`), and 5 to 8
    /// are the quarter turns (spec §11 #741). `turned` says it is one of those.
    static func stillSize(
        _ props: [CFString: Any]
    ) -> (width: Int, height: Int, turned: Bool)? {
        guard let width = props[kCGImagePropertyPixelWidth] as? Int,
            let height = props[kCGImagePropertyPixelHeight] as? Int, width > 0, height > 0
        else { return nil }
        let turned = (5...8).contains((props[kCGImagePropertyOrientation] as? Int) ?? 1)
        return turned ? (height, width, true) : (width, height, false)
    }

    /// ImageIO's properties of the still at `url`; nil when it cannot read one.
    static func stillProperties(_ url: URL) -> [CFString: Any]? {
        guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
            CGImageSourceGetCount(source) > 0
        else { return nil }
        return CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any]
    }

    /// ImageIO's view of a still: its shown size, and alpha from the file's own
    /// properties. Duration 0 — an `image` clip has no source bound and any
    /// duration (§5.2).
    static func probeImage(_ url: URL) throws -> MediaDescriptor {
        guard let props = stillProperties(url) else { throw ImportError.unreadable(url) }
        guard let size = stillSize(props) else { throw ImportError.unreadable(url) }
        let hasAlpha = (props[kCGImagePropertyHasAlpha] as? Bool) ?? false
        // `hasVideo` is true for a still: it contributes pixels, so
        // `enabled.video` means something on its clips. It still gets NO
        // composition track — the recipe names an image layer `image`, not
        // `track` (§7.2), and the plan never lists it.
        var descriptor = MediaDescriptor(
            path: url.path, bookmark: bookmarkString(for: url), kind: .image, duration: 0,
            width: size.width, height: size.height, fps: .thirty, hasVideo: true,
            hasAudio: false, hasAlpha: hasAlpha)
        // A PQ still's peak, as a PQ video's (spec §11 HD-20 (b)).
        descriptor.color = detectedStillPQ(url)
        return descriptor
    }

    // MARK: - Rates

    /// The rates a container is allowed to round: the integer rates and the
    /// three NTSC /1001 rates (§7.7). Anything else keeps three decimals as
    /// `[round(fps × 1000), 1000]`, which is exact enough to place source
    /// frames and never pretends a 47.3 fps screen recording is 48.
    static let commonRates: [Fps] = [
        Fps(num: 24, den: 1), Fps(num: 24000, den: 1001), Fps(num: 25, den: 1),
        Fps(num: 30, den: 1), Fps(num: 30000, den: 1001), Fps(num: 48, den: 1),
        Fps(num: 50, den: 1), Fps(num: 60, den: 1), Fps(num: 60000, den: 1001),
    ]

    /// Tolerance for that match, in frames per second. 0.01 is wide enough
    /// for a float's error at 60 fps and narrower than the 0.03 gap between
    /// 29.97 and 30 — the pair this must never confuse.
    static let rateTolerance = 0.01

    static func rationalFrameRate(_ nominal: Double) -> Fps {
        guard nominal.isFinite, nominal > 0 else { return .thirty }
        for candidate in commonRates where abs(candidate.double - nominal) <= rateTolerance {
            return candidate
        }
        return Fps(num: Int((nominal * 1000).rounded()), den: 1000)
    }

    // MARK: - The synchronous faces

    /// The longest `waitForProbe` waits for one AVFoundation probe.
    static let probeTimeout: TimeInterval = 30

    /// The queue the completion-handler face probes on. A serial queue, not
    /// the cooperative pool: a conversion (`FFmpegRewrap`) blocks its thread
    /// for as long as ffmpeg runs, which is exactly what a cooperative
    /// thread must never do, and serialising means a batch drop of four
    /// unreadable files asks four questions in order rather than stacking
    /// four alerts. `app/CLAUDE.md` names import as one of the documented
    /// `DispatchQueue` seams.
    private static let importQueue = DispatchQueue(
        label: "com.kgalligan.framejob.import", qos: .userInitiated)

    /// The synchronous face of `probe` for the rest of the app: the result
    /// arrives on the main thread, so the caller can go straight to
    /// `add_media` + `add_clip` without ever writing `await`. `mayAsk` is
    /// the caller's: true for a person's click, false for a tool call's.
    /// `watch` is too: a click door's sees a WebM or Matroska copy start
    /// (spec §11 #228-P), and a tool call passes none.
    static func probe(
        url: URL, mayAsk: Bool, watch: RewrapWatch? = nil,
        completion: @escaping (Result<MediaDescriptor, any Error>) -> Void
    ) {
        importQueue.async {
            let outcome = Result { try probeAllowingRewrap(url, mayAsk: mayAsk, watch: watch) }
            DispatchQueue.main.async { completion(outcome) }
        }
    }

    /// The AVFoundation probe plus spec §11's opt-in ffmpeg step, and the
    /// body of both synchronous faces.
    ///
    /// The two halves are deliberately not nested inside `probe(url:)`.
    /// `waitForProbe` puts a 30-second ceiling (`probeTimeout`) on
    /// AVFoundation, which is right for reading headers and catastrophically
    /// wrong for a transcode; `FFmpegRewrap.assist` therefore runs OUTSIDE
    /// it, under its own bounds (`FFmpegRewrap.longestAssist`), and its
    /// result is probed with a fresh ceiling of its own. `assist` also needs
    /// the main thread for its consent alert, which it can only have because
    /// this function's callers are never the thread being waited on.
    ///
    /// Every one of the four import paths funnels through here — document
    /// open (`ProjectDocument.readMediaFile`), File ▸ Add Media… and Finder
    /// drops (`ProjectDocument.probeNext`), and the agent's `import_media`
    /// (`AgentServer+Media.probe`) — so an MKV opens the same way in all of
    /// them, and `assist` answering `nil` leaves all four with exactly the
    /// failure they report on a machine that has no ffmpeg. The built-in
    /// copy records the file it was made from as the descriptor's
    /// `original` (spec §11 #228-O), on every door alike, and so does an
    /// ffmpeg conversion (#233).
    ///
    /// **Who may be asked is decided by the caller** (spec §11 MC-5), never
    /// read from process-wide state: each place a tool call hands work to the
    /// importer passes `mayAsk: false` (`import_media`, `relink_media`,
    /// `record_screen`) or wraps its open in `withoutAsking` (`open_project`),
    /// and every click path passes `true`, so a person's own import still
    /// asks while a tool call runs.
    ///
    /// **Known cost of the document-open path.** NSDocumentController reads
    /// a person's File ▸ Open or Finder double-click on its concurrent read
    /// queue (`canConcurrentlyReadDocuments`), so the main thread is free
    /// for the built-in copy's progress window, which `watch` feeds and
    /// whose Cancel stops the copy (spec §11 #228-P; `probeForOpening`
    /// passes it there). An agent's `open_project` reads on the lane's
    /// thread inside `withoutAsking` (spec §11 #231), where no watch is
    /// passed: main is free, and the call waits the copy's length with no
    /// window. A read AppKit itself runs ON main passes no watch either, and
    /// there a copy — or an ffmpeg conversion, on any door, which reports no
    /// progress — blocks the window for its length; ffmpeg's consent alert
    /// states the cost first.
    private static func probeAllowingRewrap(
        _ url: URL, mayAsk: Bool, watch: RewrapWatch?
    ) throws -> MediaDescriptor {
        let direct: MediaDescriptor
        do {
            direct = try waitForProbe(url)
        } catch let failure as ImportError where failure.invitesFFmpeg && !isImage(url) {
            // Images are excluded because ImageIO's refusal means the picture
            // is corrupt, not that the container is exotic — and a PNG is not
            // something to hand to a video converter.
            guard ContainerRewrap.isMatroska(url) else {
                return try probeConverted(url, failure: failure, mayAsk: mayAsk)
            }
            // A WebM or Matroska file is copied into a movie with no question
            // (spec §11 #216-R). Only a codec the copy cannot carry goes on
            // to the opt-in ffmpeg step; every other refusal is final.
            do {
                return try probeCopy(try ContainerRewrap.assist(url, watch: watch), of: url)
            } catch let refusal as ContainerRewrapError where refusal.invitesFFmpeg {
                return try probeConverted(url, failure: refusal, mayAsk: mayAsk)
            }
        }
        // An AV1 movie whose `sdtp` calls a sample disposable opens through a copy with that
        // table renamed, or its frames between keyframes never decode (spec §11 #216-S).
        if direct.hasVideo, AV1DisposableCopy.needed(url) {
            return try probeCopy(try AV1DisposableCopy.assist(url), of: url)
        }
        return withCursorBeside(direct, movie: url)  // spec §11 CU-34 (a)
    }

    /// The opt-in ffmpeg step, and its result probed, with `url` recorded as
    /// its `original` (spec §11 #233); `failure` is what is thrown when there
    /// is no conversion or it will not open. `mayAsk` is the caller's (spec
    /// §11 MC-5): a tool call's is false, so it never raises the consent
    /// question.
    ///
    /// There is ONE second attempt (spec §11 #227): when ffmpeg failed, a
    /// VP9 copy failed its frame check, or the file will not open, the step
    /// is asked again to re-encode a VP9 stream it had copied, with the
    /// first attempt's plan. A source whose plan copied no VP9 gets no
    /// second call, and then the first attempt's error is the one thrown. A
    /// timeout is not tried again.
    private static func probeConverted(
        _ url: URL, failure: any Error, mayAsk: Bool
    ) throws -> MediaDescriptor {
        var remembered = failure
        var converted: URL?
        var failed = false
        var planned: FFmpegRewrap.Plan?
        do {
            converted = try FFmpegRewrap.assist(url, mayAsk: mayAsk, planned: &planned)
        } catch let refusal as FFmpegRewrap.RewrapError {
            guard case .failed = refusal else { throw refusal }
            (remembered, failed) = (refusal, true)
        }
        if let converted {
            if let descriptor = probeConversion(converted, of: url) { return descriptor }
        } else if !failed {
            throw failure
        }
        if let planned, !planned.copiesVP9 { throw remembered }
        guard
            let again = try FFmpegRewrap.assist(
                url, mayAsk: mayAsk, planned: &planned, reencodingVP9: true)
        else { throw remembered }
        guard let descriptor = probeConversion(again, of: url) else { throw failure }
        return descriptor
    }

    /// A conversion of `url` probed, with `url` as its `original`; nil, and
    /// the file thrown away, when AVFoundation still will not open it. The
    /// conversion is cached by name, so leaving it there would hand the same
    /// broken result back for ever; throwing it away makes the next attempt
    /// a real attempt. Only the file that was probed is thrown away: one
    /// another import has since put at the name is left (spec §11 #227). The
    /// error its caller reports is the ORIGINAL one, because the file the
    /// user chose is the one they are being told about.
    private static func probeConversion(_ rewrapped: URL, of url: URL) -> MediaDescriptor? {
        let probed = FFmpegRewrap.fileNumber(of: rewrapped)
        guard var descriptor = try? waitForProbe(rewrapped) else {
            FFmpegRewrap.discard(rewrapped, ifStill: probed)
            return nil
        }
        descriptor.original = MediaOriginal(of: url)
        return descriptor
    }

    /// The built-in copy of `source` probed, with `source` recorded as its
    /// `original` (spec §11 #228-O). A copy the one-frame decode
    /// refuses is thrown away and refused in the source's name (#216's
    /// backstop); any other failure throws the copy away too, so the next
    /// import copies again rather than reuse a movie that will not open.
    private static func probeCopy(_ copy: URL, of source: URL) throws -> MediaDescriptor {
        do {
            var descriptor = try waitForProbe(copy)
            descriptor.original = MediaOriginal(of: source)
            return descriptor
        } catch ImportError.undecodable(_, let sentence) {
            FFmpegRewrap.discard(copy)
            let copyName = copy.lastPathComponent
            let named = sentence.hasPrefix(copyName)
                ? source.lastPathComponent + sentence.dropFirst(copyName.count) : sentence
            throw ImportError.undecodable(source, sentence: named)
        } catch {
            FFmpegRewrap.discard(copy)
            throw ContainerRewrapError.failed(source, reason: "the copied movie could not be read")
        }
    }

    /// The built-in copy of `source`, probed: the open-time re-copy of a
    /// copy that is gone (`ProjectDocument.recopyingMissingCopies`, spec §11
    /// #228-O). Never ffmpeg and never a question; `watch` as `assist`'s. A
    /// source that is not a WebM or Matroska file is #216-S's AV1 copy,
    /// which reports to no watch.
    static func probeBuiltInCopy(of source: URL, watch: RewrapWatch?) throws -> MediaDescriptor {
        let copy = ContainerRewrap.isMatroska(source)
            ? try ContainerRewrap.assist(source, watch: watch) : try AV1DisposableCopy.assist(source)
        return try probeCopy(copy, of: source)
    }

    /// The BLOCKING face of `probe`, for `ProjectDocument.read(from:ofType:)`.
    ///
    /// That method is synchronous by contract and CAN run on the main thread
    /// — NSDocumentController's open path does not always take the concurrent
    /// read queue (an agent's `open_project` reads on the lane's thread,
    /// spec §11 #231). So this must never wait on the main actor. The obvious
    /// spelling (a completion delivered through `MainActor.run`, joined with
    /// a `DispatchGroup`) deadlocks exactly there: the waiter is holding the
    /// one thread the completion needs, and the open dies on the timeout
    /// instead of the file. Here the work runs on the cooperative pool and
    /// the result comes back through a plain semaphore, so the waiting thread
    /// is never the thread being waited on. It may ask, and pass `watch`,
    /// unless this thread is inside `withoutAsking`.
    static func probeBlocking(url: URL, watch: RewrapWatch? = nil) throws -> MediaDescriptor {
        let quiet = isWithoutAsking
        return try probeAllowingRewrap(url, mayAsk: !quiet, watch: quiet ? nil : watch)
    }

    /// Whether this thread is inside `withoutAsking`.
    static var isWithoutAsking: Bool {
        Thread.current.threadDictionary[withoutAskingKey] as? Bool ?? false
    }

    private static let withoutAskingKey = "com.kgalligan.framejob.import.withoutAsking"

    /// Runs `body` with `probeBlocking` on THIS thread never asking and
    /// never passing a watch — the scope a tool call's synchronous document
    /// open runs in, on the lane's thread (spec §11 MC-5, #231); the re-copy
    /// on open reads it too (`isWithoutAsking`). The prior value is put back
    /// on every exit.
    static func withoutAsking<T>(_ body: () throws -> T) rethrows -> T {
        let dictionary = Thread.current.threadDictionary
        let prior = dictionary[withoutAskingKey]
        dictionary[withoutAskingKey] = true
        defer { dictionary[withoutAskingKey] = prior }
        return try body()
    }

    /// Carries one probe's outcome across the semaphore in `waitForProbe`.
    /// Unchecked because the join is the synchronisation: the detached task
    /// writes it, signals, and never touches it again; the waiter reads it
    /// only after the wait returns.
    final class ProbeBox: @unchecked Sendable {
        var outcome: Result<MediaDescriptor, any Error>?
    }

    /// Whether the codec carries alpha. The format description's own flag
    /// first (ProRes 4444 and animation-with-alpha set it); the codec type is
    /// the fallback for files whose writer omitted the extension.
    static func hasAlphaChannel(_ descriptions: [CMFormatDescription]) -> Bool {
        for description in descriptions {
            if let flag = CMFormatDescriptionGetExtension(
                description, extensionKey: kCMFormatDescriptionExtension_ContainsAlphaChannel)
                as? Bool, flag {
                return true
            }
            switch CMFormatDescriptionGetMediaSubType(description) {
            // 'ap4h' ProRes 4444, 'ap4x' ProRes 4444 XQ, 'rle ' animation.
            case 0x6170_3468, 0x6170_3478, 0x726C_6520:
                return true
            default:
                continue
            }
        }
        return false
    }
}
