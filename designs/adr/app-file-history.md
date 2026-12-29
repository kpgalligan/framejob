# App file history — why the Swift files are the shape they are

- **Status:** Closed, reference only (2026-09-26). The notes stopped at the playhead-echo fix
  (`ce22294`). `app/CLAUDE.md` is the live rulebook. This record holds only the reasons and traps
  that file does not state.
- **Original:** `archive/app-notes.md` (2,934 lines) is the full record. "orig §x" below
  points to one of its headed sections or file-map rows, quoted by name.
- **Spec decisions:** relies on D4-6 (the reversed mirror has one home, in the app), R2-1 (one
  composition audio track per source format), K-1 / K-2 (Space, and the text editor's Return/Esc),
  SH-2 / SH-4 (`drawBar` forked from Rasterize; `StickerButton` squared in place, its owner-filtered
  tracking areas kept), CI-1, CI-5..CI-10 (Clip tab: selected action, sub-tabs, marks, Reset/Clear,
  refusal strip), W-8 / W-10 (on-device `SpeechTranscriber`; one `word_style` writer), R6-3, R6-7,
  R6-9..R6-13 (cloud captions). None of these was introduced here. The notes file only recorded what
  they did to each file.

## Context

On 2026-09-17 `app/CLAUDE.md` was cut back to a map plus rules, and its old text moved into this
notes file word for word (orig lines 24–2023). The notes then grew dated entries, one per change
that altered a file's role or paid a size toll (orig lines 2025–2934). Most of it is a log of
moves: line counts, which member became internal, scores, mutants. Two large families are now dead
text:

- Road map 7's D1 deleted every hand reader and hand check on the agent side: `patchArg`,
  `checkVideoEnums`, `checkTextEnums`, `shapePatchArg`, `gradientArg`, `motionPatchArg` /
  `AgentServer+Motion.swift`, `withOpaqueColors`, the `T??` round-trip gaps.
- Road map 8's W2 deleted the `SFSpeechRecognizer` half of `Transcriber`: the grant, the
  one-minute ceiling, the `OperationQueue`.

What is kept below is what still explains code that exists today.

## Already stated in `app/CLAUDE.md` (not repeated here)

These rules started life in the notes and the rulebook now carries them: frozen files and their
pitfalls; a section factory is not a section until `makeSections()` calls it; `editedList`; the
collapsed-state polarity; the 249 bottom pin; a rebuild keeps no first responder; the find band
never rebuilds; `structural(video:for:)`; `armCanvasMode`; the paused refresh's one-tick round
trip; Preview Quality's exact aspect; the preview window as an `NSPanel` and undo delegate; the
export's two passes and the alpha guard; the `metering` flag; the Compositor's five pipelines,
padding tail and `canvasPerDest`; captions as text clips and the cue rules; the popups rule; undo
grouping and the "do not flush" trap; the `async` and `Synchronization` confinement; the
`DispatchQueue` seams; tracking areas; `offMainTools`; `target(_:)`; `rawPatchArg` and the
lenient-decoding rule.

## Decisions

### Core edge

- **`ReelOp` lives with its factories in `ReelOps.swift`. Only `ReelOp.coreNames()` stays in
  `ReelCore.swift`.** A change like adding `scope` edits the struct and its factories together.
  `coreNames()` calls `rc_*`, and only `ReelCore.swift` may do that. `OpArgs` stayed `private`
  because it moved along with every user it has (orig file map, `ReelCore` · `ReelOps`).
- **Any addition to `ReelCore.swift` pays for itself first with a pure move of a type that names
  no `rc_*` symbol.** The precedents are `RecipeSource.swift`, `TextPatch.swift` and
  `MediaDescriptor.swift`. The file is far over the cap (orig "ReelCore.swift toll", "graphics
  wrappers"). **Superseded by spec §11 CJ-8 (l)** (2026-11-01): `ReelCore.swift` and its
  `ReelCore+<Area>.swift` files may call `rc_*`, and a new wrapper goes in the file of its area
  instead of paying for room here.

### Motion (E2)

- **The core, not the app, turns a motion preset into placement.** The inspector and the canvas
  therefore see the clip without its motion, so a canvas drag begun mid-motion starts from the
  base box (orig `MotionProps` row).
- **A Zoom to Region armed over a clip with a During motion shows a second hint pill.** The zoom
  is solved without the motion. `regionNote` is re-read in `syncRegionMode` because a stored value
  went stale while the mode stayed armed (orig "Three Motion files", N·3).
- **The Motion menu's None is exactly `motionNoneTag` (−1).** A tag that no builder writes answers
  nothing. The old check `tag < 0` let a tag of −7 clear a clip's arrival (N·1).
- **The timeline's During glyph reads `dotLeft`, the position the label-dot branch decided.** It
  no longer infers it from `nameEnd`. This moves no pixel, and only its mutant fails (N·2).
- **Motion's Preview sets the in/out range to the clip and turns Loop on, and both stay set
  afterwards** (orig `VideoPane+Motion` row).

### Document and nest scope

- **`selectedMedia` lives on `ProjectDocument` rather than `MediaPane`,** because the pane is
  rebuilt whole whenever the media list changes.
- **Double-clicking a nest clip opens the nest, so it no longer renames the clip.** The open
  branch sits above the rename branch in `beginGesture`. ⇧⌘R, Clip ▸ Rename… and the header field
  still rename it (orig `+NestScope` row).
- **`validateNestScopeAction` runs FIRST in the validator chain.** It is the only validator arm
  that overrides another file's answer. `addMarkerCommand` guards itself for the bare-M key, which
  no validator covers.
- **`revealPlayhead` is internal.** `setPlayhead` returns early when the time is unchanged, and a
  scope change can leave the number equal, so the scroll has to be asked for by name.
- **Panes read two projects.** `InspectorBinding.project/snapshot/canvas` are the scoped ones.
  `document*` are the document's, read by `DocumentPane` and by exactly one question in
  `MediaPaneCommands`: which clips use this file, for Remove's alert, because `remove_media` is
  document-level.

### Timeline

- **The room outside the lanes answers a hit case of its own, `.outside`.** It shares one
  `beginMarquee` with `.lane`, so the two start points cannot drift apart. A bare press clears the
  selection at the press; ⇧ keeps it. `.outside` carries no row, so a double-click there closes no
  gap (orig `TimelineView` marquee row).
- **Reversed clips go through one mirror, and it is one tick HIGH on purpose.**
  `TimelineView.sourceTime` has a reversed arm and takes `in media:`, so the filmstrip and the
  waveform cannot diverge. The mirror is `ReverseMirror.swift` (D4-6). It is one tick high because
  `silence2_proof.py` claim 9 walks the current numbers tick for tick. The defect went unseen from
  M3 until 2026-09-20 because `CompositionBuilder` swaps in the reversed asset, which makes it
  right for a different reason.
- **`TimelineCaches.invalidate` clears only thumbnail MISSES, unless the post says `replaced`.**
  Only then does it also drop that media's decoded hits. A pass that replaces a strip without
  saying so leaves the old film on screen until the 800-entry drop.

### Rendering

- **`wordOverlap` (0.5) and `lineRiseFraction` (0.35) are named constants, not schema.** Their
  values are the animations' identity.
- **A shape gradient is drawn by clipping to the path and running `CGGradient` inside one
  `saveGState`, with no transparency layer.** This was measured byte-identical to `fillPath()`,
  antialiased edge included.
- **The renderer sorts gradient stops.** The core deliberately does not police their order,
  because a refusal would break a drag of one stop past another.
- **Gradient geometry:** A linear ramp projects the stroke-inset box onto its direction. The angle
  is in degrees counter-clockwise from the right, which is `(cos θ, sin θ)` in this y-up context.
  A radial ramp fills the inscribed ellipse, guarded against the negative-width rect that a stroke
  wider than the box makes. `line` and `arrow` ignore gradients. The texture key needed no change:
  `Source::Shape` hashes the whole shape (orig `LayerRenderers` row).
- **Compositor uniforms: zero means one.** The shader reads a non-positive `canvasPerDest` as 1,
  so an all-zero uniform block still renders what it rendered before the field existed.
  `ShadowUniforms` has 12 floats rather than 10, because 40 bytes is not a multiple of 16. The
  four obscure regions are laid out REGION-MAJOR, in the model's field order, so the shader and
  the Swift struct can be checked against each other by eye.
- **The programmable-blend check reads the ALPHA channel over a destination whose alpha is below
  1** (`phase6_proof.py` 6b). A check made with a translucent LAYER over an opaque backdrop scored
  160/160 against the broken build.
- **`maskState` in the shadow's silhouette pass is defensive, not load-bearing.** It was measured:
  the premultiplied formula carries the source through an empty destination. Keep it, but do not
  claim it holds a bug back.
- **A shadow is drawn source-over. A reflection inherits the layer's blend mode.**
- **Where obscure regions overlap, each region's share of the cover is weighted by its own
  strength.** A region at amount 0 cannot pull a neighbour to full strength.
- **The amount-to-length mappings are written in `CompositorEffects.swift`'s header** (blur
  `amount × 24`, pixelate `1 + amount × 63`). Proofs read them from there.
- **Preview Quality leaves `preferredMaximumResolution` at the canvas size.** It is a decode
  ceiling, and lowering it would change the frame by more than the resample does. Shadows cost the
  same at every quality, because the mask is canvas-sized. Odd render dimensions are fine; never
  round them to even.
- **Audio families: family 0 keeps the plan track's id.** Later families take ids from
  `firstExtraTrackID`. A segment with no readable source joins family 0 (R2-1, #34).
- **Each composition audio track holds its first segment's gain from time 0 (#87, issue batch
  B59).** `volumeLegs` in `CompositionBuilder+AudioTracks.swift` holds the envelope's value at the
  track's own first segment from 0, because AVFoundation starts a mix input at 1.0 and slews every
  volume change at full scale per 1200 frames; a hard cut on one composition track keeps the slew
  (spec §11 #87). **The file paid first** by a pure move gated alone: `audioParameters` with its
  doc comment to `CompositionBuilder+AudioTracks.swift` (`CompositionBuilder.swift` 585 → 535
  lines; `+AudioTracks` 178 → 228, 284 with the hold).

### Playback

- **A refresh asked for during a seek is remembered in `refreshWanted` and run when that seek
  lands.** The old guard dropped it, and that could lose the last tick of a live drag.
- **Do not "fix" the end-parked refresh into a return to the end tick.** The end tick composes
  black.
- **`seekSerial` marks a completion from an older seek as stale.** Without it, a seek cancelled by
  the rebuild's item swap would end the newer one.
- **`stepFrames` depends on the asked seek's echo.** The timeline follows the arrow keys only
  through that echo (orig "The playhead echo").
- **A scope change seeks through `seekAfterRebuild(to:)`, never `setPlayhead` (#130, issue batch
  B21).** Entering or leaving a nest rebuilds the item for the other container, and
  `finishScopeChange` used to call `setPlayhead`, whose ASKED seek went to the item still on the
  player: the OUTGOING one, measured in the old container. A time past that item's end clamped
  there and was heard, and the rebuild then restored to the clamped time — `phase9_proof.py`'s
  "mapped back out" failed on every run and three rows now and then (216, 215 and 216 of 218 at
  HEAD `c84f5f9`; 217, 215 and 216 at `ce22294^`, so ce22294 did not cause it). The time is the NEW
  container's: with a rebuild in flight (`rebuilding`) it is HELD (`holding`, `isSeeking` true so
  `currentTime` answers it) and the rebuild's existing restore lands there, heard once; with none,
  it is a restore on the current item. Two neighbours of the same race went with it. An asked
  seek that arrives while a restore is seeking (a paused refresh's round trip, a rebuild's
  re-land) no longer clears `restoring`: it queues and is heard once where it lands, where it
  used to report the restore's intermediate ticks. And `update`'s same-plan and empty-plan arms
  bump `generation`, so enter-then-leave in one turn no longer installs the NEST's item under the
  timeline. `rebuildHop` (nil in the app) is `scope_playhead_probe.py`'s seam: it holds a
  rebuild's finishing block so a row can force the interleaving.
- **`Playback.swift` paid for it first**, by pure moves gated alone: `previewComposition` to
  `Playback+PreviewQuality.swift`, `stepFrames` to `Playback+Step.swift`, `meterInterval` to
  `Playback+Meter.swift` (598 → 546 lines; 551 with the seam; 595 with the fix, no fallback).
  `setPreviewQuality`, `init` and `makePreviewLayer` stay: they read the private `player`, and
  `phase8_chrome.py` counts `AVPlayer()` and `AVPlayerLayer(player:` in this file.
- **A held scope change whose rebuild will not land drops the item (#185, issue batch B30).**
  A held rebuild that FAILED cleared the hold and left the OUTGOING item on the player under the
  new container's time, measured in the old one; and the empty-plan arm dropped the item but left
  `restoring` set with the held time never heard. Both now drop the item and call
  `endHoldWithoutItem()` (`Playback+Scope.swift`), which clears the hold and the seek flags and
  reports the kept time once through `startSeek`'s no-item branch. The failure arm also clears
  `built` and `builtPlanJSON`, so the next update rebuilds. Outside a hold both arms are as they
  were: a failed rebuild keeps the previous item playing. The seam's block now takes an error,
  which `finishRebuild` receives as the build's failure, so `scope_playhead_probe.py`'s S13 forces
  a failed build, S14 the edit after it and S15 a container emptied under the hold; the rows that
  expect a report now require one (`all_at`'s `at_least`). **The file paid first** by a pure move
  gated alone: `seekAfterRebuild(to:)` to `Playback+Scope.swift`, with `isSeeking`,
  `pendingSeek`, `restoring`, `rebuilding`, `holding`, `seekSerial`, `lastKnownTime` and
  `startSeek(to:)` widened from `private` for that file alone (595 → 581 lines; 590 with the seam
  and the fix).
- **While paused, a late observer callback is dropped (#204, #209 item 1, issue batch B53).**
  AVFoundation can deliver a periodic-observer callback for a seek since superseded or an item
  since swapped out, and `timeAdvanced` reported it, so `document.playhead` took a tick the player
  was neither at nor seeking to: D2's drop heard 1.5 s then 2.5 s and selected action 4 (6 of 8
  runs of `clip_inspector5_probe` at `bc31998`), and S1's move once heard 0 (1 of 8). While
  `player.rate == 0` a tick is now heard only when it equals `currentTime` and differs from
  `reported`; while playing nothing changed. Because the observer may now say nothing, every seek's
  landing in `seekFinished` reports its rest once when it differs from `reported` — an asked seek
  as well as a restore. `playhead_echo_probe.py`'s `twice·1` (two asked seeks in one turn) failed
  3 of 3 before with `[1200000, 300000]` and passes after; `pause·1` (a user's pause mid-play
  lands the document on the player's rest) passes, and fails with the guard hand-tightened to
  `if player.rate == 0 { return }`. S1 (1 of 8 before, 0 of 8 after) is not shown fixed; see the
  README's B53 record. **The file paid first** by a pure move
  gated alone: `onMain(_:)` to `Playback+Step.swift`, `private` dropped (590 → 579 lines; 587
  with the fix).

### Export and still frames

- **`renderFrame` is `Exporter+Frame.swift`'s** (road map "creator-jobs" CU3a2's toll, a pure
  move: `Exporter.swift` 598 → 477 lines before CU3a2 added to it). It holds the app's only
  `copyCGImage` call, and the warning baseline (`gate.py`'s `TYPECHECK_BASELINE`, root
  `CLAUDE.md`) names that warning by file, so its row moved with it.
- **The alpha guard tests the fit itself, not a ratio.** Measured: padding inverts alpha (the
  picture comes out at alpha 0 and the bars at 255), while a pure scale is clean both up and down.
  The guard asks `encodedSize`, because the round-down to even let a 1001 × 667 transparent
  document through the default row.
- **The export card's controls:** Burn-in shows PROJECT time. A range export starting at
  00:00:10:00 reads that timecode from its first frame. `resolveCard()` copies Export…'s enabled
  state onto Add to Queue, rather than reading `resolved` twice. The Preset gear is a pull-down
  because the control column is 258 pt.
- **Export queue:** A cancelled job's file is removed and a failed job's file is kept, matching
  the progress sheet. `isLaunching` turns an early synchronous refusal into a loop instead of
  recursion. The window is not a copy of `WelcomeWindowController`: that one closes on becoming
  main and cannot be resized. `isExcludedFromWindowsMenu`, or the Window menu lists the queue
  twice. It persists nothing.
- **`FrameWriter`'s nil PNG properties dictionary is a guard.** On macOS 26.5.1, `[:]` writes
  byte-identical PNGs, so only `phase7_chrome.py`'s structural read can see the difference. A nil
  from `CGImageDestinationCreateWithURL` is two failures, reported apart: a format this Mac does
  not offer, and a file that could not be created. Renames go through `FrameWriter.renamed`,
  `CaptionExporter.renamed` and `ProjectDocument.displayStem` (whose set is `{framejob}`), never a
  bare `deletingPathExtension`. "Board v1.2" became "Board v1.jpg". Save Frame validates on
  `duration > 0`, so a text-only timeline can be saved. It reads the project in the panel's
  completion, because a panel is not a sheet and the document stays editable while it is open.
- **`ExporterWriter.swift` paid first, then the gain went float (issue batch B60, #86 part 1).**
  Its `// MARK: - Settings → AVFoundation` section moved verbatim to
  `ExporterWriter+Settings.swift` (1098 → 807 lines), the seven members `ExporterWriter.swift`
  calls losing `private`, gated alone by a `diff` against HEAD, `make typecheck`, `make app` and
  `video_configuration_proof.py`'s `keep-frame-duration` mutant, which now patches the new file.
  Then a normalised export reads the mix through `ExportAudioGain.floatMixSettings`, the
  measurement's own dictionary, and `ExportAudioGain` (`ExporterAudioGain.swift`) gains, clips
  and rounds each buffer once into a NEW 16-bit buffer. The reader's audio output is added in
  `start` (`addAudioOutput`), because its format depends on the gain. `LoudnessInt16Gain` went,
  and `mixClipped` is now true only for a hot mix written with no gain (spec §11 #86). An
  un-normalised export reads the old Int16 decode: `export_gain_proof.py`'s G1 measured its
  decode byte-identical per preset against the step-1 build.

### Media import and caches

- **`CacheLedger` (`MediaCacheLedger.swift`) is an `NSCondition`, not an actor.** Passes for one
  file run in call order; a pass for another file cancels the earlier ones, which write nothing
  more and are waited for at most 30 s; no marker, waveform or voice file is written while a save
  of the package is in flight (`ProjectDocument+CacheSaves.swift`, at most 120 s a save); a failed
  waveform pass is retried in the session after 2 s and 10 s (#115, #169).
- **One stamp per pass, shared by both halves,** so the two markers cannot disagree about one
  file.
- **`stripHolds`:** a marker is written only when at least one frame landed and every frame
  written is still present, the listing and the marker inside one publication no announced save
  overlaps; a frame lost to a save's swap leaves the strip unmarked until the next open.
- **`replaced` rides only the FIRST post of a replacing pass.** Since 2026-09-19, speech's
  pre-decode withdrawal carries it too.
- **The held tail uses the track's LAST SAMPLE time** (an `AVSampleCursor`), never the record's
  rate. A sparse recording's `nominalFrameRate` is meaningless: three frames in 50 s reads as 0.06
  fps. The held frame is requested at its exact time, because an ffmpeg sparse file fails (−11821)
  just past it.
- **`AppSupport` accessors create only the Application Support root.** The caller creates the leaf
  folder when it has something to put there.
- **`SileroVAD`:** The remainder is held across `feed` calls, so a chunk that straddles two
  buffers is not lost. It is not `async`. `bundledURL` looks in `Bundle.main`'s `Models` first,
  then beside `bundleURL`, which is the harness's layout.
- **`writeSpeech` reads 16 kHz mono FLOAT.** It must not reuse the old extractor's Int16 settings.
- **`SpeechStamp` wraps `CacheStamp` with the model name and chunk size,** so a model change
  rebuilds speech caches and no filmstrips.
- **The speech `.bin` is not bit-identical to `probabilities(of:)`.** `alwaysCopiesSampleData =
  false` changes the converter's block sizes. The difference is at most 0.0022 and every decision
  at 0.5 is the same. The row that proves the carried remainder is 1000-sample `feed` plus
  `flush`.
- **`MediaPeaks` never uses `TimelineView.sourceTime`.** That function multiplies by speed and
  rounds the rate a second time. `MediaPeaks` uses the plan segment's resolved rate.

### Silence

- **The level fallback is keyed per scoped VOICE, not per media.** A file that is voice and then
  tone, split in two, used to have its voice clip judged by level too. `judgedByLevel` still names
  MEDIA (the media sets are kept, and `judged_by_level` with them); since #107 `Outcome.answers`
  holds one `VoiceAnswer` per scoped voice, and the sheet's notes and `detect_silence` name the
  CLIP from it.

### Inspector and Clip tab

- **Section ids are shared across contexts:** `video.speed` is Speed for a video clip and the
  first group an audio-only clip gets. An "open the first section" rule therefore walks until it
  finds one the user has not stored.
- **`InspectorNameField` and the timecode field set `stringValue` directly when a commit ends,**
  because the refresh is skipped while the field editor is attached.
- **The slider knob is `DS.textStrong` at full alpha.** A translucent `labelColor` knob split into
  two colours over the two-colour rail.
- **The mark gutter sets its row's keyed border through `layer`,** so the files copied from
  Rasterize stay unforked.
- **`InspectorTextArea` hugs at priority 1.**
- **`retiredPinned` holds the outgoing pinned block for one generation,** because a sub-tab click
  lands inside that block's `mouseDown`.

### Media tab

- **Measured:** an `isHidden` arranged subview leaves `NSStackView`'s layout entirely, and
  `insertArrangedSubview(_:at:)` MOVES a view while keeping the first responder and the caret.
  `arrange()` rests on both facts.
- **The find band is not persisted.** A defaults key would have to be pinned in the harness.
- **Two usage questions:** `clipsUsing` answers over every clip: the timeline's plus every nest's,
  including a nest nothing points at, matching the core's `every_clip()`. Filtering the timeline
  alone made removing nest-only media a bare beep. `timelineClipsUsing` is what a selection can
  hold, so Reveal in Timeline validates FALSE for media used only inside nests.
- **Reveal:** It accepts being switched to the Clip tab. Its vertical scroll grows the rect upward
  by the ruler's height.
- **The row file was cut below the drag.** A drag source and its vocabulary (the pasteboard type,
  the drop targets) are one unit.

### Windows and keys

- **An `NSWindow` subclass declares an unavailable coder init.** That alone stops Swift inheriting
  `init(contentRect:styleMask:backing:defer:)`, so that init is declared beside it and only
  forwards (`EditorWindow`, K-1). `handleEditorCharacter`'s `case " "` stays for the preview
  panel's forward.
- **The preview window persists its frame under ONE fixed autosave name,** never one per document.
- **The archived AVFoundation guide says a second `AVPlayerLayer` blanks the first. Measured false
  on macOS 26.5.1.** `isReadyForDisplay` and `videoRect` are useless as instruments for it.
- **`NSPopUpButton` has no `item(withTag:)`.** Use `menu?.item(withTag:)`.
- **`ProjectDocumentController.swift` is its own file, and `main.swift` is the only product file
  that makes one** (issue batch B81, spec §11 #234). The first `NSDocumentController`
  instantiated is `.shared`, so the instance is made at the top of `main.swift`, before
  `NSApplicationMain`. The CLASS cannot live in `main.swift`: every proof probe compiles
  `app/Sources` without `main.swift` and installs a controller of its own first, so
  `AgentServer+Project.swift` would not build there. It does not live in
  `AgentServer+Project.swift` either: it is a launch object the app needs whether or not an agent
  ever calls, and that file holds handlers. `isOpening` is static and answers false when
  `.shared` is not this class, so a probe with its own controller behaves as it did. The class is
  not `final` because `agent_open_probe.swift` subclasses it to hold a read and count what was
  asked.

### Recording

- **API traps:** `NSObject` already has `finalize()`, so the recorder's is `settle()`. Reading
  `outputURL` off a fresh `SCRecordingOutputConfiguration` TRAPS; `make` assigns it first. Use the
  completion forms of `SCShareableContent`. The error type is `SCStreamError.Code`.
- **The microphone session starts first, in the same run-loop turn.** `startRunning()` blocks main
  for 100–180 ms, which was accepted. `prepareMicrophone` is paid during the countdown; without it
  the first voice arrived 421 ms late.
- **The recorder has no settable hook; `onFinish` is passed to `start`.** A panel press refused as
  `.busy` once erased the tool's hook.
- **The panel asks for both grants on every press.** A `canAsk` gate left a `notDetermined`
  microphone unrecoverable.
- **The panel side:** `land()` reads the outcome off the project HANDLE, because
  `performGroupedEdit` answers nothing. The countdown and the tick run in `.common` run-loop
  modes. The welcome window's New Recording… has its own selector, because `newRecording`'s first
  arm stops a recording.
- **`tooShortNote` follows the core's round-down snap through `SilenceDetector.snapDownToFrame`**
  (#22).
- **In `untitled(around:)`, the import count runs BEFORE the microphone edit.** Counted the other
  way round, one ⌘Z read clean and ⌘W closed the document without a prompt.
- **`RecordingToolChrome` is `AgentServer+RecordingChrome.swift`** (issue batch B27): the named
  cut out of `AgentServer+Recording.swift`, which sat at the 400-line cap, as a pure move with
  `private` dropped, before the chrome took its observer of the recorder's
  `pauseDidChangeNotification` (#181).
- **`Session` lives in `ScreenRecorder+Pause.swift`** (#99 phase 1, issue batch B64): moved whole,
  as a pure move gated alone (typecheck at its baseline), because `ScreenRecorder.swift` stood at
  399 lines against the 400-line cap and the voice-over needed a stored `voiceSession` and its
  forwards there. The voice-over itself is two new files, `+VoiceOver` and
  `+VoiceOverFinishing`; the base file ended at 371 lines.
- **Camera recording paid three tolls, each a phase of pure moves gated alone** (the road map's
  record is `designs/adr/camera-recording.md`):
  - CR1-0 (`9d0c60e`): `record_screen`'s row (its `// MARK: Recording`) and its four hoisted
    clauses moved from `AgentCatalog+Files.swift` to `AgentCatalog+Recording.swift` as
    `recordingTools()`, spliced back in LAST so the catalog's order is unchanged (the Release
    bundle's catalog equal before and after, parsed and in order); `RecorderPanelController`'s
    `// MARK: - Showing` (`show()`, the sync timer, `setNote`, `fitWindowToContent`) moved to
    `RecorderPanelController+Showing.swift`. `AgentCatalog+Files.swift` 409 → 166 (`+Recording`
    273); `RecorderPanelController.swift` 399 → 326 (`+Showing` 85).
  - CR2-0 (`11879f0`): CAM-3's warm-up rule (`warmUpRun`, `warmUpTolerance`, `warmUpBound`,
    `WarmUp` and `isSteady`) moved from `CameraCapture.swift` to `CameraCapture+WarmUp.swift`;
    `Warming` and the two private functions that touch its stored state stayed.
    `CameraSession` and `CameraSegment` moved from `ScreenRecorder+Camera.swift` to
    `ScreenRecorder+CameraSession.swift`, the precedent of `Session` above.
    `CameraCapture.swift` 399 → 364 (`+WarmUp` 46); `ScreenRecorder+Camera.swift` 399 → 339
    (`+CameraSession` 70).
  - CR3-0 (`643a295`): five moves. `ScreenRecorder.swift`'s `// MARK: - Stop`
    (`stop(completion:)`) to `ScreenRecorder+Stop.swift` (391 → 357, the new file 44);
    `RecordingLanding.swift`'s nested `Placement` and `Landed` to
    `RecordingLanding+Placement.swift` (388 → 309, 94); `RecordingLanding+Microphone.swift`'s
    remainder (`microphoneActionName`, `segmentsActionName`, `remainderActionName(for:)`,
    `remainderPlacement(_:in:)`, `unplacedNote`) to `RecordingLanding+Remainder.swift` (390 →
    261, 146); `AgentServer+Recording.swift`'s `// MARK: - The landing` (`awaitGestureEnd`,
    `land`) to `AgentServer+RecordingLanding.swift`, with `private` dropped from the two (394 →
    297, 110); `AgentServer+RecordingResult.swift`'s `// MARK: - The sentences` to
    `AgentServer+RecordingSentences.swift` (387 → 309, 90).

### Agent handlers (surviving after D1)

- **`fpsPair` / `rateTerm` are stricter than `intArg`.** A numeric string is refused. A whole
  double is accepted. Each term is bounded by u32 and named by its own path. The app refuses every
  term case itself, because the core names only a zero term in a sentence of its own. The fix also
  removed a live `Int(1e30)` trap.
- **`set_transition_style` with no keys is refused by name.** An identity would tell the caller
  the project was already in that state.
- **`detect_silence` stays on main.** It reads a few hundred KB.

### Captions

- **The caption round trip returns every cue to its tick.** Millisecond rounding is at most 300
  ticks, and half a frame is 10,000 ticks. Byte identity with the original file needs a
  whole-millisecond frame (25 or 50 fps), which is why the fixture is 25 fps and the same fixture
  at 30 fps must NOT come back byte-identical.
- **Placement refusals keep the producer's `tag`** (`line 12`, `clip 7`).
- **The speaker rule is tested BEFORE placement, in the same loop.** Tested inside placement it
  would never fire for a word that happened to fit.
- **`writeFLAC` streams 16,384-frame buffers.** Ten hours of 16 kHz mono is 1.1 GB of PCM.
- **`wholeAsset` is an infinite range.** `AVAsset.duration` is deprecated, its replacement is
  `async`, and the reader clamps the range anyway.
- **`CloudProgress.fraction` takes the phase ends EXACTLY,** because 0.65 + 0.30 × 1 ≠ 0.95 in
  floating point.
- **The transcribe sheet's `.apple` arms are verbatim moves.** `phase4_proof.py` reads their exact
  sentences.
- **The harness duplicates the `CaptionCues.Word(` call under `#if !HARNESS_REFERENCE_BUILD`,** so
  it still compiles against older trees.
- **`defaultLanguage(in:)` compares BCP-47.** The raw compare never matched and fell through to
  "English (Australia)".

### Shared chrome

- **`Controls.swift` sits over the cap (648) by the sync rule.** `BlockSlider` was copied verbatim
  from Rasterize. SH-2 is its only fork. SH-4 (#100) squared `StickerButton` in place to
  Rasterize's drawing; its owner-filtered tracking areas stay.

## What it built — where it lives now

Every file named above exists under `app/Sources/`. The one exception is
`AgentServer+Motion.swift`, deleted by D1·3 (`dacf19d`).

Files that were split since the notes wrote them:

| Notes named | Now also |
|---|---|
| `MediaCacheFiles` | `MediaPeakBuckets.swift`, `MediaImporter+Peaks.swift` (#23) |
| `Playback` | `Playback+Meter.swift`, `Playback+PreviewQuality.swift`, `Playback+Step.swift` (B21; `onMain`, B53), `Playback+Scope.swift` (B30) |
| `ReelCore` | `RecipeSource.swift`, `TextPatch.swift`, `MediaDescriptor.swift`, `OpDictionaries.swift` (#190) |
| `InspectorPane` | `InspectorSection.swift`, `InspectorSectionHeader.swift`, `InspectorSlider.swift`, `InspectorBinding+Writes.swift`, `InspectorNameField.swift` (#171), `InspectorRows.swift` (B87), `InspectorLabels.swift` (speed ramps SR5-0) |
| `ClipPane` | `ClipSelectionHeader.swift`, `ClipPane+Timing.swift` |
| `VideoPane` | `VideoPane+Obscure.swift`, `VideoPane+Speed.swift` (#190), `VideoPane+Transform.swift` (creator-jobs CU11b) |
| `Transcriber` | `+Languages`, `+Jobs`, `+Extract`; `SpeechEngine.swift` |
| `TranscribeSheetController` | `+Commit`, `+Cloud`, `+Download`, `+Style` |
| `SilenceDetector` | `SilenceDetector+Vocabulary.swift` (#107) |

`TimelineCaches` is a class inside `TimelineView.swift`.

## Known limits

Still true of the current code:

- `SileroVAD` marked unavailable never retries until relaunch.
- macOS hides status items that do not fit the menu bar, and Pause/Resume live nowhere else. "●"
  and "❚❚" differ in width, so the bar shifts at a pause.
- The picture and the microphone are ONE op list. A microphone track the caps refuse takes the
  picture down with it.
- `place: false` stores no microphone offsets.
- A second `PostEffects` meter tap cannot be built: there is one `audioTapProcessor` per input.
- Closing the transcribe sheet mid-download lets the download run on (a decision).
- The playhead echo has no MCP drive: no tool reads the live player's reports.
- The canvas text editor shows an UPPERCASE text as typed, so a capital wider than its letter can
  wrap where the render does not; a rotated clip is edited axis-aligned (spec §11 K-3, #117).
- `AssistantComposerField` refits on a width change inside its own `layout()`; moving the refit to
  its `setFrameSize` (B37) or to `AssistantView.layout()` (B47) lagged one pass (#182 item 3,
  accepted). B47's P13, one `layoutIfNeeded()` each with the 41-character message: 26.0 pt at
  480 (want 26.0), 26.0 at 263.0 (want 41.0), 41.0 at 480 again (want 26.0); the height
  constant 26.0, 26.0, 41.0 against text view widths 390.0, 156.0, 390.0 (inferred, not
  measured: the nested field's frame is not yet the new width when `AssistantView.layout()` runs).

## Named next cuts

The size rule is in the root `CLAUDE.md`; which files are over it is `wc -l`, never a table here.
What follows is only the SEAM each over-cap or at-edge file's record named, so the phase that has
to pay a toll starts from it. A file not listed has no named seam yet.

- `GraphicPrefetch.swift`: at 600 since #127 G6 phase 4 (spec §11 G-38), which moved `Slot`
  unchanged to the foot of `LayerRenderersGraphic.swift` (a pure move committed alone, 3551b60).
  #596 (spec §11 PR-18) paid the next toll with a pure move gated alone: `stopBackground` and
  the pass's two arms of `draw` and `finish` (as `passDeferred` and `passFinished`, bodies
  unchanged, the guards left at their call sites) out to `GraphicPrefetch+Background.swift`,
  with `Entry`, `Session`, `Job`, `sessions` and `release(_:from:)` made internal; 575 lines
  after it, 576 once PR-18's worker line landed. The rest of that seam, if the file is at the
  cap again: `start`'s refusal arm and its `beginAhead` line, `claim`'s and `insert`'s `full`
  arms, `stop`'s and `work`'s end lines and `logLine`'s pass branch, each one statement inside a
  lock hold or a wait loop, four of them other proofs' mutant anchors
  (`background_render_proof.py`), so a move there re-points those tables.

- `ProjectSnapshot.swift`: a property group's snapshot types out, whole. The precedents are
  `TextProps.swift`, `ProjectSnapshot+Graphic.swift`, `MediaSnapshot.swift` (issue batch
  B78, a pure move gated alone before `original` landed) and `ActionSnapshot.swift` (issue batch
  B87 phase 3: `// MARK: - Actions`, `ActionPatch` and `ActionSnapshot`, a pure move gated alone
  before `ActionGraphicPatch` landed) and `FrameRecipe.swift` (the mattes road map's MT1, issue
  batch B89: `// MARK: - Frame recipe (spec §7.3)` out whole, a pure move gated alone before the
  matte keys landed). The grading road map's GR1 paid the seam that move named: `// MARK: -
  Composition plan (spec §7.2)` (`PlanSegment`, `PlanRamp`, `PlanTrack`, `PlanInstruction`,
  `CompositionPlan`) went whole to `CompositionPlan.swift` with `import AppKit`, a pure move gated
  with GR1's other four before any grading code landed; nothing lost `private`. `wc -l
  app/Sources/ProjectSnapshot.swift`: 1871 before, 1750 after; `CompositionPlan.swift` is 123.
  Grading L3 (on the `grading` branch) paid the seam that move named: the shape group
  (`StrokeProps`, `GradientStop`, `Gradient`, `ShapeProps`) went whole to `ShapeProps.swift` with
  `import Foundation`, a pure move; nothing lost `private`. `wc -l
  app/Sources/ProjectSnapshot.swift`: 1769 before, 1570 after; `ShapeProps.swift` is 204. The
  next seam: `ColorAdjust` out whole to `GradeProps.swift`.
  Grading-2's G2-0 paid that seam: `ColorAdjust` (its doc line through its closing brace) went
  whole to `GradeProps.swift`, after the `// MARK: - Grading's value types` line and before
  `ColorPatch`, a pure move gated with G2-0's other three before any tier-2 code landed; nothing
  widened, and only its doc's "`GradeProps.swift` has their helpers." became "Their helpers are
  below.". `wc -l app/Sources/ProjectSnapshot.swift`: 1570 before, 1509 after;
  `GradeProps.swift` 120 → 181. The next seam: the audio group (`DuckProps`,
  `CompressorProps`, `AudioProps`) out whole to `AudioProps.swift`.
  Grading-2's G2-2 gave it wiring only (`VideoProps.wheels`: the field, its init parameter and
  its lenient decode; the wheel types went to `GradeProps.swift`, 181 → 343): 1509 → 1513. The
  named seam is unchanged. `CanvasSessions.swift` took the eyedropper's `wheels: .neutral` with
  its line count unchanged (1090), GR5a's precedent on that over-cap file.
  Grading-2's G2-3 gave it wiring only again (`VideoProps.curves`: the field, its init parameter
  and its lenient decode; the curve types went to `GradeProps.swift`, 343 → 526): 1513 → 1518.
  The named seam is unchanged. `CanvasSessions.swift` took the eyedropper's `curves: .reset`
  with its line count unchanged (1090) again. G2-3's new files: `CurveTable.swift` (the spline
  and the strip's texels), `CurveTextures.swift` (the strip's upload and cache, held by
  `LookTextures` as `curves`, so `Compositor.swift`, 723, took nothing), `CurveEditorView.swift`
  (the plot; 397, under the 400 cap only after `CurveEditorState` moved to
  `VideoPane+Curves.swift`) and `VideoPane+Curves.swift` (the section, the row, the picker and
  the point fields, 342). `GradeProps.swift` (526) is the next to need a seam: the curve types
  (`// MARK: - The curves`) out whole to `CurveProps.swift`.
  Grading-2's G2-4 gave it wiring only once more (`VideoProps.qualifier`: the field, its init
  parameter and its lenient decode): 1518 → 1523. The qualifier's types went to a new file of
  their own, `QualifierProps.swift` (305: the ranges, `ColorQualifier`, `QualifierWrite`,
  `ColorQualifierPatch`, the shader block `QualifierUniforms`, the pick's `QualifierSample` and
  `ColorQualifier.picked`), so `GradeProps.swift` (526) took nothing. G2-4's other new files:
  `RangeStripControl.swift` (317, a range's strip), `VideoPane+Qualifier.swift` (160, the
  section) and `EditorViewController+Qualifier.swift` (155, Pick from Canvas: the mode, its
  overlay and `QualifierPick.sample`). `EditorViewController+Eyedropper.swift` (322 → 339) gave
  its overlay's body to `CanvasPickOverlay`, which `CanvasEyedropperView` and the new
  `QualifierPickView` subclass. `ProjectSnapshot.swift`'s named seam is unchanged.
  Road map "audio" AP10 gave it wiring only (`TrackSnapshot.volume` and `.pan`: the fields, their
  init parameters and their lenient decode): 1436 → 1445. The named seam is unchanged.
  Road map creator-jobs CJ0d paid this seam three times, bottom-up (T12, T11, T13), each a pure
  move gated alone. T12: `// MARK: - Clips` through `TransitionSnapshot`'s closing brace (`ClipSource` with its
  nested `private enum CodingKeys`, `ClipSnapshot`, `TransitionSnapshot`) went whole to
  `ClipSnapshot.swift` with `import AppKit`, and the blank line after the block went too,
  diffed empty against `git show HEAD:app/Sources/ProjectSnapshot.swift` lines 896–1172; nothing
  widened (`CodingKeys` moved nested with its type). `wc -l app/Sources/ProjectSnapshot.swift`:
  1454 before, 1176 after; `ClipSnapshot.swift` is 283. No proof anchor moved. T11: `VideoProps`
  with its doc (784–894) went whole to `VideoProps.swift` with `import AppKit`, the blank line
  after it too, diffed empty against HEAD; nothing widened. 1176 before, 1064 after;
  `VideoProps.swift` is 116. No proof anchor moved. T13: `// MARK: - Tracks` through
  `TrackSnapshot`'s closing brace (443–504) went whole to `TrackSnapshot.swift` with `import
  AppKit`, the blank line after it too, diffed empty against HEAD; nothing widened. 1064 before,
  1001 after; `TrackSnapshot.swift` is 67. No proof anchor moved. The next seam: `// MARK: -
  Canvas` out whole to `CanvasSnapshot.swift` (road map creator-jobs VR7a).
  Road map stage-3d ST1 paid it as toll T3, a pure move gated alone (`make gate`): `// MARK: -
  Canvas` through `CanvasSnapshot`'s closing brace (392–441 at `16da6045`) went whole to
  `CanvasSnapshot.swift` with `import AppKit` and a two-line comment, and the blank line after the
  block went too, diffed empty against `git show 16da6045:app/Sources/ProjectSnapshot.swift`;
  nothing widened (`lenient` and `Fps`, `RGBA`, `CanvasOutput` and `CanvasBlending` are internal).
  No proof anchor moved. `wc -l app/Sources/ProjectSnapshot.swift`: 1001 before, 950 after;
  `CanvasSnapshot.swift` is 55. No further seam is named.
- `FrameRecipe.swift`: at 417, over its new-file 400, after the mattes and HDR road maps. Road map
  creator-jobs CJ0d's T14 moved `RecipeLayerMatte` with its doc, `RecipeLayerDissolve` and
  `RecipeMatteGroup` (213–270) whole to `FrameRecipe+Mattes.swift` with `import AppKit`, the
  blank line after them too; `RecipeLayer`'s doc stays with it. A pure move gated alone, diffed
  empty against `git show HEAD:app/Sources/FrameRecipe.swift`; nothing widened, and no proof
  anchor names the moved lines. `wc -l app/Sources/FrameRecipe.swift`: 417 before, 358 after;
  `FrameRecipe+Mattes.swift` is 64. The next seam: `RecipeSourceRef` (its doc through its
  closing brace) out whole to `FrameRecipe+Source.swift`.
  Road map stage-3d ST2 paid it as toll T5, a pure move gated alone (`make gate`):
  `RecipeSourceRef`'s doc through its closing brace (45–146 at `c52ac668`) went whole to
  `FrameRecipe+Source.swift` with `import AppKit` and a two-line comment, and the blank line after
  the block went too, diffed empty against `git show c52ac668:app/Sources/FrameRecipe.swift`;
  nothing widened, and its extension stays in `ProjectSnapshot+Graphic.swift`. No proof anchor
  moved. `wc -l app/Sources/FrameRecipe.swift`: 393 before, 290 after;
  `FrameRecipe+Source.swift` is 107. No further seam is named.
- `GradeProps.swift`: grading-4's T4-0 paid the seam G2-3 named. The curve types, from
  `// MARK: - The curves (spec §11 GR-12, grading-2 G2-3)` through the `apply(curves:)`
  extension's closing brace (`CurvePoint`, `CurveChannel`, `ColorCurves`, `ColorCurvesPatch`,
  `LayerUniforms.apply(curves:)`), went whole to `CurveProps.swift` with `import AppKit`, and the
  blank line before the block went too: a pure move gated alone before any tier-4 code, diffed
  byte-equal against `git show HEAD:app/Sources/GradeProps.swift`. Nothing widened (the block
  uses `KeyedDecodingContainer.lenient`/`.nullable`, `DS.textStrong` and `ParadeView.tints`,
  all internal), and no proof anchor moved (`tone_proof.py` and `wheels_proof.py` anchor the tone
  and wheel lines, which stay). `wc -l app/Sources/GradeProps.swift`: 526 before, 343 after;
  `CurveProps.swift` is 184. The next seams: `GradeProps.swift`'s `// MARK: - The wheels` block
  out whole to `WheelProps.swift`; and `CurveProps.swift`'s `ColorCurvesPatch` out whole to
  `CurvePatch.swift`, should T4-2 or T4-3 carry it past ~400.
- `Compositor.swift`: the mattes road map's MT1 (issue batch B89) moved `// MARK: - Shadows`
  through `blurKernel`, with `ShadowSurfaces`, to `Compositor+Shadow.swift`, and `render`'s
  per-layer uniforms-and-source block to `prepare` in `CompositorEffects.swift`, a pure move gated
  alone before the matte pass landed (`DestinationPass`, `device`, `pipeline`, `shadowPipeline`,
  `sampler`, `placeholder`, `blurSupported`, `shadowSurfaces`, `blurKernels`, the two sigma
  constants, `uniforms(for:…)`, `source(for:…)`, `LayerSource` and `encodeShadow` lost
  `private`). Issue batch B90 phase 2 paid the seam that move named: `MetalRenderer`'s
  `// MARK: - Uniforms` section (`uniforms(for:…)`, `partnerBox`, `clearColor`) went whole to
  `Compositor+Uniforms.swift` as an `extension MetalRenderer`, a pure move gated alone before the
  matte pool and the routed dissolve landed (`clearColor` lost `private`, since `render` calls it;
  `partnerBox` stayed `private static`; `word_looks_proof.py`'s `dim-not-composited` anchor
  re-pinned). `wc -l app/Sources/Compositor.swift`: 1147 before, 1003 after;
  `Compositor+Uniforms.swift` is 152. The next seam: `LayerUniforms`, `ShadowUniforms` and
  `TransitionCode` (the file-level `// MARK: - Uniforms` above `LayerUniforms`) out whole to
  `LayerUniforms.swift`.
  Issue batch B90 phase 4 (#252, spec §11 MT-8) moved `render`'s per-layer loop out as well:
  `encodeLayers` in the new `Compositor+Dissolve.swift` walks the canvas's layers (and a matte
  group's members), drawing a routed dissolve as two halves and their mix, and every other
  layer through `drawLayer` — `Compositor+Matte.swift`'s private `draw`, moved there verbatim
  and renamed, so the canvas and the matte pass share one per-layer draw. `render` keeps the
  `canvasLayers` filter, the coverage check before the pass opens and one `encodeLayers` call;
  `dissolvePipeline` is built in `init`. `wc -l app/Sources/Compositor.swift`: 1005 before
  (phase 3's two lines included), 959 after; `Compositor+Dissolve.swift` is 190 and
  `Compositor+Matte.swift` 335 → 304. The named next seam is unchanged.
  The precision road map's PR0 (issue batch B94) paid that seam: the file-level
  `// MARK: - Uniforms` through `TransitionCode` (`LayerUniforms`, `ShadowUniforms`,
  `TransitionCode`) went whole to `LayerUniforms.swift` with `import Foundation` and nothing else,
  a pure move gated alone before the 16-bit-float working depth landed. `wc -l
  app/Sources/Compositor.swift`: 961 before, 695 after; `LayerUniforms.swift` is 267. The next
  seam: `DestinationPass` out whole.
  Grading-3's T3-0 paid that seam: the doc comment and `struct DestinationPass` went whole to
  `DestinationPass.swift` with `import Metal` and nothing else, a pure move gated alone before
  any tier-3 code; nothing widened. `wc -l app/Sources/Compositor.swift`: 723 before, 658 after;
  `DestinationPass.swift` is 66. The next seam: `MetalRenderer`'s `// MARK: - Sources`
  (`LayerSource`, `source(for:…)`, `texture(from:live:)`) out whole to `Compositor+Sources.swift`
  as an `extension MetalRenderer` (`textureCache`, `renderers` and `texture(from:live:)` lose
  `private`; `render` also calls `texture(from:)`) — where T3-1's step 0 meets a track's buffer.
  Grading-3's T3-1 paid that seam: `// MARK: - Sources` went whole to `Compositor+Sources.swift`
  as `extension MetalRenderer` (imports AVFoundation, CoreVideo, Metal), a pure move gated alone
  (`make gate` PASS, `precision_proof.py` K1–K6 7/7) before step 0's wiring; `textureCache`,
  `renderers` and `texture(from:live:)` were widened from `private`. `wc -l
  app/Sources/Compositor.swift`: 658 before, 572 after; `Compositor+Sources.swift` 91. T3-1's
  wiring brought the file back to 600. The next seam: `// MARK: - The Metal side` — `final class
  MetalRenderer` whole — out to `MetalRenderer.swift`.
  Issue batch B95 paid that seam: `// MARK: - The Metal side` and `final class MetalRenderer` went
  whole to `MetalRenderer.swift` with `Compositor.swift`'s five imports (AVFoundation, AppKit,
  CoreVideo, Metal, MetalPerformanceShaders), a pure move gated alone before GR-22's range wiring;
  nothing widened (nothing at file scope was `private`). `adjustment_proof.py`'s `front-graded`
  and `matte_proof.py`'s `source-drawn` anchors were re-pinned to the new file. `wc -l
  app/Sources/Compositor.swift`: 600 before, 280 after; `MetalRenderer.swift` is 325. No further
  seam is named.
- `ReelCore.swift`: the typed patches moved to `TypedPatches.swift` in issue batch B73 (#216), a
  pure move gated alone before `ReelContainer` landed; no further seam is named. The `dictionary`
  extensions went to `OpDictionaries.swift` in issue batch B52b (#190), the media helpers earlier
  to `MediaDescriptor.swift`. Road map 14's MC2 made the same `dictionary` move on its branch
  (`PropsDictionaries.swift`) before adding `ReelAgentSocket`; the merge into main kept
  `OpDictionaries.swift`, whose code is identical (only its
  `import` and the doc comment's file name differ). It stays the only file that calls
  `rc_*`. The HDR road map's H-1 paid a toll before `ReelHDR10` (#281) landed: lines 411–583 at
  `dcd08f3` — `ExportPreset`, `ExportSettings`, `ExportSize` and their docs, none naming an `rc_*`
  symbol but in a doc comment — went whole to `ExportValues.swift` under `import AppKit` and a
  three-line doc, a pure move gated alone; nothing widened (no member was `private` to the file).
  `wc -l app/Sources/ReelCore.swift`: 989 before, 815 after; `ExportValues.swift` is 178. The next
  seam: the graphics engine's value types (`GraphicDiagnostic`, `GraphicFailure`,
  `GraphicRaster`, under `// MARK: - Graphics`) and `SpeedLimits` out to a values file, each
  naming no `rc_*` symbol; `takeDiagnostics` stays, since it frees through `takeString`.
  Clean-up batch 2 paid that seam before `ReelHDR10.av1Peak` (#316, spec §11 HD-18) landed:
  `SpeedLimits` and `GraphicDiagnostic`, `GraphicFailure` and `GraphicRaster` with their docs
  went whole to `CoreValues.swift` under `import Foundation` and a three-line doc, a pure move
  gated alone (`04-toll.patch`); `takeDiagnostics`, `ReelSpeed` and the `// MARK:` lines
  stayed, and nothing widened. `wc -l app/Sources/ReelCore.swift`: 842 before, 800 after;
  `CoreValues.swift` is 47. The next seam: `ReelCoreError` and the `Fps.ffiPair` extension
  (lines 41–78 less the three private string helpers) out to `CoreValues.swift`, neither
  calling an `rc_*` symbol. #127 G6 phase 5 paid that seam (toll T2) before
  `GraphicLibrary.imageCache(limit:)` (spec §11 G-39) landed: `ReelCoreError` (lines 41–45) and
  `extension Fps { var ffiPair }` (lines 67–76) with their docs went whole to the head of
  `CoreValues.swift`, whose doc gained a clause, and the header gained its payment sentence; a
  pure move gated alone, nothing widened (neither was `private`), the three private string
  helpers stayed. `wc -l app/Sources/ReelCore.swift`: 817 before, 803 after; `CoreValues.swift`
  is 65. The next seam: the parsing halves of `ReelProject.snapCandidates(excluding:)` (the
  JSON-to-`Set<Ticks>` absorb) and `clipState(_:at:)` (the JSON object read) as static helpers
  in a values file, the `rc_*` calls staying here. Clean-up 3 batch B paid that seam (toll T1)
  before `ReelHDR10.stillPeak(file:)` (#325, spec §11 HD-20) landed: `enum CoreJSON` in
  `CoreValues.swift` took `value(_:)` (the JSON object read, nil for a nil or unreadable string)
  and `snapTicks(_:)` (the object-of-arrays or one-array absorb, merged, de-duplicated and
  sorted); `clipState` and `snapCandidates` call them, their `rc_*` calls and `jsonArray`
  staying, and the header gained its payment sentence. A pure move gated alone, nothing widened.
  `wc -l app/Sources/ReelCore.swift`: 810 before, 795 after; `CoreValues.swift` is 94. The next
  seam: the private `jsonArray` above `ReelProject` (it names no `rc_*` symbol) to `CoreJSON`,
  widened to internal. Speed ramps SR4-0 paid a different seam before `rc_project_source_map`'s
  wrapper (#111, spec §11 SR-20) landed: `ReelTime.perSecond`, `ticks(seconds:)` and
  `seconds(_:)` went whole to an `extension ReelTime` in `CoreValues.swift`, and the
  JSON-reading half of `ReelOp.coreSchemas()` to `ReelOpSchema.table(from:)`, the
  `rc_op_schemas()` call staying; a pure move gated alone, nothing widened. `wc -l
  app/Sources/ReelCore.swift`: 803 before, 774 after; `CoreValues.swift` is 116. The next seam is
  still `jsonArray`.
  Codec-export C1 paid it (toll T2) before `ReelAV1` (`rc_av1_*`, spec §11 CX-12 (4)) landed:
  `jsonArray` went whole to `CoreJSON.array` in `CoreValues.swift` (internal where it was
  `private`; its two callers, `snapCandidates(excluding:)` and `ReelSnap.resolve`, renamed),
  a pure move gated alone by `make typecheck`. `wc -l app/Sources/ReelCore.swift`: 789 before, 782
  after; `CoreValues.swift` 138 → 147. `ReelAV1` then took ReelCore to 859, over the cap.
  C1's fix pass paid that back before merge in two pure moves, each gated alone by `make
  typecheck` (exit 0, the four baseline warnings): first `ReelAV1.Config` (with its hex decoder)
  and `ReelAV1.Color` went whole to an `extension ReelAV1` in `CoreValues.swift` (859 → 823;
  `CoreValues.swift` 147 → 187); then the `rc_*`-free halves of five members went there too —
  `ReelExport.settings`' overrides encoding as `CoreJSON.overrides(_:)`, `takeDiagnostics`'
  decode as `GraphicDiagnostic.list(json:)`, `GraphicLibrary.rasterize`'s side refusal as
  `GraphicFailure.checkSides(_:_:max:)`, `ReelSpeed.limits`' decode and its trap as
  `SpeedLimits.decoded(_:)`, and `ReelHDR10`'s private `withBytes` whole as an internal free
  function — every `rc_*` call staying (823 → 789; `CoreValues.swift` 187 → 242). The next seam:
  the header's list of where each earlier payment went (it repeats this entry) and
  `ReelProject.scoped(_:)`'s long doc, neither code; no `rc_*`-free type is left in the file.
  Codec-export C3 paid that seam (toll T2) before `ReelWebM` (`rc_webm_*`, spec §11 CX-15): the
  header's payment list (lines 13–37) became one sentence pointing at this entry, and `scoped`'s
  doc was cut to its contract — the first paragraph and the nil paragraph — a doc-only cut gated
  alone by `make typecheck`. `wc -l app/Sources/ReelCore.swift`: 789 before, 748 after;
  `ReelWebM` then took it back to 789. No doc-only seam is left: the next payment is code, and
  every type left names an `rc_*` symbol.
  Codec-export C5 added `ReelWebM.addVideo(ptsNs:key:data:alpha:)` (`rc_webm_add_video_with_alpha`,
  spec §11 CX-17), taking the file to 804, and its fix pass paid it back, a pure move gated
  alone by `make typecheck` (exit 0, the four baseline warnings) with every other change of the
  pass held out: the `rc_*`-free halves of three members and one helper went to
  `CoreValues.swift` — `ReelExport.sizes`' decode and its refusal as `ExportSize.list(_:)`,
  `ReelExport.settings`' as `ExportSettings.decoded(_:)`, `ReelAV1.config`'s as
  `ReelAV1.Config.decoded(_:)`, and `ReelCube.parse`'s borrowed byte for an empty file (with its
  comment) as the free function `withNonNullBytes(_:_:)` — every `rc_*` call staying, the
  sentences unchanged, nothing widened. `wc -l app/Sources/ReelCore.swift`: 804 before, 788
  after; `CoreValues.swift` 242 → 285. The next seam: the `Data`-to-pointer bridging the
  remaining wrappers each spell inline (`ReelAV1`, `ReelWebM.add`/`addVideo`,
  `GraphicLibrary.addFont`/`addAsset`) as `withBytes`-style helpers, their `rc_*` calls staying.
  The graphic browser's phase 2 (spec §11 G-46) paid that seam and one more before
  `GraphicLibrary.usage()` (`rc_graphic_library_usage`) and `ReelGraphicPackage`
  (`rc_graphic_package_write`) landed, two payments each gated alone by `make typecheck` (exit 0,
  the four baseline warnings). Payment 1: `withByteBuffer(_:_:)` and
  `withMutableByteBuffer(_:_:)` in `CoreValues.swift`, exactly the inline `withUnsafeBytes` /
  `withUnsafeMutableBytes` and `bindMemory` they replace, at the seven sites —
  `withByteBuffer` at `ReelAV1.config`, `ReelWebM.add`/`addVideo` and
  `GraphicLibrary.addFont`/`addAsset`, `withMutableByteBuffer(&data)` at
  `ReelAV1.stripTemporalDelimiters` and `withMutableByteBuffer(&head)` at `ReelAV1.brandAV01`,
  which still write in place; the pointers, their mutability and the `rc_*` calls unchanged.
  `wc -l app/Sources/ReelCore.swift`: 788 before, 772 after; `CoreValues.swift` 285 → 301.
  Payment 2: the docs of `extension ReelOp`'s `coreSchemas()` and `coreNames()` were cut to
  their contracts (what each answers, from `rc_op_schemas` / `rc_op_names`, and that empty means
  the core failed), no code changed. Their rationale, moved here word for word —
  `coreSchemas()`: "Every op's arguments as JSON Schema, keyed by op name — `OP_TABLE` in
  `core/src/op_table.rs`, projected by `core/src/op_schema.rs` and read through the FFI rather
  than restated in Swift, which is the whole point of the export: the catalog can print what the
  core accepts instead of keeping a hand copy that can be wrong about a type, a vocabulary or a
  required list and still pass every part of the startup parity check. / The keys are
  `coreNames()`'s names, and neither list is derived from the other on this side: they are two
  views of one table in the core. / Empty only if the core failed or its answer could not be
  read, which it does not — and an empty answer is a catastrophe rather than "no arguments", so
  a caller treats it the way `AgentCatalog` already treats an empty `coreNames()`: it refuses to
  build on one. / The second member of `ReelOp` that did NOT go to `ReelOps.swift`, for
  `coreNames()`'s reason: it names an `rc_*` symbol, and this file is the only one that may." —
  and `coreNames()`: "Every op name the core accepts, in the order of its table (`OP_NAMES` in
  `core/src/edit.rs`), read through the FFI rather than copied into Swift: a copy is one more
  spelling to drift, and its one reader — `AgentCatalog.opNames`, which three things share — is
  there to catch it. Empty only if the core failed, which it does not. / The first member of
  `ReelOp` that did NOT go to `ReelOps.swift` with the struct and its factories: it names an
  `rc_*` symbol, and this file is the only one that may. `coreSchemas()` above stayed for the
  same rule." `wc -l app/Sources/ReelCore.swift`: 772 before, 748 after. `usage()` and
  `ReelGraphicPackage` then took it to 768, within its 788. The next seam: the
  `// MARK: - Graphics` block's `GraphicLibrary` and `GraphicModule` docs (the freeze rule,
  which the header states) and `ReelAgentSocket`'s cut to their contracts, a doc-only cut;
  nothing `rc_*`-free is left to move.
  The `.fjgraphic` import (#384, spec §11 G-47) paid that seam before `ReelGraphicPackage.read`
  (`rc_graphic_package_read`) landed: a doc-only cut gated alone by `make typecheck` (exit 0, the
  four baseline warnings), no code changed. The docs as they stood, moved here word for word —
  `GraphicLibrary`: "The engine's fonts and assets (`RcGraphicLibrary`). Filled with `addFont` /
  `addAsset` until the first compile or rasterize against it FREEZES it; an add after that
  throws. A module compiled against it keeps its fonts alive, so the two are freed in either
  order."; `maxSide`: "The header's `RC_GRAPHIC_MAX_SIDE`, pinned to the engine's `MAX_SIDE`: a
  larger side is refused here, before a buffer is allocated for it."; `imageCache(limit:)`: "The
  engine's decoded-image cache, one per process (spec §11 G-39): its limit set to `limit` bytes
  and trimmed least recently used first; the bytes it holds after. 0 empties it.";
  `families()`: "The engine's own family names, sorted — the exact strings a `font-family` must
  match. FREEZES the library, as a compile would."; `usage()`: "The font blobs (by add order)
  and image assets every parse and measure against this library has used (spec §11 G-46 (b)).
  FREEZES it, as a compile would."; `ReelAgentSocket`: "The core's Unix-socket listener for the
  agent server (road map 14, spec §11 MC-1), the only listener since MC4 deleted the TCP one,
  serving the catalog through `AgentServer`'s handler. Only the wrapper lives here, for the
  one-file rule above; the path, the MC-2 policy and the log lines are
  `AgentServer+Socket.swift`'s."; `start(…)`: "Binds at `path`, chmod 0600; throws the core's
  sentence. Never unlinks a file already there, and a second bind in one process is refused.
  `handler` and `context` must stay valid for the process's life, because `release()` never
  joins."; `release()`: "For quit: unlinks the socket file only if it is still this listener's,
  then abandons the listener without a join. Safe when none is bound." `wc -l
  app/Sources/ReelCore.swift`: 768 before, 752 after; `ReelGraphicPackage.read` then took it to
  763, within its 768. The next seam: the file header's three conventions carried from
  Rasterize (lines 17–25), which the root `CLAUDE.md`'s "FFI contract" already states in part,
  cut to its contracts — a doc-only cut; nothing `rc_*`-free is left to move. The next seam (CJ-8
  (l), 2026-11-01): CJ0d's T15 split — the media-file wrappers and the graphics wrappers out whole
  to `ReelCore+MediaFiles.swift` and `ReelCore+Graphics.swift`.
  Road map creator-jobs CJ0d's T15 paid that seam, one pure move gated alone: `// MARK: -
  Containers` through `ReelWebM`'s closing brace (411–612: `ReelContainer`, `ReelCube`,
  `ReelHDR10`, `ReelAV1`, `ReelWebM`) went whole to `ReelCore+MediaFiles.swift`, and `// MARK: -
  Graphics` through `ReelGraphicPackage`'s closing brace (614–739: the private
  `takeDiagnostics`, `GraphicLibrary` with its `fileprivate handle`, `GraphicModule`,
  `ReelGraphicPackage`) to `ReelCore+Graphics.swift`, each with `import AppKit` and the blank
  line after it; both diffed empty against `git show HEAD:app/Sources/ReelCore.swift`.
  `takeErrorMessage` and `takeString` lost `private`; nothing else widened (`takeDiagnostics`
  and `GraphicLibrary.handle` moved with every reader). The header's first sentence and type list
  now name the ReelCore files and which types each holds, and dropped "the typed patches"
  (`TypedPatches.swift`'s since B73); `core/include/framejob_core.h`'s lockstep comment and
  `ReelOps.swift`'s two "only file" doc lines name the ReelCore files too (comments only).
  `graphics_ffi_probe.py`'s `frame-off-by-one` mutant was re-aimed at `ReelCore+Graphics.swift`
  (anchor text unchanged; counted 1 there, 0 in `ReelCore.swift`) and still kills P5. `wc -l
  app/Sources/ReelCore.swift`: 766 before, 439 after (330 lines moved, the header 3 longer);
  `ReelCore+MediaFiles.swift` is 207,
  `ReelCore+Graphics.swift` 131. A new wrapper goes in the file of its area (CJ-8 (l)); the
  next seam is CJ0d's T15c, the one `rc_*` call left outside the ReelCore files.
  CJ0d's T15c paid it, a small refactor gated alone and not line-identical:
  `agentToolTrampoline`'s answer (`AgentServer.swift:806`, `result.withCString {
  rc_agent_string_create($0) }`) became `ReelAgentSocket.answer(result)`, a plain static on
  `ReelAgentSocket` whose body is exactly that call (the trampoline runs on the core's server
  thread, so `answer` holds no actor isolation). The frozen `AgentServer.swift` changed that line
  only, 807 lines before and after at `ba535d61` (808 on `worktree-creator-jobs`, after CJ0c's
  T8); `git grep -n 'rc_[a-z_]*('` over `app/Sources` now matches
  only the ReelCore files and two doc comments. `wc -l app/Sources/ReelCore.swift`: 439 before,
  445 after. The next seam: none named; a new `rc_*` wrapper goes in the `ReelCore+<Area>.swift`
  of its area.
- `FFmpegRewrap.swift`: the plan and the command moved to `FFmpegRewrap+Plan.swift` in issue
  batch B80 (#227), a pure move gated alone before the VP9 copy landed (`Plan`, the copyable
  codecs, `plan(for:with:)`, `rate`, `arguments`, `encoderArguments`; `run`, `ToolResult`,
  `hasLibX264` and `arguments` lost `private`). Issue batch B81 put what it added there too
  (the named bounds and `longestAssist`, `onFrameGrid`, `fileNumber`, `discard(_:ifStill:)` and
  the kept-re-encode map), and the base file took only `assist`'s `planned` and its kept
  re-encode check. The next seam: the process plumbing (`run`, `ToolResult`, `OutputBox`) with
  the tool search.
- `ProjectDocument.swift`: road map "creator-jobs" CJ0c's T7 cut the reverse machinery, in the
  shape of `+DisplayStem`, `+Import`, `+Graphics`: `// MARK: - Reverse (spec §11)` through
  `reverseRenderDidFinish` (lines 827–979 at `ba535d61`) moved whole to
  `ProjectDocument+Reverse.swift` (`import AppKit`), a pure move gated alone. Its three stored
  properties (`refusedReverseMedia`, `renderingReverseMedia`, `isPresentingReverseSheet`) stayed,
  since an extension cannot hold one, and lost `private`; `reverseState()` moved with its two
  callers and kept it. `inventory.json`'s `presentAsSheet` site, its five gate anchors and its
  `retryReversedMedia` anchor re-pinned to the new file. `wc -l app/Sources/ProjectDocument.swift`:
  1336 before, 1182 after; `ProjectDocument+Reverse.swift` is 169. The next seam:
  `generateCaches()` with its doc to `ProjectDocument+Caches.swift` (SW4a, the road map's cap
  table).
- `ProjectDocument.swift`: #568 gave up `close()`'s body before the close took on shutting the
  editors' players: the once-only block with its comment moved verbatim to
  `ProjectDocument+Close.swift` as `releaseOnClose()`, the override keeping `releaseOnClose()`
  and `super.close()` (so `co2b_proof.py`'s anchor on `override func close()` still matches);
  `didReleaseRecipeKey` stayed, since an extension cannot hold it, and lost `private`. A pure
  move gated alone. `wc -l app/Sources/ProjectDocument.swift`: 1182 before, 1172 after;
  `ProjectDocument+Close.swift` is 20. The next seam is unchanged: `generateCaches()` with its
  doc to `ProjectDocument+Caches.swift`.
- `InspectorPane.swift`: the precedents are `InspectorSection.swift`, `InspectorSlider.swift`,
  `InspectorBinding+Writes.swift` and `InspectorRows.swift` (issue batch B87 phase 3: `// MARK: -
  Row builders` through `changedRGBA`, a pure move gated alone before `inspectorRow(discrete:)`
  and `graphicProps` landed). Speed ramps SR5-0 paid the seam this entry named: the small labels
  and the multi-line text (`// MARK: - Small labels` through `InspectorTextArea`:
  `InspectorRowLabel`, `InspectorMixedBadge`, `InspectorTimecodeField`, `InspectorNoteLabel`,
  `InspectorTextArea`) went verbatim to `InspectorLabels.swift`, a pure move gated alone before
  the Speed section's action-aware Rate landed. `wc -l app/Sources/InspectorPane.swift`: 737
  before, 491 after; `InspectorLabels.swift` is 250. The next seam: the pane (`// MARK: - Pane`,
  `InspectorPaneView`).
- `ExporterWriter.swift`: issue batch B92 paid the seam this entry named: the chapter half
  (`ExportChapter`, still at file scope, and `addChapters`, `pumpChapters`, `textFormat`,
  `chapterSamples(_:in:format:)` and `chapterSample`) went verbatim to
  `ExporterWriter+Chapters.swift` as an `extension ExportWriter`, a pure move gated alone before
  the alpha rows' straightening landed (`addChapters`, `pumpChapters`, `videoInput`,
  `audioInput`, `writer`, `range`, `chapterInput`, `chapterSamples` and `isStopping` lost
  `private`). `wc -l app/Sources/ExporterWriter.swift`: 782 before, 543 after;
  `ExporterWriter+Chapters.swift` is 248. Codec-export C1 paid toll T3 before its encoder
  pump's wiring: `retimed(_:by:)` (`// MARK: - Time`) went whole to `ExporterWriter+Time.swift`
  as an `extension ExportWriter`, `private` becoming internal so `pump` still reaches it, a pure
  move gated alone by `make typecheck`. `wc -l app/Sources/ExporterWriter.swift`: 586 before, 551
  after; `ExporterWriter+Time.swift` is 38. C1's wiring (`encodePump`, the `addVideo` and `start`
  branches, `readFailure`, `close()` in `allInputsFinished`, the `av01` brand in
  `writingFinished`) took it to 587. The next seam: the audio half (`addAudio`,
  `addAudioOutput`) out to an `ExporterWriter+Audio.swift`. Codec-export C3 paid a different cut
  (toll T3) before the WebM writer, which reads through the same outputs: the reader output
  `addVideo` built went to `ExportWriter.videoReadOutput(_:settings:)` and the one
  `addAudioOutput` built to `ExportWriter.audioReadOutput(_:gained:)`, both static in
  `ExporterWriter+Settings.swift` with their comments, both callers using them; behaviour
  preserving, gated alone by `make typecheck` (exit 0, the four baseline warnings). `wc -l`:
  `ExporterWriter.swift` 587 before, 567 after; `ExporterWriter+Settings.swift` 474 → 513. C3's
  wiring (the `ExportMP4PacketSink` at the pump's call site) took it to 568. The next seam is
  still the audio half. Issue #378 paid it before splitting the writer's reader one per output:
  `addAudio` and `addAudioOutput`, with their doc comments, went verbatim to
  `ExporterWriter+Audio.swift` as an `extension ExportWriter`, a pure move gated alone by
  `make typecheck` (exit 0, the four baseline warnings). `built`, `audioOutput` and the two
  functions lost `private`, `audioGain` became `private(set)`, and `reader` was internal for the
  move until #378's change replaced it with `videoReader` and `audioReader`. `wc -l
  app/Sources/ExporterWriter.swift`: 568 before, 512 after; `ExporterWriter+Audio.swift` is 65.
  #378's wiring (the two readers, each pump's own cancel, the `av1` row's cancel block, the
  `-RCDevExportFault` hooks and the readers' log line) took it to 565. The next seam: the plain
  pump (`// MARK: - The pumps`, `pump(_:from:reading:on:group:tracksProgress:gain:frames:end:)`)
  out to an `ExporterWriter+Pump.swift`.
- `OptionControls.swift`: the precedents are `OptionControls+Choices.swift` and
  `OptionFieldControl.swift` (the number field, a pure move ahead of #730: 1,091 lines before,
  823 after).
- `VideoPane.swift`: a section out as an extension, the precedent `VideoPane+Obscure.swift`. The
  grading road map's GR1 moved `// MARK: Colour` and `colorSection()` to `VideoPane+Color.swift`
  as an `extension VideoPane`, a pure move gated with GR1's other four before the grade section
  landed; nothing lost `private` (`binding` was already internal). `wc -l
  app/Sources/VideoPane.swift`: 959 before, 904 after; `VideoPane+Color.swift` is 58. Road map
  creator-jobs CU11b's toll (spec §11 CU-118 (a)) moved `// MARK: Transform` through
  `fitOrFill`'s closing brace to `VideoPane+Transform.swift` as an `extension VideoPane`, a pure
  move committed alone before the Motion Blur row landed; every `private` kept, since all its
  callers moved with it. `wc -l app/Sources/VideoPane.swift`: 871 before, 620 after;
  `VideoPane+Transform.swift` is 256. The next seam: `chromaSection` to
  `VideoPane+Chroma.swift`.
- `AgentServer+Clips.swift`: the property doors (`// MARK: - Properties`, `set_video` …
  `set_transition_duration`) went to `AgentServer+Properties.swift` as #333's toll, a pure move
  gated alone before TR-12's change; the action handlers had gone to `AgentServer+Actions.swift`
  in issue batch B87 phase 2. Nothing widened: no moved member is `private`, and neither of the
  file's two `private` helpers, `newClipPatchArg` and `pastePayloadArg`, is read by the moved
  code. `wc -l app/Sources/AgentServer+Clips.swift`: 636 before, 464 after;
  `AgentServer+Properties.swift` is 187. The next seam: `// MARK: - Removing time`
  (`deleteClips` … `closeGap`) to `AgentServer+Ripple.swift`.
- `AgentServer+Project.swift`: #356 moved the output-path family (the doc beginning "An output
  path as the tools take one", `replaceableExtensions` and both `destinationURL`s) byte for byte
  to the new `AgentServer+Destinations.swift`, a pure move typechecked alone before the same
  file took `requireFolder`, `temporaryOutput` and `nonEmptyOutputPath`, the five output tools'
  shared folder check, temporary name and empty-path refusal. Nothing widened:
  `replaceableExtensions` stays `private` because it moved with its one reader, and both
  `destinationURL`s were already internal. `wc -l app/Sources/AgentServer+Project.swift`: 508
  before, 448 after; `AgentServer+Destinations.swift` was 70 after the move and 103 with the
  three helpers. No next seam is named.
- `AgentServer+Render.swift`: grading-2's G2-0 moved `writeWaveform` (its two-line doc and body)
  to the new `AgentServer+Scopes.swift`, the home of `render_frame`'s scope writers (spec §11
  GR-5, GR-10), a pure move gated with G2-0's other three; nothing widened (both are members of
  the same internal extension of `AgentServer`), and `renderFrame`'s doc names the new file.
  `wc -l app/Sources/AgentServer+Render.swift`: 584 before, 563 after; `AgentServer+Scopes.swift`
  is 37. The next seam: `// MARK: - Export` (`exportProject` through `spelled`) out whole to
  `AgentServer+Export.swift`.
  Grading-2's G2-4 gave `renderFrame` `selection` (its reader `selectionArg`, the
  adjustment-clip check and its sentence): 567 → 595, five lines under the cap, so the named seam
  is the next thing it gives up before it takes anything more.
  Issue batch B97's phase A paid it: `// MARK: - Export` (`exportProject` through `spelled`,
  with `exportSizeArg`, `wholeEdge` and `coreRefusal`) moved byte for byte to the new
  `AgentServer+Export.swift`, a pure move gated alone before #275's change to `renderFrame`;
  nothing widened (every moved `private` member is read only by the moved code, and both halves
  are members of the same internal extension of `AgentServer`), and `assistant_session_proof.py`'s
  `no-export-stop` mutant names the new file. `wc -l app/Sources/AgentServer+Render.swift`:
  595 before, 288 after; `AgentServer+Export.swift` is 311. No next seam is named.
- `AgentCatalog+Files.swift`: grading-2's G2-0 moved the rows under `// MARK: Rendering and export` (the
  `render_frame` and `export` rows) and the five hoisted locals only they read
  (`frameFormatNames`, `frameFormatProperty`, `burnInProperty`, `exportPresetProperty`,
  `exportSizeProperty`) to the new `AgentCatalog+Render.swift` as `renderTools(ticks:)`, spliced
  back in after `captionTools()` and before `record_screen`; a pure move gated with G2-0's other
  three, the Debug catalog equal before and after, parsed and in order. Nothing widened; the
  header doc names the rows' new home and drops its stale list of six hoisted locals. `wc -l
  app/Sources/AgentCatalog+Files.swift`: 579 before, 377 after; `AgentCatalog+Render.swift` is
  239. That named seam was paid at camera-recording CR1-0 (`9d0c60e`): `// MARK: Recording`
  (`record_screen` and its four hoisted clauses) moved to `AgentCatalog+Recording.swift` as
  `recordingTools()`, spliced back in last; 409 before, 166 after. No next seam is named.
- `ScopesPanelView.swift` (was `WaveformPanelView.swift`): grading-2's G2-1 (spec §11 GR-10)
  renamed the file with `git mv` and rewrote `WaveformPanelView` as `ScopesPanelView`, the
  two-slot panel and its shrink-to-fit rule (`ScopeSlotLayout`, `layout(picks:paneHeight:)`).
  `WaveformTraceView` went whole to the new `WaveformTraceView.swift`, beside `ScopeWell` (the
  well, graticule, clip marks and density the parade shares); the three new bodies are
  `ParadeView.swift`, `VectorscopeView.swift` and `HistogramView.swift`. A slot (`ScopeSlotView`
  and its `UISnapshotParts` extension) went to `ScopeSlotView.swift` in the same phase: the
  renamed file had reached 431 lines with about 112 of its 243 surviving (git puts the
  similarity at 20 %), so it was held to the 400-line cap of a new file. `UngradedTagView` is
  unchanged. `wc -l`: `WaveformPanelView.swift` 243 before; after, `ScopesPanelView.swift` 216,
  `ScopeSlotView.swift` 216, `WaveformTraceView.swift` 133, `ParadeView.swift` 50,
  `VectorscopeView.swift` 97, `HistogramView.swift` 61. Grading-2's G2-4 put `SelectionTagView`
  (GR-13's "Selection" tag) beside `UngradedTagView`: 216 → 242. The next seam: the two tags
  (GR-4's and GR-13's, not scopes) out whole to `PreviewTagViews.swift`. #358 made that cut,
  with HD-7's "SDR Version" tag beside them: the three tags became one `PreviewTagView` keyed by
  `PreviewTag`; `wc -l`: `ScopesPanelView.swift` 291 → 212, `PreviewTagViews.swift` 62.
- `AgentCatalog+Clips.swift`: the action rows went to `AgentCatalog+Actions.swift` in issue batch
  B87 phase 2. The grading road map's GR1 paid the next cut: the five property rows (`set_video`,
  `set_audio`, `set_text`, `set_shape`, `set_clip`) and the nineteen hoisted locals they read went
  to `AgentCatalog+Properties.swift`, the rows as `propertyTools(clipsDescription:)` spliced back
  in after `unnest`, the locals as static members with explicit types — internal for
  `shapeNames`, `textPatchDescription` and `shapePatchDescription`, which `add_text_clip` and
  `add_shape_clip` still read through typed locals, `private` for the other sixteen; a pure move
  gated with GR1's other four, the Debug catalog equal before and after, parsed. `wc -l
  app/Sources/AgentCatalog+Clips.swift`: 706 before, 513 after; `AgentCatalog+Properties.swift`
  is 247. #602 paid the next, ahead of `lift_range`'s `tracks` sentence: the three range and
  time rows (`lift_range`, `insert_time`, `close_gap`) went whole to `AgentCatalog+Range.swift`
  as `rangeTools(ticks:trackDescription:)`, spliced back in after `audioTools` and before
  `set_speed`; a pure move gated alone, the Debug catalog equal before and after, parsed.
  `wc -l`: 592 before, 563 after; `AgentCatalog+Range.swift` is 57. No next seam is named.
- `AgentServer+Scope.swift`: the envelope rule (`checkCallScope`, `effectiveScope`, `idScope`,
  `addressed`, `checkDocumentLevelTicks`, `scopeLanding`, `scopeFailure`) against `set_scope` the
  tool (`setScope`, `nestScopePath`, `pathToClip`, `applyNestScope`, `commonPrefix`,
  `scopeReport`).
- `SilenceDetector.swift`: the quiet test (`gain`, `level`, `isQuiet`, `isAudible`) with `Voice`,
  widened from private.
- `SilenceSheetController.swift`: the menu command extension (`removeSilencesCommand`,
  `validateSilenceAction`) into `EditorViewController+RemoveSilences.swift`, re-pinning
  `inventory.json`'s site.
- `CompositionBuilder.swift`: speed ramps' SR2b paid this seam before wiring the ramp audio in:
  the orientation helpers (`orientationCodes`, `trackOrientations`, `orientationCode`, with their
  docs and `// MARK: - Source orientation`; `trackOrientations`' doc, which had come to sit above
  `missingClips`', went with it) to `CompositionBuilder+Orientation.swift` (`import
  AVFoundation`), verbatim but that `orientationCodes` and `trackOrientations` lost `private`;
  `missingClips` and its doc stayed. A pure move, typechecked alone (0 errors, the 4 baseline
  warnings, `preferredTransform`'s now in `+Orientation`, its `TYPECHECK_BASELINE` row in
  `tools/proof/gate.py` renamed with it) before any other edit. `wc -l
  app/Sources/CompositionBuilder.swift`: 581 before, 507 after;
  `CompositionBuilder+Orientation.swift` is 77. The next seam: the held last frame (`// MARK: - The held last frame`: `heldTail`,
  `timeRange(of:)`, `oneFrame(of:)`, `convertsSources`, `keyed`) to
  `CompositionBuilder+HeldFrame.swift`, taking the `timeRange` warning and its baseline row.
  Road map "creator-jobs" CJ0c's T6 paid it: `// MARK: - The held last frame` through
  `missingClips` (lines 428–518 at `ba535d61`) moved whole to `CompositionBuilder+HeldFrame.swift`
  (`import AVFoundation`), a pure move gated alone; `heldTail` and `missingClips` lost `private`
  because their callers, `fill` and `build`, stayed (`oneFrame` kept it), and the `timeRange`
  warning's `TYPECHECK_BASELINE` row now names `+HeldFrame`. `wc -l
  app/Sources/CompositionBuilder.swift`: 546 before, 454 after;
  `CompositionBuilder+HeldFrame.swift` is 108. The next seam: `// MARK: - The media-less
  timeline` (`addPlaceholderIfNeeded`) to `CompositionBuilder+Placeholder.swift`.
- `MediaImporter.swift`: audio-sync-2's AS-3 paid a toll before the `syncFeatures` pass landed:
  `ProbeBox` (with its doc) and `hasAlphaChannel` (with its doc), the two members of the file that
  do not await, went verbatim to `MediaImporter+Probe.swift` (which gained `import CoreMedia`),
  each losing only `private` — a pure move, typechecked alone (0 errors, the 4 baseline warnings)
  before any other edit. `wc -l app/Sources/MediaImporter.swift`: 596 before, 567 after;
  `MediaImporter+Probe.swift` 348 → 378. The next seam: a pass's await-free body out to its `+`
  file, `writeSpeech`'s precedent (what is left here awaits). The HDR road map's H-0 paid that
  seam before H-1's peak read: inside `thumbnails`, the image branch's body and the closing
  publication (the marker under `CacheLedger.shared.publish` and the last post, with its
  comment as the doc) went to `MediaImporter+Thumbnails.swift` (`import AVFoundation`) as
  `writeImageThumbnail` and `publishThumbnails`, each called from where its lines stood, so
  `defer { reader.finish() }` still runs after the publication; `thumbnails` keeps its own
  `written` and every `await`, and `cache_pass_probe.py`'s six anchors still occur once here.
  A pure move gated alone; nothing widened (every member the moved lines reach was already
  internal). `wc -l app/Sources/MediaImporter.swift`: 599 before, 573 after;
  `MediaImporter+Thumbnails.swift` is 57. The next seam: the frames loop's per-result write
  (the `switch result` body) out to `+Thumbnails`.
  Road map creator-jobs CJ0d's T16 paid that seam re-scoped, a small refactor gated alone and
  NOT line-identical: the `switch result` body could not move whole, since its `guard
  pass?.isCurrent() ?? true else { break frames }` is a labelled break to the `frames:` loop and
  it writes the loop's locals. So only the `.success` arm's tile loop went to `+Thumbnails` as
  `writeTiles(_:requested:lastTime:held:directory:pass:into:) -> Int?` (await-free: `nil` once
  the pass is superseded, else the tiles written, each written index inserted into `written`
  through `inout`; the guard's comment moved with it), and the arm became `guard let count =
  writeTiles(…) else { break frames }; tiles = count`, so the break stays in the loop. The doc
  line naming `ReelCore.swift` as the media story's other half (stale since #190) now names
  `MediaDescriptor.swift`. `cache_pass_probe.py`'s `frame-check-ignored` mutant was re-aimed at
  the helper's `guard pass?.isCurrent() ?? true else { return nil }` in
  `MediaImporter+Thumbnails.swift` (counted 1 there, 0 here), and `--only B0,S1a,S1b` passed
  3/3. `wc -l app/Sources/MediaImporter.swift`: 589 before, 585 after;
  `MediaImporter+Thumbnails.swift` 120 → 140. The next seam: SW-43's four audio passes out to
  `MediaImporter+AudioPasses.swift` (road map creator-jobs SW4a).
- `ExportSheetController.swift`: the HDR road map's H-0 paid a toll before H-3's export range:
  `// MARK: - Commit` through `panelMessage`'s closing brace (lines 514–623 at `0f8c9f5`, and
  the blank line before) moved verbatim into `extension ExportSheetController` in
  `ExportSheetCommit.swift` (`import AppKit`, `import UniformTypeIdentifiers`): `cancelClicked`,
  `exportClicked`, `queueClicked`, `commit(queue:)`, `recipeOptions`, `suggestedName` and
  `panelMessage`. The three `@objc private func` became `@objc func`, because `loadView`'s
  `#selector`s must reach them from the other file; nothing else widened. The type's doc names
  the fourth extension, and `inventory.json`'s `commit` site and `remaining_probe.py`'s 1e
  re-pinned to the new file. A pure move gated alone. `wc -l
  app/Sources/ExportSheetController.swift`: 639 before, 528 after; `ExportSheetCommit.swift` is
  120. The next seam: `// MARK: - Controls` and the `NSTextFieldDelegate` extension out whole to
  `ExportSheetControls.swift`.
- `Playback.swift`: the HDR road map's H-3 paid its named seam before Show SDR Version's
  `recompose()`: `seekFinished()` and `report(_:)` with their docs (and the blank line before)
  moved verbatim to the end of `Playback+Scope.swift`, each losing only `private`; `reported` and
  `refreshWanted` widened from `private` for that file alone (B30's shape); `player` stays
  private. The type's doc and `+Scope`'s name the moved pair. A pure move gated alone. `wc -l
  app/Sources/Playback.swift`: 588 before, 564 after; `Playback+Scope.swift` 35 → 60. The next
  seam: the two composition re-assignments (`setPreviewQuality`, `recompose()`) out to
  `Playback+PreviewQuality.swift` behind an internal read of the player's current item, so
  `player` itself stays private.
- `Playback.swift`: road map "creator-jobs" SW0 paid that seam before the rebuild log's calls:
  `setPreviewQuality` and `recompose()` with their docs, and `showsSDRVersion`, moved verbatim
  to the end of `Playback+PreviewQuality.swift`, reading the new internal
  `currentItem` (`player.currentItem`) where they read `player.currentItem`; `previewQuality`
  lost `private(set)` (the setter is in the other file) and `showsSDRVersion` lost `private`
  (`finishRebuild` still reads it); `player` stays private. The type's doc and `+PreviewQuality`'s
  name the moved pair. A pure move gated alone. `wc -l app/Sources/Playback.swift`: 592 before,
  550 after; `Playback+PreviewQuality.swift` 54 → 100. The next seam: `refreshPausedFrame()` out
  to `Playback+Scope.swift`.
- `Playback.swift`: #568 paid that seam before `shutDown()` and its latch: `refreshPausedFrame()`
  with its doc moved verbatim to the end of `Playback+Scope.swift`, reading `rate` and
  `currentItem` where it read `player.rate` and `player.currentItem`; `player` stays private. The
  type's doc and `+Scope`'s name it. A pure move gated alone. `wc -l app/Sources/Playback.swift`:
  590 before, 548 after; `Playback+Scope.swift` 63 → 106. The next seam: `// MARK: - Transport`
  (`play`, `pause`, `togglePlayPause`, `setRate`) out to a `Playback+Transport.swift` behind an
  internal setter for the player's rate.
- `AppDelegate+Menus.swift`: a submenu builder out (the precedent is
  `AppDelegate+GraphicMenu.swift`). The grading road map's GR1 moved the Clip menu's submenu
  builders (`backgroundMenu`, `transitionMenu`, `motionMenu`, `motionSlotMenu`, `labelMenu`,
  `labelDot`) to `AppDelegate+ClipMenus.swift`, a pure move gated with GR1's other four;
  `backgroundMenu`, `transitionMenu`, `motionMenu`, `labelMenu` and `tagged` lost `private`
  (`motionSlotMenu` and `labelDot` kept it). `wc -l app/Sources/AppDelegate+Menus.swift`: 579
  before, 494 after; `AppDelegate+ClipMenus.swift` is 104. The next seam: the View menu's
  submenus (`trackHeightMenu`, `previewQualityMenu`). Road map "creator-jobs" CJ0c's T5 paid it
  with the menu itself: `viewMenu`, `trackHeightMenu` and `previewQualityMenu` (lines 442–526 at
  `ba535d61`) moved whole to `AppDelegate+ViewMenu.swift` (`import AppKit`), a pure move gated
  alone; `viewMenu` lost `private` because `buildMainMenu()` calls it (the two submenus kept
  it), and the head doc's menu count and toll paragraph were amended to stay true. No
  `inventory.json` site moved. `wc -l app/Sources/AppDelegate+Menus.swift`: 554 before, 471
  after; `AppDelegate+ViewMenu.swift` is 100. The next seam: `clipMenu()` into
  `AppDelegate+ClipMenus.swift` beside its submenus.
- `ReverseRenderer.swift`: precision-2's P2-0 paid its toll before P2-2's 10-bit reverse. It
  moved `// MARK: - Progress` (`ReverseProgressSheetController`) out whole, with `import AppKit`,
  to `ReverseProgressSheetController.swift`, a pure move gated alone; nothing widened, and
  `inventory.json`'s `ensureReversedMedia()` anchor re-pinned to the new file. `wc -l
  app/Sources/ReverseRenderer.swift`: 1311 before, 1120 after;
  `ReverseProgressSheetController.swift` is 192. The next seam: `// MARK: - Where a reversed
  asset lives` and `// MARK: - What the composition is told` (`ReverseCache`,
  `ReverseResolution`, `ReverseStatus`, `ReverseSource`; lines 4–331 at `390bf57`) out whole to
  `ReverseCache.swift`. Issue batch B96 paid that seam before GR-23's log reverse: lines 1–341
  at `58efc68` (the three imports through `ReverseSource`'s closing brace) moved byte for byte
  to `ReverseCache.swift`, a pure move gated alone; nothing widened, and
  `precision_proof.py`'s `reverse-unversioned` mutant re-anchored to the new file. `wc -l
  app/Sources/ReverseRenderer.swift`: 1221 before, 883 after; `ReverseCache.swift` is 341. The
  next seam: the audio helpers (`appendAudioBytes` … `audioSample`) out to
  `ReverseRenderer+Audio.swift`, which widens their `private`. Issue batch B98 paid it before
  #289's full-range read: lines 627–787 at `1fc984d` (`appendAudioBytes`, `// MARK: - Audio`,
  the LPCM settings and `audioFormat`, `audioFrames`, `audioBlocks`, `reversedFrames`,
  `audioSample`) moved byte for byte into `extension ReverseRenderer` in
  `ReverseRenderer+Audio.swift` with `import AVFoundation`, a pure move gated alone; each moved
  `private static` became internal and nothing else changed, and every `log_proof.py` and
  `precision_proof.py` anchor in the file still occurs once. `wc -l
  app/Sources/ReverseRenderer.swift`: 883 before, 721 after; `ReverseRenderer+Audio.swift` is
  165. The next seam, which brings it under the cap: `// MARK: - Reading one slice` (`read`,
  `copyBuffer`, `copyRows`; lines 447–626 after the move) out whole to
  `ReverseRenderer+Read.swift`, widening their `private`, with `precision_proof.py`'s reverse
  mutants whose anchors live there (`reverse-bgra`, `reverse-planar-drop`,
  `reverse-no-attachments`) re-anchored to the new file. Clean-up round 3's batch A paid it
  before #309's encoder-delay shift: lines 463–641 at `9edda55` (`// MARK: - Reading one slice`
  through `copyRows`' closing brace) moved byte for byte into `extension ReverseRenderer` in
  `ReverseRenderer+Read.swift` with `import AVFoundation`, a pure move gated alone; `Frame`,
  `Slice`, `read`, `copyBuffer` and `copyRows` lost `private` and nothing else changed, and
  `precision_proof.py`'s `reverse-bgra`, `reverse-planar-drop` and `reverse-no-attachments`
  anchors moved to `REVERSE_READ`, the new file, where each occurs once. `wc -l
  app/Sources/ReverseRenderer.swift`: 737 before, 557 after; `ReverseRenderer+Read.swift` is
  183. The next seam: `// MARK: - Settings` (`dimensions`, `videoSettings`, `sliceDuration`) out
  to `ReverseRenderer+Settings.swift`.
  Road map creator-jobs CJ0d's T17 paid it: lines 480–572 at `ba535d61` (`// MARK: - Settings`
  through `sliceDuration`'s closing brace) moved byte for byte into `extension ReverseRenderer`
  in `ReverseRenderer+Settings.swift` with `import AVFoundation` and `import VideoToolbox`, at
  their 4-space indent, and the blank lines either side (479, 573) went too; a pure move gated
  alone, diffed empty against HEAD once the three `private static func` lines were normalised.
  `dimensions`, `videoSettings` and `sliceDuration` and the type's `bufferBudget` (which
  `sliceDuration` reads) lost `private`; nothing else changed. `precision_proof.py`'s
  `reverse-main` and `reverse-709-labels` anchors and `log_proof.py`'s `REVERSE_VARIANTS` edits
  on `MAIN10_LINE`, `RATE_LINE` and `PRORES_LINE` moved to `REVERSE_SETTINGS`, the new file,
  where each occurs once (and none in `ReverseRenderer.swift`); `reverse-odd-hevc`, the `X420_*`
  edits, `PRORES_EDIT`, `odd-range-ignored` and `export_offset_proof.py`'s M22/M23 stay on
  `ReverseRenderer.swift`, each once there. `wc -l app/Sources/ReverseRenderer.swift`: 574
  before, 479 after; `ReverseRenderer+Settings.swift` is 98. The next seam: none named; the file
  holds the renderer's job, its write and its backwards walk.
- `LayerRenderers.swift`: clean-up round 3's batch B phase 3 paid its toll before #322's
  gain-map still (spec §11 HD-22). `image(url:media:)` with its doc (lines 177–196 at `189af58`),
  `renderImage` and `renderHDRImage` (466–502) and `deepBitmap` and `hdrBitmap` (528–558) moved
  byte for byte into `extension LayerRenderers` in `LayerRenderersImage.swift` with `import
  AppKit` and `import Metal`, a pure move gated alone; all five live in that one file, so
  nothing widened (`cached`, `bitmap`, `upload` and `maxTextureSide` were already internal and
  stay with the type). Only the header doc's "What stays here…" sentence changed, to name the
  new file. `hdr_proof.py`'s `still-drawn-srgb` anchor and `precision_proof.py`'s three
  `RENDERERS` anchors moved to the new file, where each occurs once and none in the old. `wc -l
  app/Sources/LayerRenderers.swift`: 582 before, 494 after; `LayerRenderersImage.swift` is 105.
  The next seam: the shape group (`renderShape`, `draw`, `cgGradient`, `paint`, `drawLine`,
  `fillHead`) out whole to `LayerRenderersShape.swift`.
- `ScreenRecorder.swift`: at 399 since camera-recording CR3a, whose camera beside the screen
  (the frame watch, the camera take, `launchScreen`) took it from 357, after CR3-0 had moved
  `stop(completion:)` out. The next seam: `captureStarted(_:error:at:)` and `failStart(_:)` out
  whole to `ScreenRecorder+Started.swift`, a pure move gated alone.
  Road map creator-jobs CU0a's U2 paid it: lines 341–398 at `822973cd` (`captureStarted`
  through `failStart`'s closing brace, with `failStart`'s doc) moved byte for byte into
  `extension ScreenRecorder` in `ScreenRecorder+Started.swift` with `import AppKit` and `import
  ScreenCaptureKit`, and the blank line before them (340) went too; a pure move gated alone.
  Nothing widened: neither method reads a `private` member, and `refuse` stays in the class,
  `private`. The header doc's file list names `+Started.swift`. No anchor named the range;
  `recording_probe.py`'s 10f now reads `+Started.swift` among the tool side's `ScreenRecorder*`
  files and finds none of its three tokens there. `wc -l app/Sources/ScreenRecorder.swift`: 399
  before, 341 after; `ScreenRecorder+Started.swift` is 68. No next seam is named.
- `CameraCapture.swift`: at 399 since camera-recording CR2b (the shared session queue, the
  preview layer, `stop(completion:)`), after CR2-0 had moved the warm-up's rule to
  `CameraCapture+WarmUp.swift` (399 → 364). The next seam: `// MARK: - Stopping`
  (`stop(completion:)`, `observe()`) to `CameraCapture+Stopping.swift`, with `private` dropped.
- `RecordingSetup.swift`: at 396 since camera-recording CR3a (381 before the road map; the
  camera's source, choice, format and pane URL grew it). The next seam: `// MARK: - The grants`
  (`RecordingGrant`) to `RecordingGrant.swift`. The System Settings pane URLs are
  `RecordingGrant`'s, so `recording_probe.py`'s 10f, which holds them to `RecordingSetup.swift`,
  is re-aimed in the same move.
  Road map creator-jobs CU0a's U1 paid it, at 398 lines by then: lines 249–398 at `822973cd`
  (`// MARK: - The grants` through `RecordingGrant`'s closing brace) moved byte for byte to
  `RecordingGrant.swift` with `import AVFoundation` and `import AppKit`, and the blank line
  before them (248) went too; a pure move gated alone, nothing widened. The header doc's "and
  the two grants it stands on" became a pointer to `RecordingGrant.swift`, and
  `RecordingSetup+Camera.swift`'s doc names it as the one file a System Settings URL is spelled
  in; its `extension RecordingGrant` is unchanged. `recording_probe.py`'s 10f check
  (`holders == ["RecordingGrant.swift"]`) and the anchors of `ask-every-press`,
  `open-first-press`, `shell-opens`, `mic-denied-asks` and `panes-swapped` moved to the new file,
  where each occurs once and none in `RecordingSetup.swift`; `excludes` stays there, once.
  `wc -l app/Sources/RecordingSetup.swift`: 398 before, 248 after; `RecordingGrant.swift` is
  159. No next seam is named.
- `RecorderPanelController+Rows.swift`: at 395. Road map creator-jobs CU0a's U3 cut it: lines
  271–394 at `822973cd` (`// MARK: - The choice, persisted and restored` through
  `refreshSizeNote`'s closing brace: `currentChoice`, `persistChoices`, `restoreChoices`,
  `refreshSizeNote`) moved byte for byte into `extension RecorderPanelController` in
  `RecorderPanelController+Choices.swift` with the source's three imports, and the blank line
  before them (270) went too; a pure move gated alone, nothing widened. The header docs of
  `+Rows.swift` and `RecorderPanelController.swift` name `+Choices.swift` for the choice. The
  anchors of `camera_recording_probe.py`'s `camera-row-persisted`, `format-unpersisted`,
  `beside-choice-dropped` and `beside-unpersisted`, `audio_ap6c_probe.py`'s M1 and M2 and
  `recording_probe.py`'s `choice-drops-include` and `persist-drops-include` moved to the new
  file, where each occurs once and none in `+Rows.swift`; `sync-while-recording`, 5h's read and
  `hot_plug_source_row` (`rebuildMicrophones`) stay on `+Rows.swift`. `wc -l
  app/Sources/RecorderPanelController+Rows.swift`: 395 before, 270 after;
  `RecorderPanelController+Choices.swift` is 135. No next seam is named.
- `AgentCatalog+Recording.swift`: at 390. Road map creator-jobs CU0a's U4 cut it:
  `record_screen`'s properties literal, its entries at lines 261–386 at `822973cd` (`"seconds"`
  through `"path"`), moved into `AgentCatalog+RecordingArguments.swift` as `extension AgentServer
  { func recordScreenArguments() -> [String: Any] }`, each line dedented by 8 spaces, and the
  enclosing `[` (260) and `], required: ["seconds"]),` (387) became one call,
  `recordScreenArguments(), required: ["seconds"]),`; a pure move gated alone, nothing widened.
  The header doc names the new file. No anchor named the range; the Debug app's
  `agent-catalog.json` parsed equal before and after. `wc -l
  app/Sources/AgentCatalog+Recording.swift`: 390 before, 264 after;
  `AgentCatalog+RecordingArguments.swift` is 141. No next seam is named.
- `AgentCatalog+Properties.swift`: at 410, over the new-module cap, since road map "audio"'s
  patch prose. Road map creator-jobs scheduled the toll for CO2a1; CU3a1 paid it, landing first:
  lines 24–191 at `0210dfe7` (`filterNames` through `videoPatchDescription`'s last line: the video
  patch's clauses and the description they build) moved byte for byte into `extension
  AgentServer` in `AgentCatalog+VideoPatch.swift` with `import Foundation`; a pure move gated
  alone (`make typecheck`, its four baseline warnings), the moved block diffed line-identical
  against the base but for the one widening: `videoPatchDescription` dropped `private`, because
  `propertyTools(clipsDescription:)` stays behind and reads it. `shapeNames` (line 23) stays: it
  is the shape rows'. The header doc names the new file. No anchor named the range. `wc -l
  app/Sources/AgentCatalog+Properties.swift`: 410 before, 244 after; `AgentCatalog+VideoPatch.swift`
  is 180, and takes CU3a1's `cursorClause`. No next seam is named.
- `EditorViewController+Inspector.swift`: at 403, over the new-file 400, since the Clip tab's
  road map. Road map creator-jobs TX2a paid its toll before `inspectorPlayheadMoved()` took the
  Transcript tab's forward: lines 142–370 at `118ebe9a` (`// MARK: - Commands the inspector made
  real` through the blank line before `// MARK: - Validation`: `addActionAtPlayheadCommand`,
  `setTransitionKindCommand`, `presentNoFootageForTransition`, `shiftingOps`,
  `TransitionPlacement` and both `transitionPlacement`s) moved byte for byte into `extension
  EditorViewController` in `EditorViewController+InspectorCommands.swift` with `import AppKit`; a
  pure move gated alone, nothing widened (the two `private` functions are called only from the
  moved block). The validator arm stays behind, and the head doc names the new file.
  `inventory.json`'s `presentNoFootageForTransition` site and its two citations, and
  `tools/proof/README.md`'s row for it, re-pointed to `EditorViewController+InspectorCommands.swift:157`.
  `wc -l app/Sources/EditorViewController+Inspector.swift`: 403 before, 175 after;
  `EditorViewController+InspectorCommands.swift` is 237. No next seam is named.
- `ExportWebMWriter.swift`: at 400, the new-module cap, since codec-export C4, so C5 paid toll
  T2 before taking the alpha row's shape guard, a pure move gated alone (`make typecheck`, its
  four baseline warnings): `// MARK: - The audio pump` (`pumpAudio` and its doc) went whole to
  the new `ExportWebMWriter+Audio.swift` as an `extension ExportWebMWriter`. Its widenings, for
  the extension to reach what stays behind: `range`, `audioReader`, `audioEnd`, `fault`,
  `isStopping`, `stopped(with:)` and `readFailure(of:)` dropped `private`, `audioGain` became
  `private(set) var` and `pumpAudio` is internal. `webm_export_proof.py`'s `no-discard-padding`
  anchor moved to the new file, where it occurs once. `wc -l app/Sources/ExportWebMWriter.swift`:
  400 before, 313 after; `ExportWebMWriter+Audio.swift` is 90. The next seam: `// MARK: -
  Finishing` (`allPumpsLeft`, `fileClosed`, `finishFailed`, `discard`, `report`) to
  `ExportWebMWriter+Finishing.swift`.
- `Controls.swift`: held to the sync rule with Rasterize's copy (`app/CLAUDE.md` "Shared chrome");
  7 of its lines are the SH-2 fork of `drawBar` (#101).
- `ReelOps.swift` is exempt (a table, one row per op). `TimelineView.swift`,
  `PreviewCanvasView.swift`, `EditorViewController.swift` and `AgentServer.swift` are frozen and
  take wiring only. Road map "creator-jobs" CJ0c's T8 gave `AgentServer.swift` its creator-jobs
  seam as wiring (spec §11 CJ-8 (d)): `AgentServer+CreatorJobs.swift` (43 lines) holds
  `creatorHandlers` and `creatorOffMainTools`, and the frozen file merges them by its two lines
  (`withDevHandlers(withCreatorHandlers(productHandlers))` and the `offMainTools` union), its
  tool-table doc sentence naming the seam; `wc -l app/Sources/AgentServer.swift`: 807 before,
  808 after.

## Open items

- A real mouse band pressed from below the lanes. Tracked in #48 ("The marquee from below the
  lanes").
- A person drags a clip and sees no flash to 0 and no jump. Tracked in #48 ("Dragging a clip
  leaves the timeline still").
- Rasterize's `BlockSliderCell.drawBar` still has the SH-2 defect upstream. Tracked in
  kpgalligan/rasterize#335 (moved from #101).
- Pause/Resume live only in a status item that macOS can hide (#98).

## Where to look in the original

- Lines 1–23: the preface, and the list of what D1 deleted.
- Lines 30–1922: the archived file map, one row per file family, holding the measurements behind
  each decision above. Rows, in order: `ReelCore` · `ReelOps`; `MotionProps`; `ProjectDocument`;
  `+NestScope`; the marquee; the reversed mirror; `LayerRenderers`; `CompositionBuilder+…`;
  Playback / Compositor / Exporter (uniforms, blend rules, paused refresh); `MediaImporter` caches
  and the held tail; Captions and Transcriber (pre-W2); frozen files; Inspector pitfalls; Media
  tab; Export sheet and queue; `EditorWindow`; AgentCatalog / AgentServer (pre-D1 readers); Sound;
  SileroVAD and speech; SilenceDetector; Eyedropper and ZoomRegion; FrameWriter; Recording (setup,
  recorder, landing, panel); Preview Quality and the preview window; Rename, Identity, Clipboard,
  ClipLabel; the chrome files.
- Lines 1924–2023: the archived Rules section, superseded by `app/CLAUDE.md` Rules.
- Dated entries: "Three Motion files" (N·1..N·3); "Two frame-rate pair readers" (`fpsPair`, the
  `Int(1e30)` trap); "Three / Six / Nine / Thirteen caption files" (C1's tolls, parts, run and
  chrome, file by file); "Five caption files change role" (W2, `SpeechEngine`); "Three text files
  pay first", "Two sheet files…", "W4b residue" (road map 8); "Sharp chrome" (SH-1/SH-2 and the
  proof adjustments); road map 9 phases 2 / 3a / 3b (inspector moves and roles); `#36` / `#37`
  (the canvas text editor's frame and keys); G1a / G1d (the `ReelCore.swift` toll, the graphics
  wrappers); "The playhead echo" (cause, fix, measurement).

