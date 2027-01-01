//! The written-filter trial's checker and translator (#903, spec §11 WF-1).
//!
//! ```text
//! filter_spike check <file.fjfilter>
//! filter_spike translate <file.fjfilter> --out <dir> [--unbounded-loops]
//! filter_spike postlude <file.fjfilter>
//! ```
//!
//! `check` and `translate` print one JSON object and exit 0 for a file they accept and one they
//! refuse alike; 2 for a file they cannot read, 1 when the instrument itself failed.
//! `--unbounded-loops` leaves naga's hidden counter out of every loop of the Metal (spec §11 WF-4).

mod check;
mod limits;
mod manifest;
mod msl;
mod postlude;

use std::path::Path;
use std::process::ExitCode;

use serde_json::{json, Value};

use check::{Accepted, Stop};

/// A decision of the checker left out, for the trial's own mutants.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Mutant {
    LoopUnchecked,
    ReadsUncounted,
    BindingAllowed,
    ReservedAllowed,
}

fn mutant() -> Result<Option<Mutant>, String> {
    match std::env::var("FILTER_SPIKE_MUTANT").as_deref() {
        Err(_) | Ok("") => Ok(None),
        Ok("loop-unchecked") => Ok(Some(Mutant::LoopUnchecked)),
        Ok("reads-uncounted") => Ok(Some(Mutant::ReadsUncounted)),
        Ok("binding-allowed") => Ok(Some(Mutant::BindingAllowed)),
        Ok("reserved-allowed") => Ok(Some(Mutant::ReservedAllowed)),
        Ok(other) => Err(format!("no such mutant: {other}")),
    }
}

/// The version the lock file pins, which is the one built.
fn naga_version() -> &'static str {
    include_str!("../Cargo.lock")
        .split_once("name = \"naga\"\nversion = \"")
        .and_then(|(_, rest)| rest.split_once('"'))
        .map_or("unknown", |(version, _)| version)
}

fn accepted(answer: &Accepted, metal: Option<&Path>) -> Value {
    let settings = answer
        .manifest
        .settings
        .iter()
        .map(|s| json!({"name": s.name, "min": s.min, "max": s.max, "default": s.default}));
    let passes = answer
        .manifest
        .passes
        .iter()
        .zip(&answer.entries)
        .zip(&answer.costs)
        .map(|((pass, entry), cost)| {
            json!({"fn": pass.function, "entry": entry, "scale": pass.scale,
                   "reads": cost.reads, "steps": cost.steps})
        });
    let ms = |value: f64| (value * 1e3).round() / 1e3;
    let took = &answer.ms;
    let mut value = json!({
        "ok": true, "name": answer.manifest.name, "author": answer.manifest.author,
        "settings": settings.collect::<Vec<_>>(), "vertex": answer.vertex,
        "passes": passes.collect::<Vec<_>>(), "naga": naga_version(),
        "loop_bounding": answer.loop_bounding,
        "ms": {"parse": ms(took.parse), "validate": ms(took.validate),
               "limits": ms(took.limits), "msl": ms(took.msl)},
    });
    if let Some(path) = metal {
        value["msl"] = json!(path);
    }
    value
}

fn answer(text: &str, out: Option<(&Path, &str)>, loop_bounding: bool) -> Result<Value, String> {
    match check::run(text, mutant()?, loop_bounding) {
        Ok(found) => {
            let Some((folder, stem)) = out else {
                return Ok(accepted(&found, None));
            };
            let metal = folder.join(format!("{stem}.metal"));
            let write = |path: &Path, text: &str| {
                std::fs::write(path, text).map_err(|e| format!("{}: {e}", path.display()))
            };
            std::fs::create_dir_all(folder).map_err(|e| format!("{}: {e}", folder.display()))?;
            write(&metal, &found.metal)?;
            write(&folder.join(format!("{stem}.wgsl")), &found.wgsl)?;
            Ok(accepted(&found, Some(&metal)))
        }
        Err(Stop::Refused(refusal)) => Ok(json!({
            "ok": false, "stage": refusal.stage, "refusal": refusal.sentence,
            "line": refusal.at.map(|at| at.0), "column": refusal.at.map(|at| at.1),
        })),
        Err(Stop::Broken(why)) => Err(why),
    }
}

fn main() -> ExitCode {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let words: Vec<&str> = arguments.iter().map(String::as_str).collect();
    let (command, file, out, bounding) = match words[..] {
        [command @ ("check" | "postlude"), file] => (command, file, None, true),
        ["translate", file, "--out", folder] => ("translate", file, Some(folder), true),
        ["translate", file, "--out", folder, "--unbounded-loops"] => {
            ("translate", file, Some(folder), false)
        }
        _ => {
            eprintln!(
                "usage: filter_spike check|postlude <file> | translate <file> --out <dir> \
                 [--unbounded-loops]"
            );
            return ExitCode::from(2);
        }
    };
    let text = match std::fs::read_to_string(file) {
        Ok(text) => text,
        Err(error) => {
            eprintln!("filter_spike: {file}: {error}");
            return ExitCode::from(2);
        }
    };
    let stem = Path::new(file)
        .file_stem()
        .unwrap_or_default()
        .to_string_lossy()
        .into_owned();
    if command == "postlude" {
        return match manifest::read(&text) {
            Ok(manifest) => {
                print!("{}", postlude::full(&manifest));
                ExitCode::SUCCESS
            }
            Err(refusal) => {
                eprintln!("filter_spike: {file}: {}", refusal.sentence);
                ExitCode::FAILURE
            }
        };
    }
    let out = out.map(|folder| (Path::new(folder), stem.as_str()));
    match answer(&text, out, bounding) {
        Ok(value) => {
            println!("{value}");
            ExitCode::SUCCESS
        }
        Err(why) => {
            eprintln!("filter_spike: {file}: {why}");
            ExitCode::FAILURE
        }
    }
}
