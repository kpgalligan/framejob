"""Exporting (road map "feature-videos", batch 2): the export sheet and the Export Queue. A
chapter marker, a range marked with I and O, a saved preset applied, the formats (H.264, HEVC,
ProRes, AV1, VP9) with what the sheet says of each, the size, quality, range and loudness of
one file, then two files added to the Export Queue, which writes them one at a time, and the
file the take wrote, shown as the result. A long video.

The media are two of the owner's stock clips (their rows are in footage/CREDITS.md), both video
only: `S1-bridge-b.mov` (the bridge, the sun and water, 3840 x 2160 SDR) from source 4.4 s, clear
of the arm at its left edge and the back of a head at 1.5-3.5 s (the editor tour's finding),
drawn at 0.565 and moved 124 px right so the canvas ends at source x 3400: hands holding phones
sit at its right edge from 4.4 s, the edge of a head from 5 s and a face in profile with glasses
from about 7 s (take 1's show caught it), and all of them stay off the canvas; and
`S1-leopard-rocks.mov` (a snow leopard walking along rocks, iPhone HLG, portrait 1080 x 1920)
from source 0, scaled to fill the 16:9 canvas with the band the leopard walks in. No face shows
in either piece as placed. The clips have no sound, and a loudness target needs some, so `setup` writes
the pipeline's own synthesized bed (`music.bed`, four soft sine chords, no licence) into the
take's folder and imports it: the export then has a mix to measure and normalise. The take's
sound is muted in the cut, as always.

`setup` makes the timeline: Bridge 0-3.6 s, Leopard 3.6-9.6 s on Track 1, the bed on a Music
track under both, a marker "The bridge" at 1 s (at 0 the playhead's head hid its flag in take 1)
and a chapter marker "The leopard" at 3.6 s. It also
writes one saved preset, "Review copy" (HEVC, 720p, Medium quality, −16 LUFS), into the take's
private home (`~/Library/Application Support/Frame Job/ExportPresets.json`
under `CFFIXED_USER_HOME`, the file the sheet reads when it opens): the line says "a preset you
saved", never that the take saves it. The project is `new_project`'s, 1920 x 1080 at 30 fps,
SDR, so the HLG leopard is shown converted to Rec. 709 and nothing claims HDR.

The beats follow the editor's own paths:
- The Document tab's Markers section (`DocumentPane.markersSection`) lists the markers in time
  order; each row's Chapter is an `OptionCheckboxControl` ("Chapter Marker", one undo step), and
  a chapter marker's flag on the ruler is filled. `{button: "Chapter"}` names the first row's,
  The bridge's. Chapter markers become the file's chapters (`ExporterWriter+Chapters.swift`,
  site `export/chapters`): a range from 2 s opens with "The bridge", already running, at 0 and
  has "The leopard" at 1.6 s.
- A click on the ruler moves the playhead; I and O are Set In and Set Out
  (`handleEditorCharacter`), chipped since a bare key has no keycap.
- File ▸ Export… is `EditorViewController.exportProject`, which puts up
  `ExportSheetController`. Its pop-ups are `NSPopUpButton`s in the sheet's grid, chosen by their
  row labels without their menus showing. Preset applies a saved choice through `apply(_:)`
  (`ExportSheetPresets.presetChanged`); any later change drops it back to Custom
  (`presetEdited`). Format rebuilds the Size list (`formatChanged`); AV1 brings the Speed row
  alive (`ExportSheetSpeed.swift`) and, with VP9, an estimated time under the readout
  (`ExportEncoderCosts.sheetLine`). The readout and the footnote are `summary(for:)` and
  `footnoteText(for:)` (`ExportSheetResolve.swift`): size, rate and length, then the codec, the
  container, the rates and the loudness target. Quality's rows carry their rate
  (`syncQualityTitles`), so an item is chosen by its whole title.
- Add to Queue is `ExportSheetCommit.queueClicked`: the save answered ahead (FV-19), the job on
  `ExportQueueController`, and the Export Queue window opening on its own; the sheet remembers
  the choice (`ExportChoice.remember`), so File ▸ Export… reopens it as it was. Changing the
  format puts Size back on the format's default, so the H.264 file is the document's 1920 x
  1080. The queue runs one job at a time; each finished row reads "Exported “name”." and its
  loudness figures (`ExportQueueRowView.status`). `wait {until: "idle"}` waits for the queue
  (FV-8). The queue window is placed over the preview (`place`). While the second sheet is up
  the queue window is behind the editor's (both takes' stills); the second Add to Queue brings it
  back in front with both rows (`showWindow`, `makeKeyAndOrderFront`), and the beat after it
  posts nothing, so nothing can bring the editor's window over it again.

The layout is the pilots': 1600 x 900 pt recorded (the export sheet is 807 pt tall), the timeline
asked for 200 pt with the small track height. Every app beat takes `"zoom": False`. The sheet's
beats share one `focus` (1.5, centred between the pointer's rests on Preset and on Add to
Queue) so the readout and the footnote (11 pt) read in the cut, with their captions left of the
zoomed sheet. A story with a focus can have no cut wait; none is needed, since the rig of
2026-12-10 wrote each 4 s range in 0.6 s (H.264, HEVC, ProRes) to 2.1 s (VP9), so both queued
jobs are finished before the queue window has been placed, and no row is seen waiting.
The narration says "the range you marked", never the Range popup's "In/out range" (the voice
reads the slash).
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import music  # noqa: E402  (the pipeline's synthesized bed)

BRIDGE = "S1-bridge-b.mov"
LEOPARD = "S1-leopard-rocks.mov"
TICKS = 600000
BRIDGE_FROM = 4.4          # source seconds: clear of the arm at the left edge until 4.2 s
BRIDGE_LEN = 3.6           # to the file's end at 8 s
# The bridge drawn larger and moved right, so the canvas ends at source x 3400 of 3840: the
# hands, phones and the head (a face from about 7 s) at its right edge stay off the canvas.
BRIDGE_SCALE, BRIDGE_X = 0.565, 124
BRIDGE_MARK = 1.0          # clear of the playhead at 0, whose head would hide the flag
LEOPARD_LEN = 6.0
FILL = 1920 / 1080         # the portrait leopard's width onto the canvas's
LEOPARD_Y = 480            # canvas px: the band the leopard walks in, at the canvas's middle
IN_AT, OUT_AT = 2.0, 6.0   # the range: the bridge's last 1.6 s, the leopard's first 2.4 s
BED = "Music bed.wav"
PRESET = "Review copy"
FOCUS = 1.5
# Over the canvas's foot, clear of the ruler, whose flags and range the first two beats show.
CAPTION = {"x": -184, "y": 300, "width": 1300}
# Under the sheet's focus: left of the zoomed sheet, over the canvas, clear of its rows.
SHEET_CAPTION = {"x": -700, "y": 40, "width": 470}
# Left of the export sheet (x 560-1040 pt, its buttons at about y 800) and under the Export
# Queue window once it is placed, low, over the canvas's foot.
EXPORT_CAPTION = {"x": -624, "y": 230, "width": 600}
# Under the placed Export Queue window (cut y 216-634) and over the canvas's foot, clear of the
# ruler (take 1's three-line bar at the left covered the timeline's bar and the range's start).
QUEUE_CAPTION = {"x": -182, "y": 240, "width": 1200}
# The Export Queue window (560 pt wide) over the preview, clear of the inspector.
QUEUE_AT = [0.23, 0.2]


def setup(client, take):
    """Bridge 0-4 s and Leopard 4-10 s on Track 1, the bed under them on Track 2, a marker at 0
    and a chapter marker at 4 s; the saved preset in the take's private home."""
    project = take["project"]
    call = lambda tool, args: client.call_with(tool, {"project": project, **args})
    track = call("get_project", {})["project"]["tracks"][0]["id"]
    bridge = call("add_clip", {"track": track, "media": take["media"][BRIDGE],
                               "at": 0})["new_clips"][0]
    call("trim_start", {"clip": bridge, "to": int(BRIDGE_FROM * TICKS)})
    call("move_clip", {"clips": [bridge], "delta": -int(BRIDGE_FROM * TICKS)})
    # The file is 8 s, so the piece from 4 s already ends at BRIDGE_LEN; a trim there would
    # be refused as no change.
    clips = call("get_project", {})["project"]["clips"]
    if next(c for c in clips if c["id"] == bridge)["duration"] > int(BRIDGE_LEN * TICKS):
        call("trim_end", {"clip": bridge, "to": int(BRIDGE_LEN * TICKS)})
    call("set_video", {"clips": [bridge], "patch": {"scale": BRIDGE_SCALE, "x": BRIDGE_X}})
    call("set_clip", {"clips": [bridge], "patch": {"name": "Bridge"}})
    leopard = call("add_clip", {"track": track, "media": take["media"][LEOPARD],
                                "at": int(BRIDGE_LEN * TICKS)})["new_clips"][0]
    call("trim_end", {"clip": leopard, "to": int((BRIDGE_LEN + LEOPARD_LEN) * TICKS)})
    call("set_video", {"clips": [leopard], "patch": {"scale": round(FILL, 4), "y": LEOPARD_Y}})
    call("set_clip", {"clips": [leopard], "patch": {"name": "Leopard"}})
    bed = Path(take["folder"]) / BED
    music.bed(str(bed), BRIDGE_LEN + LEOPARD_LEN)
    bed_id = call("import_media", {"path": str(bed)})["media"]
    music_track = call("add_track", {"name": "Music"})["new_tracks"][0]
    call("add_clip", {"track": music_track, "media": bed_id, "at": 0})
    call("add_marker", {"at": int(BRIDGE_MARK * TICKS), "name": "The bridge"})
    call("add_marker", {"at": int(BRIDGE_LEN * TICKS), "name": "The leopard", "chapter": True})
    support = Path(take["folder"]) / "home" / "Library" / "Application Support" / "Frame Job"
    support.mkdir(parents=True, exist_ok=True)
    (support / "ExportPresets.json").write_text(json.dumps([{
        "name": PRESET, "preset_id": "hevc", "size_row": "720p", "quality_tier": "Medium",
        "loudness": -16}]))


