//! Volume envelopes: the `ramps` array of a composition audio track
//! (spec §7.2).
//!
//! Swift hands each ramp to `AVMutableAudioMixInputParameters` as a linear
//! volume ramp over a time range, so everything that decides how loud a
//! composition audio track is at an instant — the clip's `volume`, its
//! `fade_in`/`fade_out`, volume ACTIONS, ducking from other clips, and the
//! four ways audio can be silenced (a muted clip, a muted track, a track
//! silenced by a solo elsewhere in its container, a clip with
//! `enabled.audio` false) — has to be folded into one piecewise-linear
//! function of project time before it crosses the FFI. AVFoundation has no
//! notion of "these ramps multiply".
//!
//! The shape of the computation is **sample, then simplify**:
//!
//! 1. Collect BREAKPOINTS — every tick where the envelope can change slope
//!    or jump: clip edges, fade edges, duck edges, and a 1/30 s grid across
//!    every action that touches the audio group (an eased action is a
//!    curve, and a curve only becomes ramps by sampling it).
//! 2. EVALUATE the envelope at each breakpoint, once from the right and
//!    once from the left, which is what lets a genuine jump — a clip
//!    starting at full volume, a duck with a zero-length release — survive
//!    as two ramp endpoints instead of being smeared into a slope.
//! 3. COALESCE: adjacent ramps that lie on one straight line become one.
//!    A linear volume action sampled at 1/30 s collapses back to a single
//!    ramp; an eased one keeps the samples it needs.
//!
//! The result covers the composition track's whole extent with no gaps, in
//! start order — gaps between clips are ramps at 0, so the mix never plays
//! a track's ambient level under a hole in the timeline.
//!
//! Nothing here edits, and nothing here touches a sample: this is a
//! description of a gain curve, computed from the model alone.
//!
//! ### The crossfade
//!
//! An overlap whose transition says `audio: true` (format version 7) fades
//! its two clips across each other at CONSTANT POWER — `cos(p·π/2)` out,
//! `sin(p·π/2)` in, over the eased progress `transition.rs` reports. It is
//! one more factor in the product, so mute, solo, ducking, volume and the
//! fades all keep their precedence and a pair where only one clip has audio
//! still fades that one.
//!
//! Every STAGE multiplies its own term, which is where the sound parts
//! company with the picture: a clip inside an overlap inside a nest that is
//! itself in a transition gets BOTH fades, where `recipe.rs` picks the
//! clip's own transition and stops. That is right for sound — both fades
//! are audible — and the difference is deliberate rather than an oversight
//! in one of the two.
//!
//! TWO terms of the envelope are not properties of the voice being measured
//! at all, and each has a module of its own. Ducking, which a clip somewhere
//! ELSE in the project imposes, is `audio_duck.rs`; the crossfade above,
//! which the NEIGHBOUR this clip overlaps imposes, is `audio_crossfade.rs`,
//! both the gain at a tick and the breakpoints the curve has to be sampled
//! at. This module reads each as one more factor in the product, as it reads
//! any other.
//!
//! ### Nested sound
//!
//! What plays is not always a clip of `Project::clips`: a clip inside a nest
//! gets its own segment on a composition track (`nest.rs`), and neither its
//! props nor its track can be found by id in the project. So the envelope is
//! computed from [`Voice`]s rather than from clips — a voice being one
//! audible span plus every clip whose gain shapes it, innermost first. A
//! nested voice carries its own clip AND each nest clip it is inside,
//! because a nest clip's volume, fades, mute and muted track apply to
//! everything within: the stages MULTIPLY. That is what turning a nest down
//! means, and it is why the old shape — a list of `&Clip` looked up in the
//! project — could only ever have given nested audio full gain.
//!
//! ### Solo
//!
//! A solo is a mute on everyone else: while any track in a container's
//! track set has `solo`, every track in that set without it is silent, and
//! mute wins, so a track that is both muted and soloed stays silent
//! (`silenced`). The container is the timeline for a timeline track and
//! the nest's own tracks for a track inside a nest, so a nest's solo is
//! judged among its siblings and a timeline solo among the timeline's —
//! and a timeline solo on some other track silences a whole nest through
//! its enclosing stage, by the same multiply. The rule is on the SET, not
//! on what plays: a soloed track holding nothing audible still silences the
//! rest, which is what a mixer's solo button does. Audio only — the
//! picture is untouched — and an envelope exactly like mute: the plan's
//! segments, `plays_audio` and `assign` never see it, so a solo toggle
//! changes ramps and nothing else. (The ramps are IN the plan JSON the app
//! keys its rebuild on, so a solo rebuilds the composition exactly as a
//! mute or a volume change does — `Playback.swift` compares the whole
//! plan.)
//!
//! ### A track's volume
//!
//! A track's fader (format 35, spec §11 AU-103) follows mute's path exactly:
//! each stage carries its track's gain, decided in the walk as `track_muted`
//! is, and `stage_gain` multiplies it after the mute, so a nested
//! clip is scaled by its own track and by every enclosing nest clip's. Its
//! pan is not a gain and rides the plan instead (`audio_track.rs`).

