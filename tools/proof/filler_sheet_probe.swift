// Cut by transcript CT-3 (spec §11 TR-7, TR-10): the probe rows of
// `filler_sheet_proof.py`, compiled as `main.swift` over `app/Sources` (or a
// mutant's copy of it) through `swift_build.build()` and run with the path of
// `media/speech.mov`, the stand-in AssemblyAI's base URL, a folder S12 and S13
// write to, and `-RCAssemblyAIEndpoint` with that URL again for the tool. It drives the REAL sheet —
// `FillerSheetController`, its view loaded, Remove pressed with
// `performClick` on a sheet presented with an animator that does nothing —
// and prints one JSON object, `{"rows": [{"id", "pass", "detail"}]}`, on
// stdout. S9, S11 and S13 press Transcribe and S12 calls the tool, all against the
// stand-in; nothing is sent anywhere else. No defaults: every sheet
// gets a `MemoryDefaults`, a `MemoryStore` and an explicit environment. The
// only disk it writes is the documents' own temporary cache folders and that
// folder.

import AppKit
import Foundation

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
_ = NSApplication.shared

var rows: [[String: Any]] = []

func row(_ id: String, _ pass: Bool, _ detail: String) {
    rows.append(["id": id, "pass": pass, "detail": detail])
}

func finish() -> Never {
    let data = (try? JSONSerialization.data(withJSONObject: ["rows": rows], options: [.sortedKeys]))
        ?? Data()
    print(String(decoding: data, as: UTF8.self))
    exit(0)
}

func spin(_ seconds: TimeInterval) {
    RunLoop.current.run(until: Date().addingTimeInterval(seconds))
}

/// `tools/proof/harness/main.swift`'s `MemoryDefaults`, restated (the probe
/// links no harness): keyed calls from memory, the argument domain empty,
/// every domain write a trap — a crash, so a scored FAILURE.
final class MemoryDefaults: UserDefaults {
    private var values: [String: Any] = [:]
    override func object(forKey defaultName: String) -> Any? { values[defaultName] }
    override func string(forKey defaultName: String) -> String? { values[defaultName] as? String }
    override func bool(forKey defaultName: String) -> Bool {
        (values[defaultName] as? NSNumber)?.boolValue ?? false
    }
    override func set(_ value: Any?, forKey defaultName: String) { values[defaultName] = value }
    override func removeObject(forKey defaultName: String) { values[defaultName] = nil }
    override func dictionaryRepresentation() -> [String: Any] { values }
    /// The launch arguments a row gives: the stand-in's endpoint.
    var arguments: [String: Any] = [:]
    override func volatileDomain(forName domainName: String) -> [String: Any] {
        domainName == UserDefaults.argumentDomain ? arguments : [:]
    }
    override func register(defaults registrationDictionary: [String: Any]) { trap() }
    override func persistentDomain(forName domainName: String) -> [String: Any]? { trap() }
    override func setPersistentDomain(_ domain: [String: Any], forName domainName: String) {
        trap()
    }
    override func removePersistentDomain(forName domainName: String) { trap() }
    override func synchronize() -> Bool { trap() }
    private func trap(_ function: String = #function) -> Never {
        fatalError("MemoryDefaults: \(function) would reach the real defaults domain")
    }
}

/// Presents with no animation, so `dismiss(self)` has a presenter.
final class StillAnimator: NSObject, NSViewControllerPresentationAnimator {
    func animatePresentation(of viewController: NSViewController, from: NSViewController) {}
    func animateDismissal(of viewController: NSViewController, from: NSViewController) {}
}

guard CommandLine.arguments.count > 1,
    FileManager.default.fileExists(atPath: CommandLine.arguments[1])
else {
    row("S1", false, "media/speech.mov is missing (the probe's first argument)")
    finish()
}
let speech = URL(fileURLWithPath: CommandLine.arguments[1])
guard let probed = try? MediaImporter.probeBlocking(url: speech) else {
    row("S1", false, "speech.mov did not probe")
    finish()
}

let keyed = [AssemblyAIConfiguration.environmentKey: "proof-key"]
let fillerOptions = TranscriptOptions(
    speechModels: TranscriptOptions.shippedModels, languageCode: nil, speakerLabels: false,
    keytermsPrompt: [])

