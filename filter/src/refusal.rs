//! One refusal: the stage that gave it, its sentence and the place in the file it is about. The
//! sentences are shown to people and are load-bearing.

use serde_json::json;

/// The most characters of the file's own text a sentence repeats.
const SHOWN: usize = 64;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Stage {
    Manifest,
    Contract,
    Parse,
    Validate,
    Limits,
    Internal,
}

impl Stage {
    pub fn as_str(self) -> &'static str {
        match self {
            Stage::Manifest => "manifest",
            Stage::Contract => "contract",
            Stage::Parse => "parse",
            Stage::Validate => "validate",
            Stage::Limits => "limits",
            Stage::Internal => "internal",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Refusal {
    pub stage: Stage,
    pub sentence: String,
    /// Both count from 1, in the file's own text; the column in bytes.
    pub line: Option<u32>,
    pub column: Option<u32>,
}

impl Refusal {
    pub(crate) fn new(stage: Stage, sentence: impl Into<String>) -> Self {
        Refusal {
            stage,
            sentence: sentence.into(),
            line: None,
            column: None,
        }
    }

    /// The check's own failure, never the file's.
    pub(crate) fn internal(why: &str) -> Self {
        Refusal::new(
            Stage::Internal,
            format!("this filter could not be checked: {why}"),
        )
    }

    /// The refusal at a byte of the file, its sentence starting with the line.
    pub(crate) fn on_line(stage: Stage, text: &str, offset: usize, sentence: &str) -> Self {
        let (line, _) = place(text, offset);
        Refusal::new(stage, format!("line {line}: {sentence}")).at(text, offset)
    }

    pub(crate) fn at(mut self, text: &str, offset: usize) -> Self {
        let (line, column) = place(text, offset);
        self.line = Some(line);
        self.column = Some(column);
        self
    }

    pub fn to_json(&self) -> String {
        json!({
            "stage": self.stage.as_str(),
            "message": self.sentence,
            "line": self.line,
            "column": self.column,
        })
        .to_string()
    }
}

/// The line and the column of a byte, each from 1; a line ends at U+000A alone (spec §11 WF-8 (h)).
pub(crate) fn place(text: &str, offset: usize) -> (u32, u32) {
    let before = &text.as_bytes()[..offset.min(text.len())];
    let line = before.iter().filter(|b| **b == b'\n').count() + 1;
    let start = before
        .iter()
        .rposition(|b| *b == b'\n')
        .map_or(0, |n| n + 1);
    (line as u32, (before.len() - start + 1) as u32)
}

/// The file's own words in a sentence, cut short when they are long.
pub(crate) fn shown(text: &str) -> String {
    match text.char_indices().nth(SHOWN) {
        Some((end, _)) => format!("{}…", &text[..end]),
        None => text.to_owned(),
    }
}

pub(crate) fn grouped(n: u64) -> String {
    grouped_digits(&n.to_string())
}

/// A number as `{}` writes it, its whole part grouped.
pub(crate) fn grouped_number(value: f64) -> String {
    let text = value.to_string();
    let (sign, rest) = match text.strip_prefix('-') {
        Some(rest) => ("-", rest),
        None => ("", text.as_str()),
    };
    match rest.split_once('.') {
        Some((whole, part)) => format!("{sign}{}.{part}", grouped_digits(whole)),
        None => format!("{sign}{}", grouped_digits(rest)),
    }
}

fn grouped_digits(digits: &str) -> String {
    let mut out = String::new();
    for (i, digit) in digits.chars().enumerate() {
        if i > 0 && (digits.len() - i).is_multiple_of(3) {
            out.push(',');
        }
        out.push(digit);
    }
    out
}
