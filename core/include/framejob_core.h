/*
 * framejob_core.h — the ONE contract between the Swift app and the Rust core.
 *
 * Hand-maintained: changing any `rc_*` signature means editing the Rust
 * `ffi_*.rs` file, this header, and `app/Sources/ReelCore.swift` (or the
 * `ReelCore+<Area>.swift` of its area) in lockstep.
 *
 * Conventions, uniform across the surface:
 *
 *  - `RcProject` is an OPAQUE, IMMUTABLE handle. Every operation is pure:
 *    it returns a NEW handle and never mutates its input, so undo on the
 *    Swift side is a stack of handles.
 *  - Every export wraps its body in `catch_unwind`, tolerates NULL inputs,
 *    and never panics on any input.
 *  - Errors report through `char **err_out`: on failure the callee stores a
 *    heap C string there, which the caller frees with `rc_string_free`.
 *    A caught panic reports "internal error: <what>".
 *  - EVERY `char *` returned by this library is freed with `rc_string_free`.
 *  - Complex data crosses as UTF-8 JSON — the project, edit ops, the
 *    composition plan, the frame recipe — which keeps this header small and
 *    gives the MCP agent the same vocabulary. The schemas are the design
 *    spec's sections 5.2 (project), 6 (ops), 7.2 (plan) and 7.3 (recipe);
 *    the op table also lives in the module doc of `core/src/edit.rs`.
 *  - All times are TICKS: i64 at 600000 per second (`RC_TIMESCALE`).
 */

#ifndef FRAMEJOB_CORE_H
#define FRAMEJOB_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Ticks per second. Divides every common frame duration exactly (24, 25,
 * 30, 48, 50, 60, 120 fps and the /1001 rates), and CMTime at this
 * timescale round-trips without loss. */
#define RC_TIMESCALE 600000

/* Bumped by any change to the persisted project schema. The reader accepts
 * every prior version; the writer always writes this one.
 *
 * Version 2 is the M3 schema: nests, filters, reflection, spotlight,
 * reversed media, and audio pan / compressor / noise reduction. Version 3
 * is clip identity: a clip's `name` and `label`, and a track's `solo`.
 * Version 4 is `video.obscure`, the regions of a layer hidden behind a
 * blur or a pixelation. Version 5 is `text.animation`, the reveal a text
 * layer arrives and leaves with. Version 6 is looks: `video.blend`, how a
 * layer combines with the canvas under it, and `shape.gradient`, a ramp
 * that takes precedence over a shape's flat fill. Version 7 is
 * transitions, second pass: a transition's `curve`, how its progress is
 * eased, and `audio`, whether the two clips' sound crosses over at
 * constant power with the picture — plus three appended wipe directions.
 * Version 8 is motion: `video.motion`, up to three preset slots — an
 * entrance, an exit and a continuous motion — that the core turns into
 * placement at render time and never stores the result of.
 * None of the last six needed a migration step — every field they added
 * carries a serde default — but an older build must still refuse the newer
 * file rather than silently drop what it cannot read, which is what the
 * version is for. Version 7's loss would be louder than a drop: a minted
 * transition's eased, crossfading values would come back as the FILE
 * defaults, which mean a different transition rather than none. Version
 * 8's is the quietest of all: a clip whose motion was dropped is still on
 * screen, still placed where it was placed, and simply no longer moves,
 * with nothing left in the file to say it ever did.
 *
 * Version 9 is word captions: on the text group, `case` (a transform
 * applied before layout), `words` (one `{start, end}` per whitespace token
 * of `content`, in clip time) and `word_style` (how the word being said is
 * drawn), in that order, closing the object. All three default, so there
 * is again no migration step; an older build would drop a page's timings,
 * which nothing left in the file could rebuild short of transcribing the
 * audio again. The recipe's `word` and `word_pop` are computed, never
 * stored.
 *
 * Version 10 is graphics: a clip source kind `graphic` and the clip key
 * `graphic` after `shape` — `{name, width, height, in, length, props}`, the
 * module in the package's `graphics/` that draws it, its size, its own
 * timeline and its props in the caller's key order. It defaults to null,
 * so there is no migration step; an older build would drop every graphic
 * clip's description and leave a clip that draws nothing.
 *
 * Version 11 is a copy's original: the media key `original`, last —
 * `{path, bookmark}`, the WebM or Matroska file the app copied into a
 * playable .mov, which the app names, reveals and copies again when the copy
 * is gone. It defaults to null, so there is no migration step; an older
 * build would drop it and leave nothing to copy the media again from.
 *
 * Version 12 is three word-caption looks: `glide` last on
 * `word_style.active_pill` (the plate slides from word to word), and
 * `active_fill` and `pause_dim` last on `word_style`, in that order (the
 * active word fills as it is said; the page's opacity in a pause is
 * `1 - pause_dim`). All three default to off, so there is no migration step
 * and an older page draws as it did; an older build would drop them. The
 * recipe's `word_glide`, `word_fill` and `word_dim` are computed, never
 * stored.
 *
 * Version 13 is a graphic's props as action targets: an action's `end` may
 * carry `graphic: {props, kinds}`, `props` before `kinds`, `kinds` holding
 * each named prop's schema type as set_action_end wrote it. An end is
 * stored as found, so there is no migration step; a version-12 end that
 * already names `graphic` now animates, its colours switching at the end.
 * An older build would draw every animated prop held at its start.
 *
 * Version 14 is the matte track: `matte` after `solo` on a track — `none`,
 * `alpha`, `alpha_inverted`, `luma` or `luma_inverted` — written only when
 * it is not `none`, so an ordinary track writes the text it did. The
 * default is `none`, so there is no migration step; an older build would
 * drop the key and draw a matte track's clips over the picture they cut.
 *
 * Version 15 is grading (spec §11 GR-2..GR-9): tone, nine keys on
 * `video.color` after `hue`, each written only when not 0, the `adjustment`
 * source kind (GR-6), which a build that does not know it refuses as an
 * unknown variant, and `video.look` (GR-7), written only when a clip has a
 * look, and the `lut` kinds (GR-8): the media kind `lut` and the look kind
 * `lut` with its `media` key, new variants an older build refuses by name.
 * A file numbered 1015 (the grading branch's builds, GR-9) is read as 15 by
 * one migration step.
 *
 * Version 16 is the wheels (spec §11 GR-11): `video.wheels {lift, gamma,
 * gain}`, each `{x, y, master}`, every key written only when not 0 and a
 * neutral wheel not at all, so an unwheeled project writes the text it did;
 * the reader's default is 0, so there is no migration step.
 *
 * Version 17 is the curves (spec §11 GR-12): `video.curves {master, red,
 * green, blue}`, each a list of 2–16 `[x, y]` points, a channel written only
 * when not the identity and the key not at all when all four are, so an
 * uncurved project writes the text it did; the reader's default is the
 * identity, so there is no migration step.
 *
 * Version 18 is the qualifier (spec §11 GR-13): `video.qualifier {hue,
 * saturation, luma, invert}` on an adjustment clip — `hue {center, width,
 * softness}` in degrees, `saturation` and `luma {low, high, softness}` in
 * 0…1, each absent when off, `invert` written only when true — the key not
 * written at all when neutral, so an unqualified project writes the text it
 * did; the reader's default is neutral, so there is no migration step.
 *
 * Version 19 is camera log (spec §11 GR-16): `media.color {log, gamut, lut,
 * detected}`, written only when set — `log` one of `apple_log`, `slog3`,
 * `vlog`, `apple_log2`, `gamut` the camera gamut it pairs with, `lut` a
 * `lut` media converting the file instead, `detected` only when true — so a
 * project with no Camera Log writes the text it did; the reader's default is
 * none, so there is no migration step.
 *
 * Version 20 is the hue curves (spec §11 GR-32): `video.curves` gains
 * `hue_hue` (a shift in degrees, -180…180) and `hue_sat` (a gain, 0…2),
 * each a list of 2–16 `[hue, value]` points with 0 ≤ hue < 360, a channel
 * written only when not the identity, so a project with no hue curve writes
 * the text it did; the reader's default is the identity, so there is no
 * migration step.
 *
 * Version 21 is the qualifier's cleanup blur (spec §11 GR-35):
 * `video.qualifier` gains `blur`, 0…1, written only when above 0, so a
 * project with no blurred qualifier writes the text it did; the reader's
 * default is 0, so there is no migration step.
 *
 * Version 22 is a PQ file's HDR10 peak (spec §11 HD-12): `media.color.pq
 * {file, from, peak}`, after `detected` — `file` the peak import read in
 * whole cd/m², `from` `max_cll` or `mastering_display` (exactly when `file`
 * is), `peak` the person's override (1–10000) — each written only when set,
 * `{}` for a PQ file whose import read nothing, and `pq` only on a PQ file's
 * media, so a project with none writes the text it did; the reader's default
 * is none, so there is no migration step.
 *
 * Version 23 is the project's dynamic range (spec §11 HD-2, HD-13):
 * `canvas.output`, `sdr` or `hlg`, after `timecode_frames`, written only when
 * `hlg`, so an SDR project writes the text it did; the reader's default is
 * `sdr`, so there is no migration step.
 *
 * Version 24 is the canvas's blending (spec §11 GR-18, HD-9, HD-16):
 * `canvas.blending`, `encoded` or `linear`, after `output`, written only when
 * `linear`, so every other project writes the text it did; the reader's
 * default is `encoded`, so there is no migration step.
 *
 * Version 25 is Canon Log 2 and Canon Log 3 (spec §11 HD-17): `media.color`'s
 * `log` gains `canon_log2` and `canon_log3`, and its `gamut` `cinema_gamut`,
 * each Canon curve pairing with `cinema_gamut` (the default) or `bt2020`; no
 * key moves, so every other project writes the text it did, and there is no
 * migration step.
 *
 * Version 26 is a PQ still's HDR10 peak (spec §11 HD-20 (b)): an image media
 * whose decoded space is PQ-based carries `media.color.pq` as a PQ video's
 * does, read from its PNG cLLI/mDCV or HEIF/AVIF clli/mdcv, and takes `peak`;
 * no key moves, so every other project writes the text it did, and there is
 * no migration step.
 *
 * Version 27 is a clip's rate as an action target (spec §11 SR-10):
 * `actions[].end.speed`, a number beside the end's groups, which a media clip
 * ramps to along the action's curve and holds after; no key moves, so every
 * project without one writes the text it did, and there is no migration step.
 * An older build would play a ramp at the clip's base rate and lose nothing
 * visible on save, so it must refuse the file.
 *
 * Version 28 is a linked pair (spec §11 AU-90): `clips[].linked`, the id of
 * the clip a clip is linked to, after `label`, written only when set, which
 * Detach Audio's picture and sound carry for each other. A link is mutual and
 * inside one container, and a one-sided one is refused on open; no key moves,
 * so every project without one writes the text it did, and there is no
 * migration step. An older build would drop the link on save, so it must
 * refuse the file.
 *
 * Version 29 is ducking by speech and fade shapes (spec §11 AU-110..AU-116):
 * `media.speech`, `audio.duck`'s `mode`, `pre_roll` and `hold`,
 * `audio.fade_in_shape` and `fade_out_shape`, and `transition_in.audio_shape`,
 * each written only when not its default, so every other project writes the
 * text it did, and there is no migration step.
 *
 * Version 30 is the clip limiter (spec §11 AU-21): `audio.limiter`,
 * `{ceiling_db, release}` after `fade_out_shape`, written only when set, so
 * every project without one writes the text it did; the reader's default is
 * none, so there is no migration step.
 *
 * Version 31 is voice isolation (spec §11 AU-50): `audio.isolation`, after
 * `limiter`, written only when not 0, so every other project writes the text
 * it did, and there is no migration step.
 *
 * Version 32 is EQ, hum and channels (spec §11 AU-37): `audio.eq` and
 * `audio.hum`, each written only when set, and `audio.channels`, written
 * only when not `both`; no migration step.
 *
 * Version 33 is the gate and de-esser (spec §11 AU-46): `audio.gate` and
 * `audio.de_esser`, each written only when set; no migration step.
 *
 * Version 34 is voice effects (spec §11 AU-140): `audio.voice`, after
 * `de_esser`, written only when set; no migration step.
 *
 * Version 35 is a track's volume and pan (spec §11 AU-102): `tracks[].volume`
 * and `tracks[].pan`, after `matte`, each written only when not its default;
 * no migration step.
 *
 * Version 36 is a track's compressor and limiter (spec §11 AU-150):
 * `tracks[].compressor` and `tracks[].limiter`, after `pan`, each written
 * only when set; no migration step.
 *
 * Version 37 is the leveller (spec §11 AU-66): `audio.leveller`, after
 * `voice`, written only when set; no migration step.
 *
 * Version 38 is the cursor (spec §11 CU-30, CU-39): `media[].cursor`, after
 * `speech`, and `video.cursor`, after `look`, each written only when set; no
 * migration step.
 *
 * Version 39 is the cutout (spec §11 CO-20): `video.cutout`, after `cursor`,
 * written only when set; no migration step.
 *
 * Version 40 is Behind Subject (spec §11 CO-52): `video.behind_subject`,
 * after `cutout`, written only when true; no migration step.
 *
 * Version 41 is a picture's cutout (spec §11 CO-100): `video.cutout.subject`
 * may be `foreground` (an image clip's only); no new key, no migration
 * step.
 *
 * Version 42 is motion blur (spec §11 CU-113): `video.motion_blur`, after
 * `behind_subject`, written only above 0; no migration step.
 *
 * Version 43 is hide while silent (spec §11 CO-90): `video.hide_silent`,
 * `{media, pre_roll, hold, fade}` after `motion_blur`, written only when set;
 * no migration step.
 *
 * Version 44 is the smooth action curve (spec §11 ST-9): an action's `curve`
 * may be `smooth`; no new key, no migration step.
 *
 * Version 45 is Film in 3D (spec §11 ST-5): `video.stage`, `{target, framing,
 * tilt, turn, roll, lens}` after `hide_silent`, written only when set; no
 * migration step.
 *
 * Version 46 is depth of field (spec §11 ST-5): `video.stage` gains `focus`
 * (`null` or `{x, y}`), `f_number` and `dof` after `lens`; no migration step.
 *
 * Version 47 is the 3D look (spec §11 ST-5): `video.stage` gains `light`,
 * `brightness`, `bloom`, `exposure` and `shoulder` after `dof`; no migration
 * step.
 *
 * Version 48 measures `video.obscure` and `video.spotlight` from the centre of
 * the whole picture, not the cropped one (spec §11 #827); no key changes, and
 * an older file's numbers are converted on read.
 *
 * Version 49 is a written filter on a clip (spec §11 WF-16): a `video.filters`
 * entry may be `{kind: "custom", filter, settings}`; no migration step. 50 and
 * above, 1014 included, are newer. */
