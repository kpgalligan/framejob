//! The per-clip property types of spec §5.2 — the `video`, `audio`, `text`
//! and `shape` groups a [`crate::model::Clip`] carries, and every struct
//! and enum inside them but three families, all re-exported below: the
//! region types, which are `model_regions.rs`'s, the text types, which are
//! `model_text.rs`'s, and the shape types, which are `model_shape.rs`'s.
//!
//! Split out of `model.rs` under the size rule (core/CLAUDE.md: a module
//! over ~600 lines gives something up before it takes anything on), and
//! split HERE because the property types are a concern of their own:
//! `model.rs` is the document's skeleton — project, media, tracks, clips,
//! nests, actions — while this file is what the four `set_*` patches in
//! `edit_props.rs` deep-merge into, what `actions.rs` interpolates, and
//! what the compositor's uniforms are read from. Reading one is reading the
//! schema's SHAPE; reading the other is reading its VOCABULARY.
//!
//! It has since paid the same rule THREE times itself, and every payment was
//! made before the phase that owed them took anything on. Road map 2's
//! phase 3c added `video.obscure` and its two types, which took the file to
//! 633 lines, so the boxes drawn ON the picture — [`Spotlight`],
//! [`ObscureRegion`], [`SpotShape`] and [`MAX_OBSCURE`] — went out to
//! `model_regions.rs` first; they share one coordinate frame and one shape
//! enum, which is the seam, and that module's doc states the frame. Phase 6
//! arrived at 592 owing `video.blend` and `shape.gradient`, so the text
//! vocabulary — [`TextProps`], [`TextAlign`], [`TextVAlign`], [`Outline`],
//! [`Backdrop`], [`TextAnimation`] and [`TextAnimationKind`] — went out to
//! `model_text.rs` in the same way. Its seam is the one property group the
//! model cannot MEASURE, because only the platform can lay text out; that
//! module's doc states it. Road map 5's E2 arrived AT 600 owing
//! `video.motion`, so the shape vocabulary — [`ShapeProps`], [`ShapeKind`],
//! [`Stroke`], [`Gradient`], [`GradientKind`], [`GradientStop`] and
//! [`MAX_GRADIENT_STOPS`] — went out to `model_shape.rs`, which is the
//! alternative phase 6 weighed and refused for lack of room. Its seam is
//! the text one read a second time: shape and text are the two sources the
//! model only DESCRIBES, drawn on the CPU and keyed by the recipe's content
//! hash, where everything left here is read straight into the compositor's
//! uniform block.
//!
//! Every path stays as it was, through all four cuts: `model.rs`
//! re-exports this whole module with `pub use crate::model_props::*` and
//! this module re-exports the other three the same way, so
//! `crate::model::VideoProps`, `crate::model::Spotlight`,
//! `crate::model::TextProps`, `crate::model::ShapeProps` and the crate-root
//! re-exports in `lib.rs` are all untouched. The rules are `model.rs`'s
//! too — the field names ARE the
//! JSON keys, declaration order IS key order, every type is
//! `#[serde(default)]` over a hand-written [`Default`] that says what an
//! absent key means, and nothing here carries `deny_unknown_fields`.

use serde::{Deserialize, Serialize};

use crate::model::Color;
use crate::time::Ticks;

/// The region types — [`Spotlight`], [`ObscureRegion`], the [`SpotShape`]
/// both are drawn with and the [`MAX_OBSCURE`] budget on the second — live
/// in `model_regions.rs` and are re-exported whole, so every
/// `crate::model_props::Spotlight` path (and, through `model.rs`'s own
/// glob, every `crate::model::Spotlight` one) still resolves. See that
/// module's doc for the frame they share, which is why they are a file of
/// their own.
pub use crate::model_regions::*;

/// The text types — [`TextProps`], the [`TextAlign`] and [`TextVAlign`] it
/// is placed by, its optional [`Outline`] and [`Backdrop`], and the
/// [`TextAnimation`] and [`TextAnimationKind`] that reveal it — live in
/// `model_text.rs` and are re-exported whole, so every
/// `crate::model_props::TextProps` path (and, through `model.rs`'s own
/// glob, every `crate::model::TextProps` one) still resolves. See that
/// module's doc for the seam they share — text is the one group the model
/// cannot measure — which is why they are a file of their own.
pub use crate::model_text::*;

