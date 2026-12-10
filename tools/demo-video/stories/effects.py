"""Effects (road map "feature-videos", batch 2): three of the Picture sub-tab's effects on two
clips: a spotlight on a leopard that holds as the clip plays, Obscure pixelating a motel's sign,
and a reflection under the same photo once it is scaled down. A short video.

Shadow and Filters are left out. A drop shadow reads only on a clip smaller than the canvas over
a lighter backdrop, which the Picture in picture video already sets up and shows; the Blur
filter's Amount is shown by the Backgrounds video. A short has room for three.

The media is the owner's stock clip `S1-leopard-rocks.mov` (a snow leopard walking along rocks,
iPhone HLG, portrait 1080 x 1920, video only, no person; its row is in footage/CREDITS.md) and
`motel-sign.jpg` (Steven Lewis on Unsplash, 1545 x 1024, a motel's sign on a pole against the
sky, no person; already in footage/ with its row, copied for the Nests video). `setup` places
the leopard's first LEOPARD_SECONDS on the first track at 0, named "Leopard", and the photo after
it until MOTEL_END, named "Motel". `add_clip` follows Fit new clips to canvas, on by default, so
the leopard sits at 56.25 % with black down both sides; the option never scales a clip up (site
`text-and-shapes/image-clips`), so the smaller photo stays at 100 %, centred, with a black border
(canvas x 187-1732, y 28-1052). The project is a new one's own SDR 1920 x 1080: Frame Job converts the HLG clip, and the
video never mentions HDR. Every edit on the leopard is made on its first frame (frame 0, a
keyframe; the hdr video's rig found an SDR project draws the open-GOP file's leading pictures
black in `render_frame`), and it plays only after them.

The camera follows the leopard, so a region on the picture stays on it: measured on the source
frames, its body spans x 150-740, y 540-790 at 0 s and x 172-732, y 640-880 at 3 s, in the
clip's own pixels. An ellipse 800 x 420 centred 260 px above the picture's centre (x 540, y 700)
holds it. The sign spans x 380-1228, y 362-760 of the photo, which at 100 % is canvas x 568-1416,
y 390-788; the drag goes a little outside it.

The beats follow the editor's own paths:
- A click on a clip selects it (`TimelineContentView`), and the Clip tab opens on Picture.
  Sections open and close by a click on their header (`InspectorSection`, whose collapsed state
  is a default shared by every clip, so a section opened on the leopard is open on the photo).
- Spotlight is `VideoPane.spotlightSection` (closed by default): "Spotlight a region" (an
  `OptionCheckboxControl`) puts a 480 x 270 rectangle at the centre, dimming the rest 60 %
  ("Spotlight"); Shape is a pop-up ("Spotlight Shape"); Center Y, Width and Height are typed
  fields with no slider ("Spotlight Center", "Spotlight Size"), in the clip's own pixels from
  the centre of its picture, so the region stays on that part of the picture as it plays.
- Space plays and stops (`handleEditorCharacter`).
- Obscure is `VideoPane.obscureSection` (closed by default): Place on Canvas is
  `EditorViewController.placeObscureRegion`, arming `CanvasRegionView` ("Drag a rectangle to
  obscure · Esc to cancel"); the drag lands one region, Pixelate at 100 %, as one undo step,
  "Obscure Region", and the section gains Region 1's rows.
- Transform's Scale slider (`VideoPane+Transform.swift`, "Scale") scales about the clip's
  centre: at 50 % the photo spans canvas y 284-796, and the reflection's default 50 % of its
  height reaches y 1052, clear of the caption bar. Reflection is `VideoPane.reflectionSection`
  (closed by default): "Mirror the layer below itself" turns on the defaults, 35 % opacity, 50 %
  of the clip's height, no gap, falling off to nothing ("Reflection"); its Opacity slider is
  "Reflection Opacity". The mirror carries the clip's pixelated region too (trial fg1).

The layout is FV-47's pins at 1600 x 900 pt: the inspector 304 pt wide, the timeline 200 pt, the
small track height. With Transform closed, every section header of the Picture sub-tab fits in
the pane, so each header a beat clicks is on screen when it is clicked; Spotlight's nine rows
run past the pane's foot, so the pane scrolls to its header first. Every app beat takes
`"zoom": False`: each result is the canvas.
"""

