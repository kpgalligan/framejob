#!/usr/bin/env python3
"""The demo driver names the Curves channel picker, a marker's flag and name field, a track
header's switches and a Look tile (road map "feature-videos" FV3h, #687, spec §11
FV-48…FV-51, §7.9m), refuses an id above `UInt32.max` and clicks no tile or field whose centre
is hidden (FV3j, FV-64).

    python3 tools/proof/demo_names_proof.py [--only NB4,NF2] [--mutant NAME] [--app PATH]

Every Frame Job build and foreground run goes through the screen lock
(`python3 tools/demo-video/screen_lock.py <this command>`): a foreground run takes the front and
Doctored's pipeline may be recording on this Mac.

**P1, P2** (no app): `demo_names_probe.swift`, built through `swift_build.build` over
`app/Sources` as `curves_proof.run_probe` builds its probe. P1: a picker 224 × 24 pt is an
accessibility element, role radio group, label "Curve channel", identifier `curves.channels`;
six children in order, each a radio button with its spoken name, `curves.channel.<raw>`, frame
`cellRect(i)` and value 1 only on the channel edited, before and after `state.channel =
.hueHue`. P2: `accessibilityPerformPress()` on the Sat cell answers true and `onSelect` got
`.hueSat` once. A probe that does not build fails P1 and P2 by name.

One launch of the app under test on a scratch home, with `demo_driver_proof.SWITCH`, `PINS` and
`LAYOUT`, the Curves, Look and Markers sections pinned open, `demo_targets_proof.CLOSED` less
`video.look` and the Wheels, Document, Canvas, Frame Rate and Appearance sections pinned closed,
and snapping off, all in the argument domain (nothing written; `mcp.py`'s `DEFAULTS MOVED` guard
is the check). The fixture over MCP: track 0 and a second track named Titles; a text clip on
track 0; an adjustment clip 10–14 s on track 1; markers Marker 1 (2 s), Marker 2 (6 s), two
named Twin (11 s, 12 s), Near A (4 s) and Near B (one frame of the project's rate after it),
added in that order (`add_marker` pushes, so Near A is first in `snapshot.markers`). A section
is brought on screen with `select_inspector_tab {tab, sub_tab, section}`, never by a posted
click on its header.

**Background** (never prepared, the app inactive):
- NB1: one step list per new kind (and `marker` with `field`), each with a bogus last step, is
  refused naming that last step.
- NB2: refused by name: `{"channel": "Luma"}`, `{"header": {"track": 0}}`, `{"header":
  {"track": 0, "switch": "eye"}}`, `{"marker": true}`, `{"marker": "Marker 1", "field":
  "time"}`, `{"look": ""}`, `{"look": "Vivid", "at": [0, 0]}`, and (FV-64) `{"clip":
  4294967296}` and `{"marker": 4294967296}`, one past `UInt32.max`, in their kinds' sentences.
- NB3: `wait {until}` over each of the five (between MCP set-ups) ends `done`, a hit per step
  starting with the class of its view, no `down` row.
- NB4: each a `wait {until}` failed at once, by name, in under 1 s, with no `down` row (the tier
  is never prepared, so a click would be refused for that): `{"marker": "Twin"}`
  ("2 markers are named Twin; name one by its id.") and `{"marker": <Near B's id>}` ("the
  marker <B>'s flag is not grabbable there: the timeline answers marker <A>.": the hit test
  answers the first marker within 6 pt, and B's point, its x plus 3, is in A's zone while the
  two are under 3 pt apart). The zoom is read from NB3's flag hit (`pt a second`); a frame of 3
  pt or more fails the row as its instrument.

Before the foreground tier the proof waits for the Mac to be idle and unlocked
(`demo_idle.gate`, spec §11 FV-46); a refusal fails every selected foreground row by name with
its sentence, never a skip. A row that fails with "another app has the front" (the screen asleep
or locked) met a host condition: it is printed OWED, never scored, and a plain run with only
owed rows exits 2.

**Foreground** (after `demo_prepare` at 1280 × 800: since FV3j it applies the pinned 300 pt
timeline again after sizing the window, where the rescale had left about 225 pt, and the Color
sub-tab's Curves and Look need the taller window; every run together under 75 s), each read
through
`get_project`:
- NF1: the adjustment clip selected, Curves shown: `click {"channel": "Hue"}`, drag
  `{"curve": [120]}` to `{"curve": [120, 60]}`: `hue_hue` holds a point there within one
  point's worth (the hit's `per point`, scaled by the domain's spans for x) and `master` is
  unchanged; then `{"channel": "Sat"}` and `[240]` to `[240, 1.5]`: `hue_sat` holds it.
- NF2: `click {"marker": "Marker 1"}` with count 2, ⌘A, `type` Leopard, Return: that marker's
  name is Leopard, the clip count and every clip's name unchanged; drag `{"marker": "Marker 2"}`
  to `{"ruler": 7}`: its time 7 s to the frame.
- NF3: the Document tab, Markers shown: `click {"marker": "Marker 2", "field": "name"}`, ⌘A,
  `type` Bridge, Return: its name is Bridge, the other markers' names unchanged.
- NF4: `click {"header": {"track": 1, "switch": "lock"}}`: track 1 locked, track 0 not; `click
  {"header": {"track": <track 0's name, else 0>, "switch": "hide"}}`: track 0 hidden, track 1
  not; one ⌘Z each restores it, pressed only after a run that made its edit.
- NF5: Look shown: `click {"look": "Black & White"}`: the clip's `video.look.kind` is
  `black_white`; `click {"look": "None"}`: no look.
- NF6 (FV-64; the window prepared again at 1280 × 720 first, so the inspector scrolls far
  enough): `scroll` to the Look tile None and a 1 s `wait {until}` on it (its hit's frame and the
  scroll view's), then `scroll … by` the gap plus three quarters of the tile's height, so its
  centre is above the scroll view's top and a strip of it shows; the row first checks that strip
  (the `scroll` row's `dy` is the offset asked, so the scroll was not clamped) and fails as its
  instrument when it is not; then `wait {until: {"look": "None"}, timeout: 1}` fails "did not
  appear".
- NF7: the same for `{"marker": <Marker 1's id>, "field": "name"}` on the Document tab, at
  1280 × 560.

A failed row carries `demo_driver_proof.press_report` of each run since the last check (FV-45).

**Z1**: no `Frame Job: ` line in the instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree (`tree_copy.make_copy`), builds
that copy's app and runs the mutant's rows against it: CAUGHT (exit 0) when a row fails for the
mutant's reason, SURVIVED (exit 1) otherwise. Twelve: `channel-cells-gone` (NF1: the picker's
`accessibilityChildren()` answers none), `channel-any-cell` (NF1: the first cell taken whatever
the name), `marker-hit-unchecked` (NB4: the flag's `.marker(id)` check gone, so the step posts
at Near B's point), `marker-first-match` (NB4: the two-match refusal gone),
`marker-field-unnamed` (NF3: the name field's identifier gone), `header-kind-gone` (NF4: the
table row removed), `header-row-unreflected` (NF4: the track index taken as the display row),
`look-kind-gone` (NF5: the table row removed); and FV3j's four: `clip-id-clamped` and
`marker-id-clamped` (NB2: the id read through `UInt32(clamping:)` again), `look-centre-unchecked`
(NF6) and `field-centre-unchecked` (NF7), each the centre guard removed. A `--mutant` run whose
idle wait refused, or that met "another app has the front", prints
"mutant NAME: the control could not be performed — <sentence>" and exits 2, before any verdict:
it is re-run, never scored.

Debug by default (`RC_PROOF_APP=release` for the record). No persisting menu item is performed.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import demo_driver_proof as ddp  # noqa: E402
import demo_idle  # noqa: E402
from demo_driver_proof import Doc, check, launch  # noqa: E402
from demo_targets_proof import CLOSED  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/demo-names"
HOME = WORK / "home"
PROBE = HERE / "demo_names_probe.swift"
SEC = 600_000
BUILD_BOUND = 1500
PROBE_BOUND = 120
FOREGROUND_BOUND = 75
AT_ONCE = 1.0
FRAME_LIMIT = 3.0
FRONT = "another app has the front"

OPEN = ["video.curves", "video.look", "doc.markers"]
SHUT = ([s for s in CLOSED if s != "video.look"]
        + ["video.wheels", "doc.summary", "doc.canvas", "doc.rate", "doc.appearance"])
LAUNCH = (ddp.SWITCH + ddp.PINS + ddp.LAYOUT
          + [arg for s in OPEN for arg in (f"-FrameJobInspectorSection.{s}", "<false/>")]
          + [arg for s in SHUT for arg in (f"-FrameJobInspectorSection.{s}", "<true/>")]
          + ["-FrameJobSnappingEnabled", "NO"])

PROBE_ROWS = ["P1", "P2"]
BACK_ROWS = ["NB1", "NB2", "NB3", "NB4"]
FORE_ROWS = ["NF1", "NF2", "NF3", "NF4", "NF5", "NF6", "NF7"]
ROWS = PROBE_ROWS + BACK_ROWS + FORE_ROWS + ["Z1"]

CURVES = "app/Sources/VideoPane+Curves.swift"
GRADE = "app/Sources/DemoTargets+Grade.swift"
BANDS = "app/Sources/DemoTargets+TimelineBands.swift"
DOCUMENT = "app/Sources/DocumentPane.swift"
EXTENSIONS = "app/Sources/DemoDriverExtensions.swift"
TIMELINE = "app/Sources/DemoTargets+Timeline.swift"
STRIP = 0.75  # the share of a tile's or field's height scrolled above the top (NF6, NF7)
FORE_HEIGHT = 800  # the foreground tier's content height (NF1…NF5)

# name: (rows, edits, the text a failing row must carry or None, expected to survive)
MUTANTS = {
    "channel-cells-gone": (["NF1"], [
        (CURVES, "        return cells\n", "        return []\n")],
        "the Hue channel is not on screen", False),
    "channel-any-cell": (["NF1"], [
        (GRADE, "        guard let cell = cells.first(where: { $0.channel.title == "
                "channel.title }) else {\n",
         "        guard let cell = cells.first else {\n")], "outside the curve's domain", False),
    "marker-hit-unchecked": (["NB4"], [
        (BANDS, "        guard answer == .marker(found.id) else {\n",
         "        guard true else {\n")], "(near) FAIL", False),
    "marker-first-match": (["NB4"], [
        (BANDS, "        guard matches.count <= 1 else {\n", "        guard true else {\n")],
        "(twin) FAIL", False),
    "marker-field-unnamed": (["NF3"], [
        (DOCUMENT, '        name.setAccessibilityIdentifier("doc.marker.\\(id).name")\n', "")],
        "name field is not on screen", False),
    "header-kind-gone": (["NF4"], [
        (EXTENSIONS, '        "header": ([], DemoHeaderTarget.parse),\n', "")],
        "target is one of", False),
    "header-row-unreflected": (["NF4"], [
        (BANDS, "        let row = layout.row(forTrackIndex: index)\n",
         "        let row = index\n")],
        "→ [(True, False), (False, False)] (want track 1 locked)", False),
    "look-kind-gone": (["NF5"], [
        (EXTENSIONS, '        "look": ([], DemoLookTarget.parse),\n', "")],
        "target is one of", False),
    # FV-64: an id above UInt32.max clamped to one again.
    "clip-id-clamped": (["NB2"], [
        (TIMELINE, "        case let number as NSNumber where DemoArgs.id(number) != nil:\n"
                   "            clip = .id(DemoArgs.id(number) ?? 0)\n",
         "        case let number as NSNumber where DemoArgs.whole(number) != nil:\n"
         "            clip = .id(UInt32(clamping: DemoArgs.whole(number) ?? 0))\n")],
        '{"clip": 4294967296}', False),
    "marker-id-clamped": (["NB2"], [
        (BANDS, "        case let number as NSNumber where DemoArgs.id(number) != nil:\n"
                "            marker = .id(DemoArgs.id(number) ?? 0)\n",
         "        case let number as NSNumber where DemoArgs.whole(number) != nil:\n"
         "            marker = .id(UInt32(clamping: DemoArgs.whole(number) ?? 0))\n")],
        '{"marker": 4294967296}', False),
    # FV-48's centre guards (FV-64): a tile or field showing only a strip answered anyway.
    "look-centre-unchecked": (["NF6"], [
        (GRADE, "        guard tile.visibleRect.contains(CGPoint(x: tile.bounds.midX, y: "
                "tile.bounds.midY)) else {\n            return nil\n        }\n", "")],
        "(hidden) FAIL", False),
    "field-centre-unchecked": (["NF7"], [
        (BANDS, "        guard view.visibleRect.contains(CGPoint(x: view.bounds.midX, y: "
                "view.bounds.midY)) else {\n            return nil\n        }\n", "")],
        "(hidden) FAIL", False),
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


def per_point(hit):
    found = re.search(r", ([-\d.e]+) per point", hit)
    return float(found.group(1)) if found else None


def zoom_of(hit):
    found = re.search(r", ([\d.]+) pt a second", hit)
    return float(found.group(1)) if found else None


def fps_of(project):
    fps = project.get("canvas", {}).get("fps", {"num": 30, "den": 1})
    if isinstance(fps, dict):
        return fps.get("num", 30) / fps.get("den", 1)
    if isinstance(fps, (list, tuple)):
        return fps[0] / fps[1]
    return 30.0


# ---- P1, P2: the probe --------------------------------------------------------------

def probe_rows():
    folder = WORK / "probe"
    folder.mkdir(parents=True, exist_ok=True)
    entry = folder / "main.swift"
    entry.write_text(PROBE.read_text())
    try:
        built = swift_build.build(sources=swift_build.app_sources() + [entry],
                                  output=folder / "demo_names_probe",
                                  defines=["FRAMEJOB_DEV_TOOLS"], timeout=1200)
    except swift_build.SwiftBuildFailed as error:
        for name in PROBE_ROWS:
            check(name, False, f"the probe does not build over app/Sources: {error} "
                               f"{error.diagnostics[:6]}")
        return
    answer = folder / "answer.json"
    if answer.exists():
        answer.unlink()
    ran = bounded.run([str(built.binary), str(answer)], PROBE_BOUND,
                      env=bounded.child_env({"CFFIXED_USER_HOME": str(HOME)}))
    try:
        answered = json.loads(answer.read_text())["rows"]
    except (OSError, ValueError, KeyError):
        answered = []
    for name in PROBE_ROWS:
        mine = [r for r in answered if r["name"].split()[0] == name]
        if not mine:
            check(name, False, "the probe did not answer: "
                  + (ran.get("stdout", "") + ran.get("stderr", "")).strip()[-400:])
        for row in mine:
            check(name, row["ok"], row["name"] + ": " + row["detail"])


# ---- the fixture ----------------------------------------------------------------

def added(doc, before):
    return next(c for c in doc.clips() if c["id"] not in before)["id"]


def fixture(client):
    doc = Doc(client, "names")
    t0 = doc.project()["tracks"][0]["id"]
    doc.call("add_track", name="Titles")
    t1 = doc.project()["tracks"][1]["id"]
    before = {c["id"] for c in doc.clips()}
    doc.call("add_text_clip", track=t0, at=0, duration=4 * SEC, text="Card")
    card = added(doc, before)
    before = {c["id"] for c in doc.clips()}
    doc.call("add_adjustment_clip", track=t1, at=10 * SEC, duration=4 * SEC)
    adjust = added(doc, before)
    fps = fps_of(doc.project())
    frame_ticks = round(SEC / fps)
    markers = [("Marker 1", 2 * SEC), ("Marker 2", 6 * SEC), ("Twin", 11 * SEC),
               ("Twin", 12 * SEC), ("Near A", 4 * SEC), ("Near B", 4 * SEC + frame_ticks)]
    for name, at in markers:
        doc.call("add_marker", at=at, name=name)
    listed = doc.project()["markers"]
    ids = {}
    for marker in listed:
        if marker["name"] != "Twin":
            ids[marker["name"]] = marker["id"]
    state.update(t0=t0, t1=t1, card=card, adjust=adjust, fps=fps, frame=SEC / fps, ids=ids,
                 order=[m["id"] for m in listed])
    doc.call("set_selection", clips=[adjust])
    return doc


def clip(doc, cid):
    return next(c for c in doc.clips() if c["id"] == cid)


def marker(doc, mid):
    return next((m for m in doc.project()["markers"] if m["id"] == mid), None)


def track(doc, index):
    return doc.project()["tracks"][index]


# ---- background -----------------------------------------------------------------

BOGUS = {"action": "bogus"}


def nb1_lists():
    return {
        "channel": [{"action": "click", "target": {"channel": "Hue"}}],
        "marker": [{"action": "drag", "from": {"marker": "Marker 2"}, "to": {"ruler": 7}}],
        "field": [{"action": "click", "target": {"marker": "Marker 2", "field": "name"}},
                  {"action": "key", "keys": "cmd+a"}],
        "header": [{"action": "click", "target": {"header": {"track": "Titles",
                                                             "switch": "mute"}}}],
        "look": [{"action": "click", "target": {"look": "Black & White"}}],
    }


NB2_TARGETS = [
    ({"channel": "Luma"}, "Step 0: channel is Master, Red, Green, Blue, Hue or Sat."),
    ({"header": {"track": 0}}, "Step 0: switch is hide, mute, lock, solo or mix."),
    ({"header": {"track": 0, "switch": "eye"}},
     "Step 0: switch is hide, mute, lock, solo or mix."),
    ({"marker": True}, "Step 0: marker is a marker's name or its whole id."),
    ({"marker": "Marker 1", "field": "time"},
     "Step 0: field is name, the Document tab's name field for the marker."),
    ({"look": ""}, "Step 0: look is a look tile's name, as the gallery shows it."),
    ({"look": "Vivid", "at": [0, 0]}, "Step 0: target look takes no at"),
    ({"clip": 4294967296}, "Step 0: clip needs clip, a clip's shown name or its whole id."),
    ({"marker": 4294967296}, "Step 0: marker is a marker's name or its whole id."),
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

    def nb1():
        wrong = []
        lists = nb1_lists()
        for kind, steps in lists.items():
            why = refused(doc, steps + [BOGUS], f"Step {len(steps)}: bogus is not an action",
                          len(steps))
            if why:
                wrong.append(f"{kind}: {why}")
        check("NB1", not wrong, f"{len(lists)} lists, each refused at its bogus last step"
              if not wrong else f"WRONG {wrong}")
    if wanted("NB1"):
        attempt(nb1, "NB1")

    def nb2():
        wrong = []
        for target, text in NB2_TARGETS:
            why = refused(doc, [{"action": "click", "target": target}], text, 0)
            if why:
                wrong.append(f"{json.dumps(target)}: {why}")
        check("NB2", not wrong, f"{len(NB2_TARGETS)} targets refused by name"
              if not wrong else f"WRONG {wrong}")
    if wanted("NB2"):
        attempt(nb2, "NB2")

    def wait_for(target):
        return doc.run([{"action": "wait", "until": target, "timeout": 5, "settle": 0}])

    def nb3():
        runs = []
        doc.call("set_selection", clips=[state["adjust"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.curves")
        runs.append(("channel", wait_for({"channel": "Hue"}), "CurveChannelPicker"))
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.look")
        runs.append(("look", wait_for({"look": "Black & White"}), "LookTileButton"))
        runs.append(("marker", wait_for({"marker": "Marker 1"}), "TimelineContentView"))
        runs.append(("header", wait_for({"header": {"track": 1, "switch": "lock"}}),
                     "TimelineContentView"))
        doc.call("select_inspector_tab", tab="document", section="doc.markers")
        runs.append(("field", wait_for({"marker": "Marker 2", "field": "name"}),
                     "InspectorNameField"))
        wrong, said = [], []
        for name, status, prefix in runs:
            hit = (hits(status) or [""])[0]
            said.append(f"{name} {hit[:70]!r}")
            if status["state"] != "done" or not hit.startswith(prefix) or kinds(status, "down"):
                wrong.append(f"{name}: {summary(status)}, hit {hit[:90]!r}, "
                             f"{len(kinds(status, 'down'))} down rows")
            if name == "marker":
                state["zoom"] = zoom_of(hit)
        check("NB3", not wrong, "; ".join(said) if not wrong else f"WRONG {wrong}")
    if wanted("NB3", "NB4"):
        attempt(nb3, "NB3")

    def nb4():
        parts = []
        zoom = state.get("zoom")
        frame_pt = zoom / state["fps"] if zoom else None
        if frame_pt is None or frame_pt >= FRAME_LIMIT:
            check("NB4", False, f"the instrument: a frame is {frame_pt} pt at zoom {zoom} "
                  f"(want under {FRAME_LIMIT} pt, so Near B's point is in Near A's zone)")
            return
        before = doc.project()

        def at_once(tag, target, sentence):
            # A wait, not a click: the background tier is never prepared, and a run posts only
            # in the prepared window. The throw ends either at once (FV-13).
            status = doc.run([{"action": "wait", "until": target, "timeout": 5, "settle": 0}])
            spent = status.get("ended", 0) - status.get("started", 0)
            ok = (status["state"] == "failed" and sentence in status.get("failure", "")
                  and spent < AT_ONCE and not kinds(status, "down"))
            parts.append((ok, f"({tag}) {summary(status)} in {spent:.3f} s, "
                              f"{len(kinds(status, 'down'))} down rows"))
        at_once("twin", {"marker": "Twin"}, "2 markers are named Twin; name one by its id.")
        a, b = ids["Near A"], ids["Near B"]
        at_once("near", {"marker": b}, f"the marker {b}'s flag is not grabbable there: the "
                f"timeline answers marker {a}.")
        unchanged = doc.project() == before
        parts.append((unchanged, "project " + ("unchanged" if unchanged else "CHANGED")))
        check("NB4", all(ok for ok, _ in parts),
              f"a frame {frame_pt:.2f} pt; "
              + "; ".join(d if ok else d.replace(")", ") FAIL", 1) if d.startswith("(")
                          else d + " FAIL" for ok, d in parts))
    if wanted("NB4"):
        attempt(nb4, "NB4")


# ---- foreground -----------------------------------------------------------------

def points_near(points, x, y, tol_x, tol_y):
    return any(abs(p[0] - x) <= tol_x and abs(p[1] - y) <= tol_y for p in points)


def foreground_rows(doc):
    client = doc.client
    frame = state["frame"]
    ids = state["ids"]
    began = time.monotonic()

    # 800 pt tall (FV3j): `demo_prepare` now applies the pinned 300 pt timeline again after it
    # sizes the window (FV-63), where the rescale had left about 225 pt, so the Color sub-tab's
    # Curves and Look need the taller window to show as they did at FV3h.
    prepared = doc.call("demo_prepare", width=1280, height=FORE_HEIGHT)
    deadline = time.monotonic() + ddp.ACTIVE_BOUND
    while time.monotonic() < deadline:
        shown = ddp.listing(client, doc.path)
        if shown["active"] and (shown.get("window") or {}).get("key"):
            break
        time.sleep(0.25)
    print(f"  prepared: frame {prepared.get('frame')}, content {prepared.get('content')}",
          flush=True)

    def curves():
        return (clip(doc, state["adjust"]).get("video") or {}).get("curves") or {}

    def nf1():
        doc.call("set_selection", clips=[state["adjust"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.curves")
        master = curves().get("master")
        parts = []
        # (channel, input, output, the domain's x span over its y span: the plot is square)
        for name, key, x, y, ratio in (("Hue", "hue_hue", 120, 60, 1.0),
                                       ("Sat", "hue_sat", 240, 1.5, 180.0)):
            status = doc.run([
                {"action": "scroll", "target": {"section": "Curves"}, "seconds": 0.3},
                {"action": "click", "target": {"channel": name}},
                {"action": "drag", "from": {"curve": [x]}, "to": {"curve": [x, y]}}])
            found = curves().get(key) or []
            step = per_point((hits(status) + ["", "", ""])[2])
            ok = (status["state"] == "done" and step is not None
                  and points_near(found, x, y, step * ratio, step))
            parts.append((ok, f"{name}: {summary(status)}; {key} {found} for [{x}, {y}], a "
                              f"point {step}"))
        still = curves().get("master") == master
        parts.append((still, "master " + ("unchanged" if still else f"CHANGED to "
                                          f"{curves().get('master')}")))
        check("NF1", all(ok for ok, _ in parts),
              "; ".join(d if ok else "FAIL " + d for ok, d in parts))
    if wanted("NF1"):
        attempt(nf1, "NF1")

    def nf2():
        one, two = ids["Marker 1"], ids["Marker 2"]
        clips = sorted((c["id"], c.get("name")) for c in doc.clips())
        renamed = doc.run([
            {"action": "click", "target": {"marker": "Marker 1"}, "count": 2},
            {"action": "key", "keys": "cmd+a", "settle": 0.1},
            {"action": "type", "text": "Leopard"},
            {"action": "key", "keys": "return"}])
        name = (marker(doc, one) or {}).get("name")
        same = sorted((c["id"], c.get("name")) for c in doc.clips()) == clips
        moved = doc.run([{"action": "drag", "from": {"marker": "Marker 2"},
                          "to": {"ruler": 7}}])
        at = (marker(doc, two) or {}).get("time")
        ok = (renamed["state"] == "done" and name == "Leopard" and same
              and moved["state"] == "done" and at is not None
              and abs(at - 7 * SEC) <= frame + 1e-6)
        check("NF2", ok,
              f"rename {summary(renamed)}, marker {one} is {name!r} (want 'Leopard'), clips "
              f"{'unchanged' if same else 'CHANGED'}; drag {summary(moved)}, marker {two} at "
              f"{at / SEC if at is not None else None} s (want 7)")
    if wanted("NF2"):
        attempt(nf2, "NF2")

    def nf3():
        two = ids["Marker 2"]
        doc.call("select_inspector_tab", tab="document", section="doc.markers")
        others = {m["id"]: m["name"] for m in doc.project()["markers"] if m["id"] != two}
        status = doc.run([
            {"action": "click", "target": {"marker": "Marker 2", "field": "name"}},
            {"action": "key", "keys": "cmd+a", "settle": 0.1},
            {"action": "type", "text": "Bridge"},
            {"action": "key", "keys": "return"}])
        name = (marker(doc, two) or {}).get("name")
        after = {m["id"]: m["name"] for m in doc.project()["markers"] if m["id"] != two}
        check("NF3", status["state"] == "done" and name == "Bridge" and after == others,
              f"{summary(status)}; marker {two} is {name!r} (want 'Bridge'); the others "
              f"{'unchanged' if after == others else f'CHANGED {others} → {after}'}"
              + ("" if status["state"] == "done" else
                 f"; hits {[h[:60] for h in hits(status)]}"))
    if wanted("NF3"):
        attempt(nf3, "NF3")

    def nf4():
        parts = []

        def flags():
            tracks = doc.project()["tracks"]
            return [(bool(t.get("locked")), bool(t.get("hidden"))) for t in tracks[:2]]

        zero = track(doc, 0).get("name") or 0
        for tag, target, field in (("lock", {"track": 1, "switch": "lock"}, 0),
                                   ("hide", {"track": zero, "switch": "hide"}, 1)):
            before = flags()
            status = doc.run([{"action": "click", "target": {"header": target}}])
            after = flags()
            want = [list(f) for f in before]
            want[1 if tag == "lock" else 0][field] = True
            made = [list(f) for f in after] == want
            back, restored = {"state": "not pressed"}, None
            if status["state"] == "done" and after != before:
                back = doc.run([{"action": "key", "keys": "cmd+z"}])
                restored = flags()
            word = "locked" if tag == "lock" else "hidden"
            parts.append((status["state"] == "done" and made and back["state"] == "done"
                          and restored == before,
                          f"{tag} {json.dumps(target)}: {summary(status)}; (locked, hidden) "
                          f"of tracks 0, 1 {before} → {after} (want track "
                          f"{1 if tag == 'lock' else 0} {word}); after ⌘Z {restored}"))
        check("NF4", all(ok for ok, _ in parts),
              "; ".join(d if ok else "FAIL " + d for ok, d in parts))
    if wanted("NF4"):
        attempt(nf4, "NF4")

    def nf5():
        doc.call("set_selection", clips=[state["adjust"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.look")

        def look():
            return (clip(doc, state["adjust"]).get("video") or {}).get("look")

        bw = doc.run([{"action": "click", "target": {"look": "Black & White"}}])
        applied = look()
        none = doc.run([{"action": "click", "target": {"look": "None"}}])
        removed = look()
        check("NF5", bw["state"] == "done" and (applied or {}).get("kind") == "black_white"
              and none["state"] == "done" and not removed,
              f"Black & White {summary(bw)}, look {applied}; None {summary(none)}, look "
              f"{removed}")
    if wanted("NF5"):
        attempt(nf5, "NF5")

    def strip_row(row, target, select):
        """`scroll` to `target`, then by the gap plus `STRIP` of its height: a strip shows, its
        centre above the top, and a 1 s wait on it must fail (FV-48's centre guard)."""
        parts = []
        select()
        first = doc.run([{"action": "scroll", "target": target, "seconds": 0.3},
                         {"action": "wait", "until": target, "timeout": 1, "settle": 0}])
        found = hits(first) + ["", ""]
        scroll = re.search(r"NSScrollView at (-?\d+),(-?\d+) (\d+)x(\d+)", found[0])
        box = re.match(r"\w+ at (-?\d+),(-?\d+) (\d+)x(\d+)", found[1])
        if first["state"] != "done" or not scroll or not box:
            check(row, False, f"the instrument: the scroll to it {summary(first)}, hits "
                              f"{[h[:80] for h in found[:2]]}")
            return
        sx, sy, sw, sh = (int(v) for v in scroll.groups())
        bx, by, bw, bh = (int(v) for v in box.groups())
        gap = sy + sh - (by + bh)
        offset = gap + round(STRIP * bh)
        second = doc.run([{"action": "scroll", "target": target, "by": [0, offset],
                           "seconds": 0.3}])
        rows = kinds(second, "scroll")
        moved = rows[0].get("dy") if rows else None
        if second["state"] != "done" or moved is None or abs(abs(moved) - offset) > 1:
            check(row, False, f"the instrument: the strip was not made: asked {offset} pt "
                              f"(gap {gap}, height {bh}), the scroll {summary(second)} moved "
                              f"{moved}")
            return
        parts.append((True, f"(strip) ok {bh - round(STRIP * bh)} pt of {bh} show below the "
                            f"top, the centre {round(STRIP * bh) - bh / 2:.0f} pt above it"))
        waited = doc.run([{"action": "wait", "until": target, "timeout": 1, "settle": 0}])
        hidden = (waited["state"] == "failed"
                  and "did not appear" in waited.get("failure", ""))
        parts.append((hidden, f"(hidden) {'ok' if hidden else 'FAIL'} a 1 s wait "
                              f"{summary(waited)}"
                              + ("" if hidden else f", hit {(hits(waited) or [''])[0][:80]!r}")))
        check(row, all(ok for ok, _ in parts), "; ".join(d for _, d in parts))

    def show_look():
        doc.call("set_selection", clips=[state["adjust"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="color", section="video.look")

    # Each in a window short enough that its section scrolls past the strip: the Color sub-tab's
    # pinned rows leave its scroll view 35 pt tall at 560, so NF6 takes 720.
    if wanted("NF6"):
        attempt(lambda: doc.call("demo_prepare", width=1280, height=720), "NF6")
        attempt(lambda: strip_row("NF6", {"look": "None"}, show_look), "NF6")
    if wanted("NF7"):
        attempt(lambda: doc.call("demo_prepare", width=1280, height=560), "NF7")
        attempt(lambda: strip_row(
            "NF7", {"marker": ids["Marker 1"], "field": "name"},
            lambda: doc.call("select_inspector_tab", tab="document", section="doc.markers")),
            "NF7")

    spent = time.monotonic() - began
    print(f"  the foreground tier took {spent:.1f} s (bound {FOREGROUND_BOUND} s)", flush=True)
    if spent > FOREGROUND_BOUND:
        for row in FORE_ROWS:
            check(row, False, f"the foreground tier took {spent:.1f} s, past {FOREGROUND_BOUND} s")


# ---- the launch -----------------------------------------------------------------

def app_rows(binary):
    launched, log = launch(binary, LAUNCH, "names")
    try:
        if launched.client is None:
            for row in ddp.selected - set(PROBE_ROWS):
                check(row, False, "the app did not listen")
            return
        print(f"  instance PID {launched.child.pid}", flush=True)
        doc = attempt(lambda: fixture(launched.client), *(ddp.selected - set(PROBE_ROWS)))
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
        ddp.parity(log, "names")


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK.parent / "demo-names-mutant"))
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
        print(f"demo names — the {args.mutant} MUTANT ({', '.join(named)} must "
              f"{'PASS: an expected survivor' if survivor else 'FAIL'})", flush=True)
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    else:
        print(f"demo names — the channel, marker, header and look targets "
              f"({proof_app.config()} build)", flush=True)
        if binary is None:
            binary = proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    if wanted(*PROBE_ROWS):
        probe_rows()
    if ddp.selected - set(PROBE_ROWS) - {"Z1"} or not wanted(*PROBE_ROWS):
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
