"""A tour of the editor (road map "feature-videos", batch 2): where a project starts, the
editor window's parts, the Media tab's files placed on tracks, the preview and playing, the
inspector's five tabs, and the export sheet opened and closed. A long video.

The media are three of the owner's stock clips (their rows are in footage/CREDITS.md):
`S1-bridge-a.mov` (a suspension bridge's underside sweeping past, 3840 x 2160 SDR, 4 s),
`S1-bridge-b.mov` (the bridge, the sun and water, 3840 x 2160 SDR, 8 s) and
`S1-leopard-rocks.mov` (a snow leopard walking along rocks, portrait 1080 x 1920, HLG HDR,
31.4 s). All three are video only. The owner's rule keeps every person out of the picture:
S1-bridge-b has hands holding a phone at its bottom left from 1.5 s and the back of a head there
from about 1.6 s to 2.3 s (the trial's still at 5.9 s showed it), so the take plays from 1 s to
about 4.5 s, S1-bridge-b's first half second, and leaves the playhead there. The project is `new_project`'s blank 1920 x 1080, 30 fps
SDR project (site: `projects/start-a-project`, `hdr/dynamic-range`: a new project starts as SDR,
so the leopard is converted to Rec. 709 with its highlights rolled off; nothing on screen or in
the narration claims HDR). The take imports the three files (FV-26) and `setup` places
nothing: the project opens with its media in the Media tab and an empty timeline.

What a take cannot show, and how the video tells it instead:
- The Welcome window (`WelcomeWindowController`) is shown only when Frame Job starts with
  nothing to open, or on a Dock click with no window open, and it closes itself when a project
  window comes up. A take always opens its project before `demo_prepare` sizes that project's
  window, and the cut is cropped to that window's content (FV-23), so the Welcome window can
  never be recorded. The first explainer names its three buttons on a card instead, from
  `projects/welcome-window` and `projects/start-a-project`; the line says what each does, not
  that the person is seeing the window.
- Add Media… (File ▸ Add Media…, ⇧⌘I, or the Media tab's button) puts up the system open
  panel, which shows the person's own folders, and the driver's open answered ahead serves only
  File ▸ Open… (`ProjectDocumentController`, FV-9), which opens a new project window. A Finder
  drop onto the Media tab needs the Finder. So the files are imported as set-up, and the Media
  beat points at Add Media… without pressing it.

The beats follow the editor's own paths:
- A tab of the inspector's strip (`PanelTabsView`) is `InspectorViewController.tabPicked`.
  With nothing selected the Clip tab reads "Select a clip to edit its properties."
- A drag from a Media tab row (`MediaRowView`) is drawn, not posted (FV-17), and lands as the
  pane's own drop (`MediaPane.drop`): on a track at the pointer's time
  (`TimelineView.mediaDropTarget`, a plain drop, no snapping), or on the canvas
  (`PreviewCanvasView`'s drop), which adds the file at the playhead on a new track at the
  front. Each is one undo step, Add Clip; Fit new clips to canvas is on by default, so the 4K
  bridges fit the canvas and the portrait leopard fits its height, in front of the bridges.
  The second bridge is dropped at 4 s, where the first ends, so the two do not overlap and no
  Cross Dissolve is made.
- A click on the ruler moves the playhead (`TimelineContentView`'s ruler band); Space plays and
  stops (`handleEditorCharacter`).
- A click on a clip selects it and moves the inspector to the Clip tab
  (`getting-started/inspector`, "Selection follows to the Clip tab"); a movie clip's sub-tabs
  are Picture, Color and Clip, with no Sound for a file with no sound.
- The Document tab's sections are Document, Canvas, Frame Rate, Appearance and Markers
  (`DocumentPane`). The Transcript tab lists each clip that gives no words with its reason
  (`captions/transcript-tab`, "Clips with no words"): these files have no audio track. The
  take's copy is lent no Anthropic key, so the Assistant tab reads "Add your Anthropic API key
  in Settings to use the assistant." (`AssistantView.noKeyText`) over its Open Settings…
  button, which the pointer rests on, unpressed, as the line names the key; no turn is sent.
- The toolbar's Export… (`AccentButton`, `EditorViewController.exportProject`) pauses and puts
  up `ExportSheetController`; its Cancel closes it and writes nothing.

The captions sit over the canvas's foot, clear of the toolbar, the timeline and the
inspector each line names, and the Export beat's to the left of the sheet, clear of its Cancel.

The layout: 1600 x 900 pt recorded (the export sheet is 807 pt tall, #649), the inspector and
timeline pinned at the app's own defaults in the argument domain as FV-47 pins them, so pane
sizes cannot drift between takes. Every app beat takes `"zoom": False`: a tour's point is the
whole window, and auto zoom would chase the pointer into one corner.
"""

