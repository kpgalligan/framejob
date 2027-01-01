//! The block at the top of a filter file (spec §11 WF-8): its format, name, author, settings and
//! passes, read by hand from `serde_json::Value` so that every refusal is one of the crate's own
//! sentences. Every count and length is held to its limit before anything is made of it.

use serde_json::{Map, Value};

use crate::refusal::{grouped, grouped_number, shown, Refusal, Stage};
use crate::settings::{self, Kind, Setting, MAX_HELP, MAX_NAME};

pub const FORMAT: u64 = 1;
pub const MAX_BYTES: usize = 65_536;
pub const MAX_PASSES: usize = 4;
/// A blur step's reach, in `frame.unit`s.
pub const MAX_REACH: f64 = 120.0;

const OPEN: &str = "/*filter";
const SCALES: [f64; 3] = [1.0, 0.5, 0.25];

#[derive(Debug, Clone)]
pub enum Pass {
    Function {
        name: String,
        scale: f64,
    },
    Blur {
        reach: f64,
        by: Option<String>,
        angle: Option<String>,
    },
}

#[derive(Debug, Clone)]
pub struct Manifest {
    pub name: String,
    pub author: String,
    pub description: Option<String>,
    pub settings: Vec<Setting>,
    pub passes: Vec<Pass>,
}

impl Manifest {
    /// Each function pass: its place among the passes, its function and its scale.
    pub fn functions(&self) -> impl Iterator<Item = (usize, &str, f64)> {
        let each = self.passes.iter().enumerate();
        each.filter_map(|(index, pass)| match pass {
            Pass::Function { name, scale } => Some((index, name.as_str(), *scale)),
            Pass::Blur { .. } => None,
        })
    }
}

/// The file's text, when it is one and is no longer than a file may be.
pub fn text(bytes: &[u8]) -> Result<&str, Refusal> {
    if bytes.len() > MAX_BYTES {
        return Err(refuse(format!(
            "the file is {} bytes; at most {}",
            grouped(bytes.len() as u64),
            grouped(MAX_BYTES as u64)
        )));
    }
    std::str::from_utf8(bytes).map_err(|_| refuse("the file is not UTF-8 text"))
}

pub fn read(text: &str) -> Result<Manifest, Refusal> {
    let block = text
        .strip_prefix(OPEN)
        .and_then(|rest| rest.split_once("*/"))
        .map(|(block, _)| block)
        .ok_or_else(|| {
            refuse(
                "the file must start with a /*filter … */ block holding its name, settings and \
                 passes",
            )
        })?;
    let value: Value = serde_json::from_str(block).map_err(|e| not_json(&e.to_string()))?;
    let object = value
        .as_object()
        .ok_or_else(|| not_json("it is not an object"))?;
    // Before anything else: a later format may hold what this one does not know.
    let format = field(object, "format")?
        .as_u64()
        .ok_or_else(|| not_json("\"format\" is not a whole number"))?;
    if format != FORMAT {
        return Err(refuse(format!(
            "this file is filter format {format}; this version of Frame Job reads format {FORMAT}"
        )));
    }
    only(
        object,
        "the block",
        &[
            "format",
            "name",
            "author",
            "description",
            "settings",
            "passes",
        ],
    )?;
    let name = named(object, "name", MAX_NAME)?;
    let author = string(object, "author", MAX_NAME)?;
    let description = optional(object, "description", MAX_HELP)?;
    let listed = list(object, "settings")?;
    let passes = list(object, "passes")?;
    let settings = settings::read(listed, passes.len())?;
    let passes = passes
        .iter()
        .enumerate()
        .map(|(index, value)| pass(value, index + 1, &settings))
        .collect::<Result<Vec<_>, _>>()?;
    if let Some(Pass::Function { scale, .. }) = passes.last() {
        if *scale != 1.0 {
            return Err(refuse(format!(
                "the last pass draws at full size, not {scale}"
            )));
        }
    }
    Ok(Manifest {
        name,
        author,
        description,
        settings,
        passes,
    })
}

fn pass(value: &Value, number: usize, settings: &[Setting]) -> Result<Pass, Refusal> {
    let object = value
        .as_object()
        .ok_or_else(|| not_json("a pass is not an object"))?;
    if let Some(step) = object.get("blur") {
        only(object, "a blur step", &["blur"])?;
        return blur(step, number, settings);
    }
    only(object, "a pass", &["fn", "scale"])?;
    let scale = if object.contains_key("scale") {
        self::number(object, "scale")?
    } else {
        1.0
    };
    if !SCALES.contains(&scale) {
        return Err(not_json(&format!(
            "a pass's scale is 1, 0.5 or 0.25, not {scale}"
        )));
    }
    Ok(Pass::Function {
        name: identifier(object, "fn", MAX_BYTES)?,
        scale,
    })
}

