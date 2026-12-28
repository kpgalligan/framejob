#!/usr/bin/env python3
"""Road map "creator-jobs" CO4 — the cutout's edges: the documented amount on canned masks, and
the app's own edge on S-KEY1's keyed composites (spec §11 CO-40…CO-46).

    python3 tools/proof/co4_proof.py [--only B0,E4,…] [--mutant NAME] [--app PATH]

The edge is a guided filter over the mask (`CutoutGuide.swift`, CO-44) and then r0, CO-27's
smoothstep remap in `cutoutCover`. This proof holds Edge to its documented amount (CO-40): at
Feather 0 the outline lies where the mask is m½(e) — `0.5 − 0.5·e` for |e| ≤ 0.5,
`0.375 − 0.25·e` above, `0.625 − 0.25·e` below — so on a mask edge rising over R display
pixels Edge ±1 moves it 3R/8.

**Probe row** (`co2a_probe.swift`, built exactly as `co2a_proof.probe_rows` builds it: every
`app/Sources` file but `main.swift`, `cutout_spike/mask_track_writer.swift`, the probe as
`main.swift`, `FRAMEJOB_DEV_TOOLS`, through `swift_build.py`, into `WORK/probe`):
- B0 the probe builds. A failed build is a scored FAIL of B0 and of every app row, since the
  canned packs are the probe's.

**S-KEY1's rows** (printed `SKIP <row> <reason>` while the owner's recording,
`tools/proof/media/creator/S-KEY1/source.mov`, is absent; a scored FAIL naming the command when it is
there and `skey1_spike.py` has not made its composites and CO-S3's results), in one launch, no
flags. `KEYED` frames of each composite, spread over its three segments, drawn at scale 1 on a
1920 × 1080 transparent canvas with masks the app makes itself:
- E1 the app's B — the mean |alpha − truth| over the 8 px band round the truth's edge — within
  10 % of CO-S3's for the edge the app draws (`SHIPPED`) on the same frames, averaged over all of
  them, and within 1 % on every frame: the average alone passes with no remap at all, because the
  composites' errors cancel. The edge drawn must be the one CO-S3 picked.
- E2 the same frames in an HLG project: B within 2 % of the SDR project's, and the two alphas
  within one level of each other over each frame's band, on average.
- E3 playback keeps up: over 6 s `play_preview` composes with the cutout at least 99 % of the
  fewest frames it composes without, the median of five interleaved plays; and the cutout is
  drawn, every tick two short plays share having another picture. CO-S3's cost bound is its own
  measurement (`skey1_spike.py`), since a frame's 33 ms hide a millisecond.

- E5 a clip drawn at a quarter of the canvas, where the picture is sampled one pixel in four: B
  against the truth averaged down no worse than the bare mask's through r0, computed here from
  `skey1_spike.py`'s kept masks.
- E6 the filter reads the picture the layer draws: the composite stored a quarter turn round and
  tagged to display alike, the same file labelled HLG and an Apple Log twin of it, both of which
  step 0 converts, each within 15 % of the plain file's B, the log twin within 25 % (it scores 14 %
  over, and 40 % when the filter reads the picture before step 0) (their masks are made afresh from their own pictures).

**App rows** over MCP (`proof_app.binary()`, `RC_PROOF_APP`, or `--app`) on a scratch
`CFFIXED_USER_HOME`, each document closed after its row, in two launches:
- E4 (the canned launch, `-RCDevAnalysisCanned YES -RCDevAnalysisHold 3600`, as `co2a_proof`'s:
  no job may land beside a canned marker) a 1920 × 1080, 30 fps project on a transparent
  canvas; `barcode.mov` (`co2a_proof.barcode_fixtures()`, 1920 × 1080) at 0, scale 1, with
  `cutout {edge: e, feather: 0}`; a canned `ramp` pack (every mask 512 × 288, column i
  `round(255·clamp((i − 240)/32, 0, 1))`) over its 300 frames, analysed at every frame
  (`co2a_proof.install_pack`); `render_frame` at 1 s for e in −1, −0.5, 0, 0.5, 1. On rows
  y = 100, 540 and 980 the contour X is where alpha crosses 127.5, linearly interpolated
  between pixel centres (pixel p's centre at x = p + 0.5). Passes when every row's X is
  within 1.0 px of `3.75·(240.5 + 32·m½(e))`, and X(0) − X(1) and X(−1) − X(0) are each
  45 ± 1 px (3R/8 of the ramp's 120 display pixels).
- E4r (the second launch, no flags, as `co2a_proof`'s D2) `push_1080.mov`
  (`co2a_proof.person_fixtures()`), masks made by `get_media_analysis {media, kind: "masks",
  from: 0, to: 2 s}`, on a 1920 × 1080 transparent canvas at scale 1; `render_frame` at 1.5 s
  at Edge −1, 0 and +1 (Feather 0). Passes when at every pixel alpha(+1) ≥ alpha(0) − 1 and
  alpha(0) ≥ alpha(−1) − 1 (8-bit levels), and the count of pixels with alpha ≥ 128 strictly
  increases from −1 to 0 to +1; the three counts are printed.
- Z1 each launch's `grep "Frame Job: "` prints nothing.

`--mutant NAME`: r0's arithmetic broken in a tree copy (`tree_copy.py`), the copy built as the
proof's configuration, and only its rows run; CAUGHT (exit 0) when one of them fails. The
tree's mutated file's SHA-256 is read before and after and must be unchanged.

Prints `scores: P/N`; exits 0 iff every scored row passed.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
sys.path.insert(0, str(HERE / "cutout_spike"))
sys.path.insert(0, str(HERE / "creator_spike"))
import bounded  # noqa: E402
import co1_proof  # noqa: E402
import co2a_proof  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/co4"
HOME = WORK / "home"
SKEY1 = ROOT / "tools/proof/media/creator/S-KEY1"
SEC = 600_000
CW, CH = 1920, 1080
CALL_BOUND = 300
BUILD_BOUND = 1500
EDGES = [-1.0, -0.5, 0.0, 0.5, 1.0]
E4_ROWS = [100, 200, 980]  # clear of the bar code, whose blocks are edges the outline follows
E4_T = SEC
E4R_T = 3 * SEC // 2
# The canned ramp: 0 left of texel 240, 255 from 272, so R = 32 texels × 3.75 = 120 display px.
RAMP_START, RAMP_TEXELS, SCALE = 240.5, 32, CW / 512
POSITION_TOLERANCE = 1.0
SHIFT, SHIFT_TOLERANCE = 45.0, 1.0
CANNED = ["-RCDevAnalysisCanned", "YES", "-RCDevAnalysisHold", "3600"]
SHIPPED = "r2g"
SPIKE = ROOT / "tools/proof/work/creator_spike/CO-S3/results.json"
MAKE = "python3 tools/proof/cutout_spike/skey1_spike.py (numpy)"
FRAME = SEC // 30
# Frames of each 1,200-frame composite: still, turning, leaning out, coming back, leaving.
KEYED = [40, 200, 360, 500, 560, 640, 760, 850, 930, 1000, 1060, 1130, 1180]
B_WITHIN, FRAME_WITHIN, HLG_WITHIN, HLG_LEVELS, PLAY_MIN = 0.10, 0.01, 0.02, 1.0, 0.99
PLAYS = 5
OTHER_WITHIN = {"turned": 0.15, "HLG": 0.15, "Apple Log": 0.25}
MASKS = ROOT / "tools/proof/work/skey1/masks"
PROBE_ROWS = ["B0"]
KEY_ROWS = ["E1", "E2", "E3", "E5", "E6"]
APP_ROWS = ["E4", "E4r", "Z1"]
ROWS = PROBE_ROWS + KEY_ROWS + APP_ROWS

SHADER = "app/Resources/Shaders/Compositor.metal"
MUTANTS = {
    "edge-sign": (["E4", "E4r"], [(
        SHADER, "    float c = 0.5 - 0.5 * clamp(u.cutoutEdge, -1.0, 1.0);\n",
        "    float c = 0.5 + 0.5 * clamp(u.cutoutEdge, -1.0, 1.0);\n")]),
    "no-clamp": (["E4"], [(
        SHADER, "    float lo = clamp(c - w * 0.5, 0.0, 1.0);\n"
        "    float hi = clamp(c + w * 0.5, 0.0, 1.0);\n",
        "    float lo = c - w * 0.5;\n    float hi = c + w * 0.5;\n")]),
    "no-remap": (["E1"], [(
        SHADER, "    return smoothstep(lo, hi, m);\n", "    return m;\n")]),
    "guide-unread": (["E1"], [(
        SHADER, "        m = saturate(texel.r * g + texel.g);\n",
        "        m = saturate(texel.g + 0.0 * g);\n")]),
    "box-one-way": (["E1"], [(
        "app/Sources/CutoutGuide.swift", "        run(box, [b, a], axis: 1)\n",
        "        run(box, [b, a])\n")]),
    "guide-as-hlg": (["E2"], [(
        "app/Sources/Compositor+Cutout.swift", "                u.hlgOutput = 1\n", "")]),
    "unturned": (["E6"], [(
        "app/Sources/Compositor+Cutout.swift",
        "            u.quarterTurns = Float(orientation & 3)\n", "")]),
    "before-step-0": (["E6"], [(
        "app/Sources/Compositor+Cutout.swift",
        "                    output: output)\n            else { continue }\n"
        "            var u = CutoutGuideUniforms()\n",
        "                    output: output),\n"
        "                case .track(let id) = layer.source,\n"
        "                let raw = request.sourceFrame(byTrackID: CMPersistentTrackID(id)),\n"
        "                let unconverted = texture(from: raw, live: &live)\n"
        "            else { continue }\n"
        "            _ = picture\n"
        "            var u = CutoutGuideUniforms()\n"), (
        "app/Sources/Compositor+Cutout.swift",
        "                mask, for: key, picture: picture, uniforms: u,",
        "                mask, for: key, picture: unconverted, uniforms: u,")]),
}

results = {}
selected = set(ROWS)
built = False


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def skip(name, why):
    if name in selected:
        print(f"  SKIP {name} {why}", flush=True)


def m_half(e):
    """r0's contour at Feather 0 (spec §11 CO-40): the mask value where coverage is 0.5."""
    if e > 0.5:
        return 0.375 - 0.25 * e
    if e < -0.5:
        return 0.625 - 0.25 * e
    return 0.5 - 0.5 * e


