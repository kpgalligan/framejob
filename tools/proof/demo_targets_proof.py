#!/usr/bin/env python3
"""The demo driver's editor targets (road map "feature-videos" FV1b and FV3d, spec §11
FV-13…FV-21, FV-46, FV-47, §7.9m).

    python3 tools/proof/demo_targets_proof.py [--only TB3,TF2] [--mutant NAME] [--app PATH]

Every Frame Job build and foreground run goes through the screen lock
(`python3 tools/demo-video/screen_lock.py <this command>`): a foreground run
takes the front and Doctored's pipeline may be recording on this Mac.

One launch of the app under test on a scratch home, with `-RCDevDemoDriver YES`,
`demo_driver_proof.PINS`, `demo_driver_proof.LAYOUT` (the editor's layout at the app's defaults,
spec §11 FV-47), the Reflection, Wheels and Curves sections pinned open, the Picture and
Color sub-tabs' other sections pinned closed (`CLOSED`: so what a row reads fits on screen
whatever the owner's domain stores) and `-FrameJobSnappingEnabled NO`, all in the argument domain (nothing written; `mcp.py`'s
`DEFAULTS MOVED` guard is the check). The fixture is built over MCP: two tracks; text clips
Alpha (0–2 s) and Beta (2–4 s) abutting on track 0, a second Alpha (0–2 s) and Tiny (0.2 s at
3 s) on track 1; a shape clip Box (5–9 s, track 0) with one action (1–3 s of clip time); an
adjustment clip (10–14 s, track 1); a spoken WAV (`timeline_transcript_proof.say`) at 10 s on
track 0, read on the Mac by the Transcript tab; a 2³ `.cube` imported; a marker at 9.5 s; the
first Alpha's reflection on.

**Background** (never prepared, the app inactive):
- TB1: one step list per new kind (and `in`, `no-sheet`, a save ahead, a drag from a media
  row), each with a bogus last step, is refused naming that last step: every step before it
  parsed.
- TB2: refused by name: an unread sibling, two kind keys, `at` out of range, a bad `side`,
  `which`, wheel name and curve arity, a JSON boolean as `clip`, `track` and `action`'s `number`
  (FV-33), a plain `save`, `choose`.
- TB3: `wait {until}` over every kind and `in`, in runs between MCP set-ups (the timeline and
  viewer, with Beta at `at` 0 and 1 kept clear of its trim edges (FV-33); the inspector; the
  graders; the media rows; a word; `no-sheet`), each ends `done` with a `hit` per step, no
  `down` row and `dispatch.tagged` 0.
- TB4: failed at once, by name, in under 1 s: the bare `{"clip": "Alpha"}` (two match), an
  `edge` of Tiny (too narrow for grabs), a `ruler` time on the marker.

Before the foreground tier the proof waits for the Mac to be idle and unlocked
(`demo_idle.gate`, spec §11 FV-46): 60 s without keyboard or mouse input, for at most
300 s, a locked console refused at once. A refusal fails every selected foreground row by name
with its sentence ("the idle wait: the console is locked; nothing was posted. Run it again
with the Mac unlocked." or "the idle wait: no 60 s without keyboard or mouse input in 300 s;
nothing was posted. Run it again when the Mac is free."), never a skip. The wait is outside
the foreground tier's bound (after TF9's transcript is read); the background rows never wait.

**Foreground** (after `demo_prepare`; every run together under 60 s, the seconds printed), each
read through `get_project` unless said:
- TF1: drag `clip` Beta to a `timeline` point on track 1: Beta on track 1 at 6 s, to the frame;
  ⌘Z.
- TF2: drag the first Alpha's end `edge` over 3 s to 1.5 s: its end, to the frame; and
  `demo_status`, asked through the drag, answers `running` in under 0.5 s at least once with
  `host_now` between the log's `down` and `up` (the lane holds every main-thread tool for the
  live trim, so the answer comes off main or not in time); ⌘Z.
- TF3: the same edge with `["opt", "shift"]` to 2.5 s: a roll, Alpha's end and Beta's start
  both there; ⌘Z.
- TF4: `click {"ruler": 2}`: the playhead at 2 s; drag `{"playhead": true}` to
  `{"ruler": 5}`: at 5 s.
- TF5: drag the action's end edge to 8.5 s: its duration grew by the pointer's travel (the
  hit's zoom), to a frame; ⌘Z.
- TF6: `click {"inspector": "Document"}`, then `"Clip"`, then `"Clip/Picture"`
  (`select_inspector_tab`'s answer each time); `click {section: "Transform", state: true}` is
  `drawn_only`, its hit ending "already on"; a `scroll` to, then a `slide` of,
  `{slider: "Opacity", in: "Reflection"}` to 60: the reflection's opacity moved, Transform's
  opacity not.
- TF7: Box selected at 5.5 s (before its action, where a move is not held): drag `handle`
  center to a `viewer` point: its position puts its center there within 1 px; drag
  `bottom-right` by [60, 40] points: its box grew (a shape's handles resize its box, not its
  scale).
- TF8: drag `media` (the WAV's row) to a `timeline` point (track 1 at 15 s): one new clip of it
  there, every `move` between the press and the release `drawn_only`; one ⌘Z removes it; a
  drag from the LUT row fails at once by FV-17's sentence, with no `down` row and the project
  unchanged.
- TF9: `click {"word": …}`, then a ⇧-click on a later word: `transcript_view`'s selection is
  that range.
- TF10: drag `wheel` gain to `at: [0.3, −0.2]`: `wheels.gain` within one point's worth; a
  `scroll` to `{"section": "Curves"}`, then drag `{"curve": [0.75]}` to `[0.75, 0.9]`: a master
  point there within one point's worth (the upper half of the plot: on the Release app the
  inspector's scroll view at 1280 × 720 is shorter than the plot, measured 206 pt for 292).
- TF11: `panel` save ahead with a `.png` path, then File ▸ Save Frame… and `wait {until:
  "no-sheet", timeout: 3}`: the run ends `done` with no `dialog` row (a panel that showed fails
  the wait, and a run cancels it); then the proof polls the path, under a 30 s bound, until the
  file ends with PNG's `IEND` chunk.
- TF12: a run that only notes a save ahead; then File ▸ Save Frame…, `panel {answer: cancel}`
  and `wait {until: "no-sheet"}` ends `done` (the panel showed, and the wait's step row comes
  after the panel's row), and no file is at the noted path; and a `wait {until: "no-sheet",
  timeout: 1}` while a Save Frame panel is up fails as not holding, before a run cancels it.

**Z1**: no `Frame Job: ` line in the instance's log.

A failed row carries `demo_driver_proof.press_report` of each run `Doc.run` ended since the last
check (spec §11 FV-45; TF2's run is polled here and carries none).

`--mutant NAME` breaks the named decision in a copy of the tree (`tree_copy.make_copy`),
builds that copy's app and runs the mutant's rows against it: CAUGHT (exit 0) when a row
fails, SURVIVED (exit 1) otherwise. Twelve: `status-on-main` (TF2: `demo_status` on main, moved
here from `demo_driver_proof.py`), `sibling-kept` (TB2: an unread sibling key kept),
`clip-first-match` (TB4: an ambiguous clip taken as the first), `hit-unchecked` (TB4: an edge's
check gone), `row-unreflected` (TF1: the track index taken as the display row),
`viewer-view-points` (TF7: no `canvasToView`), `scope-unnarrowed` (TF6: `in` looks in the whole
window), `section-state-unread` (TF6: the `states` row gone, so the step fails as not on screen
and posts nothing), `save-ahead-untaken` (TF11: Save Frame's take gone, so its panel shows, the run's
`no-sheet` wait fails, a run cancels it and the file's bound is not waited out),
`ahead-kept` (TF12: the notes not cleared when a run ends), `flag-as-whole` (TB2: a JSON
boolean read as 1 or 0, so the run starts) and `at-unclamped` (TB3: `at` 0 and 1 not held clear
of the trim edges, so Beta is not grabbable there).
A `--mutant` run whose idle wait refused prints "mutant NAME: the control could not be
performed — <sentence>" and exits 2, before any verdict: it is re-run, never scored.

Debug by default (`RC_PROOF_APP=release` for the record). The export sheet's commit is never
pressed here: confirming it writes `FrameJobExportChoice` and counts toward the contribution
reminder (FV-21).
"""

