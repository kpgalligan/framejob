//! The 3D camera (spec §11 ST-2, ST-6, ST-7), read off the recipe's `stages`
//! through the FFI and held to an oracle written here.
//!
//! The oracle builds the camera differently from `stage_camera.rs`: the
//! head-on basis (right +X, up +Y, back +Z) is turned by rotation matrices —
//! about X by −tilt, then about Y by turn — and rolled about the back axis
//! by Rodrigues' formula; the eye is the target pushed back along that axis
//! by `framing × 320 × lens ÷ 36`. Each card corner is projected through a
//! pinhole whose focal length is `lens ÷ 36` frame widths. Pinned: the
//! level's `card`, `focal` and one camera (eye, right, up, forward, focus)
//! and its `outline` for tilt, turn, roll, framing below and above 1, an
//! off-centre target, two lenses, and a clip inside a nest whose outline is
//! carried through the nest's placement into canvas pixels; plus a few
//! corners worked by hand.

mod common;

use serde_json::{json, Value};

use common::{array, num, Handle};

const SEC: i64 = 600_000;
const EPS: f64 = 1e-6;

type V3 = [f64; 3];

fn add(a: V3, b: V3) -> V3 {
    [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
}
fn sub(a: V3, b: V3) -> V3 {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}
fn scale(a: V3, s: f64) -> V3 {
    [a[0] * s, a[1] * s, a[2] * s]
}
fn dot(a: V3, b: V3) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}
fn cross(a: V3, b: V3) -> V3 {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}
/// A 3 × 3 matrix applied to a vector, rows first.
fn apply(m: [[f64; 3]; 3], v: V3) -> V3 {
    [dot(m[0], v), dot(m[1], v), dot(m[2], v)]
}
fn about_x(degrees: f64) -> [[f64; 3]; 3] {
    let (s, c) = degrees.to_radians().sin_cos();
    [[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]
}
fn about_y(degrees: f64) -> [[f64; 3]; 3] {
    let (s, c) = degrees.to_radians().sin_cos();
    [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]
}
/// `v` turned about the unit `axis` by `degrees` (Rodrigues).
fn rodrigues(v: V3, axis: V3, degrees: f64) -> V3 {
    let (s, c) = degrees.to_radians().sin_cos();
    add(
        add(scale(v, c), scale(cross(axis, v), s)),
        scale(axis, dot(axis, v) * (1.0 - c)),
    )
}

/// A stage's keys as the oracle reads them.
#[derive(Clone, Copy)]
struct Shot {
    x: f64,
    y: f64,
    framing: f64,
    tilt: f64,
    turn: f64,
    roll: f64,
    lens: f64,
}

impl Shot {
    fn json(&self) -> Value {
        json!({ "target": { "x": self.x, "y": self.y }, "framing": self.framing,
                "tilt": self.tilt, "turn": self.turn, "roll": self.roll, "lens": self.lens })
    }
}

/// The oracle's camera: eye, right, up, forward and the focus distance.
struct Cam {
    eye: V3,
    right: V3,
    up: V3,
    forward: V3,
    focus: f64,
}

fn oracle(shot: Shot, size: (f64, f64)) -> Cam {
    let card = (320.0, 320.0 * size.1 / size.0);
    let turn = |v: V3| apply(about_y(shot.turn), apply(about_x(-shot.tilt), v));
    let back = turn([0.0, 0.0, 1.0]);
    let right = rodrigues(turn([1.0, 0.0, 0.0]), back, shot.roll);
    let up = rodrigues(turn([0.0, 1.0, 0.0]), back, shot.roll);
    let distance = shot.framing * card.0 * shot.lens / 36.0;
    let target = [shot.x * card.0, -shot.y * card.1, 0.0];
    Cam {
        eye: add(target, scale(back, distance)),
        right,
        up,
        forward: scale(back, -1.0),
        focus: distance,
    }
}

/// The card's corners (TL, TR, BR, BL) filmed by `cam`, in container pixels.
fn corners(cam: &Cam, lens: f64, size: (f64, f64)) -> Vec<(f64, f64)> {
    let (w, h) = size;
    let card = (320.0, 320.0 * h / w);
    let f = lens / 36.0;
    [(-1.0, 1.0), (1.0, 1.0), (1.0, -1.0), (-1.0, -1.0)]
        .iter()
        .map(|(sx, sy)| {
            let p = [sx * card.0 / 2.0, sy * card.1 / 2.0, 0.0];
            let rel = sub(p, cam.eye);
            let depth = dot(rel, cam.forward);
            let fx = f * dot(rel, cam.right) / depth;
            let fy = f * dot(rel, cam.up) / depth;
            (w * (0.5 + fx), h / 2.0 - w * fy)
        })
        .collect()
}

fn media() -> Value {
    json!([{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
             "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
             "has_video": true, "has_audio": true }])
}

/// One media clip 11 on the timeline, filmed by `stage`.
fn timeline(stage: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": media(),
        "tracks": [{ "id": 2, "name": "Track 1" }],
        "clips": [{ "id": 11, "track": 2, "start": 0, "duration": 4 * SEC,
                    "source": { "kind": "media", "media": 5, "in": 0 },
                    "video": { "stage": stage } }],
        "next_id": 100
    }))
}