def expected_x(e):
    return SCALE * (RAMP_START + RAMP_TEXELS * m_half(e))


def remove_work():
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))


# ---- the probe ------------------------------------------------------------------------------

def probe_row():
    """B0: `co2a_probe.swift` built as `co2a_proof.probe_rows` builds it; on success
    `co2a_proof`'s helpers read this binary and this proof's `WORK`."""
    global built
    out = WORK / "probe"
    out.mkdir(parents=True, exist_ok=True)
    entry = out / "main.swift"
    shutil.copyfile(HERE / "co2a_probe.swift", entry)
    sources = sorted(str(p) for p in (ROOT / "app/Sources").glob("*.swift")
                     if p.name != "main.swift")
    sources.append(str(HERE / "cutout_spike" / "mask_track_writer.swift"))
    binary = out / "co2a-probe"
    try:
        swift_build.build(sources=sources + [str(entry)], output=binary,
                          defines=["FRAMEJOB_DEV_TOOLS"])
    except swift_build.SwiftBuildFailed as error:
        detail = "the probe did not build: " + "; ".join(error.diagnostics[:6])
        for row in ["B0"] + APP_ROWS:
            check(row, False, detail)
        return
    co2a_proof.PROBE = binary
    co2a_proof.WORK = WORK
    built = True
    check("B0", True, f"built {binary.name}")


