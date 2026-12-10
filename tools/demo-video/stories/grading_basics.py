"""Grading basics (road map "feature-videos" FV3f, batch 2): the Color tab on one shot. Exposure
in Light, Contrast in the Color section, the wheels, a Master curve, the waveform and the
vectorscope read as the grade changes, Show Ungraded to compare, and the grade copied to the
next clip. A long video.

The media is two of the owner's stock clips (footage/CREDITS.md): `S1-bridge-b.mov` (3840 x 2160
SDR, a bridge's underside over water with the sun low in a blue sky) and `S1-bridge-a.mov` (the
same bridge's underside against blue sky and cloud). `setup` places Bridge-b's last 4 s (from
4.0 s of the file, past the hands that reach in at its start) on the first track at 0, named
Sun, and Bridge-a's first 4 s after it, named Bridge. No clip is graded when the take starts.

The beats follow the editor's own paths:
- A click on a clip's bar selects it (`TimelineContentView`), and the inspector shows the Clip
  tab on its Picture sub-tab; `{"inspector": "Clip/Color"}` clicks the Color sub-tab's cell. With
  no section opened or closed yet, the tab opens the first one (Light, `ClipPane`'s rule).
- View ▸ Scopes is `EditorViewController.toggleScopes` (⌃⌘W): the Scopes panel beside the
  picture, a new window's slots on Waveform over Vectorscope (`ScopesPanelView`). The scopes
  measure the frame the preview composes, so they follow every edit while paused.
- Light ▸ Exposure and Color ▸ Contrast are `inspectorValueRow` sliders
  (`VideoPane+Light.swift`, `VideoPane+Color.swift`), each drag one undo step named after it.
- The wheels are `ColorWheelControl` discs (`VideoPane+Wheels.swift`): a drag moves the puck by
  the pointer's travel, one undo step named after the wheel (Gain, Lift).
- Curves (`VideoPane+Curves.swift`, `CurveEditorView`) opens on Master; a press on the line adds
  a point and the same press drags it (Undo Curves).
- View ▸ Show Ungraded is `toggleShowUngraded` (⌃⌘U): every grade set to neutral in this
  window's preview, the Ungraded tag at the preview's top left, no edit.
- Edit ▸ Copy (`EditorViewController.copy`) and Edit ▸ Paste Attributes (⌥⌘V,
  `pasteAttributes`): the copied clip's picture settings, its grade with them, replace the
  selected clip's in one undo step, Paste Attributes. Both clips are 3840 x 2160 at the same
  scale, so the placement that comes with it changes nothing on screen. Selecting Bridge sends
  the inspector back to Picture, so the beat clicks Color again: its headers read "adjusted".
- While the line reads a scope, the pointer rests on it (`move` to `scopes.top.trace`,
  `scopes.top.highlights` or `scopes.bottom.trace`, `ScopeSlotView`'s identifiers); nothing is
  clicked there.

The grade was chosen on `render_frame` trials of the Sun frame at 0.2 s (the playhead's): it
clips 1.8 % of its pixels in highlights; Exposure -0.6 takes that to 0.0 % (any value from -0.4
does); Contrast 0.15 then clips 0.3 % in shadows (0.2 clips 1.5 %); a Gain push of 0.4 toward
orange takes the vectorscope's warm share from 9 % to 27 % and pulls its blue end in; the Lift
push puts shadow clipping back to 0.0 %. Ungraded, the frame clips 1.8 % again.

The layout: the recorded content is 1600 x 900 pt and the timeline asks for 140 pt (two clips on
one track), so with Light, Color and Wheels closed the Curves plot sits whole in the inspector.
The Scopes panel takes 248 pt between the picture and the inspector; the captions sit under the
canvas, left of it. Every beat takes `"zoom": False`: the result is on the canvas and the scopes
at once, and a zoom on the inspector would lose both. The Show Ungraded menu chips sit over the
canvas's top right, clear of the Ungraded tag in the preview's top-left corner.
"""

SUN = "S1-bridge-b.mov"
BRIDGE = "S1-bridge-a.mov"
TICKS = 600000

# The grade, chosen on render_frame trials (see the notes).
EXPOSURE = -0.6
CONTRAST = 0.15
GAIN = [0.346, 0.2]    # a push of 0.4 toward orange (30 degrees: red 0, yellow 60), x and y
LIFT = [-0.17, -0.10]  # a push of 0.2 toward blue-cyan (210 degrees)
LOW = (0.25, 0.19)     # the S curve's two points on Master
HIGH = (0.75, 0.81)

CAPTION = {"x": -336, "y": 310, "width": 1180}  # under the canvas, left of the Scopes panel
CHIP_RIGHT = {"x": 760, "y": 190}  # a chip over the canvas's top right, clear of the Ungraded tag


