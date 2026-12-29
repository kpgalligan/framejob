#!/usr/bin/env python3
"""A sheet or a question follows an edit made under it (spec §11 #832).

    python3 tools/proof/sheet_edits_proof.py [--sources DIR] [--only G1,E3,…] [--mutant NAME]

`sheet_edits_probe.swift` is built over `--sources` (this tree's `app/Sources`) with
`swift_build.py` and run in seven processes at the same time, each under a scratch home. It drives
the real sheets over real documents. Prints `<ID> pass|fail — <detail>` per row, then
`scores: N/M`. No app, no network, no key; needs `ffmpeg` for the small clips.

"As fresh" means exactly what a sheet opened after the edit says or places.

G, Generate Captions, from a transcript already in the cache (a word a second):
  G1  3 s cut out of the clip before Generate: the summary and the captions as fresh.
  G2  the gap before the clip closed under the run: the captions as fresh, nothing read again.
  G3  the clip cut in the middle under the run: read again with no client, both pieces as fresh.
  G4  the same with the clip chosen under From.
  G5  the canvas doubled under the run: read again, the pages as fresh.
  G6  CONTROL: a marker added under the run: nothing read again.
  G7  the clip deleted, its nest opened, its file relinked to another: nothing placed, no step,
      the card says why. Relinked to a copy of the same file: the captions as fresh.
  G8  the transcript gone when it must be read again: nothing placed, no client, the card says so.
  G9  two files, one refused by the service, both clips cut: the one's captions, the other's reason.
  G10 the file out of reach when the run lands, nothing edited: its captions are placed.
  G11 the run over one chosen clip: a piece of another clip of the file, and a copy of the chosen one,
      get nothing; its own second half does, even with an id an undo gave back.
  G12 Replace, a captioned clip deleted under the run: the old track is replaced; with a title put on
      it, it is kept and the card says so.
  G13 two files, both clips trimmed, one transcript gone: the other's captions land and the card names
      the lost one. An older transcript the new one could not replace is not read. The heard clip deleted, the refused one left: the card gives the refusal.
  G14 no room for the captions after a run that still owes a delete: nothing placed, and the card
      gives the placement's sentence and the delete's (#766).
  G15 a clip in an open nest of a document at its clip limit: nothing placed, and the card says the
      limit (#791).
E, Export:
  E1  the range moved, the canvas grown, a named size kept through it, a half-typed custom size left
      alone, the range cleared, the timeline emptied: the card says each at once.
  E2  the project turned HLG and back: the Dynamic Range row comes and goes, as fresh.
  E3  behind the save panel the range halved and the canvas halved: the file has both. CONTROL: 4 s.
  E4  the range cleared there, E5 the timeline emptied there: no file, and the inspector says why.
C1  Consolidate Media, one file relinked and one removed while it copies: those two are left, their
    copies are gone from the package, the third and its cursor file are in it; the project saves.
C2  a file that took a planned name while it copied is not written over: a failure in the report.
C3  the project saved elsewhere while it copies and a file relinked: its copy is in neither package.
R1  Retime Range on an edited project, another range or another nest: nothing, and it is said; the
    same with the sound question up. CONTROLS: untouched, or a name and an import, it retimes.
S1  Speed: an untouched rate and pitch follow the clip, a typed one stays; no clip left, it closes.
S2  its question, with one of the clips gone meanwhile: nothing, the sheet stays. CONTROLS.
S3  Speed's and Speed Ramp's question with the last clip gone: the sheet closes on either answer; a
    rate half typed is not written over.
P1  Speed Ramp: the clip's front trimmed: the ramp is where the range is; no clip left, it closes.
M1  Missing media: a file found under the sheet loses its row and its choice, one pointed elsewhere
    keeps a row with the new path, the sheet closes with the last.
M2  a relink overtaken while its file is read: the agent's stays, an alert names it, the other lands.
M3  the person's second choice for a media wins over the first, with no alert, whichever lands last.
A1  Auto Zoom, T1 Speed Up Typing (a trim, another cursor file, no clip left), W1 Switch by Speaker
    (another selection, a cut, no clip left), F1 Follow Subject (one clip fewer, none): as fresh.
W2  Switch by Speaker, T2 Speed Up Typing in an open nest of a document at its track or clip limit: the
    sheet says so with its button off, and not once there is room (spec §11 #791).
W3  Switch by Speaker's sheet and its tool, two selected cameras cut at both ends of the range: the
    timeline shows the pieces that joined the selection (spec §11 #769).
F2  Follow Subject with one of two clips gone and the analysis to make: the other is framed.
Q1  Remove Track's question, Q2 Remove Media's, with a clip more, or the thing itself gone: nothing,
    and it is said. CONTROLS: nothing changed, and an edit elsewhere: removed.

Exit: a plain run 0 iff every row passed. A `--mutant` run exits 1 when every row it names failed
(caught), 0 when one passed (survived), 2 when the control could not be performed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import proof_defaults
import swift_build

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "tools/proof/work/sheet-edits"
PROBE = "sheet-edits-probe"
PARTS = ["G1 G2 G3 G4 G5 G13", "G6 G7 G8 G9 C1 G14 G15", "E1 E2 E3 E4 E5 G10 G11", "R1 S1 S2 P1 C2 C3",
         "M1 M2 M3 A1 T1 S3 G12", "W1 F1 Q1 Q2 F2", "W2 T2", "W3"]
ROWS = " ".join(PARTS).split()
BUILD_WALL = 500
RUN_WALL = 170

# name: (the rows it must fail, [(file, before, after), ...])
MUTANTS = {
    "captions-read-once": (["G1"], [
        ("TranscribeSheetController+Landing.swift",
         "        guard !didStart else { return }\n        reread()\n",
         "        guard !didStart else { return }\n")]),
    "captions-never-move": (["G2"], [
        ("TranscribeSheetController+Landing.swift", "by: job.start - heard.job.start, clip:",
         "by: 0, clip:")]),
    "captions-of-a-cut-clip-kept": (["G3", "G4"], [
        ("TranscribeSheetController+Landing.swift",
         "!recut, Self.unplaced(heard.job) == Self.unplaced(job) {", "!recut {")]),
    "pieces-forgotten": (["G3", "G4"], [
        ("TranscribeSheetController+Landing.swift",
         "            first[piece.clip] == nil && (run.there", "            false && (run.there")]),
    "offline-file-forgotten": (["G10"], [
        ("TranscribeSheetController+Landing.swift", "                urls[job.media] = job.source\n", "")]),
    "copies-captioned": (["G11"], [
        ("TranscribeSheetController+Landing.swift",
         "                    && !given.contains { $0.clip == whole.clip && shared($0, piece) > slack }\n",
         "")]),
    "replace-by-the-spans-now": (["G12"], [
        ("TranscribeSheetController+Landing.swift",
         "        guard let run else {\n            return (CaptionLayout",
         "        guard let run, false else {\n            return (CaptionLayout")]),
    "one-lost-all-lost": (["G13"], [
        ("TranscribeSheetController+Landing.swift", "            guard cues.isEmpty else {",
         "            guard cues.isEmpty || run.lost else {")]),
    "nest-captions-untried": (["G15"], [
        ("TranscribeSheetController+Commit.swift", "            try document.tryEdit(plan.ops)\n", "")]),
    "no-room-says-no-more": (["G14"], [
        ("TranscribeSheetController+Commit.swift",
         "            statusLabel.stringValue = ([error.localizedDescription] + cloudLines)\n"
         "                .joined(separator: \"\\n\")\n            statusLabel.textColor = DS.textStrong\n"
         "            return\n        }\n        document.performGroupedEdit",
         "            statusLabel.stringValue = error.localizedDescription\n"
         "            statusLabel.textColor = DS.textStrong\n"
         "            return\n        }\n        document.performGroupedEdit")]),
    "pages-kept": (["G5"], [
        ("TranscribeSheetController+Landing.swift",
         "let recut = pagesRequest != run.pages || captionFrame != run.frame",
         "let recut = false")]),
    "another-file-read": (["G7"], [
        ("TranscribeSheetController+Landing.swift",
         "return document.stillNames(entry) || sameFile(job, as: run.stamps[job.media])",
         "return entry.id == job.media")]),
    "refused-file-read-again": (["G9"], [
        ("TranscribeSheetController+Landing.swift",
         "} else if run.transcribed?.contains(job.media) ?? true {", "} else if true {")]),
    "export-range-once": (["E1", "E3"], [
        ("ExportSheetFollow.swift", "        readRange()\n", "")]),
    "export-not-followed-behind-the-panel": (["E3", "E4"], [
        ("ExportSheetCommit.swift", "        rangeLost = false\n",
         "        rangeLost = false\n        NotificationCenter.default.removeObserver(self)\n")]),
    "lost-range-exports-everything": (["E4"], [
        ("ExportSheetFollow.swift", "            rangeLost = true\n", "")]),
    "export-size-reset": (["E1"], [
        ("ExportSheetFollow.swift", "            applySize(choice)\n", "")]),
    "consolidate-points-back": (["C1"], [
        ("EditorViewController+Consolidate.swift",
         "document.map { MediaConsolidator.landing(ran, of: plan, in: $0) } ?? ran", "ran")]),
    "copies-left-behind": (["C1"], [
        ("MediaConsolidator+Landing.swift",
         "            for place in places { try? FileManager.default.removeItem(atPath: place) }\n",
         "")]),
    "writes-over-a-name": (["C2"], [
        ("MediaConsolidator.swift",
         "            progress?(plan.bytes > 0 ? Double(written) / Double(plan.bytes) : 0, entry.name)\n"
         "            guard !manager.fileExists(atPath: entry.destination.path) else {\n"
         "                failures.append(entry.name + taken)\n                continue\n            }\n"
         "            do {\n                try manager.copyItem(at: entry.source, to: entry.destination)\n"
         "                ops.append(.relinkMedia",
         "            do {\n                try? manager.removeItem(at: entry.destination)\n"
         "                try manager.copyItem(at: entry.source, to: entry.destination)\n"
         "                _ = taken\n                ops.append(.relinkMedia")]),
    "moved-copies-left": (["C3"], [
        ("MediaConsolidator+Landing.swift",
         "[file.path, document.carriedPath(file.path)].compactMap { $0 }", "[file.path]")]),
    "second-choice-loses": (["M3"], [
        ("ProjectDocument+Import.swift", "own($0).map { $0 > number } ?? true", "own($0) != nil || true")]),
    "ids-tell-clips": (["G11"], [
        ("TranscribeSheetController+Landing.swift",
         "(run.there[piece.clip].map { shared($0, piece) } ?? 0) <= 0",
         "run.there[piece.clip] == nil")]),
    "ramp-not-seen": (["R1"], [
        ("RetimeSheetController.swift", "$0.actions.filter { $0.end.speed != nil })", "[])")]),
    "gone-clip-still-followed": (["F2"], [
        ("EditorViewController+FollowSubject.swift",
         "        let targets = FollowSubject.targets(Set(targets), in: document.editedProject)\n", "")]),
    "half-typed-written-over": (["S3"], [
        ("SpeedSheetController.swift",
         "    func controlTextDidChange(_ obj: Notification) {\n        rateTouched = true\n",
         "    func controlTextDidChange(_ obj: Notification) {\n")]),
    "retime-anyway": (["R1"], [
        ("RetimeSheetController.swift", "        guard stands() else { return overtaken(document) }\n",
         "")]),
    "speed-not-followed": (["S1"], [
        ("SpeedSheetController.swift",
         "        if !rateTouched, originalRate != was { rateField.value = originalRate }\n", "")]),
    "question-answers-another-edit": (["R1", "S2"], [
        ("SpeedAudioDrop.swift", "            guard stands() else {", "            guard true else {")]),
    "ramp-span-from-open": (["P1"], [
        ("SpeedRampSheetController.swift",
         "        guard let document, let clip = document.editedProject.snapshot.clip(clip) else { return nil }\n"
         "        return Self.span(of: clip, range: document.inOutRange)\n    }\n",
         "        first\n    }\n    private lazy var first: (from: Ticks, to: Ticks)? = {\n"
         "        guard let document, let clip = document.editedProject.snapshot.clip(clip) else { return nil }\n"
         "        return Self.span(of: clip, range: document.inOutRange)\n    }()\n")]),
    "relink-lands-late": (["M2"], [
        ("ProjectDocument+Import.swift", "let changed = asked.filter { !stillNames($0) }",
         "let changed: [MediaSnapshot] = []")]),
    "found-file-keeps-its-choice": (["M1"], [
        ("RelinkSheetController.swift", "            replacements[entry.id] = nil\n", "")]),
    "cursor-file-read-once": (["A1", "T1"], [
        ("AutoZoomSheetController.swift", "        if now == files {", "        if tracks != nil {"),
        ("SpeedUpTypingSheetController.swift", "        if now == files {",
         "        if tracks != nil {")]),
    "switch-follows-the-selection": (["W1"], [
        ("SwitchSpeakerSheetController.swift",
         "            from: document, clips: chosen, pairing: chosenPairing,",
         "            from: document, clips: nil, pairing: chosenPairing,")]),
    "nest-switch-untried": (["W2"], [
        ("SwitchSpeakerSheetController.swift", "                    try document.tryEdit(edit.ops)\n", "")]),
    "speaker-sheet-undrawn": (["W3"], [
        ("SwitchSpeakerSheetController.swift", "        document.selectAfterEdit(edit.selection)\n",
         "        document.selection = edit.selection\n")]),
    "speaker-tool-undrawn": (["W3"], [
        ("AgentServer+Switch.swift", "            document.selectAfterEdit(edit.selection)\n",
         "            document.selection = edit.selection\n")]),
    "nest-typing-untried": (["T2"], [
        ("SpeedUpTypingSheetController.swift",
         "                try document.tryEdit(speechOps + plan.ops)\n", "")]),
    "follow-asks-once": (["F1"], [
        ("FollowSubjectSheetController.swift", "        if asked, !finished { ask() }\n", "")]),
    "removes-what-was-not-counted": (["Q1", "Q2"], [
        ("EditorViewController+Timeline.swift",
         "                Set(now.clips(onTrack: track.id).map(\\.id)) == Set(clips.map(\\.id))\n",
         "                true\n"),
        ("MediaPaneCommands.swift",
         "                Set(now.clipsUsing(media).map(\\.id)) == Set(users.map(\\.id)),\n", "")]),
}


def fixtures():
    """The small clips and cursor files, made once."""
    folder = WORK / "fixtures"
    done = folder / "made-2"
    if done.exists():
        return folder
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    def clip(name, picture, tone, seconds=10):
        sound = (["-f", "lavfi", "-i", f"sine=frequency={tone}:duration={seconds}:sample_rate=48000",
                  "-c:a", "aac"] if tone else [])
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
             f"{picture}=size=640x360:rate=30:duration={seconds}", *sound, "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-preset", "ultrafast", str(folder / name)], check=True)

    for name, picture, tone in [("A.mp4", "testsrc", 440), ("B.mp4", "testsrc2", 330),
                                ("C.mp4", "smptebars", 220), ("D.mp4", "rgbtestsrc", 550)]:
        clip(name, picture, tone)
    clip("S.mov", "testsrc", None, 20)
    (folder / "S.fjcursor").write_text(json.dumps(cursor(
        [(2, 320, 180), (5, 560, 180), (15, 200, 150)], [8, 9.75, 14, 17])))
    (folder / "T.fjcursor").write_text(json.dumps(cursor([(3, 100, 100)], [2, 6])))
    done.write_text("")
    return folder


def cursor(clicks, typing, size=(640, 360)):
    """A v1 cursor file: down clicks at (seconds, px x, px y), and typing over [from, to, …]."""
    w, h = size
    n = len(clicks)
    typed = []
    for start, end in zip(typing[0::2], typing[1::2]):
        typed += [int((start + 0.25 * k) * 1e6) for k in range(int((end - start) / 0.25) + 1)]
    return {
        "format": "framejob-cursor", "version": 1, "in_picture": False, "source": "display",
        "display_id": 1, "source_frame": [0, 0, w * 50, h * 50], "point_size": [w * 50, h * 50],
        "pixels_per_point": 2.0, "content_size": [w, h], "movie_size": [w, h],
        "anchor": "e2", "anchor_host_us": 1000, "cursor_image": "none",
        "moves": {"t": [0], "x": [w * 25], "y": [h * 25]},
        "images": [], "image_changes": {"t": [], "id": []}, "hidden": {"from": [], "to": []},
        "clicks": {"t": [int(c[0] * 1e6) for c in clicks], "button": [0] * n, "down": [1] * n,
                   "x": [int(c[1] * 50) for c in clicks], "y": [int(c[2] * 50) for c in clicks],
                   "count": [1] * n},
        "scrolls": {"t": [], "x": [], "y": [], "dx": [], "dy": []},
        "geometry": [{"t": 0, "screen_rect": [0, 0, w * 50, h * 50],
                      "content_rect": [0, 0, w * 50, h * 50], "content_scale": 1.0,
                      "scale_factor": 2.0}],
        "dirty": {"t": [], "x": [], "y": [], "w": [], "h": []},
        "keys": {"shortcut": {"t": [], "keys": [], "code": []}, "typed": {"t": typed}},
    }


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(ROOT / "tools/proof/sheet_edits_probe.swift", entry)
    swift = sorted(str(p) for p in sources.glob("*.swift") if p.name != "main.swift")
    if len(swift) < 100:
        return None, "app source set incomplete"
    try:
        swift_build.build(sources=swift + [entry], output=here / PROBE,
                          defines=["FRAMEJOB_DEV_TOOLS"], timeout=BUILD_WALL)
    except swift_build.SwiftBuildFailed as error:
        return None, str(error)[:900]
    # `SileroVAD` finds its model beside a binary that is in no app bundle.
    shutil.copytree(ROOT / "app/Resources/Models", here / "Models", dirs_exist_ok=True)
    metallib = ROOT / "build/Build/Products/Release/Frame Job.app/Contents/Resources/default.metallib"
    if not metallib.exists():
        return None, "no default.metallib: run make app first (E3 composes frames)"
    shutil.copyfile(metallib, here / "default.metallib")
    return here / PROBE, None


def mutate(sources, name, dest):
    """A copy of `sources` with the mutant's edits; the reason when a `before` is not there once."""
    shutil.copytree(sources, dest)
    for file, before, after in MUTANTS[name][1]:
        path = dest / file
        text = path.read_text() if path.exists() else ""
        if text.count(before) != 1:
            return f"{file}: `{before}` found {text.count(before)} times"
        path.write_text(text.replace(before, after))
    return None


