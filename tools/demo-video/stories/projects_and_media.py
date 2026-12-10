"""Projects and media (road map "feature-videos", batch 2): the Document tab's canvas size and
frame rate, the Media tab's files and Consolidate…, and a new project from a range. A short
video on the owner's stock clips.

The media are `S1-leopard-rocks.mov` (portrait 1080 x 1920, HLG), `S1-pigeon.mov` (portrait
668 x 1920, HLG) and `S1-bridge-a.mov` (3840 x 2160 SDR), the owner's own, already in
footage/CREDITS.md. `S1-bridge-b.mov` is not used: the back of a person's head shows in it at
1.6-2.3 s (the editor-tour video's finding). The leopard's first 8 s show no one; the pigeon's
deck carries the filmer's shadow, and no face (every half second looked at, 2026-12-10). `setup`
places the leopard at 0 trimmed to 8 s, the
pigeon after it, and the bridge after that, names the clips Leopard, Pigeon and Bridge, and sets
the two portrait clips to 100 % (`set_video {scale: 1}`): Fit new clips to canvas starts a clip
bigger than the canvas at Fit scale, and a portrait clip fitted into the landscape canvas would
stay that small when the canvas turns tall (clips keep their scale and their distance from the
centre, `projects/canvas-size`). At 100 % the leopard shows its middle square in the landscape
canvas and fills the vertical one. The project is `new_project`'s 1920 x 1080 at 30 fps, SDR, so
the HLG clips show converted; nothing on screen or in the narration says HDR.

The beats follow the editor's own paths:
- The inspector's Document tab is `DocumentPane`. Its Canvas section's Preset is an
  `OptionPopupControl` (`canvasSection`): a preset writes one `set_canvas {width, height,
  rescale_clips}` step, "Canvas Size", with Resize clips proportionally off (its default), so
  each clip keeps its scale. The Document section's Resolution row reads the new size.
- The Frame Rate section's Rate is an `OptionPopupControl` (`rateSection`) over `Fps.common`
  ("24", "23.976", "25", "30", "29.97", "50", "60", Match First Clip, Custom): "24" writes one
  `set_canvas {fps: [24, 1]}` step, "Frame Rate", which moves every clip, action and marker onto
  the new grid. The Document section's Frame rate row reads "24 fps".
- The Media tab is `MediaPane`: a row per file with its facts line (duration, size, rate), and
  the footer's Consolidate… (`EditorViewController.consolidateMediaCommand`). The take's project
  is saved, so it goes straight to `ConsolidateProgressSheetController` ("Consolidating Media"),
  which copies every file in the media list into the package's `media` folder on a background
  queue and ends on "Copied 3 files (… MB) into the package." with Show in Finder and Close; the
  edit is one step, "Consolidate Media". The sheet shows a count, a size and a file's name, never
  a path. Close (its Cancel, retitled) dismisses it; Show in Finder is never pressed.
- I and O (`handleEditorCharacter`, Mark ▸ Set In and Set Out) set the range at the playhead,
  each after a click on the ruler. File ▸ New Project from Range… is
  `EditorViewController.newProjectFromRange`: no sheet; `ProjectDocument.derived(…)` opens the
  range as a new untitled, edited project "<name> (range)" in its own window
  (`EditorWindowController`, sized from its canvas and centred), and the source project gets no
  undo step. That window is not the run's: a step that posts an event re-activates the prepared
  window (FV-4), and in the trial of 2026-12-10 a plain `wait` after the menu brought the source
  window back over the new one. So the beat ends on a `place` (it posts nothing), which lowers
  the new window 75 pt so its title bar, "projects-and-media (range)", and toolbar are inside
  the recorded content, and holds there. Its timeline shows the range's two pieces from 0.

Relinking is left out: both of its doors (the Missing media sheet's Locate…, a Media row's
Relink…) put up the system open panel, "Choose the file for …", which shows the person's folders
and which the driver answers ahead only for File ▸ Open… (FV-9); and the Missing media sheet
lists each missing file's old path.

Every app beat takes `"zoom": False`. The frame-rate beat's `focus` (1.4x, centred between the
Rate pop-up's rest and the Document section's head, where the pointer goes on "the project
runs") makes the pop-up and the Document section's Frame rate row readable; every other result
reads on the canvas, in the Media list or in the sheet. The layout is pinned at the app's
defaults in the argument domain (FV-47's pins: timeline 300, inspector 304, track height M).
Captions sit at the default foot, over the timeline's clips, which no line before the last
names; the frame-rate beat's are moved left, clear of the zoomed inspector; the last beat's sit
in the preview's empty left well, clear of the new window's track.
"""

