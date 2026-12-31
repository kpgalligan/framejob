# Zoom to Region

Covers: Zoom to Region
Decision records: no series of its own. The rules are spec §4.2 (the region mode on the canvas),
§4.3b (the action lane's header buttons), §5.3 (the frame a rectangle is given in), §6c
(`add_zoom_action`) and §9 (bare Z); in `designs/spec/11-decisions/`, `stage-3d.md` (ST-15 as
amended at ST7 (e), and ST-9 (d)), `chrome-inspector-keys.md` (CI-10), `deepening-7.md` (#827 (b))
and `deepening-8.md` (#781, shared with Spotlight and Obscure);
`designs/adr/roadmap-02-ten-phases.md` (phase 3, where it was built, and its known limits),
`milestones-record.md`, `roadmap-05-transitions-motion.md` (R5-4, a During preset),
`roadmap-07-deepening.md` (the `region` argument) and `app-file-history.md` (the second hint).
What every action does is `actions.md`; Auto Zoom, which plans these same actions, is
`auto-zoom.md`; Aim 3D Camera is `film-in-3d.md`; Place on Canvas, the mode's other use, is
`spotlight-and-obscure.md`. Issues #845, #885, #886, #900 and #879 hold the owner's answers of
2026-12-31.

## Intent
A person with a screen recording, or an agent driving Frame Job, zooms the picture in on the part
that matters and pulls back out again by drawing the rectangle, with no scale or position to work
out (`motion/zoom-to-region`; `roadmap-02-ten-phases`, whose phase 3 names remove silences, zoom
to region and obscure "the screencast trio"). MAP.md's reader publishes video, is not an editor
and wants the tool to do the editing; Auto Zoom makes these same zooms for them from a
recording's clicks, and this is the zoom made by hand. No source records the owner's intent for
it, or what it must feel like; see Open.

## Promises

*What a zoom is*
- P1 [agent, spec §6c] Zoom to Region adds one action to a clip whose end is the scale and
  position that bring a rectangle to the canvas. It writes scale, x and y only, never the angle,
  and it is an ordinary action from then on (`actions.md` P2, P3, P26; X4).
- P2 [agent, spec §6c] The zoom runs 1 second (`actions.md` P5 holds the snap to the frame grid)
  on the Ease In Out curve, where Add Action's is Linear (`actions.md` P4).
- P3 [agent, spec §6c] Fit, the default, shows the whole rectangle. Fill covers the whole canvas,
  and what does not match the canvas's shape is cropped. Both are measured through the clip's
  rotation.
- P4 [agent, spec §6c] The rectangle is read on the picture as it is where the zoom starts, with
  earlier actions applied and the crop and rotation in force there, so a tighter zoom can be drawn
  on a clip that is already zoomed.
- P5 [agent, spec §6c] The scale stops at 1,000 %, the most a layer takes. A rectangle too small
  to reach its size at that scale still lands centred; only the magnification falls short.
  (Until P28 is built.)
- P28 [owner 2026-12-31, #886] A zoom rectangle that is too small is refused in a sentence. (An
  agent's case; accepted as recommended. Not yet built.)
- P6 [agent, spec §6c] Zoom Back adds an action of the same length and curve whose end is the
  clip's own scale, x and y, the values it has outside any action, whatever earlier actions did.
- P7 [inferred] On a nest clip a zoom moves everything inside the nest.

*Drawing it on the canvas*
- P8 [agent, spec §4.2] Z, or the zoom-in magnifier in the Clip tab's action lane (spec §4.3b),
  turns on a mode over the canvas in which one dragged rectangle becomes a zoom at the playhead,
  as one undo step, "Zoom to Region". The release ends the mode.
- P9 [inferred] While the mode is on the pointer is a crosshair and a hint at the top of the
  canvas reads "Drag a rectangle to zoom to it · ⇧ fills · Esc to cancel". The new action is
  selected, and the playhead stays at the zoom's start.
- P10 [agent, spec §4.2] The rectangle drags free, with no aspect lock. While it is dragged a
  second, dimmer, dashed outline shows what the canvas will show once the zoom lands: larger
  than the drag under Fit, smaller under Fill. ⇧ chooses Fill.
- P11 [inferred] ⇧ is read at every step of the drag, so the choice can change before the
  release and the dashed outline follows it. The drag may start outside the picture.
- P12 [agent, spec §4.2] A drag under 6 canvas pixels wide or high, or a click with no drag,
  beeps and leaves the mode on. On a rotated clip the rectangle zoomed to is the box around the
  drag in the clip's own frame.
- P13 [agent, spec §4.2] The mode needs exactly one selected clip that is drawn on the canvas at
  the playhead; otherwise Z beeps and no mode starts.
- P14 [inferred] Z also beeps for a clip on a locked track (X14). The zoom-out magnifier, Zoom
  Back, needs the same one clip and beeps the same way; it has no mode, no key and no rectangle,
  adds its action at the playhead as one undo step, "Zoom Back", and selects it.
- P27 [owner 2026-12-31, #885] Zoom to Region and Zoom Back each get a Clip menu item. (Accepted
  as recommended. An app change, not yet built.)
- P29 [owner 2026-12-31, #900] Zoom Back straight after drawing a zoom starts where that zoom
  ends, and is not refused as an overlap. (Accepted as recommended. Not yet built: today the
  page tells the person to move the playhead first.)
- P15 [agent, spec §4.2] Z again, the magnifier again, or Esc leaves the mode with nothing added.
  (Only one canvas mode is on at a time: `chroma-key.md` P18.)
- P16 [agent, #781] The mode ends when the selection moves off its clip, and when the playhead
  leaves the clip however it moves: an edit, a scrub or playback. With Loop on over that clip it
  ends at the first wrap. A mode the playhead closed does not take the keys from a field, the
  transcript or a curve that held them.
- P17 [agent, CI-10] A zoom that cannot be added, because it would overlap another action or run
  past the clip's end, beeps and shows the reason at the foot of the inspector, with no undo
  step. A rectangle already drawn has closed the mode by then.
- P18 [agent, ST-15] On a clip filmed in 3D at the playhead Z is refused (`film-in-3d.md` P34
  holds the sentence). A mode that is on ends when its clip becomes filmed, by an edit or a
  playhead move. Zoom Back still works on a filmed clip.
- P19 [agent, roadmap-05-transitions-motion] On a clip with a During motion preset the zoom is
  worked out as if the preset were not there, and a second hint says so: "This clip has During
  motion — the zoom is solved without it".
- P20 [agent, app-file-history] That second hint follows the clip: it appears or goes when a
  During preset is added or cleared while the mode is on.

*For an agent*
- P21 [agent, spec §6c] `add_zoom_action` takes the clip, the start in clip time, the rectangle,
  and optionally the length, `fit` or `fill`, and the curve; it answers the new action's id. Its
  undo step is "Zoom to Region", or "Zoom Back" for a null rectangle.
- P22 [agent, ST-9] The curve may be any of the five, Smooth included (`actions.md` P18).
- P23 [agent, roadmap-07-deepening] `region` must be sent: `null` is a Zoom Back, and a call
  that leaves it out is refused by name, saying what to send (`agent-access.md` P18 holds the
  rule).
- P24 [agent, spec §6c] The rectangle is `{x, y, width, height}` in the clip's own pixels: x and
  y are its centre, measured from the centre of the cropped picture. A list in place of the
  object, an unknown or missing member, a value that is not a number, and a width or height not
  above 0 are each an error naming the member (`region.width must be greater than 0`).
- P25 [agent, spec §6c] On a clip with no picture the call is an error. Every refusal of a new
  action applies to it unchanged (`actions.md` P3).
- P26 [agent, #827] The rectangle stays measured from the cropped picture's centre, though a
  stored Obscure region or spotlight is now measured from the whole picture's
  (`spotlight-and-obscure.md` P24). On a cropped clip the two differ by half the crop's
  imbalance each way, and the tool's description says how to convert.

## Accepted limits
- L1 [agent, roadmap-02-ten-phases] Rotation and crop are read where the zoom starts. If either
  is animated inside the same action, the rectangle drifts across the action's span.
- L2 [agent, roadmap-05-transitions-motion] A During preset keeps moving the clip under the zoom,
  so the rectangle does not sit exactly in place (P19's hint is the notice).
- L3 [inferred] Once focus has left the canvas, for example after a click in the inspector, Esc
  no longer reaches the mode; Z or the magnifier is the way out.
- L4 [agent, roadmap-07-deepening] The tool's schema lists the rectangle's four members with no
  description of each; the frame they are measured in is said once, in `region`'s own description.
- L5 [owner 2026-12-31, #845] Zoom to Region's drawing mode is left as it is across a loop's wrap
  (P16), where crop mode stays on across one. (The recommendation's leaning, accepted.)

## Not wanted
- N1 [agent, spec §4.2] An aspect lock on the dragged rectangle: a rectangle already the canvas's
  shape fits and fills identically, so Fill could never be reached from the canvas.
- N2 [agent, roadmap-02-ten-phases] The zoom as an Add Action and a typed end, with each door
  working out the scale and position itself: one edit gives the canvas, the button and an agent
  the same answer, and a drag is one undo step.
- N3 [agent, ST-15] Zoom to Region greyed out on a clip filmed in 3D: ST7 replaced it with a
  refusal in a sentence naming Clip ▸ Aim 3D Camera.

## Open
- Intent: no source says who the owner wants this for beside Auto Zoom, or what it must feel
  like. Is drawing a zoom by hand a first-class job, or the way to correct what Auto Zoom made?
- Zoom to Region and Zoom Back have no menu item until P27 is built; where the two items sit in
  the Clip menu, and whether Zoom Back gets a key, are for #885's fix. The menu item "Zoom" that
  MAP.md listed for this entry was Window ▸ Zoom, the system's window command: it moved to The
  editor window on 2026-12-31 (the owner's boundary decision, #879), so this entry lists no menu
  item until the two are added.
- For #900's fix, not decided: whether Zoom Back starts at the zoom's end whenever the playhead
  is inside a zoom, or only at its start.
- Read from the code on 2026-12-31, not run: the mode ends when the playhead leaves the clip, so
  only a loop that reaches the clip's end drops it; a loop wholly inside the clip should not
  (against P16's "at the first wrap").
- Defaults nobody was asked about: 1 second, Ease In Out, Fit with ⇧ for Fill, the 6-pixel
  smallest drag, Zoom Back returning to the clip's own framing and not to where it was before the
  zoom, and the 1,000 % clamp (an agent's too-small rectangle is to be refused, P28; what the
  canvas does with a drag that small was not asked).
- Record against record: spec §4.2 still reaches the mode from "the Video sections' Zoom to
  Region…" button; §4.3b, the page and the app have it in the action lane's header, with Zoom
  Back beside it.
- Record against record: §11's index row for ST-15 still says Zoom to Region is "disabled" on a
  filmed clip; the entry as amended at ST7 wins (`film-in-3d.md` holds the same note).
- Lines with no record, stated by the page alone: the nest clip's zoom (P7), the hint's words and
  the new action selected (P9), ⇧ read through the drag and a drag begun outside the picture
  (P11), the locked track and Zoom Back's own rules (P14), and Esc after focus has left (L3).
