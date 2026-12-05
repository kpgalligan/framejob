//! Black-box tests for format version 47, the 3D look (spec §11 ST-5 as
//! amended at ST6): `video.stage` gains `light` (`{around, height, softness,
//! strength, color}`), `brightness`, `bloom` (`{strength, threshold}`),
//! `exposure` and `shoulder` after `dof`; no migration. Driven through the C
//! FFI exactly as `ReelCore.swift` drives it.
//!
//! Pinned here: the current version is at least 47; every earlier version (1
//! to 46), and a file numbered 1015 (GR-9's branch number, read as 15),
//! opens stamped current; every number past the current one, 1014 included,
//! and 1016 are refused as newer; a stage in a file at 46 reads the look's
//! defaults; and a stage round trips byte for byte with the five keys in
//! order after `dof`.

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
    RC_FORMAT_VERSION >= 47,
    "version 47 is at most the current version"
);

#[test]
fn every_earlier_version_and_1015_open_stamped_current() {
    for version in (1..=46u32).chain([GRADING_BRANCH_VERSION]) {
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
fn a_stage_at_46_reads_the_look_s_defaults() {
    let stage = json!({"target": {"x": 0.1, "y": -0.2}, "framing": 0.6, "tilt": 12.5,
                       "turn": -30.0, "roll": 4.0, "lens": 85.0, "focus": null,
                       "f_number": 5.6, "dof": "gathered"});
    let opened = Handle::from_value(&file(46, json!({"stage": stage})));
    let read = at(&opened.value(), "/clips/0/video/stage").clone();
    assert_eq!(
        read["light"],
        json!({"around": 45.0, "height": 35.0, "softness": 0.3, "strength": 1.0,
               "color": [1.0, 1.0, 1.0, 1.0]})
    );
    assert_eq!(read["brightness"], json!(1.0));
    assert_eq!(read["bloom"], json!({"strength": 0.0, "threshold": 1.0}));
    assert_eq!(read["exposure"], json!(0.0));
    assert_eq!(read["shoulder"], json!(0.0));
    assert_eq!(read["f_number"], json!(5.6));
    assert_eq!(read["dof"], json!("gathered"));
}

#[test]
fn a_partial_light_and_bloom_read_their_other_keys_default() {
    let stage = json!({"light": {"strength": 2.0}, "bloom": {"threshold": 0.5}});
    let opened = Handle::from_value(&file(47, json!({"stage": stage})));
    let read = at(&opened.value(), "/clips/0/video/stage").clone();
    assert_eq!(read["light"]["strength"], json!(2.0));
    assert_eq!(read["light"]["around"], json!(45.0));
    assert_eq!(read["light"]["color"], json!([1.0, 1.0, 1.0, 1.0]));
    assert_eq!(read["bloom"], json!({"strength": 0.0, "threshold": 0.5}));
}

fn round_trip(stage: Value) {
    let opened = Handle::from_value(&file(47, json!({"stage": stage.clone()})));
    assert_eq!(at(&opened.value(), "/clips/0/video/stage"), &stage);
    let once = opened.to_json();
    let order = [
        "\"stage\"",
        "\"dof\"",
        "\"light\"",
        "\"around\"",
        "\"height\"",
        "\"softness\"",
        "\"color\"",
        "\"brightness\"",
        "\"bloom\"",
        "\"threshold\"",
        "\"exposure\"",
        "\"shoulder\"",
    ];
    let stage_at = once.find("\"stage\"").expect("stage");
    let places: Vec<usize> = order
        .iter()
        .map(|key| {
            once[stage_at..]
                .find(key)
                .map(|i| i + stage_at)
                .unwrap_or_else(|| panic!("{key} in {once}"))
        })
        .collect();
    assert!(places.windows(2).all(|w| w[0] < w[1]), "{once}");
    let twice = Handle::from_json(&once).to_json();
    assert_eq!(twice, once);
}

#[test]
fn a_stage_round_trips_byte_for_byte_with_the_look_after_dof() {
    round_trip(json!({
        "target": {"x": 0.1, "y": -0.2}, "framing": 0.6, "tilt": 12.5,
        "turn": -30.0, "roll": 4.0, "lens": 85.0, "focus": null,
        "f_number": 5.6, "dof": "gathered",
        "light": {"around": -120.0, "height": 60.0, "softness": 0.75, "strength": 2.5,
                  "color": [1.0, 0.5, 0.25, 0.8]},
        "brightness": 2.0, "bloom": {"strength": 0.4, "threshold": 1.5},
        "exposure": -1.25, "shoulder": 0.3
    }));
    round_trip(json!({
        "target": {"x": 0.0, "y": 0.0}, "framing": 1.0, "tilt": 0.0,
        "turn": 0.0, "roll": 0.0, "lens": 50.0, "focus": {"x": 0.25, "y": -0.4},
        "f_number": 2.8, "dof": "accumulated",
        "light": {"around": 45.0, "height": 35.0, "softness": 0.3, "strength": 1.0,
                  "color": [1.0, 1.0, 1.0, 1.0]},
        "brightness": 1.0, "bloom": {"strength": 0.0, "threshold": 1.0},
        "exposure": 0.0, "shoulder": 0.0
    }));
}
