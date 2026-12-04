//! Black-box tests for the `smooth` action curve (format version 44, spec
//! §11 ST-9), through the C FFI as `ReelCore.swift` drives it.
//!
//! Pinned here: a chain of abutting smooth actions is one monotone cubic
//! Hermite through its keys, PCHIP tangents inside and at rest at its two
//! ends, checked against this file's own PCHIP written in the h00/h10/h01/h11
//! basis; a gap ends the chain; a lone smooth action is `ease_in_out` on
//! every key, `clip_state` for `clip_state`; a peak key is never passed; a
//! linear or `ease_in` before-neighbour and a linear or `ease_out`
//! after-neighbour lend their own velocity at the shared key, any other
//! none; the transition door and the three Speed doors refuse `smooth`, and
//! a file holding one anyway eases as `ease_in_out`; a boolean, a string
//! and a list entry naming another kind switch at the end while an entry
//! naming the same kind takes the Hermite; what blends by one progress
//! number — a colour, the hue centre, a curve blend, a graphic colour —
//! rests at a chain's two ends and is linear inside it; a graphic number
//! prop takes the same Hermite; and a tick count stays a whole number.

mod common;

use serde_json::{json, Value};

use common::{at, num, Handle};

/// Ticks per second and per 30 fps frame (spec §5.1), written out.
const SEC: i64 = 600_000;
const FRAME: i64 = 20_000;

/// `set_action`'s, `set_action_end`'s and `add_speed_ramp`'s sentence.
const SPEED_REFUSAL: &str = "a Speed action eases by linear, ease_in, ease_out or ease_in_out: \
                             its rate map is solved in closed form";

/// `set_transition_style`'s sentence.
const TRANSITION_REFUSAL: &str =
    "smooth is an action's curve: a transition has no neighboring keys";

// ---- the oracle ----------------------------------------------------------------

/// The cubic Hermite from `a` to `b` over `h` ticks with tangents `m1`, `m2`
/// (per tick) at progress `u`, in the h00/h10/h01/h11 basis.
fn hermite(a: f64, b: f64, m1: f64, m2: f64, h: f64, u: f64) -> f64 {
    let (u2, u3) = (u * u, u * u * u);
    let h00 = 2.0 * u3 - 3.0 * u2 + 1.0;
    let h10 = u3 - 2.0 * u2 + u;
    let h01 = -2.0 * u3 + 3.0 * u2;
    let h11 = u3 - u2;
    h00 * a + h10 * h * m1 + h01 * b + h11 * h * m2
}

/// The PCHIP (Fritsch–Butland) tangent between two segments.
fn pchip(dl: f64, dr: f64, hl: f64, hr: f64) -> f64 {
    if dl * dr <= 0.0 {
        return 0.0;
    }
    let w1 = 2.0 * hr + hl;
    let w2 = hr + 2.0 * hl;
    (w1 + w2) / (w1 / dl + w2 / dr)
}

/// The chain through `keys` (clip time, value) at clip time `t`, inside it:
/// PCHIP tangents at the interior keys, 0 at the two ends.
fn chain(keys: &[(i64, f64)], t: i64) -> f64 {
    let n = keys.len();
    let slope = |k: usize| (keys[k + 1].1 - keys[k].1) / (keys[k + 1].0 - keys[k].0) as f64;
    let length = |k: usize| (keys[k + 1].0 - keys[k].0) as f64;
    let tangent = |k: usize| {
        if k == 0 || k == n - 1 {
            0.0
        } else {
            pchip(slope(k - 1), slope(k), length(k - 1), length(k))
        }
    };
    let k = (0..n - 1)
        .find(|&k| keys[k].0 <= t && t < keys[k + 1].0)
        .expect("t inside the chain");
    let h = length(k);
    let u = (t - keys[k].0) as f64 / h;
    hermite(keys[k].1, keys[k + 1].1, tangent(k), tangent(k + 1), h, u)
}

fn close(a: f64, b: f64, tolerance: f64) -> bool {
    (a - b).abs() <= tolerance
}

// ---- fixtures -------------------------------------------------------------------

