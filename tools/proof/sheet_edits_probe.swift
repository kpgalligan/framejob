// Eleven sheets and two questions, the project edited under each (spec §11 #832), on the real
// sheets over real documents. Built by `sheet_edits_proof.py` over app/Sources through
// swift_build.py; it prints one JSON object per row and decides nothing.
//
// Runs: sheet_edits_probe <scratch folder> <fixtures> <rows> -RCDevDemoDriver YES, under a scratch
// CFFIXED_USER_HOME. The fixtures: A.mp4 and B.mp4 (640x360, 10 s, a tone), S.mov with S.fjcursor
// (20 s, no sound, clicks and typing) and T.fjcursor (other clicks).
//
// The oracle of most rows is a FRESH sheet over the edited project: a sheet that was up through
// the edit must say, or place, exactly what one opened after it does.
import AVFoundation
import AppKit

final class ProbeDocumentController: NSDocumentController {
    override var defaultType: String? { ProjectDocument.projectTypeIdentifier }
}
_ = ProbeDocumentController()
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

let scratch = URL(fileURLWithPath: CommandLine.arguments[1])
let fixtures = URL(fileURLWithPath: CommandLine.arguments[2])
let wanted = Set(CommandLine.arguments[3].split(separator: ",").map(String.init))

func say(_ row: String, _ fields: [String: Any]) {
    var line = fields
    line["row"] = row
    let data = try! JSONSerialization.data(withJSONObject: line, options: [.sortedKeys])
    print(String(decoding: data, as: UTF8.self))
    fflush(stdout)
}
func spin(_ seconds: Double) { RunLoop.main.run(until: Date().addingTimeInterval(seconds)) }
@discardableResult
func waitUntil(_ limit: Double, _ condition: () -> Bool) -> Bool {
    let end = Date().addingTimeInterval(limit)
    while !condition(), Date() < end { RunLoop.main.run(until: Date().addingTimeInterval(0.01)) }
    return condition()
}
func walk(_ view: NSView) -> [NSView] { [view] + view.subviews.flatMap(walk) }
func T(_ seconds: Double) -> Ticks { Ticks((seconds * 600_000).rounded()) }
func S(_ ticks: Ticks) -> Double { (Double(ticks) / 600).rounded() / 1000 }

final class OffWindow: NSWindow {
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }
}

// MARK: - The editor

var refusals: [String] = []
_ = NotificationCenter.default.addObserver(
    forName: .projectDocumentDidRefuse, object: nil, queue: nil
) { note in
    if let refusal = note.userInfo?["refusal"] as? ReelRefusal {
        refusals.append("\(refusal.op): \(refusal.reason)")
    }
}

/// A document whose track holds `files`' media, each on a track of its own at `starts`.
final class Editor {
    let doc = ProjectDocument()
    let controller: EditorViewController
    let window: NSWindow
    private let keep: NSWindowController
    var media: [UInt32] = []
    var clips: [UInt32] = []

