# Backgrounds

Covers: Backgrounds
Decision records: `designs/spec/06b-edit-operations-clips.md` (the `add_background` and
`add_blurred_background` rows), `09-keys-and-menus.md` (the Clip menu), `05.3-placement.md` (the
nest refusal); `designs/spec/11-decisions/deepening.md` (D4-4), `deepening-6.md` (#825),
`deepening-7.md` (#827 (e), #735), `creator-jobs-3b.md` (CO-20), `creator-jobs-5.md` (CO-52),
`creator-jobs-8.md` (CU-113), `creator-jobs-8b.md` (CO-92), `creator-jobs-9.md` (VR-25),
`audio-3.md` (AU-96), `hdr-3.md` (#487), `written-filters.md` (WF-7, the smooth Blur);
`designs/adr/roadmap-02-ten-phases.md` (phase 6),
`core-file-history.md`, `roadmap-05-transitions-motion.md`; issues #705 and #872 (the owner's
answers of 2026-12-30) and #704 (the owner, 2026-12-31)

## Intent
A screen recording that does not fill the frame, a phone clip on a landscape canvas or a title
standing on nothing leaves the canvas showing; a background fills that space with a colour, a
picture or a blurred copy of the clip itself, in one command (`canvas/backgrounds`). Its one job
is to leave no canvas showing (spec §6b). It came from road map 2's question, "what does a cutter
reach for and not find?" (`roadmap-02-ten-phases`). Frame Job is for someone who publishes video,
is not an editor, and wants the tool to do the editing work (MAP.md, the owner, 2026-12-29). Who
asked for backgrounds and how they must feel are not recorded; see Open.

## Promises

*All three commands*
- P1 [agent, spec §6b] Each command puts exactly one clip on a new track behind every other track,
  as one undo step, "Add Background" or "Add Blurred Background". Undo takes the clip and the
  track away together.
- P2 [inferred] The new track takes the next numbered name, such as "Track 4", and the menu
  commands select the new clip, not the clip it was made from.
- P3 [agent, spec §9] None of the three has a key. Add Background ▸ is a submenu of two commands,
  Solid Color and Image…, and neither needs a selection.
- P4 [inferred] With a nest open, or a tool's `scope`, the background goes on the nest's own
  tracks, behind everything inside the nest and nothing outside it (X14).
- P5 [inferred] A background that would take the project past its track limit (`projects.md` P9)
  is refused and nothing is added.
- P6 [agent, spec §6b] The tools answer both `new_tracks` and `new_clips`, and the track holds
  the lower id.

*A colour or a picture*
- P7 [agent, spec §6b] Solid Color, and `add_background` with no arguments, add a canvas-sized
  white rectangle with no stroke, named "Background", starting at 0 and as long as the timeline.
  It is white because the canvas is black by default.
- P8 [agent, spec §9] Solid Color asks nothing. The colour is changed afterwards in the Shape
  sub-tab's Fill, and a full-canvas gradient is the same clip with a gradient on it.
- P9 [agent, spec §6b] A picture background is scaled to fill the canvas, covering it with any
  overflow cut off at the edges, whatever Fit new clips to canvas says. It is named "Background"
  and is as long as the timeline.
- P10 [inferred] Image… offers image files only, of any type macOS reads (`media-import.md` P19).
  The picture joins the Media tab in the same undo step, and one already there is reused.
- P11 [inferred] A picture that cannot be read is reported in an alert and nothing is added;
  "Could Not Add the Picture" says it could not join the project's media list.
- P12 [inferred] A colour or picture background is as long as the timeline was when it was added
  and does not grow with it. On an empty timeline it is one frame long.
- P13 [agent, spec §6b] An agent can do what the menu cannot: give `add_background` a `color`, a
  `duration`, or the `media` of a movie already in the project. A movie background keeps its
  sound.
- P14 [measured, D4-4] A movie background stops where its file ends, whatever `duration` says;
  before, a 6,000,000-tick movie on a 12,000,000-tick timeline played at half speed.
- P15 [agent, spec §6b] `add_background` is refused, and nothing is added, for `media` and `color`
  together, an unknown media, a file with no picture (a sound file, a LUT), a colour outside 0–1,
  a `duration` under one frame, or a movie shorter than one frame.

*A blurred copy*
- P16 [agent, spec §6b] Add Blurred Background copies the clip to the same start and length, with
  the same speed and the same part of the source, so both play the same frames. The copy is
  scaled to fill the canvas, centred, uncropped, blended Normal, blurred at full strength and
  named "Blurred Background".
- P17 [inferred] The blur is one Blur filter at 100 %, which replaces any filters the original
  had.
- P18 [agent, spec §6b] The copy is muted and its picture is on, even when the original's is off.
  It does not duck: a copy that ducked would lower the whole mix, the original included.
- P19 [agent, spec §6b] The copy leaves behind the original's transition, actions, label, motion
  presets, Motion Blur (CU-113), Remove Background (CO-20) and Behind Subject (CO-52), and its 3D
  camera (`film-in-3d.md` P26). A linked clip's copy is not linked (AU-96).
- P20 [inferred] A speed ramp is an action, so a copy of a ramped clip plays at the clip's steady
  speed and does not stay in step with it (until P30 is built).
- P21 [inferred] Every other picture setting carries over: opacity, rotation, corner radius, the
  colour controls, the drop shadow, the reflection, and Hide While Silent (CO-92).
- P22 [owner asked 2026-12-22, #825] A blurred backdrop hides what the clip in front hides.
- P23 [agent, #825] An Obscure region nothing animates keeps its place, shape, size and feather
  on the copy, which has no crop (#827 (e)). A region that an action moves, sizes, fades in or
  re-crops becomes one rectangle over everywhere it goes, at its greatest amount, and Pixelate
  when any region of the clip ever is.
- P24 [inferred] After it is made the copy is a separate clip: moving or trimming the original
  does not move or trim it.
- P25 [inferred] The menu item is live with exactly one clip selected, when it is a video, image,
  freeze frame, shape or graphic clip. It is greyed for a text clip, an adjustment clip, a clip of
  an audio-only file and a nest clip, and with no clip or several selected.
- P26 [agent, spec §6b] `add_blurred_background` is refused for an unknown clip, a nest clip
  ("clip N shows a nest, whose own filters the flattening drops, so a blurred copy of it would
  come out sharp"), a source with no pixel size, or a clip with no video properties.
- P27 [owner 2026-12-30, #705] After Add Blurred Background the inspector opens Filters on the
  new copy, so the blur is in reach; accepted as recommended. (Not yet built.)
- P29 [owner 2026-12-30, #705] When an agent adds the blurred background the inspector does not
  move, so an agent's edit never changes what the person is looking at (accepted as
  recommended). (It bounds P27, which is not yet built.)
- P30 [owner 2026-12-30, #872] The blurred copy keeps the clip's speed ramp (accepted as
  recommended). (Not yet built.)
- P31 [owner 2026-12-31, #704] Once the Blur filter is smooth, a new blurred background is about as
  soft as today's, like every Blur at 100 %: large shapes can still be made out, without the ghost
  copies. The owner sees it on real footage before it is final. (Built; the owner approved the 50 % and
  100 % pictures on 2026-12-31.)
- P28 [agent, VR-25] The blurred copy that `reframe_clip`, Follow Subject and Make Vertical
  Version put behind a clip is this same copy, so a change here changes theirs
  (`follow-subject.md` P30 to P32, `make-vertical-version.md` P14 and P15). Make Vertical Version
  finds a copy by its exact name, "Blurred Background" (VR-33).

## Accepted limits
- L1 [agent, #825] Growing a moving region over everywhere it goes leaves a larger hidden patch
  in the backdrop than the clip in front has at any one frame.
- L2 [inferred] A rotated clip gives a rotated backdrop, and the fill is worked out as if the
  picture were square to the canvas, so a large rotation can leave the corners showing.
- L3 [inferred] Fill stops at a scale of 1000 % (`picture-layout.md` P4), so a picture less than a
  tenth of the canvas's width or height cannot reach the edges.

## Not wanted
- N1 [agent, spec §6b] A black default colour: the canvas is already black, so the command would
  appear to do nothing.
- N2 [agent, spec §6b] A picture background at Fit, as a new clip is placed: it can leave the
  canvas showing down one side, the one thing a background is for.
- N3 [agent, spec §9] One dialog for both Add Background commands: they are different commands,
  the colour needing no dialog at all and the picture a file chooser.
- N4 [agent, core-file-history] A blurred background put together in the app from other commands
  (a paste, or a new clip of the media): it loses the part of the source the clip plays, so the
  backdrop drifts out of step.
- N5 [agent, spec §5.3] A blurred copy of a nest clip: it would come out sharp, so it is refused
  and never made silently wrong.
- N6 [agent, #825] Carrying the action that moves an Obscure region into the copy: a backdrop
  does not animate, and a grown region hides at every frame whatever the curves do.
- N7 [agent, spec §6b] A blurred copy that keeps a motion preset: two pictures of one recording
  would disagree about where they are, and a slide would leave the canvas showing.

## Open
- Intent: no record says who asked for backgrounds, who they are for or how they must feel. Best
  reading: someone with a screen recording or a phone clip that does not fill the frame, who
  wants the empty canvas gone in one command and the result right without tuning. Is that right?
- The blur's strength was answered on 2026-12-31 (the P31 line), and the honeycomb of ghost copies
  that the 100 % blur drew at fill scale (#704) is gone (`filters.md` P29). Still to come: `docs/manual-checks.md` SE-4, "is the blurred background's default look (blur 1.0) right?",
  asked of the smooth blur on real footage.
- Page against the tree: `canvas/backgrounds` and `reference/clip-menu` send the reader to "the
  Fill row of the Shape sub-tab"; the tree has a Fill section, shut by default, whose Color row
  holds the colour (#706). Spec §9 says "Fill row" too.
- Page against the tree: `canvas/backgrounds` says the copy is selected "so you can adjust its
  blur or its scale straight away", but Filters is shut and far down the Picture sub-tab until
  the #705 line above is built.
- `roadmap-02-ten-phases` says the copy "drops five things"; spec §6b now lists more (motion, the
  cutout, Behind Subject, Motion Blur, the 3D camera). The ADR predates them.
- What carries over (P17, P21) rests on the page and the code alone: spec §6b lists what is
  dropped, not what is kept, and does not say the blur replaces the original's filters.
- Nobody was asked about: a background not growing with the timeline (P12); the menu taking no
  colour up front and no movie, which only an agent can give (P13, allowed by X3); the new track
  being "Track N" here and "Backgrounds" under Follow Subject and Make Vertical Version.
