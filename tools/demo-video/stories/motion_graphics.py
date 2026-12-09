"""Motion graphics (road map "feature-videos" FV2, the second pilot): the Insert Graphic sheet
and its looping preview, a Title card and a Lower third over a picture, their text changed in
the Graphic sub-tab, a property animated by an action, and a Bar chart from Data & Time. A long
video.

The media is `lookout-wall.jpg` (Joshua Earle on Unsplash, from Doctored's photos folder; its
row is in footage/CREDITS.md): a man on a stone wall above a hazy valley, 2592 x 1459, so it
fills the 16:9 canvas at scale 0.7407 and the lower third sits over the dark wall. `setup`
places it on the first track at 0, trims it to 16 s, scales it to fill and names it "Lookout".
No graphic is in the project when the take starts, so the sheet opens on Data & Time.

The beats follow the editor's own paths:
- Insert ▸ Graphic… is `EditorViewController.showGraphicBrowser` (`AppDelegate+GraphicMenu`),
  which puts up `GraphicBrowserSheetController`: the categories (`GraphicCatalog.categories`,
  This Project first once the project holds a module, then the bundled ones alphabetically),
  the chosen category's graphics sorted by title, and `GraphicPreviewPlayer` looping the chosen
  one over a checkerboard. A category's row chooses its first graphic (`categoryChanged`); the
  sheet opens on the first category's first graphic.
- Insert is `insertClicked`, one call of the editor's `insertGraphic(from:grouped:)` for a
  template (the template copied into the project's graphics folder, then placed at the playhead
  on the front track if it has room, else a new track above; one undo step "Insert Graphic").
  The clip is selected and the Clip tab shows its Graphic sub-tab.
- The Properties rows are `GraphicSchemaRows.row`: a string is an `InspectorNameField` right of
  its label, committed when editing ends (Return); a number with a min and a max is a slider.
  With no action selected a row writes `set_graphic` to the clip ("Graphic <label>").
- Clip ▸ Add Action (⌥⌘K) is `addActionAtPlayheadCommand` (1 s at the playhead, selected); a
  click on its band parks the playhead at its end and selects it
  (`EditorViewController.selectAction(_:on:)`), and with an action selected a Properties row
  writes the action's END (`set_action_end` naming `graphic.props.<key>`), so the number ramps
  along the action's curve (spec §11 G-34).
- Space plays and stops (`handleEditorCharacter`).

A clip of a graphic reads "Graphic" on the timeline until it is named, so the action's band is
named by `nth`: the Title card is the first, the Lower third the second.

Not here: changing a colour. Every bundled template's colour is an `OptionSwatchControl`, which
opens the shared color panel, and the demo driver refuses `pick` (spec §11 FV-6 (c)), so no step
can set one; that beat waits for the driver (reported to the orchestrator, 2026-12-08).

The layout is the Film in 3D pilot's, 1600 x 900 pt recorded and the timeline asked for 200 pt,
with the small track height (`-FrameJobTimelineTrackHeight 0`, the person's own layout): at the
default the 168 pt timeline showed only the graphics track once the title card landed (the trial
of 2026-12-08). Every app beat takes `"zoom": False` (the pilot's lesson) and none a `focus`: a
focus on an inspector field clamps to the window's right and crops the canvas's left, where the
lower third sits, and each result reads large on the canvas. In a sheet beat the caption sits over
the sheet's empty lists, since at the canvas's foot it covered the sheet's button row (take 1);
the Bar chart's Space chips sit at the canvas's top right, clear of its title.
"""

import shutil
from pathlib import Path