#define RC_FORMAT_VERSION 49

/* Reader caps enforced by the writer, so every file this build produces can
 * be read back (the `MAX_*` constants in core/src/format.rs). A nest's tracks and clips
 * count toward the same two caps as the timeline's. */
#define RC_MAX_CLIPS 4096
#define RC_MAX_TRACKS 64
#define RC_MAX_MARKERS 1024
#define RC_MAX_NEST_DEPTH 8

typedef struct RcProject RcProject;

/* ---------------------------------------------------------------- memory */

/* Frees any string this library returned (results and `err_out` messages).
 * NULL-tolerant. */
void rc_string_free(char *s);

/* --------------------------------------------------------------- project */

/* A new empty project: one track, no media, no clips. Returns NULL for a
 * zero dimension or a zero fps numerator/denominator. */
RcProject *rc_project_new(uint32_t width, uint32_t height, uint32_t fps_num, uint32_t fps_den);

/* Parses project JSON of ANY format version this build knows. NULL with a
 * message through `err_out` on malformed or out-of-cap input. */
RcProject *rc_project_from_json(const char *json, char **err_out);

/* The project as JSON at RC_FORMAT_VERSION. NULL only for a NULL project. */
char *rc_project_to_json(const RcProject *p);

/* Deep-copies the handle. NULL-tolerant. */
RcProject *rc_project_clone(const RcProject *p);

/* The project INSIDE nest `nest_id`, as a new handle: its tracks and clips at
 * the top level, its frozen size as the canvas, the parent's rate, media,
 * nests and next id, and no markers. The SAME view an op carrying
 * `"scope": nest_id` is applied to (core/src/scope.rs), so what the host
 * draws from this handle and what its edits land in cannot disagree.
 *
 * The READ half of a scope: the host plays, plans, renders and snapshots a
 * nest through this handle while every edit still goes to the PARENT handle
 * with `scope` set. Applying an op to this handle edits the view rather than
 * the document, which is not what any caller wants; nothing enforces it.
 *
 * NULL with a message through `err_out` for a NULL project or a nest id this
 * project has not got ("no nest with id N"). There is no "valid but changes
 * nothing" case here, so a NULL return ALWAYS carries a message. The handle
 * is freed with rc_project_free. */
RcProject *rc_project_scoped(const RcProject *p, uint32_t nest_id, char **err_out);

void rc_project_free(RcProject *p);

/* ----------------------------------------------------------------- edits */

