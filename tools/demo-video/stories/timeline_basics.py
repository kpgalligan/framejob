"""Timeline basics (road map "feature-videos", batch 2): tracks and how they stack, the track
height's S, M and L, hiding and locking a track from its header, snapping and the Snap checkbox,
and zooming the timeline, with the view following the playhead and Fit Timeline. A short video on
the owner's stock clips.

The media are `S1-bridge-a.mov` (3840 x 2160 SDR), `S1-leopard-rocks.mov` and
`S1-leopard-trees.mov` (portrait, HLG) and `S1-pigeon.mov` (portrait 668 x 1920, HLG), the owner's
own, already in footage/CREDITS.md. `S1-bridge-b.mov` is not used: a hand with a phone sits in its
bottom right corner from 4.3 s to its end, an arm crosses it at 2-4 s and the back of a person's
head at 1.6-2.3 s (looked at, 2026-12-10). The leopard-rocks clip's 1-11 s, the leopard-trees
clip's 15.6-26.6 s (forest, then the leopard on a rock from about 17 s) and the pigeon's deck
show no one. The leopard-trees clip is used from 15.6 s to 26.6 s because its filmstrip on the
timeline draws no frames for about its 13-15 s (the trial of 2026-12-10) and its 26.9-27.6 s
(take 1), dark bands that every timeline shot showed. The
project is `new_project`'s 1920 x 1080 at 30 fps, SDR, so the HLG clips show converted; nothing
on screen or in the narration says HDR.

`setup` makes three tracks: Track 1 (the back) holds Bridge (the bridge, 0-4 s, filling the
canvas); Track 2 holds Leopard (0-10 s, fitted, 420 px left of centre) and Trees (11.4-22.4 s,
fitted, centred), with a 1.4 s gap between them for the snapping beat; Track 3 (the front) holds
Pigeon (0-4.1 s, fitted, 500 px right of centre). At the playhead's 0 the preview shows the
leopard and the pigeon in front of the bridge.

The beats follow the editor's own paths:
- The timeline bar's S, M and L are one `OptionSegmentedControl` (`TimelineBar.build`,
  `timelinebar.trackheight`, three equal cells, clicked at 1/6 and 5/6 of its width):
  `EditorViewController.applyTrackHeight` sets `TimelineView.trackHeightIndex`, whose `didSet`
  rebuilds the layout (`TimelineLayout.rowHeights`: a picture row 54, 84 or 116 pt). It writes
  `FrameJobTimelineTrackHeight` to the take's own copy's domain, never the owner's, and makes no
  undo step. View ▸ Timeline Track Height is not used.
- A track header's eye and padlock are drawn by `TimelineHeaderView` (`buttonRect`: 17 pt boxes
  from x 6, 20 pt apart, at the row's foot) and pressed through `TimelineContentView.hit(at:)`'s
  `.headerButton`, `toggleHeader`: one `set_track` step each, "Hide Track" and "Lock Track". A
  hidden track's picture leaves the preview; a locked track is hatched, and a press on its clip
  begins no drag (`beginClipDrag` returns at once), so the dragged Pigeon stays put. The switches
  are drawn, not views, so a step reaches them as a point of `timeline.headers` (FV-20): the
  header column's height is the content's (rows past the pane) or the pane's, whichever is
  taller, so the points are fixed only while the rows overflow. At L three picture rows are 384
  pt of content, taller than any pane this layout gets, so the column is 362 pt and the points
  below are exact; the hide and lock beat therefore comes after the height beat leaves the
  tracks at L.
- A clip drag snaps (`makeSnapper`, `TimelineLayout.snapSlop` 8 pt) the earliest dragged clip's
  start to the edges near it, drawing a 1 pt line at the target (`drawOverlays`, `DS.snapGuide`);
  Trees is dragged left until its start is 0.12 s past Leopard's end, so it catches 10 s, one undo
  step. The Snap checkbox is an `OptionCheckboxControl` ("Snap", `TimelineBar.build`): its click
  is `EditorViewController.toggleSnapping`, the take copy's `FrameJobSnappingEnabled`, no undo
  step. View ▸ Snapping is not used.
- The zoom slider (`timelinebar.zoom`, `TimelineView.zoomSliderChanged`) zooms on a log scale
  (0.35 to 4000 pt a second) about the middle of the view; 0.78 is about 510 pt a second. The
  ruler click puts the playhead in view, Space plays (`handleEditorCharacter`), and
  `TimelineView.revealPlayhead` moves the view when the playhead comes within 24 pt of its edge.
  Fit Timeline (`timelinebar.fit`, `EditorViewController.fitTimeline`) fits the project across
  the pane and scrolls to its start.

Left out: scrolling the timeline by hand (the driver's `scroll` moves a view only vertically, to a
target's top, so a two-finger scroll along the timeline cannot be posted; the view following the
playhead is shown instead), zooming about the pointer (a pinch or a modified scroll), and adding,
renaming and reordering tracks (`timeline/manage-tracks`), for length.

Every app beat takes `"zoom": False`. The snapping beat's `focus` (1.6x on its drag) makes the
snap line and the catch readable. The timeline is asked for 400 pt, which the window's resize
scales down (FV3e), so three Medium rows fit and three Large ones overflow. Captions sit over the
canvas's foot, clear of the timeline, which every beat is about.
"""