/// The word-caption types — [`TextCase`], [`Word`], [`WordMode`],
/// [`ActivePill`] and [`WordStyle`] — live in `model_words.rs` and are
/// re-exported whole, so every `crate::model_props::WordStyle` path (and,
/// through `model.rs`'s own glob, every `crate::model::WordStyle` one)
/// still resolves. See that module's doc for the seam: a word caption is a
/// text clip holding one page, and the core is the one counter of its
/// words. Its two `pub(crate)` functions are not widened by this glob.
pub use crate::model_words::*;

/// The shape types — [`ShapeProps`], the [`ShapeKind`] it draws, the
/// [`Stroke`] around it, and the [`Gradient`], [`GradientKind`],
/// [`GradientStop`] and [`MAX_GRADIENT_STOPS`] that fill it — live in
/// `model_shape.rs` and are re-exported whole, so every
/// `crate::model_props::ShapeProps` path (and, through `model.rs`'s own
/// glob, every `crate::model::ShapeProps` one) still resolves. See that
/// module's doc for the seam they share with the text types — shape and
/// text are the two CPU-rendered, hash-keyed sources — which is why they
/// are a file of their own.
pub use crate::model_shape::*;

/// The graphic types — [`GraphicProps`] and the [`GRAPHIC_MIN_SIDE`],
/// [`GRAPHIC_MAX_SIDE`] and [`GRAPHIC_MAX_PROPS`] bounds on it — live in
/// `model_graphic.rs` and are re-exported whole, so every
/// `crate::model_props::GraphicProps` path (and, through `model.rs`'s own
/// glob, every `crate::model::GraphicProps` one) still resolves. See that
/// module's doc for the seam: a graphic is a source the model only
/// describes and never reads, so its props are checked against a schema
/// the op carries. Its `pub(crate)` checks are not widened by this glob.
pub use crate::model_graphic::*;

/// The motion types — [`Motion`] and the [`MotionEdge`], [`MotionDuring`],
/// [`EdgeMotion`] and [`DuringMotion`] it is made of — live in
/// `model_motion.rs` and are re-exported whole, so every
/// `crate::model_props::Motion` path (and, through `model.rs`'s own glob,
/// every `crate::model::Motion` one) still resolves. See that module's doc
/// for the seam: motion is a PRESET and not a value, the one member of the
/// video group whose meaning is computed at render time rather than read.
pub use crate::model_motion::*;

/// The matte vocabulary — [`TrackMatte`], what a track's clips do to the
/// track directly behind it (format version 14, spec §11 MT-1) — lives in
/// `model_matte.rs` and is re-exported whole, so every
/// `crate::model::TrackMatte` path resolves. See that module's doc for why
/// its declaration order is a shader discriminant.
pub use crate::model_matte::*;

/// The look vocabulary — [`Look`], [`LookKind`], [`LookDefinition`],
/// [`SplitTone`] and [`LOOK_DEFAULT_AMOUNT`] (spec §11 GR-7) — lives in
/// `model_look.rs` and is re-exported whole, so every `crate::model::Look`
/// path resolves. See that module's doc for why a look is data the
/// compositor bakes.
pub use crate::model_look::*;

/// Tier 2's grading vocabulary — [`Wheels`], [`Wheel`], [`WHEEL_MAX`] and
/// [`WHEEL_RIM_TOLERANCE`] (spec §11 GR-11), and [`Curves`], [`CurvePoint`],
/// [`CURVE_POINTS_MIN`], [`CURVE_POINTS_MAX`] and [`IDENTITY_CURVE`] (GR-12),
/// [`CurveDomain`], [`HUE_SHIFT_MAX`], [`HUE_GAIN_MAX`] and the hue
/// identities (GR-32), and [`Qualifier`], [`HueRange`], [`LevelRange`],
/// [`HUE_TURN`] and [`HUE_SOFTNESS_MAX`] (GR-13) — lives in `model_grade.rs` and is
/// re-exported whole, so every `crate::model::Wheels` path resolves.
pub use crate::model_grade::*;

