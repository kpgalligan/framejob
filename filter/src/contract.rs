//! No binding and no entry point but the postlude's, no call from the postlude into the file, and
//! every function pass a declared function of the one shape. What the file declared is what starts
//! before `own` bytes of the source.

use naga::{Block, Module, ScalarKind, Statement, TypeInner, VectorSize};

use crate::manifest::Manifest;
use crate::names::{each_statement, theirs};
use crate::postlude;
use crate::refusal::{shown, Refusal, Stage};

pub fn check(
    module: &Module,
    source: &str,
    own: usize,
    manifest: &Manifest,
) -> Result<(), Refusal> {
    let refuse = |sentence: String| Refusal::new(Stage::Contract, sentence);
    for (handle, global) in module.global_variables.iter() {
        let span = module.global_variables.get_span(handle);
        if theirs(span, own) && global.binding.is_some() {
            let name = shown(global.name.as_deref().unwrap_or("(unnamed)"));
            let start = span.to_range().map_or(0, |range| range.start);
            return Err(
                refuse(format!("a filter declares no binding of its own: {name}"))
                    .at(source, start),
            );
        }
    }
    let mut entries = module.entry_points.iter();
    if let Some(entry) = entries.find(|e| e.name != postlude::VERTEX) {
        return Err(refuse(format!(
            "a filter declares no entry point of its own: {}",
            shown(&entry.name)
        )));
    }
    for (handle, function) in module.functions.iter() {
        if !theirs(module.functions.get_span(handle), own) {
            own_calls(module, source, own, &function.body)?;
        }
    }
    for entry in &module.entry_points {
        own_calls(module, source, own, &entry.function.body)?;
    }
    passes(module, own, manifest)
}

/// Behind `KEPT`, for a builtin the list missed: a file's function with its name would be what the
/// postlude calls.
fn own_calls(module: &Module, source: &str, own: usize, body: &Block) -> Result<(), Refusal> {
    each_statement(body, |statement, _| {
        let Statement::Call { function, .. } = statement else {
            return Ok(());
        };
        let span = module.functions.get_span(*function);
        let Some(range) = span.to_range().filter(|range| range.start < own) else {
            return Ok(());
        };
        let name = module.functions[*function].name.as_deref();
        let sentence = format!(
            "a filter declares nothing named {}",
            shown(name.unwrap_or("(unnamed)"))
        );
        Err(Refusal::on_line(
            Stage::Contract,
            source,
            range.start,
            &sentence,
        ))
    })
}

/// The postlude's own functions are not the file's to name: a format would have to keep them.
fn passes(module: &Module, own: usize, manifest: &Manifest) -> Result<(), Refusal> {
    let vector = |ty, size| match module.types[ty].inner {
        TypeInner::Vector { size: s, scalar } => {
            s == size && scalar.kind == ScalarKind::Float && scalar.width == 4
        }
        _ => false,
    };
    for (index, name, _) in manifest.functions() {
        let declared = module.functions.iter().any(|(handle, f)| {
            theirs(module.functions.get_span(handle), own)
                && f.name.as_deref() == Some(name)
                && f.arguments.len() == 1
                && vector(f.arguments[0].ty, VectorSize::Bi)
                && f.result
                    .as_ref()
                    .is_some_and(|r| vector(r.ty, VectorSize::Quad))
        });
        if !declared {
            let name = shown(name);
            return Err(Refusal::new(
                Stage::Contract,
                format!(
                    "pass {} names \"{name}\", which is not declared as fn {name}(uv: vec2f) -> vec4f",
                    index + 1
                ),
            ));
        }
    }
    Ok(())
}