def run(binary, here, rows):
    """({row: what the probe printed}, why not or None), the rows run in up to seven processes."""
    made = fixtures()

    def part(given):
        folder = here / f"run-{given[0]}"
        home = folder / "home"
        home.mkdir(parents=True, exist_ok=True)
        try:
            done = subprocess.run(
                [str(binary), str(folder), str(made), ",".join(given), "-RCDevDemoDriver", "YES"],
                env={**os.environ, "CFFIXED_USER_HOME": str(home)}, capture_output=True, text=True,
                timeout=RUN_WALL)
        except subprocess.TimeoutExpired as late:
            out = (late.stdout or b"").decode() if isinstance(late.stdout, bytes) else late.stdout or ""
            return [json.loads(x) for x in out.splitlines() if x.startswith("{")], (
                f"{given}: no answer within {RUN_WALL} s")
        why = None if done.returncode == 0 else (
            f"{given}: exit {done.returncode}: {done.stderr[-400:]}")
        return [json.loads(x) for x in done.stdout.splitlines() if x.startswith("{")], why

    parts = [p for p in ([r for r in part.split() if r in rows] for part in PARTS) if p]
    with ThreadPoolExecutor(7) as pool:
        answers = list(pool.map(part, parts))
    left = proof_defaults.remove_domain(PROBE)
    if left:
        print(f"  the probe's defaults domain: {left}")
    found = {line["row"]: line for lines, _ in answers for line in lines}
    return found, "; ".join(why for _, why in answers if why) or None


