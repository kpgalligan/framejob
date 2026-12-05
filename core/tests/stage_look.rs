//! The 3D look in the model, the evaluator and the recipe (format 47, spec
//! §11 ST-4, ST-5, ST-7 and ST-13 as amended at ST6), through the FFI.
//!
//! Pinned, each against values worked here: the defaults `{}` writes; each
//! new range refused in its own sentence and its ends taken; an action's
//! end clamped into the ranges; the neutral rule — a head-on stage with
//! brightness, exposure, shoulder or bloom strength off its default
//! publishes a level, the light and the threshold alone do not, and a look
//! that moves only inside the shutter does not film; the level's `look`
//! (`direction` and `sigma` against hand-worked values, `gain` 2^EV, the
//! rest as stored) last after `outline`, the instant's under sixteen
//! cameras; `light.color` mid-action equal to `oklab.json`'s red → blue
//! middle (the tenth key of G-43 (a)); and an end's look on a clip with no
//! base stage doing nothing.

mod common;

use serde_json::{json, Value};

use common::{array, num, Handle};

const SEC: i64 = 600_000;
const EPS: f64 = 1e-12;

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

fn act(id: u32, start: i64, duration: i64, end: Value) -> Value {
    json!({ "id": id, "start": start, "duration": duration, "curve": "linear", "end": end })
}

fn set(patch: Value) -> Value {
    json!({ "op": "set_video", "clips": [11], "patch": { "stage": patch } })
}

fn stages(handle: &Handle, t: i64) -> Value {
    handle
        .recipe(t)
        .get("stages")
        .cloned()
        .unwrap_or(Value::Null)
}

/// The first level's `look` at 1 s for clip 11 filmed by `stage`.
fn look(stage: Value) -> Value {
    let recipe = project(json!({ "stage": stage }), json!([])).recipe(SEC);
    array(&recipe, "/stages")[0]["look"].clone()
}

fn close(got: f64, want: f64, what: &str) {
    assert!((got - want).abs() < EPS, "{what}: {got} against {want}");
}

#[test]
fn an_empty_stage_writes_the_look_s_defaults() {
    let filmed = project(json!({}), json!([])).apply(&set(json!({})));
    let stage = &filmed.value()["clips"][0]["video"]["stage"];
    assert_eq!(
        stage["light"],
        json!({ "around": 45.0, "height": 35.0, "softness": 0.3, "strength": 1.0,
                "color": [1.0, 1.0, 1.0, 1.0] })
    );
    assert_eq!(stage["brightness"], json!(1.0));
    assert_eq!(stage["bloom"], json!({ "strength": 0.0, "threshold": 1.0 }));
    assert_eq!(stage["exposure"], json!(0.0));
    assert_eq!(stage["shoulder"], json!(0.0));
    // A partial light merges into the group's light.
    let lit = filmed.apply(&set(json!({ "light": { "strength": 2 } })));
    let light = &lit.value()["clips"][0]["video"]["stage"]["light"];
    assert_eq!(light["strength"], json!(2.0));
    assert_eq!(light["around"], json!(45.0));
}

#[test]
fn the_look_s_ranges_are_refused_in_their_own_sentences() {
    let handle = project(json!({ "stage": {} }), json!([]));
    for (patch, sentence) in [
        (
            json!({ "light": { "around": 181 } }),
            "video.stage.light.around must be between -180 and 180, not 181",
        ),
        (
            json!({ "light": { "height": -1 } }),
            "video.stage.light.height must be between 0 and 90, not -1",
        ),
        (
            json!({ "light": { "softness": 1.5 } }),
            "video.stage.light.softness must be between 0 and 1, not 1.5",
        ),
        (
            json!({ "light": { "strength": 4.5 } }),
            "video.stage.light.strength must be between 0 and 4, not 4.5",
        ),
        (
            json!({ "light": { "color": [1, 2, 1, 1] } }),
            "video.stage.light.color must be between 0 and 1, not 2",
        ),
        (
            json!({ "brightness": 9 }),
            "video.stage.brightness must be between 0 and 8, not 9",
        ),
        (
            json!({ "bloom": { "strength": -0.1 } }),
            "video.stage.bloom.strength must be between 0 and 1, not -0.1",
        ),
        (
            json!({ "bloom": { "threshold": 5 } }),
            "video.stage.bloom.threshold must be between 0 and 4, not 5",
        ),
        (
            json!({ "exposure": -4.5 }),
            "video.stage.exposure must be between -4 and 4, not -4.5",
        ),
        (
            json!({ "shoulder": 1.25 }),
            "video.stage.shoulder must be between 0 and 1, not 1.25",
        ),
    ] {
        assert_eq!(handle.errors(&set(patch.clone())), sentence, "{patch}");
    }
    // The ends of the ranges are taken.
    let ends = handle.apply(&set(json!({
        "light": { "around": -180, "height": 90, "softness": 0, "strength": 4,
                   "color": [0, 0, 0, 0] },
        "brightness": 8, "bloom": { "strength": 1, "threshold": 0 },
        "exposure": 4, "shoulder": 1
    })));
    let stage = &ends.value()["clips"][0]["video"]["stage"];
    assert_eq!(stage["light"]["around"], json!(-180.0));
    assert_eq!(stage["light"]["color"], json!([0.0, 0.0, 0.0, 0.0]));
    assert_eq!(stage["brightness"], json!(8.0));
    assert_eq!(stage["exposure"], json!(4.0));
}