    init(_ files: [URL], at starts: [Double], canvas: (Int, Int) = (640, 360)) {
        doc.performGroupedEdit("Canvas", [.setCanvas(width: canvas.0, height: canvas.1)])
        for (index, file) in files.enumerated() {
            guard let probed = try? MediaImporter.probeBlocking(url: file) else { continue }
            doc.performGroupedEdit("Media", [.addMedia(descriptor: probed)])
            let id = doc.project.snapshot.media.last!.id
            media.append(id)
            guard starts.indices.contains(index), starts[index] >= 0 else { continue }
            if doc.project.snapshot.tracks.count <= index {
                doc.performGroupedEdit("Track", [.addTrack(index: index)])
            }
            let known = Set(doc.project.snapshot.clips.map(\.id))
            doc.performGroupedEdit(
                "Clip",
                [.addClip(track: doc.project.snapshot.tracks[index].id, media: id, at: T(starts[index]))])
            clips += doc.project.snapshot.clips.map(\.id).filter { !known.contains($0) }
        }
        controller = EditorViewController(document: doc)
        window = OffWindow(
            contentRect: NSRect(x: -20000, y: -20000, width: 1440, height: 900),
            styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
        window.contentViewController = controller
        window.setFrame(NSRect(x: -20000, y: -20000, width: 1440, height: 900), display: false)
        keep = NSWindowController(window: window)
        doc.addWindowController(keep)
        window.orderBack(nil)
        spin(0.3)
        doc.undoManager?.removeAllActions()
        refusals = []
    }

    var snapshot: ProjectSnapshot { doc.project.snapshot }
    var undo: String { doc.undoManager?.canUndo == true ? doc.undoManager!.undoActionName : "" }
    func edit(_ ops: ReelOp...) { doc.performGroupedEdit("Agent", ops) }
    func range(_ from: Double, _ to: Double) {
        doc.inOutRange = (start: T(from), end: T(to))
        controller.viewStateDidChange()
    }
    func noRange() {
        doc.inOutRange = nil
        controller.viewStateDidChange()
    }

    /// The sheet of `kind` the window has up.
    func up<S: NSViewController>(_ kind: S.Type) -> S? {
        waitUntil(5) { self.window.attachedSheet?.contentViewController is S }
        return window.attachedSheet?.contentViewController as? S
    }
    func put<S: NSViewController>(_ sheet: S) -> S? {
        controller.presentAsSheet(sheet)
        return up(S.self)
    }
    var closed: Bool { waitUntil(5) { self.window.attachedSheet == nil } }
    func end() {
        if let sheet = window.attachedSheet {
            if let inner = sheet.attachedSheet { sheet.endSheet(inner) }
            window.endSheet(sheet)
        }
        doc.undoManager?.removeAllActions()
        doc.updateChangeCount(.changeCleared)
        doc.close()
    }
}

// MARK: - Hands

func press(_ action: String, _ sheet: NSViewController) -> Bool {
    guard let button = walk(sheet.view).compactMap({ $0 as? NSButton })
        .first(where: { $0.action == NSSelectorFromString(action) }), button.isEnabled
    else { return false }
    return NSApp.sendAction(button.action!, to: button.target, from: button)
}
func labels(_ sheet: NSViewController) -> String {
    walk(sheet.view).compactMap { $0 as? NSTextField }
        .filter { !$0.isEditable && !$0.isHiddenOrHasHiddenAncestor && !$0.stringValue.isEmpty }
        .map(\.stringValue).joined(separator: " | ")
}
func fields(_ sheet: NSViewController) -> [SheetNumberField] {
    walk(sheet.view).compactMap { $0 as? SheetNumberField }
}
func type(_ text: String, in field: NSTextField) {
    field.window?.makeFirstResponder(field)
    guard let editor = field.currentEditor() as? NSTextView else { return }
    editor.selectAll(nil)
    editor.insertText(text, replacementRange: NSRange(location: NSNotFound, length: 0))
}
func pick(_ popup: NSPopUpButton, _ index: Int) {
    popup.selectItem(at: index)
    _ = NSApp.sendAction(popup.action!, to: popup.target, from: popup)
}
/// The answer to the question up on `host`: its first button, or its second.
func answer(_ host: NSWindow, _ first: Bool) -> Bool {
    guard waitUntil(5, { host.attachedSheet != nil }), let asked = host.attachedSheet
    else { return false }
    host.endSheet(asked, returnCode: first ? .alertFirstButtonReturn : .alertSecondButtonReturn)
    return true
}

func row(_ name: String, _ body: () -> [String: Any]) {
    guard wanted.contains(name) else { return }
    refusals = []
    var fields = body()
    fields["refusals"] = refusals
    say(name, fields)
}
func file(_ name: String) -> URL { fixtures.appendingPathComponent(name) }

// MARK: - G: Generate Captions, from a transcript already in the cache

let options = TranscriptOptions(
    speechModels: TranscriptOptions.shippedModels, languageCode: nil, speakerLabels: false,
    keytermsPrompt: [])
/// A word a second, from 0.2 s: "w0" … "w9".
func transcribed(_ e: Editor, _ media: UInt32) -> Bool {
    let words = (0..<10).map {
        #"{"text":"w\#($0)","start":\#($0 * 1000 + 200),"end":\#($0 * 1000 + 700),"confidence":0.9,"speaker":null}"#
    }.joined(separator: ",")
    let header = MediaTranscript.Header(
        provider: MediaTranscript.provider, transcriptID: "t", requested: options,
        speechModelUsed: "universal-3-5-pro", languageCode: "en", languageConfidence: nil,
        audioDuration: 10, extractedSeconds: 10, uploadedFormat: "flac", audioTrackStartMs: 0,
        fetchedAt: "2026-10-22T00:00:00Z", remoteDeleted: true)
    guard let cache = e.doc.cacheDirectory,
        let made = try? MediaTranscript.File(header: header, wordsJSON: Data("[\(words)]".utf8)),
        let entry = e.snapshot.media(media), let url = mediaURL(for: entry),
        let source = MediaImporter.CacheStamp.stamp(for: entry, url: url)
    else { return false }
    return MediaTranscript.write(made, for: media, in: cache)
        && MediaTranscript.writeStamp(
            TranscriptStamp(source: source, options: options), for: media, in: cache)
}
/// The sheet with AssemblyAI chosen, no key, and the captions in `style`.
func captionSheet(_ e: Editor, _ style: CaptionStyle = .highlight) -> TranscribeSheetController? {
    let suite = UserDefaults(suiteName: "sheet-edits-probe-\(UUID().uuidString)")!
    suite.set("assemblyai", forKey: TranscriptionEngine.defaultsKey)
    let sheet = TranscribeSheetController(
        document: e.doc, store: MemoryStore(), defaults: suite, environment: [:], languages: [])
    guard let up = e.put(sheet) else { return nil }
    if let index = up.stylePopup.itemArray.firstIndex(where: {
        $0.representedObject as? String == style.rawValue
    }) { pick(up.stylePopup, index) }
    return up
}
/// Every caption: its start, its length and its words' own starts, on the timeline.
func captions(_ project: ReelProject) -> [String] {
    project.snapshot.clips.filter { if case .text = $0.source { return true } else { return false } }
        .sorted { ($0.start, $0.id) < ($1.start, $1.id) }
        .map { clip in
            let words = (clip.text?.words ?? []).map { "\($0.start)" }.joined(separator: ",")
            return "\(S(clip.start))+\(S(clip.duration)) \(clip.text?.content ?? "") [\(words)] "
                + "\(clip.text?.size ?? 0)"
        }
}
func landedCard(_ e: Editor, _ sheet: TranscribeSheetController) -> String {
    waitUntil(20) { sheet.didFinish }
    return e.window.attachedSheet == nil || waitUntil(1, { e.window.attachedSheet == nil })
        ? "closed" : sheet.statusLabel.stringValue
}
/// `under` happens after Generate and before the run lands. Then that is undone up to the
/// captions, and a fresh sheet over the edited project says what they should have been.
func captionRun(
    _ e: Editor, selected: [UInt32] = [], before: () -> Void = {}, under: () -> Void
) -> [String: Any] {
    guard let one = e.media.first, transcribed(e, one) else { return ["failed": "no transcript"] }
    e.doc.selection = Set(selected)
    guard let sheet = captionSheet(e) else { return ["failed": "no sheet"] }
    before()
    let summary = sheet.summaryLabel.stringValue
    guard press("startClicked:", sheet) else { return ["failed": "Generate was off: \(labels(sheet))"] }
    let given = sheet.run?.jobs.count ?? 0
    under()
    let card = landedCard(e, sheet)
    let (again, client) = (sheet.run?.again ?? false, sheet.cloud?.client != nil)
    let (got, step) = (captions(e.doc.project), e.undo)
    if e.window.attachedSheet != nil { _ = press("stopClicked:", sheet) }
    guard e.closed else { return ["failed": "the sheet stayed"] }
    if step == "Generate Captions" { e.doc.undoManager?.undo() }
    var out: [String: Any] = [
        "summary": summary, "card": card, "again": again, "client": client, "got": got,
        "step": step, "given": given,
    ]
    guard step == "Generate Captions" else { return out }
    e.doc.selection = selected.isEmpty
        ? [] : Set(e.snapshot.clips.filter { $0.source.mediaID == one && !e.clips.contains($0.id) }.map(\.id))
            .union(selected)
    guard let fresh = captionSheet(e) else { return ["failed": "no fresh sheet"] }
    out["fresh_summary"] = fresh.summaryLabel.stringValue
    guard press("startClicked:", fresh) else { return ["failed": "the fresh Generate was off"] }
    out["fresh_card"] = landedCard(e, fresh)
    out["want"] = captions(e.doc.project)
    return out
}
func captionRow(_ name: String, at start: Double = 2, _ body: (Editor) -> [String: Any]) {
    row(name) {
        let e = Editor([file("A.mp4")], at: [start])
        guard e.clips.count == 1 else { return ["failed": "no clip"] }
        defer { e.end() }
        return body(e)
    }
}
// Edited before Generate: the summary and the captions are the present timeline's.
captionRow("G1") { e in
    captionRun(e, before: { e.edit(.rippleDeleteRange(from: T(4), to: T(7))) }, under: {})
}
// The gap before the clip closed under the run: the captions move along, nothing is read again.
captionRow("G2") { e in captionRun(e, under: { e.edit(.rippleDeleteRange(from: 0, to: T(1))) }) }
// The clip cut in the middle under the run: both pieces read again, with no client.
captionRow("G3") { e in captionRun(e, under: { e.edit(.rippleDeleteRange(from: T(5), to: T(8))) }) }
// The same with the clip chosen: the pieces are still the chosen clip.
captionRow("G4") { e in
    captionRun(e, selected: e.clips, under: { e.edit(.rippleDeleteRange(from: T(5), to: T(8))) })
}
// The canvas doubled under the run: every page is made again. An edit elsewhere is no matter.
captionRow("G5") { e in captionRun(e, under: { e.edit(.setCanvas(width: 1280, height: 720)) }) }
captionRow("G6") { e in captionRun(e, under: { e.edit(.addMarker(at: T(1))) }) }
// The clip deleted under the run; the nest opened; the file relinked to another; to a copy of it.
captionRow("G7") { e in
    var out: [String: Any] = [:]
    out["gone"] = captionRun(e, under: { e.edit(.delete(clips: e.clips)) })
    e.doc.undoManager?.undo()
    out["nest"] = captionRun(e, under: {
        e.edit(.nest(clips: e.clips))
        if let nest = e.snapshot.clips.first { e.controller.enterNest(nest) }
    })
    e.controller.leaveNest()
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    let copy = scratch.appendingPathComponent("A-moved.mp4")
    try? FileManager.default.copyItem(at: file("A.mp4"), to: copy)
    let moved = try? MediaImporter.probeBlocking(url: copy)
    out["moved"] = captionRun(e, under: {
        e.edit(.relinkMedia(media: e.media[0], path: moved!.path, bookmark: moved!.bookmark, probe: moved))
    })
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    let other = try? MediaImporter.probeBlocking(url: file("B.mp4"))
    out["other"] = captionRun(e, under: {
        e.edit(.relinkMedia(media: e.media[0], path: other!.path, bookmark: other!.bookmark, probe: other))
    })
    return out
}
// A paid run whose transcript cannot be read again: no second upload, the card says so. One the
// service refused a file of keeps that file's reason when its clip changed.
captionRow("G8") { e in
    guard transcribed(e, e.media[0]), let sheet = captionSheet(e) else { return ["failed": "no sheet"] }
    let jobs = sheet.jobs(in: .all)
    let cue = CaptionLayout.Cue(
        start: T(3), end: T(4), text: "w1", tag: "clip \(e.clips[0]) at 3.0 s",
        words: [CaptionCues.Word(text: "w1", start: T(3), end: T(4))], size: 40)
    sheet.didStart = true
    sheet.startRun(jobs)
    sheet.showProgress()
    sheet.run?.transcribed = [e.media[0]]
    e.edit(.rippleDeleteRange(from: T(5), to: T(8)))
    if let cache = e.doc.cacheDirectory {
        try? FileManager.default.removeItem(at: cache.appendingPathComponent("transcripts"))
    }
    sheet.finishCloud(
        .success(Transcriber.Outcome(cues: [cue], problems: [], clips: e.clips)),
        report: CloudTranscriber.Report(), options: options)
    let card = landedCard(e, sheet)
    return ["card": card, "client": sheet.cloud?.client != nil, "got": captions(e.doc.project)]
}
row("G9") {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [2, 2])
    defer { e.end() }
    guard e.clips.count == 2, transcribed(e, e.media[0]), let sheet = captionSheet(e)
    else { return ["failed": "no sheet"] }
    let jobs = sheet.jobs(in: .all)
    let cue = CaptionLayout.Cue(
        start: T(3), end: T(4), text: "w1", tag: "clip \(e.clips[0]) at 3.0 s",
        words: [CaptionCues.Word(text: "w1", start: T(3), end: T(4))], size: 40)
    sheet.didStart = true
    sheet.startRun(jobs)
    sheet.showProgress()
    sheet.run?.transcribed = [e.media[0]]
    // Both clips cut: A's pieces come from its transcript, B has none to read.
    e.edit(.rippleDeleteRange(from: T(5), to: T(8)))
    sheet.finishCloud(
        .success(
            Transcriber.Outcome(
                cues: [cue],
                problems: [CaptionLayout.Problem(tag: "clip \(e.clips[1])", reason: "it was refused")],
                clips: [e.clips[0]])),
        report: CloudTranscriber.Report(), options: options)
    let card = landedCard(e, sheet)
    return ["card": card, "got": captions(e.doc.project), "step": e.undo]
}

