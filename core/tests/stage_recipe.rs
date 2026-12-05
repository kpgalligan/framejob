//! The recipe's 3D levels (spec §7.3, §11 ST-4, ST-7, ST-14), through the
//! FFI.
//!
//! Pinned: a neutral stage (the lens alone moved included) and no stage give
//! the same recipe text, and framing alone leaves neutral; the filmed layer
//! is placed on its own container at opacity 1, `normal`, unclipped and
//! uncut, with `stage: [id]`, while its level takes the flat layer's
//! opacity, blend and matte cut, with no transition and no dissolve
//! outside it (`dissolves` 0); `surface` is 2 below framing 0.75; a clip
//! on a matte track is drawn flat; a filmed cut-out clip is no subject and a
//! filmed behind clip is not cut; ids are dense in layer order, back to
//! front; and a frame with no level has no `stages` key.

mod common;

use serde_json::{json, Value};

use common::{array, int, num, Handle};

const SEC: i64 = 600_000;
const EPS: f64 = 1e-9;

fn media() -> Value {
    json!([{ "id": 5, "path": "/fixtures/camera.mov", "kind": "video",
             "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
             "has_video": true, "has_audio": true },
           { "id": 7, "path": "/fixtures/screen.mov", "kind": "video",
             "duration": 600 * SEC, "width": 1920, "height": 1080, "fps": [30, 1],
             "has_video": true, "has_audio": true }])
}

/// Clip `id` of media `media` on `track` over 0–4 s, `video` its group.
fn clip(id: u32, media: u32, track: u32, video: Value) -> Value {
    json!({ "id": id, "track": track, "start": 0, "duration": 4 * SEC,
            "source": { "kind": "media", "media": media, "in": 0 },
            "video": video, "audio": {} })
}

/// Tracks 2, 3 and 4, back to front, and `clips`.
fn project(clips: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": media(),
        "tracks": [{ "id": 2, "name": "Track 1" }, { "id": 3, "name": "Track 2" },
                   { "id": 4, "name": "Track 3" }],
        "clips": clips,
        "next_id": 100
    }))
}

fn layer(recipe: &Value, clip: i64) -> Value {
    array(recipe, "/layers")
        .iter()
        .find(|layer| int(layer, "/clip") == clip)
        .unwrap_or_else(|| panic!("no layer of clip {clip}: {recipe}"))
        .clone()
}

#[test]
fn a_neutral_stage_publishes_what_3d_off_does() {
    let placed = json!({ "x": 40, "y": -20, "scale": 0.8, "opacity": 0.7 });
    let off = project(json!([clip(11, 5, 2, placed.clone())]));
    for stage in [json!({}), json!({ "lens": 135 })] {
        let mut video = placed.clone();
        video["stage"] = stage.clone();
        let on = project(json!([clip(11, 5, 2, video)]));
        for t in [0, SEC, 3 * SEC] {
            assert_eq!(on.recipe_text(t), off.recipe_text(t), "{stage} at {t}");
        }
    }
    let text = off.recipe_text(SEC);
    assert!(text.contains("\"stage\":null"), "{text}");
    assert!(!text.contains("\"stages\""), "{text}");
    // Framing alone leaves neutral.
    let framed = project(json!([clip(
        11,
        5,
        2,
        json!({ "stage": { "framing": 0.9 } })
    )]));
    assert_eq!(array(&framed.recipe(SEC), "/stages").len(), 1);
}

#[test]
fn the_filmed_layer_is_drawn_on_its_card_and_the_level_composites_it() {
    let video = json!({ "x": 40, "y": -20, "scale": 0.8, "rotation": 5, "opacity": 0.5,
                        "blend": "multiply", "stage": { "tilt": 20 } });
    let filmed = project(json!([clip(11, 5, 2, video.clone())]));
    let mut flat_video = video.clone();
    flat_video
        .as_object_mut()
        .expect("an object")
        .remove("stage");
    let flat = project(json!([clip(11, 5, 2, flat_video)]));
    let recipe = filmed.recipe(SEC);
    let on_card = layer(&recipe, 11);
    let drawn = layer(&flat.recipe(SEC), 11);
    for key in ["x", "y", "scale", "rotation"] {
        assert_eq!(on_card[key], drawn[key], "{key}");
    }
    assert_eq!(on_card["opacity"], json!(1.0));
    assert_eq!(on_card["blend"], json!("normal"));
    assert_eq!(on_card["clip_rect"], Value::Null);
    assert_eq!(on_card["matte"], Value::Null);
    assert_eq!(on_card["stage"], json!([0]));
    // Every other key is the flat layer's.
    let mut rest = on_card.as_object().expect("an object").clone();
    let mut flat_rest = drawn.as_object().expect("an object").clone();
    for key in ["opacity", "blend", "stage"] {
        rest.remove(key);
        flat_rest.remove(key);
    }
    assert_eq!(rest, flat_rest);

    let level = &array(&recipe, "/stages")[0];
    assert_eq!(level["id"], json!(0));
    assert_eq!(level["clip"], json!(11));
    assert_eq!(level["level"], json!(0));
    assert_eq!(level["size"], json!([1920.0, 1080.0]));
    assert_eq!(level["frame"], Value::Null);
    assert!((num(level, "/opacity") - 0.5).abs() < EPS, "{level}");
    assert_eq!(level["blend"], json!("multiply"));
    assert_eq!(level["transition"], Value::Null);
    assert_eq!(level["dissolves"], json!(0));
    assert_eq!(level["matte"], json!([]));
    assert_eq!(level["surface"], json!(1));
    let keys: Vec<&String> = level.as_object().expect("an object").keys().collect();
    assert_eq!(
        keys,
        [
            "id",
            "clip",
            "level",
            "size",
            "frame",
            "opacity",
            "blend",
            "transition",
            "dissolves",
            "matte",
            "surface",
            "card",
            "focal",
            "aperture",
            "dof",
            "cameras",
            "outline",
            "look"
        ]
    );
    let text = filmed.recipe_text(SEC);
    assert!(
        text.find("\"mattes\"").expect("mattes") < text.find("\"stages\"").expect("stages"),
        "{text}"
    );
}

