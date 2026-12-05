//! A nest clip filmed in 3D (spec §7.3, §11 ST-7 and ST-14 as amended at
//! ST3), through the FFI.
//!
//! Pinned, each against arithmetic written in this file: every layer of one
//! filmed nest clip is one level, and two clips of one nest are two; the
//! inner layers are placed on the card through the nest clip's own
//! transform with their own opacity, the nest's opacity on the level alone;
//! a level inside a level is placed in the outer card (`frame` there, its
//! `outline` null) and its layers in its own card; a nest on a matte track
//! is drawn flat; a matte cut is split between the level and an inner layer,
//! an inner matte's group names the card it is drawn in and its member is
//! placed on it; a level first reached through a matte member is read from a
//! layer drawn on the card; and a subject cuts only a behind layer on its
//! own card.

mod common;

use serde_json::{json, Value};

use common::{array, num, Handle};

const SEC: i64 = 600_000;
const EPS: f64 = 1e-9;

fn track(id: u32) -> Value {
    json!({ "id": id, "name": format!("Track {id}") })
}

fn matte_track(id: u32) -> Value {
    json!({ "id": id, "name": format!("Track {id}"), "matte": "alpha" })
}

/// Text clip `id` on `on` over `[start, start + duration)` with `video`.
fn text(id: u32, on: u32, start: i64, duration: i64, video: Value) -> Value {
    json!({ "id": id, "track": on, "start": start, "duration": duration,
            "source": { "kind": "text" }, "video": video, "text": { "content": "A" } })
}

/// Nest clip `id` on `on` over 0–4 s showing nest `shows`, with `video`.
/// Ids share one space (media 5, tracks 2, 3 and 50…, nests 40 and 90).
fn nest_clip(id: u32, on: u32, shows: u32, video: Value) -> Value {
    json!({ "id": id, "track": on, "start": 0, "duration": 4 * SEC,
            "source": { "kind": "nest", "project": shows }, "video": video })
}

fn nest(id: u32, size: (u32, u32), tracks: Value, clips: Value) -> Value {
    json!({ "id": id, "name": format!("Nest {id}"), "width": size.0, "height": size.1,
            "tracks": tracks, "clips": clips })
}

fn project(tracks: Value, clips: Value, nests: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": [{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
                    "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
                    "has_video": true, "has_audio": true }],
        "tracks": tracks, "clips": clips, "nests": nests, "next_id": 200
    }))
}

/// Nest 40, 1280 × 720: text 61 (x 100, y 50, opacity 0.8) on track 50
/// under text 71 (x −200, opacity 0.6) on track 60.
fn two_texts() -> Value {
    nest(
        40,
        (1280, 720),
        json!([track(50), track(60)]),
        json!([
            text(
                61,
                50,
                0,
                4 * SEC,
                json!({ "x": 100, "y": 50, "opacity": 0.8 })
            ),
            text(71, 60, 0, 4 * SEC, json!({ "x": -200, "opacity": 0.6 }))
        ]),
    )
}

/// The nest clip's transform: x 300, y −100, scale 0.5, rotation 10,
/// opacity 0.5, and `stage` when given.
fn placed(stage: Option<Value>) -> Value {
    let mut video = json!({ "x": 300, "y": -100, "scale": 0.5, "rotation": 10,
                            "opacity": 0.5 });
    if let Some(stage) = stage {
        video["stage"] = stage;
    }
    video
}

/// `(x, y)` turned `degrees` clockwise on a y-down canvas.
fn turned(x: f64, y: f64, degrees: f64) -> (f64, f64) {
    let (sin, cos) = degrees.to_radians().sin_cos();
    (cos * x - sin * y, sin * x + cos * y)
}

/// The layers of `clip`, in order (a nest's clip can show twice).
fn layers_of(recipe: &Value, clip: u64) -> Vec<Value> {
    array(recipe, "/layers")
        .iter()
        .filter(|layer| layer["clip"] == json!(clip))
        .cloned()
        .collect()
}

fn layer(recipe: &Value, clip: u64) -> Value {
    layers_of(recipe, clip)
        .into_iter()
        .next()
        .unwrap_or_else(|| panic!("no layer of clip {clip}: {recipe}"))
}

fn close(value: &Value, pointer: &str, expected: f64) {
    let got = num(value, pointer);
    assert!(
        (got - expected).abs() < 1e-6,
        "{pointer}: {got} against {expected} in {value}"
    );
}