TICKS = 600000
LEOPARD, PIGEON, BRIDGE = "S1-leopard-rocks.mov", "S1-pigeon.mov", "S1-bridge-a.mov"
LEOPARD_SECONDS = 8
RANGE = (5, 11)  # seconds: the leopard's last 3 s and the pigeon's first 3 s
# The new project's window: "<the take's project> (range)". It is 1384 x 954 pt (a vertical
# canvas's 1080 + 304 wide; its height clamped to 85 % of the screen), centred by AppKit; at
# [0.0675, 0] of the 1600 x 900 content it keeps its x (centred too) and its top meets the
# content's, so only its timeline's empty foot (54 pt) is below the recording.
NEW_WINDOW = "projects-and-media (range)"
NEW_WINDOW_AT = [0.0675, 0.0]
# Over the preview's left well (1080-line units from the frame's centre), which is empty in both
# windows once the canvas is vertical: the default bar (y 906-994) would cover the new window's
# Track 1, which its line shows.
RANGE_CAPTION = {"x": -615, "y": -100, "width": 440}
# Under the zoomed canvas, clear of the inspector, which the 1.4x focus puts from x 1404 of the
# 1920-wide frame: centred there, take 2's bar (x 421-1498) hid the "Du" of Frame Rate's
# Duration row.
RATE_CAPTION = {"x": -258}


def setup(client, take):
    """The leopard at 0 trimmed to 8 s, the pigeon after it, the bridge after that; the two
    portrait clips at 100 %; the clips named."""
    project = take["project"]

    def call(tool, arguments):
        return client.call_with(tool, dict(arguments, project=project))

    track = call("get_project", {})["project"]["tracks"][0]["id"]
    leopard = call("add_clip", {"track": track, "media": take["media"][LEOPARD],
                                "at": 0})["new_clips"][0]
    call("trim_end", {"clip": leopard, "to": LEOPARD_SECONDS * TICKS})
    pigeon = call("add_clip", {"track": track, "media": take["media"][PIGEON],
                               "at": LEOPARD_SECONDS * TICKS})["new_clips"][0]
    clips = {c["id"]: c for c in call("get_project", {})["project"]["clips"]}
    after = clips[pigeon]["start"] + clips[pigeon]["duration"]
    bridge = call("add_clip", {"track": track, "media": take["media"][BRIDGE],
                               "at": after})["new_clips"][0]
    call("set_video", {"clips": [leopard, pigeon], "patch": {"scale": 1.0}})
    for clip, name in ((leopard, "Leopard"), (pigeon, "Pigeon"), (bridge, "Bridge")):
        call("set_clip", {"clips": [clip], "patch": {"name": name}})


def key(keys, text, settle=0.4):
    """A bare key, chipped (it has no keycap)."""
    return {"action": "key", "keys": keys, "settle": settle,
            "chip": {"label": "KEY", "text": text}}


