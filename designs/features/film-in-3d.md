# Film in 3D

Covers: Film in 3D
Decision records: `designs/spec/11-decisions/stage-3d.md` (ST-1..ST-15), `deepening-7.md` (#735,
#752), `deepening-8.md` (#758, #772), `creator-jobs-8.md` (CU-111, amended by ST-12),
`graphics-6.md` (G-43, the light's colour); `designs/adr/stage-3d.md` (closed 2026-12-05), whose
"The owner's decisions (2026-12-04)" list is kept in `archive/stage-3d.md`

## Intent
A person films a clip's picture as a card of glass in 3D space, in the manner of a product launch
video: a camera that tilts, orbits, frames and changes lens, focus that falls off across the card,
a light whose sheen slides over the glass, and bloom on the brightest parts (ADR `stage-3d`,
Context). The owner asked on 2026-12-04 for a "3D track", not a 3D scene, with basic camera
animation and lighting; the owner's worry was the depth of field and the bloom, and the look spike
was judged "pretty good". Turning it on must change nothing until the camera moves (ST-4). Whose
footage it is for is in no repo document; see Open.

## Promises
- P1 [owner 2026-12-04, ST-1] Any clip that draws a picture, a nest clip included, can be filmed in
  3D. It is a setting on the clip (`video.stage`), moved by the clip's own actions; several tracks
  are filmed together by nesting them first.
- P2 [owner 2026-12-04, ST-4] At its default a clip with Film in 3D on looks exactly like its flat
  picture, byte for byte, in the preview, `render_frame` and every export: nothing changes until
  the camera moves.
- P3 [agent, ST-4] A clip is filmed at a frame once its target, framing, tilt, turn or roll, or its
  Brightness, Bloom, Exposure or Shoulder, is off its default there. Lens, focus, f-number, the
  method and the light never count alone. The first filmed frame is within ±1/255 of the flat one.
- P4 [owner 2026-12-04, ST-2] The camera is aimed at the picture, not placed in space: a target,
  tilt, turn, roll, a framing and a lens. Its distance is derived, so a lens change keeps the
  subject's size and changes only the perspective.
- P5 [owner 2026-12-04, ST-2] Focus follows the target unless a focus point is set, and a rack
  focus is an action.
- P6 [agent, ST-5] Ranges and defaults: Target X and Y −50…50% (0), Framing 5–400% (100), Tilt and
  Turn ±85° (0), Roll ±180° (0), Lens 12–200 mm (50), f-number 1–22 (2.8), Focus Follows Target.
  `set_video` refuses a value out of range, naming the caller's number; an action's is clamped.
- P7 [agent, ST-2] Tilt above 0 looks down from above, Turn above 0 looks from the picture's right,
  Roll above 0 turns the picture clockwise. Angles move as plain numbers from key to key, never
  the shortest way round.
- P8 [owner 2026-12-04, stage-3d] Around the card the frame is transparent, so the tracks behind
  show.
- P9 [agent, ST-3] The card is the whole canvas the clip sits in, with the clip drawn on it as it
  is flat: position, scale, rotation, crop, corners, shadow, effects, zoom actions, the cursor and
  its own motion blur keep their meaning. Opacity, blend mode and a matte apply once, to the
  filmed picture (ST-14).
- P10 [owner 2026-12-04, ST-1] Depth of field's method, the lens opening (an f-number) and bloom
  are parameters a person sets, not one fixed choice.
- P11 [agent, ST-11] Depth of Field is Accumulated (the default, exact) or Gathered (faster, a
  little softer where the blur changes quickly). Either way a blurred card edge fades into the
  tracks behind with no dark or bright rim.
- P12 [owner 2026-12-04, ST-4] Straight on (Tilt and Turn 0°) the card is sharp at any f-number
  and any focus.
- P13 [owner 2026-12-04, ST-6] The card is a fixed physical size, so an f-number blurs alike at
  any canvas size, in the preview and in an export.
- P14 [agent, ST-10] The preview, `render_frame` and every export draw the same picture by one
  rule. The blur takes 256 samples at canvas size, 64 at Preview Quality Half and 32 at Quarter:
  the same look, coarser. Below 75% framing the card is drawn at twice the size.
- P15 [agent, ST-5] Film in 3D and the Depth of Field method are the clip's for its whole length;
  an action changes neither ("video.stage cannot be keyed off at an action's end; set_video
  {stage: null} removes it", "video.stage.dof is not an animation target"). Every other camera and
  look value animates, and 3D values in an action on a clip that is not filmed do nothing.
- P16 [owner 2026-12-04, stage-3d] Camera motion blur comes from the Accumulated method and the
  clip's existing Motion Blur setting.
- P17 [agent, ST-12] With Motion Blur above 0 a moving camera is filmed at 16 moments across the
  shutter; a camera holding still draws exactly as with the blur off. Gathered draws no camera
  blur and the section says so. A nest clip takes Motion Blur only while it is filmed, and
  un-filming it puts its Motion Blur back to 0% in the same step.
- P18 [owner 2026-12-04, ST-13] The light is fixed to the stage, not the camera, with few controls
  (around, height, softness, strength, colour): its sheen slides across the glass as the camera
  orbits, and straight on it adds nothing.
- P19 [agent, ST-13] The light only adds a sheen and never dims the picture; the sheen fades in
  from straight-on and is full from about 20° away. Defaults: Around 45°, Height 35°, Softness
  30%, Strength 100% (0–400%; 100% is the light of the spike the owner judged), white.
- P20 [agent, ST-13] Brightness 0–800% (100), Bloom 0–100% (0), Threshold 0–400% (100), Exposure
  −4…4 EV (0), Shoulder 0–100% (0). At the defaults an SDR picture does not bloom; raising
  Brightness makes its whites bloom. The look reads alike in SDR and HLG, and Show Ungraded leaves
  it on.
- P21 [agent, ST-13] Bloom's glow spills past the card onto the tracks behind, as light; it stays
  inside a nest's box and off the half a wipe has removed.
- P22 [agent, ST-14] A nest clip filmed in 3D is one card holding every track inside it, and a
  filmed clip inside it is a card on that card. Once filmed, the nest clip's opacity applies to the
  whole card and a blend mode inside blends on the card, not with the tracks behind: the one
  visible step on leaving the default.
- P23 [agent, ST-14] A cross dissolve or zoom mixes the filmed picture; a push, slide, wipe or fade
  plays on it. A matte track cuts the filmed picture, mattes inside a filmed nest cut inside the
  card, and a clip on a matte track is drawn flat with its 3D ignored.
- P24 [agent, ST-14] `set_video` refuses 3D on an adjustment clip and on a clip put behind a
  subject, and refuses putting a filmed clip behind a subject. A blend mode on a nest clip stays
  refused, filmed or not.
- P25 [owner asked 2026-12-28, #752] Text Behind Subject passes over a clip that is on a card at
  the title's start when the pick is free. When that clip is named, the only kind selected or the
  only one there, it refuses, naming Film in 3D and the nest that films both; a camera that leaves
  flat only later in the title is not refused.
- P26 [owner asked 2026-12-28, #735] A blurred backdrop is never filmed in 3D: the copy drops the
  clip's 3D camera with its motion, and `reframe_clip`'s backdrop does too.
- P27 [agent, ST-15] Clip ▸ Film in 3D, the 3D Camera section's checkbox and `set_video`'s `stage`
  turn it on or off for the selection in one undo step (which clips each door takes is P36). The
  3D Camera and 3D Look rows write the selected action's end, else the clip.
- P28 [inferred] The menu item shows a check mark when every selected clip it can act on (P36) is
  filmed and a dash when some are. With all filmed it turns them all off; otherwise it turns on
  only those without, and a filmed clip keeps its camera. 3D Camera's Reset turns Film in 3D off;
  3D Look's Reset restores the look's defaults.
- P29 [owner 2026-12-04, stage-3d] Target and framing can be set by drawing a region on the
  canvas, as Zoom to Region does.
- P30 [agent, ST-15] Clip ▸ Aim 3D Camera and `add_camera_action`: a drag fits the drawn region in
  the frame (⇧ fills it), an ⌥-click moves only the focus. Each adds one action at the playhead
  with the Smooth curve, one undo step named "Aim 3D Camera" or "Set 3D Focus"; tilt, turn, roll
  and lens stay. The tool with no region aims back to flat.
- P31 [agent, ST-15] The region is read through the camera as it films at the action's start.
  Refused: "clip N is not filmed in 3D; set_video {stage: {}} films it" and "the region's center
  is not on the card as the camera films it at the action's start" (the focus point likewise). A
  target or focus off the card stops at its edge, and framing at 5–400%: clamped, not refused,
  against X1.
- P32 [agent, ST-15] The aim mode is offered for exactly one selected filmed clip drawing at the
  playhead on an unlocked track. A commit ends the mode and selects the new action; the mode ends
  when the playhead leaves the clip, and a commit with the playhead off the clip beeps and writes
  nothing.
- P33 [inferred] The aim's action is 1 second long. A drag under 6 pixels either way beeps and
  leaves the mode on, Esc leaves it, and neither command has a key.
- P34 [agent, ST-15] While a clip is filmed at the playhead its canvas box is its own rectangle as
  the camera sees it on the card, hit only there, with no handles: a press selects, a drag is
  refused in a sentence, the arrow keys still nudge. Zoom to Region (naming Clip ▸ Aim 3D Camera)
  and Place on Canvas refuse it in a sentence; crop, title editing and Show Subjects are not
  offered on it.
- P35 [agent, ST-5] Target and focus are fractions of the picture, so a canvas size change (Make
  Vertical Version) keeps the aim on the same part of the card. Light Color blends through even
  colours on the way (G-43).
- P36 [agent, #772] Clip ▸ Film in 3D acts on, and its mark speaks for, only the selected clips
  whose picture is on; a clip with its picture off is left alone. The 3D Camera section's
  checkbox still films such a clip, because the setting is kept and comes back with the picture.
- P37 [agent, #758] With several clips selected, a 3D section's Reset shows when any of them
  differs from its default and writes only the clips that differ. 3D Look's Reset writes only
  the filmed ones.
- P38 [owner 2026-12-30, #651] Aim 3D Camera's hint is the small pill above the canvas. The page,
  which puts a note across the top of the picture, is what changes. (Accepted as recommended; the
  page is not yet changed.)

## Accepted limits
- L1 [agent, ST-10] A 4K project at Preview Quality Full previews a strongly blurred card below
  real time (the spike on an M2 Max: 256 accumulated samples took 16.5 ms at 1080p and 67 ms at
  4K); the preview draws the full count while playing.
- L2 [agent, ST-3] A close-up reads the card's pixels, not the source's: detail finer than the
  doubled card (below 75% framing) is lost.
- L3 [measured, stage-3d] In a steep, close view Gathered widens the in-focus edge by about 3 px
  over Accumulated (8.81 against 5.93 px; bound 4 px). Elsewhere the spike measured the two
  methods within 0.00036 on average.
- L4 [agent, stage-3d] A matte's edge inside a doubled or other-shaped card is resampled.
- L5 [agent, ST-12] Unless the project blends in linear light, a camera-blurred card's edge is not
  the exact mean of its sixteen sharp frames, as a flat layer's blurred edge is not.
- L6 [owner 2026-12-30, #650] The stage light's sheen keeps its default strength, the look the
  owner judged, though it cannot be seen at the defaults on a bright photo; the page is to say
  where it shows. (Accepted as recommended; the page's sentence is not yet written.)

## Not wanted
- N1 [owner 2026-12-04, ST-1] A 3D track kind, or a 3D scene: after the look spike the owner chose
  3D on a clip, with nesting for several tracks.
- N2 [owner 2026-12-04, ST-2] A camera placed in space by position: it is aimed at the picture,
  its distance derived, so a lens change keeps the subject's size.
- N3 [agent, ST-3] Filming the clip's own pixels before placement: a nest has none, and every
  placement effect and the exact flat default would be lost.
- N4 [agent, ST-2] Angles taken the shortest way round, or quaternions: what a person keyed is
  what moves.
- N5 [agent, ST-13] Vignette or grain in the 3D pass, the spike's pool of light, or glass that dims
  the picture: filters and the output own the first two, and the picture's own light is kept.

## Deferred
- D1 [agent, stage-3d] The reference's subpixel "display pixels" mask and cursor macro look: a
  later round, not built (#643). Not wanted now (the owner, 2026-12-30).
- D2 [agent, stage-3d] More than one card in a level, a floor, and shadows cast by the card: a
  later round (#644). Today one card per level, and several tracks are one card by nesting. Not
  wanted now (the owner, 2026-12-30).
- D3 [agent, stage-3d] A card seen from behind, an orbit past ±85°: a later round (#645). Today the
  card has no back. Not wanted now (the owner, 2026-12-30).
- D4 [agent, stage-3d] Blend modes on a nest clip filmed in 3D: a later round (#646). Not
  wanted now (the owner, 2026-12-30).
- D5 [agent, stage-3d] A preview that draws fewer lens samples while playing and the full count
  when paused: a later round (#647). Today it is L1. Not wanted now (the owner, 2026-12-30).

## Open
- Intent: a session note of 2026-12-04 says the owner "wants a creator-style 3D shot of screen
  recordings inside Frame Job"; that is not in a repo document. Are screen recordings the footage
  this must serve first, with camera footage and photos second?
- The owner's only recorded verdict is on the look spike. ST-1 accepted building with no stop and
  no verdict between phases; every proof fixture is synthetic, and no record says the checks
  S3D-1…S3D-10 in `docs/manual-checks.md` have been run.
- Three owner lines (the transparent frame, camera blur tied to Motion Blur, the aim by drawing a
  region) rest on the ADR's "accepted the camera and light recommendations" and the archived list
  it points at; §11's preamble calls ST-12 and ST-15 the road map's answers. Their details (16
  moments, ⇧, ⌥-click, the Smooth curve, 1 second) were never put to the owner.
- ST-6 words the card's fixed size as "the owner's recommendation"; the archived list has it as a
  recommendation the owner accepted, which is how the fixed-size line reads it.
- Page against record: the page ends the aim mode when the playhead or the selection leaves the
  clip; ST-15 (f) names the playhead only.
- §11's index row for ST-15 still says the box is "the level's outline" and Zoom to Region is
  "disabled"; the entry as amended at ST7 (the clip's rectangle, refused in a sentence) wins.
- Defaults nobody was asked about: Lens 50 mm, f/2.8, Accumulated, the light's 45°, 35° and 30%,
  and an aim that clamps an off-card target where X1 would refuse it.
- The later rounds under Deferred were listed by the road map, not asked for. Does the owner want
  any of them, and in what order?