fn act(id: u32, start: i64, duration: i64, curve: &str, end: Value) -> Value {
    json!({"id": id, "start": start, "duration": duration, "curve": curve, "end": end})
}

/// A project holding `clips` on track 2 (and, for a second clip, track 3).
fn project(clips: Value) -> Handle {
    Handle::from_value(&json!({
        "version": 40,
        "canvas": {"width": 1920, "height": 1080, "fps": [30, 1],
                   "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [{"id": 1, "path": "/fixtures/smooth.mov", "kind": "video",
                   "duration": 600 * SEC, "width": 1920, "height": 1080,
                   "fps": [30, 1], "has_video": true, "has_audio": true}],
        "tracks": [{"id": 2, "name": "Track 1"}, {"id": 3, "name": "Track 2"}],
        "clips": clips,
        "next_id": 100
    }))
}

/// Text clip 11, ten seconds, white, carrying `actions`.
fn text_clip(actions: Value) -> Value {
    json!({"id": 11, "track": 2, "start": 0, "duration": 10 * SEC,
           "source": {"kind": "text"}, "video": {},
           "text": {"content": "Hi", "color": [1.0, 1.0, 1.0, 1.0]},
           "actions": actions})
}

fn text(actions: Value) -> Handle {
    project(json!([text_clip(actions)]))
}

/// Adjustment clip 11, ten seconds, with hue centre `center` and master
/// curve `master`, carrying `actions`.
fn adjustment(center: f64, master: Value, actions: Value) -> Handle {
    project(json!([
        {"id": 10, "track": 2, "start": 0, "duration": 10 * SEC,
         "source": {"kind": "shape"}, "video": {},
         "shape": {"kind": "rectangle", "width": 100, "height": 50}},
        {"id": 11, "track": 3, "start": 0, "duration": 10 * SEC,
         "source": {"kind": "adjustment"},
         "video": {"qualifier": {"hue": {"center": center, "width": 20.0, "softness": 0.0}},
                   "curves": {"master": master}},
         "actions": actions}
    ]))
}

/// Graphic clip 11, ten seconds, `size` 64 and `accent` black, carrying
/// `actions`.
fn graphic(actions: Value) -> Handle {
    project(json!([
        {"id": 11, "track": 2, "start": 0, "duration": 10 * SEC,
         "source": {"kind": "graphic"}, "video": {},
         "graphic": {"name": "lower-third", "width": 640, "height": 360,
                     "props": {"size": 64, "accent": "#000000"}},
         "actions": actions}
    ]))
}

fn state(handle: &Handle, t: i64) -> Value {
    handle.clip_state(11, t).expect("clip 11")
}

fn read(handle: &Handle, t: i64, pointer: &str) -> f64 {
    num(&state(handle, t), pointer)
}

/// `u` = 0.1 … 0.9 inside `[start, start + duration)`, as clip times.
fn nine(start: i64, duration: i64) -> Vec<i64> {
    (1..=9).map(|i| start + duration * i / 10).collect()
}

/// Every frame of `[from, to)`, and each frame plus 7 ticks.
fn frames(from: i64, to: i64) -> Vec<i64> {
    (from / FRAME..to / FRAME)
        .flat_map(|f| [f * FRAME, f * FRAME + 7])
        .filter(|&t| t < to)
        .collect()
}

/// Re-curves every action of `handle`'s clip 11 named in `ids`.
fn recurved(value: &Value, ids: &[u64], curve: &str) -> Handle {
    let mut value = value.clone();
    for clip in value["clips"].as_array_mut().expect("clips") {
        if clip["id"] != json!(11) {
            continue;
        }
        for action in clip["actions"].as_array_mut().expect("actions") {
            if ids.contains(&action["id"].as_u64().expect("an id")) {
                action["curve"] = json!(curve);
            }
        }
    }
    Handle::from_value(&value)
}

// ---- the chain -------------------------------------------------------------------