#[test]
fn a_filmed_nest_is_one_level_and_its_layers_are_on_the_card() {
    let tracks = json!([track(2)]);
    let filmed = project(
        tracks.clone(),
        json!([nest_clip(30, 2, 40, placed(Some(json!({ "tilt": 20 }))))]),
        json!([two_texts()]),
    );
    let flat = project(
        tracks,
        json!([nest_clip(30, 2, 40, placed(None))]),
        json!([two_texts()]),
    );
    let recipe = filmed.recipe(SEC);
    let stages = array(&recipe, "/stages");
    assert_eq!(stages.len(), 1, "{recipe}");
    let level = &stages[0];
    assert_eq!(level["clip"], json!(30));
    assert_eq!(level["level"], json!(0));
    assert_eq!(level["size"], json!([1920.0, 1080.0]));
    assert_eq!(level["frame"], Value::Null);
    assert!((num(level, "/opacity") - 0.5).abs() < EPS, "{level}");
    assert_eq!(level["blend"], json!("normal"));
    assert_eq!(level["matte"], json!([]));
    assert_eq!(level["dissolves"], json!(0));
    assert!(level["outline"].is_array(), "{level}");

    // On the card: the nest clip's own transform folded, the card being
    // the canvas the nest clip sits in, and each layer's own opacity only.
    let flat_recipe = flat.recipe(SEC);
    for (clip, x, y, opacity) in [(61, 100.0, 50.0, 0.8), (71, -200.0, 0.0, 0.6)] {
        let on_card = layer(&recipe, clip);
        assert_eq!(on_card["stage"], json!([0]), "{on_card}");
        let (dx, dy) = turned(x * 0.5, y * 0.5, 10.0);
        close(&on_card, "/x", 300.0 + dx);
        close(&on_card, "/y", -100.0 + dy);
        close(&on_card, "/scale", 0.5);
        close(&on_card, "/rotation", 10.0);
        close(&on_card, "/opacity", opacity);
        close(&on_card, "/clip_rect/x", 960.0 + 300.0);
        close(&on_card, "/clip_rect/y", 540.0 - 100.0);
        close(&on_card, "/clip_rect/w", 640.0);
        close(&on_card, "/clip_rect/h", 360.0);
        // Flat, the nest's opacity multiplies each layer.
        close(&layer(&flat_recipe, clip), "/opacity", opacity * 0.5);
        assert_eq!(layer(&flat_recipe, clip)["stage"], Value::Null);
    }
    assert!(flat_recipe.get("stages").is_none(), "{flat_recipe}");
}

#[test]
fn two_clips_of_one_nest_are_two_levels() {
    let handle = project(
        json!([track(2), track(3)]),
        json!([
            nest_clip(30, 2, 40, json!({ "stage": { "tilt": 20 } })),
            nest_clip(80, 3, 40, json!({ "stage": { "turn": 20 } }))
        ]),
        json!([two_texts()]),
    );
    let recipe = handle.recipe(SEC);
    let stages = array(&recipe, "/stages");
    assert_eq!(stages.len(), 2, "{recipe}");
    assert_eq!(
        (stages[0]["clip"].clone(), stages[1]["clip"].clone()),
        (json!(30), json!(80))
    );
    for clip in [61, 71] {
        let shown = layers_of(&recipe, clip);
        assert_eq!(shown.len(), 2);
        assert_eq!(shown[0]["stage"], json!([0]));
        assert_eq!(shown[1]["stage"], json!([1]));
    }
}

