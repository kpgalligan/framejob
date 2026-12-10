"""Picture in picture (road map "feature-videos", batch 2): one clip over another, made a picture in
picture by hand on the canvas: scaled by a corner handle and moved into the corner, cropped square
in crop mode, its corners rounded and a drop shadow under it, then played. A short video.

The media is the owner's stock clips (their rows are in footage/CREDITS.md; no person in any
frame used): `S1-bridge-b.mov` (the bridge's underside, the sun and the sky, 3840 x 2160 SDR),
its first 1.3 s only, because a stranger's hands holding a phone reach in from 1.4 s and part
of a stranger's face shows at its right edge from about 7.5 s; `S1-bridge-a.mov` (the underside sweeping past, SDR, no person), its first 3 s
after it, so the closing play is long enough to watch; and `S1-leopard-trees.mov` (a snow leopard
on a rock among trees, portrait HLG), 18.5-22.8 s of its source. The footage table's F1 (a
presenter) is not recorded, so the clip on top is the leopard and every line says "the leopard
clip", never a presenter. `setup` places Bridge (bridge-b) then Span (bridge-a) on the first
track, filling the canvas, and the leopard on a new front track at 0 for 4.3 s, named "Leopard",
at the scale Fit new clips to canvas gives a portrait clip (0.5625: 607.5 x 1080 in the middle of
the frame). The project is `new_project`'s SDR 1920 x 1080: the HLG clip is converted to Rec. 709
as any HLG clip in an SDR project is (`hdr/how-sources-are-read`), and no line speaks of HDR.

The beats follow the editor's own paths:
- A click on the picture selects the front-most clip under the pointer (`canvas/select-on-canvas`),
  and its eight handles appear. A corner drag is `CanvasScaleSession` with the opposite corner
  pinned (the scale is the pointer's projection on the box's diagonal, so the corner lands where
  the pointer lets go), undo "Scale"; a drag inside the box is `CanvasMoveSession`, undo "Move".
  Only a move snaps, and the places below are clear of the canvas's edges, centre lines and
  thirds by more than the 8 pt pull. The scale comes BEFORE the crop: a corner drag on a cropped
  clip jumps on its first move (#664).
- C is `EditorViewController.toggleCropMode` (the canvas holds the focus after the click and the
  drags): the handles become crop edges (`DemoHandleTarget` reads `cropHandlePoint` in crop mode),
  a drag is undo "Crop", and Return leaves crop mode (`PreviewCanvasView.handleCropKey`), keeping
  the crop. A crop stays in place (`canvas/crop`), so cutting the bottom alone leaves the square
  where the box's top already was.
- Transform is closed first (a click on its header, `InspectorSectionHeader`, not an edit), so the
  Shadow section's six rows fit above the timeline; at 1600 x 900 the trial found its header below
  the fold.
- Corner Radius is `VideoPane.cornerSection` (Radius 0-500 px, in source pixels: 100 px on a clip
  at 40 % is 40 canvas pixels), undo "Corner Radius". Shadow is `inspectorShadowSection`: its
  "Drop shadow" checkbox (`inspectorCheckRow`, an `OptionCheckboxControl`, clicked without
  `state`) turns on black at 50 %, 12 px blur, 315 deg, 8 px away, all in source pixels, so at
  40 % it hardly shows; Distance and Blur are raised so it reads, undo "Shadow Distance" and
  "Shadow Blur". Both sections start closed (`defaultExpanded: false`).
- A click on the area around the canvas clears the selection, so no outline crosses the played
  picture; Space plays and stops (`handleEditorCharacter`), about 0.9 s before the end: take 1
  played to the timeline's end, where the playhead parks past the last frame and the canvas showed
  black.

The take's arithmetic, in canvas pixels: the leopard at fit spans x 656.25-1263.75, y 0-1080. Its
bottom-left handle dragged to (832, 768) scales it to 0.40 about its top-right corner (432 x 768),
the move puts its centre at (1664, 424) (x 1448-1880, y 40-808), and the bottom crop edge dragged
from y 808 to 472 cuts 840 source pixels, leaving a 432 x 432 square 40 px in from the top and
right edges, the leopard in its lower half. Radius 100, Distance 50 and Blur 80 were chosen on
`render_frame` trials (the default shadow does not show at 40 %; Distance 40 and Blur 60 were
faint). The history is Scale, Move, Crop, Corner Radius, Shadow, Shadow Distance, Shadow Blur.
"""

