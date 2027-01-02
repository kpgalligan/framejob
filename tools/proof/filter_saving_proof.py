#!/usr/bin/env python3
"""FE3b part 1, phase 1a (#903; `designs/filters-engine.md` §10.4; spec §11 WF-16…WF-20) — a written
filter saved on a clip, and no door of the app that puts one there until it is drawn.

    python3 tools/proof/filter_saving_proof.py [--only ROWS]
    python3 tools/proof/filter_saving_proof.py --mutant NAME

Drives its own instance on a scratch home over packages it writes: one rectangle that fills a
640 × 360 canvas, with a Sepia that an action ramps, and the same project with a written filter before
the Sepia on the clip and at the action's end.

G1  `set_video` with a written filter answers the gate's sentence, and `get_project` is unchanged;
G2  so does `paste` of a clip that has one;
O1  the package with the two entries, at the header's format version, opens, and `get_project`
    returns both whole;
O2  `render_frame`'s PNGs are the same bytes with the entries and without, at the start and halfway up
    the ramp, though the recipe holds the written filter, and holds it ahead of the Sepia. The recipe
    (`filter_saving_probe.swift`) is the one without the entries once its `custom` entry is taken out
    and its `filter_frame` made null, so nothing else in it moved (WF-25). The start and halfway differ,
    so there is a filter to see;
O3  after another edit and `save_project`, `project.json` holds both as the fixture wrote them,
    their keys' order and their numbers' spelling included;
P1  the probe's checks: `FilterProps` reads and writes back both shapes, the shader's codes are 1…7
    and 0, and the gate finds an entry in a patch, an end patch and a pasted nest and passes an op
    with none;
L1  the log has no `Frame Job: ` line.

`--mutant NAME` makes the edit in a copy of the tree, builds that copy's app and the probe from it and
passes when exactly the mutant's rows fail. Debug unless `RC_PROOF_APP` says otherwise. Exit 0 when
every row passes (or a mutant failed exactly its rows), 1 otherwise, 2 when a mutant could not be run.
"""

import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/proof"))
sys.path.insert(0, str(ROOT / "tools/proof/graphics_spike"))
import bounded  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402
from e1_proof import format_version  # noqa: E402

BASE = ROOT / "tools/proof/work/filter-saving"
ROWS = ("G1", "G2", "O1", "O2", "O3", "P1", "L1")
SEC = 600_000
SENTENCE = ("This version of Frame Job does not draw written filters yet, so one cannot be put on a "
            "clip.")
BUILD_BOUND = 1500
GATE = "app/Sources/WrittenFilterGate.swift"

# name: (the rows that fail, and no other; the edits)
MUTANTS = {
    "gate-off": (["G1", "G2"], [(
        "app/Sources/ReelCore.swift",
        "        if let refusal = WrittenFilterGate.refusal(for: op) { return .refused(refusal) }\n",
        "")]),
    "gate-shallow": (["G2", "P1"], [(
        GATE, "                    || holdsEntry(inner)\n",
        "                    || (object[\"patch\"] != nil && holdsEntry(inner))\n")]),
    "settings-dropped": (["P1"], [(
        "app/Sources/OpDictionaries.swift",
        "            \"settings\": (settings ?? [:]).mapValues { $0.json },\n",
        "            \"settings\": [String: Any](),\n")]),
}

results, selected = {}, set(ROWS)


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append(bool(ok))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def entry(levels):
    return {"kind": "custom", "filter": "two-tone",
            "settings": {"levels": levels, "flip": True, "mode": "hard",
                         "tint": [0.25, 0.5, 1.0, 1.0]}}


