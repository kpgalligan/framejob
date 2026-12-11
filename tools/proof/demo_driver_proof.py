#!/usr/bin/env python3
"""The demo driver's core (road map "feature-videos" FV1a, FV2a, FV3c and FV3d, spec §11
FV-1…FV-12, FV-35, FV-43, FV-45…FV-47, §7.9m).

    python3 tools/proof/demo_driver_proof.py [--only B3,F2] [--mutant NAME] [--app PATH]

Every Frame Job build and foreground run goes through the screen lock
(`python3 tools/demo-video/screen_lock.py <this command>`): a foreground run
takes the front and Doctored's pipeline may be recording on this Mac.

Two launches of the app under test, each on a scratch home; the second pins the inspector
shown and its Transform section open in the argument domain (`PINS`), the editor's layout at the
app's own defaults (`LAYOUT`: timeline 300, inspector 304, track height 1, safe guides off; spec
§11 FV-47), and the graphic's Properties section open (`PICK_PINS`, F9). The fixture is built over MCP
from a text clip: project A holds one 4 s text clip on its first track and a marker at 3 s;
project B is a second saved project, closed.

**Off** (no `-RCDevDemoDriver`): R1, R2, R3 — `demo_prepare`, `demo_run`, `demo_status`
each refuse with the switch's sentence. Z2 — `demo_prepare`, `demo_run`, `demo_status` are
the last three of `dev_tools.DEV_TOOLS`' run, which ends immediately before `import_media`,
and the log's dev-tool marker counts `len(DEV_TOOLS)`.

**Background** (`-RCDevDemoDriver YES`, never prepared, the app inactive):
- B1: one step list per action, together covering every action and every target kind (a
  `pick` on a `{label}` and on an `{id, in}`), each with a bogus last step, is refused naming
  that last step (every step before it parsed).
- B2: an unread key, Return in `type`, `count: 4`, the panel answers `choose` and a plain
  `save` (FV-19's sentences), and four `pick` refusals (no `color`, a color with no `#`, a
  `{tab}` target, an unread `seconds`; FV-35's sentences) are each refused by name; a `save`
  answered ahead parses (refused only at a bogus step after it); and a malformed `start` is
  refused in the argument's own sentence, naming no step.
- B3: on the Clip tab's Picture sub-tab with the text clip selected, a run of `wait {until}`
  over `{button: "Fit to Canvas"}`, `{slider: "Opacity"}`, `{label: "Scale"}`,
  `{tab: "Document"}` and `{id: "toolbar.tips"}` ends `done`, each step row with `hit` and
  `waited`, no `down` row and `dispatch.tagged` 0.
- B4: `wait {until: "idle"}` ends `done`. B5: a missing button fails at its 1 s timeout.
- B6: a `click` fails naming `demo_prepare`, and `perform_menu_item`'s listing says the app
  is still inactive (a run activates only the window `demo_prepare` prepared, FV-4).
- B7: on the Document tab scrolled to Appearance (`select_inspector_tab` with `section`), a run
  of `wait {until}` over `{label: "Timecode"}` (an `inspectorPopupRow`), `{label:
  "Background"}` (an `inspectorColorRow`), `{label: "Fit new clips to canvas"}` (an
  `inspectorCheckRow`) and `{button: "Go"}` (the marker row's `OptionButtonControl`) ends
  `done` with hits beginning `OptionPopupControl`, `OptionSwatchControl`,
  `OptionCheckboxControl` and `OptionButtonControl`: `verify` passed on a live control of each
  class (the title, the label, the items and the `itemPicked:` selector; the swatch has nothing
  to read), with nothing posted.

Before the foreground tier the proof waits for the Mac to be idle and unlocked
(`demo_idle.gate`, spec §11 FV-46): 60 s without keyboard or mouse input, for at most
300 s, a locked console refused at once. A refusal fails every selected foreground row by name
with its sentence ("the idle wait: the console is locked; nothing was posted. Run it again
with the Mac unlocked." or "the idle wait: no 60 s without keyboard or mouse input in 300 s;
nothing was posted. Run it again when the Mac is free."), never a skip. The wait is outside
the foreground tier's bound; the background rows never wait.

**Foreground** (same launch, after `demo_prepare`; all runs together under 45 s):
- F1: `demo_prepare`'s content is 1280 × 720 and `active` and the window's `key` turn true
  within 10 s, the seconds printed (FV-4's measurement; a failure by name, never a skip).
- F2: `menu` Clip ▸ Split, `set_playhead`, Clip ▸ Split again: 3 clips; `key cmd+z`: 2.
- F3: `slide {slider: "Opacity"}` to 40 over 2 s lands within one point's worth of 40 (the
  step's hit says what a point is worth), `demo_status` asked mid-slide answers `running` in
  under 0.5 s, and one `key cmd+z` puts the opacity back.
- F4, four parts, each read through `get_project` or the log: (a) `click {tab: "Document"}`,
  a `scroll` to the Timecode row, `click {label: "Fit new clips to canvas"}` with no `state`,
  then `choose {label: "Timecode"}` "Milliseconds" leave `fit_new_clips` and `timecode_frames`
  false, the click's `down` not `drawn_only` and one `choose` row; (b) the same click and
  `choose` "Frames" in a second run leave both true again (a posted click toggles every time,
  and index 0 is reached, which a garbage index never is); (c) that click with `state: false`
  alone ends `failed` with "state is not read on an OptionCheckboxControl", no `step` and no
  `down` row, and `fit_new_clips` unchanged; (d) File ▸ Export…, `click {button: "Burn in
  timecode"}` with `state: true` twice and `state: false` twice, then `click {button:
  "Cancel"}`: the second and fourth are `drawn_only` with hits ending "already on" and "already
  off", the third's `down` is not, and no sheet is left (the sheet remembers a choice only when
  an export is confirmed, so no default moves).
- F5: File ▸ Export… logs a `dialog` row with `past`; `click {button: "Cancel"}` closes the
  sheet (`cancel_sheet` then refuses: no sheet).
- F6: File ▸ Save As…, then `panel {answer: cancel}`: no sheet is left.
- F7: `panel {answer: open, file: B, ahead: true}`, then File ▸ Open…: B opens, and the run
  logs no `dialog` row.
- F9 (run before F7, which leaves project B in front): a graphic written with a `color`
  property Tint and a `number` Size, inserted and selected, on the Clip tab's Graphic sub-tab:
  (a) `pick {label: "Tint", in: "graphic.properties"}` "#2a9d8f" ends `done`, the clip's
  `graphic.props.tint` reads "#2a9d8f", and the log holds one `pick` row (`shown` and
  `was_open` false) after a `drawn_only` `down` and `up`, a step `hit` on an
  `OptionSwatchControl`, and no `dialog` row; (b) a second pick "#e76f51" then `key cmd+z` ends
  `done` with one `pick` row, no `activate` or `dialog` row, and `tint` back at "#2a9d8f" (one
  ⌘Z takes back one pick); `redo`, `undo` and a second `undo` answer "Graphic Tint" with
  "#e76f51", "#2a9d8f" and no `tint`, the clip still there; (c) `pick` on Size ends `failed`
  with "not a color swatch" in under 1 s, with no `step`, `pick` or `down` row and `tint`
  unchanged.
- F8: over every foreground run's log: each row's keys are its kind's (§7.9m: a drawn drag's
  `move` may carry `drawn_only`, a save-ahead `panel` row its `file` and `directory`, a `scroll`
  row `dx` beside `dy` and a `dialog` row `file_panel`, spec §11 FV-59, FV-61), `t` never
  falls, each `down` is followed by an `up` of the same `drawn_only` in post-time order
  (`press_pairs`, FV-43), at least one row was re-timed at dispatch (`posted` ≤ `t`), every posted
  `down` carries `press` and at least one carries `dispatched`, and every point lies inside the
  screen.

A failed row carries "; presses: " and the press report (`press_report`, FV-45) of every run
`Doc.run` ended since the last `check`: each posted down's ordinal since `demo_prepare`, its
classes, its step, the seconds around it and its two states. `demo_lane_proof.py` and
`demo_targets_proof.py` import `check` and `Doc`, so their failed rows carry it too.

**Z1**: no `Frame Job: ` line in either instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree (`tree_copy.make_copy`),
builds that copy's app and runs the mutant's rows against it: CAUGHT (exit 0) when a row
fails, SURVIVED (exit 1) otherwise. Sixteen: `switch-ignored` (R1–R3), `unread-key-kept` (B2),
`activate-unprepared` (B6), `reader-renamed` (B7: the pop-up's `items` read as a name no
control has), `selector-renamed` (B7: the pop-up's selector a name it does not answer to),
`post-times` (F8), `menu-ungrouped` (F2), `state-always-posted` (F4 (d)), `house-state-read`
(F4 (c): a house checkbox's `state` waited for as "not on screen"), and FV2a's six:
`pick-color-unchecked` (B2: the `#rrggbb` check dropped), `pick-any-view` (F9 (c): a view with
no swatch waited for as "not on screen"), `pick-ungrouped` (F9 (b): the pick outside its undo
group; an expected survivor, since an ungrouped edit in a run-loop block already lands as its
own undo step, FV-35), `pick-panel-left` (F9 (a): the closing `orderOut` removed),
`pick-panel-opaque` (F9 (a): the panel not made transparent) and
`pick-unsent` (F9 (a): the panel's action never sent; an expected survivor, since AppKit sends
a continuous panel's action when its color is set, FV-35). `status-on-main` moved to
`demo_targets_proof.py` (FV1b, spec §11 FV-21), whose TF2 asks `demo_status` while the lane
holds main. FV3c's `press-dispatch-unlogged` (F8: the line writing a press's `dispatched` state
removed; FV-45).
A `--mutant` run whose idle wait refused prints "mutant NAME: the control could not be
performed — <sentence>" and exits 2, before any verdict: it is re-run, never scored.

Debug by default (`RC_PROOF_APP=release` for the record). No media file is needed.
"""

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import demo_idle  # noqa: E402
import dev_tools  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/demo-driver"
HOME = WORK / "home"
SEC = 600_000
CALL_BOUND = 120
BUILD_BOUND = 1500
RUN_BOUND = 30
ACTIVE_BOUND = 10
FOREGROUND_BOUND = 45
STATUS_BOUND = 0.5
SWITCH = ["-RCDevDemoDriver", "YES"]
# A Release instance reads the owner's own defaults domain, where Transform (Opacity, Fit to
# Canvas: B3, F3) may be stored collapsed; the argument domain pins it open and the inspector
# shown, writing nothing (as `docs_bugs_c4_proof.py`'s PINS).
PINS = ["-FrameJobInspectorCollapsed", "NO",
        "-FrameJobInspectorSection.video.transform", "<false/>"]
