#!/usr/bin/env python3
"""Playback, keys, canvas modes and timeline drags (spec §11 #747, #771, #777, #779, #780, #781).

    python3 tools/proof/drags_and_keys_proof.py [--sources DIR] [--only L1,K2,…] [--mutant NAME]

`drags_and_keys_probe.swift` is built over `--sources` (this tree's `app/Sources`) with
`swift_build.py` and run in processes of its own, each under a scratch home: the rows that play run
after the others, alone. It sends keys to the editor's key map, drags to the timeline's gestures, the
action lane and the canvas, and reads the player's own reports. Prints `<ID> pass|fail — <detail>` per
row, then `scores: N/M`. No app, no media file, no network.

The loop is 0.5–1.5 s of a 6 s timeline (#747):
L1  J at 4 s and exactly at 1.5 s, Loop on: the times only fall, from there.
L2  Loop turned on while playing backwards from 4 s: no jump.
L3  CONTROL: from 0.8 s back past the start; forwards it wraps at ×1 and ×2, and keeps ×2.
An action's band, ×2 on a clip with little media left (#771):
A1  on the timeline, by its body and by each grip: dragged until the core stops it, then half a second
    on, the lanes are painted the same to the byte, readout and all; back again they are not. Released
    on a refused tick, the band stays at the last place taken, in one step.
A2  the same in the Clip tab's lane.
A3  every tick refused: painted as a drag that came back to its start, and nothing to undo.
A4  an action that has gone has no readout.
A dragged track header, over three rows of three heights (#780):
H1  every move of every track, plain, locked and hidden, and a matte: the line is the edge between the
    two tracks the moved one lands between. CONTROL: on its own row, none.
H2  a drag tick marks the headers for drawing.
H3  past both ends: the bottom of the last row and the top of the first; back on its own row, none.
H4  a track added under the drag: the drag ends, the line with it, and the release moves nothing.
The nudge keys (#777):
K1  what each key does on 14 of macOS's own layouts, translated and not switched to.
K2  every installed layout: a typed `,` never moves later nor a `.` earlier, and no letter or digit
    alone moves a clip.
K3  the key map: keys 43 and 47 with what US and German make of them under ⇧, and French's `;` `.` key;
    the `<` `>` key, the keypad's, ⌘ and ⌥ do nothing.
An auto-sized text's side handles (#779):
W1  8 px outwards on 100 px of padding, right and left, at 50 % and with a 40 px outline: the box grows
    by no more than that, and the stored width is of the words. CONTROLS: no margin; a corner stores none.
W2  the same for a caption's highlighted word, with no backdrop.
W3  with an action's larger end selected and the playhead before it: the end's own words.
Zoom to Region, Place on Canvas and Aim 3D Camera, armed (#781):
R1  the playhead moved off the clip by a scrub or a frame step ends each; within it, or on its last
    frame, none.
R2  playback past the clip's end ends it. CONTROL: not while it plays inside.
R3  a band half drawn: its release adds nothing.
R4  the keys afterwards: the editor's when the mode or nobody had them, so the arrows go on stepping
    frames, else the field's or the transcript's. Ended by Esc on the clip: the canvas's.
R5  a Qualifier pick ended on an adjustment clip, which the canvas never draws: the canvas's, for Space.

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
WORK = ROOT / "tools/proof/work/drags-and-keys"
PROBE = "drags-and-keys-probe"
PARTS = ["A1 A3 A4", "A2 H2 H3 H4", "H1 K1 K2 K3", "W1 W2 W3", "R1", "R3 R4 R5"]
PLAYS = ["L1 L2 L3 R2"]  # after the others, alone
ROWS = " ".join(PARTS + PLAYS).split()
BUILD_WALL = 500
RUN_WALL = 170

# name: (the rows it must fail, [(file, before, after), ...])
MUTANTS = {
    "loop-wraps-backwards": (["L1", "L2"], [
        ("Playback.swift", "let loop = loopRange, player.rate > 0,", "let loop = loopRange, player.rate != 0,")]),
    "loop-at-one-rate": (["L3"], [
        ("Playback.swift", "let loop = loopRange, player.rate > 0,", "let loop = loopRange, player.rate == 1,")]),
    "readout-follows-the-pointer": (["A1", "A2", "A3"], [
        ("ActionDragSession.swift", "        session.start = live.start\n        session.duration = live.duration\n", "")]),
    "readout-place-follows": (["A1", "A3"], [
        ("TimelineActionDrag.swift", "layout.x(for: clip.start + placed.start)",
         "layout.x(for: clip.start + session.start)")]),
    "gone-action-read": (["A4"], [
        ("ActionDragSession.swift", "first(where: { $0.id == action }) else { return nil }",
         "first(where: { $0.id == action }) else { return self }")]),
    "line-above-the-pointer": (["H1", "H3"], [
        ("TimelineSessions.swift", "return row > originalRow ? row + 1 : row", "return row")]),
    "headers-not-marked": (["H2"], [
        ("TimelineView.swift", "            headers.needsDisplay = true  // they draw its line, and nothing else marks them\n", "")]),
    "drag-over-new-rows": (["H4"], [
        ("TimelineView.swift", "self.snapshot.tracks.map(\\.id) != snapshot.tracks.map(\\.id) {", "false {")]),
    "key-before-character": (["K1", "K2"], [
        ("EditorWindow.swift", "sign(typed) ?? sign(alone)", "sign(alone) ?? sign(typed)")]),
    "shift-reads-the-character": (["K1", "K3"], [
        ("EditorWindow.swift", "sign(typed) ?? sign(alone)", "sign(typed)")]),
    "shifted-text-unread": (["K3"], [
        ("EditorViewController.swift", "shifted: event.characters(byApplyingModifiers: .shift))", "shifted: nil)")]),
    "azerty-forgotten": (["K1", "K3"], [
        ("EditorWindow.swift", "return alone?.first?.isPunctuation == true ? sign(shifted) : nil", "return nil")]),
    "digits-nudge": (["K1", "K2"], [
        ("EditorWindow.swift", "return alone?.first?.isPunctuation == true ? sign(shifted) : nil", "return sign(shifted)")]),
    "margin-counted-twice": (["W1", "W2", "W3"], [
        ("PreviewCanvasView.swift", "                                    - 2 * LayerRenderers.textInsets(text).x))",
         "                                    - 0))")]),
    "backdrop-alone": (["W1", "W2"], [
        ("PreviewCanvasView.swift", "- 2 * LayerRenderers.textInsets(text).x))",
         "- 2 * CGFloat(text.backdrop?.padding ?? 0)))")]),
    "base-text-measured": (["W3"], [
        ("PreviewCanvasView.swift", "                start.text.map { text in\n", "                clip.text.map { text in\n")]),
    "mode-outlives-the-clip": (["R1", "R2", "R3"], [
        ("EditorViewController+Canvas.swift", "        syncRegionMode()\n        // A scrub", "        // A scrub")]),
    "mode-ends-at-every-tick": (["R1", "R2"], [
        ("EditorViewController+ZoomRegion.swift", "guard regionTarget()?.id != region.clip else {", "guard true else {")]),
    "keys-always-taken": (["R4"], [
        ("EditorViewController+Eyedropper.swift", "if handsBack, let canvas", "if let canvas")]),
    "canvas-with-nothing-drawn": (["R4"], [
        ("EditorViewController+Eyedropper.swift", "returns ? window?.contentView : canvas.overlay", "canvas.overlay")]),
    "adjustment-clip-returns": (["R5"], [
        ("EditorViewController+Eyedropper.swift", "                && selectedClips.contains { !InspectorTab.isAdjustment($0) }\n", "")]),
    "keys-never-given": (["R4"], [
        ("EditorViewController+Eyedropper.swift", "if handsBack, let canvas", "if false, let canvas")]),
}


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(ROOT / "tools/proof/drags_and_keys_probe.swift", entry)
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
        return None, "no default.metallib: run make app first (the preview composes frames)"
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
    """({row: what the probe printed}, why not or None), the rows run in up to six processes at once."""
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

    def chosen(names):
        return [p for p in ([r for r in part.split() if r in rows] for part in names) if p]
    with ThreadPoolExecutor(6) as pool:
        answers = list(pool.map(part, chosen(PARTS)))
    answers += [part(p) for p in chosen(PLAYS)]
    left = proof_defaults.remove_domain(PROBE)
    if left:
        print(f"  the probe's defaults domain: {left}")
    found = {line["row"]: line for lines, _ in answers for line in lines}
    return found, "; ".join(why for _, why in answers if why) or None


US = {",<": [-1, -10], ".>": [1, 10]}
ISO = {",;": [-1, -10], ".:": [1, 10]}
FRENCH = {",?": [-1, -10], ";.": [1, 10]}
UKRAINIAN = {".,": [1, -10]}
LAYOUTS = {
    "US": US, "British": US, "German": ISO, "Spanish-ISO": ISO, "Italian-Pro": ISO, "Swedish-Pro": ISO,
    "French": FRENCH, "Belgian": FRENCH, "Ukrainian-PC": UKRAINIAN, "Azeri": UKRAINIAN, "RussianWin": UKRAINIAN,
    "Turkish-QWERTY-PC": ISO}


def pulled(x):
    # The last tick taken was a tenth of a second from the start, and the one after it was refused.
    landed = [[2.9, 1], [2.9, 1.1], [3, 0.9]]
    return (x["same"] and x["still"] and x["moves"] and x["steps"] > 0 and x["held"] != x["first"]
            and x["landed"] in landed and x["undo"] in ("Move Action", "Resize Action"))


def falls(log, start, low):
    return len(log) > 5 and all(b <= a for a, b in zip(log, log[1:])) and log[0] <= start + 0.05 and log[-1] > low


def wraps(log):
    return sum(1 for a, b in zip(log, log[1:]) if b < a - 0.5)


def grown(x, dx):
    """The box grew with the drag and no more, and what is stored is the words' width."""
    return (0 < x["now"] - x["was"] <= dx + 2 and x["words"] < x["stored"] <= x["words"] + dx + 1
            and x["undo"] == "Scale" and x["back"])