#[test]
fn an_end_s_look_is_clamped_into_the_ranges() {
    let end = json!({ "video": { "stage": {
        "light": { "around": 500, "height": -5, "softness": 3, "strength": 9,
                   "color": [2, -1, 0.5, 1] },
        "brightness": 20, "bloom": { "strength": 3, "threshold": -1 },
        "exposure": 9, "shoulder": 2
    } } });
    let clamped = project(json!({ "stage": {} }), json!([act(21, SEC, 2 * SEC, end)]));
    let state = clamped.clip_state(11, 3 * SEC).expect("state");
    let stage = &state["video"]["stage"];
    assert_eq!(
        stage["light"],
        json!({ "around": 180.0, "height": 0.0, "softness": 1.0, "strength": 4.0,
                "color": [1.0, 0.0, 0.5, 1.0] })
    );
    assert_eq!(stage["brightness"], json!(8.0));
    assert_eq!(stage["bloom"], json!({ "strength": 1.0, "threshold": 0.0 }));
    assert_eq!(stage["exposure"], json!(4.0));
    assert_eq!(stage["shoulder"], json!(1.0));
    let low = json!({ "video": { "stage": { "exposure": -9, "brightness": -1 } } });
    let clamped = project(json!({ "stage": {} }), json!([act(21, SEC, 2 * SEC, low)]));
    let state = clamped.clip_state(11, 3 * SEC).expect("state");
    assert_eq!(state["video"]["stage"]["exposure"], json!(-4.0));
    assert_eq!(state["video"]["stage"]["brightness"], json!(0.0));
}

#[test]
fn a_head_on_look_off_its_default_publishes_a_level() {
    for stage in [
        json!({ "brightness": 1.5 }),
        json!({ "exposure": 0.5 }),
        json!({ "shoulder": 0.3 }),
        json!({ "bloom": { "strength": 0.25 } }),
    ] {
        let handle = project(json!({ "stage": stage.clone() }), json!([]));
        let listed = stages(&handle, SEC);
        assert_eq!(
            listed.as_array().map(Vec::len),
            Some(1),
            "{stage}: {listed}"
        );
    }
}

#[test]
fn the_light_and_the_threshold_alone_do_not_film() {
    for stage in [
        json!({ "light": { "around": -120, "height": 80, "softness": 1, "strength": 4,
                           "color": [1, 0, 0, 1] } }),
        json!({ "bloom": { "threshold": 0.1 } }),
        json!({ "light": { "strength": 0 }, "bloom": { "threshold": 4 }, "lens": 135 }),
    ] {
        let handle = project(json!({ "stage": stage.clone() }), json!([]));
        assert_eq!(stages(&handle, SEC), Value::Null, "{stage}");
    }
}

#[test]
fn a_look_moving_only_inside_the_shutter_does_not_film() {
    // Neutral up to 2 s, then the brightness rising to 2: the instant 2 s is
    // neutral and its later sub-frame times differ only in the look.
    let end = json!({ "video": { "stage": { "brightness": 2, "exposure": 1 } } });
    let actions = json!([act(21, 2 * SEC, SEC, end)]);
    let blurred = project(json!({ "stage": {}, "motion_blur": 0.5 }), actions);
    assert_eq!(stages(&blurred, 2 * SEC), Value::Null);
    // Once the instant is off neutral the level is filmed with one camera.
    let later = stages(&blurred, 2 * SEC + SEC / 2);
    assert_eq!(array(&later, "/0/cameras").len(), 1, "{later}");
}

