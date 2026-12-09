"""Motion graphics (road map "feature-videos" FV2, the second pilot): the Insert Graphic sheet
and its looping preview, a Title card and a Lower third over a picture, their text and the card's
colours changed in the Graphic sub-tab, a property animated by an action, a Bar chart from Data &
Time, and a custom graphic, with who should write one. A long video.

The media is `lookout-wall.jpg` (Joshua Earle on Unsplash, from Doctored's photos folder; its
row is in footage/CREDITS.md): a man on a stone wall above a hazy valley, 2592 x 1459, so it
fills the 16:9 canvas at scale 0.7407 and the lower third sits over the dark wall. `setup`
places it on the first track at 0, trims it to 21 s, scales it to fill and names it "Lookout".

The closing beat is the owner's (2026-12-08): custom graphics are best written by AI agents, over
MCP or with the Assistant in the app. Its graphic is `fj-trail.js`, a hike's elevation profile no
template draws. An AI agent wrote it, and `setup` puts it in the project over MCP as that route
does (`write_graphic` as `trail-map`, titled "Trail map", then `add_graphic_clip` at 15.5 s on a
new front track), so the chip "Written by an AI agent" says what happened. It is in the project
from the start, so the sheet opens on This Project. "Best" is advice: the beat opens Source, whose
Open in Editor is the way to write one by hand (site: `graphics/agents-and-graphics`,
`graphics/write-a-module`). The Assistant needs the person's own Anthropic key
(`assistant/set-up`): the line says so, and the take's copy has none, so the tab itself reads "Add
your Anthropic API key in Settings to use the assistant." No turn is sent and nothing is spent. An
agent of the person's own connects with Settings ▸ MCP ▸ Copy MCP Command
(`mcp/connect-a-client`).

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
named by `nth`: the Title card is the first, the Lower third the second. `setup` names the custom
one "Trail map".

The Title card's `from` and `to` are its gradient's top-left and bottom-right colours, each an
`OptionSwatchControl`. A person's click opens the macOS Colors panel; the driver's `pick` sets the
colour through the swatch's own press and the panel's action with the panel never shown (spec §11
FV-35), one undo step each ("Graphic from", "Graphic to"), so the line names the colours, not the
panel. The gradient was chosen over the Lower third's accent because it changes the whole frame;
the accent is a bar 12 px wide.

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
TEAL, ORANGE = "#0b5563", "#e07a2f"  # the title card's new gradient, chosen on render_frame trials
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
    """The photo on the first track at 0 for 21 s, filling the canvas, named Lookout; the custom
    graphic written into the project and placed at 15.5 s for 5 s on a new front track."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 21 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": round(FILL, 4)}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Lookout"}})
    source = (Path(__file__).resolve().parent.parent / "graphics" / "fj-trail.js").read_text()
    written = client.call_with("write_graphic", {
        "project": project, "name": "trail-map",
        "source": source.replace('name: "Frame Job trail map"', 'name: "Trail map"')})
    if not written.get("ok") or written.get("diagnostics"):
        raise RuntimeError(f"trail-map: {written.get('diagnostics')}")
    front = client.call_with("add_track", {"project": project, "name": "Track 2"})["new_tracks"][0]
    trail = client.call_with("add_graphic_clip", {
        "project": project, "track": front, "name": "trail-map", "at": int(15.5 * TICKS),
        "duration": 5 * TICKS})["new_clips"][0]
    client.call_with("set_clip", {"project": project, "clips": [trail],
                                  "patch": {"name": "Trail map"}})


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


