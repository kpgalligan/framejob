//! Depth of field in the model, the evaluator and the recipe (format 46,
//! spec §11 ST-5, ST-6, ST-7 as amended at ST4), through the FFI.
//!
//! Pinned against values worked here: each level's camera `focus` (the focus
//! point's view depth, ST-2's distance with no point, floored at 1 mm) and
//! `aperture` (the radius, `lens ÷ (2 × f_number)`) against an oracle that
//! builds the camera by rotation matrices, not by `stage_camera.rs`'s
//! formulas; `aperture` exactly 0 head-on at any roll, focus and f-number; a
//! rack focus from `null` to a point moving linearly from the start's target
//! and holding the point after, and the reverse from a hand-written `null`
//! end; a one-coordinate point completed with 0 against a `null` and against
//! a two-coordinate point, with no jump at an action's end; a smooth chain's
//! tangents through a `null` neighbour; `dof` in an end refused, and a
//! hand-written one restored to the base's; the new ranges and the clamp.

mod common;

use serde_json::{json, Value};

use common::{array, num, Handle};

const SEC: i64 = 600_000;
const FRAME: i64 = 20_000;
const EPS: f64 = 1e-9;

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

/// The oracle's eye and forward axis on a 1920 × 1080 container: the head-on
/// back axis turned about X by −tilt, then about Y by turn (roll does not
/// move either), the eye the target pushed back by `framing × 320 × lens ÷
/// 36` mm.
fn oracle_eye(stage: &Value) -> (V3, V3, f64) {
    let get = |key: &str, default: f64| stage.get(key).and_then(Value::as_f64).unwrap_or(default);
    let card = (320.0, 180.0);
    let back = apply(
        about_y(get("turn", 0.0)),
        apply(about_x(-get("tilt", 0.0)), [0.0, 0.0, 1.0]),
    );
    let distance = get("framing", 1.0) * card.0 * get("lens", 50.0) / 36.0;
    let tx = stage["target"]["x"].as_f64().unwrap_or(0.0);
    let ty = stage["target"]["y"].as_f64().unwrap_or(0.0);
    let target = [tx * card.0, -ty * card.1, 0.0];
    (
        add(target, scale(back, distance)),
        scale(back, -1.0),
        distance,
    )
}

/// The oracle's focus distance: the focus point's depth along forward,
/// floored at 1 mm; the target's distance with no point.
fn oracle_focus(stage: &Value) -> f64 {
    let (eye, forward, distance) = oracle_eye(stage);
    match stage.get("focus") {
        Some(Value::Object(point)) => {
            let x = point.get("x").and_then(Value::as_f64).unwrap_or(0.0);
            let y = point.get("y").and_then(Value::as_f64).unwrap_or(0.0);
            dot(sub([x * 320.0, -y * 180.0, 0.0], eye), forward).max(1.0)
        }
        _ => distance,
    }
}

fn media() -> Value {
    json!([{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
             "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
             "has_video": true, "has_audio": true }])
}

/// Clip 11 (0–4 s) on track 2, its base video `video` and its `actions`.
fn project(video: Value, actions: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": media(),
        "tracks": [{ "id": 2, "name": "Track 1" }],
        "clips": [{ "id": 11, "track": 2, "start": 0, "duration": 4 * SEC,
                    "source": { "kind": "media", "media": 5, "in": 0 },
                    "video": video, "audio": {}, "actions": actions }],
        "next_id": 100
    }))
}

fn act(id: u32, start: i64, duration: i64, curve: &str, end: Value) -> Value {
    json!({ "id": id, "start": start, "duration": duration, "curve": curve, "end": end })
}

/// The level's first `stages` entry at 1 s for clip 11 filmed by `stage`.
fn level(stage: &Value) -> Value {
    let recipe = project(json!({ "stage": stage }), json!([])).recipe(SEC);
    array(&recipe, "/stages")[0].clone()
}

/// The evaluated focus at `t`, as (x, y), or `None` when it follows the target.
fn focus(handle: &Handle, t: i64) -> Option<(f64, f64)> {
    let state = handle.clip_state(11, t).expect("state");
    let focus = &state["video"]["stage"]["focus"];
    if focus.is_null() {
        return None;
    }
    Some((num(focus, "/x"), num(focus, "/y")))
}

