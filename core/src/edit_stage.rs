//! `add_camera_action` — aiming a filmed clip's camera at a region of the
//! canvas, or putting its focus on a point (spec §6, §11 ST-15 as amended
//! at ST7).
//!
//! Like `add_zoom_action` (`edit_zoom.rs`), the op is an ordinary action
//! whose end patch holds numbers nobody should derive twice: this one's are
//! the stage's `target` and `framing`, and its `focus`. The canvas mode, the
//! inspector's button and the MCP tool all ask the core.
//!
//! # The frame
//!
//! `region` is a [`ZoomRegion`] in CANVAS pixels: `x`, `y` its centre as an
//! offset from the canvas's centre, y down, `width`, `height` its size;
//! `focus` `[x, y]` is a canvas point in the same frame. The canvas is
//! `self.canvas`, the project's or, under `scope`, the nest's: the container
//! a filmed clip's card fills (ST-3).
//!
//! # The solve
//!
//! Every point is un-projected through the camera the clip's stage
//! describes evaluated at the action's start (`stage_camera.rs`'s
//! [`unproject`]), so an earlier action's tilt, turn, roll or target is the
//! view the region was drawn on. The new target is the plane point P under
//! the region's centre, as a card fraction; the new framing is
//!
//! ```text
//! framing′ = share × depth(P) ÷ (card width × lens ÷ 36)
//! ```
//!
//! with `share` `max(width ÷ W, height ÷ H)` for `fit` and `min` for `fill`.
//! The end camera is the start camera translated (the angles and the lens
//! are not keyed), so a card length at P's depth scales by exactly
//! `depth(P) ÷ d′`; centred on the target it is the current framing times
//! the share. Target and focus clamp to ±0.5 and the framing to its range.
//! With neither `region` nor `focus` the end is flat: target 0, 0, framing 1
//! and no tilt, turn or roll.

use serde_json::{json, Value};

use crate::edit_zoom::{check_region, ZoomFit, ZoomRegion};
use crate::model::{Curve, Project, Stage, STAGE_FRAMING_MAX, STAGE_FRAMING_MIN, STAGE_TARGET_MAX};
use crate::outcome::Outcome;
use crate::stage_camera::{camera, card_mm, depth, focal, unproject, Camera};
use crate::time::Ticks;

/// The curve an aim gets when the caller names none (ST-15): `smooth`, so a
/// chain of aims glides through each.
pub(crate) const DEFAULT_CAMERA_CURVE: Curve = Curve::Smooth;

/// The canvas a solve reads: its size and the stage's camera over it.
struct View {
    size: (f64, f64),
    stage: Stage,
    camera: Camera,
}

impl View {
    /// The plane point under the canvas point `offset` (from the canvas's
    /// centre, y down), or `None` when its ray misses the plane.
    fn plane_point(&self, offset: (f64, f64)) -> Option<[f64; 3]> {
        let pixel = (self.size.0 / 2.0 + offset.0, self.size.1 / 2.0 + offset.1);
        unproject(&self.camera, focal(&self.stage), self.size, pixel)
    }

    /// A plane point as the stage's `{x, y}` card fraction, clamped.
    fn fraction(&self, point: [f64; 3]) -> Value {
        let (card_w, card_h) = card_mm(self.size);
        let clamp = |v: f64| v.clamp(-STAGE_TARGET_MAX, STAGE_TARGET_MAX);
        json!({"x": clamp(point[0] / card_w), "y": clamp(-point[1] / card_h)})
    }

    /// The framing that brings `region`, centred on `point`, to the frame.
    fn framing(&self, point: [f64; 3], region: &ZoomRegion, fit: ZoomFit) -> f64 {
        let across = region.width / self.size.0;
        let down = region.height / self.size.1;
        let share = match fit {
            ZoomFit::Fit => across.max(down),
            ZoomFit::Fill => across.min(down),
        };
        let (card_w, _) = card_mm(self.size);
        let framing = share * depth(&self.camera, point) / (card_w * focal(&self.stage));
        framing.clamp(STAGE_FRAMING_MIN, STAGE_FRAMING_MAX)
    }
}

