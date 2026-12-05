//! Which walk-levels of each covering instance are filmed in 3D at one
//! instant, the levels they make, and the split of opacity, matte cut,
//! transition and blend between a layer and its levels (spec §7.3, §11 ST-7
//! and ST-14 as amended at ST3).
//!
//! ### Walk-levels and chains
//!
//! An instance inside n nest clips has WALK-LEVELS 0…n: w < n is the nest
//! clip `inside[w]`, n its own clip, each in the container at depth w.
//! Walk-level w is FILMED at t when that clip's base `video.stage` is
//! present, its evaluated stage at its own clip time is not neutral (ST-4),
//! it is not an adjustment clip, and w is below the walk-level of the matte
//! track the layer is drawn into (a level inside a matte is drawn flat, its
//! stage ignored as its shadow is). The filmed walk-levels k₀ < … < k_m are
//! the instance's CHAIN ([`Filmed`]). A level's key is the instance path's
//! first k + 1 ids, so every layer of one nest clip shares its level; ids
//! are dense from 0, first seen, layers back to front, each chain outermost
//! first.
//!
//! ### Owners
//!
//! Level i OWNS walk-levels (k_{i−1}, k_i] and the layer owns (k_m, n]. Each
//! owner takes the matte groups whose target track lies at a walk-level it
//! owns, the innermost unrouted transition at one, and is forced `normal`
//! when an unrouted transition or a routed dissolve lies at one. Level i is
//! composited in the space of level i − 1's card (the canvas for i = 0) and
//! the layer is drawn in level m's ([`LayerStage::space`]), so a nest level's
//! opacity reaches no inner layer (isolation). A level's entry is read from
//! the first instance of its key that is not drawn into a matte — a member's
//! cut and routed lists stop at its matte — or from its first member when
//! only members reach it; such a level is listed (a matte group in its card
//! names it) and never composited, since no layer's `stage` names it.

use serde_json::{Map, Value};

use crate::audio::Side;
use crate::edit_adjustment::is_adjustment;
use crate::model::{BlendMode, Clip, Project, Stage, STAGE_DOUBLE_BELOW};
use crate::nest::Instance;
use crate::recipe_dissolve::FrameTransitions;
use crate::recipe_matte::FrameMattes;
use crate::recipe_stage::{to_canvas, StageLevel};
use crate::stage_camera::{aperture, camera, focal, outline};
use crate::time::Ticks;

/// One instance's filmed walk-levels, ascending, and the walk-level of the
/// matte track it is drawn into, from which on nothing is filmed.
pub(crate) struct Filmed {
    pub levels: Vec<usize>,
    pub flat_from: Option<usize>,
}

/// One layer's part in the 3D levels: its chain's ids, outermost first; the
/// walk-level of its innermost level, whose card it is drawn on (`None`: the
/// canvas); whether that level is its own clip's; and its own share of the
/// matte (`{into, cut}` or `null`), the transition, and whether it is forced
/// `normal`.
pub(crate) struct LayerStage {
    pub chain: Vec<usize>,
    pub space: Option<usize>,
    pub own: bool,
    pub transition: Value,
    pub matte: Value,
    pub mixed: bool,
}

/// What [`Project::frame_stages`] answers: a [`LayerStage`] per instance,
/// in order, and the recipe's `stages` entries by id.
pub(crate) struct FrameStages {
    pub layer: Vec<LayerStage>,
    pub levels: Vec<Value>,
}

/// Whether walk-level `w` lies in `(from, to]`; `from` `None` is below 0.
fn owns(from: Option<usize>, to: usize, w: usize) -> bool {
    from.is_none_or(|k| w > k) && w <= to
}

/// The clip at walk-level `w` of `instance` and its origin in project time.
fn walk_clip<'a>(instance: &Instance<'a>, w: usize) -> Option<(&'a Clip, Ticks)> {
    match instance.inside.get(w) {
        Some(enclosing) => Some((enclosing.clip, enclosing.origin)),
        None => (w == instance.inside.len()).then_some((instance.clip, instance.origin)),
    }
}

/// The ids of layer `i`'s cut groups whose target lies in `(from, to]`.
fn cut_in(i: usize, from: Option<usize>, to: usize, mattes: &FrameMattes) -> Vec<usize> {
    let ids = mattes
        .layer
        .get(i)
        .and_then(|matte| matte.get("cut"))
        .and_then(Value::as_array)
        .into_iter()
        .flatten()
        .filter_map(Value::as_u64);
    let levels = mattes.cut_levels.get(i).into_iter().flatten();
    ids.zip(levels)
        .filter(|(_, w)| owns(from, to, **w))
        .filter_map(|(id, _)| usize::try_from(id).ok())
        .collect()
}

