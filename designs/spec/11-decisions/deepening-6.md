# Spec §11 — decisions: Deepening, a clip ripple closing up to its neighbour onward (road map 7)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

The entries continue [`deepening.md`](deepening.md), so a citation never has to say which file. This
file holds #601, #654, #685, #743 (with #742), #724, #725, #723, #726, #727 and #825, and a new decision of this kind
is appended here. It is new because [`deepening-5.md`](deepening-5.md) had reached the spec's ~500-line split rule (2026-11-11).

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

- **#685 — a one-frame render at an open-GOP file's leading picture is
  read from the nearest earlier clean frame in its segment, by the reader,
  and every one-frame read is bounded at 120 s with no sample.** (Recorded
  before the code was verified; the issue's own expectation, from the HDR
  feature video's render rigs.) `Exporter.renderFrameReported` is the one
  function `render_frame`, File ▸ Save Frame…, a GIF's or an APNG's frames,
  the eyedropper, the qualifier pick and the look thumbnails share. An
  iPhone HLG clip remuxed by ffmpeg (and any libx265 file: open GOP is its
  default) lists each CRA as a full sync sample in `stss`, marks no leading
  sample in `sdtp`, and follows each CRA in decode order by three pictures
  that present before it. An exact read of one of those starts decoding at
  that CRA, the decoder drops the pictures that need the GOP before it, and
  no source frame arrives. In an SDR project the generator composes the
  black canvas (`sourceFrame(byTrackID:)` nil, the layer `.absent`). In an
  HLG project `DeepStillFrame.read` reads every frame through
  `AVAssetReader`, and the reader composes the same black frame — except
  where the time showing a GOP's last leading picture holds its CRA inside
  the frame after it, as an iPhone clip's 1/600 s presentation offset puts
  it: there `copyNextSampleBuffer()` never returns, and because
  `render_frame` is an off-main tool it holds the core's ONE serving thread
  (`core/src/agent.rs` `serve`) under `AgentLane`'s lock, so every later
  request, a new client's `initialize` included, waits behind it (measured
  on the unfixed tree, `leading_frames_proof.py` H1, H2). A read that
  starts on a frame that is neither a sync sample nor a leading picture is
  already right: AVFoundation finds the file's earlier sync itself,
  wherever the clip's in point is.
  (a) The leading rule. A sample is a leading picture when the first full
  sync sample found stepping back from it in decode order, itself first,
  within `FrameSeek.reorderWindow` (128) samples, presents later than it
  does; with no sync found it is not. Read off the file's sample table with
  `AVSampleCursor`, whose times are the media's: a composition time is
  mapped through its segment to the source track, then through the asset
  track's own edit (a rate-1 mapping only; any other skips the track) to
  the media.
  (b) The clean start (`FrameSeek.start`). For each video track whose
  segment at `t` shows a leading picture, the start is the nearest frame
  presenting before it that is not a leading picture, found stepping back
  in presentation order within `reorderWindow` samples, as a whole number
  of the composition's frames before `t`, rounded up, at least one; it must
  lie inside the segment and at or after 0. It is the nearest clean frame,
  not the sync, so a clip trimmed or split mid-GOP still reaches a leading
  picture in its first partial GOP. The read starts at the earliest start
  any track asks for; when another track shows a leading picture there,
  the start moves to that track's own, at most `FrameSeek.startRounds` (8)
  times. A track with no clean frame inside its segment, or rounds spent,
  answers nil, and the frame is read at `t` as before.
  (c) A leading frame is read by the reader. When the start is not nil,
  `DeepStillFrame.read` reads `[start, t + one frame)`, and its key's
  frames before `t` are finished undrawn (`RecipeSource.setDrawsFrom`,
  `Compositor.serve`: no render, no trial, no tap, no `composed`); the read
  takes the first sample presenting at `t` or later. So such a frame is 16
  bits a component whatever the generator would have answered — accepted:
  a PNG of an 8-bit open-GOP source is 16-bit at those frames only. Its key
  is marked deep exactly as a frame `DeepVideoFrame.reads` is. Every frame
  that shows no leading picture keeps its bytes: the same door (generator
  or reader), the same range, the same marks; `drawsFrom` is nil for every
  key but a pre-rolled one-frame key.
  (d) The bound. Every `DeepStillFrame.read` runs on a `Thread` of its own
  (`com.kgalligan.framejob.frame-read`) that owns the reader and hands each
  sample over under an `NSCondition`. The caller waits `FrameSeek.readLimit`,
  120 s, for each sample; past it the read is abandoned and answers
  `.timedOut`. The waiter never cancels the reader: an abandoned thread
  cancels its own reader if its read ever returns, and otherwise stays
  parked with its reader for the life of the process. G-17 stands as it is
  — a reader is cancelled only by the loop that reads it — and an export's
  own stuck read is not bounded here.
  (e) The sentences. `render_frame`, before anything is written: "The frame
  at <t> ticks was not read: no picture arrived in <N> seconds, so the read
  was stopped. Nothing was written." Save Frame's alert: "The frame at the
  playhead could not be read: no picture arrived in <N> seconds. Nothing
  was saved." Every other caller takes the nil image as before.
  (f) The dev default. `-RCDevFrameReadFault <s>` (Debug and Release only):
  `FrameSeek.start` answers nil and the limit is s seconds, so a proof sees
  the bound stop a read that never returns.
  (g) Not done here, by name: the preview parked or seeked onto a leading
  picture (`Playback.startSeek`, `AVPlayer.seek` at zero tolerance —
  phase 2); a leading picture with no earlier clean frame inside its
  segment (a clip whose in point is a leading picture, for the run of
  leading pictures at its head), in a one-frame render, in playback and in
  a movie export, which reads as before, under the bound; the other exact
  seeks (`MediaImporter+ThumbnailSource.swift`, `AnalysisFrames.swift`,
  `ReverseRenderer+Read.swift`, `ScrubGrains.swift`); a rewrapped copy with
  an honest sync table; bounding the generator's `copyCGImage`; more
  serving threads in the core.
  (h) Proof: `leading_frames_proof.py` over its own open-GOP fixture (x265
  open GOP, three leading pictures a GOP, every picture presenting 1/600 s
  after its frame time) in SDR and HLG projects, trimmed mid-GOP, a GIF
  across a keyframe, the bound under the dev default and the socket
  answering after it, and Save Frame through the demo driver; six mutants.