// What a landing holds a run against, `finishCloud` called with an outcome made here: `heard` is
// the clips with a caption a second after their start, `refused` those the service gave nothing.
func landing(
    _ e: Editor, given: TranscribeSheetController.Scope = .all, heard: [UInt32], refused: [UInt32] = [],
    replace: Bool = false, unkept: [UInt32] = [], report: CloudTranscriber.Report = CloudTranscriber.Report(),
    _ under: () -> Void
) -> [String: Any] {
    guard let sheet = captionSheet(e) else { return ["failed": "no sheet"] }
    if replace {
        guard sheet.replaceCheckbox.isEnabled else { return ["failed": "Replace is off"] }
        sheet.replaceCheckbox.performClick(nil)
    }
    let jobs = sheet.jobs(in: given)
    let inside = e.doc.editedProject.snapshot  // the open nest's, for G15
    let cues = heard.compactMap { id in inside.clip(id) }.map { clip in
        CaptionLayout.Cue(
            start: clip.start + T(1), end: clip.start + T(2), text: "word",
            tag: "clip \(clip.id) at \(String(format: "%.1f", S(clip.start) + 1)) s",
            words: [CaptionCues.Word(text: "word", start: clip.start + T(1), end: clip.start + T(2))],
            size: 40)
    }
    sheet.didStart = true
    sheet.startRun(jobs)
    sheet.showProgress()
    sheet.run?.transcribed = Set(heard.compactMap { inside.clip($0)?.source.mediaID })
    sheet.run?.unkept = Set(unkept)
    under()
    sheet.finishCloud(
        .success(
            Transcriber.Outcome(
                cues: cues,
                problems: refused.map { CaptionLayout.Problem(tag: "clip \($0)", reason: "it was refused") },
                clips: heard)),
        report: report, options: options)
    let card = landedCard(e, sheet)
    if e.window.attachedSheet != nil { _ = press("stopClicked:", sheet) }
    _ = e.closed
    return [
        "card": card, "got": captions(e.doc.project), "step": e.undo,
        "tracks": e.snapshot.tracks.map(\.name),
    ]
}
/// A 10 s clip of A at 0 and one of `other` at `at` on its own track.
func two(_ other: String, at: Double = 0) -> Editor { Editor([file("A.mp4"), file(other)], at: [0, at]) }
// The drive goes before the run lands, nothing edited: what was heard is placed.
row("G10") {
    let away = scratch.appendingPathComponent("away.mp4")
    try? FileManager.default.copyItem(at: file("A.mp4"), to: away)
    let e = Editor([away], at: [2])
    defer { e.end() }
    return landing(e, heard: e.clips) { try? FileManager.default.removeItem(at: away) }
}
// A chosen clip plays 2–4 s of a file that another clip plays whole. That one cut, and the chosen
// one copied: nobody chose the pieces.
row("G11") {
    let e = Editor([file("A.mp4")], at: [0])
    defer { e.end() }
    guard transcribed(e, e.media[0]) else { return ["failed": "no transcript"] }
    let track = e.snapshot.tracks[0].id
    e.edit(.addClip(track: track, media: e.media[0], at: T(20)))
    guard let chosen = e.snapshot.clips.first(where: { $0.start == T(20) })?.id else { return ["failed": "no clip"] }
    e.edit(.trimStart(clip: chosen, to: T(22)))
    e.edit(.trimEnd(clip: chosen, to: T(24)))
    e.doc.selection = [chosen]
    var out = landing(e, given: .selection, heard: [chosen]) {
        e.edit(.split(clips: [e.clips[0]], at: T(1)))
        e.edit(.duplicate(clips: [chosen]))
    }
    // An id used again after an undo is a new clip still: the second half of the chosen clip.
    e.doc.undoManager?.undo()
    e.doc.undoManager?.undo()
    e.doc.undoManager?.undo()
    e.edit(.addMarker(at: T(1)))
    e.doc.selection = [chosen]
    out["again"] = landing(e, given: .selection, heard: [chosen]) {
        e.doc.undoManager?.undo()
        e.edit(.split(clips: [chosen], at: T(23)))
    }
    // The id given back was another clip's of the file.
    while e.undo == "Generate Captions" || e.undo == "Agent" && e.snapshot.clips.count > 2 {
        e.doc.undoManager?.undo()
    }
    e.edit(.addClip(track: track, media: e.media[0], at: T(40)))
    e.edit(.trimEnd(clip: e.snapshot.clips.first { $0.start == T(40) }!.id, to: T(41)))
    let theirs = e.snapshot.clips.first { $0.start == T(40) }!.id
    e.doc.selection = [chosen]
    let reused = landing(e, given: .selection, heard: [chosen]) {
        e.doc.undoManager?.undo()
        e.doc.undoManager?.undo()
        e.edit(.split(clips: [chosen], at: T(23)))
        out["same_id"] = e.snapshot.clip(theirs)?.start == T(23)
    }
    out["reused"] = reused
    return out
}
// Replace, and one of the captioned clips deleted under the run: the old track goes all the same.
// Then with a title put on it: it stays, and the card says so.
row("G12") {
    let e = two("B.mp4", at: 20)
    defer { e.end() }
    var out: [String: Any] = [:]
    out["first"] = landing(e, heard: e.clips) {}
    e.doc.undoManager?.removeAllActions()
    out["replaced"] = landing(e, heard: e.clips, replace: true) { e.edit(.delete(clips: [e.clips[1]])) }
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    out["added"] = landing(e, heard: e.clips, replace: true) {
        if let old = e.snapshot.tracks.first(where: { $0.name == "Captions" }) {
            e.edit(.addTextClip(track: old.id, at: T(40), text: TextPatch(content: "Title")))
        }
    }
    return out
}
// Two files heard, both clips trimmed, one transcript gone: the other's captions land. And with the
// one that was heard deleted, the card gives the refusal, not "no speech".
row("G13") {
    let e = two("B.mp4")
    defer { e.end() }
    guard transcribed(e, e.media[0]) else { return ["failed": "no transcript"] }
    var out: [String: Any] = [:]
    out["lost"] = landing(e, heard: e.clips) {
        e.edit(.trimEnd(clip: e.clips[0], to: T(6)), .trimEnd(clip: e.clips[1], to: T(6)))
    }
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    // The transcript there is an older one the new could not replace: it is not read.
    out["older"] = landing(e, heard: [e.clips[0]], unkept: [e.media[0]]) {
        e.edit(.trimEnd(clip: e.clips[0], to: T(6)))
    }
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    out["refused"] = landing(e, heard: [e.clips[0]], refused: [e.clips[1]]) {
        e.edit(.delete(clips: [e.clips[0]]))
    }
    return out
}

