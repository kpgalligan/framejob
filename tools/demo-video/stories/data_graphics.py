"""Data graphics (road map "feature-videos", batch 1): the Data & Time templates a Counter, a
Gauge and a Countdown over a picture, their values typed in the Graphic sub-tab, each one played.
Motion graphics already shows the Bar chart. A short video.

The media is `road-turbines.jpg` (Andrea Boldizsar on Unsplash, from Doctored's photos folder; its
row is in footage/CREDITS.md): two wind turbines under a blue sky, 2896 x 1944. All three graphics
draw at the middle of the canvas, the Gauge and the Countdown on a dark disc 732 px wide. `setup`
places the photo on the first track at 0 for 20 s, at scale 1.3 and moved so that the disc sits
between the turbines and the Counter's bare text over plain sky, its Exposure at -1.3 so that light
text reads on it, and names it "Turbines". That is the person's own layout, made before the take.

The numbers are made up and are about no real place: 240,000 dollars raised for the wind farm, a
wind of 28 km/h, and a count of five seconds. 28 and not 46: the Gauge draws its needle over its
label, and between about 30 and 70 of 100 it hides a letter (seen in the render trial).

The beats follow the editor's own paths:
- Insert ▸ Graphic… is `EditorViewController.showGraphicBrowser`, the Insert Graphic sheet
  (`GraphicBrowserSheetController`). It opens on the first category, which is Data & Time in this
  project until a template has been copied in, then This Project. A category's row chooses its first
  graphic, and the preview loops the chosen one.
- Insert is `insertClicked`: the template copied into the project, the clip at the playhead on the
  front track if it has room, else on a new track above (one undo step, "Insert Graphic"). The
  clip is selected and the Clip tab shows its Graphic sub-tab.
- Space plays and stops (`handleEditorCharacter`). Each graphic is played from its first frame, so
  its own animation is what puts the playhead on a frame that shows it: the Counter reaches its
  last number at 70% of its 3 s, and the Gauge's needle settles about a second in (the templates'
  `render`).
- The Properties rows are `GraphicSchemaRows.row`: a number with no range is an
  `OptionFieldControl`, a string an `InspectorNameField`, each committed by Return. With no action
  selected a row writes `set_graphic` to the clip ("Graphic <key>").
- The Countdown counts one step a second of the clip's own time (`ctx.time`), so five to zero is
  five seconds of playback, then a 0.6 s flash. The clip is 11 s long, so it ends on 0:00.

The layout is Motion graphics': 1600 x 900 pt recorded, the timeline asked for 200 pt with the
small track height, so both tracks show. Every app beat takes `"zoom": False` and none a `focus`:
each result reads large on the canvas. A beat that opens the sheet has its caption over the sheet's
empty lists, clear of its button row.
"""

import shutil
from pathlib import Path

PHOTO = "road-turbines.jpg"
TICKS = 600000
LOOK = {"scale": 1.3, "x": 175, "y": 354, "color": {"exposure": -1.3}}
# One line over the canvas's top, above both the sheet's top edge and the disc; the chips go to the
# canvas's lower left (CHIPS), clear of it.
CAPTION = {"x": -184, "y": -408, "width": 1300}
CHIPS = {"x": 96, "y": 806}
GAUGE_AT, COUNTDOWN_AT = 3.5, 8  # seconds: past the Counter's 3 s, and past the Gauge's 4 s


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Andrea Boldizsar | https://unsplash.com/photos/BwgKUh9tN84, "
                    "under the Unsplash License (2896 x 1944, copied from Doctored's photos folder "
                    "for the Data graphics video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 20 s, placed, darkened and named Turbines."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 20 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip], "patch": LOOK})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Turbines"}})


# The sheet's rows and buttons and the inspector's rows exist only once the sheet is up or the
# graphic is selected, so every step on them is `late`: `--check` leaves it out.
def row(name, settle=0.5, count=1):
    return {"action": "click", "target": {"row": name}, "count": count, "settle": settle,
            "late": True}


def insert(settle=0.6):
    return {"action": "click", "target": {"id": "graphicbrowser.insert"}, "settle": settle,
            "late": True}


def retype(label, text, settle=0.6):
    """A click into a property's field, ⌘A, the new value, and Return, which commits it."""
    return [
        {"action": "click", "target": {"label": label, "in": "Properties"}, "settle": 0.15,
         "late": True},
        {"action": "key", "keys": "cmd+a", "settle": 0.1},
        {"action": "type", "text": text, "rate": 16, "settle": 0.15},
        {"action": "key", "keys": "return", "settle": settle,
         "chip": {"label": "KEY", "text": "Return  ·  apply"}},
    ]


