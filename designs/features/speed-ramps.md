# Speed ramps

Covers: Speed ramps
Decision records: `designs/spec/11-decisions/speed-ramps.md` (SR-1..SR-9), `speed-ramps-1b.md`
(SR-10..SR-12), `speed-ramps-2.md` (SR-13..SR-22), `speed-ramps-3.md` (SR-23..SR-28),
`deepening-8.md` (#774); `designs/adr/speed-ramps.md` (closed at SR-22)

## Intent
A person, or an agent driving Frame Job, changes a clip's rate over time inside one clip, to hurry
through a slow stretch or linger on a moment, without cutting the clip or moving anything after it
(`speed/speed-ramps`, SR-2). #111's bar: playback and export agree frame for frame and sample for
sample, and undo works. Who it is for and how it must feel are not recorded; see Open.

## Promises
- P1 [owner 2026-10-23, SR-1] A speed ramp is a Speed action on the clip's action lane. It moves
  from the rate in force where it starts to its end rate along its curve, and that rate holds after.
- P2 [owner 2026-10-23, SR-2] The clip keeps its slot: a ramp edit changes how much of the file
  plays, never the clip's start or length, and later clips and its other actions stay put. An edit
  that would read past the media's end is refused, naming the largest end rate or latest clip end
  that fits.
- P3 [agent, SR-10] An end rate runs ×0.1–×1000, on video and audio clips only. A clip naming a
  rate above ×12, even on an action past its end, has no sound; the edit asks first (SR-19, SR-21).
- P4 [owner 2026-10-23, SR-3] Sound follows the clip's own Keep pitch: off, the pitch glides with
  the rate like tape; on, the sound keeps its pitch through Apple's time-pitch.
- P5 [owner 2026-10-23, SR-6] A ramped clip's sound is rendered offline by Frame Job into the
  package's `cache/ramp-audio/`, which can be rebuilt and is never needed to open the project.
- P6 [measured, SR-7] With Keep pitch off a ramp's sound has no click and no dropout and sits where
  the ramp plays it: +0.000 ms in the export, and playback agrees with the export.
- P7 [owner 2026-10-23, SR-15] With Keep pitch on the pitch is kept through a ramp, with no tape
  glide. Accepted: after a deep slow-down (×2 → ×0.5) the sound plays up to about 22 ms late,
  widened by SR-16 to about 24 ms, a partly unmeasured ×4 → ×1 and one dropout on a 0.5 s ×3 → ×0.5.
- P8 [agent, SR-12] A ramped clip is silent in the preview until its render lands. Every timing
  edit, and an undo, renders the whole clip again, one render at a time.
- P9 [agent, SR-12] An export waits for its renders ("Preparing…") and never writes a ramp silent.
  A failed render fails the export naming the clip, and is not tried again until relaunch.
- P10 [owner 2026-10-26, SR-28] A clip at a constant rate other than ×1 with Keep pitch off has
  its sound rendered the same way, with the same silence and the same export wait.
- P11 [agent, SR-18] Trims, roll, slip, split and freeze read the ramp. A split inside a Speed
  action never repeats or skips a frame; the rate may step at the cut (Out, In Out) and the second
  half's out point may move (In, In Out).
- P12 [agent, SR-19] Clip ▸ Speed…, Rate with no action selected, Fit to and the rate stretch scale
  the whole ramp by one factor, and the ramp never refuses them: its shape and the file played are
  kept, the clip's length changes, and at a limit the base may land off the rate asked.
- P13 [agent, SR-21] With an action selected on one media clip, the Speed section's Rate writes
  that action's end rate; Keep pitch and Fit to stay the clip's. An action left past the clip's
  end stays, and only an edit taking it further past is refused (SR-22).
- P14 [agent, SR-20] A ramped clip's filmstrip, waveform, transcript words, fillers and silences
  sit where the ramp plays them. Synchronize Audio refuses a ramped clip, as mover or anchor.
- P15 [owner 2026-10-24, SR-24] Clip ▸ Speed Ramp… makes a Ramp Up, Ramp Down, Speed Dip or Speed
  Burst in one undo step, over the timeline range when it lies inside the selected clip, else the
  whole clip. Its controls are the rate, the curve (ease in-out by default, or linear) and a hold.
- P16 [owner 2026-10-25, SR-27] A speed or ramp edit of a clip with sound re-times the captions
  wholly over it in the same undo step, for a person and an agent alike.
- P17 [owner asked 2026-12-28, #774] The Speed Ramp sheet's readout writes its span in the
  project's Timecode, as the rest of the window writes a time.

## Not wanted
- N1 [owner 2026-10-19, SY-41] A time-stretch of Frame Job's own for Keep pitch: it stays Apple's
  time-pitch, in a ramp too (SR-3); #299 keeps the question.
- N2 [owner 2026-10-23, SR-1] A second mechanism for a rate (keyframes, retime segments): the
  action lane already carries a value over a span. SR-26's rate line only draws the rate.
- N3 [owner 2026-10-23, SR-2] A ramp that ripples the timeline, or an overrunning edit clamped or
  shortened without saying: it would answer a different ramp than the one asked.
- N4 [measured, SR-5] A ramp's sound played as abutting constant-rate segments: 30 of 61
  boundaries clicked in the export (SR1's STOP).
- N5 [measured, SR-13] Keep pitch as resample, then pitch-shift (SR-8), or as a tape glide inside
  the ramp (SR-11): the first dropped out 17 times through one ramp, and SR-13 replaced both.
- N6 [owner 2026-10-23, SR-16] A closed-loop correction or a 50 ms re-fit of the Keep pitch lead:
  the loop did not converge and the re-fit sits 3 ms from a cliff, so 56 ms stays.
- N7 [agent, SR-23] A preset that replaces an action it overlaps, or sits around one in its hold:
  it is refused naming the action, since a replacement would drop the action's other keys.
- N8 [agent, SR-12] A partial re-render of a ramp's sound: possible, not built; the whole-clip
  render after every timing edit is accepted.

## Open
- Intent: who the feature is for and how it must feel are in no record. Best reading: a creator
  hurrying through dull stretches and slowing on a moment, who must never see the rest of the
  timeline move and never hear a click. Is that right?
- Contradiction: SR-21 (a) has the Speed section's Reset write ×1 at a selected action's end;
  `speed/build-a-ramp` and `speed/speed-section` say no Reset shows while an action is selected
  (CI-9: the slot reads Clear). Which is the rule?
- `speed/ramp-audio` says a timing edit starts a failed render again; SR-12 says only that a
  failure stays failed until relaunch. The page also leaves out P7's last two limits.
- The ADR predates SR-23..SR-28: its "no op, tool, menu item or key added", "a band, not a graph"
  and "captions keep their old times" are each amended (SR-24, SR-25, SR-26, SR-27).
- SR-18's split rule cites "the owner's preference for precision" but records no owner decision on
  a rate step at the cut. Does the owner accept it?
- The sheet's defaults (Speed Dip first, ×2 and ×0.5, 50% hold, SR-24 (c)) and a preset's direction
  rule (above or below the rate in force, SR-23 (d)) are agent lines nobody was asked about.
- RMP-1..RMP-4 (a real voice, smooth playback, the filmstrip, the Speed section's feel): every
  proof used synthetic fixtures (SR-4), and no record says a person has run them.
