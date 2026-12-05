//! `add_camera_action` (spec §6, §11 ST-15 as amended at ST7), through the
//! FFI and held to an oracle written here.
//!
//! The oracle builds the camera with rotation matrices (the head-on basis
//! turned about X by −tilt, then about Y by turn, and rolled about the back
//! axis) and meets a pixel's ray with the card's plane by its own
//! ray–plane intersection. Pinned: a region on a flat view framed under
//! `fit` and `fill`; the aim through the camera at the action's start, not
//! the base's; the framing from the plane point's depth; the focus as a
//! card fraction; a focus alone; back to flat; the `smooth` default; the
//! refusals (an unfilmed clip, a point off the plane, an overlap); the
//! target's clamp; and the nest's canvas under `scope`.

mod common;
#[path = "common/stage_aim_fixture.rs"]
mod fixture;

use serde_json::json;

use common::{num, Handle, Outcome};
use fixture::*;

#[test]
fn a_region_on_a_flat_view_frames_it() {
    let handle = filmed(json!({}));
    let region = json!({ "x": 480, "y": -270, "width": 960, "height": 270 });
    for (fit, share) in [("fit", 0.5), ("fill", 0.25)] {
        let next = handle.apply(&aim(json!({ "region": region, "fit": fit })));
        let stage = end_stage(&added(&next));
        close(num(&stage, "/target/x"), 0.25, "target x");
        close(num(&stage, "/target/y"), -0.25, "target y");
        close(num(&stage, "/framing"), share, fit);
    }
}

#[test]
fn the_aim_goes_through_the_camera_at_the_action_s_start() {
    // An earlier action (0–1 s) moves tilt, turn, roll and the target; the
    // aim at 2 s is drawn on the view it left.
    let moved = json!({ "target": { "x": 0.1, "y": -0.05 }, "tilt": 20, "turn": -15,
                        "roll": 10 });
    let handle = timeline(
        json!({ "stage": {} }),
        json!([{ "id": 50, "start": 0, "duration": SEC, "curve": "linear",
                 "end": { "video": { "stage": moved } } }]),
    );
    let next = handle.apply(&aim(json!({
        "region": { "x": 200, "y": 100, "width": 480, "height": 270 }
    })));
    let stage = end_stage(&added(&next));
    let start = oracle(
        Shot {
            x: 0.1,
            y: -0.05,
            tilt: 20.0,
            turn: -15.0,
            roll: 10.0,
            ..FLAT
        },
        (1920.0, 1080.0),
    );
    let target = [
        num(&stage, "/target/x") * 320.0,
        -num(&stage, "/target/y") * 180.0,
        0.0,
    ];
    let (x, y) = start.film(target);
    close(x, 960.0 + 200.0, "the target's pixel x");
    close(y, 540.0 + 100.0, "the target's pixel y");
}

#[test]
fn the_framing_follows_the_plane_point_s_depth() {
    let handle = filmed(json!({ "tilt": 40 }));
    let next = handle.apply(&aim(json!({
        "region": { "x": 300, "y": 150, "width": 480, "height": 200 }
    })));
    let stage = end_stage(&added(&next));
    let share: f64 = (480.0_f64 / 1920.0).max(200.0 / 1080.0);
    let size = (1920.0, 1080.0);
    let start = oracle(Shot { tilt: 40.0, ..FLAT }, size);
    let p = start
        .hit((960.0 + 300.0, 540.0 + 150.0))
        .expect("on the plane");
    let end = oracle(
        Shot {
            x: num(&stage, "/target/x"),
            y: num(&stage, "/target/y"),
            framing: num(&stage, "/framing"),
            tilt: 40.0,
            ..FLAT
        },
        size,
    );
    let delta = 5.0;
    let apart = |cam: &Cam| {
        let a = cam.film([p[0] - delta, p[1], 0.0]);
        let b = cam.film([p[0] + delta, p[1], 0.0]);
        ((b.0 - a.0).powi(2) + (b.1 - a.1).powi(2)).sqrt()
    };
    close(
        apart(&end) / apart(&start),
        1.0 / share,
        "the magnification",
    );
}

#[test]
fn a_focus_point_is_a_card_fraction() {
    let handle = filmed(json!({}));
    let next = handle.apply(&aim(json!({
        "region": { "x": 0, "y": 0, "width": 960, "height": 540 },
        "focus": [480, -270]
    })));
    let stage = end_stage(&added(&next));
    close(num(&stage, "/focus/x"), 0.25, "focus x");
    close(num(&stage, "/focus/y"), -0.25, "focus y");
    close(num(&stage, "/framing"), 0.5, "framing");
}

#[test]
fn focus_alone_keys_only_the_focus() {
    let handle = filmed(json!({ "tilt": 30 }));
    let next = handle.apply(&aim(json!({ "focus": [-192, 108] })));
    let action = added(&next);
    let stage = end_stage(&action);
    let keys: Vec<&String> = stage.as_object().expect("a stage").keys().collect();
    assert_eq!(keys, vec!["focus"], "{action}");
    let start = oracle(Shot { tilt: 30.0, ..FLAT }, (1920.0, 1080.0));
    let p = start
        .hit((960.0 - 192.0, 540.0 + 108.0))
        .expect("on the plane");
    close(num(&stage, "/focus/x"), p[0] / 320.0, "focus x");
    close(num(&stage, "/focus/y"), -p[1] / 180.0, "focus y");
    assert_eq!(action["end"].as_object().map(|end| end.len()), Some(1));
}

