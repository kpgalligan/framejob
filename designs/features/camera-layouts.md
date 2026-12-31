# Camera layouts

Covers: Camera layouts
Decision records: `designs/spec/11-decisions/creator-jobs-8.md` (CO-60..CO-67),
`creator-jobs-8b.md` (CO-70..CO-73, and CO9's opening paragraph for the owner's answer CO-95
indexes); `chrome-inspector-keys-2.md` (CI-17, #529, #530; CI-19 is Actions'); `deepening-5.md`
(#524, #535, #536); `deepening-7.md` (#827); `deepening-8.md` (#772, for what it leaves to #844);
`stage-3d.md` (ST-9, the `smooth` curve); issues #844, #708, #853 and #861 (the owner's answers
of 2026-12-30). No ADR: the road map
`designs/creator-jobs.md` is open and holds CO6's and CO7's records and the owner's answers of
2026-11-01; its brief is `designs/creator-survey.md` (bet 6). The recorder's Layout pop-up and
`record_screen`'s `camera_layout` (CO-80..CO-84, `creator-jobs-10b.md`) are Camera recording's; a
layout made again for a new canvas (VR-53..VR-56, `creator-jobs-12.md`) is Make Vertical Version's.

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) has a screen
recording with a camera in front of it, and wants the picture to go from a small corner picture to
a full-frame talking head and back as it plays (`framing/camera-layouts`), without placing either
clip by hand: Frame Job solves each layout from the canvas (CO-60), and one command at the playhead
makes the switch. It is one of the survey's six bets the road map builds (CJ-2), for screencasters,
talking heads and streamers; the survey calls it "mostly catch-up" and says Frame Job pulls ahead
only in combination: a layout is ordinary actions any agent can write, inside a full editor
(`designs/creator-survey.md`, bet 6). The owner's two answers shape it: a switch takes half
a second, eased, and a nest is offered, never made behind the person's back (CO6, 2026-11-01).
JOB-64's bar is that each switch "reads as a deliberate cut in the edit rather than a jump or a
slow drift". The owner confirmed it as a headline feature (2026-12-30, #853). What makes it a
reason to pick Frame Job is not recorded; see Open.

## Promises

*The layouts*
- P1 [agent, CO-66] Clip ▸ Camera Layout ▸ holds Corner ▸, Rounded Corner ▸ and Circle ▸, each
  with Bottom Right, Bottom Left, Top Right and Top Left, then Side by Side, Stacked, Camera Full
  and Screen Only. The items have no keyboard shortcut, and no choice is remembered.
- P2 [agent, CO-60] Every size is a fixed share of the canvas. Corner fits the whole camera,
  uncropped, in a box a quarter of the canvas wide and a third tall, 5 % in from the edges. Rounded
  Corner rounds it by 8 % of the box's shorter side. Circle crops the largest square of the camera
  to a circle as wide as the box's shorter side.
- P3 [agent, CO-60] Side by Side fits the screen in the left two-thirds and crops the camera to
  fill the right third. Stacked puts the screen across the top, in up to two-thirds of the height,
  and crops the camera to fill the rest. Both leave a margin of 4 % of the canvas's shorter side
  around and between, and round both pictures by 2 % of that side, on a canvas of any shape.
- P4 [agent, CO-60] Camera Full fills the canvas with the camera, uncropped and square-cornered,
  so a picture of another shape runs off two edges. Screen Only keeps the camera where it is at
  opacity 0. In Corner, Camera Full and Screen Only the screen goes to its full placement, where
  Add Clip would put it: centred, uncropped, opaque and never scaled up.
- P5 [agent, CO-60] A layout writes position, scale, crop, corner radius and opacity on each clip
  it places, all of them always, replacing what was set by hand, and writes nothing else: rotation,
  sound and every other setting stay, so a camera hidden by Screen Only is still heard.
