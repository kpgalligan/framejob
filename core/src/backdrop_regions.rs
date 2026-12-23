//! Where a blurred backdrop's regions go (spec §11 #825).
//!
//! [`Project::blurred_copy`] drops the clip's crop and its actions, and both
//! place what `video.obscure` hides: a region is measured from the centre of
//! the CROPPED picture (`model_regions.rs`), and an action may move it. Kept
//! as they were, the copy's regions stood off what they hide, and the
//! backdrop showed it.
//!
//! - **The crop.** Taking off `crop` moves the origin from the cropped
//!   picture's centre to the whole picture's, so every centre gains
//!   `((l − r) ÷ 2, (t − b) ÷ 2)`.
//! - **The actions.** The copy keeps one still region for each: the rectangle
//!   over everywhere it goes, at its greatest amount. Between two settled
//!   states every curve is monotone, so a step is bounded number by number —
//!   the region's place, the crop's shift and the size each between their two
//!   values, whatever the curve does to each of them.
//!
//! A region nothing animates is only moved: its shape, size and feather are
//! the person's.

use crate::actions::ordered_actions;
use crate::model::{Clip, Crop, ObscureKind, ObscureRegion, Project, SpotShape, VideoProps};

/// How far a region's centre moves when `crop` is taken off.
pub(crate) fn uncropped_shift(crop: &Crop) -> (f64, f64) {
    ((crop.l - crop.r) / 2.0, (crop.t - crop.b) / 2.0)
}

/// One region at one settled state, with that state's crop shift.
#[derive(Clone, Copy, PartialEq)]
struct Placed {
    region: ObscureRegion,
    shift: (f64, f64),
}

impl Placed {
    fn pixelates(&self) -> bool {
        self.region.kind == ObscureKind::Pixelate && self.region.amount > 0.0
    }

    /// The region on the uncropped picture.
    fn moved(&self) -> ObscureRegion {
        ObscureRegion {
            x: self.region.x + self.shift.0,
            y: self.region.y + self.shift.1,
            ..self.region
        }
    }
}

impl Project {
    /// `video.obscure` for a copy of `clip` that has neither its crop nor its
    /// actions, `video` being the clip's own base props: what each region
    /// hides at any time of the clip, hidden all through the copy.
    pub(crate) fn backdrop_regions(&self, clip: &Clip, video: &VideoProps) -> Vec<ObscureRegion> {
        // The base, then the state each action settles at, in order.
        let mut states = vec![placed(video)];
        for action in ordered_actions(clip) {
            if action.duration > 0 {
                let end = action.start.saturating_add(action.duration);
                states.push(placed(&self.evaluate_clip(clip, end).video));
            }
        }
        let count = states.iter().map(Vec::len).max().unwrap_or(0);
        // The shader draws ONE kind at a pixel, the one that reaches further,
        // and a full blur can win over a lighter pixelation. A blur grown
        // over a pixelated region would show it, so beside one it pixelates.
        let pixelated = states.iter().flatten().any(Placed::pixelates);
        (0..count)
            .filter_map(|i| {
                let path: Vec<Option<Placed>> = states.iter().map(|s| s.get(i).copied()).collect();
                covering(&path, pixelated)
            })
            .collect()
    }
}

fn placed(video: &VideoProps) -> Vec<Placed> {
    let shift = uncropped_shift(&video.crop);
    let of = |region: &ObscureRegion| Placed {
        region: *region,
        shift,
    };
    video.obscure.iter().map(of).collect()
}

/// The one region that hides, at every moment, what `path` hides: a region's
/// settled states in order, `None` where the list does not reach it. One that
/// anything animates is a pixelation when any region of the clip is.
fn covering(path: &[Option<Placed>], beside_pixelated: bool) -> Option<ObscureRegion> {
    let known: Vec<Placed> = path.iter().flatten().copied().collect();
    let first = known.first()?.moved();
    // The strongest it ever is, and the kind that hides whenever it is ever
    // that: a blur only softens.
    let amount = known.iter().map(|p| p.region.amount).fold(0.0, f64::max);
    // Whether the copy hides more, or longer, than the clip does here.
    let grows = path.iter().any(|p| *p != path[0]);
    let kind = if known.iter().any(Placed::pixelates) || (grows && beside_pixelated) {
        ObscureKind::Pixelate
    } else {
        first.kind
    };
    let still = |p: &Placed| {
        let one = p.moved();
        ObscureRegion {
            kind: first.kind,
            amount: first.amount,
            ..one
        } == first
    };
    if known.iter().all(still) && known.iter().all(|p| p.shift == known[0].shift) {
        return Some(ObscureRegion {
            kind,
            amount,
            ..first
        });
    }

    let mut reach = Reach::NONE;
    for (i, here) in path.iter().enumerate() {
        // Each step from one settled state to the next, and the last alone.
        let next = path.get(i + 1).copied().flatten();
        let step: Vec<Placed> = [*here, next].into_iter().flatten().collect();
        reach.take(&step);
    }
    // The hardest edge it ever has, all of it outside that reach.
    let feather = known.iter().map(|p| p.region.feather);
    let feather = feather.fold(f64::MAX, f64::min);
    Some(ObscureRegion {
        shape: SpotShape::Rect,
        x: (reach.left + reach.right) / 2.0,
        y: (reach.top + reach.bottom) / 2.0,
        width: reach.right - reach.left + feather,
        height: reach.bottom - reach.top + feather,
        feather,
        kind,
        amount,
    })
}

/// Where a region hides anything on the uncropped picture, grown step by step.
struct Reach {
    left: f64,
    top: f64,
    right: f64,
    bottom: f64,
}

impl Reach {
    const NONE: Reach = Reach {
        left: f64::MAX,
        top: f64::MAX,
        right: f64::MIN,
        bottom: f64::MIN,
    };

    /// Everywhere a region can be while it goes between the states of `step`.
    fn take(&mut self, step: &[Placed]) {
        if step.is_empty() {
            return;
        }
        let span = |of: &dyn Fn(&Placed) -> f64| {
            step.iter()
                .map(of)
                .fold((f64::MAX, f64::MIN), |(a, b), v| (a.min(v), b.max(v)))
        };
        let (x, dx) = (span(&|p| p.region.x), span(&|p| p.shift.0));
        let (y, dy) = (span(&|p| p.region.y), span(&|p| p.shift.1));
        // Half the size, and as far past it as the feather's mask is above 0:
        // half the feather, but further along an ellipse's long axis, where
        // the shader's `regionMask` is not a true distance. Its value is at
        // least (r − 1) × the short half, r being 1 on the outline.
        let (width, height) = (span(&|p| p.region.width), span(&|p| p.region.height));
        let short = width.0.min(height.0);
        let soft = span(&|p| p.region.feather).1;
        let round = step.iter().any(|p| p.region.shape == SpotShape::Ellipse);
        let past = |size: f64| {
            if round && short > 0.0 {
                soft / 2.0 * (size / short).max(1.0)
            } else {
                soft / 2.0
            }
        };
        let half_width = width.1 / 2.0 + past(width.1);
        let half_height = height.1 / 2.0 + past(height.1);
        self.left = self.left.min(x.0 + dx.0 - half_width);
        self.right = self.right.max(x.1 + dx.1 + half_width);
        self.top = self.top.min(y.0 + dy.0 - half_height);
        self.bottom = self.bottom.max(y.1 + dy.1 + half_height);
    }
}
