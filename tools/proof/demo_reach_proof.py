#!/usr/bin/env python3
"""The demo driver reaches what a take needs ahead: five open panels answered ahead, a timed wait
that posts nothing, `scroll` to an off-screen target along either axis and by an offset, the pane
sizes re-applied, and a system file panel flagged in the log (road map "feature-videos" FV3j,
spec §11 FV-58…FV-64, §7.9m).

    python3 tools/proof/demo_reach_proof.py [--only RF2,RF7] [--mutant NAME] [--app PATH]

Every Frame Job build and foreground run goes through the screen lock
(`python3 tools/demo-video/screen_lock.py <this command>`): a foreground run takes the front and
Doctored's pipeline may be recording on this Mac.

One launch of the app under test on a scratch home, with `demo_driver_proof.SWITCH` and `PINS`,
the timeline 245 pt and the inspector 320 pt (`LAYOUT` here: not the app's defaults, so a pane
re-applied is told from one left alone), track height 1, safe guides off, the Document tab's five
sections pinned open and snapping off, all in the argument domain (nothing written; `mcp.py`'s
`DEFAULTS MOVED` guard is the check). The fixture over MCP: project `reach` with a 90 s text clip
on track 0 and twelve markers M1…M12 at 1…12 s; `render_frame`'s PNG of it copied under the
proof's scratch folder as `media/a.png`, `b.png`, `c.png` and `d.png`; `c.png` imported into
`reach`; project `missing` with `d.png` imported, saved and closed; project `other`, saved and
closed.

**Background** (never prepared, the app inactive):
- RB1: one step list per new piece of vocabulary (`scroll` with `by` and to the timeline's kinds,
  a section and a `{label, in}`, `choose` on a media row, an open answered ahead, a timed wait),
  each with a bogus last step, is refused naming that last step; `by: [1]` and `by: "up"` are
  refused: "Step 0: by is [dx, dy] in points: x to the right, y down."
- RB2: `[wait {seconds: 0.2}]` ends `done` with no `activate` row (FV-60); a `click` still fails
  naming `demo_prepare`.

Before the foreground tier the proof waits for the Mac to be idle and unlocked (`demo_idle.gate`,
spec §11 FV-46); a refusal fails every selected foreground row by name with its sentence. A row
that fails with "another app has the front" (the screen asleep or locked) met a host condition:
it is printed OWED, never scored, and a `--mutant` run exits 2.

**Foreground** (after `demo_prepare`), each read through `get_project`, the run's log or
`snapshot_ui`; every row that can leave a system panel up cancels it in a `finally`:
- RF1 (FV-63): `demo_prepare` at 1280 × 720, then 1600 × 900: `panes` is 245 and 320 within 1 pt
  both times, and `snapshot_ui`'s `timeline` and `inspector` regions agree within 1 pt.
- RF2 (FV-58): `panel {open, ahead}` with `a.png`, then File ▸ Add Media…: a media's path is the
  file, and no `dialog` row has `file_panel` true.
- RF3: the same with `b.png` and Clip ▸ Add Background ▸ Image….
- RF4 (FV-62): `c.png` moved on disk to `moved/`; `panel {open, ahead}` with the moved file, then
  `choose {media: "c.png", item: "Relink…"}`: its path is the moved file, the log holds a drawn
  `down` and `up` with `button` 1 and a `choose` row, and no `file_panel` row.
- RF5: `d.png` copied to `moved/` and deleted (a move a bookmark cannot follow); `missing`
  reopened shows the Missing media sheet; `panel {open, ahead}`, `click {button: "Locate…"}`:
  the sheet's layout dump (`snapshot_ui {window: sheet}`) reads the chosen path and "Change…";
  `click {button: "Relink"}`: its path is the moved file; no `file_panel` row.
- RF7 (FV-61): in a 1280 × 480 window (the inspector runs the window's full height, and at
  720 pt Timecode shows from the top), on the Document tab scrolled to its top, `{label:
  "Timecode", in: "Appearance"}`
  and `{section: "Markers"}` each fail a 1 s `wait {until}` (the label is answered on screen below
  the fold, #720, so its part reads the fold from the hit's frame: its top under the scroll view's
  bottom); then `scroll` to each brings its top
  within 1 pt of 8 pt under the scroll view's top (the hits' frames; a section header's top is
  its middle plus half of `InspectorMetrics.headerHeight`), each `scroll` row with `dy` not 0 and
  `dx` 0.
- RF8: `{ruler: 35}` fails a 1 s wait; `scroll {ruler: 35}` logs `dx` > 0 and `dy` 0, and the
  ruler then resolves 24 pt right of the header column (`DS.trackHeaderWidth`) within 1 pt;
  `scroll {id: "timeline.content", by: [-200, 0]}` logs `dx` −200 within 1 pt.
- RF9 (FV-59): File ▸ Save As… then `panel {answer: cancel, seconds: 1}` ends `done` with a
  `dialog` row whose `file_panel` is true, and no file panel is left up.
- RF6 (FV-60; run last: it leaves `other` in front): `panel {open, ahead}` with `other`, File ▸
  Open… and `wait {seconds: 1}` end `done` with no `activate` row, and `other` is open.

A failed row carries `demo_driver_proof.press_report` of each run since the last check (FV-45).

**Z1**: no `Frame Job: ` line in the instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree (`tree_copy.make_copy`), builds
that copy's app and runs the mutant's rows against it: CAUGHT (exit 0) when a row fails for the
mutant's reason, SURVIVED (exit 1) otherwise. Ten: `addmedia-panel-shown` (RF2),
`background-panel-shown` (RF3), `relink-panel-shown` (RF4), `locate-panel-shown` (RF5): each
site's open answered ahead never taken, so the system panel shows; `timed-wait-posts` (RB2, RF6:
`wait {seconds}` out of `postsNothing`); `panes-not-reapplied` (RF1); `section-onscreen-only`
and `label-onscreen-only` (RF7: the header's and the label's `visibleRect` guard kept for a
scroll); `timeline-scroll-vertical` (RF8: no timeline place moves x); `file-panel-unflagged`
(RF9). `section-onscreen-only` and `label-onscreen-only` are expected survivors (#720: AppKit
answers a non-empty `visibleRect` for an inspector view scrolled out, so the guards they restore
never bind). RF2–RF5 end their run with a 3 s timed wait, so an out-of-process system panel
that comes up late is still logged. A `--mutant` run whose idle wait refused, or that met "another app has the front",
prints "mutant NAME: the control could not be performed — <sentence>" and exits 2, before any
verdict: it is re-run, never scored.

Debug by default (`RC_PROOF_APP=release` for the record). No persisting menu item is performed.
"""

