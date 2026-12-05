//! The 3D camera (spec §11 ST-2, ST-6, ST-7): pure functions from an
//! evaluated [`Stage`] and its container canvas's size to the camera's eye,
//! basis and focus distance in card millimetres, the lens opening
//! ([`aperture`]), and the card's outline as that camera films it.
//!
//! ### The frame
//!
//! The card lies in the plane z = 0, centred on the origin, `STAGE_CARD_MM`
//! wide and as tall as the container's aspect makes it; +X is the picture's
//! right, +Y its up and +Z toward a head-on camera. The camera is aimed at
//! the target T on the card from `d = framing × W × lens ÷ 36` along the
//! direction `o = (cos tilt · sin turn, sin tilt, cos tilt · cos turn)`, so a
//! lens change at a fixed framing keeps the target's size (ST-2). Its right
//! and up axes are the head-on axes turned by the tilt and the turn, then
//! rolled: roll above 0 turns the picture clockwise on screen, the sign of
//! `video.rotation`.
//!
//! ### The projection
//!
//! A card point P films to `(fx, fy) = focal × ((P − eye)·right, (P −
//! eye)·up) ÷ ((P − eye)·forward)` in frame widths from the frame's centre,
//! `focal = lens ÷ 36`, and to the container pixel `(w·(0.5 + fx), h/2 −
//! w·fy)`, top-left origin. At the neutral camera the card fills the frame
//! exactly, which is what ST-4's flat default rests on. The inverse
//! ([`unproject`]) meets a pixel's ray with the card's plane, for ST7's
//! `add_camera_action` (ST-15 as amended at ST7).
//!
//! ### The lens (ST-6 and ST-7 as amended at ST4)
//!
//! The focus distance is the target's distance `d` when no focus point is
//! set, and otherwise the focus point's view depth `(F − eye)·forward`,
//! floored at `STAGE_FOCUS_MIN_MM`. The opening's radius is `lens ÷ (2 ×
//! f_number)` mm, and exactly 0 head-on (tilt and turn both 0): every card
//! point is then at the focus distance's plane, so nothing blurs, and the
//! pinhole's exact bytes stand (ST-4).
//!
//! ### The light (ST-7 and ST-13 as amended at ST6)
//!
//! The light is fixed to the stage, so its direction is in the card's
//! frame, not the camera's: [`light_direction`] is the unit vector toward
//! it, `around` degrees clockwise from above seen from the front and
//! `height` degrees above the card's plane; [`light_sigma`] its lobe's width
//! in radians.

use crate::model::{
    Stage, STAGE_CARD_MM, STAGE_FOCUS_MIN_MM, STAGE_LIGHT_SIGMA_DEG, STAGE_LIGHT_SIGMA_MIN_DEG,
    STAGE_SENSOR_MM,
};

/// One camera in card millimetres (ST-7): its eye, its unit right, up and
/// forward axes, and the distance from the eye to the target along forward.
#[derive(Debug, Clone, Copy, PartialEq)]
pub(crate) struct Camera {
    pub eye: [f64; 3],
    pub right: [f64; 3],
    pub up: [f64; 3],
    pub forward: [f64; 3],
    pub focus: f64,
}

/// The card's size in mm for a container of `size` pixels (ST-6): 320 mm
/// across its width, its height by the container's aspect.
pub(crate) fn card_mm(size: (f64, f64)) -> (f64, f64) {
    let (w, h) = size;
    let aspect = if w > 0.0 { h / w } else { 1.0 };
    (STAGE_CARD_MM, STAGE_CARD_MM * aspect)
}

/// The lens in frame widths: the focal length over the sensor's width.
pub(crate) fn focal(stage: &Stage) -> f64 {
    stage.lens / STAGE_SENSOR_MM
}

/// The camera an evaluated, clamped stage describes over a container of
/// `size` pixels (module doc).
pub(crate) fn camera(stage: &Stage, size: (f64, f64)) -> Camera {
    let (card_w, card_h) = card_mm(size);
    let target = [stage.target.x * card_w, -stage.target.y * card_h, 0.0];
    let distance = stage.framing * card_w * focal(stage);
    let (sin_tilt, cos_tilt) = stage.tilt.to_radians().sin_cos();
    let (sin_turn, cos_turn) = stage.turn.to_radians().sin_cos();
    let (sin_roll, cos_roll) = stage.roll.to_radians().sin_cos();
    let out = [cos_tilt * sin_turn, sin_tilt, cos_tilt * cos_turn];
    let right0 = [cos_turn, 0.0, -sin_turn];
    let up0 = [-sin_tilt * sin_turn, cos_tilt, -sin_tilt * cos_turn];
    let eye: [f64; 3] = std::array::from_fn(|k| target[k] + distance * out[k]);
    let forward = out.map(|v| -v);
    let focus = match stage.focus {
        None => distance,
        Some(point) => {
            let at = [point.x * card_w, -point.y * card_h, 0.0];
            let rel = [at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]];
            dot(rel, forward).max(STAGE_FOCUS_MIN_MM)
        }
    };
    Camera {
        eye,
        right: std::array::from_fn(|k| cos_roll * right0[k] + sin_roll * up0[k]),
        up: std::array::from_fn(|k| cos_roll * up0[k] - sin_roll * right0[k]),
        forward,
        focus,
    }
}

