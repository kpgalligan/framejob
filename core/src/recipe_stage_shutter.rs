//! A 3D level's shutter (spec §7.3, §11 ST-4 and ST-12 as amended at ST5):
//! whether a clip is filmed at an instant ([`Project::films`]), the clip
//! times its camera is sampled at ([`Project::stage_shutter`]), and the
//! sixteen sub-frame shots a level lists when its camera or its placement
//! moves across them ([`Project::level_shutter`]).
//!
//! ### The shutter
//!
//! The shutter is the LEVEL's clip's — a nest level's, the nest clip's: its
//! fraction is that clip's evaluated `video.motion_blur` at the instant,
//! only when its evaluated stage's `dof` is `accumulated` (the gathered
//! method draws no camera blur); its times are the clip's clip time plus
//! `motion_blur.rs`'s centred offsets at the canvas's rate, each clamped
//! into the clip's `[0, duration − 1]`. It reads no instance, so every layer
//! of a nest and a routed dissolve's partner get one answer.
//!
//! ### Neutral over the shutter (ST-4 as amended at ST5)
//!
//! A clip with a base stage, not an adjustment clip, is filmed when its
//! evaluated stage is not neutral at the instant, or, when the shutter
//! applies, its camera is not neutral at any of its times — so a move that
//! starts inside the shutter is filmed (and blurred) from its first frame.
//! The look is the instant's (ST-4 as amended at ST6): a look that moves
//! only inside the shutter does not film. What it answers is always the
//! instant's stage.
//!
//! ### The shots
//!
//! One [`StageShot`] per time: the camera, the focal and the aperture of the
//! stage evaluated there, and, for a level that entered a nest clip, its
//! container's placement (`frame`) at the matching project time, so the
//! flat nests (or the outer card's nest clip) moving around it blur it too.
//! When every shot equals the first the level lists one camera, the
//! instant's, exactly as without blur.

use crate::edit_adjustment::is_adjustment;
use crate::model::{Clip, Project, Stage, StageDof, VideoProps};
use crate::motion_blur::shutter_offsets;
use crate::nest::{Frame, Instance};
use crate::recipe_blur::same_place;
use crate::stage_camera::{aperture, camera, focal, Camera};
use crate::time::Ticks;

/// One sub-frame shot of a level (module doc): its camera, its lens in
/// frame widths, its opening's radius in card mm, and its container's
/// placement (`None` on a level that entered no nest clip).
#[derive(Debug, Clone, Copy)]
pub(crate) struct StageShot {
    pub camera: Camera,
    pub focal: f64,
    pub aperture: f64,
    pub frame: Option<Frame>,
}

impl StageShot {
    /// Whether two shots film alike: the camera by `==`, the focal and the
    /// aperture exactly, the placement by `same_place` (two `None`s equal).
    fn same(&self, other: &StageShot) -> bool {
        self.camera == other.camera
            && self.focal == other.focal
            && self.aperture == other.aperture
            && match (&self.frame, &other.frame) {
                (None, None) => true,
                (Some(a), Some(b)) => same_place(a, b),
                _ => false,
            }
    }
}

/// A level's sub-frame shots, one per shutter time, and the smallest framing
/// over them (ST-10's doubling reads it).
pub(crate) struct LevelShutter {
    pub shots: Vec<StageShot>,
    pub framing: f64,
}

impl Project {
    /// `clip`'s evaluated stage at clip time `clip_t` when it is filmed
    /// (module doc): `None` without evaluating when its base has no stage,
    /// and for an adjustment clip, which the ops refuse.
    pub(crate) fn films(&self, clip: &Clip, clip_t: Ticks) -> Option<Stage> {
        clip.video.as_ref()?.stage.as_ref()?;
        if is_adjustment(clip) {
            return None;
        }
        let video = self.evaluate_clip(clip, clip_t).video;
        let stage = video.stage?;
        if !stage.is_neutral() {
            return Some(stage);
        }
        let shutter = self.stage_shutter(clip, clip_t, &video)?;
        shutter
            .iter()
            .any(|&time| {
                self.evaluate_clip(clip, time)
                    .video
                    .stage
                    .is_some_and(|sampled| !sampled.camera_is_neutral())
            })
            .then_some(stage)
    }

    /// The clip times `clip`'s camera is sampled at around `clip_t`, from
    /// its evaluated `video` there (module doc): `None` when `motion_blur`
    /// is not above 0 (NaN included), and when the stage is absent or its
    /// method is `gathered`.
    pub(crate) fn stage_shutter(
        &self,
        clip: &Clip,
        clip_t: Ticks,
        video: &VideoProps,
    ) -> Option<Vec<Ticks>> {
        let fraction = video.motion_blur;
        if fraction.is_nan() || fraction <= 0.0 {
            return None;
        }
        if video.stage.as_ref()?.dof == StageDof::Gathered {
            return None;
        }
        let (offsets, _) = shutter_offsets(self.canvas.fps, fraction);
        let last = clip.duration.saturating_sub(1).max(0);
        Some(
            offsets
                .into_iter()
                .map(|offset| clip_t.saturating_add(offset).clamp(0, last))
                .collect(),
        )
    }

    /// The sub-frame shots of the level whose clip is `clip` at walk-level
    /// `k` of `instance` (its outer level at walk-level `outer`), its
    /// container `size` pixels, at project time `t` and clip time `clip_t`:
    /// `None` without a shutter, and when every shot equals the first.
    #[allow(clippy::too_many_arguments)]
    pub(crate) fn level_shutter(
        &self,
        instance: &Instance<'_>,
        clip: &Clip,
        clip_t: Ticks,
        t: Ticks,
        outer: Option<usize>,
        k: usize,
        size: (f64, f64),
    ) -> Option<LevelShutter> {
        let video = self.evaluate_clip(clip, clip_t).video;
        let times = self.stage_shutter(clip, clip_t, &video)?;
        let entered = outer.is_some() || k > 0;
        let mut framing = f64::INFINITY;
        let shots: Vec<StageShot> = times
            .iter()
            .map(|&time| {
                let stage = self
                    .evaluate_clip(clip, time)
                    .video
                    .stage
                    .unwrap_or_default();
                framing = framing.min(stage.framing);
                let at = t.saturating_add(time.saturating_sub(clip_t));
                StageShot {
                    camera: camera(&stage, size),
                    focal: focal(&stage),
                    aperture: aperture(&stage),
                    frame: entered.then(|| self.frame_in(instance, outer, k, at)),
                }
            })
            .collect();
        let first = shots.first()?;
        if shots.iter().all(|shot| shot.same(first)) {
            return None;
        }
        Some(LevelShutter { shots, framing })
    }
}
