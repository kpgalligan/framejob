//! Transitions with a clip filmed in 3D (spec §7.3, §11 ST-14 and ST-7 as
//! amended at ST3), through the FFI.
//!
//! Pinned, each against the rule applied on paper to the project the test
//! writes: a cross dissolve or zoom with a clip filmed off neutral is routed
//! whichever of its two clips is filmed, and a neutral stage keeps the
//! unrouted pair and the recipe's text; a push on a filmed clip is its
//! level's transition, not its layer's, and a push on a filmed nest reaches
//! no inner layer; a level's `dissolves` counts the routed dissolves outside
//! it and not one inside it; and a level in a transition or a dissolve is
//! forced `normal`.

mod common;

use serde_json::{json, Value};

use common::{array, Handle};

const SEC: i64 = 600_000;
/// Half way through the overlap below, 1 s – 1.5 s.
const MID: i64 = SEC + SEC / 4;

fn track(id: u32) -> Value {
    json!({ "id": id, "name": format!("Track {id}") })
}

/// Text clip `id` on `on` over `[start, start + duration)` with `video`.
fn text(id: u32, on: u32, start: i64, duration: i64, video: Value) -> Value {
    json!({ "id": id, "track": on, "start": start, "duration": duration,
            "source": { "kind": "text" }, "video": video, "text": { "content": "A" } })
}

/// `clip` with a linear `kind` transition in.
fn into(mut clip: Value, kind: &str) -> Value {
    clip["transition_in"] = json!({ "kind": kind, "curve": "linear" });
    clip
}

fn project(tracks: Value, clips: Value, nests: Value) -> Handle {
    Handle::from_value(&json!({
        "canvas": { "width": 1920, "height": 1080, "fps": [30, 1] },
        "media": [], "tracks": tracks, "clips": clips, "nests": nests, "next_id": 200
    }))
}

/// Text 60 (0 – 1.5 s, `out`) then text 70 (1 s – 2 s, `video_in`) on
/// track 2, `kind` between them.
fn pair(kind: &str, video_out: Value, video_in: Value) -> Handle {
    project(
        json!([track(2)]),
        json!([
            text(60, 2, 0, SEC + SEC / 2, video_out),
            into(text(70, 2, SEC, SEC, video_in), kind)
        ]),
        json!([]),
    )
}

fn layer(recipe: &Value, clip: u64) -> Value {
    array(recipe, "/layers")
        .iter()
        .find(|layer| layer["clip"] == json!(clip))
        .unwrap_or_else(|| panic!("no layer of clip {clip}: {recipe}"))
        .clone()
}

fn level(recipe: &Value) -> Value {
    array(recipe, "/stages")
        .first()
        .unwrap_or_else(|| panic!("no level: {recipe}"))
        .clone()
}

#[test]
fn a_dissolve_with_a_filmed_clip_is_routed_whichever_clip_is_filmed() {
    let filmed = json!({ "blend": "multiply", "stage": { "tilt": 20 } });
    for kind in ["cross_dissolve", "zoom"] {
        for (out, incoming, level_clip) in [
            (json!({}), filmed.clone(), 70),
            (filmed.clone(), json!({}), 60),
        ] {
            let recipe = pair(kind, out, incoming).recipe(MID);
            for clip in [60, 70] {
                let drawn = layer(&recipe, clip);
                assert_eq!(drawn["transition"], Value::Null, "{kind}: {drawn}");
                assert_eq!(drawn["dissolve"][0]["id"], json!(0), "{kind}: {drawn}");
                assert_eq!(drawn["dissolve"][0]["kind"], json!(kind));
            }
            let entry = level(&recipe);
            assert_eq!(entry["clip"], json!(level_clip));
            assert_eq!(entry["transition"], Value::Null);
            assert_eq!(entry["dissolves"], json!(1), "{kind}: {entry}");
            assert_eq!(entry["blend"], json!("normal"));
        }
    }
}

#[test]
fn a_neutral_stage_keeps_the_unrouted_pair_and_its_text() {
    let plain = pair("cross_dissolve", json!({}), json!({}));
    let neutral = pair("cross_dissolve", json!({}), json!({ "stage": {} }));
    assert_eq!(neutral.recipe_text(MID), plain.recipe_text(MID));
    let recipe = neutral.recipe(MID);
    assert_eq!(layer(&recipe, 70)["dissolve"], Value::Null);
    assert_eq!(
        layer(&recipe, 70)["transition"]["kind"],
        json!("cross_dissolve")
    );
}