def key(keys, text, settle=0.4):
    """A bare key with a chip naming it (a bare key has no keycap)."""
    return {"action": "key", "keys": keys, "settle": settle,
            "chip": {"label": "KEY", "text": text}}


def choose(label, item, settle=0.6):
    """An export sheet pop-up by its row's label, set to an item (its menu not shown)."""
    return {"action": "choose", "target": {"label": label}, "item": item, "settle": settle,
            "late": True}


def point(target, settle=0.2):
    """The pointer rests on a sheet control: the focus centers between such rests."""
    return {"action": "move", "target": target, "settle": settle, "late": True}


def beats():
    return [
        {
            "name": "A chapter",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the Document tab, tick Chapter on a marker. Its flag fills: it's a "
                   "chapter now.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "In the Document tab", "lead": 0.2},
                {"action": "click", "target": {"tab": "Document"}, "settle": 0.3},
                # The Markers section's header is at the inspector's foot and its rows below
                # it; a scroll target must be on screen, so the header is the one named.
                {"action": "scroll", "target": {"section": "Markers"}, "settle": 0.3,
                 "late": True},
                {"cue": "tick Chapter", "lead": 0.2},
                {"action": "click", "target": {"button": "Chapter", "in": "Markers"},
                 "settle": 0.4, "late": True},
                {"cue": "Its flag fills", "lead": 0.1},
                {"action": "move", "target": {"ruler": BRIDGE_MARK + 0.3}, "settle": 1.4},
            ],
        },
        {
            "name": "A range",
            "zoom": False,
            "caption": CAPTION,
            "say": "Mark the part to export, with I and O.",
            "steps": [
                {"cue": "Mark the part", "lead": 0.2},
                {"action": "click", "target": {"ruler": IN_AT}, "settle": 0.2},
                key("i", "I  ·  Set In"),
                {"cue": "with I and O", "lead": 0.2},
                {"action": "click", "target": {"ruler": OUT_AT}, "settle": 0.2},
                key("o", "O  ·  Set Out", settle=1.2),
            ],
        },
        {
            # The sheet's three beats share one focus, centred between the pointer's rests on
            # Preset and on Add to Queue, so the rows, the readout, the footnote and the buttons
            # fill the view.
            "name": "A preset",
            "zoom": False,
            "focus": {"scale": FOCUS, "beats": 3, "on": "moves"},
            "caption": SHEET_CAPTION,
            "say": "Choose File, Export, and pick a preset you saved. Every control is set.",
            "steps": [
                {"cue": "Choose File", "lead": 0.3},
                {"action": "menu", "path": ["File", "Export…"], "settle": 0.3},
                {"action": "wait", "until": {"button": "Add to Queue"}, "timeout": 10,
                 "settle": 0.2, "late": True},
                {"cue": "pick a preset", "lead": 0.2},
                point({"label": "Preset:"}, settle=0),
                choose("Preset:", PRESET, settle=1.4),
            ],
        },
        {
            "name": "Formats",
            "zoom": False,
            "caption": SHEET_CAPTION,
            "say": "Or set them yourself: HEVC, ProRes, AV1. AV1 and VP9 run in software, so "
                   "the sheet estimates the time.",
            "steps": [
                {"cue": "HEVC", "lead": 0.1},
                choose("Format:", "HEVC (MP4)", settle=0.3),
                {"cue": "ProRes", "lead": 0.1},
                choose("Format:", "ProRes 422 (MOV)", settle=0.3),
                {"cue": "AV1. AV1", "lead": 0.1},
                choose("Format:", "AV1 (MP4)", settle=0.3),
                {"cue": "so the sheet", "lead": 0.1},
                choose("Format:", "VP9 (WebM)", settle=1.2),
            ],
        },
        {
            "name": "One file's choices",
            "zoom": False,
            "caption": SHEET_CAPTION,
            "say": "For this file: AV1, 720p, High, the range you marked, and minus 14 LUFS.",
            "steps": [
                {"cue": "For this file", "lead": 0.1},
                choose("Format:", "AV1 (MP4)", settle=0.2),
                {"cue": "720p", "lead": 0.1},
                choose("Size:", "720p · 1280 × 720", settle=0.2),
                {"cue": "High", "lead": 0.1},
                choose("Quality:", "High · usually ≤ 2.1 Mbps", settle=0.2),
                {"cue": "the range you marked", "lead": 0.1},
                choose("Range:", "In/out range", settle=0.2),
                {"cue": "minus 14", "lead": 0.1},
                choose("Loudness:", "−14 LUFS (streaming)", settle=0.4),
                # The pointer comes to rest on Add to Queue, which the next beat clicks; the
                # focus centers between this rest and the one on Preset.
                point({"button": "Add to Queue"}, settle=1.2),
            ],
        },
        {
            "name": "Add to Queue",
            "zoom": False,
            "caption": EXPORT_CAPTION,
            "say": "Click Add to Queue. The Export Queue opens and writes it.",
            "steps": [
                {"cue": "Click Add to Queue", "lead": 0.2},
                {"action": "panel", "answer": "save", "file": "$EXPORTS/leopard-av1.mp4",
                 "ahead": True, "settle": 0},
                {"action": "click", "target": {"button": "Add to Queue"}, "settle": 0.4,
                 "late": True, "chip": {"label": "SAVED AS", "text": "leopard-av1.mp4"}},
                {"action": "place", "window": "Export Queue", "at": QUEUE_AT, "settle": 1.4},
            ],
        },
        {
            # The queue window goes behind the editor's while this sheet is up; the second Add
            # to Queue brings it back in front with both rows.
            "name": "A second file",
            "zoom": False,
            "caption": EXPORT_CAPTION,
            "say": "Open the sheet again: it keeps your choices. Pick H.264, and add that too.",
            "steps": [
                {"cue": "Open the sheet again", "lead": 0.2},
                {"action": "menu", "path": ["File", "Export…"], "settle": 0.3},
                {"action": "wait", "until": {"button": "Add to Queue"}, "timeout": 10,
                 "settle": 0.2, "late": True},
                {"cue": "Pick H.264", "lead": 0.1},
                choose("Format:", "H.264 (MP4)", settle=0.3),
                {"cue": "add that too", "lead": 0.1},
                {"action": "panel", "answer": "save", "file": "$EXPORTS/leopard.mp4",
                 "ahead": True, "settle": 0},
                {"action": "click", "target": {"button": "Add to Queue"}, "settle": 0.4,
                 "late": True, "chip": {"label": "SAVED AS", "text": "leopard.mp4"}},
                {"action": "place", "window": "Export Queue", "at": QUEUE_AT, "settle": 0.2},
            ],
        },
        {
            # Nothing here posts an event, so the queue window stays in front.
            "name": "One at a time",
            "zoom": False,
            "caption": QUEUE_CAPTION,
            "say": "The queue writes one file at a time, and each row reports its loudness.",
            "steps": [
                {"action": "wait", "until": "idle", "timeout": 120, "expect": 2, "settle": 1.0},
            ],
        },
        {
            "name": "The file",
            "zoom": False,
            "say": "Here's the H.264 file: four seconds, with two chapters.",
            "steps": [],
            # 3.8 s of the 4 s file: a movie exactly as long as its show stops the assembly
            # (its trim to the show's end is refused as no change).
            "show": {"file": "$EXPORTS/leopard.mp4", "seconds": 3.8, "label": "EXPORTED",
                     "text": "leopard.mp4  ·  1920 × 1080  ·  2 chapters  ·  −14 LUFS"},
        },
    ]


