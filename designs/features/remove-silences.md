# Remove Silences

Covers: Remove Silences
Decision records: `designs/adr/roadmap-04-voice-silence.md` (rm4 ADR); spec §11 `silence.md` (five
unnumbered bullets, cited ¶1–¶5, and S1-23), `deepening-5.md` (#427), `deepening-7.md` (#736, #746,
#748), `audio-3.md` (AU-103), `audio-4.md` (AU-148), `cut-by-transcript.md` (TR-12),
`deepening-8.md` (#774); the ADRs `roadmap-02-ten-phases.md`, phase 3 (rm2 ADR) and
`roadmap-05-transitions-motion.md` (rm5 ADR).

## Intent
Someone with a spoken recording (a screencast, a tutorial, a podcast, a talking-head take) takes
the dead air out in one pass: the sheet shows what would go, one Remove cuts it, one undo puts it
back. "Silent" means nobody is talking, not that the level is low, and a doubtful moment is kept,
because the edit is destructive. The owner's ask (2026-09-13, session notes) was to "find silent
sections in a video, to be able to clip silent sections". What it must feel like: not recorded.

## Promises
- P1 [measured, rm4 ADR] In Voice mode a moment is quiet when nobody is talking. A low recording
  level does not make speech quiet, and a hum under a pause does not hide the pause.
- P2 [agent, silence.md ¶4] Voice is the default for the sheet and for `detect_silence`; Level stays
  as a mode, its arithmetic unchanged. When the voice model cannot load, the sheet opens on Level
  with Voice disabled and the tool refuses `mode: "voice"` in a sentence, until relaunch.
- P3 [measured, silence.md ¶2] A cut's edges come from the model's 32 ms grid and land inward, inside
  the 0.1 s kept at each end. A soft opening word can still read as no voice and be cut into (one
  fixture lost its "The"); that 0.1 s is the only guard. A reversed clip's edge can be 32 ms off.
- P4 [agent, silence.md ¶2] In Voice mode a clip whose played window holds no voice is judged by
  level, per clip and not per file; the sheet names it ("<name> at <timecode>") and the tool lists
  it in `judged_by_level_clips` (#107). A clip with any voice is judged by voice for its whole length.
- P5 [agent, rm4 ADR] Quiet is measured in the mix: volume, fades, ducking, mute, solo and track
  volume count (AU-103); a voice effect or Voice Isolation does not (AU-148). A clip the mix turns
  down to the level threshold or lower is quiet in either mode, and that test runs first.
- P6 [agent, rm2 ADR] A stretch is silent only where every measured clip is quiet at once. A clip
  the mix silences throughout (muted, soloed out) is left out of the measurement.
- P7 [agent, rm4 ADR] Nothing inside a file whose analysis is still pending is proposed, by voice
  or by level; the sheet names what it waits for and updates when it lands. The one exception is
  what the mix already makes quiet, and the note names that clip.
- P8 [measured, S1-23] A file whose sound could not be read to its end gets no analysis, so its
  unread tail is never cut as silence. The sheet says the sound could not be read, and the tool
  names the file under `unreadable_media`, not under a key that says to call again (#736).
- P9 [agent, rm2 ADR] Nothing inside a nest is cut: its sound counts, no cut may cross it, and the
  sheet says quiet inside a nest is left alone.
- P10 [agent, rm5 ADR] No cut is proposed inside a transition, on any unlocked track; the protected
  stretch is the overlap widened by its own length.
- P11 [owner 2026-11-12, #427] The cut is all or nothing. If it would leave two clips on a track
  overlapping by more than half the shorter one, Frame Job refuses the whole cut in a sentence
  naming the clips and lengths, and cuts nothing.
- P12 [agent, TR-12] The cut is one undo step: "Remove Silences" from the sheet, "Ripple Delete"
  when an agent passes the ranges to `ripple_delete_ranges`.
- P13 [agent, rm4 ADR] The sheet remembers nothing, its mode included: it opens on its defaults
  every time. A number out of its range stays in the field and Remove beeps (#746 (d)).
- P14 [inferred] The defaults and ranges are −40 dBFS (−80 to −10), Longer than 0.5 s (0.05 to 10 s)
  and Keep at ends 0.1 s (0 to 2 s). A gap, or a stretch where only a muted clip plays, is left alone.
- P15 [agent, #748] The sheet follows an edit an agent makes under it: the count, the shading and
  what Remove cuts are the present timeline's, over the clips the sheet was opened with.
- P16 [agent, rm4 ADR] `detect_silence` changes nothing and is not held to the sheet's ranges, only
  to a published ceiling. Its `voice_confidence` runs 0.1 to 0.9, default 0.5, which the sheet
  always uses; a value out of range, or given with `mode: "level"`, is refused by name.
- P17 [owner asked 2026-12-28, #774] The sheet's count ("23 cuts · removes 00:00:04:12") and the
  time in its judged-by-level note are written in the project's Timecode.

## Not wanted
- N1 [measured, rm4 ADR] An adaptive ("Auto") threshold: it fixed the quiet microphone but cut
  9.5 s of a 10.4 s fixture under a hum.
- N2 [measured, silence.md ¶2] Hysteresis or level-based edge refinement: no edge moved by more than
  one 32 ms step, and the error is already inside the padding. Reopened only if padding goes to 0.
- N3 [agent, silence.md ¶5] A network model (Gemini) in the silence path: 1 s timestamps that drift,
  audio leaving the Mac, nothing provable. Such a model belongs to Remove Filler Words.
- N4 [measured, rm4 ADR] Apple's speech frameworks as the detector: `SpeechDetector` returned no
  results, word gaps swallowed up to 1.4 s of pause, SoundAnalysis put edges 0.22–0.30 s into words.
- N5 [measured, rm4 ADR] Averaging the model's score over a step instead of taking its highest:
  edges moved outward, into speech.
- N6 [owner 2026-11-12, #427] Shortening or removing a transition so a refused cut can go through:
  the cut is refused, never repaired.
- N7 [agent, #748] Refusing Remove because the project changed under the sheet, as other commands
  do: the sheet measures in one pass, so it measures again instead.
- N8 [agent, rm4 ADR] Other detectors: TEN VAD (a non-compete licence, not measured) and libfvad
  (half of speech missed in noise).

## Open
- Intent: no record says what the owner wants this to feel like (how aggressive, how much room
  tone, which recordings matter most). The paragraph above is a reading of the pages and rm4 ADR.
- The −40 dBFS default was picked on a fixture with digital silence that could show neither failure
  (rm4 ADR, Context) and was never re-chosen. Longer than 0.5 s and the three ranges (P14) have no
  decision record at all; the pages are their only source.
- Should Keep at ends drop to 0.05 s? Owed to a listening check (`docs/manual-checks.md` SIL-1);
  no answer is recorded.
- #736, #746 and #748 are recorded "Asked for by the owner": the ask is the owner's, the behaviour
  chosen is not attributed, so P8's last sentence, P13 and P15 are tagged `agent`. Owner to confirm.
- Never measured: singing, voice-like instruments, very high voices. The one real mixed recording
  in hand defeated the model and nobody has listened to it (rm4 ADR, Known limits).
- The Remove Silences page says Frame Job beeps instead of opening the sheet when there is nothing
  to measure, yet lists a sheet line "Nothing in this timeline is audible…". Which case is which?