/// Clip 33 filmed by `stage` inside nest 31 (1280 × 720), shown by nest clip
/// 30 at x 100, y 50, scale 0.5.
fn nested(stage: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": media(),
        "tracks": [{ "id": 2, "name": "Track 1" }],
        "clips": [{ "id": 30, "track": 2, "start": 0, "duration": 4 * SEC,
                    "source": { "kind": "nest", "project": 31 },
                    "video": { "x": 100, "y": 50, "scale": 0.5 } }],
        "nests": [{ "id": 31, "name": "Nest 1", "width": 1280, "height": 720,
                    "tracks": [{ "id": 32, "name": "Nested" }],
                    "clips": [{ "id": 33, "track": 32, "start": 0, "duration": 4 * SEC,
                                "source": { "kind": "media", "media": 5, "in": 0 },
                                "video": { "stage": stage } }] }],
        "next_id": 100
    }))
}

fn vector(value: &Value, pointer: &str) -> V3 {
    [0, 1, 2].map(|k| num(value, &format!("{pointer}/{k}")))
}

fn close(a: V3, b: V3, what: &str) {
    for k in 0..3 {
        assert!((a[k] - b[k]).abs() < EPS, "{what}: {a:?} against {b:?}");
    }
}

/// The level of the recipe at 1 s, its camera and outline held to the oracle;
/// `place` maps a container pixel into canvas pixels.
fn check(handle: &Handle, shot: Shot, size: (f64, f64), place: impl Fn((f64, f64)) -> (f64, f64)) {
    let recipe = handle.recipe(SEC);
    let stages = array(&recipe, "/stages");
    assert_eq!(stages.len(), 1, "{recipe}");
    let level = &stages[0];
    let cam = oracle(shot, size);
    assert!((num(level, "/card/0") - 320.0).abs() < EPS);
    assert!((num(level, "/card/1") - 320.0 * size.1 / size.0).abs() < EPS);
    assert!((num(level, "/focal") - shot.lens / 36.0).abs() < EPS);
    assert_eq!(array(level, "/cameras").len(), 1);
    close(vector(level, "/cameras/0/eye"), cam.eye, "eye");
    close(vector(level, "/cameras/0/right"), cam.right, "right");
    close(vector(level, "/cameras/0/up"), cam.up, "up");
    close(vector(level, "/cameras/0/forward"), cam.forward, "forward");
    assert!((num(level, "/cameras/0/focus") - cam.focus).abs() < EPS);
    for (k, corner) in corners(&cam, shot.lens, size).into_iter().enumerate() {
        let (x, y) = place(corner);
        let got = (
            num(level, &format!("/outline/{k}/0")),
            num(level, &format!("/outline/{k}/1")),
        );
        assert!(
            (got.0 - x).abs() < EPS && (got.1 - y).abs() < EPS,
            "corner {k}: {got:?} against {:?}",
            (x, y)
        );
    }
}

