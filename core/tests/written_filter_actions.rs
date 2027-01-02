//! Black-box tests for a written filter at an action's end and between two (spec §11 WF-18, WF-19):
//! what `set_action_end` checks and completes, #886's two refusals, and how each type of setting
//! moves, a setting named as one of the evaluator's own keys included. The oracles are the curves'
//! formulas worked here. Driven through the C FFI exactly as `ReelCore.swift` drives it.

mod common;

use common::{array, at, num, Handle, Outcome};
use framejob_core::RC_FORMAT_VERSION;
use serde_json::{json, Value};

const SEC: i64 = 600_000;

/// Media clip 3 with `video` and `actions`, adjustment clip 5 and nest clip 6, each with an action.
fn project(video: Value, actions: Value) -> Handle {
    let action =
        |id: u32| json!([{"id": id, "start": 0, "duration": SEC, "curve": "linear", "end": {}}]);
    let clip = |id: u32, track: u32, source: Value, video: Value, actions: Value| {
        json!({"id": id, "track": track, "start": 0, "duration": 8 * SEC, "source": source,
               "video": video, "actions": actions})
    };
    let media = json!({"kind": "media", "media": 1, "in": 0});
    Handle::from_value(&json!({
        "version": RC_FORMAT_VERSION,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1],
                   "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [{"id": 1, "path": "/fixtures/camera.mov", "kind": "video",
                   "duration": 60 * SEC, "width": 1920, "height": 1080,
                   "fps": [30, 1], "has_video": true, "has_audio": true}],
        "tracks": [{"id": 20, "name": "1"}, {"id": 22, "name": "3"}, {"id": 23, "name": "4"}],
        "nests": [{"id": 30, "name": "Nest", "width": 1920, "height": 1080,
                   "tracks": [{"id": 31, "name": "1"}],
                   "clips": [clip(32, 31, media.clone(), json!({}), json!([]))]}],
        "clips": [clip(3, 20, media, video, actions),
                  clip(5, 22, json!({"kind": "adjustment"}), json!({}), action(51)),
                  clip(6, 23, json!({"kind": "nest", "project": 30}), json!({}), action(61))],
        "next_id": 100
    }))
}

fn act(id: u32, start: i64, curve: &str, filters: Value) -> Value {
    json!({"id": id, "start": start, "duration": SEC, "curve": curve,
           "end": {"video": {"filters": filters}}})
}

fn empty(id: u32, curve: &str) -> Value {
    json!({"id": id, "start": 0, "duration": SEC, "curve": curve, "end": {}})
}

fn entry(filter: &str, settings: Value) -> Value {
    json!({"kind": "custom", "filter": filter, "settings": settings})
}

fn number(name: &str) -> Value {
    json!({"name": name, "type": "number", "min": 0, "max": 1, "default": 0})
}

fn end(clip: u32, action: u32, filters: Value, declared: Option<Value>) -> Value {
    let mut op = json!({"op": "set_action_end", "clip": clip, "action": action,
                        "patch": {"video": {"filters": filters}}});
    if let Some(declared) = declared {
        op["filters"] = declared;
    }
    op
}

/// Clip 3's evaluated filters at clip time `t`.
fn filters(project: &Handle, t: i64) -> Value {
    let state = project.clip_state(3, t).expect("a state");
    at(&state, "/video/filters").clone()
}

fn close(got: f64, want: f64) {
    assert!((got - want).abs() < 1e-9, "{got} for {want}");
}

