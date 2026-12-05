#!/usr/bin/env python3
"""The stage-3d look spike: a Frame Job picture on a card in 3D, filmed by a
keyframed thin-lens camera with a key light, depth of field done two ways
(accumulated over the lens and gathered from a circle of confusion), bloom and
a film finish, in linear-light 16-bit float. For the owner's EYES: it writes
videos, pass pictures, a variants grid and GPU timings, and judges nothing by a
spec §11 rule. Its record is ST0's in `archive/stage-3d.md`, condensed in
`designs/adr/stage-3d.md`; how to run it is this folder's README.md.

    python3 tools/proof/stage3d_spike/stage3d_spike.py [--picture FILE] [--picture-scale 2]
        [--move FILE] [--size 1080|2160] [--run NAME]
        [--only build,video,passes,variants,timings,determinism]
        [--pass-frame 120] [--lens-samples 256] [--gather-taps 256]

Rows: B0 the metallib, B1 the binary; R1–R3 every file of video, passes and
variants exists and is non-empty; D1 one shot per method rendered in two
processes is byte-identical; V1 the final accumulated frame is not black; V2 the
focus read back from the rendered circle-of-confusion texture sits on the focus
point; V3 bloom off and strong differ; T the GPU timings, recorded, never a
failure. Exit 0 when no row is FAIL, else 1. Everything written is under
`tools/proof/work/stage3d_spike/` (gitignored). Every child runs under
`graphics_spike/bounded.py`.
"""

import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROOF = HERE.parent
ROOT = PROOF.parents[1]
sys.path.insert(0, str(PROOF))
sys.path.insert(0, str(PROOF / "graphics_spike"))
import bounded  # noqa: E402
import swift_build  # noqa: E402

WORK = PROOF / "work/stage3d_spike"
BUILD = WORK / "build"
SHADER = HERE / "Stage3D.metal"
MAIN = HERE / "stage3d_main.swift"
SOURCES = [HERE / "Stage3DStage.swift", HERE / "Stage3DRenderer.swift", HERE / "Stage3DOutput.swift"]
DEFAULT_PICTURE = ROOT / "docs/site/src/assets/screens/07-clip-graphic.window.dark.webp"
DEFAULT_MOVE = HERE / "default_move.json"
STEPS = ["build", "video", "passes", "variants", "timings", "determinism"]
SIZES = {1080: (1920, 1080), 2160: (3840, 2160)}

# The variants (step 9): three apertures per method, and bloom off / subtle / strong
# at the stage's f-number.
APERTURES = [1.4, 2.8, 8.0]
BLOOM_THRESHOLD = 0.5
BLOOM_SUBTLE = 0.12
BLOOM_STRONG = 0.4

# V2's bounds.
UV_TOLERANCE = 0.005
FOCUS_COC_MAX = 0.5
STAGE_MAX_COC_MIN = 4.0

# Timings (row T).
TIMING_SIZES = [[1920, 1080], [3840, 2160]]
TIMING_LENS = [32, 64, 128, 256]
TIMING_TAPS = [64, 128, 256]
WARMUP, SAMPLES = 3, 12

BUILD_WALL, VIDEO_WALL, STILLS_WALL, TIMINGS_WALL = 900, 3600, 900, 1800


def row(rows, name, outcome, detail):
    rows.append({"row": name, "outcome": outcome, "detail": detail})
    print(f"{name} {outcome}: {detail}", flush=True)


