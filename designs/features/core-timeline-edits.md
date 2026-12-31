# Core timeline edits

Covers: Core timeline edits
Decision records: spec §11 `foundations.md` (the overlap rule and "Ripple is timeline-wide",
unnumbered bullets), `deepening.md` (#22, #42, #88, #174), `deepening-4.md` (#465),
`deepening-5.md` (#427, #602), `deepening-6.md` (#601), `deepening-7.md` (#722, #768),
`deepening-8.md` (#772, #777), `audio-3.md` (AU-91 to AU-94: what a linked pair does under these
edits) and `creator-jobs-2.md` (CJ-29's amendment of 2026-12-30); spec §4.4, §5.5, §6a, §6b,
§6e (`set_enabled`) and §9, which hold most of what is recorded; the ADRs
`roadmap-02-ten-phases.md` (rm2 ADR) and `roadmap-07-deepening.md`; issue #866 (the owner's
answers of 2026-12-30 and 2026-12-31); issues #880 and #887 (the owner's answers of 2026-12-31).

## Intent
The edits every editor has, by which a person, the Assistant or a connected agent places, moves,
trims, cuts and removes clips: "behaviour every editor has, where the decisions are rules more than
choices" (MAP.md's foundation tier). The first set was a small keyboard vocabulary (spec §2, idea
6); road map 2 added slip, roll, lift, close gap, insert and overwrite after asking "what does a
cutter reach for and not find?" (rm2 ADR). Every one keeps the same few rules, so that a person
can tell what a command will touch and why one will not go through (`editing/how-edits-work`).
MAP.md's "Who Frame Job is for" names someone who is not an editor; how much of this set that
person is meant to use by hand, and how it must feel, are not recorded; see Open.

## Promises
- P1 [agent, spec §4.4] Most commands act on the selected clips. Split, the trims to the playhead
  and Insert and Overwrite at Playhead also read the playhead; Delete and Ripple Delete act on the
  in/out range when nothing is selected; a command with no track of its own uses the current track
  (`tracks.md` P13).
- P2 [agent, foundations] Clips never push each other: a place that would need a neighbour to move
  is refused, and a drag does not go there. Only the edits made to open or close time move other
  clips (Ripple Delete, Close Gap, Insert, an agent's `insert_time`), and they move every clip that
  starts at or after the point, on every unlocked track, by one and the same amount (#42); a clip
  on another track that spans the point stays whole where it is. (The overlap a clip may keep and
  the Cross Dissolve it gets are `transitions.md` P2 and P3; markers are `markers.md` P16.)
- P3 [agent, #22] A file placed on the timeline (a Media tab drop, Insert, Overwrite, `add_clip`)
  lands whole, from its first frame, at normal speed. Its length rounds down to whole frames, so
  the clip never runs past the file's end; a video or sound file shorter than one frame of the
  project cannot be placed, and Frame Job says so. A plain drop moves nothing.
- P4 [agent, spec §6b] Insert (⌥ at the drop) cuts only the destination track at the point, opens
  every unlocked track by the file's length and lands the file in the room. Overwrite (⇧⌥)
  clears the file's length on its one track and moves nothing. Each is one edit, one undo step
  and one tool.
- P5 [agent, spec §6b] A drag or `move_clip` shifts the clips together, the same time and the same
  number of tracks apart, and stops with the earliest at the timeline's start. A nudge is the same
  move from the keys, one frame or ten with ⇧ (spec §9; which keys, `editor-window.md` P25).
- P6 [agent, #465] A dragged clip goes only where the project allows. Over a place that is
  refused it waits at the last allowed one, and a drop there springs back to it with no beep and
  no sentence; if it never reached an allowed place nothing changes. A drop that also makes a
  track (past the lanes) applies whole or not at all.
- P7 [owner asked 2026-12-25, #722] A drag that comes back to where it started is no edit: the
  project is as it was before the drag, and letting go makes no undo step.
- P8 [agent, spec §6b] A trim moves one edge and no other clip; a start trim keeps the footage
  after it in place. A media clip's edge stops at its file's ends, the end on the last whole frame
  the file holds; a clip with no file (a picture, a still, text, a shape, a graphic, an adjustment
  clip, a nest) trims to any length. Every clip keeps at least one frame (#174).
- P9 [inferred] W and E trim every selected clip the playhead is inside, and are dimmed, the keys
  beeping, when none is. The Timing section's In and Out are the same trims typed: a time past
  what the clip can reach lands at the limit with no beep and the field shows where it went, and
  a time that leaves the edge where it is beeps.
- P10 [agent, spec §6b] A slip slides the footage under a clip that keeps its place and length; it
  stops at either end of the file and keeps what it reached, and only a clip that plays a file
  slips. A roll moves a hard cut between two clips that touch exactly, their outer edges staying,
  each keeping a frame; with a gap or an overlap there it is refused: "no clip on track N ends
  where clip C begins (…), so there is no cut to roll" (#88).
- P11 [agent, spec §6b] Split cuts each selected clip the playhead is strictly inside or, with
  nothing selected, every such clip on an unlocked track; a playhead on a clip's edge cuts nothing
  there. The second piece carries on from the same footage at the same speed, with the clip's
  name, label and settings, so the cut does not show; a transition into the clip stays with the
  first piece. (What the pieces keep of actions, reveals, word timings and a nest is `actions.md`
  P38, `text-clips.md` P40, `captions.md` and `nests.md` P18.)
- P12 [owner 2026-12-30, #866] Split refuses a clip on a locked track, selected or named, with a
  sentence saying why: "the rule wins: both refuse a locked clip and say why" (X14; accepted as
  recommended; the other of the two is Split at Shot Changes). (Not yet built: today a selected or
  named clip on a locked track is cut, spec §6b.)
- P23 [owner 2026-12-31, #866] When a selection mixes locked and unlocked clips, the whole Split
  is refused, naming the locked clip; the same holds for every edit a lock stops (X14).
  (Accepted as recommended. Not yet built.)
- P21 [owner 2026-12-31, #880] Delete and Ripple Delete, the trim keys and the In and Out fields,
  the nudge keys, a drag begun on an unlocked clip, and Overwrite clearing the span it needs each
  refuse a clip on a locked track and say why, and a clip dropped onto a locked track is refused
  as Insert is (X14; the whole answer is `tracks.md` P24 to P26). (Not yet built: today each
  goes through, spec §6b.)
- P22 [owner 2026-12-31, #887] After a split the first piece keeps the fade in and the second the
  fade out. (Accepted as recommended. Not yet built: L5.)
- P13 [agent, spec §6b] Delete removes the selected clips and leaves the gaps; Ripple Delete
  removes them and closes each hole. With nothing selected and a range set, the same two keys lift
  the range (every unlocked track cut at both ends, what lies between removed, nothing moved) or
  ripple-delete it. An agent's `lift_range` may name the tracks, and a locked one named refuses
  the whole edit: "track N is locked, so nothing on it can be lifted" (#602).
- P14 [agent, #427] A range cut is judged once, on what it leaves: a cut inside a transition is
  fine when the range removes the piece it would leave too short, and only the tracks the edit
  changed are judged. (That such a cut is refused whole and never repaired is the owner's,
  `transitions.md` P20 and N2; a clip ripple that closes up to a transition's neighbour is P21 and
  N3 there, and inserted time that would slide a linked sound over a clip is P22.)
- P15 [agent, spec §6b] Close Gap closes the gap under the playhead on the current track, or the
  one double-clicked, fully or not at all. It is refused in a sentence when the playhead is on a
  clip ("…so T is not in a gap"), when no clip follows the gap, when that track is locked, when
  the shift would break the overlap rule on a track that moves, and when a linked clip would
  start before the timeline (#88, AU-91).
- P16 [agent, #465] Duplicate puts the copies on their originals' tracks straight after the
  selection's span, keeping its inner timing. An ⌥-drag, or an agent's `delta` and `track`, lands
  them where they are dropped as one edit, the overlap rule asked once, at the landing. A copy
  that would break it is refused; later clips are never pushed along.
- P17 [agent, AU-91] A clip's linked partner (its detached sound) on an unlocked track goes with
  it through a move, a split, a duplicate, a ripple and the delete of a picture. A shift that
  would put a partner before the timeline's start is refused, nothing moved: "clip S would start
  before 0: it leads its linked clip P by N ticks". (What a lock stops is `tracks.md` P17 to P19.)
- P18 [agent, spec §5.5] An edit that is refused beeps, changes nothing and makes no undo step,
  and shows its rule's sentence (`editor-window.md` P11). One that would change nothing (nothing
  selected; a slip, roll or trim already at its limit) beeps the same way with no sentence. A
  request Frame Job cannot read at all is an error: an alert for a person, an error for an agent.
- P19 [inferred] A whole drag is one undo step, and each key press or command one. The names are
  Add Clip, Insert, Overwrite, Move Clips, Nudge Clips, Trim Clip (a dragged edge), Trim Start and
  Trim End (W, E, In and Out), Slip, Roll, Split, Delete, Lift, Ripple Delete, Close Gap,
  Duplicate, and Duplicate Clips for an ⌥-drag.
- P20 [agent, spec §6e] A clip's picture and its sound are two switches. No command in the app
  flips one by itself (Detach Audio, Attach Audio and Switch by Speaker do as part of their work);
  an agent's `set_enabled` sets either, and a half it leaves out stays as it was (X3's gap, one
  way). A half that is off adds nothing and keeps its settings (`editor-window.md` P24).

## Accepted limits
- L1 [agent, #22] A clip of a whole file may end up to one frame before the file's last sample,
  and a frame-rate change may shorten such a clip by a frame.
- L2 [agent, #42] At a frame rate whose frame is not a whole number of ticks (7 fps, 59.94), a
  clip a shift moved, or an edge held one frame from another (#174), may sit off the frame grid
  by a tick, and such a cut is first drawn one frame later. A frame-rate change puts it back.
- L3 [agent, foundations] Ripple-deleting selected clips cuts nothing on other tracks: a clip that
  spans the hole stays, so what follows the hole slips against it. Rippling a range cuts every
  unlocked track and keeps them in step.
- L4 [agent, #601] When the clips removed in one ripple would stop at different places (a picture
  dissolving into its next clip, its sound running up to the next sound), the hole ends at the
  first of them and the track that had more to close keeps a gap, which Close Gap closes.
- L5 [inferred] A split copies a clip's sound fades to both pieces, so a clip with a fade-in fades
  in again at the cut and one with a fade-out dips there, until they are set again by hand. (Not
  accepted: it stands until P22 is built.)

## Not wanted
- N1 [agent, #42] Snapping each moved clip to the frame grid on its own, or both of its edges: the
  first made a one-tick overlap between clips that had touched, the second rewrites lengths a
  file's end bounds.
- N2 [agent, #22] Keeping a file's last part-frame so its final sample always plays: it would put
  a time finer than a frame in the project.
- N3 [agent, spec §6b] A gap that closes part of the way: it "leaves the user unable to tell
  whether the op ran".

## Open
- Intent: no record holds the owner's words on these edits. MAP.md's person is not an editor and
  wants the tool to do the editing. Best reading: this set must be complete and predictable for
  the Assistant and an agent to cut with, and plain enough that a person can fix one cut by hand.
  Is that right?
- For #866's and #880's fixes, not decided: each refusal's sentence. This entry's pages and spec
  §6b ("the named track is cleared whether or not it is locked") still describe a clip on a
  locked track, once selected or named, as removed, trimmed, moved and cleared, which the P12,
  P21 and P23 lines reverse; they change with the fixes.
- For #887's fix, not decided: a cut inside a fade's own length, and whether a picture's fades
  need the same look.
- X3 runs one way, so these are gaps in the app and not breaches, with no decision recorded:
  `insert_time` has no menu item or gesture, `set_enabled` has no switch, a picture's cut cannot
  be rolled without its sound by hand (`roll`'s `alone`), and a lift cannot be held to one track.
  Does the owner want any of them in the app?
- The lines tagged inferred rest on a page alone: every undo name, W and E going dim, a typed In
  or Out landing at its limit without a beep, and the fades a split copies (L5, which the owner
  has since had changed, P22).
- `editing/splitting` says there is no blade or razor tool and `editing/delete-clips` that there
  are no sync locks ("a lock is the one way to leave a track out of a ripple"). No record says
  either was considered and turned down, so neither is listed under Not wanted.
- `editing/delete-clips` documents `ripple_delete_ranges`, which MAP.md gives to Clean-up cuts;
  `editing/timing-section`, `editing/delete-clips` and `editing/close-gaps` link "the overlap
  rule" to `getting-started/refused-edits` (The editor window's page since 2026-12-31, #879; no
  line moved, since its one decision was already `editor-window.md` P11), which does not state it
  (`editing/how-edits-work` does).
- `editing/enable-picture-and-sound` lists four commands that leave a clip with its picture off
  alone; the owner's answer on #844 adds five that are to refuse (`auto-zoom.md` P18 and the four
  beside it), and the page changes with that fix.
- TL-2, TL-5 and TL-6 in `docs/manual-checks.md` (drags and trims; slip, roll and nudge; lift,
  close gap, insert and overwrite) are person checks with no record that they have been run.
