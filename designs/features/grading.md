# Grading

Covers: Grading
Decision records: `designs/spec/11-decisions/grading.md` (GR-1..GR-4), `grading-2.md` (GR-11,
GR-12, GR-14), `grading-4.md` (GR-24, GR-25, GR-27, GR-30, GR-32..GR-34),
`chrome-inspector-keys.md` (CI-5 and CI-6 as GR-2 amends them), `hdr.md` (HD-2),
`feature-videos-3.md` (FV-49), `deepening-7.md` (#722); issues #272, #689;
`designs/adr/grading.md`, `grading-2.md`, `grading-4.md`

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) corrects a clip's
light and colour and gives it a look of its own, on the Clip tab's Color sub-tab, or has an agent
do it with `set_video`. Grading began as an experiment on a branch, to find out whether it was
worth having, and was kept on the owner's verdict after a trial on the owner's own footage (GR-1,
2026-10-10). Wheels, curves and the hue curves followed with no trial (GR-14, GR-25), on synthetic
fixtures: no real footage has been graded with them (GR-24). How it must feel is not recorded; see
Open.

## Promises

*The Color sub-tab*

- P1 [owner 2026-10-10, GR-1] Frame Job grades: a clip's tone can be corrected, with a
  before-and-after switch to judge it by. It was built as a trial and kept.
- P2 [owner 2026-10-09, GR-2] The grade's controls are a Color sub-tab of the Clip tab, after
  Picture, for clips with source pixels (video, image, still). It holds Light, then the Color
  section (Brightness, Contrast, Saturation, Hue), moved there from Picture.
- P3 [owner 2026-10-10, ADR grading-2] Wheels and Curves are more sections on that sub-tab, after
  Color and before Look. They act after Light and before the look, so a look or a LUT sees the
  corrected picture.
- P4 [agent, GR-2] `set_video` takes the grade's keys on any clip, as it always took Color's four;
  only the Clip tab is limited to clips with source pixels, so an agent reaches clips the tab does
  not (X3 runs one way).
- P5 [agent, CI-5] Which sub-tab a new selection opens on is `editor-window.md` P26's. Today a
  picture clip opens on Picture; the owner's decision of 2026-12-30 (#689), that Color stays open
  from clip to clip, is not yet built.
- P6 [agent, GR-2] Light, Color, Wheels and Curves each read "neutral" or "adjusted" on their
  header. A section's Reset returns that section alone to neutral in one undo step named after the
  section; a slider's step is named after its control (Undo Exposure).

*Light and Color*

- P7 [agent, GR-2] Light has nine controls, each a slider and a two-decimal field starting at 0,
  in one order everywhere: Exposure (−3 to +3 EV), Temperature, Tint, Highlights, Shadows, Whites,
  Blacks, Vibrance (each −1 to +1) and Fade (0 to 1).
- P8 [agent, GR-2] Exposure and white balance work on linear light: +1 EV doubles the light and
  black stays black. At ±1, Temperature moves red and blue 0.3 of a stop apart and Tint moves green
  0.3 of a stop; Highlights and Shadows move their half of the tones by up to a quarter of the
  range; Whites and Blacks stretch by 15 %; Vibrance doubles or removes saturation in muted colours
  and leaves a full colour alone; Fade 1 takes black to 10 % and white to 95 %.
- P9 [agent, HD-2] In an HLG project Exposure works on the scene light HLG encodes, so +1 still
  doubles it, and tone and the hue turns keep BT.2020 luma. An SDR project is unchanged.
- P10 [inferred] Color's four start at 0: Brightness, Contrast and Saturation (sliders −1 to +1)
  and Hue (−180° to +180°, whole degrees). Brightness adds the same amount to every level,
  Contrast +1 doubles the spread about mid-grey, Saturation −1 is greyscale and +1 twice the colour.
- P11 [owner 2026-10-15, GR-33] Color's Hue turns every colour's hue by the angle shown, positive
  from red toward yellow and then green, keeping each pixel's brightness. It agrees with Hue vs Hue
  about which way is +.
- P12 [agent, GR-33] Hue 0 changes nothing. A grey stays grey, a near-grey is turned like any
  colour, and a colour that cannot keep its brightness gives up saturation and does not clip. An
  agent's angle of any size wraps round the wheel.
