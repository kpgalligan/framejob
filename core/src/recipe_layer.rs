//! One recipe layer as the frame recipe publishes it (spec §7.3): the
//! struct both producers of layers build — `recipe.rs`'s `layer` and
//! `recipe_text.rs`'s burn-in — and the one place its keys are written.
//! `recipe.rs` re-exports it.

use serde_json::{Map, Value};

use crate::actions::{color_json, wheels_json};
use crate::actions_curves::{blended_curves_json, CurveBlend};
use crate::evaluate::{json, number};
use crate::model::{BlendMode, Clip, FilterKind, Look, Project, Source, VideoProps};
use crate::nest::Frame;
use crate::recipe_filter::{unit_of, FilterFrame};

/// The THIRTY-TWO keys of a recipe layer (spec §7.3), and the one place they
/// are written.
///
/// It is a struct rather than twenty lines inside [`crate::model::Project::layer`] because
/// phase 7 gave the recipe a SECOND producer of layers — the burn-in
/// [`crate::recipe_text::burn_in_layer`] synthesizes, which belongs to no
/// clip — and a second literal copy of a thirty-key object is a copy that
/// drifts. It would drift SILENTLY, which is the part worth stating:
/// `FrameRecipe.swift`'s `RecipeLayer.init(from:)` reads every key
/// leniently and DEFAULTS a missing one with no diagnostic anywhere, so a
/// layer that forgot `blend` or `obscure` renders wrong rather than failing.
/// Adding a key here is the whole change; both producers get it.
///
/// The fields are what the two producers genuinely differ about. Everything
/// else is derived: the per-pixel groups all come off `video`, and the
/// placement and `clip_rect` both come off `placed`, because
/// [`Frame::place`] carries the rectangle through unchanged.
pub(crate) struct RecipeLayer<'a> {
    /// The clip that DRAWS — which for a nested layer is not a clip on the
    /// timeline, and is [`crate::recipe_text::BURN_IN_CLIP`] for a layer
    /// that came from no clip at all.
    pub clip: u32,
    pub source: Value,
    pub source_size: Value,
    /// Where crop, corner radius, the colour controls, the filters, the
    /// reflection, the spotlight and the obscured regions are read from.
    /// They are in SOURCE pixels or are per-pixel maths, so a nest's
    /// transform does not touch them: only the placement is folded.
    pub video: &'a VideoProps,
    /// The placement after every nest above this layer has been folded in —
    /// `x`, `y`, `scale`, `rotation`, `opacity`, and the `clip_rect` the
    /// innermost nest imposed.
    pub placed: Frame,
    /// Passed rather than read off `video`, because the recipe OVERRIDES
    /// it: see [`crate::model::Project::layer`], which forces `normal` under
    /// a transition and on a layer drawn into a matte (spec §11 MT-4).
    pub blend: BlendMode,
    pub transition: Value,
    /// `null`, or `{into, cut}` — the matte group this layer is drawn into
    /// and the groups that cut it (`recipe_matte.rs`, spec §7.3).
    pub matte: Value,
    /// `null`, or the routed dissolves and zooms this layer is a half of,
    /// outermost first (`recipe_dissolve.rs`, spec §7.3, §11 MT-8).
    pub dissolve: Value,
    /// `null`, or the media cursor this layer draws — `{media, at,
    /// reversed, smoothing, hide_idle, props}` (`recipe_cursor.rs`, spec
    /// §11 CU-32). The burn-in's is `null`.
    pub cursor: Value,
    /// `null`, or the clip's Remove Background — `{mask, background, edge,
    /// feather}`, the mask a media's `{kind: "media", media, quality}` or an
    /// image's `{kind: "image", media, subject, quality}`
    /// ([`Project::layer_cutout`], spec §11 CO-21, CO-101). The burn-in's is
    /// `null`.
    pub cutout: Value,
    /// `null`, or the sub-frame placements a blurred layer is drawn at —
    /// `{shutter, samples}` (`recipe_blur.rs`, spec §11 CU-114). The burn-in's
    /// is `null`.
    pub blur: Value,
    /// `null`, or the OUTERMOST nest clip enclosing this layer in the view
    /// asked, with its own moved placement — `{clip, x, y, scale, rotation,
    /// crop}` ([`crate::model::Project::layer`], spec §7.3): what the canvas
    /// draws and hits a nest clip's box from, since a nest clip never draws
    /// itself. The burn-in's is `null`.
    pub nest: Value,
    /// `null`, or the ids of the 3D levels this layer is drawn into,
    /// outermost first (`recipe_stage.rs`, spec §11 ST-7). The burn-in's is
    /// `null`.
    pub stage: Value,
    /// `null`, or what step 0 converts the source with — its media's Camera
    /// Log, `{log, gamut}` or `{lut}` (`media_color.rs`, spec §11 GR-16).
    /// Show Ungraded keeps it: it is the file's interpretation, not a grade.
    pub input: Value,
    /// The curve channels blended at this instant (spec §11 GR-34), written
    /// into `curves` as `{from, to, t}`; empty for an ungraded frame and the
    /// burn-in.
    pub curve_blends: &'a [CurveBlend],
}