/// A cache file of these words, (text, start ms, end ms), requested with `options`.
func file(_ words: [(String, Int, Int)], _ options: TranscriptOptions = fillerOptions)
    -> MediaTranscript.File
{
    let parts = words.map { word -> String in
        #"{"text":"\#(word.0)","start":\#(word.1),"end":\#(word.2),"confidence":0.9,"speaker":null}"#
    }
    let header = MediaTranscript.Header(
        provider: MediaTranscript.provider, transcriptID: "t_sheet", requested: options,
        speechModelUsed: "universal-3-5-pro", languageCode: "en", languageConfidence: nil,
        audioDuration: 6, extractedSeconds: 5.2, uploadedFormat: "flac",
        audioTrackStartMs: 0, fetchedAt: "2026-10-22T00:00:00Z", remoteDeleted: true)
    return try! MediaTranscript.File(
        header: header, wordsJSON: Data(("[" + parts.joined(separator: ",") + "]").utf8))
}

/// A document holding speech.mov and one clip of the whole of it at 0.
func fixture() -> (document: ProjectDocument, media: UInt32, clip: UInt32)? {
    let document = ProjectDocument()
    guard let track = document.project.snapshot.tracks.first?.id else { return nil }
    document.performGroupedEdit("Media", [.addMedia(descriptor: probed)])
    guard let media = document.project.snapshot.media.first?.id else { return nil }
    document.performGroupedEdit("Clip", [.addClip(track: track, media: media, at: 0)])
    guard let clip = document.project.snapshot.clips.first?.id else { return nil }
    spin(0.1)
    document.undoManager?.removeAllActions()
    return (document, media, clip)
}

/// Two separate filler runs, "um" and "uh", with words on both sides.
func twoRuns(_ document: ProjectDocument, needs: [UInt32] = []) -> FillerDetector.Input? {
    let snapshot = document.editedProject.snapshot
    guard
        let job = Transcriber.jobs(for: snapshot.clips, in: snapshot, urls: document.mediaURLs())
            .jobs.first
    else { return nil }
    let words = FillerDetector.ClipWords(
        job: job,
        file: file([
            ("Hello", 0, 1000), ("um", 1500, 1800), ("world", 2500, 3000), ("uh", 3500, 3800),
            ("again", 4300, 4900),
        ]))
    return FillerDetector.Input(
        fps: snapshot.canvas.fps, scope: .all, clips: [words], needsTranscript: needs,
        skipped: [], locked: [], neighbours: [words], nests: [], walls: [])
}

func sheet(
    _ document: ProjectDocument, _ timeline: TimelineView, _ input: FillerDetector.Input,
    cache: URL?, environment: [String: String] = [:], defaults: UserDefaults = MemoryDefaults()
) -> FillerSheetController {
    let controller = FillerSheetController(
        document: document, timeline: timeline, input: input, cacheDirectory: cache,
        store: MemoryStore(), defaults: defaults, environment: environment)
    _ = controller.view
    return controller
}

func clips(_ document: ProjectDocument) -> [String] {
    document.editedProject.snapshot.clips.map {
        "\($0.track) \($0.start) \($0.duration) \($0.source)"
    }
}

func spans(_ list: [SilenceDetector.Span]) -> [[Ticks]] { list.map { [$0.start, $0.end] } }

var keptAlive: [AnyObject] = []

// MARK: - S1, S2: the count, the wash, the commit

if let one = fixture(), let input = twoRuns(one.document), let twin = fixture() {
    let timeline = TimelineView()
    let s = sheet(one.document, timeline, input, cache: one.document.cacheDirectory)
    let expected = FillerDetector.detect(input)
    let want = expected.spans.count == 2
        ? "2 cuts · removes "
            + ReelTime.format(expected.removed, fps: input.fps, frames: true)
        : "<detect gave \(expected.spans.count) spans>"
    // The same in milliseconds, which `read` takes from the project (#774).
    var inMilliseconds = input
    inMilliseconds.timecodeFrames = false
    let second = sheet(one.document, TimelineView(), inMilliseconds, cache: one.document.cacheDirectory)
    let wantSecond = want.components(separatedBy: "removes")[0] + "removes "
        + ReelTime.format(expected.removed, fps: input.fps, frames: false)
    let read = FillerDetector.read(from: twin.document, clips: nil).timecodeFrames
    twin.document.applyEdit("Timecode", [.setCanvas(timecodeFrames: false)])
    let readSecond = FillerDetector.read(from: twin.document, clips: nil).timecodeFrames
    twin.document.undoManager?.undo()
    spin(0.1)
    row("S1",
        s.summaryLabel.stringValue == want && s.applyButton.isEnabled
            && second.summaryLabel.stringValue == wantSecond && want != wantSecond && read
            && !readSecond
            && timeline.candidateSpans == s.outcome.spans && s.outcome.spans == expected.spans
            && s.mediaRows.isEmpty,
        "summary \"\(s.summaryLabel.stringValue)\", want \"\(want)\"; in milliseconds "
            + "\"\(second.summaryLabel.stringValue)\", want \"\(wantSecond)\"; read \(read), then "
            + "\(readSecond); Remove enabled "
            + "\(s.applyButton.isEnabled); wash \(spans(timeline.candidateSpans)), outcome "
            + "\(spans(s.outcome.spans)); rows \(s.mediaRows.count)")

    let host = NSViewController()
    host.view = NSView()
    let animator = StillAnimator()
    keptAlive.append(contentsOf: [host, animator, timeline, s])
    host.present(s, animator: animator)
    let before = clips(one.document)
    s.applyButton.performClick(nil)
    spin(0.2)
    let after = clips(one.document)
    twin.document.applyEdit(
        "Twin", [.rippleDeleteRanges(ranges: expected.spans.map { (from: $0.start, to: $0.end) })])
    spin(0.2)
    let twinAfter = clips(twin.document)
    let name = one.document.undoManager?.undoActionName ?? "<no undo manager>"
    one.document.undoManager?.undo()
    spin(0.2)
    let restored = clips(one.document) == before
    let washBefore = spans(timeline.candidateSpans)
    s.viewDidDisappear()
    row("S2",
        after == twinAfter && after != before && name == "Remove Filler Words" && restored
            && !washBefore.isEmpty && timeline.candidateSpans.isEmpty,
        "after Remove \(after); the twin's ripple_delete_ranges of both spans \(twinAfter); "
            + "undo \"\(name)\"; one undo restored \(restored); wash \(washBefore) → "
            + "\(spans(timeline.candidateSpans)) after viewDidDisappear")
    keptAlive.append(contentsOf: [one.document, twin.document])
} else {
    row("S1", false, "the fixture did not build")
    row("S2", false, "the fixture did not build")
}

