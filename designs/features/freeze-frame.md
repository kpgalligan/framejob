# Freeze frame

Covers: Freeze frame
Decision records: `designs/spec/11-decisions/foundations.md` ("Freeze frame keeps sync", an
unnumbered bullet), `speed-ramps-2.md` (SR-18 (f)), `creator-jobs-2.md` (CU-30, CU-32),
`audio-2.md` (AU-55), `deepening-5.md` (#427), `deepening-7.md` (#739, #740, #768); spec §6b
(`freeze_frame`, `slip`) and §5.2 (the `still` source);
`designs/adr/roadmap-05-transitions-motion.md` (the preset dropped, the jump),
`roadmap-07-deepening.md` (a refusal inside the op is answered); issues #710 and #874 (the
owner's decisions of 2026-12-30)

## Intent
A person, or an agent driving Frame Job, holds one moment of a clip on screen and then lets the
clip carry on, "to pause on a reaction, or to give a title or a voice-over time to land"
(`speed/freeze-frame`). The hold must not put the rest of the cut out of step: time opens on every
unlocked track (foundations). Frame Job is for someone who publishes video and is not an editor
(`MAP.md`, the owner, 2026-12-29), so the command is one step with no settings. How it must feel,
and whether one fixed length is the intent, are not recorded; see Open.

## Promises
- P1 [agent, spec §6b] Clip ▸ Freeze Frame (⇧⌘F) and `freeze_frame` cut the clip at the moment,
  open the hold's length of empty time there, and fill it on the clip's own track with a still of
  that source frame. The rest of the clip picks up after the still.
- P2 [agent, foundations] The hold keeps the cut in sync: the time opens across every unlocked
  track, not only the frozen clip's.
- P3 [agent, spec §6b] Clips that start at or after the moment, and markers at or after it, move
  later by the hold. A clip on another track that crosses the moment is neither cut nor moved, and
  plays on through the hold.
- P4 [agent, spec §6b] The hold is 2 s when no length is given. An agent's `duration` gives
  another length, of at least one frame.
- P5 [owner asked 2026-12-22, #740] The 2 s default is snapped to the project's frame grid and
  holds at least one frame, so at 23.976, 29.97 and 59.94 fps the still ends where the rest of its
  clip begins and that cut takes a transition and a roll. Clips already saved keep their lengths.
- P6 [inferred] From the menu the hold is always 2 s. A person changes it by trimming the still's
  end: a shorter still leaves a gap, a still has no file end to stop a longer one, and a still
  pulled over the next clip overlaps it with a Cross Dissolve.
- P7 [agent, foundations] No image is extracted: the still is one frame of the clip's own file,
  held, and nothing is rendered to make it.
- P8 [inferred] The still lines up with the frame it froze, an action's movement included, so the
  hold does not jump. `actions.md` P37 holds the rest: the look at that frame is the still's own,
  and it carries no actions.
- P9 [agent, roadmap-05 ADR] The still has no motion preset, so it does not arrive or depart again.
- P10 [agent, AU-55] A still has no sound and no sound settings, so the frozen clip's own sound
  stops for the hold. `set_audio` and a paste of sound settings onto a still are refused, and where
  a still is asked about its sound the Status reads "Plays no sound".
- P11 [agent, spec §6b] Only a clip of a video file freezes. `freeze_frame` on any other kind (an
  audio-only file, text, a shape, a picture, a graphic, an adjustment clip, a nest, another still)
  is an error, not a refusal; so are `set_speed`, `rate_stretch` and `set_reversed` on a still.
- P12 [inferred] An `at` the clip does not cover is an error ("clip N does not cover T"), and so is
  a `duration` under one frame ("freeze duration must be at least one frame (F ticks), not D"). An
  `at` on the clip's first frame or at its end is allowed.
- P13 [inferred] In the menu, Freeze Frame is dimmed unless a selected clip under the playhead can
  be frozen (#473). A playhead exactly at a clip's end is not on that clip. With several such
  clips it acts on the earliest. A clip with its picture switched off, or the sound half of a
  detached clip, freezes, and the still shows the picture.
- P14 [inferred] On a clip's first frame nothing is cut: the still goes in and the whole clip moves
  after it.
- P15 [owner asked 2026-12-28, #768] A still that takes a dissolving clip's place in its overlap
  gets a Cross Dissolve too, the still alone.
- P16 [agent, spec §6b] A freeze is refused, nothing changed, where its cut or its inserted time
  is. Those rules are `transitions.md` P20 (a cut that leaves a piece too short for its
  transition) and P22 (a linked sound that would slide over a clip that stays).
- P17 [inferred] A clip on a locked track is not frozen: the rest of its track cannot move out of
  the still's way, so the command is refused and says why (`editor-window.md` P11).
- P18 [agent, spec §6b] A slip on a still (⌥⇧-drag its body, or `slip`) changes the frame it
  holds. The still stays where it is and nothing after it moves.
- P19 [inferred] That slip stops at the file's first and last frames: earlier frames to the left,
  later ones to the right.
- P20 [agent, SR-18] On a clip with a speed ramp or a changed speed the still holds the frame
  playing at that moment, the one the first piece ends on and the second starts on
  (`speed-ramps.md` P11).
- P21 [owner asked 2026-12-25, #739] `freeze_frame` with a `scope` naming a nest that is not the
  open one needs `at`: with `at` left out the call is refused, naming `at`.
- P22 [inferred] An agent's `freeze_frame` does more than the menu: `at` left out is the playhead,
  and given it holds any moment of the clip without moving the playhead, for any `duration`. It
  answers `new_clips`: the still, and the clip's second piece when there was a cut.
- P23 [owner 2026-12-30, #710] A freeze frame carries the name of the clip it was frozen from.
  Accepted as recommended. (Not yet built: today the still has no name and shows its file's name,
  `timeline.md` P20.)
- P25 [owner 2026-12-30, #874] On a reversed clip the still is the frame the person was looking
  at; holding another frame is a defect, not a limit (accepted as recommended). (Not yet built.)
- P26 [owner 2026-12-30, #710] A still frozen from a clip with no name shows the file's name, as
  the clip itself does, and the still takes the clip's label colour, as the pieces of a split do
  (accepted as recommended). (The label is not yet built: today a still has none.)
- P24 [inferred] A still is a picture clip of its own kind: it takes the Picture and Color
  settings a video clip takes, and has no Speed, Reverse or Sound. What it keeps of the pointer
  and of Remove Background is `recorded-cursor.md` P23 and `remove-background.md` P3.

## Accepted limits
- L1 [agent, roadmap-05 ADR] A freeze taken while a motion preset is moving the clip jumps: the
  still sits where the clip belongs with no preset applied.
- L2 [inferred] On a reversed clip the still counts forwards through the file, so it usually holds
  another frame than the one on screen. The person slips it to the frame they want (P18). Not
  accepted: the owner called it a defect on 2026-12-30, and it holds only until P25 is built.

## Not wanted
- N1 [agent, foundations] Extracting the frame into an image file: the still is one source frame
  held in the composition.
- N2 [agent, spec §6b] A still that keeps the clip's motion preset: one taken during an arrival
  would arrive again, and any would carry a departure onto a frame that is meant to hold.
- N3 [agent, #739] Reading the playhead through the clip that shows a nest, for a `scope` that is
  not open: two clips can show one nest, and a nest inside a nest has no single path.

## Open
- Intent: no owner statement says who Freeze Frame is for or how it must feel. Best reading: a
  publisher pausing on a moment, who must never see the other tracks fall out of step and never
  see the picture jump at the hold. Is that right?
- The menu always holds 2 s and has no way to ask for another length, while an agent's `duration`
  can (P4, P6, P22). Nobody recorded choosing that. Is one fixed length, changed afterwards by a
  trim, the intent?
- The jump of a freeze taken mid-motion (L1) is an agent's line in the road map 5 ADR. Does the
  owner accept it?
- The clip's sound stops for the hold and nothing else is offered (P10). No record shows that this
  was chosen over holding the picture while the sound plays on.
- Spec §6b says the still takes "the original's video props"; `speed/freeze-frame`,
  `motion/how-edits-move-actions` and the op's own doc say the settings as evaluated at that
  moment, an action's movement included. The pages match the app; the spec's sentence is loose.
- No decision record holds the menu's rules (P13, from #473's fix), the first-frame case (P14),
  the locked-track refusal and its sentence (P17), the slip's stops (P19) or the trim rules (P6):
  the pages are their only source.
- Issue #709 (the preview goes black for about 108 ms when play starts after Freeze Frame) was
  sorted under this entry by its title. Its promise is `playback-and-preview.md` P7 and P23, not a
  line here; it was closed into #660 on 2026-12-30.