// No room for the captions after a run that owes a delete: the card says both (#766).
row("G14") {
    let e = Editor([file("A.mp4")], at: [0])
    defer { e.end() }
    let track = e.snapshot.tracks[0].id
    var owes = CloudTranscriber.Report()
    owes.uploaded = [
        .init(
            media: e.media[0], speechModelUsed: "universal-3-5-pro", languageCode: nil,
            languageConfidence: nil, audioSeconds: 10, format: .flac, transcriptWritten: true,
            stampWritten: true, remoteDeleted: false)
    ]
    e.doc.performGroupedEdit(
        "Fill", (0..<(4096 - e.snapshot.clips.count)).map {
            .addTextClip(track: track, at: T(20 + Double($0)), duration: T(0.5))
        })
    let filled = e.snapshot.clips.count
    let media = e.snapshot.clips.first { $0.source.mediaID != nil }.map { [$0.id] } ?? []
    var out = landing(e, heard: media, report: owes) {}
    out["filled"] = filled
    out["got"] = e.snapshot.clips.count
    return out
}

row("G15") {
    // A clip in an open nest, the timeline's own clips filling the document.
    let e = Editor([file("A.mp4")], at: [0])
    defer { e.end() }
    e.edit(.nest(clips: e.clips))
    fill(e, tracks: false)
    let (before, total) = (e.doc.project, ShotSplit.clipCount(e.snapshot))
    e.controller.openNest(clipID: e.snapshot.clips.first { $0.source.nestID != nil }!.id)
    spin(0.2)
    var out = landing(e, heard: e.clips) {}
    out["open"] = e.doc.scope != nil && total == 4096
    out["untouched"] = e.doc.project === before
    out["got"] = nil  // the four thousand
    return out
}

// MARK: - E: Export

func exportState(_ sheet: ExportSheetController) -> [String: Any] {
    [
        "sizes": sheet.sizePopup.itemTitles, "size": sheet.sizePopup.titleOfSelectedItem ?? "",
        "ranges": sheet.rangePopup.numberOfItems, "range": sheet.rangePopup.indexOfSelectedItem,
        "seconds": sheet.resolved.map { S($0.duration) } ?? -1,
        "width": sheet.resolved?.width ?? 0, "readout": sheet.summaryLabel.stringValue,
        "dynamic": walk(sheet.view).contains { $0 === sheet.dynamicRangePopup }
            && !sheet.dynamicRangePopup.isHiddenOrHasHiddenAncestor,
        "on": sheet.exportButton.isEnabled, "queue": sheet.queueButton.isEnabled,
    ]
}
row("E1") {
    let e = Editor([file("A.mp4")], at: [0])
    defer { e.end() }
    e.range(2, 6)
    guard let sheet = e.put(ExportSheetController(editor: e.controller)) else { return ["failed": "no sheet"] }
    pick(sheet.rangePopup, 1)
    let opened = exportState(sheet)
    e.range(3, 5)
    let ranged = exportState(sheet)
    // 720p, picked by name, stays 720p when the canvas grows; the document's own row follows it.
    e.edit(.setCanvas(width: 1920, height: 1080))
    let grown = exportState(sheet)
    let row = sheet.visibleSizes.firstIndex { $0.id == "720p" } ?? -1
    if row >= 0 { pick(sheet.sizePopup, row) }
    e.edit(.setCanvas(width: 3840, height: 2160))
    let kept = exportState(sheet)
    // A custom size half typed is left alone.
    pick(sheet.sizePopup, sheet.visibleSizes.count)
    type("12", in: sheet.widthField)
    e.edit(.setCanvas(width: 1280, height: 720))
    let typed = sheet.widthField.currentEditor()?.string ?? "no editor"
    let custom = sheet.isCustomSize
    e.noRange()
    let cleared = exportState(sheet)
    e.edit(.delete(clips: e.clips))
    let empty = exportState(sheet)
    return [
        "opened": opened, "ranged": ranged, "grown": grown, "kept": kept, "typed": typed,
        "custom": custom, "cleared": cleared, "empty": empty,
    ]
}
row("E2") {
    let e = Editor([file("A.mp4")], at: [0])
    defer { e.end() }
    guard let sheet = e.put(ExportSheetController(editor: e.controller)) else { return ["failed": "no sheet"] }
    let opened = exportState(sheet)
    e.edit(.setCanvas(output: .hlg))
    let hlg = exportState(sheet)
    guard press("cancelClicked:", sheet), e.closed,
        let fresh = e.put(ExportSheetController(editor: e.controller))
    else { return ["failed": "no fresh sheet"] }
    let want = exportState(fresh)
    e.edit(.setCanvas(output: .sdr))
    let sdr = exportState(fresh)
    e.edit(.setCanvas(output: .hlg))
    return ["opened": opened, "hlg": hlg, "want": want, "sdr": sdr, "back": exportState(fresh)]
}
/// Export… pressed with the save panel answered ahead, `under` between the two: the file's seconds
/// and size, or why there is none.
func written(_ name: String, _ under: (Editor) -> Void) -> [String: Any] {
    let e = Editor([file("A.mp4")], at: [0])
    defer { e.end() }
    e.range(2, 6)
    guard let sheet = e.put(ExportSheetController(editor: e.controller)) else { return ["failed": "no sheet"] }
    pick(sheet.rangePopup, 1)
    let url = scratch.appendingPathComponent(name + ".mp4")
    DemoDriver.noteSaveAhead(url)
    guard press("exportClicked:", sheet) else { return ["failed": "Export was off"] }
    under(e)
    let progress = waitUntil(3, {
        e.window.attachedSheet?.contentViewController is ExportProgressSheetController
    })
    guard progress else { return ["written": FileManager.default.fileExists(atPath: url.path)] }
    let done = waitUntil(60, { FileManager.default.fileExists(atPath: url.path) })
    guard done else { return ["failed": "no file"] }
    spin(0.5)
    let asset = AVURLAsset(url: url)
    let size = asset.tracks(withMediaType: .video).first?.naturalSize ?? .zero
    return ["written": true, "seconds": asset.duration.seconds, "width": Int(size.width)]
}
row("E3") {
    [
        "plain": written("plain") { _ in },
        "moved": written("moved") { e in
            e.range(3, 5)
            e.edit(.setCanvas(width: 320, height: 180))
        },
    ]
}
row("E4") { written("cleared") { $0.noRange() } }
row("E5") { written("empty") { e in e.edit(.delete(clips: e.clips)) } }

// MARK: - C: Consolidate Media

row("C1") {
    let e = Editor([file("A.mp4"), file("B.mp4"), file("S.mov"), file("C.mp4")], at: [0, 0, 0, -1])
    defer { e.end() }
    let package = scratch.appendingPathComponent("C1.framejob")
    var saved = false
    e.doc.save(to: package, ofType: ProjectDocument.projectTypeIdentifier, for: .saveAsOperation) {
        saved = $0 == nil
    }
    guard waitUntil(20, { saved }), let plan = try? MediaConsolidator.plan(for: e.doc) else {
        return ["failed": "not saved"]
    }
    e.doc.undoManager?.removeAllActions()
    let sheet = ConsolidateProgressSheetController(document: e.doc, plan: plan)
    guard e.put(sheet) != nil else { return ["failed": "no sheet"] }
    // On this same turn, before the copy can land: A relinked, C removed.
    let other = try! MediaImporter.probeBlocking(url: file("D.mp4"))
    e.edit(.relinkMedia(media: e.media[0], path: other.path, bookmark: other.bookmark, probe: other))
    e.edit(.removeMedia(media: e.media[3]))
    waitUntil(20) { walk(sheet.view).contains { ($0 as? NSButton)?.title == "Close" } }
    let inside = ((try? FileManager.default.contentsOfDirectory(
        atPath: package.appendingPathComponent("media").path)) ?? []).sorted()
    let step = e.undo
    let paths = e.snapshot.media.map { URL(fileURLWithPath: $0.path).lastPathComponent }
    let outside = e.snapshot.media.filter { !$0.path.contains("C1.framejob") }.map(\.id) == [e.media[0]]
    let cursor = e.snapshot.media(e.media[2])?.cursor?.path.contains("C1.framejob/media/") ?? false
    var after = false
    e.doc.save(to: package, ofType: ProjectDocument.projectTypeIdentifier, for: .saveOperation) {
        after = $0 == nil
    }
    waitUntil(20) { after }
    return [
        "inside": inside, "paths": paths, "outside": outside, "cursor": cursor, "step": step,
        "card": labels(sheet), "planned": plan.copies.count, "saves": after,
    ]
}

