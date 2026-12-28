//! Ripple, insert time, close gap and freeze frame — spec §6 rows
//! `ripple_delete`, `close_gap`, `insert_time` and `freeze_frame`, and the
//! §11 decisions they implement — and the shift the range cuts
//! (`ripple_delete_range`, `ripple_delete_ranges`, `lift_range`) close their
//! hole with; those three and `clear_range` are `edit_range.rs`'s.
//!
//! What separates these from `edit_clip.rs`'s ops is that they move
//! material they were never given: closing or opening a hole in the cut
//! shifts clips the caller did not name, on tracks the caller did not name.
//! Three rules run through all of it (spec §11):
//!
//! 1. **Ripple is timeline-wide.** A ripple shifts every UNLOCKED track,
//!    not only the tracks the removed clips were on — that is the one
//!    behaviour that keeps a music bed in sync with the
//!    picture it was cut to.
//! 2. **Locked tracks never move.** Locking a track is how the user says
//!    "this stays where it is", and it is the only protection from a
//!    timeline-wide shift.
//! 3. **Straddling clips stay put.** A clip that covers a boundary is not
//!    cut by a shift; only clips that begin at or after the boundary move.
//!    Clips never push each other, and a shift never splits anything the
//!    user did not ask to split. So a clip ripple's boundary is never left
//!    inside a surviving neighbour that begins in a removed clip: the span
//!    closes only up to it (spec §11 #601).
//!
//! Everything here is composed from the primitives in `edit_clip.rs` —
//! `split_clips`, `split_under_playhead`, `snapped`, `finish` — rather than
//! restating them, so a split made by a range delete is the same split ⌘T
//! makes.

use std::collections::HashMap;

use crate::cursor_props::with_base_cursor;
use crate::edit_clip::clip_end;
use crate::model::{Clip, Enabled, Project, Source, Transition, TransitionKind, VideoProps};
use crate::outcome::Outcome;
use crate::source_window::source_read_by;
use crate::time::{Ticks, TIMESCALE};

/// Default freeze length (spec §6). Two seconds is long enough for a hold
/// to read as deliberate and short enough that the user trims it rather
/// than deletes it.
const DEFAULT_FREEZE_DURATION: Ticks = 2 * TIMESCALE;

/// A half-open span of project time a ripple removes.
#[derive(Debug, Clone, Copy)]
pub(crate) struct Span {
    pub(crate) start: Ticks,
    pub(crate) end: Ticks,
}

/// The spans merged into disjoint ones, ascending.
///
/// Adjacent spans merge as well as overlapping ones: two clips that meet at
/// a cut leave ONE hole, and shifting twice by two lengths is the same as
/// shifting once by their sum only when the boundaries are handled in one
/// piece. Empty spans are dropped — a zero-length hole moves nothing.
pub(crate) fn union(mut spans: Vec<Span>) -> Vec<Span> {
    spans.sort_by_key(|s| (s.start, s.end));
    let mut out: Vec<Span> = Vec::new();
    for span in spans {
        if span.end <= span.start {
            continue;
        }
        match out.last_mut() {
            Some(last) if span.start <= last.end => last.end = last.end.max(span.end),
            _ => out.push(span),
        }
    }
    out
}

/// THE locked-track refusal, written once (spec §5.5, deepening D2·3).
///
/// The ops that refuse over a lock — `close_gap` and `insert_clip` on their
/// destination track, `add_transition`'s ripple form on the incoming clip's
/// track, `retime_range`, `copy_pieces` on its destination and `lift_range`
/// on a track it is given (spec §11 #602) — each have their own consequence
/// to report, so `what` is the clause after the comma. What every caller
/// acts on is the same: the id of the track to unlock.
pub(crate) fn locked_track(track: u32, what: &str) -> String {
    format!("track {track} is locked, so {what}")
}

/// The ids of every track a timeline-wide shift may touch.
pub(crate) fn unlocked_tracks(project: &Project) -> Vec<u32> {
    project
        .tracks
        .iter()
        .filter(|t| !t.locked)
        .map(|t| t.id)
        .collect()
}

