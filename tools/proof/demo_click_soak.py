#!/usr/bin/env python3
"""The demo driver's lost clicks, measured (road map "feature-videos" FV3c and FV3d, #683, spec
§11 FV-43, FV-45, FV-46).

    python3 tools/proof/demo_click_soak.py [--launches 6] [--cycles 6] [--bound 540] [--app PATH]
    python3 tools/proof/demo_click_soak.py --selftest

Every Frame Job build and foreground run goes through the screen lock
(`python3 tools/demo-video/screen_lock.py <this command>`): a foreground run takes the front and
Doctored's pipeline may be recording on this Mac.

Each launch is made as `demo_lane_proof.py`'s is (`demo_targets_proof.LAUNCH` on a scratch home,
`demo_lane_proof.fixture`: the shape Box with one action, selected, the Clip tab shown;
`LAUNCH` carries `demo_driver_proof.LAYOUT`, FV-47), then the idle wait (`demo_idle`, FV-46: 60 s
without keyboard or mouse input, for at most 300 s; a locked console refused at once), then
`demo_prepare` and the wait for the app active and its window key. A refused wait prints
`FAILED <launch> idle: <sentence>` and a launch not active and key within 10 s prints its line;
either ends that launch. Each cycle is six clicks, one
`demo_run` each, each read back through MCP:
- `band`: the action's band, then `wait {until: {"id": "actionlane.curve"}, timeout: 1}`;
  `set_selection` clears the action's selection after.
- `add`: `actionlane.addaction` with the playhead at 8 s: the action count. An action a raised or
  failed run left is taken back with `undo`.
- `remove`: `actionlane.remove`, only after an add that added one: the action count. One that did
  not remove is taken back with `undo`, so the next cycle's add meets the same lane.
- `menu`: `choose` Arrow on `timelinebar.addshape`: one new clip, taken back with `undo` (also
  when the run raised after it landed).
- `tab-document`, `tab-clip`: `click {tab: …}` from the other tab (set over MCP first):
  `select_inspector_tab` read back.

A click is LOST when its run ended `done` and the read-back shows no change; for `band`, when the
run failed on its `wait` step; for `menu`, only when the run failed with "opened no menu within
3 s" (which also covers a menu whose item rect never became readable: no log row tells the two
apart). Printed `LOST <launch>.<cycle> <click> <press report>`. Any other failed run is not a lost
click: `FAILED <launch>.<cycle> <click> <failure>`, left out of the lost count and both tallies. A
delivered click whose press has a class other than `delivered` prints `CARRIED …` with its report.
A cycle with hardware input after its set-up (`demo_idle.input_since`, read at its end) is set
aside whole: `TOUCHED <launch>.<cycle>: hardware input during the cycle; <k> clicks set aside`,
its clicks counted as `touched` and in no other tally.

The time line: `<s> s, <w> s of it the idle wait`. The last line: `<N> clicks: <D> delivered,
<L> lost, <F> failed otherwise, <T> touched; lost {class: n, …, front-at-post: n}; delivered {…};
hardware input within 1 s of <H> presses`. Each tally counts every class
(`demo_driver_proof.PRESS_CLASSES`) of the click's posted downs; `front-at-post` (not a class)
counts presses with `press.active` or `press.key` false; H counts every posted press of every
untouched run, failed ones included. No new launch or cycle starts once `--bound` seconds of the
soak's own time have passed. The idle wait (at most 300 s a launch) is not counted. Exit 0 with
nothing lost and nothing failed, 1 with a press lost, 3 with none lost and a run failed otherwise,
2 when every click was set aside or none ran: nothing was measured. `--selftest` runs S1–S4 (a
touched cycle, the exit codes, the last line) over stand-in statuses, with no app. Debug by
default (`RC_PROOF_APP=release` for the record). Not in `make test` or the gate.
"""

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import demo_driver_proof as ddp  # noqa: E402
import demo_idle  # noqa: E402
import demo_lane_proof as lane  # noqa: E402
from demo_targets_proof import LAUNCH  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/demo-click-soak"
HOME = WORK / "home"
SEC = 600_000
CLICKS = ["band", "add", "remove", "menu", "tab-document", "tab-clip"]
BAND = {"action": "click", "target": {"action": {"clip": "Box", "number": 1}}}
OPENED_NO_MENU = "opened no menu within 3 s"