def keyed_ready():
    """CO-S3's results when S-KEY1's rows can run; else None, the rows skipped or failed."""
    if not (SKEY1 / "source.mov").exists():
        for row in KEY_ROWS:
            skip(row, "S-KEY1 is missing (samples/README.md)")
        return None
    needed = [SKEY1 / "truth.raw", SKEY1 / "band.raw", SPIKE,
              *(SKEY1 / f"{b}_1080.mov" for b in ("screen", "photo", "wall"))]
    absent = [p.name for p in needed if not p.exists()]
    if absent:
        for row in KEY_ROWS:
            check(row, False, f"S-KEY1 is here and {', '.join(absent)} is not: run {MAKE}")
        return None
    return json.loads(SPIKE.read_text())


# ---- the app rows ---------------------------------------------------------------------------

class Canvas(co2a_proof.Doc):
    """A 1920 × 1080, 30 fps project on a transparent canvas."""

    def __init__(self, client, name):
        path = WORK / f"{name}.framejob"
        if path.exists():
            shutil.rmtree(path)
        client.call("new_project", path=str(path))
        super().__init__(client, path)
        self.call("set_canvas", width=CW, height=CH, fps=[30, 1], background=[0, 0, 0, 0])
        self.call("save_project")

    def media(self, fixture, tag):
        copy = WORK / "media" / f"{tag}{fixture.suffix}"
        copy.parent.mkdir(parents=True, exist_ok=True)
        if not copy.exists():
            shutil.copyfile(fixture, copy)
        media = self.call("import_media", path=str(copy))["media"]
        duration = next(m for m in self.project()["media"] if m["id"] == media)["duration"]
        return media, copy, duration

    def clip(self, media):
        tracks = self.project()["tracks"]
        if not tracks:
            self.call("add_track")
            tracks = self.project()["tracks"]
        self.call("add_clip", track=tracks[0]["id"], media=media, at=0)
        clip = self.project()["clips"][0]["id"]
        self.call("set_video", clips=[clip], patch={"scale": 1.0, "cutout": {}})
        return clip

    def analyse(self, media, to):
        """The masks of 0…`to`, made by the app; its answer."""
        for _ in range(120):
            try:
                return self.call("get_media_analysis", media=media, kind="masks",
                                 **{"from": 0, "to": to})
            except mcp.ToolError as error:
                if "call again to continue" not in str(error):
                    raise
        raise RuntimeError("the masks analysis did not finish in 120 calls")

    def edge(self, clip, e):
        self.call("set_video", clips=[clip], patch={"cutout": {"edge": e, "feather": 0.0}})

    def alpha(self, t, tag):
        out = WORK / f"{self.path.stem}-{tag}.png"
        if out.exists():
            out.unlink()
        self.call("render_frame", t=t, path=str(out))
        raw = co2a_proof.decode_png(out) if out.exists() else None
        if raw is None or len(raw) != CW * CH * 4:
            raise RuntimeError(f"render_frame at {t} ({tag}) gave no {CW} × {CH} picture")
        return raw[3::4]