- P6 [owner asked 2026-12-22, #827] An Obscure region and a spotlight stay on the part of the
  picture they covered, however a layout crops the camera, and when the layout is later removed,
  retimed or edited.

*Which clips*
- P7 [agent, CO-66] The menu takes its clips from the selection. Two clips with a picture on
  different tracks: the front one is the camera, the other the screen. One: it is the camera. None:
  the camera is the clip at the playhead on the front-most track named "Camera". The items are
  dimmed unless that gives a camera under the playhead, and while a sheet is up.
- P8 [agent, CO-64] A screen nobody named is the front-most clip playing at that moment on a track
  behind the camera's, passing over hidden tracks, matte tracks, adjustment clips and clips with
  their picture off. With none, Side by Side and Stacked refuse, "no clip draws behind clip N at
  <timecode> to be the screen", and the other layouts place the camera alone.
- P9 [agent, CO-64] Any clip with a picture can be the camera or the screen, not only a
  recording's. A camera with none refuses, "clip N has no picture to lay out"; one not under the
  switch's time, "clip N does not play at <timecode>"; a named screen not behind the camera, "the
  screen (clip S) must be on a track behind the camera's (clip C)".
- P10 [owner 2026-12-30, #844] Camera Layout refuses a clip whose picture is switched off, such as
  the sound half Detach Audio makes or a camera Switch by Speaker turned off, as #772 has the
  marks and menu commands do (X1): the menu items are dimmed, as #772 dims its commands, and
  `switch_layout` refuses in a sentence (accepted as recommended). (Not yet built.)
- P11 [agent, #524] A shape or graphic clip is refused, before anything is written, where the
  layout would crop it or round its corners, as the camera, the screen or a later clip the layout
  reaches: "clip N is a graphic clip and cannot take a camera layout's crop or corner radius". On
  a matte track a crop is allowed and rounded corners still are not.
- P12 [agent, CO-62] A nest clip as the camera, or a camera that would go into a nest, refuses
  Rounded Corner and Circle: "clip N is a nest clip, which cannot draw a rounded corner or a
  circle."

*The switch*
- P13 [owner 2026-11-01, CO-61] A switch made from the menu eases in and out over 0.5 s.
- P36 [agent, CO-66] A switch made from the menu starts at the playhead.
- P14 [agent, CO-61] A switch is a layout action on each clip it places, shown on the clip's action
  lane and retimed like any action, and the whole switch is one undo step, "Camera Layout".
- P15 [agent, CO-61] At a clip's first frame a switch cuts: the layout becomes the clip's own
  placement, and a one-frame action marks the cut. Each clip is judged on its own, so a camera
  that starts at the playhead cuts while the screen behind it eases.
- P16 [agent, CO-61] A switch is shortened to finish by its clip's end or the clip's next layout
  action, and is never shorter than one frame. A layout still easing ends where the new one
  begins, and a layout action starting at the same moment is replaced. An action of another kind
  running there refuses the switch in the action overlap's own sentence.
- P17 [agent, CO-61] A layout holds until the next switch. Every later clip with a picture on the
  camera's track, and on the screen's, that starts before the next layout action on that track, or
  the track's end, takes the layout as its own placement, with no easing, and keeps its own
  actions. Each track's reach is worked out separately.
- P18 [inferred] Removing a layout action afterwards does not put a later clip in its reach back
  where it was; Undo does.

*A layout meets a zoom*
- P19 [agent, CO-62] A switch never fights a zoom. It is refused when a clip it would place holds a
  zoom, or another action that moves it (position, scale, crop, corner radius or opacity, not a
  layout action), that ends after the switch starts: "The screen clip N at <timecode> zooms
  (action A); nest the screen's clips so the layout moves the nest and the zoom stays inside it."
- P20 [agent, CO-62] In Corner, Camera Full and Screen Only a screen already at its full placement
  is not checked: the switch changes nothing it draws, so its zooms keep playing and the switch
  goes ahead. Side by Side and Stacked always move the screen.
- P21 [agent, CO-72] When a nest would let a refused switch go ahead, the menu and the section put
  up "Lay out the clips in a nest?" with the refusal's sentence, Nest and Switch, and Cancel
  (Esc). Nest and Switch nests only the side that was refused and makes the switch as one undo
  step, "Camera Layout". An agent is never shown it: it sends `nest: true` in the same call.
- P22 [agent, CO-62] There is no offer, and `nest: true` is refused, when one of those clips is
  already laid out, sitting anywhere but its full placement, as a camera a recording landed in the
  corner does: "clip N is already laid out; a nest would lay it out twice." There is no offer
  either when the camera holds the moving action and the choice is Rounded Corner or Circle (P12).

*The Layout section*
- P23 [agent, CO-71] The Picture sub-tab has a Layout section for one selected video clip with a
  picture, shut until opened: Layout (Corner by default), Shape (Square), Corner (Bottom Right),
  Duration (0.5 s; 0.01 to 10 s, that floor until P41 is built; quick picks 0.25, 0.5, 1 and 2)
  and Switch at Playhead. Shape and Corner are greyed for any layout but Corner.
- P24 [agent, CO-71] Switch at Playhead does what the menu does, with this clip as the camera and
  the section's Duration. Pressed with the playhead off the clip it changes nothing and the foot
  of the inspector says the clip does not play there.
- P25 [agent, CO-71] The section's choices belong to the window: they are not saved, are not undo
  steps and have no Reset. Its header sums up what it would switch to ("Circle, Bottom Right",
  "Side by Side"), not what the clip holds (on a clip never laid out, until P40 is built).
- P40 [owner 2026-12-30, #708] On a clip that has never had a camera layout, the shut Layout
  section's header shows nothing (accepted as recommended). (Not yet built.)
- P26 [inferred] A Duration typed outside the range goes to the nearest end of it. A length that
  rounds to under one frame, 0.01 s on a 30 fps project, shows an error and makes no switch
  (until P41 is built).
- P41 [owner 2026-12-30, #861] The Duration field stops at its limit: it does not accept a length
  that always fails, as 0.01 s does on a 30 fps project (X1; accepted as recommended). (Not yet
  built.)

*The crop on the person*
- P27 [agent, CO-70] Circle, Side by Side and Stacked centre the camera's crop on the person when
  the camera's person masks already exist for every frame the clip plays, from the menu, the
  section and the tool alike. With no masks, or masks for part of the clip, the crop centres on
  the picture. A layout never starts that analysis, and nothing is sent anywhere.
- P28 [agent, CO-70] If the project changes while the masks are read, the menu and the section
  beep and make no switch, and the tool refuses: "the project changed while switch_layout read the
  camera's person masks, so nothing was laid out. Call switch_layout again."
- P29 [agent, CO-70] When the camera itself goes into a nest, its crop centres on the nest's
  picture, not the person. A point an agent chose itself is always kept as sent.

*Moving a laid-out camera*
- P30 [agent, CI-17] On a clip whose layout is a first-frame cut, which is what a recording's
  camera has, a move, nudge, resize or crop on the canvas changes the cut and the clip's own
  placement together, in one undo step, so the clip moves on every frame.
- P31 [owner 2026-11-06, #529] With several clips selected the same holds for the front-most
  selected clip: its first-frame cut and its own placement both follow the drag.
- P37 [agent, #529] The same holds for every other clip the gesture writes, as a move or a nudge
  writes every selected clip: moving the front clip's cut alone would leave the others jumping
  after their first frame.
- P32 [owner 2026-11-06, #530] A value typed or set in the inspector that the cut holds, such as
  position, size or opacity, changes the cut and the clip together.
- P38 [agent, #530] A value the cut does not hold, such as rotation, changes the clip alone, which
  reaches every frame too.
- P33 [owner 2026-11-05, CI-19] Past a switch made later in a clip, with that one clip and no
  action selected, a canvas move, resize or crop changes nothing, and Frame Job says why in a
  sentence that names the switch's action (the rule is Actions').
- P39 [agent, CI-19] That refusal beeps, its sentence shows at the foot of the inspector, and it
  says to select the action first.

*With an agent*
- P34 [agent, CO-64] `switch_layout` does what the menu does at any time, not only the playhead.
  An agent can also name the screen, set how long the switch takes and its curve (`linear`,
  `ease_in`, `ease_out`, `ease_in_out` or `smooth`), end the hold with `through`, and choose the
  point a crop centres on (`focus`); a call that fills the crop from the masks answers the point.
- P35 [agent, CO-60] Inside a nest, opened by a person or addressed by an agent, the nest's canvas
  is the canvas a layout is solved on.

## Accepted limits
- L1 [agent, CO-62] A nest clip laid out Side by Side or Stacked has square corners where a video
  clip's are rounded. #536, where the owner had a nest clip refuse a corner radius (2026-11-07),
  keeps it: the layout gives a nest clip none.
- L2 [agent, CI-17] A rotate on a camera with a first-frame cut, dragged or typed, changes the
  clip's own values only; a layout never writes rotation, so it still reaches every frame.

## Not wanted
- N1 [owner 2026-11-01, CO-66] A nest made automatically when a switch meets a zoom: the nest is
  offered, since it changes how every later edit of those clips works and should be seen being
  made.
- N2 [owner 2026-11-01, CO-95] A switch to Screen Only whenever the speaker falls silent: the
  camera fades instead (Hide While Silent), since a silence-driven switch would write actions that
  fight a person's own switches.

## Open
- Intent: the owner has it a headline feature (2026-12-30, #853), and no record says what makes
  camera layouts a reason to pick Frame Job, when the survey itself calls them catch-up. Best
  reading: a screencaster gets the layouts other tools have, as ordinary actions on a real
  timeline that an agent can write and a person can retime. Is that right, and is "deliberate at
  0.5 s" (JOB-64) the whole of how it must feel?
- #844's answers (2026-12-30) leave two points open. Is a picture-off clip refused as the screen
  too, when a person selected it or an agent named it? And is a picture-off clip on the "Camera"
  track refused, or passed over as a screen nobody named already is (the P8 line)?
- #708's answer covers a clip that has never had a camera layout. What the shut header reads on a
  clip that has one is not said; today it is the section's own choice (the P25 line).
- The layouts have fixed sizes and places (`framing/camera-layouts`), with no control for the
  corner picture's size, the margins or the two-thirds split; to differ, a person moves the camera
  by hand. No record says a control was considered. Is one wanted?
- Duration, the curve, `through` and a chosen crop point reach an agent and not the menu; Duration
  alone reaches the section, which an image, a still or a nest clip does not get. Under X3 these
  are gaps in the UI. Are any wanted there?
- The Duration field's new floor is not worded (#861): one frame of the project's rate is the
  reading, and whether `switch_layout`'s `duration`, refused only when it is not positive
  (CO-64), refuses a length under a frame is not said.
- CO6's review left one nit owed and no issue was found for it: Stacked sizes every later camera
  clip's box from the screen under the switch, so a later screen clip of another shape leaves its
  camera overlapping it or short of it. Accept as a limit, or fix?
- `framing/layout-section` puts the section after Transform, 3D Camera, 3D Look and Behind
  Subject; CO-71 says after Transform and Behind Subject, and was not amended when the 3D sections
  arrived. The same page says an image clip gets no section; CO-71 says only "a `.media` clip".
- CI-17 carries no owner attribution, though #529 and #530, the owner's "Both follow the drag",
  extend it. The first-frame cut itself (CO-61) is an agent's line nobody was asked about.
- JOB-64 (each switch reads as deliberate): no record says a person has run it, and S-ST1, the
  real screen recording it names, may not exist yet.