/// Three abutting smooth actions of unequal durations, then a fourth after a
/// gap, on `video.x` and `video.scale`.
fn four_keys() -> Handle {
    text(json!([
        act(
            21,
            0,
            SEC,
            "smooth",
            json!({"video": {"x": 100.0, "scale": 1.5}})
        ),
        act(
            22,
            SEC,
            5 * SEC / 2,
            "smooth",
            json!({"video": {"x": 400.0, "scale": 2.0}})
        ),
        act(
            23,
            7 * SEC / 2,
            3 * SEC / 2,
            "smooth",
            json!({"video": {"x": 450.0, "scale": 1.2}})
        ),
        act(
            24,
            6 * SEC,
            SEC,
            "smooth",
            json!({"video": {"x": 600.0, "scale": 1.0}})
        )
    ]))
}

const X_KEYS: [(i64, f64); 4] = [
    (0, 0.0),
    (SEC, 100.0),
    (7 * SEC / 2, 400.0),
    (5 * SEC, 450.0),
];
const SCALE_KEYS: [(i64, f64); 4] = [(0, 1.0), (SEC, 1.5), (7 * SEC / 2, 2.0), (5 * SEC, 1.2)];

#[test]
fn a_four_key_chain_matches_the_pchip_oracle() {
    let handle = four_keys();
    for (start, duration) in [(0, SEC), (SEC, 5 * SEC / 2), (7 * SEC / 2, 3 * SEC / 2)] {
        for t in nine(start, duration) {
            let x = read(&handle, t, "/video/x");
            assert!(
                close(x, chain(&X_KEYS, t), 1e-9),
                "x at {t}: {x} against {}",
                chain(&X_KEYS, t)
            );
            let scale = read(&handle, t, "/video/scale");
            let want = chain(&SCALE_KEYS, t);
            assert!(
                close(scale, want, 1e-9),
                "scale at {t}: {scale} against {want}"
            );
        }
    }
    // The keys themselves, exactly.
    for (t, x) in X_KEYS {
        assert_eq!(read(&handle, t, "/video/x"), x, "x at the key {t}");
    }
}

#[test]
fn a_gap_ends_the_chain() {
    let handle = four_keys();
    // The last action before the gap rests at its end, and the one after
    // the gap starts at rest: both are the chain oracle with a 0 tangent on
    // the gap's side, the second a lone ease_in_out.
    for t in nine(7 * SEC / 2, 3 * SEC / 2) {
        let x = read(&handle, t, "/video/x");
        assert!(close(x, chain(&X_KEYS, t), 1e-9), "x at {t}: {x}");
        let scale = read(&handle, t, "/video/scale");
        assert!(
            close(scale, chain(&SCALE_KEYS, t), 1e-9),
            "scale at {t}: {scale}"
        );
    }
    let lone_x = [(6 * SEC, 450.0), (7 * SEC, 600.0)];
    let lone_scale = [(6 * SEC, 1.2), (7 * SEC, 1.0)];
    for t in nine(6 * SEC, SEC) {
        let x = read(&handle, t, "/video/x");
        assert!(close(x, chain(&lone_x, t), 1e-9), "x at {t}: {x}");
        let scale = read(&handle, t, "/video/scale");
        assert!(
            close(scale, chain(&lone_scale, t), 1e-9),
            "scale at {t}: {scale}"
        );
    }
}

// ---- alone -----------------------------------------------------------------------

const FROM: [[f64; 2]; 3] = [[0.0, 0.0], [0.5, 0.3], [1.0, 1.0]];
const TO: [[f64; 2]; 5] = [
    [0.0, 0.0],
    [0.2, 0.35],
    [0.45, 0.5],
    [0.75, 0.9],
    [1.0, 1.0],
];

#[test]
fn a_lone_smooth_action_is_ease_in_out() {
    let lone_text = text(json!([
        act(
            21,
            SEC,
            2 * SEC,
            "smooth",
            json!({
                "video": {"x": 250.0, "scale": 1.8, "opacity": 0.4, "rotation": 30.0},
                "text": {"color": [1.0, 0.0, 0.0, 1.0]},
                "audio": {"fade_in": 30000, "volume": 0.5}
            })
        ),
        act(22, 4 * SEC, SEC, "linear", json!({"video": {"x": 0.0}}))
    ]));
    let lone_grade = adjustment(
        350.0,
        json!(FROM),
        json!([act(
            21,
            SEC,
            2 * SEC,
            "smooth",
            json!({
                "video": {"qualifier": {"hue": {"center": 10.0}}, "curves": {"master": TO}}
            })
        )]),
    );
    for handle in [lone_text, lone_grade] {
        let eased = recurved(&handle.value(), &[21], "ease_in_out");
        for t in frames(0, 6 * SEC) {
            assert_eq!(state(&handle, t), state(&eased, t), "at {t}");
        }
    }
}

