# Ducking

Covers: Ducking
Decision records: `designs/spec/11-decisions/foundations.md` ("Ducking is by clip extent"),
`audio-4.md` (AU-110..AU-113, AU-116's duck and speech keys, AU-157), `audio-3.md` (AU-81 and
AU-88, for the duck), `chrome-inspector-keys.md` (CI-3), `deepening-2.md` (#190), `deepening-4.md`
(#355), `creator-jobs-8b.md` (CO-90, the second reader of saved speech); spec §4.3d, §5.2a, §5.2b,
§6c, §7.2; `designs/adr/audio.md` (AP11), `roadmap-01-m1-m3.md` (the export limit); issues #420,
#886, #890 and #879 (the owner's answers of 2026-12-31)

## Intent
A person with a voice over music sets ducking on the clip they want heard, and everything else
drops under it and comes back after: "the job of auto-ducking or a sidechain" (`audio/ducking`).
By clip length the result can be read off the timeline with no analysis (`foundations.md`); by
speech the music comes back in the pauses (AU-110, the audio road map's AP11). MAP.md's reader
publishes video and is not an editor. Which of the two that person should meet first, and how a
duck must sound, are in no record; see Open.

## Promises
*Turning it on*
- P1 [agent, spec §4.3d] Ducking is set on the clip to be heard, not on the one that gets quieter:
  Clip tab ▸ Sound ▸ Ducking ▸ "Duck other audio" lowers every other clip while this one plays.
  An agent sets it with `set_audio`'s `duck`, and `{"duck": null}` turns it off.
- P2 [agent, spec §5.2b] Ticking the box starts from the defaults: Level 20 %, Attack 0.5 s,
  Release 1 s, Duck by Clip Length.
- P3 [inferred] Unticking the box, or Reset in the section's header, turns ducking off and forgets
  its settings. The header reads the level, such as "20%", or "off". Every control but the box is
  greyed until ducking is on.
- P4 [inferred] In the inspector Level runs 0–100 % and Attack and Release 0–5 s. An agent's
  `level` is 0 to 1 and its lengths are 0 or more, so they can run past 5 s; a value outside is
  an error naming the key.
- P5 [agent, #355] Attack and Release keep the length typed, not rounded to whole frames: one
  length stored for one length asked, by a person or an agent.
- P6 [inferred] With several clips selected, changing one ducking control gives every selected
  clip all of the first clip's ducking settings (`audio/sound-tab`).

*How the level moves*
- P7 [agent, spec §7.2] The others ramp down in a straight line over Attack from the ducking
  clip's first frame, hold at Level, and ramp back up over Release starting only after it ends, so
  the music does not lift under the last words and is still returning after the clip has gone.
- P8 [inferred] At 0 an attack or release is a jump. An Attack longer than the clip never reaches
  Level, and the release starts from wherever the level got to.
- P9 [agent, spec §7.2] Level multiplies what the other clips already do: their own volume, fades,
  actions, mute and solo still apply under it. At 20 % a clip at half volume plays at a tenth.
- P10 [inferred] Ducking clips that overlap multiply: two at 50 % give 25 %.
- P11 [agent, foundations] By Clip Length the others stay down for as long as the clip sits on the
  timeline, whether or not it is making a sound, so when ducking applies can be read from the
  timeline alone and needs no analysis.
- P12 [agent, AU-157] A clip with its audio switched off still ducks, and so does a linked sound
  half that is switched off: a duck is a fact about the timeline.
- P13 [inferred] A ducking clip that is muted, or silenced by a solo, still ducks. Turning ducking
  off is the only way to stop it.
- P14 [agent, AU-157] A linked pair's duck belongs to its sound half. Detach Audio leaves it on
  the sound alone, the picture half never ducks whatever it carries, and Attach Audio loses
  nothing. The voice stays at full level and the music is ducked once.
- P15 [inferred] A ducking clip inside a nest lowers the rest of the project over the part of it
  that plays. Ducking on a nest clip lowers everything for the nest's whole length, the clips
  inside the nest included.
- P16 [agent, AU-81] Each ducked clip's volume line on the timeline shows the dip.
- P17 [agent, CI-3] The Ducking section writes the clip whatever is selected, inside an action
  too, where it is marked ⊘. That ducking never animates is `actions.md` P14 (AU-88).
- P40 [owner 2026-12-31, #886] Ducking stored in an action is refused in a sentence. (An agent's
  case; accepted as recommended. Not yet built: today an agent's `set_action_end` stores it and
  it does nothing.)

*Duck by Speech*
- P41 [owner 2026-12-31, #890] When a clip is set to duck by speech and its file has no saved
  speech, the Ducking section says so. (Accepted as recommended. Not yet built: L7.)
- P18 [agent, AU-110] Duck by is Clip Length (the default) or Speech. With Speech the others go
  down only around this clip's stretches of speech and come back in the pauses.
- P19 [owner 2026-10-30, AU-110] The speech a duck follows is saved in the project, on the file.
- P20 [agent, AU-110] So the preview, every export, `get_project` (`media[].speech`) and an agent
  all follow the same stretches, and nothing changes the mix without an edit.
- P21 [agent, AU-111] Choosing Speech saves the detected speech of each selected clip's file that
  has none saved, and turns the mode on, as one undo step, "Ducking". An agent's `set_audio` with
  `duck.mode: "speech"` does the same in one call.
- P22 [agent, AU-111] The speech is what on-device voice detection found (the detection Remove
  Silences uses, at its 0.5 confidence), with breaths under 0.2 s bridged. No key and no upload.
- P23 [agent, AU-111] A file keeps the speech it was given: it is never detected again, and every
  clip of the file follows the same stretches.
- P24 [agent, spec §4.3d] While the duck follows the clip's length, Duck by is greyed out when a
  selected clip is not a clip of a file with sound (a nest, say) or a selected file's speech has
  not been detected yet. Going back from Speech to Clip Length is always offered.
- P25 [agent, AU-111] An agent in those two cases is refused, with nothing changed: "Clip 4 is
  not a media clip with sound, so it cannot duck by speech." and "… cannot duck by speech — its
  speech has not been detected yet. Try again in a moment." A file whose sound could not be read
  says so instead (`media-analysis.md` P39).
- P26 [agent, AU-112] For each stretch of speech the attack starts Pre-roll before it, the others
  hold at Level until Hold after it, and the release follows. Level, Attack and Release mean what
  they do by clip length.
- P27 [agent, AU-112] Stretches whose Pre-roll and Hold meet or touch count as one; at the
  defaults that keeps the music down through a pause of 1 s or less. Where one stretch's release
  meets a later one's attack the others follow whichever is lower, so the dip never goes below
  Level.
- P28 [agent, AU-112] Pre-roll and Hold are 0.5 s each by default, 0–5 s in the inspector, and
  greyed until Duck by is Speech.
- P29 [inferred] Pre-roll and Hold keep the length typed, off the frame grid, as Attack and
  Release do.
- P30 [agent, AU-112] Only speech in the part of the file the clip plays counts, and the stretches
  follow the clip's speed, reverse and speed ramps. Pre-roll and Hold can reach past the clip's
  ends: the others may start down before the clip starts.
- P31 [agent, AU-113] A clip that ducks by speech has a thin yellow line across its sound on the
  timeline, high where the others play at full level and low where they are ducked. A clip
  ducking by Clip Length draws no line.
- P32 [inferred] On a file with no speech the line lies flat along the top and nothing is ducked.
  A waveform under 8 pt tall has no line.
- P33 [agent, AU-116] Relinking the file to a shorter one keeps the speech that still fits, cut at
  the new end. Relinking to a file with no sound forgets it, and the clip ducks nothing. Neither
  detects again.
- P34 [agent, AU-116] A Pre-roll or Hold set while Duck by is Clip Length is kept through a save.

*A file's speech, for an agent*
- P35 [agent, AU-110] `set_media_speech {media, spans}` gives a file stretches of speech of the
  agent's own in place of the detected ones: `[start, end)` pairs in ticks of the file played
  forward, in order, not overlapping (two may touch), inside the file's length, at most 100,000.
  They are stored exactly as given and do not change with a clip's speed or direction.
- P36 [agent, spec §6c] An empty list is stored too and means the file has no speech. Spans equal
  to the saved ones change nothing and make no undo step.
- P37 [agent, spec §6c] It is refused in its own sentence for a file with no sound ("media 2 has
  no audio, so it has no speech to duck by"), a span that starts before 0, ends at or before its
  start or past the file's length, spans out of order or overlapping, and more than 100,000. An
  unknown media id is an error. A `scope` is refused: "set_media_speech has no meaning inside
  nest 4". A project file whose spans break these rules does not open.
- P38 [inferred] It answers `ok`, the media and the project summary; its undo step is "Speech
  Spans". The inspector has no control that shows, edits or clears a file's speech (X3: a gap in
  the UI).
- P39 [agent, CO-90] A file's saved speech is shared. Hide While Silent and Enhance Voice (AU-61)
  read it, and Hide While Silent and Speed Up Typing (CU-93) save it the same way when a file has
  none, so spans an agent writes change those features too.

## Accepted limits
- L1 [agent, #190] A ducking clip never lowers its own lane, and which clips share a lane is
  Frame Job's choice. Every clip that overlaps the ducking clip is lowered; one that starts after
  it ends, inside the release, or ends just before a speech duck's pre-roll, may play at full
  level. `clip-speed.md` L7 is the Keep pitch case.
- L2 [agent, AU-111] Saved speech is frozen: a better detection, or a relink to another take of
  the same words, does not refresh it. Only `set_media_speech` replaces it.
- L3 [measured, AU-110] Saving the speech costs a format change and the project file's size: the
  owner's 30.3 s microphone recording saved 10 stretches, 188 bytes compact.
- L4 [measured, roadmap-01 ADR] Two exports of one project can differ near a duck ramp's edge: 38
  samples by one 16-bit step (−90 dBFS) in an 8 ms window. Inaudible.
- L5 [agent, #355] The fields show 2 decimals, so 10 ms is the smallest length a person can type,
  and a stored 0.083 s reads 0.08.
- L6 [inferred] A clip with its audio switched off has no Sound sub-tab, so a person cannot turn
  its ducking off there; an agent can, with `set_audio`.
- L7 [agent, AU-111] A Speech duck on a clip whose file has no saved speech ducks nothing and says
  nothing. Paste Attributes makes one: `copy-paste-and-paste-attributes.md` L1. (It says nothing
  until P41 is built.)

## Not wanted
- N1 [owner 2026-10-30, AU-110] A file's speech worked out by the app and handed over at each
  playback and export, in place of saved: the owner chose saved in the project.
- N2 [agent, AU-112] Overlapping releases and attacks of one speech duck multiplied together: the
  lower of the two is used, so a run of short pauses never digs deeper than Level.
- N3 [agent, AU-113] A line drawn for a duck by Clip Length: it lasts as long as the clip, which
  the timeline already shows.

## Deferred
- D1 [owner 2026-12-31, #420] Labelling each clip's sound as dialogue, music or effects, which
  could offer ducking by itself: deferred, wanted later. "Defer as long as we have the issues. I
  do want to get back to these as later features." It waits on the owner taking it up; the issue
  stays open.

## Open
- Intent: who ducking is for and how it must sound are in no record. Best reading: a person
  laying a voice over music who wants the music out of the way of the words and never thinks
  about it again. Is that right, and should such a person get Speech rather than Clip Length when
  they tick the box?
- Nothing offers ducking: a person has to know to set it on the voice. MAP.md's reader wants the
  tool to do the editing work. Should Frame Job offer it (when Enhance Voice runs, or when a voice
  sits over a music file), or is the Assistant the answer? (Labelling a clip's sound, which could
  offer it, is the deferred D1 line.)
- The defaults were never put to the owner: 20 %, 0.5 s and 1 s (spec §5.2b), 0.5 s Pre-roll and
  Hold (AU-112), the 0.2 s breath (AU-111), and the 0–5 s field ranges.
- Attribution: #355's entry ends "a deliberate gesture exception (owner, 2026-10-25)", on the
  clause about the fade handle's drag. Whether the owner also decided that the Ducking rows store
  the typed length is not said, so the off-grid line above is tagged `agent`; the owner left it
  as an agent's default on 2026-12-31 (#879).
- Saved speech cannot be seen, cleared or detected again by a person (the frozen-speech limit
  above; AU-111 calls re-detection "out of scope"). Is an agent-only repair enough?
- A Speech duck with no saved speech is to say so in the Ducking section (P41). Nobody asked the
  owner whether Paste Attributes should save the target file's speech instead.
- `actions.md` Open asks whether `set_action_end` should refuse ducking in an action's end; the
  P40 line answers it for ducking. `keep_pitch` and `voice`, which CI-3 lets an agent store the
  same way, were not asked.
- Nests, mute and solo: that a muted or soloed-out clip still ducks, and that a duck on a nest clip
  lowers the nest's own clips, are stated only on `audio/ducking`. No record decides them.
- `audio/ducking`'s At a glance names `set_audio` only; MAP.md gives this entry `set_media_speech`
  and leaves `set_audio` with Clip volume, fades and pan.
