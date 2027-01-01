#!/usr/bin/env python3
"""FE3a (#903; `designs/filters-engine.md` §10.3; spec §11 WF-8, WF-9, WF-11) — the written
filters' check through the app's own wrapper, `ReelCore+Filters.swift`. No app is launched and
nothing is drawn: no Metal text is compiled, a refused file's least of all.

Builds `filter_check_probe.swift` over `app/Sources` with `swift_build.py`, hands its `check` mode
every fixture of `filter/tests/fixtures/` and three files this script writes, and scores the answer
against the fixtures' own `expect.json` and the numbers written in the crate's source.

P1  the probe builds and answers;
G1  the 27 files of `good/` are accepted, and `blur_step_reference`;
G2  each description's keys, and each setting's and pass's, are the crate's in their order;
G3  each Metal text names its vertex function and every pass's entry point and is at most 65,536
    bytes, and a second check of the same bytes gives the same two texts;
G4  `four_blurs` counts four times `BLUR_STEP_WORK` and `blur_step_reference` once, and no file
    more than `MAX_WORK`, both read from `filter/src/work.rs`;
R1  the 48 files of `refused/` are refused at `expect.json`'s stage in its sentence (one of naga's,
    which ends `: `, by its start), with no description and no Metal;
R2  `barrier` is refused at line 7, column 5, and `format_two` with neither;
N1  empty `Data` is refused as `no_block` is;
N2  `ReelFilter.maxBytes`, the header's `RC_FILTER_MAX_BYTES` and the crate's `MAX_BYTES` agree, and
    a file one byte longer is refused in the sentence that says so;
B1  an array of 65,535 arrays of 65,535 numbers is refused, and not as the check's own failure;
L1  the description's `naga`, the crate's `NAGA` and both `Cargo.lock`s name one version;
S1  under `app/Sources` only `ReelCore+Filters.swift` names `rc_filter_`.

    python3 tools/proof/filter_check_proof.py
    python3 tools/proof/filter_check_proof.py --mutant NAME

`--mutant NAME` takes one decision of the check out and passes when exactly the rows of
`EXPECTED[NAME]` fail. A crate mutant edits a copy of `filter/` under `work/filter-check/` and runs
the test files `TESTS` names there, its rows those tests; `refusal-unread` edits a copy of
`app/Sources` and runs this proof's own rows on the probe built from it.

There is no mutant of `clean.rs`, `scan.rs`, `types.rs` or `values.rs`. With one of their rules out
a test ends the whole process by a stack overflow, or takes 1 GB or 5 s (the rows marked DANGER in
`filter/tests/values.rs`), so such a mutant names no row that failed. Those files' tests are what
holds them. Exit 0 when every row passes (or a mutant failed exactly its rows), 1 otherwise, 2 when
a mutant could not be run.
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
import swift_build  # noqa: E402

WORK = ROOT / "tools/proof/work/filter-check"
FIXTURES = ROOT / "filter/tests/fixtures"
WRAPPER = "ReelCore+Filters.swift"
ROWS = ("P1", "G1", "G2", "G3", "G4", "R1", "R2", "N1", "N2", "B1", "L1", "S1")
KEYS = ["format", "name", "author", "description", "settings", "settings_size", "vertex", "passes",
        "work", "bytes", "naga"]
SETTING_KEYS = ["name", "label", "help", "type", "min", "max", "default", "options", "offset"]
FUNCTION_KEYS = ["fn", "entry", "scale", "reads", "steps", "work"]
BLUR_KEYS = ["blur", "reads", "work"]
NO_SIZE = """/*filter
{"format": 1, "name": "No Size", "author": "proof", "settings": [], "passes": [{"fn": "main"}]}
*/
var<private> g: array<array<f32, 65535>, 65535>;
fn main(uv: vec2f) -> vec4f { return vec4f(uv.x); }
"""

MUTANTS = {
    "work-unlimited": [("filter/src/work.rs", [
        ("        if work > MAX_WORK {", "        if work > u64::MAX {"),
        ("    if total > MAX_WORK {", "    if total > u64::MAX {")])],
    "blur-step-free": [("filter/src/work.rs", [
        ("                work: BLUR_STEP_WORK,", "                work: 0,")])],
    "components-count-one": [("filter/src/weight.rs", [
        ("        TypeInner::Vector { size, .. } => size as u64,",
         "        TypeInner::Vector { .. } => 1,"),
        ("        TypeInner::Matrix { columns, rows, .. } => columns as u64 * rows as u64,",
         "        TypeInner::Matrix { .. } => 1,")])],
    "kinds-count-one": [("filter/src/weight.rs", [
        ("                most.saturating_mul(operator(op))",
         "                most.saturating_mul(operator(op).min(1))"),
        ("            most.saturating_mul(builtin(fun))",
         "            most.saturating_mul(builtin(fun).min(1))")])],
    "index-counts-one": [("filter/src/weight.rs", [
        ("        TypeInner::Array { .. } => units(module, base),",
         "        TypeInner::Array { .. } => 1,")])],
    "product-counts-cells": [("filter/src/weight.rs", [
        (".saturating_mul(*columns as u64),", ".max(*columns as u64),")])],
    "postlude-may-call-file": [
        ("filter/src/postlude.rs", [
            ("pub const KEPT: [&str; 17] = [", "pub const KEPT: [&str; 16] = ["),
            ('    "textureSampleLevel",\n', "")]),
        ("filter/src/contract.rs", [
            (".filter(|range| range.start < own) else {", ".filter(|_| own == usize::MAX) else {")])],
    "own-bytes-unlimited": [("filter/src/memory.rs", [
        ("        if theirs(span, own) && kept > MAX_OWN_BYTES {",
         "        if theirs(span, own) && kept > u64::MAX {"),
        ("        if kept > MAX_OWN_BYTES {", "        if kept > u64::MAX {")])],
    "metal-unlimited": [("filter/src/msl.rs", [
        ("        if self.full || piece.len() > MAX_METAL_BYTES - self.text.len() {",
         "        if self.full {")])],
    "refusal-unread": [("app/Sources/ReelCore+Filters.swift", [
        ("        guard let handle = made else { throw refusal(said) }",
         "        guard let handle = made else { throw refusal(nil) }")])],
}
# The crate's test files a crate mutant is run over.
TESTS = {
    "work-unlimited": ("limits", "refused"),
    "blur-step-free": ("limits",),
    "components-count-one": ("limits", "refused"),
    "kinds-count-one": ("limits", "refused"),
    "index-counts-one": ("limits", "refused"),
    "product-counts-cells": ("limits", "refused"),
    "postlude-may-call-file": ("format", "refused"),
    "own-bytes-unlimited": ("limits", "refused"),
    "metal-unlimited": ("limits",),
}
# The rows each mutant fails, and no other: found by running it.
EXPECTED = {
    "work-unlimited": {
        "limits::a_count_past_the_ceiling_says_more_than",
        "limits::a_large_value_counts_wherever_it_is_copied",
        "limits::a_pass_is_held_to_the_work_limit_to_the_last_step",
        "limits::the_passes_are_held_to_the_work_limit_together_and_by_area",
        "refused::every_refused_file_is_refused_at_its_stage_in_its_sentence"},
    "blur-step-free": {"limits::a_blur_step_is_priced_as_the_two_passes_it_stands_for"},
    "components-count-one": {
        "limits::a_blur_step_is_priced_as_the_two_passes_it_stands_for",
        "limits::a_constant_matrix_counts_wherever_the_metal_makes_it",
        "limits::an_operation_counts_by_its_kind_and_its_components",
        "refused::every_refused_file_is_refused_at_its_stage_in_its_sentence"},
    "kinds-count-one": {
        "limits::a_blur_step_is_priced_as_the_two_passes_it_stands_for",
        "limits::a_constant_matrix_counts_wherever_the_metal_makes_it",
        "limits::an_operation_counts_by_its_kind_and_its_components",
        "refused::every_refused_file_is_refused_at_its_stage_in_its_sentence"},
    "index-counts-one": {
        "limits::a_constant_counts_wherever_the_metal_makes_it",
        "limits::a_dynamic_index_counts_the_array_it_reads",
        "limits::a_large_value_counts_wherever_it_is_copied"},
    "product-counts-cells": {"limits::an_operation_counts_by_its_kind_and_its_components"},
    # `own_builtin`, whose `textureSampleLevel` the postlude then calls.
    "postlude-may-call-file": {
        "refused::every_refused_file_is_refused_at_its_stage_in_its_sentence"},
    "own-bytes-unlimited": {
        "limits::a_function_keeps_at_most_its_own_bytes",
        "limits::a_pass_keeps_its_dearest_chain_of_calls_and_every_private_variable",
        "limits::an_empty_value_is_kept_at_each_of_its_uses",
        "refused::every_refused_file_is_refused_at_its_stage_in_its_sentence"},
    "metal-unlimited": {"limits::the_metal_is_held_to_its_length"},
    "refusal-unread": {"R1", "R2", "N1", "N2", "B1"},
}


def build(sources=ROOT / "app/Sources", out=WORK):
    """The probe over `sources`: (its path, None), or (None, why)."""
    out.mkdir(parents=True, exist_ok=True)
    entry, binary = out / "main.swift", out / "filter-check-probe"
    shutil.copyfile(ROOT / "tools/proof/filter_check_probe.swift", entry)
    swift = sorted(p for p in Path(sources).glob("*.swift") if p.name != "main.swift")
    try:
        swift_build.build(sources=[*swift, entry], output=binary)
    except swift_build.SwiftBuildFailed as error:
        return None, f"{error}: " + "; ".join(error.diagnostics[:6])
    return binary, None


def check(binary, paths):
    """What the probe's `check` answers for `paths`, or (None, why)."""
    ran = bounded.run([str(binary), "check", *map(str, paths)], 300)
    try:
        answer = json.loads(ran["stdout"])
    except ValueError:
        answer = {}
    if ran["rc"] != 0 or answer.get("ok") is not True:
        return None, (f"rc {ran['rc']}, expired {ran['expired']}: "
                      + (ran["stderr"] or ran["stdout"])[-400:])
    return answer, None


