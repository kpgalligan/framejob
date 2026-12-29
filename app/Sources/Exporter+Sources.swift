import Foundation

/// The files an export plays in its range, each of which was there when it was asked for, and the
/// refusal when one has gone since (spec §11 #726 (d)). A file that was missing then has no entry
/// in `urls`, or is a pending reverse, and draws its slate.
///
/// Without it a file that has gone is a stretch of empty time: no picture, no sound, no slate and
/// a job that reads "Exported".
struct ExportSources: Equatable {
    /// A file and what to call it.
    struct File: Equatable {
        let url: URL
        let name: String
    }

    /// Opened when the composition is built, and kept open from there — unless `rebuilds`.
    let opened: [File]
    /// Whether the write builds a composition again as it goes: an image sequence does for every
    /// frame and stems for every stem, so what is `opened` is opened again too.
    let rebuilds: Bool
    /// Opened as the frames that show them are drawn: pictures and LUTs.
    let drawn: [File]
    /// The folder a cut-out clip's masks are looked up in as it is drawn, nil with no such clip.
    /// It may not exist yet when the export starts: the masks are made into it.
    let masks: File?

    init(
        plan: CompositionPlan, snapshot: ProjectSnapshot, urls: [UInt32: URL],
        reverse: ReverseResolution, dsp: AudioDSPParameters, settings: ExportSettings
    ) {
        let range = settings.start..<(settings.start + max(settings.duration, 0))
        func file(_ media: UInt32) -> File? {
            urls[media].map { File(url: $0, name: "“\(snapshot.media(media)?.name ?? $0.lastPathComponent)”") }
        }
        var opened: [File] = []
        var drawn: [File] = []
        func add(_ file: File?, to files: inout [File]) {
            if let file, !files.contains(file) { files.append(file) }
        }

        func add(_ segment: PlanSegment, alsoItsOwn: Bool) {
            let own = file(segment.media)
            guard let copy = reverse.ready[segment.clip] else { return add(own, to: &opened) }
            let name = own?.name ?? "clip \(segment.clip)"
            add(File(url: copy, name: "The reversed copy of \(name)"), to: &opened)
            if alsoItsOwn { add(own, to: &opened) }
        }
        rebuilds = settings.isImageSequence || !settings.stems.isEmpty
        var shown: Set<UInt32> = []
        for segment in settings.isAudioOnly ? [] : plan.videoTracks.flatMap(\.segments)
        where Self.plays(segment, in: range) && !reverse.pending.contains(segment.clip) {
            shown.insert(segment.media)
            // A reversed copy carries no rotation and no range label: both are read off the
            // media's own file (`CompositionBuilder.orientationCodes`, `fullRangeMedia`).
            add(segment, alsoItsOwn: true)
        }
        for track in settings.isImageSequence ? [] : plan.audioTracks {
            for segment in track.segments
            where Self.plays(segment, in: range) && !reverse.pending.contains(segment.clip)
                && Self.isHeard(segment, on: track, in: range) {
                // Its renders are named by the media's own file.
                add(segment, alsoItsOwn: segment.ramp != nil
                    || dsp.wantsIsolation(segment.clip) || dsp.voice(for: segment.clip) != nil)
            }
        }

        // What the plan does not name: the pictures and LUTs of the clips drawn in the range.
        guard !settings.isAudioOnly else {
            (self.opened, self.drawn, masks) = (opened, [], nil)
            return
        }
        var cutOut = false
        // `window` is what of the timeline the clips can show in: a nest clip's own span.
        func visit(
            _ clips: [ClipSnapshot], _ tracks: [TrackSnapshot], from offset: Ticks,
            in window: Range<Ticks>, _ depth: Int
        ) {
            let hidden = Set(tracks.filter(\.hidden).map(\.id))
            for clip in clips
            where clip.enabled.video && !hidden.contains(clip.track) {
                let span = (offset + clip.start)..<(offset + clip.start + max(clip.duration, 0))
                let seen = span.clamped(to: window)
                guard !seen.isEmpty else { continue }
                if case .image(let id) = clip.source { add(file(id), to: &drawn) }
                // A nest clip's own look reaches no layer (`nest.rs`).
                let looks = clip.source.nestID == nil
                if looks, let id = clip.video?.look?.media { add(file(id), to: &drawn) }
                for action in clip.actions
                where looks && span.lowerBound + action.start < seen.upperBound {
                    if let id = action.end.video?.look??.media ?? nil { add(file(id), to: &drawn) }
                }
                // With its file missing it draws a slate, and no mask is made.
                if clip.video?.cutout != nil, let id = clip.source.mediaID, urls[id] != nil {
                    cutOut = true
                }
                if let nest = snapshot.nests.first(where: { $0.id == clip.source.nestID }), depth < 8 {
                    visit(nest.clips, nest.tracks, from: span.lowerBound, in: seen, depth + 1)
                }
            }
        }
        visit(snapshot.clips, snapshot.tracks, from: 0, in: range, 0)
        for id in shown.sorted() {
            if let lut = snapshot.media(id)?.color?.lut { add(file(lut), to: &drawn) }
        }
        masks = cutOut ? reverse.cache.map { File(url: $0, name: "The project's cache folder") } : nil
        (self.opened, self.drawn) = (opened, drawn)
    }

    /// Whether any of `segment` is inside `range`.
    static func plays(_ segment: PlanSegment, in range: Range<Ticks>) -> Bool {
        segment.duration > 0 && segment.start < range.upperBound
            && range.lowerBound < segment.start + segment.duration
    }

    /// Whether any of `segment` in `range` is above silence in its track's envelope: a muted
    /// track, or one another track's solo silences, keeps its segments at zero.
    static func isHeard(
        _ segment: PlanSegment, on track: PlanTrack, in range: Range<Ticks>
    ) -> Bool {
        guard let ramps = track.ramps, !ramps.isEmpty else { return true }
        let from = max(segment.start, range.lowerBound)
        let to = min(segment.start + segment.duration, range.upperBound)
        return ramps.contains {
            ($0.from > 0 || $0.to > 0) && $0.start < to && from < $0.start + $0.duration
        }
    }

    /// The first file of `files` that has gone, as the error that stops the export; nil when
    /// every one is there.
    private static func gone(_ files: [File]) -> Exporter.ExportError? {
        files.first { !FileManager.default.fileExists(atPath: $0.url.path) }
            .map { .sourceGone(name: $0.name) }
    }

    /// Throws when a file the export is about to read has gone.
    func require() throws {
        if let error = Self.gone(opened + drawn) { throw error }
    }

    /// Why a write that ended well is not one to keep: what it opened as it went has gone, so
    /// frames may show a slate or a stem may be silent. nil when nothing has.
    var goneWhileWriting: Exporter.ExportError? {
        Self.gone((rebuilds ? opened : []) + drawn + [masks].compactMap { $0 })
    }
}