#[test]
fn the_surface_doubles_below_three_quarters_framing() {
    for (framing, surface) in [(0.5, 2), (0.749, 2), (0.75, 1), (2.0, 1)] {
        let handle = project(json!([clip(
            11,
            5,
            2,
            json!({ "stage": { "framing": framing } })
        )]));
        let recipe = handle.recipe(SEC);
        assert_eq!(
            array(&recipe, "/stages")[0]["surface"],
            json!(surface),
            "{framing}"
        );
    }
}

#[test]
fn a_matte_cut_goes_to_the_level_and_a_matte_layer_is_drawn_flat() {
    // Clip 11 filmed on track 2, cut by clip 12 on matte track 3.
    let handle = project(json!([
        clip(11, 5, 2, json!({ "stage": { "turn": 30 } })),
        clip(12, 7, 3, json!({}))
    ]))
    .apply(&json!({ "op": "set_track", "track": 3, "matte": "alpha" }));
    let recipe = handle.recipe(SEC);
    let level = &array(&recipe, "/stages")[0];
    assert_eq!(level["matte"], json!([0]));
    assert_eq!(layer(&recipe, 11)["matte"], Value::Null);
    assert_eq!(layer(&recipe, 12)["matte"], json!({ "into": 0, "cut": [] }));

    // The matte's own clip filmed: drawn flat, no level.
    let matte_filmed = project(json!([
        clip(11, 5, 2, json!({})),
        clip(12, 7, 3, json!({ "stage": { "turn": 30 } }))
    ]))
    .apply(&json!({ "op": "set_track", "track": 3, "matte": "alpha" }));
    let recipe = matte_filmed.recipe(SEC);
    assert!(recipe.get("stages").is_none(), "{recipe}");
    assert_eq!(layer(&recipe, 12)["stage"], Value::Null);
}

#[test]
fn a_filmed_clip_is_neither_a_subject_nor_cut_by_one() {
    // A filmed cut-out camera behind a title: no subject copy.
    let subject_filmed = project(json!([
        clip(11, 5, 2, json!({ "cutout": {}, "stage": { "tilt": 10 } })),
        clip(12, 7, 3, json!({ "behind_subject": true }))
    ]));
    let recipe = subject_filmed.recipe(SEC);
    assert_eq!(array(&recipe, "/layers").len(), 2, "{recipe}");
    assert_eq!(layer(&recipe, 12)["matte"], Value::Null);
    // The same camera flat makes its copy, so the rule is what stopped it.
    let flat = project(json!([
        clip(11, 5, 2, json!({ "cutout": {} })),
        clip(12, 7, 3, json!({ "behind_subject": true }))
    ]));
    assert_eq!(array(&flat.recipe(SEC), "/layers").len(), 3);
    // A hand-written filmed behind clip is not cut either.
    let behind_filmed = project(json!([
        clip(11, 5, 2, json!({ "cutout": {} })),
        clip(
            12,
            7,
            3,
            json!({ "behind_subject": true, "stage": { "tilt": 10 } })
        )
    ]));
    let recipe = behind_filmed.recipe(SEC);
    assert_eq!(array(&recipe, "/layers").len(), 2, "{recipe}");
}

#[test]
fn ids_are_dense_back_to_front() {
    let handle = project(json!([
        clip(11, 5, 2, json!({ "stage": { "tilt": 10 } })),
        clip(12, 7, 3, json!({})),
        clip(13, 7, 4, json!({ "stage": { "roll": 10 } }))
    ]));
    let recipe = handle.recipe(SEC);
    assert_eq!(layer(&recipe, 11)["stage"], json!([0]));
    assert_eq!(layer(&recipe, 12)["stage"], Value::Null);
    assert_eq!(layer(&recipe, 13)["stage"], json!([1]));
    let stages = array(&recipe, "/stages");
    assert_eq!(stages.len(), 2);
    assert_eq!(
        (stages[0]["id"].clone(), stages[0]["clip"].clone()),
        (json!(0), json!(11))
    );
    assert_eq!(
        (stages[1]["id"].clone(), stages[1]["clip"].clone()),
        (json!(1), json!(13))
    );
}
