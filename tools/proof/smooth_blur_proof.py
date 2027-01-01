#!/usr/bin/env python3
"""BLUR: the Blur filter is a smooth blur, as soft as its thirteen samples were (spec §11 WF-7, #704).

    python3 tools/proof/smooth_blur_proof.py [--only ROWS] [--base] [--sheets]
                                             [--timing [--smoke]] [--mutant NAME] [--app PATH]

Drives its own instance on a scratch home, 1280 × 720 unless said, and reads `render_frame`'s PNGs.
`hide_first_proof.py` is its pattern and lends it the documents, the pictures and the running.
"Spread" is the root of an edge's variance: what a step from black to white is smeared over, in
pixels. The thirteen samples' is radius × √(9/44), 24 pixels of radius at 100 %: 10.9.

- S0 at 9 % one-pixel stripes keep the contrast this script predicts from the thirteen samples.
- S1 one- and three-pixel stripes, both ways, from 9 to 100 %: from 11.5 % up (BLUR alone) contrast
  never rises, by 1/255 of slack. Below, where the samples and the mix draw, it rises by at most
  10/255: the thirteen samples themselves rise from 9 to 9.5 %, which no place for the mix hides.
- S2 a step edge, both ways, at 12 to 100 % and four Blurs at 100 %: the root of the mean of two
  variances, one edge after an even and one after an odd column (row), is within 2 % of the thirteen
  samples' spread. Below `MEET`, where BLUR is the picture's own size, the two spreads are within
  0.03 px of each other. RECORD: the two apart.
- E1 one-pixel dark strokes every 7 px on white, both ways, Blur 12 and 20 %: the lightest level
  between each stroke and the next is within 1/255 of every other's. RECORD: the strokes' own levels,
  alike at either size.
- W1 a picture of the editor sliding one of its own pixels a frame, eight frames, each compared with
  the one before MOVED ONE PIXEL: the largest difference is the shimmer. Below `MEET` at most 2/255, at
  the first Amount above it at most 3/255, the rest RECORD. CONTROL: with no Blur 0, and more than 16
  when the movement is not lined up.
- J1 the two sizes either side of `MEET`, from one pixel in: at most 3/255 apart on that picture still
  and on three-pixel stripes. RECORD: the clip's outermost pixel, which half size draws half a pixel
  from its place, a limit the owner accepted (WF-7 (n)); E1's strokes; and what one 1 % step of Amount
  further up changes.
- A1, A2 a video stored 960 × 720 with 4:3 pixels: each way within 10 % at Blur 50 % and within 5 % at
  20 %, in shown pixels.
- O1 a 1279 × 719 picture's centre line blurred at 50 % keeps its place within 0.1 px.
- K1–K3 `hide_first_proof.py`'s pair under a Pixelate region, Blur 100 %, four, and 20 %: the same
  bytes in a frame, the preview's digests and a `prores_4444` export; unhidden they differ.
- P1, P2 a recorded pointer inside that region, 6 px under Blur 100 % and 1 px under Blur 20 %, whose
  reach is 7 px: at most 2/255 outside the region.
- R1 a Blur region with Feather 48 under Blur 50 %: outside its box grown by the feather, the bytes of
  the frame with the region off.
- T1, T2 a video stored turned and one mirrored, Blur 50 %: within 2/255 of its upright twin. T3 both
  at 20 %.
- M1 a hard-edged card on an alpha matte track, Blur 50 %: the cut is the blurred card's own alpha.
- X1 Pixelate 50 % with Blur 50 %: one colour a block.
- D1–D6 Blur 50 % on a clip moving with Motion Blur, casting a shadow, with a reflection, filmed in 3D,
  in a turned nest, and in a nest's dissolve. Each is one-pixel stripes drawn flat grey (D2: the shadow
  of a hard-edged card, as soft as the card), with its Blur-off CONTROL.
- F1 under `-RCDevBlurFault YES` Blur 100 % and Blur 12 % are errors and no PNG; Blur 9 % and no
  filter draw.
- L1 no `Frame Job: ` line in any log.

`--base` builds the base's app whole (`tree_copy.default_base()`), keeps it at
`work/smooth-blur/base`, and adds B1 (clips with no Blur, and with Blurs of 9 % or less drawn every
way, are the base's bytes), B2 (a cut-out's outline, and what a Blur region covers whole, within one
level of the base's), B3 (S2's spreads within 10 % of the base's own), B4 (CONTROL: the base's
one-pixel stripes come back), B5 (W1's figures from the base's app beside the tree's) and H1. H1 draws
B1's clips just above `MEET`, at 50 % and at 100 %, and a blurred background, and wants the bytes of
the app kept at `work/smooth-blur/half` (`half.json`), the change as first built with half size from
9.4 %, whose 50 % and 100 % pictures the owner approved. Run it before the change is committed:
afterwards the base is the change.

`--sheets` needs the kept base and scores nothing: before-and-after PNGs, one short movie and
`sheets.md` in `work/smooth-blur/sheets/`. Sheets 1 to 3, which the owner approved, are kept when they
are there. They show the owner's face: never commit or upload them.

`--timing` (RECORD rows) needs it too: the app's `compose_ms` and `smooth_blur_bench.swift`'s
graphics-card time at 3840 × 2160, the tree and the base by turns. On a quiet Mac. `--smoke` only shows
that the command works.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs the
mutant's rows: CAUGHT (exit 0) when each of them fails, else SURVIVED (exit 1). Debug by default
(`RC_PROOF_APP=release` for the record). Needs ffmpeg.
"""

import argparse
import json
import math
import operator
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import hide_first_proof as hide  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402
from hide_first_proof import (  # noqa: E402
    AROUND, BLUR, BLURS, CANNED, CROP, FRAME, H, HIDDEN, LIGHT, NOTHING, SEC, W, Card, Doc, Pair,
    check, cut_card, differing, ffmpeg, filters, grown, media, need, region, scored, within,
    worst_outside, write_png)

BASE = ROOT / "tools/proof/work/smooth-blur"
# `BlurPlan.fullSizeTo` as an Amount: below it BLUR is the picture's own size, from it up half.
MEET = 8.0 / 24
SLIGHT = [0.12, 0.2]
SMOOTH = [0.12, 0.15, 0.2, MEET - 0.005, MEET + 0.005, 0.5, 1]
SLIDING = [0.12, 0.2, 0.255, 0.297, 0.338, 0.5]
RISING = [0.09, 0.095, 0.1, 0.105, 0.11, 0.115, 0.12, 0.13, 0.15, 0.17, 0.25, 0.5, 1]
SPREAD = math.sqrt(9 / 44)
FULL_FROM = 2.75 / 24  # the Amount from which BLUR draws alone
DRAWN = ["D1", "D2", "D3", "D4", "D5", "D6"]
APP_ROWS = ["S0", "S1", "S2", "E1", "W1", "J1", "A1", "A2", "O1", "K1", "K2", "K3", "P1", "P2", "R1",
            "T1", "T2", "T3", "M1", "X1", *DRAWN]
