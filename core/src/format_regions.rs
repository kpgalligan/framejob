//! Version 47 → 48: `video.obscure` and `video.spotlight` measured from the
//! centre of the whole picture (spec §11 #827).
//!
//! Before 48 both were measured from the centre of the CROPPED picture, so
//! the place of one was its numbers plus the crop's shift,
//! `((l − r) ÷ 2, (t − b) ÷ 2)`, whatever crop was in force. The step writes
//! that sum. It runs on the project read as it stood, because an action's end
//! need not name the crop it settles under: every state a clip settles at —
//! its base, then each action's end, in order — hides and lights afterwards
//! the part of the picture it did before.
//!
//! An end that crops off centre and names no region slid the region with it.
//! That is what the person saw, so the end is given the list it settled at.

use serde_json::{json, Value};

use crate::actions::{ordered_actions, to_json};
use crate::model::{Action, Clip, Crop, ObscureRegion, Project, Spotlight, VideoProps};

/// The centre of the picture `crop` leaves, from the whole picture's.
fn shift(crop: &Crop) -> (f64, f64) {
    ((crop.l - crop.r) / 2.0, (crop.t - crop.b) / 2.0)
}

/// What a state hides and lights, on the whole picture.
#[derive(Clone, PartialEq)]
struct Placed {
    obscure: Vec<ObscureRegion>,
    spotlight: Option<Spotlight>,
}

impl Placed {
    /// Read as version 48 reads the numbers.
    fn new(video: &VideoProps) -> Placed {
        Placed {
            obscure: video.obscure.clone(),
            spotlight: video.spotlight,
        }
    }

    /// Read as version 47 read them, under `crop`.
    fn old(video: &VideoProps, crop: &Crop) -> Placed {
        let (dx, dy) = shift(crop);
        let mut placed = Placed::new(video);
        for region in &mut placed.obscure {
            (region.x, region.y) = (region.x + dx, region.y + dy);
        }
        if let Some(spot) = placed.spotlight.as_mut() {
            (spot.x, spot.y) = (spot.x + dx, spot.y + dy);
        }
        placed
    }
}

/// Every clip of `project`, a file of version 47 or earlier, converted.
pub(crate) fn measure_from_the_picture(project: &mut Project) {
    let was = project.clone();
    let nested = project.nests.iter_mut().flat_map(|nest| &mut nest.clips);
    for clip in project.clips.iter_mut().chain(nested) {
        convert(&was, clip);
    }
}

fn settled(project: &Project, clip: &Clip, action: &Action) -> VideoProps {
    let end = action.start.saturating_add(action.duration);
    project.evaluate_clip(clip, end).video
}

fn convert(project: &Project, clip: &mut Clip) {
    let was = clip.clone();
    // The crop version 47 drew the base with: the evaluator's, bounded.
    let still = Clip {
        actions: Vec::new(),
        ..was.clone()
    };
    let crop = project.evaluate_clip(&still, 0).video.crop;
    let ends: Vec<(u32, VideoProps)> = ordered_actions(&was)
        .iter()
        .map(|action| (action.id, settled(project, &was, action)))
        .collect();
    let centred = |crop: &Crop| shift(crop) == (0.0, 0.0);
    if centred(&crop) && ends.iter().all(|(_, video)| centred(&video.crop)) {
        return;
    }
    if let Some(base) = clip.video.as_mut() {
        let placed = Placed::old(base, &crop);
        base.obscure = placed.obscure;
        base.spotlight = placed.spotlight;
    }
    for (id, end) in ends {
        let Some(i) = clip.actions.iter().position(|a| a.id == id) else {
            continue;
        };
        let want = Placed::old(&end, &end.crop);
        // A place an end leaves out is given even where it reads as right:
        // the next action could not ease from one that is not there.
        place_named(&mut clip.actions[i].end, &want);
        let now = Placed::new(&settled(project, clip, &clip.actions[i]));
        let end = &mut clip.actions[i].end;
        if now.obscure != want.obscure {
            write(end, "obscure", to_json(&want.obscure));
        }
        if now.spotlight != want.spotlight {
            write(end, "spotlight", to_json(&want.spotlight));
        }
    }
}

/// The places written into the regions and the spotlight an end names, whose
/// other keys are kept as the file had them.
fn place_named(end: &mut Value, want: &Placed) {
    let place = |entry: &mut Value, x: f64, y: f64| {
        if let Some(keys) = entry.as_object_mut() {
            keys.insert("x".to_string(), json!(x));
            keys.insert("y".to_string(), json!(y));
        }
    };
    let Some(video) = end.get_mut("video") else {
        return;
    };
    if let Some(entries) = video.get_mut("obscure").and_then(Value::as_array_mut) {
        for (entry, region) in entries.iter_mut().zip(&want.obscure) {
            place(entry, region.x, region.y);
        }
    }
    if let (Some(entry), Some(spot)) = (video.get_mut("spotlight"), &want.spotlight) {
        place(entry, spot.x, spot.y);
    }
}

/// Writes `video.<key>` of an end, its `video` made when it has none. An end
/// that is not an object is left: the evaluator reads it as nothing.
fn write(end: &mut Value, key: &str, value: Value) {
    let video = end
        .as_object_mut()
        .map(|groups| groups.entry("video").or_insert_with(|| json!({})));
    if let Some(video) = video.and_then(Value::as_object_mut) {
        video.insert(key.to_string(), value);
    }
}
