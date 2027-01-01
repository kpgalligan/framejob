//! The checker over every file of `filters/`, `converted/`, `cheaper/` and `refused/`, through the binary.
//! No graphics card: nothing here is handed to Metal.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

use serde_json::Value;

fn folder(name: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join(name)
}

fn files(name: &str) -> Vec<PathBuf> {
    let listed = std::fs::read_dir(folder(name))
        .unwrap()
        .map(|entry| entry.unwrap().path());
    let mut files: Vec<_> = listed
        .filter(|path| path.extension().is_some_and(|e| e == "fjfilter"))
        .collect();
    files.sort();
    files
}

fn stem(path: &Path) -> String {
    path.file_stem().unwrap().to_string_lossy().into_owned()
}

fn run(arguments: &[&str], mutant: &str) -> Output {
    Command::new(env!("CARGO_BIN_EXE_filter_spike"))
        .args(arguments)
        .env("FILTER_SPIKE_MUTANT", mutant)
        .output()
        .unwrap()
}

fn check(path: &Path) -> Value {
    let ran = run(&["check", path.to_str().unwrap()], "");
    assert!(
        ran.status.success(),
        "{}: {}",
        path.display(),
        String::from_utf8_lossy(&ran.stderr)
    );
    serde_json::from_slice(&ran.stdout).unwrap()
}

fn scratch(name: &str, text: &str) -> PathBuf {
    let folder = Path::new(env!("CARGO_TARGET_TMPDIR"));
    let path = folder.join(format!("{name}.fjfilter"));
    std::fs::write(&path, text).unwrap();
    path
}

/// A one-pass filter around `body`, checked.
fn loops(name: &str, body: &str) -> Value {
    let block =
        r#"/*filter {"name": "t", "author": "t", "settings": [], "passes": [{"fn": "f"}]} */"#;
    let code = format!(
        "{block}\nfn f(uv: vec2f) -> vec4f {{\n    var c = picture(uv);\n    {body}\n    return c;\n}}\n"
    );
    check(&scratch(name, &code))
}

#[test]
fn every_filter_and_conversion_is_accepted_within_the_limits() {
    let mut seen = 0;
    for path in files("filters").into_iter().chain(files("converted")) {
        let answer = check(&path);
        assert_eq!(answer["ok"], true, "{}: {answer}", path.display());
        for pass in answer["passes"].as_array().unwrap() {
            assert!(
                (1..=64).contains(&pass["reads"].as_u64().unwrap()),
                "{}",
                path.display()
            );
            assert!(
                pass["steps"].as_u64().unwrap() <= 1_024,
                "{}",
                path.display()
            );
        }
        seen += 1;
    }
    assert_eq!(seen, 18);
}

#[test]
fn every_cheaper_candidate_is_accepted_within_the_limits() {
    let mut seen = 0;
    for path in files("cheaper") {
        let answer = check(&path);
        assert_eq!(answer["ok"], true, "{}: {answer}", path.display());
        for pass in answer["passes"].as_array().unwrap() {
            assert!(
                (1..=64).contains(&pass["reads"].as_u64().unwrap()),
                "{answer}"
            );
            assert!(pass["steps"].as_u64().unwrap() <= 1_024, "{answer}");
        }
        seen += 1;
    }
    assert_eq!(seen, 5);
}

#[test]
fn unbounded_loops_leave_the_counter_out_and_refuse_what_they_refused() {
    let out = Path::new(env!("CARGO_TARGET_TMPDIR")).join("loops");
    let _ = std::fs::remove_dir_all(&out);
    let translate = |path: &Path, flag: Option<&str>| -> Value {
        let mut arguments = vec!["translate", path.to_str().unwrap(), "--out"];
        arguments.push(out.to_str().unwrap());
        arguments.extend(flag);
        let ran = run(&arguments, "");
        assert!(ran.status.success(), "{}", path.display());
        serde_json::from_slice(&ran.stdout).unwrap()
    };
    for name in ["glow", "directional_blur", "vhs", "blur"] {
        let path = folder("filters").join(format!("{name}.fjfilter"));
        for (flag, bounding) in [(None, true), (Some("--unbounded-loops"), false)] {
            let answer = translate(&path, flag);
            assert_eq!(answer["loop_bounding"], bounding, "{name}: {answer}");
            let metal = std::fs::read_to_string(answer["msl"].as_str().unwrap()).unwrap();
            assert_eq!(metal.contains("loop_bound"), bounding, "{name}");
        }
    }
    let endless = folder("refused").join("loop_forever.fjfilter");
    let answer = translate(&endless, Some("--unbounded-loops"));
    assert_eq!(answer["stage"], "limits", "{answer}");
    assert!(!out.join("loop_forever.metal").exists());
}

