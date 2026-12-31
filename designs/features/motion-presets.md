# Motion presets

Covers: Motion presets
Decision records: `designs/spec/11-decisions/effects-motion.md` (R5-1, R5-4, R5-5, E2-27),
`deepening.md` (D7-3), `deepening-8.md` (#758, #772), `grading.md` (GR-6); spec §4.3, §5.2, §5.3,
§6a, §6b, §6e, §7.3, §9; `designs/adr/roadmap-05-transitions-motion.md` (its "orig §5b" holds every
preset number, §5c how they add up, §8 the defaults), `designs/adr/effects-survey.md`

## Intent
A person, or an agent driving Frame Job, gives a clip a ready-made entrance, exit or continuous
movement by saying what the clip does, not where it is: the preset is tied to the clip's two ends,
so it goes with the clip through a trim and there is nothing to place again
(`motion/motion-presets`, spec §5.2). Presets came out of the survey of 2026-09-15, which the owner
asked for: a review of Concat's transitions, effects and filters and designs for the equivalents
(`effects-survey` ADR); road map 5's E2 built them. Frame Job is for someone who publishes video
and is not an editor (MAP.md). What a preset must feel like, and whether its numbers are right, is
in no record; see Open.

## Promises

*What a preset is*
- P1 [agent, spec §5.2] A clip has three preset slots and all three can run at once: In, an
  entrance over a duration from the clip's first frame; Out, an exit over a duration back from its
  last; During, a movement over its whole length with an amount and a period.
- P2 [agent, R5-1] In and Out take one of nine kinds (Fade, Zoom In, Zoom Out, Slide Left, Slide
  Right, Slide Up, Slide Down, Spin, Pop) and During one of five (Pulse, Shake, Spin, Bounce,
  Drift). Both lists are closed, and a kind outside them is refused.
- P3 [agent, spec §7.3] A preset moves the clip's layer, so every clip that draws one takes it, a
  graphic (G-10) and a nest clip included; a nest clip's preset moves everything inside together.
- P4 [agent, GR-6] On an adjustment clip a preset's movement is kept and does nothing. Only its
  fade works, and it fades the grade's strength.
- P5 [inferred] A preset moves the picture only. A Fade leaves the clip's sound as it is.

*What is drawn*
- P6 [agent, R5-4] A preset is drawn and never read back: the preview, `render_frame` and every
  export show the clip moving, while `get_project`, the inspector's fields and every edit read the
  clip un-moved. `actions.md` P14 and N3 hold that no action animates a preset.
- P7 [agent, R5-5] A preset depends only on the time inside the clip, with no randomness: a frame
  renders the same bytes every time, the preview and the export agree, and two clips with the same
  preset move alike. Shake is a fixed pattern.
- P8 [agent, roadmap-05-transitions-motion] A preset sits on top of the clip's own placement and
  its actions, and the three slots add up the same way: scale and opacity multiply, rotation and
  offset add. A clip at 50% opacity fades in to 50%.
- P9 [agent, roadmap-05-transitions-motion] A preset that sizes or turns the clip does so about its
  visible centre, after any crop, and the drawn size stays within the 1% to 1,000% Scale allows.
- P10 [agent, roadmap-05-transitions-motion] A slide starts or ends with the clip's drawn box just
  off the canvas edge, measured with its scale, rotation and crop from wherever it sits. Inside a
  nest the edge is the nest's own canvas.
- P11 [agent, roadmap-05-transitions-motion] An In starts fast and slows; an Out starts slow and
  speeds up. Zoom In grows at both ends (from 60%, or to 140%), Zoom Out shrinks (from 140%, or to
  60%) and Spin makes half a turn clockwise from or to 30% size, each with a fade. A slide never
  fades. Pop overshoots to about 110% and fades over a quarter of its duration.
- P12 [agent, roadmap-05-transitions-motion] At an Amount of 100%: Pulse grows 20% and comes back
  once a period; Shake moves up to 4% of the canvas's shorter side; Spin makes two turns a period;
  Bounce hops 8% of the canvas height once a period; Drift grows 24% over the whole clip and
  ignores Period. Amount scales each, and 0% keeps the kind and moves nothing.
- P13 [agent, roadmap-05-transitions-motion] Every During movement is nothing on the clip's first
  frame, so a clip starts exactly where it is placed. A During never changes opacity.
- P14 [agent, roadmap-05-transitions-motion] An Out ends at the end of the clip's last frame, not
  on it: that frame still shows a sliver of the clip, and a Fade is not quite transparent there.
- P15 [agent, spec §5.2] An In and an Out that together outlast the clip are both kept and play
  shortened in proportion, so the entrance ends on the frame the exit begins. Nothing is refused,
  and the stored durations play in full again once the clip is long enough. X1's twist: nothing
  stored is changed, and P31's overlapping wedges say it.

*Defaults and ranges*
- P16 [agent, roadmap-05-transitions-motion] A slot filled from empty starts at 0.5 s for an In or
  an Out, and at 50% with a 1 s period for a During.
- P17 [inferred] In the section In Duration, Out Duration and Period run 0.1 to 10 s, and Amount
  0 to 100%. The quick picks are 0.25, 0.5 and 1 s for a duration, 25, 50, 75 and 100% for Amount,
  and 0.25, 0.5, 1 and 2 s for Period.
- P18 [agent, spec §6a] The two durations and the period land on the project's frame grid, and a
  period under one frame becomes one frame, so the value read back can differ from the one sent.
  A refusal names the number the caller sent.
- P19 [agent, spec §5.2] An agent is not held to the section's ranges: any duration of zero or
  more and any period above zero is taken. An amount outside 0 to 1 is refused. X3's twist: an
  agent can store an In or Out the section cannot, one of zero length, and P33 makes it visible.
- P20 [agent, D7-3] A change of the project's frame rate moves the durations and the period onto
  the new grid. An In or Out may land on zero, a period never under one frame, and neither
  duration is tied to the clip's length.

*Setting one*
- P21 [agent, spec §4.3] Motion presets is the last section of the Clip sub-tab, shut by default:
  In, In Duration, Out, Out Duration, During, Amount, Period and Preview. Period is dimmed for
  Drift, which keeps its value.
- P22 [agent, spec §9] Clip ▸ Motion ▸ has In, Out and During, each listing its kinds and then
  None, with no key equivalents. `editor-window.md` P24 holds which clips the menu and the marks
  speak for (#772): only those whose picture shows.
- P23 [inferred] In each submenu a checkmark is on the kind every clip it acts on shares, on None
  when none of them has that slot, and on nothing when they disagree.
- P24 [agent, E2-27] Choosing another kind keeps what the slot had: an In or Out its duration,
  zero included, and a During its amount and period. Going through None clears them.
- P25 [agent, spec §4.3] Every write is one change per clip, so with several clips selected each
  keeps its other slots, and the whole selection is one undo step.
- P26 [inferred] With several clips selected, In Duration, Out Duration, Amount and Period change
  only the clips that have that slot. The rows show the first clip's values, and are dimmed by the
  first clip alone.
- P27 [agent, #758] The header's Reset shows when any selected clip has a preset and clears all
  three slots of each. Its summary is the first clip's, or "mixed" where that would hide another
  clip's presets.
- P28 [inferred] The summary names the slots in use, as in "in fade · out slide left · pulse", and
  reads "off" with none.
- P29 [agent, spec §4.3] Preview, in the section and at Clip ▸ Motion ▸ Preview, sets the in/out
  range to the clip, turns Loop on, puts the playhead at the clip's start and plays. The range and
  Loop stay until the person clears them, and a range already set is replaced.
- P30 [agent, #772] Clip ▸ Motion ▸ Preview is on only when a selected clip shows a picture, and
  previews the first one that does; the section's Preview is dimmed for a clip whose picture is
  off.

*On the timeline*
- P31 [agent, roadmap-05-transitions-motion] A clip's name strip draws a wedge at each end for an
  In and an Out, as long as the stored durations, and a wave symbol for a During (spec §4.3). The
  wedges are not shortened by P15, so two that overlap say the presets are too long. `actions.md`
  P34 holds the Clip tab lane's wedges.
- P32 [inferred] A wedge is at least 2 pt wide and never wider than the clip, and the wave symbol
  is left out on a clip too narrow for it.
- P33 [agent, E2-27] An In or Out of zero length is kept and does nothing, and Frame Job says so:
  no wedge, "(inactive)" after its kind in the summary and the menu ("(some inactive)" when only
  some of the clips), and a note at the top of the section. Raising the duration brings it back;
  None or Reset removes it.

*What edits do to a preset*
- P34 [agent, spec §6b] A split gives the first half the In and the second the Out, so the cut
  plays no exit and entrance. Both halves keep the During, and it starts again in the second.
- P35 [agent, roadmap-05-transitions-motion] A change of speed or a rate stretch does not rescale
  a preset. Duplicate, Detach Audio and Paste keep it, and Paste Attributes copies it with the
  picture settings (spec §6b). `freeze-frame.md` P9 and `backgrounds.md` P19 hold the two that
  leave it behind.
- P36 [inferred] A trim leaves each preset at its edge with its length.
- P37 [agent, roadmap-05-transitions-motion] A drag on the canvas begun while a preset is moving
  the clip starts from the clip's un-moved place, and the preset goes on playing on top.
- P38 [agent, roadmap-05-transitions-motion] Zoom to Region on a clip with a During works its zoom
  out without the movement and says so: "This clip has During motion — the zoom is solved without
  it".

*For an agent*
- P39 [agent, spec §6e] An agent sets presets with the `motion` key of `set_video`; there is no
  tool of their own. A slot left out keeps what is stored, a slot set to `null` is cleared,
  `{motion: null}` clears all three, and a motion with no slot left reads back as `null`.

## Accepted limits
- L1 [agent, roadmap-05-transitions-motion] A slide on a text clip starts or ends half a canvas
  past the edge, since the text's drawn size is not known where the slide is worked out. Text wider
  than the canvas can still show at a slide's far end.
- L2 [agent, roadmap-05-transitions-motion] A During starts again at every cut, so Remove Silences
  on a clip with Pulse or Drift jumps at each cut. Nesting the pieces and moving the nest clip is
  the way round it (`motion/during-presets`).
- L3 [agent, roadmap-05-transitions-motion] A split inside an entrance or an exit plays the kept
  half's preset shortened (P15) when the half is shorter than it.
- L4 [agent, roadmap-05-transitions-motion] A preset has no settings beyond its duration, or its
  amount and period, and its path is not drawn on the canvas.
- L5 [agent, roadmap-05-transitions-motion] X2's twist: one change is named by its door, "Set
  Motion" from the menu, the row's own name ("Motion In", "Motion Amount") from the section and
  "Video Properties" from an agent.

## Not wanted
- N1 [agent, R5-1] A preset package, a person's own shader or an expression language: presets stay
  two closed lists until a road map amends R5-1. CJ-1 lifted the plug-in non-goal without
  scheduling one (`filters.md` N2).
- N2 [agent, spec §5.2] Refusing an In and an Out too long for the clip: too long is a fact about
  this clip, and a later trim would undo the refusal's reason.
- N3 [agent, E2-27] Hiding or dropping an In or Out of zero length: it stays legal and stored, and
  the UI names it and says it is inactive, not treating the slot as empty.
- N4 [agent, effects-survey] A preset number, curve or table taken from Concat, which is
  AGPL-3.0: every number is Frame Job's own.

## Open
- Intent: no record says who presets are for or what they must feel like. Best reading: the person
  MAP.md names picks a move from a list and never places or re-times it, and an agent sets it in
  one call. Is that right?
- The preset numbers (P11, P12, P16) were written as starting points to be tuned by eye by a
  person at the machine (the road map 5 ADR's orig §5b, §6g). `docs/manual-checks.md` MOT-1 is that
  check, and no record says it has been run. Are the numbers right, and does Pop read as a pop?
- The road map 5 ADR says the agent's handler fills a slot the caller left out with `null`
  (replace-whole). Spec §6e, the pages and the handler say the slot keeps what is stored (P39).
  The ADR is stale there.
- The same ADR still lists, under "Known limits" and "Open items", a pasted clip that is not
  range-checked and so blocks a Clip ▸ Motion change. #62 is closed and spec §6b now checks a
  pasted clip.
- `motion/motion-presets` does not say the section's Preview is dimmed for a clip whose picture is
  off (#772, P30).
- An agent's `set_video` writes a preset on a clip whose picture is off, where the menu passes
  such a clip over (#772). No record says whether that is meant; the section writes it too
  (`editor-window.md` P24).
- The lines tagged `inferred` (the section's ranges and quick picks, the checkmark, the summary's
  words, which clips a row changes with several selected) have no decision record.