# The `on` launch only: the graphic's Properties section open (F9). `PINS` is imported by
# `demo_targets_proof.py` and stays as it is.
PICK_PINS = ["-FrameJobInspectorSection.graphic.properties", "<false/>"]
# The editor's layout at the app's own defaults (spec §11 FV-47): a Release instance reads the
# owner's domain, where `FrameJobTimelineHeight` 161 and `FrameJobInspectorWidth` 439 put TB3,
# TF1–TF3, TF5, TF6, TF8 and TF9's targets off screen. `defaultTimelineHeight` 300,
# `defaultInspectorWidth` (`DS.panelWidth`) 304, `trackHeight` 1, safe guides off; plain digit
# strings, which `double(forKey:)` and `integer(forKey:)` read. The argument domain only: nothing
# is written. The "on" launch here and `demo_targets_proof.LAUNCH` take it.
LAYOUT = ["-FrameJobTimelineHeight", "300", "-FrameJobInspectorWidth", "304",
          "-FrameJobTimelineTrackHeight", "1", "-FrameJobSafeGuidesVisible", "<false/>"]
DISABLED = "The demo driver is off for this launch. Launch with -RCDevDemoDriver YES"
NAMES = ["demo_prepare", "demo_run", "demo_status"]

OFF_ROWS = ["R1", "R2", "R3", "Z2"]
BACK_ROWS = ["B1", "B2", "B3", "B4", "B5", "B6", "B7"]
FORE_ROWS = ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9"]
ROWS = OFF_ROWS + BACK_ROWS + FORE_ROWS + ["Z1"]

# The keys each log row's kind may carry, besides `kind` and `t` (spec §7.9m).
ROW_KEYS = {
    "move": {"x", "y", "posted", "drawn_only"},
    "down": {"x", "y", "button", "count", "modifiers", "drawn_only", "posted", "press",
             "dispatched"},
    "up": {"x", "y", "button", "count", "modifiers", "drawn_only", "posted"},
    "key": {"keys", "code"},
    "type": {"text"},
    "menu": {"path", "drawn_only", "already"},
    "choose": {"item", "rect", "keys"},
    "pick": {"color", "shown", "was_open"},
    "scroll": {"x", "y", "dx", "dy"},
    "place": {"window", "frame", "content", "modal", "from"},
    "panel": {"answer", "keys", "drawn_only", "directory", "name", "class", "ahead", "file"},
    "panel_forced": {"answer", "url", "visible"},
    "dialog": {"title", "controller", "modal", "panel", "file_panel", "frame", "content",
               "past"},
    "step": {"index", "action", "hit", "waited"},
    "activate": {"index"},
}
POINTED = {"move", "down", "up", "scroll"}

