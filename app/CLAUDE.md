# app/CLAUDE.md — Swift app rules

Applies to everything under `app/`. Build/verification commands and the FFI
lockstep are in the root `CLAUDE.md`; the full design is
`designs/spec/` (§3–4 the UI, §7.4–7.8 the platform side; its `README.md` is
the index). The
long form of each entry below — why each file is the shape it is, and the
traps its history turned up — is `designs/adr/app-file-history.md` (the
full history, every size toll and measurement, is archived; see its
"Original" line); this file is what governs a file now. Files
are listed by family; a file with a header comment of its own carries its
detail there.

## File map

**The core's edge.**
- `ReelCore.swift` — with its `ReelCore+<Area>.swift` files, the only files
  that call `rc_*` (spec §11 CJ-8 (l)); a new wrapper goes in the file of its
  area. `ReelCore.swift` holds `ReelProject`
  (handle + lazily decoded `ProjectSnapshot`; `json`, `snapshot` and
  `planJSON` are memoised PER HANDLE, so keep handles rather than minting
  them; so is `sourceMap(_:)`, `rc_project_source_map` decoded and checked
  once per handle and clip, SR-20), timecode, snapping (export presets/sizes/settings are
  `ExportValues.swift`'s, a pure move, HDR H-1), `ReelSpeed.limits` (the
  core's speed range and audio ceiling, typed as `SpeedLimits` in
  `CoreValues.swift` — no Swift file types a speed bound), `ReelColor` (`rc_normalise_color`, G-25) and `ReelAgentSocket` (below);
  `ReelCore+MediaFiles.swift` holds the media files the core reads or writes —
  `ReelContainer` (`rc_container_*`, a WebM/Matroska file's index, #216-R; `primeAAC`, `hasDisposableAV1` and
  `dropDisposableAV1`, the finished movie files, #216-S), `ReelCube`,
  `ReelHDR10` (`rc_hdr10_peak`, spec §11 HD-6; `av1Peak`, `rc_hdr10_av1_peak`, HD-18;
  `stillPeak`, `rc_hdr10_still_peak`, HD-20), `ReelAV1` and `ReelWebM` (`rc_webm_*`, the
  `av1_webm` writer, spec §11 CX-15) — `ReelCore+Cursor.swift` holds `ReelCursor`
  (`rc_cursor_open`, `rc_cursor_free`: a cursor file's open, which is its check, spec
  §11 CU-9, CU-15; road map creator-jobs CU1a; and `query`, `rc_cursor_query`'s one
  JSON request, CU2, spec §11 CU-25, and the static `query(_:tracks:project:)`, the
  same call over n tracks with a project (`plan_zooms`, CU-70)) — `ReelCore+Framing.swift`
  holds `SpeakerMatch` and `ReelProject.speakerMatch` (`rc_project_speaker_match`, road map
  creator-jobs VR6b, spec §11 VR-65: the face-to-microphone match Make Vertical's sheet
  confirms) — and `ReelCore+Graphics.swift` the graphics engine's
  wrappers (below), with `ReelGraphicPackage` (`rc_graphic_package_write`, G-46; `read`,
  `rc_graphic_package_read`, G-47), `GraphicLibrary.usage()` (`rc_graphic_library_usage`)
  and `GraphicLibrary.imageCache(limit:)` (`rc_graphic_image_cache`, G-39) — both pure moves
  out of `ReelCore.swift` (road map creator-jobs CJ0d, T15); `ReelCore+Filters.swift` holds
  `ReelFilter` (`rc_filter_*`, the written filters' check, spec §11 WF-9, WF-11: `compile`
  throws `FilterRefusal` and nothing else, and `metal()` is the only text of a filter's that
  may be given to Metal), called only by `BundledFilters`, `WrittenFilterPrograms` and
  `WrittenFilterProgram`, on the app's own texts; `ReelCoreError`, `Fps.ffiPair` and `ReelTime`'s
  seconds conversions are `CoreValues.swift`'s (G6 phase 5's toll T2 and speed ramps SR4-0,
  pure moves); the typed patches are `TypedPatches.swift`'s (`VideoPatch`,
  `AudioPatch`, `ClipPatch`, the `ActionPatch` extension; a pure move, B73),
  `TextPatch` (with `case`, `words` and `word_style`) is `TextPatch.swift`'s,
  moved out so it could grow, and `ShapePatch` `ShapePatch.swift`'s (a pure
  move, the toll for `ReelColor`). `VideoPatch.color` is a sparse `ColorPatch`
  (`GradeProps.swift`, which holds `ColorAdjust` (moved out of
  `ProjectSnapshot.swift`, grading-2 G2-0) with its neutrality helpers, and
  `LayerUniforms.apply(tone:)`, and the wheels' `ColorWheel`, `ColorWheels`,
  `ColorWheelPatch`, `ColorWheelsPatch`, `ColorWheelKind` and
  `LayerUniforms.apply(wheels:)` (GR-11)); `VideoPatch.curves` is
  `CurveProps.swift`'s `ColorCurvesPatch`, beside `CurvePoint`,
  `CurveDomain`, `CurveChannel`, `CurveBlend` (a channel blended inside an
  action, spec §11 GR-34; `ColorCurves.blends`, never encoded), `ColorCurves` and
  `LayerUniforms.apply(curves:)` (GR-12, the hue curves GR-32; a
  pure move out of `GradeProps.swift`, grading-4 T4-0); `VideoPatch.qualifier` is
  `QualifierProps.swift`'s `ColorQualifierPatch`, beside `ColorQualifier` (its
  `blur`, `blursSelection` and `selectionSigma`, GR-35), `QualifierUniforms`
  (`blurred`, set only by `drawAdjustment`) and the pick's `QualifierSample`
  (GR-13), so a row writes
  only its own key to every selected clip. `word_style` has ONE
  app-side writer, `CaptionLayout.place` (W-10). `ReelAgentSocket` (road map
  14's MC2) wraps `rc_agent_socket_start` / `_release`: `start` throws the
  core's sentence, `release` is the quit's unlink-if-still-ours with no join;
  `answer(_:)` hands the tool callback's answer back through
  `rc_agent_string_create` (CJ0d's T15c), a plain static because the trampoline
  runs on the core's server thread, so `AgentServer.swift` names no `rc_*`.
  The `dictionary` extensions on the property types are
  `OpDictionaries.swift`'s (below).
  The graphics engine's wrappers are `ReelCore+Graphics.swift`'s: `GraphicLibrary` (`addFont`,
  `addAsset`, `rasterize` (and `rasterize(…, deep: true)`,
  `rc_graphic_rasterize_deep`, spec §11 PR-15: a `GraphicRaster` holding
  `rgba16` and an empty `bgra`, `byteCount` what a budget counts),
  `families()`; frozen by its first compile,
  rasterize or `families()`) and
  `GraphicModule` (`compile`, `describeJSON`, `svg`; it holds its library
  strongly); their values `GraphicDiagnostic` (with `.error`, `.noModule`
  and `.of(_:)`, the one spelling of a diagnostic made from a message, a
  missing module or a thrown error), `GraphicFailure` (what a
  `diag_out` failure throws; `err_out` stays `ReelCoreError`) and
  `GraphicRaster` are `CoreValues.swift`'s, with `GraphicUsage`, the byte
  bridges `withByteBuffer` and `withMutableByteBuffer` (G-46's toll; never
  `UnsafeMutablePointer(mutating:)`), `SpeedLimits` (a pure move,
  clean-up batch 2), `ReelCoreError` and `Fps.ffiPair` (G6 phase 5's toll), and
  `CoreJSON` (`value`, `snapTicks`: `clipState`'s and `snapCandidates`' JSON
  halves, clean-up round 3's toll; `array`, `overrides`, C1's tolls; `ExportSize.list`,
  `ExportSettings.decoded`, `ReelAV1.Config.decoded`, `withNonNullBytes`, codec-export C5's
  toll), and C1's
  fix-pass moves: `ReelAV1.Config` / `.Color` (an extension of
  `ReelCore+MediaFiles.swift`'s `ReelAV1`, whose `rc_av1_*` calls stay there), `GraphicDiagnostic.list(json:)`,
  `GraphicFailure.checkSides`, `SpeedLimits.decoded` and the free `withBytes`.
  `MediaDescriptor`, `MediaOriginal`, `mediaURL(for:)`, `originalURL(for:)`,
  `revealURL(for:)` (the original, else the copy), `cursorURL(for:)` (the
  cursor file: its bookmark when it resolves, else the stored path, existing or
  not), `isTrashed` and
  `bookmarkString(for:)` are `MediaDescriptor.swift`'s: a `media[]` element
  minus its id, and the media-file resolvers; they call no `rc_*`.
  It is also where the op table is read BACK: `ReelOp.coreNames()` over
  `rc_op_names`, and `ReelOp.coreSchemas()` over `rc_op_schemas` — every
  op's ARGUMENTS as JSON Schema, keyed by op name, which
  `AgentCatalog.opTool` prints for all seventy op tools.
  `deinit` frees the Rust allocation. It also holds **the one read of
  `rc_project_apply`'s TWO message channels**, in the header's own order — a
  sentence is a refusal, an error message is invalid input, neither written
  is an identity — answered as the `ReelEdit` below.
- `OpDictionaries.swift` — the `dictionary` extensions on the §5.2
  property types (`CropInsets` … `Gradient`), the model's own key names; a
  pure move out of `ReelCore.swift` (#190, issue batch B52b; road map 14's
  MC2 made the same move as `PropsDictionaries.swift`, and the merge kept
  main's file). With
  `ReelCore.swift` and `ReelOps.swift`, the only files that write an op
  argument. `putNullable` is the one writer of a three-state (`T??`)
  patch key: absent, an explicit null, or the value.
- `ReelOps.swift` — `OpArgs`, `ReelOp` and one typed factory per row of
  `core/src/edit.rs`'s op table, plus a RAW factory beside the typed one at
  each door that takes a CALLER's own object — ELEVEN of them (`setVideoRaw`,
  `setAudioRaw`, `setTextRaw`, `setShapeRaw`, `setClipRaw`,
  `setActionEndRaw`, `addTextClipRaw`, `addShapeClipRaw`, `setCanvasRaw`,
  `addBackgroundRaw`, `addZoomActionRaw`), which takes the
  caller's own object as `Any` — never `[String: Any]`, so a non-object is
  refused by the CORE in the words that name the group — and forwards it;
  there is no untyped op-JSON call site anywhere else. Where only ONE
  argument is the caller's (a colour, a region, a new clip's patch) the typed
  factory DELEGATES to the raw one, mapping its optional explicitly, because
  an `Optional<T>.none` widened to `Any?` is a non-nil `Any` wrapping a nil.
  The typed `setActionEnd` LIFTS every top-level null out of its patch into
  `off` (spec §11 CI-14: a typed `.some(nil)` is a switch turned OFF, kept
  at the end), and a null slot inside `audio.eq` into `audio.eq.<slot>`
  (AU-88), and a null range inside `video.qualifier` into
  `video.qualifier.<range>` (GR-36); `setActionEndRaw`'s nulls stay removals, which is what
  `clearOps` and every agent call send, and it writes `off` only when non-empty and `schema` only when non-nil
  (the agent door fills it for a graphic end from the module's current
  revision, spec §11 G-34).
  `addZoomActionRaw`'s region is `Any` and not `Any?`: an absent key and an
  explicit null are opposite intentions there, and only the tool can tell
  them apart.
  `scope` is a member folded into `json`; `documentLevelNames` MIRRORS
  `scope.rs`'s `refused_inside` (eleven names: its twelve arms but
  `add_adjustment_clip`, sent scoped) so one edit can mix a
  document-level op with scoped ones. A table, with
  `edit.rs`'s size exemption.
- `ReelOpSchema.swift` — what an op TAKES, mirroring what
  `core/src/op_schema.rs` publishes: the `properties` and `required` of one
  op's arguments, which are the two things `AgentServer.tool` takes, and
  `table(from:)`, which reads `rc_op_schemas`' JSON into them (SR4-0's pure
  move out of `ReelCore.swift`, whose `coreSchemas()` keeps the call). Here
  rather than next door for `ReelEdit.swift`'s reason — it names no `rc_*`
  symbol — and `properties` stays `[String: Any]` because a Swift type per
  kind would be another spelling of the table.
- `ReelEdit.swift` — what an op ANSWERS, mirroring `core/src/outcome.rs`:
  `ReelEdit` (`.applied` / `.identity` / `.refused`), `ReelRefusal` (the op
  the core declined and the rule's own sentence, carried verbatim), and the
  fold that applies a LIST — which names no `rc_*` symbol, so it lives here
  and not next door. **Only `.applied` is an undo step**; the other two are
  both "the project did not change" and differ only in what a caller can
  SAY. `.project` is the spelling for a caller that treats a refusal as
  nothing happened (a probe, a live drag), and there is one on
  `ReelEdit?` too for the `try?` probes. In the fold **a refusal does not
  stop the list** — a later op still runs after one, exactly as after an
  identity — and the FIRST refusal is answered only when nothing applied.
- `WrittenFilterGate.swift` — the one refusal between saving a written filter and drawing one (spec
  §11 WF-20): an op whose arguments hold a `custom` entry in a list under `filters`, at any depth, is
  refused before the core sees it. Its one line is the first in `ReelProject.applying(_:)`, the only
  caller of `rc_project_apply`. `isOpen`, the dev-tool builds' `-RCDevWrittenFilters YES` (WF-24), lets
  every op past it, for `filter_files_proof.py`. FE3b's drawing part deletes all three.
- `FilterFiles.swift` · `BundledFilters.swift` · `ProjectDocument+Filters.swift` ·
  `AgentServer+Filters.swift` — a project's written filters as files (spec §11 WF-21, WF-23).
  `FilterFiles` (names no `rc_*`) is one folder's: its names, `bytes`, `adoptedName` (the first of
  `stem`, `stem-2`, … free or holding the same text) and `land`, which **never replaces a file**.
  `BundledFilters` is the app's own texts (`Resources/Filters/`) and `settings(ofText:)`, what one
  declares, checked once and nil for any other text, so no file of a person's is checked on main.
  `+Filters` is the document's side: `filtersFolder` (the package's, else a temporary root, which
  asking fills from the autosaved package, whole or not at all, through `seedUntitledFilters(into:)`; it **throws when that
  fails**, so go through it and never through `untitledFiltersRoot`), `filtersWrapper()`, the save whitelist's, which **throws when the folder is there and cannot be
  read**, so the save fails rather than delete it; `removeUntitledFilters()`,
  from `stopGraphicStore()`; `landFilter`, the ONE creator of `filters/`, which
  takes the package's new date as `cacheDirectory` does; `adoptBundledFilter` and `filterDeclarations`,
  an op's `filters` from the project's own files; and `publishedFilters`, the folder for the compositions,
  nil when it is not on disk, which `publishReverseResolution` publishes (WF-29 (a)). `removeUntitledFilters`
  deletes through `ExportHeldFiles`, since a queued job may still draw from the folder. `AgentServer+Filters` reads the `filter` names of the
  patch a caller sent and nothing else, and answers nil while the gate is shut. Nothing here is watched,
  kept or restored until FE4a, and an unsaved project's root has no store.
- `WrittenFilterTrouble.swift` (spec §11 WF-30) — why a written filter is not drawn, and **the only place those
  words are written**: `clause`, which stands inside a longer sentence, `row`, the inspector's, `frameSentences`,
  `render_frame`'s and Save Frame's, and `exportSentence`. Pure, but for `row(named:in:)`, which asks the cache on
  main and never waits.
- `WrittenFilterPrograms.swift` · `WrittenFilterProgram.swift` — a written filter's program (spec §11
  WF-27, WF-29; neither names an `rc_*`). `filterFirst` (`Compositor+Filters.swift`) draws one, and
  `Exporter+Filters.swift` waits for it. `warmOnce`, from `publishReverseResolution` at the first publish
  with a folder, starts every own text's compile off main.
  `WrittenFilterPrograms` is the cache: only a text byte for byte Frame Job's own is checked and compiled,
  on its one serial queue, **never on main or a compositor's queue**, and kept by SHA-256 and device;
  `state(of:)` never waits and its first ask starts the compile, `wait(for:)` and `wait(named:)` are never
  called on main, and `retrying` alone compiles a `failed` one again;
  `state(named:in:)` reads a file again only when its size or date changed, and `didChange` is posted on
  main once a compile ends. `WrittenFilterProgram` is one filter: `block(for:hlg:)`, its `Settings` bytes
  and whether `amount` skips it, and `encode`, its passes over an input **the whole of which is the
  picture**, every target from the caller's `take`. A pass's pipeline is made for its own target's format,
  `passFormat` or, for the last, `resultFormat` (`rgba16Unorm`, which cuts the result to 0 to 1), so never
  through `MetalRenderer.pipelineDescriptor`. A file with a blur step is `failed` until FE5b.
- `ProjectSnapshot.swift` · `VideoProps.swift` · `ClipSnapshot.swift` ·
  `TrackSnapshot.swift` · `TextProps.swift` · `MotionProps.swift` ·
  `WordProps.swift` · `MediaSnapshot.swift` · `ActionSnapshot.swift` · `ShapeProps.swift` · `CompositionPlan.swift` · `GradeProps.swift` · `CurveProps.swift` · `AudioProps.swift` · `CursorProps.swift` · `CutoutProps.swift` · `CanvasSnapshot.swift` · `FilterProps.swift` — the `Codable`, READ-ONLY mirror
  of spec §5.2 every view draws from. READ-ONLY means never written back as
  is: the stored properties are `var`, so a writer edits a COPY
  (`var s = current(); s.blur = v`) rather than rebuilding one through the
  defaulted memberwise initialiser, which silently drops a field it does not
  spell out; `MotionProps.with(_:)` is motion's per-slot copy (#357). `CompositionPlan.swift` (a pure move out of
  `ProjectSnapshot.swift`, grading GR1) is the plan's Swift side (spec §7.2): `PlanSegment`,
  `PlanRamp`, `PlanTrack`, `PlanInstruction` and `CompositionPlan`; `PlanSpeedRamp.source` is
  its `map` as a `SourceMap`, checked once at decode and not a coding key (SR-20 (c));
  `PlanSegment.path` (the clip alone when absent) and `origin` (nil) read a nested audio
  segment's instance (spec §11 TX-10); `PlanDuck`
  and `ducks` are a speech ducker's own multiplier (format 29, spec §11 AU-113); `PlanGate` and
  `gates` a gated clip's hide-while-silent gate (format 43, spec §11 CO-93). `AudioProps.swift`
  (a pure move out of `ProjectSnapshot.swift`, road map "audio" AP11's toll) holds the audio group:
  `AudioProps`, `DuckProps` and `CompressorProps`, with format 29's `DuckMode`,
  `DuckProps.mode` / `preRoll` / `hold` and `FadeShape` (and the popups' titles), and format
  30's `LimiterProps` (`audio.limiter`, spec §11 AU-21) with its patch body,
  and format 31's `AudioProps.isolation` (AU-50), and format 32's `eq`, `hum` and `channels`
  (`AudioEQProps.swift`, AU-31, AU-33, AU-34), and format 33's `gate` and `deEsser`
  (`AudioDynamicsProps.swift`, AU-43, AU-45), and format 34's `voice`
  (`VoiceProps.swift`, AU-140), and format 37's `leveller`
  (`AudioDynamicsProps.swift`, AU-66);
  `ClipSnapshot.swift`'s `TransitionSnapshot.audioShape` is `plus_3db` when absent, and
  `MediaSnapshot.speech` the media's saved spans. `CursorProps.swift` (format 38, road map
  creator-jobs CU3a1, spec §11 CU-30, CU-39) holds `CursorStyle`, `CursorClicks` (`off` is the
  core's `none`: a case named `none` warns), `CursorProps` (`VideoProps.cursor` and
  `VideoPatch.cursor`; its `dictionary` writes all eight keys, `NSNull` for a nil `hideIdle`),
  `CursorPatch` (all eight keys, the sparse write `VideoPatch.cursorPart` carries — written
  under `cursor` only when `cursor` is nil, never decoded, `cutoutPart`'s shape — so each Cursor
  row writes its own key alone, CU3b, CU4, spec §11 CU-38 (b), CU-40; `clipsOwn` (smoothing,
  hide_idle) and `animatable` (the other six)), with `CursorProps.smoothingSteps`,
  `hideIdleSteps` and `polished`,
  `MediaCursor` (`MediaSnapshot.cursor`, `MediaDescriptor.cursor`, kept by `probeDictionary`) and
  `RecipeCursor` (the recipe layer's `cursor`, `media` and `at` required).
  `CutoutProps.swift` (format 39, road map creator-jobs CO2a1, spec §11 CO-20, CO-21;
  `foreground` and the image arm format 41, CO10a, CO-100, CO-101) holds `CutoutSubject`
  (`person`, `foreground`), `CutoutQuality`, `CutoutBackground`, `CutoutProps` (`VideoProps.cutout` and
  `VideoPatch.cutout`; its `dictionary` writes all five keys), `CutoutPatch` (the sparse
  write `VideoPatch.cutoutPart` carries — written under `cutout` only when `cutout` is nil,
  never decoded — so a Background, Edge or Feather row writes its own key alone, CO3),
  `RecipeCutoutMaskKind` (`media`, and `image`, drawn since CO10b from the
  picture's one mask, CO-107),
  `RecipeCutoutMask` (`kind` and `media` required; `subject` lenient,
  `person` when absent, CO-101) and `RecipeCutout` (the recipe layer's
  `cutout`, `mask` required; `subjectCopy`, CO-51); `RecipeLayer.videoProps` passes no cutout — the recipe's is a draw
  instruction, not the clip's props. `VideoProps.swift` (`VideoProps`),
  `ClipSnapshot.swift` (`ClipSource` with its nested `CodingKeys`, `ClipSnapshot`,
  `TransitionSnapshot`) and `TrackSnapshot.swift` (`TrackSnapshot`) are pure moves out of
  `ProjectSnapshot.swift` (road map creator-jobs CJ0d, T11–T13), and `CanvasSnapshot.swift`
  (`CanvasSnapshot`) is a pure move out of `ProjectSnapshot.swift` (road map stage-3d ST1,
  toll T3). `FilterProps.swift` (a pure move out of `ProjectSnapshot.swift`, filters-engine FE3b)
  holds `FilterKind` and `FilterProps`, in both shapes of a `video.filters` entry since format 49
  (spec §11 WF-16): `FilterKind.custom` is a written filter, in no pop-up and with no shader code
  (`builtIn` is the seven, in the shader's order), and `filter` and `settings` (`FilterSetting`) are
  read and written back whole, since the inspector sends the list whole. `ShapeProps.swift` (a pure
  move out of `ProjectSnapshot.swift`, grading L3) holds the shape group: `StrokeProps`,
  `GradientStop`, `Gradient` and `ShapeProps`. `GradeProps.swift` holds `ColorAdjust` (a pure move out of `ProjectSnapshot.swift`, grading-2 G2-0) beside grading's other value types. `ActionSnapshot.swift` (a pure move out of
  `ProjectSnapshot.swift`, B87) holds `ActionPatch`, `ActionSnapshot` and `ActionGraphicPatch` — an
  end's `graphic.props` and `kinds`, whose `dictionary` sends `props` only. `MediaSnapshot` (a pure move out of
  `ProjectSnapshot.swift`) carries a copy's or an ffmpeg conversion's `original`, and its `name` is
  the one display-name spelling: the original's name when one is recorded. **Its enums decode LENIENTLY**
  — a misspelt kind becomes the first case, a `T??` field a clear — which is
  why a caller-authored object is never decoded through them (below). The
  one exception is `ClipSource`: an unknown `source.kind` THROWS, and
  `ReelProject.snapshot` then falls back to `.empty`, so the WHOLE project
  draws empty with no error. A new source kind in the core is therefore a
  `ClipSource` case in the same phase (road map 10's G2a added `graphic`): no
  agent handler reads a caller-authored OBJECT at all. A scalar enum
  argument is a different thing and several handlers still parse one by name
  (`enumArg` for `add_zoom_action`'s `fit` or an action's `curve`,
  `set_transition`'s `kind` by hand): the
  core refuses those too, and what this rule forbids is decoding a caller's
  object through a lenient type.
  `MotionProps.dictionary` always writes all three keys, `NSNull` for a nil
  slot, because a core patch of `motion` deep-merges — it is the
  APP's writer saying all three slots, not a replace rule, and it is the only
  edge that writes a whole motion. `MotionEdge` also supplies nonpersisted
  zero-duration activity and inactive display/menu titles (E2-27).
  `TextProps.swift` is the text group and `RecipeReveal` (with format version
  9's `textCase` / `words` / `wordStyle`, the recipe's `word` / `wordPop` and,
  since format version 12, `wordGlide` / `wordFill` / `wordDim`), a pure move
  out of `ProjectSnapshot.swift` because a stored property cannot be added
  from an extension. `RecipeReveal` reads and writes its OWN keys — siblings of
  `hash` and `text` in the `text` source — through `init(siblingsOf:)` and
  `encodeSiblings(to:)`, so a new recipe key costs `FrameRecipe.swift`
  nothing; a key spelled other than the snake-case converter spells it
  decodes silently to that key's default (the amount to 1, the rest to nil).
  `ProjectSnapshot+Graphic.swift` mirrors
  `model_graphic.rs`'s `GraphicProps` as `GraphicSnapshot` (`in` is
  `sourceIn`) and `GraphicPropValue` (string, number, bool; anything else
  `.null`), decoded into `ClipSnapshot.graphic`; `props` keys keep the
  module's own spelling (snake-case conversion does not reach a dictionary's
  keys). `WordProps.swift` mirrors `model_words.rs`
  (`TextCase`, `TextWord`, `WordMode`, `ActivePill`, `WordStyle`)
  — `WordStyle.dictionary` writes ALL eight keys (`active_fill` and `pause_dim` since format version 12; `ActivePill.dictionary` writes `glide`), `NSNull` for a nil slot,
  `MotionProps.dictionary`'s rule, because the core deep-merges
  `word_style` — and holds
  what the renderer and the inspector share: `laidContent` (`case` applied —
  every layout and string index is in ITS UTF-16 space, never `content`'s),
  `tokenCount`, `isUntimedPage`, `TextPatch.contentEdit` and
  `InspectorBinding.contentOps` / `ops(textContent:)` — the Content write,
  decided PER CLIP: `words: []` beside the content in one `set_text` only for
  base clips whose count changed, and never `words` in an action end (W-2,
  W-6). It lives there, not in `InspectorPane.swift`, for the size rule.

**The document.**
- `ProjectDocument.swift` (+`DisplayStem`, +`Recording`, +`Selection`, +`SelectedAction`, +`Import`, +`Graphics`, +`GraphicFiles`, +`UndoGroup`, +`CacheSaves`, +`Alerts`, +`Reverse`, +`Derived`, +`Close`, +`OwnMedia`, +`SharedMedia`, +`Trial`, +`MediaFiles`, +`Filters`)
  — NSDocument, `.framejob` package read/write, and the single mutation
  point (see Undo); `+Close` is `releaseOnClose()`, the body of `close()`:
  inside the once-only guard it calls `shutDownForClose()` on each editor in
  the document's weak `editors` table (which `EditorViewController.init`
  joins), then releases the recipe key, the reverse resolution, the ramp
  renders and the graphic store. The table and not `windowControllers`: the
  window's close button removes the window controller before `close()`
  (spec §11 #568). **Nothing a closed document must give back is left to a
  deinit**: AppKit keeps a closed window until another window opens in an
  instance driven in the background; since #592 the window gives its editor
  up when it closes (`EditorWindow.close()`), but what must go at the close
  still goes in `releaseOnClose()`; `applyEdit`'s `.refused` arm beeps and then posts
  `projectDocumentDidRefuse` with the `ReelRefusal` (spec §11 CI-10), which
  the editor forwards to the inspector's refusal strip. Holds the SIX pieces of view state nothing persists —
  playhead, clip selection, in/out range, `selectedMedia`, `nestPath` and
  `selectedAction` — re-clamped by `clampViewState` in that order with the
  scope FIRST, since the selection clamp measures against whatever
  container the scope left. `selectedAction` (spec §11 CI-1) is nil or one
  action of the SINGLE selected clip; `+SelectedAction` holds its queries,
  its one deliberate writer `selectAction(_:)` (which stores nil for an id
  that is not `singleSelectedClip`'s) and the ENTRY rule
  `syncSelectedAction()`, run from `playhead`'s and `selection`'s `didSet`
  against `lastInsideAction`. The clamp re-reads `lastInsideAction` BEFORE
  its last line writes the playhead, so an edit, undo or redo under a
  stationary playhead never enters a span — keep those two lines above
  that write. `nestPath` is a
  PATH of (nest, clip) steps, not a nest id, because two clips can show one
  nest at two starts; `editedProject` is a STORED, memoised `rc_project_scoped`
  handle, and `project` still means the parent for save, export and
  consolidate. `+Selection` is `targetTrack`, the one current track (the earliest selected clip's, the front-most
  of a tie; spec §11 #751), and `selectAfterEdit(_:)`: **a selection set after an edit goes through
  it**, since the edit's own post went out before the selection moved (#769).
  A range is cleared on every scope change: a pair of ticks means
  one thing inside a nest and another to an export. `+UndoGroup`:
  `inUndoGroupIfRegistered` runs a body with an undo group pending, and
  `registerUndo(restoring:actionName:)`'s first statement
  (`openPendingUndoGroup()`) opens it at the body's first registration, at the
  body's level and never while undoing or redoing; a body that registers
  nothing leaves undo and redo untouched (#167); `registerUndo` stays the one
  registrar. `applyEdit(_:_:amending:)` (#272) undoes the step that ended at
  `step` before committing, when `project` is still that handle, so a strip's
  off-knob double-click is one step. `cacheDirectory` calls `packageContentsDidChangeOnDisk()` when it
  creates `cache/` — only if the package's date, read through a fresh `URL`
  before the create, is still `fileModificationDate`, so an outside change made before it is not absorbed — and that method re-reads the date through a fresh
  `URL`, because `fileURL` still holds the date it cached at open (#138).
  `+CacheSaves` is the `save(to:ofType:for:completionHandler:)` override
  every save funnels through, bracketing it with the cache ledger's
  `saveBegan` / `saveEnded` (#115, #169), and, under dev tools only, the
  `write(to:ofType:for:originalContentsURL:)` override that holds a save
  `-RCDevSaveHold <s>` seconds after the package is written and before it is
  swapped in (spec §11 #429), telling `CacheLedgerDev` when that hold begins and ends
  (#552).
  `+Import` is File ▸ Add Media… and every drop into an open project
  (`importMedia`, the probe chain and the one grouped commit), the opening
  read's probe (`probeForOpening`, a cancelled copy as `.userCancelled`), and the Media
  tab's Relink… and the missing-media sheet's body (`relinkMedia(_:)`: each
  file probed through `MediaImporter.probe`, one grouped "Relink Media" edit
  carrying each descriptor as `relink_media`'s `probe`, spec §11 #63, then
  `generateCaches()`; the missing-media sheet's door then alerts each
  unreadable file and each refused sentence (#180) through `present(_:)`).
  `+MissingCopies` re-copies, on open, a WebM/MKV copy that is missing or in
  the Trash from its recorded original (spec §11 #228-O), through
  `MediaImporter.probeBuiltInCopy` (never ffmpeg, never a question); a
  read on main or inside `withoutAsking` (an agent's `open_project`, off
  main since #231) passes no watch; and, after the media re-anchor and
  before the re-copy, `reanchoringCursorFiles` re-points a cursor file found
  again at `<package>/media/<same name>` (spec §11 CU-52). Last,
  `correctingTurnedStills` gives a photo an older build measured on its side
  the size it is shown at (`MediaImporter.stillSize`, spec §11 #741).
  `+OwnMedia` is a package's own footage (spec §11 #743, #742):
  `packageHome` (`fileURL`, else `autosavedContentsFileURL`), the relative
  `media/<name>` `project.json` holds (`packagedProject`,
  `resolvingOwnMedia`), `ownMediaWrapper` for a save in place and
  `cloneOwnMedia` for every other write (`write(to:…)`, in `+CacheSaves`),
  and `packageHomeDidChange`, called by both URL setters, which re-points the
  live handles, publishes the resolutions again and rebuilds the preview.
  Undo restores through `rehomed(_:)`: **a handle kept from before a move
  holds the old paths, so anything that puts one back goes through it.**
  `+SharedMedia` is another project naming that footage: `pastable(_:)`, which
  every reader of a Copy payload calls, and `requireSavedFootage(for:)`, the
  derived door's refusal while the source is an unsaved duplicate.
  `SavedFileLock.swift` is what a save does to a package's files (spec §11
  #831): NSDocument hard-links what did not change, and macOS locks the files
  of the package it keeps as a version, so a linked file goes read-only.
  `unshare` (`ownGraphics(in:)`, once a save is in place, so an edit made
  during it is kept) gives `graphics/` and `filters/` files of their own, which wakes the
  graphic store's watch; `GraphicStore.start()` does
  the same for an older build's package. Both give back the write bits macOS
  notes it took, which from a person's own read-only file is none. **`cache/` and
  `media/` stay linked and read-only: replace a file there whole (a `.partial`
  renamed over it), and call `makeWritable` on a copy before writing in it.**
  `+Alerts` is `present(_:)`: every error the document shows waits in one
  queue (`DocumentAlertQueue`) and shows one alert sheet at a time, each asked
  for a main-queue turn after the last one's `didPresent` or the window's last
  sheet end, and only while no sheet is attached, since AppKit drops an error
  sheet asked for while another is attached (#195, `relink_sheet_probe.py`
  A1–A5); with no window, it is app-modal at once. Its `watchSheets(of:)` also asks
  again, at a sheet's end, for a reversed copy that sheet held up (#734). `+Trial` is
  `tryEdit`: ops tried on the whole document, for a plan made on an open nest's view,
  which cannot see the document's clip and track limits (#791). `+MediaFiles` is
  `mediaURLs()` and `missingMedia` (a pure move, filters-engine FE3b). `+Graphics`
  is the document's side of the package's `graphics/`:
  `startGraphicStore()`, run from `makeWindowControllers()` and seeding an
  untitled document's root from `autosavedContentsFileURL/graphics`, and
  `graphicsWrapper()`, the lazy wrapper the save whitelist carries — for a
  SAVED document it reads `<fileURL>/graphics` itself and never asks the
  store, so a nil store can never drop a saved folder; for an untitled one
  it carries the store's root only when `GraphicStore.holdsContent` (an
  entry, file or directory, that is neither hidden nor the manual) says so
  (spec §11 G-14).
  `startGraphicStore()` also installs the document's compiled set in
  `GraphicRegistry` and observes the store's `.graphicsDidChange`, whose
  handler updates the registry and THEN posts `.projectGraphicsDidChange`
  (object: the document) — never `rescan()` there; `stopGraphicStore()`, from
  `close()`, removes the observer, drops the set, stops the store and removes
  BOTH untitled roots — the graphics root (`removeScratchRoot()`) and
  `temporaryCacheDirectory` (`removeTemporaryCacheDirectory()`); the cache
  root goes at close ONLY, never at the first save, because the timeline and
  any pass in flight still hold its path (G-19 (d)). `startGraphicStore()` also observes the document's own
  `.projectDocumentDidChange` and ends with one `reconcileGraphicNames()`;
  `stopGraphicStore()` removes that observer. `+ConvertedThumbnails`:
  `startCaches()`, from `makeWindowControllers()` in place of
  `generateCaches()`, observes the document's own `.projectDocumentDidChange`
  and starts a cache pass for each media whose converting Camera Log differs
  from the ledger's `lastInput` (spec §11 GR-21); `stopGraphicStore()` removes
  that observation with the rename repair's. `+GraphicFiles` holds the three
  bodies BOTH doors call — `deleteGraphic(named:)` (refused while a clip
  draws the module, naming the clips per container),
  `renameGraphic(named:to:apply:)` (the file, its history, then one
  `set_graphic {name}` per container handed to `apply` as ONE step, moved
  back when `apply` throws or leaves a clip behind, the journal put back as
  it was read before the rename — only when the move back succeeded, so a
  failed one keeps its pair for the repair (G-28 (d)); refused with a nest
  open) and `restoreGraphic(named:revision:)` (which refuses a kept file
  whose bytes are not the revision in its name, G-29 (d)) — each ending its
  file act in one `rescan()`, every throw of its own a `ReelCoreError`; and
  the repair `reconcileGraphicNames()` (spec §11 G-28 (e)): after every
  committed change and once at the store's start, a journalled pair `[a, b]`
  says the app moved the file from `a` to `b`, and when a clip draws `a`,
  with no file and NO kept revision, while `b` has a file and no clip, the
  file is moved back from `b` — one direction only, never from a pair's
  first name to its second (G-28 (e), (f)) — and a file-less name WITH kept
  revisions is left alone even when a crash inside a rename, not a delete,
  left it so (G-28 (f)): it is otherwise a deleted module (G-27 (f)). Never
  call it, or any of the three bodies, from a `.graphicsDidChange` or
  `.projectGraphicsDidChange` observer.
- `MediaImporter.swift` (+`Probe`, +`Speech`, +`Peaks`, +`Color`: the
  Apple Log and Apple Log 2 labels read at probe, spec §11 GR-16, and
  `detectedPQ`, a PQ file's HDR10 peak through `ReelHDR10`, HD-6, and
  `detectedStillPQ`, a PQ still's through `ReelHDR10.stillPeak`, HD-20;
  +`ThumbnailSource`: the converted strip, below, and `oneClip`, which
  the analysis reader's converted arm builds too; +`Thumbnails`: the
  await-free halves of `thumbnails`, the image branch, the publish and `writeTiles`, one landed
  frame's tiles, `nil` once the pass is superseded so the frames loop's labelled break stays in
  `thumbnails`, CJ0d's T16; +`Cursor`: the cursor file at import and relink (road map
  creator-jobs CU3b, spec §11 CU-34, CU-38) — `cursorAttachment(at:to:)` opens the file through
  `ReelCursor` and attaches `{path, bookmark, in_picture}` only to a video with pictures whose
  width × height equal its `movie_size`; `withCursorBeside` is `probeAllowingRewrap`'s direct
  probe's one call (every import door and the recorder's settle probe; silent; never beside a
  rewrapped copy); `relinkProbe(_:current:)` the three probed relinks' rule (Relink…'s
  `relinkNext`, `relink_media`, the re-copy on open: the file beside the new movie, else the
  stored cursor when its file exists and the sizes match, else none); await-free, names no
  `rc_*`) ·
  `MediaPeakBuckets.swift` · `MediaCacheFiles.swift` · `MediaCacheLedger.swift` ·
  `UnreadSound.swift` ·
  `MediaImporter+Loudness.swift` · `LoudnessBlocks.swift` ·
  `MediaCacheLane.swift` ·
  `FFmpegRewrap.swift` (+`Plan`) · `AppSupport.swift` · `DecoderSupport.swift` ·
  `CodecLibraries.swift` (the SVT-AV1 and libvpx link and its `-RCCodecProbe`;
  export rows arrive with road map codec-export's C1) ·
  `ContainerRewrap.swift` (+`Writer`) · `AV1DisposableCopy.swift` · `RewrapProgress.swift` ·
  `RewrapProgressWindowController.swift` — the import funnel and the per-media caches (`thumbs/`, `peaks/`,
  `loudness/`, `sync/`, `speech/`) inside the package. `DecoderSupport.swift` (await-free) is the
  per-process opt-in to macOS's supplemental VP9 and AV1 decoders (`enable()`:
  `main.swift`, `generateCaches`, `CompositionBuilder.firstTrack`, the harness
  and the formats probe), the import's one-frame decode (`decodesFirstFrame`,
  refusing only for `refusingErrorCodes`, -11833 and -11855) and the codec
  refusal sentence (`refusal`), spec §11 #216. `ContainerRewrap.swift`
  (+`ContainerRewrapWriter.swift`, both await-free) opens a WebM or Matroska
  file with no question (spec §11 #216-R): the core indexes it through
  `ReelContainer`, the first video and audio streams are copied unchanged by
  `AVAssetWriter` into `Rewrapped/` under `FFmpegRewrap.destination(for:)`'s
  digest name, the movie's timescale the least common multiple of 600 and
  the tracks' timescales (`ContainerRewrapWriter.movieTimeScale`, spec §11
  #232), an SDR copy labelled from its Colour element or else a VP9 keyframe's
  `stream_matrix` (`ContainerRewrapWriter.sdrLabels`, spec §11 CX-16 (10)), the free space is checked first, #216's codecs are refused
  before the copy, and a codec the copy does not carry (`.unsupported`) alone
  falls through to the opt-in ffmpeg step. An AAC track whose first packet
  is before 0 (a Matroska `CodecDelay`) is written from 0, and the core then sets its edit and
  `roll` group (`ReelContainer.primeAAC`, spec §11 #216-R as amended 2026-12-19).
  `AV1DisposableCopy.swift` (await-free): a movie the direct probe opens whose AV1 `sdtp` calls a
  sample disposable (`ReelContainer.hasDisposableAV1`) is imported as a clone into `Rewrapped/`
  under the digest name with that box renamed `free` (`dropDisposableAV1`), the free space
  checked only across volumes, no progress window; `probeAllowingRewrap` asks it after the
  direct probe, and `probeBuiltInCopy` and the re-copy on open take it for a non-Matroska
  original (spec §11 #216-S). `RewrapProgress.swift` +
  `RewrapProgressWindowController.swift`: a click door's copy reports to a
  non-modal window shown after 1 s, which never takes the keyboard from a
  Frame Job window, and Cancel removes the partial copy (spec §11 #228-P). A
  tool call passes no watch.
  `MediaCacheLane.swift` (await-free) is `MediaImporter.CacheLane`, the cache
  lane: every pass's peaks, loudness, sync and speech decodes run on it, at
  most two at a time, first in first out, on a queue of its own and never on
  the Swift cooperative pool, where synchronous reads would stop every
  `AVAssetReader` in the process (spec §11 #367). It also holds
  `MediaImporter.readQueue`, the concurrent `.userInitiated` queue that
  `MediaImporter.offPool` runs the import probe's PQ sample read and
  first-frame decode and a converted strip's one-clip build on, off the
  cooperative pool (spec §11 #367, #369). `ReaderPool.swift` (await-free) is
  the rule's witness: whether a thread is on the cooperative pool, and the
  read sites a probe records (`cache_lane_probe.swift` R0–R2).
  `async`/`await` is confined to `MediaImporter.swift`; the await-free halves
  are the `+` files, `MediaPeakBuckets`, `LoudnessBlocks`, `MediaCacheFiles`,
  `MediaCacheLedger` and `MediaCacheLane`. A cache is CURRENT when its
  `complete.json` marker matches `CacheStamp` (the source's size and
  modification second plus the constants that size the cache — no path, so a
  moved or consolidated package keeps its caches); the marker is written
  LAST and only for a strip the pass can vouch for. A strip of a media whose
  Camera Log converts, or whose track is HLG or PQ, is drawn through a
  one-clip composition and step 0 (`MediaImporter+ThumbnailSource.swift`,
  await-free: `ThumbnailInput`, `ThumbnailReader`, `ConvertedThumbsStamp`),
  its marker the converted stamp (the source stamp plus the curve and gamut,
  or the LUT's path, size and second, or the HDR transfer, and `fullRange`
  for a full-range S-Log3 or V-Log source (GR-23)); an HLG- or PQ-labelled
  still, or a PQ still with a peak, draws its one tile the same way
  (`stillReader`, spec §11 HD-21, its marker the transfer or the peak, its
  label read before the head check). Every other
  strip's marker is the flat `CacheStamp`; the ledger starts a new generation for a
  changed Camera Log input as for another file (spec §11 GR-21). Peaks alone
  wrap the unchanged source stamp in `PeaksStamp` version 2 (SY-42) and require a
  complete selected-track decode, valid PCM coverage and a usable
  record-sized Float32 payload; legacy or malformed peaks are unavailable until rebuilt.
  A stale cache is deleted
  first and a withdrawn peaks `.bin` is POSTED at once, and a media with no
  audio withdraws its peaks and voice files the same way (#180); passes for one file
  run one at a time in call order through `CacheLedger`
  (`MediaCacheLedger.swift`, an `NSCondition`, not an actor); a pass asked for
  another file cancels the earlier ones, which write nothing more and are
  waited for at most 30 s; no marker, waveform or voice file is written while
  a save of the package is in flight (`ProjectDocument+CacheSaves.swift`
  announces every save, which stops counting 120 s after it began), and a save
  waits for one being written; a failed waveform pass is retried in the
  session after 2 s and 10 s, and a retry that publishes also runs the sync
  features and speech passes once. When the last cannot read a file it found,
  `CacheLedger.giveUp` remembers the media until it is asked for again, and whatever
  would say to try again in a moment, or wait, asks `UnreadSound`
  (`UnreadSound.swift`) first; a package that moved asks for its caches again
  (`packageHomeDidChange`, spec §11 #736). The cache order is thumbnails → peaks →
  sync features (`cache/sync/<id>.bin` and the 8 kHz `<id>.pcm`,
  `MediaImporter+SyncFeatures.swift`, version 4: decoded at the file's own
  rate through `speechReader(…, sampleRate: nil)` and brought to 8 kHz by
  `SyncResampler`, so two passes write the same
  bytes, SY-34; a file under one frame publishes an empty `.bin`, SY-31; an
  MP3 read past its tag's encoder delay, SY-38) →
  speech.
  `MediaImporter+Loudness.swift` (await-free, spec §11 AU-10) is the loudness
  cache's marker (`LoudnessStamp`, `loudnessVersion` 2 since AU-63, kept by
  AU-164), URLs, load, clear, head check (`loudnessPassNeeded`), reader
  (`writeLoudness`: the file's own rate, a file of more than two channels
  read again as two) and one publication (`finishLoudness`, a `loudness`
  post); `LoudnessBlocks.swift` is the loaded cache (`MediaLoudness`) and the
  10 ms accumulator fed beside a `PeakBuckets` that validates, places and
  covers for it (`KWeighting` is `Loudness.swift`'s).
  `MediaImporter.loudness` runs after `peaks` and before `syncFeatures`; the
  in-session retry runs while either published nothing.
  `thumbnails` holds a
  video track's last frame past its end, from the track's last SAMPLE's time.
  `FFmpegRewrap+Plan.swift` (a pure move, issue batch B80) holds the plan,
  the command and the frame check; neither file imports AVFoundation. A
  conversion records the file it was made from as the descriptor's
  `original` (`MediaImporter.probeConverted`, spec §11 #233), as the
  built-in copy does; the re-copy on open stays the built-in copy's alone.
  A VP9 Profile 0 or 2 stream with a frame rate is COPIED, not re-encoded
  (spec §11 #227): into an MP4-format file under the `.mov` digest name,
  snapped to its frame rate (`-bsf:v setts=time_base=D/N:prescale=1`) and
  kept only when every frame is on that grid (`keepsFrameGrid`, ffprobe's
  packet times read from the `.partial.mov` before `convert` moves it into
  place); a copy that ffmpeg fails, that fails the check or that will not
  open is re-encoded once (`assist(_:mayAsk:planned:reencodingVP9:)` with
  `reencodingVP9: true`, from `probeConverted`, which hands it the first
  attempt's plan and makes no second call for a plan that copied no VP9),
  under the same policy; a re-encode this process made and kept is answered
  rather than discarded (`isKeptReencode`, `noteReencode`, under the
  conversion lock), and a conversion that will not probe is discarded only
  while it is still the file that was probed (`discard(_:ifStill:)`).
  `FFmpegRewrap+Plan.swift` also holds the step's named bounds and their
  sum `longestAssist`, from which `AgentServer.probeCeiling`
  (`import_media`'s and `relink_media`'s wait) is built, and the pure
  `onFrameGrid` the frame check calls.
  `FFmpegRewrap` is opt-in (`-RCFFmpegImport always`), and `assist`'s
  `mayAsk` is the CALLER's (spec §11 MC-5): `MediaImporter.probe` requires
  it, every click path passes `true`, a tool call's import passes `false`
  (`import_media`, `relink_media`, `record_screen` through
  `ScreenRecorder.start`), and `open_project` runs its synchronous
  `makeDocument` inside `MediaImporter.withoutAsking`, a thread-scoped key
  `probeBlocking` and the re-copy on open read (`isWithoutAsking`), on the
  lane's thread since #231 — never process-wide state, so a person's own
  import still asks while a call runs. It runs `Process` on a
  serial queue, and writes conversions under `AppSupport` — the ONE spelling
  of `~/Library/Application Support/Frame Job/` — never in the package.
  `AppSupport.ensureDirectory` is the ONE creator of that folder and of any
  folder under it: `0700` at each level it makes, an existing folder left
  alone (#108).
- `MediaFolder.swift`: a folder handed to an import door (spec §11 #497):
  `isFolder`, `isMedia`, `list` (the media files directly inside, in Finder
  order; hidden files left out; every other visible item named as skipped)
  and `expand`. `ProjectDocument.importMedia` and
  `AgentServer+MediaFolder.swift` (`import_media` on a folder) share it.
- `StageProps.swift` · `StageLookProps.swift` · `FrameRecipe+Stage.swift` ·
  `StagePipelines.swift` · `StageDepthPipelines.swift` · `StageBloomPipelines.swift` ·
  `StageSurfaces.swift` · `Compositor+Stage.swift` · `Compositor+StageDepth.swift` ·
  `Compositor+StageBloom.swift` · `VideoPane+StageCamera.swift` · `VideoPane+StageLook.swift` ·
  `EditorViewController+Stage.swift` · `EditorViewController+StageAim.swift` ·
  `StageAimView.swift` · `CanvasLayerBox+Outline.swift` — Film in 3D (formats 45–47, road map
  "stage-3d" ST2, ST3, ST4, ST5, ST6, ST7, spec §11 ST-5, ST-7, ST-8, ST-10, ST-11, ST-12, ST-13,
  ST-15). Rust decides
  the camera and the look's numbers; nothing here computes one, and the lens or the pinhole is chosen by `aperture > 0`, or, under
  `accumulated`, more than one camera listed (ST5's sub-frame cameras).
  `StageProps.swift` the read-only mirror of `video.stage` (`StagePoint`, `StageDepth`,
  `StageProps` with `focus`, `fNumber` and `dof`, lenient with the core's defaults;
  `VideoProps.stage`), `StagePatch` (the sparse write `VideoPatch.stage` carries, a `T??`:
  `.some(nil)` writes null, an empty patch writes `{}`, on at the defaults; its `focus` a
  `StageFocusPatch`, `.follows` writing null; `animatable` the patch less `dof`) and `ClipSnapshot.canBeFilmed` (not an adjustment clip; a nest clip is filmed
  as one card); `StagePatch.look` (format 47) carries the 3D Look section's keys at the
  stage's own level. `StageLookProps.swift` the look's mirror (`StageLightProps`,
  `StageBloomProps`, the look's ranges on `StageProps`) and `StageLookPatch` (sparse, `defaults`
  Reset's, encoded into the stage patch's own container). `FrameRecipe+Stage.swift` the recipe's
  `stages` (`RecipeStage` with its
  `transition` and `dissolves`, `RecipeStageFrame`, `RecipeStageCamera` with a sub-frame
  camera's optional `focal`, `aperture` and `frame`; `FrameRecipe.stages`,
  `RecipeLayer.stage`; `aperture` and `dof`; `look`, a `RecipeStageLook` of `RecipeStageLight`
  and `RecipeStageBloom`, lenient to no look). `StagePipelines.swift` the
  per-frame object on `MetalRenderer` (`stage`, guarded in its init): the decode, film and
  composite pipelines on `framejob_shadow_vertex` — all three fragments in `Compositor.metal`,
  because every probe's `default.metallib` is that file alone — the uniform mirrors (the film's
  push or slide offset and wipe, the decode's brightness, `StageLightUniforms` at the film and
  lens passes' `buffer(2)`, the composite's fade, bloom, threshold, gain and shoulder), `bloom`
  (`StageBloomPipelines.swift`: `StageBloomUniforms` and bloom's threshold, down and up
  pipelines), the
  trilinear sampler (anisotropy 16, clamp to zero), `depth` (`StageDepthPipelines.swift`:
  `StageLensUniforms` and depth of field's five pipelines — lens samples into `rgba32Float` at
  the encoder's blend colour, resolve, tiles and dilate into `r16Float`, gather — so
  `MetalRenderer.swift` takes no line), the frame's levels by id (`beginFrame`, from
  `encodeMattes`' first line) and `StageError`. `StageSurfaces.swift` the pool keyed by size,
  pixel format (working format unless a depth pass asks) and mips, render target and shader
  read/write, released after `MattePool.keepFrames` untaken frames. `Compositor+Stage.swift` `encodeStage` — `encodeLayers`
  sends the contiguous run of layers whose `stage[filmed]` names one level there once the
  dissolve depth has passed the level's `dissolves` (ST-8 as amended at ST3): the level's
  coverage (`MatteCoverage.texture(cut:)`; the level's cut joins `MattePlan`), the run drawn by
  `encodeLayers` one stage depth deeper over `cardCanvas` (the level's size with the pass's
  background, range and blending) on a surface of the container's size at the pass's scale
  (× `surface`, long edge ≤ 8,192), so a level inside it is filmed onto it and a dissolve inside
  it mixed on it, decoded into a mipmapped twin in light over reference white, filmed into a
  target the pass's size (a push or slide's offset, a wipe's edge in the container's box) — by the
  pinhole, or through the lens when the level's `aperture` is above 0 or, accumulated, it lists
  sub-frame cameras, one `filmUniforms(_:camera:…)` block per camera
  (`Compositor+StageDepth.swift`: `stageSamples`, ST-10's N; `stageShutterSamples`, the count
  over C cameras; `stageLensPoint`; `encodeStageDepth`, accumulated — sample i from camera
  i mod C, its focus and aperture — or gathered, every target from `stage.surfaces`), each
  sample lit by the light block (`lightUniforms`; `stageSheen` in the shader) — bloomed when
  `look.bloom.strength` is above 0 (`Compositor+StageBloom.swift`: `stageBloomLevels`,
  `encodeStageBloom`, the threshold, half-size chain and tent up to B) — composited with bloom,
  the gain, the shoulder and the level's opacity, blend, cut and fade, bloom's spill added over
  what is behind inside the level's own clip rectangle and wipe (`filmUniforms(level, camera:
  nil, …)` at the composite's `buffer(1)`) — and `takeScratch(like:)` /
  `giveScratch`, the matte pool's composite at the pool's size, a `StageSurfaces` texture
  otherwise, which `drawBlurred` and a routed dissolve's halves also take their targets from.
  `VideoPane+StageCamera.swift` the 3D Camera section (`video.stage_camera`), registered in
  `ClipPane.makeSections()` directly after Transform when `allStageable`: Film in 3D (one base
  `set_video` step "Film in 3D"; `structural(video:for:)` sends a null stage, or any write to a
  clip with no base stage, to the base; it reads and turns on the selection less any clip put
  behind a subject, as the menu item does, and is disabled with none) and the camera rows
  through `ops(video:)`, enabled when every clip has a base stage, then the lens rows (ST4):
  Focus (Follows Target, Point — Point keys the evaluated target), Focus X and Y, f-number and
  Depth of Field; `structural(video:for:)` sends `stage.dof` to the base whatever is selected,
  and turns Follows Target over a base focus point into the shown target as a point; the
  section's note (`stageCameraNote`, ST5) under Gathered with Motion Blur on.
  `VideoPane+StageLook.swift` the 3D Look section (`video.stage_look`, ST6), registered directly
  after it under the same `allStageable`: the light (around, height, softness, strength, colour),
  Brightness, Bloom, Threshold, Exposure (EV) and Shoulder, each a sparse `StagePatch(look:)`
  through one gate that answers no ops unless `allFilmed` (the camera section's, no longer
  private), so a row, a row's default and Reset write nothing on a clip with no base stage.
  `EditorViewController+Stage.swift` Clip ▸ Film in 3D (after Remove
  Background, no key) and `validateStageAction`, one chain line in the frozen
  `EditorViewController.swift`, which answers Aim 3D Camera too (`canAimStageCamera`).
  `EditorViewController+StageAim.swift` (ST7, ST-15 as amended at ST7 (e), (f)) Clip ▸ Aim 3D
  Camera (after Film in 3D, no key) and the 3D Camera section's Aim on Canvas: the mode armed
  through `armCanvasMode` for one selected clip with a base stage drawing at the playhead on an
  unlocked track (`stageAim`, found by kind); `syncStageAim`, last in `refreshCanvas` and in
  `canvasPlayheadMoved` (every playback tick and scrub — it returns before any box read with no
  aim or region mode armed), ends the aim when its clip is no longer its target and a region
  mode whose clip's box is filmed; `stageAimCommitted` and `stageFocusPicked` (`commitZoom`'s
  guard, then one `add_camera_action` each, "Aim 3D Camera" or "Set 3D Focus", the region
  centre-origin, then `selectAddedAction`); `refusesFilmedRegion` and `filmedRegionSentence`,
  Zoom to Region's and Place on Canvas's refusal on a filmed box (one line each in
  `EditorViewController+ZoomRegion.swift`). `StageAimView.swift` the mode's overlay: its own
  drag (a band of at least `ZoomRegionSession.minBand` each way, ⇧ fill read at every step),
  an ⌥-press for the focus, the band and `resolvedFrame` (a preview of `share × canvas`) drawn
  in the region mode's inks. `CanvasLayerBox+Outline.swift` a filmed box on its card (ST-15 as
  amended at ST7 (d)): `CardProjection`, the closed-form square-to-quad map from a container's
  rectangle to its level's `outline` (nil for a degenerate quad; a point nil when its divisor
  is not above 1e-9), `RecipeStage.projection`, `FrameRecipe.outerStage(of:)` and
  `innerStage(of:)` (a layer's `stage` first and last ids), `CanvasLayerBox.containerCorners`
  (the flat corners moved by `size ÷ 2 − canvas.center`), `canvasQuadContains` and
  `PreviewCanvasView.filmedRefusal(clip:)`, which `CanvasEditTarget.refusesHeld` asks first, so
  a drag on a filmed box is refused on its first tick while the nudge still writes. `CanvasEditTarget.held(by:cutoutBase:)` keeps a non-null `stage`'s
  `animatable` keys only when the cut's end names it, nothing when none is left; `AgentCatalog+VideoPatch.swift`'s `stageClause` is the MCP
  mirror (the handler sends the patch to the core unread).
- `AnalysisStamp.swift` · `AnalysisStore.swift` · `AnalysisLane.swift` ·
  `AnalysisFrames.swift` · `AnalysisFrames+Picture.swift` · `AnalysisFrames+InputPass.swift` ·
  `AnalysisShots.swift` · `AnalysisMasks.swift` · `AnalysisMasks+Image.swift` ·
  `MaskPack.swift` · `AnalysisVision.swift` · `AnalysisFaces.swift` · `AnalysisFaces+Samples.swift` ·
  `AnalysisSampleJob.swift` · `AnalysisSubjects.swift` · `AnalysisSubjects+Samples.swift` ·
  `FramingAnalysis.swift` ·
  `SoundEvents.swift` · `AnalysisSoundEvents.swift` · `AnalysisClipTimes.swift` ·
  `ProjectDocument+Analysis.swift` · `AgentServer+Analysis.swift` ·
  `AgentServer+AnalysisMasks.swift` · `AgentServer+AnalysisFaces.swift` ·
  `AgentServer+AnalysisSubjects.swift` ·
  `AgentServer+AnalysisSoundEvents.swift` · `AgentCatalog+Analysis.swift` ·
  `AgentServer+AnalysisJob.swift` · `ShotSplit.swift` ·
  `AnalyzingSheetController.swift` ·
  `EditorViewController+ShotSplit.swift` · `ProjectDocument+Masks.swift` ·
  `CutoutWants.swift` · `EditorViewController+Cutout.swift` ·
  `CutoutStatus.swift` · `CutoutStatus+Memo.swift` · `VideoPane+Cutout.swift` ·
  `AgentServer+Cutout.swift` · `AgentCatalog+Cutout.swift` —
  on-device analysis of the media (road map creator-jobs CJ2a, spec §11
  CJ-20…CJ-29): a cache made on demand in `cache/analysis/<kind>/`, never at
  import, never project state, never read by the plan or the recipe.
  `AnalysisLane` is the process-wide analysis lane, the analysis twin of
  `MediaCacheLane.swift`'s rule: owners want requests (`want` replaces, an
  unwanted job is cancelled, an owner whose `alive()` is false is dropped at
  the next 50 ms poll, `settled` runs on main), a `.utility` picture queue
  of `pictureWidth` (1, CJ-S3) and a serial sound queue, never the
  cooperative pool and never `MediaCacheLane`; a job takes no `CachePass`
  and writes only through `AnalysisStore.publish` or `publishFile` — a lock
  per (cache, kind, media) inside `CacheLedger.publish(in:for: nil, as:)`,
  re-reading and merging what is on disk — so an import pass and a job never
  cancel or wait on each other, and nothing in a publish waits on main. A
  stamp is compared field by field (`AnalysisStamp.matches`).
  `AnalysisFrames` reads direct (turned upright) or converted through
  `MediaImporter.oneClip` and step 0 when a `ThumbnailInput` exists, its
  pre-roll two DECODED frames. Its callback gets a `LazyAnalysisPicture`
  (`AnalysisFrames+Picture.swift`, beside `Upright` and `halfToBGRA`): the
  picture is turned upright, rounded or converted only when the kind asks
  (#437). A job that is cancelled publishes what it had decided before it
  ends, merging only into a cache of its own stamp
  (`AnalysisStore.publishCancelled`, CJ-21 as amended by #435).
  The `masks` kind (road map creator-jobs CO1, spec §11 CO-10…CO-14):
  `AnalysisMasks` makes a fresh person `.balanced` request (revision 1) per
  frame, pinned to the GPU, and refuses one that reads back another device.
  It also sets the found flag, reads runs from a pack, and publishes every
  30 s and at a range's end, mid-range only through the last analysed frame
  done. `MaskPack` is `masks.pack`, with LZFSE masks in append order, the
  frame and mask tables and a 40-byte `FJMP` footer holding the size Vision
  answered. It has an append-merge writer (on-disk slots never move, on disk
  wins at an equal pts) and a mapped reader. A kind that writes its own
  `.partial` publishes through `AnalysisStore.publishFile`; the marker keeps
  the on-disk coverage only when the write merged, and a lookup hits only
  when its first payload file is on disk. `AnalysisFrames+InputPass` is
  CO-7's third arm: `AVAssetReaderTrackOutput` and step 0's `InputPass` to
  SDR in a per-read `.shared` target, every frame's own time kept, for
  `masks` on a converting media (`Source.arm`). `AnalysisClipTimes` is a
  clip's played window (a pure move, CO1's toll), and
  `AgentServer+AnalysisMasks` holds the answer's `mask_size`, `frames`,
  `subject_found` and `runs`, never pixels.
  A picture's masks (road map creator-jobs CO10b, spec §11 CO-105):
  `AnalysisMasks+Image` is `runImage`, one mask per image media and subject
  kind — the `masks` kind's person request for `person`, the `foreground`
  kind's `VNGenerateForegroundInstanceMaskRequest` (revision 1, pinned to the
  GPU, refused on another device) for `foreground` — on the picture as
  `LayerRenderers.image` decodes it, one frame `(0, 0, 0)` published covering
  `0...0`; `analysisInput` reads a non-video direct; `get_media_analysis`
  lists and accepts `AnalysisKind.mediaAnalysisKinds`, every kind but
  `foreground`.
  The `faces` kind (road map creator-jobs CJ3, spec §11 CJ-30…CJ-35):
  `AnalysisFaces` reads at long side 720 through the standard arms
  (direct, or converted for a converting media) and, per analysed frame,
  makes a FRESH `VNDetectFaceRectanglesRequest` and a fresh
  `VNDetectFaceLandmarksRequest` (revision 3, `.constellation76Points`),
  each on a fresh handler and pinned to the Neural Engine; a job refuses a
  request that reads back another device. `AnalysisVision` is the device
  enum and `pin` both Vision kinds use (a pure move out of
  `AnalysisMasks`). Its grid is a sample grid, 10 a second
  (`AnalysisKind.grid(of:)`, `AnalysisGrid(samplesPerSecond:duration:)`):
  sample k takes the first kept frame in `[ticks(k), ticks(k) + one
  interval)`, else pts −1; faces are ordered by box centre x then y, with
  no identity. `AnalysisFaces+Samples` is `samples.bin` (`FJFS`): its codec
  and the publish's decode-and-merge write (an undecodable file is written
  fresh). `AgentServer+AnalysisFaces` holds the answer's rows, every float
  rounded to 4 decimals and written as an `NSDecimalNumber` read in
  `en_US_POSIX` (`JSONSerialization` prints a `Double` to 17 significant
  figures), and the cap's refusal.
  The `subjects` kind (road map creator-jobs VR1, spec §11 VR-10…VR-16):
  `AnalysisSubjects` reads as `faces` does and, per analysed frame, makes a
  FRESH `VNDetectHumanRectanglesRequest` (revision 2, `upperBodyOnly` true,
  VR-4 as amended) and a fresh `VNGenerateAttentionBasedSaliencyImageRequest`
  (revision 2, its `salientObjects`), performed together on one fresh handler,
  both pinned to the Neural Engine; a job refuses a request that reads back
  another device. Its grid is its own sample grid at `AnalysisFaces.rate`, so
  every instant is a `faces` one. `AnalysisSampleJob` is the sampled kinds'
  job loop both kinds run (a pure move out of `AnalysisFaces.run`): CJ-33's
  sample rule, the 30 s and range-end publishes, generic over what a frame
  yields. `AnalysisSubjects+Samples` is `samples.bin` (`FJSB`, 20-byte boxes,
  a sample's people then its salient boxes) and its merge write.
  `AgentServer+AnalysisSubjects` holds the answer's rows through
  `answerNumber`. `FramingAnalysis` (names no `rc_*`) is what a VR command
  analyses (VR-12): each video media clip's played window ± 1 s merged per
  media, and the requests kind-major `shots`, `faces`, `subjects`;
  `analysis_job {clips}`, `reframe_clip`'s tool and Clip ▸ Follow Subject…
  want them (`requests(clips:in:project:)`, `project` the call's view, else
  `editedProject`); `qualifies` is `windows`' test, lifted for Follow
  Subject's offer; and every `analysis_job` answer carries
  `lane_queued` (`AnalysisLane.queuedTotal()`, monotonic).
  The `sound_events` kind (road map creator-jobs FC3, spec §11 FC-30…FC-34) is
  the one kind on the sound queue, and a running sound job does not count
  against `pictureWidth`. `AnalysisSoundEvents` decodes each missing range of
  the first audio track through `MediaImporter.speechReader` (16 kHz mono
  float, past an MP3's encoder delay, `window` the range's span plus one hop)
  into one `SNAudioStreamAnalyzer` running `SNClassifySoundRequest`
  `.version1` at FC-30's window and hop. It publishes every 30 s through the
  contiguous answered prefix. `SoundEvents` is pure: the group table
  (`tableVersion` is the kind's version), `windows.bin` (`FJSE`) and its
  merge, and `events(in:covered:grid:for:)`, which places a media's windows on
  a clip through `AnalysisClipTimes` (none for a reversed clip). Its grid is
  `AnalysisGrid(hopTicks:duration:)`, and its stamp's reader is always `raw`.
  `AgentServer+AnalysisSoundEvents` holds the answer's rows.
  `get_media_analysis` and `split_at_shots` (`AgentServer+Analysis.swift`,
  off main) wait holding the agent lane's lock, at most
  `AnalysisLane.callWaitLimit` (60 s). `-RCDevAnalysisHold <s>` and
  `-RCDevAnalysisCanned YES` are dev only, as is the probes'
  `AnalysisLane.devSetProgress`, and `analysis_job`
  (`AgentServer+AnalysisJob.swift`) is the dev tool proofs act through.
  `CacheLedger.publish` takes its writer's name (`as:`, required; the store's is
  `AnalysisStore.ledgerWriter`, `analysis/<kind>/<media>`); under dev tools
  `CacheLedgerDev.swift` counts, per cache folder and writer, the publishes that found a
  save in flight, and `analysis_job` answers the store's as `save_waits` (spec §11 #429,
  #552).
  Clip ▸ Split at Shot Changes (road map creator-jobs CJ2b, CJ-28, CJ-29):
  `ShotSplit` is the planner both doors call — targets, one request per
  media over the union of the played windows, cuts mapped to the canvas
  grid with the edge rule, the ceiling counted with partners on the
  unscoped project before any op, one `split` per cut latest first, tried
  one at a time on the editing container through `SwitchAngle.Trial`
  before anything commits, so a cut the overlap rule refuses refuses the
  whole command (spec §11 #427 (e));
  `AnalyzingSheetController` the generic Analyzing sheet (a row per missed
  media polled from `AnalysisLane.progress(of:)` and `run(of:)`, Stop only
  dismisses, its one owner released in `viewDidDisappear`);
  `EditorViewController+ShotSplit` the menu door, its stale test and
  `validateShotSplitAction`.
  Masks made when a clip asks (road map creator-jobs CO2b, spec §11 CO-22):
  `ensureMasks()` (`ProjectDocument+Masks.swift`, the last line of
  `ensureRampAudio()`, never in a live gesture) wants the analysed ranges
  every plan video segment of a base cut-out clip needs, in `project` and
  with a nest open `editedProject`, under one lane owner per document (a
  main-only table keyed by `recipeKey`; alive while the `RecipeSource` slot
  holds a project), built and wanted on `CutoutWants.queue`;
  `masksDidSettle()` re-reads the package date and wants again.
  `CutoutWants.swift` (names no `rc_*`) is the windows (forward, or mirrored
  about the pivot), the need rule (`⌊lower·rate + 1e-9⌋ … index(of:
  max(lower, upper − 1))`), the keep rule over
  `AnalysisLane.openRequests(kind:cacheDir:)` — every owner's queued and
  running requests: a running one meeting the need kept, a queued one only
  when wholly inside it, an ended one never — the requests (kept plus one
  remainder per media with a miss), a cut picture's one `[0, 1)` window of
  its kind (`imageWindows`, `kind(of:)`, CO-106), and `wants`, the keep rule
  and the requests once per kind (`masks` first), which the document, the
  export and the frame want in one `want`, and the dev log `analysis_job`'s
  `mask_wants` reads. `AnalysisStore.publishFile` posts
  `.analysisDidPublish` (`kind`, `media`, the standardized `cacheDir`) on
  main after each publish; `EditorViewController+Cutout.swift` refreshes the
  paused frame for a `masks` or `foreground` publish in its document's cache
  folder.
  `ProjectDocument.analysisRequest`'s static form (`…need:`, `nonisolated`)
  is what the wants call off main; `analysisInput` is `nonisolated` for it.
  Remove Background in the inspector and the menus (road map creator-jobs
  CO3, spec §11 CO-30, CO-31): `CutoutStatus.swift` (names no `rc_*`) is a
  clip's status — `CutoutState`, `CutoutClipStatus` and the internal
  `Detail` it was read from: its windows over `[project]` (with a nest open,
  `[project, editedProject]`), the needed and stored indices for the
  analysis's stamp (a non-nil stamp memoised per cache folder, media and URL,
  main only; a nil one read again, #438),
  CO-26's subject over the clip's hull, then in order off → no picture →
  ready, no person or — a foreground picture — no subject (`noSubject`,
  before any failure) → failed (no file, no cache
  folder, no stamp, or a `.failed` run of `maskOwner`'s requests meeting the
  clip's needed, uncovered indices) → analysing with `progress`
  `(C_out + f·R_in)/N` over the running request's ranges; it also holds
  `words`, Clip ▸ Remove Background's `canCutOut`, `toggleOps` and
  `menuState`, and `centroid` (any thread). Since CO10b a picture is a
  cut-out clip (`canCutOut`), its frames 1, its `Detail.kind` the kind its
  subject asks. `CutoutStatus+Memo.swift` is the
  Background section's held Status (held through a live gesture and while
  the handles and `ReverseSource` resolution are unchanged) and its 0.5 s
  main-run-loop ticker while analysing or failed, which re-reads only the
  lane's runs and progress and recomputes on a changed run or a `masks`
  publish; a tick that leaves the state's kind refreshes the read-out's whole
  section, its header summary included. `ProjectDocument+Masks.swift`'s
  `maskOwner` (main only) and
  `analyzeMasksNow()` (`ensureMasks()`, then `AnalysisLane.retry(owner:)` on
  `CutoutWants.queue`): `retry` clears a `.failed` or `.cancelled` outcome
  of the owner's requests that are neither running nor queued, and
  reconciles. `AgentServer+Cutout.swift` is `analyze_cutout` (off main: one
  main hop that refuses and calls `analyzeMasksNow()` — pictures answered like
  any cut-out clip since CO10b, CO-103 lifted, `no_subject` their found-false
  state — then
  `CutoutWants.queue.sync {}`, then polls every 0.25 s up to `wait` or Stop,
  re-reading only the clips not yet settled while the document's handles are
  unchanged (`cutoutDetails`), never a timeout refusal; the centroid is read
  off main);
  `AgentCatalog+Cutout.swift` holds its row, spliced in by
  `creatorTools()` after the retime rows, before Text Behind Subject's.
- `BehindSubjectPlan.swift` · `EditorViewController+BehindSubject.swift` ·
  `VideoPane+BehindSubject.swift` · `AgentServer+BehindSubject.swift` ·
  `AgentCatalog+BehindSubject.swift` — Text Behind Subject (road map
  creator-jobs CO5, spec §11 CO-50…CO-55). `BehindSubjectPlan.swift` (names
  no `rc_*`) is the pure planner both doors run — the candidates at a time,
  the pick order, the new "Behind Subject" track's index above the run of
  matte tracks in front of the clip's track, min(4 s, the rest), three or
  four ops, the four refusal sentences (a video file or a picture since
  CO10b, CO-108; a clip `filmed(in:)` the recipe at the time, #752),
  `isCutBySubject` and `isBehindFilmed`, the section's other note.
  `EditorViewController+BehindSubject.swift` is Insert ▸ Text Behind Subject
  (`applyEdit`, then `selectClips(addedSince:)`), with its validator arm
  `validateBehindSubjectAction` one line in the frozen file after
  `validateCutoutAction` (on for a filmed clip too, which choosing it says). `VideoPane+BehindSubject.swift` is the Behind
  Subject section, registered after Transform when `allBehindable`
  (`structureSignature` carries `behind`). `AgentServer+BehindSubject.swift`
  is `text_behind_subject` (main thread, `performGroupedEdit`, the selection
  untouched), and `AgentCatalog+BehindSubject.swift` holds its row, spliced
  in last by `creatorTools()`, after `analyze_cutout`. `VideoProps.behindSubject`,
  `VideoPatch.behindSubject` and `RecipeCutout.subjectCopy` mirror the core.
  `CompositorEffects.prepare` draws a subject copy only with its mask drawn
  and looks up no partner for it (CO-51).
- `ProjectDocument+Derived.swift` · `DerivedCarry.swift` ·
  `EditorViewController+NewFromRange.swift` · `AgentServer+Derived.swift` ·
  `AgentCatalog+Derived.swift` — File ▸ New Project from Range… and the
  derived document VR3 and FC8a build on (road map creator-jobs CJ5b, spec
  §11 CJ-51, CJ-52). `ProjectDocument.derived(from:handle:range:path:display:name:)`
  is the door. It applies `keep_range` purely to a handle (the source never
  changes) and writes `project.json` into `path` or a `<UUID>-derived`
  staging folder. It then opens the document, saved or untitled and dirty
  with no undo step, and carries every filter file first, so its window's one
  publish has them (WF-29 (a)), then the caches inside the SOURCE's
  `saveBegan`/`saveEnded` bracket. Only after that does it call
  `makeWindowControllers()`, so no cache pass starts. The graphics follow
  through the started store, then the window. A throw closes the document
  and removes the package it wrote. `DerivedCarry` says which cache paths
  the kept media own (CJ-51 (b)). It does the `COPYFILE_CLONE` copy and its
  `Report`, gives the drawn module names, and carries the modules, fonts and
  assets, and every filter file (`carryFilters`, WF-23 (e), which throws when the folder cannot be read). `EditorViewController+NewFromRange` holds the command and
  `validateNewFromRangeAction` (an In–Out range, no nest, no sheet), with a
  refusal at the inspector's foot as `keep_range`. `AgentServer+Derived` is
  `new_project_from_range`, off main with one main hop;
  `-RCDevDerivedHidden` (dev only) makes it pass `display: false`.
  `AgentCatalog+Derived` holds its row.
- `RetimeSheetController.swift` · `EditorViewController+Retime.swift` ·
  `AgentServer+Retime.swift` · `AgentCatalog+Retime.swift` — Clip ▸ Retime
  Range… and `retime_range` (road map creator-jobs CU9a, spec §11 CU-90).
  - The sheet: Rate (×2 to start, `SpeedRateControls`) and Preserve pitch
    (the first media clip on an unlocked track overlapping the range, on
    when none).
  - Apply at ×1 closes the sheet. Otherwise it sends one `retime_range`
    through `SpeedAudioDrop.commit`, always with `keep_pitch`.
    `-RCDevRetimeAccept YES` (dev only) presses Apply.
  - The action and `validateRetimeAction` need an In–Out range and no
    sheet, and are allowed inside a nest.
  - The tool writes its own tail, not `editResult`'s. The crossing is read
    on the baseline before the edit, then `created`, the landing and the
    summary. Its catalog row is spliced in by `creatorTools()`.
- `AutoZoom.swift` · `AutoZoomSheetController.swift` ·
  `EditorViewController+AutoZoom.swift` · `AgentServer+AutoZoom.swift` ·
  `AgentCatalog+AutoZoom.swift` — Clip ▸ Auto Zoom… and `auto_zoom` (road map
  creator-jobs CU7, spec §11 CU-70…CU-76). `AutoZoom` (names no `rc_*`) is the
  planner both doors call:
  - `AutoZoomSettings` and its keys (`FrameJobAutoZoomZoom`, `…Lead`, `…Stay`,
    `…Follow`, `…Replace`, and `…MotionBlur`, a Bool: on is `motionBlurShutter`, the
    owner's 0.5, spec §11 CU-118 (d)). They are read through `double`/`bool(forKey:)`, so
    a launch argument counts. `remember(changedFrom:)` writes only the changed
    keys, and typing never.
  - `cursorFiles`, `readTracks` (off main), `hasTyping`, and `plan` over
    `ReelCursor.query(_:tracks:project:)` (`ReelCore+Cursor.swift`), with the
    core's ops read back through `ReelOps.swift`'s factories. `plan` then appends one
    `set_video {motion_blur}` over the planned clips whose base `motion_blur` is 0
    (`AutoZoomPlan.blurred`, CU-118 (c)).
  - The sheet reads the files off main, re-plans on main at each change, and
    applies one "Auto Zoom" through `applyEdit`. `-RCDevAutoZoomAccept YES`
    (dev only) presses Zoom once the first plan exists.
  - `validateAutoZoomAction` is one line in the frozen file after
    `validateBehindSubjectAction`. It needs at least one selected clip, each a
    media clip whose media has a cursor file, and no sheet; it is allowed
    inside a nest.
  - The tool runs off main (`creatorOffMainTools`): it resolves on main, reads
    off main, then refuses if the project or scope changed, plans, and calls
    `editResult`. It takes no `scope` key.
  - Its catalog row is spliced in by `creatorTools()` after the cursor rows.
- `ShortcutOverlays.swift` · `EditorViewController+ShortcutOverlays.swift` ·
  `AgentServer+ShortcutOverlays.swift` · `AgentCatalog+ShortcutOverlays.swift`
  — Clip ▸ Add Shortcut Overlays and `add_shortcut_overlays` (road map
  creator-jobs CU8, spec §11 CU-80…CU-84). `ShortcutOverlays` (names no
  `rc_*`) is the run both doors call:
  - `ShortcutOverlaySettings` (bottom, dark, 1.5 s; nothing remembered),
    `template()` (the bundled `keyboard-keys.js` and `GraphicTemplateLibrary`'s
    compiled schema), `reusableModule` (CU-81: a `graphics/` module whose bytes
    equal the template's, `keyboard-keys` first), and `plan` over
    `ReelCursor.query(_:tracks:project:)`.
  - `prepared` writes the template through `writeGraphicModule(from:)` only
    when something is placed, and plans again when the written name is not the
    predicted one. The files are `AutoZoom.cursorFiles` / `readTracks`'. A
    main-only set holds the documents with a menu run pending.
  - The menu item has no sheet: the action reads the files on a
    `.userInitiated` queue, refuses a changed project, places through
    `performGroupedEdit`, and shows an informational sheet for a refusal,
    nothing placed or a drop.
  - `validateShortcutOverlaysAction` is one line in the frozen file after
    `validateAutoZoomAction`; it reads no file.
  - The tool runs off main (`creatorOffMainTools`), takes no `scope` key and
    answers through `editResult`. Its catalog row is spliced in by
    `creatorTools()` after `auto_zoom`'s.
- `SpeedUpTyping.swift` · `SpeedUpTypingSheetController.swift` ·
  `EditorViewController+SpeedUpTyping.swift` · `AgentServer+SpeedUpTyping.swift` ·
  `AgentCatalog+SpeedUpTyping.swift` — Clip ▸ Speed Up Typing… and
  `speed_up_typing` (road map creator-jobs CU9b, spec §11 CU-91…CU-93).
  `SpeedUpTyping` (names no `rc_*`) is what both doors call:
  - `SpeedUpTypingSettings` and its keys (`FrameJobSpeedUpTypingRate`,
    `…Shortest`, `…KeepPitch`), written only when changed; `request`.
  - The speech step `speech`: a stored `speech` skipped; a current VAD cache →
    `set_media_speech` with `DuckSpeech.spans`; offline and unavailable
    refused; else pending.
  - `resolve`: plan, apply the speech ops to the pure handle, plan again; its
    ops are the speech ops then the retime ops. `waitLimit` (300 s) and
    `gaveUp`. The files are `AutoZoom.cursorFiles` / `readTracks`'.
  - The sheet reads the files off main and re-plans at each change. It waits
    for a pending speech cache: it starts `generateCaches()` once, re-plans
    on each `speech` landing and gives up at `waitLimit`. It applies through
    `SpeedAudioDrop.commit`. `-RCDevSpeedUpTypingAccept YES` (dev only)
    presses Apply.
  - `validateSpeedUpTypingAction` is one line in the frozen file after
    `validateShortcutOverlaysAction` (`AutoZoom.canOffer`, no sheet; allowed
    inside a nest).
  - The tool runs off main (`creatorOffMainTools`) and takes no `scope` key.
    It starts the pass and refuses while speech is pending, reads the
    crossing on the speech-applied handle before `performGroupedEdit`, and
    writes its own tail. Its catalog row is spliced in by `creatorTools()`
    after `add_shortcut_overlays`'.
- `CameraLayout.swift` · `EditorViewController+Layout.swift` · `AgentServer+Layout.swift` ·
  `AgentCatalog+Layout.swift` — Clip ▸ Camera Layout ▸ and `switch_layout` (road map
  creator-jobs CO6, spec §11 CO-60…CO-66). `CameraLayout` (names no `rc_*`) holds the three
  vocabularies (`CameraLayoutKind`, `CameraLayoutShape`, `CameraLayoutCorner`, the core's
  members), `CameraLayoutChoice` and its `menuRows` (a menu item's tag is its index; Corner ▸,
  Rounded Corner ▸ and Circle ▸ with four corners each, then Side by Side, Stacked, Camera
  Full, Screen Only — built by `AppDelegate+ClipMenus.swift`'s `cameraLayoutMenu()`), and
  `CameraLayoutRoles.roles`: two selected picture clips on different tracks (the front one
  the camera), one (the camera; the core finds the screen), or none (the clip at the
  playhead on the front-most track named "Camera"). `EditorViewController+Layout` is
  `switchCameraLayout` (`CameraLayoutCommand.run` since CO7, "Camera Layout", the playhead
  as `at`) and
  `validateCameraLayoutAction`, one line in the frozen file after
  `validateSpeedUpTypingAction` (a camera containing the playhead, no sheet; allowed inside
  a nest). `AgentServer+Layout` is the op tool's handler (off main since CO7,
  `creatorOffMainTools`: one main hop resolves — the three required arguments read before an
  id is looked up — and captures the camera's masks, the centroid is read on the server
  thread, a last hop refuses a changed project, drops a filled `focus` `keepsFocus` refuses
  and answers `focus` through `editResult`), and `AgentCatalog+Layout` its row, spliced in by
  `creatorTools()` after `speed_up_typing`'s.
- `CameraLayoutFocus.swift` · `CameraLayoutCommand.swift` · `LayoutOfferSheet.swift` ·
  `VideoPane+Layout.swift` — the Layout section, the nest offer and the crop on the person
  (road map creator-jobs CO7, spec §11 CO-70…CO-72). `CameraLayoutFocus` (names no `rc_*`):
  `inputs` (main) — the camera clip's windows (`CutoutWants.windows(of:)`, whatever its
  cutout) over `CutoutStatus.detail`'s handles, CO-22's need and the `masks` marker that
  answers `CutoutStatus.stamp`, nil unless every needed index is covered — and `focus` (any
  thread) — `CutoutStatus.centroid` less the media's centre, memoised on the pack's path,
  size and date, the need and the media size, 64 entries cleared whole — and its `queue`.
  Only what is cached is read; no job is started. `CameraLayoutCommand.run` is the menu's
  and the section's path: the read on the queue when masks are cached, applied only if
  `project` and `scope` are unchanged (else a beep); the trial on `document.project` under
  `ProjectDocument.addressed`'s rule; a refused trial whose `nest: true` trial applies puts
  up `LayoutOfferSheet` (an `NSAlert`: the core's sentence, Nest and Switch — ONE
  `switch_layout {nest: true}` through `performGroupedEdit`, "Camera Layout" — and Cancel on
  Escape), which is why `switchCameraLayout:`'s verdict in `UIMenuTable.swift` and
  `capture_spike/inventory.json` is `sheet`; otherwise, and with no window,
  `performGroupedEdit`. `keepsFocus` (false when the `nest: true` trial applies and the
  camera's id is gone from the view) is shared with the tool. `VideoPane+Layout` is
  `CameraLayoutSectionState` (kept on `ClipPane` as `layoutState`, per window, not saved) and
  the Layout section (`video.layout`), registered after Behind Subject and before the
  `allSourcePixels` block when `allLayoutable` (one `.media` clip with a picture and a source
  size): Layout, Shape and Corner pop-ups, Duration, Switch at Playhead (enabled with no
  sheet; `duration` sent only off 0.5 s).
- `SwitchAngle.swift` · `EditorViewController+SwitchAngle.swift` ·
  `AgentServer+Switch.swift` · `AgentCatalog+Switch.swift` — Clip ▸ Switch
  Angle ▸, `switch_angle` and the op tool `copy_pieces` (road map
  creator-jobs SW1, spec §11 SW-11…SW-16). `SwitchAngle` (names no `rc_*`)
  is what both doors run: `pictureClips` (media clips whose media has a
  picture), `firstUncovered` (SW-13's covering; `enabled.video` and a
  hidden track ignored), `angles` (every other track covering the clip,
  front first, up to `menuLimit` 9, a shared name with " (n)", n its
  position from the back) and `plan` — SW-15 (c)'s four refusals, then
  SW-14's sequence (`delete`, the two trims away `alone`, one
  `copy_pieces` per angle clip with the shot's switches, the trim-backs,
  `set_transition` / `set_transition_style`) tried ONE op at a time on the
  container's handle, because `applying([ReelOp])` does not stop at a
  refusal: a refusal before the trim-backs, or a trim away held short (a
  ramp's held front edge), refuses the whole plan; a refused or held
  trim-back is left out with its edge's transition and the step is "Switch
  Angle (transition removed)". `AppDelegate+ClipMenus.swift` holds
  `switchAngleMenu()` (built holding the placeholder) and
  `SwitchAngleMenuFiller` (fills on open, and `UIMenu.fillDynamic` calls
  it: a row per angle, tag the index, the track id as represented object;
  else the placeholder "No Covering Angle", which carries `switchAngle:`
  with no track so the three-way check sees the selector, and is always
  disabled). `EditorViewController+SwitchAngle` is `switchAngle`
  (`applyEdit`, then the pieces selected; a refusal or an error posted to the strip)
  and `validateSwitchAngleAction`, one line in the frozen file after
  `validateCameraLayoutAction` (one selected, unlocked, unlinked clip the
  row's track still covers, no sheet; allowed inside a nest).
  `AgentServer+Switch` is `copyPieces` (`editResult`, "Copy Pieces"; an
  empty `ranges` refused, declared `minItems: 1`) and `switchAngle` (main
  thread, no `scope`: the container `set_scope` has open,
  `performGroupedEdit`, the answer `{ok, step, pieces,
  transitions_removed, project}` written by hand in that key order) and
  `switchBySpeaker` (SW2b, no `scope`, `read` → `replaceRefusal` →
  `plan` → `edit`, `apply: false` answering without editing,
  `performGroupedEdit` and the selection set; off main since SW8,
  spec §11 SW-86, in `creatorOffMainTools`: one main hop resolves and,
  when the faces mode's `facesWanted` is empty, answers; else
  `waitForFaces` wants them under the call's own owner and waits to
  `AnalysisLane.callWaitLimit`, and a second hop refuses a changed
  project or scope before `read` again; the answer's `mode` and, in
  the faces mode, `note`).
  `AgentCatalog+Switch` holds the three rows, spliced in last by
  `creatorTools()`, after `switch_layout`'s.
- `SpeakerSwitch.swift` · `SpeakerSwitch+Shots.swift` · `SpeakerSwitch+Turns.swift` ·
  `SpeakerSwitch+Read.swift` · `ClipLevelSeries.swift` · `SpeakerSwitch+Edit.swift` · `SpeakerSwitch+Settings.swift` ·
  `SwitchSpeakerSheetController.swift` · `EditorViewController+SwitchSpeaker.swift` ·
  `FaceActivity.swift` · `SpeakerSwitch+Faces.swift` — Switch by Speaker's planner (road map creator-jobs SW2a, spec §11 SW-20…SW-25) and Clip ▸ Switch by
  Speaker… over it (SW2b, SW-23, SW-26). `SpeakerSwitch` is pure (names no `rc_*` but
  `ReelTime.snapToFrame` and `format`): `defaults` (angles are tracks holding a selected media
  clip with a picture, a detached sound half never one; picture-less files are the microphones,
  else each sounding angle its own; the pairing front to back and the one leftover wide),
  `plan` and `refusals` (SW-24's list in order, then the clip ceiling from `RC_MAX_CLIPS`),
  `reach` and `firstGap` (SW-13's covering over spans). `+Shots`: `percentile` (nearest rank),
  `labels` (SW-21) and `shots` (SW-22: the crosstalk bridge, the nobody bridge, turns, starts,
  the wide, `wide_after`, the tiling's hand-offs, merges into a covering neighbour; every
  shot's angle covers its span). `+Read` is the one reader, `AudioSync.read`'s shape: the
  edited project's plan and snapshot, the loudness and speech caches (a missing file is still
  being analysed), each microphone's series on the range's 10 ms grid. `ClipLevelSeries`
  (pure): a clip's energies through `ClipLoudness.energy` (no longer private) and its
  `ChannelMatrix`, the centred 100 ms level, the speech chunk per step. Since SW2b (spec §11
  SW-23, SW-26): `SpeakerSwitch+Edit.swift` (no `rc_*`) — `canOffer`, `muteDefault`,
  `replaceable` / `replaceRefusal` (Replace's five tests in order) and `edit`, SW-23's ops tried
  one at a time through `SwitchAngle.Trial` (internal), Replace's clear one
  `lift_range {tracks: [track]}` (spec §11 #602), the linked-angle refusal before any op;
  `SpeakerSwitch+Settings.swift` — the ranges, the four remembered keys
  (`FrameJobSwitchSpeakerMinShot`, `…Lead`, `…Crosstalk`, `…Bleed`, written only when changed),
  `summary`, `titles`, `microphoneChoices`; `SwitchSpeakerSheetController.swift` — the sheet,
  re-planned on main at every change and again at Switch on the current handle,
  `-RCDevSwitchSpeakerAccept YES` (dev only) pressing Switch;
  `EditorViewController+SwitchSpeaker.swift` — `showSwitchBySpeakerSheet` and
  `validateSwitchSpeakerAction`, one line in the frozen file after `validateSwitchAngleAction`.
  Since SW8 (spec §11 SW-80…SW-88): `FaceActivity` (pure) — the largest face's mouth opening,
  its centred 0.5 s std and the 1.5× / floor label; `SpeakerSwitch+Faces` — the mode (one
  microphone shared by two or more angles), `withoutWide`, the face pairing fed to the unchanged
  `shots`, `readFaces` and `facesWanted` (the menu's Analyzing sheet, the tool's bounded wait
  off main). Since VR6a (spec §11 VR-60 (c)): `activeSets` (SW-21's active tracks per step,
  which `labels` maps), `bridgedRuns` (SW-22 (a), which `shots` calls) and `silentMicrophones`
  (SW-24's no-speech sentences, which `refusals` calls), pure moves; `+Turns` — `Turn` (`mic` a
  TRACK) and `turns`: SW-22 (a)–(e) on the labels, a person run ≥ `minTurn` that microphone's
  turn, a crosstalk run ≥ `crosstalkMin` one per microphone active in it, each at
  `snap(onset − lead)`, the first from the range's start, each ending at the next start.
- `FramingSubjects.swift` · `FramingCursor.swift` · `FramingSpeaker.swift` ·
  `AgentServer+Framing.swift` · `AgentCatalog+Framing.swift` — the op tool `reframe_clip` (road map
  creator-jobs VR2a2, spec §11 VR-26, VR-28); its UI path is Clip ▸ Follow
  Subject… (VR-29, the entry below). `FramingSubjects` (names no `rc_*`, any thread)
  builds `subjects` from the store: each `faces`-grid index inside the
  windows that both the `faces` and `subjects` markers cover is one sample,
  boxes clamped into the picture and the empty ones dropped, eight a kind in
  stored order; `shots` the pts of `AnalysisShots.cuts` over the covered
  windows. `AgentServer+Framing` is the handler, off main
  (`creatorOffMainTools`): a first hop resolves the arguments and tries the
  op with no `subjects`, scoped and uncommitted; only the core's "no
  subjects" sentence (`FramingWant.noSubjects`, pinned by
  `core/tests/reframe_clip.rs`) leads to
  `FramingAnalysis.requests(clips:in:project:)` over the call's view and
  `split_at_shots`'s wait (`waitForAnalysis`, internal, which
  `make_vertical_version` shares with its own `unmade` and note); past
  `AnalysisLane.callWaitLimit` the requests
  are wanted again on that owner, held by `FramingWant` (an `NSLock` of its
  own, done from `settled` once every request has ended; the owner never
  released) and the answer is `analyzing {media, covered}` with no edit; the
  subjects are read off main and the last hop refuses a changed project or
  scope, then `editResult`, "Reframe Clip", answering `cached`.
  `FramingCursor` (names no `rc_*` but through `ReelCursor`, any thread; road map creator-jobs
  VR5, spec §11 VR-50 (i)) builds `follow: cursor`'s `subjects`: CU-25's `path` per window at
  `smoothing` 0.5 and step `max(60_000, ⌈Σ window lengths ÷ 90_000⌉)`, each down click a
  `click: true` point at its own `t` (a path point there dropped), a point inside a typing
  stretch `typing: true`, positions ÷ the media's size clamped to 0…1; `subjects(_:in:)` per clip
  over `AutoZoom.cursorFiles` / `readTracks`, a missing or unreadable file omitted. For
  `follow: cursor` the handler's first hop finds the cursor file (its sentences the refusal) and
  the file is read off main in place of the analysis, `cached: true`, no wait.
  `AgentCatalog+Framing` holds its row and `make_vertical_version`'s, spliced in last by
  `creatorTools()`, after `switch_angle`'s; `subjects` is `filledByTheApp`. Since VR6a (spec
  §11 VR-60): each face box carries `mouth` (`FramingSubjects.mouth`: gap ÷ width when both
  are finite, the width above 0 and the gap ≥ 0; only `follow: speaker` reads it);
  `FramingSpeaker` (main, names no `rc_*`) `follow: speaker`'s `turns` — `SpeakerSwitch.read`
  over the `mics` clips (each its track's speaker, no angle, no wide, the framed clip's span,
  `Settings()`), `SpeakerSwitch.turns`, each track named back as its clip id, `read`'s
  problems, and with `silence: .refuses` (`reframe_clip`) `silentMicrophones`, thrown as a
  `FramingSpeaker.Refusal` (the bare sentence; the handler answers "reframe_clip was refused:
  …", `make_vertical_version` "make_vertical_version was refused: …" and Make Vertical's sheet
  shows it as it is, VR6b); with `.notTalking` (Make Vertical's `withTurns`, spec §11 #527) a
  microphone with no speech gets no turn; a microphone `read` drops gets no turn and the core
  names it. The handler passes `mics` and `mic_faces`, refuses `speaker` addressed to a
  container other than the open one, and adds the turns on its last hop.
- `FollowSubject.swift` · `FollowSubjectSheetController.swift` ·
  `EditorViewController+FollowSubject.swift` — Clip ▸ Follow Subject… (road map
  creator-jobs VR2b2, spec §11 VR-29): `reframe_clip` with `replace: true` on each selected
  clip `FramingAnalysis.qualifies` takes (lifted out of `windows`), a "Backgrounds" track at
  index 0 as `backdrop`, removed when no copy needed it, as one undo step "Follow Subject".
  `FollowSubject` (names no `rc_*`): `FollowSubjectSettings` (Follow and Where Empty
  remembered as `FrameJobFollowKind` / `FrameJobFollowWhereEmpty`, written only when changed,
  a launch argument counting; Zoom never; `op` sends `where_empty` and `subjects` only for the
  following kinds), `targets`, `defaultZoom` (1, or 1.25 within 1 % of the canvas's aspect),
  `analysed` (the targets whose media has no cursor file, spec §11 VR-51: the sheet's
  `FramingAnalysis.requests` are over it; a cursor clip stays a target and is listed with the
  core's VR-51 sentence), `subjects` (`FramingSubjects.read` over each `analysed` clip's own
  windows, any thread), `plan` (the
  `add_track` required, each `reframe_clip` tried through `SwitchAngle.Trial` — applied,
  identity or refused with the core's sentence — `moreTracks` as the track count each applied
  op added, `remove_track` when empty), `counts` (VR-27 (f) from two handles; `replace: false`
  is its compose branch, an action carried when F, from `framing(before:after:clip:at:)`,
  differs between its ends, for Make Vertical's step, VR-34), `summary`,
  `pendingSummary`, `rowName`. The sheet asks `FramingAnalysis.requests` at once, reads the
  subjects off main ("Reading the analysis…"), re-plans on main at every change, commits
  through `performGroupedEdit` on the current handle, and for a following kind with requests
  missing remembers, dismisses and hands them to `analyze` on the main queue's next turn
  after `viewDidDisappear`; Center never analyzes; `-RCDevFollowAccept YES` (dev only) presses
  Follow once it is first enabled. The extension is the command, the Analyzing sheet (one row
  per request), the changed-project refusal (at landing and after the read off main), the
  grouped commit, refusals posted as `reframe_clip`, and `validateFollowSubjectAction`, one
  line in the frozen file after `validateSwitchSpeakerAction` (allowed inside a nest).
- `VerticalVersion.swift` · `VerticalVersion+Plan.swift` · `VerticalVersion+Summary.swift` ·
  `VerticalVersion+Layers.swift` · `VerticalVersion+Layouts.swift` ·
  `VerticalVersion+Speaker.swift` · `GraphicTemplates+Revisions.swift` · `ProjectDocument+VerticalCopy.swift` ·
  `AgentServer+VerticalVersion.swift` — Make Vertical's step, its copy and
  `make_vertical_version` (road map creator-jobs VR3a, spec §11 VR-30…VR-37; its menu is the
  entry below). `VerticalVersion` (names no `rc_*`): `VerticalShape` (9:16,
  4:5, 1:1) and `size(from:)` (VR-32), `VerticalSettings` (with `captions`, default true,
  VR-45 (d)), `classify` (VR-33's first match per
  top-level clip with a picture, on the OLD snapshot: a "Blurred Background" with its partner
  in front, a shape or image plate, a picture covering one axis and centred or covering on the
  other, a nest by the same test, other), `mediaPictures`, `analysisTargets` (the media
  pictures split by whether their media has a URL, `present` and `missing`, and the present
  ones whose media has a cursor file in `cursor`, never analysed, spec §11 VR-51: the tool's
  first hop and the sheet both read it, VR-39 (d)); a cursor picture is planned
  `follow: cursor` with `replace: true` when its cursor was read (`FramingCursor.subjects`,
  merged beside the analysis's subjects by the tool, the sheet and `finishVertical`), else
  `fit` with the backdrop and "its cursor file could not be read, so it is shown whole";
  `Plan.cursor`, the summary's "Follows the cursor in N clip(s), their own zooms and pans
  replaced." and the answer's `cursor` (VR-52); `offered` (the shapes whose VR-32 size differs
  from the canvas, the sheet's Shape pop-up), `motionNote`, `fill`; `+Plan`:
  `opening` (`set_canvas` with no rescale and "Backgrounds" at 0, the core's error for either
  answered as the refusal), `plan` (VR-34 on one `SwitchAngle.Trial`: `reframe_clip` per
  picture, nest and other clip from the old canvas, a refused op retried as `keep`, a refused
  `keep` stopping; whole only with a blurred copy added and a constant F; the backdrops removed
  or re-filled and the plates re-filled; Backgrounds removed when empty; step (6): the OLD
  snapshot's caption tracks surveyed first and skipped by step (3), `CaptionRelayout.relay`
  after step (5), a track the re-lay keeps given step (3)'s `reframe_clip` keep and a `kept`
  entry, `Plan.captions` (VR-40 (f)); counts over
  non-`keep` entries through `FollowSubject.counts(…, replace: false)`); `+Summary` (a pure
  move out of `+Plan`, VR5b's toll): `summary` (VR-35), `pendingSummary` (VR-39 (d)),
  `answerFields`, with `captions {relaid, kept}` when `captions` is on, and `counted`.
  `+Layouts` (VR5b, spec §11 VR-53, VR-54): class 2b — `layoutCamera`, `layoutScreen`,
  `layoutPiece` through `isLayoutAction` and `sameSource`, the core's twins — step 3b's
  `relay` (one `reframe_clip {follow: layout}` per camera, run first after `opening`, what it
  changed `relaid` and skipped by steps (3) and (4), the rest kept with the hand-edit reason),
  `layoutName` (the summary's naming twin), `Plan.relaid` and the answer's `relaid`.
  Class 5 (VR4b, spec §11 VR-42): a graphic exactly the old canvas's size, each side,
  re-sized in step (4) by `+Layers`' `graphicOps` (`set_graphic {width, height}`, the base and
  each end's named x and y by the axis ratios, scale untouched), entry `resized`. `+Layers`
  also holds VR-44: `templateSurvey` (drawn modules matched by revision against
  `GraphicTemplates+Revisions.swift`'s `shippedRevisions`, every bundled text of the six
  road-map-10 templates, End screen and Donut chart (#732); `measuresByHeight`), `templateReport`, `updateTemplates` (the copy
  only, `GraphicStore.write` then one `rescan()`), `graphicsFields`, `graphicsCounts`,
  `graphicsLines`; `verticalCopy` answers the template report and `make_vertical_version`'s
  answer always has `graphics {resized, updated, listed}`; the sheet surveys once at
  `viewDidAppear`. `graphic/tests/vertical_templates.rs`' trap fails `make test` until a new
  text of one of the eight is a row. Since VR6b (spec §11 VR-64): `follows` (Speaker before
  Center), `analyses` (`follows || speaker`, every following-kind test of the plan and the
  tool), `remembered` (the sheet's opening Follow and Where Empty, a stored `speaker` kept) and
  `VerticalSettings.mics` / `micFaces`; `+Speaker` (names no `rc_*`) the microphone tracks
  (`microphones`), the speaker clips and each one's own microphones (`speakerClips`),
  `withTurns` (main; `FramingSpeaker.turns` per speaker clip, `.notTalking`) and the sheet's
  `speakerReading` (the turns, then `ReelProject.speakerMatch` on the longest speaker clip);
  `+Plan` frames a speaker clip `speaker`, every other analysed picture `face`, a refused
  `speaker` retried as `face` with its reason and `Plan.speaker`; `+Summary`'s " Follows
  whoever is talking in N clip(s).", `pendingSummary(…speaker:)` and the answer's `speaker`;
  the tool's `mics` / `mic_faces`, its three refusals and the turns on the last hop.
  `ProjectDocument+VerticalCopy`: `verticalCopy` (the
  derived door handed the source's handle, the plan as one `performGroupedEdit("Make Vertical", …)`, a copy left
  unchanged closed, its package removed, and refused). `AgentServer+VerticalVersion`: the
  tool, off main (`creatorOffMainTools`): hop 1's refusals in order, `captions` read with
  `boolArg`, and a dry plan with no
  subjects, `FramingAnalysis.requests` on the source over the present media pictures,
  `waitForAnalysis`, the subjects read off main, the last hop's project check, then
  `editResult` in place or the copy, saved through `save(_:to:operation:)` with `path`; its
  row in `AgentCatalog+Framing.swift`, after `reframe_clip`'s; the assistant's ask-first row
  only with `path`.
- `VerticalVersionSheetController.swift` · `VerticalSpeakerPicker.swift` ·
  `EditorViewController+VerticalVersion.swift` — File ▸
  Make Vertical Version… (road map creator-jobs VR3b, spec §11 VR-39), the menu door over VR3a's
  step and copy. The sheet: Shape (`VerticalVersion.offered`, each titled "9:16 (1080 × 1920)"),
  Follow, Zoom (100 %, never remembered), Where Empty (off while Follow is Center) and Make a copy
  (ticked, never remembered); Follow and Where Empty through `FollowSubjectSettings.remembered` /
  `remember(changedFrom:in:)`, VR-29's two keys. At `viewDidAppear` it captures `document.project`
  and `scope`, splits the pictures by `analysisTargets` and asks `FramingAnalysis.requests` over
  `present`; with nothing missing it reads the subjects off main ("Reading the analysis…"), with
  something missing a following kind shows `pendingSummary`, Center never analyzes, and it
  re-plans on main at every change. Make remembers, dismisses and hands a `VerticalHandOff`
  (settings, copy, targets, missing, requests, subjects, the captured project and scope) to the
  editor on the main queue's next turn after `viewDidDisappear`; the sheet never edits and never
  opens a window. `-RCDevVerticalAccept YES` (or `in-place`, which unticks Make a copy first; dev
  only) presses Make once it is first enabled. The extension: `showVerticalVersionSheet`, the
  project-and-scope check on both paths (no requests: "the project changed while the Make
  Vertical Version sheet was open…"; requests: the analyzing sentence, no Analyzing sheet), the
  Analyzing sheet (one row per request, `FollowSubject.rowName`; Stop makes nothing), the checks
  after landing and after the subjects are read off main, `commitVertical` (the plan again on
  `document.project`, `verticalCopy(…, path: nil, display: true)` or
  `performGroupedEdit("Make Vertical", …)`), refusals posted as `set_canvas`, and
  `validateVerticalVersionAction`, one line in the frozen file after `validateNewFromRangeAction`
  (a clip, no nest, no sheet, no recording). Since VR6b (spec §11 VR-66): Follow lists Speaker,
  the sheet opens from `VerticalVersion.remembered`; `VerticalSpeakerPicker` (names no `rc_*`)
  is the Microphones and Faces block shown with Speaker — a checkbox per microphone track, the
  first four ticked; a Faces row per ticked one, its pop-up "Choose a face" and the core's
  faces, preset only by a sure match, once per ticked set; the note; `micFaces` nil until each
  has its own face. The reading is made on main and cached per ticked set only when ready, with
  the reference's microphones, and a cached reading is offered again at every refresh; Make
  passes `mics` and the confirmed `micFaces`. A Speaker hand-off whose Analyzing sheet landed
  presents the sheet again (`restoring`), never making.
- `TimelineTranscript.swift` · `TimelineTranscript+Rules.swift` ·
  `TranscriptFill.swift` · `AgentServer+TimelineTranscript.swift` ·
  `AgentCatalog+Transcript.swift` — the timeline transcript (road map
  creator-jobs TX1, spec §11 TX-10…TX-14, §7.9f). `TimelineTranscript` is
  pure. `read` takes the instances from the plan's audio segments: each
  inner clip must pass `Transcriber.jobs`' gate and
  `SilenceDetector.isAudible`, and a nested segment is placed by its `path`
  and `origin`. `no_words` comes from a walk of the clips, never the
  segments. `words` places each media's source words by R6-10, orders them
  (start, end, front track first, source order) and counts identities `(nest
  path, media, source tick, k)` — an on-device word placed by its moved start,
  its identity on the recogniser's tick (TX-16, TX-17) — over the whole
  container before the window.
  `+Rules` holds TX-11's editability (nest, transition wall, locked track,
  in that order) and the same-speech note (≥ 5 s overlap, LCS ≥ 0.6 of the
  shorter side). `sameSpeech` is the tool's sentence and `sameSpeechShown`
  the tab's, by name (TX-36); `NoWords.row` is the tab's row. `window`,
  `overlapping`, `page` (2,000 words, `next_from` on a frame floor) and
  `frameFloor` are TX-13's. `TranscriptFill` is one
  per document, keyed by `recipeKey` and dropped when the document closes.
  Owners `want`, `release` and `wait`; one serial `.userInitiated` queue
  reads each media whole through `TranscriptReader.recognize` into
  `DeviceTranscriptCache`, and stores only when the run was not cancelled
  and the stamp did not change. A run no owner wants is cancelled through
  its `CancelToken`; one cancelled by a release and wanted again before it
  unwound records no outcome, so it runs afresh. `get_timeline_transcript`
  runs off main (`creatorOffMainTools`) with one main hop, and the
  assistant's Stop releases only its own want. `get_timeline_transcript`'s
  rows carry `cut_start`/`cut_end` (`TranscriptCut.wordCut`, TX-30, TX-33),
  and the answer `pauses[]` (TX-34), from the same table, each needed
  media's voice cache read on the server thread.
- `MediaConsolidator.swift` (+`EditorViewController+Consolidate`) — writes
  inside the package behind NSDocument's back, so it MUST call
  `ProjectDocument.packageContentsDidChangeOnDisk()` afterwards. A
  recording's cursor file is a second copy (spec §11 CU-51): planned after
  its movie as a `CursorCopy` named for the movie's destination stem, copied
  only once that movie copy landed in the run, and recorded by
  `set_media_cursor` (no bookmark) only once its own copy did. It never
  writes over a file that took a planned name meanwhile. `+Landing` holds the
  sheet's finished run against the project: a media relinked or removed
  meanwhile keeps that, and its copy goes (spec §11 #832).
- `GraphicStore.swift` — one document's `graphics/` (road map 10 §5f):
  where it is (`<package>/graphics`, or an untitled document's
  `<NSTemporaryDirectory()>/FrameJob/<UUID>-graphics`, re-pointed by
  `packageDidMove(to:)` from the `fileURL` setter, posting
  `.graphicsLocationDidChange`), the scan (each legal `*.js` with its
  SHA-256 revision, G-13; `fonts/` validated on a throwaway
  `GraphicLibrary` once per file identity — size, modification date and
  file number — in `GraphicStore+Fonts.swift`'s `validatedFonts`, whose
  `fontVerdicts` is queue-confined and survives `stop()`/`start()` (spec
  §11 G-23 (f)); `assets/` with a 0-byte file, or a name `asset(name)`
  cannot use, warned and skipped, G-23 (e)) and the watch. **`graphics/` is created on the app's first write, never at
  open** (G-14): `ensureFolder()` is the ONE creator inside a package, and
  every app-side writer goes through `write(name:source:)` or it. While the
  folder is absent the store watches the PACKAGE directory, and the first
  observed appearance calls `folderDidAppear` →
  `packageContentsDidChangeOnDisk()` once — without it the next save is
  refused as "changed by another application". A folder source raises
  `.write` only and an in-place save raises nothing on it (G0 q7), so each
  module, font and asset file has its own source, up to `fileSourceLimit` (16
  a pass, modules first, then fonts, then assets, each in name order; spec §11
  G-19 (c), G-20 (a)); a source whose `open` fails is a scan warning,
  "`<subject>` is not watched: open failed (`<strerror>`)", `errno` copied
  first (G-20 (b); `GraphicScan.warnings`, shown by the Source section and `get_graphic {}`,
  G-24 (b));
  every pass re-opens every source BY PATH and
  arms BEFORE it scans; events coalesce over 100 ms. The queue owns the diff
  and an outbox; main publishes in order through `drain()` (`scan`, the
  callback, `.graphicsDidChange` with sorted names — every module and
  `library: true` when the font/asset set moved; with NO names when the
  folder holds no module and only the library moved, which still posts, G5b).
  `GraphicStore+Files.swift` holds the store's own writes:
  `uniqueModuleName(_:)`, the one free-name rule (`-copy`, `-copy-N`)
  Duplicate and Insert ▸ Graphic share, which takes a name as held when the
  scan OR the disk has it (`holdsModule(named:)`, #75); `write(name:source:)`
  and `importFile` land through `land(at:writing:)`, whose `.partial` is
  renamed into place, whatever the mode of the file it replaces, and
  removed on any failure; and `removeScratchRoot()`, which removes an untitled
  root after `stop()` — from `packageDidMove(to:)` and `stopGraphicStore()`
  (G-19 (d)). It also holds the app's delete and rename, each inside
  `onQueue` (main only, never on the store's queue) so no pass runs between
  their steps: `removeModule(named:)` keeps the file's bytes and then removes
  it, refusing when the text could not be kept, and `moveModule(from:to:)`
  moves the file, journals the pair and reads it back — a rename that cannot
  be journalled is refused — and then moves its history, a throw leaving the
  file and the history where they were and the journal put back as it was
  read (its bytes, or no file: `renameJournalBytes` / `putBackRenameJournal`
  in `GraphicStore+History.swift`), so a refused rename journals no pair; a
  crash between the three steps is G-28 (f)'s limit; neither rescans.
  `write(name:bytes:)` is `write(name:source:)` for bytes as they are, and
  `noModuleSentence(_:)` the one sentence for an absent module.
  `GraphicStore+History.swift` is the kept revisions and the rename journal
  (spec §11 G-27..G-29): `graphics/history/<name>/<%06d sequence>-<revision>.js`,
  the last `historyLimit` (10) per module, and `history/renames.json`, at
  most `renameJournalLimit` (32) pairs. `keepReplaced`, called by `pass` on
  the queue before it stores its scan, keeps the bytes a module's new text
  replaced and drops the new text's own revision, so history never holds the
  current text; nothing is kept at `start()` or for a removal the app did not
  make, and `start()` drops each module's current revision from its history.
  `history/` is created only inside an existing `graphics/` (G-14) with no
  `packageContentsDidChangeOnDisk()` call, and `moveHistory` leaves no
  `history/<from>/` behind — which is what makes 'no file, something kept'
  mean a DELETED module. `GraphicStore+Import.swift`'s `importAsset` files a name
  `asset(name)` cannot use under `GraphicAssetName.legalized`, a renamed
  copy taking `-2`, `-3`, … while `holdsAsset(named:)` (scan or disk) says
  the name is held, and answers `name`/`renamedFrom` (G-23 (c), (d)).
  `landNew` is the `.fjgraphic` import's write (G-47 (e)): bytes landed
  under a name not yet taken, never replacing a file. **`drain()` is not
  re-entrant: never call `rescan()` from a `.graphicsDidChange` observer.**
  `stop()` bumps a generation under `queue.sync`. `makeLibrary()` is a NEW
  builder every call (a library freezes on first use). It also writes the
  app's bundled reference into an EXISTING folder as `API.md` and `API.d.ts`
  (`writeManual()`, from `start()` for a saved package, `ensureFolder()` and
  `write()`; only when the bytes differ) — never a reason to create the
  folder (G-14).
- `GraphicScan.swift` — `GraphicModuleFile`, `GraphicFile` and `GraphicScan`,
  what one pass of the store found. `GraphicAssetName.swift` — pure: G-23's
  asset-name rule (`isLegal`, `legalized`, `withSuffix`, `maxBytes` 247 —
  255 less `.partial` — `rule`, `renameNotice`). `GraphicStore+Fonts.swift`
  — `GraphicFontIdentity`, `GraphicFontVerdict` and the scan's font pass,
  `validatedFonts(_:)`, queue only. `GraphicTemplates.swift` — pure: the
  bundled `GraphicTemplates/` modules (copied by `project.yml`'s post-build
  script), their titles from the file stem (never compiled by the menu bar —
  every chrome probe builds it; the browser's titles come from `meta.name`
  through `GraphicCatalog`, with `title(for:)` the fallback) and a stem
  sanitised to a legal module name.
  `GraphicStore+Manual.swift` — the
  manual: `manualNames` (`API.md`, `API.d.ts`), `bundledManualNames`
  (`GraphicsAPI.md`, `GraphicsAPI.d.ts`, copied into Resources by
  `project.yml`'s post-build step from `docs/`), `manualDirectory(besideFonts:)`,
  `writeManual()` and `holdsContent`.
- `ReverseRenderer.swift` — `Source::Media.reversed` resolved to
  `cache/reversed/<id>-<digest>.mov`, written HEVC Main 10, or ProRes 422 at
  an odd size, carrying the source's colour labels (spec §11 PR-7), rendered
  on demand behind `ReverseProgressSheetController.swift`'s sheet,
  substituted per CLIP by `CompositionBuilder`. An MP3's slices are read
  `MP3Gapless.leadingTrim` on, behind that much silence (spec §11 SY-42,
  `rendererVersion` 5).
- `ReverseRenderer+Read.swift` — reading one slice (`Frame`, `Slice`, `read`,
  `copyBuffer`, `copyRows`), moved whole out of `ReverseRenderer.swift`
  (clean-up round 3's toll).
- `ReverseRenderer+Settings.swift` — the reverse's writer settings
  (`dimensions`, `videoSettings`, `sliceDuration`, which reads the type's
  `bufferBudget`), moved whole out of `ReverseRenderer.swift` (road map
  creator-jobs CJ0d, T17); `precision_proof.py`'s `reverse-main` and
  `reverse-709-labels` and `log_proof.py`'s variant edits anchor here.
- `ReverseRenderer+Audio.swift` — the reverse's audio: its LPCM settings,
  slice bytes, reversed blocks and sample buffers, moved whole out of
  `ReverseRenderer.swift` (issue batch B98).
- `ReverseCache.swift` — `ReverseCache`, `ReverseResolution`, `ReverseStatus`
  and `ReverseSource`, moved whole out of `ReverseRenderer.swift` (issue
  batch B96): where a reversed asset lives (its digest name and pruning) and
  what the composition is told. `ReverseResolution.rampAudio` is the
  document's `cache/ramp-audio/` folder (speed ramps SR-12), and `isolated`
  its `cache/isolated/` (AU-52), so the export queue's capture and pin carry
  the ramp and isolation renders with no change of its own. `cache` is the
  document's `intendedCacheDirectory`, published by one line in
  `ProjectDocument`, which the gate's and de-esser's levels read (AU-42).
  `voiced` is computed, `isolated`'s sibling `cache/voiced/` (AU-144), so
  it needs no line of its own. `filters` is the project's `filters/`, where the
  compositor finds a written filter by name (WF-28 (h), WF-29 (a)); a new
  copy of this struct carries it, or a job draws unfiltered.
- `ReverseMirror.swift` — the app's ONE spelling of the reversed mirror and
  its pivot (spec §11, D4-6), in the units its four readers hold it in:
  `MediaPeaks.window`, `TimelineView.sourceTime`, `ReverseRenderer` and,
  since road map creator-jobs CU3a2, the cursor (`Compositor+Cursor.swift`,
  spec §11 CU-33 (f): a reversed clip's file read at `pivot − at − frame`). The
  core keeps no mirror on purpose; `CompositionBuilder` needs none because it
  swaps the asset.
- `SourceMap.swift` — a media clip's source map (speed ramps SR-20): the
  core's `[clip tick, source tick]` pairs, and the ONE place Swift reads
  between them (linearly, as the ramp renderer plays them; no rate computed
  here, D2-1). Checked ONCE on decode, read by BINARY SEARCH both ways
  (`source(atClip:)`, `clip(atSource:)`), because a ramp holds a point every
  600 ticks and the waveform and the silence walk read per column and per
  bucket; `SourceMaps` is how a reader is handed the maps of its snapshot's
  handle. A reader takes the map only when it is `ramped`, so a constant
  clip keeps today's arithmetic exactly. `rate` is the core's rate profile
  (`RatePoint`s, SR-26), checked on decode; a list that fails the check is
  [] and the map is kept. `TimelineView+SourceMap.swift` is
  the filmstrip's and the waveform's map-aware `sourceTime`
  (`TimelineView.swift` is frozen; it holds only `sourceMaps`, set in
  `refreshTimeline` from the same handle as the snapshot).
- `DuckSpeech.swift` — Duck by Speech's Swift half (spec §11 AU-110, AU-111,
  AU-113): `spans` (VAD probabilities → source-tick spans: p ≥
  `defaultVoiceConfidence`, gaps under 0.2 s bridged, ends clamped to the
  media's duration), `ops` (the `set_media_speech` each media without spans
  needs, or a `Refusal` naming the clip or the file), `problem` (the same
  answer without reading a cache, for the popup), and `DuckCurves` (one
  handle's plan `ducks`, decoded lazily once, for the timeline). Every duck
  edit of a Speech duck, in the Ducking section and over `set_audio`, puts
  `ops` before the `set_audio`. No span→time or gain arithmetic: that is
  the core's. `ops(forMedia:)` / `problem(forMedia:)` are hide while
  silent's (CO-94), one media rather than clips.
- `HideSilent.swift` · `VideoPane+HideSilent.swift` · `TimelineView+GateLine.swift` — hide while
  silent (road map creator-jobs CO9, spec §11 CO-90…CO-94). `HideSilent.swift` (names no `rc_*`):
  `HideSilentProps` (`VideoProps.hideSilent`, `VideoPatch.hideSilent`, a `T??` sent to the BASE by
  `structural(video:for:)`; its `dictionary` writes all four keys), `HideSilentSources.candidates`
  (the media with sound of any clip overlapping a selected clip, picture-less first, then overlap,
  then id) and `GateCurves` (the plan's `gates` of one handle, decoded lazily once,
  `DuckCurves`' shape). `VideoPane+HideSilent.swift` the Hide While Silent section, registered
  after Layout in `ClipPane.makeSections()` when `allHideable` (every clip has pixels, none is a
  nest clip; `structureSignature` carries it and the candidates' ids): every row one base step
  "Hide While Silent" writing the whole gate, `DuckSpeech.ops(forMedia:)` first; a refusal there
  sends nothing and becomes the section's note. `TimelineView+GateLine.swift` `drawGateLine`, a
  1 pt teal line over a gated clip's VIDEO region from `TimelineView.gateCurves` (the frozen file's
  one stored property for it, set by `refreshTimeline` beside `duckCurves`), called by
  `TimelineClipDrawing.swift` after the audio block. `DuckSpeech.ops(forMedia:)` /
  `problem(forMedia:)` (in `DuckSpeech.swift`): none for a media with `speech` or not in the
  snapshot, a `Refusal` for no sound or no current cache. `set_video`'s handler
  (`AgentServer+Properties.swift`) reads ONE key, `hide_silent.media`, and prepends them.
  `payloadMediaIDs` (`+Clipboard`) names the gate's media so its row travels.

**Frozen files.** `EditorViewController.swift`, `TimelineView.swift`,
`PreviewCanvasView.swift`, `AgentServer.swift` are **frozen at current
size**: anything adding more than ~50 lines goes in an extension file
(`EditorViewController+<Feature>.swift`, `TimelineView+<Feature>.swift`,
`AgentServer+<Feature>.swift`) or a new `…SheetController`, and the frozen
file keeps only the wiring — a stored property, a closure assignment, a
validator arm, a draw call. The pieces extension files build on are therefore
internal, not private. Pitfalls: a selector declared `@objc` on an extension
needs NO forward in the frozen file (a second declaration is an error); a
command whose body sits at the foot of a non-extension feature file carries
its validator arm there too, or the item falls through to the closing
`return true`; `handleEditorCharacter`'s bare-key `switch` matches in SOURCE
order, so a bare `case "x"` goes BELOW any modified `case "x" where …`; and
`handleEditorKey` refuses while a sheet is attached, because a sheet is
window-modal and the preview panel's forwarded keys would otherwise reach
the key map behind it.

**The editor.**
- `EditorViewController+Close.swift` — `shutDownForClose()`, the editor's half
  of its document's close (spec §11 #568).
- `EditorViewController+Graphics` refreshes the paused frame on
  `.projectGraphicsDidChange` for its own document.
- `EditorViewController+Filters` composes the paused frame again when a written filter's compile ends, in
  a window whose project has a `filters/` (spec §11 WF-29 (b)), and refreshes the inspector, whose Filters row
  says why one is not drawn (WF-30 (c)).
- `EditorViewController+Cutout` refreshes the paused frame on
  `.analysisDidPublish` for a `masks` or `foreground` publish in its own
  document's cache folder (spec §11 CO-22 (d), CO-107); its observer is one statement in the frozen
  file's `viewDidLoad`, beside `cursorTrackDidLand`'s. It also holds Clip ▸
  Remove Background (`toggleRemoveBackground`, one undo step "Remove
  Background", one base `set_video` per clip, `CutoutStatus.toggleOps`),
  Analyze Now (`analyzeCutoutNow`, `document.analyzeMasksNow()`) and their
  validator arm `validateCutoutAction` (the checkmark on, mixed or off,
  `CutoutStatus.menuState`), one line in the frozen file after
  `validateRetimeAction` (road map creator-jobs CO3, spec §11 CO-30).
- `EditorViewController+Subjects` — View ▸ Show Subjects (road map
  creator-jobs VR1, spec §11 VR-13): `toggleShowSubjects` sets or clears the
  canvas's `subjects` (a `SubjectsOverlay`), view state per window that writes
  no default; `validateSubjectsAction` (always enabled, the checkmark) is
  reached from `validateSeeingAction`'s `default:` arm, so the frozen file is
  not edited.
- `EditorViewController+Panes.swift` — `PaneSplitView`, whose
  `isDraggingDivider` is true only inside `mouseDown(with:)` (AppKit's divider
  drag), and `savePaneSize`: the timeline height and inspector width are saved
  only from a person's drag of their divider, never a window resize, a
  restore or Hide Inspector (#327; since macOS 12 every resize notification
  carries `NSSplitViewDividerIndex`, so that key cannot tell them apart); a
  drag that shows the inspector clears `inspectorCollapsedKey`.
  `adjustInspector` is ⌥⌘I's `adjustSubviews`, which brings a shown
  inspector back inside 280–440 pt.
- `EditorViewController+Timeline` / `+Canvas` / `+Inspector` / `+Toolbar` —
  installing the three panes and the toolbar (transport · timecode — view ·
  Export, nothing else). `+Timeline` holds the delete family, including ⌫
  with a range and nothing selected, which LIFTS, and ⌫ with an action
  selected, which removes the action. With a Transcript view first
  responder holding words, `deleteSelection` and `rippleDeleteSelection`
  forward to the pane first (`transcriptHoldsWords`, `deleteTranscriptWords`
  in `+Transcript`) and both validator arms answer true (spec §11 TX-31).
  `+Actions` selects an action (the playhead to its end FIRST, then
  `document.selectAction`), leaves the mode (esc, `case 27` in
  `handleEditorKey`, false when nothing was selected),
  removes the selected one, and selects what ⌥⌘K, Zoom to Region and Zoom
  Back just added. `+InspectorCommands` holds the two commands the
  inspector made real (Add Action at the playhead, Clip ▸ Transition ▸, the
  no-footage sheet and `transitionPlacement`), a pure move out of
  `+Inspector` (road map creator-jobs TX2a's toll); `+Inspector` keeps their
  validator arm and forwards each playhead move to the Transcript pane.
- `SpeedAudioDrop.swift` — the ×`audio_max` crossing (a trial through the
  core), the question's and the agent note's copy, and its one alert sheet
  (`ask`); every door that sets speed asks through it (#212, §11 #190), and
  `mayCross` takes a `set_action_end` naming `speed` (SR-21 (e)) and an
  `add_speed_ramp` (SR-24). It also takes a `retime_range` (Clip ▸ Retime
  Range…, spec §11 CU-90 (c)). Its crossing is read on `baseline(for:on:)`:
  the project with `split` at each such op's `from` and then its `to`, so a
  split half taken past ×12 counts under the id the core mints. Every other
  caller's baseline is the project. `answerFields(_:)` is the agent keys for
  a crossing already read. `commit` is the one door a person's speed edit
  goes through — the Speed, Speed Ramp, Retime Range and Speed Up Typing sheets' Apply and
  the inspector's commit: `before` runs ahead of the edit (a sheet dismisses there),
  `declined` on Cancel or the no-window beep (the inspector refreshes there),
  and it holds the undo pitfall's one comment (#359). `commit` plans
  `CaptionRetime` first and applies `ops + plan.ops` as one step named by
  `plan.undoName` ("… and Re-time Captions", spec §11 SR-27).
  `EditorViewController+SpeedAudio` holds the Speed section's and the rate
  stretch's doors; the latter ends the live edit BEFORE asking (an autosave
  must never write a speed Cancel then takes back) and re-applies the
  frozen file's `lastLiveOps` on Set Speed, so it reads `ProjectDocument`'s
  `private(set)` `liveEditBase`. `timelineLiveUpdated`/`timelineLiveEnded`
  are also the inspector's live closures (the Clip tab lane's band drags),
  and `timelineLiveEnded` adds the caption re-time as one more live tick
  before its crossing test; `timelineDragUpdated` is the clip drag's tick:
  a list of more than one op is tried through `SwitchAngle.Trial` and
  dropped whole on a refusal, so a refused drop past the lanes leaves no
  empty track; `+Actions`' `removeSelectedActionCommand` appends the plan
  too.
- `+AddClips` (Add Text / Add Shape: the front track, else a new one;
  `addGeneratedClip` is internal and takes `grouped:` — `performGroupedEdit`
  when the edit lands outside the menu's event, as a panel's completion does;
  `static generatedClipOps(in:_:)` is the track choice alone, which
  `insert_graphic` uses),
  `+GraphicMenus` (Insert ▸ Graphic… — `showGraphicBrowser`, the ONE
  `presentAsSheet` of `GraphicBrowserSheetController` — and the browser's
  From File…, File ▸ Add Font/Image to Graphics…; `insertGraphicFromFile` is
  no longer an action, the browser calls it; the sheet's Insert runs in-event
  through `applyEdit`, the panels through `performGroupedEdit`; the shared
  bodies `insertGraphic(from:grouped:) throws` and
  `insertProjectGraphic(named:grouped:) throws` delegate to
  `ProjectDocument+GraphicInsert.swift` and show no dialog, and a module that
  does not compile stays on disk and places nothing — G-16; a file that is not
  UTF-8 is refused by name before anything is written (#75); Add Image to
  Graphics…'s body is `addGraphicImage(from:) throws` (no panel), which
  shows `showGraphicNotice`'s informational sheet when the picture was
  renamed, G-23 (d); its `validateGraphicMenuAction` answers the four and
  forwards every other action to `validateGraphicFileAction`),
  `+GraphicFiles` (File ▸ Rename Graphic…, Delete Graphic… and Restore
  Graphic Version…, spec §11 G-30: three `@objc` actions, the ONE
  `presentAsSheet` of `GraphicFileSheetController`, in
  `presentGraphicFileSheet`, which beeps when the item has nothing to
  offer, and the validator arm `validateGraphicFileAction` — something to
  list, and for Rename no nest open; Rename and Restore open on the ONE
  selected clip's graphic when it is a row, a deleted one included, and
  Delete always on the first; nothing there writes a file or applies an
  op),
  `+Clipboard` (⌘X/⌘C/⌘V over the `com.kgalligan.framejob.clips` pasteboard,
  the `paste` op's payload; ⌥⌘V Paste Attributes with no `groups`; and
  Edit ▸ Paste Graphic Properties, whose `@objc` action
  `pasteGraphicProperties(_:)` lives here and sends ONE `paste_attributes`
  with `groups: ["graphic"]` and `skip_missing` (spec §11 G-32). Every reader
  and writer takes its `NSPasteboard` as a parameter, the general one by
  default, and that action reads a pasteboard SENDER in place of the general
  one (a menu sends its `NSMenuItem`), so a probe drives all of them over a
  private pasteboard),
  `+Edge` (slip, roll, close gap, insert, overwrite, the `,` / `.` nudge —
  with an `extension TimelineView` because the two ⌥⇧ drags begin there),
  `+Identity` (Rename ⇧⌘R, the Label submenu over `ClipLabel.allCases`),
  `+Nest` (⌘G / ⇧⌘G), `+NestScope` (⌘↓ / ⌘↑ and the double-click that enters
  a nest; the three marker commands validate OFF inside one, because a
  nest-local tick sent unscoped would land at the wrong project time;
  `finishScopeChange` lands the player through `Playback.seekAfterRebuild`,
  never `setPlayhead`),
  `+Matte` (Track ▸ Matte, `setTrackMatte`, spec §11 MT-7: the current
  track's mode, undo "Track Matte"; its checkmark is the validator arm beside
  Solo's in `+Identity`),
  `+Motion` (Clip ▸ Motion ▸, one `set_video` PER CLIP; inactive stored edge
  titles refreshed at validation), `+Assistant` (`assistantSession()`: the
  window's live session or a new one, stored in the frozen file's
  `assistant` — spec §11 AI-4 — and closed by the window's `willClose`; its
  `onEvent` is set there, the ONE line that feeds `assistantTranscript`, which
  `assistant_tab_proof.py`'s mutant deletes. Road map 13 P2: that line is
  `assistantEventHandler(spendFolder: AssistantSpend.folder())`, the spend
  folder resolved once per session; the handler feeds the transcript and
  records each `cost` in the ledger, a ledger failure being at most one
  transcript note per session. Road map 12 A2 added the tab's
  glue: `installAssistant(on:)` from `installInspector`, `attachAssistant`
  wiring the view's five intents as one-line forwards, `assistantRefresh()`
  — run LAST in every path that can change the phase or the question, since
  `AssistantSession.send` goes busy and emits nothing, and the Assistant tab's
  dot's one writer (`inspector?.showAssistantBadge`, AI-19) — `assistantSend`
  (false = not taken, the composer keeps the text), Stop, Allow/Deny, Clear,
  View ▸ Assistant ⌃⌘A `showAssistant`, and `assistantConfigurationDidChange`,
  whose first arm writes a `settings` change to the live session
  (`updateSettings(settingsJSON())`) and returns, and which otherwise ends the
  conversation with a note on a Settings key or model change;
  the frozen file stores `assistantTranscript` and a weak `assistantView`),
  `+Export` (the
  dialogs), `+SaveFrame` (⌥⌘E; renders off-main on `frameGrabQueue` through
  `renderFrameReported` with `frameCutoutWait` and `retriesFilters`, and after a successful save
  with a cut-out clip drawn whole shows the informational "Saved without
  Remove Background" sheet, spec §11 CO-22 (f), or for a written filter not drawn "Saved without a
  filter" (WF-30 (d)); passes no burn-in; its save
  panel's accessory view is `SaveFrameOptions.swift`, a pure move, road map
  creator-jobs CO2b's toll), `+PreviewQuality`, `+Eyedropper`, `+Qualifier` (Pick from Canvas,
  spec §11 GR-13) and `+ZoomRegion`.
- The three modal canvas modes (`+Eyedropper` and `+Qualifier` on
  `CanvasPickOverlay`, `+ZoomRegion` on `CanvasRegionView`) install a bare view
  over the canvas whose PRESENCE is the mode, through `armCanvasMode`, which
  ends every OTHER armed mode first; a fourth mode inherits that by being
  installed at all. Both overlays subclass `CanvasModeOverlay`
  (`+Eyedropper`), which owns Esc, the crosshair, the hint pill and
  `detachCallbacks`, and every mode is torn down by `dismissCanvasMode`,
  which hands on the keys only when the mode held them or nobody did, to the canvas while a
  selected clip is drawn and else to the editor (spec §11 #781);
  `syncRegionMode` and `syncStageAim` run on every playhead move too;
  a pick maps its press through `pickedCanvasPixel(atWindow:)`, a region
  through `canvasPixel(atWindow:)`. The region frame reads the EVALUATED props (the opposite
  of every session in `CanvasSessions.swift`) because a region is drawn on
  what is on screen; ⇧ during the drag chooses `fill`. Their overlays sit
  above the canvas's region grips (CI-16) and take every press while armed;
  the outlines stay drawn under them.
- `EditorWindowController.swift`, `WelcomeWindowController.swift`,
  `AppDelegate.swift` (+`Menus`, +`ClipMenus` — the Clip menu's submenus, Add
  Background, Transition, Motion, Look and Label, a pure move out of `+Menus`,
  grading GR1, then Camera Layout (CO6) and Switch Angle with
  `SwitchAngleMenuFiller` (SW1), and Voice (#390, AU-158) — +`ViewMenu` — the View menu and its Timeline Track Height
  and Preview Quality submenus, a pure move out of `+Menus`, creator-jobs
  CJ0c — +`Recording`, +`Updates` — Frame Job ▸ Check for Updates…
  and the Sparkle updater, compiled only under `FRAMEJOB_UPDATER`
  (Distribution, spec §11 PUB-6..PUB-9) —, +`GraphicMenu` — the Insert
  menu's builder (Adjustment Clip first, then Graphic ▸), File's three graphic-file items (`addGraphicFileItems(to:)`,
  called once from `fileMenu()` right after Add Image to Graphics…: a
  separator, then Rename Graphic…, Delete Graphic… and Restore Graphic
  Version…, no key equivalents, spec §11 G-30) and Help ▸ Graphics
  Reference, `showGraphicsReference`, on the delegate), `HelpSite.swift` — the
  documentation site's address and Help ▸ Frame Job Help's action,
  `showHelpSite`, on the delegate (never `showHelp:`, which `NSApplication`
  answers first; spec §11 PUB-14) —, `main.swift` — the window,
  the no-document window, the launch/terminate flow and the whole menu bar
  (spec §9). Menu items are nil-target selectors down the responder chain.
  `AppDelegate.swift` binds the agent socket at launch, then calls
  `ProjectDocumentController.complainUnlessShared()`, and releases the
  socket at quit; at quit it refuses while an Export… progress sheet
  writes, after `ExportProgressSheetController.revealWriting()` brings it
  back (spec §11 #477). Copy MCP Command is Settings' MCP pane's (`MCPSettingsPane.swift`,
  spec §11 MC-7); there is no Tools menu.
  `main.swift` calls `CodecLibraries.probeIfAsked()` straight after
  `DecoderSupport.enable()` (it prints the bundled encoders' versions and
  exits under `-RCCodecProbe 1`, in every configuration, spec §11 CX-4), then
  `ProjectDocumentController.install()`, and `AgentCatalogSnapshot.writeIfAsked()`
  straight after `AgentLane.prepareAtLaunch()`, at `#if` depth 0.
- `ProjectDocumentController.swift` — the app's `NSDocumentController`
  (spec §11 #234), made once by `main.swift` before any other can be (the
  first one instantiated is `.shared`); no other product file instantiates
  it. Its overrides of the two public asynchronous opens count, per
  `AgentServer.canonical` path and on main, the opens AppKit has in flight:
  one added before `super`, one taken off in the completion before the
  caller's runs; a reopen with no URL is not counted. `isOpening(url)`
  (main only) is what `open_project`'s two main-thread steps and
  `refuseHeldPath` ask; it answers false when `.shared` is not this class,
  which is every proof probe but `agent_open_probe.swift`, which subclasses
  it (so it is not `final`). A launch whose shared controller is not this
  class logs `Frame Job: `; `agent_socket_proof.py`'s `no-controller` mutant
  removes the `install()` line and must fail Z1. A `.fjgraphic` URL never
  reaches `super`: it goes to `GraphicImportSheetController.open(packageAt:)`
  (spec §11 G-47) through
  `whenSettled`, which waits until launch and any reopening (restored
  untitled projects counted apart from #234's per-path count) are done, then
  picks the front project or opens one untitled project.
- `GraphicLink.swift` · `GraphicLinkDownload.swift` ·
  `GraphicLinkController.swift` (+`App`) · `AgentServer+GraphicLink.swift` —
  a `framejob://graphic?src=<https URL>` link (spec §11 G-49, #385).
  `GraphicLink` is pure: the link's grammar (`parse`), the address rule for
  `src` and every redirect (`allows`: `https`, no credentials, a public host
  NAME tested as `URL.host` lowercased), the fetched file's name, and
  `Policy`, whose `loopbackHTTP` exists only under `FRAMEJOB_DEV_TOOLS`.
  `GraphicLinkDownload` is the one GET: an ephemeral delegate session (no
  `async`), redirects held to `allows` and counted, status 200 only, one
  response only (a multipart body's second part is refused), the cap at the
  headers and in the body, the idle timeout URLSession's and the total a
  timer of its own, the body streamed to `<tmp>/FrameJobLink-<UUID>/<name>`;
  the first refusal wins and removes the folder; state on the delegate queue
  only. `GraphicLinkController` (Foundation only, every value an initialiser
  parameter, so `graphic_link_probe.py` builds these three files alone) is
  one link's course: parsed, one fetch at a time, handed on, the folder
  removed after the hand-off's read, one `report` per call. `+App` is the
  app's side: `shared`, the `kAEGetURL` handler `install()`ed from
  `applicationWillFinishLaunching` — never `application(_:open:)`, which
  would take every Finder open from `NSDocumentController` — the scheme from
  the bundle's `CFBundleURLTypes`, the dev switch from the argument domain,
  the hand-off to
  `GraphicImportSheetController.open(packageAt:origin:onRead:)`, and
  `showAlert` (a sheet on the front project's window, else application-modal
  and then the Welcome window when nothing is open; its two sites are in
  `capture_spike/inventory.json`). `AgentServer+GraphicLink.swift` is the dev
  tool `open_link`, off main (`devOffMainTools`), with its own reader in
  place of the alert.
- `EditorWindow.swift` — the editor's `NSWindow` subclass: its `sendEvent`
  routes a bare Space to play/pause unless the first responder types or
  presses on it (spec §11 K-1), so Space never beeps when focus has fallen
  to the window. A new text-taking or Space-handling view must be added to
  `SpaceKey.route` and to `tools/proof/space_key_probe.swift`. Before that
  it asks `TextFocus` (K-4): typing is focus-averse, so a mouse-down outside
  the text being typed in (its host: a field editor's field or the
  `OptionFieldControl` framing it, else the text view's scroll view), Tab
  (unless Full Keyboard Access is on) and a Return in a field editor hand
  first responder to the content view first; a key that leaves is spent, a
  click is then delivered. A field commits through its own end-of-editing
  path, so a new field needs nothing here — but one whose Return must do
  more than commit cannot rely on Return reaching it in this window, and a
  multi-line view routes its own Return through `TextEditKey`
  (`tools/proof/text_focus_probe.swift`).
  The one field whose Return is its own is the Transcript tab's find field
  (spec §11 TX-37 (e), TX-43): `sendEvent` asks `TextFocus.keptReturn` first
  and hands a `TextFocusKeepsReturn` field the key as a `KeptReturn` (Return
  next, ⇧Return previous, ⌘Return select), and the window's
  `performKeyEquivalent(with:)` asks it too and takes ⌘Return alone, and only
  while the window is key (spec §11 TX-48; `keyWindowStandIn` is the probe's
  stand-in for `isKeyWindow`, never set by the app), because
  `NSApplication` offers a ⌘ key to the key window's key equivalents before
  `sendEvent`; and `TextFocus.host(of:)` answers an enclosing `TextFocusHosting` view, so a
  press on the find bar's own buttons keeps the typing.
  `EditorKey.nudge` is which way a key nudges on any layout, from what it typed, types alone and
  types with ⇧ (spec §11 #777), asked once `handleEditorCharacter` has declined;
  `EditorKey.isBare` is the bare-key map's modifier rule (⇧ ⇪ always;
  `.numericPad`/`.function` on function-key scalars; never ⌘ ⌥ ⌃), read by
  `handleEditorKey` (#61). `CanvasKey.isPlain` is the canvas keys' modifier
  rule (⇧ ⇪ and the keypad and fn flags) and `CanvasFocus` hands the keys
  back on a press outside the canvas (K-5). Its `close()` gives the editor up
  after `super.close()` (`contentViewController` to nil), aborting a field
  editor's edit first so nothing commits into the closed document (spec §11
  #592, `document_close_probe.py` P5–P7).

**Timeline.**
- `TimelineView.swift` (frozen) · `TimelineLayout.swift` (every ticks ↔
  points ↔ lanes conversion; `rowTop` is a prefix sum because S/M/L drives
  real heights per track KIND) · `TimelineBar.swift` · `TimelineClipDrawing.swift`
  (a clip is ONE object: body, name strip with the kind symbol, label dot,
  motion wedges for active edges only, filmstrip under a tint wash, waveform, grips on the
  selected clip, hatched transition zone, the link glyph after a linked
  clip's kind symbol; a track paints in three passes — bodies, transition
  zones, selection rings (`drawClips`, #66), the last also drawing the dashed
  accent echo ring on each selected clip's partner (spec §11 AU-97) — because
  a zone lies inside the PREVIOUS clip's body) · `TimelineSessions.swift`
  (drag, trim, slip, roll sessions, and the header drag's, whose `lineRow` is the gap it lands in,
  spec §11 #780; `TrimSession.alone` and
  `RollSession.alone`, so a linked SOUND half's edge moves alone, spec §11
  AU-93, and `ClipSnapshot.isLinkedSound`) · `TimelineView+Rename` (the one inline editor
  for clips, tracks and markers; it drops an unchanged and an empty commit,
  follows its target through relayout, and ends with its commit DROPPED when
  the target is gone or on Escape; a commit goes through `onGroupedEdit`
  (`performGroupedEdit`), so a rename is its own undo step even when the
  mouse-down that ended it edits too (#69)) · `+TrackMenu` (the right-click
  menu on a header or an
  empty lane: the header's five switches — the four toggles, checked, and
  Mix…, the fifth, which opens the track's mix popover — the Matte
  submenu (spec §11 MT-7), and Remove Track through
  `onRemoveTrack` to `removeTrackCommand`, which asks when clips would go;
  a clip hit answers no menu) · `+TrackMix` (the track's mix
  popover, spec §11 AU-105, AU-155: `showTrackMix(_:)`, one `NSPopover` per timeline —
  a static table keyed by the view, since `TimelineView.swift` is frozen —
  anchored on the header's fifth switch, lit by `TrackSnapshot.mixIsSet`,
  editing through the timeline's live
  trio and `onEdit`, refreshed on its document's `.projectDocumentDidChange`,
  closed when its track is gone, told `inNest` when a nest is open; its
  content is `TrackMixView.swift`:
  `TrackMixViewController` (Volume in dB, Pan −100…100, Reset of all four
  — only volume and pan inside a nest), `TrackMixEdits` and
  `TrackMixLevel`, the dB rail, −60 Off … +12; and `TrackMixDynamics.swift`,
  its Compressor and Limiter sections under Pan, each control writing the
  whole object through `set_track` as one undo step, disabled in an open
  nest) ·
  `+Candidates` (Remove Silences' wash, drawn not
  overlaid) · `+DuckCurve` (`drawDuckCurve`, a speech ducker's 1 pt yellow
  line over its audio region from `TimelineView.duckCurves` — the frozen
  file's one stored property for it, set in `refreshTimeline` beside
  `sourceMaps` — drawn after the waveform; spec §11 AU-113) · `+GateLine` (`drawGateLine`, hide
  while silent's teal line over a gated clip's video region from `TimelineView.gateCurves`, after
  the audio block; spec §11 CO-93) · `+VolumeLine`
  (the volume line on the timeline, spec §11 AU-81, AU-82, AU-84:
  `volumeLineGeometry` — what the drawing and the hit both read —
  `drawVolumeLine`, called after the duck line by `TimelineClipDrawing.swift`,
  with the drag's readout, `volumeLineHit`, asked by `hit(at:)` before the
  clip body, and `beginVolumeLine` / `continueVolumeLine` / `endVolumeLine`
  over the frozen file's `volumeLines`, set by `refreshTimeline`, and
  `volumeDrag`; its model is `VolumeLine.swift`, AU-80…AU-84: `VolumeScale`,
  the dB scale, +30.103 dB at the top and −60 at the bottom; `VolumeLines`,
  one handle's plan decoded lazily once, each clip's ramps cut to its audio
  segment, and `gain(at:in:)`; `VolumeLineTarget` and `VolumeLine` — what a
  drag edits, the ops a ⌥ point is made of, the drag's arithmetic, the
  readout; `VolumeLineSession`; and `TimelineHit.resolvingVolumeLine(flags:
  clicks:)`, which sends ⇧ and double-clicks on the line to the clip's arm) ·
  `+NestScope` (the breadcrumb, painted LAST in the ruler's
  corner so it stays above the header column when scrolled) · `+Matte` (spec
  §11 MT-7: `TimelineMatteTag` — the header tag's words, dimmed with no
  target, on its own line when the row has room above the toggles, else
  right-aligned on the name's line, and there `fitted` to "Matte" alone when
  the name would keep under 40 pt; `textColor` / `fillColor`, an undimmed
  tag's words `DS.textStrong` over the accent tint, never the accent itself,
  a dimmed tag's `DS.textMuted` over a fainter tint; `drawMatteTag` answers
  the words and box it drew; `drawMatteLane` — a matte lane's body passes in
  one transparency layer at 0.5, dashed accent outlines, and the accent
  bracket to its target at `pinnedX + headerWidth + 2`, repainted on scroll
  by `invalidateMatteBrackets`, which `pinFloatingBands` calls) ·
  `TimelineActionBands.swift` (each clip's action lane under its name strip,
  the band hit — `actionHit`, which `hit(at:)` asks AFTER the fade handles,
  since on an audio-only clip they sit inside the lane, and BEFORE the edge
  grabs, answering `.actionEdge` in a band's grip and `.action` in its body
  over `actionBandHit`, where the band painted on top (last in time
  order) wins — the selected span's wash down the body and its shade on
  the ruler) · `TimelineActionDrag.swift` (spec §11 CI-11: the band drag's begin/continue/end bodies, the hover, the cursor
  rects and the ghost with its HUD; `TimelineView.swift` keeps
  `actionDrag`, `bandHover`, one arm per gesture phase, a draw call, a
  cursor call and three one-line overrides on `TimelineContentView`).
  `ActionBands.swift` is what the timeline and the Clip tab's lane share:
  time order (an action's NUMBER is its index there plus one), the label's
  keys (`graphic.props` keys included, and `speed`, SR-21 (d)), the zoom test (an empty
  `graphic.props` does not stop `isZoom`; an end naming `speed` does), the 5 pt `grip` and `gripEdge` (none on a band 15 pt
  wide or less), `curvePath`, the band cursor rects `addGripCursorRects`
  (both lanes' drags), and the ONE band painter — hover and grips are its
  `hovered:` argument, never a second painter.
  `RateGraph.swift` is the ramped clip's rate line both lanes draw after
  their bands (SR-26): `points` maps the core's `SourceMap.rate` to the
  lane, linear from the clip's slowest to its fastest, nil when the rate
  never moves; `draw` is its ONE painter; `bandCurve` drops a selected
  Speed band's ease stroke while the line is drawn. No rate is computed
  here.
  `ActionDragSession.swift` is the ONE session both lanes drag a band with,
  in clip time: frame snap, the two walls the core's refusals name, one
  `set_action` of start AND duration per tick, "Move Action" / "Resize
  Action", the HUD's text (of the session `placed(in:)` the project's own action, spec §11 #771),
  and the HUD and ghost painters. It is only ever
  built for an action with a positive duration (`duration: 0` is invalid
  input to the core, not a refusal; no opened project holds one).
- `ClipLabel.swift` — the ONE home of the label and marker colour
  vocabulary; the core stores names unvalidated, so an unknown name draws in
  `DS.textStrong`. `ClipKindStyle.swift` — the ONE mapping from a clip to its
  tint, symbol and kind word; it asks whether the FILE has pictures AND
  `enabled.video` (the Detach switch) is on, so a detached clip reads as audio.

**Canvas.**
- `PreviewCanvasView.swift` (frozen, 1073 lines) · `CanvasSessions.swift` ·
  `CanvasEyedropperSession.swift` (a pure move out of it: the chroma pick and `bared(_:)`, the copy
  of the project it reads, each keyed clip with its geometry and none of what else changes a colour
  or lets one through, on the base and on its actions' ends, adjustment clips off, a hidden one of several left hidden, spec §11 #753)
  · `PreviewCanvasView+TextEditFrame.swift` · `+TextEditKeys`
  · `PreviewCanvasView+Keys.swift` — the picture at
  document size and the handle gestures. All coordinate mapping goes through
  `viewToCanvas` / `canvasToView`, and every handle maps through
  `AVPlayerLayer.videoRect`, which is the aspect of the BUFFER — the reason
  Preview Quality must keep the canvas's exact aspect. `+TextEditFrame`
  sizes the on-canvas text editor after every keystroke from the SAME
  measurement that sizes the applied box (`LayerRenderers.measuredSize`
  placed by `canvasRect`); never give the editor a second sizing rule, or
  the text jumps at apply (kpgalligan/framejob#36). It also STYLES the editor
  from `LayerRenderers.textAttributes` at the box's view scale (spec §11 K-3):
  the render's font, kern and paragraph style, the editor's own ink.
  `+TextEditKeys` is the
  editor's keys (spec §11 K-2): bare Return applies, a modified Return is a
  newline, Esc over changed text asks Cancel · Revert · Apply in a sheet
  whose Apply goes through `performGroupedEdit` (a sheet completion is
  outside an AppKit event). Its `textCommitOp` is the one op both canvas
  commits send (Return or blur, and the sheet's Apply), through
  `TextPatch.contentEdit`, so a timed page whose count changes lands
  untimed (W-2). `+Keys` is the canvas's keys: `handleKey`, `handleKeyUp`,
  `handleCropKey` (Esc, Return, keypad Enter leave crop mode from
  `handleEditorKey` too, K-6) and `primaryRefusesCrop`, K-7.
- `PreviewCanvasView+Obscure.swift` — the selected clip's obscure regions on
  the canvas (spec §11 CI-16): outline, centre and eight resize grips drawn
  through the layer's transform; hit test after the layer's own handles
  (`CanvasHit.yieldsToObscureGrip`), no grip while the target's start list
  and the drawn list differ in length (`obscureStartList`); cursor rects.
- `SubjectsOverlay.swift` — Show Subjects' drawing (spec §11 VR-13), hung on
  the frozen `PreviewCanvasView`'s one stored `subjects` (its `didSet` redraws
  the overlay) and one draw call after `drawObscureRegions()`: the primary
  box's clip's cached `faces` and `subjects` boxes at the playhead's forward
  source tick (`TimelineView.sourceTime` with the source map and
  `ReverseMirror`), placed in the layer's uncropped rect through its rotation
  and clipped to its crop, else "Not analyzed — Clip ▸ Follow Subject…
  analyzes it" (VR-29 (j)). It NEVER calls
  `analysisRequest`, `want` or `cacheDirectory`; it reads under
  `intendedCacheDirectory`, memoised per kind on CO-25's key (marker inode,
  size, mtime; the media, its URL, its LUT's URL), and drops the memo on an
  `.analysisDidPublish` of `faces` or `subjects` in its document's folder.
- **Two source-pixel frames** (spec §11 #827): a STORED region or spotlight
  counts from the whole picture's centre, the zoom band, `sourcePoint` and the
  shader from the cropped one's. `CropInsets.regionShift` is the one
  difference: `CanvasLayerBox.canvasPoint(region:)` and `CompositorEffects`
  take it off, Place on Canvas puts it on.
- `CanvasObscureSession.swift` — the region-grip drag (spec §11 CI-16): the
  whole `video.obscure` list with one entry replaced, through
  `CanvasEditTarget.op(video:clip:)`, travel read through the box on screen
  (`sourcePoint`), one "Move Region" / "Resize Region" step.
- `CanvasEditTarget.swift` — what a gesture edits (spec §11 CI-13): the
  base, or the selected action's END state. It reaches the canvas as
  `editTarget` through two writers, `refreshCanvas` and
  `canvasPlayheadMoved`, and a gesture captures it at mouse-down as
  `gestureTarget`, which every tick writes through; the sessions' `ops(to:)` /
  `op(to:)` ask it for `set_video` or `set_action_end` (and `set_text` for a
  text clip's width), and every `begin*` and the nudge start from
  `start(of:in:)` — one `clip_state` at the action's end, decoded through
  `InspectorBinding.decode`. A shape's box scale is `.base` whole
  (`forScale(of:)`): `set_shape` has no action form. With no action
  selected a gesture goes to each written clip's first-frame cut when the
  cut holds a key it writes (`holding`; a multi-selection's in `held`, spec
  §11 CI-17, #529), and a cut also writes the base (`heldTarget`); past a
  finished action that is not a cut and holds a key the
  gesture writes (a text clip's side handle writes only its width), a
  gesture whose clip is the whole selection refuses, on its first drag tick
  (a nudge at once), naming the action's lane number, through `onRefuse` →
  `canvasRefused` (spec §11 CI-19). `VideoPatch.held(by:cutoutBase:)`
  never sends a whole or null cutout to a cut, only those of its
  background, edge and feather that differ from the clip's base cutout
  (spec §11 #540).
- `CanvasLayerBox.swift` — a pure move out of `CanvasSessions.swift`; a nest
  clip's one box from the recipe's `nest`, hit on the pictures inside it. A box
  is `filmed` when a level of the recipe is its clip's (ST7): its `quad` is its
  cropped rectangle through `CardProjection` (`CanvasLayerBox+Outline.swift`),
  `corners`, `contains` and `bounds` read it (a filmed box with no quad has
  `.null` bounds, which snapping skips), and `takesHandles` (`!locked && !filmed`) is
  what `PreviewCanvasView`'s handles, cursor rects, inline editor, crop
  (`primaryRefusesCrop`), region grips and Show Subjects read; a nest picture
  carries the quad of a layer drawn into a level.

**Inspector.**
- `InspectorTab.swift` — `InspectorTab` (Clip, Media, Document, Transcript,
  Assistant — five tabs, spec §11 TX-20; the raw value is the strip index, so
  the Assistant is 4), the three kind tests the Clip tab's
  sections are chosen by, and `showsPicture`, pixels AND the picture on, which the timeline's marks
  and the Clip menu's picture commands ask (spec §11 #772); a pure move out of `InspectorPane.swift` (road map
  12 A2) before `assistant` was added.
- `InspectorNameField.swift` — a pure move out of `InspectorPane.swift`:
  the one-line name field, drawn by `InspectorNameFieldCell` as the value
  field is (spec §11 SH-3); its placeholder is kept off the cell, which draws
  it at rest and under an empty field editor, so the field editor draws none
  (#199). Esc and the text focus gave it as in `InspectorLabels.swift`.
- `InspectorLabels.swift` — a pure move out of `InspectorPane.swift` (speed
  ramps SR5-0): the small labels and fields every section uses,
  `InspectorRowLabel`, `InspectorMixedBadge`, `InspectorTimecodeField`,
  `InspectorNoteLabel` and `InspectorTextArea` (whose text view routes K-2's
  Return, applying by handing first responder to the content view, K-4). A
  field that commits when it is left writes only text somebody changed: it
  keeps the text focus gave it (`focusText`, here and in
  `OptionFieldControl` and `InspectorNameField`), since that text is rounded
  and the value may have changed under it (spec §11 #746). Every one of them
  drops its typing on Esc: the stored value back, then the content view first
  responder (#749).
  `InspectorNoteLabel(wraps:)`
  with `wraps: true` is the one wrapping note: Motion's zero-duration note,
  Speed's silent-audio note and the Clip tab's matte note (#358).
- `InspectorViewController.swift` (frozen: the tab strip, and the PINNED
  container between it and the scroll view that hosts a pane's
  `pinnedBlock`, one generation retired like the strip; the FOOT container
  under the scroll view, collapsed at priority 1 like the pinned one, which
  hosts `refusalStrip`, and the first line of `refresh(isLive:)` that
  clears a stale refusal; `selectClipSubTab`
  is a sub-tab pick's one refresh, and `refresh(isLive:)` calls
  `ClipPane.forgetSubTab()` whenever the selection's ids change, spec §11
  CI-5; a changed selection switches to Clip only from the Media and
  Document tabs, never from the Assistant tab, and `clipPicked()` from any,
  spec §11 AI-14; never from the Transcript tab either, and `clipPicked()`'s
  first line keeps the Transcript tab and calls `TranscriptPane.reveal`
  (spec §11 TX-20); `pane(for:)` makes `TranscriptPane` for `.transcript`;
  `onAssistantView` hands the editor the Assistant tab's view;
  `assistantBadge`, the Assistant tab's question dot, installed over the strip
  as the root's last subview, spec §11 AI-19)
  · `InspectorClipView.swift` (the inspector scroll view's clip view,
  installed first: a width change re-lays its document view, so a pane follows
  an autohiding legacy scroller, #142) · `InspectorRefusalStrip.swift` (spec
  §11 CI-10: "Refused: " and the
  core's sentence verbatim, remembered with the `editedProject` handle it
  was shown under and cleared on the first refresh under another handle or
  a click; `showRefusal` is the editor's forward of
  `projectDocumentDidRefuse`; its second form, spec §11 AU-169, is a
  measured press's `AudioMeasureNotice` as it is, no prefix and no beep,
  its tooltip every clip on a line: `showNotice`, the forward of
  `projectDocumentDidNote`) · `InspectorTabBadge.swift` (spec §11 AI-19: the
  Assistant tab's question dot, a passive view over the tab strip — `hitTest`
  nil — mirroring `PanelTabsView.tabRect`'s arithmetic, since `Controls.swift`
  is not forked; the dot sits right of the title while it fits there, else
  RAISED at the title's top-right corner (`y = max(1, title.minY −
  diameter)`, spec §11 AI-19 as TX-20 amends it); `showAssistantBadge(_:)` is its inspector-side setter) ·
  `InspectorPane.swift`
  (the pane base — `pinnedBlock` is the header `makeHeader()` built, never
  stacked; `commandButton(_:_:toolTip:enabled:)`, every section's one-click
  command button such as Crop on Canvas or Detach Audio, #358 — and
  `InspectorBinding` — the one place that knows the fields read the
  SELECTED action's END state
  (`action(_:)` answers the selected action and never consults the playhead;
  `evaluated(_:)` asks `clip_state` at `clip.start + action.endTime`, spec
  §11 CI-2, or in `at(.start)` / `at(.playhead)` at the action's start or
  the playhead, over a cache keyed by clip and `ReadMode`; `.defaults` is
  what a row resets to — `VideoProps.identity`, `AudioProps()`,
  `TextProps()`, `ShapeProps()` — with no FFI and no cache entry, CI-9;
  `anyClip` / `eachClip` ask or write each selected clip as if it were alone, and **an explicit
  `differs`, or a row default built by hand, goes through them** (`InspectorRowDefault.perClip`),
  spec §11 #758;
  `graphicProps(_:)` — a graphic clip's props in the binding's mode (the END with an action
  selected, the stored props with none), `[:]` in `.defaults`)) ·
  `InspectorRows.swift` (a pure move out of `InspectorPane.swift`, B87: the row builders, whose
  four typed ones derive a row's DEFAULT from its own `read` and `ops` unless `resets: false`;
  `inspectorRow(discrete:)` makes a row discrete — "at end" — when its control is none of the
  popup, checkbox or segmented control: the graphic string row and the Text tab's Content area;
  `inspectorColorRow(discrete:)` for a colour that switches at an action's end (a cursor's
  ripple colour, CU-40);
  a row's widest `OptionPopupControl` — or, in a row with none, its widest
  `OptionCheckboxControl`, clipped to its bounds so its title stops at its edge — holds its
  intrinsic width only at compression resistance 749, below the one-line tag's 750, so a keyed
  row short of room narrows that control and never the tag (O8, G-34 (l): Font ▸ Family, a
  filter's and an obscure region's kind, a module's boolean with a long label); and an
  `InspectorNameField` — a graphic's one-line string, a marker's name — takes the row's width,
  hugging at 1 with no trailing spacer and resisting compression at 248, below the tag (G-48)) ·
  `InspectorSlider.swift` (`InspectorSliderControl`, a pure move: the 7 × 11
  block knob snapped to device pixels (CI-6) and, keyed, the mint segment
  from the action's start value and the coral playhead tick; it maps and
  draws through `InspectorRail.swift`, which `WheelStripControl` shares, the
  keyed knob's ink passed in: textStrong here, CI-6, the action ink there,
  §4.3b, #358) ·
  `ColorWheelControl.swift` (`ColorWheelControl`: a hue disc drawn at
  `hueRotation` 103° so each hue sits near its vectorscope target, its 7 × 7
  square puck dragged as a live edit by the pointer's delta, ⌥ a tenth, clamped
  to the rim, double-click resets the push; spec §11 GR-11) ·
  `WheelStripControl.swift` (`WheelStripControl`: the master strip with the
  slider's knob, a press on the knob grabs it, elsewhere jumps, ⌥ drags relative
  at a tenth, double-click resets, one undo step on or off the knob, #272;
  its rail is `InspectorRail.swift`'s) ·
  `CurveEditorView.swift` (`CurveEditorView`: the curve plot in its channel's
  domain units — grid, diagonal (a hue curve's neutral line over its spectrum
  strip), the other channels of the same domain faint, 7 × 7 square points; a
  press adds a point on the curve and drags it, ⇧ locks the drag to an axis,
  ⌫ or a double-click deletes, the arrows nudge, through `press` / `drag` /
  `release` / `key`, and the hover readout through `hover(at:)` /
  `readout(at:)`; first responder only while a point is selected; its
  `CurveEditorState` is `VideoPane+Curves.swift`'s, kept on `ClipPane`; spec
  §11 GR-12, GR-32) · `CurvePlotDecor.swift` (what the plot draws besides its
  curves: a hue curve's grid and spectrum strip, and the readout's text and
  label; spec §11 GR-32) ·
  `RangeStripControl.swift` (a qualifier range's strip: knobs for the edges,
  squares for the softness, the body moves it, ⌥ a tenth, each a live gesture;
  spec §11 GR-13) · `InspectorBinding+Lists.swift` (spec §11 #723: Add Filter,
  Add Region, Place on Canvas and both Removes, as a `ListEdit` made on the
  clip's OWN list and on its action ends' in one undo step, with both Resets;
  `canAdd` asks for room at every end, `canRemove` that the list shown has the
  clip's count; `shownCentre` is where Add Region and the Spotlight checkbox
  put a new one, spec §11 #827. **An add or a remove never goes through `ops(video:)`**,
  which routes a whole list) · `InspectorBinding+Writes.swift` (a pure move: a write with
  an action selected goes to `set_action_end`, with `structural(video:for:)` the
  exception that sends a `filters` or `obscure` list of a different LENGTH, or
  `motion`, or a `cutout`'s presence (a whole one or null, spec §11 CO-30 (b)),
  or a cursor's `smoothing` and `hide_idle` (the clip's, spec §11 CU-40; with the
  defaults stored on a base that has no cursor when an end key is written),
  to the BASE props (the sparse `cutoutPart` animates; a curve never: every
  count animates, spec §11 GR-34), and `structural(audio:for:)` the one that sends pan, mono,
  compressor, noise reduction, the limiter (AU-21), voice isolation (AU-50),
  the gate and the de-esser (AU-46), the voice effect (AU-140), duck and
  keep-pitch there (CI-3);
  `ops(graphic:entries:clips:schema:)` / `ops(graphic:for:clips:schema:)` are G-34 (l)'s split: the base
  write keeps G-15 (b)'s nulls (`patchProps`), the end write carries the values and the module's schema,
  and an asset is the base's, by CI-3's mechanism; `split` forwards `schema`; on a clip
  with a first-frame cut a video write keeps the cut and the base together (`keepingCuts`,
  spec §11 #530)) ·
  `InspectorSection.swift` (`InspectorSection` with its `id`, `title`,
  `header` and folded `marks` readable — `differs` from an explicit closure
  else the rows' defaults, `editing` the selected action's number when a
  row animates — `clear()`, `reveal()` which writes no preference and is
  instant, the header click's `toggle()`, the collapse animation,
  through `DS.animate(DS.stateDuration)` (unanimated under Reduce Motion,
  spec §11 CI-15; the state is set at once), and
  `didToggle`, called by the header's click alone; and `KeyedReveal`,
  `ClipPane`'s auto-open, CI-8) · `InspectorSectionHeader.swift` (a pure
  move, then CI-9: the `◆N` / ◇ / ⊘, the one trailing slot — Clear while
  editing an action that keys the section, else Reset while it differs —
  `buttonTitle`, and `summaryInk`'s three tiers; the hover band
  (`InspectorHeaderHoverBand`, a second `DS.hoverFill` faded through
  `DS.animate(DS.hoverDuration)`, CI-15 amended by #102); the summary stops
  short of the VISIBLE button) ·
  `InspectorMarks.swift` (spec §11 CI-7: `RowMark`, `SectionMarks`,
  `InspectorRowDefault` (CI-9), the
  14 pt `InspectorMarkGutter` that is the FIRST view of every
  `inspectorRow` — blank at `.none`, so it must stay first for the refresh
  walk to reach it before the controls whose label ink and layer border it
  sets; hovered while keyed it draws × and a click removes the row's keys —
  `InspectorRowTag` ("at end", "now …"), `InspectorClipTag` (Normalize's boxed
  "clip" while an action is selected, #102, and the list add and remove
  buttons, CI-18), and the binding's mark
  queries, `selectedActionNumber`, `actionID(number:)` and `clearOps`, the
  ONE `set_action_end` of nulls (a `graphic.props.<key>` path nested one level deeper); `paths` read
  `set_graphic` (`graphic.props.<key>`, and `graphic.<key>` for width/height/length, so those rows
  are ⊘) and an end's `graphic.props.<key>`; `set_speed` and an end's top-level `speed` both write
  the one-part path `speed` (SR-21 (c)), so Rate, Keep pitch and Fit to share its marks; `InspectorRowTag` is one line
  (`maximumNumberOfLines = 1`) so a row short of room narrows a CONTROL — the string field (O1) or
  the row's widest popup, else its widest checkbox (`inspectorRow`, O8) — never the tag; a row's paths come from the ops it WRITES,
  `writes:` / `follows:`, and an un-annotated row is `.none`, never ⊘) ·
  `InspectorRowMenu.swift` (`InspectorRowView`, the row's stack: its own
  tracking area sets the gutter's hover, and its context menu — Remove from
  action N, Go to action M, Reset to default / Set end value to default —
  never reads the hover) ·
  `ClipPane.swift` (the sub-tabs — `subTabs` by kind, `activeSubTab`, and
  `choose` / `forgetSubTab`, which never refresh — and `makeSections()`, the
  function from the selection's kind and the active sub-tab to its
  sections, with the open rule per tab) · `ClipPane+Timing.swift` (the
  Timing section — `timingSection`, `reverseTimingSection`, `reverseRows` —
  a pure move out of `ClipPane.swift`; `makeSections()` is its only caller) ·
  `ClipPane+Matte.swift` (`matteNote`, spec §11 MT-7: the note
  `ClipHeaderBlock` shows under the sub-tab strip when every selected clip
  sits on a matte track of one mode, or, when every one is an adjustment clip
  on a matte track, "An adjustment clip on a matte track has no effect."
  (GR-6); `structureSignature` carries whether it shows) ·
  `ClipSelectionHeader.swift`
  (`ClipSelectionHeaderView`, a pure move out of `ClipPane.swift`) ·
  `ClipPinnedBlock.swift` (`ClipSubTab` — seven cases in display order, text,
  shape, graphic, picture, color, sound, clip; `color` (spec §11 GR-2) shows only
  when `videoClips` is non-empty and every clip has source pixels or is an
  adjustment clip (then never Picture), and counts `color` — and `opacity` too
  for an all-adjustment selection (GR-6); `graphic` counts `graphic.props`, a stale key included (G-34 (l), CI-6 amended) — with
  its `◆N` key count,
  `ClipSubTabsView`, and `ClipHeaderBlock` — header, lane, sub-tabs and, when given one, the matte
  note — which
  `makeHeader()` builds once per pane build) · `ActionLaneView.swift` (the
  action lane, the Actions section's replacement, with the clip and action
  ids it shows captured, and the stored `drag` / `pressed` / `hover` its
  forwarding mouse overrides feed; `curveChoices`, the Curve popup's list from
  `Curve.laneCases`, its detail row rebuilt by `refresh()` when the action's ends
  ask for another list, ST-9 as amended at ST7; the seven `actionlane.*` accessibility
  identifiers the demo driver names, set unconditionally, FV-39) · `ActionLaneView+Drag.swift` (the band
  drag in the lane, CI-11: a press records the band and starts a session
  only for a positive length, and the RELEASE selects — a click and a drop
  alike — so the pane never rebuilds under the pointer; the last band
  holding a point wins, the one painted on top) · `ActionLaneDecor.swift`
  (CI-12: the lane's hatch, fades and wedges as geometry by the timeline's
  own gates, drawn under the bands; `Curve.laneName` and `Curve.laneCases`
  (`smooth` left off a Speed action unless it is stored); `CurveGlyphView`,
  beside the Curve popup because `OptionPopupControl` is not forked) ·
  `VideoPane.swift` (+`Color` — the Color section, a pure move, grading GR1,
  writing a sparse `ColorPatch`; +`Light` — the Light section, the nine tone
  rows (GR-2); +`Wheels` — the Wheels section (GR-11): Lift, Gamma and Gain
  across one row (`ColorWheelsView`), each a `ColorWheelControl` disc, a
  `WheelStripControl` master and a field, one row mark for `video.wheels`;
  +`Curves` — the Curves section (GR-12, GR-32): the channel picker
  (`CurveChannelPicker`, six cells with Hue and Sat; since #687 an
  accessibility radio group `curves.channels` of `CurveChannelCell` radio
  buttons with a press action, read as their titles but "Hue vs Hue" and
  "Hue vs Saturation", spec §11 FV-49), the plot and the
  selected point's In/Out fields (`CurvePointField`, one `OptionFieldControl`
  per `CurveDomain`, the matching one shown) in one row (`CurvesView`), one
  row mark for `video.curves`, `CurveEditorState`, and
  `InspectorBinding.curvesReset`;
  +`Qualifier` — the Qualifier section (GR-13), adjustment clips only, after
  Adjustment: a strip and three fields per range, Invert, Pick from Canvas and
  Show Selection; +`Adjustment` — the Adjustment section's one Strength row
  (`video.opacity`) and the selection's adjustment tests (GR-6); +`Look` — the
  Look section, last in the Color sub-tab (Adjustment · Qualifier on adjustment
  clips, then Light · Color · Wheels · Curves · Look): the 3×3 gallery and an
  Amount row shown only when every clip has a look (GR-7; `LookGallery.swift`
  renders its thumbnails through `Exporter.renderFrame` at 256 px, 0.3 s after
  changes settle and only while open; `LookGalleryView.swift` draws it; under
  the grid the Imported group, a tile per `.cube` LUT in media-list order, and
  Import LUT…, which runs `add_media` and the look as ONE "Import LUT" edit,
  reusing a listed file, GR-8; Clip ▸ Look ▸'s LUT rows are filled when it opens
  by `LookMenuFiller` in `AppDelegate+ClipMenus.swift`; `-RCDevLookGalleryDump`
  also writes `lut-<id>.png` and the manifest's `tiles`); +`Cutout` — the
  Picture sub-tab's Background section (road map creator-jobs CO3, spec §11
  CO-30), registered right after Chroma Key in `ClipPane.makeSections()` when
  every selected clip `allCutoutable` (`ClipPane.structureSignature` carries
  it): Remove background (base `set_video` only, ⊘ inside an action: on gives
  the clips without one the defaults, off writes null to all), Subject
  (Person, Foreground; only when `allPictures`, enabled while `allCutOut`, the
  base cutout written whole per clip, ⊘ inside an action, mixed when the
  subjects differ, undo "Cutout Subject"; `structureSignature`'s cell
  `cutout-image`, CO-108), Background, Edge and Feather (enabled while `allCutOut`, each writing its own key
  through `VideoPatch.cutoutPart`, which animates), Status read through the
  pane's `cutoutMemo` (`CutoutStatus.Memo`, kept on `ClipPane`, whose
  `onChange` refreshes the pane), and Analyze Now; +`Cursor` — the Picture sub-tab's Cursor
  section (road map creator-jobs CU3b, CU4, spec §11 CU-38 (b), CU-40), registered after the
  `allSourcePixels` block (after Background) and before Shadow when `allCursored` (every
  selected clip a media or still clip whose media has `cursor` with `in_picture` false;
  `ClipPane.structureSignature` carries it, so a relink, an undo or a landing that changes the
  media's `cursor` adds or removes it): Show cursor, Size, Style, Smoothing, Hide when idle,
  Clicks, Ripple color, Ripple size and Polish (spec §11 CU-40), each its own key through
  `VideoPatch.cursorPart` with its own undo name; Smoothing and Hide when idle read the clip's
  BASE cursor and are the clip's (⊘); Reset writes all eight defaults; +`Layout` — the
  Picture sub-tab's Layout section (road map creator-jobs CO7, spec §11 CO-71), registered
  after Behind Subject when `allLayoutable`, its choices `CameraLayoutSectionState` on
  `ClipPane`; Switch at Playhead runs `CameraLayoutCommand.run`; +`HideSilent` — the Picture
  sub-tab's Hide While Silent section (road map creator-jobs CO9, spec §11 CO-94), registered
  after Layout when `allHideable` (its entry under `HideSilent.swift`); +`Transform` — the
  Transform section, a pure move out of `VideoPane.swift` (road map creator-jobs CU11b's toll),
  with the Motion Blur row (`video.motion_blur` %, after Blend, greyed by `motionBlurApplies`
  on a nest clip with no base stage and an adjustment clip, spec §11 CU-118 (b), ST-12 as
  amended at ST5);
  +`Transition`,
  +`Motion`, +`Obscure` — the Obscure section, a pure move; +`Filters` — the
  Filters section, a pure move; +`Speed` — the
  Speed section, Fit to and the "Audio is silent above ×12" note, #190;
  inside an action Rate writes the selected action's `end.speed`
  (`rateRead`, `rateOps`, read through `InspectorBinding.speed(_:)`, which is
  `clip_state.speed`), while Keep pitch writes `set_speed` at `baseRate` and
  Fit to is ⊘, SR-21; the note reads the peak a clip names) ·
  `AudioPane.swift` (the Ducking section's Duck by, Pre-roll and Hold and the
  Fades section's In shape and Out shape, base-only, spec §11 AU-110…AU-114;
  +`Loudness`: the Volume section's Loudness and At volume rows and the
  Normalize row's Mode popup and Target field, spec §11 AU-15; +`Limiter`: the
  Limiter section, spec §11 AU-26, registered after Mix in
  `ClipPane.makeSections()` — Limit peaks, Ceiling, Release, animated
  through actions (AU-88);
  +`Isolation`: the Voice Isolation section, spec §11 AU-56, registered
  before Noise Reduction — Isolate voice, Amount, Status, the Status read
  through the pane's `IsolationCache.Memo`, dropped on
  `.reversedMediaDidChange`, which the pane observes; +`Voice`: the Voice
  Effect section, spec §11 AU-146, registered right after Voice Isolation,
  its Status read through the pane's `voiceMemo`; its menu half is Clip ▸
  Voice ▸ (`VoiceMenu.swift`); +`HumChannels` and
  +`EQ`: the Channels, EQ and Hum sections, spec §11 AU-38, registered after
  Voice Effect and before Noise Reduction, animated through actions (AU-88);
  +`Dynamics`: the Gate, Leveller and De-esser sections, spec §11 AU-48,
  AU-66 (the Leveller's Status read off `AudioDynamicsLevels.curves`),
  registered after Noise Reduction and before Compressor, animated through
  actions
  (AU-88), their Status and Loudness rows read through
  the pane's `loudnessMemo`) ·
  `TextPane.swift` · `ShapePane.swift` ·
  `GraphicPane.swift` (the Graphic sub-tab, road map 10 §5j, spec §11 G-15:
  a factory `ClipPane` calls when EVERY selected clip is a graphic; the
  shared module from `GraphicRegistry.entry(named:for:)`, main only, never a
  rescan; a structure signature of the schema's entries spelled WHOLE
  (default, bounds, options), stale keys, each asset entry's
  `GraphicSchemaRows.assetNames` (the rows' own call) and diagnostics — never
  stored values, the revision or the playhead; `schema(_:)` is memoised by
  name and revision (`schemaMemo`) and `report(for:)` reads a clip's layer
  through `layerMemo`, emptied on a new project handle; Properties, Size and
  Timeline; with no action selected every write is `set_graphic`; with one selected a Properties
  write — Reset's included (O7) — is one `set_action_end` naming `graphic.props.<key>` with the
  module's current schema, except an `animate: false` prop's (G-41), which stays `set_graphic`
  (an asset's goes to the end too, G-42); Size, Timeline and Source
  still write `set_graphic` (Width, Height and Follow Clip ⊘); the structure signature also carries
  the selected action's end's stale keys (`endProps()` through `actionStaleKeys`)) ·
  `GraphicPane+Source.swift` (Source: name, file, revision, Open / Reveal /
  Duplicate as New Graphic… — `store.write`, `rescan()` inside the button's
  event, one `set_graphic {name}` step — and `report(for:)`, the compile's
  diagnostics plus the first frame rasterized at the clip's OWN size,
  memoised and frozen during a live gesture; its groups sit under
  "Compiling the module" (the compile's top-level warnings, when any), the
  first-frame note (only when a frame was drawn) and "In the graphics
  folder" (the scan's warnings, each with Reveal), G-24, #221) ·
  `GraphicSchemaRows.swift` (pure, probe-callable; a colour default is read
  through the core, `ReelColor.normalise`, G-25 (c): the schema in the MODULE's key order —
  `GraphicSchema.orderedKeys` (in `GraphicSchema.swift`) scans
  `describeJSON()`'s text because the
  registry's dictionary lost it — one row per schema type, stale rows
  sorted with ⌫ writing `null`, CSS ↔ `RGBA`, and the null rule: a value
  equal to the default is written as `null`, a colour compared by parsed
  channels); rows read `binding.graphicProps`; `patchProps` (the base null rule over a
  map), `actionStaleKeys` (an end's keys the module no longer declares, or declares
  non-`animatable`, built on `staleKeys`) and `actionStaleRow` (one such key, its tooltip by
  `declared:`, ⌫ through `clearOps`); `endValues` (an end write's values, an asset's `.null`
  as `""`, G-42); `decimals(for:)` (a step decides, else a fractional default, min
  or max) and `assetNames(for:files:clips:end:)` (skipping `""`, and listing the selected
  end's names; every asset row lists "None" first); a one-line string field's own
  height is re-pinned to `DS.controlHeight`, and its width is ≤ 170 required, == 170 at 249,
  compression 248, so it gives way only to "at end" (O1), as is `DocumentPane`'s marker
  name field. `GraphicSchema.swift` holds `GraphicSchemaEntry` (with `animate`, default true,
  and `animatable`, which is `animate` since G-42 made an asset a switch) and
  `GraphicSchema` (with `orderedKeys`), a pure move out of it ·
  `DocumentPane.swift` (reads `documentSnapshot`, never the scoped one: its
  ops are document-level; its transparency note names one or two alpha
  export formats and counts three or more, spec §11 G-33; the Color row
  and its Dynamic Range popup, SDR or HLG, spec §11 HD-2; the Blending row,
  Encoded or Linear light, spec §11 HD-16; each marker's name field carries
  the identifier `doc.marker.<id>.name` and the label "Marker name", FV3h) ·
  `CanvasOutput.swift` (the project's dynamic range, `sdr` or `hlg`, on the
  canvas snapshot, the recipe's canvas and the plan; `CanvasBlending`, and
  `RecipeCanvas.blended`, which decodes a colour Frame Job draws — the
  background, a shadow — on a linear canvas) · `OptionControls.swift` (the descriptor-driven
  row controls) · `OptionFieldControl.swift` (the number field, a pure move; it writes only what was
  typed, and on a row marked `mixed` the value shown too, spec §11 #746, #730) · `OptionControls+Choices.swift` (the typed, value-carrying
  `OptionPopupControl` init over the index one). `VideoPane+Motion.swift` owns the wrapping
  `InspectorNoteLabel` (`wraps: true`) for selected zero-duration edges; it refreshes with
  the section and leaves stored kind and Duration editable. Its old "Motion
  belongs to the clip" note is gone: every Motion presets row is ⊘, so the
  section's own ⊘ note says it.
  `TextPane.swift`'s Style section carries UPPERCASE (`case`, through
  `binding.apply` like `align`); its Content write is
  `binding.ops(textContent:)` (`WordProps.swift`). On a word-styled page the
  Animation section's three rows are greyed with W-5's sentence, and a styled
  page left untimed carries the Content footnote; nothing in the inspector
  writes `word_style` (W-10). `TextPreset` (`TextPane.swift`) measures by the
  short side (spec §11 VR-41): `size(on:)` is `sizeFraction × min(W, H)`
  rounded, `position(on:)` `(xFraction × W, y × H)` with the Caption row's
  `tallYFraction` 0.25 on a canvas taller than wide, and `patches(on:)` Text ▸
  Presets' two patches; `CaptionLayout.place`'s Subtitles path, `TextPane.apply`
  and the Generate Captions sheet's Subtitles preview call them, so landscape
  and square output is byte-identical.
- Pitfalls, each measured: **a section factory is not a section until
  `makeSections()` calls it** — nothing type-checks the omission, and two
  phases shipped a section invisible in the app; `editedList` — a write of a
  list-valued key is built from the list it is about to REPLACE (the action's
  end list, else the base), never the evaluated one; the collapsed-state
  `UserDefaults` key records COLLAPSED, so `defaultExpanded` applies only when
  nothing is stored; a field's `refresh` is skipped while its field editor is
  attached, which it still is inside `controlTextDidEndEditing`; the pane's
  low-priority bottom pin is **249**, one below `.defaultLow`, because at 250
  it tied with a section's hugging and the solver picked per PROCESS; and
  `rebuild()` destroys every control and preserves no first responder, so a
  control a person TYPES into must live outside `structureSignature` and be
  applied to views that already exist (`MediaPane.arrange()` is the shape).
- `AssistantPane.swift` · `AssistantView.swift` · `AssistantTranscriptView.swift`
  · `AssistantComposer.swift` · `AssistantTranscript.swift` · `AssistantContextMeter.swift` — the
  Assistant tab (road map 12 A2, spec §11 AI-4). The pane builds its ONE
  `AssistantView` in `init`, never in `makeSections()` (a rebuild would take
  the composer's first responder), calls `onAssistantView` with it, and is
  exactly the visible height (`== 0` at priority 1 under the controller's
  `>=`), so the transcript scrolls itself. **The views hold no
  conversation**: the transcript is `EditorViewController.assistantTranscript`
  (`AssistantTranscript`, Rasterize's `handleEvent` ported as storage — a
  delta extends the last entry only while the previous event was the same
  delta type; `argumentSummary` drops `project`; road map 13 P2: it sums the
  `cost` events from `turn_started` to `turn_finished` into an
  `AssistantTurnCost` and ends the turn with its line as `.meta`, and
  `clear()` and `endConversation` reset the sum; road map 13 P4: every `cost`
  also adds to `conversationCost` and emits `.conversationCost`, and `clear()`
  and `endConversation` reset it and emit `.conversationCost` BEFORE their
  `.usage`, which `assistant_tab_probe`'s P1 needs last), the question the session's
  `pendingQuestion`, the session `EditorViewController.assistant`; a floating
  window later calls `attachAssistant` with the same view. **Return never
  answers**: Allow and Deny are `OptionButtonControl`s (a click, no key), Send
  is a 64 pt `AccentButton` with no key equivalent that reads Stop while busy
  or asking, and the composer's bare Return sends only while idle and beeps
  otherwise; a modified Return is a new line (spec §11 AI-17, K-2). No spinner
  (the harness settles). A label's frame is 2 pt wider
  than its text each side, and a row that holds a wrapping label is inset by 2
  pt; `snapshot_ui`'s outside_superview rule measures alignment rects since
  #140 and no longer needs the inset, which is kept. `AssistantTranscriptView`
  is a scroll view owning ONE non-editable, selectable TextKit 1 text view
  (spec §11 AI-17): each entry is a UTF-16 range of its one text (`spans`),
  one "\n" between entries, so a selection and a plain-text copy cross entries
  — its writable type is the legacy `NSStringPboardType`, because
  `writeSelection` answers false for `.string` (measured, B18); `.extended`
  inserts only the new suffix into its own entry's range; `entryLayout()`
  gives each entry's rect in the view's coordinates, and the layout dump reads
  the entries as parts it names (`UISnapshotParts`, dev only), which
  `assistant_tab_proof.py`'s `no-entry-parts` mutant empties; its
  `setFrameSize` holds the text view's minimum height at the clip view's, so a
  click below a short transcript reaches the text (`short-transcript` zeroes
  it), and `init` puts the text view's origin back at 0 after `documentView`
  (adopting it left the origin at minus its height, #182);
  `AssistantContextMeterView`
  the inline meter, `figures(_:)` (its three sentences) and `figureLadder(_:)`
  (the shorter rungs it shows, chosen in `setFrameSize`, when the full one
  does not fit; the tooltip always the full one; `full-figure-only`'s target);
  `AssistantConversationCostView` (the same file, road map 13 P4, spec §11
  P-7) the Spend row 6 pt under the meter and Clear, the rule under it:
  the first rung of `AssistantTurnCost.figureLadder` of `conversationCost`
  that fits beside its title ("≥"/"<" for "at least"/"under", still ending "·
  Frame Job's estimate", spec §11 P-8; the tooltip stays `figureTooltip`), which
  `reload(_:usage:cost:)` and `apply`'s `.conversationCost` set. Accessibility ids
  `assistant.composer|send|allow|deny|question|clear|settings|nokey|spend` and
  `assistant.entry.<kind>` are what the proofs read.
- `AssistantComposer.swift` — the Assistant tab's composer (spec §11
  AI-17). `AssistantComposerTextView` is a plain-text `NSTextView`: its
  `keyDown` is `TextEditKey.route` — a bare Return or keypad Enter is
  `onReturn`, a modified Return `insertNewline`, nothing routed while an
  input method has marked text; `insertTab` / `insertBacktab` move focus
  and never type a tab; and its undo is its OWN `UndoManager`, through a
  one-line `undoManager` override, because an editor window's manager IS
  the document's and typing would otherwise land on the project's stack.
  It also answers `undo:` and `redo:` itself (validated in
  `validateUserInterfaceItem`), because `NSWindow`'s own `undo:` reads the
  WINDOW's manager (measured, `assistant_tab_probe` P11). A set `string`
  (a send, the dev tools' pane path) drops its undo history.
  `AssistantComposerField` is its scroll view: DSField's 1 pt layer border,
  26 pt for one line plus one line height per further line up to five,
  then scrolling; it refits on every change and on a width change (in
  `layout()`, which P13 scores and `no-width-refit` removes; #182 item 3 is an
  accepted limit since B47: a refit from `AssistantView.layout()` lagged a
  pass); the placeholder is drawn in `placeholderRect`, one line high.
  `assistant_tab_proof.py`'s `modified-return-sends`, `tab-types`,
  `shared-undo` and `tall-placeholder` mutants edit its `.newline` arm,
  `insertTab`'s body, the override and `placeholderRect`'s height, each
  exactly once.
- `TranscriptPane.swift` · `TranscriptBar.swift` · `TranscriptTabSource.swift` ·
  `TranscriptTabSource+Statics.swift` · `WordOnsets.swift` ·
  `TranscriptTokens.swift` · `TranscriptView.swift` (+`Layout`, +`Highlight`, +`Keys`) ·
  `TimelineTranscript+Document.swift` · `EditorViewController+Transcript.swift` ·
  `AgentServer+TranscriptView.swift` · `TranscriptCut.swift` (+`Plan`, +`Pause`) ·
  `TranscriptView+Delete.swift` · `TranscriptView+Pause.swift` · `TranscriptFind.swift` ·
  `TranscriptFindBand.swift` · `TranscriptPane+Find.swift` · `TranscriptView+Find.swift` ·
  `AgentServer+TranscriptFind.swift` — the Transcript tab (road map creator-jobs TX2a, spec
  §11 TX-20…TX-23, §4.3e). The pane is `AssistantPane`'s shape (one view built in `init`,
  exactly the visible height, its own `NSScrollView`), reaches the editor only through `TranscriptHost` (`inspector.parent`) and
  finds itself through a static weak table keyed by the inspector (`TranscriptPane.pane(in:)`);
  shown follows its superview, window and hidden state. `TranscriptBar` (TX2b, spec §11
  TX-24…TX-27) is the pane's one `makeHeader()` instance, pinned above the text: Words from and
  Language (view state on the source), the status with Stop (the tab's want only) or Read, the
  same-speech notes and at most three no-words rows. `TranscriptTabSource` (main) reads
  `TimelineTranscript.read(document:)`, rebuilds from a per-media words cache (never while
  `isLiveEditing`), loads misses on a serial `.utility` LOAD queue (cloud first, then the stored
  run, then `TranscriptTokens.pauses`) and runs ONE waiter on a second serial `.utility` queue
  that wants each miss of the document's `TranscriptFill` one at a time (`let take = 1`, the
  `one-wait` mutant's anchor) from a lock-guarded `pending` list `update()` replaces; hiding
  releases the want, clears the waiter's media and drops the words. `TranscriptTokens` is pure
  (TX-22's paragraph rule, the pause sets, the binary-search highlight over each start or its nearest frame, #783). `TranscriptView` is NOT
  an `NSText` (TX-21): a TextKit 2 view (viewport layout; after a rebuild or a width change the
  whole text is laid out once in idle time by `layOutAll()`, a one-shot run-loop observer that
  `scheduleWholeLayout()` replaces when asked again, re-anchored on `standingAnchor()`'s word
  (the rebuild's or the width change's top word); a width change also lays the text out from
  the top through that word and puts it back at once (#593), spec §11 TX-37 (d), so the view's
  height and the scroller's knob are the text's own; `laysOutWhenIdle`, `layoutSteps` and `wholeLayouts` are a probe's) whose text is ONE string
  styled by ranges, with colours resolved in its appearance (TextKit 2 draws a dynamic colour into a
  `CGContext` as nothing, TX-S2) and restyled on an appearance change; it tracks its clip view's
  width (`resize(withOldSuperviewSize:)`), draws by walking fragments from the dirty top, remaps
  its selection, highlight and ⇧ anchor by `Identity` across a rebuild, and passes every key it
  does not take to `super.keyDown`. `TimelineTranscript+Document` is `get_timeline_transcript`'s
  document read, shared with the tab. `transcript_view` is the dev tool (off main).
  Since TX3a (spec §11 TX-30…TX-33): `TranscriptCut` is pure — E0/E1/E2 onsets in source ticks
  per instance (TX-S3 chose E0, `shipped`), the shown-word `Table` and a run's cut, onset to the
  next shown word's onset, capped 1 s past the run's end and walled at an unread clip; `+Plan`
  widens over unlocked words whose `[onset, end)` meets the unsnapped cut, refuses (not
  editable, a locked track's words in the snapped range, the PEAK clip count past
  `RC_MAX_CLIPS`), and snaps each bound to its nearest frame but never past a word start it must
  keep (`wordCut` is a token's widened run of one). `TranscriptHost` also reads and sets the
  in/out range (`set_range`'s door), applies the cut as one "Delete Words"
  `ripple_delete_ranges` and shows a refusal; the pane plans every person selection
  (`onSelect`), adopts it and sets the range, keeps `rangeSet`, and re-plans after a rebuild
  while the document's range is still `rangeSet`. `TranscriptTabSource` keeps each media's voice
  cache and `allWords`, and builds `cutTable()` once per rebuild. `+Delete` is the drag,
  `deleteKey()` and `adopt`.
  Since TX1b (spec §11 TX-15…TX-18): `WordOnsets` is pure — TX-15's move of an on-device word's
  start to where its sound begins (the voice cache's first speech cell after it, refined to the
  first 10 ms peaks bucket over max(−40 dBFS, +12 dB over its non-speech run's median), never past
  its own end or the next word's start) — applied when words are read, by
  `TimelineTranscript.deviceWords` and `get_transcript`; the stored run is never changed.
  `SourceWord.identityTick` (the recogniser's start) keys `Identity.source`, `TranscriptCut.edges`'
  match and the pause set. The pane observes `.mediaCacheDidChange` of kind `speech` or `peaks` and
  calls `TranscriptTabSource.reloadDeviceWords`: the media's epoch moves under `lock`, its words are
  re-read through `loadStored` (one in flight per media, `rereading`) and stay shown until that
  merges, and a load that read before a landing is read again instead of merged.
  `TranscriptTabSource+Statics` holds `resolve`, `pauses`, `Read` and the probes' `loadHold`.
  `TranscriptTabSource+Status` holds `Status`, `canStop` and the status line (`polled`,
  `refreshStatus`, `fillProgress`).
  Since TX3b (spec §11 TX-34): `TranscriptCut+Pause` is pure — a voice-cache silence over 1 s of
  timeline time between two shown words of one instance (the source words matched on
  `identityTick`), the longest non-speech run from the word before's end, extended back
  (`quietStart`) to no earlier than its start; its cut keeps 0.2 s each end, snapped, never a shown
  word's start (no two-range cut), dropped when it meets another shown word or an unread clip;
  `planPause` refuses on a locked track's words, then the peak ceiling. The pane computes the
  pauses once per rebuild from `cutTable()` and passes them to `show`, and, when a `speech` cache
  lands, calls `source.reloadSpeech(media:)` (the media's voice cache and the table dropped; a
  media no TX-18 re-read covers has its pause set and voice cache re-read on the load queue at its
  epoch, and a cloud load that read before the landing is read again after it merges, #444), then
  `source.update()`, so the table, pauses and paragraphs are remade; the view shows each as
  " [x.x s]" after its word, a click selects it exclusively of the word selection (`onSelectPause`)
  and the pane sets its cut as the range and seeks to it; ⌫ and the delete family send one
  "Delete Pause" (`transcriptDelete(_:name:)`).
  Since #434 (spec §11 TX-37, TX-38): Edit ▸ Find… ⌘F (`findInTranscript`, with
  `validateTranscriptAction`, one line in the frozen file after `validateRelayCaptionsAction`;
  enabled while the tab shows). `TranscriptFind` is pure — the words as searched (token texts
  joined by a space, paragraphs and collapses by a line break), the matches (case, diacritics and
  width ignored, never overlapping, each a token range and its pieces), `current(in:atOrAfter:)`,
  `step` and `label`. `TranscriptFindBand` is the bar, hidden at no height above the pane's scroll
  view: `TranscriptFindField` (`DSField` chrome, its own delegate, a `TextFocusKeepsReturn`), the
  count, ‹, › and Done; the band is a `TextFocusHosting`. `TranscriptPane+Find` holds
  `TranscriptFindState` (view state, never saved) and `openFind`, `closeFind`, `hideFind`,
  `findStep`, `findKeep` / `refreshFind` (a rebuild, called around `show` in `sourceChanged`).
  `TranscriptView+Find` draws the marks under every other mark, measuring only the matches whose
  tokens meet the dirty rect, and `revealFind`, `scrollToToken` and the follow's scroll lay out
  the text from the top through their target and a viewport below it before they scroll
  (`TranscriptView+Layout`'s `layOut(through:)`: a far rect is an estimate until then, and until the idle
  pass has run the view is only as tall as what is laid out; the follow skips the step when its
  scroll would be clamped to where the view already is at a real end of the text,
  `followIsAtAnEnd`). Find's search and steps move only
  the scroll and its marks. Out of sight the pane closes the bar and hands the keys to the content
  view when the window itself or the transcript's text holds them (`handBackKeys`).
  `transcript_view`'s `find` / `find_step` are `AgentServer+TranscriptFind.swift`'s.
  Since #559 and #560 (spec §11 TX-43…TX-45): the find field's ⌘Return is `TranscriptPane+Find`'s
  `findSelect()` — the transcript view first responder, then `TranscriptView.select(match:)`, a
  click over the whole match — and `find_step` takes `select`; Edit ▸ Find…'s `findInTranscript`
  and `validateTranscriptAction` also answer the Media tab, through `MediaPane.pane(in:)` (a
  weak-to-weak table keyed by the inspector, `TranscriptPane`'s shape) and its `shownSearch`, the
  find band's search field only while it is on screen.
- `MediaPane.swift` (with `pane(in:)` and `shownSearch`, Edit ▸ Find…'s
  Media arm, spec §11 TX-45) · `MediaRowView.swift` (a row and the drag it starts,
  with `MediaDropMode` read from `NSEvent.modifierFlags` at the drop, and
  `TimelineView.mediaDropTarget(atWindowPoint:flags:)`, the drop's arithmetic
  that `performDragOperation` and the demo driver's drawn drag share; an HDR
  still's row shows nothing until its step-0 tile lands, HD-21) ·
  `MediaPaneCommands.swift` · `MediaListFilter.swift` (the find band as a
  VALUE; not persisted) · `MediaUsage.swift` (the ONE spelling of "is this
  media used", over the timeline's clips AND every nest's, a LUT counted by
  the clips whose look it is and the media whose Camera Log it is) ·
  `MediaReveal.swift` · `MediaPane+CameraLog.swift` (the Camera Log
  section, spec §11 GR-16: `CameraLogChoice` and the popup over the row
  selected in the list, one undo step "Camera Log") ·
  `MediaPane+HDR10.swift` (the HDR10 section on a PQ file: the Peak field
  and its quick picks, Use File's, the readout; one undo step "PQ Peak",
  spec §11 HD-12) · `MediaPane+Cursor.swift` (the Cursor section, spec
  §11 CU-54: the selected video's cursor file, missing or not; Locate…
  through `MediaImporter.cursorAttachment`, "Locate Cursor File", an alert
  on a refusal; Remove, "Remove Cursor File"; shown whenever a video with a
  picture exists, `structureSignature`'s `:c`) · `MediaColor.swift` (`LogCurve`, `CameraGamut`,
  `PeakSource`, `PQColor`, `MediaColor`, whose own decoder reads an absent
  `detected` as false) · `EditorViewController+CameraLog.swift`
  (Use LUT…: Import LUT…'s panel, then `add_media` and `set_media_color`
  as one grouped step) — the Media tab. The find band never rebuilds the
  pane. A filter that hides the selected row clears `selectedMedia`
  (`dropHiddenSelection`, #68); a click on a row refreshes the pane, which
  the Camera Log section reads.

**Playback and rendering.**
- `Playback.swift` (+`Meter`, +`PreviewQuality`, +`Step`, +`Scope`, +`Prefetch`, +`Loop`, +`SlowResume`) — one
  `AVPlayer` over the plan's composition; the transport, JKL, the rate KVO;
  a structural rebuild's item swap is covered by a hold (spec §11 #654, §7.6
  rule 3): `holds`, one `PreviewHold` per player layer (the editor's and,
  from `makePreviewLayer()`, the Preview window's), `beginHolds()` in
  `finishRebuild`'s success arm and `endHolds()` beside each
  `replaceCurrentItem(with: nil)`, with `Playback+Scope.swift`'s
  `seekFinished()` calling `holdsLanded()` before its `pendingSeek` return;
  `shutDown()` is the document's close: it latches `isShutDown`, discards a
  rebuild in flight and calls `invalidate()`, and `update` returns before
  publishing once shut (spec §11 #568); `invalidate()` alone stays
  re-armable. `refreshPausedFrame()` lives in `+Scope`. `+Meter` is the level meter, moved out under
  the size rule; `+Scope` also holds `seekFinished()` and `report(_:)`
  (hdr H-3's pure move); `+PreviewQuality` holds `previewComposition`,
  `setPreviewQuality` and `recompose()` with `showsSDRVersion`, reading the
  player's item through the internal `currentItem` (road map "creator-jobs"
  SW0's toll; `player` stays private). `recompose()` re-colours the player's copy of the
  composition without a rebuild (`previewComposition(…, sdrVersion:)`, the
  way Preview Quality does): View ▸ Show SDR Version, spec §11 HD-14.
  `+Loop` holds `loopEnd` (nil for a loop starting at or past the item's end,
  which stops there) and `itemPlayedToEnd()` (both wraps are for forward play
  alone, #747): while `loopEnd` is set and the
  transport is not reversing, `actionAtItemEnd` is `.none`
  (`syncItemEndAction`), and the periodic observer or the item-end
  notification wraps it, the notification alone for a loop running past the
  item (#466). `+SlowResume` (spec §11 AU-171, #835): a play that came near a
  slowed clip (`BuiltComposition.slowedSound`, two or more audio tracks) is
  noted, and the rate KVO's stop then makes the player drop the sound it holds,
  because macOS can go on with it seconds from its place
  (`slow_resume_proof.py`). **Only a seek someone ASKED for reports a time**:
  `seek(to:)` is that door, and Playback's own RESTORES — the rebuild's item
  swap and re-seek, the paused refresh's round trip — go through `startSeek`
  silently and report once, only if they come to rest off the last reported
  tick; a scope change seeks through `seekAfterRebuild(to:)`: its time is the
  NEW container's, so the outgoing item is neither sought nor heard and the
  rebuild in flight lands there, heard once (#130, `scope_playhead_probe.py`);
  an asked seek that arrives while a restore is seeking is heard once, when it
  lands; `update`'s same-plan and empty-plan arms discard a rebuild in flight;
  a held scope change whose rebuild fails, or whose new plan is empty, drops
  the item rather than leave the outgoing one, keeps its time and is heard
  once (`endHoldWithoutItem` in `+Scope`, #185; the seek flags are internal
  for `+Scope` alone); `rebuildHop` is the probe's seam, nil in the app
  unless the dev-only `-RCDevRebuildHold <s>` installs
  `PlaybackRebuildLog.heldHop()` (SW-4), and its block takes an error it delivers as the build's failure; `report(_:)` is the one
  caller of `onTimeChanged`. While paused, an observer callback is heard only
  for the tick the player is at or seeking to, and only when it differs from
  the last report — a late callback for a superseded seek or a swapped-out
  item is dropped (#204, #209; `playhead_echo_probe.py` twice·1, pause·1) —
  and every seek's landing reports its rest once when it differs. `+Step`
  also holds the main hop `onMain`. `+Prefetch` is the playing preview's
  graphics prefetch (spec §11 G-36, #127): `syncPrefetch(from:seeking:)`,
  called from the rate KVO, `startSeek` (with the seek's TARGET, never
  `currentTime`, which still reads the player there) and `update`'s
  same-plan arm while playing, and stopped in `invalidate` and `deinit`;
  `recipeKey` is internal for it. `syncPrefetch` first notes activity for
  Background render, and `startBackgroundRender` (G-38) starts a paused pass
  on the composition's grid (`prefetchGrid`), answering why not
  (`.busy` re-arms the clock, `.notNeeded` waits for the next activity). An echoed restore
  moved the playhead (0 and back on every rebuild), and the timeline reveals
  every moved playhead, so a clip drag yanked the view
  (`playhead_echo_probe.py`). **A paused refresh is a one-tick round trip**
  (`refreshPausedFrame`): a zero-tolerance seek to the current time is a
  NO-OP on macOS 26.5.1, so the refresh seeks one tick off and returns; parked
  at the end it rests on the last frame's final tick, because the end tick
  composes black. Do not put a same-time seek back. Preview Quality overrides
  `renderSize` on a copy of the builder's
  `BuiltComposition.videoConfiguration` here (`Playback.previewComposition`,
  static so `phase8_chrome.py` calls it), keeping the
  canvas's EXACT aspect (`m · (w/g, h/g)`, coarser when the divisor does not
  divide `g`, Full for a coprime canvas); `AVPlayerItem.videoComposition` is
  a COPY property, so the setter re-assigns. `makePreviewLayer` is the one
  door to a second `AVPlayerLayer`.
  The item is dropped only for an EMPTY timeline (`plan.duration <= 0`,
  where the transport beeps). Never gate it on the plan's track lists: a
  timeline of only graphics, text, shapes or images has no plan track and
  plays over the builder's placeholder (road map 10 §10.8,
  `media_less_playback_probe.py`).
- `ScrubGrains.swift` · `ScrubAudio.swift` · `EditorViewController+ScrubAudio.swift`
  — audio while scrubbing (road map "audio" AP13, spec §11 AU-130…AU-136):
  `ScrubGrains` the pure half (80 ms grains with 5 ms sin² edges,
  `ScrubGrainScheduler`'s one-ahead rule, `read` over a build's mix as the
  export's float read); `ScrubAudio` one window's player (its own
  composition, rebuilt by its own queue item when the player's changes; one
  reader per grain on its serial queue; a stale grain request dropped by
  generation; `ScrubEngineSink`'s `AVAudioEngine` started on demand and
  stopped 1 s after the drag, never `inputNode`). Wired by `timelineScrubbed`
  and `TimelineView.onScrubEnded`.
- `AudioRateCopy.swift` — a non-48 kHz audio source, or an MP3 whose
  LAME/Xing encoder delay Core Audio leaves in (read past it, SY-36), is read
  from a file-keyed 24-bit 48 kHz CAF copy in `NSTemporaryDirectory()/FrameJob/
  AudioRate48/` (spec §11 SY-23: AVFoundation's rate conversion after an
  empty edit drifts with placement, #298); the copy's sample 0 is the
  source track's time 0 (a leading empty edit is skipped and zero-padded),
  made blocking on the first build that needs it; reversed-only media are
  not copied.
- `RampAudioRenderer.swift` (+`TimePitch`) · `RampAudioResampler.swift` ·
  `RampCAFWriter.swift` — a speed ramp's audio, or a constant Keep pitch
  off clip's time-scaled audio (its plan `ramp` marked `constant`, spec §11
  SR-28), rendered offline into one file the composition plays at ×1
  (speed ramps SR1b, spec §11 SR-6): a
  `RampAudioMap` (clip ticks → source ticks) and a 48 kHz source (refused
  as `unreadable` otherwise, `AudioRateCopy.needsCopy`'s test), streamed
  through `RampSourceReader`; Keep pitch off by the Kaiser-windowed sinc
  resampler (`RampAudioResampler`, cutoff following the local rate, exact
  at ×1), Keep pitch on by Apple's time-pitch in RATE mode (+`TimePitch`,
  SR-13, superseding SR-8's pitch-shift stages, which drop out at every
  analysis-bin crossing of a gliding partial): the rate, clamped 1/32…32,
  is read from the map `rateLeadFrames` (56 ms, measured) ahead before each
  256-frame block, for held spans and ramps alike; up to ~24 ms late after
  a deep slow-down is the owner's accepted limit (SR-15 as SR-16 widens
  it, `ramp_proof.py` L3), kept by SR1e (SR-16); written as a 32-bit float CAF through a
  `.partial` file (`RampCAFWriter`). Called by `RampAudioRenders` (SR2b).
- `RampAudioCache.swift` — `OfflineAudioJob` (a ramp, an isolated
  window, §11 AU-52, a voiced one, AU-144, or a retimed segment's mix,
  AU-55 as amended), `RampSegmentKey` (the clip, Keep pitch, glide and
  map: equal exactly when the rendered file is), `RampAudioRequest` (its
  `job`, with `sourceFirstFrame` for the render of a processed window,
  whose name also carries that file's name and first frame; a dry
  render's is unchanged) and the file name from the media file's stat, the version and the
  reversal (SR-12 (a), SR-6 amended); `prune` keeps files by name prefix,
  in `ramp-audio`, `isolated` or `voiced`.
- `RampAudioRenders.swift` — the process-wide serial render queue (SR-12)
  of every offline audio job, a ramp's, an isolated window's (AU-52) or a
  voiced window's (AU-144):
  owners (a document's recipe key, an export's key while it writes) WANT
  file names; a render nobody wants is cancelled, one wanted again while it
  runs is not, and a cancelled or refused render still wanted is queued
  again; the render is written to a landing file outside the package
  (`RenderLanding.swift`: the item-replacement folder for the package's volume, else one
  under the temporary directory) and `CacheLedger.publish` makes `cache/<folder>/` and
  moves it in, so nothing is written into the package outside the ledger and it never
  lands mid-save (spec §11 #553); `wait` returns only on landing, failure or
  cancellation; `-RCDevRampRenderHold <s>` holds each render (dev only); an
  owner's `settled` closure runs on the main queue when a render it wants
  lands OR fails, so a failure reaches the pane.
- `ProjectDocument+RampAudio.swift` — the document's wants after each edit,
  its plans' ramp segments, isolated windows, voiced windows and retimed
  chains (`RetimedSound.requests`, each stage once the file before it is
  on disk, the dry ramp render wanted beside them) in ONE
  `want`, and `rampAudioDidSettle` on a landing or a failure: the prune of
  the three folders, the wants made again (a voice waiting for its
  isolation is wanted once that lands, AU-143) and
  `.reversedMediaDidChange`, so the frozen editor rebuilds with no change
  and the Voice Isolation and Voice Effect statuses read again.
  `ensureRampAudio()` ends with `ensureMasks()` (`ProjectDocument+Masks.swift`,
  spec §11 CO-22 (b)), so every caller of it wants the cut-out clips' masks
  too.
  `Exporter+RampAudio.swift` — the export's wait for every offline audio
  render it needs, asked in passes (`RetimedSound.exportRequests`, at most
  four: a voice over an isolation and a retimed clip's mix and render
  exist only once the file before them does; `isolationFailed`,
  `voiceFailed`, AU-57 and AU-147 as amended), before the build, after
  the person masks' wait (`waitForMasks`, CO-22 (e)) (a
  ramp's failure fails the export as `rampAudioFailed`; it never writes a
  placeholder), its wants released by `Exporter.releaseRecipeKey`, and
  `waitForLevels`, the wait for a gated or de-essed clip's loudness still
  being measured (`loudnessUnmeasured` after 300 s, AU-42).
- `IsolationRenderer.swift` — a clip window's isolated voice rendered offline
  (AU-51): Apple's `AUSoundIsolation` High Quality Voice at 100 %, one
  manual-rendering engine per channel in lockstep over one
  `RampSourceReader`, 4 s of preroll, the 4440-frame latency pinned and
  discarded, zeros past the window, a 32-bit float CAF through
  `RampCAFWriter`. Called by `RampAudioRenders`.
- `IsolationCache.swift` — `cache/isolated/` (AU-52, AU-55):
  `IsolationWindow`, the name (never the Amount), `IsolationSegmentKey`,
  which segments are isolated in the tap (`isTapped`, ×1), their requests, the
  status the pane reads (`Memo`, held per document, clip, the two handles
  and the published `ReverseResolution`, and through a gesture;
  `Memo(compute:)` holds Voice Effect's status too), the wet
  offset rounded ONCE (AU-53), and `CompositionBuilder.isolatedAudio` (the
  READY renders a build reads into memory).
- `AudioIsolation.swift` — the tap's isolation pass (AU-53, AU-54):
  `IsolatedAudio` (a render in memory, read in 65,536-frame chunks) and
  `IsolatedAudioStore` (path → weak object), `AudioIsolationSpan`,
  `AudioIsolationTrack` (spans placed through `placement(of:shift:)`,
  `dry + a·(wet − dry)` before the chain, reading only preloaded memory).
  A ready voiced segment's render (AU-143) is a span at amount 1 in place
  of its isolation crossfade (`voiced:`).
- `RetimedSound.swift` — isolation and a voice effect on a retimed segment
  (AU-55 and AU-145 as amended, #387): `kind(of:)` (tapped, rendered,
  live), the window `W` (what the segment plays, padded 8,192 frames, a
  Keep pitch on render's tail, rounded out to whole seconds), `Chain` (the
  isolation of `W` → the processed window, a mix or a voiced render → for
  a rendered segment its ramp render; `formable`, `last`, `status`),
  `requests` (the document's) and `exportRequests` (the export's passes),
  and `CompositionBuilder.processedAudioTracks` (a live segment's
  processed window as its source; `resolveSource`, `audioFamilies` and
  `fill` take the one map).
- `IsolationMix.swift` — a retimed segment's mix: `MixJob`, its name in
  `cache/isolated/` (the isolated file's name, a version, the Amount; the
  map and the points when an action moves it), the Amount per source frame
  through the inverse of the segment's map, and the writer
  `dry + a·(iso − dry)` in the source's own channel count. Called by
  `RampAudioRenders`.
- `VoiceProps.swift` — `audio.voice`'s Swift model (AU-140): `VoiceKind` in
  E8's order with its bare `name` ("Pitch" … "Cathedral", Clip ▸ Voice ▸'s
  items), `VoiceGroup` and its `kinds`, the popup titles ("Voice: Pitch" …
  "Space: Cathedral", built from the group and the name), each kind's own
  pitch; `dictionary` always carries `pitch`, `NSNull` when unset, so a kind
  change drops a stored one; `choosing(_:over:)`, what a chosen kind writes
  over a clip's voice (the popup's rule and the menu's, AU-158).
- `VoiceChain.swift` — the AU-141 table: `VoiceSettings` (semitones 0
  unless the kind reads pitch), each kind's chain as `Stage` values
  (TimePitch → EQ → Distortion → Delay → Reverb, scaled by the amount,
  band edges by `geo`), inertness, the measured makeup per kind, the units
  built (presets by `auAudioUnit.currentPreset`, every other parameter set
  and clamped to its tree), and `version`, part of the cache key.
- `VoiceRenderer.swift` — a clip window's voice effect rendered offline
  (AU-142): `writeInput` (the window as a stereo CAF, crossfaded with the
  isolated render when the clip isolates), then an `AVAudioPlayerNode` and
  the chain at 48 kHz stereo in 4,096-frame offline calls, the chain's
  latency discarded, cut at the window's end, mono as `(L+R)/2`, makeup in
  float, through `RampCAFWriter`. Called by `RampAudioRenders`.
- `VoiceCache.swift` — `cache/voiced/` (AU-144, AU-145): `VoiceJob` (with
  `sounding`, a retimed segment's own frames inside its padded window,
  silent outside them), the
  name, the ×1 request (an isolating clip's only once
  its isolated file is on disk; a retimed segment's is a stage of
  `RetimedSound.chain`), the requests, the Voice Effect status, and
  `CompositionBuilder.voicedAudio` (the READY renders a build reads into
  memory).
- `AudioPane+Voice.swift` — the Sound tab's Voice Effect section (AU-146),
  after Voice Isolation: Effect popup (a kind writes `pitch: null`;
  `voiceChoice`), Amount, Pitch for pitch/high/deep only, Status.
- `RampVarispeedStream.swift` — the Keep pitch off tape glide as a stream
  (SR1c): the map read at 48 kHz from any start (negative for a
  pre-roll), dropping source behind a bound from the map's steepest
  slope; `renderVarispeed` loops over it.
- `MP3Gapless.swift` — the LAME/Xing tag reader (pure) and `leadingTrim`, the
  encoder delay Core Audio leaves in when it reports no packet table: the
  48 kHz copy and the sync reader skip it (SY-36, SY-38), and so do the
  peaks, speech, the transcription extract and the reverse (SY-42, #309).
- `CompositionBuilder.swift` (`build` takes the composition's colour from its
  key's options: BT.709 for the SDR version, BT.2020/PQ for HDR10, spec §11
  HD-14; +`InstructionRanges`, +`Orientation` (each source's orientation
  codes and the tracks an instruction needs, a pure move at the 600 cap,
  SR2b), +`HeldFrame` (the held last frame: `heldTail`, `timeRange(of:)`,
  `oneFrame`, `convertsSources`, `keyed`, `missingClips`; it carries the
  `timeRange` warning), +`AudioTracks`, +`Silence` (an audio track none of whose segments
  has a readable source, its media missing or its reverse pending, holds the
  bundled `Silence.caf` copies back to back instead of empty edits, which
  failed the export; spec §11 #336),
  +`AudioPlacement`: where an audio segment is inserted, with the varispeed
  source lead (575 ticks, SY-24) and the noise-reduction track lead (6,400
  ticks, SY-25); `build` substitutes `AudioRateCopy`'s URLs for the audio
  pass; +`SourceRange`: a log media's range flag, read once per build from its
  forward video track and carried per instruction as
  `RecipeInstruction.fullRangeTracks`, spec §11 GR-22, and a VP9 track's
  `vpcC` bit when the key is absent, GR-23) — the
  app's ONE builder of the video composition, from an
  `AVVideoComposition.Configuration` it keeps on
  `BuiltComposition.videoConfiguration` (#91; a variant — Preview Quality's
  size, an export row's rate — is that value with one field changed, never a
  `mutableCopy()`), shared by the preview, both
  export passes and the offline frame. **Do not give it a preview-shaped
  argument**; the `metering` flag is passed true by `Playback.startRebuild`
  and nothing else. `fill` holds a video track's last frame over any part of
  a segment the track does not cover (a screen recording's picture ends at
  the last screen change). `+InstructionRanges` ends the last instruction
  exactly on the composition when the two differ by under a tick — AVPlayer
  refuses an invalid composition SILENTLY, black at every time, while the
  generator and the writer tolerate it. `+AudioTracks` builds the audio
  half: an audio plan track becomes one composition track per source stream
  format (spec §11 R2-1) — a tapped track that changes format part-way
  STALLS the player (kpgalligan/framejob#34), so never feed one composition
  track two formats. `+AudioTracks` also holds `audioParameters`, whose
  `volumeLegs` holds each composition track's envelope at its first sounding
  segment (one whose source resolved) from time 0: AVFoundation starts an
  input at 1.0 and slews every change at full scale per 1200 frames (#87,
  §11 #87).
  `addPlaceholderIfNeeded` gives a plan with a duration a one-frame
  `Blank.mp4` track scaled across it when it has no video track, or when its
  composition, audio included, ends a tick or more short of the plan (only
  generated clips after the last media, #523); its id is one past every plan
  id. The preview's item, both export passes and the offline frame all rely
  on it.
- `RecipeSource.swift` — the process-wide registry the compositor reads a
  recipe from (§7.6): a slot per document (`ProjectDocument.recipeKey`) and
  per export (`Exporter` mints its own), the project published under `set`
  after every edit and the `RecipeOptions` (`RecipeOptions.swift`) stored
  BESIDE it per key, both read under one lock hold in `recipe(for:at:)`; a
  document's key also holds the media URLs `Playback.update` publishes, which
  `lookURLs(for:)` answers so the preview finds a LUT added or relinked after
  its composition was built (an export or `render_frame` key falls back to its
  instruction's own map). A frame's key also holds `setDrawsFrom`/`drawsFrom`,
  the first tick a pre-rolled one-frame read draws (spec §11 #685). Since CU3a2 (spec §11 CU-37) each key's cursor files
  too: `setMediaURLs(_:project:for:)` publishes the document's and wants its
  clips' tracks of `CursorTracks` (owner the key), `setCursorFiles` an export's
  or a frame's, `cursorFiles(for:)` what the compositor reads; `unregister`
  releases the owner on a utility queue, never on the caller's thread (CU-37 (e)).
  It also holds the keys whose frames are delivered deeper than 8 bits (spec
  §11 PR-16; `markDeep`, `deliversDeep`, cleared by `unregister`): an export's
  for a row `Exporter.graphicsDeep` takes, an offline frame's once it comes
  out deep; never a document's. `MetalRenderer.source(for:)` reads it for a
  shape layer, a matte member included, and `render` for the frame's matte
  coverage, `r16Unorm` on a key it holds (spec §11 PR-19, which withdrew
  PR-17 and PR-18).
- `GraphicRegistry.swift` · `LayerRenderersGraphic.swift` — a graphic layer
  drawn (road map 10). The registry maps a `RecipeSource` key to one
  immutable `GraphicSet` (library, `libraryVersion`, each module `.compiled`
  with `meta`/`schema` or `.failed`), installed at store start and swapped on
  `.graphicsDidChange` — a NEW library and every module recompiled only when
  `library` is true (or the last library failed to build), else just the
  named modules against the existing (frozen) library. `install`/`update`/
  `remove`/`entry` are main-only (`compile` is internal: the browser's
  `GraphicTemplateLibrary` compiles the templates with it); `resolve` is the one cross-thread read of
  the set: a document's own key at the 250 ms preview budget, a PINNED
  offline key at 2 s, else nil — the slate. `resolve` answers a `Resolved`
  {set, budgetMs, deep}: a document's own key is never deep; a pin is deep
  when `pin(_:for:deep:)` or `markDeep` said so (spec §11 PR-15: an export
  row that keeps more than 8 bits, `Exporter.graphicsDeep`; a `render_frame`
  or Save Frame… that comes out deep in a format that keeps depth). A deep
  key's raster is 16 bits a channel, its texture `.rgba16Unorm`, its texture
  key ends `:16`, a matte member's too (spec §11 PR-19: a deep frame's
  matte coverage is deep). **An offline key draws only what
  its caller pinned** (`pin(set, for: key)` with the document's
  `snapshot(for: recipeKey)`, captured on main): every `pin` has its `unpin`
  — `Exporter.releaseRecipeKey` (from `finish` AND `deinit`), and
  `renderFrameReported`'s `defer`. A
  pin also keeps its REPORTS: the first failure in a slot of its own for the
  pin's life, then at most 64 warnings distinct by graphic and messages,
  frame aside (`sameWarning`, G-24 (c)), so a warning can never displace a
  failure. `GraphicModule.compileWarnings` decodes describe's `warnings`. `LayerRenderersGraphic` hands the engine the core's
  own `props_json` / `ctx_json` untouched and keys the texture by the SVG
  TEXT, the size and the library version, in `LayerRenderers`' separate
  six-entry graphic pool. A graphic that fails — no module, not compiled, a
  throw or timeout, a refused raster — draws its ERROR CARD, keyed by its
  own text in the graphic pool, never the last good frame; a raster's
  warnings ride in `Rendered.warnings` so a pool hit still reports them.
  Only no set and a failed upload are nil.
- `GraphicPrefetch.swift` — an export's graphics rasterized AHEAD on worker
  threads (spec §11 G-26, #127): only an `ExportWriter` export with a
  pinned set and a graphic in range. `activeProcessorCount − 1` Foundation
  `Thread`s (8 MiB stacks, their QuickJS engines dying with them) walk
  `range.start + i × frameDuration` on the export's key, reading only
  `RecipeSource.recipe(for:at:)` and `GraphicRegistry.resolve` (the pin,
  G-13), and fill `Slot`s — exactly `LayerRenderers.graphic`'s inputs —
  with a texture key and a raster; held within the process's one budget
  (a quarter of physical memory, spec §11 G-37, `GraphicPrefetch+Memory.swift`)
  and at most `entryCeiling` (1,024) entries a session. `LayerRenderersGraphic` asks `take` on a pool MISS and uses the
  raster only when the worker's texture key equals its own, else rasterizes
  as before; a pool hit `discard`s the slot. The compositor still runs
  `svg`, records every report and draws every card (G-8), so the file is
  the serial path's. One `NSCondition` guards everything; a worker never
  waits holding an unfinished entry, so `take`'s wait always ends.
  `FrameJobGraphicPrefetchOff` (YES) is the measurement switch; each session
  logs one `[framejob] graphic prefetch: …` line once it is stopped and its
  last worker has exited. A PLAYING preview runs a FOLLOWING session on the
  document's own key (spec §11 G-36, `Playback+Prefetch.swift`): the
  compositor `reach`es each frame it asks for, and the workers skip past it;
  `reach` ignores ticks outside the session's range, a seek's session follows
  nothing until a request lands in its first `armFrames`, a following
  session frees what falls below the floor, and its same-texture shortcut's
  (`deferred`) entries count as misses, not mismatches. A wait `stop` ends
  counts as nothing. A BACKGROUND session (spec §11 G-38, `start(background:)`
  → Bool, `stopBackground`) is a paused pass from the playhead at utility QoS
  straight into the kept frames; it is refused beside any following session,
  and a following session's start ends it. `aheadOrigin` is the last pass's
  key and start: a play from it waits in `claim` and `insert` rather than
  push out the frames drawn ahead. A pass's end line (`done`, `full`,
  `stopped`) is written at its stop. `Slot` lives at the foot of
  `LayerRenderersGraphic.swift` (a pure move under the cap) and carries the
  depth its raster is drawn at (its key's, spec §11 PR-15), so `rasterBytes`
  counts a slot's own raster. `GraphicPrefetch+Background.swift` holds a background
  session's own branches — `stopBackground`, and the pass's arms of `draw`
  and `finish` as `passDeferred` and `passFinished`, under `condition` — a
  pure move under the cap (#596); the rest of that seam is named in
  `designs/adr/app-file-history.md`.
- `GraphicPrefetch+Memory.swift` — the graphic rasters' one memory budget and
  the frames a document keeps (spec §11 G-37, #127): a quarter of physical
  memory covers every session's held rasters and the kept frames, which give
  way least recently used first and are trimmed to `max(0, budget − held)`
  on every change; memory pressure halves the budget (warning) or sets it to
  0 (critical). Only a `Playback`'s key keeps, under the texture key, so a
  kept raster is the serial path's; a pool miss checks the kept frames
  first. A document's close stops its session and drops its kept frames
  (`stopGraphicStore`); `deinit` unregisters. `FrameJobGraphicKeepOff` (YES)
  keeps nothing. The decoded-image cache's limit (G-39) is `budgetBytes / 16`
  at the level in force, set at launch and in `setPressure`;
  `FrameJobGraphicImageCacheOff` sets it to 0. A background pass's frames are MARKED drawn ahead
  (`beginAhead`, `followAhead`, `endAhead`, `roomAhead`): the trim takes
  unmarked frames first, a mark clears as a play reaches its frame, and a
  marked frame pushed out unreached is counted (`ahead_evicted`). A pass
  holds a `ProcessInfo` activity, so App Nap does not slow it, until it ends
  (`passActivity`, `endPassActivity`; the owner's choice, G-38).
- `FrameRecipe.swift` — the frame recipe's Swift side (spec §7.3), decoded
  leniently: `RecipeCanvas`, `RecipeSourceRef`, `RecipeTransition`,
  `RecipeClipRect`, `RecipeLayer` (with `matte`, `dissolve`, `cursor` — CU-32's key, drawn
  by `Compositor+Cursor.swift` since CU3a2 — `cutout`, CO-21's, drawn by `Compositor+Cutout.swift` since CO2a2,
  and `blur`, CU-114's, drawn by `Compositor+MotionBlur.swift` since CU11b)
  and `FrameRecipe` (with
  `mattes`), out of `ProjectSnapshot.swift`; the canvas hit-tests through `CanvasLayerBox`.
  `FrameRecipe+Mattes.swift` holds `RecipeLayerMatte`, `RecipeLayerDissolve` and
  `RecipeMatteGroup`, a pure move out of it (road map creator-jobs CJ0d, T14).
  `FrameRecipe+Source.swift` holds `RecipeSourceRef`, a pure move out of it (road map stage-3d ST2, T5).
  `FrameRecipe+Blur.swift` holds `RecipeBlur`, `RecipeBlurSample` and `RecipeCursorShutter`
  (`RecipeCursor.shutter`), lenient (road map creator-jobs CU11b, spec §11 CU-114).
  `FrameRecipe+Filters.swift` holds `RecipeFilterFrame` (`RecipeLayer.filterFrame`, the frame, time, seed and unit a
  written filter draws from) and `RecipeLayer.writtenFilters`, the entries to draw (spec §11 WF-25), which
  `Compositor+Filters.swift` draws.
- `WaveformAnalyzer.swift` (the four scopes' GPU passes over
  `Resources/Shaders/Waveform.metal`: waveform, parade, vectorscope, histogram;
  `WaveformTrace`; pass-keyed, the kind-keyed forms ×1 wrappers; each pass
  takes the frame's `ScopeSignal`, the kernels' 0/1 `signal` uniform) ·
  `ScopeSignal.swift` (`sdr` or `hlg`: what a scope's frame holds, from the
  recipe canvas it was drawn with — an HLG project's SDR version is `sdr`;
  it picks the kernels' constants, the JSON's keys, the panel's scale,
  captions and targets, and adds nothing to an SDR trace, spec §11 HD-8,
  HD-15) ·
  `ScopeTraces.swift` (`ScopeKind`, `ScopePass` — a kind and, for the
  vectorscope, its zoom, spec §11 GR-31 — `ParadeTrace`, `VectorscopeTrace`
  with its zoom and off-plot count, `HistogramTrace`, `ScopeTrace`, their
  JSON, each with its `signal`; spec §11 GR-10) · `WaveformTap.swift` (`WaveformTaps`:
  `Compositor.serve` offers each composed frame by recipe key, with its
  signal; one command
  buffer per frame for the shown passes, not kinds, so two vectorscope zooms
  are two passes; one pass in flight per key and one pending slot the newest
  frame replaces) · `ScopesPanelView.swift` (View ▸ Scopes' panel: two slots
  with pickers, the shrink-to-fit layout and its 360 pt floor,
  `zoom(_:slot:)`) · `PreviewTagViews.swift` (`PreviewTag` and
  `PreviewTagView`: the Ungraded, Selection and SDR Version tags over the
  preview, one view per kind with its accessibility id unchanged; `+Seeing`'s
  `previewTag(_:)`, #358) ·
  `ScopeSlotView.swift` (a slot: the picker, the caption — it follows the
  trace's signal — the body and its readouts, and the vectorscope's zoom,
  kept across a pick away and back) ·
  `WaveformTraceView.swift` · `ParadeView.swift` · `VectorscopeView.swift`
  (its rim ticks, and `VectorscopeZoomCells`, the "1× 2× 4×" cells) ·
  `HistogramView.swift` (the slot bodies) ·
  `EditorViewController+Adjustment.swift` (Insert ▸ Adjustment Clip, spec §11
  GR-6: its span — In/Out, else the selection, else the timeline — the
  front-most free non-matte track or a new front "Adjustment" track, one undo
  step, and its validator arm) ·
  `EditorViewController+Seeing.swift` (View ▸ Show Ungraded, View ▸ Show
  Selection, View ▸ Show SDR Version and View ▸ Scopes, the tag stack,
  `installSeeing`, which puts the Loudness Meter's column between the canvas
  and Scopes through `installLoudnessPanel`, AU-75, and their validator arm;
  spec §11 GR-4, GR-5, GR-10, GR-13, HD-14) — the grade's seeing tools. Show SDR Version writes no UserDefaults
  (not a persisting item) and changes no pixel in an SDR project. Show
  Ungraded sets `RecipeOptions.ungraded` on the
  document's own key only, so an export or `render_frame`, which mint their
  own keys, never see it. `armCanvasMode` pins the modal overlays to the
  canvas, not the pane, because the panel shares the pane.
- `TrackMatte.swift` — a track's matte mode, mirroring `model_matte.rs`: raw
  values, `displayName`, `shaderCode` (the case index — a shader
  discriminant, append only) and `target(of:in:)` (the core's
  `matte_target`, for the chrome only); `TrackSnapshot.matte` decodes it
  leniently.
- `PreviewHold.swift` — the hold over a player layer across a structural
  rebuild's item swap (spec §11 #654): a plain `CALayer` sibling above the
  player layer showing the outgoing compositor's `lastComposedFrame`
  (its IOSurface, so a `cacheDisplay` may paint it), begun before the swap
  and released at the new item's first displayed frame, at most its
  limit after the first completed seek, or at once when playing; none is
  begun for an HLG composition or a paused playhead at the timeline's end.
  `tools/proof/insert_flash_probe.py` is its proof.
- `Compositor.swift` (it keeps `lastComposedFrame`, set under its lock
  after each frame finishes, for `PreviewHold`; `serve` finishes a request
  before its key's `drawsFrom` tick undrawn, a one-frame read's pre-roll,
  spec §11 #685) · `MetalRenderer.swift` (`final class MetalRenderer`:
  the device, the pipelines, the caches and `render`; a pure move out of
  `Compositor.swift`, issue batch B95) · `Compositor+Sources.swift` (a
  layer's source texture: `source(for:…)`, `texture(from:)`) ·
  `Compositor+Input.swift` (step 0,
  `InputStage`, `InputUniforms`, `InputPass` — the input pipeline and its
  empty LUT slot, which `InputStage` and `LayerLift` both draw through — and
  `ConvertingCompositor`, the class a
  composition holding an HLG, PQ or wide-gamut source, or a media with
  Camera Log, is built with, spec §11 GR-15, GR-16; a layer's `input`
  chooses before the frame's labels; in an HLG project the HLG arms,
  `InputUniforms`' HLG fields, spec §11 HD-2, HD-3, HD-13) ·
  `InputConversions.swift` (the selector, `choose(input:buffer:output:)`,
  `uniforms(…, output:)`, and every number Frame Job chose — a log curve's
  code domain by its media's range flag, GR-22; the SDR→HLG lift's CPU
  twins `liftSDR`, `unliftSDR`, `unliftedPick` and `coreMedia709Toe`) ·
  `OutputTransform.swift` (`DynamicRange`, mirroring the core's: an HLG
  project's picture, `hlg`, `pq` or `sdr`; the SDR version's knee and the
  output pass's uniforms, answered only when the key asks for `sdr` or `pq`,
  spec §11 HD-4, HD-5, HD-14) · `Compositor+Output.swift` (the output pass:
  one quad after the last layer reading the destination, drawn for an HLG
  project's SDR version or PQ and for every linear-light project, so an HLG
  master and every encoded SDR frame are the bytes they were) ·
  `LayerLift.swift` (an HLG project's lift of every layer Frame Job draws,
  once at upload by step 0's `.sdr` arm, and an HLG or PQ still run through
  its own step-0 arm in either output, spec §11 HD-19; an LRU of
  `LayerRenderers.cacheLimit + graphicCacheLimit` entries keyed by the
  source texture, hit only when source, conversion and output all match) ·
  `LRUCache.swift` (the one least-recently-used policy the renderers' texture
  pools, the lift and the grade textures' caches — `LutTextures`,
  `CurveTextures`, `LookTextures` — hold; not thread-safe, each caller keeps
  its own lock) ·
  `StillColor.swift` (a still's step-0 arm from its colour space: HLG or PQ
  over BT.2020, P3 or BT.709, else none — SDR stills draw as before) ·
  `StillGainMap.swift` (a still with an ISO or Apple HDR gain map, HD-22,
  #322: in an HLG project only, ImageIO's HDR decode encoded to PQ and run
  through `.pq(.bt2020)` at the rendition's own peak; the base everywhere
  else, thumbnails included) ·
  `ChromaKeyHDR.swift` (`KeyReading`: how an HLG project's chroma key reads
  a keyed layer — GR-15's HLG or PQ arm for an HDR source, so a key means
  the colour an SDR project shows; `.log` for a built-in Camera Log clip
  (HD-20, #324: the HLG log arm undone, then GR-16's SDR log arm); HD-13 (h)'s
  un-lift for every other layer; the shader's `keyReading` uniform and the eyedropper's pick) ·
  `Compositor+Uniforms.swift` ·
  `Compositor+Shadow.swift` · `Compositor+Matte.swift` · `MattePlan.swift` ·
  `Compositor+Dissolve.swift` · `Compositor+Adjustment.swift` ·
  `Compositor+Selection.swift` (the blurred qualifier's selection map, spec §11
  GR-35) ·
  `Compositor+Cursor.swift` (`MetalRenderer.cursorSprite`: the uniform block's
  cursor group from `CursorTracks.ready` and the core's `state`, a reversed clip
  read at `pivot − at − frame`, and the sprite for `texture(5)` — the recorded
  image, else Frame Job's arrow for `style: arrow` or a frame with no image
  (CU-41) — the placeholder when none; spec §11 CU-33) · `CursorSprites.swift`
  (a cursor image's texture made once, lifted in an HLG project, an LRU of 64,
  + Frame Job's arrow rasterized once per pixel size and output through a
  `GraphicLibrary` it owns, a second LRU of 64 (CU-41); `uploads` the probe's
  count, arrows included) · `CursorArrow.swift` (Frame Job's own pointer, road
  map creator-jobs CU4, spec §11 CU-41: the 14 × 21 pt path's SVG, its hot spot
  (1.5, 1.5) and `pixelSize(pxPerPoint:scale:)`; no Apple artwork, CU-8) ·
  `Compositor+Cutout.swift` (`MetalRenderer.cutoutMask`: Remove Background drawn, spec §11
  CO-24…CO-27, CO-44 — `encodeCutouts`, once a frame after step 0 and before the mattes: each
  `.track` layer whose recipe `cutout` has `background` remove, looked up per request through the
  covering plan segment to the pack frame shown and its mask, then refined; `cutoutMask` reads its
  answer, the placeholder with `cutoutEnabled` 0 on any miss; never on a slate) ·
  `CutoutGuide.swift` (the guided filter, one per `MetalRenderer`, render queue only: three
  kernels over `rgba16Float` textures at twice the mask's size, a frame's answers by track and
  media, the mask itself where they cannot be made; `CutoutGuideUniforms` mirrors the shader's) · `CutoutMasks.swift` (per
  `MetalRenderer`, render queue only: plans per recipe key against a weak handle, packs per
  (cache folder, media) re-read only when the marker's stat, the media or its URL changes, the
  stamp `analysisRequest` would make, found windows, an LRU of eight `r8Unorm` mask textures
  uploaded as stored; `uploads` the count) · `CutoutLookup.swift` (pure: `CutoutPlan` — a
  handle's segments, reversed pivots and clip windows — and `CutoutLookup` — the source tick,
  a reversed clip's frame at `T − s − 1` and its mask by `end`, the coverage test, CO-5's
  `subjectFound`) ·
  `DestinationPass.swift` (the destination render pass as a value a shadow
  or a routed dissolve suspends and resumes) ·
  `CompositorEffects.swift` · `LayerUniforms.swift` (`LayerUniforms`,
  `ShadowUniforms`, `TransitionCode`) · `Resources/Shaders/Compositor.metal`
  — the per-layer pass. The working format is `rgba16Float`
  (`MetalRenderer.workingFormat`, from `Compositor.outputPixelFormat`,
  `64RGBAHalf`; spec §11 PR-1): every layer, blend, shadow and dissolve
  pipeline's attachment, the destination, each matte composite and dissolve
  half, and the shadow pair. The coverage is `r8Unorm`, or `r16Unorm` in a
  frame delivered deeper than 8 bits (spec §11 PR-19), and the blurred
  qualifier's selection map and its pair (`QualifierSurfaces`, the
  destination's size, spec §11 GR-35) are `r16Float`. `texture(from:)`
  wraps a buffer by its own format. Every video source decodes to
  `64RGBAHalf` (`Compositor.sourcePixelFormat`, spec §11 PR-2), clamped to
  0…1 where the shader samples it. The uniform block's field ORDER is a contract
  with the shader checked only by reading both, so change them in one edit; it
  is 164 floats (656 bytes): the tone group (spec §11 GR-2: the nine tone
  values, `toneEnabled`, then `lookAmount` and `lookEnabled`, spec §11 GR-7),
  then the wheels group (spec §11 GR-11: lift, gamma and gain as x, y, master
  each, `wheelsEnabled`, `curvesEnabled`, spec §11 GR-12, `hueCurvesEnabled`,
  spec §11 GR-32), the HLG group (`hlgOutput`, `liftedWhite`, `linearLight`,
  `keyReading`) and the cursor group (spec §11 CU-33: the sprite's rect, four
  ripples, the ripple colour, `cursorEnabled`, `cursorOpacity`, `rippleCount`,
  `rippleRadius`) and the cutout group (spec §11 CO-27: `cutoutEnabled`, `cutoutEdge`,
  `cutoutFeather`, `cutoutGuided`; provisional by landing order, CJ-8 (b)) and the cursor travel
  group (spec §11 CU-117 (d): `cursorTravelX`, `cursorTravelY`, `cursorSamples` — the
  shutter's sprite samples, below 1.5 the sprite drawn once — then `hideBound`, spec §11 WF-6: 0
  when HIDE did not run, 1 when slots 7 and 8 are its textures, 2 when slot 0 is too); a next field adds a
  group of four. A layer's look is a baked 33³ `rgba16Float`
  lattice at `texture(2)` on every layer, shadow-mask and adjustment draw
  (`LookTextures.swift`: the bake on the GPU, an LRU keyed by the look's whole
  definition from the recipe, a 2³ identity placeholder for no look or a failed
  bake; `LookProps.swift`: `LookProps`, `LookPatch`, `SplitTone`, the recipe's
  `RecipeLook`; `LookKind.builtIns` is the eight the gallery and menu offer). A
  layer's curves are a 1,024 × 2 `rgba32Float` strip at `texture(3)` on every
  layer, shadow-mask and adjustment draw — row 0 the tone composites, row 1 the
  hue curves (spec §11 GR-32) — (`CurveTextures.swift`, held by
  `LookTextures` as `curves`: an LRU of eight keyed by `ColorCurves`, a 2 × 2
  identity placeholder; `CurveTable.swift`: the Fritsch–Carlson spline and its
  periodic form for the hue curves, which the strip and the editor both draw
  from).
  An imported LUT's look (GR-8) binds the `.cube` file's own lattice instead
  (`LutTextures.swift`: read through `MediaImporter+LUT.swift` and the core's
  `rc_cube_*`, cached by path and modification date, nothing bound — the clip
  drawn ungraded — when the file is missing). A layer's cursor sprite is
  `texture(5)` on every draw through the two layer fragments (a layer, its
  reflection, its shadow's mask pass), the 1×1 placeholder when none;
  `layerSample` composites the cursor per source texel near it, before
  `gradeSample` (`Compositor+Cursor.swift`, `CursorSprites.swift`, spec §11
  CU-33). A layer's cutout mask is `texture(4)` on every draw through the two layer fragments (a
  layer, its reflection, its shadow's mask pass, a matte member, a routed dissolve's half), the
  1×1 placeholder when none, never on an adjustment pass; `cutoutCover` samples it at the
  display `uv` after the lens and the snap, before `orientedUV` — a video's as the guided filter's
  coefficients applied to the pixel's own luma, `cutoutGuide`, spec §11 CO-44 — and step 7b
  multiplies alpha by r0's remap only when `cutoutEnabled` is 1; the mask never passes step 0 or `LayerLift`, and a
  same-track dissolve whose incoming half is cut out gets no `partnerBox`
  (`Compositor+Cutout.swift`, spec §11 CO-27). A layer whose recipe `blur` lists samples is
  drawn by `Compositor+MotionBlur.swift`'s `drawBlurred`, the first statement of `drawLayer`
  (spec §11 CU-117): the prepared layer N times at its samples' placements (`sampleUniforms`;
  a travelling cursor drawn sharp at each sample's point) into one `MattePool` composite
  through `MotionBlurPipelines`' accumulate pipelines (source factors `blendColor`/`blendAlpha`,
  destination `one`, the blend colour 1/N), then laid on the pass once by
  `framejob_motion_blur_fragment` with the layer's blend, blending OFF. A clip with a region and a
  Blur, Sharpen or Pixelate filter, or with regions of both kinds, is hidden first
  (`Compositor+Hide.swift`, spec §11 WF-6): `hideFirst`, which `encodeLayers` calls between `prepare`
  and `drawLayer`, suspends the pass, copies the source and draws what Pixelate wins into the copy
  (`framejob_hide_fragment`), then what Blur wins into a second copy read from the first
  (`framejob_hide_blur_fragment`), with a two-channel cover beside them, all from `HidePool`
  (`InputStage`'s policy, keyed by format and size). A texture it cannot have fails the frame
  (`HideError`), never draws unhidden. Every draw through the two layer fragments binds the original
  source at `texture(6)`, the cover (or the placeholder) at `texture(7)` and the Pixelate-hidden
  copy at `texture(8)`; with `hideBound` 0 slots 0, 6 and 8 are one texture. A clip whose Blur
  filters reach more than 2.25 source pixels (about 9 %) is then blurred
  (`Compositor+Blur.swift`, spec §11 WF-7): `blurFirst`, which `encodeLayers` calls after
  `hideFirst`, draws the picture at the texture's own size, or at half it from 8 pixels of reach up
  (33 %, `BlurPlan.fullSizeTo`), with the key, Color and the cursor
  applied, read from what HIDE left and never the original, and blurs it across and then down
  (`framejob_blur_copy_fragment` or `framejob_blur_gather_fragment`, then
  `framejob_blur_pass_fragment`; two `rgba16Float` textures from
  `BlurPool`). The shader tells the size by comparing the two textures; `fullSizeTo` is never
  mirrored there. Step 3 reads that once at `texture(9)`, mixed with the thirteen samples up to 2.75
  pixels; at or below 2.25 they draw alone, and the bytes are what they were. `BlurPlan` mirrors the
  shader's `filterPlan`, `kBlurSmoothFrom` and `kBlurSmoothFull`: change both. A texel's place and
  BLUR's size come from the TEXTURE, a length in source pixels from the uniforms
  (`BlurPlan.displayPerTexel`), because a video's texture is its coded frame. Every draw through the
  two layer fragments binds `texture(9)`, the placeholder when BLUR did not run, and a texture it
  cannot have fails the frame (`BlurError`). A clip's written filters are then run over its finished
  picture (`Compositor+Filters.swift`, `FilterPool.swift`, spec §7.5d, §11 WF-28): `filterFirst`, which
  `encodeLayers` calls after `blurFirst`, draws the layer upright and alone at its cropped size
  (PREPARE), runs each filter's passes, and points `PreparedLayer` at the result under PLACE's block,
  so `drawLayer`, the shadow, the reflection and Motion Blur need no edit. Both blocks are the layer's
  own rewritten by `FilterStagePlan.prepare` and `place`: **a new field of `LayerUniforms` that draws
  something is turned off in one of the two, or it is applied twice.** `hideBound` 3 is PLACE's flag,
  by which the vertex stage samples `local`. `FilterPool` keeps, past a frame's end, only what that
  frame used, and a texture it cannot make fails the frame (`FilterDrawError`). The render queue asks
  only `WrittenFilterPrograms.state(named:in:device:)`, which never waits. **Nine pipelines from seven
  fragment functions**, the sixth built at two coverage depths (the eighth,
  `Compositor+Adjustment.swift`'s, is an
  adjustment clip's full-frame pass reading the destination, blending off, its
  weight times the qualifier's `q` (`QualifierUniforms` at `buffer(1)`) and a
  layer marked `selection` writing `q` × coverage as opaque grey instead; spec
  §11 GR-6, GR-13; the ninth, `Compositor+Selection.swift`'s map pass, renders
  a blurred qualifier's `q` into an `r16Float` destination-sized map that
  `MPSImageGaussianBlur` blurs (the shadow's `blurKernel` cache) and the
  adjustment pass reads at `texture(0)` behind `blurred`, the destination pass
  suspended and resumed as a shadow's; the coverage is never blurred; spec §11
  GR-35): the two programmable-blend pipelines MUST be built with
  fixed-function blending OFF, or the finished pixel is blended twice —
  invisible over an opaque destination, so a proof of it reads the ALPHA channel
  over a translucent one. A shadow's silhouette pass takes `maskState`, the
  gather specialization without the blend (defensive, not load-bearing). Motion
  blur adds three more (`MotionBlurPipelines`, built in `MetalRenderer.init`: the two
  accumulates and the composite), and HIDE two for each source format, built when a clip first needs
  them (`HidePipelines`), and BLUR three (`BlurPipelines`); `MetalRenderer.swift`'s own doc counts fifteen from ten
  fragment functions. A
  shadow's three passes and its canvas-sized pair are
  `Compositor+Shadow.swift`'s (`encodeShadow`); a layer's uniforms and source
  texture are made by `prepare` in `CompositorEffects.swift`, which
  `encodeLayers` calls once per layer. A video frame is premultiplied only when
  its buffer's `kCVImageBufferAlphaChannelModeKey` attachment says
  `PremultipliedAlpha` (`declaresPremultipliedAlpha`, asked by `source(for:…)`),
  and straight otherwise, an unlabelled one included (spec §11 G-35 (b)). A
  layer's uniform block is filled by `uniforms(for:…)` in
  `Compositor+Uniforms.swift`, with `partnerBox` and `clearColor`. The matte
  pass is `Compositor+Matte.swift`'s `encodeMattes`, run BEFORE the destination
  pass opens: each group the recipe's `mattes` lists is drawn by the layer
  pipelines into a pooled destination-sized target (`MattePool`), scheduled by
  `MattePlan.swift` (spec §11 MT-9: each cut set resolved once its last matte is
  drawn, a composite given back after its last resolve; the pool keeps what the
  renderer's last 30 frames held, a frame being one `render` call, and empties
  its coverages when the frame's depth changes), each cut set resolved by the
  sixth pipeline, the matte resolve (into an `r8Unorm` coverage, or an
  `r16Unorm` one in a frame `RecipeSource.deliversDeep` marks, spec §11
  PR-19, by its build of the coverage's format; source factor zero,
  destination factor `sourceColor`), into a pooled coverage the layer stage
  samples at `texture(1)` — every layer draw binds one, the 1×1 placeholder when
  nothing cuts it, and so do the shadow's silhouette pass and the reflection. A
  layer whose `matte.into` is non-null is never drawn on the canvas, and a cut
  naming a matte not drawn before it fails the frame (`MatteError.unordered`).
  Blending is in the ENCODED sRGB space, deliberately. `[[position]]` arrives in
  DESTINATION pixels, and `canvasPerDestX/Y` is what turns it into canvas pixels
  — an invariant that held only because the two had always been equal, until
  Preview Quality. A layer mid-transition blends `normal` because the CORE emits
  it; grow no second opinion here. Where two obscure regions cover one fragment
  the GREATER hiding wins. A layer's opacity is read as
  `RecipeLayer.drawnOpacity` (`CompositorEffects.swift`): the recipe's
  `opacity`, times `1 − word_dim × pause_dim` for a timed text page with no
  backdrop (spec §11 W-16). A routed `cross_dissolve` or `zoom` (a layer's
  `dissolve`, spec §11 MT-8) is `Compositor+Dissolve.swift`'s. `encodeLayers`
  walks a layer list — the canvas's in `render`, a group's members in
  `encodeMattes` (over a 3D card's canvas when the group's `stage` names one),
  a level's run on its card — at a dissolve depth and a stage depth, and draws
  each routed dissolve's two halves into two targets the pass's size
  (`takeScratch(like:)`), then mixes them onto the pass with the seventh pipeline
  (`framejob_dissolve_fragment`), which scales a zoom's halves about their
  anchors there. `drawLayer` is the one per-layer draw both use.
- `LayerRenderers.swift` · `LayerRenderersText.swift` · `LayerRenderersReveal.swift`
  · `LayerRenderersWords.swift` · `LayerRenderersBackdrop.swift` ·
  `LayerRenderersImage.swift` — text,
  shape and still descriptions to textures (premultiplied `bgra8Unorm`; a
  still deeper than 8 bits a component is drawn at 16-bit float and
  uploaded `rgba16Float`, spec §11 PR-6; a shape that draws a gradient
  (`ShapeProps.drawsGradient`) is drawn the same way when its frame is
  delivered deeper than 8 bits, `shape(_:hash:deep:)`, in a six-entry pool of
  its own, spec §11 PR-16, a layer on a matte track included (PR-19);
  `LayerRenderersImage` is the still arm — the plain, deep and HDR decodes, and a gain-map still's rendition in
  an HLG project, HD-22, whose texture answers its own `peak`),
  keyed by the recipe's `hash` (`RecipeSourceRef.cacheHash` is the WHOLE key;
  nothing here may append to it — a graphic's key is its SVG text instead,
  `LayerRenderersGraphic.swift`, in its own six-entry pool; `cached(_:pool:)`
  takes a `Pool`: `layers`, `graphics` or `deepShapes`). Text draws what the recipe computed; the
  LAYOUT is always the full text's, laid from `laidContent`, cached without
  the reveal or the word, and `reveal = 1` takes the plain `CTFrameDraw` path
  so a full reveal is byte-identical to no animation; a line or token at
  PARTIAL alpha draws inside a transparency layer so fill and stroke composite
  once. `LayerRenderersText` is measuring, layout, the per-axis `textInsets`,
  `textAttributes(_:scale:)` (the one attribute set, which `attributedString`
  and the canvas editor both take) and `drawText`, which dispatches — the
  words arm FIRST, then the three
  reveals, which are `LayerRenderersReveal`'s. `LayerRenderersWords` is a
  timed page (road map 8's W3): tokens of `laidContent` only, clipped at the
  whitespace midpoints; the active token `word − 1` scaled about its pill's
  centre, the pill filled UNCLIPPED, then the midpoint clip set in TEXT space
  so it scales with the token. `drawWords` takes the recipe's `glide`,
  `fill` and `dim` (spec §11 W-14; each defaulted to nil, each clamped to 0…1 —
  `glide` and `fill` there, `dim` and `pauseDim` in `dimAmount`): with `activePill.glide` not set and the
  other two nil it makes the calls it always made, in their order
  (`word_looks_proof.py` B1 holds an older project's frames to the bytes).
  A GLIDING pill is filled BEFORE the base pass in every frame of the page,
  between token `word − 2`'s pill and the active one's at `easeOut(glide)`
  when each lies on one line, else settled, scaled about its own centre; the
  active token then draws with no plate. A FILL clips the active ink at a
  hard edge on a whole device pixel (`left + fill × (right − left)`; the
  token's own clip bound at 1), with the upcoming ink right of it in
  `highlight` and nothing in `build`. A DIM is drawn in one of two places, by one rule
  (`wordDim(of:reveal:)`, spec §11 W-16): on a page with no backdrop the
  bitmap holds none of it and the compositor multiplies the layer's opacity
  (`RecipeLayer.drawnOpacity`); on a page with a backdrop `drawText` hands
  `drawWords` the dim, and it is one multiply of the page's bitmap
  (`scaleBitmap`) at `1 − dim × pauseDim`, after which `textBitmap`
  composites the backdrop under the words (spec §11 W-17).
  `LayerRenderersBackdrop` is the backdrop of a text page: its fully covered
  pixels written by vImage with CoreGraphics' own bytes, its edge by
  CoreGraphics; under the words on a timed page (spec §11 W-17).
  `dimAmount` is the one clamp, and the texture key is still the recipe's
  hash, `word_dim` included. None of the three moves a glyph or the box:
  `layoutKey`, `frameKey` and `wordHeadroom` do not read them.
  `wordHeadroom` sits inside `measuredSize`
  (zero with no style or a colour-only one; 0.45 em and 0.30 em are FLOORS
  under the formula, plus `wordHeadroomEdgePx` horizontally and `wordHeadroomVerticalEdgePx`
  vertically; with NO pill the horizontal term ADDS the popped stroke,
  `peak × outline / 2`, where a pill's keeps `− outline` — road map 8
  §10.7, W4a), so the box never depends on
  `word`, and `layoutKey` gains `case` and the headroom's inputs only when set
  — never `words`, `word`, `word_pop` or the three looks' values. `renderTextBitmap` is the drawn
  bitmap `renderText` uploads; its body is `static textBitmap`, which the
  Generate Captions sheet's preview draws with, off-Metal (road map 8's W4b). A shape's gradient SORTS its stops (the core
  does not police order), projects a linear ramp onto the box, and is ignored
  by `line` and `arrow`. `maxTextureSide` is never below
  `GraphicLibrary.maxSide`, since an error card is drawn through `bitmap(_:)`
  at the graphic's size; `core/tests/graphic_ffi.rs` reads its `static let`
  line, so it stays one integer literal.
- `AudioTap.swift` · `AudioTapSchedule.swift` · `AudioAutomation.swift` ·
  `AudioDSP.swift` · `AudioEQStage.swift` · `AudioCompressorStage.swift` ·
  `AudioNoiseReductionStage.swift` · `AudioLimiterStage.swift` — the
  `MTAudioProcessingTap` playback and export share, and the ten sample-level
  effects after voice isolation's crossfade, which runs first (AU-54,
  `AudioIsolation.swift`; a ready voice effect's render in its place,
  AU-143): the channel pick and the EQ and hum notch at the
  head (AU-30, AU-34: RBJ biquads in Double over 17 fixed positions, scalar per
  sample, designed at the cut; looked up `AudioTrackDSP.headLead` — SY-25's
  6,400 ticks — further ahead on a noise-reduced track, the tap's runs split at
  both lookups), noise reduction (a 512-sample delay the builder leads by,
  SY-25), the gate, the leveller and the de-esser (AU-47, AU-66: read at the
  compressor's lookup, and nil, touching no sample, until the clip's loudness —
  and the leveller's curve — is measured, AU-42; the leveller stateless, its
  run made per run at the lookup frame, nothing reset), the compressor, the
  mono fold (BEFORE
  the pan, or it is algebraically self-cancelling) and pan (constant-power,
  unity at centre), then the clip limiter (AU-20: a lookahead true-peak
  limiter last in the chain, told the clip's base volume because the fader is
  after it, AU-22; its 158-sample delay led out by `AudioShift.limiterLead`,
  1,975 ticks, with the tap looking spans up `lookupLead` ahead, AU-23; FIR
  taps and the box sum as element-wise vDSP, never scalar loops, which miss
  the tap's real-time deadline in the Debug app's `-Onone` build). A track
  whose clips ask for none is bit-identical. `AudioTap.swift` is the tap
  (`AudioTapContext`; `AudioTap.make` in `AudioTap+Make.swift`), which walks a
  block in stretches of one speed (`AudioTapClock.swift`, spec §11 AU-170: a
  constant speed with Keep pitch on is scaled AFTER the tap, so its samples are
  not timeline frames; `CompositionBuilder.fill` answers the spans it scaled,
  never the block's own reported duration, which is the inverse);
  `AudioTapSchedule.swift` is what a
  track's tap is told when the composition is built (`AudioDSPSpan`,
  `AudioTrackDSP`, `AudioDSPParameters`, `AudioDSPSource`), a pure move out of
  it (road map "audio" AP0). `AudioAutomation.swift` (road map "audio" AP8b,
  spec §11 AU-85…AU-88) reads the plan's per-segment `automation`:
  `PlanAudioPoint`, `AudioProps.interpolated` (numbers linear, presence,
  switches and the held slope, mains, harmonics and leveller response from the
  left), `AudioDSPAutomation` (with the clip's leveller curves as a base fact;
  a run's settings at its anchor on the absolute
  32-frame grid, runs cut at grid boundaries and point frames, the track-wide
  stages from any point), `AudioPanRamp` (the pan per sample, scalar) and
  `AudioPatch.routedInsideAction` (the inspector's base/end split).
  `AudioDSP.swift` keeps the parameters
  (`AudioCompressorSettings`, `AudioLimiterSettings`, `AudioClipDSP` with its
  `channels`, `eq`, `gate`, `leveller` and `deEsser`), the pan law and the
  chain (`AudioDSPChain`, whose order is the channel strip's); each stage is a
  file of its own, `AudioEQStage.swift` (AP3), `AudioCompressorStage.swift`,
  `AudioNoiseReductionStage.swift` and `AudioLimiterStage.swift` (the first two
  pure moves out of it, AP0), `AudioGateStage.swift` and
  `AudioDeEsserStage.swift` (AP4, below), and `AudioLevellerCurve.swift` and
  `AudioLevellerStage.swift` (AP6b, below).
  `AudioTapSchedule.swift` also holds
  `AudioDSPParameters(snapshot:levels:curves:)`,
  `pendingLevels` and `measured(project:cache:)`, the resolution `Playback`
  and `AudioDSPSource`'s fallback use; isolation and ramp callers keep the
  levels-less init.
- `AudioTrackDynamics.swift` — a timeline track's compressor and limiter
  (format 36, spec §11 AU-150, AU-151, AU-153): `AudioTrackDynamicsSettings`,
  `AudioTrackDynamicsStage` (the clip's compressor then limiter, latency 158
  with a limiter), which the export runs on each track's sub-mix
  (`ExportMixRead.swift`), and `AudioTrackEnvelope`, which a metering build's
  tap gains by before the stage (×E at grid frame `g + L`) and divides by
  after (÷E at `g`), so the preview's stage is post-fader approximately.
  `AudioDSPParameters.trackDynamics` stays outside `isEmpty`, so a
  non-metering build's taps are what they were.
- `AudioBiquad.swift` · `AudioEQProps.swift` · `AudioEQCurveView.swift` ·
  `AudioPane+EQ.swift` · `AudioPane+HumChannels.swift` — road map "audio" AP3
  (spec §11 AU-30..AU-38): `AudioBiquad` the RBJ design (`AudioEQSettings`,
  `AudioEQDesign.design` into 17 fixed positions, `magnitudeDB`, `responseDB`),
  the one design the stage runs and the curve draws; `AudioEQProps` the read-only
  mirror's `EqProps` (whose `dictionary` writes every slot, `NSNull` when off,
  because a patch merges per key), `HumProps`, `AudioChannelChoice` and the
  presets (`EqPreset`, each writing only its own slot); `AudioEQCurveView` the
  drawn response at 48 kHz; `AudioPane+EQ` the EQ section and
  `AudioPane+HumChannels` the Channels and Hum sections, after Voice Effect
  and before Noise Reduction, all animated through actions (AU-88).
- `AudioEnvelopeFollower.swift` · `AudioGateStage.swift` ·
  `AudioDeEsserStage.swift` · `AudioDynamicsProps.swift` ·
  `AudioDynamicsLevels.swift` · `AudioPane+Dynamics.swift` — road map "audio"
  AP4 (spec §11 AU-40..AU-48): `AudioEnvelopeFollower` the linked peak
  detector, peak follower and one-pole coefficients the compressor, the gate
  and the de-esser share (`AudioEnvelope`, `AudioPeakFollower`; the
  compressor's exact Float arithmetic, so its bytes did not move, AU-40);
  `AudioGateStage` the downward expander/gate and `AudioGateSettings` (AU-40,
  AU-43), open when fresh or reset; `AudioDeEsserStage` the split-band
  de-esser — a 24 dB/oct Butterworth sidechain, an LR4 crossover and
  `low + g·band`, which never boosts — and `AudioDeEsserSettings` (AU-44,
  AU-45); `AudioDynamicsProps` the mirror's `GateProps` and `DeEsserProps`
  (format 33) and `LevellerProps` (format 37); `AudioDynamicsLevels` each
  gated, levelled or de-essed clip's measured loudness (its `ClipLoudness`
  reading, AU-41) and each levelled clip's curves by response (`curves`,
  AU-66 (e): pending on the loudness or the speech, unmeasurable where speech
  detection is unavailable), their memos (never a pending answer; the curves'
  with the `media.speech` read), the `loudness` and `speech` posts' drop and
  `.reversedMediaDidChange`, and the export's `wait` on a pending level or
  curve (AU-42); `AudioPane+Dynamics` the Gate, Leveller and De-esser sections
  after Noise Reduction (AU-48, AU-66).
- `AudioLevellerCurve.swift` · `AudioLevellerStage.swift` — road map "audio"
  AP6b's leveller (spec §11 AU-66): `AudioLevellerCurve` the material's level
  per 10 ms played step relative to L, made ahead of time from a
  `ClipLoudness` reading and its speech mask (phrases split at 0.5 s breaks,
  long phrases over a 3 s speech-only window smoothed forward then back over
  half the response, short phrases and the edges a neighbour's value, breaks
  held then glided over their last 0.25 s), keyed by segment start;
  `AudioLevellerSettings` (the target, the caps and the curve for the
  response) and `AudioLevellerRun`, the stateless gain after the gate and
  before the de-esser: the gain at each step centre, interpolated per sample
  on the tap's lookup frame.
- `Exporter.swift` · `ExporterLoudness.swift` · `ExporterSettings.swift` ·
  `ExporterWriter.swift` · `ExporterWriter+Settings.swift` ·
  `ExporterWriter+Chapters.swift` · `ExporterWriter+Audio.swift` ·
  `ExporterWriter+Pump.swift` (`ExportWriter`'s pump, whose `read:` is a
  closure — the video output's, or `ExportMixRead.next` — and the master's
  tail; a pure move out of `ExporterWriter.swift`, AP10c's toll T1) ·
  `ExportMixRead.swift` (the export's float read, spec §11 AU-152: one mix
  output, or the tracks' sub-mixes read in step, each through its track's
  compressor and limiter, and summed before the master; the writer, the
  stems, WebM and the measurement read through it) · `ExportAudioMaster.swift` ·
  `ExportStraightAlpha.swift` · `ExportStraightAlphaHalf.swift` ·
  `ExporterImageSequence.swift` · `ExportAudioEnd.swift` ·
  `ExporterErrors.swift` · `ExportAside.swift` (spec §11 #531: the hidden
  `.framejob-export-<UUID>` sibling every export writes, `swap` — `rename(2)` over
  the path, only from `Exporter.finish` on a success — and `discard`, which also
  removes ImageIO's `.<name>-XXXX` part-file) · `ExporterGraphics.swift` ·
  `ExporterWriter+Time.swift` ·
  `Exporter+Frame.swift` (the offline single frame, `renderFrame` /
  `renderFrameReported`, a pure move out of `Exporter.swift`, road map creator-jobs
  CU3a2's toll; it carries the `copyCGImage` warning; a frame showing an
  open-GOP file's leading picture goes to `DeepStillFrame.read` from
  `FrameSeek.start`, and `RenderedFrame.timedOut` carries a bounded read's
  timeout to `render_frame` and Save Frame, spec §11 #685) · `Exporter+Cursor.swift`
  (`ExportCursorWarning`, `waitForCursors`: an export waits for every clip's cursor
  track, a frame for its own, a failed file one warning per media, spec §11 CU-37;
  `cursorWarningSuffix` — " 1 cursor warning" / " N cursor warnings", then " (hover for
  details)." or "." — and `cursorWarningDetails`, the sentences one a line, which the Export
  Queue row's message and tooltip and the progress sheet's line and tooltip show after the
  graphic count, CU3b, spec §11 CU-38 (c)) · `Exporter+Reverse.swift` (`ExportReverseWarning`:
  the reversed clips an export plays that its build found no copy for, from
  `BuiltComposition.pendingReverses`, and `render_frame`'s `slated`; nothing waits, spec §11 #734) ·
  `Exporter+Masks.swift` (road map creator-jobs CO2b, spec §11 CO-22 (e), (f): `waitForMasks`,
  the export's wait for every person mask its range draws (none for a sound file, #755), called by `withRampAudio` BEFORE its
  image-sequence guard so GIF and APNG wait too, under a lane owner per export key released by
  `releaseMasks` inside `releaseRecipeKey`'s `ramp` deferral — `AnalysisLane.wait` asks
  `cancelled()` under the lane's lock — failing `cutoutFailed`; `waitForFrameMasks`,
  `renderFrameReported`'s when `cutoutWait` is positive, `frameCutoutWait` 30 s for
  `render_frame` and Save Frame, answering `RenderedFrame.uncut`; `cutoutSentences`) ·
  `Exporter+Filters.swift` (spec §11 WF-29 (c) to (e): `waitForFilters`, one deadline of 10 s over its
  names, in slices of 0.25 s that hear Cancel; `waitForFrameFilters`, `renderFrameReported`'s, for what the
  recipe names; `waitForExportFilters`, `withRampAudio`'s, for every file in the folder; each answers the
  `UndrawnFilter`s, which `RenderedFrame.undrawnFilters` carries, and logs one line; `filterUses`, the filters a
  range can show by the core's `shows_video` rule, and the throw of `ExportError.filtersUndrawn` for those of them
  without a program, before anything is written, WF-30 (e)) ·
  `Exporter+Sources.swift` (spec §11 #726 (d): `ExportSources`, the files an export plays in
  its range, `require`d before the waits and as the composition is built, and
  `goneWhileWriting` asked in `finish`, or before stems replace their files, for what is opened
  as the file is written; a gone one is `ExportError.sourceGone`, never a gap) ·
  `ExportAV1Encoder.swift` · `ExportVideoEncoder.swift` (the `ExportVideoEncoder` protocol,
  `ExportEncodedPacket`, `ExportRateTable`, spec §11 CX-16) · `ExportVP9Encoder.swift`
  (`VP9Encoder`, libvpx through `app/Bridging/FrameJobVPX.h`'s two `static inline` shims for
  the `vpx_codec_enc_init` macro and the variadic control; `Plane`, `keyInterval` and
  `alphaCQLevel(pixels:)`, the alpha level by size band, CX-17 (6)) ·
  `ExportVP9AlphaEncoder.swift` (`VP9AlphaEncoder`: two `VP9Encoder`s, keys forced on the same
  frames, packets paired by pts, a mismatch refused, CX-17) · `ExportI010.swift` (+
  `Resources/Shaders/ExportI010.metal`; 10-bit I010, or 8-bit I420 for `vp9_webm`'s SDR picture,
  and `vp9_alpha_webm`'s alpha plane) ·
  `ExportAV1Picture.swift` (each picture's CICP, luma weights and HDR10 strings, CX-14) ·
  `ExportAV1Track.swift` · `ExportEncodePump.swift` (picks SVT-AV1 or libvpx by the settings'
  `writer`; straightens `vp9_alpha_webm`'s frames first, G-35) · `ExportSheetSpeed.swift` ·
  `ExportSheetAudioBits.swift` (the sheet's Bit depth row after Quality, live on `audio_wav`
  and `audio_aiff` only, spec §11 AU-29) ·
  `ExportSheetStems.swift` (the export card's Stems row after Bit depth — None, One per
  Track, One per Track Name — live on the three audio rows, spec §11 AU-108) ·
  `ExportStems.swift` (the stems pipeline, spec §11 AU-108: `ExportStemsPipeline` wraps the
  mix's `ExportWriter`, then writes each stem from a fresh build on the export's key read
  through only its composition tracks (`BuiltComposition.selectingAudio`) into an
  `ExportWriter` whose master neither gains nor limits (`ExportAudioMaster(limits: false)`);
  the file names, `summary`, the source-collision refusal, nothing left by a failure or a
  cancel) ·
  `ExportPacketSink.swift` (where the pump's AV1 packets go: the MP4 passthrough input or
  the WebM writer; `append` carries the `alpha` packet) · `ExportWebMWriter.swift` ·
  `ExportWebMWriter+Audio.swift` (the WebM audio pump, C5's toll T2) · `ExportWebMLayout.swift` ·
  `ExportOpusEncoder.swift` · `ExportWebMDevFault.swift` (`-RCDevWebMFault`, and
  `-RCDevExportFault` for `ExportWriter`'s pumps, spec §11 #378, dev only)
  — the `av1_webm` row (spec §11 CX-15): `ExportWebMWriter` gives the video output and
  the audio mix output ONE `AVAssetReader` EACH, and each pump cancels only its own,
  on its own queue, after its own last read (G-17; CX-15 (2)); it adopts
  `ExporterImageSequence.swift`'s `ExportAudioNormalizing`, places sound by its stamps
  (`ExportAudioEnd.align`) and logs every stop (`Logger`, category `export.webm`) — the writer
  (`ExportWriter` REPLACED `AVAssetExportSession` so chapters, bitrate and
  size have one path) and the one-frame offline render (the generator, or
  `DeepStillFrame.read`'s reader for a frame showing a graphic, §11 PR-20,
  a shape with a gradient, §11 PR-21, a deep still, §11 PR-9, or a deep VP9 track, §11 PR-12, or re-read when the generator answers 8
  bits for a frame showing a deeper source, §11 PR-14). An export is TWO
  passes wherever the file holds sound: a measurement build of its own in
  32-bit float (its 10 ms steps kept by `StepLoudnessMeter`, AU-28), then
  the write from the same float decode, normalised or not, through
  `ExportAudioMaster` (spec §11 AU-27..AU-29): each buffer placed by its
  stamp, the gain, the master `AudioLimiterStage` at `peak_dbtp` (−1 dBTP by
  default, always on), its 158 frames compensated (the head dropped,
  `finish()`'s tail handed on before the padding), rounded once to 16 or 24
  bits, never dithered. Where the sound ends is `ExportAudioEnd`'s
  (spec §11 #337): exactly round(range × 48 000) frames, the crossing buffer
  cut, later buffers read and dropped, a short read padded with silence at
  the master's depth; the measurement feeds the same count. The alpha movie rows' frames (`prores_4444`,
  `hevc_alpha`) are straightened in the video pump before `retimed`:
  un-premultiplied, each transparent pixel within 4 px of a visible one
  filled with the nearest one's colour, and labelled `StraightAlpha`, with
  `hevc_alpha`'s encoder key straight too (`ExportStraightAlpha.swift`, spec
  §11 G-35): `prores_4444`'s in place in float, `hevc_alpha`'s rounded first
  into a pooled 32BGRA buffer (`ExportFrames`, `ExportStraightAlphaHalf.swift`,
  PR-3); the fill is one generic pass over `StraightAlphaLayout` (`BGRA8`,
  `RGBAHalf`), whose `allVisible` keeps the whole-row check vectorised.
  `h264`'s and `hevc`'s frames are rounded to 8 bits the same way and not
  straightened, and `hevc` is pinned to Main; `hevc_10bit` maps to `.hevc`
  too, is told apart by its codec name (`isMain10`), is pinned to Main 10
  and, like every other row, gets the frame as drawn.
  `ExportWriter` FILLS the frame when a fit would leave at most
  a pixel uncovered, or — the frame a canvas-SHAPED size less at most one
  pixel on each axis, `(bw + a)·ch == (bh + b)·cw` for some `a`, `b` in
  {0, 1}, at any scale — when a fill would overshoot by at most one
  (`shapeGap`: `gap <= limit`, in integers), and letterboxes past that, where
  an alpha-carrying movie row (`prores_4444`, `hevc_alpha`) is refused instead
  (padding inverts the alpha; a pure scale is fine); so no size of the
  canvas's own shape is refused for being odd, and a typed size of another
  shape is judged as the even frame it becomes; the frame is the size the
  CORE resolved, already even where the row needs it (spec §11 G-33), and
  `encodedSize` is only the floor under it; a missing encoder is
  `.presetUnavailable` and no file (`Exporter.encoderOutcome`, in
  `ExporterErrors.swift`, applied where `startWriting` hears the pipeline); `apng` FITS instead and must not
  grow the guard. GIF and APNG refuse past 600 frames rather than truncate.
  `renderFrame` is documented off-main. Audio export is NOT bit-deterministic
  within an 8 ms window at a duck ramp edge (AVFoundation's mix); a duck-free
  project decodes byte-identical. `ExportError` is `ExporterErrors.swift`'s.
  An export PINS the `GraphicSet` it was handed for its whole life, GATES it
  before the build (`ExporterGraphics.graphicsRefusal`: a graphic clip in
  the range, or in any nest reached from one, however deep, whose module did
  not compile or is missing, refuses before the destination is touched), and
  ABORTS on a recorded failure: `pollProgress` cancels and `finish` removes
  the file and answers `.graphicFailed`, whatever the pipeline said.
  `startWriting` starts the graphic prefetch (`startGraphicPrefetch`, G-26)
  after the pipeline is picked, and `releaseRecipeKey` (from `finish` and
  `deinit`) `stop`s it on the line before the `unpin`, then releases the
  export's ramp-audio wants — dispatched off the caller's thread from
  `deinit`, which can run inside `RampAudioRenders.wait`'s lock.
  `Exporter.graphicWarnings` (`ExporterGraphics.swift`'s
  `ExportGraphicWarning`, each (name, message) once with its first frame) is
  published in `finish` before the unpin and read by the progress sheet
  (count on the line, list in the tooltip), the queue (`Job.graphicWarnings`;
  the count right after "Exported “…”." since the row truncates its tail;
  `ExportQueueRowView.toolTip(for:)`) and `export`'s `graphic_warnings`
  (G-24 (c)). `ExporterGraphics.swift` also holds `graphicsDeep(_:)` (which
  export rows draw graphics deep, read from `ExportWriter.frameForm` and the
  bundled encoders' depth), `drawsGraphic(_:at:options:)` (PR-20: a PNG or
  HEIC frame that draws a graphic is read deep; `DeepVideoFrame.reads` asks
  it) and `drawsGradientShape(_:at:options:)` (PR-21: a PNG or HEIC frame that
  draws a gradient shape is read deep; `DeepVideoFrame.reads` asks it).
  **`ExportWriter.cancel()` and `Exporter.cancel()` only set flags**; the
  measurement's loop cancels its own reader, `ExportWriter` reads each output
  on a reader of its own and each pump cancels its own reader on its own queue
  after its own last read (spec §11 #378), and the writer is cancelled in
  `allInputsFinished`, after every pump has left its loop — cancelling a
  reader under a running `copyNextSampleBuffer` crashed the process. Never
  call `cancelReading` from another thread while a loop reads; a read that
  never returns for another reason is not woken (spec §11 G-17).
- `DeepStillFrame.swift` — whether a frame's recipe draws a still deeper than
  8 bits (`shows`), and `read`: a deep frame through export's reader
  (`AVAssetReaderVideoCompositionOutput` at `64RGBAHalf`), spec §11 PR-9,
  PR-12 and PR-20; its image is in `FrameWriter.frameSpace` (§11 PR-11).
  Since #685 `read` takes a start and a limit and runs on its own
  `com.kgalligan.framejob.frame-read` `Thread`, which owns its reader and
  alone cancels it (G-17); the caller waits each sample under an
  `NSCondition` and gets `FrameRead` (`.image`, `.noFrame`, `.timedOut`).
- `DeepVideoFrame.swift` — the one question `Exporter.renderFrameReported`
  asks after the build when its caller passes `keepsDepth` (`carriesDepth`:
  `render_frame` and Save Frame… as PNG or HEIC): `reads` is PR-20's graphic
  (`Exporter.drawsGraphic`), PR-21's gradient shape (`Exporter.drawsGradientShape`),
  PR-9's deep still or `shows`, a recipe `track` layer whose composition segment at the frame
  time reads a VP9 file whose `vpcC` bitDepth is above 8 (`isDeep`), spec §11
  PR-12. `showsDeepSource` is PR-14's wider test (`isDeepSource`: a VP9
  `vpcC`, an HEVC `hvcC` or ProRes), asked after the generator answers an
  8-bit image.
- `FrameSeek.swift` — an open-GOP file's leading pictures (spec §11 #685):
  `leadIn` (over `AVSampleCursor`, a sample leads when the first full sync
  found stepping back from it in decode order presents later than it does),
  `start` (the nearest earlier composition frame inside the segment that
  shows no leading picture, in media time), `readLimit` (120 s without a
  sample) and the dev default `-RCDevFrameReadFault <s>`.
- `FrameWriter.swift` — a `CGImage` and a format in, a URL out, no panel:
  Save Frame and `render_frame` both call `writeFrame`, so their PNGs are
  byte-identical by construction; `writeFrame` labels a rendered frame BT.709
  (`frameSpace`, §11 PR-11; `labelled` does the same for an APNG's frames;
  an HLG project's frame is `hlgSpace`, BT.2100 HLG, and JPEG is refused for
  it, HD-13), `pickable` relabels an HLG frame so a pick reads its raw
  values, and `write` is for snapshots, sheets and tiles. PNG keeps a NIL properties
  dictionary (anything added changes the file); JPEG flattens onto BLACK at
  0.9; HEIC is `UTType.heic`, never `public.heif`.
- `FrameBlock.swift` — `render_frame`'s image block (spec §11 PR-22): the file's bytes for an
  8-bit PNG and a JPEG, an 8-bit PNG copy of a 16-bit PNG and of any HEIC (the labelled frame
  drawn at its size in its own colour space, PNG with no properties) unless
  `full_depth_image`, and the sentence a copy adds; at the file's size, never scaled or capped,
  on its bytes or its sides (spec §11 PR-25, which took PR-23's scale out); `mimeType` of a
  file's bytes. Pure: no AppKit, no file read; `AgentServer+Render.swift` hands it the frame and
  the file's bytes.

**Captions.** A caption is an ordinary text clip, which is what makes burn-in
free.
- `CaptionLayout.swift` · `CaptionCues.swift` — placement ONLY (snap, abut, drop sub-frame
  cues, a new front-most track), shared by every producer, and
  `CaptionCues` in its own file (a pure move, road map creator-jobs
  VR4a's toll) — the FIVE cue rules (≤ 2 lines, ≤ 42
  characters, ≤ 6 s, a frame between cues, and never two speakers in
  one cue), used only by a producer that must INVENT line breaks. An
  SRT brings its own. `Word.speaker` defaults to nil, so every caller
  that knows nothing about speakers is byte-identical to what it was.
  `place` takes a `CaptionStyle` and the run's `CaptionLooks` (`looks:`,
  `.none` by default, handed to `pagePatch`; spec §11 W-15): `.subtitles` is the
  Caption-preset
  path through `TextPreset.size(on:)` and `position(on:)` (VR-41), byte for byte
  for a cue with no speaker (a speaker's cue adds its
  palette `color`, spec §11 R6-22), and `Plan.overTwoLines` counts its cues over
  two lines on a canvas taller than wide, with a report line; a word style writes
  `CaptionStyle.pagePatch` per page — the pager's own props at the page's size (a shrunk one or the
  style's), its wrap `width`, and the cue's `words` in CLIP time — at the
  style's `y`. `replacing` removes caption tracks WITH
  their clips as the plan's FIRST ops (a removal mints no id, so the
  new track is still `next_id`), and `replaceableTracks` is the one
  test of which qualify: named "Captions"/"Captions N", AT LEAST ONE
  clip, only text clips, each overlapping a job's `span` — an empty caption
  track is never replaced. `isCaptionTrackName` is the one caption-track
  name test.
- `CaptionRetime.swift` — the re-time a speed or ramp edit appends (spec
  §11 SR-27): the gate (`mayRetime`); captions wholly inside an edited clip
  with sound (`speaks`) on unlocked caption tracks; placement through the
  old and new `SourceMap` (never a rate); cut-back and removal; the op
  order (delete, one-frame stubs, moves earlier-ascending then
  later-descending, trims, `set_text`); and the trial read-back (`holds`)
  that drops a plan the core would not take. Newly revealed source is left
  uncaptioned.
- `CaptionStyle.swift` — road map 8 §5h's five word styles and
  Subtitles as one enum: the PostScript face, `case`, size (of
  min(W, H)), `y` (of H), outline, `word_style`, `maxWords`, `maxLines`,
  `textProps`, the ONE construction the pager
  measures and the sheet previews, and `pagePatch`, the patch `place` writes,
  built from it (both take `looks:`, a `CaptionLooks`, `.none` by default: the
  pager asks with none, the sheet's preview and `place` pass the run's, and they
  change `word_style` alone, never the measurement, W-14), and `speakerPalette` / `speakerColors`, R6-22's four colours
  by first appearance — so a committed page is the measured one and a shrunk
  page's outline is em × its own size. A GENERATION choice, not an inspector preset;
  `defaultsKey` is the sheet's remembered style, read when the Style popup
  is built and written by `styleChanged`; the tool never reads it (R6-2
  read across).
- `CaptionLooks.swift` — the three LOOKS a run may add to a word style's
  pages (spec §11 W-15): `CaptionLooks` (`slide`, `fill`, `dim`; `.none`;
  `dimDepth` 0.5, the `pause_dim` a ticked Dim writes; the three remembered
  keys `FrameJobCaptionSlide` / `Fill` / `Dim`, read and written by the
  sheet alone), `Look` (the tool's argument names; `title`, `defaultsKey`,
  and `isLive(for:)` DERIVED from the style's own `wordStyle` — a slide
  needs a pill, a fill `build` or an upcoming colour that is not the active
  one, a dim a word style — with `styles` and `styleList`, the one list
  `transcribe`'s descriptions and refusals print), `live(for:)`, `names`,
  and `CaptionStyle.wordStyle(_:)`, the preset with the live looks turned
  on and EVERY other field carried by name (`word_captions_chrome.py`'s
  `rebuild-drops-preset` removes one). The no-argument `wordStyle` is the
  presets and is not edited by a look.
- `FillerWords.swift` — THE filler vocabulary (spec §11 TR-8): the set,
  `normalized` (lowercased, punctuation and whitespace trimmed both ends),
  `isFiller`, and `MediaTranscript.captionWords(for:in:)`, `words(for:in:)`
  with the fillers removed — every caption producer reads it, so a
  disfluent transcript captions as before.
- `TranscriptReader.swift` · `AgentServer+Transcript.swift` — `get_transcript`
  (spec §11 TR-5, TR-11): a clip's words in TIMELINE times, each marked
  `filler`, for the assistant's false starts. The cache door reads the cloud
  transcript when its marker serves `.captions` (`cloudWords`); otherwise the
  on-device engine runs over the clip's window off the main thread
  (`deviceWords`, `recognize`), never downloading a model; never the
  network. The handler's first line reads
  `AgentLane.shared.callCancel` and the on-device token is linked to it, so
  the assistant's Stop ends the run (amends AI-16). An optional `from`/`to`
  window (TR-13) answers only the words that overlap it (`window`,
  `overlapping`, both engines alike), and the on-device run hears only the
  window plus `recognitionPadSeconds` each side (`recognitionJob`).
- `DeviceTranscriptCache.swift` — the cache of what the on-device
  recogniser heard, read by `get_transcript` and by the timeline
  transcript's whole-file fill (spec §11 TR-14, amended by TX-12): one file per media and
  language in the package's `cache/device-transcripts/`, keyed by the
  file's source stamp, the language, the OS version and `version`, each run
  a heard source span and its words in source ticks. `heard(...)` answers
  from a stored run that contains the call's span, else recognises and
  stores (dropping runs the new one contains), never after a cancel or a
  file change during the run; written through `CacheLedger`. Captions,
  the filler tools and the cloud readers never read it.
- `CaptionPages.swift` — word-caption PAGES (spec §11 W-7), pure and
  synchronous so it runs on whichever engine thread calls it:
  `normalize` (trim, split, sort, the per-engine `lead` — its ONE home —
  and the clamp into the job's `span`, a word pushed off the end on the
  clip's last frame), the pager (speaker, 0.25 s gap, sentence mark,
  3 s, `maxWords`, and the MEASURED width through
  `LayerRenderers.measuredSize`), the balance step once per width
  break, the clause preference, shrink-then-wrap for a lone word, and
  page timing that abuts under `breakGap` and never passes the span.
  `build` runs the pager with the engine's lead and `repage` with lead 0
  over a placed clip's own words (spec §11 VR-40 (d)).
  `cues(...)` is what both engines call: `.subtitles` goes to
  `CaptionCues.build`, untouched. `samplePage` is `cues(...)`'s first page
  over a span past the words' hold — the sheet's preview page, a real one,
  balance step included. Pauses are word gaps and punctuation;
  `SilenceDetector`/`MediaSpeech` are not consulted.
- `CaptionRelayout.swift` · `EditorViewController+RelayCaptions.swift` — word
  caption pages re-paged from their own words on the current canvas (road map
  creator-jobs VR4a, spec §11 VR-40, VR-45). `CaptionRelayout` (names no
  `rc_*`): `survey` (caption-named tracks of text clips; kept for a matte, no
  word timings, no word starting inside, a style Frame Job does not make, more
  than one style, in that order), `recognise` (font and `word_style` over each
  word style's live looks), `words(of:)` (timeline ticks, only words starting
  inside the clip), `relay` (per clip `repage`, `place` with `replacing` tried op
  by op on a scratch `SwitchAngle.Trial`, a `LayoutError` or refusal keeping the
  track, then `move_track` to the old index and the old hidden and locked),
  `plan`, `answerFields`, `keptLine`, `noticeText`. The extension is File ▸
  Re-lay Captions for This Canvas (`plan(document.editedProject)`, one undo step
  "Re-lay Captions" through `performGroupedEdit`, then an informational sheet
  naming kept tracks) and `validateRelayCaptionsAction`, one line in the frozen
  file after `validateFollowSubjectAction` (a recognised track in
  `editedProject`, no sheet, no recording; allowed inside a nest). Its tool
  `relay_captions` is in `AgentServer+VerticalVersion.swift`, on main, with no
  `scope` key; its row in `AgentCatalog+Framing.swift` after
  `make_vertical_version`'s.
- `CaptionImporter.swift` (SubRip grammar, and WebVTT's header, blocks and time
  tags) · `CaptionExporter.swift` (`.srt` / `.vtt` from one all-text track,
  never guessed; a popup built from `NSMenuItem`s carrying `representedObject`,
  because `addItem(withTitle:)` REMOVES a same-titled row).
- `CloudTranscriber.swift` (+`Report`, +`Media`) — `TranscriptionEngine` (`apple` |
  `assemblyai`, persisted under `FrameJobCaptionEngine`) and the cloud engine
  over the SAME `Transcriber.Job` / `Outcome` / `CancelToken`. `run` is its
  serial queue and the main-thread completion; `transcribe` is the
  synchronous body — the janitor FIRST, the jobs grouped by MEDIA, each
  media classified cached / HELD / to upload, then each job's words cut out
  of its media's one transcript, through `captionWords` (fillers out,
  TR-1); the keyless admission asks `serves(.captions)`. `+Report` holds what the `Outcome` has no
  room for (`uploaded` with the transcript-write and marker-write results,
  `transcriptWritten` and `stampWritten`, `cached`,
  `janitorDeleted`, `janitorFailed`, `janitorDeferred`, `held`, and
  `refusedUndeleted` — a transcript refused after it was made whose DELETE
  failed, owed to the dashboard with no retry, R6-20) and owns the
  shared cleanup warning wording for the sheet and MCP result or failure.
  `billedSeconds` is the ONE sum of `audioSeconds` — each term floored at 0,
  saturating at `Int.max` — that the bill sentence and `audio_seconds` read;
  `cacheWarnings` is one sentence per uploaded media whose marker did not
  land, and promises nothing about the next run.
  A nil client admits only a nonempty, entirely
  current batch and skips janitor/network, retaining pending IDs as deferred.
  One media's failure is one media's problem (the catch first records a
  `Refusal` whose DELETE `failed` in `refusedUndeleted`, then reads its
  `ClientError`) and the run carries on, with exactly two exceptions: a CANCEL
  and a REFUSED KEY. `+Media` holds `retryDeletes` and `fetch` — the ten-hour
  refusal BEFORE the extract, the `defer` that removes the temporary audio on
  every exit, the server's model and language filtered through
  `withoutCredential` and then bounded at 64 Unicode scalars (`bounded`,
  `serverStringLimit`, #200), `audio_duration` floored at 0, words any of
  whose served strings — every key and value at any depth, scanned from the
  bytes (`TranscriptWord.servedStrings`, R6-23) — repeat the key refused
  (the transcript deleted) before any write, the cache file
  written before its marker, and the DELETE last with its answer recorded —
  its `remote_deleted` rewrite only over a first write that landed (#187).
  Spec §11's R6-11: a media in this run's
  `janitorFailed` is never fetched, since its cache file is the one record of
  the id still owed a delete.
- `CloudEstimate.swift` — what a cloud run would COST and why, PURE: a
  `Fate` per media (`upload(Reason)` / `cached` / `awaitingDelete(Reason)` /
  `unreadable`), `describe` (the sheet's summary line), `reasons` (one line
  per file that is not already transcribed, plus the DATED rate) and
  `money`, over `AssemblyAIRates`' two dated constants. Spec §11's R6-13: a
  media R6-11 will hold is its OWN clause and its line carries what it would
  cost if the delete clears. `facts(jobs:media:cacheDirectory:)` is the ONE
  member that opens a file, so a sheet can recompute the readout per
  keystroke. `canReuseWithoutCredential` is true only for nonempty all-cached
  rows and gates the keyless sheet. Its classification is deliberately NOT shared with
  `CloudTranscriber`'s — one says what a run WOULD do, the other what it DID
  — and a probe row compares them.
- `CloudProgress.swift` — the cloud run's one number and the words beside it,
  PURE: a share per media TO UPLOAD (cached and held media have none), the
  four phases at 0.25 / 0.65 / 0.95, the submit holding at the upload's end
  (0.65) with a line of its own, the wait advancing on the clock against q8's
  147× and holding, and the five detail lines, a count under a megabyte spelt
  `<1`. The run publishes
  `max(previous, computed)`.
- `AssemblyAITranscript.swift` — the wire VALUES, and
  `TranscriptOptions.keyterms`, the ONE spelling of the vocabulary's
  trim/de-duplicate/cap that the sheet's field and the tool's argument share:
  `TranscriptOptions`,
  `TranscriptRequest` (whose `encode` is the whole wire body — `language_code`
  absent for auto, `keyterms_prompt` absent when empty), `TranscriptWord`
  (with `servedStrings`, every string literal of a served `words` array
  decoded by a lexical scan, which `fetch` reads for the key),
  `TranscriptResponse` and `JSONValueRange`. `TranscriptStamp.swift` owns the
  cache marker: `TranscriptSourceStamp` projects `CacheStamp` to size,
  modification second, duration and audio presence, then pairs those with
  the provider and REQUEST (R6-15); old wide markers decode by projection.
  The request carries `disfluencies` (TR-2, always `true` on a new request;
  a marker or `requested` block without the key decodes it as false), and
  `serves(_:for:)` with `TranscriptUse` (`.captions`, `.fillers`) is the ONE
  currency comparison: every field but `disfluencies` must match, and
  `.fillers` also needs the marker's own `disfluencies` true.
  Nothing here speaks HTTP or touches disk. **Three encoders write every key
  with nil as `null`** through
  `encodeOrNull`, because `encodeIfPresent` would drop a key a cache file and
  its marker have to carry; `TranscriptResponse` reads `words` through a
  `try?` so the CLIENT's rule about a missing words array is the sentence a
  caller gets.
- `AssemblyAIClient.swift` (+`Session`, +`Submission`) — AssemblyAI's REST API as five
  SYNCHRONOUS calls over one `.ephemeral` `URLSession` with its own one-wide
  delegate queue (R6-7: no `async`). `willPerformHTTPRedirection` always
  answers nil, so a 3xx is `.redirected` and the credential reaches no other
  host; an upload retries once on a 5xx or a transport error and never on a
  4xx or after a cancel; `poll` sleeps in ≤ 0.1 s slices that read the token
  and EVERY throwing exit deletes the transcript first — `refusing`
  (`+Session`) answers a `Refusal` carrying that DELETE's answer
  (`deleted`/`failed`/`notSent`), which `CloudTranscriber.transcribe` unwraps
  before reading its `ClientError` (R6-20). A `completed` body
  whose `words` is absent, null or not an array is `.malformed`, never an
  empty transcript; `[]` is zero words. A `completed` body whose `id` is not
  the polled id is `.malformed` too (`requireEchoedID` in `+Session`, #71), so
  the id `fetch` stores and deletes is always the submitted one. `note` writes
  straight to fd 1 through `FileHandle.standardOutput`, never `print`, so a
  file-redirected log is complete (#116). `request` and `send` stay in the
  first file, with `withoutCredential(_:)` beside them: those three are the
  members that touch `credential`, and that helper keeps the three sentences
  the client RELAYS verbatim — a 402's, a 4xx's and a transcript's `error` —
  from carrying a key a server echoed back; `relayed` (`+Session`) then cuts
  each to 300 Unicode scalars (R6-23). `isSendableIdentifier`
  (`+Session`: `isPlainIdentifier` AND not `carriesCredential`) is the ONE id
  gate — `poll`, `delete`, a submit reply and a recovery-list row — so an id
  that carries the key is never sent or accepted. `delete` answers THREE
  states (`deleted`, `failed`, `notSent`): an id that is not sendable is never
  put on the wire. `delete(id:cancel:)` reads the run's token as a STOP and
  never attaches it: a DELETE is cut `deleteAfterStop` (2 s) of wall clock
  after the later of the Stop and its own start and answers `failed`, owed
  like any other (R6-19); `send`'s `stop`/`grace` and `+Session`'s
  `waitForReply` are that bound. `+Session` also holds `ClientError`'s two
  readings, `isRetriable` and `shortName`, moved out at the cap. `+Submission`
  owns the single paid submit and R6-14's
  bounded recovery: three newest-page looks for an exact uploaded URL, with
  no retry of the POST or requests by any unrelated id.
- `AssemblyAIConfiguration.swift` · `AssemblyAILanguages.swift` ·
  `SecretStore.swift` — WHERE the client speaks and WHAT it says it is.
  `AssemblyAIConfiguration` is the ONE reader of `-RCAssemblyAIEndpoint` and
  `-RCSecretFolder`, both out of the ARGUMENT domain only (its `argument` is
  the one argument-domain reader, which `AssistantConfiguration` and
  `DevAssistantLaunch` reuse), and the ONE line
  in the feature that names `AppSupport.directory` (spec §11's R6-9: with an
  endpoint set and no secret folder, `store()` answers an EMPTY `MemoryStore`
  so a proof never opens the person's key). `FileStore` has a `name`:
  `assemblyai-key` by default, `anthropic-key` for the assistant's key
  (AI-8, AI-13, whose `RC_ASSISTANT_BASE_URL` plays R6-9's endpoint). Non-`https` is accepted only for
  `127.0.0.1`, `localhost` and `::1`. `FileStore` creates its file with
  `O_CREAT|O_EXCL` at `0600` under a temporary name and `rename(2)`s it, in a
  directory `AppSupport.ensureDirectory` makes, `0700` at each level it makes
  — never `chmod`ed after; `MemoryStore` is
  the probe's. The language table is a DATED static list, not an authority:
  a code AssemblyAI refuses comes back as AssemblyAI's own sentence.
- `ModelKeys.swift` — the key gate (road map creator-jobs CJ1, spec §11
  CJ-10…CJ-13): `ModelKey` (`anthropic`, `assemblyAI`, their sentences'
  sections, the title suffix and the catalog clause), the keyed table
  `ModelKeys.keyed`, `present` (no memo; the sheets pass their injected store
  and environment), `sentence`, `refusal`, `require`, `mark` of a control or
  a menu item (`enabled` always the caller's whole rule), and the one-time
  relay that resets the main menu's satisfied marks and re-posts either key's
  notification as `ModelKeys.didChangeNotification`, the one a keyed surface
  observes. `FillerSheetController.swift`'s `FillerTranscriptPresence` is the
  filler menu item's memo.
- `MediaTranscript.swift` — `cache/transcripts/<id>.json` and its
  `.complete.json` sidecar (`MediaImporter.transcriptsKind` is the post kind,
  and lives beside the other three in `MediaCacheFiles.swift`). The provider's
  `words` are stored VERBATIM as BYTES: `File.encoded()` splices `wordsJSON`
  in after a `.sortedKeys` header, `init(data:)` cuts it back out with
  `JSONValueRange`, and neither ever re-serialises — a `0.98` does not
  survive that. Both `File` inits throw on a `words` that is not an array, so
  `read` answers nil and `isCurrent` false rather than caching zero words;
  `isCurrent` asks `serves(_:for: .captions)`.
  THE MAPPING is here: a word is a clip's when `in ≤ start × 600 <
  in + duration × speed`, landing at `start + (m − in) / speed`, clamped
  through `Transcriber.placed` (R6-10). That `× 600` goes through
  `sourceTicks(milliseconds:)`, the one integer multiply on the caption
  path, clamped in `Int` to ±`Ticks.max / 600` first and deliberately NOT to
  `maxSourceTicks` (R6-10's extension). A RAMPED clip's job carries
  `Transcriber.Job.ramp` and lands a word at `clip.start + S⁻¹(m)` through
  its `SourceMap`, its window `[in, in + S(D))` (SR-20 (d)); the
  three-argument `Transcriber.jobs(for:in:urls:)` stays for the instruments
  and refuses a ramped clip.
  `undeleted(in:)` is the janitor's.
- `SpeechEngine.swift` — the on-device engine (`SpeechAnalyzer`,
  `SpeechTranscriber`, `AssetInventory`) and the ONE file under
  `app/Sources` that imports Speech or says `async` for it (spec §11 W-8).
  Every entry point is synchronous or a main-queue completion: `transcribe`
  refuses main by precondition and blocks its caller on a semaphore a
  `Task.detached` analysis signals, waited for in 0.1 s slices so a cancel
  answers at once, bounded at max(120, 4× the audio); the asks
  (`supportedLocales`, `installedLocales`, `isInstalled`) answer `[]` or nil
  past `askBound` (10 s); `download` is the Download row's alone and no tool
  calls it. **Never `Task {}` here** — a main-thread caller's actor would be
  inherited and the semaphore would deadlock. `Handle` is what
  `CancelToken` holds for a running analysis. Two host facts it is built on
  (road map 8 §10.6): `status(forModules:)` is `.installed` only for a
  RESERVED locale, so `isInstalled` reserves, reads and releases what it
  reserved; and `release(reservedLocale:)` matches the framework's own
  spelling (`fr_FR`, not `fr-FR`), so a release walks `reservedLocales` by
  BCP-47 tag. Every path that constructs a transcriber releases on every
  exit (a cap of 5). Reserve → status → release and every release run one
  at a time, in arrival order, through the `Gate` actor; `releaseNow` is the
  in-gate form, and an analysis or a download SIGNALS its caller before it
  queues its release, so a stalled gate cannot hold a finished run hostage.
- `Transcriber.swift` (+`Languages`, +`Extract`, +`Jobs`) ·
  `TranscribeSheetController.swift` (+`Cloud`: the AssemblyAI half — the
  Language popup's second population, `RunRequest` (the ONE function from
  the card's controls to what a run would receive), the estimate's readout,
  §5e's two hint texts, the notes and `beginCloud`; +`Commit`: the run's one
  exit, `cloudReportLines` and the menu command with its validator arm;
  +`Landing`: the card reading the project again until Generate, and a run held
  against the timeline it lands on, clip by clip, a cut clip read again with no
  client, spec §11 #832;
  +`Download`: the Download row; +`Style`: the Style popup, the preview and
  the Replace checkbox with its list — `style`, `replaceExisting` and
  `pagesRequest` COMPUTED off those controls; +`Looks`: the three look
  checkboxes and the on-device note, spec §11 W-15 — `looks` is each box
  ENABLED and on, `lookChanged` the card's third `defaults.set`, written by
  a click and never by Generate, `refreshLooksRow()` greys a box that is not
  live and leaves its tick) — on-device recognition through
  `SpeechEngine` (spec §11 W-8: no grant, no ceiling, nothing `async` here)
  over each clip's source window EXTRACTED to a temporary mono 16 kHz WAV,
  on `Transcriber`'s serial `work` queue with the one completion posted to
  main. "Has sound" is `enabled.audio`, not the media's track. One job's
  failure is reported under `problems` and the run carries on. `transcribe`
  asks `SpeechEngine.isInstalled` for the ONE chosen locale first — nil (a
  slow ask) is `.unavailable`, false is `.notInstalled`, never the other way
  round. `+Languages` ASKS both lists of the engine and tags every row in
  BCP-47 (`identifier(.bcp47)`, `en-US`, never `en_US` — a raw compare
  never matches); `languages()` is the installed rows, `supportedLanguages()`
  every row marked `installed` from the installed SET (no transcriber per
  locale: a reservation cap of 5), `forgetLanguages()` drops both caches,
  and `defaultLanguage(in:)` prefers an installed row at each step. The
  tool's refusal ORDER is the caller's own mistakes first (the style, `replace` and a `slide` / `fill` / `dim` that would show
  nothing, then scope, `engine`, cloud-only arguments, the tag's spelling), then the installed model, then
  the run; the tool NEVER downloads — a person does, from the sheet. `Job`
  carries `media` for the cloud engine, which uploads a MEDIA once;
  `CancelToken` holds a `SpeechEngine.Handle` and a `URLSessionTask`, under
  one lock and cancelled outside it. Both engines hand each job's words to `CaptionPages.cues` with the
  job's `span` and their own `TranscriptionEngine`; `Job.span`
  (`+Jobs`) is the one spelling of a job's timeline span. The sheet's `style` is read off the Style popup's item and
  `replaceExisting` is true only while the checkbox is ENABLED and on —
  enabled only for a word style over tracks `replaceableTracks` names, the
  tool's two rules — and `finish` passes both, and `looks`, to `place`, so the sheet
  commits what `transcribe {style, replace, slide, fill, dim}` commits. The preview is
  `CaptionPages.samplePage` of the first job's cached transcript (up to
  twelve words) else "This is how it looks", laid out by the style's
  `textProps` and drawn by `LayerRenderers.textBitmap`: two stacked frames
  for a word style (`previewReveals`: the first word active, then the
  second, a ticked fill half done in both and a ticked pill at
  `previewGlide` in the second; the dim is not previewed), one for
  Subtitles, over `DS.captionPreviewPlate`. `sampleWordsCache` stores the
  ANSWER per clip, a miss included, and the drawn preview is cached under
  `PreviewKey` (style, first job's clip, canvas, and the PREVIEWED looks —
  `dim` always false there) in `previewKey`, so a Vocabulary keystroke or a
  click on Dim reads and draws nothing. `refresh()`'s `defer` runs
  `refreshStyleRow()` — whose first statement is `refreshLooksRow()`, since
  the key reads `looks` — then `refreshDownloadRow()`. `+Jobs` is no longer a pure move: it
  owns `maxSourceTicks` (1e15) and `placed(offset:in:)`, the ONE door both
  caption mappings convert through, because spec §11's R6-10 says a
  hand-written `speed` the ops cannot write reaches the app and every
  `Double → Ticks` there has to clamp IN `Double` first — the offset at one
  end, the source length and `Job.sourceIn` at the other. `+Extract` is no
  longer only the on-device extractor: `extractAudio(url:name:range:to:)` is
  the general form, `wholeAsset` is what a cloud run asks for,
  `writeFLAC(fromWAV:to:)` is the 16 kHz mono 16-bit FLAC through
  `AVAudioFile` (NEVER `AVAssetWriter`, which has no FLAC file type on macOS
  26 and refuses as an uncatchable Objective-C exception), and
  `extractUpload` is the pair with the WAV as the fallback when the FLAC
  write refuses. **The sheet's three readouts — `refresh`, `noteText` and
  `startClicked` — dispatch on `engine` as their FIRST statement**, and
  under `.assemblyai` none of them reads `language` or `languages`: a Mac
  with no on-device model can still transcribe in the cloud. The Language
  popup lists every SUPPORTED locale, a missing model titled "— not
  installed", and Generate is live only for an installed one. **The
  Download row** (grid row 1; `cloudRows` is `[3, 4, 5]`; Style, the looks,
  the preview and Replace are rows 7, 8, 9 and 10) shows for an
  uninstalled apple language or while a download runs; `downloading` names
  the running download's locale, and while it is set BOTH popups are
  locked — applied in `refreshDownloadRow()`, AFTER `populateLanguages()`
  sets the popup's own `isEnabled`, never inside it — and the label names
  that locale whatever the popup shows. `downloadFinished` captures the
  identifier before `populateLanguages()` reselects the default and selects
  it again after; a cancel is not reported. Closing the sheet mid-download
  lets the download run on (a decision). `init` takes `store`, `defaults`,
  `environment` and `languages` so a probe can build every one of those
  states.
- `SilenceDetector.swift` (+`Walls`, +`Vocabulary`) · `SilenceSheetController.swift` ·
  `SileroVAD.swift` · `MediaSpeech.swift` · `MediaPeaks.swift` — Remove
  Silences and `detect_silence`. The detector has a `Mode`, `voice` (default)
  or `level`, and is PURE and synchronous over `Input.read`'s snapshot so the
  sheet re-detects per control change. Per step, in this ORDER: the gain
  FLOOR — the plan's ENVELOPE alone against the threshold, which is what makes
  a muted, soloed-away, faded or ducked clip quiet in EITHER mode before the
  model is asked, and is not `peak × envelope`, the level test after it — then
  a voice whose source window holds no voice falls back to
  level (its clip named: `Outcome.answers` is one `VoiceAnswer` per scoped
  voice — clip, media, span, judged by level, waiting on a cache, proposed —
  from which the sheet and `detect_silence` name the clip, #107), then a media
  whose speech cache has not landed is
  never quiet. A silenced clip is dropped from either scope rather than
  counted; a NEST is a wall. `SileroVAD` is the streaming Core ML wrapper over
  the vendored compiled model, NOT `async`, with one process-wide
  `NSLock`-guarded unavailability reason that never retries until relaunch.
  `MediaPeaks` is the one spelling of the project → source window arithmetic;
  `MediaCacheLoader` (in `MediaPeaks.swift`) is the one per-media cache memo,
  and `MediaPeaks.loader` and `MediaSpeech.loader` are the two it is built as;
  a ramped clip's one ×1 audio segment is read through its `ramp.source`
  map in `sourceTick` (SR-20 (d)), not the segment's linear rate;
  the reversed MIRROR it applies is `ReverseMirror`'s. `+Walls` also holds
  `nestExtents(in:)`, the nest-clip list both detectors read. Both cut sheets
  read their input again on every `.projectDocumentDidChange`, since an
  agent's edit is not held by a sheet, and nothing once they have gone
  (`finished`, `tornDown`), a field's last end of editing included (spec §11
  #748). Each keeps the clips it opened with (`opened`, `chosen`): an edit
  that takes those leaves no cuts, never the whole timeline's. A hide and a
  minimize send `viewDidDisappear` too, so both measure again in
  `viewDidAppear`, and only a sheet off its window a turn later stops a paid
  run.
- `FillerDetector.swift` · `AgentServer+Fillers.swift` — `detect_fillers`, the
  read half of Remove Filler Words (spec §11 TR-4, TR-7, TR-9). `read` is the
  one seam over a document (snapshot, selection, media URLs, the transcript
  cache, read once): the scope's words come only through `fillersFile`, whose
  marker must serve `.fillers`; the NEIGHBOURS' words (any other top-level
  clip on an unlocked track whose transcript serves `.captions`) protect a span.
  Then pure arithmetic: `runs` of consecutive fillers, `gridded` outward to
  the 32 ms grid but never past the words beside them, `placed` through
  `MediaTranscript.project` (internal for this) and snapped inward to frames;
  a candidate is dropped whole — never trimmed — when too short, over a
  neighbour's word, or across a nest or a transition, and a clip on a locked
  track gives none (`onUnlockedTracks`, which reports only one that
  `Transcriber.playsSpeech`, §11 #790). The cut is the caller's
  `ripple_delete_ranges`. `AgentServer+Fillers.swift` also holds
  `transcribe_for_fillers` (TR-10, AI-7 as amended: off the main thread and
  withheld from the assistant on every call).
- `FillerSheetController.swift` (+`Transcribe`) · `FillerTranscription.swift` —
  Clip ▸ Remove Filler Words… (spec §11 TR-4, TR-7, TR-10), shaped like Remove
  Silences with no tuning controls and no scope menu (`detect_fillers`' own
  opening rule): the candidate wash, Remove as ONE `ripple_delete_ranges` step
  named "Remove Filler Words", `removeFillerWordsCommand` and
  `validateFillerAction` at its foot. Its constructor takes the timeline, the
  cache folder, the key store, the defaults and the environment, so a probe
  drives it without the app. `+Transcribe` is the rows for media with no
  filler-aware transcript — the cloud-only note, R6-2's upload hint
  (`uploadHint`: where the audio goes, its region, deleted once read back), the
  estimate line and a Transcribe button per media; while a run is going Remove
  is off (`runningMedia`), the running row reads Stop, and a run that ends
  after the sheet is gone (`tornDown`) never puts the wash back. `runEnded`
  puts the run's report in the note, in Generate Captions' lines (§11 #788).
  `FillerTranscription` is the ONE request a press sends (the media's earlier
  language, speakers and vocabulary from its marker, the shipped models,
  `disfluencies` and `refresh` true), its jobs and its `CloudEstimate` line,
  and what the run's end means (`failure`, `unread`, §11 #788, #789),
  shared by the sheet and `transcribe_for_fillers`.
- `AudioNormalize.swift` (+`Loudness`) · `ClipLoudness.swift` ·
  `StepLoudness.swift` · `AudioLimiterModel.swift` · `NormalizeChoice.swift`
  — `StepLoudness` is BS.1770's gating over 10 ms steps (`integrated`,
  `loudness`, moved out of `ClipLoudness`), read by `ClipLoudness`,
  `AudioLimiterModel` and the export, and `StepLoudnessMeter` the export's
  pass-1 steps and step peaks (spec §11 AU-28). Normalize Clip as a
  value type: peaks (Peak mode) or the loudness cache (Loudness mode, spec §11
  AU-24: −16 LUFS by default; a clip whose true peak fits −1 dBTP gets its
  volume alone, any other gets `{volume, limiter}` with the volume solved
  through `AudioLimiterModel`, the clip limiter at block rate over
  `ClipLoudness.Reading.steps` and `stepPeaks`; ×32 the one cap,
  `limited_by: max_gain`; after a run `verifiedLimit` adds `verify_renders`,
  AU-167, and `limitNote` is the three tools' note, which names a limiter an
  action's end turns on as the likely reason for a ×32 stop through
  `actionLimiterHeld` and `endLimiterClips`, AU-168) in, ops out, measured
  PRE-FADER from the plan segment, REPLACING `volume` so a second press is a no-op,
  always to BASE props; `audioSegments(in:)` and `admit(_:in:segments:)` are
  both modes' admission. `ClipLoudness` is a clip's reading over the window
  that plays (the export's dual mono; the clip's own channel pick, mono fold
  and pan on stereo, pan · fold · pick, AU-35, the EQ and hum not counted;
  played-order 10 ms steps through `MediaPeaks.sourceTick` and
  `ReverseMirror`, the gates once, AU-11, AU-12) and the Volume section's
  `Memo` (per handle, per media file, and the held answer through a live
  edit, AU-15). `NormalizeChoice` is the mode and target in UserDefaults
  (Loudness and −16 by default, AU-25; `FrameJobNormalizeMode`,
  `FrameJobNormalizeTargetLUFS`), which the button and Clip ▸ Normalize
  follow, through `AudioMeasureDoor`; `normalize_clip` names its own mode and
  never reads it.
- `ProcessedLoudness.swift` — a clip measured through its own chain (spec §11
  AU-64): `needsRender` (the base audio, or a stage an action's end switches
  on, AU-159, or a limiter an action's end sets or keys off, `endSetsLimiter`,
  AU-165; `endLimiterOn`, a limiter an action's end turns on, not a null, which
  the tools' note and Enhance's reason name at a ×32 stop, AU-168), the
  measurement plan (the clip's segments, pre-fader
  but for one constant ramp at the trial's base volume), the render under a
  fresh key through `Exporter.withOfflineAudio`, the build and one float mix
  read into a `StepLoudnessMeter`, and At volume's `Memo` (R0, and beside it
  on a clip with an action-end limiter the verify render that answered a
  press, `Verified`, AU-165).
- `LoudnessMeasureRun.swift` — one press's renders, clip by clip: R0, the
  solve through Loudness Normalize's plan, the verify renders under a limiter
  or an action-end limiter (±0.1 LU, at most three; `verifiesByRender`, and
  `limiterGoesOn`, which starts the loop again under AU-24's limiter, AU-165);
  cancel; `finish`, which releases the render wants.
  It also holds `AudioMeasureRunning`, the protocol the Measuring Sound sheet,
  `AudioMeasureDoor.measure` and `AgentServer.awaitMeasurement` take (this
  run and `AudioMatchRun`), and `AudioMeasureOutcomeBox`; `static trial`
  makes Match Audio's target trials too.
- `AudioMeasureDoor.swift` — the one body the Volume section's Normalize and
  Enhance Voice buttons and the Clip menu share: Peak at once, a run at once
  when nothing renders, else the Measuring Sound sheet; the stale test; the
  commit. And `pressMatch`, Clip ▸ Match Audio…'s press from its sheet's
  hand-back (spec §11 AU-128), and `enhanceLanded`, a landing's follow (spec
  §11 AU-68), through the same `measure` with refusals in place of beeps.
  `land`, the one landing of a measured answer (a refusal said once, #410),
  and `enhanceSetup`, Enhance Voice's read, choices, run builder and plan,
  which `enhance_voice` shares (#412). `Answer.ops` carries the plan's
  `AudioMeasureNotice.Facts`, and `land` posts the notice
  (`projectDocumentDidNote`, spec §11 AU-169) after the commit: applied when
  the project is another handle, "changed nothing" when it is the same and no
  refusal was posted inside the commit (`refusedInside`), none after a
  refusal; an empty press beeps and posts it too.
- `AudioMeasureNotice.swift` — the app's own sentence for a measured press
  (spec §11 AU-169): `Facts` (the command, the target, the plan's rows and
  skips), `make` (each clip with `limited_by` set and each skip, a clip as
  `“name” (m:ss)`, the distance to 0.1 LU, the cause through
  `AudioNormalize.actionLimiterHeld`, the furthest of several, the "changed
  nothing" form; pure, and `make(_:in:changed:)` over the snapshot the press
  read) and `Notification.Name.projectDocumentDidNote`. It is never a
  refusal.
- `AudioMeasureSheetController.swift` — the Measuring Sound sheet (a bar,
  "Clip n of N…", Cancel), in `AudioSyncSheetController`'s shape. Generic
  over `AudioMeasureRunning`. One of `finished` or `stopped` is called a
  main-queue turn after it has gone (#546);
  `-RCDevMeasureHandBackHold <s>` (dev only) holds that call.
- `AudioEnhance.swift` (+`Reasons`, +`Leveller`) — Enhance Voice's value type
  (spec §11 AU-60…AU-62): `read`, `measure`, `speechMask`, `choose` (the
  rules), `jobs`, `plan` over the run's outcome; `+Reasons` the loudness
  reason and the reasons' numbers. `+Leveller` the speech's short-term
  loudness range and the leveller's rule (AU-67).
- `AudioDynamicsModel.swift` — the clip's compressor at the loudness cache's
  10 ms steps, for Enhance Voice's makeup only (AU-62, AU-64 (h)).
- `AudioPane+Enhance.swift` — the Volume section's Enhance Voice button; its
  press is the door.
- `AgentServer+EnhanceVoice.swift` — `enhance_voice`, the mirror of Clip ▸
  Enhance Voice, off main; and the measurement's wait and stale test
  `normalize_clip` shares.
- `SpeechSpectrumMeter.swift` — a render's speech-only third-octave spectrum
  (spec §11 AU-124): an 8192-point Hann STFT, hop 4096, fed beside
  `ProcessedLoudness.render`'s step meter; 23 bands, nil under 12 speech
  frames.
- `AudioMatchFit.swift` — Match EQ's curve (weights, level removed,
  smoothing) and its fit to the EQ's five tonal slots (shelves, up to three
  bells, Levenberg–Marquardt, rounding), `applied` and `trialEQ`
  (AU-125…AU-127). Pure.
- `AudioMatch.swift` — Match Audio's value type: `read` (the reference's
  refusals, the targets' skips), `plan` over the run's outcome (AU-120,
  AU-122, AU-123, AU-127).
- `AudioMatchRun.swift` — one Match Audio press's renders: the reference once
  as it plays, each target's trial for its spectrum and fit, then an inner
  `LoudnessMeasureRun` to the reference's loudness; `referenceProject`; an
  `AudioMeasureRunning` whose `progress` counts clips, not renders (#764).
- `AudioMatchSheetController.swift` — the Match Audio sheet (Match to,
  Loudness, EQ), its hand-back from `viewDidDisappear` and its dev accept
  (AU-121, AU-128).
- `AgentServer+MatchAudio.swift` — `match_audio`, the mirror of Clip ▸ Match
  Audio…, off main.
- `AudioSync.swift` (+`Correction`, +`Linked`, +`Region`, +`Search`, +`Weak`) ·
  `AudioSyncMatch.swift` · `AudioSyncDrift.swift` · `AudioSyncPHAT.swift` ·
  `RealFFT.swift` ·
  `SyncFeatures.swift` · `SyncResampler.swift` ·
  `AudioSyncSheetController.swift` — Synchronize Audio (spec §11 SY-1..SY-38,
  ADR `audio-sync`), `AudioNormalize`'s shape: `read` takes the plan
  segments, the sync features (standardised MFCC frames, `SyncFeatures`), the
  8 kHz samples and the speech caches once; `plan` is pure and runs OFF the
  main thread — the menu behind the Synchronizing Audio sheet
  (`AudioSyncSheetController`, Cancel), `sync_audio` as an `offMainTools`
  member — and its ops are applied on main only if the project and scope are
  still the ones read. `+Search` matches the PLAYED windows first, then the
  whole files, on speech frames only when both hold enough (SY-17), and sorts
  a match into confident (applied) or weak (near the placement; never applied
  silently — the menu asks in a Weak match sheet, `sync_audio` needs
  `accept_weak`, `+Weak` words both, SY-18/SY-19). Either tier stands only
  when the GCC-PHAT refinement confirms one recording (SY-29, the waveform
  gate): a refinement that is not clear refuses (`incoherent`), and one that
  cannot run on real samples refuses too (`unconfirmed`, fail closed) —
  MFCC similarity cannot tell the same words spoken twice from one take
  (SY-28, the owner's IMG_0018 pair). A RAMPED clip, anchor or mover, is
  refused (`AudioSync.ramped`, SR-20 (e)) before the rate check: the drift
  line reads one rate. A mover that would start
  before 0 is trimmed at its head instead (SY-16). `move_clip` carries a
  detached sound's picture, so `+Linked` plans it too: its own head trim, the
  clips on its track and the moves of the same command (spec §11 #737); a
  linked clip's drift is left and said (#738). `plan` is pure and
  answers frame-snapped `move_clip` ops, with a `set_speed {keep_pitch:
  false}` (a resample) per mover whose drift passes SY-8's significance
  test, all one undo step, or one refusal naming every reason. It handles
  what the core would quietly change — the core clamps a start before 0
  (hence the head trim), and adds a dissolve on an overlap with a clip on the
  mover's own track, which is refused, judged on the FINAL span.
  `AudioSyncMatch` is the pure signal arithmetic: the summed feature
  correlation, its z-score confidence and the speech masks;
  `AudioSyncPHAT` refines a match by GCC-PHAT on the speech band within
  ±48 ms (SY-20), over the one 30 s region `+Region` picks where the features
  agree best at the lag (SY-32); `AudioSyncDrift`
  fits the drift as a robust line (Theil–Sen, MAD inliers) through feature
  windows, then PHAT per window (SY-21);
  `+Correction` decides whether to correct it, the ±0.2% band and the op
  order. `RealFFT` is the vDSP real-FFT plumbing `summedCorrelation` and
  `AudioSyncPHAT.correlation` share, over the setup each owns.
  `EditorViewController+Audio` holds the Clip menu's sound
  commands (Normalize, moved whole out of the frozen file, and Synchronize
  Audio) with their validator arms.
- `LevelMeter.swift` · `LevelMeterView.swift` · `Loudness.swift` ·
  `ExportLoudness.swift` — the meter reads the DSP tap that already exists
  and multiplies by the plan's envelope; a second `PostEffects` tap cannot be
  built (one `audioTapProcessor` per input, exclusive flags). Do not "fix" it
  back. The MODEL publishes a raw peak and RMS and the VIEW owns the
  ballistics, with ONE resting appearance so the harness settles.
  `Loudness.swift` is BS.1770-4 (`LoudnessReport`, `LoudnessMeter`) with no
  AVFoundation in it, at any rate in 8–192 kHz (`KWeighting`, moved here from
  `LoudnessBlocks` in road map "audio" AP7: Tables 1–2 at 48 kHz,
  libebur128's derivation elsewhere), with `momentaryLUFS` and
  `shortTermLUFS` for the live meter; its K-weighting tables,
  the Annex 2 FIR and the gates are internal, read by `LoudnessBlocks` and
  `ClipLoudness` (road map "audio" AP1); `ExportLoudness.swift`
  (a pure move out of it, road map "audio" AP0) is the export gain a target
  asks for, solved through `AudioLimiterModel` at the master's ceiling
  (AU-28), and the export's summary line, and `phase5_chrome.py`'s section 9
  compiles it with `Loudness.swift`, `StepLoudness.swift` and
  `AudioLimiterModel.swift` alone, so it stays free of AVFoundation. A metered track
  counts only while one of its OWN sounding spans holds the playhead
  (`LevelMeterTrack.mix`; its format family's resolved segments, #65): a sink
  keeps its last buffer across silence.
  Each sink also carries a `MixRing` (AP7, spec §11 AU-70): the tap copies
  its post-chain block into it, lock-free (claims, a release fence, a
  release publish; the drain detects an overwrite rather than waiting); a
  buffer with no duration (the player's filler while paused and at a seek)
  is written as a MARK, its frame and length and no samples (AU-161).
  `LevelMeterTrack.swift` is one metered track (its envelope, `sounding`,
  whether any of it is `retimed`). `LiveLoudness.swift` (+`Sum`, +`Retimed`: a
  chunk read before a speed change, fitted to the frames it covers, AU-170)
  drains every ring on the meter's 30 Hz tick
  (the timer is in `.common` modes) and sums the tracks by frame × envelope
  into a `LoudnessMeter`, measured only at ×1, with `manual`, `jump` and
  `overrun` resets; a track still on the old position after a seek drops
  its stale buffers until it moves; a mark is asked the rules as silence
  and summed nowhere, and after a stop a track's audio that continues its
  own stream is a resume, not a move, the stream moved by what the stop
  dropped only where that continues it (AU-161); after a stop that cleared the
  player's sound, `restarts(at:)` winds each track's stream back to the
  playhead, so the next play is a resume too (AU-171). While it is measuring,
  `Playback.meterReading()` answers its bars (the mix's last 100 ms), else
  `LevelMeterTrack.mix`. `LoudnessPanelView.swift` is View ▸ Loudness
  Meter's 132 pt column and `EditorViewController+Loudness.swift` its
  installation (between the canvas and Scopes), toggle, Reset and
  validator; view state, no `UserDefaults` key.

**Dialogs and windows.**
- `Sheets.swift` (the `makeSheetView` builders every sheet uses, and under
  its own MARK the progress sheets' bar, status and detail lines, stack and
  hidden Return target, the settings sheets' label grid, column, row and unit
  label, and `endSheetFieldEditing()`, #359) ·
  `ExportSheetController.swift` (+`Options`, +`Resolve`, +`Presets`,
  `ExportPresetsStore.swift`, whose `write` moves a file it cannot read aside
  first (spec §11 #756), `ExportSheetCommit.swift`: Export… and Add
  to Queue, the save panel and the job; `ExportSheetFollow.swift`: the card
  reading the project again at every change, behind the save panel too, and
  `settingsToWrite()`, what that panel's answer is written with (#832); `ExportSheetDynamicRange.swift`: the
  Dynamic Range row, only in an HLG project, HDR (HLG) · HDR10 (PQ) · SDR
  version on the rows that carry HDR and a disabled "SDR version" on every
  other, never part of `ExportChoice`, spec §11 HD-14) · `ExportProgressSheetController.swift`
  (`onSuccess`, set by `beginExport` and called once on a success, is the
  Tips door, spec §11 TIP-4) ·
  `ReverseProgressSheetController.swift` ·
  `SpeedSheetController.swift` · `SpeedRampSheetController.swift` (Clip ▸
  Speed Ramp…, SR-24: shape, rate, curve and hold over the range inside the
  clip or the whole clip; its readout and Apply follow every keystroke, read
  off one trial of `add_speed_ramp`, a refusal showing the core's sentence;
  `SpeedRateControls.swift` is the two sheets' shared rate field, presets
  pull-down of `NSMenuItem`s carrying their rate, row and range footnote,
  #359) ·
  `SheetNumberField.swift` (every number typed into a sheet, spec §11 #746,
  #728, #729: read `value`, NEVER `doubleValue` or `integerValue`, which run
  AppKit's validation, answer a refused number once and empty the field; the
  sheet calls `settle()` from `controlTextDidEndEditing` and
  `endSheetFieldEditing()` before its button acts; `holds` keeps a number out
  of range in the field, Remove Silences' and Export's) ·
  `RelinkSheetController.swift` ·
  `GraphicFileSheetController.swift`. A sheet
  follows the project: every editor action and `handleEditorKey` refuse while
  one is attached, but an agent edits under it, so a sheet reads the project
  again on `.projectDocumentDidChange`, or holds what it was opened on against
  the project at the end and says so through `refuse(_:_:)`
  (`ProjectDocument+StaleSheet.swift`, which also holds `stillNames(_:)` and
  the two tests a sheet asks before it closes itself: `dismiss` raises for a
  controller nobody presents; spec §11 #748, #832). The export card's controls
  are a VALUE (`ExportChoice`); presets store control choices, not resolved
  overrides; `apply(_:)`'s order is load-bearing and documented there; the
  burn-in checkbox rides as a `RecipeOptions`, not an override. The
  footnote's tooltip follows its text: `syncReadout` (`+Resolve`) writes both
  and clears both, because `sheetFootnote` sets a tooltip only for the text
  it is built with and this sheet's text changes after (spec §11 G-33 (a)). The sheet has
  TWO commits, Export… and Add to Queue, one method. `GraphicFileSheetController.swift` is the ONE sheet of File ▸ Rename
  Graphic…, Delete Graphic… and Restore Graphic Version… (spec §11 G-30):
  `GraphicFileAct`, `GraphicFileChoice`, and the model statics a probe
  calls — `choices` (the folder's modules for Rename and Delete; every name
  with a kept text for Restore, a deleted module titled `<name>
  (deleted)`), `isOffered` (what the validator asks on every menu open: the
  last scan for Rename and Delete, `keptNames()` for Restore — it never
  builds `choices`), `opening`, `keptLine`, `canConfirm` and `perform`.
  Every act is ONE call of a body in `ProjectDocument+GraphicFiles.swift`,
  from the button's action only (the bodies end in `rescan()`: never from a
  `.graphicsDidChange` observer); Rename's `apply` is `performGroupedEdit`,
  never `applyEdit`, and the name goes to the body as typed. A refusal is
  the body's sentence verbatim in `messageLabel`, with a beep, and the sheet
  stays up — it writes no sentence, calls no `GraphicStore` writer, builds
  no op and registers no undo; its two guards name the CALL (an empty or
  unchanged name, nothing to list). The pop-up's rows are `NSMenuItem`s
  carrying the name in `representedObject`. `graphics_menu_proof.py`'s ten
  phase-2 mutants each replace one of its lines (or of `+GraphicFiles`' and
  `AppDelegate+GraphicMenu`'s), asserted to occur once; its seven browser
  mutants replace lines of `GraphicCatalog.swift`,
  `GraphicBrowserSheetController.swift`, `+GraphicMenus` and
  `ProjectDocument+GraphicInsert.swift` the same way.
- `GraphicCatalog.swift` — spec §11 G-45's list: categories, titles,
  descriptions and This Project, in ONE order for the sheet and
  `list_graphics`, a title another This Project item shares shown
  `<title> — <name>`; and `GraphicTemplateLibrary`, the templates compiled
  once per process, first read on main, `NSLock`-memoised (the menu bar never
  reads it). `GraphicBrowserSheetController.swift` — Insert ▸ Graphic…'s
  sheet: categories, graphics, the preview, Export… at the far left and
  From File… beside it, Cancel and Insert. Export… (spec §11 G-46) is
  enabled for a graphic that compiles, asks with an `NSSavePanel` sheet and
  runs `GraphicPackage` on its own named `Thread`
  (`com.kgalligan.framejob.graphic-export`, `GraphicPrefetch.workerStackBytes`),
  the result or refusal in `graphicbrowser.message`. Insert calls the editor's bodies in-event
  (`applyEdit`) and shows a throw word for word in
  `graphicbrowser.message`; `viewDidDisappear` stops the player and begins
  From File…'s panel there (a sheet just dismissed is still the window's
  `attachedSheet` a turn later — `ReverseProgressSheetController`'s reason).
  `GraphicPreviewPlayer.swift` — one 8 MiB `Thread` per player and an
  `NSCondition`; no AppKit or document off main; a main hop per frame for the
  newest subject only. `ProjectDocument+GraphicInsert.swift` —
  `writeGraphicModule`, `graphicClipMaker` and `noGraphicsFolderSentence`,
  the bodies the sheet and `insert_graphic` share, with `requireRoom` and
  `checkCanvasSides`, asked before a template is copied (#760). `GraphicPackage.swift` —
  `GraphicPackage`, `GraphicPackageJob`, `GraphicPackageResult` (G-46): a
  fresh indexed library (`GraphicStore.makeIndexedLibrary()`,
  `bundledFontURLs(in:)`), the module drawn at default props and each
  `enum` option and flipped boolean, `GraphicLibrary.usage()` read, and the
  project's used fonts and assets (never a bundled face) handed to
  `ReelGraphicPackage.write`; QuickJS only on the sheet's export `Thread`
  or the server's thread. `GraphicPackageImport.swift` — the `.fjgraphic`
  import (G-47): read through `ReelGraphicPackage.read`, the plan (each
  file reused when its bytes match, a module or font under a taken name
  suffixed, a different asset under a taken name refused), the copy through
  `landNew` then `write(name:bytes:)`, rolled back whole on a failure; no undo
  step and no dirty mark. `GraphicImportSheetController.swift` — the
  ask-first sheet (title, description, module, fonts, assets, Cancel and
  Import); on Import the Graphic dialog opens on This Project with the
  module chosen. Doors: Finder (through `ProjectDocumentController`), the
  Graphic dialog's From File… and `import_graphic`. The Finder door also
  takes a link's fetched file (`origin`, shown as `graphicimport.origin`;
  `onRead` is told the read's outcome and then owns showing a refusal, spec
  §11 G-49).
- `ExportQueueController.swift` (+`Files`, +`Job`) · `ExportHeldFiles.swift` ·
  `ExportQueueWindowController.swift` — the
  controller has NO AppKit in it so a probe can drive it; one job at a time on
  the MAIN thread with a fresh `Exporter` each (two concurrent ones deadlock);
  `mediaURLs()` AND the document's compiled graphics (`Job.graphics`)
  captured at ENQUEUE. The agent's `export` enqueues here too (spec §11
  #326): its job shows in the window with its progress and Cancel, and
  `export_status` / `cancel_export` read and cancel it by the job's id. A
  bundled-encoder job waits while `ExportEncoderLedger` does not admit it
  (spec §11 CX-18): `start()` launches the first waiting job the ledger
  admits, passing over a held one, sets each held job's `message` to the
  ledger's sentence, and re-runs on the ledger's notification; `launch`
  books BEFORE `exporter.export` (an early refusal finishes inside it) and
  `finished` takes its token, clears it, THEN ends it (the end's post can
  launch and book the next job).
  A job keeps its FILES too (spec §11 #726). `ExportHeldFiles` (any thread)
  holds each job's reversed copies and cache folder from `enqueue` to
  `letGo`: **the app's own deletion of a file a job may read goes through
  `ExportHeldFiles.shared.remove`**, which waits for the last job reading it
  (`ReverseCache.prune`, `removeTemporaryCacheDirectory`); `keep` withdraws
  one the project uses again. `+Files`: `footage(of:urls:draft:)` clones an
  unsaved package's own files into the job's folder, `levels` keeps the
  measured levels (`Job.dsp`), and `follow(_:from:to:)`, from
  `packageHomeDidChange`, re-points every live job when a saved package
  moves, starting a running one again (`replace`, `restarting`) when it
  reads from there. It runs BEFORE the document re-points itself, and stops
  with `cancelForMove`, which withdraws the export's wanted renders: the
  render queue would make them, and the old folder, again.
- `ExportEncoderCosts.swift` · `ExportEncoderLedger.swift` — Foundation only
  (spec §11 CX-18). Costs: `ExportEncoderKey` (row, AV1 speed, bit depth),
  the measured resident peak (`memory`) and per-frame time (`time`) at 1080p
  and 4K, each with its source, read at an export's pixels (every bundled-encoder row,
  `vp9_alpha_webm` included); the sheet's
  estimate (`sheetLine`). Replacing a figure is a table edit (C6b measured the
  final time constants and setup times on an idle machine, CX-18's C6b amendment). Ledger: the app-wide main-thread account the queue and
  every `ExportProgressSheetController` book into (the sheet in
  `viewDidAppear` before `export`, ended in `finished` and `deinit`), its
  budget a quarter of physical memory, the admission rule and the held
  sentence; a writer row with no entry costs the whole budget.
- `SettingsInfoButton.swift` — Settings' ⓘ: an image-only `NSButton` whose
  `NSPopover` shows a pane's explanation on hover (0.35 s) or press (SH-5),
  its `infoState` (closed/hover/held) deciding a press and its
  `popoverShouldClose` keeping `.transient` off the icon; owner-filtered
  tracking area.
- `MCPSettingsPane.swift` — Settings' MCP pane, the window's first (issue
  batch B74, spec §11 MC-7): a bare heading (no ⓘ), a visible two-paragraph
  blurb, the helper's path as selectable 12 pt monospace text, Copy MCP
  Command and a status line. The helper URL and the pasteboard are
  parameters (`AgentServer.mcpHelperURL` and `.general` through
  `SettingsWindowController`'s defaults); the line is
  `AgentServer.mcpCommand(helperPath:)`, never spelled here. `sync()`
  enables the button exactly while the helper is executable, and says
  `missingStatus` when it is not; a press writes the line and says
  `copiedStatus` until the next `sync()`. Not an edit, so no MCP mirror.
- `BackgroundRender.swift` — Background render (spec §11 G-38, #127): its
  settings (`BackgroundRenderSettings`, `FrameJobBackgroundRender` and
  `FrameJobBackgroundRenderDelay`, on and 5 s by default, 1–60) and the idle
  clock on main. Any key, click, drag, scroll or gesture, any edit and any
  transport move restarts it and stops the running pass; when it fires, the
  document whose transport moved last starts a pass, never while any
  transport (`transports`) plays.
- `PlaybackSettingsPane.swift` — Settings' Playback pane (G-38): the
  Background render checkbox and "Start after N seconds". No tool reads or
  writes it (AI-11, R6-12, MC-7).
- `Tips.swift` · `TipsWindowController.swift` · `TipsSettingsPane.swift` ·
  `TipsToolbarButton.swift` — the contribution reminder (spec §11
  TIP-1…TIP-9: a person reads "Contribute" and "Contributions"; the code
  keeps "Tips"). `Tips.swift` is
  Foundation only: the link, the pure schedule, the toggle, the state's
  three writers, the queue follower, `TipsInstance` (which instance
  counts, TIP-8) and the dev-only `-RCDevTipsSuite`. The dialog is a
  window, `show()` key and `showAutomatic()` front only; `TipsDoors` is
  the two export doors, called from `EditorViewController+Export.swift`
  and, for the agent's `export`, from `AgentServer+Export.swift`
  (`exportProject(_:tips:)`, nil meaning the app's own doors, resolved on
  main); `showTips` is at the file's foot. The toolbar button hides
  itself and is the experiment's one file. No tool reads or writes its
  state, and no export in a scratch instance writes a key (TIP-8).
- `SettingsWindowController.swift` — Frame Job ▸ Settings… ⌘,, the app's one
  window for something PERSISTED beyond view state, with
  `extension AppDelegate { showSettings }` at its foot
  (`CaptionImporter.swift`'s command-at-the-foot precedent, which is why
  `AppDelegate.swift` is untouched). `ExportQueueWindowController`'s mould.
  `+Verify` holds the Verify bookkeeping (pure move, #58).
  Five panes as `content`'s arranged subviews, MCP (`mcpPane`,
  `MCPSettingsPane`, spec §11 MC-7), Assistant (`AssistantSettingsPane`),
  Transcription (`transcriptionPane`), Playback (`PlaybackSettingsPane`,
  spec §11 G-38) then Contributions (`tipsPane`, `TipsSettingsPane`, TIP-6; the
  defaulted `showTips:` parameter is its button's door), 24 pt apart, inside a scroll view `fitScreen` caps at the
  screen's visible height less the title bar (called from `init` and
  `show()`; a tall screen shows it all, a 1440 × 900 one scrolls); the Assistant and
  Transcription panes open with `settingsSectionHeader` (a heading and a
  `SettingsInfoButton` holding its explanation, spec §11 SH-5), the MCP
  pane with its bare heading. Two defaulted parameters build the MCP pane,
  `mcpHelper:` (`AgentServer.mcpHelperURL`; the harness passes a fixed
  absent path) and `pasteboard:` (`.general`; the probe passes a private
  one); `show()` syncs it, and `initialFirstResponder` is the Assistant key
  field so the selectable path never opens selected. A later section is one
  more pane in `buildContent`'s list. The key goes in through an `NSSecureTextField` and NEVER comes
  back out: `sync()` writes a FIXED-LENGTH mask into the field's
  PLACEHOLDER, never its `stringValue`. Save and Remove go through
  `AssemblyAIConfiguration.store()`, so R6-9's folder override holds; the
  initialiser takes a store FACTORY so the offscreen harness can photograph
  it with a `MemoryStore`. Verify runs on `CloudTranscriber`'s `work` queue
  (`CloudTranscriber.verify(completion:)`, spec §11's R6-12 — no new queue).
  Its latest request owns the answer and controls by UUID; completion also
  matches the effective credential, persisted region and resolved base URL
  captured at click time. Text edits, Save, Remove, sync and reopening keep
  Verify enabled only when an effective credential exists and no current
  request is checking those same inputs.
  **No key set is not an error** anywhere in it. The Assistant pane,
  `AssistantSettingsPane.swift` (road map 12 A2), is `content`'s second pane
  and synced in `show()`; the
  window takes its store as a second FACTORY, `assistantStore:`
  (`AssistantConfiguration.store()` by default, a `MemoryStore` in the
  harness). It mirrors the Transcription pane's key rules (secure field,
  fixed mask in the placeholder, Save empties the field) with no Verify and
  no account link (AI-1), holds the model (blank is AI-11's default), and is
  the ONE poster of `AssistantConfiguration.didChangeNotification` —
  `key` on Save and Remove, `model` only when `AssistantConfiguration.model`
  actually changes, and `settings` only when `AssistantChatSettings` actually
  changes (the compaction box, its threshold field, the clearing box; applied
  at once, no Save; a threshold outside the range beeps and shows the stored
  value again; the field is never written while it is being edited, AI-20).
  Road map 13 P4 (spec §11 P-7) ends the pane with the
  UTC month's spend (`spendLabel`, `settings.assistant.spend`) and its note
  (`spendNoteLabel`, `settings.assistant.spendnote`); the spend folder is a
  third FACTORY, `spendFolder:` (`AssistantSpend.folder()` by default, an
  absent folder in the harness, whose `pinDefaults` wipes `-RCSpendFolder`).
  `init` and `sync()` never read the ledger: `show()` calls
  `refreshSpend()`, and the pane's observer of
  `AssistantSpend.didRecordNotification` calls `refreshSpend(keepShown:
  true)` only while its window is visible, keeping a shown summary until
  the fold answers. No folder and an absent ledger answer synchronously;
  a generation counter shows only the latest read. The window is
  wiring-only for it (#58).
- `PreviewWindowController.swift` — a second `AVPlayerLayer` on the same
  player (measured: two layers both display). It is an **`NSPanel`** (a titled
  window becomes main and every editor selector goes dead), the controller is
  its DELEGATE for `windowWillReturnUndoManager` alone (`NSWindow` implements
  `undo:` itself and mints its own empty manager on the first unanswered
  ask, so the delegate goes on before anything asks), `hidesOnDeactivate` is
  set false, and it is retained by one stored property on the editor, NOT
  `addWindowController`, which would silence the save prompt on close. It
  forwards bare keys to `handleEditorKey`, the one key map.
- `RecorderPanelController.swift` (+`Rows`, +`Choices` — `currentChoice`, `persistChoices`,
  `restoreChoices` and `refreshSizeNote`, a pure move out of `+Rows`, CU0a's U3 —,
  +`Recording`, +`Grants`,
  +`Pause`, +`Landing`, +`Picker`, +`VoiceOver`, +`Showing` — `show()`, the
  sync timer, `setNote` and the refit, a pure move out of the base file,
  camera-recording CR1-0, +`Camera` — Source ▸ Camera, the Camera popup
  (camera-recording CR1c, spec §11 CAM-5) and the Format popup under it
  (CR2a, CAM-6), +`CameraPreview` — the preview's step rule and its sync,
  CR2b, CAM-7), +`Devices` — hot-plug, the twelfth file: the device
  observers, the pending mark applied at the preview's sync, the selection
  rule and the microphone list, CR2c, CAM-8) · `CameraPreviewWell.swift` (the camera's preview well
  under Format, CR2b) · `RecorderStatusItem.swift`
  — File ▸ New
  Recording… A `.floating`, `.nonactivatingPanel` with `hidesOnDeactivate`
  false, ONE instance, no window delegate. `show()` makes it key only when
  Frame Job is active; from the background it is ordered front without key, so
  the person's Return stays in the app in front (spec §11 recording.md, #137).
  **The panel is the only place the
  three grants (Screen Recording, Microphone, Camera) are requested, and the
  only place System Settings is opened for them** (`+Grants`, through
  `RecorderPanelController.grantDoors`, which a probe seals), all before the
  countdown; it orders OUT at `recordingDidStart` for every source but
  Microphone Only and Camera, and comes back only with a note. **A camera**
  (the Source row "Camera", session-only, `+Camera`) keeps the panel UP as a
  voice-over does, and its countdown spends the camera's warm-up on a
  prepared capture (`ScreenRecorder+CameraPrepare.swift`). That prepared
  capture lives while the panel shows Camera, its layer the panel's live
  preview (CR2b, spec §11 CAM-7); the panel's start adopts it and a tool's
  start (`record_screen`) never does. **The "Record the camera too" box**
  (`+Rows`, under Include Frame Job windows, live only while idle with a
  display or the Window row, remembered across launches) records the chosen
  camera beside the screen: the Camera and Format popups and the preview go
  live with it, the warm-up is spent before the countdown, and the press
  reads Screen Recording, then Camera, then Microphone (CR3c, spec §11
  CAM-11). The panel
  remembers eighteen `FrameJobRecording…` keys (the Camera's, the Format's,
  `FrameJobRecordingCameraBeside`, `FrameJobRecordingEnhanceMicrophone` —
  "Enhance the microphone when it lands", spec §11 AU-69 —,
  `FrameJobRecordingKeys` (Record shortcuts, CU-62),
  `FrameJobRecordingCursor` (Cursor, CU-36), the "When it lands:" boxes'
  `FrameJobRecordingAutoZoom`, `FrameJobRecordingShortcutOverlays` and
  `FrameJobRecordingSpeedUpTyping` (CU-102, absent on, on, off), and CO8's
  `FrameJobRecordingCameraLayout` (a `RecordingCameraLayout` raw value; absent
  or stale `corner_square`) and `FrameJobRecordingCameraCutout` (absent off),
  the seventeenth and eighteenth, in `RecorderPanelController+CameraLanding.swift`
  (the Layout pop-up and "Remove the camera's background when it lands", after
  the preview, live only idle with the camera beside the screen; spec §11
  CO-82) among them; the type doc lists them), and a probe or the harness that
  touches them handles all eighteen. The
  status item is the recording's chrome (Pause / Resume / Stop). File ▸
  Pause/Resume Recording (`AppDelegate+Recording.swift`) is a second door to
  the same two calls. **A voice-over** (the Source row "Microphone Only",
  session-only, `+VoiceOver`) never reads or asks the Screen Recording
  grant, greys System Audio, Show Clicks and Size with their values kept,
  refuses Microphone Off by a note, and keeps the panel UP: rows locked,
  meter live, Record reading Stop, a Pause/Resume button beside it.

**Recording.**
- `RecordingSetup.swift` (+`Camera`) · `RecordingGrant.swift` · `RecordingResult.swift` — the
  half a probe can call: choices, `RecordingCursor` and its source defaults (CU-36), file
  naming, `RecordingConfiguration.make` (PURE), the result
  types; `RecordingGrant.swift` the grant reads, the step a press takes and the pane URLs,
  Input Monitoring's among them (CU-62) (a pure move out of `RecordingSetup.swift`, road map creator-jobs CU0a's U1; the one file a
  System Settings URL is spelled in); nothing here prompts or opens.
- `ScreenRecorder.swift` (+`Started` — `captureStarted` and `failStart`, a pure move, CU0a's
  U2 —, +`Stop`, +`Pause`, +`Delegates`, +`Microphone`,
  +`Finishing`, +`Content`, +`VoiceOver`, +`VoiceOverFinishing`, +`Camera`,
  +`CameraFinishing`, +`CameraPrepare`, +`CameraSession`, +`CameraBeside`,
  +`CameraBesideFinishing`, +`Cursor`) · `ScreenFrameWatch.swift` · `CursorCapture.swift` ·
  `CameraDevices.swift` · `CameraCapture.swift`
  (+`WarmUp`) — the machine `idle → arming → recording ⇄ paused
  → finishing → idle`. **The microphone is a SECOND FILE** through an
  `AVCaptureSession`, because `SCRecordingOutput` folds it inseparably into
  the system track; its offset is measured per SEGMENT. **A pause is a
  sequence of files over one stream**: the recording output is removed and a
  fresh one added while the stream keeps capturing. Every framework callback
  is stamped where it lands and hopped to main; each finds ITS segment by
  the output's identity. `onFinish` on the session is the one hook; `stop()`
  past idle JOINS the finishing under way; a microphone problem is
  `micProblem` on a success, never the recording's failure. A movie that will
  not probe, or a closed segment whose output reported a failure (#181), is
  LEFT OUT as `RecordingResult.unreadable` with its readable microphone; only
  a recording with no readable movie fails, naming every file on disk — the
  microphone files alone when no movie is. **A voice-over is the same machine
  with no stream** (#99): `voiceSession` instead of `session`, the
  microphone's writer alone, one `.m4a` per segment named `Voice-over <date>
  at <time>`, its own `VoiceOverFileDelegate`; `stop()`, `elapsed`, `pause()`
  and `resume()` forward to it, there is no arming state, and a writer that
  stops on its own — judged by when its report arrived, so a Pause or Stop
  press that reached main first does not hide it — ends it. **A camera
  recording is the same machine with a camera where the stream was**
  (camera-recording CR1a, spec §11 CAM-3): `cameraSession` instead of
  `session` (`+Camera`, `+CameraFinishing`; its two types in
  `+CameraSession`), one `AVAssetWriter` per
  segment over one running capture session, `stop()`, `elapsed`, `pause()`
  and `resume()` forward to it, and segment 0's writer is armed only after
  the warm-up hold. `CameraDevices.swift` is the camera list (connected
  devices only, `isConnected`, CAM-8 (5)), CAM-3's best format and its
  sentences; `CameraCapture.swift` the session, the
  configuration lock, the data output, the writers and the warm-up's running
  state (its session queue is ONE queue shared by every capture, holding the
  configuration lock from `start` to `stop`, so a capture rebuilt right after
  another of its device is let go starts after that stop — #373, CAM-7
  (6)), `CameraCapture+WarmUp.swift` the warm-up's rule and its facts' type
  (`WarmUp`, `isSteady`, the run, tolerance and bound);
  `ScreenRecorder+CameraPrepare.swift` the panel's prepared capture (CR1c,
  CAM-5; built with the preview's layer and a thrown build remembered,
  CAM-7), which the panel's `startCamera` adopts or joins and a tool's never
  does (`adopting: mayAsk`): its start's
  completion is the one retained closure that holds its object strongly, by
  design; `RecordingSetup+Camera.swift` the camera's stem, grant read,
  refusal and the press's camera step. **A camera BESIDE the screen**
  (CR3a, spec §11 CAM-9) rides the screen's `session`: one
  `<movie stem> (Camera).mov` per segment, closed at a pause and opened at a
  resume with the screen's output, its arming and launch turn, writers and
  reports in `+CameraBeside`, each landed segment's camera half and offset in
  `+CameraBesideFinishing`. A camera failure is never the recording's.
  `ScreenFrameWatch.swift` is the `.screen` stream output that finds E2 and
  feeds the frames' geometry (spec §11 CU-13): on every screen recording
  (`ScreenFrameWatchRule.attaches`, camera ‖ cursor), refusing the start only
  with a camera (`failsStart`), else the loss kept as
  `Session.cursorWatchLost`; removed and re-added around a resume's new
  recording output, a failed re-add that segment's `cursorWatchProblem`.
  **Every screen recording saves its cursor** (road map creator-jobs CU1b1,
  spec §11 CU-11…CU-13, CU-18): `CursorCapture.swift` is `CursorSegments`
  (pure: one `CursorCaptureBuffer` per segment, the poll's dedupe, each open
  seeded with the last polled point and the last fed geometry) and
  `CursorCapture` (a 120 Hz `DispatchSourceTimer` on its own
  `.userInteractive` queue polling `CGEvent(source: nil)?.location`, NSEvent
  global and local monitors for clicks and scrolls added and removed on main,
  an event's time `cgEvent.timestamp / 1e9`). **Shortcuts** (CU6, spec §11
  CU-60…CU-62): `CursorKeyFilter.swift` (PURE, CU-60's rule and spelling) and
  `CursorCapture+Keys.swift` (`CursorKeyTap`, a listen-only session tap for
  key-downs made at `ScreenRecorder.start` when `choice.keys` is `shortcuts`,
  enabled with the poll; a typed key's character is never read). `+Cursor` the header and
  opening geometry (`cursorStart`), `startCursorCapture` from `launchScreen`
  before `startCapture`, and the walker's `saveCursor` after the camera's
  step: the buffer closed with the movie's size and E1 (`Segment.screenHost`,
  every did-start), `CursorFileWriter` on the capture queue,
  `RecordingSegment.withCursor`; a cursor problem is the segment's
  (`cursorProblem`, `RecordingResult.cursorSegmentsNote` in both doors'
  notes), never the recording's.
- `RecordingLanding.swift` (+`Placement`, +`Microphone`, +`Remainder`,
  +`Placing`, +`LeftOut`, +`VoiceOver`, +`Camera`, +`Cursor` — the ripples a
  Separate recording with Show Clicks lands with, CU-31) · `ProjectDocument+Recording.swift`
  — a `RecordingResult` and a document in, an UNSCOPED op list out; nothing
  here commits. Pictures land back to back on ONE track, every `add_clip`
  READ BACK (at an inexact canvas rate a raw add snaps down into a one-tick
  overlap and a minted dissolve); each voice on one Microphone track at its
  picture's start minus its offset, floored at the previous voice's end.
  A left-out segment's readable voice lands in its picture's slot on the
  Microphone track, at offset 0, and the pictures after it start at the
  slot's end (`+LeftOut`, #181). `untitled(around:)`'s order is a contract,
  documented there. A voice-over's files land back to back from the playhead
  on ONE new back Microphone track, kept only when a clip lands on it
  (`+VoiceOver`); as a new project, `untitled(around:)` and
  `remainderPlacement` take it unchanged. A camera beside the screen
  (`+Camera`, CR3b, spec §11 CAM-10) lands its media on ONE front Camera
  track, between the pictures and the voices: each camera at its picture's
  start minus its offset, floored and head-trimmed through the voices'
  shared `headTrimmed`, then laid out by one `switch_layout` per camera clip
  at its start, one canvas frame long, `through` max(the segment's screen
  clip end, the camera clip end), in `choice.cameraLayout`, read back;
  `cornerPatch` the fallback for a screen with no clip or not playing at the
  camera's start (spec §11 CO-80).
- `CursorValues.swift` · `CursorCaptureBuffer.swift` · `CursorFileWriter.swift` ·
  `CursorTracks.swift` · `CursorFiles.swift` · `EditorViewController+Cursor.swift` — the
  cursor file's Swift side (road map creator-jobs CU1a, CU2,
  spec §11 CU-10, CU-14…CU-17, CU-24…CU-26), naming no `rc_*`. `CursorValues` the
  typed header (`CursorSegmentStart` with its opening `geometry`, `CursorGeometry`,
  `CursorPixelSize`), the v1 body `CursorFileBody`, `CursorAnchor.choose(e2:e1:)` (E2
  when given, else E1) and `CursorFileProblem`, and `ReelCursor`'s typed requests and
  answers (`CursorStateProps`, `CursorState`, `CursorImage`, `CursorEvents`,
  `CursorPath`). `CursorCaptureBuffer` is PURE: fed host-timed samples per
  segment, it answers the body at `closeSegment(movieSize:anchor:)` by CU-17's rules
  (reset at each open; the latest move, image change and geometry before the anchor
  kept at t 0, events before it dropped; columns sorted; hidden spans clipped,
  dropped when empty, merged; images interned; changes deduped; `none` drops images),
  so a body it writes is one the core accepts. `CursorFileWriter` writes
  `<stem>.fjcursor.partial` beside the movie, reads it back through `ReelCursor`, and
  `rename(2)`s it into place; a failure leaves neither path and answers the core's
  sentence as that segment's `cursorProblem`, never the recording's failure (CU-14).
  The recorder's wiring is CU1b1's (`CursorCapture.swift`, `ScreenRecorder+Cursor.swift`,
  above). `CursorTracks` is the process-wide registry of
  loaded and prepared cursor tracks (CU-24, CU-26), `RampAudioRenders`' owner shape:
  keyed by path, size and modification second; each owner's latest `want` pinned
  until `release(owner:)` (`wait` wants its set first); caps of 8 paths and 4
  prepared smoothings a path, counting every held entry but evicting only unpinned
  ones, the `ready` entry removed and the `unprepare` queued in one lock hold; one serial `.utility` queue loads, opens, prepares
  and unprepares; `ready` a locked read that never waits; one `.cursorTrackDidLand`
  per landing on main; a failed key not retried until the file changes;
  `-RCDevCursorLoadHold <s>` (dev only). Wired to `RecipeSource.setMediaURLs` and
  `Exporter.waitForCursors` (CU3a2). `CursorFiles.swift` (CU3a2, spec §11 CU-37):
  `CursorFile` (a media's cursor URL through `cursorURL(for:)`, its pivot and frame) and
  the requests a project's clips make at their base smoothing, top level and every nest.
  `EditorViewController+Cursor.swift`: `cursorTrackDidLand`, a paused frame refreshed
  when one of its document's cursor files lands. Since CU3b (spec §11 CU-34 (c))
  `ScreenRecorder+Cursor.swift`'s `saveCursor` attaches each file it wrote to its segment's
  media (`MediaImporter.cursorAttachment` on the capture queue,
  `RecordingSegment.withCursor(…, attached:)`), because the settle probe ran before the file
  existed; a failed attach leaves the segment as CU-18 left it.
- `CursorEventsAnswer.swift` · `AgentServer+Cursor.swift` · `AgentCatalog+Cursor.swift` — a
  recording's cursor file over MCP (road map creator-jobs CU5, spec §11 CU-50, CU-53).
  `CursorEventsAnswer` is pure (no `rc_*`): the window mapped to source ticks (`SourceMap` on
  a ramp, else `in + t × speed`) and back through `AnalysisClipTimes.clipTime(ofSource:)`, Q,
  the merge by time and the page of 5,000. `AgentServer+Cursor` holds `set_media_cursor`
  (Locate's attach check and the `in_picture` check, then the op) and `get_cursor_events`
  (in `creatorOffMainTools`: one main hop resolves, a fresh `ReelCursor` reads off main, a
  last main hop computes Q from the base crop or `clip_state`). `AgentCatalog+Cursor` holds
  their two rows, spliced in last by `creatorTools()`.
- `RecordingEnhance.swift` — Enhance the microphone when it lands (spec §11
  AU-68): the recording's voice paths and clips, readiness and busy, the
  pure `decide`, and the panel's follow (a 0.5 s default-mode timer per
  landing, ended before a step acts, `.enhance` through
  `AudioMeasureDoor.enhanceLanded`). `record_screen {enhance}` polls the same
  `decide` from `AgentServer+RecordingLanding`'s `landAndEnhance`. From
  `.enhance` until what it measured has landed the document `isMeasuring`
  (`Measurement`); `isUnderWay`, the timer or that, is what the polish and
  `land_recording` wait on (spec §11 #546).
- `RecordingPolish.swift` · `RecordingPolish+Follow.swift` ·
  `RecorderPanelController+Polish.swift` · `AgentServer+RecordingPolish.swift`
  — the recorder polishes on landing (road map creator-jobs CU10, spec §11
  CU-100…CU-102): Auto Zoom, Add Shortcut Overlays and Speed Up Typing over
  the landed screen clips (each segment's movie whose media has a cursor
  file, recomputed at every check), each its own undo step after the landing
  and any Enhance Voice, in that order. `RecordingPolish` is the commands,
  the screen paths and clips, `isReady` (the speed-up's speech; its first
  wait starts `generateCaches()`), the pure `decide` and the sentences;
  `+Follow` the panel's follow (a 0.5 s default-mode timer per landing, never
  joined, ended before the last run, the sheets' remembered values with Auto
  Zoom's `zoom` the choice's `autoZoomZoom` (spec §11 CU-140), commits
  through `performGroupedEdit`, a crossing refused, refusals at the
  inspector's foot); `RecorderPanelController+Polish` the "When it lands:"
  boxes, their keys and gates (Show shortcuts and Speed up typing only with
  Record shortcuts), and the Zoom pop-up beside Zoom in on clicks (125%…400%,
  live only with the box ticked, its own key `FrameJobRecordingAutoZoomZoom`
  written only when it changes, CU-140); `AgentServer+RecordingPolish`
  `record_screen`'s three booleans, `auto_zoom_zoom` and their refusals and
  the tool door, `polishLanded`, through each tool's
  `(document:clips:settings:)` body at the tools' defaults, Auto Zoom at the
  choice's zoom.
- `RecordingCutout.swift` — the cutout follow-up (road map creator-jobs CO8,
  spec §11 CO-81): the segments' camera paths, the open container's clips of
  them that can be cut out and have none, one base `set_video {cutout}` each
  as one grouped step "Remove Background", called by both panel branches and
  `landAndEnhance` right after the landing and before Enhance Voice and the
  polish; names no `rc_*`.
- `AgentServer+LandRecording.swift` · `AgentServer+LandRecordingCamera.swift` — the dev tool `land_recording` (spec §11
  AU-69 (e)): fixture files landed as a finished recording through the
  panel's `recordingEnded` or `record_screen`'s landing; its `cursor` (road map
  creator-jobs CU3b, spec §11 CU-34 (d)), only with `movie`, attaches a fixture cursor
  file to the screen segment's media through `MediaImporter.cursorAttachment` and
  `RecordingSegment.withCursor(…, attached:)`, refused by name without `movie` or when the
  file does not attach; `keys`, `auto_zoom`, `shortcut_overlays` and `speed_up_typing`
  (CU10, spec §11 CU-102 (c)), only with `movie`, are the choice's Record shortcuts and
  "When it lands:" boxes, refused as `record_screen` refuses them; the panel door also
  waits on `RecordingPolish.isPending` and answers `polish_pending`.
  `AgentServer+LandRecordingCamera.swift` holds its `camera`, `camera_offset`,
  `camera_layout` and `camera_cutout` (CO8, spec §11 CO-83 (c)): a fixture camera beside
  the screen segment's movie, only with `movie`, the other three only with `camera`.

**The agent.**
- `AgentServer.swift` (frozen) and `AgentServer+Project` / `Clips` / `Properties` / `Actions` / `Tracks`
  / `Media` / `Render` / `Export` / `ExportResult` / `History` / `Silence` / `Captions` / `Audio` /
  `Background` / `Scope` / `Transitions` / `CloudCaptions` / `Recording` /
  `Graphics` / `Scopes` / `Destinations`
  (+`RecordingArguments`, +`RecordingResult`, +`RecordingLanding` — the
  landing, `awaitGestureEnd` and `land`; +`RecordingSentences` — the
  error and timeout sentences; +`RecordingChrome` —
  `RecordingToolChrome`, the tool's status item, flipped by the recorder's
  `pauseDidChangeNotification` and frozen at its
  `finishingDidBeginNotification`; +`RecordingCamera` — `record_screen`'s
  camera, spec §11 CAM-4: its arguments, its lookup, its grant read and
  the `camera` answer key, and `recordingCameraLanding`, `camera_layout` and
  `camera_cutout`, CO-83) — the handlers, one file per group. `+Properties` is the eight property doors (`set_video` … `set_transition_duration`), a pure move out of `+Clips` (#333). `+Export` is `export`, a pure move out of `+Render` (issue batch B97); since #326 it refuses up front, enqueues on `ExportQueueController` and answers `{export_id, path, status}`. `+ExportStatus` holds `AgentExports` (the launch's in-memory records of the ids `export` returned, kept past the row's Remove) and the `export_status` and `cancel_export` handlers; `+ExportResult` builds a `done` answer from the queue's job. `+Scopes` is `render_frame`'s scope writers (`writeScopes`: waveform, parade, vectorscope, histogram; grading-2 G2-0, G2-1). `+CloudCaptions` is `transcribe`'s CLOUD arm alone — the `engine`
  reader, the three cloud-only arguments refused by name under `apple`, the
  vocabulary's trim/de-dup/cap, the credential and the endpoint read ABOVE
  the network, and the result keys; `+Captions` dispatches on `engine` and is otherwise the code it was.
  `+Destinations` is where every output tool's path is decided:
  `destinationURL` (a pure move out of `+Project`, #356), `requireFolder`
  (the one "There is no folder at …" sentence), `temporaryOutput` and
  `nonEmptyOutputPath`.
  `+Actions` is the five action tools (a pure move out of `+Clips`, issue
  batch B87 phase 2); `set_action_end` fills `schema` from the CURRENT
  revision of the module its clip — found in the call's scope — is drawn
  by, only when the patch names `graphic`, and sends none for any other
  clip or a module missing or not compiling, so the core answers (spec §11
  G-34). `+Graphics` holds the two graphic op tools and
  the three app-state ones — `write_graphic` (the store's one writer, then a
  synchronous `rescan()` so the reply is the compile of THAT text; a failed
  compile is `ok: false`, not an error; not undoable, never dirty, G-3; its replaced text kept, G-29),
  `get_graphic` (one module — a compiled one's `diagnostics` are its
  top-level warnings — or the folder with `folder_exists`, the engine's
  `families`, the `assets` and the scan's `warnings`, G-24) and
  `graphic_reference` (the bundled `GraphicsAPI.md`; it calls `target(a)` only
  when given a non-null `project`, so it answers with no project open and
  refuses a path no open project is at, G-20 (e)) — and `graphicsSummary`,
  `get_project`'s `graphics`. `+GraphicBrowser` is `list_graphics`,
  `insert_graphic` (spec §11 G-45) and `export_graphic` (G-46, an
  `offMainTools` member, ask-first in the assistant), thin over
  `GraphicCatalog`, `ProjectDocument+GraphicInsert.swift` and
  `GraphicPackage`, with `browserGraphic(name:from:document:)` the one
  `name`/`from` lookup. `+GraphicRender` is `render_graphic`, an
  `offMainTools` member: one `onMain` for the target, the registry's
  compiled module, the canvas and `meta`; then, off main, the ctx built by
  hand in `graphicContext` (`recipe_graphic.rs`'s keys; internal, the
  browser preview builds its ctx with it) and a contact sheet or one frame's SVG;
  `format` is read first, and svg refuses a non-null `path`, `background` or
  `max_width` by name (G-19 (a)); a frame past `durationInFrames` is drawn,
  `progress` clamped at 1 (G-19 (b)); a png sheet past
  `GraphicContactSheet.maxCellPixels` (`2 × maxSide²`, 134,217,728 px of
  frames) is refused before any frame is drawn or file written (G-20 (d));
  a failing frame is its error card, drawn by
  `LayerRenderers.paintErrorCard`, the one card painter.
  `+GraphicImports` is `import_graphic_font` / `import_graphic_asset`, on
  main, thin: they call `GraphicStore+Import.swift`'s `importFont(from:)` /
  `importAsset(from:as:)` — the ONE body File ▸ Add Font/Image to Graphics…
  also runs (the copy via `ensureFolder()`, G-14, `.partial` moved into
  place, then `rescan()`), and the store's own post reaches the registry; a
  font's `families` come from a throwaway
  library holding that file alone. `+GraphicFiles` is `delete_graphic`, `rename_graphic` and
  `restore_graphic` (spec §11 G-27..G-29), on main, thin: each calls its body
  in `ProjectDocument+GraphicFiles.swift` — the body File ▸ Delete Graphic…,
  Rename Graphic… and Restore Graphic Version… call through
  `GraphicFileSheetController` (G-30) — and rethrows a `ReelCoreError` as
  the tool's error; rename's `apply` is `performGroupedEdit(document, "Rename
  Graphic", …)`. `kept` — the module's kept revisions, newest first — is in
  their answers and in `write_graphic`'s and `get_graphic {name}`'s;
  `get_graphic {}` answers `history`. `write_graphic`'s note is `keptNote`;
  `notUndoableNote` stays for the two imports. `GraphicContactSheet.swift` is pure: the
  layout (the scale is over the cells alone, so the sheet is exactly
  `width × height ≤ max_width × maxSide`, `maxSide` being
  `GraphicLibrary.maxSide`), `maxCellPixels`, the painter (its
  `paintChecker` internal, the browser preview's checker too) and
  `GraphicRaster.cgImage()`. `AgentCatalog.swift` (+`Clips`, +`Properties` — the five property rows and the text, shape,
  audio and clip patch vocabularies, spliced in place by `propertyTools`, a pure move out of
  `+Clips`, grading GR1; the video patch's (`videoPatchDescription` and its clauses,
  `cursorClause` among them) in +`VideoPatch`, a pure move out of +`Properties`, road map
  creator-jobs CU3a1's toll —
  +`Actions`, +`Audio`, +`Transitions`, +`Files`, +`Captions`, +`Render` — `render_frame` and `export`, spliced in place by `renderTools`, a pure move out of `+Files`, grading-2 G2-0 —, +`Recording` — `recordingTools()`, `record_screen`'s row and its four hoisted clauses, spliced back last by `fileTools`, a pure move out of `+Files`, camera-recording CR1-0, its argument descriptions in +`RecordingArguments` (`recordScreenArguments()`, CU0a U4) —, +`Graphics`,
  +`Tracks` — the five track rows, spliced back where they stood by
  `trackTools(trackDescription:)`, a pure move out of `AgentCatalog.swift`,
  AP10c's toll T2 —, +`Range` — `lift_range`, `insert_time` and
  `close_gap`, spliced back after `audioTools` by
  `rangeTools(ticks:trackDescription:)`, a pure move out of `+Clips`,
  #602's toll —, +`Declarations`)
  — the catalog, spliced in ORDER (`+Actions`' rows are appended to
  `+Clips`' array last) (`recording_probe.py` reads the last eleven
  names). **A tool is built one of two ways**: `tool`, which declares its own
  schema, or `opTool`, which declares PROSE and prints the argument STRUCTURE
  from the core's published table (`Self.opSchemas` over `rc_op_schemas`).
  **Every one of the seventy op tools is `opTool`'s** and carries no
  `"type"`, no `"enum"` and no hand-written required list; `tool`'s remaining
  callers are the forty-two APP-STATE tools, which have no op behind them
  and so nothing to read from the table — the eleven of the Projects group,
  `AgentCatalog+Audio.swift`'s five composites and
  `AgentCatalog+Captions.swift`'s four, spliced back at the two points they
  left, the five other file tools (`AgentCatalog+Files.swift`'s `import_media` and `consolidate_media`, `AgentCatalog+Recording.swift`'s `record_screen`, and `AgentCatalog+Render.swift`'s `render_frame`, `export`, `export_status` and `cancel_export`, spliced back where they left), and
  `AgentCatalog+Graphics.swift`'s thirteen, after its two `opTool` rows.
  `set_text`'s clause for `case`, `words` and `word_style` is
  `AgentServer.textWordsClause` in `AgentCatalog+Captions.swift` (a pure move
  out of `+Clips`), where the three looks' keys are taught. `opTool`
  goes THROUGH `tool`, so `project` and `scope` are injected by one piece of
  code either way. `AgentCatalog+Declarations.swift` is the one list of places
  a tool deliberately takes more or less than its op does — a bare-string
  body, a boolean's string spellings, a null that MEANS something, a range the
  core clamps to rather than refusing, a default taken from app state, a list
  the tool will not take empty — each row carrying the op, the argument, what
  the app adds and why, and the schema DECLARES it. A new row is a decision
  with a reason, like an entry in `opsWithoutTools`; a leniency the tools have
  never declared is not a row until someone decides to OFFER it, because a
  schema narrower than what is accepted costs a caller nothing where a wider
  one is a promise the app breaks. A `.filledByTheApp` row takes an argument
  OUT of the tool entirely — `declaredInput` omits it from `properties` and
  `required` and the parity check's `expectedArguments` subtracts it — for an
  argument only the app can fill: the two graphic ops' `schema` and
  `set_action_end`'s (G-34), read from the module's current revision (G-4),
  which the gate therefore refuses as a stranger. `AgentServer+Parity.swift` is the FIFTH
  part of the startup parity check — the one part that looks INSIDE an op
  tool's schema: its arguments must be the core's own (both directions, the
  envelope's two keys and the declarations list apart), each one must carry a
  description, and a description whose key is no argument is a complaint
  rather than a sentence `opTool` drops in silence. Parts 1 to 3 stay in the
  frozen file with the private dispatch table they read and part 4 in
  `AgentServer+Scope.swift` with the feature it is about; all five assert in
  debug, log `Frame Job: ` in release and start the server either way.
  `AgentServer+Gate.swift` is the CALL-time half of the same contract
  (kpgalligan/framejob#21): one comparison in `dispatch`, for all one hundred and twenty-three
  product tools, of a caller's keys against the schema the tool published, every
  stranger refused by name — the tool, the strangers and the whole of what it
  takes — before the scope or any handler reads a thing. Its map is read once
  from the catalog string `prepareCatalog()` built at launch (spec §11 AI-3),
  which `bindSocket()` then registers. What it cannot see is a
  declared argument no handler reads, which is the optional half of
  `op_argument_proof.py`'s section 3. `target(_:)` resolves the implicit
  document through `NSApp.orderedDocuments`, never `documents.first`, and an
  explicit path through `AgentServer.canonical`. `offMainTools` names the
  handlers that wait for something the main thread must deliver
  (`import_media`, `transcribe`, `record_screen`, `export`,
  `render_graphic`, `open_project`, `sync_audio`, …); the criterion
  is "waits on main" or, for `open_project`, "must not hold main for a
  read" (spec §11 #231), not "touches the disk". `open_project`'s two
  main-thread steps also wait, up to `AgentServer.personOpenWait` (30 s)
  each, for a person's open of the same path that is still in flight, and
  then answer `already_open` or refuse by name; `refuseHeldPath` refuses a
  path being opened (spec §11 #234).
- `AgentServer+Socket.swift` — the agent server's Unix socket, its only
  listener since road map 14's MC4 deleted TCP (MC2, spec §11 MC-1, MC-2,
  MC-6). `socketPlan` is pure: a non-empty `RC_AGENT_SOCKET`, else
  `AppSupport`'s `Agent/agent.sock`. `bindSocket` (the first statement of
  `applicationDidFinishLaunching`) runs `socketRefusal` — the folder made
  through `AppSupport.ensureDirectory`, then a real folder this user owns
  with no group or world bits; a socket at the path that ACCEPTS is left
  alone, one that REFUSES is unlinked, anything else is left alone — then
  `ReelAgentSocket.start` with the prepared catalog and the frozen file's
  `agentToolTrampoline`, and sets `boundSocketPath` (`isRunning` reads it)
  after a bind. It never alerts: one log line, `Frame Job agent socket
  listening at <path>` or `Frame Job agent socket not bound: <reason>`, never
  the `Frame Job: ` prefix. `unbindSocket` (all of `applicationWillTerminate`)
  releases with no join. `mcpHelperURL` is this bundle's own
  `Contents/Helpers/framejob-mcp` and `mcpCommand(helperPath:)` the
  `claude mcp add --scope user framejob -- '<path>'` line Settings' MCP
  pane copies (spec §11 MC-7; each `'` written `'\''`). The mode check, the connect,
  the listening line and `mcpHelperURL` are each one statement that
  `agent_socket_proof.py`'s mutants replace.
- `AgentCatalogSnapshot.swift` — the build's catalog snapshot (road map
  14's MC3, spec §11 MC-4): with `-RCWriteCatalog <path>`, read from the
  ARGUMENT domain only, the launch writes `{"version":…,"tools":…}` — the
  bundle's short version and `AgentServer.shared.preparedCatalog` verbatim —
  atomically to `<path>` and exits before `NSApplicationMain`; a nil catalog
  or a failed write is one stderr line, `framejob catalog snapshot: …`, and
  exit 1. `project.yml`'s "Write Agent Catalog" phase runs the just-built
  binary (ad-hoc signed in place first) this way to put
  `Contents/Resources/agent-catalog.json` in the bundle, which `framejob-mcp`
  lists from while no Frame Job runs; `dist_check.py` D21–D24 check it.
- `AgentLane.swift` · `ObjCException.swift` — every tool call's one door
  (road map 12 A1, spec §11 AI-2, AI-3, AI-5, AI-12): the MCP trampoline's
  `serve` (server thread,
  synchronous) and the assistant session's `submit` (returns at once; one
  completion, on its document's serial queue — one per document with a call
  outstanding, so a pending question holds only its own window, #148). One
  `NSLock` admits one call at a time, which is what keeps `callScope` and
  `callDocument` race-free; it is
  NEVER taken on main, because an `offMainTools` member holding it waits for
  main. A `submit` is refused (a withheld tool) or asked (an ask-first one,
  through the session's hook on main, BEFORE the lock) and then runs inside
  `AgentServer.pinning(document)`; `serve` never pins and never asks.
  `onMainWhenIdle` is `onMain`'s body: off main it waits, retrying every
  20 ms, while any open document `isLiveEditing`, so a call mid-drag lands
  after mouse-up above the gesture's undo step (AI-12, #144); ON main it runs
  in place — a wait there could never end. `pinnedTarget` is
  `targetDocument`'s first statement for a pinned call: the pinned document,
  or a refusal by name when it is closed or `project` names another.
  `prepareAtLaunch()` runs `prepareCatalog()` from `main.swift`, at top level
  before `NSApplicationMain` — `assistant_lane_proof.py`'s L0 reads that line.
  `releasingLock` runs a body with the lock released and relocks in a
  `defer`; its only callers are the two assistant dev tools, which `serve`
  runs under the lock on that thread and which wait for a turn whose own
  `submit` calls need it. `submit` takes a per-call `AgentCallCancel`
  (`cancel:`, nil by default; spec §11 AI-16). A call whose token is cancelled
  when it takes the lock answers `AssistantSession.cancelledResult` and never
  runs. While a submitted call runs, `callCancel` is its token (nil in
  `serve`; written only in `answer`, under the lock, and cleared before the
  unlock); `export` links it to `Exporter.cancel()` and the on-device
  `transcribe` to its `Transcriber.CancelToken`, each through `onCancel`.
  `AgentCallCancel` is NSLock-guarded: `cancel()` is main only and idempotent,
  and runs each handler once, outside the lock; `onCancel` on a token already
  cancelled runs the handler at once, on the caller's thread.
  **An Objective-C exception inside a call fails that call, not the app** (spec
  §11 #525): `route` runs `execute` inside `ObjCException.catching` (the `@try`
  shim `app/Bridging/FrameJobObjCCatch.h`) on the server thread and in the main
  hop, as does `serve`'s main fallback; `onMainWhenIdle` runs its body through
  `ObjCException.shielding` on main (typed throws, so its `rethrows` signature
  stands) and raises a caught exception again on the waiting thread, where
  `route`'s catch answers it; `submit`'s `answer` and `answer`'s question hop are
  wrapped. Each catch sits inside the lock's `defer`; the answer is `<tool> failed
  on an internal exception (<name>: <reason>). Frame Job is still running, but
  part of the call may have happened.` and the log line `framejob agent: <tool>
  raised …`, never the `Frame Job: ` prefix.
- `AssistantToolTable.swift` — spec §11 AI-7's ONE table: withheld
  (`record_screen`; `close_project`; `transcribe` only with
  `engine: "assemblyai"`; every dev tool, from `AgentServer.devToolNames`) and ask-first (`export`,
  `export_captions`, `save_project`, `consolidate_media`, `export_graphic`,
  and `new_project_from_range`, `make_vertical_version`, `new_project`,
  `render_frame` and `render_graphic` only with `path` — `AssistantToolRow.askOnlyWith`,
  after which the question is nil and the lane runs the call unasked,
  CJ-52), a reason on every row; the refusal sentence, the question (main only: the file the call
  will write, through the handler's own destination, and whether something is already
  there — "REPLACES"; nil for a call that can only be refused on its path, AI-21)
  and the assistant's catalog, which drops only an unconditional withheld row.
- `AssistantSession.swift` · `AssistantHelperInput.swift` — one window's
  assistant conversation (road map
  12 A1, spec §11 AI-1, AI-4, AI-5, AI-7), a port of Rasterize's
  `AssistantHelperSession`. `open(document:)` refuses, in order and each in
  its own sentence, a bad `RC_ASSISTANT_BASE_URL`, no key, a catalog not
  prepared at launch (it READS `AgentServer.preparedCatalog` and never
  prepares — AI-3 stays a trap that can fail), and no bundled helper; the
  helper gets exactly `HOME`, `TMPDIR` and `PATH=/usr/bin:/bin`, and the key
  only in the first stdin line, `configure`. Main only; every write goes
  through the one serial `writeQueue` (`HelperInput`, in
  `AssistantHelperInput.swift`, a pure move out of this file (issue batch
  B15), so a write after the close is nothing), `F_SETNOSIGPIPE` on the write
  end. Tool requests run ONE
  at a time through `AgentLane.submit` (never `execute`), results spliced
  verbatim. `send` writes the person's text behind the window's live
  context, `AssistantPrompt.message(text, document:)` (AI-15; the
  transcript keeps the bare text), and sets busy BEFORE its write, so the
  phase reads `busy` the moment it returns true; `turn_started` does not clear
  `cancelRequested`. `updateSettings(_:)` writes `{type: "settings"}` to the
  helper (AI-20); it does nothing once closed, and it ends nothing.
  **Every question is answered exactly once** — Allow/Deny, Stop, `close`,
  the helper's exit, `deinit`, and a hop that reaches a closed, cancelling or
  released session (the `askFirst` closure is `[weak self]` and REPLIES when
  `self` is nil) — because an unanswered one holds its window's queue on the
  lane. `events` is append-only and never holds a `tool_request` or
  the key. `configure` merges `AssistantSpend.configureFields()` (road map
  13 P2) — the one line that changed. Stop also cancels the running call's
  token (`runningCall`, AI-16), so a running `export` or on-device
  `transcribe` stops.
- `AssistantSpend.swift` — what the assistant's responses cost, on the app's
  side (road map 13 P2, spec §11 P-4, P-5). `folder()` is P-5's whole
  decision: `-RCSpendFolder` (the argument domain alone, through
  `AssemblyAIConfiguration.argument`); else `RC_ASSISTANT_BASE_URL` set →
  none; else the one `AppSupport.directory` line. `configureFields()` gives
  `price_cache` (the folder's `anthropic-prices.json`; with the override set
  only beside `-RCPriceFeed`) and `price_feed`. `ledgerLine` turns a `cost`
  event into `spend.jsonl`'s line — `time`, `service`, `model`, a
  whitelisted `usage`, `dollars`, `unknown`, `rows`, `prices`, and
  `partial: true` for a response cut short (spec §11 P-8, `isPartial`: a JSON true
  only), nothing else —
  and `record` creates the folder (`AppSupport.ensureDirectory`, `0700`) and
  appends it with one `write`
  (`O_APPEND|O_CREAT`, 0600), answering a failure sentence. `toolView` is a
  `cost` as a dev tool may show it: `{type, cost: {kind, dollars|cause},
  prices}`, plus `partial: true` for one cut short. `AssistantTurnCost` sums a
  turn's dollars and formats the
  transcript line (`$%.4f`, `under $0.0001`, `unknown (…)`, the table's
  `day` in the local zone) and, summed over a conversation, the tab's Spend
  `figure` ("Nothing yet", "at least …", "unknown …", never $0) with its
  `figureTooltip`. A partial `cost` makes the turn line `Cost: at least $… (a
  response was cut short) · …` and the figure `at least $… · Frame Job's
  estimate` (`lowerBound`), unless a response was unknown, which keeps today's
  words. Road map 13 P4: `record` posts `didRecordNotification`
  (object nil) exactly when it wrote a line; `number` (a JSON number, not a
  boolean) and `instant` (ISO 8601, whole or fractional seconds) are
  internal for the month's fold. **No pricing arithmetic**: the helper
  priced it.
- `AssistantSpendMonth.swift` — Settings' month line (road map 13 P4, spec
  §11 P-4, P-7): `month(containing:)` and `title` ("September 2026 (UTC)")
  in `zone`, `TimeZone.gmt`, spelled once — the ledger's `time` and P-6's
  budget month are UTC, so app and proofs count one month; `fold`, pure, over
  `spend.jsonl` (another `service` skipped; no parse or no readable `time` is
  `unreadable`; a `dollars` that is not a finite non-negative number is
  `unpriced`, never $0); `read`, the fold on `queue` (serial) with the answer
  on main; `amount` (`$%.2f`, `under $0.01`) and `sentence`, the pane's
  words for each `Reading`. It only sums the helper's dollars.
  `spend_ui_proof.py --mutant local-month|unknown-as-zero` edits its
  `TimeZone.gmt` and `summary.unpriced += 1`, each exactly once.
- `AssistantConfiguration.swift` — the assistant's key (spec §11 AI-8), base
  URL (AI-13), model (AI-11) and chat settings. `store()` is AI-13's whole
  decision: `-RCSecretFolder` (read through
  `AssemblyAIConfiguration.argument`, the argument domain alone) → a
  `FileStore` named `anthropic-key`; else `RC_ASSISTANT_BASE_URL` set → an
  EMPTY `MemoryStore`; else the one `AppSupport.directory` line. The store
  first, `ANTHROPIC_API_KEY` second. `model()` is `FrameJobAssistantModel`,
  else `claude-opus-5-5`; no tool reads or writes it. `didChangeNotification`
  (`userInfo[changeKey]` "key", "model" or "settings") is posted by Settings'
  Assistant pane alone. `AssistantChatSettings` is the person's chat settings
  (spec §11 AI-20): `FrameJobAssistantAutoCompact` (absent = on),
  `FrameJobAssistantAutoCompactTokens` (a whole number in 20 000–900 000;
  absent or outside = `defaultCompactTokens`, 300 000, the one such constant,
  AI-9) and `FrameJobAssistantClearToolResults` (absent = off), with `load`,
  `save` and `helperJSON` (null tokens when off); no tool reads or writes
  them. `settingsJSON()` sends `AssistantChatSettings.load(from:)`'s
  `helperJSON` (read there exactly once). In a dev build,
  `-RCDevAssistantAutoCompact <tokens>` from the argument domain replaces the
  threshold, even with compaction off (AI-18 as amended).
- `AssistantPrompt.swift` — the core tools loaded up front (`get_project`,
  `render_frame`, `undo`, `redo`; the lane probe's L6 holds each to the
  assistant's catalog), the system prompt, the search guide, the compaction
  instructions, `searchTopics`, `sharedIdKinds` and `message(_:document:)`
  (road map 12 A3). **The drift rule: every fact in a text is INTERPOLATED
  from the code that decides it or CHECKED against it by `make test`** —
  never "remember to update the prompt". The texts are Swift literals, not
  bundled files, so they can interpolate `ReelTime.perSecond`,
  `AssistantToolTable.rows` (the ask-first and conditional withheld rows)
  and `AssistantLiveContext.tag`, and `assistant_prompt_proof.py --probe`
  (rows F1–F9, in `make test`; F7 also holds `"none"`/`"null"` in double
  quotes and the no-scope word to the block's, F8 each ask-first row's reason
  to a write, F9 the `render_frame` paragraph to `max_width` and "never
  scales", spec §11 PR-25) fails the build's tests when a backticked
  token is not a tool, an argument or a `get_project` key, a withheld tool
  is named, an id kind or the timescale is wrong, `searchTopics` does not
  cover the assistant's catalog but the core tools exactly once, a text
  holds a blank line (the helper joins system and guide with one) or passes
  its length bound. Backticks hold identifiers only; literals go in double
  quotes; no menu path is written by hand. A new tool needs a topic here or
  F4 fails.
- `AssistantLiveContext.swift` — the `<framejob_context>` block each person
  message carries (spec §11 AI-15): the project's name and path, the open
  nest, the playhead in ticks and seconds, the selection ascending, each
  label a key of `get_project`'s answer; `init(document:)` is main only. The
  system prompt names it by `tag`; F7 holds its text to the template.
- `AgentServer+CaptionRetime.swift` — `captionRetime` (planned on
  `effectiveScope`'s container) and `retimingEditResult`, used by
  `set_speed`, `rate_stretch`, `set_action`, `set_action_end` and
  `remove_action`, and the plan `addedActionResult` applies for
  `add_speed_ramp`; their answers gain `captions_retimed` and
  `captions_removed` (spec §11 SR-27).
- `AgentServer+Grading.swift` — the grading tools' handlers: `add_adjustment_clip`
  (spec §11 GR-6), mirroring Insert ▸ Adjustment Clip.
- `AgentServer+CreatorJobs.swift` — road map "creator-jobs"'s dispatch seam
  (spec §11 CJ-8 (d)): `creatorHandlers` and `creatorOffMainTools`, merged
  by the frozen file's `withDevHandlers(withCreatorHandlers(productHandlers))`
  and its `offMainTools` union; a clash keeps the product handler. Its
  tools: `get_media_analysis`, `split_at_shots`, `get_timeline_transcript`,
  `new_project_from_range` (CJ5b) and `retime_range` (CU9a); the catalog
  rows are `analysisTools() + transcriptTools() + derivedTools() +
  retimeTools()`. `switch_layout` joined `creatorOffMainTools` at CO7
  (spec §11 CO-70): it reads the camera's cached person masks off main;
  `switch_by_speaker` at SW8 (spec §11 SW-86): it waits on the faces analysis.
- `AgentServer+DevTools.swift` — the dev tools' seam (road map 11, spec
  §11 V-1/V-2): the handler table, catalog rows and off-main set compiled
  only under `FRAMEJOB_DEV_TOOLS`, which Debug and Release set and
  Distribution does not. The frozen file merges them (`withDevHandlers`, a
  union) and `catalogJSON()` splices the rows in BEFORE the file tools. It
  holds `devToolsMarker`, the string `tools/proof/dist_check.py` requires in
  Release's binary and absent from Distribution's, and absent from each
  bundle's assistant helper (D12, D13); a tool NAME cannot be the
  marker, because an `-O` binary stores a literal of 15 bytes or fewer
  inline. Its tables hold
  `snapshot_ui` (V2a), `perform_menu_item` and `cancel_sheet` (V2b),
  `select_inspector_tab` (V3), `assistant_send` and `assistant_answer`
  (road map 12 A1), `play_preview` (#127, G-36), `graphic_memory` (G-37),
  `loudness_meter` (road map "audio" AP7, AU-77) and `open_link`
  (`AgentServer+GraphicLink.swift`, G-49), and last `demo_prepare`,
  `demo_run` and `demo_status` (`AgentServer+DemoDriver.swift`, road map
  "feature-videos" FV1a; `demo_status` is off main); a dev tool is counted
  apart from the product tools (`tools/proof/dev_tools.py`).
- `AgentServer+DemoDriver.swift` — (dev tools) the demo driver's three
  handlers AND their catalog rows (spec §7.9m, §11 FV-1..FV-12); the rows
  live here, not in an `AgentCatalog+…` file, because
  `docs_site_proof.py` reads every `tool("…")` there as a product tool.
  The tools refuse unless the launch's argument domain has
  `-RCDevDemoDriver YES`.
- The demo driver, `Demo*.swift` — (dev tools, each wholly under the flag;
  ported from Doctored's, spec §7.9m, §11 FV-1..FV-12): a script drives the
  editor's own UI with events posted by `NSApp.postEvent` and logs the
  pointer, clicks, keys and menu choices in host time and global points
  for a Frame Job cursor file. `DemoDriver.swift` the switch, clock,
  `prepare`, `bringForward` (written once; FV-4's measured activation) and
  the open-ahead note; `DemoRun.swift` the run, its 120 Hz timer in the
  common modes, the front check and `later` (run-loop blocks inside
  `inUndoGroupIfRegistered`); `DemoRun+Schedule.swift` one arm per action;
  `DemoRun+Events.swift` posting, presses, `centreModal` and the dialog
  log; `DemoRunPlan.swift` the planned movements and drawn clicks;
  `DemoRunBoard.swift` the lock-guarded board `demo_status` reads off main;
  `DemoDispatchClock.swift` dispatch re-timing and hover delivery (it hands
  each dispatched event to `onDispatch`); `DemoPressState.swift` the app's
  state read when a press is posted and again when it is dispatched, the
  log's `press` and `dispatched`, FV-43;
  `DemoStep.swift` / `DemoStep+Parse.swift` the step vocabulary and its
  parse (an unread key is refused; a plain `panel` save and `choose` are
  refused, FV-9, FV-19, while a save answered ahead is taken; `pick` sets a
  house swatch, the Colors panel never shown, FV-35); `DemoTarget.swift` the target kinds; `DemoKey.swift`
  key codes; `DemoDriverTargets.swift` / `+Controls.swift` the search
  (sheets, panels, then the window) and control geometry;
  `DemoDriverControls.swift` the house controls, read only through three
  string properties by `Mirror` and the pop-up's own `itemPicked:`, and a
  house swatch set through its own press and `NSColorPanel`'s `target` (by
  KVC) and `colorChanged:` (by selector) (FV-6:
  a closure read through `Mirror` is garbage on Swift 6.3.3, so no closure
  is read; `OptionControls.swift` is untouched); `DemoDriverExtensions.swift`
  the five tables (target kinds with the sibling keys each reads,
  conditions, panels, states, and `menuButtons`, the buttons whose menu
  `choose` picks from) the editor targets extend, and nowhere else in
  the core; `DemoDriverMenus.swift` the menu such a button pops
  (`DemoMenuPick`: the posted click, the menu tracked by `NSMenu`'s begin and
  end notifications, the drawn glide to the item, and arrow keys and Return
  posted unlogged and steered from the highlight, FV-40). The editor's targets (FV1b, spec §11 FV-13..FV-21), each
  confirmed by its view's own hit test: `DemoTargets+Timeline.swift` (clip,
  edge, timeline, ruler, playhead, action), `DemoTargets+Inspector.swift`
  (inspector tab and sub-tab, section, `in` scoping),
  `DemoTargets+Viewer.swift` (viewer in canvas coordinates, handle),
  `DemoTargets+Content.swift` (media rows, dragged by drawn moves and landed
  through the pane's own drop, a LUT row refused; transcript words) and
  `DemoTargets+Grade.swift` (wheel, strip, curve, and since FV3h `channel`,
  a Curves channel cell by its title, and `look`, a Look gallery tile by its
  label) and `DemoTargets+TimelineBands.swift` (FV3h: `marker`, a marker's
  flag on the ruler by name or id, checked against the timeline's own hit
  test, or with `field: "name"` the Document tab's name field; `header`, a
  track header's hide, mute, lock, solo or mix switch); spec §11
  FV-48..FV-51. The identifiers they read: `curves.channels`,
  `curves.channel.<raw>`, `doc.marker.<id>.name`. `DemoTargets+Scroll.swift`
  (FV3j, spec §11 FV-58..FV-64): `DemoScrollPlace`, the `DemoScrollKind`
  conformances that let `scroll` bring an off-screen section, label, slider,
  `in`, look or marker name field into view and move the timeline along x,
  and `DemoRowMenu`, `choose` on a media row's own context menu. Dev-only seams
  elsewhere: `InspectorSlider.swift`'s `demoKnob(at:)` and `demoReading()`,
  `ColorWheelControl.demoPuck(at:)`, `WheelStripControl.demoKnob(at:)`,
  `MediaRowView`'s `demoMedia`, `demoName`, `demoDrags`, `demoSelect()` and
  `demoDrop(on:target:)`, `AnalysisLane.isIdle`,
  the open answered ahead at File ▸ Open… (`ProjectDocumentController.beginOpenPanel`)
  and, since FV3j, at `addMediaFiles`, `MediaPaneCommands.relink`,
  `RelinkSheetController.locate` and `addImageBackground(_:)`;
  `EditorViewController.applyStoredPanes()` (cut out of `restorePanesIfNeeded`,
  which `demo_prepare` calls after sizing the window, FV-63);
  `MediaRowView.demoMenu()`; and the
  save answered ahead at `ExportSheetCommit.swift`'s and
  `EditorViewController+SaveFrame.swift`'s panels (each a `land` closure
  constant, so `inventory.py`'s enclosing function stays the pinned one).
  FV1b also gave 27 views accessibility identifiers (`toolbar.*`,
  `timelinebar.*`, `timeline.content`, `timeline.ruler`, `timeline.headers`,
  `viewer.canvas`).
- `AgentServer+PlayPreview.swift` — `play_preview` (dev only, wholly under
  the flag; spec §11 G-36, §7.9c): plays a window's preview forward through
  the transport's own `setRate` and `seek(to:)` (an optional `seek_to` half
  way) on the SERVER thread, and answers the frames expected against those
  composed per key, compose milliseconds and, when asked, each frame's
  digest. `stale_ticks` (with `seek_to`, #329) reports those ticks to
  `GraphicPrefetch.reach` as requests reached after the seek, in the seek's
  own step or, with `stale_armed`, once a frame in the seek's first
  `armFrames` frames was composed (waited for at most `min(2 s, seconds /
  2)`); `stale_reached` answers the ticks reported. `await_start` (#368, spec
  §11 #368) times the play from the playhead's first move, polled every 10 ms
  after `setRate`, and answers `start_seconds` and `playing_from`; a playhead
  that has not moved after `awaitStartLimit` (30 s) is refused, the preview
  paused and the trial ended. Its five argument refusals (`await_start` with
  `seek_to` the fifth) are read before the first hop to main.
  `tools/proof/playback_prefetch_proof.py` drives it, and
  `missing_audio_proof.py`'s P1 its `await_start`.
- `AgentServer+GraphicMemory.swift` — `graphic_memory {pressure?}` (dev
  only, wholly under the flag, off main; spec §11 G-37): the graphic
  rasters' budget, held and kept bytes and their peaks, a pass's
  `ahead_bytes`, `ahead_evicted` and `pass_activity` (G-38), and
  `image_cache_bytes` and `image_cache_limit` (G-39), from
  `GraphicPrefetch.memoryReport`; `pressure` simulates a memory-pressure
  level until the tool sets `normal`. `tools/proof/graphic_memory_proof.py`
  drives it.
- `AgentServer+LoudnessMeter.swift` — `loudness_meter {reset?}` (dev only,
  wholly under the flag, on main; spec §11 AU-77): a window's `LiveLoudness`
  reading — `measuring`, `rate`, the four levels (null where none, `"-inf"`
  for silence), `from_frame`/`to_frame`/`sample_rate`, `resets`,
  `last_reset` — after an optional `manual` reset.
  `tools/proof/audio_ap7_proof.py` drives it beside `play_preview`.
- `PlaybackRebuildLog.swift` — the preview's rebuilds counted and timed (road
  map "creator-jobs" SW0, spec §11 SW-1; dev only, wholly under the flag,
  main thread): one per `Playback` (`rebuildLog`). `started` is called at
  `startRebuild`; `built` at `finishRebuild`'s success arm, AFTER the
  generation guard, so a superseded generation is never an entry; `landed`
  at `seekFinished()`'s landing arm, filling only the last entry's first
  landing. It keeps the last 256 entries; `reset` keeps the starts in
  flight. `heldHop()` is `-RCDevRebuildHold <s>`'s hop (SW-4), installed by
  `Playback.init` only when the default is given.
- `AgentServer+PlaybackRebuilds.swift` — `playback_rebuilds {reset?}` (dev
  only, wholly under the flag, on main; spec §11 SW-1): `{count, rebuilding,
  rebuilds: [{generation, built_ms, landed_ms}]}` in that key order, written
  by hand, times rounded to 0.1 ms. `tools/proof/rebuild_log_proof.py` and
  `creator_spike/angles_spike.py` drive it.
- `CacheLedgerDev.swift` · `AgentServer+CacheLedger.swift` — the cache ledger's dev side
  (dev only, wholly under the flag; spec §11 #552). `CacheLedgerDev`: per cache folder and
  writer, the publishes that found a save in flight (`noteWait`, called by
  `CacheLedger.publish` after it releases its lock), and a one-shot gate (`arm`, `arrive`
  at `publish`'s first line, `saveHold` from `ProjectDocument+CacheSaves.swift`'s dev
  `write` override) that holds a named writer's next publish until a save of that folder
  is inside its `-RCDevSaveHold`. `cache_ledger {gate?, seconds?}`, on main, answers
  `{ok, cache, save_waits, gate}` at once. `tools/proof/save_hold_proof.py` drives it.
- `PlaybackTrial.swift` — `PlaybackTrials`, `play_preview`'s record (dev
  only): `Compositor.serve` reports each finished frame's time, compose
  time and, while a trial asks, a SHA-256 of the destination's pixels;
  `recorded(_:)` copies a running trial's record without ending it.
- `AgentServer+MenuItem.swift` — `perform_menu_item` and `cancel_sheet`
  (road map 11's V2b, dev only, wholly under the flag). It runs a main-menu
  item by path in a NAMED project window's own responder chain, never
  nil-targeted, and works with the app inactive and the window occluded
  (measured, V2b's D rows). It refuses by name an item that is disabled, a
  submenu, `framework`, `modal` or unclassified, and one whose own target does
  not answer its action. It answers after a settle:
  reads 20 ms apart, answered on 5 equal, bounded at 3 s. The answer's
  `sheet_at_return` says whether a sheet was attached when the action
  returned, read in the perform's own hop. `cancel_sheet` closes an attached
  sheet through its own Cancel, and refuses a file panel with no parent window
  in its own words (unreachable as far as known). Both run off main
  (`devOffMainTools`), and every AppKit touch is an `onMain` hop.
- `UIMenu.swift` — the menu tool's main-thread half. It walks the menu's
  leaves and looks up a path, validating each level first because a
  validator may retitle an item, and filling each level by its delegate for
  the named window first (`fillDynamic`: Clip ▸ Look ▸'s LUT rows). It holds the refusal, an ALLOW table where
  a selector with no row is `unclassified`, and the responder walk and
  validation, which never write `isEnabled`. An item's explicit target counts
  only when it answers the action; otherwise the item has no target and is
  disabled, as AppKit greys it, with no fallback to the chain (#133,
  `v2_menu.py` H5). It performs through
  `ProjectDocument.inUndoGroupIfRegistered`: an item's edits are one step
  (M3); an item that registers nothing leaves undo and redo untouched (#167,
  `v2_menu.py` U2); an `NSText` target keeps the eager group except for
  `copy:` and `selectAll:`, which change no text (#176, `v2_menu.py` U3); a
  target whose own `undoManager` is not the document's — the Assistant
  composer, and every field editor, which answers its own
  `NSCellUndoManager` — gets no eager group, and on a `ProjectDocument` runs
  in `inUndoGroupIfRegistered`, so its Cut and Paste leave no empty step and a
  document edit it commits is one step (#184, `menu_undo_probe.py` M1, M2, V1,
  F1).
- `UIMenuTable.swift` — `UIMenu.verdicts`, one row per selector, a mirror of
  `tools/proof/capture_spike/inventory.json` in its order. `v2_menu.py`'s H2
  holds the two together, and H1 holds the inventory to the live menu, so a
  new menu item needs a row in both.
- `UISheet.swift` — the settle fingerprint (the attached sheet, the modal
  window, the visible window numbers) and the Cancel: a file panel is ended
  with `.cancel`, otherwise the Escape button is pressed, otherwise a lone
  button.
- `AgentServer+InspectorTab.swift` — `select_inspector_tab` (road map 11's
  V3, dev only, wholly under the flag). It picks the inspector's tab and the
  Clip tab's sub-tab through `InspectorViewController.select(_:)` and
  `selectClipSubTab(_:)`, the strips' own click paths, so a `snapshot_ui`
  capture is what a click shows. It runs on MAIN, not in `devOffMainTools`.
  With no tab it changes nothing, and answers the tab, the active sub-tab
  and the sub-tabs on offer. `section` scrolls a section into view, and the
  answer's `look_thumbnails_pending` says the gallery is still rendering (GR-7).
  Every refusal leaves the inspector as it was.
- `EditorViewController+Look.swift` — Clip ▸ Look ▸ (the eight, a separator,
  None; a checkmark or a dash; spec §11 GR-7) and its validator arm; the
  dev-only launch default `-RCDevLookGalleryDump <folder>` writes each set of
  thumbnails as PNGs for the proof.
- `VoiceMenu.swift` · `EditorViewController+Voice.swift` — Clip ▸ Voice ▸
  (#390, spec §11 AU-158), the menu half of the Voice Effect section.
  `VoiceMenu` (names no `rc_*`) holds its decisions: `noneTag`, `tag(of:)`
  and `kind(tag:)`, `targets` (the selected clips with sound,
  `InspectorTab.hasAudio`), `ops` (None one `set_audio {voice: null}`; a
  kind one `set_audio` per target through `VoiceProps.choosing`, so each
  clip keeps its own amount) and `state` (on, mixed, off; Look ▸'s rule).
  The extension is `setVoiceEffect` ("Voice Effect", `applyEdit`) and
  `validateVoiceAction`, one line in the frozen file after
  `validateLookAction`. The menu is `AppDelegate+ClipMenus.swift`'s
  `voiceMenu()`: a section header per `VoiceGroup`, its kinds, a separator,
  None.
- `DevAppearance.swift` — `-RCDevAppearance light|dark`, a dev-only launch
  default (road map 11's V3). It sets `NSApp.appearance` from `main.swift`
  before `NSApplicationMain`, so every view is built in that look. A live
  switch leaves colours taken at build time in the launch look, which is why
  `snapshot_ui` refuses `appearance` and names this default instead.
- `DevCaptureScale.swift` — `-RCDevCaptureScale 1|2|3`, a dev-only launch
  default (spec §11 #539): `snapshot_ui` draws its capture at that scale
  whatever the window's screen; the answer's and the dump's `scale` are the
  capture's, `window_facts.scale` the window's.
- `AgentServer+Assistant.swift` — `assistant_send` and `assistant_answer`
  (road map 12 A1, dev only, wholly under the flag). Both run off main
  (`devOffMainTools`): one `onMain` resolves the target, the editor and the
  session and sends, answers or stops; then the wait for "not busy" runs
  INSIDE `AgentLane.releasingLock`, polling the phase every 50 ms, because
  the turn's own calls need the lock. The target is resolved BEFORE the
  release, never inside it, where an assistant call may hold
  `callDocument`. `assistant_answer` never opens a session. The answer is
  the state, the question, the text deltas joined and the other events since
  the call — never the key or the model, each `cost` passed through
  `AssistantSpend.toolView` (road map 13 P2). `assistant_send` without `pane`
  sends through `EditorViewController.assistantSend`, so the transcript gets
  the person's line; with `pane` (road map 12 A2) both tools go through the
  Assistant tab's own controls — the composer (its `string` set, any marked
  text committed first) and a `performClick` on Send,
  Allow's or Deny's `mouseDown` with a synthesized click at its centre, Send
  while it reads Stop — refused by name, changing nothing, when the control
  is not in a window or is hidden. The pane check comes before the session
  opens, and the idle check before the click, so a pane send never clicks
  Stop. `stop_after` (seconds, 0.1…600 and less than `timeout`; on
  `assistant_answer` only with `allow`) presses Stop once inside the wait,
  through `editor.assistantStop()`, when the turn is still busy or asking, and
  the answer carries `stopped_ms` (else null).
- `DevAssistantLaunch.swift` — `-RCDevAssistantSend <text>
  -RCDevAssistantReport <path>`, a dev-only launch default (road map 12 A1),
  both from the argument domain alone: after launch, one turn in an untitled
  project with or without the MCP server, a `get_project` through the lane,
  one atomic JSON report (its events' `cost`s through
  `AssistantSpend.toolView`, road map 13 P2), and the session closed. One key
  alone is one stderr line. Installed from `main.swift` after `DevAppearance.apply()`.
- `AgentServer+Snapshot.swift` — `snapshot_ui` (road map 11's V2a, dev only,
  wholly under the flag). It lists the windows, or captures the editor (whole
  or a region), an attached sheet, Settings, Welcome or the recorder panel through `cacheDisplay`:
  an image block plus JSON and a PNG, with a `<name>.layout.json` beside it.
  It runs OFF main (`devOffMainTools`): the fill renders through
  `Exporter.renderFrameReported`, the settle sleeps between passes, and every
  AppKit touch is an `onMain` hop. A `defer` unstages on every exit. It works
  with the app inactive and its window occluded (measured, V2a's O rows).
  `appearance` is refused, naming `-RCDevAppearance`.
- `UISnapshot.swift` — `snapshot_ui`'s main-thread half. It resolves the
  window (Settings, Welcome and the recorder panel found in `NSApp.windows`
  by controller class, never `.shared`, which would build them) and the regions (the root's `BarView` and the three pane
  containers), holds the window facts and the listing, and stages the fill
  as an `NSImageView` just above
  `playerHost`, under `safeGuides` and `overlay` (V1's W4a). It also runs one
  `cacheDisplay` pass. `kind(of:)` and `row(_:)` are internal, not private,
  because the menu tool's result rows use them.
- `UISnapshotLayout.swift` — the layout dump. A pre-order walk over non-hidden
  views and three rules, each with a 0.5 pt tolerance: ambiguous;
  outside_superview, measured on the view's ALIGNMENT rect
  (`alignmentRect(forFrame:)`), so a label pinned flush is clean, except under
  an `NSClipView` or at zero area (the frame's); truncated,
  except when wrapping. Problems on `_NS…` views go to `private_problems`. A
  secure field's text is never written, nor a field editor's; an ordinary text
  view's text is. Each view's record carries its `tooltip` too (first 200
  characters, `null` for none and always for a secure field). A view that `is UISnapshotParts` adds one `UISnapshotPart`
  record per part it names (id, text, rect), after its own record and before
  its subviews, never a problem (the Assistant tab's transcript, spec §11
  AI-17). It is pure over an `NSView` tree, so
  `tools/proof/v2_layout_probe.swift` calls it.
- `OptionDisplayControl+Snapshot.swift` — (dev tools) a read-out's text as an
  `option.display` part in `snapshot_ui`'s layout dump.
- `AgentServer+Arguments.swift` — the shared argument vocabulary
  (`intArg`, `intsArg`, `timeArg`, `rangesArg`, `optionalTracksArg` —
  `lift_range`'s `tracks`, track ids modelled on `optionalClipsArg`, an
  empty list refused by name —,
  `rawPatchArg`, `enumArg` /
  `requiredEnumArg` — the one reader of a string-valued enum, with its
  `label` and `folding` — …), each refusing a
  value it cannot read BY NAME, and ONLY what the core cannot know: target
  and scope, an id checked against the container it names, a time on the
  document's frame grid, and the in-band refusal. A whole number is read
  EXACTLY: `3.0` is 3 and `3.7` is refused, never truncated (`whole`).
  `fpsPair` reads a rate's two terms, each through `rateTerm` and each
  refused by its own path (`fps[0]`, `descriptor.fps[1]`), for the two
  callers that spell a `[numerator, denominator]` pair — `fpsArg`
  (`AgentServer+Tracks.swift`) and `mediaDescriptor`
  (`AgentServer+Media.swift`).
  **`rawPatchArg` is the
  door every op that takes a caller-authored object goes through**: it reads
  nothing about the value and hands the object to the core, which is the one
  validator of what a patch may carry and names the dotted path and the
  value in every refusal (`core/src/patch.rs`). Its one refusal is the
  ABSENT argument, a mistake about the CALL. A colour-only ARGUMENT
  (`set_canvas`'s background, `add_background`'s colour) goes the same way,
  straight off the call: a colour is four numbers each 0–1 and nothing on
  this side fills in an alpha or clamps a component. **There is no decoder
  for a caller's object in this file and a new door does not add one** (the
  rule under Rules; what was deleted and what it measured,
  `archive/roadmap-7.md` §2–§3).

**Shared chrome.** `Theme.swift` (`DS` tokens, including the three track
heights S/M/L per kind and `DS.tips`, the Contribute button's green, TIP-6), `Controls.swift`, `OptionControls.swift`,
`Sheets.swift`, `EditorChrome.swift` (`BarView`), `FileDropView.swift`
(Finder drops + the first responder the bare-key map needs) — copied from
Rasterize; keep them in sync rather than forking. `Sheets.swift`'s section
under `// MARK: - Frame Job's own pieces (not in Rasterize's copy)` is
Frame Job's alone (#359): add there, and leave the copied functions' bodies
as Rasterize has them. `BrandMark.swift` is
Frame Job's own: the mark of `designs/frame-job/frame-job-icon.svg` without
its tile (spec §11 NM-11), and `BrandLockupView`, Welcome's masthead: the mark
over the product wordmark (NM-16). `ProductWordmark.swift` is the wordmark
(`WordmarkArtwork`, its paths parsed from absolute M/L/C/Z data, nonzero;
`ProductWordmarkView`, sized by a font size, its baseline reported, read by
VoiceOver once as static text); `ProductWordmark+FrameJob.swift` is Frame
Job's path data, compiled in from
`designs/design_handoff_app_brand/frame-job-wordmark.json` rather than a
resource so the harness and the probes draw it too, and
`tools/proof/wordmark_proof.py` D1 holds the two equal.
`Controls.swift`'s `BlockSlider` is the timeline's zoom slider. Four known
divergences, each recorded: `makeButtonRow` gives its `leading` views
compression resistance `.defaultLow`, so a footnote gives way before a button
(#141); `OptionFieldControl.finishEditing` returns first
responder to `window.contentView` (#60) where Rasterize's copy keeps
`makeFirstResponder(nil)`; every `updateTrackingAreas` in `Controls.swift` and
`OptionControls.swift` removes only the view's own areas (`area.owner ===
self`), where Rasterize's removes them all and the tooltip with them (spec §11
SH-4; kpgalligan/rasterize#335); and
`BlockSliderCell.drawBar` dims through the context's alpha rather than
`withAlphaComponent`, the one deliberate fork (SH-2) — Rasterize's spelling
paints the translucent `DS.border` track opaque in the knob's own ink.

## Rules

**Placement.** New feature = small model/value file + VC extension file +
gesture session struct (`ClipDragSession`, `TrimSession`, `CanvasSession` are
the template): one stored property on the view, logic in the feature's file.
Closures assigned in `loadView` are one-line forwards to named methods — no
business logic in closure bodies. New files are capped at 400 lines; a file
at the ~600-line cap gives something up first, as a pure move landed alone.

**Undo and dirty tracking.** All document mutation flows through
`ProjectDocument`'s entry points — `applyEdit`, `applyEdit(_:_:amending:)`
and the `beginLiveEdit`/`updateLiveEdit`/`endLiveEdit` trio for gestures.
`registerUndo` appears nowhere outside `ProjectDocument`. It overrides
`updateChangeCount` to drop AppKit's automatic counting; the entry points
count deterministically via `countEditChange()`. **Pitfall:** undo
registrations outside an AppKit event (agent edits, async callbacks) land in
the implicit event group AppKit never closes, silently merging edits into one
undo step; any off-event path goes through
`ProjectDocument.performGroupedEdit`. It opens its explicit group only for an
`.applied` answer (`commitEdit`, shared with `applyEdit`), so an identity, a
refusal or an error leaves the stack — redo included — untouched (#59).
`endLiveEdit(_:cancelled: true)` is the cancel path (Esc during a canvas
drag, `PreviewCanvasView.onLiveCancel`): it puts the `beginLiveEdit` snapshot
back and registers nothing, with no change count.
**Do not "flush" the manager to grouping level zero** to close that group: the
undo checkpoint `NSDocument` posts inside every save then raises, the
exception is swallowed inside the file coordinator, and ⌘S and `save_project`
hang for good.

**A refusal is the CORE's sentence, and nothing on this side writes one.**
An op answers `.applied`, `.identity` or `.refused` (`ReelEdit.swift`); a
person hears a beep for both non-applied arms and, for a refusal, reads the
core's sentence verbatim after "Refused: " at the inspector's foot (spec
§11 CI-10), and an agent hears
`<Action> made no change: the project is already in that state.` or
`<Action> was refused at <op>: <the rule's own sentence>`, written once in
`AgentServer.performGroupedEdit`. **No handler applies an op to see what
would happen and then writes its own reason**, and none re-derives a rule's
arithmetic to predict one. Spec §11's **D2-1** is the line: a check that
predicts a RULE goes, a check that names the CALL stays — an argument a
handler cannot read or was not given (`AgentServer+Arguments.swift`), or a
composite's own reading, like `normalize_clip` with nothing it could
MEASURE. Prose that TEACHES a rule before the call belongs in a tool
description; prose that explains a refusal after it is the core's to write.

**Two callers swallow a refusal on purpose.** `ReelProject.scoped(_:)` drops
the core's message because every caller is a VIEW asking about view state
`clampViewState` has already cleared, so a nil is a race with an undo and
not a failure to report. `ProjectDocument.updateLiveEdit` puts the gesture's
first project back on an `.identity`, since that says the drag is where it
began (spec §11 #722; not for a `rate_stretch` past the speed range,
`ReelOp.overreaches`), and swallows a refusal and a throw because a refused tick is NORMAL mid-drag — the edge
is past a neighbour for a moment — and recovers on the next one with the
last good frame still on screen, where a drag that spoke would interrupt the
gesture to say what the person is already fixing with the mouse;
`endLiveEdit` then registers no step at all. Neither is a gap to be closed
(kpgalligan/framejob#8's eighth decision).

**Lenient decoding is for what the CORE wrote; nothing a caller wrote is
decoded through it.** `ProjectSnapshot`/`MotionProps`' `lenient` and
`nullable` exist so a project, plan, recipe or export setting a NEWER build
wrote still opens — a misspelt kind becomes the first case, an unreadable
value a default or a clear. Run over an agent's own object that same
leniency is a silent correction, so a caller-authored object (a patch, a
colour, a region, a new clip's text or shape) goes to the core unread
through `rawPatchArg` and the RAW factory beside its typed one, and the core
names the dotted path and the value it refused. A scalar enum ARGUMENT
parsed by name is not this (`enumArg` for `add_zoom_action`'s `fit` or an
action's `curve`, `set_transition`'s `kind`): what the rule forbids is decoding a caller's
object through a lenient type, and the ONE caller-authored object the app
still reads by hand is `add_media`'s descriptor, which is a media row rather
than a patch and has no op of its own to be refused by
(`AgentServer+Media.swift`'s `mediaDescriptor`, named here so it is an
exception on purpose). The hand checks this rule replaced were deleted
rather than moved, so a new door that wants one is a door that has not been
read; the spec says the same in §7.9, and what went and what it measured is
`archive/roadmap-7.md` §2–§3.

**Agent parity.** Every user-visible EDIT gets an MCP mirror: a handler, a
catalog entry declaring `scope`, and a comment naming the UI path. Handlers
follow the canonical shape: `target(a)` → validate ids → `performGroupedEdit`
→ `jsonResult`; failures throw `ToolError` and return in-band
(`isError: true`). View state and preferences are the one exemption, and it
is a decision: Preview Quality, the preview window, Show Ungraded and the
Scopes panel and its slot picks and zooms (spec §11 GR-4, GR-5, GR-10, GR-31;
`render_frame {ungraded, waveform, parade, vectorscope, vectorscope_zoom,
histogram}` is the capability), the export queue, the
Media tab's search and sort, the Transcript tab's Find (spec §11 TX-37,
TX-43) and Edit ▸ Find… on the Media tab (TX-45), the
Assistant tab (view state; the dev tool
`select_inspector_tab` shows it in a Release build, and the assistant's own
calls already are tool calls) and Settings' Assistant pane (the key, the model
and the chat settings are the person's, spec §11 AI-8, AI-11, AI-20) and
Settings' MCP pane (copies a line, edits nothing, MC-7) and Settings'
Playback pane (Background render, the person's setting, spec §11 G-38) get no
mirror, because they edit no project and `set_selection` / `export` already are the capability.
Opening System Settings at a grant's pane (the recorder panel) is no edit
and gets no mirror; `record_screen` refuses by name instead (spec §11
recording).

**State flow.** Views → VC through `on*` closures (`[weak self]`); document →
observers via `.projectDocumentDidChange` with `userInfo["isLive"]` — live
gestures pass `isLive: true` and observers skip expensive reloads
mid-gesture. VC → views is direct property assignment.

**Tracking areas.** `updateTrackingAreas` removes only the view's OWN areas —
`for area in trackingAreas where area.owner === self` — never
`trackingAreas.forEach(removeTrackingArea)`: tooltips are tracking areas owned
by `NSToolTipManager`, and nothing reinstalls one that is removed.

**Popups.** A popup built from model objects carries the object in
`representedObject` and is read from `selectedItem`, never by index, and its
rows are `NSMenuItem`s: `addItem(withTitle:)` REMOVES an existing row with the
same title. `menu.autoenablesItems = false` comes before disabling a row. An
`OptionPopupControl` over model values takes them through the typed init
(`OptionControls+Choices.swift`: `choices:` of title and value, `read` and
`write` in values), not the index init with a hand-kept array beside it.

**Hygiene.** No storyboards/xibs. No `!` force-unwraps, `as!`, or `try!`;
implicitly-unwrapped optionals only for post-`loadView` view refs. Every
non-NSCoder class: `@available(*, unavailable) required init?(coder:)
{ fatalError("<Type> does not support NSCoder") }`. `[weak self]` in retained
closures, never `unowned` (the one deliberate strong hold:
`ScreenRecorder+CameraPrepare.swift`'s prepared start completion keeps its
`PreparedCamera`, so a start that comes first can join it). Main-thread AppKit. **`async`/`await` is allowed
only inside `MediaImporter.swift`** (AVFoundation's loading API is
async-only) **and `SpeechEngine.swift`** (spec §11 W-8: `SpeechAnalyzer`
is async-only; every caller gets a synchronous wrapper or a main-queue
completion, and `Task.detached`, never `Task {}`). Nothing else earns the
exception by asking — screen recording has a complete callback API and
uses it. **`import Synchronization` is allowed only inside `LevelMeter.swift`**,
whose `publish` runs on the audio render thread where a lock invites priority
inversion and `main.async` allocates; every other cross-thread value is an
`NSLock`, the cache ledger's `NSCondition`, the prefetch's `NSCondition`, or
a main hop. `DispatchQueue`
only at the documented seams: the
compositor's render queue, the composition rebuild, import, the cache lane's
queue (`MediaImporter.CacheLane`, spec §11 #367), the import reads queue
(`MediaImporter.readQueue`, #369), the export
progress timer, the AV1 encode queue (`ExportEncodePump`'s
`com.kgalligan.framejob.export.encode`, with its `DispatchSemaphore(3)` between the
video pump and the encoder, spec §11 CX-12), the WebM writer's two pump queues
(`com.kgalligan.framejob.export.webm.video` and `.audio`, CX-15), the stems builds
(`ExportStemsPipeline`'s `com.kgalligan.framejob.export.stems`, spec §11 AU-108),
`Transcriber`'s serial queue, `CloudTranscriber`'s serial
queue and the AssemblyAI client's delegate `OperationQueue` (spec §11's
R6-7), the transcribe sheet's Download row's KVO main hop
(`DispatchQueue.main.async` from `Progress`'s `fractionCompleted`
observation), `FFmpegRewrap`'s serial queue, the container rewrap's per-input writer
queues (`ContainerRewrapWriter.swift`), the one-frame render
queues (`eyedropperQueue`, `frameGrabQueue`, `LookGallery.queue` — a fourth one-frame render joins
this entry rather than growing the list), the scrub audio queue (`ScrubAudio`'s
`com.kgalligan.framejob.scrub-audio`, spec §11 AU-130), `ScreenRecorder.shareableContent`'s
global hop, `GraphicStore`'s serial queue (its file-system sources'
handlers, the coalesced pass and the outbox; main publishes through
`drain()` and never waits on it but by `queue.sync`), the cache's main
hop, the alert queue's main hop (`ProjectDocument+Alerts.swift`), the agent lane's per-document serial queues (`AgentLane.swift`), the
assistant session's write queue (`AssistantSession.swift`), the alpha rows'
straightening and the 8-bit rounding (`ExportStraightAlpha.swift`,
`ExportStraightAlphaHalf.swift`, `DispatchQueue.concurrentPerform` over rows,
inside the video pump), and the spend-month
queue (`AssistantSpendMonth.queue`, Settings' ledger fold, answered by a
main hop), the waveform tap's main hop (`WaveformTaps.finished` →
`DispatchQueue.main.async`, from Metal's completion thread), the camera
recorder's two (`CameraCapture.sessionQueue` — one static queue shared by
every capture — for the configuration lock, `startRunning`, `stopRunning`
and the unlock; `CameraCapture.sampleQueue`, the data output's delegate queue
and the only place the armed writer and the warm-up are touched), the screen
frame watch's sample handler queue (`ScreenFrameWatch.queue`, the `.screen`
output's, with everything it shares with main under its `lock`; CAM-9), and — not a
queue but a seam all the same — the graphic
prefetch's worker `Thread`s (`GraphicPrefetch.swift`, G-26, G-36), and the
graphic browser's preview player — one `Thread` per player
(`GraphicPreviewPlayer.swift`, G-45) and its `DispatchQueue.main.async`
frame hop, and the browser's export `Thread`
(`com.kgalligan.framejob.graphic-export`, G-46), and the one-frame read's
`Thread` (`com.kgalligan.framejob.frame-read`, `DeepStillFrame.swift`, spec
§11 #685), which owns its reader and alone cancels it. Beyond the camera's
two and the frame watch's, the recorder adds NO queue of its own:
framework callbacks are stamped where they land and hopped to main. Colors,
fonts and metrics come from `DS` tokens; shared controls go in
`Controls.swift`. **A refusal and an identity both beep** (`NSSound.beep()`)
and neither makes an undo step — that is what makes a person's experience of
the two alike, and it is deliberate (spec §5.5); a refusal ALSO shows its
sentence at the inspector's foot (CI-10), the one difference a person
sees; a measured press (Normalize, Enhance Voice, Match Audio) also says
there which clip it left away from the target or skipped, on an identity
too (AU-169); only invalid input throws, and errors never crash.
4-space indent, ~100 columns.

**`make typecheck` is authoritative for TYPE errors, and only those.** It
stops before SILGen, so `closure captures 'x' before it is declared` and its
kin never appear; declare captured copies at the TOP of their scope, and
prove a build with `make app-debug`, and Release with `make app` at the gate.

**Debug and Release.** The loop and mutant tiers build and drive a Debug app
(spec §11 V-4, V-5); the gate builds Release and the run a phase records is on
Release. (a) The 18 `assert`/`assertionFailure` sites are live in Debug: a trap
is a defect to fix, never an assert to delete or a reason to switch
configuration. (b) Debug is unoptimised: a proof that measures time or
throughput is `release_only`, as is one that needs a TCC grant. (c) A failure
only Release shows is found by the recorded run and fixed in that phase.
