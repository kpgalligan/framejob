//! Every file of `fixtures/refused/`, at its stage and in its sentence.

mod common;

use std::collections::BTreeSet;

use common::{all, fixtures, grouped};
use filter::{check, Stage, MAX_WORK};
use serde_json::Value;

#[test]
fn every_refused_file_is_refused_at_its_stage_in_its_sentence() {
    let expected = std::fs::read_to_string(fixtures().join("refused/expect.json")).unwrap();
    let expected: Value = serde_json::from_str(&expected).unwrap();
    let files = all("refused");
    let named: BTreeSet<_> = files.iter().map(|(name, _)| name.clone()).collect();
    let listed = expected.as_object().unwrap().keys().cloned().collect();
    assert_eq!(named, listed, "expect.json names every file");
    for (name, text) in files {
        let want = &expected[&name];
        let sentence = want["refusal"].as_str().unwrap();
        let sentence = sentence.replace("{MAX_WORK}", &grouped(MAX_WORK));
        let refusal = match check(&text) {
            Ok(checked) => panic!("{name}: accepted: {}", checked.describe()),
            Err(refusal) => refusal,
        };
        let said = &refusal.sentence;
        assert_eq!(refusal.stage.as_str(), want["stage"], "{name}: {said}");
        let nagas = matches!(refusal.stage, Stage::Parse | Stage::Validate);
        if nagas && sentence.ends_with(": ") {
            // The rest is naga's own.
            assert!(
                said.starts_with(&sentence) && said.len() > sentence.len(),
                "{name}: {said}"
            );
        } else {
            assert_eq!(*said, sentence, "{name}");
        }
    }
}

#[test]
fn a_refusal_as_json_has_its_keys_in_order() {
    let with_line = check(&std::fs::read(fixtures().join("refused/barrier.fjfilter")).unwrap());
    assert_eq!(
        with_line.unwrap_err().to_json(),
        r#"{"stage":"contract","message":"line 7: a filter does not use this statement","line":7,"column":5}"#
    );
    let without = check(&std::fs::read(fixtures().join("refused/format_two.fjfilter")).unwrap());
    assert_eq!(
        without.unwrap_err().to_json(),
        r#"{"stage":"manifest","message":"this file is filter format 2; this version of Frame Job reads format 1","line":null,"column":null}"#
    );
}