DRIVER = "app/Sources/DemoDriver.swift"
PARSE = "app/Sources/DemoStep+Parse.swift"
RUN = "app/Sources/DemoRun.swift"
CONTROLS = "app/Sources/DemoDriverControls.swift"
PLAN = "app/Sources/DemoRunPlan.swift"
SCHEDULE = "app/Sources/DemoRun+Schedule.swift"
TARGET_CONTROLS = "app/Sources/DemoDriverTargets+Controls.swift"

# name: (rows, edits, the text a failing row must carry or None, expected to survive)
MUTANTS = {
    "switch-ignored": (["R1", "R2", "R3"], [
        (DRIVER, "    static let isEnabled: Bool = enabledByLaunch()\n",
         "    static let isEnabled: Bool = true\n")], None, False),
    "unread-key-kept": (["B2"], [
        (PARSE, "        if let allowed = keys[kind],\n",
         "        if let allowed = keys[kind], allowed.isEmpty,\n")], "started run", False),
    "activate-unprepared": (["B6"], [
        (RUN, "                if !activationAsked, prepared {\n",
         "                if !activationAsked {\n")], "ACTIVE", False),
    "reader-renamed": (["B7"], [
        (CONTROLS, '        static let popupItems = "items"\n',
         '        static let popupItems = "itemTitles"\n')],
        "OptionPopupControl has no itemTitles", False),
    "selector-renamed": (["B7"], [
        (CONTROLS, '        static let popupPick = "itemPicked:"\n',
         '        static let popupPick = "itemChosen:"\n')],
        "OptionPopupControl has no itemChosen:", False),
    "post-times": (["F8"], [
        (RUN, '        log[index]["posted"] = log[index]["t"]\n', "")], " 0 re-timed", False),
    # FV3c (FV-43, FV-45): a press's dispatched state never written.
    "press-dispatch-unlogged": (["F8"], [
        (RUN, '        log[index]["dispatched"] = DemoPressState.read(at: event.locationInWindow, '
         'in: window)\n', "")], " 0 downs with dispatched", False),
    "menu-ungrouped": (["F2"], [
        (PLAN, "                _ = UIMenu.perform(item, target: target, window: window)\n",
         "                _ = item.action.map { NSApp.sendAction($0, to: target, from: item) }\n")],
        None, False),
    "state-always-posted": (["F4"], [
        (SCHEDULE, "                already = isOn == state\n",
         "                already = false\n")], "(d) FAIL", False),
    "house-state-read": (["F4"], [
        (TARGET_CONTROLS,
         '                throw DemoDriverError(message: "state is not read on an '
         'OptionCheckboxControl: "\n'
         '                    + "click it without state, and set its starting value over MCP '
         'before the run.")\n',
         "                return nil\n")], "(c) FAIL", False),
    "pick-color-unchecked": (["B2"], [
        (PARSE, '        guard hex.hasPrefix("#"), digits.count == 6, hexDigits,\n',
         "        guard !hex.isEmpty || hexDigits,\n")], "started run", False),
    "pick-any-view": (["F9"], [
        (TARGET_CONTROLS,
         "            throw DemoDriverError(\n"
         '                message: "\\(target.label) is \\(type(of: root)), not a color '
         'swatch.")\n',
         "            return nil\n")], "(c) FAIL", False),
    # An expected survivor (FV-35, measured twice at FV2a): on this macOS an ungrouped edit made
    # in a run-loop block already lands as its own undo step, so no ⌘Z row tells it from a
    # grouped one; the pick stays grouped (FV-5) as a defence.
    "pick-ungrouped": (["F9"], [
        (PLAN, "                DemoRun.grouped(window, body)\n", "                body()\n")],
        None, True),
    "pick-panel-left": (["F9"], [
        (CONTROLS, "        panel.orderOut(nil)\n        panel.alphaValue = alpha\n",
         "        panel.alphaValue = alpha\n")], "(a) FAIL", False),
    "pick-panel-opaque": (["F9"], [
        (CONTROLS, "        panel.alphaValue = 0\n", "")], "(a) FAIL", False),
    # An expected survivor (FV-35, measured at FV2a): the panel is continuous, so AppKit sends
    # its action when its color is set, and the relay writes from that send alone.
    "pick-unsent": (["F9"], [
        (CONTROLS, "            _ = target.perform(selector, with: panel)\n", "")],
        None, True),
}

results = {}
selected = set(ROWS)
state = {}
# The (status, posted downs before it since `demo_prepare`) of each run `Doc.run` ended since the
# last `check`, whose failed row carries their press report (spec §11 FV-45).
recent = []
presses = {"since_prepare": 0}


def check(name, ok, detail=""):
    reports = [press_report(status, since) for status, since in recent]
    recent.clear()
    if name not in selected:
        return
    if not ok:
        detail += "".join(f"; presses: {report}" for report in reports if report)
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def attempt(body, *names):
    try:
        return body()
    except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
        for name in names:
            check(name, False, f"{type(error).__name__}: {error}")
        return None


def wanted(*names):
    return bool(selected & set(names))


# ---- presses (spec §11 FV-43, FV-45) -----------------------------------------------

PRESS_CLASSES = ["undispatched", "front", "stale-target", "early-up", "delivered"]


def post_time(row):
    return row.get("posted", row["t"])


def press_pairs(log):
    """Each `down` with the row after it by post time (ties by log position) when that row is an
    `up`, else None: a finished log is sorted by `t`, where an early release sits before its
    press, so nothing pairs by log position."""
    rows = [(post_time(row), i, row) for i, row in enumerate(log)
            if row.get("kind") in ("down", "up")]
    ordered = [row for _, _, row in sorted(rows, key=lambda item: (item[0], item[1]))]
    pairs = []
    for k, row in enumerate(ordered):
        if row["kind"] != "down":
            continue
        after = ordered[k + 1] if k + 1 < len(ordered) else None
        pairs.append((row, after if after is not None and after["kind"] == "up" else None))
    return pairs


