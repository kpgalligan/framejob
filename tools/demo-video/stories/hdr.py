"""HDR footage (road map "feature-videos", batch 2): an iPhone HDR (HLG) clip in Frame Job: how
it is read, the project made HDR (HLG), the HDR scopes, Show SDR Version, and the export sheet's
HDR (HLG), HDR10 (PQ) and SDR version choices, with an HLG master and its SDR version queued as
two exports. A long video.

The media are two of the owner's stock clips (their rows are in footage/CREDITS.md), both iPhone
HLG HDR, portrait 1080 x 1920 at 30 fps, video only: `S1-leopard-rocks.mov` (a snow leopard
walking along rocks, 31.4 s) and `S1-leopard-trees.mov` (a snow leopard among trees, 28 s, cut
before any stranger appears). No person is in either. `setup` makes the canvas portrait,
1080 x 1920, so the clips fill it and the scopes read no black bars (site `color/scopes`: the
scopes read the whole frame), places Rocks (its first ROCKS_SECONDS) at 0 on the first track and
Trees (TREES_FROM to TREES_TO of its source, the leopard on a rock) after it, and names them.
The project is `new_project`'s, so it starts SDR, as a new project does (site
`hdr/dynamic-range`); the take makes it HDR (HLG) by hand. The playhead stays at 0, Rocks' first
frame (a keyframe), all take: both files are open-GOP HEVC, and the rig (notes.md) found that
`render_frame` draws a leading picture (the three frames before each keyframe, every 0.933 s)
black in an SDR project and never answers in an HLG one; Trees starts at 18.0 s of its source,
not a leading picture. The take never asks for a frame there; an export reads in order.

The take is recorded in SDR (an 8-bit screen recording), so the cut can never show HDR
brightness. The second explainer says so in its own words, and every line about brightness
names what the scopes measure, never what the viewer sees.

The beats follow the editor's own paths:
- A tab of the inspector's strip is `InspectorViewController.tabPicked`. A click on a Media tab
  row selects it (`MediaPane`), and the Camera Log section works on the selected row
  (`MediaPane+CameraLog.swift`): its Log popup reads None and the line under it "None", because
  an HLG file's colour is read from its own labels and sets no Camera Log
  (`hdr/how-sources-are-read`, "HLG video": "needs no setting"). Nothing in the Media tab names
  the file HLG: the row's line is its duration, size and rate (`MediaRowView`); that is a
  finding of this video, not a claim of it.
- The Document tab's Canvas section has the Dynamic Range popup (`DocumentPane`, an
  `inspectorPopupRow`: one undo step "Dynamic Range", `set_canvas {output: "hlg"}`); the
  Document section's Color row reads `CanvasOutput.colourName`, "SDR — Rec. 709", then
  "HDR — Rec. 2100 HLG".
- View ▸ Scopes (⌃⌘W) is `EditorViewController.toggleScopes`: Waveform over Vectorscope. In an
  HLG project the Waveform's lines are labelled 0, 10, 51, 203 (dashed, reference white) and
  1000 cd/m², and its caption reads "HLG · cd/m²" (`ScopeSignal`, `ScopeSlotView`,
  `hdr/hdr-scopes`).
- View ▸ Show SDR Version is `toggleShowSDRVersion`: the "SDR Version" tag at the preview's
  top left (`PreviewTagViews`, id `preview.sdrVersion`), the preview drawing the SDR version,
  and the scopes reading it as an SDR project's, captioned "Rec. 709 · encoded". It is a way
  of looking, never an edit, and never reaches an export (`hdr/show-sdr-version`), so the take
  leaves it on through the export beats rather than spend a line turning it off.
- File ▸ Export… (⌘E) puts up `ExportSheetController`; in an HLG project its Dynamic Range row
  sits under Format (`ExportSheetDynamicRange.swift`): disabled on "SDR version" for H.264 (the
  sheet's first format), live on HEVC 10-bit (MP4) with HDR (HLG) first, HDR10 (PQ) and SDR
  version. Each is an `NSPopUpButton`, so `choose` sets it without opening its menu on screen.
- Add to Queue (`queueClicked`, `ExportSheetCommit`) takes the save answered ahead (FV-19) and
  queues the job; the Export Queue window opens on its own (`export/export-queue`). The choice
  of Dynamic Range lasts for the sheet only, so the second sheet opens on HDR (HLG) again with
  HEVC 10-bit remembered, and the beat chooses SDR version there. `wait {until: "idle"}` waits
  for the queue (FV-8). Both files are 12 s (the timeline); the trial's were HEVC Main 10,
  HLG over BT.2020 and BT.709, with no black frame.
"""