import argparse
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import demo_driver_proof as ddp  # noqa: E402
import demo_idle  # noqa: E402
from demo_driver_proof import Doc, PINS, check, launch  # noqa: E402
from docs_bugs_b5_proof import cube  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
from timeline_transcript_proof import say  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/demo-targets"
HOME = WORK / "home"
SEC = 600_000
BUILD_BOUND = 1500
FOREGROUND_BOUND = 60
AT_ONCE = 1.0
STATUS_BOUND = 0.5
FILE_BOUND = 30
SECTIONS = ["video.reflection", "video.wheels", "video.curves"]
# The Picture and Color sub-tabs' other sections, pinned closed, so the ones a row reads fit on
# screen whatever the owner's domain stores (a Release instance reads it).
CLOSED = ["video.stage_camera", "video.stage_look", "video.behind_subject", "video.layout",
          "video.hide_silent", "video.crop", "video.corner", "video.chroma", "video.cutout",
          "video.cursor", "video.shadow", "video.filters", "video.spotlight", "video.obscure",
          "video.adjustment", "video.qualifier", "video.light", "video.color", "video.look"]
LAUNCH = (ddp.SWITCH + PINS + ddp.LAYOUT
          + [arg for s in SECTIONS for arg in (f"-FrameJobInspectorSection.{s}", "<false/>")]
          + [arg for s in CLOSED for arg in (f"-FrameJobInspectorSection.{s}", "<true/>")]
          + ["-FrameJobSnappingEnabled", "NO"])
PHRASE = "Frame Job cuts video quickly while the editor keeps every take"
LUT_SENTENCE = "look.cube is a LUT: it is not dragged, it is applied to a clip as a look."
IEND = b"IEND\xaeB`\x82"

BACK_ROWS = ["TB1", "TB2", "TB3", "TB4"]
FORE_ROWS = ["TF1", "TF2", "TF3", "TF4", "TF5", "TF6", "TF7", "TF8", "TF9", "TF10", "TF11",
             "TF12"]
ROWS = BACK_ROWS + FORE_ROWS + ["Z1"]

TARGET = "app/Sources/DemoTarget.swift"
TIMELINE = "app/Sources/DemoTargets+Timeline.swift"
VIEWER = "app/Sources/DemoTargets+Viewer.swift"
INSPECTOR = "app/Sources/DemoTargets+Inspector.swift"
EXTENSIONS = "app/Sources/DemoDriverExtensions.swift"
SAVE_FRAME = "app/Sources/EditorViewController+SaveFrame.swift"
RUN = "app/Sources/DemoRun.swift"
DEV = "app/Sources/AgentServer+DevTools.swift"

