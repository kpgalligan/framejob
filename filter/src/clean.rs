//! The text handed to naga: the file with its block and every comment blanked, byte for byte, so
//! naga is never handed a comment and a place in this text is the file's own (spec §11 WF-9 (i)).
//!
//! naga ends a `//` comment at seven characters and nests `/* */`. A scan that read comments any
//! other way would let code past it that naga then reads, so nothing here follows naga's rule:
//! what is left holds no `//` and no `/*`, the only two ways into a comment, and a guard says so.

use crate::refusal::{Refusal, Stage};

/// What naga reads as the end of a line and a filter does not use, and the two marks it reads as
/// blank.
const BREAKS: [char; 5] = ['\u{b}', '\u{c}', '\u{85}', '\u{2028}', '\u{2029}'];
const MARKS: [char; 2] = ['\u{200e}', '\u{200f}'];

/// U+000A ends a line and U+000D stands only before it, anywhere in the file.
pub fn line_breaks(text: &str) -> Result<(), Refusal> {
    for (at, c) in text.char_indices() {
        let sentence = if BREAKS.contains(&c) {
            format!("a filter does not use the character U+{:04X}", u32::from(c))
        } else if c == '\r' && !text[at + 1..].starts_with('\n') {
            "a filter does not use a carriage return without a line feed after it".to_owned()
        } else {
            continue;
        };
        return Err(Refusal::on_line(Stage::Manifest, text, at, &sentence));
    }
    Ok(())
}

/// `text` opens with its block (`manifest::read` has read it).
pub fn clean(text: &str) -> Result<String, Refusal> {
    let bytes = text.as_bytes();
    let mut out = bytes.to_vec();
    let mut at = text.find("*/").map_or(bytes.len(), |end| end + 2);
    blank(&mut out[..at]);
    while at < bytes.len() {
        let rest = &bytes[at..];
        let length = if rest.starts_with(b"//") {
            rest.iter().position(|b| *b == b'\n').unwrap_or(rest.len())
        } else if rest.starts_with(b"/*") {
            comment(rest).ok_or_else(|| {
                Refusal::on_line(Stage::Parse, text, at, "this comment is never closed")
            })?
        } else if let Some(mark) = MARKS.iter().find(|m| starts_with(rest, **m)) {
            mark.len_utf8()
        } else {
            at += 1;
            continue;
        };
        blank(&mut out[at..at + length]);
        at += length;
    }
    let clean = String::from_utf8(out).unwrap_or_default();
    guard(text, &clean)?;
    Ok(clean)
}

fn blank(bytes: &mut [u8]) {
    for byte in bytes.iter_mut().filter(|b| **b != b'\n') {
        *byte = b' ';
    }
}

fn starts_with(bytes: &[u8], c: char) -> bool {
    bytes.starts_with(c.encode_utf8(&mut [0; 4]).as_bytes())
}

/// The bytes of the `/*` comment that `bytes` starts with, the comments inside it counted.
fn comment(bytes: &[u8]) -> Option<usize> {
    let (mut at, mut depth) = (2, 1_usize);
    while depth > 0 {
        let rest = bytes.get(at..).filter(|rest| !rest.is_empty())?;
        if rest.starts_with(b"*/") {
            (at, depth) = (at + 2, depth - 1);
        } else if rest.starts_with(b"/*") {
            (at, depth) = (at + 2, depth + 1);
        } else {
            at += 1;
        }
    }
    Some(at)
}

/// What the scan's bounds stand on, checked on every file and not assumed.
fn guard(text: &str, clean: &str) -> Result<(), Refusal> {
    let odd = |c: char| BREAKS.contains(&c) || MARKS.contains(&c);
    if clean.len() != text.len()
        || clean.contains("//")
        || clean.contains("/*")
        || clean.contains(odd)
    {
        return Err(Refusal::internal("its comments could not be left out"));
    }
    Ok(())
}
