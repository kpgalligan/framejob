"""Reading the scopes (road map "feature-videos" FV3f, batch 2): the waveform, the histogram, the
RGB parade and the vectorscope read on one shot, each saying one thing about the picture as a
grade changes it. A short video.

The media is one of the owner's stock clips (footage/CREDITS.md): `S1-bridge-b.mov` (3840 x 2160
SDR, a bridge's underside over water with the sun low in a blue sky). `setup` places 2 s of it,
from 4.0 s of the file, on the first track at 0, named Sun: past the hands that reach in before
4 s, and before a bystander's head enters the right edge at about 6.5 s (no face may show). The
take never plays it; the playhead rests at 0.2 s. No clip is graded when the take starts.

The beats follow the editor's own paths:
- A click on a clip's bar selects it (`TimelineContentView`), and the inspector shows the Clip
  tab on its Picture sub-tab; `{"inspector": "Clip/Color"}` clicks the Color sub-tab's cell. With
  no section opened or closed yet, the tab opens the first one (Light, `ClipPane`'s rule).
- View ▸ Scopes is `EditorViewController.toggleScopes` (⌃⌘W): the Scopes panel beside the
  picture, a new window's slots on Waveform over Vectorscope (`ScopesPanelView`). The scopes
  measure the frame the preview composes, so they follow every edit while paused.
- A slot's popup is `ScopeSlotView`'s `OptionPopupControl`; `choose {"id": "scopes.top"}` finds
  it inside the slot (the first pop-up among the slot's views) and picks the row through the
  control's own `itemPicked(_:)`, as its menu does: `ScopesPanelView.pick` puts that scope in
  the slot. It is no edit and no undo step.
- The waveform's red clip marks sit over each column where at least 0.5 % of the pixels clip,
  and "Highlights clipped" is the share of the frame at the top level (`WaveformTrace`); the
  histogram counts every level with luma as the white line and shows the same two readouts
  (`HistogramView`); the parade is red, green and blue side by side (`ParadeView`); the
  vectorscope plots Cb across and Cr up, distance from the centre being strength
  (`VectorscopeView`).
- Light ▸ Highlights and Temperature, and Color ▸ Saturation, are `inspectorValueRow` sliders
  (`VideoPane+Light.swift`, `VideoPane+Color.swift`), each drag one undo step named after it.
- While a line reads a scope, the pointer rests on it (`move` to `scopes.top.trace`,
  `scopes.top.highlights` or `scopes.bottom.trace`, `ScopeSlotView`'s identifiers); nothing is
  clicked there. A waveform's or parade's `trace` view holds its 0, 50 and 100 gutter, so an `at`
  fraction is of the whole view, not of the plot (take 1's 0.24 landed at about 0.15 of the plot,
  on the sun's peak); the histogram and the vectorscope have no gutter.

The grade was chosen on `render_frame` trials of the Sun frame at 0.2 s, the four scopes counted
as the panel counts them: ungraded, 1.8 % of the frame clips high (the waveform's marks over the
columns 0.11 to 0.23 of the frame's width, the sun and the sky round it), and the histogram's
luma at level 255 stands at 0.99 of its height. Highlights -0.6 clears it (any value from -0.3
does) and ends the histogram at level 217. Temperature +1 then raises red's mean level by 10 and
its 90th percentile from 171 to 189, and lowers blue's mean by 13 and its 90th percentile from
183 to 165 (the parade). Saturation +0.5 takes the vectorscope's 95th-percentile radius from 29
to 49 bins, the blue end of the trace from about (0.59, 0.58) of the square to (0.64, 0.63).

The layout: the recorded content is 1600 x 900 pt, the timeline 140 pt (one clip on one track)
and the inspector at its default 304 pt (FV-47's pins, so a take's panes match the last). The
Scopes panel takes 248 pt between the picture and the inspector; the captions sit under the
canvas, left of it. Every beat takes `"zoom": False`: the result is on the scopes and the canvas
at once, and a zoom on the inspector would lose both.
"""

SUN = "S1-bridge-b.mov"
TICKS = 600000

# The grade, chosen on render_frame trials (see the notes).
HIGHLIGHTS = -0.6   # any value from -0.3 clears the clipping; -0.6 ends the histogram at level 217
TEMPERATURE = 1.0   # the slider's end: red's mean level +10, blue's -13 (the parade's channels)
SATURATION = 0.5    # the vectorscope's 95th-percentile radius x1.6

CAPTION = {"x": -336, "y": 310, "width": 1180}  # under the canvas, left of the Scopes panel


def setup(client, take):
    """Sun (Bridge-b from 4.0 s to 6.0 s) at 0 on the first track."""
    project = take["project"]
    call = lambda tool, args: client.call_with(tool, {"project": project, **args})
    track = call("get_project", {})["project"]["tracks"][0]["id"]
    sun = call("add_clip", {"track": track, "media": take["media"][SUN], "at": 0})["new_clips"][0]
    call("trim_start", {"clip": sun, "to": 4 * TICKS})
    call("move_clip", {"clips": [sun], "delta": -4 * TICKS})
    call("trim_end", {"clip": sun, "to": 2 * TICKS})
    call("set_clip", {"clips": [sun], "patch": {"name": "Sun"}})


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