TICKS = 600000
BRIDGE = "S1-bridge-b.mov"
SPAN = "S1-bridge-a.mov"
LEOPARD = "S1-leopard-trees.mov"
BRIDGE_SECONDS = 1.3      # bridge-b's clean head: a stranger's fingers reach in at 1.4 s
SPAN_SECONDS = 3.0
LENGTH = BRIDGE_SECONDS + SPAN_SECONDS
LEOPARD_FROM = 18.5       # the leopard on the rock, mid-frame in the square the crop keeps

CORNER = [832, 768]       # the bottom-left handle's new place: scale 0.40 about the top right
CENTRE = [1664, 424]      # the box's new centre: its right edge at 1880, its top at 40
CROP_TO = [1664, 472]     # the bottom crop edge: 840 source px off, a 432 x 432 square
RADIUS = 100              # source px: 40 canvas px at 40 %
DISTANCE, BLUR = 50, 80   # source px: 20 and 32 canvas px at 40 %
AROUND = [-60, 540]       # the area left of the canvas: a click there clears the selection

# One line low on the canvas (1080-line units from the frame's centre): at 1728 x 972 pt the
# canvas spans x 109-1442 and y 76-825 of the cut (take 1), the square its top right. Take 1's bar
# at y 280 (776-864) covered the leopard's bottom-left handle at y 825 while the line said "drag a
# corner"; at 210 the bar spans about 706-794, clear of that handle, the square, the inspector
# and the timeline.
CAPTION = {"x": -169, "y": 210, "width": 1200}


def setup(client, take):
    """Bridge (bridge-b's first 1.3 s) and Span (bridge-a's first 3 s) on the first track,
    filling the canvas; Leopard (leopard-trees from 18.5 s) on a new front track at 0 for 4.3 s,
    at the fit scale."""
    project = take["project"]

    def call(tool, **arguments):
        return client.call_with(tool, {"project": project, **arguments})

    track = call("get_project")["project"]["tracks"][0]["id"]
    bridge = call("add_clip", track=track, media=take["media"][BRIDGE], at=0)["new_clips"][0]
    call("trim_end", clip=bridge, to=int(BRIDGE_SECONDS * TICKS))
    call("set_clip", clips=[bridge], patch={"name": "Bridge"})
    at = int(BRIDGE_SECONDS * TICKS)
    span = call("add_clip", track=track, media=take["media"][SPAN], at=at)["new_clips"][0]
    call("trim_end", clip=span, to=at + int(SPAN_SECONDS * TICKS))
    call("set_clip", clips=[span], patch={"name": "Span"})
    front = call("add_track", name="Track 2")["new_tracks"][0]
    leopard = call("add_clip", track=front, media=take["media"][LEOPARD], at=0)["new_clips"][0]
    call("trim_end", clip=leopard, to=int(LENGTH * TICKS))
    call("slip", clip=leopard, delta=int(LEOPARD_FROM * TICKS))
    call("set_clip", clips=[leopard], patch={"name": "Leopard"})


def key(keys, text, settle=0.3):
    """A bare key, chipped: it has no keycap of its own."""
    return {"action": "key", "keys": keys, "settle": settle, "chip": {"label": "KEY", "text": text}}


def handle(which):
    return {"handle": {"clip": "Leopard", "which": which}}


# The handles exist only once the leopard is selected, and the inspector's rows only once its
# Picture tab shows, so those steps are `late`: `--check` leaves them out.
def drag(which, to, seconds, settle=0.5):
    return {"action": "drag", "from": handle(which), "to": {"viewer": to}, "seconds": seconds,
            "settle": settle, "late": True}


def section(title, settle=0.3):
    return {"action": "click", "target": {"section": title}, "state": True, "settle": settle,
            "late": True}


def slide(label, where, value, chip, settle=0.4):
    return {"action": "slide", "target": {"slider": label, "in": where}, "value": value,
            "seconds": 0.9, "settle": settle, "late": True,
            "chip": {"label": where.upper(), "text": chip}}