// MARK: - S3: a media whose transcript serves captions but not fillers

if let three = fixture(), let cache = three.document.cacheDirectory,
    let media = three.document.project.snapshot.media(three.media),
    let source = MediaImporter.CacheStamp.stamp(for: media, url: speech)
{
    let old = TranscriptOptions(
        speechModels: TranscriptOptions.shippedModels, languageCode: "en", speakerLabels: true,
        keytermsPrompt: [], disfluencies: false)
    let wrote = MediaTranscript.write(file([("Hello", 0, 1000)], old), for: three.media, in: cache)
        && MediaTranscript.writeStamp(
            TranscriptStamp(source: source, options: old), for: three.media, in: cache)
    let read = MediaTranscript.read(for: three.media, in: cache) != nil
    let input = FillerDetector.read(from: three.document, clips: nil)
    let defaults = MemoryDefaults()
    let timeline = TimelineView()
    let s = sheet(three.document, timeline, input, cache: cache, defaults: defaults)
    let snapshot = three.document.editedProject.snapshot
    var records: [UInt32: MediaSnapshot] = [:]
    for entry in snapshot.media { records[entry.id] = entry }
    let jobs = FillerTranscription.jobs(
        for: three.media, in: snapshot, urls: three.document.mediaURLs(), maps: { _ in nil })
    let estimate = FillerTranscription.estimate(jobs: jobs, media: records, cacheDirectory: cache)
    let fate = estimate?.rows.first?.fate
    let line = estimate.map { CloudEstimate.describe($0, fps: snapshot.canvas.fps) } ?? "<nil>"
    let row0 = s.mediaRows.first
    let hint = FillerSheetController.uploadHint(
        region: AssemblyAIConfiguration.region(defaults: defaults))
    let keyedSheet = sheet(
        three.document, TimelineView(), input, cache: cache, environment: keyed)
    let keyedEnabled = keyedSheet.mediaRows.first?.button.isEnabled ?? false
    keptAlive.append(contentsOf: [timeline, s, keyedSheet, three.document])
    row("S3",
        wrote && read && input.needsTranscript == [three.media] && s.mediaRows.count == 1
            && row0?.media == three.media && fate == .upload(.refresh)
            && row0?.estimate.stringValue == line && line.contains("1 file to upload")
            && s.cloudNoteLabel.stringValue == FillerSheetController.cloudOnlyNote
            && !s.transcribeSection.isHidden && s.hintLabel.stringValue == hint
            && row0?.button.isEnabled == false
            && s.noteLabel.stringValue.contains(ModelKeys.sentence(.assemblyAI))
            && keyedEnabled && !s.applyButton.isEnabled && s.summaryLabel.stringValue == "No cuts",
        "seeded \(wrote), readable \(read); needs \(input.needsTranscript); rows "
            + "\(s.mediaRows.map(\.media)); fate \(String(describing: fate)); row line "
            + "\"\(row0?.estimate.stringValue ?? "<none>")\", describe \"\(line)\"; section shown "
            + "\(!s.transcribeSection.isHidden); hint matches \(s.hintLabel.stringValue == hint); "
            + "keyless button \(row0?.button.isEnabled ?? true), note \"\(s.noteLabel.stringValue)\"; "
            + "keyed button \(keyedEnabled); Remove \(s.applyButton.isEnabled); summary "
            + "\"\(s.summaryLabel.stringValue)\"")
} else {
    row("S3", false, "the fixture, its cache directory or its source stamp did not build")
}

