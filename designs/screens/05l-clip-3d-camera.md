```json screen
{
  "title": "Clip inspector — Picture, the 3D Camera section",
  "project": "stage",
  "steps": [
    {"call": "set_selection", "args": {"clips": ["$clip:video"]}},
    {"call": "set_playhead", "args": {"t": 1500000}},
    {"call": "select_inspector_tab",
     "args": {"tab": "clip", "sub_tab": "picture", "section": "video.stage_camera"}}
  ],
  "captures": [
    {"name": "window", "window": "editor"},
    {"name": "inspector", "window": "editor", "view": "inspector"}
  ],
  "expect": [
    {"capture": "inspector", "visible_text": "Tilt"},
    {"capture": "inspector", "visible_text": "20.0°"},
    {"capture": "inspector", "visible_text": "130%"},
    {"capture": "inspector", "visible_text": "Focus Y"}
  ]
}
```

The `stage` fixture's video clip on the Picture sub-tab, scrolled to its 3D
Camera section (road map "stage-3d" ST2 and ST4, spec §11 ST-15): where the
person films the clip in 3D, moves the camera around the card and sets its
lens. The clip is filmed at tilt 20°, turn −25° and framing 130 %, with the
lens's defaults: focus on the target, f/2.8, Accumulated.

The preview shows the navy "speech.mov" card on the black canvas as a camera
above it and to its left sees it: a quadrilateral smaller than the frame, its
top edge longer than its bottom and its left edge longer than its right, the
black canvas around it. At f/2.8 the card is sharp across its middle, where
the target is, and softens slightly toward its nearer and farther edges. The
clip's orange selection box is that quadrilateral: the clip's rectangle as the
camera films it on the card (ST7), drawn along the card's edges with no
handles or rotation grip. The timeline has one track, Video, holding the
selected "speech.mov" clip with its waveform band.

The inspector: the name field, the actions row and lane, the four sub-tabs with
Picture selected, then the pane scrolled so the 3D CAMERA section is at the top,
open, its summary "on" beside a Reset button. Its rows: a ticked "Film in 3D"
checkbox; an "Aim on Canvas" button (ST7); Target X and Target Y, each a slider with its knob at the middle of
the rail and a "0.0%" field with a chevron for the quick values; Framing, a
slider and "130%"; Tilt, "20.0°"; Turn, "-25.0°"; Roll, "0.0°"; Lens, "50 mm";
then the lens rows: Focus, a pop-up reading "Follows Target"; and Focus X,
dimmed (it edits a focus point, and the focus follows the target), showing the
target's "0.0%", the last row in view with the top edge of Focus Y's field under
it. Below the fold, out of the capture, the section ends with Focus Y, f-number
("2.8") and Depth of Field ("Accumulated").

In the light capture the inspector is white with black labels and the section
headers light-grey bars with grey capitals; in the dark one the panel is
near-black with white labels and white knobs.