def fixtures(folder):
    return sorted((FIXTURES / folder).glob("*.fjfilter"))


def written():
    """The proof's own files: one byte too long, and a type with no size."""
    folder = WORK / "files"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "too_long.fjfilter").write_bytes(b" " * (source_number("manifest.rs", "MAX_BYTES") + 1))
    (folder / "no_size.fjfilter").write_text(NO_SIZE)
    return folder / "too_long.fjfilter", folder / "no_size.fjfilter"


def source_number(file, name):
    text = (ROOT / "filter/src" / file).read_text()
    found = re.findall(rf"^pub const {name}: \w+ = ([0-9_]+);", text, re.M)
    if len(found) != 1:
        raise RuntimeError(f"{file} has {len(found)} `pub const {name}`")
    return int(found[0].replace("_", ""))


def locked_naga(path):
    found = re.findall(r'^name = "naga"\nversion = "([^"]+)"', (ROOT / path).read_text(), re.M)
    return found[0] if len(found) == 1 else found


class Answer:
    """The probe's rows by file."""

    def __init__(self, answer, good, refused, reference, long, sizeless):
        self.max_bytes, self.empty = answer["max_bytes"], answer["empty"]
        rows = {Path(row["file"]): row for row in answer["files"]}
        self.good = {p.stem: rows[p] for p in good}
        self.refused = {p.stem: rows[p] for p in refused}
        self.reference, self.long, self.sizeless = rows[reference], rows[long], rows[sizeless]

    def described(self):
        """Each accepted file's description, the reference's with them, its keys in the order of
        the text."""
        every = {**self.good, "blur_step_reference": self.reference}
        return {name: json.loads(row["describe"]) for name, row in every.items()}


