//! Camera motion blur on a 3D level (spec §7.3, §11 ST-4, ST-7 and ST-12 as
//! amended at ST5), through the FFI.
//!
//! Pinned, each against arithmetic written in this file from linear
//! actions: a still camera with blur lists one camera and the same `stages`
//! as blur off; a moving camera lists sixteen, entry k the camera at the
//! instant plus the centred offset k, k and 15 − k straddling the instant,
//! with no `frame` on the timeline; `gathered` lists one; a move starting
//! inside the shutter is filmed at a neutral instant (not with blur 0 or
//! `gathered`); the times clamp into the clip; a lens move samples the focal
//! and the eye; a tilt leaving 0 inside the shutter gives aperture 0 on the
//! head-on entries only; a filmed clip inside a moving flat nest lists
//! sixteen `frame`s; `surface` doubles from a sub-frame framing; a filmed
//! nest takes `motion_blur` and its level samples the nest clip's shutter,
//! a flat nest refuses it; removing a blurred nest's stage removes its blur,
//! naming the blur refuses, naming 0 applies, pasting refuses; and a nest
//! with no stage evaluates an action's blur to 0.

mod common;

use serde_json::{json, Value};

use common::{array, num, Handle};

const SEC: i64 = 600_000;
const FRAME: i64 = 20_000;
const EPS: f64 = 1e-9;

type V3 = [f64; 3];

/// The oracle's eye and forward on a 1920 × 1080 container for a stage at
/// the centre target: the back axis `(cos tilt sin turn, sin tilt, cos tilt
/// cos turn)`, the eye pushed back by `framing × 320 × lens ÷ 36` mm.
fn oracle_eye(tilt: f64, turn: f64, framing: f64, lens: f64) -> (V3, V3) {
    let (st, ct) = tilt.to_radians().sin_cos();
    let (su, cu) = turn.to_radians().sin_cos();
    let back = [ct * su, st, ct * cu];
    let distance = framing * 320.0 * lens / 36.0;
    (back.map(|v| v * distance), back.map(|v| -v))
}

/// The shutter's sixteen centred offsets for a fraction `s` of a 30 fps
/// frame (CU-114): round(((2k + 1 − 16) ÷ 32) × s × F), half away from 0.
fn offsets(s: f64) -> Vec<i64> {
    (0..16)
        .map(|k| ((2.0 * k as f64 - 15.0) / 32.0 * s * FRAME as f64).round() as i64)
        .collect()
}

/// A linear action's value at clip time `t`: `from` before `start`, `to`
/// after `start + duration`.
fn linear(from: f64, to: f64, start: i64, duration: i64, t: i64) -> f64 {
    let u = ((t - start) as f64 / duration as f64).clamp(0.0, 1.0);
    from + (to - from) * u
}

fn media() -> Value {
    json!([{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
             "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
             "has_video": true, "has_audio": true }])
}

fn act(id: u32, start: i64, duration: i64, end: Value) -> Value {
    json!({ "id": id, "start": start, "duration": duration, "curve": "linear", "end": end })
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

/// Nest clip 30 (0–4 s) on track 2 showing nest 40 (1920 × 1080), whose
/// text clip 61 (0–4 s) has `inner`; the nest clip has `video` and
/// `actions`.
fn nested(video: Value, actions: Value, inner: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": media(),
        "tracks": [{ "id": 2, "name": "Track 1" }],
        "clips": [{ "id": 30, "track": 2, "start": 0, "duration": 4 * SEC,
                    "source": { "kind": "nest", "project": 40 }, "video": video,
                    "actions": actions }],
        "nests": [{ "id": 40, "name": "Nest 40", "width": 1920, "height": 1080,
                    "tracks": [{ "id": 50, "name": "Track 50" }],
                    "clips": [{ "id": 61, "track": 50, "start": 0, "duration": 4 * SEC,
                                "source": { "kind": "text" }, "video": inner,
                                "text": { "content": "A" } }] }],
        "next_id": 200
    }))
}

fn stages(handle: &Handle, t: i64) -> Value {
    handle
        .recipe(t)
        .get("stages")
        .cloned()
        .unwrap_or(Value::Null)
}

fn cameras(handle: &Handle, t: i64) -> Vec<Value> {
    let recipe = handle.recipe(t);
    array(&recipe, "/stages/0/cameras").clone()
}

fn eye(camera: &Value) -> V3 {
    [0, 1, 2].map(|k| num(camera, &format!("/eye/{k}")))
}

fn forward(camera: &Value) -> V3 {
    [0, 1, 2].map(|k| num(camera, &format!("/forward/{k}")))
}