fn shots() -> Vec<Value> {
    vec![
        json!({ "tilt": 30, "framing": 1.5, "focus": { "x": 0.2, "y": -0.3 } }),
        json!({ "turn": -40, "framing": 0.8, "lens": 85, "focus": { "x": -0.4, "y": 0.1 } }),
        json!({ "tilt": -25, "turn": 15, "roll": 30, "lens": 24, "framing": 2.0,
                "target": { "x": 0.1, "y": 0.2 }, "focus": { "x": 0.45, "y": 0.45 } }),
        json!({ "tilt": 10, "turn": 60, "lens": 135, "framing": 1.2,
                "target": { "x": -0.2, "y": 0.0 }, "focus": { "x": 0.3 } }),
        json!({ "tilt": 20, "turn": 5, "framing": 0.6 }),
    ]
}

#[test]
fn the_focus_distance_is_the_focus_point_s_depth() {
    for stage in shots() {
        let level = level(&stage);
        let got = num(&level, "/cameras/0/focus");
        let want = oracle_focus(&stage);
        assert!((got - want).abs() < 1e-6, "{stage}: {got} against {want}");
    }
    // No focus point: ST-2's distance itself, bit for bit with `null`.
    let stage = json!({ "tilt": 20, "framing": 0.6, "lens": 70 });
    let without = num(&level(&stage), "/cameras/0/focus");
    let mut nulled = stage.clone();
    nulled["focus"] = Value::Null;
    assert_eq!(without, num(&level(&nulled), "/cameras/0/focus"));
    assert!(
        (without - 0.6 * 320.0 * 70.0 / 36.0).abs() < 1e-9,
        "{without}"
    );
}

#[test]
fn the_focus_distance_is_floored_at_one_millimetre() {
    // Steep and close: the eye 5.3 mm from the target, the point 90 mm down
    // the card, behind the eye's plane.
    let stage = json!({ "tilt": 85, "framing": 0.05, "lens": 12,
                        "focus": { "x": 0.0, "y": -0.5 } });
    let (eye, forward, _) = oracle_eye(&stage);
    assert!(dot(sub([0.0, 90.0, 0.0], eye), forward) < 0.0);
    assert_eq!(num(&level(&stage), "/cameras/0/focus"), 1.0);
}

#[test]
fn the_aperture_is_the_opening_s_radius() {
    for (stage, f_number) in [
        (json!({ "tilt": 30, "framing": 1.5, "f_number": 1.4 }), 1.4),
        (json!({ "turn": 12, "lens": 135, "f_number": 8 }), 8.0),
        (json!({ "tilt": -5, "turn": 3, "lens": 24 }), 2.8),
        (json!({ "tilt": 0.5, "lens": 200, "f_number": 22 }), 22.0),
    ] {
        let lens = stage.get("lens").and_then(Value::as_f64).unwrap_or(50.0);
        let level = level(&stage);
        let want = lens / f_number / 2.0;
        assert!(
            (num(&level, "/aperture") - want).abs() < 1e-12,
            "{stage}: {level}"
        );
        assert_eq!(level["dof"], json!("accumulated"));
    }
    let gathered = level(&json!({ "tilt": 30, "dof": "gathered" }));
    assert_eq!(gathered["dof"], json!("gathered"));
}

#[test]
fn head_on_the_aperture_is_zero_at_any_roll_focus_and_f_number() {
    for stage in [
        json!({ "target": { "x": 0.2, "y": -0.1 }, "roll": 20, "f_number": 1.0,
                "focus": { "x": -0.4, "y": 0.3 } }),
        json!({ "framing": 0.6, "roll": -170, "lens": 200, "f_number": 1.4 }),
        json!({ "framing": 2.5, "f_number": 22, "focus": { "x": 0.5, "y": 0.5 } }),
    ] {
        let level = level(&stage);
        assert_eq!(num(&level, "/aperture"), 0.0, "{stage}: {level}");
    }
}

/// Frame times inside [from, to), each with its progress.
fn inside(from: i64, to: i64) -> Vec<(i64, f64)> {
    (from..to)
        .step_by(FRAME as usize)
        .map(|t| (t, (t - from) as f64 / (to - from) as f64))
        .collect()
}

