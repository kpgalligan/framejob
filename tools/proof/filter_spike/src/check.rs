//! The check, in its fixed order: manifest, reserved names, parse and validate with the BASE
//! postlude, contract, parse and validate with the FULL one, limits, Metal. The first refusal
//! answers.

use std::error::Error;
use std::time::Instant;

use naga::valid::{Capabilities, ModuleInfo, ValidationFlags, Validator};
use naga::{Module, ScalarKind, Span, TypeInner, VectorSize};

use crate::limits::{self, Cost};
use crate::manifest::{self, Manifest};
use crate::{msl, postlude, Mutant};

#[derive(Debug)]
pub struct Refusal {
    pub stage: &'static str,
    pub sentence: String,
    pub at: Option<(u32, u32)>,
}

impl Refusal {
    pub fn new(stage: &'static str, sentence: String) -> Self {
        Refusal {
            stage,
            sentence,
            at: None,
        }
    }

    pub fn at(mut self, source: &str, span: Span) -> Self {
        self.at = place(source, span);
        self
    }
}

/// Why a check gave no answer about the file.
#[derive(Debug)]
pub enum Stop {
    Refused(Refusal),
    /// The FULL postlude or the Metal writer failed on a file the checks accepted: the
    /// instrument's own failure, never a refusal.
    Broken(String),
}

impl From<Refusal> for Stop {
    fn from(refusal: Refusal) -> Self {
        Stop::Refused(refusal)
    }
}

#[derive(Debug, Default)]
pub struct Timings {
    pub parse: f64,
    pub validate: f64,
    pub limits: f64,
    pub msl: f64,
}

#[derive(Debug)]
pub struct Accepted {
    pub manifest: Manifest,
    pub vertex: String,
    pub entries: Vec<String>,
    pub costs: Vec<Cost>,
    pub wgsl: String,
    pub metal: String,
    pub loop_bounding: bool,
    pub ms: Timings,
}

pub fn run(text: &str, mutant: Option<Mutant>, loop_bounding: bool) -> Result<Accepted, Stop> {
    let mut ms = Timings::default();
    let manifest = manifest::read(text)?;
    if mutant != Some(Mutant::ReservedAllowed) {
        reserved(text)?;
    }
    let source = format!("{text}{}", postlude::base(&manifest));
    let (module, _) = compile(&source, text.len(), &mut ms)?;
    contract(&module, &source, text.len(), &manifest, mutant)?;

    let wgsl = format!("{text}{}", postlude::full(&manifest));
    let (module, info) = compile(&wgsl, text.len(), &mut ms)
        .map_err(|r| Stop::Broken(format!("the entry points were refused: {}", r.sentence)))?;
    let started = Instant::now();
    let costs = limits::check(&module, &wgsl, manifest.passes.len(), mutant)?;
    ms.limits = milliseconds(started);
    let started = Instant::now();
    let written =
        msl::write(&module, &info, manifest.passes.len(), loop_bounding).map_err(Stop::Broken)?;
    ms.msl = milliseconds(started);
    Ok(Accepted {
        manifest,
        vertex: written.vertex,
        entries: written.passes,
        costs,
        wgsl,
        metal: written.text,
        loop_bounding,
        ms,
    })
}

fn milliseconds(since: Instant) -> f64 {
    (since.elapsed().as_secs_f64() * 1e6).round() / 1e3
}

/// The file's text, its block and comments included, names nothing that starts with `fj_`.
fn reserved(text: &str) -> Result<(), Refusal> {
    let mut start = None;
    for (at, c) in text.char_indices().chain([(text.len(), ' ')]) {
        let part = c.is_alphanumeric() || c == '_';
        match start {
            None if part => start = Some(at),
            Some(from) if !part => {
                let word = &text[from..at];
                if word.starts_with("fj_") {
                    let span = Span::new(from as u32, at as u32);
                    return Err(Refusal::new(
                        "contract",
                        format!("a filter names nothing that starts with fj_: {word}"),
                    )
                    .at(text, span));
                }
                start = None;
            }
            _ => {}
        }
    }
    Ok(())
}

