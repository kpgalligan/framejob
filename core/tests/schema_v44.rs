//! Black-box tests for format version 44, the smooth action curve (spec §11
//! ST-9): an action's `curve` may be `smooth`, with no new key and no
//! migration, driven through the C FFI exactly as `ReelCore.swift` drives
//! it.
//!
//! Pinned here: the current version is at least 44; every earlier version (1
//! to 43), and a file numbered 1015 (GR-9's branch number, read as 15),
//! opens stamped current; every number past the current one, 1014 included,
//! and 1016 are refused as newer; a file at 43 writes the same text as the
//! same file at 44; an action's `"curve": "smooth"` round trips byte for
//! byte; and a transition's and a Speed action's `smooth`, which no op
//! writes, are read and written back as found.

mod common;

use framejob_core::format::{GRADING_BRANCH_VERSION, RC_FORMAT_VERSION};
use serde_json::{json, Value};

use common::{at, Handle};

/// A file of `version` with one media clip, 3, carrying `actions` and
/// `transition`.
fn file(version: u32, actions: Value, transition: Value) -> Value {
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
             "source": {"kind": "media", "media": 1, "in": 0},
             "video": {}, "actions": actions, "transition_in": transition}
        ],
        "next_id": 10
    })
}

fn action(id: u32, start: i64, curve: &str, end: Value) -> Value {
    json!({"id": id, "start": start, "duration": 120000, "curve": curve, "end": end})
}

const _: () = assert!(
    RC_FORMAT_VERSION >= 44,
    "version 44 is at most the current version"
);

#[test]
fn every_earlier_version_and_1015_open_stamped_current() {
    for version in (1..=43u32).chain([GRADING_BRANCH_VERSION]) {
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
fn a_file_at_43_writes_what_it_did_at_44() {
    let actions = json!([action(5, 0, "ease_in_out", json!({"video": {"x": 10.0}}))]);
    let transition = json!({"kind": "cross_dissolve", "curve": "ease_out"});
    let forty_three = Handle::from_value(&file(43, actions.clone(), transition.clone())).to_json();
    let forty_four = Handle::from_value(&file(44, actions, transition)).to_json();
    assert_eq!(forty_three, forty_four);
    assert!(!forty_four.contains("\"smooth\""), "{forty_four}");
}

#[test]
fn an_action_s_smooth_round_trips_byte_for_byte() {
    let actions = json!([
        action(5, 0, "smooth", json!({"video": {"x": 10.0}})),
        action(6, 120000, "smooth", json!({"video": {"x": 40.0}}))
    ]);
    let opened = Handle::from_value(&file(44, actions, Value::Null));
    let value = opened.value();
    assert_eq!(at(&value, "/clips/0/actions/0/curve"), &json!("smooth"));
    assert_eq!(at(&value, "/clips/0/actions/1/curve"), &json!("smooth"));
    let once = opened.to_json();
    assert!(once.contains("\"curve\": \"smooth\""), "{once}");
    let twice = Handle::from_json(&once).to_json();
    assert_eq!(twice, once);
}

#[test]
fn a_transition_s_and_a_speed_action_s_smooth_are_read_and_written_back() {
    let actions = json!([action(5, 0, "smooth", json!({"speed": 2.0}))]);
    let transition = json!({"kind": "cross_dissolve", "curve": "smooth"});
    let opened = Handle::from_value(&file(44, actions, transition));
    let value = opened.value();
    assert_eq!(at(&value, "/clips/0/actions/0/curve"), &json!("smooth"));
    assert_eq!(at(&value, "/clips/0/actions/0/end"), &json!({"speed": 2.0}));
    assert_eq!(at(&value, "/clips/0/transition_in/curve"), &json!("smooth"));
    let once = opened.to_json();
    assert_eq!(Handle::from_json(&once).to_json(), once);
}
