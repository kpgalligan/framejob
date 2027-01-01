# Adjustment clips

Covers: Adjustment clips
Decision records: `designs/spec/11-decisions/grading.md` (GR-1, GR-6; GR-7 for the look),
`grading-2.md` (GR-11, GR-12 and GR-13 as they amend GR-6), `grading-4.md` (GR-32, the same),
`deepening-5.md` (#536), `deepening-7.md` (#740), `written-filters.md` (WF-15, every filter and a
Filters section; not built); `designs/adr/grading.md`, and the original it
points at, `archive/grading.md` ("The owner's choices", and the records of GR4a and GR4b), for
which choices were the owner's, and `archive/grading-owner-choices.md` (GR4's twelve choices as
they were put to the owner on 2026-10-10); `docs/manual-checks.md` GRD-3, GRD-7, GRD-9; issues
#879 (the owner's answers of 2026-12-31), #886 and #903 (the same day's answers on filters)

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) grades a whole
scene, or a whole video, in one place: a clip with no picture of its own that changes everything
behind it for as long as it lasts (`color/adjustment-clips`). It is also how a graphic, text, a
shape or a nest is graded, since none has a Color tab, and how a grade is held to part of the
picture: a matte track over it does the job of a shape mask (GR-1), and a qualifier attaches to
it and to nothing else (`qualifiers.md` P1, N1). It came in with the grading trial and was kept
on the owner's verdict (GR-1, 2026-10-10), though the owner ran neither of the trial's two tasks
that use it (`designs/adr/grading.md`). How it must feel is not recorded; see Open.

## Promises

*What it is*
- P1 [owner 2026-10-10, GR-1] Adjustment clips are in Frame Job: they were part of the grading
  trial's tier 1, which the owner's verdict kept.