#[test]
fn a_level_inside_a_level_is_placed_in_the_outer_card() {
    // Nest 90 (1600 × 900) holds nest clip 100 showing nest 40, filmed
    // (roll 15) at x 50, y 20, scale 0.8, rotation 15, opacity 0.7; the
    // timeline's nest
    // clip 30 shows nest 90, filmed (tilt 20).
    let outer = nest(
        90,
        (1600, 900),
        json!([track(110)]),
        json!([nest_clip(
            100,
            110,
            40,
            json!({ "x": 50, "y": 20, "scale": 0.8, "rotation": 15, "opacity": 0.7,
                    "stage": { "roll": 15 } })
        )]),
    );
    let handle = project(
        json!([track(2)]),
        json!([nest_clip(30, 2, 90, placed(Some(json!({ "tilt": 20 }))))]),
        json!([two_texts(), outer]),
    );
    let recipe = handle.recipe(SEC);
    let stages = array(&recipe, "/stages");
    assert_eq!(stages.len(), 2, "{recipe}");
    let (outer, inner) = (&stages[0], &stages[1]);
    assert_eq!(outer["clip"], json!(30));
    assert_eq!(outer["frame"], Value::Null);
    assert!(outer["outline"].is_array());
    assert_eq!(inner["clip"], json!(100));
    assert_eq!(inner["level"], json!(1));
    assert_eq!(inner["size"], json!([1600.0, 900.0]));
    assert_eq!(inner["outline"], Value::Null);
    // `frame`: nest clip 30 entered at opacity 1 on the outer card, the
    // project's canvas.
    close(inner, "/frame/x", 300.0);
    close(inner, "/frame/y", -100.0);
    close(inner, "/frame/scale", 0.5);
    close(inner, "/frame/rotation", 10.0);
    close(inner, "/frame/clip_rect/x", 960.0 + 300.0);
    close(inner, "/frame/clip_rect/w", 800.0);
    close(inner, "/opacity", 0.7);

    // Text 61 on the inner card, nest 90's canvas: only nest clip 100's
    // transform, at the text's own opacity.
    let on_card = layer(&recipe, 61);
    assert_eq!(on_card["stage"], json!([0, 1]));
    let (dx, dy) = turned(100.0 * 0.8, 50.0 * 0.8, 15.0);
    close(&on_card, "/x", 50.0 + dx);
    close(&on_card, "/y", 20.0 + dy);
    close(&on_card, "/scale", 0.8);
    close(&on_card, "/rotation", 15.0);
    close(&on_card, "/opacity", 0.8);
    close(&on_card, "/clip_rect/x", 800.0 + 50.0);
    close(&on_card, "/clip_rect/y", 450.0 + 20.0);
    close(&on_card, "/clip_rect/w", 1280.0 * 0.8);
}

#[test]
fn a_nest_on_a_matte_track_is_drawn_flat() {
    let handle = project(
        json!([track(2), matte_track(3)]),
        json!([
            text(120, 2, 0, 4 * SEC, json!({})),
            nest_clip(30, 3, 40, json!({ "stage": { "tilt": 20 } }))
        ]),
        json!([two_texts()]),
    );
    let recipe = handle.recipe(SEC);
    assert!(recipe.get("stages").is_none(), "{recipe}");
    for clip in [61, 71] {
        let member = layer(&recipe, clip);
        assert_eq!(member["stage"], Value::Null);
        assert_eq!(member["matte"]["into"], json!(0));
    }
}

/// Nest 40 with text 61 on track 50 cut by text 71 on matte track 60.
fn matted_inside() -> Value {
    nest(
        40,
        (1280, 720),
        json!([track(50), matte_track(60)]),
        json!([
            text(61, 50, 0, 4 * SEC, json!({ "x": 100, "opacity": 0.8 })),
            text(71, 60, 0, 4 * SEC, json!({ "x": -40, "opacity": 0.6 }))
        ]),
    )
}

#[test]
fn a_cut_is_split_between_the_level_and_an_inner_layer() {
    // The filmed nest on track 2, cut by text 120 on matte track 3; inside
    // it, text 61 cut by text 71.
    let handle = project(
        json!([track(2), matte_track(3)]),
        json!([
            nest_clip(30, 2, 40, placed(Some(json!({ "tilt": 20 })))),
            text(120, 3, 0, 4 * SEC, json!({}))
        ]),
        json!([matted_inside()]),
    );
    let recipe = handle.recipe(SEC);
    // Group 0 is the inner matte (first seen, layer 61's innermost cut),
    // group 1 the timeline's.
    let level = &array(&recipe, "/stages")[0];
    assert_eq!(level["matte"], json!([1]), "{recipe}");
    let cut = layer(&recipe, 61);
    assert_eq!(cut["matte"], json!({ "into": null, "cut": [0] }));
    assert_eq!(cut["stage"], json!([0]));
    // The inner member: drawn flat into its group, placed on the card.
    let member = layer(&recipe, 71);
    assert_eq!(member["matte"], json!({ "into": 0, "cut": [] }));
    assert_eq!(member["stage"], Value::Null);
    let (dx, dy) = turned(-40.0 * 0.5, 0.0, 10.0);
    close(&member, "/x", 300.0 + dx);
    close(&member, "/y", -100.0 + dy);
    close(&member, "/opacity", 0.6);
    assert_eq!(layer(&recipe, 120)["stage"], Value::Null);
    // The inner group names the card it is drawn in, after `mode`; the
    // timeline's names none.
    assert_eq!(
        recipe["mattes"],
        json!([{ "group": 0, "mode": "alpha", "stage": [0] },
               { "group": 1, "mode": "alpha" }])
    );
    let entry: Vec<&String> = array(&recipe, "/mattes")[0]
        .as_object()
        .expect("an object")
        .keys()
        .collect();
    assert_eq!(entry, ["group", "mode", "stage"]);
}

