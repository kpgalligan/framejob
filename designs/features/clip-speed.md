# Clip speed

Covers: Clip speed
Decision records: `designs/spec/11-decisions/deepening.md` (D4-3, D4-6), `deepening-2.md` (#190,
with #211 and #212), `deepening-7.md` (#722, #746, #832), `deepening-8.md` (#774),
`audio-sync-2b.md` (SY-26), `audio-sync-3.md` (SY-37, SY-39, SY-41), `speed-ramps-2.md` (SR-19,
SR-21), `speed-ramps-3.md` (SR-28), `audio-3.md` (AU-94), `chrome-inspector-keys.md` (CI-3); spec
§4.3, §4.4, §5.2, §6b, §9; `designs/adr/roadmap-07-deepening.md`; issues #590, #862 and #871 (the
owner's answers of 2026-12-30)

## Intent
A person, or an agent driving Frame Job, plays a clip of a video or audio file at one new rate.
They type the rate (Clip ▸ Speed…, the Speed section), type the length the clip should last, "to
fill a gap or to land a clip on a beat, without working out the rate" (`speed/fit-to-duration`), or
drag its end with ⌥, "the quick way to make a shot fit by eye" (`speed/rate-stretch`), and choose
whether the sound keeps its pitch. Frame Job is for someone who publishes video and is not an
editor (MAP.md, the owner, 2026-12-29). What this feature must feel like to them is in no record;
see Open.

## Promises
- P1 [agent, D4-6] A speed change keeps the clip's start, and its length follows the rate. Later
  clips never move: a faster clip leaves a gap after it, and a slower one runs toward the next (P9).
- P2 [owner 2026-10-01, #190] A clip can play as fast as ×1000.
- P3 [agent, #190] The slowest rate is ×0.1. A rate past either limit is brought to that limit,
  never refused, by `set_speed` (`agent-access.md` P17), by Rate in the Speed section and by the
  rate a fitted length needs.
- P4 [owner asked 2026-12-22, #746] In the Speed sheet a rate typed outside the range is pulled to
  the nearest end when the field is left, so the sheet shows the number Apply will use.
- P5 [agent, D4-3] The new length is the nearest whole frame, then held to what the file still
  holds at the new rate and to one frame at least, so the clip plays at exactly the rate set.
- P6 [agent, #190] Fit to, and `set_speed`'s `duration`, take a length in place of a rate. It lands
  on the frame grid, the rate it needs is limited like any rate, so past a limit the clip ends at
  another length (a 10 s clip fitted to 200 s lasts 100 s), and the clip's own length changes nothing.
- P7 [agent, spec §6b] Speed is for clips of a video or audio file. For an agent any other kind is
  an error it can correct from ("clip 12 is not a media clip"), and so are both or neither of
  `rate` and `duration`, and a rate or a length of zero or less.
- P8 [agent, spec §4.3] The Speed section shows only when every selected clip is such a clip. It
  holds Rate with quick picks 0.50×, 1.00×, 2.00× and 4.00×, Keep pitch, Fit to and Reset.
- P9 [agent, D4-6] A slowed clip is never shortened to fit before its neighbour. The overlap rule
  decides (`transitions.md` P1, P2): an allowed overlap gives the later clip a transition, and past
  it the clip is refused in that rule's sentence and keeps its speed.
- P10 [agent, D4-6] The Speed sheet's readout is the answer of trying the change: the clip count
  and the total length before and after. With several clips, Apply changes those that can take the
  rate and leaves a refused one as it was, and the readout counts that one at its old length.
- P11 [agent, roadmap-07-deepening] The readout names each clip whose transition appears, grows or
  shrinks, with its new length, one line each ("clip 7 gains a 0.67 s cross dissolve").
- P12 [inferred] Clip ▸ Speed… is live with at least one media clip selected and skips the rest.
  Its Rate opens on the rate the clips share, else ×1 (until P38 is built), and takes three
  decimals; Presets are 0.25×, 0.50×, 1×, 1.5×, 2×, 4×, 10× and 100×; Preserve pitch opens on the
  first clip's setting.
- P13 [inferred] Apply writes the rate and Preserve pitch to every listed clip (until P37 is
  built) as one undo step, "Set Speed", and makes none when nothing would change. An agent's
  `set_speed` step is "Speed".
- P14 [owner asked 2026-12-28, #832] The sheet shows the clips as they are now: after an edit made
  under it the readout follows, and so do a rate and a Preserve pitch nobody has set in the sheet.
  With no clip left it closes (X10).
- P15 [owner asked 2026-12-28, #774] The readout's lengths are written in the project's Timecode.
- P16 [inferred] In the Speed section Rate, Keep pitch, Fit to and Reset each write every selected
  media clip in one undo step ("Set Speed", "Keep Pitch", "Fit to Duration"). Reset sets ×1 and
  leaves Keep pitch; a row whose clips differ is marked mixed and shows the first clip's value.
- P17 [inferred] Fit to is only in the inspector. It takes a timecode or a number of seconds; text
  that is no time beeps and the field goes back to the clip's length.
- P18 [owner asked 2026-12-22, #746] A rate with more decimals than a field shows, such as one
  Fit to set, is kept exactly: a visit to Rate with nothing typed writes nothing
  (`editor-window.md` P12 and P21 are the fields' own rules).
- P19 [agent, spec §5.2] Keep pitch is the clip's own setting, on for a new clip. On, the sound
  keeps its pitch at the new speed; off, its pitch rises and falls with the speed, like tape.
- P20 [agent, CI-3] Keep pitch always writes the clip, whatever is selected: with an action
  selected its row is ⊘. For an agent it is `keep_pitch` on `set_speed` or `set_audio`, and left
  out the setting stays.
- P21 [agent, SR-28] With Keep pitch on, a constant rate plays at once, with nothing rendered
  ahead. With it off at any rate but ×1 the sound is rendered first: `speed-ramps.md` P8 to P10
  hold the silence, the export's wait and a failed render.
- P22 [owner 2026-12-30, SY-39, #862] With Keep pitch on, a rate within 0.1% of ×1 plays as a
  plain speed change ("Confirm").
- P36 [agent, SY-39] In that band the pitch moves by under 1.74 cents, so the sound stays in
  place. From ×0.98 to ×1.02 outside it Apple's stretch for small changes is used (SY-26), and
  its general one elsewhere.
- P23 [owner 2026-10-01, #190] Above ×12 a clip's sound is left out, with Keep pitch on or off.
- P24 [agent, #190] That holds in the preview and the export alike, and the picture plays on to
  ×1000. At exactly ×12 the sound plays; nothing is removed, so it returns at ×12 or below, and
  the Speed section reads "Audio is silent above ×12" while a selected clip with sound is past it.
- P25 [owner asked 2026-10-01, #212] A person is asked before an edit takes a clip with sound from
  ×12 or below to above it.
- P26 [owner 2026-10-02, #190] The question reads "“N” will be silent at ×S.", with Set Speed, the
  default, and Cancel.
- P27 [agent, #190] One question covers every clip an edit takes over ("3 clips will be silent at
  ×16.", or "… at their new speeds."). A clip already above ×12, with no sound or with its sound
  off is not asked about, and Cancel changes nothing and leaves no undo step.
- P28 [agent, #190] An agent is never asked. Its answer lists the clips that went silent in
  `audio_left_out` and says so in `audio_note`, and carries neither key when none did.
- P29 [owner asked 2026-12-28, #832] When the project changes while the question is up, so that
  the sheet under it would now make another edit, Set Speed makes none and the sheet stays with
  its new readout.
- P30 [agent, spec §9] ⌥-dragging a media clip's end edge is a rate stretch: the clip still plays
  the footage it showed, at that footage's length over the new one, in one undo step, "Rate
  Stretch". On the start edge, or on any other kind of clip, ⌥ trims like a bare drag.
- P31 [agent, #722] The drag stops at the last length that fits: inside ×0.1–×1000 and one frame
  or more. `rate_stretch` asked for more changes nothing, and so does one to the clip's own end.
- P32 [owner asked 2026-12-25, #722] A stretch dragged back to where it began is no edit and
  leaves no undo step.
- P33 [agent, #190] A stretch that would cross ×12 with sound is put back when the edge is let go,
  so nothing is changed while the question is up. Set Speed then applies it as one step.
- P34 [agent, AU-94] A clip linked to its detached sound refuses a rate, a fit and a stretch:
  "clip 4 is linked to clip 7: Attach Audio before changing its speed or direction". Its Keep
  pitch can still be changed.
- P35 [agent, SR-19] On a clip with a speed ramp each command here sets the base rate and scales
  the ramp (`speed-ramps.md` P12, P13). Captions over a re-timed clip follow by P16 there, and
  actions keep their fraction of the clip by `actions.md` P37.
- P37 [owner 2026-12-30, #871] With several clips selected, a change to one setting leaves the
  others alone on every clip: ticking Keep pitch does not set every clip to the first clip's
  speed, and Apply in the Speed sheet does not set every clip to ×1 when only the pitch box was
  changed (accepted as recommended). (Not yet built.)
- P38 [owner 2026-12-30, #871] The Speed sheet shows "mixed" where the clips' speeds differ
  (accepted as recommended). (Not yet built.)

## Accepted limits
- L1 [owner 2026-10-01, #190] The preview cannot keep up past about ×120. Accepted, with the
  owner's own test of ×1000 left for later (`docs/manual-checks.md` SE-7).
- L2 [measured, #190] At ×120 the preview showed 841 of 869 frames with a 3.4 s stall, and at
  ×1000 14 of 936 with a 30 s stall. The export took 157 s for 30 s of movie at ×120 and about
  25 minutes for 32 s at ×1000.
- L3 [owner 2026-10-19, SY-41] With Keep pitch on outside ×0.999–×1.001, Apple's time-pitch moves
  real sound against the timeline. The defect is accepted and #299 stays open as its record
  (confirmed on #299, 2026-12-30); `speed-ramps.md` N1 is the time-stretch that was turned down.
- L4 [measured, SY-37] Its size on a real recording: 94 ms off at ×0.9 and 43 ms off at ×1.1 two
  minutes in, and 12 ms and 6 ms near the start, where Keep pitch off read within 0.02 ms.
- L5 [measured, #190] ×12 sits under an export stall that is not fixed: an H.264 export's
  loudness pass never finishes from ×15 with Keep pitch on and from about ×20 with it off, and
  finishes at ×12 either way.
- L6 [agent, D4-3] A clip at the tail of its file comes out up to one frame shorter than the
  nearest frame would be, and ×2 followed by ×1 there does not give its length back.
- L7 [agent, #190] A clip that abuts a ducking clip on its own track and has the other Keep pitch
  setting is ducked by it, with the duck's extent and release.

## Not wanted
- N1 [agent, D4-6] Holding a slowed clip to its neighbour, so that it stops short of it: a speed
  change opens or leaves a gap, and the overlap rule already answers.
- N2 [measured, #190] A sound ceiling at the mixer's own limits (×24 with Keep pitch on, ×32
  off): they hold for the mixer and an audio-only export, and a movie export stalls far below them.
- N3 [agent, AU-94] Re-timing both halves of a linked pair together: it would be a second
  implementation of every rate edit. Attach Audio, the change, then Detach Audio is the way.
- N4 [owner 2026-12-30, #590] Holding a Keep pitch clip to its limiter's ceiling in the preview
  and in stems, where it can come out up to about 1.7 dB over: no. The exported file is already
  held (accepted as recommended). (`clip-sound-tools.md` N2 is the same decision.)

## Open
- Intent: no record says how changing a speed must feel, or which job comes first (a rate typed, a
  length fitted, a drag by eye). Best reading: someone who is not an editor makes a shot fit a
  space or hurries a dull one without doing arithmetic, and is told before anything goes silent.
  Is that right?
- How "mixed" looks in the Speed sheet's Rate field, and whether Preserve pitch shows it too when
  the clips' settings differ, are for #871's fix; the cautions on `speed/speed-section` and
  `speed/change-speed` go with it.
- Principle X1 says nothing is half-done, yet a multi-clip Apply changes the clips that can take
  the rate and leaves the refused ones (D4-6, the P10 line); the readout says so beforehand.
  Nobody asked the owner.
- Principle X1 also has a refusal name what is in the way, yet a ⌥-drag on a linked clip does not
  move and gives no reason (`speed/rate-stretch`), where the other doors show AU-94's sentence.
- One setting has two names, Keep pitch in the inspector and Preserve pitch in the sheets, and
  one edit two undo names, "Set Speed" for a person and "Speed" for an agent. No record chose
  either.
- A rate out of range is treated several ways: pulled back in a sheet, brought to the limit by Rate,
  Fit to and `set_speed`, held by the drag, and a no-op for `rate_stretch`; `retime_range` refuses
  it. Each has its record, and nobody was asked whether a tool should repair where another refuses.
- `speed/speed-section` and SR-21 (a) disagree on Reset with an action selected; the Speed ramps
  brief's Open holds the question.
- SE-7, SE-8, SE-14 and SE-16 in `docs/manual-checks.md` (×1000, speech at ×12, Keep pitch
  sounding clean, tape pitch after its render) have no record of a person having run them.