/// A saved project over `files`, its Consolidate sheet up and copying.
func consolidating(_ name: String, _ files: [URL]) -> (Editor, ConsolidateProgressSheetController, URL)? {
    let e = Editor(files, at: files.map { _ in 0 })
    let package = scratch.appendingPathComponent(name + ".framejob")
    var saved = false
    e.doc.save(to: package, ofType: ProjectDocument.projectTypeIdentifier, for: .saveAsOperation) {
        saved = $0 == nil
    }
    guard waitUntil(20, { saved }), let plan = try? MediaConsolidator.plan(for: e.doc) else { return nil }
    let sheet = ConsolidateProgressSheetController(document: e.doc, plan: plan)
    guard e.put(sheet) != nil else { return nil }
    return (e, sheet, package)
}
func copied(_ sheet: NSViewController) -> Bool {
    waitUntil(20) { walk(sheet.view).contains { ($0 as? NSButton)?.title == "Close" } }
}
func media(in package: URL) -> [String] {
    ((try? FileManager.default.contentsOfDirectory(
        atPath: package.appendingPathComponent("media").path)) ?? []).sorted()
}
// Two files of one name, and a file of the second one's planned name put there under the copy, as
// an agent's own consolidation does: it is not written over.
row("C2") {
    let folder = scratch.appendingPathComponent("other", isDirectory: true)
    try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    try? FileManager.default.copyItem(at: file("B.mp4"), to: folder.appendingPathComponent("A.mp4"))
    let e = Editor([file("A.mp4"), folder.appendingPathComponent("A.mp4")], at: [0, 0])
    defer { e.end() }
    let package = scratch.appendingPathComponent("C2.framejob")
    var saved = false
    e.doc.save(to: package, ofType: ProjectDocument.projectTypeIdentifier, for: .saveAsOperation) {
        saved = $0 == nil
    }
    guard waitUntil(20, { saved }), let plan = try? MediaConsolidator.plan(for: e.doc) else {
        return ["failed": "not saved"]
    }
    let theirs = plan.directory.appendingPathComponent("A-2.mp4")
    try? FileManager.default.createDirectory(at: plan.directory, withIntermediateDirectories: true)
    try? Data("theirs".utf8).write(to: theirs)
    let ran = MediaConsolidator.run(plan)
    return [
        "planned": plan.copies.map(\.destination.lastPathComponent),
        "theirs": (try? String(contentsOf: theirs, encoding: .utf8)) ?? "gone",
        "copied": ran.copied, "ops": ran.ops.count, "failures": ran.failures,
    ]
}
// Saved as another project while it copies, and a file relinked: its copy is in neither package.
row("C3") {
    guard let (e, sheet, package) = consolidating("C3", [file("A.mp4"), file("B.mp4")]) else {
        return ["failed": "no sheet"]
    }
    defer { e.end() }
    // The copies land off main; nothing has come back to this turn yet.
    let inside = package.appendingPathComponent("media")
    let there = { (try? FileManager.default.contentsOfDirectory(atPath: inside.path))?.count ?? 0 }
    let limit = Date().addingTimeInterval(10)
    while there() < 2, Date() < limit { usleep(20_000) }
    usleep(200_000)
    let other = scratch.appendingPathComponent("C3-as.framejob")
    e.doc.packageContentsDidChangeOnDisk()
    let error = { () -> Error? in
        do {
            try e.doc.write(to: other, ofType: ProjectDocument.projectTypeIdentifier, for: .saveAsOperation, originalContentsURL: package)
            e.doc.fileURL = other
            return nil
        } catch { return error }
    }()
    let probed = try! MediaImporter.probeBlocking(url: file("D.mp4"))
    e.edit(.relinkMedia(media: e.media[0], path: probed.path, bookmark: probed.bookmark, probe: probed))
    let done = copied(sheet)
    return [
        "error": error.map { "\($0)" } ?? "", "done": done, "first": media(in: package),
        "second": media(in: other), "card": labels(sheet),
        "paths": e.snapshot.media.map { $0.path.contains("C3-as.framejob/media/") },
    ]
}

// MARK: - R: Retime Range

func retime(_ rate: String, _ under: (Editor) -> Void, asked: ((Editor) -> Void)? = nil) -> [String: Any] {
    let e = Editor([file("A.mp4")], at: [2])
    defer { e.end() }
    e.range(4, 8)
    guard let sheet = e.put(RetimeSheetController(document: e.doc, range: (from: T(4), to: T(8))))
    else { return ["failed": "no sheet"] }
    type(rate, in: fields(sheet)[0])
    under(e)
    let step = e.undo
    let pressed = press("applyClicked:", sheet)
    var question = false
    if let asked {
        waitUntil(3) { sheet.view.window?.attachedSheet != nil }
        asked(e)
        question = sheet.view.window.map { answer($0, true) } ?? false
    }
    let closed = e.closed
    return [
        "pressed": pressed, "closed": closed, "question": question, "step": e.undo, "was": step,
        "pieces": e.snapshot.clips.count, "refusals": refusals,
    ]
}
row("R1") {
    var out: [String: Any] = [:]
    for (name, under) in [
        ("plain", { _ in }), ("edited", { $0.edit(.rippleDeleteRange(from: 0, to: T(1))) }),
        ("elsewhere", { e in
            e.edit(.setClip(clips: e.clips, patch: ClipPatch(name: "Named")))
            e.edit(.addMedia(descriptor: try! MediaImporter.probeBlocking(url: file("B.mp4"))))
        }),
        ("ramped", { e in
            e.edit(.addSpeedRamp(
                clip: e.clips[0], shape: .speedDip, rate: 0.5, from: nil, to: nil, curve: nil, hold: nil))
        }),
        ("ranged", { $0.range(5, 8) }),
        ("nested", { e in
            e.edit(.nest(clips: e.clips))
            if let nest = e.snapshot.clips.first { e.controller.enterNest(nest) }
        }),
    ] as [(String, (Editor) -> Void)] {
        refusals = []
        out[name] = retime("2", under)
    }
    refusals = []
    out["asked"] = retime("40", { _ in }, asked: { _ in })
    refusals = []
    out["asked_edited"] = retime("40", { _ in }, asked: { $0.edit(.rippleDeleteRange(from: 0, to: T(1))) })
    return out
}

// MARK: - S: Speed; P: Speed Ramp