ROCKS = "S1-leopard-rocks.mov"
TREES = "S1-leopard-trees.mov"
TICKS = 600000
ROCKS_SECONDS = 6.0
TREES_FROM, TREES_TO = 18.0, 24.0  # the leopard on a rock, a bright rock behind
# A point of the Waveform's trace above the dashed line (fractions of the trace view from its
# top left): the playhead stays at 0, Rocks' first frame, whose trace tops sit at levels
# 230-248 of 255 (90-97 % HLG) across the width, so 0.1 down is level 229, inside the band.
HIGH = [0.5, 0.1]
# Just inside the trace's top left, right of the 1000 label (the view's left 10 % is its label
# gutter: take 2's [0.01, 0.02] put the pointer over the label), as the line says "in nits".
NITS = [0.12, 0.03]
# The SDR version's trace top right, under the slot's caption and by the red clip marks.
SDR_TOP = [0.97, 0.03]

# Under the canvas, left of the Scopes panel (1080-line units from the frame's center): with the
# panel open the canvas spans x 374-826 and y 80-883 of the 1920 x 1080 cut, the panel x
# 1204-1498 (its Vectorscope ends at y 716) and the inspector from x 1500 (the rig's snapshot),
# so a bar centred at x 600, y 940 and at most 1100 wide covers only the canvas's foot (rock),
# the size readout under it and the timeline bar, which no line names.
CAPTION = {"x": -360, "y": 400, "width": 1100}
# Left of the export sheet (x 672-1248, its buttons at y 966), low, over the rocks at the
# canvas's foot.
EXPORT_CAPTION = {"x": -624, "y": 340, "width": 600}
# Every chip over the canvas's left edge, low, on the rock: the default top left would sit on
# the "SDR Version" tag's row and the overhang.
CHIP_AT = {"x": 24, "y": 720}
# The Export Queue window (560 pt wide) over the inspector, its right edge 8 pt inside the
# window's, clear of the export sheet (x 560-1040 pt).
QUEUE_AT = [0.645, 0.1]


def setup(client, take):
    """A portrait 1080 x 1920 canvas; Rocks (the first ROCKS_SECONDS of S1-leopard-rocks) at 0
    on the first track, Trees (TREES_FROM to TREES_TO of S1-leopard-trees) after it."""
    project = take["project"]
    call = lambda tool, args: client.call_with(tool, {"project": project, **args})
    call("set_canvas", {"width": 1080, "height": 1920})
    track = call("get_project", {})["project"]["tracks"][0]["id"]
    rocks = call("add_clip", {"track": track, "media": take["media"][ROCKS],
                              "at": 0})["new_clips"][0]
    call("trim_end", {"clip": rocks, "to": int(ROCKS_SECONDS * TICKS)})
    call("set_clip", {"clips": [rocks], "patch": {"name": "Rocks"}})
    at = int(ROCKS_SECONDS * TICKS)
    trees = call("add_clip", {"track": track, "media": take["media"][TREES],
                              "at": at})["new_clips"][0]
    # The piece from TREES_FROM: trim the start in, then move it back to ROCKS_SECONDS.
    call("trim_start", {"clip": trees, "to": at + int(TREES_FROM * TICKS)})
    call("move_clip", {"clips": [trees], "delta": -int(TREES_FROM * TICKS)})
    call("trim_end", {"clip": trees, "to": at + int((TREES_TO - TREES_FROM) * TICKS)})
    call("set_clip", {"clips": [trees], "patch": {"name": "Trees"}})


def point(target_id, at=None, settle=0.3):
    """The pointer glides to a view by id (a part of the Scopes panel, a preview tag) and
    rests there while the line reads it."""
    target = {"id": target_id}
    if at:
        target["at"] = at
    return {"action": "move", "target": target, "settle": settle, "late": True}


def choose(label, item, settle=0.6):
    """An export sheet pop-up by its row's label, set to an item (its menu not shown)."""
    return {"action": "choose", "target": {"label": label}, "item": item, "settle": settle,
            "late": True}


