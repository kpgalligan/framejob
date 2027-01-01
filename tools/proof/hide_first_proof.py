#!/usr/bin/env python3
"""HIDE: a clip's hidden regions are hidden before a filter reads it (spec §11 WF-6, #917).

    python3 tools/proof/hide_first_proof.py [--only ROWS] [--base] [--timing]
                                            [--mutant NAME] [--app PATH]

Drives its own instance on a scratch home. One measure for the leak: two pictures, A and B, equal
everywhere but on picture a region hides whole, laid at 0–1 s and 1–2 s of one track with one set of
settings. "Equal" is A's frame and B's as the same bytes at each of three doors: `render_frame`'s
PNG, `play_preview`'s digests, and the decoded frames of a `prores_4444` export. A pixel that differs
carries hidden picture out. A is noise at 0–105; B is A plus 150 on the hidden set, except at the
centre of each 64-px block, whose four texels are what a Pixelate region at 100 % rightly shows.

- C1 (CONTROL) every pair, with its regions and filters off, differs at each door.
- K1–K5 a Pixelate region at 100 %, Feather 0, off the 64-px grid, under Blur 100 %, four Blurs,
  Sharpen 100 %, Pixelate 10 % and Pixelate 50 % (a block of 32.5 px, so its centres are not the
  region's): equal. F1 Feather 40 under Blur, the pair differing only under full cover: equal.
- Z1–Z6 a spotlight at Zoom 2, the region half on the lens's slope: a rectangle (Z1–Z3) and an
  ellipse (Z4–Z6) under Blur 100 %, Sharpen 100 %, Pixelate 50 %. The pair differs only at texels
  whose own place, or the place the lens draws them at (this script's own search), is 3 px or more
  inside the region: equal.
- T1, T2 K1 and K5 on a video turned 90° and on one mirrored. Each is a FAIL as a rotten fixture
  unless, unhidden, the pair differs only inside the region.
- W1 a Pixelate region inside a Blur region, its left edge 8 px inside the other's, under Blur
  100 %: equal. W2 the same with no filter: equal.
- P1 a recorded pointer 6 px inside a Pixelate region, under Blur 100 %: shown against not shown, at
  most 2/255 apart outside the region's box. P2 the same with a Blur region round both and no filter,
  outside the Pixelate region's box. Each is a FAIL as a rotten fixture unless, with the Pixelate
  region off, the two differ by more than 16/255 somewhere 2 px or more outside the pointer's box.
- D1–D6 W1's regions and its Blur 100 % on a clip drawn some other way: moving with Motion Blur, its
  drop shadow, its reflection, filmed in 3D, as a luma matte, inside a nest that is turned, scaled and
  half clear: equal. D2 and D3 are on a pair clear round the region and different in alpha under it.
  Each is a FAIL as a rotten fixture unless, with the regions off, the pair differs by more than
  16/255: for D2 past the clip's own picture, for D3 below the clip. D1 also unless Motion Blur
  changes the frame.
- X1 under `-RCDevHideFault YES` a frame of a clip with a region and a filter is an error, and so is
  one of a clip with a region of each kind and no filter; of a clip with a region alone it is a PNG.
- M1 K1 on a picture of 8000 × 6000: equal; the instance's memory is printed, not scored.
- L1 no `Frame Job: ` line in any log.

`--base` builds the base's app whole (`tree_copy.default_base()`), keeps it at
`work/hide-first/base`, and adds:
- B1 a clip HIDE does not touch, or must not move, is the base's bytes: see `untouched`.
- B2 a clip it changes differs from the base no further from what its regions hide than `touched`
  says, and by at most 1 level under a region's full cover.
Both run with `-RCDevAnalysisCanned YES`, for the Remove Background clips' canned masks.

`--timing` (alone; RECORD rows, nothing scored) needs the app `--base` kept: the tree and the base in
turn, three rounds of `play_preview {seconds: 5}` on a 3840 × 2160 project. Run it on a quiet Mac.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs the
mutant's rows: CAUGHT (exit 0) when one fails, SURVIVED (exit 1) otherwise. Debug by default
(`RC_PROOF_APP=release` for the record). Needs ffmpeg.
"""

import argparse
import base64
import hashlib
import json
import math
import random
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import mcp  # noqa: E402
import png_read  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

BASE = ROOT / "tools/proof/work/hide-first"
WORK = BASE / "run"
SEC = 600_000
FRAME = 20_000
W, H = 1280, 720
CALL_BOUND = 300
BUILD_BOUND = 1500
KEYS = ["K1", "K2", "K3", "K4", "K5"]
LENS = ["Z1", "Z2", "Z3", "Z4", "Z5", "Z6"]
DRAWN = ["D1", "D2", "D3", "D4", "D5", "D6"]
ROWS = ["C1", *KEYS, "F1", *LENS, "T1", "T2", "W1", "W2", "P1", "P2", *DRAWN, "X1", "M1", "B1", "B2",
        "L1"]
SHADER = "app/Resources/Shaders/Compositor.metal"
HIDE = "app/Sources/Compositor+Hide.swift"
CANNED = ["-RCDevAnalysisCanned", "YES", "-RCDevAnalysisHold", "3600"]
# name: (the rows it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "hide-after-filter": ([*KEYS, *DRAWN], [(
        HIDE, "            prepared.texture = picture\n            prepared.uniforms.hideBound = 2\n",
        "")]),
    "pixelate-left-out": (["K4", "K5"], [(
        HIDE, "($0.kind == .blur || $0.kind == .sharpen || $0.kind == .pixelate)",
        "($0.kind == .blur || $0.kind == .sharpen)")]),
    "lens-left-out": (LENS, [(
        SHADER, "    return centre + ray * (0.5 * (near + far));\n", "    return shownPx;\n")]),
    "winner-swapped": (["W1", "W2"], [(
        SHADER, "    if (winner.blur > 0.5 || winner.cover <= 0.0) {\n",
        "    if (winner.blur < 0.5 || winner.cover <= 0.0) {\n")]),
    "blur-arm-reads-raw": (["W1", "W2"], [(
        SHADER, "gatherBlur(pixelHidden, samp, uv, srcSize, r, u, cursor, hidden,",
        "gatherBlur(source, samp, uv, srcSize, r, u, cursor, hidden,")]),
    "hide-blur-reads-raw": (["W1"], [(
        HIDE, "                blurState, from: pixelHidden, into: hidden,",
        "                blurState, from: source, into: hidden,")]),
    "mixed-left-out": (["W2"], [(
        HIDE, "        hidesForFilters || hidesForRegions\n", "        hidesForFilters\n")]),
    "pointer-kept": (["P1", "P2"], [(
        SHADER, "            if (cover > 0.0) {\n", "            if (cover > 2.0) {\n")]),
    "falls-back": (["X1"], [(
        HIDE, "            let pixelState = hidePipelines.pixelState(for: source.pixelFormat)\n"
              "        else { throw HideError.noTarget }\n",
        "            let pixelState = hidePipelines.pixelState(for: source.pixelFormat)\n"
        "        else { return }\n")]),
    "unturned": (["T1"], [(
        SHADER, "    display = displayUV(codedUV, u.sourceQuarterTurns, u.sourceMirrored);\n",
        "    display = codedUV;\n")]),
}

