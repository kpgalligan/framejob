# Switch by Speaker

Covers: Switch by Speaker
Decision records: `designs/spec/11-decisions/creator-jobs.md` (SW-3; CJ-1 for multicam lifted),
`creator-jobs-8b.md` (SW-10; SW-13 for what covers a shot), `creator-jobs-9.md` (SW-20..SW-27),
`creator-jobs-10.md` (SW-80..SW-88), `creator-jobs-12.md` (VR-60 (c), which reads its turns),
`creator-jobs-13.md` (#456), `deepening-5.md` (#526, #602), `deepening-7.md` (#746, #832),
`deepening-8.md` (#769, #772, #774). No ADR: road map "creator-jobs" (`designs/creator-jobs.md`)
is still open; its SW2a, SW2b and SW8 records hold what was measured and what is owed.

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for", the owner,
2026-12-29) has filmed a conversation, a podcast or an interview, with a camera on each person,
and wants the picture edit done for them: one command cuts a program that shows whoever is
talking (`multicam/switch-by-speaker`). The owner took it into the product on 2026-11-01 with
"Add all: 1-6" (`designs/creator-jobs.md`, "The owner's answers"; it is bet 5 of the creator
survey, for video podcasts and interviews) and lifted multicam from what the spec left out
(CJ-1). It makes a first cut, not a locked one: every shot is an ordinary clip a person can roll
or re-pick afterwards (SW-3), and it runs on the Mac with no key. How good that first cut must be
on a real episode is not recorded: the owner's verdict (SW-29) is owed; see Open.

## Promises

*What it makes*
- P1 [owner 2026-11-01, SW-23] The cut is written as a program track in front of the cameras. The
  cameras stay whole on their own tracks and are not cut into shots.
- P2 [agent, SW-3] Each shot is an ordinary clip copied from its camera at the same project time,
  so it can be rolled, trimmed, graded, deleted, or re-picked with Switch Angle.
- P3 [agent, SW-20] The command trusts where the clips sit and never checks that they are in
  sync. Its sheet and its page say to run Synchronize Audio first.

*What it reads*
- P4 [agent, SW-23] Clip ▸ Switch by Speaker… is offered when the selection gives two or more
  cameras, some selected clip has its sound on from a file with sound, and no sheet is up.
- P5 [agent, SW-20] A camera is a track holding a selected clip of a video file, front first.
  Stills, freeze frames, titles, shapes, graphics and nests never make one, and neither does a
  detached sound still linked to its picture.
- P6 [agent, SW-13] A camera track offers every video clip on it, selected or not, and counts
  when it is hidden or its pictures are off, so a second run finds the same cameras.
- P7 [agent, SW-20] A microphone is a track holding a selected clip with its sound on and no
  picture. Only when there is none is each camera that plays sound its own microphone. Only the
  selected clips on a microphone's track are listened to.
- P8 [agent, SW-20] A camera's detached sound is never chosen as a microphone; a person picks it
  in a Microphone pop-up, or an agent names it.
- P9 [agent, SW-20] To start, a camera that is its own microphone is paired with itself and the
  rest are paired front to back. The Wide is the one camera left over; with two or more left
  over, or none, it is None.
- P10 [agent, SW-20] The cut covers the range an agent names, else the In–Out range, else the
  first selected camera clip's start to the last one's end.
- P11 [agent, SW-26] The pairing is never remembered. Minimum shot, Cut, Crosstalk and Ignore
  bleed are remembered, and only when a value was changed and Switch was pressed.

*Who is talking*
- P12 [agent, SW-21] A microphone hears its own person when speech is detected there, its level
  is within Ignore bleed (15 dB; 3 to 40) of that microphone's own speaking level, and it stands
  6 dB above the microphone's quiet background. A quieter voice is bleed and never cuts.
- P13 [agent, SW-21] Two microphones hearing their own person at once is crosstalk, unless one
  leads the other by 8 dB or more against its own speaking level; then it counts alone.
- P14 [owner 2026-11-01, SW-21] The three thresholds of P12 and P13 are the ones the measurement
  SW-S4 tunes, not values picked by ear.
- P15 [measured, SW-21] At those values every cut of six synthetic recordings (bleed 12 to 24 dB
  down, noise at −45 and −55 dBFS) lands within 147 ms of its target, 75.6 ms at worst, but for
  the one cut of L1. 59 of the 75 settings tried pass the same test.

*How turns become shots*
- P16 [agent, SW-22] A cut lands Cut (0.2 s; 0 to 1) before a new speaker's first word, on a
  whole frame. Silence holds the shot, a turn under 1 s starts nothing, and a pause under 0.5 s
  between one person's words does not end their turn.
- P17 [agent, SW-22] Crosstalk of 1 s or more cuts to the Wide when Crosstalk is Wide and a Wide
  is chosen. With Current speaker, or with no Wide, it holds the shot.
- P18 [owner 2026-11-03, SW-22] A stretch under 0.5 s between two runs of crosstalk counts as
  crosstalk, whatever it holds.
- P19 [agent, SW-22] The cut opens on the Wide when there is one, else on the first speaker's
  camera. With no Wide and nobody taking a turn, the range is one shot on the front-most camera.
- P20 [agent, SW-22] A shot under Minimum shot (2 s; 0.5 to 30) merges into the shot before it
  when that camera covers the stretch, else into the shot after; one neither covers stays.
- P21 [agent, SW-22] Where a shot's camera has no picture, the stretch goes to the Wide, else to
  the camera before it, else to the front-most camera that covers it. No shot is ever written
  over a stretch its camera does not cover.
- P22 [owner 2026-11-01, SW-26] "Cut to the wide after" is offered and is off by default.
- P23 [agent, SW-22] Ticked, it runs 2 to 600 s and its field offers 20 s: when one person's shot
  reaches that length the Wide shows for one Minimum shot, then the speaker returns, to the
  shot's end. With no Wide it does nothing.

*What Switch writes*
- P24 [agent, SW-23] One undo step, "Switch by Speaker": a new track named Program directly in
  front of the front-most camera, holding one piece of the chosen camera per shot, picture on and
  sound off.
- P25 [agent, SW-23] The camera tracks are hidden. A camera track holding anything outside the
  range, or anything but video clips, is not: its video clips are cut at the range's ends and
  their pictures switched off inside the range only.
- P26 [agent, SW-23] Nothing outside the range changes and no microphone is edited. "Mute the
  cameras' own sound" turns camera sound off inside the range, never on a microphone's track,
  and is ticked to start with when no camera is a microphone.
- P27 [agent, SW-23] "Write to" offers Replace the shots on a track only when that track is
  unlocked, holds no selected clip, sits in front of the cameras, has something in the range and
  holds only pieces of the cameras there. The tool refuses another track naming the failed test.
- P28 [agent, #602] Replace clears that one track over the range and cuts it at the range's ends.
  No other track is touched, a sound detached onto another track included.
- P29 [agent, SW-23] The selection stays, joined by the new half of any selected clip cut at the
  range's ends, and the window draws it (#769).
- P30 [agent, #772] A camera clip whose picture the switch turned off is offered no Motion, Look,
  Remove Background or Film in 3D command; its settings are kept and return with the picture.

*When it cannot go ahead*
- P31 [agent, SW-24] Every reason is named at once, in a fixed order: under two cameras, over
  nine, a speaker with no microphone, a microphone with no camera, one microphone for several
  speakers, a microphone still being analyzed, no speech detection on this Mac, a microphone with
  no speech in the range, a stretch no camera covers.
- P32 [agent, SW-24] Only when none of those applies: "Switch by Speaker would add N clips to M;
  the most is 4096 — raise the minimum shot."
- P33 [agent, SW-23] A camera clip crossing the range that is still linked to its detached sound
  stops the switch before anything is tried, naming the clip and ending "Attach Audio first".
- P34 [agent, SW-23] Every edit is tried one at a time, and the first one refused refuses the
  whole switch with nothing done: "Switch by Speaker was refused at <op>: <reason>".
- P35 [agent, #774] A time in a reason is written with frames, whatever the project's Timecode.
- P36 [inferred] A microphone whose sound Frame Job could not read whole is refused in its own
  sentence, "has sound Frame Job couldn't read all of…", and waiting does not help.

*The sheet*
- P37 [agent, SW-26] The summary reads "N shots: k on <name>, …. Adds M clips.", or the reasons
  one per line with Switch dimmed. Switch checks once more when pressed; a reason found then
  shows in the summary and the sheet stays up.
- P38 [owner asked 2026-12-28, #832] The sheet plans again at every change of the project, the
  range or the open nest, an agent's edit included, always for the clips it was opened with,
  whatever is selected under it (its own form of X10).
- P39 [owner asked 2026-12-22, #746] A number outside its range goes to the nearest end of the
  range when the field is left; the sheet refuses no number.
- P40 [agent, SW-26] A track is listed by its name, with its position added where two listed
  tracks share one.

*One microphone: faces*
- P41 [agent, SW-83] With exactly one microphone and two or more cameras, or every speaker
  pointed at one microphone, the cut is decided from the cameras' faces.
- P42 [agent, SW-81] While that microphone hears speech, the camera whose largest face's mouth
  moves most over half a second is shown, when it moves at least 1.5 times the next camera's and
  more than a small floor. Otherwise it is crosstalk; with no speech or no mouth the shot holds.
- P43 [owner 2026-11-01, SW-82] The faces mode says how sure it is: the sheet's summary begins
  "Faces guess who is talking; check the cuts."
- P56 [agent, SW-82] The tool's `note` begins with the same sentence.
- P44 [agent, SW-82] In the faces mode Minimum shot opens at 3 s and is not remembered; an agent
  that names no `min_shot` gets 3 s.
- P45 [agent, SW-85] The one-microphone sheet has one Microphone pop-up, a list of the cameras,
  Wide on None and no Ignore bleed row.
- P46 [agent, SW-83] A camera chosen as the Wide takes no part in deciding who talks. With two
  cameras and one of them the Wide, faces no longer decide and the warning leaves the summary.
- P47 [agent, SW-85] When a camera's faces are not found yet, the menu command shows the Analyzing
  sheet first. Stop changes nothing; a failed analysis, or a project changed meanwhile, beeps,
  says so, and switches nothing.
- P48 [agent, SW-84] Two more reasons join P31's list: "The camera on track T is still being
  analyzed — its faces have not been found yet. Try again in a moment." and "The camera on track
  T shows no face whose mouth can be read between A and B, so it never says who is talking."
- P49 [agent, #456] An empty range gets the no-speech reason alone, never the no-face one.

*An agent*
- P50 [agent, SW-26] `switch_by_speaker` takes the sheet's values over the selected clips and
  makes the same step. It takes no `scope`: it works in the nest `set_scope` has open. It reads
  no remembered value.
- P51 [agent, SW-26] Where the sheet pulls a number into range, the tool refuses it and changes
  nothing: "min_shot is 0.1 s; it runs 0.5–30 s".
- P52 [agent, SW-26] Only an agent can name the range (`from`, `to`), set the shortest turn that
  cuts (`min_turn`, 1 s; 0.2 to 10) and the lead that makes one microphone count alone
  (`dominance_db`, 8; 0 to 30), and ask for the shots without editing (`apply: false`). X3 calls
  these gaps in the UI.
- P53 [agent, SW-86] The tool shows no Analyzing sheet: it waits up to 60 s for faces, then
  refuses with what was found kept, so calling again carries on. A failed or stopped analysis,
  or a project changed during the wait, switches nothing.
- P54 [agent, SW-86] Every answer names its `mode`, "microphones" or "faces".
- P55 [agent, VR-60] Make Vertical Version's Follow Speaker reads turns by P12 to P18's rules,
  so a change to them changes its framing too.

## Accepted limits
- L1 [owner 2026-11-03, SW-21] With heavy bleed in a noisy room (the other voice 24 dB down under
  −45 dBFS of noise) one cut came 165.5 ms late, about 35 ms before the first word, not 0.2 s. It
  was accepted as a named limit, and the 147 ms tolerance was not widened; #453 keeps the re-test.
- L2 [agent, SW-24] At most nine cameras. More are refused, not trimmed to nine.
- L3 [agent, SW-81] Only the largest face in a camera is read, and only in video files: a second
  person in the same shot never counts, and a still has no mouth to read.
- L4 [inferred] In the faces mode a mouth that moves without speaking (a laugh, chewing) can put
  a cut in the wrong place, and a face turned away cannot be chosen while it is turned.
- L5 [agent, SW-88] The small floor a mouth must move past (0.02) is provisional: no real
  one-microphone recording has measured it.

## Not wanted
- N1 [owner 2026-11-01, SW-23] Cutting the stacked cameras in place: the cut goes on the program
  track instead (P1).
- N5 [agent, SW-10] The reason recorded against cutting the cameras in place: it makes two to
  three clips a shot where the program track makes one, and moving a cut becomes a trim on
  several tracks where here it is an ordinary roll.
- N2 [owner 2026-11-01, road map creator-jobs SW9a] A multicam clip or source kind that holds
  the angles: every shot stays an ordinary clip on an ordinary track (SW-3).
- N3 [agent, SW-80] A face or mouth analysis of this command's own, or a bundled model for it: it
  reads the faces the shared on-device analysis already keeps.
- N4 [agent, SW-21] Widening the timing tolerance to pass a late cut: the rule is amended or the
  cut is named as a limit (L1); the tolerance is never moved.

## Deferred
- D1 [owner 2026-11-01, #455] Cutting to the wide on laughter: "not here; a candidate".
- D6 [agent, #455] Cutting to the wide on laughter waits on a rule for whose laughter counts, a
  shortest run, and a real recording with laughter.
- D2 [owner 2026-11-01, road map creator-jobs SW9a and SW9b] An Angle Viewer beside the preview
  showing every camera, and switching while playing with keys 1 to 9, applied at Stop. Designed
  (SW9a, SW9b; SW-3) and answered yes; not built.
- D7 [agent, road map creator-jobs SW9a] The Angle Viewer waits on a measurement over the owner's
  own multi-camera files.
- D3 [agent, SW-28] Placing a program's adjacent shots from different files so the next file is
  already decoding at its cut (SW2c). Built only if SW-S2's playback measurement earns it; that
  measurement is owed on a quiet machine.
- D4 [agent, SW-88] Dropping P43's warning: when a real one-microphone recording agrees with the
  faces on 85 % or more, the warning goes; under 70 % a candidate is filed against the mode.
- D5 [agent, SW-21] Moving Ignore bleed out of the sheet's main rows: it stays there until a real
  episode agrees on 90 % or more of single-speaker seconds with no false cut of Minimum shot or
  longer.

## Open
- Intent: no record says how good the first cut must be before it is worth using. Best reading:
  a podcaster who would otherwise cut every angle by hand accepts fixing a few shots with Switch
  Angle and a roll, and must never see a listener who says nothing held on screen. Is that right?
  SW-29, the owner's verdict on a real episode (JOB-51), is owed, and the sample it needs
  (S-PC1) is "not yet" in `samples/README.md`.
- Not in a repo document: a session note of 2026-11-01 gives the reason for the creator bets as
  doing the jobs that send creators to other tools (AutoPod is named for this one), on the Mac
  and with no credits.
- Standing of two owner lines: the road map lists "the defaults as SW-S4 tunes them" (P14) and
  "proceed at SW-S3's middle band, with SW-82's hedge" (P43) under "Minor (taken as
  recommended)", items accepted unless the owner objected. Spec §11 records each as the owner's
  answer, so they are tagged `owner`.
- Every proof used synthetic voices and canned faces (SW-27, SW-87). JOB-51 (a real episode),
  JOB-52 (no hitch over thirty 4K cuts) and JOB-55 (one microphone, real faces) have no recorded
  run, and the agreement half of the faces spike (SW-S3) is owed on S-PC2, also "not yet".
- Numbers nobody was asked about and no sample has measured (SW-22: "no sample measures them
  yet"): Minimum shot 2 s, Cut 0.2 s, the 1 s turn and crosstalk minimums, the 0.5 s bridge,
  Crosstalk opening on Wide, and the faces mode's 3 s, half-second window and 1.5 times.
- Locked tracks (X14): no record says what happens when a camera track is locked. By SW-23 the
  switch would be refused at its first edit there, in the core's sentence, although hiding a
  track cuts nothing. Should a locked camera refuse the switch, or be left showing?
- `multicam/one-microphone` says pointing every speaker row at one microphone reads faces without
  the Analyzing sheet, so an unread camera stays "still being analyzed" until the selection is
  changed. No record covers it. Is that intended, or should the sheet start the analysis?
- The line tagged `inferred` about unreadable sound, the page's "no keyboard shortcut" and its
  "up to two decimal places" have no decision record.
- SW-26 (c) puts argument errors first; SW2b's review found `mute_cameras` and `apply` are read
  after the plan, so a malformed value there gets a plan refusal before its own error. Left as
  it was; no issue was found for it.
- SW-3 reads as if the Angle Viewer exists; `multicam/set-up` says there is no viewer and no
  switching with number keys. The page is right today (the deferred viewer line above).
- The agent half of this feature's documentation, "Switch by Speaker from an agent", is on
  `multicam/copy-pieces`, which MAP.md gives to Switch Angle.
- #844 (the owner, 2026-12-30) has Auto Zoom, Camera Layout and Follow Subject refuse a clip whose
  picture is off, which includes a camera this command turned off. It is those features' line,
  not built yet; noted here because this command makes such clips.
- SW-35, a guard for files with several audio tracks, is owed with the road map's SW3a.
