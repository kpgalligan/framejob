# Clean-up cuts

Covers: Clean-up cuts
Decision records: spec §6b (`ripple_delete_ranges`, the rule's text) and §6a ("A cut is judged
by the overlap rule on what it would store"); spec §11 `deepening-5.md` (#427, its points (e) and
(f)), `cut-by-transcript.md` (TR-4, TR-12; TR-10 for the sheets' step names), `creator-jobs.md`
(CJ-9) and `creator-jobs-7b.md` (CJ-60), `creator-jobs-4.md` (TX-31), `audio-3.md` (AU-91),
`deepening.md` (D2-1), `foundations.md` ("Ripple is timeline-wide", an unnumbered bullet); the
ADRs `roadmap-02-ten-phases.md`, phase 3 (rm2 ADR) and `cut-by-transcript.md`; issue #449; issue
#901 (the owner's answer of 2026-12-31).

## Intent
One cut, shared by every command that takes many stretches out of a timeline at once: Remove
Silences, Remove Filler Words, the Transcript tab's Delete Words, and an agent's own list of
ranges. It exists so that the menu and an agent make the same single undo step (TR-4), and so that
a filler range needed "no new op": it is cut as a silence is. The page tells a person what the
commands share (the preview, one undo, how far the cut reaches, what it leaves alone), so that
having learnt one they know the other (`cleanup/how-cleanup-cuts-work`). Nothing records the
owner's words on this cut beyond the refusal in P7; see Open.

## Promises
- P1 [agent, TR-4] Remove Silences, Remove Filler Words and the Transcript tab's Delete Words each
  send the one cut an agent makes with `ripple_delete_ranges`, so the same ranges give the same
  timeline whoever sends them (Delete Words: TX-31). `detect_silence` and `detect_fillers` answer
  ranges in the shape the tool takes.
- P2 [agent, spec §6b] Each range is put on the frame grid, held to the timeline's start and put
  in order, so a pair written backwards is the same range. Ranges that touch or overlap then
  become one cut: two that meet leave one hole and one shift, and no sliver of a clip between
  them.
- P3 [agent, spec §6b] Every time in the list is a time in the timeline as it was before the
  edit. Sending the list is therefore not the same as sending one `ripple_delete_range` per pair.
- P4 [agent, foundations] Each cut is a ripple delete of a range: every unlocked track is cut at
  both ends, what lies between is removed, and everything after it closes up by the cut's length.
  (The ripple's own rules are `core-timeline-edits.md` P2 and P13; what a cut leaves of a nest
  clip is `nests.md` P13.)
- P5 [inferred] Working on selected clips changes what a command listens to or reads, never how
  far its cut reaches. A conversation is cut as one: everyone's track is cut at the same moment.
- P6 [agent, spec §6b] A locked track is neither cut nor moved, even where it lies inside a range
  (X14), so it falls out of step with everything that closed up. (What each command still hears
  or reads on a locked track: `remove-filler-words.md` P11, P12.)
- P7 [owner 2026-11-12, #427] A batch cut that would break the overlap rule is refused whole, in a
  sentence naming the clips and lengths, as every other edit is. Nothing is cut.
- P8 [agent, #427] The list is judged once, on what all its ranges together would leave, and only
  on the tracks the cut changed: one range too close to a transition stops every range, for both
  sheets and Delete Words alike. (The sentence, and that nothing is repaired: `transitions.md`
  P20 and N2.)
- P9 [agent, #427] The two commands' own ranges keep clear of every overlap by its own length on
  each side, so a person meets P7 only on a track that already breaks the overlap rule, where the
  sentence names the pair to fix. An agent's own ranges get no such care: they meet the refusal
  like any cut, and a range through a nest clip cuts it. (The commands' protection of nests and
  transitions: `remove-silences.md` P9, P10; `remove-filler-words.md` P10.)
- P10 [agent, AU-91] A clip that moves takes its linked partner on an unlocked track with it.
  When that would put a clip before the timeline's start, the whole list is refused and nothing
  is cut (the sentence is `core-timeline-edits.md` P17). From a sheet it is refused as any edit
  of a person's is, with a beep and the sentence at the inspector's foot (`editor-window.md` P11).
- P11 [agent, spec §6b] The whole list is one undo step, however many ranges it holds (X2).
  Markers stay at their times (`markers.md` P16). A list whose ranges all come out empty changes
  nothing and makes no step; an agent's call with an empty `ranges` is an error naming the call
  (`agent-access.md` P36).
- P12 [agent, TR-12] An agent's `ripple_delete_ranges` names its undo step "Ripple Delete",
  whatever it cuts: silences, fillers, a false start or its own ranges. The sheets keep "Remove
  Silences" and "Remove Filler Words", and the Transcript tab "Delete Words".
- P13 [agent, CJ-60] A project holds at most 4,096 clips, and this cut is one reason the ceiling
  was not raised (L1).
- P14 [inferred] Each cut can add a clip for every clip it cuts through, so a list that would take
  the project past 4,096 clips is an error and nothing is cut. (Delete Words refuses first, in its
  own sentence: `edit-by-transcript.md` P35.)
- P15 [inferred] A single pair may be written flat, `[from, to]`. The tool answers `new_clips`,
  the pieces left after each range of any clip a range's end cut.
- P16 [inferred] Nothing changes until Remove. While a sheet is open every span it would remove is
  shaded coral on the ruler and in the lanes, about twice as strong as the in/out range's wash,
  under the clips, the ticks and the marker flags. The shading goes when the sheet closes, however
  it closes.
- P17 [inferred] The sheet reads the cuts it would make and the time they remove ("23 cuts ·
  removes 00:00:04:12", "1 cut"); with none it reads "No cuts" and Remove is dimmed. Remove makes
  exactly the cuts counted. Both sheets' footnote says "markers keep their place". (The count's
  Timecode and the sheet following an agent's edit are the commands' lines: `remove-silences.md`
  P15, P17; `remove-filler-words.md` P16, P17.)
- P18 [inferred] Playback pauses when a sheet opens, and the window's other editing commands are
  off until it closes.
- P19 [inferred] Each of a command's cuts starts on the next whole frame and ends on the one
  before, so an edge can leave up to a frame of room tone or of a filler, and never clips the next
  word. (Each command's own edge rule: `remove-silences.md` P3, `remove-filler-words.md` P9.)
- P20 [inferred] With a nest open the cut is made on the nest's own timeline (X14); an agent
  names the nest with `scope` or opens it with `set_scope`, and its ranges are then in the nest's
  own time.
- P21 [owner 2026-12-31, #901] The sheet names the locked tracks that will be left behind.
  (Accepted as recommended. Not yet built: Remove Silences' sheet says nothing of locks, and
  Remove Filler Words' counts only locked clips that play speech.)

## Accepted limits
- L1 [measured, CJ-60] The cut is slow on a very large project: 100 ranges over 4,096 clips on
  four tracks took 3.7 s (0.36 s at 512 clips), and its undo 56 ms. #449 holds the work.
- L2 [agent, TR-12] After an agent's silence or filler cut, Edit ▸ Undo reads "Undo Ripple
  Delete", not the sheet's name.
- L3 [inferred] A marker after a cut sits over later material than it did; the page tells a
  person to check any placed on a particular moment. (`markers.md` Open asks whether that is
  wanted.)

## Not wanted
- N1 [agent, TR-12] A name the caller passes for the undo step: every tool's step name is fixed by
  the tool, and free text from an agent would land in Edit ▸ Undo.

## Open
- Intent: no record holds the owner's words on what the clean-up commands must share, or on how a
  cut should treat the rest of the timeline (every unlocked track, always). The paragraph above
  is a reading of TR-4 and the page. Owner to supply.
- The owner's one decision here is the refusal (P7). Every other rule is an agent's or the page's:
  the merge of touching ranges, markers staying put, the undo names, and all of what a sheet shows
  (P16 to P19), for which no decision record was found at all.
- A cut closes every unlocked track, so a locked music bed or caption track falls out of step
  (P6); the sheet is to name those tracks (P21). Nothing can hold a clean-up cut to some tracks
  (a lift can be: `lift_range`'s `tracks`), and `editing/delete-clips` says there are no sync
  locks. Whether all-or-locked is what the owner wants for someone who is not an editor was not
  asked.
- What a person sees when a sheet's Remove would pass 4,096 clips (P14) is on no page and in no
  record; only the tool's error is documented.
- The page says a cut an agent makes is "under the same rules" as Remove. The cut's rules are the
  same; the protection of nests and transitions is the commands' own (P9), so an agent's own
  ranges do not get it. The page does not say so.
- MAP.md's `decisions:` line names #601, which is about ripple-deleting selected clips and
  belongs to Core timeline edits and Transitions (`transitions.md` P21); nothing in it concerns a
  list of ranges.
