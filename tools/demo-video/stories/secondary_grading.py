"""Change one colour (road map "feature-videos", batch 2): a secondary grade. An adjustment clip
over a photo, a Hue grade that reaches the whole picture, a qualifier aimed at one colour with
Pick from Canvas that narrows it to that colour, Show Selection to see what it picks, a range
widened on its strip and Blur to clean it, the result with the rest of the picture left alone,
and Show Ungraded to compare. A long video.

The media is `blue-van.jpg` (Kyle Szegedi on Unsplash, from Doctored's photos folder; its row is
in footage/CREDITS.md): a pale blue camper van parked in front of dark green foliage, a grey road
with yellow leaves, 2000 x 1125. The van's blue (hue about 195-210°, saturation 0.35 to 1, the
rear panel faded and pale) is the one strong colour; the foliage is green, the road and the roof
grey. No person is in it; the windows reflect only branches. `setup` places it on the first track
at 0 (where Frame Job fits it, at 0.96, which fills the canvas), trims it to 10 s and names the
clip "Van". Nothing is graded when the take starts.

The beats follow the editor's own paths:
- Insert ▸ Adjustment Clip is `EditorViewController.insertAdjustmentClip`: with the van selected
  and no range it covers the van's span; the van's track has no room, so a new front track named
  "Adjustment" holds it; one undo step, "Add Adjustment Clip"; the new clip is selected and the
  inspector shows Clip ▸ Color, whose sections for an adjustment clip are Adjustment, Qualifier,
  Light, Color, Wheels, Curves and Look.
- The Color section's Hue row (`VideoPane+Color.swift`, −180 to 180°, undo "Hue") turns every
  colour the grade reaches: with no qualifier, the whole picture behind the clip.
- Pick from Canvas is the Qualifier section's command button (`pickQualifier`): it arms
  `QualifierPickView` over the preview, and a click samples the picture behind the adjustment
  clip at the playhead and centres the ranges on it (`ColorQualifier.picked`): Hue turns on 30°
  wide with 15° soft, Saturation 0.3 wide with 0.1 soft; one undo step, "Qualifier". The click
  lands on the van's pale rear panel (saturation about 0.40), so the range misses the van's
  deeper blue and the grade lands in patches.
- Show Selection is the section's `OptionCheckboxControl` (`toggleShowSelection`): window state,
  no undo step, the preview drawn grey (white graded in full, black untouched) with a Selection
  tag. A drag on a range's strip (`RangeStripControl`, id `qualifier.<range>.strip`) from its
  right knob (the range's High) to the strip's end widens it to 1; one undo step, "Saturation".
  Blur (undo "Qualifier Blur") softens the selection, so the speckles in the dark road and
  foliage fade.
- ⌃⌘U is View ▸ Show Ungraded (`toggleShowUngraded`): every grade off in this window's preview,
  the adjustment clip's included; no undo step. The cut draws no keycap for a shortcut (the
  take's cursor file carries it, but the assembly never makes keycaps of it), so each press is
  chipped, as a bare key's is.

The values were chosen on `render_frame` trials (2026-12-10): Hue −165° turns the van orange (180°
reads red-orange, 165° pink); the pick at canvas (1260, 620) is the flattest pale patch (its hue
and saturation vary by 0.1° and 0.01 around it), so the knob the drag grabs sits where the story
expects; Saturation's High at 1 and Blur at 25 % make the whole van white and its edge soft.

The hue curves (Hue vs Hue, Hue vs Sat) are left out: the Curves section's channel picker
(`CurveChannelPicker`) draws its six cells in one view with no identifier or label, so no demo
step can click its Hue or Sat cell, and the channel is window state nothing else sets.

The layout is the pilots', 1600 x 900 pt recorded, the timeline asked for 200 pt and the small
track height. Every app beat takes `"zoom": False`: each result is the whole canvas, and the
inspector rows the steps use are named in the narration. Every sentence fits one caption line:
take 1's two-line captions covered the timeline's own bar, and its lines said the selection was
only the van and that Blur cleaned the speckles, where the JPEG's dark blocks in the road and the
foliage are picked too and Blur only softens them.
"""

import shutil
from pathlib import Path