/// What a shift at `from` moves: every clip on an unlocked track starting
/// at or after `from` (rule 3: a straddler stays), and each one's linked
/// partner on an unlocked track, whatever its start (spec §11 AU-91).
pub(crate) fn shifted(project: &Project, from: Ticks) -> Vec<u32> {
    let unlocked = unlocked_tracks(project);
    let mut out: Vec<u32> = Vec::new();
    for clip in project.clips.iter().filter(|c| c.start >= from) {
        let partner = project.partner(clip.id).map(|p| (p.id, p.track));
        for (id, track) in [Some((clip.id, clip.track)), partner].into_iter().flatten() {
            if unlocked.contains(&clip.track) && unlocked.contains(&track) && !out.contains(&id) {
                out.push(id);
            }
        }
    }
    out
}

/// THE shift primitive: exactly [`shifted`]'s clips move by `delta`, in
/// place. Ripple, the range form and insert time differ only in what they
/// compute for `from` and `delta`. `Some` refusal, nothing moved, when a
/// partner leading its clip would start before 0; the caller answers it as
/// [`Outcome::Refused`] (a ripple closes fully or not at all).
pub(crate) fn shift_clips(project: &mut Project, from: Ticks, delta: Ticks) -> Option<String> {
    if delta == 0 {
        return None;
    }
    let moving = shifted(project, from);
    for id in &moving {
        let Some(clip) = project.clip(*id) else {
            continue;
        };
        if clip.start.saturating_add(delta) < 0 {
            if let Some(partner) = project.partner(*id) {
                return Some(format!(
                    "clip {id} would start before 0: it leads its linked clip {} by {} ticks",
                    partner.id,
                    partner.start.saturating_sub(clip.start)
                ));
            }
        }
    }
    for clip in project.clips.iter_mut() {
        if moving.contains(&clip.id) {
            // Saturating and floored: a caller's delta can never push a
            // clip to a negative start, which `validate` rejects.
            clip.start = clip.start.saturating_add(delta).max(0);
        }
    }
    None
}

// ---- the ops -------------------------------------------------------------

impl Project {
    /// Removes the named clips and closes the holes they leave: for each
    /// removed span, every clip on an UNLOCKED track that starts at or
    /// after the span's end shifts left by the span's length (spec §6).
    ///
    /// The spans are the union of the removed clips' spans and are
    /// processed RIGHT TO LEFT, because shifting for an earlier span moves
    /// the clips a later span's bounds were computed against.
    ///
    /// **A span ends where its first surviving neighbour begins** (spec
    /// §11 #601): a clip that begins strictly inside a removed clip on that
    /// clip's own unlocked track — a transition out of it — would straddle
    /// the hole and stay while the clip after it slid underneath, so the
    /// span closes only up to the earliest such start (`closing_end`),
    /// every unlocked track by that one amount. A removed clip on a locked
    /// track pulls nothing back: its neighbour cannot move.
    ///
    /// **Refused, nothing removed, when a track the shift moved breaks the
    /// overlap rule**, in the rule's own sentence, as `close_gap` is: a
    /// clip on another track can still slide under one that straddles the
    /// span, and a neighbour can be too short for the overlap it inherits
    /// at the span's start. Only the moved tracks are judged (#427 (b)).
    ///
    /// The named clips are removed whether or not their track is locked —
    /// the caller named them — while the lock decides only what may SHIFT.
    /// Each one's linked partner on an unlocked track goes too (AU-91).
    ///
    /// Markers do not move. A ripple can remove several spans, and a marker
    /// inside one of them has no moment left to name and nowhere to go that
    /// is not already taken by another marker; leaving every mark in place
    /// is visible and fixable, where a silent drop is not. (`insert_time`
    /// is the opposite case — one point, one length, no collision possible
    /// — and does move them.)
    ///
    /// `Err` on an unknown clip id; an identity for an empty selection.
    pub fn ripple_delete(&self, clips: &[u32]) -> Result<Outcome, String> {
        let selection = self.selected_clips(&self.with_links(clips)?)?;
        if selection.is_empty() {
            return Ok(Outcome::Identity);
        }
        let ids: Vec<u32> = selection.iter().map(|c| c.id).collect();
        let spans = union(
            selection
                .iter()
                .map(|c| Span {
                    start: c.start,
                    end: clip_end(c),
                })
                .collect(),
        );
        // Every end is read off the project as the caller saw it, as the
        // spans are: a span's neighbours begin inside it, and the shift of a
        // span to its right moves only what starts at or after that span's
        // end (and those clips' partners).
        let unlocked = unlocked_tracks(self);
        let ends: Vec<Ticks> = spans
            .iter()
            .map(|span| self.closing_end(*span, &selection, &unlocked))
            .collect();

        let mut next = self.clone();
        next.clips.retain(|c| !ids.contains(&c.id));
        for (span, end) in spans.iter().zip(&ends).rev() {
            if let Some(why) = shift_clips(&mut next, *end, span.start.saturating_sub(*end)) {
                return Ok(Outcome::Refused(why));
            }
        }
        // The backstop, `close_gap`'s: each track holding a clip the shifts
        // moved, judged whole, in the project's track order.
        let was: HashMap<u32, Ticks> = self.clips.iter().map(|c| (c.id, c.start)).collect();
        let moved: Vec<u32> = next
            .clips
            .iter()
            .filter(|c| was.get(&c.id).is_some_and(|start| *start != c.start))
            .map(|c| c.track)
            .collect();
        for track in next.tracks.iter().filter(|t| moved.contains(&t.id)) {
            if let Err(why) = next.check_overlap_rule(&[], track.id, &[]) {
                return Ok(Outcome::Refused(why));
            }
        }
        // A shift can slide a clip onto a straddling neighbour on another
        // track; an overlap IS a transition, so give the newcomer the
        // default rather than leaving two stacked layers.
        let unlocked = unlocked_tracks(&next);
        self.finish_placement(next, &unlocked)
    }

