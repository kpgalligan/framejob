//! The 3D camera's model vocabulary (formats 45, 46 and 47, spec §11 ST-5):
//! [`Stage`], a clip's `video.stage` — the clip filmed in 3D on a card — with
//! [`StagePoint`], [`StageDof`], [`StageLight`], [`StageBloom`], its defaults
//! and the ranges `stage_check.rs` checks and clamps to.
//!
//! Re-exported whole by `model_props.rs` (and so by `model.rs`), so every
//! `crate::model::Stage` path resolves. The camera it describes is
//! `stage_camera.rs`'s (ST-2); what the recipe makes of it is
//! `recipe_stage.rs`'s (ST-7). ST2 carried the camera's keys; ST4 adds the
//! lens's (`focus`, `f_number`, `dof`, format 46); ST6 the look's (`light`,
//! `brightness`, `bloom`, `exposure`, `shoulder`, format 47).

use serde::{Deserialize, Serialize};

use crate::model::Color;

/// `video.stage.target`'s range on each axis: a fraction of the card from
/// its centre (ST-5).
pub const STAGE_TARGET_MAX: f64 = 0.5;
/// `video.stage.framing`'s range: the fraction of the card's width the frame
/// spans at the target (ST-5).
pub const STAGE_FRAMING_MIN: f64 = 0.05;
pub const STAGE_FRAMING_MAX: f64 = 4.0;
/// `tilt` and `turn` are held to ±85° so the camera stays in front of the
/// card, which has no back (ST-2).
pub const STAGE_ANGLE_MAX: f64 = 85.0;
/// `roll`'s range in degrees (ST-2).
pub const STAGE_ROLL_MAX: f64 = 180.0;
/// `lens`'s range, mm on a 36 mm-wide sensor (ST-5).
pub const STAGE_LENS_MIN: f64 = 12.0;
pub const STAGE_LENS_MAX: f64 = 200.0;
/// The card's width in mm across the container canvas's width (ST-6).
pub const STAGE_CARD_MM: f64 = 320.0;
/// The sensor's width in mm across the frame's width (ST-6).
pub const STAGE_SENSOR_MM: f64 = 36.0;
/// Below this framing the surface is drawn at twice the destination's size,
/// so a close-up reads the card's own detail (ST-10).
pub const STAGE_DOUBLE_BELOW: f64 = 0.75;
/// `f_number`'s range, in f-stops (ST-5).
pub const STAGE_F_NUMBER_MIN: f64 = 1.0;
pub const STAGE_F_NUMBER_MAX: f64 = 22.0;
/// The least focus distance a camera publishes, mm (ST-6 as amended at ST4):
/// a focus point at or behind the eye's plane would otherwise give a zero or
/// negative distance, which no lens focuses at.
pub const STAGE_FOCUS_MIN_MM: f64 = 1.0;
/// `light.around`'s range in degrees, from above, clockwise seen from the
/// front, and `light.height`'s, above the card's plane (ST-5).
pub const STAGE_LIGHT_AROUND_MAX: f64 = 180.0;
pub const STAGE_LIGHT_HEIGHT_MAX: f64 = 90.0;
/// `light.strength`'s range, × the spike's key light (ST-5, ST-13).
pub const STAGE_LIGHT_STRENGTH_MAX: f64 = 4.0;
/// `brightness`'s range, × reference white (ST-5).
pub const STAGE_BRIGHTNESS_MAX: f64 = 8.0;
/// `bloom.threshold`'s range, in reference whites (ST-5).
pub const STAGE_BLOOM_THRESHOLD_MAX: f64 = 4.0;
/// `exposure`'s range, ± EV (ST-5).
pub const STAGE_EXPOSURE_MAX: f64 = 4.0;
/// The light's lobe width at softness 1, and its least, in degrees (ST-7 as
/// amended at ST6): softness 0.3 is the spike's 12°.
pub const STAGE_LIGHT_SIGMA_DEG: f64 = 40.0;
pub const STAGE_LIGHT_SIGMA_MIN_DEG: f64 = 0.5;

/// A point on the card as fractions of its width and height from its centre,
/// y down (ST-5). `{}` reads as the centre.
#[derive(Debug, Clone, Copy, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct StagePoint {
    pub x: f64,
    pub y: f64,
}

