#!/usr/bin/env python3
"""A project's written filters drawn by the app, at every door, and who waits for a compile (FE3b
part 2, phase 2b-3; spec §11 WF-29, #903).

    python3 tools/proof/filter_doors_proof.py [--only ROWS] [--base] [--mutant NAME]
                                              [--frames DIR] [--timing [--smoke]] [--app PATH]

Drives its own instances on a scratch home with `-RCDevWrittenFilters YES`, at full Preview Quality.
**The measure:** A and B are opaque noise stills, each channel on the same side of 0.5 in both and of
another value; under Posterize at `amount` 1, `steps` 2 they are one picture. They are laid at 0–1 s
and 1–2 s of one track with one set of settings. "Equal" is A's frame and B's as the same bytes at
each of three doors: `render_frame`'s PNG, `play_preview`'s digests, and the decoded frames of a
`prores_4444` export. No row compares a door with a door. An export refused because a filter cannot be
drawn (WF-30) has no frames, so a row that meets one fails by what it measured.

- C1 (CONTROL) the pair with no filter differs at each door. K1 Posterize: equal. K2 `amount` 0: the
  bytes of the clip with no filter, at each door. K3 Threshold, `softness` 0, on the grey pair: equal.
- T1 cropped 120/60/90/40; T2 that with a 40-pixel corner radius at `opacity` 0.5; T3 four filters:
  equal. T4 Invert at 0.8 before and after Posterize: each equal, and the two orders different (at 1 they
  are one picture, since 1 − x is stepped as x is).
- D1–D14 §2's table, each equal and a FAIL as a rotten fixture unless the pair differs unfiltered:
  D1 moving with Motion Blur; D2 a drop shadow; D3 a reflection; D4 Film in 3D; D5 as a luma matte;
  D6 inside a nest turned, scaled and half clear; D7 a dissolve from A to B, each frame
  that of a dissolve, with no filter, of a still already stepped; D8 a Zoom transition on an unevenly cropped clip; D9 a spotlight's Zoom 2, on a
  pair alike wherever a sample mixes the two sides; D10 a
  recorded cursor; D11 chroma key; D12 Remove Background, which also finds a filter
  that divides by too large a least alpha along the outline; D13 a subject copy; D14 a video stored
  turned 90°.
- H1 an HLG canvas, on the grey pair: its levels lie clear of the cut the lift to HLG moves. H2 a
  linear-light canvas. Each equal at `render_frame`, the preview and a `prores_422` export, H1's an HDR one.
- Q1 at Preview Quality Half, M flat 2 × 2 blocks and N blocks of the same mean: one picture under
  Posterize, and two at full quality (CONTROL). Q2 (RECORD) the two under `render_frame {max_width}`.
- W0–W4 under `-RCDevFilterCompileHold 6`, View ▸ Scopes shown, in this order from the edit: W0 it is
  answered in under 2 s; W1 the preview shows what it showed before; W3 `render_frame` of A and of B are
  byte-equal; W2 the paused readouts become the filtered frame's with no edit; W4 the export queued
  straight after the edit is one picture.
- R1 under `-RCDevFilterCompileFault 2` the first `render_frame` pair differs, the second is equal,
  and the preview then shows one picture with no edit.
- X1 under `-RCDevFilterFault YES` `render_frame` of a filtered clip is an error and no PNG; of an
  unfiltered clip, a PNG.
- S1 a package moved and closed while its export waits: one picture. S2 moved while it is being
  written: it starts again, and is one picture. S3 a never-saved project closed while its export waits:
  one picture, its filters' folder on disk until the job ends and gone after. S4 an untitled project
  saved, S5 then opened in another instance: its first pair is equal. S6 `new_project_from_range`, at a
  path and untitled, neither edited: each equal at the three doors.
- L1 no `Frame Job: ` line in any log. F1 with `--frames DIR`: a card through `render_frame`, with no
  filter and under each bundled one at its defaults.
- B1 with `--base`: C1's project, and one with a file in `filters/` whose clips carry Sepia alone, are
  the bytes of the base's app at the three doors. That app is built whole (`tree_copy.default_base()`)
  and kept at `work/filter-doors/base`.

`--timing` (alone; RECORD rows, nothing scored) is `play_preview`'s `compose_ms` on a 3840 × 2160
project, whole-frame time, beside the owner's lines. On a quiet Mac. `--smoke` only shows that it runs.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs the
mutant's rows: CAUGHT (exit 0) when each of them fails by what it measured, and not by an error on the
way, else SURVIVED (exit 1). Debug by default
(`RC_PROOF_APP=release` for the record). Needs ffmpeg.
"""

import argparse
import array
import contextlib
import glob
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import hide_first_proof as hide  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402
from hide_first_proof import check, differing, ffmpeg, filters, media, need, write_png  # noqa: E402

BASE = ROOT / "tools/proof/work/filter-doors"
SEC = 600_000
W, H = 640, 360
PLAIN = ["C1", "K1", "K2", "K3", "T1", "T2", "T3", "T4"]
DRAWN = [f"D{n}" for n in range(1, 15)]
WAITS = ["W0", "W1", "W3", "W2", "W4"]
KEEPS = ["S1", "S2", "S3", "S4", "S5", "S6"]
ROWS = [*PLAIN, *DRAWN, "H1", "H2", "Q1", "Q2", *WAITS, "R1", "X1", *KEEPS, "L1", "F1", "B1"]
# `CANNED` holds the real analysis too, which would otherwise publish over the masks D12 and D13 put in.
FULL = ["-RCDevWrittenFilters", "YES", "-FrameJobPreviewQuality", "0", *hide.CANNED]
HALF = ["-RCDevWrittenFilters", "YES", "-FrameJobPreviewQuality", "1", *hide.CANNED]
HOLD = 6
SOURCES = "app/Sources/"
CARRY = "            try DerivedCarry.carryFilters(from: try source.filtersFolder, into: document)\n"
WINDOW = ("            carried = try carryCaches(from: source, into: document)\n"
          "            document.makeWindowControllers()\n")
