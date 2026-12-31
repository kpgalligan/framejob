# Split at Shot Changes

Covers: Split at Shot Changes
Decision records: `designs/spec/11-decisions/creator-jobs-2.md` (CJ-28, CJ-29, and the sentence
above them that holds the owner's answer), `creator-jobs-1b.md` (CJ-24, the detector; CJ-20, CJ-21
and CJ-25 for the cache, its 30 s saves and the 60 s wait), `deepening-5.md` (#427 (e)),
`deepening-8.md` (#791); spec §7.9j (the tool); `designs/creator-jobs.md`, "CJ2b" and its record
(the road map is still open, so there is no ADR); #700's comment of 2026-12-30; issues #428, #862
and #866 (the owner's answers of 2026-12-30).

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for") has one clip
that already has cuts in it, such as a finished edit, a download or a stream recording, and wants
one clip per shot without finding each cut by hand (`editing/split-at-shot-changes`; road map
CJ2b). The road map gives two more reasons: it serves the flattened clips Follow Subject and Make
Vertical Version meet, and it proved on-device analysis end to end (CJ2b's question for the owner).
How good the cuts must be on real footage, and what the person does with the pieces next, are not
recorded; see Open.

## Promises
- P1 [owner 2026-11-01, CJ-29] Frame Job has Split at Shot Changes as a command of its own, the
  first to plan an edit from on-device analysis. (The owner's yes to the road map's question, taken
  as recommended: listed as accepted unless the owner objected, and they did not.)
- P2 [agent, CJ-29] Clip ▸ Split at Shot Changes cuts each selected clip that shows a video file's
  picture at every hard cut inside the part of the file it plays. Anything else selected is left
  alone: text, an image, a freeze frame, sound, a nest, a clip with its picture off.
- P3 [agent, CJ-29] The menu item is off until a selected clip qualifies. With no hard cut inside
  any of them Frame Job beeps, nothing changes and no undo step is made.
- P4 [agent, CJ-29] All the cuts are one undo step, "Split at Shot Changes". Each is an ordinary
  split: the first piece keeps the clip's id, and actions, word timings and graphics divide as
  Split divides them.
- P5 [agent, CJ-29] Each cut lands on the project's frame grid, worked out through the clip's
  speed, speed ramp and reversal. A cut within one frame of either end of a clip is not made, so no
  one-frame piece is left at an edge.
- P6 [owner 2026-12-30, #866] Split at Shot Changes refuses a clip on a locked track, selected or
  named, with a sentence, and so does Split: "the rule wins: both refuse a locked clip and say
  why" (X14; accepted as recommended). (Not yet built: today a selected or named clip on a
  locked track is cut by both, CJ-29.)
- P20 [agent, CJ-29] A cut clip's linked sound is cut with it only when the sound's track is
  unlocked.
- P7 [agent, CJ-24] A hard cut is a change from one picture to another between two frames, found
  by comparing each frame's colours with the frames before it. It is a plain measurement with no
  machine learning, so the same footage always gives the same cuts; it runs on the Mac, needs no
  key and sends nothing.
- P8 [measured, CJ-24] On the test footage the detector found every cut (39 of 39 in a 40-clip
  export) and none in ten minutes of moving footage with no cut.
- P9 [agent, CJ-24] A gradual dissolve is not a cut. A single flash frame that returns to the same
  shot is not a cut. Of two cuts within 12 frames of each other in the file, only the stronger is
  found.
- P10 [agent, CJ-29] Only the parts of a file the clips play are read, never a stretch between
  them that no clip uses. What is found is kept per file in the project's cache, so a second split
  of the same footage lands at once.
- P11 [agent, CJ-28] When the footage has not been read yet, the Analyzing sheet shows one row per
  file (Waiting, then a percentage with a bar, then Done). Editing commands are off while it is up,
  and the split lands as soon as every file is done. (Its delay of about a second is
  `make-vertical-version.md` P35, the owner's answer on #700, not yet built.)
- P12 [agent, CJ-28] Stop closes the sheet and changes nothing. What was found so far stays in the
  cache, saved about every 30 s (CJ-21), so a long file does not start from nothing next time.
- P13 [agent, CJ-29] If the project or the open nest changes while the sheet is up, nothing is
  split: a beep, and at the inspector's foot "the project changed while Split at Shot Changes was
  analyzing, so nothing was split. Choose Split at Shot Changes again." The sheet does not follow
  the edit (X10; see Open).
- P14 [agent, CJ-29] If the splits would pass the project's 4,096 clips (`projects.md` P9), nothing
  is split: "Split at Shot Changes would add N clips — each split counted with the linked clip it
  also cuts — more than this project has room for: M more clip(s) would fit, out of 4096." The
  count is the whole project's, also when a nest is open (#791).
- P15 [agent, #427] One cut that would leave a piece too short for its transition refuses the
  whole command, nothing split, at the inspector's foot and as the tool's error: "Split at Shot
  Changes was refused at split: " and then the rule's sentence. (The rule is `transitions.md` P20.)
- P16 [inferred] A file that is missing or cannot be read stops the command before the sheet
  opens. A failed analysis names the file and the reason ("The shots analysis of “interview.mov”
  failed: …"). An analysis no longer in the cache says to choose the command again. Each beeps,
  puts its sentence at the inspector's foot and splits nothing.
- P17 [agent, CJ-29] `split_at_shots` is the same command for an agent. Given `clips`, it cuts
  those that qualify and lists the rest under `skipped`. Without, it takes every qualifying clip
  on an unlocked track of the open timeline, so a clip on a locked track is cut only when named
  (until P6 is built).
- P18 [agent, spec §7.9j] The tool shows no sheet. It waits at most 60 s for the cuts (CJ-25's
  bound); past that it refuses with nothing split, keeps what was found, and a second call carries
  on. It answers `cuts`, `added`, `skipped` and `cached`.
- P19 [agent, CJ-29] With no cut inside any clip the tool answers `added: 0` with a note and makes
  no undo step. A project that changed while it waited is refused: "… so nothing was split. Call
  split_at_shots again."

## Accepted limits
- L1 [measured, CJ-24] A dissolve between flat-coloured pictures (slides, title cards, test
  patterns) can be found as one cut: the test dissolve between two patterns was (#428).
- L2 [measured, CJ-24] After a flash, the frame that returns to the shot can be found as a cut when
  the frames either side of the flash differ in the flash's own colours; the flash rule is exact
  only when the flash shares no colour with the shot (#428).
- L3 [inferred] Two shots with very similar colours can be missed, because the comparison looks at
  colour and not at what is in the frame.
- L4 [owner 2026-12-30, #862] The Analyzing sheet does not follow an edit made under it (X10): the
  command refuses and asks to be chosen again (the P13 line). Accepted as a limit, as the owner
  accepted for Synchronize Audio and Enhance Voice.
- L5 [owner 2026-12-30, #428] The two weaknesses in L1 and L2 are accepted as known limits
  (accepted as recommended). The flash limit goes on the docs page, and both are looked at again
  after a real video with a dissolve has been run through the command (JOB-2).

## Not wanted
- N1 [measured, CJ-24] A brightness histogram as the picture's signature: it also found every cut,
  but over a narrower band of thresholds (0.20–0.62 against 0.04–0.64), so the colour histogram
  was kept.

## Open
- Intent: how good the cuts must be on real footage, and what the person does next (delete shots,
  reorder them, reframe each), are in no record. Best reading: a first pass that saves finding
  cuts by hand, checked by eye afterwards. Is that right?
- Core timeline edits, the entry that holds plain Split, has no brief yet, so the owner's answer
  on a locked clip is recorded for Split only in the P6 line here and on #866. That brief takes
  the line when it is written. Whether a selection that mixes locked and unlocked clips is
  refused whole is for #866's fix.
- CJ-24's spike ran without the owner's talking-head sample (S-TH1, still owed), and no record
  says JOB-2 (a finished video of the owner's own, with a dissolve) has been run by a person.
- `editing/split-at-shot-changes` leaves out L2, though CJ-24 says its measured limits are stated
  to the reader; the page says only that a single flash frame is not a cut. The sentence is owed
  (the L5 line), and #428 closes as a recorded limit once the page has it.
- Two lines are on a page and in no record: similar colours missed (the L3 line) and the three
  refusals of the P16 line.
- The tool's refusal when no clip qualifies ("None of clips is a media clip showing a moving
  picture, so there are no shot changes to find.", or "No clip on an unlocked track is …") is in
  the app and in no record or page, and its first form is missing a word.
- The command has no settings: no sensitivity and no shortest shot. No record says one was
  considered. Would the owner want either?
- The Analyzing sheet (the P11 and P12 lines) is shared with Follow Subject, Make Vertical Version
  and Switch by Speaker, and On-device media analysis has no brief yet. Those lines, and #700's,
  belong there once it has one.
- #699: after a split, a piece's filmstrip can open or close on a tile of the neighbouring shot.
  The filmstrip's one tile per second is `timeline.md` P4, and the owner's answer of 2026-12-30
  is its D1.
