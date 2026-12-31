# Track mixing and stems

Covers: Track mixing and stems
Decision records: `designs/spec/11-decisions/audio.md` (AU-2), `audio-3.md` (AU-100..AU-109, with
#394 inside AU-108), `audio-4.md` (AU-150..AU-156), `deepening-4.md` (#470), `deepening-5.md`
(#531, #395); spec §4.4 (the header's switches, the mix panel, a track's own menu), §5.2 (a
track's `solo`, `volume`, `pan`, `compressor` and `limiter`), §6c (`set_track`), §7.2 (mute and
solo in the mix) and §7.8 (stems); the ADRs `audio` (AP10, AP10b, AP10c and spike S3) and
`roadmap-02-ten-phases` (solo). Mute has no §11 entry: the spec sections are its record. Issues
#423, #839, #891 and #879 (the owner's answers of 2026-12-31).

## Intent
A person works on the mix a whole track at a time: hears one part by itself (mute and solo),
balances a music bed against a voice-over without touching each clip
(`audio/track-volume-and-pan`), evens out a whole voice-over or holds a music bed under a ceiling
(`audio/track-dynamics`), and hands each track's sound to another editor to mix or master
(`export/stems`). Volume, pan, the compressor, the limiter and stems came from the owner's audio
pass of 2026-10-30, whose goal was usable audio from a quiet desktop microphone and to know what
a professional editor's audio toolset holds (`designs/adr/audio.md`), and which lifted spec §1's
"no mix buses" (AU-2). Frame Job is for someone who publishes video and is not an editor
(`MAP.md`); how that person is meant to meet a mixer's controls is in no record; see Open.

## Promises

Mute and solo:

- P1 [agent, spec §4.4] A track's header has a speaker switch (mute) and a headphones switch
  (solo). Track ▸ Mute Audio and Track ▸ Solo set them on the current track (`tracks.md` P13), and
  the track's own menu on the track clicked.
- P2 [agent, spec §5.2] While any track is soloed, every track beside it that is not soloed is
  silent; several tracks can be soloed at once. Mute wins: a track both muted and soloed stays
  silent.
- P3 [agent, spec §5.2] Solo does not look at what is on the track: a soloed track with nothing
  to hear on it still silences the rest.
- P4 [agent, spec §7.2] Mute and solo touch sound only: a silenced track still draws (Hide Video
  is the picture's switch, `tracks.md` P15). They are saved in the project, so the preview and
  every export are silenced alike, and a silenced track is not in the exported mix.
- P5 [agent, spec §7.2] A solo reaches only the tracks beside it: on a timeline track it silences
  the other timeline tracks, a nest playing on one of them included; inside a nest it silences
  only that nest's other tracks. Muting the track a nest clip sits on silences everything inside.
  What a new nest's tracks copy is `nests.md` P2 and P3, and the solo left behind is its L5.
- P6 [inferred] Under a solo the waveforms on silenced tracks draw faded, as on a muted track,
  while their speaker switches stay unlit: a speaker shows the track's own setting, not what a
  solo does to it.
- P7 [inferred] Each click is one undo step, "Mute Track" or "Solo Track". Neither command has a
  key, and ⌥-clicking a switch does what a click does. (Solo's checkmark is `tracks.md` P14.)

Track volume and pan:

- P8 [agent, AU-105] The header's fifth switch (the sliders), Mix… in the track's own menu and
  Track ▸ Mix… (the current track; no key) open the Track Mix panel beside the header: Volume,
  Pan, Compressor, Limit peaks and Reset. The switch is lit while any of the four is set
  (AU-155).
- P9 [inferred] There is one panel per timeline and no mixer window. Opening it on another track
  closes the first; so does clicking away, and anything that takes its track away: removing the
  track, undoing it away, or going into or out of a nest.
- P10 [agent, AU-105] Volume is a slider and a field in dB, from Off (at −60) to +12, 0 by
  default, with quick picks −12, −6, −3, 0, +3 and +6. Pan runs −100 (left) to 100 (right), 0 by
  default, with quick picks −100, −50, 0, 50 and 100.
- P11 [inferred] A number typed outside a field's range goes to the nearest end of it. Beside
  Volume a readout gives the level as a percentage, or "Off".
- P12 [agent, AU-103] Track volume multiplies what is on the track: a clip at 200 % on a track at
  −12 dB plays at −6 dB, and a muted track is silent whatever its volume. A clip inside a nest is
  scaled by its own track's volume and by that of the track each nest clip around it sits on.
- P13 [agent, AU-103] The preview, every export, the level meter and Remove Silences hear track
  volume (`remove-silences.md` P5). Normalize, the Loudness readout and a clip's limiter read the
  clip and do not (`normalize-and-loudness.md` P6), so a track turned up can take a limited clip
  past its ceiling.
- P14 [agent, AU-104] Pan is a balance that keeps the loudness steady as it moves. It applies
  after each clip's own pan and the two multiply; it does nothing to a mono source. Mix to mono
  on a nest clip folds everything inside, so the pans of the tracks inside no longer apply.
- P15 [measured, AU-100] A track's volume and pan sound the same in the preview and in an export
  (spike S3: within −145 dB).
- P16 [agent, AU-102] Volume and pan are saved per track, on the timeline's tracks and a nest's
  alike. Each is one value for the whole track and cannot change over time: a track has no
  actions (AU-150).
- P17 [agent, AU-105] A drag, a typed value or a quick pick is one undo step, "Track Volume" or
  "Track Pan". Reset is "Reset Track Mix": volume to 0 dB, pan to the centre, and the compressor
  and limiter off (AU-155).
- P18 [inferred] Inside an open nest Reset puts back volume and pan only, and it is greyed out
  when there is nothing to reset.

A track's compressor and limiter:

- P19 [owner 2026-10-30, AU-2] Track and bus processing is part of Frame Job: spec §1's "no mix
  buses" was lifted.
- P20 [agent, AU-155] Under Pan the panel has a Compressor (Threshold, Ratio, Attack, Release,
  Makeup) and Limit peaks (Ceiling, Release), both off by default, each row a slider and a field
  with a clip's own units, ranges, defaults and quick picks: −18 dB, 3:1, 10 ms, 200 ms and 0 dB;
  −1 dBTP and 100 ms.
- P21 [inferred] Ticking one turns it on at its defaults. Unticking throws its settings away, so
  ticking again starts from the defaults.
- P22 [agent, AU-151] Both act on the track's whole sound: every clip on it, after each clip's own
  processing, volume, fades, crossfades and ducking, and after the track's volume and pan. The
  compressor runs first. So turning the track down turns down what reaches them, and the
  limiter's ceiling is the true peak the track hands the mix.
- P23 [agent, AU-151] A nest's whole mix plays through the track its nest clip sits on, so a
  compressor or limiter there acts on everything inside the nest together: that track is the
  nest's bus. (A master compressor is turned down for this reason, `normalize-and-loudness.md`
  N4.)
- P24 [agent, AU-150] Only the timeline's tracks have them. Inside an open nest both sections are
  greyed out, with the tooltip "A nest's mix plays through the dynamics of the track that holds
  it." (AU-155), and nesting copies none (`nests.md` P3).
- P25 [agent, AU-152] An export plays each track that has one through its compressor and limiter
  by itself, before the tracks are mixed, and a stem of that track includes them. The master
  limiter still runs over the mix afterwards.
- P26 [measured, AU-100] In the export a track's compressor and limiter are exact (spike S3: the
  per-track mixes within −147.7 dB of the reference).
- P27 [agent, AU-153] A track with a limiter plays 3.3 ms later in the preview, and Frame Job
  places it 3.3 ms earlier to match, so it stays in sync.
- P28 [agent, AU-150] Normalize, the Loudness readout, Enhance Voice and Match Audio work on the
  clip, before the track, and hear neither (`enhance-voice.md` P28). A scrub does not play them
  (`playback-and-preview.md` P17).
- P29 [agent, AU-155] Turning one on or off, a drag or a typed value is one undo step, "Track
  Compressor" or "Track Limiter".

Stems:

- P30 [owner 2026-10-30, AU-101] Stems are separate files: each stem is a file of its own.
- P31 [agent, AU-108] Stems are offered on the three audio-only formats (M4A, WAV, AIFF). The
  Export sheet's Stems row, under Bit depth, reads None, One per Track or One per Track Name; on
  any other format it is greyed out.
- P32 [inferred] None is the default. The row keeps the last choice while it is greyed out, and
  the sheet remembers it with the rest of the last export (a preset stores it, `export.md` P37).
  With no track heard, Export… and Add to Queue are greyed out and the sheet shows P33's
  sentence.
- P33 [agent, AU-108] Only a track that is heard gets a stem: not a muted track, not a track
  silenced by a solo, and not a track with no sound on it. With none heard nothing is written,
  and the sentence is "stems: no track is heard, so there is no stem to write".
- P34 [agent, AU-108] One per Track Name puts tracks whose names match in one file, named as the
  first of them is spelled. The match ignores case, spaces at either end, and whether an accented
  letter was typed as one character or as a letter and an accent (#394). A track with no name
  gets its own file.
- P35 [agent, AU-108] A stem sits beside the mix, in its format and over its range, named
  `<mix> - <track name>`: `Mix - Dialogue.wav`. An unnamed track is `Track N`, a `/` or `:` is
  written `-`, and a name an earlier stem holds gets ` (Track N)`, then ` (Track N, 2)`, so no
  two stems share a file.
- P36 [agent, AU-108] An existing file at a stem's name is replaced without asking; the save panel
  asks only about the mix. A stem that would replace one of the project's own media files stops
  the job before any stem is written: "The stem “Mix - Dialogue.wav” would replace media this
  project uses; export under another name."
- P37 [agent, AU-108] A stem is pre-master: its tracks' sound exactly as the mix plays it, with
  the clips' and tracks' volume, pan, fades, ducking and effects and the track's compressor and
  limiter, but with no loudness target and no master limiter. It is clipped only at full scale,
  so it can peak higher than the mix.
- P38 [measured, AU-109] The stems added together are the mix, to within rounding (2 of the
  smallest steps at 24 bits), wherever the master neither raised the level nor limited a peak.
- P39 [agent, AU-108] One job writes the mix, then each stem, and its progress counts them. The
  finish line reads "Exported “Mix.wav” and 3 stems.", and its loudness figures are the mix's
  (`export-queue.md` P8 has the row's order). A stem has no chapters (`markers.md` P29).
- P40 [agent, #531] The mix and the stems are put in place only when every one of them is
  complete, the stems first; a cancel or a failure removes everything the job wrote and leaves
  existing files as they were (`export.md` P27 is the rule for every export). If a file cannot be
  replaced as the job finishes, the stems already put in place stay.

An agent:

- P41 [agent, AU-102] `set_track` sets what the header and the panel set (`tracks.md` P22):
  `muted` and `solo` as true or false, `volume` as a linear gain from 0 to 4 (1 is 0 dB, 4 is
  +12 dB, 0 is silent) and `pan` from −1 to 1. A value outside its range is refused naming the
  range ("volume must be between 0 and 4, not 5"), where the panel's field goes to the nearest
  end.
- P42 [agent, AU-150] `set_track`'s `compressor` and `limiter` each take the whole setting: what
  an object leaves out goes to its default, and `null` turns it off. A value that is no object,
  an unknown key, a mistyped member and a number out of range are each refused by name, and so is
  either one inside a nest: "a track's compressor or limiter has no meaning inside nest 5".
- P43 [agent, AU-108] `export` takes `stems`, `tracks` or `names`. Another word, a format with no
  stems ("… has no stems; stems applies to audio_m4a, audio_wav and audio_aiff") and no track
  heard are each an error that writes nothing. `export_status` lists each stem's name, tracks and
  path when the job is done.
- P44 [owner 2026-12-31, #891] The Export sheet names the tracks that will not be heard when a
  Solo is left on. (Accepted as recommended. Not yet built: only `audio/mute-and-solo` warns.)
- P45 [owner 2026-12-31, #891] The Export sheet lists the files a stems export would replace.
  (Accepted as recommended. Not yet built: P36.)

## Accepted limits
- L1 [owner 2026-10-30, AU-100] In the preview a track's compressor and limiter stay approximate,
  and Frame Job says so.
- L2 [measured, AU-100] The size of L1 (spike S3): a track limiter's ceiling up to +0.85 dB over
  through a crossfade, and a nest's bus off by +1.4 to +1.8 dB, where the export is exact (P26).
  Where a track's clips do not overlap the preview is exact too (AU-153). The Loudness Meter's
  note says it (`normalize-and-loudness.md` P26), and so does `audio/track-dynamics`; an exact
  preview is `playback-and-preview.md` D2 (#391).
- L3 [measured, AU-162] A stem can carry a clip at another speed with Keep pitch on up to about
  1.7 dB over that clip's limiter's ceiling (`enhance-voice.md` L1); holding it was turned down
  (`clip-speed.md` N4, #590).

## Not wanted
- N1 [owner 2026-10-30, AU-101] Stems as the audio tracks of one multitrack movie, the other
  answer the owner was offered. (The reason is AU-101's own, not the owner's words: many apps
  import only such a movie's first audio track.)
- N2 [agent, AU-150] A compressor or limiter on a nest's own tracks: the nest's mix already plays
  through the track that holds it, and one written there by hand is ignored where it plays.

## Deferred
- D1 [owner 2026-12-31, #423] Surround sound and re-recording tools: deferred, wanted later.
  "Defer as long as we have the issues. I do want to get back to these as later features." It
  waits on the owner taking it up; the issue stays open.

## Open
- Intent: no record says who a track's mixer controls are for in a tool for "someone who
  publishes video, is not an editor". Best reading: they are there for the person who wants them
  and for an agent, kept out of the way in one small panel, with Enhance Voice and Normalize
  doing the everyday work. Is that right, and should anything here be simpler or more automatic?
- For #891's fix, not decided: whether a muted track is named beside one a Solo silences, where
  the two notes sit, and whether listing the files a stems export would replace (P45) also asks
  before replacing them (today P36 replaces without asking).
- A track has no EQ (`audio/track-dynamics`). AU-2 put EQ and track processing in scope and
  AU-100 speaks of "later a track EQ", but no record builds, defers or drops one. Is it wanted?
- Who chose #394's behaviour: AU-108 records "the owner choosing the `unicode-normalization`
  crate" on 2026-11-09, which is how the names are compared; that matching names share one stem
  (the P34 line) is tagged as the record's own, not the owner's; the owner left it, and N1's
  reason, as agents' defaults on 2026-12-31 (#879).
- The lines tagged inferred rest on a page alone: the faded waveforms and unlit speakers under a
  solo, the undo names "Mute Track" and "Solo Track", one panel per timeline and what closes it,
  a typed number going to the nearest end, unticking throwing a compressor's settings away, and
  Reset inside a nest. So do the Stems row's default (None), its keeping the last choice while
  greyed out, and the sheet greying Export… and Add to Queue when no track is heard.
- `audio/track-volume-and-pan` says a `set_track` value outside its range "changes nothing";
  AU-102 has it refused with a sentence (the P41 line). The page leaves out that it is an error.
- `audio/mute-and-solo` says a new nest's tracks copy the solo of the tracks they came from and
  does not give the limit in `nests.md` L5 (a solo on a track that is not the front-most stays
  behind and silences the nest).
- AU-153 records that at a source rate other than 48 kHz a track limiter's 3.3 ms lead misplaces
  the sound "by the difference" in the preview, with no size given and no page saying it.
- Manual checks SE-33 (the panel's feel), SE-36 (stems in another editor) and SE-40 (the
  compressor and limiter by ear) are the only test of how any of this sounds; SE-36 and SE-40 are
  marked provisional, and no record says a person has run them.
- `track_menu_probe.py` and `matte_chrome_probe.py` still expect a track menu with no Mix… item
  (#839): the instruments are out of date, not the menu. The owner confirmed the order Solo,
  Mix…, Matte on 2026-12-31 (`matte-tracks.md` P49).