def project(*entries):
    """The fixture, with `entries` (the clip's own and the end's) or with neither."""
    def filters(amount, one):
        return [*entries[one:one + 1], {"kind": "sepia", "amount": amount}]

    shape = {"kind": "rectangle", "width": 640.0, "height": 360.0, "stroke": None,
             "fill": [0.1, 0.4, 0.9, 1.0]}
    action = {"id": 3, "start": 0, "duration": 2 * SEC, "curve": "linear",
              "end": {"video": {"filters": filters(1.0, 1)}}}
    return {"version": format_version(),
            "canvas": {"width": 640, "height": 360, "fps": [30, 1],
                       "background": [0.0, 0.0, 0.0, 1.0]},
            "media": [], "tracks": [{"id": 1, "name": "Track 1"}],
            "clips": [{"id": 2, "track": 1, "start": 0, "duration": 4 * SEC,
                       "source": {"kind": "shape"}, "video": {"filters": filters(0.0, 0)},
                       "shape": shape, "actions": [action]}],
            "markers": [], "nests": [], "next_id": 10}


def package(work, name, value):
    path = work / f"{name}.framejob"
    path.mkdir(parents=True)
    (path / "project.json").write_text(json.dumps(value, indent=1))
    return path


def entries_of(value):
    clip = value["clips"][0]
    lists = clip["video"]["filters"], clip["actions"][0]["end"]["video"]["filters"]
    return [one for filters in lists for one in filters if one["kind"] == "custom"]


def refused(name, client, path, tool, **arguments):
    """`tool` answers the gate's sentence and leaves the project as it was."""
    before = client.call_with("get_project", {"project": str(path)})["project"]
    try:
        said = f"it was done: {str(client.call_with(tool, {'project': str(path), **arguments}))[:120]}"
    except mcp.ToolError as error:
        said = str(error)
    after = client.call_with("get_project", {"project": str(path)})["project"]
    check(name, SENTENCE in said and after == before,
          f"{tool}: {said[:200]!r}; the project unchanged: {after == before}")


def app_rows(client, work, with_path, without_path, fixture):
    wants = entries_of(fixture)
    for path in (with_path, without_path):
        client.call("open_project", path=str(path))
    refused("G1", client, without_path, "set_video", clips=[2], patch={"filters": [wants[0]]})
    pasted = copy.deepcopy(fixture["clips"][0])
    pasted["track"] = 0
    refused("G2", client, without_path, "paste", at=5 * SEC,
            payload={"clips": [pasted], "media": []})

    got = entries_of(client.call_with("get_project", {"project": str(with_path)})["project"])
    check("O1", got == wants and len(got) == 2, f"{len(got)} entries, as the fixture's: {got == wants}")

    shots = {}
    for name, path in (("with", with_path), ("without", without_path)):
        for t in (0, SEC):
            out = work / f"{name}-{t}.png"
            client.call_with("render_frame", {"project": str(path), "t": t, "path": str(out)})
            shots[name, t] = out.read_bytes()
    same = all(shots["with", t] == shots["without", t] for t in (0, SEC))
    seen = shots["with", 0] != shots["with", SEC]
    check("O2", same and seen, f"the frames are the same bytes: {same}; the ramp shows: {seen}")

    client.call_with("set_video", {"project": str(with_path), "clips": [2],
                                   "patch": {"opacity": 0.9}})
    client.call_with("save_project", {"project": str(with_path)})
    saved = json.loads((with_path / "project.json").read_text())
    kept = json.dumps(entries_of(saved)) == json.dumps(wants)
    edited = saved["clips"][0]["video"]["opacity"] == 0.9
    check("O3", kept and edited, f"both as they were written: {kept}; the edit saved: {edited}")
    for path in (with_path, without_path):
        client.call_with("close_project", {"project": str(path), "discard": True})


def instance_rows(binary, work, *fixtures):
    log = work / "instance.log"
    launched = mcp.launch(str(binary), log_path=str(log), timeout=120,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(work / "home")}))
    try:
        if launched.client is None:
            raise RuntimeError("the app did not listen")
        app_rows(launched.client, work, *fixtures)
    finally:
        launched.stop()
        lines = [x.strip() for x in open(log, errors="replace") if "Frame Job: " in x]
        check("L1", not lines, f"grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")