/* THE one edit entry point. `op` is `{"op": "<name>", ...args}` — the table
 * in the module doc of core/src/edit.rs and spec section 6.
 *
 * One key of that object is NOT an argument: `"scope"`, an optional nest id
 * (core/src/scope.rs, spec section 6). With it the op is applied INSIDE that
 * nest — its tracks and clips at the top level, its own zero as time zero —
 * and the result is still a whole project, so undo stays a stack of these
 * handles. Absent and null both mean the timeline. Twelve ops have no meaning
 * in a nest and are an error naming themselves and it (the three marker ops,
 * set_canvas, the six media ops, add_adjustment_clip and keep_range), as is
 * set_track with a compressor or a limiter, and a scoped op has a WIDER error
 * arm than an unscoped one: the clip and track caps and the nesting depth are
 * document-wide and invisible from inside a nest, so an op can be valid
 * against the nest and still come back "too many clips", "too many tracks" or
 * "nests are more than 8 deep at nest N". A caller must not assume a valid
 * scoped edit landed.
 *
 * Returns a NEW project on success. Returns NULL in three distinguishable
 * cases, which is why there are two message channels and not one:
 *   - NEITHER written (both still NULL): the op is valid and nothing needed
 *     to change — an identity edit. The caller registers NO undo step (an
 *     identity edit that registered one is a phantom undo step), and tells
 *     its own caller only that: a rule named here would be a rule the caller
 *     did not break.
 *   - `*reason_out` SET: a rule refused the op, and this is that rule's own
 *     sentence, naming what the caller could act on ("clips 3 and 4 would
 *     overlap by 8000 ticks, more than half of the shorter clip (6000
 *     ticks)"). Still NO undo step, and NOT an error: the project is exactly
 *     as it was, and the UI beeps or animates the gesture back.
 *   - `*err_out` SET: the op or its arguments are invalid.
 * The two channels are never both written, and `reason_out` may be NULL for
 * a caller that does not want the sentence. The caller must therefore
 * initialise its `char *err = NULL; char *reason = NULL;` before the call
 * and test both after a NULL return. Either message is freed with
 * rc_string_free. */
RcProject *rc_project_apply(const RcProject *p, const char *op, char **err_out,
                            char **reason_out);

/* Every op name `rc_project_apply` accepts, as a JSON array of strings in
 * the order of that table. The host reads it to check its MCP tool catalog
 * covers the whole table; the core owns the list so no copy can drift from
 * it. Never NULL. */
char *rc_op_names(void);

/* Every op's ARGUMENTS as JSON Schema: a JSON object mapping each name
 * rc_op_names reports to
 *   {"type": "object", "properties": {...}, "required": [...]}
 * for that op, with one property per argument — an id is an integer with a
 * minimum of 0, ticks an integer (a delta is negative), a closed vocabulary
 * a string with its members enumerated, and a caller-authored patch an
 * object with NO declared properties, because the core is the one validator
 * of what a patch may carry and this says only that an object belongs there.
 *
 * The host merges its own PROSE over this to build its MCP tool schemas: the
 * core says what an argument is, the host says what it is for. The envelope's
 * "scope" is not an argument of any op and is in no schema here; the host
 * injects it, as it does "project".
 *
 * A query — no handle, nothing persisted changes, and never NULL. */
char *rc_op_schemas(void);

/* Every number about a clip's speed, as a JSON object:
 *   {"min":0.1,"max":1000.0,"audio_max":12.0}
 * "min"/"max" are the range set_speed clamps to and the reader refuses
 * outside; "audio_max" is the speed above which the composition plan leaves
 * a clip's audio out, in both pitch modes (spec §11 #190). The core
 * is the one home of these numbers; the host reads them here.
 *
 * A query — no handle, nothing persisted changes, and never NULL. Freed with
 * rc_string_free. */
char *rc_speed_limits(void);

/* --------------------------------------------------------------- queries */

/* End of the last clip, in ticks. 0 for an empty project or NULL. */
int64_t rc_project_duration(const RcProject *p);

/* The composition plan (spec 7.2): what Swift builds an AVMutableComposition,
 * AVMutableAudioMix and AVVideoComposition.Configuration from. Swift asks for this
 * after every edit and rebuilds ONLY when the JSON differs from the current
 * plan — the plan holds exactly the structural facts. A project with a
 * speech duck (format 29, spec §11 AU-113) adds a top-level "ducks":
 * [{"clip": id, "ramps": [ramp, ...]}], one per speech ducker, its own
 * multiplier over its widened spans, for the timeline's line; the key is
 * absent when there is none. */
char *rc_project_composition_plan(const RcProject *p);

/* The frame recipe at time `t` (spec 7.3): the back-to-front layer list with
 * every property already evaluated through actions. Asked once per composed
 * frame, and by the canvas overlay for hit-testing and handles. */
char *rc_project_frame_recipe(const RcProject *p, int64_t t);

/* The same recipe, with the caller's OPTIONS. `opts_json` is
 * {"burn_in_timecode": bool, "ungraded": bool, "selection": clip id,
 * "behind": clip id, "dynamic_range": "hlg" | "pq" | "sdr"} (any key may be
 * absent) —
 * or NULL, which is the defaults and is exactly what rc_project_frame_recipe
 * asks for, the two being one implementation.
 *
 * `ungraded` (spec 11 GR-4) writes every layer's `color` neutral — all
 * thirteen keys — and its `wheels` neutral — all nine (spec 11 GR-11) —
 * nested and matte layers included, and adds no layer. It keeps a qualifier
 * (spec 11 GR-13).
 *
 * `selection` (spec 11 GR-13) marks that top-level adjustment clip's layer
 * (`"selection": true` in its source: the compositor writes its qualifier's
 * selection as grey) and leaves out every layer in front of it that is not
 * drawn into a matte; when no such layer is on the frame there are no layers
 * and the background is black. `behind` leaves out that layer and the same
 * layers in front of it (none found: the recipe unchanged) — the picture the
 * clip reads. A clip id is a whole number; anything else is OFF.
 *
 * `dynamic_range` (spec 11 HD-14) is the picture an HLG project is drawn as:
 * `sdr` (its SDR version) or `pq` (HDR10) adds `"dynamic_range"` to the
 * recipe's canvas after `output`, which the compositor's output pass reads;
 * `hlg`, and every SDR project, add nothing.
 *
 * `burn_in_timecode` APPENDS a text layer (so, last: topmost) showing the
 * project timecode at `t`, spelled by the document's own timecode_frames, in
 * a monospaced face on a backdrop, placed at a fraction of the canvas height
 * below its centre — the core stores no measured text size (spec 5.3, 11), so
 * a burn-in cannot be anchored to the bottom EDGE of the frame. It is
 * non-drop, like every timecode this library formats, and on an in/out range
 * export it reads PROJECT time rather than the time in the file.
 *
 * The option lives here rather than in rc_export_settings' overrides because
 * an unknown override key is IGNORED, so an option posted that way would
 * vanish and an export would report success on an un-burnt file. It changes
 * the picture, so it travels with the description of the picture.
 *
 * An `opts_json` that is not JSON answers NULL — a query has no err_out. A
 * key that is absent, of the wrong type, or in a document that is not an
 * object simply means OFF, so a caller that spells one wrong gets the frame
 * it would have got before the option existed rather than a black one. */
char *rc_project_frame_recipe_opts(const RcProject *p, int64_t t, const char *opts_json);

/* One clip's evaluated properties at time `t` (project time), for the
 * inspector. NULL if the clip id is unknown. */
char *rc_project_clip_state(const RcProject *p, uint32_t clip, int64_t t);

/* A media clip's source map (spec §11 SR-20 (a)), compact JSON:
 * {"ramped":bool,"map":[[clip_tick,source_tick],...]}. A ramped clip's map is
 * its plan audio segment's ramp map; a constant clip's is two points,
 * [[0,in],[duration,in+length]], `in` clamped into the file. A ramped clip's
 * answer also carries "rate":[[clip_tick,rate],...], its rate profile (piece
 * edges and 33 samples per ramp piece, spec §11 SR-26); a constant clip's has
 * no "rate" key. NULL for a NULL
 * project, an unknown clip id, a clip that is not a media clip, or one whose
 * media is gone. */
char *rc_project_source_map(const RcProject *p, uint32_t clip);

/* The face-to-microphone match `reframe_clip {follow: speaker}` would make on
 * `clip` (spec §11 VR-65), for Make Vertical's sheet to confirm. `args_json` is
 * {"mics":[id,…],"subjects":{…}}, `subjects` as reframe_clip reads them (its
 * strict reader and check_subjects). Compact JSON
 * {"faces":[{"face":1,"x":0.42,"samples":600},…],"agreement":[[r,…],…]
 * ([mic][face]),"assignment":[face per mic],"sure":bool}; with fewer faces than
 * mics {"faces":[],"agreement":[],"assignment":[],"sure":false}. NULL for a NULL
 * project or args, an unknown clip, a clip that is not a media clip, malformed
 * or failing args, or mics empty or over 4. Free with rc_string_free. */
