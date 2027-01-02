//! Black-box tests for a written filter on a clip (spec §11 WF-16, WF-17, WF-19): `set_video` with the
//! `filters` the app fills, what an entry is checked against and stored as, what passes with no
//! declaration, the clips that take none, `paste`, and what the recipe and a file make of one.
//! Driven through the C FFI exactly as `ReelCore.swift` drives it.

mod common;

use common::{array, at, Handle, Outcome};
use framejob_core::RC_FORMAT_VERSION;
use serde_json::{json, Value};

const SEC: i64 = 600_000;

/// A project whose media clip 3 has `video`; 4 is a text clip, 5 an adjustment clip and 6 a nest clip.
fn project(video: Value) -> Handle {
    let clip = |id: u32, track: u32, source: Value, video: Value| {
        json!({"id": id, "track": track, "start": 0, "duration": 4 * SEC, "source": source,
               "video": video})
    };
    Handle::from_value(&json!({
        "version": RC_FORMAT_VERSION,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1],
                   "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [{"id": 1, "path": "/fixtures/camera.mov", "kind": "video",
                   "duration": 60 * SEC, "width": 1920, "height": 1080,
                   "fps": [30, 1], "has_video": true, "has_audio": true}],
        "tracks": [{"id": 20, "name": "1"}, {"id": 21, "name": "2"}, {"id": 22, "name": "3"},
                   {"id": 23, "name": "4"}],
        "nests": [{"id": 30, "name": "Nest", "width": 1920, "height": 1080,
                   "tracks": [{"id": 31, "name": "1"}],
                   "clips": [clip(32, 31, json!({"kind": "media", "media": 1, "in": 0}), json!({}))]}],
        "clips": [clip(3, 20, json!({"kind": "media", "media": 1, "in": 0}), video),
                  clip(4, 21, json!({"kind": "text"}), json!({})),
                  clip(5, 22, json!({"kind": "adjustment"}), json!({})),
                  clip(6, 23, json!({"kind": "nest", "project": 30}), json!({}))],
        "next_id": 100
    }))
}

/// What the app sends for a filter with one setting of each type, in `rc_filter_describe`'s shape
/// with its numbers as Swift's JSON writer spells them.
fn declared() -> Value {
    json!({"paint": [
        {"name": "amount", "label": "Amount", "help": null, "type": "number", "min": 0, "max": 1,
         "default": 1, "options": null, "offset": 0},
        {"name": "turn", "label": "Turn", "help": null, "type": "angle", "min": 0, "max": 360,
         "default": 45, "options": null, "offset": 4},
        {"name": "flip", "label": "Flip", "help": "Mirrored", "type": "switch", "min": null,
         "max": null, "default": true, "options": null, "offset": 8},
        {"name": "mode", "label": "Mode", "help": null, "type": "choice", "min": null, "max": null,
         "default": "soft", "options": ["soft", "hard"], "offset": 12},
        {"name": "tint", "label": "Tint", "help": null, "type": "color", "min": null, "max": null,
         "default": "#ff0033", "options": null, "offset": 16}]})
}

fn custom(settings: Value) -> Value {
    json!({"kind": "custom", "filter": "paint", "settings": settings})
}

fn set(clip: u32, filters: Value) -> Value {
    json!({"op": "set_video", "clips": [clip], "patch": {"filters": filters}})
}

fn set_declared(clip: u32, filters: Value) -> Value {
    let mut op = set(clip, filters);
    op["filters"] = declared();
    op
}

