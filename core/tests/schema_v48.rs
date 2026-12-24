//! Black-box tests for format version 48 (spec §11 #827): `video.obscure` and
//! `video.spotlight` are measured from the centre of the whole picture, where
//! they counted from the centre of the cropped one. Driven through the C FFI
//! exactly as `ReelCore.swift` drives it.
//!
//! Pinned here: an older file is converted so that every state each clip
//! settles at — its base and each action's end, in nests too — hides and
//! lights the part of the picture it did; a file whose crops are centred, or
//! that is already at 48, keeps its numbers and its action ends as they were;
//! and every earlier version, 1015 included, opens stamped current.
//!
//! The oracle reads the OLD file's own numbers with version 47's rule, place +
//! ((l − r) ÷ 2, (t − b) ÷ 2) of the crop in force, worked here from the
//! fixture's literals.

mod common;

use common::{array, at, num, Handle};
use framejob_core::format::{GRADING_BRANCH_VERSION, RC_FORMAT_VERSION};
use serde_json::{json, Value};

const SEC: i64 = 600_000;

const _: () = assert!(RC_FORMAT_VERSION >= 48, "48 is at most the current version");

fn region(x: f64, y: f64) -> Value {
    json!({"shape": "rect", "x": x, "y": y, "width": 100.0, "height": 90.0, "feather": 4.0,
           "kind": "pixelate", "amount": 1.0})
}

fn crop(l: f64, t: f64, r: f64, b: f64) -> Value {
    json!({"l": l, "t": t, "r": r, "b": b})
}

fn action(id: u32, start: i64, video: Value) -> Value {
    json!({"id": id, "start": start * SEC, "duration": SEC, "curve": "linear",
           "end": {"video": video}})
}

fn clip(id: u32, track: u32, video: &Value, actions: &Value) -> Value {
    json!({"id": id, "track": track, "start": 0, "duration": 20 * SEC,
           "source": {"kind": "media", "media": 1, "in": 0},
           "video": video, "actions": actions})
}

/// The clip at top level (3) and, the same but for its actions' ids, inside a
/// nest (13).
fn file(version: u32, video: &Value, actions: &Value) -> Value {
    let mut inner = actions.clone();
    for action in inner.as_array_mut().expect("a list") {
        action["id"] = json!(action["id"].as_u64().expect("an id") + 100);
    }
    json!({
        "version": version,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1],
                   "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [{"id": 1, "path": "/fixtures/camera.mov", "kind": "video",
                   "duration": 60 * SEC, "width": 1280, "height": 720,
                   "fps": [30, 1], "has_video": true, "has_audio": true}],
        "tracks": [{"id": 2, "name": "Track 1"}, {"id": 4, "name": "Track 2"}],
        "nests": [{"id": 11, "name": "Nest 1", "width": 1920, "height": 1080,
                   "tracks": [{"id": 12, "name": "Track 1"}],
                   "clips": [clip(13, 12, video, &inner)]}],
        "clips": [clip(3, 2, video, actions),
                  {"id": 5, "track": 4, "start": 0, "duration": 20 * SEC,
                   "source": {"kind": "nest", "project": 11}, "video": {}}],
        "next_id": 900
    })
}

/// The `x` and `y` of what clip 3 hides, then of what it lights, at `t`.
fn places(project: &Handle, clip: u32, t: i64) -> Vec<(f64, f64)> {
    let state = project.clip_state(clip, t).expect("a state");
    let mut all = array(&state, "/video/obscure").clone();
    all.extend(Some(state["video"]["spotlight"].clone()).filter(Value::is_object));
    all.iter().map(|v| (num(v, "/x"), num(v, "/y"))).collect()
}

