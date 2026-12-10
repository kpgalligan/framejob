"""Adjustment clips (road map "feature-videos", batch 2): grading several clips at once. An
adjustment clip over three clips in a row, a Light change and a look on it, the grade seen on
each clip under it, and its start trimmed so it covers only the last two. A short video.

The media is three of the owner's stock clips (footage/CREDITS.md), video only, no face:
`S1-bridge-a.mov` (3840 x 2160 SDR, a suspension bridge's underside against blue sky and cloud),
`S1-bridge-b.mov` (3840 x 2160 SDR, the bridge, the sun low over water) and
`S1-leopard-rocks.mov` (iPhone HLG, portrait 1080 x 1920, a snow leopard walking along rocks).
`setup` places them in a row on the first track, 4 s each: Bridge (bridge-a, whole: 4 s) at 0,
Sun (bridge-b's 4.0-8.0 s, past the hands that reach in at its start) at 4 and Leopard (the
leopard's first 4 s) at 8. Bridge-b still has a person's hand and phone and the side of a head
at its right edge (at 5.0 s: x past 1780 of 1920), so Sun is enlarged to SUN_SCALE with its left
edge held at the canvas's, putting that edge off the canvas (render_frame checked 4.0-7.9 s). The
portrait clip is scaled to fill the 1920 x 1080 canvas (scale LEOPARD_SCALE, moved down
LEOPARD_Y px so the leopard and the rock under it stay in frame), so no black sides show. The project is a new project's SDR one: Frame Job converts the HLG clip (site
`hdr/how-sources-are-read`), and the video never mentions HDR. Nothing is selected and nothing
is graded when the take starts.

The beats follow the editor's own paths:
- Insert ▸ Adjustment Clip is `EditorViewController.insertAdjustmentClip`
  (`EditorViewController+Adjustment.swift`): with no range and no selection, `adjustmentSpan`
  answers the whole timeline, 0-12 s; the front track (Track 1, the only one) has no room, so
  `adjustmentOps` adds a new front track named "Adjustment" and the clip on it, one undo step,
  "Add Adjustment Clip"; the new clip is selected and the inspector shows Clip ▸ Color, whose
  sections for an adjustment clip are Adjustment, Qualifier, Light, Color, Wheels, Curves and
  Look (`ClipPane`; the first, Adjustment, opens by default).
- Light ▸ Exposure is an `inspectorValueRow` slider (`VideoPane+Light.swift`, -3 to 3 EV, undo
  "Exposure"); on an adjustment clip it grades everything behind it (site `color/light`).
- Look is the Color sub-tab's last section (`VideoPane+Look.swift`, closed by default): the
  gallery of thumbnails of the selected clip at the playhead with each look on. Its tiles
  (`LookTileButton`) carry no title, identifier or label the demo driver can target, so the
  look is chosen by Clip ▸ Look ▸ <look> (`AppDelegate.lookMenu`, `EditorViewController.setLook`),
  which "does what the gallery does" (site `color/looks`): one undo step, "Look", the tile then
  outlined in the open gallery.
- A click on the ruler moves the playhead (`TimelineRulerView`); the preview shows the frame
  there, graded by every adjustment clip covering it.
- A drag on a clip's start edge trims it (`TimelineContentView`'s trim session): an adjustment
  clip has no media to hold it back (site `color/adjustment-clips`, "Trim or move it to change
  what it covers"); with snapping on (the copy's default) its start catches the Sun clip's start
  at 4 s on the track behind. One undo step, "Trim Clip" (the trial: start 4.000 s exactly).

The grade was chosen on `render_frame` trials (2026-12-10): Light's Temperature at 0.4-0.6
barely changed the bridge's sky and Exposure -0.5 little, so Exposure is -0.7; of the eight
looks Black & White is the one whose absence reads at once, so the trim's result (the bridge in
colour, the sun not) needs no comparing.

The layout is FV-47's pins at 1600 x 900 pt: the inspector at 304 pt, the timeline 200 pt, the
small track height (two tracks in 200 pt). Every app beat takes `"zoom": False`: each result is
the whole canvas.
"""

