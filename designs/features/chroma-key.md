# Chroma Key

Covers: Chroma Key
Decision records: no series of its own. The rules are spec §4.2 (one canvas mode at a time), §4.3a
and §4.3b (the section and which clips have it), §5.2a (`video.chroma`), §5.4 (how it animates),
§6e (`set_video`) and §7.5 (where the key sits in a clip's picture); in
`designs/spec/11-decisions/`, `deepening-5.md` (#524, #535, #536), `deepening-7.md` (#753),
`deepening-8.md` (#781, shared with the other canvas modes), `graphics-6.md` (G-43), `hdr-2.md`
(HD-13 (g), (h)), `hdr-3.md` (HD-19 (c), HD-20 (a), HD-22 (g)), `grading.md` (GR-2, GR-4, GR-7),
`grading-3.md` (GR-16) and `mattes.md` (MT-4); `designs/adr/roadmap-01-m1-m3.md` (M3, where it was
built) and `effects-survey.md`. Held by neighbours and not restated here: a key across a switch
between SDR and HDR, and what the pick stores in an HDR project (`hdr-projects.md` P11 to P13, L3,
P41); the key colour blending in OKLab inside an action (`actions.md` P9) and the refusal at an
action's end (`actions.md` P16); a key on a graphic clip (`motion-graphics.md` P8) and on a nest
clip (`nests.md` P15, P16); the source conversion running before the key
(`source-colour-and-camera-log.md` P42); Show Ungraded leaving the key on and never reaching a
pick (`grading.md` P60, P62); a key on a matte track's clip shaping the window it cuts
(`matte-tracks.md` P21); the hole a key leaves shaping a shadow (`shadow-and-reflection.md` P15).
Issue #899 holds the owner's answer of 2026-12-31 on a pick where no clip draws.

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner 2026-12-29) has a clip filmed
against a green or blue screen and wants whatever is on the tracks behind it to show through
(`effects/chroma-key`). They point at the background on the preview and the key is on; three
amounts tidy the edge. Frame Job has had it since M3, "Polish" (spec §10), as "a keyer with a
picker and spill" (`effects-survey`), and the record's one engineering rule is that a clip with no
key draws byte for byte as it did without the feature (`roadmap-01-m1-m3`). How good a key has to
be on real footage, and whether a person or an agent is expected to tune it, are not recorded; see
Open.

## Promises

*What the key does*
- P1 [agent, spec §4.3b] Chroma Key removes one colour from a clip, so whatever is behind it shows
  through. Its controls are a key colour, which can be picked on the canvas, and Tolerance,
  Softness and Spill.
- P2 [agent, spec §5.2a] A clip has one key or none, and none until it is set. A new key is pure
  green (`[0, 1, 0]`) at Tolerance 20 %, Softness 10 % and Spill 50 %.
- P3 [inferred] Everything within Tolerance of the key colour is removed completely. Past it the
  picture fades back in over Softness, so a low Softness gives a hard edge. Spill pulls what is
  left in that soft edge toward a grey of its own brightness, so at Softness 0 it has almost
  nothing to act on.
- P4 [agent, roadmap-01-m1-m3] A clip with no key draws exactly as it did before the key existed.
- P5 [inferred] The key reads the clip's picture before its grade: Light, Color, the wheels, the
  curves and a look do not change what is keyed, and the filters act on what the key left.

*The Chroma Key section*
- P6 [agent, spec §4.3a] The section is on the Clip tab's Picture sub-tab after Crop and Corner
  Radius, for clips whose source has pixels of its own: a clip of a video file, an image clip and
  a freeze frame. Text, shape, graphic, adjustment and nest clips have no such section.
- P7 [inferred] It is closed by default, and its header reads "off" or the Tolerance as a
  percentage. Ticking "Key out a color" gives P2's key; unticking it, or Reset, takes the key off
  the clip and forgets its settings.
- P8 [inferred] Key Color, Tolerance, Softness and Spill are greyed until the key is on. Pick from
  Canvas is not.
- P9 [inferred] The three amounts are fields from 0 to 100 %, with quick picks 0, 10, 20, 40, 60
  for Tolerance, 0, 5, 10, 25, 50 for Softness and 0, 25, 50, 75, 100 for Spill. The Key Color
  swatch takes any colour, and the colour panel's opacity has no effect on it.
- P10 [inferred] With several clips selected, an edit in the section keys all of them.

*Pick from Canvas*
- P11 [agent, spec §4.3b] The key colour can be picked with one click on the picture in the
  preview.
- P12 [inferred] Pick from Canvas works with the key off, and a pick turns it on. A later pick
  changes only the colour and keeps the Tolerance, Softness and Spill already set.
- P13 [inferred] While a pick is ready the preview reads "Click to pick the key color · Esc to
  cancel". Pressing the button again, Esc or a change of selection cancels it.
- P14 [owner asked 2026-12-28, #753] A pick reads the keyed clip's own pixels.
- P15 [agent, #753] The picture a pick reads leaves out the clip's key, opacity, grade, filters,
  hidden regions, a spotlight's dim (not its zoom), blend mode, motion blur, a fade preset, Hide
  While Silent and the 3D look (not the 3D camera), on the clip and at its actions' ends alike,
  and every adjustment clip. So a second pick reads the colour the first did, though it is now a
  hole. A Remove Background cut-out stays as it is set.
- P16 [agent, #753] With several keyed clips selected, one that is not drawn at the playhead stays
  hidden for the pick while another is drawn.
- P17 [inferred] A click outside the canvas beeps and the pick stays ready. A click where no clip
  draws stores the canvas background's colour and turns the key on; with the background's opacity
  at 0 % it beeps and changes nothing. A selection that changes while the frame is being read
  beeps and changes nothing. (The background's colour is taken until P31 is built.)
- P31 [owner 2026-12-31, #899] A click where no clip draws changes nothing. (Accepted as
  recommended. Not yet built.)
- P18 [agent, spec §4.2] Only one canvas mode is up at a time: starting a pick ends Place on
  Canvas, Zoom to Region, the Qualifier's pick and Aim 3D Camera, and starting one of those ends
  the pick.

*Which clips take a key*
- P19 [owner 2026-11-06, #524] A chroma key on a text or shape clip is refused, and Paste
  Attributes leaves such a clip's own key alone.
- P20 [owner 2026-11-07, #536] An adjustment clip takes no chroma key: it is refused, and Paste
  Attributes leaves the clip's own, as on a text clip.
- P21 [agent, #524] The refusal is an error naming the clip and its kind, such as "clip 5 is a
  text clip and cannot take a chroma key". Only a patch that names a key other than `null` is
  refused, so taking a key off always works, and a key such a clip already holds, from a file or a
  full paste, is kept by every other edit.
- P22 [agent, #536] A key stored in a file on an adjustment clip is kept and does nothing.
- P23 [agent, #524] Between two clips that can be keyed, Paste Attributes carries the key with the
  rest of the picture settings.

*In an action*
- P24 [inferred] With an action selected, Key Color, Tolerance, Softness and Spill write the value
  at the action's end, and so does a pick.
- P25 [agent, spec §5.4] Inside an action Tolerance, Softness and Spill ramp as numbers from the
  values before it to its end's.
- P26 [agent, spec §5.4] A key that an action turns on or off does not fade in or out: the picture
  holds as it was and switches at the action's end.

*An agent*
- P27 [agent, spec §6e] An agent sets the key with `set_video`'s `chroma`: `null`, which takes the
  key off, or an object of `key` (three numbers, no alpha), `tolerance`, `softness` and `spill`.
  The patch merges key by key.
- P28 [inferred] Each of the object's numbers runs from 0 to 1, and a key left out of a new object
  takes P2's value.
- P29 [agent, spec §5.4] A number out of range in `set_video` is an error naming it, never pulled
  into range.
- P30 [inferred] No agent tool picks from the canvas: an agent passes the colour as numbers,
  through `set_video`, or `set_action_end` for an action's end (X3 holds through those two tools).

## Accepted limits
- L1 [agent, #753] A pick still sees a transition's mix, a zoom or pop preset's fade and whatever
  covers the clip, so a pick is made where the clip plays on its own and is not covered.

## Open
- Intent: no record says who the key is for or how good it must be. Best reading: a creator with
  an evenly lit green screen who wants a clean cut-out in one click, with Remove Background as
  the answer when there is no screen. Is that right, and is a harder key (hair, an uneven or
  creased screen, compressed phone video) something Frame Job should handle?
- No record holds a check of the key on real green-screen footage. `docs/manual-checks.md` has
  the rows since 2026-12-31 (PB-21 to PB-23), with no run recorded. The defaults in P2 and the
  quick picks in P9 are first numbers nobody was asked about.
- For #899's fix, not decided: whether "no clip draws" means no clip at all or not the clip
  being keyed, and whether the pick stays ready after such a click, as it does outside the
  canvas.
- Spec §7.5b's list of a layer's steps names brightness, contrast, saturation and hue before the
  chroma key; `effects/chroma-key` and the compositor's own order have the key first, as P5 says.
  The spec's list is out of order.
- `effects/chroma-key` lists what a pick leaves out without motion blur, a fade preset and Hide
  While Silent, which #753 names (P15).
- An agent can set a key colour but cannot read the bare colour a pick reads: `render_frame`
  shows the clip graded and keyed (P30). Is that a gap an agent should have a way round, or is
  passing numbers enough?
- A blue screen is named in MAP.md's line for this entry and nowhere else: the page and the
  default speak of green only. Nothing is different for blue beyond picking it; is a quick way to
  choose blue wanted?