def g1(a):
    bad = [f"{n}: {r['refusal']}" for n, r in {**a.good, "reference": a.reference}.items()
           if not r["accepted"]]
    return not bad and len(a.good) == 27, f"{len(a.good)} files and the reference; refused: {bad}"


def g2(a):
    bad = []
    for name, said in a.described().items():
        if list(said) != KEYS:
            bad.append(f"{name}: {list(said)}")
        bad += [f"{name}: {list(s)}" for s in said["settings"] if list(s) != SETTING_KEYS]
        bad += [f"{name}: {list(p)}" for p in said["passes"]
                if list(p) != (BLUR_KEYS if "blur" in p else FUNCTION_KEYS)]
    return not bad, f"{len(a.described())} descriptions; out of order: {bad[:3]}"


def g3(a):
    bad, longest = [], 0
    for name, said in a.described().items():
        row = a.reference if name == "blur_step_reference" else a.good[name]
        metal = row["metal"]
        names = [said["vertex"], *(p["entry"] for p in said["passes"] if "entry" in p)]
        bad += [f"{name}: no {one}(" for one in names if f"{one}(" not in metal]
        longest = max(longest, len(metal.encode()))
        if row["again"] is not True:
            bad.append(f"{name}: a second check differs")
    return not bad and longest <= 65_536, f"the longest is {longest:,} bytes; {bad[:3]}"


