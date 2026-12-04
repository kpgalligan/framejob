//! A layer's `source` and `source_size` — every `Source` arm, the graphic one calling
//! `recipe_graphic.rs`'s `graphic_source` — moved out of `recipe.rs` whole (a pure move)
//! under road map "stage-3d" ST2's toll T4. Its one caller is `Project::layer` in
//! `recipe.rs`; `content_hash`, `missing_source` and `text_source` are read through
//! `recipe.rs`'s re-exports, so every `crate::recipe::` path holds.

use serde_json::{Map, Value};

use crate::actions::Evaluated;
use crate::evaluate::{json, number, Assignment};
use crate::model::{Project, Source};
use crate::nest::Instance;
use crate::recipe::{content_hash, missing_source, text_source};
use crate::recipe_graphic::graphic_source;
use crate::time::Ticks;

impl Project {
    /// A layer's `source` and `source_size`.
    ///
    /// `track` means "sample composition video track N", the id the plan
    /// gave this clip; `image` means "decode this media with ImageIO";
    /// `text`, `shape` and `graphic` carry the resolved description plus the
    /// content hash Swift caches the rendered texture by; `missing` is the slate
    /// (spec §7.3).
    ///
    /// **The `missing` arms are defensive, not a feature path.** They fire
    /// for a clip whose media id is not in `media[]`, and
    /// [`Project::validate`] refuses exactly that, so no project the FFI
    /// can hand out reaches them. Spec §5.6's missing media is the FILE
    /// being gone with the `media[]` entry intact — the core has no
    /// filesystem, so it cannot see that; Swift substitutes the same
    /// `missing` source when an asset fails to load. Keeping these arms
    /// means one vocabulary for the slate rather than two, and means a
    /// future reader that tolerates a dangling id renders instead of
    /// panicking.
    pub(crate) fn layer_source(
        &self,
        instance: &Instance,
        evaluated: &Evaluated,
        clip_t: Ticks,
        assignment: &Assignment,
    ) -> (Value, Value) {
        let media_size = |media: u32| -> Value {
            match self.media(media) {
                Some(m) => Value::Array(vec![Value::from(m.width), Value::from(m.height)]),
                None => Value::Null,
            }
        };

        let clip = instance.clip;
        match &clip.source {
            Source::Media { media, .. } | Source::Still { media, .. } => {
                // By PATH: two clips may show one nest, and its contents
                // then play twice, on two composition tracks.
                match assignment.video_of.get(&instance.path()) {
                    Some(track_id) => {
                        let mut source = Map::new();
                        source.insert("kind".to_string(), Value::from("track"));
                        source.insert("track_id".to_string(), Value::from(*track_id));
                        (Value::Object(source), media_size(*media))
                    }
                    // Reachable only for media the project does not have:
                    // `drawing_clips` already dropped the clips whose media
                    // exists but carries no video.
                    None => (missing_source(), Value::Null),
                }
            }
            Source::Image { media } => {
                if self.is_missing_media(*media) {
                    return (missing_source(), Value::Null);
                }
                let mut source = Map::new();
                source.insert("kind".to_string(), Value::from("image"));
                source.insert("media".to_string(), Value::from(*media));
                (Value::Object(source), media_size(*media))
            }
            Source::Text => {
                // A text clip with no description is malformed rather than
                // impossible; the defaults keep the recipe renderable.
                let text = evaluated.text.clone().unwrap_or_default();
                // Only the platform can lay text out, so the model has no
                // size to report (spec §5.3, §11).
                (text_source(&text, clip_t, clip.duration), Value::Null)
            }
            Source::Shape => {
                let shape = evaluated.shape.clone().unwrap_or_default();
                let description = json(&shape);
                let mut source = Map::new();
                source.insert("kind".to_string(), Value::from("shape"));
                source.insert("hash".to_string(), Value::from(content_hash(&description)));
                source.insert("shape".to_string(), description);
                let size = Value::Array(vec![number(shape.width), number(shape.height)]);
                (Value::Object(source), size)
            }
            // A nest is never a layer: the walk replaced it with the clips
            // inside it. Only a dangling nest id reaches here, which
            // `drawing_instances` has already dropped, so this arm exists
            // to keep the match exhaustive.
            Source::Nest { .. } => (missing_source(), Value::Null),
            Source::Graphic => graphic_source(clip, evaluated, clip_t, &self.canvas),
            // No picture and no size: the compositor grades the destination
            // with the layer's colour and filters (spec §11 GR-6), weighted
            // by its qualifier, published only when not neutral so an
            // unqualified recipe is what it was (GR-13).
            Source::Adjustment => {
                let mut source = Map::new();
                source.insert("kind".to_string(), Value::from("adjustment"));
                let qualifier = &evaluated.video.qualifier;
                if !qualifier.is_neutral() {
                    source.insert("qualifier".to_string(), json(qualifier));
                }
                (Value::Object(source), Value::Null)
            }
        }
    }
}