def beats():
    return [
        {
            "name": "The Media tab",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the Media tab, select the leopard. Its Camera Log reads None: HLG needs "
                   "no setting.",
            "steps": [
                {"action": "wait", "seconds": 0.3},
                {"cue": "In the Media tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Media"}, "settle": 0.3},
                {"cue": "select the leopard", "lead": 0.2},
                {"action": "click", "target": {"media": ROCKS}, "settle": 0.3, "late": True},
                {"cue": "Its Camera Log", "lead": 0.2},
                {"action": "move", "target": {"label": "Log", "in": "Camera Log"},
                 "settle": 1.6, "late": True},
            ],
        },
        {
            "name": "An HDR project",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the Document tab, set Dynamic Range to HDR, HLG. The Color row now reads "
                   "HDR. This SDR recording clips the HDR preview to white.",
            "steps": [
                {"cue": "In the Document tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Document"}, "settle": 0.3},
                {"cue": "set Dynamic Range", "lead": 0.2},
                {"action": "choose", "target": {"label": "Dynamic Range", "in": "Canvas"},
                 "item": "HDR (HLG)", "settle": 0.3, "late": True},
                # Off the pop-up it set (take 2's pointer hid its last letters), to the section
                # whose Color row the line reads; the row itself is a readout, no target.
                {"cue": "The Color row", "lead": 0.1},
                {"action": "move", "target": {"section": "Document"}, "settle": 1.6,
                 "late": True},
            ],
        },
        {
            "name": "The HDR scopes",
            "zoom": False,
            # The Waveform's labels and dashed line are 9 pt type in a 240 pt scope: a focus on
            # where the pointer rests (the trace's top) makes 1000, 203 and the caption legible.
            "focus": {"scale": 2, "beats": 1, "on": "moves"},
            "caption": CAPTION,
            "say": "Choose View, Scopes. The waveform reads in nits, and the brightest quarter "
                   "of the picture rises above the dashed line.",
            "steps": [
                {"cue": "Choose View", "lead": 0.3},
                {"action": "menu", "path": ["View", "Scopes"], "settle": 0.4},
                {"cue": "in nits", "lead": 0.2},
                point("scopes.top.trace", at=NITS, settle=0.3),
                {"cue": "the brightest quarter", "lead": 0.1},
                point("scopes.top.trace", at=HIGH, settle=1.8),
            ],
        },
        {
            "name": "Show SDR Version",
            "zoom": False,
            "caption": CAPTION,
            "say": "Choose View, Show SDR Version to see the picture an SDR export gets. The "
                   "scopes now read it as SDR.",
            "steps": [
                {"cue": "Choose View, Show", "lead": 0.3},
                {"action": "menu", "path": ["View", "Show SDR Version"], "settle": 0.4},
                {"cue": "to see the picture", "lead": 0.1},
                point("preview.sdrVersion", settle=0.3),
                {"cue": "The scopes now", "lead": 0.1},
                point("scopes.top.trace", at=SDR_TOP, settle=1.8),
            ],
        },
        {
            "name": "Export choices",
            "zoom": False,  # a sheet: auto zoom chases its controls
            "caption": EXPORT_CAPTION,
            "say": "In File, Export, H.264 writes only SDR. HEVC 10-bit offers HLG, HDR10, or "
                   "the SDR version.",
            "steps": [
                {"cue": "In File, Export", "lead": 0.3},
                {"action": "menu", "path": ["File", "Export…"], "settle": 0.3},
                {"action": "wait", "until": {"button": "Add to Queue"}, "timeout": 10,
                 "settle": 0.2, "late": True},
                {"cue": "H.264 writes only", "lead": 0.2},
                {"action": "move", "target": {"label": "Dynamic Range:"}, "settle": 0.2,
                 "late": True},
                {"cue": "HEVC 10-bit offers", "lead": 0.2},
                choose("Format:", "HEVC 10-bit (MP4)", settle=0.4),
                {"cue": "HLG", "lead": 0.0},
                {"action": "move", "target": {"label": "Dynamic Range:"}, "settle": 0.2,
                 "late": True},
                {"cue": "HDR10", "lead": 0.1},
                choose("Dynamic Range:", "HDR10 (PQ)", settle=0.3),
                {"cue": "or the SDR version", "lead": 0.1},
                choose("Dynamic Range:", "SDR version", settle=1.4),
            ],
        },
        {
            "name": "Two exports",
            "zoom": False,
            "caption": EXPORT_CAPTION,
            "say": "An HLG master and its SDR version are two exports. Queue one, open the "
                   "sheet again, and queue the other.",
            "steps": [
                {"cue": "Queue one", "lead": 0.4},
                choose("Dynamic Range:", "HDR (HLG)", settle=0.3),
                {"action": "panel", "answer": "save", "file": "$EXPORTS/leopard-hlg.mp4",
                 "ahead": True, "settle": 0},
                {"action": "click", "target": {"button": "Add to Queue"}, "settle": 0.6,
                 "late": True, "chip": {"label": "SAVED AS", "text": "leopard-hlg.mp4"}},
                # The Export Queue opens on its own: over the inspector, clear of the sheet.
                {"action": "place", "window": "Export Queue", "at": QUEUE_AT, "settle": 0.2},
                {"cue": "open the sheet again", "lead": 0.2},
                {"action": "menu", "path": ["File", "Export…"], "settle": 0.3},
                {"action": "wait", "until": {"button": "Add to Queue"}, "timeout": 10,
                 "settle": 0.2, "late": True},
                {"cue": "queue the other", "lead": 0.4},
                choose("Dynamic Range:", "SDR version", settle=0.3),
                {"action": "panel", "answer": "save", "file": "$EXPORTS/leopard-sdr.mp4",
                 "ahead": True, "settle": 0},
                {"action": "click", "target": {"button": "Add to Queue"}, "settle": 0.4,
                 "late": True, "chip": {"label": "SAVED AS", "text": "leopard-sdr.mp4"}},
                {"action": "place", "window": "Export Queue", "at": QUEUE_AT, "settle": 0.2},
                # Not cut: the queue's two 12 s jobs ended inside the beat in the trial and in
                # take 1 (the report's cuts were empty), and a story with a focus takes no cut.
                {"action": "wait", "until": "idle", "timeout": 120, "settle": 2.0},
            ],
        },
    ]