results = {}
selected = set(ROWS) - {"B1", "B2"}


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


# ---- pictures ---------------------------------------------------------------------

# What the region hides, in the picture's own pixels: no edge on the 64-px grid, not centred.
HIDDEN = (300, 200, 780, 470)
# The Blur region round it (W1, W2, P2): its left edge 8 px outside HIDDEN's.
AROUND = (292, 120, 980, 600)
LENS_BOX = (790, 310, 970, 430)
LENS_SIZE = (500, 300)
DARK = bytes(v * 106 // 256 for v in range(256))
RAISED = bytes(min(v + 150, 255) for v in range(256))


def ffmpeg(*arguments):
    run = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, arguments)],
                         capture_output=True, text=True, timeout=600, env=bounded.child_env())
    if run.returncode != 0:
        raise RuntimeError(f"ffmpeg: {run.stderr[-400:]}")


def write_png(path, width, height, pixels, channels=3):
    """8-bit, unfiltered rows, lightly packed: fast to write, and noise does not pack anyway."""
    stride = width * channels
    raw = b"".join(b"\0" + bytes(pixels[y * stride:(y + 1) * stride]) for y in range(height))

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))

    head = struct.pack(">IIBBBBB", width, height, 8, 6 if channels == 4 else 2, 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
                     + chunk(b"IDAT", zlib.compress(raw, 1)) + chunk(b"IEND", b""))


def noise(width, height, seed=917):
    return bytearray(random.Random(seed).randbytes(width * height * 3).translate(DARK))


def box_spans(box, inset=0):
    x0, y0, x1, y1 = box
    return {y: [(x0 + inset, x1 - inset)] for y in range(y0 + inset, y1 - inset)}


def raised(base, width, spans):
    """`base` plus 150 on `spans`, but for the four texels at each 64-px block's centre."""
    out = bytearray(base)
    for y, runs in spans.items():
        for x0, x1 in runs:
            a, b = (y * width + x0) * 3, (y * width + x1) * 3
            out[a:b] = out[a:b].translate(RAISED)
            if y % 64 in (31, 32):
                for x in range(x0, x1):
                    if x % 64 in (31, 32):
                        at = (y * width + x) * 3
                        out[at:at + 3] = base[at:at + 3]
    return out


def mask(rx, ry, hx, hy, ellipse, feather):
    """`regionMask`, worked again here."""
    if ellipse:
        qx, qy = rx / hx, ry / hy
        r = math.hypot(qx, qy)
        d = (r - 1) * r / max(math.hypot(qx / hx, qy / hy), 1e-6) if r > 1e-4 else -min(hx, hy)
    else:
        ex, ey = abs(rx) - hx, abs(ry) - hy
        d = math.hypot(max(ex, 0), max(ey, 0)) + min(max(ex, ey), 0)
    return min(max(0.5 - d / max(feather, 1e-3), 0), 1)


def lens_factor(x, y, ellipse, zoom=2):
    """The lens at (x, y) from the spotlight's centre: its offset's factor."""
    hx, hy = LENS_SIZE[0] / 2, LENS_SIZE[1] / 2
    ramp = max(hx, hy) * (1 - 1 / zoom)
    return 1 + (1 / zoom - 1) * mask(x, y, hx, hy, ellipse, ramp)


def drawn_at(x, y, ellipse, zoom=2):
    """Where the lens draws the source's (x, y), both from the spotlight's centre."""
    near, far = 1.0, float(zoom)
    for _ in range(30):
        t = (near + far) / 2
        if t * lens_factor(x * t, y * t, ellipse) < 1:
            near = t
        else:
            far = t
    return x * (near + far) / 2, y * (near + far) / 2


def lens_spans(ellipse, inset=3):
    """The texels whose own place or drawn place is `inset` px or more inside LENS_BOX."""
    x0, y0, x1, y1 = (LENS_BOX[0] - W / 2, LENS_BOX[1] - H / 2, LENS_BOX[2] - W / 2,
                      LENS_BOX[3] - H / 2)

    def inside(x, y):
        return x0 + inset <= x <= x1 - inset and y0 + inset <= y <= y1 - inset

    spans = {}
    for row in range(int(min(y0, y0 / 2) + H / 2), int(max(y1, y1 / 2) + H / 2)):
        y, runs, start = row + 0.5 - H / 2, [], None
        for column in range(int(x0 / 2 + W / 2), LENS_BOX[2] + 1):
            x = column + 0.5 - W / 2
            hit = inside(x, y) or inside(*drawn_at(x, y, ellipse))
            if hit and start is None:
                start = column
            elif not hit and start is not None:
                runs.append((start, column))
                start = None
        if runs:
            spans[row] = runs
    return spans


def media(name):
    return WORK / "media" / name


def make_pair(name, spans):
    """`<name>-a.png` and `<name>-b.png`."""
    base = noise(W, H)
    write_png(media(f"{name}-a.png"), W, H, base)
    write_png(media(f"{name}-b.png"), W, H, raised(base, W, spans))


def make_card():
    """`card-a.png` and `card-b.png`: one bright noise, opaque to 12 px round HIDDEN and clear past
    it, B's alpha 60 on the inset pair's hidden set."""
    bright, spans = noise(W, H).translate(RAISED), box_spans(HIDDEN, 3)
    shape = bytearray(W * H)
    x0, y0, x1, y1 = grown(HIDDEN, 12)
    for y in range(y0, y1):
        shape[y * W + x0:y * W + x1] = b"\xff" * (x1 - x0)
    thin = bytearray(shape)
    for y, runs in spans.items():
        for left, right in runs:
            for x in range(left, right):
                if y % 64 not in (31, 32) or x % 64 not in (31, 32):
                    thin[y * W + x] = 60
    for side, alpha in (("a", shape), ("b", thin)):
        pixels = bytearray(W * H * 4)
        for channel in range(3):
            pixels[channel::4] = bright[channel::3]
        pixels[3::4] = alpha
        write_png(media(f"card-{side}.png"), W, H, pixels, channels=4)


def make_turned(tag, turn, flags):
    """The plain pair as uncompressed one-second movies, stored turned and tagged to display as
    the pictures do (AVFoundation decodes `raw ` ARGB byte for byte)."""
    for side in "ab":
        stored = media(f"{tag}-{side}-stored.mov")
        ffmpeg("-loop", 1, "-framerate", 10, "-t", 1, "-i", media(f"plain-{side}.png"), "-vf", turn,
               "-c:v", "rawvideo", "-pix_fmt", "argb", "-tag:v", "raw ", stored)
        ffmpeg(*flags, "-i", stored, "-c", "copy", media(f"{tag}-{side}.mov"))
        stored.unlink()