char *rc_project_speaker_match(const RcProject *p, uint32_t clip, const char *args_json);

/* Snap candidates for a timeline drag: a JSON object with sorted tick
 * arrays. `exclude_clips_json` is a JSON array of clip ids to omit (the
 * clips being dragged), or NULL for none. */
char *rc_project_snap_candidates(const RcProject *p, const char *exclude_clips_json);

/* Nearest candidate to `t` within `threshold` ticks, else `t`. `candidates_json`
 * is a JSON array of ticks. `snapped_out` (optional) reports whether a
 * candidate was taken. */
int64_t rc_snap_resolve(const char *candidates_json, int64_t t, int64_t threshold,
                        bool *snapped_out);

/* ------------------------------------------------------------------ time */

/* Rounds `t` to the nearest frame boundary of `fps_num`/`fps_den`. Returns
 * `t` unchanged for a degenerate rate. */
int64_t rc_time_snap_to_frame(int64_t t, uint32_t fps_num, uint32_t fps_den);

/* Timecode: "HH:MM:SS:FF" when `frames` (non-drop at an NTSC rate, real
 * seconds at any other fractional rate, spec §11 #532), else
 * "HH:MM:SS.mmm". Negative times get a leading '-'. */
char *rc_timecode_format(int64_t t, uint32_t fps_num, uint32_t fps_den, bool frames);

/* Parses "HH:MM:SS:FF", "MM:SS", "SS.sss" and "HH:MM:SS.mmm" into ticks.
 * false (and `*out` untouched) when the text is not a time. */
bool rc_timecode_parse(const char *s, uint32_t fps_num, uint32_t fps_den, int64_t *out);

/* ---------------------------------------------------------------- colour */

/* A CSS colour (spec §11 G-12) as lowercase "#rrggbb", or "#rrggbbaa" when not opaque — what a
   stored `color` prop holds. NULL when `text` is NULL or G-12 refuses it. Freed with rc_string_free. */
char *rc_normalise_color(const char *text);

/* ---------------------------------------------------------------- export */

/* The export presets as a JSON array (spec 7.8), in menu order: one row per
   ENCODING — a container and a codec — with no size of its own, so that an
   export is at the document's size unless a size is asked for. The two
   image formats are the exception and carry the cap 7.8 argues. The FIRST
   row is the default the export sheet opens on.

   Three of the rows are audio only: `audio_m4a` (AAC) is what you send,
   and `audio_wav` / `audio_aiff` are LPCM at 48 kHz, 16-bit or 24 (their
   rows alone list `audio_bits`, [16, 24], spec 11 AU-29; all three list
   `stems`, ["tracks", "names"], spec 11 AU-108) — what you hand
   to somebody else's tool, where a second lossy generation is the one
   thing you cannot take back. A row's `avf_preset` means only
   "AVFoundation can write this row": `null` is what routes an export to
   the frame-by-frame ImageIO writer (the two image formats), and since
   AVFoundation publishes no LPCM export preset the two new rows repeat the
   M4A row's name rather than carrying a null that would hand a WAV to the
   image writer. Read it as a record, never as an instruction.

   One row, `av1` (spec 11 CX-12, CX-14), is encoded at 10 bits by a library
   bundled in the app rather than by AVFoundation, which still writes its
   MP4 (its `avf_preset` is the passthrough name, a record): it and
   `av1_webm` alone carry `writer` ("svt_av1", the encoder route) and
   `encoder_speeds` (["faster",
   "balanced", "smaller"], the speeds its `encoder_speed` override takes),
   and like `hevc_10bit`, `prores_422` and `prores_4444` it carries `hdr`
   (spec 11 HD-14). `av1_webm` (spec 11 CX-15) is the same encoding in a
   WebM the core writes (`rc_webm_*`), with Opus sound: it carries the same
   `writer`, `encoder_speeds` and `hdr`, and its passthrough `avf_preset`
   records that the composition is read back through AVFoundation.
   `vp9_webm` (spec 11 CX-16) is VP9 from bundled libvpx in that WebM, 8-bit
   for an SDR picture and 10-bit for HLG and PQ: it carries `hdr` and
   `writer` ("libvpx") and no `encoder_speeds`, libvpx having one speed.
   `vp9_alpha_webm` (spec 11 CX-17) is the same 8-bit VP9 with a second
   libvpx stream of its alpha in that WebM: it carries `writer` ("libvpx"),
   no `encoder_speeds` and no `hdr` (an HLG project writes its SDR version). */
char *rc_export_presets(void);

/* The output sizes the export sheet offers for `preset_id` against this
   project, as a JSON array of {id, name, width, height} in menu order. The
   FIRST row is the default: the document's own size ("document"), or for an
   image format its cap ("preset"). On a row that needs even pixel dimensions
   — every row AVFoundation writes but `prores_4444` — the "document" row
   holds the canvas with an odd edge made one pixel smaller, the size the
   file will have, and is named "Document (even)" when that is not the
   canvas's own size; everywhere else it is named "Document size" and is the
   canvas as it is (spec §11 G-33). After it come the standard sizes fitted to
   the document's aspect — "2160p" (named 4K), "1440p", "1080p", "720p": the
   number is the SHORT edge, the long edge follows the document, rounded to
   even. On an image format every row's numbers are the canvas fitted inside
   that box, never upscaled — the size the file will have. A row may repeat an
   earlier row's numbers (a 1920 × 1080 document's "1080p" is its own size)
   and is listed anyway, since an id must mean the same thing on every
   document; the sheet hides repeats. NULL with a message through `err_out`
   for a NULL project, a NULL `preset_id`, or an unknown preset. */
char *rc_export_sizes(const RcProject *p, const char *preset_id, char **err_out);

/* A preset plus optional `overrides_json` resolved against the project into
 * concrete settings. NULL with a message through `err_out` for an unknown
 * preset or bad overrides.
 *
 * The overrides are `width` and `height` in pixels (each strictly
 * positive, and each alone leaves the other the document's), `fps`,
 * `range`, `optimize_for_network`, the two bitrates in bits per second
 * (`video_bitrate`, `audio_bitrate`) and the two loudness figures
 * (`loudness_lufs`, the integrated target an export is normalised to,
 * -70..0; `peak_dbtp`, the true-peak ceiling of the export's master
 * limiter, -20..0, spec 11 AU-27) and `dynamic_range` ("hlg", "pq" or "sdr", spec 11 HD-14: an
 * HLG project's 10-bit rows default to hlg, its other video rows write sdr
 * and refuse hlg and pq, and an SDR project refuses hlg and pq) and
 * `encoder_speed` ("faster", "balanced" or "smaller", spec 11 CX-12: taken
 * only by a row whose preset lists encoder speeds, balanced there when
 * absent, and an error naming the row on any other) and `audio_bits` (16
 * or 24, spec 11 AU-29: taken only by the WAV and AIFF rows, whose
 * presets list the depths, 16 there when absent, and an error naming the
 * row on any other) and `stems` ("tracks" or "names", spec 11 AU-108:
 * taken only by the three audio rows, whose presets list the modes, and an
 * error naming the row on any other; refused when no track is heard). Absent
 * and explicit null both mean "use the preset", an unknown key is ignored
 * so a newer UI still gets an export, and a value out of range or of the
 * wrong type is an error naming the key and the value. Either loudness key
 * may come alone: the ceiling is the master limiter's, which every export
 * with sound runs, −1 dBTP when not asked. Neither loudness key appears in
 * the resolved settings unless it was asked for.
 *
 * Note what is NOT in that list: there is no `size` key. A size is two
 * numbers here. `rc_export_sizes`' row ids ("1080p", "document") are the
 * SHEET's vocabulary and a caller resolves one into `width` and `height`
 * before calling this.
 *
 * The paragraph above is checked rather than trusted: `core/tests/export.rs`
 * reads its backticked keys back out of THIS file and sends each one a
 * value no reader accepts, so a key named there that nothing reads fails
 * the suite. It has to be checked, because the ignore-unknown rule is
 * exactly what makes a wrong name silent — settings that resolve, at the
 * document's size, reported ok.
 *
 * The resolved `width` and `height` are the size the FILE will have, which
 * is not always the pair that was asked for. On a row that needs even pixel
 * dimensions (every row AVFoundation writes but `prores_4444`) an odd edge
 * comes back one pixel smaller and an edge below 2 comes back 2, whether it
 * was the canvas's or an override's; on the two image formats the pair is
 * the canvas fitted inside the size, never upscaled; `prores_4444` answers
 * the pair as it stands, odd or not (spec §11 G-33). So a caller prints
 * these two numbers and never the ones it sent.
 *
 * One key of the RESOLVED settings needs its meaning stated, because the
 * obvious reading of the name is the wrong one: `alpha` is a capability of
 * the ENCODING — "this row carries an alpha channel" — and is true for
 * `prores_4444`, `hevc_alpha`, `vp9_alpha_webm` and `apng`, and for nothing
 * else. It is not
 * "this project's canvas is translucent". `gif` is false and `apng` is true
 * although both can show a transparent pixel: APNG has a real fourth
 * channel and a pixel may be any fraction of opaque, while a GIF
 * nominates ONE palette index as transparent and has no partial value to
 * store, so a soft edge against nothing comes out hard.
 * The settings are one flat object with the same shape for every row, so a
 * project-derived flag would report it true on an H.264, a GIF and a WAV,
 * none of which has anywhere to put a fourth channel; it is the same kind
 * of fact as `audio`, which says what the CONTAINER can hold and not
 * whether this timeline has any sound in it. A transparent canvas exported
 * through any other row is composited onto black.
 *
 * In an HLG project every video row's settings carry `color`, the picture it
 * writes: "hlg", "pq" or "sdr" (spec 11 HD-14); an SDR project's and an
 * audio row's never do.
 *
 * A row a bundled encoder writes (`av1`, `av1_webm`, `vp9_webm`,
 * `vp9_alpha_webm`, spec 11 CX-12, CX-16, CX-17) adds `writer` at the end
 * ("svt_av1" or "libvpx"), and the two AV1 rows then `encoder_speed` (the
 * speed asked, else "balanced"); no other row's settings carry either key,
 * and the two VP9 rows' carry no speed. `audio_wav` and `audio_aiff` add
 * `audio_bits` at the end (the depth asked, else 16); no other row's
 * settings carry it. An audio row asked for `stems` ends with `stems`, the
 * mode resolved to `[{name, tracks}]`: each file's name and the timeline
 * track ids it holds, in order; without it the settings carry no key. */