BASE_ROWS = ["B1", "B2", "B3", "B4", "B5", "H1"]
ROWS = [*APP_ROWS, "F1", *BASE_ROWS, "L1"]
SHADER = "app/Resources/Shaders/Compositor.metal"
SWIFT = "app/Sources/Compositor+Blur.swift"
SHADOW = "app/Sources/Compositor+Shadow.swift"
# name: (the rows each of which it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "half-low": (["W1", "E1"], [(
        SWIFT, "    static let fullSizeTo = 8.0\n", "    static let fullSizeTo = 0.0\n")]),
    "pointer-kept-full": (["P2"], [(
        SHADER, "    float coverBound = u.hideBound > 1.5 ? 1.0 : 0.0;\n",
        "    float coverBound = 0.0;\n")]),
    "full-allowance": (["S2"], [(SWIFT, "        if fullSize { return wanted }\n", "")]),
    "reads-raw": (["K1", "K2", "K3"], [(
        SWIFT, "            encoder.setFragmentTexture(source, index: 0)\n",
        "            encoder.setFragmentTexture(prepared.original, index: 0)\n")]),
    "pointer-kept": (["P1"], [(
        SHADER, "    float bound = u.hideBound > 1.5 ? 1.0 : 0.0;\n", "    float bound = 0.0;\n")]),
    "no-allowance": (["S2"], [(
        SWIFT, "    static let ownVariance = 1.0\n", "    static let ownVariance = 0.0\n")]),
    "always-smooth": (["S0"], [(
        SHADER, "constant float kBlurSmoothFrom   = 2.25;\n",
        "constant float kBlurSmoothFrom   = 0.0;\n")]),
    "swift-late": (["S1"], [(
        SWIFT, "        guard radius > Self.smoothFrom - 0.01 else { return nil }\n",
        "        guard radius > Self.smoothFull else { return nil }\n")]),
    "falls-back": (["F1"], [(
        SWIFT, "            let second = blurPool.target(for: source, fullSize: fullSize)\n"
               "        else { throw BlurError.noTarget }\n",
        "            let second = blurPool.target(for: source, fullSize: fullSize)\n"
        "        else { return }\n")]),
    "odd-unscaled": (["O1"], [(
        SHADER, "orientedUV(uv, u.sourceQuarterTurns, u.sourceMirrored) * scale);\n",
        "orientedUV(uv, u.sourceQuarterTurns, u.sourceMirrored));\n")]),
    "mask-placeholder": (["D2"], [(
        SHADOW, "        encoder.setFragmentTexture(blurred, index: 9)\n",
        "        encoder.setFragmentTexture(placeholder, index: 9)\n")]),
    "square-texels": (["A1", "A2"], [(
        SWIFT, "        let scale = BlurPlan.displayPerTexel(prepared.uniforms, source)\n",
        "        let scale = (x: 1.0, y: 1.0)\n")]),
}


def blur(amount, count=1):
    return filters(*[("blur", amount)] * count)


HALF = blur(0.5)


# ---- pictures and what is read from them ------------------------------------------

def grey(path, width, height, value):
    """A grey PNG, `value(x, y)` at each pixel; a value of one variable repeats, so rows are shared."""
    rows, pixels = {}, bytearray()
    for y in range(height):
        row = bytes(value(x, y) for x in range(width))
        pixels += rows.setdefault(row, b"".join(bytes((v, v, v)) for v in row))
    write_png(path, width, height, pixels)


def lines(shot, axis, at=None):
    """The red levels along the middle line across (`x`) or down (`y`)."""
    stride = shot.width * 4
    if axis == "x":
        y = shot.height // 2 if at is None else at
        return list(shot.data[y * stride:(y + 1) * stride:4])
    x = shot.width // 2 if at is None else at
    return list(shot.data[x * 4::stride])


def largest(a, b, by=0, inset=0):
    """The largest difference between `a` moved left by `by` pixels and `b`, `inset` px in."""
    worst, run = 0, (a.width - 2 * inset) * 4
    for y in range(inset, a.height - inset):
        at = (y * a.width + inset) * 4
        one, two = a.data[at + by * 4:at + by * 4 + run], b.data[at:at + run]
        if one != two:
            worst = max(worst, max(map(abs, map(operator.sub, one, two))))
    return worst


def rim(a, b):
    """The largest difference on the outermost pixel all round."""
    stride, worst = a.width * 4, 0
    for y in range(a.height):
        one, two = (s.data[y * stride:(y + 1) * stride] for s in (a, b))
        if 0 < y < a.height - 1:
            one, two = (line[:4] + line[-4:] for line in (one, two))
        worst = max(worst, max(map(abs, map(operator.sub, one, two))))
    return worst


def contrast(values, around, reach=60):
    part = values[around - reach:around + reach]
    return max(part) - min(part)


def variance(values, around, reach=110):
    """The variance of the step at `around`, from each pixel's difference with the next."""
    part = values[max(0, around - reach):around + reach]
    steps = [b - a for a, b in zip(part, part[1:])]
    total = sum(steps)
    if abs(total) < 64:
        return None
    middle = sum(i * d for i, d in enumerate(steps)) / total
    return max(sum((i - middle) ** 2 * d for i, d in enumerate(steps)) / total, 0)


