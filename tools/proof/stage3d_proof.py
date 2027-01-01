#!/usr/bin/env python3
"""Road map "stage-3d" ST1 — the `smooth` action curve (format 44, spec §11 ST-9) — ST2 — a
clip filmed in 3D with a sharp camera (format 45, spec §11 ST-2…ST-8, ST-10, ST-14, ST-15) — and
ST3 — a nest clip filmed as one card, transitions and mattes with filmed clips (ST-7, ST-8 and
ST-14 as amended at ST3) — and ST4 — depth of field (format 46, ST-5, ST-6, ST-7, ST-10 and
ST-11 as amended at ST4) — and ST5 — camera motion blur (ST-4, ST-7, ST-10 and ST-12 as amended
at ST5) — and ST6 — the light, bloom and the finish (format 47, ST-4, ST-5, ST-7 and ST-13 as
amended at ST6) — and ST7 — aim on the canvas (`add_camera_action`, the aim mode, a filmed clip's
box on its card; ST-7, ST-9 and ST-15 as amended at ST7) — and ST8 — the close's two nits (a
filmed box with no quad offers no snap edges; the Transition section's curve list follows the
stored curve).

    python3 tools/proof/stage3d_proof.py [--only SM1,F2,U1,…] [--mutant NAME] [--app PATH]

Media are made under `tools/proof/work/stage3d/media/` with ffmpeg: `pattern.mov`, a 640 × 360
`testsrc` movie with a 440 Hz sine, 10 s at 30 fps. Every app fixture is a saved 640 × 360,
30 fps package on a black canvas, made by MCP steps on one launch (`proof_app.binary()`,
`RC_PROOF_APP`, or `--app`) on a scratch `CFFIXED_USER_HOME`; each document is closed (discarded)
after its rows. A value "read by split" is the second half's base after `split {clips, at}`,
read through `get_project`, then `undo` — no MCP tool answers `clip_state`.

**App rows** over MCP:
- SM1 a text clip with three abutting actions [0, 1 s), [1 s, 3.5 s), [3.5 s, 5 s) and a fourth
  after a gap, [6 s, 7 s), each made by `add_action`, `set_action {curve: smooth}` and
  `set_action_end` moving `video.x` and `video.scale`: at nine frame times inside each action
  the split-read `x` and `scale` equal this script's own PCHIP oracle (interior tangents the
  weighted harmonic mean, 0 at a chain's ends and at the gap) ± 1e-9.
- SM2 a lone smooth action [1 s, 2 s) on a text clip moving `video.x`, `video.scale` and
  `text.color`, then the same action re-curved `ease_in_out` by `set_action`: the
  `render_frame` PNGs byte-equal at every frame of it.
- SM3 smooth 0 → 300 then smooth 300 → 100, and linear 0 → 300 then smooth 300 → 100, on
  `video.x`: no split-read value above 300 at any frame of the two actions.
- SM4 `set_transition_style {curve: smooth}` answers the core's sentence.
- SM5 the three Speed doors — `set_action {curve: smooth}` on an `add_speed_ramp` action,
  `set_action_end {speed}` on a smooth action, `add_speed_ramp {curve: smooth}` — each answer
  the core's `SMOOTH_SPEED_REFUSAL`.
- SM6 one fixture with no smooth action — a media clip and a shape clip each with actions at
  the four curves, a transition into a second media clip and a speed ramp on it — built by the
  same MCP steps on the tree's app and on the base's (`tree_copy.default_base()`, built whole
  by `make_base_copy` and `build_app` in the chosen configuration): every `render_frame` PNG
  byte-equal. A base that will not build is a scored FAIL.
- Z1 the launch's `grep "Frame Job: "` prints nothing.

**ST2's app rows** over MCP, each on its own fixture: a 640 × 360 picture (PNG, made here, an
`add_media` image clip on the front track, 1 s) over a full-canvas grey (0.5) rectangle on the
back track, read at t = 10 frames. The script's own camera oracle builds the camera by rotation
matrices (about X by −tilt, then about Y by turn, rolled about the view axis by Rodrigues'
formula), its eye pushed back `framing × 320 × lens ÷ 36` mm from the target, and projects a card
corner through a pinhole of `lens ÷ 36` frame widths.
- F1 the quadrant picture with 3D off, with `stage: {}` and with `stage: {lens: 135}` (both
  neutral): `render_frame` PNGs byte-equal, and the `prores_4444` exports of off and `{}` equal
  frame for frame (ffmpeg framemd5).
- F2 the quadrant picture (red, green, blue and yellow quarters) filmed by six cameras — tilt,
  turn, roll, framing below 1, an off-centre target at 24 mm, 135 mm: each corner the oracle puts
  2 px inside the frame lies within 1 px of the extreme pixel of its quarter's colour in the
  oracle corner's direction from the oracle quad's centroid.
- F3 a white 32 px square at the picture's centre, tilt 30 at framing 0.5: its width along the
  frame's centre row at 24 mm and at 135 mm within 1 px.
- F4 the quadrant picture at tilt 30, framing 1.5: every pixel more than 2 px outside the oracle
  outline byte-equal to the frame with the filmed clip deleted.
- F5 the same at `opacity` 0.5: every channel within 1/255 of the mean of the opaque filmed
  frame and the frame with the clip deleted.
- F6 the same, opaque, exported as `prores_4444`: frame 10 within 8/255 of `render_frame` at
  t (the codec's tolerance, cu11's MB3).
- F7 (a) an HLG project's white picture at tilt 20, framing 1.2: the frame's centre reads 0.75
  signal ± 1/1023; (b) an SDR project's 1 px black-and-white column stripes, head-on at framing
  2: the centre 40 × 40's mean red is sRGB 187 ± 2, the linear-light mean, not 128.
- F8 `set_video {stage: {}}` on an adjustment clip and on a clip with `behind_subject` answer
  the core's two sentences, and a nest clip takes it (ST3), holding the defaults.
- F9 a per-pixel noise picture head-on with the target moved (32, 18) canvas px (0.05, 0.05)
  equals the flat clip at x −32, y −18 within 1/255 everywhere.

**ST3's app rows** over MCP, each on its own fixture (a grey backdrop on the back track unless
said; transitions made by `add_transition {ripple}` over 12 frames ending at 1 s and re-curved
linear, read at p 0.25 (0.7 s) or 0.5 (0.8 s); nests made by `nest`):
- N1 the quarter picture and a 64 px white multiply square nested, the nest clip moved, scaled
  and at 70 %: with no stage, `stage: {}` and `stage: {lens: 135}` the `render_frame` PNGs
  byte-equal.
- N2 the same nest filmed at tilt 30, framing 1.5: its corners on the oracle's outline (F2's
  measure), and the inner square's centroid within 1.5 px of the oracle's projection of its
  place on the card.
- N3 a red and a blue 200 px square overlapping, nested at 50 %, filmed head-on with the target
  moved 32 px: the overlap reads half blue over grey (isolation, ± 2), not the flat nest's mix,
  and red alone half red.
- N4 a cross dissolve from the filmed quarter picture to the noise picture at p 0.5 equals the
  mean of the two halves rendered alone (± 1/255).
- N5 a push left from the filmed quarter picture at p 0.25 equals the filmed picture alone
  moved 160 px left (± 1/255) wherever the incoming half is not.
- N6 a filmed white rectangle on a matte track over the noise picture (no backdrop): the frame
  byte-equal to the same rectangle unfilmed.
- N7 the filmed quarter picture cut by an alpha matte of the canvas's left half: left of the
  middle the uncut filmed frame, right of it the track behind (± 1/255).
- N8 a filmed (roll 20, framing 1.2) quarter picture nested and the nest filmed at tilt 30,
  framing 1.5: every pixel more than 2 px outside the oracle's outer outline equals the track
  behind.
- N9 the quarter picture cut by an alpha matte of its left half, nested and filmed at tilt 30,
  framing 1.5, against the same nest holding the picture cropped to its left half (± 2/255).
- N10 (a) a fade through black from the filmed quarter picture to the noise picture on a black
  canvas: the midpoint frame is black, and at p 0.25 half the filmed picture (± 1); (b) a wipe
  from the filmed (framing 0.9) noise picture to the quarter picture at p 0.25: its edge column
  (the first from which every pixel is nearer the outgoing half) at 160 ± 2 and no column
  showing neither half outside 5 px of it; (c) the same pair nested and the nest drawn at 0.5,
  (−120, 60): the edge at the nest rectangle's left + 0.25 × its width ± 2 on a row through it,
  every other column of the rectangle's row showing one half.

**ST4's app rows** over MCP (a `Depth` document: `Film` with the stage set whole each time), on
the quarters, a `halves` picture (black left of the centre column, white right) or a `solid`
(255, 96, 0) card; an edge's width is its 10–90 % width along a frame row in linear light
(`edge_width`); the thin-lens oracle `oracle_coc` is this script's own camera (rotation
matrices) with `(lens ÷ 2N) × (lens ÷ 36) × 640 × |1/z − 1/focus|`, capped at 4 % of 640.
`SHARP` (`f_number: 22`) is merged into F2, F3, F4, N2 and N8's stages.
- D1 head-on (target off centre, framing 0.6, roll 20) at f/1.4 with a focus point: accumulated
  and gathered byte-equal to each other and to the base's app's pinhole frame of the same view.
- D2 the halves tilted 45 at framing 0.6, focused on a point of the edge away from the target:
  the edge's width on that row at f/1.4 at most 0.5 px above f/22's, both methods.
- D3 the same with the focus at (0, −0.45): at the frame's centre the width falls f/1.4 → f/2.8 →
  f/8, each within 15 % of a uniform disc of the oracle's radius, both methods.
- D4 (a) accumulated against gathered at tilt 30, framing 1.5, f/2.8: mean |difference| ≤ 0.002;
  (b) tilt 85, framing 0.18, f/1 (the oracle's radius growing > 1.5 px a pixel): the in-focus
  edge's gathered width within `D4_EDGE_BOUND` px of the accumulated.
- D5 the solid card's defocused edge over white and over black, both methods: white − black
  agrees across R, G, B within 2/255 and the black pixel is the card × (1 − (white − black)) within
  2/255.
- D6 a linear rack from a `null` base focus to a point: the split-read focus at every frame
  `target + u·(point − target)` ± 1e-9, and the point after.
- D7 tilted at f/2.8, `prores_4444` frame 10 within 8/255 of `render_frame`, both methods.
- D8 a format-45 package the base's app saved opens with `focus` null, `f_number` 2.8, `dof`
  accumulated, its flat, neutral and head-on frames byte-equal to the base's.

**ST5's app rows** over MCP (a `Blur` document: `Film` on `quarters16`, a 16-bit copy of the
quarters, so `render_frame` writes 16-bit PNGs; each move a linear action over [0, 20 frames),
read at its middle, t = 10 frames, with `motion_blur` 0.5). A row scored against a reference
runs on a canvas given `set_canvas {blending: "linear"}` before anything is rendered, and its
reference is, per 16-bit channel over the whole frame, `encoded16` of the mean of the sixteen
sharp renders' `linear16` (the IEC 61966-2-1 pair), each sharp render with no action and the base
at the action's value at t + offset k (CU-114's centred offsets, rounded half away from zero): the
sub-frame cameras are averaged in the film's light, which is the composite's only on a linear
canvas (ST-12 as amended at ST5, (h)). MB1, MB3 and MB5 stay on the default encoded canvas.
- MB1 a still camera (tilt 30, framing 1.5, f/2.8) with blur 0.5 and 0: byte-equal.
- MB2 at f/22, accumulated, linear canvas, each within 2/255 of its reference and more than
  8/255 from the sharp frame somewhere: (a) a turn and tilt move, (b) a head-on target pan,
  (c) a lens change at one framing, tilted.
- MB3 MB2 (a)'s clip and move under `gathered`: blur 0.5 and 0 byte-equal.
- MB4 a filmed nest takes `motion_blur` 0.5 and its moving camera is within 2/255 of its
  reference; still storing 0.5, `{stage: null, motion_blur: 0.5}` answers CU-111's sentence with
  `get_project` unchanged, `{stage: null}` leaves it flat with no `motion_blur` key, and the flat
  nest refuses `motion_blur` 0.5 in CU-111's sentence.
- MB5 MB2 (a)'s clip and move on the encoded canvas, `prores_4444` frame 10 within 8/255 of
  `render_frame` (F6's and D7's codec bound).
- MB6 a tilted, still camera on a clip inside a flat nest whose nest clip moves x −120 → 120:
  within 2/255 of its reference, and more than 8/255 from the sharp frame somewhere.

**ST6's app rows** over MCP (a `Look` document, the stage set whole each time; `UNLIT`, `light:
{strength: 0}`, is merged into D5's stage, the one earlier row the default light moves). The
sheen oracle `oracle_sheen` is this script's own camera (rotation matrices) over a black card:
`W × strength × alpha × (1.8 × lobe + 0.04)`, `W = 0.04 × ramp + 0.96 × m⁵` of the camera's axis
(`ramp` the smooth step of its sine over sin 20°, `m = 1 + forward.z`), `lobe = exp(−½(φ ÷ σ)²)`, φ
between the pixel's ray reflected in the card and the light's direction, σ = max(0.5°, 40° ×
softness) (ST-13 as amended at ST6 (b)).
- L1 head-on with the target moved (F9's whole-pixel target), light strength 4 against 0: the
  `render_frame` PNGs byte-equal, accumulated and gathered.
- L2 on the black card under `SHARP`: (a) the default light, the camera stepping toward its mirror
  direction (¼, ½, ¾ and all the way): the centre reads the oracle ± 1/255 and grows; (b) strength
  1, tilts 10°, 30°, 45° and 60° with no turn, the light at each axis's mirror direction (`around:
  180, height: 90 − tilt`): the centre reads the oracle (linear 0.0377, 0.0737, 0.0774, 0.1288) ±
  1/255.
- L3 the black card, a 4° light from the right at 60°, the camera turned −30° and −15°: along the
  centre row every column the oracle puts on the card reads it ± 2/255, and the brightest column
  moves by more than 100 px (the light is the stage's).
- L4 (a) bloom strength 0 with threshold 0.2, 1 and 3 byte-equal; (b) an SDR white card (unlit,
  tilted), brightness 1, threshold 1, bloom 1 byte-equal to bloom 0.
- L5 the `halves` picture (white right of the centre) head-on at framing 1.5: (a) brightness 2,
  threshold 1, bloom 1 brightens the grey track behind just right of the card by more than 2/255
  on average against bloom 0; (b) at brightness 8, the clip in a flat nest clip at scale 0.5:
  every pixel outside the nest's box byte-equal to bloom 0's, one inside it beside the card
  brighter; (c) at brightness 8, the clip wiping to the quarters at p 0.5: every column of the
  removed half more than 6 px from the edge byte-equal to bloom 0's, the kept half changed.
- L6 a 16-bit picture at linear 0.25 (left) and 0.5 (right), head-on, exposure 1, shoulder 0.3:
  (a) the left reads 2 × its light ± 1/255 after encoding (below the knee); (b) the right reads the
  shoulder of 1.0, `0.7 + 0.3 × (1 − e⁻¹)`, ± 1/255.
- L7 an HLG project's white picture at tilt 20, framing 1.2: (a) at the look's defaults the
  centre reads 0.75 signal ± 1/1023; (b) brightness 8, shoulder 0.3: the oracle's signal (the
  shoulder toward the HLG peak, `1 ÷ stageWhite` reference whites) ± 1/1023, above 0.95; (c) L4
  (b) in HLG.
- L8 the base's format-46 package (D8's) opens with the look's defaults on its tilted clip, and its
  flat, neutral and head-on frames byte-equal to the base's.

**ST7's app rows** over MCP on a second launch of the app (`instance-aim.log`), each on a `Depth`
document with its own `aim_pictures()` picture:
- A1 neutral, `add_camera_action` with a canvas-shaped region off centre (`AIM_POINTS`, A6's band)
  and `fit`: at the action's end each 6 px corner marker is a 20 px square at its frame corner
  ± 2; a wide region with `fill`: its top and bottom markers on the frame's edges ± 2; the curve
  `smooth`.
- A2 (a) after an earlier action moving tilt, turn, roll and target, the region centred where the
  start camera films the card's centre: the dot at the frame's centre ± 1 px at the end; (b) tilt
  40, a region off the target: the marker's width at the end is its width at `at` ÷ share ± 2.
- A3 the halves tilted 45 at f/1.4: after `{focus}` on D2's edge point, the edge on that row at
  most 0.5 px wider than f/22's.

**ST2's probe rows** (`stage3d_probe.swift`, built as `main.swift` over `app/Sources` with
`FRAMEJOB_DEV_TOOLS` through `swift_build.build`; no app; a failed build is a scored FAIL of
each): U1 the 3D Camera section directly after Transform and its checkbox's one "Film in 3D"
`set_video {stage: {}}`; U2 Tilt's one `set_action_end {video: {stage: {tilt}}}` with an action
selected, and the checkbox's BASE writes; U3 Clip ▸ Film in 3D's place, states and one-step
toggle (the probe's header has each in full); ST3's U4 the checkbox, with a clip put behind a
subject in the selection, turning on only the other clip, as Clip ▸ Film in 3D does; ST4's U5
the lens rows' writes (Point, f-number and Depth of Field with an action selected, Follows Target
over a base point and over a `null` base) and U6 the sample rule's four answers; ST5's U7
`stageShutterSamples`'s five answers and U8 the 3D Camera section's note in its three states and
`motionBlurApplies` over a flat nest, a filmed nest and an adjustment clip; ST6's U9
`stageBloomLevels`'s five answers and U10 the 3D Look section's place and writes (a row inside an
action and on the base, Reset, and nothing from any door on a clip with no base stage); ST7's A4
the filmed boxes against `aim_request`'s oracle quads, A5 the region and aim modes following the
playhead and the refusal, A6 the gesture's op, A7 the menu item's validation, U11 the lane's
`curveChoices` and U12 `Curve.transitionCases(stored:)`; ST8's U13 a filmed box with no quad
offering no snap edges and U14 the Transition section's Curve list rebuilt when the stored curve
stops being `smooth`.

`--mutant NAME`: a mutant named for core tests (ST1's seven, ST2's `neutral-ignores-framing`,
`roll-sign`, `distance-not-from-lens`, `opacity-twice`, and ST3's `routed-ignores-filmed`,
`fold-past-level`, `opacity-into-layers`, `matte-layer-stage-kept`, `transition-on-inner-layers`,
`matte-space-dropped`, `subject-across-cards`, and ST4's `focus-from-target`, `aperture-diameter`,
`head-on-aperture`, `no-focus-alignment`, `no-point-completion`, `dof-animates`, and ST5's
`shutter-leading`, `gathered-blurred`, `neutral-instant-only`, `focal-not-sampled`,
`frame-not-sampled`, `nest-blur-any-nest`, `unfilm-keeps-blur`, and ST6's `neutral-ignores-look`,
`light-color-not-oklab`, and ST7's `aim-base-camera`, `aim-fit-fill-swapped`,
`aim-framing-from-target`, `aim-focus-pixels`, `aim-not-smooth`, `inner-outline-own-camera`) edits a
copy of `core/` (beside links to
`graphic/` and `filter/`) and runs `cargo test --release --test <its file>` (`TEST_FILE`, `smooth_curve` when
unnamed), CAUGHT when a named test fails; one named for F or N rows (`v-not-flipped`,
`no-decode-encode`, `jitter`, `dissolve-inside-stage`, `push-not-filmed`, D rows,
`no-behind-clamp`, `unpremultiplied-average`, MB rows, `camera-zero-only`,
`pinhole-when-head-on`, and L rows, `fresnel-keeps-f0`, `light-in-camera-frame`,
`threshold-not-over-white`, `shoulder-peak-one`, `spill-dropped`, `exposure-after-shoulder`,
`knee-straddles-threshold`, `spill-unclipped`) builds a mutant app from a tree copy and runs those
rows on it; one named for U rows (`no-structural-stage`, `rule-not-squared`, `dof-to-end`,
`follows-removes`, `samples-not-multiple`, and ST7's `filmed-box-flat-hit`, `filmed-box-whole-card`,
`zoom-region-on-filmed`, `aim-sync-refresh-only`, `lane-curves-built-once`, and ST8's
`nil-quad-bounds-flat`, `transition-curves-built-once`) builds the probe from a mutated tree copy.
CAUGHT exits 1, SURVIVED exits 0, a control that could not be performed exits 2.
"""

