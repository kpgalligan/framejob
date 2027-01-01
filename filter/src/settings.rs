//! The settings of a filter's block: five types, each with its own keys (spec §11 WF-8 (d)).

use serde_json::{Map, Value};

use crate::manifest::{
    field, identifier, list, named, not_json, number, only, optional, refuse, string, MAX_BYTES,
    MAX_PASSES,
};
use crate::refusal::{shown, Refusal};

pub const MAX_SETTINGS: usize = 12;
pub const MAX_OPTIONS: usize = 16;
/// The most characters of a filter's name and author, a label and a choice's option.
pub const MAX_NAME: usize = 64;
/// The most characters of a filter's description and a setting's help.
pub const MAX_HELP: usize = 256;

/// The most characters of a setting's name.
pub const MAX_IDENTIFIER: usize = 32;
const LEAST_OPTIONS: usize = 2;
const TURN: f64 = 360.0;
/// The setting a filter is skipped by at 0.
const AMOUNT: &str = "amount";

#[derive(Debug, Clone)]
pub enum Kind {
    Number {
        min: f64,
        max: f64,
        default: f64,
    },
    Angle {
        min: f64,
        max: f64,
        default: f64,
    },
    Switch {
        default: bool,
    },
    Choice {
        options: Vec<String>,
        default: String,
    },
    Color {
        default: String,
    },
}

#[derive(Debug, Clone)]
pub struct Setting {
    pub name: String,
    pub label: String,
    pub help: Option<String>,
    pub kind: Kind,
}

/// The settings of a block that lists `passes` passes; both counts are refused before either list
/// is read.
pub fn read(listed: &[Value], passes: usize) -> Result<Vec<Setting>, Refusal> {
    if listed.len() > MAX_SETTINGS {
        return Err(refuse(format!(
            "a filter has at most {MAX_SETTINGS} settings, not {}",
            listed.len()
        )));
    }
    if passes == 0 || passes > MAX_PASSES {
        return Err(refuse(format!(
            "a filter has 1 to {MAX_PASSES} passes, not {passes}"
        )));
    }
    let mut settings: Vec<Setting> = Vec::new();
    for value in listed {
        let next = setting(value)?;
        if settings.iter().any(|s| s.name == next.name) {
            return Err(refuse(format!("setting \"{}\" is listed twice", next.name)));
        }
        settings.push(next);
    }
    Ok(settings)
}

fn setting(value: &Value) -> Result<Setting, Refusal> {
    let object = value
        .as_object()
        .ok_or_else(|| not_json("a setting is not an object"))?;
    only(
        object,
        "a setting",
        &[
            "name", "label", "help", "type", "min", "max", "default", "options",
        ],
    )?;
    let name = identifier(object, "name", MAX_IDENTIFIER)?;
    let label = named(object, "label", MAX_NAME)?;
    let help = optional(object, "help", MAX_HELP)?;
    let listed = optional(object, "type", MAX_BYTES)?;
    let kind = match listed.as_deref().unwrap_or("number") {
        "number" => {
            keys(object, "a number setting", &["min", "max", "default"])?;
            let (min, max, default) = range(object, &name, None)?;
            Kind::Number { min, max, default }
        }
        "angle" => {
            keys(object, "an angle setting", &["min", "max", "default"])?;
            let (min, max, default) = range(object, &name, Some((0.0, TURN)))?;
            Kind::Angle { min, max, default }
        }
        "switch" => {
            keys(object, "a switch setting", &["default"])?;
            let default = field(object, "default")?
                .as_bool()
                .ok_or_else(|| not_json("a switch's \"default\" is not true or false"))?;
            Kind::Switch { default }
        }
        "choice" => {
            keys(object, "a choice setting", &["options", "default"])?;
            choice(object, &name)?
        }
        "color" => {
            keys(object, "a color setting", &["default"])?;
            color(object, &name)?
        }
        other => {
            return Err(refuse(format!(
            "setting \"{name}\": type \"{}\" is not one of number, angle, switch, choice, color",
            shown(other)
        )))
        }
    };
    if name == AMOUNT && !matches!(kind, Kind::Number { min, .. } if min == 0.0) {
        return Err(refuse(
            "setting \"amount\" is a number from 0, since a filter is skipped at 0",
        ));
    }
    Ok(Setting {
        name,
        label,
        help,
        kind,
    })
}

/// The keys one type has besides every setting's.
fn keys(object: &Map<String, Value>, what: &str, own: &[&str]) -> Result<(), Refusal> {
    only(
        object,
        what,
        &[&["name", "label", "help", "type"], own].concat(),
    )
}

fn range(
    object: &Map<String, Value>,
    name: &str,
    otherwise: Option<(f64, f64)>,
) -> Result<(f64, f64, f64), Refusal> {
    let bound = |key: &str, other: Option<f64>| match other {
        Some(value) if !object.contains_key(key) => Ok(value),
        _ => number(object, key),
    };
    let min = bound("min", otherwise.map(|(min, _)| min))?;
    let max = bound("max", otherwise.map(|(_, max)| max))?;
    let default = number(object, "default")?;
    if !(min <= default && default <= max) {
        return Err(refuse(format!(
            "setting \"{name}\": default {default} is outside {min} to {max}"
        )));
    }
    Ok((min, max, default))
}

fn choice(object: &Map<String, Value>, name: &str) -> Result<Kind, Refusal> {
    let listed = list(object, "options")?;
    if listed.len() < LEAST_OPTIONS || listed.len() > MAX_OPTIONS {
        return Err(not_json(&format!(
            "a choice has {LEAST_OPTIONS} to {MAX_OPTIONS} options, not {}",
            listed.len()
        )));
    }
    let mut options: Vec<String> = Vec::new();
    for value in listed {
        let option = value
            .as_str()
            .ok_or_else(|| not_json("an option is not a string"))?;
        if option.is_empty() {
            return Err(not_json("an option is empty"));
        }
        if option.chars().nth(MAX_NAME).is_some() {
            return Err(not_json(&format!(
                "an option is longer than {MAX_NAME} characters"
            )));
        }
        if options.iter().any(|o| o == option) {
            return Err(not_json(&format!("option \"{option}\" is listed twice")));
        }
        options.push(option.to_owned());
    }
    let default = string(object, "default", MAX_BYTES)?;
    if !options.contains(&default) {
        return Err(refuse(format!(
            "setting \"{name}\": default \"{}\" is not one of its options",
            shown(&default)
        )));
    }
    Ok(Kind::Choice { options, default })
}

fn color(object: &Map<String, Value>, name: &str) -> Result<Kind, Refusal> {
    let default = string(object, "default", MAX_BYTES)?;
    let digits = default.strip_prefix('#').unwrap_or_default();
    if !matches!(digits.len(), 6 | 8) || !digits.chars().all(|c| c.is_ascii_hexdigit()) {
        return Err(refuse(format!(
            "setting \"{name}\": default \"{}\" is not a color written #rrggbb or #rrggbbaa",
            shown(&default)
        )));
    }
    Ok(Kind::Color { default })
}
