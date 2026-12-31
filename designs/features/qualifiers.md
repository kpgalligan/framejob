# Qualifiers

Covers: Qualifiers
Decision records: `designs/spec/11-decisions/grading-2.md` (GR-13, and the file's opening paragraph
for the tier-2 choices), `grading-4.md` (GR-24's T4-4 item, GR-28, GR-35, GR-36, GR-38), `hdr.md`
(HD-2), `hdr-2.md` (HD-13 (h)), `chrome-inspector-keys.md` (CI-14, as GR-36 extends it),
`deepening-8.md` (#730 (c), #781); `designs/adr/grading-2.md`, `designs/adr/grading-4.md`; issues
#688, #862, #869 and #870 (the owner's answers of 2026-12-30)

## Intent
A person grading a picture changes one colour and leaves the rest alone. The tier-2 brief's own
example, which the owner took as recommended on 2026-10-10: "Make the skin warmer" is an adjustment
clip over the footage with a colour range picked, and with a shape on a matte track above it the
grade is limited to a region as well (`archive/grading-2.md`, "The owner's choices", choice 4). The
range is picked by clicking the colour in the preview, and Show Selection shows what was caught
(`color/qualifiers`). MAP.md's person publishes video and is not an editor; whether they are
expected to tune ranges themselves, and how the feature must feel, is in no record; see Open.

## Promises
- P1 [owner 2026-10-10, ADR grading-2] A qualifier attaches to adjustment clips only (tier-2
  choice 4a, accepted as recommended).
- P2 [owner 2026-10-10, ADR grading-2] It is hue, saturation and luma ranges, built with no
  extras: each extra is its own issue once there is feedback (choice 7, accepted as recommended).
- P3 [agent, GR-13] On any other clip `set_video`'s `qualifier` is an error in the rule's sentence,
  "clip 7 is not an adjustment clip and cannot take a qualifier". A `null` or neutral qualifier on
  any clip changes nothing and makes no undo step.
- P4 [owner 2026-10-11, GR-13] How a range reads (G2-4's choices 1 and 3, accepted as
  recommended): a hue range is fully picked across its Width about its Center, saturation and
  luma from Low to High, luma being Rec. 709 Y′. Soft is a smooth fall-off outside each edge,
  and a hard edge at 0.
- P5 [owner 2026-10-11, GR-13] A hue range fades out below a chroma of 0.06 and picks nothing at
  0.02 or less, so no grey is picked by hue. Invert takes the whole selection, so greys come in
  under an inverted hue range (choices 1 and 3).
- P6 [agent, GR-13] The ranges read the picture behind the clip as it is before the clip's
  grade, so the grade never moves what it selects. A pixel must fall in every range that is on,
  soft edges multiplying; with no range on everything is picked.
- P7 [agent, GR-13] Saturation is HSV saturation, so a dark, fully saturated red reads as
  saturated. Near-black reads as unsaturated (full at a brightness of 0.10, none at 0.03 or
  less), so shadow noise is not picked.
- P8 [agent, GR-13] The selection multiplies with the clip's Strength and with a matte track
  cutting the clip, so a shape and a colour range together limit the grade. A qualifier alone
  draws nothing: an adjustment clip with no grade stays a no-op.
- P9 [agent, GR-13] Ticked on, a range starts at its default: hue Center 30°, Width 50°, Soft 25°
  (skin); saturation and luma Low 0, High 1, Soft 0.1, which pass everything until narrowed. A
  range that is off is not stored, so unticking forgets its numbers.
- P10 [agent, GR-13] For an agent the bounds are Center 0–360 (360 is 0), Width 0–360, hue Soft
  0–180, Low, High and Soft 0–1, and Low no greater than High. `set_video` refuses a number
  outside them by key and value ("video.qualifier.hue.center must be between 0 and 360, not
  400"), never clamps it; `{hue: {}}` turns a range on, a partial range merges, `{hue: null}`
  turns it off.
- P11 [agent, GR-13] An action's end is the exception to that refusal (X1's twist): its numbers
  are brought to their bounds, the centre wrapped into 0–360, a Low above High sets High to Low,
  and a number that is not a number removes its range (until P54 is built).
- P12 [inferred] In the inspector a number typed outside a field's range is held at the nearest
  end. A typed Low is held at or below High and a typed High at or above Low, and a drag stops at
  the same point (`color/qualifiers`).
- P13 [owner 2026-10-11, GR-13] The Qualifier section (choices 5 to 7, accepted as recommended)
  is on the Color sub-tab of adjustment clips only, after Adjustment, closed until opened. It
  holds, per range, a checkbox, a strip and three fields (Center, Width, Soft in whole degrees;
  Low, High, Soft to two decimals), then Invert, Pick from Canvas and Show Selection.
- P14 [owner 2026-10-11, GR-13] Its header reads "off" or the ranges that are on ("hue · sat ·
  luma"), plus " · inverted". Reset clears every range and Invert as one undo step, "Qualifier"
  (choices 5 to 7).
- P15 [owner 2026-10-11, GR-13] A strip draws its own scale: the hue spectrum, neutral to red, or
  black to white, dimmed 60 % outside the range and 30 % across the soft bands. A block knob
  drags the hue width evenly about the centre, or Low or High; a small square drags the softness;
  the band's body moves the range, hue wrapping round (choices 5 to 7).
- P16 [owner 2026-10-11, GR-13] On a strip, ⌥ moves a handle at a tenth of the speed and a
  double-click puts that range back to its default. Each drag is live and is one undo step named
  after the range (choices 5 to 7).
- P17 [owner 2026-10-11, GR-13] With several adjustment clips selected the section draws the
  first clip's values with the mixed badge, and a write sends that range whole to every selected
  clip (choices 5 to 7).
- P18 [owner asked 2026-12-28, #730] On a mixed row a range's field asks only about the number it
  writes (`editor-window.md` P21 holds what counts as an edit there).
- P19 [inferred] A press within 5 pt of a handle grabs it, the knob winning over a square; a press
  outside the band and away from every handle does nothing. A strip whose range is off is dimmed
  and ignores presses, and its fields are greyed. A saturation or luma band moved by its body
  stops at the ends of the scale with its width kept.
- P20 [inferred] Ticking or unticking a range, and a number typed into one of its fields, is one
  undo step named after the range. A row's Reset to default turns its range off, where a
  double-click on the strip leaves it on at its default.
- P21 [owner 2026-10-14, GR-24] The qualifier has a cleanup blur of its selection (#268), worked
  at full resolution (tier-4 choices 1a and 6a, accepted as recommended).
- P50 [agent, GR-24] The cleanup blur blurs the selection only, never a matte's edge.
- P22 [agent, GR-35] The Blur row shows 0–100 %, and 100 % is a Gaussian of σ 24 canvas pixels.
  It is the house slider and field, reset by its default and by the section's Reset, with no
  ⌥-fine drag and no double-click; a blur set with no range on is kept and saved and draws
  nothing.
- P23 [agent, GR-35] Blur is 0 by default and measured on the canvas, so a Half or Quarter preview
  blurs the same share of the picture as an export. For an agent `blur` is 0–1 and a number
  outside is refused ("video.qualifier.blur must be between 0 and 1, not 1.5"). The blur goes
  where the qualifier goes (Show Ungraded, Paste Attributes, Show Selection's picture), and a
  pick leaves it alone.
- P24 [agent, spec §4.3b] The Blur field's quick values are 0, 25, 50, 75 and 100, a change is
  one undo step named "Qualifier Blur", and the header adds " · blur 40%" while the blur is above
  0. Reset also sets the blur to 0.
- P25 [owner 2026-10-11, GR-13] Pick from Canvas (choice 8, accepted as recommended) is one click
  on the preview. It samples the picture behind the clip, with the clip and every layer in front
  of it left out; it is one undo step, "Qualifier", and Esc or a selection change cancels it.
- P26 [owner 2026-10-11, GR-13] A pick turns hue and saturation on, centred on the colour. A
  range already on keeps its width and softness; one that was off takes hue 30° wide and 15° soft,
  saturation ±0.15 and 0.1 soft. Luma is re-centred only if it was already on (choice 8).
- P27 [owner 2026-10-11, GR-13] A pick on a colour with a chroma under 0.06 turns hue off, and a
  pick never changes Invert (choice 8).
- P28 [agent, GR-13] A picked saturation or luma range that would cross 0 or 1 is shifted back
  inside with its width kept, so the colour stays inside it though no longer at its centre (pure
  red gives saturation 0.7–1).
- P29 [agent, GR-13] With the playhead off the clip nothing is left out, and a pick samples the
  frame as it is drawn.
- P30 [agent, GR-38] While a pick waits the preview's hint reads "Click to pick the color to
  qualify · Esc to cancel", and the button's tooltip "Click the preview to center the ranges on a
  color (Esc cancels)".
- P31 [inferred] Pressing Pick from Canvas again cancels the pick. A click in the area around the
  picture beeps and the pick stays on. Starting a pick ends the chroma key's eyedropper or a Zoom
  to Region drag, and starting one of those ends a pick.
- P32 [inferred] With several adjustment clips selected a pick samples behind the first and writes
  the same ranges to all. Show Ungraded and Show Selection do not change what is sampled, and a
  selection that changes while Frame Job is sampling beeps and changes nothing.
- P33 [inferred] No agent tool clicks the canvas: an agent writes the ranges itself with
  `set_video`, or `set_action_end` for an action's end (X3 holds through those two tools).
- P34 [agent, #781] A pick that ends with only adjustment clips selected hands the keys to the
  canvas, so Space still pans there.
- P35 [owner 2026-10-10, archive/grading-2.md] Show Selection draws the picked range white and
  the rest black in the preview, never in an export, is not saved, and is off when a project
  opens (tier-2 choice 5, accepted as recommended).
- P36 [owner 2026-10-11, GR-13] It is View ▸ Show Selection, after Show Ungraded and with no
  shortcut, and the section's switch: one checkmark toggle (choice 9, accepted as recommended).
- P37 [owner 2026-10-11, GR-13] It is bound to one clip: turning it on takes the first selected
  adjustment clip, a selection change moves it to the first selected adjustment clip or turns it
  off when there is none, and the menu item is disabled while it is off with no adjustment clip
  selected (choice 9).
- P38 [owner 2026-10-11, GR-13] The Preview Window and the scopes see it, and a "Selection" tag
  sits beside "Ungraded" in the preview (choice 9).
- P51 [agent, GR-13] It is per window; an export, Save Frame…, the look gallery, the chroma
  eyedropper and `render_frame` never see the switch.
- P39 [owner 2026-10-11, GR-13] `render_frame {selection: <clip id>}` asks for the same picture,
  whatever the switch is. An id naming no adjustment clip of the project is refused naming
  `selection`, and the answer says ", drawn as clip N's qualifier selection (white fully graded,
  black untouched)" (choice 9).
- P40 [agent, GR-13] The picture is opaque grey, partial where the grade applies in part, with the
  matte in it and the Strength not applied. Layers in front of the clip are left out, it draws
  even when the clip's grade is neutral, and it is black when the clip is not on the frame.
- P41 [agent, GR-13] Show Ungraded keeps the qualifier: with both switches on, the selection is
  worked out from the ungraded picture behind the clip.
- P42 [owner 2026-10-11, GR-13] Inside an action two ranges interpolate number by number, and a
  range turned on or off, and Invert, switch at the action's end. The hue centre takes the short
  way round, 350° to 10° through 0° and never through 180°: choice 11, which the owner changed
  to this.
- P43 [owner 2026-10-11, GR-13] A keyed strip draws its band in the action's colour with the
  row's mark (choices 5 to 7).
- P52 [agent, GR-13] Two centres exactly 180° apart go linearly, and an action keys the whole
  qualifier as one.
- P44 [agent, GR-35] Inside an action the blur interpolates whenever both ends hold a qualifier,
  an absent blur reading 0; a qualifier turned on switches at the end, as a range does.
- P45 [agent, GR-36] With an action selected, unticking a range keys it off at the action's end
  (#480): the box reads unticked at any playhead, the picture holds the range until the end and
  drops it there, and ticking again puts it back on at the clip's numbers. A pick on a near-grey
  keys Hue off at the end the same way.
- P46 [agent, GR-36] `set_action_end`'s `off` takes `video.qualifier.hue`, `.saturation` and
  `.luma`. Any other third part, `invert` and `blur` included, is refused naming the three.
- P47 [owner 2026-10-11, GR-13] Paste Attributes (choice 10, accepted as recommended): onto a
  picture clip the qualifier is dropped, which `paste_attributes`' description says and its
  answer does not; onto an adjustment clip from a picture clip the target keeps its own; between
  adjustment clips it is copied. (Telling the person: P55.)
- P48 [agent, HD-2] In an HLG project the qualifier's luma uses BT.2020's weights in
  place of Rec. 709's; an SDR project's selection is unchanged.
- P49 [agent, HD-13] In an HLG project the ranges read the HLG values and a pick stores the HLG
  value it reads, so ranges are picked again after a project's dynamic range is switched; the
  tool's description says so.
- P53 [owner 2026-12-30, #688] The closed section's header keeps its words (the P14 line, with
  the blur of P24) and shows them whole: the fix makes room first, by the header's full width, a
  second line or the full text on hover, and comes back to the owner only if that fails
  (accepted as recommended). (Not yet built: today the header can be cut off, hiding the blur.)
- P54 [owner 2026-12-30, #869] An action refuses a Qualifier number the clip itself would refuse,
  the same way the clip does, in place of quietly adjusting it (X1; accepted as recommended).
  (Not yet built.)
- P55 [owner 2026-12-30, #870] Paste Attributes still leaves the Qualifier out when pasting onto
  a picture clip (the P47 line), and the person is told, not only an agent (X1; accepted as
  recommended). (Not yet built.)

## Accepted limits
- L1 [agent, GR-13] Both guards (chroma 0.02 to 0.06, near-black 0.03 to 0.10) are first numbers
  set on synthetic cards, to be judged on real footage by GRD-14 and changed by amending GR-13.
- L2 [agent, GR-35] The blur's 24 pixels at 100 % is a first number too, for GRD-14. A blurred
  qualifier takes a real share of a heavy 4K frame's time, paid only by a clip that uses it.
- L3 [measured, ADR grading-4] That share: a blurred qualifier costs 0.10 to 0.12 ms more than
  the unblurred one at 1080p and 0.32 to 0.48 ms more at 4K, across σ 2 to 24.
- L4 [agent, ADR grading-2] How soft a range should be and how other editors' qualifiers behave
  were taken from general knowledge, not checked against those products.

## Not wanted
- N1 [owner 2026-10-14, GR-28] A qualifier on picture clips (#269, tier-4 choice 7a): a clip
  holds one grade, so a qualifier there would limit its only grade, and an adjustment clip is the
  secondary. Since CJ-1 it is no longer ruled out, only not built, and building it asks the owner
  first.
- N2 [owner 2026-10-11, GR-13] A hue centre animated the long way round the spectrum: the owner
  changed choice 11 to the short way round, so 350° to 10° passes 0° and never 180°.
- N3 [owner 2026-10-14, GR-24] A cleanup blur worked at half resolution: choice 6a took full
  resolution; the reason is not in the entry.
- N4 [agent, GR-35] Denoise, clean black and clean white beside the blur, a blur of the matte's
  edge, and ⌥-fine or double-click on the Blur slider: only the range strips have those gestures.
- N5 [agent, HD-13] Reading the qualifier through the SDR un-lift in an HLG project: everything
  above SDR white would read as 1, so a luma or saturation range could not separate the highlights
  an HLG grade exists for.

## Open
- Intent: no record says who picks and tunes a range, or what it must feel like. Best reading: a
  person who wants one colour changed clicks it in the preview, checks Show Selection and is done,
  or asks an agent, which has no way to click and must write numbers. Is that right, and should
  an agent get a way to pick a colour from a frame?
- No record says anyone has graded real footage with a qualifier: GRD-14, GRD-15 and GRD-20 are
  the owner's, every proof used synthetic cards, and the line under Accepted limits about first
  numbers waits on them.
- GR-13 says it was recorded from the owner's answers to G2-4's thirteen choices, but the text of
  those choices is not in a repo document (it is in the pipeline's folder outside the repo). GR-13
  marks its bullets with choices 1, 3 and 5 to 11 only. This brief tags a marked bullet `owner`,
  less the two calls GR-13 gives to the orchestrator (HSV saturation with its near-black guard,
  the pick's shift inside 0–1) and less what a check against that text found the choices never
  held (the lines P6, P51 and P52), and an unmarked one `agent`: the defaults, the bounds, the
  refusal on other clips, what Show Selection's grey holds. The owner left all of those as agent
  defaults on 2026-12-30 (#862).
- GR-35 gives "the owner's choices (as recommended)" for the Blur row with no date. The phase's
  own spec, outside the repo, lists them as going ahead on the recommendation and holds no
  answer, so the P22 line is tagged `agent`. The owner left them as agent defaults on 2026-12-30
  (#862), and likewise the BT.2020 luma of an HLG project (the P48 line, HD-2).
- Where the person is told that Paste Attributes left the Qualifier out, and whether the tool's
  answer says it too, are for #870's fix. What a project already saved with an out-of-range
  number at an action's end plays is for #869's.
- Spec §4.3b captions the hue field "Centre" and gives the fields 41 pt; GR-13 says "Center"
  (#526) and 40 pt. The app writes "Center" at 41 pt, and #662 reports that width cutting a
  two-decimal value's last digit.
- `color/qualifiers` says that when a range runs to the end of its scale, as Saturation and Luma
  do at their defaults, the softness square sits on the knob and cannot be grabbed, so the Soft
  field is the way in. No record decided that; is it accepted?
- The strip's 5 pt grab distance, a row's Reset to default turning its range off, the pick's
  beeps and the rule that only one canvas tool waits at a time are stated only on the pages.
- `color/qualifiers` says Reset shows "as long as no action is selected" and does not say what
  the slot does then; `actions.md` has it read Clear while the action animates the qualifier.
