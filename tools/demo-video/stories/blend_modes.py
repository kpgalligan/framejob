"""Blend modes (road map "feature-videos", batch 1): two layers and what a blend mode does. A light
leak made in Frame Job, a rectangle filled with a radial gradient from orange to black, covers a
photo while its blend is Normal; Screen drops the black out and lights the photo, Overlay gives
contrast instead, and Opacity holds it back. A short video.

The media is `terracotta-cafe.jpg` (Bino Storyteller on Unsplash, from Doctored's photos folder;
its row is in footage/CREDITS.md): an overhead shot of terracotta tiles, a wooden stool with a
camera, a cup of tea and a phone, and a reader's arm at the right, 4896 x 3264, so it fills the
16:9 canvas at scale 0.3922. `setup` places it on the first track at 0, trims it to 10 s, scales
it to fill and names it "Photo"; then, on a new front track, a rectangle 2880 x 1620 px with no
stroke and no fill (so it draws nothing yet), 10 s long, placed so its centre sits at canvas
(480, 270) and its box covers the whole frame, named "Light leak". The take makes the leak:
the gradient, its kind and its colours, the blend and the opacity.

The beats follow the editor's own paths:
- A click on the clip's bar selects it; a shape clip opens the Clip tab on its Shape sub-tab
  (`ClipPane.makeSections`).
- Gradient is `ShapePane.gradientSection` (closed by default, header "off"): its "Gradient"
  checkbox (`inspectorCheckRow`, undo "Gradient") starts a Linear ramp, black at 0 % to white at
  100 %, at 0°. Kind is a pop-up (`inspectorPopupRow`, undo "Gradient Kind"); a Radial ramp runs
  out from the box's centre, 0 % there, 100 % at the middle of each side, so with the box placed
  as above the orange is in the frame's upper left and the ramp's end colour carries on past the
  frame's lower right. Each "Stop N" row's first control is its swatch (`OptionSwatchControl`):
  `pick` sets it with the Colors panel never shown (spec §11 FV-35), undo "Gradient Stop".
- Blend is the Transform section's `OptionPopupControl` (`VideoPane+Transform.swift`, undo "Blend
  Mode"), and Opacity the row above it, a slider from 0 to 100 % (undo "Opacity"). Transform is
  open by default on the Picture sub-tab (`{"inspector": "Clip/Picture"}`).
- What the modes do is the site's table (`canvas/blend-modes`): Screen lightens, the inverse of
  Multiply, so a screened black adds nothing and the orange reads as a glow; Overlay multiplies
  where what's underneath is dark and screens where it's light.

The look was chosen on `render_frame` trials: of five leak colours, `#ffb347` reads as a golden light
in Screen. Overlay is the contrast mode because Multiply, with an orange-to-black leak, turns most
of the frame black. In the Screen beat the pointer rests on the Blend pop-up while it reads Normal
and the line says so (take 1 said it with the Shape sub-tab still showing).

The layout is the pilots', 1600 x 900 pt recorded, the timeline asked for 200 pt and the small
track height. Every app beat takes `"zoom": False`: each result is the whole canvas.
"""

import shutil
from pathlib import Path

PHOTO = "terracotta-cafe.jpg"
TICKS = 600000
FILL = 1920 / 4896  # the photo's width onto the canvas's; its height then covers 1080
LEAK_W, LEAK_H = 2880, 1620  # the leak's box: centred at canvas (480, 270), it covers the frame
LEAK_X, LEAK_Y = 480 - 960, 270 - 540  # its centre's offset from the canvas's centre, px
ORANGE, BLACK = "#ffb347", "#000000"  # chosen on render_frame trials: a golden glow in Screen
OPACITY = 60
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler
CHIP_RIGHT = {"x": 1090, "y": 190}  # over the canvas's top right, clear of the glow at its left


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Bino Storyteller | https://unsplash.com/photos/lZlfHGqx44Q, "
                    "under the Unsplash License (4896 x 3264, copied from Doctored's photos "
                    "folder for the Blend modes video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 10 s, filling the canvas, named Photo; on a new
    front track, an empty rectangle covering the frame for 10 s, named Light leak."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 10 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": round(FILL, 4)}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Photo"}})
    front = client.call_with("add_track", {"project": project, "name": "Track 2"})["new_tracks"][0]
    leak = client.call_with("add_shape_clip", {
        "project": project, "track": front, "at": 0, "duration": 10 * TICKS,
        "shape": {"kind": "rectangle", "width": LEAK_W, "height": LEAK_H, "stroke": None,
                  "fill": None}})["new_clips"][0]
    client.call_with("set_video", {"project": project, "clips": [leak],
                                   "patch": {"x": LEAK_X, "y": LEAK_Y, "scale": 1}})
    client.call_with("set_clip", {"project": project, "clips": [leak],
                                  "patch": {"name": "Light leak"}})