def placed(x, again):
    """A run that landed: a clean card, one step, no client, and the fresh sheet's captions."""
    return (x["card"] == x["fresh_card"] == "closed" and x["step"] == "Generate Captions"
            and not x["client"] and x["again"] is again and len(x["got"]) >= 1
            and x["got"] == x["want"])


def nothing(x, why):
    return why in x["card"] and x["got"] == [] and x["step"] != "Generate Captions" and not x["client"]


def said(x, op):
    return len(x["refusals"]) == 1 and x["refusals"][0].startswith(op + ": ") \
        and "nothing" in x["refusals"][0]


def fresh(x, count):
    """Every summary as a fresh sheet's, and each edit moved it."""
    seen = [x["opened"], *x["shown"]]
    return len(x["shown"]) == count and x["shown"] == x["want"] \
        and all(a != b for a, b in zip(seen, seen[1:]))


def follows(x):
    return fresh(x, 2) and "no longer on the timeline" in x["shown"][1]


def limited(x, why):
    """The limit's sentence with the button off in the full document's nest, and neither with room."""
    return (x["open"] and x["untouched"] and why in x["full"] and not x["full_on"]
            and "too many" not in x["room"] and x["room_on"])


JUDGES = {
    "G1": lambda x: placed(x, False) and x["summary"] == x["fresh_summary"],
    "G2": lambda x: placed(x, False) and x["given"] == 1,
    "G3": lambda x: placed(x, True),
    "G4": lambda x: placed(x, True) and x["given"] == 1,
    "G5": lambda x: placed(x, True) and x["got"][0].endswith(" 54.0"),
    "G6": lambda x: placed(x, False),
    "G7": lambda x: nothing(x["gone"], "Every clip that was transcribed") and nothing(x["nest"], "out of a nest")
    and nothing(x["other"], "Every clip that was transcribed") and placed(x["moved"], False),
    "G8": lambda x: "could not be kept to read again" in x["card"] and not x["client"] and x["got"] == [],
    "G9": lambda x: "it was refused" in x["card"] and len(x["got"]) >= 1
    and x["step"] == "Generate Captions",
    "G10": lambda x: x["card"] == "closed" and len(x["got"]) == 1 and x["got"][0].startswith("3.0+"),
    "G11": lambda x: x["card"] == "closed" and len(x["got"]) == 1 and x["got"][0].startswith("23.0+")
    and x["again"]["card"] == "closed" and len(x["again"]["got"]) == 2 and x["same_id"]
    and x["reused"]["card"] == "closed" and len(x["reused"]["got"]) == 2,
    "G12": lambda x: x["first"]["tracks"].count("Captions") == 1 and len(x["first"]["got"]) == 2
    and len(x["replaced"]["got"]) == 1 and "Captions 2" not in x["replaced"]["tracks"]
    and x["replaced"]["card"] == "closed" and "Captions 2" in x["added"]["tracks"]
    and "was added to it meanwhile" in x["added"]["card"],
    "G13": lambda x: x["lost"]["step"] == "Generate Captions" and len(x["lost"]["got"]) >= 5
    and x["lost"]["card"].count("could not be kept to read again") == 1
    and "could not be kept to read again" in x["older"]["card"] and x["older"]["got"] == []
    and "it was refused" in x["refused"]["card"] and x["refused"]["got"] == [],
    "G15": lambda x: x["open"] and x["untouched"]
    and "too many clips: 4097 (max 4096)" in x["card"] and "added" not in x["card"],
    "G14": lambda x: x["filled"] == x["got"] == 4096 and x["step"] == "Fill" and "room for" in x["card"]
    and "AssemblyAI has not confirmed deleting the transcript of “A.mp4”" in x["card"],
    "E1": lambda x: x["opened"]["seconds"] == 4 and x["ranged"]["seconds"] == 2
    and x["ranged"]["range"] == 1 and x["grown"]["width"] == 1920
    and x["kept"]["size"].startswith("720p") and x["kept"]["width"] == 1280
    and x["typed"] == "12" and x["custom"] and x["cleared"]["range"] == 0
    and x["cleared"]["ranges"] == 1 and not x["empty"]["on"] and not x["empty"]["queue"],
    "E2": lambda x: not x["opened"]["dynamic"] and x["hlg"]["dynamic"] and x["hlg"] == x["want"]
    and not x["sdr"]["dynamic"] and x["back"] == x["want"],
    "E3": lambda x: x["plain"]["written"] and abs(x["plain"]["seconds"] - 4) < 0.1
    and x["plain"]["width"] == 640 and x["moved"]["written"]
    and abs(x["moved"]["seconds"] - 2) < 0.1 and x["moved"]["width"] == 320,
    "E4": lambda x: x.get("written") is False and said(x, "export") and "range" in x["refusals"][0],
    "E5": lambda x: x.get("written") is False and said(x, "export") and "emptied" in x["refusals"][0],
    "C1": lambda x: x["planned"] == 4 and x["inside"] == ["B.mp4", "S.fjcursor", "S.mov"]
    and x["paths"] == ["D.mp4", "B.mp4", "S.mov"] and x["outside"] and x["cursor"]
    and x["step"] == "Consolidate Media" and "2 files were relinked or removed" in x["card"]
    and x["saves"],
    "C2": lambda x: x["planned"] == ["A.mp4", "A-2.mp4"] and x["theirs"] == "theirs"
    and x["copied"] == 1 and x["ops"] == 1 and len(x["failures"]) == 1
    and "took its name" in x["failures"][0],
    "C3": lambda x: x["error"] == "" and x["done"] and x["first"] == x["second"] == ["B.mp4"]
    and x["paths"] == [False, True] and "Copied 1 file " in x["card"],
    "R1": lambda x: x["plain"]["step"] == "Retime Range" and x["plain"]["closed"]
    and x["elsewhere"]["step"] == "Retime Range"
    and all(x[k]["closed"] and x[k]["step"] == x[k]["was"] and said(x[k], "retime_range")
            for k in ["edited", "ramped", "ranged", "nested"])
    and x["asked"]["question"] and x["asked"]["step"] == "Retime Range"
    and x["asked_edited"]["question"] and x["asked_edited"]["closed"]
    and x["asked_edited"]["step"] == "Agent" and said(x["asked_edited"], "retime_range"),
    "S1": lambda x: x["rate"] == 2 and not x["pitch"] and x["readout"] != x["opened"]
    and x["typed"] == 4 and x["pressed"] and x["applied"] == 4 and x["step"] == "Set Speed"
    and x["back"] == 4 and x["gone"],
    "S2": lambda x: x["plain"]["speeds"] == [40, 40] and x["elsewhere"]["speeds"] == [40, 40]
    and x["plain"]["step"] == "Set Speed" and x["fewer"]["speeds"] == [1] and x["fewer"]["up"]
    and x["fewer"]["step"] == "Agent" and "1 clip " in x["fewer"]["readout"],
    "S3": lambda x: all(x[k] for k in ["set", "cancel", "set_ramp", "cancel_ramp"]) and x["typed"] == "1",
    "P1": lambda x: x["pressed"] and x["span"] == [5, 7] and "the range 00:00:05" in x["trimmed"]
    and x["gone"],
    "M1": lambda x: "3 files" in x["opened"] and "2 files" in x["after"]
    and "elsewhere.mp4" in x["after"] and x["off"] and x["closed"] and x["first"],
    "M2": lambda x: x["landed"] and x["kept"] and "“A.mp4” was relinked or removed" in x["alert"],
    "M3": lambda x: x["landed"] and x["alone"] and x["alert"] and x["kept"],
    "A1": lambda x: fresh(x, 3) and x["typing"] == [True, True, True] and x["pressed"],
    "T1": lambda x: fresh(x, 3) and x["pressed"],
    "W1": lambda x: x["unselected"] == x["opened"] and x["cut"] == x["want"]
    and "no longer on the timeline" in x["gone"] and x["off"],
    "W3": lambda x: all(x[door]["timeline"] and x[door]["count"] > 2
                        for door in ("sheet", "tool")),
    "W2": lambda x: limited(x, "too many tracks: 65 (max 64)"),
    "T2": lambda x: limited(x, "too many clips: 4098 (max 4096)"),
    "F1": lambda x: follows(x["center"]) and follows(x["subject"]),
    "F2": lambda x: x["step"] == "Follow Subject" and x["refusals"] == [],
    "Q1": lambda x: x["plain"]["step"] == x["elsewhere"]["step"] == "Remove Track"
    and x["plain"]["tracks"] == 1 and x["more"]["step"] == "Agent" and x["more"]["tracks"] == 2
    and said(x["more"], "remove_track") and said(x["gone"], "remove_track"),
    "Q2": lambda x: x["plain"]["step"] == x["elsewhere"]["step"] == "Remove Media"
    and x["plain"]["media"] == 1 and x["more"]["step"] == "Agent" and x["more"]["media"] == 2
    and x["more"]["clips"] == 3 and said(x["more"], "remove_media") and said(x["gone"], "remove_media"),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, default=ROOT / "app/Sources")
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    rows = [r for r in ROWS if not args.only or r in args.only.split(",")]
    here = WORK / (args.mutant or "plain")
    shutil.rmtree(here, ignore_errors=True)
    here.mkdir(parents=True)
    sources, why = args.sources, None
    if args.mutant:
        rows = MUTANTS[args.mutant][0]
        why = mutate(args.sources, args.mutant, here / "Sources")
        sources = here / "Sources"
    binary, built = (None, why) if why else build(sources, here)
    if binary is None:
        print(f"the probe was not built: {built}")
        return 2 if args.mutant else 1
    found, stopped = run(binary, here, rows)
    if stopped:
        print(f"  the probe stopped: {stopped}")
    passed = []
    for name in rows:
        x = found.get(name)
        try:
            ok = bool(x and "failed" not in x and JUDGES[name](x))
        except (KeyError, IndexError, TypeError):
            ok = False
        passed += [name] if ok else []
        detail = {k: v for k, v in (x or {"failed": "no such row"}).items() if k != "row"}
        print(f"{name} {'pass' if ok else 'fail'} — {json.dumps(detail, ensure_ascii=False)}")
    print(f"scores: {len(passed)}/{len(rows)}")
    if args.mutant:
        if any(name not in found or "failed" in found[name] for name in rows):
            print(f"mutant {args.mutant}: the control could not be performed")
            return 2
        print(f"MUTANT {args.mutant} {'SURVIVED: ' + ', '.join(passed) if passed else 'CAUGHT'}")
        return 0 if passed else 1
    return 0 if len(passed) == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
