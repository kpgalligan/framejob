"""Backgrounds (road map "feature-videos", batch 2): a portrait clip on a landscape canvas, its
black sides filled by Clip ▸ Add Blurred Background, the copy played and its blur lowered, then
the copy undone and a solid colour put behind instead, recoloured in its Fill section. A short
video.

The media is the owner's stock clip `S1-leopard-rocks.mov` (its row is in footage/CREDITS.md): a
snow leopard walking along rocks, iPhone HLG HDR, portrait 1080 x 1920 at 30 fps, 31.4 s, video
only, no person. It stands in for F5 (a phone clip). The canvas is a new project's own, 1920 x
1080 (`set_canvas` to that size is refused as no change). `setup` places the clip on the first
track at 0, trims it to its first CLIP_SECONDS (the leopard walking the rock's crest; at about
12 s the shot swings away), and names it "Leopard". `add_clip` follows Fit new clips to canvas,
on by default (site `projects/background-and-timecode`), so the clip starts at Fit scale, 56.25 %,
centred, with black down both sides. The project is SDR, as a new project is: Frame Job
converts the HLG clip (site `hdr/how-sources-are-read`), and the video never mentions HDR.

The playhead stays at 0, the clip's first frame (a keyframe), except while the copy plays, and
the toolbar's Go to Start puts it back there before the next edit: the file is open-GOP HEVC, and
the hdr video's rig found `render_frame` draws a leading picture (the three frames before each
keyframe, every 0.933 s) black in an SDR project; a structural edit rebuilds the preview at the
playhead, so the take keeps every edit on frame 0.

The beats follow the editor's own paths:
- A click on a clip selects it (`TimelineContentView`). Clip ▸ Add Blurred Background is
  `EditorViewController.addBlurredBackground` (`EditorViewController+AddClips.swift`), live for
  one selected video clip (`validateBackgroundAction`): one undo step, "Add Blurred Background",
  copying the clip onto a new back-most track at fill scale with one full-strength Blur filter,
  named "Blurred Background" (`core/src/edit_background.rs`), and selecting the copy
  (`selectClips(addedSince:)`), so the inspector shows the copy.
- Space plays and stops (`handleEditorCharacter`); the copy plays the clip's own frames (site
  `canvas/backgrounds`, "at the same start and length, with the same speed and the same part of
  the source"). The toolbar's Go to Start is `goToStart` (`toolbar.gotostart`).
- The copy's Filters section is `VideoPane+Filters.swift`, closed by default, at the foot of the
  Picture sub-tab: one Blur row and its Amount slider, 100 %. Lowering Amount is one undo step,
  "Filter Amount". A `scroll` or `section` target must be on screen
  (`DemoSectionTarget.section` asks for a visible header), so the pane scrolls to Corner Radius,
  the last header in view under the open Transform at this layout, then to Filters.
- ⌘Z is Edit ▸ Undo, `ProjectDocument`'s stack: the first press takes back Filter Amount, the
  second Add Blurred Background with its track (site: "One undo step takes the clip and the
  track away again").
- Clip ▸ Add Background ▸ Solid Color is `addSolidColorBackground` (the submenu is
  `AppDelegate.backgroundMenu`): one undo step, "Add Background", a canvas-sized white rectangle
  named "Background" on a new back-most track, selected, so the Clip tab opens on its Shape
  sub-tab (`ShapePane`). Its Fill section (`ShapePane.fillSection`, closed by default) has the
  Color swatch, set by `pick` (FV-35: the Colors panel never shows).

The layout is FV-47's pins at 1600 x 900 pt: the inspector at 304 pt, the timeline 200 pt, the
small track height. Every app beat takes `"zoom": False`: the result is the whole canvas.
"""

LEOPARD = "S1-leopard-rocks.mov"
TICKS = 600000
CLIP_SECONDS = 10.0
# Over the canvas's foot, clear of the timeline and the inspector (1080-line units from the cut's
# centre): text_and_shapes' bar at the same layout.
CAPTION = {"x": -184, "y": 310, "width": 1300}
LEFT_SIDE = [330, 540]   # canvas px: the black (then blurred) side left of the clip
RIGHT_SIDE = [1590, 540]
RIGHT_LOW = [1700, 880]  # the right side's lower part, clear of the clip and the caption
TEAL = "#1f4f5c"
LESS_BLUR = 40  # the copy's Blur Amount, in %, from 100 (take 1's 30 % drew a second leopard)


def setup(client, take):
    """The leopard's first CLIP_SECONDS on the first track at 0, at Fit scale, named Leopard."""
    project = take["project"]
    call = lambda tool, args: client.call_with(tool, {"project": project, **args})
    track = call("get_project", {})["project"]["tracks"][0]["id"]
    clip = call("add_clip", {"track": track, "media": take["media"][LEOPARD],
                             "at": 0})["new_clips"][0]
    call("trim_end", {"clip": clip, "to": int(CLIP_SECONDS * TICKS)})
    call("set_clip", {"clips": [clip], "patch": {"name": "Leopard"}})


# The inspector's rows exist only once the copy or the plate is selected, so every step on them is
# `late`: `--check` leaves it out.
def section(title, state, settle=0.3):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "late": True}


