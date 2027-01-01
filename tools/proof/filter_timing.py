#!/usr/bin/env python3
"""FE3a's timing command (#903; spec §11 WF-9 (c), (o), (w), (x)) — what written filters cost at 4K,
and whether the heaviest the check accepts of each kind stays near the 25 ms its work limit stands
for.

    python3 tools/proof/filter_timing.py --smoke      # five light files of the trial's
    python3 tools/proof/filter_timing.py --measure    # those and the heaviest the check accepts

**`--measure` is run once, by hand, on a quiet Mac, with nothing else drawing or building.** It
confirms `MAX_WORK` (`filter/src/work.rs`) and the weights (`filter/src/weight.rs`), by each kind's
ms at its heaviest. While a phase is built only `--smoke` is run: it shows the command works, and
its numbers confirm nothing.

Every text the card is given is the check's own: the drawing (`filter_check_probe.swift`'s `draw`)
takes paths, checks each file in its own process and compiles what that check answered. It ends at
once, drawing nothing more, when the check refuses a file, when a first draw at a tenth of each side
says the whole would take over 100 ms, and when a frame fails, takes over 100 ms of the card's time
or is not finished in 10 s. This script then names the file and why, and exits 1.

Four kinds of file are written, each as a ladder of sizes under `work/filter-timing/ladder/`, and
the heaviest the check accepts of each is kept in `work/filter-timing/files/`:

- `reads` — four passes, each reading the picture 64 times or fewer, far apart;
- `arithmetic` — sums, products and quotients of four numbers at once;
- `math` — `pow`, `exp`, `sin` and `sqrt`;
- `memory` — an `array<vec4f, 246>` written and read: 3,936 bytes, and the 148 a pass of this shape
  keeps beside it, of a filter's 4,096.

The last three turn their loop as often as `TURNS` says, each its own count, so that the heaviest of
each lands within 15 % of `MAX_WORK`. The heaviest `reads` does not: `MAX_READS` holds it.

Each result hangs on `picture(uv)` and the loop's counter, feeds the next, and is returned, so Metal
can leave none of it out. A link of a chain is a `let`, which costs a name and no copy, so nearly
all the work counted is work done.

Everything is drawn at 3840 × 2160, lightest first by counted work, in one process. It prints a line
a file, and writes `work/filter-timing/results.json`. `--measure` then prints, for the heaviest of
each kind, its median ms and whether that is within its bound (`BOUNDS_MS`: 65 for `reads`, whose
far reads the work counts low, and 50 for the others), and one line, `CONFIRMED` or
`NOT CONFIRMED: <names>`; a file a stop kept from being drawn is not confirmed. Exit 0, 1 when it is
not confirmed and on a stop or a failure, 2 on usage.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/proof"))
sys.path.insert(0, str(ROOT / "tools/proof/graphics_spike"))
import bounded  # noqa: E402
import filter_check_proof as proof  # noqa: E402

WORK = ROOT / "tools/proof/work/filter-timing"
SIZE = (3840, 2160)
LIMIT_MS = 100
# The most the heaviest file of each kind may take for the work limit to be confirmed (WF-9 (w)).
BOUNDS_MS = {"reads": 65, "arithmetic": 50, "math": 50, "memory": 50}
SMOKE = ("copy", "posterize", "vhs", "blur_half", "blur")
CELLS = 246             # of 16 bytes: one more is over the filter's own bytes
# A loop's, by kind; `x + n`, each under `memory`'s, stays inside the array.
TURNS = {"arithmetic": 120, "math": 16, "memory": 16}
# The links a turn has: each size at most a twentieth over the one before it.
SIZES = sorted({round(1.05 ** n) for n in range(0, 117)})


def block(name, passes):
    listed = ", ".join(f'{{"fn": "{one}"}}' for one in passes)
    return (f'/*filter\n{{"format": 1, "name": "{name}", "author": "filter_timing.py", "settings": [],\n'
            f' "passes": [{listed}]}}\n*/\n')


def reads(size):
    """Four passes of `size` reads, each the last one's picture read far from the pixel."""
    passes = ("first", "second", "third", "fourth")
    text = block(f"Reads {size}", passes)
    for name, reader in zip(passes, ("picture", "previous", "previous", "previous")):
        text += (f"fn {name}(uv: vec2f) -> vec4f {{\n    var sum = vec4f(0.0);\n"
                 f"    for (var i = 0; i < {size}; i++) {{\n"
                 f"        sum += {reader}(fract(uv + vec2f(0.381966, 0.618034) * f32(i)));\n"
                 f"    }}\n    return sum / {size}.0;\n}}\n")
    return text