func pitch(_ sheet: NSViewController) -> Bool {
    walk(sheet.view).compactMap { $0 as? NSButton }.first { $0.title == "Preserve pitch" }?.state == .on
}
row("S1") {
    let e = Editor([file("A.mp4")], at: [2])
    defer { e.end() }
    guard let sheet = e.put(SpeedSheetController(document: e.doc, clips: e.clips)) else { return ["failed": "no sheet"] }
    let opened = labels(sheet)
    e.edit(.setSpeed(clip: e.clips[0], rate: 2, keepPitch: false))
    let (rate, kept, readout) = (fields(sheet)[0].value, pitch(sheet), labels(sheet))
    // Typed, then the clip changed again: what was typed stays, and Apply applies it.
    type("4", in: fields(sheet)[0])
    e.edit(.setSpeed(clip: e.clips[0], rate: 3))
    let typed = fields(sheet)[0].value
    let pressed = press("applyClicked:", sheet)
    guard e.closed else { return ["failed": "the sheet stayed"] }
    let applied = e.snapshot.clip(e.clips[0])?.speed ?? 0
    let step = e.undo
    // The old rate typed back over a clip that has another now is an edit (#832's "does nothing").
    guard let second = e.put(SpeedSheetController(document: e.doc, clips: e.clips)) else { return ["failed": "no second sheet"] }
    e.edit(.setSpeed(clip: e.clips[0], rate: 1))
    type("4", in: fields(second)[0])
    _ = press("applyClicked:", second)
    _ = e.closed
    let back = e.snapshot.clip(e.clips[0])?.speed ?? 0
    guard e.put(SpeedSheetController(document: e.doc, clips: e.clips)) != nil else { return ["failed": "no third sheet"] }
    e.edit(.delete(clips: e.clips))
    return [
        "opened": opened, "rate": rate, "pitch": kept, "readout": readout, "typed": typed,
        "pressed": pressed, "applied": applied, "step": step, "back": back, "gone": e.closed,
    ]
}
/// ×40 asked about, `under` while the question is up, then Set Speed.
func askedSpeed(_ under: (Editor) -> Void) -> [String: Any] {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [2, 2])
    defer { e.end() }
    guard let sheet = e.put(SpeedSheetController(document: e.doc, clips: e.clips)) else { return ["failed": "no sheet"] }
    type("40", in: fields(sheet)[0])
    guard press("applyClicked:", sheet), let host = sheet.view.window,
        waitUntil(3, { host.attachedSheet != nil })
    else { return ["failed": "no question"] }
    under(e)
    _ = answer(host, true)
    spin(0.5)
    return [
        "speeds": e.snapshot.clips.map(\.speed),
        "up": e.window.attachedSheet?.contentViewController === sheet,
        "step": e.undo, "readout": labels(sheet),
    ]
}
// The last clip gone while the question is up: the sheet closes once it is answered, either way.
row("S3") {
    var out: [String: Any] = [:]
    for (name, first) in [("set", true), ("cancel", false)] {
        for ramp in [false, true] {
            let e = Editor([file("A.mp4")], at: [2])
            defer { e.end() }
            // Short, so a burst to ×20 has the footage it reads.
            if ramp { e.edit(.trimEnd(clip: e.clips[0], to: T(2.2))) }
            let sheet: NSViewController = ramp
                ? SpeedRampSheetController(document: e.doc, clip: e.clips[0])
                : SpeedSheetController(document: e.doc, clips: e.clips)
            guard e.put(sheet) != nil else { return ["failed": "no sheet"] }
            if ramp { pick(walk(sheet.view).compactMap { $0 as? NSPopUpButton }.first { !$0.pullsDown }!, 3) }
            type("20", in: fields(sheet)[0])
            guard press("applyClicked:", sheet), let host = sheet.view.window,
                waitUntil(3, { host.attachedSheet != nil })
            else { return ["failed": "no question \(name) \(ramp): \(labels(sheet))"] }
            e.edit(.delete(clips: e.clips))
            _ = answer(host, first)
            out[name + (ramp ? "_ramp" : "")] = e.closed
        }
    }
    // Half typed over the clip's own rate: another rate for the clip does not write over it.
    let e = Editor([file("A.mp4")], at: [2])
    defer { e.end() }
    guard let sheet = e.put(SpeedSheetController(document: e.doc, clips: e.clips)) else { return ["failed": "no sheet"] }
    type("1", in: fields(sheet)[0])
    e.edit(.setSpeed(clip: e.clips[0], rate: 2))
    out["typed"] = fields(sheet)[0].currentEditor()?.string ?? "no editor"
    return out
}
row("S2") {
    [
        "plain": askedSpeed { _ in }, "elsewhere": askedSpeed { $0.edit(.addMarker(at: T(1))) },
        "fewer": askedSpeed { e in e.edit(.delete(clips: [e.clips[1]])) },
    ]
}
row("P1") {
    let e = Editor([file("A.mp4")], at: [2])
    defer { e.end() }
    e.edit(.trimEnd(clip: e.clips[0], to: T(9)))
    e.doc.undoManager?.removeAllActions()
    e.range(5, 7)
    guard let sheet = e.put(SpeedRampSheetController(document: e.doc, clip: e.clips[0])) else { return ["failed": "no sheet"] }
    let opened = labels(sheet)
    // Two seconds off the front: the clip begins at 4 s, the range still lies on its footage.
    e.edit(.trimStart(clip: e.clips[0], to: T(4)))
    let trimmed = labels(sheet)
    let pressed = press("applyClicked:", sheet)
    guard e.closed else { return ["failed": "the sheet stayed"] }
    let clip = e.snapshot.clip(e.clips[0])
    let actions = (clip?.actions ?? []).sorted { $0.start < $1.start }
    let span = [
        (actions.first?.start ?? 0) + (clip?.start ?? 0),
        (actions.last.map { $0.start + $0.duration } ?? 0) + (clip?.start ?? 0),
    ].map(S)
    guard e.put(SpeedRampSheetController(document: e.doc, clip: e.clips[0])) != nil else { return ["failed": "no second sheet"] }
    e.edit(.delete(clips: e.clips))
    return ["opened": opened, "trimmed": trimmed, "pressed": pressed, "span": span, "gone": e.closed]
}

// MARK: - M: Missing media

row("M1") {
    let e = Editor([file("A.mp4"), file("B.mp4"), file("D.mp4")], at: [0, 0, 0])
    defer { e.end() }
    let nowhere = "/nowhere/sheet-edits/"
    for (index, id) in e.media.enumerated() { e.edit(.relinkMedia(media: id, path: nowhere + "\(index).mp4")) }
    e.doc.undoManager?.removeAllActions()
    guard let sheet = e.put(RelinkSheetController(document: e.doc)) else { return ["failed": "no sheet"] }
    let opened = labels(sheet)
    sheet.chose(file("C.mp4"), for: e.media[0])
    // The first is found by an agent, the second is pointed at another file that is not there.
    e.edit(.relinkMedia(media: e.media[0], path: file("A.mp4").path))
    e.edit(.relinkMedia(media: e.media[1], path: nowhere + "elsewhere.mp4"))
    let after = labels(sheet)
    let off = !press("applyClicked:", sheet)
    e.edit(.relinkMedia(media: e.media[1], path: file("B.mp4").path))
    e.edit(.removeMedia(media: e.media[2], withClips: true))
    return [
        "opened": opened, "after": after, "off": off, "closed": e.closed,
        "first": e.snapshot.media(e.media[0])?.path == file("A.mp4").path,
    ]
}
// A relink chosen here, the same media relinked by an agent while the file is read.
row("M2") {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0])
    defer { e.end() }
    e.doc.relinkMedia([(media: e.media[0], url: file("C.mp4")), (media: e.media[1], url: file("D.mp4"))])
    e.edit(.relinkMedia(media: e.media[0], path: file("S.mov").path))
    let landed = waitUntil(20) { e.snapshot.media(e.media[1])?.path == file("D.mp4").path }
    waitUntil(5) { e.window.attachedSheet != nil }
    let alert = e.window.attachedSheet?.contentView.map {
        walk($0).compactMap { ($0 as? NSTextField)?.stringValue }.joined(separator: " | ")
    } ?? "none"
    return [
        "landed": landed, "kept": e.snapshot.media(e.media[0])?.path == file("S.mov").path,
        "alert": alert,
    ]
}

// Two choices for one media, the second made while the first is read: the second wins, no alert.
row("M3") {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0])
    defer { e.end() }
    e.doc.relinkMedia([(media: e.media[0], url: file("C.mp4"))])
    e.doc.relinkMedia([(media: e.media[0], url: file("D.mp4"))])
    let landed = waitUntil(20) { e.snapshot.media(e.media[0])?.path == file("D.mp4").path }
    spin(1)
    // A first choice in a longer list, landing after the second, does not write over it.
    e.doc.relinkMedia([(media: e.media[0], url: file("A.mp4")), (media: e.media[1], url: file("S.mov"))])
    e.doc.relinkMedia([(media: e.media[0], url: file("C.mp4"))])
    let listed = waitUntil(20) { e.snapshot.media(e.media[1])?.path == file("S.mov").path }
    let later = e.snapshot.media(e.media[0])?.path == file("C.mp4").path
    spin(1)
    let alone = e.window.attachedSheet == nil && listed && later
    // An agent's relink after them still overtakes a third.
    e.doc.relinkMedia([(media: e.media[0], url: file("D.mp4"))])
    e.edit(.relinkMedia(media: e.media[0], path: file("B.mp4").path))
    waitUntil(5) { e.window.attachedSheet != nil }
    return [
        "landed": landed, "alone": alone, "alert": e.window.attachedSheet != nil,
        "kept": e.snapshot.media(e.media[0])?.path == file("B.mp4").path,
    ]
}