- P13 [agent, GR-2] `set_video` refuses a Light value out of range in the rule's sentence
  (`video.color.exposure must be between -3 and 3, not 3.5`) and never pulls it to the limit;
  Color's four take any finite number (spec §5.2). A typed field and an action's end are held to
  the range instead (`editor-window.md` P14, `actions.md` P15).

*Wheels*

- P14 [owner 2026-10-10, ADR grading-2] There are three wheels: Lift, Gamma and Gain.
- P15 [agent, GR-11] Each wheel has a colour push (the direction is the hue, the distance the
  strength) and a master brightness from −1 to +1, all starting at 0. Lift moves black and holds
  white, Gain moves white and holds black, Gamma moves the middle and holds both ends.
- P16 [owner 2026-10-10, GR-11 choice 6] The wheels' strengths are Frame Job's own first numbers,
  to be tuned later.
- P17 [agent, GR-11] Today's numbers: a full push is at the rim; master +1 lifts black to 25 % on
  Lift, multiplies every level by 1.5 on Gain (−1 halves it) and takes a 50 % grey to 71 % on
  Gamma.
- P18 [owner 2026-10-10, GR-11 (3), as recommended] A press anywhere on a disc, then a drag, moves
  the puck by the pointer's travel with no jump. One disc radius is the full push, and past the rim
  the puck slides along it. A double-click resets that wheel's push only, in one undo step named
  after the wheel.
- P19 [owner 2026-10-10, GR-11 (2), as recommended] Each disc is turned so a hue sits where the
  vectorscope draws it, so dragging toward a colour moves the trace toward it. An agent's `x` and
  `y` are not turned: red is +x.
