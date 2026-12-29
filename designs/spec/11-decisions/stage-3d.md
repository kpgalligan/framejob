# Spec §11 — decisions: 3D on a clip (road map "stage-3d", from 2026-12-04)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

These were recorded at ST0, before any product code, from the owner's answers of 2026-12-04
(`archive/stage-3d.md`, "The owner's decisions") and the road map's design. The look spike that
preceded them (`tools/proof/stage3d_spike/`, ST0's record) is a look reference and judges by no
entry here. ST-1 and the parts of ST-4, ST-11 and ST-13 marked as the owner's are the owner's
words; the rest are the road map's answers, which the owner may change before the phase that
builds them, and which bind once it has.

- **ST-1 — 3D on a clip, by the owner (2026-12-04): any clip that draws a picture, a nest clip
  included, can be filmed in 3D through a group among its video props, animated by its own
  actions; several tracks are filmed together by nesting them first; there is no new track
  kind.** The owner saw the look spike ("pretty good") and chose this over a 3D track. Depth of
  field's method, the lens opening (an f-number) and bloom are PARAMETERS a person sets, not one
  fixed choice (the owner). The road map is built straight through: every phase back to back,
  each gated, committed and fast-forwarded into main, with no stop between phases and no push
  (not asked). Each phase is one litecode run in `~/.claude/litecode/framejob/stage-3d-<phase>/`
  on the worktree `framejob-stage3d`, branch `stage-3d`. Format numbers in the road map are
  provisional (written "44p"): each bump takes main's next number when its phase lands. Risk
  accepted: a road map built with no stop has no owner verdict between phases; the owner's
  checks are the `S3D-` rows of `docs/manual-checks.md`, run after.
- **ST-2 — The camera is aimed at the picture, not placed in space (the owner's acceptance of the
  recommendation).** A camera is a target (a point on the card), an angle (tilt, turn, roll), a
  framing (how much of the card the frame spans at the target) and a lens (a focal length). The
  distance is derived, `d = framing × card width × lens ÷ 36 mm`, so a lens change at a fixed
  framing keeps the subject's size and changes only the perspective. The eye sits at the target
  plus `d·(cos tilt · sin turn, sin tilt, cos tilt · cos turn)` in the card's frame (+X the
  picture's right, +Y its up, +Z toward a head-on camera); tilt above 0 puts the camera above
  the picture looking down, turn above 0 puts it to the picture's right, and roll above 0 turns
  the picture clockwise on screen, the sign of `video.rotation`. Tilt and turn are each held to
  ±85°, so the camera is always in front of the card (a card has no back); roll is ±180°.
  Angles interpolate as plain numbers, key to key, with no shortest-way wrapping and no
  quaternion: what a person keyed is what moves, and every key goes through the one generic
  `lerp` (§5.4). Focus follows the target unless a focus point is set; a rack focus is an action.
  **Amended at ST2** (road map "stage-3d", before the code): the camera's basis is
  `right0 = (cos turn, 0, −sin turn)`, `up0 = (−sin tilt · sin turn, cos tilt, −sin tilt · cos
  turn)`, then `right = cos roll · right0 + sin roll · up0` and `up = cos roll · up0 − sin roll ·
  right0`; forward is `−o` and the focus distance `d`. A card point P films to `(fx, fy) = (lens ÷
  36) · ((P − eye)·right, (P − eye)·up) ÷ ((P − eye)·forward)` frame widths, the container pixel
  `(w · (0.5 + fx), h/2 − w · fy)`.
- **ST-3 — The card is the clip's layer as it is drawn flat, on a transparent surface the size
  of the canvas the clip is placed in; the camera films that card.** The surface is the clip's
  container canvas — the project's, or a flat nest's own canvas for a clip inside one — holding
  the clip's layer (a nest clip's layers, ST-14) exactly as the flat frame draws it, with every
  2D key keeping its meaning on the card: `x`, `y`, `scale`, `rotation`, crop, corner radius,
  motion presets, zoom actions, Follow Subject's reframing, shadow, reflection, spotlight, hidden
  regions, cutout, the cursor and the clip's own 2D motion blur. The camera then films the card
  head-on by default. Chosen over the clip's own pixels (its cropped, graded source before
  placement) for four reasons the code gives: a nest clip has no picture of its own (nests are
  flattened, `core/src/recipe.rs:16-22`); no graded, unplaced picture exists to sample (grading
  runs in the placement fragment, `Compositor.metal:1713`); every 2D key and effect works on the
  card unchanged; and the flat default holds by construction (ST-4). Risk accepted: a macro
  shot reads the surface's pixels, not the source's, so the surface is drawn at twice the
  destination's size when the framing is below 0.75 (ST-10), and a detail finer than that is
  lost.