def chained(kind, size, before, link):
    """One pass: a loop of the kind's turns, each `size` links, `p<n>` made of `p<n - 1>`."""
    turns = TURNS[kind]
    links = "".join("        " + link.format(n=n, m=n - 1, a=(7 * n) % turns, b=(11 * n + 5) % turns) + "\n"
                    for n in range(1, size + 1))
    return (block(f"{kind.capitalize()} {size}", ("main",))
            + "fn main(uv: vec2f) -> vec4f {\n    let start = picture(uv);\n"
            + "    let g = start + 1.25;\n    var c = start;\n" + before
            + f"    for (var i = 0u; i < {turns}u; i++) {{\n"
            + "        let x = i;\n        let f = start * f32(x) * 0.008;\n        let p0 = c + f;\n" + links
            + f"        c = p{size};\n    }}\n    return c;\n}}\n")


def arithmetic(size):
    # A link stays under 1.3 whatever the last one was, and no two fold into one.
    return chained("arithmetic", size, "", "let p{n} = (p{m} + f) / (p{m} * p{m} + g);")


def math(size):
    return chained("math", size, "", "let p{n} = exp(sin(sqrt(pow(p{m} + g, g) + f)));")


def memory(size):
    return chained("memory", size, f"    let h = start * 0.5;\n    var cells: array<vec4f, {CELLS}>;\n",
                   "let p{n} = (p{m} + cells[x + {a}u]) * h; cells[x + {b}u] = p{n};")


KINDS = {"reads": (reads, list(range(1, 65))), "arithmetic": (arithmetic, SIZES),
         "math": (math, SIZES), "memory": (memory, [n for n in SIZES if n <= TURNS["memory"]])}


def described(binary, paths):
    """Each path's counted work, None for a refused file; or None and why."""
    answer, why = proof.check(binary, paths)
    if answer is None:
        return None, why
    return {Path(row["file"]): json.loads(row["describe"])["work"] if row["accepted"] else None
            for row in answer["files"]}, None


def picks(binary):
    """The heaviest file of each kind the check accepts: [(name, path, work)], or None and why."""
    ladder, files = WORK / "ladder", WORK / "files"
    for folder in (ladder, files):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
    chosen = []
    for kind, (write, sizes) in KINDS.items():
        rungs = {}
        for size in sizes:
            path = ladder / f"{kind}-{size}.fjfilter"
            path.write_text(write(size))
            rungs[path] = size
        work, why = described(binary, list(rungs))
        if work is None:
            return None, f"{kind}: {why}"
        accepted = [path for path in rungs if work[path] is not None]
        if not accepted:
            return None, f"{kind}: the check accepts no size of it"
        heaviest = max(accepted, key=lambda path: work[path])
        kept = files / f"{kind}.fjfilter"
        shutil.copyfile(heaviest, kept)
        print(f"  pick {kind}: size {rungs[heaviest]} of {sizes[-1]}, {work[heaviest]:,} of work",
              flush=True)
        chosen.append((kind, kept, work[heaviest]))
    return chosen, None