// MARK: - A, T, W, F: the planning sheets, against a fresh one over the edited project

func summary(_ sheet: NSViewController, _ id: String) -> String {
    let label = walk(sheet.view).compactMap { $0 as? NSTextField }
        .first { $0.accessibilityIdentifier() == id }
    waitUntil(5) { label.map { !$0.stringValue.hasSuffix("…") } ?? true }
    return label?.stringValue ?? "none"
}
func planning<S: NSViewController>(
    _ e: Editor, _ id: String, _ make: () -> S, _ unders: [(String, () -> Void)]
) -> [String: Any] {
    guard let sheet = e.put(make()) else { return ["failed": "no sheet"] }
    var out: [String: Any] = ["opened": summary(sheet, id)]
    var shown: [String] = []
    for (_, under) in unders {
        under()
        shown.append(summary(sheet, id))
    }
    out["shown"] = shown
    _ = press("cancelClicked:", sheet)
    guard e.closed else { return ["failed": "the sheet stayed"] }
    // The same edits taken back and made again, a fresh sheet after each.
    var want: [String] = []
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    for (_, under) in unders {
        under()
        guard let fresh = e.put(make()) else { return ["failed": "no fresh sheet"] }
        want.append(summary(fresh, id))
        _ = press("cancelClicked:", fresh)
        guard e.closed else { return ["failed": "a fresh sheet stayed"] }
    }
    out["want"] = want
    return out
}
func cursorEditor() -> Editor {
    let e = Editor([file("S.mov"), file("A.mp4")], at: [0, 0], canvas: (640, 360))
    // Speed Up Typing waits for A's speech, which a busy Mac can take longer over than a row does.
    e.doc.generateCaches()
    waitUntil(60) {
        e.doc.cacheDirectory.map { MediaImporter.loadSpeech(for: e.media[1], in: $0) != nil } ?? false
    }
    return e
}
func otherCursor(_ e: Editor) -> ReelOp {
    .setMediaCursor(media: e.media[0], cursor: MediaCursor(path: file("T.fjcursor").path, inPicture: false))
}
row("A1") {
    let e = cursorEditor()
    defer { e.end() }
    var out = planning(
        e, "autozoom.summary", { AutoZoomSheetController(document: e.doc, clips: [e.clips[0]]) },
        [
            ("trim", { e.edit(.trimEnd(clip: e.clips[0], to: T(8))) }),
            ("cursor", { e.edit(otherCursor(e)) }),
            ("gone", { e.edit(.delete(clips: [e.clips[0]])) }),
        ])
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    // A person's own Zoom on typing is left as it was set.
    guard let sheet = e.put(AutoZoomSheetController(document: e.doc, clips: [e.clips[0]])) else { return ["failed": "no sheet"] }
    _ = summary(sheet, "autozoom.summary")
    let box = walk(sheet.view).compactMap { $0 as? NSButton }.first { $0.title == "Zoom on typing" }
    let (typing, live) = (box?.state == .on, box?.isEnabled == true)
    if let box { box.performClick(nil) }
    e.edit(.addMarker(at: T(1)))
    out["typing"] = [typing, live, box?.state == .off]
    let pressed = press("zoomClicked:", sheet)
    out["pressed"] = pressed && e.closed && e.undo == "Auto Zoom"
    return out
}
row("T1") {
    let e = cursorEditor()
    defer { e.end() }
    let made = { SpeedUpTypingSheetController(document: e.doc, clips: [e.clips[0]]) }
    var out = planning(
        e, "speeduptyping.summary", made,
        [
            ("trim", { e.edit(.trimEnd(clip: e.clips[0], to: T(12))) }),
            ("cursor", { e.edit(otherCursor(e)) }),
            ("gone", { e.edit(.delete(clips: [e.clips[0]])) }),
        ])
    while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
    guard let sheet = e.put(made()) else { return ["failed": "no sheet"] }
    _ = summary(sheet, "speeduptyping.summary")
    out["pressed"] = press("applyClicked:", sheet) && e.closed && e.undo == "Speed Up Typing"
    return out
}
row("W1") {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0])
    defer { e.end() }
    e.doc.generateCaches()
    guard let cache = e.doc.cacheDirectory,
        waitUntil(60, {
            e.media.allSatisfy { MediaImporter.loadLoudness(for: $0, in: cache) != nil
                && MediaImporter.loadSpeech(for: $0, in: cache) != nil }
        })
    else { return ["failed": "no caches"] }
    spin(0.3)
    let made = { () -> SwitchSpeakerSheetController in
        e.doc.selection = Set(e.clips)
        return SwitchSpeakerSheetController(document: e.doc)
    }
    guard let sheet = e.put(made()) else { return ["failed": "no sheet"] }
    let opened = summary(sheet, "switchspeaker.summary")
    // Another selection under the sheet is no matter; a camera cut short is.
    e.doc.selection = []
    e.controller.viewStateDidChange()
    let unselected = summary(sheet, "switchspeaker.summary")
    e.edit(.rippleDeleteRange(from: T(2), to: T(3)), .trimStart(clip: e.clips[1], to: T(1)))
    let cut = summary(sheet, "switchspeaker.summary")
    e.edit(.delete(clips: e.clips + e.snapshot.clips.map(\.id).filter { !e.clips.contains($0) }))
    let gone = summary(sheet, "switchspeaker.summary")
    let off = !press("switchClicked:", sheet)
    _ = press("cancelClicked:", sheet)
    guard e.closed else { return ["failed": "the sheet stayed"] }
    e.doc.undoManager?.undo()
    guard let fresh = e.put(made()) else { return ["failed": "no fresh sheet"] }
    return [
        "opened": opened, "unselected": unselected, "cut": cut, "gone": gone, "off": off,
        "want": summary(fresh, "switchspeaker.summary"),
    ]
}
/// Tracks, or clips, to the document's limit, on the timeline.
func fill(_ e: Editor, tracks: Bool) {
    let nests = e.snapshot.nests
    if tracks {
        let have = e.snapshot.tracks.count + nests.reduce(0) { $0 + $1.tracks.count }
        e.doc.performGroupedEdit("Agent", (0..<(64 - have)).map { _ in .addTrack(index: 0) })
        return
    }
    e.edit(.addTrack(index: 0))
    let track = e.snapshot.tracks[0].id
    e.edit(.addTextClip(track: track, at: T(100), duration: T(1), text: nil))
    var made = [e.snapshot.clips.first { $0.track == track }!.id]
    var left: Int { 4096 - ShotSplit.clipCount(e.snapshot) }
    while left > 0 {
        let known = Set(e.snapshot.clips.map(\.id))
        e.edit(.duplicate(clips: Array(made.prefix(left)), delta: T(Double(made.count)), track: nil))
        made += e.snapshot.clips.map(\.id).filter { !known.contains($0) }.sorted()
    }
}
/// What the sheet says in an open nest of a document at its limit, and with room again.
func atTheLimit(
    _ e: Editor, tracks: Bool, _ id: String, _ button: String, _ make: () -> NSViewController
) -> [String: Any] {
    e.edit(.nest(clips: e.clips))
    fill(e, tracks: tracks)
    let before = e.doc.project
    e.controller.openNest(clipID: e.snapshot.clips.first { $0.source.nestID != nil }!.id)
    spin(0.2)
    var out: [String: Any] = ["open": e.doc.scope != nil]
    for key in ["full", "room"] {
        if key == "room" {
            let spare = tracks ? ReelOp.removeTrack(track: e.snapshot.tracks[0].id)
                : .delete(clips: e.snapshot.clips.filter { $0.source.nestID == nil }.map(\.id))
            e.controller.leaveAllNests(to: 0)
            e.edit(spare)
            e.controller.openNest(clipID: e.snapshot.clips.first { $0.source.nestID != nil }!.id)
            spin(0.2)
        }
        let sheet = make()
        e.controller.presentAsSheet(sheet)
        waitUntil(5) { e.window.attachedSheet?.contentViewController === sheet }
        out[key] = summary(sheet, id)
        out[key + "_on"] = walk(sheet.view).compactMap { $0 as? NSButton }.first { $0.action == NSSelectorFromString(button) }?.isEnabled ?? false
        _ = press("cancelClicked:", sheet)
        guard e.closed else { return ["failed": "the sheet stayed"] }
        if key == "full" { out["untouched"] = e.doc.project === before }
    }
    return out
}
/// Two cameras whose voices come one after the other: caches made, and each voice written by hand
/// over the tones'. False when the caches never came.
func voices(_ e: Editor) -> Bool {
    e.doc.generateCaches()
    guard let cache = e.doc.cacheDirectory,
        waitUntil(60, {
            e.media.allSatisfy { MediaImporter.loadLoudness(for: $0, in: cache) != nil
                && MediaImporter.loadSpeech(for: $0, in: cache) != nil }
        })
    else { return false }
    // Each camera's voice, written by hand over the tones': one after the other.
    for (index, id) in e.media.enumerated() {
        let media = e.snapshot.media(id)!
        let count = MediaSpeech.chunkCount(duration: media.duration)
        let voice: [Float] = (0..<count).map { ($0 < count / 2) == (index == 0) ? 1 : 0 }
        let stamp = MediaImporter.CacheStamp.stamp(for: media, url: e.doc.mediaURLs()[id]!)!
        try! voice.withUnsafeBufferPointer { Data(buffer: $0) }
            .write(to: MediaImporter.speechURL(for: id, in: cache))
        _ = MediaImporter.writeStamp(
            MediaImporter.SpeechStamp(stamp), to: MediaImporter.speechMarkerURL(for: id, in: cache))
        MediaImporter.postCacheChange(media: id, kind: MediaImporter.speechKind)
    }
    spin(0.5)
    return true
}
row("W2") {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0])
    defer { e.end() }
    guard voices(e) else { return ["failed": "no caches"] }
    return atTheLimit(e, tracks: true, "switchspeaker.summary", "switchClicked:") {
        e.doc.selection = Set(e.clips)
        return SwitchSpeakerSheetController(document: e.doc)
    }
}
/// Whether the timeline shows what the document holds selected.
func shownSelected(_ e: Editor) -> [String: Any] {
    ["count": e.doc.selection.count, "timeline": e.controller.timeline!.selection == e.doc.selection,
     "clips": e.snapshot.clips.count]
}
row("W3") {
    // The cameras selected and cut at both ends of the range: their new pieces join the selection
    // (SW-23 (f)), and the window shows it (#769).
    var out: [String: Any] = [:]
    for door in ["sheet", "tool"] {
        let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0])
        defer { e.end() }
        guard voices(e) else { return ["failed": "no caches"] }
        e.doc.selection = Set(e.clips)
        e.range(2, 8)
        if door == "sheet" {
            let sheet = SwitchSpeakerSheetController(document: e.doc)
            e.controller.presentAsSheet(sheet)
            waitUntil(5) { e.window.attachedSheet?.contentViewController === sheet }
            _ = press("switchClicked:", sheet)
            guard e.closed else { return ["failed": "the sheet stayed"] }
        } else {
            NSDocumentController.shared.addDocument(e.doc)
            var answer = "", done = false
            Thread.detachNewThread {
                let got = AgentServer.shared.execute(tool: "switch_by_speaker", argumentsJSON: "{}")
                DispatchQueue.main.async { (answer, done) = (got, true) }
            }
            waitUntil(30) { done }
            out["answer"] = String(answer.prefix(400))
        }
        spin(0.2)
        out[door] = shownSelected(e)
    }
    return out
}
row("T2") {
    let e = cursorEditor()
    defer { e.end() }
    return atTheLimit(e, tracks: false, "speeduptyping.summary", "applyClicked:") {
        SpeedUpTypingSheetController(document: e.doc, clips: [e.clips[0]])
    }
}
row("F1") {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0], canvas: (360, 640))
    defer { e.end() }
    var out: [String: Any] = [:]
    // Center reads no analysis, so it plans at once; Subject says what is to be analysed.
    for (name, follow) in [("center", 4), ("subject", 0)] {
        while e.doc.undoManager?.canUndo == true { e.doc.undoManager?.undo() }
        out[name] = planning(
            e, "follow.summary",
            {
                let sheet = FollowSubjectSheetController(document: e.doc, clips: e.clips) { _, _ in }
                if let popup = walk(sheet.view).compactMap({ $0 as? NSPopUpButton }).first {
                    pick(popup, follow)
                }
                return sheet
            },
            [
                ("one", { e.edit(.delete(clips: [e.clips[1]])) }),
                ("none", { e.edit(.delete(clips: [e.clips[0]])) }),
            ])
    }
    return out
}

