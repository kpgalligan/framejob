"""Nests (road map "feature-videos", batch 1): a photo, a title and a shape selected on the timeline
and nested into one clip, the nest shrunk by a corner and moved as one clip, a second clip of the
same nest made with an ⌥-drag and moved across, and one copy opened to change the title inside,
which both copies then show. A short video.

The media is `motel-sign.jpg` (Steven Lewis on Unsplash, from Doctored's photos folder; its row is
in footage/CREDITS.md): an old MOTEL sign on a pole against a blue sky, 1545 x 1024, so it fills
the 16:9 canvas at scale 1920 / 1545. `setup` places it on the first track at 0 for 8 s, named
"Motel sign"; a red rounded panel (a shape clip, named "Panel") on a second track and the title
"VACANCY" (a text clip in Anton, named "Vacancy") on a third, both over the pole's foot, where a
real motel hangs its vacancy sign. The canvas's own background is set to a sand colour, so the
shrunk nest sits on something; it is the project's, not a clip, so it never enters the nest.

The beats follow the editor's own paths:
- A click on a clip selects it and ⇧-click adds one (`TimelineView.selectClip`, ⇧ toggles).
- Clip ▸ Nest (⌘G) is `EditorViewController.nestSelection` (`EditorViewController+Nest.swift`):
  one `nest` op, one undo step "Nest", the nest clip on the front-most track the selection used,
  named "Nest 1", and selected (the id-set difference), so its box takes handles at once. The
  two tracks it emptied stay, as empty tracks.
- A canvas drag on a corner handle is `CanvasScaleSession`: a nest takes `video.scale` only, so a
  corner scales it uniformly with the opposite corner pinned. The top-left handle sits at the
  canvas's (0, 0), inside the overlay's visible rect (the bottom-right one sits on its far edge).
  A drag inside the box is `CanvasMoveSession`. Each is one undo step.
- An ⌥-drag of a clip is `ClipDragSession` with `duplicating`: dropped above the top lane (on the
  ruler, at the time it was grabbed) it is `add_track` at the front and one `duplicate` there,
  one undo step "Duplicate Clips": a second clip showing the same nest, with the original's
  transform. A canvas press hits the front-most box, so the drag after it moves the copy.
- A double-click on a nest clip on the timeline is `TimelineView.beginGesture`'s nest branch ->
  `EditorViewController.openNest(clipID:)` (`EditorViewController+NestScope.swift`): the timeline
  and the canvas show the nest's own tracks and its full frame, the breadcrumb names it, and it
  is no undo step. A double-click on the title on the canvas edits its words with all of them
  selected (`PreviewCanvasView.doubleClicked` -> `beginTextEditing`); Left puts the caret before
  them, "NO " is typed, and Return applies the words ("Edit Text"). Clip ▸ Close Nest (⌘↑) is `closeNestCommand` -> `leaveNest`, which re-selects the clip
  it went in through.

The layout is the pilots', 1600 x 900 pt recorded, the timeline asked for 200 pt and the small
track height (text and shape lanes are 30 pt there, a picture or nest lane 54 pt), so the three
clips, and later both nest clips, are on screen together; the first beat fits the timeline, so
the 8 s clips run its width. Every app beat takes `"zoom": False` and none a focus: the canvas
shows each result, and the timeline's bars read at 1080p once fitted.
"""

import shutil
from pathlib import Path

PHOTO = "motel-sign.jpg"
TICKS = 600000
FILL = 1920 / 1545  # the photo's width onto the canvas's; its height then covers 1080
SAND = [0.93, 0.87, 0.76, 1.0]  # the canvas's background, behind the shrunk nest
RED, CREAM = [0.84, 0.18, 0.22, 1.0], [1.0, 0.97, 0.9, 1.0]
SIGN_Y = 395  # the panel's and the title's centre below the canvas's centre, over the pole's foot
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler

# Canvas pixels. The nest's top-left corner is dragged from (0, 0) to SHRINK: with the bottom-right
# corner pinned that is scale 0.45 (864 x 486 px, its box then (1056, 594)-(1920, 1080)). Its middle
# is then dragged to LEFT, and the copy's from there to RIGHT: two 864 px boxes, 48 px from the
# canvas's sides and 96 px apart, both centred on the canvas's middle line.
SHRINK = [1056, 594]
SHRUNK = [1488, 837]
LEFT, RIGHT = [480, 540], [1440, 540]
TITLE = [960, 540 + SIGN_Y]  # the title inside the nest, at the nest's full size


def make_photo(path):
    """The photo copied from Doctored's photos folder, and its row in footage/CREDITS.md."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    credits = path.parent / "CREDITS.md"
    if f"`{PHOTO}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{PHOTO}` | Steven Lewis | https://unsplash.com/photos/KW7feTv6dIs, under "
                    "the Unsplash License (1545 x 1024, copied from Doctored's photos folder for "
                    "the Nests video) |\n")


def setup(client, take):
    """The photo on the first track at 0 for 8 s, filling the canvas; the red panel and the title
    VACANCY on two tracks above it; the canvas's background sand."""
    project = take["project"]

    def call(tool, arguments):
        return client.call_with(tool, dict(arguments, project=project))

    call("set_canvas", {"background": SAND})
    track = call("get_project", {})["project"]["tracks"][0]["id"]
    photo = call("add_clip", {"track": track, "media": take["media"][PHOTO], "at": 0})
    photo = photo["new_clips"][0]
    call("trim_end", {"clip": photo, "to": 8 * TICKS})
    call("set_video", {"clips": [photo], "patch": {"scale": round(FILL, 4)}})
    call("set_clip", {"clips": [photo], "patch": {"name": "Motel sign"}})

    shapes = call("add_track", {"name": "Track 2"})["new_tracks"][0]
    panel = call("add_shape_clip", {
        "track": shapes, "at": 0, "duration": 8 * TICKS,
        "shape": {"kind": "rectangle", "width": 780, "height": 190, "radius": 26, "fill": RED,
                  "stroke": {"width": 8, "color": CREAM}}})["new_clips"][0]
    call("set_video", {"clips": [panel], "patch": {"y": SIGN_Y}})
    call("set_clip", {"clips": [panel], "patch": {"name": "Panel"}})

    words = call("add_track", {"name": "Track 3"})["new_tracks"][0]
    title = call("add_text_clip", {
        "track": words, "at": 0, "duration": 8 * TICKS,
        "text": {"content": "VACANCY", "font": "Anton-Regular", "size": 140,
                 "color": CREAM, "tracking": 0.06}})["new_clips"][0]
    call("set_video", {"clips": [title], "patch": {"y": SIGN_Y}})
    call("set_clip", {"clips": [title], "patch": {"name": "Vacancy"}})


