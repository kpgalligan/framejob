# Synchronize Audio

Covers: Synchronize Audio
Decision records: `designs/spec/11-decisions/audio-sync.md` (SY-1..SY-10), `audio-sync-2.md`
(SY-11..SY-22), `audio-sync-2b.md` (SY-28..SY-30; its SY-23..SY-27 are the export's offsets),
`audio-sync-3.md` (SY-31..SY-34; its SY-35..SY-42 are the export's residue and Keep pitch),
`speed-ramps-2.md` (SR-20), `speed-ramps-3.md` (SR-28), `deepening-7.md` (#737, #738);
`designs/adr/audio-sync.md` (rounds 1 to 3 and the clean-up)

## Intent
Someone who records sound apart from the camera (the owner's own plan, 2026-10-15: "a separate
audio track synced to video", ADR audio-sync) selects the clips and has Frame Job line them up by
what they heard, clock drift over a long take included, with no clap, slate or timecode. MAP.md's
reader publishes video, is not an editor and wants the tool to do the editing work; this is one
such job in one command. The bar the records hold it to: a clip moves only on a match Frame Job
can stand behind, and "Unrelated clips are never moved silently" (the owner, SY-18). Whether
several cameras are part of the intent, and how it must feel, are not recorded; see Open.

## Promises
- P1 [agent, SY-1] Clip ▸ Synchronize Audio and `sync_audio` line up two or more clips by their
  sound: one clip, the anchor, stays, and every other clip moves along its own track. The whole
  command is one undo step, "Synchronize Audio".
- P2 [owner 2026-10-15, ADR audio-sync] The clip with a picture stays and the sound moves to it: a
  camera clip holds still and a separate recorder is lined up to it.
- P3 [agent, SY-2] With no anchor named, it is the earliest start among the clips with pictures
  (all of them when none has), then the rearmost track, then the lowest id. Only `sync_audio` can
  name one (`anchor`, one of `clips`, refused by name otherwise); the menu always takes the rule.
- P4 [agent, SY-1] All or nothing: when any clip cannot be matched or placed, nothing moves, and
  every reason is named at once, in the tool's error, or at the inspector's foot after a beep.
- P5 [agent, SY-1] Clips already in sync make no undo step: the menu beeps and the tool answers
  `moved: false` and "already in sync". A second run on the same clips ends this way, a clip whose
  drift was corrected included (SY-9).
- P6 [inferred] The menu item is available when at least two selected clips play sound and are not
  nests. Anything else in the selection is left out without a message.
- P7 [agent, SY-4] `sync_audio` refuses by name what the menu leaves out: an id that is not a clip,
  a nest, a clip that plays no sound, and fewer than two clips. It takes no `scope` and works on
  the timeline that is open (SY-1).
- P8 [agent, SY-4] Refused by name before anything is matched: two of the clips on one track, a
  reversed clip, a clip whose sound or speech analysis has not finished ("Try again in a moment"),
  and a file with under 2 s of sound ("too short to match", SY-12).
- P9 [agent, SY-9] A clip playing within 0.2% of ×1 is matched at its rate. Outside that it is
  refused: "plays at ×N; Synchronize Audio lines up clips playing at ×1 or within 0.2% of it."
- P10 [agent, SR-20] A clip with a speed ramp is refused, as mover or anchor, in the menu and the
  tool alike: "Synchronize Audio lines up clips playing at one rate."
- P11 [agent, SY-11] The match reads each file's sound as it was analysed after import, not the
  clip, so a clip's volume and effects make no difference to it.
- P12 [owner 2026-10-15, SY-17] When both stretches hold speech, only their speech is compared.
- P40 [agent, SY-17] That takes at least 2 s of speech in each stretch, as detected on the Mac;
  otherwise all the sound is compared. The tool's row says which (`matched_on`).
- P13 [owner 2026-10-15, SY-13] The parts the clips are trimmed to are searched first, and the
  whole files only after them.
- P41 [agent, SY-13] The trimmed parts are searched when both hold at least 2 s. The whole files
  are searched only when that chooses nothing and a clip is trimmed: where a person put the trims
  is evidence of what they mean to line up.
- P14 [agent, SY-18] A match is confident when its best candidate's confidence is at least 10 and
  1.5 above the next; it is applied straight away. It is weak when none is confident but the best
  peak within about 3 s of where the clip already sits has a confidence of at least 4.
- P15 [owner 2026-10-15, SY-18] A weak match is never applied silently: "Unrelated clips are never
  moved silently."
- P16 [owner 2026-10-15, SY-19] The menu asks: a Weak match question names the move, and a trim
  when there is one, with Apply and Cancel.
- P42 [agent, SY-19] It is one sheet that names each move of the command, and Apply is the
  default. Cancel changes nothing and makes no undo step; Apply makes every change of the command
  as one undo step.
- P17 [owner 2026-10-15, SY-19] `sync_audio` puts up no question (X3). A weak match moves nothing:
  the tool answers the candidate, and the match is applied only by a call with
  `accept_weak: true`.
- P43 [agent, SY-19] That answer is `moved: false` with `weak` and a note naming each move, not an
  error.
- P18 [agent, SY-19] An agent passes `accept_weak: true` only after the person has agreed to that
  move. The tool's description and the weak answer's note both say so.
- P19 [agent, SY-18] A weak match that would change nothing is not asked about. A weak match in
  the trimmed parts ends the search; the whole files are not then tried.
- P20 [owner 2026-10-15, SY-14] When nothing matches, the refusal names the offsets that were
  found.
- P44 [agent, SY-14] Each is named as the move it would make with its confidence, for each search
  that ran, with the rule a match needs. With no candidate at all the refusal ends "too little
  room to compare their sound."
- P21 [measured, SY-29] A match of either grade is used only when the two waveforms also line up
  there: a clear peak of at least 15 within 48 ms, over up to 30 s of the overlap. Otherwise the
  command is refused, saying the clips "are not one recording". Over 127 unrelated placements the
  check read at most 10.36, and at least 27.5 on every true match.
- P22 [agent, SY-29] When the waveforms cannot be checked (under 2 s of both there), the match is
  refused, never applied or offered. A match in the trimmed parts that fails the check does not
  fall back to the whole files.
- P23 [owner 2026-10-15, SY-16] A clip that would have to start before 0:00 loses that much off
  its head and starts at 0:00 in sync. Only the moving clip is trimmed, and only by what would
  fall before 0.
- P24 [agent, SY-16] The head trim is refused when under a frame of the clip would be left. The
  anchor is never moved or trimmed, and its speed never changes.
- P25 [agent, SY-4] Refused by name: a clip that would never play at the same time as the anchor
  once lined up, and a clip that would overlap another clip on its own track after the move.
- P26 [owner asked 2026-10-15, ADR audio-sync] Clock drift between the two recordings is
  corrected in the same command and the same undo step, not only measured.
- P27 [agent, SY-6] The correction plays the moved clip at a slightly different speed with Keep
  pitch off, so its pitch moves with it (at most 3.5 cents) and it gets slightly longer or
  shorter. A person is shown no drift figure, only the clip's speed; the tool's rows carry it.
- P28 [agent, SY-21] Drift is measured only when the clips overlap for at least 60 s and at least
  three windows across half of the overlap match. Otherwise it is left, with a sentence in the
  tool's `drift_note`.
- P29 [owner 2026-10-15, SY-8] A measured drift is corrected when it is at least 5 ms over the
  overlap and at least 3 times its own uncertainty. A smaller one is left.
- P45 [agent, SY-8] A drift left for being smaller is left with a sentence naming the test it
  failed.
- P30 [agent, SY-8] A correction never takes a clip more than 0.2% from ×1. A drift that would
  need more is left: "beyond the 0.2% Synchronize Audio corrects."
- P31 [agent, SR-28] A corrected clip's sound is rendered in the background: it is silent in the
  preview until the render lands, and again after each trim, split or rate change. An export waits.
- P32 [agent, SY-22] Matching runs in the background behind a Synchronizing Audio sheet ("Matching
  the sound of N clips…"). Nothing moves until a match is found, every editor action is disabled
  while it is up, and Cancel leaves everything as it was.
- P33 [agent, SY-22] When the project or the open nest changed while the matching ran, or while
  the Weak match sheet was up, nothing is applied: a beep, and the inspector's foot says to choose
  Synchronize Audio again. `sync_audio` answers the same as an error saying to call again.
- P34 [owner asked 2026-12-25, #737] Lining up a detached sound carries its linked picture by the
  same amount, each half trimmed only by what it would itself lose before 0:00. A picture on a
  locked track stays, and the sound moves without it.
- P35 [owner asked 2026-12-25, #737] The carried picture is held to the same checks on its own
  track, and nothing moves when it fails one. A trim or a drift correction that would leave a clip
  too short for its transition is refused in the plan too.
- P36 [owner asked 2026-12-25, #738] A linked clip's drift is measured and left, since its speed
  cannot change. The inspector's foot and the tool's `drift_note` say so, naming Attach Audio.
- P37 [inferred] After the command the clips stay separate: they are not merged or linked, both
  are heard until one is muted, and a drag moves only the clip dragged.
- P38 [inferred] It needs no key and uploads nothing, and it never reads timecode: any stretch of
  sound both recordings heard will do.
- P39 [agent, SY-14] Each row of the tool's answer gives the clip's offset, move, confidence,
  which search and which grade chose it, the candidates, the trim, the speed and the drift.

## Accepted limits
- L1 [owner 2026-10-15, SY-4] Clips move by whole frames, so up to half a frame of constant offset
  can remain (about 17 ms at 30 fps).
- L2 [measured, SY-29] Two takes of the same words are refused, not matched: a re-take cannot be
  lined up to another take's recorder.
- L3 [agent, ADR audio-sync] One recording trimmed to a few seconds and placed near its true
  position is weak, so it is asked about every time.
- L4 [measured, SY-33] With unrelated sound late in a 120 s take, a drift measured without the
  waveform refit reads 168–186 ppm for a true 199.96. It reaches a real sync only when fewer than
  three windows refit clearly; two other fits were measured and neither was taken (#304, open).
- L5 [agent, SY-4] One clip per track: the pieces of a split clip, or a camera's several files on
  one track, cannot go in together, so the command is run before cutting, or a group at a time.

## Not wanted
- N1 [owner 2026-10-15, SY-8] A fixed 2 ms cap on the drift's uncertainty: it left a 29.6 ms drift,
  fourteen times its own uncertainty, uncorrected.
- N2 [agent, SY-6] A drift readout in the menu or the inspector: the Speed section shows the speed
  the correction wrote, and the tool's rows carry the figures.
- N3 [agent, SY-4] Moving or trimming a neighbour to make room, or moving or correcting the
  anchor: the command changes only the clips it lines up.
- N4 [agent, SY-6] The rate stretch for the correction: its frame-snapped end is about 555 ppm off
  on a 60 s clip, where a set speed is exact.
- N5 [measured, SY-29] The waveform check as the finder: at random offsets it read up to 19.18,
  above the 15 a match needs, so the features find and the waveforms only confirm.
- N6 [owner asked 2026-12-25, #738] Refusing the whole command when a linked clip's drift cannot
  be corrected: it would throw away a good move.

## Open
- Intent: who it is for beyond the owner's camera and recorder, and how it must feel, are in no
  record. Best reading: one command a non-editor trusts, that would sooner refuse than move the
  wrong clip. Is that right, and are several cameras (`multicam/set-up` sends a person here first)
  part of it? The page's "A camera in several files" is a workaround, not a workflow.
- Only an agent can name the anchor (P3); the page says a recorder that runs on through several
  camera files "can't be held still from the menu". By X3 that is a gap in the UI. Wanted?
- Both sheets refuse after ANY change of the project (P33), an unrelated edit included. #748's
  record lets the weak match keep that refusal; #832 (X10) then has a sheet that "asked about one
  state" check only what it was measured from, so "an edit elsewhere never throws the work away",
  and does not list this command. Does Synchronize Audio keep refusing?
- Speech-only matching (P12) was the owner's choice on a measurement SY-28 later found to be a
  false pair (two takes); SY-30 kept it on other evidence, with no owner named. Does it stand as
  the owner's?
- The owner's correction of 2026-10-16 (the first pair was the wrong pair, two takes of similar
  words) is attributed to the owner only in session notes, not in a repo document: SY-28 records
  the correction without saying who found it.
- The owner tags on P13 and P20 rest on the owner's "Go ahead" to five proposed points
  (2026-10-15); the numbers inside them (2 s, four candidates, the rule sentence) are the agent's.
- The numbers a person reads in a refusal (10, 1.5, 4, 3 s, 15, 48 ms) were calibrated on
  generated fixtures and the owner's two pairs, with no 1 ms ground truth (ADR). SE-10..SE-12 in
  `docs/manual-checks.md` are the person checks; no record says they have been run.
- No decision record was found for P6, P37 and P38, nor for the page's refusal of a clip whose
  "sound can't be read".
- `docs/manual-checks.md` SE-10 quotes "is still being analysed"; the app says "analyzed" (#526).
- `mcp/tools-audio` describes `candidates` as each search's; SY-14 says the chosen search's, plus
  the near placement when that was chosen.
- The ADR's summary of SY-20 still reads "the overlap's centre 30 s" and "the tier untouched"; both
  are amended further down (SY-32, SY-29).
