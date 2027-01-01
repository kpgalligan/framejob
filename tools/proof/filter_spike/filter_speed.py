#!/usr/bin/env python3
"""The written-filter trial's speed follow-up (#903), judged by spec §11 WF-4 (and WF-1 and WF-2,
whose lines, stacks, sample and quiet gate it takes). Three questions, one command each:

    python3 tools/proof/filter_spike/filter_speed.py --loops     # what naga's hidden loop counter costs
    python3 tools/proof/filter_spike/filter_speed.py --cheaper   # five cheaper blurs: time and picture
    python3 tools/proof/filter_spike/filter_speed.py --where     # where the in-app route's cost goes
    python3 tools/proof/filter_spike/filter_speed.py --check     # everything that is not a timing
    python3 tools/proof/filter_spike/filter_speed.py --selftest  # the deciders, synthetic
    python3 tools/proof/filter_spike/filter_speed.py --mutant NAME   # exit 0 iff killed

`--smoke` after a timing mode runs it once, short, whatever else is on the Mac: it shows that the
mode works and its figures are not measurements. Without it a timing mode wants the Mac to itself.

Exit 0 when the instruments worked, whatever a line says: a word of it is a result, never a
failure. 1 when an instrument failed; 2 when a timing mode found the quiet gate Q0 shut or had fewer
than two clean runs. Everything written is under `tools/proof/work/filter_speed/` (gitignored),
beside the copy of the app `filter_in_app.py` keeps. The rows, the files and what is not measured:
README.md here.
"""

import argparse
import collections
import json
import os
import shutil
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import filter_in_app as fia  # noqa: E402
import filter_spike as fs  # noqa: E402

import spec_rule  # noqa: E402

ROOT = fs.ROOT
WORK = fs.PROOF / "work/filter_speed"
ROUTE = HERE / "Route.metal"

LOOPED = ["glow", "directional_blur", "vhs", "blur"]
CHEAPER = {"blur": ["blur_paired", "blur_half", "blur_quarter"],
           "directional_blur": ["directional_blur_paired", "directional_blur_half"]}
CANDIDATES = [name for names in CHEAPER.values() for name in names]
STANDS_FOR = {name: present for present, names in CHEAPER.items() for name in names}
# heavy4 with its two blurs replaced: variant → (for blur, for directional_blur).
HEAVY = {"paired": ("blur_paired", "directional_blur_paired"),
         "half": ("blur_half", "directional_blur_half"),
         "quarter": ("blur_quarter", "directional_blur_half")}
AMOUNTS = [0, 0.125, 0.25, 0.5, 1]
ANGLE = 30                      # the second angle the directional ones are compared at
GAIN = 16                       # what a sheet multiplies the difference by
BARE = "@unbounded"             # the suffix of a filter translated without the counter

# The trial's thresholds (WF-4), not the owner's.
SHARE, REPRODUCED, LEFT = 0.25, 0.75, 0.05
CELLS = {"b00": (False, "private"), "b01": (False, "surface"),
         "b10": (True, "private"), "b11": (True, "surface")}
CLIPS = {"plain": (), "copy": ("copy",), "blur": ("blur",), "copy_b": ("copy",), "plain_b": ()}
PASSES = {"plain": 1, "copy": 4, "blur": 5, "copy_b": 4, "plain_b": 1}
SAMPLED_KEYS = ("passes", "passes_why", "wall_ms", "kernel_ms")
SMOKE_FRAMES, SMOKE_WARMUP, SMOKE_CLIP = 20, 2, 30

MUTANTS = ["counter-kept", "self-compared", "pace-ignored", "share-any", "floor-off", "line-off",
           "gain-any", "none-last", "sampling-any"]
MUTANT = None
EXPECTED = {
    "counter-kept": {"L0"},
    "self-compared": {f"D0:{name}" for name in CANDIDATES},
    "pace-ignored": {"B3"},
    "share-any": {"S1"},
    "floor-off": {"S2"},
    "line-off": {"S3"},
    "gain-any": {"S4"},
    "none-last": {"S7"},
    "sampling-any": {"S8"},
}
Broken = fia.Broken


# ---- the deciders (WF-4) ----------------------------------------------------------------------

def decide_loops(times, noise):
    """`times`: filter → (bounded, unbounded, twin) milliseconds; `noise`: C0's."""
    nothing = all(bounded - bare <= noise for bounded, bare, _ in times.values())
    every = (all(bare - twin <= max(noise, LEFT * twin) for _, bare, twin in times.values())
             or MUTANT == "gain-any")
    words = [("none", nothing), ("all", every)]
    if MUTANT == "none-last":
        words.reverse()
    return next((word for word, held in words if held), "part")


def decide_same(shas):
    """`shas`: draw → (bounded, unbounded) SHA-256."""
    bad = [name for name, (bounded, bare) in shas.items() if bounded != bare]
    return "differ:" + ",".join(bad) if bad else "same"


def decide_cheaper(ones, fours):
    """`ones`: candidate → milliseconds at its defaults; `fours`: heavy4 variant → milliseconds."""
    def word(times, names, line):
        fits = [name for name in names if times[name] <= line or MUTANT == "line-off"]
        return "fits:" + ",".join(fits) if fits else "none"
    told = [f"{present}={word(ones, names, fs.LINE_ONE)}" for present, names in CHEAPER.items()]
    return " ".join(told + [f"heavy4={word(fours, HEAVY, fs.LINE_FOUR)}"])


def parts_of(bench, split):
    """part → the milliseconds it is named on."""
    parts = {"passes": bench["b00"], "surface": bench["b01"] - bench["b00"],
             "clock": bench["b10"] - bench["b00"]}
    if split is not None:
        parts |= {"switching": split["between"], "window": split["edges"]}
    return parts


