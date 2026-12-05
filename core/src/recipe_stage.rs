//! A 3D level's `stages` entry (spec §7.3, §11 ST-7): [`StageLevel`], one
//! level at one instant, and the object the recipe publishes for it.
//!
//! Which walk-levels are filmed, the chain each layer is drawn into, and the
//! split of opacity, cut, transition and blend between a layer and its
//! levels are `recipe_stage_walk.rs`'s (ST-14 as amended at ST3); it builds
//! each level's [`StageLevel`] and hands [`StageLevel::object`] the shares
//! it owns. A level carries its container's placement in the space of the
//! level outside it (`frame`, `null` when no nest clip was entered), the
//! camera's numbers in card millimetres — one camera, or the sixteen
//! sub-frame shots `recipe_stage_shutter.rs` answers when the camera or the
//! placement moves across the shutter (ST-12 as amended at ST5) — and the
//! card's outline in canvas pixels ([`to_canvas`]; a level inside another
//! carried through each outer camera, `recipe_stage_outline.rs`, ST-7 as
//! amended at ST7), and, last, the look at the instant ([`StageLook`], ST-7
//! as amended at ST6).

use serde_json::{Map, Value};

use crate::evaluate::{json, number};
use crate::model::{BlendMode, Color, Stage, StageBloom, StageDof};
use crate::nest::{rotate, Frame};
use crate::recipe_stage_shutter::StageShot;
use crate::stage_camera::{card_mm, light_direction, light_sigma, Camera};

/// A level's look at the instant (ST-7 as amended at ST6): the light's
/// direction in the card's frame and its lobe's width in radians, its
/// strength and colour, the screen's brightness, bloom, the exposure's gain
/// `2^exposure` and the shoulder. Swift derives none of these numbers.
#[derive(Debug, Clone, Copy)]
pub(crate) struct StageLook {
    pub direction: [f64; 3],
    pub sigma: f64,
    pub strength: f64,
    pub color: Color,
    pub brightness: f64,
    pub bloom: StageBloom,
    pub gain: f64,
    pub shoulder: f64,
}

impl StageLook {
    /// The look of an evaluated, clamped stage.
    pub(crate) fn of(stage: &Stage) -> StageLook {
        StageLook {
            direction: light_direction(stage),
            sigma: light_sigma(stage),
            strength: stage.light.strength,
            color: stage.light.color,
            brightness: stage.brightness,
            bloom: stage.bloom,
            gain: stage.exposure.exp2(),
            shoulder: stage.shoulder,
        }
    }

    /// The level's `look` entry (spec §7.3).
    fn object(&self) -> Value {
        let mut light = Map::new();
        light.insert("direction".to_string(), vector(self.direction));
        light.insert("sigma".to_string(), number(self.sigma));
        light.insert("strength".to_string(), number(self.strength));
        light.insert(
            "color".to_string(),
            Value::Array(self.color.iter().map(|c| number(*c)).collect()),
        );
        let mut bloom = Map::new();
        bloom.insert("strength".to_string(), number(self.bloom.strength));
        bloom.insert("threshold".to_string(), number(self.bloom.threshold));
        let mut out = Map::new();
        out.insert("light".to_string(), Value::Object(light));
        out.insert("brightness".to_string(), number(self.brightness));
        out.insert("bloom".to_string(), Value::Object(bloom));
        out.insert("gain".to_string(), number(self.gain));
        out.insert("shoulder".to_string(), number(self.shoulder));
        Value::Object(out)
    }
}

/// One level at one instant (module doc).
pub(crate) struct StageLevel {
    pub id: usize,
    /// Its clip's walk-level: the container's nest depth, 0 the timeline.
    pub level: usize,
    /// The container canvas in pixels: the card.
    pub size: (f64, f64),
    /// The container's placement in the space of the level outside it (the
    /// canvas for an outermost level); `None` when no nest clip was entered.
    pub frame: Option<Frame>,
    /// 2 when the surface is drawn at twice the destination's size (ST-10).
    pub surface: u8,
    /// The lens in frame widths.
    pub focal: f64,
    /// The lens opening's radius in card mm, 0 head-on (ST-7 as amended at
    /// ST4), and depth of field's method.
    pub aperture: f64,
    pub dof: StageDof,
    pub camera: Camera,
    /// The sixteen sub-frame shots across its clip's shutter (ST-12 as
    /// amended at ST5), or empty: one camera, `camera`.
    pub shots: Vec<StageShot>,
    /// The card's corners in CANVAS pixels, top-left origin (container
    /// pixels through `frame`, and through each outer level's camera and
    /// `frame` for a level inside another); `None` when a corner is not in
    /// front of a camera on the way.
    pub outline: Option<[(f64, f64); 4]>,
    /// The look at the instant, also under sixteen cameras.
    pub look: StageLook,
}