/// Layer `i`'s innermost unrouted transition in `(from, to]`, or `null`.
fn transition_in(
    i: usize,
    from: Option<usize>,
    to: usize,
    transitions: &FrameTransitions,
) -> Value {
    transitions
        .unrouted
        .get(i)
        .into_iter()
        .flatten()
        .find(|(w, _)| owns(from, to, *w))
        .map_or(Value::Null, |(_, transition)| transition.clone())
}

/// Whether an unrouted transition or a routed dissolve of layer `i` lies in
/// `(from, to]`: its owner is drawn `normal`.
fn mixed_in(i: usize, from: Option<usize>, to: usize, transitions: &FrameTransitions) -> bool {
    let unrouted = transitions.unrouted.get(i).into_iter().flatten();
    let routed = transitions.dissolve_levels.get(i).into_iter().flatten();
    unrouted
        .map(|(w, _)| w)
        .chain(routed)
        .any(|w| owns(from, to, *w))
}

/// The ids as a recipe array.
fn ids(list: &[usize]) -> Value {
    Value::Array(list.iter().map(|id| Value::from(*id)).collect())
}

/// The recipe's `mattes` with `"stage": [ids]` after `mode` on each group
/// whose members are drawn on a card (spec §7.3): the chain of the group's
/// first member; a group drawn on the canvas is the entry it was.
pub(crate) fn stage_mattes(listed: Value, mattes: &FrameMattes, stages: &[LayerStage]) -> Value {
    let Value::Array(groups) = listed else {
        return listed;
    };
    let chain_of = |group: u64| {
        mattes
            .layer
            .iter()
            .zip(stages)
            .find(|(matte, _)| matte.get("into").and_then(Value::as_u64) == Some(group))
            .map(|(_, stage)| stage.chain.as_slice())
            .filter(|chain| !chain.is_empty())
    };
    let groups = groups
        .into_iter()
        .map(|entry| {
            let Some(chain) = entry
                .get("group")
                .and_then(Value::as_u64)
                .and_then(chain_of)
            else {
                return entry;
            };
            let Value::Object(fields) = entry else {
                return entry;
            };
            let mut out = Map::new();
            for (key, value) in fields {
                let after_mode = key == "mode";
                out.insert(key, value);
                if after_mode {
                    out.insert("stage".to_string(), ids(chain));
                }
            }
            Value::Object(out)
        })
        .collect();
    Value::Array(groups)
}

impl Project {
    /// `clip`'s evaluated stage at clip time `clip_t` when it is filmed off
    /// neutral (ST-4): `None` without evaluating when its base has no stage,
    /// and for an adjustment clip, which the ops refuse.
    pub(crate) fn films(&self, clip: &Clip, clip_t: Ticks) -> Option<Stage> {
        clip.video.as_ref()?.stage.as_ref()?;
        if is_adjustment(clip) {
            return None;
        }
        self.evaluate_clip(clip, clip_t)
            .video
            .stage
            .filter(|stage| !stage.is_neutral())
    }