#[test]
fn a_level_first_reached_by_a_matte_member_is_read_from_a_drawn_layer() {
    // Inside nest 40 the back-most covering layer, text 61, is on matte
    // track 50 (back-most, so it cuts nothing); text 71 is in front. The
    // filmed nest clip 30 (blend multiply, written by hand) dissolves in
    // from text 130 on track 2 and is cut by text 120 on timeline matte
    // track 3.
    let inside = nest(
        40,
        (1280, 720),
        json!([matte_track(50), track(60)]),
        json!([
            text(61, 50, 0, 4 * SEC, json!({})),
            text(71, 60, 0, 4 * SEC, json!({}))
        ]),
    );
    let mut filmed = nest_clip(
        30,
        2,
        40,
        json!({ "blend": "multiply", "stage": { "tilt": 20 } }),
    );
    filmed["start"] = json!(SEC);
    filmed["duration"] = json!(3 * SEC);
    filmed["transition_in"] = json!({ "kind": "cross_dissolve", "curve": "linear" });
    let handle = project(
        json!([track(2), matte_track(3)]),
        json!([
            text(130, 2, 0, SEC + SEC / 2, json!({})),
            filmed,
            text(120, 3, 0, 4 * SEC, json!({}))
        ]),
        json!([inside]),
    );
    let recipe = handle.recipe(SEC + SEC / 4);
    let member = layer(&recipe, 61);
    assert_eq!(member["stage"], Value::Null, "{recipe}");
    assert!(member["matte"]["into"].is_u64(), "{member}");
    let drawn = layer(&recipe, 71);
    assert_eq!(drawn["stage"], json!([0]));
    let outer_cut = layer(&recipe, 130)["matte"]["cut"].clone();
    let level = &array(&recipe, "/stages")[0];
    assert_eq!(level["clip"], json!(30));
    assert_eq!(level["matte"], outer_cut, "{recipe}");
    assert_eq!(level["dissolves"], json!(1));
    assert_eq!(level["blend"], json!("normal"));
    assert_eq!(drawn["dissolve"][0]["role"], json!("in"));
    assert_eq!(drawn["matte"], Value::Null);
}

#[test]
fn a_subject_cuts_only_a_behind_layer_on_its_own_card() {
    // Inside the filmed nest a cut-out camera (track 50) is behind text 71
    // (track 60); on the timeline, text 120 in front of the nest is behind
    // a subject too.
    let inside = nest(
        40,
        (1920, 1080),
        json!([track(50), track(60)]),
        json!([
            { "id": 61, "track": 50, "start": 0, "duration": 4 * SEC,
              "source": { "kind": "media", "media": 5, "in": 0 },
              "video": { "cutout": {} }, "audio": {} },
            text(71, 60, 0, 4 * SEC, json!({ "behind_subject": true }))
        ]),
    );
    let handle = project(
        json!([track(2), track(3)]),
        json!([
            nest_clip(30, 2, 40, json!({ "stage": { "tilt": 20 } })),
            text(120, 3, 0, 4 * SEC, json!({ "behind_subject": true }))
        ]),
        json!([inside]),
    );
    let recipe = handle.recipe(SEC);
    let layers = array(&recipe, "/layers");
    let copy = layers
        .iter()
        .find(|l| l["cutout"]["subject_copy"] == json!(true))
        .unwrap_or_else(|| panic!("no subject copy: {recipe}"));
    assert_eq!(copy["stage"], Value::Null);
    let group = copy["matte"]["into"].clone();
    assert_eq!(layer(&recipe, 71)["matte"]["cut"], json!([group]));
    assert_eq!(layer(&recipe, 120)["matte"], Value::Null, "{recipe}");
    assert_eq!(
        array(&recipe, "/mattes").last().cloned(),
        Some(json!({ "group": group, "mode": "alpha_inverted", "stage": [0] }))
    );
}
