"""Social graphics (road map "feature-videos", batch 1): the Insert Graphic sheet's Social & YouTube
templates, the four of them looped in its preview, then three placed over a picture: a Subscribe
button played through its click and its bell, a Handle tag with an invented handle typed in and its
glyph chosen, and an End screen with an invented channel name typed in as its title. A short video.

The media is `skatepark-sunset.jpg` (Matteo Paganelli on Unsplash, from Doctored's photos folder;
its row is in footage/CREDITS.md): a skater over a concrete bowl at sunset, 4022 x 2681, so it fills
the 16:9 canvas at scale 0.4774 and the Subscribe button and the Handle tag sit over the grey
concrete at the canvas's foot. `setup` places it on the first track at 0, trims it to 20 s, scales
it to fill and names it "Skatepark". Nothing else is set over MCP: the take inserts every graphic.

The handle `@duskcarve` and the channel name "Dusk Carve" are made up for this video and name no
real person, channel or company.

The beats follow the editor's own paths:
- Insert ▸ Graphic… is `EditorViewController.showGraphicBrowser` (`AppDelegate+GraphicMenu`),
  which puts up `GraphicBrowserSheetController`: the categories (`GraphicCatalog.categories`, This
  Project first once the project holds a module, then the bundled ones alphabetically), the chosen
  category's graphics sorted by title, and `GraphicPreviewPlayer` looping the chosen one. A
  category's row chooses its first graphic (`categoryChanged`), so Social & YouTube opens on End
  screen; the line names the four in the list's own order.
- Insert, and a double-click on a template's row, are `insertClicked`: one call of the editor's
  `insertGraphic(from:grouped:)`, the template copied into the project's graphics folder and its
  clip placed at the playhead on the front track if it has room, else on a new track above (one
  undo step, "Insert Graphic"). The clip is selected and the Clip tab shows its Graphic sub-tab.
- Space plays and stops (`handleEditorCharacter`). The Subscribe button's first click lands 40 % of
  the way through its 5 s, the bell pops in and is clicked 26 frames later, and its exit starts at
  4.5 s (the template's `render`), so it is played from its first frame for about four seconds.
- The Properties rows are `GraphicSchemaRows.row`: a string is an `InspectorNameField` right of its
  label, committed when editing ends (Return); an enum is an `OptionPopupControl`, chosen through
  its own `itemPicked(_:)`. With no action selected a row writes `set_graphic` to the clip
  ("Graphic handle", "Graphic glyph", "Graphic title").
- A clip placed at the playhead shows the graphic's first frame, where the Handle tag and the End
  screen have not drawn yet, so a click in the ruler a second or two in shows each one settled.
  The End screen's first frame is its bare card, which hides the photo (a card fills the frame,
  `graphics/templates`): its line says so while it shows, and the ruler click lands on "Its two
  spaces". Each typed property is the last thing its line names, so the typing lands on its words
  (take 1 typed both about 2.4 s late, behind the ruler click and the pointer's glides).

The layout is Motion graphics': 1600 x 900 pt recorded, the timeline asked for 200 pt with the small
track height, so both tracks show. Every app beat takes `"zoom": False` and none a `focus`: each
result reads on the canvas. The first beat's caption sits over the sheet's empty lists; the others
sit under the canvas, clear of the graphics at its foot, and the later inserts are a double-click on
the row, so no caption has to clear the sheet's button row.
"""

import shutil
from pathlib import Path

PHOTO = "skatepark-sunset.jpg"
TICKS = 600000
FILL = 1920 / 4022  # the photo's width onto the canvas's; its height then covers 1080
HANDLE = "@duskcarve"
CHANNEL = "More from Dusk Carve"
CAPTION = {"x": -184, "y": 310, "width": 1300}  # under the canvas, clear of the ruler
# Over the sheet's empty lists, under its preview's description and above its button row, room for
# two lines.
SHEET_CAPTION = {"x": -184, "y": 150, "width": 1300}
# The End screen's Return chip goes to the canvas's lower left, which the card leaves empty: at the
# default top left it ends 17 px short of the typed title (the trial's snapshot).
CHIP_LOW = {"x": 96, "y": 760}  # above a two-line caption under the canvas
TAG_AT, END_AT = 5.5, 10  # seconds: past the Subscribe button's 5 s, and past the Handle tag's 4 s


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Matteo Paganelli | https://unsplash.com/photos/FhHGPO3aMsU, "
                    "under the Unsplash License (4022 x 2681, copied from Doctored's photos folder "
                    "for the Social graphics video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 20 s, filling the canvas, named Skatepark."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 20 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": round(FILL, 4)}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Skatepark"}})


# The sheet's rows and buttons and the inspector's rows exist only once the sheet is up or the
# graphic is selected, so every step on them is `late`: `--check` leaves it out.
def row(name, settle=0.6, count=1):
    step = {"action": "click", "target": {"row": name}, "settle": settle, "late": True}
    if count > 1:
        step["count"] = count
    return step