#[test]
fn a_rack_focus_from_the_target_moves_linearly_and_holds_the_point() {
    let base = json!({ "stage": { "tilt": 30, "target": { "x": 0.1, "y": -0.1 } } });
    let end = json!({ "video": { "stage": { "focus": { "x": 0.3, "y": 0.2 } } } });
    let handle = project(base, json!([act(21, SEC, 2 * SEC, "linear", end)]));
    assert_eq!(focus(&handle, SEC / 2), None);
    for (t, u) in inside(SEC, 3 * SEC) {
        let (x, y) = focus(&handle, t).expect("a point inside the action");
        assert!((x - (0.1 + u * 0.2)).abs() < EPS, "{t}: x {x}");
        assert!((y - (-0.1 + u * 0.3)).abs() < EPS, "{t}: y {y}");
    }
    for t in [3 * SEC, 3 * SEC + FRAME, 4 * SEC - FRAME] {
        assert_eq!(focus(&handle, t), Some((0.3, 0.2)), "{t}");
    }
}

#[test]
fn a_rack_back_to_a_hand_written_null_end_moves_to_the_target() {
    let base = json!({ "stage": { "tilt": 30, "target": { "x": 0.1, "y": -0.1 },
                                  "focus": { "x": 0.3, "y": 0.2 } } });
    let end = json!({ "video": { "stage": { "focus": null } } });
    let handle = project(base, json!([act(21, SEC, 2 * SEC, "linear", end)]));
    for (t, u) in inside(SEC, 3 * SEC) {
        let (x, y) = focus(&handle, t).expect("a point inside the action");
        assert!((x - (0.3 - u * 0.2)).abs() < EPS, "{t}: x {x}");
        assert!((y - (0.2 - u * 0.3)).abs() < EPS, "{t}: y {y}");
    }
    assert_eq!(focus(&handle, 3 * SEC), None);
}

/// Each step of `values` (the last the one held after) within `step` plus
/// one frame's linear step of the action's own motion.
fn no_jump(values: &[(f64, f64)], step: (f64, f64)) {
    for pair in values.windows(2) {
        let (a, b) = (pair[0], pair[1]);
        assert!(
            (b.0 - a.0).abs() <= step.0.abs() + EPS && (b.1 - a.1).abs() <= step.1.abs() + EPS,
            "{a:?} → {b:?} against a step of {step:?}"
        );
    }
}

#[test]
fn a_one_coordinate_point_takes_the_other_as_zero_with_no_jump() {
    let base = json!({ "stage": { "tilt": 30, "target": { "x": 0.2, "y": 0.3 } } });
    let end = json!({ "video": { "stage": { "focus": { "x": 0.4 } } } });
    let handle = project(base, json!([act(21, SEC, 2 * SEC, "linear", end)]));
    let mut seen = Vec::new();
    for (t, u) in inside(SEC, 3 * SEC) {
        let (x, y) = focus(&handle, t).expect("a point inside the action");
        assert!((x - (0.2 + u * 0.2)).abs() < EPS, "{t}: x {x}");
        assert!((y - (0.3 - u * 0.3)).abs() < EPS, "{t}: y {y}");
        seen.push((x, y));
    }
    let after = focus(&handle, 3 * SEC).expect("the point after");
    assert_eq!(after, (0.4, 0.0));
    seen.push(after);
    let frames = (2 * SEC / FRAME) as f64;
    no_jump(&seen, (0.2 / frames, 0.3 / frames));
}