- **#743, #742 — a package's own footage is its own: a duplicate and a Save As
  carry a clone of it and point at the clone, and an open project follows its
  package when it moves.** (Owner, 2026-12-22: File ▸ Duplicate copies the
  footage into the new project, an APFS clone where possible, and its paths
  point at its own copy; a rename or move of an open project keeps its media
  found. Recorded before the code. Amends §5.6's Consolidate rules, the
  absolute-path half of CU-51 and CU-52's "resolving to nothing", §5.2's
  `media[].path` and CJ-51's source.)
  Measured first on Debug at 5798d839, every AppKit call logged: `duplicate()`
  writes the source through `fileWrapper(ofType:)` (operation
  `.autosaveElsewhere`) with `fileURL` still the source, so the unsaved copy
  in Autosave Information already held `media/`; its first save then ran with
  `fileURL` nil and dropped the folder. A save in place keeps each footage
  file's inode and Duplicate's copy shares its blocks, but a Save As wrote
  every byte again on the main thread, with new modification dates, as a
  duplicate's first save would have (`F_LOG2PHYS` on both files). `fileURL` is
  only ever set on main when a document moves, and an outside move sets it
  spelled `/tmp/…` where the document held `/private/tmp/…`.
  (a) The home. A document's home is `fileURL`, else its
  `autosavedContentsFileURL`. Its OWN files are the `media[].path` and
  `media[].cursor.path` under `<home>/media/`, `/private/tmp`, `/private/var`
  and `/private/etc` read as `/tmp`, `/var` and `/etc` and the home also taken
  with the links on its way resolved.
  (b) On disk an own file is `media/<name>`, relative to the package, with no
  bookmark; in memory it is absolute, as every reader needs. So a package
  copied by anyone (Duplicate, Save As, the Finder) opens on its own footage
  with no rule to tell two copies apart. `readPackage` makes it absolute
  before the repairs, in the document's `fileURL` when the file is there (a
  revert read from elsewhere) and else in the package read. No format version
  moves: the core stores the path as given, and an older build finds nothing
  at a relative path and re-anchors it by name, which it has done since
  Consolidate was built. Every other path stays absolute.
  (c) A write that is not a save in place (Duplicate, Save As, an untitled
  document's autosave) leaves `media/` out of the wrapper and then clones each
  file into the new package (`copyfile`, `COPYFILE_CLONE`: a full copy where
  the volume cannot clone or the package is on another one), dates kept, so
  the caches stay current. A clone that fails, a folder that cannot be listed
  or a file gone meanwhile removes the package that write made and is the
  save's error; a save in place that cannot read `media/` fails too, since one
  without it would delete it. A Save As onto the document's own package,
  however spelled, is a plain save (`save_project`'s rule, #138): AppKit
  writes some Save As straight at the destination, clearing it first, and the
  footage was lost there before this change as well. A Save As over ANOTHER
  package whose `media/` holds a file this project uses is refused, naming it:
  the save would delete the footage it is about to name. An untitled
  document's home counts, so an unsaved duplicate autosaves with its footage
  and its first save carries it.
  (d) When the home changes, by a rename, a move, a Save As or a first save,
  the names in the new `media/` at that moment are kept under the old folder:
  the files that came along. Only a path that names one of them is re-pointed,
  in the project and in a gesture's base, with no undo step and no change
  count, and undo and redo put the handle they restore through the same map.
  Not every path under a former folder: after a Save As the first package is
  still a project, and may gain another file of a name this one has. And when
  a file is at the old path, still or again, it must have the present file's
  size and date (to 2 s, a FAT volume's grain), because another project may be
  saved where this one was. Nor does the by-name repair of an opened package
  run here: an offline card's file must not become a same-named file of the
  package. Consolidate Media's edit goes through the map once it lands, for a
  package that moved while it copied. The reversed, ramp, isolated and voiced
  folders are published again and the preview is rebuilt, because a plan names
  no file and §7.6's rule would not see it. A first save of an untitled
  project with no own files does none of this, as before.
  (e) Sharing. A clipboard payload whose media is an open project's own file
  is re-pointed at that project's present home when the copied path is gone,
  and at this project's own copy when it came along from a former home. Paste
  Attributes asks only of the rows it takes (a look's LUT, a gate's sound),
  and Paste Graphic Properties, which takes none, of nothing. One naming an
  UNSAVED project's own file, pasted into another project, is refused, as are
  New Project from Range and Make Vertical's copy from an unsaved project with
  own files: "“<name>” holds its own footage and has never been saved, so
  another project cannot use that footage yet. Save it first." Its folder goes
  at the first save.
  (f) Accepted. On a volume that cannot clone, Duplicate and Save As block
  while they copy, as they did. A project that points into ANOTHER package's
  `media/` (a derived project, a paste) still loses it when that package
  moves. A reversed, ramp, isolated or voiced render is named by its source's
  path, so a moved package renders those of its own files again, as opening a
  moved package already did. A payload copied from an unsaved duplicate that
  is then saved and closed names a folder that is gone. A package an older
  build duplicated without its footage cannot be repaired. A queued export
  keeps the files it was queued with (#726).
  (g) Proof: `own_media_proof.py` on the built app, the document commands
  driven by the dev tool `package_command` (`duplicate()` and `move(to:)`,
  what File ▸ Duplicate, Rename… and Move To… call), an outside move by
  `NSFileCoordinator`, seventeen mutants: one a branch, seven of them for
  faults two reviews of the change found. Not proved: a package moved in the
  middle of Consolidate's copying, which a clone finishes too fast to time;
  read from the code.
- **#724, #725 — an Obscure region hides what is drawn inside it and what was
  taken from inside it, its outline included.** (Owner, 2026-12-22, the
  approved batch "Obscure showing what it should hide". Recorded before the
  shader. Takes D7 of #119 into force for the spotlight's lens; amends §5.2's
  `video.obscure`.)
  (a) The lens. A fragment is hidden by a region when its own position on the
  layer OR the position the spotlight's Zoom reads its picture from is inside
  it: each slot's mask is the greater of its masks at the two points. With no
  Zoom the two are one point and every frame is the frame it was. The global
  Pixelate filter's snap is not a second point: it shows one sample a block.
  (b) The outline. Inside a region the pixelated or blurred sample replaces
  the layer's coverage together with its colour, mixed premultiplied by the
  region's cover, so a letter, a shape, a graphic or a transparent picture has
  no edge of its own left there. On an opaque layer the coverage is 1 on both
  sides of the mix and the picture is the one it was.
  (c) The shadow too, against the issue's suggestion: the shadow is the
  layer's coverage moved and blurred, so a hard shadow of the old coverage
  spells the hidden word beside it. The reflection, a matte cut by the layer
  and the 3D card read the same coverage and need nothing.
  (d) Accepted. A cut-out's own mask (CO-27) and a corner radius still shape
  the layer inside a region: they outline the layer, not what it shows. A Blur
  filter on the layer still spreads up to its own radius of hidden picture
  past a region's edge. Blur softens and Pixelate hides, as before: large text
  reads through a full Blur, whose 13 taps keep a faint sharp copy. The owner
  kept it (2026-12-22), so no project's picture changes; the page says what to
  do instead.
  (e) Two regions of one kind: the one with the greatest strength × mask at a
  pixel gives both the strength and the cover, so adding a region never
  uncovers what another hides (§5.2's own rule). The strength came from the
  strongest and the cover from a share of it, so the faint feather of a strong
  region thinned out a weaker one that hid fully, and with (a) two regions
  that do not touch could do it through the lens. Blurs still add in
  quadrature, each other one by its own mask; where every mask is 0 or 1
  nothing changed.
  (f) Proof: `obscure_hides_proof.py`, five mutants, with twelve opaque frames
  byte-equal to the build before.
  **Amended by WF-6** (the owner, 2026-12-31, #917; `written-filters.md`):
  hide first, then filter. (a)'s last sentence goes, since Pixelate's one
  sample a block can be a hidden one, and so does (d)'s on a Blur filter
  spreading hidden picture past the edge. The rest of (d) stands. Not yet
  built: until it is, both sentences describe what is drawn.
- **#723 — Add, Place on Canvas and Remove edit each list where it stands.**
  (Owner, 2026-12-22, the same batch; (b) is the implementer's, put to the
  owner before the commit. Supersedes the two residuals that
  `InspectorBinding.structural` and `filtersSection` named, and narrows §4.3b's "always writes the base props".)
  (a) `video.filters` and `video.obscure`: the clip's new list is built from
  the clip's OWN list, never from the values the inspector shows, which with
  an action selected are that action's end values.
  (b) The clip's actions get the same edit in the same undo step, each end's
  list where it stands. An addition goes to EVERY end that names the list, so
  the new region is there after that action ends, where it used to vanish;
  none is offered while the clip or one of those ends is full. A removal goes
  to each end that has the clip's count, at the entry that is the row's: the
  same index, or, where an action has reordered the filters, the same kind's
  same occurrence. Reset empties every one, where it used to leave the ends
  and let the regions come back. That holds with no action selected and for a
  first-frame cut (CI-17), whose other entries keep their own values.
  (c) When the list shown and the clip's own differ in count (an older
  project, or an agent's `set_action_end`), a row names nothing on the clip:
  Remove is off, its tooltip saying to press Esc and edit the clip. With no
  action selected it works, and an end of another count is left alone.
  (d) Several clips selected still all take the first clip's list, and a clip
  whose own list that replaces has it at its actions' ends too.
  (e) Proof: `docs_bugs_a3_proof.py` K1–K13, seven mutants.
- **#726 — a queued export keeps the files it was queued with.** (Owner,
  2026-12-22, the approved export batch; the clauses are the implementer's.
  Recorded before the code. Amends #743 (f)'s last sentence, #326 and G-19
  (d).)
  (a) Held. While a job waits or runs, nothing the app does deletes a file it
  reads. Two deletions could: a closed document's temporary cache, and the
  reversed copies a fresh render makes obsolete (`ReverseCache.prune`). Both
  now ask `ExportHeldFiles`, which deletes at once what no job reads and the
  rest when the last job reading it ends, however it ends. A reversed copy the
  project uses again meanwhile (a relink back) is not deleted.
  (b) An unsaved duplicate's own footage is in its autosaved package, which
  AppKit deletes at a discard and at the first save. A job from one reads
  clones of those files, in a folder of its own under the temporary folder,
  removed when the job ends.
  (c) A saved package that moves while its project is open takes its jobs with
  it: each waiting job's movies, pictures, cursor files, reversed copies and
  cache folder are re-pointed where the document re-points its own. A RUNNING
  job starts again from the new place when it reads from the package: its
  movies stay open across a move, but pictures, LUTs and masks are opened as
  they are drawn, and the file came out with a slate in it and read
  "Exported" (measured). So does one with a speed ramp, an isolated voice, a
  voice effect or stems: its rendered sound stays wanted until it ends, and
  the render queue made it, and the old package's folder, again (measured).
  A running job that has begun writing and needs nothing in the package goes
  on. A Save As leaves the first package whole, and so the jobs alone.
  (d) The net. An export, the queue's or a sheet's, fails instead of writing
  a gap when a file it plays in its range is gone: read before its waits,
  again as the composition is built, and at the end for what is opened as it
  goes: pictures, LUTs and masks, and every movie of a GIF, an APNG or stems,
  whose composition is built again. Stems are asked about before the first
  one replaces a file. A reversed clip's picture needs its own
  movie too, for the rotation its copy does not carry. A file only a silenced
  track plays is not asked for. "“AV.mov” is no longer where it was when this export was asked
  for, so nothing was written. Export it again from the project." A file
  already missing when the export was asked for draws its slate, as before.
  (e) The reversed copies are read with the project and its files, in one
  step, for an agent's `export` too: its graphics gate runs between that and
  the queue, and an edit landing there made the clip play forwards. The
  gate's, leveler's and de-esser's measured levels are kept with the job as
  well: the loudness cache is per media id, so a relink changed them. They are
  kept only when each was measured from the file the job reads, since just
  after a relink the old one's are still there; otherwise the job measures
  when it runs, as before.
  (f) Accepted. A package moved after its project was closed fails its jobs by
  (d). An Export… sheet's export does not follow a move; (d) stops it, and rendered
  sound it wants is made again at the old path. A clip
  with Remove Background whose media is relinked while the job waits has its
  masks made again, and an edit during that write can take them away. A
  project closed between an agent's `export` being asked and reaching the
  queue can fail the job by (d). An export from an unsaved duplicate leaves
  its 48 kHz copies (SY-23) in the temporary folder for macOS to clear. An
  export that starts AT ONCE after a relink can still read the old file's
  level, as it could.
  (g) Proof: `queued_export_proof.py`.
- **#727 — an agent's `export` with `in_out` is refused while a nest is
  open.** (Owner, 2026-12-22, the same batch.) The rule beside
  `ProjectDocument.inOutRange` already said it; the handler never asked. The
  sentence is the sheet's tooltip in the tools' terms, given whether or not
  the nest has a range. Proof: `queued_export_proof.py` N1.
- **#825 — a blurred backdrop hides what the clip in front hides.** (Owner,
  2026-12-22, the same batch. Amends §6b's `add_blurred_background` row and,
  through the same builder, VR-25's backdrop. Amended by #827 in
  [`deepening-7.md`](deepening-7.md): the crop no longer places a region, so
  nothing moves and (a)'s growing is what is left.) The copy drops the crop, and a
  region is measured from the cropped picture's centre, so each one moves by
  the centre's shift: x by (l − r) ÷ 2, y by (t − b) ÷ 2. The Spotlight
  moves the same way, for its place and not for hiding.
  (a) The copy has no actions, so a region that an action moves, sizes,
  fades in or re-crops becomes one rectangle over everywhere it goes, at its
  greatest amount, Pixelate when it or any other region of the clip ever is:
  the shader draws one kind at a pixel, and a full Blur grown over a light
  Pixelate would win there and show it. Growing was chosen over
  carrying the action: a backdrop does not animate, and it hides at every
  frame whatever the curves do. The cost is a larger hidden patch behind the
  clip.
  (b) A region nothing animates keeps its shape, size and feather.
  (c) Proof: `core/tests/background_regions.rs` and
  `obscure_hides_proof.py` K1, K2.
