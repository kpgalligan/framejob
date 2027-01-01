#!/usr/bin/env python3
"""The written-filter trial (#903), judged by spec §11 WF-1: a filter as one text file (WGSL and
a block naming its settings and passes), checked and translated to Metal by naga in this folder's
crate, drawn at 16-bit float on this folder's bench beside a twin written by hand in Metal.

    python3 tools/proof/filter_spike/filter_spike.py --check [--only ROWS]   # all but timings, 960x540
    python3 tools/proof/filter_spike/filter_spike.py --measure               # adds the timings at 4K
    python3 tools/proof/filter_spike/filter_spike.py --stall                 # the ONE stall run
    python3 tools/proof/filter_spike/filter_spike.py --selftest              # the deciders, synthetic
    python3 tools/proof/filter_spike/filter_spike.py --mutant NAME           # exit 0 iff killed

Exit 0 when the B rows pass and no child crashed or ran out of time, whatever the VERDICT line
says: a word of it is a result, never a failure. 1 when an instrument failed; 2 when --measure
found the host gate H0 shut (its timing rows SKIP by name), or --stall found Z0 shut or its one
run already spent. Everything written is under `tools/proof/work/filter_spike/` (gitignored), and
every child runs under `graphics_spike/bounded.py`. The rows, files and outputs: README.md here.
"""

import argparse
import datetime
import json
import math
import operator
import os
import re
import shutil
import statistics
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROOF = HERE.parent
ROOT = PROOF.parents[1]
sys.path.insert(0, str(PROOF))
sys.path.insert(0, str(PROOF / "graphics_spike"))
import bounded  # noqa: E402
import spec_rule  # noqa: E402
import swift_build  # noqa: E402

WORK = PROOF / "work/filter_spike"
BUILD = WORK / "build"
STALL = WORK / "stall"
CRATE = HERE / "target/release/filter_spike"
BASELINE = HERE / "Baseline.metal"

SMALL, LARGE = (960, 540), (3840, 2160)
FRAME, SEED = 12, 4242
# K1's bound on every channel of every pixel: two steps of a 10-bit picture.
CLOSE = 2 / 1023
FRAMES, WARMUP, RUNS = 200, 5, 3
# The owner's lines (2026-12-31), milliseconds at 3840x2160: one filter, four on a clip.
LINE_ONE, LINE_FOUR = 2.00, 8.00
# WGSL's cost over the twin that reads as none.
COST_NONE = 0.10

THIRTEEN = ["posterize", "threshold", "solarize", "emboss", "edges", "glow", "directional_blur",
            "fisheye", "mirror", "chromatic_aberration", "grain", "scanlines", "vhs"]
FOURTEEN = THIRTEEN + ["blur"]
FILTERS = FOURTEEN + ["copy"]
CONVERTED = ["tint_wave", "ripple", "halftone"]
TIMED, SEEDED = ("grain", "scanlines", "vhs"), ("grain", "vhs")
MOVES = ("fisheye", "mirror")
ROUTES = ("regions_first", "filter_first", "both")
STACKS = {"point4": ["posterize", "solarize", "scanlines", "grain"],
          "mixed4": ["fisheye", "chromatic_aberration", "grain", "vhs"],
          "heavy4": ["blur", "glow", "directional_blur", "emboss"]}
FAMILIES = ("W", "R", "G", "K1", "N1", "D1", "D2", "H", "Q1")

# Z0: what must not be running when the stall starts.
BUSY_COMMANDS = ("Runner.Worker", "tools/proof/", "tools/demo-video/", "MacOS/Frame Job")
BUSY_NAMES = ("xcodebuild", "cargo", "rustc", "swift-frontend", "swift-build", "make", "cmake")

MUTANTS = ["loop-unchecked", "reads-uncounted", "binding-allowed", "reserved-allowed",
           "time-clock", "speed-line-off", "leak-ignored"]
MUTANT = None
EXPECTED = {
    "loop-unchecked": {"R:loop_forever", "R:while_setting", "R:counter_pointer"},
    "reads-uncounted": {"R:too_many_reads"},
    "binding-allowed": {"R:own_binding"},
    "reserved-allowed": {"R:own_texture_read"},
    "time-clock": {"D1:grain", "D1:vhs"},
    "speed-line-off": {"S2"},
    "leak-ignored": {"S4"},
}
# Its roll repeats, so two clocks can land on one picture: printed, never judged.
UNJUDGED = {"time-clock": ["D1:scanlines"]}


# ---- the deciders (WF-1) ----------------------------------------------------------------------

def decide_language(accepted, close):
    """`accepted`, `close`: filter → whether W and K1 hold."""
    short = [name for name in FOURTEEN if not (accepted.get(name) and close.get(name))]
    return "wgsl-short:" + ",".join(short) if short else "wgsl-enough"


def decide_speed(ones, fours):
    """`ones`: filter → WGSL milliseconds at its defaults; `fours`: stack → milliseconds."""
    over = ([name for name in FOURTEEN if ones[name] > LINE_ONE]
            + [name for name in STACKS if fours[name] > LINE_FOUR])
    if MUTANT == "speed-line-off":
        over = []
    return "over-the-line:" + ",".join(over) if over else "fits"


