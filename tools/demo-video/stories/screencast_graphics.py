"""Screencast graphics (road map "feature-videos", batch 1): three of the Screencast templates
placed over a screen recording and edited in the Graphic sub-tab: a Step badge, Keyboard keys and
an Arrow highlight, then the annotated recording played back. A short video.

The media is `fj-screen.mp4`, made by `make_screen`: a screen recording of Frame Job itself, three
pieces of the Film in 3D video's take 3 (raw 46.8-50.0 s, 53.7-56.9 s and 57.9-61.9 s), each
cropped to the window's content (3200 x 1800 px at 128, 282: that take's `demo_prepare` content
[64, 141, 1600, 900] pt at scale 2), scaled to 1920 x 1080 and made 30 fps before the trim (a trim
of the variable-rate recording came out short), 10.4 s without sound. Its frames were looked at in
full: Frame Job's own window and nothing else. In its time, from that take's run log: Clip ▸ Aim 3D
Camera at 0.6 s (the hint pill) and a rectangle dragged at 1.0-3.0 s; a jump to the close-up, then
Clip ▸ Add Action at 4.0 s (a band on the action lane); then Turn and Framing slid in the 3D Camera
section at 6.8-10.0 s. Each graphic names what the recording does under it, and they abut so the
playback shows one after another: Step badge 1 "Aim the camera" at 0.2 s, Keyboard keys ⌥⌘K "Add
Action" at 3.4 s (Add Action's own shortcut, `AppDelegate+Menus`), and an Arrow highlight round
the recorded 3D Camera rows, "Set the move", at 6.6 s, each its default 90 frames (3 s at the
project's 30 fps). `setup` places the recording on the first track at 0 and names it "Screen
recording". Callout (Arrow highlight's job with a circle) and Window frame (it wants the recording
fitted inside it on the Picture sub-tab) are left out.

The beats follow the editor's own paths:
- Insert ▸ Graphic… is `EditorViewController.showGraphicBrowser` (`AppDelegate+GraphicMenu`),
  which puts up `GraphicBrowserSheetController`: the categories (`GraphicCatalog.categories`,
  This Project first once the project holds a module, then the bundled ones alphabetically), a
  category's graphics sorted by title, the chosen one looping in `GraphicPreviewPlayer`. A
  category's row chooses its first graphic (`categoryChanged`), so Screencast chooses Arrow
  highlight.
- Insert is `insertClicked`, one `insertGraphic(from:grouped:)`: the template copied into the
  project, then placed at the playhead on the front track if it has room, else on a new track
  above (one undo step "Insert Graphic"). The recording fills the first track, so the Step badge
  makes Track 2 and the other two land on it. The clip is selected and the Clip tab shows its
  Graphic sub-tab. Its first frame draws nothing yet (each animates in), so a click on the ruler
  2 s in shows it whole before its properties change.
- The Properties rows are `GraphicSchemaRows.row`: a string is an `InspectorNameField` committed
  when editing ends (Return), a number with a min and a max a slider beside a field. With no
  action selected a row writes `set_graphic` to the clip ("Graphic <label>").
- Space plays and stops (`handleEditorCharacter`): the badge pops in and its panel wipes out, the
  keycaps pop in and are pressed in turn, the box draws itself on and the arrow grows. It stops
  inside the Arrow highlight, before its exit (the last 15 frames).

Arrow highlight keeps its box inside the title-safe area (`cx <= 0.95 W - 30 - bw / 2`), so its
default 0.22-wide box cannot reach the inspector at the frame's right; its x, y and boxWidth are
slid onto the recorded Framing, Tilt and Turn rows (their labels and sliders, x 1555-1785 px, y
497-648 px of the 1080-line recording). Its label sits centred on the arrow's tail, so a long one
reaches the box: "Turn and Framing" (the trial render) touched the box and covered Target Y; "Set
the move" clears it.

The layout is the Motion graphics video's: 1600 x 900 pt, the timeline asked for 200 pt with the
small track height, zoom off on every beat and no focus (a focus on the inspector crops the canvas,
where each result reads). Every chip sits at the canvas's lower left (`chip_at`), clear of the
badge at the top left, the keycaps at the bottom centre and the box at the right. The captions
move with the graphic: in the first beat over the sheet's lists, which after the sheet is the
recording's middle, clear of the badge; for the keys and the box at the canvas's top, above the
sheet; for the playback at the canvas's foot, under the keycaps.
"""

import subprocess
from pathlib import Path

