"""Animate with actions (road map "feature-videos", batch 1, retake 1): an action on a photo, its
end set on the canvas by scaling, moving and turning it, its curve changed from Linear to In Out in
the action lane, an entrance and an exit on a shape from the motion presets, Zoom to Region, and
motion blur. A long video.

The media is `red-tram-16x9.jpg` (Gabriel Garcia Marengo on Unsplash, `red-tram.jpg` in Doctored's
photos folder cut to 2048 x 1152; its row is in footage/CREDITS.md): a red tram in a street, one
subject to point at and zoom to. It is cut to 16:9 in the file, not with Crop, so its box is the
canvas and its corner handles sit on the canvas's corners; Fit new clips to canvas lands it at
0.9375, filling the canvas. `setup` places it at 0 for 9 s, names it "Tram", makes the canvas's
background the brand's ink, so what the shrunk photo leaves clear is dark, and puts a brass arrow
named "Arrow" at 2.8-5.2 s on a second track, its tip where the tram will be once the first move
is made. No action and no preset exists when the take starts.

The beats follow the editor's own paths:
- Clip ▸ Add Action (⌥⌘K) is `addActionAtPlayheadCommand`: 1 s at the playhead, Linear, empty and
  selected. A click on its band (`EditorViewController.selectAction(_:on:)`) parks the playhead at
  its end and selects it.
- With an action selected a canvas drag writes its END (`CanvasEditTarget`, spec §11 CI-13): the
  corner handle `CanvasScaleSession` (the opposite corner pinned), a drag inside the box
  `CanvasMoveSession`, the round grip `CanvasRotateSession`; undo names Scale, Move and Rotate. At
  the action's end the box on screen IS that end, so it lands where the pointer lets go.
- The Clip tab's action lane shows the selected action's detail row
  (`ActionLaneView.buildDetailControls`): its Curve pop-up is `actionlane.curve` (spec §11 FV-39),
  titled by `Curve.laneName` (Linear, In, Out, In Out, Smooth). `choose` picks In Out through the
  house pop-up's own `itemPicked(_:)` (FV-6 (a)): the click is drawn, no menu shows, and the write
  is `setAction(curve:)`, undo "Action Curve". The band's drawn curve changes with it.
- Clip ▸ Motion ▸ In and Out are `EditorViewController.setMotionIn/setMotionOut` ("Set Motion"),
  0.5 s each, on any clip with a picture: here the shape. A Slide names its direction of travel, so
  Slide Left arrives from the right edge and Slide Right leaves past it.
- Z is `EditorViewController.zoomToRegion`: `CanvasRegionView` takes a dragged rectangle, and
  `add_zoom_action` adds a 1 s Ease In Out action at the playhead, selected ("Zoom to Region"). It
  changes scale and position, never the angle, so the close-up keeps the photo's tilt.
- Esc (`deselectActionCommand`) leaves the action, so Transform's Motion Blur lands on the clip and
  covers every move: inside an action it would ramp.
- Space plays and stops (`handleEditorCharacter`, or the canvas's key-up while it has the focus).

A shape's handles resize its box, which no action animates (the site's "Edit on the canvas"), so
scale, move and rotate are shown on the photo and the arrow gets the presets. The first play is
Linear and the one after the Curve change is In Out, so the two plays show the difference.
Retake 1 made room for the curve beat by dropping batch 1's third explainer ("Motion presets": a
preset tied to the clip's ends, moving with a trimmed edge; the entrance and exit beat still
shows the presets).

The layout: 1600 x 900 pt recorded; the timeline asks for 245 pt (the editor gave it about 206 pt in
batch 1 and 237 pt in retake 1: the pane sizes are not the same from take to take), so the arrow's
row and the photo's both show at the Medium track height, whose bands carry their numbers. Every app
beat takes `"zoom": False` (the Film in 3D pilot's lesson). The chips sit over the canvas's top
right, which the shrunk photo leaves clear. Every sentence is short enough for one caption line at
the canvas's foot: take 1's two-line captions reached past it. The caption sits high enough to stay
inside the canvas at either layout. The Motion blur beat clears the selection before it parks
mid-zoom, because the trial's park showed the selected box's edges across the blurred picture; Play
it stops before the arrow's 2.8 s.

The take's arithmetic (the trial of 2026-12-08): the drags leave action 1's end at scale 0.563,
x −257, y −26, rotation −5.6°, and the rectangle gives the zoom scale 1.82. The history is Add
Action, Scale, Move, Rotate, Action Curve, Set Motion, Set Motion, Zoom to Region, Motion Blur.
"""

