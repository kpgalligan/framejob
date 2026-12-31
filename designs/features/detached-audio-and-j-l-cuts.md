# Detached audio and J- and L-cuts

Covers: Detached audio and J- and L-cuts
Decision records: spec §11 `audio-3.md` (AU-90..AU-97, road map "audio" AP9), `audio-4.md` (AU-157,
#468), `audio-5.md` (AU-166, #589), `deepening.md` (#88), `deepening-6.md` (#601 (b)),
`speed-ramps-2.md` (SR-19 (e)); spec §5.2a (`linked`, format 28), §6a (linked pairs), §6b;
`designs/adr/audio.md` ("Split edits", and its pointer to AP9's record in `archive/audio.md`);
issues #880, #892 and #879 (the owner's answers of 2026-12-31)

## Intent
A person, or an agent driving Frame Job, puts a clip's sound on a clip of its own so that it can be
trimmed, moved or processed apart from the picture, and lets a shot's sound start before its
picture or run on under the next shot (a J- or L-cut) without the two ever drifting apart. Road map
"audio" AP9 set the job as "J- and L-cuts that keep sync, and Detach Audio made reversible", and
the owner chose how: a linked pair (AU-90). Who needs a split edit, and how it must feel, are in no
record; see Open.

## Promises
- P1 [agent, spec §6b] Detach Audio (Clip ▸ Detach Audio, ⌥⌘D, the button in the Sound sub-tab's
  Mix section, `detach_audio` for one clip) switches the clip's sound off and makes a sound-only
  clip on the track directly below, from the same file with the same in point, length and speed.
  A clip on the bottom track gets a new track underneath for it.
- P2 [agent, SR-19] The sound clip keeps the original's audio settings and a copy of every action,
  so its volume actions go on working and a ramped clip's sound follows the same ramp. (Its
  name and label are `timeline.md` P19; the picture settings it keeps are `editor-window.md` P24.)
- P3 [agent, AU-157] Ducking goes with the sound: Detach Audio takes it off the picture half, and
  a picture half never ducks, even when a duck is later set or pasted on it.
- P4 [agent, #88] A clip with nothing to detach is refused: "clip C has no audio to detach: …",
  ending "it is not a media clip", "media M has no audio track" or "its audio is switched off",
  asked in that order. The last is what an already detached clip answers.
- P5 [agent, #88] With several clips selected, those that can be detached are, in one undo step,
  and the rest are skipped. A reason shows only when none could be: this is the one path in the
  app where a refusal's sentence is dropped (X1; until P31 is built).
- P31 [owner 2026-12-31, #892] Detach Audio over several clips names the ones it could not
  detach. (Accepted as recommended. Not yet built.)
- P30 [owner 2026-12-31, #880] Detached sound landing on a locked track is refused (X14;
  `tracks.md` P25). (Accepted as recommended. Not yet built: today the sound lands on the track
  below whatever its lock.)
- P6 [inferred] Where the sound would land on other clips, the overlap rule decides
  (`transitions.md` P2): an overlap with one clip of up to half the shorter becomes a Cross
  Dissolve, and anything past that, or over an adjustment clip, refuses the detach. The sound
  always goes to the next track down, never to a track chosen or made for it.
- P7 [owner 2026-10-30, AU-90] The two clips are a linked pair. Each is an ordinary clip on its own
  track, and every edit that places one keeps both in step in time.
- P8 [owner 2026-10-30, AU-90] Trimming the sound half's edge alone makes the J- or L-cut. The half
  grabbed decides, with no modifier key.
- P9 [agent, AU-91] The link follows time, not track: only the clips dragged or named change
  track, so a sound dragged to another track goes there alone and its picture stays. A move stops
  both halves where either would start before the timeline, so a lead is kept. (What travels with
  a clip through a move, split, duplicate, ripple and nest is `core-timeline-edits.md` P17 and
  `nests.md` P4; that a lock stops it is `tracks.md` P19.)
- P10 [agent, AU-91] Two neighbouring detached shots leave their sounds side by side on one track,
  where lengthening one into the other is a Cross Dissolve and not a split edit. On a track of
  its own the sound overlaps nothing, which is why a partner keeps its own track.
- P11 [agent, AU-91] Deleting a sound half alone leaves its picture, silent and no longer linked:
  Detach Audio, then Delete, is the one way the app drops a clip's sound. Ripple Delete of either
  half takes both.
- P12 [agent, AU-92] A split through both halves pairs the two pieces on each side of the cut.
  When the cut crosses only one (as under a lead), the uncut partner stays linked to the piece
  sharing more of its time, the first on a tie, and the other piece has no link.
- P13 [agent, AU-93] A trim or roll on the picture carries to its sound when the same edges line
  up and the sound's track is unlocked; a lead already made is not lined up, so the picture then
  trims alone. On the sound half, the timeline's trim and roll, and W and E, move the sound alone.
- P14 [agent, AU-93] An agent asks for that: `trim_start`, `trim_end` and `roll` take `alone`,
  false by default. Without it a trim on either half whose edge lines up with its partner's moves
  both; with it the named clip moves alone, the picture included, which no gesture does (X3's
  one-way gap).
- P15 [inferred] A sound's edge stops at the first or last frame of its file and at the start of
  the timeline, and the sound keeps at least one frame. W and E only shorten it.
- P16 [agent, AU-94] Slip slips both halves, by the smaller of what each has room for.
- P17 [agent, AU-94] Adding, moving, changing or removing a Speed action on either half is refused
  like every other change of speed or direction: "clip C is linked to clip P: Attach Audio before
  changing its speed or direction". (The rate, fit and stretch are `clip-speed.md` P34, Reverse
  `reverse.md` P5.)
- P18 [agent, AU-96] Whatever edit leaves half a pair behind (a half deleted, overwritten, nested
  without the other, its track removed) clears the other half's link. Copies made together arrive
  as a pair, and a copy whose partner was not copied has no link. (Copy and Paste are
  `copy-paste-and-paste-attributes.md` P3, a removed track `tracks.md` P11. That Copy brings a
  picture's sound even from a locked track is the owner's of 2026-12-31,
  `copy-paste-and-paste-attributes.md` P36.)
- P19 [agent, AU-90] A link is mutual and sits inside one timeline or one nest. A file holding a
  one-sided link is refused on open: "clip A is linked to clip B, which is not linked back".
- P20 [owner 2026-11-12, AU-166] When an overwrite replaces the piece of a sound that a picture on
  a locked track is linked to, the pair is over: the picture stays whole and its link is cleared,
  not moved to a piece that survives.
- P21 [agent, AU-166] Which piece that is follows P12 at each of the overwrite's two cuts in turn,
  so it is not always the longest piece left.
- P22 [agent, AU-97] Each half shows a link symbol after its kind symbol in the name strip.
  Selecting one draws the other with a dashed ring in the accent colour; the selection itself
  stays what was clicked.
- P23 [inferred] The picture half has no Sound sub-tab: everything about the sound, the Attach
  Audio button included, is reached by selecting the sound half.
- P24 [agent, AU-95] Attach Audio (Clip ▸ Attach Audio, ⇧⌥⌘D, the button in Mix, `attach_audio`
  naming either half) merges a pair back into one clip. The picture's sound comes back on with
  the sound clip's audio settings, each of its actions takes the audio values of the sound clip's
  action at the same place, and the sound clip is removed, its track staying.
- P25 [agent, AU-95] Attach Audio needs the two to cover the same time: the same start, length, in
  point and speed, and the same actions at the same times with the same curves. A J- or L-cut is
  refused: "clip V's picture and clip S's sound do not cover the same time; trim them to match
  before Attach Audio".
- P26 [agent, AU-95] The other two refusals: "clip C is not linked to a detached sound", and
  "clips A and B are not a picture and its detached sound" for a pair that is not one half with
  its sound off and one with it on.
- P27 [agent, AU-97] With several pairs selected each one merges, as one undo step.
- P28 [inferred] Clip ▸ Detach Audio is dimmed with nothing selected, and Clip ▸ Attach Audio until
  the selection holds a linked clip. The Attach Audio button stays live and beeps when it holds
  none.
- P29 [measured, audio ADR] In an export a 15-frame J-cut's sound starts 0.4999 s before its
  picture and an L-cut's ends 0.5000 s after, within 1 ms, through a move and a ripple, and the
  L-cut's tail through a split and a nest as well. An attached pair's export equals a
  never-detached clip's. (AP9's record in `archive/audio.md`, where the ADR points;
  `ap9_split_edits_proof.py` A2 to A6.)

## Accepted limits
- L1 [agent, audio ADR] Under an overwritten picture the linked sound becomes three abutting
  pieces, the middle one unlinked. `ripple_delete_range` over a J-cut's lead cuts the lead off
  where it could have refused.
- L2 [inferred] No command breaks a link and keeps both halves. A sound that must move freely is
  made by copying the sound half, pasting it and deleting the linked one.
- L3 [inferred] Once a detached sound is deleted, no control in the app turns the picture's own
  sound back on: Undo does, and an agent's `set_enabled` (`core-timeline-edits.md` P20).
- L4 [agent, #601] Ripple-deleting a pair whose picture dissolves into its neighbour while its
  sound butts the next sound closes both tracks by the smaller amount, leaving a gap on the
  sound's track that Close Gap closes. (The rule is `transitions.md` P21.)

## Not wanted
- N1 [owner 2026-10-30, AU-90] One clip whose sound overhangs its picture, in place of the linked
  pair: the owner chose the pair. The record's reason: it would have changed the one kind of
  track, the plan, playback, export and the overlap rule.
- N2 [owner 2026-10-30, AU-90] ⌥-drag as the way to trim one half alone, as the road map first
  worded it: ⌥ on an edge is already Rate Stretch.
- N3 [owner 2026-11-12, AU-166] Moving a link to a surviving piece after an overwrite removes the
  linked one: it needs a locked track to arise, and would pick one of two leftovers by a tie rule
  nobody would predict.
- N4 [agent, AU-93] A gesture that trims the picture half alone while its edge lines up with its
  sound's: out of scope; an agent sends `alone`.
- N5 [agent, AU-91] A ripple delete that leaves half a pair behind: the half left would be out of
  sync with everything that moved.
- N6 [agent, SR-19] Cutting the sound clip's actions down to speed and sound: it keeps them all,
  so switching its picture back on loses nothing.
- N7 [agent, AU-94] Re-timing both halves of a pair together: `clip-speed.md` N3 and `reverse.md`
  N6 hold the reason. Attach Audio, the change, then Detach Audio is the way.

## Open
- Intent: no record says who a split edit is for or how it must feel. MAP.md's reader "is not an
  editor", and a J- or L-cut is an editor's technique, made here by hand. Is it for that
  reader, for an agent working on their behalf, or kept for the occasional editor?
- Attach Audio's standing: AU-90's heading names it inside the sentence it attributes to the
  owner, but the question put to the owner (AP9: the linked pair, or one clip with an overhanging
  sound) did not ask about it. Its lines here are tagged `agent`, and the owner left them as
  agents' defaults on 2026-12-31 (#879).
- Locks: landing a detached sound on a locked track is refused (P30). No page or record says
  whether Detach Audio may act on a picture on a locked track, or Attach Audio remove a sound
  from one; X14's words cover both, and #880 leaves them to its fix.
- For #892's fix, not decided: the sentence that names the clips skipped (P31), and where it
  shows.
- Unlinking (L2): does the owner want a command that breaks a link and keeps both halves? Today
  it takes a copy, a paste and a delete.
- Where the sound lands (P6): when the track below is in the way the detach is refused and the
  person must make room. Should Detach Audio make a track instead? No record weighed it.
- The picture half's missing Sound sub-tab and the Attach Audio button's place (P23, P28) are on
  the pages only; AU-97 says just "a button beside Detach Audio in the Sound tab's Mix section".
- A ⌥-drag rate stretch on a linked clip does nothing and says nothing; `clip-speed.md` holds that
  question under its own Open.
- SE-24 (the link symbol and ring at every height, a J-cut heard in the preview) and SE-42 (a
  detached ducker) are person checks; no record says they have been run.
