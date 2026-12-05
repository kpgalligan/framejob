# Road map "stage-3d" — 3D on a clip

**Opened 2026-12-04**, when the owner saw the look spike (ST0's record below) and answered: 3D
on a clip, depth of field's method, the f-number and bloom as parameters, the camera and light
recommendations accepted, and the road map built straight through. The worktree is
`/Users/kevingalligan/devel/framejob-stage3d`, branch `stage-3d` (renamed from
`stage-3d-spike`), cut from main at `ed3be87b`. Decisions are
`designs/spec/11-decisions/stage-3d.md` (ST-1…ST-15, recorded at ST0 before any product code),
each with its row in `11-decisions/README.md`. This file holds the plan and, as phases land,
each phase's record. Line counts and line numbers are `wc -l` and `grep -n` at `ed3be87b`; a
phase re-reads them at its start, because other sessions land on main between phases. Closed
2026-12-05 (ST8); condensed in `designs/adr/stage-3d.md`.

## Goal

A person films any picture clip in 3D, in the manner of Alasdair Monk's launch video for Rex:
the clip on a card of glass, a camera that tilts, turns, rolls, frames and changes lens around
it, focus that falls off across the card and pulls from one point to another, a light whose
sheen slides across the glass, and bloom on the brightest parts. Several tracks are filmed as one
card by nesting them. The camera's keys are ordinary actions, and a new `smooth` curve makes a
move of many keys one continuous motion. At its default a 3D clip looks exactly like the flat
picture, so turning 3D on changes nothing until the camera moves. Every control is reachable
over MCP, and the preview, `render_frame` and every export draw the same frame.

## The owner's decisions (2026-12-04)

- The look spike looked "pretty good".
- Depth of field's method, the lens opening (an f-number) and bloom are PARAMETERS, not one fixed
  choice.
- **3D on a clip:** any picture clip, a nest clip included, gets 3D settings among its video
  props, animated by its own actions; several tracks are filmed together by nesting them first;
  no new track kind (ST-1).
- **Build straight through:** this road map, then every phase back to back, each gated,
  committed and fast-forwarded into main, with no stops; no push (ST-1).
- Accepted recommendations. **Camera:** aimed at the picture, not placed in space — a target (a
  point on the picture), an angle (tilt, turn, roll), a framing (how much of the picture fills
  the frame) and a lens (focal length); the distance derived, so a lens change keeps the
  subject's size; flat by default (head-on at full framing looks exactly like the 2D picture,
  and head-on is sharp at any f-number); target and framing set by drawing a region on the
  canvas, as Zoom to Region; angle and lens as sliders; focus follows the target by default,
  with an optional focus point, and a rack focus is an action; the lens opening an f-number; the
  card a fixed physical size so f-numbers look alike at any resolution; accumulated depth of
  field carrying camera motion blur, tied to the existing motion blur setting; transparent
  around the card, so tracks behind show. **Light:** fixed to the stage, not the camera (the
  sheen slides as the camera orbits); few controls — direction (around, height), softness,
  strength, colour, plus screen brightness (emission, which drives bloom); the sheen
  angle-dependent, so head-on shows none. **The gap:** action curves ease per action, so a
  multi-key move stops or jerks at each key; add a `smooth` curve through the keys using the
  neighbouring actions, with its §11 entry before code (ST-9).

## The design

Each answer names the decision that binds it. "The card", "a level" and "the surface" are used
as ST-3 and ST-7 define them.

### 1. What the card is, and what the 2D keys do (ST-3, ST-4)

**The card is the clip's layer as it is drawn flat, on a transparent surface the size of the
canvas the clip is placed in.** For a clip on the timeline that is the project's canvas; for a
clip inside a flat nest it is the nest's canvas, placed where the nest places it; for a nest
clip filmed in 3D it is the nest clip's own container, holding every layer of the nest (ST-14).
The camera films that card. At the neutral camera the card fills the frame exactly, so the
filmed picture is the flat picture; and because the recipe publishes no level while the stage is
neutral, the frame is byte-identical to the clip with 3D off (ST-4).

**The 2D keys keep their meaning, on the card.** `x`, `y`, `scale`, `rotation`, crop, corner
radius, the motion presets, zoom actions, Follow Subject's reframing, a shadow, a reflection, a
spotlight, hidden regions, the cutout, the drawn cursor and the clip's own 2D motion blur all
draw as they do flat, inside the surface. A picture-in-picture clip filmed in 3D is a small
picture on a canvas-sized card; aiming at it (ST-15) puts the target on it. Opacity, blend mode,
Hide While Silent, a transition and a matte's cut apply once, to the filmed picture (ST-7, ST-14).

The alternative — the clip's own pixels, its cropped and graded source before placement — was
weighed and refused. A nest clip has no picture of its own (`core/src/recipe.rs:16-22`: "A nest
clip never draws itself … no intermediate render target is needed"); no graded, unplaced picture
exists to sample (`app/Resources/Shaders/Compositor.metal:1713`, `layerColorPremultiplied`,
grades inside the placement fragment); shadow, reflection and every placement-dependent effect
would have to be dropped; and the flat default would hold only approximately. Its one advantage,
a macro reading the source's own resolution, is answered by drawing the surface at twice the
destination's size when the framing is below 0.75 (ST-10).

### 2. The model (ST-5, ST-6)

`video.stage`, written only when set and then with every key; absent is 3D off. Its presence and
`dof` are the base's at every time, as `cutout`'s presence is; every number animates. The table
is ST-5's; in short:

```json
"stage": {
  "target": {"x": 0, "y": 0}, "framing": 1, "tilt": 0, "turn": 0, "roll": 0, "lens": 50,
  "focus": null, "f_number": 2.8, "dof": "accumulated",
  "light": {"around": 45, "height": 35, "softness": 0.3, "strength": 1, "color": [1, 1, 1, 1]},
  "brightness": 1, "bloom": {"strength": 0, "threshold": 1}, "exposure": 0, "shoulder": 0
}
```

- **Target and focus** are fractions of the card from its centre (y down), so a canvas size
  change keeps the aim; **framing** is the fraction of the card's width the frame spans at the
  target (1 the whole card, 0.25 a four-times close-up, 1.5 the card at two thirds of the frame
  with the tracks behind around it).
- **Angles** are plain degrees, interpolated key to key with no wrapping (ST-2). Tilt and turn
  are held to ±85° so the camera stays in front of the card.
- **Focus** `null` follows the target; an action from `null` to a point reads the `null` as that
  end's target, so a rack focus is continuous (the `align_identity_curves` precedent, GR-12).
- **The card** is 320 mm across the container canvas's width; the sensor 36 mm across the
  frame's width; the distance `framing × 320 mm × lens ÷ 36 mm` (ST-2, ST-6).
- **Format.** The group grows over three bumps, each landing with the drawing that reads its
  keys: 45p (camera keys, ST2), 46p (`focus`, `f_number`, `dof`, ST4), 47p (the look, ST6). 44p
  is `smooth` (ST1). All serde defaults, no migration (`core/CLAUDE.md`, format changes).
  `RC_FORMAT_VERSION` is 43 at `ed3be87b`; the integrator renumbers if main has moved.

### 3. Where the camera maths lives, and the recipe (ST-7)

The core computes every camera: `core/src/stage_camera.rs`, pure functions from the evaluated
`Stage` and the container's size to the eye, the basis, the focus distance and the aperture in
card millimetres, and the inverse (a canvas point to the card's plane point) that ST7's op and
the outline use. `core/src/recipe_stage.rs` answers a frame's levels. The recipe carries:

- on each layer, `stage`: `null`, or the ids of the levels it is drawn into, outermost first
  (the 31st layer key, written by `RecipeLayer` alone, as every key is);
- at the top, `stages`: the levels by id, each `{id, clip, level, size, frame, opacity, blend,
  transition, matte, card, focal, cameras, outline}`, with `aperture` and `dof` from ST4 and the
  look's keys from ST6. `focal` is in frame widths and every length in card millimetres, so one
  recipe serves the preview at any Preview Quality, `render_frame` and export. `cameras` holds
  one camera, or sixteen sub-frame cameras when ST5's blur applies. `outline` is the card's four
  corners in canvas pixels, the canvas's box and hit-test from ST7.

A layer inside a level carries its placement relative to the level's container (the fold stops
at the level); the level carries its own placement in the destination (`frame`) and its own
opacity, blend, transition and matte cut. A frame with no level has no `stages` key, so every
recipe without 3D is the text it was.

### 4. The render pass (ST-8, ST-10, ST-11, ST-12, ST-13)

- **Where.** `encodeLayers` (`app/Sources/Compositor+Dissolve.swift:60`) already draws a run of
  layers that are one routed dissolve's half alone into a target and mixes it. A level is the
  same shape: the run of layers sharing a level id at that depth is drawn through `drawLayer`
  (`:180`) onto the level's surface, filmed, and composited onto the pass in one draw. A level
  inside a level recurses, and a dissolve and a stage at one depth nest dissolve-outside (ST-8).
- **Intermediates.** The surface: `rgba16Float`, cleared transparent, mipmapped, the
  destination's size or twice it (ST-10), from a pool of its own with `.shaderWrite` (MPS and
  the bloom chain need it; `MattePool`'s targets have neither mips nor that usage,
  `Compositor+Matte.swift:174-179`). The accumulation target `rgba32Float`; the gathered method's
  pinhole, circle-of-confusion and tile targets; the bloom chain's half-size levels; the filmed
  result, destination-sized `rgba16Float`. No depth attachment: one card is one plane, so depth
  is analytic per pixel.
- **Light and transfer.** The surface holds what the canvas holds, ENCODED by default
  (`Compositor.metal:1612-1625`, GR-3) and clamped to [0, 1] (`:2119`, PR-1). The pass decodes to
  scene light (none for a linear canvas, HD-16), divides by reference white (1 in SDR, about
  0.265 scene light in HLG), multiplies by screen brightness, and works unclamped in its own
  targets: depth of field, the light, bloom, exposure, the shoulder. It then re-encodes, clamps
  and premultiplies, and bloom's spill outside the card is added over what is behind (ST-13).
  So the look reads alike in SDR and HLG, and an HLG project keeps its highlights.
- **Transparency.** Everything is premultiplied: the surface, each lens sample or tap, the
  average. A defocused card edge's coverage falls off over the tracks behind with no fringe,
  through both methods (ST-11).
- **Depth of field.** Accumulated by default (exact, carries camera motion blur), gathered as the
  faster choice (ST-11). Samples and taps follow one rule for all drawers: 256 at canvas size,
  64 at Preview Quality Half, 32 at Quarter (ST-10).
- **Motion blur.** The clip's `motion_blur` shutter spreads the accumulated method's lens samples
  over sixteen sub-frame cameras; the gathered method draws the instant (ST-12).
- **Shaders.** The pass's fragments live in `app/Resources/Shaders/Compositor.metal`, beside
  motion blur's composite, and use its `static inline` helpers (the transfer pair `blendDecode` /
  `blendEncode`, `blendPremultiplied`) directly: `MetalRenderer.init?` guards on every pipeline,
  and the proofs' probe builders make `default.metallib` from `Compositor.metal` alone, so a
  second shader file would leave each probe without a renderer (§11 ST-8 as amended at ST2). No
  header move and no copies.

### 5. Interactions (ST-14)