#[test]
fn a_one_coordinate_point_meets_a_two_coordinate_one_with_no_jump() {
    let base = json!({ "stage": { "tilt": 30, "target": { "x": 0.2, "y": 0.3 } } });
    let first = json!({ "video": { "stage": { "focus": { "x": 0.4 } } } });
    let second = json!({ "video": { "stage": { "focus": { "x": -0.2, "y": 0.25 } } } });
    let handle = project(
        base,
        json!([
            act(21, SEC / 2, SEC, "linear", first),
            act(22, 2 * SEC, SEC, "linear", second)
        ]),
    );
    let before = focus(&handle, 2 * SEC - FRAME).expect("the point at rest");
    assert_eq!(before, (0.4, 0.0));
    let mut seen = vec![before];
    for (t, u) in inside(2 * SEC, 3 * SEC) {
        let (x, y) = focus(&handle, t).expect("a point inside the action");
        assert!((x - (0.4 - u * 0.6)).abs() < EPS, "{t}: x {x}");
        assert!((y - u * 0.25).abs() < EPS, "{t}: y {y}");
        seen.push((x, y));
    }
    let after = focus(&handle, 3 * SEC).expect("the point after");
    assert_eq!(after, (-0.2, 0.25));
    seen.push(after);
    let frames = (SEC / FRAME) as f64;
    no_jump(&seen, (0.6 / frames, 0.25 / frames));
}

fn hermite(a: f64, b: f64, m1: f64, m2: f64, h: f64, u: f64) -> f64 {
    let (u2, u3) = (u * u, u * u * u);
    (2.0 * u3 - 3.0 * u2 + 1.0) * a
        + (u3 - 2.0 * u2 + u) * h * m1
        + (-2.0 * u3 + 3.0 * u2) * b
        + (u3 - u2) * h * m2
}

/// The PCHIP (Fritsch–Butland) tangent between two segments.
fn pchip(dl: f64, dr: f64, hl: f64, hr: f64) -> f64 {
    if dl * dr <= 0.0 {
        return 0.0;
    }
    let (w1, w2) = (2.0 * hr + hl, hr + 2.0 * hl);
    (w1 + w2) / (w1 / dl + w2 / dr)
}

/// The three-key chain through `keys` at `t`: PCHIP at the middle key, 0 at
/// the two ends.
fn chain(keys: [(i64, f64); 3], t: i64) -> f64 {
    let slope = |k: usize| (keys[k + 1].1 - keys[k].1) / (keys[k + 1].0 - keys[k].0) as f64;
    let length = |k: usize| (keys[k + 1].0 - keys[k].0) as f64;
    let middle = pchip(slope(0), slope(1), length(0), length(1));
    let (k, m1, m2) = if t < keys[1].0 {
        (0, 0.0, middle)
    } else {
        (1, middle, 0.0)
    };
    let h = length(k);
    let u = (t - keys[k].0) as f64 / h;
    hermite(keys[k].1, keys[k + 1].1, m1, m2, h, u)
}

#[test]
fn a_smooth_chain_reads_a_null_neighbour_as_its_target() {
    // From the base's `null` (its target (0.1, −0.1)) to a point, then by a
    // hand-written `null` end to that end's own target (0.45, 0.4): no key a
    // peak, so each middle tangent is the neighbours' PCHIP and not 0.
    let base = json!({ "stage": { "tilt": 30, "target": { "x": 0.1, "y": -0.1 } } });
    let a = json!({ "video": { "stage": { "focus": { "x": 0.3, "y": 0.2 } } } });
    let b = json!({ "video": { "stage": { "focus": null, "target": { "x": 0.45, "y": 0.4 } } } });
    let handle = project(
        base,
        json!([
            act(21, SEC, SEC, "smooth", a),
            act(22, 2 * SEC, SEC, "smooth", b)
        ]),
    );
    let xs = [(SEC, 0.1), (2 * SEC, 0.3), (3 * SEC, 0.45)];
    let ys = [(SEC, -0.1), (2 * SEC, 0.2), (3 * SEC, 0.4)];
    for (t, _) in inside(SEC, 3 * SEC) {
        let (x, y) = focus(&handle, t).expect("a point inside the chain");
        assert!(
            (x - chain(xs, t)).abs() < EPS,
            "{t}: x {x} against {}",
            chain(xs, t)
        );
        assert!(
            (y - chain(ys, t)).abs() < EPS,
            "{t}: y {y} against {}",
            chain(ys, t)
        );
    }
}