/// The lens opening's RADIUS in card mm, `lens ÷ (2 × f_number)`; exactly 0
/// when tilt and turn are both exactly 0, whatever the roll, focus and
/// f-number (module doc).
pub(crate) fn aperture(stage: &Stage) -> f64 {
    if stage.tilt == 0.0 && stage.turn == 0.0 {
        return 0.0;
    }
    stage.lens / (2.0 * stage.f_number)
}

/// The unit vector toward the stage's light in the card's frame, `(cos h ·
/// sin a, cos h · cos a, sin h)` for around a and height h (module doc).
pub(crate) fn light_direction(stage: &Stage) -> [f64; 3] {
    let (sin_a, cos_a) = stage.light.around.to_radians().sin_cos();
    let (sin_h, cos_h) = stage.light.height.to_radians().sin_cos();
    [cos_h * sin_a, cos_h * cos_a, sin_h]
}

/// The light's lobe width in radians: `max(0.5°, 40° × softness)`.
pub(crate) fn light_sigma(stage: &Stage) -> f64 {
    (STAGE_LIGHT_SIGMA_DEG * stage.light.softness)
        .max(STAGE_LIGHT_SIGMA_MIN_DEG)
        .to_radians()
}

fn dot(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

/// Where the card point `point` (mm, z = 0) films, in container pixels with
/// a top-left origin, or `None` when it is not in front of the camera.
pub(crate) fn project(
    camera: &Camera,
    focal: f64,
    size: (f64, f64),
    point: [f64; 3],
) -> Option<(f64, f64)> {
    let (w, h) = size;
    let rel = [
        point[0] - camera.eye[0],
        point[1] - camera.eye[1],
        point[2] - camera.eye[2],
    ];
    let depth = dot(rel, camera.forward);
    if depth.is_nan() || depth <= 0.0 {
        return None;
    }
    let fx = focal * dot(rel, camera.right) / depth;
    let fy = focal * dot(rel, camera.up) / depth;
    Some((w * (0.5 + fx), h / 2.0 - w * fy))
}

/// The point of the card's plane (mm, z = 0) that `camera` films at the
/// container pixel `pixel` (top-left origin): the pixel's ray `focal ×
/// forward + fx × right + fy × up` from the eye, `fx = px ÷ w − 0.5` and
/// `fy = (h ÷ 2 − py) ÷ w`, met with z = 0; `None` unless the ray heads
/// toward the plane and the hit is finite.
pub(crate) fn unproject(
    camera: &Camera,
    focal: f64,
    size: (f64, f64),
    pixel: (f64, f64),
) -> Option<[f64; 3]> {
    let (w, h) = size;
    let fx = pixel.0 / w - 0.5;
    let fy = (h / 2.0 - pixel.1) / w;
    let ray: [f64; 3] = std::array::from_fn(|k| {
        focal * camera.forward[k] + fx * camera.right[k] + fy * camera.up[k]
    });
    if ray[2].is_nan() || ray[2] >= 0.0 {
        return None;
    }
    let along = -camera.eye[2] / ray[2];
    let hit = [
        camera.eye[0] + along * ray[0],
        camera.eye[1] + along * ray[1],
        0.0,
    ];
    (hit[0].is_finite() && hit[1].is_finite()).then_some(hit)
}

/// The card point (mm, z = 0) a flat container pixel lies on: the card
/// fills the container, `[(px ÷ w − 0.5) × card_w, (0.5 − py ÷ h) × card_h,
/// 0]`.
pub(crate) fn card_point(size: (f64, f64), pixel: (f64, f64)) -> [f64; 3] {
    let (w, h) = size;
    let (card_w, card_h) = card_mm(size);
    [
        (pixel.0 / w - 0.5) * card_w,
        (0.5 - pixel.1 / h) * card_h,
        0.0,
    ]
}

/// The view depth of `point` through `camera`: `(point − eye) · forward`.
pub(crate) fn depth(camera: &Camera, point: [f64; 3]) -> f64 {
    let rel: [f64; 3] = std::array::from_fn(|k| point[k] - camera.eye[k]);
    dot(rel, camera.forward)
}

/// The card's four corners as `camera` films them — top-left, top-right,
/// bottom-right, bottom-left of the picture — in container pixels with a
/// top-left origin; `None` when any corner is not in front of the camera.
pub(crate) fn outline(camera: &Camera, focal: f64, size: (f64, f64)) -> Option<[(f64, f64); 4]> {
    let (card_w, card_h) = card_mm(size);
    let (x, y) = (card_w / 2.0, card_h / 2.0);
    Some([
        project(camera, focal, size, [-x, y, 0.0])?,
        project(camera, focal, size, [x, y, 0.0])?,
        project(camera, focal, size, [x, -y, 0.0])?,
        project(camera, focal, size, [-x, -y, 0.0])?,
    ])
}