# name: (the rows each of which it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "publish-off": (["K1"], [(
        SOURCES + "ProjectDocument+Reverse.swift",
        "        resolution.filters = publishedFilters\n", "")]),
    "frame-wait-off": (["W3"], [(
        SOURCES + "Exporter+Frame.swift",
        "        let undrawn = waitForFrameFilters(\n"
        "            project: project, key: key, at: t, options: options, retrying: retriesFilters)\n",
        "        let undrawn: [UndrawnFilter] = []\n")]),
    "export-wait-off": (["W4"], [(
        SOURCES + "Exporter+RampAudio.swift",
        "        try waitForExportFilters(settings: settings, key: key, cancelled: cancelled)\n", "")]),
    "refresh-off": (["W2"], [(
        SOURCES + "EditorViewController+Filters.swift", "        playback.refreshPausedFrame()\n", "")]),
    "retry-unasked": (["R1"], [(
        SOURCES + "AgentServer+Render.swift", "retriesFilters: true)", "retriesFilters: false)")]),
    "moved-drops": (["S1"], [(
        SOURCES + "ExportQueueController+Files.swift",
        "        next.filters = filters.map { map($0) ?? $0 }\n", "")]),
    "move-goes-on": (["S2"], [(
        SOURCES + "ExportQueueController+Files.swift",
        "                || next.reverse.filters != job.reverse.filters\n", "")]),
    "root-removed": (["S3"], [(
        SOURCES + "ProjectDocument+Filters.swift", "        ExportHeldFiles.shared.remove(root)\n",
        "        try? FileManager.default.removeItem(at: root)\n")]),
    "quality-one": (["Q1"], [(
        SOURCES + "MetalRenderer.swift",
        "filterPool.beginFrame(quality: Double(target.width) / Double(max(1, canvas.width)))",
        "filterPool.beginFrame(quality: 1)")]),
    "carry-late": (["S6"], [(SOURCES + "ProjectDocument+Derived.swift", CARRY + WINDOW, WINDOW + CARRY)]),
}


# ---- the pictures -----------------------------------------------------------------