import shutil
import subprocess
from pathlib import Path

PHOTO = "red-tram-16x9.jpg"
SOURCE = "red-tram.jpg"
INK = [0.063, 0.098, 0.082, 1]    # #101915, the brand's ink
BRASS = [0.949, 0.757, 0.306, 1]  # #F2C14E
TICKS = 600000
# One line inside the canvas's foot, under the shrunk photo. 145, not batch 1's 185: retake 1's
# first take had a 237 pt timeline (batch 1: 206 pt), and the bar at 185 crossed the canvas's foot.
CAPTION = {"x": -184, "y": 145, "width": 1150}
CHIP = {"x": 1000, "y": 200}                     # over the canvas's top right, clear of the photo

# Canvas pixels. The corner drag takes the photo to 60 % about its top-left corner, the move puts
# its center at PRINT, and the grip (about 48 px above its top edge) goes to 6° anticlockwise.
CORNER = [1152, 648]
PRINT = [706, 514]
GRIP = [667, 144]
ZOOM = ([470, 451], [910, 699])   # around the tram on the tilted print


def make_photo(path):
    """The photo cut to 16:9 (its foot, with the photographer's address, comes off), and its row
    in footage/CREDITS.md."""
    path = Path(path)
    source = Path("~/devel/doctored-videos/photos").expanduser() / SOURCE
    work = path.with_suffix(".tmp.jpg")
    subprocess.run(["sips", "-c", "1152", "2048", "--cropOffset", "60", "0", "-s", "format", "jpeg",
                    "-s", "formatOptions", "95", str(source), "--out", str(work)],
                   check=True, capture_output=True)
    shutil.move(work, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Gabriel Garcia Marengo | https://unsplash.com/photos/a9nu_KeLdm8"
                    ", under the Unsplash License (2048 x 1367, cropped to 2048 x 1152 from 60 px "
                    "down, from Doctored's photos folder, for the Animate with actions video) |\n")


def setup(client, take):
    """The photo at 0 for 9 s filling the canvas, named Tram, over the brand's ink; a brass arrow
    at 2.8-5.2 s on a second track, named Arrow."""
    project = take["project"]

    def call(tool, **arguments):
        return client.call_with(tool, {"project": project, **arguments})

    call("set_canvas", background=INK)
    track = call("get_project")["project"]["tracks"][0]["id"]
    photo = call("add_clip", track=track, media=take["media"][PHOTO], at=0)["new_clips"][0]
    call("trim_end", clip=photo, to=9 * TICKS)
    call("set_clip", clips=[photo], patch={"name": "Tram"})
    front = call("add_track", name="Track 2")["new_tracks"][0]
    arrow = call("add_shape_clip", track=front, at=int(2.8 * TICKS), duration=int(2.4 * TICKS),
                 shape={"kind": "arrow", "width": 940, "height": 160, "from": [0.99, 0.5],
                        "to": [0.01, 0.5], "arrow_end": True,
                        "stroke": {"width": 26, "color": BRASS}})["new_clips"][0]
    call("set_video", clips=[arrow], patch={"x": 295, "y": 35})
    call("set_clip", clips=[arrow], patch={"name": "Arrow"})


def key(keys, text, settle=0.3):
    """A bare key, chipped: it has no keycap of its own."""
    return {"action": "key", "keys": keys, "settle": settle, "chip": {"label": "KEY", "text": text}}


def play(seconds, settle=1.0):
    return [key("space", "Space  ·  play", settle=0),
            {"action": "wait", "seconds": seconds},
            key("space", "Space  ·  stop", settle=settle)]


# The photo's handles and the canvas's points are on screen only once it is selected at the
# action's end, and a band only once the action exists, so those steps are `late`.
def drag(start, end, seconds, settle=0.5):
    return {"action": "drag", "from": start, "to": {"viewer": end}, "seconds": seconds,
            "settle": settle, "late": True}