// MARK: - S4: the request

do {
    let marker = TranscriptStamp(
        source: MediaImporter.CacheStamp.stamp(
            for: MediaSnapshot(
                id: 1, path: speech.path, duration: probed.duration, hasVideo: true,
                hasAudio: true), url: speech)!,
        options: TranscriptOptions(
            speechModels: ["universal-2"], languageCode: "fr", speakerLabels: true,
            keytermsPrompt: ["Frame Job"], disfluencies: false))
    let kept = FillerTranscription.options(for: marker)
    let none = FillerTranscription.options(for: nil)
    let wantKept = TranscriptOptions(
        speechModels: TranscriptOptions.shippedModels, languageCode: "fr", speakerLabels: true,
        keytermsPrompt: ["Frame Job"], disfluencies: true)
    let wantNone = TranscriptOptions(
        speechModels: TranscriptOptions.shippedModels, languageCode: nil, speakerLabels: false,
        keytermsPrompt: [], disfluencies: true)
    row("S4", kept == wantKept && none == wantNone && FillerTranscription.refresh,
        "with a marker \(kept); with none \(none); refresh \(FillerTranscription.refresh)")
}

// MARK: - S5: the jobs

do {
    let snapshot = ProjectSnapshot(
        media: [
            MediaSnapshot(id: 1, path: speech.path, duration: 3_000_000, hasVideo: true, hasAudio: true),
            MediaSnapshot(id: 2, path: speech.path, duration: 3_000_000, hasVideo: true, hasAudio: true),
        ],
        tracks: [TrackSnapshot(id: 1), TrackSnapshot(id: 2)],
        clips: [
            ClipSnapshot(
                id: 10, track: 1, start: 0, duration: 600_000,
                source: .media(id: 1, in: 0, reversed: false)),
            ClipSnapshot(
                id: 11, track: 1, start: 600_000, duration: 600_000,
                source: .media(id: 1, in: 0, reversed: true)),
            ClipSnapshot(
                id: 12, track: 2, start: 0, duration: 600_000,
                source: .media(id: 2, in: 0, reversed: false)),
        ])
    let jobs = FillerTranscription.jobs(
        for: 1, in: snapshot, urls: [1: speech, 2: speech], maps: { _ in nil })
    row("S5", jobs.map(\.clip) == [10] && jobs.allSatisfy { $0.media == 1 },
        "media 1's jobs: clips \(jobs.map(\.clip)) (want [10]: 11 is reversed, 12 plays media 2)")
}

// MARK: - S6: withheld from the assistant

do {
    let refusal = AssistantToolTable.refusal(tool: "transcribe_for_fillers", arguments: ["media": 1])
    let want = "transcribe_for_fillers is not available to the assistant: Audio leaves the "
        + "machine only by name, with the price in front of the person. Use Clip ▸ Remove "
        + "Filler Words… instead."
    let kept = AssistantToolTable.assistantCatalog([
        ["name": "detect_fillers"], ["name": "transcribe_for_fillers"],
    ]).compactMap { $0["name"] as? String }
    row("S6", refusal == want && kept == ["detect_fillers"],
        "refusal \(refusal ?? "<nil>"); the assistant's catalog keeps \(kept)")
}

// MARK: - S7: Remove is off while a run goes

if let seven = fixture(), let input = twoRuns(seven.document, needs: [seven.media]) {
    let s = sheet(
        seven.document, TimelineView(), input, cache: seven.document.cacheDirectory,
        environment: keyed)
    let removeBefore = s.applyButton.isEnabled
    let transcribeBefore = s.mediaRows.first?.button.isEnabled ?? false
    s.runStarted(media: seven.media)
    let button = s.mediaRows.first?.button
    keptAlive.append(contentsOf: [s, seven.document])
    row("S7",
        removeBefore && transcribeBefore && !s.applyButton.isEnabled
            && s.runningMedia == seven.media && button?.title == "Stop"
            && button?.isEnabled == true,
        "before: Remove \(removeBefore), Transcribe \(transcribeBefore); after runStarted: "
            + "Remove \(s.applyButton.isEnabled), running \(String(describing: s.runningMedia)), "
            + "button \"\(button?.title ?? "<none>")\" enabled \(button?.isEnabled ?? false)")
} else {
    row("S7", false, "the fixture did not build")
}