def setup(client, take):
    """Sun (Bridge-b from 4.0 s, 4 s) at 0 on the first track, Bridge (Bridge-a, 4 s) after it."""
    project = take["project"]
    call = lambda tool, args: client.call_with(tool, {"project": project, **args})
    track = call("get_project", {})["project"]["tracks"][0]["id"]
    sun = call("add_clip", {"track": track, "media": take["media"][SUN], "at": 0})["new_clips"][0]
    call("trim_start", {"clip": sun, "to": 4 * TICKS})
    call("move_clip", {"clips": [sun], "delta": -4 * TICKS})
    call("set_clip", {"clips": [sun], "patch": {"name": "Sun"}})
    bridge = call("add_clip", {"track": track, "media": take["media"][BRIDGE],
                               "at": 4 * TICKS})["new_clips"][0]
    call("set_clip", {"clips": [bridge], "patch": {"name": "Bridge"}})


def section(title, state, settle=0.4):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "late": True}


def slide(label, section_title, value, seconds=1.2, settle=0.5):
    return {"action": "slide", "target": {"slider": label, "in": section_title}, "value": value,
            "seconds": seconds, "settle": settle, "late": True}


def point(target_id, at=None, settle=0.3):
    """The pointer glides to a part of the Scopes panel and rests there while the line reads it."""
    target = {"id": target_id}
    if at:
        target["at"] = at
    return {"action": "move", "target": target, "settle": settle, "late": True}


def beats():
    return [
        {
            "name": "The Color tab",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the clip and open the Color tab. Choose View, Scopes: the waveform "
                   "shows the sun clipping at the top.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.2},
                {"action": "click", "target": {"ruler": 0.2}, "settle": 0.2},
                {"cue": "Select the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Sun", "at": 0.5}, "settle": 0.3},
                {"cue": "open the Color tab", "lead": 0.2},
                {"action": "click", "target": {"inspector": "Clip/Color"}, "settle": 0.4,
                 "late": True},
                {"cue": "Choose View", "lead": 0.3},
                {"action": "menu", "path": ["View", "Scopes"], "settle": 0.4},
                {"cue": "the waveform shows", "lead": 0.1},
                point("scopes.top.trace", at=[0.2, 0.06], settle=2.0),
            ],
        },
        {
            "name": "Exposure",
            "zoom": False,
            "caption": CAPTION,
            "say": "In Light, lower Exposure. The trace comes down, and the clipped highlights "
                   "drop to zero.",
            "steps": [
                {"cue": "lower Exposure", "lead": 0.2},
                slide("Exposure", "Light", EXPOSURE, seconds=1.4, settle=0.3),
                {"cue": "the clipped highlights", "lead": 0.1},
                point("scopes.top.highlights", at=[0.99, 0.5], settle=2.0),
            ],
        },
        {
            "name": "Contrast",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the Color section, raise Contrast. The tones spread toward black and "
                   "white.",
            "steps": [
                section("Light", False, settle=0.2),
                {"cue": "In the Color section", "lead": 0.2},
                section("Color", True, settle=0.3),
                {"cue": "raise Contrast", "lead": 0.2},
                slide("Contrast", "Color", CONTRAST, seconds=1.2, settle=2.0),
            ],
        },
        {
            "name": "Wheels",
            "zoom": False,
            "caption": CAPTION,
            "say": "Open Wheels, and drag Gain toward orange to warm the highlights. The "
                   "vectorscope's trace leans away from blue. Drag Lift toward blue to cool the "
                   "shadows.",
            "steps": [
                section("Color", False, settle=0.2),
                {"cue": "Open Wheels", "lead": 0.2},
                section("Wheels", True, settle=0.3),
                {"cue": "drag Gain", "lead": 0.2},
                {"action": "drag", "from": {"wheel": "gain"},
                 "to": {"wheel": "gain", "at": GAIN}, "seconds": 1.4, "settle": 0.3,
                 "late": True},
                {"cue": "vectorscope's trace", "lead": 0.1},
                point("scopes.bottom.trace", at=[0.62, 0.6], settle=0.3),
                {"cue": "Drag Lift", "lead": 0.2},
                {"action": "drag", "from": {"wheel": "lift"},
                 "to": {"wheel": "lift", "at": LIFT}, "seconds": 1.0, "settle": 2.0,
                 "late": True},
            ],
        },
        {
            "name": "A curve",
            "zoom": False,
            "caption": CAPTION,
            "say": "In Curves, drag a point low on the line down, and one high up. The gentle S "
                   "deepens the shadows and brightens the highlights.",
            "steps": [
                section("Wheels", False, settle=0.2),
                {"cue": "In Curves", "lead": 0.2},
                section("Curves", True, settle=0.3),
                {"cue": "drag a point low", "lead": 0.2},
                {"action": "drag", "from": {"curve": [LOW[0]]}, "to": {"curve": list(LOW)},
                 "seconds": 1.0, "settle": 0.3, "late": True},
                {"cue": "and one high", "lead": 0.2},
                {"action": "drag", "from": {"curve": [HIGH[0]]}, "to": {"curve": list(HIGH)},
                 "seconds": 1.0, "settle": 2.0, "late": True},
            ],
        },
        {
            "name": "Show Ungraded",
            "zoom": False,
            "caption": CAPTION,
            "say": "Choose View, Show Ungraded to see the shot before the grade. The scopes "
                   "follow, and the sun clips again. Choose it again for the grade.",
            "steps": [
                {"cue": "Choose View, Show", "lead": 0.3},
                {"action": "menu", "path": ["View", "Show Ungraded"], "settle": 0.4,
                 "chip": CHIP_RIGHT},
                {"cue": "The scopes", "lead": 0.1},
                point("scopes.top.highlights", at=[0.99, 0.5], settle=0.3),
                {"cue": "Choose it again", "lead": 0.3},
                {"action": "menu", "path": ["View", "Show Ungraded"], "settle": 2.0,
                 "chip": CHIP_RIGHT},
            ],
        },
        {
            "name": "Copy the grade",
            "zoom": False,
            "caption": CAPTION,
            "say": "Copy the clip, select the next one, and choose Edit, Paste Attributes. It "
                   "takes the same grade, and its Color tab reads adjusted.",
            "steps": [
                {"cue": "Copy the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Sun", "at": 0.5}, "settle": 0.2},
                {"action": "menu", "path": ["Edit", "Copy"], "settle": 0.3},
                {"cue": "select the next one", "lead": 0.2},
                {"action": "click", "target": {"ruler": 6}, "settle": 0.2},
                {"action": "click", "target": {"clip": "Bridge", "at": 0.5}, "settle": 0.3},
                {"cue": "choose Edit", "lead": 0.3},
                {"action": "menu", "path": ["Edit", "Paste Attributes"], "settle": 0.4},
                {"cue": "its Color tab", "lead": 0.1},
                {"action": "click", "target": {"inspector": "Clip/Color"}, "settle": 2.2,
                 "late": True},
            ],
        },
    ]


