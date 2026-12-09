# Spec §11 — decisions: Deepening, a clip ripple closing up to its neighbour onward (road map 7)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

The entries continue [`deepening.md`](deepening.md), so a citation never has to say which file. This
file holds #601 and #654, and a new decision of this kind is appended here. It is new because
[`deepening-5.md`](deepening-5.md) had reached the spec's ~500-line split rule (2026-11-11).

- **#601 — a clip ripple closes up to the neighbour that begins inside a
  removed clip, and is refused when a track it moved breaks the overlap
  rule.** (Owner, 2026-11-13: option 1 of the issue, with option 2's refusal
  kept behind it. Recorded before the code. Amends #427 (g)'s
  `ripple_delete {clips}` clause, §6a's linked-pair and #427 paragraphs and
  §6b's `ripple_delete` row.) On one track A [0, 4 s), B [3 s, 8 s), C [7 s,
  12 s), D [12 s, 20 s), each overlap a dissolve, `ripple_delete {clips:
  [B]}` shifted by B's 5 s at 8 s: C, which starts inside B, stayed at 7 s,
  and D slid to 7 s, wholly under it, stored past the rule; every range cut
  that moved that track was then refused naming C and D. Driven in the app
  before the fix (`refusal_proof.py` 12b–12e, red on Debug built from
  aa5a1512).
  (a) Where a removed span ends. The spans are still the union of the
  removed clips' spans, each one's linked partner included (AU-91), closed
  right to left. A merged span now ends at the earliest start of a
  surviving clip that begins strictly inside a removed clip of that span on
  the removed clip's own track, when that track is unlocked; with no such
  clip it ends at the removed clips' end, as before. Everything on an
  unlocked track starting at or after that end shifts left by the span's new
  length, so in the example the span is [3 s, 7 s): C to 3 s, D to 8 s, every
  unlocked track by 4 s. A clip on another track that began inside the old
  span but at or after the new end moves with it; one that straddles the
  new end stays (rule 3 of `edit_time.rs`, unchanged).
  (b) One amount everywhere; the first start wins. When the removed clips
  of one merged span would stop at different places — a linked pair whose
  picture dissolves into its neighbour at 7 s while its sound butts the next
  sound at 8 s, or clips selected on two tracks — the span ends at the
  earliest. The later end is exactly the stored overlap this issue is about
  (the earlier neighbour stays, the clip after it slides under it), so it
  could only be refused, and refusing "ripple-delete a detached pair with a
  dissolve" is the everyday refusal the owner turned down. The earlier end
  keeps every track in step and leaves a visible gap on the track that had
  more to close (in the pair above, the next sound lands at 4 s, one second
  after the hole's start: the second its picture's dissolve covers), which
  `close_gap` closes.
  (c) A removed clip on a locked track pulls nothing back: its neighbour
  cannot move, so nothing can slide under it, and the other tracks close its
  full length as before.
  (d) Unchanged: the span's start (C lands on A by the overlap A had with
  B and keeps its own stored transition; a clip with none gains the minted
  dissolve, as any ripple that brings two clips together does); locked
  tracks never move; markers stay; a partner moves with its clip whatever
  its start; the before-0 refusal comes first.
  (e) The backstop. After every shift, each track holding a clip whose
  start changed is judged whole by THE overlap rule, in the project's track
  order, and the first violation refuses the op, nothing removed, in the
  rule's own sentence (`check_overlap_rule`'s: the over-half pair, two
  neighbours on one side, an adjustment clip in an overlap). A track the
  ripple did not move is not judged, as `close_gap` does not (#427 (b)), so
  removing a clip from a track that already breaks the rule elsewhere still
  applies when nothing on it moves; a moved track already past the limit
  refuses, as #427 (c) has it for the range cuts.
  (f) What the backstop refuses that used to be stored: another track's
  clip sliding more than half under a clip that straddles the span's end; a
  multi-track selection of unequal lengths with material between (track 1
  B [3 s, 5 s), K [5 s, 20 s), L [20 s, 30 s), track 2 X [3 s, 20 s):
  removing B and X slid L under K); and a successor too short for the
  overlap it inherits at the span's start (A [0, 4 s), B [3 s, 8 s), C
  [7.5 s, 9 s): C would sit under A by 1 s, over its 0.75 s). Refused, never
  repaired (#427 (d)): no transition is shortened and nothing is moved
  further.
  (g) Where a person meets it: ⌘⌫ (Edit ▸ Ripple Delete) with clips
  selected, at the inspector's foot; the tool's error "Ripple Delete was
  refused at ripple_delete: …". The op's arguments do not change, and
  nothing persisted does: no format bump.
  Proofs: `core/tests/ripple_close_up.rs` R1–R9 with hand mutants on the
  closing end, the union, the removed set, the earliest start, the lock,
  "begins inside", the backstop and the moved-tracks rule;
  `refusal_proof.py` section 12 (12b–12e red on the unfixed Debug build,
  then green on Release).
- **#654 — a structural edit's item swap keeps the old picture on the
  canvas until the new item displays a frame.** (Recorded before the fix was
  verified; the issue's own expectation, from the Motion graphics video's
  takes.) Every Insert ▸ Graphic… turned the preview black for about two
  frames. The cause, measured on the unfixed tree by
  `insert_flash_probe.py` (1 ms samples of the editor's own layer): an
  inserted clip adds instruction boundaries, so `Playback.update` takes the
  structural arm and `finishRebuild` replaces the player's item; from the
  swap the `AVPlayerLayer` displays no buffer until the new item's first
  composed frame, 13–40 ms over six runs on a quiet host (T0, the paused
  insert, 17–29 ms; Insert ▸ Shape and its undo alike; about 1 s and more
  with the host loaded by other builds), while a property edit's longest
  run with no buffer is 0 ms. The canvas
  background (`PreviewCanvasView.layoutCanvas`), black by default, shows
  through. The gap is long because AVFoundation makes a new `Compositor`
  per item, so its renderer's caches start empty.
  (a) The source and the layer. The compositor keeps the last frame it
  finished (`Compositor.lastComposedFrame`, under its lock, never cleared),
  and the hold is that frame's IOSurface on a plain `CALayer` named
  `FrameJobPreviewHold`, a sibling of the player layer in its superlayer,
  `zPosition` 1, `.resizeAspect`, the player layer's frame, hidden when idle
  (`PreviewHold.swift`). Every write is in a transaction with actions
  disabled, and `begin` flushes it. A `cacheDisplay` of the editor's view
  paints the hold (measured 2026-12-08, the well's centre at
  `insert_flash_probe.py` E1's held moment: mean 146.4 with the hold up, 0
  on the unfixed tree). So a capture taken while a hold is up (the offscreen
  harness; `snapshot_ui` with `fill_preview` false) may show the outgoing
  picture in the well where it otherwise shows the canvas background. Its
  window is from a structural edit's swap, on an item that had composed a
  frame, to the new item's first displayed frame, never later than `limit`
  after the landing ((c)): 13–40 ms on a quiet host. Both captures settle
  on two byte-identical passes 20 ms apart, which a still hold that long
  can satisfy, so a capture can meet one. That is accepted, for these
  reasons and no others: nothing about the picture is claimed offscreen
  (pixel claims go over MCP); the harness and `snapshot_ui` capture a
  settled editor, and a hold lives only in that window; `snapshot_ui`'s
  default fill is a view above the player's host and covers a hold.
  (b) The begin. `beginHolds()` is `finishRebuild`'s first statement after
  `holding = false` in its success arm, while the outgoing item is current
  and `built` is its composition. A frame with no IOSurface, or none at all,
  changes nothing (a hold already up stays). Two exceptions: no hold for an
  HLG composition (a plain `CALayer` is not known to show an HLG surface as
  the player layer does), and none paused at or past the outgoing
  composition's end (`refreshPausedFrame`'s test), where the end tick
  displays black whatever was composed last, so a hold would paint a
  picture that was not on screen.
  (c) The release. The landing is the first completed seek on the new item
  (`holdsLanded()`, `seekFinished()`'s second statement, before the
  `pendingSeek` return: `finishRebuild` bumps `seekSerial`, so every
  completion heard after a `begin` is the new item's, and a position queued
  behind it — a scrub, a held arrow key — never postpones it). Playing, the
  hold ends there. Paused, it ends at the first poll, at once and then every
  1/120 s on a run-loop `Timer` in the common modes, where the player layer
  displays a buffer whose IOSurface is not the held one, and never later
  than `PreviewHold.limit`, 0.5 s, after the landing. A hold hears its
  landing once: later seeks never restart the limit. Dropping the item
  (`startRebuild`'s empty-plan arm, a held build that failed, `invalidate()`)
  ends every hold at once.
  (d) Every layer. Each `AVPlayerLayer` `Playback` makes has its own hold:
  `holds[0]` is `playerLayer`'s, and `makePreviewLayer()` appends the
  preview window's.
  (e) Not done here, by name: an HLG composition's swap still blanks (an
  HDR gap, kept open as an issue); an edit made paused at or past the end is
  not held (seeked there the layer already shows black; a transport that
  PLAYED to the end may still show its last frame, and blanks as before);
  the forced rebuild after `Playback.invalidate()`
  (`EditorViewController.reversedMediaDidChange`: a reversed copy or a
  loudness cache landing) still blanks; `recompose()` (Preview Quality, Show
  SDR Version) is not an item swap; the gap itself is not shortened (no
  sharing of the renderer's caches across compositors, no second player).
  (f) Proof and what only a person sees. `insert_flash_probe.py` reads the
  player layers and the hold layer, never the screen: the hold up at every
  sample from the swap to the new item's first displayed buffer, its
  surface the one displayed before, no animation, its release within 100 ms
  of that buffer at rest and under a scrub, none for a property edit, an
  HLG composition or an edit at the end, its end when the item is dropped,
  the preview window's own hold; it claims nothing about a capture, and
  E1's detail prints the `cacheDisplay` reading with the hold up,
  unscored; eight hand mutants. Colour, orientation and whether the flush
  reaches the screen before the swap are the person's: `docs/manual-checks.md`
  PB-20.