def contour(alpha, y):
    """Where row `y`'s alpha first rises through 127.5, linearly between pixel centres; None
    unless it crosses exactly once."""
    row = alpha[y * CW:(y + 1) * CW]
    crossings = [p for p in range(CW - 1) if (row[p] < 127.5) != (row[p + 1] < 127.5)]
    if len(crossings) != 1:
        return None
    p = crossings[0]
    a, b = row[p], row[p + 1]
    return p + 0.5 + (127.5 - a) / (b - a)


def e4(client):
    co2a_proof.barcode_fixtures()
    doc = Canvas(client, "e4")
    try:
        media, copy, duration = doc.media(co2a_proof.BARCODE, "barcode")
        clip = doc.clip(media)
        analysed = co2a_proof.install_pack(doc.path, media, copy, duration, kind="ramp")
        check("E4", len(analysed) == co2a_proof.FRAMES,
              f"the canned ramp pack analysed {len(analysed)} of {co2a_proof.FRAMES} frames")
        found = {}
        for e in EDGES:
            doc.edge(clip, e)
            alpha = doc.alpha(E4_T, f"edge{e:+.1f}")
            xs = [contour(alpha, y) for y in E4_ROWS]
            want = expected_x(e)
            ok = all(x is not None and abs(x - want) <= POSITION_TOLERANCE for x in xs)
            found[e] = xs
            check("E4", ok, f"edge {e:+.1f}: m½ {m_half(e):.3f}, contour X on rows {E4_ROWS} "
                  f"{[None if x is None else round(x, 3) for x in xs]} against "
                  f"{want:.3f} ± {POSITION_TOLERANCE}")
        for (a, b, what) in [(0.0, 1.0, "X(0) − X(1)"), (-1.0, 0.0, "X(−1) − X(0)")]:
            shifts = [None if x is None or z is None else z - x
                      for x, z in zip(found[b], found[a])]
            ok = all(s is not None and abs(s - SHIFT) <= SHIFT_TOLERANCE for s in shifts)
            check("E4", ok, f"{what} on rows {E4_ROWS}: "
                  f"{[None if s is None else round(s, 3) for s in shifts]} against "
                  f"{SHIFT} ± {SHIFT_TOLERANCE} px (3R/8 of 120 px)")
    finally:
        co2a_proof.close(client, doc.path)


