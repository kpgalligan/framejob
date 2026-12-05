use serde_json::{json, Value};

use crate::common::{array, num, Handle};

pub const SEC: i64 = 600_000;
pub const EPS: f64 = 1e-9;

pub fn track(id: u32) -> Value {
    json!({ "id": id, "name": format!("Track {id}") })
}

pub fn matte_track(id: u32) -> Value {
    json!({ "id": id, "name": format!("Track {id}"), "matte": "alpha" })
}

/// Text clip `id` on `on` over `[start, start + duration)` with `video`.
pub fn text(id: u32, on: u32, start: i64, duration: i64, video: Value) -> Value {
    json!({ "id": id, "track": on, "start": start, "duration": duration,
            "source": { "kind": "text" }, "video": video, "text": { "content": "A" } })
}

/// Nest clip `id` on `on` over 0–4 s showing nest `shows`, with `video`.
/// Ids share one space (media 5, tracks 2, 3 and 50…, nests 40 and 90).
pub fn nest_clip(id: u32, on: u32, shows: u32, video: Value) -> Value {
    json!({ "id": id, "track": on, "start": 0, "duration": 4 * SEC,
            "source": { "kind": "nest", "project": shows }, "video": video })
}

pub fn nest(id: u32, size: (u32, u32), tracks: Value, clips: Value) -> Value {
    json!({ "id": id, "name": format!("Nest {id}"), "width": size.0, "height": size.1,
            "tracks": tracks, "clips": clips })
}

pub fn project(tracks: Value, clips: Value, nests: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": [{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
                    "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
                    "has_video": true, "has_audio": true }],
        "tracks": tracks, "clips": clips, "nests": nests, "next_id": 200
    }))
}

/// Nest 40, 1280 × 720: text 61 (x 100, y 50, opacity 0.8) on track 50
/// under text 71 (x −200, opacity 0.6) on track 60.
pub fn two_texts() -> Value {
    nest(
        40,
        (1280, 720),
        json!([track(50), track(60)]),
        json!([
            text(
                61,
                50,
                0,
                4 * SEC,
                json!({ "x": 100, "y": 50, "opacity": 0.8 })
            ),
            text(71, 60, 0, 4 * SEC, json!({ "x": -200, "opacity": 0.6 }))
        ]),
    )
}

/// The nest clip's transform: x 300, y −100, scale 0.5, rotation 10,
/// opacity 0.5, and `stage` when given.
pub fn placed(stage: Option<Value>) -> Value {
    let mut video = json!({ "x": 300, "y": -100, "scale": 0.5, "rotation": 10,
                            "opacity": 0.5 });
    if let Some(stage) = stage {
        video["stage"] = stage;
    }
    video
}

/// `(x, y)` turned `degrees` clockwise on a y-down canvas.
pub fn turned(x: f64, y: f64, degrees: f64) -> (f64, f64) {
    let (sin, cos) = degrees.to_radians().sin_cos();
    (cos * x - sin * y, sin * x + cos * y)
}

/// The layers of `clip`, in order (a nest's clip can show twice).
pub fn layers_of(recipe: &Value, clip: u64) -> Vec<Value> {
    array(recipe, "/layers")
        .iter()
        .filter(|layer| layer["clip"] == json!(clip))
        .cloned()
        .collect()
}

pub fn layer(recipe: &Value, clip: u64) -> Value {
    layers_of(recipe, clip)
        .into_iter()
        .next()
        .unwrap_or_else(|| panic!("no layer of clip {clip}: {recipe}"))
}

pub fn close(value: &Value, pointer: &str, expected: f64) {
    let got = num(value, pointer);
    assert!(
        (got - expected).abs() < 1e-6,
        "{pointer}: {got} against {expected} in {value}"
    );
}

