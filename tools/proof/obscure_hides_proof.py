#!/usr/bin/env python3
"""An Obscure region hides what is under it (spec §11 #724, #725, #825, #827).

    python3 tools/proof/obscure_hides_proof.py [--only L2,T1] [--base] [--mutant NAME] [--app PATH]

Drives its own instance on a scratch home and reads `render_frame` PNGs of a 1280 × 720 project.
One measure throughout: `columns(frame, box)`, the number of distinct x in the box where some row
steps by more than 60 levels from one pixel to the next. Stripes, letters and a curved outline
step at many columns; a 64-pixel grid over the same box steps at a handful.
Each hiding row has its CONTROL: the same box, unhidden, steps at many.

**The lens** (#724): a grey picture with 8 px black and white stripes in a 460 × 60 box at its
centre, a 560 × 90 Pixelate region over them, and a 1100 × 400 spotlight, undimmed.
- L1 (CONTROL) Zoom 2 and no region: the strips beside the region's box hold the stripes.
- L2 Zoom 2 and the region: they do not, nor does the box itself.
- L3 the same with a Blur region.
- L4 (CONTROL) Zoom 1: byte-identical to the region with no spotlight at all.
- L5 the region off to one side of the lens: its own box stays hidden where the picture drawn
  there was read from outside it.

**The outline** (#725), each over a blue rectangle, with a region over the whole of it:
- T1 white text, Pixelate. T2 the same, Blur, which SOFTENS the letters' edges and does not hide
  them: the 13-tap blur keeps a faint sharp copy, so large text stays readable, as the docs say.
  T3 the text's hard shadow, moved clear of it.
- T4 an ellipse. T5 a picture of stripes on transparency. T6 a graphic's text.
- T7 (CONTROL) the text outside a region that covers its right half is byte-identical.

**Two regions** (#724 (e)), over the picture's stripes with no spotlight:
- O1 a Pixelate region at 50 % hides them; a second at 100 %, of which only the outer ramp of a
  200 px feather reaches them, leaves them hidden, in either order. O2 the same with two Blur
  regions, read as contrast (the mean step between neighbours): no more is left than under one.

**The backdrop** (#825): Clip ▸ Add Blurred Background of the stripes, the clip in front then
transparent. Read as contrast against the same backdrop with its regions taken off:
- K1 the clip cropped by 400 on its left, its region over the stripes: the backdrop hides them.
- K2 a region an action moves onto the stripes from above them: hidden before, during and after.

**A camera layout** (#827): the stripes as the camera, 80 × 50 of them read where the layout put
that part of the picture (`box`), against the same frame with the regions taken off:
- Y1 `switch_layout {side_by_side, focus: [150, 0]}` at 2 s: hidden before, inside and after the
  ease. Y2 the same as a cut on the first frame, and on a later clip the layout reaches.
- Y3 a region set after that switch with `set_video`: hidden before and after it.
- Y4 the project re-laid on 720 × 1280 with `reframe_clip {follow: layout}`: still hidden.
- Y5 the clip cropped by hand, 400 off its left and 200 off its top, a spotlight at 100 % Dim over
  them: they show, and those beside it are black.
- Y6 a package of format version 47, its numbers from the cropped picture's centre and one crop in
  its clip's base and another at an action's end: opened, both states hide what they did.

- B1 (`--base` only) opaque pictures under both kinds, feathered, overlapping, blurred and with a
  layer Blur filter are byte-identical to an app built from the commit before the change.
- Z1 no `Frame Job: ` line in the instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs
the mutant's rows: CAUGHT (exit 0) when one fails, SURVIVED (exit 1) otherwise. Debug by default
(`RC_PROOF_APP=release` for the record). Needs ffmpeg.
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
import bounded  # noqa: E402
import mcp  # noqa: E402
import png_read  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

BASE = ROOT / "tools/proof/work/obscure-hides"
WORK = BASE / "run"
SEC = 600_000
W, H = 1280, 720
CALL_BOUND = 120
BUILD_BOUND = 1500
STEP = 60
ROWS = ["L1", "L2", "L3", "L4", "L5", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "O1", "O2", "K1",
        "K2", "Y1", "Y2", "Y3", "Y4", "Y5", "Y6", "B1", "Z1"]
SHADER = "app/Resources/Shaders/Compositor.metal"
BACKDROP = "core/src/backdrop_regions.rs"
EFFECTS = "app/Sources/CompositorEffects.swift"
# name: (the rows it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "actions-forgotten": (["K2"], [(
        BACKDROP, "            if action.duration > 0 {\n", "            if action.duration < 0 {\n")]),
    "region-from-the-crop": (["Y1", "Y2", "Y3", "Y4", "Y6"], [(
        EFFECTS, "            region.x -= crop.regionShift.dx\n", "")]),
    "region-from-the-crops-top": (["Y6"], [(
        EFFECTS, "            region.y -= crop.regionShift.dy\n", "")]),
    "spotlight-from-the-crop": (["Y5"], [(
        EFFECTS, "spotX = Float(spotlight.x - crop.regionShift.dx)", "spotX = Float(spotlight.x)")]),
    "spotlight-from-the-crops-top": (["Y5"], [(
        EFFECTS, "spotY = Float(spotlight.y - crop.regionShift.dy)", "spotY = Float(spotlight.y)")]),
    "not-converted": (["Y6"], [(
        "core/src/format.rs", "    if version < 48 {\n", "    if version < 2 {\n")]),
    "lens-ignored": (["L2", "L3"], [(
        SHADER, "        if (any(shownPx != localPx)) {\n", "        if (false) {\n")]),
    "lens-only": (["L5"], [(
        SHADER, "            m = max(m, regionMask(shownPx - centre, halfSize, slot.shape, "
                "slot.feather));\n",
        "            m = regionMask(shownPx - centre, halfSize, slot.shape, slot.feather);\n")]),
    "cover-shared": (["O1"], [
        (SHADER, "                plan.pixelCover = m;\n",
         "                plan.pixelCover = m;\n            }\n"
         "            if (b + 1.0 > plan.block) {\n                plan.block = b + 1.0;\n"
         "                plan.pixelCover = blockHidden / b;\n"),
        (SHADER, "            } else {\n                blurOthers += hidden * hidden;\n            }\n",
         "            } else if (r > plan.blurRadius) {\n                plan.blurRadius = r;\n"
         "                plan.blurCover = blurHidden / r;\n            }\n")]),
    "outline-kept": (["T1", "T4", "T5", "T6"], [(
        SHADER, "    alpha = covered;\n", "")]),
    "shadow-kept": (["T3"], [(
        SHADER, "    alpha = covered;\n}\n", "    alpha = covered;\n}\n"
                "static inline void hideColour(thread float3 &rgb, LayerSample hidden,\n"
                "                              float cover) { rgb = mix(rgb, hidden.rgb, cover); }\n"),
        (SHADER, "                hideUnder(rgb, alpha, layerSample(source, samp, snapped, u, cursor),\n"
                 "                          hide.pixelCover);\n",
         "                if (u.shadowMask > 0.5) {\n"
         "                    hideColour(rgb, layerSample(source, samp, snapped, u, cursor),\n"
         "                               hide.pixelCover);\n"
         "                } else {\n"
         "                    hideUnder(rgb, alpha, layerSample(source, samp, snapped, u, cursor),\n"
         "                              hide.pixelCover);\n"
         "                }\n")]),
}

results = {}
selected = set(ROWS) - {"B1"}


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


# ---- pictures ---------------------------------------------------------------------

def ffmpeg(*arguments):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, arguments)], check=True)


def make_pictures(folder):
    folder.mkdir(parents=True, exist_ok=True)
    inside = "between(X,410,869)*between(Y,330,389)"
    stripe = "255*mod(floor(X/8),2)"
    ffmpeg("-f", "lavfi", "-i", f"color=gray:s={W}x{H},format=rgb24,"
           f"geq=r='if({inside},{stripe},120)':g='if({inside},{stripe},120)'"
           f":b='if({inside},{stripe},120)'", "-frames:v", 1, folder / "secret.png")
    ffmpeg("-f", "lavfi", "-i", f"color=white:s={W}x{H},format=rgba,"
           f"geq=r=255:g=255:b=255:a='{inside}*{stripe}'", "-frames:v", 1, folder / "clear.png")
    ffmpeg("-f", "lavfi", "-i", f"testsrc2=s={W}x{H}", "-frames:v", 1, folder / "card.png")


class Frame:
    def __init__(self, path):
        self.hash = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        self.width, _, self.data = png_read.rgba8(str(path))

    def row(self, y, x0, x1):
        start = (y * self.width + x0) * 4
        return self.data[start:start + (x1 - x0) * 4]

    def columns(self, box):
        x0, y0, x1, y1 = box
        found = set()
        for y in range(y0, y1, 2):
            row = self.row(y, x0, x1)
            for x in range(x1 - x0 - 1):
                if x in found:
                    continue
                at = x * 4
                if (abs(row[at] - row[at + 4]) > STEP or abs(row[at + 1] - row[at + 5]) > STEP
                        or abs(row[at + 2] - row[at + 6]) > STEP):
                    found.add(x)
        return len(found)

    def contrast(self, box):
        """The mean red step from one pixel to the next along the box's middle row."""
        x0, y0, x1, y1 = box
        row = self.row((y0 + y1) // 2, x0, x1)[::4]
        return sum(abs(a - b) for a, b in zip(row, row[1:])) / (len(row) - 1)

    def same(self, other, box):
        x0, y0, x1, y1 = box
        return all(self.row(y, x0, x1) == other.row(y, x0, x1) for y in range(y0, y1))


def around(cx, cy, width, height):
    return (round(cx - width / 2), round(cy - height / 2), round(cx + width / 2),
            round(cy + height / 2))


# ---- the app ----------------------------------------------------------------------

class Doc:
    def __init__(self, client, name):
        self.client, self.path = client, WORK / f"{name}.framejob"
        client.call("new_project", path=str(self.path))
        self.call("set_canvas", width=W, height=H, fps=[30, 1])
        self.count = 0

    def call(self, tool, **arguments):
        return self.client.call_with(tool, {"project": str(self.path), **arguments})

    def track(self):
        """A new track in front."""
        before = {t["id"] for t in self.call("get_project")["project"]["tracks"]}
        self.call("add_track")
        after = [t["id"] for t in self.call("get_project")["project"]["tracks"]]
        return next(t for t in after if t not in before)

    def clip(self, tool, **arguments):
        return self.call(tool, track=self.track(), at=0, **arguments)["new_clips"][0]

    def picture(self, path):
        return self.clip("add_clip", media=self.call("import_media", path=str(path))["media"])

    def video(self, clip, **patch):
        self.call("set_video", clips=[clip], patch=patch)

    def frame(self, t=SEC):
        self.count += 1
        out = WORK / "frames" / f"{self.path.stem}-{self.count}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        self.call("render_frame", t=t, path=str(out))
        return Frame(out)

    def close(self):
        self.call("close_project", discard=True)


def region(width, height, kind="pixelate", x=0, y=0, feather=0, amount=1, shape="rect"):
    return {"shape": shape, "x": x, "y": y, "width": width, "height": height,
            "feather": feather, "kind": kind, "amount": amount}


# ---- the rows ---------------------------------------------------------------------

def lens(client):
    doc = Doc(client, "lens")
    clip = doc.picture(WORK / "media" / "secret.png")
    light = {"shape": "rect", "x": 0, "y": 0, "width": 1100, "height": 400, "feather": 0,
             "dim": 0, "zoom": 2}
    sides = [(300, 335, 356, 385), (924, 335, 980, 385)]
    box = around(W / 2, H / 2, 560, 90)
    doc.video(clip, spotlight=light)
    bare = doc.frame()
    seen = [bare.columns(s) for s in sides]
    check("L1", min(seen) >= 3, f"beside the box, unhidden: {seen} columns")
    for name, kind in (("L2", "pixelate"), ("L3", "blur")):
        doc.video(clip, obscure=[region(560, 90, kind)])
        frame = doc.frame()
        seen, middle = [frame.columns(s) for s in sides], frame.columns(box)
        check(name, max(seen) <= 1 and middle <= 12,
              f"{kind}: {seen} columns beside the box, {middle} in it "
              f"({bare.columns(box)} unhidden)")
    doc.video(clip, spotlight={**light, "zoom": 1}, obscure=[region(560, 90)])
    lit = doc.frame()
    doc.video(clip, spotlight=None)
    check("L4", lit.hash == doc.frame().hash, "Zoom 1 is the region with no spotlight")
    # A region whose own box shows picture read from nearer the lens's centre, outside it.
    doc.video(clip, spotlight=light, obscure=[])
    off = around(W / 2 + 200, H / 2, 160, 90)
    shown = doc.frame().columns(off)
    doc.video(clip, obscure=[region(160, 90, x=200)])
    hidden = doc.frame().columns(off)
    check("L5", shown >= 6 and hidden <= 4, f"its own box: {shown} columns, {hidden} hidden")
    # Two regions of one kind. The stripes are read inside the weaker one, where the stronger's
    # ramp is faint.
    doc.video(clip, spotlight=None, obscure=[])
    inner = around(W / 2, H / 2, 300, 50)
    bare = doc.frame()
    for name, kind in (("O1", "pixelate"), ("O2", "blur")):
        weak = region(600, 120, kind, amount=0.5)
        strong = region(300, 120, kind, x=340, feather=200)
        doc.video(clip, obscure=[weak])
        one = doc.frame()
        for order in ([weak, strong], [strong, weak]):
            doc.video(clip, obscure=order)
            two = doc.frame()
            left = [f.contrast(inner) for f in (bare, one, two)]
            columns = [f.columns(inner) for f in (bare, one, two)]
            hidden = columns[1] <= 14 and columns[2] <= 14 if kind == "pixelate" else True
            check(name, columns[0] >= 30 and hidden and left[1] < left[0] * 0.9
                  and left[2] <= left[1] * 1.02,
                  f"{kind}: {columns} columns, contrast {[round(v, 2) for v in left]} "
                  "with none, one and two regions")
    doc.close()


def outline(client):
    doc = Doc(client, "outline")
    blue = doc.clip("add_shape_clip", duration=4 * SEC, shape={
        "kind": "rectangle", "width": W, "height": H, "fill": [0.06, 0.25, 0.75, 1]})
    assert blue

    def hides(name, clip, box, kind="pixelate", limit=14, floor=30, what=""):
        """The region over `box`'s whole layer, against the frame without it."""
        bare = doc.frame()
        doc.video(clip, obscure=[region(1200, 600, kind)])
        frame = doc.frame()
        shown, hidden = bare.columns(box), frame.columns(box)
        check(name, shown >= floor and hidden <= limit and frame.hash != bare.hash,
              f"{what}: {shown} columns, {hidden} hidden")
        doc.video(clip, obscure=[])

    middle = around(W / 2, H / 2, 700, 120)
    text = doc.clip("add_text_clip", duration=4 * SEC, text={
        "content": "PASSWORD-1234", "size": 72, "color": [1, 1, 1, 1]})
    hides("T1", text, middle, what="text, Pixelate")
    hides("T2", text, middle, kind="blur", what="text, Blur (softened)")
    half = [region(600, 600, x=300)]
    bare = doc.frame()
    doc.video(text, obscure=half)
    check("T7", doc.frame().same(bare, (0, 0, W // 2 - 1, H)), "left of the region, byte-equal")
    doc.video(text, obscure=[], shadow={
        "color": [0, 0, 0, 1], "opacity": 1, "blur": 0, "angle": 90, "distance": 180})
    frame = doc.frame()
    places = [around(W / 2, cy, 700, 120) for cy in (H / 2 - 180, H / 2 + 180)]
    where = max(places, key=frame.columns)
    hides("T3", text, where, what="the text's shadow")
    doc.call("delete", clips=[text])

    oval = doc.clip("add_shape_clip", duration=4 * SEC, shape={
        "kind": "ellipse", "width": 500, "height": 400, "fill": [1, 1, 1, 1]})
    hides("T4", oval, around(W / 2, H / 2, 560, 440), floor=60, what="an ellipse")
    doc.call("delete", clips=[oval])

    picture = doc.picture(WORK / "media" / "clear.png")
    hides("T5", picture, middle, what="stripes on transparency")
    doc.call("delete", clips=[picture])

    doc.call("write_graphic", name="secret", source=GRAPHIC)
    doc.call("set_playhead", t=0)
    drawn = doc.call("insert_graphic", name="secret", **{"from": "project"})["new_clips"][0]
    hides("T6", drawn, middle, what="a graphic's text")
    doc.close()


GRAPHIC = """export function render(frame, props, ctx) {
  return svg(ctx, `<text x="${ctx.width / 2}" y="${ctx.height / 2 + 26}" `
    + `font-family="Bebas Neue" font-size="96" text-anchor="middle" fill="#fff">`
    + `PASSWORD-1234</text>`);
}
"""


def backdrop(client):
    doc = Doc(client, "backdrop")
    inner = around(W / 2, H / 2, 420, 40)

    def left(name, clip, times, what):
        """The stripes' contrast in the backdrop of `clip`, with its regions and without."""
        copy = doc.call("add_blurred_background", clip=clip)["new_clips"][0]
        doc.video(clip, opacity=0)
        hidden = [doc.frame(t).contrast(inner) for t in times]
        doc.video(copy, obscure=[])
        shown = doc.frame().contrast(inner)
        check(name, shown > 10 and max(hidden) < shown / 5,
              f"{what}: contrast {[round(v, 2) for v in hidden]}, {shown:.2f} unhidden")
        doc.call("delete", clips=[clip, copy])

    media = doc.call("import_media", path=str(WORK / "media" / "secret.png"))["media"]
    clip = doc.clip("add_clip", media=media)
    doc.video(clip, crop={"l": 400, "t": 0, "r": 0, "b": 0}, obscure=[region(560, 90)])
    left("K1", clip, (SEC,), "cropped")
    clip = doc.clip("add_clip", media=media)
    doc.video(clip, obscure=[region(560, 90, y=-250)])
    action = doc.call("add_action", clip=clip, at=2 * SEC, duration=SEC)["new_actions"][0]
    doc.call("set_action_end", clip=clip, action=action,
             patch={"video": {"obscure": [region(560, 90)]}})
    left("K2", clip, (SEC, 5 * SEC // 2, 7 * SEC // 2), "moved by an action")
    doc.close()


def layouts(client):
    spot = (100, 0, 80, 50)  # on the picture, from its centre, in its pixels
    patch = [region(100, 90, x=100)]

    class Laid(Doc):
        """A card on one track and the stripes, in as many clips as asked, on the one in front."""

        def __init__(self, name, clips=1):
            super().__init__(client, name)
            self.picture(WORK / "media" / "card.png")
            media = self.call("import_media", path=str(WORK / "media" / "secret.png"))["media"]
            track, self.clips = self.track(), []
            for i in range(clips):
                at = i * 4 * SEC
                clip = self.call("add_clip", track=track, media=media, at=at)["new_clips"][0]
                self.call("trim_end", clip=clip, to=at + 4 * SEC)
                self.clips.append(clip)

        def lay(self, at):
            self.call("switch_layout", camera=self.clips[0], layout="side_by_side", at=at,
                      focus=[150, 0])

        def box(self, clip, t, spot=spot):
            """`spot` on the canvas at `t`: before the clip's one action, halfway through it (where
            ease_in_out is at a half) or after it."""
            project = self.call("get_project")["project"]
            found = next(c for c in project["clips"] if c["id"] == clip)
            at, base = t - found["start"], found["video"]
            x, y, scale = base["x"], base["y"], base["scale"]
            for action in found.get("actions", []):
                k = min(max((at - action["start"]) / action["duration"], 0), 1)
                assert k in (0, 0.5, 1), k
                end = action["end"]["video"]
                x, y, scale = (a + k * (end[key] - a)
                               for a, key in ((x, "x"), (y, "y"), (scale, "scale")))
            canvas = project["canvas"]
            return around(canvas["width"] / 2 + x + scale * spot[0],
                          canvas["height"] / 2 + y + scale * spot[1],
                          scale * spot[2], scale * spot[3])

        def read(self, name, times, what):
            """Each (clip, t): hidden with the regions, stripes there once they are taken off."""
            boxes = [self.box(clip, t) for clip, t in times]
            hidden = [self.frame(t).columns(box) for (_, t), box in zip(times, boxes)]
            project = self.call("get_project")["project"]
            for clip in self.clips:
                self.video(clip, obscure=[])
                found = next(c for c in project["clips"] if c["id"] == clip)
                for action in found.get("actions", []):
                    self.call("set_action_end", clip=clip, action=action["id"],
                              patch={"video": {"obscure": []}})
            bare = [self.frame(t).columns(box) for (_, t), box in zip(times, boxes)]
            check(name, min(bare) >= 8 and max(hidden) <= 3,
                  f"{what}: {hidden} columns, {bare} unhidden")

    doc = Laid("switch")
    camera = doc.clips[0]
    doc.video(camera, obscure=patch)
    doc.lay(2 * SEC)
    times = [(camera, t) for t in (SEC, 9 * SEC // 4, 7 * SEC // 2)]
    doc.read("Y1", times, "before, halfway into and after the switch")
    doc.close()

    doc = Laid("cut", clips=2)
    for clip in doc.clips:
        doc.video(clip, obscure=patch)
    doc.lay(0)
    doc.read("Y2", [(doc.clips[0], SEC), (doc.clips[1], 5 * SEC)], "a cut, and the clip after it")
    doc.close()

    doc = Laid("later")
    camera = doc.clips[0]
    doc.lay(2 * SEC)
    doc.video(camera, obscure=patch)
    doc.read("Y3", [(camera, SEC), (camera, 7 * SEC // 2)], "a region set after the switch")
    doc.close()

    doc = Laid("tall")
    camera = doc.clips[0]
    doc.video(camera, obscure=patch)
    doc.lay(2 * SEC)
    doc.call("set_canvas", width=H, height=W, rescale_clips=False)
    doc.call("reframe_clip", clip=camera, follow="layout", from_width=W, from_height=H)
    doc.read("Y4", [(camera, 7 * SEC // 2)], "laid again on a tall canvas")
    doc.close()

    doc = Laid("lit")
    camera = doc.clips[0]
    doc.video(camera, crop={"l": 400, "t": 200, "r": 0, "b": 0})
    t = SEC
    inside, beside = doc.box(camera, t), doc.box(camera, t, (200, 0, 60, 50))
    doc.video(camera, spotlight={"x": 100, "y": 0, "width": 100, "height": 90, "feather": 0,
                                 "dim": 1})
    frame = doc.frame(t)
    lit, dark = frame.columns(inside), frame.columns(beside)
    check("Y5", lit >= 8 and dark == 0, f"a spotlight: {lit} columns in it, {dark} beside it")
    doc.close()

    doc = Laid("older")
    camera, path = doc.clips[0], doc.path / "project.json"
    doc.video(camera, crop={"l": 400, "t": 200, "r": 0, "b": 0})
    action = doc.call("add_action", clip=camera, at=2 * SEC, duration=SEC)["new_actions"][0]
    doc.call("set_action_end", clip=camera, action=action,
             patch={"video": {"x": 0, "y": 0, "scale": 1, "crop": {"l": 0, "t": 0, "r": 300, "b": 120}}})
    doc.call("save_project")
    doc.close()
    saved = json.loads(path.read_text())
    saved["version"] = 47
    clip = next(c for c in saved["clips"] if c["id"] == camera)
    # (200, 100) and (−150, −60) are the two crops' shifts.
    clip["video"]["obscure"] = [region(100, 90, x=100 - 200, y=-100)]
    clip["actions"][0]["end"]["video"]["obscure"] = [region(100, 90, x=100 + 150, y=60)]
    path.write_text(json.dumps(saved))
    client.call("open_project", path=str(doc.path))
    doc.read("Y6", [(camera, SEC), (camera, 7 * SEC // 2)], "a project of version 47")
    doc.close()


def opaque(client):
    """The hash of each opaque picture B1 compares."""
    doc = Doc(client, "opaque")
    clip = doc.picture(WORK / "media" / "card.png")
    lists = [
        [region(480, 270)], [region(480, 270, "blur")],
        [region(480, 270, feather=60, amount=0.6), region(300, 300, "blur", x=150, feather=40)],
        [region(500, 300, "blur", shape="ellipse", feather=80),
         region(400, 200, x=-100, shape="ellipse", feather=20)],
    ]
    hashes = []
    for filters in ([], [{"kind": "blur", "amount": 0.3}], [{"kind": "sharpen", "amount": 1}]):
        for regions in lists:
            doc.video(clip, filters=filters, obscure=regions, scale=0.8,
                      shadow={"color": [0, 0, 0, 1], "opacity": 0.8, "blur": 20, "distance": 30})
            hashes.append(doc.frame().hash)
    doc.close()
    return hashes


def instance(binary, tag, body):
    log = WORK / f"instance-{tag}.log"
    launched = mcp.launch(str(binary), [], log_path=str(log), timeout=CALL_BOUND,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(WORK / "home")}))
    try:
        if launched.client is None:
            raise RuntimeError(f"the {tag} app did not listen")
        return body(launched.client)
    finally:
        launched.stop()
        lines = [x.strip() for x in open(log, errors="replace") if "Frame Job: " in x]
        check("Z1", not lines, f"{tag}: grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")


def app_rows(binary):
    def body(client):
        for names, rows in ((("L1", "L2", "L3", "L4", "L5", "O1", "O2"), lens),
                            (("T1", "T2", "T3", "T4", "T5", "T6", "T7"), outline),
                            (("K1", "K2"), backdrop),
                            (("Y1", "Y2", "Y3", "Y4", "Y5", "Y6"), layouts)):
            if not selected & set(names):
                continue
            try:
                rows(client)
            except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
                for name in names:
                    if name not in results:
                        check(name, False, f"{type(error).__name__}: {error}")
        return opaque(client) if "B1" in selected else None
    now = instance(binary, "app", body)
    if "B1" in selected:
        sha, rule = tree_copy.default_base()
        made, sha, reason = tree_copy.make_base_copy(str(WORK / "base"), sha)
        app = None
        if not reason:
            app, reason = tree_copy.build_app(Path(made), BUILD_BOUND)
        if reason:
            check("B1", False, f"no base app: {reason}")
            return
        then = instance(proof_app.executable(app), "base", opaque)
        same = sum(a == b for a, b in zip(now, then))
        check("B1", now == then, f"{same}/{len(now)} opaque frames byte-equal to {sha[:8]} ({rule})")
        tree_copy.remove_tree(made)


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK / "tree"))
    if made is None:
        return None, reason
    for path, anchor, replacement in MUTANTS[name][1]:
        target = Path(made) / path
        linked = Path(made) / "core"
        if path.startswith("core/") and linked.is_symlink():
            linked.unlink()  # the link, for a copy of the crate that this mutant may edit
            shutil.copytree(ROOT / "core", linked, ignore=shutil.ignore_patterns("target"))
        if not target.resolve().is_relative_to(Path(made).resolve()):
            return None, f"{path} is the tree's own file, linked into the copy"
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
    if args.base:
        selected.add("B1")
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    (WORK / "home").mkdir(parents=True)
    make_pictures(WORK / "media")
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
