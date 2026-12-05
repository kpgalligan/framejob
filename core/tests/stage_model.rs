//! Film in 3D's model (format 45, spec §11 ST-5, ST-14), through the FFI.
//!
//! Pinned here against values written in this file: `set_video {stage: {}}`
//! writes all six keys at their defaults in order, and `null` removes the
//! group; every key's range is refused in `in_range`'s sentence; the two
//! clip refusals (an adjustment clip, Behind Subject either way), and a nest
//! clip taking a stage (ST3); an action end's `stage` on a clip with no base stage does nothing,
//! and on a filmed clip animates every number; `off` naming `video.stage`
//! refused; and an evaluated end clamped into the ranges.

mod common;

use serde_json::{json, Value};

use common::{array, int, num, Handle};

const SEC: i64 = 600_000;
const EPS: f64 = 1e-9;

/// Media 5, track 2 with clip 11 (0–4 s), track 3 empty, and `video` as
/// clip 11's base video and `actions` its actions.
fn project(video: Value, actions: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": [{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
                    "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
                    "has_video": true, "has_audio": true }],
        "tracks": [{ "id": 2, "name": "Track 1" }, { "id": 3, "name": "Track 2" }],
        "clips": [{ "id": 11, "track": 2, "start": 0, "duration": 4 * SEC,
                    "source": { "kind": "media", "media": 5, "in": 0 },
                    "video": video, "audio": {}, "actions": actions }],
        "next_id": 100
    }))
}

fn set(clip: u64, patch: Value) -> Value {
    json!({ "op": "set_video", "clips": [clip], "patch": patch })
}

/// One linear action on clip 11 from 1 s to 3 s ending at `end`.
fn action(end: Value) -> Value {
    json!([{ "id": 21, "start": SEC, "duration": 2 * SEC, "curve": "linear", "end": end }])
}

#[test]
fn an_empty_stage_writes_the_six_defaults_in_order_and_null_removes_it() {
    let handle = project(json!({}), json!([]));
    let filmed = handle.apply(&set(11, json!({ "stage": {} })));
    assert_eq!(
        filmed.value()["clips"][0]["video"]["stage"],
        json!({ "target": { "x": 0.0, "y": 0.0 }, "framing": 1.0, "tilt": 0.0,
                "turn": 0.0, "roll": 0.0, "lens": 50.0, "focus": null, "f_number": 2.8,
                "dof": "accumulated", "light": {"around": 45.0, "height": 35.0, "softness": 0.3, "strength": 1.0,
                  "color": [1.0, 1.0, 1.0, 1.0]},
                "brightness": 1.0, "bloom": {"strength": 0.0, "threshold": 1.0},
                "exposure": 0.0, "shoulder": 0.0 })
    );
    let text = filmed.to_json();
    let keys = [
        "\"target\"",
        "\"framing\"",
        "\"tilt\"",
        "\"turn\"",
        "\"roll\"",
        "\"lens\"",
        "\"focus\"",
        "\"f_number\"",
        "\"dof\"",
        "\"light\"",
        "\"brightness\"",
        "\"bloom\"",
        "\"exposure\"",
        "\"shoulder\"",
    ];
    // Searched from the group, as `video.color` has its own `brightness`.
    let from = text.find("\"stage\"").expect("stage");
    let places: Vec<usize> = keys
        .iter()
        .map(|key| {
            text[from..]
                .find(key)
                .unwrap_or_else(|| panic!("{key} in {text}"))
        })
        .collect();
    assert!(places.windows(2).all(|w| w[0] < w[1]), "{text}");
    // A partial patch merges into the group.
    let tilted = filmed.apply(&set(
        11,
        json!({ "stage": { "tilt": 20, "target": { "x": 0.1 } } }),
    ));
    let stage = &tilted.value()["clips"][0]["video"]["stage"];
    assert_eq!(stage["tilt"], json!(20.0));
    assert_eq!(stage["target"], json!({ "x": 0.1, "y": 0.0 }));
    assert_eq!(stage["lens"], json!(50.0));
    let flat = tilted.apply(&set(11, json!({ "stage": null })));
    assert!(!flat.to_json().contains("\"stage\""));
    // A project with no stage writes no key.
    assert!(!handle.to_json().contains("\"stage\""));
}

#[test]
fn every_range_is_refused_in_its_own_sentence() {
    let handle = project(json!({}), json!([]));
    for (patch, sentence) in [
        (
            json!({ "target": { "x": 0.6 } }),
            "video.stage.target.x must be between -0.5 and 0.5, not 0.6",
        ),
        (
            json!({ "target": { "y": -0.75 } }),
            "video.stage.target.y must be between -0.5 and 0.5, not -0.75",
        ),
        (
            json!({ "framing": 0.01 }),
            "video.stage.framing must be between 0.05 and 4, not 0.01",
        ),
        (
            json!({ "framing": 5 }),
            "video.stage.framing must be between 0.05 and 4, not 5",
        ),
        (
            json!({ "tilt": 90 }),
            "video.stage.tilt must be between -85 and 85, not 90",
        ),
        (
            json!({ "turn": -86 }),
            "video.stage.turn must be between -85 and 85, not -86",
        ),
        (
            json!({ "roll": 181 }),
            "video.stage.roll must be between -180 and 180, not 181",
        ),
        (
            json!({ "lens": 11 }),
            "video.stage.lens must be between 12 and 200, not 11",
        ),
        (
            json!({ "lens": 201 }),
            "video.stage.lens must be between 12 and 200, not 201",
        ),
    ] {
        assert_eq!(
            handle.errors(&set(11, json!({ "stage": patch.clone() }))),
            sentence,
            "{patch}"
        );
    }
    // The ends of every range are taken.
    handle.apply(&set(
        11,
        json!({ "stage": { "target": { "x": -0.5, "y": 0.5 }, "framing": 0.05, "tilt": 85,
                           "turn": -85, "roll": 180, "lens": 200 } }),
    ));
}