// MARK: - S8 to S11: what a run's end says (spec §11 #788, #789)

let fakeBase = CommandLine.arguments.count > 2 ? CommandLine.arguments[2] : ""
let notConfirmed = "AssemblyAI has not confirmed deleting the transcript of “speech.mov”"
let byHand = notConfirmed + ". Its transcript could not be saved in the project, so Frame Job "
    + "cannot retry deleting it automatically. Delete it in your AssemblyAI dashboard."
let notKept = "The transcript of “speech.mov” could not be kept in the project for reuse."

func ran(
    _ media: UInt32, kept: Bool = true, deleted: Bool = true, model: String = "universal-3-5-pro"
) -> CloudTranscriber.Report {
    var report = CloudTranscriber.Report()
    report.uploaded = [
        .init(
            media: media, speechModelUsed: model, languageCode: "en", languageConfidence: 0.99,
            audioSeconds: 6, format: .flac, transcriptWritten: kept, stampWritten: kept,
            remoteDeleted: deleted)
    ]
    return report
}

/// A keyed sheet over a fresh document whose file has no transcript.
func unread() -> (sheet: FillerSheetController, document: ProjectDocument, media: UInt32)? {
    guard let made = fixture() else { return nil }
    let defaults = MemoryDefaults()
    defaults.arguments = [AssemblyAIConfiguration.endpointArgument: fakeBase]
    let s = sheet(
        made.document, TimelineView(), FillerDetector.read(from: made.document, clips: nil),
        cache: made.document.cacheDirectory, environment: keyed, defaults: defaults)
    keptAlive.append(contentsOf: [s, made.document])
    return (s, made.document, made.media)
}

/// Another scenario for the stand-in.
func scenario(_ given: [String: Any]) {
    guard let url = URL(string: fakeBase + "/__control/scenario") else { return }
    var request = URLRequest(url: url)
    request.httpMethod = "POST"
    request.httpBody = try? JSONSerialization.data(withJSONObject: given)
    let done = DispatchSemaphore(value: 0)
    URLSession.shared.dataTask(with: request) { _, _, _ in done.signal() }.resume()
    _ = done.wait(timeout: .now() + 10)
}

/// Transcribe pressed, and the run waited out.
func pressed(_ s: FillerSheetController) -> Bool {
    s.mediaRows.first?.button.performClick(nil)
    guard s.runningMedia != nil else { return false }
    let end = Date().addingTimeInterval(40)
    while s.runningMedia != nil, Date() < end { spin(0.05) }
    return s.runningMedia == nil
}

let word: (String, Int, Int) -> [String: Any] = { text, start, end in
    ["text": text, "start": start, "end": end, "confidence": 0.9, "speaker": NSNull()]
}