/// A refusal names a line of the file's own first `own` bytes; a place in the postlude (a setting
/// whose name WGSL keeps for itself) is no line a person has, so it is left out.
fn compile(source: &str, own: usize, ms: &mut Timings) -> Result<(Module, ModuleInfo), Refusal> {
    let theirs = |span: &Span| span.to_range().is_some_and(|r| r.start < own);
    let started = Instant::now();
    let parsed = naga::front::wgsl::parse_str(source);
    ms.parse += milliseconds(started);
    let module = parsed.map_err(|error| {
        let span = error.labels().map(|(span, _)| span).find(theirs);
        at_line("parse", source, span, error.message().to_owned())
    })?;
    let started = Instant::now();
    let valid = Validator::new(ValidationFlags::all(), Capabilities::empty()).validate(&module);
    ms.validate += milliseconds(started);
    let info = valid.map_err(|error| {
        // The narrowest place named: the others are the function or the type around it.
        let span = error
            .spans()
            .map(|(span, _)| *span)
            .filter(theirs)
            .min_by_key(|span| span.to_range().map_or(usize::MAX, |r| r.len()));
        let mut message = error.as_inner().to_string();
        let mut cause = error.as_inner().source();
        while let Some(next) = cause {
            message = format!("{message}: {next}");
            cause = next.source();
        }
        at_line("validate", source, span, message)
    })?;
    Ok((module, info))
}

fn at_line(stage: &'static str, source: &str, span: Option<Span>, message: String) -> Refusal {
    match span {
        Some(span) => {
            let at = span.location(source);
            let (line, column) = (at.line_number, at.line_position);
            Refusal::new(stage, format!("line {line}, column {column}: {message}")).at(source, span)
        }
        None => Refusal::new(stage, message),
    }
}

fn place(source: &str, span: Span) -> Option<(u32, u32)> {
    span.is_defined().then(|| {
        let at = span.location(source);
        (at.line_number, at.line_position)
    })
}

/// No binding and no entry point but the postlude's, and every pass a declared function of the
/// one shape. What the file declared is what starts before `own` bytes of the source.
fn contract(
    module: &Module,
    source: &str,
    own: usize,
    manifest: &Manifest,
    mutant: Option<Mutant>,
) -> Result<(), Refusal> {
    for (handle, global) in module.global_variables.iter() {
        let span = module.global_variables.get_span(handle);
        let theirs = span.to_range().is_some_and(|r| r.start < own);
        if theirs && global.binding.is_some() && mutant != Some(Mutant::BindingAllowed) {
            let name = global.name.as_deref().unwrap_or("(unnamed)");
            return Err(Refusal::new(
                "contract",
                format!("a filter declares no binding of its own: {name}"),
            )
            .at(source, span));
        }
    }
    if let Some(entry) = module
        .entry_points
        .iter()
        .find(|e| e.name != postlude::VERTEX)
    {
        return Err(Refusal::new(
            "contract",
            format!(
                "a filter declares no entry point of its own: {}",
                entry.name
            ),
        ));
    }
    let vector = |ty, size| match module.types[ty].inner {
        TypeInner::Vector { size: s, scalar } => {
            s == size && scalar.kind == ScalarKind::Float && scalar.width == 4
        }
        _ => false,
    };
    for (index, pass) in manifest.passes.iter().enumerate() {
        let declared = module.functions.iter().any(|(_, f)| {
            f.name.as_deref() == Some(&pass.function)
                && f.arguments.len() == 1
                && vector(f.arguments[0].ty, VectorSize::Bi)
                && f.result
                    .as_ref()
                    .is_some_and(|r| vector(r.ty, VectorSize::Quad))
        });
        if !declared {
            return Err(Refusal::new(
                "contract",
                format!(
                    "pass {} names \"{}\", which is not declared as fn {}(uv: vec2f) -> vec4f",
                    index + 1,
                    pass.function,
                    pass.function
                ),
            ));
        }
    }
    Ok(())
}