BRIDGE_A, BRIDGE_B, LEOPARD = "S1-bridge-a.mov", "S1-bridge-b.mov", "S1-leopard-rocks.mov"
# Over the canvas's foot (1080-line units from the frame's center): the canvas well spans x
# 206-1344 and y 80-721 of the 1920 x 1080 cut and the preview's grey well reaches x 1550, so
# the bar stays clear of the timeline bar (779), the ruler, both tracks and the inspector, which
# the lines name (the trial of 2026-12-10). 1300 wide, so no line leaves one word on a second
# line (take 1's "front.").
CAPTION = {"x": -185, "y": 129, "width": 1300}
# Left of the export sheet, which spans x 672-1248 and y 36-1004 with Cancel at y 944-978: the
# default bar (y 906-994) would cover the Cancel the line names.
EXPORT_CAPTION = {"x": -624, "y": 0, "width": 600}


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
            "name": "The editor",
            "zoom": False,
            "caption": CAPTION,
            "say": "A project opens in the editor: the toolbar, the preview, the inspector, and "
                   "the timeline.",
            "steps": [
                {"action": "wait", "seconds": 0.3},
                {"cue": "the toolbar", "lead": 0.2},
                {"action": "move", "target": {"id": "toolbar.timecode"}, "glide": 0.6,
                 "settle": 0.1},
                {"cue": "the preview", "lead": 0.2},
                {"action": "move", "target": {"viewer": [960, 540]}, "glide": 0.6,
                 "settle": 0.1},
                {"cue": "the inspector", "lead": 0.2},
                {"action": "move", "target": {"tab": "Clip"}, "glide": 0.6, "settle": 0.1},
                {"cue": "the timeline", "lead": 0.2},
                {"action": "move", "target": {"timeline": {"time": 6, "track": 0}},
                 "glide": 0.6, "settle": 1.2},
            ],
        },
        {
            "name": "The Media tab",
            "zoom": False,
            "caption": CAPTION,
            "say": "The Media tab lists the project's files. Add Media, at its top, brings in "
                   "more.",
            "steps": [
                {"cue": "The Media tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Media"}, "settle": 0.4},
                {"cue": "Add Media", "lead": 0.2},
                {"action": "move", "target": {"button": "Add Media…"}, "glide": 0.6,
                 "settle": 1.6, "late": True},
            ],
        },
        {
            "name": "Clips on a track",
            "zoom": False,
            "caption": CAPTION,
            "say": "Drag a file onto a track, and it lands as a clip. The next one goes after "
                   "it.",
            "steps": [
                {"cue": "Drag a file", "lead": 0.2},
                {"action": "drag", "from": {"media": BRIDGE_A},
                 "to": {"timeline": {"time": 0.01, "track": 0}}, "seconds": 1.3,
                 "settle": 0.4, "late": True},
                {"cue": "The next one", "lead": 0.2},
                {"action": "drag", "from": {"media": BRIDGE_B},
                 "to": {"timeline": {"time": 4.0, "track": 0}}, "seconds": 1.3,
                 "settle": 1.2, "late": True},
            ],
        },
        {
            "name": "A track in front",
            "zoom": False,
            "caption": CAPTION,
            "say": "Drop one on the preview, and it lands on a new track, in front.",
            "steps": [
                {"cue": "Drop one", "lead": 0.2},
                {"action": "drag", "from": {"media": LEOPARD},
                 "to": {"viewer": [960, 540]}, "seconds": 1.3, "settle": 1.6, "late": True},
            ],
        },
        {
            "name": "The preview",
            "zoom": False,
            "caption": CAPTION,
            "say": "The preview shows the frame under the playhead. Click the ruler to move it, "
                   "and press Space to play.",
            "steps": [
                {"cue": "Click the ruler", "lead": 0.2},
                {"action": "click", "target": {"ruler": 1}, "settle": 0.3},
                {"cue": "press Space", "lead": 0.3},
                # From 1 s across the cut at 4 s, stopping about 4.5 s: S1-bridge-b's first
                # 1.4 s only (hands, then the back of a head, come in at its bottom left from
                # 1.5 s; the owner's rule keeps every person out). The playhead stays there for
                # the rest of the take.
                *play(3.2, settle=1.0),
            ],
        },
        {
            "name": "The Clip tab",
            "zoom": False,
            "caption": CAPTION,
            "say": "Click a clip, and the Clip tab shows its settings. Its sub-tabs are Picture, "
                   "Color and Clip.",
            "steps": [
                {"cue": "Click a clip", "lead": 0.2},
                {"action": "click", "target": {"clip": LEOPARD, "at": 0.3}, "settle": 0.3,
                 "late": True},
                {"cue": "Color", "lead": 0.2},
                {"action": "click", "target": {"inspector": "Clip/Color"}, "settle": 1.4,
                 "late": True},
            ],
        },
        {
            "name": "The Document tab",
            "zoom": False,
            "caption": CAPTION,
            "say": "The Document tab holds the project's own settings: its canvas, frame rate "
                   "and appearance.",
            "steps": [
                {"cue": "The Document tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Document"}, "settle": 1.6},
            ],
        },
        {
            "name": "Transcript and Assistant",
            "zoom": False,
            "caption": CAPTION,
            "say": "Transcript shows the timeline's spoken words; these clips have no sound. "
                   "The Assistant is a conversation that edits the project, with your own "
                   "Anthropic key.",
            "steps": [
                {"cue": "Transcript", "lead": 0.2},
                {"action": "click", "target": {"tab": "Transcript"}, "settle": 0.3},
                {"cue": "The Assistant", "lead": 0.2},
                {"action": "click", "target": {"tab": "Assistant"}, "settle": 0.3},
                # Onto the tab's own sentence about the key (the take's copy has none), off the
                # tab's title.
                {"cue": "your own Anthropic key", "lead": 0.2},
                {"action": "move", "target": {"button": "Open Settings…"}, "glide": 0.6,
                 "settle": 1.2, "late": True},
            ],
        },
        {
            "name": "Export",
            "zoom": False,
            "caption": EXPORT_CAPTION,
            "say": "Export, in the toolbar, opens the export sheet: the format, the size and "
                   "the quality. Cancel closes it.",
            "steps": [
                {"cue": "Export, in the toolbar", "lead": 0.2},
                {"action": "click", "target": {"button": "Export…"}, "settle": 0.3},
                {"action": "wait", "until": {"button": "Cancel"}, "timeout": 10, "settle": 0.2,
                 "late": True},
                {"cue": "Cancel closes it", "lead": 0.2},
                {"action": "click", "target": {"button": "Cancel"}, "settle": 0.3, "late": True},
                {"action": "wait", "until": "no-sheet", "timeout": 5, "settle": 1.2},
            ],
        },
    ]