char *rc_export_settings(const RcProject *p, const char *preset_id, const char *overrides_json,
                         char **err_out);

/* -------------------------------------------------------------- graphics */

/* The motion-graphics engine (road map 10 §5e), linked from the `graphic`
 * crate through `core/src/ffi_graphic.rs`, the one module that names it.
 *
 * `RcGraphicLibrary` is a font and asset set being BUILT: `add_font` and
 * `add_asset` fill it until the first `rc_graphic_compile` or
 * `rc_graphic_rasterize` against it FREEZES it, after which an add answers
 * false with `err_out` = "the library is frozen: a graphic was compiled or
 * a frame drawn against it; build a new one". So a library never changes
 * under a compiled graphic. `RcGraphic` is one compiled module; it keeps the
 * library's fonts alive, so the two may be freed in either order.
 *
 * `diag_out` is NULL or a JSON ARRAY of Diagnostics, each
 * {"level","message","line","column","frame"} in that order (an absent
 * position is null). On failure it always holds exactly ONE error: the
 * engine's own, or the FFI's for an argument it could not read ("library
 * is NULL", "name is NULL", "source is NULL", "graphic is NULL", "svg is
 * NULL", "out_bgra is NULL", "ctx_json is NULL", "props_json is not JSON:
 * …", "ctx_json is not JSON: …", "height × stride overflows"), or
 * "internal error: <what>" for a caught panic. On success it is written only
 * when there are warnings. NULL `diag_out` and `err_out` are tolerated; every
 * `char *` here is freed with `rc_string_free`. */
typedef struct RcGraphicLibrary RcGraphicLibrary;
typedef struct RcGraphic RcGraphic;

/* The largest width or height a graphic draws at, in pixels (G-7): the
 * engine's `MAX_SIDE` and the core's `GRAPHIC_MAX_SIDE`, which
 * core/tests/graphic_ffi.rs pins equal to this. The app reads it as
 * `GraphicLibrary.maxSide`. */
#define RC_GRAPHIC_MAX_SIDE 8192

/* A new, empty library. Never NULL. */
RcGraphicLibrary *rc_graphic_library_new(void);

/* Adds one font file's bytes. False with `err_out` for a NULL argument
 * ("bytes is NULL"), bytes that load no face ("font bytes loaded no face"),
 * or a frozen library. */
bool rc_graphic_library_add_font(RcGraphicLibrary *lib, const uint8_t *bytes, size_t len,
                                 char **err_out);

/* Adds one asset under `name`, the string an `<image href>` names. False with
 * `err_out` for a NULL argument, an empty name ("name is empty"), a name
 * already added ("asset \"<name>\" is already in the library"), or a frozen
 * library. */
bool rc_graphic_library_add_asset(RcGraphicLibrary *lib, const char *name, const uint8_t *bytes,
                                  size_t len, char **err_out);

/* The frozen library's families as a JSON array of strings, sorted and
 * deduplicated — the exact names a `font-family` must match (freezes the
 * library as a compile would). NULL only for NULL. */
char *rc_graphic_library_families(const RcGraphicLibrary *lib);

/* {"fonts":[<blob index>…],"assets":[<name>…]}: the font blobs whose faces a parse or measure against
 * `lib` selected (directly or as a fallback), and the image assets it resolved. Freezes it. NULL only for NULL.
 * A blob index counts every `add_font` in order; fonts ascend and assets are sorted; cumulative over the
 * library's life (spec §11 G-46 (b)). */
char *rc_graphic_library_usage(const RcGraphicLibrary *lib);

/* Releases a library. NULL-tolerant. */
void rc_graphic_library_free(RcGraphicLibrary *lib);

/* Compiles `source` as the ES module `name` against `lib` (freezing it); its
 * top level runs under a deadline of `budget_ms`. NULL with one error through
 * `diag_out` on failure. Freed with `rc_graphic_free`. */
RcGraphic *rc_graphic_compile(const RcGraphicLibrary *lib, const char *name, const char *source,
                              uint32_t budget_ms, char **diag_out);

/* {"meta":…,"schema":…,"revision":…,"warnings":[…]}: the module's exported
 * meta and schema in its own key order, the SHA-256 of its source as 64 hex
 * digits, and what its top level warned as it loaded, shaped as `diag_out`'s
 * entries ([] when none). NULL only for a NULL graphic. */
char *rc_graphic_describe(const RcGraphic *g);

/* The SVG of `frame`: `props_json` overlaid on the schema's defaults (NULL is
 * `{}`; a value the schema does not take is a warning, and the default is
 * used), `ctx_json` the context object, run under `budget_ms`. NULL with one
 * error through `diag_out` on failure. */
char *rc_graphic_svg(const RcGraphic *g, int64_t frame, const char *props_json,
                     const char *ctx_json, uint32_t budget_ms, char **diag_out);

/* Draws `svg` with `lib`'s fonts and assets (freezing it) into `out_bgra`:
 * `w`×`h` premultiplied BGRA rows `stride` bytes apart; the buffer holds
 * `h × stride` writable bytes, and the bytes past `w × 4` in a row are left
 * untouched. False with one error through `diag_out`, and nothing written,
 * on failure. */
bool rc_graphic_rasterize(const RcGraphicLibrary *lib, const char *svg, uint32_t w, uint32_t h,
                          uint8_t *out_bgra, size_t stride, char **diag_out);

/* The same draw at 16 bits a channel (spec §11 PR-15), for a frame delivered deeper than 8
 * bits: `out_rgba16` takes `w`×`h` premultiplied RGBA rows of native-endian 16-bit values,
 * 65535 as 1, `stride` VALUES apart; the buffer holds `h × stride` values, and the values past
 * `w × 4` in a row are left untouched. A gradient keeps its levels and takes no dither; a
 * filter's region and a luminance mask's coverage are on 8-bit levels. False with one error
 * through `diag_out`, and nothing written, on failure. */
bool rc_graphic_rasterize_deep(const RcGraphicLibrary *lib, const char *svg, uint32_t w,
                               uint32_t h, uint16_t *out_rgba16, size_t stride, char **diag_out);

/* Releases a graphic. NULL-tolerant. */
void rc_graphic_free(RcGraphic *g);

/* The engine's decoded-image cache (spec §11 G-39): sets its limit, trims it least recently
 * used first, and answers the bytes it holds after; 0 empties it. Never fails. */
size_t rc_graphic_image_cache(size_t limit_bytes);

/* Writes the .fjgraphic at `path` (created or truncated). package_json: {"module","title","category",
 * "description":string|null,"app_version","files":[{"path","size"}…]}, each path relative to the project's
 * `graphics/` folder; `data` is the files' bytes concatenated in that order. Answers the manifest.json it wrote
 * (freed with rc_string_free); NULL with a lowercase sentence through err_out, including for a NULL argument.
 * The first file is exactly `<module>.js`, every other `fonts/<n>` or `assets/<n>`; an <n> the package path
 * cannot hold is legalised, the manifest keeping the given name (spec §11 G-46 (c); core/src/graphic_package.rs).
 * Through core/src/ffi_graphic_package.rs, which names no engine type. */
