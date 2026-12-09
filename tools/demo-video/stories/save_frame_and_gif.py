"""Save a frame, export a GIF (road map "feature-videos", batch 1): File ▸ Save Frame… writes the
frame at the playhead as a picture; I and O mark a range, Loop plays it, and the export sheet
writes that range as an Animated GIF. A short video. Retaken on 2026-12-09 (retakes 1) to show the
two files the take writes (`show`, FV-37) in place of the chips that stood in for them.

The media is `jellyfish-blue.jpg` (Lance Anderson on Unsplash, from Doctored's photos folder; its
row is in footage/CREDITS.md): blue jellyfish drifting in pale water, 2509 x 1672, so it fills the
16:9 canvas at scale 0.7652. `setup` places it on the first track at 0, trims it to 8 s, scales it
to fill and names it "Jellyfish"; then it writes the bundled Lower third template into the project
(`write_graphic`, the template's own source from the Release app's GraphicTemplates folder) and
places it at 1.5 s for 5 s on a new front track with the title "Blue jellyfish" and the credit
"Photo: Lance Anderson", named "Lower third". The bar slides in over its first 20 frames and the
subtitle springs in after it, so the range from 1 s to 5 s moves.

The beats follow the editor's own paths:
- A click on the ruler moves the playhead. File ▸ Save Frame… (⌥⌘E) is
  `EditorViewController.saveFrameCommand` (`EditorViewController+SaveFrame.swift`): the time is
  fixed when the command runs, the frame is drawn by `FrameWriter` as an export draws it, at the
  canvas's full size, and a success shows nothing at all. The save is answered ahead (FV-19), so
  no panel shows and the format is the one the file's extension names (PNG). The next beat shows
  the picture the take wrote (`show`, FV-37): jellyfish.png, 1920 x 1080.
- The Loop button (`toolbar.loop`) goes on first (take 2's middle still caught "With Loop on"
  before the click). I and O are `setInPoint` and `setOutPoint` through `handleEditorCharacter`
  (Mark ▸ Set In and Set Out have no shortcut shown, so each key has a chip). Loop repeats the
  range: the play starts at 4 s, reaches the out point at 5 s and goes round to the in point,
  where the lower third slides in again (`timeline/loop`).
- File ▸ Export… is `EditorViewController.exportProject`, which puts up `ExportSheetController`.
  Format: and Range: are `NSPopUpButton`s in the sheet's grid, chosen by their labels; Range: lists
  In/out range only while a range is set. The readout under the grid is `summary(for:)`
  (`ExportSheetResolve.swift`): for a GIF the size, the rate, the length, then "N frames, no audio".
- Export… is `ExportSheetCommit.exportClicked`; its save is answered ahead (its click's chip names
  the file), and the file is written behind the Exporting sheet (`ExportProgressSheetController`),
  whose status line ends "Exported “jellyfish.gif”." (a GIF has no sound, so no loudness figures)
  with Show in Finder and Close. The export sheet writes no queue job, so the next beat waits for
  Show in Finder, the finished sheet stays up, and the beat then plays the GIF the take wrote
  (`show`): 480 x 270, 50 frames, the lower third sliding in.

Nothing in the app shows a saved picture or a written GIF (a success of Save Frame shows nothing,
and Show in Finder leaves the app), so each file is shown by the cut itself, framed as the result
(FV-37). A show beat sets no `caption`: the default bar, at the frame's foot, is the one the show
clears. That bar would cover the ruler click and the export sheet's Export… (about 944-978 of
1080 lines), so each show has a beat of its own after the beat whose step wrote its file, and the
step's beat keeps its caption over the canvas's foot.

The layout is the pilots', 1600 x 900 pt recorded (the export sheet is 807 pt tall), the timeline
asked for 200 pt with the small track height. Every app beat takes `"zoom": False`; the export
sheet's beat takes a `focus` at 1.6 on two moves, to the Format popup and to Export…, so Format,
Range and the readout (11 pt figures, the point of the beat) fill the zoomed view; its caption
sits at the frame's foot over the sheet's buttons, clear of the readout (trial fg1 measured the
sheet at 480 x 807 pt, Format 338 pt and the readout 705 pt below its top).

The narration says "the range you marked" rather than the Range popup's "In/out range": the
house voice spent 0.64 s on the slash, read as a word.
"""

import shutil
from pathlib import Path

PHOTO = "jellyfish-blue.jpg"
TICKS = 600000
FILL = 1920 / 2509  # the photo's width onto the canvas's; its height then covers 1080
# The bundled template's own source, from the tree's Release app (the take's copy is a clone of it).
TEMPLATE = (Path(__file__).resolve().parents[3] / "build" / "Build" / "Products" / "Release"
            / "Frame Job.app" / "Contents" / "Resources" / "GraphicTemplates" / "lower-third.js")