PHOTO = "blue-van.jpg"
TICKS = 600000
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler
VAN = [1260, 620]  # canvas px: the van's pale rear panel, where Pick from Canvas clicks
HUE = -165         # the Color section's Hue, degrees: the van's blue turned orange
SAT_HIGH = 0.555   # Saturation's right knob after the pick (High 0.557 on a 174 pt strip, trial)
BLUR = 25          # Qualifier Blur, %


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Kyle Szegedi | https://unsplash.com/photos/tRQfEwP5P_0, under "
                    "the Unsplash License (2000 x 1125, copied from Doctored's photos folder for "
                    "the Change one colour video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 10 s (fitted, so filling the canvas), named Van."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 10 * TICKS})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Van"}})


# The inspector's sections and rows exist only once the adjustment clip is selected, so every
# step on them is `late`: `--check` leaves it out.
def section(title, state, settle=0.4):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "late": True}


def button(title, where, settle=0.5, **more):
    return {"action": "click", "target": {"button": title, "in": where}, "settle": settle,
            "late": True, **more}


def beats():
    return [
        {
            "name": "An adjustment clip",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the van, and choose Insert, Adjustment Clip. It covers the van on a "
                   "new track, and its Color tab opens.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"action": "click", "target": {"ruler": 3}, "settle": 0.3},
                {"cue": "Select the van", "lead": 0.2},
                {"action": "click", "target": {"clip": "Van", "at": 0.3}, "settle": 0.4},
                {"cue": "choose Insert", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Adjustment Clip"], "settle": 1.5},
            ],
        },
        {
            "name": "A grade on everything",
            "zoom": False,
            "caption": CAPTION,
            "say": "Open Color and drag Hue. The van turns orange, but the trees and leaves "
                   "change too. The grade reaches the whole picture.",
            "steps": [
                {"cue": "Open Color", "lead": 0.2},
                section("Color", True, settle=0.3),
                {"cue": "drag Hue", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Hue", "in": "Color"}, "value": HUE,
                 "seconds": 1.6, "settle": 2.0, "late": True,
                 "chip": {"label": "COLOR", "text": f"Hue  ·  {HUE}°".replace("-", "−")}},
            ],
        },
        {
            "name": "Pick the colour",
            "zoom": False,
            "caption": CAPTION,
            "say": "Open Qualifier, press Pick from Canvas, and click the van. Now only the van "
                   "changes, and only in patches.",
            "steps": [
                {"cue": "Open Qualifier", "lead": 0.2},
                section("Qualifier", True, settle=0.3),
                {"cue": "press Pick", "lead": 0.2},
                button("Pick from Canvas", "Qualifier", settle=0.4),
                {"cue": "click the van", "lead": 0.2},
                {"action": "click", "target": {"viewer": VAN}, "settle": 2.0, "late": True},
            ],
        },
        {
            "name": "Show Selection",
            "zoom": False,
            "caption": CAPTION,
            "say": "Tick Show Selection. The van's pale blue is white, but its deeper blue is "
                   "missing.",
            "steps": [
                {"cue": "Tick Show Selection", "lead": 0.2},
                button("Show Selection", "Qualifier", settle=2.5),
            ],
        },
        {
            "name": "Widen the range",
            "zoom": False,
            "caption": CAPTION,
            "say": "Drag Saturation's right knob to the end. Now its deeper blue is white too. "
                   "Raise Blur to soften the selection.",
            "steps": [
                {"cue": "Drag Saturation", "lead": 0.2},
                {"action": "drag",
                 "from": {"id": "qualifier.saturation.strip", "at": [SAT_HIGH, 0.5]},
                 "to": {"id": "qualifier.saturation.strip", "at": [0.995, 0.5]},
                 "seconds": 1.2, "settle": 1.5, "late": True,
                 "chip": {"label": "QUALIFIER", "text": "Saturation  ·  High 1.00"}},
                {"cue": "Raise Blur", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Blur", "in": "Qualifier"},
                 "value": BLUR, "seconds": 1.0, "settle": 2.0, "late": True,
                 "chip": {"label": "QUALIFIER", "text": f"Blur  ·  {BLUR} %"}},
            ],
        },
        {
            "name": "One colour changed",
            "zoom": False,
            "caption": CAPTION,
            "say": "Untick Show Selection. The van is orange. The trees, the road and the "
                   "leaves are as they were.",
            "steps": [
                {"cue": "Untick Show Selection", "lead": 0.2},
                button("Show Selection", "Qualifier", settle=2.5),
            ],
        },
        {
            "name": "Invert",
            "zoom": False,
            "caption": CAPTION,
            "say": "Tick Invert, and it turns round: everything but the van changes. Untick it.",
            "steps": [
                {"cue": "Tick Invert", "lead": 0.2},
                button("Invert", "Qualifier", settle=2.5,
                       chip={"label": "QUALIFIER", "text": "Invert  ·  on"}),
                {"cue": "Untick it", "lead": 0.2},
                button("Invert", "Qualifier", settle=2.0,
                       chip={"label": "QUALIFIER", "text": "Invert  ·  off"}),
            ],
        },
        {
            "name": "Before and after",
            "zoom": False,
            "caption": CAPTION,
            "say": "Press Control-Command-U for the picture you started with. Press it again "
                   "for the grade.",
            "steps": [
                {"cue": "Press Control", "lead": 0.2},
                {"action": "key", "keys": "ctrl+cmd+u", "settle": 2.2,
                 "chip": {"label": "KEY", "text": "⌃⌘U  ·  Show Ungraded on"}},
                {"cue": "Press it again", "lead": 0.2},
                {"action": "key", "keys": "ctrl+cmd+u", "settle": 2.0,
                 "chip": {"label": "KEY", "text": "⌃⌘U  ·  Show Ungraded off"}},
            ],
        },
    ]