/// Nest 40 with text 61 on track 50 cut by text 71 on matte track 60.
pub fn matted_inside() -> Value {
    nest(
        40,
        (1280, 720),
        json!([track(50), matte_track(60)]),
        json!([
            text(61, 50, 0, 4 * SEC, json!({ "x": 100, "opacity": 0.8 })),
            text(71, 60, 0, 4 * SEC, json!({ "x": -40, "opacity": 0.6 }))
        ]),
    )
}

/// The oracle's camera for a stage of `tilt`, `turn` and `roll` (target 0,
/// framing 1, lens 50) over a container of `size`: the head-on basis turned
/// by rotation matrices, about X by −tilt then about Y by turn, and rolled
/// about the back axis; and where it films a card point, in container
/// pixels, or `None` behind it.
pub struct Oracle {
    pub eye: [f64; 3],
    pub right: [f64; 3],
    pub up: [f64; 3],
    pub forward: [f64; 3],
    pub size: (f64, f64),
}

pub fn dot3(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

impl Oracle {
    pub fn new(tilt: f64, turn: f64, roll: f64, size: (f64, f64)) -> Oracle {
        let (st, ct) = (-tilt).to_radians().sin_cos();
        let (sy, cy) = turn.to_radians().sin_cos();
        let turned = |v: [f64; 3]| {
            let x = [v[0], ct * v[1] - st * v[2], st * v[1] + ct * v[2]];
            [cy * x[0] + sy * x[2], x[1], -sy * x[0] + cy * x[2]]
        };
        let back = turned([0.0, 0.0, 1.0]);
        let (r0, u0) = (turned([1.0, 0.0, 0.0]), turned([0.0, 1.0, 0.0]));
        // Rolled about `back`: right and up stay in their plane.
        let (sr, cr) = roll.to_radians().sin_cos();
        let right = std::array::from_fn(|k| cr * r0[k] + sr * u0[k]);
        let up = std::array::from_fn(|k| cr * u0[k] - sr * r0[k]);
        let distance = 320.0 * 50.0 / 36.0;
        Oracle {
            eye: back.map(|v| v * distance),
            right,
            up,
            forward: back.map(|v| -v),
            size,
        }
    }

    pub fn film(&self, p: [f64; 3]) -> Option<(f64, f64)> {
        let rel = std::array::from_fn(|k| p[k] - self.eye[k]);
        let depth = dot3(rel, self.forward);
        if depth <= 0.0 {
            return None;
        }
        let f = 50.0 / 36.0;
        let (w, h) = self.size;
        let fx = f * dot3(rel, self.right) / depth;
        let fy = f * dot3(rel, self.up) / depth;
        Some((w * (0.5 + fx), h / 2.0 - w * fy))
    }

    /// The card point under a flat container pixel.
    pub fn card(&self, (px, py): (f64, f64)) -> [f64; 3] {
        let (w, h) = self.size;
        [(px / w - 0.5) * 320.0, (0.5 - py / h) * 320.0 * h / w, 0.0]
    }

    /// The card's four corners filmed, TL TR BR BL.
    pub fn corners(&self) -> Vec<Option<(f64, f64)>> {
        let (w, h) = self.size;
        [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
            .into_iter()
            .map(|pixel| self.film(self.card(pixel)))
            .collect()
    }
}

/// Nest 90 (1600 × 900) holding nest clip 100 (roll 15, x 50, y 20, scale
/// 0.8, rotation 15) showing nest 40, shown on the timeline by nest clip 30
/// with `video`.
pub fn two_levels(video: Value) -> Handle {
    let outer = nest(
        90,
        (1600, 900),
        json!([track(110)]),
        json!([nest_clip(
            100,
            110,
            40,
            json!({ "x": 50, "y": 20, "scale": 0.8, "rotation": 15,
                    "stage": { "roll": 15 } })
        )]),
    );
    project(
        json!([track(2)]),
        json!([nest_clip(30, 2, 90, video)]),
        json!([two_texts(), outer]),
    )
}
