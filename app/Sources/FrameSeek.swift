import AVFoundation
import CoreMedia

/// Where a one-frame read starts when the frame shows a LEADING picture (#685, spec §11 #685):
/// the question `Exporter.renderFrameReported` asks after the build, for `render_frame`, File ▸
/// Save Frame…, a GIF's or an APNG's frames, the eyedropper, the qualifier pick and the look
/// thumbnails alike.
///
/// An open-GOP file (libx265's default, and any ffmpeg remux of one) lists each CRA as a full
/// sync sample with no `sdtp` leading flag, and follows it in decode order by pictures that
/// present BEFORE it. An exact read of one of those starts decoding at that CRA, the decoder
/// drops the pictures that need the GOP before it, and no source frame arrives: the generator
/// composes the black canvas, and the reader waits forever. A read that starts on any other
/// frame is already right — AVFoundation finds the file's earlier sync itself, wherever the
/// clip's in point is — so the read is started there: on the nearest earlier composition frame
/// that shows no leading picture, inside the segment (not at the sync, so a clip trimmed
/// mid-GOP is reached), and the frames before the one asked for go undrawn
/// (`RecipeSource.setDrawsFrom`, `Compositor.serve`).
///
/// A sample cursor's times are the MEDIA's, not the track's (`MediaImporter.lastFrameTime`
/// says the same): a composition time is mapped through its segment to the source track, then
/// through the asset track's own edit to the media. Every caller is off the main thread: this
/// opens each shown file's asset and reads its sample table synchronously.
enum FrameSeek {
    /// Seconds with no sample before a one-frame read is given up (`DeepStillFrame.read`).
    static let readLimit: TimeInterval = 120
    /// Samples walked back: in decode order to the sync a sample leads, in presentation order
    /// to the frame a read starts at.
    static let reorderWindow = 128
    /// Moves of the start (another track leading there) before answering nil.
    static let startRounds = 8
    /// `-RCDevFrameReadFault <s>`: `start` answers nil and `limit` is s, so a proof can see the
    /// bound stop a read that never returns. Read only under `FRAMEJOB_DEV_TOOLS`.
    static let devFaultKey = "RCDevFrameReadFault"

    /// The dev default's seconds; nil without it, and always in Distribution.
    private static let devFaultSeconds: TimeInterval? = {
        #if FRAMEJOB_DEV_TOOLS
        let seconds = UserDefaults.standard.double(forKey: devFaultKey)
        return seconds > 0 ? seconds : nil
        #else
        return nil
        #endif
    }()

    /// `readLimit`; under the dev default, its seconds.
    static var limit: TimeInterval { devFaultSeconds ?? readLimit }

    /// What one video track says about a read at a composition time.
    private enum Lead {
        /// It shows no leading picture there (or cannot say: no file, no cursor, an edit at
        /// another rate).
        case clean
        /// It shows a leading picture with no earlier clean frame inside its segment.
        case unreachable
        /// It shows a leading picture; its read starts at this composition time.
        case from(CMTime)
    }

    /// nil: read at t as before. Else the composition time the read starts at: t − k frames,
    /// k ≥ 1, the earliest any leading track asks for, moved again while another track shows a
    /// leading picture there, at most `startRounds` times.
    static func start(_ built: BuiltComposition, at t: Ticks) -> CMTime? {
        guard devFaultSeconds == nil else { return nil }
        let frame = built.videoConfiguration.frameDuration
        guard frame.isNumeric, frame > .zero else { return nil }
        let tracks = built.composition.tracks(withMediaType: .video)
        guard case .from(var answer) = earliest(
            tracks, at: CompositionBuilder.time(max(0, t)), frame: frame)
        else { return nil }
        for _ in 0..<startRounds {
            switch earliest(tracks, at: answer, frame: frame) {
            case .clean: return answer
            case .unreachable: return nil
            case .from(let moved): answer = moved
            }
        }
        return nil
    }

    /// Every track's answer at `time` as one: `.clean` when none shows a leading picture,
    /// `.unreachable` when one cannot be reached, else the earliest start they ask for.
    private static func earliest(
        _ tracks: [AVCompositionTrack], at time: CMTime, frame: CMTime
    ) -> Lead {
        var found: CMTime?
        for track in tracks {
            switch lead(of: track, at: time, frame: frame) {
            case .clean: continue
            case .unreachable: return .unreachable
            case .from(let start): found = found.map { CMTimeMinimum($0, start) } ?? start
            }
        }
        return found.map { .from($0) } ?? .clean
    }

