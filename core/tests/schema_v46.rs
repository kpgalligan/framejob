//! Black-box tests for format version 46, depth of field (spec §11 ST-5 as
//! amended at ST4): `video.stage` gains `focus` (`null` or `{x, y}`),
//! `f_number` and `dof` after `lens`; no migration. Driven through the C FFI
//! exactly as `ReelCore.swift` drives it.
//!
//! Pinned here: the current version is at least 46; every earlier version (1
//! to 45), and a file numbered 1015 (GR-9's branch number, read as 15),
//! opens stamped current; every number past the current one, 1014 included,
//! and 1016 are refused as newer; a stage in a file at 45 reads the three
//! defaults (`null`, 2.8, `accumulated`); and a stage round trips byte for
//! byte with `focus` `null` and with a point, the three keys in order after
//! `lens`.

mod common;

use framejob_core::format::{GRADING_BRANCH_VERSION, RC_FORMAT_VERSION};
use serde_json::{json, Value};

use common::{at, Handle};

/// A file of `version` with one media clip, 3, whose video is `video`.
fn file(version: u32, video: Value) -> Value {
    json!({
        "version": version,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1],
                   "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [{"id": 1, "path": "/fixtures/camera.mov", "kind": "video",
                   "duration": 6000000, "width": 1920, "height": 1080,
                   "fps": [30, 1], "has_video": true, "has_audio": true}],
        "tracks": [{ "id": 2, "name": "Track 1" }],
        "clips": [
            {"id": 3, "track": 2, "start": 0, "duration": 600000,
             "source": {"kind": "media", "media": 1, "in": 0}, "video": video}
        ],
        "next_id": 10
    })
}

const _: () = assert!(
    RC_FORMAT_VERSION >= 46,
    "version 46 is at most the current version"
);

#[test]
fn every_earlier_version_and_1015_open_stamped_current() {
    for version in (1..=45u32).chain([GRADING_BRANCH_VERSION]) {
        let opened = Handle::from_value(&json!({ "version": version }));
        assert_eq!(
            opened.value()["version"],
            json!(RC_FORMAT_VERSION),
            "version {version}"
        );
    }
}

#[test]
fn past_current_to_1014_and_1016_are_newer() {
    for version in [RC_FORMAT_VERSION + 1, 1014, 1016] {
        let message = Handle::try_from_value(&json!({ "version": version })).expect_err("newer");
        assert_eq!(
            message,
            format!(
                "project format version {version} is newer than this build understands \
                 (version {RC_FORMAT_VERSION}); update Frame Job to open it"
            )
        );
    }
}

#[test]
fn a_stage_at_45_reads_the_three_defaults() {
    let stage = json!({"target": {"x": 0.1, "y": -0.2}, "framing": 0.6, "tilt": 12.5,
                       "turn": -30.0, "roll": 4.0, "lens": 85.0});
    let opened = Handle::from_value(&file(45, json!({"stage": stage})));
    let read = at(&opened.value(), "/clips/0/video/stage").clone();
    assert_eq!(read["focus"], Value::Null);
    assert_eq!(read["f_number"], json!(2.8));
    assert_eq!(read["dof"], json!("accumulated"));
    assert_eq!(read["lens"], json!(85.0));
}

fn round_trip(stage: Value) {
    let opened = Handle::from_value(&file(46, json!({"stage": stage.clone()})));
    assert_eq!(at(&opened.value(), "/clips/0/video/stage"), &stage);
    let once = opened.to_json();
    let order = [
        "\"stage\"",
        "\"lens\"",
        "\"focus\"",
        "\"f_number\"",
        "\"dof\"",
    ];
    let places: Vec<usize> = order
        .iter()
        .map(|key| once.find(key).unwrap_or_else(|| panic!("{key} in {once}")))
        .collect();
    assert!(places.windows(2).all(|w| w[0] < w[1]), "{once}");
    let twice = Handle::from_json(&once).to_json();
    assert_eq!(twice, once);
}

#[test]
fn a_stage_round_trips_byte_for_byte_with_a_null_focus_and_a_point() {
    round_trip(
        json!({"target": {"x": 0.1, "y": -0.2}, "framing": 0.6, "tilt": 12.5,
                      "turn": -30.0, "roll": 4.0, "lens": 85.0, "focus": null,
                      "f_number": 5.6, "dof": "gathered", "light": {"around": 45.0, "height": 35.0, "softness": 0.3, "strength": 1.0,
                        "color": [1.0, 1.0, 1.0, 1.0]},
                      "brightness": 1.0, "bloom": {"strength": 0.0, "threshold": 1.0},
                      "exposure": 0.0, "shoulder": 0.0}),
    );
    round_trip(
        json!({"target": {"x": 0.0, "y": 0.0}, "framing": 1.0, "tilt": 20.0,
                      "turn": 0.0, "roll": 0.0, "lens": 50.0,
                      "focus": {"x": 0.25, "y": -0.4}, "f_number": 1.4,
                      "dof": "accumulated", "light": {"around": 45.0, "height": 35.0, "softness": 0.3, "strength": 1.0,
                        "color": [1.0, 1.0, 1.0, 1.0]},
                      "brightness": 1.0, "bloom": {"strength": 0.0, "threshold": 1.0},
                      "exposure": 0.0, "shoulder": 0.0}),
    );
}
