//! A rack focus in the evaluator (spec §11 ST-5 as amended at ST4): the two
//! ends of an action's `video.stage.focus` made comparable before `lerp`
//! interpolates them, the precedent `actions_curves.rs`'s
//! `align_identity_curves` (GR-12).
//!
//! Two of the evaluator's own rules are why this exists. `merge_at` replaces
//! on a type mismatch and `lerp_at` switches a `null` meeting an object at
//! the action's end, so a rack from "follows the target" (`null`) to a point
//! would jump at the end instead of moving; and `lerp_at` holds a key the
//! target lacks and never mints one the start lacks, so a point naming only
//! `x` meeting one naming both would hold or jump on `y`. So, at the `Value`
//! level, a focus point missing a coordinate is COMPLETED with `0.0` — what
//! `StagePoint`'s `#[serde(default)]` already decodes it to, so no state at
//! rest changes — and a `null` (or absent) focus meeting a point becomes
//! that side's own `target`, which is where a `null` focus looks.

use serde_json::{Map, Value};

/// The `video.stage` object of an evaluator state, when it has one.
fn stage_of(state: &mut Value) -> Option<&mut Map<String, Value>> {
    match state.get_mut("video")?.get_mut("stage")? {
        Value::Object(stage) => Some(stage),
        _ => None,
    }
}

/// A point with its missing `x` or `y` written as `0.0`.
fn complete(point: &mut Map<String, Value>) {
    for key in ["x", "y"] {
        if !point.contains_key(key) {
            point.insert(key.to_string(), Value::from(0.0));
        }
    }
}

/// Part (a) on one stage: a `focus` that is an object is completed. Answers
/// whether `focus` is then a point.
fn complete_focus(stage: &mut Map<String, Value>) -> bool {
    match stage.get_mut("focus") {
        Some(Value::Object(point)) => {
            complete(point);
            true
        }
        _ => false,
    }
}

/// Whether the stage's `focus` follows the target: `null` or absent.
fn follows(stage: &Map<String, Value>) -> bool {
    matches!(stage.get("focus"), None | Some(Value::Null))
}

/// The stage's own `target` as a complete point: a copy of it, an absent
/// coordinate (or an absent target) as `0.0`.
fn target_point(stage: &Map<String, Value>) -> Value {
    let mut point = match stage.get("target") {
        Some(Value::Object(target)) => target.clone(),
        _ => Map::new(),
    };
    complete(&mut point);
    Value::Object(point)
}

/// Makes an action's two ends' focus comparable (module doc), acting only
/// when both states hold a `video.stage` object. (a) Completion: on either
/// side, a `focus` that is an object lacking `x` or `y` gets the missing key
/// as `0.0`. (b) Alignment: when exactly one side's `focus` is then an
/// object, the other side's `focus` (`null` or absent) becomes a copy of its
/// OWN `target`. Answers whether both sides then hold a point.
pub(crate) fn align_focus(from: &mut Value, to: &mut Value) -> bool {
    let (Some(a), Some(b)) = (stage_of(from), stage_of(to)) else {
        return false;
    };
    let (a_point, b_point) = (complete_focus(a), complete_focus(b));
    match (a_point, b_point) {
        (true, true) => true,
        (true, false) if follows(b) => {
            let target = target_point(b);
            b.insert("focus".to_string(), target);
            true
        }
        (false, true) if follows(a) => {
            let target = target_point(a);
            a.insert("focus".to_string(), target);
            true
        }
        _ => false,
    }
}

/// A smooth neighbour's far state when its action's pair holds a point
/// (ST-9's neighbours, ST-5 as amended at ST4): a `video.stage.focus` that is
/// `null` or absent becomes that state's own `target`; one that is an object
/// is completed as [`align_focus`] completes it.
pub(crate) fn follow_focus(state: &mut Value) {
    let Some(stage) = stage_of(state) else {
        return;
    };
    if !complete_focus(stage) && follows(stage) {
        let target = target_point(stage);
        stage.insert("focus".to_string(), target);
    }
}
