"""Road map "creator-jobs" CO-S1 and CO-S3: S-KEY1's truth and its composites (#439).

S-KEY1 is `tools/proof/media/creator/S-KEY1/source.mov`: the owner before a green cloth, 4K
at about 30 frames a second (`samples/README.md`; git-ignored, never committed, never copied
outside `tools/proof`). This module keys it and puts the keyed person over three
backgrounds, so each composite's truth is known exactly: it is the alpha the composite was
made with.

**The key**, per frame, at 1920 × 1080: the source's own chroma size, so the alpha is made
from chroma the camera stored rather than from an interpolation.
- `g = 256 − Cb − Cr`, how green a pixel is: about 40 on the lit cloth, 10 to 25 in the
  shadow, near 0 on the shirt and hair, below 0 on skin.
- The cloth's own Y, Cb and Cr under the person: a quadratic surface fitted to clear cloth
  finds the clear pixels (`g` over 60 % of it), and then those pixels, clear of the edge, are
  spread inwards by normalised box blurs, so a shadow beside the head is allowed for.
- `a = 1 − g / G` against that local level, stretched from `LOW`…`HIGH` to 0…1. The camera
  smears chroma about three times as wide as luma, so an unstretched key is far softer than
  the picture's real edge, and a soft truth flatters soft masks in B. The two numbers are
  the ones that make the alpha's median 10–90 % width across the shoulders 7.4 px at 1080p,
  the same as the luma's there (15 frames, every segment).
- Green reflections in the glasses leave holes: a hole that does not reach the picture's edge
  is filled, and everything deeper than `INSIDE` pixels in the filled outline is 1. Anything
  further than `OUTSIDE` pixels from it is 0, and so is a separate piece under `PIECE` of the
  picture.
- The person's own colour: the source's pixel where the alpha is 1, its green taken out;
  in the soft edge, the colour just inside it carried outwards. Subtracting the cloth
  instead draws a dark line round the shoulders, because the camera's chroma edge is wider
  than its luma edge, and a filter that follows edges would follow that line.

**The segments** (`SEGMENTS`, source seconds): 15 s still, 15 s of turning, looking down and
leaning in, and 10 s of leaning out of the frame, coming back and leaving, in three pieces
chosen where the black chair is out of sight (a key would call it the person). There is no
gesturing segment: rule (b) stays owed. Every frame is used once, stamped at 30 a second.

**The composites** (`composite`): blended in Y′CbCr at 1080p and at 4K (the same alpha,
doubled bilinearly) over `screen` (Frame Job's own window, scrolled and switched as a screen
recording is), `photo` (trees under a slow pan) and `wall` (a dark wall with noise). The
truth, one 8-bit 1920 × 1080 plane a frame, is stored once for all three.

**What is not real in them.** The soft edge's colour is carried out from inside, so an edge
pixel is nearly an exact mix of two smooth colours: the very model a guided filter assumes. A
review re-scored the candidates over the camera's own edge pixels (42 frame and background
pairs): the colour guide's gain over r0 falls from 26 % to 18 %, the grey guide's is unmoved
(0.0581 to 0.0586), and the same candidate ships. The key's 50 % line also lies up to 3 px
outside the camera's luma edge where the person is lighter than the cloth; the truth is the
composite's own alpha, so no score reads that. One person, one shoot, one camera.

Needs numpy and ffmpeg. `python3 skey1.py look <seconds>…` writes one checking picture per
time into `tools/proof/work/skey1/look/`; `python3 skey1.py make` makes everything.
"""

import hashlib
import inspect
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MEDIA = ROOT / "tools/proof/media/creator/S-KEY1"
SOURCE = MEDIA / "source.mov"
WORK = ROOT / "tools/proof/work/skey1"
FFMPEG = "/opt/homebrew/bin/ffmpeg"
W, H = 1920, 1080
FPS = 30
# (segment, start in source seconds, frames)
SEGMENTS = (("still", 170.0, 450), ("turn", 10.0, 450), ("lean", 723.0, 138),
            ("lean", 328.3, 120), ("lean", 288.0, 42))