# The inspector's rows exist only once the leak is selected, so every step on them is `late`:
# `--check` leaves it out.
def section(title, state, settle=0.3):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "late": True}


def choose(label, where, item, settle=0.5):
    return {"action": "choose", "target": {"label": label, "in": where}, "item": item,
            "settle": settle, "late": True}


def pick(label, where, color, settle=0.5):
    return {"action": "pick", "target": {"label": label, "in": where}, "color": color,
            "settle": settle, "late": True}


def blend(mode, settle=2.0):
    """Transform's Blend set to a mode, chipped over the canvas's top right: the pop-up is small
    at 1080p, and the chip names what the canvas now shows."""
    step = choose("Blend", "Transform", mode, settle=settle)
    step["chip"] = {"label": "TRANSFORM", "text": f"Blend  ·  {mode}", **CHIP_RIGHT}
    return step


def beats():
    return [
        {
            "name": "A light leak",
            "zoom": False,
            "caption": CAPTION,
            "say": "Above the photo is an empty rectangle that covers the frame. Select it, open "
                   "Gradient, and tick it. Choose Radial, then make it orange to black.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Select it", "lead": 0.2},
                {"action": "click", "target": {"clip": "Light leak", "at": 0.5}, "settle": 0.3},
                {"cue": "open Gradient", "lead": 0.2},
                section("Gradient", True, settle=0.2),
                {"cue": "tick it", "lead": 0.1},
                {"action": "click", "target": {"label": "Gradient", "in": "Gradient"},
                 "settle": 0.6, "late": True},
                {"cue": "Choose Radial", "lead": 0.2},
                choose("Kind", "Gradient", "Radial", settle=0.4),
                {"cue": "then make it", "lead": 0.2},
                pick("Stop 1", "Gradient", ORANGE, settle=0.3),
                pick("Stop 2", "Gradient", BLACK, settle=2.0),
            ],
        },
        {
            "name": "Screen",
            "zoom": False,
            "caption": CAPTION,
            "say": "In Picture, its Blend is Normal, so it hides the photo. Choose Screen. The "
                   "black drops out, and the orange glows.",
            "steps": [
                {"cue": "In Picture", "lead": 0.2},
                {"action": "click", "target": {"inspector": "Clip/Picture"}, "settle": 0.3,
                 "late": True},
                # The pointer rests on the pop-up, which reads Normal, while the line says so.
                {"action": "move", "target": {"label": "Blend", "in": "Transform"}, "settle": 0.2,
                 "late": True},
                {"cue": "Choose Screen", "lead": 0.2},
                blend("Screen", settle=2.0),
            ],
        },
        {
            "name": "Overlay",
            "zoom": False,
            "caption": CAPTION,
            "say": "Overlay is for contrast. It multiplies where the photo is dark, and screens "
                   "where it's light.",
            "steps": [
                {"cue": "Overlay is", "lead": 0.1},
                blend("Overlay", settle=2.0),
            ],
        },
        {
            "name": "Opacity",
            "zoom": False,
            "caption": CAPTION,
            "say": "Lower Opacity to hold it back.",
            "steps": [
                {"cue": "Lower Opacity", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Opacity", "in": "Transform"},
                 "value": OPACITY, "seconds": 1.0, "settle": 2.2, "late": True,
                 "chip": {"label": "TRANSFORM", "text": f"Opacity  ·  {OPACITY} %", **CHIP_RIGHT}},
            ],
        },
    ]


STORY = {
    "slug": "blend-modes",
    "format": "short",
    "pages": ["canvas/blend-modes", "text-and-shapes/gradients", "canvas/picture-tab"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "CANVAS",
        "title": "Blend modes",
        "subtitle": "How a layer combines with the picture under it.",
    },
    "intro": "Blend modes, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's blend modes, in Frame Job."},
    "about": {
        "title": "Blend modes in Frame Job",
        "description": "Blend modes in Frame Job: a light leak made from a rectangle with a radial "
                       "gradient, orange to black, over a photo; Normal covers the photo, Screen "
                       "drops the black out so the orange glows, Overlay gives contrast, and "
                       "Opacity holds it back. Photo: Bino Storyteller on Unsplash.",
        "tags": ["Frame Job", "video editing", "blend modes", "light leak", "gradient",
                 "compositing", "macOS"],
    },
}
