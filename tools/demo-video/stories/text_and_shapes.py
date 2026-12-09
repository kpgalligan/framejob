"""Text and shapes (road map "feature-videos", batch 1): a text clip added with T and typed on the
canvas, its font and size, an outline and a backdrop over a bright sky, an arrow from Add Shape
pointing at the summit, and a typewriter reveal. A short video.

The media is `snowy-peak.jpg` (Drew Patrick Miller on Unsplash, from Doctored's photos folder; its
row is in footage/CREDITS.md): a white mountain under a bright, cloudy sky, so white words look
faint on it, and one summit for the arrow. `setup` places it on the first track at 0, trims it to 8 s,
scales it to fill the canvas and names it "Peak". Nothing else is set over MCP: the take adds the
text and the arrow.

The beats follow the editor's own paths:
- T is `EditorViewController.addTextClipAtPlayhead` (`EditorViewController+AddClips.swift`): "Title"
  at the playhead, 5 s long, on a new track because the picture has the front one, selected, and
  the Clip tab on its Text sub-tab. There is no menu item, so the key has a chip.
- A double-click on the clip opens the canvas's editor with all the text selected
  (`PreviewCanvasView.beginTextEditing`), so typing replaces it; Return applies it (one undo step,
  "Edit Text") and the keys go back to the canvas.
- Font, Outline, Backdrop and Reveal are `TextPane`'s sections, each closed by default. The family is
  Anton, which is bundled and has one face, so it looks the same on every Mac. Size is a field.
- Add Shape is `EditorViewController.showAddShapeMenu`, an `NSMenu` under the button with no menu
  item and no key of its own. `choose` on `timelinebar.addshape` picks from it (spec §11 FV-40):
  the click on the button is posted, so the menu opens on screen, the pointer is drawn to Arrow
  and clicks it, and the arrow lands as one undo step. Batch 1's take used ↓ four times and
  Return, which showed the highlight walking down but never the pointer on the item (retake 1).
- A new arrow is a 320 x 120 px box with the line from its bottom left to its top right, and its
  head at the end. Its body drags the box; the round handle at either end moves that end inside
  the box (`CanvasEndpointSession`, "Move Endpoint"), so the box goes beside the summit first. A
  new arrow's head and tail are cut by the box's edges (nothing draws outside it), so both ends are
  dragged inward, which draws the arrow whole. The box's foot snaps to the plate's middle.
- The reveal plays from 0.9 s, just before the words' clip starts at 1 s: take 1 started at 0.6 s
  and its middle still caught the canvas still empty under "They type on".
- Space plays and stops (`handleEditorCharacter`).

The layout is the two pilots', 1600 x 900 pt recorded, the timeline asked for 200 pt and the small
track height. Every app beat takes `"zoom": False`: the result is on the canvas. The chips sit over
the dark forest at the canvas's lower left, because the words and the arrow are in the sky where a
chip goes by default.
"""

import shutil
from pathlib import Path

PHOTO = "snowy-peak.jpg"
TICKS = 600000
FILL = 1920 / 2500  # the photo's width onto the canvas's; its height then covers 1080
WORDS = "Summit by noon"
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler
# The arrow beat's bar sits right of Add Shape (about x 507-541 in the cut): centred at x 776, as
# the others are, it hid the click on the button and the pointer going to it (retake 1, take 1).
ARROW_CAPTION = {"x": 200, "y": 310, "width": 1300}
NAVY, ORANGE = "#12324a", "#e8622c"

CENTER = [960, 540]         # canvas px: where a new clip lands
SKY = [520, 230]            # where the words go: no edge within a snap (14 px) of the canvas's
ARROW = [1200, 170]         # where the arrow's 320 x 120 box goes (its center); its foot is level
                            # with the words' middle, so the drag snaps there and nowhere else