#[test]
fn a_push_on_a_filmed_clip_is_its_level_s() {
    let recipe = pair(
        "push_left",
        json!({}),
        json!({ "blend": "multiply", "stage": { "tilt": 20 } }),
    )
    .recipe(MID);
    let filmed = layer(&recipe, 70);
    assert_eq!(filmed["transition"], Value::Null, "{filmed}");
    assert_eq!(filmed["dissolve"], Value::Null);
    let entry = level(&recipe);
    assert_eq!(
        entry["transition"],
        json!({ "kind": "push_left", "progress": 0.5, "role": "in", "partner": 60 })
    );
    assert_eq!(entry["dissolves"], json!(0));
    assert_eq!(entry["blend"], json!("normal"));
    // The flat partner keeps its own half.
    assert_eq!(
        layer(&recipe, 60)["transition"],
        json!({ "kind": "push_left", "progress": 0.5, "role": "out", "partner": 70 })
    );
    // With no transition the level keeps the clip's blend.
    let still = pair(
        "push_left",
        json!({}),
        json!({ "blend": "multiply", "stage": { "tilt": 20 } }),
    )
    .recipe(SEC + SEC * 3 / 4);
    assert_eq!(level(&still)["blend"], json!("multiply"));
}

/// Nest 40 (text 61 on track 50, `inner` its transition in from text 62).
fn nest_of(inner: Option<&str>) -> Value {
    let mut clips = vec![text(61, 50, 0, 4 * SEC, json!({}))];
    if let Some(kind) = inner {
        clips = vec![
            text(61, 50, 0, SEC / 2, json!({})),
            into(text(62, 50, SEC / 10, SEC, json!({})), kind),
        ];
    }
    json!({ "id": 40, "name": "Nest 40", "width": 1920, "height": 1080,
            "tracks": [track(50)], "clips": clips })
}

/// Text 130 (0 – 1.5 s) then the filmed nest clip 30 (1 s – 4 s, `outer` its
/// transition in) on track 2.
fn filmed_nest(outer: &str, inner: Option<&str>) -> Handle {
    let nest_clip = json!({ "id": 30, "track": 2, "start": SEC, "duration": 3 * SEC,
                            "source": { "kind": "nest", "project": 40 },
                            "video": { "stage": { "tilt": 20 } } });
    project(
        json!([track(2)]),
        json!([
            text(130, 2, 0, SEC + SEC / 2, json!({})),
            into(nest_clip, outer)
        ]),
        json!([nest_of(inner)]),
    )
}

#[test]
fn a_push_on_a_filmed_nest_reaches_no_inner_layer() {
    let recipe = filmed_nest("push_left", None).recipe(MID);
    let inner = layer(&recipe, 61);
    assert_eq!(inner["stage"], json!([0]));
    assert_eq!(inner["transition"], Value::Null, "{inner}");
    let entry = level(&recipe);
    assert_eq!(entry["clip"], json!(30));
    assert_eq!(entry["transition"]["kind"], json!("push_left"));
    assert_eq!(entry["transition"]["role"], json!("in"));
}

#[test]
fn dissolves_counts_the_dissolves_outside_the_level_only() {
    // Outside: the nest clip dissolves in from text 130; inside, at nest
    // time 0.25 s, text 62 dissolves in from text 61.
    let both = filmed_nest("cross_dissolve", Some("cross_dissolve")).recipe(MID);
    for clip in [61, 62] {
        let inner = layer(&both, clip);
        assert_eq!(inner["stage"], json!([0]));
        assert_eq!(array(&inner, "/dissolve").len(), 2, "{inner}");
    }
    assert_eq!(level(&both)["dissolves"], json!(1));
    assert_eq!(level(&both)["blend"], json!("normal"));
    // Inside only: the outer cut is a push, so nothing is mixed outside.
    let inside = filmed_nest("push_left", Some("cross_dissolve")).recipe(MID);
    assert_eq!(array(&layer(&inside, 61), "/dissolve").len(), 1);
    assert_eq!(level(&inside)["dissolves"], json!(0));
    assert_eq!(level(&inside)["transition"]["kind"], json!("push_left"));
}