import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import demo_driver_proof as ddp  # noqa: E402
import demo_idle  # noqa: E402
from demo_driver_proof import Doc, check, launch  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/demo-reach"
HOME = WORK / "home"
MEDIA = WORK / "media"
MOVED = WORK / "moved"
SEC = 600_000
BUILD_BOUND = 1500
FOREGROUND_BOUND = 90
TIMELINE, INSPECTOR = 245, 320
LAYOUT = ["-FrameJobTimelineHeight", str(TIMELINE), "-FrameJobInspectorWidth", str(INSPECTOR),
          "-FrameJobTimelineTrackHeight", "1", "-FrameJobSafeGuidesVisible", "<false/>"]
OPEN = ["doc.summary", "doc.canvas", "doc.rate", "doc.appearance", "doc.markers"]
LAUNCH = (ddp.SWITCH + ddp.PINS + LAYOUT
          + [arg for s in OPEN for arg in (f"-FrameJobInspectorSection.{s}", "<false/>")]
          + ["-FrameJobSnappingEnabled", "NO"])
FRONT = "another app has the front"
BY_SENTENCE = "Step 0: by is [dx, dy] in points: x to the right, y down."
LABEL = {"label": "Timecode", "in": "Appearance"}
SECTION = {"section": "Markers"}
RULER = 35
# A system open panel is served out of process and can take a second or two to come up: a run
# that might show one lasts long enough for its `dialog` row (a timed wait posts nothing).
PANEL_WAIT = {"action": "wait", "seconds": 3, "settle": 0}

