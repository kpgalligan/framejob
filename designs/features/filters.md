# Filters

Covers: Filters
Decision records: no series of its own. The rules are spec §4.3b (the Filters section), §5.2
(`video.filters`), §5.4 (how a list animates), §6c (an action's end) and §6e (`set_video`'s
patch); in `designs/spec/11-decisions/`, `effects-motion.md` (R5-1), `grading.md` (GR-6, a filter
on an adjustment clip), `deepening-6.md` (#723, shared with Actions, and #724 (d), which records
how the blur draws) and `deepening-8.md` (#730 (d)); `designs/adr/roadmap-01-m1-m3.md` (M3, where
filters were built), `roadmap-07-deepening.md` (a filter entry names both keys) and
`effects-survey.md` (E4, deferred, #119); issue #704. MT-4 is Matte tracks' and #877 is Nests';
each is cited once below.

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner 2026-12-29) changes how a
whole clip looks: "soften it, break it into blocks, turn it black and white, darken its corners"
(`effects/filters`). The set is small and closed. Each filter is drawn by the one compositor, so
the preview and every export agree (spec §5.2, R5-1), and a clip with no filter draws exactly as
it did before filters existed (`roadmap-01-m1-m3`). The owner asked for the review that compared
Frame Job's filters with another editor's, and deferred the thirteen kinds it designed
(`effects-survey`, 2026-09-15). What the seven are for, who reaches for one and how a blur must
look are not recorded; see Open.

## Promises

*The stack*
- P1 [agent, spec §5.2] A clip carries an ordered stack of up to four filters, each a kind and an
  Amount. The kinds are Blur, Sharpen, Pixelate, Sepia, Noir, Vignette and Invert.
- P2 [agent, spec §5.2] Four is a limit of the drawing, not a matter of taste. A fifth filter is
  refused, never dropped: "video.filters must hold at most 4 filters, not 5".
- P3 [agent, spec §5.2] Filters are drawn by the same compositor as the rest of the picture, so
  the preview and every export show the same filtered frame.
- P4 [agent, roadmap-01-m1-m3] A clip with no filter draws byte for byte as it would if filters
  did not exist.
- P5 [inferred] Any clip that draws can carry filters: video, pictures, text, shapes and graphics.
  A clip's reflection shows its filters too.

*In the inspector*
- P6 [inferred] The section is Clip tab ▸ Picture ▸ Filters, closed by default. Its header reads
  `none`, the one filter's name or a count such as `3 filters`; open on a clip with none it reads
  "No filters on this clip."
- P7 [agent, spec §5.2] Add Filter puts a Blur at half strength at the end of the stack.
- P8 [inferred] Changing a filter's kind keeps its Amount. At four filters Add Filter is off, and
  "4 at most" stands beside it.
- P9 [inferred] Amount runs from 0 to 100 %, with quick picks at 0, 25, 50, 75 and 100. At 0 the
  filter stays on the clip and does nothing.
- P10 [inferred] Each row starts with a number pop-up, the filter's place in the stack, and
  picking another number moves the filter. Rows cannot be dragged.