impl Project {
    /// Adds an action at CLIP time `at` whose end aims the clip's camera at
    /// `region` and puts its focus on `focus` (module doc). Refuses a clip
    /// with no base `video.stage`, a region centre or focus whose ray misses
    /// the card's plane, and wherever `add_action`, `set_action` and
    /// `set_action_end` refuse; `Err` on an unknown clip, a region
    /// `check_region` names, a focus that is not two finite numbers, and
    /// `add_action`'s own.
    #[allow(clippy::too_many_arguments)]
    pub fn add_camera_action(
        &self,
        clip: u32,
        at: Ticks,
        duration: Option<Ticks>,
        region: Option<ZoomRegion>,
        focus: Option<[f64; 2]>,
        fit: Option<ZoomFit>,
        curve: Option<Curve>,
    ) -> Result<Outcome, String> {
        let target = self.require_clip(clip)?.clone();
        if let Some(region) = region.as_ref() {
            check_region(region)?;
        }
        if let Some(point) = focus {
            for (index, value) in point.iter().enumerate() {
                if !value.is_finite() {
                    return Err(format!(
                        "focus[{index}] must be a finite number, not {value}"
                    ));
                }
            }
        }
        if target
            .video
            .as_ref()
            .and_then(|v| v.stage.as_ref())
            .is_none()
        {
            return Ok(Outcome::Refused(format!(
                "clip {clip} is not filmed in 3D; set_video {{stage: {{}}}} films it"
            )));
        }

        let start = self.snapped(at);
        let size = (f64::from(self.canvas.width), f64::from(self.canvas.height));
        let stage = self
            .evaluate_clip(&target, start)
            .video
            .stage
            .unwrap_or_default();
        let view = View {
            size,
            camera: camera(&stage, size),
            stage,
        };

        let mut keys = serde_json::Map::new();
        if let Some(region) = region.as_ref() {
            let Some(point) = view.plane_point((region.x, region.y)) else {
                return Ok(Outcome::Refused(
                    "the region's center is not on the card as the camera films it at the action's start"
                        .to_string(),
                ));
            };
            keys.insert("target".to_string(), view.fraction(point));
            let framing = view.framing(point, region, fit.unwrap_or_default());
            keys.insert("framing".to_string(), json!(framing));
        }
        if let Some([x, y]) = focus {
            let Some(point) = view.plane_point((x, y)) else {
                return Ok(Outcome::Refused(
                    "the focus point is not on the card as the camera films it at the action's start"
                        .to_string(),
                ));
            };
            keys.insert("focus".to_string(), view.fraction(point));
        }
        if keys.is_empty() {
            keys =
                json!({"target": {"x": 0, "y": 0}, "framing": 1, "tilt": 0, "turn": 0, "roll": 0})
                    .as_object()
                    .cloned()
                    .unwrap_or_default();
        }
        let patch = json!({"video": {"stage": Value::Object(keys)}});

        // Every later refusal is inherited verbatim: this op IS `add_action`
        // + `set_action` + `set_action_end`, as `add_zoom_action` is.
        let id = self.next_id;
        let mut next = match self.add_action(clip, at, duration)? {
            Outcome::Applied(next) => next,
            Outcome::Identity => return Ok(Outcome::Identity),
            Outcome::Refused(why) => return Ok(Outcome::Refused(why)),
        };
        let curve = curve.unwrap_or(DEFAULT_CAMERA_CURVE);
        match next.set_action(clip, id, None, None, Some(curve))? {
            Outcome::Applied(recurved) => next = recurved,
            Outcome::Identity => {}
            Outcome::Refused(why) => return Ok(Outcome::Refused(why)),
        }
        match next.set_action_end(clip, id, &patch, &[], None, None)? {
            Outcome::Applied(patched) => next = patched,
            Outcome::Identity => {}
            Outcome::Refused(why) => return Ok(Outcome::Refused(why)),
        }
        self.finish(next)
    }
}
