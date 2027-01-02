//! Black-box tests for what the recipe carries of a clip's written filters (spec §7.3, §11 WF-25):
//! its `custom` entries with their settings at the instant asked, and the `filter_frame` they draw
//! from. Through the C FFI, each expected number worked out here. `filter_recipe_proof.py` runs
//! this file over its mutants, its rows these tests.

mod common;

use common::{array, at, int, num, Handle};
use framejob_core::RC_FORMAT_VERSION;
use serde_json::{json, Value};

const SEC: i64 = 600_000;

fn project(size: (u32, u32), fps: (u32, u32), nests: Value, clips: Vec<Value>) -> Handle {
    let tracks: Vec<Value> = (20..25)
        .map(|id| json!({"id": id, "name": format!("T{id}")}))
        .collect();
    let media = |id: u32, width: u32, height: u32| {
        json!({"id": id, "path": format!("/fixtures/{id}.mov"), "kind": "video",
               "duration": 60 * SEC, "width": width, "height": height, "fps": [30, 1],
               "has_video": true, "has_audio": true})
    };
    Handle::from_value(&json!({
        "version": RC_FORMAT_VERSION,
        "canvas": {"width": size.0, "height": size.1, "fps": [fps.0, fps.1],
                   "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [media(1, 1920, 1080), media(2, 3840, 2160)],
        "tracks": tracks, "nests": nests, "clips": clips, "next_id": 100
    }))
}

/// A clip on track 20 + `row`, four seconds from `start`.
fn clip(id: u32, row: usize, start: i64, source: Value, filters: Value) -> Value {
    json!({"id": id, "track": 20 + row, "start": start, "duration": 4 * SEC, "source": source,
           "video": {"filters": filters}})
}

fn media(id: u32) -> Value {
    json!({"kind": "media", "media": id, "in": 0})
}

fn custom(amount: f64) -> Value {
    json!({"kind": "custom", "filter": "paint",
           "settings": {"amount": amount, "flip": true, "mode": "hard"}})
}

fn sepia() -> Value {
    json!({"kind": "sepia", "amount": 0.5})
}

/// A nest 30 of `size` whose one clip, 32, is `source` with a written filter.
fn nest(size: (u32, u32), source: Value) -> Value {
    let inner = json!({"id": 32, "track": 31, "start": 0, "duration": 4 * SEC, "source": source,
                       "video": {"filters": [custom(1.0)]}});
    json!([{"id": 30, "name": "Nest", "width": size.0, "height": size.1,
            "tracks": [{"id": 31, "name": "1"}], "clips": [inner]}])
}

/// FNV-1a over each id's four little-endian bytes, folded to 24 bits.
fn seed(path: &[u32]) -> i64 {
    let mut hash: u64 = 0xcbf2_9ce4_8422_2325;
    for id in path {
        for shift in [0, 8, 16, 24] {
            hash = (hash ^ u64::from((id >> shift) & 0xFF)).wrapping_mul(0x100_0000_01b3);
        }
    }
    ((hash ^ (hash >> 24) ^ (hash >> 48)) % (1 << 24)) as i64
}

fn close(value: f64, expected: f64) {
    assert!((value - expected).abs() < 1e-12, "{value}, not {expected}");
}

/// The `filter_frame` of the recipe's only layer at `t`: its frame and its time.
fn clock(project: &Handle, t: i64) -> (i64, f64) {
    let recipe = project.recipe(t);
    assert_eq!(array(&recipe, "/layers").len(), 1);
    (
        int(&recipe, "/layers/0/filter_frame/frame"),
        num(&recipe, "/layers/0/filter_frame/time"),
    )
}

#[test]
fn a_layer_carries_its_entry_halfway_up_a_ramp_and_all_four_numbers() {
    let noir = json!({"kind": "noir", "amount": 0.25});
    let mut ramped = clip(3, 0, 0, media(1), json!([sepia(), custom(0.0), noir]));
    ramped["actions"] = json!([{"id": 9, "start": 0, "duration": 2 * SEC, "curve": "linear",
        "end": {"video": {"filters": [sepia(), custom(1.0), noir]}}}]);
    let recipe = project((1920, 1080), (30, 1), json!([]), vec![ramped]).recipe(SEC);
    assert_eq!(
        at(&recipe, "/layers/0/filters"),
        &json!([sepia(), custom(0.5), noir])
    );
    assert_eq!(
        at(&recipe, "/layers/0/filter_frame"),
        &json!({"frame": 30, "time": 1.0, "seed": seed(&[3]), "unit": 1.0})
    );
}

#[test]
fn a_layer_with_none_has_a_null_frame() {
    let clips = vec![
        clip(3, 0, 0, media(1), json!([custom(1.0)])),
        clip(4, 1, 0, media(1), json!([sepia()])),
        clip(5, 2, 0, media(1), json!([])),
    ];
    let without = project((1920, 1080), (30, 1), json!([]), clips[1..].to_vec());
    let burn = json!({"burn_in_timecode": true});
    for (recipe, from, count) in [
        (
            project((1920, 1080), (30, 1), json!([]), clips).recipe_opts(SEC, &burn),
            1,
            4,
        ),
        (without.recipe_opts(SEC, &burn), 0, 3),
    ] {
        let layers = array(&recipe, "/layers");
        assert_eq!(layers.len(), count);
        for layer in &layers[from..] {
            assert!(at(layer, "/filter_frame").is_null(), "{layer}");
            assert!(!layer.to_string().contains("custom"), "{layer}");
        }
        assert_eq!(at(&layers[from], "/filters"), &json!([sepia()]));
    }
}

#[test]
fn the_frame_is_counted_from_the_clips_first_on_the_canvas_grid() {
    let late = |fps, start| {
        let one = clip(3, 0, start, media(1), json!([custom(1.0)]));
        project((1920, 1080), fps, json!([]), vec![one])
    };
    let thirty = late((30, 1), 2 * SEC);
    assert_eq!(clock(&thirty, 2 * SEC), (0, 0.0));
    let (frame, time) = clock(&thirty, 2 * SEC + 10 * 20_000);
    assert_eq!(frame, 10);
    close(time, 10.0 / 30.0);
    // 29.97, where a frame is 20 020 ticks: the clip starts on frame 60.
    let (frame, time) = clock(&late((30_000, 1001), 60 * 20_020), 70 * 20_020);
    assert_eq!(frame, 10);
    close(time, 10.0 * 1001.0 / 30_000.0);
    // 7 frames a second, where no frame is a whole number of ticks: frames 2, 3 and 4 of the canvas
    // for a clip that starts on frame 2.
    let seven = late((7, 1), 171_429);
    for (t, expected) in [(171_429, 0), (257_143, 1), (342_857, 2)] {
        let (frame, time) = clock(&seven, t);
        assert_eq!(frame, expected, "at {t}");
        close(time, expected as f64 / 7.0);
    }
}

#[test]
fn each_clip_and_each_showing_of_a_nest_has_its_own_seed() {
    let shown = json!({"kind": "nest", "project": 30});
    let clips = vec![
        clip(3, 0, 0, media(1), json!([custom(1.0)])),
        clip(4, 1, 0, media(1), json!([custom(1.0)])),
        clip(6, 2, 0, shown.clone(), json!([])),
        clip(7, 3, 0, shown, json!([])),
    ];
    let project = project((1920, 1080), (30, 1), nest((1920, 1080), media(1)), clips);
    let seeds = |t: i64| -> Vec<i64> {
        array(&project.recipe(t), "/layers")
            .iter()
            .map(|layer| int(layer, "/filter_frame/seed"))
            .collect()
    };
    let expected = [seed(&[3]), seed(&[4]), seed(&[6, 32]), seed(&[7, 32])];
    assert_eq!(seeds(0), expected);
    assert_eq!(seeds(3 * SEC), expected);
    for (i, one) in expected.iter().enumerate() {
        assert!((0..1 << 24).contains(one));
        assert!(!expected[..i].contains(one));
    }
}

#[test]
fn the_unit_is_the_pictures_shorter_side_or_its_canvass() {
    let filters = || json!([custom(1.0)]);
    let mut shape = clip(6, 3, 0, json!({"kind": "shape"}), filters());
    shape["shape"] = json!({"width": 200.0, "height": 100.0});
    let clips = vec![
        clip(3, 0, 0, media(1), filters()),
        clip(4, 1, 0, media(2), filters()),
        clip(5, 2, 0, json!({"kind": "text"}), filters()),
        shape,
        clip(7, 4, 0, json!({"kind": "nest", "project": 30}), json!([])),
    ];
    let inside = nest((480, 640), json!({"kind": "text"}));
    let recipe = project((1280, 720), (30, 1), inside, clips).recipe(SEC);
    let layers = array(&recipe, "/layers");
    assert_eq!(layers.len(), 5);
    let units = [1.0, 2.0, 720.0 / 1080.0, 720.0 / 1080.0, 480.0 / 1080.0];
    for (layer, expected) in layers.iter().zip(units) {
        close(num(layer, "/filter_frame/unit"), expected);
    }
}

#[test]
fn an_adjustment_clips_layer_leaves_it_out() {
    let adjustment = json!({"kind": "adjustment"});
    let clips = vec![
        clip(3, 0, 0, media(1), json!([])),
        clip(5, 1, 0, adjustment, json!([sepia(), custom(1.0)])),
    ];
    let recipe = project((1920, 1080), (30, 1), json!([]), clips).recipe(SEC);
    let layer = at(&recipe, "/layers/1");
    assert_eq!(at(layer, "/clip"), &json!(5));
    assert_eq!(at(layer, "/filters"), &json!([sepia()]));
    assert!(at(layer, "/filter_frame").is_null());
}
