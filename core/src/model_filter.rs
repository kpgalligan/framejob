//! A filter entry of `video.filters` as JSON (format version 49, spec §11 WF-16): the two shapes it is
//! saved in, the one spelling of a setting's numbers, the shape check every door and `validate`
//! share, and what the patch walk asks of an entry.
//!
//! The seven built in are `{"kind", "amount"}`, as they always were. A written filter is
//! `{"kind": "custom", "filter": <name>, "settings": {…}}`: the stem of its file in `filters/` and a
//! value per setting. Its keys and their order, the name rules and the spelling below are permanent.
//!
//! **Every number in `settings` is written as a float** ([`float_spelled`]). `actions.rs` ramps a pair
//! of whole numbers in whole numbers, and Swift's JSON writer spells `1.0` as `1`, so a ramp from 0 to 1
//! would jump once and an entry sent back unchanged would not equal the stored one. Reading an entry
//! spells it, so a file, a merged patch and a pasted payload all end with the one spelling.
//!
//! The core never reads the filter's file, so nothing here knows what a setting means: a value's own
//! JSON kind says what it is (a list is a colour, a string a choice). `edit_filter.rs` checks an entry
//! against what its filter declares. The four limits restate the checker crate's, which no module
//! of the model may name (spec §11 G-2); `filter_ffi.rs` holds them equal. A `settings` map is changed by
//! `insert` and `shift_remove` only, `model_graphic.rs`'s rule.

use serde::de::Error as _;
use serde::ser::SerializeMap;
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use serde_json::{json, Map, Number, Value};

use crate::export::describe;
use crate::model::{Clip, Filter, FilterKind};
use crate::model_graphic::check_name;
use crate::patch::unknown_key;
use crate::props_check::in_range;

/// The most settings a filter declares, so the most an entry holds.
pub const FILTER_MAX_SETTINGS: usize = 12;
/// The most options a choice has.
pub const FILTER_MAX_OPTIONS: usize = 16;
/// The most characters of a choice's option.
pub const FILTER_TEXT_MAX: usize = 64;
/// The most characters of a setting's name.
pub const FILTER_SETTING_NAME_MAX: usize = 32;

/// A bad filter name's clause, for the ops and `validate` alike.
pub(crate) const FILTER_NAME_RULE: &str = "is not a filter name (lowercase letters, digits and -, \
     starting with a letter or a digit, at most 63 characters)";

impl Serialize for Filter {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        let mut entry = serializer.serialize_map(None)?;
        entry.serialize_entry("kind", &self.kind)?;
        if self.kind == FilterKind::Custom {
            entry.serialize_entry("filter", self.filter.as_deref().unwrap_or_default())?;
            entry.serialize_entry("settings", &self.settings.clone().unwrap_or_default())?;
        } else {
            entry.serialize_entry("amount", &self.amount)?;
        }
        entry.end()
    }
}

/// An entry as read, before its `kind` says which keys are its own. The other shape's are values
/// nobody judges, so a file's stray key stays ignored.
#[derive(Deserialize)]
#[serde(default)]
struct Entry {
    kind: FilterKind,
    amount: Value,
    filter: Value,
    settings: Option<Value>,
}

impl Default for Entry {
    fn default() -> Self {
        let filter = Filter::default();
        Entry {
            kind: filter.kind,
            amount: Value::from(filter.amount),
            filter: Value::Null,
            settings: None,
        }
    }
}

impl<'de> Deserialize<'de> for Filter {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let entry = Entry::deserialize(deserializer)?;
        if entry.kind != FilterKind::Custom {
            return Ok(Filter {
                kind: entry.kind,
                amount: f64::deserialize(entry.amount).map_err(D::Error::custom)?,
                ..Filter::default()
            });
        }
        let Value::String(name) = entry.filter else {
            return Err(D::Error::custom(format!(
                "a custom filter's \"filter\" must be its name, not {}",
                describe(&entry.filter)
            )));
        };
        let mut settings = match entry.settings {
            None => Map::new(),
            Some(Value::Object(settings)) => settings,
            Some(other) => {
                return Err(D::Error::custom(format!(
                    "a custom filter's \"settings\" must be an object, not {}",
                    describe(&other)
                )))
            }
        };
        settings.values_mut().for_each(float_spelled);
        Ok(Filter {
            kind: FilterKind::Custom,
            // It has none: 0, so nothing that reads one draws anything.
            amount: 0.0,
            filter: Some(name),
            settings: Some(settings),
        })
    }
}

/// Rewrites each number of a setting's value as a float, a colour's channels included: the one
/// spelling rule (the module doc).
pub(crate) fn float_spelled(value: &mut Value) {
    match value {
        Value::Number(number) => {
            if let Some(float) = number.as_f64().and_then(Number::from_f64) {
                *number = float;
            }
        }
        Value::Array(items) => items.iter_mut().for_each(float_spelled),
        _ => {}
    }
}