def e4r(client):
    push, _ = co2a_proof.person_fixtures()
    doc = Canvas(client, "e4r")
    try:
        media, _, _ = doc.media(push, "push")
        clip = doc.clip(media)
        answer = doc.analyse(media, 2 * SEC)
        check("E4r", answer.get("subject_found") is True,
              f"get_media_analysis over 0–2 s: subject_found {answer.get('subject_found')}, "
              f"{answer.get('frames')} frames, mask_size {answer.get('mask_size')}")
        alphas = {}
        for e in (-1.0, 0.0, 1.0):
            doc.edge(clip, e)
            alphas[e] = doc.alpha(E4R_T, f"edge{e:+.0f}")
        counts = {e: sum(1 for v in a if v >= 128) for e, a in alphas.items()}
        for lower, upper in [(-1.0, 0.0), (0.0, 1.0)]:
            a, b = alphas[lower], alphas[upper]
            worse = sum(1 for i in range(len(a)) if b[i] < a[i] - 1)
            check("E4r", worse == 0,
                  f"edge {upper:+.0f} against {lower:+.0f}: {worse} pixels whose alpha fell by "
                  f"more than one level")
        check("E4r", counts[-1.0] < counts[0.0] < counts[1.0],
              f"pixels with alpha ≥ 128 at edge −1, 0, +1: {counts[-1.0]}, {counts[0.0]}, "
              f"{counts[1.0]} (strictly increasing)")
    finally:
        co2a_proof.close(client, doc.path)


def plane(name, n):
    with open(SKEY1 / name, "rb") as handle:
        handle.seek(n * CW * CH)
        return handle.read(CW * CH)


def band_error(alpha, n):
    """B on composite frame `n`: the mean |alpha − truth| over the band, 0…1."""
    truth, band = plane("truth.raw", n), plane("band.raw", n)
    total = count = 0
    for a, t, inside in zip(alpha, truth, band):
        if inside:
            total += abs(a - t)
            count += 1
    return total / count / 255


def apart(one, other, n):
    """The mean difference of two alphas over frame `n`'s band, in levels."""
    gaps = [abs(a - b) for a, b, inside in zip(one, other, plane("band.raw", n)) if inside]
    return sum(gaps) / len(gaps)


def played(doc, clip, cutout):
    """6 s of the preview from the start, and the pictures of a short play before it."""
    doc.call("set_video", clips=[clip], patch={"cutout": {} if cutout else None})
    doc.call("set_playhead", t=0)
    short = doc.call("play_preview", seconds=0.5, await_start=True, digests=True)["digests"]
    doc.call("set_playhead", t=0)
    return doc.call("play_preview", seconds=6, await_start=True), short


