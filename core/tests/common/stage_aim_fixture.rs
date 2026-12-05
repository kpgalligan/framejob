use serde_json::{json, Value};

use crate::common::Handle;

pub const SEC: i64 = 600_000;
pub const EPS: f64 = 1e-9;

pub type V3 = [f64; 3];

pub fn dot(a: V3, b: V3) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

/// A stage's camera keys as the oracle reads them.
#[derive(Clone, Copy)]
pub struct Shot {
    pub x: f64,
    pub y: f64,
    pub framing: f64,
    pub tilt: f64,
    pub turn: f64,
    pub roll: f64,
    pub lens: f64,
}

pub const FLAT: Shot = Shot {
    x: 0.0,
    y: 0.0,
    framing: 1.0,
    tilt: 0.0,
    turn: 0.0,
    roll: 0.0,
    lens: 50.0,
};

/// The oracle's camera over a container of `size`.
pub struct Cam {
    pub eye: V3,
    pub right: V3,
    pub up: V3,
    pub forward: V3,
    pub focal: f64,
    pub size: (f64, f64),
}

pub fn mat(m: [[f64; 3]; 3], v: V3) -> V3 {
    [dot(m[0], v), dot(m[1], v), dot(m[2], v)]
}

pub fn oracle(shot: Shot, size: (f64, f64)) -> Cam {
    let card = (320.0, 320.0 * size.1 / size.0);
    let (sx, cx) = (-shot.tilt).to_radians().sin_cos();
    let (sy, cy) = shot.turn.to_radians().sin_cos();
    let about_x = [[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]];
    let about_y = [[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]];
    let turned = |v: V3| mat(about_y, mat(about_x, v));
    let back = turned([0.0, 0.0, 1.0]);
    let (r0, u0) = (turned([1.0, 0.0, 0.0]), turned([0.0, 1.0, 0.0]));
    let (sr, cr) = shot.roll.to_radians().sin_cos();
    let distance = shot.framing * card.0 * shot.lens / 36.0;
    let target = [shot.x * card.0, -shot.y * card.1, 0.0];
    Cam {
        eye: std::array::from_fn(|k| target[k] + distance * back[k]),
        right: std::array::from_fn(|k| cr * r0[k] + sr * u0[k]),
        up: std::array::from_fn(|k| cr * u0[k] - sr * r0[k]),
        forward: back.map(|v| -v),
        focal: shot.lens / 36.0,
        size,
    }
}

impl Cam {
    /// The pixel's ray from the eye.
    pub fn ray(&self, (px, py): (f64, f64)) -> V3 {
        let (w, h) = self.size;
        let fx = px / w - 0.5;
        let fy = (h / 2.0 - py) / w;
        std::array::from_fn(|k| self.focal * self.forward[k] + fx * self.right[k] + fy * self.up[k])
    }

    /// The card plane's point under a pixel, by `eye + s·ray` with z = 0.
    pub fn hit(&self, pixel: (f64, f64)) -> Option<V3> {
        let ray = self.ray(pixel);
        if ray[2] >= 0.0 {
            return None;
        }
        let s = -self.eye[2] / ray[2];
        Some([self.eye[0] + s * ray[0], self.eye[1] + s * ray[1], 0.0])
    }

    pub fn film(&self, p: V3) -> (f64, f64) {
        let rel: V3 = std::array::from_fn(|k| p[k] - self.eye[k]);
        let depth = dot(rel, self.forward);
        let (w, h) = self.size;
        let fx = self.focal * dot(rel, self.right) / depth;
        let fy = self.focal * dot(rel, self.up) / depth;
        (w * (0.5 + fx), h / 2.0 - w * fy)
    }
}

pub fn media() -> Value {
    json!([{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
             "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
             "has_video": true, "has_audio": true }])
}

/// Media clip 11 on the timeline over 0–4 s with `video` and `actions`.
pub fn timeline(video: Value, actions: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": media(),
        "tracks": [{ "id": 2, "name": "Track 1" }],
        "clips": [{ "id": 11, "track": 2, "start": 0, "duration": 4 * SEC,
                    "source": { "kind": "media", "media": 5, "in": 0 },
                    "video": video, "actions": actions }],
        "next_id": 100
    }))
}

pub fn filmed(stage: Value) -> Handle {
    timeline(json!({ "stage": stage }), json!([]))
}

pub fn aim(args: Value) -> Value {
    let mut op = json!({ "op": "add_camera_action", "clip": 11, "at": 2 * SEC });
    if let (Some(op), Some(args)) = (op.as_object_mut(), args.as_object()) {
        op.extend(args.clone());
    }
    op
}

/// The last action of the first clip of `clips`.
pub fn last_action(clips: &Value) -> Value {
    clips[0]["actions"]
        .as_array()
        .and_then(|actions| actions.last())
        .cloned()
        .unwrap_or_else(|| panic!("no action: {clips}"))
}

pub fn added(handle: &Handle) -> Value {
    last_action(&handle.value()["clips"])
}

pub fn close(got: f64, expected: f64, what: &str) {
    assert!(
        (got - expected).abs() < EPS,
        "{what}: {got} against {expected}"
    );
}

pub fn end_stage(action: &Value) -> Value {
    action["end"]["video"]["stage"].clone()
}