FRAMES = sum(n for _, _, n in SEGMENTS)
BACKGROUNDS = ("screen", "photo", "wall")
LOW, HIGH = 0.33, 0.67
INSIDE, OUTSIDE, PIECE = 16, 40, 0.002


# MARK: - Small image arithmetic

def box(a, r):
    """The mean over a (2r+1)² square, the picture's edge repeated."""
    p = np.pad(a, ((r + 1, r), (r + 1, r)), mode="edge").astype(np.float64)
    c = p.cumsum(0).cumsum(1)
    n = 2 * r + 1
    return ((c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)).astype(np.float32)


def grow(m, r):
    """`m` dilated by a (2r+1)² square."""
    p = np.pad(m, ((r + 1, r), (r + 1, r))).astype(np.int32)
    c = p.cumsum(0).cumsum(1)
    n = 2 * r + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) > 0


def shrink(m, r):
    """`m` eroded by a (2r+1)² square; the picture's edge does not erode it."""
    return ~grow(~m, r)


def down(a, k):
    return a.reshape(a.shape[0] // k, k, a.shape[1] // k, k).mean((1, 3))


def up2(a):
    """Doubled bilinearly, centres aligned as a texture read is."""
    p = np.pad(a, 1, mode="edge")
    rows = np.empty((a.shape[0] * 2, p.shape[1]), np.float32)
    rows[0::2] = 0.25 * p[:-2] + 0.75 * p[1:-1]
    rows[1::2] = 0.75 * p[1:-1] + 0.25 * p[2:]
    out = np.empty((rows.shape[0], a.shape[1] * 2), np.float32)
    out[:, 0::2] = 0.25 * rows[:, :-2] + 0.75 * rows[:, 1:-1]
    out[:, 1::2] = 0.75 * rows[:, 1:-1] + 0.25 * rows[:, 2:]
    return out


def reach(seed, allowed):
    """Every pixel of `allowed` joined to `seed` through it (4-neighbours)."""
    got = seed & allowed
    while True:
        near = got.copy()
        near[1:] |= got[:-1]
        near[:-1] |= got[1:]
        near[:, 1:] |= got[:, :-1]
        near[:, :-1] |= got[:, 1:]
        near &= allowed
        if (near == got).all():
            return got
        got = near


def border(shape):
    b = np.zeros(shape, bool)
    b[0] = b[-1] = True
    b[:, 0] = b[:, -1] = True
    return b


# MARK: - The key

YY, XX = (v.astype(np.float32) / H for v in np.mgrid[0:H, 0:W])
_T = [np.ones((H // 4, W // 4), np.float32)]
_x, _y = down(XX, 4), down(YY, 4)
_T += [_x, _y, _x * _x, _y * _y, _x * _y]
TERMS = np.stack([t.ravel() for t in _T], 1)


def cloth(y, cb, cr):
    """The cloth's Y, Cb and Cr at every pixel, the person's area filled from round them;
    and the clear mask, both at a quarter size and grown back."""
    small = [down(p, 4) for p in (y, cb, cr)]
    g = 256 - small[1] - small[2]
    clear = g > 14
    for _ in range(3):
        fit = np.linalg.lstsq(TERMS[clear.ravel()], g[clear], rcond=None)[0]
        surface = np.maximum((TERMS @ fit).reshape(g.shape), 8)
        clear = (g > 0.6 * surface)
    clear = shrink(clear, 3)
    weight = clear.astype(np.float32)
    planes = [np.zeros_like(p, np.float32) for p in small]
    done = np.zeros_like(weight)
    # The nearest clear cloth first; a wider blur only fills what no narrower one reached.
    for r in (4, 10, 24, 60, 130):
        w = box(weight, r)
        take = np.clip((w - 0.02) / 0.10, 0, 1) * (1 - done)
        for i, p in enumerate(small):
            planes[i] += take * box(p * weight, r) / np.maximum(w, 1e-4)
        done += take
    planes = [p / np.maximum(done, 1e-4) for p in planes]
    planes = [up2(up2(box(p, 2))) for p in planes]
    return planes


def key(y, cb, cr):
    """(alpha, `person`'s answer, the cloth's planes), 1920 × 1080 floats."""
    sy, sb, sr = cloth(y, cb, cr)
    level = np.maximum(256 - sb - sr, 6)
    a = np.clip(1 - (256 - cb - cr) / level, 0, 1)
    alpha = np.clip((a - LOW) / (HIGH - LOW), 0, 1)
    # The outline at a quarter size: its holes filled, its specks dropped.
    q = down(alpha, 4)
    body = q > 0.5
    body = ~reach(border(body.shape), ~body)
    seeds = shrink(body, 6)
    kept = reach(seeds, body)
    if kept.mean() < PIECE:
        kept[:] = False
    full = np.repeat(np.repeat(kept, 4, 0), 4, 1)
    alpha = np.where(shrink(full, INSIDE), 1, alpha)
    alpha = np.where(grow(full, OUTSIDE), alpha, 0).astype(np.float32)
    return alpha, person(alpha, y, cb, cr), (sy, sb, sr)


def person(alpha, y, cb, cr):
    """([Y, Cb, Cr] of the person alone, the luma carried out from inside, own): `own` is how
    much of the source's own pixel each pixel keeps, the rest is the carried colour."""
    spill = np.maximum(256 - cb - cr, 0) / 2
    planes = (y, cb + spill, cr + spill)
    core = shrink(alpha >= 1, 2).astype(np.float32)
    done, carried = np.zeros_like(core), [np.zeros_like(core) for _ in planes]
    for r in (3, 8, 20, 50):
        w = box(core, r)
        take = np.clip(w / 0.08, 0, 1) * (1 - done)
        for i, p in enumerate(planes):
            carried[i] += take * box(p * core, r) / np.maximum(w, 1e-4)
        done += take
    carried = [c / np.maximum(done, 1e-4) for c in carried]
    own = np.clip((alpha - 0.8) / 0.2, 0, 1)
    colour = [own * p + (1 - own) * c for p, c in zip(planes, carried)]
    return colour, carried[0], own


def frames(start, count):
    """The source's frames from `start` s, upright: (Y at 4K, Cb, Cr) uint8 planes."""
    big = W * 2 * H * 2
    size = big * 3 // 2
    run = subprocess.Popen([FFMPEG, "-v", "error", "-ss", f"{start:.4f}", "-i", str(SOURCE),
                            "-frames:v", str(count), "-fps_mode", "passthrough", "-f",
                            "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    try:
        for _ in range(count):
            raw = run.stdout.read(size)
            if len(raw) != size:
                raise RuntimeError(f"{SOURCE.name}: no frame {_} from {start} s")
            a = np.frombuffer(raw, np.uint8)
            yield (a[:big].reshape(H * 2, W * 2), a[big:big + W * H].reshape(H, W),
                   a[big + W * H:].reshape(H, W))
    finally:
        run.stdout.close()
        run.wait()


# MARK: - Looking

def rgb(y, cb, cr):
    y, b, r = (y - 16) * 1.164384, cb - 128.0, cr - 128.0
    out = np.stack([y + 1.792741 * r, y - 0.213249 * b - 0.532909 * r, y + 2.112402 * b], -1)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def write_png(path, picture):
    fmt = "gray" if picture.ndim == 2 else "rgb24"
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", fmt, "-s",
                    f"{picture.shape[1]}x{picture.shape[0]}", "-i", "-", str(path)],
                   input=picture.tobytes(), check=True)


def look(t):
    y4, cb, cr = next(frames(t, 1))
    y = down(y4.astype(np.float32), 2)
    alpha, (colour, _, _), screen = key(y, cb.astype(np.float32), cr.astype(np.float32))
    grey = [np.full_like(y, v) for v in (150, 128, 128)]
    over = rgb(*[alpha * c + (1 - alpha) * g for c, g in zip(colour, grey)])
    al = np.repeat((alpha * 255).astype(np.uint8)[..., None], 3, 2)
    top = np.concatenate([rgb(y, cb.astype(np.float32), cr.astype(np.float32)), over], 1)
    bottom = np.concatenate([al, rgb(*screen)], 1)
    out = WORK / "look" / f"key-{t:07.2f}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, np.concatenate([top, bottom], 0))
    soft = ((alpha > 0) & (alpha < 1)).mean()
    return f"{out.name}: person {100 * (alpha > 0.5).mean():.1f} %, soft {100 * soft:.2f} %"


# MARK: - The backgrounds

ASSETS = ROOT / "docs/site/src/assets/screens"
WINDOWS = ("04-editor.window.light.webp", "06-clip-text.window.light.webp",
           "10c-matte-track.window.dark.webp")
PHOTO = Path("/System/Library/Desktop Pictures/.wallpapers/Sonoma Horizon/Sonoma Horizon.heic")
SW, SH = 3840, 2686
PW, PH = 4800, 2500


def still_yuv(path, chain, w, h):
    """A still as (Y, Cb, Cr) uint8 planes, Rec. 709 video range, 4:2:0."""
    source = path
    if path.suffix == ".heic":
        source = WORK / (path.stem.replace(" ", "-") + ".png")
        if not source.exists():
            subprocess.run(["/usr/bin/sips", "-s", "format", "png", str(path), "--out",
                            str(source)], check=True, capture_output=True)
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(source), "-vf",
                          f"{chain}scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:"
                          "out_range=tv,format=yuv420p", "-frames:v", "1", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8)
    n, c = w * h, (w // 2) * (h // 2)
    return (a[:n].reshape(h, w), a[n:n + c].reshape(h // 2, w // 2),
            a[n + c:n + 2 * c].reshape(h // 2, w // 2))


_stills = {}


def background(name, k):
    """Frame `k` of a background: (Y at 4K, Cb, Cr) float planes."""
    if name == "wall":
        noise = np.random.default_rng(1000 + k)
        y = 44 - 14 * up2(XX * 0.5) - 8 * up2(YY) + noise.normal(0, 1.6, (H * 2, W * 2))
        cb = 126 + noise.normal(0, 0.8, (H, W))
        cr = 130 + noise.normal(0, 0.8, (H, W))
        return y.astype(np.float32), cb.astype(np.float32), cr.astype(np.float32)
    if name not in _stills:
        _stills[name] = ([still_yuv(ASSETS / w, "", SW, SH) for w in WINDOWS] if name == "screen"
                         else [still_yuv(PHOTO, "crop=2400:1250:0:880,", PW, PH)])
    if name == "screen":
        # Three windows, 5 s each, scrolled down in eased half-second steps.
        shown, at = divmod(k, 150)
        planes = _stills[name][shown % 3]
        step, into = divmod(at, 50)
        ease = min(1.0, into / 15)
        y0 = 2 * int((step + ease * ease * (3 - 2 * ease)) * (SH - H * 2) / 3 / 2)
        x0 = 0
    else:
        planes = _stills[name][0]
        x0 = 2 * int((PW - W * 2) * k / FRAMES / 2)
        y0 = 2 * int((PH - H * 2) * k / FRAMES / 2)
    y, cb, cr = planes
    return (y[y0:y0 + H * 2, x0:x0 + W * 2].astype(np.float32),
            cb[y0 // 2:y0 // 2 + H, x0 // 2:x0 // 2 + W].astype(np.float32),
            cr[y0 // 2:y0 // 2 + H, x0 // 2:x0 // 2 + W].astype(np.float32))


# MARK: - The composites

def u8(a):
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def band(truth, radius=8):
    """255 inside the 8 px band round the truth's edge, else 0: every pixel within `radius`
    (Chebyshev) of one whose right or lower neighbour differs across 127, as
    `mask_track_writer.swift`'s `edgeBand` marks it for CO-S2."""
    inside = truth > 127
    edge = np.zeros_like(inside)
    across, below = inside[:, 1:] != inside[:, :-1], inside[1:] != inside[:-1]
    edge[:, 1:] |= across
    edge[:, :-1] |= across
    edge[1:] |= below
    edge[:-1] |= below
    return grow(edge, radius).astype(np.uint8) * 255


def piece(task):
    """Frames `first`…`first + count` of the composites, from the source at `start`: the
    truth's bytes, its band's, and per background the 1080p 4:4:4 and the 4K 4:2:0 bytes."""
    first, start, count = task
    out = []
    for n, (y4, cb, cr) in enumerate(frames(start, count)):
        k = first + n
        y4, cb, cr = (p.astype(np.float32) for p in (y4, cb, cr))
        alpha, (colour, carried, own), _ = key(down(y4, 2), cb, cr)
        # The truth is the 8-bit plane, so the blend uses that and not the float.
        truth = u8(alpha * 255)
        alpha = truth.astype(np.float32) / 255
        alpha4, own4 = up2(alpha), up2(own)
        person4 = own4 * y4 + (1 - own4) * up2(carried)
        row = {}
        for name in BACKGROUNDS:
            by, bb, br = background(name, k)
            chroma = [alpha * c + (1 - alpha) * b for c, b in zip(colour[1:], (bb, br))]
            small = alpha * colour[0] + (1 - alpha) * down(by, 2)
            large = alpha4 * person4 + (1 - alpha4) * by
            chroma = b"".join(u8(c).tobytes() for c in chroma)
            row[name] = (u8(small).tobytes() + chroma, u8(large).tobytes() + chroma)
        out.append((truth.tobytes(), band(truth).tobytes(), row))
    return first, out


COLOUR = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
          "-color_range", "tv", "-video_track_timescale", "600"]


def encoder(out, size, pixels, codec):
    return subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pixels,
                             "-s", size, "-r", str(FPS), "-color_range", "tv", "-colorspace",
                             "bt709", "-i", "-", "-pix_fmt", "yuv420p", *codec, *COLOUR,
                             str(out)], stdin=subprocess.PIPE)


X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", "30"]
HEVC = ["-c:v", "hevc_videotoolbox", "-b:v", "120M", "-tag:v", "hvc1", "-g", "30"]


def movie(name, size):
    return MEDIA / f"{name}_{size}.mov"


def source_times():
    run = subprocess.run([FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error", "-select_streams",
                          "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0",
                          str(SOURCE)], capture_output=True, text=True, check=True)
    return sorted(float(line.strip(",")) for line in run.stdout.split())


def segment_of():
    """Each composite frame's segment name, in order."""
    return [name for name, _, n in SEGMENTS for _ in range(n)]


def make(workers=9, chunk=6):
    times = np.array(source_times())
    tasks, first = [], 0
    for _, start, n in SEGMENTS:
        at = int(np.searchsorted(times, start - 1e-4))
        for i in range(0, n, chunk):
            # A quarter of a frame early, so the seek lands on this frame and no other.
            tasks.append((first + i, times[at + i] - 0.25 / FPS, min(chunk, n - i)))
        first += n
    pipes = {}
    for name in BACKGROUNDS:
        pipes[name] = (
            encoder(movie(name, "1080").with_suffix(".partial.mov"), f"{W}x{H}", "yuv444p", X264),
            encoder(movie(name, "4k").with_suffix(".partial.mov"), f"{W * 2}x{H * 2}", "yuv420p",
                    HEVC))
    done = 0
    with ProcessPoolExecutor(workers) as pool, open(MEDIA / "truth.partial", "wb") as truth, \
            open(MEDIA / "band.partial", "wb") as edges:
        # A bounded window: 4K frames are large, and the encoders set the pace.
        waiting, queue = [], iter(tasks)
        for task in queue:
            waiting.append(pool.submit(piece, task))
            if len(waiting) < workers + 3:
                continue
            done = drain(waiting.pop(0), done, truth, edges, pipes)
        while waiting:
            done = drain(waiting.pop(0), done, truth, edges, pipes)
    for name, both in pipes.items():
        for pipe, size in zip(both, ("1080", "4k")):
            pipe.stdin.close()
            if pipe.wait() != 0:
                raise RuntimeError(f"ffmpeg failed on {name} {size}")
            os.replace(movie(name, size).with_suffix(".partial.mov"), movie(name, size))
    os.replace(MEDIA / "truth.partial", MEDIA / "truth.raw")
    os.replace(MEDIA / "band.partial", MEDIA / "band.raw")
    for name in BACKGROUNDS:
        turned(name)
    (MEDIA / "truth.json").write_text(json.dumps(
        {"width": W, "height": H, "frames": FRAMES, "fps": FPS, "segments": segment_of(),
         "sources": [list(s) for s in SEGMENTS], "recipe": recipe()}))


def drain(future, done, truth, edges, pipes):
    first, rows = future.result()
    if first != done:
        raise RuntimeError(f"frames out of order: {first}, not {done}")
    for plane, edge, row in rows:
        truth.write(plane)
        edges.write(edge)
        for name, both in row.items():
            for pipe, data in zip(pipes[name], both):
                pipe.stdin.write(data)
    return done + len(rows)


def turned(name):
    """Rule (f)'s twin: the 1080p composite stored a quarter turn round and tagged to
    display as the original does, as a phone held upright stores its picture."""
    base = movie(name, "1080")
    stored, out = MEDIA / f"{name}_turned.partial.mov", MEDIA / f"{name}_turned.mov"
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(base), "-vf", "transpose=1",
                    "-pix_fmt", "yuv420p", *X264, *COLOUR, str(stored)], check=True)
    subprocess.run([FFMPEG, "-v", "error", "-y", "-display_rotation", "90", "-i", str(stored),
                    "-c", "copy", str(out)], check=True)
    stored.unlink()


def recipe():
    """What the truth and the composites depend on: the numbers and the code that made them."""
    parts = [repr((SEGMENTS, LOW, HIGH, INSIDE, OUTSIDE, PIECE, X264, HEVC, WINDOWS))]
    parts += [inspect.getsource(f) for f in (
        box, grow, shrink, down, up2, reach, cloth, key, person, still_yuv, background, band,
        piece)]
    return hashlib.sha256("".join(parts).encode()).hexdigest()


def made():
    """Whether everything `make` writes is there, whole, and made as this file makes it."""
    truth = MEDIA / "truth.raw"
    names = [movie(n, s) for n in BACKGROUNDS for s in ("1080", "4k", "turned")]
    return (truth.exists() and truth.stat().st_size == FRAMES * W * H
            and (MEDIA / "band.raw").exists()
            and (MEDIA / "truth.json").exists() and all(p.exists() for p in names)
            and json.loads((MEDIA / "truth.json").read_text()).get("recipe") == recipe())


if __name__ == "__main__":
    if sys.argv[1:2] == ["look"]:
        with ProcessPoolExecutor(8) as pool:
            for line in pool.map(look, [float(t) for t in sys.argv[2:]]):
                print(line)
    elif sys.argv[1:] == ["make"]:
        make()
    else:
        sys.exit("skey1.py look <seconds>… | make")
