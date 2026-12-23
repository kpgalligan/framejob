//! What a blurred backdrop hides (spec §11 #825), through the FFI: every
//! place `video.obscure` hides on the clip, at any time, is hidden all
//! through the copy, which has neither the clip's crop nor its actions.
//!
//! The moving rows do not restate the arithmetic. They sample the clip
//! through `clip_state` on a fine grid of times, work the shader's own mask
//! (`regionMask` in `Compositor.metal`) at points of the WHOLE picture, and
//! ask that the copy's mask is never the lower.

use serde_json::{json, Value};

mod common;
use common::{array, num, text, Handle};

const SECOND: i64 = 600_000;
const W: u32 = 1280;
const H: u32 = 800;

/// A 1280 × 800 clip of 10 s with these video props and actions.
fn project(video: Value, actions: Value) -> Handle {
    Handle::from_value(&json!({
        "version": 6,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1], "background": [0, 0, 0, 1],
                   "fit_new_clips": true, "timecode_frames": true},
        "media": [{"id": 1, "path": "/m/screen.mov", "kind": "video", "duration": 36_000_000,
                   "width": W, "height": H, "fps": [30, 1], "has_video": true,
                   "has_audio": false}],
        "tracks": [{"id": 5, "name": "Picture"}],
        "clips": [{"id": 10, "track": 5, "start": 0, "duration": 10 * SECOND,
                   "source": {"kind": "media", "media": 1, "in": 0},
                   "video": video, "actions": actions}],
        "markers": [], "next_id": 40
    }))
}

fn copy_of(project: &Handle) -> Value {
    let after = project
        .apply(&json!({"op": "add_blurred_background", "clip": 10}))
        .value();
    let copy = array(&after, "/clips").last().expect("the copy").clone();
    assert_eq!(text(&copy, "/name"), "Blurred Background");
    copy
}

/// How much `region` hides at `(x, y)` from the centre of the whole picture,
/// on a layer with `crop`: the shader's mask times the amount.
fn hidden(region: &Value, crop: &Value, x: f64, y: f64) -> f64 {
    let shift = |a: &str, b: &str| (num(crop, a) - num(crop, b)) / 2.0;
    let (px, py) = (
        x - num(region, "/x") - shift("/l", "/r"),
        y - num(region, "/y") - shift("/t", "/b"),
    );
    let (hw, hh) = (num(region, "/width") / 2.0, num(region, "/height") / 2.0);
    let d = if text(region, "/shape") == "ellipse" {
        let (qx, qy) = (px / hw, py / hh);
        let r = qx.hypot(qy);
        if r > 1e-4 {
            (r - 1.0) * r / (qx / hw).hypot(qy / hh).max(1e-6)
        } else {
            -hw.min(hh)
        }
    } else {
        let (ex, ey) = (px.abs() - hw, py.abs() - hh);
        ex.max(0.0).hypot(ey.max(0.0)) + ex.max(ey).min(0.0)
    };
    let mask = (0.5 - d / num(region, "/feather").max(1e-3)).clamp(0.0, 1.0);
    mask * num(region, "/amount")
}

/// Asks that the copy hides, everywhere and always, at least what the clip
/// does; answers how many samples the clip hid anything at.
fn covers(project: &Handle, copy: &Value) -> usize {
    let regions = array(copy, "/video/obscure");
    let mut seen = 0;
    for step in 0..=200 {
        let t = 10 * SECOND * step / 200;
        let state = project.clip_state(10, t).expect("a state");
        for region in array(&state, "/video/obscure") {
            for i in -32..=32 {
                for j in -20..=20 {
                    let (x, y) = (f64::from(i) * 20.0, f64::from(j) * 20.0);
                    let want = hidden(region, &state["video"]["crop"], x, y);
                    if want <= 0.0 {
                        continue;
                    }
                    seen += 1;
                    let got = regions
                        .iter()
                        .filter(|r| {
                            text(region, "/kind") != "pixelate" || text(r, "/kind") == "pixelate"
                        })
                        .map(|r| hidden(r, &copy["video"]["crop"], x, y))
                        .fold(0.0, f64::max);
                    assert!(
                        got >= want - 1e-9,
                        "at {t} the clip hides {want} at ({x}, {y}) and the copy {got}: {regions:?}"
                    );
                }
            }
        }
    }
    seen
}