/// The audio vocabulary — [`AudioProps`] and the [`Compressor`] and [`Duck`]
/// inside it (spec §5.2) — lives in `model_audio.rs` and is re-exported
/// whole, so every `crate::model::AudioProps` path resolves (road map
/// "audio" AP0, a pure move).
pub use crate::model_audio::*;

/// The cursor vocabulary — [`MediaCursor`], [`CursorProps`], [`CursorStyle`],
/// [`CursorClicks`] and their ranges (format 38, spec §11 CU-30, CU-39) —
/// lives in `model_cursor.rs` and is re-exported whole, so every
/// `crate::model::CursorProps` path resolves.
pub use crate::model_cursor::*;

/// The cutout vocabulary — [`Cutout`], [`CutoutSubject`], [`CutoutQuality`],
/// [`CutoutBackground`] and their ranges (format 39, spec §11 CO-20) — lives
/// in `model_cutout.rs` and is re-exported whole, so every
/// `crate::model::Cutout` path resolves.
pub use crate::model_cutout::*;

/// The 3D camera's vocabulary — [`Stage`], [`StagePoint`] and their ranges
/// (format 45, spec §11 ST-5) — lives in `model_stage.rs` and is re-exported
/// whole, so every `crate::model::Stage` path resolves.
pub use crate::model_stage::*;

// ---- video properties ----------------------------------------------------