# name: (rows, edits, the text a failing row must carry or None, expected to survive)
MUTANTS = {
    "status-on-main": (["TF2"], [
        (DEV, '        "open_link", "demo_status",\n', '        "open_link",\n')],
        "demo_status", False),
    "sibling-kept": (["TB2"], [
        (TARGET,
         "        if let extra = object.keys.sorted().first(where: { $0 != key && "
         "!reads.contains($0) }) {\n",
         "        if let extra = object.keys.sorted().first(where: { _ in false }) {\n")],
        "started run", False),
    "clip-first-match": (["TB4"], [
        (TIMELINE, "        guard matches.count <= 1 else {\n", "        guard true else {\n")],
        None, False),
    "hit-unchecked": (["TB4"], [
        (TIMELINE, "        guard answer == .clipEdge(clip.id, side) else {\n",
         "        guard true else {\n")], None, False),
    "row-unreflected": (["TF1"], [
        (TIMELINE, "        owner.layout.row(forTrackIndex: index)\n", "        index\n")],
        None, False),
    "viewer-view-points": (["TF7"], [
        (VIEWER, "        let shown = canvas.canvasToView(point)\n", "        let shown = point\n")],
        None, False),
    "scope-unnarrowed": (["TF6"], [
        (INSPECTOR, "        let inside = views.filter { $0.isDescendant(of: found) }\n",
         "        let inside = views\n")], None, False),
    "section-state-unread": (["TF6"], [
        (EXTENSIONS, "        { ($0 as? InspectorSectionHeader)?.isExpanded },\n", "")],
        None, False),
    "save-ahead-untaken": (["TF11"], [
        (SAVE_FRAME,
         "        if let url = DemoDriver.takeSaveAhead() {\n"
         "            DemoRun.later { land(url, FrameWriter.format(for: url)) }\n"
         "            return\n"
         "        }\n", "")], "a save panel showed", False),
    "ahead-kept": (["TF12"], [
        (RUN, "        DemoDriver.clearAhead()\n", "")], None, False),
    "flag-as-whole": (["TB2"], [
        (INSPECTOR,
         "        guard !isFlag(number), let value = Int(exactly: number.doubleValue), value >= 0 "
         "else {\n",
         "        guard let value = Int(exactly: number.doubleValue), value >= 0 else {\n")],
        None, False),
    "at-unclamped": (["TB3"], [
        (TIMELINE, "            x = min(max(x, rect.minX + grab), rect.maxX - grab)\n",
         "            _ = grab\n")], "not grabbable there", False),
}

state = {}


def wanted(*names):
    return bool(ddp.selected & set(names))


def attempt(body, *names):
    return ddp.attempt(body, *names)


def kinds(status, kind):
    return [row for row in status.get("log", []) if row.get("kind") == kind]


def summary(status):
    return ddp.summary(status)


def frame_of(project):
    fps = project.get("canvas", {}).get("fps", {"num": 30, "den": 1})
    if isinstance(fps, dict):
        num, den = fps.get("num", 30), fps.get("den", 1)
    elif isinstance(fps, (list, tuple)):
        num, den = fps[0], fps[1]
    else:
        num, den = 30, 1
    return SEC * den / num


def hits(status):
    return [row.get("hit", "") for row in kinds(status, "step")]


def per_point(hit):
    found = re.search(r", ([-\d.e]+) per point", hit)
    return float(found.group(1)) if found else None


def zoom_of(hit):
    found = re.search(r", ([\d.]+) pt a second", hit)
    return float(found.group(1)) if found else None


def waits(targets, timeout=5):
    return [{"action": "wait", "until": target, "timeout": timeout, "settle": 0}
            for target in targets]


# ---- the fixture ----------------------------------------------------------------

def added(doc, before):
    return next(c for c in doc.clips() if c["id"] not in before)["id"]


