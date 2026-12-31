# Follow Subject

Covers: Follow Subject
Decision records: `designs/spec/11-decisions/creator-jobs.md` (CJ-1, CJ-2, VR-1, VR-2, VR-4..VR-7),
`creator-jobs-1b.md` (CJ-20), `creator-jobs-7.md` (VR-10..VR-16), `creator-jobs-7b.md`
(VR-20..VR-23), `creator-jobs-9.md` (VR-24..VR-26, VR-28, VR-S2's re-run), `creator-jobs-9b.md`
(VR-27), `creator-jobs-10.md` (VR-29), `creator-jobs-11b.md` (VR-50, VR-51), `creator-jobs-12.md`
(VR-53, VR-60..VR-63), `deepening-7.md` (#735, #746, #832), `deepening-8.md` (#772), `stage-3d.md`
(ST-3, ST-15); no ADR: the road map `designs/creator-jobs.md` is open and holds the phases' records
(VR1, VR2a, VR2b, VR5, VR5b, VR6a) and the owner's answers of 2026-11-01 (Batch 7); issues #844
and #860 (the owner's answers of 2026-12-30)

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) has a recording
whose picture does not fit the canvas, most often a landscape talking head on a vertical canvas, and
wants the person kept in shot without building a pan by hand. They select clips and choose one
command, and each picture is framed on its subject with eased moves on its action lane, which a
nudge on the canvas can correct (road map VR2b, "What a person gets"). The owner took it on as part
of the survey's bet 3 ("Add all: 1-6", CJ-2), whose case was that reframing is table stakes and
Frame Job's is free, runs on the Mac and leaves editable moves, not a render
(`designs/creator-survey.md`, bet 3). An agent frames one clip at a time with `reframe_clip`, with
more choices than the sheet. How the framing must feel is written only by an agent; see Open.

## Promises
- P1 [agent, VR-1] The framing is written as the clip's position and scale and one ordinary action
  per move on its action lane: no mask, nothing rendered. A move can be nudged on the canvas,
  moved, resized or removed like any other action.
- P2 [agent, VR-2] Nothing is sent anywhere and no key is needed: no framing control is ever
  disabled for a missing key.
- P3 [agent, VR-10] What is found, ten times a second of the file's own time: faces, people and
  salient regions (the parts the eye goes to first), each as a box.
- P4 [owner 2026-11-02, VR-4] A person is found as a head-and-shoulders box. On one test clip a
  whole-body box held the face's centre in 238 of 600 samples, a head-and-shoulders box in 600.
- P5 [agent, VR-4] Boxes, not people: each sample stands alone, a box has no name and nobody is
  recognised. Who is who is worked out afresh at each framing, never kept, and stops at a shot
  change; someone gone for more than a second counts as someone new (VR-21).
- P6 [agent, CJ-20] Importing a file finds none of this. Follow Subject, Make Vertical Version and
  `reframe_clip` analyse only the part of a file each clip plays, plus a second either side
  (VR-12), and what was found stays in the project's cache after an undo.
- P7 [owner 2026-11-01, VR-13] View ▸ Show Subjects is in the product (accepted as recommended).
- P48 [agent, VR-13] Show Subjects outlines over the preview what was found for the selected clip
  at the playhead, faces in yellow, people in teal, salient regions in dashed purple.
- P8 [agent, VR-13] Show Subjects draws only what is already found and never starts an analysis;
  with nothing found it writes "Not analyzed — Clip ▸ Follow Subject… analyzes it" at the clip's
  corner. It is per window, off in a new one, never remembered, makes no undo step, never reaches
  an export, and has no agent tool.
- P9 [agent, VR-13] The boxes sit on the picture as the clip is placed, turned and cropped, and
  follow its speed, ramps and reversal. A clip filmed in 3D at the playhead draws none (ST-15).
- P10 [agent, VR-29] Clip ▸ Follow Subject… is offered when a selected clip plays a movie and no
  sheet is open, inside a nest too. A still, picture, nest, text, shape, graphic or adjustment
  clip in the selection is left alone and not listed.
- P11 [agent, VR-29] It frames every selected clip it can, each from the whole picture: the clip's
  own positions and scales, base and actions, are replaced, an action left with nothing is
  removed, and its volume, speed, other actions and crop stay. All of it is one undo step,
  "Follow Subject". It never changes the canvas.
- P12 [agent, VR-29] Follow is Subject (the default), Faces, People, Salient Region or Center.
  Where Empty is Show Whole (the default) or Center, dimmed while Follow is Center. Both are
  remembered at Follow, never on Cancel, and shared with Make Vertical Version; Zoom is not.
- P13 [owner 2026-11-01, VR-29] Zoom opens at 100 %, fill: the smallest picture that still covers
  the canvas.
- P14 [agent, VR-29] Zoom opens at 125 % instead when the first clip's picture is within 1 % of
  the canvas's shape, where fill leaves the frame no room to move. It is a whole percent, 100 to
  400.
- P15 [owner asked 2026-12-22, #746] A Zoom typed outside 100–400 is pulled back to the nearest
  end when the field is left; the field refuses no number.
- P16 [agent, VR-29] The summary says what Follow will do before it does it: the clips framed, a
  Backgrounds track added, further tracks where clips overlap, the actions re-eased at a cut or
  carrying a move, and a line for each clip already framed or refused, in the core's sentence.
  Follow is dimmed when nothing would change.
- P17 [owner asked 2026-12-28, #832] The sheet plans again, and reads an analysis again when the
  clips need another, when the project is edited under it (X10).
- P18 [agent, VR-29] With analysis missing, Follow closes the sheet, the Analyzing sheet shows a
  row per file and kind (Shot changes, Faces, People and salient regions), and the clips are then
  framed by themselves. Stop changes nothing. Center never analyses and frames at once. (The
  owner's #700 delays the Analyzing sheet by about a second; that is media analysis's line.)
- P19 [agent, VR-29] If the project or the open nest changed while it analysed, nothing is framed:
  a beep and "the project changed while Follow Subject was analyzing, so nothing was framed.
  Choose Follow Subject again." A failed analysis is refused naming its kind and file. A file
  that is missing or unreadable dims Follow for every clip, except with Center.
- P20 [agent, VR-7] While it follows, the frame stays inside the picture, so the canvas never
  shows. The named exceptions: where the whole picture shows, a motion preset that moves or turns
  the layer, and an opacity below 1.
- P21 [agent, VR-21] With Subject a face outranks a person and a person a salient region, and a
  person's box stands in while their face cannot be found. The frame keeps its choice: another
  subject takes over only after scoring at least 25 % better for 2 s.
- P22 [owner 2026-11-01, VR-29] On a frame taller than wide a face sits 38 % of the way down,
  leaving room for the rest of the person (accepted as recommended).
- P23 [agent, VR-22] Otherwise a face sits in the middle of the frame, a person with the top of
  their box 12 % down, a salient region in the middle. Near the picture's edge the frame stops at
  the edge.
- P24 [measured, VR-23] The frame moves only when the subject leaves its middle (15 % of its width
  and 12 % of its height either side), at 0.8 frame widths a second: on six canned inputs that
  kept the face in the frame's central 60 % in 98.41 % of samples, at 5.62 moves a minute.
- P25 [agent, VR-23] A move eases in and out and lasts at least 0.4 s. None starts within 0.5 s of
  the last one's end unless the subject has left the frame altogether.
- P26 [agent, VR-24] At a shot change the frame cuts with the picture, on the first frame that
  shows the new shot, placed on where the subject sits over that shot's first second. No move
  runs across a cut.
- P27 [agent, VR-24] A lost subject is held for 1 s, so a blink or a turned head changes nothing.
  Then someone else in the shot is followed, or the frame eases over 0.8 s to Where Empty; it
  comes back once a subject has been in view 0.6 s. A clip with nobody in its first second opens
  on Where Empty, and one with nothing to follow stays there: it is not refused.
- P28 [agent, VR-24] Two faces or two people are framed together when both boxes, each widened
  15 %, fit in the frame. Salient regions are not paired.
- P29 [owner 2026-11-01, VR-29] Two people who do not fit are framed by following one of them.
- P30 [agent, VR-25] Where the framing shows the whole picture, a blurred copy of the clip, the
  one Add Blurred Background makes, lies behind it for the clip's whole length. Follow Subject
  puts it on a new back track named "Backgrounds", kept only when a clip needs it, with a further
  track behind where two selected clips overlap in time (VR-29).
- P31 [agent, VR-27] The blurred copy keeps the clip's speed actions, so it shows the same frames.
- P32 [owner asked 2026-12-28, #735] The blurred copy is never filmed in 3D, `reframe_clip`'s
  backdrop included.
- P33 [agent, VR-26] A selected movie clip that cannot be followed is listed under the summary
  with its reason, and the others are still framed: a clip on a matte track or cut by a matte, a
  turned clip (a rotation, an action turning it, a spin), a crop or scale that leaves no picture,
  and one with nothing analysed under it ("clip N has no subjects to follow; analyze it first").
- P34 [agent, VR-51] A screen recording with its cursor file is never followed by faces and never
  analysed for them. The sheet lists it, "… so it follows the cursor, not faces; frame it with
  cursor, center, fit or keep", and of those offers only Center.
- P35 [owner 2026-12-30, #844] Follow Subject refuses a clip whose picture is switched off, such
  as the sound half Detach Audio makes or a camera Switch by Speaker turned off, as #772 has the
  marks and menu commands do (X1): the menu item is dimmed, as #772 dims its commands, and the
  agent's tool refuses in a sentence (accepted as recommended). (Not yet built.)
- P50 [owner 2026-12-30, #844] Follow Subject's sheet lists a picture-off clip with the sentence
  saying why it is skipped, so nothing is left out silently (accepted as recommended). (Not yet
  built.)
- P36 [inferred] When an analysis ran first there is no sheet left to list a clip that cannot be
  framed: the clips that can be are framed and the rest stay as they were with no message (until
  P49 is built). If none can be, Frame Job beeps and shows the lines at the foot of the inspector.
- P49 [owner 2026-12-30, #860] After an analysis has run, a clip Follow Subject cannot frame is
  not left without a message (X1; accepted as recommended). (Not yet built.)
- P37 [agent, VR-26] `reframe_clip` frames one clip as one undo step, "Reframe Clip"; a framing
  that changes nothing makes no step. `follow` is `subject`, `face`, `person`, `salient`,
  `cursor`, `speaker`, `center`, `fit`, `layout` or `keep`; `zoom` is 1–4 times fill (default 1)
  and `where_empty` is `fit` (the default) or `center`. It reads no remembered setting (VR-29).
- P38 [agent, VR-27] By default the tool composes the framing into the clip's own actions: a move
  goes in a gap, starts up to 0.5 s earlier to clear an action, or is carried by the action it
  overlaps. A shot change inside an action splits it in three: a linear action plays as it did,
  an eased one is eased again each side, and a speed action is never cut. `replace: true` starts
  from the whole picture, as Follow Subject always does.
- P39 [agent, VR-25] The tool makes a blurred copy only when `backdrop` names a track behind the
  clip's. A track that is locked, a matte or busy over the clip sends the copy to a new back-most
  track; a nest clip gets no copy.
- P40 [agent, VR-28] The tool analyses what is missing and waits up to 60 s. Past that it answers
  `ok: true` with `analyzing` (the media and the share covered) and no edit, and the agent calls
  again. An agent cannot hand it subjects of its own. A project or nest that changed during the
  wait frames nothing and says to call again.
- P41 [agent, VR-26] The tool's refusals are the core's own sentences, checked in a fixed order
  with "no subjects to follow" last. `keep` rescales a clip from an older canvas and works on
  every clip the other kinds turn down, as long as it has a picture; `fit` shows the whole
  picture; `center` holds the middle. A `zoom` outside 1–4, a `from_width` or `from_height` of 0
  and an unknown clip or track stop the call whatever the kind.
- P42 [agent, VR-50] `cursor` follows a screen recording's recorded pointer from its cursor file,
  with no analysis and no wait: the frame moves when the pointer strays 20 % of its width or 12 %
  of its height from the middle, a move ends on a click's frame, and it holds while typing. A
  clip whose media has no cursor file is refused.
- P43 [agent, VR-60] `speaker` frames a wide shot of two to four people on whoever is talking,
  from `mics`: one sounding clip per person, each on its own track, read exactly as Switch by
  Speaker reads them. A change of speaker is a cut held at least 2 s (VR-61). It refuses a clip
  that changes shot, fewer faces than microphones, and a call into a nest that is not open.
- P44 [owner 2026-11-01, VR-60] `speaker` matches faces to microphones automatically (accepted as
  recommended).
- P45 [agent, VR-60] When the mouths do not move closely enough with the microphones, `speaker`
  refuses and says where each face is across the picture, so the agent can name each microphone's
  face in `mic_faces`, which is taken unchecked.
- P46 [agent, VR-53] `layout` lays a camera's and its screen's camera layouts out again on the
  current canvas, at the same times, lengths and curves, with their zooms adjusted to show the
  same part of the picture. A clip with no layout, one laid out as both camera and screen, a
  screen with no camera switch in front, and a switch edited by hand are refused by name.
- P47 [owner 2026-11-01, VR-53] `layout` makes Side by Side into Stacked on a canvas taller than
  wide (accepted as recommended).

## Accepted limits
- L1 [owner 2026-11-06, VR-23] On the owner's talking-head recording the shipped setting makes
  8.45 moves a minute with the face contained in 96.96 % of samples, past the 8 a minute the
  tuning rule allowed. The owner: "Keep it; I'll judge it." JOB-31 judges whether it is busy.
- L2 [owner 2026-11-03, VR-S2's re-run in `creator-jobs-9.md`] The moves' numbers were not tuned
  again after two people came to be framed together. The re-run stopped (91.30 % contained, 16
  moves) only because its count looks for the one chosen face while the frame holds the pair.
- L3 [agent, VR-22] The 38 % headroom and the person's 12 % were never measured: the canned run
  could not tell one headroom from another, and the 12 % was not in its grid.
- L4 [agent, VR-27] A move carried by one of the clip's own actions travels along that action's
  curve, not its own ease, and a shot change inside a speed action is carried across it and not
  cut on its frame. The summary counts both.
- L5 [agent, VR-28] Only the first eight boxes of each kind in a sample count; for faces those are
  the eight furthest left.
- L6 [measured, VR-11] A shot that shows only a head has no person box at any read size (0 of 600
  samples on the head-only test clip), so People has nothing to follow there.
- L7 [inferred] Running Follow Subject again on a clip that shows the whole picture adds another
  Backgrounds track and another copy, and the first copy stays.
- L8 [inferred] A very short clip can fall between two samples and is then refused as having no
  subjects to follow.
- L9 [agent, VR-53] `layout` replays a switch from the old layout's clamped crop centre, so in a
  layout with more room the camera is cropped nearer its centre than a direct switch would crop
  it.

## Not wanted
- N1 [measured, VR-4] Person masks for framing: the effects spike found they flicker on video, so
  framing reads boxes.
- N2 [agent, VR-4] Vision's own tracker, or any detection that carries state from one sample to
  the next: each sample is detected afresh and the planner links the boxes.
- N3 [agent, VR-6] A nest made to make room for framing: it would cost tracks and wall the clip
  off from blurred backgrounds, filler cuts and the transcript.
- N4 [owner 2026-11-01, VR-29] Two people who do not fit shown whole, both, on a blurred
  background: the owner chose to follow one.
- N5 [owner 2026-11-01, VR-29] A default Zoom tighter than fill (110 % was offered): the owner
  chose fill.
- N6 [agent, VR-13] An agent tool for Show Subjects: it is a view of the window, and
  `get_media_analysis` answers what it draws.
- N7 [agent, VR-51] Follow Subject's sheet following the pointer: its Follow gains no Cursor, and
  Make Vertical Version and an agent follow it instead.

## Deferred
- D1 [agent, VR-62] Measuring on real recordings: `speaker`'s sure-match threshold (agreement 0.2,
  provisional) waits on a real two-person recording, S-PC3, and the move tuning's rows on the
  owner's takes T1 and T2 stay owed (VR-23).

## Open
- Intent: no source gives the owner's words on who Follow Subject is for, apart from Make Vertical
  Version, or on how it must feel. The survey's bet 3 is Make Vertical Version; the separate menu
  command is the road map's. "The moves a camera operator would make", with no fidget and no lag,
  is JOB-31's wording, an agent's. Is that the bar?
- No record says the owner has run JOB-31 (the feel, and whether L1's 8.45 moves a minute is busy)
  or JOB-32 (a real two-shot). Every proof scored canned faces.
- #844's answers (2026-12-30) do not say whether `reframe_clip` refuses a picture-off clip for
  every kind, `keep` and `layout` included.
- Where a clip that could not be framed after an analysis is named (#860) is not decided; the
  inspector's foot already shows the lines when nothing could be framed.
- Is the second Backgrounds track and copy on a second run (the L7 line) accepted, or a defect?
  Only the page says it happens.
- The sheet offers less than `reframe_clip`: no cursor, speaker, whole picture, rescale or
  composing into the clip's own moves (X3 calls that a gap in the UI). A screen recording selected
  in Follow Subject can only be centred. Is any of these wanted in the sheet?
- Follow Subject replaces a clip's own zooms and positions while the tool composes by default
  (VR-27, VR-29). No record gives the reason, and the owner was not asked.
- Numbers nobody was asked about: Subject and Show Whole as the defaults, the 125 % rule, the 1 s
  hold, the 0.8 s ease, the 0.6 s return, 25 % better for 2 s, the 15 % widening, the tool's 60 s.
- VR-13 says Show Subjects is always enabled; `framing/show-subjects` says it is available
  whenever the window has no sheet open.
- VR-29 (g) writes "M action[s] carry a framing move" and (e) puts the further track behind a
  Backgrounds at index 0. The app says "1 action carries a framing move." and puts the further
  track at index 0 with Backgrounds at index 1 (road map VR2b2's deviations 1 and 2); the page
  follows the app. VR-29 was not amended.
- There is no ADR: the road map is open, so the VR phases' records are in `designs/creator-jobs.md`.
