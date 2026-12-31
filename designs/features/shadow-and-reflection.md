# Shadow and reflection

Covers: Shadow and reflection
Decision records: no series of its own. Spec §4.3a, §4.3b, §5.2, §5.3, §5.4, §6e, §7.5b;
`designs/spec/11-decisions/mattes.md` (MT-3, MT-4, held by `matte-tracks.md`), `word-captions.md`
(W-16), `chrome-inspector-keys.md` (CI-14), `creator-jobs-3.md` (CO-8), `creator-jobs-5.md` (CO-50,
CO-51), `creator-jobs-8.md` (CU-111), `creator-jobs-9b.md` (CU-117), `precision.md` (PR-1),
`deepening-6.md` (#725); `designs/adr/roadmap-01-m1-m3.md`, `roadmap-02-ten-phases.md`,
`roadmap-05-transitions-motion.md`, `mattes.md`

## Intent
A person, or an agent driving Frame Job, lifts a picture, a title or a shape off what is behind it
with a drop shadow, or stands it on a glossy shelf with a mirrored copy hanging under it
(`effects/shadow`, `effects/reflection`). Both are settings on the clip itself (spec §5.2) and
arrived as polish in the first milestones (spec §10, M3). MAP.md says Frame Job is for someone who
publishes video and is not an editor; no source says what that person wants from these two or how
they must feel. See Open.

## Promises

*Both*
- P1 [agent, spec §4.3b] Every clip that draws has a Shadow section and a Reflection section on the
  Clip tab's Picture sub-tab: video, pictures, text, shapes and graphics. Both are off until set.
- P2 [agent, roadmap-01-m1-m3] With the shadow off and the reflection off, a frame is byte-identical
  to the frame of a project that never had either.
- P3 [agent, spec §5.2] An agent sets both with `set_video`. A patch changes only the keys it names,
  so `{shadow: {blur: 40}}` keeps the colour, angle and distance, and `null` takes the shadow or the
  reflection off.
- P4 [inferred] On a clip with no shadow or reflection yet, the keys a patch leaves out take the
  defaults (P8, P17).
- P5 [agent, spec §6e] A value of the wrong kind is an error naming the key: `bad value at "shadow"
  in a video patch: expected an object, not 5`.
- P6 [agent, W-16] A clip's opacity, a fade included, fades its shadow and its reflection with it.
- P7 [inferred] With several clips selected the rows show the first clip's values, and an edit gives
  every selected clip the whole set. `editor-window.md` P23 holds what Reset does there.

*Shadow*
- P8 [agent, spec §5.2] Turning the shadow on gives a soft one, down and to the right: black at 50 %
  opacity, a 12 px blur, 315° and 8 px away.
- P9 [agent, roadmap-01-m1-m3] Angle is degrees from the right, turning anticlockwise: 90° is up and
  315° is down and to the right. Blur and Distance are in the clip's own pixels, so both grow when
  the clip is scaled up.
- P10 [inferred] The direction belongs to the canvas: rotating a clip does not turn its shadow, so
  every shadow at one angle falls the same way.
- P11 [inferred] In the inspector Opacity runs 0 to 100 %, Blur 0 to 200 px, Angle 0 to 360° and
  Distance 0 to 200 px. The rows are greyed until Drop shadow is ticked, the closed section reads
  "off" or the blur in pixels, and Reset takes the shadow off.
- P12 [inferred] An agent's `opacity` is 0 to 1, `blur` and `distance` any number of 0 or more, and
  `angle` any number.
- P13 [inferred] A shadow colour that is partly see-through multiplies with Opacity, so the shadow
  is fainter than Opacity alone says.
- P14 [agent, spec §7.5b] The shadow is cast by the clip's own shape, which a blend mode never
  changes, and it is laid plainly over what is behind whatever the clip's blend mode is
  (`blend-modes.md` P11).
- P15 [inferred] That shape is what the clip draws: the cropped, rounded picture, what a chroma key
  leaves, a text clip's letters, a shape's outline and fill.

*Reflection*
- P16 [agent, spec §5.3] The reflection hangs below the clip, mirrored about the bottom edge of its
  cropped picture. It rotates with the clip, and the clip always draws over its own reflection.
- P17 [agent, spec §5.2] Turning it on gives 35 % opacity, half the clip's cropped height, no gap
  and a full fade. Height is a share of the cropped height, so the reflection keeps its proportions
  when the clip is scaled; Gap is in the clip's own pixels.
- P18 [agent, spec §5.2] Falloff is how far the reflection fades across its height: 0 does not fade
  and 1 reaches transparent exactly at the bottom.
- P19 [inferred] In the inspector Opacity, Height and Falloff run 0 to 100 % and Gap 0 to 200 px. An
  agent sends `opacity`, `height` and `falloff` as 0 to 1, and its `gap` is not held to 200.
- P20 [inferred] The fade is a straight line: at 50 % Falloff the reflection ends at half its
  Opacity. At 0 % Opacity or 0 % Height nothing is drawn.
- P21 [inferred] Unticking "Mirror the layer below itself", or Reset, forgets the four values, so
  ticking it again starts from the defaults. The closed section reads "off" or the Opacity.
- P22 [inferred] The reflection mirrors the clip, not the frame: it carries the clip's crop, rounded
  corners, grade, filters and spotlight, never shows a clip on a track in front, and casts no
  shadow of its own.
- P23 [agent, spec §7.5b] The reflection meets what is behind it with the clip's own blend mode
  (`blend-modes.md` P11).
- P24 [inferred] A clip that fills the frame has its reflection below the canvas's bottom edge.
  Nothing moves or scales the clip to make room.

*In an action*
- P25 [inferred] The shadow's Color, Opacity, Blur, Angle and Distance and the reflection's four
  numbers ramp in an action. The two tick boxes switch at the action's end, so one turned on inside
  an action appears whole there (`actions.md` P7; the colour's blend is `actions.md` P9).
- P26 [agent, CI-14] Unticking either box with an action selected turns it off when the action
  ends. An agent says so with `set_action_end`'s `off`; a `null` in its patch only stops animating.

*With other features*
- P31 [agent, CO-50] A clip put behind a subject has its shadow and reflection cut with it
  (`text-behind-subject.md` P22). The copy of the subject drawn in front has neither (CO-51).
- P32 [agent, CU-111] A clip with a drop shadow draws sharp whatever its Motion Blur says, and the
  Motion Blur value is kept. A reflection does not stop the blur.
- P33 [agent, CO-8] Held by neighbours: both follow a removed background's outline
  (`remove-background.md` P25), keep no outline of what an Obscure region hides
  (`spotlight-and-obscure.md` P20, #725), and draw on a 3D card as they do flat (`film-in-3d.md`
  P9). What a matte does to both, on a clip it cuts and on a matte track's own clips, is
  `matte-tracks.md` P15, P16, P20 and P22 (MT-3, MT-4; the first three the owner's).
- P34 [inferred] Also held by neighbours: a shadow's colour is lifted in an HLG project
  (`hdr-projects.md` P7), and a blurred backdrop's copy carries both (`backgrounds.md` P21).
- P35 [inferred] An adjustment clip has no Picture sub-tab. A shadow or reflection that reaches one
  through Paste Attributes is kept and does nothing.

## Accepted limits
- L1 [agent, spec §5.3] On a nest clip both sections show and neither draws: set them on the clips
  inside. `nests.md` L2 holds it, and its P47 (#877) the owner's decision to refuse them there.
- L2 [agent, roadmap-05-transitions-motion] With a motion preset, a shadow or reflection can be on
  the canvas at a slide's first frame while the clip itself is still off it.
- L3 [agent, CU-117] With motion blur, a clip and its own reflection add where they meet at a gap
  of 0: the seam row, never more than about one pixel.
- L4 [agent, PR-1] A project with a shadow holds about another 67 MB of frame memory at 4K. The
  figure was reasoned from buffer sizes, not measured.
- L5 [agent, roadmap-02-ten-phases] Preview Quality does not make a shadow cheaper to draw
  (`playback-and-preview.md` L4).

## Open
- Intent: no record says who these two are for or how they must feel. Best reading: someone who is
  not an editor ticks one box and gets a tasteful result without touching a number, on a
  picture-in-picture, a title or a screenshot. Is that right, and are the defaults (P8, P17) the
  look the owner wants?
- Nobody decided the defaults, ranges and quick picks: the entry has no decision series, and every
  number here rests on spec §5.2 or a page. The 200 px ceiling on Blur, Distance and Gap is the
  inspector's alone; an agent may pass it (P12, P19).
- `effects/reflection` lists what a reflection carries and leaves out obscured regions (#713);
  `spotlight-and-obscure.md` P20 has the behaviour.
- `effects/shadow` does not say that unticking Drop shadow forgets its settings, what several
  selected clips do, or that an agent's `blur` and `distance` may pass 200; `effects/reflection`
  says each of its own section. The inspector code treats the two sections alike.
- A drop shadow silently takes a clip's motion blur away (the P32 line, CU-111). Auto Zoom turns
  motion blur on by default (`auto-zoom.md` P27), so a zoomed recording with a shadow draws sharp.
  The page says so; nobody asked the owner. Is it accepted, or should the Motion Blur row say why?
- The seam limit of CU-117 (the L3 line) and the slide limit of road map 5 (the L2 line) are on no
  page, and no record says a person has looked at either.
- Spec §4.3d lists Shadow among the Text and Shape sections; spec §4.3a and the pages put it on the
  Picture sub-tab (`shape-clips.md` has the same note).
- Whether the reflection should follow anything but the bottom edge (a side, a floor at an angle),
  and whether a shadow needs a spread or an inner form, is in no record: neither asked for nor
  turned down.
