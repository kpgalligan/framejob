//! The bytes of its own a filter keeps at once: a function's variables, arguments and result and
//! every array or struct it makes, an empty one at each use, along the dearest chain of calls, and
//! the file's `var<private>` globals (spec §11 WF-9 (a), (n)).

use std::collections::HashMap;

use naga::valid::{FunctionInfo, ModuleInfo};
use naga::{AddressSpace, Block, Expression, Function, Handle, Module, Statement, TypeInner};

use crate::manifest::Manifest;
use crate::names::theirs;
use crate::refusal::{grouped, shown, Refusal, Stage};
use crate::work::{bytes, entry};

pub const MAX_OWN_BYTES: u64 = 4_096;

/// The most any pass keeps.
pub fn check(
    module: &Module,
    info: &ModuleInfo,
    source: &str,
    own: usize,
    manifest: &Manifest,
) -> Result<u64, Refusal> {
    let mut chains = HashMap::new();
    for (handle, function) in module.functions.iter() {
        let kept = keeps(module, function, &info[handle]);
        let span = module.functions.get_span(handle);
        if theirs(span, own) && kept > MAX_OWN_BYTES {
            let name = shown(function.name.as_deref().unwrap_or("(unnamed)"));
            let start = span.to_range().map_or(0, |range| range.start);
            return Err(Refusal::new(
                Stage::Limits,
                format!(
                    "fn {name} keeps {} bytes of its own; at most {}",
                    grouped(kept),
                    grouped(MAX_OWN_BYTES)
                ),
            )
            .at(source, start));
        }
        let chain = kept.saturating_add(dearest(&function.body, &chains));
        chains.insert(handle, chain);
    }
    let globals = module
        .global_variables
        .iter()
        .filter(|(_, global)| global.space == AddressSpace::Private)
        .map(|(_, global)| bytes(module, &module.types[global.ty].inner))
        .fold(0_u64, u64::saturating_add);
    let mut most = 0;
    for (index, _, _) in manifest.functions() {
        let entry = entry(module, index)?;
        let function = &module.entry_points[entry].function;
        let kept = keeps(module, function, info.get_entry_point(entry))
            .saturating_add(dearest(&function.body, &chains))
            .saturating_add(globals);
        if kept > MAX_OWN_BYTES {
            return Err(Refusal::new(
                Stage::Limits,
                format!(
                    "pass {} keeps up to {} bytes of its own through its calls; at most {}",
                    index + 1,
                    grouped(kept),
                    grouped(MAX_OWN_BYTES)
                ),
            ));
        }
        most = most.max(kept);
    }
    Ok(most)
}

fn keeps(module: &Module, function: &Function, info: &FunctionInfo) -> u64 {
    let types = &module.types;
    let locals = function.local_variables.iter().map(|(_, local)| local.ty);
    let arguments = function.arguments.iter().map(|argument| argument.ty);
    let result = function.result.iter().map(|result| result.ty);
    let named = locals
        .chain(arguments)
        .chain(result)
        .map(|ty| bytes(module, &types[ty].inner));
    let made = function
        .expressions
        .iter()
        .filter_map(|(handle, expression)| {
            let inner = info[handle].ty.inner_with(types);
            // The Metal makes an empty value anew wherever it is used, one in a `let` too.
            let times = match expression {
                Expression::ZeroValue(_) => info[handle].ref_count.max(1) as u64,
                _ => 1,
            };
            matches!(inner, TypeInner::Array { .. } | TypeInner::Struct { .. })
                .then(|| bytes(module, inner).saturating_mul(times))
        });
    named.chain(made).fold(0, u64::saturating_add)
}

/// The most any function called under `block` keeps with its own calls.
fn dearest(block: &Block, chains: &HashMap<Handle<Function>, u64>) -> u64 {
    let each = block.iter().map(|statement| match statement {
        Statement::Block(inner) => dearest(inner, chains),
        Statement::If { accept, reject, .. } => {
            dearest(accept, chains).max(dearest(reject, chains))
        }
        Statement::Switch { cases, .. } => {
            let each = cases.iter().map(|case| dearest(&case.body, chains));
            each.max().unwrap_or(0)
        }
        Statement::Loop {
            body, continuing, ..
        } => dearest(body, chains).max(dearest(continuing, chains)),
        Statement::Call { function, .. } => chains[function],
        _ => 0,
    });
    each.max().unwrap_or(0)
}
