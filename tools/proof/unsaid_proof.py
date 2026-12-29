#!/usr/bin/env python3
"""What went unsaid (spec §11 #734, #754, #760, #764, #773, #774, #775, #791).

    python3 tools/proof/unsaid_proof.py [--sources DIR] [--only V1,I2,…] [--mutant NAME]

`unsaid_probe.swift` is built over `--sources` (this tree's `app/Sources`) with `swift_build.py` and
run in six processes at the same time, each under a scratch home. It goes through the agent's tools,
the sheets, the inspector's rows and `Exporter`. Prints `<ID> pass|fail — <detail>` per row, then
`scores: N/M`. No app, no network, no key; needs `ffmpeg` for the small fixtures.

Reversed clips whose copy is not there. The copies are made by the app, then moved out of its cache:
V1  set_reversed: pending with a note that the window makes it now, listed in pending_reverses until it
    is; ready when it exists; neither key for forwards; a stopped render's note, and the way round it
    gives starts the render again.
V2  under another sheet the note says so, nothing is made, and that sheet's end starts the render.
V3  with no window the note says only a window makes it. A sound file, and a clip with its picture off,
    "plays no sound", no slate; one whose file is missing answers neither key.
V4  render_frame names each slated clip before its last sentence: not one past its end, on a hidden
    track or with sound alone; inside a nest, open or not. CONTROL: with the copies, no word.
V5  export_status: a movie, a WAV and a GIF each say what the clip lost; a range past the clips, a
    hidden picture and muted sound name nothing. CONTROL: with the copies, no key.
V6  copies that land while the export waits for masks are not named. CONTROL: ones that stay away are.
V7  the Export sheet's line and tooltip, and the queue row's.
V8  render_frame, edited under while it waits for masks: the clip is still a slate, and named.
V9  Export…'s sheet the same, after a queued job of the same project has ended.
    A copy either of two pins found stays found.
V10 the Look gallery's tiles of a reversed clip show the frame its None tile does.
G1  a GIF and an APNG answer a graphic's warnings as a movie does; one with none has no key; one that
    fails still stops the export.
I1  Insert ▸ Graphic… on a canvas too wide or too tall: pressed twice, the sheet stays with the
    sentence, nothing is copied or edited. CONTROL: at 8192 it is placed.
I2  the same at 64 tracks, for a template and a project's module. CONTROL: with room it is placed.
I3  a nest 10000 wide in a small canvas says "this nest"; a small nest in a wide canvas takes one.
I4  insert_graphic: the canvas and the track limit, nothing copied; add_graphic_clip keeps the core's
    sentence.
I5  Add Shortcut Overlays, from the menu and the tool, the same way, with the template to copy and with
    it there already. A recording's own step shares the code and is not driven.
A1  Match Audio's count: tone and loudness, tone alone, one skipped, loudness alone with and without a
    chain. The total never changes.
A2  Voice Isolation's and Voice Effect's Status with a title that starts first, and with a picture and
    its detached sound: as for the sound alone. CONTROL: two with sound read "—".
T1  the Export, Speed, Speed Ramp and Remove Silences readouts in both formats, the Export sheet's
    after a change under it, and a GIF's sentence for a frame it can't draw.
T2  the Media tab's row is drawn again when the setting changes, and only then.
C1  the Consolidate sheet's first line and the alert's sentence, over plans.
C2  the tool and the alert with a missing cursor file, after a run that copied and with nothing to do.
C3  a missing cursor file two media share is named once; one whose movie could not be copied is listed
    with the failures.
N1  Switch Angle at the clip limit, on the timeline and in a nest: the reason at the inspector's foot,
    no alert, nothing edited or selected. CONTROL: with room for one more it is made.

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

import cu8_proof
import proof_defaults
import swift_build

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "tools/proof/work/unsaid"
PROBE = "unsaid-probe"
PARTS = ["V1 V2 V3 V7", "V4 V5", "V6 G1 A2", "I1 I2 I3 I4 I5", "A1 T1 T2 C1 C2 C3 N1", "V8 V9 V10"]
ROWS = " ".join(PARTS).split()
BUILD_WALL = 500
RUN_WALL = 170
HOLD = 4  # seconds before an analysis job's first frame

A = "app/Sources/"
REVERSE, WARNINGS = A + "ProjectDocument+Reverse.swift", A + "Exporter+Reverse.swift"
INSERT = A + "ProjectDocument+GraphicInsert.swift"
# name: (the rows it must fail, [(file, before, after), ...])
MUTANTS = {
    "copy-never-pending": (["V1", "V3"], [
        (REVERSE, "guard ReverseCache.existing(media: id, source: source, in: cache) == nil else {",
         "guard false else {")]),
    "refusal-unsaid": (["V1"], [
        (REVERSE, "        } else if refusedReverseMedia.contains(id) {", "        } else if false {")]),
    "sheet-unsaid": (["V2"], [
        (REVERSE, "} else if windowForSheet?.attachedSheet != nil, !isPresentingReverseSheet {", "} else if false {")]),
    "never-asked-again": (["V2"], [
        (A + "ProjectDocument+Alerts.swift", "            self?.ensureReversedMedia()\n", "")]),
    "no-window-unsaid": (["V3"], [(REVERSE, "        if windowForSheet == nil {", "        if false {")]),
    "every-pending-slated": (["V4"], [
        (WARNINGS, "return pending.intersection(recipe.layers.map(\\.clip)).sorted()", "return pending.sorted()")]),
    "range-not-asked": (["V5"], [
        (WARNINGS, "where pending.contains(segment.clip) && ExportSources.plays(segment, in: range) {\n",
         "where pending.contains(segment.clip) {\n")]),
    "unheard-named": (["V5"], [
        (WARNINGS, "\n                && ExportSources.isHeard(segment, on: track, in: range) {", " {")]),
    "always-a-slate": (["V5"], [
        (WARNINGS, "picture ? \"as a slate\" + (sound ? \", with no sound\" : \"\") : \"with no sound\"",
         "\"as a slate, with no sound\"")]),
    "image-frames-unread": (["V5"], [
        (A + "Exporter.swift",
         "        if let images = writer as? ImageSequenceWriter { reverseWarnings = images.reverseWarnings }\n",
         "        if writer is ImageSequenceWriter { reverseWarnings = [] }\n")]),
    "read-before-the-wait": (["V6"], [
        (A + "Exporter.swift", "(try? result.get())?.pendingReverses ?? [], plan: plan,", "early, plan: plan,"),
        (A + "Exporter.swift", "            let build = {\n                try sources.require()\n",
         "            let early = ReverseSource.shared.resolution(for: key).pending\n"
         "            let build = {\n                try sources.require()\n")]),
    "picture-off-still-a-slate": (["V3"], [
        (REVERSE, "let shows = media.hasVideo && clip.enabled.video", "let shows = media.hasVideo")]),
    "frame-unpinned": (["V8"], [
        (A + "AgentServer+Render.swift", "            ReverseSource.shared.pin(\n                ReverseSource.shared.resolution(for: document.recipeKey), for: document.editedProject)\n", "")]),
    "sheet-unpinned": (["V9"], [
        (A + "ExportProgressSheetController.swift", "        ReverseSource.shared.pin(reverse, for: project)\n", "")]),
    "pins-uncounted": (["V9"], [
        (A + "ReverseCache.swift", "holders: (held?.holders ?? 0) + 1)", "holders: 1)")]),
    "older-reading-wins": (["V9"], [
        (A + "ReverseCache.swift", "held.map { resolution.joined(with: $0.resolution) } ?? resolution", "resolution")]),
    "looks-unpinned": (["V10"], [
        (A + "LookGallery.swift", "        pinned.forEach { ReverseSource.shared.pin(reverse, for: $0) }\n", "")]),
    "sheet-line-uncounted": (["V7"], [
        (A + "ExportProgressSheetController.swift",
         "                + Exporter.reverseWarningSuffix(exporter.reverseWarnings)\n", "")]),
    "frame-warnings-dropped": (["G1"], [
        (A + "ExporterImageSequence.swift", "reportKey: built.recipeKey,", "reportKey: nil,")]),
    "documents-canvas-asked": (["I3"], [
        (INSERT, "        let canvas = editedProject.snapshot.canvas\n", "        let canvas = project.snapshot.canvas\n")]),
    "nest-called-the-canvas": (["I3"], [
        (INSERT, "scope == nil ? \"the canvas\" : \"this nest\"", "\"the canvas\"")]),
    "one-side-asked": (["I1"], [(INSERT, " || (height && canvas.height > most)", "")]),
    "template-copied-first": (["I1", "I2"], [
        (A + "GraphicBrowserSheetController.swift",
         "                try editor.document?.requireRoom(for: template)\n", "")]),
    "tool-copies-first": (["I4"], [
        (A + "AgentServer+GraphicBrowser.swift", "                try document.requireRoom(for: template)\n", "")]),
    "project-module-untried": (["I2"], [
        (A + "EditorViewController+GraphicMenus.swift", "        try document.requireRoom(for: make)\n", "")]),
    "overlays-written-first": (["I5"], [
        (A + "ShortcutOverlays.swift", "        try requireRoom(first)\n", "")]),
    "reused-overlays-untried": (["I5"], [
        (A + "ShortcutOverlays.swift", "            try requireRoom(plan)\n", "")]),
    "renders-counted": (["A1"], [
        (A + "AudioMatchRun.swift", "            self?.report(rendering[number - 1])\n",
         "            self?.progress?((self?.counted.count ?? 0) + number, (self?.counted.count ?? 0) + rendering.count)\n")]),
    "inner-number-as-place": (["A1"], [
        (A + "AudioMatchRun.swift", "            self?.report(rendering[number - 1])\n",
         "            self?.report(self?.counted[number] ?? 0)\n")]),
    "status-of-the-first": (["A2"], [
        (A + "AudioPane+Isolation.swift", "let clip = binding.audioClips.first,", "let clip = binding.primary,"),
        (A + "AudioPane+Voice.swift", "let clip = binding.audioClips.first,", "let clip = binding.primary,")]),
    "export-in-frames": (["T1"], [
        (A + "ExportSheetResolve.swift",
         "frames: editor?.document?.project.snapshot.canvas.timecodeFrames ?? true)", "frames: true)")]),
    "speed-in-frames": (["T1"], [
        (A + "SpeedSheetController.swift", "let frames = before.canvas.timecodeFrames", "let frames = true")]),
    "ramp-in-frames": (["T1"], [
        (A + "SpeedRampSheetController.swift", "let frames = snapshot.canvas.timecodeFrames", "let frames = true")]),
    "silence-in-frames": (["T1"], [
        (A + "SilenceSheetController.swift", "frames: canvas.timecodeFrames)", "frames: true)")]),
    "voice-in-frames": (["T1"], [
        (A + "SilenceDetector+Vocabulary.swift", "frames: snapshot.canvas.timecodeFrames)", "frames: true)")]),
    "failed-frame-in-frames": (["T1"], [
        (A + "ExporterImageSequence.swift", "frames: project.snapshot.canvas.timecodeFrames)", "frames: true)")]),
    "media-row-left": (["T2"], [
        (A + "MediaPane.swift", "            row.view.syncTimecode()\n", "")]),
    "cursor-copies-uncounted": (["C1"], [
        (A + "MediaConsolidator.swift", "copies.count + cursorCopies.count", "copies.count")]),
    "missing-cursor-unsaid": (["C1", "C2"], [
        (A + "MediaConsolidator.swift", "guard !missing.isEmpty || !missingCursors.isEmpty else {",
         "guard !missing.isEmpty else {")]),
    "missing-cursors-key-dropped": (["C2"], [
        (A + "AgentServer+Media.swift", "        if !outcome.missingCursors.isEmpty { fields[\"missing_cursors\"] = outcome.missingCursors }\n", "")]),
    "shared-cursor-named-twice": (["C3"], [
        (A + "MediaConsolidator.swift", "if cursors.missingPaths.insert(file.standardizedFileURL.path).inserted {", "if true {")]),
    "left-cursor-unsaid": (["C3"], [
        (A + "MediaConsolidator.swift", "                failures.append(entry.name + \" — its movie could not be copied\")\n", "")]),
    "switch-only-beeps": (["N1"], [
        (A + "EditorViewController+SwitchAngle.swift",
         "            document.refuse(\"switch_angle\", error.localizedDescription)\n", "            NSSound.beep()\n")]),
    "nest-plan-untried": (["N1"], [
        (A + "EditorViewController+SwitchAngle.swift",
         "            if case .plan(let plan) = answer { try document.tryEdit(plan.ops) }\n", "")]),
}


def fixtures():
    """The small clips, made once."""
    folder = WORK / "fixtures"
    done = folder / "made-3"
    if done.exists():
        return folder
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    def make(name, *arguments):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *arguments, str(folder / name)], check=True)

    def picture(seconds):
        return ["-f", "lavfi", "-i", f"testsrc=size=320x180:rate=30:duration={seconds}"]

    def tone(seconds):
        return ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}:sample_rate=48000"]
    h264 = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast"]
    make("talk.mp4", *picture(2), *tone(2), *h264, "-c:a", "aac")
    make("mute.mp4", *picture(2), *h264)
    make("halves.mp4", "-f", "lavfi", "-i", "color=c=black:size=320x180:rate=30:duration=1", "-f",
         "lavfi", "-i", "color=c=white:size=320x180:rate=30:duration=1", "-filter_complex", "concat=n=2",
         *h264)
    make("tone.m4a", *tone(2), "-c:a", "aac")
    make("half.m4a", *tone(4), "-af", "volume=0:enable='gt(t,2)'", "-c:a", "aac")
    make("screen.mov", *picture(8), *h264)
    for n in (1, 2, 3):
        make(f"noise{n}.wav", "-f", "lavfi", "-i",
             f"anoisesrc=color=pink:duration=3:sample_rate=48000:amplitude=0.{n + 1}:seed={n}")
    body = cu8_proof.cursor_body([(1.0, "cmd+s"), (4.0, "cmd+c")])
    body["content_size"] = body["movie_size"] = [320, 180]
    (folder / "screen.fjcursor").write_text(json.dumps(body))
    done.write_text("")
    return folder


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(ROOT / "tools/proof/unsaid_probe.swift", entry)
    swift = sorted(str(p) for p in sources.glob("*.swift") if p.name != "main.swift")
    if len(swift) < 100:
        return None, "app source set incomplete"
    try:
        swift_build.build(sources=swift + [entry], output=here / PROBE,
                          defines=["FRAMEJOB_DEV_TOOLS"], timeout=BUILD_WALL)
    except swift_build.SwiftBuildFailed as error:
        return None, str(error)[:900]
    metallib = ROOT / "build/Build/Products/Release/Frame Job.app/Contents/Resources/default.metallib"
    if not metallib.exists():
        return None, "no default.metallib: run make app first (the frames are composed)"
    shutil.copyfile(metallib, here / "default.metallib")
    for name in ("Blank.mp4", "Silence.caf"):  # what a composition with nothing to play is built on
        shutil.copyfile(ROOT / "app/Resources" / name, here / name)
    shutil.copytree(ROOT / "app/Resources/Fonts", here / "Fonts")
    (here / "GraphicTemplates").mkdir()
    for template in (ROOT / "graphic/tests/graphics").glob("*.js"):
        shutil.copyfile(template, here / "GraphicTemplates" / template.name)
    return here / PROBE, None


def mutate(name, here):
    """A copy of app/Sources, edited; the reason when a `before` is not there once."""
    shutil.copytree(ROOT / "app/Sources", here / "app/Sources")
    for file, before, after in MUTANTS[name][1]:
        path = here / file
        text = path.read_text()
        if text.count(before) != 1:
            return f"{file}: `{before}` found {text.count(before)} times"
        path.write_text(text.replace(before, after))
    return None


def run(binary, here, rows):
    """({row: what the probe printed}, why not or None), the rows run in up to six processes."""
    made = fixtures()

    def part(given):
        folder = here / f"run-{given[0]}"
        home = folder / "home"
        home.mkdir(parents=True, exist_ok=True)
        why = None
        try:
            done = subprocess.run(
                [str(binary), str(folder), str(made), ",".join(given), "-RCDevDemoDriver", "YES",
                 "-RCDevAnalysisHold", str(HOLD)],
                env={**os.environ, "CFFIXED_USER_HOME": str(home)}, capture_output=True, text=True,
                timeout=RUN_WALL)
            out = done.stdout
            if done.returncode:
                why = f"{given}: exit {done.returncode}: {done.stderr[-400:]}"
        except subprocess.TimeoutExpired as late:
            out = (late.stdout or b"").decode() if isinstance(late.stdout, bytes) else late.stdout or ""
            why = f"{given}: no answer within {RUN_WALL} s"
        return [json.loads(x) for x in out.splitlines() if x.startswith("{")], why

    parts = [p for p in ([r for r in part.split() if r in rows] for part in PARTS) if p]
    with ThreadPoolExecutor(6) as pool:
        answers = list(pool.map(part, parts))
    left = proof_defaults.remove_domain(PROBE)
    if left:
        print(f"  the probe's defaults domain: {left}")
    found = {line["row"]: line for lines, _ in answers for line in lines}
    return found, "; ".join(why for _, why in answers if why) or None


NOT_READY = ": its reversed copy was not ready."
SLATE = "“{}” (clip N) is written as a slate" + NOT_READY
BOTH = "“{}” (clip N) is written as a slate, with no sound" + NOT_READY
SILENT = "“{}” (clip N) is written with no sound" + NOT_READY


def drawn(*places):
    return "".join(f" Clip #{n} is drawn as a slate: its reversed copy is not ready." for n in places)


def ended(text, *places):
    """The frame's text names exactly these clips, before its last sentence."""
    return text.endswith(drawn(*places) + " Written to PATH.") and text.count("drawn as a slate") == len(places)