def table(low, high):
    """Two byte tables: a byte below 128 to the range `low`, any other to `high`, each byte to another
    value of its range in the second than in the first."""
    def one(turned):
        out = bytearray()
        for byte in range(256):
            first, last = low if byte < 128 else high
            count = last - first + 1
            out.append(first + (byte + turned * (count // 2)) % count)
        return bytes(out)
    return one(0), one(1)


def pixels(channels, seed, count=W * H):
    return random.Random(seed).randbytes(count * channels)


def grey(values):
    out = bytearray(len(values) * 3)
    for channel in range(3):
        out[channel::3] = values
    return out


def boxed(values):
    """`values` with a green box in the middle, for the chroma key."""
    out = bytearray(values)
    for y in range(120, 240):
        at = (y * W + 220) * 3
        out[at:at + 200 * 3] = b"\x00\xff\x00" * 200
    return out


def tiled():
    """A pair for a picture read between its pixels: 40-pixel tiles of one side each, the two alike within
    3 pixels of a tile's edge, so a sample that mixes two sides mixes the same values in both."""
    sides, noise = pixels(3, 905, W * H // 1600), pixels(3, 906)
    a, b = bytearray(W * H * 3), bytearray(W * H * 3)
    low, high = table((8, 107), (8, 107)), table((140, 239), (140, 239))
    for y in range(H):
        for x in range(W):
            inside = 3 <= x % 40 < 37 and 3 <= y % 40 < 37
            for channel in range(3):
                at = (y * W + x) * 3 + channel
                one, two = low if sides[(y // 40 * (W // 40) + x // 40) * 3 + channel] < 128 else high
                a[at] = one[noise[at]]
                b[at] = (two if inside else one)[noise[at]]
    return a, b


def blocks():
    """M, flat 2 × 2 blocks at 89 or 166, and N, two texels of each 76 above and two 76 below."""
    bits = pixels(1, 5, W * H // 4)
    flat, rough = bytearray(W * H), bytearray(W * H)
    for y in range(H):
        for x in range(W):
            value = 89 if bits[y // 2 * (W // 2) + x // 2] < 128 else 166
            flat[y * W + x] = value
            rough[y * W + x] = value + (76 if (x + y) % 2 else -76)
    return grey(flat), grey(rough)


def movie(name, still, how="null", flags=()):
    """A one-second uncompressed movie of a still, which AVFoundation decodes byte for byte."""
    stored = media(f"{name}-stored.mov")
    ffmpeg("-loop", 1, "-framerate", 10, "-t", 1, "-i", media(still), "-vf", how, "-c:v", "rawvideo",
           "-pix_fmt", "argb", "-tag:v", "raw ", stored)
    ffmpeg(*flags, "-i", stored, "-c", "copy", media(f"{name}.mov"))
    stored.unlink()


def make_media():
    noise, greys = pixels(3, 903), pixels(1, 904)
    for side, tones, flat in zip("ab", table((8, 107), (140, 239)), table((20, 60), (160, 235))):
        write_png(media(f"noise-{side}.png"), W, H, noise.translate(tones))
        write_png(media(f"grey-{side}.png"), W, H, grey(greys.translate(flat)))
        if need("D11"):
            write_png(media(f"green-{side}.png"), W, H, boxed(grey(greys.translate(flat))))
        if need("D14"):
            movie(f"turned-{side}", f"noise-{side}.png", "transpose=1", ["-display_rotation", "90"])
        if need("D10"):
            movie(f"pointed-{side}", f"noise-{side}.png")
            pointer(f"pointed-{side}")
    if need("D9"):
        for side, values in zip("ab", tiled()):
            write_png(media(f"tiled-{side}.png"), W, H, values)
    if need("D7"):
        write_png(media("noise-stepped.png"), W, H, noise.translate(bytes(128) + b"\xff" * 128))
    if need("Q1", "Q2"):
        for side, values in zip("mn", blocks()):
            write_png(media(f"block-{side}.png"), W, H, values)
    if need("D5"):
        write_png(media("white.png"), W, H, b"\xff" * (W * H * 3))


def pointer(name):
    """A cursor file beside `<name>.mov`: `hide_first_proof.py`'s, its square in the middle."""
    hide.make_pointer()
    cursor = json.loads(media("pointer.fjcursor").read_text())
    whole = [0, 0, W * 50, H * 50]
    cursor.update(source_frame=whole, point_size=whole[2:], content_size=[W, H], movie_size=[W, H])
    cursor["moves"].update(x=[W * 25], y=[H * 25])
    for row in cursor["geometry"]:
        row.update(screen_rect=whole, content_rect=whole)
    media(f"{name}.fjcursor").write_text(json.dumps(cursor))


# ---- the app ----------------------------------------------------------------------

def custom(name, **settings):
    return {"kind": "custom", "filter": name, "settings": settings}


POSTERIZE = [custom("posterize", amount=1, steps=2)]
CROP = {"l": 120, "t": 60, "r": 90, "b": 40}


class Look:
    """A project's two seconds at the three doors: what each drew, and nothing edited to see it."""

    def __init__(self, doc, preset="prores_4444"):
        self.shots = [doc.shot(SEC // 2), doc.shot(3 * SEC // 2)]
        self.played = [doc.played(0), doc.played(SEC)]
        self.sums = doc.exported(preset)

    def doors(self, moving=False):
        """(door, equal, detail): the first second against the second, in step when `moving`."""
        a, b = self.shots
        yield "frame", a.hash == b.hash, "byte-equal" if a.hash == b.hash else apart(a, b)
        halves, both = [set(f.values()) for f in self.played], set(self.played[0]) & set(self.played[1])
        if moving:
            same = len(both) > 1 and all(self.played[0][t] == self.played[1][t] for t in both)
        else:
            same = len(halves[0]) == 1 and halves[0] == halves[1]
        yield "preview", same, (f"{len(self.played[0])} and {len(self.played[1])} frames, "
                                f"{len(halves[0])} and {len(halves[1])} pictures")
        first, second = self.sums[:30], self.sums[30:]
        same = first == second if moving else len(set(self.sums)) == 1
        yield "export", len(self.sums) == 60 and same, (
            f"{len(self.sums)} frames, {len(set(first))} and {len(set(second))} pictures")

    def same_as(self, other):
        """Each door's bytes against `other`'s, second by second."""
        digests = [[set(f.values()) for f in look.played] for look in (self, other)]
        return {"frame": [s.hash for s in self.shots] == [s.hash for s in other.shots],
                "preview": digests[0] == digests[1] and all(digests[0]),
                "export": self.sums == other.sums and len(self.sums) == 60}


def apart(a, b):
    try:
        found = list(differing(a, b))
    except Exception as error:  # noqa: BLE001 — the detail of a difference already found
        return f"differ ({error})"
    return f"{len(found)} pixels differ, by up to {max((d for *_, d in found), default=0)}/255"


class Shot:
    """One PNG: its bytes' hash, and its pixels when they are asked for."""

    def __init__(self, path):
        self.hash, self.path = hide.hashlib.sha256(Path(path).read_bytes()).hexdigest(), path

    def __getattr__(self, name):
        if name not in ("width", "height", "data"):
            raise AttributeError(name)
        self.width, self.height, self.data = hide.png_read.rgba8(str(self.path))
        return self.__dict__[name]


class Doc:
    """One open project; `path` addresses it, or None for the front, untitled one."""

    made = 0

    def __init__(self, client, path=None):
        self.client, self.path, self.scope, self.clips = client, path and Path(path), {}, []
        self.media = {}

    @classmethod
    def new(cls, client, name=None, size=(W, H)):
        path = hide.WORK / f"{name}.framejob" if name else None
        client.call("new_project", **({"path": str(path)} if path else {}))
        doc = cls(client, path)
        doc.call("set_canvas", width=size[0], height=size[1], fps=[30, 1])
        return doc

    @classmethod
    def pair(cls, client, name, files, seconds=1):
        """Two files, `seconds` each, one after the other on one track."""
        doc = cls.new(client, name)
        track = doc.track()
        for i, file in enumerate(files):
            doc.place(media(file), track, i * seconds * SEC, (i + 1) * seconds * SEC)
        return doc

    def call(self, tool, **arguments):
        named = {"project": str(self.path)} if self.path else {}
        return self.client.call_with(tool, {**named, **arguments})

    def change(self, tool, **arguments):
        """An edit that may already hold."""
        try:
            self.call(tool, **arguments)
        except mcp.ToolError as error:
            if "made no change" not in str(error):
                raise

    def project(self):
        return self.call("get_project")["project"]

    def track(self, **where):
        before = {t["id"] for t in self.project()["tracks"]}
        self.call("add_track", **where)
        return next(t["id"] for t in self.project()["tracks"] if t["id"] not in before)

    def place(self, path, track, at, until):
        imported = self.media.get(path) or self.call("import_media", path=str(path))["media"]
        self.media[path] = imported  # a second import of one file is refused as no change
        clip = self.call("add_clip", track=track, media=imported, at=at)["new_clips"][0]
        self.change("trim_end", clip=clip, to=until)
        self.change("set_video", clips=[clip], patch={"scale": 1})
        self.clips.append(clip)
        return clip

    def video(self, **patch):
        self.change("set_video", clips=self.clips, patch=patch, **self.scope)

    def shot(self, t=SEC // 2, **extra):
        Doc.made += 1
        out = hide.WORK / "frames" / f"{Doc.made}.png"
        self.call("render_frame", t=t, path=str(out), **extra)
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

    def played(self, start, tries=6):
        """Tick from `start` → digest of its second; played again when a busy Mac composed none."""
        for _ in range(tries):
            digests = self.play(0.9, start, digests=True, await_start=True)["digests"]
            found = {int(t) - start: d for t, d in digests.items() if start <= int(t) < start + SEC}
            if found:
                return found
        return {}

    def queue(self, preset="prores_4444"):
        """An export asked for now: (its id, its path)."""
        Doc.made += 1
        out = hide.WORK / "exports" / f"{Doc.made}.mov"
        asked = self.call("export", preset=preset, path=str(out))
        return asked["export_id"], Path(asked["path"])

    def exported(self, preset):
        export_id, path = self.queue(preset)
        return sums(self.client, export_id, path)

    def close(self):
        self.call("close_project", discard=True)


def sums(client, export_id, path):
    """Every decoded frame's MD5, once the export is done; none for one refused because a written filter
    cannot be drawn (spec §11 WF-30), which wrote no file. Any other failure raises."""
    try:
        client.wait_export(export_id, seconds=240)
    except mcp.ToolError as error:
        if "cannot be drawn" not in str(error):
            raise
        return []
    run = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "framemd5", "-"],
                         capture_output=True, text=True, timeout=300, env=bounded.child_env())
    path.unlink()
    return [line.split(",")[-1].strip() for line in run.stdout.splitlines()
            if line and not line.startswith("#")]


def one_picture(name, frames, count, what):
    check(name, len(frames) == count and len(set(frames)) == 1,
          f"{what}: {len(frames)} frames, {len(set(frames))} pictures")


broken = set()


@contextlib.contextmanager
def scoring(*names):
    """A failure inside fails its rows, never the run; and it catches no mutant."""
    try:
        yield
    except Exception as error:  # noqa: BLE001
        broken.update(names)
        for name in names:
            check(name, False, f"{type(error).__name__}: {error}")


def equal(name, what, look, moving=False):
    doors = list(look.doors(moving))
    check(name, all(same for _, same, _ in doors),
          f"{what}: " + "; ".join(f"{d} {detail}" for d, _, detail in doors))


def differs(name, what, look, moving=False):
    """CONTROL: at each door the two seconds are not one picture."""
    doors = list(look.doors(moving))
    check(name, not any(same for _, same, _ in doors),
          f"CONTROL {what}, unfiltered: " + "; ".join(f"{d} {detail}" for d, _, detail in doors))


# ---- the rows ---------------------------------------------------------------------

def plain_rows(client):
    doc = Doc.pair(client, "plain", ["noise-a.png", "noise-b.png"])
    bare = None
    if need("C1", "K2"):
        with scoring("C1", "K2"):
            bare = Look(doc)
            differs("C1", "the pair", bare)
    still = {"crop": {"l": 0, "t": 0, "r": 0, "b": 0}, "corner_radius": 0, "opacity": 1}
    half = filters(("invert", 0.8))
    for name, what, patch in (
            ("K1", "Posterize", {"filters": POSTERIZE}),
            ("T1", "cropped", {"filters": POSTERIZE, "crop": CROP}),
            ("T2", "cropped, a corner radius, half clear",
             {"filters": POSTERIZE, "crop": CROP, "corner_radius": 40, "opacity": 0.5}),
            ("T3", "four filters", {"filters": [
                *filters(("invert", 1)), *POSTERIZE, *filters(("sepia", 1)),
                custom("solarize", amount=1, level=0.6)]})):
        if name in hide.selected:
            with scoring(name):
                doc.video(**{**still, **patch})
                equal(name, what, Look(doc))
    if "T4" in hide.selected:
        with scoring("T4"):
            doc.video(**still, filters=half + POSTERIZE)
            before = Look(doc)
            equal("T4", "Invert, then Posterize", before)
            doc.video(filters=POSTERIZE + half)
            after = Look(doc)
            equal("T4", "Posterize, then Invert", after)
            moved = [door for door, same in before.same_as(after).items() if not same]
            check("T4", len(moved) == 3, f"the two orders differ at {moved}")
    if "K2" in hide.selected and bare:
        with scoring("K2"):
            doc.video(**still, filters=[custom("posterize", amount=0, steps=2)])
            same = Look(doc).same_as(bare)
            check("K2", all(same.values()), f"at amount 0, the bytes of the clip with no filter: {same}")
    doc.close()
    if "K3" in hide.selected:
        with scoring("K3"):
            doc = Doc.pair(client, "grey", ["grey-a.png", "grey-b.png"])
            differs("K3", "the grey pair", Look(doc))
            doc.video(filters=[custom("threshold", amount=1, level=0.5, softness=0)])
            equal("K3", "Threshold", Look(doc))
            doc.close()


def moved(doc):
    for clip in doc.clips:
        doc.call("add_action", clip=clip, at=0, duration=SEC)
        found = next(c for c in doc.project()["clips"] if c["id"] == clip)
        doc.call("set_action_end", clip=clip, action=found["actions"][-1]["id"],
                 patch={"video": {"x": 200}})
    doc.video(motion_blur=0.5)


def matte(doc):
    """The pair's track cuts a white picture behind it, by its brightness."""
    clip = next(c for c in doc.project()["clips"] if c["id"] == doc.clips[0])
    doc.call("set_track", track=clip["track"], matte="luma")
    before = [t["id"] for t in doc.project()["tracks"]]
    behind, clips = doc.track(index=before.index(clip["track"])), doc.clips
    doc.clips = []
    doc.place(media("white.png"), behind, 0, 2 * SEC)
    doc.clips = clips


def nested(doc):
    doc.call("nest", clips=doc.clips)
    project = doc.project()
    outer = next(c["id"] for c in project["clips"] if c["source"].get("kind") == "nest")
    doc.change("set_video", clips=[outer], patch={"rotation": 10, "scale": 0.8, "opacity": 0.5})
    doc.scope = {"scope": project["nests"][-1]["id"]}


def cut(doc):
    doc.video(cutout=hide.CUT)
    for found in doc.project()["media"]:
        hide.install_mask(doc, found, found["path"])


def copied(doc):
    """A title behind the subject of the pair: the recipe draws each clip's subject copy to cut it."""
    doc.video(cutout={**hide.CUT, "background": "keep"})
    for found in doc.project()["media"]:
        hide.install_mask(doc, found, found["path"])
    title = doc.call("add_text_clip", track=doc.track(), at=0, duration=2 * SEC, text={
        "content": "FRAME JOB", "size": 110, "color": [1, 1, 1, 1]})["new_clips"][0]
    front = doc.shot().hash
    doc.call("set_video", clips=[title], patch={"behind_subject": True})
    check("D13", doc.shot().hash != front, "CONTROL the subject cuts the title")


def drawn_rows(client):
    noise, below = ["noise-a.png", "noise-b.png"], {"opacity": 1, "height": 1, "gap": 0, "falloff": 0}
    light = {"shape": "rect", "x": 0, "y": 0, "width": 300, "height": 180, "feather": 0, "dim": 0.5,
             "zoom": 2}
    key = {"key": [0, 1, 0], "tolerance": 0.2, "softness": 0.1, "spill": 0}
    cases = {
        "D1": ("moving with Motion Blur", noise, moved, {}),
        "D2": ("a drop shadow", noise, None, {"scale": 0.6, "shadow": {
            "color": [1, 1, 1, 1], "opacity": 1, "blur": 10, "distance": 40}}),
        "D3": ("a reflection", noise, None, {"scale": 0.5, "y": -60, "reflection": below}),
        "D4": ("Film in 3D", noise, None, {"stage": {"tilt": 20, "turn": -25, "framing": 1.3}}),
        "D5": ("as a luma matte", noise, matte, {}),
        "D6": ("inside a nest", noise, nested, {}),
        "D9": ("a spotlight", ["tiled-a.png", "tiled-b.png"], None, {"spotlight": light}),
        "D10": ("a recorded cursor", ["pointed-a.mov", "pointed-b.mov"], None, {"cursor": {"show": True}}),
        "D11": ("chroma key", ["green-a.png", "green-b.png"], None, {"chroma": key}),
        "D12": ("Remove Background", noise, cut, {}),
        "D13": ("a subject copy", noise, copied, {}),
        "D14": ("stored turned", ["turned-a.mov", "turned-b.mov"], None, {}),
    }
    for name, (what, files, build, patch) in cases.items():
        if name not in hide.selected:
            continue
        with scoring(name):
            doc = Doc.pair(client, name.lower(), files)
            if name == "D10":
                doc.video(cursor={"show": False})
            flat = doc.shot().hash
            if build:
                build(doc)
            if patch:
                doc.video(**patch)
            bare = Look(doc)
            differs(name, what, bare, name == "D1")
            if name != "D14":
                check(name, bare.shots[0].hash != flat, "CONTROL it changes the frame")
            doc.video(filters=POSTERIZE)
            equal(name, what, Look(doc), name == "D1")
            doc.close()
    if "D7" in hide.selected:
        with scoring("D7"):
            dissolve_row(client)
    if "D8" in hide.selected:
        with scoring("D8"):
            # A to B in the first second, B to A in the second: the same move, in step.
            doc = Doc.new(client, "d8")
            track = doc.track()
            for i, side in enumerate("abba"):
                doc.place(media(f"noise-{side}.png"), track, i * SEC // 2, (i + 1) * SEC // 2)
            doc.video(crop=CROP)
            for clip in (doc.clips[1], doc.clips[3]):
                doc.call("add_transition", clip=clip, duration=SEC // 5, kind="zoom")
            differs("D8", "a Zoom transition, cropped", Look(doc), True)
            doc.video(filters=POSTERIZE)
            equal("D8", "a Zoom transition, cropped", Look(doc), True)
            doc.close()


def dissolve_row(client):
    """A to B under Posterize, and the still Posterize makes of both dissolved to itself with no filter. A
    dissolve is two draws whose weights add up to 1 only to a rounding, which a half float shows at pure
    white: so the unfiltered control too has a second picture in the preview and the export, and the claim
    is that every filtered frame is the control's own."""
    looks, frames = {}, {}
    for name, files in (("filtered", ("a", "b")), ("control", ("stepped", "stepped"))):
        doc = Doc.pair(client, f"d7-{name}", [f"noise-{side}.png" for side in files])
        doc.call("add_transition", clip=doc.clips[1], duration=3 * SEC // 5, kind="cross_dissolve")
        if name == "filtered":
            differs("D7", "a dissolve from A to B", Look(doc))
            doc.video(filters=POSTERIZE)
        looks[name] = Look(doc)
        frames[name] = [doc.shot(SEC - 3 * SEC // 10 + n * SEC // 30) for n in range(18)]
        if name == "control":
            apart_by = spread(doc)
        doc.close()
    one, other = looks["filtered"], looks["control"]
    stills = [a.hash == b.hash for a, b in zip(frames["filtered"], frames["control"])]
    steps = [(set(a) & set(b), all(a[t] == b[t] for t in set(a) & set(b)))
             for a, b in zip(one.played, other.played)]
    seen = [len({d for second in look.played for d in second.values()}) for look in (one, other)]
    check("D7", seen[1] == len(set(other.sums)) == 2 and len({f.hash for f in frames["control"]}) == 1,
          f"CONTROL with no filter: {seen[1]} pictures in the preview, {len(set(other.sums))} in the export, "
          f"which ProRes puts up to {apart_by:.1f}/255 apart, and 1 at render_frame")
    check("D7", all(stills) and one.shots[0].hash == other.shots[0].hash,
          f"{sum(stills)}/18 frames of the overlap are the control's bytes")
    check("D7", all(len(both) > 1 and same for both, same in steps),
          f"the preview: {seen[0]} pictures, {[len(both) for both, _ in steps]} frames in step, equal "
          f"{[same for _, same in steps]}")
    check("D7", one.sums == other.sums and len(one.sums) == 60,
          f"the export: {len(one.sums)} frames, {len(set(one.sums))} pictures, equal {one.sums == other.sums}")


def spread(doc):
    """The largest difference between two pictures of a `prores_4444` export, in 255ths."""
    export_id, path = doc.queue()
    doc.client.wait_export(export_id, seconds=240)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgba64le",
                          "-"], capture_output=True, timeout=300, env=bounded.child_env()).stdout
    path.unlink()
    size = W * H * 8
    first, *rest = [array.array("H", one) for one in {raw[at:at + size] for at in range(0, len(raw), size)}]
    return max((abs(p - q) for other in rest for p, q in zip(first, other)), default=0) / 257


def transfer(doc, preset):
    """The transfer an export is labelled with."""
    export_id, path = doc.queue(preset)
    doc.client.wait_export(export_id, seconds=240)
    said = bounded.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_transfer", "-of", "csv=p=0", str(path)], 60)["stdout"].strip()
    path.unlink()
    return said


def canvas_rows(client):
    for name, what, files, canvas in (
            ("H1", "an HLG canvas", "grey", {"output": "hlg"}),
            ("H2", "a linear-light canvas", "noise", {"blending": "linear"})):
        if name not in hide.selected:
            continue
        with scoring(name):
            doc = Doc.pair(client, name.lower(), [f"{files}-a.png", f"{files}-b.png"])
            doc.call("set_canvas", **canvas)
            differs(name, what, Look(doc, "prores_422"))
            doc.video(filters=POSTERIZE)
            equal(name, what, Look(doc, "prores_422"))
            if name == "H1":
                said = transfer(doc, "prores_422")
                check("H1", said == "arib-std-b67", f"the export is HDR: labelled {said}")
            doc.close()


def block_rows(client, half):
    """Q1 at Half, its control and Q2 at full quality."""
    doc = Doc.pair(client, "half" if half else "full", ["block-m.png", "block-n.png"])
    doc.video(filters=POSTERIZE)
    doc.shot()
    pictures = [set(doc.played(i * SEC).values()) for i in (0, 1)]
    same = all(len(p) == 1 for p in pictures) and pictures[0] == pictures[1]
    check("Q1", same == half and all(pictures), f"{'at Half' if half else 'CONTROL at full quality'}: "
          f"{'one picture' if same else 'two pictures'}")
    if not half and "Q2" in hide.selected:
        small = [doc.shot(t, max_width=W // 2) for t in (SEC // 2, 3 * SEC // 2)]
        check("Q2", True, f"RECORD render_frame max_width {W // 2}: {small[0].width} × {small[0].height}, "
              + ("byte-equal, so the filter worked on the smaller picture"
                 if small[0].hash == small[1].hash else
                 f"{apart(*small)}, so the filter worked on the full picture"))
    doc.close()


def until(what, body, seconds=60, pause=0.05):
    end = time.monotonic() + seconds
    while True:
        got = body()
        if got:
            return got
        if time.monotonic() > end:
            raise RuntimeError(f"not within {seconds} s: {what}")
        time.sleep(pause)


PERCENT = re.compile(r"clipped (\d+\.\d) %")


def readouts(doc):
    """The paused scopes' clipped highlights and shadows, in percent, or None while there is none."""
    Doc.made += 1
    out = hide.WORK / "frames" / f"{Doc.made}-preview.png"
    got = doc.call("snapshot_ui", window="editor", view="preview", path=str(out), fill_preview=False)
    views = {v.get("id"): v for v in json.loads(Path(got["layout_path"]).read_text())["views"]}
    found = [PERCENT.search(views.get(f"scopes.top.{which}", {}).get("text") or "")
             for which in ("highlights", "shadows")]
    return tuple(float(m.group(1)) for m in found) if all(found) else None


def wait_rows(client):
    doc = Doc.pair(client, "waits", ["noise-a.png", "noise-b.png"])
    doc.call("perform_menu_item", path=["View", "Scopes"])
    shown = set(doc.played(0).values())
    doc.call("set_playhead", t=SEC // 2)
    time.sleep(1)
    bare = until("the unfiltered readouts", lambda: readouts(doc), 15)
    start = time.monotonic()
    doc.call("set_video", clips=doc.clips, patch={"filters": POSTERIZE})
    took = time.monotonic() - start
    check("W0", took < 2, f"the edit answered in {took:.2f} s")
    queued = doc.queue()
    still = set(doc.played(0, tries=1).values())
    doc.call("set_playhead", t=SEC // 2)
    early = until("the readouts while it compiles", lambda: readouts(doc), 5)
    spent = time.monotonic() - start
    check("W1", spent < HOLD and len(shown) == 1 and still == shown and early == bare,
          f"{spent:.1f} s after the edit: the preview's picture {'as before' if still == shown else 'moved'}"
          f", the readouts {early}, before it {bare}")
    a, b = doc.shot(SEC // 2), doc.shot(3 * SEC // 2)
    check("W3", a.hash == b.hash, f"render_frame, {time.monotonic() - start:.1f} s after the edit: "
          + ("byte-equal" if a.hash == b.hash else apart(a, b)))
    framed = hide.WORK / "frames" / "waveform.png"
    doc.call("render_frame", t=SEC // 2, path=str(framed), waveform=True)
    data = json.loads(Path(f"{framed}.waveform.json").read_text())
    want, seen = (data["highlights"], data["shadows"]), None

    def landed():
        nonlocal seen
        seen = readouts(doc)
        return seen and all(abs(p - q) <= 0.2 for p, q in zip(seen, want))
    try:
        until("the filtered readouts", landed, 10, 0.3)
        done = True
    except RuntimeError:
        done = False
    check("W2", done and any(abs(p - q) > 1 for p, q in zip(seen, early)),
          f"with no edit, the readouts {seen}; the filtered frame's {want}")
    one_picture("W4", sums(client, *queued), 60, "the export queued at the edit")
    doc.close()


def retry_row(client):
    doc = Doc.pair(client, "retry", ["noise-a.png", "noise-b.png"])
    doc.video(filters=POSTERIZE)
    pairs = [[doc.shot(t) for t in (SEC // 2, 3 * SEC // 2)] for _ in range(2)]
    equal_ = [a.hash == b.hash for a, b in pairs]
    check("R1", equal_ == [False, True], f"the first pair equal {equal_[0]}, the second {equal_[1]}")
    halves = [set(doc.played(i * SEC).values()) for i in (0, 1)]
    check("R1", len(halves[0]) == 1 and halves[0] == halves[1],
          f"the preview then: {len(halves[0])} and {len(halves[1])} pictures, one: {halves[0] == halves[1]}")
    doc.close()


def fault_row(client):
    doc = Doc.pair(client, "fault", ["noise-a.png", "noise-b.png"])
    check("X1", doc.shot().data, "an unfiltered clip draws")
    doc.video(filters=POSTERIZE)
    out, said = hide.WORK / "frames" / "fault.png", None
    try:
        doc.call("render_frame", t=SEC // 2, path=str(out))
    except mcp.ToolError as error:
        said = str(error)
    check("X1", said is not None and not out.exists(), f"no texture: {said or 'a frame was drawn'}")
    doc.close()


# ---- the folder kept: a move, a close, a save, a copy --------------------------------

@contextlib.contextmanager
def held(client):
    """The queue held by a long export of another project, until what is yielded is called."""
    other = Doc.new(client)
    track = other.project()["tracks"][0]["id"]
    other.call("add_text_clip", track=track, at=0, duration=3600 * SEC, text={"content": "HOLD"})
    export_id, _ = other.queue("h264")
    other.close()
    until("the holding export runs",
          lambda: client.call("export_status", export_id=export_id)["status"] == "running", 20)
    going = [True]

    def go():
        if going:
            going.clear()
            client.call("cancel_export", export_id=export_id)
    try:
        yield go
    finally:
        go()


def filtered(client, name, seconds=1):
    doc = Doc.pair(client, name, ["noise-a.png", "noise-b.png"], seconds)
    doc.video(filters=POSTERIZE)
    return doc


def roots():
    """Every unsaved project's filters' folder, any instance's; a scratch home does not move them."""
    return set(glob.glob(os.path.join(os.path.realpath(tempfile.gettempdir()), "FrameJob", "*-filters")))


def move_rows(client):
    if "S1" in hide.selected:
        with scoring("S1"), held(client) as go:
            doc = filtered(client, "s1")
            doc.call("save_project")
            queued, to = doc.queue(), hide.WORK / "S1 moved.framejob"
            doc.call("package_command", command="move", to=str(to))
            Doc(client, to).close()
            go()
            one_picture("S1", sums(client, *queued), 60, "moved and closed while it waited")
            check("S1", not doc.path.exists(), "nothing made at the old path")
    if "S2" in hide.selected:
        with scoring("S2"):
            seconds = 60
            doc = filtered(client, "s2", seconds)
            doc.call("save_project")
            export_id, path = doc.queue()

            def status():
                got = client.call("export_status", export_id=export_id)
                if got["status"] not in ("queued", "running"):
                    raise RuntimeError(f"it ended before it was moved: {got}")
                return got.get("progress", 0) if "phase" not in got else 0
            # Well past the tenth a writing starts at, so starting again is seen to fall at any poll.
            at = until("the export is being written", lambda: (p := status()) > 0.3 and p, pause=0.02)
            to, seen = hide.WORK / "S2 moved.framejob", [at]
            doc.call("package_command", command="move", to=str(to))
            while (got := client.call("export_status", export_id=export_id))["status"] in ("queued", "running"):
                seen.append(got.get("progress", 0))
                time.sleep(0.02)
            fell = any(b < a for a, b in zip(seen, seen[1:]))
            check("S2", fell, f"moved at {at:.2f}: started again {fell}")
            one_picture("S2", sums(client, export_id, path), 2 * seconds * 30, "moved while it was written")
            Doc(client, to).close()


def close_row(client):
    with scoring("S3"), held(client) as go:
        before = roots()
        doc = filtered(client, None)
        made = roots() - before
        queued = doc.queue()
        doc.close()
        time.sleep(0.5)
        kept = made & roots()
        go()
        frames = sums(client, *queued)
        one_picture("S3", frames, 60, "never saved, closed while it waited")
        until("its folder goes", lambda: not made & roots(), 10)
        check("S3", len(made) == 1 and kept == made, f"its {len(made)} folder there until then: "
              f"{kept == made}, and gone after")


def save_row(client):
    """S4, and the package S5 opens."""
    with scoring("S4"):
        doc, path = filtered(client, None), hide.WORK / "saved.framejob"
        doc.call("save_project", path=str(path))
        doc.path = path
        a, b = doc.shot(SEC // 2), doc.shot(3 * SEC // 2)
        check("S4", a.hash == b.hash, f"saved, then render_frame: {'byte-equal' if a.hash == b.hash else apart(a, b)}")
        doc.close()


def reopen_row(client):
    with scoring("S5"):
        path = hide.WORK / "saved.framejob"
        client.call("open_project", path=str(path))
        doc = Doc(client, path)
        a, b = doc.shot(SEC // 2), doc.shot(3 * SEC // 2)
        check("S5", a.hash == b.hash, "opened in another instance, its first pair: "
              + ("byte-equal" if a.hash == b.hash else apart(a, b)))
        doc.close()


def derived_row(client):
    with scoring("S6"):
        doc, path = filtered(client, "s6"), hide.WORK / "S6 copy.framejob"
        doc.call("save_project")
        for what, where in (("at a path", {"path": str(path)}), ("untitled", {})):
            doc.call("new_project_from_range", **{"from": 0, "to": 2 * SEC}, **where)
            copy = Doc(client, path if where else None)
            equal("S6", f"New Project from Range, {what}", Look(copy))
            copy.close()
        doc.close()


# ---- the card, the base and the clock ------------------------------------------------

def card_row(client, folder):
    """F1: ramps, bars and noise, with no filter and under each bundled one at its defaults."""
    with scoring("F1"):
        folder.mkdir(parents=True, exist_ok=True)
        wide, high = 1280, 720
        ramp = bytes(v for x in range(wide) for v in (x * 255 // (wide - 1),) * 3)
        hues = bytes(v for x in range(wide) for v in (
            x * 255 // (wide - 1), 255 - x * 255 // (wide - 1), abs(2 * x - wide) * 255 // wide))
        bars = bytes(v for x in range(wide) for v in (
            (255, 255, 255), (255, 255, 0), (0, 255, 255), (0, 255, 0), (255, 0, 255), (255, 0, 0),
            (0, 0, 255), (0, 0, 0))[x * 8 // wide])
        write_png(media("card.png"), wide, high, ramp * 180 + hues * 180 + bars * 180
                  + pixels(3, 7, wide * 180))
        doc = Doc.new(client, "card", (wide, high))
        doc.place(media("card.png"), doc.track(), 0, SEC)
        shots = {}
        for name in ("no-filter", "posterize", "solarize", "threshold"):
            doc.video(filters=[] if name == "no-filter" else [custom(name)])
            shot = doc.shot()
            shutil.copyfile(shot.path, folder / f"{name}.png")
            shots[name] = shot.hash
        check("F1", len(set(shots.values())) == 4, f"{len(set(shots.values()))} pictures of 4 in {folder}")
        doc.close()


def base_looks(client, _):
    """C1's project, and one with a filter file that no clip names, its clips in Sepia."""
    doc = Doc.pair(client, f"base-{Doc.made}", ["noise-a.png", "noise-b.png"])
    plain = Look(doc)
    doc.video(filters=filters(("sepia", 1)))
    doc.call("save_project")
    doc.close()
    (doc.path / "filters").mkdir()
    shutil.copyfile(ROOT / "app/Resources/Filters/posterize.fjfilter",
                    doc.path / "filters/posterize.fjfilter")
    client.call("open_project", path=str(doc.path))
    held_file = Look(doc)
    doc.close()
    return {"no filter": plain, "a filter file unused, Sepia": held_file}


def base_row(binary):
    with scoring("B1"):
        other, sha, reason = hide.base_app()
        if reason:
            raise RuntimeError(f"no base app: {reason}")
        now = hide.instance(binary, "tree", base_looks, FULL)
        then = hide.instance(other, "base", base_looks, FULL)
        for what, look in now.items():
            same = look.same_as(then[what])
            check("B1", all(same.values()), f"{what}: the bytes of {sha[:8]}'s app {same}")


def timing(binary, smoke):
    width, height = (640, 360) if smoke else (3840, 2160)
    seconds = 1 if smoke else 5
    ffmpeg("-f", "lavfi", "-i", f"testsrc2=s={width}x{height}:r=30:d=8", "-c:v", "libx264", "-preset",
           "ultrafast", "-pix_fmt", "yuv420p", media("clock.mp4"))
    four = [custom("posterize", amount=0.5), custom("solarize", amount=0.5),
            custom("threshold", amount=0.5), custom("posterize", amount=0.5, steps=8)]
    crop, none = {"l": width // 20, "t": height // 20, "r": width // 30, "b": height // 30}, {
        "l": 0, "t": 0, "r": 0, "b": 0}
    cases = [("a plain clip", "still", [], none), ("one filter", "still", four[:1], none),
             ("four filters", "still", four, none), ("four, a fixed crop", "still", four, crop),
             ("four, a crop whose size moves", "moving", four, crop)]
    figures = {}

    def body(client, _):
        docs = {}
        for name in ("still", "moving"):
            doc = docs[name] = Doc.new(client, f"timing-{name}", (width, height))
            doc.place(media("clock.mp4"), doc.track(), 0, 8 * SEC)
        doc.video(crop=crop)
        doc.call("add_action", clip=doc.clips[0], at=0, duration=8 * SEC)
        action = doc.project()["clips"][0]["actions"][-1]["id"]
        doc.call("set_action_end", clip=doc.clips[0], action=action, patch={"video": {
            "crop": {side: value * 4 for side, value in crop.items()}}})
        for turn in range(1 if smoke else 3):
            for what, name, used, cropped in cases:
                doc = docs[name]
                doc.video(filters=used, crop=cropped)
                doc.shot()
                answer = doc.play(seconds)
                figures.setdefault(what, []).append(answer["compose_ms"]["mean"])
                print(f"  round {turn + 1} {what}: {answer['compose_ms']}, "
                      f"{answer['composed_ratio']} composed", flush=True)
        for doc in docs.values():
            doc.close()

    hide.instance(binary, "timing", body, FULL)
    plain = sum(figures[cases[0][0]]) / len(figures[cases[0][0]])
    for what, *_ in cases:
        mean = sum(figures[what]) / len(figures[what])
        line = {"a plain clip": "", "one filter": "; the line is 2 ms"}.get(what, "; the line is 8 ms")
        print(f"  RECORD{' UNMEASURED (--smoke)' if smoke else ''} whole-frame time, {width} × {height}, "
              f"{what}: {mean:.2f} ms ({min(figures[what])} to {max(figures[what])}), "
              f"{mean - plain:+.2f} over a plain clip{line}", flush=True)
    return 0


# ---- running ----------------------------------------------------------------------

def app_rows(binary, frames):
    def first(client, _):
        for names, rows in ((PLAIN, plain_rows), (DRAWN, drawn_rows), (["H1", "H2"], canvas_rows),
                            (["Q1", "Q2"], lambda c: block_rows(c, False)), (["S1", "S2"], move_rows),
                            (["S3"], close_row), (["S4", "S5"], save_row), (["S6"], derived_row),
                            (["F1"], lambda c: card_row(c, frames))):
            if need(*names):
                with scoring(*names):
                    rows(client)

    def second(client, _):
        if need("S5"):
            reopen_row(client)
        if need("Q1"):
            with scoring("Q1"):
                block_rows(client, True)

    for names, tag, body, arguments in (
            ([*PLAIN, *DRAWN, "H1", "H2", "Q1", "Q2", *KEEPS, "F1"], "app", first, FULL),
            (["Q1", "S5"], "half", second, HALF),
            (WAITS, "waits", lambda c, _: wait_rows(c), [*FULL, "-RCDevFilterCompileHold", str(HOLD)]),
            (["R1"], "retry", lambda c, _: retry_row(c), [*FULL, "-RCDevFilterCompileFault", "2"]),
            (["X1"], "fault", lambda c, _: fault_row(c), [*FULL, "-RCDevFilterFault", "YES"])):
        if need(*names):
            with scoring(*names):
                hide.instance(binary, tag, body, arguments)
    if need("B1"):
        base_row(binary)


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
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--frames", type=Path)
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--app")
    args = parser.parse_args()
    selected, folder = set(ROWS) - {"B1", "F1"}, "run"
    if args.mutant:
        selected, folder = set(MUTANTS[args.mutant][0]), args.mutant
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        if selected - set(ROWS):
            print(f"unknown rows: {sorted(selected - set(ROWS))}")
            return 2
    if args.base:
        selected |= {"B1", "L1"}
        folder = "run-base"
    if args.frames and not args.mutant:
        selected.add("F1")
    elif "F1" in selected:
        args.frames = BASE / "card"
    if args.timing:
        selected, folder = set(), "timing"
    # The helpers taken from `hide_first_proof.py` read its module's own globals.
    hide.BASE, hide.WORK, hide.selected = BASE, BASE / folder, selected
    if hide.WORK.exists():
        tree_copy.remove_tree(str(hide.WORK))
    (hide.WORK / "home").mkdir(parents=True)
    for name in ("media", "frames", "exports"):
        (hide.WORK / name).mkdir()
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
        return timing(binary, args.smoke)
    make_media()
    app_rows(binary, args.frames)
    failed = sorted(n for n, runs in hide.results.items() if not all(ok for ok, _ in runs))
    lost = sorted(selected - set(hide.results))
    print(f"\n{len(hide.results) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {failed}" if failed else "") + (f"; never scored {lost}" if lost else ""))
    if args.mutant:
        kept = [n for n in MUTANTS[args.mutant][0] if n not in failed or n in broken]
        print(f"MUTANT {args.mutant} " + (f"SURVIVED {', '.join(kept)}" if kept else
                                          f"CAUGHT by {', '.join(failed)}"))
        tree_copy.remove_tree(str(hide.WORK / "tree"))
        return 1 if kept else 0
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