// ---- the peak --------------------------------------------------------------------

#[test]
fn a_peak_is_held() {
    let peaks = [("smooth", "smooth"), ("linear", "smooth")];
    for (first, second) in peaks {
        let handle = text(json!([
            act(21, 0, SEC, first, json!({"video": {"x": 300.0}})),
            act(22, SEC, SEC, second, json!({"video": {"x": 100.0}}))
        ]));
        for t in frames(0, 2 * SEC) {
            let x = read(&handle, t, "/video/x");
            assert!(x <= 300.0 + 1e-9, "{first} then {second}: x {x} at {t}");
        }
    }
    // A steep linear before a shallow smooth: the smooth action never passes
    // its end key, nor drops below its start.
    let steep = text(json!([
        act(21, 0, SEC / 2, "linear", json!({"video": {"x": 300.0}})),
        act(
            22,
            SEC / 2,
            2 * SEC,
            "smooth",
            json!({"video": {"x": 330.0}})
        )
    ]));
    for t in frames(SEC / 2, 5 * SEC / 2) {
        let x = read(&steep, t, "/video/x");
        assert!((300.0 - 1e-9..=330.0 + 1e-9).contains(&x), "x {x} at {t}");
    }
}

// ---- other curves beside it -------------------------------------------------------

#[test]
fn a_non_smooth_neighbour_gives_its_own_velocity() {
    // The middle action 100 → 200 over a second; before 0 → 100, after
    // 200 → 300, each over a second: every slope is 100 a second.
    let d = 100.0 / SEC as f64;
    let cases: [(Option<&str>, Option<&str>, f64, f64); 7] = [
        (Some("linear"), None, d, 0.0),
        (Some("ease_in"), None, 2.0 * d, 0.0),
        (None, Some("linear"), 0.0, d),
        (None, Some("ease_out"), 0.0, 2.0 * d),
        (Some("ease_in_out"), Some("ease_in_out"), 0.0, 0.0),
        (Some("ease_out"), Some("ease_in"), 0.0, 0.0),
        (Some("linear"), Some("linear"), d, d),
    ];
    for (before, after, m1, m2) in cases {
        let mut actions = vec![act(22, SEC, SEC, "smooth", json!({"video": {"x": 200.0}}))];
        if let Some(curve) = before {
            actions.push(act(21, 0, SEC, curve, json!({"video": {"x": 100.0}})));
        }
        if let Some(curve) = after {
            actions.push(act(23, 2 * SEC, SEC, curve, json!({"video": {"x": 300.0}})));
        }
        let mut clip = text_clip(json!(actions));
        // With no action before, the clip starts where the middle one does.
        if before.is_none() {
            clip["video"] = json!({"x": 100.0});
        }
        let handle = project(json!([clip]));
        for t in nine(SEC, SEC) {
            let u = (t - SEC) as f64 / SEC as f64;
            let want = hermite(100.0, 200.0, m1, m2, SEC as f64, u);
            let x = read(&handle, t, "/video/x");
            assert!(
                close(x, want, 1e-9),
                "{before:?}/{after:?} at {t}: {x} against {want}"
            );
        }
    }
}

// ---- the doors -------------------------------------------------------------------

/// Two text clips on track 2 overlapping by a second, the second with a
/// wipe whose curve is `curve`.
fn transition(curve: &str) -> Handle {
    project(json!([
        {"id": 11, "track": 2, "start": 0, "duration": 3 * SEC,
         "source": {"kind": "text"}, "video": {}, "text": {"content": "A"}},
        {"id": 12, "track": 2, "start": 2 * SEC, "duration": 3 * SEC,
         "source": {"kind": "text"}, "video": {}, "text": {"content": "B"},
         "transition_in": {"kind": "wipe", "curve": curve}}
    ]))
}