| With | What happens |
|---|---|
| Cross dissolve, zoom transition | Routed, as with a nest clip: the filmed picture is the half; decided per instant, so a neutral stage keeps the unrouted pair (ST3) |
| Push, slide, wipe, fade | Played on the filmed picture: a push or slide's offset and a wipe's edge in the film, the edge in the container's own box; a fade at the composite (ST-8 as amended at ST3) |
| A matte track the clip is on | Drawn flat, its stage ignored (MT-4's shadow and reflection precedent) |
| A matte cutting the clip's track | Cuts the filmed picture |
| Mattes inside a filmed nest | Cut inside the card: the group drawn over the card's canvas, its members placed on the card (`mattes[].stage`) |
| A 3D clip inside a filmed nest | A level inside the level, filmed onto the outer card |
| A 3D clip inside a flat nest | Its container is the nest's canvas, placed and clipped where the nest is |
| Cutout, shadow, reflection, spotlight, hidden regions, cursor | Inside the card (ST-3) |
| Blend mode, opacity, Hide While Silent | At the composite; inner layers blend with the card only (isolation); a nest clip's blend stays refused, so a nest level's is `normal` |
| Behind Subject | Refused with `stage` on one clip, both ways; a subject cuts a behind layer only on the same card (equal `stage`), so a filmed cut-out layer is no subject for a flat one (amends CO-50) |
| Adjustment clip | Refused; one inside a filmed nest grades the card below it |
| Text, shape, image, still, media, graphic clips | Take it |
| Audio-only clip | No picture to film |
| Zoom to Region | Disabled on a clip filmed off neutral at the playhead (ST7), with a hint naming Aim 3D Camera |
| Show Ungraded | The grade goes; the stage's look stays (it is filming, not a grade) |

### 6. The smooth curve (ST-9)

`smooth` is a fifth action curve. For each number an action moves, the value is a cubic
Hermite from the action's start value to its end value. Its neighbours are the actions on the
same clip that END exactly where it starts and START exactly where it ends; a gap means the value
held still there. The tangent at a key shared with a smooth neighbour is the PCHIP
(Fritsch–Butland) derivative of the two slopes, measured in ticks, so keys of different spacing
join correctly and a peak, trough or hold gets 0. At a key shared with a non-smooth neighbour
the tangent is that neighbour's own velocity there (linear its slope; ease_in at its end and
ease_out at its start twice its slope; otherwise 0). At a key with no neighbour it is 0: a chain
starts and ends at rest, and a lone smooth action is exactly ease_in_out. Every tangent is then
limited (0 against the segment's sign, at most three times its slope), so no segment passes a
key.

It is generic: it applies to every number in `video`, `audio`, `text` and a graphic clip's
props, not to the camera alone. Booleans, strings, enums and `null`s switch at the end as under
every curve; colours, curve blends and the hue centre blend by the Hermite of the progress
itself — linear between two neighbours, at rest at an end with none (ST-9 as amended at ST1).
Transitions (`set_transition_style`, the one op that takes a transition's curve) and Speed
actions refuse it (a transition has no neighbours; `speed_map.rs` solves its rate in closed
form). A split ends a chain at the cut. In the UI it is "Smooth" in the action lane's Curve
popup; `set_action`, `add_zoom_action` and `switch_layout` accept it (`add_action` takes no
curve: a new action is linear until `set_action`); `add_camera_action` defaults to it (ST7).

Every reader of an action's curve was found (`grep -rn "ease(\|Curve::" core/src`):
`actions.rs` (the evaluator), `actions_graphic.rs:58`, `audio_automation.rs:99` (already samples
every curve that is not linear, so it follows), `edit_split.rs:251`, `reframe_compose.rs:293`
(treats every non-linear curve as re-eased), `reframe_path.rs` (its own keys, never smooth),
`transition.rs:155-216` and `speed_map.rs:69` (both read it through `ease()`'s smoothstep arm
for a hand-written file, and both doors refuse it).

### 7. The UI, the MCP mirror and the documents (ST-15)

- **Inspector.** "3D Camera" and "3D Look" on the Picture tab after Transform, each its own file
  (`VideoPane.swift` is 423 and may not grow), registered in `ClipPane.makeSections()`
  (`ClipPane.swift:209-233`), shown when every selected clip can take 3D. 3D Camera: Film in 3D
  (the group's presence), Target X, Target Y, Framing, Tilt, Turn, Roll, Lens; ST4 adds Focus
  (Follows target / a point, with its X and Y), f-number and Depth of field (Accumulated,
  Gathered); ST5 a note when Gathered draws no camera blur; ST7 Aim on Canvas. 3D Look (ST6):
  Light Around, Height, Softness, Strength, Colour; Screen brightness; Bloom, Threshold;
  Exposure; Shoulder. Writes follow the inspector's one rule (`InspectorBinding+Writes.swift`'s
  `split`): the selected action's end, else the base, so a camera move is made by selecting an
  action and setting its end, as every key is.
- **Canvas (ST7).** Clip ▸ Aim 3D Camera, and the section's Aim on Canvas, enter a canvas mode
  modelled on Zoom to Region (`EditorViewController+ZoomRegion.swift`): a drag aims the camera
  at the region, ⇧ fills, an ⌥-click puts the focus on the clicked point, Esc cancels; each
  adds an action at the playhead with curve `smooth`. Drawing on an already filmed view aims at
  the card point under the region's centre, through the camera at the playhead (the core's
  inverse). While a clip is filmed off neutral at the playhead its canvas box is the level's
  `outline`, hit-tested inside the quadrilateral.
- **Menus.** Clip ▸ Film in 3D (a toggle with a check mark, ST2) and Clip ▸ Aim 3D Camera (ST7),
  neither with a key equivalent (bare Z is Zoom to Region), each with a validator chained by one
  line in the frozen `EditorViewController.validateUserInterfaceItem`.
- **MCP.** `set_video`'s `stage` patch, one clause in `AgentCatalog+VideoPatch.swift`'s
  `videoPatchDescription` (ST2, extended in ST4 and ST6), mirrors the sections and Film in 3D.
  `add_camera_action` (ST7) is an op, so its tool prints the core's arguments
  (`AgentCatalog.opTool`) and it is the 126th product tool: `PRODUCT_TOOLS` in
  `tools/proof/op_argument_proof.py:168`, root `CLAUDE.md`'s "one hundred and twenty-five",
  `docs/site`'s `mcp/overview.mdx`, `mcp/tools.mdx` and `features.json` move with it.
  `set_action`'s curve description names `smooth` and its rule in a sentence (ST1). No new
  app-state tool; no `ModelKeys` row.
- **Documents.** A new site page `docs/site/src/content/docs/canvas/film-in-3d.mdx` (ST2, grown
  by ST3–ST7) with its `features.json` rows and a `README.md` highlight;
  `motion/edit-an-action.mdx` and `motion/what-can-animate.mdx` (ST1); `motion/motion-blur.mdx`
  (ST5); `motion/zoom-to-region.mdx` (ST7); `mcp/tools-set-video.mdx`, `mcp/tools-animation.mdx`;
  `reference/clip-menu.mdx` and `reference/menus.mdx` for each menu item (`docs_site_proof.py`
  D4, D5). Spec §5.2a, §5.4, §6c, §6d, §6e, §7.3, §7.5b, §4.2, §4.3b and §9 for what they
  mirror; `core/CLAUDE.md` and `app/CLAUDE.md` map entries for every new module and file.
- **Manual checks.** New `S3D-` rows in `docs/manual-checks.md`, each added by the phase that
  creates it: S3D-1 the flat default unchanged by eye (ST2); S3D-2 a smooth multi-key move reads
  as one motion (ST1); S3D-3 a camera move over a real recording reads as filmed, with the
  tracks behind showing (ST2); S3D-4 depth of field reads as a lens, both methods, no halo at
  the card's edge (ST4); S3D-5 camera motion blur reads as motion (ST5); S3D-6 the sheen slides
  as the camera orbits and is absent head-on; bloom off, subtle and strong (ST6); S3D-7 an HLG
  project's filmed card on an XDR display (ST6); S3D-8 a 3D clip plays smoothly at Half on a 4K
  project (ST4); S3D-9 the aim lands where drawn and the focus where clicked (ST7); S3D-10 a nest
  filmed in 3D reads as one card, and a dissolve and a push into and out of a filmed clip read
  cleanly (ST3).
- **Screens.** `designs/screens/05l-clip-3d-camera.md` (ST2, its expect rows grown by ST4),
  `05m-clip-3d-look.md` (ST6), `04d-editor-3d-aim.md` (ST7, the aim mode's hint and the
  outline).

## How it fits the tree

### Blockers found in the code, and the answer to each

1. **A nest clip never draws itself** (`core/src/recipe.rs:16-22`; `core/src/nest.rs:382-393`,
   "A nest clip's own PER-PIXEL properties reach no layer at all"), so "3D on a nest clip"
   cannot be a prop the compositor reads off one layer. Answer: the level (ST-7), a new grouping
   like the routed dissolve's, built in ST3.
2. **No graded, unplaced picture exists as a texture**: grading runs in the same fragment as
   placement (`Compositor.metal:1713`). Answer: the card is the layer drawn flat (ST-3), which
   the existing `drawLayer` already produces into any target.
3. **The working values are clamped to [0, 1]** at the sample (`Compositor.metal:1004`) and at
   every layer's output (`:2119`), so there is no headroom for brightness or bloom on the canvas.
   Answer: the pass works unclamped in its own targets and clamps on the way out (ST-8).
4. **The canvas blends ENCODED values by default** (`Compositor.metal:1612-1625`), so averaging
   the surface as it is would be wrong for depth of field and bloom. Answer: the pass decodes
   and re-encodes, unless the canvas is linear (ST-8).
5. **`MattePool` targets have no mips and no `.shaderWrite`** (`Compositor+Matte.swift:174-179`).
   Answer: the stage's own pool (ST-8).
6. **No shared Metal header**: `Compositor.metal`'s helpers are file-private. Answer: §4's check,
   then a pure move to a header or pinned copies.
7. **`Curve` is one enum for actions and transitions** (`core/src/model.rs:394-400`, `:416`), and
   **the speed map integrates each curve in closed form** (`core/src/speed_map.rs:69`). Answer:
   transitions and Speed actions refuse `smooth`, and `ease()` reads it as smoothstep (ST-9).
8. **A nest clip refuses `motion_blur`** (`core/src/motion_blur.rs:41-56`). Answer: lifted for a
   nest clip filmed in 3D, for its camera (ST-12, amends CU-111), in ST5.
9. **`routed()` counts only nest clips** (`core/src/recipe_dissolve.rs:65`), and an unrouted
   dissolve's weight correction (`partnerBox`) cannot serve a filmed partner. Answer: a clip
   filmed in 3D counts as a nest clip there (ST-14), in ST3.
10. **The canvas's box, handles and hit-test come from the flat placement**
    (`ProjectSnapshot.canvasRect`; `PreviewCanvasView.swift`, 1,084 lines, frozen), and **Zoom to
    Region maps the drag through the flat placement** (`CanvasSessions.swift:796`, `region(in:)`
    through `CanvasLayerBox.sourcePoint`). On a tilted card both are wrong. Answer: the level's
    `outline` and Zoom to Region disabled on a filmed clip (ST-15), in ST7; between ST2 and ST7
    the box is the flat one, recorded as owed.
11. **A cut-out layer is a subject for Text Behind Subject** (CO-50), which a filmed picture
    cannot serve flat. Answer: refused or excluded (ST-14), in ST3.

### Files at or near the cap, and who pays

Each cut is a pure move, landed and gated alone, diffed line-identical against its base, before
the paying phase edits the file. "Named" is a seam `designs/adr/app-file-history.md` or
`core-file-history.md` already names; the paying phase records each cut there.

| File | Lines | Cut | Paid by |
|---|---|---|---|
| `core/src/actions.rs` | 590 | T1, named: `color_json`, `wheels_json`, `video_json` → `actions_json.rs`, re-exported `pub(crate)` so every `crate::actions::` path holds | ST1 |
| `core/src/format_history.rs` | 403, over its 400 | T2, named (creator-jobs' table): versions 2–24 → `format_history_early.rs` | ST1, the first bump |
| `app/Sources/ProjectSnapshot.swift` | 1,001, over | T3, named: `// MARK: - Canvas` (392–442) → `CanvasSnapshot.swift`, before `Curve` (338–352) takes its case | ST1 |
| `core/src/speed_map.rs` | 414, over its 400 | none: ST1's edit is line-neutral (`Curve::EaseInOut \| Curve::Smooth` on the existing arm; GR5a's precedent on an over-cap file) | — |
| `core/src/recipe.rs` | 567 | T4: `layer_source` with its doc (452 to the line before `LayerRoles`' doc) → `recipe_source.rs`, an `impl Project` block, `pub(crate)` | ST2, before the level's wiring |
| `app/Sources/FrameRecipe.swift` | 393 of 400 | T5, named: `RecipeSourceRef` (its doc through its closing brace, from :46) → `FrameRecipe+Source.swift` | ST2 |
| `app/Sources/MetalRenderer.swift` | 396 of 400 | none if ST2's `StagePipelines` (its own file, the `MotionBlurPipelines` pattern) costs it its one `let` and one init line; past 400, ST2 names and pays a seam first | ST2 |
| `core/src/edit_props.rs` | 582 | none if `check_stage_clip` costs it one line; past ~590, ST2 names and pays a seam first | ST2 |
| `core/src/props_check.rs` · `model_props.rs` · `patch.rs` | 554 · 537 · 504 | wiring only: one line in `check_video`; the field, its doc and default and one `pub use crate::model_stage::*`; the template's `stage` | ST2, ST4, ST6 |
| `app/Sources/EditorViewController+ZoomRegion.swift` | 433, over its 400 | takes nothing: the aim mode is `EditorViewController+StageAim.swift`. If the region view must be shared, ST7 first moves `CanvasRegionView` out whole to `CanvasRegionView.swift` | ST7 |
| `app/Sources/CanvasSessions.swift` | 877, over | reused unchanged; if ST7 must change the region session it first pays the named seam `// MARK: - Region drags` → `CanvasRegionDrag.swift` | ST7 |
| `app/Sources/PreviewCanvasView.swift` · `EditorViewController.swift` | 1,084 · 1,101, frozen | wiring only: the outline's draw and hit-test in a new file; one validator chain line per menu item | ST2, ST7 |
| `app/Sources/AppDelegate+Menus.swift` | 539 | the two Clip items, about six lines | ST2, ST7 |
| `app/Sources/VideoPane.swift` | 423, may not grow | nothing: each section is a file of its own | — |
| `designs/spec/05.2a-…`, `07.3-frame-recipe.md` | 469, 468 | split by subsection when a phase would take one past ~500 (the stage's schema and recipe keys may start new lettered files) | ST2 |

## Phases

In build order, one lane, each gated, committed and fast-forwarded into main before the next
starts (ST-1). Every phase re-reads its line counts first, pays its tolls as their own commits,
records any new decision in `stage-3d.md` before its code, and ends with `make gate` and its
proof's rows against Release. The proof is one script, `tools/proof/stage3d_proof.py` (MCP over
`mcp.py`, `--only` by row, `--mutant` from a top-level table `mutant_anchors.py` reads), grown
by each phase; a row that compares with the phase's base builds the base's app with
`tree_copy.make_base_copy`. Core tests are new files under `core/tests/` per area, with
independent oracles.

| Phase | What a person gets | Format | Depends on |
|---|---|---|---|
| ST0 | Nothing in the app: the spike committed, this road map, ST-1…ST-15 | — | — |
| ST1 | The `smooth` action curve | 44p | ST0 |
| ST2 | A clip filmed in 3D with a sharp camera: the 3D Camera section, Clip ▸ Film in 3D, `set_video {stage}` | 45p | ST1 |
| ST3 | A nest clip filmed as one card; transitions and mattes with 3D clips | — | ST2 |
| ST4 | Depth of field: focus, rack focus, f-number, accumulated or gathered | 46p | ST3 |
| ST5 | Camera motion blur | — | ST4 |
| ST6 | The light, screen brightness, bloom, exposure and shoulder: the 3D Look section | 47p | ST5 |
| ST7 | Clip ▸ Aim 3D Camera on the canvas, the focus pick, the outline, `add_camera_action` | — | ST6 |
| ST8 | Nothing new: the close — the ADR, the issues, the archive | — | ST7 |

### ST0 — the look spike, the road map and the decisions

- **Scope:** this file, `designs/spec/11-decisions/stage-3d.md` with its index rows, and the
  spike (`tools/proof/stage3d_spike/`) committed as it stands, after the spike review's three
  nits are fixed (a comment at `Stage3D.metal:303`, the driver's rounding at
  `stage3d_spike.py:300`, row T's exit at `:367`). `make test`'s tree scans read the spike once
  it is committed: it spells no `MUTANT`, no old name and no `spec_rule.pin`, and it is not in
  `spec_rule.py`'s `SPIKES`, so none should object; the gate says.
- **Files:** `designs/stage-3d.md`, `designs/spec/11-decisions/stage-3d.md`,
  `designs/spec/11-decisions/README.md`, `designs/spec/README.md`, `tools/proof/stage3d_spike/*`.
- **Tolls:** none.
- **Verification:** `python3 tools/proof/spec_index_proof.py`; `make gate`. No proof rows and no
  mutants (no product code).
- **Record:** below.

#### ST0's record — the look spike (2026-12-04)

The spike ran on branch `stage-3d-spike` before this road map existed; its record follows as it
was written, but for the verdict now given and one note on the jitter.

**The question.** The owner asked for a "3D track": not a full 3D scene, but another track
rendered in 3D space with basic camera animation and lighting, in the manner of the launch video
Alasdair Monk made for the app Rex (<https://x.com/almonk/status/2128782424326738428>,
2026-12-04). The owner's worry was the depth of field and the bloom. Before any product design,
the spike asked one thing for the owner's eyes: does a Frame Job picture, put on a card in 3D and
filmed by an animated camera with a key light, depth of field and bloom, look good, and how good
can the depth of field and bloom be made?

**The reference.** The tweet's pictures (kept outside the repo as a look reference only; nothing
of them, and no code or values, enters the tree) show: the stage, one card (the app's UI at
1440 × 900 pt, made as an HTML/CSS clone and captured per frame) with a film camera, a key light
as a Gaussian pool in the shader, a sheen and falloff on the surface, and a focus point keyframed
on a timeline; its settings panel (a lens with focal length, distance, elevation, azimuth and
roll; depth of field with a focus distance, blur, an in-focus band and a 4.5 % maximum blur over
256 golden-angle samples; a film block with exposure, bloom, shoulder knee, vignette and grain at
3840 × 2160, 24 fps); the card's material graph (display pixels, a subpixel mask, a cursor
blink, the light pool, Fresnel, glass, emission); a macro of the subpixel mask; the render passes
(scene with depth in alpha, depth, circle of confusion, a gathered disc of 256 taps, bloom at a
quarter size, the final with exposure, shoulder, vignette, sRGB and grain); and the finished
32 s video, which starts in macro on the prompt with shallow focus, then pulls back and orbits
to the whole window at a steep angle with the focus falling off across it and the cursor
blooming.

**What was rendered, and how.** `tools/proof/stage3d_spike/` (its README has the detail): a
standalone Metal renderer, its shaders written from first principles, in linear light at
`rgba16Float` as `Compositor.swift` works. The subject is
`docs/site/src/assets/screens/07-clip-graphic.window.dark.webp` (the editor at 2×, dark, a
project open, 1800 × 1259) on a card 317.5 × 222.1 mm with 10 pt corners, filmed by a thin-lens
camera on a 36 mm sensor along an 8 s, 24 fps move: 50 mm at f/2.8 from 160 mm, close on the
preview's title with shallow focus, a slow drift, then a pull back and orbit to 35 mm from
520 mm at 47° elevation and −21° azimuth, the focus pulled across the card. The key light is a
Gaussian lobe in the reflected view ray (Schlick Fresnel, F0 0.04) with a pool under it. Depth
of field two ways: **accumulated**, 256 lens samples averaged in `rgba32Float` (exact for one
flat card, the ground truth), and **gathered**, a circle of confusion from a pinhole pass's depth
and 256 golden-angle taps over a dilated tile maximum, the reference's way. Bloom is a soft
threshold, six half-size levels and a tent up chain mixed at a strength; the finish is exposure,
a cos⁴ vignette, a shoulder at knee 0.7, the sRGB encode and hashed grain.

**What it showed** (run `final`, 1920 × 1080, pass frame 120; the 4K move in run `final-4k`).
Every row passed: both builds, every file, D1 (each method's frame byte-identical across two
processes), V1 (mean luma 0.20), V2 (the focus read back from the rendered `coc` texture at
pixel (786, 447): r 0.014 px at the stage's f/2.8, uv within 0.005 of the key, the card's
largest r 21.0, 10.5 and 3.7 px at f/1.4, f/2.8 and f/8), V3 (bloom off and strong differ).
Read as pictures: the card is clear, the focus band sits on the title and falls off toward the
timeline in front and the transport bar behind, the three apertures are plainly different, and
bloom off, subtle (0.12) and strong (0.4, threshold 0.5) step from none to a visible glow round
the white title.

**Accumulated against gathered.** Over the linear depth-of-field results at frame 120: mean
|difference| 0.00036, max 0.12, along sharp edges (text, lines and the card's outline), where the
accumulated method's jittered samples antialias and the single pinhole pass does not. At normal
size the two are hard to tell apart. (The product drops the jitter, ST-8: its surface's mips
antialias, and head-on the samples must land on texel centres for ST-4.)

**GPU time** (Apple M2 Max, power mode 0, on AC; median ms of 12 after 3 warm-up, frame 120;
frames 0 and 191 within about five per cent):

| Pass | 1920 × 1080 | 3840 × 2160 |
|---|---|---|
| accumulated, 32 / 64 / 128 / 256 lens samples | 2.1 / 4.1 / 8.2 / 16.5 | 8.1 / 16.0 / 32.5 / 67.0 |
| pinhole scene and its mips | 0.10 | 0.30 |
| gathered, 64 / 128 / 256 taps (coc, tiles, dilate, gather) | 2.9 / 4.5 / 7.4 | 15.4 / 21.5 / 33.6 |
| bloom | 0.43 | 0.61 |
| finish | 0.07 | 0.25 |

So a 1080p preview could run either method live at 24 fps on this Mac, and the accumulated
method's cost grows with sample count only; a 4K export at 256 samples costs about 70 ms a frame.
The whole 192-frame move, both methods and three HEVC files, writes in about seven seconds at
1080p.

**The verdict (2026-12-04).** The owner looked at the videos, `passes.png` and `variants.png`
under `tools/proof/work/stage3d_spike/final/` and found the look "pretty good", and made the
depth-of-field method, the f-number and bloom parameters (ST-1).

**Owed at ST0's close:** the three nits above, `make gate`, the commit.

### ST1 — the smooth curve

- **What a person gets:** "Smooth" in the action lane's Curve popup: a camera, zoom or any other
  multi-key move passes through every key without stopping, and a lone smooth action eases in
  and out.
- **Tolls first:** T1 (`actions_json.rs`), T2 (`format_history_early.rs`), T3
  (`CanvasSnapshot.swift`), each its own commit.
- **Core:** `Curve::Smooth` (`model.rs`), `ease()`'s smoothstep arm, `speed_map.rs`'s line-neutral
  arm; new `core/src/actions_smooth.rs` (the neighbours, the tangents, the limiter and the Hermite
  walk over the state, the list rule kept), called from `evaluate_clip`'s spanning branch and from
  `actions_graphic.rs`; the refusals in `edit_transition_style.rs` and at the Speed action's door
  (whichever of `edit_action_speed.rs` and `edit_action.rs` checks a Speed action's curve);
  format 44p, `format_history.rs`'s paragraph, `core/tests/smooth_curve.rs` (a PCHIP oracle
  written in the test) and `schema_v44.rs`.
- **Swift:** `Curve.smooth` with `displayName` and `laneName` ("Smooth"), its glyph in
  `ActionBands.swift`; `VideoPane+Transition.swift` and `AgentServer+Transitions.swift` stop
  listing it for transitions.
- **MCP:** `set_action`'s, `add_zoom_action`'s and `add_speed_ramp`'s curve descriptions in
  `AgentCatalog+Actions.swift` and `set_transition_style`'s in `AgentCatalog+Transitions.swift`
  name `smooth` and its rule in one sentence (`add_action` takes no curve).
- **Docs:** `motion/edit-an-action.mdx`, `motion/what-can-animate.mdx`, `mcp/tools-animation.mdx`,
  a `features.json` row; spec §5.4, §6c, §6d; `core/CLAUDE.md`'s map (`actions_smooth.rs`,
  `actions_json.rs`, `format_history_early.rs`), `app/CLAUDE.md`'s (`CanvasSnapshot.swift`);
  `docs/manual-checks.md` S3D-2.
- **Proof rows (`stage3d_proof.py`):** SM1 a four-key smooth chain of unequal durations, read back
  through `get_project`'s clip state at nine times, equals the script's own PCHIP oracle (±1e-9);
  SM2 a lone smooth action equals the same action at `ease_in_out` at every frame; SM3 a chain of
  three keys whose middle key is a peak holds it (no frame beyond it); SM4 `set_transition_style`'s
  `smooth` refused with the core's sentence; SM5 a Speed action's `smooth` refused; SM6 a project
  with no smooth action renders byte-identical to the base's app.
- **Mutants (6):** neighbours found by order instead of abutment (SM1); the limiter dropped
  (SM3); uniform instead of tick spacing (SM1); the non-smooth neighbour's factor 1 for
  ease_out's start (a core test); the transition refusal dropped (SM4); a chain end's tangent
  taken from the segment instead of 0 (SM2).
- **Record:**
  - **Tolls (2026-12-04), pure moves on base `16da6045`, each separable for its own commit.**
    - T1: `actions.rs` lines 340–403 (`color_json`'s doc through `video_json`'s closing brace;
      the blank line 404 deleted too) went verbatim to the new `actions_json.rs` under a four-line
      module doc and its five `use` lines; `actions.rs` re-exports them (`pub(crate) use
      crate::actions_json::{color_json, video_json, wheels_json}`) and dropped the imports
      `curves_json`, `qualifier_json`, `ColorAdjust` and `Wheels`; `lib.rs` gained `mod
      actions_json;`, and `actions_qualifier.rs`'s doc names `actions_json.rs`'s `video_json`.
      `wc -l`: `actions.rs` 590 → 524, `actions_json.rs` 0 → 76. Nothing widened. Re-pointed:
      `qualifier_proof.py`'s mutant `blur-not-interpolated` names `core/src/actions_json.rs`,
      its anchor text unchanged. The pure-move diff (base 340–403 against the new file's tail)
      is empty. (The spec's 340–402 was one short: `video_json`'s brace is line 403 at base.)
    - T2: `format_history.rs` lines 5–285 (versions 2–24; the `//!` line 286 deleted too) went
      verbatim to the new `format_history_early.rs` under a three-line `//!` header and a `//!`
      line (no items); `format_history.rs` kept lines 1–3 and gained two pointer lines, the only
      added lines in its diff; `lib.rs` gained `pub mod format_history_early;`. `wc -l`:
      `format_history.rs` 403 → 123, `format_history_early.rs` 0 → 285. Nothing widened; no
      proof anchors either file. The pure-move diff is empty.
    - T3: `ProjectSnapshot.swift` lines 392–441 (`// MARK: - Canvas` through `CanvasSnapshot`'s
      closing brace; the blank line 442 deleted too) went verbatim to the new
      `CanvasSnapshot.swift` with `import AppKit` and a two-line comment. `wc -l`:
      `ProjectSnapshot.swift` 1001 → 950 (still over the cap: it paid before it takes),
      `CanvasSnapshot.swift` 0 → 55. Nothing widened (`lenient`, `Fps`, `RGBA`, `CanvasOutput`,
      `CanvasBlending` are internal); no proof anchor moved. The pure-move diff is empty, and
      the file's diff adds no line.
    - Checks: `cargo fmt` in `core/` reformatted only `actions.rs`'s shortened `actions_curves`
      import, no moved line; `cargo test --release --test tone --test wheels --test curves
      --test qualifier --test qualifier_blur --test evaluate_bounds --test schema_v43` green
      after T1 and after T2 (54 tests); `make typecheck` 0 errors and exactly the 4 baseline
      warnings; `mutant_anchors.py` PASS (2265 anchors exactly once); `spec_index_proof.py`
      1401/1401 (`07.10-rust-module-map.md` 163 → 164 lines in the index). `make gate` PASS
      (names, typecheck, fmt, lint, test 342 s, app 241 s; 611 s). No MCP proof: no behaviour
      changed. Maps updated: `core/CLAUDE.md`, `app/CLAUDE.md`, spec 07.10, 07.4 and README,
      `core-file-history.md`, `app-file-history.md`.
  - **The feature (2026-12-04), on `424e2a50`, uncommitted.** What landed: `Curve::Smooth`
    (serde `"smooth"`, last in `Kind::Curve`'s vocabulary); the new `actions_smooth.rs` (306
    lines: `neighbours`, `pchip`, the limiter at `SMOOTH_LIMIT` 3, `smooth_number`,
    `smooth_progress`, and `smooth_lerp`, `lerp_at` arm for arm with the discriminant sets read
    as `&[&str]`); `evaluate_clip` finds the spanning action before the merge loop and, for a
    smooth one only, keeps the state before its before-neighbour's end; the spanning branch is
    one path for every curve (`eased` is `smooth_progress` for smooth, `lerped` is `smooth_lerp`
    at the linear progress, then `blend_colors` with `eased`, `lerp_hue_center` for smooth only,
    `hold_audio_steps`); `actions_graphic.rs` takes `smooth_number` for a smooth action's number
    props and `lerp_prop` at `smooth_progress` for the rest; `lerp_number`'s writing half is
    `number_between`; `ease()` and `ease_integral` read `smooth` as `ease_in_out`, and
    `edit_split.rs` re-eases a hand-written smooth Speed action as `ease_in_out`'s. Refusals:
    `set_transition_style` after its no-key identity; `set_action` first, `set_action_end` after
    its `Err`s (a `speed: null` applies), `add_speed_ramp` first of its refusals, all
    `SMOOTH_SPEED_REFUSAL`. Format 44 (`format.rs`, `format_history.rs`, the header), no
    migration. Swift: `Curve.smooth` ("Smooth" in both names, smoothstep in the band glyph),
    `Curve.transitionCases` and `Curve.speedCases`, the lane's popup listing `speedCases` when
    the selected action's end names a speed, the transition popup and `set_transition_style`'s
    missing-key message listing `transitionCases`; the catalog's `curve` prose of
    `add_zoom_action`, `set_action`, `add_speed_ramp` and `set_transition_style`. `wc -l`:
    `actions.rs` 524 → 556, `actions_graphic.rs` 134 → 172, `speed_map.rs` 414 (no line),
    `ProjectSnapshot.swift` 950 → 952, `ActionLaneView.swift` 379 → 381.
  - **Deviations from this phase's text above.** The transition door is `set_transition_style`
    (`set_transition` and `add_transition` take no curve) and its sentence says "neighboring"
    (§11 #526); `add_action` takes no curve, so the MCP bullet names `add_zoom_action`,
    `add_speed_ramp` and `set_transition_style` instead (ST-9 as amended at ST1, (a)–(d)); the
    format is 44, not 44p; what blends by one progress number takes `smooth_progress`, not the
    linear progress (amendment (g)), and §6 says so. SM1 and SM3 read values by `split`, since no
    MCP tool answers `clip_state`. The mutants are seven, not six (`blend-progress-linear` for
    (g)'s new branch), and each is caught by the core test that mirrors its SM row (every mutated
    line is in `core/`), not by a rebuilt app. SM1's end keys are fractional: two whole ends are
    an integral pair, which the evaluator keeps integral (rounded) under every curve, and the app
    writes `400.0` as `400` — a first SM1 run with whole keys read `131` against the oracle's
    `131.164` in the second action for that reason, which is the shipped rule, not the curve's.
    `motion/what-can-animate.mdx` is untouched (it states no curve rule); the site's change is
    `motion/actions.mdx`'s Easing curves table and `### The Smooth curve`, and the curve rows of
    `change-an-action`, `action-lane`, `edit-an-action` and four MCP pages.
  - **Checks.** `cargo test --release --test smooth_curve --test schema_v44` 11 + 5 green;
    `--test evaluate_tests --test graphic_actions --test action_colours --test curve_blend --test
    op_table --test op_schemas --test schema_v3 --test ramp_door --test ramp_preset --test
    ramp_split` green; `cargo fmt --check` and clippy clean; `make typecheck` 0 errors, exactly
    the 4 baseline warnings; `spec_index_proof.py` 1401/1401; `mutant_anchors.py` PASS (2273
    anchors exactly once, `stage3d_proof.py`'s 7 mutants and 8 anchors among them, every other
    proof's anchor in `actions.rs`, `actions_graphic.rs` and `speed_map.rs` unchanged);
    `docs_site_proof.py` 0 problems; `ai_docs_r2c_proof.py --only T1,T2,T3` 3/3. Debug, in the
    loop: SM1–SM5, Z1 6/6 after SM1's keys were made fractional. `make gate` PASS (names,
    typecheck, fmt, lint, test 338 s, app 238 s; 600 s). Release, `RC_PROOF_APP=release
    python3 tools/proof/stage3d_proof.py`: 7/7 — SM1 worst |error| 5.7e-14, SM2 30 frames
    byte-equal, SM3's two fixtures highest 300.000000, SM4 and SM5 the core's sentences, SM6 27
    frames byte-equal against the base `424e2a50`'s Release app (built whole in 269 s), Z1 empty.
    Mutants, each run once: all seven CAUGHT (exit 1) on their named tests.
  - **Landed** in c52ac668, with `core/CLAUDE.md`'s map entry for `actions_smooth.rs` and the
    changed `actions.rs` / `actions_graphic.rs` / `actions_qualifier.rs` sentences, applied by the
    orchestrator. A review fix narrowed `motion/actions.mdx`'s colour-curve sentence; that gate's
    first run failed `assistant_lane_proof.py` L3 (window ordering) and passed on re-run.
  - **Owed.** S3D-2 in `docs/manual-checks.md` (the owner's eye on the motion). A smooth Speed
    action or transition written into a file by hand shows "Linear" in its popup (review nit; ST8
    fixes or files it).

### ST2 — a clip filmed in 3D, with a sharp camera

- **What a person gets:** Clip ▸ Film in 3D and the 3D Camera section's camera rows on any
  picture clip that is not a nest or an adjustment clip: the clip on a card, filmed by a pinhole
  camera (target, framing, tilt, turn, roll, lens), transparent around the card, exactly flat at
  the default.
- **Tolls first:** T4 (`recipe_source.rs`), T5 (`FrameRecipe+Source.swift`).
- **Core:** new `model_stage.rs` (the group with ST2's keys, ranges and defaults),
  `stage_check.rs` (`check_stage`, `clamp_stage`, `check_stage_clip`: adjustment, nest — refused
  until ST3 — and Behind Subject both ways), `stage_camera.rs` (ST-2's camera, the outline and the
  inverse), `recipe_stage.rs` (one-layer levels at any depth, the neutral rule, the fold stopped
  at the level, `stage` and `stages`); one line each in `check_video`, `clamp_video` and the
  evaluator's presence hold; `RecipeLayer`'s 31st key; the template in `patch.rs`; format 45p;
  `core/tests/stage_model.rs`, `stage_camera.rs` (an independent projection oracle in the test),
  `stage_recipe.rs`, `schema_v45.rs`.
- **Swift:** `StageProps.swift` (the snapshot value, `VideoProps.stage`), `FrameRecipe+Stage.swift`
  (the level's decode), `StagePipelines.swift`, `StageSurfaces.swift` (the pool),
  `Compositor+Stage.swift` (the run in `encodeLayers`, the surface, its mips, the pinhole film,
  the decode and encode, the composite with opacity, blend and matte cut), the three fragments in
  `Compositor.metal`;
  `VideoPane+StageCamera.swift`; `EditorViewController+Stage.swift` (Film in 3D and its
  validator).
- **MCP:** `set_video`'s `stage` clause; Film in 3D is `set_video {stage}` on the selection.
- **Docs:** `canvas/film-in-3d.mdx` (new), `canvas/picture-tab.mdx`, `mcp/tools-set-video.mdx`,
  `reference/clip-menu.mdx`, `reference/menus.mdx`, `features.json`, a `README.md` highlight; spec
  §5.2a, §6e, §7.3, §7.5b, §4.3b, §9; both `CLAUDE.md` maps; `docs/manual-checks.md` S3D-1,
  S3D-3; `designs/screens/05l-clip-3d-camera.md`. The record notes the canvas box is still the
  flat placement (owed to ST7).
- **Proof rows:** F1 a clip with 3D on at the neutral stage renders byte-identical to 3D off, and
  so does an export frame; F2 for six cameras (tilt, turn, roll, framing below and above 1, an
  off-centre target, two lenses) the filmed card's corners, found in the PNG from a test picture
  with a coloured border over a contrasting track, land within 1 px of the level's `outline` and
  of the script's own camera oracle; F3 a lens change at a fixed framing keeps a marker at the
  target the same width (±1 px); F4 outside the outline the frame equals the track behind
  rendered alone; F5 the filmed card at 50 % opacity equals the mix of the opaque filmed card and
  the track behind (±1/255); F6 `render_frame` equals an export frame; F7 in an HLG project a
  filmed white reads 0.75 signal (±1/1023); F8 the refusals' sentences (adjustment, nest, Behind
  Subject); F9 a head-on camera whose target is moved by a whole number of canvas pixels equals
  the flat clip moved the other way by `x` and `y` (±1/255): the filmed path itself is exact.
- **Mutants (7):** the neutral rule ignores framing (F1); roll's sign flipped (F2); the distance
  not derived from the lens (F3); the uv's v not flipped (F2); the decode and encode skipped in
  an encoded project (F7); opacity applied twice, in the surface and at the composite (F5); a
  sub-pixel jitter left in (F9).
- **Record:**
  - **Tolls (2026-12-04), pure moves on base `c52ac668`, each separable for its own commit.**
    - T4: `recipe.rs` lines 452–549 (`layer_source`'s doc through its closing brace; the blank
      line 451 before it deleted too) went verbatim to the new `recipe_source.rs` under a
      five-line module doc, its seven `use` lines and its own `impl Project`, the one change
      `fn layer_source(` → `pub(crate) fn layer_source(` for its one caller, `Project::layer`.
      It reads `content_hash`, `missing_source` and `text_source` through `recipe.rs`'s
      re-exports, which stay; `recipe.rs` dropped the imports `Source` and `graphic_source`, and
      its diff adds only the shortened `crate::model` line; `lib.rs` gained `mod
      recipe_source;`, and `edit_adjustment.rs`'s doc names `recipe_source.rs`'s `layer_source`.
      `wc -l`: `recipe.rs` 567 → 467, `recipe_source.rs` 0 → 116. Widened: only
      `layer_source`. No proof anchor moved. The pure-move diff (base 452–549 against the new
      file's lines 18–115) prints only the `pub(crate) fn` line.
    - T5: `FrameRecipe.swift` lines 45–146 (`RecipeSourceRef`'s doc through its closing brace;
      the blank line 147 deleted too) went verbatim to the new `FrameRecipe+Source.swift` with
      `import AppKit` and a two-line comment; its extension stays in
      `ProjectSnapshot+Graphic.swift`. `wc -l`: `FrameRecipe.swift` 393 → 290,
      `FrameRecipe+Source.swift` 0 → 107. Nothing widened; no proof anchor moved. The pure-move
      diff is empty, and the file's diff adds no line.
    - Checks: `cargo fmt` in `core/` changed no line; `cargo test --release --test recipe
      --test recipe_nest_key --test adjustment --test qualifier --test graphic` green (76
      tests); clippy `-D warnings` clean; `make typecheck` 0 errors and exactly the 4 baseline
      warnings; `mutant_anchors.py` PASS (2273 anchors exactly once); `spec_index_proof.py`
      1401/1401 (`07.10-rust-module-map.md` 165 → 166 lines in the index). `make gate` PASS
      (names 2 s, typecheck 8 s, fmt 4 s, lint 1 s, test 316 s, app 230 s; 562 s). No MCP
      proof: no behaviour changed. Maps updated: `core/CLAUDE.md`, `app/CLAUDE.md`, spec 07.10,
      07.4 and README, `core-file-history.md`, `app-file-history.md`.
  - **The feature (2026-12-04), on `52a3d66e`, uncommitted.** What landed. Core:
    `model_stage.rs` (`Stage`, `StagePoint`, the `STAGE_*` ranges, `is_neutral`),
    `stage_check.rs` (`check_stage`, `clamp_stage`, `check_stage_clip`, `restore_base_stage`),
    `stage_camera.rs` (`Camera`, `card_mm`, `focal`, `camera`, `outline`), `recipe_stage.rs`
    (`frame_stages`, `StageLevel::object`, `matte_cut`); one line each in `check_video`,
    `clamp_video`, `settle_video` and `restore_base_video_keys`, the `off` arm in
    `not_a_target`, the template's `stage` in `patch.rs`; `recipe.rs`'s `layer` takes the level
    as `LayerRoles.stage` and answers its `stages` entry beside the layer, `card_placement` for a
    filmed layer's blur samples (`recipe_blur.rs`'s `layer_blur` takes `filmed`),
    `RecipeLayer.stage` the 31st key (the burn-in's `null`), `recipe_subject.rs` leaving filmed
    layers out; format 45 (`format.rs`, `format_history.rs`, the header), no migration. Swift:
    `StageProps.swift`, `FrameRecipe+Stage.swift`, `StagePipelines.swift`, `StageSurfaces.swift`,
    `Compositor+Stage.swift`, `VideoPane+StageCamera.swift`, `EditorViewController+Stage.swift`;
    the three fragments and their uniform blocks in `Compositor.metal` after motion blur's
    composite; `MetalRenderer.stage`; the stage arm in `encodeLayers`; `stage.beginFrame` and the
    levels' cuts in `encodeMattes`, `MatteCoverage.texture(cut:)` and `MattePool.size`;
    `drawBlurred` through `takeScratch(like:)`; `VideoProps.stage`, `VideoPatch.stage`,
    `structural`'s `stage` arm, `held(by:cutoutBase:)`'s; the section registered after
    Transform; Clip ▸ Film in 3D after Remove Background; `toggleFilmIn3D:` in `UIMenuTable` and
    the inventory; `stageClause`. `wc -l`: `model_stage.rs` 93, `stage_check.rs` 137,
    `stage_camera.rs` 108, `recipe_stage.rs` 208, `recipe.rs` 467 → 514, `edit_props.rs` 582 →
    583, `model_props.rs` 537 → 548; `Compositor+Stage.swift` 199, `StagePipelines.swift` 149,
    `StageProps.swift` 162, `StageSurfaces.swift` 70, `FrameRecipe+Stage.swift` 97,
    `VideoPane+StageCamera.swift` 106, `EditorViewController+Stage.swift` 45,
    `MetalRenderer.swift` 396 → 400, `TypedPatches.swift` 391 → 396, `EditorViewController.swift`
    1,101 → 1,102, `VideoPane.swift` 423 (no line).
  - **Deviations.** Step 1's amendments to ST-2, ST-4, ST-5, ST-7, ST-8 and ST-14; ST-8's adds
    one finding of the build: a render target's float-to-half conversion truncates, which cost an
    HLG white one half step in the round trip (F7 (a) read 0.74902, 1/1023 + 3e-6 off 0.75), so
    the decode's and the film's outputs are rounded to the nearest half in the shader, after which
    the filmed white reads 0.74951, the flat frame's own value. No `Stage.metal`, no header check
    and no `ShaderTransfer.h`: every pipeline `MetalRenderer.init?` guards on must be in
    `Compositor.metal`, which the proofs' probe builders compile alone. F2 measures the corners
    against the script's oracle only (the outline's half moved with the inverse to ST7); its
    framing-below-1 camera has two corners in the frame. F7 (a) reads a 16-bit white picture, so
    `render_frame` writes the frame deep. F6's bound is ProRes 4444's ±8/255 (cu11's MB3).
    `StageLevel::object` takes the spec's four arguments and the outline is carried into canvas
    pixels in `frame_stages`. Screen 05l's expect rows read "Tilt", "20.0°" and "130%" (a
    checkbox's label is not in the layout dump); 05l takes a fixture of its own (`stage`), and the
    section is pinned open, so screen 05 now shows 3D Camera open after Transform (its prose
    says so). `docs/site/.../reference/menus.mdx` is unchanged: it lists no Clip item, pointing to
    the Clip menu page, which has the row.
  - **Checks.** `cargo test --release --test stage_model --test stage_camera --test stage_recipe
    --test schema_v45` 7 + 3 + 6 + 5 green; `--test recipe --test recipe_nest_key --test cutout
    --test behind_subject --test motion_blur --test matte --test matte_nest --test dissolve_nest
    --test schema_v44 --test evaluate_tests` green; fmt and clippy clean; `make typecheck` 0
    errors and the 4 baseline warnings; `mutant_anchors.py` PASS (2283 anchors exactly once);
    `spec_index_proof.py` 1410/1410; `docs_site_proof.py` 0 problems; `ai_docs_r2c_proof.py
    --only T1,T2,T3` 3/3; `inventory.py --check` 5/5; `v2_menu.py --only H` 5/5; `matte_probe.py`
    6/6; `screens.py --only 05l-clip-3d-camera` pass (05 also captured, pass). `make gate` PASS
    (names 2 s, typecheck 17 s, fmt 8 s, lint 3 s, test 424 s, app 237 s; 693 s). Release,
    `RC_PROOF_APP=release python3 tools/proof/stage3d_proof.py`: 19/19 — F1 byte-equal and the
    exports frame for frame, F2 six cameras, F3 64 and 64 px, F4 138,680 pixels equal, F5 worst
    0.50/255, F6 worst 1.23/255, F7 0.74951 and 188.00, F8 the three sentences, F9 worst 0/255,
    U1–U3, SM1–SM6 (SM6 against `52a3d66e`'s Release app), Z1 empty. Mutants, each run once:
    all eight CAUGHT (exit 1) —
    `neutral-ignores-framing` on `stage_recipe` (two tests), `roll-sign` and
    `distance-not-from-lens` on `stage_camera` (three each), `opacity-twice` on `stage_recipe`;
    `v-not-flipped` on F2 (every camera, corners 100+ px off), `no-decode-encode` on F7 (the
    stripes read 128.00, the HLG white 0.74902), `jitter` on F9 (worst 184/255) — each on a
    Debug mutant app — and `no-structural-stage` on U2 (both checkbox presses became
    `set_action_end`).
  - **Owed.** S3D-1 and S3D-3 in `docs/manual-checks.md`. The canvas box and hit-test of a
    filmed clip, and a nested filmed layer's picture in its nest box, are still the flat
    placement (ST7). Transitions and routed dissolves on a filmed clip play inside the card (ST3).

### ST3 — nest clips, transitions and mattes

- **What a person gets:** a nest clip filmed in 3D, its tracks moving as one card; cross
  dissolves, zooms, pushes, slides, wipes and fades with 3D clips; mattes with and inside them.
- **Core:** `check_stage_clip`'s nest refusal lifted; `recipe_stage.rs`'s multi-layer levels,
  levels inside levels and the isolation rule; `recipe_dissolve.rs`'s `routed` counting a 3D clip;
  unrouted transitions moved from the layer to the level; a matte layer's stage cleared;
  `recipe_subject.rs` excluding a filmed cut-out layer; `core/tests/stage_nest.rs`,
  `stage_transitions.rs`.
- **Swift:** `Compositor+Stage.swift`'s runs of many layers and recursion, the dissolve and stage
  depths walked by `level`, the transition applied at the composite.
- **MCP:** none new.
- **Docs:** `film-in-3d.mdx`'s nests, transitions and mattes; `canvas/mattes-in-nests.mdx`; spec
  §7.3, §7.5b, §5.3.
- **Proof rows:** N1 a filmed nest at neutral renders byte-identical to the flat nest (inner
  layers in `normal`); N2 a tilted filmed nest's corners match its `outline` and its inner layers
  keep their relative places on the card; N3 two overlapping inner layers under a 50 % nest
  opacity do not show through each other; N4 a cross dissolve from a filmed clip to a flat one
  equals the weighted mix of the two halves rendered alone (±1/255); N5 a push on a filmed clip
  moves the filmed picture by the push's offset; N6 a filmed clip on a matte track cuts exactly
  as its flat picture would; N7 a matte cuts a filmed picture; N8 a 3D clip inside a filmed nest
  renders inside the outer card's outline.
- **Mutants (6):** `routed` ignoring a 3D clip (N4); the fold continued past the level (N2);
  opacity folded into inner layers (N3); a dissolve walked inside the stage at one depth (N4);
  the matte layer's stage kept (N6); the transition left on the inner layers (N5).
- **Record:**
  - **The phase (2026-12-04), on `a194fc8b`, uncommitted; no toll.** What landed. Core: new
    `recipe_stage_walk.rs` (`Filmed`, `LayerStage`, `FrameStages`; `Project::films`,
    `frame_filmed`, `frame_stages`, `level_entry`; `stage_mattes`): which walk-levels are filmed,
    level ids by key (the path's first k + 1 ids), each level read from the first instance of its
    key not drawn into a matte, and the split of matte cut, transition and forced `normal` by
    walk-level range. `recipe_stage.rs` keeps `StageLevel`, `to_canvas` and `object` (now with
    `transition` and `dissolves`); ST2's `frame_stages` and `matte_cut` left it.
    `recipe_matte.rs`'s `FrameMattes` gains `into_level` and `cut_levels`; `recipe_dissolve.rs`
    answers `unrouted` (each with its walk-level, innermost first) and `dissolve_levels`, routes a
    cross dissolve or zoom when either clip `films` at its own clip time outside the layer's
    matte (`routed`'s `filmed`), and measures a half's anchor in its space. `recipe.rs`: the
    order mattes → `frame_filmed` → `frame_transitions` → `frame_stages` → `stage_mattes`;
    `frame_in` (the space's own clip entering at opacity 1, clip rects in the space's canvas),
    `frame_of` = `frame_in` from the canvas, `placement_in` in place of `placement` and
    `card_placement`; `layer` reads `LayerStage` and answers the layer alone. `nest.rs`'s
    `Frame::enter` takes the space's size; `recipe_blur.rs`'s `layer_blur` the space;
    `recipe_subject.rs` the same-card rule (equal `stage`), a copy's `stage` `null` and its
    group's `stage`; `stage_check.rs` lost the nest refusal. Swift: `encodeLayers` walks a stage
    depth (`filmed`, defaulted, so `MetalRenderer.swift` is untouched) and sends a level's run to
    `encodeStage` once the dissolve depth passes its `dissolves`; `encodeDissolve`'s halves by
    `takeScratch(like:)`; `encodeStage` draws its run through `encodeLayers` over `cardCanvas`;
    the film block's push or slide offset and wipe, the composite's fade (`StageFilmUniforms` 40
    floats, `StageCompositeUniforms` 12); `encodeMattes` draws a group with `stage` over its
    card's canvas; `RecipeStage.dissolves`, `RecipeMatteGroup.stage`; `canBeFilmed` true for a
    nest; `stageClause`. Nits: (1) the film fragment computes its uv for every fragment, takes
    `dfdx`/`dfdy` before any return and samples with `gradient2d`; (2) ST-14's ST2 amendment
    reworded; (3) the 3D Camera checkbox's clips are the selection less any behind a subject
    (read, turned on and its enabled state), as Clip ▸ Film in 3D's; (4) root `CLAUDE.md`'s
    `Resources/Shaders/` lines rewrapped. `wc -l`: `recipe_stage_walk.rs` 0 → 385, `recipe.rs`
    514 → 550, `recipe_stage.rs` 208 → 140, `recipe_dissolve.rs` 247 → 295, `recipe_matte.rs` 219
    → 232, `recipe_subject.rs` 279 → 285, `recipe_blur.rs` 146 → 142, `nest.rs` 470 → 472,
    `stage_check.rs` 137 → 128; `Compositor+Stage.swift` 199 → 234, `Compositor+Dissolve.swift` 233
    → 255, `Compositor+Matte.swift` 348 → 359, `StagePipelines.swift` 149 → 165,
    `FrameRecipe+Stage.swift` 97 → 104, `FrameRecipe+Mattes.swift` 64 → 68,
    `VideoPane+StageCamera.swift` 106 → 117, `MetalRenderer.swift` 400 (no line);
    `core/tests/stage_nest.rs` 420, `stage_transitions.rs` 202.
  - **Deviations.** The 3D Camera section's camera rows keep their gate on every selected clip
    having a base stage (`allFilmed`), since their writes go to the whole selection; only the
    checkbox reads the targets. `frame_of` keeps one caller (`layer`'s canvas arm);
    `recipe_dissolve.rs` reaches the same answer through `frame_in` from the canvas. N2 measures
    the inner square's centroid against the oracle's projection of its card point
    (`oracle_points`, the oracle generalised) within 1.5 px; N3 films head-on with a whole-pixel
    target shift (F9's exact path) so the isolation is read ± 2; N9's pre-cut picture is the
    quarters cropped to its left half; N10 (a) adds p 0.25's half-faded picture, and N10's edge
    column is where each pixel is first nearer the outgoing half (the soft edge's middle).
    `matte_proof.py`'s `core-dissolve-not-routed` and `core-routed-keeps-transition` anchors moved
    with `recipe_dissolve.rs`'s lines, `opacity-twice`'s with `recipe.rs`'s.
  - **Checks.** `cargo test --release --test stage_nest --test stage_transitions --test
    stage_recipe --test stage_model` 7 + 5 + 6 + 7 green; `--test dissolve_nest --test matte
    --test matte_nest --test behind_subject --test recipe --test recipe_nest_key --test
    motion_blur` green, unedited; fmt and clippy clean; `make typecheck` 0 errors and the 4
    baseline warnings; the probe's typecheck clean; `mutant_anchors.py` PASS (2292 anchors exactly
    once); `spec_index_proof.py` 1410/1410; `docs_site_proof.py` 0 problems; `ai_docs_r2c_proof.py
    --only T1,T2,T3` 3/3; `inventory.py --check` 5/5. Debug, `--only N1…N10,F8,U4,Z1` 13/13.
    `make gate` PASS (names 2 s, typecheck 9 s, fmt 5 s, lint 2 s, test 330 s, app 227 s; 575 s).
    Release, `RC_PROOF_APP=release python3 tools/proof/stage3d_proof.py`: 30/30 — N1 byte-equal,
    N2 four corners and the square 0.64 px off, N3 (64, 64, 191) against the isolated (64, 64,
    191.5), N4 worst 0.50/255, N5 0/255, N6 byte-equal, N7 0/255 both sides, N8 0/255 over 138,680
    px, N9 0/255, N10 the midpoint black, p 0.25 worst 0.50/255, the edges at 160 and 120,
    every ST1 and ST2 row as before (SM6 against `a194fc8b`'s Release app), Z1 empty;
    `RC_PROOF_APP=release python3 tools/proof/matte_proof.py` 46/46. Mutants, each run once: all
    nine CAUGHT (exit 1) — `routed-ignores-filmed` and `transition-on-inner-layers` on
    `stage_transitions`, `fold-past-level`, `opacity-into-layers`, `matte-layer-stage-kept`,
    `matte-space-dropped` and `subject-across-cards` on `stage_nest`; `dissolve-inside-stage` on
    N4 (worst 26/255) and `push-not-filmed` on N5 (worst 200/255), each on a Debug mutant app.
    The three re-aimed mutants, each run once: `opacity-twice` CAUGHT (exit 1) on
    `the_filmed_layer_is_drawn_on_its_card_and_the_level_composites_it`;
    `matte_proof.py --mutant core-dissolve-not-routed` MUTANT PASS (D0–D8 and CT all failed,
    37/47) and `--mutant core-routed-keeps-transition` MUTANT PASS (D0 and CT failed, with N7 and
    D1–D8; 36/47).
  - **Owed.** S3D-10 in `docs/manual-checks.md`. Recorded limit (ST-8 as amended at ST3): on a
    doubled surface or a card of another shape than the destination a matte's edge inside the
    card is resampled, and a blurred-qualifier adjustment on such a card re-makes its selection
    pair. An inner level's `outline`, and the canvas box of a filmed clip, stay ST7's; a filmed
    nest clip's `motion_blur` stays ST5's.

### ST4 — depth of field

- **What a person gets:** Focus (follows the target, or a point), f-number and Depth of field
  (Accumulated, Gathered) in the 3D Camera section; rack focus as an action.
- **Core:** `focus`, `f_number`, `dof` in `model_stage.rs`; the focus alignment
  (`actions_stage.rs`, one call in `evaluate_clip`, and in `actions_smooth.rs`'s neighbour
  states); the level's `aperture`, `dof` and each camera's `focus`; format 46p;
  `core/tests/stage_focus.rs`, `schema_v46.rs`.
- **Swift:** `Compositor+StageDepth.swift` (accumulated in `rgba32Float`; gathered's pinhole,
  circle of confusion, tiles, dilate and gather), the sample rule from the destination's size
  (ST-10); the section's lens rows.
- **MCP:** the `stage` clause gains the three keys.
- **Docs:** `film-in-3d.mdx`'s focus and depth of field; spec §5.2a, §5.4, §7.3, §7.5b;
  S3D-4, S3D-8; `05l-clip-3d-camera.md`'s rows.
- **Proof rows:** D1 a head-on, off-centre view at f/1.4 equals the same view's pinhole render
  byte for byte (both methods); D2 at the focus point a sharp edge spreads at most 0.5 px; D3 at a
  fixed off-focus point the blur's width falls from f/1.4 to f/2.8 to f/8 and is within 15 % of
  the thin-lens circle of confusion; D4 accumulated against gathered at the same camera: mean
  |difference| at most 0.002; D5 a defocused edge over white and over black differs by exactly
  its coverage (no fringe); D6 a rack focus from `null` to a point is continuous through the
  action (no frame's focus jumps); D7 `render_frame` and an export frame are byte-identical, and
  the sample rule's three Preview Quality counts (a probe over the rule's function); D8 an ST2
  project renders byte-identical to the base's app.
- **Mutants (6):** focus distance from the target, not the focus point (D2); aperture radius
  taken as the diameter (D3); gathered's behind-tap clamp dropped (D5); averaging
  un-premultiplied colour (D5); the rule's square dropped (D7); the focus alignment skipped (D6).
- **Record:**
  - **The phase (2026-12-04), on `16b70ec1`, uncommitted; no toll.** §11 amended first (ST-5,
    ST-6, ST-7, ST-10, ST-11 "Amended at ST4"). Core: `model_stage.rs` `focus`
    (`Option<StagePoint>`, written `null`), `f_number` (2.8) and `dof` (`StageDof`) after `lens`,
    `STAGE_F_NUMBER_MIN/MAX`, `STAGE_FOCUS_MIN_MM`; `stage_check.rs` the focus and f-number
    ranges and clamp, `restore_base_stage` writing the base's `dof` into a kept state object, new
    `check_stage_end` (called after `check_cutout_end` in `set_action_end`); `stage_camera.rs` a
    camera's focus from the focus point (floored at 1 mm; ST-2's distance itself with none) and
    new `aperture` (the radius, exactly 0 when tilt and turn are 0); new `actions_stage.rs`
    (`align_focus`: completion on either side, then a `null` meeting a point made that side's
    target; `follow_focus`), called in `evaluate_clip` after the smooth neighbours' far states
    are built from the unaligned pair; `patch.rs`'s template carries a focus point;
    `recipe_stage.rs` / `recipe_stage_walk.rs` the level's `aperture` and `dof` after `focal`;
    format 46 at its three sites. Swift: `StageProps.swift` (`StageDepth`, `StageFocusPatch`, the
    three keys, `StagePatch.animatable`); `RecipeStage.aperture`, `.dof`; `StageSurfaces.take`
    gains `format:`; new `StageDepthPipelines.swift` (`StageLensUniforms`, five pipelines) owned
    by `StagePipelines.depth`; new `Compositor+StageDepth.swift` (`stageSamples`,
    `stageLensPoint`, `encodeStageDepth`: accumulated and gathered); `encodeStage`'s step (d)
    sends `aperture > 0` there; `Compositor.metal`'s film geometry moved into four shared
    helpers (`stageContainerPixel`, `stageRay`, `stageCardUV`, `stageWipeFactor`) with the film
    fragment's output unchanged (D1, SM6 and F9 byte-equal), plus the five new fragments and
    `stageCoc`; the section's five rows; `structural(video:for:)`'s `dof` and Follows Target arms;
    `held` keeps `stage.animatable`; `stageClause`. `wc -l`: `model_stage.rs` 93 → 122,
    `stage_check.rs` 128 → 167, `stage_camera.rs` 108 → 137, `actions_stage.rs` 0 → 103,
    `actions.rs` 556 → 567, `edit_action.rs` 422 → 424, `patch.rs` 505 → 510, `recipe_stage.rs`
    140 → 146, `recipe_stage_walk.rs` 385 → 387, `format_history.rs` 133 → 139;
    `StageProps.swift` 162 → 231, `FrameRecipe+Stage.swift` 104 → 110, `StageSurfaces.swift` 70 →
    76, `StageDepthPipelines.swift` 0 → 88, `StagePipelines.swift` 165 → 170,
    `Compositor+StageDepth.swift` 0 → 168, `Compositor+Stage.swift` 234 → 243,
    `VideoPane+StageCamera.swift` 117 → 157, `InspectorBinding+Writes.swift` 372 → 388,
    `CanvasEditTarget.swift` 391 → 394, `AgentCatalog+VideoPatch.swift` 295 → 306,
    `Compositor.metal` 3294 → 3511, `MetalRenderer.swift` 400 (no line); `core/tests/stage_focus.rs`
    459, `schema_v46.rs` 115.
  - **Deviations.** (1) **D4 (b)'s bound is 4 px, not 1 px** (Constraints: never loosened
    silently). The steep view the row asks for (the oracle's radius growing more than 1.5 px a
    pixel across the focus line) is only reachable with the f/1 opening (25 mm radius) reaching
    past the card's plane (tilt 85, framing 0.18: the eye a few mm above the card), where the
    thin-lens radius grows faster than the distance from the focus line — no lens in front of a
    plane does that — so the gather's scatter rule lets the near side's discs reach the in-focus
    edge. Measured: gathered 8.81 px against accumulated 5.93 px, 2.88 px apart (the pinhole edge
    there is already 4.3 px, the card magnified 2.5×); new bound 4 px; `no-behind-clamp` still
    fails it at 15.05 px. (2) **D7's bound** is F6's 8/255 (`prores_4444` against `render_frame`),
    not the road map's "byte-identical", which a codec cannot give; measured 1.07 and 1.14/255.
    (3) **D8's content**: the base's package is compared on its flat, neutral and head-on frames
    only; its tilted frame now has f/2.8's depth of field (ST-5: defaults, no migration), so it
    is checked by its keys (`null`, 2.8, `accumulated`), not its bytes. (4) **The clamp mutant's
    row** is D4 (b), not D5 as the road map had it: D5's card is one plane over a flat backdrop,
    where no tap is farther than the pixel it reaches. (5) **`SHARP`** (`f_number: 22`) is merged
    into F2, F3, F4 (and so F5, F6), N2 and N8's stages, bounds unchanged; no other ST2/ST3 row
    needed it on Debug or Release. (6) **Eleven mutants**, one past the repo's ten: nine set from
    the road map, and the review's two decisions — completing a one-coordinate focus point and
    Follows Target over a base point keying the target — each a branch of its own with its
    mutant (`no-point-completion`, `follows-removes`); the reason is in §11 ST-11's amendment
    too. (7) D8's fixture adds the picture once and four clips of it (a second `add_media` of
    one path is an identity), found by the first Release run. (8) Screen 05l's expects name
    `Focus Y` (in view): the section's pop-ups draw their titles with no text view, and f-number
    and Depth of Field fall below the capture's fold; its prose says so.
  - **Checks.** `cargo test --release --test stage_focus --test schema_v46 --test schema_v45
    --test stage_model --test stage_camera --test stage_recipe --test stage_nest --test
    stage_transitions --test smooth_curve` 11 + 4 + 5 + 7 + 3 + 6 + 7 + 5 + 11 green (only
    `schema_v45`'s, `stage_model`'s and `stage_recipe`'s pins of the three keys and the level's two
    edited); fmt and clippy clean; `make typecheck` 0 errors and the 4 baseline warnings; the
    probe's typecheck clean; `mutant_anchors.py` PASS; `spec_index_proof.py` 1410/1410;
    `docs_site_proof.py` 0 problems; `ai_docs_r2c_proof.py --only T1,T2,T3` 5/5. Debug, `--only
    U1…U6` 6/6, `--only D2,D3,D4,D5,D6,D7,F2,F3,F4,F7,F9,N2,N5,N8` all passed. `make gate` PASS
    (names 2 s, typecheck 9 s, fmt 4 s, lint 1 s, test 357 s, app 235 s; 609 s). Release,
    `RC_PROOF_APP=release python3 tools/proof/stage3d_proof.py`: 39/40, D8 failing on its fixture
    (deviation 7); after the fix `--only D8` 2/2 (the base `16b70ec1`'s package read at version
    46, keys `null`, 2.8, `accumulated`, three frames byte-equal). The rows: D1 accumulated =
    gathered = the base's pinhole, byte for byte; D2 1.81 against 1.81 px accumulated, 2.00
    against 1.81 px gathered; D3 accumulated 22.58, 11.39, 4.30 px and gathered 22.37, 11.25,
    4.41 px against the disc's 22.43, 11.21, 3.92 px (radii 16.32, 8.16, 2.86); D4 (a) 0.00059 of
    full scale, (b) as deviation 1; D5 1/255 across channels and 0.53/255 from the card ×
    (1 − (white − black)), both methods; D6 worst 2.8e-17 over 14 split reads; D7 as deviation 2;
    SM6 27 frames byte-equal against `16b70ec1`'s Release app; every ST1–ST3 row as before; Z1
    empty. `RC_PROOF_APP=release python3 tools/proof/screens.py --only 05l-clip-3d-camera` 6/6.
    Mutants, each run once, all CAUGHT (exit 1): `focus-from-target`, `aperture-diameter`,
    `head-on-aperture`, `no-focus-alignment`, `no-point-completion`, `dof-animates` on their
    `stage_focus` tests; `rule-not-squared` on U6 (128, 64 for ½, ¼); `dof-to-end` and
    `follows-removes` on U5; `no-behind-clamp` on D4 (15.05 px); `unpremultiplied-average` on D5
    (22/255 from the card's colour × coverage); and the three ST2/ST3 shader mutants whose lines
    moved into the helpers, `v-not-flipped` (F2), `jitter` (F9, its anchor now in
    `stageContainerPixel`, 184/255) and `push-not-filmed` (N5, 200/255), each on a Debug mutant
    app.
  - **Owed.** S3D-4 and S3D-8 in `docs/manual-checks.md`. Recorded limit: in a steep, close view
    where the opening reaches past the card's plane, Gathered widens the in-focus edge by about
    3 px over Accumulated (deviation 1). ST5's sub-frame cameras and the Gathered note stay ST5's.

### ST5 — camera motion blur

- **What a person gets:** a filmed clip's camera move blurs along its motion when its Motion blur
  is on (Transform section), with the accumulated method; a nest filmed in 3D may take Motion
  blur.
- **Core:** `recipe_stage.rs`'s sixteen sub-frame cameras when the camera or placement moves
  across the shutter (`motion_blur.rs`'s offsets), the neutral rule over every sub-frame time;
  `check_motion_blur_clip` lifting the nest refusal under 3D (amends CU-111);
  `core/tests/stage_blur.rs`.
- **Swift:** lens sample i drawn from camera i mod 16; the section's note under Gathered.
- **MCP:** `set_video`'s `motion_blur` clause names the 3D case.
- **Docs:** `motion/motion-blur.mdx`, `film-in-3d.mdx`; spec §7.3, §7.5b; S3D-5.
- **Proof rows:** MB1 a still camera with blur on renders byte-identical to blur off; MB2 a moving
  camera at f/22, accumulated, equals the mean of sixteen sub-frame renders (±2/255); MB3 the
  gathered method's frame is byte-identical with blur on and off; MB4 a filmed nest accepts
  `motion_blur` and a flat one still refuses it; MB5 `render_frame` equals an export frame.
- **Mutants (4):** sub-frame times leading instead of centred (MB2); the gathered method blurred
  (MB3); the nest refusal lifted for every nest (MB4); the neutral rule reading only the instant
  (a core test: a move that starts inside the shutter).
- **Record:**
  - **The phase (2026-12-04), on `99703244`, uncommitted; no toll.** §11 amended first (ST-4,
    ST-7, ST-10, ST-12 "Amended at ST5", (a)–(h); CU-111 one sentence pointing at ST-12). Core:
    new `recipe_stage_shutter.rs` — `films` (moved from `recipe_stage_walk.rs`: off neutral at
    the instant, or under the shutter at any sub-frame time), `stage_shutter` (the level's clip's
    evaluated `motion_blur` under `accumulated`, its clip time plus `shutter_offsets`, clamped
    into `[0, duration − 1]`), `level_shutter` (`StageShot` per time: camera, focal, aperture and,
    on an entered level, `frame_in`'s placement; `None` when every shot equals the first, by
    `recipe_blur.rs`'s now `pub(crate)` `same_place`) and `LevelShutter`; `recipe_stage_walk.rs`'s
    `level_entry` fills `StageLevel.shots` and takes `surface` from the smallest framing;
    `recipe_stage.rs` writes sixteen `cameras` entries with `focal`, `aperture` and, under a
    non-null level `frame`, `frame` (one entry exactly as before otherwise; `placement` and
    `camera_entry` factored so the one-camera text is byte-identical); `motion_blur.rs`'s nest
    refusal only without a stage and new `drop_unfilmed_nest_blur`, called from `patch_clips`'
    video arm after `normalise_look`; `actions_clamp.rs`'s `clamp_video` evaluates a nest's
    `motion_blur` to 0 with no stage ((g)'s last clause, the orchestrator's open case, below).
    Swift: `RecipeStageCamera` gains `focal`, `aperture`, `frame`; `filmUniforms(_:camera:…)`;
    step (d) takes the lens path for `aperture > 0` or `accumulated` with more than one camera,
    one film block per camera; `encodeAccumulated` draws sample i from camera i mod C with its
    focus and aperture; `stageShutterSamples`; `motionBlurApplies` passes a nest with a base
    stage; the 3D Camera section's note (`stageCameraNote`, `gatheredBlurNote`); the two MCP
    clauses (and nit 1); nit 2's three `init?(coder:)` deleted. `wc -l`: `recipe_stage_shutter.rs`
    0 → 171, `recipe_stage_walk.rs` 387 → 374, `recipe_stage.rs` 146 → 178, `motion_blur.rs` 75 →
    100, `edit_props.rs` 583 → 584, `actions_clamp.rs` 302 → 307, `recipe_blur.rs` 142, `lib.rs`
    232 → 233; `FrameRecipe+Stage.swift` 110 → 119, `Compositor+Stage.swift` 243 → 255,
    `Compositor+StageDepth.swift` 168 → 188, `VideoPane+Transform.swift` 277 → 281,
    `VideoPane+StageCamera.swift` 157 → 172, `AgentCatalog+VideoPatch.swift` 306 → 312,
    `StageDepthPipelines.swift` 88 → 84, `StagePipelines.swift` 170 → 166, `StageSurfaces.swift`
    76 → 72; `MetalRenderer.swift`, `recipe.rs`, `InspectorBinding+Writes.swift`, `VideoPane.swift`
    and `Compositor.metal` untouched; `core/tests/stage_blur.rs` 405 (12 tests).
  - **Deviations.** (1) **The reference's light and canvas.** The road map's MB2 "equals the mean
    of sixteen sub-frame renders" is scored as encode(mean(decode(sharp_k))) per 16-bit channel
    by the IEC 61966-2-1 pair, on a canvas given `blending: "linear"` (MB2, MB4, MB6), not cu11's
    code-value mean: the film pass averages the cameras in its own light before the composite,
    which is the composite's light only on a linear canvas (ST-12 as amended at ST5, (h)). MB1,
    MB3 and MB5 stay on the encoded canvas. (2) **The orchestrator's open case**: a nest whose
    stage is removed can keep an action whose end animates `motion_blur` (`set_action_end`
    checks an end's keys, not the clip). The recipe never reads it (`films` needs a base stage),
    but the evaluator answered it above 0 (`clip_state`); `clamp_video` now evaluates a nest's
    `motion_blur` to 0 with no stage, recorded as ST-12 (g)'s last clause, with one core test
    (`a_nest_with_no_stage_evaluates_an_action_s_blur_to_zero`) and no mutant, to stay at ten;
    `actions_clamp.rs` is outside the spec's file list for this reason. (3) MB6 also scores "more
    than 8/255 from the sharp frame", as MB2 does; MB4's flat-nest refusal is read on the same
    nest after `{stage: null}`. (4) MB6's sharp renders keep the inner clip's `motion_blur` 0.5
    with the nest clip still (one camera, MB1's identity), so no `scope` edit is needed. (5) U8
    reads the note through the new static `VideoPane.stageCameraNote`, the section's own closure.
    (6) A 16-bit `quarters16` picture is added so `render_frame` writes 16-bit PNGs.
  - **Checks.** `cargo test --release --test stage_blur` 12/12; `--test stage_recipe --test
    stage_nest --test stage_transitions --test stage_focus --test motion_blur` 6 + 7 + 5 + 11 + 16
    green, no pinned text edited; fmt and clippy clean; `make typecheck` 0 errors and the 4
    baseline warnings; the probe's typecheck clean; `mutant_anchors.py` PASS (2315 anchors once);
    `spec_index_proof.py` 1410/1410; `docs_site_proof.py` 0 problems; `ai_docs_r2c_proof.py --only
    T1,T2,T3` 3/3. Debug, `--only MB1,MB2,MB3,MB4,MB5,MB6,U7,U8,Z1` 9/9. `make gate` PASS (names
    2 s, typecheck 10 s, fmt 4 s, lint 11 s, test 339 s — `assistant_lane_proof.py` B1's body
    bound held with `set_video`'s longer description — app 231 s; 598 s). Release,
    `RC_PROOF_APP=release python3 tools/proof/stage3d_proof.py` 48/48: MB1 byte-equal; MB2 (a)
    1.10/255 from its reference and 102.56/255 from the sharp frame, (b) 0.17 and 91.02, (c) 1.27
    and 15.94; MB3 byte-equal; MB4 1.10/255, the refusal with `get_project` unchanged, `{stage:
    null}` leaving no `motion_blur` key, the flat nest's refusal; MB5 1.65/255 (bound 8); MB6
    0.88/255 and 95.70/255; U7 [256, 256, 128, 32, 16]; U8 its three states and three selections;
    SM6, D1, D8 against the base `99703244` as before; every ST1–ST4 row as before; Z1 empty.
    `RC_PROOF_APP=release python3 tools/proof/cu11_proof.py --only K1,Z1` all passed. Mutants,
    each run once, all CAUGHT (exit 1): `shutter-leading`, `gathered-blurred`,
    `neutral-instant-only`, `focal-not-sampled`, `frame-not-sampled`, `nest-blur-any-nest`,
    `unfilm-keeps-blur` on their `stage_blur` tests; `samples-not-multiple` on U7 (114 for 128);
    `camera-zero-only` on MB2 (a) 162.47, (b) 176.45, (c) 49.34/255; `pinhole-when-head-on` on
    MB2 (b) 176.45/255. No existing mutant's anchor text changed.
  - **Owed.** S3D-5 in `docs/manual-checks.md`. Recorded limit: on an encoded canvas a blurred
    card's edge is neither mean (ST-12 (h)); no whole-frame reference exists for it.

### ST6 — the light, bloom and the finish

- **What a person gets:** the 3D Look section: a light fixed to the stage (around, height,
  softness, strength, colour), screen brightness, bloom (strength, threshold), exposure and
  shoulder, alike in SDR and HLG projects.
- **Core:** the look's keys in `model_stage.rs` (`light.color` registered for OKLab, G-43), the
  level's look keys, the reference white and peak per output; format 47p;
  `core/tests/stage_look.rs`, `schema_v47.rs`.
- **Swift:** the light in `Compositor.metal`'s film pass; `Compositor+StageBloom.swift` (threshold,
  the half-size chain, the mix, the spill); the finish (exposure, shoulder);
  `VideoPane+StageLook.swift`.
- **MCP:** the `stage` clause gains the look's keys.
- **Docs:** `film-in-3d.mdx`'s light and bloom; spec §5.2a, §7.3, §7.5b, §4.3b; S3D-6, S3D-7;
  `designs/screens/05m-clip-3d-look.md`.
- **Proof rows:** L1 head-on, strength 4 equals strength 0 byte for byte; L2 the sheen at the
  mirror direction grows as the camera tilts toward it; L3 orbiting the camera moves the
  highlight across the card (the light is the stage's); L4 bloom strength 0 equals no bloom, and
  with brightness 1 and threshold 1 an SDR picture does not bloom; L5 brightness 2 with threshold
  1 brightens the track behind around a white region outside the card (the spill); L6 exposure
  +1 doubles linear values below the knee (±1/255 after encoding); L7 in an HLG project an SDR
  picture's white stays 0.75 signal with the look at its defaults, and a shoulder of 0.3 rolls
  toward 1.0 signal, not 0.75; L8 an ST5 project renders byte-identical to the base's app.
- **Mutants (6):** Fresnel without F0 subtracted (L1); the light in the camera's frame (L3); the
  threshold not relative to reference white in HLG (L7); the shoulder's peak 1 in HLG (L7); the
  spill dropped (L5); exposure applied after the shoulder (L6).
- **Record:**
  - **The phase (2026-12-04), on `7b2c9fcc`, uncommitted; no toll.** §11 amended first (ST-4,
    ST-5, ST-7, ST-8, ST-13 "Amended at ST6", G-43 (a) a tenth key). Core: `model_stage.rs`'s
    `StageLight`, `StageBloom`, the five fields after `dof` (format 47, serde defaults, no
    migration), the look's `STAGE_*` ranges, `camera_is_neutral` (ST2's five keys, the
    `framing == 1.0` anchor kept) and `is_neutral` (that and brightness 1, exposure 0, shoulder 0,
    bloom strength 0); `stage_check.rs`'s `check_look` (`in_range` per key, `color_ok` for the
    colour) and `clamp_look`; `stage_camera.rs`'s `light_direction` and `light_sigma`;
    `recipe_stage.rs`'s `StageLook` and the level's last key `look`; one line in
    `recipe_stage_walk.rs`'s `level_entry` (and its import line); `films` reading
    `camera_is_neutral` at the shutter's times; `/video/stage/light/color` in `COLOR_POINTERS`;
    47 at its three sites. Swift: `StageLookProps.swift` (new); `StageProps`' five members and
    `StagePatch.look`; `RecipeStageLook` and its two parts; the decode's brightness, the light
    block (`lightUniforms`) at `buffer(2)` of the pinhole, each accumulated sample and the gathered
    pinhole; `StageBloomPipelines.swift` and `Compositor+StageBloom.swift` (new); the composite's
    bloom, gain, shoulder and spill with the level's own film block (`filmUniforms(level, camera:
    nil, …)`) at `buffer(1)`; `VideoPane+StageLook.swift` (new), registered after 3D Camera;
    `stageClause`'s look keys; three bloom fragments, `stageSheenWeight`, `stageSheen`,
    `stageBloomKept`, `stageShoulder` and `stageSpill` in `Compositor.metal`. `wc -l`:
    `model_stage.rs` 122 → 210, `stage_check.rs` 167 → 249, `stage_camera.rs` 137 → 163,
    `recipe_stage.rs` 178 → 237, `recipe_stage_walk.rs` 374 → 375, `recipe_stage_shutter.rs` 171 →
    173, `actions_color.rs` 107 → 109, `format_history.rs` 139 → 145; `StageProps.swift` 231 →
    261, `StageLookProps.swift` 0 → 186, `FrameRecipe+Stage.swift` 119 → 195,
    `StagePipelines.swift` 166 → 199, `StageBloomPipelines.swift` 0 → 54,
    `Compositor+Stage.swift` 255 → 307, `Compositor+StageBloom.swift` 0 → 120,
    `Compositor+StageDepth.swift` 188 → 194, `VideoPane+StageLook.swift` 0 → 107,
    `VideoPane+StageCamera.swift` 172 (one word), `ClipPane.swift` 297 → 301,
    `AgentCatalog+VideoPatch.swift` 312 → 323, `Compositor.metal` 3511 → 3731;
    `MetalRenderer.swift`, `InspectorBinding+Writes.swift`, `CanvasEditTarget.swift`,
    `TypedPatches.swift` and `patch.rs` untouched; `core/tests/stage_look.rs` 339 (10 tests),
    `schema_v47.rs` 154 (5 tests).
  - **Deviations.** (1) **No reference white or peak from the core.** The road map's "the
    reference white and peak per output" is not in the recipe: `stageWhite` (ST2's, in Swift)
    stays the one source and the peak is `1 ÷ stageWhite` (ST-7 as amended at ST6). (2) **The
    Fresnel angle** is the sample's camera AXIS against the card's normal, not the sample's ray,
    whose off-axis angle would light a head-on frame's corners (ST-4). (3) **ST-13's weight as
    amended**: `W = 0.04 × ramp + 0.96 × m⁵` over `1.8 × lobe + 0.04` (the reason in §11). The
    sheen's measured size on Release, L2 (b)'s centre over a black card at strength 1 with the
    light at the mirror direction: 30° code 77 (oracle 76.72, linear 0.0737), 45° code 79 (78.61,
    0.0774), 60° code 100 (100.51, 0.1288), beside `m⁵` alone 0.00004, 0.002 and 0.03; 10° code 55
    (54.58, 0.0377). (4) **`fresnel-keeps-f0` at L2**, not the road map's L1: L1's head-on skip
    never reaches the weight; its replacement (`float ramp = 1.0;`) reads 77 at 10° against the
    oracle's 54.58. (5) **The spill is held to the level's own clip rectangle and wipe** (`inside`,
    `wiped`, ST-13 as amended at ST6 (e)), L5 (b) and (c), mutant `spill-unclipped`. (6) **The
    spill is skipped exactly when it is 0** (`max(spill) > 0`), not in the spec's text: the round
    trip `encode(decode(R) + 0)` is not the identity under the transfer, and would move the grey
    backdrop's 127.5 boundary; with it, L4 (b), L5 (b) and (c) are byte-equal. (7) **L4 (b) and L7
    (c) are unlit** (`light: {strength: 0}`): the default light's environment term lifts a tilted
    white card to about 1.0016 reference whites, above threshold 1, so its knee keeps a few
    millionths and the spill's round trip could flip a backdrop byte; the claim (brightness 1,
    threshold 1 does not bloom) is about the picture's white, not the sheen. (8) **Two row labels
    shortened** to fit the inspector's 80 pt label column (the capture's layout check flagged a
    truncation): "Screen Brightness" is "Brightness" and "Bloom Threshold" is "Threshold"; the
    Exposure row is "Exposure (EV)" with no unit, as "0.00 EV" was cut in the field. (9) **The
    earlier row the default light moves is D5 alone** (its fringe bound measured 5.00/255 lit), now
    with `UNLIT` merged into its stage and its bound unchanged; every other ST1–ST5 row passed
    unchanged under the default light. (10) L5 (b) and (c) run at brightness 8 so the halo reaches
    the nest box's edge (53 px from the card at framing 1.5 and scale 0.5); L5 (a) keeps the road
    map's brightness 2. (11) `stage_model.rs`'s key-order pin searches from the `"stage"` key, as
    `video.color` has its own `brightness`.
  - **Checks.** `cargo test --release --test stage_look --test schema_v47` 10 + 5; `--test
    stage_model --test stage_recipe --test stage_focus --test stage_blur --test stage_nest --test
    stage_transitions --test schema_v45 --test schema_v46 --test action_colours --test
    smooth_curve` 7 + 6 + 11 + 12 + 7 + 5 + 5 + 4 + 10 + 11 green (only the full-text and key-list
    pins edited); fmt and `make lint` clean; `make typecheck` 0 errors and the 4 baseline warnings;
    the probe's typecheck clean; `mutant_anchors.py` PASS (2325 anchors once); `spec_index_proof.py`
    1410/1410; `docs_site_proof.py` 0 problems; `ai_docs_r2c_proof.py --only T1,T2,T3` 3/3. Debug,
    `--only L1,L2,L3,L4,L5,L6,L7,U9,U10,Z1` 10/10. `make gate` PASS (names 2 s, typecheck 9 s, fmt
    4 s, lint 1 s, test 372 s — `assistant_lane_proof.py` B1's body bound held with `set_video`'s
    longer description — app 251 s; 640 s). Release, `RC_PROOF_APP=release python3
    tools/proof/stage3d_proof.py` 58/58: L1 byte-equal both methods; L2 (a) centre 5, 21, 58, 88
    toward the mirror view (tilt −35.40, turn −45.28), (b) as above; L3 1240 columns within 2/255,
    the brightest at 311 and 547; L4 (a), (b) byte-equal; L5 (a) +25.00/255, (b) 0 of 172 800
    pixels outside the box differ, beside the card 128 → 255, (c) 0 of 113 040 in the removed half,
    36 462 changed in the kept; L6 (a) 187.51 against 187.52/255, (b) 242.18 against 242.21/255;
    L7 (a) 0.74951, (b) 0.99902 against 0.99952, (c) byte-equal; L8 the base `7b2c9fcc`'s package
    with the look's defaults, its three frames byte-equal; U9 [7, 6, 5, 4, 1]; U10 every write as
    stated; D5 0.53/255 unlit; SM6, D1, D8 against the base `7b2c9fcc` as before; every ST1–ST5
    row as before; Z1 empty. `RC_PROOF_APP=release python3 tools/proof/screens.py --only
    05m-clip-3d-look` 6/6, no layout problem. Mutants, each run once, all CAUGHT (exit 1):
    `neutral-ignores-look`, `light-color-not-oklab` on their `stage_look` tests;
    `fresnel-keeps-f0` (L2 (b) 10°: 77 against 54.58), `light-in-camera-frame` (L3: 985 columns
    off, the brightest at 0 and 310), `threshold-not-over-white` (L7 (c) not byte-equal),
    `shoulder-peak-one` (L7 (b) 0.75), `spill-dropped` (L5 (a) +0.00, (b), (c)),
    `exposure-after-shoulder` (L6 (b) 254.88 against 242.21), `knee-straddles-threshold` (L4 (b)
    not byte-equal), `spill-unclipped` (L5 (b) 5602 pixels outside the box differ), each on a
    mutant app. Re-run because their anchor lines' functions changed, all CAUGHT:
    `neutral-ignores-framing`, `neutral-instant-only`, `no-decode-encode` (F7 (b) 128.00).
  - **Owed.** S3D-6 and S3D-7 in `docs/manual-checks.md`.

### ST7 — aim on the canvas

- **What a person gets:** Clip ▸ Aim 3D Camera and the section's Aim on Canvas: drag a region to
  aim the camera at it, ⌥-click to put the focus there, each an action at the playhead with
  curve `smooth`; the filmed clip's box drawn and hit-tested as the card's outline; Zoom to
  Region disabled on a filmed clip.
- **Tolls first:** only if ST7 must share `CanvasRegionView` or change the region session (the
  table's rows).
- **Core:** `add_camera_action` in new `edit_stage.rs` (the row in `edit.rs`'s table, its
  arguments in `op_table.rs`; the inverse through the camera at `at`; `fit`; `focus`; `region:
  null` back to flat); `core/tests/stage_aim.rs` (an un-projection oracle).
- **Swift:** `ReelOps.swift`'s builder; `EditorViewController+StageAim.swift` (the mode, modelled
  on Zoom to Region, with its own hint); the outline's draw and hit-test in a new file, wired into
  `PreviewCanvasView.swift` by one line each; the menu item and its validator; Zoom to Region's
  validator and key refusing a filmed clip.
- **MCP:** the `add_camera_action` op tool (the 126th product tool, and every place that counts
  them).
- **Docs:** `film-in-3d.mdx`'s aiming; `motion/zoom-to-region.mdx`; `mcp/tools-animation.mdx`;
  `reference/clip-menu.mdx`, `reference/menus.mdx`, `features.json`; spec §4.2, §6c, §9; S3D-9;
  `designs/screens/04d-editor-3d-aim.md`.
- **Proof rows:** A1 on a neutral filmed clip, a region drawn and the action's end rendered: the
  region's corner markers land at the frame's edges (±2 px); A2 on an already tilted view, the
  marker under the region's centre lands at the frame's centre at the action's end (±1 px); A3 an
  ⌥-click's point has the smallest blur on the frame (ST4's D2 measure at that pixel); A4 the
  canvas box of a filmed clip is the outline (a probe over the overlay's hit-test, or
  `snapshot_ui`'s layout dump); A5 Zoom to Region refused on a filmed clip; A6 the MCP call and
  the gesture produce the same project JSON; A7 Clip ▸ Aim 3D Camera's validation (enabled for
  one filmed clip only).
- **Mutants (5):** the inverse through the base camera rather than the one at `at` (A2); fit and
  fill swapped (A1); framing not multiplied by the current framing (A2); the focus point in
  pixels rather than fractions (A3); the outline's corner order reversed (A4).
- **Record:**
  - **The phase (2026-12-05), on `eeaf4530`, uncommitted; no toll** (every capped file took a
    line-neutral or shrinking edit, new code in new files). §11 amended first (ST-7, ST-9, ST-13
    (e), ST-15 "Amended at ST7"). Core: `edit_stage.rs` (new: `add_camera_action`,
    `DEFAULT_CAMERA_CURVE` `smooth`, the end patch as `add_zoom_action` writes its own);
    `stage_camera.rs`'s `unproject`, `card_point`, `depth`, `project` `pub(crate)`;
    `recipe_stage_outline.rs` (new: `level_outline`, an inner level's outline carried through
    each outer `frame` and camera; an outermost level's bit for bit ST2's); `recipe_stage_walk.rs`'s
    `outline:` one call and `walk_clip` `pub(crate)`; `Op::AddCameraAction` and its table row,
    `op_rows.rs`'s row, `OP_COUNT` 71, `scope.rs`'s `None` arm (fifty-nine), `check_region`
    `pub(crate)`. Swift: `CanvasLayerBox`'s `filmed`, `quad`, `takesHandles` and both recipe
    builders; `CanvasLayerBox+Outline.swift` (new: `CardProjection`, `RecipeStage.projection`,
    `FrameRecipe.outerStage/innerStage`, `containerCorners`, `canvasQuadContains`,
    `filmedRefusal`); the four line-neutral `PreviewCanvasView.swift` reads of `takesHandles` and
    `!box.filmed`; `primaryRefusesCrop`, `obscureBox`, Show Subjects; `refusesHeld` asking
    `filmedRefusal` first; `EditorViewController+StageAim.swift` and `StageAimView.swift` (new);
    Zoom to Region's and Place on Canvas's refusal; `endCanvasModes` one sweep; `syncStageAim` in
    `refreshCanvas` and `canvasPlayheadMoved`; Clip ▸ Aim 3D Camera, its validator arm and
    `UIMenuTable` row; the 3D Camera section's Aim on Canvas; the `add_camera_action` op tool
    (the 126th), handler, dispatch line and `AssistantPrompt` entry; `ReelOps`' two factories.
    Nits: ST-13 (e)'s exact-zero skip recorded; brightness's sentence in `stageClause`,
    `film-in-3d.mdx` and `tools-set-video.mdx` (whites pass white, clip in SDR unless the shoulder
    rolls them, glow under bloom); `StageProps.swift`'s header rewrapped; `Curve.laneCases`,
    `Curve.transitionCases(stored:)`, the Transition section's list from the stored curve, and the
    lane's `curveChoices` rebuilt by `refresh()`. `wc -l`: `stage_camera.rs` 163 → 217,
    `recipe_stage_walk.rs` 375 → 370, `recipe_stage.rs` 237 → 239, `edit_stage.rs` 0 → 193,
    `recipe_stage_outline.rs` 0 → 98, `edit_zoom.rs` 522 (one word), `scope.rs` 428 → 429,
    `op_table.rs` 272 → 273, `op_rows.rs` 164 → 167, `lib.rs` 233 → 235; `CanvasLayerBox.swift`
    267 → 306, `CanvasLayerBox+Outline.swift` 0 → 124, `StageAimView.swift` 0 → 172,
    `EditorViewController+StageAim.swift` 0 → 151, `PreviewCanvasView.swift` 1084 (line-neutral),
    `PreviewCanvasView+Keys.swift` 88 → 90, `PreviewCanvasView+Obscure.swift` 148,
    `SubjectsOverlay.swift` 251, `CanvasEditTarget.swift` 394, `EditorViewController+ZoomRegion.swift`
    433 (line-neutral), `EditorViewController+Eyedropper.swift` 423 → 421,
    `EditorViewController+Canvas.swift` 185 → 190, `EditorViewController+Stage.swift` 46 → 48,
    `AppDelegate+Menus.swift` 542 → 544, `UIMenuTable.swift` 150 → 151,
    `VideoPane+StageCamera.swift` 172 → 180, `AgentCatalog+Actions.swift` 221 → 248,
    `AgentServer+Actions.swift` 301 → 327, `AgentServer.swift` 813 → 814 (the dispatch line),
    `AssistantPrompt.swift` 192, `ActionLaneView.swift` 381 → 396, `ActionLaneDecor.swift` 164 →
    170, `VideoPane+Transition.swift` 130 → 131, `ClipSnapshot.swift` 289 → 295,
    `AgentCatalog+VideoPatch.swift` 323 → 324, `StageProps.swift` 261, `FrameRecipe+Stage.swift`
    195 → 196; `core/tests/stage_aim.rs` (12 tests), `stage_nest.rs` 7 → 9 tests.
  - **Deviations.** (1) **The box is the clip's rectangle on the card, not the card's outline**
    (the road map's line): the outline is the whole container's, so a small filmed clip would
    take every press (ST-15 as amended at ST7 (d)). (2) **Zoom to Region refuses in a sentence**
    rather than being disabled, and Place on Canvas likewise (ST-15 (e)). (3) **The framing is
    `share × depth(P) ÷ (card width × lens ÷ 36)`**, not "the current framing times its share",
    which it equals only centred on the target (ST-15 (b)); the road map's `framing not multiplied
    by the current framing` mutant is `aim-framing-from-target` (the target's distance for P's
    depth). (4) **Mutants are eleven, not five**: the road map's corner-order mutant is replaced by
    the two box rules (`filmed-box-flat-hit`, `filmed-box-whole-card`), and the review added
    `aim-sync-refresh-only`, `aim-not-smooth`, `inner-outline-own-camera`,
    `zoom-region-on-filmed` and `lane-curves-built-once`; the five road map mutants that test
    numbers are core mutants on `stage_aim.rs`. (5) **`screens.py`'s `VIEW_SELECTORS` takes
    `aimStageCamera:`** so 04d may perform Clip ▸ Aim 3D Camera (a `none` item that persists
    nothing); `stage_aim` is `stage` built at its own path. (6) **`op_nullability.rs`'s two pins**
    (110 optional arguments, 102 not plain) moved with the new row. (7) **ST7's app rows run on a
    second launch** (`instance-aim.log`): on the first, after the whole run's seventy-odd
    documents, A2 or A3 timed out at 600 s in all three whole Release runs (A3 in two, A2 (b)'s
    document creation and A3 in the third), while A1–A3 passed alone, after L1–L7, after every
    row but the four base rows, and after D1, D8 and L8 with the base app built. A residue of
    the instance, not of this phase's code; filed as #642.
  - **Checks.** `cargo test --release --test stage_aim --test stage_nest --test stage_camera
    --test stage_recipe` 12 + 9 + 3 + 6; `--test op_table --test op_schemas --test op_names
    --test op_nullability --test op_ticks --test scope --test edit_tests` green (pins moved);
    fmt and `make lint` clean; `make typecheck` 0 errors and the 4 baseline warnings;
    `editor_dedup_probe.py` capture before and compare after the sweep 8/8, records byte-equal;
    `inventory.py --check` 5/5; `mutant_anchors.py` PASS (2339 mutants); `spec_index_proof.py`
    PASS; `docs_site_proof.py` 0 problems; `ai_docs_r2c_proof.py --only T1,T2,T3` PASS. Debug,
    `--only Z1,A1,…,A7,U11,U12` 10/10. `make gate` PASS (names 2 s, typecheck 9 s, fmt 4 s, lint
    1 s, test 342 s, app 239 s; 599 s). Release: `stage3d_proof.py` whole, three runs, 66/67,
    66/67 and 65/67 — every ST1–ST6 row and A1, A4–A7, U11, U12 passing each time, A2/A3 the
    timeouts above; then, on the final instrument (A1–A3 on their own launch), `--only
    Z1,A1,A2,A3,A4,A5,A6,A7,U11,U12` 10/10: A1 the four corner markers 20 px at the frame's
    corners, the fill markers (311, 0, 328, 17) and (311, 342, 328, 359), curve `smooth`; A2 (a)
    the dot at (320.00, 180.00), (b) 19 px → 47 px against 47.5; A3 1.81 px at f/1.4 against 1.81
    at f/22. `op_argument_proof.py` 206/206 (exactly 126 product tools, 71 ops),
    `op_catalog_proof.py` 23/23, `v2_menu.py --only H` 5/5, the instance's `Frame Job: ` grep
    empty. `RC_PROOF_APP=release screens.py --only 04d-editor-3d-aim,05l-clip-3d-camera,
    05m-clip-3d-look` 8/8, no layout problem (05l's prose moved one row for the new button).
    Mutants, each once, all CAUGHT (exit 1): `aim-base-camera`, `aim-fit-fill-swapped`,
    `aim-framing-from-target`, `aim-focus-pixels`, `aim-not-smooth` on `stage_aim`,
    `inner-outline-own-camera` on `stage_nest`; `filmed-box-flat-hit` (A4 (a): the flat point hit
    the clip), `filmed-box-whole-card` (A4 (b): corners on the outline, the back clip's point hit
    the front), `zoom-region-on-filmed` and `aim-sync-refresh-only` (A5), `lane-curves-built-once`
    (U11: five after a speed), each a probe from a mutated tree. The review then ran the final
    instrument whole on Release once: `stage3d_proof.py` 67/67, exit 0, Z1 empty on both
    instances.
  - **Owed.** S3D-9 in `docs/manual-checks.md`; #642 for the instance that stops answering
    late in a whole `stage3d_proof.py` run (deviation 7).

### ST8 — the close

- **Scope:** condense this file into `designs/adr/stage-3d.md` (an existing ADR is the template),
  file each unfinished item as a GitHub issue with `ai-drafted` and `low-priority` (reviewed
  against the tree first), `git mv` this file into `archive/` with its `archive/INDEX.md` row,
  and point root `CLAUDE.md`'s "Where to look" at the ADR. Candidates already known: "Later
  rounds" below.
- **Verification:** `spec_index_proof.py`, `name_residue.py`, `docs_site_proof.py`; `make gate`.
- **Record:**
  - **The close (2026-12-05), on `10af03d3`, uncommitted; no toll, no new §11 decision.** Six
    issues filed, each `ai-drafted` and `low-priority`, none duplicating an open one (`gh issue
    list --state all --search` for each found none): the five "Later rounds" below, each with
    `enhancement` and reviewed against the tree — #643 the reference's subpixel display-pixels
    mask and cursor macro look, #644 more than one card in one level, a floor and shadows cast
    by the card, #645 a card seen from behind (`model_stage.rs`'s `STAGE_ANGLE_MAX` 85), #646
    blend modes on a nest clip filmed in 3D (`edit_props.rs`'s `check_blend`), #647 a preview
    that draws fewer lens samples while playing (`Compositor+StageDepth.swift`'s
    `stageSamples`) — and #648, `assistant_lane_proof.py` L3's one "B frontmost false" in ST1's
    fix-pass gate (host window ordering suspected, not reproduced). #642 stays as filed. ST7's
    review nits: (a) `CanvasLayerBox.bounds` answers `.null` for a filmed box with no `quad`
    (drawn and hit nowhere, ST-15 as amended at ST7 (d)), whose infinite edges
    `CanvasSnapper.tick` maps to 0, a landmark already, so snapping offers nothing for it
    (`CanvasSnapper.candidates`, `CanvasSessions.swift` and `PreviewCanvasView.swift`
    untouched); (b) `VideoPane.structureSignature`'s transition part carries whether the stored
    curve is `smooth` (one line, line-neutral at 423), so the Transition section's Curve list is
    rebuilt when the stored curve becomes or stops being `smooth` — ST1's owed "a hand-written
    smooth transition shows Linear" closed with it, the Speed half having closed at ST7 (U11);
    (c) and 6: `core/tests/stage_aim.rs` 406 → 258 and `stage_nest.rs` 564 → 361 by pure moves of
    every non-test item into `core/tests/common/stage_aim_fixture.rs` (154) and
    `stage_nest_fixture.rs` (209), included by `#[path]` beside `mod common;`, `pub` added and
    nothing else; the twelve and nine tests unchanged in name, body and order (checked chunk by
    chunk against `10af03d3`). Proof: `stage3d_probe.swift`'s U13 (A4 (b)'s quarter clip with its
    quad taken away: null bounds, exactly the canvas landmarks; CONTROL with the quad, its
    edges) and U14 (a hand-written package whose transition curve is `smooth`: five titles with
    Smooth last and shown; the signature moves at `linear`; four after the rebuild — the popup's
    shown title read by drawing it beside a popup made with each index, since its `read` closure
    called through reflection answered 6930127688 on the first run); `stage3d_proof.py`'s
    `PROBE_ROWS`, `VIDEO_PANE_SWIFT` and mutants `nil-quad-bounds-flat` (U13) and
    `transition-curves-built-once` (U14).
  - **`swift_build.py`'s stale core** (item 8). The defect: the key hashes the staticlib's
    bytes, so a reuse is sound, but `build()` links whatever
    `core/target/release/libframejob_core.a` holds, and `cargo test --release` rebuilds the core
    in `target/release/deps/` without refreshing that copy — ST4's cache manifests of 2026-12-04
    keyed the library as ST3's bytes (`7d5265a0…`) at 19:59, 20:07 and 20:09 and as the new
    (`385c0889…`) from 20:38. Observed with `ls -liT`: before, the `.a` inode 759693189 at
    00:53:59, `deps/libframejob_core-b185b3dd601c30c3.a` 759063486 at 00:53:59, the dep-info
    `.d` at 03:19:42; after `touch core/src/lib.rs` and `cargo test --release --test stage_aim`
    (`Compiling framejob-core`), the deps `.a` a new inode at 03:57:59 and the `.a` still
    759693189 at 00:53:59, the `.d` unchanged; after `make rust` (`Finished` in 0.05 s, nothing
    compiled) the `.a` a fresh copy (inode 759720164) keeping the deps file's 03:57:59 and the
    `.d` rewritten at 03:58:05; after a comment appended to `core/Cargo.toml` and `make rust`
    (0.03 s, nothing compiled) the `.a` copied again (759720187) with its mtime still 03:57:59,
    the manifest at 03:58:14 (then `git checkout core/Cargo.toml`). So a manifest counted
    against the `.a` could never be cleared, and the `.d`'s own mtime moves on every build. The
    fix: `build()`, linking the default library, raises `SwiftBuildFailed` before the key when
    `stale_library` finds an input newer than it — the prerequisites of the dep-info
    `core/target/release/libframejob_core.d` (every file cargo compiled into the core and
    `graphic`, the three `include_str!` `.js` files with the `*.rs`, no manifest or lock) and
    every `*.rs` under `graphic/vendor/tiny-skia/src` (`VENDOR_INPUTS`); the sentence names the
    library, the newest input, its time and `make rust`. On the tree: 265 inputs, None; after
    `touch core/src/lib.rs` the refusal naming `core/src/lib.rs`; after `make rust` None again.
    An explicit other `library=` is not checked. Selftest rows S0 (CONTROL) a library newer than
    every input, S1 a listed `.rs` newer, S2 a listed `.js` newer (its dep-info path written
    with a `\ ` escape), S3 a `Cargo.toml` and an unlisted vendored example newer (not counted),
    S4 `build()` raising that sentence with no log, entry or binary.
  - **Documents.** `designs/adr/stage-3d.md` (new); this record and the head's closing sentence;
    then this file moved unchanged to `archive/stage-3d.md` with its `archive/INDEX.md` row, and
    the live paths repointed: `designs/spec/11-decisions/stage-3d.md` line 7 (line count
    unchanged), `tools/proof/README.md`'s seven "recorded runs" lines,
    `tools/proof/stage3d_spike/README.md` and `stage3d_spike.py`'s docstring. Root `CLAUDE.md`'s
    "Where to look" gains the `stage-3d` entry and `make test`'s `swift_build.py --selftest`
    parenthesis the stale-core refusal; `app/CLAUDE.md`'s `CanvasLayerBox.swift` entry `bounds`;
    `tools/proof/README.md`'s swift_build section (the refusal, S0–S4) and a section "Road map
    "stage-3d" ST8". `wc -l`: `CanvasLayerBox.swift` 306 → 309, `VideoPane.swift` 423,
    `VideoPane+Transition.swift` 131 → 132, `swift_build.py` 494 → 607 (a proof instrument, held
    to no cap), `stage3d_probe.swift` 1258 → 1412.
  - **Checks.** `cargo test --release --test stage_aim --test stage_nest` 12 + 9 green; `cargo
    fmt --check` in `core/` and `make lint` clean; `make typecheck` 0 errors and the 4 baseline
    warnings; `swift_build.py typecheck tools/proof/stage3d_probe.swift` clean;
    `swift_build.py --selftest` 15/15 (K0, K1, S0–S4, B1–B6, G0, G1); the hand mutant
    `stale-library-ignored` (`stale_library` answering None) failed S1, S2 and S4, 12/15, exit 1,
    and was restored byte for byte. Debug probe, `stage3d_proof.py --only
    A4,U11,U12,U13,U14` 5/5. Mutants, each once, both CAUGHT (exit 1): `nil-quad-bounds-flat`
    (U13: no quad, bounds (480, 270, 160, 90) and candidates [0, 213, 320, 427, 480, 560, 640] /
    [0, 120, 180, 240, 270, 315, 360] against the landmarks) and `transition-curves-built-once`
    (U14: the signature unchanged at `linear`). `mutant_anchors.py` PASS (2341 mutants, 2338
    anchors exactly once); the document checks (`spec_index_proof.py`, `docs_site_proof.py`,
    `name_residue.py`, `git grep -n "designs/stage-3d.md"` printing only the archived file's own
    lines) after the move. The close's final checks — `make gate`, and on its Release build
    `RC_PROOF_APP=release python3 tools/proof/stage3d_proof.py --only
    Z1,A1,A2,A3,A4,U11,U12,U13,U14` — ran after this record was written: `make gate` PASS (names
    2 s, typecheck 8 s, fmt 4 s, lint 9 s, test 288 s, app 223 s; 535 s), the Release run 9/9 with
    Z1's `Frame Job: ` grep empty on both instance logs. The review passed with two nits; the
    one on `VENDOR_INPUTS`' comment was answered (all 45 files under tiny-skia's `src` are in
    its own dep-info, so the claim holds today and the comment says what a left-out file would
    do).
  - **Owed.** S3D-1…S3D-10 in `docs/manual-checks.md`, the owner's; #642–#648 open.

## Later rounds (not built)

- The subpixel "display pixels" mask and the cursor macro look of the reference.
- More than one card in one level, a floor, and shadows cast by the card.
- A card that can be seen from behind (an orbit past ±85°).
- Blend modes on a nest clip filmed in 3D (`check_blend` still refuses them on every nest clip).
- A preview that draws fewer samples while playing and the full count when paused.