SCREEN = "fj-screen.mp4"
RAW = ("~/devel/framejob-videos/out/film-in-3d/work/takes/"
       "Screen Recording 2026-12-08 at 00.11.45.mov")
PIECES = [(46.8, 50.0), (53.7, 56.9), (57.9, 61.9)]  # raw seconds: aim, Add Action, the sliders
BADGE, KEYS, ARROW = 0.0, 3.4, 6.6  # where each graphic starts: each piece's moment
INTO = 2.0  # seconds into a graphic where it is whole (before its 0.5 s exit)
# Over the sheet's lists, under their rows and the preview's description, above the button row;
# with the sheet gone, over the recording's middle, clear of the badge at the top left.
SHEET_CAPTION = {"x": -184, "y": 110, "width": 1300}
TOP_CAPTION = {"x": -184, "y": -408, "width": 1300}  # the canvas's top, above the sheet
FOOT_CAPTION = {"x": -184, "y": 310, "width": 1300}  # the canvas's foot, under the keycaps
CHIPS = {"x": 96, "y": 806}  # the canvas's lower left


def make_screen(path):
    """Three pieces of the Film in 3D take's raw recording, cropped to Frame Job's window
    content, scaled and joined, and its row in footage/CREDITS.md."""
    path = Path(path)
    raw = Path(RAW).expanduser()
    if not raw.exists():
        raise RuntimeError(f"{raw} is gone: cut {SCREEN} from another take of Frame Job's own "
                           "window, cropped to its content, and look at every frame")
    base = PIECES[0][0] - 1.0
    split = "".join(f"[s{i}]" for i in range(len(PIECES)))
    graph = (f"[0:v]fps=30,crop=3200:1800:128:282,scale=1920:1080:flags=lanczos,"
             f"split={len(PIECES)}{split};"
             + "".join(f"[s{i}]trim=start={a - base:.2f}:end={b - base:.2f},"
                       f"setpts=PTS-STARTPTS[p{i}];" for i, (a, b) in enumerate(PIECES))
             + "".join(f"[p{i}]" for i in range(len(PIECES)))
             + f"concat=n={len(PIECES)}:v=1:a=0[v]")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{base:.2f}", "-i", str(raw),
         "-t", f"{PIECES[-1][1] - base + 1:.2f}", "-filter_complex", graph, "-map", "[v]", "-an",
         "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-movflags", "+faststart", str(path)], check=True)
    credits = path.parent / "CREDITS.md"
    if f"`{SCREEN}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{SCREEN}` | Frame Job itself (its own window content only) | Three "
                    "pieces of the Film in 3D take 3 recording (raw 46.8-50.0 s, 53.7-56.9 s and "
                    "57.9-61.9 s), cropped to the window content (3200 x 1800 px at 128, 282), "
                    "scaled to 1920 x 1080 at 30 fps, no sound, 10.4 s, for the Screencast "
                    "graphics video |\n")


def setup(client, take):
    """The recording on the first track at 0, named Screen recording; the playhead at 0."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][SCREEN], "at": 0})["new_clips"][0]
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Screen recording"}})
    client.call_with("set_playhead", {"project": project, "t": 0})


# The sheet's rows and buttons and the inspector's rows exist only once the sheet is up or the
# graphic is selected, so every step on them is `late`: `--check` leaves it out.
def row(name, settle=0.6):
    return {"action": "click", "target": {"row": name}, "settle": settle, "late": True}


def ruler(seconds, settle=0.3):
    return {"action": "click", "target": {"ruler": seconds}, "settle": settle}


def insert_at(start, settle=0.6):
    """Insert, then the ruler 2 s into the new graphic, where it is drawn whole."""
    return [
        {"action": "click", "target": {"id": "graphicbrowser.insert"}, "settle": 0.3,
         "late": True},
        ruler(start + INTO, settle=settle),
    ]


def retype(label, text, settle=0.8):
    """A click into a property's field, ⌘A, the new text, and Return, which commits it."""
    return [
        {"action": "click", "target": {"label": label, "in": "Properties"}, "settle": 0.2,
         "late": True},
        {"action": "key", "keys": "cmd+a", "settle": 0.1},
        {"action": "type", "text": text, "rate": 14, "settle": 0.2},
        {"action": "key", "keys": "return", "settle": settle,
         "chip": {"label": "KEY", "text": "Return  ·  apply"}},
    ]


def slide(label, value, seconds=0.6, settle=0.2):
    return {"action": "slide", "target": {"slider": label, "in": "Properties"}, "value": value,
            "seconds": seconds, "settle": settle, "late": True}