- P2 [owner 2026-10-09, archive/grading.md] An adjustment clip changes everything drawn behind it
  in its own container, on every track. Its strength is its opacity, which can be animated.
  (The road map's choice 7, accepted as recommended.)
- P3 [owner 2026-10-10, GR-6] "Behind" is every lower track and the canvas background, across the
  whole frame, at each instant the clip lasts. A track in front is never graded. (GR4's choice 7,
  accepted as recommended.)
- P32 [agent, GR-6] Where the picture behind is transparent it stays transparent.
- P4 [agent, GR-6] What it applies is the grade a picture clip has (Light, Color, Wheels, Curves
  with the hue curves, and a look; `grading.md`) and the four point filters (`filters.md` P23).
  With no grade and no point filter it changes nothing: the frame is the one drawn without it.
  (The filters are to be all of them: P38, not yet built.)
- P5 [owner 2026-10-10, GR-6] Split, trim to any length, move, ripple, insert time, close gap and
  duplicate work on it on the main timeline (copy and paste:
  `copy-paste-and-paste-attributes.md` P13); a split gives two adjustment clips and divides the
  actions. (GR4's choice 9, accepted as recommended.)
- P33 [agent, GR-6] It has no file, no size and no media length, which is why it trims to any
  length.

*Insert ▸ Adjustment Clip*
- P6 [owner 2026-10-10, GR-6] Insert ▸ Adjustment Clip adds one over the In–Out range when one is
  set, otherwise over the selected clips' span, otherwise over the whole timeline. (One of GR4's
  choices, accepted as recommended.)
- P7 [owner 2026-10-10, GR-6] It goes on the front track when that track is not a matte track and
  is free over the span, otherwise on a new front track named "Adjustment". (The same.)
- P8 [owner 2026-10-10, GR-6] It is one undo step. The new clip is selected and the inspector
  opens on Color. (GR4's choice 3, accepted as recommended.)
- P34 [agent, GR-6] The step is named "Add Adjustment Clip".
- P9 [owner 2026-10-10, GR-6] The item is the first in Insert, with no shortcut, no toolbar
  button and no context-menu item. It is off while a nest is open, and on an empty timeline with
  no range. (GR4's choices 1 and 2, accepted as recommended.)
- P10 [agent, archive/grading.md] A range counts only when its end is after its start; otherwise
  the selection, then the whole timeline, decides the span.
- P11 [inferred] When a new track is needed and the project already holds its 64 (`tracks.md`
  P4), nothing is added and the inspector is left as it was.

*In the inspector*
- P12 [owner 2026-10-09, archive/grading.md] With an adjustment clip selected the Clip tab shows
  only Color and Clip. (The road map's choice 4b, accepted as recommended. A Filters section is to
  join them: P38, not yet built.)
- P13 [owner 2026-10-10, GR-6] Color opens with an Adjustment section holding one row, Strength,
  from 0 to 100 %, which is the clip's opacity. (One of GR4's choices, accepted as recommended.)
- P14 [owner 2026-10-10, GR-6] A selection that mixes an adjustment clip with picture clips gets
  no Picture sub-tab, and its Color sub-tab no Strength row. (The same.)
- P15 [agent, archive/grading.md] The Adjustment section's header reads the strength ("75%"), and
  its Reset returns to 100 % as one undo step named "Adjustment".
- P16 [inferred] Strength is typed in whole percent, with 0, 25, 50, 75 and 100 behind the field's
  chevron. A new clip starts at 100 %. At 0 % the picture behind is as it was.
- P17 [agent, GR-13] After Adjustment comes the Qualifier section, then the grade's sections in a
  picture clip's order. Adjustment and Qualifier show only when every selected clip is an
  adjustment clip (`qualifiers.md` P13).
- P18 [inferred] The Clip sub-tab has no Speed section, and Clip ▸ Speed… and Clip ▸ Speed Ramp…
  are dimmed: there is no source to play faster. (Retime Range still scales one:
  `retime-range.md` P5. Motion presets: `motion-presets.md` P4.)

*On the timeline and the canvas*
- P19 [owner 2026-10-10, GR-6] On the timeline it is a flat rose block (`timeline.md` P2) with a
  name strip and the action lane, and no filmstrip or waveform. Unnamed, it reads "Adjustment".
  (GR4's choice 4, accepted as recommended.)
- P20 [owner 2026-10-10, GR-6] Selected, it has no frame and no handles on the canvas, since it
  has no box, and a click on the picture selects what is behind it. (GR4's choice 5, accepted as
  recommended.)

*Strength over time*
- P21 [inferred] A grade fades in or out through an action whose end holds another Strength
  (`actions.md`); the page gives the steps, since the clip takes no transition (the P25 line).

*Mattes*
- P22 [owner 2026-10-09, archive/grading.md] On a track cut by a matte it grades only inside the
  matte. (Choice 7.)
- P31 [agent, GR-13] With a qualifier too, the grade reaches the pixels both the matte and the
  qualifier allow, at the clip's Strength (`qualifiers.md` P8).
- P23 [owner 2026-10-10, archive/grading.md] On a matte track it is inert: it grades nothing and
  cuts nothing. (GR4's choice 8, accepted as recommended.)
- P24 [owner 2026-10-10, GR-6] There the Clip tab's note says "An adjustment clip on a matte track
  has no effect." (GR4's choice 8, accepted as recommended.)
- P35 [agent, GR-6] There its settings are kept, and the note shows when every selected clip is
  an adjustment clip on a matte track.

*What it cannot take*
- P25 [owner 2026-10-09, archive/grading.md] It is refused inside a nest and as either half of a
  transition, to be faded with its opacity instead, and it refuses the blur, sharpen and pixelate
  filters and any blend mode. (Choice 7. The sentences and the doors: `nests.md` P7 and P43,
  `copy-paste-and-paste-attributes.md` P13 and P29, `transitions.md` P23, which also holds the
  overlap on its track, `filters.md` P23 and P24, `blend-modes.md` P23. The three filters are
  refused until P38 is built; the rest is not touched by it.)
- P38 [owner 2026-12-31, #903] It takes every filter, old and new, and gets a Filters section, in
  the last phase of the written filters' road map. This reverses the owner's choices of 2026-10-09
  (Blur, Sharpen and Pixelate refused, the P25 line) and 2026-10-10 (no Filters section,
  `filters.md` P24). (Not yet built: until then P4, P12, P25 and P30 describe it.)
- P26 [inferred] Also held by neighbours: no crop, corner radius or chroma key (the owner, #536:
  `picture-layout.md` P7, `chroma-key.md` P20 and P22, `copy-paste-and-paste-attributes.md` P26);
  no motion blur (`motion-blur.md` P26); no Remove Background, Behind Subject or 3D
  (`remove-background.md`, `text-behind-subject.md`, `film-in-3d.md` P24); Clip ▸ Add Blurred
  Background greyed (`backgrounds.md`). Show Ungraded neutralises its grade and keeps its point
  filters (`grading.md` P60), and a pick from the canvas leaves it out (`chroma-key.md` P15).

*An agent*
- P27 [agent, GR-6] `add_adjustment_clip` takes a `track`, a start `at` and an optional
  `duration`, and adds a clip at full strength with no grade. Its undo step is the menu's.
- P36 [owner 2026-10-10, GR-6] For an agent an absent `duration` means 5 s. (GR4's choice 2,
  accepted as recommended.)
- P28 [owner asked 2026-12-22, #740] That 5 s default is snapped to the project's frame grid and
  holds at least one frame.
- P29 [inferred] The tool does not work out a span or a track as the menu item does. It places
  the clip where it is told, a matte track included, where the clip does nothing, and an overlap
  with a clip already there is refused by the overlap rule (`transitions.md` P23).
- P30 [agent, GR-6] To an agent Strength is the clip's `opacity`, 0 to 1, set by `set_video` and
  animated by `set_action_end`. `set_video` also gives it the point filters, which the inspector
  cannot (`filters.md` P24; until P38 is built).
- P37 [owner 2026-12-31, #886] At an action's end a blur, sharpen or pixelate filter or a blend
  mode on an adjustment clip is refused in a sentence. (An agent's case; accepted as
  recommended. Not yet built: today's behaviour is the L2 line.)
- P39 [owner 2026-12-31, #903] The filter half of the P37 line lasts until P38 is built, and goes
  with the clip's own refusal. The blend half stays. (Not yet built.)

## Accepted limits
- L1 [owner 2026-10-10, GR-6] Position, scale, rotation, shadow, reflection, spotlight, hidden
  regions and a motion preset's movement are kept on an adjustment clip and do nothing. (GR4's
  choice 7, accepted as recommended; the same choice named crop, corner radius and chroma key,
  which #536 since turned into refusals, the P26 line.)
- L4 [agent, GR-6] They come from an agent or by Paste Attributes, and no inspector section shows
  them. (The risk GR-6 accepts.)
- L2 [agent, GR-6] At an action's end a blur, sharpen or pixelate filter or a blend mode is not
  refused on an adjustment clip: it is stored, and dropped when the frame is drawn. (Until P37 is
  built.)
- L3 [agent, ADR grading] How an adjustment clip draws at a lowered Preview Quality, and "with
  the matte pool" (the ADR's words), is reasoned from the code and was not run.

## Not wanted
- N1 [owner 2026-10-10, GR-6] Refusing the placement settings on an adjustment clip: Paste
  Attributes from any clip that had been moved would then fail. (GR4's choice 7, accepted as
  recommended.)
- N2 [owner 2026-10-10, GR-6] An adjustment clip on a matte track as the matte's own grade (the
  road map's first rule): a matte is one track, and two clips on one track share a moment only in
  a transition, which is refused, so there was nothing for it to grade. (GR4's choice 8, accepted
  as recommended.)
- N3 [agent, GR-6] A transform or a shape of the adjustment clip's own, so that it grades only
  its box: not in it. A matte track does that (`grading.md` N3).
- N4 [agent, GR-6] An adjustment clip inside a nest that grades only the nest: a nest is drawn as
  the clips inside it, so the clip would grade the layers behind the nest clip as well.

## Open
- Intent: how the feature must feel, and how often the person the product is for reaches for it
  by hand and not through an agent, are in no record. Best reading: "grade the whole video once"
  is the main job, and the power window and the secondary are an editor's jobs an agent does. Is
  that right?
- The owner kept grading without running T2 (one adjustment clip over a whole video) or T6 (a
  power window); they are GRD-7 and GRD-9 in `docs/manual-checks.md`, beside GRD-3, and no record
  says a person has run any of the three. Every proof used synthetic shapes.
- GR4's twelve choices as they were put to the owner are now in the repository
  (`archive/grading-owner-choices.md`, copied in on 2026-12-31 at the owner's word, #879), and
  the lines whose content is one of them are tagged the owner's, dated as the list is: the P3,
  P5, P6 to P9, P13, P14, P19, P20, P24, P36, L1, N1 and N2 lines. What stays an agent's is what
  the list does not hold: the undo name, the range test, the header and its Reset, when the
  matte note shows, the tool's arguments, and the P4, L2, N3 and N4 lines.
- Principle X1 against the L1 line: it takes a setting and does nothing with it, without a word.
  On 2026-11-07 the owner chose a refusal for a crop, a corner radius and a chroma key (#536),
  and on 2026-12-31 for a filter or a blend mode at an action's end (P37). Nobody asked the same
  of the placement settings (N1 gives the reason they are taken); #886 notes that the reason
  goes once Paste Attributes can leave settings out and say so (#870).
- Principle X3 and the P29 line: the menu item works out a span and a track and never uses a
  matte track; the tool does neither, and puts a clip on a matte track without saying it will do
  nothing. Should the tool take no `track` and no `at` and do what the menu does, or say so in
  its answer? No issue asks.
- The page's "nothing is added" at the 64-track limit (the P11 line) does not say what the person
  is shown, and no record does either.
- GR-6's [b] inspector item lists the Clip sub-tab as "Timing and Motion", and the page says only
  that it has no Speed section. The page's Strength details (whole percent, the five presets)
  have no record.
- `designs/adr/grading.md` and GR-6's own text predate GR-11, GR-12, GR-13, GR-32 and #536: "then
  Light, then Color" is now seven sections, and "crop, corner … chroma … are kept and do nothing"
  is amended to a refusal for those three.
