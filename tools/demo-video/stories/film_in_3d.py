"""Film in 3D (road map "feature-videos" FV2, the Film in 3D pilot): a photo filmed on a card by
a camera aimed at it, with depth of field, the stage light, bloom, aiming on the canvas and a
camera move over time with motion blur. A long video.

The media is `chicago-sunset.jpg` (Kevin Young on Unsplash, from Doctored's photos folder; its
row is in footage/CREDITS.md): a city under a bright sunset sky, so the depth of field reads in
the buildings and the bloom in the sky. `setup` places it on the first track at 0, trims it to
12 s, fills the canvas with it (scale 0.8 of its 2400 x 1600 pixels, as Fill Canvas sets it),
names the clip "Skyline", and puts a dark plate on a new back-most track (`add_background`,
Clip ▸ Add Background), so the tracks behind the card show as the brand's ink. Film in 3D is
NOT on when the take starts: the first beat turns it on.

The beats follow the editor's own paths:
- Clip ▸ Film in 3D is `EditorViewController.toggleFilmIn3D` (one `set_video {stage: {}}`,
  undo name "Film in 3D"); at the default camera the clip draws exactly as flat (spec §11 ST-4).
- The 3D Camera and 3D Look sections are `VideoPane+StageCamera.swift` and
  `VideoPane+StageLook.swift`, each collapsed by default; their rows write the selected action's
  end, else the clip (the inspector's one rule), so the camera, the f-number and the look are
  set on the clip before any action exists.
- Clip ▸ Aim 3D Camera is `EditorViewController.aimStageCamera` (`StageAimView`): a drag aims
  the camera at the region, an ⌥-click puts the focus on the point, each one
  `add_camera_action` at the playhead, 1 s long on the Smooth curve ("Aim 3D Camera", "Set 3D
  Focus"), and the new action is selected.
- Clip ▸ Add Action (⌥⌘K) is `addActionAtPlayheadCommand` (1 s, selected); a click on its band
  on the timeline parks the playhead at its end and selects it
  (`EditorViewController.selectAction(_:on:)`), so the preview shows the end the rows set.
- Esc (`deselectActionCommand`) leaves the action, so Transform's Motion Blur lands on the clip:
  inside an action it would write the action's end.
- Space plays and stops (`handleEditorCharacter`).

The layout: the recorded content is 1600 x 900 pt and the timeline asks for 200 pt (a launch
argument, the person's own layout; the editor gives it 168 at this height). B2 first closes
Transform, so the 3D Camera section's rows down to f-number sit in the inspector without a
scroll. (Transform is closed by a click, not pinned closed by a launch argument: the argument
domain outranks the click's write, so a pinned section shut itself again whenever the pane was
rebuilt, which the trial of 2026-12-07 showed after the playhead entered an action.) B4 closes
3D Camera before opening 3D Look, and B7 closes 3D Look before opening 3D Camera again, for the
same reason: a target scrolled wholly out of view cannot be named, so a scroll back up would not
resolve.

Every app beat takes `"zoom": False`. Take 1 let auto zoom chase the inspector's sliders and the
ruler's clicks, and its stills showed the inspector or the timeline while the picture changed off
screen (the swing, the glow, the motion blur); take 2 kept it only on the three canvas beats, and
it zoomed onto the unnarrated ruler click and hid the aim mode's hint above the canvas. At 1600 x
900 pt the whole window is drawn at 1.2x in the cut, the canvas about 1316 x 740 px.

Camera values were chosen on render_frame trials (2026-12-07): tilt 15, turn -30, framing 150
reads as a card with the plate around it; f/1.4 blurs the near city clearly; the light's sheen
is invisible at its defaults on this bright picture and shows at strength 400%, around 150°
(take 1's 300% at 135° hardly read); brightness 150% with bloom 80% glows past the card's edge. The ⌥-click point and the aim's
rectangle are canvas pixels on the towers as that camera films them.
"""

import shutil
from pathlib import Path

PHOTO = "chicago-sunset.jpg"
INK = [0.063, 0.098, 0.082, 1]  # #101915, the brand's ink
TICKS = 600000
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler
TOWERS = [1197, 527]                              # canvas px: the two tall towers
AIM = ([930, 420], [1410, 710])                   # canvas px: a rectangle around them


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Kevin Young | https://unsplash.com/photos/-icmOdYWXuQ, under "
                    "the Unsplash License (picsum's 2400 x 1600 resize of the 5000 x 3333 "
                    "original, copied from Doctored's photos folder for the Film in 3D video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 12 s, filling the canvas, named Skyline; a dark
    plate on a new back-most track behind it."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 12 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": 0.8}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Skyline"}})
    client.call_with("add_background", {"project": project, "color": INK})