const BASE: Shot = Shot {
    x: 0.0,
    y: 0.0,
    framing: 1.0,
    tilt: 0.0,
    turn: 0.0,
    roll: 0.0,
    lens: 50.0,
};

fn shots() -> Vec<Shot> {
    vec![
        Shot { tilt: 30.0, ..BASE },
        Shot {
            turn: -40.0,
            ..BASE
        },
        Shot { roll: 25.0, ..BASE },
        Shot {
            framing: 0.4,
            ..BASE
        },
        Shot {
            framing: 2.5,
            tilt: 10.0,
            ..BASE
        },
        Shot {
            x: 0.3,
            y: -0.2,
            framing: 0.6,
            ..BASE
        },
        Shot {
            lens: 24.0,
            tilt: 35.0,
            turn: 20.0,
            ..BASE
        },
        Shot {
            lens: 135.0,
            tilt: 35.0,
            turn: 20.0,
            roll: -15.0,
            ..BASE
        },
    ]
}

#[test]
fn the_camera_and_outline_match_the_oracle_on_the_timeline() {
    for shot in shots() {
        check(&timeline(shot.json()), shot, (1920.0, 1080.0), |p| p);
    }
}

#[test]
fn a_nested_clip_s_outline_is_carried_through_the_nest_s_placement() {
    for shot in shots() {
        check(&nested(shot.json()), shot, (1280.0, 720.0), |(x, y)| {
            (
                960.0 + 100.0 + (x - 640.0) * 0.5,
                540.0 + 50.0 + (y - 360.0) * 0.5,
            )
        });
        let recipe = nested(shot.json()).recipe(SEC);
        let level = &array(&recipe, "/stages")[0];
        assert_eq!(level["level"], json!(1));
        assert_eq!(level["size"], json!([1280.0, 720.0]));
        assert_eq!(level["frame"]["scale"], json!(0.5));
    }
}

#[test]
fn a_few_corners_worked_by_hand() {
    // Framing 0.5 head-on: the card is twice the frame, centred.
    let recipe = timeline(json!({ "framing": 0.5 })).recipe(SEC);
    let outline = &array(&recipe, "/stages")[0]["outline"];
    let want = [
        [-960.0, -540.0],
        [2880.0, -540.0],
        [2880.0, 1620.0],
        [-960.0, 1620.0],
    ];
    for (k, [x, y]) in want.iter().enumerate() {
        assert!(
            (num(outline, &format!("/{k}/0")) - x).abs() < EPS,
            "{outline}"
        );
        assert!(
            (num(outline, &format!("/{k}/1")) - y).abs() < EPS,
            "{outline}"
        );
    }
    // Roll 90 at framing 1: the picture turned a quarter clockwise about
    // the frame's centre, so its top-left corner, (−960, −540) from the
    // centre, lands at (540, −960) from it.
    let recipe = timeline(json!({ "roll": 90 })).recipe(SEC);
    let outline = &array(&recipe, "/stages")[0]["outline"];
    assert!((num(outline, "/0/0") - 1500.0).abs() < EPS, "{outline}");
    assert!((num(outline, "/0/1") + 420.0).abs() < EPS, "{outline}");
    // A lens change at a fixed framing keeps the target's size: head-on with
    // a target off centre, the card's width on screen is the same.
    for lens in [24.0, 50.0, 200.0] {
        let recipe = timeline(json!({ "target": { "x": 0.25 }, "lens": lens })).recipe(SEC);
        let outline = &array(&recipe, "/stages")[0]["outline"];
        let width = num(outline, "/1/0") - num(outline, "/0/0");
        assert!((width - 1920.0).abs() < EPS, "{lens}: {outline}");
        assert!(
            (num(outline, "/0/0") + 480.0).abs() < EPS,
            "{lens}: {outline}"
        );
    }
}