def retype(label, text, settle=0.8, chip_at=None):
    """A click into a property's field, ⌘A, the new text, and Return, which commits it; Return's
    chip at `chip_at` (x, y) when given. The pointer's glide to the field is half a second: at the
    default (about 0.85 s from the ruler, take 1) the typing trailed its words."""
    return [
        {"action": "click", "target": {"label": label, "in": "Properties"}, "glide": 0.5,
         "settle": 0.2, "late": True},
        {"action": "key", "keys": "cmd+a", "settle": 0.1},
        {"action": "type", "text": text, "rate": 18, "settle": 0.2},
        {"action": "key", "keys": "return", "settle": settle,
         "chip": {"label": "KEY", "text": "Return  ·  apply", **(chip_at or {})}},
    ]


def play(seconds, settle=1.0):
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
            "name": "Social & YouTube",
            "zoom": False,  # a sheet: auto zoom chases its controls and loses the preview
            "caption": SHEET_CAPTION,
            "say": "Choose Insert, Graphic, then Social and YouTube. It holds an End screen, a "
                   "Handle tag, a Social popup, and a Subscribe button.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Choose Insert", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.6},
                {"cue": "then Social", "lead": 0.3},
                row("Social & YouTube", settle=0.4),
                {"cue": "a Handle tag", "lead": 0.2},
                row("Handle tag", settle=0.4),
                {"cue": "a Social popup", "lead": 0.2},
                row("Social popup", settle=0.4),
                {"cue": "a Subscribe button", "lead": 0.2},
                row("Subscribe button", settle=1.6),
            ],
        },
        {
            "name": "A subscribe button",
            "zoom": False,
            "caption": CAPTION,
            "say": "Click Insert, and play it. A cursor clicks the button, then rings the bell.",
            "steps": [
                {"cue": "Click Insert", "lead": 0.2},
                {"action": "click", "target": {"id": "graphicbrowser.insert"}, "settle": 0.5,
                 "late": True},
                {"cue": "play it", "lead": 0.1},
                *play(4.0, settle=1.8),
            ],
        },
        {
            "name": "Your handle",
            "zoom": False,
            "caption": CAPTION,
            "say": "Past it, open the same sheet, and double-click Handle tag. Click in the ruler "
                   "to see it. Type your own handle, and choose a glyph.",
            "steps": [
                {"action": "click", "target": {"ruler": TAG_AT}, "settle": 0.1},
                {"cue": "open the same", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.4},
                row("Social & YouTube", settle=0.2),
                {"cue": "double-click", "lead": 0.4},
                row("Handle tag", settle=0.3, count=2),
                {"cue": "Click in the ruler", "lead": 0.5},
                {"action": "click", "target": {"ruler": TAG_AT + 1.5}, "glide": 0.5,
                 "settle": 0.3},
                {"cue": "Type your own", "lead": 0.5},
                *retype("handle", HANDLE, settle=0.3),
                {"cue": "choose a glyph", "lead": 0.4},
                {"action": "choose", "target": {"label": "glyph", "in": "Properties"},
                 "item": "camera", "glide": 0.4, "settle": 1.8, "late": True},
            ],
        },
        {
            "name": "An end screen",
            "zoom": False,
            "caption": CAPTION,
            "say": "Then add an End screen the same way. It's a card, so it hides the picture "
                   "under it. Its two spaces are placeholders, for the videos you add when you "
                   "publish. Type your channel's name in its title.",
            "steps": [
                {"action": "click", "target": {"ruler": END_AT}, "settle": 0.1},
                {"cue": "add an End screen", "lead": 0.3},
                {"action": "menu", "path": ["Insert", "Graphic…"], "settle": 0.4},
                row("Social & YouTube", settle=0.2),
                row("End screen", settle=0.4, count=2),
                {"cue": "Its two spaces", "lead": 0.5},
                {"action": "click", "target": {"ruler": END_AT + 2}, "glide": 0.5,
                 "settle": 0.3},
                {"cue": "Type your channel's", "lead": 0.5},
                *retype("title", CHANNEL, settle=2.2, chip_at=CHIP_LOW),
            ],
        },
    ]


STORY = {
    "slug": "social-graphics",
    "format": "short",
    "pages": ["graphics/templates", "graphics/properties"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "GRAPHICS",
        "title": "Social graphics",
        "subtitle": "A subscribe button, your handle and an end screen.",
    },
    "intro": "Here are social graphics, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's social graphics, in Frame Job."},
    "about": {
        "title": "Social graphics in Frame Job",
        "description": "Social graphics in Frame Job: the Insert Graphic sheet's Social & YouTube "
                       "templates, then a Subscribe button played through its click and its bell, "
                       "a Handle tag with your own handle and glyph, and an End screen with your "
                       "channel's name, all over a photo and changed in the Graphic sub-tab. The "
                       "handle and the channel are made up. Photo: Matteo Paganelli on Unsplash.",
        "tags": ["Frame Job", "video editing", "motion graphics", "subscribe button",
                 "end screen", "social media", "templates", "macOS"],
    },
}
