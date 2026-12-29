#!/usr/bin/env python3
"""Several clips selected, and a clip whose picture is off (spec §11 #730, #658, #758, #750, #751,
#769, #772, #782, #776).

    python3 tools/proof/several_clips_proof.py [--sources DIR] [--only M1,D5,…] [--mutant NAME]

`several_clips_probe.swift` is built over `--sources` (this tree's `app/Sources`) with
`swift_build.py` and run in six processes at the same time, each under a scratch home. It types in
the inspector's fields through the window's field editor, presses its buttons, asks its menus and
performs the Clip and Track menus' commands on a window that is never shown. It names nothing the
base lacks, so the same probe builds over the base's sources. Prints `<ID> pass|fail — <detail>` per
row, then `scores: N/M`. No app, no media file, no network.

A mixed row takes the value it shows (#730):
M1  Position X 0 and 100, 0 typed: both 0, the badge gone, one step "Position", undone in one.
M2  the same field visited, Return with nothing typed, 0 then Esc, a visit after that, abc: no step.
M3  Fit to and a graphic's Title: something typed, then Esc, writes nothing; the text shown, typed,
    goes to both.
M4  CONTROL: clips that agree, the shown value typed: no step; 7: both.
M5  Opacity's quick pick of the value shown: both, one step; picked again: none.
M6  Rate shown as 0.33 on a clip at ×0.3333…, 0.33 typed: both exactly at ×0.3333….
M7  a shadow's two colors, the swatch pressed twice: no step; the color shown, picked: both, one
    step; the panel's repeat: none.
M8  one clip, a second swatch pressed while the panel is open for the first: neither color moves
    (#658), and the next pick is the second's.
M9  a wheel's master, equal while the push differs, retyped: no step, though the badge shows; with the
    masters apart it is written, and the push stays.
M10 Text ▸ Content over two titles, a letter typed and deleted: both keep their words.
M11 a region's Center, a qualifier's hue, a curve point's Out and a gradient stop, retyped: written.
M12 the shown value typed on clips that agree, and only then another selected with them, or one changed:
    nothing is written on leaving, in the number field, Fit to or a graphic's Title. Two that disagree
    and a third selected before the field is left: not the third. A gradient stop's color, picked as
    shown: both.
What differs, and what a reset writes (#758):
D1  Scale 100 and 50 %: Reset, "mixed", strong ink; pressed, both 100 % and no button. 50 and 100 %:
    "50%" and Reset. CONTROL: both 100 %: no button, faint.
D2  Scale's Reset to default, only the second clip differing: the first is not written, the second
    keeps its X, and the item greys.
D3  Blur's, over a clip with no shadow: it gets none; the other keeps its color.
D4  Spotlight's Center X on two crops: each clip its own center, and the item greys.
D5  every section with a Reset, only the second of two movies off its defaults: each shows Reset, and
    none does once pressed (CI-9); and Qualifier, on two adjustment clips.
D6  the header's words: Filters and Obscure "mixed", never "none", beside Reset; Hide While Silent and
    Background keep "on".
D7  3D Look with one of two filmed: Reset works, then goes, and films nothing.
D8  one clip: Hide While Silent's Pre-roll goes back and the gate stays; a row at its default still
    answers its op.
D9  a curve channel's Reset is live for the later clip's channel alone.
D10 Shape's radius and Stroke, only the second of two rectangles with its own: Reset, and none once pressed.
F1  Fades (#750): a shape alone, no Reset; with a length, Reset clears it, keeps the shape and goes; a
    fade out alone; a later clip's alone. In shape's Reset to default works.
One current track (#751):
T1  a clip added first at 12 s and one in front at 1 s: Lock Track, Select All on Track, Insert,
    Overwrite, the media row's Insert and Close Gap all take the earlier one's track. One clip: its
    track; none: the front-most.
T2  two that start together: the front-most's, and the same in an open nest.
S1  Switch Angle, to one clip and to two: the timeline and the inspector hold what is selected (#769).
    `sheet_edits_proof.py` W3 has Switch by Speaker's sheet and tool.
A clip whose picture is off (#772):
P1  the timeline is painted the same with its motion presets and without. CONTROL: not with the picture
    on, before and after.
P2  the action lane of a detached sound has no wedge and keeps its fade. CONTROL: the picture's has.
P3  Clip ▸ Motion's four, Film in 3D, Look and Remove Background are off on a detached sound and write
    nothing when sent; on, and writing, on a movie. With both halves selected the picture's is written.
    A title the same.
P4  its inspector keeps Motion presets, Look, Background and 3D Camera, with Preview dimmed; Import
    LUT… opens its panel, and Analyze Now is on for a picture whose mask failed.
What is behind a blended clip (#782):
B1  a white Multiply rectangle over black, whose middle is composed: a sound, a matte track, a hidden
    one and a clip with its picture off leave the note. CONTROL: a picture takes it away.
B2  18 grades on an adjustment clip behind it: no note exactly where the middle is lit.
B3  an action that ends on Fade takes it away; one that ends on Opacity does not.
B4  a nest of sound, or of a picture that is off, leaves it; one with a picture does not.
B5  the blended clip on a hidden or a matte track, or with its picture off: no note.
O1  Add Media…'s own panel lists eleven media types and `.cube`, no project type and none a project
    conforms to; `readableTypes` still starts with the project (#776).

Exit: a plain run 0 iff every row passed. A `--mutant` run exits 1 when every row it named failed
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
WORK = ROOT / "tools/proof/work/several-clips"
PROBE = "several-clips-probe"
PARTS = ["M1 M2 M3 M4 M5 M6", "M7 M8 M9 M10 M11 M12", "D1 D2 D3 D4 D6 D7 D8 D9 D10", "D5 F1", "T1 T2 S1 P1 P2 P3 P4",
         "B1 B2 B3 B4 B5 O1"]
ROWS = " ".join(PARTS).split()
BUILD_WALL = 500
RUN_WALL = 170

# name: (the rows it must fail, [(file, before, after), ...])
MUTANTS = {
    "shown-value-dropped": (["M1", "M6", "M11"], [
        ("OptionFieldControl.swift", "let restates = typedOverMixed && mixed()", "let restates = false")]),
    "visit-writes": (["M2"], [
        ("OptionFieldControl.swift", "let restates = typedOverMixed && mixed()", "let restates = mixed()")]),
    "mixed-asked-at-the-end": (["M12"], [
        ("OptionFieldControl.swift", "{ typedOverMixed = mixed() }", "{ typedOverMixed = true }")]),
    "length-asked-at-the-end": (["M12"], [
        ("InspectorLabels.swift", "{ typedOverMixed = mixed() }", "{ typedOverMixed = true }")]),
    "name-asked-at-the-end": (["M12"], [
        ("InspectorNameField.swift", "        typedOverMixed = mixed()\n", "        typedOverMixed = true\n")]),
    "any-selection-taken": (["M12"], [
        ("InspectorPane.swift", "guard let self, Set(self.ids) == built else { return false }",
         "guard self != nil else { return false }")]),
    "stop-color-not-given": (["M12"], [
        ("ShapePane.swift", "                            ?? (mixedHere() ? stop.color : nil)\n", "")]),
    "shape-asks-the-first": (["D10"], [
        ("ShapePane.swift", "binding.anyClip { binding.shapeProps.radius != 0 }", "binding.shapeProps.radius != 0")]),
    "stroke-asks-the-first": (["D10"], [
        ("ShapePane.swift", "binding.anyClip { binding.shapeProps.stroke != StrokeProps() }",
         "binding.shapeProps.stroke != StrokeProps()")]),
    "analyze-gated": (["P4"], [
        ("EditorViewController+Cutout.swift", "return cuttableClips.filter { $0.video?.cutout != nil }",
         "return cutoutTargets.filter { $0.video?.cutout != nil }")]),
    "rounded-text-written": (["M6"], [
        ("OptionFieldControl.swift", "if restates, value == Double(bareText()) {", "if false {")]),
    "quick-pick-dropped": (["M5"], [
        ("OptionFieldControl.swift", "> 0.0001 || mixed() else", "> 0.0001 else")]),
    "esc-writes-the-length": (["M3"], [
        ("InspectorLabels.swift", "        typedOverMixed = false\n        stringValue = formatted\n",
         "        stringValue = formatted\n")]),
    "esc-writes-the-name": (["M3"], [
        ("InspectorNameField.swift", "        typedOverMixed = false\n        stringValue = read()\n",
         "        stringValue = read()\n")]),
    "length-not-given": (["M3"], [
        ("InspectorLabels.swift", "typedOverMixed && stringValue == formatted && mixed()", "false")]),
    "name-not-given": (["M3"], [
        ("InspectorNameField.swift", "typedOverMixed && value == read() && mixed()", "false")]),
    "swatch-still-bound": (["M8"], [
        ("OptionControls.swift", "        SwatchColorRelay.shared.swatch = nil\n", "")]),
    "color-not-given": (["M7"], [
        ("InspectorRows.swift", "?? (mixedHere?() == true ? shown : nil)", "")]),
    "curve-point-dropped": (["M11"], [
        ("CurveEditorView.swift", " || (restating && target == list[index])", "")]),
    "first-clip-only": (["D1", "D2", "D3", "D5", "D9"], [
        ("InspectorPane.swift", "        return all.contains { clip in", "        return all.prefix(1).contains { clip in")]),
    "row-reset-writes-all": (["D3", "D4"], [
        ("InspectorMarks.swift", "guard binding.clips.count > 1 else { return ops() }", "guard false else { return ops() }")]),
    "agreeing-clip-rewritten": (["D3"], [
        ("InspectorMarks.swift", "binding.eachClip { differs() ? ops() : [] }", "binding.eachClip { ops() }")]),
    "one-clip-silent": (["D8"], [
        ("InspectorMarks.swift", "guard binding.clips.count > 1 else", "guard binding.clips.count > 0 else")]),
    "none-beside-reset": (["D1", "D6"], [
        ("InspectorSection.swift", "            words = \"mixed\"\n", "")]),
    "on-overruled": (["D6"], [
        ("InspectorSection.swift", "            binding.anyClip({ summary?() == first })\n",
         "            true\n")]),
    "empty-list-unbound": (["D6"], [
        ("VideoPane+Filters.swift", "mixed: { binding.mixedVideo { $0.filters.count } }, binding: binding))",
         "mixed: { binding.mixedVideo { $0.filters.count } }))")]),
    "look-reset-all-or-none": (["D7"], [
        ("VideoPane+StageLook.swift", "binding.eachClip { look(.defaults) }.flatMap { $0 }", "look(.defaults)")]),
    "gate-has-no-default": (["D8"], [
        ("VideoPane+HideSilent.swift", "binding.mode == .defaults ? nil : ", "")]),
    "fades-ask-the-shape": (["F1"], [
        ("AudioPane.swift",
         "                    binding.audioProps.fadeIn > 0 || binding.audioProps.fadeOut > 0\n",
         "                    binding.audioProps != AudioProps()\n")]),
    "fades-in-alone": (["F1"], [
        ("AudioPane.swift",
         "                    binding.audioProps.fadeIn > 0 || binding.audioProps.fadeOut > 0\n",
         "                    binding.audioProps.fadeIn > 0\n")]),
    "stored-order": (["T1"], [
        ("ProjectDocument+Selection.swift", "        let first = snapshot.clips.filter { selection.contains($0.id) }.min {\n"
         "            $0.start != $1.start ? $0.start < $1.start : depth($0) > depth($1)\n        }\n",
         "        let first = snapshot.clips.first { selection.contains($0.id) }\n")]),
    "tie-to-the-back": (["T2"], [
        ("ProjectDocument+Selection.swift", "depth($0) > depth($1)", "depth($0) < depth($1)")]),
    "selection-not-drawn": (["S1"], [
        ("EditorViewController+SwitchAngle.swift", "document.selectAfterEdit(Set(plan.pieces))",
         "document.selection = Set(plan.pieces)")]),
    "picture-off-counts": (["P1", "P2", "P3"], [
        ("InspectorTab.swift", "        clip.enabled.video && hasPixels(clip, in: snapshot)",
         "        hasPixels(clip, in: snapshot)")]),
    "inspector-gated-too": (["P4"], [
        ("InspectorPane.swift", "clips.filter { InspectorTab.hasPixels($0, in: snapshot) }",
         "clips.filter { InspectorTab.showsPicture($0, in: snapshot) }")]),
    "import-gated": (["P4"], [
        ("EditorViewController+Look.swift", "let targets = lookTargets.map(\\.id)",
         "let targets = shownLookTargets.map(\\.id)")]),
    "look-takes-any": (["P3"], [
        ("EditorViewController+Look.swift", "{ lookTargets.filter(\\.enabled.video) }", "{ lookTargets }")]),
    "cutout-takes-any": (["P3"], [
        ("EditorViewController+Cutout.swift", "{ cuttableClips.filter(\\.enabled.video) }", "{ cuttableClips }")]),
    "preview-only-beeps": (["P4"], [
        ("VideoPane+Motion.swift", "enabled: { binding.videoClips.contains { $0.enabled.video } })",
         "enabled: { true })")]),
    "sound-is-behind": (["B1", "B4"], [
        ("VideoPane+Transform.swift", "InspectorTab.showsPicture(clip, in: snapshot), !Ins",
         "clip.enabled.video, !Ins")]),
    "matte-is-behind": (["B1", "B5"], [
        ("VideoPane+Transform.swift", "guard let track, !track.hidden, track.matte == .none,",
         "guard let track, !track.hidden,")]),
    "grade-never-counts": (["B2", "B3"], [
        ("VideoPane+Transform.swift", " || liftsBlack(other, on: track))", ")")]),
    "every-grade-counts": (["B2", "B3"], [
        ("VideoPane+Transform.swift", "        let props = clip.videoProps\n        let color = props.color\n",
         "        let props = clip.videoProps\n        let color = props.color\n        if clip.id != 0 { return true }\n")]),
    "red-curve-missed": (["B2"], [
        ("VideoPane+Transform.swift", "[CurveChannel.master, .red, .green, .blue]", "[CurveChannel.master]")]),
    "action-end-missed": (["B3"], [
        ("VideoPane+Transform.swift", "            return end.color != nil || end.wheels", "            return end.wheels")]),
    "undrawn-clip-warned": (["B5"], [
        ("VideoPane+Transform.swift",
         "        guard VideoPane.draws(clip, on: snapshot.track(clip.track), in: snapshot) else {\n"
         "            return nil\n        }\n", "")]),
    "project-listed": (["O1"], [
        ("EditorViewController.swift", "ProjectDocument.mediaTypeIdentifiers.compactMap(UTType.init) + [MediaImporter.lutType]",
         "ProjectDocument.readableTypes.compactMap(UTType.init) + [MediaImporter.lutType]")]),
}


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(ROOT / "tools/proof/several_clips_probe.swift", entry)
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
        return None, "no default.metallib: run make app first (B1 and B2 compose frames)"
    shutil.copyfile(metallib, here / "default.metallib")
    for name in ("Blank.mp4", "Silence.caf"):  # what a composition with nothing to play is built on
        shutil.copyfile(ROOT / "app/Resources" / name, here / name)
    shutil.copytree(ROOT / "app/Resources/Fonts", here / "Fonts")
    (here / "GraphicTemplates").mkdir()
    for template in (ROOT / "graphic/tests/graphics").glob("*.js"):
        shutil.copyfile(template, here / "GraphicTemplates" / template.name)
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
    """({row: what the probe printed}, why not or None), the rows run in up to six processes."""
    def part(given):
        folder = here / f"run-{given[0]}"
        home = folder / "home"
        home.mkdir(parents=True, exist_ok=True)
        why = None
        try:
            done = subprocess.run(
                [str(binary), str(folder), ",".join(given), "-RCDevDemoDriver", "YES"],
                env={**os.environ, "CFFIXED_USER_HOME": str(home)}, capture_output=True, text=True,
                timeout=RUN_WALL)
            out = done.stdout
            for line in sorted({x for x in done.stderr.splitlines() if x.startswith(("REFUSED", "NO FRAME"))}):
                print(f"  {given}: {line[:300]}")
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


SEC = 600_000
BLACK = "Nothing behind this clip — multiply reads black here."
LIFTS = "brightness contrast shadows blacks fade lift red invert faded".split()
LEAVES = "neutral exposure highlights contrast_up temperature gain gamma curve sepia".split()
# Every section of a movie with a Reset but Behind Subject, which a filmed clip refuses.
RESETS = ("audio.channels audio.compressor audio.de_esser audio.duck audio.eq audio.fades audio.gate audio.hum "
          "audio.isolation audio.leveller audio.limiter audio.mix audio.noise audio.voice audio.volume video.chroma "
          "video.color video.corner video.crop video.curves video.cutout video.filters video.hide_silent video.light "
          "video.look video.motion video.obscure video.reflection video.shadow video.speed "
          "video.spotlight video.stage_camera video.stage_look video.transform video.wheels").split()


def every(commands, value):
    names = {"in", "out", "during", "film", "look", "cutout"}
    return (commands["on"] == dict.fromkeys(names | {"preview"}, value)
            and commands["wrote"] == dict.fromkeys(names, value))


def track(x, place):
    return all(x[k] == place for k in ("lock", "insert", "overwrite", "media_row")) and x["all"] == [place]


JUDGES = {
    "M1": lambda x: x["was"] and not x["now"] and x["x"] == [0, 0] and x["undo"] == "Position"
    and x["back"] == 100 and x["one"],
    "M2": lambda x: x["x"] == 100 and x["undo"] == "",
    "M3": lambda x: x["lengths"] and x["kept"] and x["titled"] == ["Bob", "Bob"]
    and x["fitted"] and x["undo"] == "Fit to Duration",
    "M4": lambda x: x["quiet"] == "" and x["x"] == [7, 7],
    "M5": lambda x: x["opacity"] == [1, 1] and x["undo"] != "" and x["again"] == "",
    "M6": lambda x: abs(x["rate"] - 1 / 3) < 1e-9 and x["first"] and x["second"] and x["undo"] == "Set Speed",
    "M7": lambda x: x["visited"] and x["both"] and x["undo"] == "Shadow Color" and x["repeat"] == "",
    "M8": lambda x: x["kept"] and x["undo"] == "" and x["key"] == [0, 0, 1] and x["shadow"],
    "M9": lambda x: x["was"] and x["quiet"] == "" and x["undo"] == "Lift" and x["master"] == 0 and x["x"] == 0.3,
    "M10": lambda x: x["shown"] == "one" and x["typed"] == "onex" and x["undo"] == ""
    and x["words"] == ["one", "two"],
    "M11": lambda x: x["region"] == 10 and x["hue"] == 100 and x["visit"] == 0.2 and x["shown"] == "0.700"
    and x["curve"] == 0.7 and x["stop"] == 0.25,
    "M12": lambda x: x["focused"] and x["grown"] == [0, 0, 0] and x["changed"] == 300 and x["visited"]
    and x["third"] == 500 and x["length"] and x["name"]
    and x["stop"] == [1, 0, 0, 1],
    "D1": lambda x: x["later"]["before"] == ["Reset", "mixed", "strong"] and x["later"]["scales"] == [1, 1]
    and x["later"]["after"] == ["none", "100%", "faint"] and x["later"]["undo"] == "Reset Transform"
    and x["first"]["before"] == ["Reset", "50%", "strong"] and x["first"]["scales"] == [1, 1]
    and x["neither"]["before"] == ["none", "100%", "faint"],
    "D2": lambda x: x["live"] and x["scale"] == 1 and x["x"] == [5, 9] and x["untouched"] and x["grey"]
    and x["undo"] == "Scale",
    "D3": lambda x: x["live"] and x["none"] and x["shadow"],
    "D4": lambda x: x["live"] and x["x"] == x["want"] and len(set(x["want"])) == 2 and x["grey"],
    "D5": lambda x: sorted(x["shown"]) == RESETS and x["plain"] == ["video.behind_subject"] and x["left"] == []
    and x["grade"] == ["Reset", "mixed", "strong"] and x["grade_row"] and x["grade_after"][0] == "none",
    "D6": lambda x: x["video.filters"][:2] == ["Reset", "mixed"] and x["video.obscure"][:2] == ["Reset", "mixed"]
    and x["video.hide_silent"][:2] == ["Reset", "on"] and x["video.cutout"][:2] == ["Reset", "on"]
    and x["video.crop"][0] == "none",
    "D7": lambda x: x["before"][0] == "Reset" and x["after"][0] == "none" and x["undo"] == "3D Look"
    and x["brightness"] == 1 and x["unfilmed"],
    "D8": lambda x: x["live"] and x["back"] and x["on"] and x["grey"] and x["ops"] == 1,
    "D9": lambda x: x["channels"] == [False, True, False, False],
    "D10": lambda x: x["shape.kind"] == x["shape.stroke"] == ["Reset", "none"],
    "F1": lambda x: x["shape"]["before"] == ["none", "none", "faint"] and x["shape"]["undo"] == ""
    and x["shape"]["row"] and x["shape"]["linear"]
    and x["both"]["before"][0] == "Reset" and x["both"]["after"][:2] == ["none", "none"]
    and x["both"]["lengths"] == [0, 0] and x["both"]["shapes"] == [True] and x["both"]["undo"] == "Fades"
    and x["out"]["before"][0] == "Reset" and x["out"]["lengths"] == [0, 0]
    and x["later"]["before"][:2] == ["Reset", "mixed"] and x["later"]["lengths"] == [0, 0, 0, 0],
    "T1": lambda x: track(x, 1) and x["gap"] == [11, 0] and x["one"] == 0 and x["none"] == 2,
    "T2": lambda x: track(x, 2) and x["nested"] and x["nest"] == x["nest_front"],
    "S1": lambda x: all(x[k]["count"] == n and x[k]["gone"] and x[k]["timeline"] and x[k]["inspector"]
                        and x[k]["undo"] == "Switch Angle"
                        for k, n in (("one", 1), ("two", 2))),
    "P1": lambda x: x["on"] and not x["off"] and x["back"],
    "P2": lambda x: not x["sound"] and x["fade"] and x["picture"],
    "P3": lambda x: every(x["whole"], True) and every(x["sound"], False) and x["both"]
    and x["title"] and not x["title_off"],
    "P4": lambda x: x["live"] and not x["dimmed"] and x["sections"] == [True] * 4 and x["panel"] and x["analyze"],
    "B1": lambda x: x["empty"] == [BLACK, "[0, 0, 0]"] and x["song"] == [BLACK, "[0, 0, 0]"]
    and x["picture"] == ["", "[255, 255, 255]"] and x["matte"] == x["hidden"] == x["off"] == BLACK,
    "B2": lambda x: all(x[k] == ["no note", "lit"] for k in LIFTS) and all(x[k] == ["note", "black"] for k in LEAVES),
    "B3": lambda x: x["other"] and x["fade"] == "",
    "B4": lambda x: x == {"row": "B4", "sound": BLACK, "picture": "", "off": BLACK},
    "B5": lambda x: x == {"row": "B5", "shown": BLACK, "hidden": "", "matte": "", "off": ""},
    "O1": lambda x: len(x["listed"]) == 12 and not x["project"] and x["parents"] == []
    and x["opens"] == "com.kgalligan.framejob-project",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, default=ROOT / "app/Sources")
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    unknown = set((args.only or "").split(",")) - set(ROWS) - {""}
    if unknown:
        parser.error(f"no row {', '.join(sorted(unknown))}")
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
            ok = bool(x and JUDGES[name](x))
        except (KeyError, IndexError, TypeError, AttributeError):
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