# The inspector's sections and rows exist only once the clip is selected (and the 3D sections
# once it is filmed), so every step on them is `late`: `--check` leaves it out.
def slide(label, section, value, seconds=1.2, settle=0.5):
    return {"action": "slide", "target": {"slider": label, "in": section}, "value": value,
            "seconds": seconds, "settle": settle, "late": True}


def section(title, state, settle=0.4):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "late": True}


def play(seconds, settle=1.0):
    """Space, a wait while it plays, Space again; each key chipped (a bare key has no keycap)."""
    return [
        {"action": "key", "keys": "space", "settle": 0,
         "chip": {"label": "KEY", "text": "Space  ·  play"}},
        {"action": "wait", "seconds": seconds},
        {"action": "key", "keys": "space", "settle": settle,
         "chip": {"label": "KEY", "text": "Space  ·  stop"}},
    ]


def beats():
    return [
        {
            "name": "Film in 3D",
            "zoom": False,  # the result is the picture; a zoom on the timeline loses it
            "caption": CAPTION,
            "say": "Select the clip and choose Clip, Film in 3D. The camera starts straight on, "
                   "so nothing changes yet.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Select the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Skyline", "at": 0.3}, "settle": 0.4},
                {"cue": "choose Clip", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Film in 3D"], "settle": 1.0},
            ],
        },
        {
            "name": "Tilt and turn",
            "zoom": False,  # the result is the picture; a zoom on the inspector loses it
            "caption": CAPTION,
            "say": "Open 3D Camera. Drag Tilt to look down, and Turn to move around the card. "
                   "Raise Framing to see all of it.",
            "steps": [
                section("Transform", False, settle=0.2),
                {"cue": "Open 3D Camera", "lead": 0.3},
                section("3D Camera", True, settle=0.3),
                {"cue": "Drag Tilt", "lead": 0.3},
                slide("Tilt", "3D Camera", 15, seconds=0.9, settle=0.2),
                {"cue": "Turn to move", "lead": 0.3},
                slide("Turn", "3D Camera", -30, seconds=1.0, settle=0.2),
                {"cue": "Raise Framing", "lead": 0.3},
                slide("Framing", "3D Camera", 150, seconds=0.9, settle=1.2),
            ],
        },
        {
            "name": "Depth of field",
            "zoom": False,  # the result is the picture; a zoom on the inspector loses it
            "caption": CAPTION,
            "say": "Lower the f-number: the card blurs away from the focus.",
            "steps": [
                {"cue": "Lower the f-number", "lead": 0.3},
                slide("f-number", "3D Camera", 1.4, seconds=1.2, settle=1.5),
            ],
        },
        {
            "name": "Light and bloom",
            "zoom": False,  # the result is the picture; a zoom on the inspector loses it
            "caption": CAPTION,
            "say": "In 3D Look, raise Light Strength and drag Light Around. The sheen slides "
                   "over the glass. Raise Brightness and Bloom, and the sky glows.",
            "steps": [
                section("3D Camera", False, settle=0.2),
                {"cue": "In 3D Look", "lead": 0.3},
                section("3D Look", True, settle=0.3),
                {"cue": "raise Light Strength", "lead": 0.3},
                slide("Light Strength", "3D Look", 400, seconds=0.8, settle=0.2),
                {"cue": "drag Light Around", "lead": 0.3},
                slide("Light Around", "3D Look", 150, seconds=1.8, settle=0.3),
                {"cue": "Raise Brightness", "lead": 0.3},
                slide("Brightness", "3D Look", 150, seconds=0.8, settle=0.2),
                {"cue": "and Bloom", "lead": 0.3},
                slide("Bloom", "3D Look", 80, seconds=0.8, settle=1.5),
            ],
        },
        {
            "name": "Rack focus",
            "zoom": False,  # the result is the picture; a zoom on the timeline loses it
            "caption": CAPTION,
            "say": "Choose Clip, Aim 3D Camera, and Option-click the towers. The focus pulls to "
                   "them.",
            "steps": [
                {"action": "click", "target": {"ruler": 1}, "settle": 0.3},
                {"cue": "Choose Clip, Aim", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Aim 3D Camera"], "settle": 0.5},
                {"cue": "Option-click", "lead": 0.2},
                {"action": "click", "target": {"viewer": TOWERS}, "modifiers": ["opt"],
                 "settle": 0.4, "chip": {"label": "CLICK", "text": "⌥-click  ·  set the focus"}},
                {"cue": "The focus pulls", "lead": 0.2},
                *play(1.4, settle=1.0),
            ],
        },
        {
            "name": "Aim on the canvas",
            "zoom": False,  # the result is the picture; a zoom on the timeline loses it
            "caption": CAPTION,
            "say": "Choose it again and drag a rectangle over them. The camera glides in to "
                   "frame them.",
            "steps": [
                {"action": "click", "target": {"ruler": 2.6}, "settle": 0.3},
                {"cue": "Choose it again", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Aim 3D Camera"], "settle": 0.4},
                {"cue": "drag a rectangle", "lead": 0.2},
                {"action": "drag", "from": {"viewer": AIM[0]}, "to": {"viewer": AIM[1]},
                 "seconds": 1.2, "settle": 0.4},
                {"cue": "The camera glides", "lead": 0.2},
                *play(1.4, settle=1.5),
            ],
        },
        {
            "name": "A move over time",
            "zoom": False,  # the result is the picture; a zoom on the inspector loses it
            "caption": CAPTION,
            "say": "Choose Clip, Add Action and click it. Set Turn and Framing, and the camera "
                   "swings out.",
            "steps": [
                {"action": "click", "target": {"ruler": 4.2}, "settle": 0.3},
                {"cue": "Choose Clip, Add Action", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Add Action"], "settle": 0.3},
                {"cue": "click it", "lead": 0.3},
                {"action": "click", "target": {"action": {"clip": "Skyline", "number": 3}},
                 "settle": 0.2, "late": True},
                section("3D Look", False, settle=0.2),
                section("3D Camera", True, settle=0.2),
                {"cue": "Set Turn", "lead": 0.3},
                slide("Turn", "3D Camera", 25, seconds=0.9, settle=0.2),
                {"cue": "and Framing", "lead": 0.3},
                slide("Framing", "3D Camera", 150, seconds=0.9, settle=1.5),
            ],
        },
        {
            "name": "Motion blur",
            "zoom": False,  # the result is the picture; a zoom on the inspector loses it
            "caption": CAPTION,
            "say": "Raise Motion Blur in Transform. The move blurs like a film camera's shutter.",
            "steps": [
                {"action": "key", "keys": "esc", "settle": 0.2,
                 "chip": {"label": "KEY", "text": "Esc  ·  leave the action"}},
                {"cue": "Raise Motion Blur", "lead": 0.6},
                section("Transform", True, settle=0.2),
                slide("Motion Blur", "Transform", 50, seconds=0.9, settle=0.3),
                {"cue": "blurs like", "lead": 0.4},
                {"action": "click", "target": {"ruler": 3.8}, "settle": 0.2},
                *play(2.0, settle=0.3),
                {"action": "click", "target": {"ruler": 4.6}, "settle": 1.8},
            ],
        },
    ]


STORY = {
    "slug": "film-in-3d",
    "format": "long",
    "pages": ["canvas/film-in-3d"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "CANVAS",
        "title": "Film in 3D",
        "subtitle": "Put a clip on a card and film it with a camera you aim.",
    },
    "intro": "Here's Film in 3D, in Frame Job.",
    "explain": [
        {
            "name": "The card",
            "say": "Film in 3D puts a clip on a card, filmed by a camera. Around the card, the "
                   "tracks behind show through.",
            "tail": 1.4,
            "overlays": [{
                "name": "fj-stage",
                "props": {"scene": "card", "title": "FILM IN 3D",
                          "footer": "CLIP  ▸  FILM IN 3D"},
                "mark_words": ["on a card", "Around the card", "tracks behind"],
            }],
        },
        {
            "name": "The camera",
            "say": "Aim the camera at a point on the card. Tilt and turn it around, and frame "
                   "closer.",
            "tail": 1.4,
            "overlays": [{
                "name": "fj-stage",
                "props": {"scene": "camera", "title": "THE 3D CAMERA",
                          "footer": "PICTURE  ▸  3D CAMERA"},
                "mark_words": ["Aim the camera", "Tilt and turn", "frame closer"],
            }],
        },
        {
            "name": "The focus",
            "say": "It focuses on one point, and the card blurs away from it. A lower f-number "
                   "blurs it more.",
            "tail": 1.4,
            "overlays": [{
                "name": "fj-stage",
                "props": {"scene": "focus", "title": "DEPTH OF FIELD",
                          "footer": "FOCUS  ·  F-NUMBER"},
                "mark_words": ["focuses on one point", "blurs away", "lower f-number"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's Film in 3D, in Frame Job."},
    "about": {
        "title": "Film in 3D in Frame Job",
        "description": "Put a clip on a card and film it in 3D: Clip ▸ Film in 3D, tilting and "
                       "turning the camera in the 3D Camera section, depth of field and the "
                       "f-number, the light's sheen and bloom in 3D Look, Clip ▸ Aim 3D Camera "
                       "for a rack focus and a framed close-up, and a camera move on the action "
                       "lane with motion blur. Photo: Kevin Young on Unsplash.",
        "tags": ["Frame Job", "video editing", "3D", "camera", "depth of field", "bloom",
                 "motion blur", "macOS"],
    },
}