fn action(id: u32, start: i64, seconds: i64, curve: &str, end: Value) -> Value {
    json!({"id": id, "start": start * SECOND, "duration": seconds * SECOND, "curve": curve,
           "end": {"video": end}})
}

fn region(x: f64, y: f64) -> Value {
    json!({"shape": "ellipse", "x": x, "y": y, "width": 120.0, "height": 90.0, "feather": 10.0,
           "kind": "pixelate", "amount": 1.0})
}

#[test]
fn an_uncropped_still_region_is_kept_as_it_is() {
    let regions = json!([region(31.5, -40.0), region(-200.0, 12.0)]);
    let copy = copy_of(&project(json!({"obscure": regions}), json!([])));
    assert_eq!(copy["video"]["obscure"], regions);
}

#[test]
fn a_dropped_crop_moves_the_regions_and_the_spotlight_by_its_centre() {
    let video = json!({"crop": {"l": 400, "t": 20, "r": 0, "b": 120},
                       "obscure": [region(-200.0, 50.0)],
                       "spotlight": {"x": 10.0, "y": 5.0, "zoom": 2.0}});
    let before = project(video, json!([]));
    let copy = copy_of(&before);
    // (400 − 0) ÷ 2 and (20 − 120) ÷ 2; nothing else about it changes.
    assert_eq!(copy["video"]["obscure"], json!([region(0.0, 0.0)]));
    assert_eq!(num(&copy, "/video/spotlight/x"), 210.0);
    assert_eq!(num(&copy, "/video/spotlight/y"), -45.0);
    assert_eq!(num(&copy, "/video/spotlight/zoom"), 2.0);
    assert!(covers(&before, &copy) > 0);
}

#[test]
fn a_region_an_action_moves_is_hidden_everywhere_it_goes() {
    for curve in ["linear", "ease_in", "ease_out", "ease_in_out", "smooth"] {
        let before = project(
            json!({"crop": {"l": 100, "t": 0, "r": 0, "b": 0}, "obscure": [region(-300.0, 100.0)]}),
            json!([
                action(11, 1, 2, curve, json!({"obscure": [region(200.0, -150.0)]})),
                action(12, 3, 2, curve, json!({"obscure": [region(250.0, 200.0)]})),
                action(13, 7, 1, curve, json!({"obscure": [region(-350.0, 100.0)]})),
            ]),
        );
        let copy = copy_of(&before);
        assert!(array(&copy, "/actions").is_empty());
        assert_eq!(array(&copy, "/video/obscure").len(), 1);
        assert_eq!(text(&copy, "/video/obscure/0/shape"), "rect");
        assert!(covers(&before, &copy) > 0);
    }
}

#[test]
fn a_crop_an_action_changes_moves_the_region_and_the_copy_covers_both_places() {
    for curve in ["linear", "smooth"] {
        let before = project(
            json!({"obscure": [region(0.0, 0.0)]}),
            json!([
                action(
                    11,
                    1,
                    2,
                    curve,
                    json!({"crop": {"l": 500, "t": 0, "r": 0, "b": 200}})
                ),
                action(
                    12,
                    3,
                    3,
                    curve,
                    json!({"crop": {"l": 0, "r": 300},
                                               "obscure": [region(120.0, 60.0)]})
                ),
            ]),
        );
        assert!(covers(&before, &copy_of(&before)) > 0);
    }
}