#[test]
fn the_transition_door_refuses_smooth() {
    let handle = transition("linear");
    handle.refuses_with(
        &json!({"op": "set_transition_style", "clip": 12, "curve": "smooth"}),
        TRANSITION_REFUSAL,
    );
    // With the audio key beside it, still the curve's refusal.
    handle.refuses_with(
        &json!({"op": "set_transition_style", "clip": 12, "curve": "smooth", "audio": true}),
        TRANSITION_REFUSAL,
    );
    // The other four still apply.
    handle.apply(&json!({"op": "set_transition_style", "clip": 12, "curve": "ease_in_out"}));
    // A file holding one opens and eases as ease_in_out.
    let (smooth, eased) = (transition("smooth"), transition("ease_in_out"));
    for t in frames(2 * SEC, 3 * SEC) {
        assert_eq!(smooth.recipe(t), eased.recipe(t), "at {t}");
    }
}

/// Media clip 11 at 0, four seconds, from a ten-minute file, with `actions`.
fn media(actions: Value) -> Handle {
    project(json!([
        {"id": 11, "track": 2, "start": 0, "duration": 4 * SEC,
         "source": {"kind": "media", "media": 1, "in": 0}, "speed": 1.0,
         "video": {}, "actions": actions}
    ]))
}

#[test]
fn the_speed_doors_refuse_smooth() {
    // set_action re-curving a Speed action.
    let ramped = media(json!([act(21, SEC, SEC, "linear", json!({"speed": 2.0}))]));
    ramped.refuses_with(
        &json!({"op": "set_action", "clip": 11, "action": 21, "curve": "smooth"}),
        SPEED_REFUSAL,
    );
    ramped.apply(&json!({"op": "set_action", "clip": 11, "action": 21, "curve": "ease_out"}));
    // set_action_end writing a speed onto a smooth action.
    let smooth = media(json!([act(
        21,
        SEC,
        SEC,
        "smooth",
        json!({"video": {"x": 10.0}})
    )]));
    smooth.refuses_with(
        &json!({"op": "set_action_end", "clip": 11, "action": 21, "patch": {"speed": 2}}),
        SPEED_REFUSAL,
    );
    // add_speed_ramp along smooth.
    media(json!([])).refuses_with(
        &json!({"op": "add_speed_ramp", "clip": 11, "shape": "ramp_up", "rate": 2.0,
                "curve": "smooth"}),
        SPEED_REFUSAL,
    );
    // A hand-written smooth Speed action: a null takes its rate away, and
    // its source map is ease_in_out's.
    let written = media(json!([act(21, SEC, SEC, "smooth", json!({"speed": 2.0}))]));
    let cleared = written.apply(
        &json!({"op": "set_action_end", "clip": 11, "action": 21, "patch": {"speed": null}}),
    );
    assert_eq!(at(&cleared.value(), "/clips/0/actions/0/end"), &json!({}));
    let eased = recurved(&written.value(), &[21], "ease_in_out");
    assert_eq!(written.source_map(11), eased.source_map(11));
    assert!(written.source_map(11).is_some());
}

// ---- discrete values -------------------------------------------------------------

