```json screen
{
  "title": "The editor — Aim 3D Camera",
  "project": "stage_aim",
  "steps": [
    {"call": "set_selection", "args": {"clips": ["$clip:video"]}},
    {"call": "set_playhead", "args": {"t": 1500000}},
    {"call": "perform_menu_item", "args": {"path": ["Clip", "Aim 3D Camera"]}}
  ],
  "captures": [
    {"name": "window", "window": "editor"},
    {"name": "preview", "window": "editor", "view": "preview"}
  ],
  "after": [
    {"call": "perform_menu_item", "args": {"path": ["Clip", "Aim 3D Camera"]}}
  ],
  "expect": [
    {"capture": "window", "visible_text": "speech.mov"},
    {"capture": "preview", "visible_text": "960 × 540 · 30 fps"}
  ]
}
```

The editor with Clip ▸ Aim 3D Camera armed on the `stage_aim` fixture's filmed
clip (road map "stage-3d" ST7, spec §11 ST-15 as amended at ST7): the moment
before a person drags a rectangle over the picture to aim the camera at it, or
⌥-clicks a point to put the focus there. Each becomes one action at the
playhead; nothing is written until then.

The preview shows the navy "speech.mov" card on the black 960 × 540 canvas as
the camera sees it — tilted 20°, turned −25°, framing 130 %: a quadrilateral
smaller than the frame, its right edge longer than its left. The clip's box is
that quadrilateral: an orange outline drawn along the card's own edges, the
clip's rectangle as the camera films it, with no handles and no rotation grip
(a filmed box takes none; a drag on it is refused in a sentence). Across the
top of the picture sits the mode's pill, a white box with a blue border: "Drag a
rectangle to aim the camera at it · ⇧ fills · ⌥-click sets the focus · Esc to
cancel". The pointer over the picture is a crosshair. Under the canvas the
size caption reads "960 × 540 · 30 fps".

The inspector shows the clip's Picture sub-tab with Transform open and, below
it, the 3D CAMERA section's header ("on", Reset), its ticked "Film in 3D"
checkbox and the "Aim on Canvas" button, the same command as the menu item.
The timeline has one track, Video, holding the selected "speech.mov" clip with
its waveform band, the playhead at 2.5 s.

In the light capture the chrome is white and light grey; in the dark one it is
near-black with white labels. The pill and the outline are the same in both.