def handle(which):
    return {"handle": {"clip": "Tram", "which": which}}


def beats():
    return [
        {
            "name": "Add an action",
            "zoom": False,  # the pilot's lesson: auto zoom chases the timeline and loses the picture
            "caption": CAPTION,
            "say": "Select the photo and move the playhead. Choose Clip, Add Action. The band is one "
                   "second of the clip.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.2},
                {"cue": "Select the photo", "lead": 0.2},
                {"action": "click", "target": {"clip": "Tram", "at": 0.3}, "settle": 0.3},
                {"cue": "move the playhead", "lead": 0.3},
                {"action": "click", "target": {"ruler": 1}, "settle": 0.3},
                {"cue": "Choose Clip", "lead": 0.2},
                {"action": "menu", "path": ["Clip", "Add Action"], "settle": 1.0},
            ],
        },
        {
            "name": "Its end",
            "zoom": False,
            "caption": CAPTION,
            "say": "Click the band, and the playhead goes to its end. That end is what you set now.",
            "steps": [
                {"cue": "Click the band", "lead": 0.3},
                {"action": "click", "target": {"action": {"clip": "Tram", "number": 1}},
                 "settle": 1.0, "late": True,
                 "chip": {"label": "ACTION LANE", "text": "Editing 1"}},
            ],
        },
        {
            "name": "On the canvas",
            "zoom": False,
            "caption": CAPTION,
            "say": "Drag a corner to scale the photo. Drag inside it to move it. Then drag the round "
                   "grip above it to turn it.",
            "steps": [
                {"cue": "Drag a corner", "lead": 0.5},
                drag(handle("bottom-right"), CORNER, 1.1),
                {"cue": "Drag inside", "lead": 0.4},
                drag(handle("center"), PRINT, 0.9),
                {"cue": "drag the round", "lead": 0.4},
                drag(handle("rotation"), GRIP, 1.0, settle=1.6),
            ],
        },
        {
            "name": "Play it",
            "zoom": False,
            "caption": CAPTION,
            "say": "Play it. Over one second, the photo shrinks, slides and turns.",
            "steps": [
                {"action": "click", "target": {"ruler": 0.5}, "settle": 0.1},
                {"cue": "Over one second", "lead": 0.6},
                *play(1.7, settle=1.4),  # stops before the arrow arrives at 2.8 s
            ],
        },
        {
            "name": "Its curve",
            "zoom": False,
            "caption": CAPTION,
            "say": "Click the band again, and set its Curve to In Out. Now the move is slow at both "
                   "ends.",
            "steps": [
                {"cue": "Click the band", "lead": 0.3},
                {"action": "click", "target": {"action": {"clip": "Tram", "number": 1}},
                 "settle": 0.4, "late": True},
                {"cue": "set its Curve", "lead": 0.3},
                {"action": "choose", "target": {"id": "actionlane.curve"}, "item": "In Out",
                 "settle": 0.8, "late": True,
                 "chip": {"label": "ACTION LANE", "text": "Curve  ·  In Out"}},
                {"action": "click", "target": {"ruler": 0.5}, "settle": 0.1},
                {"cue": "Now the move", "lead": 0.5},
                *play(1.7, settle=1.4),  # the same span as Play it, so the two compare
            ],
        },
        {
            "name": "An entrance and an exit",
            "zoom": False,
            "caption": CAPTION,
            "say": "For an entrance, select the arrow. Choose Clip, Motion, In, Slide Left. For an "
                   "exit, Out, Slide Right.",
            "steps": [
                {"action": "click", "target": {"ruler": 4}, "settle": 0.3},
                {"cue": "select the arrow", "lead": 0.3},
                {"action": "click", "target": {"clip": "Arrow", "at": 0.5}, "settle": 0.3},
                {"cue": "Choose Clip", "lead": 0.1},
                {"action": "menu", "path": ["Clip", "Motion", "In", "Slide Left"], "settle": 0.6},
                {"cue": "For an exit", "lead": -0.6},
                {"action": "menu", "path": ["Clip", "Motion", "Out", "Slide Right"], "settle": 0.9},
                {"action": "click", "target": {"ruler": 2.5}, "settle": 0.1},
                *play(2.9, settle=0.5),
            ],
        },
        {
            "name": "Zoom to Region",
            "zoom": False,
            "caption": CAPTION,
            "say": "To zoom in, select the photo and press Z. Draw a rectangle around the tram. That "
                   "adds an action for you.",
            "steps": [
                {"action": "click", "target": {"ruler": 5.6}, "settle": 0.1},
                {"cue": "select the photo", "lead": 0.3},
                {"action": "click", "target": {"clip": "Tram", "at": 0.9}, "settle": 0.2},
                {"cue": "press Z", "lead": 0.1},
                key("z", "Z  ·  Zoom to Region"),
                {"cue": "Draw a rectangle", "lead": 0.4},
                drag({"viewer": ZOOM[0]}, ZOOM[1], 1.2, settle=0.6),
                {"cue": "That adds", "lead": -0.6},
                *play(1.7, settle=1.2),
            ],
        },
        {
            "name": "Motion blur",
            "zoom": False,
            "caption": CAPTION,
            "say": "In Transform, raise Motion Blur. A fast move streaks along its path.",
            "steps": [
                key("esc", "Esc  ·  leave the action", settle=0.2),
                {"cue": "raise Motion Blur", "lead": 0.4},
                {"action": "slide", "target": {"slider": "Motion Blur", "in": "Transform"},
                 "value": 100, "seconds": 0.9, "settle": 0.3, "late": True},
                # Nothing selected, so the zoomed box's outline does not cross the picture.
                {"action": "click", "target": {"timeline": {"time": 7.8, "track": 1}},
                 "settle": 0.1},
                {"cue": "A fast move", "lead": 0.3},
                {"action": "click", "target": {"ruler": 6.1}, "settle": 2.2},
            ],
        },
        {
            "name": "From the start",
            "zoom": False,
            "caption": CAPTION,
            "say": "Here's all of it, from the start.",
            "steps": [
                {"action": "click", "target": {"ruler": 0.1}, "settle": 0.2},
                key("space", "Space  ·  play", settle=0),
                {"action": "wait", "seconds": 7.0},
                {"action": "key", "keys": "space", "settle": 1.3},
            ],
        },
    ]


