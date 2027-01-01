#!/usr/bin/env python3
"""Edits and outputs that came out wrong (spec §11 #735, #744, #752, #753, #755, #765, #768, #770, #778).

    python3 tools/proof/wrong_edits_proof.py [--sources DIR] [--only K1,B2,…] [--mutant NAME]

`wrong_edits_probe.swift` is built over `--sources` (this tree's `app/Sources`) with `swift_build.py`
and run in four processes at the same time, each under a scratch home. It goes through the agent's
tools, the inspector's rows, the canvas pick and `Exporter`. Prints `<ID> pass|fail — <detail>` per
row, then `scores: N/M`. No app, no network, no key; needs `ffmpeg` for two small clips. The core's
three (#735, #744, #768) are held by `core/tests`; their mutants run here, on a copy of `core/`.

S1  a new shape's Stroke row: Reset to default is off, and on once the stroke is; choosing it puts
    the 6 px white stroke back, and the section offers its Reset then too. Swift's default shape is
    the core's new one.
B1  text_behind_subject over two clips: a filmed one is passed over; named, selected or the only one,
    it is refused naming Film in 3D and nothing is added; selected beside a flat one, the flat one is
    taken; a 3D camera left at its default is no film.
B2  the menu item is on for a filmed clip and says why at the inspector's foot; off where nothing is.
B3  the Behind Subject section's note: no cut-out clip, one that cuts (no note), one filmed.
K1  Pick from Canvas reads the same green with a filter, a key, a grade, an opacity, a blend, a fade,
    a spotlight or a hidden region on the clip as with none.
K2  the button, clicked twice on one spot with an action holding the key, and once more with the
    action's end faded, graded, inverted and dimmed: the green each time, on the action's end.
K3  an adjustment clip in front doesn't grade the pick, and stays on.
K4  a spotlight's lens and a 3D camera still place the picture under the pointer; the 3D look is off.
K5  the copy's place and slide stay; its fade, motion blur and gate go; a cutout keeps the
    background, its own and an action's end's.
K6  of two keyed clips the front one hidden, by an action, by itself or on a 3D card: the pick reads
    the one behind. CONTROL: shown, the front one's.
K7  the button on a reversed clip that has a key: the reversed frame's colour, not the file's. With
    the clip in an open nest, a first pick and render_frame read the same (#841).
X1  a WAV export of a clip whose masks are 6 s away is written at once. CONTROL: the movie waits.
X2  a WAV export with an unreadable cursor file has no cursor warning. CONTROL: the movie has one.
C1  import_captions onto a track with a clip in the way: the other lands, this one is under skipped
    with its line and the clip. CONTROL: on a new track both land and nothing is skipped.
C2  the only caption with no room: an error that says so; nothing changes.
N1  set_range with only a start, in a nest shorter than the timeline and in a longer one: the nest's
    end, as Mark ▸ Set In has it. CONTROL: outside, the timeline's.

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
WORK = ROOT / "tools/proof/work/wrong-edits"
PROBE = "wrong-edits-probe"
PARTS = ["S1 B1 B2 B3", "K1 K5 K7", "K2 K3 K4 K6", "X1 X2 C1 C2 N1"]
ROWS = " ".join(PARTS).split()
BUILD_WALL = 500
RUN_WALL = 170
HOLD = 6  # seconds before an analysis job's first frame

EYE = "app/Sources/CanvasEyedropperSession.swift"
PLAN = "app/Sources/BehindSubjectPlan.swift"
LAYOUT = "app/Sources/CaptionLayout.swift"
# name: (the rows, or the core tests' file, it must fail, [(file, before, after), ...])
MUTANTS = {
    "stroke-default-off": (["S1"], [
        ("app/Sources/ShapeProps.swift", "stroke: StrokeProps? = StrokeProps(), fill",
         "stroke: StrokeProps? = nil, fill")]),
    "stroke-off-is-no-difference": (["S1"], [
        ("app/Sources/ShapePane.swift", "binding.shapeProps.stroke != StrokeProps() }",
         "binding.shapeProps.stroke.map { $0 != StrokeProps() } ?? false }")]),
    "filmed-not-asked": (["B1", "B2"], [
        (PLAN, "filter { !$0.stage.isEmpty }", "filter { _ in false }")]),
    "filmed-by-its-group": (["B1"], [
        ("app/Sources/AgentServer+BehindSubject.swift",
         "filmed: BehindSubjectPlan.filmed(in: document.project.recipe(at: at)))",
         "filmed: Set(snapshot.clips.filter { $0.video?.stage != nil }.map(\\.id)))")]),
    "selected-passed-over": (["B1"], [
        (PLAN, "            if selected == nil, let asked", "            if false, let asked")]),
    "menu-off-when-filmed": (["B2"], [
        ("app/Sources/EditorViewController+BehindSubject.swift",
         "        case .success, .failure(.filmed): return true\n", "        case .success: return true\n")]),
    "note-one-wording": (["B3"], [
        (PLAN, "            $0.cutout != nil && $0.matte?.into == nil && $0.stage != stage", "            _ in false")]),
    "note-for-any-film": (["B3"], [
        (PLAN, "            $0.cutout != nil && $0.matte?.into == nil && $0.stage != stage",
         "            $0.stage != stage")]),
    "filters-left-on": (["K1"], [(EYE, "chroma: .some(nil), filters: [],", "chroma: .some(nil),")]),
    "regions-left-on": (["K1"], [(EYE, "            obscure: [], blend: .normal, look", "            blend: .normal, look")]),
    "blend-left-on": (["K1"], [(EYE, "obscure: [], blend: .normal, look", "obscure: [], look")]),
    "fade-left-on": (["K1"], [(EYE, "if $0.inEdge?.kind == .fade { $0.inEdge = nil }", "")]),
    "ends-left-on": (["K2"], [(EYE, "guard !end.isEmpty else { continue }", "guard end.isEmpty else { continue }")]),
    "end-spotlight-left-on": (["K2"], [
        (EYE, "        if end[\"spotlight\"] is [String: Any] { patch[\"spotlight\"] = [\"dim\": 0] }\n", "")]),
    "adjustments-left-on": (["K3"], [
        (EYE, "guard case .adjustment = clip.source, clip.enabled.video else", "guard case .adjustment = clip.source, false else")]),
    "lens-dropped": (["K4"], [(EYE, "patch.spotlight = .some(spotlight)", "patch.spotlight = .some(nil)")]),
    "hidden-clip-shown": (["K6"], [(EYE, "seen.isEmpty ? clips : seen", "clips")]),
    "level-opacity-unread": (["K6"], [(EYE, " && faded.isDisjoint(with: $0.stage)", "")]),
    "nothing-drawn-nothing-bared": (["K1"], [(EYE, "seen.isEmpty ? clips : seen", "seen")]),
    "caches-not-lent": (["K7"], [
        ("app/Sources/EditorViewController+Eyedropper.swift", "        if own {\n", "        if false {\n")]),
    "nest-view-unpublished": (["K7"], [
        ("app/Sources/ProjectDocument+Reverse.swift", "project: project, view: editedProject,", "project: project,")]),
    "camera-dropped": (["K4"], [
        (EYE, "patch.stage = .some(StagePatch(look: plainLook))", "patch.stage = .some(nil)")]),
    "look-left-on": (["K4"], [
        (EYE, "        if video.stage != nil { patch.stage = .some(StagePatch(look: plainLook)) }\n", "")]),
    "cutout-left-on": (["K5"], [
        (EYE, "            cutout.background = .keep\n", "")]),
    "end-cutout-left-on": (["K5"], [
        (EYE, "            patch[\"cutout\"] = [\"background\": CutoutBackground.keep.rawValue]\n", "")]),
    "sound-waits-for-masks": (["X1"], [
        ("app/Sources/Exporter+Masks.swift", "guard !settings.isAudioOnly, let project", "guard let project")]),
    "sound-waits-for-cursors": (["X2"], [
        ("app/Sources/Exporter.swift", "cursorWarnings = settings.isAudioOnly ? [] : try", "cursorWarnings = try")]),
    "refused-cues-unsaid": (["C1", "C2"], [(LAYOUT, "        problems += refused\n", "")]),
    "wrong-cue-named": (["C1"], [
        (LAYOUT, "                    ? cues[index - (ops.count - cues.count)] : nil",
         "                    ? cues[cues.count - 1] : nil")]),
    "range-to-the-timelines-end": (["N1"], [
        ("app/Sources/AgentServer+Project.swift", "?? document.editedProject.duration)", "?? document.project.duration)")]),
    "led-sound-not-judged": ("link", [
        ("core/src/edit_time.rs", "        for track in &led {\n", "        for track in led.iter().take(0) {\n")]),
    "led-sound-hard-cut": ("link", [
        ("core/src/edit_time.rs", "        self.finish_placement(next, &led)\n", "        self.finish(next)\n")]),
    "every-moved-track-judged": ("link", [
        ("core/src/edit_time.rs", "            if clip.start < at && !led", "            if !led")]),
    "backdrop-filmed": ("background", [
        ("core/src/edit_background.rs", "            stage: None,\n", "")]),
    "footage-is-an-overlay": ("speed_up_typing", [
        ("core/src/cursor_typing.rs",
         "                    Source::Media { .. } | Source::Still { .. } | Source::Adjustment\n",
         "                    Source::Still { .. } | Source::Adjustment\n")]),
    "adjustments-are-overlays": ("speed_up_typing", [
        ("core/src/cursor_typing.rs", "Source::Still { .. } | Source::Adjustment\n", "Source::Still { .. }\n")]),
    "freeze-hard-cut": ("link", [
        ("core/src/edit_time.rs", "if next.overlap_before(id).is_some()", "if false")]),
    "stills-are-overlays": ("speed_up_typing", [
        ("core/src/cursor_typing.rs", "Source::Media { .. } | Source::Still { .. } | Source::Adj", "Source::Media { .. } | Source::Adj")]),
}


def fixtures():
    """Two small clips and two caption files, made once."""
    folder = WORK / "fixtures"
    done = folder / "made-3"
    if done.exists():
        return folder
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    square = ",drawbox=x=260:y=120:w=120:h=120:color=0x808080:t=fill"
    for name, color, box in [("G.mp4", "0x00D900", square), ("H.mp4", "0x0000FF", "")]:
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
             f"color=c={color}:size=640x360:rate=30:duration=10{box}", "-f", "lavfi", "-i",
             "sine=frequency=440:duration=10:sample_rate=48000", "-c:v", "libx264", "-pix_fmt",
             "yuv420p", "-preset", "ultrafast", "-c:a", "aac", str(folder / name)], check=True)
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
         "color=c=0xD90000:size=640x360:rate=30:duration=2", "-f", "lavfi", "-i",
         "color=c=0x00D900:size=640x360:rate=30:duration=2", "-filter_complex",
         "concat=n=2,scale=out_color_matrix=bt709,setparams=color_primaries=bt709:color_trc=bt709"
         ":colorspace=bt709",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast", str(folder / "R.mp4")],
        check=True)
    first = "1\n00:00:02,000 --> 00:00:04,000\nA\n"
    (folder / "one.srt").write_text(first)
    (folder / "two.srt").write_text(first + "\n2\n00:00:20,000 --> 00:00:22,000\nB\n")
    done.write_text("")
    return folder


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(ROOT / "tools/proof/wrong_edits_probe.swift", entry)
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
        return None, "no default.metallib: run make app first (the picks compose frames)"
    shutil.copyfile(metallib, here / "default.metallib")
    return here / PROBE, None


def mutate(name, here):
    """A copy of the folder the mutant edits, edited; the reason when a `before` is not there once."""
    edits = MUTANTS[name][1]
    top = "core" if edits[0][0].startswith("core/") else "app/Sources"
    shutil.copytree(ROOT / top, here / top, ignore=shutil.ignore_patterns("target"))
    if top == "core":  # its two path dependencies
        (here / "graphic").symlink_to(ROOT / "graphic")
        (here / "filter").symlink_to(ROOT / "filter")
    for file, before, after in edits:
        path = here / file
        text = path.read_text()
        if text.count(before) != 1:
            return f"{file}: `{before}` found {text.count(before)} times"
        path.write_text(text.replace(before, after))
    return None


def core_mutant(name, here):
    """The mutant's file of core tests against the edited copy."""
    environment = {**os.environ, "CARGO_TARGET_DIR": str(WORK / "core-target"),
                   "PATH": f"{Path.home()}/.cargo/bin:{os.environ['PATH']}"}
    done = subprocess.run(["cargo", "test", "--release", "--test", MUTANTS[name][0]],
                          cwd=here / "core", env=environment, capture_output=True, text=True,
                          timeout=BUILD_WALL)
    text = done.stdout + done.stderr
    if "test result:" not in text:
        print(f"mutant {name}: the control could not be performed — no test ran: {text[-400:]}")
        return 2
    failed = sorted(line.split()[1] for line in text.splitlines()
                    if line.startswith("test ") and line.endswith("FAILED"))
    print(f"MUTANT {name} {'CAUGHT' if failed else 'SURVIVED'}: {failed or 'every test passed'}")
    return 1 if failed else 0