char *rc_graphic_package_write(const char *path, const char *package_json, const uint8_t *data, size_t len,
                               char **err_out);

/* Checks the .fjgraphic held in `data` (`len` bytes) and answers its manifest as JSON (freed with rc_string_free):
 * {"fjgraphic":1,"module","title","category","description":string|null,"app_version","files":[{"path","name","size",
 * "sha256","offset"}…]}, files[0] the module, each offset the byte offset of that file's data in `data`. NULL with a
 * lowercase sentence through err_out, including for a NULL `data`: not a stored zip without Zip64, a damaged entry
 * or CRC-32, a manifest failing its checks or of a newer format, or entries not matching it by path, size or SHA-256
 * (spec §11 G-47 (c); core/src/graphic_package_read.rs). Writes nothing. */
char *rc_graphic_package_read(const uint8_t *data, size_t len, char **err_out);

/* ---------------------------------------------------------------- filter */

/* The check of a written filter (spec §11 WF-9), linked from the `filter`
 * crate through `core/src/ffi_filter.rs`, the one module that names it
 * (WF-11). Nothing reaches the graphics card but what `rc_filter_metal`
 * answers.
 *
 * `RcFilter` is one filter that passed every check. It is immutable: read it
 * and free it from any thread.
 *
 * `diag_out` is NULL or ONE JSON object, {"stage","message","line","column"}
 * in that order: written on every failure, never on success, and freed with
 * `rc_string_free`. `stage` is "manifest", "contract", "parse", "validate",
 * "limits" or "internal"; `message` is a sentence for a person; `line` and
 * `column` count from 1 in the file's own text, the column in bytes, and are
 * null where there is no one place. Stage "internal" is the check's own
 * failure, never the file's: "this filter could not be checked: text is NULL"
 * (a NULL `text` with a `len` above 0), or "…: internal error: checking a
 * filter" for a caught panic. */
typedef struct RcFilter RcFilter;

/* The longest file the check reads, in bytes: the crate's `MAX_BYTES`, which
 * core/tests/filter_ffi.rs pins equal to this. The app reads it as
 * `ReelFilter.maxBytes`. */
#define RC_FILTER_MAX_BYTES 65536

/* Checks the `len` bytes at `text` as one `.fjfilter` file. NULL with the
 * refusal through `diag_out`. NULL `text` with `len` 0 is the empty file,
 * refused in the crate's own sentence. Any thread; the check runs on a 16 MiB
 * thread of its own. Freed with `rc_filter_free`. */
RcFilter *rc_filter_compile(const uint8_t *text, size_t len, char **diag_out);

/* The description as JSON: {"format","name","author","description",
 * "settings","settings_size","vertex","passes","work","bytes","naga"} in that
 * order. NULL only for NULL. */
char *rc_filter_describe(const RcFilter *filter);

/* The filter's Metal text. NULL only for NULL. */
char *rc_filter_metal(const RcFilter *filter);

/* Releases a filter. NULL-tolerant. */
void rc_filter_free(RcFilter *filter);

/* ------------------------------------------------------------- container */

/* A WebM or Matroska file being imported, read as an INDEX (spec §11
 * #216-R) through `core/src/ffi_container.rs`: its first video and first
 * audio track and where each frame's bytes lie, which the app copies
 * unchanged into a QuickTime movie. The file is opened read-only; nothing
 * is decoded. A truncated or damaged Cluster tail ends the index, so a cut
 * file opens shorter.
 *
 * `rc_container_describe` answers, with exactly these keys:
 *   {"doc_type":"webm"|"matroska", "required_bytes":N,
 *    "video":null|{"codec_id","fourcc":"vp09"|"av01"|"avc1"|"hvc1"|"vp08"|null,
 *      "encoded":bool,"width","height","atom":"vpcC"|"av1C"|"avcC"|"hvcC"|null,
 *      "atom_hex","vp9_profile":int|null,"nominal_fps":f64|null,"timescale",
 *      "grid":bool,"samples","bytes","mdcv_hex":null|48 hex,"clli_hex":null|8 hex,
 *      "transfer":int|null,"primaries":int|null,"matrix":int|null,
 *      "stream_matrix":int|null},
 *    "audio":null|{"codec_id","fourcc":"opus"|"vorb"|"aac "|null,"encoded":bool,
 *      "sample_rate","channels","cookie_hex","frames_per_packet":0|1024,
 *      "timescale","samples","bytes"}}
 * A track is null when the file has none or none of its frames. `fourcc`
 * null, or `encoded` (a ContentEncodings element), means the track is not
 * copied: its `samples` and `bytes` are then 0. `required_bytes` is the
 * copied payload + 64 × the copied samples + 16 MiB. `video.timescale` is
 * the one the samples are in NOW: fps num after a `rc_container_retime`
 * that answered true, else the raw timescale (1e9 / TimestampScale when
 * exact, else 1000000). For Vorbis (`"vorb"`, spec §11 #228-V),
 * `sample_rate` and `channels` are the identification header's, and its
 * `fourcc` is null when the headers cannot be read. `transfer`, `primaries`
 * and `matrix` are the Colour element's codes; `mdcv_hex` is its
 * MasteringMetadata as the 24-byte MasteringDisplayColorVolume (G, B, R and
 * the white point as u16 in 0.00002, then the maximum and minimum luminance
 * as u32 in 0.0001 cd/m², big-endian), `clli_hex` its MaxCLL and MaxFALL as
 * the 4-byte ContentLightLevelInfo, each null when the file has none (spec
 * §11 HD-18 (a)). `stream_matrix` is a VP9 track's first keyframe's
 * color_space as a matrix code — 1 for BT.709, 6 for BT.601 and SMPTE 170M,
 * 9 for BT.2020 — and null for any other space, CS_UNKNOWN among them, and for
 * every other codec (spec §11 CX-16 (10)). A sample's times are in its track's `timescale`; samples
 * come in decode order. */
#define RC_CONTAINER_VIDEO 0
#define RC_CONTAINER_AUDIO 1

typedef struct RcContainer RcContainer;

typedef struct RcContainerSample {
    uint64_t offset;
    uint32_t size;
    uint32_t frames; /* audio: samples in this packet (0 = describe's frames_per_packet); video: 0 */
    int64_t pts;
    int64_t dts;
    int64_t duration; /* in the track's describe `timescale` */
    bool sync;
} RcContainerSample;

/* Opens and indexes the whole file at `path`. NULL with a lowercase reason
 * through `err_out` ("path is NULL", "it does not begin with an EBML
 * header", "its DocType is “x”, not webm or matroska", "track N's
 * CodecPrivate is B bytes, over the 1 MiB limit", "track N has laced video
 * Blocks and no DefaultDuration, so its frames have no times", …). Freed
 * with `rc_container_free`. */
RcContainer *rc_container_open(const char *path, char **err_out);

/* The JSON above. NULL only for NULL. */
char *rc_container_describe(const RcContainer *container);

/* Snaps the video to the fps_num/fps_den grid when every frame lies within
 * a quarter frame of a grid point and no two share one: true, `grid` true,
 * frame k at k × fps_den in a timescale of fps_num. Otherwise false and the
 * raw times stay. False for NULL or a term outside 1…UINT32_MAX. Not to be
 * called while another thread reads the container. */
bool rc_container_retime(RcContainer *container, int64_t fps_num, int64_t fps_den);

/* The copied samples of `track` (RC_CONTAINER_VIDEO or RC_CONTAINER_AUDIO);
 * 0 for NULL, another track, or a track not copied. */
uint64_t rc_container_sample_count(const RcContainer *container, uint32_t track);

/* Writes sample `index` of `track` through `out`; false, `out` untouched,
 * for NULL or an index past the count. */
bool rc_container_sample(const RcContainer *container, uint32_t track, uint64_t index,
                         RcContainerSample *out);

/* Rewrites the finished copy at `path` so its one AAC track's edit starts at
 * media time `delay` and its sample table carries a `roll` group of distance
 * -1 (spec §11 #216-R as amended 2026-12-19). True when written; false with a
 * lowercase clause through `err_out` ("its moov is not the file's last box",
 * "it has no AAC track", ...), freed with `rc_string_free`. */
bool rc_container_prime_aac(const char *path, uint32_t delay, char **err_out);

/* Whether the movie at `path` has an AV1 track whose `sdtp` marks a sample
 * depended on by no other (spec §11 #216-S). False for NULL and for a file
 * that is not a movie the core can walk. */
bool rc_container_has_disposable_av1(const char *path);

/* Renames each such `sdtp` of the movie at `path` to `free`, in place: four
 * bytes each, nothing else moved (spec §11 #216-S). True when every such table
 * was renamed (none is no error); false with a lowercase clause through
 * `err_out` ("it has no moov box", ...), freed with `rc_string_free`. */
bool rc_container_drop_disposable_av1(const char *path, char **err_out);

