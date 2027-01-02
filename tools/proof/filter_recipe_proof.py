#!/usr/bin/env python3
"""FE3b part 2, phase 2a (#903; `designs/filters-engine.md` §10.4; spec §7.3, §11 WF-25) — the
recipe carries a clip's written filters, and the app reads them. No app is launched and nothing is
drawn.

    python3 tools/proof/filter_recipe_proof.py
    python3 tools/proof/filter_recipe_proof.py --mutant NAME

What the recipe holds is `core/tests/written_filter_recipe.rs`'s to say, and `make test` runs it. This
script holds the app's side, over `filter_saving_proof.py`'s two projects, one rectangle with and
without a written filter whose setting an action ramps, at 1 s, halfway up:

P1  `filter_recipe_probe.swift` builds over `app/Sources` and answers;
D1  the layer's decoded `filterFrame` is the recipe text's four numbers, and `writtenFilters` is the one
    entry, its setting halfway; without the filter they are nil and empty.

`--mutant NAME` takes one decision out and passes when exactly its rows fail. A core mutant edits a copy
of the tree and runs that test file there, its rows the tests (T1 to T6, `TESTS`) that fail;
`decode-dropped` edits a copy of `app/Sources` and runs P1 and D1 on the probe built from it. Exit 0
when every row passes (or a mutant failed exactly its rows), 1 otherwise, 2 when a mutant could not be
run.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/proof"))
sys.path.insert(0, str(ROOT / "tools/proof/graphics_spike"))
import bounded  # noqa: E402
import filter_saving_proof as saving  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/filter-recipe"
TEST = "written_filter_recipe"
CARGO_BOUND = 540
HALFWAY = 1  # second

# The core's rows, by test.
TESTS = {
    "a_layer_carries_its_entry_halfway_up_a_ramp_and_all_four_numbers": "T1",
    "a_layer_with_none_has_a_null_frame": "T2",
    "the_frame_is_counted_from_the_clips_first_on_the_canvas_grid": "T3",
    "each_clip_and_each_showing_of_a_nest_has_its_own_seed": "T4",
    "the_unit_is_the_pictures_shorter_side_or_its_canvass": "T5",
    "an_adjustment_clips_layer_leaves_it_out": "T6",
}
FILTER = "core/src/recipe_filter.rs"

# name: (the rows that fail, and no other; the edits)
MUTANTS = {
    "project-time": (["T3"], [(
        FILTER, "frames_between(instance.origin, t, fps)", "frames_between(0, t, fps)")]),
    "seed-clip-only": (["T4"], [(
        FILTER, "path_seed(&instance.path())", "path_seed(&[instance.clip.id])")]),
    "unit-container": (["T5"], [(
        "core/src/recipe_layer.rs", "(Some(width), Some(height)) if frame.picture =>",
        "(Some(width), Some(height)) if frame.picture && false =>")]),
    "adjustment-keeps": (["T6"], [(
        "core/src/edit_adjustment.rs",
        "FilterKind::Blur | FilterKind::Sharpen | FilterKind::Pixelate | FilterKind::Custom\n",
        "FilterKind::Blur | FilterKind::Sharpen | FilterKind::Pixelate\n")]),
    "frame-always": (["T2", "T6"], [(FILTER, "if !written {", "if !written && false {")]),
    "decode-dropped": (["D1"], [(
        "app/Sources/FrameRecipe.swift", "        filterFrame = c.lenient(.filterFrame)\n",
        "        filterFrame = nil\n")]),
}


def probe(sources, out, paths):
    """The probe's answer over `paths`, built from `sources`."""
    out.mkdir(parents=True, exist_ok=True)
    entry_point, binary = out / "main.swift", out / "filter-recipe-probe"
    shutil.copyfile(ROOT / "tools/proof/filter_recipe_probe.swift", entry_point)
    swift_build.build(sources=[*swift_build.app_sources(sources), entry_point], output=binary)
    ran = bounded.run([str(binary), str(HALFWAY * saving.SEC), *map(str, paths)], 60)
    if ran["rc"] != 0:
        raise RuntimeError(f"the probe ended {ran['rc']}: {(ran['stderr'] or ran['stdout'])[-300:]}")
    return json.loads(ran["stdout"])["projects"]


