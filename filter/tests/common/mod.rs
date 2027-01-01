//! What the test files share: the fixtures, a filter file around some WGSL, and an answer read.
//! No graphics card: nothing here is handed to Metal.
#![allow(dead_code)]

use std::path::{Path, PathBuf};

use filter::{check, Checked, Refusal, Stage};

pub fn fixtures() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures")
}

/// Every `.fjfilter` of a fixture folder: its name and its bytes, in name order.
pub fn all(folder: &str) -> Vec<(String, Vec<u8>)> {
    let listed = std::fs::read_dir(fixtures().join(folder)).unwrap();
    let mut files: Vec<_> = listed
        .map(|entry| entry.unwrap().path())
        .filter(|path| path.extension().is_some_and(|e| e == "fjfilter"))
        .collect();
    files.sort();
    let name = |path: &Path| path.file_stem().unwrap().to_string_lossy().into_owned();
    files
        .iter()
        .map(|path| (name(path), std::fs::read(path).unwrap()))
        .collect()
}

pub fn fixture(path: &str) -> String {
    std::fs::read_to_string(fixtures().join(format!("{path}.fjfilter"))).unwrap()
}

/// A file whose block lists these settings and passes, on its first line, then `code`.
pub fn file(settings: &str, passes: &str, code: &str) -> String {
    format!(
        "/*filter {{\"format\": 1, \"name\": \"t\", \"author\": \"t\", \"settings\": [{settings}], \
         \"passes\": [{passes}]}} */\n{code}"
    )
}

/// A one-pass filter of `code`, whose pass is `fn p`.
pub fn one(code: &str) -> String {
    file("", r#"{"fn": "p"}"#, code)
}

/// A one-pass filter whose pass is `body` and a color.
pub fn body(body: &str) -> String {
    one(&format!(
        "fn p(uv: vec2f) -> vec4f {{\n{body}\nreturn vec4f(uv.x);\n}}\n"
    ))
}

#[track_caller]
pub fn accepted(text: &str) -> Checked {
    match check(text.as_bytes()) {
        Ok(checked) => checked,
        Err(refusal) => panic!("refused: {}", refusal.to_json()),
    }
}

#[track_caller]
pub fn refused(text: &str) -> Refusal {
    match check(text.as_bytes()) {
        Ok(checked) => panic!("accepted: {}", checked.describe()),
        Err(refusal) => refusal,
    }
}

/// Refused at this stage in exactly this sentence.
#[track_caller]
pub fn says(text: &str, stage: Stage, sentence: &str) -> Refusal {
    let refusal = refused(text);
    assert_eq!(
        (refusal.stage, refusal.sentence.as_str()),
        (stage, sentence)
    );
    refusal
}

pub fn grouped(n: u64) -> String {
    let digits = n.to_string();
    let first = (digits.len() - 1) % 3 + 1;
    let mut out = digits[..first].to_owned();
    for at in (first..digits.len()).step_by(3) {
        out += ",";
        out += &digits[at..at + 3];
    }
    out
}

/// The work the crate counts for a one-pass file, read out of the refusal when it is too much.
#[track_caller]
pub fn counted(text: &str) -> u64 {
    match check(text.as_bytes()) {
        Ok(checked) => checked.work(),
        Err(refusal) => {
            let said = refusal.sentence.as_str();
            let number = said
                .strip_prefix("pass 1 does up to ")
                .and_then(|rest| rest.split_once(' '));
            let (number, _) = number.unwrap_or_else(|| panic!("{said}"));
            number.replace(',', "").parse().unwrap()
        }
    }
}