/// The patch template's one `filters` entry: every key either shape has, so the walk knows each.
/// Which of them go together is [`check_entry_keys`]'.
pub(crate) fn template_entry() -> Value {
    json!({"kind": "blur", "amount": 0.5, "filter": "", "settings": {}})
}

/// The keys one entry of a PATCH's `filters` must name and may not. A list replaces whole, so what an
/// entry leaves out would be invented: a built-in kind names its `amount`, a written filter its
/// `filter`. A key of the other shape is an unknown one. `settings` may be left out, and is completed.
pub(crate) fn check_entry_keys(entry: &Value, subject: &str, path: &str) -> Result<(), String> {
    let Value::Object(given) = entry else {
        return Ok(());
    };
    let (own, strange): (_, &[&str]) = match given.get("kind").and_then(Value::as_str) {
        Some("custom") => ("filter", &["amount"]),
        _ => ("amount", &["filter", "settings"]),
    };
    for key in ["kind", own] {
        if given.get(key).unwrap_or(&Value::Null).is_null() {
            return Err(format!("missing key \"{path}.{key}\" in {subject}"));
        }
    }
    match strange.iter().find(|key| given.contains_key(**key)) {
        Some(key) => Err(unknown_key(&format!("{path}.{key}"), subject)),
        None => Ok(()),
    }
}

/// A setting's name by the crate's rule: a letter, then letters, digits and `_`, at most 32.
pub(crate) fn is_setting_name(name: &str) -> bool {
    name.starts_with(|c: char| c.is_ascii_alphabetic())
        && name.len() <= FILTER_SETTING_NAME_MAX
        && name.chars().all(|c| c.is_ascii_alphanumeric() || c == '_')
}

/// What a written filter's entry may hold with no file at hand: a filter's name, at most twelve
/// settings with a setting's name each, and values that are one of the five types'. One of the seven
/// passes. `key` is the entry's path, `video.filters[0]`.
pub(crate) fn check_filter_shape(key: &str, filter: &Filter) -> Result<(), String> {
    if filter.kind != FilterKind::Custom {
        return Ok(());
    }
    let name = filter.filter.as_deref().unwrap_or_default();
    if check_name(name).is_err() {
        return Err(format!("{key}.filter \"{name}\" {FILTER_NAME_RULE}"));
    }
    let Some(settings) = &filter.settings else {
        return Ok(());
    };
    if settings.len() > FILTER_MAX_SETTINGS {
        return Err(format!(
            "{key}.settings must hold at most {FILTER_MAX_SETTINGS} settings, not {}",
            settings.len()
        ));
    }
    for (name, value) in settings {
        if !is_setting_name(name) {
            return Err(format!(
                "{key}.settings key \"{name}\" is not a setting name (a letter, then letters, \
                 digits and _, at most {FILTER_SETTING_NAME_MAX} characters)"
            ));
        }
        check_value(&format!("{key}.settings.{name}"), value)?;
    }
    Ok(())
}

fn check_value(key: &str, value: &Value) -> Result<(), String> {
    match value {
        Value::Number(_) | Value::Bool(_) => return Ok(()),
        Value::String(text) if (1..=FILTER_TEXT_MAX).contains(&text.chars().count()) => {
            return Ok(())
        }
        Value::Array(channels) if channels.len() == 4 && channels.iter().all(Value::is_number) => {
            for channel in channels.iter().filter_map(Value::as_f64) {
                in_range(key, channel, 0.0, 1.0)?;
            }
            return Ok(());
        }
        _ => {}
    }
    Err(format!(
        "{key} must be a number, true or false, a choice of 1 to {FILTER_TEXT_MAX} characters or a \
         color's four numbers, not {}",
        describe(value)
    ))
}

/// `validate`'s check of a clip's own entries. An action's end is not read, as no end is. `whose` is
/// `check_clips`' container clause (`" in nest 4"`).
pub(crate) fn check_stored_filters(clip: &Clip, whose: &str) -> Result<(), String> {
    let filters = clip.video.iter().flat_map(|video| &video.filters);
    for (index, filter) in filters.enumerate() {
        if let Some(name) = filter.filter.as_deref().filter(|n| check_name(n).is_err()) {
            return Err(format!(
                "clip {}{whose} has filter name \"{name}\", which {FILTER_NAME_RULE}",
                clip.id
            ));
        }
        check_filter_shape(&format!("video.filters[{index}]"), filter)
            .map_err(|why| format!("clip {}{whose}: {why}", clip.id))?;
    }
    Ok(())
}