if let made = unread() {
    let (s, document, media) = made
    func note(_ error: (any Error)?, _ report: CloudTranscriber.Report) -> String {
        s.runStarted(media: media)
        s.runEnded(error: error, report: report, carried: true)
        return s.noteLabel.stringValue
    }
    let clean = note(nil, CloudTranscriber.Report())
    let owed = note(nil, ran(media, deleted: false))
    document.performGroupedEdit("Marker", [.addMarker(at: 0, name: "m")])
    spin(0.1)
    let after = s.noteLabel.stringValue
    var refused = CloudTranscriber.Report()
    refused.refusedUndeleted = [media]
    let failed = note(Transcriber.TranscribeError.failed("clip 1: it was refused"), refused)
    let fallback = note(nil, ran(media, model: "universal-2"))
    // A press that starts no run leaves what the last one said (its file is not in the project).
    _ = note(Transcriber.TranscribeError.failed("clip 1: it was refused"), refused)
    s.transcribe(media: 987)
    let idle = s.noteLabel.stringValue
    var held = CloudTranscriber.Report()
    held.janitorFailed = [media]
    held.held = [media]
    let once = note(Transcriber.TranscribeError.failed("clip 1: held"), held)
    let stopped = note(Transcriber.TranscribeError.cancelled, held)
    row("S8",
        clean.isEmpty
            && idle.contains(byHand) && idle.contains("“Media 987” is missing")
            && once == notConfirmed + "; it will be retried at the next run with an API key. It was "
                + "not uploaded again in this run."
            && stopped.hasPrefix("The transcription was cancelled.\n")
            && owed.contains(notConfirmed + "; it will be retried at the next run with an API key.")
            && !owed.contains("detected") && after == owed
            && failed == "The transcription failed: clip 1: it was refused\n" + byHand
            && fallback.contains(
                "“speech.mov” was transcribed with universal-2, not universal-3-5-pro."),
        "clean \"\(clean)\"; owed \"\(owed)\", after an edit the same \(after == owed); failed "
            + "\"\(failed)\"; fallback \"\(fallback)\"; after a press that ran nothing \"\(idle)\"; held "
            + "\"\(once)\", stopped \"\(stopped)\"")

    // Still on the list after a run that did not fail: why, once.
    s.runStarted(media: media)
    s.runEnded(error: nil, report: ran(media), carried: false)
    let lost = s.noteLabel.stringValue
    s.runStarted(media: media)
    s.runEnded(error: nil, report: ran(media), carried: true)
    let changed = s.noteLabel.stringValue
    s.runStarted(media: media)
    s.runEnded(error: nil, report: ran(media, kept: false), carried: false)
    let unkept = s.noteLabel.stringValue
    s.runStarted(media: media)
    s.runEnded(
        error: Transcriber.TranscribeError.cancelled, report: ran(media), carried: false)
    let late = s.noteLabel.stringValue
    s.runStarted(media: media)
    s.runEnded(
        error: Transcriber.TranscribeError.cancelled, report: CloudTranscriber.Report(),
        carried: false)
    let cancelled = s.noteLabel.stringValue
    // The media removed meanwhile, then put back: the line goes with the cause.
    s.runStarted(media: media)
    if let cache = document.cacheDirectory {
        var records: [UInt32: MediaSnapshot] = [:]
        for entry in document.project.snapshot.media { records[entry.id] = entry }
        s.cloud = CloudTranscriber(client: nil, cacheDirectory: cache, media: records)
    }
    document.performGroupedEdit("Remove", [.removeMedia(media: media, withClips: true)])
    s.runEnded(error: nil, report: ran(media), carried: true)
    let removed = s.noteLabel.stringValue
    document.undoManager?.undo()
    spin(0.1)
    let back = s.noteLabel.stringValue
    // Changed meanwhile, then readable after all.
    s.runStarted(media: media)
    s.runEnded(error: nil, report: ran(media), carried: true)
    let unreadable = s.noteLabel.stringValue
    if let cache = document.cacheDirectory, let record = document.project.snapshot.media(media),
        let source = MediaImporter.CacheStamp.stamp(for: record, url: speech)
    {
        let asked = FillerTranscription.options(for: nil)
        _ = MediaTranscript.write(file([("um", 1500, 1800)], asked), for: media, in: cache)
        _ = MediaTranscript.writeStamp(
            TranscriptStamp(source: source, options: asked), for: media, in: cache)
    }
    document.performGroupedEdit("Marker", [.addMarker(at: 600_000, name: "n")])
    spin(0.1)
    let read = s.noteLabel.stringValue
    row("S10",
        lost == notKept && late == notKept
            && removed.hasSuffix("“speech.mov” was removed from the project during the run.")
            && back.isEmpty && unreadable == changed && read.isEmpty && s.mediaRows.isEmpty
            && changed == "The file or its transcript changed during the run, so the filler words "
                + "of “speech.mov” cannot be read."
            && unkept == notKept && cancelled == "The transcription was cancelled.",
        "not carried \"\(lost)\"; carried \"\(changed)\"; not kept \"\(unkept)\"; cancelled "
            + "\"\(cancelled)\", once fetched \"\(late)\"; removed \"\(removed)\", put back \"\(back)\"; "
            + "readable after all \"\(read)\"")
} else {
    row("S8", false, "the fixture did not build")
    row("S10", false, "the fixture did not build")
}

let words = [word("Hello", 0, 1000), word("um", 1500, 1800), word("world", 2500, 3000)]
let undeleted: [String: Any] = ["route": "delete", "status": 500, "times": -1]
if !fakeBase.isEmpty, let a = unread(), let b = unread(), let cache = b.document.cacheDirectory {
    scenario(["words": words, "fail": [undeleted]])
    let ended = pressed(a.sheet)
    let said = a.sheet.noteLabel.stringValue
    let folder = cache.appendingPathComponent(MediaImporter.transcriptsKind, isDirectory: true)
    try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    try? FileManager.default.setAttributes([.posixPermissions: 0o500], ofItemAtPath: folder.path)
    scenario(["words": words, "fail": [undeleted]])
    let endedToo = pressed(b.sheet)
    try? FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: folder.path)
    let bare = b.sheet.noteLabel.stringValue
    row("S9",
        ended && a.sheet.mediaRows.isEmpty && a.sheet.summaryLabel.stringValue.hasPrefix("1 cut")
            && said == notConfirmed + "; it will be retried at the next run with an API key."
            && endedToo && b.sheet.mediaRows.count == 1 && bare == byHand + "\n" + notKept,
        "delete refused: ended \(ended), rows \(a.sheet.mediaRows.count), "
            + "\"\(a.sheet.summaryLabel.stringValue)\", note \"\(said)\"; nothing kept either: ended "
            + "\(endedToo), rows \(b.sheet.mediaRows.count), note \"\(bare)\"")
} else {
    row("S9", false, "no stand-in, or the fixture did not build")
}