def g4(a):
    step, most = source_number("work.rs", "BLUR_STEP_WORK"), source_number("work.rs", "MAX_WORK")
    work = {name: said["work"] for name, said in a.described().items()}
    heaviest = max(work, key=work.get)
    return (work["four_blurs"] == 4 * step and work["blur_step_reference"] == step
            and work[heaviest] <= most,
            f"four_blurs {work['four_blurs']:,}, the reference {work['blur_step_reference']:,}, a "
            f"step {step:,}; the heaviest {heaviest} {work[heaviest]:,} of {most:,}")


def r1(a):
    expected = json.loads((FIXTURES / "refused/expect.json").read_text())
    most, bad = f"{source_number('work.rs', 'MAX_WORK'):,}", []
    for name, row in a.refused.items():
        want, said = expected.get(name), row["refusal"]
        if want is None or said is None or row["describe"] or row["metal"]:
            bad.append(f"{name}: {row}"[:200])
            continue
        sentence = want["refusal"].replace("{MAX_WORK}", most)
        message = said["message"]
        nagas = want["stage"] in ("parse", "validate") and sentence.endswith(": ")
        held = (message.startswith(sentence) and len(message) > len(sentence) if nagas
                else message == sentence)
        if said["stage"] != want["stage"] or not held:
            bad.append(f"{name}: {said['stage']}: {message}")
    return (not bad and len(a.refused) == 48 and set(a.refused) == set(expected),
            f"{len(a.refused)} files; not as expected: {len(bad)} {bad[:2]}")


def r2(a):
    place = {name: [(a.refused[name]["refusal"] or {}).get(k) for k in ("line", "column")]
             for name in ("barrier", "format_two")}
    return place == {"barrier": [7, 5], "format_two": [None, None]}, f"{place}"


def n1(a):
    want = json.loads((FIXTURES / "refused/expect.json").read_text())["no_block"]
    return a.empty == {"stage": want["stage"], "message": want["refusal"], "line": None,
                       "column": None}, f"{a.empty}"


def n2(a):
    crate = source_number("manifest.rs", "MAX_BYTES")
    header = re.findall(r"^#define RC_FILTER_MAX_BYTES (\d+)$",
                        (ROOT / "core/include/framejob_core.h").read_text(), re.M)
    said = (a.long["refusal"] or {}).get("message")
    return (header == [str(crate)] and a.max_bytes == crate
            and said == "the file is 65,537 bytes; at most 65,536",
            f"the wrapper {a.max_bytes}, the header {header}, the crate {crate}; {said}")


def b1(a):
    said = a.sizeless["refusal"]
    return said is not None and said["stage"] != "internal", f"{said}"


def l1(a):
    crate = re.findall(r'^pub const NAGA: &str = "([^"]+)";',
                       (ROOT / "filter/src/check.rs").read_text(), re.M)
    locks = {path: locked_naga(path) for path in ("core/Cargo.lock", "filter/Cargo.lock")}
    said = {d["naga"] for d in a.described().values()}
    return (len(crate) == 1 and said == set(crate) and set(locks.values()) == set(crate),
            f"described {sorted(said)}, the crate {crate}, {locks}")


def s1(sources):
    naming = sorted(p.name for p in Path(sources).glob("*.swift") if "rc_filter_" in p.read_text())
    return naming == [WRAPPER], f"{naming}"