STORY = {
    "slug": "secondary-grading",
    "format": "long",
    "pages": ["color/qualifiers", "color/pick-from-canvas", "color/show-selection",
              "color/adjustment-clips"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "COLOR",
        "title": "Change one colour",
        "subtitle": "Grade one colour and leave the rest of the picture alone.",
    },
    "intro": "Changing one colour, in Frame Job.",
    "explain": [
        {
            "name": "The adjustment clip",
            "say": "An adjustment clip has no picture of its own. It grades every track behind "
                   "it.",
            "tail": 1.0,
            "overlays": [{
                "name": "fj-timeline",
                "props": {"title": "AN ADJUSTMENT CLIP", "tracks":
                          "Adjustment:0-8 Adjustment;Track 1:0-8 Van", "seconds": 8,
                          "playhead": "0>8", "x": 260, "y": 300, "width": 1400},
                "mark_words": ["adjustment clip", "every track behind"],
            }],
        },
        {
            "name": "The qualifier",
            "say": "Its qualifier narrows that grade to the pixels you pick. By hue, by "
                   "saturation, and by brightness.",
            "tail": 1.0,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "THE QUALIFIER",
                          "rows": "Hue|Which colour, around the spectrum;"
                                  "Saturation|How colourful, from grey to full;"
                                  "Luma|How bright, from black to white",
                          "footer": "CLIP  ▸  COLOR  ▸  QUALIFIER", "x": 360, "y": 220,
                          "width": 1200},
                "mark_words": ["By hue", "by saturation", "by brightness"],
            }],
        },
        {
            "name": "Show Selection",
            "say": "Show Selection draws what it picks in grey. White is graded in full, grey in "
                   "part, and black not at all.",
            "tail": 1.0,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "SHOW SELECTION",
                          "rows": "White|The grade applies in full;"
                                  "Grey|It applies in part;"
                                  "Black|The grade leaves it alone",
                          "footer": "VIEW  ▸  SHOW SELECTION", "x": 360, "y": 220,
                          "width": 1200},
                "mark_words": ["White is graded", "grey in part", "black not at all"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's changing one colour, in Frame Job."},
    "about": {
        "title": "Change one colour in Frame Job",
        "description": "A secondary grade in Frame Job: Insert ▸ Adjustment Clip over a photo, "
                       "a Hue grade in the Color section, the Qualifier section's Pick from "
                       "Canvas aimed at a van's blue, Show Selection to see what it picks, "
                       "Saturation's range widened and Blur, the van turned orange with the rest "
                       "of the picture left alone, and Show Ungraded to compare. Photo: Kyle "
                       "Szegedi on Unsplash.",
        "tags": ["Frame Job", "video editing", "color grading", "secondary grade", "qualifier",
                 "adjustment clip", "macOS"],
    },
}
