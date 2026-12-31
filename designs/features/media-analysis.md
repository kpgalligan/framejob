# On-device media analysis

Covers: On-device media analysis
Decision records: `designs/spec/11-decisions/creator-jobs-1b.md` (CJ-20..CJ-27, with #435),
`creator-jobs-2.md` (CJ-28), `creator-jobs-4b.md` (CJ-30..CJ-35), `creator-jobs-7.md`
(FC-30..FC-34, VR-11, VR-14, VR-15), `creator-jobs-3.md` (CO-4, CO-6), `creator-jobs-3b.md`
(CO-14), `creator-jobs.md` (CJ-3), `silence.md` (unnumbered bullets, cited ¶3, and S1-23),
`audio.md` (AU-10), `audio-sync-2.md` (SY-11, SY-17), `deepening-4.md` (#367), `deepening-7.md`
(#736); issues #700 and #428 (the owner's answers of 2026-12-30); no ADR (road map "creator-jobs"
is open, `designs/creator-jobs.md`)

## Intent
Frame Job works out on the Mac what its commands and an agent need to know about a file: where the
cuts fall, who is in frame, when someone is talking (`projects/media-analysis`). It is the
groundwork for the editing work a person who "is not an editor" wants done for them (MAP.md, the
owner, 2026-12-29). It needs no key and sends nothing (CJ-3), runs when something asks, and is kept
per file so no stretch is read twice (CJ-20, CJ-22). How it must feel while it runs, and how long a
wait is acceptable, are in no record; see Open.

## Promises

*What is found, and when*
- P1 [agent, CJ-3] Every analysis here runs on the Mac, with no upload, no network request and no
  key. X7 with no cloud arm at all: none of its controls or tools is ever disabled for a missing
  key.
- P2 [agent, CJ-20] A file's picture is never analysed at import. Shots, faces, people, salient
  regions and masks are made when a command, a cut-out clip or an agent asks for them.
- P3 [agent, CJ-20] What is found is a cache, never part of the project: a command reads it and
  writes ordinary edits (X4), and nothing drawn or exported reads it, a cut-out's masks aside
  (`remove-background.md`).
- P4 [owner 2026-11-01, FC-32] The sound pass (sound events) is not run at import. In the owner's
  words it "runs when Find Clips needs it".
- P5 [agent, FC-32] Find Clips is not built (D2), so today only `get_media_analysis` asks for
  sound events. No menu or pane uses them, and no reading of them is shown as a score.

*Only what is needed, and never twice*
- P6 [agent, CJ-22] Only the part asked for is read, and a part already analysed is never read
  again: a second request over the same footage answers at once. Two analyses of one file add
  together; neither replaces the other. Which part each command asks for is its own brief's
  (`follow-subject.md` P6).
- P7 [agent, CJ-22] Results are kept per file, not per clip, in the package's `cache/analysis/`.
  Every clip of a file shares them, at any speed, ramp or reversal, and they go where the package
  goes. What a project made from this one starts with is CJ-51's (`new-project-from-range.md` P18).
- P8 [agent, CJ-22] A result counts only for the file it was made from, known by its size,
  modification time and length and never by its path. A changed file, or a relink to a different
  one, is analysed again the next time something asks; an unchanged file is not.
- P9 [agent, CJ-22] A result also records the macOS build, Frame Job's version of that kind and,
  for a picture kind, the picture as the file's colour settings show it. After a macOS update, on a
  Mac with another build, or after `set_media_color`, it is made again at the next ask. Sound
  events ignore the colour settings (FC-31).
- P10 [agent, CJ-22] A box is answered 0 to 1 from the top-left of the picture the right way up,
  with the picture's upright size; a time is the file's own, played forwards.

*While it runs*
- P11 [measured, CJ-21] Picture analysis runs one job at a time across every open project, at low
  priority, and the person keeps working. It does not pause for playback: 593 of 600 preview
  frames were composed beside a ten-minute shots job against 598 idle, a drop of 0.84 %.
- P12 [agent, CJ-21] Sound analysis has its own queue, so a sound job never waits behind a picture
  job, and one of each can run together.
- P13 [agent, CJ-21] A job keeps what it has found at the end of each stretch it reads and after
  every 30 s. A job nothing wants any more (its sheet stopped, its call past its wait, its project
  closed) is dropped if it has not started and cancelled if it has.
- P14 [agent, #435] A cancelled job first keeps what it had found, so the next request carries on
  from there. One cancelled before its first frame keeps nothing.

*The Analyzing sheet*
- P15 [agent, CJ-28] A menu command whose analysis is not all in the cache shows the Analyzing
  sheet: a hint that begins with the command's name and ends "Nothing changes until it is found;
  Stop leaves everything as it is.", and one row per file with a bar and "Waiting", then "NN %",
  then "Done". With everything cached there is no sheet and the command goes straight ahead.
- P16 [owner 2026-12-30, #700] The sheet's showing is delayed by about a second, so short work
  shows no sheet (accepted as recommended). (Not yet built.)
- P40 [owner 2026-12-30, #700] The delay is exactly one second, and a sheet that does show has no
  minimum time on screen unless a flash is still seen (accepted as recommended). (Not yet
  built.)
- P17 [agent, CJ-28] Stop, or Escape, only closes the sheet: no edit is made and what was found
  stays. When every row is done the sheet closes itself and the command carries on. While it is
  up every editor action is off.
- P18 [agent, CJ-28] At the first failure the sheet closes and the command makes no edit. The
  sentence a person then reads, naming the kind, the file and the reason, is the command's
  (`follow-subject.md` P19, `switch-by-speaker.md` P47).
- P19 [inferred] Minimising the window stops the work. When the window comes back the sheet starts
  again on whatever had not finished.
- P20 [agent, CO-6] Masks never show this sheet: the person goes on editing, and the Clip tab's
  Background section says where the masks stand (`remove-background.md` P13).

*What each kind finds*
- P21 [measured, CJ-24] Shots are the hard cuts, found by comparing each frame's colours with the
  frames before it, with no machine learning. On the test export every one of 39 cuts was found,
  with no false cut in ten minutes of footage that has none. A gradual dissolve between
  photographs is not a cut, and a single flash frame that returns to the shot is not one.
- P22 [measured, CJ-30] Faces are looked for ten times a second of the file's own time, on a
  picture read at 720 px on its long side. Each face has a box, a confidence, its roll and yaw,
  and its mouth's gap and width. A face an eighth of the frame's height was found in every one of
  600 samples.
- P23 [agent, CJ-31] No identity is kept. A sample's faces are listed left to right, then top to
  bottom; no face is named, linked to the next sample or compared across files. Following someone
  is the reading command's work (`follow-subject.md` P5).
- P24 [measured, FC-30] Sound events score six kinds of sound from 0 to 1 (laughter, applause,
  cheering, crowd, music and speech) in windows 1.5 s long that start every 0.75 s, over the
  file's first sound track.
- P25 [agent, FC-33] Sound events are refused for a clip that plays in reverse ("… its sound plays
  backwards.") and for a file with no sound ("Media M has no sound, so it has no sound_events to
  find."). A file with sound and no picture is accepted. A window that runs past the end of the
  sound answers null.
- P26 [agent, CO-14] Masks are read as runs of frames, each saying whether a subject was found,
  with the mask's size. No tool answers a mask's pixels. People and salient regions are
  `follow-subject.md` P3 and P4, and how masks are made is `remove-background.md`'s.

*For an agent*
- P27 [agent, CJ-25] `get_media_analysis` reads any kind (`shots`, `masks`, `faces`, `subjects`,
  `sound_events`) for a whole file or for the part one clip plays, making what is missing and
  reusing what is kept. It edits nothing, makes no undo step and shows no sheet.
- P28 [agent, CJ-25] With `clip`, the window defaults to and is held inside the part the clip
  plays, and every row also carries its time in the clip and on the timeline, through the clip's
  speed, ramp and reversal. `from` and `to` are file times and are not snapped.
- P29 [agent, CJ-25] Every answer says whether it came from the cache alone (`cached`), what the
  result was made with (`stamp`) and, when the call ran a job, when it queued, started and ended.
- P30 [agent, CJ-34] A fraction is rounded to 4 decimals in the answer only; what is kept is not
  rounded.
- P31 [agent, CJ-25] Past the 60 s a call waits (`agent-access.md` P29) the call is refused
  naming the seconds of the window it covered and "call again to continue". What it covered is
  kept.
- P32 [agent, CJ-25] An answer over 512 KiB is refused naming the largest `to` that fits from the
  `from` given, so a long file is read in windows.
- P33 [measured, CJ-34] One answer holds about 296 s of faces with one face in frame, 236 s with
  `clip`, and less with more faces; subjects hold about 294 s and 235 s (VR-14).
- P34 [agent, CJ-25] It refuses, in this order: both or neither of `media` and `clip`; an unknown
  id; a clip that is not a media clip, or a picture kind asked of a file with no moving picture;
  a missing file; a `to` not after `from`; the wait; the size.

*What is built when a file arrives*
- P35 [agent, silence.md ¶3] Voice detection is not on demand. It is made when a file arrives,
  with the file's filmstrip, waveform, loudness record (AU-10) and sound-matching features
  (SY-11), in the background, per file, and once for an unchanged file. What reads it is each
  command's brief (`remove-silences.md` P3).
- P36 [measured, #367] At most two files' sound is read at a time, in the order the files came.
  Twenty 250 s files imported at once had kept a speed ramp's sound from ever being rendered.
- P37 [agent, AU-10] A waveform or loudness pass that publishes nothing is tried again in the
  session after 2 s and then 10 s, and voice detection and the sound-matching features once more
  with it (SY-17).
- P38 [inferred] Until one of these is ready, a control that needs it waits or reads "measuring…",
  and a command that needs it says the file is still being analyzed and to try again in a moment.
  Each command's own sentence is its brief's.
- P39 [owner asked 2026-12-25, #736] When the last retry could not read a file's sound, everything
  that said to try again in a moment says its sound could not be read instead, and an export
  waiting for a gate's, a leveler's or a de-esser's level fails at once, naming the clip
  (`remove-silences.md` P8, `speed-up-typing.md` P19).

## Accepted limits
- L1 [measured, CJ-24] A dissolve between flat-coloured pictures (slides, title cards, test
  patterns) can be answered as one cut: it peaked at 1.04 against a threshold of 0.34. A flash
  whose two sides differ in the flash's colour bin can leave the frame after it answered as a cut
  (#428).
- L2 [measured, FC-30] Every sound-event group is weak. No labelled recording of laughter,
  applause, cheering or music exists yet, so no threshold is chosen and no false-call rate is
  measured; each group answers `first_class: false` with a null threshold.
- L3 [measured, FC-30] Sound-event values move in the third decimal when the Mac is busy (by up to
  0.0026 at this window), so two runs over one file are not bit for bit the same.
- L4 [measured, CJ-30] Faces and subjects were chosen on synthetic fixtures; no log or HLG sample
  was measured. The one run on the owner's recording found a face in 598 of 600 samples.
- L5 [owner 2026-12-30, #428] The two weaknesses in L1 are accepted as known limits, looked at
  again after a real video with a dissolve has been run (accepted as recommended;
  `split-at-shot-changes.md` L5).

## Not wanted
- N1 [measured, CJ-21] Pausing picture analysis while a preview plays: the drop was 0.84 % with a
  shots job and 0.0 % with a faces or a subjects job (CJ-35, VR-15), under the 2 % that would
  have added it.
- N2 [measured, CJ-21] Two picture jobs at once: two jobs on a converted HLG file reached only
  1.05× the speed of one.
- N3 [measured, CJ-30] A separate analysis of mouths: the mouth's measures cost 0.38× of finding
  the faces, so they stay in `faces`.

## Deferred
- D1 [agent, FC-30] Thresholds for sound events, and so a group that is more than a hint: they
  wait on the labelled recordings the road map lists as owed (S-EV, S-TH1, S-ST1, S-MU).
- D2 [agent, FC-32] A command that reads sound events (Find Clips, road map "creator-jobs" FC4):
  not built; #455 is a second candidate reader.
- D3 [agent, CJ-30] Faces and subjects measured on camera log and HLG files: owed with the
  recordings S-TH2 to S-TH4.

## Open
- Intent: who waits on an analysis, how it must feel and how long a wait is acceptable are in no
  record. A session note of 2026-11-01 says the creator jobs "should run on-device and with no
  credits"; it is not in a repo document, and it is an agent's summary. Is the reading in Intent
  right?
- #700's answers give one second and no minimum time on screen. Not asked: whether the editor's
  actions are off during the unseen second.
- The minimise line (P19 under Promises) is on the page and in the code and in no decision
  record. CJ-28 names only Stop, landing, failure and the window closing.
- `projects/media-analysis` says consolidating a package keeps its caches; CJ-22 says "relink,
  consolidate and `set_media_color` therefore invalidate". Which is the rule for a file that
  Consolidate copies whole, and for one it shortens?
- The page says "A single flash frame isn't a cut" with no limit; CJ-24 and #428 say that holds
  only when the flash shares no colour bin with the shot. The owner's answer on #428 has the
  flash limit added to the docs page.
- CJ-28 says one row per file; VR-29 (d) gives Follow Subject and Make Vertical Version one row
  per file and kind. CJ-28's text was never amended for it.
- Nobody asked the owner about the numbers a person or an agent meets here: one picture job at a
  time, the 30 s between saves of a running job, the 512 KiB answer and the 2 s and 10 s retries.
  The 60 s wait is `agent-access.md`'s.
- A macOS update makes every picture analysis and every sound event again (P9 under Promises).
  That cost is recorded as a rule and never as a limit someone accepted.
- The map: the page also holds what is built when a file arrives (filmstrips, waveforms, loudness,
  sound-matching features), which this entry's sentence does not name and no other brief holds.
  Do they belong here, or to "Media import and the Media tab"?
- `docs/manual-checks.md` has a person watch the Analyzing sheet inside Split at Shot Changes' and
  Switch by Speaker's rows; no row is this feature's own, and no record says either was run.