def keyed(client, spike):
    """E1, E2, E3 and E5 over S-KEY1's three composites."""
    app, hlg, want, plays, gaps, sizes = [], [], [], [], [], []
    for name in ("screen", "photo", "wall"):
        doc = Canvas(client, f"keyed-{name}")
        try:
            media = doc.call("import_media", path=str(SKEY1 / f"{name}_1080.mov"))["media"]
            clip = doc.clip(media)
            doc.analyse(media, 40 * SEC)
            rows = spike["per_frame"][SHIPPED][name]
            shots = {n: doc.alpha(n * FRAME, f"sdr-{n}") for n in KEYED}
            mine = [band_error(shots[n], n) for n in KEYED]
            theirs = [rows[n] for n in KEYED]
            print(f"  {name}: B {[round(b, 4) for b in mine]} against CO-S3's "
                  f"{[round(b, 4) for b in theirs]}", flush=True)
            app += mine
            want += theirs
            if "E2" in selected:
                doc.call("set_canvas", output="hlg")
                for n in KEYED:
                    lifted = doc.alpha(n * FRAME, f"hlg-{n}")
                    hlg.append(band_error(lifted, n))
                    gaps.append(apart(lifted, shots[n], n))
                doc.call("set_canvas", output="sdr")
            if "E3" in selected and name == "screen":
                for _ in range(PLAYS):
                    without = played(doc, clip, False)  # first: the clip starts cut out
                    plays.append((played(doc, clip, True), without))
            if "E5" in selected:
                sizes += small(doc, clip, name)
        finally:
            co2a_proof.close(client, doc.path)
    b, w = sum(app) / len(app), sum(want) / len(want)
    worst = max(abs(a - t) / t for a, t in zip(app, want))
    picked = spike["verdict"]["ships"]
    check("E1", picked == SHIPPED, f"the app draws {SHIPPED}, CO-S3 picked {picked}")
    check("E1", worst <= FRAME_WITHIN,
          f"every frame's B within {100 * FRAME_WITHIN:.0f} % of CO-S3's {SHIPPED}: the worst "
          f"{100 * worst:.2f} % off")
    check("E1", abs(b - w) <= B_WITHIN * w,
          f"the app's B {b:.4f} against CO-S3's {SHIPPED} {w:.4f} on the same {len(app)} frames: "
          f"{100 * (b / w - 1):+.2f} % (within {100 * B_WITHIN:.0f} %)")
    if hlg:
        h = sum(hlg) / len(hlg)
        check("E2", abs(h - b) <= HLG_WITHIN * b,
              f"B in the HLG project {h:.4f} against the SDR project's {b:.4f}: "
              f"{100 * (h / b - 1):+.2f} % (within {100 * HLG_WITHIN:.0f} %)")
        check("E2", max(gaps) <= HLG_LEVELS,
              f"the HLG project's alpha against the SDR project's over each frame's band: the "
              f"worst mean difference {max(gaps):.3f} levels (within {HLG_LEVELS})")
    if sizes:
        a, b = (sum(p[i] for p in sizes) / len(sizes) for i in (0, 1))
        check("E5", a <= b, f"at a quarter size the app's B {a:.4f} against the bare mask's "
              f"{b:.4f} on {len(sizes)} frames ({100 * (a / b - 1):+.1f} %)")
    if plays:
        cut, whole = ([p[i][0]["frames_composed"] for p in plays] for i in (0, 1))
        middle = sorted(cut)[PLAYS // 2]
        check("E3", min(whole) > 0 and middle >= PLAY_MIN * min(whole),
              f"play_preview over 6 s composed {cut} frames with the cutout (median {middle}) and "
              f"{whole} without; compose_ms {plays[0][0][0]['compose_ms']} and "
              f"{plays[0][1][0]['compose_ms']}")
        (_, a), (_, z) = plays[0]
        shared = set(a) & set(z)
        same = [t for t in shared if a[t] == z[t]]
        check("E3", shared and not same,
              f"the preview draws the cutout: of {len(shared)} ticks both short plays composed, "
              f"{len(same)} show the same picture")


def small(doc, clip, name):
    """E5 on one composite: the clip at a quarter size, the app's B and the bare mask's r0 at
    that size against the truth averaged down, a pair a frame."""
    k = 4
    w, h = CW // k, CH // k
    left, top = (CW - w) // 2, (CH - h) // 2
    doc.call("set_video", clips=[clip], patch={"scale": 1.0 / k})
    masks = MASKS / f"{name}_1080-person-balanced-source.raw"
    note = json.loads(masks.with_suffix(".json").read_text())
    mw, mh = note["mask_w"], note["mask_h"]
    pairs = []
    for n in KEYED:
        alpha = doc.alpha(n * FRAME, f"small-{n}")
        truth, band = plane("truth.raw", n), plane("band.raw", n)
        with open(masks, "rb") as handle:
            handle.seek(n * mw * mh)
            mask = handle.read(mw * mh)
        app = r0 = count = 0
        for y in range(h):
            for x in range(w):
                if not band[(y * k + 2) * CW + x * k + 2]:
                    continue
                want = sum(sum(truth[(y * k + j) * CW + x * k:(y * k + j) * CW + x * k + k])
                           for j in range(k)) / k / k
                app += abs(alpha[(top + y) * CW + left + x] - want)
                m = bilinear(mask, mw, mh, (x + 0.5) / w, (y + 0.5) / h) / 255
                r0 += abs(255 * cover(m) - want)
                count += 1
        pairs.append((app / count / 255, r0 / count / 255))
    return pairs


def bilinear(mask, w, h, u, v):
    x, y = u * w - 0.5, v * h - 0.5
    x0, y0 = int(x // 1), int(y // 1)
    fx, fy = x - x0, y - y0

    def at(i, j):
        return mask[min(max(j, 0), h - 1) * w + min(max(i, 0), w - 1)]
    return ((at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx) * (1 - fy)
            + (at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx) * fy)


def cover(m):
    """r0 at Edge 0 and Feather 0: smoothstep(0.25, 0.75, m)."""
    t = min(max((m - 0.25) / 0.5, 0), 1)
    return t * t * (3 - 2 * t)


def log_twin():
    """The photo composite as an Apple Log camera would store it, by `co1_proof.py` M4's cube:
    its own luma is far from the converted picture's, as an HLG file's is not."""
    out = SKEY1 / "photo_applelog.mov"
    if not out.exists():
        lut = WORK / "applelog.cube"
        co1_proof.cube(lut, co1_proof.apple_log_of)
        tags = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        co1_proof.ffmpeg(
            ["-i", str(SKEY1 / "photo_1080.mov"), "-vf",
             f"scale=in_color_matrix=bt709:in_range=tv,format=rgb48le,lut3d=file={lut},"
             f"scale=out_color_matrix=bt709:out_range=tv,format=p010le,{tags}",
             "-c:v", "hevc_videotoolbox", "-profile:v", "main10", "-b:v", "60M", "-tag:v",
             "hvc1", "-video_track_timescale", "600"], out)
    return out


def other_files(client, spike):
    """E6: the photo composite turned, labelled HLG, and as Apple Log."""
    hlg = WORK / "media" / "photo_hlg.mov"
    hlg.parent.mkdir(parents=True, exist_ok=True)
    made = subprocess.run(
        [co2a_proof.FFMPEG, "-v", "error", "-y", "-i", str(SKEY1 / "photo_1080.mov"), "-c", "copy",
         "-bsf:v", "h264_metadata=colour_primaries=9:transfer_characteristics=18:"
         "matrix_coefficients=9", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67",
         "-colorspace", "bt2020nc", str(hlg)], capture_output=True, text=True, timeout=120)
    if made.returncode:
        check("E6", False, f"ffmpeg could not label the file: {made.stderr[-200:]}")
        return
    plain = [spike["per_frame"][SHIPPED]["photo"][n] for n in KEYED]
    base = sum(plain) / len(plain)
    for tag, movie in (("turned", SKEY1 / "photo_turned.mov"), ("HLG", hlg),
                       ("Apple Log", log_twin())):
        doc = Canvas(client, f"other-{tag}")
        try:
            media = doc.call("import_media", path=str(movie))["media"]
            if tag == "Apple Log":
                doc.call("set_media_color", media=media, color={"log": "apple_log"})
            doc.clip(media)
            doc.analyse(media, 40 * SEC)
            errors = [band_error(doc.alpha(n * FRAME, f"{tag[:5]}-{n}"), n) for n in KEYED]
        finally:
            co2a_proof.close(client, doc.path)
        b = sum(errors) / len(errors)
        check("E6", abs(b / base - 1) <= OTHER_WITHIN[tag],
              f"the {tag} file's B {b:.4f} against the plain file's {base:.4f}: "
              f"{100 * (b / base - 1):+.1f} % (within {100 * OTHER_WITHIN[tag]:.0f} %)")


def launch_rows(binary, arguments, log, bodies):
    launched = mcp.launch(str(binary), arguments,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(HOME)}),
                          log_path=str(log), timeout=CALL_BOUND)
    try:
        if launched.client is None:
            for names, _ in bodies:
                for name in names & selected:
                    check(name, False, "the app did not listen")
            return
        print(f"  instance PID {launched.child.pid} ({' '.join(arguments) or 'no flags'})",
              flush=True)
        for names, body in bodies:
            if not names & selected:
                continue
            try:
                body(launched.client)
            except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
                for name in names & selected:
                    check(name, False, f"{type(error).__name__}: {error}")
    finally:
        launched.stop()
    try:
        lines = [line.strip() for line in open(log, errors="replace") if "Frame Job: " in line]
    except OSError:
        lines = [f"{log} could not be read"]
    check("Z1", not lines, f"{log.name}: grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")