#[test]
fn every_settled_state_hides_and_lights_the_same_part_of_the_picture() {
    // The base off centre by (100, −20); an end that only crops, to (−150, 0);
    // one that moves the region and keeps that crop; one that takes the crop
    // off and names nothing else; one about the sound alone.
    let video = json!({"crop": crop(200.0, 0.0, 0.0, 40.0), "obscure": [region(10.0, 5.0)],
                       "spotlight": {"x": -30.0, "y": 7.0, "zoom": 2.0}});
    let mut quiet = action(24, 13, json!({}));
    quiet["end"] = json!({"audio": {"volume": 0.5}});
    let actions = json!([
        action(21, 2, json!({"crop": crop(0.0, 0.0, 300.0, 0.0)})),
        action(22, 5, json!({"obscure": [region(60.0, -8.0)]})),
        action(23, 9, json!({"crop": crop(0.0, 0.0, 0.0, 0.0)})),
        quiet,
    ]);
    let project = Handle::from_value(&file(47, &video, &actions));
    let nested = project.scoped(11);
    for (project, id) in [(&project, 3), (&nested, 13)] {
        let near = |t: i64, want: [(f64, f64); 2]| {
            let got = places(project, id, t * SEC);
            assert_eq!(got.len(), 2);
            for (a, b) in got.iter().zip(want) {
                assert!(
                    (a.0 - b.0).abs() < 1e-9 && (a.1 - b.1).abs() < 1e-9,
                    "clip {id} at {t} s: {got:?} for {want:?}"
                );
            }
        };
        near(1, [(110.0, -15.0), (70.0, -13.0)]);
        near(4, [(-140.0, 5.0), (-180.0, 7.0)]);
        near(8, [(-90.0, -8.0), (-180.0, 7.0)]);
        near(12, [(60.0, -8.0), (-30.0, 7.0)]);
        near(16, [(60.0, -8.0), (-30.0, 7.0)]);
        // Between two of them the crop and the place went together, and do.
        near(2, [(110.0, -15.0), (70.0, -13.0)]);
    }
    // The end about the sound is as the file had it.
    let written = project.value();
    let last = array(&written, "/clips/0/actions")[3].clone();
    assert_eq!(last["end"], json!({"audio": {"volume": 0.5}}));
    // And it is converted once: read back at 48, nothing moves.
    let again = Handle::from_value(&written);
    assert_eq!(again.value(), written);
}

#[test]
fn half_way_through_an_eased_crop_a_region_is_where_it_was() {
    let video = json!({"obscure": [region(10.0, 5.0)]});
    let actions = json!([action(21, 2, json!({"crop": crop(0.0, 0.0, 300.0, 0.0)}))]);
    let project = Handle::from_value(&file(47, &video, &actions));
    // Half the shift of −150, on a linear curve.
    assert_eq!(places(&project, 3, 5 * SEC / 2), [(10.0 - 75.0, 5.0)]);
}

#[test]
fn a_centred_crop_and_a_current_file_are_left_as_they_were() {
    let video = json!({"crop": crop(100.0, 30.0, 100.0, 30.0), "obscure": [region(10.0, 5.0)],
                       "spotlight": {"x": -30.0}});
    let actions = json!([
        action(21, 2, json!({"crop": crop(50.0, 0.0, 50.0, 0.0)})),
        action(22, 5, json!({"obscure": [{"amount": 0.5}]})),
    ]);
    for version in [47, RC_FORMAT_VERSION] {
        let written = Handle::from_value(&file(version, &video, &actions)).value();
        assert_eq!(num(&written, "/clips/0/video/obscure/0/x"), 10.0);
        assert_eq!(num(&written, "/clips/0/video/spotlight/x"), -30.0);
        for i in 0..2 {
            assert_eq!(
                at(&written, &format!("/clips/0/actions/{i}/end")),
                &actions[i]["end"],
                "version {version}"
            );
        }
    }
    let off = json!({"crop": crop(200.0, 0.0, 0.0, 0.0), "obscure": [region(10.0, 5.0)]});
    let current = Handle::from_value(&file(RC_FORMAT_VERSION, &off, &json!([])));
    assert_eq!(places(&current, 3, 0), [(10.0, 5.0)]);
    let older = Handle::from_value(&file(47, &off, &json!([])));
    assert_eq!(places(&older, 3, 0), [(110.0, 5.0)]);
}

