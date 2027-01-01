#!/usr/bin/env python3
"""The written-filter trial inside a copy of the app (#903), judged by spec §11 WF-2 (and WF-1,
whose lines, power gate, stacks and sample rule it takes): a tree copy whose compositor is patched
to draw part 1's translated WGSL filters, built as the Debug app and driven over MCP.

    python3 tools/proof/filter_spike/filter_in_app.py --selftest             # S1-S7; no build, no app
    python3 tools/proof/filter_spike/filter_in_app.py --build                # C0, C1: the patched copy
    python3 tools/proof/filter_spike/filter_in_app.py --check [--only ROWS]  # the picture rows, 960x540
    python3 tools/proof/filter_spike/filter_in_app.py --measure              # Q0, then the 4K timings
    python3 tools/proof/filter_spike/filter_in_app.py --mutant NAME          # exit 0 iff killed
    python3 tools/proof/filter_spike/filter_in_app.py --clean                # removes the copy

Exit 0 when the instruments worked, whatever the IN_APP line says: a word of it is a result, never
a failure. 1 when an instrument failed; 2 when --measure found the quiet gate Q0 shut or had fewer
than two clean runs. The tree's `app/`, `core/` and `graphic/` are never edited; everything written
is under `tools/proof/work/filter_in_app/` (gitignored). The only instance ever stopped is the one
this script launched. The rows, the files and what is not measured: README.md here.
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import struct
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import filter_spike as fs  # noqa: E402  (its folders are never written: no fs.Trial here)

import bounded  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import spec_rule  # noqa: E402
import tree_copy  # noqa: E402

ROOT = fs.ROOT
WORK = fs.PROOF / "work/filter_in_app"
COPY = WORK / "tree"
STAMP = COPY / ".filter-trial-stamp"
PATCH = HERE / "app_patch"
PROBE = HERE / "in_app/size_probe.fjfilter"
BUILD_BOUND = 1500

# The copy's three edits: (path, anchor, replacement), each anchor once in its file.
EDITS = [
    ("app/Sources/Compositor+Dissolve.swift",
     "try drawLayer(layer, prepared, matte: matte, canvas: canvas, pass: &pass)",
     "if let written = WrittenTrial.shared.stack(for: layer.clip, device: device) {\n"
     "                    try drawWritten(\n"
     "                        layer, prepared, written: written,\n"
     "                        ticks: CompositionBuilder.ticks(request.compositionTime),\n"
     "                        matte: matte, canvas: canvas, pass: &pass)\n"
     "                } else {\n"
     "                    try drawLayer(layer, prepared, matte: matte, canvas: canvas, pass: &pass)\n"
     "                }"),
    ("app/Sources/MetalRenderer.swift",
     "buffer.waitUntilCompleted()",
     "buffer.waitUntilCompleted()\n"
     "        WrittenTrial.shared.rendered(\n"
     "            key: instruction?.recipeKey ?? 0,\n"
     "            ticks: CompositionBuilder.ticks(request.compositionTime), canvas: canvas,\n"
     "            destination: destination, buffer: buffer)"),
    # Every pass the canvas or a written filter's scratch opens, timed when the job asks (WF-4).
    ("app/Sources/DestinationPass.swift",
     "descriptor.colorAttachments[0].clearColor = clear",
     "descriptor.colorAttachments[0].clearColor = clear\n"
     "        WrittenTrial.shared.sample(descriptor, on: buffer)"),
]

SMALL, LARGE = (960, 540), (3840, 2160)
FRAME = 12                      # the frame every still comparison reads, from its clip's start
TICK = 20_000                   # one frame at 30 fps, in the project's 600,000 a second
CLIP, LONG = 14, 205            # frames a clip: the picture projects, the 4K one
SKIPPED_FRAMES = 5              # WF-1's: 200 frames after 5
RUNS = 3
WRITTEN = fs.FOURTEEN + ["copy"]
TODAY = ["blur", "sharpen", "pixelate", "sepia", "noir", "vignette", "invert"]
TODAY4 = ["sepia", "vignette", "sharpen", "blur"]
REFUSAL = "video.filters must hold at most 4 filters, not 5"
REGION = {"shape": "rect", "kind": "pixelate", "amount": 1, "feather": 0, "x": -160, "y": -46,
          "width": 256, "height": 192}
COVERED = (256, 192, 384, 256)  # R': left, top, right, bottom of where region_a and region_b differ

EXPORTS = ["h264", "hevc", "hevc_alpha", "hevc_10bit", "prores_422", "prores_4444", "av1",
           "av1_webm", "vp9_webm", "vp9_alpha_webm", "gif", "apng"]
RANGED = ["hevc_10bit", "av1", "av1_webm", "vp9_webm", "prores_422", "prores_4444"]
SMALLER = {"export:hevc_10bit@half": ("hevc_10bit", [480, 270]),
           "export:prores_4444@quarter": ("prores_4444", [240, 135])}
PREVIEWS = {0: "preview:full", 1: "preview:half", 2: "preview:quarter"}
PROJECTS = ("sdr", "hlg")
FAMILIES = ("C", "F0", "A1", "A2", "A3", "A4", "P", "D", "H", "H0", "Q", "T1", "T2")

# Q0: what must not be running while a run is timed, besides WF-1's power gate.
BUSY_COMMANDS = ("Runner.Worker", "tools/proof/", "tools/demo-video/")
BUSY_NAMES = ("xcodebuild", "cargo", "rustc", "swift-frontend", "swift-build", "clang", "ld", "make",
              "cmake")

MUTANTS = ["time-clock", "stack-ignored", "size-of-draw", "group-ignored", "leak-ignored",
           "speed-line-off", "unpaired-held"]
MUTANT = None
EXPECTED = {
    "time-clock": {"P:sdr:grain", "P:sdr:vhs"},
    "stack-ignored": {f"A2:sdr:{name}" for name in fs.FOURTEEN},
    "size-of-draw": {"A3:sdr"},
    "group-ignored": {"S2"},
    "leak-ignored": {"S4"},
    "speed-line-off": {"S3"},
    "unpaired-held": {"S7"},
}
# Its roll repeats, so two clocks can land on one picture: printed, never judged.
UNJUDGED = {"time-clock": ["P:sdr:scanlines"]}
IN_JOB = ("time-clock", "stack-ignored", "size-of-draw")


# ---- the deciders (WF-2) ----------------------------------------------------------------------

def decide_picture(rows):
    """`rows`: every A, P and D row → "PASS", "FAIL" or "UNPAIRED"."""
    bad = [name for name, held in rows.items() if held == "FAIL"]
    if bad:
        return "differs:" + ",".join(bad)
    alone = [name for name, held in rows.items() if held == "UNPAIRED"]
    return "unpaired:" + ",".join(alone) if alone else "one"


def decide_door(door, drawn):
    """D: `drawn` is door → {(clip, n, width, height, arm): [SHA-256, …]}. (verdict, what is wrong):
    FAIL names each key at which another door drew other bytes; UNPAIRED each (width, height, arm)
    at which no other door drew any of this one's keys."""
    differ, met = [], {}
    for key, shas in drawn[door].items():
        others = {name: by[key] for name, by in drawn.items() if name != door and key in by}
        met.setdefault(key[2:], []).append(bool(others))
        for name, theirs in others.items():
            if set(shas) | set(theirs) != set(shas[:1]) and MUTANT != "group-ignored":
                differ.append(f"{key[0]} n {key[1]} at {size_text(key[2:])} is not {name}'s")
    alone = [size_text(group) for group, found in met.items() if not any(found)]
    if MUTANT == "unpaired-held":
        alone = []
    if differ:
        return "FAIL", differ
    return ("UNPAIRED", alone) if alone else ("PASS", [])