def beats():
    return [
        {
            "name": "Blurred background",
            "zoom": False,
            "caption": CAPTION,
            "say": "A phone clip on a landscape canvas leaves black sides. Select the clip, and "
                   "choose Clip, Add Blurred Background.",
            "steps": [
                {"action": "wait", "seconds": 0.3},
                {"cue": "black sides", "lead": 0.3},
                {"action": "move", "target": {"viewer": LEFT_SIDE}, "settle": 0.3},
                {"action": "move", "target": {"viewer": RIGHT_SIDE}, "glide": 0.6,
                 "settle": 0.2},
                {"cue": "Select the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Leopard"}, "settle": 0.3},
                {"cue": "choose Clip", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Add Blurred Background"], "settle": 2.0},
            ],
        },
        {
            "name": "It plays along",
            "zoom": False,
            "caption": CAPTION,
            "say": "A blurred copy fills the sides, on a new track behind everything. It plays "
                   "the clip's own frames.",
            "steps": [
                {"cue": "on a new track", "lead": 0.2},
                {"action": "move", "target": {"clip": "Blurred Background"}, "settle": 0.3,
                 "late": True},
                {"cue": "It plays", "lead": 0.2},
                {"action": "key", "keys": "space", "settle": 0,
                 "chip": {"label": "KEY", "text": "Space  ·  play"}},
                {"action": "wait", "seconds": 3.0},
                {"action": "key", "keys": "space", "settle": 0.4,
                 "chip": {"label": "KEY", "text": "Space  ·  stop"}},
                {"action": "click", "target": {"id": "toolbar.gotostart"}, "settle": 0.8},
            ],
        },
        {
            "name": "Its blur",
            "zoom": False,
            "caption": CAPTION,
            "say": "The copy is selected, so its blur is right here. In Filters, drag Amount "
                   "down to blur it less.",
            "steps": [
                # A section target must be on screen, and Filters starts below the pane's foot
                # (trial fg1: "the section Filters in a scroll view is not on screen"): Corner
                # Radius is the last header fully in view under an open Transform, so the
                # pane scrolls to it first, which brings Filters into view.
                {"cue": "In Filters", "lead": 0.6},
                {"action": "scroll", "target": {"section": "Corner Radius"}, "seconds": 0.5,
                 "settle": 0.1, "late": True},
                {"action": "scroll", "target": {"section": "Filters"}, "seconds": 0.4,
                 "settle": 0.1, "late": True},
                section("Filters", True, settle=0.2),
                {"cue": "drag Amount", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Amount", "in": "Filters"},
                 "value": LESS_BLUR, "seconds": 1.0, "settle": 2.0, "late": True},
            ],
        },
        {
            "name": "A solid colour",
            "zoom": False,
            "caption": CAPTION,
            # Two sentences, so each caption is one line (take 1's one sentence wrapped to two)
            # and the black sides hold until "Then choose Clip" (take 1 held them under 1 s).
            "say": "For a colour instead, undo back to black. Then choose Clip, Add Background, "
                   "Solid Color. It starts white. In Fill, pick a colour.",
            "steps": [
                {"cue": "undo back to black", "lead": 0.3},
                {"action": "key", "keys": "cmd+z", "settle": 0.5},
                {"action": "key", "keys": "cmd+z", "settle": 0.5},
                {"cue": "Then choose Clip", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Add Background", "Solid Color"],
                 "settle": 0.4},
                {"cue": "It starts white", "lead": 0.0},
                {"action": "move", "target": {"viewer": LEFT_SIDE}, "settle": 0.6},
                {"cue": "In Fill", "lead": 0.3},
                section("Fill", True, settle=0.2),
                {"action": "pick", "target": {"label": "Color", "in": "Fill"}, "color": TEAL,
                 "settle": 0.5, "late": True},
                # Off the swatch (take 1's pointer sat on it), onto the new colour.
                {"action": "move", "target": {"viewer": RIGHT_LOW}, "glide": 0.7,
                 "settle": 2.2},
            ],
        },
    ]


STORY = {
    "slug": "backgrounds",
    "format": "short",
    "pages": ["canvas/backgrounds", "canvas/picture-tab"],
    "media": [LEOPARD],
    "setup": setup,
    # FV-47's pins: the inspector at its default width, the timeline 200 pt, the small tracks.
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "BACKGROUNDS",
        "title": "Backgrounds",
        "subtitle": "Fill the sides of a portrait clip.",
    },
    "intro": "Backgrounds, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's backgrounds, in Frame Job."},
    "about": {
        "title": "Backgrounds in Frame Job",
        "description": "Backgrounds in Frame Job: a portrait phone clip on a landscape canvas, "
                       "its black sides filled by Clip ▸ Add Blurred Background, the blurred "
                       "copy playing the clip's own frames and its blur lowered in Filters, "
                       "then a solid colour behind instead, from Clip ▸ Add Background ▸ Solid "
                       "Color, recoloured in its Fill section. Footage: a snow leopard, the "
                       "owner's own.",
        "tags": ["Frame Job", "video editing", "background", "blurred background",
                 "vertical video", "portrait", "macOS"],
    },
}