/// The layer's look as the compositor bakes and mixes it (spec §11 GR-7):
/// its kind, its amount and the core's definition — the colour with all
/// thirteen keys and the split tone — or `null` when there is none, when
/// its amount is 0 (a look-less layer, so the frame is byte-identical), or
/// when the frame is ungraded (`recipe.rs` removes it before this).
///
/// A LUT look (GR-8) has no definition: it is `{kind: "lut", amount,
/// media}`, and the app draws the table of that media's file. The evaluator
/// has already made a LUT look whose `media` is not a LUT of the project
/// `null` (`lut.rs`'s `evaluates_as_look`), so one that reaches here names
/// a LUT.
fn look_json(look: Option<Look>) -> Value {
    let Some(look) = look.filter(|look| look.amount > 0.0) else {
        return Value::Null;
    };
    let mut out = Map::new();
    out.insert("kind".to_string(), json(&look.kind));
    out.insert("amount".to_string(), number(look.amount));
    match look.kind.definition() {
        Some(definition) => {
            let mut body = Map::new();
            body.insert("color".to_string(), color_json(&definition.color));
            body.insert("split".to_string(), json(&definition.split));
            out.insert("definition".to_string(), Value::Object(body));
        }
        None => {
            let Some(media) = look.media else {
                return Value::Null;
            };
            out.insert("media".to_string(), Value::from(media));
        }
    }
    Value::Object(out)
}

/// The layer's `filter_frame` (spec §11 WF-25): `null` for no written
/// filter. `unit` is the picture's when the clip shows a file whose
/// `source_size` is known, and the canvas's it is placed in otherwise.
fn filter_frame_json(frame: Option<&FilterFrame>, source_size: &Value) -> Value {
    let Some(frame) = frame else {
        return Value::Null;
    };
    let side = |index: usize| {
        let side = source_size.get(index).and_then(Value::as_f64);
        side.filter(|side| *side > 0.0)
    };
    let unit = match (side(0), side(1)) {
        (Some(width), Some(height)) if frame.picture => unit_of(width, height),
        _ => frame.container_unit,
    };
    let mut out = Map::new();
    out.insert("frame".to_string(), Value::from(frame.frame));
    out.insert("time".to_string(), number(frame.time));
    out.insert("seed".to_string(), Value::from(frame.seed));
    out.insert("unit".to_string(), number(unit));
    Value::Object(out)
}