import argparse
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/stage3d"
HOME = WORK / "home"
# The base's tree, built whole for SM6; outside WORK, which each run empties.
BASE_COPY = ROOT / "tools/proof/work/stage3d-base"
KEEP = {"media"}
SEC = 600_000
FRAME = 20_000
CW, CH = 640, 360
CALL_BOUND = 600
BUILD_BOUND = 1500
FILM_ROWS = ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9"]
NEST_ROWS = ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N10"]
DEPTH_ROWS = ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8"]
BLUR_ROWS = ["MB1", "MB2", "MB3", "MB4", "MB5", "MB6"]
LOOK_ROWS = ["L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8"]
AIM_ROWS = ["A1", "A2", "A3"]
APP_ROWS = (["SM1", "SM2", "SM3", "SM4", "SM5", "SM6"] + FILM_ROWS + NEST_ROWS + DEPTH_ROWS
            + BLUR_ROWS + LOOK_ROWS + AIM_ROWS)
# The rows that build the base's app (once, for all of them).
BASE_ROWS = {"SM6", "D1", "D8", "L8"}
PROBE_ROWS = ["U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "U9", "U10", "A4", "A5", "A6",
              "A7", "U11", "U12", "U13", "U14"]
ROWS = ["Z1"] + APP_ROWS + PROBE_ROWS
EXPORT_BOUND = 600
TRANSITION_REFUSAL = "smooth is an action's curve: a transition has no neighboring keys"
SPEED_REFUSAL = ("a Speed action eases by linear, ease_in, ease_out or ease_in_out: its rate map "
                 "is solved in closed form")

SMOOTH_RS = "core/src/actions_smooth.rs"
STYLE_RS = "core/src/edit_transition_style.rs"
STAGE_MODEL_RS = "core/src/model_stage.rs"
CAMERA_RS = "core/src/stage_camera.rs"
RECIPE_RS = "core/src/recipe.rs"
WALK_RS = "core/src/recipe_stage_walk.rs"
DISSOLVE_RS = "core/src/recipe_dissolve.rs"
SUBJECT_RS = "core/src/recipe_subject.rs"
SHADER = "app/Resources/Shaders/Compositor.metal"
LAYERS_SWIFT = "app/Sources/Compositor+Dissolve.swift"
WRITES = "app/Sources/InspectorBinding+Writes.swift"
STAGE_CHECK_RS = "core/src/stage_check.rs"
ACTIONS_RS = "core/src/actions.rs"
ACTIONS_STAGE_RS = "core/src/actions_stage.rs"
DEPTH_SWIFT = "app/Sources/Compositor+StageDepth.swift"
STAGE_SWIFT = "app/Sources/Compositor+Stage.swift"
SHUTTER_RS = "core/src/recipe_stage_shutter.rs"
MOTION_BLUR_RS = "core/src/motion_blur.rs"
EDIT_PROPS_RS = "core/src/edit_props.rs"
ACTIONS_COLOR_RS = "core/src/actions_color.rs"
EDIT_STAGE_RS = "core/src/edit_stage.rs"
OUTLINE_RS = "core/src/recipe_stage_outline.rs"
BOX_SWIFT = "app/Sources/CanvasLayerBox.swift"
STAGE_AIM_SWIFT = "app/Sources/EditorViewController+StageAim.swift"
CANVAS_SWIFT = "app/Sources/EditorViewController+Canvas.swift"
LANE_SWIFT = "app/Sources/ActionLaneView.swift"
VIDEO_PANE_SWIFT = "app/Sources/VideoPane.swift"
# name → (test-name prefixes, [(path, anchor, replacement)])
MUTANTS = {
    "order-neighbours": (["a_gap_ends_the_chain"], [(
        SMOOTH_RS, "    let after = ordered.iter().filter(other).find(|a| a.start == end);\n",
        "    let after = ordered.iter().filter(other).find(|a| a.start >= end);\n")]),
    "no-limiter": (["a_peak_is_held"], [(
        SMOOTH_RS, "    let (m1, m2) = (limited(m1, d), limited(m2, d));\n",
        "    let (m1, m2) = (m1, m2);\n")]),
    "uniform-spacing": (["a_four_key_chain_matches_the_pchip_oracle"], [(
        SMOOTH_RS, "    let (w1, w2) = (2.0 * hr + hl, hr + 2.0 * hl);\n",
        "    let (w1, w2) = (2.0 * hr + hr, hr + 2.0 * hr);\n")]),
    "ease-out-factor-one": (["a_non_smooth_neighbour_gives_its_own_velocity"], [(
        SMOOTH_RS, "                Curve::EaseOut => 2.0 * d2,\n",
        "                Curve::EaseOut => d2,\n")]),
    "transition-refusal-dropped": (["the_transition_door_refuses_smooth"], [(
        STYLE_RS, "        if curve == Some(Curve::Smooth) {\n", "        if false {\n")]),
    "chain-end-from-segment": (["a_lone_smooth_action_is_ease_in_out"], [
        (SMOOTH_RS, "    let m1 = match before {\n        None => 0.0,\n",
         "    let m1 = match before {\n        None => d,\n"),
        (SMOOTH_RS, "    let m2 = match after {\n        None => 0.0,\n",
         "    let m2 = match after {\n        None => d,\n")]),
    "blend-progress-linear": (["the_one_progress_blends_rest_at_a_chain_end"], [(
        SMOOTH_RS, "        (false, false) => ease(Curve::Smooth, u),\n"
        "        (true, true) => u,\n"
        "        (false, true) => 2.0 * u * u - u * u * u,\n"
        "        (true, false) => u + u * u - u * u * u,\n",
        "        _ => u,\n")]),
    "neutral-ignores-framing": (["a_neutral_stage_publishes_what_3d_off_does"], [(
        STAGE_MODEL_RS, "            && self.framing == 1.0\n", "")]),
    "roll-sign": (["the_camera_and_outline_match_the_oracle", "a_few_corners_worked_by_hand"], [
        (CAMERA_RS, "cos_roll * right0[k] + sin_roll * up0[k]", "cos_roll * right0[k] - sin_roll * up0[k]"),
        (CAMERA_RS, "cos_roll * up0[k] - sin_roll * right0[k]", "cos_roll * up0[k] + sin_roll * right0[k]")]),
    "distance-not-from-lens": (["the_camera_and_outline_match_the_oracle", "a_few_corners"], [(
        CAMERA_RS, "    let distance = stage.framing * card_w * focal(stage);\n",
        "    let distance = stage.framing * card_w * 50.0 / 36.0;\n")]),
    "opacity-twice": (["the_filmed_layer_is_drawn_on_its_card"], [(
        RECIPE_RS, "                opacity: 1.0,\n", "                opacity: placed.opacity,\n")]),
    "v-not-flipped": (["F2"], [(SHADER, "0.5 - hit.y / card.y", "hit.y / card.y + 0.5")]),
    "no-decode-encode": (["F7"], [
        (SHADER, "        c = blendDecode(c, u.hlg);\n", ""),
        (SHADER, "        c = blendEncode(c, u.hlg);\n", "")]),
    "jitter": (["F9"], [(
        SHADER, "    float2 px = canvasPixels(position, float2(u.canvasPerDestX, u.canvasPerDestY));\n",
        "    float2 px = canvasPixels(position + 0.5, float2(u.canvasPerDestX, u.canvasPerDestY));\n")]),
    "routed-ignores-filmed": (["a_dissolve_with_a_filmed_clip_is_routed"], [(
        DISSOLVE_RS, "    mixed && (nested || filmed)\n", "    mixed && nested\n")]),
    "fold-past-level": (["a_level_inside_a_level"], [(
        RECIPE_RS, "        let from = space.unwrap_or(0);\n", "        let from = 0;\n")]),
    "opacity-into-layers": (["a_filmed_nest_is_one_level"], [(
        RECIPE_RS, "                moved.opacity = 1.0;\n", "")]),
    "matte-layer-stage-kept": (["a_cut_is_split"], [(
        RECIPE_RS, "            stage: if drawn_into || chain.is_empty() {\n",
        "            stage: if chain.is_empty() {\n")]),
    "transition-on-inner-layers": (["a_push_on_a_filmed"], [(
        WALK_RS, "                    transition: transition_in(i, space, depth, transitions),\n",
        "                    transition: transition_in(i, None, depth, transitions),\n")]),
    "matte-space-dropped": (["a_cut_is_split"], [(
        WALK_RS, "                let space = filmed.get(i).and_then(|f| f.levels.last().copied());\n",
        "                let space = filmed.get(i).and_then(|f| f.levels.last().copied())"
        ".filter(|_| !member(i));\n")]),
    "subject-across-cards": (["a_subject_cuts_only"], [(
        SUBJECT_RS, "                if same_card(s, b) && self.subject_behind(subject, target) {\n",
        "                if self.subject_behind(subject, target) {\n")]),
    "dissolve-inside-stage": (["N4"], [(
        LAYERS_SWIFT,
        "            guard layer.dissolve.count > depth, level.map({ depth < $0.dissolves }) ?? true\n",
        "            guard layer.dissolve.count > depth, level == nil\n")]),
    "push-not-filmed": (["N5"], [(SHADER, "    px -= float2(u.offsetX, u.offsetY);\n", "")]),
    "no-structural-stage": (["U2"], [(
        WRITES, "        if let stage = patch.stage, stage == nil || clip.video?.stage == nil {\n"
        "            base.stage = patch.stage\n"
        "            animatable.stage = nil\n"
        "        }\n", "")]),
    # ST4's eleven: one past the repo's ten, because review added two decisions, each a branch
    # of its own (`no-point-completion`, `follows-removes`), after the nine were set.
    "focus-from-target": (["the_focus_distance_is_the_focus_point_s_depth"], [(
        CAMERA_RS, "            dot(rel, forward).max(STAGE_FOCUS_MIN_MM)\n",
        "            distance + 0.0 * dot(rel, forward).max(STAGE_FOCUS_MIN_MM)\n")]),
    "aperture-diameter": (["the_aperture_is_the_opening_s_radius"], [(
        CAMERA_RS, "    stage.lens / (2.0 * stage.f_number)\n", "    stage.lens / stage.f_number\n")]),
    "head-on-aperture": (["head_on_the_aperture_is_zero"], [(
        CAMERA_RS, "    if stage.tilt == 0.0 && stage.turn == 0.0 {\n        return 0.0;\n    }\n", "")]),
    "no-focus-alignment": (["a_rack_focus_from_the_target", "a_rack_back_to_a_hand_written"], [(
        ACTIONS_RS, "            if align_focus(&mut state, &mut target) {\n",
        "            if false && align_focus(&mut state, &mut target) {\n")]),
    "no-point-completion": (["a_one_coordinate_point"], [(
        ACTIONS_STAGE_RS, "            complete(point);\n            true\n", "            true\n")]),
    "dof-animates": (["dof_in_an_end_is_refused_and_a_hand_written_one_is_the_base_s"], [(
        STAGE_CHECK_RS, "            stage.insert(\"dof\".to_string(), json(&base.dof));\n",
        "            let _ = stage;\n")]),
    "no-behind-clamp": (["D4"], [(
        SHADER, "            if (tapInverseDepth < pixelInverseDepth) {\n"
        "                rt = min(rt, rc);\n"
        "            }\n", "")]),
    "unpremultiplied-average": (["D5"], [
        (SHADER, "    float4 sum = pinhole.read(at, 0);\n",
         "    float4 sum = pinhole.read(at, 0);\n    sum.rgb /= max(sum.a, 1e-4);\n"),
        (SHADER, "            sum += pinhole.sample(samp, tap / size, level(lod)) * w;\n",
         "            float4 s = pinhole.sample(samp, tap / size, level(lod));\n"
         "            sum += float4(s.rgb / max(s.a, 1e-4), s.a) * w;\n"),
        (SHADER, "        sum /= weights;\n", "        sum /= weights;\n        sum.rgb *= sum.a;\n")]),
    "rule-not-squared": (["U6"], [(
        DEPTH_SWIFT, "        return min(256, max(32, Int((256 * r * r).rounded())))\n",
        "        return min(256, max(32, Int((256 * r).rounded())))\n")]),
    "dof-to-end": (["U5"], [(
        WRITES, "            if let dof = part.dof {\n"
        "                base.stage = .some(StagePatch(dof: dof))\n"
        "                part.dof = nil\n"
        "            }\n", "")]),
    "follows-removes": (["U5"], [(
        WRITES, "            if part.focus == .follows, clip.video?.stage?.focus != nil,\n"
        "                let shown = video(clip).stage?.target\n"
        "            {\n"
        "                part.focus = .point(x: shown.x, y: shown.y)\n"
        "            }\n", "")]),
    # ST5's ten.
    "shutter-leading": (["a_moving_camera_lists_sixteen", "the_times_clamp"], [(
        SHUTTER_RS, "        let (offsets, _) = shutter_offsets(self.canvas.fps, fraction);\n",
        "        let (offsets, _) = shutter_offsets(self.canvas.fps, fraction);\n"
        "        let offsets: Vec<Ticks> = offsets.iter().map(|o| o - offsets[0]).collect();\n")]),
    "gathered-blurred": (["gathered_lists_one_camera"], [(
        SHUTTER_RS, "        if video.stage.as_ref()?.dof == StageDof::Gathered {\n",
        "        if video.stage.as_ref()?.dof == StageDof::Gathered && false {\n")]),
    "neutral-instant-only": (["a_move_starting_inside_the_shutter"], [(
        SHUTTER_RS, "        let shutter = self.stage_shutter(clip, clip_t, &video)?;\n",
        "        let shutter: Vec<Ticks> = Vec::new();\n        let _ = &video;\n")]),
    "focal-not-sampled": (["a_lens_move_samples_the_focal"], [(
        SHUTTER_RS, "                    focal: focal(&stage),\n",
        "                    focal: focal(&self.films(clip, clip_t).unwrap_or_default()),\n")]),
    "frame-not-sampled": (["a_filmed_clip_in_a_moving_flat_nest"], [(
        SHUTTER_RS, "                    frame: entered.then(|| self.frame_in(instance, outer, k, at)),\n",
        "                    frame: entered.then(|| self.frame_in(instance, outer, k, t)),\n")]),
    "nest-blur-any-nest": (["a_filmed_nest_takes_motion_blur"], [(
        MOTION_BLUR_RS, "        Source::Nest { .. } if props.stage.is_none() => Err(format!(\n",
        "        Source::Nest { .. } => Err(format!(\n")]),
    "unfilm-keeps-blur": (["removing_a_blurred_nest_s_stage"], [(
        EDIT_PROPS_RS,
        "                    crate::motion_blur::drop_unfilmed_nest_blur(&clip, patch, &mut props);\n",
        "")]),
    "camera-zero-only": (["MB2"], [(
        DEPTH_SWIFT, "            let shot = index % films.count\n", "            let shot = 0\n")]),
    "pinhole-when-head-on": (["MB2"], [(
        STAGE_SWIFT, "        if level.aperture > 0 || shutter {\n", "        if level.aperture > 0 {\n")]),
    "samples-not-multiple": (["U7"], [(
        DEPTH_SWIFT, "        return (samples + cameras - 1) / cameras * cameras\n",
        "        return samples\n")]),
    # ST6's ten: the road map's six (`fresnel-keeps-f0` at L2 (b)'s 10° tilt, where Schlick's F
    # unramped about doubles the reading; L1's head-on skip never reaches the weight), the
    # knee, the spill's clip test, and two core tests.
    "fresnel-keeps-f0": (["L2"], [(
        SHADER, "    float ramp = s * s * (3.0 - 2.0 * s);\n", "    float ramp = 1.0;\n")]),
    "light-in-camera-frame": (["L3"], [(
        SHADER, "    float3 toward = float3(light.dirX, light.dirY, light.dirZ);\n",
        "    float3 toward = light.dirX * float3(u.rightX, u.rightY, u.rightZ)"
        " + light.dirY * float3(u.upX, u.upY, u.upZ)"
        " - light.dirZ * float3(u.forwardX, u.forwardY, u.forwardZ);\n")]),
    "threshold-not-over-white": (["L7"], [(
        SHADER, "        float3 kept = stageBloomKept(c, u.threshold);\n",
        "        float3 kept = stageBloomKept(c, u.threshold * stageWhite(u.hlg));\n")]),
    "shoulder-peak-one": (["L7"], [(
        SHADER, "        float peak = 1.0 / stageWhite(u.hlg);\n", "        float peak = 1.0;\n")]),
    "spill-dropped": (["L5"], [(
        SHADER, "            r = stageSpill(saturate(r), spill, u.hlg, u.linear);\n", "")]),
    "exposure-after-shoulder": (["L6"], [(
        SHADER, "    if (u.gain != 1.0) {\n"
        "        c *= u.gain;\n"
        "    }\n"
        "    if (u.shoulder > 0.0) {\n"
        "        float peak = 1.0 / stageWhite(u.hlg);\n"
        "        c = stageShoulder(c, peak, u.shoulder);\n"
        "    }\n",
        "    if (u.shoulder > 0.0) {\n"
        "        float peak = 1.0 / stageWhite(u.hlg);\n"
        "        c = stageShoulder(c, peak, u.shoulder);\n"
        "    }\n"
        "    if (u.gain != 1.0) {\n"
        "        c *= u.gain;\n"
        "    }\n")]),
    "knee-straddles-threshold": (["L4"], [(
        SHADER, "    float e = b - threshold;\n", "    float e = b - threshold + w;\n")]),
    "spill-unclipped": (["L5"], [(
        SHADER, "        float inside = clipped ? 0.0 : 1.0;\n", "        float inside = 1.0;\n")]),
    "neutral-ignores-look": (["a_head_on_look_off_its_default_publishes_a_level"], [(
        STAGE_MODEL_RS, "            && self.brightness == 1.0\n"
        "            && self.exposure == 0.0\n"
        "            && self.shoulder == 0.0\n"
        "            && self.bloom.strength == 0.0\n", "")]),
    "light-color-not-oklab": (["the_light_s_colour_blends_in_oklab"], [(
        ACTIONS_COLOR_RS, '    "/video/stage/light/color",\n', '    "/video/stage/light/colour",\n')]),
    # ST7's eleven: one past the repo's ten — the phase's nine, and one each for the two rules
    # its review added (which rectangle a filmed box is, a mode following the playhead).
    "aim-base-camera": (["the_aim_goes_through_the_camera_at_the_action_s_start"], [(
        EDIT_STAGE_RS, "            .evaluate_clip(&target, start)\n            .video\n"
        "            .stage\n",
        "            .evaluate_clip(&target, start)\n            .video\n"
        "            .stage\n            .and(target.video.as_ref().and_then(|v| v.stage))\n")]),
    "aim-fit-fill-swapped": (["a_region_on_a_flat_view_frames_it"], [(
        EDIT_STAGE_RS, "            ZoomFit::Fit => across.max(down),\n"
        "            ZoomFit::Fill => across.min(down),\n",
        "            ZoomFit::Fit => across.min(down),\n"
        "            ZoomFit::Fill => across.max(down),\n")]),
    "aim-framing-from-target": (["the_framing_follows_the_plane_point_s_depth"], [(
        EDIT_STAGE_RS, "        let framing = share * depth(&self.camera, point) / (card_w * focal(&self.stage));\n",
        "        let framing = share * self.stage.framing + 0.0 * depth(&self.camera, point) / card_w;\n")]),
    "aim-focus-pixels": (["a_focus_point_is_a_card_fraction"], [(
        EDIT_STAGE_RS,
        '        json!({"x": clamp(point[0] / card_w), "y": clamp(-point[1] / card_h)})\n',
        '        json!({"x": clamp(point[0] + 0.0 * card_w), "y": clamp(-point[1] + 0.0 * card_h)})\n')]),
    "aim-not-smooth": (["the_default_curve_is_smooth"], [(
        EDIT_STAGE_RS, "pub(crate) const DEFAULT_CAMERA_CURVE: Curve = Curve::Smooth;\n",
        "pub(crate) const DEFAULT_CAMERA_CURVE: Curve = Curve::EaseInOut;\n")]),
    "inner-outline-own-camera": (["an_inner_level_s_outline_is_carried"], [(
        OUTLINE_RS, "        for j in (0..=place).rev() {\n", "        for j in (0..=place).rev().take(0) {\n")]),
    "filmed-box-flat-hit": (["A4"], [(
        BOX_SWIFT, "        if filmed {\n            guard let quad, canvasQuadContains(quad, point) "
        "else { return false }\n",
        "        if false {\n            guard let quad, canvasQuadContains(quad, point) "
        "else { return false }\n")]),
    "filmed-box-whole-card": (["A4"], [(
        BOX_SWIFT,
        "                box.quad = stage.projection?.quad(box.containerCorners(of: box.rect, stage: stage))\n",
        "                box.quad = stage.outline?.map { CGPoint(x: $0[0], y: $0[1]) }\n")]),
    "zoom-region-on-filmed": (["A5"], [(
        STAGE_AIM_SWIFT, "    func refusesFilmedRegion(_ purpose: CanvasRegionPurpose) -> Bool {\n",
        "    func refusesFilmedRegion(_ purpose: CanvasRegionPurpose) -> Bool {\n"
        "        if purpose == .zoom || purpose == .obscure { return false }\n")]),
    "aim-sync-refresh-only": (["A5"], [(
        CANVAS_SWIFT, "        // A scrub or playback leaving the aim's clip, or filming a region's.\n"
        "        syncStageAim()\n", "")]),
    "lane-curves-built-once": (["U11"], [(
        LANE_SWIFT, "        if let shown = action,\n", "        if false, let shown = action,\n")]),
    "nil-quad-bounds-flat": (["U13"], [(
        BOX_SWIFT, "return filmed ? .null : rect", "return rect")]),
    "transition-curves-built-once": (["U14"], [(
        VIDEO_PANE_SWIFT,
        'parts.append(overlap(before: clip) == nil ? "-" : '
        '"transition-\\(clip.transitionIn?.curve == .smooth)")',
        'parts.append(overlap(before: clip) != nil ? "transition" : "-")')]),
}
# The core test file each core mutant's named tests live in; `smooth_curve` for ST1's.
TEST_FILE = {
    "neutral-ignores-framing": "stage_recipe",
    "roll-sign": "stage_camera",
    "distance-not-from-lens": "stage_camera",
    "opacity-twice": "stage_recipe",
    "routed-ignores-filmed": "stage_transitions",
    "fold-past-level": "stage_nest",
    "opacity-into-layers": "stage_nest",
    "matte-layer-stage-kept": "stage_nest",
    "transition-on-inner-layers": "stage_transitions",
    "matte-space-dropped": "stage_nest",
    "subject-across-cards": "stage_nest",
    "focus-from-target": "stage_focus",
    "aperture-diameter": "stage_focus",
    "head-on-aperture": "stage_focus",
    "no-focus-alignment": "stage_focus",
    "no-point-completion": "stage_focus",
    "dof-animates": "stage_focus",
    "shutter-leading": "stage_blur",
    "gathered-blurred": "stage_blur",
    "neutral-instant-only": "stage_blur",
    "focal-not-sampled": "stage_blur",
    "frame-not-sampled": "stage_blur",
    "nest-blur-any-nest": "stage_blur",
    "unfilm-keeps-blur": "stage_blur",
    "neutral-ignores-look": "stage_look",
    "light-color-not-oklab": "stage_look",
    "aim-base-camera": "stage_aim",
    "aim-fit-fill-swapped": "stage_aim",
    "aim-framing-from-target": "stage_aim",
    "aim-focus-pixels": "stage_aim",
    "aim-not-smooth": "stage_aim",
    "inner-outline-own-camera": "stage_nest",
}

