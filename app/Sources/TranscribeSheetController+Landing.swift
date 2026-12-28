import AppKit

/// A run held against the timeline it lands on (spec §11 #832 (a)). A run takes minutes and an
/// agent can edit under it, so its captions are placed clip by clip: a clip that only moved takes
/// them along, one that was cut, trimmed or re-timed is read again, and one that has gone gets
/// none. The second reading never uploads: `begin`'s recogniser works on this Mac, and
/// `readAgain` hands `CloudTranscriber` no client. Until Generate the card reads the project again
/// at every change (`projectChanged`).
extension TranscribeSheetController {

    // MARK: - Until Generate

    func syncScopes() {
        for (index, scope) in Self.scopes.enumerated() {
            scopePopup.item(at: index)?.isEnabled = !jobs(in: scope).isEmpty
        }
    }

    /// An agent's edit, undo, range or change of nest (spec §11 #832). A run
    /// reads the project again when it lands instead.
    @objc func projectChanged(_ note: Notification) {
        guard !didStart else { return }
        reread()
        syncScopes()
        refresh()
    }

    /// The document as it is now.
    func reread() {
        guard let document = document else { return }
        let project = document.editedProject
        snapshot = project.snapshot
        sourceMaps = project.sourceMap
        plan = project.plan
        heardIDs = plan.map(Transcriber.heardIDs(in:))
        mediaURLs = document.mediaURLs()
        inOutRange = document.inOutRange
        cloudFactsCache = [:]
        sampleWordsCache = [:]
    }

    // MARK: - The run

    /// What a run was given, and what it has heard.
    struct Run {
        /// The first jobs: which clips, and which stretch of which file.
        let jobs: [Transcriber.Job]
        /// What every clip that was there played. An id alone tells nothing: an undo gives the
        /// last ones back, and a cut takes them again.
        let there: [UInt32: Transcriber.Job]
        let scope: UInt32?
        /// The media as they were, and their files' stamps.
        let entries: [UInt32: MediaSnapshot]
        let stamps: [UInt32: MediaImporter.CacheStamp]
        /// The tracks Replace named on the card, with the clips each held.
        let replacing: [UInt32: Set<UInt32>]
        var pages: CaptionPages.Request
        var frame: Ticks
        /// The jobs of the reading that is going on, and whether it is a second one.
        var asked: [Transcriber.Job]
        var again = false
        var heard: [UInt32: Heard] = [:]
        /// The media with a transcript to read again from; nil on this Mac, which reads the file.
        var transcribed: Set<UInt32>?
        /// The uploaded media whose new transcript could not be written: an older one there is
        /// not what was asked for.
        var unkept: Set<UInt32> = []
        /// Whether a clip that had to be read again had no transcript left to read.
        var lost = false
    }

    /// One clip's captions, for the job they were made for.
    struct Heard {
        let job: Transcriber.Job
        let cues: [CaptionLayout.Cue]
        let reasons: [String]
    }

    enum LandingError: LocalizedError {
        case elsewhere
        case gone
        case transcriptLost

        var errorDescription: String? {
            switch self {
            case .elsewhere:
                return "The project moved in or out of a nest while it was transcribed, so no "
                    + "captions were placed. Generate them again."
            case .gone:
                return "Every clip that was transcribed has gone or plays something else now, so "
                    + "no captions were placed."
            case .transcriptLost:
                return "The timeline changed while it was transcribed, and the transcript could "
                    + "not be kept to read again, so no captions were placed. Generate them again."
            }
        }
    }

    /// Both engines' own words for a clip nobody speaks in.
    private static let silence = "no speech was recognized in it"
    private static let lost =
        "the timeline changed while it was transcribed, and its transcript could not be kept to "
        + "read again"

    /// The caption frame of the project as it was last read.
    var captionFrame: Ticks { max(snapshot.canvas.fps.frameDuration, 1) }

    /// Generate's first statement about a run: what it is given.
    func startRun(_ jobs: [Transcriber.Job]) {
        var stamps: [UInt32: MediaImporter.CacheStamp] = [:]
        var entries: [UInt32: MediaSnapshot] = [:]
        for entry in snapshot.media {
            entries[entry.id] = entry
            guard let job = jobs.first(where: { $0.media == entry.id }) else { continue }
            stamps[entry.id] = MediaImporter.CacheStamp.stamp(for: entry, url: job.source)
        }
        var replacing: [UInt32: Set<UInt32>] = [:]
        if replaceExisting {
            for track in CaptionLayout.replaceableTracks(in: snapshot, jobs: jobs) {
                replacing[track] = Set(snapshot.clips(onTrack: track).map(\.id))
            }
        }
        let there = Transcriber.jobs(
            for: snapshot.clips, in: snapshot, urls: mediaURLs, maps: sourceMaps
        ).jobs
        run = Run(
            jobs: jobs,
            there: Dictionary(there.map { ($0.clip, $0) }, uniquingKeysWith: { one, _ in one }), scope: document?.scope,
            entries: entries, stamps: stamps, replacing: replacing, pages: pagesRequest,
            frame: captionFrame, asked: jobs)
    }

