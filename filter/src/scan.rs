//! The crate's own reading of the text before naga sees it. naga builds chains of operators and of
//! `else if` in loops no counter of its own sees and then lowers them by recursion, so a long one
//! overflows the stack, which ends the process (spec §11 WF-9 (h)). Every count here may come out
//! too high for a file and never too low. `values.rs` counts what the types and constants hold.

use crate::postlude::KEPT;
use crate::refusal::{grouped, shown, Refusal, Stage};

/// The operators of one statement: the text between two of `;` `{` `}`.
pub const MAX_OPERATORS: usize = 256;
/// The operators of the whole file. naga works a constant one out as it reads it, and looks through
/// everything it has written so far at each step, so its time grows with their square
/// (spec §11 WF-9 (t)).
pub const MAX_FILE_OPERATORS: usize = 2_048;
pub const MAX_BRACKETS: usize = 64;
pub const MAX_BLOCKS: usize = 32;
pub const MAX_ELSE: usize = 128;

const OPERATORS: &[u8] = b"+-*/%&|^!~<>=.[";
/// The words a declaration starts with; WGSL keeps all six, so there is no other way to write one.
const DECLARING: [&str; 6] = ["fn", "struct", "alias", "const", "override", "var"];

/// No word of the file's whole text, comments and block included, starts as the postlude's do.
pub fn reserved(text: &str) -> Result<(), Refusal> {
    let mut start = None;
    for (at, c) in text.char_indices().chain([(text.len(), ' ')]) {
        let part = c.is_alphanumeric() || c == '_';
        match start {
            None if part => start = Some(at),
            Some(from) if !part => {
                let word = &text[from..at];
                if word.starts_with("fj_") {
                    return Err(Refusal::new(
                        Stage::Contract,
                        format!(
                            "a filter names nothing that starts with fj_: {}",
                            shown(word)
                        ),
                    )
                    .at(text, from));
                }
                start = None;
            }
            _ => {}
        }
    }
    Ok(())
}

/// The file declares nothing under a name the postlude uses: naga looks a name up among the file's
/// declarations before the predeclared ones.
pub fn kept(clean: &str) -> Result<(), Refusal> {
    for (at, word) in words(clean) {
        if !DECLARING.contains(&word) {
            continue;
        }
        let mut name = blanks(clean, at + word.len());
        if word == "var" && clean[name..].starts_with('<') {
            let Some(end) = clean[name..].find('>') else {
                continue;
            };
            name = blanks(clean, name + end + 1);
        }
        let declared = &clean[name..];
        // A byte over 0x7F may go on with the name, and then it is another name.
        let end = declared
            .bytes()
            .position(|b| !(part(b) || b > 0x7f))
            .unwrap_or(declared.len());
        if KEPT.contains(&&declared[..end]) {
            let sentence = format!("a filter declares nothing named {}", &declared[..end]);
            return Err(Refusal::on_line(Stage::Contract, clean, name, &sentence));
        }
    }
    Ok(())
}

/// The five bounds, in order.
pub fn bounds(clean: &str) -> Result<(), Refusal> {
    operators(clean)?;
    depth(clean, b"([", b")]", MAX_BRACKETS, "brackets")?;
    depth(clean, b"{", b"}", MAX_BLOCKS, "blocks")?;
    let mut branches = words(clean).filter(|(_, word)| *word == "else");
    if let Some((at, _)) = branches.nth(MAX_ELSE) {
        let count = MAX_ELSE + 1 + branches.count();
        return Err(Refusal::new(
            Stage::Limits,
            format!(
                "a filter has at most {MAX_ELSE} else branches, not {}",
                grouped(count as u64)
            ),
        )
        .at(clean, at));
    }
    file_operators(clean)
}

/// naga reads a point before a digit as part of a number, never as a member's.
fn is_operator(bytes: &[u8], at: usize) -> bool {
    OPERATORS.contains(&bytes[at])
        && !(bytes[at] == b'.' && bytes.get(at + 1).is_some_and(u8::is_ascii_digit))
}

fn operators(clean: &str) -> Result<(), Refusal> {
    let bytes = clean.as_bytes();
    let (mut count, mut broken) = (0, None);
    for (at, byte) in bytes.iter().enumerate() {
        if matches!(byte, b';' | b'{' | b'}') {
            if broken.is_some() {
                break;
            }
            count = 0;
        } else if is_operator(bytes, at) {
            count += 1;
            if count == MAX_OPERATORS + 1 {
                broken = Some(at);
            }
        }
    }
    let Some(at) = broken else {
        return Ok(());
    };
    let sentence = format!(
        "this statement has {} operators; at most {MAX_OPERATORS}",
        grouped(count as u64)
    );
    Err(Refusal::on_line(Stage::Limits, clean, at, &sentence))
}

fn file_operators(clean: &str) -> Result<(), Refusal> {
    let bytes = clean.as_bytes();
    let mut operators = (0..bytes.len()).filter(|at| is_operator(bytes, *at));
    let Some(at) = operators.nth(MAX_FILE_OPERATORS) else {
        return Ok(());
    };
    let sentence = format!(
        "the filter has {} operators; at most {}; write a step that repeats as a loop or a function",
        grouped((MAX_FILE_OPERATORS + 1 + operators.count()) as u64),
        grouped(MAX_FILE_OPERATORS as u64)
    );
    Err(Refusal::on_line(Stage::Limits, clean, at, &sentence))
}

fn depth(clean: &str, opens: &[u8], closes: &[u8], most: usize, what: &str) -> Result<(), Refusal> {
    let mut depth = 0_usize;
    for (at, byte) in clean.bytes().enumerate() {
        if opens.contains(&byte) {
            depth += 1;
        } else if closes.contains(&byte) {
            depth = depth.saturating_sub(1);
        }
        if depth > most {
            let sentence = format!("{what} are nested {depth} deep; at most {most}");
            return Err(Refusal::on_line(Stage::Limits, clean, at, &sentence));
        }
    }
    Ok(())
}

fn part(byte: u8) -> bool {
    byte.is_ascii_alphanumeric() || byte == b'_'
}

pub fn blanks(clean: &str, from: usize) -> usize {
    let rest = clean.as_bytes()[from..].iter();
    from + rest
        .take_while(|b| matches!(b, b' ' | b'\t' | b'\r' | b'\n'))
        .count()
}

/// Every run of ASCII letters, digits and `_`, with its place.
fn words(clean: &str) -> impl Iterator<Item = (usize, &str)> {
    let bytes = clean.as_bytes();
    let mut at = 0;
    std::iter::from_fn(move || {
        at += bytes[at..].iter().position(|b| part(*b))?;
        let start = at;
        let length = bytes[at..].iter().position(|b| !part(*b));
        at = length.map_or(bytes.len(), |length| at + length);
        Some((start, &clean[start..at]))
    })
}