/// Depth of field's method (ST-11): `accumulated` averages lens samples,
/// `gathered` gathers taps over one pinhole picture.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum StageDof {
    #[default]
    Accumulated,
    Gathered,
}

/// The light fixed to the stage (ST-5, ST-13): its direction (`around`,
/// `height`, degrees), its softness 0…1, its strength 0…4 and its colour,
/// whose alpha scales the strength. `{}` reads as the defaults.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct StageLight {
    pub around: f64,
    pub height: f64,
    pub softness: f64,
    pub strength: f64,
    pub color: Color,
}

impl Default for StageLight {
    fn default() -> Self {
        StageLight {
            around: 45.0,
            height: 35.0,
            softness: 0.3,
            strength: 1.0,
            color: [1.0, 1.0, 1.0, 1.0],
        }
    }
}

/// Bloom (ST-5, ST-13): its mix 0…1 and its threshold in reference whites
/// 0…4. `{}` reads as the defaults.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct StageBloom {
    pub strength: f64,
    pub threshold: f64,
}

impl Default for StageBloom {
    fn default() -> Self {
        StageBloom {
            strength: 0.0,
            threshold: 1.0,
        }
    }
}

/// A clip's `video.stage` (ST-5): written only when set, and then with every
/// key in this order; `{}` reads as the defaults. Its presence and its `dof`
/// are the base's at every time (`stage_check.rs`'s `restore_base_stage`);
/// every number animates.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Stage {
    /// Where the camera looks, −0.5…0.5 on each axis.
    pub target: StagePoint,
    /// 0.05…4; 1 is the whole card's width.
    pub framing: f64,
    /// Degrees, −85…85; above 0 the camera is above the card looking down.
    pub tilt: f64,
    /// Degrees, −85…85; above 0 the camera is to the card's right.
    pub turn: f64,
    /// Degrees, −180…180; above 0 the picture turns clockwise on screen.
    pub roll: f64,
    /// mm, 12…200.
    pub lens: f64,
    /// The point the lens focuses on, as `target`; `None` (written `null`)
    /// follows the target.
    pub focus: Option<StagePoint>,
    /// f-stops, 1…22.
    pub f_number: f64,
    /// The method, the base's at every time.
    pub dof: StageDof,
    /// The light fixed to the stage.
    pub light: StageLight,
    /// The picture's light, × reference white, 0…8.
    pub brightness: f64,
    pub bloom: StageBloom,
    /// EV, −4…4.
    pub exposure: f64,
    /// The fraction of the output's range rolled toward its peak, 0…1.
    pub shoulder: f64,
}

impl Default for Stage {
    fn default() -> Self {
        Stage {
            target: StagePoint::default(),
            framing: 1.0,
            tilt: 0.0,
            turn: 0.0,
            roll: 0.0,
            lens: 50.0,
            focus: None,
            f_number: 2.8,
            dof: StageDof::Accumulated,
            light: StageLight::default(),
            brightness: 1.0,
            bloom: StageBloom::default(),
            exposure: 0.0,
            shoulder: 0.0,
        }
    }
}

impl Stage {
    /// Whether this camera films the card exactly as the flat picture (ST-4
    /// as amended at ST2): the target at the centre, framing 1 and no angle,
    /// compared as exact `f64`s. The lens does not count: at framing 1 every
    /// lens gives the same picture head-on; nor do focus, f-number and the
    /// method: head-on the card is at one depth, sharp at any of them.
    pub fn camera_is_neutral(&self) -> bool {
        self.target.x == 0.0
            && self.target.y == 0.0
            && self.framing == 1.0
            && self.tilt == 0.0
            && self.turn == 0.0
            && self.roll == 0.0
    }

    /// Whether the stage films the card exactly as the flat picture (ST-4 as
    /// amended at ST6): a neutral camera and a neutral finish — brightness 1,
    /// exposure 0, shoulder 0 and bloom strength 0, exact. The light and the
    /// bloom's threshold never count: head-on the light adds nothing, and no
    /// bloom keeps nothing whatever its threshold.
    pub fn is_neutral(&self) -> bool {
        self.camera_is_neutral()
            && self.brightness == 1.0
            && self.exposure == 0.0
            && self.shoulder == 0.0
            && self.bloom.strength == 0.0
    }
}