#[test]
fn dof_in_an_end_is_refused_and_a_hand_written_one_is_the_base_s() {
    let handle = project(
        json!({ "stage": { "tilt": 20 } }),
        json!([act(21, SEC, 2 * SEC, "linear", json!({}))]),
    );
    for dof in [json!("gathered"), Value::Null] {
        let op = json!({ "op": "set_action_end", "clip": 11, "action": 21,
                         "patch": { "video": { "stage": { "dof": dof } } } });
        assert_eq!(
            handle.errors(&op),
            "video.stage.dof is not an animation target"
        );
    }
    let end = json!({ "video": { "stage": { "dof": "gathered", "tilt": 40 } } });
    let written = project(
        json!({ "stage": { "tilt": 20 } }),
        json!([act(21, SEC, 2 * SEC, "linear", end)]),
    );
    for t in [2 * SEC, 3 * SEC] {
        let state = written.clip_state(11, t).expect("state");
        assert_eq!(state["video"]["stage"]["dof"], json!("accumulated"), "{t}");
    }
    let state = written.clip_state(11, 3 * SEC).expect("state");
    assert!((num(&state, "/video/stage/tilt") - 40.0).abs() < EPS);
    let recipe = written.recipe(3 * SEC);
    assert_eq!(array(&recipe, "/stages")[0]["dof"], json!("accumulated"));
}

fn set(patch: Value) -> Value {
    json!({ "op": "set_video", "clips": [11], "patch": { "stage": patch } })
}

#[test]
fn the_lens_ranges_are_refused_and_an_end_is_clamped() {
    let handle = project(json!({}), json!([]));
    for (patch, sentence) in [
        (
            json!({ "focus": { "x": 0.6 } }),
            "video.stage.focus.x must be between -0.5 and 0.5, not 0.6",
        ),
        (
            json!({ "focus": { "y": -0.75 } }),
            "video.stage.focus.y must be between -0.5 and 0.5, not -0.75",
        ),
        (
            json!({ "f_number": 0.5 }),
            "video.stage.f_number must be between 1 and 22, not 0.5",
        ),
        (
            json!({ "f_number": 23 }),
            "video.stage.f_number must be between 1 and 22, not 23",
        ),
    ] {
        assert_eq!(handle.errors(&set(patch.clone())), sentence, "{patch}");
    }
    // The ends of the ranges are taken; `null` takes the point away.
    let pointed = handle.apply(&set(
        json!({ "focus": { "x": -0.5, "y": 0.5 }, "f_number": 22,
                                            "dof": "gathered" }),
    ));
    let stage = &pointed.value()["clips"][0]["video"]["stage"];
    assert_eq!(stage["focus"], json!({ "x": -0.5, "y": 0.5 }));
    assert_eq!(stage["f_number"], json!(22.0));
    assert_eq!(stage["dof"], json!("gathered"));
    let unpointed = pointed.apply(&set(json!({ "focus": null, "f_number": 1 })));
    // A point merged into a stage whose focus follows the target.
    let repointed = unpointed.apply(&set(json!({ "focus": { "x": 0.3, "y": 0.2 } })));
    assert_eq!(
        repointed.value()["clips"][0]["video"]["stage"]["focus"],
        json!({ "x": 0.3, "y": 0.2 })
    );
    let stage = &unpointed.value()["clips"][0]["video"]["stage"];
    assert_eq!(stage["focus"], Value::Null);
    assert_eq!(stage["f_number"], json!(1.0));

    let end = json!({ "video": { "stage": { "f_number": 40, "focus": { "x": 3, "y": -3 } } } });
    let clamped = project(
        json!({ "stage": {} }),
        json!([act(21, SEC, 2 * SEC, "linear", end)]),
    );
    let state = clamped.clip_state(11, 3 * SEC).expect("state");
    assert!((num(&state, "/video/stage/f_number") - 22.0).abs() < EPS);
    assert!((num(&state, "/video/stage/focus/x") - 0.5).abs() < EPS);
    assert!((num(&state, "/video/stage/focus/y") + 0.5).abs() < EPS);
    let low = json!({ "video": { "stage": { "f_number": 0.1 } } });
    let clamped = project(
        json!({ "stage": {} }),
        json!([act(21, SEC, 2 * SEC, "linear", low)]),
    );
    let state = clamped.clip_state(11, 3 * SEC).expect("state");
    assert!((num(&state, "/video/stage/f_number") - 1.0).abs() < EPS);
}