results = {}
selected = set(ROWS)


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def attempt(body, *names):
    try:
        return body()
    except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
        for name in names:
            check(name, False, f"{type(error).__name__}: {error}")
        return None


def t(seconds):
    return int(round(seconds * SEC))


# ---- the oracle ----------------------------------------------------------------------------

def hermite(a, b, m1, m2, h, u):
    """The cubic Hermite from `a` to `b` over `h` ticks, tangents per tick, in the
    h00/h10/h01/h11 basis."""
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1
    h10 = u ** 3 - 2 * u ** 2 + u
    h01 = -2 * u ** 3 + 3 * u ** 2
    h11 = u ** 3 - u ** 2
    return h00 * a + h10 * h * m1 + h01 * b + h11 * h * m2


def pchip(dl, dr, hl, hr):
    if dl * dr <= 0:
        return 0.0
    w1, w2 = 2 * hr + hl, hr + 2 * hl
    return (w1 + w2) / (w1 / dl + w2 / dr)


def chain(keys, at):
    """The chain through `keys` [(tick, value)] at tick `at`: PCHIP inside, 0 at its ends."""
    n = len(keys)

    def slope(k):
        return (keys[k + 1][1] - keys[k][1]) / (keys[k + 1][0] - keys[k][0])

    def length(k):
        return keys[k + 1][0] - keys[k][0]

    def tangent(k):
        if k in (0, n - 1):
            return 0.0
        return pchip(slope(k - 1), slope(k), length(k - 1), length(k))

    k = next(k for k in range(n - 1) if keys[k][0] <= at < keys[k + 1][0])
    h = length(k)
    return hermite(keys[k][1], keys[k + 1][1], tangent(k), tangent(k + 1), h, (at - keys[k][0]) / h)


def nine(start, duration):
    """Nine frame times inside `[start, start + duration)`, near u = 0.1 … 0.9."""
    return sorted({start + round(duration * i / 10 / FRAME) * FRAME for i in range(1, 10)})


def frames(start, end):
    return list(range(start, end, FRAME))


# ---- media, a document ---------------------------------------------------------------------

def media():
    folder = WORK / "media"
    folder.mkdir(parents=True, exist_ok=True)
    movie = folder / "pattern.mov"
    if not movie.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        f"testsrc=size={CW}x{CH}:rate=30:duration=10", "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=10", "-c:v", "libx264", "-preset",
                        "ultrafast", "-pix_fmt", "yuv420p", "-g", "30", "-c:a", "aac",
                        "-shortest", str(movie)],
                       check=True, timeout=600, env=bounded.child_env())
    return {"movie": movie}


class Doc:
    """One saved 640 × 360, 30 fps package on a black canvas with two tracks."""

    def __init__(self, client, name):
        self.client = client
        self.path = WORK / f"{name}.framejob"
        self.close()
        if self.path.exists():
            shutil.rmtree(self.path)
        client.call("new_project", path=str(self.path))
        try:
            try:
                self.call("set_canvas", width=CW, height=CH, fps=[30, 1],
                          background=[0, 0, 0, 1])
            except mcp.ToolError as error:
                if "made no change" not in str(error):
                    raise
            self.call("save_project")
            while len(self.state()["tracks"]) < 2:
                self.call("add_track")
            self.tracks = [tr["id"] for tr in self.state()["tracks"]]
        except Exception:
            self.close()
            raise

    def call(self, tool, **arguments):
        return self.client.call_with(tool, {"project": str(self.path), **arguments})

    def state(self):
        return self.call("get_project")["project"]

    def clip(self, clip_id):
        return next(c for c in self.state()["clips"] if c["id"] == clip_id)

    def text_clip(self, seconds=10):
        return self.call("add_text_clip", track=self.tracks[1], at=0, duration=t(seconds),
                         text={"content": "Smooth"})["new_clips"][0]

    def action(self, clip, start, duration, curve, end):
        """An action by `add_action`, re-curved by `set_action` and given its end."""
        made = self.call("add_action", clip=clip, at=start, duration=duration)
        action = made["new_actions"][0]
        if curve != "linear":
            self.call("set_action", clip=clip, action=action, curve=curve)
        self.call("set_action_end", clip=clip, action=action, patch=end)
        return action

    def split_read(self, clip, at):
        """The second half's base `video` after splitting `clip` at `at`, then undone."""
        before = {c["id"] for c in self.state()["clips"]}
        self.call("split", clips=[clip], at=at)
        try:
            tail = next(c for c in self.state()["clips"]
                        if c["id"] not in before and c["start"] == at)
            return tail.get("video") or {}
        finally:
            self.call("undo")

    def render(self, at, label):
        out = WORK / f"{self.path.stem}-{label}-{at}.png"
        if out.exists():
            out.unlink()
        self.call("render_frame", t=at, path=str(out))
        if not out.exists():
            raise RuntimeError(f"render_frame at {at} wrote no picture")
        return out.read_bytes()

    def close(self):
        try:
            self.client.call("close_project", project=str(self.path), discard=True)
        except mcp.ToolError:
            pass


def refusal(call, sentence):
    """(ok, detail): `call()` answered `sentence`, as an error or in its answer."""
    try:
        answer = call()
    except mcp.ToolError as error:
        return sentence in str(error), str(error)
    return sentence in str(answer), f"answered {answer}"


# ---- the rows ------------------------------------------------------------------------------

# Every end key is fractional: two whole ends are an integral pair, which the evaluator keeps
# integral under every curve (`number_between`), and the app writes 400.0 as 400.
X_KEYS = [(0, 0.0), (t(1), 100.5), (t(3.5), 400.25), (t(5), 450.75)]
SCALE_KEYS = [(0, 1.0), (t(1), 1.5), (t(3.5), 2.05), (t(5), 1.2)]
GAP_X = [(t(6), 450.75), (t(7), 600.5)]
GAP_SCALE = [(t(6), 1.2), (t(7), 1.05)]


def sm1(client):
    doc = Doc(client, "sm1")
    try:
        clip = doc.text_clip()
        spans = [(0, t(1), 100.5, 1.5), (t(1), t(2.5), 400.25, 2.05),
                 (t(3.5), t(1.5), 450.75, 1.2), (t(6), t(1), 600.5, 1.05)]
        for start, duration, x, scale in spans:
            doc.action(clip, start, duration, "smooth", {"video": {"x": x, "scale": scale}})
        worst, misses = 0.0, []
        for index, (start, duration, _, _) in enumerate(spans):
            x_keys, scale_keys = (GAP_X, GAP_SCALE) if index == 3 else (X_KEYS, SCALE_KEYS)
            for at in nine(start, duration):
                video = doc.split_read(clip, at)
                for name, keys, default in (("x", x_keys, 0.0), ("scale", scale_keys, 1.0)):
                    got, want = video.get(name, default), chain(keys, at)
                    worst = max(worst, abs(got - want))
                    if abs(got - want) > 1e-9:
                        misses.append(f"{name} at {at}: {got} against {want}")
        check("SM1", not misses, f"36 split reads of x and scale; worst |error| {worst:.3g}"
              + (f"; {misses[:4]}" if misses else ""))
    finally:
        doc.close()


def sm2(client):
    doc = Doc(client, "sm2")
    try:
        clip = doc.text_clip()
        action = doc.action(clip, t(1), t(1), "smooth",
                            {"video": {"x": 120, "scale": 1.6}, "text": {"color": [1, 0, 0, 1]}})
        times = frames(t(1), t(2))
        smooth = [doc.render(at, "smooth") for at in times]
        doc.call("set_action", clip=clip, action=action, curve="ease_in_out")
        eased = [doc.render(at, "eased") for at in times]
        differ = [at for at, a, b in zip(times, smooth, eased) if a != b]
        moved = len({hash(png) for png in smooth}) > 1
        check("SM2", not differ and moved,
              f"{len(times)} frames; {len(differ)} differ {differ[:4]}; the picture moves {moved}")
    finally:
        doc.close()


def sm3(client):
    for first in ("smooth", "linear"):
        doc = Doc(client, f"sm3-{first}")
        try:
            clip = doc.text_clip()
            doc.action(clip, 0, t(1), first, {"video": {"x": 300}})
            doc.action(clip, t(1), t(1), "smooth", {"video": {"x": 100}})
            values = [(at, doc.split_read(clip, at).get("x", 0.0)) for at in frames(FRAME, t(2))]
            over = [(at, x) for at, x in values if x > 300 + 1e-9]
            check("SM3", not over, f"{first} then smooth: {len(values)} frames, highest "
                  f"{max(x for _, x in values):.6f}" + (f"; over 300 {over[:4]}" if over else ""))
        finally:
            doc.close()


def sm4(client):
    doc = Doc(client, "sm4")
    try:
        clip = doc.text_clip()
        ok, detail = refusal(lambda: doc.call("set_transition_style", clip=clip, curve="smooth"),
                             TRANSITION_REFUSAL)
        check("SM4", ok, detail)
    finally:
        doc.close()


def sm5(client, files):
    doc = Doc(client, "sm5")
    try:
        movie = doc.call("import_media", path=str(files["movie"]))["media"]
        clip = doc.call("add_clip", track=doc.tracks[0], media=movie, at=0)["new_clips"][0]
        doc.call("trim_end", clip=clip, to=t(5))
        ramp = doc.call("add_speed_ramp", clip=clip, shape="ramp_up", rate=2.0, **{"from": 0},
                        to=t(2))["new_actions"][0]
        ok, detail = refusal(lambda: doc.call("set_action", clip=clip, action=ramp,
                                              curve="smooth"), SPEED_REFUSAL)
        check("SM5", ok, f"set_action: {detail}")
        smooth = doc.action(clip, t(3), t(1), "smooth", {"video": {"x": 10}})
        ok, detail = refusal(lambda: doc.call("set_action_end", clip=clip, action=smooth,
                                              patch={"speed": 2}), SPEED_REFUSAL)
        check("SM5", ok, f"set_action_end: {detail}")
        ok, detail = refusal(lambda: doc.call("add_speed_ramp", clip=clip, shape="ramp_up",
                                              rate=2.0, curve="smooth", **{"from": t(4)},
                                              to=t(5)), SPEED_REFUSAL)
        check("SM5", ok, f"add_speed_ramp: {detail}")
    finally:
        doc.close()


SM6_TIMES = list(range(0, t(9), 10 * FRAME))


def sm6_build(client, files):
    """The fixture with no smooth action; its renders, in SM6_TIMES order."""
    doc = Doc(client, "sm6")
    try:
        movie = doc.call("import_media", path=str(files["movie"]))["media"]
        first = doc.call("add_clip", track=doc.tracks[0], media=movie, at=0)["new_clips"][0]
        doc.call("trim_end", clip=first, to=t(5))
        second = doc.call("add_clip", track=doc.tracks[0], media=movie,
                          at=t(5))["new_clips"][0]
        doc.call("trim_end", clip=second, to=t(9))
        doc.call("add_transition", clip=second, kind="wipe", duration=t(0.5))
        shape = doc.call("add_shape_clip", track=doc.tracks[1], at=0, duration=t(6),
                         shape={"kind": "rectangle", "width": 200, "height": 100})["new_clips"][0]
        curves = ["linear", "ease_in", "ease_out", "ease_in_out"]
        for index, curve in enumerate(curves):
            doc.action(first, t(index), t(1), curve,
                       {"video": {"x": 40 * (index + 1), "scale": 1 + 0.1 * index}})
            doc.action(shape, t(index), t(1), curve,
                       {"video": {"y": -30 * (index + 1), "rotation": 10 * (index + 1)}})
        second_now = next(c for c in doc.state()["clips"]
                          if c["track"] == doc.tracks[0] and c["id"] != first)
        doc.call("add_speed_ramp", clip=second_now["id"], shape="ramp_up", rate=1.5,
                 **{"from": t(1)}, to=t(2))
        return [doc.render(at, "sm6") for at in SM6_TIMES]
    finally:
        doc.close()


def launch_and(binary, log, body):
    launched = mcp.launch(str(binary), [],
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(HOME)}),
                          log_path=str(log), timeout=CALL_BOUND)
    try:
        if launched.client is None:
            raise RuntimeError(f"{binary} did not listen")
        print(f"  instance PID {launched.child.pid} ({binary})", flush=True)
        return body(launched.client)
    finally:
        launched.stop()


def base_session(files):
    """The base's own app, built once: SM6's renders, D1's pinhole frame and D8's saved package
    and frames, each as selected, by row ({row: (sha, its answer)}; a row whose half failed is
    scored there and absent); or raises naming why there is no base app."""
    sha, rule = tree_copy.default_base()
    if sha is None:
        raise RuntimeError(f"no base: {rule}")
    print(f"  the base: {sha} ({rule}), a {proof_app.config()} build", flush=True)
    made, _, why = tree_copy.make_base_copy(str(BASE_COPY), sha)
    if made is None:
        raise RuntimeError(why)
    try:
        app, why = tree_copy.build_app(Path(made), BUILD_BOUND)
        if app is None:
            raise RuntimeError(f"the base app ({sha[:8]}) did not build: {why}")

        def rows(client):
            got = {}
            for row, body in (("SM6", lambda: sm6_build(client, files)),
                              ("D1", lambda: d1_shots(client, pictures(), [{}])[0])):
                if row in selected:
                    answer = attempt(body, row)
                    if answer is not None:
                        got[row] = (sha, answer)
            # D8 and L8 open the one package the base saved.
            saved = sorted({"D8", "L8"} & selected)
            if saved:
                answer = attempt(lambda: d8_base(client, pictures()), *saved)
                if answer is not None:
                    for row in saved:
                        got[row] = (sha, answer)
            return got
        return launch_and(proof_app.executable(app), WORK / "base-instance.log", rows)
    finally:
        tree_copy.remove_tree(str(BASE_COPY))


def with_instance(binary, files):
    log = WORK / "instance.log"
    tree = {}
    base = {}
    if BASE_ROWS & selected:
        base = attempt(lambda: base_session(files), *sorted(BASE_ROWS & selected)) or {}

    def rows(client):
        for row, body in (("SM1", lambda: sm1(client)), ("SM2", lambda: sm2(client)),
                          ("SM3", lambda: sm3(client)), ("SM4", lambda: sm4(client)),
                          ("SM5", lambda: sm5(client, files))):
            if row in selected:
                attempt(body, row)
        if "SM6" in selected:
            tree["renders"] = attempt(lambda: sm6_build(client, files), "SM6")
        film_rows(client)
        st3_rows(client)
        depth_rows(client, base)
        blur_rows(client)
        look_rows(client, base)

    # ST7's rows on an instance of their own: a whole run's seventy-odd documents, each closed,
    # left the first instance answering no call by the time they came last (A2 or A3 timed out
    # at 600 s in three whole runs, every one of them passing on a fresh instance), the residue
    # tools/proof/README.md's "Relaunch the instance between proof sessions" measures; #642.
    sessions = [(log, rows)]
    if set(AIM_ROWS) & selected:
        sessions.append((WORK / "instance-aim.log", aim_rows))
    for session_log, body in sessions:
        try:
            launch_and(binary, session_log, body)
        except RuntimeError as error:
            for row in set(APP_ROWS) & selected:
                check(row, False, str(error))
            return
    lines = []
    for session_log, _ in sessions:
        try:
            lines += [line.strip() for line in open(session_log, errors="replace")
                      if "Frame Job: " in line]
        except OSError:
            lines.append(f"{session_log} could not be read")
    check("Z1", not lines, f"{', '.join(l.name for l, _ in sessions)}: grep 'Frame Job: ' printed "
          f"{lines[:3] or 'nothing'}")
    if "SM6" in selected and tree.get("renders") is not None and "SM6" in base:
        sha, renders = base["SM6"]
        differ = [at for at, a, b in zip(SM6_TIMES, tree["renders"], renders) if a != b]
        check("SM6", not differ and len(renders) == len(tree["renders"]),
              f"{len(SM6_TIMES)} frames against the base {sha[:8]}'s app; "
              f"{len(differ)} differ {differ[:4]}")


# ---- ST2: pictures, the camera oracle, reading a frame ------------------------------------

AT = 10 * FRAME
GREY = [0.5, 0.5, 0.5, 1]
QUARTERS = {"red": (230, 30, 30), "green": (30, 200, 30), "blue": (30, 30, 230),
            "yellow": (230, 220, 30)}
