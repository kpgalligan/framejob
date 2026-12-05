//! A 3D level's `outline` (spec §7.3, §11 ST-7 as amended at ST7): its
//! card's four corners as its own camera films them, carried outward to the
//! canvas level by level.
//!
//! A level at place j of a layer's chain is composited in the space of the
//! card of the level at place j − 1, and that card is filmed by its own
//! camera; the outermost level is composited on the canvas. So a corner, in
//! level j's container pixels, goes through level j's `frame` into the
//! outer container's pixels, onto the outer card's plane
//! ([`card_point`]), through the outer camera ([`project`]) into the outer
//! container's pixels as filmed, and so on until the outermost `frame`
//! places it on the canvas. A corner not in front of a camera on the way
//! makes the outline `None`. Clip rectangles do not clip it. Its reader is
//! the canvas box of a layer drawn into the level (ST-15 as amended at
//! ST7 (d)).

use crate::model::Project;
use crate::nest::Instance;
use crate::recipe_stage::to_canvas;
use crate::recipe_stage_walk::{walk_clip, Filmed};
use crate::stage_camera::{camera, card_point, focal, outline, project, Camera};
use crate::time::Ticks;

/// One level of a chain as `level_entry` reads it: its container's size,
/// its camera and lens.
struct Level {
    size: (f64, f64),
    camera: Camera,
    focal: f64,
}

impl Project {
    /// The level at walk-level `k` of `instance`, read exactly as
    /// `recipe_stage_walk.rs`'s `level_entry` reads it.
    fn chain_level(&self, instance: &Instance<'_>, k: usize, t: Ticks) -> Option<Level> {
        let (clip, origin) = walk_clip(instance, k)?;
        let stage = self
            .films(clip, t.saturating_sub(origin))
            .unwrap_or_default();
        let size = self.container(instance.inside.get(..k).unwrap_or(&instance.inside));
        Some(Level {
            size,
            camera: camera(&stage, size),
            focal: focal(&stage),
        })
    }

    /// The canvas-pixel outline of the level at `place` of `instance`'s
    /// chain `filmed` at `t` (module doc); for an outermost level, today's
    /// outline bit for bit.
    pub(crate) fn level_outline(
        &self,
        instance: &Instance<'_>,
        filmed: &Filmed,
        place: usize,
        t: Ticks,
    ) -> Option<[(f64, f64); 4]> {
        let canvas = (f64::from(self.canvas.width), f64::from(self.canvas.height));
        let k = *filmed.levels.get(place)?;
        let own = self.chain_level(instance, k, t)?;
        let mut corners = outline(&own.camera, own.focal, own.size)?;
        let mut level = own;
        let mut k_j = k;
        for j in (0..=place).rev() {
            let outer_k = j
                .checked_sub(1)
                .and_then(|up| filmed.levels.get(up).copied());
            let frame = (j > 0 || k_j > 0).then(|| self.frame_in(instance, outer_k, k_j, t));
            let outer = match outer_k {
                Some(up) => Some(self.chain_level(instance, up, t)?),
                None => None,
            };
            let space = outer.as_ref().map_or(canvas, |outer| outer.size);
            let mut next = [(0.0, 0.0); 4];
            for (slot, corner) in next.iter_mut().zip(corners) {
                let placed = to_canvas(corner, frame, level.size, space);
                *slot = match outer.as_ref() {
                    Some(outer) => project(
                        &outer.camera,
                        outer.focal,
                        outer.size,
                        card_point(outer.size, placed),
                    )?,
                    None => placed,
                };
            }
            corners = next;
            match (outer, outer_k) {
                (Some(outer), Some(up)) => {
                    level = outer;
                    k_j = up;
                }
                _ => break,
            }
        }
        Some(corners)
    }
}