if !fakeBase.isEmpty, let um = unread(), let none = unread(), let bad = unread() {
    scenario(["words": [word("um", 1500, 1800)]])
    let a = pressed(um.sheet)
    scenario(["words": [Any]()])
    let b = pressed(none.sheet)
    scenario(["words": words, "fail": [["route": "upload", "status": 401, "times": -1]]])
    let c = pressed(bad.sheet)
    func fails(_ error: Transcriber.TranscribeError, _ report: CloudTranscriber.Report) -> Bool {
        FillerTranscription.failure(error, media: 1, report: report) != nil
    }
    let empty = CloudTranscriber.Report()
    let passes = !fails(.nothingRecognized, empty) && fails(.cancelled, empty)
        && !fails(.cancelled, ran(1)) && fails(.cancelled, ran(2)) && fails(.failed("x"), ran(1))
    row("S11",
        a && b && c && passes && um.sheet.summaryLabel.stringValue.hasPrefix("1 cut")
            && um.sheet.mediaRows.isEmpty && um.sheet.noteLabel.stringValue.isEmpty
            && none.sheet.summaryLabel.stringValue == "No cuts" && none.sheet.mediaRows.isEmpty
            && none.sheet.noteLabel.stringValue.isEmpty && bad.sheet.mediaRows.count == 1
            && bad.sheet.noteLabel.stringValue.contains("AssemblyAI refused the API key"),
        "only \"um\": \"\(um.sheet.summaryLabel.stringValue)\", rows \(um.sheet.mediaRows.count), "
            + "note \"\(um.sheet.noteLabel.stringValue)\"; no words: "
            + "\"\(none.sheet.summaryLabel.stringValue)\", rows \(none.sheet.mediaRows.count), note "
            + "\"\(none.sheet.noteLabel.stringValue)\"; CONTROL a refused key: rows "
            + "\(bad.sheet.mediaRows.count), note \"\(bad.sheet.noteLabel.stringValue)\"; the rule "
            + "alone \(passes)")
} else {
    row("S11", false, "no stand-in, or the fixture did not build")
}

// MARK: - S12: the tool, its document changed while it runs

/// `transcribe_for_fillers` on the server's thread, `under` done on main once the audio is sent.
func called(_ media: UInt32, _ under: () -> Void) -> (ready: Bool?, note: String) {
    var answer = ""
    var done = false
    DispatchQueue.global().async {
        let text = AgentServer.shared.execute(
            tool: "transcribe_for_fillers", argumentsJSON: "{\"media\": \(media)}")
        DispatchQueue.main.async {
            answer = text
            done = true
        }
    }
    spin(1.5)
    guard !done else { return (nil, "the run was over before the change: \(answer)") }
    under()
    let end = Date().addingTimeInterval(40)
    while !done, Date() < end { spin(0.05) }
    let whole = try? JSONSerialization.jsonObject(with: Data(answer.utf8)) as? [String: Any]
    let said = ((whole?["content"] as? [[String: Any]])?.first?["text"] as? String) ?? answer
    let fields = try? JSONSerialization.jsonObject(with: Data(said.utf8)) as? [String: Any]
    return (fields?["ready"] as? Bool, fields == nil ? said : fields?["note"] as? String ?? "")
}

/// Save As, waited out; whether it landed.
func saveAs(_ document: ProjectDocument, _ folder: URL, _ name: String) -> Bool {
    var landed: Bool?
    document.save(
        to: folder.appendingPathComponent(name + ".framejob"),
        ofType: ProjectDocument.projectTypeIdentifier, for: .saveAsOperation
    ) { landed = $0 == nil }
    let end = Date().addingTimeInterval(20)
    while landed == nil, Date() < end { spin(0.05) }
    return landed ?? false
}

/// The document's transcripts folder, made to take nothing.
func shutTranscripts(_ document: ProjectDocument) -> URL? {
    guard let cache = document.cacheDirectory else { return nil }
    let folder = cache.appendingPathComponent(MediaImporter.transcriptsKind, isDirectory: true)
    try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    try? FileManager.default.setAttributes([.posixPermissions: 0o500], ofItemAtPath: folder.path)
    return folder
}

func reopen(_ folder: URL?) {
    guard let folder else { return }
    try? FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: folder.path)
}

