"""Markers and the range (road map "feature-videos", batch 2): markers added with M and the timeline
bar's bookmark button, named by a double-click on their flags, listed in the Document tab, jumped
between with Mark ▸ Previous Marker and Next Marker, then an in and out range marked with I and O
and played round with Loop. A short video.

The media are two of the owner's stock clips (their rows are in footage/CREDITS.md):
`S1-leopard-rocks.mov` (a snow leopard walking along rocks, portrait 1080 x 1920, HLG HDR, 31.4 s)
and `S1-bridge-b.mov` (the bridge, the sun and water, 3840 x 2160 SDR, 8 s). Both are video only.
The project is `new_project`'s blank 1920 x 1080, 30 fps SDR project, so the leopard is converted
to Rec. 709 (`hdr/dynamic-range`); nothing on screen or in the narration claims HDR. `setup` puts
the leopard's first 12 s on Track 1 at 0, scaled to fill the canvas's width and lowered so the rock
it walks along sits across the frame (the leopard is small in the top half of the portrait
frame), named Leopard; and S1-bridge-b's 4.2–7.2 s after it at 12 s, scaled 120 % of the fit and
moved so the canvas shows the left 83 % and the top 83 % of the frame, named Bridge. The owner's
rule keeps every person out of the picture: S1-bridge-b has hands holding phones at its bottom
left from 1.5 s to 3.5 s, the back of a head there at about 2 s, an arm at its left edge at 3.6 s,
and a hand holding a phone at its bottom right (x past 86 % of the width) from 4.4 s to its end;
the window and the crop leave all of them out. The timeline is 15 s long.

The beats follow the editor's own paths:
- A click on the ruler moves the playhead (`TimelineView.beginGesture`, `.ruler`). M is
  `addMarkerCommand` (`handleEditorCharacter`), one undo step "Add Marker" at the playhead; the
  timeline bar's bookmark button (`timelinebar.marker`, "Add Marker (M)") is the same command. A
  marker draws as an outline flag and a line on the ruler (`TimelineRulerView.drawMarkers`),
  red, named Marker 1, Marker 2.
- A double-click on a flag (`beginGesture`, `.marker` with two clicks) opens a field on the
  ruler 40 pt left of it with the name selected (`renameMarker`, `markerRenameFrame`); typing
  replaces it and Return saves it, one undo step "Rename Marker". The driver's `{"ruler"}` and
  `{"playhead"}` targets refuse a point with a marker on it, so the flag is named as a point of
  the ruler view (`timeline.ruler`, FV-20): its bounds run the whole content width from x 0, a
  time's x is `TimelineLayout.x(for:)` (the 132 pt header plus the time at the zoom), and after
  Fit (`TimelineView.fit`) the zoom is `(W − 156) / duration` and the content `W + 236` wide,
  where W is the timeline's visible width (`flag` below, W measured in the trial).
- The ruler draws no marker's name (`drawMarkers` draws the flag and its line, and no tooltip
  names it): once Return closes the field the name is seen only in the Document tab's Markers
  section, which lists each marker by time and name (`DocumentPane.markersSection`). The
  section is open by default but below the fold at this size (its rows from y 731 in a pane
  that ends at 647, the trial's layout), so the beat scrolls Appearance's header to the top; the
  scroll stops at the end of the pane with the list on screen. Its name field has no label or
  identifier a demo step can name, so the names are typed on the ruler.
- Mark ▸ Previous Marker and Next Marker are `stepMarker` (`AppDelegate+Menus`): playback
  pauses and the playhead moves to the marker.
- I and O are `setInPoint` and `setOutPoint` (`handleEditorCharacter`): with no range, I runs
  the range from the playhead to the end and O then ends it at the playhead. The range is shaded
  across the ruler and the lanes, and is no undo step.
- The toolbar's Loop (`toolbar.loop`, `toggleLoop`) is dimmed while off. Space plays
  (`playPause`); at the range's end, play starts again from its start, and playback wraps there
  (`Playback+Loop.swift`).

The layout is editor-tour's: 1600 x 900 pt recorded, the inspector and timeline pinned at the
app's own defaults in the argument domain as FV-47 pins them, so pane sizes cannot drift between
takes. Every app beat takes `"zoom": False`; the first two share a focus at 1.5, since a flag is
9 pt and the name field's text 11 pt. It centres on where the pointer rests on Track 1 between
steps, off each new flag and off the name field while a name is typed (take 1's pointer covered
both). Under it the captions keep their default place, which the zoom puts over the empty lane
below Track 1; the last two beats put them over the canvas's foot, as editor-tour does on this
layout.
"""