def build(rows):
    """B0 (metallib) and B1 (binary); answers (metallib, binary) or (None, None)."""
    BUILD.mkdir(parents=True, exist_ok=True)
    air, metallib = BUILD / "Stage3D.air", BUILD / "Stage3D.metallib"
    step = bounded.run(["xcrun", "-sdk", "macosx", "metal", "-c", str(SHADER), "-o", str(air)], 300,
                       env=bounded.child_env())
    if step["rc"] == 0 and not step["expired"]:
        step = bounded.run(["xcrun", "-sdk", "macosx", "metallib", str(air), "-o", str(metallib)], 300,
                           env=bounded.child_env())
    if step["expired"] or step["rc"] != 0 or not metallib.exists():
        diagnostics = [line for line in (step["stdout"] + step["stderr"]).splitlines() if "error" in line]
        row(rows, "B0", "FAIL", "the shader did not build: "
            + " | ".join(diagnostics[:8] or [(step["stderr"] or "expired")[-400:]]))
        return None, None
    row(rows, "B0", "PASS", f"{metallib.relative_to(ROOT)}")
    entry = BUILD / "main.swift"
    if not entry.exists() or entry.read_bytes() != MAIN.read_bytes():
        shutil.copyfile(MAIN, entry)
    binary = BUILD / "stage3d-spike"
    try:
        built = swift_build.build(sources=[*SOURCES, entry], output=binary, optimize=True,
                                  timeout=BUILD_WALL)
    except swift_build.SwiftBuildFailed as error:
        row(rows, "B1", "FAIL", "the binary did not build: " + " | ".join(error.diagnostics[:8]))
        return metallib, None
    row(rows, "B1", "PASS", ("reused " if built.reused else f"built in {built.seconds} s, ")
        + f"{binary.relative_to(ROOT)}")
    return metallib, binary


class Runner:
    def __init__(self, binary, base_job, run_dir):
        self.binary = binary
        self.base = base_job
        self.jobs = run_dir / "jobs"
        self.jobs.mkdir(parents=True, exist_ok=True)

    def __call__(self, name, wall, **job):
        """Answers (result, error)."""
        document = dict(self.base, **job)
        path = self.jobs / f"{name}.json"
        path.write_text(json.dumps(document, indent=1, sort_keys=True))
        ran = bounded.run([str(self.binary), str(path)], wall, env=bounded.child_env())
        if ran["expired"]:
            return None, f"ran past {wall} s and was killed"
        if ran["rc"] != 0:
            return None, (ran["stderr"].strip() or ran["stdout"].strip())[-600:] or f"exited {ran['rc']}"
        lines = [line for line in ran["stdout"].splitlines() if line.strip()]
        try:
            return json.loads(lines[-1]), None
        except (IndexError, ValueError) as error:
            return None, f"no JSON line: {error}: {ran['stdout'][-300:]}"


def nonempty(paths):
    missing = [str(p) for p in paths if not Path(p).exists() or Path(p).stat().st_size == 0]
    return missing


def score_files(rows, name, paths, what):
    missing = nonempty(paths)
    if missing:
        row(rows, name, "FAIL", f"{what}: missing or empty: {', '.join(missing)}")
    else:
        row(rows, name, "PASS", f"{what}: {len(paths)} files, all non-empty")


def variant_shots(frame):
    shots = []
    for method, prefix in (("accumulated", "accumulated"), ("gathered", "gathered")):
        for f in APERTURES:
            shots.append({"name": f"{prefix}-f{f:g}", "frame": frame, "method": method, "f_number": f})
    shots.append({"name": "bloom-off", "frame": frame, "method": "accumulated", "bloom_strength": 0.0})
    shots.append({"name": "bloom-subtle", "frame": frame, "method": "accumulated",
                  "bloom_strength": BLOOM_SUBTLE, "bloom_threshold": BLOOM_THRESHOLD})
    shots.append({"name": "bloom-strong", "frame": frame, "method": "accumulated",
                  "bloom_strength": BLOOM_STRONG, "bloom_threshold": BLOOM_THRESHOLD})
    return shots


def variant_label(shot):
    if shot["name"].startswith("bloom-"):
        strength = shot.get("bloom_strength", 0)
        return f"{shot['name']}: strength {strength:g}" + (
            f", threshold {shot['bloom_threshold']:g}" if "bloom_threshold" in shot else "")
    return f"{shot['method']}, f/{shot['f_number']:g}"