TICKS = 600000
BRIDGE, LEOPARD, TREES, PIGEON = ("S1-bridge-a.mov", "S1-leopard-rocks.mov",
                                  "S1-leopard-trees.mov", "S1-pigeon.mov")
LEOPARD_END = 10.0     # seconds: Leopard's end on Track 2, the edge Trees catches
TREES_START = 11.4     # Trees' start before the drag; after it Trees ends at 21 s, the project's
#                        end, which sets where the zoom slider's view lands (see "Zoom and follow")
ZOOM = 42.0            # points a second: the window's zoom until Fit Timeline
SNAP_PAST = 0.12       # Trees is let go with its start this far past Leopard's end
# Header points (fractions of `timeline.headers`, 132 pt wide and 362 pt tall at L): the eye's
# and the padlock's centres, x 14.5 and 54.5; Track 3's row (the top) at y 109.5, Track 2's at
# 227.5 (rows 118 pt apart, the switches 97 pt below a row's top, the column 22 pt below the
# content's top, the first row 4 pt below the ruler).
EYE_X, LOCK_X = 14.5 / 132, 54.5 / 132
TRACK3_Y, TRACK2_Y = 109.5 / 362, 227.5 / 362
# Centred on the canvas (frame x 296-1254, y 82-620 in the trial) and over its foot, clear of
# the timeline bar (from frame y 677) and the inspector (from x 1552): one line spans y 506-594.
CAPTION = {"x": -185, "y": 10, "width": 1300}


def setup(client, take):
    """Bridge on Track 1; Leopard and Trees on a new Track 2; Pigeon on a new Track 3; each
    trimmed, placed and named."""
    project = take["project"]

    def call(tool, arguments):
        return client.call_with(tool, dict(arguments, project=project))

    def place(track, media, source_in, source_out, at, name, x):
        """The media's source_in..source_out (seconds; None to its end) at `at` on `track`, `x`
        px off centre."""
        clip = call("add_clip", {"track": track, "media": take["media"][media],
                                 "at": 60 * TICKS})["new_clips"][0]
        if source_in:
            call("trim_start", {"clip": clip, "to": int((60 + source_in) * TICKS)})
        if source_out is not None:
            call("trim_end", {"clip": clip, "to": int((60 + source_out) * TICKS)})
        call("move_clip", {"clips": [clip], "delta": int((at - 60 - source_in) * TICKS)})
        call("set_clip", {"clips": [clip], "patch": {"name": name}})
        if x:
            call("set_video", {"clips": [clip], "patch": {"x": x}})
        return clip

    back = call("get_project", {})["project"]["tracks"][0]["id"]
    middle = call("add_track", {"name": "Track 2"})["new_tracks"][0]
    front = call("add_track", {"name": "Track 3"})["new_tracks"][0]
    place(back, BRIDGE, 0, None, 0, "Bridge", 0)
    place(middle, LEOPARD, 1.0, 1.0 + LEOPARD_END, 0, "Leopard", -420)
    place(middle, TREES, 15.6, 26.6, TREES_START, "Trees", 0)
    place(front, PIGEON, 0, None, 0, "Pigeon", 500)


def header(x, y, settle, chip=None):
    """A click on a header switch: a point of the header column (see EYE_X)."""
    step = {"action": "click", "target": {"id": "timeline.headers", "at": [round(x, 4),
                                                                          round(y, 4)]},
            "settle": settle}
    if chip:
        step["chip"] = chip
    return step


def key(keys, text, settle=0.3):
    """A bare key, chipped (it has no keycap)."""
    return {"action": "key", "keys": keys, "settle": settle,
            "chip": {"label": "KEY", "text": text}}