def beats():
    return [
        {
            "name": "Scale and move",
            "zoom": False,
            "caption": CAPTION,
            "say": "The leopard clip is on the track above the bridge. Click it on the canvas, "
                   "then drag a corner to scale it down. Drag inside it to move it to the corner.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.2},
                {"cue": "Click it on the canvas", "lead": 0.2},
                {"action": "click", "target": {"viewer": [960, 540]}, "settle": 0.4},
                {"cue": "drag a corner", "lead": 0.3},
                drag("bottom-left", CORNER, 1.2),
                {"cue": "Drag inside it", "lead": 0.3},
                drag("center", CENTRE, 1.1, settle=1.4),
            ],
        },
        {
            "name": "Crop",
            "zoom": False,
            "caption": CAPTION,
            "say": "Press C for crop mode, and drag the bottom edge up. Press Return to keep the "
                   "crop.",
            "steps": [
                {"cue": "Press C", "lead": 0.1},
                key("c", "C  ·  crop mode", settle=0.4),
                {"cue": "drag the bottom edge", "lead": 0.3},
                drag("bottom", CROP_TO, 1.1, settle=0.4),
                {"cue": "Press Return", "lead": 0.1},
                key("return", "Return  ·  keep the crop", settle=1.4),
            ],
        },
        {
            "name": "Corners and shadow",
            "zoom": False,
            "caption": CAPTION,
            "say": "Close Transform. In Corner Radius, raise Radius to round the corners. In "
                   "Shadow, tick Drop shadow, then raise Distance and Blur.",
            "steps": [
                {"cue": "Close Transform", "lead": 0.2},
                {"action": "click", "target": {"section": "Transform"}, "state": False,
                 "settle": 0.2, "late": True},
                {"cue": "In Corner Radius", "lead": 0.2},
                section("Corner Radius", settle=0.2),
                {"cue": "raise Radius", "lead": 0.2},
                slide("Radius", "Corner Radius", RADIUS, f"Radius  ·  {RADIUS} px", settle=0.6),
                {"cue": "In Shadow", "lead": 0.2},
                section("Shadow", settle=0.2),
                {"cue": "tick Drop", "lead": 0.1},
                {"action": "click", "target": {"button": "Drop shadow", "in": "Shadow"},
                 "settle": 0.4, "late": True},
                {"cue": "then raise Distance", "lead": 0.2},
                slide("Distance", "Shadow", DISTANCE, f"Distance  ·  {DISTANCE} px", settle=0.2),
                slide("Blur", "Shadow", BLUR, f"Blur  ·  {BLUR} px", settle=1.6),
            ],
        },
        {
            "name": "Play it",
            "zoom": False,
            "caption": CAPTION,
            "say": "Play it. The leopard plays in its corner, over both clips under it.",
            "steps": [
                {"action": "click", "target": {"viewer": AROUND}, "settle": 0.1, "late": True},
                {"action": "click", "target": {"ruler": 0}, "settle": 0.1},
                {"cue": "Play it", "lead": 0.1},
                key("space", "Space  ·  play", settle=0),
                # Stopped about 0.8 s before the end: take 1 waited 4.05 s (4.43 s with the wait's
                # default settle), the playhead reached the timeline's end and the canvas went black.
                {"action": "wait", "seconds": LENGTH - 0.9, "settle": 0},
                key("space", "Space  ·  stop", settle=1.0),
            ],
        },
    ]


STORY = {
    "slug": "picture-in-picture",
    "format": "short",
    "pages": ["canvas/move-scale-rotate", "canvas/crop", "canvas/corner-radius",
              "canvas/transform", "canvas/picture-tab", "effects/shadow"],
    "media": [BRIDGE, SPAN, LEOPARD],
    "setup": setup,
    # FV-47's pins for the inspector; the timeline short at the small track height (both rows
    # and the ruler are all it shows), so the canvas gets the height. The content is the built-in
    # display's largest 16:9 (1728 x 972): with Transform closed the Shadow section's six rows
    # must fit above the timeline (the trial at 1600 x 900 had its header below the fold).
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "0"],
    "content": [1728, 972],
    "captions": True,
    "title": {
        "kicker": "CANVAS",
        "title": "Picture in picture",
        "subtitle": "One clip over another, sized and placed by hand.",
    },
    "intro": "Here's picture in picture, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's picture in picture, in Frame Job."},
    "about": {
        "title": "Picture in picture in Frame Job",
        "description": "Picture in picture in Frame Job: a leopard clip over a bridge, scaled by "
                       "a corner handle and moved into the corner on the canvas, cropped square in "
                       "crop mode (C, then Return), its corners rounded in Corner Radius, and a "
                       "drop shadow from the Shadow section, then played over two shots. Footage: "
                       "the owner's own clips.",
        "tags": ["Frame Job", "video editing", "picture in picture", "crop", "corner radius",
                 "drop shadow", "canvas", "macOS"],
    },
}
