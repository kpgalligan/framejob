#!/usr/bin/env python3
"""The demo driver names the action lane's controls and picks from a button's menu (road map
"feature-videos" FV3b and FV3d, spec §11 FV-39…FV-41, FV-46, FV-47, §7.9m).

    python3 tools/proof/demo_lane_proof.py [--only LF4] [--mutant NAME] [--app PATH]

Every Frame Job build and foreground run goes through the screen lock
(`python3 tools/demo-video/screen_lock.py <this command>`): a foreground run takes the front and
Doctored's pipeline may be recording on this Mac.

One launch of the app under test on a scratch home, with `demo_targets_proof.LAUNCH` (the demo
driver's switch, `demo_driver_proof.PINS` and `LAYOUT`, the Clip tab's sections pinned and
snapping off, all in the argument domain: nothing written; `mcp.py`'s `DEFAULTS MOVED` guard is the check). The
fixture is built over MCP: one shape clip Box (5–9 s, track 0) with one action (1–3 s of clip
time), selected, the Clip tab shown.

**Background** (never prepared, the app inactive):
- LB1: the new step lists (a click on a lane identifier, `choose` on `actionlane.curve`, `choose`
  on `timelinebar.addshape`), each with a bogus last step, are refused naming that last step.
- LB2: with Box selected and no action selected, `wait {until: {"id": "actionlane.addaction"}}`
  holds, and `{"id": "actionlane.curve"}` (the detail row is hidden) fails naming it.

Before the foreground tier the proof waits for the Mac to be idle and unlocked
(`demo_idle.gate`, spec §11 FV-46): 60 s without keyboard or mouse input, for at most
300 s, a locked console refused at once. A refusal fails every selected foreground row by name
with its sentence ("the idle wait: the console is locked; nothing was posted. Run it again
with the Mac unlocked." or "the idle wait: no 60 s without keyboard or mouse input in 300 s;
nothing was posted. Run it again when the Mac is free."), never a skip. The wait is outside
the foreground tier's bound; the background rows never wait.

**Foreground** (after `demo_prepare`; every run together under 60 s, the seconds printed), each
read through `get_project`:
- LF1: the action's band clicked on the timeline, then `choose {"id": "actionlane.curve"}` In
  Out: the curve is `ease_in_out`, the `choose` row holds `item` alone, and one ⌘Z restores it.
- LF2: start and length typed through `actionlane.start` and `actionlane.length` (a click,
  ⌘A, `type`, Return): each read back to the frame, and each one undo step (`undo` twice).
- LF3: `actionlane.addaction` at the playhead, then `actionlane.remove`: the action count up one,
  then down one. Remove is pressed only when Add added one action; otherwise the row fails with
  its counts and the fixture's action stays (FV-45).
- LF4: `choose {"id": "timelinebar.addshape"}` Arrow: one new arrow shape clip; the rows after
  the step's own are posted moves, a posted `down` and `up`, drawn moves, a drawn `down` and
  `up`, then `choose {item, rect, keys}`; the last drawn move and the drawn press and release
  inside `rect`, `rect` non-empty and clear of the button's rect, no `key`, `type` or `dialog` row;
  one ⌘Z removes the clip.
- LF5: (a) Hexagon fails by the missing-item sentence naming the four titles, no clip added,
  and the next run (a `choose` of Rectangle on the same button) ends `done`, its clip undone;
  (b) `choose {"id": "timelinebar.split"}` fails in under 1 s by `menuButton`'s sentence, with
  no `down` row and the project unchanged; (c) `actionlane.curve` with Bounce fails as "with an
  item Bounce is not on screen", the curve unchanged; a Box with no action is (c) failing as
  "(c) FAIL Box has no action (want 1)", never an exception (FV-45).

A failed row carries `demo_driver_proof.press_report` of each run since the last check (FV-45).

**Z1**: no `Frame Job: ` line in the instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree (`tree_copy.make_copy`), builds
that copy's app and runs the mutant's rows against it: CAUGHT (exit 0) when a row fails,
SURVIVED (exit 1) otherwise. Six: `lane-curve-unnamed` (LF1: the curve's identifier gone),
`menu-any-button` (LF5: the `menuButtons` test gone, so Split's click is posted),
`menu-item-first` (LF5: a missing title taken as the first row), `menu-keys-logged` (LF4: the
arrow keys logged, as `type` rows), `menu-one-key` (LF4: one ↓ whatever the highlight) and
`menu-pointer-undrawn` (LF4: no drawn moves to the item).
A `--mutant` run whose idle wait refused prints "mutant NAME: the control could not be
performed — <sentence>" and exits 2, before any verdict: it is re-run, never scored.

Debug by default (`RC_PROOF_APP=release` for the record). No export is committed and no
persisting menu item is performed.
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
from demo_driver_proof import Doc, check, launch  # noqa: E402
from demo_targets_proof import LAUNCH  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/demo-lane"
HOME = WORK / "home"
SEC = 600_000
BUILD_BOUND = 1500
FOREGROUND_BOUND = 60
AT_ONCE = 1.0
TITLES = "Rectangle, Ellipse, Line, Arrow"

BACK_ROWS = ["LB1", "LB2"]
FORE_ROWS = ["LF1", "LF2", "LF3", "LF4", "LF5"]
ROWS = BACK_ROWS + FORE_ROWS + ["Z1"]

LANE = "app/Sources/ActionLaneView.swift"
MENUS = "app/Sources/DemoDriverMenus.swift"
TARGET_CONTROLS = "app/Sources/DemoDriverTargets+Controls.swift"

# name: (rows, edits, the text a failing row must carry or None, expected to survive)
MUTANTS = {
    "lane-curve-unnamed": (["LF1"], [
        (LANE, 'nil, "actionlane.curve", "actionlane.remove"]',
         'nil, nil, "actionlane.remove"]')], "actionlane.curve", False),
    "menu-any-button": (["LF5"], [
        (TARGET_CONTROLS,
         "            guard DemoDriverExtensions.menuButtons.contains(where: { matches(button, $0) "
         "}) else {\n",
         "            guard true else {\n")], "(b) FAIL", False),
    "menu-item-first": (["LF5"], [
        (MENUS, "        guard let item = rows.first(where: { $0.title == self.item }) else {\n",
         "        guard let item = rows.first(where: { $0.title == self.item }) ?? rows.first "
         "else {\n")], "(a) FAIL", False),
    "menu-keys-logged": (["LF4"], [
        (MENUS, "        run.press(arrow, down: true, typed: true, logged: false)\n",
         "        run.press(arrow, down: true, typed: true, logged: true)\n")], "type rows", False),
    "menu-one-key": (["LF4"], [
        (MENUS, "        guard keys < 2 * rows.count, lit !== chosen else { return }\n",
         "        guard keys < 1 else { return }\n")], None, False),
    "menu-pointer-undrawn": (["LF4"], [
        (MENUS, "                run.drawPointer(to: point)\n", "                _ = point\n")],
        None, False),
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


# ---- the fixture ----------------------------------------------------------------

def fixture(client):
    doc = Doc(client, "lane")
    t0 = doc.project()["tracks"][0]["id"]
    doc.call("add_shape_clip", track=t0, at=5 * SEC, duration=4 * SEC)
    box = doc.clips()[0]["id"]
    doc.call("set_clip", clips=[box], patch={"name": "Box"})
    doc.call("add_action", clip=box, at=SEC, duration=2 * SEC)
    doc.call("set_playhead", t=int(5.5 * SEC))
    doc.call("set_selection", clips=[box])
    doc.call("select_inspector_tab", tab="clip")
    state.update(box=box, t0=t0, frame=frame_of(doc.project()))
    return doc


def box(doc):
    return next(c for c in doc.clips() if c["id"] == state["box"])


def action(doc, index=0):
    return box(doc)["actions"][index]


# ---- background -----------------------------------------------------------------

BOGUS = {"action": "bogus"}
LB1_LISTS = {
    "click": [{"action": "click", "target": {"id": "actionlane.start"}},
              {"action": "key", "keys": "cmd+a"}, {"action": "type", "text": "1.5"}],
    "curve": [{"action": "click", "target": {"action": {"clip": "Box", "number": 1}}},
              {"action": "choose", "target": {"id": "actionlane.curve"}, "item": "In Out"}],
    "menu": [{"action": "choose", "target": {"id": "timelinebar.addshape"}, "item": "Arrow"}],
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
    def lb1():
        wrong = []
        for kind, steps in LB1_LISTS.items():
            why = refused(doc, steps + [BOGUS], f"Step {len(steps)}: bogus is not an action",
                          len(steps))
            if why:
                wrong.append(f"{kind}: {why}")
        check("LB1", not wrong, f"{len(LB1_LISTS)} lists, each refused at its bogus last step"
              if not wrong else f"WRONG {wrong}")
    if wanted("LB1"):
        attempt(lb1, "LB1")

    def lb2():
        doc.call("set_selection", clips=[state["box"]])
        held = doc.run([{"action": "wait", "until": {"id": "actionlane.addaction"},
                         "timeout": 5, "settle": 0}])
        missing = doc.run([{"action": "wait", "until": {"id": "actionlane.curve"},
                            "timeout": 1, "settle": 0}])
        hit = (kinds(held, "step") or [{}])[0].get("hit", "")
        check("LB2", held["state"] == "done" and hit.startswith("GhostButton")
              and not kinds(held, "down") and missing["state"] == "failed"
              and "id actionlane.curve did not appear" in missing.get("failure", ""),
              f"addaction {summary(held)} ({hit[:40]}); curve {summary(missing)}")
    if wanted("LB2"):
        attempt(lb2, "LB2")


# ---- foreground -----------------------------------------------------------------

def inside(point, rect):
    x, y = point
    return rect[0] <= x <= rect[0] + rect[2] and rect[1] <= y <= rect[1] + rect[3]


def apart(a, b):
    return (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1]
            or b[1] + b[3] <= a[1])


def button_rect(hit, frame):
    """The button's global rect from its hit (window coordinates, y up) and the window's
    global frame."""
    found = re.search(r" at (-?\d+),(-?\d+) (\d+)x(\d+)", hit)
    if not found:
        return None
    x, y, w, h = (int(v) for v in found.groups())
    return [frame[0] + x, frame[1] + frame[3] - (y + h), w, h]


def menu_rows(status):
    """The rows after the step's own, as tokens: a posted or drawn move, press or release, and
    the choose; repeats collapsed."""
    log = status.get("log", [])
    start = next((i for i, r in enumerate(log) if r.get("kind") == "step"), None)
    tokens = []
    for row in log[start + 1:] if start is not None else []:
        kind = row.get("kind")
        if kind not in ("move", "down", "up", "choose"):
            continue
        token = kind if kind == "choose" else ("drawn " if row.get("drawn_only") else "posted ") + kind
        if not tokens or tokens[-1] != token:
            tokens.append(token)
    return tokens


ORDER = ["posted move", "posted down", "posted up", "drawn move", "drawn down", "drawn up",
         "choose"]


def foreground_rows(doc):
    client = doc.client
    frame = state["frame"]
    began = time.monotonic()

    prepared = doc.call("demo_prepare")
    deadline = time.monotonic() + ddp.ACTIVE_BOUND
    while time.monotonic() < deadline:
        shown = ddp.listing(client, doc.path)
        if shown["active"] and (shown.get("window") or {}).get("key"):
            break
        time.sleep(0.25)
    window = prepared.get("frame")
    print(f"  prepared: frame {window}, content {prepared.get('content')}", flush=True)
    band = {"action": "click", "target": {"action": {"clip": "Box", "number": 1}}}

    def near(a, b):
        return abs(a - b) <= frame + 1e-6

    def lf1():
        before = action(doc)["curve"]
        status = doc.run([band, {"action": "choose", "target": {"id": "actionlane.curve"},
                                 "item": "In Out"}])
        after = action(doc)["curve"]
        rows = kinds(status, "choose")
        keys = [sorted(set(r) - {"kind", "t"}) for r in rows]
        # ⌘Z only after a run that made the edit: otherwise it would undo the fixture.
        back, restored = {"state": "not pressed"}, None
        if status["state"] == "done":
            back = doc.run([{"action": "key", "keys": "cmd+z"}])
            restored = action(doc)["curve"]
        check("LF1", status["state"] == "done" and before == "linear"
              and after == "ease_in_out" and keys == [["item"]] and back["state"] == "done"
              and restored == before,
              f"{summary(status)}; curve {before} → {after} (want ease_in_out); choose rows "
              f"{keys}; after ⌘Z {restored}"
              + ("" if status["state"] == "done" else
                 f"; band hit {(kinds(status, 'step') or [{}])[0].get('hit', '')[:90]!r}, "
                 f"{len(kinds(status, 'down'))} down rows"))
    if wanted("LF1"):
        attempt(lf1, "LF1")

    def lf2():
        before = action(doc)
        typed = doc.run([
            band,
            {"action": "click", "target": {"id": "actionlane.start"}},
            {"action": "key", "keys": "cmd+a", "settle": 0.1},
            {"action": "type", "text": "1.5"},
            {"action": "key", "keys": "return"},
            {"action": "click", "target": {"id": "actionlane.length"}},
            {"action": "key", "keys": "cmd+a", "settle": 0.1},
            {"action": "type", "text": "1.2"},
            {"action": "key", "keys": "return"},
        ])
        typed_action = action(doc)
        one = two = typed_action
        if typed["state"] == "done":
            doc.call("undo")
            one = action(doc)
            doc.call("undo")
            two = action(doc)
        ok = (typed["state"] == "done" and near(typed_action["start"], 1.5 * SEC)
              and near(typed_action["duration"], 1.2 * SEC)
              and one["start"] == typed_action["start"] and one["duration"] == before["duration"]
              and two["start"] == before["start"] and two["duration"] == before["duration"])
        check("LF2", ok,
              f"{summary(typed)}; start {before['start'] / SEC} → "
              f"{typed_action['start'] / SEC:.4f} s (want 1.5), length "
              f"{before['duration'] / SEC} → {typed_action['duration'] / SEC:.4f} s (want 1.2); "
              f"one undo: start {one['start'] / SEC:.4f}, length {one['duration'] / SEC:.4f}; "
              f"two: start {two['start'] / SEC:.4f}, length {two['duration'] / SEC:.4f}")
    if wanted("LF2"):
        attempt(lf2, "LF2")

    def lf3():
        doc.call("set_playhead", t=int(8 * SEC))
        doc.call("set_selection", clips=[state["box"]])
        before = len(box(doc)["actions"])
        added = doc.run([{"action": "click", "target": {"id": "actionlane.addaction"}}])
        more = len(box(doc)["actions"])
        # Remove only what Add added: otherwise it would take the fixture's own action (FV-45).
        removed, after = {"state": "not pressed"}, more
        if more == before + 1:
            removed = doc.run([{"action": "click", "target": {"id": "actionlane.remove"}}])
            after = len(box(doc)["actions"])
        check("LF3", added["state"] == "done" and removed["state"] == "done"
              and more == before + 1 and after == before,
              f"add {summary(added)}, remove {summary(removed)}; actions {before} → {more} → "
              f"{after}")
    if wanted("LF3"):
        attempt(lf3, "LF3")

    def lf4():
        doc.call("set_playhead", t=int(2 * SEC))
        before = {c["id"] for c in doc.clips()}
        status = doc.run([{"action": "choose", "target": {"id": "timelinebar.addshape"},
                           "item": "Arrow"}])
        new = [c for c in doc.clips() if c["id"] not in before]
        shape = (new[0].get("shape") or {}).get("kind") if len(new) == 1 else None
        tokens = menu_rows(status)
        chosen = (kinds(status, "choose") or [{}])[0]
        rect = chosen.get("rect") or [0, 0, 0, 0]
        drawn_moves = [r for r in kinds(status, "move") if r.get("drawn_only")]
        drawn_presses = [r for r in kinds(status, "down") + kinds(status, "up")
                         if r.get("drawn_only")]
        hit = (kinds(status, "step") or [{}])[0].get("hit", "")
        button = button_rect(hit, window) if window else None
        problems = []
        if tokens != ORDER:
            problems.append(f"rows {tokens}")
        if not (rect[2] > 0 and rect[3] > 0):
            problems.append(f"rect {rect} empty")
        if not drawn_moves or not inside((drawn_moves[-1]["x"], drawn_moves[-1]["y"]), rect):
            problems.append("the last drawn move outside rect")
        if len(drawn_presses) != 2 or not all(inside((r["x"], r["y"]), rect)
                                              for r in drawn_presses):
            problems.append(f"{len(drawn_presses)} drawn presses, not both inside rect")
        if button is None or not apart(rect, button):
            problems.append(f"rect {rect} not clear of the button {button}")
        if kinds(status, "key") or kinds(status, "type"):
            problems.append(f"{len(kinds(status, 'key'))} key rows, "
                            f"{len(kinds(status, 'type'))} type rows")
        if kinds(status, "dialog"):
            problems.append(f"{len(kinds(status, 'dialog'))} dialog rows")
        back, gone = {"state": "not pressed"}, False
        if new:
            back = doc.run([{"action": "key", "keys": "cmd+z"}])
            gone = not [c for c in doc.clips() if c["id"] not in before]
        check("LF4", status["state"] == "done" and len(new) == 1 and shape == "arrow"
              and not problems and back["state"] == "done" and gone,
              f"{summary(status)}; {len(new)} new clip(s), shape {shape}; choose "
              f"{ {k: v for k, v in chosen.items() if k != 't'} }; button {button}; "
              f"{'; '.join(problems) or 'rows in order, inside rect'}; after ⌘Z "
              f"{'removed' if gone else 'STILL THERE'}")
    if wanted("LF4"):
        attempt(lf4, "LF4")

    def lf5():
        parts = []
        before = doc.project()["clips"]
        missing = doc.run([{"action": "choose", "target": {"id": "timelinebar.addshape"},
                            "item": "Hexagon"}])
        unchanged = doc.project()["clips"] == before
        want = f"Step 0 (choose): id timelinebar.addshape's menu has no item Hexagon (it has " \
               f"{TITLES})."
        ids = {c["id"] for c in before}
        nxt = doc.run([{"action": "choose", "target": {"id": "timelinebar.addshape"},
                        "item": "Rectangle"}])
        added = [c for c in doc.clips() if c["id"] not in ids]
        rectangle = len(added) == 1 and (added[0].get("shape") or {}).get("kind") == "rectangle"
        if added:
            doc.call("undo")
        parts.append((missing["state"] == "failed" and missing.get("failure") == want
                      and unchanged and nxt["state"] == "done" and rectangle,
                      f"(a) {summary(missing)}, clips {'unchanged' if unchanged else 'CHANGED'}; "
                      f"next {summary(nxt)}, {len(added)} clip(s) added"))
        before = doc.project()["clips"]
        split = doc.run([{"action": "choose", "target": {"id": "timelinebar.split"},
                          "item": "Arrow"}])
        spent = split.get("ended", 0) - split.get("started", 0)
        unchanged = doc.project()["clips"] == before
        sentence = ("id timelinebar.split is GhostButton, not a pop-up or a button that opens a "
                    "menu (the demo driver knows timelinebar.addshape).")
        parts.append((split["state"] == "failed" and sentence in split.get("failure", "")
                      and spent < AT_ONCE and not kinds(split, "down") and unchanged,
                      f"(b) {summary(split)} in {spent:.3f} s, {len(kinds(split, 'down'))} down "
                      f"rows, clips {'unchanged' if unchanged else 'CHANGED'}"))
        if not unchanged:
            doc.call("undo")
        actions = box(doc)["actions"]
        if not actions:
            parts.append((False, "(c) Box has no action (want 1)"))
        else:
            curve = actions[0]["curve"]
            bounce = doc.run([band, {"action": "choose", "target": {"id": "actionlane.curve"},
                                     "item": "Bounce"}])
            after = (box(doc)["actions"] or [{}])[0].get("curve")
            parts.append((bounce["state"] == "failed"
                          and "with an item Bounce is not on screen" in bounce.get("failure", "")
                          and after == curve,
                          f"(c) {summary(bounce)}, curve {curve} → {after}"))
        check("LF5", all(ok for ok, _ in parts),
              "; ".join(d if ok else d.replace(")", ") FAIL", 1) for ok, d in parts))
    if wanted("LF5"):
        attempt(lf5, "LF5")

    spent = time.monotonic() - began
    print(f"  the foreground tier took {spent:.1f} s (bound {FOREGROUND_BOUND} s)", flush=True)
    if spent > FOREGROUND_BOUND:
        for row in FORE_ROWS:
            check(row, False, f"the foreground tier took {spent:.1f} s, past {FOREGROUND_BOUND} s")


# ---- the launch -----------------------------------------------------------------

def app_rows(binary):
    launched, log = launch(binary, LAUNCH, "lane")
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
        ddp.parity(log, "lane")


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK.parent / "demo-lane-mutant"))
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
        print(f"demo lane — the {args.mutant} MUTANT ({', '.join(named)} must "
              f"{'PASS: an expected survivor' if survivor else 'FAIL'})", flush=True)
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    else:
        print(f"demo lane — the action lane's identifiers and choose on a menu button "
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
