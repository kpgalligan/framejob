//! What a clip's written filters draw from at one instant: a recipe layer's
//! `filter_frame` (spec §7.3, §11 WF-25). [`Project::filter_frame`] decides
//! whether a layer has one and works its numbers out; `recipe_layer.rs`'s
//! `object_with` writes them, and the clip's `custom` entries with them.
//!
//! The frame count is `time.rs`'s [`frames_between`], between two positions
//! in project time: counted from a difference of ticks it would repeat one
//! frame and skip the next at a rate whose frame is not a whole number of
//! ticks (spec §11 #42).

use crate::model::{FilterKind, Project, Source, VideoProps};
use crate::nest::Instance;
use crate::recipe_hash::fnv1a;
use crate::time::{frames_between, Ticks};

/// The side a filter's lengths are written against: `unit` is 1 on a picture
/// whose shorter side is this.
const UNIT_SIDE: f64 = 1080.0;

/// A layer's `filter_frame` before the picture's size is known.
pub(crate) struct FilterFrame {
    /// Whole frames of the canvas's grid since the clip's first, 0 or more.
    pub frame: i64,
    /// `frame` in seconds at the canvas's rate.
    pub time: f64,
    /// Below 2^24, so a 32-bit float holds it exactly.
    pub seed: u32,
    /// Whether the clip shows a file's picture, whose own size then gives the
    /// `unit`.
    pub picture: bool,
    /// The `unit` of the canvas the clip is placed in: a text, shape or
    /// graphic clip's, and a picture's whose size is not known.
    pub container_unit: f64,
}

/// The `unit` of a picture or a canvas `width` by `height`.
pub(crate) fn unit_of(width: f64, height: f64) -> f64 {
    width.min(height) / UNIT_SIDE
}

/// A seed from an instance's path: the same at every frame, another for each
/// clip and for each time a nest is shown.
pub(crate) fn path_seed(path: &[u32]) -> u32 {
    let bytes: Vec<u8> = path.iter().flat_map(|id| id.to_le_bytes()).collect();
    let hash = fnv1a(&bytes);
    ((hash ^ (hash >> 24) ^ (hash >> 48)) & 0xFF_FFFF) as u32
}

impl Project {
    /// What `instance`'s written filters draw from at PROJECT time `t`, or
    /// `None` when `video`, its evaluated props, holds none. An adjustment
    /// clip's never does: the evaluator drops it (`clamp_adjustment`, spec §11
    /// WF-19 (a)).
    pub(crate) fn filter_frame(
        &self,
        instance: &Instance,
        t: Ticks,
        video: &VideoProps,
    ) -> Option<FilterFrame> {
        let written = video.filters.iter().any(|f| f.kind == FilterKind::Custom);
        if !written {
            return None;
        }
        let fps = self.canvas.fps;
        // An origin off the grid has its first boundary after it, so the
        // part of a frame before that is still frame 0.
        let frame = frames_between(instance.origin, t, fps).max(0);
        let (width, height) = self.container(&instance.inside);
        Some(FilterFrame {
            frame,
            time: frame as f64 / fps.as_f64(),
            seed: path_seed(&instance.path()),
            picture: matches!(
                instance.clip.source,
                Source::Media { .. } | Source::Still { .. } | Source::Image { .. }
            ),
            container_unit: unit_of(width, height),
        })
    }
}
