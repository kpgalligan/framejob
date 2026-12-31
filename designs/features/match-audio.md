# Match Audio

Covers: Match Audio
Decision records: `designs/spec/11-decisions/audio-4.md` (AU-120..AU-129; AU-150's "solve
pre-track"), `audio-5.md` (AU-167, AU-168, AU-169), `deepening-8.md` (#764),
`chrome-inspector-keys.md` (CI-10 as AU-169 amends it); `designs/adr/audio.md`; spec §9 for the
menu item's place. The loudness solve it runs (AU-24, AU-64, AU-159, AU-165) belongs to Normalize
and loudness, the EQ it writes (AU-30 on) to Clip sound tools, and the speech it reads (AU-61,
AU-110) to Enhance Voice and Ducking. Issue #879 holds the owner's answer of 2026-12-31 on the
sheet and X10.

## Intent
Frame Job is for someone who publishes video, is not an editor, and wants the tool to do the
editing work for them (the owner, 2026-12-29, `MAP.md`). Match Audio makes one clip sound like
another (`MAP.md`'s entry): several selected clips take the loudness and the speech tone of one of
them, so takes from different microphones or rooms sit together (`audio/match-audio`). It was the
audio road map's phase AP12, the audio survey's item B6, "match one clip to another" (AU-120's
preamble), built like Enhance Voice: it measures, then writes ordinary settings a person can see
and change (AU-120). Who asked for it and what "alike" must sound like are in no record; see Open.

## Promises

The command (Clip ▸ Match Audio…, `match_audio`):
- P1 [agent, AU-120] Match Audio gives each other chosen clip the loudness and the speech tone of
  one clip, the reference, by writing ordinary settings: the volume and the limiter (Loudness), and
  the EQ's low shelf, three bands and high shelf with Bypass off (EQ). Every other setting stays as
  it is, and the reference is not changed.
- P2 [agent, AU-120] It writes each clip's base settings, even with the playhead inside an action,
  and the action stays as it was. Any number of clips is one undo step, "Match Audio".
- P3 [agent, AU-127] A second Match with the same choice changes nothing: no undo step, a beep in
  the app, and `match_audio` answers "Match Audio made no change".

The sheet:
- P4 [agent, AU-121] Clip ▸ Match Audio… sits right after Enhance Voice with no key. It is enabled
  with at least two selected clips that Normalize could measure: a clip that plays sound and is not
  a nest. A nest or a soundless clip in the selection is left out of the count and of the list.
- P5 [agent, AU-121] The sheet has a "Match to" list of those clips in timeline order (by start,
  then by track) with the first chosen, a Loudness and an EQ box, both ticked, Cancel and Match.
  Match is disabled with both boxes off. The other selected clips are the ones matched.
- P6 [agent, AU-121] Nothing in the sheet is remembered: it opens with both boxes ticked and the
  first clip chosen every time. Cancel changes nothing.
- P7 [agent, AU-121] Each row reads `name — track — m:ss (clip id)`, so two clips of one name read
  apart, and the clip chosen is the row's own clip whatever its title. The clock stays m:ss
  whatever the project's Timecode (`canvas-settings.md` P16).

The reference:
- P8 [agent, AU-122] The reference is measured once, as it plays in the timeline: through its own
  processing, its limiter and its volume, without its fades, ducking or Mute. Its loudness there is
  the target, whatever it is; no range is imposed on it.
- P9 [agent, AU-122] A reference that cannot be measured refuses the whole command, naming it
  ("The reference, clip 12, …"), and nothing changes: one that plays no sound, is a nest, is not
  analyzed yet, plays for under 0.4 s or is under −70 LUFS.
- P10 [agent, AU-125] With EQ on the reference is also refused with under 1 s of speech (AU-124)
  or with under 12 third-octave bands within 50 dB of its loudest.

Loudness:
- P11 [agent, AU-123] Loudness is Normalize in Loudness mode with the reference's loudness as the
  target: the volume, and the limiter at −1 dBTP when the peaks need it. The solve's rules are
  Normalize's (`normalize-and-loudness.md` P5, P7 to P10). With Loudness off neither the volume nor
  the limiter is written.
- P12 [agent, AU-123] With EQ on as well, the volume is solved through the EQ the clip is about to
  get, so the loudness holds after the tone changes.
- P13 [agent, AU-150] It measures the clip, not the mix: the clip's fades, ducking and Mute, and its
  track's volume, pan, compressor and limiter, do not count.
- P14 [inferred] Loudness needs no speech, so with EQ unticked it works on music.

EQ:
- P15 [agent, AU-124] EQ compares the average spectrum of each clip's speech with the reference's,
  in 23 third-octave bands from 79 Hz to 12.7 kHz. Only speech counts: the speech saved on the
  media for Duck by Speech if there is any, else the speech detected on the Mac. A clip needs about
  1 s of speech in the part that plays.
- P16 [agent, AU-124] Each clip is measured with its EQ's shelves and bands off and its high-pass
  and low-pass kept, so the fit is made around them.
- P17 [agent, AU-125] Only the tone is matched. The overall level difference is taken out (it is
  Loudness's), and a band counts only where both clips are within 50 dB of their own loudest band;
  a clip sharing under 12 such bands with the reference is skipped.
- P18 [agent, AU-126] The difference is fitted with the EQ's own five parts: the low shelf
  (40–500 Hz), up to three bands (60 Hz–12 kHz) and the high shelf (2–16 kHz), each gain within
  ±12 dB and each band's Q between 0.5 and 4. A band is used only where the difference is at least
  0.5 dB, and a part under 0.1 dB is left off.
- P19 [agent, AU-127] Those five parts replace the clip's own. Its high-pass, low-pass and hum
  removal stay, and Bypass is turned off.
- P20 [measured, AU-129] Pink noise tilted by a known EQ was matched back within ±1 dB a band from
  100 Hz to 10 kHz and within ±0.5 LU.
- P21 [measured, adr/audio] On the owner's recording a match landed within 0.51 dB a band and
  −0.29 LU.

While it works:
- P22 [agent, AU-128] After the sheet the Measuring Sound sheet always shows, because the reference
  is always rendered (`normalize-and-loudness.md` P16 holds the sheet). Nothing is written until
  every clip is measured, and Cancel changes nothing.
- P23 [owner asked 2026-12-28, #764] The Measuring Sound sheet counts clips, not renders.
- P24 [agent, #764] The reference is clip 1, and a clip measured for its tone and again for its
  loudness keeps its number: the total never grows, and with both boxes on the count goes through
  the other clips a second time.
- P25 [agent, AU-128] If the project changed while the clips were measured, nothing is applied. The
  app beeps and the inspector's foot says "Refused: the project changed while its sound was being
  measured, so nothing changed. Choose Match Audio again."; the tool says to call `match_audio`
  again.

What it skips and refuses:
- P26 [agent, AU-128] A clip that cannot be matched is skipped by name with its reason, and the
  rest are matched (X1's twist, as Normalize's: not refused). The reasons are the reference's (P9,
  P10), sharing under 12 bands with the reference (P17), and being the reference itself (AU-123).
- P27 [agent, AU-128] With nothing matched the command is refused: "Nothing could be matched." and
  every clip's reason. This and a reference's refusal beep once and put one sentence at the
  inspector's foot, whether known before the renders or after them (#410).
- P28 [inferred] A clip whose file is still being analyzed says so and to try again in a moment,
  for its loudness or, with EQ on, its speech; one whose sound could not be read says that instead
  (`media-analysis.md` P38, P39).

The tool and what is reported:
- P29 [agent, AU-128] `match_audio` takes `reference` and `clips` directly, with `loudness` and `eq`
  true unless given, and puts up no sheet. Both false is refused by name. It takes no `scope`: it
  works on the timeline that is open, the clips inside a nest when one is open, as the menu does.
- P30 [agent, AU-128] It answers the reference's loudness and seconds of speech, the target, and
  for each matched clip exactly the settings written, the fitted EQ and how closely it fits (dB
  RMS), the volume, the loudness figures and the renders it took; then each skipped clip with its
  reason. A call can take seconds on a long clip.
- P31 [owner 2026-11-13, AU-167] A matched clip the renders leave more than 0.1 LU from the
  reference's loudness is named, not passed over: `limited_by` is `verify_renders` and the note
  gives the likely cause, in Normalize, Enhance Voice and Match Audio alike.
- P32 [agent, AU-168] A clip that would need more than the volume's ceiling of 3200 % stops there,
  quieter than the reference, with `limited_by` `max_gain`. Where a limiter an action turns on is
  what held it, the note names that limiter; the note is one for the three tools
  (`normalize-and-loudness.md` P12 holds the owner's rule).
- P33 [owner 2026-11-12, AU-169] The app says it too: after Match, a sentence in the app names each
  clip left away from the reference's loudness.
- P34 [agent, AU-169] The same sentence names each clip skipped, with its reason.
- P35 [agent, AU-169] That sentence is at the inspector's foot: the clip by name and start time,
  how far in LU from "the reference's −15.9 LUFS", and the cause. Holding the pointer over it shows
  every clip on a line of its own, and it stays until the project changes or it is clicked. A Match
  that changes nothing with a clip away or skipped starts "Match Audio changed nothing."

## Accepted limits
- L1 [inferred] It matches the average tone of speech and the loudness, nothing else: not the
  room, the reverb, the noise or the dynamics.
- L2 [inferred] A clip is matched to a clip, never to a track or a whole mix.
- L3 [agent, adr/audio] No recording of one voice on two microphones was used to prove it: the fit
  was proved on tilted pink noise and on the owner's one recording (P20, P21). How a match sounds
  on a real voice is manual check SE-39.
- L4 [agent, AU-128] The Measuring Sound sheet throws its measurement away when the project
  changed under it (P25), where X10 has a sheet follow the edit. #853 accepted the same sheet's
  behaviour under Enhance Voice (`enhance-voice.md` L5); for Match Audio the owner's answer is L5.
- L5 [owner 2026-12-31, #879] Match Audio's sheet starting again when the project changes under
  it is accepted as a limit, as for the other older sheets (#853). (Accepted as recommended;
  only a new sheet is held to X10.)

## Not wanted
- N1 [agent, AU-121] A "Set as Match Reference" menu item: the reference would be state kept for
  the session.
- N2 [agent, AU-121] Taking the first selected clip as the reference: the selection is a set, with
  no order.
- N3 [agent, AU-120] An op of its own, or anything saved for the command itself: it is a composite
  that writes ordinary settings, and nothing records that it ran.
- N4 [agent, AU-126] Fitting or writing the overall level difference in the EQ: the level is
  Loudness's, so EQ alone never changes how loud a clip is by design.

## Open
- Intent: no record holds the owner's words on Match Audio. It came into the audio road map as the
  survey's item B6 and every decision in AU-120 to AU-129 is an agent's. Is the person a creator
  cutting between takes from two microphones or rooms, and is tone and loudness, without the room
  or the noise, what "sound alike" should mean?
- What a good match sounds like is defined only by manual check SE-39 (the same voice at the same
  level across the cut; not boomy, thin or harsh; a gentle EQ curve), marked provisional. No record
  says a person has run it, or SE-47, which reads the foot's sentence.
- The numbers a person meets are agent lines: 1 s of speech, 12 shared bands, the 50 dB window,
  ±12 dB, Q 0.5 to 4, the 0.5 dB floor for a band. Does the owner accept them?
- The sheet's defaults are agent lines too: both boxes on, the earliest clip as the reference,
  nothing remembered (P5, P6). Should the last choice be remembered, as other sheets remember
  theirs?
- Read from the code on 2026-12-31, not run, beside the L5 line: Match Audio's own sheet lists
  the selection as it was when it opened, and a change made while it is up is not noticed until
  Match (a reference that has gone refuses; a target that has gone is skipped). A change while
  the sound is measured refuses and asks for Match Audio to be chosen again.
- The second Match changing nothing (P3) rests on a render that is the same every time. #606 saw a
  processed loudness render differ once on a cold instance under load, unexplained.
- Stale records, the page matching the app: SE-39's source line says the probe has rows P1–P9 and
  AU-129 says P1–P12 with sixteen mutants, where AU-169 added P13 and M17–M20. `mcp/tools-audio`
  writes "hasn't been analysed yet" where the app's sentence and `audio/match-audio` write
  "analyzed".
- `audio/match-audio` says a Match with the same choice "beeps and adds no undo step" and does not
  mention the foot's "Match Audio changed nothing." (P35, AU-169 (c)), which shows only when a clip
  is away from the reference's loudness or skipped.