STORY = {
    "slug": "editor-tour",
    "format": "long",
    "pages": ["getting-started/editor-window", "getting-started/core-concepts",
              "getting-started/inspector", "getting-started/first-edit",
              "projects/welcome-window", "projects/start-a-project", "projects/import-media",
              "projects/media-tab", "timeline/tracks", "timeline/playback",
              "export/export-sheet"],
    "media": [BRIDGE_A, BRIDGE_B, LEOPARD],
    "launch": ["-FrameJobTimelineHeight", "300", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "1"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "GETTING STARTED",
        "title": "A tour of the editor",
        "subtitle": "Media, tracks, the preview, the inspector and export.",
    },
    "intro": "Here's a tour of the editor, in Frame Job.",
    "explain": [
        {
            "name": "Where you start",
            "say": "With nothing open, Frame Job shows the Welcome window. Open Video makes a "
                   "project from a movie. New Project starts a blank one. New Recording opens "
                   "the recorder.",
            "tail": 0.8,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "THE WELCOME WINDOW",
                          "rows": "Open Video…|A movie becomes a project at its own size and "
                                  "rate;New Project|A blank project, 1920 × 1080 at 30 fps;"
                                  "New Recording…|The recorder panel",
                          "footer": "FILE ▸ OPEN…  ⌘O   ·   FILE ▸ NEW PROJECT  ⌘N",
                          "x": 310, "y": 250, "width": 1300},
                "mark_words": ["Open Video", "New Project", "New Recording"],
            }],
        },
        {
            "name": "Clips and tracks",
            "say": "On the timeline, tracks stack, and the top one draws in front. Each file "
                   "you place on a track is a clip.",
            "tail": 0.8,
            "overlays": [{
                "name": "fj-timeline",
                "props": {"title": "THE TIMELINE",
                          "tracks": "Track 2:0-12 Leopard;Track 1:0-4 Bridge,4-12 Bridge",
                          "seconds": 12, "playhead": "0>12",
                          "x": 260, "y": 300, "width": 1400},
                "mark_words": ["the top one", "Each file", "on a track"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's a tour of the editor, in Frame Job."},
    "about": {
        "title": "A tour of the editor in Frame Job",
        "description": "A tour of Frame Job's editor window: the Welcome window's ways in, the "
                       "toolbar, the preview, the inspector and the timeline; files from the "
                       "Media tab dragged onto a track and onto the preview, which adds a track "
                       "in front; the ruler and Space to play; the inspector's Clip, Media, "
                       "Document, Transcript and Assistant tabs; and the export sheet opened "
                       "and closed. Footage: the owner's own clips.",
        "tags": ["Frame Job", "video editing", "editor", "timeline", "inspector", "tracks",
                 "getting started", "macOS"],
    },
}
