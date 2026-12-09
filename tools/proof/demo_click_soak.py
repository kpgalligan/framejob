#!/usr/bin/env python3
"""The demo driver's lost clicks, measured (road map "feature-videos" FV3c, #683, spec §11 FV-43,
FV-45).

    python3 tools/proof/demo_click_soak.py [--launches 6] [--cycles 6] [--bound 540] [--app PATH]

Every Frame Job build and foreground run goes through the screen lock
(`python3 tools/demo-video/screen_lock.py <this command>`): a foreground run takes the front and
Doctored's pipeline may be recording on this Mac.

Each launch is made as `demo_lane_proof.py`'s is (`demo_targets_proof.LAUNCH` on a scratch home,
`demo_lane_proof.fixture`: the shape Box with one action, selected, the Clip tab shown), then
`demo_prepare` and the wait for the app active and its window key. Each cycle is six clicks, one
`demo_run` each, each read back through MCP:
- `band`: the action's band, then `wait {until: {"id": "actionlane.curve"}, timeout: 1}`;
  `set_selection` clears the action's selection after.
- `add`: `actionlane.addaction` with the playhead at 8 s: the action count.
- `remove`: `actionlane.remove`, only after an add that added one: the action count. One that did
  not remove is taken back with `undo`, so the next cycle's add meets the same lane.
- `menu`: `choose` Arrow on `timelinebar.addshape`: one new clip, taken back with `undo`.
- `tab-document`, `tab-clip`: `click {tab: …}` from the other tab (set over MCP first):
  `select_inspector_tab` read back.

A click is LOST when its run ended `done` and the read-back shows no change; for `band`, when the
run failed on its `wait` step; for `menu`, only when the run failed with "opened no menu within
3 s" (which also covers a menu whose item rect never became readable: no log row tells the two
apart). Printed `LOST <launch>.<cycle> <click> <press report>`. Any other failed run is not a lost
click: `FAILED <launch>.<cycle> <click> <failure>`, left out of the lost count and both tallies. A
delivered click whose press has a class other than `delivered` prints `CARRIED …` with its report.

The last line: `<N> clicks: <D> delivered, <L> lost, <F> failed otherwise; lost {class: n, …,
front-at-post: n}; delivered {…}; hardware input within 1 s of <H> presses`. Each tally counts
every class (`demo_driver_proof.PRESS_CLASSES`) of the click's posted downs; `front-at-post` (not a
class) counts presses with `press.active` or `press.key` false; H counts every posted press of
every run, failed ones included. No new launch or cycle starts past `--bound` seconds. Exit 0
with nothing lost and nothing failed, 1 with a press lost, 3 with none lost and a run failed
otherwise, 2 when nothing ran. Debug by default (`RC_PROOF_APP=release` for the record). Not in
`make test` or the gate.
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

    def line(self):
        def shown(bucket):
            keys = [k for k in ddp.PRESS_CLASSES if k in bucket] + ["front-at-post"]
            return "{" + ", ".join(f"{k}: {bucket.get(k, 0)}" for k in keys) + "}"
        return (f"{self.clicks} clicks: {self.delivered} delivered, {self.lost} lost, "
                f"{self.failed} failed otherwise; lost {shown(self.classes['lost'])}; delivered "
                f"{shown(self.classes['delivered'])}; hardware input within 1 s of "
                f"{self.hardware} presses")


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
        doc.run([{"action": "click", "target": {"id": "actionlane.addaction"}}])
        status, since = last_run()
        after = actions(doc)
        previous["added"] = status["state"] == "done" and after == before + 1
        previous["count"] = after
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
        doc.run([{"action": "choose", "target": {"id": "timelinebar.addshape"},
                  "item": "Arrow"}])
        status, since = last_run()
        added = [c for c in doc.clips() if c["id"] not in ids]
        if added:
            doc.call("undo")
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
            if not prepare(doc):
                print(f"  launch {number}: not active and key within {ddp.ACTIVE_BOUND} s",
                      flush=True)
        except Exception as error:  # noqa: BLE001 — this launch's failure, never the soak's
            print(f"FAILED {number} fixture: {type(error).__name__}: {error}", flush=True)
            return
        for cycle in range(1, cycles + 1):
            if time.monotonic() - began > bound:
                print(f"  the bound ({bound} s) reached before cycle {number}.{cycle}",
                      flush=True)
                break
            try:
                doc.call("select_inspector_tab", tab="clip")
            except Exception as error:  # noqa: BLE001 — this launch's failure, never the soak's
                print(f"FAILED {number}.{cycle} set-up: {type(error).__name__}: {error}",
                      flush=True)
                break
            previous = {"added": False, "count": 0}
            for name in CLICKS:
                if name == "remove" and not previous["added"]:
                    continue
                where = f"{number}.{cycle} {name}"
                try:
                    outcome, status, since = click(doc, name, previous)
                except Exception as error:  # noqa: BLE001 — a click's failure, never the soak's
                    tally.clicks += 1
                    tally.failed += 1
                    print(f"FAILED {where} {type(error).__name__}: {error}", flush=True)
                    continue
                tally.clicks += 1
                tally.hardware_near(status)
                report = ddp.press_report(status, since)
                if outcome == "delivered":
                    tally.delivered += 1
                    tally.count("delivered", status)
                    classes = [ddp.press_classes(d, u) for d, u in tally.presses(status)]
                    if any(c != ["delivered"] for c in classes):
                        print(f"CARRIED {where} {report}", flush=True)
                elif outcome == "lost":
                    tally.lost += 1
                    tally.count("lost", status)
                    print(f"LOST {where} {report}", flush=True)
                else:
                    tally.failed += 1
                    print(f"FAILED {where} {outcome}", flush=True)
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
    args = parser.parse_args()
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
        if time.monotonic() - began > args.bound:
            print(f"  the bound ({args.bound:.0f} s) reached before launch {number}", flush=True)
            break
        one_launch(binary, number, args.cycles, began, args.bound, tally)
    print(f"  {time.monotonic() - began:.0f} s", flush=True)
    print(tally.line(), flush=True)
    if tally.clicks == 0:
        return 2
    if tally.lost:
        return 1
    return 3 if tally.failed else 0


if __name__ == "__main__":
    sys.exit(main())