def fixture(client):
    doc = Doc(client, "targets")
    t0 = doc.project()["tracks"][0]["id"]
    doc.call("add_track")
    t1 = doc.project()["tracks"][1]["id"]
    ids = {}

    def add(name, op, **arguments):
        before = {c["id"] for c in doc.clips()}
        doc.call(op, **arguments)
        ids[name] = added(doc, before)

    add("alpha0", "add_text_clip", track=t0, at=0, duration=2 * SEC, text="Alpha")
    add("beta", "add_text_clip", track=t0, at=2 * SEC, duration=2 * SEC, text="Beta")
    add("alpha1", "add_text_clip", track=t1, at=0, duration=2 * SEC, text="Alpha")
    add("tiny", "add_text_clip", track=t1, at=3 * SEC, duration=SEC // 5, text="Tiny")
    add("box", "add_shape_clip", track=t0, at=5 * SEC, duration=4 * SEC)
    doc.call("set_clip", clips=[ids["box"]], patch={"name": "Box"})
    doc.call("add_action", clip=ids["box"], at=SEC, duration=2 * SEC)
    add("adjust", "add_adjustment_clip", track=t1, at=10 * SEC, duration=4 * SEC)
    WORK.mkdir(parents=True, exist_ok=True)
    wav = say("demo-targets", PHRASE)
    state["wav_media"] = doc.call("import_media", path=str(wav))["media"]
    state["wav_name"] = Path(wav).name
    add("speech", "add_clip", track=t0, media=state["wav_media"], at=10 * SEC)
    look = WORK / "look.cube"
    cube(look)
    state["lut_media"] = doc.call("import_media", path=str(look))["media"]
    doc.call("add_marker", at=int(9.5 * SEC), name="Mark")
    doc.call("set_video", clips=[ids["alpha0"]],
             patch={"reflection": {"opacity": 0.35, "height": 0.5, "gap": 0, "falloff": 1}})
    state.update(ids=ids, t0=t0, t1=t1)
    state["frame"] = frame_of(doc.project())
    return doc


def words(doc, bound=60):
    """The Transcript tab's tokens, read on the Mac: (index, text) of each."""
    doc.call("select_inspector_tab", tab="transcript")
    shown = doc.call("transcript_view", wait=bound)
    return [(t["index"], t["text"]) for t in shown.get("tokens", [])]


def plain(text):
    return text.strip(" \t\n.,;:!?\"'()-").lower()


def word_target(tokens, at):
    index, text = tokens[at]
    same = [i for i, t in tokens if plain(t) == plain(text)]
    target = {"word": text}
    if len(same) > 1:
        target["nth"] = same.index(index)
    return index, target


# ---- background -----------------------------------------------------------------

BOGUS = {"action": "bogus"}
TB1_LISTS = {
    "clip": [{"action": "move", "target": {"clip": "Beta", "track": 0, "nth": 0, "at": 0.25}}],
    "edge": [{"action": "move", "target": {"edge": {"clip": "Beta", "side": "end"}}}],
    "timeline": [{"action": "move", "target": {"timeline": {"time": 3.5, "track": "Track 1"}}}],
    "ruler": [{"action": "click", "target": {"ruler": 2.5}}],
    "playhead": [{"action": "drag", "from": {"playhead": True}, "to": {"ruler": 1}}],
    "action": [{"action": "drag", "from": {"action": {"clip": "Box", "number": 1,
                                                       "edge": "start"}}, "by": [10, 0]}],
    "inspector": [{"action": "click", "target": {"inspector": "Clip/Picture"}}],
    "section": [{"action": "click", "target": {"section": "Transform"}, "state": True}],
    "in": [{"action": "slide", "target": {"slider": "Opacity", "in": "Reflection"},
            "value": 20},
           {"action": "click", "target": {"id": "x", "at": [0.5, 0.5], "in": "Transform"}}],
    "viewer": [{"action": "move", "target": {"viewer": [100, 200]}}],
    "handle": [{"action": "move", "target": {"handle": {"clip": 3, "which": "rotation"}}}],
    "media": [{"action": "drag", "from": {"media": "a.wav", "nth": 1},
               "to": {"timeline": {"time": 1, "track": 0}}, "modifiers": ["opt"]}],
    "word": [{"action": "click", "target": {"word": "take", "nth": 0}}],
    "wheel": [{"action": "drag", "from": {"wheel": "lift"},
               "to": {"wheel": "lift", "at": [0.1, -0.1]}}],
    "strip": [{"action": "drag", "from": {"strip": "gamma"}, "to": {"strip": "gamma", "at": -0.5}}],
    "curve": [{"action": "drag", "from": {"curve": [0.5]}, "to": {"curve": [0.5, 0.7]}}],
    "no-sheet": [{"action": "wait", "until": "no-sheet", "timeout": 2}],
    "save": [{"action": "panel", "answer": "save", "file": "/tmp/frame.png", "ahead": True}],
}
TB2_REFUSALS = [
    ({"clip": "Alpha", "side": "end"}, "target clip takes no side"),
    ({"clip": "Alpha", "ruler": 2}, "a target holds one kind key"),
    ({"clip": "Alpha", "at": 1.5}, "at is a fraction 0…1 along the clip"),
    ({"edge": {"clip": "Alpha", "side": "middle"}}, "side is start or end"),
    ({"handle": {"clip": "Box", "which": "corner"}}, "which is top-left"),
    ({"wheel": "offset"}, "wheel is lift, gamma or gain"),
    ({"curve": [0.1, 0.2, 0.3]}, "curve is [input] or [input, output]"),
    ({"clip": True}, "clip needs clip, a clip's shown name or its whole id"),
    ({"clip": "Alpha", "track": False}, "track is a track's name or its index"),
    ({"action": {"clip": "Box", "number": True}}, "action's number is 1 or more"),
]
TB2_STEPS = [
    ({"action": "panel", "answer": "save", "file": "/tmp/x.png"},
     "a save answer is given ahead (file, ahead: true)"),
    ({"action": "panel", "answer": "choose"},
     "panel's answer choose is not taken: Frame Job has no folder chooser"),
]


def refused(doc, steps, text, at):
    """None when `steps` are refused at step `at` with `text`; else what happened."""
    try:
        answer = doc.call("demo_run", steps=steps)
        return f"started run {answer.get('run')}"
    except mcp.ToolError as error:
        if text not in str(error) or f"Step {at}" not in str(error):
            return str(error)
    return None


def background_rows(doc):
    ids = state["ids"]

    def tb1():
        wrong = []
        for kind, steps in TB1_LISTS.items():
            why = refused(doc, steps + [BOGUS], f"Step {len(steps)}: bogus is not an action",
                          len(steps))
            if why:
                wrong.append(f"{kind}: {why}")
        check("TB1", not wrong, f"{len(TB1_LISTS)} lists, each refused at its bogus last step"
              if not wrong else f"WRONG {wrong}")
    if wanted("TB1"):
        attempt(tb1, "TB1")

    def tb2():
        wrong = []
        for target, text in TB2_REFUSALS:
            why = refused(doc, [{"action": "move", "target": target}], text, 0)
            if why:
                wrong.append(f"{target}: {why}")
        for step, text in TB2_STEPS:
            why = refused(doc, [step], text, 0)
            if why:
                wrong.append(f"{step}: {why}")
        check("TB2", not wrong, f"{len(TB2_REFUSALS) + len(TB2_STEPS)} refused by name"
              if not wrong else f"WRONG {wrong}")
    if wanted("TB2"):
        attempt(tb2, "TB2")

    def tb3():
        runs, problems = 0, []

        def run(label, targets):
            nonlocal runs
            status = doc.run(waits(targets))
            runs += 1
            steps = kinds(status, "step")
            ok = (status["state"] == "done" and len(steps) == len(targets)
                  and all("hit" in row for row in steps) and not kinds(status, "down")
                  and status["dispatch"]["tagged"] == 0)
            if not ok:
                problems.append(f"{label}: {summary(status)}, tagged "
                                f"{status['dispatch']['tagged']}")
            return status

        doc.call("set_playhead", t=int(5.5 * SEC))
        doc.call("set_selection", clips=[ids["box"]])
        run("timeline and viewer", [
            {"clip": "Beta"}, {"clip": "Alpha", "track": 0}, {"clip": "Alpha", "nth": 1},
            {"clip": "Beta", "at": 0}, {"clip": "Beta", "at": 1},
            {"edge": {"clip": "Beta", "side": "start"}},
            {"timeline": {"time": 7, "track": 1}}, {"ruler": 1}, {"playhead": True},
            {"action": {"clip": "Box", "number": 1}},
            {"action": {"clip": "Box", "number": 1, "edge": "end"}},
            {"viewer": [200, 150]}, {"handle": {"clip": "Box", "which": "center"}},
            {"handle": {"clip": "Box", "which": "bottom-right"}},
            {"id": "toolbar.play"}, {"id": "timelinebar.split"}, {"id": "viewer.canvas"},
        ])
        doc.call("set_selection", clips=[ids["alpha0"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="picture")
        run("inspector", [
            {"inspector": "Document"}, {"inspector": "Clip"}, {"inspector": "Clip/Picture"},
            {"inspector": "Picture"}, {"section": "Transform"},
            {"slider": "Opacity", "in": "Transform"},
        ])
        # How far down the Reflection section sits depends on the window's height.
        doc.call("select_inspector_tab", tab="clip", sub_tab="picture",
                 section="video.reflection")
        run("reflection", [{"section": "video.reflection"},
                           {"slider": "Opacity", "in": "Reflection"}])
        doc.call("set_selection", clips=[ids["adjust"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.wheels")
        run("wheels", [{"wheel": "gain"}, {"wheel": "lift", "at": [0.1, 0.1]},
                       {"strip": "gamma"}, {"strip": "gain", "at": 0.5}])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.curves")
        doc.run([{"action": "scroll", "target": {"section": "Curves"}, "seconds": 0.2}])
        run("curves", [{"curve": [0.75]}, {"curve": [0.75, 0.9]}])
        doc.call("select_inspector_tab", tab="media")
        run("media", [{"media": state["wav_name"]}, {"media": "look.cube"}])
        tokens = words(doc)
        state["tokens"] = tokens
        if len(tokens) < 4:
            problems.append(f"the transcript read {len(tokens)} words: {tokens}")
        else:
            run("word", [word_target(tokens, 1)[1]])
        status = doc.run([{"action": "wait", "until": "no-sheet", "timeout": 2}])
        runs += 1
        if status["state"] != "done":
            problems.append(f"no-sheet: {summary(status)}")
        check("TB3", not problems, f"{runs} runs, each done with a hit per step and nothing "
              "posted" if not problems else f"PROBLEMS {problems}")
    if wanted("TB3"):
        attempt(tb3, "TB3")

    def tb4():
        wrong, seconds = [], []
        for target, text in [({"clip": "Alpha"}, "2 clips are named Alpha; add track or nth."),
                             ({"edge": {"clip": "Tiny", "side": "end"}},
                              "Tiny's end edge is not grabbable there"),
                             ({"ruler": 9.5}, "A marker sits on the ruler at 9.5 s.")]:
            status = doc.run(waits([target]))
            spent = status.get("ended", 0) - status.get("started", 0)
            seconds.append(round(spent, 3))
            if status["state"] != "failed" or text not in status.get("failure", "") \
                    or spent >= AT_ONCE:
                wrong.append(f"{target}: {summary(status)} in {spent:.3f} s")
        check("TB4", not wrong, f"3 failed at once by name, in {seconds} s (bound {AT_ONCE} s)"
              if not wrong else f"WRONG {wrong}")
    if wanted("TB4"):
        attempt(tb4, "TB4")


# ---- foreground -----------------------------------------------------------------

def foreground_rows(doc):
    client = doc.client
    ids = state["ids"]
    frame = state["frame"]
    began = time.monotonic()

    prepared = doc.call("demo_prepare")
    deadline = time.monotonic() + ddp.ACTIVE_BOUND
    while time.monotonic() < deadline:
        shown = ddp.listing(client, doc.path)
        if shown["active"] and (shown.get("window") or {}).get("key"):
            break
        time.sleep(0.25)
    print(f"  prepared: content {prepared.get('content')}", flush=True)

    def clip(cid):
        return next(c for c in doc.clips() if c["id"] == cid)

    def undo():
        return doc.run([{"action": "key", "keys": "cmd+z"}])

    def near(a, b, tolerance=frame):
        return abs(a - b) <= tolerance + 1e-6

    def tf1():
        status = doc.run([{"action": "drag", "from": {"clip": "Beta"},
                           "to": {"timeline": {"time": 7, "track": 1}}}])
        beta = clip(ids["beta"])
        back = undo()
        after = clip(ids["beta"])
        check("TF1", status["state"] == "done" and beta["track"] == state["t1"]
              and near(beta["start"], 6 * SEC) and back["state"] == "done"
              and after["track"] == state["t0"] and after["start"] == 2 * SEC,
              f"{summary(status)}; Beta on track {beta['track']} at {beta['start'] / SEC:.4f} s "
              f"(want track {state['t1']} at 6 s); after ⌘Z track {after['track']} at "
              f"{after['start'] / SEC:.4f} s")
    if wanted("TF1"):
        attempt(tf1, "TF1")

    def tf2():
        started = doc.call("demo_run", steps=[{
            "action": "drag", "from": {"edge": {"clip": "Alpha", "track": 0, "side": "end"}},
            "to": {"timeline": {"time": 1.5, "track": 0}}, "seconds": 3}])
        answers = []
        deadline = time.monotonic() + ddp.RUN_BOUND
        while time.monotonic() < deadline:
            sent = time.monotonic()
            status = client.call("demo_status", run=started["run"])
            answers.append((time.monotonic() - sent, status["state"], status.get("host_now")))
            if status["state"] != "running":
                break
            time.sleep(0.1)
        down = next((r["t"] for r in kinds(status, "down")), None)
        up = next((r["t"] for r in kinds(status, "up")), None)
        inside = [a for a in answers if a[1] == "running" and a[0] < STATUS_BOUND
                  and down is not None and up is not None and a[2] is not None
                  and down <= a[2] <= up]
        alpha = clip(ids["alpha0"])
        end = alpha["start"] + alpha["duration"]
        back = undo()
        restored = clip(ids["alpha0"])
        slowest = max((a[0] for a in answers), default=float("nan"))
        check("TF2", status["state"] == "done" and near(end, 1.5 * SEC) and inside
              and back["state"] == "done" and restored["duration"] == 2 * SEC,
              f"{summary(status)}; Alpha's end {end / SEC:.4f} s (want 1.5); {len(answers)} "
              f"demo_status answers, {len(inside)} running in under {STATUS_BOUND} s between "
              f"down and up (slowest {slowest:.3f} s); after ⌘Z {restored['duration'] / SEC} s")
    if wanted("TF2"):
        attempt(tf2, "TF2")

    def tf3():
        status = doc.run([{"action": "drag",
                           "from": {"edge": {"clip": "Alpha", "track": 0, "side": "end"}},
                           "to": {"timeline": {"time": 2.5, "track": 0}},
                           "modifiers": ["opt", "shift"]}])
        alpha, beta = clip(ids["alpha0"]), clip(ids["beta"])
        end = alpha["start"] + alpha["duration"]
        back = undo()
        check("TF3", status["state"] == "done" and end == beta["start"]
              and near(end, 2.5 * SEC) and back["state"] == "done",
              f"{summary(status)}; Alpha ends {end / SEC:.4f} s, Beta starts "
              f"{beta['start'] / SEC:.4f} s (want both 2.5)")
    if wanted("TF3"):
        attempt(tf3, "TF3")

    def tf4():
        first = doc.run([{"action": "click", "target": {"ruler": 2}}])
        at_click = doc.call("get_project")["playhead"]
        second = doc.run([{"action": "drag", "from": {"playhead": True},
                           "to": {"ruler": 5}}])
        at_drag = doc.call("get_project")["playhead"]
        check("TF4", first["state"] == "done" and second["state"] == "done"
              and near(at_click, 2 * SEC) and near(at_drag, 5 * SEC),
              f"{summary(first)}, {summary(second)}; playhead {at_click / SEC:.4f} s after the "
              f"click, {at_drag / SEC:.4f} s after the drag")
    if wanted("TF4"):
        attempt(tf4, "TF4")

    def tf5():
        before = clip(ids["box"])["actions"][0]
        status = doc.run([{"action": "drag",
                           "from": {"action": {"clip": "Box", "number": 1, "edge": "end"}},
                           "to": {"timeline": {"time": 8.5, "track": 0}}}])
        after = clip(ids["box"])["actions"][0]
        zoom = zoom_of((hits(status) or [""])[0])
        down, up = (kinds(status, "down") or [{}])[0], (kinds(status, "up") or [{}])[0]
        travel = (up.get("x", 0) - down.get("x", 0)) / zoom * SEC if zoom else None
        want = before["duration"] + travel if travel is not None else None
        back = undo()
        check("TF5", status["state"] == "done" and want is not None
              and near(after["duration"], want) and after["duration"] > before["duration"]
              and back["state"] == "done",
              f"{summary(status)}; the action {before['duration'] / SEC:.4f} → "
              f"{after['duration'] / SEC:.4f} s (want {want / SEC if want else 'n/a'} s at zoom "
              f"{zoom} pt a second)")
    if wanted("TF5"):
        attempt(tf5, "TF5")

    def tf6():
        parts = []
        doc.call("set_selection", clips=[ids["alpha0"]])
        for title, tab, sub in [("Document", "document", None), ("Clip", "clip", None),
                                ("Clip/Picture", "clip", "picture")]:
            status = doc.run([{"action": "click", "target": {"inspector": title}}])
            answer = doc.call("select_inspector_tab")
            ok = status["state"] == "done" and answer["tab"] == tab and (
                sub is None or answer["sub_tab"] == sub)
            parts.append((ok, f"{title}: {summary(status)}, tab {answer['tab']} sub "
                              f"{answer['sub_tab']}"))
        header = doc.run([{"action": "click", "target": {"section": "Transform"},
                           "state": True}])
        drawn = [bool(r.get("drawn_only")) for r in kinds(header, "down")]
        hit = (hits(header) or [""])[0]
        parts.append((header["state"] == "done" and drawn == [True]
                      and hit.endswith("already on"),
                      f"Transform: {summary(header)}, downs drawn {drawn}, hit …{hit[-12:]}"))
        video = clip(ids["alpha0"])["video"]
        reflection = {"slider": "Opacity", "in": "Reflection"}
        slide = doc.run([{"action": "scroll", "target": reflection, "seconds": 0.4},
                         {"action": "slide", "target": reflection, "value": 60, "seconds": 1}])
        after = clip(ids["alpha0"])["video"]
        per = per_point((hits(slide) + ["", ""])[1])
        moved = (after.get("reflection") or {}).get("opacity", 0) * 100
        parts.append((slide["state"] == "done" and per is not None and abs(moved - 60) <= per
                      and after.get("opacity", 1) == video.get("opacity", 1),
                      f"slide: {summary(slide)}, reflection opacity {moved:.3f} for 60 (a point "
                      f"is {per}), Transform's {after.get('opacity', 1)} (was "
                      f"{video.get('opacity', 1)})"))
        check("TF6", all(ok for ok, _ in parts), "; ".join(d for _, d in parts))
    if wanted("TF6"):
        attempt(tf6, "TF6")

    def tf7():
        doc.call("set_playhead", t=int(5.5 * SEC))
        doc.call("set_selection", clips=[ids["box"]])
        canvas = doc.project()["canvas"]
        target = [round(canvas["width"] * 0.4), round(canvas["height"] * 0.45)]
        moved = doc.run([{"action": "drag",
                          "from": {"handle": {"clip": "Box", "which": "center"}},
                          "to": {"viewer": target}}])
        video = clip(ids["box"])["video"]
        x = canvas["width"] / 2 + video.get("x", 0)
        y = canvas["height"] / 2 + video.get("y", 0)
        shape = clip(ids["box"])["shape"]
        scaled = doc.run([{"action": "drag",
                           "from": {"handle": {"clip": "Box", "which": "bottom-right"}},
                           "by": [60, 40]}])
        grown = clip(ids["box"])["shape"]
        # A shape's handles resize its box (`CanvasScaleTarget.box`), not its scale.
        check("TF7", moved["state"] == "done" and abs(x - target[0]) <= 1
              and abs(y - target[1]) <= 1 and scaled["state"] == "done"
              and grown["width"] > shape["width"] and grown["height"] > shape["height"],
              f"{summary(moved)}; center at ({x:.2f}, {y:.2f}) for {target}; "
              f"{summary(scaled)}; box {shape['width']}×{shape['height']} → "
              f"{grown['width']}×{grown['height']}")
    if wanted("TF7"):
        attempt(tf7, "TF7")

    def tf8():
        doc.call("select_inspector_tab", tab="media")
        before = {c["id"] for c in doc.clips()}
        status = doc.run([{"action": "drag", "from": {"media": state["wav_name"]},
                           "to": {"timeline": {"time": 15, "track": 1}}}])
        new = [c for c in doc.clips() if c["id"] not in before]
        log = status.get("log", [])
        downs = [i for i, r in enumerate(log) if r.get("kind") == "down"]
        ups = [i for i, r in enumerate(log) if r.get("kind") == "up"]
        between = [r for r in log[downs[0]:ups[-1]] if r.get("kind") == "move"] \
            if downs and ups else []
        drawn = (bool(downs) and bool(ups) and bool(between)
                 and all(r.get("drawn_only") for r in between)
                 and all(log[i].get("drawn_only") for i in downs + ups))
        landed = (len(new) == 1 and new[0]["track"] == state["t1"]
                  and near(new[0]["start"], 15 * SEC)
                  and (new[0].get("source") or {}).get("media") == state["wav_media"])
        back = undo()
        removed = {c["id"] for c in doc.clips()} == before
        unchanged = doc.clips()
        lut = doc.run([{"action": "drag", "from": {"media": "look.cube"},
                        "to": {"timeline": {"time": 15, "track": 1}}}])
        check("TF8", status["state"] == "done" and drawn and landed and back["state"] == "done"
              and removed and lut["state"] == "failed"
              and LUT_SENTENCE in lut.get("failure", "") and not kinds(lut, "down")
              and doc.clips() == unchanged,
              f"{summary(status)}; {len(between)} moves between press and release, all drawn "
              f"{drawn}; new clips {[(c['track'], c['start'] / SEC, c.get('source')) for c in new]}"
              f"; after ⌘Z removed {removed}; LUT {summary(lut)}, "
              f"{len(kinds(lut, 'down'))} down rows")
    if wanted("TF8"):
        attempt(tf8, "TF8")

    def tf9():
        tokens = state.get("tokens") or words(doc)
        doc.call("select_inspector_tab", tab="transcript")
        first, first_target = word_target(tokens, 1)
        last, last_target = word_target(tokens, 3)
        status = doc.run([{"action": "click", "target": first_target},
                          {"action": "click", "target": last_target, "modifiers": ["shift"]}])
        shown = doc.call("transcript_view")
        check("TF9", status["state"] == "done" and shown.get("selection") == [first, last],
              f"{summary(status)}; selection {shown.get('selection')} for [{first}, {last}] "
              f"({first_target}, {last_target})")
    if wanted("TF9"):
        attempt(tf9, "TF9")

    def tf10():
        doc.call("set_selection", clips=[ids["adjust"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.wheels")
        wheel = doc.run([{"action": "drag", "from": {"wheel": "gain"},
                          "to": {"wheel": "gain", "at": [0.3, -0.2]}}])
        gain = (clip(ids["adjust"])["video"].get("wheels") or {}).get("gain") or {}
        per_wheel = per_point((hits(wheel) or [""])[0])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.curves")
        # The section's header scrolled to the top, so the whole plot shows.
        curve = doc.run([{"action": "scroll", "target": {"section": "Curves"}, "seconds": 0.3},
                         {"action": "drag", "from": {"curve": [0.75]},
                          "to": {"curve": [0.75, 0.9]}}])
        master = (clip(ids["adjust"])["video"].get("curves") or {}).get("master") or []
        per_curve = per_point((hits(curve) + ["", ""])[1])
        on_wheel = (per_wheel is not None and abs(gain.get("x", 0) - 0.3) <= per_wheel
                    and abs(gain.get("y", 0) + 0.2) <= per_wheel)
        on_curve = per_curve is not None and any(
            abs(p[0] - 0.75) <= per_curve and abs(p[1] - 0.9) <= per_curve for p in master)
        check("TF10", wheel["state"] == "done" and on_wheel and curve["state"] == "done"
              and on_curve,
              f"{summary(wheel)}; gain {gain} for (0.3, -0.2), a point {per_wheel}; "
              f"{summary(curve)}; master {master} for [0.75, 0.9], a point {per_curve}")
    if wanted("TF10"):
        attempt(tf10, "TF10")

    def cancel_panel():
        doc.run([{"action": "panel", "answer": "cancel"},
                 {"action": "wait", "until": "no-sheet", "timeout": 5}])

    def tf11():
        path = WORK / "frame.png"
        status = doc.run([
            {"action": "panel", "answer": "save", "file": str(path), "ahead": True},
            {"action": "menu", "path": ["File", "Save Frame…"], "settle": 1.0},
            # Holds at once when no panel showed; a panel that did fails it in 3 s, so a
            # failure never waits out the file's bound (the wait orders nothing about the file).
            {"action": "wait", "until": "no-sheet", "timeout": 3},
        ])
        dialogs = kinds(status, "dialog")
        if dialogs or status["state"] != "done":
            cancel_panel()
            check("TF11", False, f"{summary(status)}; a save panel showed: dialogs "
                  f"{[(d['title'], d['controller']) for d in dialogs]}")
            return
        sent = time.monotonic()
        complete = False
        while time.monotonic() - sent < FILE_BOUND:
            if path.exists() and path.read_bytes().endswith(IEND):
                complete = True
                break
            time.sleep(0.2)
        check("TF11", status["state"] == "done" and complete,
              f"{summary(status)}; no dialog row; {path.name} "
              f"{'complete' if complete else 'NOT complete'} after "
              f"{time.monotonic() - sent:.2f} s (bound {FILE_BOUND} s)")
    if wanted("TF11"):
        attempt(tf11, "TF11")

    def tf12():
        path = WORK / "never.png"
        noted = doc.run([{"action": "panel", "answer": "save", "file": str(path),
                          "ahead": True}])
        shown = doc.run([
            {"action": "menu", "path": ["File", "Save Frame…"]},
            {"action": "panel", "answer": "cancel", "seconds": 0.5, "settle": 0.6},
            {"action": "wait", "until": "no-sheet", "timeout": 5},
        ])
        log = shown.get("log", [])
        panel_at = next((i for i, r in enumerate(log) if r.get("kind") == "panel"), None)
        wait_at = next((i for i, r in enumerate(log) if r.get("kind") == "step"
                        and r.get("index") == 2), None)
        ordered = panel_at is not None and wait_at is not None and wait_at > panel_at
        if shown["state"] != "done":
            cancel_panel()
        held = doc.run([
            {"action": "menu", "path": ["File", "Save Frame…"]},
            {"action": "wait", "seconds": 1},
            {"action": "wait", "until": "no-sheet", "timeout": 1},
        ])
        cancel_panel()
        time.sleep(1)
        check("TF12", noted["state"] == "done" and shown["state"] == "done" and ordered
              and held["state"] == "failed" and "did not appear" in held.get("failure", "")
              and not path.exists(),
              f"noted {summary(noted)}; shown {summary(shown)}, panel row at {panel_at}, wait "
              f"row at {wait_at}; held {summary(held)}; {path.name} "
              f"{'EXISTS' if path.exists() else 'absent'}")
    if wanted("TF12"):
        attempt(tf12, "TF12")

    spent = time.monotonic() - began
    print(f"  the foreground tier took {spent:.1f} s (bound {FOREGROUND_BOUND} s)", flush=True)
    if spent > FOREGROUND_BOUND:
        for row in FORE_ROWS:
            check(row, False, f"the foreground tier took {spent:.1f} s, past {FOREGROUND_BOUND} s")


# ---- the launch -----------------------------------------------------------------

def app_rows(binary):
    launched, log = launch(binary, LAUNCH, "targets")
    try:
        if launched.client is None:
            for row in ddp.selected:
                check(row, False, "the app did not listen")
            return
        print(f"  instance PID {launched.child.pid}", flush=True)
        doc = attempt(lambda: fixture(launched.client), *ddp.selected)
        if doc is None:
            return
        if wanted(*BACK_ROWS):
            background_rows(doc)
        if wanted(*FORE_ROWS):
            if "tokens" not in state and wanted("TF9"):
                state["tokens"] = attempt(lambda: words(doc), "TF9")
            if demo_idle.gate(FORE_ROWS, ddp.selected, check) is None:
                foreground_rows(doc)
        doc.close()
    finally:
        launched.stop()
        ddp.parity(log, "targets")


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK.parent / "demo-targets-mutant"))
    if made is None:
        return None, reason
    for path, anchor, replacement in MUTANTS[name][1]:
        target = Path(made) / path
        text = target.read_text()
        if text.count(anchor) != 1:
            return None, f"the anchor occurs {text.count(anchor)} times in {path}"
        target.write_text(text.replace(anchor, replacement))
    app, reason = tree_copy.build_app(Path(made), BUILD_BOUND)
    return (proof_app.executable(app), None) if app else (None, reason)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    ddp.WORK, ddp.HOME = WORK, HOME
    ddp.selected = set(ROWS)
    if args.mutant:
        ddp.selected = set(MUTANTS[args.mutant][0]) | {"Z1"}
    elif args.only:
        ddp.selected = {r.strip() for r in args.only.split(",") if r.strip()}
        unknown = ddp.selected - set(ROWS)
        if unknown:
            print(f"unknown rows: {sorted(unknown)}")
            return 2
        ddp.selected.add("Z1")
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    HOME.mkdir(parents=True)
    binary = Path(args.app) if args.app else None
    if args.mutant:
        named, _, needle, survivor = MUTANTS[args.mutant]
        print(f"demo targets — the {args.mutant} MUTANT ({', '.join(named)} must "
              f"{'PASS: an expected survivor' if survivor else 'FAIL'})", flush=True)
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    else:
        print(f"demo targets — the editor's targets, the save ahead and the nits "
              f"({proof_app.config()} build)", flush=True)
        if binary is None:
            binary = proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    app_rows(binary)
    if args.mutant and demo_idle.refused:
        print(f"mutant {args.mutant}: the control could not be performed — {demo_idle.refused}")
        return 2
    results = ddp.results
    failed = [name for name, runs in results.items() if not all(ok for ok, _ in runs)]
    passed = [name for name in results if name not in failed]
    print(f"\n{len(passed)}/{len(results)} rows passed" + (f"; failed {failed}" if failed else ""))
    if args.mutant:
        named, _, needle, survivor = MUTANTS[args.mutant]
        hit = [n for n in named if n in failed]
        said = [n for n in hit if needle is None
                or any(needle in detail for ok, detail in results[n] if not ok)]
        if survivor:
            print(f"MUTANT {args.mutant} {'SURVIVED, as expected' if not hit else 'CAUGHT'}")
            return 0 if not hit else 1
        caught = bool(said)
        why = ("failed" if caught else
               "failed, but not for the mutant's reason" if hit else "passed")
        print(f"MUTANT {args.mutant} {'CAUGHT' if caught else 'SURVIVED'}: "
              f"{', '.join(sorted(named))} {why}"
              + (f" (wants {needle!r})" if needle and not caught else ""))
        return 0 if caught else 1
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
