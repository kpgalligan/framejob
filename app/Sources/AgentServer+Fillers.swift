import AppKit

/// The agent's filler tools: `detect_fillers`, the read half of Clip ▸ Remove
/// Filler Words… (road map "cut-by-transcript" CT-2, CT-3) and the agent's
/// path to the cut (spec §11 TR-4, TR-9), and `transcribe_for_fillers`, the
/// mirror of that sheet's Transcribe button (TR-10).
///
/// `detect_fillers` is an APP-STATE tool, not an op — it changes nothing and
/// registers no undo step, as `detect_silence` does
/// (`AgentServer+Silence.swift`, whose posture this follows). The words are
/// a Swift cache (`cache/transcripts/`), so an agent that could only call
/// `ripple_delete_ranges` would have nothing to cut by; this answers the
/// ranges and `ripple_delete_ranges` makes the one undo step.
///
/// It stays on the MAIN thread, out of `AgentServer.offMainTools`, for
/// `detect_silence`'s reason: reading a few cached transcripts and one pass
/// of arithmetic waits on nothing and has no completion to deliver. It never
/// makes a network call: only a cached AssemblyAI transcript that asked for
/// filler words is read (TR-7). `transcribe_for_fillers` is the other
/// posture: a paid upload, off main (`AgentServer.offMainTools`), always
/// withheld from the assistant (AI-7 as TR-10 amends it).
extension AgentServer {

    /// `detect_fillers` — the read half of Clip ▸ Remove Filler Words…, and
    /// the agent's path. Nothing is edited: feed `ranges` to
    /// `ripple_delete_ranges` to make the cut.
    func detectFillers(_ a: [String: Any]) throws -> String {
        let document = try target(a)
        let clips = try optionalClipsArg(a, "clips", document)
        let input = FillerDetector.read(from: document, clips: clips)
        let outcome = FillerDetector.detect(input)

        var result: [String: Any] = [
            "ok": true,
            "ranges": outcome.spans.map { [$0.start, $0.end] },
            "count": outcome.spans.count,
            "removes": outcome.removed,
            "scope": outcome.scope.rawValue,
            "clips": outcome.clips.map { Int($0) },
            "fillers": outcome.candidates.map { candidate -> [String: Any] in
                [
                    "clip": Int(candidate.clip), "words": candidate.words,
                    "range": [candidate.span.start, candidate.span.end],
                ]
            },
            "dropped": outcome.dropped.map { drop -> [String: Any] in
                ["clip": Int(drop.clip), "words": drop.words, "reason": Self.sentence(drop.reason)]
            },
            "needs_transcript": outcome.needsTranscript.map { Int($0) },
            "locked": outcome.locked.map { Int($0) },
        ]
        if clips != nil, !outcome.skipped.isEmpty {
            result["skipped"] = outcome.skipped.map { $0.description }
        }
        var notes: [String] = []
        if outcome.clips.isEmpty, outcome.needsTranscript.isEmpty, outcome.locked.isEmpty,
            input.missing.isEmpty
        {
            notes.append("Nothing in scope plays speech from a media file, so nothing was read.")
        }
        if !input.missing.isEmpty {
            notes.append(
                "Media \(Self.fillerList(input.missing)) is missing its file, so its fillers "
                    + "cannot be found. relink_media finds it again.")
        }
        if !outcome.needsTranscript.isEmpty {
            notes.append(
                "Media \(Self.fillerList(outcome.needsTranscript)) has no transcript made with "
                    + "filler words, so its fillers cannot be found: filler removal needs an "
                    + "AssemblyAI transcript. transcribe_for_fillers makes "
                    + "one for a media, keeping its earlier request (a paid upload).")
        }
        if !outcome.locked.isEmpty {
            notes.append(
                "Clip \(Self.fillerList(outcome.locked)) is on a locked track, which "
                    + "ripple_delete_ranges neither cuts nor moves, so its fillers were not read.")
        }
        if !notes.isEmpty { result["note"] = notes.joined(separator: " ") }
        result["project"] = summary(document)
        return try jsonResult(result)
    }

