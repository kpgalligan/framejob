# Speed Up Typing

Covers: Speed Up Typing
Decision records: `designs/spec/11-decisions/creator-jobs-7b.md` (CU-91..CU-94), `creator-jobs-2.md`
(CU-25, what a typing stretch is), `creator-jobs-4.md` (CU-90, Retime Range, which makes the edit),
`creator-jobs.md` (CU-5), `deepening-7.md` (#736, #744, #746, #832), `deepening-8.md` (#791);
`designs/creator-jobs.md` (the road map, still open: CU9b's plan and record; no ADR yet); issue
#844 (the owner's answer of 2026-12-30)

## Intent
Frame Job is for someone who publishes video, is not an editor, and wants the tool to do the
editing work for them (the owner, 2026-12-29, MAP.md). Speed Up Typing is part of the screen
recording bet the owner approved on 2026-11-01 ("Add all: 1-6", `designs/creator-jobs.md`): a
person who records a screen tutorial should not have to find each long stretch of typing and
retime it by hand, and the viewer should not sit through every keystroke (`creator-survey.md`
bet 2, `recording/speed-up-typing`). What is said, and each shortcut shown, must stay at normal
speed, and the camera and the microphone must stay in step with the screen. How it must feel was
left to the owner's screen-tutorial trial (CU12), which no record says has been run; see Open.
Running it as a recording lands is the recorder's: `screen-recording.md`, "When it lands".

## Promises
What it speeds
- P1 [agent, CU-91] Clip ▸ Speed Up Typing… and `speed_up_typing` play faster each stretch of
  typing in the chosen screen recordings that has no speech and no shortcut under it, as one undo
  step "Speed Up Typing". With nothing to speed there is no undo step.
- P2 [agent, CU-25] A typing stretch is a run of at least 3 typed keys, each under 1 s after the
  last, from the first key to the last. It is read from the recording's cursor file, which holds
  typing only when the recording was made with Record shortcuts on; without it nothing is found.
- P3 [agent, CU-91] Only typing in the part of the clip that plays counts, placed through the
  clip's own speed and ramps. Typing that was trimmed away is ignored.
- P4 [agent, CU-91] Speech stays at normal speed: every span of speech of every clip with sound
  under a stretch, on any track, muted or not, is taken out of the stretch.
- P5 [agent, CU-91] A recorded shortcut stays at normal speed for the whole of its overlay clip on
  a track named "Shortcuts", or for 1.5 s from the press when it has no overlay.
- P6 [owner asked 2026-12-28, #744] On a "Shortcuts" track only what is drawn counts as an
  overlay: a graphic, text, a shape, a picture or a nest. A clip or a still of a video or sound
  file there, and an adjustment clip, protect no typing.
- P7 [agent, CU-91] What is left of all the chosen clips is joined where pieces overlap or touch,
  so typing across a cut between two chosen halves of a recording is one stretch. With one half
  chosen, only that half is read.
- P8 [agent, CU-91] Only after joining, a piece shorter than Shortest stretch is left alone, and
  each kept piece keeps 0.3 s at normal speed at both ends. The cuts land on frames.
- P9 [agent, CU-92] Rate is ×4 by default and runs ×2–×8. Shortest stretch is 3 s by default and
  runs 1–30 s.
- P10 [owner 2026-11-01, CU-92] The sound in a sped stretch is sped with the picture, with Keep
  pitch on by default.
- P11 [agent, CU-93] Keep pitch is a setting of the sheet and of the tool (`keep_pitch`). Off, the
  sped sound's pitch rises with the rate.

What it does to the timeline
- P12 [agent, CU-91] Each kept piece is sped by Retime Range on every unlocked track, so the
  camera and the microphone stay in step with the screen, everything after moves up, and a title
  or a graphic over a piece is squeezed with it. The result is ordinary cuts and clip speeds;
  nothing marks them as made by this command (CU-5, X4).
- P13 [agent, CU-91] It is all or nothing (X1): when any one piece cannot be sped, nothing
  changes, and the refusal names the piece and gives Retime Range's own sentence: "The typing from
  … to … cannot be sped up: …".
- P14 [agent, CU-90] What stops a piece is what stops Retime Range: a locked track with a clip
  ending after the piece begins, a transition touching it, half of a detached pair, a nest clip
  or a caption page with timed words inside it (`retime-range.md` P25 to P27 hold each refusal).
- P15 [agent, CU-92] A chosen clip is refused when it is not a media clip, has no cursor file, or
  plays reversed: "Clip … plays reversed; Speed Up Typing speeds only clips that play forward."
  A cursor file that is missing or cannot be read is refused by name.
- P31 [owner 2026-12-30, #844] Speed Up Typing refuses a clip whose picture is switched off, such
  as a screen recording's detached sound: the menu item is dimmed, as #772 dims its commands, and
  `speed_up_typing` refuses in a sentence (how it appears was accepted as recommended). (Not yet
  built.)

Speech detection
- P16 [agent, CU-93] The speech comes from detection on the Mac; nothing is sent anywhere and no
  key is needed. A file under a stretch whose speech is not yet saved has it saved with the
  project in the same undo step, and saved speech is never rewritten.
- P17 [agent, CU-93] While detection is still running the sheet starts it if need be, reads
  "Waiting for speech detection on …" with Apply dimmed, and updates by itself. After 5 minutes it
  stops: "Speech detection has not finished for … Close this sheet and try again."
- P18 [agent, CU-93] A file that is missing is refused, "… is offline, so its speech cannot be
  read.", and a Mac that cannot run detection, "Speech detection is unavailable on this Mac, so
  Speed Up Typing cannot tell typing from talking." Nothing changes in either case.
- P19 [owner asked 2026-12-25, #736] A file whose sound could not be read says so, in the sheet
  and in the tool's refusal, in place of a wait or "try again in a moment".

The sheet
- P20 [agent, CU-93] Clip ▸ Speed Up Typing… has no key. It is offered when every selected clip is
  a media clip whose file has a cursor file and no sheet is up, inside an open nest too.
- P21 [agent, CU-93] The sheet says what Apply would do before it is pressed: "N typing stretches
  sped up ×R, saving S s.", or "No typing stretch without speech or a shortcut lasts S s or more
  in the selected clips, so nothing would change." with Apply dimmed. A reason nothing can be done
  takes the summary's place.
- P22 [agent, CU-93] Rate, Shortest stretch and Keep pitch are remembered from one use to the
  next. Each is written only at Apply, and only when changed from what the sheet opened with, so
  Cancel saves nothing.
- P23 [owner asked 2026-12-22, #746] A number outside its range is pulled back to the nearest end
  when the field is left; the fields refuse no number, and the sheet shows the number it would use.
- P24 [owner asked 2026-12-28, #832] The sheet plans again when the project changes under it, and
  reads a cursor file again when the clips need another, so what it shows is what Apply does (X10).
- P25 [agent, CU-93] Rates multiply, so a clip already at ×2 reaches ×16 at a Rate of ×8. When
  Apply would take a clip with sound above ×12, where its sound is left out, an alert asks first:
  Set Speed goes ahead, Cancel leaves the sheet up with nothing changed.
- P26 [owner asked 2026-12-28, #832] When the project changed while that question was up and the
  sheet would now make another edit, Set Speed makes none and the sheet stays, with its new
  readout.
- P27 [agent, #791] The plan is tried on the whole project before the sheet offers it, inside a
  nest too: one the project cannot take is said in the sheet with Apply dimmed, never in an alert
  after Apply.

An agent
- P28 [agent, CU-93] `speed_up_typing` takes exactly one of `clip` and `clips`, with `rate`,
  `shortest`, `keep_pitch`, and `from` and `to` to hold the edit to part of the timeline. It takes
  no `scope` and acts on the timeline that is open. It reads nothing remembered: ×4, 3 s and pitch
  kept unless told otherwise. A rate or shortest out of range, or a `to` not after `from`, is
  refused.
- P29 [agent, CU-93] The tool never waits and never asks (X3). Speech not yet detected starts the
  detection and is refused: "…'s speech has not been detected yet. Try again in a moment." A clip
  taken above ×12 has its sound left out, and the answer says so (`audio_left_out`, `audio_note`).
- P30 [agent, CU-93] It answers the stretches sped, those left as too short (`short`), each range
  with where it ends after the edit, the time saved and the files whose speech it saved
  (`speech_saved`). With nothing to speed it answers `ok` with a note. It is refused, with nothing
  changed, when the project changed while it read the cursor files.

## Deferred
- D1 [agent, road map creator-jobs CU9b] A "Mute sped stretches" setting: only if the owner's
  screen-tutorial trial (CU12) asks for it. Until then the sound is sped, as P10 has it.

## Open
- Intent: no record says how the result must feel (how fast is too fast, whether the 0.3 s edges
  read as smooth). CU-94 left that to the owner's trial, CU12, and no CU-120 verdict exists; every
  proof used synthetic recordings. Has the owner run it on a real tutorial, and is ×4 right?
- The defaults and thresholds are agent lines nobody was asked about: ×4 in ×2–×8, 3 s in 1–30 s
  (P9), the 0.3 s edges (P8), 3 keys under 1 s apart (P2), and 1.5 s for a shortcut with no
  overlay (P5). Only the sound's handling (P10) was put to the owner.
- The sheet cannot hold the edit to part of the timeline and the tool can (`from`, `to`, P28).
  By X3 that is a gap in the UI. Should the sheet read the timeline's range, as Speed Ramp does?
- Captions: CU-100 says the step is named "Speed Up Typing and Re-time Captions" when captions
  ride, as the sheet's; `recording/speed-up-typing` names only "Speed Up Typing", and no record
  says whether `speed_up_typing` re-times captions as the sheet does.
- `recording/speed-up-typing` does not say what #744 settled (P6), nor that an overlay starting up
  to 0.5 s after its press still counts as that press's overlay (CU-91).
- MAP.md's `decisions:` line names CU-93 only; the records are CU-91..CU-94 with CU-25 and CU-90,
  and #736, #744, #746, #791 and #832.