def pick(label, color, settle=0.8):
    """A property's swatch set to a colour (FV-35: the click is drawn, no Colors panel shows)."""
    return {"action": "pick", "target": {"label": label, "in": "Properties"}, "color": color,
            "settle": settle, "late": True}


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
            "say": "Choose Insert, Graphic. The preview plays each graphic on a loop.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Choose Insert", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.8},
                {"cue": "The preview plays", "lead": 0.2},
                row("Data & Time", settle=1.5),
                row("Titles & Text", settle=0.4),
                row("Title card", settle=1.4),
            ],
        },
        {
            "name": "A title card",
            "zoom": False,
            "caption": CAPTION,
            "say": "Click Insert. It lands at the playhead, above the picture.",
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
            "say": "In the Graphic tab, type your own title. Press Return, and the card draws it.",
            "steps": [
                {"cue": "type your own", "lead": 0.6},
                *retype("title", "Above the Valley", settle=1.6),
            ],
        },
        {
            "name": "Its colours",
            "zoom": False,
            "caption": CAPTION,
            "say": "Its swatches set the gradient: from teal, to orange.",
            "steps": [
                {"cue": "from teal", "lead": 0.5},
                pick("from", TEAL, settle=0.6),
                {"cue": "to orange", "lead": 0.3},
                pick("to", ORANGE, settle=1.6),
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
                row("Lower third", settle=0.7),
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
                row("Bar chart", settle=0.6),
                insert(settle=0.5),
                *play(2.3, settle=0.8, at=CHIP_RIGHT),  # the default top left covers its title
            ],
        },
        {
            "name": "Your own graphics",
            "zoom": False,
            "caption": CAPTION,
            "say": "A custom graphic is a small program too. It's best to have an AI agent write "
                   "it. Ask the Assistant in the app, with your Anthropic key. Or connect your own "
                   "agent over MCP.",
            "steps": [
                {"action": "click", "target": {"ruler": 16.2}, "settle": 0.1},
                {"action": "click", "target": {"clip": "Trail map", "at": 0.5}, "settle": 0.1},
                {"cue": "a small program", "lead": 0.4},
                {"action": "click", "target": {"section": "Source"}, "state": True, "settle": 0.5,
                 "late": True, "chip": {"label": "SOURCE", "text": "trail-map.js"}},
                {"cue": "best to have", "lead": 0.3},
                {"action": "key", "keys": "space", "settle": 0,
                 "chip": {"label": "CUSTOM GRAPHIC", "text": "Written by an AI agent"}},
                {"action": "wait", "seconds": 2.6},
                {"action": "key", "keys": "space", "settle": 0.2},
                {"cue": "Ask the Assistant", "lead": 0.3},
                {"action": "click", "target": {"tab": "Assistant"}, "settle": 0.5,
                 "chip": {"label": "IN THE APP", "text": "Assistant  ·  your Anthropic key"}},
                {"cue": "Or connect", "lead": 0.2},
                # The pointer rests on Open Settings…, where the MCP section is too.
                {"action": "move", "target": {"button": "Open Settings…"}, "settle": 2.0,
                 "late": True,
                 "chip": {"label": "YOUR OWN AGENT",
                          "text": "Settings ▸ MCP ▸ Copy MCP Command"}},
            ],
        },
    ]


STORY = {
    "slug": "motion-graphics",
    "format": "long",
    "pages": ["graphics/insert-a-graphic", "graphics/templates", "graphics/properties",
              "graphics/animate-properties", "graphics/agents-and-graphics"],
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
            "say": "A graphic is a small program in your project. It draws each frame fresh.",
            "tail": 1.2,
            "overlays": [{
                "name": "fj-graphic",
                "props": {"scene": "module", "title": "A GRAPHIC",
                          "footer": "CLIP  ▸  GRAPHIC"},
                "mark_words": ["small program", "It draws", "each frame"],
            }],
        },
        {
            "name": "Properties",
            "say": "It names what you can change: text, colours and numbers. The inspector turns "
                   "each one into a control.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-graphic",
                "props": {"scene": "props", "title": "PROPERTIES",
                          "footer": "CLIP  ▸  GRAPHIC  ▸  PROPERTIES"},
                "mark_words": ["text", "colours", "numbers", "The inspector"],
            }],
        },
        {
            "name": "Templates",
            "say": "Frame Job comes with 23 templates. Inserting one copies it into your project, "
                   "yours to change.",
            "tail": 0.9,
            "overlays": [{
                "name": "fj-graphic",
                "props": {"scene": "templates", "title": "23 TEMPLATES",
                          "footer": "INSERT  ▸  GRAPHIC…"},
                "mark_words": ["Frame Job comes", "23 templates", "copies it"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's motion graphics, in Frame Job."},
    "about": {
        "title": "Motion graphics in Frame Job",
        "description": "Motion graphics in Frame Job: Insert ▸ Graphic… and its looping preview, "
                       "a Title card and a Lower third over a photo, their text and the card's "
                       "colours changed in the Graphic sub-tab, a property animated with an "
                       "action, a Bar chart from Data & Time, and a custom graphic written by an "
                       "AI agent: the Assistant in the app, with your own Anthropic key, or your "
                       "own agent over MCP. Photo: Joshua Earle on Unsplash.",
        "tags": ["Frame Job", "video editing", "motion graphics", "titles", "lower third",
                 "templates", "macOS"],
    },
}