def decide_where(added, floor, bench, split):
    """`added`, `floor`, `bench` (cell → added): milliseconds with pass sampling off; `split`:
    {"between", "edges", "sampled"} from the sampled export, or None without counters."""
    timed = "no" if split is None else "yes"
    if split is not None and abs(split["sampled"] - added) > floor and MUTANT != "sampling-any":
        timed = "disturbed"

    def named(ms):
        return ((ms >= SHARE * added or MUTANT == "share-any")
                and (ms > floor or MUTANT == "floor-off"))
    cost = [part for part, ms in parts_of(bench, split if timed == "yes" else None).items()
            if named(ms)]
    if not cost or bench["b11"] < REPRODUCED * added:
        cost.append("unexplained")
    share = f"{bench['b11'] / added:.2f}" if added > 0 else "undefined"
    return f"cost={'+'.join(cost)} reproduced={share} passes_timed={timed}"


def in_sample(line):
    return fia.SKIPPED_FRAMES <= line["n"] < fia.SKIPPED_FRAMES + fs.FRAMES


def split_of(lines):
    """One clip's log lines of a sampled export → the medians over its frames 5…204: each pass's own
    time, the sum of the gaps between passes, the time before the first and after the last, and the
    buffer's window; `inside` the share of frames whose passes all lie in the window ± 0.05 ms."""
    kept = [line for line in lines if in_sample(line)]
    timed = [line for line in kept if line["passes"]]
    counts = collections.Counter(len(line["passes"]) for line in timed)
    out = {"frames": len(kept), "timed": len(timed), "counts": sorted(counts),
           "why": next((line["passes_why"] for line in kept if line.get("passes_why")), None)}
    if not timed:
        return out
    usual = counts.most_common(1)[0][0]
    rows = [([p["fragment"] for p in line["passes"]], line["gpu_ms"]) for line in timed
            if len(line["passes"]) == usual]

    def median(of):
        return statistics.median(of(spans, window) for spans, window in rows)
    inside = sum(all(-0.05 <= start <= end <= window + 0.05 for start, end in spans)
                 for spans, window in rows)
    return {**out, "own": [median(lambda s, w, k=k: s[k][1] - s[k][0]) for k in range(usual)],
            "between": median(lambda s, w: sum(b[0] - a[1] for a, b in zip(s, s[1:]))),
            "head": median(lambda s, w: s[0][0]), "tail": median(lambda s, w: w - s[-1][1]),
            "window": median(lambda s, w: w), "inside": inside / len(kept)}


def pace_of(lines):
    """g: the median step of `wall_ms` between one clip's frames 5…204."""
    walls = [line["wall_ms"] for line in sorted(filter(in_sample, lines), key=lambda one: one["n"])]
    return statistics.median(b - a for a, b in zip(walls, walls[1:]))


def clean_runs(gates, runs):
    """The runs the gate was open on, before and after: `gates` is one reading more than `runs`."""
    return [run for run, before, after in zip(runs, gates, gates[1:]) if not before and not after]


# ---- one run ----------------------------------------------------------------------------------

