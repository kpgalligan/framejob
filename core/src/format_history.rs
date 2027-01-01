//! What each [`crate::format::RC_FORMAT_VERSION`] added, version by
//! version: the per-version paragraphs of its doc, moved here verbatim (a
//! pure move) so `format.rs` stays clear of the cap. No items.
//! Versions 2 to 24 are [`crate::format_history_early`]'s, moved there whole by road map
//! "stage-3d" ST1's toll T2; this file holds 25 onward.
//!
//! Version 25 is Canon Log 2 and Canon Log 3 (spec §11 HD-17):
//! [`crate::model_media_color::LogCurve`] gains `canon_log2` and
//! `canon_log3`, and [`crate::model_media_color::CameraGamut`] gains
//! `cinema_gamut`, each Canon curve pairing with `cinema_gamut` (the default)
//! or `bt2020` on `media.color`. No key moves, so every other project writes
//! exactly the text it did, and there is no migration step. The bump is so an
//! older build refuses a Canon file instead of failing on its unknown
//! `log` value.
//!
//! Version 26 is a PQ still's HDR10 peak (spec §11 HD-20 (b)): an image
//! media whose decoded space is PQ-based carries `media.color.pq` as a PQ
//! video's media does (version 22), read from its PNG `cLLI`/`mDCV` or its
//! HEIF/AVIF `clli`/`mdcv`, and takes `peak`; a colour of `pq` alone is valid
//! on an image. No key moves, so every other project writes exactly the text
//! it did, and the reader's default is none, so there is no migration step: a
//! PQ still from an older file has no `pq` and renders at 1,000 cd/m² until
//! imported again. The bump is so an older build refuses the file instead of
//! refusing an image's `pq`.
//!
//! Version 27 is a clip's rate as an action target (spec §11 SR-10):
//! `actions[].end.speed`, a number beside the end's groups, which a media
//! clip ramps to along the action's curve and holds after. No key moves, so
//! every project without one writes exactly the text it did, and the reader's
//! default is none, so there is no migration step. The bump is so an older
//! build refuses the file: it would play a ramp at the clip's base rate,
//! losing nothing visible on save, and the ramp would be wrong with no sign.
//!
//! Version 28 is a linked pair (spec §11 AU-90): `clips[].linked`, the id
//! of the clip a clip is linked to, after `label`, written only when set —
//! Detach Audio's picture and sound name each other. A link is mutual and
//! inside one container, and a one-sided one is refused on open. No key
//! moves, so every project without one writes exactly the text it did, and
//! the reader's default is none, so there is no migration step. The bump is
//! so an older build refuses the file: it would open the pair as two
//! unrelated clips and drop the link on save.
//!
//! Version 29 is ducking by speech and fade shapes (spec §11 AU-110..AU-116):
//! `media.speech` (speech spans), `audio.duck`'s `mode`, `pre_roll` and
//! `hold`, `audio.fade_in_shape` and `fade_out_shape`, and
//! `transition_in.audio_shape`, each written only when not its default, so
//! every other project writes exactly the text it did and there is no
//! migration step. The bump is so an older build refuses the file rather than
//! ducking a speech duck over its whole clip and dropping the keys on save.
//!
//! Version 30 is the clip limiter (spec §11 AU-21): `audio.limiter`,
//! `{ceiling_db, release}` after `fade_out_shape`, written only when set,
//! so every project without one writes exactly the text it did, and the
//! reader's default is none, so there is no migration step. The bump is so
//! an older build refuses a limited file instead of opening it unlimited and
//! dropping the limiter on save.
//!
//! Version 31 is voice isolation (spec §11 AU-50): `audio.isolation`, after
//! `limiter`, written only when not 0, so every other project writes
//! exactly the text it did and there is no migration step. The bump is so an
//! older build refuses the file rather than playing the clip unisolated and
//! dropping the key on save.
//!
//! Version 32 is EQ, hum and channels (spec §11 AU-37): `audio.eq`,
//! `audio.hum` (each written only when set) and `audio.channels` (only when
//! not `both`); no migration. An older build would drop them on save.
//! Version 33 is the gate and de-esser (spec §11 AU-46): `audio.gate` and
//! `audio.de_esser`, each written only when set, after `channels`; no
//! migration.
//!
//! Version 34 is voice effects (spec §11 AU-140): `audio.voice`, after
//! `de_esser`, written only when set; no migration.
//!
//! Version 35 is a track's volume and pan (spec §11 AU-102):
//! `tracks[].volume` (linear, 0…4, default 1) and `tracks[].pan` (−1…1,
//! default 0), after `matte`, on the timeline's tracks and a nest's, each
//! written only when not its default; no migration. The bump is so an older
//! build refuses the file instead of playing every track at unity and centre
//! and dropping the keys on save.
//!
//! Version 36 is a track's compressor and limiter (spec §11 AU-150):
//! `tracks[].compressor` and `tracks[].limiter`, the clip's own two types,
//! after `pan`, each written only when set; no migration. The bump is so an
//! older build refuses the file instead of playing every track undynamic and
//! dropping the keys on save.
//!
//! Version 37 is the leveller (spec §11 AU-66): `audio.leveller`,
//! `{target_db, max_up_db, max_down_db, response}` after `voice`, written
//! only when set; no migration. The bump is so an older build refuses a
//! levelled file instead of playing it unlevelled and dropping the key on
//! save.
//!
//! Version 38 is the cursor (spec §11 CU-30, CU-39): `media[].cursor`,
//! `{path, bookmark?, in_picture}` after `speech`, and `video.cursor`, the
//! eight `CursorProps` keys after `look`, each written only when set; no
//! migration (CU-35). The bump is so an older build refuses a file with a
//! cursor instead of opening it and dropping the keys on save.
//!
//! Version 39 is the cutout (spec §11 CO-20, CO-23): `video.cutout`,
//! `{subject, quality, background, edge, feather}` after `cursor`, written
//! only when set; no migration. The bump is so an older build refuses a
//! file with a cutout instead of opening it and dropping the key on save.
//!
//! Version 40 is Behind Subject (spec §11 CO-52): `video.behind_subject`, a
//! boolean after `cutout`, written only when true; no migration. The bump
//! is so an older build refuses a file with the flag instead of drawing the
//! title uncut and dropping the key on save.
//!
//! Version 41 is a picture's cutout (spec §11 CO-100): `video.cutout.subject`
//! may be `foreground`, an image clip's only; no new key, no migration. The
//! bump is so an older build refuses the file instead of failing to read
//! the subject.
//!
//! Version 42 is motion blur (spec §11 CU-113): `video.motion_blur`, a
//! number after `behind_subject`, written only above 0; no migration. The
//! bump is so an older build refuses a file with blur instead of dropping it.
//!
//! Version 43 is hide while silent (spec §11 CO-90, CO-91):
//! `video.hide_silent`, `{media, pre_roll, hold, fade}` after `motion_blur`,
//! written only when set, all four keys always; no migration. The bump is so
//! an older build refuses a file with a gate instead of showing the camera
//! through every pause and dropping the key on save.
//!
//! Version 44 is the smooth action curve (spec §11 ST-9): an action's
//! `curve` may be `smooth`; no new key, no migration. The bump is so an
//! older build refuses the file instead of failing to read the curve.
//!
//! Version 45 is Film in 3D (spec §11 ST-5): `video.stage`, `{target: {x,
//! y}, framing, tilt, turn, roll, lens}` after `hide_silent`, written only
//! when set, every key always; no migration. The bump is so an older build
//! refuses a filmed clip's file instead of drawing it flat and dropping the
//! key on save.
//!
//! Version 46 is depth of field (spec §11 ST-5 as amended at ST4):
//! `video.stage` gains `focus` (`null`, the target, or `{x, y}`), `f_number`
//! and `dof` (`accumulated` or `gathered`) after `lens`; no migration. The
//! bump is so an older build refuses a file with a lens instead of filming
//! it sharp and dropping the keys on save.
//!
//! Version 47 is the 3D look (spec §11 ST-5 as amended at ST6): `video.stage`
//! gains `light` (`{around, height, softness, strength, color}`),
//! `brightness`, `bloom` (`{strength, threshold}`), `exposure` and `shoulder`
//! after `dof`; no migration. The bump is so an older build refuses a file
//! with a look instead of filming it unlit and dropping the keys on save.
//!
//! Version 48 is where a region is measured from (spec §11 #827):
//! `video.obscure`'s and `video.spotlight`'s `x` and `y` count from the centre
//! of the whole picture, where they counted from the cropped one's. No key
//! changes; `format_regions.rs` rewrites the numbers of an older file. The
//! bump is so an older build refuses the file instead of drawing a region off
//! what it hides on a cropped clip.
//!
//! Version 49 is a written filter on a clip (spec §11 WF-16): a `video.filters`
//! entry may be `{kind: "custom", filter, settings}` beside the seven's
//! `{kind, amount}`, every number in `settings` written as a float; no
//! migration. The bump is so an older build refuses the file instead of
//! failing to read the kind.
//! Every number from 50 up, 1014 included, is newer than this build.