#[test]
fn no_region_and_no_focus_aims_back_to_flat() {
    let handle = filmed(json!({ "tilt": 30, "turn": 10, "roll": 5, "framing": 2 }));
    let next = handle.apply(&aim(json!({})));
    let stage = end_stage(&added(&next));
    let keys: Vec<&String> = stage.as_object().expect("a stage").keys().collect();
    assert_eq!(keys.len(), 5, "{stage}");
    for (pointer, value) in [
        ("/target/x", 0.0),
        ("/target/y", 0.0),
        ("/framing", 1.0),
        ("/tilt", 0.0),
        ("/turn", 0.0),
        ("/roll", 0.0),
    ] {
        close(num(&stage, pointer), value, pointer);
    }
}

#[test]
fn the_default_curve_is_smooth() {
    let handle = filmed(json!({}));
    let next = handle.apply(&aim(json!({ "focus": [0, 0] })));
    let action = added(&next);
    assert_eq!(action["curve"], json!("smooth"), "{action}");
    assert_eq!(action["start"], json!(2 * SEC));
    assert_eq!(action["duration"], json!(SEC));
    let eased = handle.apply(&aim(json!({ "focus": [0, 0], "curve": "linear" })));
    assert_eq!(added(&eased)["curve"], json!("linear"));
}

#[test]
fn an_unfilmed_clip_is_refused() {
    let handle = timeline(json!({ "x": 10 }), json!([]));
    handle.refuses_with(
        &aim(json!({ "focus": [0, 0] })),
        "clip 11 is not filmed in 3D; set_video {stage: {}} films it",
    );
    let message = handle.errors(&aim(json!({ "region": { "x": 0, "y": 0, "width": 0,
                                                       "height": 10 } })));
    assert!(
        message.contains("region.width must be greater than 0, not 0"),
        "{message}"
    );
}

#[test]
fn a_point_off_the_plane_is_refused() {
    let stage = json!({ "tilt": 85, "lens": 12 });
    let handle = filmed(stage);
    let cam = oracle(
        Shot {
            tilt: 85.0,
            lens: 12.0,
            ..FLAT
        },
        (1920.0, 1080.0),
    );
    assert!(cam.hit((960.0, 540.0 + 400.0)).is_none());
    handle.refuses_with(
        &aim(json!({ "region": { "x": 0, "y": 400, "width": 100, "height": 100 } })),
        "the region's center is not on the card as the camera films it at the action's start",
    );
    handle.refuses_with(
        &aim(json!({ "focus": [0, 400] })),
        "the focus point is not on the card as the camera films it at the action's start",
    );
}

#[test]
fn the_target_clamps_to_the_card() {
    let handle = filmed(json!({}));
    let next = handle.apply(&aim(json!({
        "region": { "x": 1500, "y": -900, "width": 192, "height": 108 }
    })));
    let stage = end_stage(&added(&next));
    close(num(&stage, "/target/x"), 0.5, "target x");
    close(num(&stage, "/target/y"), -0.5, "target y");
}

#[test]
fn an_overlap_is_add_action_s_refusal() {
    let handle = timeline(
        json!({ "stage": {} }),
        json!([{ "id": 50, "start": 2 * SEC, "duration": SEC, "curve": "linear",
                 "end": {} }]),
    );
    let plain = json!({ "op": "add_action", "clip": 11, "at": 2 * SEC + SEC / 2 });
    let Ok(Outcome::Refused(why)) = handle.try_apply(&plain) else {
        panic!("add_action was expected to refuse");
    };
    handle.refuses_with(
        &json!({ "op": "add_camera_action", "clip": 11, "at": 2 * SEC + SEC / 2,
                 "focus": [0, 0] }),
        &why,
    );
}

#[test]
fn inside_a_nest_the_canvas_is_the_nest_s() {
    let handle = Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": media(),
        "tracks": [{ "id": 2, "name": "Track 1" }],
        "clips": [{ "id": 30, "track": 2, "start": 0, "duration": 4 * SEC,
                    "source": { "kind": "nest", "project": 31 }, "video": {} }],
        "nests": [{ "id": 31, "name": "Nest 1", "width": 1280, "height": 720,
                    "tracks": [{ "id": 32, "name": "Nested" }],
                    "clips": [{ "id": 11, "track": 32, "start": 0, "duration": 4 * SEC,
                                "source": { "kind": "media", "media": 5, "in": 0 },
                                "video": { "stage": {} } }] }],
        "next_id": 100
    }));
    let mut op = aim(json!({ "region": { "x": 320, "y": 180, "width": 640, "height": 180 } }));
    op["scope"] = json!(31);
    let next = handle.apply(&op);
    let stage = end_stage(&last_action(&next.value()["nests"][0]["clips"]));
    close(num(&stage, "/target/x"), 0.25, "target x");
    close(num(&stage, "/target/y"), 0.25, "target y");
    close(num(&stage, "/framing"), 0.5, "framing");
}
