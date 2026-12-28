#!/usr/bin/env python3
"""Road map "creator-jobs" CO-S1's S-KEY1 rows and CO-S3 (#439).

    python3 tools/proof/cutout_spike/skey1_spike.py [--only make,masks,speed,edge]
                                                    [--build-only] [--selftest]

S-KEY1 is the owner's green-screen recording (`samples/README.md`); `skey1.py` keys it and
puts the person over three backgrounds, so every composite's truth is exact. Rules: the road
map's CO-S1 and CO-S3, their hashes checked first (`rule.check_rule`), decided by
`deciders.s1_keyed` and `deciders.s3_rule`. Needs numpy.

**What the rules leave open, and how it is settled here:**
- **J** is each frame's IoU of mask > 0.5 against truth > 0.5 at 1920 × 1080, and **B** each
  frame's mean |mask − truth| over the 8 px band round the truth's edge, in 0…1; each is then
  averaged over the frames of all three composites. The mask is drawn as the compositor reads
  it (bilinear, stretched over the picture). CO-S1's B is the mask's own; CO-S3's is the
  coverage after the remap, since the remap is what r0 is.
- **Flicker** is the mean absolute difference of consecutive masks, over the whole mask, in
  levels of 255, on the still segment; the truth's own is printed beside it.
- **(b) is owed**: S-KEY1 has no gesturing segment yet. The rate stays every frame.
- **(e)** compares Standard on the 4K composites read at 4K and at a long side of 1920.
- **(f)** compares Standard on the 1080p composites and on their twins stored a quarter turn
  round and tagged to display alike, through the app's own reader (`mask_frames.swift`).
- **Speed** is `mask_speed job` on the `screen` composite at 1080p, and at 4K for Standard
  alone (no rule reads another candidate there), pinned to the GPU (spec §11 CO-11), alone on the machine, the candidates interleaved, three runs.
- **CO-S3's parameters** are chosen on every twelfth frame, by the lowest B over the grids
  below, and judged on the other frames only. Edge and Feather are at the app's defaults for
  every candidate. r2 is tuned, judged and timed in each of its three forms (the filtered
  mask, its coefficients, its coefficients from a grey guide), and the rule reads all three.

**What changed after a score was seen** (none of it changes a B already judged): the key's
`LOW` and `HIGH` were calibrated after a first run with a softer key (r0 0.162, r1 0.158, r2
0.110), and r1's and r2's grids widened because two settings sat at a corner; the first r2 cost
2.73 ms at 1080p, over the bound, written with 32-bit textures and one read a texel, and was
made cheaper with its B unchanged (0.0535 to 0.0534); the grey guide was added then; and the
decider stopped answering r1 where the rule's text answers nothing.

Results: `tools/proof/work/creator_spike/CO-S1-SKEY1/results.json` and `CO-S3/results.json`.
Exit 0: every row answered; 1: an instrument failure or a changed rule; 2: not performed
(S-KEY1, numpy, the staticlib or the codecs' stamp missing).
"""

import argparse
import hashlib
import inspect
import json
import shutil
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "creator_spike")]
import cutout_spike  # noqa: E402
import deciders  # noqa: E402
import rule  # noqa: E402
import swift_build  # noqa: E402

try:
    import numpy as np
    import skey1
except ImportError:
    np = skey1 = None

ROOT = HERE.parents[2]
WORK = ROOT / "tools/proof/work/skey1"
BIN = WORK / "bin"
MASKS = WORK / "masks"
DEVICE = "gpu"
STANDARD = deciders.STANDARD
CANDIDATES = cutout_spike.CANDIDATES
RUNS = 3
TUNE = 12
FORMS = ("r2m", "r2c", "r2g")
GRID = {
    "r0": ["r0:0:0"],
    "r1": [f"r1:{s}:{c}" for s in (0.5, 0.7, 1.0, 1.5) for c in (0.03, 0.06, 0.1, 0.2, 0.4)],
    **{k: [f"{k}:{r}:{e}" for r in (2, 4, 8, 16, 24, 32) for e in ("1e-4", "1e-3", "1e-2", "1e-1")]
       for k in FORMS},
}
# Recorded beside the rule's rows, never read by it: the bare mask, r0's own controls, and a
# control that blurs as r2 does but follows no edge (an eps no variance reaches).
BESIDE = ["raw", "r0:-0.25:0", "r0:0.25:0", "r0:0:0.5", "r0:0:1", "r2m:2:1e3", "r2m:8:1e3"]
log = cutout_spike.log
Failure = cutout_spike.Failure


