# Spotlight and Obscure

Covers: Spotlight and Obscure
Decision records: no series of its own. The rules are spec §4.2 (the region mode, the regions on
the canvas), §4.3b (the two sections), §5.2 (`video.spotlight`, `video.obscure`), §5.3 (the region
frame), §5.4 (how each animates) and §6e (`set_video`); in `designs/spec/11-decisions/`,
`chrome-inspector-keys-2.md` (CI-16), `deepening-6.md` (#724, #725), `deepening-7.md` (#827) and
`deepening-8.md` (#781, shared with Zoom to Region) and `written-filters.md` (WF-6, hide first,
then filter); `designs/adr/roadmap-02-ten-phases.md`
(phase 3, where Obscure was built) and `milestones-record.md` (its known limits); issues #712 and
#868 (the owner, 2026-12-30) and #917 (the owner, 2026-12-31). #723 (a list edited inside an
action) is Actions'; #825 (the blurred backdrop) is Backgrounds'; ST-15 (a clip filmed in 3D) is
Film in 3D's; MT-4 is Matte tracks' and is cited once below.

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner 2026-12-29) points at one part
of a clip's picture, or hides one. Spotlight darkens a clip outside a rectangle or ellipse and can
magnify what is inside, "a stand-in for a freehand callout" (spec §4.3b), such as a button in a
screen recording (`effects/spotlight`). Obscure hides "a face, a password field" (spec §5.2) behind
up to four pixelated or blurred regions; it was built as one of "the screencast trio"
(`roadmap-02-ten-phases`). Its one rule is in spec §5.2, "a region that only half hides has failed
at its one job": the defaults hide, and no later edit may show what a region hid (#724, #827). How
either must feel, and who is expected to place them, are not recorded; see Open.

## Promises

*Spotlight*
- P1 [agent, spec §5.2] A spotlight darkens a clip outside one rectangle or ellipse and can magnify
  what is inside it. A clip has one or none, and it is off until it is set.
- P2 [agent, spec §5.2] It starts as a 480 × 270 rectangle with Feather 40 px, Dim 60 % and Zoom
  1.00×.
- P3 [agent, spec §4.3b] Zoom runs from 1.00×, which is none, to 2.00×, for a person and an agent
  alike.
- P4 [inferred] The fields take a centre within ±20,000 px, a width and height of 1 to 20,000 px,
  Feather 0 to 200 px and Dim 0 to 100 %. Unticking "Spotlight a region", or Reset, takes the
  spotlight off and forgets its settings.
- P5 [inferred] Dim darkens this clip only: clips behind it and the canvas around it stay as they
  are, the clip stays as solid as it was, and the clip's grade and filters do not act on the dim.
  Zoom works with Dim at 0 %, and eases off toward the region's edge.
- P6 [agent, spec §5.4] In an action every number of a spotlight ramps, and a change of Shape
  switches at the action's end while the numbers keep ramping. (An Obscure region that changes
  shape switches whole: `actions.md` P7.)