BRIDGE = "S1-bridge-a.mov"
SUN = "S1-bridge-b.mov"
LEOPARD = "S1-leopard-rocks.mov"
TICKS = 600000
CLIP = 4  # seconds each clip lasts on the timeline
SUN_FROM = 4.0  # seconds into bridge-b where the Sun clip starts (past the hands)
LEOPARD_SCALE = 1920 / 1080  # the portrait clip filling the canvas's width
LEOPARD_Y = 300  # canvas px the filled leopard moves down, so the leopard sits in frame
# The Sun clip enlarged a little with its left edge held at the canvas's, so the right 10 % of the
# picture, where a person's hand and phone and the side of a head reach in, is off the canvas.
SUN_SCALE = 0.56
SUN_X = round(3840 * SUN_SCALE / 2 - 960)

# Where the playhead rests on each clip (timeline seconds), each a frame the preview draws.
AT_BRIDGE = 2.0
AT_SUN = 5.0
AT_LEOPARD = 10.0

EXPOSURE = -0.7          # Light ▸ Exposure, EV: the bridge's sky visibly deeper (rig r2)
LOOK = "Black & White"   # Clip ▸ Look's item: the plainest change, so the trim reads at once
LOOK_SAID = "Black and White"

# Over the canvas's foot, clear of the timeline and the inspector (1080-line units from the cut's
# centre): the bar text_and_shapes and backgrounds use at the same layout.
CAPTION = {"x": -184, "y": 310, "width": 1300}


def setup(client, take):
    """Bridge, Sun and Leopard in a row on the first track, 4 s each; the leopard fills the
    canvas."""
    project = take["project"]

    def call(tool, args):
        return client.call_with(tool, {"project": project, **args})

    track = call("get_project", {})["project"]["tracks"][0]["id"]
    bridge = call("add_clip", {"track": track, "media": take["media"][BRIDGE],
                               "at": 0})["new_clips"][0]  # bridge-a is 4 s long
    call("set_clip", {"clips": [bridge], "patch": {"name": "Bridge"}})
    # bridge-b placed at 4 s, its head trimmed off to SUN_FROM, then moved back to 4 s.
    sun = call("add_clip", {"track": track, "media": take["media"][SUN],
                            "at": CLIP * TICKS})["new_clips"][0]
    call("trim_start", {"clip": sun, "to": int((CLIP + SUN_FROM) * TICKS)})
    call("move_clip", {"clips": [sun], "delta": -int(SUN_FROM * TICKS)})
    call("set_clip", {"clips": [sun], "patch": {"name": "Sun"}})
    call("set_video", {"clips": [sun], "patch": {"scale": SUN_SCALE, "x": SUN_X}})
    leopard = call("add_clip", {"track": track, "media": take["media"][LEOPARD],
                                "at": 2 * CLIP * TICKS})["new_clips"][0]
    call("trim_end", {"clip": leopard, "to": 3 * CLIP * TICKS})
    call("set_clip", {"clips": [leopard], "patch": {"name": "Leopard"}})
    call("set_video", {"clips": [leopard],
                       "patch": {"scale": LEOPARD_SCALE, "x": 0, "y": LEOPARD_Y}})


# The inspector's sections exist only once the adjustment clip is selected, so every step on
# them is `late`: `--check` leaves it out.
def section(title, state, settle=0.4):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "late": True}


def ruler(seconds, settle=0.4, **more):
    return {"action": "click", "target": {"ruler": seconds}, "settle": settle, **more}