class Trial(fs.Trial):
    """WF-1's trial with this follow-up's own translations, rows and files."""

    def __init__(self, tag, smoke=False):
        super().__init__(tag, work=WORK)
        self.smoke = smoke
        self.own = fs.parents()
        self.started = time.monotonic()
        self.gates = self.figures["Q0"] = []
        self.frames, self.warmup, self.turns = (
            (SMOKE_FRAMES, SMOKE_WARMUP, 1) if smoke else (fs.FRAMES, fs.WARMUP, fs.RUNS))

    def need(self, answer):
        """The bench's or the crate's answer, or the run ends."""
        found, why = answer
        if found is None:
            raise Broken(why)
        return found

    # ---- translating

    def crate(self, path, bare=False):
        """The crate over one file, with the hidden loop counter or without it."""
        out = self.folder / ("metal-unbounded" if bare else "metal")
        flag = ["--unbounded-loops"] if bare and MUTANT != "counter-kept" else []
        ran = fs.child([fs.CRATE, "translate", path, "--out", out, *flag], 60)
        if ran["rc"] != 0 or ran["expired"]:
            raise Broken(f"the crate on {path.name}: {ran['stderr'].strip()[-300:] or 'no answer'}")
        answer = json.loads(ran["stdout"])
        self.naga = answer.get("naga", self.naga)
        return answer

    def translations(self):
        """W: every candidate accepted, with its filter's own settings; every filter and candidate
        translated both ways."""
        for folder, names in (("filters", fs.FILTERS), ("cheaper", CANDIDATES)):
            for name in names:
                path = HERE / folder / f"{name}.fjfilter"
                answers = self.crate(path), self.crate(path, bare=True)
                refused = next((a["refusal"] for a in answers if not a["ok"]), None)
                if refused is None:
                    self.accepted[name], self.accepted[name + BARE] = answers
                if folder == "filters":
                    if refused:
                        raise Broken(f"{name} was refused: {refused}")
                    continue
                same = not refused and (answers[0]["settings"]
                                        == self.accepted[STANDS_FOR[name]]["settings"])
                self.score(f"W:{name}", same, refused or "; ".join(
                    f"{p['fn']} at {p['scale']:g}: {p['reads']} reads, {p['steps']} steps"
                    for p in answers[0]["passes"])
                    + ("" if same else "; its settings are not " + STANDS_FOR[name] + "'s"))
                if refused:
                    raise Broken(f"W:{name}: {refused}")

    def counters(self):
        """L0: the counter is in no unbounded Metal and in every looped filter's bounded one."""
        def counted(name):
            return "loop_bound" in Path(self.accepted[name]["msl"]).read_text()
        every = fs.FILTERS + CANDIDATES
        kept = [name for name in every if counted(name + BARE)]
        lost = [name for name in LOOPED if not counted(name)]
        self.score("L0", not kept and not lost,
                   (f"the counter is still in {', '.join(kept)}; " if kept else "")
                   + (f"no counter in {', '.join(lost)} as translated today" if lost else "")
                   or f"no counter in {len(every)} filters' unbounded Metal; one in each of "
                   f"{', '.join(LOOPED)} as translated today")

    # ---- pictures

    def same_pictures(self):
        """L1: the bounded and the unbounded draw's SHA-256, filter by filter; every pair."""
        shas = {}
        for name in fs.FILTERS + CANDIDATES:
            mine = {}
            for size, mark in ((fs.SMALL, ""), (fs.LARGE, "@4k")):
                for settings in ("default", "max") if not mark or name in LOOPED else ():
                    mine[f"{name}@{settings}{mark}"] = tuple(
                        self.need(self.draw(stack=[self.wgsl(one, settings)], size=size,
                                            out=None))["sha256"] for one in (name, name + BARE))
            shas |= mine
            word = decide_same(mine)
            self.score(f"L1:{name}", word == "same", f"{len(mine)} draws, each one SHA-256 with the "
                       "counter and without it" if word == "same" else
                       f"{word}; {self.apart_bare(name, mine)}")
        self.figures["L1"] = shas
        return shas

    def apart_bare(self, name, mine):
        """How far apart the draws that differ are: recorded, judged by nothing."""
        told = []
        for draw, (bounded, bare) in mine.items():
            if bounded == bare:
                continue
            _, settings, *large = draw.split("@")
            size, files = fs.LARGE if large else fs.SMALL, []
            for one, tag in ((name, "with"), (name + BARE, "without")):
                files.append(self.need(self.draw(stack=[self.wgsl(one, settings)], size=size,
                                                 name=tag))["raw"])
            found = self.compare(*files, size)
            self.figures.setdefault("L1 apart", {})[draw] = {
                key: found[key] for key in ("largest", "mean", "over_2", "over_8")}
            told.append(f"{draw} largest {found['largest']:.4f}/1023, mean {found['mean']:.6f}/1023")
        return "; ".join(told)

    def picture(self, name, tag, settings=None, size=fs.SMALL):
        """One filter drawn to a raw file; `name` None is the picture itself."""
        stack = [] if name is None else [self.wgsl(name)]
        if settings is not None and stack:
            stack[0]["settings"] = settings
        return self.need(self.draw(stack=stack, size=size, name=tag))["raw"]

    def compare(self, a, b, size=fs.SMALL, sheet=None):
        return self.need(self.draw(mode="compare", size=size, a=a, b=b, gain=GAIN,
                                   sheet=str(sheet) if sheet else None))

    def distances(self, only_defaults=False):
        """Z, D0 and D: each candidate against the unfiltered picture at amount 0, and against the
        filter it stands for."""
        plain, out = self.picture(None, "plain"), self.figures.setdefault("D", {})
        for name in CANDIDATES:
            present, turned = STANDS_FOR[name], STANDS_FOR[name] == "directional_blur"

            def apart(tag, settings, size=fs.SMALL, sheet=True):
                ours = self.picture(name, "ours", settings, size)
                theirs = self.picture(present, "theirs", settings, size)
                where = self.folder / "pictures" / f"{name}@{tag}.png" if sheet else None
                found = self.compare(theirs, theirs if MUTANT == "self-compared" else ours, size, where)
                return {key: found[key] for key in ("largest", "mean", "over_2", "over_8")}

            def told(found):
                return (f"largest {found['largest']:.2f}/1023, mean {found['mean']:.3f}/1023, "
                        f"{100 * found['over_2']:.2f} % of pixels over 2/1023, "
                        f"{100 * found['over_8']:.2f} % over 8/1023")
            if not only_defaults:
                nothing = self.picture(name, "nothing", [0.0] + [0.0] * turned)
                largest = self.compare(plain, nothing)["largest"]
                self.score(f"Z:{name}", largest <= 2, f"at amount 0, largest difference from the "
                           f"unfiltered picture {largest:.3f}/1023")
            defaults = apart("default", None, sheet=not only_defaults)
            self.score(f"D0:{name}", defaults["largest"] > 0, f"against {present} at its defaults: "
                       + (told(defaults) if defaults["largest"] > 0 else "the same bytes"))
            if only_defaults:
                continue
            (self.folder / "pictures" / f"{name}@default.png").unlink()  # it is amount 0.5's
            mine = out[name] = {}
            for amount in AMOUNTS:
                for angle in (0, ANGLE) if turned else (None,):
                    tag = f"{amount:g}" + (f"@angle{angle}" if angle else "")
                    settings = [float(amount)] + ([float(angle)] if turned else [])
                    mine[tag] = apart(tag, settings)
                    self.row(f"D:{name}@{tag}", "RECORD", told(mine[tag]))
            mine["default@4k"] = apart("default@4k", None, fs.LARGE, sheet=False)
            self.row(f"D:{name}@default@4k", "RECORD", told(mine["default@4k"]))

    # ---- the bench's own rows

    def route(self, stack=(), **keys):
        """The job keys of the copy's route."""
        return {"route": "app", "host": str(ROUTE), "stack": list(stack), **keys}

    def series(self, stack=(), size=fs.LARGE, frames=None, warmup=None, **keys):
        """One `time` answer."""
        return self.need(self.draw(**{
            "mode": "time", "size": size, "stack": list(stack), "frames": frames or self.frames,
            "warmup": warmup or self.warmup, "runs": 1, "wall": 90, **keys}))

    def route_row(self):
        """B2: the route draws the picture, and its surfaces change from frame to frame."""
        copy, bad = [self.wgsl("copy")], []
        plain, _, why = self.raw()
        for destination in ("private", "surface"):
            for name, stack in (("no filter", []), ("copy", copy)):
                drawn, _, other = self.raw(**self.route(stack, destination=destination))
                if plain is None or drawn != plain:
                    bad.append(f"{name}, {destination}: {why or other or 'not the picture'}")
        found = self.series(**self.route(copy, destination="surface"), size=fs.SMALL, frames=20,
                            warmup=2)["surfaces"]
        if found < 2:
            bad.append(f"{found} surface over 22 frames")
        self.score("B2", not bad, "; ".join(bad) or "the route's picture is the input byte for byte, "
                   f"with copy and without, private and surface; {found} surfaces over 22 frames")

    def pace_row(self, mutant=None):
        """B3: a paced series is as slow as it was asked to be."""
        step = self.series([self.wgsl("copy")], size=fs.SMALL, frames=20, warmup=2, pace_ms=10,
                           mutant=mutant)["interval_ms"]
        self.score("B3", step >= 9, f"paced at 10 ms, {step:.2f} ms from commit to commit")

    def passes_row(self):
        """B4: every pass is timed, and lies in its buffer's window."""
        copy, told, bad = [self.wgsl("copy")], [], []
        for name, want, keys in (("copy alone", 1, {"stack": copy}), ("the route empty", 1, self.route()),
                                 ("the route with copy", 4, self.route(copy))):
            found = self.series(**keys, frames=20, warmup=2, passes=True)["pass_ms"]
            if not found["supported"]:
                self.row("B4", "SKIP", f"no pass can be timed here: {found['why']}")
                return
            told.append(f"{name}: {', '.join(found['names'])}, {100 * found['inside']:.0f} % inside")
            if len(found["names"]) != want or found["inside"] < 0.9:
                bad.append(name)
        self.score("B4", not bad, "; ".join(told) + (f"; wrong: {', '.join(bad)}" if bad else ""))

    # ---- the timed runs

    def shut(self, instances=()):
        """Q0, read and recorded; a smoke run never finds it shut."""
        found = fia.quiet(fs.power(), fia.running(), self.own | {pid for pid, _ in instances})
        self.gates.append(found)
        return [] if self.smoke else found

    def turn(self, plan):
        """Every series of `plan` once: key → its answer."""
        return {key: self.series(**keys) for key, keys in plan.items()}

    def timed(self, once, instances=()):
        """The clean runs' answers, [] when the gate was shut before the first."""
        gates, runs = [self.shut(instances)], []
        if gates[0]:
            self.row("Q0", "SKIP", "the quiet gate is shut, so nothing is timed: "
                     + "; ".join(gates[0][:6]))
            return []
        for run in range(self.turns):
            runs.append(once())
            gates.append(self.shut(instances))
            print(f"-- run {run + 1} of {self.turns}", flush=True)
        clean = clean_runs(gates, runs)
        self.figures["runs"], self.figures["clean"] = runs, len(clean)
        closed = [found for found in gates if found]
        self.row("Q0", "PASS" if len(clean) == len(runs) and not self.smoke else "SKIP",
                 f"{len(clean)} of {len(runs)} runs clean"
                 + (f"; shut by {'; '.join(closed[0][:3])}" if closed else "")
                 + ("; a smoke run: the gate was read and not obeyed" if self.smoke else ""))
        if not self.smoke and len(clean) < 2:
            return []
        return clean

    def settled(self, clean):
        """key → (the median of the clean runs' medians, those medians), into the figures too."""
        found = {key: [run[key]["gpu_ms"]["median"] for run in clean] for key in clean[0]}
        self.figures["series"] = {key: {"ms": statistics.median(ms), "runs": ms}
                                  for key, ms in found.items()}
        ms = {key: statistics.median(runs) for key, runs in found.items()}
        return ms, lambda key: f"{ms[key]:.3f} ms ({min(found[key]):.3f}-{max(found[key]):.3f})"

    # ---- the end

    def finish(self, line):
        """The files, the line and the exit status."""
        if self.smoke:
            self.figures["smoke"] = True
        self.broken[:] = dict.fromkeys(self.broken)
        seconds = self.figures["seconds"] = round(time.monotonic() - self.started, 1)
        failed = [r["row"] for r in self.rows if r["verdict"] == "FAIL"]
        (self.folder / "results.json").write_text(json.dumps({
            **spec_rule.pin("filter_speed"), "head": fs.head(), "host": self.host, "naga": self.naga,
            "rows": self.rows, "figures": self.figures, "broken": self.broken, "line": line},
            indent=1) + "\n")
        h = self.host
        lines = [f"# The written-filter trial's speed follow-up (#903): `{self.tag}`", "",
                 f"{h['model']}, {h['cpu']}, {h['gpu']} with {h['gpu_cores']} graphics cores, "
                 f"{h['memory_gb']} GB, macOS {h['macos']}, powermode {h['powermode']}, "
                 f"{h['power_source']}, {h['date']}; naga {self.naga}. Every filter was written by the "
                 "agent that built the trial.", ""]
        lines += ["**A smoke run: these figures are not measurements.**", ""] if self.smoke else []
        lines += [f"`{line}`", "", "| Row | | |", "|---|---|---|"]
        lines += [f"| {r['row']} | {r['verdict']} | {r['detail'].replace('|', '/')} |"
                  for r in self.rows]
        (self.folder / "summary.md").write_text("\n".join(lines) + "\n")
        for gone in ("raw", "app/raw", "app/out"):
            shutil.rmtree(self.folder / gone, ignore_errors=True)
        print(line)
        if failed:
            print(f"rows not held: {', '.join(failed)}")
        for why in self.broken:
            print(f"an instrument failed: {why}")
        print(f"filter_speed: {(self.folder / 'summary.md').relative_to(ROOT)}, {seconds:.0f} s")
        if self.smoke:
            print("SMOKE: these figures are not measurements")
        # A picture the counter changes (L1) is a finding; any other row not held is an instrument.
        return 1 if self.broken or any(not name.startswith("L1:") for name in failed) else 0