- P11 [agent, #730] On a row marked mixed, picking the place a filter already has writes nothing:
  the pop-up is a move, not a value.
- P12 [agent, #723] With several clips selected the rows show the first clip's stack, and an edit
  gives every selected clip that whole stack, at its actions' ends too.
- P13 [agent, #723] Reset takes the whole stack off the clip and off every one of its actions'
  ends.

*What each filter does*
- P14 [inferred] At 100 % Blur reaches a radius of 24 pixels, Sharpen an unsharp gain of 2 and
  Pixelate blocks 64 pixels across; Vignette's corners are black. Sepia, Noir and Invert mix from
  the original picture to their full effect as Amount rises.
- P15 [inferred] Blur and Pixelate are measured in the clip's own pixels. They grow when the clip
  is scaled up, and the same Amount looks finer on a 4K clip than on a 1080p one.
- P16 [inferred] Pixelate leaves the clip's edge and rounded corners clean. Noir is black and
  white with added contrast. Vignette darkens in an ellipse fitted to the clip's cropped shape,
  starting a little under halfway from the centre to the corners.

*Order*
- P17 [inferred] A stack is worked through in one order whatever the places: Pixelate, the Color
  section's four, Blur and Sharpen, the rest of the grade, then Sepia, Noir, Vignette and Invert
  in the order of their places. So a place changes the picture only among those last four.
- P18 [inferred] Filters of one kind combine: two Blurs make one wider blur (two at 100 % reach
  about 34 pixels, four reach 48), two Sharpens add up, and two Pixelates give the coarser.

(The grade's own order and where it meets the filters: `grading.md` P42, P45. A hidden region
under a filter: `spotlight-and-obscure.md` P22, L2, L3.)

*In an action*
- P19 [inferred] With an action selected, a filter's Amount ramps across the action. A changed
  kind switches at the action's end, where its row shows "at end", and a changed place moves at
  the action's end.

(How a list ramps entry by entry, and what Add Filter and Remove do to a clip's actions, are
Actions': `actions.md` P7, P27, P28. With an action selected the section's Reset slot reads
Clear: `actions.md` P24.)

*For an agent*
- P20 [agent, spec §6e] An agent sets the stack with `set_video`, as a list that replaces the old
  one whole, so it sends every filter it means to keep; an empty list clears the stack.
- P21 [agent, roadmap-07-deepening] Each entry names both `kind` and `amount`. One that leaves a
  key out is an error naming it (`missing key "filters[0].kind" in a video patch`), never an entry
  filled in as a blur nobody asked for.
- P22 [agent, spec §6e] An `amount` outside 0 to 1, an unknown kind or a misspelt key is an error
  that names the entry by its index, such as `video.filters[2].amount`, and nothing changes.

*On other kinds of clip*
- P23 [agent, GR-6] On an adjustment clip Sepia, Noir, Vignette and Invert act on everything drawn
  behind it. Blur, Sharpen and Pixelate are refused there, since it has no picture of its own:
  "clip 12 is an adjustment clip and cannot take the blur filter".
- P24 [agent, GR-6] An adjustment clip has no Filters section. Its filters come from an agent or
  from Paste Attributes, and a paste from a clip that holds Blur, Sharpen or Pixelate is refused
  whole.
- P25 [agent, MT-4] On a matte track a clip's filters shape the cut it makes. (An agent's default,
  left as such by the owner on 2026-12-30, #862.)
- P26 [inferred] Under Alpha and Inverted Alpha a matte reads only transparency, so Sharpen,
  Sepia, Noir, Vignette and Invert change nothing there.

(Held by neighbours: a nest clip's filters do nothing and are to be refused, `nests.md` L2 and
P47; Add Blurred Background's one Blur at 100 %, and the inspector opening Filters on the copy,
`backgrounds.md` P17, P27, P29; Show Ungraded keeps filters, `grading.md` P60; Paste Attributes
carries the stack with the rest of the picture, `grading.md` P57; a clip filmed in 3D keeps its
effects, `film-in-3d.md` P9; Blur and Sharpen under Linear light, `hdr-projects.md` P39.)

## Accepted limits
- L1 [agent, #724] Blur softens; it is not a smooth blur at every size. It reads thirteen samples
  of the picture, so a strong Blur keeps a faint sharp copy and large text reads through it. The
  owner kept that for an Obscure region's Blur on 2026-12-22 (`spotlight-and-obscure.md` L1);
  whether it is accepted for the filter is under Open (#704).
- L2 [agent, spec §6c] An action's end is not checked as the clip is. From an agent's
  `set_action_end`, an Amount outside 0 to 1 is moved into range as it plays, and a filter past
  the fourth is never drawn, with nothing said.
- L3 [inferred] A filter covers the whole picture for the whole clip. Hiding one region is
  Obscure's job, and a colour treatment is a look's.

## Not wanted
- N1 [agent, spec §5.2] Filters drawn by Core Image, or by any second renderer: it "would be a
  second thing for export to disagree with".
- N2 [agent, R5-1] An effect runtime: a package format, a person's own shader or an expression
  language. Spec §1 names no non-goal since CJ-1 (2026-11-01), and effects stay a closed set until
  a road map amends R5-1.
- N3 [agent, roadmap-07-deepening] A filter entry that names one key, completed from defaults: a
  list replaces whole, so it would become a half-strength blur. A project file is still read that
  way.

## Deferred
- D1 [owner 2026-09-15, effects-survey] More filter kinds, and filters that change over time: the
  survey's E4 was deferred with the rest of E3 to E9 ("we'll eventually add color grading and LUT
  import, but not now"). It waits on a road map taking it up (#119).
- D2 [agent, effects-survey] What E4 designed, as a proposal only: posterize, threshold, solarize,
  emboss, edges, glow, directional blur, fisheye, mirror, chromatic aberration, grain, scanlines
  and VHS; an angle on a filter; grain and the like as a pure function of the clip and the frame.
  None of it is in spec §11.

## Open
- Intent: no record says who reaches for a filter or what the seven are for. Best reading: a
  creator who wants a quick, whole-clip treatment (a soft backdrop, a black and white passage, a
  darkened edge) without learning the Color tab, and who must see in the preview exactly what
  exports. Is that right, and are the seven the right seven?
- How a Blur must look is undecided (#704). At a wide radius, and most of all on Add Blurred
  Background's copy (100 % at fill scale), the thirteen samples show as a honeycomb of ghost
  copies. The owner kept that blur for a hidden region on 2026-12-22 "so no project's picture
  changes" (#724 (d)); the Blur filter draws with the same thirteen samples, and nobody was asked
  about the filter. The choices: a smooth blur for the filter and for regions alike, which
  changes the picture of every project that holds one and costs drawing time; a smooth blur for
  the filter only; or the blur left as it is, with Add Blurred Background's default strength
  lowered (`docs/manual-checks.md` SE-4 still asks whether 100 % is right).
- An action's end takes a fifth filter and an Amount out of range without a word (the L2 line).
  For a fifth hidden region and for a Qualifier number the owner chose a refusal on 2026-12-30
  (#868, #869); no issue asks the same of filters, where only a refusal fits principle X1.
- GR-6 says it holds "the owner's twelve choices of 2026-10-10, each as recommended" and does not
  say which sentence is which choice, so the two adjustment-clip lines are tagged as an agent's.
  Was refusing Blur, Sharpen and Pixelate on an adjustment clip one of the twelve?
- The numbers a person sees rest on the page and the code alone, with no decision record: 24
  pixels, a gain of 2, 64-pixel blocks, the vignette's shape, the fixed order, how filters of one
  kind combine, and a new filter starting at 50 % (the lines tagged inferred). Nobody was asked
  about any of them.
- `effects/filters` says Blur "softens the picture" and says nothing of the faint copy a strong
  Blur keeps; `effects/obscure` does say it of a region.
- `effects/filters` says Frame Job has no film grain, no video noise reduction, no stabilising
  and loads no third-party effect. Since CJ-1 none of those is a non-goal, grain is part of the
  deferred E4, and no record says whether the others are wanted.
- `designs/adr/effects-survey.md` still says "Nothing from E3–E9 is in the tree". Tone, looks,
  adjustment clips, LUT import, voice effects and Remove Background have all been built since;
  E4 is the one phase left. `milestones-record` still says adding or removing a filter inside an
  action writes the clip only, which #723 replaced.
- `docs/manual-checks.md` SE-1 (the Filters section "works and reads cleanly") has no record of a
  person running it, and no check asks how any filter looks on real footage.
- Not in a repo document: a session note of 2026-09-06 says the owner asked for a review of the
  feature set and that its gap list named "animatable filters". No record says the owner asked
  for filters, or for any one kind.