/// Placement on the canvas plus the per-clip image controls. `x`/`y` are an
/// offset of the layer's center from the canvas center, in canvas pixels;
/// `scale` 1 is native pixels (spec §5.3).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VideoProps {
    pub x: f64,
    pub y: f64,
    pub scale: f64,
    /// Degrees, about the layer center.
    pub rotation: f64,
    pub opacity: f64,
    pub crop: Crop,
    /// Source pixels, applied to the cropped rect before rotation.
    pub corner_radius: f64,
    pub shadow: Option<Shadow>,
    pub color: ColorAdjust,
    pub chroma: Option<Chroma>,
    /// Applied in the listed order, at most [`MAX_FILTERS`] of them.
    pub filters: Vec<Filter>,
    pub reflection: Option<Reflection>,
    pub spotlight: Option<Spotlight>,
    /// Hidden regions, at most [`MAX_OBSCURE`] of them (format version 4).
    pub obscure: Vec<ObscureRegion>,
    /// How this layer combines with what is already on the canvas
    /// (format version 6). `Normal` is source-over, which is what every
    /// project drew before the key existed. It belongs to the LAYER, not to
    /// a source kind — media, image, still, text and shape all draw through
    /// one fragment stage — with the nest clip an op's refusal rather than
    /// a schema one (`edit_props.rs`'s `check_blend`).
    pub blend: BlendMode,
    /// What this layer DOES — an entrance, an exit, a continuous motion, or
    /// any two of the three (format version 8). `None` is a clip that sits
    /// where it is placed, which is what every project did before the key
    /// existed.
    ///
    /// Unlike every other field here it is not a quantity the compositor
    /// reads: `motion.rs` turns it into `scale`, `rotation`, `opacity`, `x`
    /// and `y` where `recipe.rs` produces PLACEMENT, and the recipe
    /// publishes no `motion` key at all. Everything that evaluates a clip
    /// rather than placing it — `clip_state`, `get_project`, the inspector,
    /// `split_clip`'s state, `add_zoom_action`, `freeze_frame`, the audio
    /// plan — therefore reads the clip UN-MOVED, which is what keeps an
    /// edit working on the numbers a person typed (spec §5.4, §7.3).
    pub motion: Option<Motion>,
    /// Lift, gamma and gain (spec §11 GR-11, format 16), applied at step
    /// 4c.1 after tone and before the look. Neutral writes no key, so an
    /// unwheeled file's text is what it was.
    #[serde(default, skip_serializing_if = "Wheels::is_neutral")]
    pub wheels: Wheels,
    /// The tone curves (spec §11 GR-12, format 17) and the hue curves (GR-32,
    /// format 20), applied at step 4c.2 after the wheels and before the look.
    /// The identity writes no key, so an uncurved file's text is what it was.
    #[serde(default, skip_serializing_if = "Curves::is_identity")]
    pub curves: Curves,
    /// Which pixels an ADJUSTMENT clip grades (spec §11 GR-13, format 18):
    /// a hue, saturation and luma range and `invert`, read from the
    /// destination before the grade. Neutral writes no key, so an
    /// unqualified file's text is what it was; on any other clip it is
    /// refused by `set_video` and never published by the recipe.
    #[serde(default, skip_serializing_if = "Qualifier::is_neutral")]
    pub qualifier: Qualifier,
    /// One of the eight built-in looks and its amount (spec §11 GR-7, format
    /// 15), applied at step 4d after tone. `None` is no look, and writes no
    /// key, so a look-less file's text is what it was.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub look: Option<Look>,
    /// The drawn cursor of a media with a cursor file (format 38, spec §11
    /// CU-30): written only when set, so a cursor-less file's text is what
    /// it was. `smoothing` and `hide_idle` are read from the base only.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub cursor: Option<CursorProps>,
    /// Remove Background (format 39, spec §11 CO-20): written only when set,
    /// so a cutout-less file's text is what it was. Its presence, `subject`
    /// and `quality` are the base's at every time.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub cutout: Option<Cutout>,
    /// Text Behind Subject (format 40, spec §11 CO-52): the clip is cut by
    /// every cut-out layer behind it in its own container (CO-50). Written
    /// only when true, so every other file's text is what it was.
    #[serde(default, skip_serializing_if = "is_false")]
    pub behind_subject: bool,
    /// Motion blur (format 42, spec §11 CU-113): the shutter as a fraction
    /// of one canvas frame, 0…1, 0 off. Written only above 0, so every other
    /// file's text is what it was.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub motion_blur: f64,
    /// Hide while silent (format 43, spec §11 CO-90): the layer's opacity
    /// times a gate from `media`'s speech. Written only when set.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub hide_silent: Option<HideSilent>,
    /// Film in 3D (format 45, spec §11 ST-5): the clip on a card filmed by a
    /// camera. Written only when set, then with every key; its presence is
    /// the base's at every time.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub stage: Option<Stage>,
}

impl Default for VideoProps {
    fn default() -> Self {
        VideoProps {
            x: 0.0,
            y: 0.0,
            scale: 1.0,
            rotation: 0.0,
            opacity: 1.0,
            crop: Crop::default(),
            corner_radius: 0.0,
            shadow: None,
            color: ColorAdjust::default(),
            chroma: None,
            filters: Vec::new(),
            reflection: None,
            spotlight: None,
            obscure: Vec::new(),
            blend: BlendMode::Normal,
            motion: None,
            wheels: Wheels::default(),
            curves: Curves::default(),
            qualifier: Qualifier::default(),
            look: None,
            cursor: None,
            cutout: None,
            behind_subject: false,
            motion_blur: 0.0,
            hide_silent: None,
            stage: None,
        }
    }
}

/// `video.hide_silent`'s defaults and its one range (spec §11 CO-91), in
/// ticks: 0.2 s, 1.5 s and 0.3 s, each of the three 0…5 s.
pub const HIDE_SILENT_PRE_ROLL: Ticks = 120_000;
pub const HIDE_SILENT_HOLD: Ticks = 900_000;
pub const HIDE_SILENT_FADE: Ticks = 180_000;
pub const HIDE_SILENT_MAX: Ticks = 3_000_000;

/// Hide while silent (spec §11 CO-90, CO-91): the media whose speech the
/// clip follows (0 = not named) and the envelope around it, off the grid.
/// All four keys are always written.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct HideSilent {
    pub media: u32,
    pub pre_roll: Ticks,
    pub hold: Ticks,
    pub fade: Ticks,
}