fn close3(got: V3, want: V3, what: &str) {
    for k in 0..3 {
        assert!(
            (got[k] - want[k]).abs() < 1e-6,
            "{what}: {got:?} against {want:?}"
        );
    }
}

#[test]
fn a_still_camera_with_blur_lists_one_camera_and_the_same_stages() {
    let stage = json!({ "tilt": 25, "turn": -10, "framing": 0.9 });
    let off = project(json!({ "stage": stage }), json!([]));
    let on = project(json!({ "stage": stage, "motion_blur": 0.5 }), json!([]));
    for t in [0, SEC, 4 * SEC - FRAME] {
        assert_eq!(
            stages(&on, t).to_string(),
            stages(&off, t).to_string(),
            "{t}"
        );
    }
    assert_eq!(cameras(&on, SEC).len(), 1);
}

#[test]
fn a_moving_camera_lists_sixteen_sub_frame_cameras() {
    // Tilt 10 → 50 and turn 0 → 20 over the whole clip.
    let end = json!({ "video": { "stage": { "tilt": 50, "turn": 20 } } });
    let handle = project(
        json!({ "stage": { "tilt": 10 }, "motion_blur": 0.5 }),
        json!([act(21, 0, 4 * SEC, end)]),
    );
    let t = 2 * SEC;
    let listed = cameras(&handle, t);
    assert_eq!(listed.len(), 16);
    let tilt = |at: i64| linear(10.0, 50.0, 0, 4 * SEC, at);
    let turn = |at: i64| linear(0.0, 20.0, 0, 4 * SEC, at);
    let (instant, _) = oracle_eye(tilt(t), turn(t), 1.0, 50.0);
    for (k, (camera, offset)) in listed.iter().zip(offsets(0.5)).enumerate() {
        let (want_eye, want_forward) = oracle_eye(tilt(t + offset), turn(t + offset), 1.0, 50.0);
        close3(eye(camera), want_eye, &format!("eye {k}"));
        close3(forward(camera), want_forward, &format!("forward {k}"));
        assert!((num(camera, "/focal") - 50.0 / 36.0).abs() < EPS);
        assert!((num(camera, "/aperture") - 50.0 / 5.6).abs() < EPS);
        assert!(camera.get("frame").is_none(), "a timeline level: {camera}");
    }
    // k and 15 − k straddle the instant: the eye climbs with the tilt.
    for k in 0..8 {
        assert!(eye(&listed[k])[1] < instant[1], "{k}");
        assert!(eye(&listed[15 - k])[1] > instant[1], "{k}");
    }
    // The level's own numbers stay the instant's.
    let level = array(&handle.recipe(t), "/stages")[0].clone();
    assert!((num(&level, "/aperture") - 50.0 / 5.6).abs() < EPS);
}

#[test]
fn gathered_lists_one_camera() {
    let end = json!({ "video": { "stage": { "tilt": 50 } } });
    let actions = json!([act(21, 0, 4 * SEC, end)]);
    let gathered = json!({ "stage": { "tilt": 10, "dof": "gathered" }, "motion_blur": 0.5 });
    let handle = project(gathered.clone(), actions.clone());
    assert_eq!(cameras(&handle, 2 * SEC).len(), 1);
    let mut sharp = gathered;
    sharp["motion_blur"] = json!(0);
    assert_eq!(
        stages(&handle, 2 * SEC).to_string(),
        stages(&project(sharp, actions), 2 * SEC).to_string()
    );
}

#[test]
fn a_move_starting_inside_the_shutter_is_filmed_at_a_neutral_instant() {
    // Neutral up to 2 s, then a tilt toward 30: the instant 2 s is neutral,
    // its later sub-frame times are not.
    let end = json!({ "video": { "stage": { "tilt": 30 } } });
    let actions = json!([act(21, 2 * SEC, SEC, end)]);
    let blurred = project(json!({ "stage": {}, "motion_blur": 0.5 }), actions.clone());
    let listed = cameras(&blurred, 2 * SEC);
    assert_eq!(listed.len(), 16);
    let (head_on, _) = oracle_eye(0.0, 0.0, 1.0, 50.0);
    close3(eye(&listed[0]), head_on, "a head-on entry");
    assert_eq!(stages(&blurred, 2 * SEC - FRAME), Value::Null);
    let sharp = project(json!({ "stage": {} }), actions.clone());
    assert_eq!(stages(&sharp, 2 * SEC), Value::Null);
    let gathered = project(
        json!({ "stage": { "dof": "gathered" }, "motion_blur": 0.5 }),
        actions,
    );
    assert_eq!(stages(&gathered, 2 * SEC), Value::Null);
}