- P20 [owner 2026-10-10, GR-11 (5), as recommended] A tooltip on the disc reads the push ("Hue
  34° · 0.42", or "Neutral").
- P64 [agent, GR-11] The push has no typed field, the one inspector control without one. It is
  exact through an agent.
- P21 [owner 2026-10-10, GR-11 (4), as recommended] The master strip jumps to a press off its
  knob. Its field shows two decimals, −1 to 1, with no unit.
- P65 [agent, GR-11] A press on a strip's knob grabs the knob where it stands.
- P66 [agent, GR-11] ⌥ held moves a puck at a tenth, and drags a strip from where it stands at a
  tenth.
- P22 [owner asked 2026-10-12, #272] A double-click on a master strip resets that brightness to 0
  in one undo step, on the knob or off it.
- P23 [agent, GR-11] A drag or a typed value is one undo step named after its wheel (Lift, Gamma,
  Gain). With several clips selected a puck gives each clip that wheel's push, and a strip or field
  its brightness, and leaves the rest of each clip's wheels alone.
- P24 [agent, GR-11] `set_video` takes each wheel's `x`, `y` and `master` from −1 to 1 and refuses
  a push past the rim by name (`video.wheels.lift must lie inside the unit circle (x² + y² ≤ 1),
  not x 0.9, y 0.6`), never moving it to the rim. A point on the rim is never refused. An action's
  end past the rim is kept, and stops at the rim as it plays.

*Curves*

- P25 [owner 2026-10-10, ADR grading-2] The tone curves are Master, Red, Green and Blue.
- P26 [agent, GR-12] A curve holds 2 to 16 points, passes through every one and never overshoots
  between two; past its end points a tone curve is flat. Master runs first and each colour then
  goes through its own channel. A straight curve does nothing and is not saved.
- P27 [owner 2026-10-11, GR-12 (2), as recommended] A press on the plot off any point adds a point
  on the curve under the press, selects it, and the same press drags it.
- P67 [agent, GR-12] On a straight channel nothing is written until the added point first moves.
- P28 [owner 2026-10-11, GR-12 (3), as recommended] ⌫ or ⌦, a double-click on a point and the
  Delete button remove the selected point, never below two: the keys beep and the button is
  disabled. A point is not deleted by dragging it off the plot.
- P29 [owner 2026-10-11, GR-12 (4), as recommended] A drag grabs a point where it stands, keeps it
  inside the plot and 0.001 short of its neighbours, and moves the end points too. ⌥ held moves it
  at a tenth.
- P68 [agent, GR-12] The arrow keys nudge the selected point by 0.01, with ⇧ by 0.1, one undo step
  each.
- P30 [owner 2026-10-11, GR-12 (5), as recommended] The channel picker's choice belongs to the
  window: Master when a window opens, kept across selections, never saved. A dot marks each
  changed channel.
- P31 [owner 2026-10-11, GR-12 (10), as recommended] The selected point's In and Out fields read
  0 to 1 at three decimals, not 0 to 255. They are held as a drag is, and blank and disabled with
  no point selected.
- P32 [agent, GR-12] A 17th point beeps. Every curve edit is one undo step named Curves. While a
  point is selected the plot has the keyboard (the arrows nudge, ⌫ deletes the point and not the
  clip); other keys still reach the editor, and Esc, another channel or another clip deselects.
- P33 [agent, FV-49] VoiceOver reads the picker as a radio group, "Curve channel", of six radio
  buttons, Hue and Sat spoken as "Hue vs Hue" and "Hue vs Saturation".
- P34 [owner 2026-10-14, GR-24] The curves gain Hue vs Hue and Hue vs Sat, and the plot has a
  hover readout and a ⇧ axis lock.
- P69 [agent, GR-24] Hue vs Hue and Hue vs Sat are two more cells of the picker (Master · Red ·
  Green · Blue · Hue · Sat).
- P35 [agent, GR-32] A hue curve lays the hues out from 0° to 360°: Hue vs Hue's height is a shift
  of −180° to +180°, Hue vs Sat's a gain of 0× to 2×. They run after the tone curves and before
  the look, and both read the colour's hue once, before either changes it. A shift keeps the
  pixel's brightness and gives up saturation only to stay in range.
- P36 [agent, GR-32] A straight hue channel shows its two points on the centre line. A point
  never crosses 0°/360°. The arrow keys nudge a hue by 1° (⇧ 10°) and a gain by 0.01 (⇧ 0.1), and
  points stay 0.1° apart.
- P37 [agent, GR-32] A hue curve never tints a grey: a colour whose strongest and weakest channels
  are within 2 % is left alone, and the effect is full from 6 %. The curve itself wraps, so a
  shift around red covers both ends of the plot.
- P38 [measured, GR-32] The shift is the pixel's own: under ±40° the measured hue is within 0.63°
  of the curve at ordinary saturation and 1.18° on every colour of a sweep, with brightness within
  half an 8-bit level.
- P39 [agent, GR-32] The readout shows the pointer's position and the curve's value there (`In
  0.42 → Out 0.47`, `Hue 34° → +12°`, `Hue 34° → ×0.80`), inside the plot only. With ⇧ held a
  drag locks to the axis it moved further along once it has travelled 4 pt; ⌥ and ⇧ combine.
- P40 [agent, GR-12] `set_video` writes a channel whole as a list of points, `null` removes it,
  and a list that changes nothing is stored as no curve. A bad list is refused by name and the
  curve stays (`video.curves.red needs 2 to 16 points, not 17`). A hue point takes 0 up to, not
  including, 360.
- P41 [agent, GR-12] With several clips selected an edit gives each clip the edited channel's
  whole curve and leaves its other channels; the plot draws the first clip's.

*The order, and where a grade reaches*

- P42 [agent, GR-32] A grade applies in one order whatever order it was made in: Color's four,
  Light, the wheels, the tone curves, the hue curves, the look. The tab lists Light above Color,
  but Color acts first.
- P43 [agent, GR-2] A neutral section does nothing: a clip with no grade renders byte for byte as
  it did before grading existed, and saves no grade keys.
- P44 [measured, GR-3] Stacked grades keep their levels: −1 EV then +1 EV kept all 256 of 256.
- P45 [agent, GR-2] Light acts after a clip's obscured regions and before Sepia and Noir, so hidden
  content is toned like the picture round it and those filters work on the graded colour. The
  chroma-key eyedropper sets Light and Color neutral while it picks.
- P46 [inferred] The preview, Save Frame and every export apply a grade the same way. A grade
  belongs to the clip, not its file: a split gives both pieces the grade, and a speed change or a
  relink keeps it.

*Animating a grade*

- P47 [agent, GR-11] Every Light and Color slider and each wheel's push and master ramp inside an
  action, by `actions.md` P7 and P20. A push travels in a straight line through the centre, not
  round the hues.
- P48 [owner 2026-10-11, GR-12 choice 9 (a)] A curve animates from no curve and back to none: a
  straight channel takes the other curve's points, and they ramp point by point, as two curves of
  the same count do.
- P49 [owner 2026-10-14, GR-24] Two curves of different point counts blend their values over the
  action, exact at both ends; curves of the same count keep the point-by-point ramp.
- P50 [agent, GR-34] With an action selected every curve edit goes to the action's end, a point
  added or deleted included.
- P51 [agent, GR-34] A split inside a blending action keeps the start curve on the first piece.
- P52 [agent, GR-34] After that split the first piece no longer changes, the second blends on over
  what is left, and nothing jumps at the cut.
- P53 [agent, GR-12] To animate a curve back to straight, a channel's Reset item or "Set end value
  to default" writes a straight curve to the action's end. The section's Reset slot reads Clear
  there (`actions.md` P24).
- P54 [agent, GR-11] While an action animates them, a disc shows a hollow square at the start
  value, the puck in the action colour and a coral mark at the playhead's value when it differs;
  a plot shows the start curve dashed and the edited curve in the action colour.
- P55 [agent, GR-2] The Color sub-tab's ◆N counts settings, not values: Light and Color together
  are one, Wheels one, Curves one.
- P56 [agent, GR-12] A curve in an action's end from an agent is moved into range as it plays. A
  list that still cannot make a curve (under 2 or over 16 points, or not rising after the move) is
  dropped, and the action ends with that curve straight.

*Copying a grade*

- P57 [inferred] Paste Attributes carries the grade with the rest of the clip's picture settings
  (Light, Color, Wheels, Curves, the look, filters, position and scale). It replaces and does not
  merge, and nothing pastes the grade alone; an agent sets a grade and nothing else with
  `set_video`.
- P58 [inferred] A grade inside an action does not travel (`actions.md` P37): the target takes the
  copied clip's own values. A clip holds one grade, and a grade moves between projects by copying
  a graded clip.

*Show Ungraded*

- P59 [owner 2026-10-09, GR-4] View ▸ Show Ungraded is a before-and-after switch, for the preview
  only.
- P60 [agent, GR-4] While it is on, every clip's Light, Color, Wheels, all six curves and look are
  neutral in the window's preview and the Preview Window, nested clips, matte clips, adjustment
  clips and an action's end included. Filters, the chroma key, opacity, blend, crop and placement
  stay.
- P61 [agent, GR-4] It is ⌃⌘U with a checkmark, and an "Ungraded" tag sits at the preview's
  top-left while it is on. It is not an edit: no undo step, per window, off when a project opens,
  never saved.
- P62 [agent, GR-4] It never reaches an export, Save Frame or the chroma-key eyedropper. An
  agent's `render_frame` ignores the switch and asks with `ungraded: true` (`agent-access.md` P51).
- P63 [inferred] The scopes read the preview's frame, so they measure the ungraded picture while
  it is on. A camera-log conversion on the media stays on. The switch is all or nothing.

## Accepted limits
- L1 [agent, GR-2] Light and Color are one setting inside an action: all thirteen sliders share
  one mark, and Remove from action or Clear on either section takes all thirteen out. Accepted
  "for the experiment".
- L2 [agent, GR-11] A wheel's push keeps a grey's brightness (Gamma within 2 levels of 255), not
  every colour's: pure red pushed toward red at Gain's rim rises about 21 levels.
- L3 [agent, GR-24] Every strength (Light's, the wheels', the hue curves') is a first number set
  on synthetic fixtures; none has been judged on real footage.
- L4 [owner 2026-10-15, GR-33] A project saved before Color's Hue changed draws a Hue other than
  0 differently now, with no migration: old files need no compatibility care.
- L5 [measured, GR-34] The halfway frames of a blend between curves of different counts differ
  from a point-by-point ramp, by up to 190 ten-bit levels at the 95th percentile of random pairs.
- L6 [agent, GR-34] The plot never draws the blended curve: it shows the action's start and end.
- L7 [agent, #722] A puck or a curve point adds up its travel, so a drag is back at its first
  value, and so no edit, only when the travel sums to nothing, not when the pointer returns.

## Not wanted
- N1 [owner 2026-10-14, GR-27] An Offset wheel: Color's Brightness is its master, Temperature and
  Tint already shift every level, and a fourth disc squeezes the row. A road map that would build
  it asks the owner first (CJ-1).
- N2 [owner 2026-10-14, GR-30] A histogram behind the curve plot: the scopes see the frame after
  the curve, so it would move as the curve is dragged. The same CJ-1 note applies.
- N3 [owner 2026-10-09, GR-1] A shape mask of the grade's own: it left the trial, since a matte
  track over an adjustment clip limits a grade to a shape.
- N4 [measured, GR-24] Resampling the shorter curve onto the longer one's points for an action
  (#271's own design): it moved the curve at the action's start, by a median 27.7 and up to 775
  ten-bit levels over 1,000 pairs.
- N5 [agent, GR-11] Wheels in linear light, and ⌥ fine drag on an ordinary slider: the wheels work
  on encoded values, and ⌥ is for pucks, wheel strips, curve points and qualifier handles.

## Deferred
- D1 [agent, GR-24] A Hue vs Luma curve: "not now" (choice 5a, taken as recommended with the rest
  of the tier). It follows on the hue curves with no new design, and waits only on being asked.
- D2 [owner 2026-10-10, GR-1] Adjusting the grade after other people's feedback ("I'll get
  feedback later from others and we can adjust"); GRD-10 is that check.

## Open
- Intent: who grading is for and how it must feel are in no record. The trial asked whether it is
  "worth having"; a session note of 2026-10-01 (not in a repo document) adds "or makes the tool
  more complicated than necessary". For someone who is not an editor, are a look or the Assistant
  the expected door, with wheels and curves for those who want them? Is that right?
- A session note of 2026-10-10 (not in a repo document) has the owner asking for tier 2 without
  waiting: "I won't have feedback until we're live, which is weeks from now at least".
- GR-2 credits its inspector paragraph to eight owner choices and GR-4 its entry to eleven, without
  listing them. This brief tags only the sub-tab with its two sections and the preview-only switch
  as the owner's (the archived road map's choices 4 and 2); the rest of both is tagged `agent`.
- GR-32 calls seven choices, and GR-34 two, "the owner's choices … as recommended", but the phase
  handoffs show both lists were taken as recommended with no answer (GR-32's date is the tier-4
  brief's, a day before its choices were written). So the lines that rest on them are tagged
  `agent`. Were they ever put to the owner, and does the owner accept them? GR-35, in
  `qualifiers.md`, has the same wording and the same gap.
- GR-24 lists "Hue vs Luma not now" (choice 5a) among the owner's choices of 2026-10-14; the
  archived road map says 5a was "not asked separately, taken as recommended", so the line in
  Deferred is tagged `agent`. Does the owner want Hue vs Luma later, or not at all?
- The limit in L1 was accepted "for the experiment", which is over. Does the owner accept that
  thirteen sliders leave an action together?
- `color/color-tab` keeps the Color sub-tab for a video clip selected with an audio-only clip;
  GR-2 says every selected clip must have source pixels. The app does what the page says.
- `color/color-tab` says a new selection returns to the clip's first sub-tab; that sentence changes
  when `editor-window.md` P26 is built.
- Things the pages say Frame Job does not have, which no record turned down: a white-balance
  eyedropper, automatic balance and shot matching (`color/light`); nodes or a layer mixer
  (`color/color-tab`); a luma curve, Luma vs Sat and Sat vs Sat (`color/curves`,
  `color/hue-curves`); saved grades, versions, stills and `.cube` export (`color/copy-a-grade`); a
  split screen, a wipe or a one-clip bypass (`color/show-ungraded`). Not wanted, deferred, or only
  not built?
- `color/curves` documents that a double-click on the plot away from the curve adds two points
  side by side; GR-12 (7) says only "no double-click reset in the plot". Intended?
- `color/wheels` says letting go of ⌥ before the mouse sends a strip's knob back under the
  pointer; no record covers it.
- GRD-1, GRD-12 and GRD-13 (Light, the wheels and curves on real footage) have no reported run;
  GR-1 says GRD-1…GRD-6 "were not reported".