impl Default for HideSilent {
    fn default() -> Self {
        HideSilent {
            media: 0,
            pre_roll: HIDE_SILENT_PRE_ROLL,
            hold: HIDE_SILENT_HOLD,
            fade: HIDE_SILENT_FADE,
        }
    }
}

/// Edges removed IN PLACE, in source pixels — cropping never shifts the
/// content (spec §5.3).
#[derive(Debug, Clone, Copy, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Crop {
    pub l: f64,
    pub t: f64,
    pub r: f64,
    pub b: f64,
}

#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Shadow {
    pub color: Color,
    pub opacity: f64,
    pub blur: f64,
    /// Degrees, 0 = to the right, increasing counter-clockwise.
    pub angle: f64,
    pub distance: f64,
}

impl Default for Shadow {
    /// The spec §5.2 example's shadow: a soft drop shadow down-and-right.
    fn default() -> Self {
        Shadow {
            color: [0.0, 0.0, 0.0, 1.0],
            opacity: 0.5,
            blur: 12.0,
            angle: 315.0,
            distance: 8.0,
        }
    }
}

/// All thirteen are offsets from neutral: 0 changes nothing, which is why the
/// derived `Default` is correct here.
///
/// The nine after `hue` are tone (spec §11 GR-2, format 15), in the one order
/// the uniforms and the inspector share. Each is written only when not 0
/// (`is_zero`), so an untoned file's text is what it was; readers that need
/// every key — an action's interpolation, the patch template, the recipe —
/// go through `actions::color_json`.
#[derive(Debug, Clone, Copy, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct ColorAdjust {
    pub brightness: f64,
    pub contrast: f64,
    pub saturation: f64,
    pub hue: f64,
    /// −3…+3 EV, on linear light.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub exposure: f64,
    /// −1…+1: red up and blue down in linear light (warmer), or the reverse.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub temperature: f64,
    /// −1…+1: green down in linear light (magenta), or up.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub tint: f64,
    /// −1…+1, the upper half of luma.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub highlights: f64,
    /// −1…+1, the lower half of luma.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub shadows: f64,
    /// −1…+1, a stretch held at black.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub whites: f64,
    /// −1…+1, a stretch held at white.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub blacks: f64,
    /// −1…+1, saturation on the colours that have little.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub vibrance: f64,
    /// 0…1: black lifted towards 10 %, white lowered towards 95 %.
    #[serde(default, skip_serializing_if = "is_zero")]
    pub fade: f64,
}

/// Whether a tone key is neutral, and so left out of the file.
fn is_zero(value: &f64) -> bool {
    *value == 0.0
}

/// Whether `behind_subject` is off, and so left out of the file (CO-52).
fn is_false(value: &bool) -> bool {
    !*value
}

/// Chroma key (M3). `key` is the RGB being removed.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Chroma {
    pub key: [f64; 3],
    pub tolerance: f64,
    pub softness: f64,
    pub spill: f64,
}

impl Default for Chroma {
    /// Green screen, with the spec §5.2 example's tolerances.
    fn default() -> Self {
        Chroma {
            key: [0.0, 1.0, 0.0],
            tolerance: 0.2,
            softness: 0.1,
            spill: 0.5,
        }
    }
}

/// The most filters one layer may carry, the seven and written ones together
/// (the owner, spec §11 WF-12).
///
/// A SHADER BUDGET for the seven: the compositor's uniform block carries four
/// `(kind, amount)` pairs and the fragment shader applies them in a fixed
/// unrolled order, so a fifth has nowhere to go; for written ones it is
/// about speed. `set_video` and `set_action_end` name the overflow rather
/// than dropping it — a silently ignored filter is a user staring at a
/// control that does nothing.
pub const MAX_FILTERS: usize = 4;