def beats():
    return [
        {
            "name": "The canvas",
            "zoom": False,
            "say": "The Document tab holds settings for the whole project. Choose Vertical from "
                   "Preset, and the canvas turns tall.",
            "steps": [
                {"action": "wait", "seconds": 0.3},
                {"cue": "The Document tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Document"}, "settle": 0.4},
                {"cue": "Choose Vertical", "lead": 0.3},
                {"action": "choose", "target": {"label": "Preset", "in": "Canvas"},
                 "item": "Vertical · 1080 × 1920", "settle": 2.0, "late": True},
            ],
        },
        {
            "name": "The frame rate",
            "zoom": False,
            # Centred between the Rate pop-up and the Document section's head, so the 1.4x
            # zoom holds the whole canvas, the Frame rate row and Rate (take 1, at 1.5x on Rate
            # alone, cut the canvas and left the Frame rate row above the frame).
            "focus": {"scale": 1.4, "beats": 1, "on": "moves"},
            "caption": RATE_CAPTION,
            "say": "Rate sets the frame rate every edit lands on. Choose 24, and the project "
                   "runs at 24 frames a second.",
            "steps": [
                {"cue": "Rate", "lead": 0.2},
                {"action": "move", "target": {"label": "Rate", "in": "Frame Rate"},
                 "glide": 0.6, "settle": 0.2, "late": True},
                {"cue": "Choose 24", "lead": 0.3},
                {"action": "choose", "target": {"label": "Rate", "in": "Frame Rate"},
                 "item": "24", "settle": 0.5, "late": True},
                # Up to the Document section, whose Frame rate row now reads 24 fps.
                {"cue": "the project runs", "lead": 0.2},
                {"action": "move", "target": {"section": "doc.summary"}, "glide": 0.7,
                 "settle": 1.6, "late": True},
            ],
        },
        {
            "name": "The Media tab",
            "zoom": False,
            "say": "The Media tab lists the project's files. A project points at them where "
                   "they are, and Consolidate copies them all into its package.",
            "steps": [
                {"cue": "The Media tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Media"}, "settle": 0.4},
                {"cue": "Consolidate", "lead": 0.2},
                {"action": "click", "target": {"button": "Consolidate…"}, "settle": 0.3,
                 "late": True},
                {"action": "wait", "until": {"button": "Close"}, "timeout": 30, "settle": 2.4,
                 "late": True},
                {"action": "click", "target": {"button": "Close"}, "settle": 0.3, "late": True},
                {"action": "wait", "until": "no-sheet", "timeout": 5, "settle": 0.8},
            ],
        },
        {
            "name": "A range as a project",
            "zoom": False,
            "caption": RANGE_CAPTION,
            "say": "Mark a range with I and O, then choose File, New Project from Range. That "
                   "stretch opens as a project of its own.",
            "steps": [
                {"cue": "Mark a range", "lead": 0.2},
                {"action": "click", "target": {"ruler": RANGE[0]}, "settle": 0.2},
                key("i", "I  ·  set in"),
                {"action": "click", "target": {"ruler": RANGE[1]}, "settle": 0.2},
                key("o", "O  ·  set out", settle=0.3),
                {"cue": "then choose File", "lead": 0.3},
                {"action": "menu", "path": ["File", "New Project from Range…"], "settle": 0},
                # The new window is not the run's, so no step after it may post an event (a wait
                # did, and the run brought the source window back over it: the trial). `place`
                # posts nothing: it lowers the window AppKit centred on the screen by 75 pt, so
                # its title bar and toolbar sit inside the recorded content, and holds it there.
                {"action": "place", "window": NEW_WINDOW, "at": NEW_WINDOW_AT, "settle": 2.8,
                 "late": True},
            ],
        },
    ]


STORY = {
    "slug": "projects-and-media",
    "format": "short",
    "pages": ["projects/document-tab", "projects/canvas-size", "projects/frame-rate",
              "projects/media-tab", "projects/consolidate-media",
              "projects/new-project-from-range"],
    "media": [LEOPARD, PIGEON, BRIDGE],
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "300", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "1"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "PROJECTS",
        "title": "Projects and media",
        "subtitle": "The canvas, the frame rate, your files, and a project from a range.",
    },
    "intro": "Projects and media, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's projects and media, in Frame Job."},
    "about": {
        "title": "Projects and media in Frame Job",
        "description": "A project's own settings and its files in Frame Job: the Document tab's "
                       "Canvas Preset set to Vertical, the frame rate set to 24 fps, the Media "
                       "tab's list of files and Consolidate…, which copies them into the "
                       "project's package, and a range marked with I and O opened as a new "
                       "project with File ▸ New Project from Range…. Footage: the owner's own "
                       "clips.",
        "tags": ["Frame Job", "video editing", "projects", "canvas size", "frame rate",
                 "media", "consolidate", "macOS"],
    },
}
