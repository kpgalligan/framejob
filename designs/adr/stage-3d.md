# 3D on a clip: a picture filmed on a glass card, the smooth curve, depth of field, camera blur, light and bloom, aiming on the canvas (road map "stage-3d")

- **Status:** Built and closed 2026-12-05, from the owner's ask of 2026-12-04 (a "3D track" in the manner of Alasdair Monk's launch video for Rex) and the owner's verdict on the look spike ("pretty good"). Each phase was one litecode pipeline with its own review, worked in the worktree `framejob-stage3d` on branch `stage-3d` (cut from main at `ed3be87b`), gated, committed and fast-forwarded alone, built straight through with no stops and no push (ST-1):
  - ST0, the look spike, the road map and ST-1…ST-15 recorded before any product code (`16da6045`)
  - ST1, the `smooth` action curve, format 44 (`424e2a50`, the toll; `c52ac668`)
  - ST2, a clip filmed in 3D with a sharp camera, format 45 (`52a3d66e`, the toll; `a194fc8b`)
  - ST3, a nest clip filmed as one card; transitions and mattes with filmed clips (`16b70ec1`)
  - ST4, depth of field: focus, rack focus, f-number, accumulated or gathered, format 46 (`99703244`)
  - ST5, camera motion blur from sixteen sub-frame cameras (`7b2c9fcc`)
  - ST6, the stage light, brightness, bloom, exposure and shoulder, format 47 (`eeaf4530`)
  - ST7, aiming on the canvas: Clip ▸ Aim 3D Camera, `add_camera_action`, a filmed clip's box on its card (`10af03d3`)
  - ST8, the close: ST7's nits, the two test splits, `swift_build.py`'s stale-core refusal, the issues, this record (condensed from ST8's record; the commit that moved the original to `archive/`)
- **Original:** `archive/stage-3d.md` is the full record. It has no section numbers, so it is cited by its headings: "orig ST4" is its "ST4 — depth of field" section and that section's Record.
- **Spec decisions:** ST-1..ST-15 in spec §11 (`designs/spec/11-decisions/stage-3d.md`). They stay binding, and where the original or this record words them differently, §11's text wins:
  - ST-1: 3D on a clip (the owner, 2026-12-04): any clip that draws a picture, a nest clip included, filmed through a group among its video props, animated by its own actions; several tracks filmed by nesting; no new track kind; depth of field's method, the f-number and bloom are parameters; built straight through, no push.
  - ST-2: the camera aimed at the picture (target, tilt, turn, roll, framing, lens), the distance derived (framing × card width × lens ÷ 36 mm) so a lens change keeps the subject's size; tilt and turn within ±85°, roll ±180°; angles as plain numbers; focus follows the target unless set; as amended at ST2, the right and up formulas and the projection.
  - ST-3: the card is the clip's layer drawn flat on a transparent surface the size of its container's canvas, every 2D key keeping its meaning on the card; chosen over the clip's own pixels.
  - ST-4: at the default a 3D clip looks exactly like its flat picture: a neutral stage publishes no level, so the frame is byte-identical to 3D off; as amended at ST2 (f64 equality on the five camera keys), ST5 (at every sub-frame time the shutter reads) and ST6 (and brightness 1, exposure 0, shoulder 0, bloom strength 0, the look at the instant only).
  - ST-5: `video.stage`, written only when set and then with every key; presence and `dof` the base's at every time; every number animates; fractions, not pixels; as amended at ST2 (format 45), ST4 (format 46, `focus` `null` or `{x, y}`, completion and alignment of a rack) and ST6 (format 47's look keys, `light.color` the tenth OKLab key).
  - ST-6: the card 320 mm across its container canvas's width, the sensor 36 mm across the frame's, so an f-number blurs alike at any resolution; the aperture lens ÷ f-number; as amended at ST4, the focus distance the depth along forward, floored at 1 mm.
  - ST-7: Rust decides the camera (`stage_camera.rs`, `recipe_stage.rs`): each layer's `stage` and the recipe's `stages`, in units free of resolution, the fold stopping at the level; as amended at ST2, ST3, ST4, ST5, ST6 and ST7 (surface, walk-levels, aperture and dof, sixteen cameras, the look, an inner level's outline carried through each outer camera).
  - ST-8: the pass: a level's run drawn onto a mipmapped surface of its own pool, filmed by analytic ray–plane hits with no sub-pixel jitter, decoded to scene light relative to reference white, unclamped inside, re-encoded, clamped and premultiplied, composited with the level's opacity, blend and matte; as amended at ST2 (outputs rounded to the nearest half, every fragment in `Compositor.metal`), ST3 (dissolves outside the stage, push, slide and wipe in the film, mattes on a card's canvas) and ST6 (the light block, three bloom fragments).
  - ST-9: the `smooth` action curve: a cubic Hermite per number through abutting neighbours, PCHIP tangents, a non-smooth neighbour's own velocity, rest at a chain's ends, limited so no segment passes a key; transitions and the three Speed doors refuse it; format 44; as amended at ST1 and ST7 (the lists of curves follow the stored curve).
  - ST-10: the surface the destination's size, doubled below framing 0.75; lens samples and taps N = max(32, 256 × (destination ÷ canvas width)²); as amended at ST4 (capped at 256) and ST5 (C samples with C cameras and no aperture, else N rounded up to a multiple of C).
  - ST-11: two depth-of-field methods, accumulated (the default, exact) and gathered (faster, its circle of confusion capped at 4 % of the frame), both premultiplied; as amended at ST4, each method's arithmetic and the eleven mutants.
  - ST-12: camera motion blur: with `motion_blur` above 0 and the camera moving, sixteen sub-frame cameras, lens sample i from camera i mod 16; gathered draws none; a nest clip filmed in 3D may take `motion_blur`, amending CU-111; as amended at ST5 (the shutter, removing a nest's stage removing its blur, the mean in the film's light).
  - ST-13: the light fixed to the stage, its Fresnel sheen less its head-on value; screen brightness; bloom above a threshold in reference whites; exposure and a shoulder toward the output's peak; no vignette or grain; as amended at ST6 (the sheen's weight, the bloom chain, the composite's mix, the spill inside the clip) and ST7 (an exact-zero skip).
  - ST-14: interactions: cross dissolve and zoom routed, other transitions on the filmed picture; a level isolated; nests inside nests; a matte track's clip drawn flat; `stage` refused on adjustment clips and with Behind Subject; a filmed cut-out layer no subject, amending CO-50; as amended at ST2 and ST3 (a nest clip takes it, a nest level's blend `normal`).
  - ST-15: the UI: 3D Camera and 3D Look on the Picture tab, Clip ▸ Film in 3D, Clip ▸ Aim 3D Camera's canvas mode, `add_camera_action` the 126th product tool, no `ModelKeys` row; as amended at ST7 (the op's arguments and framing, a filmed box the clip's rectangle on the card, drawn and hit nowhere with no outline, Zoom to Region and Place on Canvas refusing in a sentence).
  - Amended by them: CU-111 (by ST-12, as amended at ST5), CO-50 (by ST-14), G-43 (a) (a tenth OKLab key, at ST6).

## Context

The owner asked on 2026-12-04 for a "3D track": not a 3D scene, but a track rendered in 3D space with basic camera animation and lighting, as in the launch video Alasdair Monk made for Rex, where an app's window sits on a card of glass that a film camera tilts, orbits and frames, with focus falling off across the card, a key light's sheen sliding over it and bloom on the brightest parts. The owner's worry was the depth of field and the bloom. Before any design, a standalone Metal spike (`tools/proof/stage3d_spike/`) filmed a Frame Job screenshot on a card with an animated thin-lens camera, a key light, depth of field accumulated over 256 lens samples and gathered from a circle of confusion, bloom and a film finish; the two methods differed by a mean of 0.00036, and a 1080p frame cost 2–16 ms accumulated and 3–7 ms gathered on an M2 Max. The owner found the look "pretty good", made the method, the f-number and bloom parameters, accepted the camera and light recommendations, and chose 3D on a clip (not a new track kind) built straight through. The reference's other parts (a subpixel display mask, a cursor macro, vignette and grain) were left out. (orig "Goal", "The owner's decisions", ST0's record)

## Decisions

- **The card is the clip's layer drawn flat (ST-3).** A nest clip never draws itself and no graded, unplaced picture exists as a texture (grading runs in the placement fragment), so filming the clip's own pixels would drop every placement effect and hold the flat default only approximately. The surface is the container canvas's size, so every 2D key (crop, radius, zoom actions, shadow, cutout, cursor) keeps its meaning on the card, and a macro is answered by doubling the surface below framing 0.75 (ST-10). (orig "The design" 1)
- **Neutral publishes nothing (ST-4).** A stage at its neutral camera and look adds no level to the recipe, so the frame is byte-identical to 3D off; neutral is exact f64 equality on the camera keys at every time the shutter reads, and on the look's at the instant. Every phase's SM6/D1/D8-style row compared against the base's app. (orig ST2, ST5, ST6)
- **The camera is aimed, not placed (ST-2, ST-5, ST-6).** A target, angles, a framing and a lens, the distance derived so a lens change keeps the subject's size; positions as card fractions and lengths in card millimetres on a fixed 320 mm card and a 36 mm sensor, so one recipe serves every Preview Quality, `render_frame` and export alike. (orig "The design" 2)
- **Rust decides, Metal draws (ST-7, ST-8).** The core computes every camera and its inverse and publishes levels (`stages`) with their cameras, aperture, look and outline; Swift draws a level's run of layers onto its own mipmapped `rgba16Float` surface, films it by analytic ray–plane hits (one card is one plane, so no depth buffer), decodes to scene light relative to reference white, works unclamped, and re-encodes, clamps and premultiplies on the way out, so the look reads alike in SDR and HLG. A render target's float-to-half conversion truncates, which cost an HLG white half a step, so the decode's and the film's outputs are rounded to the nearest half. Every fragment lives in `Compositor.metal`, because the proofs' probe builders compile it alone and `MetalRenderer.init?` guards on every pipeline. (orig "The design" 3–4, ST2)
- **The smooth curve is generic (ST-9).** A fifth action curve for every number of every clip, not a camera spline: PCHIP tangents through abutting neighbours, rest at a chain's ends, limited so no segment passes a key; a lone smooth action is exactly ease_in_out. Transitions (no neighbours) and Speed actions (a closed-form rate map) refuse it; what blends by one progress number takes the smooth progress. (orig "The design" 6, ST1)
- **Nesting is the multi-track answer (ST-1, ST-14).** A filmed nest clip is one card holding every layer of the nest, a level inside a level is filmed onto the outer card, cross dissolves and zooms are routed per instant when either clip is filmed, push, slide and wipe play in the film, fades at the composite, and a matte cuts the filmed picture or, inside a filmed nest, the card. A nest level's blend stays `normal`. (orig ST3)
- **Depth of field is two methods, both premultiplied (ST-11).** Accumulated (N lens samples into `rgba32Float`, exact, the default, and the carrier of camera blur) and gathered (a pinhole picture, its circle of confusion per tile, a 9 × 9 dilation and N taps). The aperture is exactly 0 head-on, so head-on is sharp at any f-number and ST-4 holds. (orig ST4)
- **Camera blur spreads the lens samples over sixteen cameras (ST-12).** Lens sample i is drawn from sub-frame camera i mod 16 inside the clip's shutter, the mean taken in the film's light; gathered draws the instant. A nest clip filmed in 3D may take `motion_blur` (amending CU-111), and removing its stage removes its blur. (orig ST5)
- **The light is the stage's (ST-13).** Fixed to the stage so the sheen slides as the camera orbits; the Fresnel weight is measured against the camera's axis, not each ray, so a head-on frame's corners are not lit; bloom above a threshold in reference whites through a half-size chain, its spill added as light inside the clip rectangle; exposure and a shoulder toward the output's peak, the peak `1 ÷ stageWhite` from Swift, not the core. (orig ST6)
- **A filmed clip's canvas box is its rectangle on the card (ST-15 as amended at ST7).** Not the level's outline, which is the whole container's, so a small filmed clip would take every press: the rectangle goes through the projective map from the container to the outline, is drawn and hit as that quad, takes no handles, and refuses a drag in a sentence; with no outline it is drawn and hit nowhere, and (ST8) offers no snap edges. Zoom to Region and Place on Canvas refuse a filmed box in a sentence. (orig ST7, ST8)
- **Aiming un-projects through the camera at the action's start (ST-15 as amended at ST7).** `add_camera_action` meets the region centre's ray with the card's plane through the camera `films` reads at `at`; the framing is `share × depth(P) ÷ (card width × lens ÷ 36)`, which equals "the current framing times its share" only centred on the target; each action's curve is `smooth`. (orig ST7)
- **Size was paid file by file.** Five pure moves landed and gated alone before the phases that needed them (`actions_json.rs`, `format_history_early.rs`, `CanvasSnapshot.swift` before ST1; `recipe_source.rs`, `FrameRecipe+Source.swift` before ST2); every later capped file took a line-neutral edit and the new code went into new files. ST8 split the two test files new in this road map that had passed 400 lines by moving their fixtures out. (orig "Files at or near the cap", ST1, ST2, ST8)

## What it built — where it lives now

- **Core:** `model_stage.rs` (the `video.stage` group, its ranges, `camera_is_neutral`, `is_neutral`), `stage_check.rs` (ranges, clamps, the end and look checks), `stage_camera.rs` (the camera, its inverse, `aperture`, the light's direction), `actions_smooth.rs` (the smooth curve), `actions_stage.rs` (a rack's alignment, Follows Target), `recipe_stage.rs`, `recipe_stage_walk.rs`, `recipe_stage_shutter.rs`, `recipe_stage_outline.rs` (the levels, their sub-frame shots and outlines), `edit_stage.rs` (`add_camera_action`); the recipe, dissolve, matte, subject, blur and nest modules taught the level; formats 44–47 with `schema_v44`…`schema_v47`.
- **Swift:** `StageProps.swift`, `StageLookProps.swift`; `FrameRecipe+Stage.swift`; `StagePipelines.swift`, `StageDepthPipelines.swift`, `StageBloomPipelines.swift`, `StageSurfaces.swift`; `Compositor+Stage.swift`, `Compositor+StageDepth.swift`, `Compositor+StageBloom.swift` and the stage fragments in `Compositor.metal`; `VideoPane+StageCamera.swift` and `VideoPane+StageLook.swift` (the 3D Camera and 3D Look sections); `EditorViewController+Stage.swift` (Clip ▸ Film in 3D), `EditorViewController+StageAim.swift` and `StageAimView.swift` (Clip ▸ Aim 3D Camera); `CanvasLayerBox.swift`'s `filmed`, `quad` and `bounds`, and `CanvasLayerBox+Outline.swift`; the `smooth` case in `Curve`, `ActionLaneView`'s and the Transition section's curve lists following the stored curve; `set_video`'s `stage` clause and the `add_camera_action` op tool, the 126th product tool.
- **Proofs:** `tools/proof/stage3d_proof.py` (SM1–SM6, F1–F9, N1–N10, D1–D8, MB1–MB6, L1–L8, A1–A3 over MCP; U1–U14 and A4–A7 in `stage3d_probe.swift`; Z1) with its core, app and probe mutants; core tests `smooth_curve`, `stage_model`, `stage_camera`, `stage_recipe`, `stage_nest`, `stage_transitions`, `stage_focus`, `stage_blur`, `stage_look`, `stage_aim` (`stage_aim`'s and `stage_nest`'s fixtures in `core/tests/common/stage_*_fixture.rs`), `schema_v44`…`schema_v47`; `designs/screens/05l-clip-3d-camera.md`, `05m-clip-3d-look.md`, `04d-editor-3d-aim.md`; the spike in `tools/proof/stage3d_spike/`.
- **`swift_build.py`'s stale-core refusal (ST8):** `build()` links whatever `core/target/release/libframejob_core.a` holds, and `cargo test --release` rebuilds the core in `target/release/deps/` without refreshing that copy, so ST4's first probe build linked ST3's core (the manifests keyed ST3's bytes at 19:59, 20:07 and 20:09 on 2026-12-04). `build()` now refuses the default library when any prerequisite of cargo's dep-info `libframejob_core.d`, or any vendored tiny-skia `*.rs`, is newer, naming the file and `make rust`; a manifest-only edit, which leaves the `.a`'s mtime unchanged, is not counted. Selftest S0–S4.
- **Documents:** the site's `canvas/film-in-3d.mdx` and the motion, menu and MCP pages each phase named, with `features.json` and a `README.md` highlight; spec §4.2, §5.2a, §5.4, §6, §7.3, §7.5b, §9; S3D-1…S3D-10 in `docs/manual-checks.md`; the per-side `CLAUDE.md` map entries; a section per phase in `tools/proof/README.md`.

**Headline numbers** (each phase's Release run, one Mac; idle figures not claimed).

| Measure | Measured | Where |
|---|---|---|
| The spike's cost, 1080p / 4K | accumulated 2.1–16.5 / 8.1–67.0 ms for 32–256 samples; gathered 2.9–7.4 / 15.4–33.6 ms for 64–256 taps; bloom 0.43 / 0.61 ms | orig ST0 |
| The smooth curve | SM1 worst error 5.7e-14 against the PCHIP oracle; SM3 no overshoot past 300 | orig ST1 |
| The flat default | F1, N1, D1, MB1, MB3 byte-equal to 3D off; SM6 and D8 byte-equal to each base's app | orig ST2–ST5 |
| A camera's geometry | F2 six cameras' corners within 1 px; N2 the inner square 0.64 px off | orig ST2, ST3 |
| Depth of field | D2 1.81 px against f/22's 1.81 at the focus; D3 22.58, 11.39, 4.30 px accumulated against the disc's 22.43, 11.21, 3.92 | orig ST4 |
| Camera blur | MB2 within 1.27/255 of the sixteen-render mean | orig ST5 |
| The aim | A1 corner markers at the frame's corners ± 2 px; A2 the dot at (320.00, 180.00) | orig ST7 |
| The whole proof | `stage3d_proof.py` 67/67 on Release at ST7 (A1–A3 on a second launch, #642) | orig ST7 |

## Known limits

- **A matte's edge inside a doubled or other-shaped card is resampled**, and a blurred-qualifier adjustment on such a card re-makes its selection pair (ST-8 as amended at ST3). (orig ST3)
- **In a steep, close view where the opening reaches past the card's plane, Gathered widens the in-focus edge by about 3 px** over Accumulated (D4 (b): 8.81 against 5.93 px; bound 4 px). (orig ST4)
- **On an encoded canvas a blurred card's edge is neither mean** (ST-12 (h)); no whole-frame reference exists for it, so the blur is scored on a linear canvas. (orig ST5)
- **Every fixture is synthetic.** Real footage, the look by eye, HLG on an XDR display and playback at Half on a 4K project are S3D-1…S3D-10 in `docs/manual-checks.md`, the owner's.
- **The card has no back** (±85°), **one card per level**, no floor or cast shadow, **no blend mode on a filmed nest**, and the preview draws the full sample count while playing: each an open issue below.

## Open items

- #643: the reference's subpixel display-pixels mask and cursor macro look.
- #644: more than one card in one level, a floor, and shadows cast by the card.
- #645: a card seen from behind (an orbit past ±85°).
- #646: blend modes on a nest clip filmed in 3D.
- #647: a preview that draws fewer lens samples while playing and the full count when paused.
- #648: `assistant_lane_proof.py` L3's one "B frontmost false" (ST1's fix-pass gate), not reproduced.
- #642: the instance that stops answering late in a whole `stage3d_proof.py` run (ST7, deviation 7).

Closed by the road map itself:
- ST1's owed nit, a hand-written smooth Speed action or transition showing "Linear" in its popup: the Speed half fixed at ST7 (U11, U12), the transition half at ST8 (U14).
- ST2's owed flat canvas box and hit-test of a filmed clip: ST7 (A4).
- ST2's owed transitions playing inside the card: ST3 (N4–N10).

## Where to look in the original

- The head: when it opened, the worktree and branch, and the close's sentence.
- "Goal"; "The owner's decisions (2026-12-04)": the owner's answers and the accepted camera and light recommendations.
- "The design" 1–7: the card and the 2D keys; the model; the camera maths and the recipe; the render pass; the interactions table; the smooth curve and every reader of a curve; the UI, the MCP mirror, the documents, the S3D rows and the screens.
- "How it fits the tree": the eleven blockers found in the code and the answer to each; the files at or near the cap and who paid.
- "Phases": the table, then each phase's scope, proof rows, mutants and Record.
- ST0 — the look spike: the question, the reference, what was rendered, what it showed, accumulated against gathered, the GPU table, the verdict.
- ST1 — the smooth curve: the three tolls, the feature, its deviations (the transition door, fractional SM1 keys, seven mutants), checks.
- ST2 — a clip filmed in 3D: the two tolls, the feature, the half-rounding finding, F1–F9 and U1–U3, eight mutants.
- ST3 — nests, transitions and mattes: the walk-levels, the routed dissolves, N1–N10 and U4, nine mutants and three re-aimed ones.
- ST4 — depth of field: the lens keys, the two methods, D4 (b)'s bound and why, D1–D8, U5, U6, eleven mutants.
- ST5 — camera motion blur: the shutter, the sub-frame cameras, the linear-canvas reference, the nest's blur, MB1–MB6, U7, U8, ten mutants.
- ST6 — the light, bloom and the finish: the look keys, the sheen's weight and its measured sizes, the spill's clip and exact-zero skip, L1–L8, U9, U10.
- ST7 — aim on the canvas: the op, the filmed box as the clip's rectangle, the refusals, A1–A7, U11, U12, eleven mutants, the second launch and #642.
- ST8 — the close: the six issues, the nil-quad bounds and the transition list (U13, U14, two mutants), the two test splits, `swift_build.py`'s stale core (the `ls -li` observations, the dep-info refusal, S0–S4, the hand mutant), the documents moved.
- "Later rounds (not built)": the five items filed as #643–#647.