def decide_cost(pairs, noise):
    """`pairs`: filter → (WGSL, twin) milliseconds; `noise`: C0's."""
    if all(abs(wgsl - twin) <= noise for wgsl, twin in pairs.values()):
        return "none"
    median = statistics.median((wgsl - twin) / twin for wgsl, twin in pairs.values())
    return "none" if median <= COST_NONE else f"{median:.2f}"


def decide_safety(refused):
    """`refused`: case → whether it was refused as expected."""
    leaks = [name for name, held in refused.items() if not held]
    if MUTANT == "leak-ignored":
        leaks = []
    return "leaks:" + ",".join(leaks) if leaks else "holds"


def decide_hidden(counts):
    """`counts`: filter → route → pixels that depend on what the region covers."""
    rows = [f"H:{name}" for name, by in counts.items()
            if by["regions_first"] or by["both"] or (name in MOVES and not by["filter_first"])]
    return "open:" + ",".join(rows) if rows else "regions-first"


def decide_picture(rows):
    """`rows`: N1, every D1 and every D2 → whether it holds."""
    bad = [name for name, held in rows.items() if not held]
    return "differs:" + ",".join(bad) if bad else "bench-agrees"


def busy(found, own):
    """Z0: `found` is (pattern, pid, command) for every match, `own` this process and its
    parents; answers what blocks the stall."""
    return [f"{pattern}: pid {pid} {command}" for pattern, pid, command in found if pid not in own]


def spent(folder):
    """The refusal of a second stall, or None while the one run is unspent."""
    marker = Path(folder) / "attempt.json"
    return f"the one stall run is spent: {marker}" if marker.exists() else None


# ---- children ---------------------------------------------------------------------------------

def child(argv, seconds, env=None):
    return bounded.run([str(a) for a in argv], seconds, env=bounded.child_env(env))


def text_of(argv):
    ran = child(argv, 30)
    return ran["stdout"].strip() if ran["rc"] == 0 else ""


def power():
    """(open, powermode, source) — read only, `pmset -g` and `pmset -g batt`, never a setting."""
    mode = re.search(r"^\s*(?:low)?powermode\s+(\d+)", text_of(["pmset", "-g"]), re.M)
    source = re.search(r"Now drawing from '([^']+)'", text_of(["pmset", "-g", "batt"]))
    mode = mode.group(1) if mode else "absent"
    source = source.group(1) if source else "unknown"
    return mode not in ("absent", "1") and source == "AC Power", mode, source


def host():
    _, mode, source = power()
    cores = re.search(r'"gpu-core-count"\s*=\s*(\d+)',
                      text_of(["ioreg", "-rc", "AGXAccelerator", "-d", "1"]))
    memory = text_of(["sysctl", "-n", "hw.memsize"])
    return {"model": text_of(["sysctl", "-n", "hw.model"]),
            "cpu": text_of(["sysctl", "-n", "machdep.cpu.brand_string"]),
            "gpu": None, "gpu_cores": int(cores.group(1)) if cores else None,
            "memory_gb": round(int(memory) / 2**30) if memory.isdigit() else None,
            "macos": f"{text_of(['sw_vers', '-productVersion'])} "
                     f"({text_of(['sw_vers', '-buildVersion'])})",
            "powermode": mode, "power_source": source,
            "date": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}


def head():
    commit = text_of(["git", "-C", ROOT, "rev-parse", "HEAD"])
    return commit + ("+changes" if text_of(["git", "-C", ROOT, "status", "--porcelain"]) else "")


# ---- one run ----------------------------------------------------------------------------------

