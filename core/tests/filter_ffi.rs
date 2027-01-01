//! The four `rc_filter_*` exports (spec §11 WF-11), black box through the
//! FFI: every accepted and every refused fixture of `filter/tests/fixtures/`
//! answered as the crate itself answers it, the two refusals written out
//! here, the NULL rules the header promises, and the three places a limit or
//! a version is written down compared. No graphics card: no Metal text is
//! compiled.

mod common;

use std::ffi::c_char;
use std::fs;
use std::path::{Path, PathBuf};
use std::ptr;

use common::take_string;
use framejob_core::ffi_filter::{
    rc_filter_compile, rc_filter_describe, rc_filter_free, rc_filter_metal, RcFilter,
};
use framejob_core::model_filter::{
    FILTER_MAX_OPTIONS, FILTER_MAX_SETTINGS, FILTER_SETTING_NAME_MAX, FILTER_TEXT_MAX,
};
use serde_json::Value;

const FIXTURES: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../filter/tests/fixtures");

/// Every `.fjfilter` of a fixture folder: its name and its bytes, in name order.
fn all(folder: &str) -> Vec<(String, Vec<u8>)> {
    let mut paths: Vec<PathBuf> = fs::read_dir(Path::new(FIXTURES).join(folder))
        .expect("a fixture folder")
        .map(|entry| entry.expect("a directory entry").path())
        .filter(|path| path.extension().is_some_and(|ext| ext == "fjfilter"))
        .collect();
    paths.sort();
    paths
        .iter()
        .map(|path| {
            let name = path.file_stem().expect("a name").to_string_lossy();
            (name.into_owned(), fs::read(path).expect("a fixture"))
        })
        .collect()
}

/// The handle, and the raw `diag_out` text or its absence.
fn compile(text: &[u8]) -> (*mut RcFilter, Option<String>) {
    let mut diag: *mut c_char = ptr::null_mut();
    let filter = unsafe { rc_filter_compile(text.as_ptr(), text.len(), &mut diag) };
    (filter, take_string(diag))
}

fn refused(name: &str) -> String {
    let text = fs::read(format!("{FIXTURES}/refused/{name}.fjfilter")).expect("a fixture");
    let (filter, said) = compile(&text);
    assert!(filter.is_null(), "{name}: accepted");
    said.expect("a refusal writes diag_out")
}

#[test]
fn every_accepted_file_answers_the_crates_own_two_texts() {
    let files = all("good");
    assert_eq!(files.len(), 27);
    for (name, text) in files {
        let (filter, said) = compile(&text);
        assert!(!filter.is_null(), "{name}: {said:?}");
        assert_eq!(said, None, "{name}: a success wrote diag_out");
        let checked = filter::check(&text).expect("the crate accepts it");
        let described = take_string(unsafe { rc_filter_describe(filter) });
        assert_eq!(described.as_deref(), Some(checked.describe()), "{name}");
        let metal = take_string(unsafe { rc_filter_metal(filter) });
        assert_eq!(metal.as_deref(), Some(checked.metal()), "{name}");
        unsafe { rc_filter_free(filter) };
    }
}

#[test]
fn every_refused_file_writes_the_crates_own_refusal() {
    let files = all("refused");
    assert_eq!(files.len(), 48);
    for (name, text) in files {
        let (filter, said) = compile(&text);
        assert!(filter.is_null(), "{name}: accepted");
        let refusal = filter::check(&text).expect_err("the crate refuses it");
        assert_eq!(said, Some(refusal.to_json()), "{name}");
    }
}

#[test]
fn a_refusal_crosses_as_one_object_with_its_keys_in_order() {
    assert_eq!(
        refused("barrier"),
        r#"{"stage":"contract","message":"line 7: a filter does not use this statement","line":7,"column":5}"#
    );
    assert_eq!(
        refused("format_two"),
        r#"{"stage":"manifest","message":"this file is filter format 2; this version of Frame Job reads format 1","line":null,"column":null}"#
    );
}