def app_rows(binary, spike):
    if spike and selected & set(KEY_ROWS):
        launch_rows(binary, [], WORK / "instance-keyed.log",
                    [({"E1", "E2", "E3", "E5"}, lambda client: keyed(client, spike)),
                     ({"E6"}, lambda client: other_files(client, spike))])
    if "E4" in selected:
        launch_rows(binary, CANNED, WORK / "instance.log", [({"E4"}, e4)])
    if "E4r" in selected:
        launch_rows(binary, [], WORK / "instance-real.log", [({"E4r"}, e4r)])


# ---- mutants and main -----------------------------------------------------------------------

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK.parent / "co4-mutant"))
    if made is None:
        return None, reason
    for path, anchor, replacement in MUTANTS[name][1]:
        target = Path(made) / path
        text = target.read_text()
        if text.count(anchor) != 1:
            return None, f"the anchor occurs {text.count(anchor)} times in {path}"
        target.write_text(text.replace(anchor, replacement))
    app, reason = tree_copy.build_app(Path(made), BUILD_BOUND)
    return (proof_app.executable(app), None) if app else (None, reason)


def main():
    global selected
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    if args.mutant:
        selected = set(MUTANTS[args.mutant][0])
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        unknown = selected - set(ROWS)
        if unknown:
            print(f"unknown rows: {sorted(unknown)}")
            return 2
    if selected & (set(APP_ROWS) - {"Z1"}):
        selected |= {"B0", "Z1"}
    remove_work()
    HOME.mkdir(parents=True)
    binary = Path(args.app) if args.app else None
    before = {}
    if args.mutant:
        print(f"CO4 — the {args.mutant} MUTANT ({', '.join(MUTANTS[args.mutant][0])} must "
              f"FAIL, {proof_app.config()} build)", flush=True)
        before = {p: sha(ROOT / p) for p, _, _ in MUTANTS[args.mutant][1]}
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    else:
        print(f"CO4 — the cutout's edges ({proof_app.config()} build)", flush=True)
    if "B0" in selected:
        probe_row()
    spike = keyed_ready() if selected & set(KEY_ROWS) else None
    if (built and selected & set(APP_ROWS)) or spike:
        binary = binary or proof_app.binary()
        if binary.suffix == ".app":
            binary = proof_app.executable(binary)
        app_rows(binary, spike)
    failed = [name for name, runs in results.items() if not all(ok for ok, _ in runs)]
    passed = [name for name in results if name not in failed]
    print(f"\nscores: {len(passed)}/{len(results)}" + (f"; failed {failed}" if failed else ""))
    if args.mutant:
        after = {p: sha(ROOT / p) for p in before}
        restored = before == after
        print(f"the tree's mutated files' SHA-256 unchanged: {restored}")
        named = set(MUTANTS[args.mutant][0])
        caught = bool(named & set(failed)) and restored
        print(f"MUTANT {args.mutant} {'CAUGHT' if caught else 'SURVIVED'}: "
              f"{', '.join(sorted(named))} {'failed' if named & set(failed) else 'passed'}")
        return 0 if caught else 1
    return 0 if not failed and results else 1


if __name__ == "__main__":
    sys.exit(main())