def exported(x, count, said):
    return (x["status"] == "done" and x["said"] == said and x["key"] == bool(said)
            and (f" {count} reverse warning{'s' if count > 1 else ''}." in x["message"] if count
                 else "reverse" not in x["message"]))


def wide(where, width, height):
    return (f"from {where}, which is {width} × {height}, and a graphic can be at most 8192 pixels on a side.")


GRAPHIC = "This graphic takes its size "
TRACKS = "too many tracks: 65 (max 64)"
CLIPS = "switch_angle: too many clips: 4097 (max 4096)"


def held(x, said, modules):
    return x["stays"] and not x["alert"] and x["said"] == said and x["modules"] == modules and x["untouched"]


def placed(x):
    return not x["stays"] and not x["alert"] and not x["untouched"]


def warns(x):
    return x["status"] == "done" and x["names"] == ["nofont", "late"] and "2 graphic warnings." in x["message"]


def written(x, frames):
    colon = [":01:15", ":00:23", ":01:29"] if frames else [":01.500", ":00.767", ":01.967"]
    return (colon[0] in x["speed"] and colon[1] in x["speed"] and x["ramp"].count(colon[0]) == 1
            and x["voice"].endswith("at 00:00" + colon[0]) and x["export"].endswith("00:00" + colon[2])
            and "removes 00:00:0" in x["silence"] and ("." in x["silence"]) != frames
            and ("." in x["export_after"]) == frames
            and x["frame"].startswith("The frame at 00:00:00" + (":00 " if frames else ".000 ")))


