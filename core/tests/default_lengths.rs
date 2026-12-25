//! A length nobody gave is a whole number of frames (spec §11 #740), through
//! the FFI, at the rates the timescale's round numbers miss: `freeze_frame`'s
//! 2 s, a new text, shape, graphic or adjustment clip's 5 s and an action's
//! 1 s. Each default is read against the grid written out below.

use serde_json::{json, Value};

mod common;
use common::{by_id, int, Handle};

const SEC: i64 = 600_000;
const NTSC: [[u32; 2]; 3] = [[24_000, 1001], [30_000, 1001], [60_000, 1001]];

/// The nearest whole number of frames to `ticks` at `num / 1001`, whose frame
/// is a whole number of ticks at all three rates or half of one.
fn grid(ticks: i64, fps: [u32; 2]) -> i64 {
    let (num, den) = (i128::from(fps[0]), i128::from(fps[1]));
    let per = i128::from(SEC) * den;
    let frames = (2 * i128::from(ticks) * num + per) / (2 * per);
    ((2 * frames * per + num) / (2 * num)) as i64
}

/// Clip 10, a 20 s video at 0 on track 50; tracks 51 and 52 are empty.
fn doc(fps: [u32; 2]) -> Handle {
    Handle::from_value(&json!({
        "version": 10,
        "canvas": {"width": 1920, "height": 1080, "fps": fps, "background": [0, 0, 0, 1]},
        "media": [{"id": 1, "path": "/m/talk.mov", "kind": "video", "duration": 60 * SEC,
                   "width": 1920, "height": 1080, "fps": fps,
                   "has_video": true, "has_audio": true}],
        "tracks": [{"id": 50}, {"id": 51}, {"id": 52}],
        "clips": [{"id": 10, "track": 50, "start": 0, "duration": grid(20 * SEC, fps),
                   "source": {"kind": "media", "media": 1, "in": 0}, "speed": 1.0,
                   "video": {}, "audio": {}}],
        "next_id": 100
    }))
}

fn on_track(project: &Value, track: i64) -> Vec<(i64, i64)> {
    let mut found: Vec<(i64, i64)> = project["clips"]
        .as_array()
        .expect("clips")
        .iter()
        .filter(|c| int(c, "/track") == track)
        .map(|c| (int(c, "/start"), int(c, "/start") + int(c, "/duration")))
        .collect();
    found.sort_unstable();
    found
}

#[test]
fn a_freeze_frame_meets_the_rest_of_its_clip_and_the_cut_takes_a_transition() {
    for fps in NTSC {
        let at = grid(4 * SEC, fps);
        let frozen = doc(fps).apply(&json!({"op": "freeze_frame", "clip": 10, "at": at}));
        let pieces = on_track(&frozen.value(), 50);
        assert_eq!(pieces.len(), 3, "{fps:?}");
        assert_eq!(pieces[1].0, at, "{fps:?}: the still starts at the playhead");
        assert_eq!(
            pieces[1].1 - at,
            grid(2 * SEC, fps),
            "{fps:?}: two seconds of frames"
        );
        assert_eq!(
            pieces[2].0, pieces[1].1,
            "{fps:?}: the rest touches the still"
        );

        let after = frozen.value()["clips"]
            .as_array()
            .expect("clips")
            .iter()
            .find(|c| int(c, "/start") == pieces[2].0)
            .map(|c| int(c, "/id"))
            .expect("the piece after the still");
        let joined = frozen.apply(&json!({"op": "add_transition", "clip": after,
            "duration": grid(SEC / 2, fps)}));
        assert!(
            joined.value()["clips"]
                .as_array()
                .expect("clips")
                .iter()
                .any(|c| c["transition_in"].is_object()),
            "{fps:?}: the cut behind the still takes a transition"
        );
        let rolled = frozen.apply(&json!({"op": "roll", "clip": after,
            "to": pieces[2].0 + grid(SEC, fps)}));
        assert_eq!(
            on_track(&rolled.value(), 50)[1].1,
            pieces[2].0 + grid(SEC, fps),
            "{fps:?}: the cut behind the still rolls"
        );
    }
}

#[test]
fn a_new_clip_and_a_new_action_with_no_length_are_whole_frames() {
    for fps in NTSC {
        let ops = [
            json!({"op": "add_text_clip", "track": 51, "at": 0}),
            json!({"op": "add_shape_clip", "track": 51, "at": 0}),
            json!({"op": "add_graphic_clip", "track": 51, "at": 0, "name": "card"}),
            json!({"op": "add_adjustment_clip", "track": 51, "at": 0}),
        ];
        for op in ops {
            let made = doc(fps).apply(&op);
            assert_eq!(
                on_track(&made.value(), 51),
                [(0, grid(5 * SEC, fps))],
                "{fps:?} {op}"
            );
        }
        let acted = doc(fps).apply(&json!({"op": "add_action", "clip": 10, "at": 0}));
        let value = acted.value();
        let action = &by_id(&value, "/clips", 10)["actions"][0];
        assert_eq!(int(action, "/duration"), grid(SEC, fps), "{fps:?}");
    }
}

#[test]
fn a_rate_that_divides_the_timescale_keeps_the_round_lengths() {
    let fps = [30, 1];
    let frozen = doc(fps).apply(&json!({"op": "freeze_frame", "clip": 10, "at": 4 * SEC}));
    assert_eq!(on_track(&frozen.value(), 50)[1], (4 * SEC, 6 * SEC));
    let text = doc(fps).apply(&json!({"op": "add_text_clip", "track": 51, "at": 0}));
    assert_eq!(on_track(&text.value(), 51), [(0, 5 * SEC)]);
}

/// One frame every three seconds: the default is held to one, as a given
/// length would be refused under it.
#[test]
fn a_default_shorter_than_a_frame_is_one_frame() {
    let fps = [1, 3];
    let acted = doc(fps).apply(&json!({"op": "add_action", "clip": 10, "at": 0}));
    let value = acted.value();
    let action = &by_id(&value, "/clips", 10)["actions"][0];
    assert_eq!(int(action, "/duration"), 3 * SEC);
}