JUDGES = {
    "L1": lambda x: x["loop"] and falls(x["past"], 4, 2.5) and x["past_rate"] == -1 and falls(x["edge"], 1.5, 0.6),
    "L2": lambda x: x["loop"] and falls(x["log"], 4, 2.5),
    "L3": lambda x: min(x["back"]) < 0.4 and wraps(x["once"]) >= 1 and wraps(x["twice"]) >= wraps(x["once"]) + 2
    and x["rate"] == 2,
    "A1": lambda x: all(pulled(x[g]) for g in ("body", "start", "end")),
    "A2": lambda x: all(pulled(x[g]) for g in ("body", "start", "end")),
    "A3": lambda x: x["same"] and x["stays"] and x["undo"] == "" and x["at"][0] < 3,
    "A4": lambda x: x["there"] and x["gone"],
    "H1": lambda x: len(x) == 22 and all(
        v["left"] and ((v["moved"] and abs(v["line"] - v["gap"]) <= 0.6 and v["undo"] == "Reorder Track")
                       if k[-3] != k[-1] else (v["line"] == -1 and not v["moved"] and v["undo"] == ""))
        for k, v in x.items() if k != "row"),
    "H2": lambda x: not x["before"] and x["after"],
    "H3": lambda x: abs(x["below"] - x["bottom_edge"]) <= 0.6 and abs(x["above"] - x["top_edge"]) <= 0.6
    and x["below_back"] and x["above_back"] and x["undo"] == "",
    "H4": lambda x: x["shown"] and x["ended"] and x["left"] and x["kept"] and x["undo"] == "",
    "K1": lambda x: all(x.get(name) == want for name, want in LAYOUTS.items())
    and sorted(x["Russian"].values()) == [[0, -10], [0, 10]],
    "K2": lambda x: x["layouts"] > 100 and x["wrong"] == [] and x["both"] > 100,
    "K3": lambda x: x["french"] == [1, 10] and x["moves"] == {
        "comma": -1, "dot": 1, "us_comma": -10, "us_dot": 10, "de_comma": -10, "de_dot": 10, "caps": -1,
        "iso": 0, "iso_shift": 0, "keypad": 0, "command": 0, "option": 0},
    "W1": lambda x: all(grown(x[k], 16) for k in ("right", "left", "half", "outline", "plain"))
    and x["right"]["insets"] == 100 and x["outline"]["insets"] == 40 and x["plain"]["insets"] == 0
    and x["corner"]["stored"] == -1,
    "W2": lambda x: grown(x["pop"], 16) and x["pop"]["insets"] > 5,
    "W3": lambda x: x["kept"] and x["base"] and x["words"] < x["stored"] <= x["words"] + 16,
    "R1": lambda x: all(v == [True, k.split()[1] in ("inside", "last")] for k, v in x.items() if k != "row")
    and len(x) == 13,
    "R2": lambda x: x["on"] and x["playing"] and x["past"] and not x["armed"],
    "R3": lambda x: not x["armed"] and x["actions"] == 0 and x["undo"] == "",
    "R4": lambda x: all(x[k] == [True, True, True, True] for k in ("mode", "field", "transcript", "nobody", "esc")),
    "R5": lambda x: x["armed"] and x["ended"] and x["undrawn"] and x["canvas"],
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