def build(name, sources, extra=(), defines=()):
    folder = BIN / name
    folder.mkdir(parents=True, exist_ok=True)
    entry = folder / "main.swift"
    shutil.copyfile(HERE / f"{name}.swift", entry)
    for path in extra:
        shutil.copyfile(path, folder / path.name)
    try:
        swift_build.build(sources=[*sources, entry], output=folder / name, optimize=True,
                          defines=list(defines))
    except swift_build.SwiftBuildFailed as failed:
        raise Failure(f"{name} did not build: " + "; ".join(failed.diagnostics[:8])) from failed
    return folder / name


def builds():
    return {"mask_frames": build("mask_frames", swift_build.app_sources(),
                                 defines=["FRAMEJOB_DEV_TOOLS"]),
            "edge_probe": build("edge_probe", [], [HERE / "edge_probe.metal"]),
            "mask_speed": cutout_spike.build_mask_speed()}


# MARK: - Masks and their scores

def mask_path(movie, candidate, size):
    return MASKS / f"{movie}-{candidate}-{size}.raw"


def dump(binary, movie, candidate, size):
    """One candidate's masks of one composite, kept while neither input has changed (of a
    candidate that is not Standard, only its scores)."""
    out = mask_path(movie, candidate, size)
    note, source = out.with_suffix(".json"), skey1.MEDIA / f"{movie}.mov"
    stamp = [source.stat().st_mtime_ns, source.stat().st_size, cutout_spike.sha256(binary)]
    if note.exists():
        kept = json.loads(note.read_text())
        if kept["stamp"] == stamp and (out.exists() or kept.get("row_key") == score_key()):
            return kept
    note.unlink(missing_ok=True)
    answer = cutout_spike.run_probe(binary, [str(source), candidate, size, DEVICE, str(out)],
                                    timeout=1800)
    if answer["frames"] != skey1.FRAMES or answer["device"] != DEVICE:
        raise Failure(f"{movie} {candidate}: {answer}")
    answer["stamp"] = stamp
    note.write_text(json.dumps(answer))
    return answer


def planes(name):
    return np.memmap(skey1.MEDIA / name, np.uint8, "r",
                     shape=(skey1.FRAMES, skey1.H, skey1.W))


def reading(n, m):
    """A bilinear, clamped texture read of `m` texels at `n` pixels: indices and the weight."""
    t = (np.arange(n, dtype=np.float32) + 0.5) * m / n - 0.5
    low = np.floor(t).astype(int)
    return np.clip(low, 0, m - 1), np.clip(low + 1, 0, m - 1), t - low


def drawn(mask):
    """`mask` (uint8, any size) as the compositor's sampler draws it at 1920 × 1080, 0…255."""
    y0, y1, fy = reading(skey1.H, mask.shape[0])
    x0, x1, fx = reading(skey1.W, mask.shape[1])
    m = mask.astype(np.float32)
    rows = m[y0] * (1 - fy[:, None]) + m[y1] * fy[:, None]
    return rows[:, x0] * (1 - fx) + rows[:, x1] * fx


def score_part(task):
    path, w, h, start, stop = task
    masks = np.memmap(path, np.uint8, "r", shape=(skey1.FRAMES, h, w))
    truth, band = planes("truth.raw"), planes("band.raw")
    rows = []
    for n in range(start, stop):
        m, t = drawn(masks[n]), truth[n]
        inside, want = m > 127.5, t > 127
        either = (inside | want).sum()
        edge = band[n] > 0
        flick = float(np.abs(masks[n].astype(np.int16) - masks[n - 1]).mean()) if n else -1.0
        rows.append((float((inside & want).sum() / either) if either else -1.0,
                     float(np.abs(m[edge] - t[edge]).mean() / 255) if edge.any() else -1.0,
                     flick))
    return rows


def score(pool, path, w, h, segments):
    """{j, b, flicker, by_segment, scored}: the frame means over a composite. A frame with no
    truth edge is left out of B and J and counted."""
    step = 50
    parts = pool.map(score_part, [(str(path), w, h, i, min(i + step, skey1.FRAMES))
                                  for i in range(0, skey1.FRAMES, step)])
    rows = np.array([r for part in parts for r in part])
    names = np.array(segments)
    ok = (rows[:, 0] >= 0) & (rows[:, 1] >= 0)
    still = (names == "still") & (np.r_[False, names[1:] == names[:-1]])
    return {"j": float(rows[ok, 0].mean()), "b": float(rows[ok, 1].mean()),
            "flicker": float(rows[still, 2].mean()), "scored": int(ok.sum()),
            "j_worst": float(rows[ok, 0].min()),
            "by_segment": {s: {"j": float(rows[ok & (names == s), 0].mean()),
                               "b": float(rows[ok & (names == s), 1].mean())}
                           for s in dict.fromkeys(segments)}}