def beats():
    return [
        {
            "name": "A step badge",
            "zoom": False,  # a sheet: auto zoom chases its controls and loses the preview
            "caption": SHEET_CAPTION,
            "say": "Choose Insert, Graphic, then Screencast. Insert a Step badge: it numbers a "
                   "step. Type its label, and press Return.",
            "steps": [
                # The playhead is at 0 (`setup`), where the badge goes.
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.2},
                {"cue": "Choose Insert", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.6},
                {"cue": "then Screencast", "lead": 0.2},
                row("Screencast", settle=0.5),
                {"cue": "Insert a Step", "lead": 0.2},
                row("Step badge", settle=0.5),
                *insert_at(BADGE, settle=0.4),
                {"cue": "Type its label", "lead": 0.3},
                *retype("label", "Aim the camera", settle=1.4),
            ],
        },
        {
            "name": "Keyboard keys",
            "zoom": False,
            "caption": TOP_CAPTION,
            # A short first sentence: its caption, at the canvas's top, starts while the badge is
            # still on screen (until the ruler click), and a short caption clears the badge.
            "say": "Next, Keyboard keys. It draws a shortcut as keycaps, pressed in turn. Type the "
                   "keys, joined by plus, and a label.",
            "steps": [
                ruler(KEYS, settle=0.2),
                {"cue": "Keyboard keys", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.6},
                row("Screencast", settle=0.4),
                row("Keyboard keys", settle=0.6),
                *insert_at(KEYS),
                {"cue": "Type the keys", "lead": 0.3},
                *retype("keys", "opt+cmd+k", settle=0.3),
                {"cue": "and a label", "lead": 0.2},
                *retype("label", "Add Action", settle=1.4),
            ],
        },
        {
            "name": "Arrow highlight",
            "zoom": False,
            "caption": TOP_CAPTION,
            "say": "Then an Arrow highlight: a box, an arrow and a label. Slide x, y and boxWidth "
                   "onto the recording's sliders. Type its label.",
            "steps": [
                ruler(ARROW, settle=0.2),
                {"cue": "an Arrow highlight", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.6},
                row("Screencast", settle=0.6),  # Screencast chooses its first, Arrow highlight
                *insert_at(ARROW),
                {"cue": "Slide", "lead": 0.3},
                slide("x", 0.87),
                slide("y", 0.53),
                slide("boxWidth", 0.12, settle=0.3),
                {"cue": "Type its label", "lead": 0.2},
                *retype("label", "Set the move", settle=1.4),
            ],
        },
        {
            "name": "Play it back",
            "zoom": False,
            "caption": FOOT_CAPTION,
            "say": "Back at the start, press Space. Each graphic comes in as the recording reaches "
                   "its step.",
            "steps": [
                {"cue": "Back at the start", "lead": 0.2},
                ruler(BADGE + 0.05, settle=0.3),
                {"cue": "press Space", "lead": 0.2},
                {"action": "key", "keys": "space", "settle": 0,
                 "chip": {"label": "KEY", "text": "Space  ·  play"}},
                {"action": "wait", "seconds": round(ARROW + 1.7 - BADGE - 0.05, 2)},
                {"action": "key", "keys": "space", "settle": 1.5,
                 "chip": {"label": "KEY", "text": "Space  ·  stop"}},
            ],
        },
    ]


STORY = {
    "slug": "screencast-graphics",
    "format": "short",
    "pages": ["graphics/templates", "graphics/insert-a-graphic", "graphics/properties"],
    "media": [SCREEN],
    "make": {SCREEN: make_screen},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "chip_at": CHIPS,
    "title": {
        "kicker": "GRAPHICS",
        "title": "Screencast graphics",
        "subtitle": "Steps, shortcuts and highlights over a screen recording.",
    },
    "intro": "Here's screencast graphics, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's screencast graphics, in Frame Job."},
    "about": {
        "title": "Screencast graphics in Frame Job",
        "description": "Screencast graphics in Frame Job, over a screen recording of Frame Job "
                       "itself: Insert ▸ Graphic… ▸ Screencast, a Step badge with its label, "
                       "Keyboard keys showing a shortcut as keycaps, and an Arrow highlight "
                       "boxing the sliders the recording moves, each placed at the playhead and "
                       "edited in the Graphic sub-tab, then the annotated recording played "
                       "back.",
        "tags": ["Frame Job", "video editing", "screencast", "screen recording", "tutorial",
                 "motion graphics", "templates", "macOS"],
    },
}