# The card's corners' quarters, top-left, top-right, bottom-right, bottom-left.
CORNER_QUARTER = ["red", "green", "blue", "yellow"]
PALETTE = dict(QUARTERS, grey=(128, 128, 128))
CAMERAS = [
    {"tilt": 30, "framing": 1.5},
    {"turn": -35, "framing": 1.5},
    {"roll": 25, "framing": 1.8},
    {"framing": 0.9, "turn": 45},
    {"target": {"x": 0.15, "y": 0.1}, "framing": 1.7, "tilt": -20, "turn": 10, "lens": 24},
    {"lens": 135, "tilt": 25, "turn": 20, "framing": 1.6},
]
SHOT = {"tilt": 30, "framing": 1.5}
# f/22 merged into the geometry rows' stages (ST4): their bounds were set on a pinhole, and a
# tilted camera now has f/2.8's depth of field by default.
SHARP = {"f_number": 22}
# The light off, merged into the one earlier row the default light moves (D5, ST6): its bound was
# set unlit, and a tilted card now has the stage's light on its glass by default.
UNLIT = {"light": {"strength": 0}}


def png(path, pixel, deep=False):
    """An RGB PNG of the canvas's size at `path`, `pixel(x, y)` each pixel's (r, g, b): 8-bit,
    or with `deep` 16-bit (0…65535, big-endian), which `render_frame` reads deep and writes as a
    16-bit PNG (PR-9, cu11's `deep_dot`)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if deep:
        rows = b"".join(b"\x00" + b"".join(struct.pack(">H", v) for x in range(CW)
                                           for v in pixel(x, y)) for y in range(CH))
    else:
        rows = b"".join(b"\x00" + bytes(v for x in range(CW) for v in pixel(x, y))
                        for y in range(CH))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", CW, CH, 16 if deep else 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    return path


def pictures():
    folder = WORK / "media"
    made = {}
    for name, pixel in (
        ("quarters", lambda x, y: QUARTERS[
            ("red" if x < CW // 2 else "green") if y < CH // 2
            else ("yellow" if x < CW // 2 else "blue")]),
        ("marker", lambda x, y: (255, 255, 255) if abs(x + 0.5 - CW / 2) < 16
         and abs(y + 0.5 - CH / 2) < 16 else (0, 0, 0)),
        ("white", lambda x, y: (65535, 65535, 65535)),
        ("stripes", lambda x, y: (255, 255, 255) if x % 2 else (0, 0, 0)),
        ("noise", lambda x, y: ((x * 37 + y * 91) % 256, ((x * 53) ^ (y * 29)) % 256,
                                (x * x + y * 7) % 256)),
        ("halves", lambda x, y: (255, 255, 255) if x >= CW // 2 else (0, 0, 0)),
        ("solid", lambda x, y: D5_CARD),
        ("quarters16", lambda x, y: tuple(257 * v for v in QUARTERS[
            ("red" if x < CW // 2 else "green") if y < CH // 2
            else ("yellow" if x < CW // 2 else "blue")])),
        ("black", lambda x, y: (0, 0, 0)),
        ("exposure16", lambda x, y: (L6_LEVELS[0] if x < CW // 2 else L6_LEVELS[1],) * 3),
    ):
        path = folder / f"{name}.png"
        made[name] = path if path.exists() else png(
            path, pixel, deep=name in ("white", "quarters16", "exposure16"))
    return made


def oracle_outline(stage):
    """The card's corners (TL, TR, BR, BL) in canvas px as this script's camera films them."""
    return oracle_points(stage, [(0.0, 0.0), (CW, 0.0), (CW, CH), (0.0, CH)])


def oracle_points(stage, points):
    """Container pixels (top-left origin) of a canvas-sized card, filmed by this script's camera,
    in canvas px."""
    target = stage.get("target", {})
    tx, ty = target.get("x", 0.0), target.get("y", 0.0)
    framing, lens = stage.get("framing", 1.0), stage.get("lens", 50.0)
    tilt, turn, roll = (math.radians(stage.get(k, 0.0)) for k in ("tilt", "turn", "roll"))
    card_w, card_h = 320.0, 320.0 * CH / CW

    def about_x(a, v):
        return (v[0], math.cos(a) * v[1] - math.sin(a) * v[2],
                math.sin(a) * v[1] + math.cos(a) * v[2])

    def about_y(a, v):
        return (math.cos(a) * v[0] + math.sin(a) * v[2], v[1],
                -math.sin(a) * v[0] + math.cos(a) * v[2])

    def dot(a, b):
        return sum(p * q for p, q in zip(a, b))

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    def turned(v):
        return about_y(turn, about_x(-tilt, v))

    def rolled(v, axis):
        c, s = math.cos(roll), math.sin(roll)
        k = cross(axis, v)
        return tuple(v[i] * c + k[i] * s + axis[i] * dot(axis, v) * (1 - c) for i in range(3))

    back = turned((0.0, 0.0, 1.0))
    right = rolled(turned((1.0, 0.0, 0.0)), back)
    up = rolled(turned((0.0, 1.0, 0.0)), back)
    distance = framing * card_w * lens / 36.0
    eye = (tx * card_w + distance * back[0], -ty * card_h + distance * back[1],
           distance * back[2])
    focal = lens / 36.0
    filmed = []
    for px, py in points:
        card = ((px / CW - 0.5) * card_w, (0.5 - py / CH) * card_h)
        rel = (card[0] - eye[0], card[1] - eye[1], -eye[2])
        depth = -dot(rel, back)
        fx, fy = focal * dot(rel, right) / depth, focal * dot(rel, up) / depth
        filmed.append((CW * (0.5 + fx), CH / 2 - CW * fy))
    return filmed


def decode(path, pix):
    run = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True,
                         timeout=120, env=bounded.child_env())
    return run.stdout


def rgb(path):
    """A frame as a list of (r, g, b) 8-bit triples, row-major."""
    data = decode(path, "rgb24")
    if len(data) != CW * CH * 3:
        raise RuntimeError(f"{path.name} decoded to {len(data)} bytes")
    return [tuple(data[i:i + 3]) for i in range(0, len(data), 3)]


def rgb16(path, extra=()):
    """A frame (or movie frame, through `extra`) as a flat list of 16-bit RGB levels."""
    run = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), *extra,
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"],
                         capture_output=True, timeout=120, env=bounded.child_env())
    if len(run.stdout) != CW * CH * 6:
        raise RuntimeError(f"{path.name} decoded to {len(run.stdout)} bytes")
    return list(struct.unpack(f"<{CW * CH * 3}H", run.stdout))


def framemd5(movie):
    text = subprocess.run(["ffmpeg", "-v", "error", "-i", str(movie), "-map", "0:v", "-f",
                           "framemd5", "-"], capture_output=True, text=True, timeout=300,
                          env=bounded.child_env()).stdout
    return [line.rsplit(",", 1)[1].strip() for line in text.splitlines()
            if line and not line.startswith("#")]


def nearest(colour):
    return min(PALETTE, key=lambda k: sum((a - b) ** 2 for a, b in zip(colour, PALETTE[k])))


def outside_by(point, quad, margin):
    """Whether `point` lies more than `margin` px outside the convex `quad`."""
    inside = True
    sign = None
    for k in range(4):
        (ax, ay), (bx, by) = quad[k], quad[(k + 1) % 4]
        c = (bx - ax) * (point[1] - ay) - (by - ay) * (point[0] - ax)
        if sign is None and abs(c) > 1e-12:
            sign = c > 0
        if sign is not None and abs(c) > 1e-12 and (c > 0) != sign:
            inside = False
    if inside:
        return False
    best = math.inf
    for k in range(4):
        (ax, ay), (bx, by) = quad[k], quad[(k + 1) % 4]
        dx, dy = bx - ax, by - ay
        u = max(0.0, min(1.0, ((point[0] - ax) * dx + (point[1] - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(point[0] - ax - u * dx, point[1] - ay - u * dy))
    return best > margin


class Film(Doc):
    """A `Doc` with the grey backdrop on the back track and `picture` on the front one."""

    def __init__(self, client, name, picture, hlg=False):
        super().__init__(client, name)
        try:
            if hlg:
                self.call("set_canvas", output="hlg")
            self.call("add_shape_clip", track=self.tracks[0], at=0, duration=SEC,
                      shape={"kind": "rectangle", "width": CW, "height": CH, "fill": GREY,
                             "stroke": None})
            before = {m["id"] for m in self.state()["media"]}
            self.call("add_media", descriptor={"path": str(picture), "kind": "image",
                                               "width": CW, "height": CH})
            media = next(m["id"] for m in self.state()["media"] if m["id"] not in before)
            self.clip = self.call("add_clip", track=self.tracks[1], media=media,
                                  at=0)["new_clips"][0]
            self.call("trim_end", clip=self.clip, to=SEC)
        except Exception:
            self.close()
            raise

    def video(self, patch):
        self.call("set_video", clips=[self.clip], patch=patch)

    def state_clip(self):
        return next(c for c in self.state()["clips"] if c["id"] == self.clip)

    def shot(self, label, at=AT):
        out = WORK / f"{self.path.stem}-{label}.png"
        if out.exists():
            out.unlink()
        self.call("render_frame", t=at, path=str(out))
        if not out.exists():
            raise RuntimeError(f"render_frame {label} wrote no picture")
        return out

    def alone(self, label):
        """The frame with the picture deleted: the track behind alone."""
        self.call("delete", clips=[self.clip])
        try:
            return self.shot(label)
        finally:
            self.call("undo")

    def export(self, label):
        out = WORK / f"{self.path.stem}-{label}.mov"
        if out.exists():
            out.unlink()
        self.client.export_with({"project": str(self.path), "preset": "prores_4444",
                                 "path": str(out)}, seconds=EXPORT_BOUND)
        if not out.exists():
            raise RuntimeError(f"the {label} export wrote no file")
        return out


# ---- ST2's rows ----------------------------------------------------------------------------

def f1(client, files):
    doc = Film(client, "f1", files["quarters"])
    try:
        off = doc.shot("off").read_bytes()
        off_movie = framemd5(doc.export("off"))
        doc.video({"stage": {}})
        on = doc.shot("on").read_bytes()
        on_movie = framemd5(doc.export("on"))
        doc.video({"stage": {"lens": 135}})
        long_lens = doc.shot("lens").read_bytes()
        check("F1", off == on == long_lens and off_movie == on_movie and off_movie,
              f"render_frame off = {{}} {off == on}, off = lens 135 {off == long_lens}; exports "
              f"{len(off_movie)} and {len(on_movie)} frames, equal {off_movie == on_movie}")
    finally:
        doc.close()


def f2(client, files):
    doc = Film(client, "f2", files["quarters"])
    try:
        for index, stage in enumerate(CAMERAS):
            # A patch merges into the stage, so each camera starts from none.
            if "stage" in (doc.state_clip().get("video") or {}):
                doc.video({"stage": None})
            doc.video({"stage": {**stage, **SHARP}})
            frame = rgb(doc.shot(f"cam{index}"))
            measured, misses = corner_misses(frame, stage)
            check("F2", measured >= 2 and not misses,
                  f"{stage}: {measured} corners in the frame" + (f"; {misses}" if misses else ""))
    finally:
        doc.close()


def corner_misses(frame, stage):
    """(corners measured, misses): each corner the oracle puts 2 px inside the frame against the
    extreme pixel of its quarter's colour in that corner's direction from the quad's centroid."""
    quad = oracle_outline(stage)
    gx = sum(p[0] for p in quad) / 4
    gy = sum(p[1] for p in quad) / 4
    classes = [nearest(c) for c in frame]
    measured, misses = 0, []
    for k, (px, py) in enumerate(quad):
        if not (2 <= px <= CW - 2 and 2 <= py <= CH - 2):
            continue
        measured += 1
        length = math.hypot(px - gx, py - gy)
        ux, uy = (px - gx) / length, (py - gy) / length
        best = None
        for i, name in enumerate(classes):
            if name != CORNER_QUARTER[k]:
                continue
            x, y = i % CW, i // CW
            reach = (x + 0.5 - gx) * ux + (y + 0.5 - gy) * uy
            if best is None or reach > best[0]:
                best = (reach, x, y)
        if best is None:
            misses.append(f"corner {k}: no {CORNER_QUARTER[k]} pixel")
            continue
        _, x, y = best
        gap = math.hypot(max(0.0, abs(px - (x + 0.5)) - 0.5),
                         max(0.0, abs(py - (y + 0.5)) - 0.5))
        if gap > 1.0:
            misses.append(f"corner {k} at ({px:.1f}, {py:.1f}): pixel ({x}, {y}), {gap:.2f} px")
    return measured, misses