// A clip gone before Follow, with the analysis still to make: the other is framed.
row("F2") {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0], canvas: (360, 640))
    defer { e.end() }
    e.edit(.trimEnd(clip: e.clips[0], to: T(1)))
    e.doc.selection = Set(e.clips)
    e.controller.showFollowSubjectSheet(nil)
    guard let sheet = e.up(FollowSubjectSheetController.self) else { return ["failed": "no sheet"] }
    e.edit(.delete(clips: [e.clips[1]]))
    guard press("followClicked:", sheet) else { return ["failed": "Follow was off: \(labels(sheet))"] }
    waitUntil(90) { e.undo == "Follow Subject" || !refusals.isEmpty }
    return ["step": e.undo]
}

// MARK: - Q: the two questions

func removal(_ under: (Editor) -> Void, _ ask: (Editor) -> Void) -> [String: Any] {
    let e = Editor([file("A.mp4"), file("B.mp4")], at: [0, 0])
    defer { e.end() }
    ask(e)
    guard waitUntil(3, { e.window.attachedSheet != nil }) else { return ["failed": "no question"] }
    under(e)
    _ = answer(e.window, true)
    spin(0.3)
    return [
        "tracks": e.snapshot.tracks.count, "media": e.snapshot.media.count,
        "clips": e.snapshot.clips.count, "step": e.undo, "refusals": refusals,
    ]
}
row("Q1") {
    let ask: (Editor) -> Void = { e in e.controller.removeTrackCommand(e.snapshot.tracks[0].id) }
    var out: [String: Any] = [:]
    for (name, under) in [
        ("plain", { _ in }), ("elsewhere", { $0.edit(.addMarker(at: T(1))) }),
        ("more", { e in e.edit(.addClip(track: e.snapshot.tracks[0].id, media: e.media[1], at: T(20))) }),
        ("gone", { e in e.edit(.removeTrack(track: e.snapshot.tracks[0].id, withClips: true)) }),
    ] as [(String, (Editor) -> Void)] {
        refusals = []
        out[name] = removal(under, ask)
    }
    return out
}
row("Q2") {
    let ask: (Editor) -> Void = { e in
        e.controller.inspector?.select(.media)
        spin(0.2)
        walk(e.controller.inspector!.view).compactMap { $0 as? MediaPane }.first?.remove(e.media[0])
    }
    var out: [String: Any] = [:]
    for (name, under) in [
        ("plain", { _ in }), ("elsewhere", { $0.edit(.addMarker(at: T(1))) }),
        ("more", { e in e.edit(.addClip(track: e.snapshot.tracks[0].id, media: e.media[0], at: T(20))) }),
        ("gone", { e in e.edit(.removeMedia(media: e.media[0], withClips: true)) }),
    ] as [(String, (Editor) -> Void)] {
        refusals = []
        out[name] = removal(under, ask)
    }
    return out
}
exit(0)
