# Actions

Covers: Actions
Decision records: spec §2 (idea 3), §5.4 and §6c (the model and the four ops);
`designs/spec/11-decisions/chrome-inspector-keys.md` (CI-1..CI-15) and `chrome-inspector-keys-2.md`
(CI-18, CI-19); `effects-motion.md` (R5-4 only); `deepening-5.md` (#535), `deepening-6.md` (#723),
`deepening-7.md` (#740), `deepening-8.md` (#771, #772); `graphics-5.md` and `graphics-6.md` (G-34,
G-40..G-43); `audio-3.md` (AU-80, AU-85..AU-88); `stage-3d.md` (ST-9); `speed-ramps.md` and
`speed-ramps-2.md` (SR-10, SR-22);
`designs/adr/roadmap-09-clip-inspector.md`, `roadmap-07-deepening.md`,
`roadmap-05-transitions-motion.md`

## Intent
A person, or an agent driving Frame Job, makes a clip change over time (a zoom into a screen
recording, a fade of the volume, a title that slides and changes colour) by saying where the clip
ends up over a span, in place of keyframes (spec §2, `motion/actions`). The clip inspector redesign
names what it must not be: actions buried in a section, no selected action, animated rows with no
mark, a write that vanishes into an end state, fields that move with the playhead (roadmap-09 ADR).
Who it is for and how it must feel are not recorded; see Open.

## Promises
- P1 [agent, spec §2] An action is a span on one clip with a curve and an end state. Over the span
  each property the end state names moves from what was in force to its end value. There is no
  keyframe tool and no keyframe graph.
- P2 [agent, spec §5.4] The end state is held after the span until a later action changes it.
  Actions run in time order, each from what the earlier ones left, and change only what they name.
- P3 [agent, spec §6c] Actions on one clip never overlap, and none is made or moved to run past the
  clip's end: both are refused, naming the action in the way or the clip's end. Times count from
  the clip's own start, so a moved clip takes its actions with it.
- P4 [agent, spec §6c] Add Action (⌥⌘K, Clip ▸ Add Action, the lane's +) adds a 1-second Linear
  action at the playhead with an empty end state, in one undo step: nothing changes until it is
  edited. `add_action` takes a length, so an agent can place a shorter one where 1 s has no room.
- P5 [owner asked 2026-12-22, #740] That 1 s default is snapped to the project's frame grid, and
  is at least one frame.
- P6 [inferred] Add Action needs the playhead over a selected clip; otherwise the menu item is
  greyed and the + beeps. The new action is selected and the playhead stays at its start, so the
  preview shows an end-state edit only once the playhead moves through the action. With several
  clips selected it goes on the first one under the playhead, unselected.
- P7 [agent, spec §5.4] Numbers ramp along the curve. Switches, pop-ups and text hold, then switch
  at the action's end, and a section turned on inside an action appears whole at the end. Filters
  and obscure regions ramp entry by entry while both ends hold the same entries; an entry that
  changes kind switches alone, and a list whose length changes switches whole.
- P8 [owner 2026-10-22, G-40] A graphic's colour property blends through OKLab with straight
  alpha, always: there is no setting and no per-action choice.
- P9 [owner 2026-10-22, session note oklab-all-then-92] Every other colour an action ramps blends
  the same way (shadow, chroma key, 3D light, text, outline, backdrop, word captions, by G-43); a
  colour whose two ends are equal stays exact.
- P10 [owner 2026-10-07, G-34] A graphic clip's properties are action targets: numbers and colours
  ramp; strings, booleans and choices switch at the end.
- P11 [agent, G-41] A graphic's image switches at the end too (G-42), and a property its module
  marks `animate: false` is refused by name; the Clip tab shows it ⊘.
- P12 [agent, AU-88] Every sound setting the clip's chain runs is an action target beside Volume
  and the fades: numbers ramp, switches change at the end, and Voice Isolation ramps from 0 on a
  clip that has none.
- P13 [agent, SR-10] A media clip's rate is an action target, ×0.1–×1000 (a Speed action). Its
  rules are the Speed ramps brief's.
- P14 [agent, spec §5.4] These belong to the clip and never animate: motion presets, a shape's own
  properties, word timing, a cutout's presence, subject and quality, Hide While Silent, the depth
  of field mode, ducking, Keep pitch, the fade shapes, the voice effect, a nest clip's mono. In the
  Clip tab they edit the clip whatever is selected. `set_action_end` refuses `video.motion`,
  `video.hide_silent`, `text.words`, `video.cutout.subject`, `.quality` and a `shape` by name.
- P15 [agent, roadmap-07-deepening] An end value is not range-checked when it is set: an agent may
  aim past a property's range, the value is kept as written and held to the range as the clip is
  drawn. A graphic property, a rate and the filters (how many, and how strong: `filters.md` P27) are
  checked when set. An unknown key or a value of the wrong
  kind is refused naming its path.
- P16 [owner 2026-11-07, #535] An action's end is refused a crop, corner radius or chroma key on a
  clip `set_video` refuses them on, in the same sentences. Removing one, ending it at neutral and
  `off` stay allowed.
- P17 [agent, CI-14] `set_action_end` merges into the end state. A `null` takes a property out of
  the action, and a path in `off` switches an optional property off at the action's end, which is
  what unticking a switch in the Clip tab does.
- P18 [agent, ST-9] The curves are Linear, Ease In, Ease Out, Ease In Out and Smooth. Smooth takes
  a value through the keys of touching actions without stopping and never past a key; alone it is
  Ease In Out, and a gap of one frame ends the run. A Speed action and a transition refuse Smooth.
- P19 [owner date not recorded, roadmap-09-clip-inspector] The action lane is pinned at the top of
  the Clip tab, above its sub-tabs, and mint is the action colour, used for nothing else (CI-4,
  CI-5).
- P20 [owner date not recorded, roadmap-09-clip-inspector] With an action selected every field that
  can animate shows and writes the value at the action's END; the value at the playhead is a
  read-only tick. Fields do not move with the playhead (CI-2).
- P21 [agent, CI-1] At most one action is selected, on the single selected clip: by a click on its
  band, or when the playhead moves into its span, never by an edit, undo or redo under a still
  playhead. It stays selected when the playhead leaves; Esc, the Clip chip or another clip
  selection leave it. Selection is not undoable, not saved and has no agent mirror: an agent names
  an action by id (X3).
- P22 [agent, CI-2] Clicking a band puts the playhead at the action's end, one frame short when
  the action ends with its clip, so the preview shows the state the fields edit. A camera layout's
  first-frame cut is the one exception to end-only writes; its rules are Camera layouts' (CI-17).
- P23 [agent, CI-7] A row's mark says what the selected action does to it: ◆ animated by it (with
  "at end" on a switch), ◇ by another action, ○ follows an animated value, ⊘ never animates and
  edits the clip. A sub-tab's and a section's ◆N agree (CI-6), and the sections the action
  animates open by themselves without changing the person's own layout (CI-8).
- P24 [agent, CI-9] With an action selected, a section's Reset slot reads Clear, only while the
  action animates one of its rows. Clear, the ◆'s × and "Remove from action N" take a property out
  of the action, back to what was held; "Set end value to default" animates to the default instead.
- P25 [agent, CI-13] With an action selected, a move, scale, rotate, crop, nudge or wrap-width drag
  on the canvas starts from the action's end and writes it, in one undo step; the box drawn stays
  the frame at the playhead. A multi-selection and a shape's box resize always edit the clip.
- P26 [owner 2026-11-05, CI-19] With one clip and no action selected, a canvas move, resize, rotate
  or crop past a finished action holding what the gesture writes is refused with a beep: "action N
  on this clip's lane holds its position at the playhead, so a move here would show only before
  it. Select action N first."
- P27 [owner 2026-12-22, #723] Add Filter, Add Region, Place on Canvas and Remove build the clip's
  list from the clip's own list, never from the end values shown while an action is selected.
- P28 [agent, #723] The same addition or removal is made at the ends of the clip's actions in the
  same undo step. Where an end holds a different number of entries from the clip, Remove is off
  while that action is selected.
- P29 [owner 2026-09-30, #102] A lone button that edits the clip inside a section that animates
  (Normalize) carries a boxed "clip" tag while an action is selected.
- P30 [agent, CI-4] Actions are numbered in time order, the same on the timeline, in the lane and
  in "editing N". The number is a position: it changes when an action moves past another.
- P31 [agent, CI-11] A band's body moves the action and its outer 5 pt resize it, on the timeline
  and in the lane alike: one undo step ("Move Action", "Resize Action"), whole frames, at least one
  frame, stopping at the neighbouring actions and the clip's ends, with no snap to the playhead or
  other edits. A drag never shows a refusal; the band stops (X1's quiet case).
- P32 [agent, CI-10] A typed Start, Length or end value Frame Job won't take beeps and shows the
  core's sentence after "Refused: " at the inspector's foot, until the project changes or it is
  clicked.
- P33 [agent, SR-22] An action a trim left running past its clip's end can be re-curved, moved
  earlier or shortened, never ended later. Only the part inside the clip plays.
- P34 [agent, #772] The Clip tab's lane shows the whole clip, with the clip's transition hatch,
  fades and motion wedges under its bands (CI-12); the wedges show only while the clip's picture
  is on. Its Curve pop-up shows the short names (Linear, In, Out, In Out, Smooth) beside a glyph of
  the curve.
- P35 [inferred] The lane draws the playhead as a thin line, and a clip with no actions reads
  "no actions · ⌥⌘K adds one". With several clips selected it reads "Select one clip to edit its
  actions."
- P36 [inferred] Length takes 0.01 to 36,000 s, with quick picks of 0.25, 0.5, 1 and 2, held to the
  clip's length. ⌫, Edit ▸ Delete and the lane's trash remove the selected action ("Remove
  Action"); ⌘⌫ still ripple-deletes the whole clip.
- P37 [agent, spec §6b] Trims, slip and roll leave actions at their clip times. A speed change or
  rate stretch keeps each at its fraction of the clip. Duplicate, Copy and Paste, Nest and Detach
  Audio keep them; Paste Attributes, a freeze frame's still (which bakes the look at its frame) and
  a blurred background copy carry none.
- P38 [agent, spec §6b] Split shares the actions between the halves. One that spans the cut becomes
  two: the first ends at the values reached at the cut, and both keep the curve.
- P39 [agent, roadmap-05-transitions-motion] A transition that gives the incoming clip an earlier
  first frame moves its actions with that frame, so a zoom stays on the frame it was drawn over.
- P40 [agent, #771] A band drag's readout gives the action's times as the project holds them:
  where the band stops, the readout, and on the timeline its place, stop with it. An action
  removed under the drag leaves no readout.

## Accepted limits
- L1 [agent, CI-11] A band 15 pt wide or narrower has no grips and only moves: zoom the timeline in
  or type a length.
- L2 [agent, CI-12] At the inspector's minimum width (280 pt) the Curve pop-up is the first thing
  in the lane's detail row to truncate.
- L3 [agent, ST-9] Under Smooth a key that is not a peak can be passed more slowly than a free
  spline would pass it: no overshoot was put ahead of the smoothest speed.
- L4 [inferred] A split through an eased action matches the values at the join, but the pace can
  change there.
- L5 [agent, roadmap-02-ten-phases] An action can ramp a text Reveal's In and Out, which slides
  the reveal's own timebase: legal, and rarely what anybody wants.

## Not wanted
- N1 [owner 2026-10-30, AU-80] Keyframes: declined when the volume line was built, so a point on it
  is an action's end and "Actions, not keyframes" stands. SR-1 declined them for a rate too.
- N2 [owner 2026-09-30, #102] From the inspector handoff: a dashed border on ⊘ rows, a "now …" tag
  on ○, colour and pop-up rows, and an action-colour border on an animated colour well. The ⊘
  mark, the coral playhead tick and the ◆ already say it.
- N3 [agent, R5-4] A motion preset as an action target: a preset is anchored to the clip's two
  ends, so there is nothing to ramp between two states.
- N4 [agent, CI-9] The handoff's remove button at a row's right end: the ◆ becomes × in the gutter,
  because a button shown on hover would shrink the slider under the pointer.
- N5 [agent, CI-11] The handoff's two-frame minimum for an action: one frame is the core's own.

## Open
- Intent: who actions are for and how they must feel are in no record. Best reading: someone who
  finds keyframe graphs heavy sets where a clip ends up and trusts the span and curve, and can
  always tell whether a field edits the clip or an action. Is that right?
- Add Action leaves the playhead at the new action's start, so editing its end shows nothing in
  the preview (#653). Only `motion/add-an-action` states it; CI-2 parks the playhead at the end on
  a band click "so the preview shows the state the fields show". Which is meant after Add Action?
- The owner's "Yes, all colours" for OKLab (2026-10-22) is not in a repo document: G-43 records the
  rule and names no owner; only G-40, for a graphic's colours, does.
- The owner's choice of the pinned lane, mint and end-value fields has no date in the roadmap-09
  ADR.
- CI-3 says `set_action_end` still takes ducking and Keep pitch from an agent, and AU-85 says they
  are not animated: an agent's end naming them appears to be stored, report success and do
  nothing, the case §5.4 refuses `video.motion` to avoid. Refuse them, or leave it? (Answered for
  ducking on 2026-12-31: refused, `ducking.md` P40, #886. Keep pitch and the voice effect were
  not asked.)
- `motion/edit-an-action` gives the coral "now …" tag to any row with no slider; spec §4.3 gives it
  to a field-only row, and #102 struck it for ○, colour and pop-up rows.
- `motion/change-an-action` says a typed Length under half a frame shows an error alert, not a
  refusal at the inspector's foot. No record decides it (CI-11 notes a zero length is invalid
  input).
- Nobody was asked about: Add Action's 1 s and Linear, auto-selecting an action when the playhead
  enters its span (CI-1), numbering by time order (CI-4), and what each edit does to a clip's
  actions (the P37 and P38 lines).