def scope(slot, kind, settle=0.5):
    """Picks a scope from a slot's popup, as its menu does. The pick posts no menu (the driver
    calls the control's own handler), so a chip names what was chosen."""
    return {"action": "choose", "target": {"id": f"scopes.{slot}"}, "item": kind,
            "settle": settle, "late": True,
            "chip": {"label": "SCOPES", "text": f"{slot.capitalize()} slot  ·  {kind}"}}


def beats():
    return [
        {
            "name": "The waveform",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the clip, open Color, and choose View, Scopes. The waveform is "
                   "brightness across the frame. Red marks show where the sun clips.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.2},
                {"action": "click", "target": {"ruler": 0.2}, "settle": 0.2},
                {"cue": "Select the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Sun", "at": 0.5}, "settle": 0.3},
                {"cue": "open Color", "lead": 0.2},
                {"action": "click", "target": {"inspector": "Clip/Color"}, "settle": 0.4,
                 "late": True},
                {"cue": "choose View", "lead": 0.3},
                {"action": "menu", "path": ["View", "Scopes"], "settle": 0.4},
                {"cue": "across the frame", "lead": 0.1},
                {"action": "move", "target": {"id": "scopes.top.trace", "at": [0.18, 0.55]},
                 "glide": 0.4, "settle": 0.0, "late": True},
                {"action": "move", "target": {"id": "scopes.top.trace", "at": [0.92, 0.55]},
                 "glide": 1.2, "settle": 0.2, "late": True},
                {"cue": "Red marks", "lead": 0.1},
                # The view holds the 0, 50 and 100 gutter: its 0.33 is just right of the clip marks
                # (the frame's columns 0.11 to 0.23), so the pointer leaves them and the peak clear.
                point("scopes.top.trace", at=[0.33, 0.03], settle=2.0),
            ],
        },
        {
            "name": "The histogram",
            "zoom": False,
            "caption": CAPTION,
            "say": "Switch the top slot to Histogram. Pixels pile up at the right edge: one "
                   "point eight percent is clipped. Lower Highlights, and it pulls back.",
            "steps": [
                {"cue": "Switch the top slot", "lead": 0.2},
                scope("top", "Histogram"),
                {"cue": "Pixels pile up", "lead": 0.1},
                point("scopes.top.trace", at=[0.95, 0.06], settle=0.3),
                {"cue": "one point eight", "lead": 0.1},
                point("scopes.top.highlights", at=[0.995, 0.2], settle=0.3),
                {"cue": "Lower Highlights", "lead": 0.2},
                slide("Highlights", "Light", HIGHLIGHTS, seconds=1.4, settle=0.3),
                {"cue": "pulls back", "lead": 0.1},
                # the empty levels past 217, right of where the histogram now ends
                point("scopes.top.trace", at=[0.9, 0.3], settle=2.0),
            ],
        },
        {
            "name": "The parade",
            "zoom": False,
            "caption": CAPTION,
            "say": "Switch it to Parade: red, green and blue, side by side. Raise Temperature: "
                   "red climbs, blue drops. A warm cast.",
            "steps": [
                {"cue": "Switch it to Parade", "lead": 0.2},
                scope("top", "Parade"),
                {"cue": "Raise Temperature", "lead": 0.2},
                slide("Temperature", "Light", TEMPERATURE, seconds=1.4, settle=0.3),
                {"cue": "red climbs", "lead": 0.1},
                point("scopes.top.trace", at=[0.2, 0.12], settle=0.3),
                {"cue": "blue drops", "lead": 0.1},
                point("scopes.top.trace", at=[0.86, 0.12], settle=2.0),
            ],
        },
        {
            "name": "The vectorscope",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the vectorscope, direction is hue, and distance from the centre is "
                   "strength. Open the Color section and raise Saturation: the trace reaches "
                   "further out.",
            "steps": [
                {"cue": "In the vectorscope", "lead": 0.1},
                point("scopes.bottom.trace", at=[0.6, 0.59], settle=0.3),
                {"cue": "Open the Color section", "lead": 0.3},
                section("Light", False, settle=0.2),
                section("Color", True, settle=0.3),
                {"cue": "raise Saturation", "lead": 0.2},
                slide("Saturation", "Color", SATURATION, seconds=1.4, settle=0.3),
                {"cue": "reaches", "lead": 0.1},
                point("scopes.bottom.trace", at=[0.66, 0.64], settle=2.0),
            ],
        },
    ]


STORY = {
    "slug": "scopes",
    "format": "short",
    "pages": ["color/scopes", "color/histogram", "color/waveform-and-parade",
              "color/vectorscope"],
    "media": [SUN],
    "setup": setup,
    # FV-47's pins: the inspector at its default width, the timeline 140 pt, the default tracks.
    "launch": ["-FrameJobTimelineHeight", "140", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "1"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "COLOR",
        "title": "Reading the Scopes",
        "subtitle": "Four scopes, one shot, one thing each.",
    },
    "intro": "Here's reading the scopes, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's reading the scopes, in Frame Job."},
    "about": {
        "title": "Reading the scopes in Frame Job",
        "description": "The scopes in Frame Job, read on one shot of the sun over water as a "
                       "grade changes it (View ▸ Scopes): the waveform shows where the sun "
                       "clips, the histogram how much of the frame clips until Highlights comes "
                       "down, the RGB parade the warm cast Temperature adds, and the vectorscope "
                       "the trace reaching out as Saturation rises. Footage: the owner's own.",
        "tags": ["Frame Job", "video editing", "color grading", "scopes", "waveform",
                 "histogram", "parade", "vectorscope", "macOS"],
    },
}