POINTER = 24
POINTER_AT = (HIDDEN[2] - 6 - POINTER, 300)


def make_pointer():
    """A dark one-second movie with a cursor file beside it: a white square 24 px a side, still,
    6 px inside HIDDEN's right edge."""
    ffmpeg("-f", "lavfi", "-i", f"color=0x1e1e1e:s={W}x{H}:r=10:d=1", "-c:v", "rawvideo", "-pix_fmt",
           "argb", "-tag:v", "raw ", media("pointer.mov"))
    write_png(media("sprite.png"), POINTER, POINTER, b"\xff" * (POINTER * POINTER * 4), channels=4)
    whole = [0, 0, W * 50, H * 50]  # points × 100, at 2 px a point
    empty = {"t": [], "x": [], "y": []}
    media("pointer.fjcursor").write_text(json.dumps({
        "format": "framejob-cursor", "version": 1, "in_picture": False, "source": "display",
        "display_id": 1, "source_frame": whole, "point_size": whole[2:], "pixels_per_point": 2.0,
        "content_size": [W, H], "movie_size": [W, H], "anchor": "e2", "anchor_host_us": 1000,
        "cursor_image": "current-system",
        "moves": {"t": [0], "x": [POINTER_AT[0] * 50], "y": [POINTER_AT[1] * 50]},
        "images": [{"png": base64.b64encode(media("sprite.png").read_bytes()).decode(),
                    "hot_x": 0, "hot_y": 0, "w": POINTER * 50, "h": POINTER * 50}],
        "image_changes": {"t": [0], "id": [0]}, "hidden": {"from": [], "to": []},
        "clicks": {**empty, "button": [], "down": [], "count": []},
        "scrolls": {**empty, "dx": [], "dy": []},
        "geometry": [{"t": 0, "screen_rect": whole, "content_rect": whole, "content_scale": 1.0,
                      "scale_factor": 2.0}],
        "dirty": {**empty, "w": [], "h": []},
        "keys": {"shortcut": {"t": [], "keys": [], "code": []}, "typed": {"t": []}}}))


def make_large():
    """K1's pair in the middle of a picture of 8000 × 6000, flat elsewhere."""
    width, height = 8000, 6000
    dx, dy = (width - W) // 2, (height - H) // 2
    box = (HIDDEN[0] + dx, HIDDEN[1] + dy, HIDDEN[2] + dx, HIDDEN[3] + dy)
    base, middle = bytearray(b"\x30" * (width * height * 3)), noise(W, H)
    for y in range(H):
        at = ((y + dy) * width + dx) * 3
        base[at:at + W * 3] = middle[y * W * 3:(y + 1) * W * 3]
    write_png(media("large-a.png"), width, height, base)
    write_png(media("large-b.png"), width, height, raised(base, width, box_spans(box)))


# ---- frames -----------------------------------------------------------------------

class Shot:
    """One `render_frame`: its file's hash and its RGBA bytes."""

    def __init__(self, path):
        self.hash = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        self.width, self.height, self.data = png_read.rgba8(str(path))


def differing(a, b):
    """(x, y, the greatest channel difference) of every pixel that differs."""
    stride = a.width * 4
    for y in range(a.height):
        one, two = (s.data[y * stride:(y + 1) * stride] for s in (a, b))
        if one == two:
            continue
        for x in range(a.width):
            at = x * 4
            if one[at:at + 4] != two[at:at + 4]:
                yield x, y, max(abs(p - q) for p, q in zip(one[at:at + 4], two[at:at + 4]))


def grown(box, by):
    return (box[0] - by, box[1] - by, box[2] + by, box[3] + by)


def within(box, x, y):
    return box[0] <= x < box[2] and box[1] <= y < box[3]


def worst_outside(a, b, box):
    return max((d for x, y, d in differing(a, b) if not within(box, x, y)), default=0)


# ---- the app ----------------------------------------------------------------------

def region(box, kind="pixelate", feather=0, amount=1, shape="rect"):
    """A region over `box`, canvas pixels of a 1280 × 720 clip at scale 1, which are the
    picture's own from its centre whatever its size."""
    x0, y0, x1, y1 = box
    return {"shape": shape, "x": (x0 + x1) / 2 - W / 2, "y": (y0 + y1) / 2 - H / 2,
            "width": x1 - x0, "height": y1 - y0, "feather": feather, "kind": kind,
            "amount": amount}


def filters(*pairs):
    return [{"kind": kind, "amount": amount} for kind, amount in pairs]


BLUR = filters(("blur", 1))
BLURS = filters(*[("blur", 1)] * 4)
NOTHING = {"filters": [], "obscure": [], "spotlight": None}