STORY = {
    "slug": "animate-with-actions",
    "format": "long",
    "pages": ["motion/actions", "motion/add-an-action", "motion/edit-an-action",
              "motion/entrances-and-exits", "motion/zoom-to-region", "motion/motion-blur"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "245"],
    "content": [1600, 900],
    "captions": True,
    "chip_at": CHIP,
    "title": {
        "kicker": "MOTION",
        "title": "Animate with actions",
        "subtitle": "Say where a clip ends up, and let it move there.",
    },
    "intro": "Here's animating with actions, in Frame Job.",
    "explain": [
        {
            "name": "A span of time",
            "say": "An action is a span of time on a clip. Over it, the clip moves from how it was, "
                   "to the end you set.",
            "tail": 1.3,
            "overlays": [{
                "name": "fj-actions",
                "props": {"scene": "span", "title": "AN ACTION",
                          "footer": "CLIP  ▸  ADD ACTION  ·  ⌥⌘K"},
                "mark_words": ["span of time", "clip moves", "the end"],
            }],
        },
        {
            "name": "The end is held",
            "say": "When it's over, the clip stays there, until another action moves it on.",
            "tail": 1.6,
            "overlays": [{
                "name": "fj-actions",
                "props": {"scene": "held", "title": "THE END IS HELD",
                          "footer": "ACTIONS RUN IN TIME ORDER"},
                "mark_words": ["it's over", "stays there", "another action", "moves it on"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's animating with actions, in Frame Job."},
    "about": {
        "title": "Animate with actions in Frame Job",
        "description": "Animate a clip with actions: Clip ▸ Add Action, the numbered band, setting "
                       "the action's end on the canvas by scaling, moving and turning a photo, its "
                       "Curve set to In Out in the action lane, an entrance and an exit for a shape "
                       "from Clip ▸ Motion, Zoom to Region with Z, "
                       "and Motion Blur in Transform. Photo: Gabriel Garcia Marengo on Unsplash.",
        "tags": ["Frame Job", "video editing", "animation", "motion", "keyframes", "zoom",
                 "motion blur", "macOS"],
    },
}