/// Clip 3's entry 0 in the TEXT of the saved project, whitespace taken out: the keys' order and
/// each number's spelling, which a parsed value hides.
fn written(project: &Handle) -> String {
    let text: String = project
        .to_json()
        .chars()
        .filter(|c| !c.is_whitespace())
        .collect();
    let from = text.find(r#"{"kind":"custom""#).expect("an entry");
    let to = text[from..].find("}}").expect("its end") + from + 2;
    text[from..to].to_string()
}

fn whole() -> Value {
    json!({"amount": 0.5, "turn": 90.0, "flip": false, "mode": "hard", "tint": [0.1, 0.2, 0.3, 1.0]})
}

#[test]
fn a_declared_entry_is_stored_whole_in_the_declared_order() {
    let named =
        project(json!({})).apply(&set_declared(3, json!([custom(json!({"mode": "hard"}))])));
    assert_eq!(
        written(&named),
        r#"{"kind":"custom","filter":"paint","settings":{"amount":1.0,"turn":45.0,"flip":true,"mode":"hard","tint":[1.0,0.0,0.2,1.0]}}"#
    );
    // Any order in, the declared one out; and no settings at all is every default.
    let shuffled = json!({"tint": [0.1, 0.2, 0.3, 1], "flip": false, "turn": 90, "amount": 0.5,
                          "mode": "hard"});
    let all = project(json!({})).apply(&set_declared(3, json!([custom(shuffled)])));
    assert_eq!(
        written(&all),
        r#"{"kind":"custom","filter":"paint","settings":{"amount":0.5,"turn":90.0,"flip":false,"mode":"hard","tint":[0.1,0.2,0.3,1.0]}}"#
    );
    let bare = json!([{"kind": "custom", "filter": "paint"}]);
    let defaults = project(json!({})).apply(&set_declared(3, bare));
    assert_eq!(
        at(&defaults.value(), "/clips/0/video/filters/0/settings/turn"),
        &json!(45.0)
    );
}

#[test]
fn a_setting_sent_as_a_whole_number_is_written_as_a_float() {
    let sent = project(json!({})).apply(&set_declared(3, json!([custom(json!({"amount": 1}))])));
    assert!(
        written(&sent).contains(r#""amount":1.0,"#),
        "{}",
        written(&sent)
    );
}

#[test]
fn a_stored_entry_sent_back_undeclared_is_an_identity_however_it_is_spelled() {
    let mut settings = whole();
    settings["amount"] = json!(1.0);
    let stored = project(json!({"filters": [custom(settings)]}));
    let respelled = json!({"tint": [0.1, 0.2, 0.3, 1], "amount": 1, "turn": 90, "flip": false,
                           "mode": "hard"});
    let answer = stored.try_apply(&set(3, json!([custom(respelled.clone())])));
    assert!(matches!(answer, Ok(Outcome::Identity)), "{answer:?}");
    // Beside an edit of another filter, the stored entry keeps its own key order.
    let before = written(&stored);
    let beside = stored.apply(&set(
        3,
        json!([custom(respelled), {"kind": "sepia", "amount": 0.5}]),
    ));
    assert_eq!(written(&beside), before);
    // And an edit that names no filter asks nothing of it.
    let faded = stored.apply(&json!({"op": "set_video", "clips": [3], "patch": {"opacity": 0.5}}));
    assert_eq!(written(&faded), before);
}

#[test]
fn a_stored_entry_is_kept_though_its_filter_lost_a_setting() {
    // WF-23 (d): declared or not, what is sent back unchanged is not checked again.
    let mut settings = whole();
    settings["old"] = json!(7.0);
    let stored = project(json!({"filters": [custom(settings.clone())]}));
    let before = written(&stored);
    let sepia = json!({"kind": "sepia", "amount": 0.5});
    let beside = stored.apply(&set_declared(
        3,
        json!([custom(settings.clone()), sepia.clone()]),
    ));
    assert_eq!(written(&beside), before);
    settings["amount"] = json!(0.25);
    assert_eq!(
        beside.errors(&set_declared(3, json!([custom(settings), sepia]))),
        "unknown key \"filters[0].settings.old\" in a video patch"
    );
}

#[test]
fn an_entry_with_no_declaration_is_refused_unless_the_clip_holds_it() {
    let message =
        "video.filters[1] names the filter \"paint\", whose settings did not come with the op";
    let sepia = json!({"kind": "sepia", "amount": 1.0});
    assert_eq!(
        project(json!({})).errors(&set(3, json!([sepia, custom(whole())]))),
        message
    );
    let stored = project(json!({"filters": [custom(whole())]}));
    let mut other = whole();
    other["amount"] = json!(0.25);
    assert_eq!(
        stored.errors(&set(3, json!([sepia, custom(other)]))),
        message
    );
    // Another filter's declaration is no help.
    let mut op = set(3, json!([sepia, custom(json!({}))]));
    op["filters"] = json!({"grain": []});
    assert_eq!(project(json!({})).errors(&op), message);
}

#[test]
fn the_two_shapes_do_not_mix() {
    let clip = project(json!({}));
    let said = |entry: Value| clip.errors(&set_declared(3, json!([entry])));
    assert_eq!(
        said(json!({"kind": "custom", "settings": {}})),
        "missing key \"filters[0].filter\" in a video patch"
    );
    assert_eq!(
        said(json!({"kind": "custom", "filter": "paint", "amount": 0.5})),
        "unknown key \"filters[0].amount\" in a video patch"
    );
    assert_eq!(
        said(json!({"kind": "blur", "amount": 0.5, "filter": "paint"})),
        "unknown key \"filters[0].filter\" in a video patch"
    );
    assert_eq!(
        said(json!({"kind": "blur", "amount": 0.5, "settings": {}})),
        "unknown key \"filters[0].settings\" in a video patch"
    );
    assert_eq!(
        said(json!({"kind": "blur"})),
        "missing key \"filters[0].amount\" in a video patch"
    );
    assert_eq!(
        said(json!({"kind": "custom", "filter": 5})),
        "bad value at \"filters[0].filter\" in a video patch: expected a string, not 5"
    );
    assert_eq!(
        said(json!({"kind": "custom", "filter": "paint", "settings": [1]})),
        "bad value at \"filters[0].settings\" in a video patch: expected an object, not [1]"
    );
}

#[test]
fn each_setting_is_checked_by_name_kind_and_range() {
    // A value of the wrong kind is named as it was read: a number spelled as a float (WF-16 (d)).
    let clip = project(json!({}));
    for (settings, message) in [
        (
            json!({"amont": 1.0}),
            "unknown key \"filters[0].settings.amont\" in a video patch",
        ),
        (
            json!({"amount": "lots"}),
            "bad value at \"filters[0].settings.amount\" in a video patch: expected a number, not \"lots\"",
        ),
        (
            json!({"amount": null}),
            "bad value at \"filters[0].settings.amount\" in a video patch: expected a number, not null",
        ),
        (
            json!({"flip": 1}),
            "bad value at \"filters[0].settings.flip\" in a video patch: expected true or false, not 1.0",
        ),
        (
            json!({"mode": 0}),
            "bad value at \"filters[0].settings.mode\" in a video patch: expected a string, not 0.0",
        ),
        (
            json!({"tint": [1, 0, 0]}),
            "bad value at \"filters[0].settings.tint\" in a video patch: expected a list of 4 numbers, not [1.0,0.0,0.0]",
        ),
        (
            json!({"amount": 1.5}),
            "video.filters[0].settings.amount must be between 0 and 1, not 1.5",
        ),
        (
            json!({"turn": -1}),
            "video.filters[0].settings.turn must be between 0 and 360, not -1",
        ),
        (
            json!({"mode": "x"}),
            "video.filters[0].settings.mode must be one of soft, hard, not \"x\"",
        ),
        (
            json!({"tint": [1, 0, 0, 2]}),
            "video.filters[0].settings.tint must be between 0 and 1, not 2",
        ),
    ] {
        assert_eq!(clip.errors(&set_declared(3, json!([custom(settings)]))), message);
    }
    let five = vec![custom(json!({})); 5];
    assert_eq!(
        clip.errors(&set_declared(3, json!(five))),
        "video.filters must hold at most 4 filters, not 5"
    );
    assert_eq!(
        array(
            &clip.apply(&set_declared(3, json!(five[..4]))).value(),
            "/clips/0/video/filters"
        )
        .len(),
        4
    );
}

#[test]
fn a_declaration_the_core_cannot_read_is_refused_by_its_path() {
    let clip = project(json!({}));
    let number = |key: &str, value: Value| {
        let mut entry =
            json!({"name": "amount", "type": "number", "min": 0, "max": 1, "default": 0});
        entry[key] = value;
        json!({"paint": [entry]})
    };
    let thirteen: Vec<Value> = (0..13)
        .map(|i| json!({"name": format!("s{i}"), "type": "switch", "default": false}))
        .collect();
    for (filters, message) in [
        (json!([]), "filters must be a json object, not []"),
        (
            json!({"Paint": []}),
            "filters key \"Paint\" is not a filter name (lowercase letters, digits and -, starting \
             with a letter or a digit, at most 63 characters)",
        ),
        (json!({"paint": {}}), "filters.paint must be a list of settings, not {}"),
        (
            json!({"paint": thirteen}),
            "filters.paint must hold at most 12 settings, not 13",
        ),
        (
            number("name", json!("2x")),
            "filters.paint[0].name must be a setting's name, not \"2x\"",
        ),
        (
            number("type", json!("slider")),
            "filters.paint[0].type must be one of number, angle, switch, choice, color, not \"slider\"",
        ),
        (number("max", json!(null)), "filters.paint[0].max must be a number, not null"),
        (
            number("default", json!(2)),
            "filters.paint[0].default must be between 0 and 1, not 2",
        ),
        (
            json!({"paint": [{"name": "a", "type": "switch", "default": 1}]}),
            "filters.paint[0].default must be true or false, not 1",
        ),
        (
            json!({"paint": [{"name": "a", "type": "choice", "options": [], "default": "b"}]}),
            "filters.paint[0].options must be 1 to 16 names, not []",
        ),
        (
            json!({"paint": [{"name": "a", "type": "choice", "options": ["c", "d"], "default": "b"}]}),
            "filters.paint[0].default must be one of c, d, not \"b\"",
        ),
        (
            json!({"paint": [{"name": "a", "type": "color", "default": "red"}]}),
            "filters.paint[0].default must be a color written #rrggbb or #rrggbbaa, not \"red\"",
        ),
        (
            json!({"paint": [{"name": "a", "type": "switch", "default": true},
                             {"name": "a", "type": "switch", "default": true}]}),
            "filters.paint[1].name \"a\" is listed twice",
        ),
    ] {
        let mut op = set(3, json!([]));
        op["filters"] = filters;
        assert_eq!(clip.errors(&op), message);
    }
    // One nobody names is read too, and harmless when it reads.
    let mut op = set(3, json!([{"kind": "noir", "amount": 1.0}]));
    op["filters"] = declared();
    clip.apply(&op);
}

#[test]
fn an_adjustment_clip_and_a_nest_clip_take_none() {
    let clips = project(json!({}));
    let adjustment = "clip 5 is an adjustment clip and cannot take the paint filter";
    let nest = "clip 6 shows a nest and cannot take a filter; put it on the clips inside";
    let entry = json!([custom(json!({}))]);
    assert_eq!(clips.errors(&set_declared(5, entry.clone())), adjustment);
    assert_eq!(clips.errors(&set_declared(6, entry.clone())), nest);
    clips.apply(&set_declared(4, entry.clone()));
    // The seven keep their own rules there (GR-6, #877).
    clips.apply(&set(5, json!([{"kind": "sepia", "amount": 1.0}])));
    clips.apply(&set(6, json!([{"kind": "blur", "amount": 1.0}])));
    // Inside the nest it lands.
    let mut inside = set_declared(32, entry);
    inside["scope"] = json!(30);
    clips.apply(&inside);
    // Pasted attributes meet the same two, with no declaration to read.
    let source = project(json!({"filters": [custom(whole())]}));
    let payload = json!({"clips": [at(&source.value(), "/clips/0")],
                         "media": at(&source.value(), "/media")});
    let paste = |clip: u32| json!({"op": "paste_attributes", "clips": [clip], "payload": payload, "groups": ["video"]});
    assert_eq!(clips.errors(&paste(5)), adjustment);
    assert_eq!(clips.errors(&paste(6)), nest);
    let landed = clips.apply(&paste(3));
    assert_eq!(
        at(&landed.value(), "/clips/0/video/filters/0"),
        &custom(whole())
    );
}

#[test]
fn a_pasted_entry_is_checked_for_shape_alone() {
    let source = project(json!({"filters": [custom(whole())]})).value();
    let paste = |settings: Value| {
        let mut clip = at(&source, "/clips/0").clone();
        clip["video"]["filters"] = json!([custom(settings)]);
        json!({"op": "paste", "at": 10 * SEC,
               "payload": {"clips": [clip], "media": at(&source, "/media")}})
    };
    let landed = project(json!({})).apply(&paste(json!({"anything": 7})));
    let clips = landed.value();
    let pasted = array(&clips, "/clips").last().expect("a clip");
    assert_eq!(
        pasted["video"]["filters"],
        json!([custom(json!({"anything": 7.0}))])
    );
    for (settings, message) in [
        (
            json!({"a": null}),
            "pasted clip 3: video.filters[0].settings.a must be a number, true or false, a choice of 1 \
             to 64 characters or a color's four numbers, not null",
        ),
        (
            json!({"a": [0, 0, 0, 3]}),
            "pasted clip 3: video.filters[0].settings.a must be between 0 and 1, not 3",
        ),
        (
            json!({"a-b": 1}),
            "pasted clip 3: video.filters[0].settings key \"a-b\" is not a setting name (a letter, \
             then letters, digits and _, at most 32 characters)",
        ),
    ] {
        assert_eq!(project(json!({})).errors(&paste(settings)), message);
    }
}

#[test]
fn a_layer_carries_it_in_its_place() {
    let sepia = json!({"kind": "sepia", "amount": 0.5});
    let noir = json!({"kind": "noir", "amount": 0.25});
    let with = project(json!({"filters": [sepia, custom(whole()), noir]}));
    let recipe = with.recipe(SEC);
    let layer = at(&recipe, "/layers/0");
    assert_eq!(at(layer, "/clip"), &json!(3));
    assert_eq!(
        at(layer, "/filters"),
        &json!([sepia, custom(whole()), noir])
    );
    assert!(at(layer, "/filter_frame").is_object());
    // And so does the inspector's read.
    let state = with.clip_state(3, SEC).expect("a state");
    assert_eq!(at(&state, "/video/filters/1"), &custom(whole()));
}