/// One image filter and how much of it (M3). Sepia, noir, vignette and
/// invert apply in the order they appear in `video.filters`; blur, sharpen
/// and pixelate always apply first, wherever they sit (`Compositor.metal`).
///
/// Its JSON is `model_filter.rs`'s: the seven are `{kind, amount}` and a
/// written one `{kind: "custom", filter, settings}` (format version 49, spec
/// §11 WF-16).
#[derive(Debug, Clone, PartialEq)]
pub struct Filter {
    pub kind: FilterKind,
    /// 0 = the filter is present but does nothing, 1 = its full effect. A
    /// written filter has none and holds 0.
    pub amount: f64,
    /// A written filter's name, the stem of its file in `filters/`.
    pub filter: Option<String>,
    /// A written filter's settings by name, in the order they are written.
    pub settings: Option<serde_json::Map<String, serde_json::Value>>,
}

impl Default for Filter {
    /// Half-strength blur: the value a newly added filter takes, chosen so
    /// adding one from the inspector visibly does something without
    /// destroying the frame.
    fn default() -> Self {
        Filter {
            kind: FilterKind::Blur,
            amount: 0.5,
            filter: None,
            settings: None,
        }
    }
}

/// The filter set of spec §4.2. Deliberately closed and small: every one is
/// a handful of lines in `Compositor.metal`'s single pass (spec §7.5), and
/// a filter that needs its own render target is not one of these, but for
/// `Custom`, a filter in a file of its own (spec §11 WF-12). The order is the
/// shader's code for each of the seven: append, never reorder.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum FilterKind {
    #[default]
    Blur,
    Sharpen,
    Pixelate,
    Sepia,
    Noir,
    Vignette,
    Invert,
    Custom,
}

/// A mirrored copy of the layer drawn below it, fading out (M3).
///
/// `height` is a fraction rather than pixels so a reflection survives a
/// scale change: half the layer, however big the layer is. `falloff` is how
/// far it fades across that height (0 not at all, 1 transparent at its end).
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Reflection {
    /// Opacity of the reflection where it touches the layer.
    pub opacity: f64,
    /// How much of the layer is mirrored, as a fraction of its CROPPED
    /// height.
    pub height: f64,
    /// Source pixels between the layer's bottom edge and the reflection.
    pub gap: f64,
    /// How fast the mirrored copy fades out: 0 does not fade at all, 1
    /// reaches transparent exactly at `height`.
    pub falloff: f64,
}

impl Default for Reflection {
    /// The glassy shelf: a dim half-height mirror hard against the layer.
    fn default() -> Self {
        Reflection {
            opacity: 0.35,
            height: 0.5,
            gap: 0.0,
            falloff: 1.0,
        }
    }
}

/// How a layer combines with what is already on the canvas (format version
/// 6, road map 2's phase 6) — what turns a shape clip into a tint, a glow
/// or a matte instead of a sticker. Eight modes: `Normal`, six separable
/// blends the fragment stage computes from one source and one destination
/// fragment, and `Add`, which is plus-lighter rather than a separable
/// blend at all. The formulas live once, in `Compositor.metal`'s
/// `blendPremultiplied`; nothing in the core computes a colour, it only
/// says WHICH (spec §7).
///
/// **Declaration order IS a contract.** It is the shader discriminant, the
/// way [`crate::model::ObscureKind`]'s is: `ProjectSnapshot.swift` derives
/// `shaderCode` from the case index and `Compositor.metal` compares against
/// integer constants in this order. A mode may be added at the END; the
/// eight here may never be reordered or removed. The JSON spelling of each
/// is persisted as well, so a rename needs a migration step.
///
/// `Normal` is 0 with no `+1` offset, unlike the filter and obscure
/// discriminants, where 0 is reserved for "empty slot". There is nothing to
/// reserve — a layer has exactly one blend mode — and reserving it would
/// cost the property that makes this field safe to add to a shipped schema:
/// a zeroed uniform block, a recipe emitted by an older core and a file
/// with no `blend` key must all render source-over, which is what every
/// project drew before the key existed. Three absences, one value, no code
/// in between.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum BlendMode {
    #[default]
    Normal,
    Multiply,
    Screen,
    Add,
    Overlay,
    Darken,
    Lighten,
    Difference,
}
