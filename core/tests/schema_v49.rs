//! Black-box tests for format version 49, a written filter on a clip (spec §11 WF-16): a
//! `video.filters` entry may be `{"kind": "custom", "filter", "settings"}`; the seven keep
//! `{"kind", "amount"}`; no migration. Driven through the C FFI exactly as `ReelCore.swift` drives it.
//!
//! Pinned here: every earlier version, 1015 included (GR-9's branch number, read as 15), opens stamped
//! current; an entry's keys keep their order and a setting's numbers become floats in the WRITTEN
//! text; the seven's bytes do not change; what reading a `custom` entry needs; the shapes
//! `validate` refuses on a clip, nests included, and that it reads no action's end.

mod common;

use common::{at, Handle};
use framejob_core::format::{GRADING_BRANCH_VERSION, RC_FORMAT_VERSION};
use serde_json::{json, Value};

const _: () = assert!(RC_FORMAT_VERSION >= 49, "49 is at most the current version");

/// Clip 3 with `filters` and an action whose end has `end`; clip 13, inside a nest, with `nested`.
fn file(version: u32, filters: Value, end: Value, nested: Value) -> Value {
    let clip = |id: u32, track: u32, filters: Value, actions: Value| {
        json!({"id": id, "track": track, "start": 0, "duration": 600000,
               "source": {"kind": "media", "media": 1, "in": 0},
               "video": {"filters": filters}, "actions": actions})
    };
    let action = json!([{"id": 4, "start": 0, "duration": 300000, "curve": "linear",
                         "end": {"video": {"filters": end}}}]);
    json!({
        "version": version,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1],
                   "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [{"id": 1, "path": "/fixtures/camera.mov", "kind": "video",
                   "duration": 6000000, "width": 1920, "height": 1080,
                   "fps": [30, 1], "has_video": true, "has_audio": true}],
        "tracks": [{"id": 2, "name": "Track 1"}],
        "nests": [{"id": 11, "name": "Nest 1", "width": 1920, "height": 1080,
                   "tracks": [{"id": 12, "name": "Track 1"}],
                   "clips": [clip(13, 12, nested, json!([]))]}],
        "clips": [clip(3, 2, filters, action)],
        "next_id": 20
    })
}

fn squeezed(project: &Handle) -> String {
    project.to_json().split_whitespace().collect()
}

#[test]
fn every_earlier_version_and_1015_open_stamped_current_with_the_seven_as_they_were() {
    let seven = json!([{"kind": "blur", "amount": 0.25}, {"kind": "invert", "amount": 1.0}]);
    for version in (1..=48u32).chain([GRADING_BRANCH_VERSION]) {
        let opened = Handle::from_value(&file(version, seven.clone(), json!([]), json!([])));
        let value = opened.value();
        assert_eq!(
            value["version"],
            json!(RC_FORMAT_VERSION),
            "version {version}"
        );
        assert!(
            squeezed(&opened).contains(
                r#""filters":[{"kind":"blur","amount":0.25},{"kind":"invert","amount":1.0}]"#
            ),
            "version {version}"
        );
    }
}

#[test]
fn an_entry_is_written_in_its_order_with_its_numbers_as_floats() {
    let text = r#"{"settings":{"level":4,"on":true,"tint":[1,0,0.5,1],"kind":"soft"},"filter":"2-tone","note":"x","amount":"?","kind":"custom"}"#;
    let entry: Value = serde_json::from_str(text).expect("JSON");
    let opened = Handle::from_value(&file(49, json!([entry]), json!([entry]), json!([entry])));
    let written = squeezed(&opened);
    let want = r#""filters":[{"kind":"custom","filter":"2-tone","settings":{"level":4.0,"on":true,"tint":[1.0,0.0,0.5,1.0],"kind":"soft"}}]"#;
    assert_eq!(written.matches(want).count(), 2, "{written}");
    // The action's end is as the file had it.
    assert_eq!(
        at(&opened.value(), "/clips/0/actions/0/end/video/filters/0"),
        &entry
    );
    let twice = Handle::from_json(&opened.to_json());
    assert_eq!(twice.to_json(), opened.to_json());
}

#[test]
fn a_custom_entry_needs_its_name_and_settings_may_be_absent() {
    let opened = Handle::from_value(&file(
        49,
        json!([{"kind": "custom", "filter": "glow"}]),
        json!([]),
        json!([]),
    ));
    assert_eq!(
        at(&opened.value(), "/clips/0/video/filters/0"),
        &json!({"kind": "custom", "filter": "glow", "settings": {}})
    );
    for (entry, said) in [
        (
            json!({"kind": "custom", "settings": {}}),
            "a custom filter's \"filter\" must be its name, not null",
        ),
        (
            json!({"kind": "custom", "filter": "glow", "settings": [1]}),
            "a custom filter's \"settings\" must be an object, not [1]",
        ),
    ] {
        let message = Handle::try_from_value(&file(49, json!([entry]), json!([]), json!([])))
            .expect_err("refused");
        common::assert_contains(&message, said);
    }
}

#[test]
fn a_clips_own_entry_is_checked_for_shape_in_a_nest_too_and_an_end_is_not() {
    let entry = |filter: &str, settings: Value| json!([{"kind": "custom", "filter": filter, "settings": settings}]);
    let many: serde_json::Map<String, Value> =
        (0..13).map(|i| (format!("s{i}"), json!(true))).collect();
    let name =
        "has filter name \"Glow\", which is not a filter name (lowercase letters, digits and \
                -, starting with a letter or a digit, at most 63 characters)";
    for (bad, said) in [
        (entry("Glow", json!({})), format!(" {name}")),
        (
            entry("glow", Value::Object(many)),
            ": video.filters[0].settings must hold at most 12 settings, not 13".to_string(),
        ),
        (
            entry("glow", json!({"tint": [0, 0, 0, 2]})),
            ": video.filters[0].settings.tint must be between 0 and 1, not 2".to_string(),
        ),
        (
            entry("glow", json!({"mode": ""})),
            ": video.filters[0].settings.mode must be a number, true or false, a choice of 1 to 64 \
             characters or a color's four numbers, not \"\""
                .to_string(),
        ),
    ] {
        let none = json!([]);
        let refused = |file: &Value| Handle::try_from_value(file).expect_err("refused");
        let own = file(49, bad.clone(), none.clone(), none.clone());
        common::assert_contains(&refused(&own), &format!("clip 3{said}"));
        let nested = file(49, none.clone(), none.clone(), bad.clone());
        common::assert_contains(&refused(&nested), &format!("clip 13 in nest 11{said}"));
        let end = Handle::from_value(&file(49, none.clone(), bad.clone(), none));
        assert_eq!(
            at(&end.value(), "/clips/0/actions/0/end/video/filters"),
            &bad
        );
    }
}