def sampled_contrast(amount, pitch):
    """The contrast the thirteen samples leave of upright stripes `pitch` pixels wide, worked again."""
    radius = amount * 24

    def stripe(position):
        left = math.floor(position - 0.5)
        part = position - 0.5 - left
        return (1 - part) * (left // pitch % 2) + part * ((left + 1) // pitch % 2)

    def drawn(x):
        ring = [(a * radius, w) for a, w in (
            (0.5, 2), (0.25, 2), (-0.25, 2), (-0.5, 2), (-0.25, 2), (0.25, 2),
            (0.866, 1), (0, 1), (-0.866, 1), (-0.866, 1), (0, 1), (0.866, 1))]
        return (4 * stripe(x) + sum(w * stripe(x + d) for d, w in ring)) / 22

    values = [drawn(x + 0.5) for x in range(600, 612)]
    return 255 * (max(values) - min(values))


def flat(shot, box):
    """(contrast, mean) of the red levels in `box`."""
    x0, y0, x1, y1 = box
    values = [shot.data[(y * shot.width + x) * 4] for y in range(y0, y1) for x in range(x0, x1)]
    return max(values) - min(values), sum(values) / len(values)


# ---- softness ---------------------------------------------------------------------

def stripe_contrasts(client, tag, amounts):
    """(pitch, axis) → the contrast of its stripes at each of `amounts`."""
    doc = Doc(client, f"stripes-{tag}")
    track, found, kinds = doc.track(), {}, [(p, a) for p in (1, 3) for a in "xy"]
    clips = [doc.place(media(f"stripes-{pitch}{axis}.png"), track, i * SEC, (i + 1) * SEC)
             for i, (pitch, axis) in enumerate(kinds)]
    for amount in amounts:
        doc.video(clips, filters=blur(amount))
        for i, (pitch, axis) in enumerate(kinds):
            values = lines(doc.shot(i * SEC + SEC // 2), axis)
            found.setdefault((pitch, axis), []).append(contrast(values, len(values) // 2))
    doc.close()
    return found


def stripe_rows(client):
    amounts = RISING if "S1" in hide.selected else [0.09]
    found = stripe_contrasts(client, "tree", amounts)
    wanted = sampled_contrast(0.09, 1)
    got = found[(1, "x")][0]
    check("S0", abs(got - wanted) <= 2,
          f"one-pixel stripes at 9 %: contrast {got}/255, the thirteen samples' is {wanted:.1f}")
    if "S1" not in hide.selected:
        return
    for (pitch, axis), values in found.items():
        mixed = alone = 0
        for i, amount in enumerate(amounts):
            rise = max((values[i] - v for v in values[:i]), default=0)
            if amount >= FULL_FROM:
                since = [v for v, a in zip(values[:i], amounts) if a >= FULL_FROM]
                alone = max([alone] + [values[i] - v for v in since])
            mixed = max(mixed, rise)
        check("S1", alone <= 1 and mixed <= 10,
              f"{pitch}-pixel stripes {'across' if axis == 'x' else 'down'}, 9 to 100 %: {values}; "
              f"rises by {alone} where BLUR draws alone (at most 1), by {mixed} anywhere (at most 10)")


def edge_variances(client, tag):
    """(Amount and count, axis) → the variance of the edge after an even and after an odd line."""
    doc = Doc(client, f"edges-{tag}")
    track, found = doc.track(), {}
    kinds = [(axis, odd) for axis in "xy" for odd in (0, 1)]
    clips = [doc.place(media(f"edge-{axis}{odd}.png"), track, i * SEC, (i + 1) * SEC)
             for i, (axis, odd) in enumerate(kinds)]
    for amount, count in [(a, 1) for a in SMOOTH] + [(1, 4)]:
        doc.video(clips, filters=blur(amount, count))
        for i, (axis, odd) in enumerate(kinds):
            values = lines(doc.shot(i * SEC + SEC // 2), axis)
            found.setdefault((amount, count, axis), []).append(variance(values, len(values) // 2))
    doc.close()
    return found


def spread_of(pair):
    return None if None in pair else math.sqrt(sum(pair) / 2)


def edge_rows(client):
    for (amount, count, axis), pair in edge_variances(client, "tree").items():
        wanted = 24 * amount * math.sqrt(count) * SPREAD
        got = spread_of(pair)
        alike = amount >= MEET or (None not in pair
                                   and abs(math.sqrt(pair[0]) - math.sqrt(pair[1])) <= 0.03)
        check("S2", got is not None and abs(got / wanted - 1) <= 0.02 and alike,
              f"{amount * 100:.4g} %{' × 4' if count == 4 else ''} "
              f"{'across' if axis == 'x' else 'down'}: "
              f"spread {got and round(got, 3)} px, the thirteen samples' is {wanted:.3f}"
              + ("" if None in pair else f"; after an even line {math.sqrt(pair[0]):.3f}, "
                 f"after an odd {math.sqrt(pair[1]):.3f}"
                 + (" (within 0.03 of each other)" if amount < MEET else " (RECORD)")))


STROKE_EVERY = 7


def stroke_rows(client):
    doc = Doc(client, "strokes")
    track = doc.track()
    clips = [doc.place(media(f"strokes-{axis}.png"), track, i * SEC, (i + 1) * SEC)
             for i, axis in enumerate("xy")]
    for amount in SLIGHT:
        doc.video(clips, filters=blur(amount))
        for i, axis in enumerate("xy"):
            values = lines(doc.shot(i * SEC + SEC // 2), axis)
            strokes = range(STROKE_EVERY // 2, len(values) - STROKE_EVERY, STROKE_EVERY)
            middle = strokes[len(strokes) // 2 - 30:len(strokes) // 2 + 30]
            gaps = [max(values[x:x + STROKE_EVERY + 1]) for x in middle]
            darkest = sorted({values[x] for x in middle})
            check("E1", len(gaps) == 60 and max(gaps) - min(gaps) <= 1 and max(gaps) - darkest[0] > 16,
                  f"one-pixel strokes {'across' if axis == 'x' else 'down'}, {amount * 100:g} %: the "
                  f"lightest levels between them {sorted(set(gaps))} (at most 1 apart); RECORD the "
                  f"strokes' darkest {darkest}")
    doc.close()


def shimmer(client, tag, amounts):
    """Amount → the largest difference between a frame of `moving.mov` and the one before it moved one
    pixel, over eight frames; under None, with no Blur, lined up and not."""
    doc = Doc(client, f"sliding-{tag}")
    clip = doc.place(media("moving.mov"))
    found = {}
    for amount in (None, *amounts):
        doc.video(clip, filters=blur(amount) if amount else [])
        shots = [doc.shot((30 + i) * FRAME + FRAME // 2) for i in range(8)]
        pairs = list(zip(shots, shots[1:]))
        found[amount] = max(largest(a, b, 1, 40) for a, b in pairs)
        if amount is None:
            found["still"] = min(largest(a, b, 0, 40) for a, b in pairs)
    doc.close()
    return found


def shimmer_rows(client):
    found = shimmer(client, "tree", SLIDING)
    check("W1", found[None] == 0 and found["still"] > 16,
          f"CONTROL no Blur: {found[None]}/255 with the movement lined up (0), {found['still']} without "
          "(more than 16)")
    above = next(a for a in SLIDING if a > MEET)
    for amount in SLIDING:
        said = f"the screen picture sliding, Blur {amount * 100:g} %: {found[amount]}/255 between frames"
        if amount < MEET or amount == above:
            most = 2 if amount < MEET else 3
            check("W1", found[amount] <= most, f"{said} (at most {most})")
        else:
            print(f"  RECORD W1 {said}", flush=True)


def meeting_rows(client):
    doc = Doc(client, "meeting")
    track = doc.track()
    names = ["still", "stripes-3x", "stripes-3y", "strokes-x", "strokes-y"]
    clips = [doc.place(media(f"{name}.png"), track, i * SEC, (i + 1) * SEC)
             for i, name in enumerate(names)]
    drawn = []
    for amount in (MEET - 0.002, MEET + 0.002, MEET + 0.012):
        doc.video(clips, filters=blur(amount))
        drawn.append([doc.shot(i * SEC + SEC // 2) for i in range(len(names))])
    for name, under, over, further in zip(names, *drawn):
        step = largest(under, over, inset=1)
        said = (f"{name}, from one pixel in: {step}/255 between the two sizes at {(MEET - 0.002) * 100:.4g} and "
                f"{(MEET + 0.002) * 100:.4g} %")
        beyond = (f"the outermost pixel {rim(under, over)}; one 1 % step further up changes "
                  f"{largest(over, further)}")
        if name.startswith("strokes"):
            print(f"  RECORD J1 {said}; {beyond}", flush=True)
        else:
            check("J1", step <= 3, f"{said} (at most 3); RECORD {beyond}")
    doc.close()


def shape_rows(client):
    if need("A1", "A2"):
        doc = Doc(client, "anamorphic")
        track = doc.track()
        clips = [doc.place(media(f"wide-pixels-{axis}.mov"), track, i * SEC, (i + 1) * SEC)
                 for i, axis in enumerate("xy")]
        sizes = {(m["width"], m["height"]) for m in doc.project()["media"]}
        for name, amount, most in (("A1", 0.5, 0.1), ("A2", 0.2, 0.05)):
            if name not in hide.selected:
                continue
            check(name, sizes == {(W, H)},
                  f"a video stored 960 × 720 with 4:3 pixels is shown at {sizes}")
            doc.video(clips, filters=blur(amount))
            for i, axis in enumerate("xy"):
                values = lines(doc.shot(i * SEC + SEC // 2), axis)
                found = variance(values, len(values) // 2)
                got, wanted = found and math.sqrt(found), 24 * amount * SPREAD
                check(name, got is not None and abs(got / wanted - 1) <= most,
                      f"Blur {amount * 100:g} % {'across' if axis == 'x' else 'down'}: spread "
                      f"{got and round(got, 3)} shown px, wanted {wanted:.3f} within {most * 100:g} %")
        doc.close()
    if "O1" in hide.selected:
        doc = Doc(client, "odd")
        track = doc.track()
        clips = [doc.place(media(f"odd-{axis}.png"), track, i * SEC, (i + 1) * SEC)
                 for i, axis in enumerate("xy")]
        places = []
        for used in ([], HALF):
            doc.video(clips, filters=used)
            for i, axis in enumerate("xy"):
                values = lines(doc.shot(i * SEC + SEC // 2), axis)
                middle = len(values) // 2
                part = values[middle - 60:middle + 60]
                places.append(sum(j * v for j, v in enumerate(part)) / max(sum(part), 1))
        for axis, before, after in zip(("across", "down"), places, places[2:]):
            check("O1", abs(after - before) <= 0.1,
                  f"1279 × 719, {axis}: the line moved {after - before:+.3f} px under Blur 50 %")
        doc.close()


# ---- what a region hides ----------------------------------------------------------

def hidden_rows(client):
    doc = Pair(client, "plain", ["plain-a.png", "plain-b.png"])
    for name, what, used in (("K1", "Blur 100 %", BLUR), ("K2", "four Blurs", BLURS),
                             ("K3", "Blur 20 %", blur(0.2))):
        if name not in hide.selected:
            continue
        doc.video(doc.clips, **NOTHING)
        doc.video(doc.clips, filters=used)
        bare = worst_outside(doc.shot(SEC // 2), doc.shot(3 * SEC // 2), HIDDEN)
        check(name, bare > 16, f"{what}, unhidden: {bare}/255 outside the region (more than 16)")
        doc.equal(name, what, obscure=[region(HIDDEN)], filters=used)
    doc.close()


def pointer_rows(client):
    for name, file, inside, used in (("P1", "pointer", 6, BLUR), ("P2", "pointer-near", 1, blur(0.2))):
        if name not in hide.selected:
            continue
        doc = Doc(client, file)
        clip = doc.place(media(f"{file}.mov"))
        assert doc.project()["media"][0].get("cursor"), "import attached no cursor file"
        found = {}
        for hidden in (False, True):
            shots = []
            for show in (True, False):
                doc.video(clip, filters=used, obscure=[region(HIDDEN)] if hidden else [],
                          cursor={"show": show})
                shots.append(doc.shot())
            found[hidden] = worst_outside(*shots, HIDDEN)
        check(name, found[False] > 16 and found[True] <= 2,
              f"the pointer {inside} px inside the region, Blur {used[0]['amount'] * 100:g} %: "
              f"{found[True]}/255 outside it (at most 2), {found[False]}/255 unhidden (more than 16)")
        doc.close()


FEATHER = 48
FEATHERED = [region(HIDDEN, "blur", feather=FEATHER)]


def feather_row(client):
    doc = Doc(client, "feather")
    clip = doc.place(media("plain-a.png"))
    doc.video(clip, filters=HALF)
    off = doc.shot()
    doc.video(clip, obscure=FEATHERED)
    apart = [(x, y) for x, y, _ in differing(off, doc.shot())]
    out = sum(not within(grown(HIDDEN, FEATHER), x, y) for x, y in apart)
    check("R1", apart and not out,
          f"a Blur region, Feather {FEATHER}, under Blur 50 %: {len(apart)} pixels differ from the frame "
          f"without it, {out} of them outside its box grown by the feather")
    doc.close()


# ---- each way a clip is drawn -----------------------------------------------------

def turned_rows(client):
    doc = Doc(client, "turned")
    track = doc.track()
    names = ["upright", "turned", "mirrored"]
    clips = [doc.place(media(f"{name}.mov"), track, i * SEC, (i + 1) * SEC)
             for i, name in enumerate(names)]
    sizes = {(m["width"], m["height"]) for m in doc.project()["media"]}
    sharp = doc.shot()
    for rows, amount in ((("T1", "T2"), 0.5), (("T3", "T3"), 0.2)):
        if not need(*rows):
            continue
        doc.video(clips, filters=blur(amount))
        shots = [doc.shot(i * SEC + SEC // 2) for i in range(3)]
        moved = worst_outside(sharp, shots[0], (0, 0, 0, 0))
        for name, what, shot in zip(rows, names[1:], shots[1:]):
            worst = worst_outside(shots[0], shot, (0, 0, 0, 0))
            check(name, sizes == {(W, H)} and moved > 16 and worst <= 2,
                  f"a video stored {what}, Blur {amount * 100:g} %: {worst}/255 from its upright twin "
                  f"(at most 2; the Blur itself moves {moved})")
    doc.close()


def matte_doc(client, name, kind):
    """`name`'s picture on a `kind` matte track, white behind it."""
    doc = Doc(client, f"matte-{name.split('.')[0]}-{kind}")
    clip = doc.place(media(name))
    track = doc.project()["clips"][0]["track"]
    doc.call("set_track", track=track, matte=kind)
    before = [t["id"] for t in doc.project()["tracks"]]
    doc.call("add_track", index=before.index(track))
    behind = next(t["id"] for t in doc.project()["tracks"] if t["id"] not in before)
    doc.place(media("white.png"), behind, 0, SEC)
    return doc, clip


def matte_row(client):
    doc, clip = matte_doc(client, "card-hard.png", "alpha")
    hard = doc.shot()
    doc.video(clip, filters=HALF)
    cut = doc.shot()
    doc.close()
    doc = Doc(client, "card")
    clip = doc.place(media("card-hard.png"))
    doc.video(clip, filters=HALF)
    card = doc.shot()
    doc.close()
    worst = worst_outside(cut, card, (0, 0, 0, 0))
    spread = math.sqrt(variance(lines(cut, "x"), CARD[2]) or 0)
    before = math.sqrt(variance(lines(hard, "x"), CARD[2]) or 0)
    check("M1", worst <= 2 and abs(spread / (12 * SPREAD) - 1) <= 0.1 and before < 1,
          f"an alpha matte, Blur 50 %: the cut is {worst}/255 from the blurred card's alpha (at most 2), "
          f"its edge {spread:.2f} px wide (wanted {12 * SPREAD:.2f}; {before:.2f} with no Blur)")


def block_row(client):
    doc = Doc(client, "blocks")
    clip = doc.place(media("plain-a.png"))
    doc.video(clip, filters=filters(("pixelate", 0.5)) + HALF)
    shot = doc.shot()
    doc.close()
    # A pixel whose centre lies on the line between two blocks may fall to either, and is left out.
    block, seen, split = 32.5, {}, 0
    across, down = ([(i, math.floor((i + 0.5) / block)) for i in range(side) if (i + 0.5) % block]
                    for side in (W, H))
    for y, row in down:
        for x, column in across:
            at = (y * W + x) * 4
            pixel = bytes(shot.data[at:at + 3])
            split += seen.setdefault((column, row), pixel) != pixel
    check("X1", not split and len(set(seen.values())) > 50,
          f"Pixelate 50 % and Blur 50 %: {len(seen)} blocks, {len(set(seen.values()))} colours, {split} "
          f"pixels unlike their block's first")


CARD = (400, 200, 640, 500)
MIDDLE = (600, 320, 680, 400)


def drawn_rows(client):
    def row(name, what, doc, clip, box=MIDDLE, t=SEC // 2, near=(124, 131), control=60, **patch):
        """One-pixel stripes drawn `what` way: flat grey under a Blur, and not without one."""
        doc.video(clip, filters=[], **patch)
        bare, _ = flat(doc.shot(t), box)
        doc.video(clip, filters=HALF)
        left, mean = flat(doc.shot(t), box)
        check(name, bare > control and left <= 3 and near[0] <= mean <= near[1],
              f"{what}: contrast {left}/255 (at most 3) at {mean:.1f}; CONTROL {bare}/255 with no Blur")
        doc.close()

    if "D1" in hide.selected:
        doc = Doc(client, "moving")
        clip = doc.place(media("stripes-1y.png"), until=SEC)
        doc.moving(clip, x=400)
        row("D1", "moving across with Motion Blur", doc, clip, motion_blur=0.5)
    if "D2" in hide.selected:
        doc = Doc(client, "shadow")
        clip = doc.place(media("card-hard.png"))
        doc.video(clip, shadow={"color": [1, 1, 1, 1], "opacity": 1, "blur": 0, "distance": 300,
                                "angle": 0})
        spreads = []
        for used in ([], HALF):
            doc.video(clip, filters=used)
            spreads.append(math.sqrt(variance(lines(doc.shot(), "x"), CARD[2] + 300, 90) or 0))
        check("D2", spreads[0] < 1 and abs(spreads[1] / (12 * SPREAD) - 1) <= 0.1,
              f"its shadow's edge, no blur of its own: {spreads[1]:.2f} px wide (wanted "
              f"{12 * SPREAD:.2f}); CONTROL {spreads[0]:.2f} with no Blur")
        doc.close()
    if "D3" in hide.selected:
        doc = Doc(client, "reflection")
        clip = doc.place(media("stripes-1x.png"))
        row("D3", "its reflection", doc, clip, (600, 500, 680, 580), y=-H // 2,
            reflection={"opacity": 1, "height": 1, "gap": 0, "falloff": 0})
    if "D4" in hide.selected:
        doc = Doc(client, "filmed")
        clip = doc.place(media("stripes-1x.png"))
        row("D4", "filmed in 3D", doc, clip, near=(100, 155), control=15,
            stage={"tilt": 5, "turn": -10, "framing": 1})
    if "D5" in hide.selected:
        doc = Doc(client, "nested")
        clip = doc.place(media("stripes-1x.png"))
        doc.call("nest", clips=[clip])
        project = doc.project()
        outer = next(c["id"] for c in project["clips"] if c["source"].get("kind") == "nest")
        doc.video(outer, rotation=10)
        doc.scope = {"scope": project["nests"][-1]["id"]}
        row("D5", "in a turned nest", doc, clip)
    if "D6" in hide.selected:
        doc = Doc(client, "dissolve")
        clip = doc.place(media("stripes-1x.png"), until=2 * SEC)
        doc.call("nest", clips=[clip])
        project = doc.project()
        first = next(c["id"] for c in project["clips"] if c["source"].get("kind") == "nest")
        doc.call("split", clips=[first], at=SEC)
        halves = sorted(doc.project()["clips"], key=lambda c: c["start"])
        doc.call("add_transition", clip=halves[1]["id"], kind="cross_dissolve", duration=SEC // 2,
                 align="after")
        halves = sorted(doc.project()["clips"], key=lambda c: c["start"])
        at = halves[1]["start"] + 5 * FRAME
        check("D6", halves[0]["start"] + halves[0]["duration"] > at and halves[1].get("transition_in"),
              f"the nest clip's halves overlap at {at / SEC:.2f} s")
        doc.scope = {"scope": doc.project()["nests"][-1]["id"]}
        row("D6", "in a nest's dissolve", doc, clip, t=at)


def fault_rows(client):
    doc = Doc(client, "fault")
    clip = doc.place(media("plain-a.png"))
    for what, used in (("no filter", []), ("Blur 9 %", blur(0.09))):
        doc.video(clip, filters=used)
        check("F1", doc.shot().data, f"{what} draws")
    for amount in (1, 0.12):
        doc.video(clip, filters=blur(amount))
        out = hide.WORK / f"frames/fault-{amount * 100:g}.png"
        try:
            doc.call("render_frame", t=SEC // 2, path=str(out))
            said = None
        except mcp.ToolError as error:
            said = str(error)
        check("F1", said is not None and not out.exists(),
              f"Blur {amount * 100:g} %, no texture: {said or 'a frame was drawn'}")
    doc.close()


# ---- against the base -------------------------------------------------------------

LOW = (("Blur 9 %", blur(0.09)), ("two Blurs at 6 %", blur(0.06, 2)))
STRONG = ((f"Blur {(MEET + 0.01) * 100:.4g} %", blur(MEET + 0.01)), ("Blur 50 %", HALF),
          ("Blur 100 %", BLUR))


def still_clips(client, tag, light=LOW, cards=()):
    """B1's frames, and H1's with other strengths, `cards`' on the three cards only: (what, shot)."""
    left, right = (200, 200, 500, 480), (600, 180, 1000, 520)
    text = {"content": "FRAME JOB 704", "size": 150, "color": [1, 0.8, 0.2, 1]}
    mixed = [region(left, "blur", feather=20), region(right)]
    for name, path, words in (("still", media("card.png"), None), ("video", media("card.mp4"), None),
                              ("text", None, text)):
        doc = Card(client, tag, name, path, words)
        yield doc.draw("no filter")
        yield doc.draw("Sharpen", filters=filters(("sharpen", 0.8)))
        yield doc.draw("Pixelate", filters=filters(("pixelate", 0.5)))
        yield doc.draw("a Blur region", obscure=[region(right, "blur", feather=20)])
        yield doc.draw("regions of both kinds", obscure=mixed)
        yield doc.draw("regions of both kinds, Sharpen", obscure=mixed, filters=filters(("sharpen", 1)))
        for what, used in (*light, *cards):
            yield doc.draw(what, filters=used)
        doc.close()
    doc = Doc(client, f"{tag}-shape")
    clip = doc.call("add_shape_clip", track=doc.track(), at=0, duration=SEC, shape={
        "kind": "rectangle", "width": 500, "height": 300, "stroke": None,
        "fill": [0.9, 0.3, 0.2, 1]})["new_clips"][0]
    doc.video(clip, shadow={"color": [0, 0.5, 1, 1], "opacity": 0.8, "blur": 20, "distance": 40})
    yield "a shape with a shadow", doc.shot()
    for what, used in light:
        doc.video(clip, filters=used)
        yield f"a shape with a shadow, {what}", doc.shot()
    doc.close()
    whole = {"crop": {"l": 0, "t": 0, "r": 0, "b": 0}}
    below = {"shadow": {"color": [0, 0, 0, 1], "opacity": 0.8, "blur": 20, "distance": 30},
             "reflection": {"opacity": 0.5, "height": 0.5, "gap": 4, "falloff": 1}}
    for what, used in light:
        doc = Card(client, tag, "placed", media("card.png"))
        yield doc.draw(f"{what}, cropped", crop=CROP, filters=used)
        yield doc.draw(f"{what}, Zoom 2", **whole, spotlight=LIGHT, filters=used)
        yield doc.draw(f"{what}, Pixelate", filters=used + filters(("pixelate", 0.5)))
        yield doc.draw(f"{what}, Sharpen", filters=used + filters(("sharpen", 1)))
        yield doc.draw(f"{what}, a region", obscure=[region(right)], filters=used)
        yield doc.draw(f"{what}, regions of both kinds", obscure=mixed, filters=used)
        yield doc.draw(f"{what}, shadow and reflection", scale=0.6, filters=used, **below)
        doc.close()
        doc = cut_card(client, tag, "cut", media("card.png"))
        yield doc.draw(f"{what}, Remove Background", filters=used)
        doc.close()
        doc = Card(client, tag, "moving", media("card.png"))
        doc.moving(doc.clip, x=400)
        yield doc.draw(f"{what}, Motion Blur", motion_blur=0.5, filters=used)
        doc.close()
        doc = Card(client, tag, "filmed", media("card.png"))
        yield doc.draw(f"{what}, filmed in 3D", stage={"tilt": 20, "turn": -25}, filters=used)
        doc.close()
        doc, clip = matte_doc(client, "card.png", "luma")
        doc.video(clip, filters=used)
        yield f"{what}, as a luma matte", doc.shot()
        doc.close()
        doc = Card(client, tag, "nested", media("card.png"))
        doc.video(doc.clip, filters=used)
        doc.call("nest", clips=[doc.clip])
        outer = next(c["id"] for c in doc.project()["clips"] if c["source"].get("kind") == "nest")
        doc.video(outer, rotation=10, scale=0.8)
        yield f"{what}, in a nest", doc.shot()
        doc.close()


def covered_clips(client, tag):
    """B2's frames: (what, shot, the box compared, or None for the whole frame)."""
    for kind in ("png", "mov"):
        doc = cut_card(client, tag, f"white-{kind}", media(f"white.{kind}"))
        for where, crop in (("", {}), (", cropped", {"crop": CROP})):
            yield (*doc.draw(f"Remove Background, Blur 50 %{where}", filters=HALF, **crop), None)
        doc.close()
    doc = Card(client, tag, "covered", media("plain-a.png"))
    yield (*doc.draw("a Blur region's full cover", obscure=[region(AROUND, "blur")], filters=HALF),
           grown(AROUND, -1))
    yield (*doc.draw(f"a Blur region's full cover, Feather {FEATHER}", obscure=FEATHERED, filters=HALF),
           grown(HIDDEN, -FEATHER // 2 - 1))
    doc.close()


def kept_half():
    """The app kept before slight Blurs were drawn at full size: (executable, reason)."""
    note = BASE / "half.json"
    kept = json.loads(note.read_text()) if note.exists() else {}
    if kept.get("config") != proof_app.config():
        return None, f"the app kept at {note} is {kept.get('config')}, this run is {proof_app.config()}"
    if not Path(kept["app"]).exists():
        return None, f"{kept['app']} is gone"
    return proof_app.executable(kept["app"]), None


def half_rows(binary):
    other, reason = kept_half()
    if reason:
        check("H1", False, f"no app to compare with: {reason}")
        return

    def body(client, _):
        drawn = list(still_clips(client, "strong", STRONG, [("four at 100 %", BLURS)]))
        doc = Doc(client, "strong-background", size=(1080, 1920))
        clip = doc.place(media("card.png"))
        doc.call("add_blurred_background", clip=clip)
        drawn.append(("a blurred background", doc.shot()))
        doc.close()
        return drawn

    now, then = (hide.instance(app, tag, body, CANNED) for app, tag in (
        (binary, "tree-strong"), (other, "half-strong")))
    moved = {what: largest(a, b) for (what, a), (_, b) in zip(now, then) if a.hash != b.hash}
    check("H1", now and [w for w, _ in now] == [w for w, _ in then] and not moved,
          f"{len(now) - len(moved)}/{len(now)} frames, with no Blur or one of {(MEET + 0.01) * 100:.4g} % up, byte-equal to the "
          f"app kept with half size throughout; the worst difference {max(moved.values(), default=0)}/255"
          + (f"; moved: {moved}" if moved else ""))


def base_rows(binary):
    if need("H1"):
        half_rows(binary)
    if not need("B1", "B2", "B3", "B4", "B5"):
        return
    other, sha, reason = hide.base_app()
    if reason:
        for name in ("B1", "B2", "B3", "B4", "B5"):
            check(name, False, f"no base app: {reason}")
        return

    def body(tag):
        def drawn(client, _):
            return (list(still_clips(client, tag)) if need("B1") else [],
                    list(covered_clips(client, tag)) if need("B2") else [],
                    edge_variances(client, tag) if need("B3") else {},
                    stripe_contrasts(client, tag, RISING) if need("B4") and tag == "base" else {},
                    shimmer(client, tag, SLIDING) if need("B5") else {})
        return drawn

    now = hide.instance(binary, "tree", body("tree"), CANNED)
    then = hide.instance(other, "base", body("base"), CANNED)
    if need("B1"):
        moved = [what for (what, a), (_, b) in zip(now[0], then[0]) if a.hash != b.hash]
        check("B1", now[0] and len(now[0]) == len(then[0]) and not moved,
              f"{len(now[0]) - len(moved)}/{len(now[0])} frames byte-equal to {sha[:8]}"
              + (f"; moved: {moved}" if moved else ""))
        shots = {what: shot.hash for what, shot in now[0]}
        check("B1", shots["still: no filter"] != shots["still: Blur 9 %"]
              and shots["still: Blur 9 %"] != shots["cut: Blur 9 %, Remove Background"],
              "CONTROL: the 9 % Blur draws, and the canned mask cuts")
    if need("B2"):
        for (what, a, box), (_, b, _) in zip(now[1], then[1]):
            worst = max((d for x, y, d in differing(a, b) if box is None or within(box, x, y)), default=0)
            levels = set(a.data[0::4])
            check("B2", worst <= 1 and len(levels) > 8, f"{what}: {worst}/255 from the base's (at most 1)")
    if need("B3"):
        for key, pair in now[2].items():
            amount, count, axis = key
            got, was = spread_of(pair), spread_of(then[2][key])
            check("B3", got and was and abs(got / was - 1) <= 0.1,
                  f"{amount * 100:.4g} %{' × 4' if count == 4 else ''} "
                  f"{'across' if axis == 'x' else 'down'}: {got and round(got, 2)} px, the base's {was and round(was, 2)}")
    if need("B4"):
        rise = {key: max(v - min(values[:i + 1]) for i, v in enumerate(values))
                for key, values in then[3].items()}
        check("B4", rise[(1, "x")] > 20,
              f"CONTROL: the base's one-pixel stripes across come back by {rise[(1, 'x')]}/255: "
              f"{then[3][(1, 'x')]}; RECORD down, by {rise[(1, 'y')]}: {then[3][(1, 'y')]}")
    if need("B5"):
        for amount in SLIDING:
            got, was = now[4][amount], then[4][amount]
            said = f"the screen picture sliding, {amount * 100:g} %: {got}/255, the base's Blur {was}"
            if amount in SLIGHT:
                check("B5", got <= was + 2, f"{said} (at most 2 more)")
            else:
                print(f"  RECORD B5 {said}", flush=True)


# ---- the sheets for the owner -----------------------------------------------------

FOOTAGE = HERE / "media/creator/S-KEY1/source.mov"
FOOTAGE_AT = 60 * SEC
SCREEN = ROOT / "docs/site/src/assets/screens/04-editor.window.light.webp"
TODAY, NEW = "Today's Blur", "New smooth Blur"


def kept_base():
    """The app `--base` kept of this configuration, or None."""
    note = BASE / "base.json"
    kept = json.loads(note.read_text()) if note.exists() else {}
    if kept.get("config") != proof_app.config() or not Path(kept.get("app", "")).exists():
        return None, None
    return proof_app.executable(kept["app"]), kept["sha"]


def named(amount):
    return f"{amount * 100:.3g}"


def make_moving():
    """`moving.mov`, the screen picture sliding one of its own pixels a frame (the media moves, not the
    clip), and `still.png`, its first frame."""
    ffmpeg("-i", SCREEN, "-pix_fmt", "rgb24", media("screen.png"))
    ffmpeg("-loop", 1, "-framerate", 30, "-t", 5, "-i", media("screen.png"), "-vf",
           f"crop={W}:{H}:n:539", "-c:v", "rawvideo", "-pix_fmt", "argb", "-tag:v", "raw ",
           media("moving.mov"))
    ffmpeg("-i", media("screen.png"), "-vf", f"crop={W}:{H}:0:539", media("still.png"))


def sheet_frames(client, tag):
    """name → the PNG of it this app draws, and the movie's export."""
    made = {}
    folder = hide.WORK / "frames" / tag

    def keep(doc, name, t):
        out = folder / f"{name}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        doc.call("render_frame", t=t, path=str(out))
        made[name] = str(out)

    for name, path, at in (("person", FOOTAGE, FOOTAGE_AT), ("screen", media("screen.png"), 0)):
        doc = Doc(client, f"{tag}-{name}-tall", size=(1080, 1920))
        clip = doc.place(path)
        found = doc.project()["media"][0]
        doc.video(clip, scale=1080 / found["width"])
        doc.call("add_blurred_background", clip=clip)
        keep(doc, f"{name}-background", at)
        doc.close()
        doc = Doc(client, f"{tag}-{name}-flat", size=(found["width"] // 2 * 2, found["height"] // 2 * 2))
        clip = doc.place(path)
        for amount in (0.09, 0.12, 0.2, MEET - 0.01, MEET + 0.01, 0.5):
            doc.video(clip, filters=blur(amount))
            keep(doc, f"{name}-{named(amount)}", at)
        doc.close()
    doc = Doc(client, f"{tag}-moving-text")
    clip = doc.place(media("moving.mov"))
    doc.video(clip, filters=blur(0.12))
    made["movie"] = str(folder / "moving.mov")
    client.export_with({"project": str(doc.path), "preset": "prores_422", "path": made["movie"]})
    doc.close()
    return made


def sheets(binary):
    other, sha = kept_base()
    if other is None:
        print("sheets: no base app of this configuration is kept; run --base first")
        return 2
    missing = [str(p) for p in (FOOTAGE, SCREEN) if not p.exists()]
    if missing:
        print(f"sheets: missing {', '.join(missing)}")
        return 2
    out = BASE / "sheets"
    out.mkdir(parents=True, exist_ok=True)
    make_moving()
    now = hide.instance(binary, "sheets-tree", lambda client, _: sheet_frames(client, "tree"))
    then = hide.instance(other, "sheets-base", lambda client, _: sheet_frames(client, "base"))
    tool = hide.WORK / "smooth-blur-sheet"
    swift_build.build(sources=[str(HERE / "smooth_blur_sheet.swift")], output=tool)

    def lay(name, title, note, panels, columns=2, approved=False):
        if approved and (out / f"{name}.png").exists():
            print(f"  {out / name}.png, kept: approved 2026-12-31", flush=True)
            return
        spec = hide.WORK / f"{name}.json"
        spec.write_text(json.dumps({"out": str(out / f"{name}.png"), "title": title, "note": note,
                                    "columns": columns, "panels": panels}))
        made = subprocess.run([str(tool), str(spec)], capture_output=True, text=True, timeout=300)
        if made.returncode:
            raise RuntimeError(made.stderr.strip())
        print(f"  {out / name}.png, {made.stdout.strip()}", flush=True)

    def pair(name, label, crop=None, scale=1):
        return [{"png": made[name], "label": f"{whose}, {label}", "scale": scale,
                 **({"crop": crop} if crop else {})} for whose, made in ((TODAY, then), (NEW, now))]

    lay("1-blurred-background", "A blurred background, Blur 100 %",
        "The whole frame of a 1080 × 1920 project, at half size", columns=4, approved=True, panels=[
            *pair("person-background", "100 %", scale=0.5),
            *pair("screen-background", "100 %", scale=0.5)])
    lay("2-blurred-background-close", "The same backgrounds, close",
        "Every pixel drawn twice as large", [
            *pair("person-background", "100 %", [330, 1290, 420, 380], 2),
            *pair("screen-background", "100 %", [40, 1340, 420, 220], 2)], approved=True)
    person, screen = [1500, 1040, 900, 640], [0, 600, 900, 640]
    lay("3-half-strength", "Blur 50 %", "Actual pixels", [
        *pair("person-50", "50 %", person), *pair("screen-50", "50 %", screen)],
        approved=True)
    near_person, near_screen = [1700, 1160, 450, 320], [180, 880, 450, 320]
    under, over = named(MEET - 0.01), named(MEET + 0.01)
    for name, amount, what in (
            ("4-low-strength-unchanged", "9", "At 9 % or less nothing changes"),
            ("5-low-strength-changed", "12", "Just above where the drawing changes: at full size"),
            ("7-slight-20-percent", "20", "A slight Blur, drawn at full size"),
            ("8-below-the-meeting", under, "The strongest Blur drawn at full size, near enough"),
            ("9-above-the-meeting", over, "The slightest Blur drawn at half size, near enough")):
        note = f"{what}. Every pixel drawn twice as large"
        lay(name, f"Blur {amount} %", note, [*pair(f"person-{amount}", f"{amount} %", near_person, 2),
                                             *pair(f"screen-{amount}", f"{amount} %", near_screen, 2)])
    # The movie: each app's own export, a strip above it with the two labels.
    blank = hide.WORK / "blank.png"
    write_png(blank, 1280, 1, b"\x21" * (1280 * 3))
    head = hide.WORK / "head.png"
    spec = hide.WORK / "head.json"
    spec.write_text(json.dumps({"out": str(head), "title": "", "note": "", "columns": 2, "panels": [
        {"png": str(blank), "scale": 1, "label": f"{whose}, 12 %, moving one pixel a frame"}
        for whose in (TODAY, NEW)]}))
    subprocess.run([str(tool), str(spec)], check=True, capture_output=True, timeout=60)
    movie = out / "6-moving-text-12-percent.mp4"
    close = "crop=640:360:40:280,scale=1280:720:flags=neighbor"
    ffmpeg("-i", then["movie"], "-i", now["movie"], "-loop", 1, "-framerate", 30, "-i", head,
           "-filter_complex", f"[0:v]{close}[a];[1:v]{close}[b];[a]pad=1304:720:0:0:0x212121[l];"
           "[l][b]hstack[v];[2:v]crop=2584:60:24:12[h];[h][v]vstack=shortest=1,format=yuv420p",
           "-t", 5, "-c:v", "libx264", "-crf", 8, "-preset", "slow", "-movflags", "+faststart", movie)
    print(f"  {movie}", flush=True)
    (out / "sheets.md").write_text(
        f"# The smooth Blur, before and after\n\nDrawn by the app of {sha[:8]} (\"{TODAY}\") and by this "
        f"tree's (\"{NEW}\"): the same project, frame and Amount.\n\n"
        f"- Person: `{FOOTAGE.relative_to(ROOT)}` at {FOOTAGE_AT // SEC} s.\n"
        f"- Screen: `{SCREEN.relative_to(ROOT)}`.\n"
        "- Sheets 1 and 2: Add Blurred Background at 100 % in a 1080 × 1920 project. Sheet 3: Blur 50 %. "
        "The owner approved these on 2026-12-31, and they are kept as they were.\n"
        "- Sheet 4: 9 %, where nothing changes. Sheet 5: 12 %. Sheet 7: 20 %. Sheets 5 and 7 are now drawn "
        "at full size.\n"
        f"- Sheets 8 and 9: {under} % and {over} %, either side of where full size gives way to half size. "
        f"The owner agreed to full size up to \"about 25 %\"; the measured meeting point is "
        f"{named(MEET)} %, which they accepted on 2027-01-01 before seeing these.\n"
        "- The movie, 6: the screen picture sliding one of its own pixels a frame, 12 %, each pixel drawn "
        "twice as large.\n\nThey show the owner's face: never commit, post or upload them.\n")
    dark = []
    drawn = [Path(path) for made in (then, now) for name, path in made.items() if name != "movie"]
    for png in sorted(out.glob("*.png")) + drawn:
        levels = hide.Shot(png).data[1::4]
        if max(levels) - min(levels) < 32:
            dark.append(f"{png.parent.name}/{png.name}")
    print(f"sheets: {len(list(out.glob('*.png')))} PNGs and a movie in {out}"
          + (f"; BLANK: {dark}" if dark else "; none blank"))
    return 1 if dark else 0


# ---- timing -----------------------------------------------------------------------

CASES = [("a plain clip", []), ("Blur 9 %", blur(0.09)), ("Blur 12 %", blur(0.12)),
         ("Blur 20 %", blur(0.2)), ("Blur under the meeting point", blur(MEET - 0.01)),
         ("Blur 50 %", HALF), ("Blur 100 %", BLUR), ("four at 100 %", BLURS)]


def library(source, name):
    """`source`'s shader as a metallib."""
    air, out = hide.WORK / f"{name}.air", hide.WORK / name / "default.metallib"
    out.parent.mkdir(exist_ok=True)
    for argv in (["metal", "-c", str(source), "-o", str(air)], ["metallib", str(air), "-o", str(out)]):
        made = subprocess.run(["xcrun", "-sdk", "macosx", *argv], capture_output=True, text=True,
                              timeout=300)
        if made.returncode:
            raise RuntimeError(made.stderr[-400:])
    return out


def bench_times(sha, smoke):
    shader = hide.WORK / "base.metal"
    shown = subprocess.run(["git", "-C", str(ROOT), "show", f"{sha}:{SHADER}"], capture_output=True,
                           text=True, check=True, timeout=60)
    shader.write_text(shown.stdout)
    base = library(shader, "bench-base")
    tree = library(ROOT / SHADER, "bench")
    entry = tree.parent / "main.swift"
    shutil.copyfile(HERE / "smooth_blur_bench.swift", entry)
    bench = tree.parent / "smooth-blur-bench"
    swift_build.build(sources=[str(p) for p in swift_build.app_sources()] + [str(entry)],
                      output=bench, defines=["FRAMEJOB_DEV_TOOLS"], optimize=True)
    out = hide.WORK / "bench.json"
    ran = bounded.run([str(bench), "--base", str(base), "--width", "3840", "--height", "2160",
                       "--frames", "20" if smoke else "200", "--rounds", "1" if smoke else "3",
                       "--out", str(out)], 900)
    if ran["rc"] != 0:
        raise RuntimeError(f"the bench: {ran['stderr'][-400:]}")
    return {(name, tag): values for name, by in json.loads(out.read_text()).items()
            for tag, values in by.items()}


def app_times(binary, other, smoke):
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=3840x2160:r=30:d=8", "-c:v", "libx264", "-preset",
           "ultrafast", "-pix_fmt", "yuv420p", media("clock.mp4"))
    figures = {}

    def tree(client, _):
        def base(second, _):
            docs = {"tree": hide.timing_doc(client, "tree"), "base": hide.timing_doc(second, "base")}
            for turn in range(1 if smoke else 3):
                for what, used in CASES:
                    for tag, (doc, clip) in docs.items():
                        doc.video(clip, filters=used)
                        doc.shot()
                        answer = doc.play(1 if smoke else 5)
                        figures.setdefault((what, tag), []).append(answer["compose_ms"]["mean"])
                        print(f"  round {turn + 1} {tag} {what}: {answer['compose_ms']}", flush=True)
            for doc, _ in docs.values():
                doc.close()
        hide.instance(other, "timing-base", base)
    hide.instance(binary, "timing-tree", tree)
    return figures


def timing(binary, smoke):
    other, sha = kept_base()
    if other is None:
        print("timing: no base app of this configuration is kept; run --base first")
        return 2
    marked = " UNMEASURED (--smoke)" if smoke else ""
    for kind, figures in (("graphics card, bench", bench_times(sha, smoke)),
                          ("whole frame, app", app_times(binary, other, smoke))):
        plain = {tag: sum(v) / len(v) for (what, tag), v in figures.items() if what == CASES[0][0]}
        for what, _ in CASES:
            line = []
            for tag in ("tree", "base"):
                values = figures[(what, tag)]
                mean = sum(values) / len(values)
                line.append(f"{tag} {mean:.3f} ms ({min(values):.3f} to {max(values):.3f}), "
                            f"{mean - plain[tag]:+.3f} over a plain clip")
            limit = "" if what == CASES[0][0] else f"; the line is {8 if 'four' in what else 2} ms"
            print(f"  RECORD{marked} {kind}, {what}: {'; '.join(line)}{limit}", flush=True)
    return 0


# ---- running ----------------------------------------------------------------------

def make_media():
    if need("E1", "J1"):
        every, at = STROKE_EVERY, STROKE_EVERY // 2
        grey(media("strokes-x.png"), W, H, lambda x, y: 255 * (x % every != at))
        grey(media("strokes-y.png"), W, H, lambda x, y: 255 * (y % every != at))
    if need("W1", "J1", "B5"):
        make_moving()
    if need("S0", "S1", "B4", "J1", "D1", "D3", "D4", "D5", "D6"):
        for pitch in (1, 3):
            grey(media(f"stripes-{pitch}x.png"), W, H, lambda x, y, p=pitch: x // p % 2 * 255)
            grey(media(f"stripes-{pitch}y.png"), W, H, lambda x, y, p=pitch: y // p % 2 * 255)
    if need("S2", "B3"):
        for odd in (0, 1):
            grey(media(f"edge-x{odd}.png"), W, H, lambda x, y, o=odd: 255 * (x >= W // 2 + o))
            grey(media(f"edge-y{odd}.png"), W, H, lambda x, y, o=odd: 255 * (y >= H // 2 + o))
    if need("A1", "A2"):
        for axis in "xy":
            grey(media(f"stored-{axis}.png"), 960, H,
                 lambda x, y, a=axis: 255 * (x >= 480 if a == "x" else y >= H // 2))
            ffmpeg("-loop", 1, "-framerate", 10, "-t", 1, "-i", media(f"stored-{axis}.png"), "-vf",
                   "setsar=4/3", "-c:v", "rawvideo", "-pix_fmt", "argb", "-tag:v", "raw ",
                   media(f"wide-pixels-{axis}.mov"))
    if need("O1"):
        grey(media("odd-x.png"), 1279, 719, lambda x, y: 255 * (abs(x - 639) <= 10))
        grey(media("odd-y.png"), 1279, 719, lambda x, y: 255 * (abs(y - 359) <= 10))
    if need("K1", "K2", "K3", "R1", "X1", "F1", "B2", "T1", "T2", "T3"):
        hide.make_pair("plain", hide.box_spans(HIDDEN))
    if need("P1", "P2"):
        hide.make_pointer()
        # The same pointer 1 px inside HIDDEN's right edge, in reach of a slight Blur.
        shutil.copyfile(media("pointer.mov"), media("pointer-near.mov"))
        cursor = json.loads(media("pointer.fjcursor").read_text())
        cursor["moves"]["x"] = [(HIDDEN[2] - 1 - hide.POINTER) * 50]
        media("pointer-near.fjcursor").write_text(json.dumps(cursor))
    if need("T1", "T2", "T3"):
        # An asymmetric picture, as uncompressed movies: upright, stored turned, stored mirrored.
        for name, how, flags in (("upright", "null", []), ("turned", "transpose=1", ["-display_rotation", "90"]),
                                 ("mirrored", "hflip", ["-display_hflip"])):
            stored = media(f"{name}-stored.mov")
            ffmpeg("-loop", 1, "-framerate", 10, "-t", 1, "-i", media("plain-a.png"), "-vf", how,
                   "-c:v", "rawvideo", "-pix_fmt", "argb", "-tag:v", "raw ", stored)
            ffmpeg(*flags, "-i", stored, "-c", "copy", media(f"{name}.mov"))
            stored.unlink()
    if need("M1", "D2"):
        pixels = bytearray()
        for y in range(H):
            row = bytearray(b"\xff\xff\xff\x00" * W)
            if CARD[1] <= y < CARD[3]:
                row[CARD[0] * 4 + 3:CARD[2] * 4:4] = b"\xff" * (CARD[2] - CARD[0])
            pixels += row
        write_png(media("card-hard.png"), W, H, pixels, channels=4)
    if need("M1", "B1", "B2", "H1"):
        write_png(media("white.png"), W, H, b"\xff" * (W * H * 3))
    if need("B2"):
        ffmpeg("-loop", 1, "-framerate", 30, "-t", 1, "-i", media("white.png"), "-c:v", "rawvideo",
               "-pix_fmt", "argb", "-tag:v", "raw ", media("white.mov"))
    if need("B1", "H1"):
        ffmpeg("-f", "lavfi", "-i", f"testsrc2=s={W}x{H}", "-frames:v", 1, media("card.png"))
        ffmpeg("-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:r=30:d=1", "-c:v", "libx264", "-pix_fmt",
               "yuv420p", media("card.mp4"))


def app_rows(binary):
    def body(client, _):
        for names, rows in ((("S0", "S1"), stripe_rows), (("S2",), edge_rows), (("E1",), stroke_rows),
                            (("W1",), shimmer_rows), (("J1",), meeting_rows),
                            (("A1", "A2", "O1"), shape_rows), (("K1", "K2", "K3"), hidden_rows),
                            (("P1", "P2"), pointer_rows), (("R1",), feather_row),
                            (("T1", "T2", "T3"), turned_rows), (("M1",), matte_row), (("X1",), block_row),
                            (DRAWN, drawn_rows)):
            scored(names, rows, client)

    scored(APP_ROWS, hide.instance, binary, "app", body)
    scored(("F1",), hide.instance, binary, "fault", lambda client, _: fault_rows(client),
           ["-RCDevBlurFault", "YES"])
    scored(BASE_ROWS, base_rows, binary)


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(hide.WORK / "tree"))
    if made is None:
        return None, reason
    for path, anchor, replacement in MUTANTS[name][1]:
        target = Path(made) / path
        text = target.read_text()
        if text.count(anchor) != 1:
            return None, f"the anchor occurs {text.count(anchor)} times in {path}"
        target.write_text(text.replace(anchor, replacement))
    app, reason = tree_copy.build_app(Path(made), hide.BUILD_BOUND)
    return (proof_app.executable(app), None) if app else (None, reason)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--base", action="store_true")
    parser.add_argument("--sheets", action="store_true")
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    selected, folder = {*APP_ROWS, "F1", "L1"}, "run"
    if args.mutant:
        selected, folder = set(MUTANTS[args.mutant][0]), args.mutant
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        if selected - set(ROWS):
            print(f"unknown rows: {sorted(selected - set(ROWS))}")
            return 2
    elif args.base:
        selected = {*BASE_ROWS, "L1"}
    if args.base:
        folder = "run-base"
    if args.sheets or args.timing:
        selected, folder = set(), "sheets-run" if args.sheets else "timing"
    # The helpers taken from `hide_first_proof.py` read its module's own globals.
    hide.BASE, hide.WORK, hide.selected = BASE, BASE / folder, selected
    if hide.WORK.exists():
        tree_copy.remove_tree(str(hide.WORK))
    (hide.WORK / "home").mkdir(parents=True)
    (hide.WORK / "media").mkdir()
    binary = Path(args.app) if args.app else None
    if args.mutant:
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    elif binary is None:
        binary = proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    if args.sheets:
        return sheets(binary)
    if args.timing:
        return timing(binary, args.smoke)
    make_media()
    app_rows(binary)
    failed = sorted(n for n, runs in hide.results.items() if not all(ok for ok, _ in runs))
    lost = sorted(selected - set(hide.results))
    print(f"\n{len(hide.results) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {failed}" if failed else "") + (f"; never scored {lost}" if lost else ""))
    if args.mutant:
        kept = [n for n in MUTANTS[args.mutant][0] if n not in failed]
        print(f"MUTANT {args.mutant} " + (f"SURVIVED {', '.join(kept)}" if kept else
                                          f"CAUGHT by {', '.join(failed)}"))
        tree_copy.remove_tree(str(hide.WORK / "tree"))
        return 1 if kept else 0
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