def beats():
    return [
        {
            "name": "Tracks",
            "zoom": False,
            "caption": CAPTION,
            "say": "Clips sit on tracks, and the top track draws in front. Click S, and the "
                   "tracks get smaller. Click L, and they grow.",
            "steps": [
                {"action": "wait", "seconds": 0.3},
                {"cue": "Clips sit", "lead": 0.2},
                {"action": "move", "target": {"clip": "Leopard", "at": 0.3}, "glide": 0.7,
                 "settle": 0.2},
                {"cue": "the top track", "lead": 0.2},
                {"action": "move", "target": {"clip": "Pigeon", "at": 0.5}, "glide": 0.5,
                 "settle": 0.2},
                {"cue": "Click S", "lead": 0.3},
                {"action": "click", "target": {"id": "timelinebar.trackheight",
                                               "at": [0.1667, 0.5]}, "settle": 2.0,
                 "chip": {"label": "TRACK HEIGHT", "text": "S  ·  Small"}},
                {"cue": "Click L", "lead": 0.3},
                {"action": "click", "target": {"id": "timelinebar.trackheight",
                                               "at": [0.8333, 0.5]}, "settle": 2.0,
                 "chip": {"label": "TRACK HEIGHT", "text": "L  ·  Large"}},
            ],
        },
        {
            "name": "Hide and lock",
            "zoom": False,
            "caption": CAPTION,
            "say": "Click a track's eye to hide its picture, and again to show it. Click a "
                   "padlock to lock that track: its clips won't move.",
            "steps": [
                {"cue": "Click a track's eye", "lead": 0.3},
                header(EYE_X, TRACK2_Y, 2.0, chip={"label": "TRACK 2", "text": "Hide Video"}),
                {"cue": "and again", "lead": 0.2},
                header(EYE_X, TRACK2_Y, 0.8),
                {"cue": "Click a padlock", "lead": 0.3},
                header(LOCK_X, TRACK3_Y, 0.6, chip={"label": "TRACK 3", "text": "Lock Track"}),
                {"cue": "its clips won't move", "lead": 0.3},
                {"action": "drag", "from": {"clip": "Pigeon", "at": 0.5}, "by": [80, 0],
                 "seconds": 1.0, "settle": 1.6},
            ],
        },
        {
            "name": "Snapping",
            "zoom": False,
            "focus": {"scale": 1.6, "beats": 1},
            "caption": CAPTION,
            "say": "Snap is on, so a dragged clip catches the edges near it. Untick Snap to "
                   "turn it off.",
            "steps": [
                {"cue": "a dragged clip", "lead": 0.3},
                {"action": "drag", "from": {"clip": "Trees", "at": 0.3},
                 "by": [round(-(TREES_START - LEOPARD_END - SNAP_PAST) * ZOOM, 1), 0],
                 "seconds": 2.0, "settle": 1.2},
                {"cue": "Untick Snap", "lead": 0.3},
                {"action": "click", "target": {"button": "Snap"}, "settle": 0.5},
                # Off the checkbox, so its empty box and its label both show (take 1's pointer
                # rested on the label).
                {"action": "move", "target": {"clip": "Trees", "at": 0.6}, "glide": 0.5,
                 "settle": 1.5},
            ],
        },
        {
            "name": "Zoom and follow",
            "zoom": False,
            "caption": CAPTION,
            "say": "Drag the zoom slider to get closer. As it plays, the timeline scrolls to keep "
                   "the playhead in view. Fit Timeline shows the whole project.",
            "steps": [
                {"cue": "Drag the zoom", "lead": 0.3},
                {"action": "slide", "target": {"id": "timelinebar.zoom"}, "value": 0.78,
                 "seconds": 1.2, "settle": 0.5},
                {"cue": "As it plays", "lead": 0.3},
                # The slide's anchor drifts while the content is narrower than the pane (`setZoom`
                # clamps its scroll), so the zoomed view of the 21 s project is about 10.3-13.2 s,
                # not about the pane's middle (the trial; take 1): 11 s is inside it, and the play
                # reaches its edge in about 2.1 s.
                {"action": "click", "target": {"ruler": 11.0}, "settle": 0.2},
                key("space", "Space  ·  play", settle=0),
                {"action": "wait", "seconds": 2.8},
                key("space", "Space  ·  stop", settle=0.3),
                {"cue": "Fit Timeline", "lead": 0.3},
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 2.6,
                 "chip": {"label": "TIMELINE BAR", "text": "Fit Timeline"}},
            ],
        },
    ]


STORY = {
    "slug": "timeline-basics",
    "format": "short",
    "pages": ["timeline/tracks", "timeline/track-height", "timeline/hide-and-lock-tracks",
              "timeline/zoom-and-scroll", "timeline/snapping", "timeline/manage-tracks"],
    "media": [BRIDGE, LEOPARD, TREES, PIGEON],
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "400", "-FrameJobInspectorWidth", "304"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "THE TIMELINE",
        "title": "Timeline basics",
        "subtitle": "Tracks, their height, hiding and locking, snapping and zoom.",
    },
    "intro": "Here's the timeline, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's the timeline, in Frame Job."},
    "about": {
        "title": "Timeline basics in Frame Job",
        "description": "The timeline in Frame Job: clips on tracks, the top track in front; the "
                       "timeline bar's S, M and L track heights; a track's eye hiding its "
                       "picture and its padlock locking its clips; a dragged clip snapping to "
                       "the edge near it, and the Snap checkbox; the zoom slider, the view "
                       "following the playhead as it plays, and Fit Timeline. Footage: the "
                       "owner's own clips.",
        "tags": ["Frame Job", "video editing", "timeline", "tracks", "track height", "snapping",
                 "zoom", "macOS"],
    },
}
