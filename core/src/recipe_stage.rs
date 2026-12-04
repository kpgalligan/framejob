//! The 3D levels at one instant (spec §7.3, §11 ST-7): which covering
//! instances are filmed in 3D, the level each one is, and the recipe's
//! `stages` entry for it.
//!
//! ### Which instances are filmed
//!
//! An instance is FILMED when its evaluated, clamped `video.stage` is present
//! and not neutral (ST-4: so a neutral stage publishes nothing and the frame
//! is byte-identical to 3D off), it is not drawn into a matte (ST-14: a matte
//! layer is drawn flat, its stage ignored as its shadow is), and its clip is
//! neither a nest nor an adjustment clip (the ops refuse both; a hand-written
//! file's is ignored). Each filmed instance is one level (ST2: one layer per
//! level; ST3 brings a nest clip's many).
//!
//! ### The contract with the compositor
//!
//! Ids are dense from 0, in instance order — layers back to front, as
//! `recipe_dissolve.rs` numbers its dissolves. The filmed layer's `stage` is
//! `[id]`; its placement is relative to its own container (the fold stops at
//! the level), with opacity 1, blend `normal`, no `clip_rect` and no `matte`,
//! because the level carries the container's placement in the destination
//! (`frame`) and applies the layer's opacity, blend and matte cut once, when
//! the filmed picture is composited. `recipe.rs`'s `layer` writes both halves
//! from one evaluation; [`StageLevel::object`] is the `stages` entry.

use serde_json::{Map, Value};

use crate::edit_adjustment::is_adjustment;
use crate::evaluate::{json, number};
use crate::model::{BlendMode, Project, Source, STAGE_DOUBLE_BELOW};
use crate::nest::{rotate, Frame, Instance};
use crate::stage_camera::{camera, card_mm, focal, outline, Camera};
use crate::time::Ticks;

/// One filmed instance's level at one instant (module doc).
pub(crate) struct StageLevel {
    pub id: usize,
    /// The container's nest depth: 0 is the timeline.
    pub level: usize,
    /// The container canvas in pixels.
    pub size: (f64, f64),
    /// The container's placement in the destination; `None` on the timeline.
    pub frame: Option<Frame>,
    /// 2 when the surface is drawn at twice the destination's size (ST-10).
    pub surface: u8,
    /// The lens in frame widths.
    pub focal: f64,
    pub camera: Camera,
    /// The card's corners in CANVAS pixels, top-left origin (container
    /// pixels through `frame`); `None` when a corner is not in front of the
    /// camera.
    pub outline: Option<[(f64, f64); 4]>,
}

fn vector(v: [f64; 3]) -> Value {
    Value::Array(v.iter().map(|c| number(*c)).collect())
}

/// The container pixel `point` (top-left origin) of a container of `size`
/// placed by `frame` in a canvas of `canvas` pixels, in canvas pixels
/// (top-left origin); the point itself on the timeline.
fn to_canvas(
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
    /// The level's `stages` entry (spec §7.3): `opacity`, `blend` and `cut`
    /// are what the flat layer would have carried.
    pub(crate) fn object(&self, clip: u32, opacity: f64, blend: BlendMode, cut: Value) -> Value {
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
        // Transitions stay on the filmed layer until ST3 (ST-14 as amended).
        out.insert("transition".to_string(), Value::Null);
        out.insert("matte".to_string(), cut);
        out.insert("surface".to_string(), Value::from(self.surface));
        let (card_w, card_h) = card_mm(self.size);
        out.insert(
            "card".to_string(),
            Value::Array(vec![number(card_w), number(card_h)]),
        );
        out.insert("focal".to_string(), number(self.focal));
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

/// A layer's `matte` cut ids as the level carries them: its `matte.cut`, or
/// `[]` with none.
pub(crate) fn matte_cut(matte: &Value) -> Value {
    matte
        .get("cut")
        .filter(|cut| cut.is_array())
        .cloned()
        .unwrap_or_else(|| Value::Array(Vec::new()))
}

impl Project {
    /// The level of each instance at `t`, aligned with `instances`: `None`
    /// for one drawn flat (module doc). `drawn_into` is `frame_mattes`'
    /// answer, aligned the same way.
    pub(crate) fn frame_stages(
        &self,
        instances: &[Instance<'_>],
        t: Ticks,
        drawn_into: &[bool],
    ) -> Vec<Option<StageLevel>> {
        let mut next = 0;
        instances
            .iter()
            .enumerate()
            .map(|(i, instance)| {
                if drawn_into.get(i).copied().unwrap_or(false)
                    || is_adjustment(instance.clip)
                    || matches!(instance.clip.source, Source::Nest { .. })
                {
                    return None;
                }
                let stage = self
                    .evaluate_clip(instance.clip, instance.clip_time(t))
                    .video
                    .stage
                    .filter(|stage| !stage.is_neutral())?;
                let size = self.container(&instance.inside);
                let camera = camera(&stage, size);
                let focal = focal(&stage);
                let frame = (!instance.inside.is_empty()).then(|| self.frame_of(instance, t));
                let canvas = (f64::from(self.canvas.width), f64::from(self.canvas.height));
                let id = next;
                next += 1;
                Some(StageLevel {
                    id,
                    level: instance.inside.len(),
                    size,
                    frame,
                    surface: if stage.framing < STAGE_DOUBLE_BELOW {
                        2
                    } else {
                        1
                    },
                    focal,
                    camera,
                    outline: outline(&camera, focal, size)
                        .map(|corners| corners.map(|p| to_canvas(p, frame, size, canvas))),
                })
            })
            .collect()
    }
}