def guarded(trial, body):
    try:
        return body()
    except Broken as why:
        trial.broken.append(str(why))
    except Exception as error:  # noqa: BLE001 — an instrument that raised is a failed one
        trial.broken.append(f"{type(error).__name__}: {error}")
    return None


def built(trial):
    if not trial.build():
        raise Broken("the crate or the bench did not build")


# ---- --check ----------------------------------------------------------------------------------

def run_check():
    trial = Trial("check")

    def body():
        built(trial)
        trial.translations()
        trial.counters()
        trial.same_pictures()
        trial.distances()
        trial.route_row()
        trial.pace_row()
        trial.passes_row()
        return decide_same(trial.figures["L1"])
    word = guarded(trial, body)
    return trial.finish(f"CHECK pictures={word or 'unmeasured'}")


# ---- --loops and --cheaper --------------------------------------------------------------------

def run_loops(smoke):
    trial = Trial("loops-smoke" if smoke else "loops", smoke)
    clean, words = [], {}

    def body():
        if trial.shut():
            trial.row("Q0", "SKIP", "the quiet gate is shut, so nothing is timed: "
                      + "; ".join(trial.gates[-1][:6]))
            return
        built(trial)
        trial.translations()
        trial.counters()
        pictures = decide_same(trial.same_pictures())
        plan = {"C0a": {"stack": [trial.wgsl("copy")]}}
        for name in LOOPED:
            plan |= {f"{name} bounded": {"stack": [trial.wgsl(name)]},
                     f"{name} unbounded": {"stack": [trial.wgsl(name + BARE)]},
                     f"{name} twin": {"stack": [trial.twin(name)]}}
        plan["C0b"] = {"stack": [trial.wgsl("copy")]}
        clean.extend(trial.timed(lambda: trial.turn(plan)))
        if not clean:
            return
        ms, shown = trial.settled(clean)
        noise = trial.figures["C0"] = abs(ms["C0a"] - ms["C0b"])
        trial.row("C0", "RECORD", f"copy twice: {shown('C0a')} and {shown('C0b')}: noise floor "
                  f"{noise:.3f} ms")
        times = {name: tuple(ms[f"{name} {arm}"] for arm in ("bounded", "unbounded", "twin"))
                 for name in LOOPED}
        shares = trial.figures["share"] = {}
        for name, (bounded, bare, twin) in times.items():
            extra = bounded - twin
            shares[name] = (bounded - bare) / extra if extra > 0 else None
            share = f"{shares[name]:.2f} of its extra" if extra > 0 else "it has no extra"
            trial.row(f"T:{name}", "RECORD", f"with the counter {shown(f'{name} bounded')}, without "
                      f"{shown(f'{name} unbounded')}, Metal by hand {shown(f'{name} twin')}: the "
                      f"counter costs {bounded - bare:.3f} ms ({share}), left {bare - twin:.3f} ms")
        words.update(counter=decide_loops(times, noise), pictures=pictures)
    guarded(trial, body)
    if smoke:
        words = {}
    return ended(trial, clean, f"LOOPS counter={words.get('counter', 'unmeasured')} "
                 f"pictures={words.get('pictures', 'unmeasured')}")