- P7 [owner 2026-12-30, #712] A spotlight gets Place on Canvas, as Obscure has (accepted as
  recommended). (Not yet built: today the section's fields are the only way to place one.)
- P30 [owner 2026-12-30, #712] A spotlight is outlined on the canvas with handles to move and
  resize it, as an Obscure region is. With an action selected the drag sets the action's end, so
  it agrees with the Spotlight fields beside it (accepted as recommended). (Not yet built.)

*Obscure: making and changing regions*
- P8 [agent, spec §5.2] A clip carries up to four regions, each a rectangle or an ellipse set to
  Pixelate or Blur. There is no on/off switch: a clip with no regions is not obscured.
- P9 [agent, spec §5.2] The defaults hide: a new region is a 480 × 270 rectangle set to Pixelate
  at Amount 100 % with Feather 20 px. A region at Amount 0 % is there and hides nothing.
- P10 [agent, spec §4.3b] At four regions Add Region and Place on Canvas are both greyed.
- P11 [inferred] An agent's `set_video` naming more than four regions is refused, naming the count
  it was given, so no region is dropped. The section's note at four reads "4 at most".
- P31 [owner 2026-12-30, #868] An action that is given a fifth hidden region refuses, with a
  sentence (X1; accepted as recommended). (Not yet built: today `set_action_end` takes the list
  and the fifth region is never drawn.)
- P12 [inferred] At Amount 100 % Pixelate's blocks are 64 of the clip's own pixels across and Blur
  reaches 24. The fields take Amount 0 to 100 %, Feather 0 to 200 px, a centre within ±20,000 px
  and a size of 1 to 20,000 px. Feather lies half inside the outline and half outside.
- P13 [agent, spec §4.2] Place on Canvas turns on a mode in which one dragged rectangle becomes a
  new region, and then ends. It does not start without exactly one selected clip drawing at the
  playhead. A drag under 6 canvas pixels wide or tall beeps and leaves the mode on. Esc, or the
  button again, ends it with nothing added, and so does a change of selection. Only one such
  canvas mode is on at a time. On a rotated clip the region is the box around the drag in the
  clip's own axes.
- P14 [inferred] Place on Canvas also beeps on a clip on a locked track and on a nest clip. A
  drawn region is one undo step, Obscure Region; Add Region's is Add Region.
- P15 [agent, #781] Place on Canvas ends when the playhead leaves the clip, however it moves. (On
  a clip filmed in 3D: `film-in-3d.md` P34.)
- P16 [agent, CI-16] With exactly one clip selected, on an unlocked track, outside crop mode and
  the text editor, its regions at the playhead are drawn on the canvas as dashed outlines, each
  with a cross at its centre and eight handles. The cross moves the region; a handle resizes it
  with the far edges pinned, or about the centre with ⌥. A side stays between 1 and 20,000 px,
  nothing snaps, and each drag is one undo step, Move Region or Resize Region. With an action
  selected the drag writes that action's end.
- P17 [agent, CI-16] The clip's own handles win where they overlap a region's, a drag inside a
  region moves the clip, and a canvas mode that is on takes every press over the outlines. (Esc
  during a drag: `picture-layout.md` P9.)
- P18 [agent, #723] Reset clears every region from the clip and from the ends of its actions. With
  several clips selected, a change gives them all the first clip's regions. (Add Region, Place on
  Canvas and Remove with actions on the clip: `actions.md` P27, P28.)

*Obscure: what a region hides*
- P19 [owner asked 2026-12-22, #724 and #725] A region hides what is drawn inside it and what a
  spotlight's Zoom on the same clip takes from inside it, its outline included: a letter, a shape,
  a graphic or a picture with transparent parts keeps no edge of its own there.
- P20 [agent, #725] The clip's shadow, its reflection and the cut it makes as a matte follow: no
  shadow spells out what a region hides.
- P21 [agent, #724] Adding a region never uncovers what another hides. Where two of one kind
  overlap, the one that hides more at a pixel is the one applied there, so their order does not
  matter.
- P22 [agent, roadmap-02-ten-phases] A region is graded and filtered like the picture around it,
  and a Sharpen filter cannot bring back what it hides.
- P32 [owner 2026-12-31, #917] The regions are hidden first and the clip's filters run after, so a
  Blur, a Sharpen, a Pixelate or any new filter carries nothing out past a region's edge. In a
  project that has a region and one of these on the same clip, a strip beside the region changes:
  up to 24 pixels for one Blur at 100 %, up to 32 for Pixelate, and up to twice that under a
  spotlight's Zoom.
- P33 [agent, #917] A Blur region never shows what a Pixelate region hides beside it, or inside it
  where the Pixelate is the one that hides more, with or without a filter on the clip. Where the two
  overlap and the Blur hides more (at 100 %, over a Pixelate below about 75 %), that part is only
  softened. In a project with both kinds on one clip, the Blur region changes within 24 pixels of
  what the Pixelate region hides, and further under a Blur filter or where Blur regions overlap.

*Where a spotlight and a region sit*
- P23 [agent, spec §5.3] A spotlight and a region are placed and sized in the clip's own pixels,
  so each stays on the same part of the picture when the clip is moved, scaled or rotated. Either
  may sit partly or wholly off the picture.
- P24 [owner asked 2026-12-22, #827] Their centre is measured from the centre of the whole
  picture, not the cropped one, so no crop moves one off what it covers. (A camera layout's crop:
  `camera-layouts.md` P6. A blurred background's copy: `backgrounds.md` P22, P23.)
- P25 [agent, #827] A region made by Add Region or Place on Canvas, and a spotlight newly ticked,
  go where the picture shows them at the playhead: on a cropped clip, the centre of what is left.
- P26 [agent, #827] A project saved before this rule is converted when it is opened: each clip
  and each action's end hides and lights the part of the picture it did before, wrong or right.

*For an agent*
- P27 [agent, spec §6e] Neither has a tool of its own. `set_video` sets `spotlight`, an object
  that merges and that `null` takes off, and `obscure`, a list that replaces whole and that `[]`
  clears; a key a region leaves out takes its default. `set_action_end` writes either at an
  action's end.
- P28 [inferred] An agent is not held to the fields' limits: it may set any centre, any size above
  0 and any feather of 0 or more. `dim` and `amount` run 0 to 1.
- P29 [agent, MT-4] On a matte track a clip's spotlight and its obscured regions shape
  the matte.

## Accepted limits
- L1 [owner 2026-12-22, #724] Blur softens and Pixelate hides: large text reads through a Blur at
  full strength. It was kept so that no project's picture changes; the page says what to do
  instead.
- L2 [agent, #724] A cut-out's own mask and a corner radius still shape the clip inside a region.
- L3 [agent, milestones-record] Under a Blur filter on the clip a pixelated region's blocks are
  not blurred. While a clip's file is missing its slate shows without the regions.
- L4 [agent, #827] An agent's `x` and `y` mean another place on an off-centre crop than they did
  before the rule. Clips copied in an older Frame Job and pasted in this one are read as this
  one's. Partway through touching actions that crop off centre, one of them `smooth`, a converted
  region can stand some tens of pixels off its old place.
- L5 [agent, CI-16] A region's handle that lies under one of the clip's own handles cannot be
  reached there. An ellipse is outlined as its box.
- L6 [agent, #723] Where an action's end holds another number of regions than the clip (an older
  project, or an agent's `set_action_end`), Remove is off and the outlines have no cross or
  handles while that action is selected.
- L7 [inferred] At such an end every region switches instead of ramping, and a region the end
  does not have stops hiding from there on.
- L8 [inferred] A spotlight and a region last the whole clip and follow nothing that moves in the
  footage: a shorter one takes a split, a moving one an action. Letters much taller than a
  64-pixel block can be made out through Pixelate. On a nest clip both sections show and neither
  has any effect (until `nests.md` P47 is built).
- L10 [agent, #917] Where a Pixelate region with finer blocks lies beside one with coarser blocks, a
  finer block within half a block of the other can show one colour from under it. No filter is
  needed for it. (Read from the code, not measured.)
- L11 [agent, WF-7] A region's own Blur keeps its thirteen samples, with the faint copies L1 accepts,
  although the Blur filter is smooth since FE2: the owner's answer on #704 was for the filter alone.

## Not wanted
- N1 [agent, #827] Moving the regions wherever a crop is written, the first fix for #827: its
  review found ten ways back to the leak, all from numbers true under one crop being stored where
  another can come into force.
- N2 [agent, spec §5.2] A new region that starts as a Blur or at half strength, as a filter does:
  a region that only half hides has failed at its one job.

## Open
- Intent: no record says who places these or how it must feel. Best reading: a creator pointing at
  a control in a screen recording, and hiding a face, a name or a password, who must be able to
  trust that what is hidden stays hidden in every export. Is that right, and is placing one a job
  for the Assistant or an agent as much as for a hand on the canvas?
- #712's answers give a spotlight Place on Canvas, an outline with handles, and a drag that sets
  a selected action's end. Not asked: whether a drag on a clip that already has a spotlight keeps
  its Shape, Feather, Dim and Zoom. Only keeping them fits, so the fix adds that line.
- Spec §5.2 and §4.3d say a spotlight "darkens the canvas outside the region";
  `effects/spotlight` says it dims this clip only and leaves the canvas and the clips behind as
  they are (the line tagged inferred above). Which is the rule?
- Spec §5.2 says that where two regions overlap the lesser "is not applied at all"; #724 (e) and
  `effects/obscure` say two overlapping blurs add up.
- `effects/obscure` says Place on Canvas beeps on a clip filmed in 3D; ST-15 (e) records a refusal
  in a sentence.
- On a nest clip both sections are offered and do nothing; the owner's answer of 2026-12-30 has
  them refused with a sentence (`nests.md` P47, #877). A spotlight pasted onto an adjustment clip
  also does nothing (`effects/spotlight`), and nobody was asked about that one.
- A region does not follow a face or a field that moves in the footage. No record says whether
  following one, as Follow Subject follows a person, is wanted.
- The fields' ranges, the 64-pixel block and the 24-pixel blur, the undo steps' names and the
  refusal of a fifth region are stated only on the pages (the lines tagged inferred).
- Not in a repo document: a session note of 2026-09-06 says the owner asked for a review of the
  feature set, and that the review's gap list named "region blur/mosaic (spotlight's inverse)".
  No record says the owner asked for Obscure itself.