- **ST-4 — At the default a 3D clip looks exactly like its flat picture (the owner's rule): the
  recipe publishes no 3D level while the stage is neutral, so the frame is byte-identical to the
  same clip with 3D off.** Neutral is: target at the centre, framing 1, tilt, turn and roll 0,
  screen brightness 1, exposure 0, shoulder 0 and bloom strength 0, at the frame's instant and
  at every sub-frame time its shutter reads (ST-12). Lens, f-number, focus, the depth-of-field
  method and the light do not count: head-on a flat card is at one depth, so it is sharp at any
  f-number and any focus (owner's recommendation accepted), every lens gives the same picture at
  framing 1, and the light adds exactly nothing head-on (ST-13). Leaving neutral draws the filmed
  path, which samples the surface with no sub-pixel jitter (ST-8), so its first frame is within
  ±1/255 of the flat one. The one visible step is ST-14's isolation: a nest whose inner layers
  blend with what is behind the nest blends inside the card once the level is drawn.
  Leaving neutral on a nest clip (ST3) shows ST-14's isolation: its inner layers' blends and
  the nest's opacity, which met what was behind the nest while flat, apply inside the card and to
  it.
  **Amended at ST2:** neutral is `f64` equality, at the frame's instant, on ST2's five keys: the
  target's two numbers 0, framing 1, tilt, turn and roll 0 (the lens never counts). The shutter's
  times, brightness, exposure, shoulder and bloom join the rule with the phases that add them
  (ST5, ST6).
  **Amended at ST5** (road map "stage-3d", before the code): neutral is the instant AND, when
  ST-12's shutter applies (as amended at ST5, (a)), every sub-frame time it reads: a level whose
  stage is neutral at the instant but not at one of those times is filmed, so a move that starts
  inside the shutter blurs from its first frame. `films` (`recipe_stage_shutter.rs`) is the one
  answer for the levels and for a dissolve's routing.
  **Amended at ST6** (road map "stage-3d", before the code): `Stage::is_neutral` is ST2's five
  camera keys (`camera_is_neutral`) AND brightness 1, exposure 0, shoulder 0 and `bloom.strength`
  0, all exact `f64` equality. `films` reads `is_neutral` at the instant and `camera_is_neutral`
  at the shutter's sub-frame times: the look is the instant's (ST-7 as amended at ST6), so a look
  that moves only inside the shutter does not film the clip. The light (every key of it),
  `bloom.threshold`, the lens, the focus, the f-number and the method never count.
- **ST-5 — The group is `video.stage`, written only when set and then with every key; its
  presence and `dof` are the base's at every time; every number animates.** Keys, units, ranges
  and defaults (`set_video` refuses a value outside its range in the caller's own number, and an
  action's evaluated value is clamped, as every video key is):

  | Key | Unit | Range | Default | Phase |
  |---|---|---|---|---|
  | `target` `{x, y}` | fraction of the card's width / height from its centre, y down | −0.5…0.5 | `{0, 0}` | ST2 |
  | `framing` | fraction of the card's width the frame spans at the target | 0.05…4 | 1 | ST2 |
  | `tilt`, `turn` | degrees (ST-2) | −85…85 | 0 | ST2 |
  | `roll` | degrees | −180…180 | 0 | ST2 |
  | `lens` | mm on a 36 mm-wide sensor | 12…200 | 50 | ST2 |
  | `focus` | `null` (the target) or `{x, y}` as `target` | −0.5…0.5 | `null` | ST4 |
  | `f_number` | f-stop | 1…22 | 2.8 | ST4 |
  | `dof` | `accumulated` or `gathered` | — | `accumulated` | ST4 |
  | `light` `{around, height, softness, strength, color}` | degrees from above, clockwise seen from the front; degrees above the card's plane; 0…1; × ; RGBA | −180…180; 0…90; 0…1; 0…4; colour | 45, 35, 0.3, 1, white | ST6 |
  | `brightness` | the picture's light, × reference white | 0…8 | 1 | ST6 |
  | `bloom` `{strength, threshold}` | mix; reference whites | 0…1; 0…4 | 0, 1 | ST6 |
  | `exposure` | EV | −4…4 | 0 | ST6 |
  | `shoulder` | the fraction of the output's range rolled toward its peak | 0…1 | 0 | ST6 |

  The presence of `stage` and its `dof` are held to the base by the evaluator, as `cutout`'s
  presence and quality are (CO-20): a clip is filmed for its whole length, and the camera leaves
  flat through neutral keys. Every number interpolates; `light.color` blends in OKLab (G-43).
  An end patch's `focus` meeting `null` on the other side reads the `null` as that end's target,
  so a rack focus from "follows the target" to a point moves continuously — the precedent is
  `align_identity_curves` (GR-12). Target and focus are fractions, not pixels, so a canvas size
  change (Make Vertical Version) keeps the aim on the same part of the card. Each phase's keys
  land with the drawing that reads them, so the group is extended over three bumps (45p, 46p,
  47p), each with serde defaults and no migration; an older build refuses the newer file.
  **Amended at ST2:** the camera keys are format 45, the number main's next bump took. `off`
  refuses `video.stage` in its own sentence ("video.stage cannot be keyed off at an action's
  end; set_video {stage: null} removes it"). An action end's `stage` on a clip with no base stage
  does nothing: the evaluator removes the key, as the presence is the base's.
  **Amended at ST4** (road map "stage-3d", before the code): the lens keys are format 46, written
  after `lens` as `focus` (`null`, or `{x, y}`), `f_number` and `dof`. `set_action_end` refuses an
  end whose `video.stage` names `dof` ("video.stage.dof is not an animation target"), and the
  evaluator puts the base's `dof` back over a hand-written one. A `null` focus in an end patch is a
  removal, as every `null` there is (`edit_action_end.rs`'s `prune_removed`), so the op cannot key
  "follows the target": a rack back to the target is keyed by a point ON the target; a
  hand-written end whose focus is `null` aligns to that end's own target. A focus point naming one
  coordinate holds the other as 0, during an action as at rest: the evaluator completes it (the
  missing key as 0.0, what `StagePoint` decodes it to) on either side before it interpolates, then
  reads a `null` meeting a point as that side's target. A smooth action's neighbours' far states
  read a `null` focus as their own target when the action's pair holds a point. The inspector's
  `Follows Target` with an action selected over a clip whose BASE focus is a point keys the shown
  target as the point (one `set_action_end`, no base write), and the pop-up then reads `Point`;
  over a `null` base it is the end's removal of its own point.
  **Amended at ST6** (road map "stage-3d", before the code): the look's keys are format 47,
  written after `dof` in this order: `light` (`{around, height, softness, strength, color}`),
  `brightness`, `bloom` (`{strength, threshold}`), `exposure`, `shoulder`; `light` and `bloom` are
  always-present objects, each with serde defaults, and `{}` reads as their defaults. Each range
  is refused in `in_range`'s sentence under its own key (`video.stage.light.around` …
  `video.stage.bloom.threshold`, `video.stage.exposure`, `video.stage.shoulder`), `light.color`
  through `color_ok`; the evaluator's clamp puts a NaN back to each key's default and each
  colour channel into 0…1. `light.color` is the tenth colour key G-43 blends in OKLab
  (`/video/stage/light/color`); its alpha scales the light's strength.
- **ST-6 — The card has a fixed physical size: 320 mm across the container canvas's width, its
  height by the canvas's aspect; the sensor is 36 mm across the frame's width.** So an f-number
  blurs alike at any resolution and in preview and export (the owner's recommendation), and the
  spike's calibration carries over (its card was 317.5 mm). The aperture's diameter is
  `lens ÷ f_number`; the focus distance is the view depth of the focus point; the frame is the
  container canvas's shape, so the card fills it exactly at the neutral camera.
  **Amended at ST4** (road map "stage-3d", before the code): the focus distance is the focus
  point's view depth `(F − eye)·forward`, F the point on the card in mm (`[x · card width, −y ·
  card height, 0]`), floored at 1 mm (`STAGE_FOCUS_MIN_MM`); with no focus point it is ST-2's
  distance `d` itself, bit for bit.
- **ST-7 — Rust decides the camera; the recipe carries numbers Metal needs, in units free of
  resolution.** The camera maths is `core/src/stage_camera.rs` (pure functions of the evaluated
  `Stage` and the container's size); `core/src/recipe_stage.rs` answers the levels. Each recipe
  layer gains `stage` (the 31st key): `null`, or the ids of the 3D levels it is drawn into,
  outermost first. The recipe gains `stages`, the levels by id; a level is `{id, clip, level,
  size, frame, opacity, blend, transition, matte, card, focal, cameras, outline, …}`: `level` its
  container's nest depth (0 is the timeline), `size` the container canvas in pixels, `frame` the
  container's placement in the destination (`null` on the timeline), `card` its size in mm,
  `focal` the lens in frame widths (`lens ÷ 36`), `cameras` one entry per sub-frame time (one
  without blur), each `{eye, right, up, forward, focus}` in card millimetres, and `outline` the
  card's four corners in canvas pixels at the frame's instant (the canvas box and hit-test, ST-15).
  ST4 adds `aperture` and `dof`, ST6 the look's keys, each phase its own. A layer drawn into a
  level carries its placement relative to the level's container; the level's own opacity, blend,
  transition and matte cut apply once, when its filmed picture is composited. Ids are dense from
  0 in first-seen order, walking layers back to front.
  **Amended at ST2:** a level also carries `surface` (1, or 2 when the evaluated framing is below
  0.75, ST-10); its `matte` is a list of the matte groups cutting the filmed picture (`[]` for
  none); `transition` is `null` until ST3; `outline` is `null` when a corner is not in front of
  the camera; at ST2 each filmed instance is one level of one layer. The inverse (a canvas point to
  the card's plane) lands with its caller, ST7's `add_camera_action`.
  **Amended at ST3** (road map "stage-3d", before the code): an instance inside n nest clips has
  WALK-LEVELS 0…n, w < n the nest clip `inside[w]` and n its own clip, each in the container at
  depth w. Walk-level w is FILMED at t when that clip's base `video.stage` is present, its
  evaluated, clamped stage at its own clip time is not neutral, it is not an adjustment clip,
  and w is below the walk-level of the matte track the layer is drawn into, if any. The filmed
  walk-levels k₀ < … < k_m are the layer's CHAIN and its `stage` the chain's ids (`null` with
  none, and on every layer drawn into a matte); a level's key is the instance path's first
  k + 1 ids, and ids are dense from 0, first seen, layers back to front, each chain outermost
  first. Level i is composited in the space of level i − 1's card (the canvas for i = 0), and
  the layer is drawn in level m's; a card's canvas is the container its clip sits in. A level's
  entry is read from the first instance of its key, back to front, that is not drawn into a
  matte (a member's cut and routed lists stop at its matte); a level only matte members reach is
  listed, read from its first member, and never composited. `clip` is the level's clip (a nest
  level's nest clip); `level` is its walk-level k; `frame` is the placement of level i's
  container in the space of level i − 1's card, `null` when no nest clip is entered;
  `transition` is `null` or `{kind, progress, role, partner}`; a new `dissolves` after it counts
  the layer's routed dissolves at walk-levels ≤ k, which are mixed outside the level; `outline`
  is ST2's for level 0 and `null` for a level inside another until ST7. A `mattes` entry gains
  `stage`, the ids of its members' chain, after `mode`, only when that chain is not empty.
  **Amended at ST4** (road map "stage-3d", before the code): a level carries `aperture` and `dof`,
  both after `focal`. `aperture` is the lens opening's RADIUS in card mm, `lens ÷ (2 × f_number)`,
  and exactly 0 when tilt and turn are both exactly 0 — head-on every card point lies at one view
  depth, so the card is sharp at any f-number and any focus (ST-4) — whatever the roll; `dof` is
  `accumulated` or `gathered`. Swift films a level through the lens when `aperture` is above 0 and
  through ST2's pinhole otherwise, and derives neither number.
  **Amended at ST5** (road map "stage-3d", before the code): `cameras` is one entry `{eye, right,
  up, forward, focus}`, exactly as before, or sixteen entries `{eye, right, up, forward, focus,
  focal, aperture}`, each followed by `frame` (`{x, y, scale, rotation, clip_rect}`) only when the
  level's own `frame` is not `null` — the sub-frame cameras of ST-12 as amended at ST5. The level's
  own `focal`, `aperture`, `frame`, `opacity` and `outline` stay the instant's. `surface` is 2 when
  the smallest framing over the listed cameras (or the instant, with one) is below 0.75. A level is
  filmed through the lens when `aperture` is above 0 or it lists more than one camera.
  **Amended at ST6** (road map "stage-3d", before the code): every level carries `look`, its last
  key, after `outline`: `{"light": {"direction": [x, y, z], "sigma": r, "strength": s, "color":
  [r, g, b, a]}, "brightness": b, "bloom": {"strength": s, "threshold": t}, "gain": g,
  "shoulder": k}`. `direction` is the unit vector toward the light in the card's frame, `(cos
  height · sin around, cos height · cos around, sin height)`; `sigma` the lobe's width in
  radians, `max(0.5°, 40° × softness)`; `gain` `2^exposure`; the rest the stage's own numbers.
  The look is the instant's, also on a level listing sixteen cameras, and Swift derives none of
  its numbers. The core publishes no reference white and no peak: `stageWhite` (ST2's, in Swift)
  stays the one source of reference white, and the peak is `1 ÷ stageWhite` reference whites (1
  in SDR, about 3.78 in HLG).
  **Amended at ST7** (road map "stage-3d", before the code): a level inside another carries
  `outline` too: its card's corners through its own camera, then, level by level outward, through
  that level's `frame` into the outer card's pixels and through the outer camera, last through
  the outermost `frame` to the canvas; `null` when a corner is not in front of a camera on the
  way. Clip rectangles do not clip it. Its reader is the canvas box of a layer drawn into it
  (ST-15 as amended at ST7 (d)). An outermost level's `outline` is ST2's, bit for bit.
- **ST-8 — The pass: a level is drawn as a run of layers, like a routed dissolve's half, onto a
  surface of its own; filmed in linear light relative to reference white; composited as one
  picture.** In `encodeLayers`, a run of layers sharing a level id at that depth is drawn through
  `drawLayer` onto a cleared, mipmapped `rgba16Float` surface (its own pool: `MattePool` targets
  have neither mips nor `.shaderWrite`, `Compositor+Matte.swift:177`), the surface's mips are
  made, and the level is filmed into a destination-sized target: per pixel, rays from the lens
  through the focal plane meet the card's plane analytically (one plane, no depth buffer), each
  maps to the surface's uv and is sampled trilinearly with anisotropy; the card's outline is the
  surface's edge (transparent border). There is no sub-pixel jitter: antialiasing comes from the
  surface's mips, so head-on the samples land on texel centres. The pass decodes the surface to
  scene light (the sRGB EOTF in SDR, HLG's inverse OETF in HLG, none when `canvas.blending` is
  linear, HD-16), divides by reference white (1 in SDR, about 0.265 in HLG), works unclamped in
  its own targets, then re-encodes, clamps to the working range (PR-1) and premultiplies. Its
  composite uses the level's opacity, blend mode and matte cut, as the motion-blur composite
  lays its average (`framejob_motion_blur_fragment`). A level's dissolve and stage entries are
  walked outermost first by `level`; at one depth the dissolve is outside the stage (the
  transition is between clips, the 3D the clip's own look).
  **Amended at ST2:** the decode is a pass of its own, from the drawn surface into a second,
  mipmapped `rgba16Float` surface, so the mips and the film's filtering average light, not code
  values; each of the decode's and the film's outputs is rounded to the half it is stored as, to
  nearest (a render target's own conversion truncates, which lost the last step of an HLG white).
  All three fragments (decode, film, composite) live in `Compositor.metal`: `MetalRenderer.init?`
  guards on every pipeline, and the proofs' probe builders make `default.metallib` from
  `Compositor.metal` alone, so a second shader file would leave each probe without a renderer.
  So there is no `Stage.metal`, no header check (§4 of the road map) and no `ShaderTransfer.h`.
  **Amended at ST3** (road map "stage-3d", before the code): at a layer's dissolve depth d and
  stage depth s, its next level L is `stage[s]`; while d is below L's `dissolves` the routed
  dissolve is drawn first, as before, and otherwise the contiguous run of layers sharing
  `stage[s]` is drawn onto L's card (`encodeLayers` at stage depth s + 1 over the card's canvas)
  and filmed. A dissolve's halves are taken at the size of the pass they lie in. A push or slide
  moves the filmed picture by `direction × canvas size × (incoming ? p − 1 : p)` (a slide's
  incoming half only), taken off the canvas pixel after the clip rectangle's test and before the
  inverse placement, so nothing is resampled; a wipe's edge is measured in the film pass, where
  the container pixel exists, in the container's own box (the pass when `frame` is `null`, the
  nest's box otherwise), so it meets a flat partner's edge; a fade is applied at the composite
  to the straight encoded colour before premultiplying, as the layer stage fades. A matte group
  whose entry names a card draws its members over that card's canvas into a pool composite;
  coverages are sampled canvas-normalised, so they hold for a surface of any size. Risk
  accepted: on a doubled surface or a card of another shape than the destination the matte's
  edge is resampled, and a blurred-qualifier adjustment on such a card re-makes its selection
  pair.
  **Amended at ST6** (road map "stage-3d", before the code): the light is drawn per film or lens
  sample in the film fragments (all three draw sites), from a light block bound at `buffer(2)`;
  bloom is three more fragments in `Compositor.metal` (threshold, down, up) over half-size levels
  from the stage's own surface pool, guarded in `StagePipelines.init?`; the composite takes the
  bloom at `texture(2)` and the level's own film block at `buffer(1)` for the spill's clip and
  wipe tests (ST-13 as amended at ST6).
- **ST-9 — The smooth action curve: `smooth` passes through every key of a chain of abutting
  actions with no stop and no overshoot, on any key an action moves.** For an action whose
  `curve` is `smooth`, every number its state interpolates is a cubic Hermite from its start
  value P1 to its end value P2, with a tangent at each end. A NEIGHBOUR is an action on the same
  clip that ends exactly where this one starts (before) or starts exactly where it ends (after);
  an action with a gap on a side has no neighbour there. A key shared with a smooth neighbour
  takes the PCHIP (Fritsch–Butland) derivative from the slopes either side, measured in ticks so
  actions of different lengths join correctly (0 where the key is a peak, a trough or a hold); a
  key shared with a neighbour that is not smooth takes that neighbour's own velocity at the key
  (linear: its slope; ease_in at its end and ease_out at its start: twice its slope; the others:
  0), so the join has no kink; a key with no neighbour takes 0, so a chain starts and ends at
  rest. Each tangent is then limited to 0 when its sign differs from the segment's and to three
  times the segment's slope, so no segment passes a key. A lone smooth action is therefore
  exactly ease_in_out, and `ease()` reads `smooth` as smoothstep wherever no neighbours are
  known (a transition or Speed action in a hand-written file). The neighbours' values are the
  evaluated states at their far ends (each through `merge`, focus aligned, ST-5). Booleans,
  strings, enums, `null`s and mismatched types switch at the end, as under every curve; a list
  interpolates per index under the list rule; what blends by one progress number — colours in
  OKLab, curve blends, the qualifier's hue centre — takes the action's linear progress. A graphic
  clip's numeric props take the same Hermite. `set_transition` and `add_transition` refuse
  `smooth` ("smooth is an action's curve: a transition has no neighbouring keys"), and a Speed
  action refuses it ("a Speed action eases by linear, ease_in, ease_out or ease_in_out: its rate
  map is solved in closed form"), keeping `speed_map.rs`'s closed form. A split at a cut ends the
  chain there, as it ends an eased action. The action lane's Curve popup reads "Smooth"; the
  transition section's popup does not list it. Format 44p, no migration. Risk accepted: a key
  that is not a peak can still be passed through more slowly than a free spline would, because
  the limiter favours no overshoot over the smoothest speed.
  **Amended at ST1** (road map "stage-3d", before the code): (a) the transition door is
  `set_transition_style`, the one op that takes a transition's curve — `set_transition` and
  `add_transition` take none, so they have nothing to refuse; it refuses after its no-key identity.
  (b) The sentence reads "smooth is an action's curve: a transition has no neighboring keys",
  because spec §11 #526 holds a core string literal to the American spelling. (c) The Speed doors
  are three, each answering the sentence above as `SMOOTH_SPEED_REFUSAL`: `set_action {curve:
  smooth}` on an action whose end names a speed, `set_action_end` writing a `speed` number onto a
  smooth action (a `speed: null` is not refused: it takes the rate away), and `add_speed_ramp
  {curve: smooth}`; a smooth Speed action in a hand-written file is read and eased as
  `ease_in_out`. (d) `add_action` takes no curve, so a new action is linear until `set_action`;
  `add_zoom_action` and `switch_layout`, which take one, accept `smooth`. (e) A neighbour's value
  that is missing or not a number gives that tangent 0, as does one whose path passes an object or
  list entry naming another `kind` (or `media`, or a list entry's `shape`) than the action's own
  ends, or a list of another length; the before-neighbour's start value is the state as it stood
  immediately before that neighbour's end was merged, and the after-neighbour's end value is
  `merge(target, after.end)` — so a key the after-neighbour does not move holds, and its tangent
  is a hold's. (f) The format is 44, the number main's next bump takes, not a provisional 44p.
  (g) "A lone smooth action is exactly ease_in_out" and "what blends by one progress number takes
  the action's linear progress" disagree on a colour, a curve blend and the hue centre, so the
  second becomes: what blends by one progress number takes the Hermite of the progress itself —
  linear between two neighbours, as written, at rest at an end with no neighbour (`2u² − u³` with
  a neighbour after only, `u + u² − u³` with one before only, smoothstep with none) — so a chain
  starts and ends at rest on every key and a lone smooth action is ease_in_out on every key.
  **Amended at ST7** (road map "stage-3d", before the code): the action lane's and the Transition
  section's Curve popups list `smooth` on a Speed action or a transition only while the stored
  curve is `smooth` (a hand-written file), so each popup shows the stored curve truthfully; the
  lane's list follows the selected action's ends as they are now, rebuilt on a refresh when a
  speed is added or taken away.
- **ST-10 — The surface's size and the sample counts: one rule for preview, `render_frame` and
  export, scaled by the destination's area.** The surface is the destination's size, doubled
  (s = 2) when the level's smallest framing over its shutter is below 0.75, its long edge never
  past 8,192 pixels. The accumulated method draws N lens samples and the gathered method N taps,
  N = max(32, round(256 × (destination width ÷ canvas width)²)): 256 at canvas size (export,
  `render_frame`, Preview Quality Full), 64 at Half, 32 at Quarter. A disc's area in output
  pixels scales with the square of the size, so the spacing between samples, and the look, stay
  alike; Preview Quality remains the person's speed control (renderers read only the
  destination's size, `Compositor+Uniforms.swift:15-23`). Measured by the spike on an M2 Max:
  256 accumulated samples 16.5 ms at 1080p and 67 ms at 4K, gathered 7.4 and 33.6 ms. Risk
  accepted: a 4K project at Full previews a strongly blurred card below real time.
  **Amended at ST4** (road map "stage-3d", before the code): N = min(256, max(32, round(256 ×
  r²))), r the pass's width over its canvas's width, which passes 1 only on a card drawn inside a
  doubled card; capped so a nested doubled level costs no more than a canvas-sized one.
  **Amended at ST5** (road map "stage-3d", before the code): with one camera the accumulated method
  draws the rule's N; with C > 1 sub-frame cameras it draws C when every camera's `aperture` is 0
  (each sample a pinhole, so one per camera), and otherwise N rounded up to a multiple of C, so
  every camera draws the same number of lens samples (`stageShutterSamples`): 256 at canvas size,
  128 for N = 114 at C = 16. The rule's N itself is unchanged.
- **ST-11 — Depth of field is a parameter with two methods, both premultiplied, and accumulated
  is the default (the owner: the method is a parameter).** *Accumulated* averages N renders from
  lens points on a golden-angle disc, aimed through the fixed focal plane, in `rgba32Float`:
  exact for one card, including its defocused edge's coverage. *Gathered* renders one pinhole
  pass with its analytic depth, a circle of confusion per pixel from the thin-lens formula
  (capped at 4 % of the frame's width), a dilated tile maximum and a golden-angle gather of N
  taps whose taps behind a pixel are clamped to its radius; both gather premultiplied colour and
  coverage together, so a defocused edge fades over what is behind with no dark or bright
  fringe. The spike measured the two within 0.00036 mean (0.12 at most, along sharp edges).
  **Amended at ST4** (road map "stage-3d", before the code): *accumulated* draws N lens points
  `aperture × (√((i + 0.5) ÷ N) at angle i × π(3 − √5))` in the camera's right and up, each ray from
  `eye + lens point` aimed at `eye + (focus ÷ focal) × dir` (`dir` the pinhole ray), sampled as the
  pinhole samples (clip, push or slide offset and wipe alike, no rounding), added in `rgba32Float`
  at 1/N each and resolved into the filmed target rounded to the nearest half. *Gathered* films the
  pinhole picture (clip and wipe off) into a mipmapped surface; each pixel's circle of confusion is
  analytic, `aperture × focal × pxPerFrame × |1/z − 1/focus|` destination pixels (z the pinhole
  ray's view depth at the card's plane, 1/z = 0 where it meets none in front), capped at 0.04 ×
  pxPerFrame, `pxPerFrame` the destination pixels across one frame width, so no circle-of-confusion
  target exists; tiles of `max(1, ceil(cap ÷ 4))` pixels take that radius's maximum over their four
  corners (1/z is affine across the frame for a plane), dilated 9 × 9; the gather sums N
  premultiplied taps on the same golden-angle disc of the dilated radius, each counted when its own
  radius reaches the pixel, a tap farther than the pixel clamped to the pixel's radius, weighed by
  its area share over its own disc's area; the clip rectangle and the wipe apply to the gathered
  pixel, rounded to the nearest half. Every lens sample, tap, sum and resolve is premultiplied. The
  phase's proof carries eleven mutants, one past the repo's ten: nine were set from the road map,
  and its review added two decisions, each a branch of its own — completing a one-coordinate focus
  point (`no-point-completion`) and `Follows Target` over a base focus point keying the target as a
  point (`follows-removes`) — so each new branch has its mutant.
- **ST-12 — Camera motion blur comes from the accumulated method's time samples and the clip's
  existing `video.motion_blur`; the gathered method draws none.** With `motion_blur` above 0 and
  the camera (or the card's placement) moving across the shutter, the level lists 16 sub-frame
  cameras at `motion_blur.rs`'s centred offsets (CU-114), and lens sample i is drawn from camera
  i mod 16, so blur costs no extra samples. The card's own 2D motion inside the plane stays the
  inner layer's `blur` (CU-111, unchanged). A nest clip filmed in 3D may take `motion_blur`, for
  its camera; CU-111's refusal stands for a nest clip that is not (amends CU-111).
  **Amended at ST5** (road map "stage-3d", before the code): (a) The shutter is the LEVEL's clip's
  (a nest level's, the nest clip's): its fraction is that clip's evaluated `motion_blur` at the
  instant, only when the evaluated stage's `dof` is `accumulated`; its times are that clip's clip
  time plus `shutter_offsets(canvas.fps, fraction)`, each clamped into the clip's `[0, duration −
  1]`. It is free of the instance, so every layer of a nest and a routed dissolve's partner get one
  answer. (b) "The card's placement" is the level's `frame` (the flat nests, or the outer card's
  nest clip, moving around it); 2D motion on the card stays the layers' `blur`. (c) Sixteen
  cameras are listed when any sub-frame shot differs from the first (`Camera` by `==`, `focal`,
  `aperture`, and `frame` by `recipe_blur.rs`'s `same_place`, two `null`s equal); otherwise one,
  the instant's, and the entry's text is unchanged. (d) Each sub-frame entry carries its own
  `focal`, `aperture` and `frame`: a lens change at one framing moves the eye and the focal
  together, and the aperture is exactly 0 only at the sub-frame times that are head-on. (e) A
  level's transition, matte cut and dissolves do not sharpen it: the film pass plays them on every
  sample at the instant's values (CU-111's list is the layer's). (f) Swift films a level that lists
  more than one camera under `accumulated` through the lens path, sample i from camera i mod C with
  that camera's focus and aperture; the sample count is ST-10 as amended at ST5. (g) A nest clip
  takes `motion_blur` above 0 only while it holds a base stage: `check_motion_blur_clip` refuses a
  nest without one in CU-111's sentence, unchanged. `set_video` that removes a nest's stage (`stage:
  null`) and does not name `motion_blur` also sets `motion_blur` to 0, so un-filming a blurred nest
  is one step from every door (the menu, the checkbox, Reset, MCP); a patch naming `motion_blur`
  above 0 with `stage: null` is refused in CU-111's sentence whatever the stored value; `paste`,
  which has no patch, is refused as before. A nest clip with no base stage evaluates `motion_blur`
  to 0 whatever an action's end says (`actions_clamp.rs`'s `clamp_video`, beside its `blend`), so an
  end left from when it was filmed is read as the flat nest refusal means. (h) The sub-frame cameras
  are averaged in the film pass's own light (ST-8: decoded, over reference white) before the
  composite, so the blurred frame is the mean of its sixteen sharp frames in linear light only
  where the film and the composite share one space (`canvas.blending` `linear`, HD-16); on an
  encoded canvas a blurred card's edge is neither mean, as a layer's blurred edge is not (F7 (b)'s
  rule, at an edge). The phase's proof scores its references on a linear canvas for that reason.
- **ST-13 — The light is fixed to the stage and has few controls; the finish is exposure and a
  shoulder; bloom is a parameter; all of it behaves alike in SDR and HLG.** The light (the
  owner's acceptance) is a direction (around, height) with a softness, a strength and a colour:
  a soft lobe in the reflected view ray times a Fresnel sheen less its head-on value,
  `(F(θ) − F0) ÷ (1 − F0)` with F0 0.04, plus a faint environment term under the same weight, so
  the sheen slides across the glass as the camera orbits and head-on adds exactly nothing; the
  picture's own light is never dimmed by the glass. Screen brightness multiplies the picture's
  light. Bloom (the owner: a parameter) thresholds softly above `bloom.threshold` reference
  whites, runs a chain of half-size levels (floor(log₂ height) − 4, so the same radius at every
  size) and mixes back at `bloom.strength`, energy-preserving; with brightness 1 and threshold 1
  an SDR picture does not bloom, and raising brightness makes its whites bloom. Exposure scales
  by 2^EV; the shoulder rolls values above `peak × (1 − shoulder)` toward the output's peak
  (reference white in SDR, the HLG peak, about 3.78 reference whites, in HLG), so in an HLG
  project an SDR picture's whites stay at 0.75 signal and HDR highlights keep their range.
  Bloom's spill outside the card is light: it is added over what is behind, after the blend.
  The spike's vignette, grain and sRGB encode are not in the pass (filters and the output pass
  own them). Show Ungraded leaves the stage as it is: it is filming, not a grade.
  **Amended at ST6** (road map "stage-3d", before the code):
  (a) **Brightness** multiplies the decode's straight light (the decode pass, before the mips).
  (b) **The sheen**, per film or lens sample, skipped when that sample's camera has `forward.x` and
  `forward.y` both exactly 0 (head-on) or when `strength × color.a` is 0: `rgb += coverage × W ×
  strength × color.a × C × (1.8 × lobe + 0.04)`, with `W = 0.04 × ramp + 0.96 × m⁵`, `ramp =
  s²(3 − 2s)`, `s = min(1, length(forward.xy) ÷ sin 20°)`, `m = clamp(1 + forward.z, 0, 1)`, all of
  that sample's camera — the camera's AXIS against the card's normal, not the sample's ray, whose
  off-axis angle would light a head-on frame's corners (ST-4); `lobe = exp(−½(φ ÷ sigma)²)`, φ the
  angle between the sample's ray reflected in the card, `(d.x, d.y, −d.z)`, and `direction`; `C`
  the light's colour as the canvas holds it (`InputConversions.liftSDR` in HLG) through
  `blendDecode`, over `stageWhite`. It is added before the wipe's factor. The reason: this
  entry's `(F − F0) ÷ (1 − F0)` is exactly `m⁵` — 0.002 at 45°, about 7/255 over black at strength
  1 — while the spike the owner judged (`tools/proof/stage3d_spike/Stage3D.metal`,
  `default_move.json`) drew `F × (1.8 × lobe + 0.04)`, whose visible part is its F0 term. `W` is
  Schlick's F with the F0 term faded in from head-on: exactly 0 head-on (ST-4 holds), the spike's
  own F from 20° on (its camera is 28°–43° from head-on), and a smooth step between, so a camera
  crossing head-on shows no crease. 1.8 is the spike's key light in reference whites, so strength
  1 is that light, and 0.04 its environment term, here scaled by strength so strength 0 draws
  nothing; the default softness 0.3 is the spike's 12° sigma. The spike's pool is not drawn, and
  the picture is never dimmed by `1 − F`.
  (c) **Bloom**, on the filmed target: `T = a × kept(straight)`, `kept` scaling the colour by
  `k(b) ÷ b`, b its largest channel, e = b − threshold, w = threshold ÷ 2: `k = 0` for e ≤ 0,
  `e² ÷ (2w)` for e below w, `e − w ÷ 2` above (the knee lies wholly above the threshold, so a
  white at the threshold keeps nothing); n = `stageBloomLevels(target height)` = max(1,
  floor(log₂ height) − 4) half-size levels, each down step four bilinear taps at ±1 texel; up by a
  nine-tap tent adding each level, the last divided by n → B; the renderer's clamp-to-edge
  sampler.
  (d) **The composite**: `straight′ = straight + bloom × (B − kept(straight))`, × gain, then the
  shoulder per channel (knee `peak × (1 − shoulder)`, span `peak × shoulder`, above the knee `knee
  + span × (1 − exp(−(x − knee) ÷ span))`; skipped at 0), then × white, encode, fade and clamp, as
  before. Each term is skipped by an exact test at its default (brightness 1, gain 1, shoulder 0,
  bloom 0), so the default look's bytes are ST5's.
  (e) **The spill**: `S = bloom × (1 − a) × B × gain × white × opacity × cover × keep × inside ×
  wiped` (`keep` the fade's weight of the picture's own colour times its half's step; `inside` 0
  where `stageContainerPixel` says `clipped` for the level's own film block, else 1; `wiped` the
  wipe's factor at that container pixel when the level wipes, else 1 — the spill stays inside a
  nest's box and off the half a wipe removed, as ST4's gather keeps its blur). After `R =
  blendPremultiplied(…)`: `e = encode(S)`, `lit = encode(decode(R.rgb ÷ R.a) + S)` (no transfer on
  a linear canvas), `R′ = (R.a × lit + (1 − R.a) × e, R.a + (1 − R.a) × max(e))`, saturated. The
  shoulder does not apply to the spill. **Amended at ST7** (road map "stage-3d", before the code):
  the spill is skipped exactly when S is 0 (its largest channel), as the code and §7.5c have it
  since ST6, because `encode(decode(R) + 0)` is not the identity under the transfer.
- **ST-14 — Interactions.** A cross dissolve or zoom with a clip filmed in 3D is routed, as one
  with a nest clip (`recipe_dissolve.rs`'s `routed`), so its half is the filmed picture; push,
  slide, wipe and fade play on the filmed picture at the level's composite. A level is drawn
  isolated: layers inside it blend with the card, not with what is behind the clip. A nest clip
  filmed in 3D films its layers as one card (ST-1); a 3D clip inside it is a level inside that
  level, filmed onto the outer card. A clip on a matte track is drawn flat, its stage ignored as
  its shadow and reflection are (MT-4); a matte cutting a filmed clip's track cuts the filmed
  picture; mattes inside a filmed nest cut inside the card. `set_video` refuses `stage` on an
  adjustment clip and on a clip with `behind_subject`, and `behind_subject` on a clip filmed in
  3D; a filmed cut-out layer is no subject for Text Behind Subject (amends CO-50). No adjustment
  clip is ever on a nest's card: none goes inside a nest (GR-6). Text, shape, image, still, media and
  graphic clips all take it; an audio-only clip has no picture to film. Opacity and Hide While
  Silent apply at the composite.
  **Amended at ST2** (what lands now): a layer drawn into a matte publishes no level; a filmed
  layer is neither a subject nor a behind layer in `recipe_subject.rs`; a nest clip refuses
  `stage` until ST3 ("clip N shows a nest and cannot be filmed in 3D"); until ST3 a filmed
  clip's transition stays on its layer and is drawn inside the card, and its routed dissolves
  mix the already-filmed halves, the dissolve outside the level as ST-8 orders.
  **Amended at ST3** (road map "stage-3d", before the code): a nest clip takes `stage`; only the
  adjustment and Behind Subject refusals stay. The split between a layer and its levels (ST-7's
  terms as amended at ST3): each OWNER — level i the walk-levels (k_{i−1}, k_i], the layer
  (k_m, n] — takes the matte cut groups whose target track lies at a walk-level it owns, the
  innermost unrouted transition at a walk-level it owns, and is forced `normal` when an unrouted
  transition or a routed dissolve lies at one; a level's opacity is its frame's opacity times
  its clip's own moved opacity (the leaf's with Hide While Silent's gate), so a nest level's
  opacity reaches no inner layer (isolation); its blend is its clip's evaluated blend unless
  forced. `video.blend` on a nest clip stays refused by `check_blend`, so a nest level's blend is
  `normal`. A layer with no level and no matte keeps its `matte`, innermost transition and blend
  exactly as before. A cross dissolve or zoom at walk-level w is routed when ST2's rule holds or
  w is below the layer's matte level and either of its two clips is filmed off neutral at its
  own clip time at that instant — so a neutral stage keeps the unrouted pair and ST-4's bytes. A
  routed half's `anchor` is measured in the dissolve's space: the card of the innermost filmed
  walk-level below w, or the canvas. A matte member is drawn flat into its group (`stage`
  `null`) but placed in its space, and the group's `mattes` entry names the card it is drawn
  in. A subject cuts a behind layer only when the two layers' `stage` values are equal (one card
  or none), replacing ST2's exclusion of filmed layers; a subject copy's `stage` is `null` and
  its group's entry carries the original's `stage` when it has one.
- **ST-15 — The UI and the MCP mirror.** Two sections on the Picture tab, after Transform:
  "3D Camera" (Film in 3D, target, framing, tilt, turn, roll, lens; from ST4 focus, f-number and
  the method; from ST7 Aim on Canvas) and "3D Look" (light, brightness, bloom, exposure,
  shoulder), each a file of its own registered in `ClipPane.makeSections()`, writing through
  the inspector's one rule (the selected action's end, else the base). Clip ▸ Film in 3D toggles
  the group on the selected clips whose picture is on (`set_video {stage}`; amended by #772); Clip ▸ Aim 3D Camera enters a canvas mode in
  which a drag aims the camera at the region (⇧ fills, Esc cancels) and an ⌥-click puts the
  focus on the clicked point, each adding an action at the playhead with curve `smooth`, as Zoom
  to Region adds one. Its op is `add_camera_action(clip, at, duration?, region?, focus?, fit?,
  curve?)`: the core un-projects the canvas region through the camera evaluated at `at` (target
  the plane point under its centre, framing the current framing times its share of the frame),
  and `region: null` aims back to flat. It is the 126th product tool. While a clip is filmed off
  neutral at the playhead the canvas draws its box as the level's `outline` and hit-tests
  inside it, and Zoom to Region is disabled for it with a hint naming Aim 3D Camera. The keys
  are `set_video`'s `stage` patch, one clause in its description. No `ModelKeys` row: nothing
  here needs a key (CJ-3).
  **Amended at ST7** (road map "stage-3d", before the code):
  (a) **The op.** `add_camera_action(clip, at, duration?, region?, focus?, fit?, curve?)`: `region`
  a `ZoomRegion` whose `x`, `y` are its CENTRE as an offset in canvas pixels from the canvas's
  centre, y down, and `width`, `height` its size in canvas pixels; `focus` `[x, y]` a canvas point
  in the same frame; the canvas is the project's, or the nest's under `scope`. The end patch is
  written as `add_zoom_action` writes its own (`add_action`, `set_action {curve}`,
  `set_action_end`, one `finish`): with `region`, `{video: {stage: {target: {x, y}, framing}}}`,
  plus `focus: {x, y}` when `focus` is given; `focus` alone, `{video: {stage: {focus: {x, y}}}}` —
  with a focus only, only the focus moves; neither (ST-15's `region: null`), `{video: {stage:
  {target: {x: 0, y: 0}, framing: 1, tilt: 0, turn: 0, roll: 0}}}`, back to flat. The curve
  defaults to `smooth`, the duration to `add_action`'s, `fit` to `fit`. `Err`: `check_region`'s
  sentences, `focus[0] must be a finite number, not {v}` (and `focus[1]`), and `add_action`'s own.
  Refused: `clip {id} is not filmed in 3D; set_video {stage: {}} films it` (no base
  `video.stage`); `the region's center is not on the card as the camera films it at the action's
  start`; `the focus point is not on the card as the camera films it at the action's start`;
  then whatever `add_action`, `set_action` and `set_action_end` refuse, verbatim. Each point is
  un-projected through the camera the clip's stage describes evaluated at the action's start
  (the value `films` reads): the pixel's ray met with the card's plane, refused when it does not
  head toward the plane.
  (b) **The framing** is `share × depth(P) ÷ (card width × lens ÷ 36)`, P the plane point under
  the region's centre, `depth` its view depth through the camera at the action's start, `share`
  `max(width ÷ W, height ÷ H)` for `fit` and `min` for `fill`. It is ST-15's "current framing times
  its share" when the region is centred on the target. The reason: the end camera is the start
  camera translated (angles and lens are not keyed), so a card length of constant depth at P
  scales by exactly `depth(P) ÷ d′`, and the target's own distance would mis-size every
  off-centre region on a tilted card. Target and focus clamp to ±0.5, framing to 0.05…4.
  (c) **The tool** takes the op's arguments as they are: no row in
  `AgentCatalog+Declarations.swift`; the undo step is "Set 3D Focus" when only `focus` is given,
  else "Aim 3D Camera".
  (d) **A filmed box** (a level of the recipe is its clip's) is its cropped rectangle on the
  card, not the card: `outline` is the whole container's corners (ST-3), and a clip smaller than
  its canvas must not take the presses of what is behind it. The rectangle's four corners, in the
  pixels of the container its layer is drawn in (`size`, centred on `size ÷ 2`), go through the
  projective map that takes the container's rectangle to the level's `outline`; four point pairs
  fix it, and it is exact because a camera's picture of a plane, and a chain of them through
  `frame`s, is projective. The level is the layer's innermost (`stage`'s last id), and for a nest
  box the nest clip's own. The box is drawn as that quad and hit inside it. It has no handles,
  rotation grip, endpoints, crop mode, obscure grips, Show Subjects boxes or inline text editor,
  each of which is measured through the flat placement. A press selects; a drag is refused on its
  first tick in a sentence; the arrow-key nudge still writes `x`, `y`. With no `outline`, a
  degenerate one, or a corner the map puts behind the camera, it draws no box and is hit
  nowhere. A nest box's picture for a layer drawn into a level is that layer's rectangle through
  its innermost level's map, whether or not the nest clip is filmed; a layer drawn flat gives the
  picture it gives today. This replaces "draws its box as the level's `outline`" above.
  (e) **Zoom to Region** and the Obscure section's Place on Canvas refuse a filmed box in a
  sentence (the first names Clip ▸ Aim 3D Camera) in place of being disabled; Zoom Back is
  unchanged; an armed region mode ends when its clip's box becomes filmed, on a refresh or on a
  playhead move (a scrub, playback) alike. Crop mode ends the same two ways.
  (f) **The aim mode** is armed for exactly one selected clip with a base stage, drawing at the
  playhead on an unlocked track; a drag of at least the region mode's smallest band each way
  aims, an ⌥-press picks the focus, each commit ends the mode and selects the new action; a drag
  strokes the frame it resolves to as a preview. The mode ends when the playhead leaves its clip,
  and a commit with the playhead off the clip beeps and writes nothing.