FRAME_AT, IN_AT, OUT_AT, WRAP_FROM = 3.0, 1.0, 5.0, 4.0
# Over the canvas's foot, clear of the ruler and of the lower third (its box ends at 726 of 1080
# lines): retake 1's first take put the ruler at about 898 lines, 32 higher than batch 1's, and
# the range beat's two-line caption at y 310 (778-920) covered its clicks on the ruler.
CAPTION = {"x": -184, "y": 265, "width": 1300}
# Under the focus on the export sheet: at the frame's foot, over its buttons and clear of the
# readout, which the zoom puts at about 830 of 1080 lines (trial fg1's sheet geometry).
SHEET_CAPTION = {"x": -120, "y": 440, "width": 1300}


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Lance Anderson | https://unsplash.com/photos/2Q8zDWkj0Yw, "
                    "under the Unsplash License (2509 x 1672, copied from Doctored's photos "
                    "folder for the Save a frame, export a GIF video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 8 s, filling the canvas, named Jellyfish; the Lower
    third template at 1.5 s for 5 s on a new front track, its title and credit set."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 8 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": round(FILL, 4)}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Jellyfish"}})
    written = client.call_with("write_graphic", {"project": project, "name": "lower-third",
                                                 "source": TEMPLATE.read_text()})
    if not written.get("ok") or written.get("diagnostics"):
        raise RuntimeError(f"lower-third: {written.get('diagnostics')}")
    front = client.call_with("add_track", {"project": project, "name": "Track 2"})["new_tracks"][0]
    third = client.call_with("add_graphic_clip", {
        "project": project, "track": front, "name": "lower-third", "at": int(1.5 * TICKS),
        "duration": 5 * TICKS,
        "props": {"title": "Blue jellyfish", "subtitle": "Photo: Lance Anderson"}})["new_clips"][0]
    client.call_with("set_clip", {"project": project, "clips": [third],
                                  "patch": {"name": "Lower third"}})


def key(keys, text, settle=0.5):
    """A bare key with a chip naming it (a bare key has no keycap)."""
    return {"action": "key", "keys": keys, "settle": settle,
            "chip": {"label": "KEY", "text": text}}