    /// Where a ripple's merged `span` closes to (spec §11 #601): the
    /// earliest start of a clip NOT removed that begins strictly inside a
    /// removed clip of the span, on that clip's own unlocked track; else the
    /// span's own end. One end for the whole span, the first winning, so
    /// every track shifts by one amount: a later end is exactly the overlap
    /// this rule exists to prevent (the earlier neighbour stays and the clip
    /// after it slides under it), where an earlier one leaves at most a gap.
    fn closing_end(&self, span: Span, removed: &[&Clip], unlocked: &[u32]) -> Ticks {
        let inside = |c: &Clip| span.start <= c.start && clip_end(c) <= span.end;
        removed
            .iter()
            .filter(|r| inside(r) && unlocked.contains(&r.track))
            .flat_map(|r| {
                self.clips.iter().filter(move |n| {
                    n.track == r.track
                        && r.start < n.start
                        && n.start < clip_end(r)
                        && !removed.iter().any(|x| x.id == n.id)
                })
            })
            .map(|n| n.start)
            .min()
            .unwrap_or(span.end)
    }

    /// Closes the empty span on `track` that contains `at`: everything from
    /// the far side of it, on every unlocked track, moves left by the gap's
    /// length (spec §6).
    ///
    /// The gap is bounded by the nearest clip edges ON `track` — the last
    /// end at or before `at`, or 0 when nothing precedes it, and the first
    /// start after it. A playhead ON a clip is not in a gap, and a gap with
    /// nothing after it is not one to close: both refuse, naming the clip or
    /// the track (spec §11 #88).
    ///
    /// The shift is the ripple's, timeline-wide over unlocked tracks with
    /// straddlers staying put, so the material that follows the gap keeps
    /// its relative timing on every track. **A locked `track` refuses in
    /// [`locked_track`]'s words**: its own clips are the ones that would not
    /// move, and closing a gap by shifting everything except the track the
    /// gap is on is not what anyone asked for.
    ///
    /// **Refuses when the shift would break the overlap rule** anywhere it
    /// moved something, rather than closing as far as it can. A gap closes
    /// fully or not at all: a partial close leaves the user looking at a
    /// smaller gap with no way to tell whether the op ran.
    ///
    /// Markers do not move, as they do not for any other ripple (only
    /// `insert_time`, where no collision is possible, moves them).
    ///
    /// `Err` for an unknown track.
    pub fn close_gap(&self, track: u32, at: Ticks) -> Result<Outcome, String> {
        if self.require_track(track)?.locked {
            return Ok(Outcome::Refused(locked_track(
                track,
                "the gap on it cannot be closed",
            )));
        }
        let at = self.snapped(at).max(0);
        let ordered = self.clips_on_track(track);
        if let Some(on) = ordered.iter().find(|c| c.start <= at && at < clip_end(c)) {
            return Ok(Outcome::Refused(format!(
                "clip {} runs from {} to {} on track {track}, so {at} is not in a gap",
                on.id,
                on.start,
                clip_end(on)
            )));
        }
        let start = ordered
            .iter()
            .map(|c| clip_end(c))
            .filter(|end| *end <= at)
            .max()
            .unwrap_or(0);
        let Some(end) = ordered.iter().map(|c| c.start).filter(|s| *s > at).min() else {
            return Ok(Outcome::Refused(format!(
                "no clip on track {track} starts after {at}, so there is no gap to close"
            )));
        };
        if end <= start {
            return Ok(Outcome::Identity);
        }

        // Only the tracks something actually moves on can gain an overlap,
        // and only those are checked: a rule violation elsewhere is not
        // this op's to report, and refusing over one would make a gap
        // uncloseable for a reason the user cannot see.
        let mut touched: Vec<u32> = Vec::new();
        for clip in shifted(self, end).iter().filter_map(|id| self.clip(*id)) {
            if !touched.contains(&clip.track) {
                touched.push(clip.track);
            }
        }

        let mut next = self.clone();
        if let Some(why) = shift_clips(&mut next, end, start.saturating_sub(end)) {
            return Ok(Outcome::Refused(why));
        }
        for id in &touched {
            if let Err(why) = next.check_overlap_rule(&[], *id, &[]) {
                return Ok(Outcome::Refused(why));
            }
        }
        self.finish_placement(next, &touched)
    }