LEOPARD = "S1-leopard-rocks.mov"
MOTEL = "motel-sign.jpg"
TICKS = 600000
LEOPARD_SECONDS = 8.0
MOTEL_END = 14.0
# Over the canvas's foot, clear of the timeline and the inspector (1080-line units from the cut's
# centre): Backgrounds' bar at the same layout.
CAPTION = {"x": -184, "y": 310, "width": 1300}
SPOT_Y = "-260"   # the leopard's middle, in the clip's own pixels above its picture's centre
SPOT_W = "800"
SPOT_H = "420"
SIGN = ([546, 382], [1440, 802])  # canvas px: a rectangle around the motel's sign, at 100 %
ON_MOTEL = 10.0   # a ruler time on the photo
SMALLER = 50      # Transform's Scale for the photo, in %, from 100
STRONGER = 55     # the reflection's Opacity, in %, from 35: brighter on the black canvas


def setup(client, take):
    """The leopard's first LEOPARD_SECONDS at 0, named Leopard, at Fit; the photo after it to
    MOTEL_END, named Motel, at its own size."""
    project = take["project"]
    call = lambda tool, args: client.call_with(tool, {"project": project, **args})
    track = call("get_project", {})["project"]["tracks"][0]["id"]
    leopard = call("add_clip", {"track": track, "media": take["media"][LEOPARD],
                                "at": 0})["new_clips"][0]
    call("trim_end", {"clip": leopard, "to": int(LEOPARD_SECONDS * TICKS)})
    call("set_clip", {"clips": [leopard], "patch": {"name": "Leopard"}})
    motel = call("add_clip", {"track": track, "media": take["media"][MOTEL],
                              "at": int(LEOPARD_SECONDS * TICKS)})["new_clips"][0]
    call("trim_end", {"clip": motel, "to": int(MOTEL_END * TICKS)})
    call("set_clip", {"clips": [motel], "patch": {"name": "Motel"}})


# The inspector's sections and rows exist only once a clip is selected, so every step on them
# is `late`: `--check` leaves it out.
def section(title, state, settle=0.3, glide=0.4):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "glide": glide, "late": True}


def retype(label, text, chip, settle=0.3):
    """A click into a Spotlight field, ⌘A, the new value, and Return, which commits it."""
    return [
        {"action": "click", "target": {"label": label, "in": "Spotlight"}, "glide": 0.35,
         "settle": 0.1, "late": True},
        {"action": "key", "keys": "cmd+a", "settle": 0.05},
        {"action": "type", "text": text, "rate": 18, "settle": 0.1},
        {"action": "key", "keys": "return", "settle": settle,
         "chip": {"label": "KEY", "text": f"Return  ·  {chip}"}},
    ]