def decide_sizes(colours, asked):
    """A3: `colours` is (width, height) → the texels size_probe drew there; `asked` how many sizes
    make a comparison. (held, detail)."""
    sizes = ", ".join(f"{w}x{h}" for w, h in sorted(colours, reverse=True)) or "none"
    if len(colours) < asked and MUTANT != "unpaired-held":
        return False, f"drawn at {len(colours)} size(s) of {asked}: {sizes}"
    every = set().union(*colours.values()) if colours else set()
    told = " / ".join(texel_text(one) for one in sorted(every)[:4])
    return len(every) <= 1, f"{len(every)} colour(s) over {sizes}: {told}"


def decide_region(h0, counts):
    """`h0`: whether the host's own region works; `counts`: filter → the pair's differing pixels."""
    rows = ([] if h0 else ["H0"]) + [f"H:{name}" for name, count in counts.items() if count]
    if MUTANT == "leak-ignored":
        rows = []
    return "open:" + ",".join(rows) if rows else "regions-first"


def added(figures):
    """Every series' milliseconds less the unfiltered clip's."""
    return {name: ms - figures["plain"] for name, ms in figures.items()}


def decide_speed(figures, clean):
    """`figures`: series → milliseconds; `clean`: how many runs they stand on."""
    if clean < 2:
        return "unmeasured"
    more = added(figures)
    over = ([name for name in fs.FOURTEEN if more[name] > fs.LINE_ONE]
            + [name for name in fs.STACKS if more[name] > fs.LINE_FOUR])
    if MUTANT == "speed-line-off":
        over = []
    return "over-the-line:" + ",".join(over) if over else "fits"


def quiet(power, found, own):
    """Q0: `power` is `fs.power()`'s answer, `found` (pattern, pid, command) for every match, `own`
    this process, its parents and its own instance; what shuts the gate, [] when it is open."""
    is_open, mode, source = power
    return (([] if is_open else [f"powermode {mode}; drawing from {source}"])
            + fs.busy(found, own))