def score_key():
    """What a stored score depends on besides its masks."""
    code = "".join(inspect.getsource(f) for f in (reading, drawn, score_part, score))
    return hashlib.sha256((code + skey1.recipe()).encode()).hexdigest()


def mean_of(rows, key):
    return statistics.fmean(r[key] for r in rows.values())


def masks_rows(binaries, segments):
    """Every (composite, candidate, read size) the rules read, dumped then scored."""
    MASKS.mkdir(parents=True, exist_ok=True)
    wanted = [(f"{b}_1080", c, "source") for c in CANDIDATES for b in skey1.BACKGROUNDS]
    wanted += [(f"{b}_4k", STANDARD, s) for s in ("source", "1920") for b in skey1.BACKGROUNDS]
    wanted += [(f"{b}_turned", STANDARD, "source") for b in skey1.BACKGROUNDS]
    out = {}
    # Three at a time: the decode, the GPU and the copy overlap, and no speed is read here.
    with ThreadPoolExecutor(3) as lanes, ProcessPoolExecutor(9) as pool:
        jobs = [(w, lanes.submit(dump, binaries["mask_frames"], *w)) for w in wanted]
        for (movie, candidate, size), job in jobs:
            made = job.result()
            path = mask_path(movie, candidate, size)
            row = made["row"] if made.get("row_key") == score_key() else None
            if row is None:
                row = score(pool, path, made["mask_w"], made["mask_h"], segments)
                made.update({"row": dict(row), "row_key": score_key()})
                path.with_suffix(".json").write_text(json.dumps(made))
            row.update({k: made[k] for k in ("mask_w", "mask_h", "read_w", "read_h", "revision",
                                             "empty")})
            out[f"{movie}/{candidate}/{size}"] = row
            log(f"CO-S1 {movie} {candidate} {size}: J {row['j']:.4f} (worst {row['j_worst']:.3f}) "
                f"B {row['b']:.4f} flicker {row['flicker']:.3f}, mask {row['mask_w']}x"
                f"{row['mask_h']}")
            if candidate != STANDARD:  # gigabytes, and no later row reads them
                path.unlink(missing_ok=True)
    return out


def truth_flicker(segments):
    truth = planes("truth.raw")
    still = [n for n in range(1, skey1.FRAMES)
             if segments[n] == segments[n - 1] == "still"]
    return float(np.mean([np.abs(truth[n].astype(np.int16) - truth[n - 1]).mean()
                          for n in still[::3]]))


def speed_rows(binary):
    """Realtime factors at every frame, the candidates interleaved, the median of `RUNS`."""
    jobs = [("1080", c, "source") for c in CANDIDATES] \
        + [("4k", STANDARD, s) for s in ("source", "1920")]
    runs = {}
    for _ in range(RUNS):
        for size, candidate, read in jobs:
            answer = cutout_spike.run_probe(
                binary, ["job", str(skey1.movie("screen", size)), candidate, "every", read,
                         DEVICE], timeout=1800)
            runs.setdefault(f"{size}/{candidate}/{read}", []).append(answer["realtime"])
    out = {k: {"realtime": statistics.median(v), "runs": v} for k, v in runs.items()}
    for key, row in out.items():
        log(f"CO-S1 speed {key}: {row['realtime']:.2f}x "
            f"({', '.join(f'{v:.2f}' for v in row['runs'])})")
    return out