def proof(sources, out):
    """Scores every row; answers the names of those that failed."""
    failed = []

    def row(name, body):
        try:
            ok, detail = body()
        except Exception as error:  # an instrument that cannot run is a FAIL
            ok, detail = False, f"raised {type(error).__name__}: {error}"
        print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)
        if not ok:
            failed.append(name)

    good, refused = fixtures("good"), fixtures("refused")
    reference = FIXTURES / "blur_step_reference.fjfilter"
    long, sizeless = written()
    binary, why = build(sources, out)
    answer = None
    if binary:
        answer, why = check(binary, [*good, *refused, reference, long, sizeless])
    row("P1", lambda: (answer is not None, why or f"{len(answer['files'])} files checked"))
    a = Answer(answer, good, refused, reference, long, sizeless) if answer else None
    for name, body in (("G1", g1), ("G2", g2), ("G3", g3), ("G4", g4), ("R1", r1), ("R2", r2),
                       ("N1", n1), ("N2", n2), ("B1", b1), ("L1", l1)):
        row(name, lambda body=body: body(a) if a else (False, "the probe gave no answer"))
    row("S1", lambda: s1(sources))
    return failed


# ---- mutants -------------------------------------------------------------------

def edited(name, tree):
    """The mutant's edits made in the copy `tree` holds; why not, or None."""
    for file, pairs in MUTANTS[name]:
        path = tree / file
        text = path.read_text()
        for anchor, replacement in pairs:
            if text.count(anchor) != 1:
                return f"the anchor {anchor!r} occurs {text.count(anchor)} times in {file}"
            text = text.replace(anchor, replacement)
        path.write_text(text)
    return None


def crate_mutant(name):
    """The crate's tests that fail in the edited copy, or (None, why)."""
    copy = WORK / name
    shutil.rmtree(copy, ignore_errors=True)
    copy.mkdir(parents=True)
    shutil.copytree(ROOT / "filter", copy / "filter", ignore=shutil.ignore_patterns("target"))
    if why := edited(name, copy):
        return None, why
    env = bounded.child_env({"CARGO_TARGET_DIR": str(WORK / "target")})
    failed = set()
    for test in TESTS[name]:
        ran = bounded.run(["cargo", "test", "--release", "--locked", "--test", test], 300,
                          cwd=str(copy / "filter"), env=env)
        text = ran["stdout"] + ran["stderr"]
        (copy / f"{test}.log").write_text(text)
        if ran["expired"] or "test result: " not in text:
            return None, (f"cargo test --test {test} did not finish its tests (rc {ran['rc']}, "
                          f"expired {ran['expired']}): {text[-400:]}")
        failed |= {f"{test}::{one}" for one in re.findall(r"^test (\S+) \.\.\. FAILED", text, re.M)}
    return failed, None


def app_mutant(name):
    copy = WORK / name
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(ROOT / "app/Sources", copy / "app/Sources")
    if why := edited(name, copy):
        return None, why
    failed = proof(copy / "app/Sources", copy / "out")
    return (None, "the probe did not build or answer") if "P1" in failed else (set(failed), None)


def run_mutant(name):
    print(f"FE3a — the {name} MUTANT ({', '.join(sorted(EXPECTED[name]))} must FAIL, and nothing "
          "else)", flush=True)
    failed, why = (crate_mutant if name in TESTS else app_mutant)(name)
    if failed is None:
        print(f"MUTANT {name}: it could not be run — {why}")
        return 2
    missed, more = sorted(EXPECTED[name] - failed), sorted(failed - EXPECTED[name])
    if failed and not missed and not more:
        print(f"MUTANT PASS: {name} — exactly its {len(failed)} rows FAILED: {', '.join(sorted(failed))}")
        return 0
    print(f"MUTANT FAILURE: {name} — failed {sorted(failed)}; did not fail {missed}; failed too {more}")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    if args.mutant:
        return run_mutant(args.mutant)
    print("FE3a — the written filters' check through ReelCore+Filters.swift", flush=True)
    failed = proof(ROOT / "app/Sources", WORK)
    print(f"{len(ROWS) - len(failed)}/{len(ROWS)}" + ("" if failed else " PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
