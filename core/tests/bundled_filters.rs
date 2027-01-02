//! The filters Frame Job comes with, `app/Resources/Filters/` (spec §11 WF-22): exactly these files,
//! each past the whole check, each declaring exactly what the table here says, which a saved project
//! depends on, and one of them put on a clip with what it declares. No Metal text is compiled.

mod common;

use std::ffi::c_char;
use std::fs;
use std::path::{Path, PathBuf};
use std::ptr;

use common::{take_string, Handle};
use framejob_core::ffi_filter::{rc_filter_compile, rc_filter_describe, rc_filter_free};
use framejob_core::RC_FORMAT_VERSION;
use serde_json::{json, Value};

const FOLDER: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../app/Resources/Filters");

/// A setting's name, label, min, max and default; every one is a `number`.
type Row = (&'static str, &'static str, f64, f64, f64);

/// Each file's stem, its filter's name and its settings in order.
const TABLE: [(&str, &str, &[Row]); 3] = [
    (
        "posterize",
        "Posterize",
        &[
            ("amount", "Amount", 0.0, 1.0, 0.5),
            ("steps", "Steps", 2.0, 32.0, 5.0),
        ],
    ),
    (
        "solarize",
        "Solarize",
        &[
            ("amount", "Amount", 0.0, 1.0, 0.5),
            ("level", "Level", 0.0, 1.0, 0.6),
        ],
    ),
    (
        "threshold",
        "Threshold",
        &[
            ("amount", "Amount", 0.0, 1.0, 0.5),
            ("level", "Level", 0.0, 1.0, 0.5),
            ("softness", "Softness", 0.0, 0.5, 0.02),
        ],
    ),
];

/// What `rc_filter_describe` answers for the bundled `stem`, which the check must accept.
fn described(stem: &str) -> Value {
    let text =
        fs::read(Path::new(FOLDER).join(format!("{stem}.fjfilter"))).expect("a bundled file");
    let mut diag: *mut c_char = ptr::null_mut();
    let filter = unsafe { rc_filter_compile(text.as_ptr(), text.len(), &mut diag) };
    let said = take_string(diag);
    assert!(!filter.is_null() && said.is_none(), "{stem}: {said:?}");
    let answer = take_string(unsafe { rc_filter_describe(filter) }).expect("a description");
    unsafe { rc_filter_free(filter) };
    serde_json::from_str(&answer).expect("JSON")
}

#[test]
fn the_folder_holds_the_three_files_and_nothing_else() {
    let mut found: Vec<PathBuf> = fs::read_dir(FOLDER)
        .expect("the folder")
        .map(|entry| entry.expect("an entry").path())
        .collect();
    found.sort();
    let wanted: Vec<PathBuf> = TABLE
        .iter()
        .map(|(stem, _, _)| Path::new(FOLDER).join(format!("{stem}.fjfilter")))
        .collect();
    assert_eq!(found, wanted);
}

#[test]
fn each_declares_what_a_saved_project_depends_on() {
    for (stem, name, rows) in TABLE {
        let answer = described(stem);
        assert_eq!(answer["name"], json!(name));
        assert_eq!(answer["author"], json!("Frame Job"), "{stem}");
        let settings: Vec<Value> = answer["settings"]
            .as_array()
            .expect("settings")
            .iter()
            .map(|s| {
                json!([
                    s["name"],
                    s["label"],
                    s["type"],
                    s["min"],
                    s["max"],
                    s["default"]
                ])
            })
            .collect();
        let wanted: Vec<Value> = rows
            .iter()
            .map(|(name, label, min, max, default)| {
                json!([name, label, "number", min, max, default])
            })
            .collect();
        assert_eq!(settings, wanted, "{stem}");
    }
}

#[test]
fn each_is_one_pass_at_full_size_with_no_blur_step() {
    for (stem, _, _) in TABLE {
        let answer = described(stem);
        let passes = answer["passes"].as_array().expect("passes");
        assert_eq!(passes.len(), 1, "{stem}");
        assert_eq!(passes[0]["fn"], json!(stem));
        assert_eq!(passes[0]["scale"].as_f64(), Some(1.0), "{stem}");
        assert!(passes[0].get("blur").is_none(), "{stem}");
    }
}

#[test]
fn one_named_bare_is_stored_with_every_setting_at_its_default() {
    let clip = json!({"id": 2, "track": 1, "start": 0, "duration": 600_000,
                      "source": {"kind": "text"}, "video": {}, "text": {"content": "A"}});
    let project = Handle::from_value(&json!({
        "version": RC_FORMAT_VERSION,
        "canvas": {"width": 640, "height": 360, "fps": [30, 1], "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [], "tracks": [{"id": 1, "name": "1"}], "nests": [],
        "clips": [clip],
        "next_id": 10
    }));
    let edited = project.apply(&json!({
        "op": "set_video", "clips": [2],
        "patch": {"filters": [{"kind": "custom", "filter": "posterize"}]},
        "filters": {"posterize": described("posterize")["settings"]}
    }));
    let text: String = edited.to_json().split_whitespace().collect();
    assert!(
        text.contains(
            r#"{"kind":"custom","filter":"posterize","settings":{"amount":0.5,"steps":5.0}}"#
        ),
        "{text}"
    );
}
