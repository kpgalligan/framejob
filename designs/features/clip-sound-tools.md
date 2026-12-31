# Clip sound tools

Covers: Clip sound tools
Decision records: `designs/spec/11-decisions/audio.md` (AU-2, AU-3; AU-20..AU-23 and AU-26, the
limiter; AU-30..AU-33 and AU-36..AU-39, the EQ and hum removal; AU-40..AU-49, the gate and the
de-esser), `audio-2.md` (AU-50..AU-57, voice isolation; AU-66, the leveler), `audio-3.md`
(AU-85..AU-88, the tools inside an action), `audio-4.md` (AU-140..AU-149, the voice effects;
AU-158, Clip ▸ Voice), `audio-5.md` (AU-162, AU-170), `audio-sync-2b.md` (SY-25, noise
reduction's delay), `deepening-5.md` (#541, under #526), `deepening-8.md` (#773),
`chrome-inspector-keys.md` (CI-3 as AU-88 narrows it); spec §4.3 and §5.2 (the compressor and
noise reduction, from M3); `designs/adr/audio.md`, `roadmap-01-m1-m3.md`, `effects-survey.md`
(E8); issue #590 (the owner's answer of 2026-12-30); issues #417, #421, #422, #877 and #879 (the
owner's answers of 2026-12-31). Channels (AU-34, AU-35), the volume and
animating sound belong to Clip volume, fades and pan; what Enhance Voice writes (AU-60..AU-65,
AU-67) to Enhance Voice; Normalize turning the limiter on (AU-24) to Normalize and loudness; a
track's compressor and limiter (AU-150..AU-156) to Track mixing and stems.

## Intent
Frame Job is for someone who publishes video, is not an editor, and wants the tool to do the
editing work for them (the owner, 2026-12-29, `MAP.md`). These are the settings Enhance Voice sets
for that person, there to be set by hand (`MAP.md`'s entry). They came from the owner's goal of
2026-10-30: to turn a quiet USB desktop-microphone recording into usable audio for videos, and to
know what a professional-grade editor's audio toolset holds (`designs/adr/audio.md`, "Context").
For it the owner lifted the earlier rule of no EQ and no Apple audio units (AU-2). The tools are a
closed set in one fixed order (AU-3), and each is an ordinary setting on the clip that a person
or an agent can read and change. Who is expected to set them by hand, and what the voice effects
are for, is in no record; see Open.

## Promises

The chain and its doors:
- P1 [owner 2026-10-30, AU-3] The EQ, hum removal, isolation, noise reduction, the gate, the
  de-esser, the compressor and the limiter are each off by default and do nothing while off. The
  tools run in one fixed order (`clip-volume-fades-and-pan.md` P1 and P2 hold the order itself).
- P56 [agent, AU-66] The leveler and the voice effect, which came after that choice, are off by
  default and do nothing while off as well (AU-140).
- P2 [agent, AU-38] The Sound tab's sections from Voice Isolation down read in that order, so
  each tool hears what the sections above it left.
- P3 [owner 2026-10-30, AU-3] The EQ, hum removal, the gate, the de-esser and the limiter are
  Frame Job's own and run live, beside the compressor. Apple's built-in units are used only for
  Voice Isolation and the voice effects, which are worked out ahead of time.
- P4 [agent, roadmap-01-m1-m3] Playback and an export run a clip's tools through the same
  processing, so what a tool does in the preview is what the file gets.
- P5 [agent, AU-37] No tool has a command or an agent tool of its own: each is a section of the
  Clip tab's Sound sub-tab and a key of `set_audio`, and Clip ▸ Voice is a second way to the
  voice effect. Paste Attributes carries them all with the Audio group.
- P6 [agent, AU-21] Through `set_audio` an empty object turns a tool on at its defaults and `null`
  turns it off. A value outside its range and an unknown key are refused by name and change
  nothing.
- P7 [agent, AU-26] Ticking a tool's box writes its defaults, and Reset in the section's header
  turns the tool off. The header reads a summary, such as "−1.0 dBTP", "2 on", "bypassed" or "off".
- P8 [inferred] Unticking the leveler, the compressor, the limiter or one part of the EQ throws
  its settings away, so ticking it again starts from the defaults. The EQ's Bypass switches the
  EQ off and keeps them.
- P9 [agent, AU-86] With an action selected a tool's controls set where the action ends
  (`actions.md` P12). Numbers glide across it; a tool turning on or off, the EQ's Slope and
  Bypass, the hum's Mains and Harmonics and the leveler's Response change at its end. The voice
  effect never animates (`actions.md` P14).
- P10 [agent, AU-46] None of the tools does anything on a nest clip: the setting is accepted and
  reaches nothing (`nests.md` L6), and each page says to open the nest and set it on the clips
  inside. A freeze frame has no sound settings at all (`freeze-frame.md` P10). (Until P57 is
  built.)
- P57 [owner 2026-12-31, #877] The sound controls that reach nothing on a nest clip (pan, EQ,
  voice isolation and the others) are refused too, as the picture controls are (`nests.md` P47).
  (Accepted as recommended. Not yet built.)

Voice Isolation:
- P11 [agent, AU-56] Isolate voice turns isolation on at an Amount of 80 %. Amount runs 0 to
  100 % (quick picks 50, 80, 100); above 0 is on and 0 is off. It runs on the Mac with Apple's
  voice model: no key, no upload, and no key ever stands in its way (CJ-3).
- P12 [measured, AU-56] At 80 % the pauses between words drop by about 14 dB and keep a little of
  the room; at 100 % they are silent. Isolation also reduces room echo (the late tail down 5.3 dB
  in a room with a 0.6 s decay), and the section says "Also reduces room echo".
- P13 [agent, AU-53] The isolated voice is worked out once per clip, in the background. Until it
  is ready the clip plays without it, and the editor switches over by itself. At normal speed a
  new Amount is heard at once, with no new render; a trim or a slip renders again.
- P14 [agent, AU-55] Isolation works at any speed, on a speed ramp and on a reversed clip once its
  reversed copy is ready (#387): the voice is isolated first, then retimed with the clip. There a
  new Amount takes a moment, the clip playing without isolation meanwhile, and a speed change that
  plays the same part of the file does not isolate again.
- P15 [agent, AU-56] Status reads Off, "Rendering…", Ready, "Plays no sound" (a clip faster than
  ×12), "Waits for the reversed copy", or "Not rendered:" and a reason.
- P16 [owner asked 2026-12-28, #773] Voice Isolation's and Voice Effect's Status describe the one
  selected clip with sound, whatever else is selected with it. Several clips with sound read "—".
- P17 [agent, AU-57] An export waits for every isolated voice and every voice effect, reading
  "Preparing" and the file's name, and stops naming the clip when one cannot be made ("Clip 12's
  isolated voice could not be rendered:" and the reason). No file is written without them
  (`export.md` P28).
- P18 [agent, AU-54] Voice Isolation and Noise Reduction can both be on; noise reduction then
  works on the isolated sound.

Voice effects:
- P19 [agent, AU-140] A clip has one voice effect at a time, of sixteen in four groups: Voice
  (Pitch, High, Deep, Robot), Tone (Bass, Treble, Bright, Telephone, Radio), Character (Lo-Fi,
  Distorted) and Space (Echo, Room, Hall, Plate, Cathedral).
- P20 [agent, AU-140] Amount is 0 to 100 %, 100 % to start. Pitch is −12 to 12 semitones, and
  only Pitch, High and Deep use it, starting at 0, +5 and −5. An Amount of 0, or Voice: Pitch at
  0 semitones, changes nothing (AU-141).
- P21 [measured, AU-141] Every effect keeps the clip at about the loudness it had, so switching
  effects does not jump in level: at full Amount each of the sixteen measured within 0.01 LU of
  the owner's recording without one.
- P22 [agent, AU-146] Choosing from the Effect list keeps the Amount and sets Pitch back to the
  effect's own; None forgets the Amount. With several clips selected the list gives every one the
  first clip's whole effect.
- P23 [agent, AU-158] Clip ▸ Voice (after Look, no key) lists the sixteen under their four
  headings, then None. A choice goes on every selected clip with sound: each keeps its own Amount
  (100 % where it had no effect), Pitch goes back to the effect's own, and it is one undo step,
  "Voice Effect".
- P24 [agent, AU-158] In that menu a checkmark marks the effect every such clip has and a dash
  one that only some have. A choice that changes nothing beeps and makes no undo step.
- P25 [agent, AU-143] On an isolated clip the effect is made from the isolated voice, at the
  clip's own Amount and never an animated one (AU-88). So it waits for that render, and a new
  isolation Amount makes the effect again. Everything later in the chain works on the effected
  sound.
- P26 [agent, AU-145] The effect is rendered in the background as isolation is, at any speed, and
  the clip plays without it until it is ready. A new effect, Amount or Pitch, a trim or a slip
  renders again; moving the clip does not. Its Status uses Voice Isolation's words.
- P27 [agent, AU-140] An agent sets `voice` with a `kind`, an `amount` (1 when left out on a clip
  with no effect) and a `pitch`. A new `kind` keeps a stored `pitch` unless `pitch: null` is sent
  with it, where the Effect list always goes back to the effect's own. A patch with no `kind` on
  a clip with no effect is refused.

EQ and hum removal:
- P28 [agent, AU-31] The EQ has seven parts, heard in this order: High-pass, Low shelf, Band 1, 2
  and 3, High shelf, Low-pass. Frequency is 20 to 20,000 Hz, Gain −24 to +24 dB, Q 0.1 to 10 and
  Slope 12 or 24 dB/octave. Bypass silences the EQ and keeps its settings.
- P29 [agent, AU-38] In the inspector the parts start at 80 Hz and 12 dB/octave (High-pass),
  100 Hz, then 300, 1,000 and 4,000 Hz, 8,000 Hz, and 12,000 Hz and 12 dB/octave (Low-pass), with
  every Gain at 0 dB and every Q at 1. From an agent a band turned on at its defaults starts at
  1,000 Hz, whichever band it is (AU-31).
- P30 [agent, AU-32] Three presets, in the inspector only, each set one part and turn Bypass off,
  so they combine: Rumble Cut (High-pass at 80 Hz, 24 dB/octave), De-mud (Band 1 at 300 Hz, −3 dB,
  Q 1) and Presence (Band 3 at 4 kHz, +3 dB, Q 1). A preset replaces what its part held.
- P31 [agent, AU-36] The section draws what the EQ and the hum notches do together, from 20 Hz to
  20 kHz. The curve is greyed while bypassed, is not drawn when the selected clips differ, and
  shows the result only.
- P32 [agent, AU-33] Remove hum starts at 60 Hz, 30 dB deep, with 4 harmonics. Mains is 50 or
  60 Hz, Depth 6 to 60 dB and Harmonics 1 to 8.
- P33 [measured, AU-33] Each notch is about a tenth of the mains frequency wide at any Depth, so
  the voice between the notches is left alone: the notches read within 0.03 dB of the Depth, and
  the sound midway between two of them 0.10 dB down.
- P34 [inferred] The EQ's Bypass leaves hum removal on, though its notches are drawn on the EQ's
  curve.

Noise Reduction:
- P35 [agent, spec §4.3] Remove noise runs 0 to 100 %, off at 0. It follows the noise floor of the
  clip itself, so it asks for no sample of the noise; it works under speech as well as between
  words, and it is not a gate.
- P36 [inferred] Its Depth readout gives the most any part of the sound can be turned down: "off",
  then 2, 6 and 12 dB at most at 25, 50 and 75 %, and "floor removed" at 100 %. It never takes
  away more than the noise it found.

Gate, leveler and de-esser:
- P37 [agent, AU-41] The gate's and the de-esser's Threshold and the leveler's Target are in dB
  from the clip's own measured loudness, the Volume section's Loudness figure, so one setting
  suits a quiet recording and a loud one. A trim, a pan change or another channel choice moves
  that loudness; the Volume slider and the other tools do not.
- P38 [measured, AU-41] On the owner's recording, at −41.67 LUFS, the default gate opens at
  −51.67 dBFS, between its pauses (−64.3 dBFS) and its speech (−43.2 dBFS). It took the pauses
  down by 12.39 dB and left the speech as it was (`designs/adr/audio.md`).
- P39 [agent, AU-43] Gate pauses starts at Threshold −10 dB (−40 to 0), Ratio 4:1 (1 to 20), Range
  20 dB (1 to 80), Attack 1 ms (0 to 100), Hold 50 ms (0 to 500) and Release 100 ms (1 to 2,000).
  It turns the pauses down and never cuts them out.
- P40 [agent, AU-45] Reduce sibilance starts at Frequency 6,000 Hz (2,000 to 12,000), Threshold
  0 dB (−30 to +20) and Range 6 dB (1 to 24). It reacts in 1 ms and lets go over 60 ms, and those
  two times cannot be changed (AU-44).
- P41 [agent, AU-44] The de-esser turns down only the band above its Frequency and never makes any
  frequency louder: 2.5 dB of a 6 dB Range right at the Frequency, the whole Range about an octave
  above.
- P42 [owner 2026-10-31, AU-66] The leveler looks ahead: its gain is worked out ahead of time from
  the clip's loudness and speech, so each phrase starts at its own level.
- P43 [measured, adr/audio] On a test recording of a speaker moving off the microphone it took the
  speech's loudness range from 13.63 LU to 2.32 LU.
- P44 [agent, AU-66] Ride the level starts at Target 0 dB (−20 to 10), Max Boost 12 dB and Max Cut
  12 dB (each 0 to 24) and Response 2 s (0.5 to 10). The Target is 0 dB at the clip's own
  loudness, and a Max Boost or Max Cut of 0 dB never turns anything up, or down.
- P45 [agent, AU-66] A pause in the speech of half a second or more ends a phrase. The gain holds
  through a pause and moves to the next phrase's level in the pause's last quarter second, and a
  phrase with under 1 s of speech takes the level of a longer phrase beside it.
- P46 [agent, AU-66] The leveler reads the speech found on the Mac, or the speech saved for Duck
  by Speech. It sounds the same in the preview and in an export, from wherever playback starts,
  and nothing carries across a cut or a seek.
- P47 [agent, AU-42] Until the clip's loudness is measured, and for the leveler its speech found,
  the clip plays without the gate, the leveler and the de-esser, and the preview picks them up by
  itself. An export waits for them, at most five minutes, then stops naming the clip (`export.md`
  P28, `media-analysis.md` P39).
- P48 [agent, AU-48] Each of the three has a Status and a Loudness readout. Status says where the
  tool acts ("Opens above −31.8 dBFS", "Acts above …", "Aims at −41.7 LUFS"), what it waits for,
  or why it is not working: the clip is too short (under 0.4 s), too quiet or plays no sound, or
  its sound can't be read.
- P49 [agent, AU-66] The leveler's Status adds "Waits for its speech", "no phrase with 1 s of
  speech" and "speech detection is unavailable". A clip a tool cannot measure plays and exports
  without that tool, and the export does not wait for it.
- P50 [owner 2026-11-10, #541] Everything a person or a caller reads spells Leveler, leveler and
  leveling, the documentation's pages included. The key stays `leveller`.

Compressor and limiter:
- P51 [agent, spec §5.2] Smooth volume levels starts at Threshold −18 dB, Ratio 3:1, Attack 10 ms,
  Release 200 ms and no Makeup. Its threshold is a fixed level, not a distance from the clip's
  loudness, and it acts before the clip's volume, fades and ducking (spec §4.3).
- P52 [inferred] The inspector takes Threshold −60 to 0 dB, Ratio 1 to 20, Attack 0 to 200 ms,
  Release 10 to 2,000 ms and Makeup 0 to 24 dB. An agent's `attack` and `release` are held only
  to 0 or more.
- P53 [agent, AU-21] Limit peaks starts at a Ceiling of −1 dBTP (−24 to 0) and a Release of 100 ms
  (1 to 1,000). It is a true-peak limiter, last in the clip's chain.
- P54 [agent, AU-22] The Ceiling is where the clip's peaks land after its Volume setting: turning
  the volume up makes the limiter work harder and does not pass the ceiling, and fades and
  ducking only turn a clip down. Normalize and Enhance Voice turn the limiter on themselves
  (`normalize-and-loudness.md` P5, `enhance-voice.md` P12).
- P55 [owner asked 2026-12-25, #834] On a clip at another speed with Keep pitch on, the noise
  reduction, the compressor and the limiter do not start again part-way through the clip, and an
  animated setting or a cut changes the sound at its own moment.

## Accepted limits
- L1 [agent, AU-22] A clip's limiter holds that clip alone. These can pass its ceiling: two limited
  clips that overlap, a clip whose volume an action raises above its own setting, a clip in a nest
  whose volume is above 100 %, a clip on a track turned up (AU-103), and the first moments after a
  hard cut from a louder clip. The export's master limiter holds the file; the preview and a stem
  have none.
- L2 [measured, AU-162] At a constant speed other than ×1 with Keep pitch on, the sound is
  stretched after the limiter, which can lift a peak back over the ceiling in the preview and in a
  stem: +0.43 dB at ×1.5, +1.15 dB at ×0.5, and +1.73 dB at ×1.5 under a fuller chain. With Keep
  pitch off, or on a speed ramp, the limiter holds.
- L3 [agent, AU-23] The limiter looks ahead by 3.3 ms and Frame Job makes up for it: on a track
  with a limited clip, one limited only by an action included, every clip starts 3.3 ms early. A
  clip that starts within the first 3.3 ms of the timeline loses that much of its start, and the
  track's last 3.3 ms are not heard.
- L4 [agent, SY-25] Noise reduction does the same with 10.7 ms, and at a cut between clips of
  different amounts it switches 10.7 ms early.
- L5 [agent, AU-170] On a clip at another speed with Keep pitch on, those two delays are made up
  for in timeline time, so the sound sits out of place by a part of them, as it did before P55.
- L6 [measured, AU-55] Two clips cut from one take are isolated separately, so the sound at the
  join can differ slightly: about −30 to −50 dB, never shown to be audible.
- L7 [agent, AU-148] A voice effect starts fresh at a cut and its tail ends with the clip, so a
  reverb or an echo neither carries across a join nor rings into the next clip. On a clip with a
  speed change it is retimed with the clip: at ×2 an echo's repeats come twice as close.
- L8 [agent, AU-148] On a stereo file a reverb or an echo mixes the two channels, so the channel
  choice picks from the effected pair. The waveform, the Loudness readout and Remove Silences hear
  the clip without its effect or its isolation (`remove-silences.md`).
- L9 [agent, AU-57] An agent cannot read a render's Status: it is not in `get_project` (X3's
  twist). An export still waits for the render.
- L10 [measured, AU-30] At a cut between two clips, and where an action switches a setting, the
  EQ changes with no glide; the click that makes was measured at −79 dB.
- L11 [inferred] The gate does not look ahead, so a loud start after a long pause can lose its
  first moment while the gate opens, about a millisecond at the default Attack. There is no way to
  listen to only what the gate takes away.
- L12 [inferred] Noise reduction cannot remove a sound that is not steady, such as a door slam or
  a cough, and a long held note may come to be treated as noise.
- L13 [agent, AU-55] A clip with a speed change that is isolated or carries an effect keeps four
  sound files in the project's cache, about 11.5 MB a minute each in mono.

## Not wanted
- N1 [owner 2026-10-30, AU-3] A list of stages per clip, or a chain the person puts in order: the
  tools are a closed vocabulary, as every other effect is.
- N2 [owner 2026-12-30, #590] Preparing a Keep pitch clip's sound ahead of time so that its
  limiter holds the preview and stems (L2): no. The exported file is already held by the export's
  own limiter (accepted as recommended).
- N3 [agent, AU-162] The reason recorded for N2: it would move every Keep pitch clip onto the
  speed ramp's renderer, with its lead and its lateness.
- N4 [measured, AU-56] A separate control for room echo: isolation already reduces it (P12).
- N5 [measured, AU-66] A leveler that rides the level as the sound plays: the first build held its
  gain through each pause, so a phrase after a change of distance started up to 12 dB off for
  about 3 s.
- N6 [agent, AU-44] A de-esser that turns the whole voice down on every "s": it lisps.
- N7 [measured, AU-44] A de-esser that subtracts the sibilant band from the sound: it made the
  band louder, +2.6 dB at 6 kHz for a 6 dB Range.
- N8 [measured, AU-33] Hum notches of one fixed sharpness: stacked, they cut the voice between the
  harmonics, by 2.6 to 2.8 dB at 60 Hz with four and by up to 14.9 dB at 50 Hz with eight.
- N9 [agent, AU-45] A fixed level for the gate's and the de-esser's thresholds: it would never act
  on a quiet recording, which is what failed on the owner's microphone (`designs/adr/audio.md`).
- N10 [agent, AU-55] Isolating a clip's sound after its speed change: Apple's model would hear a
  pitch-shifted voice with Keep pitch off, and would run again after every speed edit.
- N11 [agent, AU-158] A submenu per group under Clip ▸ Voice: a submenu's parent item cannot
  carry the checkmark.

## Deferred
- D1 [owner 2026-12-31, #417] Separating a clip's dialogue from its background, or music into
  its parts: deferred, wanted later. "Defer as long as we have the issues. I do want to get back
  to these as later features." It waits on the owner taking it up; the issue stays open.
- D2 [owner 2026-12-31, #421] A live spectrum display of the playing mix: the same answer.
- D3 [owner 2026-12-31, #422] Repairing a click by redrawing the waveform: the same answer.

## Open
- Intent: the entry says these are what Enhance Voice sets, by hand, and Frame Job is for someone
  who is not an editor. No record says who is expected to open ten sections of dynamics and EQ:
  the person who outgrows one press, an agent, or both. Is setting them by hand a job Frame Job
  should make easy, or is it enough that the settings can be seen and corrected?
- Intent: the voice effects (#123) were deferred by the owner on 2026-09-15 and built as a phase
  of the audio road map, where the owner's choices of 2026-10-30 name them only as a use of
  Apple's units (P3). No record says what they are for, or whether sixteen fixed effects with no
  settings beyond Amount and Pitch is the range wanted.
- The order the owner accepted on 2026-10-30 put "isolation or noise reduction" after the hum
  notch. AU-54 moved isolation to the head of the chain and let both run together, AU-143 put the
  voice effect second, and AU-66 put the leveler between the gate and the de-esser. Each is an
  agent's amendment; the owner was not shown the order as it is now, and on 2026-12-31 left it as
  an agent's default (#879).
- The defaults a person meets were chosen against one real recording, the owner's, and synthetic
  fixtures: isolation at 80 %, the gate at −10 dB, the de-esser at 0 dB, the presets' ±3 dB
  (AU-32 says they were not measured), the leveler's 12 dB limits. Manual checks SE-27, SE-28,
  SE-29, SE-31, SE-32, SE-37, SE-41, SE-45 and SE-46 are where a person hears them, and no record
  says any has been run. Does the owner accept the defaults?
- On a nest clip every tool here is accepted and does nothing (P10) until the P57 line is built.
  Their readouts also disagree on a nest: Voice Isolation reads "Off", the gate "Not gating: no
  sound", the leveler "—". Whether the Sound tab hides those sections on a nest clip, as the
  owner chose for the picture sections (`nests.md` P48), was not asked.
- Hosting third-party Audio Unit plug-ins: AU-2 put it out (the owner, 2026-10-30), and CJ-1
  lifted that non-goal on 2026-11-01, leaving it as "current design: none is hosted". It is
  neither wanted nor turned down, and has no issue. The audio survey's other candidates that
  would sit beside these tools (#417, #421, #422) are now the D1 to D3 lines.
- AU-148 and the ADR's "Known limits" say Normalize's reading is of the dry media;
  `audio/voice-effects` has Loudness Normalize measure through the effect, which matches the app
  (`normalize-and-loudness.md`'s Open holds the same note).
- AU-3 as written still gives the first order and "isolation or noise reduction"; AU-48 lists the
  gate's Status without "Its sound can't be read" (#736 added it). Stale text, the pages matching
  the app.
- `audio/de-esser` says the de-esser takes "about 5.5 dB an octave above" of a 6 dB Range, where
  AU-44 says the full Range is reached there.
- With no decision record of their own: noise reduction's Depth readout and its figures (P36),
  the inspector's compressor ranges and the agent's unbounded `attack` and `release` (P52), what
  unticking forgets (P8), the EQ's Bypass leaving the hum on (P34), and the two inferred limits
  (L11, L12).
- The telephone effect reads +3.3 dB at 3 kHz, under the first sketch's figure; the ADR leaves a
  larger lift as the owner's change to AU-141 once SE-32 has been heard.
