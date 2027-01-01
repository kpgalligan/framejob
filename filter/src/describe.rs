//! The description of a checked filter, as JSON. Its keys and their order are load-bearing: the
//! app reads them.

use naga::{Module, TypeInner};
use serde_json::{json, Value};

use crate::check::NAGA;
use crate::manifest::{Manifest, Pass, FORMAT};
use crate::msl::Written;
use crate::postlude::SETTINGS;
use crate::refusal::Refusal;
use crate::settings::{Kind, Setting};
use crate::work::PassCost;

pub struct Counted<'a> {
    pub costs: &'a [PassCost],
    pub work: u64,
    pub bytes: u64,
}

pub fn describe(
    module: &Module,
    manifest: &Manifest,
    written: &Written,
    counted: &Counted,
) -> Result<String, Refusal> {
    let (offsets, size) = layout(module)
        .filter(|(offsets, _)| offsets.len() >= manifest.settings.len())
        .ok_or_else(|| Refusal::internal("no Settings block"))?;
    let settings: Vec<Value> = manifest
        .settings
        .iter()
        .zip(offsets)
        .map(|(setting, offset)| setting_json(setting, offset))
        .collect();
    let mut entries = written.passes.iter();
    let passes: Vec<Value> = manifest
        .passes
        .iter()
        .zip(counted.costs)
        .map(|(pass, cost)| match pass {
            Pass::Function { name, scale } => json!({
                "fn": name, "entry": entries.next(), "scale": scale,
                "reads": cost.reads, "steps": cost.steps, "work": cost.work,
            }),
            Pass::Blur { reach, by, angle } => json!({
                "blur": {"reach": reach, "by": by, "angle": angle},
                "reads": cost.reads, "work": cost.work,
            }),
        })
        .collect();
    Ok(json!({
        "format": FORMAT,
        "name": manifest.name,
        "author": manifest.author,
        "description": manifest.description,
        "settings": settings,
        "settings_size": size,
        "vertex": written.vertex,
        "passes": passes,
        "work": counted.work,
        "bytes": counted.bytes,
        "naga": NAGA,
    })
    .to_string())
}

/// Each field's offset in the `Settings` block, and its size, as naga laid it out.
fn layout(module: &Module) -> Option<(Vec<u32>, u32)> {
    let mut globals = module.global_variables.iter();
    let (_, settings) =
        globals.find(|(_, g)| g.binding.as_ref().is_some_and(|b| b.binding == SETTINGS))?;
    match &module.types[settings.ty].inner {
        TypeInner::Struct { members, span } => {
            Some((members.iter().map(|member| member.offset).collect(), *span))
        }
        _ => None,
    }
}

fn setting_json(setting: &Setting, offset: u32) -> Value {
    let none = Value::Null;
    let (kind, min, max, default, options) = match &setting.kind {
        Kind::Number { min, max, default } => {
            ("number", json!(min), json!(max), json!(default), none)
        }
        Kind::Angle { min, max, default } => {
            ("angle", json!(min), json!(max), json!(default), none)
        }
        Kind::Switch { default } => ("switch", none.clone(), none.clone(), json!(default), none),
        Kind::Choice { options, default } => {
            ("choice", none.clone(), none, json!(default), json!(options))
        }
        Kind::Color { default } => ("color", none.clone(), none.clone(), json!(default), none),
    };
    json!({
        "name": setting.name, "label": setting.label, "help": setting.help, "type": kind,
        "min": min, "max": max, "default": default, "options": options, "offset": offset,
    })
}