def s1(scores, speeds, flicker):
    """The rows CO-S1's rule reads, and its verdict."""
    def at(kind, candidate, size):
        return {b: scores[f"{b}_{kind}/{candidate}/{size}"] for b in skey1.BACKGROUNDS}
    table = {}
    for name in CANDIDATES:
        rows = at("1080", name, "source")
        table[name] = {k: mean_of(rows, k) for k in ("j", "b", "flicker")}
        table[name]["realtime_1080"] = speeds[f"1080/{name}/source"]["realtime"]
    read = {s: {k: mean_of(at("4k", STANDARD, s), k) for k in ("j", "b")}
            for s in ("source", "1920")}
    turned = {"j": mean_of(at("turned", STANDARD, "source"), "j"),
              "j_unrotated": table[STANDARD]["j"]}
    rows = {"candidates": table, "read": read, "turned": turned, "truth_flicker": flicker}
    verdict = deciders.s1_keyed(rows)
    line = (f"VERDICT CO-S1 standard={verdict['standard']} best={verdict['best']} "
            f"lowest_b={verdict.get('lowest_b')} gain={verdict.get('gain', 0) * 100:.1f}% "
            f"out={verdict['out'] or 'none'} read_size={verdict['read_size']} "
            f"rotation={verdict['rotation']} rate=owed")
    return rows, verdict, line


# MARK: - CO-S3

def quality(binary, name, variants, stride, tag):
    note = json.loads(mask_path(f"{name}_1080", STANDARD, "source").with_suffix(
        ".json").read_text())
    movie = skey1.movie(name, "1080").stat()
    if note["stamp"][:2] != [movie.st_mtime_ns, movie.st_size]:
        raise Failure(f"{name}'s masks are not this composite's: --only masks first")
    out = WORK / f"edge-{tag}-{name}.json"
    cutout_spike.run_probe(binary, [
        "quality", str(skey1.movie(name, "1080")),
        str(mask_path(f"{name}_1080", STANDARD, "source")), str(note["mask_w"]),
        str(note["mask_h"]), str(skey1.MEDIA / "truth.raw"), str(skey1.MEDIA / "band.raw"),
        str(stride), "0", str(out), *variants])
    return json.loads(out.read_text())


def frame_mean(answers, variant, keep, key="b"):
    """A variant's mean over the kept frames of every composite, each composite counted once."""
    means = []
    for answer in answers.values():
        values = [v for n, v in zip(answer["frames"], answer["rows"][variant][key])
                  if keep(n) and v >= 0]
        means.append(statistics.fmean(values))
    return statistics.fmean(means), means


def edge_rows(binary, segments):
    names = [v for group in GRID.values() for v in group]
    with ThreadPoolExecutor(3) as lanes:
        tuned = dict(zip(skey1.BACKGROUNDS, lanes.map(
            lambda b: quality(binary, b, names, TUNE, "tune"), skey1.BACKGROUNDS)))
    grid = {v: frame_mean(tuned, v, lambda n: True)[0] for v in names}
    chosen = {k: min(group, key=lambda v: grid[v]) for k, group in GRID.items()}
    log("CO-S3 tuned on every twelfth frame: "
        + ", ".join(f"{k} {v} {grid[v]:.4f}" for k, v in chosen.items()))
    judged_names = [*chosen.values(), *BESIDE]
    with ThreadPoolExecutor(3) as lanes:
        judged = dict(zip(skey1.BACKGROUNDS, lanes.map(
            lambda b: quality(binary, b, judged_names, 1, "judge"), skey1.BACKGROUNDS)))
    rows = {}
    shimmer = {name: frame_mean(judged, name, lambda n: segments[n] == "still", "s")[0]
               for name in [*judged_names, "truth"]}
    log("CO-S3 shimmer on the still segment (no rule): "
        + ", ".join(f"{k} {v:.4f}" for k, v in shimmer.items()))
    for name in judged_names:
        b, by = frame_mean(judged, name, lambda n: n % TUNE)
        rows[name] = {
            "b": b, "j": frame_mean(judged, name, lambda n: n % TUNE, "j")[0],
            "shimmer": shimmer[name], "shimmer_truth": shimmer["truth"],
            "by_background": dict(zip(skey1.BACKGROUNDS, by)),
            "by_segment": {s: frame_mean(judged, name,
                                         lambda n, s=s: n % TUNE and segments[n] == s)[0]
                           for s in dict.fromkeys(segments)}}
        log(f"CO-S3 {name}: B {b:.4f} J {rows[name]['j']:.4f} "
            f"{ {k: round(v, 4) for k, v in rows[name]['by_background'].items()} } "
            f"{ {k: round(v, 4) for k, v in rows[name]['by_segment'].items()} }")
    # Every frame's B, by composite: `co4_proof.py` E1 holds the app's own edge to these.
    per_frame = {k: {b: judged[b]["rows"][chosen[k]]["b"] for b in skey1.BACKGROUNDS}
                 for k in chosen}
    return grid, chosen, rows, per_frame


