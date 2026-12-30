# Normalize and loudness

Covers: Normalize and loudness
Decision records: `designs/spec/11-decisions/audio.md` (AU-4, AU-10..AU-17, AU-24, AU-25, AU-27,
AU-28, AU-35), `audio-2.md` (AU-64, AU-65), `audio-3.md` (AU-70..AU-78, AU-103), `audio-4.md`
(AU-154, AU-159), `audio-5.md` (AU-160, AU-161, AU-163..AU-165, AU-167..AU-171);
`designs/adr/audio.md`; `designs/adr/roadmap-02-ten-phases.md` ("Phase 5: sound": the level meter,
Peak Normalize, loudness measured on every export). The Export sheet's Loudness choices are only in
spec §7.8c. The rest of the AU series belongs to the other audio entries.

## Intent
The owner's goal on 2026-10-30 was to turn a quiet desktop USB microphone recording into usable
audio for videos (`designs/adr/audio.md`, "Context"): it measured −41.67 LUFS as exported, and Peak
Normalize and the export's target both stopped near −27 LUFS because neither could reduce a peak.
So a clip, and a whole export, must land on the loudness asked for, with the peaks held, and say so
when it could not. Who reads the two meters, and how the feature must feel, are not recorded; see
Open.

## Promises

Normalize (Clip ▸ Normalize, the Volume section's button, `normalize_clip`):
- P1 [owner 2026-10-30, AU-4] Normalize has two modes. Loudness, the default, takes each selected
  clip's integrated loudness over the part that plays to one target: −16 LUFS unless changed, under
  a −1 dBTP ceiling, with −14 and −23 as quick picks. Peak is kept beside it.
- P2 [agent, AU-15] The mode and the target (−50 to −5 LUFS) belong to the app, not the project:
  kept between launches, never an undo step. The button and Clip ▸ Normalize follow them.
- P3 [agent, AU-25] `normalize_clip` names its own mode and never reads that row: Loudness, or Peak
  when it gives `peak_db` and no mode. An argument of the other mode and a value out of range are
  refused by name, never clamped (AU-16).
- P4 [agent, roadmap-02-ten-phases] Normalize replaces the clip's volume and writes the clip's base
  level, even inside an action, so a second press changes nothing. Mute is left alone, and any
  number of clips is one undo step, "Normalize".
- P5 [agent, AU-24] A clip whose true peak would pass −1 dBTP at its new volume gets its limiter
  turned on at −1 dBTP in the same step; a limiter already there is kept, its ceiling lowered to −1
  if higher. The volume may go down as well as up, and stops at 3200 %, where the clip lands short
  and the answer says `limited_by` `max_gain`.
- P6 [agent, AU-11] It measures the clip, not the mix: the clip's volume, fades, ducking, mute and
  solo and its track's volume and pan do not count (AU-103). On a stereo clip its Channels, Mix to
  mono and Pan do (AU-35), and a mono clip counts in both channels, 3 LU above its file.
- P7 [owner 2026-10-31, AU-64] In Loudness mode a clip with an active EQ, hum removal, voice
  isolation, noise reduction, a gate, leveler, de-esser, compressor or voice effect is rendered
  through them as the export plays it, and its volume is set from what comes out. That press takes
  seconds on a long clip.
- P8 [agent, AU-159] Processing an action switches on part-way through the clip counts too, wherever
  the action sits.
- P9 [owner 2026-11-12, AU-165] An action that switches a limiter on or off costs one more render,
  at the volume chosen, so the clip is measured as it will play.
- P10 [agent, AU-64] Under a limiter Normalize renders again at its volume and adjusts until the
  result is within 0.1 LU of the target, at most three times. A rendered clip whose new volume is
  within 0.05 dB of its own keeps it, so a second press still changes nothing.
- P11 [owner 2026-11-13, AU-167] A clip those renders leave more than 0.1 LU from the target is
  named, not passed over: `limited_by` is `verify_renders` and the note gives the likely cause, in
  Normalize, Enhance Voice and Match Audio alike.
- P12 [owner 2026-11-12, AU-168] When an action's limiter is what held a clip short at 3200 %,
  `limited_by` stays `max_gain` and the note names that limiter as the likely reason no volume
  reaches the target.
- P13 [owner 2026-11-12, AU-169] The app says it too: after a Loudness press, a sentence in the app
  names each clip left away from the target and each clip skipped.
- P14 [agent, AU-169] That sentence is at the inspector's foot: the clip by name and start time,
  how far off in LU, and the cause. A press that changes nothing beeps and says "Normalize changed
  nothing." It stays until the project changes or it is clicked. Peak mode says nothing.
- P15 [agent, AU-14] A clip it cannot measure is skipped by name and the rest are done (X1's twist:
  not refused): a nest, a clip with no sound, one not analyzed yet, one playing under 0.4 s, one
  silent below −70 LUFS, and, through processing, one that cannot be rendered yet or at all.
- P16 [agent, AU-65] While clips render, a Measuring Sound sheet shows progress and "Clip n of N…".
  Nothing changes until every clip is measured, Cancel changes nothing, and a project that changed
  meanwhile is left alone with a sentence saying to choose the command again.
- P17 [inferred] Peak mode sets each clip's loudest moment to −1 dBFS at once, from the file's
  waveform, so processing does not count and levels do not match across clips. `normalize_clip`
  can aim it anywhere from −60 to 0 dBFS.

The level meter (timeline bar):
- P18 [agent, roadmap-02-ten-phases] The level meter shows the preview's mix while it plays, with
  each clip's volume, fades, ducking, mute, solo and effects counted, and nothing to turn on.
- P19 [agent, AU-74] At normal speed its bars are the mix itself: two tracks playing one sound read
  as one louder sound, and a sound and its inverse as silence.
- P20 [inferred] Two rows, left on top, −60 to 0 dB: a bar for the average level, a wash for the
  peak, a peak-hold mark for about 1.2 s, and a clip cell lit for 2 s when a sample reaches full
  scale. One meter serves the app and follows the project that is playing.

The Loudness Meter (View ▸ Loudness Meter):
- P21 [agent, AU-75] View ▸ Loudness Meter (⌃⌘L, ticked while showing, always available) shows a
  132-point column right of the preview. It belongs to its window and nothing is saved: a new
  window starts with it off and empty.
- P22 [agent, AU-71] It reads Momentary (0.4 s), Short-term (3 s), Integrated and True peak max
  since the last reset, to one decimal, "—" with no figure yet and "−∞" for digital silence. True
  peak turns coral above −1 dBTP, and a line marks the Normalize target (AU-76).
- P23 [measured, AU-70] It measures the mix the preview plays, within 0.0067 LU of the export's mix
  before the master, and never changes the project or an export.
- P24 [agent, AU-72] It measures at normal speed only: at any other, Momentary and Short-term read
  "—", Integrated and True peak max hold, and the note says "Measured only at normal speed."
- P25 [agent, AU-72] It starts again on Reset, on a jump (a seek, the loop going round, a play from
  elsewhere) and when Frame Job cannot keep up with the audio. Pause and continue after any pause,
  an edit, a gap between clips and a held menu do not restart it (AU-161).
- P26 [agent, AU-27] The note under the figures says they are the mix as the preview plays it,
  before the export's loudness and master limiter, and names what is approximate there: track
  compressors and limiters (AU-153) and Keep pitch speed changes (AU-170).
- P27 [owner asked 2026-12-25, #834] A clip at another speed with Keep pitch on is measured, not
  left blank: the meter reads it just before its speed changes and says the reading is approximate.

Export loudness (File ▸ Export…, `export`, `export_status`):
- P28 [agent, roadmap-02-ten-phases] Every export with sound measures its mix and reports the
  file's true peak and integrated loudness, with a target or without one.
- P29 [measured, AU-27] Every export with sound passes a true-peak master limiter that holds the
  file at or under −1 dBTP, with no off switch; S3 measured two limited clips reaching +1.49 dBTP
  through a crossfade. Sound under the ceiling is written untouched and stays in sync.
- P30 [agent, AU-27] The sheet fixes the ceiling at −1 dBTP. `export` takes `peak_dbtp`, −20 to 0,
  with or without a target.
- P31 [agent, AU-28] A loudness target measures the real mix first, then applies one gain to
  everything, worked out through the master limiter so the file lands on the target. The gain is at
  most +40 dB (`capped_by_gain` says when) and rounded to 0.01 dB, the same on every export.
- P32 [agent, AU-28] The report says "Silent" for digital silence, that a non-finite sample left
  the peak unmeasurable (no gain is applied), and by how much the master limited the peaks. Sound
  with no loudness to measure gets no gain.
- P33 [inferred] The sheet's Loudness choices are Off, −14 LUFS (streaming), −16 LUFS, −23 LUFS
  (broadcast) and Custom…, any target from −70 to 0 LUFS to one decimal, on every format with
  sound. The choice is remembered with the last export and stored in a preset; `export` takes it as
  `loudness_lufs` and ignores it on `gif` and `apng`.
- P34 [owner 2026-12-30, #586] After pause and continue the Loudness Meter does not count the
  frames around the pause as silence (L6 is today's reading). (Accepted as recommended; not yet
  built.)
- P35 [owner 2026-12-30, #587] After a seek the Loudness Meter does not count a track whose first
  audio is handed over later as silence until then (L7 is today's reading). (Accepted as
  recommended; not yet built.)

## Accepted limits
- L1 [measured, AU-12] A clip measured without a render that plays at another speed, or is ramped,
  reads within about 0.5 LU of what plays.
- L2 [agent, AU-10] A file with more than two channels is measured from a two-channel mix of it,
  which was not measured against the export's.
- L3 [measured, adr/audio] A limited clip with no other processing is worked out from a model of
  the limiter, not rendered: the model read 0.090 LU from the stage.
- L4 [agent, AU-73] The preview has no master limiter, so a mix passing −1 dBTP sounds louder while
  editing than in the file, and both meters read before the export's gain and limiter.
- L5 [measured, AU-74] At any speed but normal the level meter adds up each track's level, which
  can read above the mix (by up to 3.85 dB) and light the clip cell when the mix would not.
- L6 [measured, AU-161] After pause and continue, the Loudness Meter reads the stretch between
  where it had reached and the first audio after the pause as silence: 6,144 to 7,168 frames, about
  0.13 to 0.15 s, each pause.
- L7 [measured, AU-161] After a seek the measurement begins at the first audio handed over, 3,072
  frames past the seek as measured, and a track whose audio begins later counts as silence until
  it does.
- L8 [measured, AU-170] A Keep pitch clip reads within about 0.15 LU of its export when slowed, and
  above it when sped up: 0.8 LU at ×1.5 and 2.0 LU at ×3, its true peak up to 5 dB under the
  meter's.

## Not wanted
- N1 [owner 2026-10-31, AU-64] Modelling each cleaning stage's effect on the loudness in place of
  a render: the model put a −16 target at −13.95 LUFS on the owner's recording.
- N2 [agent, AU-167] More than three verify renders: where a limiter holds the sound, more would
  not reach the target, and each renders the whole clip.
- N3 [measured, adr/audio] A speech-only loudness target: it read 1.1 to 1.7 LU above the gated
  figure, so AU-4's gated target stands.
- N4 [agent, AU-154] A master compressor, EQ or trim on the export: the timeline nested on one
  track with a track compressor is the same thing, exact in the export.
- N5 [agent, AU-77] An agent tool that shows or reads the Loudness Meter (X3's twist): it needs a
  playing preview and is view state. An agent reads the export's report and `normalize_clip`'s
  answer; there is no read-only measuring tool (AU-16).
- N6 [agent, AU-170] Showing "—" for a Keep pitch clip in the Loudness Meter: it would leave most
  edited talk with no reading.

## Deferred
- D1 [agent, AU-73] A master stage in the preview, so the meters and the ear get what the export
  writes: left to a later phase, and #391 (an exact audio preview) holds it.

## Open
- Intent: a session note of 2026-11-01 says "the owner wants a quiet desktop mic to come out at
  delivery loudness without manual fiddling"; it is not in a repo document. Is that the intent, and
  who are the two meters for: a creator checking a level before export, or delivery to a spec?
- Contradiction: AU-148 and the ADR's "Known limits" say Normalize's reading is of the dry media;
  AU-64 (a) and `audio/normalize` have Loudness mode render through a voice effect. The page
  matches the app; AU-148's sentence fits only Peak mode and the Loudness readout.
- The level meter's figures (the −60 dB scale, the 24 and 12 dB a second falls, the 1.2 s hold, the
  2 s clip cell, one meter for the app) and the Export sheet's Loudness choices are on a page and in
  the spec, with no §11 decision.
- The ADR lists the Loudness Meter's own resets on a Bluetooth output (#389) as a known limit;
  `audio/loudness-meter` does not mention it. Is it accepted, or a defect to fix against AU-72?
- A second press changing nothing rests on a render that is the same every time (AU-64 (f), AU-160).
  #606 saw one that was not, once, on a cold instance under load; finding it needs a long soak,
  which waits on the owner's say.
- Normalize's target (a clip, −16 by default) and the export's Loudness target (the mix) are two
  settings, and no record says whether they should follow each other.
- Where the app's sentence goes and how it reads (AU-169) was an agent's design the owner asked
  for; SE-47, which reads it, is marked provisional, and no record says a person has run it or
  SE-30 (the Loudness Meter moving smoothly and resetting only when it should).
- AU-171's limit, for the record: after a stop just before a clip slower than about ×0.3, a seek
  back while paused can leave the clip's first 0.7 s unread by the Loudness Meter.