def press_classes(down, up):
    press, dispatched = down.get("press") or {}, down.get("dispatched")
    classes = []
    if dispatched is None:
        classes.append("undispatched")
    if any(not s.get("active", True) or not s.get("key", True)
           for s in [press] + ([dispatched] if dispatched else [])):
        classes.append("front")
    if dispatched is not None and press.get("hit") != dispatched.get("hit"):
        classes.append("stale-target")
    if up is not None and post_time(up) < down["t"]:
        classes.append("early-up")
    return classes or ["delivered"]


def posted_rows(log):
    return [row for row in log if row.get("kind") in ("move", "down", "up", "key", "type")
            and not row.get("drawn_only")]


def press_report(status, since_prepare):
    """One clause per posted down of the run: its ordinal since `demo_prepare`, its classes, the
    step's hit class, the step before it, an `activate` before it, the seconds since the posted
    row before it and from it to its up, both states in full, and hardware input near it; ""
    for a run that posted no press."""
    log = status.get("log", [])
    steps = [row for row in log if row.get("kind") == "step"]
    activates = [row for row in log if row.get("kind") == "activate"]
    posted = sorted(posted_rows(log), key=post_time)
    clauses = []
    ordinal = since_prepare
    for down, up in press_pairs(log):
        if down.get("drawn_only"):
            continue
        ordinal += 1
        at = post_time(down)
        before = [row for row in steps if row["t"] <= at]
        step = before[-1] if before else {}
        previous = before[-2].get("action") if len(before) > 1 else "run start"
        hit = (step.get("hit") or "no hit").split(" ")[0]
        activated = any(row["t"] < at for row in activates)
        earlier = [row for row in posted if post_time(row) < at]
        gap = f"{at - post_time(earlier[-1]):.3f} s" if earlier else "none"
        held = f"{post_time(up) - at:.3f} s" if up is not None else "no up"
        press, dispatched = down.get("press"), down.get("dispatched")
        idles = [s["idle"] for s in (press, dispatched)
                 if s and isinstance(s.get("idle"), (int, float)) and 0 <= s["idle"] < 1]
        clauses.append(
            f"press {ordinal} [{', '.join(press_classes(down, up))}] step "
            f"{step.get('index', '?')} {step.get('action', '?')} on {hit} after {previous}"
            f"{', after activate' if activated else ''}; {gap} since the last posted row, "
            f"down→up {held}; press {press}; dispatched {dispatched}"
            + (f"; hardware input {min(idles):.3f} s before" if idles else ""))
    return " | ".join(clauses)


# ---- the project and its runs ---------------------------------------------------

class Doc:
    """A project, every call addressed to it."""

    def __init__(self, client, name):
        self.client = client
        self.path = str(WORK / f"{name}.framejob")
        self.a = {"project": self.path}
        client.call("new_project", path=self.path)

    def call(self, tool, **arguments):
        if tool == "demo_prepare":
            presses["since_prepare"] = 0
        return self.client.call_with(tool, {**self.a, **arguments})

    def project(self):
        return self.call("get_project")["project"]

    def clips(self):
        return self.project()["clips"]

    def run(self, steps, bound=RUN_BOUND, during=None):
        """`demo_run` and `demo_status` polled until the run ends; `during(status)` is called
        on each running poll. Answers the last status."""
        started = self.call("demo_run", steps=steps)
        deadline = time.monotonic() + bound
        while True:
            status = self.client.call("demo_status", run=started["run"])
            if status["state"] != "running":
                recent.append((status, presses["since_prepare"]))
                presses["since_prepare"] += sum(
                    1 for row in status.get("log", [])
                    if row.get("kind") == "down" and not row.get("drawn_only"))
                return status
            if during:
                during(status)
            if time.monotonic() > deadline:
                raise TimeoutError(f"run {started['run']} still running after {bound} s")
            time.sleep(0.1)

    def close(self):
        try:
            self.client.call("close_project", project=self.path, discard=True)
        except mcp.ToolError:
            pass


def kinds(status, kind):
    return [row for row in status.get("log", []) if row.get("kind") == kind]


def summary(status):
    return (f"{status['state']}" + (f" ({status['failure']})" if status.get("failure") else "")
            + f", {len(status.get('log', []))} rows")


def listing(client, project):
    return client.call_with("perform_menu_item", {"project": project})


# ---- off ------------------------------------------------------------------------

def off_rows(client, log):
    doc = Doc(client, "off")
    calls = {"R1": ("demo_prepare", {}), "R2": ("demo_run", {"steps": [{"action": "wait"}]}),
             "R3": ("demo_status", {"run": 1})}
    for row, (tool, arguments) in calls.items():
        def one(row=row, tool=tool, arguments=arguments):
            try:
                answer = doc.call(tool, **arguments)
                check(row, False, f"{tool} answered {answer} without the switch")
            except mcp.ToolError as error:
                check(row, DISABLED in str(error), f"{tool} refused: {error}")
        attempt(one, row)

    def z2():
        names = list(client.schemas())
        at = names.index("import_media")
        block = names[at - len(dev_tools.DEV_TOOLS):at]
        marker = dev_tools.dev_marker_count(log)
        check("Z2", block == dev_tools.DEV_TOOLS and dev_tools.DEV_TOOLS[-3:] == NAMES
              and marker == len(dev_tools.DEV_TOOLS),
              f"the {len(dev_tools.DEV_TOOLS)} names before import_media "
              f"{'match' if block == dev_tools.DEV_TOOLS else f'are {block}'}; the last three "
              f"{dev_tools.DEV_TOOLS[-3:]}; the log's marker counts {marker}")
    attempt(z2, "Z2")
    doc.close()


# ---- background -----------------------------------------------------------------

