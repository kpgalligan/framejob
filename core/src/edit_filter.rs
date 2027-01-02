//! Written filters in the two ops that carry them, `set_video` and `set_action_end` (spec §11 WF-17,
//! WF-18, WF-19): what a filter declares, read from the op's `filters`; an entry checked against it
//! and completed; which clips take one; and what an action's end checks of its list.
//!
//! **The declaration is the op's and the app's to fill.** The core has no filesystem, so what a filter's
//! settings are comes with the op, `{"<name>": [<setting>, …]}`, each an entry of
//! `rc_filter_describe`'s `settings` as it stands. Its `name`, `type`, `min`, `max`, `default` and
//! `options` are read and the rest ignored.
//!
//! **A declared entry is stored COMPLETE**: every declared setting, in declared order, one the caller
//! left out at its default, so a later default never changes an old clip.
//!
//! **An entry equal to a stored one is kept as it is stored, declared or not** (spec §11 WF-23 (d)), so
//! a list sent back unchanged is an identity whatever order or spelling it came back in, and is never
//! refused over a setting its filter's file no longer has. Any other whose filter was not declared is
//! refused.
//!
//! What an entry may hold with no declaration at hand is `model_filter.rs`'s.

use serde_json::{Map, Value};

use crate::edit_action_end::END_PATCH;
use crate::edit_adjustment::is_adjustment;
use crate::export::describe;
use crate::model::{Clip, Filter, FilterKind, Source, MAX_FILTERS};
use crate::model_color::color_channels;
use crate::model_filter::{
    float_spelled, is_setting_name, FILTER_MAX_OPTIONS, FILTER_MAX_SETTINGS, FILTER_NAME_RULE,
    FILTER_TEXT_MAX,
};
use crate::model_graphic::check_name;
use crate::patch::unknown_key;
use crate::props_check::in_range;

/// What a declared setting takes.
enum Kind {
    /// A number or an angle.
    Number {
        min: f64,
        max: f64,
    },
    Switch,
    Choice(Vec<String>),
    Color,
}

struct Setting {
    name: String,
    kind: Kind,
    /// As it is stored: a colour as its four channels.
    default: Value,
}

// ---- the declarations ----------------------------------------------------

/// Refuses a `filters` argument the core cannot read, by its path in it.
pub(crate) fn check_declared(filters: &Value) -> Result<(), String> {
    let Value::Object(declared) = filters else {
        return Err(format!(
            "filters must be a json object, not {}",
            describe(filters)
        ));
    };
    for (name, listed) in declared {
        read_declared(name, listed)?;
    }
    Ok(())
}

fn read_declared(name: &str, listed: &Value) -> Result<Vec<Setting>, String> {
    if check_name(name).is_err() {
        return Err(format!("filters key \"{name}\" {FILTER_NAME_RULE}"));
    }
    let path = format!("filters.{name}");
    let Value::Array(listed) = listed else {
        return Err(format!(
            "{path} must be a list of settings, not {}",
            describe(listed)
        ));
    };
    if listed.len() > FILTER_MAX_SETTINGS {
        return Err(format!(
            "{path} must hold at most {FILTER_MAX_SETTINGS} settings, not {}",
            listed.len()
        ));
    }
    let mut settings: Vec<Setting> = Vec::with_capacity(listed.len());
    for (index, value) in listed.iter().enumerate() {
        let here = format!("{path}[{index}]");
        let next = read_setting(&here, value)?;
        if settings.iter().any(|known| known.name == next.name) {
            return Err(format!("{here}.name \"{}\" is listed twice", next.name));
        }
        settings.push(next);
    }
    Ok(settings)
}

