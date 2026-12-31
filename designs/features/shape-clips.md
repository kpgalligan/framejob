# Shape clips

Covers: Shape clips
Decision records: `designs/spec/11-decisions/foundations.md` ("Text and shapes are described, not
rasterized, in the model"), `chrome-inspector-keys.md` (CI-9, CI-13), `chrome-inspector-keys-2.md`
(CI-16, CI-18, CI-19), `precision-3.md` (PR-16; PR-17, withdrawn by PR-19), `precision-4.md`
(PR-21), `deepening-7.md` (#740, #778); spec §4.2, §4.3d, §4.4, §5.2b, §5.3, §6b, §6e;
`designs/adr/roadmap-02-ten-phases.md` (phase 6, gradients), `milestones-record.md`; issue #665
(the owner's answer of 2026-12-30)

## Intent
A person, or an agent driving Frame Job, draws a rectangle, an ellipse, a line or an arrow over the
video "to frame something, point at it, or put a plate behind a title"
(`text-and-shapes/shape-clips`); spec §1 counts shapes in what "a real cut" needs. A shape is a
description Frame Job draws, never a picture file (foundations), so it has no source, runs any
length, and every number of it can be changed later. MAP.md's reader publishes video and is not an
editor; whether that person is meant to draw shapes by hand, and how it must feel, is in no record;
see Open.

## Promises
- P1 [agent, spec §4.4] Add Shape in the timeline bar offers Rectangle, Ellipse, Line and Arrow. It
  has no menu item and no key.
- P2 [inferred] The new shape starts at the playhead on the front-most track of the timeline that
  is open, or on a new track in front of everything when the overlap rule refuses it there. It
  comes selected, with the Shape sub-tab showing. The undo step is named after the kind ("Add
  Rectangle"); an agent's `add_shape_clip` step is "Add Shape".
- P3 [agent, spec §6b] A shape has no source: it lasts 5 s unless a length is given and trims to
  any length. `add_shape_clip` takes a track, a start, an optional length and an optional `shape`,
  which is a `set_shape` patch laid over the default (a kind's name alone: `agent-access.md` P17).
- P4 [owner asked 2026-12-22, #740] A length nobody gave is snapped to the project's frame grid
  and holds at least one frame, a new shape's 5 s included.
- P5 [agent, spec §5.2b] The default shape is a 320 × 120 px rectangle with a 6 px white stroke,
  no fill, no gradient and square corners. A line or arrow made from it runs from the box's
  bottom-left corner (`from` [0, 1]) to its top-right (`to` [1, 0]), until P37 is built.
- P6 [agent, spec §6b] A shape made as an Arrow starts with the head at its end on, since an arrow
  with no head is a diagonal line; an explicit `arrow_end: false` still wins. A shape switched to
  Arrow afterwards keeps the heads it had, so it may have none.
- P7 [agent, spec §5.3] A box larger than the canvas starts at Fit scale when Fit new clips to
  canvas is on, as oversized footage does.
- P8 [agent, spec §5.2b] Kind changes only the kind. A value that does not apply to the new kind
  is kept and its row greyed, not cleared: Corner radius is a rectangle's, the Gradient section a
  rectangle's or ellipse's, the Arrowheads section a line's or arrow's. A rounded rectangle is a
  rectangle with a radius, not a kind.
- P9 [inferred] The inspector's fields stop at Width and Height 1–20,000 px, Corner radius
  0–2,000 px, stroke Width 0.5–200 px and fill Opacity 0–100 %; a number typed outside is brought
  to the nearest limit. A radius past half the box's shorter side draws as that half. However
  large its box, a shape is drawn at no more than 8,192 px a side.
- P10 [inferred] An agent's `set_shape` is not held to those stops: width and height must be above
  0, the radius and the stroke's width 0 or more, a colour four numbers from 0 to 1, an end two
  finite numbers. A value outside is an error naming the key and the value sent ("shape.width must
  be greater than 0, not 0"); nothing is pulled into range.
- P11 [agent, spec §4.2] On a shape a corner handle keeps the proportions, ⇧ frees them, and a
  side handle changes one axis.
- P12 [inferred] The drag resizes the shape's box, not its scale, so the stroke keeps its
  thickness and the new size shows in Width and Height. ⌥ resizes about the centre, and the drag
  holds each side between 4 and 20,000 px. Scale in Transform is the other thing: it enlarges the
  finished drawing, stroke included.
- P13 [agent, spec §4.2] A selected line or arrow has a handle at each end.
- P14 [inferred] The end handles are round, beside the box's square handles and rotation grip.
  Dragging one moves that end only, as one undo step, "Move Endpoint" (Esc: `picture-layout.md`
  P9). The end stops at the box's edge, does not snap, and has no field in the inspector. Where an
  end sits on a corner its round handle covers the square one and takes the press, which on a new
  line is two of the four corners.
- P15 [agent, spec §5.2b] An end is a place in the box, not on the canvas ([0, 0] the top-left
  corner, [1, 1] the bottom-right), so resizing the box stretches the line and rotating the box
  turns it.
- P16 [agent, CI-13] An endpoint drag, like the box resize (`actions.md` P25), always changes the
  clip itself: with an action selected, and past a finished action, where it is never refused
  (CI-19).
- P17 [agent, CI-18] With an action selected every row of the Shape sub-tab shows ⊘ and still
  edits the clip, since a shape's own properties never animate (`actions.md` P14). A shape's
  position, scale, rotation and opacity animate through Transform like any clip's.
- P18 [inferred] Nothing draws outside a shape's box. A rectangle's or ellipse's stroke sits
  inside it, so a thicker stroke does not make the shape bigger, and a line along the box's edge
  shows half its stroke.
- P19 [inferred] Only Kind Arrow draws heads: a Line keeps its two ticks and shows none. A head's
  tip sits on the end and the line stops at the head's base; its length and its width are each
  four times the stroke's width, in the stroke's colour.
- P20 [inferred] A line or arrow is drawn by its stroke. With Stroke off a Line shows nothing, Fill
  paints nothing on either kind although its rows stay live, and an Arrow with Stroke off draws
  only its heads, in the fill's colour.
- P21 [owner asked 2026-12-28, #778] A shape's Stroke is on by default: the Stroke section's Reset
  and a row's Reset to Default give the 6 px white stroke, never no stroke, and the section counts
  as changed whenever the stroke is not that one, switched off included.
- P22 [inferred] Turning Stroke off forgets its width and colour, so on again is 6 px white.
  Turning Fill off forgets its colour, so on again is opaque white, and Fill's Reset turns it off.
  Fill's Opacity fades the fill alone, never the stroke or a gradient.
- P23 [agent, CI-9] The Shape section's Reset writes only the corner radius, back to 0; the kind
  and the box stay.
- P24 [agent, spec §5.2b] A rectangle or ellipse can take a gradient, linear or radial. It covers
  the flat fill without removing it, so turning it off (the tick, the section's Reset, or
  `{gradient: null}`) brings the fill back exactly, or leaves the shape hollow if it had none. A
  new gradient is linear at 0°, black to white.
- P25 [agent, spec §5.2b] A gradient holds 2 to 8 stops. Fewer or more is an error naming the
  count ("shape.gradient.stops must hold at most 8 stops, not 9"), never trimmed; one stop is a
  flat colour, which Fill already is.
- P26 [agent, spec §5.2b] Stops need not be in order: one may be moved past another, the rows keep
  their order, and the draw sorts them by position.
- P27 [agent, spec §5.2b] Angle is degrees from the right, turning anticlockwise (0° runs left to
  right, 90° bottom to top). Radial ignores it and keeps its number; a line or arrow keeps a
  gradient it was given, greyed and not drawn.
- P28 [inferred] A linear ramp's first and last positions land on the box's edges at every angle.
  A radial one runs from the box's centre in an ellipse of the box's proportions, 100 % touching
  the middle of each side. Past the end stops the end colours carry on. The ramp is cut to the
  shape, rounded corners included, and the stroke is drawn over it.
- P29 [inferred] Add Stop puts a stop in the middle of the widest gap (the one nearer 0 % on a
  tie), in the colour the ramp already has there, so the picture does not change. Turning a
  gradient off forgets it: ticking it again starts at black to white, and only Undo brings the
  old ramp back. Remove is greyed at two stops and Add Stop at eight. With several shapes selected,
  an edit gives them all the same whole gradient, not only the row changed.
- P30 [agent, spec §4.3d] An agent may send `gradient` with one key and keep the rest; a `stops`
  list it sends replaces every stop.
- P31 [agent, spec §6b] Paste Attributes gives a shape another shape's paint (stroke, fill,
  radius, heads, gradient) whole, and leaves its kind, its box and its two ends.
- P32 [inferred] A shape clip has the Shape, Picture and Clip sub-tabs and no Color sub-tab. Its
  Picture sub-tab has no Crop, Corner Radius, Chroma Key or Background section; what an agent is
  told when it sets one is `picture-layout.md` P6.
- P33 [agent, spec §6b] A solid-colour background is an ordinary shape clip (`backgrounds.md` P7,
  P8), so every line here holds for it.
- P34 [measured, PR-16] A shape's gradient is drawn at 16-bit float exactly where its frame is
  delivered deeper than 8 bits: a movie export row that keeps the depth, and a frame saved deep.
  Everywhere else (the preview, the 8-bit rows, JPEG, GIF, APNG) it is the 8-bit dithered ramp it
  always was, and a flat shape, a line and an arrow are 8-bit in every frame.
- P35 [owner 2026-11-13, PR-21] A saved frame that shows a shape with a gradient counts as deep,
  as a frame that shows a graphic does. (Accepted as recommended.)
- P36 [agent, PR-21] That frame, from File ▸ Save Frame… or `render_frame` as PNG or HEIC, is a
  16-bit PNG or a 10-bit HEIC: alone, over 8-bit video or beside a graphic, and when the shape is
  inside a nest. A gradient shape elsewhere on the timeline does not count, and a frame of only
  flat shapes, lines and arrows stays 8-bit.
- P37 [owner 2026-12-30, #665] A new line or arrow starts with its ends set in from the corners,
  so it draws whole. Nothing draws outside the box, and existing shapes are unchanged (accepted
  as recommended). (Not yet built.)

## Accepted limits
- L1 [measured, PR-16] The preview and an 8-bit file show the dithered ramp and a deep file the
  exact one, so the two differ by up to about one 8-bit level a pixel; a deep gradient shape's
  stroke and soft edge differ in their low bits too.
- L2 [measured, PR-16] A `hevc_10bit` file gains little from the deep ramp: the encoder bands a
  still, smooth ramp itself. More than six different deep gradient shapes on one frame are redrawn
  every frame, correct and slower.

## Not wanted
- N1 [agent, spec §5.2b] Refusing gradient stops that are out of order: dragging one stop past
  another is how a gradient is edited, and the drag would stop working half way.
- N2 [agent, spec §5.2b] A gradient that clears the fill it covers: both are kept so that turning
  the gradient off is an exact undo of turning it on.
- N3 [agent, spec §5.2b] Refusing, or clearing, a gradient on a line or arrow: the Kind pop-up
  would delete a value on its way past that nobody could get back.
- N4 [measured, PR-16] Drawing a gradient shape at 16 bits in the preview and the 8-bit outputs:
  those outputs are not dithered, so the exact ramp would band there (runs of about 33 px on the
  measured fixture) where the 8-bit dithered draw does not.

## Open
- Intent: who draws a shape by hand, and how it must feel, are in no record. Best reading: someone
  marking up a screen recording, who wants an arrow or a box that looks right the moment it is
  added and stays crisp at any size. For MAP.md's non-editor, are shape clips that tool, or are the
  bundled graphic templates (Arrow highlight, Callout) with shapes kept as the plain building block?
- #665: how far a new line's or arrow's ends are set in (the P37 line) was not said, and is for
  the fix.
- Three floors for a box's side and none recorded: 1 px in the fields, 4 px in a handle drag, any
  number above 0 from an agent (P9, P10, P12). An agent may also put an end outside the box, where
  nothing draws, and size a box past 20,000 px. Is the difference meant?
- A box may be 20,000 px a side and is drawn at no more than 8,192 px; only
  `text-and-shapes/shape-settings` says so, and no record says what a person sees between the two.
- Spec §4.3d lists Shadow among the Shape sections; the pages put Shadow on the Picture sub-tab.
- The same edit is named "Add Rectangle" from the timeline bar and "Add Shape" from an agent (P2);
  no record chose either name.
- A shape's size, colours and gradient cannot be animated (`actions.md` P14). No record shows it
  was considered and turned down, or that it is wanted later.
- Add Shape has no menu item and no key (P1), where Add Text has T. No record says whether that
  was a choice.
- Nobody was asked about the defaults (320 × 120 px, 6 px white, no fill, a gradient's black to
  white) or the head's size (four times the stroke); the head's size is in no record at all.