#[test]
fn an_adjustment_clip_and_behind_subject_are_refused_and_a_nest_takes_a_stage() {
    let handle = project(json!({}), json!([]));
    let adjusted = handle.apply(&json!({ "op": "add_adjustment_clip", "track": 3,
                                         "at": 0, "duration": SEC }));
    let value = adjusted.value();
    let adjustment = array(&value, "/clips")
        .iter()
        .map(|c| int(c, "/id"))
        .max()
        .expect("a clip") as u64;
    assert_eq!(
        adjusted.errors(&set(adjustment, json!({ "stage": {} }))),
        format!("clip {adjustment} is an adjustment clip and cannot be filmed in 3D")
    );
    let nested = handle.apply(&json!({ "op": "nest", "clips": [11] }));
    let nest = array(&nested.value(), "/clips")
        .iter()
        .find(|c| c["source"]["kind"] == json!("nest"))
        .map(|c| int(c, "/id") as u64)
        .expect("a nest clip");
    let filmed_nest = nested.apply(&set(nest, json!({ "stage": {} })));
    let value = filmed_nest.value();
    let stage = &array(&value, "/clips")
        .iter()
        .find(|c| int(c, "/id") as u64 == nest)
        .expect("the nest clip")["video"]["stage"];
    assert_eq!(stage["framing"], json!(1.0), "{value}");
    let sentence = "clip 11 cannot be both filmed in 3D and put behind a subject";
    let behind = handle.apply(&set(11, json!({ "behind_subject": true })));
    assert_eq!(behind.errors(&set(11, json!({ "stage": {} }))), sentence);
    let filmed = handle.apply(&set(11, json!({ "stage": {} })));
    assert_eq!(
        filmed.errors(&set(11, json!({ "behind_subject": true }))),
        sentence
    );
    assert_eq!(
        handle.errors(&set(11, json!({ "stage": {}, "behind_subject": true }))),
        sentence
    );
}

#[test]
fn an_end_s_stage_on_a_clip_with_no_base_stage_does_nothing() {
    let handle = project(
        json!({}),
        action(json!({ "video": { "stage": { "tilt": 40 } } })),
    );
    for t in [0, 2 * SEC, 3 * SEC] {
        let state = handle.clip_state(11, t).expect("state");
        assert!(state["video"].get("stage").is_none(), "{t}: {state}");
    }
}

#[test]
fn every_number_animates_and_the_presence_is_the_base_s() {
    let base = json!({ "stage": { "tilt": 0, "lens": 50 } });
    let end = json!({ "video": { "stage": { "tilt": 40, "turn": -20, "roll": 10,
                                            "framing": 0.5, "lens": 100,
                                            "target": { "x": 0.2, "y": -0.1 } } } });
    let handle = project(base, action(end));
    let half = handle.clip_state(11, 2 * SEC).expect("state");
    for (pointer, value) in [
        ("/video/stage/tilt", 20.0),
        ("/video/stage/turn", -10.0),
        ("/video/stage/roll", 5.0),
        ("/video/stage/framing", 0.75),
        ("/video/stage/lens", 75.0),
        ("/video/stage/target/x", 0.1),
        ("/video/stage/target/y", -0.05),
    ] {
        assert!(
            (num(&half, pointer) - value).abs() < EPS,
            "{pointer}: {half}"
        );
    }
    // An end's hand-written `null` keeps the base's group.
    let nulled = project(
        json!({ "stage": { "tilt": 10 } }),
        action(json!({ "video": { "stage": null } })),
    );
    let state = nulled.clip_state(11, 3 * SEC).expect("state");
    assert!(
        (num(&state, "/video/stage/tilt") - 10.0).abs() < EPS,
        "{state}"
    );
}

#[test]
fn off_cannot_name_the_stage() {
    let handle = project(json!({ "stage": {} }), action(json!({})));
    let off = json!({ "op": "set_action_end", "clip": 11, "action": 21, "patch": {},
                      "off": ["video.stage"] });
    assert_eq!(
        handle.errors(&off),
        "video.stage cannot be keyed off at an action's end; set_video {stage: null} removes it"
    );
}

#[test]
fn an_evaluated_end_is_clamped_into_the_ranges() {
    let end = json!({ "video": { "stage": { "tilt": 200, "turn": -300, "roll": 400,
                                            "framing": 9, "lens": 1,
                                            "target": { "x": 3, "y": -3 } } } });
    let handle = project(json!({ "stage": {} }), action(end));
    let state = handle.clip_state(11, 3 * SEC).expect("state");
    for (pointer, value) in [
        ("/video/stage/tilt", 85.0),
        ("/video/stage/turn", -85.0),
        ("/video/stage/roll", 180.0),
        ("/video/stage/framing", 4.0),
        ("/video/stage/lens", 12.0),
        ("/video/stage/target/x", 0.5),
        ("/video/stage/target/y", -0.5),
    ] {
        assert!(
            (num(&state, pointer) - value).abs() < EPS,
            "{pointer}: {state}"
        );
    }
}