fn blur(value: &Value, number: usize, settings: &[Setting]) -> Result<Pass, Refusal> {
    let object = value
        .as_object()
        .ok_or_else(|| not_json("\"blur\" is not an object"))?;
    only(object, "a blur step", &["reach", "by", "angle"])?;
    let reach = self::number(object, "reach")?;
    if reach > MAX_REACH {
        return Err(refuse(format!(
            "pass {number} blurs by {} units; at most {MAX_REACH}",
            grouped_number(reach)
        )));
    }
    if reach <= 0.0 {
        return Err(refuse(format!(
            "pass {number} blurs by {} units; a reach is above 0",
            grouped_number(reach)
        )));
    }
    let of = |name: &str| settings.iter().find(|s| s.name == name).map(|s| &s.kind);
    let by = optional(object, "by", MAX_BYTES)?;
    if let Some(name) = &by {
        let Some(Kind::Number { max, .. }) = of(name) else {
            return Err(refuse(format!(
                "pass {number} blurs by \"{}\", which is not one of its number settings",
                shown(name)
            )));
        };
        if *max <= 0.0 {
            return Err(refuse(format!(
                "pass {number} blurs by \"{name}\", whose maximum is not above 0"
            )));
        }
    }
    let angle = optional(object, "angle", MAX_BYTES)?;
    if let Some(name) = &angle {
        if !matches!(of(name), Some(Kind::Angle { .. })) {
            return Err(refuse(format!(
                "pass {number} blurs along \"{}\", which is not one of its angle settings",
                shown(name)
            )));
        }
    }
    Ok(Pass::Blur { reach, by, angle })
}

pub(crate) fn refuse(sentence: impl Into<String>) -> Refusal {
    Refusal::new(Stage::Manifest, sentence)
}

pub(crate) fn not_json(why: &str) -> Refusal {
    refuse(format!("the filter block is not JSON: {why}"))
}

pub(crate) fn only(object: &Map<String, Value>, what: &str, keys: &[&str]) -> Result<(), Refusal> {
    match object.keys().find(|key| !keys.contains(&key.as_str())) {
        Some(key) => Err(not_json(&format!("{what} has no key \"{}\"", shown(key)))),
        None => Ok(()),
    }
}

pub(crate) fn field<'a>(object: &'a Map<String, Value>, key: &str) -> Result<&'a Value, Refusal> {
    object
        .get(key)
        .ok_or_else(|| not_json(&format!("missing \"{key}\"")))
}

pub(crate) fn string(
    object: &Map<String, Value>,
    key: &str,
    most: usize,
) -> Result<String, Refusal> {
    let text = field(object, key)?
        .as_str()
        .ok_or_else(|| not_json(&format!("\"{key}\" is not a string")))?;
    if text.chars().nth(most).is_some() {
        return Err(not_json(&format!(
            "\"{key}\" is longer than {most} characters"
        )));
    }
    Ok(text.to_owned())
}

/// A string of at least one character.
pub(crate) fn named(
    object: &Map<String, Value>,
    key: &str,
    most: usize,
) -> Result<String, Refusal> {
    let text = string(object, key, most)?;
    if text.is_empty() {
        return Err(not_json(&format!("\"{key}\" is empty")));
    }
    Ok(text)
}

pub(crate) fn optional(
    object: &Map<String, Value>,
    key: &str,
    most: usize,
) -> Result<Option<String>, Refusal> {
    object
        .contains_key(key)
        .then(|| string(object, key, most))
        .transpose()
}

pub(crate) fn list<'a>(
    object: &'a Map<String, Value>,
    key: &str,
) -> Result<&'a Vec<Value>, Refusal> {
    field(object, key)?
        .as_array()
        .ok_or_else(|| not_json(&format!("\"{key}\" is not a list")))
}

/// A number the graphics card's 32-bit float holds as a finite value.
pub(crate) fn number(object: &Map<String, Value>, key: &str) -> Result<f64, Refusal> {
    let value = field(object, key)?
        .as_f64()
        .filter(|v| (*v as f32).is_finite());
    value.ok_or_else(|| not_json(&format!("\"{key}\" is not a number")))
}

/// A letter, then letters, digits and `_`.
pub(crate) fn identifier(
    object: &Map<String, Value>,
    key: &str,
    most: usize,
) -> Result<String, Refusal> {
    let text = string(object, key, most)?;
    let mut characters = text.chars();
    let starts = characters.next().is_some_and(|c| c.is_ascii_alphabetic());
    if starts && characters.all(|c| c.is_ascii_alphanumeric() || c == '_') {
        Ok(text)
    } else {
        Err(not_json(&format!(
            "\"{key}\" is not a name: {}",
            shown(&text)
        )))
    }
}