BOGUS = {"action": "bogus"}
B1_LISTS = {
    "move": [{"action": "move", "target": {"id": "toolbar.tips"}},
             {"action": "move", "target": {"id": "toolbar.tips", "at": [0.2, 0.8]}, "glide": 1}],
    "click": [{"action": "click", "target": {"button": "Go"}, "count": 2,
               "modifiers": ["cmd"]},
              {"action": "click", "target": {"label": "Fit new clips to canvas"},
               "state": True, "settle": 0}],
    "slide": [{"action": "slide", "target": {"slider": "Opacity"}, "value": 50, "seconds": 1},
              {"action": "slide", "target": {"id": "some.slider"}, "value": 0.5}],
    "drag": [{"action": "drag", "from": {"row": "Name"}, "to": {"row": 2}},
             {"action": "drag", "from": {"row": -1}, "by": [10, -5],
              "modifiers": ["opt", "shift"], "seconds": 2}],
    "choose": [{"action": "choose", "target": {"label": "Timecode"}, "item": "Milliseconds"},
               {"action": "choose", "target": {"id": "a.popup"}, "item": "A"}],
    "scroll": [{"action": "scroll", "target": {"label": "Timecode"}, "seconds": 0.5},
               {"action": "scroll", "target": {"button": "Go"}},
               {"action": "scroll", "target": {"slider": "Opacity"}}],
    "key": [{"action": "key", "keys": "cmd+shift+z"}, {"action": "key", "keys": "esc"}],
    "type": [{"action": "type", "text": "Hello, world", "rate": 20}],
    "menu": [{"action": "menu", "path": ["Clip", "Split"]},
             {"action": "menu", "path": ["View", "Snapping"], "state": False}],
    "wait": [{"action": "wait", "seconds": 0.1}, {"action": "wait", "until": "idle"},
             {"action": "wait", "until": {"tab": "Clip"}, "timeout": 5}],
    "place": [{"action": "place", "window": "Export Queue", "at": [0.1, 0.2]}],
    "pick": [{"action": "pick", "target": {"label": "Background"}, "color": "#FA8C32"},
             {"action": "pick", "target": {"id": "a.swatch", "in": "doc.appearance"},
              "color": "#2a9d8f", "glide": 0.4, "settle": 1}],
    "panel": [{"action": "panel", "answer": "cancel", "seconds": 0.5},
              {"action": "panel", "answer": "open", "file": "/tmp/x.framejob", "ahead": True}],
}
B2_REFUSALS = [
    ({"action": "move", "target": {"button": "Go"}, "count": 2}, "move takes no count"),
    ({"action": "type", "text": "one\ntwo"}, "no Return"),
    ({"action": "click", "target": {"button": "Go"}, "count": 4}, "count is 1, 2 or 3"),
    ({"action": "panel", "answer": "choose"},
     "panel's answer choose is not taken: Frame Job has no folder chooser"),
    ({"action": "panel", "answer": "save", "file": "/tmp/x.png"},
     "a save answer is given ahead (file, ahead: true)"),
    ({"action": "pick", "target": {"label": "Background"}},
     'pick needs color, "#rrggbb": six hex digits of an sRGB color.'),
    ({"action": "pick", "target": {"label": "Background"}, "color": "FA8C32"},
     'pick needs color, "#rrggbb": six hex digits of an sRGB color.'),
    ({"action": "pick", "target": {"tab": "Document"}, "color": "#FA8C32"},
     'pick\'s target is {"id": …} or {"label": …} of a color swatch.'),
    ({"action": "pick", "target": {"label": "Background"}, "color": "#FA8C32", "seconds": 1},
     "pick takes no seconds (it reads color, target, glide, settle)."),
]
# F9's graphic: a colour property (the swatch a pick sets) and a number (a slider, no swatch).
GRAPHIC = """export const schema = {
  tint: { type: "color", default: "#336699", label: "Tint" },
  size: { type: "number", default: 40, min: 10, max: 100, label: "Size" },
};
export function render(frame, props, ctx) {
  return svg(ctx, `<rect width="${props.size}" height="${props.size}" fill="${props.tint}"/>`);
}
"""
TINT = {"label": "Tint", "in": "graphic.properties"}
B3_TARGETS = [{"button": "Fit to Canvas"}, {"slider": "Opacity"}, {"label": "Scale"},
              {"tab": "Document"}, {"id": "toolbar.tips"}]
B7_TARGETS = [({"label": "Timecode"}, "OptionPopupControl"),
              ({"label": "Background"}, "OptionSwatchControl"),
              ({"label": "Fit new clips to canvas"}, "OptionCheckboxControl"),
              ({"button": "Go"}, "OptionButtonControl")]


def waits(targets, timeout=5):
    return [{"action": "wait", "until": target, "timeout": timeout, "settle": 0}
            for target in targets]


def fixture(client):
    doc = Doc(client, "a")
    track = doc.project()["tracks"][0]["id"]
    doc.call("add_text_clip", track=track, at=0, duration=4 * SEC, text="Demo")
    doc.call("add_marker", at=3 * SEC, name="Three")
    other = Doc(client, "b")
    other.call("save_project")
    other.close()
    state["b"] = other.path
    clip = doc.clips()[0]["id"]
    doc.call("set_selection", clips=[clip])
    state["clip"] = clip
    return doc