fn read_setting(path: &str, value: &Value) -> Result<Setting, String> {
    let of = |key: &str| value.get(key).unwrap_or(&Value::Null);
    let wrong = |key: &str, what: &str| {
        let given = describe(of(key));
        Err(format!("{path}.{key} must be {what}, not {given}"))
    };
    let Some(name) = of("name").as_str().filter(|name| is_setting_name(name)) else {
        return wrong("name", "a setting's name");
    };
    let (kind, default) = match of("type").as_str() {
        Some("number" | "angle") => {
            let number = |key: &str| of(key).as_f64();
            let Some(min) = number("min") else {
                return wrong("min", "a number");
            };
            let Some(max) = number("max") else {
                return wrong("max", "a number");
            };
            let Some(default) = number("default") else {
                return wrong("default", "a number");
            };
            in_range(&format!("{path}.default"), default, min, max)?;
            (Kind::Number { min, max }, Value::from(default))
        }
        Some("switch") => match of("default") {
            Value::Bool(on) => (Kind::Switch, Value::Bool(*on)),
            _ => return wrong("default", "true or false"),
        },
        Some("choice") => {
            let Some(options) = read_options(of("options")) else {
                let most = format!("1 to {FILTER_MAX_OPTIONS} names");
                return wrong("options", &most);
            };
            match of("default") {
                Value::String(name) if options.contains(name) => {
                    let default = Value::String(name.clone());
                    (Kind::Choice(options), default)
                }
                _ => return wrong("default", &format!("one of {}", options.join(", "))),
            }
        }
        Some("color") => {
            let hex = of("default").as_str().filter(|text| text.starts_with('#'));
            let Some(bytes) = hex.and_then(color_channels) else {
                return wrong("default", "a color written #rrggbb or #rrggbbaa");
            };
            let channels = bytes.map(|byte| f64::from(byte) / 255.0);
            (Kind::Color, Value::from(channels.to_vec()))
        }
        _ => return wrong("type", "one of number, angle, switch, choice, color"),
    };
    Ok(Setting {
        name: name.to_string(),
        kind,
        default,
    })
}

fn read_options(value: &Value) -> Option<Vec<String>> {
    let listed = value.as_array()?;
    let options: Vec<String> = listed
        .iter()
        .filter_map(Value::as_str)
        .filter(|text| (1..=FILTER_TEXT_MAX).contains(&text.chars().count()))
        .map(String::from)
        .collect();
    let all = options.len() == listed.len() && (1..=FILTER_MAX_OPTIONS).contains(&options.len());
    all.then_some(options)
}

// ---- an entry against its declaration --------------------------------------

/// Where a list sits in the patch its refusals name: what the patch is called, and the path its own
/// walk has for the list. A range is named from the clip, `video.filters[0]…`, in either.
struct Door {
    subject: &'static str,
    list: &'static str,
}

const VIDEO_DOOR: Door = Door {
    subject: "a video patch",
    list: "filters",
};
const END_DOOR: Door = Door {
    subject: END_PATCH,
    list: "video.filters",
};

/// Settles each written filter of `list`, a `set_video`'s (the module doc). `kept` is what the clip
/// stored, `key` the path a range is named by.
pub(crate) fn settle_filters(
    list: &mut [Filter],
    kept: &[Filter],
    declared: Option<&Value>,
    key: &str,
) -> Result<(), String> {
    settle(list, kept, declared, key, &VIDEO_DOOR)
}

fn settle(
    list: &mut [Filter],
    kept: &[Filter],
    declared: Option<&Value>,
    key: &str,
    door: &Door,
) -> Result<(), String> {
    for (index, entry) in list.iter_mut().enumerate() {
        if entry.kind != FilterKind::Custom {
            continue;
        }
        let name = entry.filter.clone().unwrap_or_default();
        if let Some(stored) = kept.iter().find(|stored| *stored == entry) {
            *entry = stored.clone();
        } else if let Some(listed) = declared.and_then(|filters| filters.get(&name)) {
            let settings = read_declared(&name, listed)?;
            let given = entry.settings.clone().unwrap_or_default();
            let at = format!("[{index}].settings");
            entry.settings = Some(complete(&settings, &given, &at, key, door)?);
        } else {
            return Err(format!(
                "{key}[{index}] names the filter \"{name}\", whose settings did not come with the op"
            ));
        }
    }
    Ok(())
}

/// `given` checked against `settings` and answered whole, in declared order.
fn complete(
    settings: &[Setting],
    given: &Map<String, Value>,
    at: &str,
    key: &str,
    door: &Door,
) -> Result<Map<String, Value>, String> {
    let walked = |name: &str| format!("{}{at}.{name}", door.list);
    if let Some(name) = given
        .keys()
        .find(|name| settings.iter().all(|known| known.name != **name))
    {
        return Err(unknown_key(&walked(name), door.subject));
    }
    let mut whole = Map::new();
    for setting in settings {
        let mut value = match given.get(&setting.name) {
            None => setting.default.clone(),
            Some(value) => {
                if let Some(expected) = wrong_kind(&setting.kind, value) {
                    return Err(format!(
                        "bad value at \"{}\" in {}: expected {expected}, not {}",
                        walked(&setting.name),
                        door.subject,
                        describe(value)
                    ));
                }
                check_range(&format!("{key}{at}.{}", setting.name), &setting.kind, value)?;
                value.clone()
            }
        };
        float_spelled(&mut value);
        whole.insert(setting.name.clone(), value);
    }
    Ok(whole)
}

