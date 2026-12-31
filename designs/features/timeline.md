# Timeline, playhead and selection

Covers: Timeline, playhead and selection
Decision records: spec §4.4 (the timeline), §4.1 (the time field), §5.2 (`name`, `label`), §6e
(`set_clip`), §7.7 (thumbnails), §7.9e (the view-state tools) and §9 (keys), which hold most of
what is recorded; spec §11 `chrome-inspector-keys.md` (SH-2), `chrome-inspector-keys-2.md` (K-4)
and `deepening-7.md` (#770) and `deepening-8.md` (#751, #769, #772); the ADR
`roadmap-02-ten-phases.md` (rm2 ADR: clip identity, a range's container);
`designs/design_handoff_chrome/README.md` (chrome handoff) and
`designs/design_handoff_sharp/README.md` (sharp handoff), normative for the metrics. §11's
`foundations.md` holds no entry about the timeline's chrome. Issue #699 holds the owner's answer
of 2026-12-30 on a split piece's filmstrip.

## Intent
A person reads the project off the timeline and steers by it: what each clip is, where one ends
and the next begins, where the playhead stands and what is selected. The one intent on record is
the owner's complaint that clip appearance in the timeline needed work, answered by "a clip is one
object" (chrome handoff, spec §4.4); coral is shared by the playhead, the selection ring and the
marquee so that "what you picked" and "where you are" agree. The playhead, the selection, the
range and the zoom are the window's view of a project, never part of it (spec §7.9e). How moving
around must feel is not recorded; see Open.

## Promises
- P1 [owner asked date not recorded, chrome handoff] A clip draws as one object: a bordered block
  tinted by its kind, with a name strip carrying the kind's symbol and the clip's name, so a person
  sees what a clip is and where one ends and the next begins without selecting it.
- P2 [agent, spec §4.4] The tint and symbol say the kind (video slate, audio green, still violet,
  text amber, shape teal, nest grey, adjustment rose), and a file's clip reads as video only while
  it shows a picture. A selected clip has a 2 pt coral ring, and trim grips only where a trim is
  possible: wide enough, on an unlocked track.
- P3 [owner 2026-09-23, SH-2] The Timeline Zoom slider's block knob reads against a quiet grey
  track in both appearances. Where following a design handoff would break Frame Job, a working
  Frame Job wins.
- P4 [agent, spec §7.7] A file's filmstrip holds one thumbnail for each second of the file, and an
  image repeats its one tile. Filmstrips and waveforms are made once per file after import and
  kept with the project.
- P5 [agent, spec §4.4] A click on the ruler moves the playhead there and a drag scrubs; the
  playhead lands on a frame. The timeline scrolls itself to keep the playhead in view while it
  plays.
- P6 [inferred] A click in a lane never moves the playhead, except on an action band, which parks
  it at that action's end. A press on the ruler pauses playback and it stays paused; ↑ and ↓ jump
  between edit points (either end of any clip, and the timeline's two ends) and leave playback
  running, and Home and End pause first.
- P7 [agent, spec §4.1] The toolbar's time field takes a typed time (`1:23`, `83.5`, `1:23:04`, or
  a full timecode in frames or milliseconds) and moves the playhead to it.
- P8 [owner asked 2026-10-30, K-4] Return, Tab or a click elsewhere in the editor ends the typing
  in that field, and in a rename field, and hands the keys back to the editor, so Space plays at
  once.
- P9 [agent, spec §7.9e] The playhead, the selection and the in/out range are view state: setting
  one is no edit and no undo step, and none is saved. An agent sets them with `set_playhead`,
  `set_selection` and `set_range` and reads them back in `get_project`.
- P10 [agent, spec §4.4] Pinch, or scroll with ⌥ or ⌘, zooms the timeline about the pointer, and
  ⇧Z (View ▸ Fit Timeline) fits the whole timeline. ⌘= and ⌘- zoom the canvas, never the timeline.
- P11 [inferred] The slider and the − and + buttons zoom about the middle of the view, a click
  about ×1.6. The zoom runs from 0.35 to 4,000 pt a second and stops at either end; every window
  opens at 42 pt a second, the zoom is not saved, and no agent tool sets it.
- P12 [agent, spec §4.4] A marquee starts from any empty timeline space and selects across tracks,
  skipping locked ones; a bare press clears the selection first and ⇧ keeps it. ⇧-click adds, ⌘A
  selects all and ⌥⌘A everything after the playhead.
- P13 [inferred] Select All, Select After Playhead and Select All on Track take clips on locked
  tracks too, and a click selects one there, to read or rename it but never to drag it. Select
  After Playhead takes clips that start at or after the playhead, never one the playhead is inside.
- P14 [agent, spec §4.4] A clip drag snaps to clip edges, the playhead, markers and the in and out
  points, and ⌘ suppresses it for that drag. N, the bar's Snap box and View ▸ Snapping switch it,
  and the choice persists between launches (chrome handoff).
- P15 [inferred] Snapping is on by default, one setting for the timeline and the canvas, with no
  agent tool. A target catches within 8 pt on screen at any zoom, the earlier of two equally close
  wins and a moved group snaps by its earliest clip's start; trims, rolls, rate stretches, marker
  drags and ruler scrubs snap too, and a slip, a Media tab drop, an action band and a fade handle
  never do.
- P16 [agent, spec §4.4] I and O set the in and out points at the playhead and ⌥X clears them. The
  range is shaded on the ruler and the lanes, changes nothing by itself, is read by Loop, the range
  deletes and the export among others, and is cleared on the way into a nest and on the way out.
- P17 [inferred] With no range, Set In runs to the timeline's end and Set Out from its start; a
  point set past the other moves the other to it, and a range of no length counts as no range.
  `set_range` instead refuses an end at or before the start, and clears the range when given
  neither end. Edits never move the range.
- P18 [owner asked 2026-12-28, #770] An agent's `set_range` with only a `start`, and no range yet,
  ends at the open nest's end, as Mark ▸ Set In does.
- P19 [agent, spec §6e] A clip's name and label are project content, written by `set_clip`: a key
  left out keeps, null or an empty string clears, a name is stored trimmed, and a change that
  changes nothing is refused. Split, duplicate, detach and paste carry both; Paste Attributes
  never does.
- P20 [agent, spec §5.2] An unnamed clip shows what it holds: the nest's name, the file's name,
  else its kind. A label is one of six colours (red, orange, yellow, green, blue, purple) drawn as
  a dot on the name strip; any other label an agent stores is kept and drawn in the neutral ink.
- P21 [agent, rm2 ADR] A double-click renames a clip in place; a nest clip opens instead and is
  renamed with ⇧⌘R. The field drops an unchanged or an empty name with no undo step, and stays on
  its clip through a relayout.
- P22 [agent, #751] Select All on Track works on the one current track: the track of the earliest
  selected clip, the front-most of those that start together, else the front-most track. The
  order the clips were selected in makes no difference.
- P23 [agent, #772] A clip's motion marks on its name strip are drawn only while its picture is
  on: a detached sound, or a camera Switch by Speaker turned off, draws neither.
- P24 [agent, #769] A selection a command sets after its own edit (Switch Angle, Switch by
  Speaker) is drawn as soon as the edit lands: the window never shows nothing selected, or too
  few, after it.
- P25 [owner 2026-12-30, #696] The In–Out range is easy to see: a stronger band on the ruler and
  marked edges. It is not drawn over the clips, which would hide them. (Accepted as recommended;
  not yet built.)
- P26 [owner 2026-12-30, #450] A faster timeline draw must look the same: it may not show fewer
  thumbnails when zoomed out. (Accepted as recommended. The speed work itself stays parked behind
  the features.)

## Accepted limits
- L1 [agent, spec §7.7] A filmstrip covers the first 600 seconds of a file. Later in a longer file
  the clip shows its plain colour.
- L2 [inferred] Fit Timeline cannot pass the widest zoom, so only about an hour fits (61 minutes
  in a pane 1,440 pt wide) and a longer project runs off the right edge.

## Not wanted
- N1 [agent, rm2 ADR] A label that tints the clip: the kind owns the tint, and a label is a badge.
- N2 [agent, rm2 ADR] A range mapped into or out of a nest: a nest clip is trimmed, so the same
  pair of times means one thing inside and another outside. It is cleared or refused instead.
- N3 [agent, sharp handoff] A status bar or a zoom HUD: the timeline bar's selection block and the
  title bar carry what a status bar would say.

## Deferred
- D1 [owner 2026-12-30, #699] A piece's filmstrip that opens and closes on its own pictures:
  making only the first and last picture of each piece exact is measured first, and built if it
  costs little; otherwise the strip stays as it is (accepted as recommended). It waits on that
  measurement.

## Open
- Intent: only the clip's look has the owner's words behind it. How scrubbing, zooming and the
  view following the playhead must feel is in no record. Best reading: a cutter who must find a
  cut at a glance and land on it in one move. Is that right?
- Most numbers a person meets here are on a page and in no record (the lines tagged inferred): the
  zoom's range and its 42 pt start, the 8 pt snap reach and its tie rule, snapping on by default,
  what never snaps. Does the owner confirm them? In particular, should a window's zoom be
  remembered with the project?
- X14 says locked tracks are never changed, yet `timeline/names-and-labels` lets a clip on a locked
  track be renamed ("a lock protects a clip's place") and `timeline/selecting-clips` lets Select
  All take it. No record holds that carve-out. Is a name outside the lock?
- X3 stops short three times with no decision recorded: the zoom and Snapping have no tool,
  `set_range` refuses a crossing where Set In and Set Out move the other point, and `set_clip`
  names many clips in one step where a person names one.
- `MAP.md` puts View ▸ Zoom In, Zoom Out and Zoom to Fit in this entry; `timeline/zoom-and-scroll`
  and spec §9 say they zoom the preview, which is "Playback and the preview".
- Spec §4.4 is behind the pages: it names three readers of the range where
  `timeline/in-out-range` lists nine, leaves the timeline's start and end out of the snap targets,
  and writes the selection block's line `Track V1 · video` where the page has `Track 2 · video`.
- No line promises how fast the timeline draws (#450). The owner's 2026-10-22 "features before
  performance" parks such work; that statement is in a session note, not in a repo document.
- K-4 reads "(the owner, 2026-10-30)". That the owner asked and an agent chose the behaviour, the
  Full Keyboard Access exception included, is in a session note, not in a repo document.
- The chrome handoff's ask is undated; its file entered the tree on 2026-09-06.
- No record says anyone saw and accepted the 600-second filmstrip or Fit Timeline's one-hour
  reach; both are listed as limits because a person meets them.
- TL-1, TL-3, TL-7, TL-8 and TL-10 in `docs/manual-checks.md` (timeline basics, the range,
  renaming, labels, the marquee) are person checks with no record that they have been run.
