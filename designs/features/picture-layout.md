# Picture layout on the canvas

Covers: Picture layout on the canvas
Decision records: no series of its own. The rules are spec §4.1 (the Safe toggle), §4.2 (the
canvas), §4.3b (Transform, Crop, Corner radius), §5.3 (placement), §5.4 and §6e (`set_video`'s
ranges and refusals); `designs/spec/11-decisions/chrome-inspector-keys.md` (CI-9) and
`chrome-inspector-keys-2.md` (K-5..K-7, CI-16); `deepening-5.md` (#524, #535, #536);
`deepening-8.md` (#781, for what it leaves to #845). CI-13, CI-17,
CI-19, #529 and #530 (a gesture with an action or a camera layout on the clip) are Actions' and
Camera layouts'; ST-15 (a clip filmed in 3D) is Film in 3D's. No ADR holds this feature;
`designs/adr/roadmap-09-clip-inspector.md` has the canvas's edit target only. Issue #879 holds
the owner's boundary decision of 2026-12-31 that moved the page `canvas/the-canvas` here.

## Intent
A person places a clip's picture by eye on the preview, "without hunting for it on the timeline"
(`canvas/select-on-canvas`), or by number in the Picture tab's Transform, Crop and Corner Radius
sections; the handles and the fields are two doors on the same values, and `set_video` is the
agent's (`canvas/move-scale-rotate`, spec §4.2). A crop never shifts what is left (spec §5.3). Who
it is for and how it must feel are in no record; see Open.

## Promises
- P1 [agent, spec §4.2] A click on the canvas selects the front-most visible clip under the
  pointer at the playhead, by its rotated shape; ⇧-click adds or removes one, empty canvas clears.
  Hidden and locked tracks are not hit. A nest clip is hit only where it draws; a matte clip is
  hit inside its box.
- P2 [agent, spec §5.3] A clip's uncropped picture sits with its centre `x`, `y` canvas pixels from
  the canvas centre (x right, y down), at `scale` (1 is native pixels), turned about that centre.
  Crop then removes edges in place, and the corner radius rounds the cropped picture; crop and
  radius are in source pixels, and neither moves the pivot.
- P3 [agent, spec §5.4] `set_video` is strict: `scale` 0.01–10, `opacity` 0–1, crop sides and
  the radius 0 or more. A value out of range is an error naming it; nothing is pulled into range.
- P4 [inferred] The inspector's fields stop at Scale 1–1000 %, Position ±20,000 px, Rotation
  −180° to 180°, Opacity 0–100 %, Crop 0–20,000 px a side and Radius 0–500 px. An agent's `x`,
  `y`, `rotation` and `corner_radius` are not held to those stops. A radius over half the
  picture's shorter side draws as that half.
- P5 [inferred] Left plus Right must stay under the picture's width and Top plus Bottom under its
  height: a field or a `set_video` that would use up the picture gets an error and the crop stays.
  A crop drag always leaves at least one source pixel each way.
- P6 [owner 2026-11-06, #524] A crop other than all 0, or a radius other than 0, on a text, shape
  or graphic clip is an error, such as "clip 5 is a text clip and cannot take a crop off a matte
  track". Clearing always works, Paste Attributes leaves such a clip's own, and `set_action_end`
  refuses the same at an action's end (#535).
- P7 [owner 2026-11-07, #536] An adjustment clip takes no crop and no corner radius, on any track.
  A nest clip takes a crop but no corner radius.
- P8 [inferred] A drag inside a clip's box moves every selected clip by the same amount; clips on
  locked tracks stay. The grip turns the clip about its centre, the angle kept between −180° and
  180°, and ⇧ snaps it to 15° steps. Each drag or nudge is one undo step (Move, Scale, Rotate,
  Crop, Nudge); a drag that ends where it began makes none.
- P9 [agent, CI-16] Esc during any canvas drag puts everything back as it was at the press, with
  no undo step.
- P10 [inferred] A handle scales the front-most selected clip only, between 1 % and 1000 %, with
  the opposite handle pinned, or the centre with ⌥. A video, image, freeze frame, graphic or nest
  keeps its proportions on every handle. On a cropped clip the pinned point is on the uncropped
  picture, so the cropped edge opposite can shift (until P23 is built).
- P11 [agent, K-5] With the canvas focused and a selected clip showing at the playhead, an arrow
  key nudges it 1 px and ⇧-arrow 10 px. Otherwise the arrows stay the transport's, and during a
  canvas drag they do nothing.
- P12 [agent, spec §4.2] A move snaps to the canvas's edges, centre lines and thirds and to other
  clips' edges and centres, with a guide line on each axis that snapped. ⌘ suspends it while held.
- P13 [inferred] Only a move snaps: scaling, rotating and cropping do not. The pull reaches 8 pt on
  screen at any zoom and lands on a whole canvas pixel; the clip grabbed is the one checked, and
  clips on locked tracks are snapped to. Snapping is on to begin with and the safe areas off;
  Frame Job remembers both.
- P14 [agent, spec §4.1] View ▸ Safe Areas and the toolbar's Safe checkbox show two centred guide
  frames, at 90 % and 80 % of the canvas's width and height.
- P15 [inferred] The safe-area frames take no clicks and never appear in an export or a saved
  frame.
- P16 [agent, K-7] Crop mode (C, a double-click, or Crop on Canvas) opens only on a video clip, an
  image clip or a freeze frame; on anything else it beeps, and a text clip's double-click still
  edits the text. It ends when its clip stops qualifying, by a click, a selection or the playhead.
  Esc, Return and keypad Enter leave it from any focus but typing (K-6).
- P17 [owner 2026-11-05, K-7] On a matte track crop mode opens on a clip of any kind, because the
  crop shapes the matte. No Crop section is added there, so that crop has no field and no Reset.
- P18 [agent, spec §4.3b] Every clip that draws has the Transform section: Scale, Position X and
  Y, Rotation, Opacity, Fit to Canvas and Fill Canvas. Only video clips, image clips and freeze
  frames have Crop and Corner Radius; a section that does not apply is absent, not greyed.
- P19 [inferred] Fit to Canvas and Fill Canvas scale each selected clip from its own uncropped
  size and centre it at 0, 0, in one undo step. Text clips are skipped, rotation is not counted,
  and a scale outside 1–1000 % is not applied.
- P20 [inferred] Closed, Transform's summary reads the scale, and the rotation when there is one
  (`150% · 45°`); Crop's reads `none` or its four amounts, Corner Radius's the radius. Transform's
  Reset leaves the crop alone. With several clips selected, editing one Crop field gives every
  clip all four of the first clip's amounts.
- P21 [agent, CI-13] With an action selected, the handles, the nudge and these fields write that
  action's end, not the clip; the rules, and the refusal past a finished action (CI-19), are in
  `actions.md`. A clip filmed in 3D at the playhead has no handles and refuses a drag (ST-15).
- P22 [owner 2026-12-30, #845] Crop mode ends when play or a scrub takes the playhead off the clip
  with no loop, and stays on across a loop's wrap over the clip being cropped; the crop page says
  both. (Accepted as recommended; not yet built.)
- P23 [owner 2026-12-30, #664] On a cropped clip a handle's scale is pinned at the cropped corner a
  person sees, so the first move does not jump. (Accepted as recommended; not yet built.)

*What the preview shows* (the page `canvas/the-canvas`; moved here from `canvas-settings.md` on
2026-12-31, where the lines were P20 and P21; tags unchanged)
- P24 [agent, spec §4.2] The preview shows the composition at the playhead at the project's size,
  centred with a 24 pt margin, over the background colour, which shows wherever no clip covers
  the canvas. The line under the picture states the size and the rate (`1920 × 1080 · 30 fps`).
- P25 [inferred] A thin line marks the canvas's edge, a clip larger than the canvas is cut off at
  it, and a track higher in the timeline draws in front of the ones below. (One canvas mode at a
  time: `spotlight-and-obscure.md` P13. The canvas's size, rate and background:
  `canvas-settings.md`.)

## Open
- Intent: who the feature is for and how it must feel are in no record. Best reading: a creator
  placing a camera, a screen recording or a picture-in-picture by eye, who expects the handle to
  stay under the pointer and the numbers to say exactly what the canvas shows. Is that right?
- Contradiction: spec §4.2 says the eight handles' "corners keep aspect, ⇧ frees it; edges scale
  one axis" of every clip; `canvas/move-scale-rotate` and `canvas/transform` ("No stretching") say
  that is true of a shape only, and a picture keeps its proportions on every handle (P10).
- #677: should a closed Transform's summary also name a blend other than Normal and an opacity
  under 100 %? P20 is the page's sentence, with no record behind it.
- The crop of several clips at once (P20's last sentence) is a caution on `canvas/crop`, with no
  record that it was seen and accepted. Is it a limit to keep, or a defect?
- The inspector's stops (P4) and the agent's wider ranges are in no decision: an agent can store a
  position, a rotation or a radius the fields cannot show unclamped. Is that intended?
- The safe areas' 90 % and 80 %, the 8 pt snap reach, the 15° rotation step and the 1 px and 10 px
  nudge are agent lines or the pages' alone; nobody was asked about any of them.
