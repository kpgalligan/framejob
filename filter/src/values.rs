//! How many numbers a file's types and constants stand for, held before naga reads it. naga writes
//! a constant out again at every use of it inside a function, and an empty value (`T()`) number by
//! number before it looks at what is done with it; both end the process when the memory does, and
//! no limit after the parse sees either (spec §11 WF-9 (q) to (s)). Every count may come out too high for
//! a file and never too low, and a name declared twice counts as both.

use std::collections::{BTreeMap, BTreeSet};

use crate::refusal::{grouped, shown, Refusal, Stage};
use crate::types::{lengths, predeclared, Holds, Text, Word};
use crate::work::WORK_CEILING;

/// The numbers one type holds, through its arrays, structs and aliases.
pub const MAX_TYPE_VALUES: u64 = 1_024;
/// The numbers of every constant and every empty value, each time it is written.
pub const MAX_VALUES: u64 = 150_000;
/// A constant no array and no type of the file's goes into: a 4x4 matrix is the largest.
const SMALL: u64 = 16;

pub fn check(clean: &str) -> Result<(), Refusal> {
    let lengths = lengths(clean);
    let text = Text(clean, &lengths);
    let words = text.words()?;
    let types = text.types(&words)?;
    let (types, _) = resolve(&types, predeclared);
    let of_type = |name: &str| {
        types
            .get(name)
            .copied()
            .unwrap_or_else(|| predeclared(name))
    };
    let mut before = "";
    for word in &words {
        let held = match &word.array {
            Some(array) => array.count(of_type),
            None if matches!(before, "struct" | "alias") => of_type(word.text),
            None => 0,
        };
        if held > MAX_TYPE_VALUES {
            let sentence = format!(
                "this type holds {} values; at most {}; make it smaller",
                said(held),
                grouped(MAX_TYPE_VALUES)
            );
            return Err(Refusal::on_line(Stage::Limits, clean, word.at, &sentence));
        }
        before = word.text;
    }

    let emptied = |word: &Word| match &word.array {
        _ if !word.empty => 0,
        Some(array) => array.count(of_type),
        None => types.get(word.text).copied().unwrap_or(0),
    };
    let constants = constants(clean, &words, &types, emptied)?;
    let (mut total, mut passed) = (0_u64, None);
    for word in &words {
        let held = match word.member {
            true => 0,
            false => constants.get(word.text).copied().unwrap_or(0),
        };
        total = total.saturating_add(held).saturating_add(emptied(word));
        if total > MAX_VALUES && passed.is_none() {
            passed = Some(word.at);
        }
    }
    let Some(at) = passed else {
        return Ok(());
    };
    let sentence = format!(
        "the filter's constants come to {} values, each counted wherever it is used; at most {}; \
         put a large one in a let and read the let",
        said(total),
        grouped(MAX_VALUES)
    );
    Err(Refusal::on_line(Stage::Limits, clean, at, &sentence))
}

fn said(count: u64) -> String {
    if count >= WORK_CEILING {
        return format!("more than {}", grouped(WORK_CEILING));
    }
    grouped(count)
}

/// What each constant counts where it is written: what its initializer writes, and what the
/// constants in it count. Names are not told apart by scope, so one inside itself is refused.
fn constants<'a>(
    clean: &str,
    words: &[Word<'a>],
    types: &BTreeMap<&'a str, u64>,
    emptied: impl Fn(&Word) -> u64,
) -> Result<BTreeMap<&'a str, u64>, Refusal> {
    let mut all: BTreeMap<&str, Holds> = BTreeMap::new();
    // Where a constant is declared with the other's name in it.
    let mut places = BTreeMap::new();
    let mut large = Vec::new();
    for (index, declared) in words.iter().enumerate().skip(1) {
        if words[index - 1].text != "const" {
            continue;
        }
        // No initializer holds the word `const`, so no word is read for two constants.
        let inside = |word: &&Word| word.statement == declared.statement && word.text != "const";
        let constant = all.entry(declared.text).or_default();
        for word in words[index + 1..].iter().take_while(inside) {
            constant.own = constant.own.saturating_add(emptied(word));
            if !word.member {
                constant.names.push((1, word.text));
                places
                    .entry((declared.text, word.text))
                    .or_insert(declared.at);
            }
            if word.array.is_some() || types.contains_key(word.text) {
                large.push(declared.text);
            }
        }
    }
    // A constant with a large one in it is large.
    let mut inside: BTreeMap<&str, Vec<&str>> = BTreeMap::new();
    for (name, constant) in &all {
        for (_, part) in &constant.names {
            if all.contains_key(part) {
                inside.entry(*part).or_default().push(*name);
            }
        }
    }
    let mut found = BTreeSet::new();
    while let Some(name) = large.pop() {
        if found.insert(name) {
            large.extend(inside.get(name).into_iter().flatten());
        }
    }
    let (large, small): (BTreeMap<_, _>, BTreeMap<_, _>) =
        all.into_iter().partition(|(name, _)| found.contains(name));
    let leaf = |name: &str| match small.contains_key(name) {
        true => SMALL,
        false => predeclared(name),
    };
    let (mut counts, looped) = resolve(&large, leaf);
    if let Some((name, part)) = looped {
        let at = places.get(&(name, part)).copied().unwrap_or(0);
        let (one, other) = (shown(name), shown(part));
        let sentence = match name == part {
            true => format!("the constant {one} is made from a constant also named {one}"),
            false => format!(
                "the constants {one} and {other} are made from constants of each other's names"
            ),
        };
        let sentence = sentence + "; give one of them another name";
        return Err(Refusal::on_line(Stage::Limits, clean, at, &sentence));
    }
    counts.extend(small.keys().map(|name| (*name, SMALL)));
    Ok(counts)
}

/// What each of `all` counts, each worked out once, on a stack of its own. A name not among them
/// counts `leaf`. One inside itself counts 1 there, and the first such name is answered with the
/// name in it that leads back: for a type naga refuses that before it builds one.
fn resolve<'a>(
    all: &BTreeMap<&'a str, Holds<'a>>,
    leaf: impl Fn(&str) -> u64,
) -> (BTreeMap<&'a str, u64>, Option<(&'a str, &'a str)>) {
    let (mut counts, mut entered) = (BTreeMap::new(), BTreeSet::new());
    let mut looped = None;
    let mut stack: Vec<&'a str> = all.keys().copied().collect();
    while let Some(&name) = stack.last() {
        let Some(holds) = all.get(name).filter(|_| !counts.contains_key(name)) else {
            stack.pop();
            continue;
        };
        if entered.insert(name) {
            let parts = holds.names.iter().map(|(_, part)| *part);
            stack.extend(parts.filter(|part| all.contains_key(part) && !entered.contains(part)));
            continue;
        }
        // A part entered and not yet counted is being counted under this one.
        let mut parts = holds.names.iter().map(|(_, part)| *part);
        let back = parts.find(|part| all.contains_key(part) && !counts.contains_key(part));
        looped = looped.or(back.map(|part| (name, part)));
        let count = holds.count(|part| match counts.get(part) {
            Some(count) => *count,
            None if all.contains_key(part) => 1,
            None => leaf(part),
        });
        counts.insert(name, count);
        stack.pop();
    }
    (counts, looped)
}