STORY = {
    "slug": "hdr",
    "format": "long",
    "pages": ["hdr/how-sources-are-read", "hdr/dynamic-range", "hdr/hdr-scopes",
              "hdr/show-sdr-version", "hdr/export-hdr", "hdr/hdr10-peak"],
    "media": [ROCKS, TREES],
    "setup": setup,
    # FV-47's pins: the inspector and track height at the app's defaults, the timeline at its
    # least (140 pt), so the portrait canvas gets the height.
    "launch": ["-FrameJobTimelineHeight", "140", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "1"],
    "content": [1600, 900],
    "captions": True,
    "chip_at": CHIP_AT,
    "title": {"kicker": "HDR", "title": "HDR Footage",
              "subtitle": "iPhone HLG video, read, measured and exported."},
    "intro": "Here's iPhone HDR video in Frame Job.",
    "explain": [
        {
            "name": "How it's read",
            "say": "iPhone HDR video is HLG, and its own labels say so. An SDR project converts "
                   "it, and an HDR project keeps it.",
            "tail": 1.0,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "HOW A SOURCE IS READ",
                          "rows": "HLG video|iPhone HDR, read from its own labels;"
                                  "SDR project|Converted to Rec. 709, highlights rolled "
                                  "off;HDR (HLG) project|Kept as HLG, highlights above white "
                                  "intact",
                          "footer": "DOCUMENT TAB  ▸  CANVAS  ▸  DYNAMIC RANGE",
                          "x": 300, "y": 190, "width": 1320},
                "mark_words": ["iPhone HDR video", "An SDR project", "an HDR project"],
            }],
        },
        {
            "name": "The HDR scale",
            "say": "In an HDR project, the waveform reads in nits. Reference white is the dashed "
                   "line at 203, and highlights rise above it. This video is SDR, so it can't "
                   "show them: the scopes measure them.",
            "tail": 1.0,
            "overlays": [{
                "name": "fj-hdr",
                "props": {},
                "mark_words": ["Reference white", "highlights rise", "This video is SDR"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's HDR footage in Frame Job."},
    "about": {
        "title": "HDR footage in Frame Job",
        "description": "An iPhone HDR (HLG) clip in Frame Job: how it is read, a project made "
                       "HDR (HLG), the scopes' HDR scale in cd/m², Show SDR Version, and the "
                       "export sheet's HDR (HLG), HDR10 (PQ) and SDR version choices, with an "
                       "HLG master and its SDR version queued as two exports. Recorded in SDR, "
                       "so the video itself shows no HDR brightness.",
        "tags": ["Frame Job", "HDR", "HLG", "HDR10", "SDR", "scopes", "export", "macOS"],
    },
}