#[test]
fn an_end_that_names_part_of_a_region_keeps_what_it_named() {
    let video = json!({"crop": crop(200.0, 0.0, 0.0, 0.0), "obscure": [region(10.0, 5.0)],
                       "spotlight": {"x": -30.0, "y": 0.0}});
    let actions = json!([
        action(
            21,
            2,
            json!({"obscure": [{"x": 40.0, "amount": 0.5}], "spotlight": {"x": 1.0}})
        ),
        action(22, 5, json!({"spotlight": null})),
    ]);
    let written = Handle::from_value(&file(47, &video, &actions)).value();
    assert_eq!(
        at(&written, "/clips/0/actions/0/end/video"),
        &json!({"obscure": [{"x": 140.0, "amount": 0.5, "y": 0.0}],
                "spotlight": {"x": 101.0, "y": 0.0}})
    );
    assert_eq!(
        at(&written, "/clips/0/actions/1/end/video"),
        &json!({ "spotlight": null })
    );
}

#[test]
fn a_place_an_end_left_out_is_given_so_the_next_crop_still_carries_it() {
    // The first action names no x or y and settles centred, so 0 reads right
    // there; the second, linear, crops 300 px off centre.
    let video = json!({"obscure": [region(0.0, 0.0)]});
    let actions = json!([
        action(
            21,
            2,
            json!({"obscure": [{"width": 400.0}], "spotlight": {"zoom": 2.0}})
        ),
        action(22, 5, json!({"crop": crop(600.0, 0.0, 0.0, 0.0)})),
    ]);
    let project = Handle::from_value(&file(47, &video, &actions));
    for (quarter, x) in [(0, 0.0), (1, 75.0), (2, 150.0), (3, 225.0), (4, 300.0)] {
        let t = 5 * SEC + quarter * SEC / 4;
        assert_eq!(places(&project, 3, t), [(x, 0.0), (x, 0.0)], "{quarter}/4");
    }
}

#[test]
fn a_clip_with_no_video_group_and_one_whose_base_crop_is_negative_are_converted_as_drawn() {
    let actions = json!([action(
        21,
        2,
        json!({"crop": crop(600.0, 0.0, 0.0, 0.0), "obscure": [region(10.0, 5.0)]})
    )]);
    let bare = Handle::from_value(&file(47, &Value::Null, &actions));
    assert_eq!(places(&bare, 3, 5 * SEC), [(310.0, 5.0)]);
    // Drawn with no crop, since the evaluator bounds one at 0.
    let video = json!({"crop": crop(-400.0, 0.0, 0.0, 0.0), "obscure": [region(10.0, 5.0)]});
    let negative = Handle::from_value(&file(47, &video, &json!([])));
    assert_eq!(places(&negative, 3, 0), [(10.0, 5.0)]);
}

#[test]
fn a_clip_that_hides_and_lights_nothing_gains_no_key() {
    let video = json!({"crop": crop(200.0, 0.0, 0.0, 0.0)});
    let actions = json!([action(21, 2, json!({"crop": crop(0.0, 0.0, 300.0, 0.0)}))]);
    let written = Handle::from_value(&file(47, &video, &actions)).value();
    assert_eq!(at(&written, "/clips/0/actions/0/end"), &actions[0]["end"]);
}

#[test]
fn every_earlier_version_and_1015_open_stamped_current_and_converted() {
    let video = json!({"crop": crop(200.0, 0.0, 0.0, 0.0), "obscure": [region(10.0, 5.0)]});
    for version in (2..=47u32).chain([GRADING_BRANCH_VERSION]) {
        let opened = Handle::from_value(&file(version, &video, &json!([])));
        assert_eq!(opened.value()["version"], json!(RC_FORMAT_VERSION));
        assert_eq!(places(&opened, 3, 0), [(110.0, 5.0)], "version {version}");
    }
}