#[test]
fn null_is_the_empty_file_with_no_length_and_an_internal_refusal_with_one() {
    let null = |len: usize| {
        let mut diag: *mut c_char = ptr::null_mut();
        let filter = unsafe { rc_filter_compile(ptr::null(), len, &mut diag) };
        assert!(filter.is_null());
        take_string(diag).expect("a refusal writes diag_out")
    };
    let empty = filter::check(b"").expect_err("the crate refuses the empty file");
    assert_eq!(null(0), empty.to_json());
    assert_eq!(compile(b"").1, Some(empty.to_json()));
    assert_eq!(
        null(1),
        r#"{"stage":"internal","message":"this filter could not be checked: text is NULL","line":null,"column":null}"#
    );
    // No channel to answer through: still NULL, and nothing else.
    for len in [0, 1] {
        assert!(unsafe { rc_filter_compile(ptr::null(), len, ptr::null_mut()) }.is_null());
    }
    let bad = b"not a filter";
    assert!(unsafe { rc_filter_compile(bad.as_ptr(), bad.len(), ptr::null_mut()) }.is_null());
    unsafe {
        assert!(rc_filter_describe(ptr::null()).is_null());
        assert!(rc_filter_metal(ptr::null()).is_null());
        rc_filter_free(ptr::null_mut());
    }
}

#[test]
fn one_length_in_the_crate_and_the_header() {
    let header = include_str!("../include/framejob_core.h");
    let stated = header
        .lines()
        .find_map(|line| line.strip_prefix("#define RC_FILTER_MAX_BYTES "))
        .expect("the header has a `#define RC_FILTER_MAX_BYTES <n>` line");
    assert_eq!(stated.trim().parse::<usize>().ok(), Some(filter::MAX_BYTES));
}

#[test]
fn one_of_each_limit_in_the_crate_and_the_core() {
    // The model restates them, since none of its modules may name the crate (G-2).
    assert_eq!(FILTER_MAX_SETTINGS, filter::MAX_SETTINGS);
    assert_eq!(FILTER_MAX_OPTIONS, filter::MAX_OPTIONS);
    assert_eq!(FILTER_TEXT_MAX, filter::MAX_NAME);
    assert_eq!(FILTER_SETTING_NAME_MAX, filter::MAX_IDENTIFIER);
}

#[test]
fn the_cores_lock_pins_the_naga_the_description_names() {
    // The crate's own lock is not read when the core is built, so this is the version that ships.
    let pinned = include_str!("../Cargo.lock")
        .split_once("name = \"naga\"\nversion = \"")
        .and_then(|(_, rest)| rest.split_once('"'))
        .map(|(version, _)| version);
    assert_eq!(pinned, Some(filter::NAGA));
    let text = fs::read(format!("{FIXTURES}/good/copy.fjfilter")).expect("a fixture");
    let (filter, _) = compile(&text);
    let described = take_string(unsafe { rc_filter_describe(filter) }).expect("a description");
    unsafe { rc_filter_free(filter) };
    let described: Value = serde_json::from_str(&described).expect("JSON");
    assert_eq!(described["naga"], filter::NAGA);
}

#[test]
fn only_ffi_filter_names_the_filter_crate() {
    let root = Path::new(concat!(env!("CARGO_MANIFEST_DIR"), "/src"));
    // Every `.rs` file under `core/src`, module directories included.
    let mut files: Vec<PathBuf> = Vec::new();
    let mut pending = vec![root.to_path_buf()];
    while let Some(dir) = pending.pop() {
        for entry in fs::read_dir(&dir).expect("a source directory") {
            let path = entry.expect("an entry").path();
            if path.is_dir() {
                pending.push(path);
            } else if path.extension().is_some_and(|e| e == "rs") {
                files.push(path);
            }
        }
    }
    let mut naming: Vec<String> = Vec::new();
    for path in files {
        let text = fs::read_to_string(&path).expect("a source file");
        let names = text.lines().any(|line| {
            line.trim_start().starts_with("use filter")
                || line.match_indices("filter::").any(|(i, _)| {
                    // `.filter::<…>` is an iterator's.
                    i == 0
                        || !line.as_bytes()[i - 1].is_ascii_alphanumeric()
                            && !matches!(line.as_bytes()[i - 1], b'_' | b'.')
                })
        });
        if names {
            let relative = path.strip_prefix(root).expect("under core/src");
            naming.push(relative.to_string_lossy().into_owned());
        }
    }
    naming.sort();
    assert_eq!(naming, vec!["ffi_filter.rs".to_string()]);
}