#[test]
fn discrete_values_switch_at_the_end() {
    let mut clip = text_clip(json!([
        act(
            21,
            0,
            SEC,
            "smooth",
            json!({"video": {"filters": [
            {"kind": "blur", "amount": 0.5}, {"kind": "sepia", "amount": 0.4}]}})
        ),
        act(
            22,
            SEC,
            SEC,
            "smooth",
            json!({
                "video": {"filters": [{"kind": "blur", "amount": 0.9}, {"kind": "noir", "amount": 0.8}]},
                "text": {"content": "Bye"},
                "audio": {"muted": true}
            })
        )
    ]));
    clip["video"] =
        json!({"filters": [{"kind": "blur", "amount": 0.1}, {"kind": "sepia", "amount": 0.2}]});
    let handle = project(json!([clip]));
    let blur = [(0, 0.1), (SEC, 0.5), (2 * SEC, 0.9)];
    for t in frames(SEC, 2 * SEC) {
        let s = state(&handle, t);
        assert_eq!(at(&s, "/text/content"), &json!("Hi"), "at {t}");
        assert_eq!(at(&s, "/audio/muted"), &json!(false), "at {t}");
        assert_eq!(
            at(&s, "/video/filters/1"),
            &json!({"kind": "sepia", "amount": 0.4}),
            "at {t}"
        );
        if t > SEC {
            let amount = num(&s, "/video/filters/0/amount");
            assert!(
                close(amount, chain(&blur, t), 1e-9),
                "blur at {t}: {amount}"
            );
        }
    }
    let ended = state(&handle, 2 * SEC);
    assert_eq!(at(&ended, "/text/content"), &json!("Bye"));
    assert_eq!(at(&ended, "/audio/muted"), &json!(true));
    assert_eq!(
        at(&ended, "/video/filters/1"),
        &json!({"kind": "noir", "amount": 0.8})
    );
    // In the first action the sepia's after-neighbour names another kind,
    // so its tangent there is 0: a plain ease_in_out 0.2 → 0.4.
    for t in nine(0, SEC) {
        let sepia = num(&state(&handle, t), "/video/filters/1/amount");
        let want = chain(&[(0, 0.2), (SEC, 0.4)], t);
        assert!(close(sepia, want, 1e-9), "sepia at {t}: {sepia}");
        let amount = num(&state(&handle, t), "/video/filters/0/amount");
        assert!(
            close(amount, chain(&blur, t), 1e-9),
            "blur at {t}: {amount}"
        );
    }
}

// ---- the one-progress blends ---------------------------------------------------------

/// An action of a chain: its id, its start, and its progress map.
type Step = (u64, i64, fn(f64) -> f64);

fn after_only(u: f64) -> f64 {
    2.0 * u * u - u * u * u
}

fn before_only(u: f64) -> f64 {
    u + u * u - u * u * u
}

fn smoothstep(u: f64) -> f64 {
    u * u * (3.0 - 2.0 * u)
}

/// For each action `(id, start)` of a one-second chain and its progress
/// map: the chain at `start + u` reads `pointer` as the chain with that
/// action linear reads it at `start + w(u)`, for u = ¼, ½, ¾ (every w is
/// then a whole number of ticks).
fn rests(handle: &Handle, pointer: &str, steps: &[Step]) {
    for &(id, start, w) in steps {
        let linear = recurved(&handle.value(), &[id], "linear");
        for quarter in 1..=3 {
            let u = quarter as f64 / 4.0;
            let t = start + SEC * quarter / 4;
            let tw = start + (w(u) * SEC as f64) as i64;
            assert_eq!(
                at(&state(handle, t), pointer),
                at(&state(&linear, tw), pointer),
                "action {id} at u {u}: {pointer}"
            );
        }
    }
}

