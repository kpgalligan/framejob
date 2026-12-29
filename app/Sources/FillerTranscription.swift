import Foundation

/// Remove Filler Words' re-transcribe (road map "cut-by-transcript" CT-3, spec
/// §11 TR-2, TR-7, TR-10): the request, the jobs and the estimate one press
/// of the sheet's Transcribe button sends for one media, shared by the sheet
/// (`FillerSheetController+Transcribe.swift`) and its mirror,
/// `transcribe_for_fillers` (`AgentServer+Fillers.swift`), so the two cannot
/// send different requests or quote different prices.
///
/// It holds no document. The jobs come from a snapshot and its media URLs,
/// and the estimate from a cache directory, all passed by value — which is
/// what lets the tool read them in one main-thread hop and run off main.
///
/// **TR-10's request.** The media's PREVIOUS request is kept — the marker's
/// language, speaker labels and vocabulary — so the filler transcript is the
/// same transcript as before with the fillers in it; the shipped models,
/// `disfluencies: true` and `refresh: true` are added. With no marker it is
/// detection, no speakers and no vocabulary. `refresh` is what makes a media
/// whose caption transcript is current upload again: `CloudEstimate.fate`
/// and `CloudTranscriber.transcribe` both judge currency for `.captions`,
/// which ignores `disfluencies` (TR-2).
enum FillerTranscription {

    /// Always on: a media in the sheet's list has a transcript that serves
    /// captions or none, and either way it must be fetched again.
    static let refresh = true

    /// The marker's request with fillers asked for, or detection with none.
    static func options(for marker: TranscriptStamp?) -> TranscriptOptions {
        TranscriptOptions(
            speechModels: TranscriptOptions.shippedModels,
            languageCode: marker?.languageCode,
            speakerLabels: marker?.speakerLabels ?? false,
            keytermsPrompt: marker?.keytermsPrompt ?? [],
            disfluencies: true)
    }

    /// `Transcriber.jobs` over the snapshot's clips that play `media`; the
    /// clips it refuses (a reversed one, one whose audio is off, a missing
    /// file) are left out, as a caption run leaves them. `maps` are the
    /// source maps of the snapshot's handle, so a ramped clip's job follows
    /// its map (spec §11 SR-20 (d)).
    static func jobs(
        for media: UInt32, in snapshot: ProjectSnapshot, urls: [UInt32: URL], maps: SourceMaps
    ) -> [Transcriber.Job] {
        let clips = snapshot.clips.filter { clip in
            guard case .media(let id, _, _) = clip.source else { return false }
            return id == media
        }
        return Transcriber.jobs(for: clips, in: snapshot, urls: urls, maps: maps).jobs
    }

    /// What a run's error is to a filler run: the transcript was asked for, not
    /// captions, so one with no words, or none but fillers, is no failure (spec
    /// §11 #789), nor is a Stop that came once `media`'s was fetched. A file
    /// that could not be read or sent throws another error.
    static func failure(
        _ error: (any Error)?, media: UInt32, report: CloudTranscriber.Report
    ) -> (any Error)? {
        switch error as? Transcriber.TranscribeError {
        case .nothingRecognized: return nil
        case .cancelled where report.uploaded.contains { $0.media == media }: return nil
        default: return error
        }
    }

    static func removed(_ name: String) -> String {
        "\(name) was removed from the project during the run."
    }

    /// Why `media`, called `name`, still has no transcript to read fillers from
    /// after a run that did not fail, or nil when `report` says it already
    /// (spec §11 #788). `carried` is `MediaTranscript.carry`'s answer.
    static func unread(
        _ media: UInt32, name: String, report: CloudTranscriber.Report, carried: Bool
    ) -> String? {
        guard report.uploaded.contains(where: { $0.media == media && $0.stampWritten }) else {
            return nil
        }
        guard carried else { return CloudTranscriber.Report.notKept(name) }
        return "The file or its transcript changed during the run, so the filler words of "
            + "\(name) cannot be read."
    }

    /// What one press would upload and cost, by `CloudEstimate`'s own rules
    /// over the same request the run sends; nil when there is nothing to run.
    static func estimate(
        jobs: [Transcriber.Job], media: [UInt32: MediaSnapshot], cacheDirectory: URL
    ) -> CloudEstimate? {
        guard !jobs.isEmpty else { return nil }
        let facts = CloudEstimate.facts(jobs: jobs, media: media, cacheDirectory: cacheDirectory)
        return CloudEstimate(
            facts: facts, options: options(for: facts.first?.marker), refresh: refresh)
    }
}
