//! The 3D camera's rules on the model (formats 45 and 46, spec §11 ST-5, ST-14):
//! the ranges `props_check.rs`'s `check_video` runs on `video.stage`
//! ([`check_stage`]); the clip refusals `edit_props.rs`'s `settle_video`
//! runs where the clip is known ([`check_stage_clip`]); the evaluator's
//! clamp, which `actions_clamp.rs`'s `clamp_video` runs on an action's end
//! ([`clamp_stage`], which never fails); and [`restore_base_stage`],
//! the statement that the group's presence and its `dof` are the clip's BASE
//! values, run beside the cutout's by `cutout_check.rs`'s
//! `restore_base_video_keys`; and [`check_stage_end`], `set_action_end`'s
//! refusal of an end naming `dof`.

use serde_json::{Map, Value};

use crate::actions_clamp::bounded;
use crate::evaluate::json;
use crate::model::{
    Clip, Source, Stage, VideoProps, STAGE_ANGLE_MAX, STAGE_FRAMING_MAX, STAGE_FRAMING_MIN,
    STAGE_F_NUMBER_MAX, STAGE_F_NUMBER_MIN, STAGE_LENS_MAX, STAGE_LENS_MIN, STAGE_ROLL_MAX,
    STAGE_TARGET_MAX,
};
use crate::props_check::in_range;

/// `video.stage`'s ranges, each refused in `in_range`'s sentence under its
/// own key (ST-5). No stage is nothing to check.
pub(crate) fn check_stage(stage: &Option<Stage>) -> Result<(), String> {
    let Some(stage) = stage else {
        return Ok(());
    };
    for (key, value, low, high) in [
        (
            "video.stage.target.x",
            stage.target.x,
            -STAGE_TARGET_MAX,
            STAGE_TARGET_MAX,
        ),
        (
            "video.stage.target.y",
            stage.target.y,
            -STAGE_TARGET_MAX,
            STAGE_TARGET_MAX,
        ),
        (
            "video.stage.framing",
            stage.framing,
            STAGE_FRAMING_MIN,
            STAGE_FRAMING_MAX,
        ),
        (
            "video.stage.tilt",
            stage.tilt,
            -STAGE_ANGLE_MAX,
            STAGE_ANGLE_MAX,
        ),
        (
            "video.stage.turn",
            stage.turn,
            -STAGE_ANGLE_MAX,
            STAGE_ANGLE_MAX,
        ),
        (
            "video.stage.roll",
            stage.roll,
            -STAGE_ROLL_MAX,
            STAGE_ROLL_MAX,
        ),
        (
            "video.stage.lens",
            stage.lens,
            STAGE_LENS_MIN,
            STAGE_LENS_MAX,
        ),
    ] {
        in_range(key, value, low, high)?;
    }
    if let Some(focus) = stage.focus {
        let max = STAGE_TARGET_MAX;
        in_range("video.stage.focus.x", focus.x, -max, max)?;
        in_range("video.stage.focus.y", focus.y, -max, max)?;
    }
    in_range(
        "video.stage.f_number",
        stage.f_number,
        STAGE_F_NUMBER_MIN,
        STAGE_F_NUMBER_MAX,
    )
}

/// An evaluated stage brought into its ranges (ST-5), NaN to each key's
/// default. Never fails, so the video group always decodes.
pub(crate) fn clamp_stage(stage: &mut Option<Stage>) {
    let Some(stage) = stage.as_mut() else {
        return;
    };
    let target = STAGE_TARGET_MAX;
    stage.target.x = bounded(stage.target.x, -target, target, 0.0);
    stage.target.y = bounded(stage.target.y, -target, target, 0.0);
    stage.framing = bounded(stage.framing, STAGE_FRAMING_MIN, STAGE_FRAMING_MAX, 1.0);
    stage.tilt = bounded(stage.tilt, -STAGE_ANGLE_MAX, STAGE_ANGLE_MAX, 0.0);
    stage.turn = bounded(stage.turn, -STAGE_ANGLE_MAX, STAGE_ANGLE_MAX, 0.0);
    stage.roll = bounded(stage.roll, -STAGE_ROLL_MAX, STAGE_ROLL_MAX, 0.0);
    stage.lens = bounded(stage.lens, STAGE_LENS_MIN, STAGE_LENS_MAX, 50.0);
    if let Some(focus) = stage.focus.as_mut() {
        focus.x = bounded(focus.x, -target, target, 0.0);
        focus.y = bounded(focus.y, -target, target, 0.0);
    }
    stage.f_number = bounded(stage.f_number, STAGE_F_NUMBER_MIN, STAGE_F_NUMBER_MAX, 2.8);
}

/// An end patch whose `video.stage` object names `dof` — a `null` included —
/// refused by name (ST-5 as amended at ST4): the method is the clip's base
/// value, and the evaluator restores it over any end
/// ([`restore_base_stage`]). Anything that is not an object is the walk's to
/// judge.
pub(crate) fn check_stage_end(patch: &Value) -> Result<(), String> {
    let Some(Value::Object(stage)) = patch.get("video").and_then(|video| video.get("stage")) else {
        return Ok(());
    };
    if stage.contains_key("dof") {
        return Err("video.stage.dof is not an animation target".to_string());
    }
    Ok(())
}

/// `video.stage` on a clip that cannot be filmed (ST-14): an adjustment
/// clip draws no picture of its own, and a clip cannot be both filmed and
/// cut by a subject, whichever of the two it took first. A nest clip takes
/// it (ST3): its layers are filmed as one card. Fires only when `props`
/// carries a stage.
pub(crate) fn check_stage_clip(clip: &Clip, props: &VideoProps) -> Result<(), String> {
    if props.stage.is_none() {
        return Ok(());
    }
    if matches!(clip.source, Source::Adjustment) {
        return Err(format!(
            "clip {} is an adjustment clip and cannot be filmed in 3D",
            clip.id
        ));
    }
    if props.behind_subject {
        return Err(format!(
            "clip {} cannot be both filmed in 3D and put behind a subject",
            clip.id
        ));
    }
    Ok(())
}

/// The base's stage put back over the evaluated `video` state (ST-5), at
/// the `Value` level for motion's reason (`actions.rs`): with no base stage
/// the state has no key, whatever an end carried; with one and an object in
/// the state, that object is kept (every number animates) with the base's
/// `dof` written into it (ST-5 as amended at ST4); with one and anything else
/// there (an end's hand-written `null`), the base's whole.
pub(crate) fn restore_base_stage(video: &mut Map<String, Value>, base: Option<&Stage>) {
    let Some(base) = base else {
        video.shift_remove("stage");
        return;
    };
    match video.get_mut("stage") {
        Some(Value::Object(stage)) => {
            stage.insert("dof".to_string(), json(&base.dof));
        }
        _ => {
            video.insert("stage".to_string(), json(base));
        }
    }
}