LEOPARD, BRIDGE = "S1-leopard-rocks.mov", "S1-bridge-b.mov"
TICKS = 600000
LEOPARD_END = 12.0       # the leopard's first 12 s, at 0
BRIDGE_IN, BRIDGE_LEN = 4.2, 3.0  # S1-bridge-b's 4.2-7.2 s, at 12 s
DURATION = LEOPARD_END + BRIDGE_LEN
MARKS = (4.0, 12.0)      # the two markers: the leopard on the rock, and the cut to the bridge
# Where the pointer rests on Track 1 (seconds) after M, after the bookmark button, and while each
# name is typed, so it never covers a new flag or the name field. The focus centres on these
# rests (min 4.0, max 11.0: 854 pt, between the bookmark button at 347 and the second name
# field's right end at 1357, both inside its 1067 pt).
REST_AFTER_M, REST_AFTER_BOOKMARK = 6.0, 9.5
REST_TYPING = {MARKS[0]: 4.0, MARKS[1]: 11.0}
RANGE = (10.0, 14.0)     # the range: the leopard's last 2 s and the bridge's first 2
# The leopard filled across the canvas's width (1080 -> 1920) and lowered so its source's 38 %
# line sits at the canvas's middle (the rock it walks along spans about 27-49 % of the height).
LEOPARD_VIDEO = {"scale": round(1920 / 1080, 4), "y": 410}
# The bridge at 120 % of its fit (0.5 -> 0.6, 2304 x 1296) and moved right and down so the canvas
# shows its left and top 83 %: the hand and phone at its bottom right are out of frame.
BRIDGE_VIDEO = {"scale": 0.6, "x": 192, "y": 108}

# The timeline's visible width in points, for the flags' points: the trial (2026-12-10) measured
# 96.267 pt a second after Fit, (1600 - 156) / 15, and its double-clicks landed on the flags
# (581.07 pt, the ruler click at 4 s's own x) and renamed both.
TIMELINE_WIDTH = 1600.0
HEADER = 132.0            # TimelineLayout.headerWidth (DS.trackHeaderWidth)
FIT_SLACK = 24.0          # TimelineLayout.fitZoom's breath
TRAILING_PAD = 260.0      # TimelineLayout.trailingPad

# Over the canvas's foot (editor-tour's placement on the same layout, 1080-line units from the
# frame's center): clear of the toolbar, the ruler, the timeline bar, the inspector and the Mark
# menu's chip. The first two beats, under the focus, keep the default place instead.
CAPTION = {"x": -185, "y": 129, "width": 1300}


def flag(seconds):
    """The marker's flag at `seconds`, as a point of the ruler view (after Fit)."""
    zoom = (TIMELINE_WIDTH - HEADER - FIT_SLACK) / DURATION
    content = HEADER + DURATION * zoom + TRAILING_PAD
    return {"id": "timeline.ruler", "at": [round((HEADER + seconds * zoom) / content, 5), 0.5]}


