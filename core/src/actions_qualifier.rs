//! The qualifier's two rules for action evaluation (spec §11 GR-13, GR-35),
//! beside `actions.rs` rather than in it (that file is near the cap), as
//! GR-12's `actions_curves.rs` is.
//!
//! §5.4 interpolates numbers, so an animated hue centre from 350 to 10
//! would sweep the long way round, through the greens and blues at 180.
//! The owner chose the SHORT way round (G2-4's choice 11): before the lerp,
//! [`align_hue_center`] moves the interpolation TARGET's centre by ±360 when
//! the two centres are more than 180 degrees apart, so the lerp takes the
//! shorter arc (350 → 370), and `actions_clamp_grade.rs`'s `clamp_qualifier`
//! brings the lerped centre back onto the circle with `rem_euclid 360`
//! (355, then 0, then 5). Two centres exactly 180 apart have no shorter
//! arc and go linearly. Only the target of the action the time is INSIDE
//! is touched: an ended action's end is merged as written.
//!
//! [`qualifier_json`] writes a qualifier with its `blur` always present
//! (GR-35), where the file leaves a 0 out: §5.4's lerp walks only its FROM
//! side's keys, so a blur absent there would not animate from 0 and would
//! jump at the end. `actions_json.rs`'s `video_json` writes a non-neutral
//! qualifier through it; a neutral one stays absent, so a qualifier turned
//! on still switches at the end, as a range does.

use serde_json::Value;

use crate::actions::to_json;
use crate::model::Qualifier;

/// `qualifier` as JSON with `"blur"` always present, even at 0 (module doc).
pub(crate) fn qualifier_json(qualifier: &Qualifier) -> Value {
    let mut value = to_json(qualifier);
    if let Value::Object(fields) = &mut value {
        fields.insert("blur".to_string(), to_json(&qualifier.blur));
    }
    value
}

/// The `video.qualifier.hue.center` number of an action state, mutably.
fn center(state: &mut Value) -> Option<&mut Value> {
    state
        .get_mut("video")?
        .get_mut("qualifier")?
        .get_mut("hue")?
        .get_mut("center")
}

/// On the two states' `video.qualifier.hue.center`, when both are numbers
/// and more than 180 apart: `to`'s centre moves by ±360 so the two are less
/// than 180 apart (module doc). Anything else is left alone.
pub(crate) fn align_hue_center(from: &mut Value, to: &mut Value) {
    let Some(start) = center(from).and_then(|value| value.as_f64()) else {
        return;
    };
    let Some(end) = center(to) else {
        return;
    };
    let Some(target) = end.as_f64() else {
        return;
    };
    let turn = crate::model::HUE_TURN;
    let moved = if target - start > turn / 2.0 {
        target - turn
    } else if start - target > turn / 2.0 {
        target + turn
    } else {
        return;
    };
    if let Some(number) = serde_json::Number::from_f64(moved) {
        *end = Value::Number(number);
    }
}

/// On `out`, a smooth action's lerped state: `video.qualifier.hue.center`
/// at `a + (b − a)·w` from `from`'s and `to`'s centres, when both are
/// numbers and `out` holds a number there — the hue centre blends by one
/// progress number, `smooth_progress` (spec §11 ST-9).
pub(crate) fn lerp_hue_center(from: &Value, to: &Value, w: f64, out: &mut Value) {
    let pointer = "/video/qualifier/hue/center";
    let (Some(Value::Number(a)), Some(Value::Number(b))) =
        (from.pointer(pointer), to.pointer(pointer))
    else {
        return;
    };
    let (Some(x), Some(y)) = (a.as_f64(), b.as_f64()) else {
        return;
    };
    let value = crate::actions::number_between(a, b, x + (y - x) * w);
    if let Some(slot) = center(out).filter(|slot| slot.is_number()) {
        *slot = value;
    }
}