def probe_rows(tree, work, with_path, without_path):
    entry_point, binary = work / "main.swift", work / "filter-saving-probe"
    shutil.copyfile(ROOT / "tools/proof/filter_saving_probe.swift", entry_point)
    library = tree / "core/target/release/libframejob_core.a"
    swift_build.build(sources=[*swift_build.app_sources(tree / "app/Sources"), entry_point],
                      output=binary, library=None if tree == ROOT else library)
    ran = bounded.run([str(binary), str(with_path / "project.json"),
                       str(without_path / "project.json"), str(SEC)], 60)
    if ran["rc"] != 0:
        raise RuntimeError(f"the probe ended {ran['rc']}: {(ran['stderr'] or ran['stdout'])[-300:]}")
    answer = json.loads(ran["stdout"])
    bad = [f"{one['name']} {one['detail']}"[:200] for one in answer["checks"] if not one["ok"]]
    check("P1", not bad and len(answer["checks"]) == 14,
          f"{len(answer['checks']) - len(bad)} of {len(answer['checks'])} checks; {bad}")
    check("O2", answer["recipes_equal"], "the recipe has the entry and is otherwise the one without: "
          f"{answer['recipes_equal']}")


def scored(names, rows, *arguments):
    """`rows`, its failure scored on each of `names` that has no score yet."""
    if not selected & set(names):
        return
    try:
        rows(*arguments)
    except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
        for name in names:
            if name not in results or name == "O2":
                check(name, False, f"{type(error).__name__}: {error}"[:600])


def run(tree, binary, work):
    fixture = project(entry(4.0), entry(8.0))
    with_path, without_path = package(work, "with", fixture), package(work, "without", project())
    # The probe first: the instance saves the package it reads.
    scored(("P1", "O2"), probe_rows, tree, work, with_path, without_path)
    scored(("G1", "G2", "O1", "O2", "O3", "L1"), instance_rows, binary, work, with_path, without_path,
           fixture)


def mutant_tree(name, work):
    """A copy of the tree with the mutant's edits and its own built app, or (None, why)."""
    from hevc_alpha_proof import own_core

    made, reason = tree_copy.make_copy(str(work / "tree"))
    if made is None:
        return None, reason
    tree, edits = Path(made), MUTANTS[name][1]
    # Its own core always: the probe links the copy's library.
    if reason := own_core(tree):
        return None, reason
    for path, anchor, replacement in edits:
        text = (tree / path).read_text()
        if text.count(anchor) != 1:
            return None, f"the anchor occurs {text.count(anchor)} times in {path}"
        (tree / path).write_text(text.replace(anchor, replacement))
    app, reason = tree_copy.build_app(tree, BUILD_BOUND)
    return (tree, proof_app.executable(app)) if app else (None, reason)


def main():
    global selected
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    if args.only:
        selected = {one.strip() for one in args.only.split(",") if one.strip()}
        if selected - set(ROWS):
            print(f"unknown rows: {sorted(selected - set(ROWS))}")
            return 2
    work = BASE / (args.mutant or "app")
    if work.exists():
        tree_copy.remove_tree(str(work))
    (work / "home").mkdir(parents=True)
    if args.mutant:
        tree, binary = mutant_tree(args.mutant, work)
        if tree is None:
            print(f"mutant {args.mutant}: it could not be run — {binary}")
            return 2
    else:
        tree, binary = ROOT, proof_app.binary()
    run(tree, binary, work)
    failed = sorted(name for name, runs in results.items() if not all(runs))
    lost = sorted(selected - set(results))
    print(f"\n{len(results) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {failed}" if failed else "") + (f"; never scored {lost}" if lost else ""))
    if args.mutant:
        tree_copy.remove_tree(str(work / "tree"))
        exact = not lost and failed == sorted(MUTANTS[args.mutant][0])
        print(f"MUTANT {'PASS' if exact else 'FAILURE'}: {args.mutant} — failed {failed}, its rows "
              f"{MUTANTS[args.mutant][0]}")
        return 0 if exact else 1
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