BACK_ROWS = ["RB1", "RB2"]
FORE_ROWS = ["RF1", "RF2", "RF3", "RF4", "RF7", "RF8", "RF9", "RF5", "RF6"]
ROWS = BACK_ROWS + FORE_ROWS + ["Z1"]

STEP = "app/Sources/DemoStep.swift"
DRIVER = "app/Sources/DemoDriver.swift"
EDITOR = "app/Sources/EditorViewController.swift"
ADD_CLIPS = "app/Sources/EditorViewController+AddClips.swift"
MEDIA_COMMANDS = "app/Sources/MediaPaneCommands.swift"
RELINK = "app/Sources/RelinkSheetController.swift"
INSPECTOR_TARGETS = "app/Sources/DemoTargets+Inspector.swift"
CONTROLS = "app/Sources/DemoDriverTargets+Controls.swift"
SCROLL = "app/Sources/DemoTargets+Scroll.swift"
EVENTS = "app/Sources/DemoRun+Events.swift"
TAKEN = "        if let url = DemoDriver.takeOpenAhead() {\n"
NOT_TAKEN = "        if false, let url = DemoDriver.takeOpenAhead() {\n"

# name: (rows, edits, the text a failing row must carry or None, expected to survive)
MUTANTS = {
    "addmedia-panel-shown": (["RF2"], [
        (EDITOR, "        if let url = DemoDriver.takeOpenAhead() { DemoRun.later { "
                 "document.importMedia([url]) }; return }\n", "")], "(panel) FAIL", False),
    "background-panel-shown": (["RF3"], [(ADD_CLIPS, TAKEN, NOT_TAKEN)], "(panel) FAIL", False),
    "relink-panel-shown": (["RF4"], [(MEDIA_COMMANDS, TAKEN, NOT_TAKEN)], "(panel) FAIL", False),
    "locate-panel-shown": (["RF5"], [(RELINK, TAKEN, NOT_TAKEN)], "(panel) FAIL", False),
    "timed-wait-posts": (["RB2", "RF6"], [
        (STEP, "        case .wait, .waitUntil, .place, .panel: return true\n",
         "        case .waitUntil, .place, .panel: return true\n")], "(wait) FAIL", False),
    "panes-not-reapplied": (["RF1"], [
        (DRIVER, "        editor?.applyStoredPanes()\n", "")], "(1600×900) FAIL", False),
    # Expected survivors (#720): AppKit answers a non-empty `visibleRect` for an inspector view
    # scrolled out of its clip view, so the guards these two restore never bind; RF7 passed
    # under both at FV3j.
    "section-onscreen-only": (["RF7"], [
        (INSPECTOR_TARGETS,
         "($0.id == name || $0.title == name) && (!showing || !$0.header.visibleRect.isEmpty)",
         "($0.id == name || $0.title == name) && !$0.header.visibleRect.isEmpty")],
        "(section) FAIL", True),
    "label-onscreen-only": (["RF7"], [
        (CONTROLS, "!showing || !field.visibleRect.isEmpty, let parent",
         "!field.visibleRect.isEmpty, let parent")], "(label) FAIL", True),
    "timeline-scroll-vertical": (["RF8"], [
        (SCROLL, "x: x != nil, y: y != nil,", "x: false, y: y != nil,")], "(ruler) FAIL", False),
    "file-panel-unflagged": (["RF9"], [
        (EVENTS, '"file_panel": dialog is NSSavePanel,', '"file_panel": false,')],
        "(flag) FAIL", False),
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


def hits(status):
    return [row.get("hit", "") for row in kinds(status, "step")]


def panels_in(status):
    return [(row.get("controller"), row.get("title")) for row in kinds(status, "dialog")
            if row.get("file_panel")]


def source_constant(file, name):
    found = re.search(rf"static let {name}: CGFloat = (\d+)", (ROOT / file).read_text())
    return int(found.group(1)) if found else None


def frame_of(hit, kind):
    """`(x, y, w, h)` in window points (y up) from a hit that begins `<kind> at x,y wxh`."""
    found = re.search(rf"{kind} at (-?\d+),(-?\d+) (\d+)x(\d+)", hit)
    return tuple(int(v) for v in found.groups()) if found else None


def window_point(hit):
    found = re.search(r"at window (-?\d+),(-?\d+)", hit)
    return tuple(int(v) for v in found.groups()) if found else None


class Parts:
    """A row's parts, each `(tag) ok …` or `(tag) FAIL …`."""

    def __init__(self):
        self.items = []

    def add(self, tag, ok, detail):
        self.items.append((bool(ok), f"({tag}) {'ok' if ok else 'FAIL'} {detail}"))

    def check(self, row):
        check(row, all(ok for ok, _ in self.items), "; ".join(d for _, d in self.items))


def opened(client, path):
    """A Doc for a project already open at `path` (no new project made)."""
    doc = Doc.__new__(Doc)
    doc.client, doc.path, doc.a = client, str(path), {"project": str(path)}
    return doc


def panels_up(client):
    """Whether any visible window is a system open or save panel, or holds one as its sheet."""
    try:
        rows = client.call("snapshot_ui").get("windows", [])
    except mcp.ToolError:
        return False
    return any((row.get("sheet") or {}).get("file_panel")
               or row.get("class") in ("NSOpenPanel", "NSSavePanel") for row in rows)


def clear_panels(doc):
    """A system panel a row (or a mutant) left up, cancelled through a `panel` step."""
    if panels_up(doc.client):
        try:
            doc.run([{"action": "panel", "answer": "cancel", "settle": 0}], bound=20)
        except Exception:  # noqa: BLE001 — a clean-up, never a row
            pass


def media_path(doc, media_id=None, wanted_path=None, bound=10):
    """The media paths once one is `wanted_path` (the media `media_id`'s, when given), or after
    `bound` seconds; answers (paths, found)."""
    want = Path(wanted_path).resolve()
    deadline = time.monotonic() + bound
    while True:
        media = doc.project().get("media", [])
        rows = [m for m in media if media_id is None or m["id"] == media_id]
        paths = [m.get("path") for m in rows]
        if any(p and Path(p).resolve() == want for p in paths):
            return paths, True
        if time.monotonic() > deadline:
            return paths, False
        time.sleep(0.25)


# ---- the fixture ----------------------------------------------------------------

def fixture(client):
    doc = Doc(client, "reach")
    track = doc.project()["tracks"][0]["id"]
    doc.call("add_text_clip", track=track, at=0, duration=90 * SEC, text="Card")
    for k in range(1, 13):
        doc.client.call_with("add_marker", {**doc.a, "at": k * SEC, "name": f"M{k}"})
    MEDIA.mkdir(parents=True)
    MOVED.mkdir(parents=True)
    frame = WORK / "frame.png"
    doc.call("render_frame", t=1 * SEC, path=str(frame))
    for name in ("a.png", "b.png", "c.png", "d.png"):
        shutil.copy2(frame, MEDIA / name)
    state["c"] = doc.call("import_media", path=str(MEDIA / "c.png"))["media"]
    missing = Doc(client, "missing")
    state["d"] = missing.call("import_media", path=str(MEDIA / "d.png"))["media"]
    missing.call("save_project")
    missing.close()
    state["missing"] = missing.path
    other = Doc(client, "other")
    other.call("save_project")
    other.close()
    state["other"] = other.path
    doc.call("set_selection", clips=[doc.clips()[0]["id"]])
    return doc


# ---- background -----------------------------------------------------------------

BOGUS = {"action": "bogus"}


def rb1_lists():
    return {
        "scroll-by": [{"action": "scroll", "target": {"id": "timeline.content"},
                       "by": [-200, 0], "seconds": 0.3}],
        "scroll-timeline": [{"action": "scroll", "target": target} for target in (
            {"ruler": RULER}, {"clip": "Card"}, {"playhead": True},
            {"edge": {"clip": "Card", "side": "end"}}, {"timeline": {"time": 40, "track": 0}},
            {"marker": "M3"}, {"header": {"track": 0, "switch": "lock"}})],
        "scroll-inspector": [{"action": "scroll", "target": SECTION},
                             {"action": "scroll", "target": LABEL},
                             {"action": "scroll", "target": {"look": "None"}},
                             {"action": "scroll", "target": {"marker": "M3", "field": "name"}}],
        "choose-media": [{"action": "choose", "target": {"media": "c.png"}, "item": "Relink…"}],
        "open-ahead": [{"action": "panel", "answer": "open", "file": str(MEDIA / "a.png"),
                        "ahead": True}, {"action": "menu", "path": ["File", "Add Media…"]}],
        "timed-wait": [{"action": "wait", "seconds": 0.2}],
    }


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
    def rb1():
        wrong = []
        lists = rb1_lists()
        for kind, steps in lists.items():
            why = refused(doc, steps + [BOGUS], f"Step {len(steps)}: bogus is not an action",
                          len(steps))
            if why:
                wrong.append(f"{kind}: {why}")
        for by in ([1], "up"):
            why = refused(doc, [{"action": "scroll", "target": {"id": "timeline.content"},
                                 "by": by}], BY_SENTENCE, 0)
            if why:
                wrong.append(f"by {by!r}: {why}")
        check("RB1", not wrong, f"{len(lists)} lists refused at their bogus last step; two bad "
              f"by refused by name" if not wrong else f"WRONG {wrong}")
    if wanted("RB1"):
        attempt(rb1, "RB1")

    def rb2():
        parts = Parts()
        waited = doc.run([{"action": "wait", "seconds": 0.2, "settle": 0}])
        parts.add("wait", waited["state"] == "done" and not kinds(waited, "activate"),
                  f"{summary(waited)}, {len(kinds(waited, 'activate'))} activate rows")
        clicked = doc.run([{"action": "click", "target": {"id": "timeline.content"}}])
        parts.add("click", clicked["state"] == "failed"
                  and "demo_prepare" in clicked.get("failure", ""), summary(clicked))
        parts.check("RB2")
    if wanted("RB2"):
        attempt(rb2, "RB2")


# ---- foreground -----------------------------------------------------------------

def prepare(doc, width=1280, height=720, key=True):
    """`demo_prepare`, then the app active (and the window key) within `ddp.ACTIVE_BOUND`."""
    prepared = doc.call("demo_prepare", width=width, height=height)
    deadline = time.monotonic() + ddp.ACTIVE_BOUND
    while time.monotonic() < deadline:
        shown = ddp.listing(doc.client, doc.path)
        if shown["active"] and (not key or (shown.get("window") or {}).get("key")):
            break
        time.sleep(0.25)
    return prepared


def foreground_rows(doc):
    client = doc.client
    began = time.monotonic()
    prepared = prepare(doc)
    print(f"  prepared: frame {prepared.get('frame')}, content {prepared.get('content')}, "
          f"panes {prepared.get('panes')}", flush=True)

    def rf1():
        parts = Parts()
        for width, height in ((1280, 720), (1600, 900)):
            answer = prepare(doc, width, height)
            panes = answer.get("panes") or {}
            shot = doc.call("snapshot_ui", window="editor", path=str(WORK / f"rf1-{width}.png"),
                            layout=False)
            regions = shot.get("regions") or {}
            timeline = (regions.get("timeline") or [0, 0, 0, 0])[3]
            inspector = (regions.get("inspector") or [0, 0, 0, 0])[2]
            ok = (abs(panes.get("timeline", 0) - TIMELINE) <= 1
                  and abs(panes.get("inspector", 0) - INSPECTOR) <= 1
                  and abs(timeline - panes.get("timeline", 0)) <= 1
                  and abs(inspector - panes.get("inspector", 0)) <= 1)
            parts.add(f"{width}×{height}", ok,
                      f"panes {panes} (want timeline {TIMELINE}, inspector {INSPECTOR}); "
                      f"snapshot timeline {timeline}, inspector {inspector}")
        prepare(doc)
        parts.check("RF1")
    if wanted("RF1"):
        attempt(rf1, "RF1")

    def open_ahead(row, file, menu, media_id=None, wanted_path=None):
        parts = Parts()
        try:
            status = doc.run([
                {"action": "panel", "answer": "open", "file": str(file), "ahead": True},
                {"action": "menu", "path": menu, "settle": 1}, PANEL_WAIT])
            paths, found = media_path(doc, media_id, wanted_path or file)
            parts.add("run", status["state"] == "done", summary(status))
            parts.add("media", found, f"paths {paths} (want {wanted_path or file})")
            shown = panels_in(status)
            parts.add("panel", not shown, f"file panels {shown}" if shown else "no file panel")
        finally:
            clear_panels(doc)
        parts.check(row)

    if wanted("RF2"):
        attempt(lambda: open_ahead("RF2", MEDIA / "a.png", ["File", "Add Media…"]), "RF2")
    if wanted("RF3"):
        attempt(lambda: open_ahead("RF3", MEDIA / "b.png",
                                   ["Clip", "Add Background", "Image…"]), "RF3")

    def rf4():
        parts = Parts()
        moved = MOVED / "c.png"
        os.replace(MEDIA / "c.png", moved)
        doc.call("select_inspector_tab", tab="media")
        try:
            status = doc.run([
                {"action": "panel", "answer": "open", "file": str(moved), "ahead": True},
                {"action": "choose", "target": {"media": "c.png"}, "item": "Relink…",
                 "settle": 1}, PANEL_WAIT])
            paths, found = media_path(doc, state["c"], moved)
            downs = [(r.get("button"), r.get("drawn_only")) for r in kinds(status, "down")]
            parts.add("run", status["state"] == "done", summary(status))
            parts.add("media", found, f"media {state['c']} paths {paths} (want {moved})")
            parts.add("menu", downs == [(1, True)] and len(kinds(status, "choose")) == 1,
                      f"downs (button, drawn_only) {downs}, "
                      f"{len(kinds(status, 'choose'))} choose rows")
            shown = panels_in(status)
            parts.add("panel", not shown, f"file panels {shown}" if shown else "no file panel")
        finally:
            clear_panels(doc)
        parts.check("RF4")
    if wanted("RF4"):
        attempt(rf4, "RF4")

    def rf7():
        parts = Parts()
        header = source_constant("app/Sources/InspectorPane.swift", "headerHeight")
        # The inspector runs the window's full height: at 720 pt Appearance's Timecode shows from
        # the top, so the row is taken in a 480 pt tall window, and the 720 pt one restored.
        prepare(doc, 1280, 480)
        doc.call("select_inspector_tab", tab="document", section="doc.summary")
        time.sleep(0.6)  # the tab's first layout settles before "below the fold" is read
        below = {}
        for tag, target in (("label", LABEL), ("section", SECTION)):
            below[tag] = doc.run([{"action": "wait", "until": target, "timeout": 1, "settle": 0}])
        for tag, target in (("label", LABEL), ("section", SECTION)):
            status = doc.run([{"action": "scroll", "target": target, "seconds": 0.4},
                              {"action": "wait", "until": target, "timeout": 1, "settle": 0}])
            found = hits(status) + ["", ""]
            scroll = frame_of(found[0], "NSScrollView")
            rows = kinds(status, "scroll")
            if tag == "label":
                control = re.match(r"(\w+) at", found[1])
                box = frame_of(found[1], control.group(1)) if control else None
                top = box[1] + box[3] if box else None
            else:
                point = window_point(found[1])
                top = point[1] + header / 2 if point and header else None
            gap = scroll[1] + scroll[3] - top if scroll and top is not None else None
            hidden = below[tag]
            if hidden["state"] == "failed" and "did not appear" in hidden.get("failure", ""):
                parts.add(f"{tag} below", True, f"a 1 s wait {summary(hidden)}")
            else:
                # A generic inspector target is answered on screen below the fold (its
                # `visibleRect` is not empty there, #720): the row then reads the fold from the
                # hit's frame against the scroll view's bottom.
                first = frame_of((hits(hidden) + [""])[0], control.group(1)) if (
                    tag == "label" and control) else None
                under = scroll[1] - (first[1] + first[3]) if first and scroll else None
                parts.add(f"{tag} below", under is not None and under >= 0,
                          f"a 1 s wait {summary(hidden)} (answered on screen, #720), its top "
                          f"{under} pt under the scroll view's bottom")
            moved = (len(rows) == 1 and abs(rows[0].get("dy", 0)) >= 0.5
                     and abs(rows[0].get("dx", 1)) < 0.5)
            parts.add(tag, status["state"] == "done" and gap is not None and abs(gap - 8) <= 1
                      and moved,
                      f"{summary(status)}; scroll view {scroll}; top {gap} pt under its top (want "
                      f"8); "
                      f"scroll rows {[(r.get('dx'), r.get('dy')) for r in rows]}")
        prepare(doc)
        parts.check("RF7")
    if wanted("RF7"):
        attempt(rf7, "RF7")

    def rf8():
        parts = Parts()
        width = source_constant("app/Sources/Theme.swift", "trackHeaderWidth")
        ruler = {"ruler": RULER}
        hidden = doc.run([{"action": "wait", "until": ruler, "timeout": 1, "settle": 0}])
        parts.add("off", hidden["state"] == "failed"
                  and "did not appear" in hidden.get("failure", ""), f"a 1 s wait {summary(hidden)}")
        status = doc.run([{"action": "scroll", "target": ruler, "seconds": 0.4},
                          {"action": "wait", "until": ruler, "timeout": 1, "settle": 0}])
        found = hits(status) + ["", ""]
        scroll = frame_of(found[0], "NSScrollView")
        point = window_point(found[1])
        rows = kinds(status, "scroll")
        past = point[0] - (scroll[0] + width) if scroll and point and width else None
        parts.add("ruler", status["state"] == "done" and len(rows) == 1
                  and rows[0].get("dx", 0) > 0 and abs(rows[0].get("dy", 1)) < 0.5
                  and past is not None and abs(past - 24) <= 1,
                  f"{summary(status)}; scroll rows {[(r.get('dx'), r.get('dy')) for r in rows]}; "
                  f"the ruler at {RULER} s {past} pt right of the header column (want 24)")
        back = doc.run([{"action": "scroll", "target": {"id": "timeline.content"},
                         "by": [-200, 0], "seconds": 0.3}])
        rows = kinds(back, "scroll")
        parts.add("by", back["state"] == "done" and len(rows) == 1
                  and abs(rows[0].get("dx", 0) + 200) <= 1,
                  f"{summary(back)}; scroll rows {[(r.get('dx'), r.get('dy')) for r in rows]}")
        parts.check("RF8")
    if wanted("RF8"):
        attempt(rf8, "RF8")

    def rf9():
        parts = Parts()
        try:
            status = doc.run([{"action": "menu", "path": ["File", "Save As…"]},
                              {"action": "panel", "answer": "cancel", "seconds": 1}])
            flagged = panels_in(status)
            parts.add("flag", status["state"] == "done" and flagged,
                      f"{summary(status)}; file panels {flagged}")
            time.sleep(1)
            left = panels_up(client)
            parts.add("closed", not left, "a file panel is still up" if left else "none left up")
        finally:
            clear_panels(doc)
        parts.check("RF9")
    if wanted("RF9"):
        attempt(rf9, "RF9")

    def rf5():
        parts = Parts()
        moved = MOVED / "d.png"
        shutil.copy2(MEDIA / "d.png", moved)
        (MEDIA / "d.png").unlink()
        client.call("open_project", path=state["missing"])
        other = opened(client, state["missing"])
        try:
            deadline = time.monotonic() + 10
            sheet = None
            while time.monotonic() < deadline and not sheet:
                rows = client.call("snapshot_ui").get("windows", [])
                sheet = next((r["sheet"] for r in rows if r.get("sheet") and r.get("project")
                              and Path(r["project"]).resolve() == Path(state["missing"]).resolve()),
                             None)
                time.sleep(0.25)
            parts.add("sheet", sheet, f"the Missing media sheet {sheet}")
            prepare(other, key=False)
            located = other.run([
                {"action": "panel", "answer": "open", "file": str(moved), "ahead": True},
                {"action": "click", "target": {"button": "Locate…"}, "settle": 0.6},
                PANEL_WAIT])
            png = WORK / "rf5-sheet.png"
            other.call("snapshot_ui", window="sheet", path=str(png))
            texts = [v.get("text") for v in
                     json.loads(png.with_suffix(".layout.json").read_text()).get("views", [])]
            parts.add("locate", located["state"] == "done" and str(moved) in texts
                      and "Change…" in texts,
                      f"{summary(located)}; the sheet reads the path "
                      f"{str(moved) in texts}, Change… {'Change…' in texts}")
            shown = panels_in(located)
            parts.add("panel", not shown, f"file panels {shown}" if shown else "no file panel")
            relinked = other.run([{"action": "click", "target": {"button": "Relink"},
                                   "settle": 0.6}])
            paths, found = media_path(other, state["d"], moved)
            parts.add("relink", relinked["state"] == "done" and found,
                      f"{summary(relinked)}; paths {paths} (want {moved})")
        finally:
            clear_panels(other)
            try:
                client.call("cancel_sheet", project=state["missing"])
            except mcp.ToolError:
                pass
            other.close()
        parts.check("RF5")
    if wanted("RF5"):
        attempt(rf5, "RF5")

    def rf6():
        prepare(doc)
        parts = Parts()
        try:
            status = doc.run([
                {"action": "panel", "answer": "open", "file": state["other"], "ahead": True},
                {"action": "menu", "path": ["File", "Open…"], "settle": 0.5},
                {"action": "wait", "seconds": 1}])
            is_open = False
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and not is_open:
                try:
                    client.call("get_project", project=state["other"])
                    is_open = True
                except mcp.ToolError:
                    time.sleep(0.2)
            parts.add("wait", status["state"] == "done" and not kinds(status, "activate"),
                      f"{summary(status)}, {len(kinds(status, 'activate'))} activate rows")
            parts.add("open", is_open, "other " + ("opened" if is_open else "NOT open"))
        finally:
            try:
                client.call("close_project", project=state["other"], discard=True)
            except mcp.ToolError:
                pass
        parts.check("RF6")
    if wanted("RF6"):
        attempt(rf6, "RF6")

    spent = time.monotonic() - began
    print(f"  the foreground tier took {spent:.1f} s (bound {FOREGROUND_BOUND} s)", flush=True)
    if spent > FOREGROUND_BOUND:
        for row in FORE_ROWS:
            check(row, False, f"the foreground tier took {spent:.1f} s, past {FOREGROUND_BOUND} s")


# ---- the launch -----------------------------------------------------------------

def app_rows(binary):
    launched, log = launch(binary, LAUNCH, "reach")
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
            if demo_idle.gate(FORE_ROWS, ddp.selected, check) is None:
                foreground_rows(doc)
        doc.close()
    finally:
        launched.stop()
        ddp.parity(log, "reach")


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK.parent / "demo-reach-mutant"))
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
        print(f"demo reach — the {args.mutant} MUTANT ({', '.join(named)} must "
              f"{'PASS: an expected survivor' if survivor else 'FAIL'})", flush=True)
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    else:
        print(f"demo reach — panels ahead, a timed wait, scroll and the panes "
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
    owed = sorted(name for name, runs in results.items()
                  if any(not ok and FRONT in detail for ok, detail in runs))
    for name in owed:
        print(f"  OWED {name}: {FRONT} (a host condition, not a score)")
    if args.mutant and owed:
        print(f"mutant {args.mutant}: the control could not be performed — {FRONT} at {owed}")
        return 2
    failed = [name for name, runs in results.items()
              if name not in owed and not all(ok for ok, _ in runs)]
    passed = [name for name in results if name not in failed and name not in owed]
    print(f"\n{len(passed)}/{len(results)} rows passed" + (f"; failed {failed}" if failed else "")
          + (f"; owed {owed}" if owed else ""))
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
    return 1 if failed else 2 if owed else 0


if __name__ == "__main__":
    sys.exit(main())