#[test]
fn the_times_clamp_at_the_clip_s_first_and_last_frame() {
    let end = json!({ "video": { "stage": { "tilt": 60 } } });
    let handle = project(
        json!({ "stage": { "tilt": 10 }, "motion_blur": 1.0 }),
        json!([act(21, 0, 4 * SEC, end)]),
    );
    let tilt = |at: i64| linear(10.0, 60.0, 0, 4 * SEC, at);
    for t in [0, 4 * SEC - 1] {
        let listed = cameras(&handle, t);
        assert_eq!(listed.len(), 16, "{t}");
        for (k, (camera, offset)) in listed.iter().zip(offsets(1.0)).enumerate() {
            let at = (t + offset).clamp(0, 4 * SEC - 1);
            let (want, _) = oracle_eye(tilt(at), 0.0, 1.0, 50.0);
            close3(eye(camera), want, &format!("{t}: entry {k}"));
        }
        // The clamped half all sit at the clip's end.
        let clamped = if t == 0 { 0..8 } else { 8..16 };
        let (edge, _) = oracle_eye(tilt(t), 0.0, 1.0, 50.0);
        for k in clamped {
            close3(eye(&listed[k]), edge, &format!("{t}: clamped {k}"));
        }
    }
}

#[test]
fn a_lens_move_samples_the_focal_and_the_eye() {
    let end = json!({ "video": { "stage": { "lens": 100 } } });
    let handle = project(
        json!({ "stage": { "tilt": 20 }, "motion_blur": 0.5 }),
        json!([act(21, 0, 4 * SEC, end)]),
    );
    let t = 2 * SEC;
    let listed = cameras(&handle, t);
    assert_eq!(listed.len(), 16);
    let lens = |at: i64| linear(50.0, 100.0, 0, 4 * SEC, at);
    let mut focals = Vec::new();
    for (k, (camera, offset)) in listed.iter().zip(offsets(0.5)).enumerate() {
        let at = t + offset;
        let (want, _) = oracle_eye(20.0, 0.0, 1.0, lens(at));
        close3(eye(camera), want, &format!("eye {k}"));
        let focal = num(camera, "/focal");
        assert!((focal - lens(at) / 36.0).abs() < EPS, "focal {k}");
        assert!((num(camera, "/aperture") - lens(at) / 5.6).abs() < EPS);
        focals.push(focal);
    }
    assert!(
        focals.windows(2).all(|pair| pair[0] < pair[1]),
        "{focals:?}"
    );
}

#[test]
fn a_tilt_leaving_zero_gives_aperture_zero_on_the_head_on_entries_only() {
    let end = json!({ "video": { "stage": { "tilt": 30 } } });
    let handle = project(
        json!({ "stage": { "target": { "x": 0.1, "y": 0.0 } }, "motion_blur": 0.5 }),
        json!([act(21, 2 * SEC, SEC, end)]),
    );
    let listed = cameras(&handle, 2 * SEC);
    assert_eq!(listed.len(), 16);
    for (k, (camera, offset)) in listed.iter().zip(offsets(0.5)).enumerate() {
        let aperture = num(camera, "/aperture");
        if offset <= 0 {
            assert_eq!(aperture, 0.0, "head-on entry {k}");
        } else {
            assert!((aperture - 50.0 / 5.6).abs() < EPS, "tilted entry {k}");
        }
    }
}

#[test]
fn a_filmed_clip_in_a_moving_flat_nest_lists_sixteen_frames() {
    // The flat nest clip slides x 0 → 400 over the clip; its text is filmed
    // still, its own shutter 0.5.
    let end = json!({ "video": { "x": 400 } });
    let handle = nested(
        json!({}),
        json!([act(21, 0, 4 * SEC, end)]),
        json!({ "stage": { "tilt": 20 }, "motion_blur": 0.5 }),
    );
    let t = 2 * SEC;
    let listed = cameras(&handle, t);
    assert_eq!(listed.len(), 16);
    let x = |at: i64| linear(0.0, 400.0, 0, 4 * SEC, at);
    let first = eye(&listed[0]);
    for (k, (camera, offset)) in listed.iter().zip(offsets(0.5)).enumerate() {
        assert!(
            (num(camera, "/frame/x") - x(t + offset)).abs() < 1e-6,
            "frame {k}: {camera}"
        );
        assert!((num(camera, "/frame/scale") - 1.0).abs() < EPS);
        close3(eye(camera), first, &format!("a still camera {k}"));
    }
    let level = array(&handle.recipe(t), "/stages")[0].clone();
    assert!((num(&level, "/frame/x") - x(t)).abs() < 1e-6, "{level}");
}