def ended(trial, clean, line):
    """The exit status of a timing mode."""
    return trial.finish(line) or (0 if trial.smoke or len(clean) >= 2 else 2)


def heavy(trial, blur, directional):
    """WF-1's `heavy4` with its two blurs replaced."""
    swap = {"blur": blur, "directional_blur": directional}
    return [trial.wgsl(swap.get(name, name)) for name in fs.STACKS["heavy4"]]


def run_cheaper(smoke):
    trial = Trial("cheaper-smoke" if smoke else "cheaper", smoke)
    clean, words = [], []

    def body():
        if trial.shut():
            trial.row("Q0", "SKIP", "the quiet gate is shut, so nothing is timed: "
                      + "; ".join(trial.gates[-1][:6]))
            return
        built(trial)
        trial.translations()
        trial.distances()
        plan = {"C0a": {"stack": [trial.wgsl("copy")]}}
        for name in [*CHEAPER, *CANDIDATES]:
            plan |= {f"{name} default": {"stack": [trial.wgsl(name)]},
                     f"{name} max": {"stack": [trial.wgsl(name, "max")]},
                     f"{name} unbounded": {"stack": [trial.wgsl(name + BARE)]}}
        plan["heavy4 present"] = {"stack": heavy(trial, "blur", "directional_blur")}
        for variant, pair in HEAVY.items():
            plan[f"heavy4 {variant}"] = {"stack": heavy(trial, *pair)}
        plan["C0b"] = {"stack": [trial.wgsl("copy")]}
        clean.extend(trial.timed(lambda: trial.turn(plan)))
        if not clean:
            return
        ms, shown = trial.settled(clean)
        noise = trial.figures["C0"] = abs(ms["C0a"] - ms["C0b"])
        trial.row("C0", "RECORD", f"copy twice: {shown('C0a')} and {shown('C0b')}: noise floor "
                  f"{noise:.3f} ms")

        def line_of(key, limit):
            return f"{'within' if ms[key] <= limit else 'over'} the line of {limit:.2f} ms"
        for name in [*CHEAPER, *CANDIDATES]:
            trial.row(f"T:{name}", "RECORD", f"{shown(f'{name} default')} at its defaults, "
                      f"{line_of(f'{name} default', fs.LINE_ONE)}; every setting's maximum "
                      f"{shown(f'{name} max')}; without the loop counter {shown(f'{name} unbounded')}")
        for variant in ("present", *HEAVY):
            trial.row(f"T4:{variant}", "RECORD", f"{shown(f'heavy4 {variant}')}, "
                      f"{line_of(f'heavy4 {variant}', fs.LINE_FOUR)}")
        words.append(decide_cheaper({name: ms[f"{name} default"] for name in CANDIDATES},
                                    {variant: ms[f"heavy4 {variant}"] for variant in HEAVY}))
    guarded(trial, body)
    told = words[0] if words and not smoke else (
        "blur=unmeasured directional_blur=unmeasured heavy4=unmeasured")
    return ended(trial, clean, f"CHEAPER {told}")


