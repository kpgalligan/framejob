# core/CLAUDE.md — Rust core rules

Applies to everything under `core/`. Build commands and the FFI three-file
lockstep are in the root `CLAUDE.md`; the full design is
`designs/spec/` (§5 the schemas, §6 the op table, §7 the architecture,
§7.10 this module map in the spec's words; its `README.md` is the index). The long form of
each entry below — why the seam fell where it did — is
`designs/adr/core-file-history.md` (the full history of every cut, with its
line counts, is archived; see its "Original" line); this file is what
governs a module now.

## Module map

- `lib.rs` — module declarations and re-exports only. No implementation code.
- `model.rs` — the spec §5.2 SHAPE: the project, its clips, sources,
  actions, markers and nests (a track is `model_track.rs` and the media
  types `model_media.rs`, both re-exported), with
  the serde defaults that say what an absent key means. The struct field
  names ARE the JSON keys. Nothing else lives here but `CanvasOutput`
  (`Canvas.output`, `sdr` or `hlg`, written only when `hlg`, format 23, spec
  §11 HD-2).
- `model_canvas.rs` — `CanvasBlending` (`Canvas.blending`, `encoded` or
  `linear`, written only when `linear`, format 24, spec §11 GR-18, HD-16),
  re-exported by `model.rs`; the recipe canvas carries it only when linear.
- `model_track.rs` — a track (`Track`, spec §5.2's `tracks[]` and a nest's),
  moved out of `model.rs` whole (road map "audio" AP10's toll T1) and
  re-exported by it; the track vocabulary's new keys land here: format 35's
  `volume` (0…`TRACK_VOLUME_MAX`, 4, written only when not 1) and `pan`
  (−1…1, written only when not 0), spec §11 AU-102, and format 36's
  `compressor` and `limiter` (the clip's `model_audio.rs` types, after `pan`,
  written only when set), spec §11 AU-150.
- `model_media.rs` — the media types (`Media`, `MediaOriginal`, `MediaKind`,
  spec §5.2's `media[]`), moved out of `model.rs` whole (road map
  "creator-jobs" CJ0b's toll T2) and re-exported by it, so every
  `crate::model::Media*` path holds; a media record's new keys land here.
- `model_props.rs` — the schema's VOCABULARY: the per-clip property types
  (`VideoProps`, `Crop`, `Shadow`, `ColorAdjust`, `Chroma`, `Filter`,
  `Reflection`, `BlendMode`) and their defaults (the audio group's are
  `model_audio.rs`'s), re-exported whole by `model.rs` so every
  `crate::model::X` path holds. **`BlendMode`'s, `ObscureKind`'s and
  `TrackMatte`'s declaration ORDER are shader discriminants** (`ProjectSnapshot.swift` and
  `TrackMatte.swift` derive the code from the case index, `Compositor.metal`
  compares against the same integers): append,
  never reorder. `Normal` is 0 with no `+1`, so a zeroed uniform block, an
  older recipe and a file with no `blend` key all render source-over.
- `model_audio.rs` — the audio vocabulary: `AudioProps`, `Compressor`,
  `Limiter` (format 30, spec §11 AU-21, written only when set) and `Duck`
  (with format 29's `DuckMode`, `pre_roll`, `hold` and `DUCK_SPEECH_PAD`)
  and `FadeShape` (`fade_in_shape` / `fade_out_shape`, and
  `Transition.audio_shape`), and their defaults, every format-29 key
  written only when not its default, and `AudioProps.isolation` (format
  31, spec §11 AU-50, 0…1, written only when not 0), and format 32's
  `Equalizer` (seven named slots — `HighPass`, `LowShelf`, `EqBand` × 3,
  `HighShelf`, `LowPass` — and `bypass`), `Hum` and `AudioChannels` (spec §11
  AU-31, AU-33, AU-34, each written only when set, `channels` only when not
  `both`), and format 33's `Gate` and `DeEsser` (`audio.gate`,
  `audio.de_esser`, spec §11 AU-43, AU-45, after `channels`, each written only
  when set), and format 34's `Voice` (`audio.voice`, spec §11 AU-140, after
  `de_esser`, written only when set: a `VoiceKind` with no default, an
  `amount` defaulting to `VOICE_DEFAULT_AMOUNT`, an optional `pitch`; its
  ranges in `props_check.rs`, its clamp in `actions_clamp.rs`, the chains
  Swift's), and format 37's `Leveller` (`audio.leveller`, spec §11 AU-66:
  `target_db`, `max_up_db`, `max_down_db`, `response`, after `voice`, written
  only when set; its bounds `audio_dynamics.rs`'s); the FIELD `Clip.audio`
  stays in `model.rs`. Re-exported through
  `model_props.rs`; a pure move out of it (road map "audio" AP0), so the audio
  group's new keys land here.
- `audio_eq.rs` — the EQ's and the hum notch's bounds (format 32, spec §11
  AU-31, AU-33, AU-37): `check_eq` / `check_hum`, run by `props_check.rs`'s
  `check_audio` and refusing in the key's own sentence (`audio.eq.<slot>.frequency
  must be between 20 and 20000, not 5`, a slope that is not 12 or 24, mains not
  50 or 60), and `clamp_eq` / `clamp_hum`, run by `actions_clamp.rs`'s
  `clamp_audio` on an action's end. No sample work; the stage is Swift's.
- `audio_dynamics.rs` — the gate's, the de-esser's and the leveller's bounds
  (format 33, spec §11 AU-43, AU-45, AU-46; format 37, AU-66): `check_gate` /
  `check_de_esser` / `check_leveller`, run by
  `props_check.rs`'s `check_audio` and refusing in the key's own sentence
  (`audio.gate.ratio must be between 1 and 20, not 21`; times through
  `props_check.rs`'s `ticks_in_range`), `check_compressor` /
  `check_limiter` (under a prefix: `audio.` for the clip's, run by
  `check_audio`, and the track's own key for `track_dynamics.rs`, spec §11
  AU-150), and `clamp_gate` / `clamp_de_esser` / `clamp_leveller`
  (each field to its range, NaN to its default), run by `actions_clamp.rs`'s
  `clamp_audio` on an action's end. No sample work; the stages are Swift's.
- `model_text.rs` · `model_shape.rs` · `model_regions.rs` · `model_motion.rs`
  — the text, shape, region and motion vocabularies, each re-exported through
  `model_props.rs`. Text and shape are the two sources the model only
  DESCRIBES and the platform draws and measures: nothing in either file is
  ever a measured size. Regions (`Spotlight`, `ObscureRegion`, `SpotShape`,
  `MAX_OBSCURE`) share one coordinate frame — the centre as an offset in
  SOURCE pixels from the centre of the layer's WHOLE picture (format 48,
  spec §11 #827), so no crop moves one; the recipe carries it as stored and
  Swift's `LayerUniforms` takes the crop's shift off for the shader. The
  one load-bearing declaration order in these four is `ObscureKind`'s
  (`model_regions.rs`), a shader discriminant like `BlendMode`'s above;
  elsewhere only the JSON spelling of every variant is, so a rename needs a migration step. The enums are closed:
  there is no neutral kind to fall back to.
- `model_words.rs` — the word-caption vocabulary (format version 9, road
  map 8's W1b): `TextCase`, `Word`, `WordMode`, `ActivePill` and
  `WordStyle` (whose `template()` is what `patch.rs`'s text template walks
  against), re-exported through `model_props.rs`; the FIELDS (`case`,
  `words`, `word_style`) close `TextProps`. Format version 12 (spec §11
  W-12) added three looks as KEYS, each off by default: `ActivePill.glide`,
  `WordStyle.active_fill` and `WordStyle.pause_dim` (0–1, range-checked in
  `props_check.rs`); `Word.end` is read by the recipe since then, not only
  by the pager. It also holds the two facts
  every writer of `text.words` shares, both `pub(crate)` and so named
  directly by their callers (a glob re-export cannot widen them):
  `token_count`, THE token rule (`split_whitespace` — the core is the one
  counter, spec §11 W-2), and `rebase_words`, the one saturating
  subtraction `trim_start`, `roll`, `add_transition`'s handle form and
  `split`'s second half make (W-3). Word times are clip-time POSITIONS: a
  negative start is legal, equal starts are legal, and `snap_animation`
  puts them on the grid after `check_text` has named what the caller sent.
- `model_graphic.rs` — the graphic vocabulary (format version 10, road
  map 10): `GraphicProps` (`name`, `width`, `height`, `in`, `length`,
  `props`) and `GRAPHIC_MIN_SIDE` / `GRAPHIC_MAX_SIDE` and the schema limits
  `GRAPHIC_MAX_PROPS` / `GRAPHIC_MAX_OPTIONS` / `GRAPHIC_MAX_STRING` /
  `GRAPHIC_TYPES` (`GRAPHIC_MAX_SIDE` restates the engine's `MAX_SIDE` and the
  header's `RC_GRAPHIC_MAX_SIDE`, and each other `GRAPHIC_<X>` the engine's
  `<X>`; `tests/graphic_ffi.rs`'s
  `one_max_side_in_the_engine_the_core_and_the_header` and its four
  `one_…_in_the_engine_and_the_core` tests pin them),
  re-exported through `model_props.rs`; the FIELD `Clip.graphic` stays in
  `model.rs`. And the `pub(crate)` checks every writer shares: `check_name`
  (G-3's `^[a-z0-9][a-z0-9-]{0,62}$`, its clause `NAME_RULE` shared with
  `validate`), `check_side`, `check_schema` (the engine's sentences, COPIED —
  no module of the model may name the crate, G-2; a non-boolean `animate`
  on an entry is refused, G-41), `check_props` (by dotted
  path against the schema the op carries, shape only without one; a `null`
  is a removal and is never checked), `check_typed` (one value against its
  entry, answered normalised; `edit_action_graphic.rs` calls it under
  `graphic.props.<key>`), `check_count` (on the map about to be
  STORED). **A props map is changed only by `insert` and
  `shift_remove`**: under `preserve_order`, `Map::remove` is `swap_remove`,
  and `Project ==` cannot see the reorder.
- `model_filter.rs` — a `video.filters` entry as JSON (format 49, spec §11
  WF-16): `Filter`'s hand-written serde (the seven's `{kind, amount}`; a written
  filter's `{kind: "custom", filter, settings}`, `Filter` and `FilterKind`
  staying in `model_props.rs`), **`float_spelled`, the one rule that every
  number in `settings` is written as a float**, run as an entry is read, as it
  is completed and on an end's patch; `check_filter_shape` (`check_video`'s and,
  through `check_stored_filters`, `validate`'s, nests included; never an
  action's end), and the patch walk's `template_entry` and `check_entry_keys`.
  Its four `FILTER_*` limits restate the `filter` crate's
  (`filter_ffi.rs` holds them equal, G-2). A `settings` map is changed by
  `insert` and `shift_remove` only.
- `model_look.rs` — the look vocabulary (spec §11 GR-7): `Look {kind, amount}`
  (the FIELD `VideoProps.look`, optional, written only when set) and the eight
  built-in looks' definitions as data — Color's four, Light's nine and a split
  tone each — which the recipe's `look` key carries whole, so retuning a look
  is a core change only. `actions.rs` turns a merged look with no valid `kind`
  into `null`, so an action's end can never drop the clip's video group.
  `kind: "lut"` names an imported LUT's media (`media`); `BUILT_IN` is the
  eight. `actions.rs`'s object discriminants (`kind`, `media`) switch at an
  action's end instead of interpolating.
- `model_grade.rs` — tier 2's grading vocabulary (format 16, spec §11 GR-11): `Wheels {lift,
  gamma, gain}`, each a `Wheel {x, y, master}`, the FIELD `VideoProps.wheels` written only when
  not neutral and each key only when not 0; `actions::wheels_json` writes all nine for the
  evaluator, the patch template and the recipe, as `color_json` does tone's. Format 17 (GR-12)
  adds `Curves {master, red, green, blue}`, each an optional list of 2–16 `[x, y]` points
  (`CurvePoint`), the FIELD `VideoProps.curves` written only when not the identity
  (`curve_is_identity`: every y = x, from x 0 to x 1); format 20 (GR-32) adds `hue_hue` and
  `hue_sat` (`[hue, value]` points, 0 ≤ hue < 360) and `CurveDomain` (each channel's identity,
  neutral and value range; `named()` and `named_mut()` give each channel's), a hue curve the
  identity when every value is its neutral; `actions_curves.rs`'s `curves_json` writes all
  six, an absent one as its domain's identity. Format 18 (GR-13) adds `Qualifier {hue,
  saturation, luma, invert}` (`HueRange {center, width, softness}` in degrees, `LevelRange
  {low, high, softness}` 0–1, a range `None` when off), the FIELD `VideoProps.qualifier`,
  written only when not neutral; it acts only on an adjustment clip. Format 21 (GR-35)
  adds `Qualifier.blur` (0…1, written only when above 0, after `invert`) and
  `QUALIFIER_BLUR_MAX`; `is_neutral` counts it, so a blur alone is kept. Re-exported whole
  by `model_props.rs`.
- `cube.rs` — the `.cube` reader (spec §11 GR-8): 3D only, size 2–65, the
  default domain; anything else refused by line and name. `ffi_cube.rs` — the
  four `rc_cube_*` exports. `lut.rs` — a LUT media's rules: placing one is
  refused, removing one clears the looks that name it (the clips stay) and
  the Camera Log of the media it converts, refusing first without
  `with_clips`; paste carries it by path. `Project::check_lut_reference` is
  the one check of a LUT named by media id, keyed by its field
  (`video.look.media`, `color.lut`).
- `cursor_file.rs` — the cursor file, format v1 (road map "creator-jobs" CU1a, spec
  §11 CU-10): its module doc IS the format's specification (the header, the columns
  in integer µs and points × 100, the caps, every refusal's sentence, the parse
  order); `RC_CURSOR_FILE_VERSION` (the header's `#define` held to it by
  `core/tests/cursor_file.rs`), the caps, the types and `CursorFile::parse`, which
  reads the object, `format`, `version` and CU-7's `typed` keys loosely BEFORE the
  strict `deny_unknown_fields` read through `serde_path_to_error`, so a newer file is
  refused by its version and a project by its format. `cursor_file_check.rs` — its
  check (`check`, `check_typed`; a shortcut holds `cmd` or `ctrl`, or `opt` with
  `OPTION_SHORTCUT_KEYS`, CU-60) and the base64 decoder, a module of its own because
  the two together pass the 400-line cap for a new file. `ffi_cursor.rs` —
  `rc_cursor_open` (parse and check; an open is the recorder's read-back, CU-15),
  `rc_cursor_free` and `rc_cursor_query` (road map creator-jobs CU2, spec §11 CU-25).
  `cursor_track.rs` — `CursorTrack`, the handle: the parsed file and its prepared
  paths under a `Mutex` (a `state` holds it only to clone an `Arc`, a poisoned lock
  taken with `into_inner`), ticks ↔ µs through `time.rs`, CU-20's M2 mapping per
  geometry entry (`scale_factor`, not `pixels_per_point`; `to_movie`, the one function), the raw path, idle opacity (CU-22),
  the image in force and ripples (CU-23). `cursor_smooth.rs` — `hold_end`, the one
  hold rule, and `SmoothPath` (pins, RDP, centripetal Catmull–Rom; CU-21).
  `cursor_query.rs` — the request vocabulary (its module doc) and `query`.
  `cursor_query_reads.rs` — its `events` and `path` reads, a pure move out of it (road map
  creator-jobs CU11a's toll); `state` takes `ends` and answers the shutter's two positions (spec
  §11 CU-115).
  `cursor_bursts.rs` — typing stretches and scroll bursts, one run finder. Auto Zoom's
  planner (road map creator-jobs CU7, spec §11 CU-70…CU-75), `plan_zooms` in
  `rc_cursor_query` (one track per clip, and the project): `cursor_zoom.rs` its
  arguments, refusals in CU-75's order, Replace's removals (`is_zoom` only), the bases a
  hold across a cut sets, and the ops (`remove_action`, `set_video`, `add_zoom_action` in
  time order) and answer; `cursor_zoom_run.rs` a run (clips continuing one source on one
  track) — its anchors through S, scroll bursts, barriers, the 10 Hz follow cursor and
  `land` (only given clips, no straddled cut); `cursor_zoom_visits.rs` anchors → visits →
  planned actions in container time, pure. Add Shortcut Overlays' planner (road map
  creator-jobs CU8, spec §11 CU-80…CU-84), `plan_overlays` in `rc_cursor_query` (one track per
  clip, and the project): `cursor_overlays.rs` — its arguments and refusals, the presses through
  `cursor_zoom_run.rs`'s `media_in` and `clip_time`, CU-80's timing in grid frames
  (`min_frames`, D_min(n) = 10n + 25; the same chord merged as "×k"; a different chord more than
  0.5 s late dropped), CU-83's Shortcuts track rule (`TRACK_NAME`; the front-most one in front of
  every given clip's track, unlocked, shown, no matte, free over the span, else a new one at the
  front with `next_id`) and the `add_track` / `add_graphic_clip` ops. Speed Up Typing's
  planner (road map creator-jobs CU9b, spec §11 CU-91, CU-92), `plan_typing` in
  `rc_cursor_query` (one track per clip, and the project): `cursor_typing.rs` — its arguments
  and refusals (rate ×2–×8, shortest 1–30 s, then per clip; reversed refused), each typing
  stretch clamped to the played window through `clip_time`, less every speech span of a media
  clip with sound under it (`speech_in_clip`) and each recorded press's overlay span
  (Shortcuts-track clips, never footage or a still of it (#744), holding it or starting within `MOST_LATE`, else `DEFAULT_DURATION`,
  both `cursor_overlays.rs`'s; presses not filtered by `[from, to)`), every clip's pieces
  united (touching merged) before `shortest` and the 0.3 s margins, `needs_speech` when a
  counted media has no `speech`, and the `retime_range` ops right to left, tried in order on a
  clone (all or nothing). `encode_base64`
  sits beside `decode_base64` in `cursor_file_check.rs`, base64's one home. No file
  I/O, no pixel work: a PNG is checked by its signature.
- `model_cursor.rs` · `cursor_props.rs` · `recipe_cursor.rs` — the cursor in the model and the
  recipe (format 38, road map "creator-jobs" CU3a1, spec §11 CU-30, CU-32, CU-35, CU-39):
  `model_cursor.rs` `MediaCursor` (`media.cursor`, after `speech`, written only when set,
  `in_picture` required) and `CursorProps` (`video.cursor`, after `look`, written only when set,
  every field written, `{}` the defaults) with `CursorStyle`, `CursorClicks` and the `CURSOR_*`
  ranges, re-exported through `model_props.rs`; `cursor_props.rs` `check_cursor` (one line in
  `props_check.rs`'s `check_video`), `clamp_cursor` (one line in `actions_clamp.rs`'s
  `clamp_video`; it never fails, so the video group always decodes), `check_media_cursor`
  (`check_media_fields`' last check) and `with_base_cursor`, the one statement that `smoothing`
  and `hide_idle` are the clip's BASE values — read by `recipe_cursor.rs`, `edit_split.rs`'s
  second half and `freeze_frame`'s still; `recipe_cursor.rs` `Project::layer_cursor`, a layer's
  `cursor` key: `null` unless a media or still clip's media has a cursor not `in_picture` and the
  evaluated props show or ripple, else `{media, at, reversed, smoothing, hide_idle, props}`, `at`
  `freeze_frame`'s source tick in the stream the clip plays.
- `model_cutout.rs` · `cutout_check.rs` — the cutout in the model (format 39, road map
  "creator-jobs" CO2a1, spec §11 CO-20, CO-21, CO-23): `model_cutout.rs` `Cutout`
  (`video.cutout`, after `cursor`, written only when set, every field written, `{}` the
  defaults) with `CutoutSubject` (`person`, and `foreground`, format 41, road map creator-jobs
  CO10a, spec §11 CO-100), `CutoutQuality`, `CutoutBackground` and the `CUTOUT_*` ranges,
  re-exported through `model_props.rs`; `cutout_check.rs` `check_cutout` (one line in
  `props_check.rs`'s `check_video`: edge, feather, then `best` refused), `check_cutout_clip` (one
  line in `edit_props.rs`'s `settle_video`: a media, still or image clip takes one, a text, shape,
  graphic, adjustment or nest clip refused naming what it is, then `foreground` refused on a media
  or still clip in its own sentence, CO-100), `check_behind_subject_clip` (one line in `settle_video` after it:
  `video.behind_subject`, format 40, spec §11 CO-52, refused on an adjustment or nest clip),
  `clamp_cutout` (one line in `actions_clamp.rs`'s `clamp_video`; it
  never fails) and `restore_base_cutout` (through `restore_base_video_keys`, one line in
  `actions.rs`'s `evaluate_clip`, beside motion's restore: the presence, `subject` and `quality`
  the base's). The recipe's `cutout` key
  is `recipe_layer.rs`'s `Project::layer_cutout`: `null` unless a media, still or image clip's media
  is in the project and the evaluated cutout is set, else `{mask: {kind: "media", media, quality},
  background, edge, feather}`, `media` the clip's own source media; an image clip's mask is
  `{kind: "image", media, subject, quality}` (CO-101), drawn uncut until CO10b. `add_blurred_background`'s
  copy drops it. `VideoProps.behind_subject` (format 40, after `cutout`, written only when true)
  is `model_props.rs`'s; the copy drops it too. `cutout_check.rs` also holds hide while
  silent's checks (format 43, spec §11 CO-92): `check_hide_silent`,
  `Project::check_hide_silent_clip` and `restore_base_video_keys` (`video_gate.rs`'s entry).
- `model_stage.rs` · `stage_check.rs` · `stage_camera.rs` · `actions_stage.rs` ·
  `recipe_stage.rs` · `recipe_stage_walk.rs` · `recipe_stage_shutter.rs` ·
  `recipe_stage_outline.rs` · `edit_stage.rs` — Film in 3D (formats
  45–47, road map "stage-3d" ST2, ST3, ST4, ST5, ST6, ST7, spec §11 ST-2…ST-7, ST-12, ST-13, ST-14,
  ST-15). `model_stage.rs` `Stage`
  (`video.stage`, after `hide_silent`, written only when set, every key written, `{}` the
  defaults; format 46's `focus` (`null` or a `StagePoint`), `f_number` and `dof` (`StageDof`)
  after `lens`; format 47's `light` (`StageLight`), `brightness`, `bloom` (`StageBloom`),
  `exposure` and `shoulder` after `dof`, `light` and `bloom` always-present objects) with
  `StagePoint`, the `STAGE_*` ranges (`STAGE_F_NUMBER_*`, `STAGE_FOCUS_MIN_MM`, the focus
  distance's 1 mm floor, and the look's `STAGE_LIGHT_*`, `STAGE_BRIGHTNESS_MAX`,
  `STAGE_BLOOM_THRESHOLD_MAX`, `STAGE_EXPOSURE_MAX`), the card's 320 mm and the sensor's 36 mm,
  `STAGE_DOUBLE_BELOW`, `camera_is_neutral` (exact equality on target, framing, tilt, turn and
  roll; the lens, focus, f-number and method never count) and `is_neutral` (that and brightness
  1, exposure 0, shoulder 0, bloom strength 0; the light and the threshold never count),
  re-exported through `model_props.rs`. `stage_check.rs` `check_stage` (one line in
  `check_video`; the look's ranges and the light's colour through `color_ok`), `clamp_stage`
  (one line in `clamp_video`, NaN to the default, colour channels into 0…1),
  `check_stage_clip` (one line in `settle_video` after `check_behind_subject_clip`: an
  adjustment clip and `behind_subject` either way refused; a nest clip takes it, ST3) and
  `restore_base_stage` (one line in `restore_base_video_keys`: no base stage, no key; an object
  kept, the base's `dof` written into it; anything else the base's whole) and `check_stage_end`
  (one line in `set_action_end` after `check_cutout_end`: an end naming `video.stage.dof` is an
  `Err`); `edit_action_end.rs`'s `not_a_target` refuses `off` naming it, and `patch.rs`'s
  template carries it with a focus point, so the walk reads inside `focus`. `stage_camera.rs`
  is pure: `Camera`, `card_mm`, `focal`, `camera` (ST-2's eye, basis and focus distance — the
  focus point's view depth floored at 1 mm, ST-2's distance itself with none), `aperture` (the
  opening's radius `lens ÷ (2 × f_number)`, exactly 0 when tilt and turn are 0), `outline`
  (the card's corners in container pixels, `None` behind the camera), `project` (one card
  point), `unproject` (ST7: the inverse, a container pixel's ray met with the card's plane, `None`
  unless it heads toward the plane), `card_point` (a flat container pixel's card point), `depth`
  (a point's view depth), `light_direction` (the unit vector toward the light in the card's
  frame) and `light_sigma` (its lobe in radians). `recipe_stage_outline.rs` (ST7, ST-7 as amended
  at ST7) is `level_outline`: a level's card corners through its own camera, then outward place
  by place through each `frame` (`to_canvas`) into the outer container's pixels, onto the outer
  card (`card_point`) and through the outer camera (`project`), last through the outermost
  `frame`; each level read as `level_entry` reads it (`walk_clip`, `films`, `container`), an
  outermost level's answer ST2's bit for bit. `edit_stage.rs` (ST7, ST-15 as amended at ST7) is
  `add_camera_action`: `check_region` (`edit_zoom.rs`'s, `pub(crate)`) and the focus's
  finiteness, the base-stage refusal, the region's centre and the focus un-projected through
  the camera evaluated at the action's start into `target` and `framing` (`share × depth(P) ÷
  (card width × lens ÷ 36)`) and `focus`, card fractions clamped to ±0.5, or back to flat with
  neither; then `add_action`, `set_action` (`DEFAULT_CAMERA_CURVE`, `smooth`) and
  `set_action_end`, one `finish`, as `add_zoom_action`. `actions_stage.rs` (ST4) is a rack focus in the evaluator: `align_focus`
  (one call in `evaluate_clip` beside `align_identity_curves`, after the smooth neighbours' far
  states are built from the unaligned pair: a focus point missing `x` or `y` completed with 0
  on either side, then a `null` or absent focus meeting a point made that side's own `target`)
  and `follow_focus` (each neighbour far state, when the pair holds a point). `recipe_stage_shutter.rs` (ST5, ST-4 and ST-12 as amended at ST5): `Project::films` (a
  clip's evaluated stage when it is off neutral at the instant or, under its shutter, its camera
  at any sub-frame time (the look is the instant's); `None` unevaluated with no base stage — the one answer for the levels and
  `recipe_dissolve.rs`'s routing), `stage_shutter` (the level's clip's evaluated `motion_blur`
  under `accumulated`: its clip time plus `shutter_offsets`, clamped into the clip) and
  `level_shutter` (`StageShot` per time — camera, focal, aperture, and `frame_in`'s placement
  for a level that entered a nest clip — and the smallest framing, `LevelShutter`; `None` when
  every shot equals the first, by `recipe_blur.rs`'s `same_place`). `recipe_stage_walk.rs`
  (ST3, ST-7 and ST-14 as amended at ST3): `frame_filmed`
  (each instance's filmed WALK-LEVELS, below its matte level: `Filmed`), `frame_stages` (after
  the mattes, the filmed levels and the transitions: level ids by key, dense, first seen; each
  level's entry read from the first instance of its key not drawn into a matte; each layer's
  `LayerStage` — its chain, its space, `own`, and its share of the matte cut, the transition
  and the forced `normal` by walk-level range) and `stage_mattes` (`"stage"` after `mode` on a
  `mattes` entry drawn on a card); `level_entry` asks `level_shutter` and takes `surface` from
  the smallest framing, and its `outline` from `level_outline`; `walk_clip` is `pub(crate)` for
  it. `recipe_stage.rs` `StageLevel` (with `shots`), `StageLevel::object` (one
  `stages` entry, with `transition` and `dissolves`, format 46's `aperture` and `dof` after
  `focal`, and `cameras` one entry or sixteen with their own `focal`, `aperture` and, on an
  entered level, `frame`, then format 47's `look` last: `StageLook::of`, the instant's light
  direction and lobe, strength, colour, brightness, bloom, `gain` 2^exposure and shoulder) and
  `to_canvas`. `recipe.rs`'s
  `frame_recipe_opts` runs mattes → `frame_filmed` → `frame_transitions` → `frame_stages` →
  `stage_mattes`; `layer` reads the `LayerStage` (`LayerRoles.stage`), places the layer through
  `frame_in` from its space (the fold stopped at its innermost level; a filmed own clip at
  opacity 1, `normal`), and answers the layer alone; `frame_in` enters the nest clips below a
  space, the space's own clip at opacity 1, clip rects in its card (`Frame::enter` takes the
  space's size), `frame_of` is `frame_in` from the canvas, and `placement_in` places an
  instance in a space for `recipe_dissolve.rs`'s anchors and `recipe_blur.rs`'s samples
  (`layer_blur` takes the space). `recipe_subject.rs` lets a subject cut a behind layer only on
  the same card (equal `stage` values); a copy's `stage` is `null` and its group carries the
  original's.
- `motion_blur.rs` · `recipe_blur.rs` — motion blur (format 42, road map "creator-jobs"
  CU11a, spec §11 CU-110…CU-114): `motion_blur.rs` `MOTION_BLUR_SAMPLES` (CU-S5's N, 16),
  `check_motion_blur` (one line in `check_video`), `clamp_motion_blur` (one line in
  `clamp_video`; beside it `clamp_video` evaluates a nest's to 0 with no stage, ST-12 as amended
  at ST5), `check_motion_blur_clip` (one line in `settle_video`: a nest with no stage or an
  adjustment clip refused above 0), `drop_unfilmed_nest_blur` (one line in `patch_clips`'
  video arm before `settle_video`: a nest whose stage the patch removes, the patch not naming
  `motion_blur`, gets 0) and `shutter_offsets` (the N centred offsets and the two ends, on the
  canvas's frame); `recipe_blur.rs` `Shutter`, `Project::layer_shutter` (none at 0 or when
  `layer`'s `sharp` holds: drawn into, a matte, a transition, a dissolve, a shadow, an
  adjustment clip; times clamped into the instance's span), `Project::layer_blur` (the layer's
  `blur` key from `placement` at each time, `null` when every sample equals the first) and
  `sharpen_matted` (after `frame_subjects`: every matted layer's `blur` null and its cursor's
  `shutter` removed). `VideoProps.motion_blur` (after `behind_subject`, written only above 0)
  is `model_props.rs`'s; `video_json` always carries it; `add_blurred_background`'s copy drops
  it. `recipe_cursor.rs`'s `layer_cursor` takes the shutter's ends and appends `shutter
  {from, to, samples}`.
- `video_gate.rs` — hide while silent (format 43, road map "creator-jobs" CO9, spec §11
  CO-90…CO-93): `Project::hide_silent_gate` (an instance's gate at a tick: the nearest container,
  outward from the layer's own, in which an instance of the media covers it; there, the instances
  whose played window meets `[t − hold − fade, t + pre_roll + fade]`, each projected at its own
  origin through `audio_duck_speech.rs`'s `played_speech`, sorted and `widened`; the maximum of 1
  inside and a ramp to 0 over `fade`, a step at 0; 1 with no gate, no saved speech or no covering
  instance), multiplied into `recipe.rs`'s `layer` only (`clip_state`, `placement` and every edit
  read un-gated); `gate_entries` (the plan's `gates`, one per timeline-level gated instance, after
  `ducks`, only when non-empty, each instance's ramps windowed as the gate is); `clear_hide_silent`
  (`remove_media`'s non-LUT arm, timeline and every nest); `hide_silent_media` (paste's non-shown
  media list, `keep_range`'s kept media) and `remap_hide_silent` (an id the map lacks drops the
  gate, `remap_look_media`'s rule). `HideSilent` (`media`, `pre_roll`, `hold`, `fade`, all
  written; `HIDE_SILENT_PRE_ROLL`, `_HOLD`, `_FADE`, `_MAX`) and `VideoProps.hide_silent` (after
  `motion_blur`, written only when set) are `model_props.rs`'s; `check_hide_silent` (one line in
  `check_video`), `Project::check_hide_silent_clip` (one line in `settle_video`: media named, in
  the project, with sound, then a nest clip refused) and `restore_base_video_keys` (`actions.rs`'
  one call: the cutout's restore and the base's whole `hide_silent`) are `cutout_check.rs`'s;
  `not_a_target` refuses `video.hide_silent` in a patch and in `off`.
- `model_media_color.rs` — camera log's vocabulary (format version 19,
  spec §11 GR-16): `LogCurve`, `CameraGamut` (`LogCurve::gamuts`, its
  default first) and `MediaColor` (`log`, `gamut`, `lut`, `detected`, and
  since format 22 `pq`, a `PqColor` — import's `file` reading, its
  `PeakSource`, the override `peak`, `PEAK_MIN`..`PEAK_MAX` — each written
  only when set; format 25 adds `canon_log2`, `canon_log3` and the gamut
  `cinema_gamut`, each Canon curve pairing with Cinema Gamut (its default)
  or BT.2020, spec §11 HD-17), re-exported by `model.rs` for `Media.color`.
  `media_color.rs` — its rules: `set_media_color` (a strict reader,
  `detected` and `pq` refused, its `peak` the override, "needs log or lut"
  judged on what the caller asked for, spec §11 HD-12),
  `check_media_color` (each refusal its own sentence; `add_media` and
  `validate` call it too; a `pq`-only colour stands), `without_camera_log`
  (what a LUT's removal or a paste leaves: the reading), `media_input` (the
  recipe layer's and the plan segment's `input`, with the effective `peak`)
  and `media_converted_by`.
- `dynamic_range.rs` — an HLG project's deliverables (spec §11 HD-5,
  HD-14): `DynamicRange` (`hlg`, `pq`, `sdr`), spelled `dynamic_range` both
  as an export override and as a recipe option; `deliverable` answers `None`
  for an audio row and for every row of an SDR project, else the picture:
  the six HDR rows (`hevc_10bit`, `av1`, `av1_webm`, `vp9_webm`, `prores_422`, `prores_4444`) carry
  `hlg` (the default), `pq` or `sdr`, every other video row writes the SDR
  version, and `hlg`/`pq` are refused in an SDR project and on any other row, each in its own sentence.
- `av1_mp4.rs` · `ffi_av1.rs` — AV1 in MP4 (spec §11 CX-12, road map
  codec-export C1): `av1C` built from a full parse of the sequence header OBU,
  temporal delimiters stripped in place, and the `av01` brand put into `ftyp`
  (no `mp41` to replace is an error, never a file without `av01`); the three
  `rc_av1_*` exports. `leb128` is shared with `hdr10.rs`. The export table's
  `writer` field (`svt_av1` on `av1` and `av1_webm`; `avf_preset` stays the ImageIO
  switch) and the `encoder_speed` override (`faster` | `balanced` | `smaller`,
  refused on any other row) are `export_table.rs`' and `export_overrides.rs`';
  `Container` is `export_container.rs`'.
- `export_encoder.rs` — the bundled encoders' route and speeds (spec §11
  CX-12, CX-16): `Writer` (`svt_av1`, `libvpx`; none is AVFoundation; `takes_speed`
  false for libvpx's one speed) and `EncoderSpeed`, moved whole out of
  `export_table.rs` (codec-export C3's toll, a pure move) and re-exported there.
- `export_preset.rs` — `Preset`, its `impl` and `fps_json`, moved whole out of
  `export_table.rs` (codec-export C5's toll T1, a pure move) and re-exported there.
- `webm_ebml.rs` · `webm_layout.rs` · `webm_writer.rs` · `ffi_webm.rs` — the
  WebM an `av1_webm` or `vp9_webm` export writes (spec §11 CX-6, CX-15, CX-16: `V_VP9` with
  no CodecPrivate, BitsPerChannel 8 or 10; CX-17: `alpha_mode` on `V_VP9`, MaxBlockAdditionID
  and AlphaMode 1, `add_video_with_alpha`), the write side beside
  the importer's reader: `webm_ebml.rs` the element IDs, vints and builders
  (EBML header, Info, the TrackEntries with Colour and OpusHead, Chapters,
  SeekHead) with `webm_ebml_block.rs` the Cues and block builders and the alpha BlockGroup
  (BlockAdditions, BlockAddID 1, a ReferenceBlock on non-key blocks; C5's toll T2);
  `webm_layout.rs` `rc_webm_open`'s JSON as `WebmLayout`, each
  value checked in a sentence naming it; `webm_writer.rs` `WebmWriter`, the
  interleave (earliest head, video first on a tie), Clusters at each key and
  before 32,767 ms, Cues, the SeekHead and the Segment size patched at
  `finish`; `ffi_webm.rs` the six `rc_webm_*` exports over a
  `Mutex<WebmWriter>`. It writes the bytes it is handed and never decodes.
- `graphic_package.rs` · `ffi_graphic_package.rs` — the `.fjgraphic` package
  (spec §11 G-46): the package request's checks, the in-package name
  legaliser (legal names claimed first, G-23 (c)'s suffixes on a clash),
  `manifest.json`, the stored zip and its CRC-32, and the write (`.partial`
  renamed into place); names no `graphic` item. `graphic_package_read.rs`
  is the reader (G-47): stored entries only, `manifest.json` first,
  `"fjgraphic": 1` (a newer version refused by number), each file's size and
  SHA-256 against the manifest, no path out of `fonts/`/`assets/`; it
  answers the checked manifest and each file's offset. `ffi_graphic_package.rs`
  is `rc_graphic_package_write`, answering the manifest it wrote, and
  `rc_graphic_package_read`.
- `hdr10.rs` · `ffi_hdr10.rs` — an HDR10 file's peak (spec §11 HD-6,
  HD-12): the mastering-display and content-light blobs of a sample
  description, else the first sample's prefix SEI (payloads 137, 144,
  emulation-prevention bytes removed); MaxCLL first, rounded in u64,
  clamped to 10,000; `rc_hdr10_peak` its export. `av1_peak` the same for
  AV1 (HD-18): the HDR_CLL and HDR_MDCV metadata OBUs of the `av1C`'s
  config OBUs, else the first sample, luminance in 24.8 fixed point;
  `rc_hdr10_av1_peak` its export. Pure, bounded reads. `rc_hdr10_still_peak`
  (HD-20) is the third export, over `hdr10_still.rs`.
- `hdr10_still.rs` — a PQ still's HDR10 peak (spec §11 HD-20, #325): a PNG's
  `cLLI`/`mDCV` chunks before the first IDAT, else a HEIF/AVIF primary item's
  `clli`/`mdcv` properties (its first `ipma`); MaxCLL first, the same rounding
  and clamp as `hdr10.rs`. Pure, every index checked against the buffer.
- `model_matte.rs` — the matte vocabulary (format version 14, spec §11 MT-1):
  `TrackMatte` (`none`, `alpha`, `alpha_inverted`, `luma`, `luma_inverted`)
  and `is_none`, re-exported through `model_props.rs`; the FIELD
  `Track.matte` stays in `model_track.rs`, skipped when `none` (an ordinary
  track writes no key), as `ColorAdjust`'s nine tone keys are when 0.
- `model_color.rs` — `normalise_color`, G-12's colour grammar (hex,
  `rgb()`/`rgba()`, `hsl()`/`hsla()` and the CSS named colours, from
  svgtypes' table) to lowercase `#rrggbb[aa]`; out of range is refused,
  never clamped. The stdlib's `__parseColour` implements the same grammar,
  and both suites read `graphic/tests/colours.json`. `rc_normalise_color`
  (`ffi.rs`) exports it for the Inspector's colour defaults (spec §11 G-25
  (c)), and `model_graphic.rs`'s `check_schema` refuses a `color` default
  it refuses (G-25 (a)). `color_channels` and `color_hex` (which
  `normalise_color` writes through) and `oklab_mix` are
  `actions_graphic.rs`'s blend's: `oklab_mix` is the stdlib's
  `interpolateColors` ported operation for operation (spec §11 G-40), now
  bytes/255 through `oklab_mix_unit` and ×255 rounded out; `oklab_mix_unit`
  and `oklab_mix_rgb` (0–1 floats, clamped, never rounded) are
  `actions_color.rs`'s (G-43). Three suites read `graphic/tests/oklab.json`:
  the stdlib's, `graphic_actions.rs` and `action_colours.rs`.
- `model_query.rs` — reading a project: `Project::new`, id allocation, the
  `clip`/`track`/`media`/`marker`/`nest` lookups, `clips_on`, `duration`,
  `validate` with its nesting walk, and `source_size`; and the shared
  spellings of a fresh thing: `Track::ordinary` (every flag off),
  `Source::media` (the media a source reads, exhaustive over the kinds),
  `next_track_name` ("Track N" by the count), `numbered_track` (allocated
  and named, not inserted) and `remint` (a copied clip's fresh ids: the
  clip's, then each action's). The three source-window measurements moved
  out to `source_window.rs`.
- `frame_grid.rs` — clip-time normalization shared by canvas rate changes,
  both full-paste paths and unnest. It snaps placement start, delegates the
  source-bounded duration to `source_window.rs`, clamps action spans, snaps
  present base motion/text timing through the patch snappers, and snaps a
  graphic's `in` and `length` through `recipe_graphic.rs`'s
  `graphic_resnapped` (spec §11 G-18). It does not change source positions,
  action-end payloads or audio envelopes. On a ramped clip (SR-19 (g))
  `resnap_actions` snaps the speed actions without clamping them into the
  clip (clamping would change what it reads), and `resnap_clip_times` holds
  the duration a second time over the snapped map.
- `source_window.rs` — THE source window: how much material a clip shows,
  how much lies either side of it, and the one way a source in point moves.
  `content_length_in_source` reads `speed_map.rs`'s map for a ramped clip
  (SR-10), so the one function still says how much source any clip reads.
  On a ramped clip (SR-18) the tail readers go through `time_for_source`,
  `in` moves by `source_read_by` / `source_advanced_through` (trims, roll,
  split, freeze), `front_edge_held` bisects the front edge to a frame that
  fits, and `window_of` / `overrun` (moved here from `edit_action_speed.rs`)
  are the fit test.
  **Every name here carries its UNIT**, because the readers divide by a
  clip's speed where the movers multiply by it: `content_length_in_source`,
  `last_in_point` and `last_still_time` answer in SOURCE ticks;
  `source_head_on_timeline`, `source_length_on_timeline` and
  `longest_duration_on_grid` — the bound, snapped DOWN (spec §11, #22) — in
  TIMELINE ticks. **Every site that WRITES a media clip's window reads the
  bound here, and which function it reads says what it writes** (spec §11,
  D4-2 to D4-5): `longest_duration_on_grid_of` is the bound from the pieces,
  with the clip's `start` among them, because a DURATION is measured from 0
  and an END from the clip's own start and the two are not the same number;
  `latest_end_on_grid` and `earliest_start_on_grid` are the timeline
  POSITIONS `trim_end` / `roll` and `trim_start` / `roll` /
  `head_handle_frames` clamp to (positions, so not a `SourceBound`);
  `duration_resnapped` is what every RE-SNAP of a media duration writes
  (`resnap`, `paste` twice, `unnest`, `relink_media`'s hold to a shorter file)
  and `duration_at_speed` what
  `set_speed` writes. No local clamp anywhere else. A measurement is a
  `SourceBound` and not an `Option`,
  because `None` meant "unbounded, apply no clamp" to a trim and "no handle
  at all" to a transition: the three arms are `Unbounded` (a source with no
  window), `Unmeasured` (a media window that exists and cannot be measured)
  and `Timeline`, and a caller picks what `Unmeasured` means to it BY NAME,
  `or_unbounded` or `or_empty`. `in_advanced` / `source_advanced` is the one
  `round(Δ × speed)` mover the six placement sites used to write out. Cut
  out of `model_query.rs` by road map 7 §10's phase A.
- `time.rs` — `Ticks`, `TIMESCALE`, `Fps`, frame snapping, timecode
  format/parse (`HH:MM:SS:FF`, non-drop at an NTSC rate and in real seconds
  at any other fractional rate (spec §11 #532), and `HH:MM:SS.mmm`). Snapping keeps
  frame indices wide through directional adjustment and saturates only at the
  public tick/index result. `frames_in` (whole grid frames in a length),
  `frames_back` (the grid position k frames before the frame nearest a
  position) and `frames_within` (the most whole frames back from a position
  that stay within a span), `frames_between` (the whole grid frames between
  two positions) and `one_frame` (the grid's own first frame, which
  `Project::frame` is at every rate, 1/30 s only at a degenerate rate; spec
  §11 #174) count on the canvas's own grid at a rate the
  timescale does not divide (spec §11 #42).
- `time_bounds.rs` — the single structural-time admission checker and
  `MAX_STORED_TICKS`: ±9,000,000,000,000,000 for stored media, markers,
  clips, source positions and actions, including clip/action endpoints in
  i128. `Project::validate` and `format::write` both call it; vocabulary
  property timings and finite positive speeds are outside this envelope.
- `outcome.rs` — `Outcome`, the THREE arms every edit answers with
  (spec §5.5): applied with the new project, an identity, or refused with
  the rule's own sentence. An enum and its doc, nothing else. It is an enum
  rather than a side channel so that a site which has not decided which
  answer it gives does not compile; the fourth possibility, a request that
  could not be read, stays the `Err(String)` beside it. Its `Identity` doc
  is also the one place that says which non-edits speak and which stay
  identities on purpose (spec §5.5, §11 #88).
- `edit.rs` — the op enum, `parse` and `apply`. **Its module doc IS the op
  table's SEMANTICS half** — what each op means, and what an absent
  optional argument means — where `op_table.rs` is the ARGUMENTS half;
  `app/Sources/ReelOps.swift`'s typed builders, `AgentCatalog*.swift`'s
  tools and spec §6 mirror the two together. `OP_NAMES` is re-exported from
  here, at the path it has always had. `parse` answers an `Envelope` — the
  op AND the envelope's `scope` — and `apply_op(&Op)` knows nothing about
  nests. The semantics table is the reason this file is over the size cap
  and stays exempt (below).
- `op_table.rs` — the op table as DATA (road map 7's D3): one `OpRow` per
  op and one `Argument` per argument — its name, its `Kind` (`Kind::Output`
  for `set_canvas`'s dynamic range, `Kind::Blending` for its blending),
  whether the
  decoder requires it and, for the few that have one, its `Bound` — and
  `OP_NAMES` as a projection of it, re-exported by
  `edit.rs` so no caller moved. The rows (`OP_TABLE`) and `OP_NAMES` live in
  `op_rows.rs` (road map "creator-jobs" CJ0b's toll T1, a pure move),
  re-exported by `op_table.rs` so every `op_table::` path holds; an op's row
  is added there, and the four builders `req`, `opt`, `within` and `op` are
  `pub(crate)` for it. A published interface, where the `Op` enum
  and the dispatch are its implementation. Its one reader in the crate is
  `op_schema.rs`, which carries the rows out through the FFI; the APP's
  reader is every one of the seventy op tools in the agent catalog,
  which print these rows instead of restating them. **A `Bound` is
  published only where the core REFUSES outside it** — `set_canvas`'s two
  dimensions, sourced from `edit_canvas.rs`'s own constants, and
  `add_graphic_clip`'s `width` and `height`, from `model_graphic.rs`'s, never
  retyped — and never where it CLAMPS, which is the app's to say in its
  prose. A row holds no prose, no semantics and no default spelled twice;
  `Kind` is closed (thirty kinds — `reframe_clip` added `Follow` (its members end `layout`,
  `speaker`, `center`, `fit`, `keep`),
  `WhereEmpty` and `Subjects`, the last a caller-authored object declared
  and closed at every level; `switch_layout` added `Layout`,
  `LayoutShape`, `Corner` and `Point`, `[f64; 2]`; `Texts`, a list of strings, is
  `set_action_end`'s `off`), carries each vocabulary's members, and has exactly ONE
  kind per answer serde gives, because a distinction the
  decoder cannot see is one no test could prove. Nothing here is the
  authority — the enum's fields are, and `core/tests/op_table.rs` proves
  every row by asking the decoder. Capped at 400 lines like any new module:
  it does NOT inherit `edit.rs`'s table exemption.
- `op_schema.rs` — `op_table.rs` written as JSON Schema, which is what
  `rc_op_schemas` publishes (road map 7's D3·2): one object per op, its
  properties the arguments and its `required` the ones the decoder will not
  do without. **The match over `Kind` is exhaustive** — a kind added to the
  table does not compile until this says what JSON it is — and it is a
  module of its own because a row changes when an OP does and this changes
  when the published DIALECT does. It says nothing about what an argument is
  FOR (the catalog's prose), nothing about what a patch may CARRY
  (`Kind::Object` is an object with no properties; D1 left the core the one
  validator of that), and nothing about `additionalProperties` on an op,
  because the catalog merges `project` and `scope` in afterwards. Tested
  through the FFI in `core/tests/op_schemas.rs`.
- `scope.rs` — editing INSIDE a nest: the envelope's `scope` key. Builds a
  VIEW project from the nest (its tracks and clips at top level, its frozen
  size as the canvas, the parent's rate, media, `next_id` and nests, no
  markers), applies the op to it UNCHANGED, merges back. So `Project::clip`
  keeps its one meaning and no op has a nest-aware branch. Three things are
  counter-intuitive and measured: the scoped nest's own row stays in the view
  with its tracks and clips EMPTIED (removing it dangles every other nest's
  reference; leaving it whole doubles every id under `validate`); the nests
  write-back is union first, orphans after; and **a scoped apply has a wider
  `Err` arm than any unscoped op** — `check_caps` and `check_nesting` are
  document-wide and run on the MERGED parent, so an op valid inside the nest
  can still return `Err`. `refused_inside` is an EXHAUSTIVE match over every
  op, so a new op does not compile until it is classified; `set_media_cursor`
  is refused inside like `set_media_speech` (twelve ops in all, `edit.rs`'s
  module doc). The READ half is
  `rc_project_scoped` in `ffi.rs`, which calls the same `scoped_view`.
- `edit_graphic.rs` — `add_graphic_clip` and `set_graphic`: every argument
  checked through `model_graphic.rs` BEFORE `edit_described.rs`'s
  `add_described_clip` (`pub(crate)`, with `Described`) places the clip, so
  the op table's bound probe reaches the side check on any project;
  `set_graphic`'s patch reader takes `name`, `width`, `height`, `length`,
  `props` and refuses `in` by name. With a `schema`, a `null` for a prop
  an action on the clip names stores the schema's default (G-34 (d)).
- `edit_filter.rs` — written filters in `set_video` and `set_action_end` (spec
  §11 WF-17, WF-18, WF-19, WF-23): `check_declared` (the op's `filters`,
  `rc_filter_describe`'s settings by filter, filled by the app),
  `settle_filters` (an entry equal to one in the stored list is kept as that one,
  declared or not; else a declared one is checked and stored COMPLETE, in declared
  order, and an undeclared one refused), `check_filter_clip` (an adjustment and a nest
  clip take none; one line in `settle_video`) and `settle_end_filters` (an end's
  count and strengths, #886, its clip, its entries; "stored" is the action's
  end and the clip's own list). A wrong kind is a patch path's sentence, a range
  one under `video.filters[i].settings.<name>`.
- `edit_clip.rs` — clip construction and placement callers: `add_clip`, move,
  duplicate, delete, join (the described clips are `edit_described.rs`'s), and
  `default_length`, which every length nobody gave goes through (spec §11 #740);
  move, split, delete and duplicate take a linked
  partner through `edit_link.rs`'s closures. `split_clips` is `cut_clips`
  (the cut alone, `pub(crate)`) then `edit_cut_rule.rs`'s `cut_refusal`;
  `cut_under_playhead` is ⌘K's selection cut the same way, with no rule.
  Both go through the private `cut_ids` (the cut over ids as given);
  `cut_on_tracks` is the same cut over the clips on named tracks with no
  partner added (spec §11 #602).
  `whole_media_length`,
  `edit_clip_timing.rs`'s `trim_end` and `set_speed` hold a media clip's window INSIDE its file, each
  through `source_window.rs`'s one bound, so
  `in + duration × speed ≤ media.duration` and the plan's segment rate is
  exactly the clip's speed (spec §11, #22 and D4-2 to D4-5); the other
  writers are `edit_canvas.rs`'s `resnap`, `edit_paste.rs`'s two loops,
  `edit_nest.rs`'s `unnest` and `edit_background.rs`'s timed plate.
- `edit_described.rs` — the described clips: `add_text_clip` (the Title
  preset, `TITLE_FONT`, `TITLE_CONTENT`), `add_shape_clip`, and
  `add_described_clip` with `Described` (`pub(crate)`), the placement tail
  `edit_graphic.rs`'s `add_graphic_clip` and `edit_adjustment.rs`'s
  `add_adjustment_clip` share; a pure move out of `edit_clip.rs` (road map
  "creator-jobs" CJ0b's toll T4), reading its `DEFAULT_CLIP_DURATION`
  (`pub(crate)`).
- `edit_clip_timing.rs` — `trim_start`, `trim_end`, `rate_stretch`, `set_speed`,
  their speed bounds; `AUDIO_SPEED_MAX` (×12, spec §11 #190) and
  `speed_limits`, which `rc_speed_limits` publishes; `set_speed` takes a
  `rate` or a `duration` (Fit to duration), exactly one. On a ramped clip
  (SR-19 (a), (b)) both rate edits scale the WHOLE profile by one factor
  through `edit_speed_profile.rs`. `trim_start` advances a graphic's `in`
  through `graphic_advanced` (no speed, no head bound, saturating at 0);
  `trim_end` leaves `length` alone.
- `edit_speed_profile.rs` — what a rate edit scales (SR-19 (a), (b)), a pure
  move out of `edit_clip_timing.rs` (road map creator-jobs CU9a's toll), all
  `pub(crate)`.
  - `profile_factors` (None on every constant clip).
  - `scaled_profile`: scales the base, every end rate and every speed span.
    It uses `scaled_span`, snapped and never clamped, which `rescale_actions`
    also uses. It writes an unclamped rate as asked, holds the window, then
    re-clamps the other actions into the held duration through
    `resnap_actions`.
  - `rescale_actions`: actions keep their clip-relative fraction.
  - Shared by `set_speed`, `rate_stretch` and `retime_range`.
- `edit_retime.rs` — `retime_range` (road map creator-jobs CU9a, spec §11
  CU-90).
  - The range `[from, to)` is played at `rate` on every unlocked track.
  - Both bounds are cut by `cut_under_playhead`, asking no rule. The pieces (unlocked
    clips wholly inside) are found before `shift_clips` moves everything at
    or after `to` by `to′ − to`, partners included.
  - Each piece starts at `f(s)` and lasts `f(e) − f(s)`, where
    `f(t) = snapped(from + round((t − from) ÷ rate))`: a constant media
    piece at speed × rate, held by `duration_resnapped`; a ramp by
    `scaled_profile`; every other kind scaled, a graphic keeping its
    `length`.
  - Markers inside map through `f`; markers after move with the shift. Two
    markers landing on one tick are refused, never dropped. A scoped view
    has none.
  - Errors, then refusals (1)–(7) in CU-90's order, then THE overlap rule
    on what it would store (spec §11 #427 (h)). A rate of 1 is an
    identity once in range. AU-94's sentence comes through `edit_link.rs`'s
    `linked_rate_sentence`.
- `edit_pieces.rs` — `copy_pieces` (road map "creator-jobs" SW1, spec §11
  SW-11, SW-12): a clip's pieces between given project times copied onto
  another track at the same times. `Err` for an unknown clip, then track;
  each pair ordered and snapped, an empty one dropped (none left an
  identity), sorted; then the refusals in order — a nest clip, a range
  outside the clip, overlapping ranges (touching allowed), a locked
  destination (`locked_track`), a destination holding a clip (the first by
  start). Each piece is the middle `edit_split.rs`'s `split_clip` leaves at
  the range's two ends on a scratch copy holding only the clip, written
  with fresh ids from the result's counter (`remint`), the destination
  track, `start` the range's start, no transition and no link (a kept link
  would be one-sided, which `finish`'s `settle_links` clears anyway),
  `enabled` overridden where given. The exit is `finish`. Allowed inside a
  nest.
- `edit_detach.rs` — `detach_audio` and `set_enabled`, a clip's video and
  audio halves; a pure move out of `edit_clip.rs` (grading L3).
- `edit_fit.rs` — `fit_scale` and `fill_scale` (Fit is a RESCUE for oversized
  footage and honours `canvas.fit_new_clips`; Fill is a REQUIREMENT, ignores
  it, scales up as readily as down and clamps to `SCALE_MAX`); a pure move
  out of `edit_clip.rs` (road map "audio" AP9's toll).
- `edit_link.rs` — linked pairs (format 28, spec §11 AU-90…AU-96): Detach
  Audio's picture and sound name each other in `Clip.linked`. `partner`
  (mutual, one container); `with_links` (the named clips, then each one's
  partner on an UNLOCKED track — `move_clips`, `split_clips`,
  `duplicate_clips`, `nest_clips`, `ripple_delete`) and `delete_closure` (a
  linked sound half named alone goes alone); `settle_links`, which `finish`
  runs BEFORE its identity comparison so no op stores a one-sided link and
  none clears the half it orphaned, and `check_links`, `validate`'s refusal
  of one; `pair_split_halves` and `relink_copies` (`duplicate`, `paste` top
  level and nests, `unnest`); `carried_edge` (`trim_start`, `trim_end`,
  `roll`: the partner whose same edge coincided follows unless `alone`);
  `linked_rate_refusal` (speed, direction and speed-naming actions refused;
  its sentence `linked_rate_sentence`, which `retime_range` shares);
  `is_linked_picture`, the half `duckers` skips (spec §11 AU-157);
  and the one op, `attach_audio`. The shift's half is `edit_time.rs`'s
  `shifted`.
- `edit_commit.rs` — the placement commit protocol: replacements preserve
  caller order and check old tracks before destination tracks; additions
  check caller-allocated candidates against the input project; both write
  one draft and call `finish_placement`, which mints gained transitions on
  exactly the chosen tracks before `finish`. `finish` remains equality first,
  validation second, and does not itself refuse. `Clip::placed` is the one
  literal of a newly placed clip (each placing site overrides it by struct
  update); `add_tracks_behind` and `Landing` are unnest's and paste's shared
  landing: deficit tracks inserted behind, fallbacks pushed in front, the
  touched tracks in first-seen order for `finish_placement`.
- `edit_split.rs` — `split_clip` and what the SECOND clip inherits: base
  props from the evaluation at the cut, unfinished actions rebased, a
  straddled one narrowed, presets and motion halves anchored to the two
  ends. Every splitter in the crate routes here, so a rule stated once is a
  rule they all obey. `state_patch` and `narrow_to` are `pub(crate)`:
  `reframe_compose.rs` splits an action at a framing cut through them (spec
  §11 VR-27 (d)). A free function over `&mut Project` because it is
  called mid-edit on a clone the caller is still assembling.
  A graphic's second half gets `in + cut` through `recipe_graphic.rs`'s
  `graphic_advanced`, and BOTH halves' `length` are pinned to the ORIGINAL's
  `effective_length` (G-9), so every splitter obeys it, and its `props` the
  evaluated ones, a straddled action's first half ending at them (G-34).
- `edit_props.rs` — the five patches (`set_video`, `set_audio`, `set_text`,
  `set_shape`, `set_clip`), `Project::settle_video` (the one chain that
  makes a video group storable — empty motion → null, `check_video`,
  identity curves dropped, `check_blend` / `check_adjustment_video` /
  `check_qualifier_clip` / `check_look_media`, `snap_motion` — run by
  `set_video` and by every pasted video group) and
  `normalise_and_check_group` beside it (`settle_video` for a video group,
  the range check for the other three) (the one NORMALISATION a copied
  group needs first: a clipboard payload is a third door for a `Motion`, and
  an empty one has two spellings; only the file reader does not normalise;
  the copied group is checked before its present video/text timing is
  snapped), and `normalise_and_check_pasted`, which runs it over every group
  of every clip `paste` lands — nested ones in a second pass, once every
  copy is in — naming the PAYLOAD's clip id (`pasted clip N: …`, issue #62),
  `check_blend`, the one check about a CLIP rather than a value (a nest clip
  cannot blend), and `snap_motion` / `snap_animation`, which put the ticks a
  patch or checked copied group carries on the frame grid AFTER the range
  check, so a refusal names what the caller sent. What a patch may CARRY is
  `patch.rs`'s and nothing here restates it. `check_pixel_keys` (#524) and
  `check_end_pixel_keys` (#535) share `pixel_keys_refusal`: crop, corner
  radius or chroma on a `sectionless_kind` clip (text, shape, graphic,
  adjustment, #536) is an `Err`, read from the patch, crop allowed on a
  matte track but for an adjustment clip (K-7); `cornerless_kind` adds the
  nest clip, which is refused a corner radius or chroma key on any track
  and takes the crop (#536's nest half).
- `patch.rs` — reading a caller-authored patch, cut out of `edit_props.rs`
  under the size rule: `Group` — the four PATCH groups; `paste_attributes` takes these four and
  `graphic` as `edit_paste_attributes.rs`'s `PasteGroup`, and a patch has no
  fifth group — and its per-group template, `check_keys` (the
  walk of keys and JSON kinds, array indices in the path) and `merge_group`
  (the one read of a group patch — the walk, the deep merge and the
  path-tracking deserialise — the new text and shape clips' patches
  included), so every refusal names the path, indices included, and the
  value. `check_group_patch` is the same walk and read for a group that is
  NOT being merged into a stored one (an action's end state), and
  `unknown_key` is that refusal's one spelling. A patch merges key by key at
  every depth, an array replaces its list, and `null` clears an optional key
  (a required one refuses it). `COMPLETE_ENTRIES` is the one exception to
  "absent keeps": a `video.filters` entry must name both its keys, because a
  list replaces whole and the type's defaults would invent a filter. Nothing
  here is handed a clip or a project: what a patch may carry is a fact about
  the vocabulary, which is `props_check.rs`'s reason for existing one step
  further on. `GROUPS` — every group in its order on `Clip`, the order
  `paste` and a default `paste_attributes` visit them — lives here, its one
  home. The audio template holds format 29's keys, format 31's
  `isolation` and format 32's `eq` (every slot, `bypass` true), `hum` and
  `channels` (`swapped`) at NON-default values,
  since a default is no longer written and the key check reads the template.
- `props_check.rs` — the range checks every value written into a property
  group passes first (`check_video` / `check_audio` / `check_text` /
  `check_shape`, the `finite` / `in_range` family, the bounds `actions_clamp.rs`'s `clamp_video` reads too). A range check is a fact about the vocabulary,
  not about an edit — and it runs BEFORE `edit_props.rs` snaps a patch's
  ticks, which is what lets a refusal name the number the caller sent rather
  than the one a snap rounded it to. Gradient stops are deliberately NOT
  order-checked: a refusal would break dragging one stop past another
  mid-gesture, so the renderer sorts, and the comment says so where the
  check would have gone. A list entry's key names its index —
  `video.filters[0].amount`, `video.obscure[1].x`,
  `shape.gradient.stops[0].color` — so a refusal names the entry as well as
  the field (issue #89).
- `grade_check.rs` — tier 2's range checks (spec §11 GR-11), called from `check_video`: each
  wheel's x, y and master −1…1, and x² + y² ≤ 1 (to `WHEEL_RIM_TOLERANCE`, 1e-9, so a rim point
  is never refused) refused in its own sentence; `actions_clamp_grade.rs`'s `clamp_wheels`
  closes an action's end. `check_curves` (GR-12): 2–16 points, x and y 0…1, x strictly rising,
  each in its own sentence, a hue curve's x 0 ≤ x < 360 and its value in its domain (GR-32);
  `actions_clamp_grade.rs`'s `clamp_curves` closes an action's end per domain.
  `check_qualifier` (GR-13): each bound in its own sentence, low ≤ high, then `blur` 0…1 last
  (GR-35); `actions_clamp_grade.rs`'s `clamp_qualifier` closes an action's end (a non-finite
  blur to 0, then 0…1);
  `edit_adjustment.rs`'s `check_qualifier_clip` refuses one on any other clip.
- `edit_track.rs` — tracks, markers and the media list: the three lists a
  clip sits in. The canvas left here at road map 7's D2·3 toll. `clip_list`
  is the ONE spelling of the clips a `with_clips` refusal names — three ids
  and then a count, so a media used by two hundred clips still answers a
  sentence a caller can read — shared by `remove_track` and `remove_media`. It
  keeps `MEDIA_KEYS` and `check_media_fields` (the post-schema checks a media
  record passes, in one order and one set of sentences), which
  `edit_relink.rs` reads for a relink's probe and `edit_paste.rs` (after
  `normalize_original`) for a pasted row it appends; `relink_media` moved to
  `edit_relink.rs`.
- `edit_relink.rs` — `relink_media` (spec §11 #63): points a media at another
  file and, given the new file's `probe` (the host's `MediaImporter.probe`
  descriptor minus `path` and `bookmark`), takes its duration, size, rate and
  flags, refuses a file of another kind in its own sentence, and holds every
  `media`-source clip of it, on the timeline and in every stored nest, whose
  duration runs past the new file's window to `source_window.rs`'s
  `duration_resnapped`. A probe's `original` replaces the stored one (none
  clears it), and a probe rewrites the media's `speech` in the same edit
  (spans at or past the new duration dropped, ends clamped to it, cleared
  when the list empties or the file has no audio; spec §11 AU-116), so a
  relink never fails `validate` over spans. No probe keeps the record
  (Consolidate, the open-time re-anchor).
- `media_speech.rs` — a media's speech spans (format 29, spec §11 AU-110):
  `set_media_speech` (an identity on equal spans) and `check_media_speech`
  (audio, each span inside the file, sorted, not overlapping, at most
  `MAX_SPEECH_SPANS` 100,000, each its own sentence; `validate` calls it
  too).
- `media_cursor.rs` — a media's cursor file as an op (road map
  "creator-jobs" CU5, spec §11 CU-50): `set_media_cursor` (the strict
  `cursor` reader — an object or `null`, only `path`, `bookmark`,
  `in_picture`; `null` clears; equal is an identity; `cursor_props.rs`'s
  `check_media_cursor` sentences are its refusals; no file opened, no
  `movie_size` check, which is the app's tool's and Locate…'s).
- `edit_canvas.rs` — the document's own shape: `set_canvas` and the three
  things it does to the rest of the document — `check_dimension` (a
  dimension is even, because H.264 encodes in macroblocks), `rescale` (a
  size change moves every clip's `x`, `y` and `scale`, each axis by its own
  ratio and `scale` by the smaller of the two) — its per-clip body
  `rescale_video`, `pub(crate)` for `reframe_clip`'s `keep` — and `resnap`
  (a rate change
  normalizes top-level and each stored nest's clip times through `frame_grid.rs`
  and drops the second of two top-level markers a coarser grid lands on one tick).
- `edit_time.rs` — ripple (`ripple_delete`: a merged span ends at the
  earliest start of a clip not removed that begins strictly inside a removed
  clip on that clip's own unlocked track, `closing_end`, every unlocked track
  shifting by that one amount, and the op refuses in the overlap rule's
  sentence when a track it moved breaks the rule, spec §11 #601), insert
  time (refused when a partner that starts before the point would break the
  rule on a clip that stays, #768), `close_gap` (refuses rather than
  closing part way, and refuses naming what is there when `at` is on a clip
  or nothing follows it, spec §11 #88), freeze frame, `Span` and `union`
  (`pub(crate)`, `edit_range.rs` shares them), `shift_clips`, `shifted` (what a shift moves: every unlocked
  clip at or after the boundary and each one's linked partner;
  `shift_clips` moves exactly that set and answers a refusal, nothing moved,
  when a partner would start before 0), and `locked_track` — THE locked-track
  refusal's sentence, written once here for its six callers
  (`close_gap`, `edit_insert.rs`'s `insert_clip`, `edit_transition_shift.rs`'s
  rippled form, `edit_retime.rs`'s `retime_range`, `edit_pieces.rs`'s
  `copy_pieces`, `edit_range.rs`'s `lift_range` on a track it is given),
  each passing the clause after the comma.
- `edit_range.rs` — the range cuts, moved out of `edit_time.rs` whole
  (#427's toll): `ripple_delete_ranges` (the pairs are ordered, MERGED —
  touching as well as overlapping — then cut and closed right to left as ONE
  edit; the singular delegates to it), `lift_range` (the hole left open),
  `ordered_range` and `clear_range` (both bounds cut by `edit_clip.rs`'s
  `cut_under_playhead`, asking no rule, then what lies wholly between
  removed on unlocked tracks); `lift_range`'s optional `tracks` holds both
  the cut (`edit_clip.rs`'s `cut_on_tracks`, no partner added from another
  track) and the removal to the tracks named, a named locked track refused
  in `locked_track`'s words (spec §11 #602). Each op asks `edit_cut_rule.rs`'s
  `cut_refusal` once, of its result — `ripple_delete_ranges` of the whole
  list's, so a list is refused whole (spec §11 #427).
- `edit_cut_rule.rs` — a cut and THE overlap rule (spec §11 #427): `Pieces`
  (each second half's SOURCE clip — `new`, `halved`, `source`, `of`; moved
  from `edit_keep_range.rs`, which shares it) and `Project::cut_refusal`:
  the rule asked of what a cut would STORE, on each track whose clips' ids,
  starts or durations changed, judged whole; an over-long pair a cut made (a
  second half, or a first half shorter than before, its two source clips not
  already past the limit before the op) named by its source clips in its own
  sentence ("…more than half of the shorter piece the cut leaves (N ticks);
  cut further from their transition, or shorten it first"); a pair already
  past the limit, even one the cut reaches, in the rule's own sentence by
  its source clips (`transition.rs`'s `past_limit`); any other violation in
  the rule's own. The cutters that ask no rule are `edit_clip.rs`'s
  `cut_clips` and `cut_under_playhead` (through `finish`, so `validate` and
  the caps still judge each cut); `split_clips` (so `split`, `insert_clip`
  and `freeze_frame`), `edit_range.rs`'s ops, `overwrite_clip` and
  `retime_range` ask it.
- `edit_keep_range.rs` — `keep_range` (road map "creator-jobs" CJ5a, spec
  §11 CJ-50): the project as `[from, to)` of its top-level timeline moved to
  0 — both bounds cut on every track, locks ignored, through `split_clip`
  and `pair_split_halves`; THE overlap rule at the edges (an edge inside an
  overlap drops the piece beyond it and hard-starts the incoming); a nest
  across an edge, an empty range and a transition cut too short refused;
  markers inside kept, nests and media no kept clip reaches pruned.
  Document-level and tool-less (`opsWithoutTools`).
- `edit_edge.rs` · `edit_insert.rs` — the cutting moves that keep something
  fixed on purpose: `slip` and `roll` (a `still` slips the frame it holds;
  any other non-media source is an `Err`; roll's predecessor must end
  EXACTLY at the clip's start); `insert_clip` and `overwrite_clip`,
  compositions of split + insert time + add made ONE op so a drop is one
  undo step and carries the rule neither half states — an insert cuts only
  the destination track (and a cut clip's linked partner, AU-92) and then
  shifts every unlocked one. `overwrite_clip` cuts through `cut_clips` and
  asks `cut_refusal` once the span is cleared (spec §11 #427).
  `roll` is a front trim on its clip, so it advances `graphic.in` as
  `trim_start` does; the predecessor's end is an end trim and keeps `length`.
- `edit_transition.rs` — the WRITE half of a transition: `set_transition`,
  `set_transition_duration`, `set_gained_transitions` (a clip that gains an
  overlap gains a transition) and `add_transition` (an overlap built from
  the two clips' handles at a hard cut). `transition.rs` is the READ half and
  nothing here restates it. `transition_too_short`, THE too-short sentence both forms of
  `add_transition` share (spec §11 #88); `set_transition_duration` refuses on
  a track's first clip and past the pair's snapped overlap limit, naming it
  (#88, #175).
- `edit_transition_shift.rs` — `add_transition_by_shift`, the `ripple` half
  of `add_transition`: the same overlap made by sliding the incoming clip
  and everything at or after the cut left through `shift_clips`. Cut out of
  `edit_transition.rs` under the size rule (the E1 reader review's toll T),
  a pure move: the handle form spends unused SOURCE and moves nothing,
  this one spends the TIMELINE and moves `close_gap`'s set by `close_gap`'s
  rules. The request is counted in whole frames of the real grid
  (`time::frames_in`) and the incoming clip lands on it (`time::frames_back`);
  a request under one grid frame refuses in `transition_too_short`'s words,
  right after the lock check.
- `edit_transition_style.rs` — `set_transition_style`: a transition's curve,
  whether it crossfades the sound and (format 29, spec §11 AU-115) the
  crossfade's `audio_shape`, its kind untouched. Cut out of
  `edit_transition.rs` under the size rule (road map "audio" AP11's toll, a
  pure move).
- `edit_action.rs` · `edit_nest.rs` · `edit_paste.rs` — the action ops and
  their no-overlap rule; `set_action_end` composes `edit_action_end.rs`'s door.
  `set_action` refuses `action_past_end` only when the new end is past the clip's end AND
  later than the action's current end (SR-22, #338), so a value-only edit of
  an action a trim left past the end goes through. `nest` and `unnest`
  (fresh ids, content byte-equal; the nest clip on the front-most non-matte
  track, a matte carried only above the copy of its target, unnest aligned on
  the front-most non-matte track — spec §11 MT-5);
  `paste`, whose payload schema is its module doc; `Payload` and
  `parse_payload` are `pub(crate)`, because `edit_paste_attributes.rs` reads
  the same payload.
  `graphic` in a `patch` is `edit_action_graphic.rs`'s arm, read against
  the op's `schema` after the three groups' walk (G-34); in an `off` path it
  is an `Err`.
- `edit_action_end.rs` — `set_action_end`'s END patch door, a pure move out of
  `edit_action.rs` (road map "creator-jobs" CO2a1's toll; VR2b reuses it):
  `check_end_patch` (the three groups §5.4 allows — a `shape` is an unknown
  key — a `null` that REMOVES at every depth rather than clearing, and
  `patch.rs`'s walk and read per group; values deliberately not range-checked,
  except a graphic prop's end, G-34 (c), `edit_action_graphic.rs`, and
  `video.filters`, WF-18, `edit_filter.rs`, and
  `actions_clamp.rs`'s `clamp_video` is the last line of defence),
  `prune_removed`, `not_a_target` (`video.motion`, `text.words`, and `off`'s
  `video.cutout`, spec §11 CO-20; `video.hide_silent` in a patch and in `off`, CO-92),
  `check_cutout_end` (a patch's
  `video.cutout` naming `subject` or `quality`, a `null` included, refused,
  `subject` first), and `off` (spec §11 CI-14), the one way to STORE a
  `null` — `check_off` (paths `group.key`, `audio.eq.<slot>` (AU-88) and
  `video.qualifier.<range>` (GR-36) the only three-part ones; it refuses what `patch` refuses, and `merge_group`'s
  read of a `null` for an unknown or a required key) and `key_off` (written
  after the merge and the prune; a non-object group slot is replaced by `{}`,
  never indexed). `END_PATCH` is `edit_action_graphic.rs`'s too.
  `set_action_end` also asks `edit_props.rs`'s `check_end_pixel_keys` of the
  merged end (#535).
- `speed_map.rs` — a media clip's SPEED MAP (speed ramps SR-10): the
  clip-time → source-time function its speed actions make (the ease
  integrals of `actions.rs`'s curves), `is_ramped` (media clips only),
  `end_speed`'s clamp, `peak_rate` (the greatest rate the clip NAMES, its
  base and every end rate, the ×12 figure, SR-19 (d)), `source_at`, `rate_at`,
  `rate_in_force` (what `clip_state`'s top-level `speed` answers, SR-21); `of_length` (the
  map over any horizon, reading on past the clip's end with its own
  actions, SR-18 (a)), `time_for_source` (its inverse) and `head_end_rate`
  (a split's straddled head re-solved so both halves meet at S(cut),
  SR-18 (e)); what `content_length_in_source` reads for a ramped clip;
  `rate_profile` (the rate over clip time for the lane's rate line: piece
  edges, and `RATE_SAMPLES` + 1 samples across a ramp piece, SR-26).
- `speed_segments.rs` — the map cut into plan pieces: `Held` at one rate
  (an equal-rate action is held), `Ramp` one video segment per canvas
  frame, and the ramp audio map with a breakpoint every 600 ticks;
  `constant_ramp_audio` is the two-point map, flagged `constant`, that
  `evaluate.rs` puts on a constant Keep pitch off time-scaled audio segment
  so Swift renders it as a ramp's (SR-28).
  `Project::source_map` (SR-20) answers a media clip's source map: a ramped
  clip its ramp audio map, byte-equal to the plan segment's `ramp.map`, a
  constant clip its two points, flagged `ramped` as `is_ramped` is; a
  ramped clip's answer also carries `rate`, `rate_profile`'s list (SR-26),
  and a constant clip's has no `rate` key.
- `edit_action_speed.rs` — `set_action_end`'s speed arm and the overrun
  refusals R1/R2/R3 for `set_action_end`, `set_action` and
  `remove_action`: a ramp that would read past the media's end is refused,
  naming the largest end rate that fits (floored to 0.001,
  `largest_fitting_end_rate`, which split's eased tail also uses, over the
  shared `largest_fitting_rate` that `add_speed_ramp` also solves through).
- `edit_action_ramp.rs` — `add_speed_ramp`, the ramp presets (SR-23, #340):
  Ramp Up, Ramp Down, Speed Dip or Speed Burst as ordinary Speed actions in
  one step, in clip time over `[from, to)` or the whole clip, from the BASE
  `rate_in_force` at `from`; Up and Burst need a rate above it, Down and Dip
  one below. An action anywhere in the span (a dip's hold gap included) is
  refused by name, never replaced, and a preset that would read past the
  media's end is refused naming the rate that fits.
- `edit_action_graphic.rs` — `set_action_end`'s graphic arm (G-34):
  `read_graphic_end` checks the patch's `graphic.props` (never the stored
  end's) against the op's `schema` through `check_typed` under
  `graphic.props.<key>`, discards a `kinds`, refuses a prop its module
  marks `animate: false` (G-41), an undeclared prop, a layer key and a
  missing schema by name (an asset is an ordinary switch, `""` naming no
  image, G-42), and answers each prop's kind and the default for each the
  clip lacks (`schema_default`; an asset's is its string default or `""`); `write_graphic_end` stores `props` and `kinds` by
  `insert` / `shift_remove`.
- `edit_paste_attributes.rs` — `paste_attributes`, cut out of `edit_paste.rs`
  under the size rule as a pure move ahead of spec §11 G-32: the payload's
  EARLIEST clip's property groups (then the front-most, then the lower id —
  never the array's first) copied onto each target, replaced whole and never
  merged. `PasteGroup` is the five names it takes — the four patch groups and
  `graphic`, which is never in the default set: a graphic's `props` copied
  whole onto clips drawn by the SAME module, the target keeping its name,
  size, `in` and `length`, written with `insert` and `shift_remove`
  (`model_graphic.rs`'s rule). A target key the payload lacks that an
  action on the target names (`names_prop`) is kept (G-34 (d), amending
  G-32 (e)). `skip_missing` drops a named group the payload
  clip lacks and skips a target that cannot take one. **The copied props are
  shape-checked once, the first time a target takes them**: a paste nothing
  takes never reads the map. `patch::Group` gains no variant for it. A text,
  shape, graphic or adjustment target keeps its own crop, corner radius and
  chroma, and a nest target its own corner radius and chroma, taking the
  crop (#524, #536).
- `edit_zoom.rs` — `add_zoom_action`, the screencast zoom, and `ZoomRegion`,
  the one op ARGUMENT that is a caller-authored object: its `Deserialize` is
  written out rather than derived so it answers as a patch does — an object
  required (a list is not read member by member), an unknown or missing
  member named, a wrong-typed one named by its path. **Its module doc
  IS the placement equation** between the region frame and canvas pixels,
  rotation and crop included; it composes `add_action` + `set_action` +
  `set_action_end` so a drag is one undo step and every refusal is inherited.
  `zoom_placement` (the solve, which `zoom_patch` calls), `region_for_placement`
  (its inverse, spec §11 CU-74) and `region_size` (a region of the canvas's
  aspect that fits to a scale) are Auto Zoom's. `zoom_scale` and
  `zoom_offset` are `pub(crate)`: `reframe.rs`'s `fit` state solves through
  them at θ = 0.
- `action_class.rs` — actions classed by content, with no tag (road map
  creator-jobs CU7, spec §11 CU-73, CO-63, CJ-8 (i)): `PLACEMENT_KEYS`;
  `is_zoom` (an end's `video` exactly `scale`, `x`, `y`, no other group or a
  numeric `speed`; the twin of `ActionBands.isZoom`), `is_layout` (all six;
  read by `switch_layout`, CO6), `moves` (any of the six).
- `layout.rs` — camera layouts' geometry (road map creator-jobs CO6, spec §11 CO-60,
  CO-65), pure: `CameraLayout`, `LayoutShape`, `LayoutCorner`, `LayoutChoice`, `Placement`
  (the six keys, `to_json`, `of`, `from_end`), `holds_full` (nine numbers within 1e-9),
  `full_placement` (`add_clip`'s: `fit_scale`, honouring `fit_new_clips`),
  `screen_placement`, `camera_placement` — the corner box (CAM-10 (3)'s), side by side,
  stacked, camera full at `fill_scale`, screen only at opacity 0 — crops centred on `focus`
  and placed by `edit_zoom.rs`'s (★), `x`/`y` rounded half away from zero; the constants,
  `DEFAULT_SWITCH` 0.5 s. Capped at 400 lines.
- `layout_recognise.rs` — a camera layout recognised from the placements it wrote (road map
  creator-jobs VR5b, spec §11 VR-53 (b)), pure, beside `layout.rs` (at its cap):
  `RECOGNISE_PX` 1, `RECOGNISE_RATIO` 0.001, `alike`, `focus_of` (the camera crop's
  centre), `same_source` (kind and media or nest, `in` ignored), `RoleEnd` (a role's end,
  its source size and whether it is a nest) and `recognise` (the first of corner × shapes ×
  corners, side by side, stacked, camera full, screen only whose solves on the authored
  canvas are `alike` the ends, a nest role's radius not compared, spec §11 #536;
  `Err(Camera)` / `Err(Screen)`).
- `edit_layout.rs` · `edit_layout_reach.rs` — `switch_layout` (CO-61, CO-62, CO-64):
  `edit_layout.rs` `LayoutSwitch`, the roles (the camera; a given screen behind it, or the
  front-most shown, non-matte picture clip behind it at `at`), the nest-clip refusal for
  rounded and circle, `nest: true` (each refused role's clips nested, refused when one is
  laid out, then the switch on the nest clip), and the composition (`compose_switch`,
  `pub(crate)`, `reframe_layout.rs`'s replay) — a layout action at
  `at` replaced, one running at `at` shortened, the layout action clamped to the clip and
  the next layout action or at a first frame the base plus a one-frame marker, the reach's
  bases — from `remove_action`, `set_action`, `add_action`, `set_action_end`, `set_video`
  and `nest_clips`, each refusal inherited; `edit_layout_reach.rs` a `Role` and its reach
  (to the next later layout action on the track, `through` or the track's end),
  `mover_refusal` (a non-layout mover ending after `at`, a full-placement screen exempt in
  corner, camera_full and screen_only) and `laid_out`. `compose_switch` refuses up front a
  shape or graphic role or reach clip the layout would crop (off a matte track) or round
  (#524), so every `at` and every replay answers alike, and writes a nest clip's radius as
  0 (#536, amending CO-60).
- `edit_adjustment.rs` — `Source::Adjustment`'s rules (spec §11 GR-6):
  `add_adjustment_clip`, and the refusals every other door asks it for — a
  transition (from `add_transition`, `set_transition`, `set_transition_style`
  and the overlap rule), a nest, and the blur, sharpen and pixelate filters
  and any blend mode. The recipe draws it as `{"kind":"adjustment"}` (plus its `qualifier` when
  it has one and `selection: true` when `RecipeOptions.selection` names it, GR-13); and on a
  matte track it is dropped before the frame's mattes (inert).
- `edit_background.rs` — `add_background` and `add_blurred_background`: one
  clip on a NEW back-most track, OPS rather than app-side composites because
  the composite carries constraints no half states. A blurred copy drops
  `enabled.audio`, `audio.duck`, the transition, the actions, the label, the
  motion, the cutout and the 3D camera (each a wrong picture or a wrong sound if carried) and refuses a nest.
  Default plate colour is white: the canvas is already black.
  `with_back_track` and `blurred_copy` (the copy alone, its three `Err`s in
  order) are `pub(crate)`: `reframe_clip`'s backdrop (`reframe_cover.rs`)
  builds through them.
- `backdrop_regions.rs` — where that copy's `obscure` regions go (spec §11
  #825): as they are, and one an action moves grown to a rectangle over
  everywhere it goes, bounded step by step between settled states.
- `actions.rs` — action evaluation and interpolation, and `clip_state`
  (with a top-level `speed`, `speed_map.rs`'s rate in force, the inspector's
  Rate inside an action, SR-21);
  `video_json` / `color_json` write all thirteen colour keys, the tone keys at
  0 included, for the five callers that must see them (the base state,
  `clip_state`, `patch.rs`'s template, `recipe_layer.rs`, `edit_split.rs`);
  they and `wheels_json` live in `actions_json.rs` and are re-exported here
  `pub(crate)`, so every `crate::actions::` path holds;
  its last line of defence is `actions_clamp.rs`'s, and a graphic's props
  are `actions_graphic.rs`'s (spec §11 G-34), carried in `Evaluated.graphic`
  and `clip_state`'s `graphic`. **The LIST rule is stated here once as the
  crate's**: an end patch interpolates a list per index when the lengths
  match and each pair of entries agrees on its discrete fields (`kind`,
  `shape`, a written filter's `filter`), and switches at the end otherwise; `video.filters` and `video.obscure` are both governed by it and carry no code of their own.
  An object under `SETTINGS_KEY` (`settings`, a written filter's, spec §11
  WF-18) is walked key by key with no discriminant test, here and in
  `actions_smooth.rs`: its names are the filter's own words.
  A `smooth` spanning action (format 44, spec §11 ST-9) keeps the state
  before its before-neighbour's end and calls `actions_smooth.rs`'s
  `smooth_lerp` and `smooth_progress` on the ONE spanning path every curve
  takes; `number_between` is the whole-number writing rule it shares with
  `actions_smooth.rs`.
- `actions_smooth.rs` — the `smooth` action curve (format 44, spec §11
  ST-9), beside `actions.rs` (near its cap): `neighbours` (the first
  abutting action before and after, in start order); `smooth_number` (one
  number's cubic Hermite — smoothstep, plus the tangent term only when a
  tangent is not 0; the tangent PCHIP against a smooth neighbour, a linear
  neighbour's slope, twice an `ease_in` before's or an `ease_out` after's,
  else 0, limited to the segment's sign and to `SMOOTH_LIMIT` (3) times its
  slope); `smooth_lerp` (`lerp_at` arm for arm over the state, the
  neighbours' far states walked beside it, written through
  `number_between`; the discriminant sets read as `&[&str]`); and
  `smooth_progress` (what blends by one progress number: u between two
  neighbours, 2u² − u³ with one after only, u + u² − u³ with one before
  only, smoothstep alone).
- `actions_clamp.rs` — `clamp_video`, `clamp_audio` and `clamp_text`, the
  evaluator's last line of defence (`set_action_end` checks a `video`,
  `audio` or `text` end patch's keys and kinds but deliberately not its
  VALUES, and never looks at the clip for them; this bounds every value
  such a patch can carry and forces `normal` on a nest clip), with
  `bounded` (`pub(crate)`, which `actions_clamp_grade.rs` calls) and
  `finite_or`; the first two a pure move out of `actions.rs` (issue batch
  B87, toll A), `clamp_text` added by #353. `clamp_video`'s grading clamps
  are `actions_clamp_grade.rs`'s.
- `actions_clamp_grade.rs` — the grading clamps `clamp_video` runs on an
  action's evaluated video props, a pure move out of `actions_clamp.rs`
  (road map "creator-jobs" CU0a's U5): `clamp_wheels` (GR-11),
  `clamp_curves` (GR-12, GR-32; also `actions_curves.rs`') and
  `clamp_qualifier` (GR-13, GR-35), each `pub(crate)`, with their private
  helpers `clamp_points`, `clamp_hue` and `clamp_level`.
- `actions_curves.rs` — `curves_json` (all six curves, an absent one
  as its domain's identity, for `video_json`'s callers),
  `align_identity_curves` (spec §11 GR-12, GR-32: an identity curve
  meeting a curve of another count in an action takes that curve's x's,
  its ends at 0 and 1 on a tone curve and every value the neutral on a
  hue curve, so a grade animates from neutral), and `CurveBlend`,
  `curve_blends` and `blended_curves_json` (spec §11 GR-34: two
  non-identity curves of different counts in an action blend their
  values — the evaluator names each such channel with its clamped end
  curve and the eased t in `Evaluated.curve_blends`, and only the recipe
  layer and `clip_state` write it, as `{from, to, t}`; never a file).
- `actions_json.rs` — the per-group JSON writers `color_json`, `wheels_json`
  and `video_json`, each writing every key even at 0 (GR-2, GR-11, GR-12,
  GR-35, CU-113), a pure move out of `actions.rs` (road map "stage-3d" ST1's
  toll T1), re-exported there `pub(crate)`.
- `actions_qualifier.rs` — `qualifier_json` (spec §11 GR-35): a qualifier
  with its `blur` present even at 0, which `actions_json.rs`'s `video_json` writes
  for a non-neutral one so the blur animates from 0; and `align_hue_center`
  (spec §11 GR-13): before
  the lerp, an action's target hue centre moves by ±360 when the two
  centres are more than 180° apart, so the centre animates the short
  way round (350 → 10 through 0); `clamp_qualifier` brings it back
  into [0, 360). `lerp_hue_center` is a smooth action's hue centre at
  a + (b − a)·w (spec §11 ST-9).
- `actions_audio.rs` — the audio group's two evaluation rules (road map
  "audio" AP8b, spec §11 AU-86): `audio_json` writes the group with
  `isolation` present even at 0, which `actions.rs` uses for the base state
  so an action toward an Amount ramps from 0; and `HELD_AUDIO_NUMBERS` (the
  EQ's two slopes, the hum's mains and harmonics, and the leveller's
  `response`, each response its own curve, AU-66 (f)) with `hold_audio_steps`,
  after the spanning action's `lerp`, holding each at its start value until
  the action's end.
- `actions_color.rs` — `blend_colors` (spec §11 G-43): after the spanning
  action's `lerp`, each of the model's colours — `COLOR_POINTERS`' nine
  `[r, g, b, a]` in `video` and `text` (`/video/stage/light/color` since format 47) and `CHROMA_KEY_POINTER`'s `[r, g,
  b]`, by path, never by shape — is overwritten by the OKLab blend of the
  action's two ends (`oklab_mix_unit` / `oklab_mix_rgb`), only strictly
  inside the action and only where the ends differ, so an untouched colour
  stays exact; an end of the wrong arity keeps §5.4's hold-then-switch.
  `blend_filter_colors`, called beside it, does the same for a written
  filter's colours, found by index, one `filter` and four numbers at both ends
  (spec §11 WF-18 (c)).
- `actions_graphic.rs` — a graphic clip's props at a clip time (format
  version 13, spec §11 G-34): finished actions' `end.graphic.props` laid
  over the clip's map by `insert`, the spanning one interpolated — a number
  in floating point, never rounded; a `color` (by `end.graphic.kinds`,
  never by shape) in OKLab with straight alpha through `model_color.rs`'s
  `oklab_mix` (G-40); anything else, a malformed end, or a prop
  with no start, held and switched at the end. Total. A smooth spanning
  action's number props take `actions_smooth.rs`'s `smooth_number`, and its
  other props `lerp_prop` at `smooth_progress` (spec §11 ST-9). `names_prop` is
  `set_graphic`'s and `paste_attributes`' question.
- `transition.rs` — overlap detection, THE overlap rule (spec §11),
  `past_limit`, its over-limit sentence written once (`check_overlap_rule`'s
  and `edit_cut_rule.rs`'s), eased
  progress at *t*. An overlap with no kind still dissolves
  (`unwrap_or_default`), and `add_clip` onto an overlap mints a
  `cross_dissolve`, so a no-transition baseline is built by moving clips
  apart, not by clearing the kind.
- `transition_search.rs` — the bounded fitting arithmetic for both hard-cut
  transition forms: the old handle decrement path by total, and exact
  forbidden shift intervals across fixed/moved clips for ripple, counted in
  whole grid frames back from the cut (`time::frames_within`). It does
  not enumerate timeline frames; final placements still pass
  `check_overlap_rule`.
- `evaluate.rs` — the A/B assignment, `assign()`, that the plan and the
  recipe share, and `drawing_instances`, which both the instruction tiling
  and the layer list are built from. `assign` leaves a clip's audio out above
  `AUDIO_SPEED_MAX`, and `place` gives every plan audio track ONE `pitch`
  (#190, #211), a `Pitch` (off, spectral, time_domain): keep pitch within
  ×0.999–×1.001 (but not ×1) plays `off`, varispeed, whose pitch change is
  under 1.74 cents (SY-39), and elsewhere within ×0.98–×1.02 `time_domain`
  (SY-26; SY-40 for real speed changes). `Segment`, `CompTrack` and
  `Assignment`'s tracks are `pub(crate)` for `plan.rs` alone. A ramped
  clip (speed ramps SR-10) is placed as ONE unit, its frame-per-segment
  video and its one ramp audio segment (`ramp`, the source map) on the
  same tracks; its ×12 test reads `speed_map.rs`'s `peak_rate` (the greatest
  rate named, not reached, SR-19 (d)) of the instance's own, unlifted clip,
  the same stored numbers Swift's `SpeedAudioDrop.peakSpeed` reads.
- `plan.rs` — `composition_plan()` (spec §7.2): the plan's JSON from
  `assign()`, the instruction tiling, and the decoder-budget warning
  (`MAX_CONCURRENT_VIDEO_TRACKS`). Deterministic to the byte. A pure move
  out of `evaluate.rs` (grading GR1). A NESTED audio segment (a voice with
  more than one stage) carries `path` (the enclosing nest clip ids outermost
  first, then the clip's own) and `origin` (the inner clip's first frame in
  project time) after `automation`. A top-level segment carries neither, so
  every plan without a nest is the text it was (spec §11 TX-10;
  `core/tests/plan_instances.rs` pins eight non-nest plans' digests).
- `recipe.rs` · `recipe_layer.rs` · `recipe_options.rs` · `recipe_selection.rs` ·
  `recipe_text.rs` — `frame_recipe(t)`: the layer list at one instant. `RecipeLayer`
  (`recipe_layer.rs`, re-exported by
  `recipe.rs`) is the thirty-two keys of a layer written in ONE place, `object_with` (`cursor`
  the twenty-seventh, `recipe_cursor.rs`'s, CU-32; `cutout` the twenty-eighth,
  its own `Project::layer_cutout`, CO-21; `blur` the twenty-ninth,
  `recipe_blur.rs`'s, CU-114; `nest` the thirtieth, `Project::layer_nest`,
  the outermost nest clip's moved placement, #476; `stage` the thirty-first,
  `recipe_stage.rs`'s level ids, ST-7, with the recipe's `stages` after
  `mattes` only when a level exists; `container` is `pub(crate)` for it;
  `filter_frame` the thirty-second and last, `recipe_filter.rs`'s, WF-25)
  (`RecipeLayer.init(from:)` on the Swift side defaults a missing key
  silently, so a copied skeleton drifts with no diagnostic). `RecipeOptions`
  (`recipe_options.rs`, a pure move out of `recipe.rs` in grading-2 G2-0, re-exported by it) is
  what a caller wanted besides `t` — the burn-in timecode, `ungraded` (spec §11 GR-4: every
  layer's `color` written neutral), and `selection` and `behind` (GR-13: `recipe_selection.rs`
  marks, or drops, the named adjustment clip's layer and drops every canvas layer in front of
  it) — and is a recipe option, never an export override, because the override table drops an
  unknown key in silence. A layer whose `transition` or `dissolve` is non-null is
  emitted `blend: "normal"` whatever the clip says: one of the core's THREE
  deliberate overrides of model values (the others: a matte layer's `blend`,
  `shadow` and `reflection`, MT-4; and a subject copy's, `recipe_subject.rs`,
  CO-51), because the dissolve's weight correction
  is the inverse of a fixed-function destination factor, and a routed half
  (`dissolve`) is drawn alone and mixed source-over (spec §11 MT-8). The
  inspector therefore
  shows the model's value while the frame draws `normal` during an overlap.
  `recipe_text.rs` computes what a text layer SHOWS — `Reveal::of` turns
  `text.animation` into `reveal`, `reveal_phase` (the ORDER the renderer draws
  in, not a label on the amount) and `reveal_kind`, folded into the content
  hash so an animating layer is never served a stale texture — and
  `burn_in_layer`. `serde_json`'s `Map` keeps INSERTION order in this
  build (`graphic` enables `preserve_order` and cargo unifies it), so
  `content_hash` sorts every object's keys before it hashes — the order
  every texture key was taken in — and nothing may lean on the wire order
  of a map.
  A graphic layer's source is one arm of `recipe_source.rs`'s `layer_source`,
  calling `recipe_graphic.rs`'s `graphic_source`; `missing_source` is
  `pub(crate)` for it.
- `recipe_filter.rs` — what a clip's written filters draw from, a layer's
  `filter_frame` (spec §7.3, §11 WF-25): `Project::filter_frame`, `None`
  unless the evaluated `video.filters` holds a `custom` entry, which an
  adjustment clip's never does (`clamp_adjustment`, WF-19). `object_with` writes the key and keeps the `custom`
  entries in `filters` exactly when it is given one, and works out `unit` from
  the picture's size. The frame is counted in PROJECT time by
  `time::frames_between` from the instance's origin, never from `clip_t`, which
  repeats a count at 7 fps; `path_seed` folds the instance's path through
  `recipe_hash.rs`'s `fnv1a` to 24 bits.
- `recipe_source.rs` — `layer_source`, a layer's `source` and `source_size`
  (every `Source` arm), moved out of `recipe.rs` whole (road map "stage-3d"
  ST2's toll T4) and widened to `pub(crate)` for its one caller there,
  `Project::layer`; it reads `content_hash`, `missing_source` and
  `text_source` through `recipe.rs`'s re-exports.
- `recipe_hash.rs` — the content hash (`FNV_OFFSET`, `FNV_PRIME`, `fnv1a`,
  `content_hash`, `sorted`), the key Swift's texture cache is keyed by,
  moved out of `recipe.rs` whole (road map "creator-jobs" CJ0b's toll T3);
  `recipe.rs` re-exports `content_hash` `pub(crate)`, so
  `recipe_graphic.rs`'s and `recipe_text.rs`'s `crate::recipe::content_hash`
  holds. It sorts every object's keys before it hashes (the
  `preserve_order` note above).
- `recipe_matte.rs` — what the mattes do at one instant (spec §7.3, §11 MT-2,
  MT-5): `matte_target` (the track directly behind a matte track in its
  container, when that is not a matte track — the one place that says a matte
  track is nobody's target), `MatteKey` (the enclosing nest-clip path and the
  matte track's id) and `frame_mattes`, over the recipe's covering instances:
  each layer's `matte` (`into`, `cut`), whether it is drawn into a matte, and
  the listed groups, deepest container first. A layer's levels are walked
  inner to outer, each level's cut asked BEFORE its own matte test. It also
  answers each layer's `into_level` (the walk-level of its matte track) and
  `cut_levels` (each cut's target walk-level), which `recipe_stage_walk.rs`
  splits between a layer and its 3D levels.
- `recipe_subject.rs` — Text Behind Subject at one instant (spec §11 CO-50,
  CO-51): `frame_subjects`, called once by `recipe.rs` before
  `select_layers`, finds which layers with a non-null `cutout`, not drawn
  into a matte, are behind each layer whose clip evaluates
  `video.behind_subject` (not drawn into a matte, not an adjustment clip) in
  its own container (`subject_behind`: as deep or deeper, the same enclosing
  nest clips, a lower level-d track index). It inserts each such subject's
  COPY directly after it (the original layer with `blend` normal, `shadow`
  and `reflection` null, `cutout.background` remove, `cutout.subject_copy`
  true, `matte.into` its group: the recipe's THIRD deliberate override). The
  group ids start one past the largest any layer's `matte` names, are added
  to each behind layer's `matte.cut`, ascending, and are appended to `mattes`
  as `alpha_inverted` after every track group. The copies' Show Selection
  facts are drawn-into. A frame with no behind layer cut by a subject comes
  back untouched. A layer filmed in 3D (`stage` non-null) is neither a subject
  nor a behind layer (spec §11 ST-14).
- `recipe_dissolve.rs` — the transitions a layer plays at one instant (spec
  §7.3, §11 MT-8), walking its levels inner to outer. A `cross_dissolve` or
  `zoom` whose container is a nest, or one of whose clips is a nest clip, is
  ROUTED (`routed`, the one predicate), and so is one either of whose clips
  is filmed in 3D off neutral outside the layer's matte (ST3): an entry in the
  layer's `dissolve` with its kind and its half's anchor (in the space of the
  innermost 3D level outside it), ids dense in first-seen order, outermost
  first, with each entry's walk-level (`dissolve_levels`). The unrouted
  answers are kept with their walk-levels, innermost first (`unrouted`);
  `recipe_stage_walk.rs` gives the innermost of each owner's range to the
  layer or its level. A layer drawn into a matte keeps only the dissolves at
  or inside its first matte level. It is the crate's one walk of a layer's
  transition levels; `recipe.rs` has none.
- `recipe_words.rs` — what a timed text PAGE shows at one instant:
  `Words::of(text, clip_t, duration)` answers five keys — `word` (how many
  of `text.words` have started, 0 to n), `word_pop` (0..1 through the active
  word's pop over `WORD_POP`, 0.12 s; null at `active_scale` 1.0), and,
  since format version 12 (spec §11 W-13), `word_glide` (0..1 from the
  active word's start over `WORD_GLIDE`, 0.2 s, or the time to the next
  word when sooner; null unless `active_pill.glide` and a second word has
  started — the pill comes from token `word − 2`, no second index is
  carried), `word_fill` (0..1 to the active word's `end`, at most
  `WORD_FILL_MAX`, 0.6 s, holding 1.0 after; null unless `active_fill` and a
  word has started) and `word_dim` (0 inside a word and in a pause under
  `WORD_DIM_GAP`, 0.25 s; else `WORD_DIM`, 0.1 s, ramps either side of the
  pause, none on a side with no word — the tail runs to `duration`; null
  unless `pause_dim > 0`) — all null unless the text has a `word_style`,
  non-empty `words` and a matching token count. Total and order-blind — a
  count, `get`, saturating subtractions and `recipe_text.rs`'s `ramp`
  (`pub(crate)` for this) for every division — because the file reader
  stores `words` unchecked. `insert_into` writes the five keys in order;
  `recipe_text.rs` calls it for every text layer's `source` and, only for a
  styled page, for the hash, gives a styled page a WHOLE reveal (W-5), and
  strips `words` from the description (and `word_style` when unset, `case`
  when `as_written`, so an unstyled title hashes as before version 9).
- `recipe_graphic.rs` — a graphic clip's own timeline (road map 10's G-9)
  and its layer: `effective_length` (`graphic.length`, or `in + duration`
  when null — G-9·c), `graphic_advanced` (`in` moved through
  `source_window.rs`'s `in_advanced` at speed 1, never below 0),
  `graphic_resnapped` (what every re-snap through `frame_grid.rs` writes:
  `in` to the nearest frame, ≥ 0; a set `length` to the nearest frame with a
  one-frame floor; null stays null — G-18), and `graphic_source`, the
  layer's `{kind, name, hash, frame, ctx, props}` and `[width, height]` —
  `frame` floored onto the canvas grid, `durationInFrames` ceiled, `ctx`
  exactly the engine's keys (the app passes it through verbatim),
  `ctx.canvas` the PROJECT's size inside a nest too, `props` the map evaluated at the clip time (`Evaluated.graphic`, G-34), the hash over everything `render` is called with (G-9·b). It
  holds ONE equation for the writers and the reader together: `trim_start`,
  `roll`, `split`'s second half and `add_transition`'s handle form call
  `graphic_advanced`, every `frame_grid.rs` re-snap calls
  `graphic_resnapped`, `split` pins both halves' `length` to
  `effective_length`, and the recipe reads the same `effective_length`.
  **`Clip.graphic`'s `in` and `length` are written nowhere else**
  (`set_graphic` refuses `in`). Never write the bare token `graphic::` here
  (`graphic_ffi.rs` greps `core/src/`).
- `motion.rs` — `video.motion` turned into PLACEMENT: presets to `scale`,
  `rotation`, `opacity`, `x`, `y` from the clip time, its duration, the
  source size and the container's canvas. **Its only callers are
  `recipe.rs`'s `moved` (which `layer` and the routed dissolve's `placement`
  read) and `nest_moved` (which `frame_of` and the layer's `nest` key
  read)**: every edit path — `evaluate_clip`,
  `clip_state`, `get_project`, splitting, zooming, freezing, the audio plan
  — reads the clip un-moved. It never trusts the file (a non-positive
  duration or period is inactive, amounts clamp) and short-circuits to
  `video.clone()` when no slot runs, because `x + b − b` is not `x` in
  floats.
- `nest.rs` — flattening a nest into the clips it stands for and the
  transform they inherit; `evaluate.rs`, `recipe.rs` and `audio.rs` all
  consume its instances rather than `Project::clips`; `lifted`, the clip as
  the plan sees it, lives here too.
- `audio.rs` · `audio_duck.rs` · `audio_crossfade.rs` — envelopes: fades,
  volume actions, mute and solo (both ZERO envelopes; solo is judged per
  container in `Voice::of` — muted, or some track in the set soloed and this
  one not; mute wins — so the plan's segments never see it); ducking, the
  one term imposed by a clip on ANOTHER track (`Ducker` carries a speech
  duck's widened project-time `spans`, `duck_gain` dispatches a speech duck
  to `audio_duck_speech.rs`, and `extent_gain` is the curve over one span);
  and the crossfade, by its `audio_shape` (constant power by default), with
  the breakpoints it must be sampled at to survive coalescing.
- `audio_shape.rs` — fade and crossfade shapes (format 29, spec §11 AU-114,
  AU-115): `FadeShape::gain` (linear `u` — the old expression, so a linear
  fade plans as before — S-curve, +3 dB, −3 dB, each exactly 0 and 1 at its
  ends), `fade_breaks` (a shaped fade sampled on the action grid) and
  `Transition`'s `Default` (`audio_shape` `plus_3db`, R5-2's law; not a
  derive, because `FadeShape`'s own default is the fades' `linear`).
- `audio_duck_speech.rs` — ducking by speech (format 29, spec §11 AU-110,
  AU-112, AU-113): `speech_in_clip` (a media's source spans in clip time,
  each edge through `clip_source_time.rs`'s `clip_time_of_source`: reflected
  when reversed, through the base rate or one `SpeedMap`),
  `Project::speech_spans` (`Project::played_speech` — the media's speech on
  the played part in project time, unwidened, which `video_gate.rs` reads
  too — then `widened(spans, before, after)`, merged), `speech_gain` (the MINIMUM over spans of `audio_duck.rs`'s
  `extent_gain`), `speech_breaks` (each span's four edges and every
  crossing of two overlapping spans' curves, #386) and `duck_ramps` (the plan's `ducks`). Nothing
  here edits.
- `clip_source_time.rs` — source time to clip time, the one mapping (road
  map "creator-jobs" VR2a1, spec §11 VR-20): `clip_time_of_source` (a
  forward-file source tick reflected over `media.duration` when reversed,
  `in` subtracted, then `SpeedMap::time_at` when ramped, else ÷ the speed,
  floored or ceiled by `Round`) and `in_played_window` (`in ≤ s′ < in +
  source_read_by(clip, clip.duration)`). `speech_in_clip` and `reframe.rs`
  read through it; `cursor_zoom_run.rs`'s `clip_time`, which reads past the
  clip's end (CU7/CU8), does not.
- `reframe_tracks.rs` · `reframe.rs` — the framing planner (road map
  "creator-jobs" VR2a1, spec §11 VR-20…VR-23), pure; `edit_reframe.rs`
  writes its path. `reframe_tracks.rs`: `SubjectBox` and `SubjectSample`
  (`reframe_subjects.rs`'s since VR6a, re-exported), `Follow`, `SubjectKind`, `Chosen` and `choose_subject` —
  boxes linked into tracks per kind (`LINK_IOU` 0.3, `LINK_GAP` 1 s, every
  cut ending every track; nothing stored, CJ-31), scored by presence ×
  median area × centrality over ±1 s of the shot, faces > people > salient,
  a face's body (`BODY_SHARE` 0.8) carrying it while it is away, a rival
  needing `RIVAL_MARGIN` 1.25 for `RIVAL_HOLD` 2 s. `reframe.rs`: `Subjects`
  (`reframe_subjects.rs`'s, re-exported; media source ticks) into clip time
  through `clip_source_time.rs` (sorted, de-duplicated), boxes onto the
  source canvas by the media's displayed size
  and (★) at θ = 0, the window `W/k × H/k` (`k·s` = zoom × `fill_scale`, at
  most `SCALE_MAX`) clamped inside the cropped rect, VR-22's composition,
  VR-23's moves (median ±0.5 s, dead zone, speed, 0.5 s spacing, frame
  snapping) and `FRAMING_TUNING` (VR-S2's verdict: 0.15, 0.12, 0.8, 0.38);
  `plan_framing` answers a `FramingPath` of `(t, k, dx, dy, curve)` keys, or
  none. Since VR2a2 (spec §11 VR-24): `reframe_tracks.rs` holds an absent
  primary `LOSS_HOLD` (1 s), the best present track a `lost` stand-in, and
  `Chosen` carries `identity`, `lost` and `second`; `reframe.rs` maps shots
  with `Round::Up`, sizes `Frame` (`pub(crate)`) through `source_size`,
  holds `WhereEmpty`, `FramingRequest.where_empty`, `FramingPath.shows_fit`
  and `fixed_framing` (`center`, `fit`). Since VR2b1 (spec §11 VR-27 (a)):
  each sample's point through the placement in force at its tick
  (`Frame.placed`), the window clamped inside the common cropped rect of the
  base and every action end, `k` raised until it fits and held at
  `SCALE_MAX` over every placement; `FramingPath.cuts`. Since VR6a `Track`
  (`id`, `kind`, `boxes`, `at`), `link`, `iou`, `shots_of` and `centre` are
  `pub(crate)` for `reframe_speaker_match.rs`.
- `reframe_path.rs` — a framing path's keys (VR2a1, VR2a2, spec §11 VR-23,
  VR-24): VR-23's moves, moved whole, and VR-24 — a hard cut at each shot
  change (a one-frame linear segment onto the first canvas frame showing the
  new shot, `snap_up_to_frame`, its subject's first-second median), loss
  (`LOSS_HOLD`, then another track or `EMPTY_EASE` 0.8 s to `where_empty`),
  return (`RETURN_SEEN` 0.6 s), two people (`PAIR_WIDEN` 1.15), the first
  key; no move ending after the frame before the next cut; `FramingPath::at`
  and `moves`.
- `reframe_cover.rs` — a framing written as an edit (VR2a2, VR2b1, spec §11
  VR-25…VR-27): `kept` (`rescale_video` on the base and on each `x`, `y` and
  `scale` an end names), `with_backdrop` (one `blurred_copy` of the whole
  clip on the named track when unlocked, not a matte and free over the clip,
  touching allowed, else `with_back_track`; the copy keeps the clip's speed
  actions, each end narrowed to `speed`). The path itself is
  `reframe_compose.rs`'s.
- `reframe_compose.rs` — a framing composed into a clip that already moves
  (road map "creator-jobs" VR2b1, spec §11 VR-27): `replaced` (`replace`'s
  strip — `x`, `y` and `scale` removed from every end's `video`, an emptied
  group then an emptied end's action dropped — and the base at Fit through
  `edit_zoom.rs`'s `zoom_scale` and `zoom_offset`) and `composed`: cuts split
  the action they land in first (`edit_split.rs`'s `state_patch` and
  `narrow_to`: a head keeping the id and curve, a one-frame `linear` piece, a
  tail keeping the end and curve, each clamped into the action; an action
  naming `speed` or ending past the clip carries the cut), then F's moves are
  scheduled against the pieces (own in a gap, shifted earlier by at most
  `SHIFT_MAX` 0.5 s, or carried along the first overlapped action's curve,
  later moves chaining), then the base becomes F′(0)∘P(0) and every end
  naming x, y or scale, or one F′ changes across, F′(end)∘P(end); fresh ids
  in time order, actions in start order; `Composed {re_eased, carried}`.
  Byte-for-byte VR2a2's writing on a clip with no actions. `pub` for the
  tests' counts.
- `edit_reframe.rs` — `reframe_clip` (VR2a2, VR2b1, VR5, VR5b, VR6a, spec §11 VR-26,
  VR-27, VR-50, VR-51, VR-53, VR-60): `FramingFollow` (with `cursor`, `layout` and `speaker`),
  `Reframe` (with `mics` and `mic_faces`, read only by `speaker`; an unknown microphone an
  `Err`), `MAX_SUBJECT_SAMPLES`, `MAX_SUBJECT_BOXES`, `no_subjects` (refusal 10's
  sentence, which the tool matches), `no_cursor_file` and `cursor_not_faces`
  (after the nest and still refusals, before the matte one), four errors and
  the refusals in order (VR-26's (7) removed by VR-27), "no subjects" last so
  the tool's trial meets every other first; `replace` (`replaced` before the
  plan for every follow but `keep`, `composed` after it); the cursor arm plans
  through `reframe_cursor.rs`, the layout arm (refusals (5)–(6) skipped, as
  for `keep`) through `reframe_layout.rs`. Allowed inside a nest. `speaker` reads `subjects`
  (no `following`): `reframe_speaker.rs`'s `mics_refusal` after (5)–(6) and before `subjects`'
  values, its planner after "no subjects".
- `reframe_subjects.rs` — `reframe_clip`'s `subjects` (VR2a2, VR5, VR6a, spec §11 VR-26,
  VR-50, VR-60), a pure move out of `reframe.rs` and `edit_reframe.rs`: `SubjectBox` (with the
  optional `mouth`, a face's mouth gap ÷ width, written only when set) and `SubjectSample`
  (moved from `reframe_tracks.rs` by VR6a's toll and re-exported there), `Subjects` (with the
  optional `cursor` and `turns`, each written only when non-empty), `CursorPoint` (`{t, x, y,
  click, typing}`), `Turn` (`{from, to, mic}`, container timeline ticks), the strict reader
  (`ZoomRegion`'s pattern, an object at every level, each `cursor[i]` and `turns[i]` too) and
  `check_subjects` (VR-26 (8), a `mouth` only on a face, finite and ≥ 0, then the cursor's
  count, strictly increasing times and 0…1 values, each naming `cursor[i]`, then the turns'
  count, `from < to` and starts never going back, each naming `turns[i]`).
- `reframe_cursor.rs` — `follow: cursor` (road map "creator-jobs" VR5, spec
  §11 VR-50), pure: `CURSOR_TUNING` (0.20, 0.12, 0.8, no headroom),
  `cursor_in_clip_time` (the points in the played window through
  `clip_source_time.rs`, one per clip tick, `click` and `typing` OR'ed) and
  `plan_cursor_framing` — the window clamped on the point (`Frame::point`,
  `Frame::clamp`), the first key on the first point, a down click outside the
  dead zone arriving in a move that ends on its frame (planned back from it,
  no earlier than the last move's end), VR-23's moves held by a running move,
  the 0.5 s spacing, a pending arrival and typing; `reframe_path.rs`'s `span`,
  `MOVE_MIN` and `MOVE_SPACING` (`pub(crate)` for it); no cut, no `fit`.
- `reframe_layout.rs` — `reframe_clip {follow: layout}` (VR5b, spec §11 VR-53): the
  pairing, the group's closure, the pieces, the refusals in order, the bases by `keep`'s
  rescale, the replay through `edit_layout.rs`'s `compose_switch` with `switch_timing`,
  Side by Side as Stacked on a canvas taller than wide, `conjugate` on every other moving
  end.
- `reframe_speaker.rs` · `reframe_speaker_match.rs` — `reframe_clip {follow: speaker}` (road
  map "creator-jobs" VR6a, spec §11 VR-60, VR-61), pure. `reframe_speaker_match.rs` the match
  (VR-61 (a)–(d)): `ACTIVITY_SPAN` ±0.25 s, `FACE_SHARE` 0.25, `MAX_SPEAKERS` 4,
  `SPEAKER_AGREEMENT` 0.2 (provisional until S-PC3, VR-62), `SpeakerFace`, `SpeakerMatch`, the
  faces (`reframe_tracks.rs`'s `link` over the face kind, tracks chained by `iou` ≥ `LINK_IOU`
  when a later one starts after a chain's last box, a quarter of the samples, at most four by
  sample count, numbered left to right by median centre), the mouth's population std over the
  span, `pearson`, `sure`, the greatest-sum injective assignment (ties lexicographic),
  `speaker_match` and `median_box`. Since VR6b (spec §11 VR-65) `reframe_speaker_match.rs`
  also holds `clip_turns` (the turns in clip ticks, clamped to `[0, duration]`, an empty one
  dropped — a pure move out of `plan_speaker_framing`, which calls it) and
  `clip_speaker_match` (`in_clip_time`'s samples, `clip_turns`, the faces and `matched`), both
  re-exported by `reframe_speaker.rs` (`clip_speaker_match`); `rc_project_speaker_match`
  answers it. `reframe_speaker.rs` (re-exporting the match):
  `SPEAKER_HOLD` 2 s, `mics_refusal` (VR-60 (d)'s subject-free sentences in order, asked by
  `edit_reframe.rs` after (5)–(6)), the segments (cut at the turns' bounds: one microphone its
  face, none the previous segment's, two or more the pair — the face framed and the first other
  in `mics` order — when both widened median boxes fit the window, else the face framed;
  coalesced, the earliest short segment into the one before it, the first into the one after)
  and `plan_speaker_framing` (VR-60 (d)'s `Err` sentences in order after "no subjects", one
  `Chosen` per sample, each segment start a cut through `reframe_path.rs`'s `write_keys`).
  The two are one concern cut in two because together they pass the 400-line cap.
- `audio_track.rs` — a track's own terms on its sound (format 35, spec §11
  AU-103, AU-104): `track_gain` (the fader clamped to 0…4, a factor each
  `audio.rs` stage multiplies after the mute) and `Voice::track_pans` (the
  plan audio segment's `track_pans`: innermost first, cleared at a stage whose
  clip's base `audio.mono` is true, zeros dropped). No sample work; the
  balance is Swift's.
- `track_dynamics.rs` — `set_track`'s `compressor` and `limiter` (format 36,
  spec §11 AU-150): `present` (the `deserialize_with` that makes `null` a
  value), `read_compressor`, `read_limiter` — `null` clears, an object
  replaces the whole value with the type's defaults for what it leaves out,
  anything else refused by name. No sample work; the stage is Swift's
  (`AudioTrackDynamics.swift`, `ExportMixRead.swift`).
- `audio_automation.rs` — an audio segment's automation in the plan (spec
  §11 AU-85): `TAP_KEYS` (the twelve audio keys the tap reads, the leveller
  the twelfth since AP6b),
  `AutomationPoint`, `names_tap_key` and `Project::automation` — points at
  the voice's ends, each tap-key action's ends and the envelope's 1/30 s grid
  inside an eased one, each the innermost clip's `evaluate_clip` cut to the
  tap keys; `plan.rs`'s `audio_segment` publishes them as `automation` only
  when non-empty. No sample work; the interpolation is Swift's.
- `snap.rs` — candidates and `resolve`.
- `format.rs` — `RC_FORMAT_VERSION`, the `MAX_*` caps (four of them
  `RC_MAX_*` in the header), read-any-version / write-current, the migration
  hook; a file numbered 1015 (the grading branch's builds) is read as 15
  (spec §11 GR-9).
- `format_history.rs` — what each format version from 25 onward added, as
  its `//!` doc, moved verbatim from `RC_FORMAT_VERSION`'s doc (AP10's toll
  T2); no items. A bump adds its paragraph here and only the number in
  `format.rs`.
- `format_regions.rs` — version 47 → 48 (spec §11 #827): regions and the
  spotlight taken from the cropped picture's centre to the whole one's, on
  every base and action end, nests too; run by `read` on the checked project,
  since it evaluates the actions.
- `format_history_early.rs` — versions 2 to 24's paragraphs, a pure move out
  of `format_history.rs` (road map "stage-3d" ST1's toll T2); no items.
- `export.rs` · `export_overrides.rs` · `export_size.rs` · `export_table.rs` ·
  `export_container.rs`
  — settings resolution (`Project::export_settings`, the one thing that reads
  a canvas, a duration, a rate and an override against a preset row; in an
  HLG project a video row's settings name the picture it writes as `color`,
  `hlg`, `pq` or `sdr`, from `dynamic_range.rs`); how an
  override is READ and REFUSED, naming the key and the value (`audio_bits`
  is 16 or 24 and only on the LPCM rows; `describe` shortens a value
  and `spelled` gives a vocabulary value's JSON spelling for any sentence
  in the crate); the sizes the sheet offers and
  `fit_within`, and `even_size` — on every row AVFoundation writes but
  `prores_4444` an odd edge resolves one pixel smaller, in the list's
  Document row (named "Document (even)") and in the resolved settings alike,
  so the size reported is the size written (G-33); and the rows themselves. In a row, `avf_preset: null` routes
  an export to the ImageIO writer (so the two LPCM rows repeat `audio_m4a`'s
  name), and `alpha` means "this ENCODING carries an alpha channel" — true for
  `prores_4444`, `hevc_alpha` and `apng`, false for `gif`, which has one palette index and
  no partial value — never "the canvas is translucent".
- `export_stems.rs` — an audio export's stems (spec §11 AU-107, AU-108):
  `Stem` and `Project::export_stems(StemsMode)` — heard tracks (labelled by
  `CompTrack::track`, not `silenced`) grouped per track or per trimmed name,
  Unicode-equivalent and ignoring case, ordered, named (`Track N`, `/` and `:` as `-`, ` (Track N)`
  then ` (Track N, k)` until unique), none heard refused; read by `export.rs`.
- `agent.rs` — embedded MCP server (streamable HTTP, tools only).
  **Generic** — knows nothing about video; the host registers the catalog
  and a callback. Copied from Rasterize; do not add domain knowledge. Since
  road map 14 it differs from Rasterize's (a Unix socket only here; TCP with
  `admit` there), and kpgalligan/rasterize#430 offers the change. One
  listener, `start_socket` (a Unix socket at an absolute path of at most
  `MAX_SOCKET_PATH_BYTES`, 103, chmod 0600, never unlinking a file already
  there), into the `serve` loop; road map 14's MC4 deleted the TCP `start`.
  **`tiny_http` 0.12's `Server` drop unlinks its path unconditionally (MC1's
  S7)**, so a socket listener records its file's
  device and inode as a `SocketClaim`: `shutdown` lets the drop run only
  while the claim `is_current`, and forgets the server otherwise; `release`
  (the quit path) unlinks only a current file and then forgets the whole
  listener — no unblock, no join — so a call in flight cannot hold a quit.
  The protocol revisions it negotiates are `mcp_versions.rs`'s, not its own.
- `mcp_versions.rs` — the MCP protocol revisions (`SUPPORTED_VERSIONS`,
  `LATEST_VERSION`) and `negotiate` (the requested one when supported, else
  the newest), moved out of `agent.rs` by road map 14's MC3 so ONE list
  serves two readers: `agent.rs`'s `initialize` and `mcp-proxy/`, which
  includes this file by `#[path]`. It therefore uses `std` alone and names
  nothing of this crate (no `use crate::…`).
- `ffi.rs` / `ffi_edit.rs` / `ffi_query.rs` / `ffi_agent.rs` — thin shims
  only; shared plumbing lives in `ffi_util.rs`, never copy-pasted.
  `ffi_query.rs`'s rule: a query never allocates a handle and has no
  `err_out`, which is why `rc_project_scoped` lives in `ffi.rs`.
  `rc_speed_limits` is its answer for the speed range and the audio ceiling;
  `rc_project_source_map` (`ffi_query.rs`, SR-20) a clip's source map;
  `rc_project_speaker_match` (`ffi_query.rs`, VR-65) the face-to-microphone match `follow:
  speaker` would make on a clip, for Make Vertical's sheet;
  `rc_normalise_color` (`ffi.rs`) is the colour grammar's (G-25).
  `ffi_agent.rs` has one slot, one listener per process: `SOCKET`
  (`rc_agent_socket_start` / `_release`; MC4 deleted the TCP pair and its
  slot), whose `AgentConfig` is built by `host_config`, one catalog
  through one handler.
- `container.rs` · `container_header.rs` · `container_blocks.rs` ·
  `container_codec.rs` · `container_timing.rs` · `container_vorbis.rs` ·
  `container_vorbis_setup.rs` · `ffi_container.rs` — a WebM
  or Matroska file being imported, read as an INDEX (spec §11 #216-R),
  read-only, bounds-checked, no input may panic: `container_header.rs` the
  EBML reading and the header before the first Cluster (a CodecPrivate over
  1 MiB refused by name); `container_blocks.rs` the Cluster walk
  (unknown-size Clusters end at the next level-1 element, three lacings,
  payloads skipped, a truncated tail ends the index); `container_codec.rs`
  codec ID → fourcc, the synthesised `vpcC`, the AAC ES_Descriptor, Opus TOC
  counts; `container_timing.rs` raw and grid-snapped video times, decode
  times by the largest reorder, audio in samples less CodecDelay,
  laced-frame times, `required_bytes`, and Vorbis's lead (the first packet's
  count); `container_vorbis.rs` the three Vorbis headers walked to the mode
  table, each packet's count by the overlap rule (spec §11 #228-V), with
  `container_vorbis_setup.rs` the setup header's walk (codebooks, floors,
  residues, mappings, modes); `container.rs` the first video and
  audio track and `describe`/`retime`/`sample_count`/`sample`;
  `ffi_container.rs` the six `rc_container_*` exports, and three over the
  finished movie files below. The Colour
  element's MaxCLL, MaxFALL and MasteringMetadata are read too (HD-18):
  `container_codec.rs` writes them as the `mdcv`/`clli` blobs (and reads them
  back, `mastering_from_mdcv` and `light_from_clli`, for the WebM writer) and
  `describe` publishes `mdcv_hex`, `clli_hex`, `transfer`, `primaries`,
  `matrix` and `stream_matrix` (the first VP9 keyframe's `color_space` as a matrix code,
  from `vpcc`; spec §11 CX-16 (10)); the app writes the blobs and the PQ label only for transfer 16. The only payload read
  is the first VP9 keyframe's header, each Opus packet's TOC and each Vorbis
  packet's first byte.
- `mov_box.rs` · `mov_priming.rs` · `mov_sdtp.rs` — the core's two in-place edits of a
  finished movie file another program wrote; no sample is read. `mov_box.rs` (private) the
  ISO box headers both read and write: `Box4`, `boxes`, `boxed`, `find`, the big-endian
  readers, `tables_of` (each track's handler, first sample entry and `stbl` children) and
  `read_moov` (the file's `moov`, its offset and whether it is the last box).
  `mov_priming.rs` an AAC track's encoder delay in a rewrapped copy (spec §11 #216-R as
  amended 2026-12-19): `prime_aac_moov` gives the one `soun`/`mp4a` track one edit at media
  time `delay` (its `tkhd` and the `mvhd` durations following) and a `roll` group of
  distance −1 over its samples; `prime_aac_file` rewrites a `moov` that must be the file's
  last box and cuts the file to it (`rc_container_prime_aac`). `mov_sdtp.rs` an AV1 track's
  disposable-sample table (#216-S): `has_disposable_av1` (an `av01` track whose `sdtp` has
  an entry with `sample_is_depended_on` 2) and `drop_disposable_av1` (each such box's type
  renamed `free` in place, four bytes; `rc_container_has_disposable_av1`,
  `rc_container_drop_disposable_av1`).
- `ffi_graphic.rs` — the thirteen `rc_graphic_*` exports (road map 10 §5e; the
  eleventh `rc_graphic_image_cache`, G-39: set the decoded-image cache's
  limit, answer its bytes; the twelfth `rc_graphic_library_usage`, G-46: the
  font files and assets the library's draws used; the thirteenth
  `rc_graphic_rasterize_deep`, PR-15: `rc_graphic_rasterize` at 16 bits a
  channel, premultiplied RGBA, for a frame delivered deeper than 8 bits; two
  re-exported from
  `ffi_graphic_pending.rs`)
  and the ONLY module of `core/src/` that names the `graphic` crate (spec
  §11 G-2; `core/tests/graphic_ffi.rs` reads `core/src/` to hold it). An
  `RcGraphicLibrary` is a BUILDER that the first compile or rasterize
  FREEZES into one `Arc<graphic::Library>` (the crate's `Library` is
  immutable — its `version` hashes every byte); an add after that is
  refused. `RcGraphic` wraps `graphic::Module`, whose `Arc` keeps the
  fonts alive past the library's free. `diag_out` is a JSON array of
  Diagnostics, exactly one error on failure; its panic arm goes through
  `ffi_util.rs`'s `fallible_op_wrapped`. `rc_graphic_library_families`
  answers the frozen library's family names as JSON — the engine's own,
  which a `font-family` must match (CoreText names 13 of 2500 host fonts
  differently) — and freezes it. `rc_graphic_describe` answers `{meta,
  schema, revision, warnings}`, `warnings` being `Module::warnings()`
  through `Diagnostic::to_json` (spec §11 G-24 (a)). G6 phase 5's toll T1
  moved the crate-free builder half to `ffi_graphic_pending.rs`
  (core-file-history); what is left names the crate (`diag_json`/
  `diag_error` name `Diagnostic`). `ffi_util.rs` holds the two crate-free helpers it gave up:
  `read_bytes` (a pointer and a length into an owned `Vec`, `bytes is NULL`
  refused) and `free_boxed` (drops a handle `boxed` made, under
  `fallible_op` with no channel; NULL a no-op).
- `ffi_graphic_pending.rs` — the library builder's crate-free half (G6
  phase 5's toll T1): `FROZEN`, `Pending`, `lock`, `rc_graphic_library_new`
  and `rc_graphic_library_add_asset`, `pub(crate)` for `ffi_graphic.rs`;
  it names no `graphic` item (G-2).
- `ffi_filter.rs` — the four `rc_filter_*` exports (spec §11 WF-11), the check
  of a written filter: `rc_filter_compile` (an `RcFilter`, immutable, read and
  freed from any thread), `rc_filter_describe`, `rc_filter_metal`,
  `rc_filter_free`. The ONLY module of `core/src/` that names the `filter`
  crate (`core/tests/filter_ffi.rs` reads `core/src/` to hold it, by
  `use filter` and the crate's name before `::`, in a comment too).
  `diag_out` is ONE JSON object, `{stage, message, line, column}`, the crate's
  own refusal unchanged; a NULL `text` with a length and a caught panic are
  stage `internal` here, through `fallible_op_wrapped`. The bytes are borrowed
  for the call, never copied.

## Rules

**Modules and size.** New feature area = new module with its own
`impl Project` block. Soft cap ~600 lines; needing a new `// ---- name --`
banner section is the signal to split. Every module keeps a `//!` doc;
numeric and algorithmic choices get prose "why" comments. **A file at the cap
gives something up BEFORE it takes anything on**: the cut is a PURE MOVE,
landed and gated alone, so the feature's diff is attributable; budget the cut
against the pessimistic number, because an estimate here has run about two
thirds of the truth. Over the cap today and known debt, not licence:
`edit.rs`, whose
standing exemption is that its module doc IS the op table's semantics half
(the cut there, if ever forced, is the `Op` enum into an `edit_ops.rs`, and
never in the same phase as a feature). The current list is `wc -l`; named
seams are in `designs/adr/core-file-history.md` "Named next cuts".

**Dependencies.** `serde` and `serde_json` (the JSON the FFI speaks),
`tiny_http` (the agent's socket), and `serde_path_to_error`, which is there
so a patch refusal names the path to what only the type can refuse (a
misspelt variant, a `null` a required field cannot take), where serde alone
names only the value. `graphic` (the path crate `../graphic`, road map
10's motion-graphics engine), named by `ffi_graphic.rs` alone. It enables
`serde_json`'s `preserve_order`, and a feature is unified across a path
dependency, so the core's `serde_json` has it too; `Cargo.toml` spells it
out. `filter` (the path crate `../filter`, the written filters' checker),
named by `ffi_filter.rs` alone; it brings naga, pinned at 31.0.1, whose version
in `core/Cargo.lock` is the one that ships (`filter_ffi.rs` holds it to the
crate's `NAGA`). `svgtypes` 0.16.1 (usvg's own pin, already in the lock) for its
named-colour table only, so a stored name agrees with what usvg draws
(`model_color.rs`). `sha2` for the `.fjgraphic` manifest's checksums
(G-46; also `graphic_ffi.rs`'s revision oracle). `unicode-normalization`
(with `tinyvec`, already in the lock through `graphic`) for
`export_stems.rs`'s name comparison only: stem names compare decomposed,
lowercased and recomposed (NFD, lowercase, NFC), because APFS treats
canonically equivalent spellings, in any case, as one file name (spec §11
AU-108, #394).

**One implementation per algorithm.** Before writing time math, find the
existing implementation and route through it. Shared constants have exactly
one home (`TIMESCALE` in `time.rs`; `RC_*` caps in `format.rs`; the
inspector's bounds in `props_check.rs`).

**Purity.** Every edit takes `&self` and returns a new value — internally
clone-then-mutate. An op that would change nothing returns
`Outcome::Identity`, never an identical copy: an identical copy registers a
phantom undo step in the app.

**Errors.** Every edit answers `Result<Outcome, String>` — three arms and
one tier, no error enum. `Outcome::Applied` = the new project;
`Outcome::Identity` = the op is valid and nothing needed to change;
`Outcome::Refused(String)` = a rule declined it, carrying the rule's OWN
sentence rather than a second one written at the call site; `Err(String)` =
invalid arguments, unknown ids, parse failures — lowercase messages naming
the offending value. A refusal is not an error tier: both middle arms leave
the project untouched and register no undo step. No input may panic. FFI
mapping (`ffi_edit.rs`): `Applied` → a new handle; `Identity` → NULL with
neither channel written; `Refused` → NULL with the sentence through
`reason_out`; `Err` → NULL with the message through `err_out`; caught panic
→ `"internal error: <what>"`. The two channels are never both written.

**Times.** Every tick value that reaches the model is snapped to the
document's frame grid before it is stored (`time::snap_to_frame`). Never
store a sub-frame time. Where a range check names the value, the check runs
on what the CALLER sent and the snap follows it, so a refusal never names a
number the door rounded to (`props_check.rs`, `edit_props.rs`'s
`snap_motion` / `snap_animation`). The one family that is deliberately NOT
on the grid is the audio ramps — `audio.fade_in` / `fade_out`, the duck's
and the compressor's attack and release — because they are envelope lengths
sampled at the audio rate, not positions in the picture, and quantising them
to a video frame would round a 10 ms attack to nothing. The other is a SHIFT
(spec §11 #42): an op that moves several clips — the ripples, `close_gap`,
`insert_time`, `move_clip` — moves them all by ONE delta so abutments stay
exact, and at a rate whose frame is not a whole number of ticks (7 fps) a
moved start may sit a tick off the grid; a canvas rate change re-snaps (D7-3).

**FFI exports.** Every export: `#[no_mangle] pub unsafe extern "C"`, a `///`
comment restating the header contract, a `/// # Safety` paragraph, NULL
tolerance first, narrow `unsafe {}` blocks. Route through the shared helpers
in `ffi_util.rs` — a freshly hand-rolled `catch_unwind` is a review flag.
Export names mirror the Rust method exactly.

**Format changes.** Any change to persisted project state bumps
`RC_FORMAT_VERSION` in `format.rs` **and** the `#define` in
`core/include/framejob_core.h`; the reader must keep accepting every prior
version; the writer enforces the reader's caps. A bump whose new fields all
carry a serde default needs no migrate step (versions 3 through 15 have none;
15's one step only renumbers the branch's 1015)
but still bumps, because unknown keys are ignored at every level by design
and an older build would otherwise open the file, drop the new fields on read
and write the loss back on the next save; a bump that changes a field's
SHAPE adds a step at the migration hook (`migrate_1_to_2`). Each bump gets a
`schema_vN.rs` test that opens the previous versions' fixtures and reads the
new keys' ORDER off the written text, since a parsed `Value` sorts them.
**Nothing that checks the version writes the current number as a
literal**, so a bump edits `format.rs` (and `format_history.rs`'s paragraph)
and the header and no test or proof:
- The "one past the current version, refused" tests in
  `core/tests/schema_v3.rs` and `core/tests/model_tests.rs` compute
  `RC_FORMAT_VERSION + 1` and assert the refusal's whole message with
  both numbers.
- `schema_v3.rs`'s `the_header_states_the_same_format_version_as_the_core`
  holds the header's `#define` to `format.rs`'s constant, so a bump that
  moves only one of them fails `make test`.
- The schema tests' and `model_tests.rs`'s `/version` assertions read
  `RC_FORMAT_VERSION`; `schema_v10.rs`'s byte-for-byte round trips rewrite
  the fixture's version line through its `current()` helper.
- The proof scripts (`tools/proof/*_proof.py`) read the HEADER's number
  through a `format_version()` helper. `phase9`'s "one past" fixture is
  `format_version() + 1`, and its every-version loop runs up to the current
  version. A proof that expected a literal would fail weeks later, in
  someone else's session, with nothing pointing at the bump.

A fixture's own version (`e2_proof.py`'s `VERSION = 8`, a
`schema_vN.rs`'s older files) is a literal on purpose. One claim still
moves with the schema rather than the number: when a bump appends a key to
the video object, `schema_v4.rs`'s text assertion about what follows
`obscure` fails in `make test` and names the new neighbour.

**Tests.** All tests are black-box in `core/tests/` (no `#[cfg(test)]` in
`src/`), exercised **through the FFI** wherever possible, and verified
against independently written oracles — never golden files. Shared helpers
live in `tests/common/` (`content` / `contents` — "the same clips, ids
aside" — is the one spelling of that comparison, used by `nest`'s identity
claim and `scope`'s oracle alike); new feature area = new test file. Every
new export gets at least one test plus inclusion in the null-safety sweep.
Finish Rust work with `cargo fmt` and a clean `make lint`.
