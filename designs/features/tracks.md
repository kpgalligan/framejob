# Tracks

Covers: Tracks
Decision records: spec §2 (one kind of track), §4.4 (the header, a track's own menu, Track size),
§5.2 (a track's fields), §5.6 (the 64-track cap), §6c (`add_track`, `remove_track`, `move_track`,
`set_track`, `remove_empty_tracks`) and §7.2 (a hidden track), which hold most of what is
recorded; spec §11 `deepening-4.md` (#465), `deepening-7.md` (#832), `deepening-8.md` (#751,
#780) and `audio-3.md` (AU-91, AU-96); the ADR `roadmap-02-ten-phases.md` (rm2 ADR: locks, the
current track); `designs/design_handoff_chrome/README.md` (the S / M / L heights). Issue #717
holds the owner's answer of 2026-12-30 on the header's switches; issue #880 the owner's answer of
2026-12-31 on what a lock stops (with #866 for a mixed selection). §11's `foundations.md` has one
sentence on locks (a ripple runs across unlocked tracks) and `chrome-inspector-keys.md` none on
tracks.

## Intent
A track is a row on the timeline that holds clips, and the tracks are the layers of the video: a
higher lane draws in front (`timeline/tracks`). The founding idea is one kind of track, so the
model stays simple: any track holds any clip, and nothing is a video track or an audio track
(spec §2). A person adds, names, reorders, hides, locks and sizes tracks (MAP.md); a lock is there
to protect a track from being moved or cut by accident while everything around it is edited
(`timeline/hide-and-lock-tracks`). The owner's own words on tracks are in no record; see Open.
Mute, Solo and Mix… are held by "Track mixing and stems" and Matte by "Matte tracks".

## Promises
- P1 [agent, spec §2] There is one kind of track. Any track holds any mix of clips, and the top
  lane is the front-most track.
- P2 [agent, spec §6c] Track ▸ New Track (⇧⌘N) adds an empty track at the front. An agent's
  `add_track` puts one at any place in the stack, 0 being the back, and can name it as it is made
  (its twist on X3: the tool gives more than the menu).
- P3 [inferred] A new track is named `Track N`, N being one more than the tracks there were, so
  the name stays through a reorder and two tracks can share one. A track with no name, which only
  an agent's `set_track` can leave, shows `Track N` by its place counted from the back.
- P4 [agent, spec §5.6] A project holds at most 64 tracks, the tracks inside nests counted. Past
  that nothing is added, and the error names the count and the limit.
- P5 [agent, spec §4.4] Dragging clips above the top lane or below the bottom lane makes a new
  track for them, and a drop that is refused there makes none (#465).
- P6 [inferred] A double-click on a header renames the track in a field in place. Return, Tab or
  a click elsewhere keeps the new name; Esc or an emptied field keeps the old one, and spaces at
  either end are dropped.
- P7 [agent, #780] Dragging a header reorders the stack: a line marks the gap the track lands
  in while it is dragged, and a change to the track list under the drag ends it. `move_track`
  takes a place in the stack, 0 being the back.
- P8 [agent, spec §6c] A project always keeps one track: Remove Track is greyed out on the last
  one and `remove_track` refuses it in a sentence. `remove_track` also refuses a track that holds
  clips, naming them, unless `with_clips` is true, and never asks (X3).
- P9 [agent, spec §4.4] In the window an empty track is removed at once. A track that holds
  clips asks first, from Track ▸ Remove Track and from the track's own menu alike, in a question
  titled with the track's name that says how many clips go with it.
- P10 [owner asked 2026-12-28, #832] The question before Remove Track acts only on the clips it
  counted: when the track's clips have changed before the answer, nothing is removed and the
  inspector's foot says so.
- P11 [agent, AU-96] Removing a track takes only the clips on it. A linked picture or sound on
  another track stays, and is no longer linked.
- P12 [inferred] Track ▸ Remove Empty Tracks removes every track that holds no clips as one undo
  step, hidden, locked and named ones included. When every track is empty the back-most stays,
  and when none is empty it beeps.
- P13 [agent, #751] A Track menu command that names no track acts on the one current track: the
  track of the earliest selected clip, the front-most of those that start together, else the
  front-most track. A right-click or ⌃-click on a header, or on the empty part of a lane, opens
  that track's own menu instead, which acts on the track clicked whatever is selected and checks
  each switch that is on; a right-click on a clip opens nothing (spec §4.4).
- P14 [inferred] In the Track menu only Solo shows a checkmark; Hide Video and Lock Track are
  read from the header. The undo steps are named New Track, Remove Track, Remove Empty Tracks,
  Rename Track, Reorder Track, Hide Track and Lock Track.
- P15 [agent, spec §7.2] Hide Video takes a track's picture out of the preview and every export,
  inside a nest as much as outside. It is a picture rule: the track's sound plays on (MT-2), and
  its clips stay on the timeline, where they can still be selected and edited.
- P16 [agent, spec §4.4] A locked track's lane is hatched and its clips show no trim grips. A
  marquee skips them (`timeline.md` P12) and the canvas does not hit them (`picture-layout.md`
  P1); a click on the timeline still selects one (X14, `timeline.md` P13).
- P17 [inferred] A locked track's clips cannot be dragged, trimmed, slipped or rolled with the
  mouse, and their fade handles, volume lines and action bands do not respond. The lock protects
  where a clip sits, not what it looks like: the inspector still changes it, and a locked track
  can itself be renamed, hidden and reordered.
- P18 [agent, rm2 ADR] Insert onto a locked track and Close Gap on one are refused, saying why;
  Overwrite onto a locked track is not, "because a lock only governs what may shift". (Until P24
  is built: the owner's answer of 2026-12-31 has Overwrite refuse too.)
- P19 [agent, AU-91] Locks win over links: a clip on a locked track is not moved, cut or deleted
  along with its linked partner on an unlocked track.
- P20 [agent, spec §4.4] Track size is S, M or L, from the timeline bar or View ▸ Timeline Track
  Height. A track's contents pick the row within it: only text and shapes 30, 44 or 58 pt; only
  clips that sound and do not draw 40, 60 or 82 pt; anything else, an empty track included, 54,
  84 or 116 pt. At S a clip is its name strip and little else, which is intended.
- P21 [inferred] Medium is the default. The size is a view setting and not part of the project:
  it is remembered between launches for every project, makes no undo step, and changes only the
  window it was chosen in until the next window opens. Lanes keep their heights while a clip is
  dragged and settle at the drop.
- P22 [agent, spec §6c] `set_track` changes a track's name and switches in one call, and what it
  leaves out keeps its value; a track that does not exist, or a place past the end of the stack,
  is an error. The five track tools take `scope` and work on a nest's own tracks.
- P23 [owner 2026-12-30, #717] The track header's switches are accessibility elements, so
  VoiceOver reaches them. (Accepted as recommended; not yet built.)
- P24 [owner 2026-12-31, #880] The lock rule (X14) wins for each of these, and each refuses and
  says why: Delete, Ripple Delete and Cut removing a locked clip; the trim keys and the In and
  Out fields trimming it; the nudge keys and a drag begun on an unlocked clip moving it;
  Overwrite clearing the span it needs on a locked track; Remove Track removing a locked track
  with its clips. ("Your recommendation. Lock prevents changes." Not yet built:
  `timeline/hide-and-lock-tracks` lists each as getting past a lock.)
- P25 [owner 2026-12-31, #880] Putting something onto a locked track (a dropped or pasted clip,
  detached sound landing there, imported captions) is refused too, as Insert already is.
  (Accepted as recommended. Not yet built.)
- P26 [owner 2026-12-31, #880] Changing how a locked clip looks or sounds without moving it (the
  inspector, Paste Attributes) stays allowed. ("Yes to the one lock exception".)
- P27 [owner 2026-12-31, #866] A selection that mixes locked and unlocked clips is refused whole,
  naming the locked clip, for every edit a lock stops. (Accepted as recommended. Not yet built.)

## Not wanted
- N1 [agent, spec §2] Separate video and audio track types: one kind of track is one of the six
  ideas that keep the model simple, and an audio-only clip simply draws a waveform.

## Open
- Intent: no record holds the owner's words on tracks. Best reading: someone who is not an editor
  should never have to learn track types or routing, only "higher is in front", and should be
  able to lock a finished layer and stop worrying about it. Is that right?
- The lock: the owner answered on 2026-12-31 (the P24 to P27 lines, #880), after Split and Split
  at Shot Changes (#866) and a locked caption track in Make Vertical Version (#855). Not asked,
  and left to #880's fix: each sentence; whether a locked track may still be reordered (the page
  says it can; P17 says renamed, hidden and reordered); Attach Audio taking a sound off a locked
  track. New Project from Range still cuts a locked track's clips in the new project: the
  project being edited is untouched (the recommendation's own note, not a line of the answer).
  `timeline/hide-and-lock-tracks`, spec §6b and the rm2 ADR's sentence change with the fix.
- The lines tagged inferred rest on a page alone: how a new track is named, the rename field's
  rules, Remove Empty Tracks keeping the back-most track and beeping, the undo names, Medium as
  the default and the size being one setting for every project. Does the owner confirm them?
- Track ▸ Hide Video and Track ▸ Lock Track show no checkmark, while Solo and the track's own
  menu do. The page gives the reason for Solo; no record says the other two were meant to show
  none.
- X3 stops short once with no decision recorded: no agent tool sets the track size, which the page
  explains as a view setting.
- Spec §6c's entry for `remove_empty_tracks` is empty after its dash; what the op does is on
  `timeline/manage-tracks` and nowhere in the spec. Spec §2 names five kinds of clip where
  `timeline/tracks` names eight (a graphic, a nest and an adjustment clip came later).
- `MAP.md`'s decisions pointer names `chrome-inspector-keys`, which holds nothing about tracks;
  the records are the spec sections and the entries in this brief's "Decision records" line.