/* Releases a container. NULL-tolerant. */
void rc_container_free(RcContainer *container);

/* ------------------------------------------------------------------ cube */

/* A `.cube` 3D LUT (spec §11 GR-8), parsed by the core so the import probe
 * and the compositor read one file the same way. Read: 3D only,
 * LUT_3D_SIZE 2–65, TITLE, `#` comment lines, blank lines, CRLF, a UTF-8
 * BOM, and DOMAIN_MIN 0 0 0 / DOMAIN_MAX 1 1 1 / LUT_3D_INPUT_RANGE 0 1 (the
 * defaults); table values any finite number. Everything else is refused by
 * a lowercase sentence naming the 1-based line ("line 2: LUT_3D_SIZE 200 is
 * outside 2–65", "line 4: LUT_1D_SIZE is a 1D LUT; only 3D LUTs are read",
 * "line 3: DOMAIN_MIN must be 0 0 0, not 0 0 -0.1", "line 5: unknown
 * keyword FOO", "line 9: FOO comes after the table", "line 3: a second
 * LUT_3D_SIZE", "line 3: DOMAIN_MAX needs 3 numbers", "line 7: \"0.5x\" is
 * not a number", "line 7: nan is not a finite number", "line 7: a table row
 * has 3 numbers, not 2", "no LUT_3D_SIZE line", "LUT_3D_SIZE 33 needs 35937
 * table rows, not 35936", "the file is larger than 32 MB", "the file is not
 * text"). An RcCube is immutable and may be read from any thread. */
#define RC_CUBE_MAX_BYTES 33554432

typedef struct RcCube RcCube;

/* Parses `len` bytes at `bytes`. NULL with the sentence above through
 * `err_out` (or "bytes is NULL"). Freed with `rc_cube_free`. */
RcCube *rc_cube_parse(const uint8_t *bytes, size_t len, char **err_out);

/* Points an axis, 2–65; 0 for NULL. */
uint32_t rc_cube_size(const RcCube *cube);

/* Copies the table into the `count` floats at `out`: size³ rows of red,
 * green, blue, red changing fastest, then green, then blue (a 3D texture's
 * texel order). False, `out` untouched, for NULL or unless count is
 * size³ × 3. */
bool rc_cube_copy_rgb(const RcCube *cube, float *out, size_t count);

/* Releases a LUT. NULL-tolerant. */
void rc_cube_free(RcCube *cube);

/* ---------------------------------------------------------------- cursor */

/* A cursor file (spec §11 CU-9, CU-10): a screen recording's pointer,
 * clicks, scrolls and keys, written by the recorder beside each segment
 * movie and read back through `rc_cursor_open` before it is renamed into
 * place (CU-15). Format v1 is specified by the module doc of
 * core/src/cursor_file.rs: one JSON object, its format and version read
 * before the strict parse, every refusal a lowercase sentence of its own
 * ("the cursor file is version 2; this Frame Job reads cursor files up to
 * version 1", "this is not a Frame Job cursor file: its \"format\" is not
 * \"framejob-cursor\"", "moves.t[3] is 5, before moves.t[2] (9); a
 * column's times never go back", …). An RcCursor holds its prepared paths
 * under a lock; any thread may query it. */
#define RC_CURSOR_FILE_VERSION 1

typedef struct RcCursor RcCursor;

/* Parses and checks `len` bytes at `bytes`. NULL with the sentence through
 * `err_out` (or "bytes is NULL"). Freed with `rc_cursor_free`. */
RcCursor *rc_cursor_open(const uint8_t *bytes, size_t len, char **err_out);

/* Releases a cursor file. NULL-tolerant. */
void rc_cursor_free(RcCursor *cursor);

/* Answers one JSON request against the `n` tracks at `tracks` (spec §11
 * CU-25; the vocabulary is the module doc of core/src/cursor_query.rs):
 * `prepare {smoothing}`, `unprepare {smoothing}`, `state {at, props}`,
 * `image {id}`, `events {from, to, kinds}` and `path {from, to, step,
 * smoothing}`, each reading one track. Ticks are source ticks, positions
 * movie px. `plan_zooms {clips, zoom?, lead?, stay?, follow?, typing?,
 * replace?, from?, to?}` (spec §11 CU-70) reads one track per clip,
 * `tracks[i]` the cursor track of `clips[i]`, and `project`; so does
 * `plan_overlays {clips, duration?, position?, theme?, module, schema?,
 * from?, to?}` (spec §11 CU-84), and `plan_typing {clips, rate?, shortest?,
 * keep_pitch?, from?, to?}` (spec §11 CU-91). `project` is read by those
 * three alone ("plan_zooms needs the project", "plan_overlays needs the
 * project", "plan_typing needs the project" when NULL); the six reads
 * ignore it, so it may be NULL for them. NULL with the
 * sentence through `err_out` on any refusal ("request_json is NULL",
 * "tracks is NULL", "tracks[i] is NULL", "the cursor request at \"<path>\":
 * …", "state reads one cursor track; 2 were given", …). The answer is freed
 * with `rc_string_free`. */
char *rc_cursor_query(const RcCursor *const *tracks, size_t n, const RcProject *project,
                      const char *request_json, char **err_out);

/* ----------------------------------------------------------------- hdr10 */

/* A PQ file's HDR10 peak (spec §11 HD-12), read by the core from the bytes
 * the import probe hands it: `mastering` (the format description's
 * MasteringDisplayColorVolume, 24 bytes of SMPTE ST 2086, the maximum a
 * big-endian u32 at bytes 16-19 in 0.0001 cd/m²) and `content_light` (its
 * ContentLightLevelInfo, 4 bytes of CTA-861.3, MaxCLL a big-endian u16 at
 * bytes 0-1), read when either is given; else `sample`, the first video
 * sample, whose NAL units are prefixed by `nal_length_size` bytes (1, 2 or 4;
 * anything else reads nothing): its prefix SEI before the first VCL unit,
 * payloads 137 and 144. MaxCLL when non-zero, else the mastering maximum
 * rounded to whole cd/m²; above 10000 clamped, 0 none.
 * JSON {"file":N,"from":"max_cll"|"mastering_display"} or {} (nothing
 * read); a NULL pointer or 0 length is absent; NULL only on a caught panic.
 * Freed with rc_string_free. */
char *rc_hdr10_peak(const uint8_t *mastering, size_t mastering_len, const uint8_t *content_light,
                    size_t content_light_len, const uint8_t *sample, size_t sample_len,
                    uint32_t nal_length_size);

/* An AV1 PQ file's HDR10 peak (spec §11 HD-18 (c)), for an `av01` track
 * whose format description carries neither extension: the metadata OBUs of
 * `config` (the `av1C` record; its configOBUs from byte 4, read only when
 * byte 0 is 0x81) and then of `sample` (the first video sample with data),
 * HDR_CLL (MaxCLL a big-endian u16) and HDR_MDCV (the maximum a big-endian
 * u32 at bytes 16-19 in 24.8 fixed point), the first of each kept, the
 * config's first. MaxCLL when non-zero, else the mastering maximum rounded
 * to whole cd/m²; above 10000 clamped, 0 none. JSON as rc_hdr10_peak's; a
 * NULL pointer or 0 length is absent; NULL only on a caught panic. Freed
 * with rc_string_free. */
char *rc_hdr10_av1_peak(const uint8_t *config, size_t config_len, const uint8_t *sample,
                        size_t sample_len);

/* A PQ still's HDR10 peak (spec §11 HD-20 (b)), read from the whole file:
 * a PNG's first cLLI (MaxCLL a big-endian u32 in 0.0001 cd/m²) and first
 * mDCV (the maximum a big-endian u32 at bytes 16-19 in 0.0001 cd/m²), each
 * before the first IDAT; an ISOBMFF file's (HEIF, AVIF: `ftyp` at bytes 4-8)
 * primary item's first clli (MaxCLL a big-endian u16) and first mdcv (as
 * mDCV), found through meta's pitm and iprp's ipco and ipma. MaxCLL when
 * non-zero, else the mastering maximum, each rounded to whole cd/m²; above
 * 10000 clamped, 0 none; any other file reads {}. JSON as rc_hdr10_peak's;
 * a NULL pointer or 0 length reads {}; NULL only on a caught panic. Freed
 * with rc_string_free. */
char *rc_hdr10_still_peak(const uint8_t *file, size_t file_len);

/* ------------------------------------------------------------------- av1 */