    /// The tracks Replace takes: the ones the card named, unless a clip was put on one since,
    /// which keeps it and is said.
    func replacedTracks(in snapshot: ProjectSnapshot) -> ([UInt32], [CaptionLayout.Problem]) {
        guard replaceExisting else { return ([], []) }
        guard let run else {
            return (CaptionLayout.replaceableTracks(in: snapshot, jobs: jobs(in: scope)), [])
        }
        var taken: [UInt32] = []
        var kept: [CaptionLayout.Problem] = []
        for track in snapshot.tracks {
            guard let then = run.replacing[track.id] else { continue }
            if then.isSuperset(of: snapshot.clips(onTrack: track.id).map(\.id)) {
                taken.append(track.id)
            } else {
                kept.append(
                    CaptionLayout.Problem(
                        tag: "“\(track.name)”",
                        reason: "a clip was added to it meanwhile, so it was not replaced"))
            }
        }
        return (taken, kept)
    }

    /// A reading has ended. What it heard is held against the timeline as it is now, and placed,
    /// or `again` is called with the clips to read again.
    func landed(
        _ outcome: Result<Transcriber.Outcome, any Error>,
        again: ([Transcriber.Job]) -> Void
    ) {
        guard var run, let document else { return finish(outcome) }
        guard !token.isCancelled else {
            if case .success = outcome {
                return finish(.failure(Transcriber.TranscribeError.cancelled))
            }
            return finish(outcome)
        }
        switch outcome {
        case .success(let result):
            for job in run.asked { run.heard[job.clip] = Self.heard(job, in: result) }
        case .failure(let error) where run.again:
            // The first reading stands: only these clips have none.
            let reason = (error as? Transcriber.TranscribeError) == .nothingRecognized
                ? Self.silence : error.localizedDescription
            for job in run.asked {
                run.heard[job.clip] = Heard(job: job, cues: [], reasons: [reason])
            }
        case .failure:
            return finish(outcome)
        }
        guard document.scope == run.scope else { return finish(.failure(LandingError.elsewhere)) }
        reread()
        let (jobs, left) = present(run, in: document)
        guard !jobs.isEmpty else { return finish(.failure(LandingError.gone)) }

        let recut = pagesRequest != run.pages || captionFrame != run.frame
        var cues: [CaptionLayout.Cue] = []
        var problems = left
        var pending: [Transcriber.Job] = []
        for job in jobs {
            let heard = run.heard[job.clip]
            if let heard, !recut, Self.unplaced(heard.job) == Self.unplaced(job) {
                cues += heard.cues.map {
                    Self.moved($0, by: job.start - heard.job.start, clip: job.clip)
                }
                problems += heard.reasons.map {
                    CaptionLayout.Problem(tag: "clip \(job.clip)", reason: $0)
                }
            } else if run.transcribed?.contains(job.media) ?? true {
                pending.append(job)
            } else {
                // The service gave this file no transcript, so there is none to read again.
                let why = run.heard.values.first { $0.job.media == job.media }?.reasons ?? []
                problems += why.map {
                    CaptionLayout.Problem(tag: "clip \(job.clip)", reason: $0)
                }
            }
        }
        if pending.isEmpty {
            self.run = run
            guard cues.isEmpty else {
                return finish(
                    .success(
                        Transcriber.Outcome(
                            cues: cues, problems: problems, clips: jobs.map(\.clip))))
            }
            if run.lost { return finish(.failure(LandingError.transcriptLost)) }
            let failures = problems.filter { $0.reason != Self.silence }.map(\.description)
            return finish(
                .failure(
                    failures.isEmpty
                        ? Transcriber.TranscribeError.nothingRecognized
                        : .failed(failures.prefix(3).joined(separator: "; "))))
        }
        for job in pending { run.heard[job.clip] = nil }
        (run.pages, run.frame) = (pagesRequest, captionFrame)
        (run.asked, run.again) = (pending, true)
        self.run = run
        bar.doubleValue = 0
        statusLabel.stringValue =
            "The timeline changed, so \(pending.count) clip\(pending.count == 1 ? " is" : "s are") "
            + "being read again…"
        again(pending)
    }