use serde::Serialize;

use crate::audio_duck::duck_gain;
/// Re-exported from its own module so `crate::audio::Ducker` — the path
/// `evaluate.rs` names — resolves where it always did.
pub use crate::audio_duck::Ducker;
use crate::audio_duck_speech::speech_breaks;
use crate::audio_shape::fade_breaks;
use crate::audio_track::track_gain;
use crate::model::{AudioProps, Clip, Nest, Project, Track};
use crate::nest::Instance;
use crate::time::{Ticks, TIMESCALE};

/// One straight-line piece of an envelope: `from` at `start`, reaching `to`
/// at `start + duration`. The field names are the §7.2 JSON keys.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub struct Ramp {
    pub start: Ticks,
    pub duration: Ticks,
    pub from: f64,
    pub to: f64,
}

/// How finely an action's span is sampled (spec §7.2). 1/30 s is the
/// audible resolution of a volume move: a gain step every 33 ms is below
/// what the ear hears as a step even on a fast fade, and it keeps a ten
/// second action to three hundred breakpoints rather than the six million
/// ticks it spans.
pub(crate) const ACTION_SAMPLE: Ticks = TIMESCALE / 30;

/// A ceiling on the samples one action contributes, so an hour-long action
/// widens its step instead of adding a hundred thousand breakpoints. 4096
/// samples is over two minutes at the 1/30 s grid; past that the ramp is
/// slow enough that a coarser grid is inaudible.
pub(crate) const MAX_ACTION_SAMPLES: i64 = 4096;

/// Gain ceiling. `volume` is linear and may exceed 1, up to 32 — about
/// +30 dB, enough to bring a quiet desktop microphone to −1 dBFS and most of
/// the way to a delivery loudness (spec §5.2, §11 AU-1); clamping here keeps
/// one bad patch from sending +80 dB to the mix. `AudioNormalize.maxGain` is
/// the app's copy, held to this by `core/tests/audio_gain.rs`.
pub(crate) const MAX_GAIN: f64 = 32.0;

/// How close two ramps must be to count as one straight line. 1e-9 of
/// linear gain is roughly 1e-8 dB — some seven orders of magnitude below
/// what an ear or a 24-bit sample resolves — so merging across it cannot
/// change what anyone hears, and it lets the exactly-collinear samples of a
/// linear action collapse despite the last bit of floating-point noise.
const JOIN_EPS: f64 = 1e-9;

/// Which side of a breakpoint an evaluation is asking about.
///
/// A clip covers `[start, end)`: at `t == start` it is playing, at
/// `t == end` it is not. Evaluating the tick just before a boundary would
/// need a fictitious "one tick earlier", so instead the membership test
/// flips to `(start, end]` and the continuous part of the formula (a fade,
/// an action) is evaluated at the boundary itself, where it already equals
/// its own limit.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) enum Side {
    /// The value AT the breakpoint — the start of the ramp that follows.
    Right,
    /// The limit approaching the breakpoint — the end of the ramp before.
    Left,
}

pub(crate) fn covers(start: Ticks, end: Ticks, t: Ticks, side: Side) -> bool {
    match side {
        Side::Right => start <= t && t < end,
        Side::Left => start < t && t <= end,
    }
}