def setup(client, take):
    """The leopard's first 12 s then the bridge's 4.2-7.2 s on Track 1, framed and named."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    leopard = client.call_with("add_clip", {"project": project, "track": track,
                                            "media": take["media"][LEOPARD],
                                            "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": leopard,
                                  "to": int(LEOPARD_END * TICKS)})
    client.call_with("set_video", {"project": project, "clips": [leopard],
                                   "patch": LEOPARD_VIDEO})
    client.call_with("set_clip", {"project": project, "clips": [leopard],
                                  "patch": {"name": "Leopard"}})
    at = int(LEOPARD_END * TICKS)
    bridge = client.call_with("add_clip", {"project": project, "track": track,
                                           "media": take["media"][BRIDGE],
                                           "at": at})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": bridge,
                                  "to": at + int(BRIDGE_LEN * TICKS)})
    client.call_with("slip", {"project": project, "clip": bridge,
                              "delta": int(BRIDGE_IN * TICKS)})
    client.call_with("set_video", {"project": project, "clips": [bridge],
                                   "patch": BRIDGE_VIDEO})
    client.call_with("set_clip", {"project": project, "clips": [bridge],
                                  "patch": {"name": "Bridge"}})


def key(keys, text, settle=0.3):
    """A bare key, chipped (a bare key has no keycap)."""
    return {"action": "key", "keys": keys, "settle": settle,
            "chip": {"label": "KEY", "text": text}}


def rest(seconds, settle=0.2):
    """The pointer onto Track 1 at `seconds`, off the ruler."""
    return {"action": "move", "target": {"timeline": {"time": seconds, "track": 0}},
            "glide": 0.4, "settle": settle}


def name(seconds, text):
    """A double-click on the flag, the pointer off the field, the name typed over the selected
    one and held, and Return."""
    return [
        {"action": "click", "target": flag(seconds), "count": 2, "settle": 0.1},
        rest(REST_TYPING[seconds], settle=0.1),
        {"action": "type", "text": text, "rate": 9, "settle": 0.8},
        key("return", f"Return  ·  {text}", settle=1.0),
    ]


def beats():
    return [
        {
            "name": "Add markers",
            "zoom": False,
            # Zoomed on the ruler through this beat and the next: the flags and the name field
            # are small at the window's size. The caption keeps its default place, which the
            # zoom puts over the empty lane below Track 1 (take 1).
            "focus": {"scale": 1.5, "beats": 2, "on": "moves"},
            "say": "Move the playhead to a moment, and press M. A marker flags it on the ruler. "
                   "The bookmark button in the timeline bar adds one too.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.2},
                {"cue": "Move the playhead", "lead": 0.2},
                {"action": "click", "target": {"ruler": MARKS[0]}, "settle": 0.3},
                {"cue": "press M", "lead": 0.2},
                key("m", "M  ·  Add Marker", settle=0.2),
                # Off the new flag (take 1's pointer hid it).
                rest(REST_AFTER_M, settle=0.6),
                {"cue": "The bookmark button", "lead": 0.2},
                {"action": "click", "target": {"ruler": MARKS[1]}, "settle": 0.3},
                {"action": "click", "target": {"id": "timelinebar.marker"}, "settle": 0.3,
                 "chip": {"label": "TIMELINE BAR", "text": "Add Marker"}},
                rest(REST_AFTER_BOOKMARK, settle=1.4),
            ],
        },
        {
            "name": "Name them",
            "zoom": False,
            "say": "Double-click a marker's flag, type a name, and press Return.",
            "steps": [
                {"cue": "Double-click", "lead": 0.2},
                *name(MARKS[0], "Leopard"),
                *name(MARKS[1], "Bridge"),
            ],
        },
        {
            "name": "List and jump",
            "zoom": False,
            "caption": CAPTION,
            "say": "The Document tab lists every marker, with its name. Choose Mark, Previous "
                   "Marker, to jump back to a marker. Next Marker jumps forward.",
            "steps": [
                {"cue": "The Document tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Document"}, "settle": 0.3},
                # The Markers section sits below the fold, under Appearance: Appearance's header
                # scrolled to the top brings the list up (the scroll stops at the end).
                {"cue": "lists every marker", "lead": 0.2},
                {"action": "scroll", "target": {"section": "Appearance"}, "seconds": 0.6,
                 "settle": 0.2, "late": True},
                # Onto the list (the scroll leaves the pointer on Blending's pop-up).
                {"action": "move", "target": {"button": "Go"}, "glide": 0.5, "settle": 0.8,
                 "late": True},
                {"cue": "Previous", "lead": 0.3},
                {"action": "menu", "path": ["Mark", "Previous Marker"], "settle": 1.2},
                {"cue": "Next Marker", "lead": 0.3},
                {"action": "menu", "path": ["Mark", "Next Marker"], "settle": 1.8},
            ],
        },
        {
            "name": "Loop a range",
            "zoom": False,
            "caption": CAPTION,
            "say": "Press I where a passage starts, and O where it ends. Then turn on Loop, and "
                   "play. Playback goes round the range you marked.",
            "steps": [
                {"cue": "Press I", "lead": 0.2},
                {"action": "click", "target": {"ruler": RANGE[0]}, "settle": 0.2},
                key("i", "I  ·  Set In", settle=0.6),
                {"cue": "and O", "lead": 0.2},
                {"action": "click", "target": {"ruler": RANGE[1]}, "settle": 0.2},
                key("o", "O  ·  Set Out", settle=1.0),
                {"cue": "turn on Loop", "lead": 0.2},
                {"action": "click", "target": {"id": "toolbar.loop"}, "settle": 0.1,
                 "chip": {"label": "TOOLBAR", "text": "Loop  ·  on"}},
                # Off the button, so it reads as on, to the ruler past the range (take 1's
                # pointer sat on Loop through the play).
                {"action": "move", "target": {"ruler": 14.7}, "glide": 0.5, "settle": 0.1},
                {"cue": "and play", "lead": 0.2},
                key("space", "Space  ·  play", settle=0),
                # From the out point play starts at the in point: 10-14 s, round to 10 s, on to
                # about 12.8 s, so the cut back from the bridge to the leopard shows once.
                {"action": "wait", "seconds": 6.8},
                key("space", "Space  ·  stop", settle=1.2),
            ],
        },
    ]


STORY = {
    "slug": "markers-and-range",
    "format": "short",
    "pages": ["timeline/markers", "timeline/in-out-range", "timeline/loop",
              "timeline/move-the-playhead"],
    "media": [LEOPARD, BRIDGE],
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "300", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "1"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "TIMELINE",
        "title": "Markers and the range",
        "subtitle": "Flag moments, jump between them, and loop a passage.",
    },
    "intro": "Here's markers and the in and out range, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's markers and the range, in Frame Job."},
    "about": {
        "title": "Markers and the in and out range in Frame Job",
        "description": "Markers and the in and out range in Frame Job: M and the timeline bar's "
                       "bookmark button add a marker at the playhead, a double-click on its "
                       "flag names it, the Document tab lists every marker, Mark ▸ Previous "
                       "Marker and Next Marker jump between them, I and O mark a range, and "
                       "Loop plays round it. Footage: the owner's own clips.",
        "tags": ["Frame Job", "video editing", "markers", "in and out points", "loop playback",
                 "timeline", "macOS"],
    },
}