    /// Opens `length` of empty time at `at`: every clip on an unlocked
    /// track that starts at or after `at` shifts right, and straddling
    /// clips stay put (spec §6).
    ///
    /// Markers at or after `at` shift too. A marker names a moment in the
    /// CUT — "the intro ends here" — not a wall-clock time, so material
    /// inserted before it must carry it along; a marker left behind would
    /// point at whatever the insert pushed under it. No marker can collide:
    /// every mark at or after `at` moves by the same length, and the ones
    /// before it never reach `at`.
    ///
    /// **Refused, nothing moved, when a linked partner that starts before `at`
    /// would land on a clip that stays**, in THE overlap rule's sentence (spec
    /// §11 #768): it moves with its clip (AU-91), and only it can come closer
    /// to anything, every other moved clip going away from what stays. An
    /// overlap the rule allows gets its transition, as `close_gap`'s does.
    ///
    /// `Err` for a length still negative after snapping; an identity for zero.
    pub fn insert_time(&self, at: Ticks, length: Ticks) -> Result<Outcome, String> {
        let at = self.snapped(at).max(0);
        let length = self.snapped(length);
        if length < 0 {
            return Err(format!("insert length must not be negative, not {length}"));
        }
        if length == 0 {
            return Ok(Outcome::Identity);
        }

        // The tracks of the partners that start before `at` and move all the same.
        let mut led: Vec<u32> = Vec::new();
        for clip in shifted(self, at).iter().filter_map(|id| self.clip(*id)) {
            if clip.start < at && !led.contains(&clip.track) {
                led.push(clip.track);
            }
        }

        let mut next = self.clone();
        // A positive shift has no floor to refuse.
        let _ = shift_clips(&mut next, at, length);
        for marker in next.markers.iter_mut() {
            if marker.time >= at {
                marker.time = marker.time.saturating_add(length);
            }
        }
        for track in &led {
            if let Err(why) = next.check_overlap_rule(&[], *track, &[]) {
                return Ok(Outcome::Refused(why));
            }
        }
        self.finish_placement(next, &led)
    }