# ---- --where ----------------------------------------------------------------------------------

def where_run(trial, app, project):
    """One run: the export with sampling off, the one with it on, then the bench's cells."""
    by_clip = {clip["id"]: key for key, clip in project.clips.items()}

    def export(door):
        offset = app.settle()
        app.export_door(project, door, "hevc_10bit", wall=1500)
        by = {}
        for line in app.lines(offset, project):
            if line["clip"] is not None:
                by.setdefault(by_clip[line["clip"]], []).append(line)
        return by

    def medians(by):
        found = fia.series_of([line for lines in by.values() for line in lines])
        return {by_clip[ident]: ms for ident, ms in found.items()}
    off = export("export:sampling off")
    project.job(digest=False, passes=True)
    on = export("export:sampling on")
    project.job(digest=False)
    pace = pace_of(on["copy"])
    plan = {}
    stacks = {"plain": [], "copy": [trial.wgsl("copy")], "blur": [trial.wgsl("blur")]}
    for cell, (paced, destination) in CELLS.items():
        keys = {"destination": destination, **({"pace_ms": pace} if paced else {})}
        for clip, stack in stacks.items():
            plan[f"{cell} {clip}"] = trial.route(stack, **keys)
        if cell in ("b00", "b11"):
            for clip in ("plain", "copy"):
                plan[f"{cell} {clip} passes"] = trial.route(stacks[clip], passes=True, **keys)
    plan["one pass"] = {"stack": stacks["copy"]}
    return {"app": medians(off), "app_sampled": medians(on), "pace": pace,
            "extra_keys": sorted({key for lines in off.values() for line in lines
                                  for key in SAMPLED_KEYS if key in line}),
            "split": {clip: split_of(lines) for clip, lines in on.items()},
            "kernel_ms": {clip: statistics.median(line["kernel_ms"] for line in filter(in_sample, lines))
                          for clip, lines in on.items()},
            "bench": trial.turn(plan)}


def sampled_rows(trial, runs):
    """I0, I1 and I2, over every run; True when the passes were timed, False when the device cannot,
    None when I0 or I1 failed: what the passes say is then wrong, and no word may rest on it."""
    extra = sorted({key for run in runs for key in run["extra_keys"]})
    trial.score("I2", not extra, f"the export with sampling off logged {', '.join(extra)}" if extra
                else "no line of the export with sampling off has a pass, a wall or a kernel time")
    splits = [(clip, split) for run in runs for clip, split in run["split"].items()]
    if not any(split["timed"] for _, split in splits):
        why = splits[0][1]["why"]
        for name in ("I0", "I1"):
            trial.row(name, "SKIP", f"passes_timed=no: {why}")
        return False
    wrong = sorted({f"{clip}: {split['counts']}" for clip, split in splits
                    if split["counts"] != [PASSES[clip]]})
    counted = trial.score("I0", not wrong, "passes a frame: " + ("; ".join(wrong) if wrong else ", ".join(
        f"{clip} {count}" for clip, count in PASSES.items())))
    least = min((split.get("inside", 0), clip) for clip, split in splits)
    within = trial.score("I1", least[0] >= 0.9, f"every pass lies in its buffer's window in at least "
                         f"{100 * least[0]:.0f} % of a clip's frames ({least[1]})")
    return True if counted and within else None


def where_figures(trial, clean, timed):
    """A, N, the cells and the split, from the clean runs; the line's words."""
    def median(of):
        return statistics.median(of(run) for run in clean)
    app = {clip: median(lambda run, c=clip: run["app"][c]) for clip in CLIPS}
    sampled = {clip: median(lambda run, c=clip: run["app_sampled"][c]) for clip in CLIPS}
    added = app["copy"] - app["plain"]
    floor = max(abs(app["copy"] - app["copy_b"]), abs(app["plain"] - app["plain_b"]))
    series, _ = trial.settled([run["bench"] for run in clean])
    cells = {cell: {clip: series[f"{cell} {clip}"] - series[f"{cell} plain"] for clip in ("copy", "blur")}
             for cell in CELLS}
    bench = {cell: more["copy"] for cell, more in cells.items()}
    split = None
    if timed:
        part = {clip: {key: median(lambda run, c=clip, k=key: run["split"][c][k])
                       for key in ("between", "head", "tail", "window")} for clip in ("plain", "copy")}
        split = {"between": part["copy"]["between"], "sampled": sampled["copy"] - sampled["plain"],
                 "edges": (part["copy"]["head"] + part["copy"]["tail"]
                           - part["plain"]["head"] - part["plain"]["tail"])}
        trial.figures["split"] = {"clips": part, **split}
    pace = median(lambda run: run["pace"])
    trial.figures |= {"app": app, "app_sampled": sampled, "added": added, "floor": floor,
                      "cells": cells, "pace_ms": pace}

    def ranged(clip):
        runs = [run["app"][clip] for run in clean]
        return f"{app[clip]:.3f} ms ({min(runs):.3f}-{max(runs):.3f})"
    trial.row("A", "RECORD", f"in the app copy adds {added:.3f} ms: {ranged('copy')} against "
              f"{ranged('plain')}; blur adds {app['blur'] - app['plain']:.3f} ms")
    trial.row("N", "RECORD", f"the floor {floor:.3f} ms: copy_b {ranged('copy_b')}, plain_b "
              f"{ranged('plain_b')}")
    trial.row("g", "RECORD", f"{pace:.3f} ms from frame to frame while copy was drawn")
    for cell, (paced, destination) in CELLS.items():
        steps = [run["bench"][f"{cell} copy"]["interval_ms"] for run in clean]
        trial.row(cell, "RECORD", f"{'paced at g' if paced else 'back to back'}, {destination}: copy "
                  f"adds {cells[cell]['copy']:.3f} ms ({series[f'{cell} copy']:.3f} against "
                  f"{series[f'{cell} plain']:.3f}), blur adds {cells[cell]['blur']:.3f} ms; "
                  f"{statistics.median(steps):.2f} ms from commit to commit")
    for name, ms in parts_of(bench, split).items():
        share = f"{ms / added:.2f} of A" if added > 0 else "A is not above 0"
        trial.row(f"part:{name}", "RECORD", f"{ms:.3f} ms, {share}, "
                  f"{'above' if ms > floor else 'not above'} the floor")
    if timed:
        trial.row("sampling", "RECORD", f"timing the passes moves what copy adds by "
                  f"{split['sampled'] - added:+.3f} ms, to {split['sampled']:.3f} ms")
        pass_rows(trial, clean)
    kernel = {clip: median(lambda run, c=clip: run["kernel_ms"][c]) for clip in ("plain", "copy")}
    trial.figures["kernel_ms"] = kernel
    trial.row("kernel", "RECORD", f"kernelEndTime - kernelStartTime: copy {kernel['copy']:.3f} ms, "
              f"plain {kernel['plain']:.3f} ms")
    trial.row("one pass", "RECORD", f"WF-1's one-pass copy on the bench: {series['one pass']:.3f} ms")
    return decide_where(added, floor, bench, split)