def run(binary, here, rows):
    """({row: what the probe printed}, why not or None), the rows run in up to four processes."""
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
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(part, parts))
    left = proof_defaults.remove_domain(PROBE)
    if left:
        print(f"  the probe's defaults domain: {left}")
    found = {line["row"]: line for lines, _ in answers for line in lines}
    return found, "; ".join(why for _, why in answers if why) or None


def green(color):
    """The fixture's green, as the decoder gives it."""
    return len(color) == 3 and color[0] < 40 and 190 < color[1] < 240 and color[2] < 40


def near(a, b, within=2):
    return len(a) == len(b) == 3 and all(abs(x - y) <= within for x, y in zip(a, b))


def refused(x):
    return x["filmed"] and x["added"] == 0


JUDGES = {
    "S1": lambda x: x["fresh"] == {"title": "Reset to default", "on": False, "header": ""}
    and x["off"] == {"on": True, "header": "Reset"} and x["back"] and x["default"],
    "B1": lambda x: [x[k]["clip"] for k in ["flat", "passed_over", "both_selected", "camera_flat"]]
    == [1, 0, 0, 1] and all(x[k]["added"] == 1 for k in ["flat", "passed_over", "both_selected", "camera_flat"])
    and all(refused(x[k]) for k in ["named", "selected", "only"]),
    "B2": lambda x: x["flat_on"] and x["filmed_on"] and not x["empty_on"] and x["added_filmed"] == 0
    and len(x["refusals"]) == 1 and "is filmed in 3D there" in x["refusals"][0] and x["added_flat"] == 1,
    "B3": lambda x: x["uncut"].startswith("No cut-out clip is behind it") and x["cut"] == ""
    and "filmed in 3D" in x["filmed"] and x["filmed_uncut"] == x["uncut"],
    "K1": lambda x: green(x["plain"]) and len(x) == 14
    and all(near(x[k], x["plain"]) for k in x if k != "row"),
    "K2": lambda x: green(x["plain"]) and not x["on_the_clip"]
    and all(near(x[k], x["plain"]) for k in ["first", "second", "third"]),
    "K3": lambda x: green(x["plain"]) and near(x["graded"], x["plain"]) and x["still_on"],
    "K4": lambda x: green(x["plain"]) and green(x["flat"]) and near(x["lens"], [128, 128, 128], 6)
    and near(x["filmed"], x["plain"], 4) and any(c[2] > 200 and c[1] < 60 for c in x["beside"]),
    "K5": lambda x: x["stored"] and x["place"] == [30, 0.8] and x["slide"] == "slide_left"
    and not x["fade"] and x["cutout"] == "keep" and x["blur"] == 0 and not x["silent"]
    and x["end"] == "keep" and x["end_x"] == 50,
    "K6": lambda x: near(x["in_front"], [0, 0, 255], 6)
    and all(green(x[k]) for k in ["by_an_action", "filmed", "by_itself"]),
    "K7": lambda x: x["ready"] and green(x["key"]) and near(x["key"], x["reversed"][0])
    and green(x["inside"]) and green(x["frame"])
    and x["forward"][0][0] > 190,
    "X1": lambda x: x["sound"]["why"] == x["movie"]["why"] == "" and x["sound"]["bytes"] > 300_000
    and x["sound"]["seconds"] < HOLD - 2 and x["sound"]["seconds"] + x["movie"]["seconds"] >= HOLD,
    "X2": lambda x: x["sound"]["why"] == "" and x["sound"]["cursors"] == 0
    and x["movie"]["why"] == "" and x["movie"]["cursors"] == 1,
    "C1": lambda x: x["cues"] == 2 and x["captions"] == 1 and x["skipped"] == [x["want"]]
    and x["landed"] == [20] and x["alone"] == 2 and x["alone_skipped"] == [],
    "C2": lambda x: x["want"] in x["said"] and "could not be placed" in x["said"] and x["untouched"],
    "N1": lambda x: x["shorter"] == {"whole": 12, "end": 5, "menu": 5, "outside": 12}
    and x["longer"] == {"whole": 2, "end": 12, "menu": 12, "outside": 2},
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
        if why is None and isinstance(MUTANTS[args.mutant][0], str):
            return core_mutant(args.mutant, here)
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
        except (KeyError, IndexError, TypeError):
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