def background_rows(doc):
    client = doc.client

    def b1():
        wrong = []
        for action, steps in B1_LISTS.items():
            try:
                answer = doc.call("demo_run", steps=steps + [BOGUS])
                wrong.append(f"{action}: started run {answer.get('run')}")
            except mcp.ToolError as error:
                if f"Step {len(steps)}: bogus is not an action" not in str(error):
                    wrong.append(f"{action}: {error}")
        check("B1", not wrong, f"{len(B1_LISTS)} lists, each refused at its bogus last step"
              if not wrong else f"WRONG {wrong}")
    attempt(b1, "B1")

    def b2():
        wrong = []
        for step, text in B2_REFUSALS:
            try:
                answer = doc.call("demo_run", steps=[step])
                wrong.append(f"{step} started run {answer.get('run')}")
            except mcp.ToolError as error:
                if text not in str(error) or "Step 0" not in str(error):
                    wrong.append(f"{step}: {error}")
        ahead = {"action": "panel", "answer": "save", "file": "/tmp/x.png", "ahead": True}
        try:
            answer = doc.call("demo_run", steps=[ahead, BOGUS])
            wrong.append(f"a save ahead then bogus started run {answer.get('run')}")
        except mcp.ToolError as error:
            if "Step 1: bogus is not an action" not in str(error):
                wrong.append(f"a save ahead did not parse: {error}")
        try:
            answer = doc.call("demo_run", steps=[{"action": "wait", "seconds": 0}],
                              start="nowhere")
            wrong.append(f"a bad start started run {answer.get('run')}")
        except mcp.ToolError as error:
            if "start is [x, y] in global points" not in str(error) or "Step" in str(error):
                wrong.append(f"a bad start: {error}")
        check("B2", not wrong, f"{len(B2_REFUSALS)} refused by name, a save ahead parsed and a "
              "bad start refused naming no step" if not wrong else f"WRONG {wrong}")
    attempt(b2, "B2")

    def b3():
        doc.call("set_selection", clips=[state["clip"]])
        doc.call("select_inspector_tab", tab="clip", sub_tab="picture")
        status = doc.run(waits(B3_TARGETS))
        steps = kinds(status, "step")
        hits = [row.get("hit", "") for row in steps]
        check("B3", status["state"] == "done" and len(steps) == len(B3_TARGETS)
              and all("hit" in row and "waited" in row for row in steps)
              and not kinds(status, "down") and status["dispatch"]["tagged"] == 0,
              f"{summary(status)}; hits {[h.split(' in ')[0] for h in hits]}; "
              f"tagged {status['dispatch']['tagged']}")
    if wanted("B3"):
        attempt(b3, "B3")

    def b4():
        status = doc.run([{"action": "wait", "until": "idle", "timeout": 10}])
        check("B4", status["state"] == "done", summary(status))
    if wanted("B4"):
        attempt(b4, "B4")

    def b5():
        status = doc.run(waits([{"button": "No Such Button"}], timeout=1))
        check("B5", status["state"] == "failed"
              and "did not appear within 1.0 s" in status.get("failure", ""), summary(status))
    if wanted("B5"):
        attempt(b5, "B5")

    def b6():
        status = doc.run([{"action": "click", "target": {"tab": "Document"}}])
        active = listing(client, doc.path)["active"]
        check("B6", status["state"] == "failed" and "demo_prepare" in status.get("failure", "")
              and not kinds(status, "activate") and active is False,
              f"{summary(status)}; the app is {'ACTIVE' if active else 'still inactive'}")
    if wanted("B6"):
        attempt(b6, "B6")

    def b7():
        doc.call("select_inspector_tab", tab="document", section="doc.appearance")
        status = doc.run(waits([target for target, _ in B7_TARGETS]))
        hits = [row.get("hit", "") for row in kinds(status, "step")]
        classes = [name for _, name in B7_TARGETS]
        ok = (status["state"] == "done" and len(hits) == len(classes)
              and all(hit.startswith(name) for hit, name in zip(hits, classes)))
        check("B7", ok, f"{summary(status)}; hits {[h.split(' at ')[0] for h in hits]}")
    if wanted("B7"):
        attempt(b7, "B7")


# ---- foreground -----------------------------------------------------------------