JUDGES = {
    "V1": lambda x: x["now"][0] == "pending" and "draws a slate and plays no sound." in x["now"][1]
    and "makes it now, behind the Reversing sheet" in x["now"][1] and x["listed"] and x["made"]
    and x["unlisted"] and x["off"] and x["ready"] == ["ready", "none"] and x["stopped"][0] == "pending"
    and "was stopped or failed" in x["stopped"][1] and x["left"] and x["restarted"],
    "V2": lambda x: "until it is, the clip draws a slate. A sheet is open" in x["note"] and x["under"]
    and x["made"],
    "V3": lambda x: x["copy"] == "pending" and x["listed"] and "open with no window" in x["note"]
    and "until it is, the clip plays no sound." in x["note"]
    and "until it is, the clip plays no sound." in x["dark"] and x["gone"] == [True, "none", "none", True],
    "V4": lambda x: ended(x["ready"]) and ended(x["slate"], 0, 1) and ended(x["past"])
    and ended(x["hidden"], 0) and ended(x["nested"], 0) and ended(x["open"], 0),
    "V5": lambda x: exported(x["ready"], 0, {}) and exported(x["range"], 0, {}) and exported(x["movie"], 3, {
        "0": BOTH.format("talk.mp4"), "1": SLATE.format("mute.mp4"), "2": SILENT.format("tone.m4a")})
    and exported(x["sound"], 2, {"0": SILENT.format("talk.mp4"), "2": SILENT.format("tone.m4a")})
    and exported(x["gif"], 2, {"0": SLATE.format("talk.mp4"), "1": SLATE.format("mute.mp4")})
    and exported(x["muted"], 1, {"0": SLATE.format("talk.mp4")}),
    "V6": lambda x: x["stayed"]["why"] == x["landed"]["why"] == "" and x["stayed"]["clips"] == [0]
    and x["landed"]["clips"] == [] and min(x["stayed"]["seconds"], x["landed"]["seconds"]) >= HOLD,
    "V7": lambda x: x["line"].endswith(" 1 reverse warning (hover for details).")
    and "as a slate, with no sound" in x["tooltip"] and x["queue"].endswith(" 1 reverse warning. Silent.")
    and "as a slate, with no sound" in x["queue_tooltip"],
    "V8": lambda x: x["held"] and x["moved"] and x["named"] and x["seconds"] >= HOLD and x["let_go"],
    "V9": lambda x: x["queued_first"] and x["line"].endswith(" 1 reverse warning (hover for details).")
    and x["let_go"] and x["joined"],
    "V10": lambda x: len(x["bright"]) == 3 and min(x["bright"].values()) > 60,
    "G1": lambda x: warns(x["gif"]) and warns(x["apng"]) and warns(x["movie"])
    and x["plain"]["status"] == "done" and not x["plain"]["key"] and x["fails"]["status"] == "failed"
    and "fails" in x["fails"]["reason"],
    "I1": lambda x: held(x["wide"], GRAPHIC + wide("the canvas", 10000, 1080), [])
    and held(x["tall"], GRAPHIC + wide("the canvas", 640, 9000), []) and placed(x["most"])
    and x["most"]["modules"] == ["lower-third"] and x["placed"] == 1,
    "I2": lambda x: held(x["template"], TRACKS, []) and held(x["project"], TRACKS, ["mine"])
    and placed(x["room"]) and x["room"]["modules"] == ["lower-third", "mine"],
    "I3": lambda x: held(x["wide_nest"], GRAPHIC + wide("this nest", 10000, 1080), [])
    and placed(x["small_nest"]) and x["inside"] == 2,
    "I4": lambda x: x["template"] == x["mine"] == GRAPHIC + wide("the canvas", 10000, 1080) and x["left"] == []
    and "pass width and height" in x["raw"] and x["full"] == TRACKS and x["after"] == ["bare"]
    and x["placed"] == "lower-third",
    "I5": lambda x: "Shortcut overlays take their size " + wide("the canvas", 10000, 1080) in x["wide"]["said"]
    and x["wide"]["untouched"] and x["wide"]["modules"] == [] and x["tool"]["modules"] == []
    and x["tool"]["said"].startswith("Shortcut overlays take their size from the canvas")
    and "Too many tracks: 65 (max 64)." in x["full"]["said"] and x["full"]["untouched"]
    and x["full"]["modules"] == [] and x["placed"]["said"] == [] and x["overlays"] == 2
    and x["placed"]["modules"] == x["reused"]["modules"] == ["keyboard-keys"] and x["reused"]["untouched"]
    and "Shortcut overlays take their size " + wide("the canvas", 10000, 1080) in x["reused"]["said"],
    "A1": lambda x: x["both"] == ["1/3", "2/3", "3/3", "2/3", "3/3"] and x["tone"] == ["1/3", "2/3", "3/3"]
    and x["skipped"] == ["1/3", "2/3", "3/3", "3/3"] and x["plain"] == ["1/1"]
    and x["chained"] == ["1/3", "2/3", "3/3"],
    "A2": lambda x: all(
        x[k]["alone"] not in ("Off", "—", "no row", "no section") and x[k]["title_first"] == x[k]["alone"]
        and x[k]["two"] == "—" and x[k + ".pair"][0] not in ("Off", "—", "no row", "no section")
        and x[k + ".pair"][0] == x[k + ".pair"][1] for k in ("audio.isolation", "audio.voice")),
    "T1": lambda x: written(x["frames"], True) and written(x["milliseconds"], False),
    "T2": lambda x: not x["still"] and x["asked"] and x["changed"] and x["back"],
    "C1": lambda x: x["cursor"].startswith("Copying 1 file (") and x["both"].startswith("Copying 3 files (")
    and x["relink"] == "Relinking 1…" and x["empty"]
    and x["none"] == "Every file this project uses is already inside the package."
    and x["movie"].endswith("package. 1 missing file needs relinking first.")
    and x["one"].endswith("package. The cursor file “A.fjcursor” is missing: select its movie in the Media "
                          "tab and use Locate… in the Cursor section.")
    and "4 cursor files are missing (A.fjcursor, B.fjcursor, C.fjcursor, …): select each movie" in x["four"]
    and "2 missing files need relinking first. 2 cursor files are missing (A.fjcursor, B.fjcursor): " in x["two_kinds"],
    "C2": lambda x: x["first"] == [2, ["Recording.fjcursor"]] and x["again"] == [0, ["Recording.fjcursor"]]
    and "“Recording.fjcursor” is missing" in x["note"] and x["note"].endswith("set_media_cursor points a media at its file.")
    and any("“Recording.fjcursor” is missing" in t and "set_media_cursor" not in t for t in x["alert"])
    and x["clean"] == [0, "Every file this project uses is already inside the package.", True],
    "C3": lambda x: x["missing"] == ["shared.fjcursor"] and x["failures"] == 2
    and x["last"] == "m.fjcursor — its movie could not be copied" and "2 files could not be copied" in x["summary"],
    "N1": lambda x: all(
        x[k]["total"] == 4096 and x[k]["said"] == [CLIPS] and not x[k]["alert"] and x[k]["untouched"]
        and x[k]["selected"] for k in ("timeline", "nest")) and all(
        x[k]["total"] == 4095 and x[k]["said"] == [] and not x[k]["alert"] and x[k]["real"]
        and x[k]["pieces"] == 2 for k in ("room", "nest_room")),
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
        why = mutate(args.mutant, here)
        rows, sources = MUTANTS[args.mutant][0], here / "app/Sources"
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
            ok = bool(x and JUDGES[name](x))
        except (KeyError, IndexError, TypeError, AttributeError):
            ok = False
        passed += [name] if ok else []
        detail = {k: v for k, v in (x or {"failed": "no such row"}).items() if k != "row"}
        print(f"{name} {'pass' if ok else 'fail'} — {json.dumps(detail, ensure_ascii=False)}")
    print(f"scores: {len(passed)}/{len(rows)}")
    if args.mutant:
        if any(name not in found for name in rows):
            print(f"mutant {args.mutant}: the control could not be performed")
            return 2
        print(f"MUTANT {args.mutant} {'SURVIVED: ' + ', '.join(passed) if passed else 'CAUGHT'}")
        return 0 if passed else 1
    return 0 if len(passed) == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