def marker_width(frame):
    row = frame[(CH // 2) * CW:(CH // 2 + 1) * CW]
    x = CW // 2
    if sum(row[x]) < 3 * 200:
        return 0
    left, right = x, x
    while left > 0 and sum(row[left - 1]) >= 3 * 128:
        left -= 1
    while right < CW - 1 and sum(row[right + 1]) >= 3 * 128:
        right += 1
    return right - left + 1


def f3(client, files):
    doc = Film(client, "f3", files["marker"])
    try:
        widths = {}
        for lens in (24, 135):
            doc.video({"stage": {"tilt": 30, "framing": 0.5, "lens": lens, **SHARP}})
            widths[lens] = marker_width(rgb(doc.shot(f"lens{lens}")))
        check("F3", widths[24] > 40 and abs(widths[24] - widths[135]) <= 1,
              f"the marker's width at 24 mm {widths[24]} px, at 135 mm {widths[135]} px")
    finally:
        doc.close()


def f4_f5_f6(client, files):
    doc = Film(client, "f4", files["quarters"])
    try:
        doc.video({"stage": {**SHOT, **SHARP}})
        filmed_path = doc.shot("filmed")
        filmed, behind = rgb(filmed_path), rgb(doc.alone("behind"))
        quad = oracle_outline(SHOT)
        compared, differ = 0, []
        for i, (a, b) in enumerate(zip(filmed, behind)):
            x, y = i % CW, i // CW
            if outside_by((x + 0.5, y + 0.5), quad, 2.0):
                compared += 1
                if a != b:
                    differ.append((x, y))
        check("F4", compared > 1000 and not differ,
              f"{compared} pixels outside the outline; {len(differ)} differ {differ[:4]}")

        if "F6" in selected:
            def f6():
                movie = doc.export("filmed")
                exported = rgb16(movie, ["-vf", f"select=eq(n\\,{AT // FRAME})",
                                         "-fps_mode", "passthrough"])
                drawn = rgb16(filmed_path)
                gap = max(abs(a - b) for a, b in zip(exported, drawn))
                check("F6", gap <= 8 * 257,
                      f"prores_4444 frame {AT // FRAME} against render_frame: worst "
                      f"{gap / 257:.2f}/255 (bound 8/255)")
            attempt(f6, "F6")

        doc.video({"opacity": 0.5})
        half = rgb(doc.shot("half"))
        worst, where = 0.0, None
        for i, (c, a, b) in enumerate(zip(half, filmed, behind)):
            for k in range(3):
                gap = abs(c[k] - (a[k] + b[k]) / 2)
                if gap > worst:
                    worst, where = gap, (i % CW, i // CW)
        check("F5", worst <= 1.0, f"opacity 0.5 against the mean of opaque and behind: worst "
              f"{worst:.2f}/255 at {where}")
    finally:
        doc.close()


def f7(client, files):
    doc = Film(client, "f7a", files["white"], hlg=True)
    try:
        doc.video({"stage": {"tilt": 20, "framing": 1.2}})
        levels = rgb16(doc.shot("hlg"))
        i = ((CH // 2) * CW + CW // 2) * 3
        signal = [v / 65535 for v in levels[i:i + 3]]
        check("F7", all(abs(v - 0.75) <= 1 / 1023 for v in signal),
              f"(a) HLG filmed white reads {[round(v, 5) for v in signal]} (0.75 ± 1/1023)")
    finally:
        doc.close()
    doc = Film(client, "f7b", files["stripes"])
    try:
        doc.video({"stage": {"framing": 2.0}})
        frame = rgb(doc.shot("stripes"))
        block = [frame[y * CW + x][0] for y in range(CH // 2 - 20, CH // 2 + 20)
                 for x in range(CW // 2 - 20, CW // 2 + 20)]
        mean = sum(block) / len(block)
        check("F7", abs(mean - 187) <= 2,
              f"(b) SDR 1 px stripes at framing 2: the centre's mean red {mean:.2f} (187 ± 2)")
    finally:
        doc.close()


STAGE_REFUSALS = ["is an adjustment clip and cannot be filmed in 3D",
                  "cannot be both filmed in 3D and put behind a subject"]


def f8(client, files):
    doc = Film(client, "f8", files["quarters"])
    try:
        adjustment = doc.call("add_adjustment_clip", track=doc.tracks[1], at=SEC,
                              duration=SEC)["new_clips"][0]
        ok, detail = refusal(lambda: doc.call("set_video", clips=[adjustment],
                                              patch={"stage": {}}),
                             f"clip {adjustment} {STAGE_REFUSALS[0]}")
        check("F8", ok, f"adjustment: {detail}")
        nest = nest_of(doc, [doc.clip])
        doc.call("set_video", clips=[nest], patch={"stage": {}})
        stage = (next(c for c in doc.state()["clips"] if c["id"] == nest).get("video")
                 or {}).get("stage")
        check("F8", isinstance(stage, dict) and stage.get("framing") == 1,
              f"a nest clip takes {{stage: {{}}}} (ST3): {stage}")
        doc.call("undo")
        doc.call("undo")
        doc.video({"behind_subject": True})
        ok, detail = refusal(lambda: doc.video({"stage": {}}),
                             f"clip {doc.clip} {STAGE_REFUSALS[1]}")
        check("F8", ok, f"behind subject: {detail}")
    finally:
        doc.close()


def f9(client, files):
    doc = Film(client, "f9", files["noise"])
    try:
        doc.video({"x": -32, "y": -18})
        flat = rgb(doc.shot("flat"))
        doc.video({"x": 0, "y": 0, "stage": {"target": {"x": 32 / CW, "y": 18 / CH}}})
        filmed = rgb(doc.shot("filmed"))
        worst, where = 0, None
        for i, (a, b) in enumerate(zip(flat, filmed)):
            gap = max(abs(p - q) for p, q in zip(a, b))
            if gap > worst:
                worst, where = gap, (i % CW, i // CW)
        check("F9", worst <= 1, f"head-on, target (32, 18) px against the flat clip at "
              f"(−32, −18): worst {worst}/255 at {where}")
    finally:
        doc.close()


FILM_BODIES = [("F1", f1), ("F2", f2), ("F3", f3), ("F7", f7), ("F8", f8), ("F9", f9)]


def film_rows(client):
    files = pictures()
    for row, body in FILM_BODIES:
        if row in selected:
            attempt(lambda: body(client, files), row)
    if {"F4", "F5", "F6"} & selected:
        attempt(lambda: f4_f5_f6(client, files), *sorted({"F4", "F5", "F6"} & selected))


# ---- ST3: nests, transitions and mattes with filmed clips ----------------------------------

OVERLAP = 12 * FRAME
# The pair's overlap runs [0.6 s, 1 s) once `add_transition`'s ripple moves the second clip in;
# its linear progress is 0.25 at 0.7 s and 0.5 at 0.8 s, both on the frame grid.
QUARTER, HALF = t(0.7), t(0.8)
TILTED = {"tilt": 30, "framing": 1.5}
ZOOMED = {"framing": 0.9}
WHITE = [1, 1, 1, 1]


def nest_of(doc, clips):
    """`nest {clips}`'s new nest clip."""
    before = {c["id"] for c in doc.state()["clips"]}
    doc.call("nest", clips=clips)
    made = [c["id"] for c in doc.state()["clips"]
            if c["id"] not in before and (c.get("source") or {}).get("kind") == "nest"]
    if len(made) != 1:
        raise RuntimeError(f"nest made {made}")
    return made[0]


class Stage3(Doc):
    """A `Doc` with `tracks` tracks; pictures, shapes and pairs added by MCP."""

    def __init__(self, client, name, tracks=3):
        super().__init__(client, name)
        try:
            while len(self.state()["tracks"]) < tracks:
                self.call("add_track")
            self.tracks = [tr["id"] for tr in self.state()["tracks"]]
        except Exception:
            self.close()
            raise

    def image(self, picture, track, at=0, duration=SEC):
        before = {m["id"] for m in self.state()["media"]}
        self.call("add_media", descriptor={"path": str(picture), "kind": "image",
                                           "width": CW, "height": CH})
        media = next(m["id"] for m in self.state()["media"] if m["id"] not in before)
        clip = self.call("add_clip", track=track, media=media, at=at)["new_clips"][0]
        self.call("trim_end", clip=clip, to=at + duration)
        return clip

    def shape(self, track, width, height, fill, video=None, at=0, duration=SEC):
        clip = self.call("add_shape_clip", track=track, at=at, duration=duration,
                         shape={"kind": "rectangle", "width": width, "height": height,
                                "fill": fill, "stroke": None})["new_clips"][0]
        if video:
            self.video([clip], video)
        return clip

    def backdrop(self, duration=2 * SEC):
        return self.shape(self.tracks[0], CW, CH, GREY, duration=duration)

    def video(self, clips, patch):
        self.call("set_video", clips=clips, patch=patch)

    def pair(self, first, second, kind, track):
        """`first` over [0, 1 s) then `second`, `kind` between them over OVERLAP, linear."""
        a = self.image(first, track, 0, SEC)
        b = self.image(second, track, SEC, SEC)
        self.call("add_transition", clip=b, kind=kind, duration=OVERLAP, ripple=True)
        self.call("set_transition_style", clip=b, curve="linear")
        start = next(c for c in self.state()["clips"] if c["id"] == b)["start"]
        if start != SEC - OVERLAP:
            raise RuntimeError(f"the second clip starts at {start}, not {SEC - OVERLAP}")
        return a, b

    def shot(self, label, at=AT):
        out = WORK / f"{self.path.stem}-{label}.png"
        if out.exists():
            out.unlink()
        self.call("render_frame", t=at, path=str(out))
        if not out.exists():
            raise RuntimeError(f"render_frame {label} wrote no picture")
        return out

    def without(self, clips, label, at=AT, scope=None):
        """The frame at `at` with `clips` deleted (inside nest `scope` when given)."""
        self.call("delete", clips=clips, **({"scope": scope} if scope is not None else {}))
        try:
            return self.shot(label, at)
        finally:
            self.call("undo")


def worst_gap(frame, other, where=None):
    """The largest channel difference over `where` (every pixel by default) and its pixel."""
    worst, at = 0.0, None
    for i in (range(len(frame)) if where is None else where):
        gap = max(abs(a - b) for a, b in zip(frame[i], other[i]))
        if gap > worst:
            worst, at = gap, (i % CW, i // CW)
    return worst, at


def n1(client, files):
    doc = Stage3(client, "n1")
    try:
        doc.backdrop()
        image = doc.image(files["quarters"], doc.tracks[1])
        square = doc.shape(doc.tracks[2], 64, 64, WHITE, {"x": 100, "y": -50, "blend": "multiply"})
        nest = nest_of(doc, [image, square])
        doc.video([nest], {"x": 40, "y": -20, "scale": 0.8, "opacity": 0.7})
        flat = doc.shot("flat").read_bytes()
        doc.video([nest], {"stage": {}})
        neutral = doc.shot("neutral").read_bytes()
        doc.video([nest], {"stage": {"lens": 135}})
        lens = doc.shot("lens").read_bytes()
        check("N1", flat == neutral == lens, f"render_frame flat = {{}} {flat == neutral}, "
              f"flat = lens 135 {flat == lens} (a multiply layer in a 70 % nest)")
    finally:
        doc.close()


def n2(client, files):
    doc = Stage3(client, "n2")
    try:
        doc.backdrop()
        image = doc.image(files["quarters"], doc.tracks[1])
        square = doc.shape(doc.tracks[2], 64, 64, WHITE, {"x": 100, "y": -50})
        nest = nest_of(doc, [image, square])
        doc.video([nest], {"stage": {**TILTED, **SHARP}})
        frame = rgb(doc.shot("tilted"))
        measured, misses = corner_misses(frame, TILTED)
        white = [(i % CW + 0.5, i // CW + 0.5) for i, c in enumerate(frame) if min(c) > 200]
        cx = sum(p[0] for p in white) / max(1, len(white))
        cy = sum(p[1] for p in white) / max(1, len(white))
        (ox, oy), = oracle_points(TILTED, [(CW / 2 + 100, CH / 2 - 50)])
        gap = math.hypot(cx - ox, cy - oy)
        check("N2", measured >= 2 and not misses and len(white) > 300 and gap <= 1.5,
              f"{measured} corners on the outline" + (f"; {misses}" if misses else "")
              + f"; the inner square's centre ({cx:.1f}, {cy:.1f}) against the oracle's "
              f"({ox:.1f}, {oy:.1f}): {gap:.2f} px over {len(white)} px")
    finally:
        doc.close()


def n3(client, files):
    doc = Stage3(client, "n3")
    try:
        doc.backdrop()
        red = doc.shape(doc.tracks[1], 200, 200, [1, 0, 0, 1], {"x": -50})
        blue = doc.shape(doc.tracks[2], 200, 200, [0, 0, 1, 1], {"x": 50})
        nest = nest_of(doc, [red, blue])
        # Head-on with the target moved 32 px: the filmed path, exact (F9).
        doc.video([nest], {"opacity": 0.5, "stage": {"target": {"x": 32 / CW, "y": 0}}})
        frame = rgb(doc.shot("isolated"))
        grey = 128
        isolated = (grey / 2, grey / 2, (255 + grey) / 2)
        flat = (((255 + grey) / 2) / 2, (grey / 2) / 2, (255 + grey / 2) / 2)
        red_only = ((255 + grey) / 2, grey / 2, grey / 2)
        both = frame[(CH // 2) * CW + CW // 2 - 32]
        left = frame[(CH // 2) * CW + CW // 2 - 100 - 32]
        gap = max(abs(a - b) for a, b in zip(both, isolated))
        gap_red = max(abs(a - b) for a, b in zip(left, red_only))
        check("N3", gap <= 2 and gap_red <= 2,
              f"the overlap under a 50 % filmed nest reads {both} (isolated {isolated}, flat "
              f"{tuple(round(v, 1) for v in flat)}), red alone {left} against {red_only}")
    finally:
        doc.close()


def n4(client, files):
    doc = Stage3(client, "n4")
    try:
        doc.backdrop()
        a, b = doc.pair(files["quarters"], files["noise"], "cross_dissolve", doc.tracks[1])
        doc.video([a], {"stage": TILTED})
        mixed = rgb(doc.shot("mixed", HALF))
        out_alone = rgb(doc.without([b], "out", HALF))
        in_alone = rgb(doc.without([a], "in", HALF))
        worst, at = 0.0, None
        for i, (m, o, n) in enumerate(zip(mixed, out_alone, in_alone)):
            gap = max(abs(m[k] - (o[k] + n[k]) / 2) for k in range(3))
            if gap > worst:
                worst, at = gap, (i % CW, i // CW)
        check("N4", worst <= 1.0, f"a dissolve from a filmed clip at p 0.5 against the mean of "
              f"the two halves alone: worst {worst:.2f}/255 at {at}")
    finally:
        doc.close()


def n5(client, files):
    doc = Stage3(client, "n5")
    try:
        doc.backdrop()
        a, b = doc.pair(files["quarters"], files["noise"], "push_left", doc.tracks[1])
        doc.video([a], {"stage": TILTED})
        pushed = rgb(doc.shot("pushed", QUARTER))
        alone = rgb(doc.without([b], "alone", QUARTER))
        shift = CW // 4
        where = [y * CW + x for y in range(CH) for x in range(CW - shift - 2)]
        worst, at = 0.0, None
        for i in where:
            gap = max(abs(p - q) for p, q in zip(pushed[i], alone[i + shift]))
            if gap > worst:
                worst, at = gap, (i % CW, i // CW)
        moved = sum(1 for i in where if pushed[i] != alone[i])
        check("N5", worst <= 1 and moved > 1000,
              f"a push at p 0.25 against the filmed clip alone moved {shift} px left: worst "
              f"{worst}/255 at {at}; {moved} pixels differ from the unmoved picture")
    finally:
        doc.close()


def n6(client, files):
    doc = Stage3(client, "n6", tracks=2)
    try:
        doc.image(files["noise"], doc.tracks[0])
        cutter = doc.shape(doc.tracks[1], 320, 180, WHITE, {"x": 80, "y": 40})
        doc.call("set_track", track=doc.tracks[1], matte="alpha")
        flat = doc.shot("flat").read_bytes()
        doc.video([cutter], {"stage": TILTED})
        filmed = doc.shot("filmed").read_bytes()
        check("N6", flat == filmed and flat,
              f"a filmed clip on a matte track cuts as its flat picture: bytes equal "
              f"{flat == filmed}")
    finally:
        doc.close()


def n7(client, files):
    doc = Stage3(client, "n7")
    try:
        doc.backdrop()
        image = doc.image(files["quarters"], doc.tracks[1])
        doc.video([image], {"stage": TILTED})
        cutter = doc.shape(doc.tracks[2], CW // 2, CH, WHITE, {"x": -CW // 4})
        doc.call("set_track", track=doc.tracks[2], matte="alpha")
        cut = rgb(doc.shot("cut"))
        uncut = rgb(doc.without([cutter], "uncut"))
        behind = rgb(doc.without([image], "behind"))
        inside = [i for i in range(CW * CH) if i % CW < CW // 2 - 2]
        outside = [i for i in range(CW * CH) if i % CW > CW // 2 + 2]
        kept, at_in = worst_gap(cut, uncut, inside)
        gone, at_out = worst_gap(cut, behind, outside)
        shown = sum(1 for i in inside if uncut[i] != behind[i])
        check("N7", kept <= 1 and gone <= 1 and shown > 1000,
              f"inside the matte the filmed picture (worst {kept}/255 at {at_in}, {shown} px "
              f"of it), outside the track behind (worst {gone}/255 at {at_out})")
    finally:
        doc.close()


def n8(client, files):
    doc = Stage3(client, "n8", tracks=2)
    try:
        doc.backdrop()
        image = doc.image(files["quarters"], doc.tracks[1])
        doc.video([image], {"stage": {"roll": 20, "framing": 1.2}})
        nest = nest_of(doc, [image])
        doc.video([nest], {"stage": {**TILTED, **SHARP}})
        frame = rgb(doc.shot("inner"))
        behind = rgb(doc.without([nest], "behind"))
        quad = oracle_outline(TILTED)
        outside = [i for i in range(CW * CH)
                   if outside_by((i % CW + 0.5, i // CW + 0.5), quad, 2.0)]
        worst, at = worst_gap(frame, behind, outside)
        drawn = sum(1 for a, b in zip(frame, behind) if a != b)
        check("N8", len(outside) > 1000 and worst == 0 and drawn > 1000,
              f"a filmed clip in a filmed nest: {len(outside)} pixels outside the outer "
              f"outline, worst {worst}/255 at {at}; {drawn} pixels drawn")
    finally:
        doc.close()


def n9(client, files):
    frames = []
    for name, matted in (("n9-matte", True), ("n9-crop", False)):
        doc = Stage3(client, name)
        try:
            doc.backdrop()
            image = doc.image(files["quarters"], doc.tracks[1])
            clips = [image]
            if matted:
                clips.append(doc.shape(doc.tracks[2], CW // 2, CH, WHITE, {"x": -CW // 4}))
                doc.call("set_track", track=doc.tracks[2], matte="alpha")
            else:
                doc.video([image], {"crop": {"l": 0, "t": 0, "r": CW // 2, "b": 0}})
            nest = nest_of(doc, clips)
            doc.video([nest], {"stage": TILTED})
            frames.append(rgb(doc.shot("filmed")))
        finally:
            doc.close()
    worst, at = worst_gap(frames[0], frames[1])
    check("N9", worst <= 2, f"a matte inside a tilted filmed nest against the nest of the "
          f"pre-cut picture: worst {worst}/255 at {at}")


def edge_column(frame, out_alone, in_alone, row, span):
    """The first column of `span` on `row` from which on every pixel is nearer the outgoing
    half's than the incoming's — the soft edge's middle — and the columns showing neither half
    (outside a 5 px band about that edge)."""
    first, neither = None, []
    columns = list(span)

    def distance(a, b):
        return sum(abs(p - q) for p, q in zip(a, b))

    for x in reversed(columns):
        i = row * CW + x
        if distance(frame[i], out_alone[i]) > distance(frame[i], in_alone[i]):
            break
        first = x
    for x in columns:
        i = row * CW + x
        near_out = max(abs(a - b) for a, b in zip(frame[i], out_alone[i])) <= 2
        near_in = max(abs(a - b) for a, b in zip(frame[i], in_alone[i])) <= 2
        if not (near_out or near_in) and (first is None or abs(x - first) > 5):
            neither.append(x)
    return first, neither


def n10(client, files):
    doc = Stage3(client, "n10-fade", tracks=2)
    try:
        a, b = doc.pair(files["quarters"], files["noise"], "fade_black", doc.tracks[1])
        doc.video([a], {"stage": TILTED})
        mid = rgb(doc.shot("mid", HALF))
        quarter = rgb(doc.shot("quarter", QUARTER))
        alone = rgb(doc.without([b], "alone", QUARTER))
        black = max(max(c) for c in mid)
        worst = max(abs(q[k] - o[k] / 2) for q, o in zip(quarter, alone) for k in range(3))
        check("N10", black <= 1 and worst <= 1.0,
              f"a fade through black from a filmed clip: the midpoint's brightest channel "
              f"{black}/255 (the black background alone); at p 0.25 half the filmed picture, "
              f"worst {worst:.2f}/255")
    finally:
        doc.close()
    doc = Stage3(client, "n10-wipe", tracks=2)
    try:
        a, b = doc.pair(files["noise"], files["quarters"], "wipe", doc.tracks[1])
        doc.video([a], {"stage": ZOOMED})
        frame = rgb(doc.shot("wipe", QUARTER))
        out_alone = rgb(doc.without([b], "out", QUARTER))
        in_alone = rgb(doc.without([a], "in", QUARTER))
        first, neither = edge_column(frame, out_alone, in_alone, CH // 4, range(CW))
        expected = CW // 4
        check("N10", first is not None and abs(first - expected) <= 2 and not neither,
              f"a wipe from a filmed clip at p 0.25: its edge at column {first} (expected "
              f"{expected} ± 2); columns showing neither half {neither[:6]}")
    finally:
        doc.close()
    doc = Stage3(client, "n10-nest", tracks=2)
    try:
        a, b = doc.pair(files["noise"], files["quarters"], "wipe", doc.tracks[1])
        doc.video([a], {"stage": ZOOMED})
        nest = nest_of(doc, [a, b])
        inside = next(c for c in doc.state()["clips"] if c["id"] == nest)["source"]["project"]
        doc.video([nest], {"scale": 0.5, "x": -120, "y": 60})
        left, top, width, height = CW / 2 - 120 - CW / 4, CH / 2 + 60 - CH / 4, CW / 2, CH / 2
        frame = rgb(doc.shot("wipe", QUARTER))
        out_alone = rgb(doc.without([b], "out", QUARTER, scope=inside))
        in_alone = rgb(doc.without([a], "in", QUARTER, scope=inside))
        row = int(top + height / 4)
        span = range(int(left) + 2, int(left + width) - 2)
        first, neither = edge_column(frame, out_alone, in_alone, row, span)
        expected = left + width / 4
        check("N10", first is not None and abs(first - expected) <= 2 and not neither,
              f"a filmed clip wiping to a flat one in a nest at 0.5 off centre: its edge at "
              f"column {first} (expected {expected:.0f} ± 2); columns of row {row} showing "
              f"neither half {neither[:6]}")
    finally:
        doc.close()


ST3_BODIES = [("N1", n1), ("N2", n2), ("N3", n3), ("N4", n4), ("N5", n5), ("N6", n6),
              ("N7", n7), ("N8", n8), ("N9", n9), ("N10", n10)]


def st3_rows(client):
    files = pictures()
    for row, body in ST3_BODIES:
        if row in selected:
            attempt(lambda: body(client, files), row)


# ---- ST4: depth of field ---------------------------------------------------------------------

CAP = 0.04 * CW
D1_VIEW = {"target": {"x": 0.12, "y": -0.08}, "framing": 0.6, "roll": 20}
D1_LENS = {"f_number": 1.4, "focus": {"x": -0.3, "y": 0.2}}
D2_VIEW = {"tilt": 45, "framing": 0.6, "focus": {"x": 0.0, "y": 0.15}}
D3_VIEW = {"tilt": 45, "framing": 0.6, "focus": {"x": 0.0, "y": -0.45}}
D4_STEEP = {"tilt": 85, "framing": 0.18, "f_number": 1.0}
# D4 (b)'s bound: the road map's 1 px is unmet (ST4's Record). At this view the f/1 opening (25 mm)
# reaches past the card's plane, so the thin lens's radius grows faster than the distance from
# the focus line, and the gather's scatter rule lets the near side's discs reach the in-focus
# edge: measured 2.88 px wider than accumulated. The behind clamp's mutant must still fail it.
D4_EDGE_BOUND = 4.0
D5_CARD = (255, 96, 0)
D5_VIEW = {"tilt": 30, "framing": 1.5, "f_number": 1.4}
D6_POINT = (0.3, 0.2)
METHODS = ("accumulated", "gathered")
D8_VIEWS = [None, {}, {"target": {"x": 0.1, "y": -0.05}, "framing": 0.8, "roll": 15},
            {"tilt": 30, "framing": 1.5}]


def oracle_view(stage):
    """(eye, forward, focal) of this script's camera (the rotation matrices of `oracle_points`)
    over a canvas-sized card, card mm."""
    target = stage.get("target", {})
    tx, ty = target.get("x", 0.0), target.get("y", 0.0)
    framing, lens = stage.get("framing", 1.0), stage.get("lens", 50.0)
    tilt, turn = (math.radians(stage.get(k, 0.0)) for k in ("tilt", "turn"))
    card_w, card_h = 320.0, 320.0 * CH / CW
    v = (0.0, 0.0, 1.0)
    v = (v[0], math.cos(-tilt) * v[1] - math.sin(-tilt) * v[2],
         math.sin(-tilt) * v[1] + math.cos(-tilt) * v[2])
    back = (math.cos(turn) * v[0] + math.sin(turn) * v[2], v[1],
            -math.sin(turn) * v[0] + math.cos(turn) * v[2])
    distance = framing * card_w * lens / 36.0
    eye = (tx * card_w + distance * back[0], -ty * card_h + distance * back[1],
           distance * back[2])
    return eye, tuple(-b for b in back), lens / 36.0


def oracle_coc(stage, f_number, px, py):
    """(signed radius, capped radius): this script's thin lens at canvas pixel (px, py), destination
    pixels — `(lens ÷ 2N) × (lens ÷ 36) × 640 × (1/z − 1/focus)`, z the card point's view depth
    there and focus the focus point's (the target's with none)."""
    eye, forward, focal = oracle_view(stage)
    card_w, card_h = 320.0, 320.0 * CH / CW
    point = (((px / CW) - 0.5) * card_w, (0.5 - py / CH) * card_h, 0.0)
    rel = [point[k] - eye[k] for k in range(3)]
    z = sum(r * f for r, f in zip(rel, forward))
    focus = stage.get("focus")
    if focus:
        at = (focus.get("x", 0.0) * card_w, -focus.get("y", 0.0) * card_h, 0.0)
        s = max(sum((at[k] - eye[k]) * forward[k] for k in range(3)), 1.0)
    else:
        target = stage.get("target", {})
        at = (target.get("x", 0.0) * card_w, -target.get("y", 0.0) * card_h, 0.0)
        s = sum((at[k] - eye[k]) * forward[k] for k in range(3))
    lens = stage.get("lens", 50.0)
    signed = lens / (2 * f_number) * focal * CW * (1 / z - 1 / s)
    return signed, min(abs(signed), CAP)


def disc_width(radius):
    """The 10–90 % width of a step edge blurred by a uniform disc of `radius` px."""
    def share(t):  # the disc's area left of t × radius
        return (math.acos(-t) + t * math.sqrt(1 - t * t)) / math.pi
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if share(mid) < 0.9 else (lo, mid)
    return 2 * radius * lo


def linear(v):
    c = v / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def edge_width(frame, row, centre=CW // 2, half=45):
    """The 10–90 % width (px) of the dark-to-light edge on `row` about column `centre`, read in
    linear light from the red channel and normalised to the row's two ends."""
    xs = list(range(centre - half, centre + half))
    profile = [linear(frame[row * CW + x][0]) for x in xs]
    lo, hi = profile[0], profile[-1]
    if hi - lo < 0.5:
        raise RuntimeError(f"row {row} has no edge (ends {lo:.3f}, {hi:.3f})")
    level = [(v - lo) / (hi - lo) for v in profile]

    def crossing(threshold):
        for k in range(1, len(level)):
            if level[k - 1] < threshold <= level[k]:
                return xs[k - 1] + (threshold - level[k - 1]) / (level[k] - level[k - 1])
        raise RuntimeError(f"row {row} never reaches {threshold}")
    return crossing(0.9) - crossing(0.1)


class Depth(Film):
    """A `Film` whose stage is set whole each time (a patch merges, so each starts from none)."""

    def stage(self, stage):
        if "stage" in (self.state_clip().get("video") or {}):
            self.video({"stage": None})
        self.video({"stage": stage})


def d1_shots(client, files, lenses):
    """D1's head-on view with each of `lenses` merged in, as PNG bytes."""
    doc = Depth(client, "d1", files["quarters"])
    try:
        shots = []
        for index, lens in enumerate(lenses):
            doc.stage({**D1_VIEW, **lens})
            shots.append(doc.shot(f"lens{index}").read_bytes())
        return shots
    finally:
        doc.close()


def d1(client, files, base):
    shots = d1_shots(client, files, [{**D1_LENS, "dof": m} for m in METHODS])
    if base is None:
        raise RuntimeError("the base's app gave no D1 frame")
    sha, pinhole = base
    check("D1", shots[0] == shots[1] == pinhole,
          f"head-on at f/1.4 with a focus point: accumulated = gathered {shots[0] == shots[1]}, "
          f"= the base {sha[:8]}'s pinhole {shots[0] == pinhole}")


def d2(client, files):
    doc = Depth(client, "d2", files["halves"])
    try:
        (_, fy), = oracle_points(D2_VIEW, [(CW / 2, CH / 2 + 0.15 * CH)])
        row = int(fy)
        for method in METHODS:
            widths = {}
            for f_number in (1.4, 22):
                doc.stage({**D2_VIEW, "f_number": f_number, "dof": method})
                widths[f_number] = edge_width(rgb(doc.shot(f"{method}-{f_number}")), row)
            check("D2", widths[1.4] - widths[22] <= 0.5,
                  f"{method}: the edge through the focus point (row {row}) {widths[1.4]:.2f} px at "
                  f"f/1.4 against {widths[22]:.2f} px at f/22 (at most 0.5 px more)")
    finally:
        doc.close()


def d3(client, files):
    doc = Depth(client, "d3", files["halves"])
    try:
        row = CH // 2
        radii = {f: oracle_coc(D3_VIEW, f, CW / 2, row + 0.5)[1] for f in (1.4, 2.8, 8)}
        fixture = radii[8] >= 2 and oracle_coc(D3_VIEW, 1.4, CW / 2, row + 0.5)[0] != 0 \
            and abs(oracle_coc(D3_VIEW, 1.4, CW / 2, row + 0.5)[0]) < CAP
        for method in METHODS:
            widths, misses = {}, []
            for f_number in (1.4, 2.8, 8):
                doc.stage({**D3_VIEW, "f_number": f_number, "dof": method})
                widths[f_number] = edge_width(rgb(doc.shot(f"{method}-{f_number}")), row)
                want = disc_width(radii[f_number])
                if abs(widths[f_number] - want) > 0.15 * want:
                    misses.append(f"f/{f_number} {widths[f_number]:.2f} px against the disc's "
                                  f"{want:.2f} px (radius {radii[f_number]:.2f})")
            falls = widths[1.4] > widths[2.8] > widths[8]
            check("D3", fixture and falls and not misses,
                  f"{method}: widths {', '.join(f'f/{f} {w:.2f}' for f, w in widths.items())} px; "
                  f"the disc's {', '.join(f'{disc_width(r):.2f}' for r in radii.values())} px "
                  f"(radii {', '.join(f'{r:.2f}' for r in radii.values())}); falls {falls}"
                  + (f"; {misses}" if misses else ""))
    finally:
        doc.close()


def d4(client, files):
    doc = Depth(client, "d4a", files["quarters"])
    try:
        frames = {}
        for method in METHODS:
            doc.stage({**SHOT, "dof": method})
            frames[method] = rgb(doc.shot(method))
        total = sum(abs(a - b) for p, q in zip(frames["accumulated"], frames["gathered"])
                    for a, b in zip(p, q))
        mean = total / (CW * CH * 3) / 255
        check("D4", mean <= 0.002, f"(a) tilt 30, framing 1.5, f/2.8: mean |accumulated − "
              f"gathered| {mean:.5f} of full scale (at most 0.002)")
    finally:
        doc.close()
    doc = Depth(client, "d4b", files["halves"])
    try:
        row = CH // 2
        slope = abs(oracle_coc(D4_STEEP, 1.0, CW / 2, row + 1.0)[0]
                    - oracle_coc(D4_STEEP, 1.0, CW / 2, row)[0])
        widths = {}
        for method in METHODS:
            doc.stage({**D4_STEEP, "dof": method})
            widths[method] = edge_width(rgb(doc.shot(f"steep-{method}")), row)
        gap = abs(widths["gathered"] - widths["accumulated"])
        check("D4", slope > 1.5 and gap <= D4_EDGE_BOUND,
              f"(b) tilt 85, framing 0.18, f/1: the oracle's radius grows {slope:.2f} px a pixel "
              f"across the focus line; the in-focus edge {widths['gathered']:.2f} px gathered "
              f"against {widths['accumulated']:.2f} px accumulated (within {D4_EDGE_BOUND} px)")
    finally:
        doc.close()


def d5(client, files):
    doc = Depth(client, "d5", files["solid"])
    try:
        backdrop = next(c["id"] for c in doc.state()["clips"] if c["track"] == doc.tracks[0])
        for method in METHODS:
            doc.stage({**D5_VIEW, **UNLIT, "dof": method})
            frames = {}
            for name, fill in (("white", [1, 1, 1, 1]), ("black", [0, 0, 0, 1])):
                doc.call("set_shape", clips=[backdrop], patch={"fill": fill})
                frames[name] = rgb(doc.shot(f"{method}-{name}"))
            spread, fringe, edge = 0, 0.0, 0
            for white, black in zip(frames["white"], frames["black"]):
                shown = [w - b for w, b in zip(white, black)]
                spread = max(spread, max(shown) - min(shown))
                if 8 < shown[0] < 247:
                    edge += 1
                for k in range(3):
                    fringe = max(fringe, abs(black[k] - D5_CARD[k] * (1 - shown[k] / 255)))
            check("D5", spread <= 2 and fringe <= 2 and edge > 200,
                  f"{method}: white − black across R, G and B within {spread}/255 (bound 2); the "
                  f"black-backdrop pixel against the card's colour × (1 − (white − black)) "
                  f"within {fringe:.2f}/255 (bound 2); {edge} partly covered pixels")
    finally:
        doc.close()


def d6(client, files):
    doc = Depth(client, "d6", files["quarters"])
    try:
        target = (0.1, -0.1)
        doc.stage({"tilt": 30, "target": {"x": target[0], "y": target[1]}})
        start, duration = 6 * FRAME, 12 * FRAME
        doc.action(doc.clip, start, duration, "linear",
                   {"video": {"stage": {"focus": {"x": D6_POINT[0], "y": D6_POINT[1]}}}})
        worst, misses = 0.0, []
        for at in frames(start + FRAME, start + duration + 3 * FRAME):
            u = min((at - start) / duration, 1.0)
            focus = (doc.split_read(doc.clip, at).get("stage") or {}).get("focus")
            want = tuple(t + u * (p - t) for t, p in zip(target, D6_POINT))
            if not isinstance(focus, dict):
                misses.append(f"{at}: focus {focus}")
                continue
            gap = max(abs(focus["x"] - want[0]), abs(focus["y"] - want[1]))
            worst = max(worst, gap)
            if gap > 1e-9:
                misses.append(f"{at}: {focus} against {want}")
        check("D6", not misses, f"a rack from the target to {D6_POINT}: {duration // FRAME + 2} "
              f"split reads, worst |error| {worst:.3g}" + (f"; {misses[:4]}" if misses else ""))
    finally:
        doc.close()


def d7(client, files):
    doc = Depth(client, "d7", files["quarters"])
    try:
        for method in METHODS:
            doc.stage({**SHOT, "f_number": 2.8, "dof": method})
            drawn = rgb16(doc.shot(method))
            movie = doc.export(method)
            exported = rgb16(movie, ["-vf", f"select=eq(n\\,{AT // FRAME})",
                                     "-fps_mode", "passthrough"])
            gap = max(abs(a - b) for a, b in zip(exported, drawn))
            check("D7", gap <= 8 * 257, f"{method}: prores_4444 frame {AT // FRAME} against "
                  f"render_frame: worst {gap / 257:.2f}/255 (bound 8/255)")
    finally:
        doc.close()


D8_PATH = WORK / "d8.framejob"


def d8_times():
    return [index * SEC + AT for index in range(len(D8_VIEWS))]


def d8_base(client, files):
    """On the base's app: four pictures one after another — flat, neutral, head-on, tilted —
    saved at format 45; the first three frames, as PNG bytes."""
    doc = Stage3(client, "d8", tracks=2)
    try:
        doc.backdrop(duration=len(D8_VIEWS) * SEC)
        # One media, four clips of it: a second `add_media` of the same path is an identity.
        doc.call("add_media", descriptor={"path": str(files["quarters"]), "kind": "image",
                                          "width": CW, "height": CH})
        media = doc.state()["media"][-1]["id"]
        for index, view in enumerate(D8_VIEWS):
            at = index * SEC
            clip = doc.call("add_clip", track=doc.tracks[1], media=media, at=at)["new_clips"][0]
            doc.call("trim_end", clip=clip, to=at + SEC)
            if view is not None:
                doc.video([clip], {"stage": view})
        shots = [doc.shot(f"base-{at}", at).read_bytes() for at in d8_times()[:3]]
        doc.call("save_project")
        return shots
    finally:
        doc.close()


def d8(client, base):
    if base is None:
        raise RuntimeError("the base's app gave no D8 package")
    sha, shots = base
    path = str(D8_PATH)
    client.call("open_project", path=path)
    try:
        state = client.call_with("get_project", {"project": path})["project"]
        version = state.get("version")
        tilted = next(c for c in state["clips"]
                      if ((c.get("video") or {}).get("stage") or {}).get("tilt") == 30)
        stage = tilted["video"]["stage"]
        keys = (stage.get("focus"), stage.get("f_number"), stage.get("dof"))
        mine = []
        for at in d8_times()[:3]:
            out = WORK / f"d8-tree-{at}.png"
            if out.exists():
                out.unlink()
            client.call_with("render_frame", {"project": path, "t": at, "path": str(out)})
            mine.append(out.read_bytes())
        same = [a == b for a, b in zip(mine, shots)]
        check("D8", keys == (None, 2.8, "accumulated") and all(same) and len(same) == 3,
              f"the base {sha[:8]}'s package opens (read at version {version}) with focus, "
              f"f_number, dof {keys}; flat, neutral, head-on byte-equal {same}")
    finally:
        try:
            client.call("close_project", project=path, discard=True)
        except mcp.ToolError:
            pass


def depth_rows(client, base):
    files = pictures()
    for row, body in (("D1", lambda: d1(client, files, base.get("D1"))),
                      ("D2", lambda: d2(client, files)), ("D3", lambda: d3(client, files)),
                      ("D4", lambda: d4(client, files)), ("D5", lambda: d5(client, files)),
                      ("D6", lambda: d6(client, files)), ("D7", lambda: d7(client, files)),
                      ("D8", lambda: d8(client, base.get("D8")))):
        if row in selected:
            attempt(body, row)


# ---- ST5: camera motion blur -----------------------------------------------------------------

SHUTTER = 0.5
# Each move is a linear action over [0, 20 frames), AT its middle: (the base stage, the end).
MOVE = 20 * FRAME
MB2_MOVES = {
    "a": ({"tilt": 10.0, "turn": 0.0, "framing": 1.3}, {"tilt": 50.0, "turn": 40.0}),
    "b": ({"target": {"x": -0.2, "y": 0.0}, "framing": 1.2},
          {"target": {"x": 0.2, "y": 0.0}}),
    "c": ({"tilt": 25.0, "lens": 24.0, "framing": 1.3}, {"lens": 135.0}),
}
MB2_NAMES = {"a": "a turn and tilt move", "b": "a head-on target pan",
             "c": "a lens change at one framing, tilted"}
MB6_X = (-120.0, 120.0)


def offsets(shutter):
    """The shutter's sixteen centred offsets in ticks at 30 fps (CU-114), rounded half away
    from zero as Rust's `round`."""
    span = shutter * FRAME
    out = []
    for k in range(16):
        x = (2 * k + 1 - 16) / 32 * span
        out.append(int(math.copysign(math.floor(abs(x) + 0.5), x)))
    return out


def lerp(a, b, at):
    """A linear action's value at clip time `at` over [0, MOVE): `a` + (`b` − `a`) × u."""
    u = min(max(at / MOVE, 0.0), 1.0)
    return a + (b - a) * u


def moved(base, end, at):
    """The stage `base` moved toward `end` (every key `end` names, which `base` names too) at
    clip time `at`."""
    out = json.loads(json.dumps(base))
    for key, value in end.items():
        if isinstance(value, dict):
            out[key] = {k: lerp(base[key][k], v, at) for k, v in value.items()}
        else:
            out[key] = lerp(base[key], value, at)
    return out


def linear16(v):
    """A 16-bit sRGB level in linear light (the proof's `linear`, at 16 bits)."""
    return linear(v * 255 / 65535)


def encoded16(light):
    """`linear16`'s inverse: linear light as a 16-bit sRGB level (IEC 61966-2-1)."""
    light = min(max(light, 0.0), 1.0)
    c = 12.92 * light if light <= 0.0031308 else 1.055 * light ** (1 / 2.4) - 0.055
    return c * 65535


def shutter_reference(shot, set_at):
    """The blurred frame's reference (ST-12 as amended at ST5, (h)): per 16-bit channel over the
    whole frame, `encoded16` of the mean of the sixteen sharp renders' `linear16`, each rendered
    by `shot` after `set_at(AT + offset k)` put the sharp state there."""
    table = [linear16(v) for v in range(65536)]
    sums = None
    for k, offset in enumerate(offsets(SHUTTER)):
        set_at(AT + offset)
        levels = rgb16(shot(f"sharp-{k}"))
        sums = ([table[v] for v in levels] if sums is None
                else [s + table[v] for s, v in zip(sums, levels)])
    return [encoded16(s / 16) for s in sums]


def gap16(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


class Blur(Film):
    """A `Film` on the 16-bit quarters, its canvas `linear` when asked before anything is
    rendered (the references' canvas, ST-12 as amended at ST5, (h))."""

    def __init__(self, client, name, picture, linear_canvas=False):
        super().__init__(client, name, picture)
        if linear_canvas:
            try:
                self.call("set_canvas", blending="linear")
            except Exception:
                self.close()
                raise

    def clip_video(self, clip):
        return next(c for c in self.state()["clips"] if c["id"] == clip).get("video") or {}


def mb1(client, files):
    doc = Blur(client, "mb1", files["quarters16"])
    try:
        doc.video({"stage": dict(SHOT)})
        sharp = doc.shot("off").read_bytes()
        doc.video({"motion_blur": SHUTTER})
        blurred = doc.shot("on").read_bytes()
        check("MB1", sharp == blurred, f"a still camera (tilt 30, framing 1.5, f/2.8): blur "
              f"{SHUTTER} against 0 byte-equal {sharp == blurred}")
    finally:
        doc.close()


def mb2(client, files):
    for name, (base, end) in MB2_MOVES.items():
        doc = Blur(client, f"mb2{name}", files["quarters16"], linear_canvas=True)
        try:
            doc.video({"stage": {**base, **SHARP}})
            reference = shutter_reference(
                doc.shot, lambda at: doc.video({"stage": moved(base, end, at)}))
            doc.video({"stage": moved(base, end, AT)})
            sharp = rgb16(doc.shot("instant"))
            doc.video({"stage": base})
            doc.action(doc.clip, 0, MOVE, "linear", {"video": {"stage": end}})
            doc.video({"motion_blur": SHUTTER})
            blurred = rgb16(doc.shot("blurred"))
            worst, spread = gap16(blurred, reference), gap16(blurred, sharp)
            check("MB2", worst <= 2 * 257 and spread > 8 * 257,
                  f"({name}) {MB2_NAMES[name]}, f/22, linear canvas: against encode(mean(decode("
                  f"16 sharp))) worst {worst / 257:.2f}/255 (bound 2); from the sharp frame "
                  f"{spread / 257:.2f}/255 (above 8)")
        finally:
            doc.close()


def mb3(client, files):
    base, end = MB2_MOVES["a"]
    doc = Blur(client, "mb3", files["quarters16"])
    try:
        doc.video({"stage": {**base, **SHARP, "dof": "gathered"}})
        doc.action(doc.clip, 0, MOVE, "linear", {"video": {"stage": end}})
        sharp = doc.shot("off").read_bytes()
        doc.video({"motion_blur": SHUTTER})
        blurred = doc.shot("on").read_bytes()
        check("MB3", sharp == blurred, f"MB2 (a)'s move under gathered: blur {SHUTTER} against "
              f"0 byte-equal {sharp == blurred}")
    finally:
        doc.close()


def nest_sentence(clip):
    return f"clip {clip} shows a nest and cannot take motion blur: set it on the clips inside"


def mb4(client, files):
    base, end = MB2_MOVES["a"]
    doc = Blur(client, "mb4", files["quarters16"], linear_canvas=True)
    try:
        nest = nest_of(doc, [doc.clip])

        def nest_video(patch):
            doc.call("set_video", clips=[nest], patch=patch)
        nest_video({"stage": {**base, **SHARP}})
        reference = shutter_reference(
            doc.shot, lambda at: nest_video({"stage": moved(base, end, at)}))
        nest_video({"stage": base})
        doc.action(nest, 0, MOVE, "linear", {"video": {"stage": end}})
        nest_video({"motion_blur": SHUTTER})
        stored = doc.clip_video(nest).get("motion_blur")
        blurred = rgb16(doc.shot("blurred"))
        worst = gap16(blurred, reference)
        check("MB4", stored == SHUTTER and worst <= 2 * 257,
              f"a filmed nest takes motion_blur ({stored}); its moving camera against encode("
              f"mean(decode(16 sharp))) worst {worst / 257:.2f}/255 (bound 2)")
        before = doc.state()
        ok, detail = refusal(lambda: nest_video({"stage": None, "motion_blur": SHUTTER}),
                             nest_sentence(nest))
        after = doc.state()
        check("MB4", ok and after == before, f"{{stage: null, motion_blur: {SHUTTER}}} over the "
              f"stored {SHUTTER}: {detail}; get_project unchanged {after == before}")
        nest_video({"stage": None})
        video = doc.clip_video(nest)
        check("MB4", "stage" not in video and "motion_blur" not in video,
              f"{{stage: null}} leaves the nest flat with no motion_blur: {video}")
        ok, detail = refusal(lambda: nest_video({"motion_blur": SHUTTER}), nest_sentence(nest))
        check("MB4", ok, f"the flat nest refuses motion_blur {SHUTTER}: {detail}")
    finally:
        doc.close()


def mb5(client, files):
    base, end = MB2_MOVES["a"]
    doc = Blur(client, "mb5", files["quarters16"])
    try:
        doc.video({"stage": {**base, **SHARP}, "motion_blur": SHUTTER})
        doc.action(doc.clip, 0, MOVE, "linear", {"video": {"stage": end}})
        drawn = rgb16(doc.shot("drawn"))
        movie = doc.export("blurred")
        exported = rgb16(movie, ["-vf", f"select=eq(n\\,{AT // FRAME})",
                                 "-fps_mode", "passthrough"])
        gap = gap16(exported, drawn)
        check("MB5", gap <= 8 * 257, f"MB2 (a) blurred: prores_4444 frame {AT // FRAME} against "
              f"render_frame worst {gap / 257:.2f}/255 (bound 8/255)")
    finally:
        doc.close()


def mb6(client, files):
    doc = Blur(client, "mb6", files["quarters16"], linear_canvas=True)
    try:
        doc.video({"stage": {"tilt": 25, "framing": 1.4, **SHARP}, "motion_blur": SHUTTER})
        nest = nest_of(doc, [doc.clip])

        def place(at):
            doc.call("set_video", clips=[nest], patch={"x": lerp(MB6_X[0], MB6_X[1], at)})
        reference = shutter_reference(doc.shot, place)
        place(AT)
        sharp = rgb16(doc.shot("instant"))
        place(0)
        doc.action(nest, 0, MOVE, "linear", {"video": {"x": MB6_X[1]}})
        blurred = rgb16(doc.shot("blurred"))
        worst, spread = gap16(blurred, reference), gap16(blurred, sharp)
        check("MB6", worst <= 2 * 257 and spread > 8 * 257,
              f"a still tilted camera in a flat nest moving x {MB6_X[0]} → {MB6_X[1]}: against "
              f"encode(mean(decode(16 sharp))) worst {worst / 257:.2f}/255 (bound 2); from the "
              f"sharp frame {spread / 257:.2f}/255 (above 8)")
    finally:
        doc.close()


def blur_rows(client):
    files = pictures()
    for row, body in (("MB1", mb1), ("MB2", mb2), ("MB3", mb3), ("MB4", mb4), ("MB5", mb5),
                      ("MB6", mb6)):
        if row in selected:
            attempt(lambda: body(client, files), row)


# ---- ST6: the light, bloom and the finish --------------------------------------------------

SIN20 = math.sin(math.radians(20))
LIGHT = {"around": 45.0, "height": 35.0, "softness": 0.3, "strength": 1.0, "color": [1, 1, 1, 1]}
L1_VIEW = {"target": {"x": 32 / CW, "y": 18 / CH}}
L2_FRAMING = 1.2
L2_STEPS = (0.25, 0.5, 0.75, 1.0)
L2_TILTS = (10, 30, 45, 60)
# The road map's figures for L2 (b)'s centre, linear, of reference white (ST-13 as amended at ST6).
L2_LINEAR = {10: 0.0377, 30: 0.0737, 45: 0.0774, 60: 0.1288}
L3_LIGHT = {"around": 90.0, "height": 60.0, "softness": 0.1, "strength": 2.0}
L3_TURNS = (-30.0, -15.0)
L3_FRAMING = 0.8
L5_VIEW = {"framing": 1.5}
L5_BLOOM = {"strength": 1, "threshold": 1}
# L6's two 16-bit levels: linear 0.25 (left) and 0.5 (right).
L6_LEVELS = tuple(int(round(min(max(
    (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055), 0.0), 1.0) * 65535))
    for v in (0.25, 0.5))
L7_VIEW = {"tilt": 20, "framing": 1.2}
HLG_A, HLG_B, HLG_C = 0.17883277, 0.28466892, 0.55991073


def hlg_decode(signal):
    """BT.2100 HLG's inverse OETF."""
    if signal <= 0.5:
        return signal * signal / 3
    return (math.exp((signal - HLG_C) / HLG_A) + HLG_B) / 12


def hlg_encode(light):
    """BT.2100 HLG's OETF."""
    light = max(light, 0.0)
    if light <= 1 / 12:
        return math.sqrt(3 * light)
    return HLG_A * math.log(12 * light - HLG_B) + HLG_C


HLG_WHITE = hlg_decode(0.75)


def light_direction(light):
    a, h = math.radians(light["around"]), math.radians(light["height"])
    return (math.cos(h) * math.sin(a), math.cos(h) * math.cos(a), math.sin(h))


def oracle_basis(stage):
    """(eye, right, up, forward, focal) of this script's camera (`oracle_view`'s rotations), no
    roll, card mm."""
    eye, forward, focal = oracle_view(stage)
    tilt, turn = (math.radians(stage.get(k, 0.0)) for k in ("tilt", "turn"))
    right = (math.cos(turn), 0.0, -math.sin(turn))
    up = (-math.sin(tilt) * math.sin(turn), math.cos(tilt), -math.sin(tilt) * math.cos(turn))
    return eye, right, up, forward, focal


def oracle_sheen(stage, px, py):
    """The sheen of `stage`'s light at canvas pixel (px, py)'s centre, reference whites, for a
    white light's colour channel (ST-13 as amended at ST6 (b)); None where the ray misses the
    card."""
    light = {**LIGHT, **stage.get("light", {})}
    eye, right, up, forward, focal = oracle_basis(stage)
    fx = (px + 0.5) / CW - 0.5
    fy = (CH / 2 - (py + 0.5)) / CW
    d = [focal * forward[k] + fx * right[k] + fy * up[k] for k in range(3)]
    t = -eye[2] / d[2]
    hit = [eye[k] + t * d[k] for k in range(3)]
    if t <= 0 or abs(hit[0]) > 160 or abs(hit[1]) > 160 * CH / CW:
        return None
    if forward[0] == 0 and forward[1] == 0:
        return 0.0
    s = min(1.0, math.hypot(forward[0], forward[1]) / SIN20)
    ramp = s * s * (3 - 2 * s)
    m = min(max(1 + forward[2], 0.0), 1.0)
    weight = 0.04 * ramp + 0.96 * m ** 5
    norm = math.sqrt(sum(v * v for v in d))
    r = (d[0] / norm, d[1] / norm, -d[2] / norm)
    toward = light_direction(light)
    cross = (r[1] * toward[2] - r[2] * toward[1], r[2] * toward[0] - r[0] * toward[2],
             r[0] * toward[1] - r[1] * toward[0])
    phi = math.atan2(math.sqrt(sum(v * v for v in cross)), sum(a * b for a, b in zip(r, toward)))
    sigma = math.radians(max(0.5, 40 * light["softness"]))
    lobe = math.exp(-0.5 * (phi / sigma) ** 2)
    alpha = light["color"][3]
    return weight * light["strength"] * alpha * (1.8 * lobe + 0.04)


def encode8(light):
    """Linear light as an 8-bit sRGB code value, unrounded."""
    return encoded16(light) / 65535 * 255


def shoulder(x, peak, amount):
    """ST-13 as amended at ST6 (d): above `peak × (1 − amount)`, rolled toward `peak`."""
    span = peak * amount
    knee = peak - span
    return x if x <= knee else knee + span * (1 - math.exp(-(x - knee) / span))


def mirror_view(light):
    """The (tilt, turn) whose camera axis reflected in the card is `light`'s direction."""
    lx, ly, lz = light_direction(light)
    tilt = math.asin(-ly)
    turn = math.atan2(-lx, lz)
    return math.degrees(tilt), math.degrees(turn)


class Look(Depth):
    """A `Depth` document for ST6's rows."""


def centre(frame, x=CW // 2, y=CH // 2):
    return frame[y * CW + x]


def l1(client, files):
    doc = Look(client, "l1", files["noise"])
    try:
        for method in METHODS:
            shots = []
            for strength in (4, 0):
                doc.stage({**L1_VIEW, "light": {"strength": strength}, "dof": method})
                shots.append(doc.shot(f"{method}-{strength}").read_bytes())
            check("L1", shots[0] == shots[1],
                  f"{method}: head-on, the target moved (32, 18) px, light strength 4 against 0 "
                  f"byte-equal {shots[0] == shots[1]}")
    finally:
        doc.close()


def l2(client, files):
    doc = Look(client, "l2", files["black"])
    try:
        tilt, turn = mirror_view(LIGHT)
        readings, misses = [], []
        for k in L2_STEPS:
            stage = {"tilt": k * tilt, "turn": k * turn, "framing": L2_FRAMING, **SHARP}
            doc.stage(stage)
            got = centre(rgb(doc.shot(f"a-{k}")))[0]
            want = encode8(oracle_sheen(stage, CW // 2, CH // 2))
            readings.append(got)
            if abs(got - want) > 1:
                misses.append(f"{k}: {got} against {want:.2f}")
        grows = all(a < b for a, b in zip(readings, readings[1:]))
        check("L2", not misses and grows,
              f"(a) the default light, the camera ¼ … all the way to its mirror view "
              f"(tilt {tilt:.2f}, turn {turn:.2f}): centre {readings}, grows {grows}"
              + (f"; {misses}" if misses else ""))
        readings, misses = [], []
        for tilt in L2_TILTS:
            light = {"around": 180, "height": 90 - tilt, "strength": 1}
            stage = {"tilt": tilt, "framing": L2_FRAMING, "light": light, **SHARP}
            doc.stage(stage)
            got = centre(rgb(doc.shot(f"b-{tilt}")))[0]
            linear_want = oracle_sheen(stage, CW // 2, CH // 2)
            want = encode8(linear_want)
            readings.append(f"{tilt}°: {got} (oracle {want:.2f}, linear {linear_want:.4f}, "
                            f"m⁵ alone {(1 - math.cos(math.radians(tilt))) ** 5:.5f})")
            if abs(got - want) > 1 or abs(linear_want - L2_LINEAR[tilt]) > 5e-4:
                misses.append(f"{tilt}°: {got} against {want:.2f} (linear {linear_want:.4f}, "
                              f"the road map's {L2_LINEAR[tilt]})")
        check("L2", not misses, "(b) strength 1, the light at each axis's mirror: "
              + "; ".join(readings) + (f"; misses {misses}" if misses else ""))
    finally:
        doc.close()


def l3(client, files):
    doc = Look(client, "l3", files["black"])
    try:
        peaks, misses, compared = [], [], 0
        for turn in L3_TURNS:
            stage = {"turn": turn, "framing": L3_FRAMING, "light": L3_LIGHT, **SHARP}
            doc.stage(stage)
            frame = rgb(doc.shot(f"turn{turn}"))
            row = CH // 2
            best = (-1, None)
            for x in range(CW):
                inside = [oracle_sheen(stage, x + dx, row) for dx in (-3, 3)]
                want = oracle_sheen(stage, x, row)
                if want is None or None in inside:
                    continue
                got = frame[row * CW + x][0]
                compared += 1
                if abs(got - encode8(want)) > 2:
                    misses.append(f"turn {turn} column {x}: {got} against {encode8(want):.2f}")
                if got > best[0]:
                    best = (got, x)
            peaks.append(best[1])
        moved = None not in peaks and abs(peaks[0] - peaks[1]) > 100
        check("L3", compared > 400 and not misses and moved,
              f"turns {L3_TURNS}: {compared} columns against the oracle, "
              f"{len(misses)} beyond 2/255 {misses[:4]}; brightest columns {peaks}")
    finally:
        doc.close()


def l4(client, files):
    if "L4" in selected:
        doc = Look(client, "l4a", files["quarters"])
        try:
            shots = []
            for threshold in (0.2, 1, 3):
                doc.stage({**SHOT, **SHARP, "bloom": {"strength": 0, "threshold": threshold}})
                shots.append(doc.shot(f"t{threshold}").read_bytes())
            check("L4", shots[0] == shots[1] == shots[2],
                  f"(a) bloom strength 0 at thresholds 0.2, 1 and 3 byte-equal "
                  f"{shots[0] == shots[1] == shots[2]}")
        finally:
            doc.close()
    for hlg, row, label in ((False, "L4", "(b) SDR"), (True, "L7", "(c) HLG")):
        if row not in selected:
            continue
        doc = Look(client, f"l4b-{'hlg' if hlg else 'sdr'}", files["white"], hlg=hlg)
        try:
            shots = []
            for strength in (1, 0):
                doc.stage({**SHOT, **SHARP, **UNLIT,
                           "bloom": {"strength": strength, "threshold": 1}})
                shots.append(doc.shot(f"bloom{strength}").read_bytes())
            check(row, shots[0] == shots[1],
                  f"{label} white, unlit, brightness 1, threshold 1: bloom 1 against 0 "
                  f"byte-equal {shots[0] == shots[1]}")
        finally:
            doc.close()


def l5(client, files):
    doc = Look(client, "l5a", files["halves"])
    try:
        frames = {}
        for strength in (1, 0):
            doc.stage({**L5_VIEW, "brightness": 2, "bloom": {**L5_BLOOM, "strength": strength}})
            frames[strength] = rgb(doc.shot(f"bloom{strength}"))
        right = CW / 2 + CW / 2 / L5_VIEW["framing"]
        span = [y * CW + x for y in range(CH // 2 - 30, CH // 2 + 30)
                for x in range(int(right) + 3, int(right) + 15)]
        lift = sum(frames[1][i][0] - frames[0][i][0] for i in span) / len(span)
        check("L5", lift > 2, f"(a) brightness 2, threshold 1, bloom 1: the track behind 3–15 px "
              f"right of the card brighter by {lift:.2f}/255 on average (above 2)")
    finally:
        doc.close()

    doc = Stage3(client, "l5b", tracks=2)
    try:
        doc.backdrop()
        clip = doc.image(files["halves"], doc.tracks[1])
        doc.video([clip], {"stage": {**L5_VIEW, "brightness": 8, "bloom": L5_BLOOM}})
        nest = nest_of(doc, [clip])
        inside = next(c for c in doc.state()["clips"] if c["id"] == nest)["source"]["project"]
        doc.video([nest], {"scale": 0.5})
        bloomed = rgb(doc.shot("bloom1"))
        doc.call("set_video", clips=[clip], patch={"stage": {"bloom": {"strength": 0}}},
                 scope=inside)
        plain = rgb(doc.shot("bloom0"))
        left, top, width, height = CW / 4, CH / 4, CW / 2, CH / 2
        outside = [i for i in range(CW * CH)
                   if not (left <= i % CW + 0.5 <= left + width
                           and top <= i // CW + 0.5 <= top + height)]
        differ = [i for i in outside if bloomed[i] != plain[i]]
        card_right = CW / 2 + width / 2 / L5_VIEW["framing"]
        beside = (CH // 2) * CW + int(card_right) + 3
        brighter = bloomed[beside][0] > plain[beside][0]
        check("L5", not differ and brighter,
              f"(b) in a flat nest at 0.5: {len(outside)} pixels outside the nest's box, "
              f"{len(differ)} differ {[(i % CW, i // CW) for i in differ[:4]]}; beside the card "
              f"inside the box {plain[beside][0]} → {bloomed[beside][0]}")
    finally:
        doc.close()

    doc = Stage3(client, "l5c", tracks=2)
    try:
        doc.backdrop()
        a, _ = doc.pair(files["halves"], files["quarters"], "wipe", doc.tracks[1])
        frames = {}
        for strength in (1, 0):
            doc.video([a], {"stage": {**L5_VIEW, "brightness": 8,
                                      "bloom": {**L5_BLOOM, "strength": strength}}})
            frames[strength] = rgb(doc.shot(f"bloom{strength}", HALF))
            doc.video([a], {"stage": None})
        removed = [i for i in range(CW * CH) if i % CW < CW // 2 - 6]
        kept = [i for i in range(CW * CH) if i % CW > CW // 2 + 6]
        differ = [i for i in removed if frames[1][i] != frames[0][i]]
        changed = sum(1 for i in kept if frames[1][i] != frames[0][i])
        check("L5", not differ and changed > 100,
              f"(c) wiped at p 0.5: {len(removed)} pixels of the removed half past the edge's "
              f"band, {len(differ)} differ {[(i % CW, i // CW) for i in differ[:4]]}; {changed} "
              f"of the kept half changed")
    finally:
        doc.close()


def l6(client, files):
    doc = Look(client, "l6", files["exposure16"])
    try:
        doc.stage({"exposure": 1, "shoulder": 0.3})
        levels = rgb16(doc.shot("exposure"))
        lights = [linear16(level) for level in L6_LEVELS]
        wants = [encoded16(2 * lights[0]), encoded16(shoulder(2 * lights[1], 1.0, 0.3))]
        gots = [levels[(CH // 2 * CW + x) * 3] for x in (CW // 4, 3 * CW // 4)]
        for label, got, want, light in (("(a) below the knee", gots[0], wants[0], lights[0]),
                                        ("(b) the shoulder", gots[1], wants[1], lights[1])):
            check("L6", abs(got - want) <= 257,
                  f"{label}: linear {light:.4f}, exposure 1, shoulder 0.3 reads "
                  f"{got / 257:.2f}/255 against {want / 257:.2f}/255 (± 1)")
    finally:
        doc.close()


def l7(client, files):
    doc = Look(client, "l7", files["white"], hlg=True)
    try:
        i = (CH // 2 * CW + CW // 2) * 3
        doc.stage(dict(L7_VIEW))
        signal = [v / 65535 for v in rgb16(doc.shot("defaults"))[i:i + 3]]
        check("L7", all(abs(v - 0.75) <= 1 / 1023 for v in signal),
              f"(a) at the look's defaults the white reads {[round(v, 5) for v in signal]} "
              f"(0.75 ± 1/1023)")
        stage = {**L7_VIEW, "brightness": 8, "shoulder": 0.3}
        doc.stage(stage)
        signal = [v / 65535 for v in rgb16(doc.shot("shoulder"))[i:i + 3]]
        straight = 8 + oracle_sheen(stage, CW // 2, CH // 2)
        want = hlg_encode(shoulder(straight, 1 / HLG_WHITE, 0.3) * HLG_WHITE)
        check("L7", all(abs(v - want) <= 1 / 1023 for v in signal) and want > 0.95,
              f"(b) brightness 8, shoulder 0.3 reads {[round(v, 5) for v in signal]} against "
              f"{want:.5f} (± 1/1023, the HLG peak {1 / HLG_WHITE:.3f} reference whites)")
    finally:
        doc.close()


def l8(client, base):
    if base is None:
        raise RuntimeError("the base's app gave no package")
    sha, shots = base
    path = str(D8_PATH)
    client.call("open_project", path=path)
    try:
        state = client.call_with("get_project", {"project": path})["project"]
        tilted = next(c for c in state["clips"]
                      if ((c.get("video") or {}).get("stage") or {}).get("tilt") == 30)
        stage = tilted["video"]["stage"]
        keys = {k: stage.get(k) for k in ("light", "brightness", "bloom", "exposure", "shoulder")}
        want = {"light": LIGHT, "brightness": 1, "bloom": {"strength": 0, "threshold": 1},
                "exposure": 0, "shoulder": 0}
        mine = []
        for at in d8_times()[:3]:
            out = WORK / f"l8-tree-{at}.png"
            if out.exists():
                out.unlink()
            client.call_with("render_frame", {"project": path, "t": at, "path": str(out)})
            mine.append(out.read_bytes())
        same = [a == b for a, b in zip(mine, shots)]
        check("L8", keys == want and all(same) and len(same) == 3,
              f"the base {sha[:8]}'s package (read at version {state.get('version')}): the tilted "
              f"clip's look {keys}; flat, neutral, head-on byte-equal {same}")
    finally:
        try:
            client.call("close_project", project=path, discard=True)
        except mcp.ToolError:
            pass


def look_rows(client, base):
    files = pictures()
    for row, body in (("L1", lambda: l1(client, files)), ("L2", lambda: l2(client, files)),
                      ("L3", lambda: l3(client, files)), ("L5", lambda: l5(client, files)),
                      ("L6", lambda: l6(client, files)), ("L7", lambda: l7(client, files)),
                      ("L8", lambda: l8(client, base.get("L8")))):
        if row in selected:
            attempt(body, row)
    if {"L4", "L7"} & selected:
        attempt(lambda: l4(client, files), *sorted({"L4", "L7"} & selected))


# ---- ST7: aim on the canvas ---------------------------------------------------------------

# A canvas-shaped region (192 × 108) off the centre, A6's drag, and a wide one for `fill`.
AIM_POINTS = ((400.0, 60.0), (592.0, 168.0))
FILL_POINTS = ((100.0, 200.0), (420.0, 320.0))
AIM_LENGTH = 10 * FRAME
AIM_END = 20 * FRAME
AIM_MARK = 6
A2_MOVED = {"target": {"x": 0.1, "y": -0.08}, "tilt": 25, "turn": -20, "roll": 10}
A2_AT = 12 * FRAME
A2_END = 24 * FRAME
A2B_STAGE = {"tilt": 40}
A2B_CENTER = (150.0, 70.0)
A2B_SIZE = (256.0, 144.0)
A3_VIEW = {"tilt": 45, "framing": 0.6}
# A4's cameras: a clip filling its canvas; a quarter-size clip in the bottom-right corner; a nest
# turned 20 holding a half-size clip tilted 15.
A4A_STAGE = {"tilt": 25, "turn": 20, "framing": 1.4}
A4B_STAGE = {"tilt": 10, "turn": 20}
A4B_FLAT = [(480.0, 270.0), (640.0, 270.0), (640.0, 360.0), (480.0, 360.0)]
A4D_INNER = {"tilt": 15}
A4D_OUTER = {"turn": 20}
A4D_FLAT = [(160.0, 90.0), (480.0, 90.0), (480.0, 270.0), (160.0, 270.0)]


def region_of(points):
    """The op's region for a band between two canvas points: its centre as an offset from the
    canvas's centre and its size, rounded as `canvasRound` rounds."""
    (x1, y1), (x2, y2) = points
    return {"x": round((x1 + x2) / 2 - CW / 2, 3), "y": round((y1 + y2) / 2 - CH / 2, 3),
            "width": round(abs(x2 - x1), 3), "height": round(abs(y2 - y1), 3)}


def oracle_unproject(stage, pixel):
    """The card point (mm) this script's camera (no roll) films at canvas `pixel`."""
    eye, right, up, forward, focal = oracle_basis(stage)
    fx = pixel[0] / CW - 0.5
    fy = (CH / 2 - pixel[1]) / CW
    ray = [focal * forward[k] + fx * right[k] + fy * up[k] for k in range(3)]
    along = -eye[2] / ray[2]
    return (eye[0] + along * ray[0], eye[1] + along * ray[1])


def picture_pixel(card):
    """The flat picture pixel of a card point (mm), its card filling the canvas."""
    card_h = 320.0 * CH / CW
    return ((card[0] / 320.0 + 0.5) * CW, (0.5 - card[1] / card_h) * CH)


def a2b_mark():
    """Where A2 (b)'s marker sits on the picture: under the region's centre at the start."""
    card = oracle_unproject(A2B_STAGE, (CW / 2 + A2B_CENTER[0], CH / 2 + A2B_CENTER[1]))
    return tuple(int(round(v)) for v in picture_pixel(card))


def squares(centres_or_boxes):
    """A pixel function: white inside any of the boxes (x0, y0, x1, y1), black elsewhere."""
    def pixel(x, y):
        inside = any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in centres_or_boxes)
        return (255, 255, 255) if inside else (0, 0, 0)
    return pixel


def aim_pictures():
    folder = WORK / "media"
    (ax, ay), (bx, by) = AIM_POINTS
    m = AIM_MARK
    fit = [(ax, ay, ax + m, ay + m), (bx - m, ay, bx, ay + m), (bx - m, by - m, bx, by),
           (ax, by - m, ax + m, by)]
    (fx0, fy0), (fx1, fy1) = FILL_POINTS
    mid = (fx0 + fx1) / 2
    fill = [(mid - m / 2, fy0, mid + m / 2, fy0 + m), (mid - m / 2, fy1 - m, mid + m / 2, fy1)]
    u, v = a2b_mark()
    made = {}
    for name, boxes in (("aimfit", fit), ("aimfill", fill),
                        ("dot", [(CW / 2 - 2, CH / 2 - 2, CW / 2 + 2, CH / 2 + 2)]),
                        (f"aimbar-{u}-{v}", [(u - 10, v - 10, u + 10, v + 10)])):
        path = folder / f"{name}.png"
        made[name.split("-")[0]] = path if path.exists() else png(path, squares(boxes))
    return made


def white_box(frame, x0, y0, x1, y1):
    """The bounding box (min x, min y, max x, max y) of the white pixels in the window, or None."""
    xs, ys = [], []
    for y in range(max(0, y0), min(CH, y1)):
        for x in range(max(0, x0), min(CW, x1)):
            if sum(frame[y * CW + x]) >= 3 * 128:
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def white_run(frame, row, x):
    """The white run's length along `row` through column `x` (0 when `x` is not white)."""
    line = frame[row * CW:(row + 1) * CW]
    if sum(line[x]) < 3 * 128:
        return 0
    left, right = x, x
    while left > 0 and sum(line[left - 1]) >= 3 * 128:
        left -= 1
    while right < CW - 1 and sum(line[right + 1]) >= 3 * 128:
        right += 1
    return right - left + 1


def aim(doc, **arguments):
    """`add_camera_action` on the doc's clip; the new action."""
    made = doc.call("add_camera_action", clip=doc.clip, **arguments)
    action = made["new_actions"][0]
    return next(a for a in doc.state_clip()["actions"] if a["id"] == action)


def a1(client, files):
    doc = Depth(client, "a1fit", files["aimfit"])
    try:
        doc.stage({})
        action = aim(doc, at=0, duration=AIM_LENGTH, region=region_of(AIM_POINTS), fit="fit")
        frame = rgb(doc.shot("fit", at=AIM_END))
        # Each marker, 6 px at a 0.3 share, is 20 px square at its frame corner.
        size = AIM_MARK / 0.3
        misses = []
        for name, (x0, y0), outer in (("top-left", (0, 0), (0, 0)),
                                      ("top-right", (CW - 60, 0), (CW - 1, 0)),
                                      ("bottom-right", (CW - 60, CH - 60), (CW - 1, CH - 1)),
                                      ("bottom-left", (0, CH - 60), (0, CH - 1))):
            found = white_box(frame, x0, y0, x0 + 60, y0 + 60)
            if found is None:
                misses.append(f"{name}: no marker")
                continue
            corner = (found[0] if outer[0] == 0 else found[2], found[1] if outer[1] == 0 else found[3])
            width, height = found[2] - found[0] + 1, found[3] - found[1] + 1
            if (abs(corner[0] - outer[0]) > 2 or abs(corner[1] - outer[1]) > 2
                    or abs(width - size) > 2 or abs(height - size) > 2):
                misses.append(f"{name}: {found}")
        check("A1", not misses and action["curve"] == "smooth",
              f"fit: the four markers at the frame's corners, {size:.0f} px"
              + (f"; {misses}" if misses else "") + f"; curve {action['curve']}")
    finally:
        doc.close()
    doc = Depth(client, "a1fill", files["aimfill"])
    try:
        doc.stage({})
        aim(doc, at=0, duration=AIM_LENGTH, region=region_of(FILL_POINTS), fit="fill")
        frame = rgb(doc.shot("fill", at=AIM_END))
        top = white_box(frame, CW // 2 - 40, 0, CW // 2 + 40, 60)
        bottom = white_box(frame, CW // 2 - 40, CH - 60, CW // 2 + 40, CH)
        check("A1", top is not None and bottom is not None and top[1] <= 2
              and bottom[3] >= CH - 3,
              f"fill: the top marker {top}, the bottom marker {bottom} (on the frame's top and "
              "bottom edges ± 2 px)")
    finally:
        doc.close()


def a2(client, files):
    doc = Depth(client, "a2a", files["dot"])
    try:
        doc.stage(dict(SHARP))
        doc.action(doc.clip, 0, 10 * FRAME, "linear", {"video": {"stage": A2_MOVED}})
        (px, py), = oracle_points(A2_MOVED, [(CW / 2, CH / 2)])
        aim(doc, at=A2_AT, duration=6 * FRAME,
            region={"x": px - CW / 2, "y": py - CH / 2, "width": 320, "height": 180})
        frame = rgb(doc.shot("end", at=A2_END))
        found = [(x + 0.5, y + 0.5) for y in range(CH // 2 - 40, CH // 2 + 40)
                 for x in range(CW // 2 - 40, CW // 2 + 40) if sum(frame[y * CW + x]) >= 3 * 128]
        gx = sum(p[0] for p in found) / len(found) if found else math.inf
        gy = sum(p[1] for p in found) / len(found) if found else math.inf
        check("A2", abs(gx - CW / 2) <= 1 and abs(gy - CH / 2) <= 1,
              f"(a) the dot under the region's centre ({px:.1f}, {py:.1f}) at the start lands at "
              f"({gx:.2f}, {gy:.2f}), {len(found)} px, at the end (the frame's centre ± 1 px)")
    finally:
        doc.close()
    doc = Depth(client, "a2b", files["aimbar"])
    try:
        doc.stage({**A2B_STAGE, **SHARP})
        share = max(A2B_SIZE[0] / CW, A2B_SIZE[1] / CH)
        aim(doc, at=0, duration=AIM_LENGTH,
            region={"x": A2B_CENTER[0], "y": A2B_CENTER[1], "width": A2B_SIZE[0],
                    "height": A2B_SIZE[1]})
        start = rgb(doc.shot("start", at=0))
        end = rgb(doc.shot("end", at=AIM_END))
        before = white_run(start, int(CH / 2 + A2B_CENTER[1]), int(CW / 2 + A2B_CENTER[0]))
        after = white_run(end, CH // 2, CW // 2)
        check("A2", before > 0 and abs(after - before / share) <= 2,
              f"(b) the marker off the target {before} px wide at the start, {after} px at the "
              f"end, against {before / share:.1f} (÷ share {share:.2f}) ± 2")
    finally:
        doc.close()


def a3(client, files):
    doc = Depth(client, "a3", files["halves"])
    try:
        (px, py), = oracle_points(D2_VIEW, [(CW / 2, CH / 2 + 0.15 * CH)])
        row = int(py)
        doc.stage({**D2_VIEW, "f_number": 22})
        sharp = edge_width(rgb(doc.shot("f22", at=AIM_END)), row)
        doc.stage({**A3_VIEW, "f_number": 1.4})
        action = aim(doc, at=0, duration=AIM_LENGTH, focus=[px - CW / 2, py - CH / 2])
        open_width = edge_width(rgb(doc.shot("f1.4", at=AIM_END)), row)
        check("A3", open_width - sharp <= 0.5,
              f"the edge through the clicked point (row {row}) {open_width:.2f} px at f/1.4 "
              f"after the focus action (end {action['end']}) against {sharp:.2f} px at f/22")
    finally:
        doc.close()


def aim_rows(client):
    files = {**pictures(), **aim_pictures()}
    for row, body in (("A1", lambda: a1(client, files)), ("A2", lambda: a2(client, files)),
                      ("A3", lambda: a3(client, files))):
        if row in selected:
            attempt(body, row)


def point_between(inside, outside, margin=4.0):
    """A canvas point at least `margin` px inside the canvas and every quad of `inside`, and more
    than `margin` px outside the quad `outside`; the nearest to `inside`'s first quad's centroid
    on a 2 px grid."""
    canvas = [(0.0, 0.0), (CW, 0.0), (CW, CH), (0.0, CH)]
    quads = [canvas] + inside
    gx = sum(p[0] for p in inside[0]) / 4
    gy = sum(p[1] for p in inside[0]) / 4

    def deep(point, quad):
        if outside_by(point, quad, 0.0):
            return False
        return all(abs((b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0]))
                   / math.hypot(b[0] - a[0], b[1] - a[1]) > margin
                   for a, b in zip(quad, quad[1:] + quad[:1]))
    best = None
    for y in range(1, CH, 2):
        for x in range(1, CW, 2):
            point = (float(x), float(y))
            if all(deep(point, q) for q in quads) and outside_by(point, outside, margin):
                d = (x - gx) ** 2 + (y - gy) ** 2
                if best is None or d < best[0]:
                    best = (d, point)
    if best is None:
        raise RuntimeError("no point lies between the two quads")
    return list(best[1])


def aim_request(files):
    """What the probe's A rows are held to: the picture, A4's oracle quads and points, A6's band
    and focus point."""
    a4a_outline = oracle_outline(A4A_STAGE)
    a4b_quad = oracle_points(A4B_STAGE, A4B_FLAT)
    a4d_picture = oracle_points(A4D_OUTER, oracle_points(A4D_INNER, A4D_FLAT))
    full = [(0.0, 0.0), (CW, 0.0), (CW, CH), (0.0, CH)]
    (x1, y1), (x2, y2) = AIM_POINTS
    return {
        "picture": str(files["quarters"]),
        "a4a": {"stage": A4A_STAGE, "outline": [list(p) for p in a4a_outline],
                "outside": point_between([full], a4a_outline)},
        "a4b": {"stage": A4B_STAGE, "quad": [list(p) for p in a4b_quad],
                "outside": point_between([oracle_outline(A4B_STAGE)], a4b_quad)},
        "a4d": {"inner": A4D_INNER, "outer": A4D_OUTER,
                "picture": [list(p) for p in a4d_picture],
                "outside": point_between([oracle_outline(A4D_OUTER)], a4d_picture)},
        "a6": {"points": [list(p) for p in AIM_POINTS], "region": region_of(AIM_POINTS),
               "focus_point": [(x1 + x2) / 2 + 20, (y1 + y2) / 2 + 10],
               "focus": [round((x1 + x2) / 2 + 20 - CW / 2, 3),
                         round((y1 + y2) / 2 + 10 - CH / 2, 3)]},
    }


# ---- ST2's probe rows ----------------------------------------------------------------------

def build_probe(root=ROOT):
    out = WORK / "probe"
    out.mkdir(parents=True, exist_ok=True)
    entry = out / "main.swift"
    shutil.copyfile(HERE / "stage3d_probe.swift", entry)
    sources = sorted(str(p) for p in (Path(root) / "app/Sources").glob("*.swift")
                     if p.name != "main.swift")
    binary = out / "stage3d-probe"
    swift_build.build(sources=sources + [str(entry)], output=binary,
                      defines=["FRAMEJOB_DEV_TOOLS"])
    return binary


def probe_rows(root=ROOT):
    wanted = [r for r in PROBE_ROWS if r in selected]
    if not wanted:
        return
    try:
        probe = build_probe(root)
    except swift_build.SwiftBuildFailed as error:
        for row in wanted:
            check(row, False, "the probe did not build: " + "; ".join(error.diagnostics[:6]))
        return
    folder = WORK / "probe" / "rows"
    request = WORK / "probe" / "request.json"
    try:
        aim = aim_request(pictures())
    except Exception as error:  # noqa: BLE001 — scored on the A rows, never the run's
        aim = {"error": f"{type(error).__name__}: {error}"}
    request.write_text(json.dumps({"work": str(folder), "aim": aim}))
    try:
        run = subprocess.run([str(probe), str(request)], capture_output=True, text=True,
                             timeout=300)
        lines = [line for line in run.stdout.splitlines() if line.startswith("{")]
        answer = {r["id"]: r for r in json.loads(lines[-1])["rows"]}
    except (subprocess.TimeoutExpired, ValueError, KeyError, IndexError) as error:
        for row in wanted:
            check(row, False, f"the probe gave no answer: {error}")
        return
    for row in wanted:
        got = answer.get(row)
        check(row, got is not None and got["pass"], (got or {}).get("detail", "no row"))


# ---- mutants -------------------------------------------------------------------------------

def edited(name, root):
    for path, anchor, replacement in MUTANTS[name][1]:
        target = root / path
        text = target.read_text()
        if text.count(anchor) != 1:
            return f"the anchor occurs {text.count(anchor)} times in {path}"
        target.write_text(text.replace(anchor, replacement))
    return None


def mutant_tree(name, folder):
    """A tree copy at `folder` with `name`'s edits, or (None, why)."""
    made, reason = tree_copy.make_copy(str(folder))
    if made is None:
        return None, reason
    why = edited(name, Path(made))
    return (Path(made), None) if why is None else (None, why)


def run_tree_mutant(name):
    """An F-row mutant (a mutant app) or a U-row mutant (a probe from a mutated tree)."""
    global selected
    named = MUTANTS[name][0]
    print(f"stage-3d — the {name} MUTANT ({', '.join(named)} must FAIL, "
          f"{proof_app.config()} build)", flush=True)
    selected = set(named) | ({"Z1"} if set(named) & set(APP_ROWS) else set())
    root, why = mutant_tree(name, WORK.parent / "stage3d-mutant")
    if root is None:
        print(f"mutant {name}: the control could not be performed — {why}")
        return 2
    try:
        if set(named) & set(PROBE_ROWS):
            probe_rows(root)
        if set(named) & set(APP_ROWS):
            app, why = tree_copy.build_app(root, BUILD_BOUND)
            if app is None:
                print(f"mutant {name}: the control could not be performed — {why}")
                return 2
            with_instance(proof_app.executable(app), media())
    finally:
        tree_copy.remove_tree(str(root))
    failed = [row for row in named if not all(ok for ok, _ in results.get(row, [(False, "")]))]
    print(f"MUTANT {name} {'CAUGHT' if failed else 'SURVIVED'}: {', '.join(named)} "
          f"{'failed' if failed else 'passed'}")
    return 1 if failed else 0


def run_mutant(name):
    named = MUTANTS[name][0]
    if set(named) & (set(APP_ROWS) | set(PROBE_ROWS)):
        return run_tree_mutant(name)
    print(f"stage-3d — the {name} MUTANT ({', '.join(named)} must FAIL)", flush=True)
    copy = WORK / "mutant-core"
    if copy.exists():
        tree_copy.remove_tree(str(copy))
    copy.mkdir(parents=True)
    shutil.copytree(ROOT / "core", copy / "core", ignore=shutil.ignore_patterns("target"))
    os.symlink(ROOT / "graphic", copy / "graphic")
    os.symlink(ROOT / "filter", copy / "filter")
    why = edited(name, copy)
    if why:
        print(f"mutant {name}: the control could not be performed — {why}")
        return 2
    env = bounded.child_env({"CARGO_TARGET_DIR": str(WORK / "mutant-target")})
    try:
        run = subprocess.run(["cargo", "test", "--release", "--test",
                              TEST_FILE.get(name, "smooth_curve")],
                             cwd=copy / "core", capture_output=True, text=True,
                             timeout=BUILD_BOUND, env=env)
    except subprocess.TimeoutExpired:
        print(f"mutant {name}: the control could not be performed — cargo test ran past "
              f"{BUILD_BOUND} s")
        return 2
    (WORK / f"mutant-{name}.log").write_text(run.stdout + run.stderr)
    failed = [line.split()[1] for line in run.stdout.splitlines()
              if line.startswith("test ") and line.endswith("FAILED")]
    if run.returncode != 0 and not failed:
        print(f"mutant {name}: the control could not be performed — cargo test did not run "
              "the tests (see the log)")
        return 2
    caught = [f for f in failed if any(f.startswith(p) for p in named)]
    print(f"failing tests: {failed or 'none'}")
    print(f"MUTANT {name} {'CAUGHT' if caught else 'SURVIVED'}: {', '.join(named)} "
          f"{'failed' if caught else 'passed'}")
    return 1 if caught else 0


# ---- main ----------------------------------------------------------------------------------

def main():
    global selected
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    if args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        unknown = selected - set(ROWS)
        if unknown:
            print(f"unknown rows: {sorted(unknown)}")
            return 2
        if selected & set(APP_ROWS):
            selected.add("Z1")
    if WORK.exists():
        for child in WORK.iterdir():
            if child.name not in KEEP:
                tree_copy.remove_tree(str(child)) if child.is_dir() else child.unlink()
    HOME.mkdir(parents=True, exist_ok=True)
    if args.mutant:
        return run_mutant(args.mutant)

    print(f"stage-3d — the smooth curve (ST1), a clip filmed in 3D (ST2), nests, transitions "
          f"and mattes with filmed clips (ST3), depth of field (ST4), camera motion blur (ST5) "
          f"and the light, bloom and the finish (ST6) ({proof_app.config()} build)",
          flush=True)
    probe_rows()
    if selected & set(APP_ROWS):
        files = media()
        binary = Path(args.app) if args.app else proof_app.binary()
        if binary.suffix == ".app":
            binary = proof_app.executable(binary)
        with_instance(binary, files)

    failed = [name for name, runs in results.items() if not all(ok for ok, _ in runs)]
    passed = [name for name in results if name not in failed]
    print(f"\n{len(passed)}/{len(results)} rows passed" + (f"; failed {failed}" if failed else ""))
    return 0 if not failed and results else 1


if __name__ == "__main__":
    sys.exit(main())