/* An AV1 encoder's container bytes, decided in the core (spec 11 CX-12 (4));
 * the encoder itself is the app's (CX-4) and nothing here encodes.
 *
 * rc_av1_config: the `av1C` record (AV1-ISOBMFF 2.3) for `obus`, an OBU run
 * holding a sequence header OBU (type 1; the first one is used), parsed per
 * AV1 5.5 through color_config. JSON {"av1c_hex": the record as lowercase
 * hex, "seq_profile", "seq_level_idx" (operating point 0's), "seq_tier",
 * "bit_depth", "monochrome", "color": {"primaries", "transfer", "matrix",
 * "full_range"}} (2/2/2 when the header describes no colour). The record is
 * 0x81, profile << 5 | level, tier << 7 | high_bitdepth << 6 | twelve_bit
 * << 5 | monochrome << 4 | subsampling_x << 3 | subsampling_y << 2 |
 * chroma_sample_position, 0x00, then the sequence header OBU with its size
 * field. NULL with a message through `err_out` when there is no sequence
 * header or it ends early (naming the byte or the bit and the field), or on
 * a caught panic. Freed with rc_string_free. */
char *rc_av1_config(const uint8_t *obus, size_t len, char **err_out);

/* Removes every temporal delimiter OBU (type 2) from the AV1 packet in
 * `bytes`, in place, and answers the length kept (AV1-ISOBMFF 2.4: a sample
 * carries none). 0 for a NULL pointer, a 0 length, a run that is not
 * whole OBUs (one without a size field runs to the end; the bytes
 * untouched), a packet of temporal delimiters only, or a caught panic. */
size_t rc_av1_strip_temporal_delimiters(uint8_t *bytes, size_t len);

/* Makes the `ftyp` box at the start of `head` (a written MP4's first
 * bytes) carry `av01` (AV1-ISOBMFF 2.1): 0 when it is already a compatible
 * brand, 1 when the first `mp41` compatible brand was rewritten `av01` in
 * place, -1 when there is no `ftyp` box at byte 0, it runs past `len`, or
 * it has neither (the bytes untouched), or on a caught panic. */
int32_t rc_av1_ftyp_brand(uint8_t *head, size_t len);

/* ------------------------------------------------------------------ webm */

/* The WebM writer (spec 11 CX-6, CX-15, CX-16, CX-17) through `core/src/ffi_webm.rs`:
 * one file of AV1 or VP9 video and Opus sound, written from compressed
 * packets the app hands in as opaque bytes; nothing here encodes.
 * `layout_json` fixes the file at open (serde, unknown keys refused):
 *   {"duration_ns": u64,
 *    "video": {"codec_id": "V_AV1" | "V_VP9",
 *              "codec_private_hex": the av1C record on V_AV1, absent on V_VP9,
 *              "width": u32, "height": u32, "fps": [num, den],
 *              "colour": {"matrix", "range", "transfer", "primaries",
 *                         "bits_per_channel": 8|10, "mdcv_hex"?: 24 bytes,
 *                         "clli_hex"?: 4 bytes},
 *              "alpha_mode"?: bool (default false; V_VP9 only)}?,
 *    "audio": {"codec_id": "A_OPUS", "channels": 1|2, "sample_rate": 48000,
 *              "pre_skip": u16}?,
 *    "chapters": [{"start_ns", "end_ns", "name"}] (default [])}
 * The file is EBML DocType webm 4/2: a SeekHead (patched over a Void at
 * finish), Info (ms timestamps, the duration, "Frame Job"), Tracks (video
 * track 1 with DefaultDuration and Colour, MasteringMetadata and MaxCLL /
 * MaxFALL from the two blobs; audio track 2 with OpusHead v1, CodecDelay
 * round(pre_skip / 48 kHz) and an 80 ms SeekPreRoll), Chapters (one edition,
 * language "und"), Clusters, Cues. A block's time is pts_ns rounded half up
 * to ms. Each declared track is queued, and the earliest head (video first
 * among equal times) is written only while every track not ended has one;
 * a layout with one track writes each packet as it arrives. A Cluster
 * starts at each video key and before 32,767 ms past its start; each
 * key-started Cluster is a CuePoint. Every call flushes before it returns.
 * With "alpha_mode" (CX-17) the video TrackEntry carries MaxBlockAdditionID
 * 1 and its Video AlphaMode 1, its packets arrive only through
 * rc_webm_add_video_with_alpha, and each is a BlockGroup: the Block (flags
 * 0), BlockAdditions{BlockMore{BlockAddID 1, BlockAdditional = the alpha}}
 * and, on a non-key only, a ReferenceBlock (the previous video block's ms
 * less this one's). */
#define RC_WEBM_VIDEO 1u
#define RC_WEBM_AUDIO 2u

typedef struct RcWebm RcWebm; /* add/end/finish may run on several threads at once */

/* Creates the file at `path` and writes its header. NULL with a lowercase
 * sentence through `err_out` naming the value for: no video and no audio,
 * another codec_id, an empty or absent V_AV1 private, any V_VP9 private,
 * malformed hex, bits_per_channel other than 8 or 10, an mdcv that is
 * not 24 bytes or a clli that is not 4, a 0 size or an fps with a 0 term, a
 * sample_rate other than 48000, channels outside 1-2, a chapter that ends at
 * or before its start or starts at or past duration_ns, unreadable JSON, or
 * a path that cannot be created, or alpha_mode on V_AV1 ("alpha_mode needs
 * V_VP9; V_AV1 carries no alpha"). Freed with rc_webm_free. */
RcWebm *rc_webm_open(const char *path, const char *layout_json, char **err_out);

/* Adds one packet of `track` (RC_WEBM_VIDEO or RC_WEBM_AUDIO) presented at
 * `pts_ns`; `key` marks a video key (every audio block is a key). A
 * `discard_padding_ns` above 0 writes the packet as a BlockGroup with that
 * DiscardPadding. False with the sentence through `err_out` for NULL, a
 * track not in the layout or ended, a negative pts or one not after the
 * track's last, a call after finish, an I/O failure, or track 1 when it has
 * alpha_mode ("track 1 has alpha_mode, so each packet carries its alpha"). */
bool rc_webm_add_packet(RcWebm *webm, uint32_t track, int64_t pts_ns, bool key,
                        int64_t discard_padding_ns, const uint8_t *bytes, size_t len,
                        char **err_out);

/* Adds one video packet with its alpha frame (spec 11 CX-17), as
 * rc_webm_add_packet adds one to RC_WEBM_VIDEO. False with the sentence
 * through `err_out` for NULL `webm`, `bytes` or `alpha` ("alpha is NULL"), a
 * layout whose video has no alpha_mode ("track 1 has no alpha_mode, so a
 * packet cannot carry alpha"), an empty alpha ("the alpha of the packet at
 * <pts_ns> ns is empty"), and every refusal of rc_webm_add_packet. */
bool rc_webm_add_video_with_alpha(RcWebm *webm, int64_t pts_ns, bool key, const uint8_t *bytes,
                                  size_t len, const uint8_t *alpha, size_t alpha_len,
                                  char **err_out);

/* Ends `track`: no packet of it follows, and the others stop waiting for
 * it. False with the sentence through `err_out` for NULL, a track not in
 * the layout or already ended, or a call after finish. */
bool rc_webm_end_track(RcWebm *webm, uint32_t track, char **err_out);

/* Writes every queued packet, the Cues, the SeekHead and the Segment's size;
 * then the file is closed. False with the sentence through `err_out` for
 * NULL, a second finish, or an I/O failure. */
bool rc_webm_finish(RcWebm *webm, char **err_out);

/* Releases a writer. NULL-tolerant. An unfinished file is left as it is, for
 * the app to remove. */
void rc_webm_free(RcWebm *webm);

/* ----------------------------------------------------------------- agent */

/* C signature of the host tool handler. Called from the server thread for
 * every `tools/call`. Must return a CallToolResult JSON object allocated
 * with `rc_agent_string_create` (ownership passes back across the return),
 * or NULL for handler failure. */
typedef char *(*RcAgentToolHandler)(void *context, const char *tool_name,
                                    const char *arguments_json);

/* Allocates a NUL-terminated copy of `s` owned by this library, for tool
 * handlers to return. Never freed by the caller. */
char *rc_agent_string_create(const char *s);

/* Binds the embedded MCP server's Unix-socket listener at `socket_path`,
 * chmod 0600. `tools_json` is the `tools/list` catalog as a JSON array.
 * True, or false with a message through `err_out`.
 * One per process: a second start is an error ("agent socket already
 * bound"). Never unlinks an existing file. */
bool rc_agent_socket_start(const char *socket_path, const char *server_name,
                           const char *server_version, const char *tools_json,
                           RcAgentToolHandler handler, void *context, char **err_out);

/* For quit. Takes the listener out of its slot and unlinks the socket file
 * only if it is still the one this listener bound (same device and inode),
 * then abandons the listener: its thread is neither unblocked nor joined, so
 * a call in flight cannot hold the quit, and process exit ends it. `handler`
 * and `context` must stay valid for the life of the process. Safe when none
 * is bound. */
void rc_agent_socket_release(void);

#ifdef __cplusplus
}
#endif

#endif /* FRAMEJOB_CORE_H */