TAIL, FROM = [1040, 230], [1056, 212]  # its start there, and where it is dragged
TIP, SUMMIT = [1360, 110], [1338, 136]  # its end, and the summit's edge
REST = [1560, 430]          # where the pointer rests after the aim, clear of the arrow
START = 0.9                 # the play starts here, just before the words' clip at 1 s


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Drew Patrick Miller | https://unsplash.com/photos/B7mIW-x3g9s, "
                    "under the Unsplash License (2500 x 1662, copied from Doctored's photos folder "
                    "for the Text and shapes video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 8 s, filling the canvas, named Peak."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 8 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": round(FILL, 4)}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Peak"}})


# The inspector's rows exist only once the text or the arrow is selected, so every step on them is
# `late`: `--check` leaves it out.
def section(title, state, settle=0.3):
    return {"action": "click", "target": {"section": title}, "state": state, "settle": settle,
            "late": True}


def tick(label, settle=0.5):
    """A section's own checkbox, which carries the section's name."""
    return {"action": "click", "target": {"label": label, "in": label}, "settle": settle,
            "late": True}


def slide(label, where, value, seconds=0.9, settle=0.4):
    return {"action": "slide", "target": {"slider": label, "in": where}, "value": value,
            "seconds": seconds, "settle": settle, "late": True}


def pick(label, where, color, settle=0.5):
    return {"action": "pick", "target": {"label": label, "in": where}, "color": color,
            "settle": settle, "late": True}