    /// Each instance's [`Filmed`] at `t`, aligned with `instances`;
    /// `into_level` is `frame_mattes`' answer, aligned the same way.
    pub(crate) fn frame_filmed(
        &self,
        instances: &[Instance<'_>],
        t: Ticks,
        into_level: &[Option<usize>],
    ) -> Vec<Filmed> {
        instances
            .iter()
            .enumerate()
            .map(|(i, instance)| {
                let flat_from = into_level.get(i).copied().flatten();
                let levels = (0..=instance.inside.len())
                    .filter(|w| flat_from.is_none_or(|into| *w < into))
                    .filter(|w| {
                        walk_clip(instance, *w).is_some_and(|(clip, origin)| {
                            self.films(clip, t.saturating_sub(origin)).is_some()
                        })
                    })
                    .collect();
                Filmed { levels, flat_from }
            })
            .collect()
    }

    /// The levels at `t` and each layer's part in them (module doc).
    pub(crate) fn frame_stages(
        &self,
        instances: &[Instance<'_>],
        t: Ticks,
        filmed: &[Filmed],
        mattes: &FrameMattes,
        transitions: &FrameTransitions,
    ) -> FrameStages {
        let member = |i: usize| mattes.drawn_into.get(i).copied().unwrap_or(false);
        let mut keys: Vec<Vec<u32>> = Vec::new();
        // Per id, the instance its entry is read from and the level's place
        // in that instance's chain.
        let mut owners: Vec<(usize, usize)> = Vec::new();
        let mut chains: Vec<Vec<usize>> = Vec::with_capacity(instances.len());
        for (i, instance) in instances.iter().enumerate() {
            let path = instance.path();
            let levels = filmed.get(i).map_or(&[][..], |f| f.levels.as_slice());
            let mut chain = Vec::with_capacity(levels.len());
            for (place, k) in levels.iter().enumerate() {
                let key = path.get(..k + 1).unwrap_or(path.as_slice());
                let id = match keys.iter().position(|known| known.as_slice() == key) {
                    Some(id) => {
                        if let Some(owner) = owners.get_mut(id) {
                            if member(owner.0) && !member(i) {
                                *owner = (i, place);
                            }
                        }
                        id
                    }
                    None => {
                        keys.push(key.to_vec());
                        owners.push((i, place));
                        keys.len() - 1
                    }
                };
                chain.push(id);
            }
            chains.push(chain);
        }

        let levels = owners
            .iter()
            .enumerate()
            .filter_map(|(id, &(i, place))| {
                let instance = instances.get(i)?;
                let chain = filmed.get(i)?;
                self.level_entry(id, i, instance, chain, place, t, mattes, transitions)
            })
            .collect();

        let layer = chains
            .into_iter()
            .enumerate()
            .map(|(i, chain)| {
                let depth = instances.get(i).map_or(0, |instance| instance.inside.len());
                let space = filmed.get(i).and_then(|f| f.levels.last().copied());
                let matte = if chain.is_empty() {
                    mattes.layer.get(i).cloned().unwrap_or(Value::Null)
                } else {
                    let into = mattes
                        .layer
                        .get(i)
                        .and_then(|matte| matte.get("into"))
                        .cloned()
                        .unwrap_or(Value::Null);
                    let cut = cut_in(i, space, depth, mattes);
                    if into.is_null() && cut.is_empty() {
                        Value::Null
                    } else {
                        let mut entry = Map::new();
                        entry.insert("into".to_string(), into);
                        entry.insert("cut".to_string(), ids(&cut));
                        Value::Object(entry)
                    }
                };
                LayerStage {
                    chain,
                    space,
                    own: space == Some(depth),
                    transition: transition_in(i, space, depth, transitions),
                    matte,
                    mixed: mixed_in(i, space, depth, transitions),
                }
            })
            .collect();
        FrameStages { layer, levels }
    }

    /// The `stages` entry of level `id`, read from instance `i` whose chain
    /// holds it at `place`; `None` only when the chain does not.
    #[allow(clippy::too_many_arguments)]
    fn level_entry(
        &self,
        id: usize,
        i: usize,
        instance: &Instance<'_>,
        filmed: &Filmed,
        place: usize,
        t: Ticks,
        mattes: &FrameMattes,
        transitions: &FrameTransitions,
    ) -> Option<Value> {
        let k = *filmed.levels.get(place)?;
        let outer = place
            .checked_sub(1)
            .and_then(|up| filmed.levels.get(up).copied());
        let (clip, origin) = walk_clip(instance, k)?;
        let clip_t = t.saturating_sub(origin);
        let stage = self.films(clip, clip_t).unwrap_or_default();
        let depth = instance.inside.len();
        let size = self.container(instance.inside.get(..k).unwrap_or(&instance.inside));
        let frame = self.frame_in(instance, outer, k, t);
        let entered = outer.is_some() || k > 0;
        // The level's own clip's opacity and blend: the leaf's moved props
        // with Hide While Silent's gate, or the nest clip's.
        let (own_opacity, own_blend) = if k == depth {
            let evaluated = self.evaluate_clip(clip, clip_t);
            let moved = self.moved(instance, clip_t, &evaluated);
            let gate = self.hide_silent_gate(instance, t, Side::Right);
            (moved.opacity * gate, moved.blend)
        } else {
            let moved = self.nest_moved(&instance.inside, k, t);
            (moved.opacity, moved.blend)
        };
        let blend = if mixed_in(i, outer, k, transitions) {
            BlendMode::Normal
        } else {
            own_blend
        };
        let dissolves = transitions
            .dissolve_levels
            .get(i)
            .map_or(0, |levels| levels.iter().filter(|w| **w <= k).count());
        let camera = camera(&stage, size);
        let focal = focal(&stage);
        let canvas = (f64::from(self.canvas.width), f64::from(self.canvas.height));
        let placed = entered.then_some(frame);
        let level = StageLevel {
            id,
            level: k,
            size,
            frame: placed,
            surface: if stage.framing < STAGE_DOUBLE_BELOW {
                2
            } else {
                1
            },
            focal,
            aperture: aperture(&stage),
            dof: stage.dof,
            camera,
            outline: outer
                .is_none()
                .then(|| outline(&camera, focal, size))
                .flatten()
                .map(|corners| corners.map(|p| to_canvas(p, placed, size, canvas))),
        };
        Some(level.object(
            clip.id,
            frame.opacity * own_opacity,
            blend,
            ids(&cut_in(i, outer, k, mattes)),
            transition_in(i, outer, k, transitions),
            dissolves,
        ))
    }
}