def play(seconds, settle=0.6):
    """Space, a wait while it plays, Space again; each key chipped (a bare key has no keycap)."""
    return [
        {"action": "key", "keys": "space", "settle": 0,
         "chip": {"label": "KEY", "text": "Space  ·  play"}},
        {"action": "wait", "seconds": seconds, "settle": 0},
        {"action": "key", "keys": "space", "settle": settle,
         "chip": {"label": "KEY", "text": "Space  ·  stop"}},
    ]


def beats():
    return [
        {
            "name": "A counter",
            "zoom": False,  # a sheet: auto zoom chases its controls and loses the preview
            "caption": CAPTION,
            "say": "Choose Insert, Graphic. Under Data and Time, pick Counter, and click Insert. "
                   "Play it, and it counts up.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.1},
                {"cue": "Choose Insert", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.5},
                {"cue": "Under Data", "lead": 0.3},
                row("Data & Time", settle=0.4),
                {"cue": "pick Counter", "lead": 0.5},
                row("Counter", settle=0.8),
                {"cue": "click Insert", "lead": 0.3},
                insert(settle=0.5),
                {"cue": "Play it", "lead": 0.1},
                *play(2.3, settle=0.5),
            ],
        },
        {
            "name": "Its number",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the Graphic tab, type the final number, and then a label.",
            "steps": [
                {"cue": "type the final", "lead": 0.6},
                *retype("to", "240000", settle=0.4),
                {"cue": "then a label", "lead": 0.5},
                *retype("label", "raised for the wind farm", settle=1.8),
            ],
        },
        {
            "name": "A gauge",
            "zoom": False,
            "caption": CAPTION,
            "say": "Past it, open the same sheet, and double-click Gauge. Play it, and the needle "
                   "swings to its value. Type your own value, and name what it measures.",
            "steps": [
                {"action": "click", "target": {"ruler": GAUGE_AT}, "settle": 0.1},
                {"cue": "open the same", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.4},
                row("Data & Time", settle=0.2),
                {"cue": "double-click", "lead": 0.4},
                row("Gauge", settle=0.4, count=2),
                {"cue": "Play it", "lead": 0.1},
                *play(2.3, settle=0.2),
                {"cue": "Type your own", "lead": 0.4},
                *retype("value", "28", settle=0.4),
                {"cue": "name what", "lead": 0.3},
                *retype("label", "Wind speed", settle=1.8),
            ],
        },
        {
            "name": "A countdown",
            "zoom": False,
            "caption": CAPTION,
            "say": "Past the gauge, add a Countdown the same way. Click in the ruler to see it, "
                   "and start it from five seconds. Now play it from its first frame. It ticks "
                   "once a second, and the ring empties. At zero, it flashes.",
            "steps": [
                {"action": "click", "target": {"ruler": COUNTDOWN_AT}, "settle": 0.1},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.3},
                row("Data & Time", settle=0.2),
                row("Countdown", settle=0.3, count=2),
                {"cue": "Click in the ruler", "lead": 0.4},
                {"action": "click", "target": {"ruler": COUNTDOWN_AT + 1}, "settle": 0.2},
                {"cue": "start it from", "lead": 0.4},
                *retype("from", "5", settle=0.8),
                {"cue": "Now play it", "lead": 0.4},
                {"action": "click", "target": {"ruler": COUNTDOWN_AT}, "settle": 0.1},
                *play(5.9, settle=1.6),
            ],
        },
    ]


STORY = {
    "slug": "data-graphics",
    "format": "short",
    "pages": ["graphics/templates", "graphics/graphic-tab", "graphics/properties"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "chip_at": CHIPS,
    "title": {
        "kicker": "GRAPHICS",
        "title": "Data graphics",
        "subtitle": "A counter, a gauge and a countdown, with your own numbers.",
    },
    "intro": "Here are data graphics, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's data graphics, in Frame Job."},
    "about": {
        "title": "Data graphics in Frame Job",
        "description": "Data graphics in Frame Job: a Counter, a Gauge and a Countdown from the "
                       "Insert Graphic sheet's Data & Time templates, over a photo, with their "
                       "numbers and labels typed in the Graphic sub-tab and each one played. "
                       "Photo: Andrea Boldizsar on Unsplash.",
        "tags": ["Frame Job", "video editing", "motion graphics", "counter", "gauge", "countdown",
                 "templates", "macOS"],
    },
}