def beats():
    return [
        {
            "name": "An adjustment clip",
            "zoom": False,
            "caption": CAPTION,
            "say": "With nothing selected, choose Insert, Adjustment Clip. It covers the whole "
                   "timeline, on a new track.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                ruler(AT_BRIDGE, settle=0.3),
                {"cue": "choose Insert", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Adjustment Clip"], "settle": 2.0},
            ],
        },
        {
            "name": "Light",
            "zoom": False,
            "caption": CAPTION,
            "say": "Its Color tab is open. In Light, lower Exposure, and the bridge behind it "
                   "darkens.",
            "steps": [
                {"cue": "In Light", "lead": 0.2},
                section("Light", True, settle=0.3),
                {"cue": "lower Exposure", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Exposure", "in": "Light"},
                 "value": EXPOSURE, "seconds": 1.4, "settle": 2.0, "late": True,
                 "chip": {"label": "LIGHT",
                          "text": f"Exposure  ·  {EXPOSURE:.2f} EV".replace("-", "−")}},
            ],
        },
        {
            "name": "A look",
            "zoom": False,
            "caption": CAPTION,
            "say": f"Open Look, and choose Clip, Look, {LOOK_SAID}. The bridge turns grey. Click "
                   "the ruler over the sun: it's grey too. So is the leopard. One grade covers all "
                   "three.",
            "steps": [
                # Light and Adjustment closed, so the gallery's last row (Black & White) sits
                # above the timeline.
                section("Light", False, settle=0.2),
                section("Adjustment", False, settle=0.2),
                {"cue": "Open Look", "lead": 0.2},
                section("Look", True, settle=0.3),
                {"cue": "Look, Black", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Look", LOOK], "settle": 1.0},
                {"cue": "over the sun", "lead": 0.1},
                ruler(AT_SUN, settle=0.6),
                {"cue": "So is the leopard", "lead": 0.1},
                ruler(AT_LEOPARD, settle=2.0),
            ],
        },
        {
            "name": "Trim it",
            "zoom": False,
            "caption": CAPTION,
            # Take 1 held the graded sun 1.8 s before the outro's fade: a longer tail.
            "tail": 1.8,
            "say": "On the bridge, drag the adjustment clip's start to the sun. The bridge has its "
                   "colours back. The sun keeps the grade.",
            "steps": [
                {"cue": "On the bridge", "lead": 0.1},
                ruler(AT_BRIDGE, settle=0.3),
                {"cue": "drag the adjustment", "lead": 0.2},
                {"action": "drag",
                 "from": {"edge": {"clip": "Adjustment", "side": "start"}},
                 "to": {"timeline": {"time": CLIP, "track": "Adjustment"}},
                 "seconds": 1.6, "settle": 0.4, "late": True},
                {"cue": "The sun keeps", "lead": 0.1},
                ruler(AT_SUN, settle=2.2),
            ],
        },
    ]


STORY = {
    "slug": "adjustment-clips",
    "format": "short",
    "pages": ["color/adjustment-clips", "color/looks", "color/light", "color/color-tab"],
    "media": [BRIDGE, SUN, LEOPARD],
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "COLOR",
        "title": "Adjustment clips",
        "subtitle": "Grade several clips at once.",
    },
    "intro": "Adjustment clips, in Frame Job.",
    "explain": [
        {
            "name": "The adjustment clip",
            "say": "An adjustment clip has no picture of its own. It grades the bridge, the sun "
                   "and the leopard behind it.",
            "tail": 1.0,
            "overlays": [{
                "name": "fj-timeline",
                "props": {"title": "AN ADJUSTMENT CLIP", "tracks":
                          "Adjustment:0-12 Adjustment;Track 1:0-4 Bridge,4-8 Sun,8-12 Leopard",
                          "seconds": 12, "playhead": "0>12", "x": 260, "y": 300,
                          "width": 1400},
                "mark_words": ["adjustment clip", "the bridge", "the sun", "the leopard"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's adjustment clips, in Frame Job."},
    "about": {
        "title": "Adjustment clips in Frame Job",
        "description": "Grading several clips at once in Frame Job: Insert ▸ Adjustment Clip "
                       "over three clips in a row, Light's Exposure and Clip ▸ Look on it, "
                       "the grade on every clip under it, and its start trimmed so the first "
                       "clip keeps its own colours.",
        "tags": ["Frame Job", "video editing", "color grading", "adjustment clip", "look",
                 "macOS"],
    },
}
