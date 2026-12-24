//! What a clip hides whatever its crop (spec §11 #827), through the FFI:
//! `video.obscure` and `video.spotlight` are places on the WHOLE picture, so
//! no op that writes a crop — a camera layout, its re-lay on another canvas,
//! its removal or retiming, a crop by hand — moves one across the picture,
//! and an edit made after a layout reaches all through the clip.
//!
//! The two ends of that rule outside the core, the shader's frame and an older
//! file's numbers, are `obscure_hides_proof.py`'s and `schema_v48.rs`'s. What
//! is checked here is that no op writes a region, its place or an action's
//! end on its own account.
//!
//! The fixture is `layout.rs`'s: a 1280 × 720 camera (clip 20) in front of a
//! 1920 × 1080 screen (clip 10) on 1920 × 1080 at 30 fps.

mod common;

use common::{array, by_id, num, Handle};
use framejob_core::format::RC_FORMAT_VERSION;
use serde_json::{json, Value};

const SEC: i64 = 600_000;
const FRAME: i64 = 20_000;

fn media(id: u32, w: u32, h: u32) -> Value {
    json!({"id": id, "path": format!("/m/{id}.mov"), "kind": "video", "duration": 600 * SEC,
           "width": w, "height": h, "fps": [30, 1], "has_video": true, "has_audio": false})
}

fn clip(id: u32, track: u32, media: u32, start: i64, seconds: i64, video: &Value) -> Value {
    json!({"id": id, "track": track, "start": start, "duration": seconds * SEC,
           "source": {"kind": "media", "media": media, "in": start}, "video": video})
}

fn project(clips: Vec<Value>) -> Handle {
    Handle::from_value(&json!({
        "version": RC_FORMAT_VERSION,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1],
                   "background": [0, 0, 0, 1], "fit_new_clips": true, "timecode_frames": true},
        "media": [media(1, 1280, 720), media(2, 1920, 1080)],
        "tracks": [{"id": 3, "name": "Screen"}, {"id": 4, "name": "Camera"}],
        "clips": clips, "markers": [], "next_id": 100
    }))
}

/// Both clips over [0, 20 s), the camera with these video props.
fn two(camera: &Value) -> Handle {
    project(vec![
        clip(10, 3, 2, 0, 20, &json!({})),
        clip(20, 4, 1, 0, 20, camera),
    ])
}

fn region(x: f64, y: f64) -> Value {
    json!({"shape": "rect", "x": x, "y": y, "width": 100.0, "height": 90.0, "feather": 4.0,
           "kind": "pixelate", "amount": 1.0})
}

fn hiding() -> Value {
    json!({"obscure": [region(100.0, 20.0), region(-250.0, -60.0)],
           "spotlight": {"x": 60.0, "y": -10.0, "width": 300.0, "zoom": 2.0}})
}

fn switch(layout: &str, at: i64, focus: [f64; 2]) -> Value {
    json!({"op": "switch_layout", "camera": 20, "layout": layout, "at": at, "focus": focus})
}

/// A clip's regions and its spotlight at `t`.
fn on_picture(project: &Handle, clip: u32, t: i64) -> Vec<Value> {
    let state = project.clip_state(clip, t).expect("a state");
    let mut all = array(&state, "/video/obscure").clone();
    all.push(state["video"]["spotlight"].clone());
    all
}

/// `clip` shows what it hides where it did, on every frame of its first 20 s.
fn unmoved(before: &Handle, after: &Handle, clip: u32) {
    let start = common::int(by_id(&after.value(), "/clips", clip.into()), "/start");
    let length = common::int(by_id(&after.value(), "/clips", clip.into()), "/duration");
    for frame in 0..length / FRAME {
        let t = start + frame * FRAME;
        assert_eq!(
            on_picture(after, clip, t),
            on_picture(before, clip, t),
            "clip {clip} at frame {frame}"
        );
    }
}

fn actions(project: &Handle, clip: u64) -> Vec<Value> {
    array(by_id(&project.value(), "/clips", clip), "/actions").clone()
}

/// The horizontal shift of clip 20's crop at `t`.
fn shift(project: &Handle, t: i64) -> f64 {
    let state = project.clip_state(20, t).unwrap();
    (num(&state, "/video/crop/l") - num(&state, "/video/crop/r")) / 2.0
}

#[test]
fn a_switch_that_crops_off_centre_leaves_every_region_where_it_was() {
    for curve in ["linear", "ease_in", "ease_out", "ease_in_out", "smooth"] {
        for (layout, focus) in [
            ("side_by_side", [150.0, 0.0]),
            ("side_by_side", [-400.0, 0.0]),
            ("stacked", [0.0, 200.0]),
        ] {
            let before = two(&hiding());
            let mut op = switch(layout, 2 * SEC, focus);
            op["curve"] = json!(curve);
            unmoved(&before, &before.apply(&op), 20);
        }
    }
    let after = two(&hiding()).apply(&switch("side_by_side", 2 * SEC, [150.0, 0.0]));
    assert!((shift(&after, 5 * SEC) - 150.0).abs() < 1e-6);
}

#[test]
fn a_switch_writes_its_six_keys_and_nothing_else() {
    for layout in [
        "corner",
        "side_by_side",
        "stacked",
        "camera_full",
        "screen_only",
    ] {
        let after = two(&hiding()).apply(&switch(layout, 2 * SEC, [150.0, 0.0]));
        for id in [10, 20] {
            let end = &actions(&after, id)[0]["end"]["video"];
            let keys: Vec<&String> = end.as_object().unwrap().keys().collect();
            assert_eq!(
                keys,
                ["x", "y", "scale", "crop", "corner_radius", "opacity"],
                "{layout}"
            );
        }
    }
}