class Tally:
    def __init__(self):
        self.clicks = self.delivered = self.lost = self.failed = self.hardware = 0
        self.touched = 0
        self.waited = 0.0
        self.classes = {"lost": {}, "delivered": {}}

    def presses(self, status):
        return [(down, up) for down, up in ddp.press_pairs(status.get("log", []))
                if not down.get("drawn_only")]

    def count(self, outcome, status):
        bucket = self.classes[outcome]
        for down, up in self.presses(status):
            for name in ddp.press_classes(down, up):
                bucket[name] = bucket.get(name, 0) + 1
            press = down.get("press") or {}
            if not press.get("active", True) or not press.get("key", True):
                bucket["front-at-post"] = bucket.get("front-at-post", 0) + 1

    def hardware_near(self, status):
        for down, _ in self.presses(status):
            idles = [s.get("idle") for s in (down.get("press"), down.get("dispatched")) if s]
            if any(isinstance(i, (int, float)) and 0 <= i < 1 for i in idles):
                self.hardware += 1

    def cycle(self, where, results, touched):
        """One cycle's clicks, each `(name, outcome, status, since)`: a touched cycle is set
        aside whole (counted as clicks and touched, nothing else); otherwise each is tallied.
        Answers the lines to print."""
        if touched:
            self.clicks += len(results)
            self.touched += len(results)
            return [f"TOUCHED {where}: hardware input during the cycle; {len(results)} clicks "
                    "set aside"]
        lines = []
        for name, outcome, status, since in results:
            self.clicks += 1
            self.hardware_near(status)
            at = f"{where} {name}"
            if outcome == "delivered":
                self.delivered += 1
                self.count("delivered", status)
                classes = [ddp.press_classes(d, u) for d, u in self.presses(status)]
                if any(c != ["delivered"] for c in classes):
                    lines.append(f"CARRIED {at} {ddp.press_report(status, since)}")
            elif outcome == "lost":
                self.lost += 1
                self.count("lost", status)
                lines.append(f"LOST {at} {ddp.press_report(status, since)}")
            else:
                self.failed += 1
                lines.append(f"FAILED {at} {outcome}")
        return lines

    def line(self):
        def shown(bucket):
            keys = [k for k in ddp.PRESS_CLASSES if k in bucket] + ["front-at-post"]
            return "{" + ", ".join(f"{k}: {bucket.get(k, 0)}" for k in keys) + "}"
        return (f"{self.clicks} clicks: {self.delivered} delivered, {self.lost} lost, "
                f"{self.failed} failed otherwise, {self.touched} touched; lost "
                f"{shown(self.classes['lost'])}; delivered "
                f"{shown(self.classes['delivered'])}; hardware input within 1 s of "
                f"{self.hardware} presses")


def exit_code(tally):
    """2 when nothing was measured (every click set aside, none included); else 1 with a press
    lost, 3 with only other failures, 0 with neither."""
    if tally.clicks == tally.touched:
        return 2
    if tally.lost:
        return 1
    return 3 if tally.failed else 0


def last_run():
    """The status and ordinal base of the run `Doc.run` just ended."""
    status, since = ddp.recent[-1]
    ddp.recent.clear()
    return status, since


def actions(doc):
    return len(lane.box(doc)["actions"])