STORY = {
    "slug": "export",
    "format": "long",
    "pages": ["export/export-sheet", "export/presets", "export/formats", "export/h264-and-hevc",
              "export/prores", "export/av1-and-vp9", "export/range", "export/loudness",
              "export/chapters", "export/export-queue", "export/progress-and-report"],
    "media": [BRIDGE, LEOPARD],
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "EXPORT",
        "title": "Exporting",
        "subtitle": "One sheet for every file, and a queue that writes them for you.",
    },
    "intro": "Here's exporting, in Frame Job.",
    "explain": [
        {
            "name": "Pick by where it's going",
            "say": "Pick a format by where the file is going. H.264 plays everywhere, HEVC is "
                   "smaller, ProRes is a master, and AV1 and VP9 suit the web.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "PICK BY WHERE IT'S GOING",
                          "rows": "H.264|The file every player and upload form takes;"
                                  "HEVC|The same picture in a smaller file;"
                                  "ProRes|A master for another editing application;"
                                  "AV1 and VP9|Built-in encoders, for delivery and the web",
                          "footer": "FILE  ▸  EXPORT…  ·  ⌘E",
                          "x": 310, "y": 180, "width": 1300},
                "mark_words": ["H.264 plays", "HEVC is", "ProRes is", "AV1 and VP9"],
            }],
        },
        {
            "name": "Loudness",
            "say": "Loudness sets one gain for the whole mix, so the file lands on its target: "
                   "minus 14 for streaming, 16 for podcasts.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "LOUDNESS",
                          "rows": "−14 LUFS|Streaming;"
                                  "−16 LUFS|Stereo podcasts;"
                                  "−23 LUFS|Broadcast, and Custom… for any other",
                          "footer": "ONE GAIN FOR THE WHOLE MIX  ·  PEAKS AT OR UNDER −1 dBTP",
                          "x": 310, "y": 240, "width": 1300},
                "mark_words": ["minus 14", "16 for", "podcasts"],
            }],
        },
        {
            "name": "Now or queued",
            "say": "Export writes the file now. Add to Queue writes it behind the editor, while "
                   "you keep working.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "NOW OR QUEUED",
                          "rows": "Export…|Writes now, behind a progress sheet;"
                                  "Add to Queue|Writes behind the editor, one job at a time",
                          "footer": "WINDOW  ▸  EXPORT QUEUE",
                          "x": 310, "y": 300, "width": 1300},
                "mark_words": ["Export writes", "Add to Queue"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's exporting, in Frame Job."},
    "about": {
        "title": "Exporting in Frame Job",
        "description": "Exporting in Frame Job: a marker made a chapter, a range marked with I "
                       "and O, and File ▸ Export…: a saved preset, the formats (H.264, HEVC, "
                       "ProRes, AV1 and VP9) and what the sheet says of each, then the size, "
                       "quality, range and loudness of one file. Two files go to the Export "
                       "Queue, which writes them one at a time and reports each one's loudness. "
                       "Footage: the owner's own clips.",
        "tags": ["Frame Job", "video editing", "export", "H.264", "HEVC", "ProRes", "AV1",
                 "VP9", "loudness", "chapters", "macOS"],
    },
}
