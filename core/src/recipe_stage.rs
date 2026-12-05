//! A 3D level's `stages` entry (spec §7.3, §11 ST-7): [`StageLevel`], one
//! level at one instant, and the object the recipe publishes for it.
//!
//! Which walk-levels are filmed, the chain each layer is drawn into, and the
//! split of opacity, cut, transition and blend between a layer and its
//! levels are `recipe_stage_walk.rs`'s (ST-14 as amended at ST3); it builds
//! each level's [`StageLevel`] and hands [`StageLevel::object`] the shares
//! it owns. A level carries its container's placement in the space of the
//! level outside it (`frame`, `null` when no nest clip was entered), the
//! camera's numbers in card millimetres, and, for an outermost level, the
//! card's outline in canvas pixels ([`to_canvas`]).

use serde_json::{Map, Value};

use crate::evaluate::{json, number};
use crate::model::{BlendMode, StageDof};
use crate::nest::{rotate, Frame};
use crate::stage_camera::{card_mm, Camera};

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
    /// The card's corners in CANVAS pixels, top-left origin (container
    /// pixels through `frame`); `None` when a corner is not in front of the
    /// camera, and for a level inside another (until ST7).
    pub outline: Option<[(f64, f64); 4]>,
}

fn vector(v: [f64; 3]) -> Value {
    Value::Array(v.iter().map(|c| number(*c)).collect())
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
            match self.frame {
                Some(frame) => {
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
                None => Value::Null,
            },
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
        let mut camera = Map::new();
        camera.insert("eye".to_string(), vector(self.camera.eye));
        camera.insert("right".to_string(), vector(self.camera.right));
        camera.insert("up".to_string(), vector(self.camera.up));
        camera.insert("forward".to_string(), vector(self.camera.forward));
        camera.insert("focus".to_string(), number(self.camera.focus));
        out.insert(
            "cameras".to_string(),
            Value::Array(vec![Value::Object(camera)]),
        );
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
        Value::Object(out)
    }
}