#[test]
fn every_refused_case_is_refused_at_its_stage_in_its_sentence() {
    let expected: Value =
        serde_json::from_str(&std::fs::read_to_string(folder("refused/expect.json")).unwrap())
            .unwrap();
    let expected = expected.as_object().unwrap();
    let cases = files("refused");
    let named: BTreeSet<_> = cases.iter().map(|path| stem(path)).collect();
    assert_eq!(
        named,
        expected.keys().cloned().collect(),
        "expect.json names every case"
    );
    for path in cases {
        let want = &expected[&stem(&path)];
        let got = check(&path);
        let (stage, sentence) = (
            want["stage"].as_str().unwrap(),
            want["refusal"].as_str().unwrap(),
        );
        let said = got["refusal"].as_str().unwrap_or_default();
        assert_eq!(got["ok"], false, "{}: {got}", path.display());
        assert_eq!(got["stage"], stage, "{}: {got}", path.display());
        if matches!(stage, "parse" | "validate") {
            assert!(
                said.starts_with(sentence) && said.len() > sentence.len(),
                "{got}"
            );
        } else {
            assert_eq!(said, sentence, "{}", path.display());
        }
    }
}

#[test]
fn a_loop_counts_from_one_constant_to_another_and_nothing_else() {
    let steps = |answer: &Value| answer["passes"][0]["steps"].as_u64();
    for (name, body, turns) in [
        ("up", "for (var i = 0; i < 8; i++) { c *= 0.9; }", 8),
        (
            "inclusive",
            "for (var i = -4; i <= 4; i += 3) { c *= 0.9; }",
            3,
        ),
        (
            "nested",
            "for (var i = 0; i < 32; i++) { for (var j = 0; j < 32; j++) { c *= 0.9; } }",
            1_024,
        ),
        (
            "twice",
            "for (var i = 0; i < 3; i++) { c *= 0.9; } for (var i = 0u; i < 4; i++) { c *= 0.9; }",
            7,
        ),
        (
            "break",
            "for (var i = 0; i < 8; i++) { if c.r > 1.0 { break; } c *= 0.9; }",
            8,
        ),
    ] {
        let answer = loops(name, body);
        assert_eq!(steps(&answer), Some(turns), "{name}: {answer}");
    }
    for (name, body) in [
        ("assigned", "for (var i = 0; i < 8; i++) { i -= 1; }"),
        (
            "pointer",
            "for (var i = 0; i < 8; i++) { let p = &i; *p = 0; }",
        ),
        (
            "wraps",
            "for (var i = 2147483640; i <= 2147483647; i++) { c *= 0.9; }",
        ),
        ("backwards", "for (var i = 0; i < 8; i -= 1) { c *= 0.9; }"),
        ("still", "for (var i = 0; i < 8; i += 0) { c *= 0.9; }"),
        (
            "stale",
            "var i = 0; let j = i; for (; j < 8; i++) { c *= 0.9; }",
        ),
        (
            "other",
            "for (var k = 0; k < 8; k++) { for (var i = 0; k < 8; i++) { c *= 0.9; } }",
        ),
        (
            "float",
            "for (var i = 0.0; i < 8.0; i += 1.0) { c *= 0.9; }",
        ),
        (
            "loop",
            "var i = 0; loop { if i < 8 {} else { break; } continuing { i += 1; } }",
        ),
    ] {
        let answer = loops(name, body);
        assert_eq!(answer["stage"], "limits", "{name}: {answer}");
    }
}

#[test]
fn a_refusal_names_a_line_of_the_file_and_never_one_of_the_postlude() {
    let block =
        r#"/*filter {"name": "t", "author": "t", "settings": [], "passes": [{"fn": "f"}]} */"#;
    let text = format!(
        "{block}\nfn picture(uv: vec2f) -> vec4f {{ return vec4f(0.0); }}\n\
         fn f(uv: vec2f) -> vec4f {{ return picture(uv); }}\n"
    );
    let answer = check(&scratch("own_picture", &text));
    assert_eq!(
        (&answer["stage"], &answer["line"]),
        (&"parse".into(), &2.into()),
        "{answer}"
    );
}

#[test]
fn each_mutant_lets_through_exactly_its_own_cases() {
    for (mutant, cases) in [
        (
            "loop-unchecked",
            &["counter_pointer", "loop_forever", "while_setting"][..],
        ),
        ("reads-uncounted", &["too_many_reads"]),
        ("binding-allowed", &["own_binding"]),
        ("reserved-allowed", &["own_texture_read"]),
    ] {
        let mut through = Vec::new();
        for path in files("refused") {
            let ran = run(&["check", path.to_str().unwrap()], mutant);
            if !String::from_utf8_lossy(&ran.stdout).contains("\"ok\":false") {
                through.push(stem(&path));
            }
        }
        assert_eq!(through, cases, "{mutant}");
    }
}

#[test]
fn a_file_that_cannot_be_read_is_exit_2() {
    assert_eq!(
        run(&["check", "/nowhere/at/all.fjfilter"], "")
            .status
            .code(),
        Some(2)
    );
}