def edge_cost(binary, chosen):
    """Milliseconds a frame, 200 frames a sample, three interleaved runs, their median."""
    variants = list(chosen.values())
    out = {}
    note = json.loads(mask_path("screen_1080", STANDARD, "source").with_suffix(
        ".json").read_text())
    for size, (w, h) in (("1080", (1920, 1080)), ("4k", (3840, 2160))):
        path = WORK / f"edge-cost-{size}.json"
        cutout_spike.run_probe(binary, [
            "cost", str(skey1.movie("screen", size)),
            str(mask_path("screen_1080", STANDARD, "source")), str(note["mask_w"]),
            str(note["mask_h"]), str(w), str(h), "200", str(RUNS), str(path), *variants])
        rows = json.loads(path.read_text())["rows"]
        out[size] = {k: {"ms": statistics.median(rows[v]), "runs": rows[v]}
                     for k, v in chosen.items()}
        log(f"CO-S3 cost {size}: " + ", ".join(
            f"{k} {v['ms']:.3f} ms ({', '.join(f'{r:.3f}' for r in v['runs'])})"
            for k, v in out[size].items()))
    return out


def s3(binary, segments):
    grid, chosen, rows, per_frame = edge_rows(binary, segments)
    cost = edge_cost(binary, chosen)
    b = {k: rows[v]["b"] for k, v in chosen.items()}
    extra = {k: {s: cost[s][k]["ms"] - cost[s]["r0"]["ms"] for s in ("1080", "4k")}
             for k in chosen if k != "r0"}
    verdict = deciders.s3_rule(b, extra)
    line = (f"VERDICT CO-S3 ships={verdict['ships']} "
            + " ".join(f"{k}={chosen[k]}:B={b[k]:.4f}" for k in b)
            + " " + " ".join(f"{k}_ms=+{extra[k]['1080']:.3f}@1080,+{extra[k]['4k']:.3f}@4k"
                             for k in extra) + f" filed={verdict['file']}")
    return {"grid": grid, "chosen": chosen, "rows": rows, "per_frame": per_frame, "cost": cost, "extra_ms": extra,
            "b": b, "verdict": verdict, "verdict_line": line}, line


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="make,masks,speed,edge")
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return 1 if deciders.selftest() else 0
    only = set(args.only.split(","))
    missing = [str(p) for p in (cutout_spike.LIBRARY, cutout_spike.CODEC_STAMP)
               if not p.exists()]
    if np is None:
        missing.append("numpy")
    elif not skey1.SOURCE.exists():
        missing.append(str(skey1.SOURCE))
    if missing:
        print(f"NOT PERFORMED: {', '.join(missing)} missing")
        return 2
    for spike in ("CO-S1", "CO-S3"):
        if not rule.check_rule(spike)[2]:
            print(f"RULE CHANGED {spike}")
            return 1
    started, lines = time.monotonic(), []
    try:
        binaries = builds()
        if args.build_only:
            return 0
        if "make" in only and not skey1.made():
            log("making the composites and their truth")
            skey1.make()
        if not skey1.made():
            raise Failure("the composites are not made: --only make")
        segments = skey1.segment_of()
        kept = WORK / "scores.json"
        if "masks" in only:
            scores = {"rows": masks_rows(binaries, segments),
                      "truth_flicker": truth_flicker(segments)}
            kept.write_text(json.dumps(scores))
        if "speed" in only:
            speeds = speed_rows(binaries["mask_speed"])
            (WORK / "speeds.json").write_text(json.dumps(speeds))
        if only & {"masks", "speed"} and kept.exists() and (WORK / "speeds.json").exists():
            scores = json.loads(kept.read_text())
            speeds = json.loads((WORK / "speeds.json").read_text())
            rows, verdict, line = s1(scores["rows"], speeds, scores["truth_flicker"])
            rule.write_results("CO-S1", {
                "sources": skey1.SEGMENTS, "scores": scores["rows"], "speeds": speeds, **rows,
                "verdict": verdict, "verdict_line": line, "device_pinned": DEVICE,
                "owed": ["(b): S-KEY1 has no gesturing segment"]}, folder="CO-S1-SKEY1")
            lines.append(line)
        if "edge" in only:
            results, line = s3(binaries["edge_probe"], segments)
            rule.write_results("CO-S3", {"sources": skey1.SEGMENTS, **results})
            lines.append(line)
    except Failure as failure:
        print(f"FAIL {failure}")
        return 1
    log(f"{time.monotonic() - started:.0f} s")
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
