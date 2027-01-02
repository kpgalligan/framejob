# Filters

Covers: Filters
Decision records: no series of its own. The rules are spec §4.3b (the Filters section), §5.2
(`video.filters`), §5.4 (how a list animates), §6c (an action's end) and §6e (`set_video`'s
patch); in `designs/spec/11-decisions/`, `effects-motion.md` (R5-1), `grading.md` (GR-6, a filter
on an adjustment clip), `deepening-6.md` (#723, shared with Actions, and #724 (d), which records
how the blur draws), `deepening-8.md` (#730 (d)) and `written-filters.md` (WF-1 to WF-4, the
rules the trial of written filters is judged by, on its bench and inside a copy of the app, and the
choice of WGSL; WF-5 to WF-15, the engine's design, `designs/filters-engine.md`, of which only
WF-6, hide first, WF-7, the smooth Blur, and the checker are built: WF-8's file format, WF-9's
check without its limit for a whole frame, and WF-11's crate and exports) and
`written-filters-2.md` (WF-16 to WF-31, how a written filter is saved on a clip and the files a project
keeps them in, which are built; no written filter is drawn, and until one is the app puts none on a clip);
`designs/adr/roadmap-01-m1-m3.md` (M3, where filters were built), `roadmap-07-deepening.md` (a
filter entry names both keys) and
`effects-survey.md` (E4, deferred, #119); `archive/grading-owner-choices.md` (GR4's twelve choices
as they were put to the owner on 2026-10-10); issues #704, #886 and #879 (the owner's answers of
2026-12-31), and #903 (filters a person can write) with #904 to #916 (the thirteen kinds), the
owner's decisions of the same day, the six answers on the design and #917 (hide first) among
them. MT-4 is Matte tracks' and #877 is Nests'; each is cited once below.

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner 2026-12-29) changes how a
whole clip looks: "soften it, break it into blocks, turn it black and white, darken its corners"
(`effects/filters`). The set is small and closed today; the owner wants a person able to write
their own (D4). Each filter is drawn by the one compositor, so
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
- P29 [owner 2026-12-31, #704] The Blur filter is to draw a smooth blur, for the filter only: the
  hidden-region blur stays as the owner chose on 2026-12-22 (`spotlight-and-obscure.md` L1). Its
  drawing speed is measured first and brought back to the owner if it is too slow. A project
  that already uses a Blur filter changes picture. (Built, as P40 and P41 have it; its speed is still
  to be measured.)
- P30 [owner 2026-12-31, #704] At 100 % the smooth Blur is about as soft as today's, everywhere,
  new blurred backgrounds included. The owner sees it on real footage before it is final, and may
  still change this until then. (Built; the owner approved the 50 % and 100 % pictures on
  2026-12-31.)
- P31 [agent, WF-7] A Blur of about 9 % or less keeps the picture it has today. (Built: from there to
  about 11.5 % the old drawing gives way to the new, at full size.)
- P40 [owner 2026-12-31, #704] A slight Blur, from about 9 % to about 25 %, is drawn at full size, and
  half size is kept above that. It should remove the uneven text and the shimmer; what it costs in
  speed is measured. (Built; the speed is still to be measured, and the new pictures wait for the
  owner.)
- P41 [measured, WF-7] The two sizes meet at about 33 %, the lowest of the three strengths tried (25, 29
  and 33 %) at which half size's shimmer on a sliding picture of a screen is at most 3 levels of 255,
  and the step between the sizes is at most 3 on a picture of a screen and on fine stripes, but for
  the clip's outermost pixel (L4). (Above the owner's "about 25 %"; the owner was told and accepted it on
  2027-01-01, and has yet to see its pictures.)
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
- P32 [owner 2026-12-31, #917] A clip's hidden regions are covered first and its filters run after,
  for Blur, Sharpen, Pixelate and every new filter, so none carries hidden picture past a region's
  edge. In a project that has a region and one of these on the same clip, a strip beside the region
  changes.

(The grade's own order and where it meets the filters: `grading.md` P42, P45. A hidden region
under a filter: `spotlight-and-obscure.md` P22, P32, L3.)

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
- P27 [owner 2026-12-31, #886] At an action's end a fifth filter, and a filter strength out of
  range, are each refused in a sentence. (An agent's case; accepted as recommended. Built, with
  `set_video`'s own sentences.)

*On other kinds of clip*
- P23 [agent, GR-6] On an adjustment clip Sepia, Noir, Vignette and Invert act on everything drawn
  behind it. Blur, Sharpen and Pixelate are refused there, since it has no picture of its own
  (the refusal is the owner's of 2026-10-09, `adjustment-clips.md` P25).
- P28 [owner 2026-10-10, GR-6] The refusal's sentence is "clip 12 is an adjustment clip and cannot
  take the blur filter" (or sharpen, pixelate). (GR4's choice 10, accepted as recommended. Until
  P33 is built.)
- P24 [owner 2026-10-10, GR-6] An adjustment clip has no Filters section. Its filters come from an
  agent or from Paste Attributes, and a paste from a clip that holds Blur, Sharpen or Pixelate is
  refused whole. (GR4's choices 6 and 9, accepted as recommended. Until P33 is built.)
- P25 [agent, MT-4] On a matte track a clip's filters shape the cut it makes. (An agent's default,
  left as such by the owner on 2026-12-30, #862.)
- P33 [owner 2026-12-31, #903] An adjustment clip takes every filter, old and new, and gets a
  Filters section, in the last phase of the written filters' road map. This reverses the owner's
  choices of 2026-10-09 (the refusal) and 2026-10-10 (no section). (Not yet built: until then P23,
  P24 and P28 stand.)
- P26 [inferred] Under Alpha and Inverted Alpha a matte reads only transparency, so Sharpen,
  Sepia, Noir, Vignette and Invert change nothing there.

*Filters a person writes (none of it built; the design is `designs/filters-engine.md`)*
- P34 [owner 2026-12-31, #903] A clip takes four filters in all, old and new together. (Not yet
  built: today P1's four are of the seven kinds.)
- P35 [owner 2026-12-31, #903] Grain and lines belong to the clip: they shrink with it and grow
  when it is zoomed, as if they were in the footage. This changes #119's shared plan, which tied
  grain to the screen. (Not yet built.)
- P36 [owner 2026-12-31, #903] An export stops, and says why, when a filter cannot be drawn. (Built,
  WF-30; until the gate goes no door of the app puts a written filter on a clip.)
- P37 [agent, WF-10] The preview shows such a clip without the filter, with the reason in the
  inspector. (Built, WF-30; until the gate goes no door of the app puts a written filter on a clip.)
- P38 [agent, WF-10] A graphics-card error turns off every filter that was drawing, in every
  window, until someone turns it on again. (Shown to the owner on 2026-12-31 with no objection, not
  chosen by them. Not yet built.)
- P39 [agent, WF-12] Today's seven filters cannot be opened and edited; a written one opens in the
  person's own editor. (Shown to the owner in the same way. Not yet built.)
- P42 [owner 2027-01-01, WF-9] A written filter whose counted work for one pixel passes the limit is
  refused before it is drawn. The limit is set where a filter takes about 25 ms at 4K on the trial's
  Mac. (Not yet built: no written filter is drawn.)

(Held by neighbours: a nest clip's filters do nothing and are to be refused, `nests.md` L2 and
P47; Add Blurred Background's one Blur at 100 %, and the inspector opening Filters on the copy,
`backgrounds.md` P17, P27, P29; Show Ungraded keeps filters, `grading.md` P60; Paste Attributes
carries the stack with the rest of the picture, `grading.md` P57; a clip filmed in 3D keeps its
effects, `film-in-3d.md` P9; Blur and Sharpen under Linear light, `hdr-projects.md` P39.)

## Accepted limits
- L2 [agent, WF-18] A project saved before P27 was built may hold an action's end with an Amount
  outside 0 to 1 or a fifth filter. It opens, the Amount is moved into range as it plays and the
  filter past the fourth is never drawn, with nothing said.
- L3 [inferred] A filter covers the whole picture for the whole clip. Hiding one region is
  Obscure's job, and a colour treatment is a look's.
- L4 [owner 2027-01-01, #704] Where a Blur passes 33 % the clip's outermost row of pixels changes by up to
  11 levels of 255, because half size draws that edge half a pixel off at every strength. Accepted so
  that the approved pictures stay as they are.
- L5 [agent, WF-7] From about 33 % up an edge comes out a little softer or sharper by whether it falls on
  an even or an odd column of the clip's own pixels: spread over 3.59 or 3.74 pixels at 34 %, 5.38 or 5.49
  at 50 %. At 34 % a screen sliding a pixel a frame shimmers by at most 3 levels of 255, and where the
  sizes meet, lines one pixel wide change by 5.
- L6 [measured, WF-9] The count behind P42 is rough. A filter at the limit takes from about half of
  25 ms to about twice, and one that reads the picture far apart as often as a filter may takes about
  57 to 65 ms.

(The number L1 is retired: the faint sharp copies it accepted went with P29. An Obscure region's Blur
keeps them, `spotlight-and-obscure.md` L1.)

## Not wanted
- N1 [agent, spec §5.2] Filters drawn by Core Image, or by any second renderer: it "would be a
  second thing for export to disagree with".
- N3 [agent, roadmap-07-deepening] A filter entry that names one key, completed from defaults: a
  list replaces whole, so it would become a half-strength blur. A project file is still read that
  way.

## Deferred
- D1 [owner 2026-09-15, effects-survey] More filter kinds, and filters that change over time: the
  survey's E4 was deferred with the rest of E3 to E9 ("we'll eventually add color grading and LUT
  import, but not now"). It waits on a road map taking it up (#119).
- D3 [owner 2026-12-31, #119] The thirteen kinds are wanted, each with an issue of its own (#904
  to #916): "We should add issues to implement each, with any necessary design." This replaces
  the owner's "We can keep it deferred" of earlier the same day. They waited on #903's trial, now
  run; the design builds them as its first bundled filters (`designs/filters-engine.md` §10). (Not
  yet built; nothing starts until the owner says.)
- D4 [owner 2026-12-31, #903] A person can write their own filters: "Filters just seems like
  something that users will want to extend and it'll be really difficult to try to build all of
  the filters that users might want." It replaces the closed set (R5-1; this brief's N2, an
  agent's line, is retired). A trial comes first; if it succeeds, the thirteen are built as the
  first bundled filters in that format. (The trial has run and the design is recorded, WF-5 to
  WF-15; only its phases FE1, hide first, FE2, the smooth Blur, FE3a, the checker, and FE3b, the
  first three bundled filters, are approved for building, and all but FE3b are built; no written
  filter is drawn.)
- D5 [owner 2026-12-31, #903] The language for a written filter: "I'd lean towards WGSL… Safety is
  good. If the test tells us that WGSL is expressive enough for our needs, it'll be OK. The
  middle way is also interesting." (The middle way: Frame Job runs WGSL, and the Assistant
  converts a GLSL example on request.) Decided the same day, after the
  trial's runs: "Go with WGSL" (WF-3). (Not yet built.)
- D6 [agent, #903] What the trial was given: a filter is a small text file (a graphics-card
  program and a list of its settings) that cannot read files or reach the network, is shared as
  a graphic is and can be written by an agent; recipes and a plug-in system for compiled code
  were weighed and set aside; the trial measures speed, safety, several passes, time, the
  hidden-region rule and one picture in the preview and every export.
- D2 [agent, effects-survey] What E4 designed, as a proposal only: posterize, threshold, solarize,
  emboss, edges, glow, directional blur, fisheye, mirror, chromatic aberration, grain, scanlines
  and VHS; an angle on a filter; grain and the like as a pure function of the clip and the frame.
  The design has since taken its clock and seed (WF-8) and replaced its screen grain (P35).

## Open
- Intent: no record says who reaches for a filter or what the seven are for. Best reading: a
  creator who wants a quick, whole-clip treatment (a soft backdrop, a black and white passage, a
  darkened edge) without learning the Color tab, and who must see in the preview exactly what
  exports. Is that right, and are the seven the right seven?
- For #704's fix, not decided: how slow is "too slow" for the smooth blur. How soft it is at 100 %,
  blurred backgrounds included, was answered on 2026-12-31 (the P30 line). It is built, and
  the owner approved its pictures (2026-12-31 and 2027-01-01). At 4K it adds 0.8 to 1.9 ms on the
  bench, inside their 2 ms line, and 3.0 to 4.7 ms in the app, where the old Blur added 3.1 to 3.6.
- For #119 and #903: the survey's sentence "true motion blur stays out" needs rewording, since a
  clip's Motion Blur row now exists. N1 (no second renderer) stands, and the design keeps it: a
  written filter is drawn by the one compositor (WF-5).
- The numbers a person sees rest on the page and the code alone, with no decision record: 24
  pixels, a gain of 2, 64-pixel blocks, the vignette's shape, the fixed order, how filters of one
  kind combine, and a new filter starting at 50 % (the lines tagged inferred). Nobody was asked
  about any of them.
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