/// What the setting takes, when `value` is not that.
fn wrong_kind(kind: &Kind, value: &Value) -> Option<&'static str> {
    let (fits, expected) = match kind {
        Kind::Number { .. } => (value.is_number(), "a number"),
        Kind::Switch => (value.is_boolean(), "true or false"),
        Kind::Choice(_) => (value.is_string(), "a string"),
        Kind::Color => (
            value
                .as_array()
                .is_some_and(|c| c.len() == 4 && c.iter().all(Value::is_number)),
            "a list of 4 numbers",
        ),
    };
    (!fits).then_some(expected)
}

fn check_range(key: &str, kind: &Kind, value: &Value) -> Result<(), String> {
    match kind {
        Kind::Number { min, max } => {
            in_range(key, value.as_f64().unwrap_or(f64::NAN), *min, *max)?;
        }
        Kind::Color => {
            for channel in value.as_array().into_iter().flatten() {
                in_range(key, channel.as_f64().unwrap_or(f64::NAN), 0.0, 1.0)?;
            }
        }
        Kind::Choice(options) => {
            if !options.iter().any(|option| value == option) {
                return Err(format!(
                    "{key} must be one of {}, not {}",
                    options.join(", "),
                    describe(value)
                ));
            }
        }
        Kind::Switch => {}
    }
    Ok(())
}

// ---- the clip, and an action's end -----------------------------------------

/// The two clips that take no written filter (spec §11 WF-19): an adjustment clip, until what is
/// behind it can be filtered, and a nest clip, whose own filters flattening drops. The seven have
/// `edit_adjustment.rs`'s rule and, on a nest, none (#877).
pub(crate) fn check_filter_clip(clip: &Clip, filters: &[Filter]) -> Result<(), String> {
    let Some(written) = filters.iter().find(|f| f.kind == FilterKind::Custom) else {
        return Ok(());
    };
    if is_adjustment(clip) {
        return Err(format!(
            "clip {} is an adjustment clip and cannot take the {} filter",
            clip.id,
            written.filter.as_deref().unwrap_or_default()
        ));
    }
    if matches!(clip.source, Source::Nest { .. }) {
        return Err(format!(
            "clip {} shows a nest and cannot take a filter; put it on the clips inside",
            clip.id
        ));
    }
    Ok(())
}

/// What an end patch's `video.filters` is held to, where an end is checked for little else (spec §11
/// WF-18): at most four filters and a strength in range (#886), the clip's own rule, and each written
/// filter settled as `set_video`'s is, its completed entry written back into `patch`. "Kept" is the
/// stored end's list and the clip's own. A stored end nothing wrote through here may hold anything,
/// so an entry of it that does not read is passed over.
pub(crate) fn settle_end_filters(
    clip: &Clip,
    stored_end: &Value,
    patch: &mut Value,
    declared: Option<&Value>,
) -> Result<(), String> {
    const LIST: &str = "/video/filters";
    let read = |entry: &Value| serde_json::from_value::<Filter>(entry.clone());
    let Some(Value::Array(entries)) = patch.pointer_mut(LIST) else {
        return Ok(());
    };
    if entries.len() > MAX_FILTERS {
        return Err(format!(
            "video.filters must hold at most {MAX_FILTERS} filters, not {}",
            entries.len()
        ));
    }
    let mut list = entries
        .iter()
        .map(read)
        .collect::<Result<Vec<Filter>, _>>()
        .map_err(|why| format!("bad value at \"video.filters\" in {END_PATCH}: {why}"))?;
    for (index, filter) in list.iter().enumerate() {
        let key = format!("video.filters[{index}].amount");
        in_range(&key, filter.amount, 0.0, 1.0)?;
    }
    check_filter_clip(clip, &list)?;
    let mut kept: Vec<Filter> = match stored_end.pointer(LIST) {
        Some(Value::Array(stored)) => stored.iter().filter_map(|e| read(e).ok()).collect(),
        _ => Vec::new(),
    };
    kept.extend(clip.video.iter().flat_map(|video| video.filters.clone()));
    settle(&mut list, &kept, declared, "video.filters", &END_DOOR)?;
    for (entry, filter) in entries.iter_mut().zip(&list) {
        // The seven stay as they were sent.
        if filter.kind == FilterKind::Custom {
            *entry = crate::actions::to_json(filter);
        }
    }
    Ok(())
}