def score_v2(rows, shots, at_stage_f):
    failures, notes = [], []
    for shot in shots:
        name = shot["name"]
        values = (f"focus_px {shot.get('focus_px')}, focus_uv_at_px {shot.get('focus_uv_at_px')}, "
                  f"focus_coc_px {shot.get('focus_coc_px')}, max_coc_px {shot.get('max_coc_px')}; "
                  f"expected uv {shot.get('focus_uv')}")
        if shot.get("focus_px") is None:
            failures.append(f"{name}: the focus point is off the picture at frame {shot.get('frame')} ({values})")
            continue
        uv, expected = shot["focus_uv_at_px"], shot["focus_uv"]
        problems = []
        if any(abs(a - b) > UV_TOLERANCE for a, b in zip(uv, expected)):
            problems.append(f"uv off by more than {UV_TOLERANCE}")
        if shot["focus_coc_px"] > FOCUS_COC_MAX:
            problems.append(f"focus_coc_px > {FOCUS_COC_MAX}")
        if name in at_stage_f and shot["max_coc_px"] < STAGE_MAX_COC_MIN:
            problems.append(f"max_coc_px < {STAGE_MAX_COC_MIN}")
        if problems:
            failures.append(f"{name}: {', '.join(problems)} ({values})")
        else:
            notes.append(f"{name} {shot['focus_px']} r {shot['focus_coc_px']} max {shot['max_coc_px']}")
    if failures:
        row(rows, "V2", "FAIL", "; ".join(failures))
    else:
        row(rows, "V2", "PASS", "; ".join(notes))


def host():
    mode = bounded.run(["pmset", "-g"], 30)
    batt = bounded.run(["pmset", "-g", "batt"], 30)
    powermode = next((line.split()[-1] for line in mode["stdout"].splitlines()
                      if line.strip().startswith("powermode")), "unknown")
    first = batt["stdout"].splitlines()[0] if batt["stdout"].strip() else ""
    source = first.split("'")[1] if first.count("'") >= 2 else first.strip() or "unknown"
    return {"powermode": powermode, "power_source": source}


def timing_table(timings):
    sizes = sorted({t["size"] for t in timings}, key=lambda s: int(s.split("x")[0]))
    frames = sorted({t["frame"] for t in timings})
    configs = []
    for t in timings:
        if t["config"] not in configs:
            configs.append(t["config"])
    lines = ["| config | " + " | ".join(f"{s} f{f}" for s in sizes for f in frames) + " |",
             "|---|" + "---|" * (len(sizes) * len(frames))]
    index = {(t["size"], t["frame"], t["config"]): t for t in timings}
    for c in configs:
        cells = []
        for s in sizes:
            for f in frames:
                t = index.get((s, f, c))
                cells.append(f"{t['median_ms']:.2f} ({t['min_ms']:.2f}–{t['max_ms']:.2f})" if t else "")
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


WHAT = {
    "move-accumulated.mov": "the default move with the accumulated depth of field (the ground truth)",
    "move-gathered.mov": "the same move with the gathered depth of field (the reference's way)",
    "move-compare.mov": "accumulated left, gathered right, frame for frame",
    "passes.png": "the nine pass pictures on one sheet",
    "passes/scene.png": "the pinhole scene in linear light, shown through exposure and the sRGB encode",
    "passes/depth.png": "view depth as grey, near white, between the card's nearest and farthest visible depth",
    "passes/coc.png": "the circle of confusion read from the coc texture, r ÷ the cap",
    "passes/gathered.png": "the gathered depth of field before bloom and the finish",
    "passes/accumulated.png": "the accumulated depth of field before bloom and the finish",
    "passes/difference.png": "|accumulated − gathered| × 8: where the gather departs from the truth (edges, the far blur)",
    "passes/bloom.png": "blur(T) alone, the bloom before it is mixed",
    "passes/final-accumulated.png": "the finished frame, accumulated",
    "passes/final-gathered.png": "the finished frame, gathered",
    "variants.png": "rows: accumulated at f/1.4, f/2.8, f/8; gathered at the same; bloom off, subtle, strong",
    "timings.json": "GPU milliseconds per pass, per size and frame",
    "result.json": "every row and every binary result",
    "stage.json": "the stage this run used",
}