def foreground_rows(doc):
    client = doc.client
    logs = []
    began = time.monotonic()

    def f1():
        prepared = doc.call("demo_prepare")
        content = prepared["content"]
        state["screen"] = prepared.get("screen", {}).get("frame")
        sent = time.monotonic()
        active = key = False
        while time.monotonic() - sent < ACTIVE_BOUND:
            shown = listing(client, doc.path)
            active, key = shown["active"], bool((shown.get("window") or {}).get("key"))
            if active and key:
                break
            time.sleep(0.25)
        seconds = time.monotonic() - sent
        check("F1", content[2:] == [1280, 720] and active and key,
              f"content {content}; active {active}, key {key} after {seconds:.2f} s "
              f"(bound {ACTIVE_BOUND} s); answered active {prepared['active']}, "
              f"key {prepared['key']}")
        return active and key
    if not attempt(f1, *FORE_ROWS):
        for row in FORE_ROWS[1:]:
            check(row, False, "F1 failed: the window was never active and key")
        return

    def kept(status):
        logs.append(status.get("log", []))
        return status

    def f2():
        doc.call("set_selection", clips=[])
        doc.call("set_playhead", t=1 * SEC)
        first = kept(doc.run([{"action": "menu", "path": ["Clip", "Split"]}]))
        doc.call("set_playhead", t=2 * SEC)
        second = kept(doc.run([{"action": "menu", "path": ["Clip", "Split"]}]))
        split = len(doc.clips())
        undo = kept(doc.run([{"action": "key", "keys": "cmd+z"}]))
        undone = len(doc.clips())
        check("F2", all(s["state"] == "done" for s in (first, second, undo))
              and split == 3 and undone == 2 and len(kinds(first, "menu")) == 1,
              f"{summary(first)}, {summary(second)}, {summary(undo)}; {split} clips after two "
              f"splits, {undone} after ⌘Z")
    if wanted("F2", "F8"):
        attempt(f2, "F2")

    def f3():
        clip = doc.clips()[0]["id"]
        doc.call("set_selection", clips=[clip])
        doc.call("select_inspector_tab", tab="clip", sub_tab="picture")
        asked = {}

        def during(status):
            if "seconds" in asked or status["step"] < 1:
                return
            asked.setdefault("since", time.monotonic())
            if time.monotonic() - asked["since"] < 1.0:
                return
            sent = time.monotonic()
            mid = client.call("demo_status", run=status["run"])
            asked["seconds"] = time.monotonic() - sent
            asked["state"] = mid["state"]
        status = kept(doc.run([{"action": "slide", "target": {"slider": "Opacity"},
                                "value": 40, "seconds": 2, "glide": 0.3}], during=during))
        hit = (kinds(status, "step") or [{}])[0].get("hit", "")
        per = float(hit.split(", ")[1].split(" per point")[0]) if " per point" in hit else None
        def opacity():
            return next(c for c in doc.clips() if c["id"] == clip)["video"]["opacity"] * 100
        slid = opacity()
        undo = kept(doc.run([{"action": "key", "keys": "cmd+z"}]))
        back = opacity()
        check("F3", status["state"] == "done" and per is not None and abs(slid - 40) <= per
              and asked.get("state") == "running" and asked.get("seconds", 9) < STATUS_BOUND
              and undo["state"] == "done" and abs(back - 100) < 1e-6,
              f"{summary(status)}; opacity {slid:.3f} for 40 (a point is {per}); demo_status "
              f"mid-slide answered {asked.get('state')} in "
              f"{asked.get('seconds', float('nan')):.3f} s (bound {STATUS_BOUND} s); after ⌘Z "
              f"{back:.3f}")
    if wanted("F3", "F8"):
        attempt(f3, "F3")

    def no_sheet():
        try:
            doc.call("cancel_sheet")
            return False
        except mcp.ToolError as error:
            return "No sheet attached" in str(error)

    def f4():
        fit = {"action": "click", "target": {"label": "Fit new clips to canvas"}}
        parts = []

        def part(name, ok, detail):
            parts.append((ok, f"({name}) {'ok' if ok else 'FAIL'} {detail}"))

        def canvas():
            return doc.project()["canvas"]

        first = kept(doc.run([
            {"action": "click", "target": {"tab": "Document"}},
            {"action": "scroll", "target": {"label": "Timecode"}, "seconds": 0.4},
            dict(fit),
            {"action": "choose", "target": {"label": "Timecode"}, "item": "Milliseconds"},
        ]))
        after = canvas()
        # The tab's click and the checkbox's are posted; the choose draws its own.
        drawn = [bool(row.get("drawn_only")) for row in kinds(first, "down")]
        part("a", first["state"] == "done" and after["fit_new_clips"] is False
             and after["timecode_frames"] is False and drawn == [False, False, True]
             and len(kinds(first, "choose")) == 1,
             f"{summary(first)}; fit_new_clips {after['fit_new_clips']}, timecode_frames "
             f"{after['timecode_frames']}; downs drawn {drawn} (tab, checkbox, choose); "
             f"{len(kinds(first, 'choose'))} choose rows")

        second = kept(doc.run([
            dict(fit),
            {"action": "choose", "target": {"label": "Timecode"}, "item": "Frames"},
        ]))
        after = canvas()
        part("b", second["state"] == "done" and after["fit_new_clips"] is True
             and after["timecode_frames"] is True,
             f"{summary(second)}; fit_new_clips {after['fit_new_clips']}, timecode_frames "
             f"{after['timecode_frames']}")

        third = kept(doc.run([{**fit, "state": False}]))
        after = canvas()
        part("c", third["state"] == "failed"
             and "state is not read on an OptionCheckboxControl" in third.get("failure", "")
             and not kinds(third, "step") and not kinds(third, "down")
             and after["fit_new_clips"] is True,
             f"{summary(third)}; {len(kinds(third, 'step'))} step rows, "
             f"{len(kinds(third, 'down'))} down rows; fit_new_clips {after['fit_new_clips']}")

        burn = {"action": "click", "target": {"button": "Burn in timecode"}}
        fourth = kept(doc.run([
            {"action": "menu", "path": ["File", "Export…"]},
            {**burn, "state": True}, {**burn, "state": True},
            {**burn, "state": False}, {**burn, "state": False},
            {"action": "click", "target": {"button": "Cancel"}, "settle": 0.6},
        ]))
        hits = [row.get("hit", "") for row in kinds(fourth, "step")]
        drawn = [bool(row.get("drawn_only")) for row in kinds(fourth, "down")]
        part("d", fourth["state"] == "done" and len(hits) == 6
             and hits[2].endswith("already on") and hits[4].endswith("already off")
             and drawn == [False, True, False, True, False] and no_sheet(),
             f"{summary(fourth)}; drawn {drawn}; hits "
             f"{[h[-12:] for h in hits[1:5]]}")
        check("F4", all(ok for ok, _ in parts), "; ".join(detail for _, detail in parts))
    if wanted("F4", "F8"):
        attempt(f4, "F4")

    def f5():
        status = kept(doc.run([
            {"action": "menu", "path": ["File", "Export…"]},
            {"action": "wait", "seconds": 0.6},
            {"action": "click", "target": {"button": "Cancel"}, "settle": 0.6},
        ]))
        dialogs = kinds(status, "dialog")
        check("F5", status["state"] == "done" and dialogs and "past" in dialogs[0]
              and no_sheet(),
              f"{summary(status)}; dialogs {[(d['controller'], d['past']) for d in dialogs]}")
    if wanted("F5", "F8"):
        attempt(f5, "F5")

    def f6():
        status = kept(doc.run([
            {"action": "menu", "path": ["File", "Save As…"]},
            {"action": "panel", "answer": "cancel", "seconds": 0.5, "settle": 0.6},
        ]))
        panels = kinds(status, "panel")
        check("F6", status["state"] == "done" and panels and no_sheet(),
              f"{summary(status)}; panel rows {[p.get('class') for p in panels]}; forced "
              f"{len(kinds(status, 'panel_forced'))}")
    if wanted("F6", "F8"):
        attempt(f6, "F6")

    def f9():
        parts = []

        def part(name, ok, detail):
            parts.append((ok, f"({name}) {'ok' if ok else 'FAIL'} {detail}"))

        doc.call("write_graphic", name="swatch", source=GRAPHIC)
        client.call_with("insert_graphic", {**doc.a, "name": "swatch", "from": "project"})
        clip = next(c["id"] for c in doc.clips() if c.get("graphic"))
        doc.call("set_selection", clips=[clip])
        doc.call("select_inspector_tab", tab="clip", sub_tab="graphic",
                 section="graphic.properties")

        def graphic():
            return next((c for c in doc.clips() if c["id"] == clip), None)

        def tint():
            found = graphic()
            return ((found or {}).get("graphic") or {}).get("props", {}).get("tint")

        def pick(color):
            return {"action": "pick", "target": dict(TINT), "color": color, "settle": 1}

        first = kept(doc.run([pick("#2a9d8f")]))
        picks = kinds(first, "pick")
        steps = kinds(first, "step")
        drawn = [(row["kind"], bool(row.get("drawn_only"))) for row in first.get("log", [])
                 if row.get("kind") in ("down", "up")]
        row = picks[0] if picks else {}
        part("a", first["state"] == "done" and tint() == "#2a9d8f" and len(picks) == 1
             and row.get("color") == "#2a9d8f" and row.get("shown") is False
             and row.get("was_open") is False and drawn == [("down", True), ("up", True)]
             and steps and steps[0].get("hit", "").startswith("OptionSwatchControl")
             and not kinds(first, "dialog"),
             f"{summary(first)}; tint {tint()}; pick rows {picks}; presses {drawn}; hit "
             f"{(steps or [{}])[0].get('hit', '').split(' at ')[0]}; "
             f"{len(kinds(first, 'dialog'))} dialog rows")

        second = kept(doc.run([pick("#e76f51"), {"action": "key", "keys": "cmd+z"}]))
        picks = kinds(second, "pick")
        after = tint()
        redone = doc.call("redo")
        on_redo = tint()
        undone = doc.call("undo")
        on_undo = tint()
        undone_again = doc.call("undo")
        on_undo_again = tint()
        part("b", second["state"] == "done" and len(picks) == 1
             and picks[0].get("shown") is False and not kinds(second, "activate")
             and not kinds(second, "dialog") and after == "#2a9d8f"
             and redone.get("redone") == "Graphic Tint" and on_redo == "#e76f51"
             and undone.get("undone") == "Graphic Tint" and on_undo == "#2a9d8f"
             and undone_again.get("undone") == "Graphic Tint" and on_undo_again is None
             and graphic() is not None,
             f"{summary(second)}; {len(picks)} pick rows; tint {after} after the second pick "
             f"and one ⌘Z; redo {redone.get('redone')!r} {on_redo}, undo "
             f"{undone.get('undone')!r} {on_undo}, undo {undone_again.get('undone')!r} "
             f"{on_undo_again}; the clip {'kept' if graphic() else 'GONE'}")

        before = tint()
        third = kept(doc.run([{"action": "pick", "target": {"label": "Size",
                                                            "in": "graphic.properties"},
                               "color": "#264653"}]))
        took = third.get("ended", 0) - third.get("started", 0)
        part("c", third["state"] == "failed"
             and "not a color swatch" in third.get("failure", "") and took < 1
             and not kinds(third, "step") and not kinds(third, "pick")
             and not kinds(third, "down") and tint() == before,
             f"{summary(third)} in {took:.2f} s; {len(kinds(third, 'step'))} step, "
             f"{len(kinds(third, 'pick'))} pick, {len(kinds(third, 'down'))} down rows; tint "
             f"{tint()}")
        check("F9", all(ok for ok, _ in parts), "; ".join(detail for _, detail in parts))
    if wanted("F9", "F8"):
        attempt(f9, "F9")

    def f7():
        status = kept(doc.run([
            {"action": "panel", "answer": "open", "file": state["b"], "ahead": True},
            {"action": "menu", "path": ["File", "Open…"], "settle": 1},
        ]))
        opened = False
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not opened:
            try:
                client.call("get_project", project=state["b"])
                opened = True
            except mcp.ToolError:
                time.sleep(0.2)
        check("F7", status["state"] == "done" and opened and not kinds(status, "dialog"),
              f"{summary(status)}; B {'opened' if opened else 'NOT open'}; "
              f"{len(kinds(status, 'dialog'))} dialog rows")
        if opened:
            client.call("close_project", project=state["b"], discard=True)
    if wanted("F7", "F8"):
        attempt(f7, "F7")

    def f8():
        problems, posted, rows, dispatched = [], 0, 0, 0
        screen = state.get("screen")
        for log in logs:
            last = None
            for row in log:
                rows += 1
                kind = row.get("kind")
                extra = set(row) - {"kind", "t"} - ROW_KEYS.get(kind, set())
                if kind not in ROW_KEYS or extra:
                    problems.append(f"{kind} row with {sorted(extra)}")
                if last is not None and row["t"] < last:
                    problems.append(f"t fell at a {kind} row")
                last = row["t"]
                if "posted" in row:
                    posted += 1
                    if row["posted"] > row["t"]:
                        problems.append(f"posted {row['posted']} after t {row['t']}")
                if kind in POINTED and screen:
                    x, y = row["x"], row["y"]
                    if not (screen[0] <= x <= screen[0] + screen[2]
                            and screen[1] <= y <= screen[1] + screen[3]):
                        problems.append(f"{kind} at {x},{y} off the screen {screen}")
                if kind == "down" and not row.get("drawn_only"):
                    if "press" not in row:
                        problems.append("a posted down without press")
                    dispatched += "dispatched" in row
            for down, up in press_pairs(log):
                if up is None or bool(up.get("drawn_only")) != bool(down.get("drawn_only")):
                    problems.append("a down not followed by its up")
        check("F8", rows > 0 and posted > 0 and dispatched > 0 and not problems,
              f"{len(logs)} logs, {rows} rows, {posted} re-timed at dispatch, {dispatched} downs "
              f"with dispatched; "
              + (f"PROBLEMS {problems[:5]}" if problems else "every row's shape holds"))
    if wanted("F8"):
        attempt(f8, "F8")
    spent = time.monotonic() - began
    print(f"  the foreground tier took {spent:.1f} s (bound {FOREGROUND_BOUND} s)", flush=True)
    if spent > FOREGROUND_BOUND:
        for row in FORE_ROWS:
            check(row, False, f"the foreground tier took {spent:.1f} s, past {FOREGROUND_BOUND} s")


