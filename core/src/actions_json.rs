//! The per-group JSON writers that action evaluation, the patch template, the recipe and
//! `split` read: `color_json`, `wheels_json` and `video_json`, each writing every key even at 0.
//! A pure move out of `actions.rs` under road map "stage-3d" ST1's toll T1, re-exported there
//! `pub(crate)` so every `crate::actions::` path holds.

use serde_json::{Map, Value};

use crate::actions::to_json;
use crate::actions_curves::curves_json;
use crate::actions_qualifier::qualifier_json;
use crate::model::{ColorAdjust, VideoProps, Wheels};

/// A clip's `color` with ALL thirteen keys, tone's nine included at 0 —
/// where `to_json` leaves a neutral tone key out, as the file does (spec §11
/// GR-2). Every reader that walks keys needs them present: an action's
/// [`lerp_at`] walks only its FROM side's keys, so a neutral key absent
/// there would drop out mid-action and jump at the end; `patch.rs`'s
/// template would refuse `color.exposure` as unknown; and the recipe's
/// `color` is the compositor's, which `clip_state` must equal.
pub(crate) fn color_json(color: &ColorAdjust) -> Value {
    let keys = [
        ("brightness", color.brightness),
        ("contrast", color.contrast),
        ("saturation", color.saturation),
        ("hue", color.hue),
        ("exposure", color.exposure),
        ("temperature", color.temperature),
        ("tint", color.tint),
        ("highlights", color.highlights),
        ("shadows", color.shadows),
        ("whites", color.whites),
        ("blacks", color.blacks),
        ("vibrance", color.vibrance),
        ("fade", color.fade),
    ];
    let mut out = Map::new();
    for (key, value) in keys {
        out.insert(key.to_string(), to_json(&value));
    }
    Value::Object(out)
}

/// The wheels with every key present (spec §11 GR-11): all three wheels and
/// each one's `x`, `y` and `master`, even at 0, which the file leaves out.
pub(crate) fn wheels_json(wheels: &Wheels) -> Value {
    let mut out = Map::new();
    for (name, wheel) in wheels.named() {
        let mut keys = Map::new();
        keys.insert("x".to_string(), to_json(&wheel.x));
        keys.insert("y".to_string(), to_json(&wheel.y));
        keys.insert("master".to_string(), to_json(&wheel.master));
        out.insert(name.to_string(), Value::Object(keys));
    }
    Value::Object(out)
}

/// A video group as JSON with its `color` through [`color_json`], its
/// `wheels` through [`wheels_json`] and its `curves` through `curves_json`
/// (all six, an absent one as its identity, GR-12, GR-32), so every tone,
/// wheel and curve key is present: what an action interpolates from, what a patch
/// is checked against and what a split writes back. A non-neutral
/// `qualifier` goes through `qualifier_json`, its `blur` present (GR-35).
pub(crate) fn video_json(video: &VideoProps) -> Value {
    let mut value = to_json(video);
    if let Value::Object(fields) = &mut value {
        fields.insert("color".to_string(), color_json(&video.color));
        fields.insert("wheels".to_string(), wheels_json(&video.wheels));
        fields.insert("curves".to_string(), curves_json(&video.curves));
        if !video.qualifier.is_neutral() {
            fields.insert("qualifier".to_string(), qualifier_json(&video.qualifier));
        }
        // Present at 0, so an end animates from 0 (spec §11 CU-113).
        fields.insert("motion_blur".to_string(), to_json(&video.motion_blur));
    }
    value
}