def click(doc, name, previous):
    """One click's run and read-back: (outcome, status, posted downs before it since
    `demo_prepare`), the outcome `delivered`, `lost` or the failure's sentence. `previous` holds
    what the add left for the remove."""
    box = lane.state["box"]
    if name == "band":
        doc.call("set_selection", clips=[box])
        doc.run([BAND, {"action": "wait", "until": {"id": "actionlane.curve"}, "timeout": 1,
                        "settle": 0}])
        status, since = last_run()
        doc.call("set_selection", clips=[box])
        failure = status.get("failure", "")
        if status["state"] == "done":
            return "delivered", status, since
        if failure.startswith("Step 1 ") and "actionlane.curve did not appear" in failure:
            return "lost", status, since
        return failure, status, since
    if name == "add":
        doc.call("set_playhead", t=int(8 * SEC))
        doc.call("set_selection", clips=[box])
        before = actions(doc)
        status = None
        try:
            doc.run([{"action": "click", "target": {"id": "actionlane.addaction"}}])
            status, since = last_run()
        finally:
            after = actions(doc)
            previous["added"] = (status is not None and status["state"] == "done"
                                 and after == before + 1)
            previous["count"] = after
            if after == before + 1 and not previous["added"]:
                doc.call("undo")  # an action a raised or failed run left: the lane as it was
                previous["count"] = before
        if status["state"] != "done":
            return status.get("failure", ""), status, since
        return ("lost" if after == before else "delivered"), status, since
    if name == "remove":
        before = previous["count"]
        doc.run([{"action": "click", "target": {"id": "actionlane.remove"}}])
        status, since = last_run()
        after = actions(doc)
        if after == before:
            doc.call("undo")  # the add's action, so the next cycle's add meets the same lane
        if status["state"] != "done":
            return status.get("failure", ""), status, since
        return ("lost" if after == before else "delivered"), status, since
    if name == "menu":
        doc.call("set_playhead", t=int(2 * SEC))
        ids = {c["id"] for c in doc.clips()}
        try:
            doc.run([{"action": "choose", "target": {"id": "timelinebar.addshape"},
                      "item": "Arrow"}])
            status, since = last_run()
        finally:
            added = [c for c in doc.clips() if c["id"] not in ids]
            if added:
                doc.call("undo")  # the new clip, even when the run raised after it landed
        failure = status.get("failure", "")
        if status["state"] == "done":
            return ("delivered" if added else "lost"), status, since
        return ("lost" if OPENED_NO_MENU in failure else failure), status, since
    title, tab, other = (("Document", "document", "clip") if name == "tab-document"
                         else ("Clip", "clip", "document"))
    doc.call("select_inspector_tab", tab=other)
    doc.run([{"action": "click", "target": {"tab": title}}])
    status, since = last_run()
    shown = doc.call("select_inspector_tab")["tab"]
    if status["state"] != "done":
        return status.get("failure", ""), status, since
    return ("delivered" if shown == tab else "lost"), status, since


def prepare(doc):
    doc.call("demo_prepare")
    deadline = time.monotonic() + ddp.ACTIVE_BOUND
    while time.monotonic() < deadline:
        shown = ddp.listing(doc.client, doc.path)
        if shown["active"] and (shown.get("window") or {}).get("key"):
            return True
        time.sleep(0.25)
    return False