fn vector(v: [f64; 3]) -> Value {
    Value::Array(v.iter().map(|c| number(*c)).collect())
}

/// A container's placement as the recipe publishes it.
fn placement(frame: &Frame) -> Value {
    let mut placed = Map::new();
    placed.insert("x".to_string(), number(frame.x));
    placed.insert("y".to_string(), number(frame.y));
    placed.insert("scale".to_string(), number(frame.scale));
    placed.insert("rotation".to_string(), number(frame.rotation));
    placed.insert(
        "clip_rect".to_string(),
        frame.clip_rect.map_or(Value::Null, |rect| json(&rect)),
    );
    Value::Object(placed)
}

/// One `cameras` entry's `{eye, right, up, forward, focus}`.
fn camera_entry(camera: &Camera) -> Map<String, Value> {
    let mut entry = Map::new();
    entry.insert("eye".to_string(), vector(camera.eye));
    entry.insert("right".to_string(), vector(camera.right));
    entry.insert("up".to_string(), vector(camera.up));
    entry.insert("forward".to_string(), vector(camera.forward));
    entry.insert("focus".to_string(), number(camera.focus));
    entry
}

/// The container pixel `point` (top-left origin) of a container of `size`
/// placed by `frame` in a canvas of `canvas` pixels, in canvas pixels
/// (top-left origin); the point itself on the timeline.
pub(crate) fn to_canvas(
    point: (f64, f64),
    frame: Option<Frame>,
    size: (f64, f64),
    canvas: (f64, f64),
) -> (f64, f64) {
    let Some(frame) = frame else {
        return point;
    };
    let (dx, dy) = rotate(
        (point.0 - size.0 / 2.0) * frame.scale,
        (point.1 - size.1 / 2.0) * frame.scale,
        frame.rotation,
    );
    (canvas.0 / 2.0 + frame.x + dx, canvas.1 / 2.0 + frame.y + dy)
}

impl StageLevel {
    /// A sub-frame shot's `cameras` entry: the camera's keys, its `focal`
    /// and `aperture`, then its `frame` only when the level's own `frame` is
    /// not `null` (ST-7 as amended at ST5).
    fn shot_entry(&self, shot: &StageShot) -> Value {
        let mut entry = camera_entry(&shot.camera);
        entry.insert("focal".to_string(), number(shot.focal));
        entry.insert("aperture".to_string(), number(shot.aperture));
        if self.frame.is_some() {
            entry.insert(
                "frame".to_string(),
                shot.frame.as_ref().map_or(Value::Null, placement),
            );
        }
        Value::Object(entry)
    }

    /// The level's `stages` entry (spec §7.3): `opacity`, `blend`, `cut` and
    /// `transition` are the shares it owns (`recipe_stage_walk.rs`), and
    /// `dissolves` the count of its layers' routed dissolves outside it.
    pub(crate) fn object(
        &self,
        clip: u32,
        opacity: f64,
        blend: BlendMode,
        cut: Value,
        transition: Value,
        dissolves: usize,
    ) -> Value {
        let mut out = Map::new();
        out.insert("id".to_string(), Value::from(self.id));
        out.insert("clip".to_string(), Value::from(clip));
        out.insert("level".to_string(), Value::from(self.level));
        out.insert(
            "size".to_string(),
            Value::Array(vec![number(self.size.0), number(self.size.1)]),
        );
        out.insert(
            "frame".to_string(),
            self.frame.as_ref().map_or(Value::Null, placement),
        );
        out.insert("opacity".to_string(), number(opacity));
        out.insert("blend".to_string(), json(&blend));
        out.insert("transition".to_string(), transition);
        out.insert("dissolves".to_string(), Value::from(dissolves));
        out.insert("matte".to_string(), cut);
        out.insert("surface".to_string(), Value::from(self.surface));
        let (card_w, card_h) = card_mm(self.size);
        out.insert(
            "card".to_string(),
            Value::Array(vec![number(card_w), number(card_h)]),
        );
        out.insert("focal".to_string(), number(self.focal));
        out.insert("aperture".to_string(), number(self.aperture));
        out.insert("dof".to_string(), json(&self.dof));
        let cameras = if self.shots.is_empty() {
            vec![Value::Object(camera_entry(&self.camera))]
        } else {
            self.shots
                .iter()
                .map(|shot| self.shot_entry(shot))
                .collect()
        };
        out.insert("cameras".to_string(), Value::Array(cameras));
        out.insert(
            "outline".to_string(),
            match self.outline {
                Some(corners) => Value::Array(
                    corners
                        .iter()
                        .map(|(x, y)| Value::Array(vec![number(*x), number(*y)]))
                        .collect(),
                ),
                None => Value::Null,
            },
        );
        out.insert("look".to_string(), self.look.object());
        Value::Object(out)
    }
}
