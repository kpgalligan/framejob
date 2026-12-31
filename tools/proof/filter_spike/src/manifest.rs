//! The block at the top of a filter file: its name, author, settings and passes, read by hand
//! from `serde_json::Value` so that every refusal is one of the trial's own sentences.

use serde_json::{Map, Value};

use crate::check::Refusal;

pub const MAX_BYTES: usize = 65_536;
pub const MAX_SETTINGS: usize = 8;
pub const MAX_PASSES: usize = 4;
const OPEN: &str = "/*filter";
const SCALES: [f64; 3] = [1.0, 0.5, 0.25];

#[derive(Debug, Clone)]
pub struct Setting {
    pub name: String,
    pub min: f64,
    pub max: f64,
    pub default: f64,
}

#[derive(Debug, Clone)]
pub struct Pass {
    pub function: String,
    pub scale: f64,
}

#[derive(Debug, Clone)]
pub struct Manifest {
    pub name: String,
    pub author: String,
    pub settings: Vec<Setting>,
    pub passes: Vec<Pass>,
}

pub fn read(text: &str) -> Result<Manifest, Refusal> {
    if text.len() > MAX_BYTES {
        return Err(refuse(format!(
            "the file is {} bytes; at most {}",
            grouped(text.len() as u64),
            grouped(MAX_BYTES as u64)
        )));
    }
    let block = text
        .strip_prefix(OPEN)
        .and_then(|rest| rest.split_once("*/"))
        .map(|(block, _)| block)
        .ok_or_else(|| {
            refuse(
                "the file must start with a /*filter … */ block holding its name, settings and \
                 passes"
                    .into(),
            )
        })?;
    let value: Value = serde_json::from_str(block).map_err(|e| not_json(&e.to_string()))?;
    let object = value
        .as_object()
        .ok_or_else(|| not_json("it is not an object"))?;
    only(
        object,
        "the block",
        &["name", "author", "settings", "passes"],
    )?;
    let name = string(object, "name")?;
    let author = string(object, "author")?;
    let settings = list(object, "settings")?;
    let passes = list(object, "passes")?;
    if settings.len() > MAX_SETTINGS {
        return Err(refuse(format!(
            "a filter has at most {MAX_SETTINGS} settings, not {}",
            settings.len()
        )));
    }
    if passes.is_empty() || passes.len() > MAX_PASSES {
        return Err(refuse(format!(
            "a filter has 1 to {MAX_PASSES} passes, not {}",
            passes.len()
        )));
    }
    let settings = settings
        .iter()
        .map(setting)
        .collect::<Result<Vec<_>, _>>()?;
    let passes = passes.iter().map(pass).collect::<Result<Vec<_>, _>>()?;
    for s in &settings {
        if !(s.min <= s.default && s.default <= s.max) {
            return Err(refuse(format!(
                "setting \"{}\": default {} is outside {} to {}",
                s.name, s.default, s.min, s.max
            )));
        }
    }
    let last = passes[passes.len() - 1].scale;
    if last != 1.0 {
        return Err(refuse(format!(
            "the last pass draws at full size, not {last}"
        )));
    }
    Ok(Manifest {
        name,
        author,
        settings,
        passes,
    })
}

fn setting(value: &Value) -> Result<Setting, Refusal> {
    let object = value
        .as_object()
        .ok_or_else(|| not_json("a setting is not an object"))?;
    only(object, "a setting", &["name", "min", "max", "default"])?;
    Ok(Setting {
        name: identifier(object, "name")?,
        min: number(object, "min")?,
        max: number(object, "max")?,
        default: number(object, "default")?,
    })
}

fn pass(value: &Value) -> Result<Pass, Refusal> {
    let object = value
        .as_object()
        .ok_or_else(|| not_json("a pass is not an object"))?;
    only(object, "a pass", &["fn", "scale"])?;
    let scale = if object.contains_key("scale") {
        number(object, "scale")?
    } else {
        1.0
    };
    if !SCALES.contains(&scale) {
        return Err(not_json(&format!(
            "a pass's scale is 1, 0.5 or 0.25, not {scale}"
        )));
    }
    Ok(Pass {
        function: identifier(object, "fn")?,
        scale,
    })
}

fn refuse(sentence: String) -> Refusal {
    Refusal::new("manifest", sentence)
}

fn not_json(why: &str) -> Refusal {
    refuse(format!("the filter block is not JSON: {why}"))
}

fn only(object: &Map<String, Value>, what: &str, keys: &[&str]) -> Result<(), Refusal> {
    match object.keys().find(|key| !keys.contains(&key.as_str())) {
        Some(key) => Err(not_json(&format!("{what} has no key \"{key}\""))),
        None => Ok(()),
    }
}

fn field<'a>(object: &'a Map<String, Value>, key: &str) -> Result<&'a Value, Refusal> {
    object
        .get(key)
        .ok_or_else(|| not_json(&format!("missing \"{key}\"")))
}

fn string(object: &Map<String, Value>, key: &str) -> Result<String, Refusal> {
    let value = field(object, key)?.as_str();
    value
        .map(str::to_owned)
        .ok_or_else(|| not_json(&format!("\"{key}\" is not a string")))
}

fn list<'a>(object: &'a Map<String, Value>, key: &str) -> Result<&'a Vec<Value>, Refusal> {
    field(object, key)?
        .as_array()
        .ok_or_else(|| not_json(&format!("\"{key}\" is not a list")))
}

/// A number the graphics card's 32-bit float holds as a finite value.
fn number(object: &Map<String, Value>, key: &str) -> Result<f64, Refusal> {
    let value = field(object, key)?
        .as_f64()
        .filter(|v| (*v as f32).is_finite());
    value.ok_or_else(|| not_json(&format!("\"{key}\" is not a number")))
}

fn identifier(object: &Map<String, Value>, key: &str) -> Result<String, Refusal> {
    let text = string(object, key)?;
    let mut characters = text.chars();
    let starts = characters.next().is_some_and(|c| c.is_ascii_alphabetic());
    if starts && characters.all(|c| c.is_ascii_alphanumeric() || c == '_') {
        Ok(text)
    } else {
        Err(not_json(&format!("\"{key}\" is not a name: {text}")))
    }
}

pub fn grouped(n: u64) -> String {
    let digits = n.to_string();
    let mut out = String::new();
    for (i, digit) in digits.chars().enumerate() {
        if i > 0 && (digits.len() - i).is_multiple_of(3) {
            out.push(',');
        }
        out.push(digit);
    }
    out
}