    /// `track`'s answer at composition `time`: its segment there, mapped to the media.
    private static func lead(of track: AVCompositionTrack, at time: CMTime, frame: CMTime) -> Lead {
        guard let segment = track.segment(forTrackTime: time), !segment.isEmpty,
            segment.timeMapping.target.containsTime(time), let url = segment.sourceURL,
            let source = CompositionBuilder.firstTrack(of: AVURLAsset(url: url), mediaType: .video)
        else { return .clean }
        let mapping = segment.timeMapping
        guard mapping.target.duration > .zero, mapping.source.duration > .zero else { return .clean }
        let ratio = mapping.target.duration.seconds / mapping.source.duration.seconds
        let offset = time - mapping.target.start
        let sourceTime = mapping.source.duration == mapping.target.duration
            ? mapping.source.start + offset
            : mapping.source.start + CMTimeMultiplyByFloat64(offset, multiplier: 1 / ratio)
        guard let media = mediaTime(of: source, at: sourceTime),
            let found = leadIn(of: source, atMedia: media)
        else { return .clean }
        guard let clean = found.clean else { return .unreachable }
        let frames = (found.shown - clean).seconds * ratio / frame.seconds
        let k = max(1, Int((frames - 1e-6).rounded(.up)))
        let start = time - CMTimeMultiply(frame, multiplier: Int32(clamping: k))
        guard start >= mapping.target.start, start >= .zero else { return .unreachable }
        return .from(start)
    }

    /// Source-track `time` through the asset track's own edit to its media: nil for no edit
    /// there, an empty one, or a mapping at any rate but 1.
    private static func mediaTime(of track: AVAssetTrack, at time: CMTime) -> CMTime? {
        guard let segments = CompositionBuilder.keyed(track, "segments") as? [AVAssetTrackSegment],
            let edit = segments.first(where: {
                !$0.isEmpty && $0.timeMapping.target.containsTime(time)
            })
        else { return nil }
        let mapping = edit.timeMapping
        guard mapping.source.duration == mapping.target.duration else { return nil }
        return mapping.source.start + (time - mapping.target.start)
    }

    /// nil: the sample shown at `time` (MEDIA time) is not a leading picture, or the track gives
    /// no cursor. Else its PTS, and in `clean` the PTS of the nearest sample presenting before it
    /// that is not a leading picture (nil: none within `reorderWindow` samples, or the media
    /// begins on leading pictures).
    static func leadIn(of track: AVAssetTrack, atMedia time: CMTime) -> (shown: CMTime, clean: CMTime?)? {
        guard CompositionBuilder.keyed(track, "canProvideSampleCursors") as? Bool == true,
            let cursor = track.makeSampleCursor(presentationTimeStamp: time),
            cursor.presentationTimeStamp.isNumeric, isLeading(cursor)
        else { return nil }
        let shown = cursor.presentationTimeStamp
        guard let walker = cursor.copy() as? AVSampleCursor else { return (shown, nil) }
        for _ in 0..<reorderWindow {
            guard walker.stepInPresentationOrder(byCount: -1) == -1 else { return (shown, nil) }
            if !isLeading(walker) { return (shown, walker.presentationTimeStamp) }
        }
        return (shown, nil)
    }

    /// The leading test for one sample: step back from it in decode order, itself first, at
    /// most `reorderWindow` samples, to the first full sync sample; leading when that sync
    /// presents later than the sample does. No sync found: not leading.
    private static func isLeading(_ cursor: AVSampleCursor) -> Bool {
        guard let probe = cursor.copy() as? AVSampleCursor else { return false }
        let presented = cursor.presentationTimeStamp
        for _ in 0..<reorderWindow {
            if probe.currentSampleSyncInfo.sampleIsFullSync.boolValue {
                return probe.presentationTimeStamp > presented
            }
            guard probe.stepInDecodeOrder(byCount: -1) == -1 else { return false }
        }
        return false
    }
}
