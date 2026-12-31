# The recorded cursor

Covers: The recorded cursor
Decision records: `designs/spec/11-decisions/creator-jobs.md` (CJ-1, CU-1, CU-2, CU-4..CU-8),
`creator-jobs-2.md` (CU-10, CU-14..CU-17, CU-20..CU-26, CU-30, CU-32, CU-33, CU-35, CU-37, CU-39),
`creator-jobs-5.md` (CU-11..CU-13, CU-18, CU-34, CU-38), `creator-jobs-9b.md` (CU-31, CU-36,
CU-117), `creator-jobs-6.md` (CU-40..CU-43, CU-50..CU-55), `creator-jobs-8.md` (CU-110, CU-114,
CU-115), `recording.md` (its first two bullets, "Amended by CU-1" and "Amended by CU-2"),
`deepening-8.md` (#763, #767, #775); the road map `designs/creator-jobs.md` ("The owner's answers
(2026-11-01)", Batch 4, and "The owner's run (2026-11-02)"); `designs/creator-survey.md` (bet 2);
issues #441, #853, #857, #858 and #859 (the owner's answers of 2026-12-30). No ADR yet: the road
map is still open.

## Intent
Someone who records their screen with Frame Job does not have to decide, while recording, how the
pointer will look. The recorder keeps the pointer out of the movie and saves what it did (its
path, every click and every scroll) as data beside the movie, so that afterwards the pointer can
be made bigger, calmed, hidden while it rests or given click rings, and so that Auto Zoom,
shortcut overlays and Speed Up Typing have something to read (`designs/creator-survey.md`, bet 2;
CU-1). It is for MAP.md's person, who publishes video, is not an editor and wants the tool to do
the editing work; the survey names screencasts, tutorials, courses and product demos. The owner
took the bet with "Add all: 1-6" and lifted the old non-goal of pointer effects (2026-11-01,
CJ-1), and confirmed it as a headline feature (2026-12-30, #853). How it must feel is in the
survey's words only ("brings Frame Job level on polish" with the screen recorders that already do
this); see Open.

## Promises
Recording the pointer
- P1 [owner asked 2026-11-01, CU-1] Every recording of a display, a window or a picked window
  saves the pointer's path, every click and every scroll as data in a cursor file, and Frame Job
  draws the pointer on the clip. What is made from that data (zooms, overlays, speed-ups) is
  ordinary edits.
- P2 [owner 2026-11-03, CU-36] The recorder panel's Cursor is Separate by default for a display
  recording.
- P42 [agent, CU-31] With Separate, macOS draws no pointer and no click ring into the movie, and
  Frame Job draws the pointer on the clip.
- P3 [measured, CU-36] Separate is the default for a window and a picked window as well, since
  the quiet-machine run of 2026-11-04 found their pointer in step with the picture (P8).
- P4 [agent, CU-36] The Cursor choice is remembered, and once a person has made one it holds for
  every source; until then it follows the source's default. The row greys out, keeping its value,
  for Camera and Microphone Only. `record_screen`'s `cursor` is `separate` or `in_picture`, the
  default when left out, and is refused by name with a voice-over or a camera on its own.
- P5 [agent, CU-31] With In the picture, macOS draws the pointer into the movie, and with Show
  Clicks a ring around each click; neither can be changed afterwards. The cursor file is still
  written and says so, so the clip has no Cursor section, nothing is drawn twice, and Auto Zoom,
  shortcut overlays and Speed Up Typing still work.
- P6 [agent, CU-31] With Separate, Show Clicks draws nothing into the movie. The screen clips land
  with Clicks set to Ripple, inside the landing's own undo step; in a new project where that is
  the only other change, the step is named "Cursor Clicks". A voice-over never gets it.
- P7 [owner 2026-11-01, CU-42] A recording lands with its cursor as captured: no cursor setting is
  written at the landing except P6's ripples.
- P8 [measured, CU-36] The drawn tip sits where the real pointer was: on a display recording
  within 0.5 px and 2.5–6.3 ms of the picture (95th percentile), on a window recording within
  1.414 px and 9.3–11.1 ms, a window that moved or has an odd size included (CU-6).
- P9 [owner 2026-11-02, CU-6] Clicks are captured with no macOS permission beyond Screen
  Recording. The spike's verdict on that method was STOP and the owner accepted it on its total.
- P43 [agent, CU-11] Scrolls are captured the same way, with no further permission.
- P10 [agent, CU-11] The pointer's position is read 120 times a second and stored when it moves.
  A click stores its button, down or up, and count; a scroll stores its deltas. A stretch that
  begins with the pointer at rest still has its position.
- P11 [agent, CU-7] With Record shortcuts on, the file also holds the shortcuts pressed and the
  time of every other key press, never a typed character. The rule belongs to the entry "Shortcut
  overlays".

The cursor file
- P12 [owner 2026-11-01, CU-15] There is one cursor file per recorded movie, beside the movie,
  with the movie's name ending in `.fjcursor`.
- P44 [agent, CU-15] A paused recording has one cursor file per stretch.
- P13 [agent, CU-14] A cursor file that cannot be written or read back never fails the recording.
  The recording lands, the panel's note names the file and the reason, and `record_screen` answers
  each stretch's `cursor_path` or its `cursor_problem`. No half-written file is left (CU-15).
- P14 [agent, CU-34] Every way a movie comes in (Add Media…, a drop, opening it, `import_media`)
  attaches the file of the same name beside it, only when it reads as a cursor file and was made
  for a movie of exactly this size. Otherwise the movie imports without it, with no message
  (until P45 is built); an import is never refused for its cursor file.
- P45 [owner 2026-12-30, #857] A cursor file beside a movie that cannot be attached at import is
  said, not passed over without a message (X1; accepted as recommended). (Not yet built.)
- P15 [agent, CU-38] A relink takes the cursor file beside the new movie. With none there, the
  media keeps the file it had while that file exists and the new movie is the same size;
  otherwise it has no cursor file afterwards, and nothing says so (until P46 is built).
- P46 [owner 2026-12-30, #858] A relink that leaves a media without the cursor file it had says
  so (X1; accepted as recommended). (Not yet built.)
- P16 [agent, CU-51] Consolidate Media copies each cursor file into the package beside its movie.
  A missing one is left alone and counted ("1 cursor file was missing and left alone."), and a
  failed copy leaves the media pointing at the original. A moved package finds its copy again
  when it opens (CU-52).
- P17 [agent, #775] Consolidate names up to three missing cursor files even when there is nothing
  else to do, the tool answers them as `missing_cursors`, and the sheet's count includes cursor
  files.
- P18 [agent, CU-10] A cursor file written by a newer Frame Job is refused by its version, in a
  sentence naming it ("… is version N; this Frame Job reads cursor files up to version 1"). Its
  clip draws without a pointer (CU-24).
- P19 [agent, CU-54] The Media tab's Cursor section shows whenever the project has a video with a
  picture, and reads "Select a video in the list", "No cursor file", the file's name, or the name
  and "— missing". Locate… attaches a file under P14's check as one undo step, "Locate Cursor
  File"; a file that fails raises an alert with the reason and changes nothing. Remove forgets the
  file as "Remove Cursor File" and leaves it on disk.
- P20 [agent, CU-50] `set_media_cursor` is Locate… and Remove for an agent, under the same check
  and with the same two undo names. Its `in_picture` must match the file's ("… its in_picture is
  true and the call says false."), a `scope` is refused ("set_media_cursor has no meaning inside
  nest N"), and a value equal to the stored one makes no undo step. `cursor` is required, an
  object or `null` (#763).
- P21 [inferred] Moving a cursor file away, removing it or re-pointing it never touches the
  clips' cursor settings. The clip's Cursor section stays, and nothing is drawn until a file is
  back.

How the pointer is drawn
- P22 [agent, CU-4] The pointer is part of its clip's picture, as if it had been recorded into the
  movie: it follows the clip's crop, placement, zooms, grade, effects, mattes, transitions, nests
  and speed. The preview, rendered frames and every export agree.
- P23 [agent, CU-33] A reversed clip plays its pointer backwards, a freeze frame holds the pointer
  where it was on that frame (CU-32), and in an HLG project the pointer and its rings are lifted
  with the picture.
- P24 [agent, CU-41] The pointer drawn is Frame Job's own arrow, black with a white outline, 14 by
  21 points at 100 %, at the recording's own pixel density. It is drawn again for each Size, never
  stretched, and uses none of Apple's artwork (CU-8).
- P25 [agent, CU-37] The preview never waits for a cursor file: the frame draws without the
  pointer and draws again when the file has loaded, and a change of Smoothing can do the same.
  `render_frame`, Save Frame and an export wait for it.
- P26 [agent, CU-37] A cursor file that is missing or cannot be read draws no pointer and fails
  nothing. A finished export counts it ("1 cursor warning", with each one listed in the tooltip,
  CU-38), `export_status` lists it under `cursor_warnings`, and `render_frame` says "The cursor of
  media M is not drawn: …". The preview says nothing (until P47 is built).
- P47 [owner 2026-12-30, #859] A missing cursor file is said to the person editing: the preview
  drawing no pointer is not left without a message (X1; accepted as recommended). (Not yet
  built.)
- P27 [agent, CU-117] With the clip's Motion Blur above 0, a moving pointer is streaked along its
  path across the shutter, even on a clip that stands still. A pointer at rest and the click rings
  stay sharp, and a clip that motion blur draws sharp keeps its pointer sharp.

The clip's Cursor section
- P28 [agent, CU-38] The Clip tab's Picture sub-tab has a Cursor section, after Background and
  shut at first, only when every selected clip is a media clip or freeze frame whose movie has a
  cursor file with the pointer not in the picture. Its header reads "off", "on" or "arrow", with
  "+ ripples" (CU-40).
- P29 [agent, CU-40] Its rows and defaults: Show cursor on; Size 100 % (25–800 %, the slider to
  400 %); Style As recorded (or Arrow); Smoothing Off (Light, Medium, Strong); Hide when idle
  Never (1, 2, 3, 5 or 10 s); Clicks None (or Ripple); Ripple color white at 80 %; Ripple size
  100 % (25–400 %). Each row is its own undo step with its own name, and the two Ripple rows are
  live only while Clicks is Ripple.
- P30 [agent, CU-40] Polish sets Smoothing to Medium and Hide when idle to 3 s as one undo step,
  "Polish Cursor", and changes nothing else. Reset puts all eight rows back as "Reset Cursor".
- P31 [agent, CU-21] At every Smoothing the pointer still reaches each click exactly, at the
  moment of the click, and a pause stays a pause.
- P32 [agent, CU-22] Hide when idle fades the pointer out over 0.2 s once the chosen time has
  passed with no movement and no mouse press, and brings it back 0.15 s before the next one.
  Scrolling and typing do not count as activity.
- P33 [agent, CU-23] With Clicks on Ripple a ring grows out of every press of a mouse button for
  0.45 s, reaching 24 points at 100 % (CU-33), at most four at once. Rings are drawn even with
  Show cursor off or the pointer hidden as idle.
- P34 [inferred] Hide when idle and a ring's 0.45 s count in the recording's own time, so on a
  clip at ×2 they pass twice as fast.
- P35 [agent, CU-30] With an action selected, Size and Ripple size animate across it; Show cursor,
  Style, Clicks and Ripple color switch at its end; Smoothing, Hide when idle and Polish always
  change the clip itself. A split or a freeze frame keeps the clip's own Smoothing and Hide when
  idle.
- P36 [agent, CU-40] The first change to an action's cursor rows on a clip with no cursor settings
  stores the defaults on the clip in the same step, so Size and Ripple size animate from 100 %
  and do not jump.
- P37 [agent, CU-30] `set_video`'s `cursor` sets the same eight values without the pop-ups' steps:
  size 0.25–8, smoothing 0–1, hide when idle off or 0.5–30 s, ripple size 0.25–4, any CSS colour.
  A value outside its range is refused by name, never rounded ("video.cursor.scale must be
  between 0.25 and 8, not 9"); `{}` stores the defaults and `null` clears them.
- P38 [inferred] Paste Attributes carries a clip's cursor settings as a whole, so pasting from a
  clip whose cursor was never changed puts the target's back to the defaults. Settings pasted
  onto a clip with no cursor file are kept and draw nothing.

Reading the file
- P39 [agent, CU-53] `get_cursor_events` answers a recording's clicks, scrolls, shortcuts and
  stretches of typing and, when asked, the pointer's path ten times a second. A media is read in
  the file's own time; a clip in the clip's time, through its speed and ramps, each click and
  scroll with its place in the clip's picture. A page holds at most 5,000 rows and says where to
  carry on.
- P40 [agent, CU-53] It edits nothing, runs on the Mac and needs no key. Nothing in the window
  shows the same list (X3: the rule runs one way).
- P41 [agent, CU-53] It refuses, in order: both or neither of `media` and `clip`; a `kinds` or
  `smoothing` it cannot read; an unknown id; a clip that is not a media clip; a clip that plays
  reversed ("… reads only clips that play forward. Ask with media M for the file's own times.",
  CU-5); a media with no cursor file; a file gone from disk, naming Locate… and
  `set_media_cursor`; a `to` not after `from`.

## Accepted limits
- L1 [measured, CU-6] The arrow stands for every recorded pointer: an I-beam or a hand on screen
  is drawn as the arrow, and Style's two choices draw the same thing. The spike never matched the
  I-beam or the hand by their images, and its shape fallback passed 7 of 10 trials where the rule
  needed 9 (#441). The arrow stands until D1 lands (the owner, 2026-12-30, #441).
- L2 [measured, CU-6] The file does not record where macOS hid the pointer, so the arrow is drawn
  through such a stretch.
- L3 [owner 2026-11-03, CU-6] The pointer's place in a window chosen through the window picker
  was never measured: the owner waived those rows as not performable, and the result of the
  window rows stands for it. JOB-27 in `docs/manual-checks.md` is the check.
- L4 [agent, CU-31] A Separate stretch whose cursor file was not written has no pointer at all,
  and no ripples. The panel's note ends "The pointer is not in the movie either: it was recorded
  Separate."
- L5 [agent, CU-13] When the screen's frames cannot be watched, the file has only the place the
  recorded area had when the stretch began, so after a move or a resize the pointer can sit in
  the wrong place. The note says so.
- L6 [agent, CU-34] A rotated movie never gets its cursor file attached, and the movie made from
  an imported WebM or Matroska file is not looked beside.
- L7 [agent, CU-26] A cursor file that failed to load is not tried again until the file changes
  on disk.
- L8 [agent, CU-30] Smoothing and Hide when idle hold for the whole clip. An action cannot change
  them part-way; inside an action their rows show ⊘.

## Not wanted
- N1 [owner asked 2026-11-01, CU-1] A pointer rebuilt for a recording with no cursor file, or
  for an imported screen video: without the file there is no data, and such a movie behaves as
  any other.
- N7 [agent, CU-1] Any pass that looks for a pointer in the picture: without the file there is
  no data.
- N2 [agent, CU-4] The pointer as a clip or a track of its own: on another track it would drift
  from its clip's zooms and placement. Its twist on X4: the pointer is settings on its clip, not
  content that can be moved by hand; what the planners make from its data is ordinary edits.
- N3 [owner 2026-11-01, CU-42] The polished look (Smoothing Medium, Hide when idle 3 s) as a
  default applied without saying: it is one click on Polish.
- N4 [agent, CU-14] A recording, an import or an export that fails because of its cursor file.
- N5 [agent, CU-18] A landing note saying that no pointer pictures were stored: every recording is
  written that way, so the note would be noise.
- N6 [agent, CU-8] Any other recorder's code for capturing or drawing the pointer: Cap is
  AGPL-3.0, and none of the others is carried over either.

## Deferred
- D1 [owner 2026-12-30, #441] Recording the pointer's real shape is to be tried again; the I-beam
  was the weak one in the first attempt (L1). (Not yet built.) No work starts until the owner
  says.

## Open
- Intent: no record holds the owner's words on who polishes a pointer and how it must feel. Best
  reading: someone making a tutorial or a demo who records first and decides afterwards, gets a
  calm, readable pointer in one click (Polish), and never finds the drawn pointer off the real
  one. Is that right?
- A session note of 2026-11-01 (`creator-jobs-2026-11-01.md`, not in a repo document) says the
  owner wants Frame Job to do "the jobs that send them to Descript, Screen Studio, OpusClip and
  AutoPod", on the Mac and with no credits. Should that stand as this feature's intent?
- The three silences the owner had fixed under X1 (the lines on #857, #858 and #859) do not say
  where the person is told: an alert, the inspector's foot, the Media tab, the tool's answer.
  Each fix chooses, and adds its line.
- Style offers As recorded and Arrow, and both draw the arrow (L1). Should the row stay while no
  recording stores a pointer's picture?
- `recording.md`'s "Amended by CU-1" says the cursor's "path and images" are recorded. CU-11 and
  `recording/cursor-files` say no picture of the pointer is stored. The first is out of date.
- The numbers a person sees were chosen by agents and put to nobody: Polish's Medium and 3 s, the
  ripple's white at 80 %, 0.45 s and 24 points, the Size and Ripple size ranges, the four
  Smoothing steps and the idle times offered.
- No record for the behaviours in P21, P34 and P38; they are stated only by
  `recording/cursor-settings` and `recording/cursor-files`. The alert's title, "The cursor file
  was not attached", and Show Clicks being off at first are also page-only.
- `get_cursor_events` takes no `scope` and reads the clip in the timeline that is open; CU-53
  records that as a deviation from the road map, which asked for `scope`.
- JOB-20, JOB-21, JOB-22, JOB-27 and JOB-28 in `docs/manual-checks.md` (a real recording's
  clicks, the drawn pointer beside the system's own, smoothing and idle hide in motion, a real
  picked window, two displays) and the owner's screen-tutorial trial (the road map's CU12): no
  record says a person has run them.
- The road map `designs/creator-jobs.md` is still open, so there is no ADR; this brief's
  "Decision records" line points at the §11 files and the road map's own record.