def write_summary(run_dir, args, stage, rows, results, timings_doc):
    lines = [f"# stage-3d look spike — run `{run_dir.name}`", "",
             f"Picture `{args.picture}` (scale {args.picture_scale}), move `{args.move}`, "
             f"{SIZES[args.size][0]} × {SIZES[args.size][1]}, pass frame {args.pass_frame}, "
             f"{args.lens_samples} lens samples, {args.gather_taps} gather taps.", "",
             "## Rows", ""]
    for r in rows:
        lines.append(f"- **{r['row']} {r['outcome']}** — {r['detail']}")
    lines += ["", "## Files", ""]
    for path in sorted(p for p in run_dir.rglob("*") if p.is_file() and "jobs" not in p.parts):
        rel = path.relative_to(run_dir).as_posix()
        what = WHAT.get(rel) or (f"variant `{path.stem}` at frame {args.pass_frame}"
                                 if rel.startswith("variants/") else
                                 "a determinism shot" if rel.startswith("determinism/") else "")
        lines.append(f"- `{rel}` — {what}")
    passes = results.get("passes")
    if passes:
        d = passes["difference"]
        lines += ["", "## Accumulated against gathered", "",
                  f"Linear |accumulated − gathered| over rgb at frame {args.pass_frame}: mean {d['mean_abs']}, "
                  f"max {d['max_abs']}. Depth on the card: {passes['depth_mm'][0]}–{passes['depth_mm'][1]} mm."]
    lines += ["", "## The stage", "", "```json", json.dumps(stage, indent=1), "```"]
    if timings_doc:
        h = timings_doc["host"]
        lines += ["", "## GPU timings (ms: median (min–max) of "
                  f"{SAMPLES} after {WARMUP} warm-up)", "",
                  f"Host: {timings_doc['device']}, powermode {h['powermode']}, {h['power_source']}. "
                  "`accumulated-n` is n lens draws and the resolve; `scene` the pinhole pass and its mips; "
                  "`gather-k` the coc, tile, dilate and gather passes with k taps; `bloom` the "
                  "prefilter, down and up chain; `finish` the finish.", "",
                  timing_table(timings_doc["timings"])]
    (run_dir / "summary.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--picture", default=str(DEFAULT_PICTURE))
    parser.add_argument("--picture-scale", type=float, default=2.0)
    parser.add_argument("--move", default=str(DEFAULT_MOVE))
    parser.add_argument("--size", type=int, choices=sorted(SIZES), default=1080)
    parser.add_argument("--run", default=datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    parser.add_argument("--only", default=",".join(STEPS))
    parser.add_argument("--pass-frame", type=int, default=120)
    parser.add_argument("--lens-samples", type=int, default=256)
    parser.add_argument("--gather-taps", type=int, default=256)
    args = parser.parse_args()
    steps = [s.strip() for s in args.only.split(",") if s.strip()]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        parser.error(f"no such step: {', '.join(unknown)} (steps: {', '.join(STEPS)})")
    args.picture = str(Path(args.picture).resolve())
    args.move = str(Path(args.move).resolve())

    run_dir = WORK / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    stage = json.loads(Path(args.move).read_text())
    (run_dir / "stage.json").write_text(json.dumps(stage, indent=1) + "\n")
    frames = round(stage["fps"] * stage["seconds"])

    rows, results, timings_doc = [], {}, None
    metallib, binary = build(rows)
    if binary is not None:
        width, height = SIZES[args.size]
        run = Runner(binary, {"metallib": str(metallib), "picture": args.picture,
                              "picture_scale": args.picture_scale, "stage": str(run_dir / "stage.json"),
                              "width": width, "height": height, "out": str(run_dir),
                              "lens_samples": args.lens_samples, "gather_taps": args.gather_taps}, run_dir)

        if "video" in steps:
            result, error = run("video", VIDEO_WALL, mode="video")
            names = ["move-accumulated.mov", "move-gathered.mov"] + (
                ["move-compare.mov"] if args.size == 1080 else [])
            if error:
                row(rows, "R1", "FAIL", f"the video run failed: {error}")
            else:
                results["video"] = result
                score_files(rows, "R1", [run_dir / n for n in names], f"video ({result['frames']} frames)")

        if "passes" in steps:
            result, error = run("passes", STILLS_WALL, mode="passes", frame=args.pass_frame)
            names = ["scene", "depth", "coc", "gathered", "accumulated", "difference", "bloom",
                     "final-accumulated", "final-gathered"]
            if error:
                row(rows, "R2", "FAIL", f"the passes run failed: {error}")
                row(rows, "V1", "FAIL", "no passes to read")
            else:
                results["passes"] = result
                score_files(rows, "R2", [run_dir / "passes" / f"{n}.png" for n in names]
                            + [run_dir / "passes.png"], "passes")
                final = next(s for s in result["shots"] if s["name"] == "final-accumulated")
                luma = final["mean_luma"]
                row(rows, "V1", "PASS" if luma >= 0.02 else "FAIL",
                    f"final-accumulated mean luma {luma} (≥ 0.02)")

        if "variants" in steps:
            shots = variant_shots(args.pass_frame)
            result, error = run("variants", STILLS_WALL, mode="stills", shots=shots,
                                out=str(run_dir / "variants"))
            if error:
                row(rows, "R3", "FAIL", f"the variants run failed: {error}")
                row(rows, "V2", "FAIL", "no variants to read")
                row(rows, "V3", "FAIL", "no variants to read")
            else:
                sheet, sheet_error = run("variants-sheet", STILLS_WALL, mode="sheet", columns=3, cell_width=640,
                                         png=str(run_dir / "variants.png"),
                                         cells=[{"png": str(run_dir / "variants" / f"{s['name']}.png"),
                                                 "label": variant_label(s)} for s in shots])
                results["variants"] = result
                if sheet_error:
                    row(rows, "R3", "FAIL", f"the variants sheet failed: {sheet_error}")
                else:
                    score_files(rows, "R3", [run_dir / "variants" / f"{s['name']}.png" for s in shots]
                                + [run_dir / "variants.png"], "variants")
                score_v2(rows, result["shots"], {"bloom-off", "bloom-subtle", "bloom-strong"})
                by_name = {s["name"]: s for s in result["shots"]}
                off, strong = by_name["bloom-off"]["sha256"], by_name["bloom-strong"]["sha256"]
                row(rows, "V3", "PASS" if off != strong else "FAIL",
                    f"bloom-off {off[:12]} against bloom-strong {strong[:12]}")

        if "timings" in steps:
            result, error = run("timings", TIMINGS_WALL, mode="timings", sizes=TIMING_SIZES,
                                frames=[0, args.pass_frame, frames - 1], warmup=WARMUP, samples=SAMPLES,
                                lens_counts=TIMING_LENS, tap_counts=TIMING_TAPS)
            if error:
                row(rows, "T", "FAIL", f"the timings run failed: {error}")
            else:
                timings_doc = {"device": result["device"], "host": host(), "warmup": WARMUP,
                               "samples": SAMPLES, "timings": result["timings"]}
                (run_dir / "timings.json").write_text(json.dumps(timings_doc, indent=1) + "\n")
                results["timings"] = timings_doc
                medians = {(t["size"], t["config"]): t["median_ms"] for t in result["timings"]
                           if t["frame"] == args.pass_frame}
                row(rows, "T", "RECORD",
                    f"{result['device']}, powermode {timings_doc['host']['powermode']}, "
                    f"{timings_doc['host']['power_source']}; at frame {args.pass_frame}: "
                    + ", ".join(f"{s} {c} {m} ms" for (s, c), m in medians.items()
                                if c in ("accumulated-256", "gather-256", "bloom", "finish")))

        if "determinism" in steps:
            shots = [{"name": "accumulated", "frame": args.pass_frame, "method": "accumulated"},
                     {"name": "gathered", "frame": args.pass_frame, "method": "gathered"}]
            first, e1 = run("determinism-a", STILLS_WALL, mode="stills", shots=shots,
                            out=str(run_dir / "determinism/a"))
            second, e2 = run("determinism-b", STILLS_WALL, mode="stills", shots=shots,
                             out=str(run_dir / "determinism/b"))
            if e1 or e2:
                row(rows, "D1", "FAIL", f"a determinism run failed: {e1 or e2}")
            else:
                results["determinism"] = [first, second]
                pairs = [(a["name"], a["sha256"], b["sha256"]) for a, b in zip(first["shots"], second["shots"])]
                same = all(x == y for _, x, y in pairs)
                row(rows, "D1", "PASS" if same else "FAIL",
                    "; ".join(f"{n} {x[:16]}" + ("" if x == y else f" ≠ {y[:16]}") for n, x, y in pairs))

    failed = any(r["outcome"] == "FAIL" for r in rows)
    (run_dir / "result.json").write_text(json.dumps(
        {"run": args.run, "args": vars(args), "rows": rows, "results": results}, indent=1) + "\n")
    write_summary(run_dir, args, stage, rows, results, timings_doc)
    print(f"stage3d_spike: {run_dir.relative_to(ROOT)} — {'FAIL' if failed else 'PASS'}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