def confirmed(rows, chosen, ended):
    """Prints whether each pick's ms is within its bound, then the verdict: whether all are and the
    run `ended` with no stop, and {name: what it took}."""
    took = {row["name"]: row["ms"]["median"] for row in rows}
    said = {}
    for name, _, _ in chosen:
        ms, bound = took.get(name), BOUNDS_MS[name]
        within = ms is not None and ms <= bound
        said[name] = {"ms": ms, "bound_ms": bound, "within": within}
        print(f"  {name:<11} " + ("not drawn" if ms is None else f"{ms:.3f} ms")
              + f", {'within' if within else 'NOT within'} {bound} ms")
    over = [name for name, one in said.items() if not one["within"]]
    if not ended and not over:
        over = ["the run, which stopped"]
    print("NOT CONFIRMED: " + ", ".join(over) if over else "CONFIRMED")
    return not over, said


def run(measure):
    WORK.mkdir(parents=True, exist_ok=True)
    binary, why = proof.build()
    if binary is None:
        print(f"the probe did not build: {why}")
        return 1
    print(f"filter timing — {'--measure' if measure else '--smoke'}, {SIZE[0]} × {SIZE[1]}", flush=True)
    chosen, why = picks(binary)
    if chosen is None:
        print(f"no picks: {why}")
        return 1
    paths = {name: proof.FIXTURES / f"good/{name}.fjfilter" for name in SMOKE}
    if measure:
        paths["blur_step_reference"] = proof.FIXTURES / "blur_step_reference.fjfilter"
        paths.update({name: path for name, path, _ in chosen})
    work, why = described(binary, list(paths.values()))
    if work is None or None in work.values():
        print(f"the check refuses a file to draw: {why or work}")
        return 1
    order = sorted(paths, key=lambda name: work[paths[name]])
    warmup, frames = (5, 40) if measure else (2, 5)
    job = {"width": SIZE[0], "height": SIZE[1], "warmup": warmup, "frames": frames,
           "limit_ms": LIMIT_MS, "files": [str(paths[name]) for name in order]}
    (WORK / "job.json").write_text(json.dumps(job, indent=1))
    # A frame ends in 10 s or the process does, and no frame over 100 ms is followed by another.
    ran = bounded.run([str(binary), "draw", str(WORK / "job.json")], 300)
    names = {str(path): name for name, path in paths.items()}
    rows, stopped = [], None
    for line in ran["stdout"].splitlines():
        row = json.loads(line)
        row["name"] = names.get(row["file"], row["file"])
        if "stopped" in row:
            stopped = row
            break
        row["ms_per_1000"] = row["ms"]["median"] / row["work"] * 1000
        rows.append(row)
        print(f"  {row['name']:<20} work {row['work']:>7,}  median {row['ms']['median']:7.3f} ms  "
              f"largest {row['ms']['max']:7.3f} ms  {row['ms_per_1000']:.4f} ms per 1,000 of work",
              flush=True)
    results = {"mode": "measure" if measure else "smoke", "size": SIZE, "warmup": warmup,
               "frames": frames, "picks": {name: count for name, _, count in chosen}, "rows": rows,
               "stopped": stopped}
    code = 0
    if stopped or ran["rc"] != 0 or len(rows) != len(order):
        said = (f"{stopped['name']}: {stopped['stopped']} — {stopped['detail']}" if stopped
                else f"rc {ran['rc']}, expired {ran['expired']}: {ran['stderr'][-300:]}")
        print(f"STOPPED after {len(rows)} of {len(order)} files: {said}")
        code = 1
    if measure:
        results["confirmed"], results["bounds"] = confirmed(rows, chosen, code == 0)
        code = 0 if results["confirmed"] else 1
    else:
        print("smoke: no near-limit file is drawn, and nothing is confirmed")
    (WORK / "results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n")
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--measure", action="store_true")
    return run(parser.parse_args().measure)


if __name__ == "__main__":
    sys.exit(main())