    /// `jobs` have no transcript left to read again: they get no captions, and the rest go on.
    func lose(_ jobs: [Transcriber.Job]) {
        guard !jobs.isEmpty else { return }
        run?.lost = true
        for job in jobs { run?.heard[job.clip] = Heard(job: job, cues: [], reasons: [Self.lost]) }
        run?.asked.removeAll { asked in jobs.contains { $0.clip == asked.clip } }
    }

    /// The run's clips as they are now and the pieces a cut made of them, and why any other clip
    /// of the run gets nothing. A piece is a clip made since that plays part of what a clip of the
    /// run played, and that clip plays it no more: a copy of one, or a piece of a clip the run was
    /// not given, is nobody's to caption.
    private func present(_ run: Run, in document: ProjectDocument)
        -> ([Transcriber.Job], [CaptionLayout.Problem])
    {
        // A file out of reach now, on a drive that has gone, is still the one that was heard.
        var urls = mediaURLs
        for job in run.jobs where urls[job.media] == nil {
            if let entry = run.entries[job.media], document.stillNames(entry) {
                urls[job.media] = job.source
            }
        }
        let first = Dictionary(run.jobs.map { ($0.clip, $0) }, uniquingKeysWith: { one, _ in one })
        let read = Transcriber.jobs(for: snapshot.clips, in: snapshot, urls: urls, maps: sourceMaps)
        let jobs = read.jobs.filter { job in
            guard let entry = run.entries[job.media] else { return false }
            return document.stillNames(entry) || sameFile(job, as: run.stamps[job.media])
        }
        let given = jobs.filter { first[$0.clip] != nil }
        let slack = captionFrame
        func shared(_ a: Transcriber.Job, _ b: Transcriber.Job) -> Ticks {
            a.media != b.media ? 0
                : min(a.sourceIn + a.sourceLength, b.sourceIn + b.sourceLength)
                    - max(a.sourceIn, b.sourceIn)
        }
        let pieces = jobs.filter { piece in
            first[piece.clip] == nil && (run.there[piece.clip].map { shared($0, piece) } ?? 0) <= 0
                && run.jobs.contains { whole in
                shared(whole, piece) >= max(piece.sourceLength - slack, 1)
                    && !given.contains { $0.clip == whole.clip && shared($0, piece) > slack }
            }
        }
        var left: [CaptionLayout.Problem] = []
        for clip in snapshot.clips {
            guard let whole = first[clip.id], !given.contains(where: { $0.clip == clip.id }),
                !pieces.contains(where: { shared(whole, $0) > slack })
            else { continue }
            let tag = "clip \(clip.id)"
            left.append(
                read.problems.first { $0.tag == tag }
                    ?? CaptionLayout.Problem(tag: tag, reason: "it plays another file now"))
        }
        return (jobs.filter { job in (given + pieces).contains { $0.clip == job.clip } }, left)
    }

    /// Whether the file is the run's under another path: one found again, or a copy of it.
    private func sameFile(_ job: Transcriber.Job, as stamp: MediaImporter.CacheStamp?) -> Bool {
        guard let stamp, let entry = snapshot.media(job.media) else { return false }
        return MediaImporter.CacheStamp.stamp(for: entry, url: job.source) == stamp
    }

    private static func heard(_ job: Transcriber.Job, in result: Transcriber.Outcome) -> Heard {
        // `CaptionPages` and `CaptionCues` name a cue "clip 7 at 1.0 s".
        let own = "clip \(job.clip)"
        return Heard(
            job: job, cues: result.cues.filter { $0.tag.hasPrefix(own + " ") },
            reasons: result.problems.filter { $0.tag == own }.map(\.reason))
    }

    /// The job without its place, name and path: two that compare equal say the same words.
    private static func unplaced(_ job: Transcriber.Job) -> Transcriber.Job {
        Transcriber.Job(
            clip: job.clip, media: job.media, name: "", source: URL(fileURLWithPath: "/"),
            sourceIn: job.sourceIn, sourceLength: job.sourceLength, start: 0,
            duration: job.duration, speed: job.speed,
            ramp: job.ramp.map { Transcriber.Job.Ramp(map: $0.map, clipStart: 0) })
    }

    private static func moved(_ cue: CaptionLayout.Cue, by delta: Ticks, clip: UInt32)
        -> CaptionLayout.Cue
    {
        guard delta != 0 else { return cue }
        let when = String(format: "%.1f s", ReelTime.seconds(cue.start + delta))
        return CaptionLayout.Cue(
            start: cue.start + delta, end: cue.end + delta, text: cue.text,
            tag: "clip \(clip) at \(when)",
            words: cue.words?.map { word in
                CaptionCues.Word(
                    text: word.text, start: word.start + delta, end: word.end + delta,
                    speaker: word.speaker)
            },
            size: cue.size, width: cue.width, speaker: cue.speaker)
    }
}