def choose(label, where, item, settle=0.5):
    return {"action": "choose", "target": {"label": label, "in": where}, "item": item,
            "settle": settle, "late": True}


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
            "name": "A text clip",
            "zoom": False,
            "caption": CAPTION,
            "say": "Press T to add a text clip. Double-click it, type, and press Return. In "
                   "Font, choose a family and a size. Then drag it into place.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.1},
                {"action": "click", "target": {"ruler": 1}, "settle": 0.1},
                {"cue": "Press T", "lead": 0.0},
                {"action": "key", "keys": "t", "settle": 0.5,
                 "chip": {"label": "KEY", "text": "T  ·  add text"}},
                {"cue": "Double-click it", "lead": 0.3},
                {"action": "click", "target": {"viewer": CENTER}, "count": 2, "settle": 0.3},
                {"action": "type", "text": WORDS, "rate": 14, "settle": 0.2},
                {"cue": "press Return", "lead": 0.0},
                {"action": "key", "keys": "return", "settle": 0.4,
                 "chip": {"label": "KEY", "text": "Return  ·  apply"}},
                {"cue": "In Font", "lead": 0.3},
                section("Font", True, settle=0.2),
                choose("Family", "Font", "Anton", settle=0.2),
                {"cue": "a size", "lead": 0.4},
                {"action": "click", "target": {"label": "Size", "in": "Font"}, "settle": 0.1,
                 "late": True},
                {"action": "key", "keys": "cmd+a", "settle": 0.05},
                {"action": "type", "text": "130", "rate": 10, "settle": 0.1},
                {"action": "key", "keys": "return", "settle": 0.4},
                {"cue": "drag it into place", "lead": 0.3},
                {"action": "drag", "from": {"viewer": CENTER}, "to": {"viewer": SKY},
                 "seconds": 1.0, "settle": 1.2},
            ],
        },
        {
            "name": "Outline and backdrop",
            "zoom": False,
            "caption": CAPTION,
            "say": "White words look faint on a bright sky. Tick Outline for a stroke around "
                   "each letter. Tick Backdrop for a plate behind them, and set its padding and "
                   "fill.",
            "steps": [
                section("Font", False, settle=0.2),
                {"cue": "Tick Outline", "lead": 0.8},
                section("Outline", True, settle=0.2),
                tick("Outline", settle=0.3),
                slide("Width", "Outline", 6, seconds=0.6, settle=1.3),
                section("Outline", False, settle=0.1),
                {"cue": "Tick Backdrop", "lead": 0.5},
                section("Backdrop", True, settle=0.2),
                tick("Backdrop", settle=0.3),
                {"cue": "set its padding", "lead": 0.3},
                slide("Padding", "Backdrop", 30, seconds=0.7, settle=0.2),
                pick("Fill", "Backdrop", NAVY, settle=1.6),
            ],
        },
        {
            "name": "An arrow",
            "zoom": False,
            "caption": ARROW_CAPTION,
            "say": "Click Add Shape and choose Arrow. In Stroke, make it wide and orange. Drag it "
                   "beside the words, then drag each end to aim it.",
            "steps": [
                {"action": "click", "target": {"ruler": 2.5}, "settle": 0.1},
                {"cue": "Click Add Shape", "lead": 0.3},
                {"action": "choose", "target": {"id": "timelinebar.addshape"}, "item": "Arrow",
                 "settle": 0.5,
                 "chip": {"label": "TIMELINE BAR", "text": "Add Shape ▸ Arrow"}},
                {"cue": "In Stroke", "lead": 0.3},
                section("Stroke", True, settle=0.2),
                slide("Width", "Stroke", 16, seconds=0.6, settle=0.2),
                pick("Color", "Stroke", ORANGE, settle=0.3),
                {"cue": "Drag it beside", "lead": 0.2},
                {"action": "drag", "from": {"viewer": CENTER}, "to": {"viewer": ARROW},
                 "seconds": 0.9, "settle": 0.3},
                {"cue": "drag each end", "lead": 0.3},
                {"action": "drag", "from": {"viewer": TAIL}, "to": {"viewer": FROM},
                 "seconds": 0.6, "settle": 0.2},
                {"action": "drag", "from": {"viewer": TIP}, "to": {"viewer": SUMMIT},
                 "seconds": 0.7, "settle": 0.2},
                # The pointer leaves the tip, which take 1's still showed under the cursor.
                {"action": "move", "target": {"viewer": REST}, "settle": 1.6},
            ],
        },
        {
            "name": "A reveal",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the words again, open Reveal, and choose Typewriter. They type on over "
                   "the first second.",
            "steps": [
                {"cue": "Select the words", "lead": 0.3},
                {"action": "click", "target": {"viewer": SKY}, "settle": 0.3},
                {"cue": "open Reveal", "lead": 0.2},
                section("Reveal", True, settle=0.2),
                {"cue": "choose Typewriter", "lead": 0.3},
                choose("Reveal", "Reveal", "Typewriter", settle=0.4),
                {"action": "click", "target": {"ruler": START}, "settle": 0.2},
                {"cue": "They type on", "lead": 0.2},
                *play(2.4, settle=1.8),
            ],
        },
    ]


STORY = {
    "slug": "text-and-shapes",
    "format": "short",
    "pages": ["text-and-shapes/text-clips", "text-and-shapes/edit-text-on-canvas",
              "text-and-shapes/text-style", "text-and-shapes/text-outline-and-backdrop",
              "text-and-shapes/shape-clips", "text-and-shapes/lines-and-arrows",
              "text-and-shapes/text-reveal"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "chip_at": {"x": 140, "y": 780},
    "captions": True,
    "title": {
        "kicker": "TEXT AND SHAPES",
        "title": "Text and shapes",
        "subtitle": "Put words on the picture, and point at what matters.",
    },
    "intro": "Text and shapes, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's text and shapes, in Frame Job."},
    "about": {
        "title": "Text and shapes in Frame Job",
        "description": "Text and shapes in Frame Job: T for a text clip, typing on the canvas, the "
                       "font and size, an outline and a backdrop so white words read on a bright "
                       "sky, an arrow from Add Shape aimed by its ends, and a typewriter reveal. "
                       "Photo: Drew Patrick Miller on Unsplash.",
        "tags": ["Frame Job", "video editing", "titles", "text", "arrow", "callout", "macOS"],
    },
}
