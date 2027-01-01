//! naga's Metal, with every index and texture read kept in bounds and every loop bounded (unless
//! `--unbounded-loops` asks for no counter, spec §11 WF-4), on the bench's slots: texture(0) the
//! picture, texture(1) the pass before, sampler(0), buffer(0) the frame, buffer(1) the settings.

use naga::back::msl::{
    write_string, BindSamplerTarget, BindTarget, EntryPointResources, Options, PipelineOptions,
};
use naga::proc::{BoundsCheckPolicies, BoundsCheckPolicy};
use naga::valid::ModuleInfo;
use naga::{Module, ResourceBinding};

use crate::postlude;

pub const LANGUAGE: (u8, u8) = (3, 1);

pub struct Written {
    pub text: String,
    /// The names the writer gave `fj_vertex` and each `fj_pass_<n>`; it may rename them.
    pub vertex: String,
    pub passes: Vec<String>,
}

fn resources() -> EntryPointResources {
    let texture = |slot| BindTarget {
        texture: Some(slot),
        ..Default::default()
    };
    let buffer = |slot| BindTarget {
        buffer: Some(slot),
        ..Default::default()
    };
    let sampler = BindTarget {
        sampler: Some(BindSamplerTarget::Resource(0)),
        ..Default::default()
    };
    let targets = [texture(0), texture(1), sampler, buffer(0), buffer(1)];
    let resources = targets
        .into_iter()
        .enumerate()
        .map(|(binding, target)| {
            (
                ResourceBinding {
                    group: 0,
                    binding: binding as u32,
                },
                target,
            )
        })
        .collect();
    EntryPointResources {
        resources,
        ..Default::default()
    }
}

pub fn write(
    module: &Module,
    info: &ModuleInfo,
    passes: usize,
    loop_bounding: bool,
) -> Result<Written, String> {
    let options = Options {
        lang_version: LANGUAGE,
        per_entry_point_map: module
            .entry_points
            .iter()
            .map(|entry| (entry.name.clone(), resources()))
            .collect(),
        fake_missing_bindings: false,
        bounds_check_policies: BoundsCheckPolicies {
            index: BoundsCheckPolicy::Restrict,
            buffer: BoundsCheckPolicy::Restrict,
            image_load: BoundsCheckPolicy::Restrict,
            binding_array: BoundsCheckPolicy::Restrict,
        },
        force_loop_bounding: loop_bounding,
        ..Default::default()
    };
    let (text, translated) = write_string(module, info, &options, &PipelineOptions::default())
        .map_err(|error| format!("the Metal writer failed: {error}"))?;
    let named = |name: &str| {
        let index = module
            .entry_points
            .iter()
            .position(|entry| entry.name == name);
        let index = index.ok_or_else(|| format!("no entry point {name}"))?;
        translated.entry_point_names[index]
            .clone()
            .map_err(|error| format!("{name}: {error}"))
    };
    let vertex = named(postlude::VERTEX)?;
    let passes = (0..passes)
        .map(|index| named(&postlude::pass_entry(index)))
        .collect::<Result<Vec<_>, String>>()?;
    Ok(Written {
        text,
        vertex,
        passes,
    })
}