def beats():
    return [
        {
            "name": "Save Frame",
            "zoom": False,
            "tail": 0.3,  # the menu's chip and the frame carry on into the next beat
            "caption": CAPTION,
            "say": "Click the ruler, then choose File, Save Frame.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Click the ruler", "lead": 0.2},
                {"action": "click", "target": {"ruler": FRAME_AT}, "settle": 0.4},
                {"cue": "choose File", "lead": 0.3},
                # A run that ends clears a save answered ahead, and each cue starts a run: the
                # answer goes in the run of the menu step that opens the save panel.
                {"action": "panel", "answer": "save", "file": "$EXPORTS/jellyfish.png",
                 "ahead": True, "settle": 0},
                {"action": "menu", "path": ["File", "Save Frame…"], "settle": 0.4},
            ],
        },
        {
            # The picture Save Frame wrote, over the canvas that still holds its frame.
            "name": "The saved picture",
            "zoom": False,
            "tail": 0.4,
            "say": "That frame is saved as a picture, at full size.",
            "steps": [],
            "show": {"file": "$EXPORTS/jellyfish.png", "seconds": 4.0, "label": "SAVED",
                     "text": "jellyfish.png  ·  1920 × 1080"},
        },
        {
            "name": "A range on a loop",
            "zoom": False,
            "caption": CAPTION,
            "say": "Turn on Loop and mark a range: click and press I, then click and press O. It "
                   "plays over and over.",
            "steps": [
                {"cue": "Turn on Loop", "lead": 0.3},
                {"action": "click", "target": {"id": "toolbar.loop"}, "settle": 0.2},
                {"cue": "click and press I", "lead": 0.2},
                {"action": "click", "target": {"ruler": IN_AT}, "settle": 0.2},
                key("i", "I  ·  Set In"),
                {"cue": "then click", "lead": 0.2},
                {"action": "click", "target": {"ruler": OUT_AT}, "settle": 0.2},
                key("o", "O  ·  Set Out"),
                {"cue": "It plays", "lead": 0.6},
                # From 4 s the play reaches the out point at 5 s and goes round to the in point at
                # 1 s, where the lower third slides in again.
                {"action": "click", "target": {"ruler": WRAP_FROM}, "settle": 0.2},
                key("space", "Space  ·  play", settle=0),
                {"action": "wait", "seconds": 2.8},
                key("space", "Space  ·  stop", settle=0.4),
            ],
        },
        {
            "name": "Animated GIF",
            "zoom": False,  # a sheet: auto zoom chases its controls
            "focus": {"scale": 1.6, "beats": 1, "on": "moves"},
            "caption": SHEET_CAPTION,
            # "No audio" is left to the readout: the GIF's own beat says "silent".
            "say": "Choose File, Export. Pick Animated GIF, and the range you marked. It's 480 "
                   "by 270, 50 frames.",
            "steps": [
                {"cue": "Choose File", "lead": 0.3},
                {"action": "menu", "path": ["File", "Export…"], "settle": 0.4},
                {"action": "wait", "until": {"button": "Export…"}, "timeout": 10, "settle": 0.2,
                 "late": True},
                {"cue": "Pick Animated GIF", "lead": 0.3},
                # The focus centers between the two moves' rests: the Format popup and Export…,
                # so Format, Range and the readout stay in the zoomed view.
                {"action": "move", "target": {"label": "Format:"}, "settle": 0, "late": True},
                {"action": "choose", "target": {"label": "Format:"}, "item": "Animated GIF",
                 "settle": 0.4, "late": True},
                {"cue": "the range you marked", "lead": 0.3},
                {"action": "choose", "target": {"label": "Range:"}, "item": "In/out range",
                 "settle": 0.3, "late": True},
                {"cue": "It's 480", "lead": 0.3},
                {"action": "move", "target": {"button": "Export…"}, "settle": 2.0,
                 "late": True},
            ],
        },
        {
            "name": "Export",
            "zoom": False,
            "caption": CAPTION,  # over the canvas's foot, clear of the sheet's Export…
            "say": "Click Export.",
            "steps": [
                {"cue": "Click Export", "lead": 0.2},
                {"action": "panel", "answer": "save", "file": "$EXPORTS/jellyfish.gif",
                 "ahead": True, "settle": 0},
                {"action": "click", "target": {"button": "Export…"}, "settle": 0.3, "late": True,
                 "chip": {"label": "SAVED AS", "text": "jellyfish.gif"}},
            ],
        },
        {
            # The GIF is written behind the Exporting sheet; then it plays, framed as the result.
            "name": "The GIF",
            "zoom": False,
            "say": "The GIF is written: a silent loop of the range.",
            "steps": [
                # Batch 1's takes wrote the GIF in about 3.5 s from the click, which the Export
                # beat's 2.6 s takes the first part of.
                {"action": "wait", "until": {"button": "Show in Finder"}, "timeout": 60,
                 "expect": 2.0, "settle": 0.3, "late": True},
            ],
            "show": {"file": "$EXPORTS/jellyfish.gif", "seconds": 4.0, "label": "EXPORTED",
                     "text": "jellyfish.gif  ·  480 × 270  ·  50 frames"},
        },
    ]


STORY = {
    "slug": "save-frame-and-gif",
    "format": "short",
    "pages": ["export/save-frame", "export/gif-and-apng", "export/range", "export/export-sheet"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "EXPORT",
        "title": "Save a frame, export a GIF",
        "subtitle": "A still from the playhead, a loop from a range.",
    },
    "intro": "Here's Save Frame and the animated GIF, in Frame Job.",
    "explain": [
        {
            "name": "A still and a loop",
            "say": "Save Frame writes one picture. An animated GIF is a short, silent loop.",
            "tail": 0.8,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "A STILL AND A LOOP",
                          "rows": "A still|Save Frame: the playhead's frame, as PNG, JPEG or "
                                  "HEIC;A loop|Animated GIF: a silent loop of a range, 480 × "
                                  "270 by default",
                          "footer": "FILE ▸ SAVE FRAME… ⌥⌘E  ·  FILE ▸ EXPORT… ⌘E",
                          "x": 310, "y": 250, "width": 1300},
                "mark_words": ["Save Frame", "animated GIF"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's Save Frame and the animated GIF, in Frame Job."},
    "about": {
        "title": "Save a frame, export a GIF in Frame Job",
        "description": "Save a frame and export a GIF in Frame Job: File ▸ Save Frame… writes "
                       "the frame at the playhead as a full-size picture; I and O mark a range, "
                       "Loop plays it, and the export sheet writes it as an Animated GIF, 480 × "
                       "270 at 12.5 fps, silent, looping forever. Photo: Lance Anderson on "
                       "Unsplash.",
        "tags": ["Frame Job", "video editing", "save frame", "still image", "animated GIF",
                 "export", "macOS"],
    },
}