    /// Holds the frame under `at` for `duration` (default two seconds),
    /// spec §6.
    ///
    /// The three-op composition IS the definition: **split** the clip at
    /// `at`, **insert time** so `duration` of empty timeline opens across
    /// every unlocked track — which is what keeps the rest of the cut in
    /// sync with the hold (spec §11) — and then fill the hole this clip's
    /// track now has with a `still` naming the source time that was under
    /// the playhead. No image is extracted: a still is one source frame
    /// scaled in the composition (spec §11).
    ///
    /// The source time is `in + (at - start) × speed`, clamped inside the
    /// media so the still names a frame that exists. The still carries the
    /// clip's video properties EVALUATED at the cut, not its base ones: the
    /// frozen frame must sit exactly where the frame it froze sat, and an
    /// action may have been moving it. For the same reason the still gets
    /// no actions — the state it froze at is baked into its base props, and
    /// a copied action would animate away from the frame the cut matched.
    ///
    /// `Err` for an unknown clip, a non-media source, an `at` outside the
    /// clip, or a duration under one frame; refused, in the rule's own
    /// sentence, if the still would break the overlap rule or the room it
    /// needs cannot be made (`insert_time`).
    pub fn freeze_frame(
        &self,
        clip: u32,
        at: Ticks,
        duration: Option<Ticks>,
    ) -> Result<Outcome, String> {
        let target = self.require_clip(clip)?.clone();
        let Source::Media { media, r#in, .. } = target.source else {
            return Err(format!("clip {clip} is not a media clip"));
        };
        // A clip with no video props draws nothing, so there is no frame to
        // hold — the same "presence of the group is the aspect" rule the
        // property patches use.
        if target.video.is_none() {
            return Err(format!("clip {clip} has no video properties"));
        }

        let at = self.snapped(at);
        if at < target.start || at > clip_end(&target) {
            return Err(format!("clip {clip} does not cover {at}"));
        }
        let frame = self.frame();
        let duration = match duration {
            None => self.default_length(DEFAULT_FREEZE_DURATION),
            Some(given) => {
                let snapped = self.snapped(given);
                if snapped < frame {
                    return Err(format!(
                        "freeze duration must be at least one frame ({frame} ticks), not {given}"
                    ));
                }
                snapped
            }
        };

        let clip_t = at.saturating_sub(target.start);
        // The source the clip has read by the cut: through its map on a
        // ramped clip, the tick a split's two halves meet at (spec §11
        // SR-18 (f)).
        let source_at = r#in.saturating_add(source_read_by(&target, clip_t)).max(0);
        // The clamp only has to keep the still's source time inside the
        // media, which is `source_window.rs`'s `last_still_time`; a media
        // the project does not have cannot bound anything.
        let limit = self
            .media(media)
            .map_or(source_at, |m| self.last_still_time(m));
        let source_at = source_at.clamp(0, limit);

        let video = with_base_cursor(
            self.evaluate_clip(&target, clip_t).video,
            target.video.as_ref(),
        );
        let mut next = match self.split_clips(&[clip], at)? {
            Outcome::Applied(split) => split,
            // The playhead sat on a clip boundary: nothing to cut, and the
            // freeze still has somewhere to go.
            Outcome::Identity => self.clone(),
            Outcome::Refused(why) => return Ok(Outcome::Refused(why)),
        };
        match next.insert_time(at, duration)? {
            Outcome::Applied(inserted) => next = inserted,
            Outcome::Identity => {}
            Outcome::Refused(why) => return Ok(Outcome::Refused(why)),
        }

        let still = Clip {
            // A held frame has no sound, so the audio side is off and there
            // are no audio props to carry.
            enabled: Enabled {
                video: true,
                audio: false,
            },
            // A still is a NEW clip with new ends, so it does not inherit
            // the preset anchored to the ones it was taken from (format
            // version 8): a freeze taken mid-arrival would otherwise arrive
            // again, and one taken anywhere at all would carry a departure
            // onto a frame that is meant to hold. The evaluated placement
            // it keeps is the un-moved one — `evaluate_clip` never applies
            // motion — so the still sits exactly where the inspector said
            // the clip was, which is the documented jump (road map 5 §5h).
            video: Some(VideoProps {
                motion: None,
                ..video
            }),
            ..Clip::placed(
                next.allocate_id(),
                target.track,
                at,
                duration,
                Source::Still {
                    media,
                    at: source_at,
                },
            )
        };
        if let Err(why) = next.check_overlap_rule(std::slice::from_ref(&still), still.track, &[]) {
            return Ok(Outcome::Refused(why));
        }
        let id = still.id;
        next.clips.push(still);
        // At the first frame of a clip that dissolves in, the still takes that
        // clip's place in the overlap, and an overlap is a transition (#768).
        // The still alone: an overlap elsewhere here is as the person left it.
        if next.overlap_before(id).is_some() {
            if let Some(slot) = next.clip_mut(id) {
                slot.transition_in = Some(Transition::minted(TransitionKind::default()));
            }
        }
        self.finish(next)
    }
}