class Doc:
    def __init__(self, client, name, size=(W, H)):
        self.client, self.path = client, WORK / f"{name}.framejob"
        self.scope = {}  # the nest its clips are in, for `video`
        client.call("new_project", path=str(self.path))
        self.call("set_canvas", width=size[0], height=size[1], fps=[30, 1])
        self.count = 0

    def call(self, tool, **arguments):
        return self.client.call_with(tool, {"project": str(self.path), **arguments})

    def change(self, tool, **arguments):
        """An edit that may already hold."""
        try:
            self.call(tool, **arguments)
        except mcp.ToolError as error:
            if "made no change" not in str(error):
                raise

    def project(self):
        return self.call("get_project")["project"]

    def track(self):
        before = {t["id"] for t in self.project()["tracks"]}
        self.call("add_track")
        return next(t["id"] for t in self.project()["tracks"] if t["id"] not in before)

    def place(self, path, track=None, at=0, until=None):
        imported = self.call("import_media", path=str(path))["media"]
        clip = self.call("add_clip", track=track or self.track(), media=imported,
                         at=at)["new_clips"][0]
        if until is not None:
            self.change("trim_end", clip=clip, to=until)
        self.video(clip, scale=1)
        return clip

    def video(self, clips, **patch):
        self.change("set_video", clips=clips if isinstance(clips, list) else [clips], patch=patch,
                    **self.scope)

    def moving(self, clip, **end):
        """An action over the clip's whole second, ending at `end`."""
        self.call("add_action", clip=clip, at=0, duration=SEC)
        found = next(c for c in self.project()["clips"] if c["id"] == clip)
        self.call("set_action_end", clip=clip, action=found["actions"][-1]["id"],
                  patch={"video": end})

    def shot(self, t=SEC // 2, out=None):
        self.count += 1
        out = out or WORK / "frames" / f"{self.path.stem}-{self.count}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        self.call("render_frame", t=t, path=str(out))
        return Shot(out)

    def play(self, seconds, start=0, **extra):
        """`play_preview` from `start`, asked again while the preview is still building its item."""
        deadline = time.monotonic() + 30
        while True:
            try:
                self.call("set_playhead", t=start)
                return self.call("play_preview", seconds=seconds, **extra)
            except mcp.ToolError as error:
                if "nothing to play" not in str(error) or time.monotonic() > deadline:
                    raise
                time.sleep(0.3)

    def close(self):
        self.call("close_project", discard=True)


class Pair(Doc):
    """A at 0–1 s and B at 1–2 s of one track."""

    def __init__(self, client, name, files):
        super().__init__(client, name)
        track = self.track()
        self.clips = [self.place(media(f), track, i * SEC, (i + 1) * SEC)
                      for i, f in enumerate(files)]

    def played(self, start):
        """Tick from `start` → digest of its second; played again when a busy Mac composed none."""
        for _ in range(6):
            digests = self.play(0.9, start, digests=True, await_start=True)["digests"]
            found = {int(t) - start: d for t, d in digests.items()
                     if start <= int(t) < start + SEC}
            if found:
                return found
        return {}

    def doors(self, patch, moving=False):
        """(door, equal, detail) at each door, `patch` on both clips. A `moving` clip's frames are
        compared each with the one as far into the other's second."""
        self.video(self.clips, **{**NOTHING, **patch})
        a, b = self.shot(SEC // 2), self.shot(3 * SEC // 2)
        if a.hash == b.hash:
            yield "frame", True, "byte-equal"
        else:
            apart = list(differing(a, b))
            yield "frame", False, (f"{len(apart)} pixels differ, by up to "
                                   f"{max((d for _, _, d in apart), default=0)}/255")
        frames = [self.played(i * SEC) for i in (0, 1)]
        halves = [set(f.values()) for f in frames]
        both = set(frames[0]) & set(frames[1])
        if moving:
            same = len(both) > 1 and all(frames[0][t] == frames[1][t] for t in both)
        else:
            same = len(halves[0]) == 1 and halves[0] == halves[1]
        yield ("preview", same, f"{len(frames[0])} and {len(frames[1])} frames, {len(halves[0])} and "
               f"{len(halves[1])} pictures" + (f", {len(both)} in step" if moving else ""))
        out = WORK / "exports" / f"{self.path.stem}-{self.count}.mov"
        out.parent.mkdir(parents=True, exist_ok=True)
        self.client.export_with({"project": str(self.path), "preset": "prores_4444",
                                 "path": str(out)})
        run = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-f", "framemd5", "-"],
                             capture_output=True, text=True, timeout=300, env=bounded.child_env())
        sums = [line.split(",")[-1].strip() for line in run.stdout.splitlines()
                if line and not line.startswith("#")]
        out.unlink()
        same = sums[:30] == sums[30:] if moving else len(set(sums)) == 1
        yield ("export", len(sums) == 60 and same,
               f"{len(sums)} frames, {len(set(sums[:30]))} and {len(set(sums[30:]))} pictures")

    def equal(self, name, what, moving=False, **patch):
        if name in selected:
            doors = list(self.doors(patch, moving))
            check(name, all(same for _, same, _ in doors),
                  f"{what}: " + "; ".join(f"{d} {detail}" for d, _, detail in doors))

    def control(self, what):
        if "C1" in selected:
            doors = list(self.doors({}))
            check("C1", not any(same for _, same, _ in doors),
                  f"{what}, unhidden: " + "; ".join(f"{d} {detail}" for d, _, detail in doors))


# ---- the rows ---------------------------------------------------------------------

def need(*names):
    return bool(selected & set(names))


def key_rows(client):
    doc = Pair(client, "plain", ["plain-a.png", "plain-b.png"])
    doc.control("the plain pair")
    hide = [region(HIDDEN)]
    for name, what, used in (
            ("K1", "Blur 100 %", BLUR), ("K2", "four Blurs", BLURS),
            ("K3", "Sharpen 100 %", filters(("sharpen", 1))),
            ("K4", "Pixelate 10 %", filters(("pixelate", 0.1))),
            ("K5", "Pixelate 50 %", filters(("pixelate", 0.5)))):
        doc.equal(name, what, obscure=hide, filters=used)
    doc.close()


def feather_row(client):
    doc = Pair(client, "soft", ["soft-a.png", "soft-b.png"])
    doc.control("the feathered pair")
    doc.equal("F1", "Feather 40, Blur 100 %", obscure=[region(HIDDEN, feather=40)], filters=BLUR)
    doc.close()


def lens_rows(client):
    for shape, names in (("rect", LENS[:3]), ("ellipse", LENS[3:])):
        if not need(*names, "C1"):
            continue
        doc = Pair(client, f"lens-{shape}", [f"lens-{shape}-a.png", f"lens-{shape}-b.png"])
        doc.control(f"the {shape} lens's pair")
        light = {"shape": shape, "x": 0, "y": 0, "width": LENS_SIZE[0], "height": LENS_SIZE[1],
                 "feather": 0, "dim": 0, "zoom": 2}
        for name, what, used in zip(names, ("Blur 100 %", "Sharpen 100 %", "Pixelate 50 %"), (
                BLUR, filters(("sharpen", 1)), filters(("pixelate", 0.5)))):
            doc.equal(name, f"Zoom 2, {shape}, {what}", spotlight=light,
                      obscure=[region(LENS_BOX)], filters=used)
        doc.close()


def turned_rows(client):
    for name, tag in (("T1", "turned"), ("T2", "mirrored")):
        if name not in selected:
            continue
        doc = Pair(client, tag, [f"{tag}-a.mov", f"{tag}-b.mov"])
        found = doc.project()["media"][0]
        apart = list(differing(doc.shot(SEC // 2), doc.shot(3 * SEC // 2)))
        out = sum(not within(HIDDEN, x, y) for x, y, _ in apart)
        check(name, apart and not out and (found["width"], found["height"]) == (W, H),
              f"{tag}, unhidden ({found['width']} × {found['height']}): {len(apart)} pixels "
              f"differ, {out} of them outside the region")
        for what, used in (("Blur 100 %", BLUR), ("Pixelate 50 %", filters(("pixelate", 0.5)))):
            doc.equal(name, f"{tag}, {what}", obscure=[region(HIDDEN)], filters=used)
        doc.close()


def mixed_rows(client):
    doc = Pair(client, "mixed", ["inset-a.png", "inset-b.png"])
    doc.control("the inset pair")
    both = [region(AROUND, "blur"), region(HIDDEN)]
    doc.equal("W1", "Pixelate inside Blur, Blur 100 %", obscure=both, filters=BLUR)
    doc.equal("W2", "Pixelate inside Blur, no filter", obscure=both)
    doc.close()


def pointer_rows(client):
    doc = Doc(client, "pointer")
    clip = doc.place(media("pointer.mov"))
    assert doc.project()["media"][0].get("cursor"), "import attached no cursor file"
    box = (*POINTER_AT, POINTER_AT[0] + POINTER, POINTER_AT[1] + POINTER)

    def worst(outside, **patch):
        """Shown against not shown: the greatest difference outside `outside`."""
        shots = []
        for show in (True, False):
            doc.video(clip, **{**NOTHING, **patch}, cursor={"show": show})
            shots.append(doc.shot())
        return worst_outside(*shots, outside)

    for name, what, rest, used in (
            ("P1", "a Blur filter", [], BLUR),
            ("P2", "a Blur region round it", [region(AROUND, "blur")], [])):
        if name not in selected:
            continue
        bare = worst(grown(box, 2), obscure=rest, filters=used)
        seen = worst(HIDDEN, obscure=rest + [region(HIDDEN)], filters=used)
        check(name, bare > 16 and seen <= 2,
              f"the pointer under {what}: {seen}/255 outside the region (at most 2), "
              f"{bare}/255 beside it unhidden (more than 16)")
    doc.close()


def drawn_rows(client):
    """D1–D6: each other way a clip with HIDE is drawn."""
    hide = {"obscure": [region(AROUND, "blur"), region(HIDDEN)], "filters": BLUR}

    def row(doc, name, what, *beside, moving=False, **patch):
        """`name`'s control, the pair unhidden and differing outside `beside`, and its doors."""
        doc.video(doc.clips, **{**NOTHING, **patch, "filters": BLUR})
        a, b = doc.shot(SEC // 2), doc.shot(3 * SEC // 2)
        bare = worst_outside(a, b, *beside or ((0, 0, 0, 0),))
        check(name, bare > 16, f"{what}, unhidden: {bare}/255 (more than 16)")
        doc.equal(name, what, moving, **patch, **hide)
        return a

    if "D1" in selected:
        doc = Pair(client, "moving", ["inset-a.png", "inset-b.png"])
        for clip in doc.clips:
            doc.moving(clip, x=400)
        blurred = row(doc, "D1", "moving with Motion Blur", moving=True, motion_blur=0.5)
        doc.video(doc.clips, **NOTHING, motion_blur=0)
        doc.video(doc.clips, filters=BLUR)
        check("D1", blurred.hash != doc.shot(SEC // 2).hash, "CONTROL: Motion Blur changes the frame")
        doc.close()
    if need("D2", "D3"):
        doc = Pair(client, "card", ["card-a.png", "card-b.png"])
        shadow = {"color": [1, 1, 1, 1], "opacity": 1, "blur": 10, "distance": 60}
        below = {"opacity": 1, "height": 1, "gap": 0, "falloff": 0}
        if "D2" in selected:
            row(doc, "D2", "its drop shadow", grown(HIDDEN, 40), shadow=shadow)
        if "D3" in selected:
            row(doc, "D3", "its reflection", (0, 0, W, 420), shadow=None, reflection=below,
                scale=0.5, y=-120)
        doc.close()
    if "D4" in selected:
        doc = Pair(client, "filmed", ["inset-a.png", "inset-b.png"])
        row(doc, "D4", "filmed in 3D", stage={"tilt": 20, "turn": -25, "framing": 1.3})
        doc.close()
    if "D5" in selected:
        doc = Pair(client, "matte", ["inset-a.png", "inset-b.png"])
        clip = doc.project()["clips"][0]
        doc.call("set_track", track=clip["track"], matte="luma")
        before = [t["id"] for t in doc.project()["tracks"]]
        doc.call("add_track", index=before.index(clip["track"]))  # directly behind it
        behind = next(t["id"] for t in doc.project()["tracks"] if t["id"] not in before)
        write_png(media("white.png"), W, H, b"\xff" * (W * H * 3))
        doc.place(media("white.png"), behind, 0, 2 * SEC)
        row(doc, "D5", "as a luma matte")
        doc.close()
    if "D6" in selected:
        doc = Pair(client, "nested", ["inset-a.png", "inset-b.png"])
        doc.call("nest", clips=doc.clips)
        project = doc.project()
        outer = next(c["id"] for c in project["clips"] if c["source"].get("kind") == "nest")
        doc.video(outer, rotation=10, scale=0.8, opacity=0.5)
        doc.scope = {"scope": project["nests"][-1]["id"]}
        row(doc, "D6", "inside a nest")
        doc.close()


def fault_rows(client):
    doc = Doc(client, "fault")
    clip = doc.place(media("plain-a.png"))
    doc.video(clip, obscure=[region(HIDDEN)])
    alone = doc.shot()
    check("X1", alone.data, "a region alone draws")
    out = WORK / "frames" / "fault.png"
    for what, patch in (
            ("a region and a filter", {"filters": BLUR}),
            ("a region of each kind, no filter",
             {"filters": [], "obscure": [region(AROUND, "blur"), region(HIDDEN)]})):
        doc.video(clip, **patch)
        try:
            doc.call("render_frame", t=SEC // 2, path=str(out))
            said = None
        except mcp.ToolError as error:
            said = str(error)
        check("X1", said is not None and not out.exists(),
              f"{what}, no texture: {said or 'a frame was drawn'}")
    doc.close()


def large_row(client, pid):
    def resident():
        run = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True)
        return int(run.stdout.strip() or 0) // 1024

    before = resident()
    doc = Pair(client, "large", ["large-a.png", "large-b.png"])
    doc.equal("M1", "8000 × 6000, Blur 100 %", obscure=[region(HIDDEN)], filters=BLUR)
    print(f"  RECORD M1 resident memory {before} MB before, {resident()} MB after", flush=True)
    doc.close()


# ---- against the base -------------------------------------------------------------

def install_mask(doc, clip_media, path):
    """A canned person mask (spec §11 CJ-26) for `clip_media`: a 512 × 288 ellipse with a soft
    edge, one for the whole file, in `MaskPack`'s bytes with an LZFSE block stored raw."""
    w, h = 512, 288
    still = clip_media["kind"] == "image"
    count = 1 if still else clip_media["duration"] // FRAME
    pixels = bytes(
        round(255 * min(max((1 - math.hypot((x - 250) / 150, (y - 140) / 110)) * 6 + 0.5, 0), 1))
        for y in range(h) for x in range(w))
    blob = b"bvx-" + struct.pack("<I", len(pixels)) + pixels + b"bvx$"
    tables = b"".join(struct.pack("<qiI", k * FRAME, k, 0) for k in range(count))
    tables += struct.pack("<qQI4B", 0, 0, len(blob), 1, 0, 0, 0)
    foot = b"FJMP" + struct.pack("<IIIIIQQ", 1, w, h, count, 1, len(blob), 0)
    folder = doc.path / "cache/analysis/masks"
    (folder / str(clip_media["id"])).mkdir(parents=True, exist_ok=True)
    (folder / str(clip_media["id"]) / "masks.pack").write_bytes(blob + tables + foot)
    stat = Path(path).stat()
    (folder / f"{clip_media['id']}.json").write_text(json.dumps({
        "canned": True, "coverage": [[0, count - 1]], "files": ["masks.pack"],
        "source": {"duration": clip_media["duration"], "modified": round(stat.st_mtime),
                   "size": stat.st_size}}))


CUT = {"subject": "person", "quality": "standard", "background": "remove", "edge": 0.0,
       "feather": 0.2}
CROP = {"l": 120, "t": 60, "r": 90, "b": 40}
LIGHT = {"shape": "rect", "x": 0, "y": 0, "width": LENS_SIZE[0], "height": LENS_SIZE[1],
         "feather": 0, "dim": 0.5, "zoom": 2}
SEVEN = ["blur", "sharpen", "pixelate", "sepia", "noir", "vignette", "invert"]


class Card(Doc):
    """One clip, patched and drawn by name into `frames/<tag>/`."""

    def __init__(self, client, tag, name, path=None, text=None):
        super().__init__(client, f"{tag}-{name}")
        self.tag, self.name = tag, name
        if text:
            self.clip = self.call("add_text_clip", track=self.track(), at=0, duration=SEC,
                                  text=text)["new_clips"][0]
        else:
            self.clip = self.place(path)

    def draw(self, what, **patch):
        self.video(self.clip, **{**NOTHING, **patch})
        return f"{self.name}: {what}", self.shot(
            out=WORK / "frames" / self.tag / f"{self.name}-{self.count}.png")


def untouched(client, tag):
    """B1's frames: (what, shot)."""
    left, right = (200, 200, 500, 480), (600, 180, 1000, 520)
    sources = [("still", media("card.png"), None), ("video", media("card.mp4"), None),
               ("text", None, {"content": "FRAME JOB 917", "size": 150, "color": [1, 0.8, 0.2, 1]})]
    for name, path, text in sources:
        doc = Card(client, tag, name, path, text)
        yield doc.draw("no region and no filter")
        yield doc.draw("a Pixelate region", obscure=[region(right)])
        yield doc.draw("a Blur region", obscure=[region(right, "blur", feather=20)])
        yield doc.draw("two Pixelate regions", obscure=[
            region(left, feather=30), region(right, amount=0.4, shape="ellipse")])
        for kind in SEVEN:
            yield doc.draw(f"{kind} alone", filters=filters((kind, 0.8)))
        doc.close()
    doc = Card(client, tag, "pointer", media("pointer.mov"))
    yield doc.draw("a pointer", cursor={"show": True})
    near = (POINTER_AT[0] - 60, 260, POINTER_AT[0] + 80, 380)
    yield doc.draw("a Blur region under the pointer, a Pixelate region 100 px from it",
                   obscure=[region(near, "blur"), region((near[0] - 300, 260, near[0] - 100, 380))])
    doc.close()
    doc = Card(client, tag, "placed", media("card.png"))
    yield doc.draw("cropped", crop=CROP)
    yield doc.draw("cropped, a region", crop=CROP, obscure=[region(right)])
    whole = {"crop": {"l": 0, "t": 0, "r": 0, "b": 0}}
    yield doc.draw("Zoom 2", **whole, spotlight=LIGHT)
    yield doc.draw("Zoom 2, a region", spotlight=LIGHT, obscure=[region(LENS_BOX)])
    yield doc.draw("Zoom 2, Blur", spotlight=LIGHT, filters=BLUR)
    for scale in (0.75, 1.5):
        yield doc.draw(f"Zoom 1 at scale {scale}", scale=scale, spotlight={**LIGHT, "zoom": 1})
        yield doc.draw(f"Zoom 1 at scale {scale}, a region and Sepia", scale=scale,
                       spotlight={**LIGHT, "zoom": 1}, obscure=[region(right, feather=10)],
                       filters=filters(("sepia", 1)))
    below = {"shadow": {"color": [0, 0, 0, 1], "opacity": 0.8, "blur": 20, "distance": 30},
             "reflection": {"opacity": 0.5, "height": 0.5, "gap": 4, "falloff": 1}}
    yield doc.draw("a shadow and a reflection", scale=0.6, **below)
    yield doc.draw("a shadow and a reflection, a region", obscure=[region(right)], **below)
    yield doc.draw("a shadow and a reflection, a Blur region", obscure=[region(right, "blur")],
                   **below)
    doc.close()
    doc = Card(client, tag, "moving", media("card.png"))
    doc.moving(doc.clip, x=400)
    yield doc.draw("Motion Blur", motion_blur=0.5)
    yield doc.draw("Motion Blur, a Pixelate region", obscure=[region(right)])
    yield doc.draw("Motion Blur, a Blur region", obscure=[region(right, "blur")])
    doc.close()
    for kind in ("still", "video"):
        doc = cut_card(client, tag, f"cut-{kind}", media(f"card.{'png' if kind == 'still' else 'mp4'}"))
        yield doc.draw("Remove Background")
        yield doc.draw("Remove Background, a region", obscure=[region(right)])
        yield doc.draw("Remove Background, Blur", filters=BLUR)
        doc.close()


def cut_card(client, tag, name, path):
    doc = Card(client, tag, name, path)
    doc.video(doc.clip, cutout=CUT)
    install_mask(doc, doc.project()["media"][0], path)
    return doc


class Hidden:
    """What a clip's Pixelate region hides on the canvas, and how far a pixel is from it."""

    def __init__(self, zoomed=False):
        self.box = HIDDEN if not zoomed else LENS_BOX
        self.sums = None
        if zoomed:
            # Under the lens: each canvas pixel whose own place or read place is in the box; and
            # those it is in by less than 0.01 px, where a Feather of 0 is still a ramp.
            self.at, self.edge = set(), set()
            for y in range(H):
                for x in range(W):
                    px, py = x + 0.5 - W / 2, y + 0.5 - H / 2
                    k = lens_factor(px, py, False)
                    read = (px * k + W / 2, py * k + H / 2)
                    if within(self.box, x, y) or within(self.box, *read):
                        self.at.add((x, y))
                        if not within(self.box, x, y) and not within(grown(self.box, -0.01), *read):
                            self.edge.add((x, y))
            self.sums = [[0] * (W + 1)]
            for y in range(H):
                line, run = [0], 0
                for x in range(W):
                    run += (x, y) in self.at
                    line.append(self.sums[-1][x + 1] + run)
                self.sums.append(line)

    def whole(self, x, y):
        return not self.sums or (x, y) not in self.edge

    def covers(self, x, y):
        return (x, y) in self.at if self.sums else within(self.box, x, y)

    def near(self, x, y, reach, round_):
        """Whether a hidden pixel lies within `reach`: of its centre when `round_`, across and
        down otherwise, and always across and down under the lens."""
        if self.sums:
            x0, x1 = max(0, x - reach), min(W, x + reach + 1)
            y0, y1 = max(0, y - reach), min(H, y + reach + 1)
            s = self.sums
            return s[y1][x1] - s[y0][x1] - s[y1][x0] + s[y0][x0] > 0
        dx, dy = gap(self.box, x, y)
        return (math.hypot(dx, dy) if round_ else max(dx, dy)) <= reach


def gap(box, x, y):
    return (max(box[0] - x, x - box[2] + 1, 0), max(box[1] - y, y - box[3] + 1, 0))


def touched(client, tag):
    """B2's frames: (what, shot, the rule's (zoomed, reach, round, whether any pixel must
    differ), or the two regions' reaches (inside the Blur region, round it)). A Pixelate at 100 %
    need not differ: its blocks are the region's, so one that leaked showed the region's colour.
    Under the lens a reach doubles; Sharpen's 2 is 1.5 and a texel's other half, and there a
    sample lies between texels, so it is 2.5 doubled."""
    one = [region(HIDDEN)]
    sharpen, pixelate = filters(("sharpen", 1)), filters(("pixelate", 1))
    half = filters(("pixelate", 0.5))
    doc = Card(client, tag, "b2-still", media("plain-b.png"))
    for what, used, reach, round_ in (
            ("Blur", BLUR, 25, True), ("four Blurs", BLURS, 49, True),
            ("Sharpen", sharpen, 2, True), ("Pixelate", pixelate, 32, False),
            ("Pixelate 50 %", half, 18, False),
            ("Pixelate and Blur", pixelate + BLUR, 57, False)):
        moves = used is not pixelate
        yield (*doc.draw(what, obscure=one, filters=used), (False, reach, round_, moves))
        yield (*doc.draw(f"{what}, cropped", obscure=one, filters=used, crop=CROP),
               (False, reach, round_, moves))
        doc.video(doc.clip, crop={"l": 0, "t": 0, "r": 0, "b": 0})
        yield (*doc.draw(f"{what}, Zoom 2", obscure=[region(LENS_BOX)], filters=used,
                         spotlight=LIGHT),
               (True, 5 if used is sharpen else 2 * reach, round_, moves))
    both = [region(AROUND, "blur"), region(HIDDEN)]
    for what, used, inner, outer in (("no filter", [], 25, 0), ("Blur", BLUR, 35, 25),
                                     ("four Blurs", BLURS, 55, 49)):
        yield (*doc.draw(f"Pixelate inside Blur, {what}", obscure=both, filters=used),
               (inner, outer))
    doc.close()
    doc = Card(client, tag, "b2-wide", media("wide.png"))
    for what, used, reach, round_ in (("Blur", BLUR, 25, True), ("Pixelate 50 %", half, 18, False)):
        yield (*doc.draw(f"{what}, 5120 wide", obscure=one, filters=used),
               (False, reach, round_, True))
    doc.close()
    for kind, path in (("still", media("plain-b.png")), ("video", media("noise.mov"))):
        doc = cut_card(client, tag, f"b2-cut-{kind}", path)
        for cropped in (None, CROP):
            crop = {"crop": cropped} if cropped else {}
            where = ", cropped" if cropped else ""
            yield (*doc.draw(f"Remove Background, Blur{where}", obscure=one, filters=BLUR, **crop),
                   (False, 25, True, True))
            yield (*doc.draw(f"Remove Background, Pixelate 50 %{where}", obscure=one, filters=half,
                             **crop), (False, 18, False, True))
        doc.close()


def compare_touched(now, then, sha):
    zoomed = Hidden(zoomed=True)
    plain = Hidden()
    for (what, a, rule), (_, b, _) in zip(now, then):
        far = covered = worst = changed = 0
        for x, y, d in differing(a, b):
            changed += 1
            if len(rule) == 4:
                hidden = zoomed if rule[0] else plain
                if hidden.covers(x, y):
                    if hidden.whole(x, y):
                        covered, worst = covered + 1, max(worst, d)
                elif not hidden.near(x, y, rule[1], rule[2]):
                    far += 1
            elif within(HIDDEN, x, y):
                covered, worst = covered + 1, max(worst, d)
            elif within(AROUND, x, y):
                if not plain.near(x, y, rule[0], True):
                    covered, worst = covered + 1, max(worst, d)
            elif math.hypot(*gap(AROUND, x, y)) > rule[1]:
                far += 1
        expected = len(rule) == 2 or rule[3]
        check("B2", (changed > covered or not expected) and not far and worst <= 1,
              f"{what}, against {sha[:8]}: {changed} pixels differ, {far} further than the rule; "
              f"{covered} under full cover, by up to {worst}/255")


def base_app():
    """The base's app, whole, kept at `work/hide-first/base`: (executable, sha, reason)."""
    sha, rule = tree_copy.default_base()
    if sha is None:
        return None, None, rule
    folder, note = BASE / "base", BASE / "base.json"
    kept = json.loads(note.read_text()) if note.exists() else {}
    if kept.get("sha") == sha and kept.get("config") == proof_app.config() \
            and Path(kept.get("app", "")).exists():
        print(f"  the base app of {sha[:8]} ({rule}), kept from an earlier run", flush=True)
        return proof_app.executable(kept["app"]), sha, None
    note.unlink(missing_ok=True)
    made, sha, reason = tree_copy.make_base_copy(str(folder), sha)
    if reason:
        return None, sha, reason
    app, reason = tree_copy.build_app(Path(made), BUILD_BOUND)
    if reason:
        return None, sha, reason
    note.write_text(json.dumps({"sha": sha, "config": proof_app.config(), "app": str(app)}))
    print(f"  the base app is {sha[:8]}'s ({rule})", flush=True)
    return proof_app.executable(app), sha, None


def base_rows(binary):
    other, sha, reason = base_app()
    if reason:
        for name in ("B1", "B2"):
            check(name, False, f"no base app: {reason}")
        return

    def body(tag):
        return lambda client, _: (list(untouched(client, tag)) if "B1" in selected else [],
                                  list(touched(client, tag)) if "B2" in selected else [])

    now = instance(binary, "tree", body("tree"), CANNED)
    then = instance(other, "base", body("base"), CANNED)
    if "B1" in selected:
        moved = [what for (what, a), (_, b) in zip(now[0], then[0]) if a.hash != b.hash]
        check("B1", now[0] and len(now[0]) == len(then[0]) and not moved,
              f"{len(now[0]) - len(moved)}/{len(now[0])} frames byte-equal to {sha[:8]}"
              + (f"; moved: {moved}" if moved else ""))
        shots = {what: shot.hash for what, shot in now[0]}
        for kind in ("still", "video"):
            check("B1", shots[f"cut-{kind}: Remove Background"]
                  != shots[f"{kind}: no region and no filter"],
                  f"CONTROL: the {kind}'s canned mask cuts")
    if "B2" in selected:
        compare_touched(now[1], then[1], sha)


# ---- timing -----------------------------------------------------------------------

def timing_doc(client, tag):
    doc = Doc(client, f"timing-{tag}", size=(3840, 2160))
    return doc, doc.place(media("clock.mp4"))


def timing(binary):
    """RECORD rows: each clip's `compose_ms.mean` in the tree's app and the base's, by turns."""
    note = BASE / "base.json"
    kept = json.loads(note.read_text()) if note.exists() else {}
    if kept.get("config") != proof_app.config() or not Path(kept.get("app", "")).exists():
        print("timing: no base app of this configuration is kept; run --base first")
        return 2
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=3840x2160:r=30:d=8", "-c:v", "libx264", "-preset",
           "ultrafast", "-pix_fmt", "yuv420p", media("clock.mp4"))
    hide = region((1000, 400, 1600, 800))
    cases = [("a plain clip", {}, True), ("a region alone", {"obscure": [hide]}, True),
             ("a Blur alone", {"filters": BLUR}, True),
             ("a region and a Blur", {"obscure": [hide], "filters": BLUR}, False),
             ("a Pixelate region inside a Blur region",
              {"obscure": [region((900, 300, 1900, 1000), "blur"), hide]}, False)]
    figures = {}

    def tree(client, _):
        def base(other, _):
            docs = {"tree": timing_doc(client, "tree"), "base": timing_doc(other, "base")}
            for turn in range(3):
                for what, patch, in_base in cases:
                    for tag, (doc, clip) in docs.items():
                        if tag == "base" and not in_base:
                            continue
                        doc.video(clip, **{**NOTHING, **patch})
                        doc.shot()
                        answer = doc.play(5)
                        figures.setdefault((what, tag), []).append(answer["compose_ms"]["mean"])
                        print(f"  round {turn + 1} {tag} {what}: {answer['compose_ms']}, "
                              f"{answer['composed_ratio']} composed", flush=True)
            for doc, _ in docs.values():
                doc.close()
        instance(proof_app.executable(kept["app"]), "timing-base", base)
    instance(binary, "timing-tree", tree)
    for (what, tag), means in figures.items():
        print(f"  RECORD {what}, {tag}: {sum(means) / len(means):.2f} ms a frame "
              f"({min(means)} to {max(means)})", flush=True)
    return 0


# ---- running ----------------------------------------------------------------------

def instance(binary, tag, body, arguments=()):
    log = WORK / f"instance-{tag}.log"
    launched = mcp.launch(str(binary), list(arguments), log_path=str(log), timeout=CALL_BOUND,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(WORK / "home")}))
    try:
        if launched.client is None:
            raise RuntimeError(f"the {tag} app did not listen")
        return body(launched.client, launched.child.pid)
    finally:
        launched.stop()
        lines = [x.strip() for x in open(log, errors="replace") if "Frame Job: " in x]
        check("L1", not lines, f"{tag}: grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")


def scored(names, rows, *arguments):
    """`rows`, its failure scored on each of `names` that has no score yet."""
    if not need(*names):
        return
    try:
        rows(*arguments)
    except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
        for name in names:
            if name not in results:
                check(name, False, f"{type(error).__name__}: {error}")


def make_media():
    if need("C1", *KEYS, "T1", "T2", "X1", "B2"):
        make_pair("plain", box_spans(HIDDEN))
    if need("C1", "F1"):
        make_pair("soft", box_spans(HIDDEN, 21))
    if need("C1", "W1", "W2", "D1", "D4", "D5", "D6"):
        make_pair("inset", box_spans(HIDDEN, 3))
    if need("D2", "D3"):
        make_card()
    for shape, names in (("rect", LENS[:3]), ("ellipse", LENS[3:])):
        if need("C1", *names):
            make_pair(f"lens-{shape}", lens_spans(shape == "ellipse"))
    if need("T1"):
        make_turned("turned", "transpose=1", ["-display_rotation", "90"])
    if need("T2"):
        make_turned("mirrored", "hflip", ["-display_hflip"])
    if need("P1", "P2", "B1"):
        make_pointer()
    if need("M1"):
        make_large()
    if need("B1"):
        ffmpeg("-f", "lavfi", "-i", f"testsrc2=s={W}x{H}", "-frames:v", 1, media("card.png"))
        ffmpeg("-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:r=30:d=1", "-c:v", "libx264", "-pix_fmt",
               "yuv420p", media("card.mp4"))
    if need("B2"):
        ffmpeg("-loop", 1, "-framerate", 30, "-t", 1, "-i", media("plain-b.png"), "-c:v",
               "rawvideo", "-pix_fmt", "argb", "-tag:v", "raw ", media("noise.mov"))
        write_png(media("wide.png"), 5120, 2880, noise(5120, 2880))


def app_rows(binary):
    def body(client, pid):
        for names, rows in ((("C1", *KEYS), key_rows), (("C1", "F1"), feather_row),
                            (("C1", *LENS), lens_rows), (("T1", "T2"), turned_rows),
                            (("C1", "W1", "W2"), mixed_rows), (("P1", "P2"), pointer_rows),
                            (DRAWN, drawn_rows)):
            scored(names, rows, client)
        scored(("M1",), large_row, client, pid)

    plain = ("C1", *KEYS, "F1", *LENS, "T1", "T2", "W1", "W2", "P1", "P2", *DRAWN, "M1")
    scored(plain, instance, binary, "app", body)
    scored(("X1",), instance, binary, "fault", lambda client, _: fault_rows(client),
           ["-RCDevHideFault", "YES"])
    scored(("B1", "B2"), base_rows, binary)


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK / "tree"))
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
    global selected, WORK
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--base", action="store_true")
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    if args.mutant:
        selected = set(MUTANTS[args.mutant][0])
        WORK = BASE / args.mutant
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        if selected - set(ROWS):
            print(f"unknown rows: {sorted(selected - set(ROWS))}")
            return 2
    elif args.base:
        selected = {"L1"}
    if args.base and not selected & {"B1", "B2"}:
        selected |= {"B1", "B2"}
    if args.timing:
        selected, WORK = set(), BASE / "timing"
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    (WORK / "home").mkdir(parents=True)
    (WORK / "media").mkdir()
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
    if args.timing:
        return timing(binary)
    make_media()
    app_rows(binary)
    failed = sorted(n for n, runs in results.items() if not all(ok for ok, _ in runs))
    lost = sorted(selected - set(results))
    print(f"\n{len(results) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {failed}" if failed else "") + (f"; never scored {lost}" if lost else ""))
    if args.mutant:
        caught = [n for n in MUTANTS[args.mutant][0] if n in failed]
        print(f"MUTANT {args.mutant} {'CAUGHT by ' + ', '.join(caught) if caught else 'SURVIVED'}")
        tree_copy.remove_tree(str(WORK / "tree"))
        return 0 if caught else 1
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