#[test]
fn the_one_progress_blends_rest_at_a_chain_end() {
    let steps: [Step; 3] = [
        (21, 0, after_only),
        (22, SEC, |u| u),
        (23, 2 * SEC, before_only),
    ];
    // A colour.
    let colours = text(json!([
        act(
            21,
            0,
            SEC,
            "smooth",
            json!({"text": {"color": [1.0, 0.0, 0.0, 1.0]}, "video": {"x": 50.0}})
        ),
        act(
            22,
            SEC,
            SEC,
            "smooth",
            json!({"text": {"color": [0.0, 0.0, 1.0, 1.0]}, "video": {"x": 90.0}})
        ),
        act(
            23,
            2 * SEC,
            SEC,
            "smooth",
            json!({"text": {"color": [0.0, 1.0, 0.0, 0.5]}, "video": {"x": 100.0}})
        )
    ]));
    rests(&colours, "/text/color", &steps);
    // The middle action at every frame is the same action at linear.
    let linear = recurved(&colours.value(), &[22], "linear");
    for t in frames(SEC, 2 * SEC) {
        assert_eq!(
            at(&state(&colours, t), "/text/color"),
            at(&state(&linear, t), "/text/color")
        );
    }
    // The hue centre and a curve of another point count.
    let grade = adjustment(
        30.0,
        json!(FROM),
        json!([
            act(
                21,
                0,
                SEC,
                "smooth",
                json!({"video": {"qualifier": {"hue": {"center": 60.0}}, "curves": {"master": TO}}})
            ),
            act(
                22,
                SEC,
                SEC,
                "smooth",
                json!({"video": {"qualifier": {"hue": {"center": 90.0}}, "curves": {"master": FROM}}})
            ),
            act(
                23,
                2 * SEC,
                SEC,
                "smooth",
                json!({"video": {"qualifier": {"hue": {"center": 120.0}}, "curves": {"master": TO}}})
            )
        ]),
    );
    rests(&grade, "/video/qualifier/hue/center", &steps);
    for &(_, start, w) in &steps {
        for t in nine(start, SEC) {
            let u = (t - start) as f64 / SEC as f64;
            let blend = read(&grade, t, "/video/curves/master/t");
            assert!(
                close(blend, w(u), 1e-12),
                "curve blend at {t}: {blend} against {}",
                w(u)
            );
        }
    }
    // A lone action's curve blend is smoothstep.
    let lone = adjustment(
        30.0,
        json!(FROM),
        json!([act(
            21,
            0,
            SEC,
            "smooth",
            json!({"video": {"curves": {"master": TO}}})
        )]),
    );
    for t in nine(0, SEC) {
        let u = t as f64 / SEC as f64;
        let blend = read(&lone, t, "/video/curves/master/t");
        assert!(
            close(blend, smoothstep(u), 1e-12),
            "lone blend at {t}: {blend}"
        );
    }
    // A graphic colour prop, in the chain and alone.
    let prop = |colour: &str| json!({"graphic": {"props": {"accent": colour}, "kinds": {"accent": "color"}}});
    let accents = graphic(json!([
        act(21, 0, SEC, "smooth", prop("#ff0000")),
        act(22, SEC, SEC, "smooth", prop("#0000ff")),
        act(23, 2 * SEC, SEC, "smooth", prop("#00ff00"))
    ]));
    rests(&accents, "/graphic/props/accent", &steps);
    let alone = graphic(json!([act(21, 0, SEC, "smooth", prop("#ff0000"))]));
    rests(&alone, "/graphic/props/accent", &[(21, 0, smoothstep)]);
}

// ---- graphic numbers and ticks -----------------------------------------------------

#[test]
fn a_graphic_number_prop_takes_the_same_hermite() {
    let size = |n: f64| json!({"graphic": {"props": {"size": n}, "kinds": {"size": "number"}}});
    let handle = graphic(json!([
        act(21, 0, SEC, "smooth", size(100.0)),
        act(22, SEC, 2 * SEC, "smooth", size(220.0)),
        act(23, 3 * SEC, SEC / 2, "smooth", size(240.0))
    ]));
    let keys = [
        (0, 64.0),
        (SEC, 100.0),
        (3 * SEC, 220.0),
        (7 * SEC / 2, 240.0),
    ];
    for (start, duration) in [(0, SEC), (SEC, 2 * SEC), (3 * SEC, SEC / 2)] {
        for t in nine(start, duration) {
            let value = read(&handle, t, "/graphic/props/size");
            assert!(close(value, chain(&keys, t), 1e-9), "size at {t}: {value}");
        }
    }
    // The first tick of an action is its start as stored, a whole number.
    assert_eq!(at(&state(&handle, 0), "/graphic/props/size"), &json!(64));
}

#[test]
fn integer_ticks_stay_integral() {
    let handle = text(json!([
        act(21, 0, SEC, "smooth", json!({"audio": {"fade_in": 60000}})),
        act(
            22,
            SEC,
            SEC,
            "smooth",
            json!({"audio": {"fade_in": 300000}})
        )
    ]));
    let keys = [(0, 0.0), (SEC, 60000.0), (2 * SEC, 300000.0)];
    for t in frames(0, 2 * SEC) {
        let value = at(&state(&handle, t), "/audio/fade_in").clone();
        assert!(
            value.is_i64() || value.is_u64(),
            "fade_in at {t} is {value}"
        );
        let ticks = value.as_f64().expect("a number");
        assert!(
            close(ticks, chain(&keys, t), 0.5 + 1e-6),
            "fade_in at {t}: {ticks}"
        );
    }
}
