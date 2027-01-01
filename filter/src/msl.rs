//! naga's Metal, with every index and texture read kept in bounds and every loop bounded (spec §11
//! WF-9 (f)): texture(0) the picture, texture(1) the pass before, sampler(0), buffer(0) the frame,
//! buffer(1) the settings. The writer is stopped at `MAX_METAL_BYTES`, so a longer text is never
//! held (WF-9 (m)).

use std::fmt;

use naga::back::msl::{
    BindSamplerTarget, BindTarget, EntryPointResources, Options, PipelineOptions, Writer,
};
use naga::proc::{BoundsCheckPolicies, BoundsCheckPolicy};
use naga::valid::ModuleInfo;
use naga::{Module, ResourceBinding};

use crate::manifest::Manifest;
use crate::postlude;
use crate::refusal::{grouped, Refusal, Stage};
use crate::work::entry;

pub const MAX_METAL_BYTES: usize = 1_048_576;

const LANGUAGE: (u8, u8) = (3, 1);

pub struct Written {
    pub text: String,
    /// The names the writer gave the vertex function and each function pass, in order; it may
    /// rename them.
    pub vertex: String,
    pub passes: Vec<String>,
}

/// The text so far; it takes no byte past the limit.
#[derive(Default)]
struct Sink {
    text: String,
    full: bool,
}

impl fmt::Write for Sink {
    fn write_str(&mut self, piece: &str) -> fmt::Result {
        if self.full || piece.len() > MAX_METAL_BYTES - self.text.len() {
            self.full = true;
            return Err(fmt::Error);
        }
        self.text.push_str(piece);
        Ok(())
    }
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

pub fn write(module: &Module, info: &ModuleInfo, manifest: &Manifest) -> Result<Written, Refusal> {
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
        force_loop_bounding: true,
        ..Default::default()
    };
    let mut writer = Writer::new(Sink::default());
    let wrote = writer.write(module, info, &options, &PipelineOptions::default());
    let sink = writer.finish();
    if sink.full {
        return Err(Refusal::new(
            Stage::Limits,
            format!(
                "the filter is more than {} bytes once written as Metal",
                grouped(MAX_METAL_BYTES as u64)
            ),
        ));
    }
    let failed =
        |why: &dyn fmt::Display| Refusal::internal(&format!("the Metal writer failed: {why}"));
    let translated = wrote.map_err(|error| failed(&error))?;
    let named = |index: usize| {
        translated.entry_point_names[index]
            .clone()
            .map_err(|error| failed(&error))
    };
    let mut entries = module.entry_points.iter();
    let vertex = entries
        .position(|entry| entry.name == postlude::VERTEX)
        .ok_or_else(|| Refusal::internal("no vertex function"))?;
    let passes = manifest
        .functions()
        .map(|(index, _, _)| named(entry(module, index)?))
        .collect::<Result<Vec<_>, _>>()?;
    Ok(Written {
        text: sink.text,
        vertex: named(vertex)?,
        passes,
    })
}