def beats():
    return [
        {
            "name": "Spotlight",
            "zoom": False,
            "caption": CAPTION,
            "say": "A spotlight dims a clip outside one region. Select the clip, open "
                   "Spotlight, and tick Spotlight a region. Choose Ellipse, and set its Center "
                   "Y, Width and Height.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Select the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Leopard", "at": 0.4}, "settle": 0.4},
                {"cue": "open Spotlight", "lead": 0.4},
                section("Transform", False, settle=0.2),
                section("Spotlight", True, settle=0.2),
                {"action": "scroll", "target": {"section": "Spotlight"}, "seconds": 0.5,
                 "settle": 0.2, "late": True},
                {"cue": "tick Spotlight", "lead": 0.3},
                {"action": "click", "target": {"button": "Spotlight a region", "in": "Spotlight"},
                 "settle": 0.4, "late": True},
                {"cue": "Choose Ellipse", "lead": 0.3},
                {"action": "choose", "target": {"label": "Shape", "in": "Spotlight"},
                 "item": "Ellipse", "settle": 0.3, "late": True},
                {"cue": "and set its Center", "lead": 0.3},
                *retype("Center Y", SPOT_Y, "Center Y −260 px"),
                *retype("Width", SPOT_W, "Width 800 px"),
                *retype("Height", SPOT_H, "Height 420 px", settle=0.4),
                # Off the field, beside the lit leopard.
                {"action": "move", "target": {"viewer": [1400, 420]}, "glide": 0.6,
                 "settle": 1.8},
            ],
        },
        {
            "name": "It plays",
            "zoom": False,
            "caption": CAPTION,
            "say": "It stays on that part of the picture as the clip plays.",
            "steps": [
                {"cue": "as the clip plays", "lead": 0.3},
                {"action": "key", "keys": "space", "settle": 0,
                 "chip": {"label": "KEY", "text": "Space  ·  play"}},
                {"action": "wait", "seconds": 3.0},
                {"action": "key", "keys": "space", "settle": 1.0,
                 "chip": {"label": "KEY", "text": "Space  ·  stop"}},
            ],
        },
        {
            "name": "Obscure",
            "zoom": False,
            "caption": CAPTION,
            "say": "To hide a name on a sign, select the photo and open Obscure. Choose Place on "
                   "Canvas, and drag a rectangle over it.",
            "steps": [
                {"cue": "select the photo", "lead": 0.3},
                {"action": "click", "target": {"ruler": ON_MOTEL}, "settle": 0.2},
                {"action": "click", "target": {"clip": "Motel", "at": 0.4}, "settle": 0.4},
                {"cue": "open Obscure", "lead": 0.4},
                section("Spotlight", False, settle=0.2),
                section("Obscure", True, settle=0.3),
                {"cue": "Choose Place", "lead": 0.3},
                {"action": "click", "target": {"button": "Place on Canvas", "in": "Obscure"},
                 "settle": 0.3, "late": True},
                {"cue": "drag a rectangle", "lead": 0.2},
                {"action": "drag", "from": {"viewer": SIGN[0]}, "to": {"viewer": SIGN[1]},
                 "seconds": 1.3, "settle": 2.2},
            ],
        },
        {
            "name": "Reflection",
            "zoom": False,
            "caption": CAPTION,
            # Short sentences, so each caption is one line: "…, so drag Scale down to make
            # room." measured past the bar's wrap width.
            "say": "A reflection hangs below the clip. In Transform, drag Scale down to make "
                   "room. Then, in Reflection, tick Mirror the layer below itself. Raise its "
                   "Opacity.",
            "steps": [
                {"cue": "In Transform", "lead": 0.3},
                section("Obscure", False, settle=0.2),
                section("Transform", True, settle=0.2),
                {"cue": "drag Scale", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Scale", "in": "Transform"},
                 "value": SMALLER, "seconds": 1.0, "settle": 0.3, "late": True},
                {"cue": "Then, in Reflection", "lead": 0.3},
                section("Transform", False, settle=0.2),
                section("Reflection", True, settle=0.2),
                {"cue": "tick Mirror", "lead": 0.3},
                {"action": "click",
                 "target": {"button": "Mirror the layer below itself", "in": "Reflection"},
                 "settle": 0.4, "late": True},
                {"cue": "Raise its", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Opacity", "in": "Reflection"},
                 "value": STRONGER, "seconds": 0.8, "settle": 0.3, "late": True},
                # Off the checkbox, beside the reflection.
                {"action": "move", "target": {"viewer": [1420, 880]}, "glide": 0.6,
                 "settle": 2.2},
            ],
        },
    ]


STORY = {
    "slug": "effects",
    "format": "short",
    "pages": ["effects/spotlight", "effects/obscure", "effects/reflection"],
    "media": [LEOPARD, MOTEL],
    "setup": setup,
    # FV-47's pins: the inspector at its default width, the timeline 200 pt, the small tracks.
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "EFFECTS",
        "title": "Effects",
        "subtitle": "Point at one part, hide another, and mirror a clip.",
    },
    "intro": "Three effects, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's three effects, in Frame Job."},
    "about": {
        "title": "Spotlight, Obscure and Reflection in Frame Job",
        "description": "Three effects from the Clip tab's Picture sub-tab in Frame Job: a "
                       "spotlight that dims a clip outside an ellipse and stays on the same "
                       "part of the picture as it plays, Obscure's Place on Canvas pixelating "
                       "the name on a sign, and a reflection hung below a photo scaled down to "
                       "make room. Footage: a snow leopard, the owner's own; photo: Steven "
                       "Lewis on Unsplash.",
        "tags": ["Frame Job", "video editing", "effects", "spotlight", "obscure", "pixelate",
                 "reflection", "macOS"],
    },
}