AgentLane.prepareAtLaunch()
if CommandLine.arguments.count > 3, let saved = fixture(), let relinked = fixture() {
    let folder = URL(fileURLWithPath: CommandLine.arguments[3])
    let slow: [String: Any] = ["words": words, "stall": ["route": "upload", "seconds": 4]]
    func run(_ made: ProjectDocument, _ media: UInt32, _ under: () -> Void)
        -> (ready: Bool?, note: String, needs: [UInt32])
    {
        NSDocumentController.shared.addDocument(made)
        scenario(slow)
        let answer = called(media, under)
        NSDocumentController.shared.removeDocument(made)
        return (
            answer.ready, answer.note,
            FillerDetector.read(from: made, clips: nil).needsTranscript)
    }
    var moved = false
    let was = saved.document.cacheDirectory
    let a = run(saved.document, saved.media) { moved = saveAs(saved.document, folder, "saved") }
    let copy = folder.appendingPathComponent("copy.mov")
    try? FileManager.default.copyItem(at: speech, to: copy)
    try? FileManager.default.setAttributes(
        [.modificationDate: Date(timeIntervalSince1970: 1_700_000_000)], ofItemAtPath: copy.path)
    let b = run(relinked.document, relinked.media) {
        relinked.document.performGroupedEdit(
            "Relink", [.relinkMedia(media: relinked.media, path: copy.path)])
    }
    let gone = fixture()!, lost = fixture()!, locked = fixture()!
    let c = run(gone.document, gone.media) {
        gone.document.performGroupedEdit("Remove", [.removeMedia(media: gone.media, withClips: true)])
    }
    // Its file goes once the audio has been read out of it.
    let mine = folder.appendingPathComponent("mine.mov")
    try? FileManager.default.copyItem(at: speech, to: mine)
    lost.document.performGroupedEdit("Relink", [.relinkMedia(media: lost.media, path: mine.path)])
    let d = run(lost.document, lost.media) { try? FileManager.default.removeItem(at: mine) }
    var shut: URL?
    let f = run(locked.document, locked.media) {
        _ = saveAs(locked.document, folder, "tool-shut")
        shut = shutTranscripts(locked.document)
    }
    reopen(shut)
    let closing = fixture()!
    let g = run(closing.document, closing.media) {
        NSDocumentController.shared.removeDocument(closing.document)
    }
    keptAlive.append(closing.document)
    let odd = g.ready == false
        && g.note == "The project was closed without being saved during the run, so the transcript "
            + "was not kept."
        && c.ready == false
        && c.note == "Media \(gone.media) was removed from the project during the run."
        && d.ready == false
        && d.note == "Media \(lost.media)'s file is missing, so its filler words cannot be read. "
            + "relink_media finds it again."
        && f.ready == false
        && f.note == "The transcript of media \(locked.media) could not be kept in the project for "
            + "reuse."
    keptAlive.append(contentsOf: [gone.document, lost.document, locked.document])
    row("S12",
        odd && moved && was != saved.document.cacheDirectory && a.ready == true && a.note.isEmpty
            && a.needs.isEmpty && b.ready == false && b.needs == [relinked.media]
            && b.note == "The file or its transcript changed during the run, so the filler words of "
                + "media \(relinked.media) cannot be read.",
        "saved elsewhere \(moved): \(a); relinked: \(b); removed: \(c); its file gone: \(d); saved "
            + "where nothing can be kept: \(f); closed unsaved: \(g)")
    keptAlive.append(contentsOf: [saved.document, relinked.document])
} else {
    row("S12", false, "no folder, or the fixture did not build")
}

// MARK: - S13: the sheet, its document saved where the transcript cannot be kept

if CommandLine.arguments.count > 3, let made = unread() {
    scenario(["words": words, "stall": ["route": "upload", "seconds": 4]])
    made.sheet.mediaRows.first?.button.performClick(nil)
    spin(1.5)
    let going = made.sheet.runningMedia != nil
    let moved = saveAs(
        made.document, URL(fileURLWithPath: CommandLine.arguments[3]), "sheet-shut")
    let shut = shutTranscripts(made.document)
    let end = Date().addingTimeInterval(40)
    while made.sheet.runningMedia != nil, Date() < end { spin(0.05) }
    reopen(shut)
    row("S13",
        going && moved && made.sheet.runningMedia == nil && made.sheet.mediaRows.count == 1
            && made.sheet.noteLabel.stringValue == notKept,
        "going \(going), saved elsewhere \(moved); rows \(made.sheet.mediaRows.count), note "
            + "\"\(made.sheet.noteLabel.stringValue)\"")
} else {
    row("S13", false, "no folder, or the fixture did not build")
}

withExtendedLifetime(keptAlive) { finish() }