def clip(name, at=0.5, **ref):
    return {"clip": name, "at": at, **ref}


def beats():
    return [
        {
            "name": "Nest three clips",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the photo, the title and the shape. Choose Clip, Nest. Now they're one "
                   "clip: a nest.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.2},
                {"cue": "Select the photo", "lead": 0.2},
                {"action": "click", "target": clip("Motel sign", 0.3), "settle": 0.2},
                {"cue": "the title", "lead": 0.1},
                {"action": "click", "target": clip("Vacancy", 0.3), "modifiers": ["shift"],
                 "settle": 0.2, "chip": {"label": "SHIFT-CLICK", "text": "Add to the selection"}},
                {"cue": "the shape", "lead": 0.1},
                {"action": "click", "target": clip("Panel", 0.3), "modifiers": ["shift"],
                 "settle": 0.3},
                {"cue": "Choose Clip, Nest", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Nest"], "settle": 1.8},
            ],
        },
        {
            "name": "Move it as one",
            "zoom": False,
            "caption": CAPTION,
            "say": "It scales and moves as one. Drag a corner to shrink it, then drag it aside.",
            "steps": [
                {"cue": "Drag a corner", "lead": 0.2},
                {"action": "drag", "from": {"handle": {"clip": "Nest 1", "which": "top-left"}},
                 "to": {"viewer": SHRINK}, "seconds": 1.2, "settle": 0.3, "late": True},
                {"cue": "drag it aside", "lead": 0.1},
                {"action": "drag", "from": {"viewer": SHRUNK}, "to": {"viewer": LEFT},
                 "seconds": 1.1, "settle": 1.6},
            ],
        },
        {
            "name": "A copy",
            "zoom": False,
            "caption": CAPTION,
            "say": "Option-drag it up for a copy. Each copy has its own position. Move this one "
                   "across.",
            "steps": [
                {"cue": "Option-drag it up", "lead": 0.1},
                {"action": "drag", "from": {"clip": "Nest 1", "at": 0.5}, "to": {"ruler": 4},
                 "modifiers": ["opt"], "seconds": 1.0, "settle": 0.5, "late": True,
                 "chip": {"label": "OPTION-DRAG", "text": "A copy of the nest clip"}},
                {"cue": "Move this one across", "lead": 0.1},
                {"action": "drag", "from": {"viewer": LEFT}, "to": {"viewer": RIGHT},
                 "seconds": 1.1, "settle": 1.6},
            ],
        },
        {
            "name": "Open it, change it",
            "zoom": False,
            "caption": CAPTION,
            "say": "Double-click it on the timeline to go inside. The timeline now shows the "
                   "clips in the nest. Change the title. Then choose Clip, Close Nest. Both copies "
                   "show the change. They share what's inside.",
            "steps": [
                {"cue": "Double-click it", "lead": 0.1},
                {"action": "click", "target": {"clip": "Nest 1", "track": 3, "at": 0.5},
                 "count": 2, "settle": 0.8, "late": True},
                {"cue": "Change the title", "lead": 0.1},
                {"action": "click", "target": {"viewer": TITLE}, "count": 2, "settle": 0.3},
                # The words open all selected; Left puts the caret before them, so "NO " goes in
                # front and the editor, sized to its string, always covers the old words (take 1
                # replaced them, and the old render showed around the shorter new string).
                {"action": "key", "keys": "left", "settle": 0.2},
                {"action": "type", "text": "NO ", "rate": 8, "settle": 0.3},
                {"action": "key", "keys": "return", "settle": 0.4,
                 "chip": {"label": "KEY", "text": "Return  ·  apply"}},
                {"cue": "Then choose Clip", "lead": 0.2},
                {"action": "menu", "path": ["Clip", "Close Nest"], "settle": 2.2},
            ],
        },
    ]


STORY = {
    "slug": "nests",
    "format": "short",
    "pages": ["editing/nests", "editing/inside-a-nest", "editing/nest-copies"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "EDITING",
        "title": "Nests",
        "subtitle": "Several clips as one clip, and copies that share what's inside.",
    },
    "intro": "Nests, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's nests, in Frame Job."},
    "about": {
        "title": "Nests in Frame Job",
        "description": "Nests in Frame Job: a photo, a title and a shape selected on the timeline "
                       "and collapsed into one clip with Clip ▸ Nest, the nest shrunk by a corner "
                       "and moved as one clip, a copy made with an Option-drag, and the nest "
                       "opened with a double-click to change its title, which both copies then "
                       "show. Photo: Steven Lewis on Unsplash.",
        "tags": ["Frame Job", "video editing", "nests", "nested clips", "timeline", "macOS"],
    },
}