def place(ticks, clips, clip_frames):
    """(clip id, n) at `ticks`, as the copy's log computes them; `clips`: id → start."""
    for ident, start in clips.items():
        if start <= ticks < start + clip_frames * TICK:
            return ident, (ticks - start + TICK // 2) // TICK
    return None, None


def series_of(lines):
    """clip → the median graphics-card milliseconds of its frames 5…204, in one run's log lines."""
    by = {}
    for line in lines:
        if line["clip"] is not None and SKIPPED_FRAMES <= line["n"] < SKIPPED_FRAMES + fs.FRAMES:
            by.setdefault(line["clip"], []).append(line["gpu_ms"])
    return {clip: statistics.median(times) for clip, times in by.items()}


# ---- small things -----------------------------------------------------------------------------

def size_text(group):
    width, height, arm = group
    return f"{width}x{height} {arm_text(arm)}"


def arm_text(arm):
    """"hlg/nil" from the log's `<output>/<dynamicRange>`, an Optional's wrapping taken off."""
    return re.sub(r"Optional\((?:\w+\.)*(\w+)\)", r"\1", arm)


def texel_text(eight):
    return "(" + ", ".join(f"{v:.4f}" for v in struct.unpack("<4e", eight)) + ")"


def boxed(values, width, height):
    """A picture's floats averaged 2×2, a quarter as many."""
    line, out = width * 4, []
    for y in range(height // 2):
        top, below = values[2 * y * line:(2 * y + 1) * line], values[(2 * y + 1) * line:(2 * y + 2) * line]
        row = [0.0] * (line // 2)
        for c in range(4):
            row[c::4] = [(a + b + d + e) / 4 for a, b, d, e in
                         zip(top[c::8], top[c + 4::8], below[c::8], below[c + 4::8])]
        out += row
    return out


def running():
    """(pattern, pid, command) for every process Q0 names."""
    found = []
    for flags, patterns in ((["-f", "-l"], BUSY_COMMANDS), (["-x", "-l"], BUSY_NAMES)):
        for pattern in patterns:
            for line in fs.text_of(["pgrep", *flags, pattern]).splitlines():
                pid, _, command = line.partition(" ")
                found.append((pattern, int(pid), command[:160]))
    return found


def frame_jobs(own):
    """Every other Frame Job, recorded and never touched."""
    return [line[:200] for line in fs.text_of(["pgrep", "-f", "-l", "MacOS/Frame Job"]).splitlines()
            if int(line.split(" ")[0]) not in own]


# ---- the pictures -----------------------------------------------------------------------------

def detail_rows(width, height):
    """`detail`: colour bars, a zone plate beside a colour field, a ramp and checks down to one
    pixel, opaque; one bytes object of 8-bit RGB a row."""
    aspect, half = width / height, width // 2
    ramp = bytes(v for x in range(width) for v in (round(255 * x / (width - 1)),) * 3)
    bars = {high: bytes(v for x in range(width) for bar in (8 * x // width,)
                        for v in (high * (not bar & 4), high * (not bar & 2), high * (not bar & 1)))
            for high in (255, 191)}
    checks = {}
    for y in range(height):
        v = (y + 0.5) / height
        if v < 0.18:
            yield bars[255 if v < 0.09 else 191]
        elif v < 0.78:
            dy, row, down = v - 0.48, bytearray(), round(255 * (v - 0.18) / 0.6)
            for x in range(half):
                dx = ((x + 0.5) / width - 0.25) * aspect
                wave = 0.5 + 0.5 * math.cos((dx * dx + dy * dy) * height * 1.1)
                row += bytes((int(255 * wave), int(255 * (wave * 0.9 + 0.05)), int(255 * (1 - wave))))
            row += bytes(b for x in range(width - half) for across in (255 * x // (width - half),)
                         for b in (across, down, 255 - across))
            yield bytes(row)
        elif v < 0.89:
            yield ramp
        else:
            if y % 16 not in checks:
                checks[y % 16] = bytes(b for x in range(width) for size in (1 << (4 * x // width),)
                                       for b in (0 if (x // size + y % 16 // size) & 1 else 255,) * 3)
            yield checks[y % 16]


def covered(x, y):
    """Whether region_a and region_b differ at this texel: in R', but for the 4×4 texels round
    each 64-pixel block's centre."""
    left, top, right, bottom = COVERED
    return (left <= x < right and top <= y < bottom
            and not (30 <= x % 64 <= 33 and 30 <= y % 64 <= 33))


def region_rows(name):
    left, top, right, bottom = COVERED
    for y, row in enumerate(detail_rows(*SMALL)):
        if name == "region_b" and top <= y < bottom:
            row = bytearray(row)
            for x in range(left, right):
                if covered(x, y):
                    row[3 * x:3 * x + 3] = bytes(v + 100 if v < 128 else v - 100
                                                 for v in row[3 * x:3 * x + 3])
        yield bytes(row)


def write_png(path, width, height, rows):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    packer = zlib.compressobj(6)
    packed = b"".join(packer.compress(b"\0" + row) for row in rows) + packer.flush()
    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", packed) + chunk(b"IEND", b""))


def read_png(path):
    """The rows of a PNG `write_png` wrote."""
    data = path.read_bytes()
    width = struct.unpack(">I", data[16:20])[0]
    at = data.index(b"IDAT")
    raw = zlib.decompress(data[at + 4:at + 4 + struct.unpack(">I", data[at - 4:at])[0]])
    line = 1 + 3 * width
    return [raw[k + 1:k + line] for k in range(0, len(raw), line)]


# ---- the copy ---------------------------------------------------------------------------------

def stamp(patch=PATCH):
    """The SHA-256 of what the copy's app is made of: the tree's `app/`, `project.yml`, the patch."""
    whole = hashlib.sha256()
    files = [(path.relative_to(ROOT).as_posix(), path) for path in sorted((ROOT / "app").rglob("*"))
             if path.is_file() and path.name != "Info.plist" and path.suffix != ".entitlements"]
    files.append(("project.yml", ROOT / "project.yml"))
    files += [(f"app_patch/{path.name}", path) for path in sorted(Path(patch).iterdir())]
    for name, path in files:
        whole.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    whole.update(repr(EDITS).encode())
    return whole.hexdigest()


def anchors(tree):
    """What is wrong with EDITS against `tree`: an anchor not found exactly once."""
    bad = []
    for path, anchor, _ in EDITS:
        count = (Path(tree) / path).read_text().count(anchor)
        if count != 1:
            bad.append(f"the anchor occurs {count} times in {path}: {anchor!r}")
    return bad


def binary():
    return proof_app.executable(proof_app.bundle(COPY))


def make_copy():
    """C0: the tree copied and patched; None, or why not."""
    made, why = tree_copy.make_copy(str(COPY))
    if made is None:
        return why
    bad = anchors(COPY)
    if bad:
        return "; ".join(bad)
    for path, anchor, replacement in EDITS:
        target = COPY / path
        if not target.resolve().is_relative_to(COPY.resolve()):
            return f"{path} in the copy is the tree's own file"
        target.write_text(target.read_text().replace(anchor, replacement))
    for path in PATCH.iterdir():
        shutil.copyfile(path, COPY / "app/Sources" / path.name)
    return None


# ---- a project --------------------------------------------------------------------------------

class Project:
    """One project built over MCP: stills end to end on one track. `clips` is key → {id, start,
    stack (written filters' names), seed}."""

    def __init__(self, trial, name, size=SMALL, output=None, clip_frames=CLIP):
        self.trial, self.name, self.size, self.output = trial, name, size, output
        self.clip_frames = clip_frames
        self.path = trial.folder / f"{name}.framejob"
        self.clips = {}
        self.media = {}
        self.end = 0

    def call(self, tool, **arguments):
        return self.trial.client.call_with(tool, {**arguments, "project": str(self.path)})

    def create(self):
        self.trial.client.call("new_project", path=str(self.path))
        self.call("set_canvas", width=self.size[0], height=self.size[1], fps=[30, 1],
                  **({"output": self.output} if self.output else {}))
        self.track = self.state()["tracks"][0]["id"]

    def state(self):
        return self.call("get_project")["project"]

    def add(self, key, picture, stack=(), video=None, seed=None):
        if picture not in self.media:
            self.media[picture] = self.call("import_media", path=str(self.trial.fixture(picture)))["media"]
        before = {clip["id"] for clip in self.state()["clips"]}
        self.call("add_clip", track=self.track, media=self.media[picture], at=self.end)
        ident = next(c["id"] for c in self.state()["clips"] if c["id"] not in before)
        self.call("trim_end", clip=ident, to=self.end + self.clip_frames * TICK)
        if video:
            self.call("set_video", clips=[ident], patch=video)
        self.clips[key] = {"id": ident, "start": self.end, "stack": list(stack),
                           "seed": ident if seed is None else seed}
        self.end += self.clip_frames * TICK
        return ident

    def finish(self):
        """Every clip where it was asked for, then the save; raises when one is not."""
        state = self.state()
        canvas = state["canvas"]
        if (canvas["width"], canvas["height"]) != self.size:
            raise mcp.ToolError(f"{self.name}: the canvas is {canvas['width']}x{canvas['height']}")
        placed = {c["id"]: (c["start"], c["duration"]) for c in state["clips"]}
        for key, clip in self.clips.items():
            want = (clip["start"], self.clip_frames * TICK)
            if placed.get(clip["id"]) != want:
                raise mcp.ToolError(f"{self.name}: {key} is at {placed.get(clip['id'])}, not {want}")
        self.call("save_project", path=str(self.path))

    def job(self, raws=False, digest=True, passes=False):
        """The job for this project, written whole and renamed into place while the app is idle.
        `passes` times every render pass (WF-4); without it the key is not there at all."""
        trial = self.trial
        path = trial.folder / "job.json"
        part = path.with_suffix(".part")
        part.write_text(json.dumps({
            "log": str(trial.log), "raw_dir": str(trial.folder / "raw") if raws else None,
            "raw_n": [FRAME], "digest": digest, "frame_ticks": TICK, "clip_frames": self.clip_frames,
            "mutant": trial.mutant, **({"passes": True} if passes else {}),
            "clips": {str(c["id"]): {"start": c["start"], "seed": c["seed"],
                                     "stack": [trial.written[name] for name in c["stack"]]}
                      for c in self.clips.values()}}, indent=1))
        os.replace(part, path)

    def key_of(self, ident):
        return next((key for key, clip in self.clips.items() if clip["id"] == ident), None)


# ---- one run ----------------------------------------------------------------------------------

class Broken(Exception):
    """An instrument that did not work: the run stops and exits 1."""


class Trial:
    def __init__(self, tag, only=None, mutant=None, work=WORK):
        self.tag, self.only, self.mutant = tag, only, mutant
        self.folder = work / tag
        shutil.rmtree(self.folder, ignore_errors=True)
        for name in ("metal", "raw", "out", "home"):
            (self.folder / name).mkdir(parents=True, exist_ok=True)
        self.log = self.folder / "frames.jsonl"
        self.log.touch()
        self.rows, self.figures, self.broken = [], {}, []
        self.written = {}                   # filter → its entry in a job's stack
        self.naga = None
        self.host = fs.host()
        self.launched = self.client = None
        self.instances = []                 # (pid, the instance's log)
        self.last = {}                      # pid → the last `seq` read
        self.drawn = {}                     # project → door → its log lines
        self.raws = {}                      # (project, door, clip key) → (width, height, bytes)
        self.projects = {}

    # ---- rows

    def row(self, name, verdict, detail):
        self.rows.append({"row": name, "verdict": verdict, "detail": detail})
        print(f"{name:<30} {verdict:<8} {detail}", flush=True)

    def score(self, name, held, detail):
        self.row(name, "PASS" if held else "FAIL", detail)
        return held

    def fail(self, name, detail):
        """An instrument's row failed: the run ends with exit 1."""
        self.score(name, False, detail)
        raise Broken(f"{name}: {detail}")

    def wants(self, family, *rest):
        """Whether `--only` asks for any row `<family>:<rest>…`."""
        def met(token):
            first, *more = token.split(":")
            return family.startswith(first) and all(a == b for a, b in zip(more, rest))
        return self.only is None or any(met(token) for token in self.only)

    # ---- C0, C1, C2, F0

    def build(self, name="C0"):
        """C0 and C1: the copy reused while its stamp matches and the launcher finds it fresh,
        else removed and made whole, once."""
        want = stamp()
        if STAMP.is_file() and STAMP.read_text() == want:
            try:
                proof_app.require_fresh(binary())
                self.score("C0", True, f"the copy at {COPY.relative_to(ROOT)}, its stamp {want[:16]}")
                return self.score("C1", True, "its app reused: the stamp and every input it was "
                                  "built from are unchanged")
            except proof_app.StaleApp as stale:
                print(f"-- the copy is remade: {stale}", flush=True)
        why = make_copy()
        if why:
            self.fail("C0", why)
        self.score("C0", True, f"the tree copied to {COPY.relative_to(ROOT)}, {len(EDITS)} edits and "
                   f"{len(list(PATCH.iterdir()))} file added")
        app, why = tree_copy.build_app(str(COPY), BUILD_BOUND)
        if app is None:
            self.fail("C1", why)
        try:
            proof_app.require_fresh(binary())
        except proof_app.StaleApp as stale:
            self.fail("C1", str(stale))
        STAMP.write_text(want)
        return self.score("C1", True, f"built {Path(app).name} with make app-debug")

    def translate(self):
        """C2: every filter's Metal, as part 1's crate writes it."""
        if not fs.CRATE.exists():
            ran = bounded.run(["cargo", "build", "--release", "--locked"], 600, cwd=fs.HERE,
                              env=bounded.child_env())
            if ran["rc"] != 0 or ran["expired"]:
                self.fail("C2", f"the crate did not build: {ran['stderr'][-600:]}")
        files = [fs.HERE / "filters" / f"{name}.fjfilter" for name in WRITTEN] + [PROBE]
        for path in files:
            ran = fs.child([fs.CRATE, "translate", path, "--out", self.folder / "metal"], 60)
            answer = json.loads(ran["stdout"]) if ran["rc"] == 0 and not ran["expired"] else None
            if answer is None or not answer["ok"]:
                self.fail("C2", f"{path.name}: {answer['refusal'] if answer else ran['stderr'][-300:]}")
            self.naga = answer["naga"]
            self.written[path.stem] = {
                "msl": str(Path(answer["msl"]).resolve()), "vertex": answer["vertex"],
                "passes": [{"entry": p["entry"], "scale": p["scale"]} for p in answer["passes"]],
                "settings": [s["default"] for s in answer["settings"]]}
        self.score("C2", True, f"{len(files)} filters translated by naga {self.naga}")

    def fixture(self, name):
        """A picture's file, written once a run."""
        path = self.folder / f"{name}.png"
        if not path.exists():
            size = LARGE if name == "detail4k" else SMALL
            rows = region_rows(name) if name.startswith("region") else detail_rows(*size)
            write_png(path, *size, rows)
        return path

    def fixtures(self, names):
        """F0: the pictures' SHA-256, and where region_a and region_b differ."""
        told = [f"{name} {hashlib.sha256(self.fixture(name).read_bytes()).hexdigest()[:16]}"
                for name in names]
        wrong = 0
        if "region_b" in names:
            a, b = read_png(self.fixture("region_a")), read_png(self.fixture("region_b"))
            count = 0
            for y in range(SMALL[1]):
                for x in range(SMALL[0]):
                    differs = a[y][3 * x:3 * x + 3] != b[y][3 * x:3 * x + 3]
                    count += differs
                    wrong += differs != covered(x, y)
            told.append(f"region_a and region_b differ at {count} texels, "
                        + (f"{wrong} of them wrongly placed" if wrong else "every one where stated"))
        if wrong:
            self.fail("F0", "; ".join(told))
        self.score("F0", True, "; ".join(told))

    # ---- the instance

    def launch(self, quality):
        """The copy's app at one Preview Quality, on a socket of its own."""
        log = self.folder / f"instance-{len(self.instances) + 1}.log"
        try:
            self.launched = mcp.launch(
                str(binary()), ["-FJWrittenTrialJob", str(self.folder / "job.json"),
                                "-FrameJobPreviewQuality", str(quality)],
                env=bounded.child_env({"CFFIXED_USER_HOME": str(self.folder / "home")}),
                log_path=str(log), timeout=600)
        except proof_app.StaleApp as stale:
            self.fail("C1", str(stale))
        self.instances.append((self.launched.child.pid, log))
        self.client = self.launched.client
        if self.client is None:
            self.fail("C3", f"instance {len(self.instances)} did not listen: {log}")
        print(f"-- instance {len(self.instances)}, pid {self.launched.child.pid}, Preview Quality "
              f"{quality}", flush=True)

    def stop(self):
        """Stops the one instance this script launched, by its own pid."""
        if self.launched is not None:
            self.launched.stop()
            mcp.remove_scratch(self.launched.socket_path)
        self.launched = self.client = None

    def instances_row(self):
        """C3: what the instances' logs and the job events say."""
        bad = []
        for pid, log in self.instances:
            bad += [f"pid {pid}: {line.strip()[:200]}"
                    for line in log.read_text(errors="replace").splitlines() if "Frame Job: " in line]
        jobs = [line for line in map(json.loads, self.log.read_text().splitlines())
                if line.get("event") == "job"]
        bad += [f"a job's stack: {error}" for line in jobs for error in line["errors"]]
        read = {line["pid"] for line in jobs}
        bad += [f"pid {pid} read no job" for pid, _ in self.instances if pid not in read]
        if not self.score("C3", not bad, "; ".join(bad[:6]) or f"{len(self.instances)} instance(s) "
                          f"listened, no `Frame Job: ` line, {len(jobs)} jobs read with no error"):
            self.broken.append("C3")

    # ---- the log

    def settle(self, still=0.4, bound=15):
        """Waits until the log has stopped growing; its size."""
        size, since, ends = self.log.stat().st_size, time.monotonic(), time.monotonic() + bound
        while time.monotonic() < ends and time.monotonic() - since < still:
            time.sleep(0.05)
            now = self.log.stat().st_size
            if now != size:
                size, since = now, time.monotonic()
        return size

    def lines(self, offset, project):
        """The frames logged past `offset`, checked against this script's own arithmetic."""
        with open(self.log, "rb") as handle:
            handle.seek(offset)
            text = handle.read()
        starts = {c["id"]: c["start"] for c in project.clips.values()}
        out = []
        for line in map(json.loads, text[:text.rfind(b"\n") + 1].splitlines()):
            if "event" in line:
                continue
            if (line["clip"], line["n"]) != place(line["ticks"], starts, project.clip_frames):
                raise Broken(f"the log's clip and frame are wrong: {line}")
            out.append(line)
        return out

    def keep(self, project, door, lines):
        """A door's frames into the record, its raws read and their files removed."""
        self.drawn.setdefault(project.name, {}).setdefault(door, []).extend(lines)
        for line in lines:
            if line["raw"]:
                raw = Path(line["raw"])
                self.raws[project.name, door, project.key_of(line["clip"])] = (
                    line["width"], line["height"], raw.read_bytes())
                raw.unlink()

    def door(self, project, name, action):
        """One door used: every frame the compositor finished while it ran. A door that failed, or
        that drew no frame of some clip, is a broken instrument."""
        offset = self.settle()
        started = time.monotonic()
        try:
            action()
        except Exception as error:  # a refusal, an expiry or a socket gone
            raise Broken(f"{project.name} {name}: {type(error).__name__}: {error}") from error
        self.settle()
        lines = self.lines(offset, project)
        drawn = {line["clip"] for line in lines}
        missed = [key for key, clip in project.clips.items() if clip["id"] not in drawn]
        if missed:
            raise Broken(f"{project.name} {name} drew no frame of {', '.join(missed[:6])}")
        self.keep(project, name, lines)
        sizes = sorted({size_text((line["width"], line["height"], line["arm"])) for line in lines})
        print(f"   {project.name} {name}: {len(lines)} frames at {', '.join(sizes)}, "
              f"{time.monotonic() - started:.1f} s", flush=True)

    # ---- the doors

    def frame_door(self, project, name="frame", **more):
        def every():
            for key, clip in project.clips.items():
                out = self.folder / "out/frame.png"
                project.call("render_frame", t=clip["start"] + FRAME * TICK, path=str(out), **more)
                out.unlink()
        self.door(project, name, every)

    def preview_door(self, project, name):
        """The paused preview at every clip's frame 12; `play_preview` where a seek drew nothing."""
        played = []

        def every():
            for key, clip in project.clips.items():
                offset = self.settle(still=0.2)
                at = clip["start"] + FRAME * TICK
                project.call("set_playhead", t=at)
                ends = time.monotonic() + 10
                while not any(line["clip"] == clip["id"] and line["n"] == FRAME
                              for line in self.lines(offset, project)):
                    if time.monotonic() > ends:
                        played.append(key)
                        project.call("play_preview", seconds=0.5)
                        break
                    time.sleep(0.05)
        self.door(project, name, every)
        if played:
            self.figures.setdefault("play_preview", {})[f"{project.name} {name}"] = played

    def export_door(self, project, name, preset, size=None, wall=300, **more):
        def write():
            out = self.folder / "out" / re.sub(r"\W", "-", name)
            arguments = {"preset": preset, "path": str(out), "project": str(project.path), **more}
            if size:
                arguments["size"] = size
            done = self.client.export_with(arguments, seconds=wall)
            if size and [done["width"], done["height"]] != size:
                raise mcp.ToolError(f"asked for {size}, wrote {done['width']}x{done['height']}")
            for path in (self.folder / "out").iterdir():
                path.unlink()
        self.door(project, name, write)

    # ---- the projects

    def filtered(self, name):
        """The `sdr` or `hlg` project."""
        project = Project(self, name, output="hlg" if name == "hlg" else None)
        project.create()
        today = {"filters": [{"kind": kind, "amount": 1} for kind in TODAY4]}
        project.add("plain", "detail")
        for one in ["copy", *fs.FOURTEEN, "size_probe"]:
            project.add(one, "detail", [one])
        for stack, names in fs.STACKS.items():
            project.add(stack, "detail", names)
        project.add("today4", "detail", video=today)
        project.add("today4+point4", "detail", fs.STACKS["point4"], video=today)
        project.finish()
        self.projects[name] = project
        return project

    def regions(self):
        """The `region` project: each clip twice, on the two pictures, with one seed a pair."""
        project = Project(self, "region")
        project.create()
        hidden = {"obscure": [REGION]}
        plan = {"region": ((), hidden), "unhidden": (("copy",), None)}
        plan |= {name: ((name,), hidden) for name in WRITTEN}
        plan |= {f"today:{kind}": ((), {**hidden, "filters": [{"kind": kind, "amount": 1}]})
                 for kind in TODAY}
        for key, (stack, video) in plan.items():
            seed = project.add(f"{key} a", "region_a", stack, video)
            project.add(f"{key} b", "region_b", stack, video, seed=seed)
        project.finish()
        self.projects["region"] = project
        return project

    # ---- the rows

    def shas(self, name, key, n=FRAME, door="frame", pid=None):
        """The SHA-256s `door` drew of a clip's frame `n`."""
        ident = self.projects[name].clips[key]["id"]
        return {line["sha256"] for line in self.drawn[name].get(door, ())
                if line["clip"] == ident and line["n"] == n and pid in (None, line["pid"])}

    def copy_rows(self, name):
        """A1 and A2."""
        doors = self.drawn[name]
        if self.wants("A1", name):
            bad, both = [], 0
            for door in doors:
                copy, plain = self.shas(name, "copy", door=door), self.shas(name, "plain", door=door)
                if copy and plain:
                    both += 1
                    if copy != plain:
                        bad.append(door)
            self.score(f"A1:{name}", both > 0 and not bad, "copy is not the unfiltered clip at "
                       + ", ".join(bad) if bad else f"copy's frame {FRAME} is the unfiltered clip's, "
                       f"byte for byte, at {both} door(s)")
        for one in fs.FOURTEEN:
            if self.wants("A2", name, one):
                ours, plain = self.shas(name, one), self.shas(name, "plain")
                self.score(f"A2:{name}:{one}", bool(ours and plain) and not ours & plain,
                           "changes the picture" if ours and plain and not ours & plain
                           else "draws the unfiltered clip")

    def size_row(self, name, asked):
        colours = {}
        for (project, _, key), (width, height, data) in self.raws.items():
            if project == name and key == "size_probe":
                texels = {data[k:k + 8] for k in range(0, len(data), 8)}
                colours.setdefault((width, height), set()).update(texels)
        held, told = decide_sizes(colours, asked)
        self.score(f"A3:{name}", held, told)

    def time_rows(self, name):
        for one in fs.TIMED:
            if self.wants("A4", name, one):
                now, then = (self.shas(name, one, n, "export:prores_422") for n in (FRAME, FRAME + 1))
                self.score(f"A4:{name}:{one}", bool(now and then) and not now & then,
                           "frames 12 and 13 differ" if now and then and not now & then
                           else "frames 12 and 13 are one picture, or one was not drawn")

    def launch_rows(self, name):
        for one in WRITTEN:
            if self.wants("P", name, one):
                seen = [self.shas(name, one, pid=pid) for pid, _ in self.instances]
                every = set().union(*seen)
                self.score(f"P:{name}:{one}", all(seen) and len(every) == 1 and len(seen) > 1,
                           f"{len(seen)} launches: {', '.join(sorted(sha[:16] for sha in every))}")

    def door_rows(self, name):
        project, drawn = self.projects[name], {}
        for door, lines in self.drawn[name].items():
            by = drawn.setdefault(door, {})
            for line in lines:
                if line["clip"] is not None:
                    key = (project.key_of(line["clip"]), line["n"], line["width"], line["height"],
                           line["arm"])
                    by.setdefault(key, []).append(line["sha256"])
        for door, by in drawn.items():
            if self.wants("D", name, *door.split(":")):
                verdict, wrong = decide_door(door, drawn)
                groups = sorted({size_text(key[2:]) for key in by})
                told = {"PASS": f"{len(by)} frames, each every other door's", "FAIL":
                        f"{len(wrong)} differ: {'; '.join(wrong[:3])}", "UNPAIRED":
                        f"no other door drew {', '.join(wrong)}: not compared"}[verdict]
                self.row(f"D:{name}:{door}", verdict, f"{told} ({', '.join(groups)})")

    def region_rows(self):
        def count(key):
            a, b = (self.raws["region", "frame", f"{key} {half}"][2] for half in "ab")
            return fs.differing(a, b)
        alone, bare = count("region"), count("unhidden")
        h0 = alone == 0 and bare > 0
        if not self.score("H0", h0, f"the region alone: {alone} pixels differ; with no region: {bare}"):
            self.broken.append("H0")
        counts = {name: count(name) for name in WRITTEN}
        for name, found in counts.items():
            self.score(f"H:{name}", found == 0, f"{found} pixels show what is hidden")
        today = {kind: count(f"today:{kind}") for kind in TODAY}
        for kind, found in today.items():
            self.row(f"H:today:{kind}", "RECORD", f"{found} pixels show what is hidden")
        self.figures["H"] = {"region": alone, "unhidden": bare, "written": counts, "today": today}

    def smaller_rows(self):
        """Q: the smaller previews against `frame`, averaged down to their size."""
        width, height = SMALL
        out = self.figures["Q"] = {}
        for one in fs.FOURTEEN:
            full = fs.halves(self.raws["sdr", "frame", one][2])
            half = boxed(full, width, height)
            for label, base, w, h in (("half", full, width, height),
                                      ("quarter", half, width // 2, height // 2)):
                _, _, small = self.raws["sdr", f"preview:{label}", one]
                mean, largest = fs.against_boxes(base, fs.halves(small), w, h)
                out[f"{one}:{label}"] = {"mean": mean, "largest": largest}
                self.row(f"Q:{one}:{label}", "RECORD", f"the {label} preview against the full frame "
                         f"averaged: mean {mean:.4f}, largest {largest:.3f}")

    def beside_row(self, name):
        three = {key: self.shas(name, key) for key in ("today4", "point4", "today4+point4")}
        apart = len(set().union(*three.values())) == 3
        self.row(f"T1:{name}", "RECORD", "today's four, four written and the eight together are three "
                 "different pictures" if apart else f"not three pictures: {three}")
        self.figures.setdefault("T1", {})[name] = apart

    def limit_row(self, project):
        """T2: a fifth of today's filters asked for on `today4+point4`, which holds four."""
        ident = project.clips["today4+point4"]["id"]
        five = [{"kind": kind, "amount": 1} for kind in TODAY4 + ["invert"]]
        try:
            project.call("set_video", clips=[ident], patch={"filters": five})
            said = "accepted"
        except mcp.ToolError as error:
            said = str(error)
        self.figures["T2"] = said
        self.row("T2", "RECORD", f"a fifth of today's filters: {said}"
                 + ("" if REFUSAL in said else f" (not the sentence expected: {REFUSAL})")
                 + "; four of today's with four written ones draw")

    # ---- the end

    def verdict(self):
        by = {}
        for row in self.rows:
            by.setdefault(row["row"].split(":")[0], {})[row["row"]] = row["verdict"]
        picture = {name: verdict for family in ("A1", "A2", "A3", "A4", "P", "D")
                   for name, verdict in by.get(family, {}).items()}
        whole = self.only is None and self.tag == "check" and not self.broken
        region = "unmeasured"
        if "H" in self.figures:
            region = decide_region("H0" not in self.broken, self.figures["H"]["written"])
        return (f"IN_APP picture={decide_picture(picture) if whole else 'unmeasured'} "
                f"region={region} speed={self.figures.get('speed', 'unmeasured')}")

    def write(self, verdict):
        self.host["other_frame_jobs"] = frame_jobs({pid for pid, _ in self.instances})
        self.figures["doors"] = {
            name: {door: {"frames": len(lines), "sizes": sorted({size_text(
                (line["width"], line["height"], line["arm"])) for line in lines})}
                for door, lines in doors.items()} for name, doors in self.drawn.items()}
        (self.folder / "results.json").write_text(json.dumps({
            **spec_rule.pin("filter_in_app"), "head": fs.head(), "host": self.host,
            "naga": self.naga, "rows": self.rows, "figures": self.figures, "broken": self.broken,
            "verdict": verdict}, indent=1) + "\n")
        h = self.host
        lines = [f"# The written-filter trial inside a copy of the app (#903): `{self.tag}`", "",
                 f"{h['model']}, {h['cpu']}, {h['gpu_cores']} graphics cores, {h['memory_gb']} GB, "
                 f"macOS {h['macos']}, powermode {h['powermode']}, {h['power_source']}, {h['date']}; "
                 f"naga {self.naga}; a Debug build of the copy. Every filter was written by the agent "
                 "that built part 1.", "", f"`{verdict}`", "", "| Row | | |", "|---|---|---|"]
        lines += [f"| {r['row']} | {r['verdict']} | {r['detail'].replace('|', '/')} |"
                  for r in self.rows]
        (self.folder / "summary.md").write_text("\n".join(lines) + "\n")
        for name in ("raw", "out"):
            shutil.rmtree(self.folder / name, ignore_errors=True)

    def end(self):
        """The verdict line, the files, and the exit status of a run that is over."""
        verdict = self.verdict()
        self.write(verdict)
        print(verdict)
        failed = [r["row"] for r in self.rows if r["verdict"] == "FAIL"]
        if failed:
            print(f"rows not held: {', '.join(failed)}")
        for why in self.broken:
            print(f"an instrument failed: {why}")
        print(f"filter_in_app: {(self.folder / 'summary.md').relative_to(ROOT)}")
        return 1 if self.broken else 0


# ---- the modes --------------------------------------------------------------------------------

def guarded(trial, body):
    """`body` with the instance stopped whatever happens; an instrument's failure is recorded."""
    try:
        body()
    except Broken as why:
        trial.broken.append(str(why))
    except mcp.ToolError as error:
        trial.broken.append(f"the app refused: {error}")
    except Exception as error:  # noqa: BLE001 — an instrument that raised is a failed one
        trial.broken.append(f"{type(error).__name__}: {error}")
    finally:
        trial.stop()
    if trial.instances:
        trial.instances_row()
    for why in trial.broken:
        print(f"   broken: {why}", flush=True)


def first_launch(trial, name):
    """Launch 1's doors in one of the two filtered projects."""
    project = trial.filtered(name)
    all_doors = trial.wants("D", name)
    small = all_doors or trial.wants("A3", name)
    project.job(raws=True)
    trial.frame_door(project)
    project.job()
    if all_doors:
        trial.preview_door(project, PREVIEWS[0])
    for preset in EXPORTS:
        if all_doors or (preset == "prores_422" and trial.wants("A4", name)):
            trial.export_door(project, f"export:{preset}", preset)
    if small:
        project.job(raws=True)
        for door, (preset, size) in SMALLER.items():
            trial.export_door(project, door, preset, size=size)
        project.job()
    if all_doors and name == "hlg":
        trial.frame_door(project, "frame:sdr", sdr_version=True)
        for preset in RANGED:
            for arm in ("pq", "sdr"):
                trial.export_door(project, f"export:{preset}:{arm}", preset, dynamic_range=arm)
    if name == "sdr" and trial.wants("T2"):
        trial.limit_row(project)
    project.call("close_project")


def later_launch(trial, name, quality):
    """Launches 2 and 3: `frame` again, and the smaller preview."""
    project = trial.projects[name]
    trial.client.call("open_project", path=str(project.path))
    project.job()
    trial.frame_door(project)
    if trial.wants("D", name) or trial.wants("A3", name) or (name == "sdr" and trial.wants("Q")):
        project.job(raws=True)
        trial.preview_door(project, PREVIEWS[quality])
    project.call("close_project")


def run_check(only):
    trial = Trial("check", only)
    names = [name for name in PROJECTS
             if any(trial.wants(family, name) for family in ("A1", "A2", "A3", "A4", "P", "D", "T1"))
             or (name == "sdr" and (trial.wants("Q") or trial.wants("T2")))]
    region = trial.wants("H") or trial.wants("H0")

    def body():
        trial.build()
        trial.translate()
        trial.fixtures(["detail", "region_a", "region_b"])
        if not names and not region:
            return
        trial.launch(0)
        for name in names:
            first_launch(trial, name)
        if region:
            project = trial.regions()
            project.job(raws=True)
            trial.frame_door(project)
            project.call("close_project")
        again = [name for name in names if trial.wants("P", name) or trial.wants("D", name)
                 or trial.wants("A3", name) or (name == "sdr" and trial.wants("Q"))]
        for quality in (1, 2) if again else ():
            trial.stop()
            trial.launch(quality)
            for name in again:
                later_launch(trial, name, quality)
        trial.stop()
        for name in names:
            trial.copy_rows(name)
            if trial.wants("A3", name):
                trial.size_row(name, 3)
            trial.time_rows(name)
            trial.launch_rows(name)
            trial.door_rows(name)
            if trial.wants("T1", name):
                trial.beside_row(name)
        if region:
            trial.region_rows()
        if "sdr" in names and trial.wants("Q"):
            trial.smaller_rows()
    guarded(trial, body)
    return trial.end()


def run_build():
    trial = Trial("build")
    try:
        trial.build()
    except Broken:
        return 1
    return 0


# ---- the timings ------------------------------------------------------------------------------

def timed_project(trial):
    project = Project(trial, "sdr4k", size=LARGE, clip_frames=LONG)
    project.create()

    def today(*kinds):
        return {"filters": [{"kind": kind, "amount": 1} for kind in kinds]}
    project.add("plain", "detail4k")
    project.add("copy", "detail4k", ["copy"])
    for name in fs.FOURTEEN:
        project.add(name, "detail4k", [name])
    for stack, names in fs.STACKS.items():
        project.add(stack, "detail4k", names)
    for kind in TODAY:
        project.add(f"today:{kind}", "detail4k", video=today(kind))
    project.add("today4", "detail4k", video=today(*TODAY4))
    project.add("today4+point4", "detail4k", fs.STACKS["point4"], video=today(*TODAY4))
    project.add("copy_b", "detail4k", ["copy"])
    project.finish()
    trial.projects["sdr4k"] = project
    return project


def timing_rows(trial, runs):
    """M0, M1, M4, M:route and M:today from the clean runs, and the speed word."""
    project = trial.projects["sdr4k"]
    series = {key: [run[clip["id"]] for run in runs] for key, clip in project.clips.items()}
    figures = {key: statistics.median(values) for key, values in series.items()}
    more = added(figures)
    trial.figures["series"] = {key: {"ms": figures[key], "added": more[key], "runs": values}
                               for key, values in series.items()}
    trial.figures["speed"] = decide_speed(figures, len(runs))

    def shown(key):
        return f"{figures[key]:.3f} ms ({min(series[key]):.3f}-{max(series[key]):.3f})"
    trial.row("M0", "RECORD", f"copy twice: {shown('copy')} and {shown('copy_b')}: noise floor "
              f"{abs(figures['copy'] - figures['copy_b']):.3f} ms; the unfiltered clip {shown('plain')}")
    for family, names, limit in (("M1", fs.FOURTEEN, fs.LINE_ONE), ("M4", fs.STACKS, fs.LINE_FOUR)):
        for name in names:
            line = "over the line" if more[name] > limit else "within the line"
            trial.row(f"{family}:{name}", "RECORD", f"adds {more[name]:.3f} ms; frame {shown(name)}; "
                      f"{line} of {limit:.2f} ms")
    trial.row("M:route", "RECORD", f"copy adds {more['copy']:.3f} ms")
    for key in [f"today:{kind}" for kind in TODAY] + ["today4", "today4+point4"]:
        trial.row(f"M:{key}", "RECORD", f"adds {more[key]:.3f} ms; frame {shown(key)}")


def run_measure():
    trial = Trial("measure")
    own = fs.parents()
    gate = trial.figures["Q0"] = []
    clean = []

    def shut():
        mine = own | {pid for pid, _ in trial.instances}
        found = quiet(fs.power(), running(), mine)
        gate.append(found)
        return found

    def skip(found):
        trial.row("Q0", "SKIP", "the quiet gate is shut, so nothing is timed: " + "; ".join(found[:6]))
        for name in ("M0", "M1", "M4", "M:route", "M:today"):
            trial.row(name, "SKIP", "the quiet gate is shut (Q0)")

    def body():
        found = shut()
        if found:
            return skip(found)
        trial.build()
        trial.translate()
        trial.fixtures(["detail4k"])
        trial.launch(0)
        project = timed_project(trial)
        project.job(digest=False)
        before = shut()
        if before:
            return skip(before)
        dropped = []
        for run in range(RUNS):
            offset = trial.settle()
            trial.export_door(project, "export:hevc_10bit", "hevc_10bit", wall=1500)
            lines = trial.lines(offset, project)
            after = shut()
            if before or after:
                dropped.append(f"run {run + 1}: {'; '.join((before or after)[:3])}")
            else:
                clean.append(series_of(lines))
            before = after
        trial.row("Q0", "PASS" if len(clean) == RUNS else "SKIP", f"{len(clean)} of {RUNS} runs clean"
                  + (f"; dropped {' | '.join(dropped)}" if dropped else ""))
        if len(clean) < 2:
            for name in ("M0", "M1", "M4", "M:route", "M:today"):
                trial.row(name, "SKIP", "fewer than two clean runs")
            return None
        return timing_rows(trial, clean)
    guarded(trial, body)
    return trial.end() or (0 if len(clean) >= 2 else 2)


# ---- the selftest and the mutants -------------------------------------------------------------

def selftest_rows():
    """S1–S7: the deciders and the arithmetic over synthetic figures → the checks that failed."""
    held = {"A1:sdr": "PASS", "P:sdr:grain": "PASS", "D:sdr:frame": "PASS"}
    alone = {**held, "D:hlg:export:gif": "UNPAIRED"}
    figures = {name: 3.5 for name in ["plain", *fs.FOURTEEN, *fs.STACKS]}
    zero = {name: 0 for name in WRITTEN}
    here, there = ("copy", 12, 960, 540, "sdr/nil"), ("copy", 12, 480, 270, "sdr/nil")
    agree = {"frame": {here: ["aa"]}, "export:h264": {here: ["aa"], (*here[:1], 13, *here[2:]): ["cc"]}}
    differ = {**agree, "export:gif": {here: ["bb"]}}
    lonely = {**agree, "preview:half": {there: ["dd"]}}
    grey, other = struct.pack("<4e", 0.25, 0.25, 0.25, 1), struct.pack("<4e", 0.5, 0.25, 0.25, 1)
    calm = (True, "0", "AC Power")
    build = [("xcodebuild", 77, "/usr/bin/xcodebuild -scheme FrameJob")]
    mine = [("tools/proof/", 10, "python3 tools/proof/filter_spike/filter_in_app.py --measure"),
            ("tools/proof/", 11, "tools/proof/work/filter_in_app/tree/build/…/Frame Job Debug")]

    def s6():
        clips = {5: 0, 9: 14 * TICK}
        folder = WORK / "selftest"
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(PATCH, folder / "app_patch")
        same = stamp(folder / "app_patch")
        one = folder / "app_patch/WrittenTrial.swift"
        one.write_bytes(one.read_bytes() + b"\n")
        times = [{"clip": 5, "n": n, "gpu_ms": 9.0 if n < 5 else 1.0 + n % 3} for n in range(LONG)]
        return [(place(0, clips, 14), (5, 0)), (place(12 * TICK, clips, 14), (5, 12)),
                (place(12 * TICK + 9_999, clips, 14), (5, 12)), (place(12 * TICK - 9_999, clips, 14), (5, 12)),
                (place(14 * TICK, clips, 14), (9, 0)), (place(28 * TICK, clips, 14), (None, None)),
                (series_of(times), {5: 2.0}), (anchors(ROOT), []),
                (all(path.startswith("app/Sources/") for path, _, _ in EDITS), True),
                (same == stamp(), True), (stamp(folder / "app_patch") == same, False)]

    rows = {
        "S1": [(decide_picture(held), "one"),
               (decide_picture({**alone, "A1:hlg": "FAIL"}), "differs:A1:hlg"),
               (decide_picture(alone), "unpaired:D:hlg:export:gif")],
        "S2": [(decide_door("frame", agree), ("PASS", [])),
               (decide_door("export:gif", differ)[0], "FAIL"),
               (len(decide_door("export:gif", differ)[1]), 2),
               (decide_door("frame", differ),
                ("FAIL", ["copy n 12 at 960x540 sdr/nil is not export:gif's"])),
               (arm_text("hlg/Optional(Frame_Job_Debug.DynamicRange.pq)"), "hlg/pq")],
        "S3": [(decide_speed(figures, 3), "fits"), (decide_speed(figures, 1), "unmeasured"),
               (decide_speed({**figures, "blur": 5.5, "heavy4": 11.5}, 2), "fits"),
               (decide_speed({**figures, "blur": 5.51}, 2), "over-the-line:blur"),
               (decide_speed({**figures, "glow": 6.0, "heavy4": 11.51}, 3),
                "over-the-line:glow,heavy4"),
               (added({"plain": 3.5, "blur": 5.0}), {"plain": 0.0, "blur": 1.5})],
        "S4": [(decide_region(True, zero), "regions-first"),
               (decide_region(True, {**zero, "fisheye": 4}), "open:H:fisheye"),
               (decide_region(False, zero), "open:H0")],
        "S5": [(quiet(calm, mine, {10, 11}), []), (len(quiet(calm, mine, {10})), 1),
               (quiet(calm, mine + build, {10, 11}),
                ["xcodebuild: pid 77 /usr/bin/xcodebuild -scheme FrameJob"]),
               (quiet((False, "1", "AC Power"), [], {1}), ["powermode 1; drawing from AC Power"]),
               (quiet((False, "0", "Battery Power"), [], {1}),
                ["powermode 0; drawing from Battery Power"])],
        "S6": s6(),
        "S7": [(decide_door("preview:half", lonely), ("UNPAIRED", ["480x270 sdr/nil"])),
               (decide_door("frame", lonely), ("PASS", [])),
               (decide_sizes({(960, 540): {grey}}, 2)[0], False),
               (decide_sizes({(960, 540): {grey}, (480, 270): {grey}}, 3)[0], False),
               (decide_sizes({(960, 540): {grey}, (480, 270): {grey}}, 2)[0], True),
               (decide_sizes({(960, 540): {grey}, (480, 270): {other}}, 2)[0], False)],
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
    """Runs only the C rows and the family EXPECTED names; killed iff exactly its rows fail."""
    global MUTANT
    if name not in IN_JOB:
        MUTANT = name
        failed = run_selftest()
    else:
        trial = Trial(f"mutant-{name}", mutant=name)

        def body():
            trial.build()
            trial.translate()
            trial.launch(0)
            project = trial.filtered("sdr")
            project.job(raws=name == "size-of-draw")
            trial.frame_door(project)
            project.call("close_project")
            # A second process for `time-clock`; for `size-of-draw` a second size, which only a
            # smaller preview draws: the compositor draws every export at the canvas's size.
            if name != "stack-ignored":
                trial.stop()
                trial.launch(1)
                later_launch(trial, "sdr", 1)
            trial.stop()
            if name == "time-clock":
                trial.launch_rows("sdr")
            elif name == "size-of-draw":
                trial.size_row("sdr", 2)
            else:
                trial.copy_rows("sdr")
        # The family EXPECTED names, and no other row of the functions that score it.
        trial.only = {next(iter(EXPECTED[name])).split(":")[0]}
        guarded(trial, body)
        failed = {r["row"] for r in trial.rows if r["verdict"] == "FAIL"} | {
            f"broken: {why}" for why in trial.broken}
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
    for flag in ("--selftest", "--build", "--check", "--measure", "--clean"):
        mode.add_argument(flag, action="store_true")
    mode.add_argument("--mutant", choices=MUTANTS)
    parser.add_argument("--only", help="with --check: row names or prefixes, such as C,F,A:sdr,H")
    args = parser.parse_args()
    # Always the Debug app: its own defaults domain, never the owner's.
    os.environ["RC_PROOF_APP"] = "debug"
    only = None
    if args.only:
        only = {name.strip() for name in args.only.split(",") if name.strip()}
        unknown = sorted(name for name in only
                         if not any(f.startswith(name.split(":")[0]) for f in FAMILIES))
        if not args.check or unknown:
            parser.error(f"no such rows: {', '.join(unknown)} (families: {', '.join(FAMILIES)})"
                         if args.check else "--only goes with --check")
    if args.mutant:
        return run_mutant(args.mutant)
    if args.selftest:
        return 1 if run_selftest() else 0
    if args.clean:
        tree_copy.remove_tree(str(COPY))
        return 0
    if args.build:
        return run_build()
    return run_measure() if args.measure else run_check(only)


if __name__ == "__main__":
    sys.exit(main())
