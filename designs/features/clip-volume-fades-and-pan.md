# Clip volume, fades and pan

Covers: Clip volume, fades and pan
Decision records: `designs/spec/11-decisions/audio.md` (AU-1, AU-3, AU-15, AU-34, AU-37, AU-38),
`audio-2.md` (AU-64 (g), AU-66 (a)), `audio-3.md` (AU-80..AU-88), `audio-4.md` (AU-114, AU-143),
`deepening-4.md` (#355), `deepening-7.md` (#721), `deepening-8.md` (#750),
`chrome-inspector-keys.md` (CI-3 as AU-88 narrowed it, CI-9); spec §4.3d, §4.4, §5.2, §6e and
§7.2; `designs/adr/audio.md`, `roadmap-01-m1-m3.md` (the pan law) and `roadmap-02-ten-phases.md`
(the mono fold; mute and solo). A crossfade's records (R5-2, AU-115) are the Transitions brief's.
The rest of the AU series belongs to the other audio entries. Issue #871 holds the owner's answer
of 2026-12-31 on the Sound tab's sections, and #879 the boundary decision that keeps
`audio/crossfades` here.

## Intent
Behaviour every editor has: how loud a clip plays, how its sound starts and ends, and where it
sits between the speakers, set in the Clip tab's Sound sub-tab, on the clip in the timeline, or
with `set_audio`. The owner's audio pass began on 2026-10-30 from a quiet desktop USB microphone
recording that had to become usable audio for videos (`audio.md`, its opening), which is why a
clip's volume goes far past 400 % (AU-1). A level that changes over time is drawn and dragged on
the clip itself, and is made of actions like every other change over time (AU-80). What this
must feel like to someone who is not an editor (MAP.md) is not recorded; see Open.

## Promises

Sound on a clip (`audio/how-audio-works`, `audio/sound-tab`, `set_audio`):
- P1 [owner 2026-10-30, AU-3] Sound passes through a clip's settings in one fixed order. It is
  not a chain a person puts in order.
- P2 [agent, AU-66] The order is Voice Isolation, Voice Effect, Channels, EQ, Hum, Noise
  Reduction, Gate, Leveler, De-esser, Compressor, Mix to mono, Pan, Limiter, then Volume, the
  fades and ducking as a fader. (How the limiter's ceiling holds under the clip's volume, AU-22:
  `clip-sound-tools.md` P54.)
- P3 [agent, spec §6e] `set_audio` merges the keys it is sent into the clip's own settings, on
  any number of clips as one undo step, and never writes an action's end. A volume outside 0 to
  32, a pan outside −1 to 1 and a fade length under 0 are refused by name; a fade length has no
  upper limit there.
- P4 [inferred] With several clips selected, a change in the Sound tab goes to every selected
  clip that has sound, as one undo step. A section with a checkbox (Ducking, Compressor and the
  like) is written whole: every selected clip gets all of that section's values as the first
  clip has them. (`editor-window.md` P9, P21 and P23 hold Reset and "mixed". Until P29 is built.)
- P29 [owner 2026-12-31, #871] Ticking a Sound section over several clips does not give each the
  first clip's whole section: a change to one setting leaves the others alone. (Accepted as
  recommended. Not yet built.)
- P30 [agent, #871] Read from the code on 2026-12-31, not run: the tick itself writes the
  section's starting values to every selected clip, so a clip that already had the section on
  loses its settings; a change to one row writes the first clip's whole section, with that one
  value changed, to every clip.

Volume and Mute (`audio/volume`):
- P5 [owner 2026-10-30, AU-1] 400 % is not a hard maximum for a clip's volume.
- P6 [agent, AU-1] Volume runs from 0 to 3200 % (×32, +30.1 dB) and is 100 % on a new clip. The
  slider covers 0 to 400 % and the field takes the rest, the knob staying at the slider's end
  above 400 %; the quick picks are 0, 50, 100, 150, 200 and 400 %.
- P7 [agent, spec §5.2] Mute silences the clip and keeps its volume. It is off on a new clip.
- P8 [agent, AU-15] The Volume section reads Gain (the volume in dB, "silent" at 0 %), Loudness
  (the clip's integrated loudness and true peak at 100 %, over the part that plays) and At
  volume (the same at the clip's volume, through its limiter when that is on). What a reading
  counts is `normalize-and-loudness.md` P6, L1 and L2.
- P9 [agent, AU-64] On a clip with processing the fast reading cannot hear, At volume shows the
  last figure Normalize, Enhance Voice or Match Audio measured for the clip as it is now, and
  otherwise the figure before the processing, marked "≈". It never measures on its own.
- P10 [inferred] Reset on the Volume section puts Volume back to 100 % and Mute off. It leaves
  the Normalize row and the Limiter alone, one that Normalize turned on included.

The volume line (`audio/volume-line`):
- P11 [owner 2026-10-30, AU-80] The volume line edits through actions, not keyframes: a point on
  it is an action's end. (`actions.md` N1 holds keyframes as declined.)
- P28 [agent, AU-80] A drag on the line writes the clip's volume or an action's end.
- P12 [agent, AU-81] Every clip with sound, except a nest clip, draws the line over its waveform:
  the level heard from that clip, with its volume, volume actions, fades, crossfades, ducking
  and its track's volume counted, and along the bottom when the clip is silenced. The scale is
  +30.1 dB to −60 dB, and the line shows only where the clip's audio part is at least 12 pt tall.
- P13 [agent, AU-82] A drag within 3 pt of the line selects the clip and moves the level in force
  there, up and down, in dB: inside a volume action that action's end, after one the last such
  end, else the clip's own volume. It stops at 3200 %, reaches silence only at the very bottom,
  shows the clip's own level beside the pointer ("+2.5 dB", "−∞ dB"), and is one undo step, "Set
  Volume".
- P14 [agent, AU-83] ⌥-click on the line adds a point: an action from the previous action's end,
  or the clip's start, to the click, ending at the volume already there, so the click alone
  changes nothing heard. Inside an action that changes only the volume it splits that action,
  both halves keeping its curve; one undo step, "Add Volume Point".
- P15 [agent, AU-83] The ⌥-click beeps and adds nothing inside an action that sets anything but
  the volume, inside one a trim left running past the clip's end, and within one frame of the
  clip's start, the start of the action it is in or the previous action's end.
- P16 [agent, AU-84] The fade handles, the action lane and the clip's edges take a press before
  the line; ⇧-click, ⌥⇧-drag and a double-click on it go to the clip. The line has no tool of
  its own (X3's twist): an agent sends what the gesture sends, `set_audio`, `add_action`,
  `set_action` and `set_action_end`. (A locked track: `tracks.md` P17.)

Fades (`audio/fades`):
- P17 [inferred] A fade is a length from the clip's own edge, 0 on a new clip: it travels with a
  move and stays at the edge, the same length, through a trim. A fade in and a fade out that
  overlap multiply, and a fade longer than the clip is cut off at the clip's other edge.
- P18 [inferred] A split leaves both halves both fade lengths, so the first half fades out and
  the second fades in at the cut. (Until `core-timeline-edits.md` P22 is built.)
- P19 [owner 2026-10-25, #355] The Fades rows store the length as typed, off the frame grid, as
  `set_audio` stores it. Dragging a fade handle on the timeline snaps the length to whole
  frames, a deliberate exception for the gesture.
- P20 [inferred] The rows take 0 to 10 s, with 0, 0.25, 0.5, 1 and 2 s as quick picks; a handle
  goes up to the clip's length. A handle changes its one clip without selecting it, writes the
  clip's own fade even with an action selected, snaps to nothing but frames, and is one undo
  step, "Set Fade".
- P21 [agent, AU-114] Each fade has a shape: Linear (the default), S-Curve, +3 dB or −3 dB, the
  level halfway through being 50, 50, 71 and 29 %. The shapes belong to the clip and never
  animate (`actions.md` P14).
- P22 [agent, #750] Reset on the Fades section clears the two lengths and keeps the shapes, and
  shows only while there is a length to clear.
- P23 [owner asked 2026-12-25, #721] A fade length an action sets plays as a fade of that length
  once the action has ended, not as one ramp from the action's end to the clip's end.

Crossfades (`audio/crossfades`) are held by `transitions.md`: P4 (a new transition crossfades),
P18 (the four shapes, +3 dB the default), P19 (`set_transition_style`) and L4 (after Detach
Audio).

Pan, Mix to mono and Channels (`audio/pan-and-mono`, `audio/channels`):
- P24 [agent, spec §4.3d] Pan runs from −100 to 100 (−1 to 1 for an agent) and is 0 on a new
  clip; on a stereo clip it is a balance: the centre changes nothing, and a hard pan leaves one
  side about 3 dB up and the other silent. It does nothing on a one-channel file.
- P25 [agent, roadmap-02-ten-phases] Mix to mono, off on a new clip, averages the clip's
  channels into every channel, before Pan, so with it on Pan places the one sound anywhere from
  left to right. It does nothing on a one-channel file.
- P26 [agent, AU-34] Channels plays Both (the default), Left Only, Right Only or Swap Left and
  Right; Left Only and Right Only play that channel from both speakers at its own level. A
  one-channel file ignores it.

On a nest clip, what reaches the sound inside is `nests.md` L6. What an action can animate in a
clip's sound (`audio/animate-sound`) is `actions.md` P12 and P14.

A track's mute (Track ▸ Mute Audio, the header's speaker switch) is `track-mixing-and-stems.md` P1,
P4 and P7; a clip's own Mute is P7 here.

## Accepted limits
- L1 [agent, AU-80] What points as actions cost: each point is an action band of its own; a point
  cannot go inside an action that also animates something else; a point inside an eased volume
  action eases again on each side; a point's time moves with its band, not on the line; and an
  agent makes in two to four calls what the gesture makes in one step.
- L2 [agent, #355] A Fades row shows two decimals, so 10 ms is the shortest length a person can
  type and a stored 0.083 s reads 0.08; a later handle drag snaps a typed length to frames.

## Not wanted
- N1 [agent, AU-1] A Volume slider that runs to 3200 %: 100 % would sit a thirty-second of the
  way along it, so the slider keeps 0 to 400 % and the field goes further.

## Open
- Intent: no record says what a clip's volume, fades and pan must feel like for the person
  MAP.md describes, who is not an editor. Is the volume line, with its points as actions, the
  way that person is meant to shape a level, or is it there for an editor and for an agent?
- A split in a faded clip leaves a fade out and a fade in at the cut (the P18 line). On
  2026-12-31 the owner decided the first piece keeps the fade in and the second the fade out
  (`core-timeline-edits.md` P22, #887).
- One fade has three upper limits and no record chose any: 10 s in the Fades rows, the clip's
  length on a handle, none through `set_audio` (the P3 and P20 lines).
- For #871's fix, not decided: how a section shows "mixed" when the selected clips differ, and
  whether the P4 and P30 lines' whole-section writes go for the value rows as well as the tick
  (the answer names the tick).
- A nest clip's Pan and Channels, and the rest of `nests.md` L6, are accepted by the inspector
  and by `set_audio` and do nothing until `clip-sound-tools.md` P57 is built (the owner's answer
  of 2026-12-31 on #877: refused too).
- `audio/crossfades` is this entry's page, while the crossfade is a transition's setting, set by
  Transitions' tool and held by `transitions.md`. It stays here: the owner's boundary decision
  of 2026-12-31 (#879).
- Page-only statements on `audio/how-audio-works` with no decision found: no library of stock
  music or sound effects, and no separate mixer window. Its "doesn't load third-party Audio Unit
  or VST plug-ins" is AU-2 as CJ-1 amended it: current design, no longer a non-goal.
- The index row for CI-3 in `11-decisions/README.md` still reads as if pan and mono always wrote
  the clip; the entry itself says AU-88 narrowed it, and `audio/animate-sound` matches AU-88.
- The Volume section's Reset leaving the Limiter alone (the P10 line), a handle writing the
  clip's own fade with an action selected (the P20 line) and the Sound tab showing only for a
  clip that plays sound are on pages and in no decision record.
