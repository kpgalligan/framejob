//! The check, in its fixed order; the first refusal answers. All of it runs on a thread of its
//! own: naga recurses over the text, and a caller's stack is not ours to count on (spec §11 WF-9
//! (h)).

use std::any::Any;
use std::error::Error;
use std::thread;

use naga::valid::{Capabilities, ModuleInfo, ValidationFlags, Validator};
use naga::{Module, Span};

use crate::describe::{describe, Counted};
use crate::refusal::{place, Refusal, Stage};
use crate::work::{self, PassCost};
use crate::{clean, contract, manifest, memory, msl, names, postlude, scan, values};

pub const CHECK_STACK_BYTES: usize = 16 << 20;
/// The version `Cargo.lock` pins; `tests/good.rs` holds it to the lock.
pub const NAGA: &str = "31.0.1";

/// A filter that passed every check.
#[derive(Debug, Clone)]
pub struct Checked {
    description: String,
    metal: String,
    work: u64,
    passes: Vec<PassCost>,
}

impl Checked {
    /// The filter as JSON, for the app.
    pub fn describe(&self) -> &str {
        &self.description
    }

    pub fn metal(&self) -> &str {
        &self.metal
    }

    /// The filter's work for one pixel, every pass by its area.
    pub fn work(&self) -> u64 {
        self.work
    }

    pub fn passes(&self) -> &[PassCost] {
        &self.passes
    }
}

/// One `.fjfilter` file's bytes, checked. Never panics.
pub fn check(text: &[u8]) -> Result<Checked, Refusal> {
    on_check_thread(|| run(text))?
}

/// `work` on a thread with the check's own stack. A panic there, or no such thread, is a refusal.
#[doc(hidden)]
pub fn on_check_thread<T: Send>(work: impl FnOnce() -> T + Send) -> Result<T, Refusal> {
    thread::scope(|scope| {
        let builder = thread::Builder::new().stack_size(CHECK_STACK_BYTES);
        let thread = builder
            .spawn_scoped(scope, work)
            .map_err(|error| Refusal::internal(&error.to_string()))?;
        let ended = thread.join();
        ended.map_err(|payload| Refusal::internal(said(payload.as_ref())))
    })
}

fn said(payload: &(dyn Any + Send)) -> &str {
    payload
        .downcast_ref::<String>()
        .map(String::as_str)
        .or_else(|| payload.downcast_ref::<&str>().copied())
        .unwrap_or("it stopped without saying why")
}

fn run(bytes: &[u8]) -> Result<Checked, Refusal> {
    let text = manifest::text(bytes)?;
    clean::line_breaks(text)?;
    let manifest = manifest::read(text)?;
    let clean = clean::clean(text)?;
    scan::reserved(text)?;
    scan::kept(&clean)?;
    scan::bounds(&clean)?;
    values::check(&clean)?;

    // The one text naga is given, and the postlude.
    let own = clean.len();
    {
        // Its module is let go before the next one is built: each can be most of the memory.
        let base = clean.clone() + &postlude::base(&manifest);
        let module = parse(&base, own)?;
        names::check(&module, &base, own)?;
        validate(&module, &base, own)?;
        contract::check(&module, &base, own, &manifest)?;
    }

    let full = clean + &postlude::full(&manifest);
    let ours = |refusal: Refusal| Refusal::internal(&refusal.sentence);
    let module = parse(&full, own).map_err(ours)?;
    let info = validate(&module, &full, own).map_err(ours)?;
    let (passes, work) = work::check(&module, &info, &full, &manifest)?;
    let bytes = memory::check(&module, &info, &full, own, &manifest)?;
    let written = msl::write(&module, &info, &manifest)?;
    let counted = Counted {
        costs: &passes,
        work,
        bytes,
    };
    let description = describe(&module, &manifest, &written, &counted)?;
    Ok(Checked {
        description,
        metal: written.text,
        work,
        passes,
    })
}

/// A refusal names a line of the file's own first `own` bytes; a place in the postlude (a setting
/// whose name WGSL keeps for itself) is no line a person has, so it is left out.
fn parse(source: &str, own: usize) -> Result<Module, Refusal> {
    naga::front::wgsl::parse_str(source).map_err(|error| {
        let mut labels = error.labels().map(|(span, _)| span);
        let span = labels.find(|span| names::theirs(*span, own));
        at_line(Stage::Parse, source, span, error.message())
    })
}

fn validate(module: &Module, source: &str, own: usize) -> Result<ModuleInfo, Refusal> {
    let mut validator = Validator::new(ValidationFlags::all(), Capabilities::empty());
    validator.validate(module).map_err(|error| {
        // The narrowest place named: the others are the function or the type around it.
        let span = error
            .spans()
            .map(|(span, _)| *span)
            .filter(|span| names::theirs(*span, own))
            .min_by_key(|span| span.to_range().map_or(usize::MAX, |range| range.len()));
        let mut message = error.as_inner().to_string();
        let mut cause = error.as_inner().source();
        while let Some(next) = cause {
            message = format!("{message}: {next}");
            cause = next.source();
        }
        at_line(Stage::Validate, source, span, &message)
    })
}

fn at_line(stage: Stage, source: &str, span: Option<Span>, message: &str) -> Refusal {
    match span.and_then(Span::to_range) {
        Some(range) => {
            let (line, column) = place(source, range.start);
            Refusal::new(stage, format!("line {line}, column {column}: {message}"))
                .at(source, range.start)
        }
        None => Refusal::new(stage, message),
    }
}