STORY = {
    "slug": "grading-basics",
    "format": "long",
    "pages": ["color/color-tab", "color/light", "color/color-section", "color/wheels",
              "color/curves", "color/scopes", "color/waveform-and-parade", "color/vectorscope",
              "color/show-ungraded", "color/copy-a-grade"],
    "media": [SUN, BRIDGE],
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "140"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "COLOR",
        "title": "Grading Basics",
        "subtitle": "Light, the wheels, a curve and the scopes, on one shot.",
    },
    "intro": "Here's grading a shot in Frame Job.",
    "explain": [
        {
            "name": "The Color tab",
            "say": "A clip's grade lives in the Clip tab's Color sub-tab: Light, Color, the "
                   "wheels, the curves and a look.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "THE COLOR TAB",
                          "rows": "Light|Exposure, white balance and tone;"
                                  "Color|Brightness, contrast, saturation and hue;"
                                  "Wheels|Lift, Gamma and Gain;"
                                  "Curves|Points on a line, per channel;"
                                  "Look|A built-in look or a LUT",
                          "footer": "CLIP  ▸  COLOR", "x": 360, "y": 130, "width": 1200},
                "mark_words": ["Light", "Color, the", "wheels", "curves", "a look"],
            }],
        },
        {
            "name": "The waveform",
            "say": "The waveform reads the picture from left to right. Height is brightness, "
                   "black at the bottom and white at the top. Red marks show where it clips.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-scopes",
                "props": {"scene": "waveform", "title": "THE WAVEFORM",
                          "footer": "VIEW  ▸  SCOPES  ·  ⌃⌘W"},
                "mark_words": ["left to right", "Height is brightness", "Red marks"],
            }],
        },
        {
            "name": "The vectorscope",
            "say": "The vectorscope shows colour with brightness taken away. Direction is the "
                   "hue, and distance from the centre is how strong it is.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-scopes",
                "props": {"scene": "vectorscope", "title": "THE VECTORSCOPE",
                          "footer": "VIEW  ▸  SCOPES  ·  ⌃⌘W"},
                "mark_words": ["brightness taken away", "Direction is the hue", "distance"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's grading basics, in Frame Job."},
    "about": {
        "title": "Grading basics in Frame Job",
        "description": "Grade one shot in the Clip tab's Color sub-tab: Exposure in Light, "
                       "Contrast in the Color section, Gain and Lift on the wheels, an S curve "
                       "on Master, the waveform and the vectorscope read as the grade changes "
                       "(View ▸ Scopes), View ▸ Show Ungraded to compare, and the grade copied "
                       "to the next clip with Edit ▸ Paste Attributes.",
        "tags": ["Frame Job", "video editing", "color grading", "scopes", "waveform",
                 "vectorscope", "curves", "macOS"],
    },
}
