# Screen recording

Covers: Screen recording
Decision records: `designs/spec/11-decisions/recording.md` (its bullets have no IDs and are cited
here by a few words of their titles; #478 is the one numbered entry), `creator-jobs.md` (CJ-1,
CJ-4), `creator-jobs-6.md` (CU-62), `creator-jobs-10.md` (CU-100..CU-102), `creator-jobs-13.md`
(#458, #546), `creator-jobs-14.md` (CU-140), `deepening-8.md` (#760 (c), #791), `audio-2.md`
(AU-68, AU-69), `precision-2.md` (PR-8),
`assistant.md` (AI-7); `designs/adr/roadmap-03-screen-recording.md` ("roadmap-03 ADR" below)

## Intent
A person records a display, one window or their own voice straight into the project they are
cutting, or into a new one, and an agent can record the same way for a set time. Road map 3
reversed a day-one non-goal because "a screen recording is the input the whole product was shaped
around" (`recording.md`). The pages name the jobs: a demo that moves between applications, a
tutorial with menus and dialogs, narration over an edit (`recording/record-a-display`,
`recording/voice-overs`). When the recording stops it is added "without asking anything"
(`recording/where-it-lands`) and nothing captured is ever thrown away. Who it is for and how it
must feel are not recorded as the owner's words; see Open.

## Promises
The panel
- P1 [inferred] File ▸ New Recording… (⌥⌘N, and the Welcome window's New Recording…) opens the one
  recorder panel. It needs no open project. Source lists each connected display by name, then
  Window…, Camera and Microphone Only, and starts on the display used last, else the main display.
- P2 [inferred] Before anything is changed: Microphone Off, System Audio on, Rate 60 fps (30 or
  60), Size Nominal (points) (or Best (pixels)), Include Frame Job windows off, Record Into the
  project in front, else New Project.
- P3 [inferred] A row that does not apply to the source greys out and keeps its value, and every
  control locks from the press of Record until the recording has landed. The panel reopens as it
  was left, between launches, except Record Into (never remembered) and a picked window or the
  Camera and Microphone Only rows (kept until quit).
- P4 [agent, #137] A click on the panel never makes Frame Job the active application. Opened with
  Frame Job active it takes the keyboard, with Record on Return; opened from the background it
  comes forward without the keyboard, so typing, Return included, stays with the application in
  front.
- P5 [inferred] Record Into lists New Project, then every open project. It follows the project in
  front until a row is chosen, keeps that choice while the project stays open, and is frozen from
  the press of Record until the landing, so switching windows never moves a recording.
- P6 [agent, roadmap-03 ADR] If the chosen project closes during the recording, the recording
  opens as a new project instead, and the note says so.

Permissions
- P7 [agent, recording.md "The panel asks for the grants"] Only a press of Record in the panel
  asks for a macOS permission or opens System Settings. The checks run before the countdown, in
  the order Screen Recording, Input Monitoring, Camera, Microphone (CU-62), skip what the recording
  does not need, and stop at the first one missing with a note saying what to do.
- P8 [agent, recording.md "A press of Record asks"] The first press without Screen Recording shows
  macOS's prompt; every later one opens System Settings at its pane. The panel stops floating
  while a prompt or System Settings is up. A Frame Job launched from a terminal runs under the
  terminal's permissions, and the note names the process that launched it.
- P9 [owner 2026-11-01, CJ-4] Input Monitoring is asked for only by the panel, and only when
  Record shortcuts is ticked and Record is pressed. Nothing asks at launch and nothing else
  listens to the keyboard.
- P10 [agent, recording.md "The panel asks for the grants"] `record_screen` never asks for a
  permission and never opens the window picker or System Settings: a missing permission stops the
  call in a sentence naming it and where to turn it on (the recorder's reading of X3). The
  caller's own mistakes are refused before a permission is read (roadmap-03 ADR; see Open for
  `project`).

Starting
- P11 [inferred] Record counts 3, 2, 1, a second each, with the button reading Cancel; Cancel or
  closing the panel ends it with nothing recorded. Record with Window… and nothing picked, or with
  Microphone Only and Microphone Off, starts no countdown and says what to choose.
- P12 [measured, roadmap-03 ADR] The microphone starts during the countdown, so the first words
  are in the file (starting it with the recording lost 421 ms of voice), and its meter moves
  through the 3, 2, 1 (#98).
- P13 [inferred] A recording that has not started within 20 s fails with "The recording did not
  start within 20 s." Only one recording runs at a time, whoever started it; a second is told "A
  recording is already in progress."

The files
- P14 [agent, recording.md "The file lives in"] Every recording is written to `~/Movies/Frame Job
  Recordings/`, named by the date and time it began (` (2)` on a collision), and never inside the
  project package. Consolidate Media carries it in like any other file.
- P54 [owner 2026-12-30, #226] A person can change the folder recordings go into, in Settings;
  until then it is `~/Movies/Frame Job Recordings/`. Today only an agent can name another folder,
  one call at a time (P48). (Not yet built.)
- P55 [owner 2026-12-30, #226] Changing the folder moves nothing: recordings already made stay
  where they are, and only new ones go to the new folder. (Not yet built.)
- P56 [owner 2026-12-30, #226] When the chosen folder cannot be reached, a recording is refused in
  a sentence naming the folder, before anything is recorded. Frame Job never falls back to the
  default folder on its own. (Not yet built.)
- P57 [owner 2026-12-30, #690] An HDR picture on screen is tone-mapped to SDR in the recording.
  (Not yet built: today it is recorded blown out to white.)
- P15 [agent, roadmap-03 ADR] A screen movie is a QuickTime `.mov`, HEVC where the Mac offers it,
  else H.264. Nominal (points) records the point size and Best (pixels) every pixel; an odd
  dimension is rounded up to even.
- P16 [measured, recording.md "The canvas takes the recorder's RATE"] Rate is a ceiling. macOS
  delivers a frame only when the screen changes, so a still screen gives a file with a low,
  fractional rate (24.981 fps was measured). A new project takes the panel's Rate as its frame
  rate, and the media keeps the file's.
- P17 [measured, roadmap-03 ADR] Where the picture stops changing before the sound ends, the last
  frame is held to the end of the clip, never black.
- P18 [agent, recording.md "Include Frame Job windows"] A display recording leaves Frame Job's own
  windows out unless Include Frame Job windows is ticked (the tool's `include_framejob_windows`),
  which also puts them in the window picker. The recorder panel is never in the picture, and Frame
  Job's own sound is never in the file, so the timeline can play during a recording.
- P19 [measured, recording.md "two FILES"] System audio is the movie's one stereo track. The
  microphone is never in the movie: it is a second file beside it, named with ` (Microphone)`,
  because the two recorded as one track were a sum that clipped and could not be separated.
- P20 [measured, recording.md "two FILES"] The microphone lands as its own clip on a new back track
  named Microphone, placed by the offset measured between the two starts, for each stretch
  separately. When the voice began before its clip could, the clip's head is trimmed; it is never
  placed late.
- P21 [agent, roadmap-03 ADR] A microphone that stops or fails never fails a screen recording: the
  picture lands, and the note (the tool's `mic_problem`) says why.

While it records
- P22 [owner asked date not recorded, roadmap-03 ADR] Once a display or window recording starts,
  the panel leaves the screen and a menu-bar item is the recording's controls: a coral ● and the
  elapsed time with Pause Recording and Stop Recording, then ❚❚, the time held still, Resume
  Recording and Stop Recording.
- P23 [agent, recording.md "The recorder panel goes away"] The panel comes back after the landing
  only if it was on screen when the recording began and there is a note to show. A recording that
  lands cleanly leaves it away until ⌥⌘N.
- P24 [agent, #98] The menu-bar item keeps one width while the seconds tick and at a pause. File ▸
  Pause Recording (Resume Recording while paused) is a second door, with no key, enabled only
  while a recording runs or is paused.
- P25 [agent, #478] While a recording starts, runs or is paused, File ▸ New Recording… reads Stop
  Recording and ⌥⌘N stops it, but only while Frame Job is in front; the menu-bar item is the stop
  from anywhere else.
- P26 [agent, roadmap-03 ADR] Quit during a recording does not quit. It puts the recording's
  controls in front: the menu-bar item's menu when the panel is hidden, else the panel.
- P27 [inferred] A stop from macOS's own screen-recording indicator, and a display that sleeps or
  goes away, keep what was captured and land it, with a note saying which.
- P28 [inferred] A pause that cannot be made beeps and the recording carries on. A resume that
  fails leaves the recording paused with the reason in the note, and nothing recorded is lost.

Pauses
- P29 [measured, recording.md "A paused recording is a SEQUENCE"] A pause ends the file and a
  resume starts a new one, so a paused recording is several stretches, each named by its own start
  time and carrying its own microphone file. The paused time is in no file.
- P30 [agent, roadmap-03 ADR] The stretches land touching on one track, all on the front track or
  all on a new one, with no transition between them. At an uneven frame rate a gap of less than a
  frame can remain; they never overlap.

Landing
- P31 [agent, recording.md "ordinary media"] A recording lands without a question and is ordinary
  media from then on: every edit, effect and export treats it as any imported file (X4).
- P32 [agent, roadmap-03 ADR] In an open project it lands at the playhead of whatever is open
  there, a nest included: the picture on the front track when all of it fits, else all of it on a
  new track in front of everything. A picture is never split across two tracks.
- P33 [agent, recording.md "Undo of Add Recording"] Everything that lands in an open project is
  one undo step, Add Recording, and undoing it leaves the files on disk. In a new project the
  first picture is the project and has no step; whatever came with it is one step (Add
  Microphone, Add Recording Segments and the others `recording/where-it-lands` lists).
- P34 [agent, roadmap-03 ADR] The pictures and their microphones land together or not at all: when
  a track they need cannot be added (64 tracks), nothing lands and the note names every file on
  disk. A file too short to make a clip lands in the Media tab, with a note.
- P35 [inferred] If a drag is under way in the chosen project when the recording ends, the landing
  waits for it, up to 20 s at the panel, then says "The recording was saved at … but could not be
  added: A drag was still in progress after 20 s." A tool's landing waits with no limit.
- P36 [agent, #97] A stretch whose movie will not read is left out and named with the files it
  kept, and the others land. Only a recording with no readable movie at all fails, naming every
  file, even when a microphone file reads.
- P37 [agent, #181] A left-out stretch's readable microphone lands without its picture, on the
  Microphone track in the slot the picture would have had, and the next picture starts after it.

A voice-over
- P38 [owner 2026-10-02, #99] A voice-over is the Source row Microphone Only: the microphone alone
  through the same panel, countdown, menu-bar item, pause and stop. The panel stays up while it
  records, its rows locked and its meter live, Record reading Stop with Pause beside it.
- P39 [owner 2026-10-02, #99] In an open project a voice-over's files land touching, from the
  playhead, on one new back track named Microphone, as one step, Add Recording; never on an
  existing track. As a new project the first file is the project, 1920×1080 at Rate.
- P40 [agent, recording.md "A voice-over is a recording with no picture"] Each stretch is
  `Voice-over <date> at <time>.m4a`. Screen Recording is neither checked nor asked for. A
  microphone that stops on its own ends the voice-over; what it wrote lands and the note says so.

When it lands
- P41 [agent, AU-68] The panel's "when it lands" boxes never change the landing. Each runs its
  command afterwards as its own undo step, in the fixed order Remove Background, Enhance Voice,
  Auto Zoom, Add Shortcut Overlays, Speed Up Typing (CU-100, CU-101), so undo takes them off one
  at a time and keeps the recording.
- P42 [owner 2026-11-01, CU-102] The panel starts with Zoom in on clicks on, Show shortcuts on
  (it does nothing until Record shortcuts is ticked) and Speed up typing off.
- P43 [agent, AU-69] Enhance the microphone when it lands is off by default and live only with a
  microphone chosen, so a recording lands as recorded unless asked.
- P44 [owner asked 2026-12-05, CU-140] A menu beside Zoom in on clicks sets how far it zooms in:
  125%, 150%, 175%, 200%, 250%, 300% or 400%, starting at 200% and remembered on its own. It
  neither reads nor changes the Auto Zoom sheet's Zoom.
- P45 [agent, CU-101] At the panel each step uses what its own menu command would use. It waits,
  up to 5 minutes, while the project is busy (a drag, a sheet, a different nest open; #458) or
  its analysis is not ready, then says at the inspector's foot why it did not run: no beep, no
  sheet, no question. A step with nothing to do says nothing.
- P46 [agent, CU-101] The panel never applies a speed-up that would leave a clip silent above ×12,
  because it cannot ask first; the inspector's foot says so.
- P52 [owner asked 2026-12-28, #791] Speed up typing's step is tried on the whole project first, a recording landed
  inside a nest included: one the project's 4,096 clips have no room for is not applied, and the
  inspector's foot says so in place of an alert.
- P53 [owner asked 2026-12-28, #760] Show shortcuts' step is tried the same way, and on a canvas or nest over 8,192
  px a side: refused at the inspector's foot before the keys template is copied into the project.

An agent
- P47 [agent, roadmap-03 ADR] `record_screen` records for `seconds` of wall-clock time with no
  panel and no countdown, lands the recording as the panel does, and answers once it has landed.
  A `project` that names nothing open is refused, never turned into a new project.
- P48 [inferred] `seconds` runs 1 to 600. An argument the chosen `source` cannot use is refused by
  name and nothing is recorded. `path` names another folder, and `place: false` lands the files
  in the Media tab with no clip; the panel can do neither.
- P49 [agent, CU-102] An agent's when-it-lands steps are all off unless asked, Zoom in on clicks
  included, and each needs `place: true`. They run at the tools' own defaults (Enhance Voice at
  −16 LUFS, AU-68), never at what a sheet remembers, and a speed-up past ×12 is applied and
  reported (CU-101).
- P50 [agent, recording.md "File ▸ Pause Recording"] A person can pause, resume or stop an agent's
  recording from the menu-bar item or the File menu. The agent's `seconds` keep running through a
  pause, and its answer lists each stretch and counts the pauses.
- P51 [agent, AI-7] The Assistant cannot call `record_screen`: recording stays with a person at
  the Record button, or an agent connected from outside.
- P58 [owner 2026-12-30, #745] When a microphone stops on its own during a screen recording and its
  file is whole, the shortened voice lands, with a note saying it stopped early. (Accepted as
  recommended; not yet built.)

## Accepted limits
- L1 [agent, recording.md "A press of Record asks"] Frame Job never forgets that it has asked for
  Screen Recording, so after the permission is reset a press opens the pane instead of prompting.
- L2 [agent, roadmap-03 ADR] Past 9:59:59 the menu-bar item's label is wider than the item was
  sized for; the recording carries on.
- L3 [agent, roadmap-03 ADR] The countdown's meter holds its last level for the 0.1 to 0.2 s in
  which the recording arms.
- L4 [agent, roadmap-03 ADR] A Bluetooth output gives the system-audio track digital silence, and
  a Bluetooth input makes the microphone lag the picture (about 0.7 s on AirPods Max, #57).
- L5 [agent, roadmap-03 ADR] A pause within about 10 ms of a resume can close an empty file (that
  stretch is left out and named), and a microphone upset by a device's profile switch, AirPods on
  first use, fails every later stretch's microphone file.
- L6 [inferred] Frame Job cannot see macOS's recurring "keep recording the screen?" alert. A
  recording waiting behind it looks like one that will not start, and ends in P13's 20 s message.

## Not wanted
- N1 [owner 2026-10-11, PR-8] 10-bit screen recording: macOS's recording output has no depth
  setting, and its only 10-bit route is HDR10 PQ, which Frame Job would tone-map on import.
- N2 [agent, recording.md "The file lives in"] Recording into the project package or a temporary
  folder: an untitled project has no package, and a recording is original footage, not a cache.
- N3 [agent, recording.md "Undo of Add Recording"] An undo that deletes the recorded files: it
  would be the only destructive undo in Frame Job.
- N4 [measured, recording.md "two FILES"] The microphone and the system audio in one track: their
  sum clipped (peak 1.218) and a cutter cannot pull them apart afterwards.
- N5 [agent, recording.md "A voice-over is a recording with no picture"] A separate File ▸ New
  Voice-over… command or `record_voice_over` tool: a second door for what is one Source row.
- N6 [agent, recording.md "File ▸ Pause Recording"] A tool for an agent to pause or resume: a
  pause is the recorder's state and a person's act, not a project edit (the stated exception to
  X3).
- N7 [agent, roadmap-03 ADR] Trimming the countdown, joining a paused recording's files, or any
  other processing of what was captured.
- N8 [agent, AU-68] Enhance Voice or any other clean-up as part of the landing itself: it would
  hold the files, the note and the answer behind analysis that can fail.
- N9 [owner 2026-12-30, #690] HDR screen recording. HDR is wanted for video in general (what is
  imported, edited and exported), not from the recorder.

## Deferred
- D1 [agent, CJ-4] A global shortcut to stop a recording from another application. Road map 3 left
  it out because it needs a permission of its own; CJ-4 says that reason no longer rules it out
  and that it is filed as a candidate. It waits on being asked for.

## Open
- Intent: no record holds the owner's words on who records with Frame Job and how it must feel.
  Best reading: someone making a screencast or narrating an edit, who presses Record and gets the
  result on the timeline with no question, and who never loses a second that was captured. Is
  that right?
- No record for what a person meets first: Record Into and its follow-the-front rule (P5), the
  3, 2, 1 countdown (P11), the 20 s limits (P13, P35), one recording at a time (P13) and the
  tool's 1 to 600 s (P48) are stated only by the pages.
- The date of the owner's ask behind the menu-bar item (P22) is not recorded; the ADR says only
  that R2 (2026-09-12) moved the controls there "at the user's request".
- Two pages disagree about a microphone that stops on its own during a screen recording.
  `recording/system-audio-and-microphone` says that stretch's microphone file is not added;
  `recording/when-a-recording-stops` says it is added when it reads. P58 chooses the second;
  today such a file can land shortened with no note at all, against P21 (#745).
- `recording/system-audio-and-microphone` says the microphone's alignment is "exact to half a
  frame". No record measures that; `recording.md` promises only the measured offset of P20, and
  #370 gives a reason to doubt it by more than a frame.
- The ADR and the tool's page differ on `record_screen`'s order. The ADR says the caller's own
  mistakes come first, then the permissions; `mcp/record-screen` (and `recording.md`'s voice-over
  bullet) check a `project` that names nothing open after Microphone and Input Monitoring.
- The ADR predates later decisions: its "panel orders out for every source" is amended for
  Microphone Only (#99) and Camera (CAM-5), and its "rejected" camera recording and callouts are
  in since CAM-1 (`camera-recording.md`) and CJ-1.
- CJ-4 says the global stop shortcut (D1) was filed as a candidate; no issue for it was found.
- The agent's defaults differ from the panel's by an agent's rule, not the owner's: Zoom in on
  clicks is on for a person (P42) and off for an agent (P49). Was that asked?
- REC-1 to REC-11 and REC-20 in `docs/manual-checks.md` (the prompts, the picker, the menu-bar
  item, a real voice-over; #55 was closed into that list): no record says a person has run them.