# ---- the launches ---------------------------------------------------------------

def launch(binary, arguments, tag):
    log = WORK / f"instance-{tag}.log"
    launched = mcp.launch(str(binary), arguments,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(HOME)}),
                          log_path=str(log), timeout=CALL_BOUND)
    return launched, log


def parity(log, tag):
    try:
        lines = [line.strip() for line in open(log, errors="replace") if "Frame Job: " in line]
    except OSError:
        lines = [f"{log} could not be read"]
    check("Z1", not lines, f"{tag}: grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")


def app_rows(binary):
    plans = [("off", [], set(OFF_ROWS)),
             ("on", SWITCH + PINS + LAYOUT + PICK_PINS, set(BACK_ROWS + FORE_ROWS))]
    for tag, arguments, rows in plans:
        if not selected & rows:
            continue
        launched, log = launch(binary, arguments, tag)
        try:
            if launched.client is None:
                for row in selected & rows:
                    check(row, False, f"the app did not listen ({tag})")
                continue
            print(f"  {tag}: instance PID {launched.child.pid}", flush=True)
            if tag == "off":
                off_rows(launched.client, log)
            else:
                doc = attempt(lambda: fixture(launched.client), *(selected & rows))
                if doc is not None:
                    if wanted(*BACK_ROWS):
                        background_rows(doc)
                    if wanted(*FORE_ROWS):
                        if demo_idle.gate(FORE_ROWS, selected, check) is None:
                            foreground_rows(doc)
                    doc.close()
        finally:
            launched.stop()
        parity(log, tag)


# ---- mutants --------------------------------------------------------------------

def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK.parent / "demo-driver-mutant"))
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
    global selected
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    if args.mutant:
        selected = set(MUTANTS[args.mutant][0]) | {"Z1"}
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        unknown = selected - set(ROWS)
        if unknown:
            print(f"unknown rows: {sorted(unknown)}")
            return 2
        selected.add("Z1")
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    HOME.mkdir(parents=True)
    binary = Path(args.app) if args.app else None
    if args.mutant:
        named, _, needle, survivor = MUTANTS[args.mutant]
        print(f"demo driver — the {args.mutant} MUTANT ({', '.join(named)} must "
              f"{'PASS: an expected survivor' if survivor else 'FAIL'})", flush=True)
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    else:
        print(f"demo driver — the core's tools, steps, targets and log ({proof_app.config()} "
              "build)", flush=True)
        if binary is None:
            binary = proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    app_rows(binary)
    if args.mutant and demo_idle.refused:
        print(f"mutant {args.mutant}: the control could not be performed — {demo_idle.refused}")
        return 2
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