def pass_rows(trial, clean):
    """Each pass's own time in the app beside the same pass of the bench's route."""
    out = trial.figures["own"] = {}
    for clip in ("plain", "copy"):
        app = [statistics.median(own) for own in zip(*(run["split"][clip]["own"] for run in clean))]
        cells = {cell: [run["bench"][f"{cell} {clip} passes"]["pass_ms"] for run in clean]
                 for cell in ("b00", "b11")}
        if not all(found["supported"] for by in cells.values() for found in by):
            continue
        for k, name in enumerate(cells["b00"][0]["names"]):
            mine = {cell: statistics.median(found["own"][k] for found in by)
                    for cell, by in cells.items()}
            out[f"{clip} {name}"] = {"app": app[k], **mine}
            trial.row(f"own:{clip}:{name}", "RECORD", f"in the app {app[k]:.3f} ms; on the bench b00 "
                      f"{mine['b00']:.3f}, b11 {mine['b11']:.3f} ms")


def run_where(smoke):
    trial = Trial("where-smoke" if smoke else "where", smoke)
    # The in-app half, WF-2's: one list of rows and one of failures for both.
    app = fia.Trial("app", work=trial.folder)
    app.rows, app.broken = trial.rows, trial.broken
    clean, words = [], []

    def body():
        if trial.shut():
            trial.row("Q0", "SKIP", "the quiet gate is shut, so nothing is timed: "
                      + "; ".join(trial.gates[-1][:6]))
            return
        built(trial)
        trial.translations()
        app.build()
        app.translate()
        app.fixtures(["detail4k"])
        app.launch(0)
        project = fia.Project(app, "speed4k", size=fs.LARGE,
                              clip_frames=SMOKE_CLIP if smoke else fia.LONG)
        project.create()
        for clip, stack in CLIPS.items():
            project.add(clip, "detail4k", stack)
        project.finish()
        project.job(digest=False)
        clean.extend(trial.timed(lambda: where_run(trial, app, project), app.instances))
        if clean:
            timed = sampled_rows(trial, clean)
            told = where_figures(trial, clean, timed)
            if timed is not None:
                words.append(told)
    fia.guarded(app, body)
    told = words[0] if words and not smoke else (
        "cost=unmeasured reproduced=unmeasured passes_timed=unmeasured")
    return ended(trial, clean, f"WHERE {told}")


# ---- the selftest and the mutants -------------------------------------------------------------