    /// `transcribe_for_fillers` — the Transcribe button of Clip ▸ Remove
    /// Filler Words…' rows (`FillerSheetController+Transcribe.swift`): one
    /// media re-transcribed with AssemblyAI, with its previous request plus
    /// filler words (`FillerTranscription`, TR-10). Only the media's
    /// transcript cache is written: no caption is placed, no undo step made.
    ///
    /// Refused in this order, every step above the network: the media id,
    /// a document with nowhere to keep the cache, a media whose file is
    /// missing, a media no clip plays from its file, then the credential; a
    /// media that already has a filler transcript answers with no request,
    /// between the last two.
    func transcribeForFillers(_ a: [String: Any]) throws -> String {
        guard !Thread.isMainThread else {
            throw ToolError(
                message: "transcribe_for_fillers must run on the server thread — its name is "
                    + "missing from AgentServer.offMainTools.")
        }
        struct Context {
            let document: ProjectDocument
            let media: UInt32
            let cache: URL
            let jobs: [Transcriber.Job]
            let records: [UInt32: MediaSnapshot]
            let ready: Bool
            let frame: Ticks
            let canvas: CGSize
        }
        let context = try onMain { () -> Context in
            let document = try self.target(a)
            let media = try self.mediaArg(a, "media", document)
            guard let cache = document.cacheDirectory else {
                throw ToolError(
                    message: "This document has nowhere to keep its transcript cache, so it "
                        + "cannot be transcribed with AssemblyAI. Save it first.")
            }
            let snapshot = document.editedProject.snapshot
            let urls = document.mediaURLs()
            let jobs = FillerTranscription.jobs(
                for: media.id, in: snapshot, urls: urls, maps: document.editedProject.sourceMap)
            guard let first = jobs.first else {
                if urls[media.id] == nil {
                    throw ToolError(
                        message: "Media \(media.id)'s file is missing, so it cannot be "
                            + "transcribed. Relink it first.")
                }
                throw ToolError(
                    message: "No clip in this timeline plays media \(media.id) from its file, so "
                        + "it cannot be transcribed.")
            }
            var records: [UInt32: MediaSnapshot] = [:]
            for entry in snapshot.media { records[entry.id] = entry }
            return Context(
                document: document, media: media.id, cache: cache, jobs: jobs, records: records,
                ready: Self.fillersReady(media, url: first.source, cache: cache),
                frame: max(snapshot.canvas.fps.frameDuration, 1),
                canvas: CGSize(width: snapshot.canvas.width, height: snapshot.canvas.height))
        }
        let options = FillerTranscription.options(
            for: MediaTranscript.readStamp(for: context.media, in: context.cache))

        var result: [String: Any]
        var ran = CloudTranscriber.Report()
        var carried = true
        if context.ready {
            var report = CloudTranscriber.Report()
            report.cached = [context.media]
            result = Self.cloudFields(
                report, code: options.languageCode, endpoint: nil,
                notes: [
                    "Media \(context.media) already has a transcript made with filler words, so "
                        + "nothing was uploaded."
                ])
            result["ready"] = true
        } else {
            guard
                let credential = AssemblyAIConfiguration.credential(
                    store: AssemblyAIConfiguration.store())
            else {
                throw ModelKeys.refusal(.assemblyAI)
            }
            let client: AssemblyAIClient
            do {
                client = AssemblyAIClient(
                    base: try AssemblyAIConfiguration.baseURL(), credential: credential)
            } catch {
                throw ToolError(message: error.localizedDescription)
            }
            let transcriber = CloudTranscriber(
                client: client, cacheDirectory: context.cache, media: context.records)
            let outcome = Result {
                try transcriber.transcribe(
                    context.jobs, options: options, refresh: FillerTranscription.refresh,
                    frame: context.frame,
                    pages: CaptionPages.Request(style: .subtitles, canvas: context.canvas),
                    cancel: Transcriber.CancelToken())
            }
            ran = transcriber.report
            // A save during the run moves the folder the document reads, and the
            // words are paid for however the run ended (spec §11 #788).
            if !ran.uploaded.isEmpty {
                carried = onMain {
                    Self.carryTranscripts(
                        ran, from: context.cache, to: context.document.cacheDirectory)
                }
            }
            if case .failure(let error) = outcome,
                let error = FillerTranscription.failure(error, media: context.media, report: ran)
            {
                throw ToolError(message: Self.cloudFailure(error, report: ran))
            }
            result = Self.cloudFields(
                transcriber.report, code: options.languageCode, endpoint: client.base.host,
                notes: [])
        }
        return try onMain {
            if !context.ready {
                // Asked again, of the folder and the file the document has now:
                // a save or a relink during the run moves either.
                let document = context.document
                let media = document.editedProject.snapshot.media(context.media)
                let url = document.mediaURLs()[context.media]
                // Its transcripts went with the window: nothing can read this one.
                let closed = document.fileURL == nil
                    && !self.openProjects().contains { $0 === document }
                var ready = false
                if !closed, let media, let url, let cache = document.cacheDirectory {
                    ready = Self.fillersReady(media, url: url, cache: cache)
                }
                result["ready"] = ready
                if !ready,
                    var why = FillerTranscription.unread(
                        context.media, name: "media \(context.media)", report: ran,
                        carried: carried)
                {
                    if closed {
                        why = "The project was closed without being saved during the run, so the "
                            + "transcript was not kept."
                    } else if media == nil {
                        why = FillerTranscription.removed("Media \(context.media)")
                    } else if carried, url == nil {
                        why = "Media \(context.media)'s file is missing, so its filler words cannot "
                            + "be read. relink_media finds it again."
                    }
                    result["note"] = [result["note"] as? String, why].compactMap { $0 }
                        .joined(separator: " ")
                }
            }
            result["ok"] = true
            result["media"] = Int(context.media)
            result["project"] = self.summary(context.document)
            return try self.jsonResult(result)
        }
    }

    /// Whether the media now has a transcript `FillerDetector` reads.
    private static func fillersReady(_ media: MediaSnapshot, url: URL, cache: URL) -> Bool {
        FillerDetector.fillersFile(for: media, url: url, in: cache) != nil
    }

    /// A drop reason as the answer's sentence.
    private static func sentence(_ reason: FillerDetector.DropReason) -> String {
        switch reason {
        case .tooShort:
            return "too short to cut once its edges are on the 32 ms grid and the frame grid"
        case .overlapsWord(let clip, let text):
            return "it overlaps \"\(text)\" in clip \(clip)"
        case .nest(let clip):
            return "it crosses nest clip \(clip), which a cut must not split"
        case .transition:
            return "it reaches an overlap between two clips on one track, or the area around "
                + "it, where a cut would leave one clip's tail under the other"
        }
    }

    /// "3, 7, 9".
    private static func fillerList(_ ids: [UInt32]) -> String {
        ids.map { String($0) }.joined(separator: ", ")
    }
}
