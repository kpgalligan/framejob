```json screen
{
  "title": "Clip inspector — Picture, the 3D Look section",
  "project": "stage",
  "steps": [
    {"call": "set_selection", "args": {"clips": ["$clip:video"]}},
    {"call": "set_playhead", "args": {"t": 1500000}},
    {"call": "select_inspector_tab",
     "args": {"tab": "clip", "sub_tab": "picture", "section": "video.stage_look"}}
  ],
  "captures": [
    {"name": "window", "window": "editor"},
    {"name": "inspector", "window": "editor", "view": "inspector"}
  ],
  "expect": [
    {"capture": "inspector", "visible_text": "Light Around"},
    {"capture": "inspector", "visible_text": "45°"},
    {"capture": "inspector", "visible_text": "Brightness"},
    {"capture": "inspector", "visible_text": "Threshold"}
  ]
}
```

The `stage` fixture's video clip on the Picture sub-tab, scrolled to its 3D
Look section (road map "stage-3d" ST6, spec §11 ST-13, ST-15): where the person
lights the filmed card and sets its finish. The clip is filmed at tilt 20°, turn
−25° and framing 130 %, with every look key at its default.

The preview shows the navy "speech.mov" card on the black canvas as a camera
above it and to its left sees it, as in 05l: a quadrilateral smaller than the
frame, sharp across its middle and softening slightly toward its nearer and
farther edges. At the default light (from above right, 35° over the card) this
camera is far from the light's mirror direction, so the glass carries only the
faint even sheen of the light's environment term, no bright highlight. The
orange selection box follows the card's edges, the clip's rectangle as the camera
films it, with no handles (ST7). The
timeline has one track, Video, holding the selected "speech.mov" clip with its
waveform band.

The inspector: the name field, the actions row and lane, the four sub-tabs with
Picture selected, then the pane scrolled so the 3D LOOK section is at the top,
open, its summary "default" and no Reset button (nothing differs). Its rows,
each a slider and a field with a chevron for the quick values, but one: Light
Around "45°"; Light Height "35°"; Light Softness "30%"; Light Strength "100%";
Light Color, a white swatch; Brightness "100%"; Bloom "0%", its knob at the
rail's left end; Threshold (bloom's) "100%"; Exposure (EV) "0.00", its knob at
the middle of the rail; Shoulder "0%", the last row, with the closed BEHIND
SUBJECT section's bar under it.

In the light capture the inspector is white with black labels and the section
headers light-grey bars with grey capitals, the white swatch barely set off by
its border; in the dark one the panel is near-black with white labels, white
knobs and the swatch a bright white square.