/// One audible span on a composition audio track, and every clip whose gain
/// shapes it.
///
/// The stages are innermost first: the clip that plays, then each nest clip
/// it is inside, outward. Their gains multiply (see the module doc). A
/// top-level clip is one stage, which is the whole of the pre-nest
/// behaviour.
#[derive(Debug, Clone)]
pub struct Voice<'a> {
    /// The span in PROJECT time, already clipped to every nest clip above.
    pub(crate) start: Ticks,
    pub(crate) end: Ticks,
    pub(crate) stages: Vec<Stage<'a>>,
}

/// One clip's contribution to a voice's gain.
#[derive(Debug, Clone, Copy)]
pub(crate) struct Stage<'a> {
    pub(crate) clip: &'a Clip,
    /// Project time of this clip's FIRST FRAME — where its fades, its
    /// actions and its duration are measured from. Deliberately not the
    /// voice's `start`: a nest clip that cuts an inner clip's head off does
    /// not drag the inner clip's fade-in along with it.
    pub(crate) origin: Ticks,
    /// Whether the track this clip sits on — the nest's, inside one — is
    /// muted, or silenced by a solo elsewhere in its container. Decided
    /// here, in the walk, because a nested clip's track is not in
    /// `Project::tracks` and cannot be looked up by id, and because the
    /// solo rule needs the track's whole container set, which only the walk
    /// can name (see `silenced`).
    pub(crate) track_muted: bool,
    /// The nest this clip sits IN, or `None` for a clip on the timeline.
    ///
    /// Carried for the crossfade term alone: an overlap is a fact about one
    /// container's clips, and a nested clip's neighbours are the nest's, not
    /// `Project::clips`. Decided in the walk for `track_muted`'s reason —
    /// nothing downstream can look a nested clip's container up by id.
    pub(crate) container: Option<&'a Nest>,
    /// The fader of the track this clip sits on, clamped (AU-103): decided
    /// in the walk for `track_muted`'s reason.
    pub(crate) track_gain: f64,
    /// That track's pan, as stored; `Voice::track_pans` clamps it (AU-104).
    pub(crate) track_pan: f64,
}

/// Whether `track` is silent for reasons of its own: muted, or not soloed
/// while some other track in `set` — its container's tracks — is. Mute
/// wins over solo, so a track carrying both is silent: a mute is the user's
/// own word about THIS track, and a solo that overrode it would make the
/// mute button lie. The test is on the set alone, never on what the tracks
/// hold, so a soloed track with nothing audible on it still silences the
/// rest.
pub(crate) fn silenced(set: &[Track], track: &Track) -> bool {
    track.muted || (set.iter().any(|t| t.solo) && !track.solo)
}

impl<'a> Voice<'a> {
    /// The voice one flattened clip sings: itself, then the nest clips it is
    /// inside, outward.
    ///
    /// `top` is the timeline's track set, `Project::tracks`, which the
    /// instance does not carry: each stage's track is judged for solo among
    /// the tracks of ITS container, and for a stage at depth `d` — `d` nest
    /// clips above it — that container is the timeline when `d` is 0, else
    /// the nest the `d`th enclosing clip shows (`inside` is outermost
    /// first, so that is `inside[d - 1].nest`).
    pub(crate) fn of(top: &[Track], instance: &Instance<'a>) -> Voice<'a> {
        let set_at = |depth: usize| -> &[Track] {
            depth
                .checked_sub(1)
                .and_then(|i| instance.inside.get(i))
                .map_or(top, |enclosing| enclosing.nest.tracks.as_slice())
        };
        // The nest a stage at depth `d` sits IN — the same `inside[d - 1]`
        // the track set comes from, which is why the two are read together.
        let container_at = |depth: usize| -> Option<&'a Nest> {
            depth
                .checked_sub(1)
                .and_then(|i| instance.inside.get(i))
                .map(|enclosing| enclosing.nest)
        };
        let mut stages = Vec::with_capacity(instance.inside.len().saturating_add(1));
        stages.push(Stage {
            clip: instance.clip,
            origin: instance.origin,
            track_muted: silenced(set_at(instance.inside.len()), instance.track),
            container: container_at(instance.inside.len()),
            track_gain: track_gain(instance.track),
            track_pan: instance.track.pan,
        });
        for (depth, enclosing) in instance.inside.iter().enumerate().rev() {
            stages.push(Stage {
                clip: enclosing.clip,
                origin: enclosing.origin,
                track_muted: silenced(set_at(depth), enclosing.track),
                container: container_at(depth),
                track_gain: track_gain(enclosing.track),
                track_pan: enclosing.track.pan,
            });
        }
        Voice {
            start: instance.start,
            end: instance.end,
            stages,
        }
    }

