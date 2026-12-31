# Enhance Voice

Covers: Enhance Voice
Decision records: `designs/spec/11-decisions/audio-2.md` (AU-60..AU-65, AU-67; AU-68 and AU-69 for
the command run when a recording lands; AU-55 as amended by #387), `audio-4.md` (AU-150's
"solve pre-track", AU-159), `audio-5.md` (AU-162, AU-167, AU-168, AU-169),
`chrome-inspector-keys.md` (CI-10 as AU-169 amends it); `designs/adr/audio.md`; issues #853 (the
owner's answer of 2026-12-30 on its sheet) and #590 (the owner's answer of 2026-12-30). The
stages it sets (AU-20..AU-57, AU-66) belong to Clip sound tools, Normalize's own rules (AU-4,
AU-10..AU-17, AU-24) to Normalize and loudness, and the recorder's box to Screen recording.

## Intent
Frame Job is for someone who publishes video, is not an editor, and wants the tool to do the
editing work for them (the owner, 2026-12-29, `MAP.md`). Enhance Voice is that for sound: one
command that makes a spoken recording sound finished (`MAP.md`'s entry). It came from the owner's
goal of 2026-10-30, to turn a quiet USB desktop-microphone recording into usable audio for videos
(`designs/adr/audio.md`, "Context"): the recording exported at −41.67 LUFS with pauses close to
its noise floor. So one press measures the voice and its pauses, sets what a person would otherwise
set stage by stage, and lands the clip on the loudness asked for, leaving every setting ordinary,
visible and changeable (AU-60). What "finished" must sound like is in no record; see Open.

## Promises

The command (Clip ▸ Enhance Voice, the Volume section's button, `enhance_voice`):
- P1 [agent, AU-60] Clip ▸ Enhance Voice (after Normalize, no key), the Enhance Voice button under
  Normalize's and `enhance_voice` do one thing: measure each selected clip and write ordinary
  settings a person can see and change in each one's own section. It is offered where Normalize is:
  a selected clip that plays sound and is not a nest.
- P2 [agent, AU-60] It owns nine settings and overwrites each: the EQ's Rumble Cut, voice
  isolation, noise reduction, the gate, the leveler (AU-67), the de-esser, the compressor, the
  limiter and the volume. Hum removal, channels, pan, mono, fades, ducking, Mute, Keep pitch and
  the EQ's other parts stay as they are.
- P3 [agent, AU-60] It writes the clip's base settings, even with the playhead inside an action.
  Each clip is set from its own measurements, so two clips of a selection can differ, and any
  number of clips is one undo step, "Enhance Voice".
- P4 [measured, AU-64] A second press changes nothing, and so does Normalize at the same target
  afterwards. The owner ordered a first build's non-repeat fixed (2026-10-31); measured again, five
  renders of one clip were byte-identical, and a volume within 0.05 dB of the solved one is kept.

What it measures:
- P5 [agent, AU-61] It reads the clip before any setting it is about to write: its loudness and
  true peak over the part that plays, and every 10 ms whether the clip is speaking or pausing, from
  the speech saved on the media or else the speech detected on the Mac. It needs 1 s of speech, and
  0.5 s of pause to measure the noise between words.

What it sets:
- P6 [agent, AU-62] Always the EQ's Rumble Cut, a high-pass at 80 Hz, 24 dB/octave, on the clip's
  own EQ, which is taken out of bypass.
- P7 [agent, AU-62] Pauses whose median loudness is less than 45 dB under the clip's loudness are
  noisy: voice isolation goes on at 80 % with noise reduction off, at any speed (#387), and the
  gate at its defaults opens 10 dB above the pauses' median true peak, held between −40 and −6 dB
  relative to the clip's loudness. Quiet pauses turn all three off. With under 0.5 s of pause all
  three are left as they are, and the answer says why.
- P8 [agent, AU-67] The leveler goes on at its defaults when the speech's short-term loudness range
  (3 s stretches of the speech alone) is over 6 LU, and off at or under it. With under 3 s of
  speech it is left as it is.
- P9 [measured, AU-67] The 6 LU line was set against three readings: the owner's recording 4.610 LU
  (leveler off: its level is already even), a speaker moving off the microphone 13.144 LU, a steady
  voice 2.108 LU.
- P10 [agent, AU-62] The de-esser goes on at its defaults when at least 5 % of the speech has a hot
  "s" band (6 kHz and up, within 10 dB of the clip's loudness), else off.
- P11 [agent, AU-62] Always a compressor: 3:1, its threshold at the speech's median true peak, with
  makeup that gives back the loudness it takes, so the volume keeps its room under 3200 %.
- P12 [agent, AU-62] Always the limiter: the clip's own is kept with its ceiling at most −1 dBTP,
  else it gets the default. Every enhanced clip ends with its limiter on.
- P13 [owner 2026-10-31, AU-64] The volume is the one that takes the clip to the target as
  measured on the clip rendered through all of the above, as the export plays it, not worked out
  from a model. A press takes seconds on a long clip.
- P14 [agent, AU-64] The result is checked by rendering, to within 0.1 LU, at most three times, and
  the volume stops at 3200 %.
- P15 [measured, adr/audio] On the owner's 30 s recording: Rumble Cut, isolation at 80 %, a gate,
  a compressor and the limiter; the export at −15.98 LUFS and −1.0 dBTP for a −16 target, the
  pauses 28.12 dB below Normalize alone, two renders, the press 0.68 s.

The target:
- P16 [agent, AU-60] The button and the menu aim at the Normalize row's Target, −16 LUFS unless
  changed. `enhance_voice` takes its own `target_lufs`, −50 to −5, −16 by default, and never reads
  that row; a value outside the range is refused by name, never clamped.
- P17 [inferred] The row's target is used even when the row is set to Peak and its field is greyed
  out: Enhance Voice always aims at a loudness.

While it works:
- P18 [agent, AU-65] The button and the menu put up the Measuring Sound sheet: a bar, "Clip n of
  N…" and Cancel, which changes nothing.
- P19 [agent, AU-60] Nothing is written until every clip is measured. If the project changed
  meanwhile, nothing is written: the app beeps and the inspector's foot says to choose Enhance
  Voice again, and the tool's answer says to call `enhance_voice` again.

What it skips:
- P20 [agent, AU-60] A clip it cannot enhance is skipped with its reason and the rest are enhanced
  (X1's twist: not refused): one playing under 0.4 s, one quieter than −70 LUFS before or after its
  processing, one with under 1 s of speech, one whose loudness or speech is not analyzed yet, one
  whose reversed copy is still being made, one whose processing cannot be rendered.
- P21 [inferred] In the app a nest or a clip that plays no sound is left out of a selection without
  a word; `enhance_voice` names it among the skipped.
- P22 [agent, AU-60] With nothing to enhance the button and the menu beep and the tool answers
  "Nothing could be enhanced." with every reason.

What it reports:
- P23 [agent, AU-65] `enhance_voice` answers, per clip, what it measured, exactly the settings it
  wrote, one sentence per rule saying why, the volume, the renders it took and where the last
  render landed, and each skipped clip with its reason. It follows the timeline that is open.
- P24 [owner 2026-11-13, AU-167] A clip the renders leave more than 0.1 LU from the target is
  named, not passed over: `limited_by` is `verify_renders`, and the note and the clip's last reason
  give the likely cause.
- P25 [owner 2026-11-12, AU-168] When a limiter an action turns on is what held a clip short at
  3200 %, `limited_by` stays `max_gain` and the note names that limiter as the likely reason no
  volume reaches the target.
- P31 [agent, AU-168] The clip's last reason names that limiter too, in place of the ceiling's
  clause.
- P26 [owner 2026-11-12, AU-169] The app says it too: after a press, a sentence in the app names
  each clip left away from the target.
- P32 [agent, AU-169] The same sentence names each clip skipped.
- P27 [agent, AU-169] That sentence is at the inspector's foot: the clip by name and start time,
  how far off in LU, and the cause. A press that changes nothing beeps and starts "Enhance Voice
  changed nothing." It stays until the project changes or it is clicked.

What does not count, and where else it runs:
- P28 [agent, AU-150] It measures the clip, not the mix: the clip's fades, ducking and Mute
  (AU-64 (c)), and its track's volume, pan, compressor and limiter, do not count toward the target.
- P29 [agent, AU-159] Processing that one of the clip's actions switches on part-way through is
  left in place and is counted by the render the volume is solved on.
- P30 [agent, AU-68] The recorder's "Enhance the microphone when it lands" box and
  `record_screen`'s `enhance` run this same command on the recording's microphone clips, as its
  own undo step after the landing: the panel at the Normalize row's target under the Measuring
  Sound sheet, the tool at −16 LUFS. `screen-recording.md` holds the rest.

## Accepted limits
- L1 [measured, AU-162] On a clip at a constant speed other than ×1 with Keep pitch on, the sound
  is stretched after the limiter, so the preview and a stem can pass its ceiling: +1.73 dB over at
  ×1.5 under Enhance's gate and compressor. The export's master holds the file at −1 dBTP. Enhance
  reports the peak it measured and does not correct for it.
- L2 [inferred] The gate is fitted to the pauses, so on a voice with very soft word starts it can
  bite into them; the page says to listen and lower the gate's threshold.
- L3 [agent, AU-169] Anything that changes the project clears the foot's sentence, the steps that
  follow a landing's Enhance included.
- L4 [agent, adr/audio] The rules were proved on one real recording, the owner's; every other case
  (sibilance, an off-microphone speaker, hum, a room) was a synthetic fixture with a known answer.
- L5 [owner 2026-12-30, #853] The Measuring Sound sheet throws its measurement away when the
  project changed under it (P19), where X10 has a sheet follow the edit. Accepted as a limit for
  now; only a new sheet is held to X10.

## Not wanted
- N1 [owner 2026-10-31, AU-64] Working the volume out from a model of each stage in place of a
  render: it put a −16 target at −13.95 LUFS on the owner's recording, because cleaning the pauses
  changes what a loudness measurement counts.
- N2 [agent, AU-167] More than three checking renders: where a limiter holds the sound, more would
  not reach the target, and each renders the whole clip.
- N3 [agent, AU-60] An "enhanced" state, a strength, or anything else saved for the command itself:
  it is a composite that writes ordinary settings, and nothing records that it ran.
- N4 [owner 2026-12-30, #590] Rendering a Keep pitch clip's stretch ahead of time so its limiter
  holds the preview and stems: no. The exported file is already held (accepted as recommended).
- N6 [agent, AU-162] The reason recorded for N4: it would give every such clip the ramp sound's
  lead and lateness.
- N5 [agent, AU-169] The app's sentence as a Sound tab Status row or in the Measuring Sound sheet:
  a Status row is read from the project and could hold a press's result only by saving it, and the
  sheet is gone when the answer lands.

## Open
- Intent: what "finished" must sound like is defined only by manual check SE-38's ear test (clear
  and steady, natural pauses, no clipped word starts, no pumping), and no record says a person has
  run it, SE-41, SE-47 or REC-19. A session note of 2026-11-01 says "the owner wants a quiet desktop
  mic to come out at delivery loudness without manual fiddling"; it is not in a repo document. Is
  that the intent, and is the person a creator recording their own voice at a desk?
- The thresholds a person meets (45 dB for noisy pauses, isolation at 80 %, the gate 10 dB above
  the pauses, 6 LU for the leveler, 5 % for the de-esser, 3:1) are agent lines chosen against one
  real recording (L4). Does the owner accept them, and is a single press with no strength right?
- Enhance Voice never touches hum removal, though the Clip sound tools include it. No record says
  whether leaving a mains hum to the person was considered.
- The second press changing nothing rests on the same measurement every time (AU-61, AU-64 (i)).
  #613 saw one clip answer −29.118 and −27.885 LUFS on two instances, once, and #606 one render
  differ on a cold instance under load; neither is explained.
- Stale records, the page matching the app: the ADR and REC-19 still say "isolation or noise
  reduction", but since #387 Enhance never turns noise reduction on (AU-62 as amended); AU-60's
  title and AU-69 (c) say eight settings where AU-67 made them nine.
- `mcp/tools-audio` says it "overwrites only `eq`, …", which reads as the whole EQ; AU-60 and
  `audio/enhance-voice` have it write only the Rumble Cut and keep the EQ's other parts.
- Enhance Voice's target and Normalize's are one setting for the button (the Normalize row) and
  two for an agent (`target_lufs` on each tool); the export's Loudness target is a third. No record
  says whether they should follow each other.