def decoded(projects):
    """D1: what the app read beside what the core wrote."""
    layers = [json.loads(one["recipe"])["layers"] for one in projects]
    if [len(one) for one in layers] != [1, 1] or [len(one["layers"]) for one in projects] != [1, 1]:
        return False, f"layers {[len(one) for one in layers]}"
    wrote, read = layers[0][0]["filter_frame"], projects[0]["layers"][0]
    numbers = wrote is not None and read["frame"] == wrote and wrote["frame"] == 30 * HALFWAY
    entry = read["written"] == [saving.entry(6.0)]
    bare = projects[1]["layers"][0] == {"frame": None, "written": []}
    empty = layers[1][0]["filter_frame"] is None
    return (numbers and entry and bare and empty,
            f"wrote {wrote}, read {read['frame']}; the entry halfway: {entry}; without one nil and "
            f"empty: {bare and empty}")


def proof(sources, out):
    """Scores both rows; answers the names of those that failed."""
    paths = []
    out.mkdir(parents=True, exist_ok=True)
    for name, entries in (("with", (saving.entry(4.0), saving.entry(8.0))), ("without", ())):
        paths.append(out / f"{name}.json")
        paths[-1].write_text(json.dumps(saving.project(*entries)))
    try:
        answer, why = probe(sources, out, paths), None
    except Exception as error:  # noqa: BLE001 — an instrument that cannot run is a FAIL
        answer, why = None, f"{type(error).__name__}: {error}"[:600]
    rows = {"P1": (answer is not None and len(answer) == 2, why or f"{len(answer)} projects read"),
            "D1": decoded(answer) if answer else (False, "the probe gave no answer")}
    for name, (ok, detail) in rows.items():
        print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)
    return {name for name, (ok, _) in rows.items() if not ok}


# ---- mutants -------------------------------------------------------------------

def edited(name, tree):
    """The mutant's edits made in the copy `tree`; why not, or None."""
    for file, anchor, replacement in MUTANTS[name][1]:
        text = (tree / file).read_text()
        if text.count(anchor) != 1:
            return f"the anchor occurs {text.count(anchor)} times in {file}"
        (tree / file).write_text(text.replace(anchor, replacement))
    return None


def core_mutant(name):
    """The rows whose tests fail in the edited copy, or (None, why)."""
    from hevc_alpha_proof import own_core

    made, why = tree_copy.make_copy(str(WORK / "tree"), agent=False)
    if made is None:
        return None, why
    tree = Path(made)
    if why := own_core(tree):
        return None, why
    shutil.copytree(ROOT / "core/tests", tree / "core/tests")
    if why := edited(name, tree):
        return None, why
    ran = bounded.run(["cargo", "test", "--release", "--locked", "--test", TEST], CARGO_BOUND,
                      cwd=str(tree / "core"))
    text = ran["stdout"] + ran["stderr"]
    (WORK / f"{name}.log").write_text(text)
    scored = dict(re.findall(r"^test (\S+) \.\.\. (ok|FAILED)", text, re.M))
    if ran["expired"] or set(scored) != set(TESTS):
        return None, f"cargo test did not run the six tests (rc {ran['rc']}): {text[-400:]}"
    return {TESTS[test] for test, said in scored.items() if said == "FAILED"}, None


def app_mutant(name):
    """The rows that fail on the probe built from an edited copy of `app/Sources`."""
    copy = WORK / "tree"
    shutil.copytree(ROOT / "app/Sources", copy / "app/Sources")
    if why := edited(name, copy):
        return None, why
    return proof(copy / "app/Sources", WORK / name), None


def run_mutant(name):
    rows, edits = MUTANTS[name]
    tree_copy.remove_tree(str(WORK / "tree"))
    failed, why = (core_mutant if edits[0][0].startswith("core/") else app_mutant)(name)
    tree_copy.remove_tree(str(WORK / "tree"))
    if failed is None:
        print(f"mutant {name}: it could not be run — {why}")
        return 2
    exact = failed == set(rows)
    print(f"MUTANT {'PASS' if exact else 'FAILURE'}: {name} — failed {sorted(failed)}, its rows {rows}")
    return 0 if exact else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if args.mutant:
        return run_mutant(args.mutant)
    failed = proof(ROOT / "app/Sources", WORK / "app")
    print(f"\n{2 - len(failed)}/2 rows passed" + (f"; failed {sorted(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
