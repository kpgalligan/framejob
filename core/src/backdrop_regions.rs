//! Where a blurred backdrop's regions go (spec §11 #825).
//!
//! [`Project::blurred_copy`] drops the clip's crop and its actions. The crop
//! does not place what `video.obscure` hides (`model_regions.rs`, #827); an
//! action may move it, and kept as it was the copy's region then stood off
//! what the clip hides, and the backdrop showed it.
//!
//! The copy keeps one still region for each: the rectangle over everywhere it
//! goes, at its greatest amount. Between two settled states every curve is
//! monotone, so a step is bounded number by number — the region's place and
//! its size each between their two values, whatever the curve does to each of
//! them.
//!
//! A region nothing animates keeps every number it has.

use crate::actions::ordered_actions;
use crate::model::{Clip, ObscureKind, ObscureRegion, Project, SpotShape, VideoProps};

fn pixelates(region: &ObscureRegion) -> bool {
    region.kind == ObscureKind::Pixelate && region.amount > 0.0
}

impl Project {
    /// `video.obscure` for a copy of `clip` that has neither its crop nor its
    /// actions, `video` being the clip's own base props: what each region
    /// hides at any time of the clip, hidden all through the copy.
    pub(crate) fn backdrop_regions(&self, clip: &Clip, video: &VideoProps) -> Vec<ObscureRegion> {
        // The base, then the state each action settles at, in order.
        let mut states = vec![video.obscure.clone()];
        for action in ordered_actions(clip) {
            if action.duration > 0 {
                let end = action.start.saturating_add(action.duration);
                states.push(self.evaluate_clip(clip, end).video.obscure);
            }
        }
        let count = states.iter().map(Vec::len).max().unwrap_or(0);
        // The shader draws ONE kind at a pixel, the one that reaches further,
        // and a full blur can win over a lighter pixelation. A blur grown
        // over a pixelated region would show it, so beside one it pixelates.
        let pixelated = states.iter().flatten().any(pixelates);
        (0..count)
            .filter_map(|i| {
                let path: Vec<Option<ObscureRegion>> =
                    states.iter().map(|s| s.get(i).copied()).collect();
                covering(&path, pixelated)
            })
            .collect()
    }
}

/// The one region that hides, at every moment, what `path` hides: a region's
/// settled states in order, `None` where the list does not reach it. One that
/// anything animates is a pixelation when any region of the clip is.
fn covering(path: &[Option<ObscureRegion>], beside_pixelated: bool) -> Option<ObscureRegion> {
    let known: Vec<ObscureRegion> = path.iter().flatten().copied().collect();
    let first = *known.first()?;
    // The strongest it ever is, and the kind that hides whenever it is ever
    // that: a blur only softens.
    let amount = known.iter().map(|r| r.amount).fold(0.0, f64::max);
    // Whether the copy hides more, or longer, than the clip does here.
    let grows = path.iter().any(|p| *p != path[0]);
    let kind = if known.iter().any(pixelates) || (grows && beside_pixelated) {
        ObscureKind::Pixelate
    } else {
        first.kind
    };
    let still = |one: &ObscureRegion| {
        ObscureRegion {
            kind: first.kind,
            amount: first.amount,
            ..*one
        } == first
    };
    if known.iter().all(still) {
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
        let step: Vec<ObscureRegion> = [*here, next].into_iter().flatten().collect();
        reach.take(&step);
    }
    // The hardest edge it ever has, all of it outside that reach.
    let feather = known.iter().map(|r| r.feather);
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

/// Where a region hides anything on the picture, grown step by step.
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
    fn take(&mut self, step: &[ObscureRegion]) {
        if step.is_empty() {
            return;
        }
        let span = |of: &dyn Fn(&ObscureRegion) -> f64| {
            step.iter()
                .map(of)
                .fold((f64::MAX, f64::MIN), |(a, b), v| (a.min(v), b.max(v)))
        };
        let (x, y) = (span(&|r| r.x), span(&|r| r.y));
        // Half the size, and as far past it as the feather's mask is above 0:
        // half the feather, but further along an ellipse's long axis, where
        // the shader's `regionMask` is not a true distance. Its value is at
        // least (r − 1) × the short half, r being 1 on the outline.
        let (width, height) = (span(&|r| r.width), span(&|r| r.height));
        let short = width.0.min(height.0);
        let soft = span(&|r| r.feather).1;
        let round = step.iter().any(|r| r.shape == SpotShape::Ellipse);
        let past = |size: f64| {
            if round && short > 0.0 {
                soft / 2.0 * (size / short).max(1.0)
            } else {
                soft / 2.0
            }
        };
        let half_width = width.1 / 2.0 + past(width.1);
        let half_height = height.1 / 2.0 + past(height.1);
        self.left = self.left.min(x.0 - half_width);
        self.right = self.right.max(x.1 + half_width);
        self.top = self.top.min(y.0 - half_height);
        self.bottom = self.bottom.max(y.1 + half_height);
    }
}