#[test]
fn the_level_s_look_is_worked_by_hand_and_last() {
    // Around 45, height 35: (cos 35° sin 45°, cos 35° cos 45°, sin 35°) with
    // cos 35° = 0.819152044288992 and sin 45° = cos 45° = 1/√2; softness 0.3
    // is 12° = π/15.
    let worked = look(json!({ "tilt": 20 }));
    let light = &worked["light"];
    close(num(light, "/direction/0"), 0.579227965339569, "x");
    close(num(light, "/direction/1"), 0.579227965339569, "y");
    close(num(light, "/direction/2"), 0.573576436351046, "z");
    close(num(light, "/sigma"), std::f64::consts::PI / 15.0, "sigma");
    assert_eq!(light["strength"], json!(1.0));
    assert_eq!(light["color"], json!([1.0, 1.0, 1.0, 1.0]));
    assert_eq!(worked["brightness"], json!(1.0));
    assert_eq!(
        worked["bloom"],
        json!({ "strength": 0.0, "threshold": 1.0 })
    );
    assert_eq!(worked["gain"], json!(1.0));
    assert_eq!(worked["shoulder"], json!(0.0));

    // Around 180, height 60: (0, −cos 60°, sin 60°) = (0, −½, √3/2); softness
    // 0 floors at ½° = π/360; exposure −2 is gain ¼.
    let worked = look(json!({
        "tilt": 20,
        "light": { "around": 180, "height": 60, "softness": 0, "strength": 2.5,
                   "color": [1, 0.5, 0.25, 0.8] },
        "brightness": 3, "bloom": { "strength": 0.4, "threshold": 1.5 },
        "exposure": -2, "shoulder": 0.3
    }));
    let light = &worked["light"];
    close(num(light, "/direction/0"), 0.0, "x");
    close(num(light, "/direction/1"), -0.5, "y");
    close(num(light, "/direction/2"), 3f64.sqrt() / 2.0, "z");
    close(num(light, "/sigma"), std::f64::consts::PI / 360.0, "sigma");
    assert_eq!(light["strength"], json!(2.5));
    assert_eq!(light["color"], json!([1.0, 0.5, 0.25, 0.8]));
    assert_eq!(worked["brightness"], json!(3.0));
    assert_eq!(
        worked["bloom"],
        json!({ "strength": 0.4, "threshold": 1.5 })
    );
    close(num(&worked, "/gain"), 0.25, "gain");
    assert_eq!(worked["shoulder"], json!(0.3));

    // Around −90, height 0: (−1, 0, 0); softness 1 is 40° = 2π/9; exposure
    // 1.5 is 2√2.
    let worked = look(json!({
        "turn": 10,
        "light": { "around": -90, "height": 0, "softness": 1 },
        "exposure": 1.5
    }));
    close(num(&worked, "/light/direction/0"), -1.0, "x");
    close(num(&worked, "/light/direction/1"), 0.0, "y");
    close(num(&worked, "/light/direction/2"), 0.0, "z");
    close(
        num(&worked, "/light/sigma"),
        2.0 * std::f64::consts::PI / 9.0,
        "sigma",
    );
    close(num(&worked, "/gain"), 2.0 * 2f64.sqrt(), "gain");

    let recipe = project(json!({ "stage": { "tilt": 20 } }), json!([])).recipe(SEC);
    let keys: Vec<&String> = array(&recipe, "/stages")[0]
        .as_object()
        .expect("an object")
        .keys()
        .collect();
    assert_eq!(keys[keys.len() - 2..], ["outline", "look"]);
}

#[test]
fn sixteen_cameras_carry_the_instant_s_look() {
    // A tilt and the brightness both moving across the shutter: sixteen
    // cameras, and the look is the instant's (1 + ½ at the action's middle).
    let end = json!({ "video": { "stage": { "tilt": 40, "brightness": 2 } } });
    let handle = project(
        json!({ "stage": { "tilt": 10 }, "motion_blur": 1.0 }),
        json!([act(21, 0, 2 * SEC, end)]),
    );
    let listed = stages(&handle, SEC);
    assert_eq!(array(&listed, "/0/cameras").len(), 16);
    close(num(&listed, "/0/look/brightness"), 1.5, "brightness");
}

#[test]
fn the_light_s_colour_blends_in_oklab() {
    // oklab.json: #ff0000 → #0000ff at 0.5 is #8c53a2.
    let end = json!({ "video": { "stage": { "light": { "color": [0, 0, 1, 1] } } } });
    let handle = project(
        json!({ "stage": { "tilt": 20, "light": { "color": [1, 0, 0, 1] } } }),
        json!([act(21, SEC, 2 * SEC, end)]),
    );
    let state = handle.clip_state(11, 2 * SEC).expect("state");
    let middle: Vec<i64> = array(&state, "/video/stage/light/color")
        .iter()
        .map(|c| (c.as_f64().expect("a number") * 255.0).round() as i64)
        .collect();
    assert_eq!(middle, [0x8c, 0x53, 0xa2, 0xff]);
    let recipe = handle.recipe(2 * SEC);
    let published: Vec<i64> = array(&recipe, "/stages/0/look/light/color")
        .iter()
        .map(|c| (c.as_f64().expect("a number") * 255.0).round() as i64)
        .collect();
    assert_eq!(published, [0x8c, 0x53, 0xa2, 0xff]);
}

#[test]
fn an_end_s_look_on_a_clip_with_no_base_stage_does_nothing() {
    let end = json!({ "video": { "stage": { "brightness": 4, "exposure": 2,
                                            "light": { "strength": 3 } } } });
    let handle = project(json!({}), json!([act(21, SEC, 2 * SEC, end)]));
    for t in [2 * SEC, 3 * SEC] {
        let state = handle.clip_state(11, t).expect("state");
        assert!(state["video"].get("stage").is_none(), "{state}");
        assert_eq!(stages(&handle, t), Value::Null);
    }
}