PHOTO = "lookout-wall.jpg"
TICKS = 600000
FILL = 1920 / 2592  # the photo's width onto the canvas's; its height then covers 1080
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler
# In a sheet beat, over the sheet's empty lists and under its preview's description, so the
# sheet's button row (Export…, From File…, Cancel, Insert) stays clear (take 1 covered it).
SHEET_CAPTION = {"x": -184, "y": 130, "width": 1300}
CHIP_RIGHT = {"x": 1090, "y": 190}  # a chip over the canvas's top right, clear of a card's title


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Joshua Earle | https://unsplash.com/photos/CND1MBxLA6M, under "
                    "the Unsplash License (2592 x 1459, copied from Doctored's photos folder for "
                    "the Motion graphics video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 16 s, filling the canvas, named Lookout."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 16 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": round(FILL, 4)}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Lookout"}})


# The sheet's rows and buttons and the inspector's rows exist only once the sheet is up or the
# graphic is selected, so every step on them is `late`: `--check` leaves it out.
def row(name, settle=0.6):
    return {"action": "click", "target": {"row": name}, "settle": settle, "late": True}


def insert(settle=0.8):
    return {"action": "click", "target": {"id": "graphicbrowser.insert"}, "settle": settle,
            "late": True}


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


def play(seconds, settle=1.0, at=None):
    """Space, a wait while it plays, Space again; each key chipped (a bare key has no keycap),
    the chips at `at` (x, y) when given."""
    place = dict(at or {})
    return [
        {"action": "key", "keys": "space", "settle": 0,
         "chip": {"label": "KEY", "text": "Space  ·  play", **place}},
        {"action": "wait", "seconds": seconds},
        {"action": "key", "keys": "space", "settle": settle,
         "chip": {"label": "KEY", "text": "Space  ·  stop", **place}},
    ]


def beats():
    return [
        {
            "name": "The Insert Graphic sheet",
            "zoom": False,  # a sheet: auto zoom chases its controls and loses the preview
            "caption": SHEET_CAPTION,
            "say": "Choose Insert, Graphic. Pick a category on the left. The preview plays the "
                   "chosen graphic on a loop.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Choose Insert", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 1.4},
                {"cue": "Pick a category", "lead": 0.2},
                row("Screencast", settle=1.3),
                row("Social & YouTube", settle=1.3),
                {"cue": "The preview plays", "lead": 0.2},
                row("Titles & Text", settle=0.8),
                row("Title card", settle=2.0),
            ],
        },
        {
            "name": "A title card",
            "zoom": False,
            "caption": CAPTION,
            "say": "Click Insert. The title card lands at the playhead, above the picture.",
            "steps": [
                {"cue": "Click Insert", "lead": 0.2},
                insert(settle=0.6),
                {"cue": "above the picture", "lead": 0.3},
                {"action": "click", "target": {"ruler": 2}, "settle": 1.6},
            ],
        },
        {
            "name": "Its title",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the Graphic tab, click the title field and type your own. Press Return, and "
                   "the card draws it.",
            "steps": [
                {"cue": "click the title", "lead": 0.2},
                *retype("title", "Above the Valley", settle=1.6),
            ],
        },
        {
            "name": "A lower third",
            "zoom": False,
            "caption": SHEET_CAPTION,
            "say": "Move the playhead past it, and insert a Lower third the same way.",
            "steps": [
                {"cue": "Move the playhead", "lead": 0.2},
                {"action": "click", "target": {"ruler": 4.5}, "settle": 0.3},
                {"cue": "insert a Lower third", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.6},
                row("Titles & Text", settle=0.4),
                row("Lower third", settle=1.0),
                insert(settle=0.4),
                {"action": "click", "target": {"ruler": 6.2}, "settle": 1.4},
            ],
        },
        {
            "name": "Its name and line",
            "zoom": False,
            "caption": CAPTION,
            "say": "Type a name in Title, and a second line in subtitle.",
            "steps": [
                {"cue": "Type a name", "lead": 0.2},
                *retype("Title", "Ridge Lookout", settle=0.4),
                {"cue": "a second line", "lead": 0.2},
                *retype("subtitle", "Day three, above the valley", settle=1.5),
            ],
        },
        {
            "name": "Animate a property",
            "zoom": False,
            "caption": CAPTION,
            "say": "Choose Clip, Add Action, and click its band. Raise size, and the name grows "
                   "over one second.",
            "steps": [
                {"cue": "Choose Clip, Add Action", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Add Action"], "settle": 0.3},
                {"cue": "click its band", "lead": 0.2},
                {"action": "click", "target": {"action": {"clip": "Graphic", "nth": 1,
                                                          "number": 1}},
                 "settle": 0.3, "late": True},
                {"cue": "Raise size", "lead": 0.3},
                {"action": "slide", "target": {"slider": "size", "in": "Properties"},
                 "value": 104, "seconds": 1.0, "settle": 0.3, "late": True},
                {"cue": "the name grows", "lead": 0.1},
                {"action": "click", "target": {"ruler": 5.7}, "settle": 0.2},
                *play(2.2, settle=1.2),
            ],
        },
        {
            "name": "A bar chart",
            "zoom": False,
            "caption": SHEET_CAPTION,
            "say": "From Data and Time, insert a Bar chart.",
            "steps": [
                {"action": "click", "target": {"ruler": 10}, "settle": 0.2},
                {"cue": "From Data and Time", "lead": 0.2},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.5},
                row("Data & Time", settle=0.4),
                row("Bar chart", settle=0.8),
                insert(settle=1.2),  # the sheet fades and the chart lands before the beat ends
            ],
        },
        {
            "name": "Its bars",
            "zoom": False,
            "caption": CAPTION,
            "say": "Its bars grow one after another.",
            "steps": [
                {"cue": "Its bars grow", "lead": 0.1},
                *play(3.2, settle=1.2, at=CHIP_RIGHT),  # the default top left covers its title
            ],
        },
    ]