#[test]
fn the_surface_doubles_from_a_sub_frame_framing() {
    // 0.76 → 0.5 over one frame: below 0.75 a quarter of a frame in.
    let end = json!({ "video": { "stage": { "framing": 0.5 } } });
    let actions = json!([act(21, 2 * SEC, FRAME, end)]);
    let blurred = project(
        json!({ "stage": { "tilt": 10, "framing": 0.76 }, "motion_blur": 0.5 }),
        actions.clone(),
    );
    let level = array(&blurred.recipe(2 * SEC), "/stages")[0].clone();
    assert_eq!(level["surface"], json!(2), "{level}");
    let sharp = project(json!({ "stage": { "tilt": 10, "framing": 0.76 } }), actions);
    let level = array(&sharp.recipe(2 * SEC), "/stages")[0].clone();
    assert_eq!(level["surface"], json!(1), "{level}");
}

#[test]
fn a_filmed_nest_takes_motion_blur_for_its_camera() {
    let set = |patch: Value| json!({ "op": "set_video", "clips": [30], "patch": patch });
    let end = json!({ "video": { "stage": { "tilt": 50 } } });
    let filmed = nested(
        json!({ "stage": { "tilt": 10 } }),
        json!([act(21, 0, 4 * SEC, end)]),
        json!({}),
    )
    .apply(&set(json!({ "motion_blur": 0.5 })));
    assert_eq!(
        filmed.value()["clips"][0]["video"]["motion_blur"],
        json!(0.5)
    );
    let recipe = filmed.recipe(2 * SEC);
    let level = &array(&recipe, "/stages")[0];
    assert_eq!(level["clip"], json!(30));
    let listed = array(level, "/cameras");
    assert_eq!(listed.len(), 16);
    let tilt = |at: i64| linear(10.0, 50.0, 0, 4 * SEC, at);
    for (k, (camera, offset)) in listed.iter().zip(offsets(0.5)).enumerate() {
        let (want, _) = oracle_eye(tilt(2 * SEC + offset), 0.0, 1.0, 50.0);
        close3(eye(camera), want, &format!("the nest clip's shutter {k}"));
    }
    let flat = nested(json!({}), json!([]), json!({}));
    assert_eq!(
        flat.errors(&set(json!({ "motion_blur": 0.5 }))),
        "clip 30 shows a nest and cannot take motion blur: set it on the clips inside"
    );
}

#[test]
fn removing_a_blurred_nest_s_stage_removes_its_blur() {
    let set = |patch: Value| json!({ "op": "set_video", "clips": [30], "patch": patch });
    let sentence = "clip 30 shows a nest and cannot take motion blur: set it on the clips inside";
    let filmed = nested(
        json!({ "stage": { "tilt": 20 }, "motion_blur": 0.5 }),
        json!([]),
        json!({}),
    );
    let flat = filmed.apply(&set(json!({ "stage": null })));
    let video = &flat.value()["clips"][0]["video"];
    assert!(video.get("stage").is_none(), "{video}");
    assert!(video.get("motion_blur").is_none(), "{video}");
    // Naming the stored value with the removal is refused; naming 0 applies.
    let before = filmed.to_json();
    assert_eq!(
        filmed.errors(&set(json!({ "stage": null, "motion_blur": 0.5 }))),
        sentence
    );
    assert_eq!(filmed.to_json(), before);
    let zeroed = filmed.apply(&set(json!({ "stage": null, "motion_blur": 0 })));
    assert_eq!(zeroed.to_json(), flat.to_json());
    // Paste has no patch: a pasted group with blur and no stage is refused.
    let source = json!({ "id": 90, "track": 2, "start": 0, "duration": SEC,
                         "source": { "kind": "text" }, "video": { "motion_blur": 0.5 },
                         "text": { "content": "B" } });
    let error = filmed.errors(&json!({ "op": "paste_attributes", "clips": [30],
        "payload": { "clips": [source], "media": [] }, "groups": ["video"] }));
    assert!(error.contains(sentence), "{error}");
}

#[test]
fn a_nest_with_no_stage_evaluates_an_action_s_blur_to_zero() {
    let end = json!({ "video": { "motion_blur": 1.0 } });
    let filmed = nested(
        json!({ "stage": { "tilt": 20 }, "motion_blur": 0.5 }),
        json!([act(21, 0, 4 * SEC, end)]),
        json!({}),
    );
    let blur = |handle: &Handle| {
        let state = handle.clip_state(30, 2 * SEC).expect("state");
        num(&state, "/video/motion_blur")
    };
    assert!((blur(&filmed) - 0.75).abs() < EPS, "{}", blur(&filmed));
    let flat = filmed.apply(&json!({ "op": "set_video", "clips": [30],
                                     "patch": { "stage": null } }));
    assert_eq!(blur(&flat), 0.0);
}