#[test]
fn the_softest_edge_a_region_ever_has_is_covered_too() {
    let mut soft = region(40.0, 0.0);
    soft["feather"] = json!(200.0);
    soft["width"] = json!(300.0);
    let mut square = region(0.0, 0.0);
    square["shape"] = json!("rect");
    let before = project(
        json!({"obscure": [region(0.0, 0.0)]}),
        json!([
            action(11, 1, 4, "ease_in", json!({"obscure": [soft]})),
            action(12, 6, 1, "linear", json!({"obscure": [square]})),
        ]),
    );
    let copy = copy_of(&before);
    assert_eq!(num(&copy, "/video/obscure/0/feather"), 10.0);
    assert!(covers(&before, &copy) > 0);
}

#[test]
fn a_region_that_fades_in_is_at_its_strongest_all_through_the_copy() {
    let mut off = region(60.0, 60.0);
    off["amount"] = json!(0.0);
    let before = project(
        json!({"obscure": [off]}),
        json!([action(
            11,
            2,
            1,
            "linear",
            json!({"obscure": [region(60.0, 60.0)]})
        )]),
    );
    let copy = copy_of(&before);
    // Its place never changes, so its shape is the person's.
    assert_eq!(copy["video"]["obscure"], json!([region(60.0, 60.0)]));
    assert!(covers(&before, &copy) > 0);
}

#[test]
fn a_blur_that_becomes_a_pixelation_and_a_region_only_an_action_has_are_hidden() {
    let mut blur = region(0.0, 0.0);
    blur["kind"] = json!("blur");
    let before = project(
        json!({"obscure": [blur]}),
        json!([action(
            11,
            2,
            1,
            "linear",
            json!({"obscure": [region(0.0, 0.0), region(300.0, -200.0)]})
        )]),
    );
    let copy = copy_of(&before);
    assert_eq!(array(&copy, "/video/obscure").len(), 2);
    assert_eq!(text(&copy, "/video/obscure/0/kind"), "pixelate");
    assert!(covers(&before, &copy) > 0);
}

#[test]
fn a_blur_grown_beside_a_pixelated_region_pixelates() {
    // The shader draws one kind at a pixel, and a full blur wins over a
    // pixelation at 0.7: grown over it as a blur, it would show it.
    let (mut lighter, mut blur) = (region(0.0, 0.0), region(-300.0, 0.0));
    lighter["amount"] = json!(0.7);
    blur["kind"] = json!("blur");
    let mut moved = blur.clone();
    moved["x"] = json!(300.0);
    let actions = json!([action(
        11,
        1,
        2,
        "linear",
        json!({"obscure": [lighter, moved]})
    )]);
    let before = project(json!({"obscure": [lighter, blur]}), actions);
    let copy = copy_of(&before);
    assert_eq!(copy["video"]["obscure"][0], lighter);
    assert_eq!(text(&copy, "/video/obscure/1/kind"), "pixelate");
    // One that only fades in, over it, would win there too.
    let mut faint = lighter.clone();
    faint["kind"] = json!("blur");
    faint["amount"] = json!(0.0);
    let mut full = faint.clone();
    full["amount"] = json!(1.0);
    let actions = json!([action(
        11,
        1,
        2,
        "linear",
        json!({"obscure": [lighter, full]})
    )]);
    let copy = copy_of(&project(json!({"obscure": [lighter, faint]}), actions));
    assert_eq!(text(&copy, "/video/obscure/1/kind"), "pixelate");
    // A blur nothing animates stays as the clip in front has it.
    let actions = json!([action(11, 1, 2, "linear", json!({"scale": 2.0}))]);
    let copy = copy_of(&project(json!({"obscure": [lighter, blur]}), actions));
    assert_eq!(text(&copy, "/video/obscure/1/kind"), "blur");
    // Alone, a blur that moves stays a blur.
    let actions = json!([action(11, 1, 2, "linear", json!({"obscure": [moved]}))]);
    let copy = copy_of(&project(json!({"obscure": [blur]}), actions));
    assert_eq!(text(&copy, "/video/obscure/0/kind"), "blur");
}
