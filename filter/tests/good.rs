//! The files the check accepts, and what it says of each.

mod common;

use common::{accepted, all, fixture};
use filter::{check, Checked, NAGA};
use serde_json::Value;

const FILES: usize = 27;

fn good() -> Vec<(String, Checked)> {
    let files = all("good");
    assert_eq!(files.len(), FILES);
    let each = files.into_iter().map(|(name, text)| match check(&text) {
        Ok(checked) => (name, checked),
        Err(refusal) => panic!("{name}: {}", refusal.to_json()),
    });
    each.collect()
}

#[test]
fn the_trials_filters_count_the_reads_and_steps_the_trial_counted() {
    // `tools/proof/filter_spike/`'s own figures, its rows `W:`.
    let trial: [(&str, &[(u64, u64)]); 15] = [
        ("posterize", &[(1, 0)]),
        ("threshold", &[(1, 0)]),
        ("solarize", &[(1, 0)]),
        ("emboss", &[(3, 0)]),
        ("edges", &[(9, 0)]),
        ("glow", &[(1, 0), (21, 21), (21, 21), (2, 0)]),
        ("directional_blur", &[(33, 33)]),
        ("fisheye", &[(2, 0)]),
        ("mirror", &[(1, 0)]),
        ("chromatic_aberration", &[(3, 0)]),
        ("grain", &[(1, 0)]),
        ("scanlines", &[(1, 0)]),
        ("vhs", &[(9, 8), (3, 0)]),
        ("blur", &[(49, 49), (49, 49)]),
        ("copy", &[(1, 0)]),
    ];
    for (name, expected) in trial {
        let checked = accepted(&fixture(&format!("good/{name}")));
        let passes = checked.passes().iter();
        let found: Vec<_> = passes.map(|pass| (pass.reads, pass.steps)).collect();
        assert_eq!(found, expected, "{name}");
    }
}

#[test]
fn a_looped_filters_metal_bounds_its_loops_and_no_metal_is_long() {
    let mut looped = 0;
    for (name, checked) in good() {
        let loops = checked.passes().iter().any(|pass| pass.steps > 0);
        assert_eq!(checked.metal().contains("loop_bound"), loops, "{name}");
        looped += usize::from(loops);
        assert!(checked.metal().len() <= 65_536, "{name}");
    }
    assert_eq!(looped, 9);
}

fn keys(value: &Value) -> Vec<&str> {
    let object = value.as_object().unwrap();
    object.keys().map(String::as_str).collect()
}

#[test]
fn every_description_has_its_keys_in_order_and_its_offsets_ascending() {
    for (name, checked) in good() {
        let said: Value = serde_json::from_str(checked.describe()).unwrap();
        assert_eq!(
            keys(&said),
            [
                "format",
                "name",
                "author",
                "description",
                "settings",
                "settings_size",
                "vertex",
                "passes",
                "work",
                "bytes",
                "naga"
            ],
            "{name}"
        );
        assert_eq!(said["format"], 1, "{name}");
        assert_eq!(said["naga"], NAGA, "{name}");
        assert_eq!(said["work"], checked.work(), "{name}");
        let mut next = 0;
        for setting in said["settings"].as_array().unwrap() {
            assert_eq!(
                keys(setting),
                ["name", "label", "help", "type", "min", "max", "default", "options", "offset"],
                "{name}"
            );
            let offset = setting["offset"].as_u64().unwrap();
            assert!(offset >= next, "{name}: {setting}");
            next = offset + if setting["type"] == "color" { 16 } else { 4 };
        }
        assert!(said["settings_size"].as_u64().unwrap() >= next, "{name}");
        let passes = said["passes"].as_array().unwrap();
        assert_eq!(passes.len(), checked.passes().len(), "{name}");
        for (pass, cost) in passes.iter().zip(checked.passes()) {
            if pass.get("blur").is_some() {
                assert_eq!(keys(pass), ["blur", "reads", "work"], "{name}");
                assert_eq!(keys(&pass["blur"]), ["reach", "by", "angle"], "{name}");
            } else {
                assert_eq!(
                    keys(pass),
                    ["fn", "entry", "scale", "reads", "steps", "work"],
                    "{name}"
                );
                assert_eq!(pass["steps"], cost.steps, "{name}");
                let entry = format!("{}(", pass["entry"].as_str().unwrap());
                assert!(checked.metal().contains(&entry), "{name}: {entry}");
            }
            assert_eq!(pass["reads"], cost.reads, "{name}");
            assert_eq!(pass["work"], cost.work, "{name}");
        }
    }
}

#[test]
fn every_type_is_described_as_the_block_lists_it() {
    let checked = accepted(&fixture("good/every_type"));
    let said: Value = serde_json::from_str(checked.describe()).unwrap();
    let setting = |name: &str| {
        let mut all = said["settings"].as_array().unwrap().iter();
        all.find(|s| s["name"] == name).unwrap().clone()
    };
    let expected = [
        r#"{"name":"amount","label":"Amount","help":null,"type":"number","min":0.0,"max":1.0,"default":0.5,"options":null,"offset":0}"#,
        r#"{"name":"tilt","label":"Tilt","help":"The way the lines lean.","type":"angle","min":0.0,"max":360.0,"default":45.0,"options":null,"offset":4}"#,
        r#"{"name":"invert","label":"Invert","help":null,"type":"switch","min":null,"max":null,"default":false,"options":null,"offset":8}"#,
        r##"{"name":"mode","label":"Mode","help":null,"type":"choice","min":null,"max":null,"default":"Hard","options":["Soft","Hard","Off"],"offset":12}"##,
        r##"{"name":"tint","label":"Tint","help":null,"type":"color","min":null,"max":null,"default":"#ff8040","options":null,"offset":16}"##,
        r#"{"name":"width","label":"Width","help":null,"type":"number","min":1.0,"max":40.0,"default":8.0,"options":null,"offset":32}"#,
    ];
    for (name, expected) in ["amount", "tilt", "invert", "mode", "tint", "width"]
        .iter()
        .zip(expected)
    {
        assert_eq!(setting(name).to_string(), expected);
    }
    assert_eq!(said["settings_size"], 48);
}

#[test]
fn one_text_has_one_answer() {
    for (name, text) in all("good") {
        let (one, two) = (check(&text).unwrap(), check(&text).unwrap());
        assert_eq!(one.describe(), two.describe(), "{name}");
        assert_eq!(one.metal(), two.metal(), "{name}");
    }
}

#[test]
fn a_line_may_end_in_a_carriage_return_and_a_line_feed() {
    for name in ["vhs", "every_type"] {
        let text = fixture(&format!("good/{name}"));
        let plain = accepted(&text);
        let returned = accepted(&text.replace('\n', "\r\n"));
        assert_eq!(plain.passes(), returned.passes(), "{name}");
        assert_eq!(plain.work(), returned.work(), "{name}");
    }
}

#[test]
fn naga_is_the_version_the_lock_pins() {
    let pinned = include_str!("../Cargo.lock")
        .split_once("name = \"naga\"\nversion = \"")
        .and_then(|(_, rest)| rest.split_once('"'))
        .map(|(version, _)| version);
    assert_eq!(pinned, Some(NAGA));
}