def one_launch(binary, number, cycles, began, bound, tally):
    ddp.WORK = WORK / f"launch-{number}"
    ddp.WORK.mkdir(parents=True, exist_ok=True)
    launched, log = ddp.launch(binary, LAUNCH, f"soak-{number}")
    try:
        if launched.client is None:
            print(f"FAILED {number} launch: the app did not listen", flush=True)
            return
        print(f"  launch {number}: instance PID {launched.child.pid}", flush=True)
        try:
            doc = lane.fixture(launched.client)
            t = time.monotonic()
            sentence = demo_idle.wait_for_idle()
            tally.waited += time.monotonic() - t
            if sentence:
                print(f"FAILED {number} idle: {sentence}", flush=True)
                return
            if not prepare(doc):
                print(f"  launch {number}: not active and key within {ddp.ACTIVE_BOUND} s",
                      flush=True)
                return
        except Exception as error:  # noqa: BLE001 — this launch's failure, never the soak's
            print(f"FAILED {number} fixture: {type(error).__name__}: {error}", flush=True)
            return
        for cycle in range(1, cycles + 1):
            if time.monotonic() - began - tally.waited > bound:
                print(f"  the bound ({bound} s) reached before cycle {number}.{cycle}",
                      flush=True)
                break
            try:
                doc.call("select_inspector_tab", tab="clip")
            except Exception as error:  # noqa: BLE001 — this launch's failure, never the soak's
                print(f"FAILED {number}.{cycle} set-up: {type(error).__name__}: {error}",
                      flush=True)
                break
            start = time.monotonic()
            previous = {"added": False, "count": 0}
            results = []
            for name in CLICKS:
                if name == "remove" and not previous["added"]:
                    continue
                try:
                    results.append((name, *click(doc, name, previous)))
                except Exception as error:  # noqa: BLE001 — a click's failure, never the soak's
                    results.append((name, f"{type(error).__name__}: {error}", {}, 0))
            for line in tally.cycle(f"{number}.{cycle}", results,
                                    demo_idle.input_since(start)):
                print(line, flush=True)
        doc.close()
    finally:
        launched.stop()
        lines = [line.strip() for line in open(log, errors="replace")
                 if "Frame Job: " in line] if Path(log).exists() else []
        if lines:
            print(f"  launch {number}: grep 'Frame Job: ' printed {lines[:3]}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--launches", type=int, default=6)
    parser.add_argument("--cycles", type=int, default=6)
    parser.add_argument("--bound", type=float, default=540)
    parser.add_argument("--app")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    HOME.mkdir(parents=True)
    ddp.HOME = HOME
    binary = Path(args.app) if args.app else proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    print(f"demo click soak — {args.launches} launches × {args.cycles} cycles of "
          f"{len(CLICKS)} clicks, bound {args.bound:.0f} s ({proof_app.config()} build)",
          flush=True)
    tally = Tally()
    began = time.monotonic()
    for number in range(1, args.launches + 1):
        if time.monotonic() - began - tally.waited > args.bound:
            print(f"  the bound ({args.bound:.0f} s) reached before launch {number}", flush=True)
            break
        one_launch(binary, number, args.cycles, began, args.bound, tally)
    print(f"  {time.monotonic() - began:.0f} s, {tally.waited:.0f} s of it the idle wait",
          flush=True)
    print(tally.line(), flush=True)
    return exit_code(tally)


# ---- the selftest ---------------------------------------------------------------

def selftest():
    """S1–S4: the cycle's tally and the exit codes over stand-in statuses; no app."""
    done = {"state": "done", "log": []}
    six = [("band", "delivered", done, 0), ("add", "lost", done, 0),
           ("remove", "delivered", done, 0), ("menu", "Step 0 (choose): failed.", done, 0),
           ("tab-document", "delivered", done, 0), ("tab-clip", "delivered", done, 0)]
    results = []

    def row(name, ok, detail):
        results.append(ok)
        print(f"{name} {'PASS' if ok else 'FAIL'} {detail}", flush=True)

    tally = Tally()
    lines = tally.cycle("1.1", six, True)
    counts = (tally.clicks, tally.touched, tally.delivered, tally.lost, tally.failed,
              tally.hardware)
    row("S1", counts == (6, 6, 0, 0, 0, 0) and len(lines) == 1
        and lines[0].startswith("TOUCHED 1.1:") and "6 clicks set aside" in lines[0],
        f"clicks, touched, D, L, F, H {counts}; lines {lines}")

    empty, all_touched = Tally(), Tally()
    all_touched.cycle("1.1", six, True)
    row("S2", exit_code(empty) == 2 and exit_code(all_touched) == 2,
        f"empty: {exit_code(empty)}; all touched: {exit_code(all_touched)}")

    mixed = Tally()
    mixed.cycle("1.1", six, True)
    lost_lines = mixed.cycle("1.2", [("add", "lost", done, 0), ("menu", "delivered", done, 0)],
                             False)
    row("S3", exit_code(mixed) == 1 and ", 6 touched;" in mixed.line()
        and any(line.startswith("LOST 1.2 add") for line in lost_lines),
        f"exit {exit_code(mixed)}; {mixed.line()}")

    failing, clean = Tally(), Tally()
    failing.cycle("1.1", [("menu", "RuntimeError: gone", {}, 0)], False)
    clean.cycle("1.1", [("band", "delivered", done, 0), ("tab-clip", "delivered", done, 0)],
                False)
    row("S4", exit_code(failing) == 3 and exit_code(clean) == 0,
        f"only a failure: {exit_code(failing)}; only deliveries: {exit_code(clean)}")

    passed = sum(results)
    print(f"{passed}/{len(results)} rows passed", flush=True)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