    /// The id of the clip that plays — the innermost stage. A voice always
    /// has one; the 0 is unreachable and is there so nothing here can panic.
    fn clip_id(&self) -> u32 {
        self.stages.first().map(|s| s.clip.id).unwrap_or(0)
    }
}

/// Merges ramps that continue one another as a single straight line.
///
/// Sampling an action produces a run of short ramps; where the underlying
/// curve is straight (a linear action, or any stretch with no action at
/// all) they all lie on one line and the run collapses to one entry. The
/// test extends the first ramp's line across the second's span and asks
/// whether it lands on the second's end value, which bounds the error in
/// GAIN units — the thing that matters — rather than in slope units.
pub(crate) fn coalesce(ramps: Vec<Ramp>) -> Vec<Ramp> {
    let mut out: Vec<Ramp> = Vec::with_capacity(ramps.len());
    for ramp in ramps {
        // A zero-length ramp carries no information and AVFoundation
        // rejects an empty time range.
        if ramp.duration <= 0 {
            continue;
        }
        if let Some(last) = out.last_mut() {
            if joins(last, &ramp) {
                last.duration = last.duration.saturating_add(ramp.duration);
                last.to = ramp.to;
                continue;
            }
        }
        out.push(ramp);
    }
    out
}

fn joins(a: &Ramp, b: &Ramp) -> bool {
    if a.duration <= 0 || b.duration <= 0 {
        return false;
    }
    // A jump between the two is a real event (a clip edge, a hard mute).
    if (a.to - b.from).abs() > JOIN_EPS {
        return false;
    }
    let total = a.duration.saturating_add(b.duration);
    let predicted = a.from + (a.to - a.from) / a.duration as f64 * total as f64;
    predicted.is_finite() && (predicted - b.to).abs() <= JOIN_EPS
}