def selftest_rows():
    """S1–S8: the deciders and the arithmetic over synthetic figures → the checks that failed."""
    def rows_say(**wrong):
        trial = argparse.Namespace(row=lambda *_: None, score=lambda _name, held, _detail: held)
        whole = {"timed": 200, "counts": [4], "why": None, "inside": 1.0}
        return sampled_rows(trial, [{"extra_keys": [], "split": {"copy": {**whole, **wrong}}}])

    def bench(b00=0.0, surface=0.0, clock=0.0, b11=2.0):
        return {"b00": b00, "b01": b00 + surface, "b10": b00 + clock, "b11": b11}

    def split(between=0.0, edges=0.0, sampled=2.0):
        return {"between": between, "edges": edges, "sampled": sampled}
    ones, fours = {name: 1.0 for name in CANDIDATES}, {name: 7.0 for name in HEAVY}
    flat = {name: (5.02, 5.01, 5.00) for name in LOOPED}
    costly = {name: (6.0, 5.1, 5.0) for name in LOOPED}

    def frame(n, clip=7, shift=0.0, passes=True):
        spans = [(0.1, 0.3), (0.35, 0.95), (1.0, 1.5), (1.6, 1.9)]
        line = {"clip": clip, "n": n, "gpu_ms": 2.0 + shift, "wall_ms": 10.0 * n + shift,
                "passes": [{"fragment": [a + shift, b + shift]} for a, b in spans]}
        return line if passes else {**line, "passes": None, "passes_why": "a sample failed"}

    def rounded(found):
        return {key: [round(v, 6) for v in value] if key == "own" else
                round(value, 6) if isinstance(value, float) else value for key, value in found.items()}
    # Frames before the fifth are not in the sample, whatever they hold.
    log = [frame(n, shift=50.0 if n < 5 else 0.0) for n in range(205)]
    whole = {"frames": 200, "timed": 200, "counts": [4], "why": None, "own": [0.2, 0.6, 0.5, 0.3],
             "between": 0.2, "head": 0.1, "tail": 0.1, "window": 2.0, "inside": 1.0}
    blind = [frame(n, passes=False) for n in range(205)]
    shut = ["xcodebuild: pid 77"]
    rows = {
        "S1": [(decide_where(2.0, 0.1, bench(b00=0.5), split()),
                "cost=passes reproduced=1.00 passes_timed=yes"),
               (decide_where(2.0, 0.1, bench(b00=0.6, surface=0.49, clock=0.7), split(0.45, 0.5)),
                "cost=passes+clock+window reproduced=1.00 passes_timed=yes"),
               (decide_where(2.0, 0.1, bench(b00=0.49, b11=1.0), split()),
                "cost=unexplained reproduced=0.50 passes_timed=yes"),
               (decide_where(2.0, 0.1, bench(b00=0.3, clock=1.0, b11=1.49), None),
                "cost=clock+unexplained reproduced=0.74 passes_timed=no")],
        "S2": [(decide_where(2.0, 0.6, bench(b00=0.6, surface=0.61), split()),
                "cost=surface reproduced=1.00 passes_timed=yes"),
               (decide_where(2.0, 0.6, bench(), split(0.55, 0.65)),
                "cost=window reproduced=1.00 passes_timed=yes")],
        "S3": [(decide_cheaper({**ones, "blur_paired": 2.0, "blur_half": 2.01},
                               {**fours, "half": 8.0, "paired": 8.01}),
                "blur=fits:blur_paired,blur_quarter directional_blur=fits:directional_blur_paired,"
                "directional_blur_half heavy4=fits:half,quarter"),
               (decide_cheaper({name: 2.5 for name in CANDIDATES}, {name: 9.0 for name in HEAVY}),
                "blur=none directional_blur=none heavy4=none")],
        "S4": [(decide_loops(costly, 0.03), "all"),
               (decide_loops({**costly, "vhs": (6.0, 5.6, 5.0)}, 0.03), "part"),
               (decide_loops({**costly, "vhs": (6.0, 5.6, 5.0)}, 0.7), "all"),
               (decide_loops({name: (6.0, 6.0, 5.0) for name in LOOPED}, 0.03), "none")],
        "S5": [(decide_same({"blur@default": ("aa", "aa"), "vhs@max": ("bb", "bb")}), "same"),
               (decide_same({"blur@default": ("aa", "ab"), "vhs@max": ("bb", "bb")}),
                "differ:blur@default")],
        "S6": [(rounded(split_of(log)), whole),
               (rounded(split_of([*log[:-20], *blind[-20:]])),
                {**whole, "timed": 180, "why": "a sample failed", "inside": 0.9}),
               (split_of(blind), {"frames": 200, "timed": 0, "counts": [], "why": "a sample failed"}),
               (pace_of(log), 10.0),
               (clean_runs([[], [], [], []], [1, 2, 3]), [1, 2, 3]),
               (clean_runs([[], shut, [], []], [1, 2, 3]), [3]),
               (clean_runs([[], [], [], shut], [1, 2, 3]), [1, 2])],
        "S7": [(decide_loops(flat, 0.03), "none")],
        "S8": [(decide_where(2.0, 0.1, bench(b00=0.6), split(0.8, 0.9, sampled=2.2)),
                "cost=passes reproduced=1.00 passes_timed=disturbed"),
               (decide_where(2.0, 0.1, bench(b00=0.6), split(0.8, 0.9, sampled=1.8)),
                "cost=passes reproduced=1.00 passes_timed=disturbed"),
               (rows_say(), True), (rows_say(timed=0), False),
               (rows_say(counts=[3]), None), (rows_say(inside=0.85), None)],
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
    """Runs only the rows EXPECTED names; killed iff exactly they fail."""
    global MUTANT
    MUTANT = name
    if name in ("counter-kept", "self-compared", "pace-ignored"):
        trial = Trial(f"mutant-{name}")

        def body():
            built(trial)
            trial.translations()
            if name == "counter-kept":
                trial.counters()
            elif name == "self-compared":
                trial.distances(only_defaults=True)
            else:
                trial.pace_row(mutant=name)
        guarded(trial, body)
        failed = {r["row"] for r in trial.rows if r["verdict"] == "FAIL"} | {
            f"broken: {why}" for why in trial.broken}
        trial.finish(f"mutant {name}: failed {', '.join(sorted(failed)) or 'nothing'}")
    else:
        failed = run_selftest()
    if failed == EXPECTED[name]:
        print(f"mutant {name}: killed by {', '.join(sorted(failed))}")
        return 0
    print(f"mutant {name}: SURVIVED: failed {sorted(failed)}, expected {sorted(EXPECTED[name])}")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--selftest", "--check", "--loops", "--cheaper", "--where"):
        mode.add_argument(flag, action="store_true")
    mode.add_argument("--mutant", choices=MUTANTS)
    parser.add_argument("--smoke", action="store_true",
                        help="with a timing mode: one short run, whose figures are not measurements")
    args = parser.parse_args()
    if args.smoke and not (args.loops or args.cheaper or args.where):
        parser.error("--smoke goes with --loops, --cheaper or --where")
    # Always the Debug app: its own defaults domain, never the owner's.
    os.environ["RC_PROOF_APP"] = "debug"
    if args.mutant:
        return run_mutant(args.mutant)
    if args.selftest:
        return 1 if run_selftest() else 0
    if args.check:
        return run_check()
    if args.loops:
        return run_loops(args.smoke)
    return run_cheaper(args.smoke) if args.cheaper else run_where(args.smoke)


if __name__ == "__main__":
    sys.exit(main())
