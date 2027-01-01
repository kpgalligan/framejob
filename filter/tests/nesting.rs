//! The bounds of nesting the crate reads off the text before naga, whose parser and lowering recurse
//! past any counter of its own: a file at each is checked and written, one past it is refused, and
//! no file ends the process.

mod common;

use common::{accepted, body, file, one, says};
use filter::{Stage, MAX_BLOCKS, MAX_BRACKETS, MAX_BYTES, MAX_ELSE, MAX_OPERATORS};

/// A chain's file with this many links, for each way to chain operators in one statement. Each
/// statement's `=` is one operator more.
type Chain = (&'static str, fn(usize) -> String);

const CHAINS: [Chain; 5] = [
    ("unary", |n| {
        body(&format!("let b = {}true;", "!".repeat(n)))
    }),
    ("unary bits", |n| {
        body(&format!("let b = {}7;", "~".repeat(n)))
    }),
    ("binary", |n| {
        body(&format!("let y = uv;\nlet b = y{};", "+y".repeat(n)))
    }),
    ("swizzle", |n| {
        body(&format!("let b = uv{};", ".xy".repeat(n)))
    }),
    ("index", |n| {
        // A type to index into, one deeper for each link, up to what one is accepted with.
        let depth = n.min(MAX_OPERATORS);
        let mut code = "alias A0 = f32;\n".to_owned();
        for i in 1..=depth {
            code += &format!("alias A{i} = array<A{}, 1>;\n", i - 1);
        }
        one(&format!(
            "{code}fn p(uv: vec2f) -> vec4f {{\nvar a: A{depth};\nlet b = a{};\nreturn vec4f(uv.x);\n}}\n",
            "[0]".repeat(n)
        ))
    }),
];

#[track_caller]
fn limits(text: &str, ends: &str) {
    let refusal = common::refused(text);
    assert_eq!(refusal.stage, Stage::Limits, "{}", refusal.sentence);
    let line = refusal.line.unwrap();
    assert_eq!(refusal.sentence, format!("line {line}: {ends}"));
}

/// A file of as many links as it holds.
fn filling(text: fn(usize) -> String, longest: usize) -> String {
    let mut links =
        (MAX_BYTES - text(longest).len()) / (text(longest + 1).len() - text(longest).len());
    links += longest;
    let filled = text(links);
    assert!(filled.len() <= MAX_BYTES && filled.len() > MAX_BYTES - 32);
    filled
}

#[test]
fn a_statement_of_the_most_operators_is_written_and_one_more_is_refused() {
    for (name, text) in CHAINS {
        let checked = accepted(&text(MAX_OPERATORS - 1));
        assert!(!checked.metal().is_empty(), "{name}");
        limits(
            &text(MAX_OPERATORS),
            "this statement has 257 operators; at most 256",
        );
    }
}

#[test]
fn a_whole_file_of_one_chain_is_refused() {
    for (name, text) in CHAINS {
        let refusal = common::refused(&filling(text, MAX_OPERATORS));
        assert_eq!(refusal.stage, Stage::Limits, "{name}");
        assert!(
            refusal.sentence.ends_with(" operators; at most 256"),
            "{name}"
        );
    }
}

fn brackets(n: usize) -> String {
    body(&format!("let b = {}uv.x{};", "(".repeat(n), ")".repeat(n)))
}

fn indexes(n: usize) -> String {
    body(&format!(
        "var a = array<i32, 2>(0, 0);\nlet b = {}0{};",
        "a[".repeat(n),
        "]".repeat(n)
    ))
}

fn calls(n: usize) -> String {
    body(&format!(
        "let b = {}uv.x{};",
        "abs(".repeat(n),
        ")".repeat(n)
    ))
}

#[test]
fn brackets_nest_to_their_bound() {
    for text in [brackets, indexes, calls] {
        assert!(!accepted(&text(MAX_BRACKETS)).metal().is_empty());
        limits(
            &text(MAX_BRACKETS + 1),
            "brackets are nested 65 deep; at most 64",
        );
    }
    limits(
        &body(&format!("let b = {};", "(".repeat(MAX_BYTES - 300))),
        "brackets are nested 65 deep; at most 64",
    );
}

/// A body whose own block is the first.
fn blocks(n: usize, open: &str) -> String {
    body(&format!("{}{}", open.repeat(n - 1), "}".repeat(n - 1)))
}

#[test]
fn blocks_nest_to_their_bound() {
    for open in [
        "{",
        "if uv.x > 0.0 {",
        "for (var i = 0; i < 1; i++) {",
        "if uv.x > 0.0 { } else {",
    ] {
        assert!(!accepted(&blocks(MAX_BLOCKS, open)).metal().is_empty());
        limits(
            &blocks(MAX_BLOCKS + 1, open),
            "blocks are nested 33 deep; at most 32",
        );
    }
    limits(
        &body(&"{".repeat(MAX_BYTES - 300)),
        "blocks are nested 33 deep; at most 32",
    );
}

fn branches(n: usize) -> String {
    body(&format!(
        "if uv.x > 1.0 {{ }}{}",
        "else if uv.x>1.{}".repeat(n)
    ))
}

#[test]
fn else_branches_are_counted_over_the_file() {
    assert!(!accepted(&branches(MAX_ELSE)).metal().is_empty());
    says(
        &branches(MAX_ELSE + 1),
        Stage::Limits,
        "a filter has at most 128 else branches, not 129",
    );
    let whole = filling(branches, MAX_ELSE);
    let count = common::grouped(whole.matches("else").count() as u64);
    says(
        &whole,
        Stage::Limits,
        &format!("a filter has at most 128 else branches, not {count}"),
    );
}

#[test]
fn every_bound_at_once_is_written() {
    let deepest = MAX_BLOCKS - 2;
    let chains = format!(
        "let a = {}true;\nlet b = uv{};\nlet c = uv{};\nlet d = {}uv.x{};",
        "!".repeat(MAX_OPERATORS - 1),
        "+uv".repeat(MAX_OPERATORS - 1),
        ".xy".repeat(MAX_OPERATORS - 1),
        "(".repeat(MAX_BRACKETS),
        ")".repeat(MAX_BRACKETS)
    );
    let text = body(&format!(
        "{}if uv.x > 1.0 {{ }}{} else {{\n{chains}\n}}{}",
        "if uv.x > 0.0 {".repeat(deepest),
        "else if uv.x>1.{}".repeat(MAX_ELSE - 1),
        "}".repeat(deepest)
    ));
    assert!(!accepted(&text).metal().is_empty());
}

#[test]
fn a_decimal_point_is_no_operator() {
    let numbers: Vec<_> = (0..300).map(|i| ["0.5", ".5", "1.5e3"][i % 3]).collect();
    accepted(&one(&format!(
        "const TABLE = array<f32, 300>({});\n\
         fn p(uv: vec2f) -> vec4f {{ return vec4f(TABLE[i32(uv.x)]); }}\n",
        numbers.join(", ")
    )));
}

/// A function no reading of this file's comments but naga's own would see.
fn hidden(operators: usize) -> String {
    format!(
        "fn hidden_p(x: bool) -> bool {{ return {}x; }}",
        "!".repeat(operators)
    )
}

const PLAIN: &str = "fn p(uv: vec2f) -> vec4f { return picture(uv); }\n";

#[test]
fn no_function_hides_behind_a_line_comment() {
    let line = |ends: &str| one(&format!("{PLAIN}// a comment{ends}{}\n", hidden(60_000)));
    for (ends, name) in [
        ("\u{b}", "the character U+000B"),
        ("\u{c}", "the character U+000C"),
        ("\r", "a carriage return without a line feed after it"),
        ("\u{85}", "the character U+0085"),
        ("\u{2028}", "the character U+2028"),
        ("\u{2029}", "the character U+2029"),
    ] {
        says(
            &line(ends),
            Stage::Manifest,
            &format!("line 3: a filter does not use {name}"),
        );
    }
    // On the next line it is code, and the scan reads it.
    limits(
        &line("\n"),
        "this statement has 60,000 operators; at most 256",
    );
    limits(
        &line("\r\n"),
        "this statement has 60,000 operators; at most 256",
    );
}

#[test]
fn no_function_hides_in_a_nested_comment() {
    // To naga a `/*` in the block's name is one comment deeper, and the `*/` below ends it.
    let text = one(&format!("// */ {}\n{PLAIN}", hidden(60_000)));
    let text = text.replacen(r#""name": "t""#, r#""name": "/*""#, 1);
    assert!(!accepted(&text).metal().contains("hidden_p"));
    let text = one(&format!("/* /* /* */ {} */ */\n{PLAIN}", hidden(60_000)));
    assert!(!accepted(&text).metal().contains("hidden_p"));
    // The control: the same function in the open is in the Metal.
    let text = one(&format!("{}\n{PLAIN}", hidden(200)));
    assert!(accepted(&text).metal().contains("hidden_p"));
    let passes = r#"{"fn": "p"}"#;
    assert!(accepted(&file("", passes, PLAIN))
        .metal()
        .contains("fj_pass_0"));
}