STORY = {
    "slug": "motion-graphics",
    "format": "long",
    "pages": ["graphics/insert-a-graphic", "graphics/templates", "graphics/properties",
              "graphics/animate-properties"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "GRAPHICS",
        "title": "Motion graphics",
        "subtitle": "Titles, lower thirds and charts, drawn fresh on every frame.",
    },
    "intro": "Here's motion graphics, in Frame Job.",
    "explain": [
        {
            "name": "A small program",
            "say": "A graphic is a small program kept in your project. It draws each frame "
                   "fresh, and it's clear wherever it draws nothing.",
            "tail": 1.2,
            "overlays": [{
                "name": "fj-graphic",
                "props": {"scene": "module", "title": "A GRAPHIC",
                          "footer": "CLIP  ▸  GRAPHIC"},
                "mark_words": ["small program", "each frame", "clear wherever"],
            }],
        },
        {
            "name": "Properties",
            "say": "It names what you can change: text, colours and numbers. The inspector turns "
                   "each one into a control.",
            "tail": 1.2,
            "overlays": [{
                "name": "fj-graphic",
                "props": {"scene": "props", "title": "PROPERTIES",
                          "footer": "CLIP  ▸  GRAPHIC  ▸  PROPERTIES"},
                "mark_words": ["text", "colours", "numbers", "The inspector"],
            }],
        },
        {
            "name": "Templates",
            "say": "Frame Job comes with 23 templates in four categories. Inserting one copies it "
                   "into your project, yours to change.",
            "tail": 1.2,
            "overlays": [{
                "name": "fj-graphic",
                "props": {"scene": "templates", "title": "23 TEMPLATES",
                          "footer": "INSERT  ▸  GRAPHIC…"},
                "mark_words": ["23 templates", "four categories", "copies it"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's motion graphics, in Frame Job."},
    "about": {
        "title": "Motion graphics in Frame Job",
        "description": "Motion graphics in Frame Job: Insert ▸ Graphic… and its looping preview, "
                       "a Title card and a Lower third over a photo, their text changed in the "
                       "Graphic sub-tab, a property animated with an action, and a Bar chart "
                       "from Data & Time. Photo: Joshua Earle on Unsplash.",
        "tags": ["Frame Job", "video editing", "motion graphics", "titles", "lower third",
                 "templates", "macOS"],
    },
}