class Trial:
    def __init__(self, tag, only=None, work=WORK):
        self.tag = tag
        self.folder = work / tag
        if tag != "stall":
            shutil.rmtree(self.folder, ignore_errors=True)
        for name in ("metal", "raw", "pictures"):
            (self.folder / name).mkdir(parents=True, exist_ok=True)
        self.only = only
        self.rows = []
        self.figures = {}
        self.accepted = {}
        self.bench = None
        self.broken = []
        self.host = host()
        self.naga = None

    # ---- rows

    def row(self, name, verdict, detail):
        self.rows.append({"row": name, "verdict": verdict, "detail": detail})
        print(f"{name:<24} {verdict:<6} {detail}", flush=True)

    def score(self, name, held, detail):
        self.row(name, "PASS" if held else "FAIL", detail)
        return held

    def wants(self, family, name=None):
        if self.only is None:
            return True
        return family in self.only or (name is not None and f"{family}:{name}" in self.only)

    def wanted(self, family, names):
        return [name for name in names if self.wants(family, name)]

    def held(self, family):
        """name → whether its row passed, for one family."""
        return {r["row"].split(":", 1)[-1]: r["verdict"] == "PASS" for r in self.rows
                if r["row"].split(":")[0] == family}

    # ---- builds

    def build(self, bench=True):
        ran = bounded.run(["cargo", "build", "--release", "--locked"], 600, cwd=HERE,
                          env=bounded.child_env())
        if ran["rc"] != 0 or ran["expired"]:
            self.score("B0", False, f"the crate did not build: {ran['stderr'][-600:]}")
            return False
        self.score("B0", True, f"the crate, {CRATE.relative_to(ROOT)}")
        if not bench:
            return True
        BUILD.mkdir(parents=True, exist_ok=True)
        entry = BUILD / "main.swift"
        source = (HERE / "bench.swift").read_bytes()
        if not entry.exists() or entry.read_bytes() != source:
            entry.write_bytes(source)
        try:
            built = swift_build.build(sources=[entry], output=BUILD / "filter_bench", optimize=True,
                                      timeout=600)
        except swift_build.SwiftBuildFailed as error:
            self.score("B1", False, "the bench did not build: " + " | ".join(error.diagnostics[:6]))
            return False
        self.bench = built.binary
        answer, why = self.draw(mode="time", stack=[], frames=10, warmup=1, runs=1)
        if answer is None:
            self.score("B1", False, f"the bench built but does not time a frame: {why}")
            return False
        self.host["gpu"] = answer["device"]
        return self.score("B1", True, f"the bench, {built.binary.relative_to(ROOT)}, on "
                          f"{answer['device']}")

    # ---- the crate and the bench

    def translate(self, path, env=None):
        """(answer, error) of the crate over one file, its Metal in this run's folder."""
        ran = child([CRATE, "translate", path, "--out", self.folder / "metal"], 60, env)
        if ran["rc"] != 0 or ran["expired"]:
            return None, ("ran past 60 s" if ran["expired"] else ran["stderr"].strip()[-400:]
                          or f"exited {ran['rc']}")
        answer = json.loads(ran["stdout"])
        self.naga = answer.get("naga", self.naga)
        return answer, None

    def draw(self, wall=90, **keys):
        """(answer, error) of the bench over one job."""
        width, height = keys.pop("size", SMALL)
        job = {"mode": "render", "width": width, "height": height, "clip_size": [width, height],
               "picture": "detail", "route": "none", "stack": [], "frame": FRAME, "seed": SEED,
               "frames": 1, "warmup": WARMUP, "runs": 1, "mutant": None,
               "out": str(self.folder / "raw"), "host": str(BASELINE), **keys}
        path = self.folder / "job.json"
        path.write_text(json.dumps(job, indent=1, sort_keys=True))
        ran = child([self.bench, path], wall)
        why = None
        try:
            answer = json.loads(ran["stdout"].splitlines()[-1])
        except (IndexError, ValueError):
            answer, why = None, ran["stderr"].strip()[-400:] or f"exited {ran['rc']}, no answer"
        if ran["expired"]:
            answer, why = None, f"ran past {wall} s and was killed"
        if answer is not None and not answer["ok"]:
            answer, why = None, answer.get("error", "no reason given")
        if answer is None:
            self.broken.append(why)
        return answer, why

    def raw(self, **keys):
        """(the drawn texture's bytes, the answer, error); the file is read and removed."""
        answer, why = self.draw(**keys)
        if answer is None:
            return None, None, why
        path = Path(answer["raw"])
        data = path.read_bytes()
        path.unlink()
        return data, answer, None

    def wgsl(self, name, settings="default"):
        """One filter of a stack, as the crate answered it: the names are naga's own."""
        answer = self.accepted[name]
        return {"msl": answer["msl"], "vertex": answer["vertex"],
                "passes": [{"entry": p["entry"], "scale": p["scale"]} for p in answer["passes"]],
                "settings": [s[settings] for s in answer["settings"]]}

    def twin(self, name, settings="default"):
        stack = self.wgsl(name, settings)
        passes = [{"entry": f"base_{name}_{n}", "scale": p["scale"]}
                  for n, p in enumerate(stack["passes"])]
        return {**stack, "msl": str(BASELINE), "vertex": "base_vertex", "passes": passes}

    # ---- the check rows

    def accept(self, families=True):
        """W and G's first half: every filter accepted; B2: every one's Metal compiles."""
        for folder, names in (("filters", FILTERS), ("converted", CONVERTED)):
            for name in names:
                answer, why = self.translate(HERE / folder / f"{name}.fjfilter")
                if answer is None:
                    self.broken.append(why)
                elif answer["ok"]:
                    self.accepted[name] = answer
                else:
                    why = answer["refusal"]
                if folder == "filters" and families and self.wants("W", name):
                    self.score(f"W:{name}", name in self.accepted, why or "; ".join(
                        f"{p['fn']} at {p['scale']:g}: {p['reads']} reads, {p['steps']} steps"
                        for p in answer["passes"]))
        bad = []
        for name in self.accepted:
            for kind in (self.wgsl, self.twin):
                if kind == self.twin and name in CONVERTED:
                    continue
                answer, why = self.draw(mode="compile", stack=[kind(name)])
                if answer is None:
                    bad.append(f"{kind.__name__} {name}: {why}")
        return self.score("B2", not bad, "; ".join(bad) or
                          f"{len(self.accepted)} filters' Metal and Baseline.metal compile")

    def refuse(self, env=None):
        expected = json.loads((HERE / "refused/expect.json").read_text())
        for name in self.wanted("R", expected):
            want = expected[name]
            metal = self.folder / "metal" / f"{name}.metal"
            answer, why = self.translate(HERE / "refused" / f"{name}.fjfilter", env)
            if answer is None:
                self.score(f"R:{name}", False, f"no answer: {why}")
                if env is None:
                    self.broken.append(why)
                continue
            said = answer.get("refusal", "")
            prefix = want["stage"] in ("parse", "validate")
            held = (answer["ok"] is False and answer["stage"] == want["stage"] and not metal.exists()
                    and (said.startswith(want["refusal"]) if prefix else said == want["refusal"]))
            self.score(f"R:{name}", held, f"{answer['stage']}: {said}" if not answer["ok"]
                       else "accepted, and its Metal was written")

    def conversions(self):
        for name in self.wanted("G", CONVERTED):
            if name not in self.accepted:
                self.score(f"G:{name}", False, "not accepted")
                continue
            before, _, why = self.raw()
            after, answer, other = self.raw(stack=[self.wgsl(name)], name=name, png=True)
            if before is None or after is None:
                self.score(f"G:{name}", False, why or other)
                continue
            self.keep(answer, name)
            self.score(f"G:{name}", before != after,
                       f"{differing(before, after)} of {len(before) // 8} pixels changed")

    def keep(self, answer, name):
        shutil.move(answer["png"], self.folder / "pictures" / f"{name}.png")

    def twins(self):
        worst = {}
        for name in self.wanted("K1", FILTERS):
            ours, answer, why = (self.raw(stack=[self.wgsl(name)], name=name, png=True)
                                 if name in self.accepted else (None, None, "not accepted"))
            if ours is None:
                self.score(f"K1:{name}", False, why)
                continue
            self.keep(answer, name)
            theirs, _, why = self.raw(stack=[self.twin(name)])
            if theirs is None:
                self.score(f"K1:{name}", False, why)
                continue
            a, b = halves(ours), halves(theirs)
            finite = all(map(math.isfinite, a)) and all(map(math.isfinite, b))
            gap = max(map(abs, map(operator.sub, a, b))) if finite else math.inf
            worst[name] = {"largest": gap, "same_bytes": ours == theirs}
            self.score(f"K1:{name}", gap <= CLOSE, f"largest difference {gap * 1023:.3f}/1023"
                       + (", byte for byte" if ours == theirs else ""))
        self.figures["K1"] = worst

    def wide(self):
        if not self.wants("N1"):
            return
        bad = []
        source, _, why = self.raw(picture="wide")
        for name in self.accepted:
            if name in CONVERTED or source is None:
                continue
            drawn, _, why = self.raw(picture="wide", stack=[self.wgsl(name)])
            if drawn is None:
                bad.append(f"{name}: {why}")
            elif not all(map(math.isfinite, halves(drawn))):
                bad.append(f"{name}: a value that is not finite")
            elif name == "copy" and drawn != source:
                bad.append(f"copy: {differing(source, drawn)} pixels differ from its input")
        if source is None:
            bad.append(f"the picture itself: {why}")
        low, high = (min(halves(source)), max(halves(source))) if source else (0, 0)
        self.score("N1", not bad, "; ".join(bad) or
                   f"a picture of {low:.2f} to {high:.2f}: copy is its input byte for byte, "
                   "and every filter's output is finite")

    def processes(self, mutant=None):
        """D1: two processes, one after the other, one SHA-256."""
        for name in self.wanted("D1", FILTERS):
            if name not in self.accepted:
                self.score(f"D1:{name}", False, "not accepted")
                continue
            job = {"stack": [self.wgsl(name)], "mutant": mutant}
            (_, one, why), (_, two, other) = self.raw(**job), self.raw(**job)
            if one is None or two is None:
                self.score(f"D1:{name}", False, why or other)
                continue
            self.score(f"D1:{name}", one["sha256"] == two["sha256"],
                       f"{one['sha256'][:16]} and {two['sha256'][:16]}")

    def history(self):
        """D2: a frame is a function of its number and seed, never of the frames before it."""
        for name in self.wanted("D2", FILTERS):
            if name not in self.accepted:
                self.score(f"D2:{name}", False, "not accepted")
                continue
            stack = [self.wgsl(name)]
            jobs = {"alone": {}, "after": {"frames": FRAME + 1}}
            if name in TIMED:
                jobs["next"] = {"frame": FRAME + 1}
            if name in SEEDED:
                jobs["seed"] = {"seed": SEED + 1}
            drawn = {key: self.raw(stack=stack, **job) for key, job in jobs.items()}
            failed = [why for data, _, why in drawn.values() if data is None]
            if failed:
                self.score(f"D2:{name}", False, failed[0])
                continue
            sha = {key: answer["sha256"] for key, (_, answer, _) in drawn.items()}
            told = [(sha["after"] == sha["alone"], "frame 12 after 0-11 is frame 12 alone")]
            if "next" in sha:
                told.append((sha["next"] != sha["alone"], "frame 13 differs"))
            if "seed" in sha:
                told.append((sha["seed"] != sha["alone"], "another seed differs"))
            self.score(f"D2:{name}", all(ok for ok, _ in told),
                       "; ".join(text if ok else f"NOT: {text}" for ok, text in told))

    def hidden(self):
        counts = {}
        for name in self.wanted("H", FILTERS):
            by, why = {}, None
            for route in ROUTES if name in self.accepted else ():
                stack = [self.wgsl(name)]
                a, _, first = self.raw(stack=stack, route=route, picture="region_a")
                b, _, second = self.raw(stack=stack, route=route, picture="region_b")
                if a is None or b is None:
                    why = first or second
                    break
                by[route] = differing(a, b)
            if len(by) != len(ROUTES):
                self.score(f"H:{name}", False, why or "not accepted")
                continue
            counts[name] = by
            self.row(f"H:{name}", "RECORD", "pixels that show what is hidden: "
                     + ", ".join(f"{route} {count}" for route, count in by.items()))
        self.figures["H"] = counts

    def halved(self):
        out = {}
        width, height = SMALL
        for name in self.wanted("Q1", FILTERS):
            if name not in self.accepted:
                self.score(f"Q1:{name}", False, "not accepted")
                continue
            stack = [self.wgsl(name)]
            full, _, why = self.raw(stack=stack)
            half, _, other = self.raw(stack=stack, size=(width // 2, height // 2),
                                      clip_size=[width, height])
            if full is None or half is None:
                self.score(f"Q1:{name}", False, why or other)
                continue
            mean, largest = against_boxes(halves(full), halves(half), width, height)
            out[name] = {"mean": mean, "largest": largest}
            self.row(f"Q1:{name}", "RECORD", f"half size against full: mean {mean:.4f}, "
                     f"largest {largest:.3f}")
        self.figures["Q1"] = out

    # ---- the timings

    def measure(self):
        def series(size, stack, **keys):
            return {"mode": "time", "size": size, "stack": stack, "frames": FRAMES,
                    "warmup": WARMUP, "runs": 1, "wall": 60, **keys}
        plan = {"C0a": series(LARGE, [self.wgsl("copy")])}
        for settings in ("default", "max"):
            for name in FOURTEEN:
                plan[f"{name} {settings} wgsl"] = series(LARGE, [self.wgsl(name, settings)])
                plan[f"{name} {settings} twin"] = series(LARGE, [self.twin(name, settings)])
        for stack, names in STACKS.items():
            plan[stack] = series(LARGE, [self.wgsl(name) for name in names])
        for route in ("regions_first", "both"):
            plan[f"fisheye {route}"] = series(LARGE, [self.wgsl("fisheye")], route=route)
        for name in FILTERS:
            plan[f"{name} small"] = series(SMALL, [self.wgsl(name)])
        plan["C0b"] = series(LARGE, [self.wgsl("copy")])

        medians, spread = {key: [] for key in plan}, {}
        for run in range(RUNS):
            for key, job in plan.items():
                answer, why = self.draw(**job)
                if answer is None:
                    self.row("T", "FAIL", f"{key}, run {run + 1}: {why}")
                    return None
                gpu = answer["gpu_ms"]
                medians[key].append(gpu["median"])
                low, high = spread.get(key, (gpu["min"], gpu["max"]))
                spread[key] = (min(low, gpu["min"]), max(high, gpu["max"]))
            print(f"-- run {run + 1} of {RUNS}: {len(plan)} series timed", flush=True)
        self.figures["series"] = {
            key: {"ms": statistics.median(runs), "runs": runs, "frames": spread[key]}
            for key, runs in medians.items()}
        return {key: statistics.median(runs) for key, runs in medians.items()}

    def timing_rows(self):
        """C0, P0, P1, P4, X1, A1 and T1; answers (speed, wgsl_cost), or None when one failed."""
        ms = self.measure()
        if ms is None:
            return None
        runs = {key: value["runs"] for key, value in self.figures["series"].items()}

        def shown(key):
            return f"{ms[key]:.3f} ms ({min(runs[key]):.3f}-{max(runs[key]):.3f})"
        noise = abs(ms["C0a"] - ms["C0b"])
        self.figures["C0"] = noise
        self.row("C0", "RECORD", f"copy twice: {shown('C0a')} and {shown('C0b')}: noise floor "
                 f"{noise:.3f} ms")
        self.row("P0", "RECORD", f"copy, one pass's floor: {shown('C0a')}")
        for name in FOURTEEN:
            told = []
            for settings, label in (("default", "defaults"), ("max", "every setting's maximum")):
                ours, twin = f"{name} {settings} wgsl", f"{name} {settings} twin"
                told.append(f"{label}: WGSL {shown(ours)}, twin {shown(twin)}")
            line = "over the line" if ms[f"{name} default wgsl"] > LINE_ONE else "within the line"
            self.row(f"P1:{name}", "RECORD", f"{'; '.join(told)}; {line} of {LINE_ONE:.2f} ms")
        for stack, names in STACKS.items():
            line = "over the line" if ms[stack] > LINE_FOUR else "within the line"
            self.row(f"P4:{stack}", "RECORD", f"{', '.join(names)}: {shown(stack)}; {line} of "
                     f"{LINE_FOUR:.2f} ms")
        alone = ms["fisheye default wgsl"]
        extra = {route: ms[f"fisheye {route}"] - alone for route in ("regions_first", "both")}
        self.figures["X1"] = extra
        self.row("X1", "RECORD", f"fisheye {alone:.3f} ms; the region pass before it "
                 f"+{extra['regions_first']:.3f} ms, before and after +{extra['both']:.3f} ms")
        self.figures["A1"] = {}
        for name in FILTERS:
            large = ms["C0a"] if name == "copy" else ms[f"{name} default wgsl"]
            ratio = 16 * ms[f"{name} small"] / large
            self.figures["A1"][name] = ratio
            self.row(f"A1:{name}", "RECORD", f"16 x its 960x540 figure ({shown(f'{name} small')}) "
                     f"is {ratio:.2f} of its 4K figure")
        if not self.translations():
            return None
        ones = {name: ms[f"{name} default wgsl"] for name in FOURTEEN}
        pairs = {name: (ones[name], ms[f"{name} default twin"]) for name in FOURTEEN}
        self.figures["cost"] = {name: (wgsl - twin) / twin for name, (wgsl, twin) in pairs.items()}
        return decide_speed(ones, {stack: ms[stack] for stack in STACKS}), decide_cost(pairs, noise)

    def translations(self):
        """T1: what a filter costs before its first frame. Metal keeps what it compiled between
        processes, so each run compiles a copy whose texture reads name a level of detail no
        earlier run named (far below one, on a texture with one level): the first time is cold."""
        out, whole = {}, True
        level = f"level(0.0000{datetime.datetime.now():%H%M%S%f})"
        for name in FILTERS:
            told = []
            for _ in range(2):
                answer, why = self.translate(HERE / "filters" / f"{name}.fjfilter")
                if answer is None:
                    break
                told.append(answer["ms"])
            fresh = self.folder / "metal" / f"{name}.fresh.metal"
            text = Path(self.accepted[name]["msl"]).read_text()
            fresh.write_text(text.replace("level(0.0)", level))
            compiled, other = self.draw(mode="compile", stack=[{**self.wgsl(name), "msl": str(fresh)}])
            if len(told) < 2 or compiled is None:
                self.row(f"T1:{name}", "FAIL", why or other)
                self.broken.append(why or other)
                whole = False
                continue
            check = [sum(t[key] for key in ("parse", "validate", "limits")) for t in told]
            first, second = compiled["compile_ms"]
            out[name] = {"check": check, "translate": [t["msl"] for t in told],
                         "library": [first["library"], second["library"]],
                         "pipelines": [first["pipelines"], second["pipelines"]]}
            self.row(f"T1:{name}", "RECORD", "first, second time: " + ", ".join(
                f"{key} {a:.2f}, {b:.2f} ms" for key, (a, b) in out[name].items()))
        self.figures["T1"] = out
        return whole

    # ---- the end

    def verdict(self, timed=None):
        def word(family, wanted, decide):
            rows = self.held(family)
            return decide(rows) if set(rows) == set(wanted) else "unmeasured"
        cases = json.loads((HERE / "refused/expect.json").read_text())
        close = self.held("K1")
        language = word("W", FILTERS, lambda rows: decide_language(rows, close)
                        if set(close) == set(FILTERS) else "unmeasured")
        counts = self.figures.get("H", {})
        crashed = [r["row"] for r in self.rows if r["row"][:2] == "H:" and r["verdict"] == "FAIL"]
        if set(counts) == set(FILTERS):
            hidden = decide_hidden(counts)
        else:
            hidden = "open:" + ",".join(crashed) if crashed else "unmeasured"
        picture = {r["row"]: r["verdict"] == "PASS" for r in self.rows
                   if r["row"].split(":")[0] in ("N1", "D1", "D2")}
        agrees = (decide_picture(picture) if len(picture) == 1 + 2 * len(FILTERS)
                  else "unmeasured")
        speed, cost = timed or ("unmeasured", "unmeasured")
        return (f"VERDICT language={language} speed={speed} wgsl_cost={cost} "
                f"safety={word('R', cases, decide_safety)} hidden_region={hidden} "
                f"one_picture={agrees} in_app=unmeasured assistant=unmeasured")

    def write(self, verdict, **more):
        authors = {}
        for name, answer in self.accepted.items():
            authors.setdefault(answer["author"], []).append(name)
        (self.folder / "results.json").write_text(json.dumps({
            **spec_rule.pin("filter_spike"), "head": head(), "host": self.host, "naga": self.naga,
            "authors": authors, "rows": self.rows, "figures": self.figures, "verdict": verdict,
            **more}, indent=1) + "\n")
        h = self.host
        lines = [f"# The written-filter trial (#903): `{self.tag}`", "",
                 f"{h['model']}, {h['cpu']}, {h['gpu']} with {h['gpu_cores']} graphics cores, "
                 f"{h['memory_gb']} GB, macOS {h['macos']}, powermode {h['powermode']}, "
                 f"{h['power_source']}, {h['date']}; naga {self.naga}. Every filter, twin and "
                 "conversion was written by the agent that built the trial.", "",
                 f"`{verdict}`", "", "| Row | | |", "|---|---|---|"]
        lines += [f"| {r['row']} | {r['verdict']} | {r['detail'].replace('|', '/')} |"
                  for r in self.rows]
        (self.folder / "summary.md").write_text("\n".join(lines) + "\n")
        shutil.rmtree(self.folder / "raw", ignore_errors=True)


def halves(data):
    return struct.unpack(f"<{len(data) // 2}e", data)


def differing(one, two):
    """The pixels (four 16-bit floats) whose bytes differ."""
    return sum(map(operator.ne, memoryview(one).cast("Q"), memoryview(two).cast("Q")))


def against_boxes(full, half, width, height):
    """(mean, largest) |half − the full-size picture averaged 2×2| over red, green and blue."""
    total, largest, line = 0.0, 0.0, width * 4
    for y in range(height // 2):
        top, below = full[2 * y * line:(2 * y + 1) * line], full[(2 * y + 1) * line:(2 * y + 2) * line]
        small = half[y * line // 2:(y + 1) * line // 2]
        for c in range(3):
            for a, b, d, e, drawn in zip(top[c::8], top[c + 4::8], below[c::8], below[c + 4::8],
                                         small[c::4]):
                gap = abs((a + b + d + e) / 4 - drawn)
                total += gap
                largest = max(largest, gap)
    return total / (width * height // 4 * 3), largest


# ---- the modes --------------------------------------------------------------------------------

def run_rows(measuring, only):
    trial = Trial("measure" if measuring else "check", only)
    gate = None
    if measuring:
        gate, mode, source = power()
        trial.row("H0", "PASS" if gate else "SKIP", f"powermode {mode}; drawing from {source}"
                  + ("" if gate else ": the host gate is shut, so no timing is taken"))
    timed, sound = None, trial.build() and trial.accept()
    if sound:
        trial.refuse()
        trial.conversions()
        trial.twins()
        trial.wide()
        trial.processes()
        trial.history()
        trial.hidden()
        trial.halved()
        if gate:
            timed = trial.timing_rows()
            sound = timed is not None
        elif measuring:
            for name in ("C0", "P0", "P1", "P4", "X1", "A1", "T1"):
                trial.row(name, "SKIP", "the host gate is shut (H0)")
    verdict = trial.verdict(timed)
    trial.write(verdict)
    print(verdict)
    failed = [r["row"] for r in trial.rows if r["verdict"] == "FAIL"]
    if failed:
        print(f"rows not held: {', '.join(failed)}")
    for why in trial.broken:
        print(f"a child failed: {why}")
    print(f"filter_spike: {(trial.folder / 'summary.md').relative_to(ROOT)}")
    if not sound or trial.broken:
        return 1
    return 2 if measuring and not gate else 0


def parents():
    """This process and every parent of it."""
    pid, own = os.getpid(), set()
    while pid > 0 and pid not in own:
        own.add(pid)
        above = text_of(["ps", "-o", "ppid=", "-p", pid])
        pid = int(above) if above.isdigit() else 0
    return own


def running():
    found = []
    for flags, patterns in ((["-f", "-l"], BUSY_COMMANDS), (["-x", "-l"], BUSY_NAMES)):
        for pattern in patterns:
            for line in text_of(["pgrep", *flags, pattern]).splitlines():
                pid, _, command = line.partition(" ")
                found.append((pattern, int(pid), command[:160]))
    return found


def shut():
    """Z0: whether something else is running, said by name."""
    blocked = busy(running(), parents())
    if blocked:
        print("Z0 SHUT: something else is running, so nothing was stalled")
        for line in blocked:
            print(f"  {line}")
    return bool(blocked)


def run_stall():
    gone = spent(STALL)
    if gone:
        print(gone)
        return 2
    # Asked before anything is written, and again just before the one buffer.
    if shut():
        return 2
    trial = Trial("stall")
    if not trial.build():
        return 1
    copy, _ = trial.translate(HERE / "filters/copy.fjfilter")
    loop, why = trial.translate(HERE / "refused/loop_forever.fjfilter",
                                {"FILTER_SPIKE_MUTANT": "loop-unchecked"})
    if not (copy and copy["ok"] and loop and loop["ok"]):
        print(f"the crate did not translate the two filters: {why}")
        return 1
    trial.accepted = {"copy": copy, "loop_forever": loop}
    if shut():
        return 2
    trial.row("Z0", "PASS", "the publish runner is idle and no other build or proof runs")
    (STALL / "attempt.json").write_text(json.dumps({
        "started": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "why": "the owner allowed ONE stall run (2026-12-31, spec §11 WF-1); this file spends it "
               "and is never deleted by an agent"}, indent=1) + "\n")
    stalled, why = trial.draw(wall=45, mode="stall", size=(64, 64), stack=[trial.wgsl("loop_forever")])
    if stalled is None:
        stalled = {"status": "no answer", "seconds": 45.0, "error": why, "timed_out": True}
    trial.broken.clear()
    trial.row("Z1", "RECORD", f"{stalled['status']} after {stalled['seconds']:.2f} s"
              + (", still running at 30 s" if stalled["timed_out"] else "") + f": {stalled['error']}")
    before, _, one = trial.raw(size=(64, 64))
    after, _, two = trial.raw(size=(64, 64), stack=[trial.wgsl("copy")])
    recovered = before is not None and before == after
    trial.row("Z2", "RECORD", "a new process draws copy as its input, byte for byte" if recovered
              else f"copy did not draw afterwards: {one or two or 'its bytes differ'}")
    line = (f"STALL status={stalled['status'].replace(' ', '-')} seconds={stalled['seconds']:.2f} "
            f"error={json.dumps(stalled['error'])} recovered={'yes' if recovered else 'no'}")
    trial.figures["stall"] = {**stalled, "recovered": recovered}
    trial.write(line)
    print(line)
    return 0


# ---- the selftest and the mutants -------------------------------------------------------------

def selftest_rows():
    """S1–S6: each decider over synthetic figures → the checks that failed."""
    every = {name: True for name in FOURTEEN}
    ones, fours = {name: 0.5 for name in FOURTEEN}, {name: 4.0 for name in STACKS}
    pairs = {name: (1.05, 1.0) for name in FOURTEEN}
    clean = {name: {"regions_first": 0, "filter_first": 40 if name in MOVES else 0, "both": 0}
             for name in FILTERS}
    agrees = {"N1": True, "D1:copy": True, "D2:grain": True}

    def s6():
        found = [("tools/proof/", 10, "python3 tools/proof/filter_spike/filter_spike.py --stall"),
                 ("tools/proof/", 9, "zsh -c python3 tools/proof/filter_spike/filter_spike.py")]
        other = [("Runner.Worker", 77, "/actions/bin/Runner.Worker spawnclient")]
        folder = WORK / "selftest"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        fresh = spent(folder)
        (folder / "attempt.json").write_text("{}\n")
        return [(busy(found, {10, 9, 1}), []),
                (busy(found + other, {10, 9, 1}),
                 ["Runner.Worker: pid 77 /actions/bin/Runner.Worker spawnclient"]),
                (len(busy(found, {10, 1})), 1), (busy([], {1}), []), (fresh, None),
                (spent(folder), f"the one stall run is spent: {folder / 'attempt.json'}")]

    rows = {
        "S1": [(decide_language(every, every), "wgsl-enough"),
               (decide_language({**every, "vhs": False}, every), "wgsl-short:vhs"),
               (decide_language(every, {**every, "blur": False, "glow": False}),
                "wgsl-short:glow,blur")],
        "S2": [(decide_speed(ones, fours), "fits"),
               (decide_speed({**ones, "blur": 2.0}, {**fours, "heavy4": 8.0}), "fits"),
               (decide_speed({**ones, "blur": 2.01}, fours), "over-the-line:blur"),
               (decide_speed({**ones, "glow": 3.0}, {**fours, "heavy4": 8.01}),
                "over-the-line:glow,heavy4")],
        "S3": [(decide_cost(pairs, 0.0), "none"),
               (decide_cost({name: (1.25, 1.0) for name in FOURTEEN}, 0.1), "0.25"),
               (decide_cost({name: (1.25, 1.0) for name in FOURTEEN}, 0.3), "none"),
               (decide_cost({**pairs, "blur": (3.0, 1.0)}, 0.0), "none")],
        "S4": [(decide_safety({"a": True, "b": True}), "holds"),
               (decide_safety({"a": True, "b": False, "c": False}), "leaks:b,c")],
        "S5": [(decide_hidden(clean), "regions-first"),
               (decide_hidden({**clean, "mirror": {**clean["mirror"], "filter_first": 0}}),
                "open:H:mirror"),
               (decide_hidden({**clean, "blur": {**clean["blur"], "both": 1}}), "open:H:blur"),
               (decide_hidden({**clean, "blur": {**clean["blur"], "filter_first": 9}}),
                "regions-first"),
               (decide_picture(agrees), "bench-agrees"),
               (decide_picture({**agrees, "D2:grain": False}), "differs:D2:grain")],
        "S6": s6(),
    }
    return {name: [f"{got!r}, not {want!r}" for got, want in checks if got != want]
            for name, checks in rows.items()}


def run_selftest():
    failed = set()
    for name, bad in selftest_rows().items():
        print(f"{name:<24} {'FAIL' if bad else 'PASS'}   {'; '.join(bad)}".rstrip())
        failed |= {name} if bad else set()
    return failed


def run_mutant(name):
    """Runs only the family EXPECTED names; killed iff exactly its rows fail."""
    global MUTANT
    if name in ("speed-line-off", "leak-ignored"):
        MUTANT = name
        failed = run_selftest()
    else:
        trial = Trial(f"mutant-{name}")
        if name == "time-clock":
            if not (trial.build() and trial.accept(families=False)):
                return 1
            trial.processes(mutant=name)
        else:
            if not trial.build(bench=False):
                return 1
            trial.refuse({"FILTER_SPIKE_MUTANT": name})
        failed = {r["row"] for r in trial.rows if r["verdict"] == "FAIL"}
        trial.write(f"mutant {name}: failed {', '.join(sorted(failed)) or 'nothing'}")
    judged = failed - set(UNJUDGED.get(name, ()))
    if judged == EXPECTED[name]:
        print(f"mutant {name}: killed by {', '.join(sorted(judged))}")
        return 0
    print(f"mutant {name}: SURVIVED: failed {sorted(judged)}, expected {sorted(EXPECTED[name])}")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--check", "--measure", "--stall", "--selftest"):
        mode.add_argument(flag, action="store_true")
    mode.add_argument("--mutant", choices=MUTANTS)
    parser.add_argument("--only", help="with --check: families or rows, such as K1,D1:grain")
    args = parser.parse_args()
    only = None
    if args.only:
        only = {name.strip() for name in args.only.split(",") if name.strip()}
        unknown = sorted(name for name in only if name.split(":")[0] not in FAMILIES)
        if not args.check or unknown:
            parser.error(f"no such rows: {', '.join(unknown)} (families: {', '.join(FAMILIES)})"
                         if args.check else "--only goes with --check")
    if args.mutant:
        return run_mutant(args.mutant)
    if args.selftest:
        return 1 if run_selftest() else 0
    if args.stall:
        return run_stall()
    return run_rows(args.measure, only)


if __name__ == "__main__":
    sys.exit(main())