impl Project {
    /// The volume envelope for ONE composition audio track: `voices` are its
    /// segments (spec §7.2's A/B assignment guarantees they do not overlap),
    /// and `duckers` is every ducking clip in the project — this track's own
    /// are dropped here rather than by the caller.
    ///
    /// The returned ramps are in start order and tile the track's whole
    /// extent — first voice start to last voice end — with no gaps, so Swift
    /// can walk them straight into `setVolumeRamp(fromStartVolume:…)`
    /// without inventing anything in between. An empty input is an empty
    /// envelope.
    ///
    /// Folded in, in this order: the clip's `volume`; its fades; its volume
    /// actions; the same three for every nest clip it is inside; then
    /// ducking from every OTHER clip in the project whose `audio.duck` is
    /// set, multiplied over the whole thing. A clip that is silenced —
    /// `enabled.audio` false, `audio.muted`, or a track that is muted or
    /// silenced by a solo in its container, at any level — contributes 0
    /// over its extent, and so does a gap.
    pub fn audio_ramps(&self, voices: &[Voice<'_>], duckers: &[Ducker]) -> Vec<Ramp> {
        let mut own: Vec<&Voice> = voices.iter().filter(|v| v.end > v.start).collect();
        own.sort_by_key(|v| (v.start, v.clip_id()));
        let (Some(extent_start), Some(extent_end)) = (
            own.iter().map(|v| v.start).min(),
            own.iter().map(|v| v.end).max(),
        ) else {
            return Vec::new();
        };
        if extent_end <= extent_start {
            return Vec::new();
        }

        // A clip does not duck the track it plays on: ducking exists to
        // lower the OTHER material, and a segment ducking its own neighbours
        // on one composition track would be a feedback loop with no
        // user-visible cause.
        let others: Vec<&Ducker> = duckers
            .iter()
            .filter(|d| !own.iter().any(|v| v.clip_id() == d.clip))
            .collect();
        let breaks = self.breakpoints(&own, &others, extent_start, extent_end);

        let mut ramps: Vec<Ramp> = Vec::with_capacity(breaks.len());
        for pair in breaks.windows(2) {
            let (Some(&a), Some(&b)) = (pair.first(), pair.get(1)) else {
                continue;
            };
            if b <= a {
                continue;
            }
            ramps.push(Ramp {
                start: a,
                duration: b.saturating_sub(a),
                from: self.gain_at(&own, &others, a, Side::Right),
                to: self.gain_at(&own, &others, b, Side::Left),
            });
        }
        coalesce(ramps)
    }

    /// The ticks the envelope is sampled at: the ends of the extent, every
    /// voice edge, every fade edge of every stage, every duck edge, and a
    /// 1/30 s grid inside each action that touches the audio group. Sorted,
    /// deduplicated, and clipped to the extent, so the ramps built from
    /// consecutive entries tile it exactly.
    fn breakpoints(
        &self,
        voices: &[&Voice<'_>],
        duckers: &[&Ducker],
        extent_start: Ticks,
        extent_end: Ticks,
    ) -> Vec<Ticks> {
        let mut breaks: Vec<Ticks> = vec![extent_start, extent_end];

        for voice in voices {
            // The voice's own edges, which for a nested clip are the nest
            // clip's edges as much as its own.
            breaks.push(voice.start);
            breaks.push(voice.end);
            for stage in &voice.stages {
                let clip = stage.clip;
                let end = stage.origin.saturating_add(clip.duration);
                breaks.push(stage.origin);
                breaks.push(end);
                // Every pair of fades the clip can have in force: its own, and
                // the one each audio action leaves behind (spec §11 #721).
                // The action's own samples below carry the change itself.
                for props in self.settled_fades(clip) {
                    if props.fade_in > 0 {
                        let edge = stage.origin.saturating_add(props.fade_in);
                        breaks.push(edge);
                        // A shaped fade is a curve, sampled like an eased
                        // action (spec §11 AU-114).
                        if !props.fade_in_shape.is_linear() {
                            breaks.extend(fade_breaks(stage.origin, edge));
                        }
                    }
                    if props.fade_out > 0 {
                        let edge = end.saturating_sub(props.fade_out);
                        breaks.push(edge);
                        if !props.fade_out_shape.is_linear() {
                            breaks.extend(fade_breaks(edge, end));
                        }
                    }
                }

                // The crossfade is a curve too, and an eased one is not even
                // a straight line, so an audio-true overlap gets its two
                // edges plus samples across it. The step is the ACTION
                // loop's own formula below, which is what keeps a
                // twenty-minute overlap to ~4096 points rather than 36,000.
                if let Some(overlap_breaks) = self.crossfade_breaks(stage) {
                    breaks.extend(overlap_breaks);
                }

                for action in &clip.actions {
                    // Only the audio group can move the envelope: an action
                    // interpolates the whole state toward its patch, so a
                    // patch that never mentions `audio` leaves the gain
                    // exactly constant across its span and needs no samples.
                    if action.duration <= 0 || action.end.get("audio").is_none() {
                        continue;
                    }
                    let start = stage.origin.saturating_add(action.start);
                    let end = start.saturating_add(action.duration);
                    breaks.push(start);
                    breaks.push(end);
                    let step = ACTION_SAMPLE.max(action.duration / MAX_ACTION_SAMPLES + 1);
                    let mut t = start.saturating_add(step);
                    while t < end {
                        breaks.push(t);
                        t = t.saturating_add(step);
                    }
                }
            }
        }

        for ducker in duckers {
            if let Some(spans) = &ducker.spans {
                breaks.extend(speech_breaks(ducker, spans));
                continue;
            }
            breaks.push(ducker.start);
            breaks.push(ducker.start.saturating_add(ducker.duck.attack.max(0)));
            breaks.push(ducker.end);
            breaks.push(ducker.end.saturating_add(ducker.duck.release.max(0)));
        }

        breaks.retain(|t| *t >= extent_start && *t <= extent_end);
        breaks.sort_unstable();
        breaks.dedup();
        breaks
    }

    /// The clip's audio props as they stand outside its audio actions: its
    /// own, then those in force once each such action has ended — one entry
    /// per distinct pair of fades, which is all `breakpoints` reads of them.
    fn settled_fades(&self, clip: &Clip) -> Vec<AudioProps> {
        let fades = |p: &AudioProps| (p.fade_in, p.fade_in_shape, p.fade_out, p.fade_out_shape);
        let mut out = vec![clip.audio.unwrap_or_default()];
        for action in &clip.actions {
            if action.duration <= 0 || action.end.get("audio").is_none() {
                continue;
            }
            let after = action.start.saturating_add(action.duration);
            let props = self.audio_props_at(clip, after);
            if !out.iter().any(|p| fades(p) == fades(&props)) {
                out.push(props);
            }
        }
        out
    }

    /// The whole track's gain at one instant: the covering segment's own
    /// gain (0 in a gap) times every ducker's multiplier.
    fn gain_at(&self, voices: &[&Voice<'_>], duckers: &[&Ducker], t: Ticks, side: Side) -> f64 {
        // Segments on one composition track never overlap, so the first
        // covering voice is the only one; `find` on the start-ordered list
        // keeps a hand-written overlap deterministic rather than summing
        // two clips into a gain nobody asked for.
        let mut gain = voices
            .iter()
            .find(|v| covers(v.start, v.end, t, side))
            .map(|v| self.voice_gain(v, t, side))
            .unwrap_or(0.0);
        for ducker in duckers {
            gain *= duck_gain(ducker, t, side);
        }
        gain
    }

    /// One voice's gain: its clip's own, times that of every nest clip it is
    /// inside. Turning a nest down turns everything in it down, and muting
    /// one silences everything in it — which falls out of the product rather
    /// than needing a rule of its own.
    fn voice_gain(&self, voice: &Voice<'_>, t: Ticks, side: Side) -> f64 {
        let mut gain = 1.0;
        for stage in &voice.stages {
            if gain == 0.0 {
                break;
            }
            gain *= self.stage_gain(stage, t, side);
        }
        gain
    }

    /// One clip's own gain at project time `t`: its evaluated volume shaped
    /// by its fades, times its track's volume (AU-103), or 0 if it is
    /// silenced.
    fn stage_gain(&self, stage: &Stage<'_>, t: Ticks, side: Side) -> f64 {
        let clip = stage.clip;
        if !clip.enabled.audio {
            return 0.0;
        }
        // A muted TRACK — or one a solo elsewhere has silenced — still gets
        // its segments in the composition: the plan does not change when
        // the user unmutes or un-solos (spec §7.2), so the silence has to
        // show up here, as a zero envelope.
        if stage.track_muted {
            return 0.0;
        }

        let clip_t = t.saturating_sub(stage.origin);
        let props = self.audio_props_at(clip, clip_t);
        if props.muted {
            return 0.0;
        }
        // The NaN branch is unreachable defence: JSON carries no NaN, a
        // base volume out of range is refused by `check_audio`, and the
        // actions path has already run `clamp_audio`, which maps NaN to 1.
        // Its 0 is the gain of a silenced clip, a different question from
        // a prop's neutral.
        let mut gain = if props.volume.is_finite() {
            props.volume.clamp(0.0, MAX_GAIN)
        } else {
            0.0
        };

        // Fades are ramps from 0 and to 0 at the clip's OWN edges, in clip
        // time, so they follow the clip when it moves and shrink with a
        // trim only when the user shortens them. A fade longer than the
        // clip, or a pair that overlaps, multiplies — the honest reading of
        // "both are in effect here" and a dip rather than a discontinuity.
        if props.fade_in > 0 && clip_t < props.fade_in {
            let u = (clip_t.max(0) as f64 / props.fade_in as f64).clamp(0.0, 1.0);
            gain *= props.fade_in_shape.gain(u);
        }
        let fade_out_start = clip.duration.saturating_sub(props.fade_out.max(0));
        if props.fade_out > 0 && clip_t > fade_out_start {
            let remaining = clip.duration.saturating_sub(clip_t).max(0) as f64;
            gain *= props
                .fade_out_shape
                .gain((remaining / props.fade_out as f64).clamp(0.0, 1.0));
        }

        gain * stage.track_gain * self.crossfade_gain(stage, t, side)
    }

    /// The clip's audio props at a clip time, through its actions.
    ///
    /// The fast path matters: [`Project::audio_ramps`] asks for this at
    /// every breakpoint, and a clip with no actions has the same props at
    /// all of them, so the serialize/deserialize round trip in
    /// `evaluate_clip` is skipped entirely for the common case.
    fn audio_props_at(&self, clip: &Clip, clip_t: Ticks) -> AudioProps {
        if clip.actions.is_empty() {
            return clip.audio.unwrap_or_default();
        }
        self.evaluate_clip(clip, clip_t).audio
    }
}