#[test]
fn a_cut_the_later_clips_and_a_screens_own_crop_keep_theirs() {
    let own = json!({"obscure": [region(-30.0, 40.0)],
                     "crop": {"l": 200.0, "t": 0.0, "r": 0.0, "b": 0.0}});
    let before = project(vec![
        clip(10, 3, 2, 0, 20, &own),
        clip(20, 4, 1, 0, 8, &hiding()),
        clip(21, 4, 1, 8 * SEC, 12, &own),
    ]);
    let after = before.apply(&switch("side_by_side", 0, [150.0, 0.0]));
    for id in [10, 20, 21] {
        unmoved(&before, &after, id);
    }
}

#[test]
fn putting_in_replacing_moving_and_removing_switches_moves_none() {
    let before = two(&hiding()).apply_all(&[
        json!({"op": "add_action", "clip": 20, "at": 6 * SEC, "duration": 2 * SEC}),
        json!({"op": "set_action_end", "clip": 20, "action": 100,
               "patch": {"video": {"obscure": [region(300.0, 0.0), region(0.0, 0.0)]}}}),
    ]);
    let first = before.apply(&switch("side_by_side", 2 * SEC, [150.0, 0.0]));
    unmoved(&before, &first, 20);
    let id = |p: &Handle| {
        let found = actions(p, 20);
        let layout = found
            .iter()
            .find(|a| a["end"]["video"].get("crop").is_some());
        layout.expect("a layout")["id"].clone()
    };
    let layout = id(&first);
    let both = first.apply(&switch("stacked", 12 * SEC, [0.0, -150.0]));
    unmoved(&before, &both, 20);
    let inside = both.apply(&switch("side_by_side", 2 * SEC + 5 * FRAME, [-300.0, 0.0]));
    unmoved(&before, &inside, 20);
    let replaced = both.apply(&switch("camera_full", 2 * SEC, [0.0, 0.0]));
    unmoved(&before, &replaced, 20);
    let moved = both.apply(&json!({"op": "set_action", "clip": 20, "action": layout,
                                   "start": 15 * SEC}));
    unmoved(&before, &moved, 20);
    let removed = both.apply(&json!({"op": "remove_action", "clip": 20, "action": layout}));
    unmoved(&before, &removed, 20);
}

#[test]
fn a_layout_laid_again_on_another_canvas_moves_none() {
    let wide = project(vec![
        clip(10, 3, 2, 0, 20, &json!({"obscure": [region(400.0, 0.0)]})),
        clip(20, 4, 1, 0, 12, &hiding()),
        clip(21, 4, 1, 12 * SEC, 8, &hiding()),
    ])
    .apply_all(&[
        switch("corner", 0, [0.0, 0.0]),
        switch("side_by_side", 4 * SEC, [150.0, 0.0]),
    ]);
    let tall = wide.apply_all(&[
        json!({"op": "set_canvas", "width": 1080, "height": 1920, "rescale_clips": false}),
        json!({"op": "reframe_clip", "clip": 20, "follow": "layout",
               "from_width": 1920, "from_height": 1080}),
    ]);
    assert_ne!(
        tall.clip_state(20, 8 * SEC).unwrap()["video"]["crop"],
        wide.clip_state(20, 8 * SEC).unwrap()["video"]["crop"]
    );
    for id in [10, 20, 21] {
        unmoved(&wide, &tall, id);
    }
}

#[test]
fn an_edit_after_a_switch_reaches_every_piece_and_all_of_each() {
    let laid = project(vec![
        clip(10, 3, 2, 0, 20, &json!({})),
        clip(20, 4, 1, 0, 8, &hiding()),
        clip(21, 4, 1, 8 * SEC, 12, &hiding()),
    ])
    .apply(&switch("side_by_side", 2 * SEC, [150.0, 0.0]));
    let mut larger = region(90.0, 20.0);
    larger["width"] = json!(400.0);
    let after = laid.apply(&json!({"op": "set_video", "clips": [20, 21],
                                   "patch": {"obscure": [larger], "spotlight": null}}));
    for (id, t) in [(20, 0), (20, 7 * SEC), (21, 8 * SEC), (21, 19 * SEC)] {
        assert_eq!(on_picture(&after, id, t), [larger.clone(), Value::Null]);
    }
}

#[test]
fn a_crop_by_hand_moves_none() {
    let before = two(&hiding());
    let after = before.apply(&json!({"op": "set_video", "clips": [20],
        "patch": {"crop": {"l": 300.0, "t": 0.0, "r": 0.0, "b": 100.0}}}));
    unmoved(&before, &after, 20);
}

#[test]
fn the_recipe_carries_the_places_as_stored() {
    let after = two(&hiding()).apply(&switch("side_by_side", 2 * SEC, [150.0, 0.0]));
    let recipe = after.recipe(5 * SEC);
    let layer = array(&recipe, "/layers")
        .iter()
        .find(|l| l["clip"] == 20)
        .expect("the camera's layer");
    assert_eq!(layer["obscure"], hiding()["obscure"]);
    assert_eq!(num(layer, "/spotlight/x"), 60.0);
}