#[test]
fn a_ramp_sent_in_whole_numbers_moves_between_them() {
    let declared = json!({"glow": [number("amount")]});
    let mut set = json!({"op": "set_video", "clips": [3],
                         "patch": {"filters": [entry("glow", json!({"amount": 0}))]}});
    set["filters"] = declared.clone();
    let project = project(json!({}), json!([empty(40, "linear")]))
        .apply(&set)
        .apply(&end(
            3,
            40,
            json!([entry("glow", json!({"amount": 1}))]),
            Some(declared),
        ));
    close(num(&filters(&project, SEC / 2), "/0/settings/amount"), 0.5);
    let text: String = project.to_json().split_whitespace().collect();
    assert_eq!(text.matches(r#""settings":{"amount":0.0}"#).count(), 1);
    assert_eq!(text.matches(r#""settings":{"amount":1.0}"#).count(), 1);
}

#[test]
fn every_type_moves_as_its_own_kind() {
    let from = json!({"amount": 0.2, "turn": 350.0, "flip": false, "mode": "soft",
                      "tint": [1.0, 0.0, 0.0, 1.0]});
    let to = json!({"amount": 0.8, "turn": 10.0, "flip": true, "mode": "hard",
                    "tint": [0.0, 0.0, 1.0, 0.5]});
    let project = project(
        json!({"filters": [entry("paint", from)], "shadow": {"color": [1.0, 0.0, 0.0, 1.0]}}),
        json!([{"id": 40, "start": 0, "duration": SEC, "curve": "linear", "end": {"video": {
            "filters": [entry("paint", to.clone())],
            "shadow": {"color": [0.0, 0.0, 1.0, 0.5]}}}}]),
    );
    let middle = filters(&project, SEC / 2);
    close(num(&middle, "/0/settings/amount"), 0.5);
    // The number it is, never the short way round.
    close(num(&middle, "/0/settings/turn"), 180.0);
    assert_eq!(at(&middle, "/0/settings/flip"), &json!(false));
    assert_eq!(at(&middle, "/0/settings/mode"), &json!("soft"));
    // A colour as the shadow's own between the same two (G-43).
    let state = project.clip_state(3, SEC / 2).expect("a state");
    let tint = at(&middle, "/0/settings/tint");
    assert_eq!(tint, at(&state, "/video/shadow/color"));
    assert!(
        (num(tint, "/0") - 0.5).abs() > 0.01,
        "not a plain mix: {tint}"
    );
    assert_eq!(filters(&project, SEC), json!([entry("paint", to)]));
}

#[test]
fn a_colour_that_does_not_move_stays_exact() {
    let tint = json!([0.1, 0.2, 0.3, 1.0]);
    let project = project(
        json!({"filters": [entry("paint", json!({"a": 0.0, "tint": tint}))]}),
        json!([act(
            40,
            0,
            "linear",
            json!([entry("paint", json!({"a": 1.0, "tint": tint}))])
        )]),
    );
    assert_eq!(at(&filters(&project, SEC / 3), "/0/settings/tint"), &tint);
}

#[test]
fn another_filter_switches_at_the_end_and_its_neighbour_still_moves() {
    let project = project(
        json!({"filters": [entry("glow", json!({"amount": 0.0})), {"kind": "sepia", "amount": 0.0}]}),
        json!([act(
            40,
            0,
            "linear",
            json!([entry("haze", json!({"amount": 1.0})),
                                           {"kind": "sepia", "amount": 1.0}])
        )]),
    );
    let middle = filters(&project, SEC / 2);
    assert_eq!(at(&middle, "/0"), &entry("glow", json!({"amount": 0.0})));
    close(num(&middle, "/1/amount"), 0.5);
    assert_eq!(at(&filters(&project, SEC), "/0/filter"), &json!("haze"));
}

#[test]
fn a_setting_named_kind_or_media_holds_nothing_but_itself() {
    for curve in ["linear", "smooth"] {
        let project = project(
            json!({"filters": [entry("glow", json!({"kind": "soft", "amount": 0.0}))]}),
            json!([act(
                40,
                0,
                curve,
                json!([entry("glow", json!({"kind": "hard", "amount": 1.0}))])
            )]),
        );
        let middle = filters(&project, SEC / 2);
        close(num(&middle, "/0/settings/amount"), 0.5);
        assert_eq!(at(&middle, "/0/settings/kind"), &json!("soft"), "{curve}");
        assert_eq!(
            at(&filters(&project, SEC), "/0/settings/kind"),
            &json!("hard")
        );
    }
    let project = project(
        json!({"filters": [entry("glow", json!({"media": 0.0}))]}),
        json!([act(
            40,
            0,
            "linear",
            json!([entry("glow", json!({"media": 1.0}))])
        )]),
    );
    close(num(&filters(&project, SEC / 4), "/0/settings/media"), 0.25);
}

#[test]
fn a_smooth_chain_passes_through_a_key_whatever_a_choice_there_is_called() {
    // 0 → 0.5 → 1 in two equal steps: both slopes agree, so the PCHIP tangent at the middle key is
    // the slope itself, h·m = 0.5, and the first half is 0.5·(3u² − 2u³) + 0.5·(u³ − u²).
    let held =
        |kind: &str, amount: f64| json!([entry("glow", json!({"kind": kind, "amount": amount}))]);
    let project = project(
        json!({"filters": held("soft", 0.0)}),
        json!([
            act(40, 0, "smooth", held("hard", 0.5)),
            act(41, SEC, "smooth", held("soft", 1.0))
        ]),
    );
    for k in 1..4 {
        let u = k as f64 / 4.0;
        let (u2, u3) = (u * u, u * u * u);
        let want = 0.5 * (3.0 * u2 - 2.0 * u3) + 0.5 * (u3 - u2);
        close(
            num(&filters(&project, SEC * k / 4), "/0/settings/amount"),
            want,
        );
    }
}

#[test]
fn an_end_is_checked_and_completed_against_the_declaration() {
    let declared = json!({"glow": [number("amount"), number("level")]});
    let project = project(json!({}), json!([empty(40, "linear")]));
    let said = |filters: Value| project.errors(&end(3, 40, filters, Some(declared.clone())));
    assert_eq!(
        said(json!([entry("glow", json!({"amont": 1}))])),
        "unknown key \"video.filters[0].settings.amont\" in an action end patch"
    );
    assert_eq!(
        said(json!([entry("glow", json!({"amount": true}))])),
        "bad value at \"video.filters[0].settings.amount\" in an action end patch: expected a number, \
         not true"
    );
    assert_eq!(
        said(json!([entry("glow", json!({"amount": 2}))])),
        "video.filters[0].settings.amount must be between 0 and 1, not 2"
    );
    assert_eq!(
        said(json!([{"kind": "custom"}])),
        "missing key \"video.filters[0].filter\" in an action end patch"
    );
    assert_eq!(
        said(json!([entry("haze", json!({}))])),
        "video.filters[0] names the filter \"haze\", whose settings did not come with the op"
    );
    let landed = project.apply(&end(
        3,
        40,
        json!([entry("glow", json!({"level": 1}))]),
        Some(declared),
    ));
    assert_eq!(
        at(&landed.value(), "/clips/0/actions/0/end/video/filters"),
        &json!([entry("glow", json!({"amount": 0.0, "level": 1.0}))])
    );
}

#[test]
fn an_undeclared_end_passes_when_the_end_or_the_clip_holds_it() {
    let base = entry("glow", json!({"amount": 1.0}));
    let stored = entry("haze", json!({"amount": 0}));
    let project = project(
        json!({"filters": [base]}),
        json!([act(40, 0, "linear", json!([stored]))]),
    );
    // Both spelled as Swift sends them; the end holds `haze`, the clip `glow`.
    let sent = json!([
        entry("haze", json!({"amount": 0})),
        entry("glow", json!({"amount": 1}))
    ]);
    let landed = project.apply(&end(3, 40, sent, None));
    let ends = at(&landed.value(), "/clips/0/actions/0/end/video/filters").clone();
    assert_eq!(ends, json!([entry("haze", json!({"amount": 0.0})), base]));
    assert!(matches!(
        landed.try_apply(&end(3, 40, ends, None)),
        Ok(Outcome::Identity)
    ));
    assert_eq!(
        landed.errors(&end(
            3,
            40,
            json!([entry("glow", json!({"amount": 0.5}))]),
            None
        )),
        "video.filters[0] names the filter \"glow\", whose settings did not come with the op"
    );
}

#[test]
fn an_end_keeps_a_stored_entry_though_its_filter_lost_a_setting() {
    // WF-23 (d), at an end: one kept from the stored end, one from the clip's own list.
    let old = |filter: &str, amount: f64| entry(filter, json!({"old": 7.0, "amount": amount}));
    let sepia = json!({"kind": "sepia", "amount": 0.5});
    let project = project(
        json!({"filters": [old("glow", 0.25)]}),
        json!([act(40, 0, "linear", json!([old("haze", 0.5)]))]),
    );
    let declared = json!({"glow": [number("amount")], "haze": [number("amount")]});
    let sent = json!([old("haze", 0.5), old("glow", 0.25), sepia]);
    let edited = project.apply(&end(3, 40, sent.clone(), Some(declared.clone())));
    let value = edited.value();
    assert_eq!(
        at(&value, "/clips/0/actions/0/end/video/filters").to_string(),
        sent.to_string()
    );
    let changed = json!([old("haze", 0.75)]);
    assert_eq!(
        edited.errors(&end(3, 40, changed, Some(declared))),
        "unknown key \"video.filters[0].settings.old\" in an action end patch"
    );
}

#[test]
fn an_ends_fifth_filter_and_a_strength_out_of_range_are_refused() {
    let project = project(json!({}), json!([empty(40, "linear")]));
    let sepia = |amount: f64| json!({"kind": "sepia", "amount": amount});
    assert_eq!(
        project.errors(&end(3, 40, json!(vec![sepia(1.0); 5]), None)),
        "video.filters must hold at most 4 filters, not 5"
    );
    assert_eq!(
        project.errors(&end(3, 40, json!([sepia(1.0), sepia(1.5)]), None)),
        "video.filters[1].amount must be between 0 and 1, not 1.5"
    );
    project.apply(&end(3, 40, json!(vec![sepia(1.0); 4]), None));
    // Taking the list out of the end asks nothing.
    let held = project.apply(&end(3, 40, json!([sepia(1.0)]), None));
    held.apply(&end(3, 40, Value::Null, None));
}

#[test]
fn a_project_saved_with_such_an_end_opens_and_plays_as_it_did() {
    let over = json!([{"kind": "blur", "amount": 7.0}, {"kind": "sharpen", "amount": 1.0},
                      {"kind": "sepia", "amount": 1.0}, {"kind": "noir", "amount": 1.0},
                      {"kind": "invert", "amount": 1.0}]);
    let project = project(json!({}), json!([act(40, 0, "linear", over.clone())]));
    assert_eq!(
        at(&project.value(), "/clips/0/actions/0/end/video/filters"),
        &over
    );
    let ended = filters(&project, SEC);
    assert_eq!(array(&ended, "").len(), 4);
    assert_eq!(at(&ended, "/0"), &json!({"kind": "blur", "amount": 1.0}));
    // An edit of that end which names no filter keeps them.
    let edited = project.apply(&json!({"op": "set_action_end", "clip": 3, "action": 40,
                                       "patch": {"video": {"opacity": 0.5}}}));
    assert_eq!(
        at(&edited.value(), "/clips/0/actions/0/end/video/filters"),
        &over
    );
}

#[test]
fn an_adjustment_clips_and_a_nest_clips_end_take_none() {
    let declared = json!({"glow": [number("amount")]});
    let project = project(json!({}), json!([]));
    let one = json!([entry("glow", json!({}))]);
    assert_eq!(
        project.errors(&end(5, 51, one.clone(), Some(declared.clone()))),
        "clip 5 is an adjustment clip and cannot take the glow filter"
    );
    assert_eq!(
        project.errors(&end(6, 61, one.clone(), Some(declared))),
        "clip 6 shows a nest and cannot take a filter; put it on the clips inside"
    );
    // One a file put there is dropped as it is evaluated, as a blur is.
    let mut file = project.value();
    file["clips"][1]["actions"][0]["end"] =
        json!({"video": {"filters": [one[0], {"kind": "noir", "amount": 1.0}]}});
    let state = Handle::from_value(&file)
        .clip_state(5, SEC)
        .expect("a state");
    assert_eq!(
        at(&state, "/video/filters"),
        &json!([{"kind": "noir", "amount": 1.0}])
    );
}