impl RecipeLayer<'_> {
    /// [`RecipeLayer::object_with`] for a layer with no written filter to
    /// draw: the burn-in's.
    pub(crate) fn object(self) -> Value {
        self.object_with(None)
    }

    /// The layer as the recipe publishes it, `frame` what its written
    /// filters draw from ([`crate::recipe_filter`]).
    ///
    /// The insertions below follow the order spec §7.3 lists the keys in,
    /// and since `graphic` turned on `preserve_order` that IS the order on
    /// the wire. Nothing depends on it: Swift decodes by key, and
    /// [`crate::recipe::content_hash`] sorts before it hashes, so a key inserted in the
    /// wrong place here is a readability bug and not a cache-key change.
    pub(crate) fn object_with(self, frame: Option<FilterFrame>) -> Value {
        let video = self.video;
        let filter_frame = filter_frame_json(frame.as_ref(), &self.source_size);
        let mut out = Map::new();
        out.insert("clip".to_string(), Value::from(self.clip));
        out.insert("source".to_string(), self.source);
        out.insert("source_size".to_string(), self.source_size);
        out.insert("crop".to_string(), json(&video.crop));
        out.insert("x".to_string(), number(self.placed.x));
        out.insert("y".to_string(), number(self.placed.y));
        out.insert("scale".to_string(), number(self.placed.scale));
        out.insert("rotation".to_string(), number(self.placed.rotation));
        out.insert("opacity".to_string(), number(self.placed.opacity));
        out.insert("blend".to_string(), json(&self.blend));
        out.insert("corner_radius".to_string(), number(video.corner_radius));
        out.insert("shadow".to_string(), json(&video.shadow));
        // All thirteen keys, tone's included at 0 (spec §11 GR-2).
        out.insert("color".to_string(), color_json(&video.color));
        // All nine wheel values, each at 0 when neutral (spec §11 GR-11).
        out.insert("wheels".to_string(), wheels_json(&video.wheels));
        // All six curves, an identity one as its domain's (GR-12, GR-32), a
        // blended one as `{from, to, t}` (GR-34).
        out.insert(
            "curves".to_string(),
            blended_curves_json(&video.curves, self.curve_blends),
        );
        out.insert("look".to_string(), look_json(video.look));
        out.insert("input".to_string(), self.input);
        out.insert("chroma".to_string(), json(&video.chroma));
        // A written filter is here exactly when `filter_frame` is set (spec
        // §11 WF-25).
        let drawn = video
            .filters
            .iter()
            .filter(|f| frame.is_some() || f.kind != FilterKind::Custom);
        out.insert("filters".to_string(), json(&drawn.collect::<Vec<_>>()));
        out.insert("reflection".to_string(), json(&video.reflection));
        out.insert("spotlight".to_string(), json(&video.spotlight));
        out.insert("obscure".to_string(), json(&video.obscure));
        // The rotated canvas rectangle this layer is clipped to, or null.
        // Only a layer out of a nest has one — the nest's own canvas rect,
        // in the place the nest clip put it.
        out.insert(
            "clip_rect".to_string(),
            match self.placed.clip_rect {
                Some(rect) => json(&rect),
                None => Value::Null,
            },
        );
        out.insert("transition".to_string(), self.transition);
        out.insert("matte".to_string(), self.matte);
        out.insert("dissolve".to_string(), self.dissolve);
        out.insert("cursor".to_string(), self.cursor);
        out.insert("cutout".to_string(), self.cutout);
        out.insert("blur".to_string(), self.blur);
        out.insert("nest".to_string(), self.nest);
        out.insert("stage".to_string(), self.stage);
        out.insert("filter_frame".to_string(), filter_frame);
        Value::Object(out)
    }
}

impl Project {
    /// The `cutout` key of `clip`'s layer, given its evaluated video props
    /// (spec §7.3, §11 CO-21): `null` unless the clip's source is a `media`,
    /// a `still` or an `image`, its media is in the project and the
    /// evaluated cutout is set; otherwise `{mask: {kind: "media", media,
    /// quality}, background, edge, feather}`, `media` the clip's OWN source
    /// media — a nested clip's inner one, a still's — whose pack holds the
    /// masks (CO-3). The picture segment gives the time, so the key carries
    /// none. An image clip's mask is `{kind: "image", media, subject,
    /// quality}` (CO-101): one picture's person and foreground masks differ,
    /// so the arm names the subject; the media arm has no `subject` key, so a
    /// video recipe is the text it was. The evaluator has already held the
    /// presence, `subject` and `quality` to the base and clamped `edge` and
    /// `feather`.
    pub(crate) fn layer_cutout(&self, clip: &Clip, evaluated: &VideoProps) -> Value {
        let (kind, media) = match clip.source {
            Source::Media { media, .. } | Source::Still { media, .. } => ("media", media),
            Source::Image { media } => ("image", media),
            _ => return Value::Null,
        };
        let Some(cutout) = evaluated.cutout else {
            return Value::Null;
        };
        if self.media(media).is_none() {
            return Value::Null;
        }
        let mut mask = Map::new();
        mask.insert("kind".to_string(), Value::from(kind));
        mask.insert("media".to_string(), Value::from(media));
        if kind == "image" {
            mask.insert("subject".to_string(), json(&cutout.subject));
        }
        mask.insert("quality".to_string(), json(&cutout.quality));
        let mut out = Map::new();
        out.insert("mask".to_string(), Value::Object(mask));
        out.insert("background".to_string(), json(&cutout.background));
        out.insert("edge".to_string(), number(cutout.edge));
        out.insert("feather".to_string(), number(cutout.feather));
        Value::Object(out)
    }
}
