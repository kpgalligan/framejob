//! The file's format: the block, the five types, the blur step, where a line ends, and the names a
//! file may not declare.

mod common;

use common::{accepted, file, fixture, one, refused, says};
use filter::{check, Stage, KEPT, MAX_BYTES, MAX_HELP, MAX_NAME, MAX_OPTIONS, MAX_SETTINGS};
use serde_json::Value;

const P: &str = "fn p(uv: vec2f) -> vec4f { return picture(uv); }\n";
const PASS: &str = r#"{"fn": "p"}"#;

/// A file with one setting, `x`, of these further keys.
fn with(keys: &str) -> String {
    file(
        &format!(r#"{{"name": "x", "label": "X", {keys}}}"#),
        PASS,
        P,
    )
}

#[track_caller]
fn not_json(text: &str, why: &str) {
    let sentence = format!("the filter block is not JSON: {why}");
    says(text, Stage::Manifest, &sentence);
}

#[track_caller]
fn manifest(text: &str, sentence: &str) {
    says(text, Stage::Manifest, sentence);
}

/// A file whose block is this JSON.
fn block(json: &str) -> String {
    format!("/*filter {json} */\n{P}")
}

#[test]
fn the_blocks_own_keys_are_held_to_their_shapes() {
    let top = |from: &str, to: &str| {
        let whole =
            r#"{"format": 1, "name": "t", "author": "t", "settings": [], "passes": [{"fn": "p"}]}"#;
        assert!(whole.contains(from));
        block(&whole.replace(from, to))
    };
    accepted(&top(
        r#""name": "t""#,
        &format!(r#""name": "{}""#, "é".repeat(MAX_NAME)),
    ));
    accepted(&top(
        r#""author": "t""#,
        r#""author": "", "description": "d""#,
    ));
    not_json(&top(r#""format": 1, "#, ""), "missing \"format\"");
    not_json(
        &top(r#""format": 1"#, r#""format": "1""#),
        "\"format\" is not a whole number",
    );
    not_json(
        &top(r#""format": 1"#, r#""format": 1.5"#),
        "\"format\" is not a whole number",
    );
    manifest(
        &top(r#""format": 1"#, r#""later": 3, "format": 20"#),
        "this file is filter format 20; this version of Frame Job reads format 1",
    );
    not_json(
        &top(r#""format": 1"#, r#""format": 1, "icon": 1"#),
        "the block has no key \"icon\"",
    );
    not_json(&top(r#""name": "t", "#, ""), "missing \"name\"");
    not_json(&top(r#""name": "t""#, r#""name": """#), "\"name\" is empty");
    not_json(
        &top(
            r#""name": "t""#,
            &format!(r#""name": "{}""#, "é".repeat(MAX_NAME + 1)),
        ),
        "\"name\" is longer than 64 characters",
    );
    not_json(
        &top(
            r#""author": "t""#,
            &format!(r#""author": "{}""#, "a".repeat(MAX_NAME + 1)),
        ),
        "\"author\" is longer than 64 characters",
    );
    not_json(
        &top(
            r#""author": "t""#,
            &format!(
                r#""author": "t", "description": "{}""#,
                "a".repeat(MAX_HELP + 1)
            ),
        ),
        "\"description\" is longer than 256 characters",
    );
    not_json(
        &top(r#""settings": []"#, r#""settings": {}"#),
        "\"settings\" is not a list",
    );
    manifest(
        &top(r#"[{"fn": "p"}]"#, "[]"),
        "a filter has 1 to 4 passes, not 0",
    );
    not_json(&block("[]"), "it is not an object");
}

#[test]
fn the_files_bytes_are_text_of_a_known_length() {
    let mut text = one(P).into_bytes();
    text.resize(MAX_BYTES, b' ');
    assert!(check(&text).is_ok());
    text.push(b' ');
    let refusal = check(&text).unwrap_err();
    assert_eq!(refusal.sentence, "the file is 65,537 bytes; at most 65,536");
    let mut text = one(P).into_bytes();
    text.push(0xff);
    let refusal = check(&text).unwrap_err();
    assert_eq!(
        (refusal.stage, refusal.sentence.as_str()),
        (Stage::Manifest, "the file is not UTF-8 text")
    );
}

#[test]
fn the_most_settings_are_twelve() {
    let listed = |count: usize| {
        let each = (0..count).map(|i| {
            format!(r#"{{"name": "s{i}", "label": "S", "min": 0, "max": 1, "default": 0}}"#)
        });
        file(&each.collect::<Vec<_>>().join(", "), PASS, P)
    };
    accepted(&listed(MAX_SETTINGS));
    manifest(
        &listed(MAX_SETTINGS + 1),
        "a filter has at most 12 settings, not 13",
    );
}

#[test]
fn a_setting_has_a_name_and_a_label() {
    let named = |keys: &str| {
        file(
            &format!("{{{keys}, \"min\": 0, \"max\": 1, \"default\": 0}}"),
            PASS,
            P,
        )
    };
    accepted(&named(&format!(
        r#""name": "{}", "label": "L""#,
        "a".repeat(32)
    )));
    not_json(
        &named(&format!(r#""name": "{}", "label": "L""#, "a".repeat(33))),
        "\"name\" is longer than 32 characters",
    );
    not_json(
        &named(r#""name": "2x", "label": "L""#),
        "\"name\" is not a name: 2x",
    );
    not_json(&named(r#""name": "x""#), "missing \"label\"");
    not_json(&named(r#""name": "x", "label": """#), "\"label\" is empty");
    not_json(
        &named(&format!(
            r#""name": "x", "label": "L", "help": "{}""#,
            "h".repeat(MAX_HELP + 1)
        )),
        "\"help\" is longer than 256 characters",
    );
    not_json(
        &named(r#""name": "x", "label": "L", "step": 1"#),
        "a setting has no key \"step\"",
    );
    // What a sentence repeats of a file is cut short.
    not_json(
        &named(&format!(
            r#""name": "x", "label": "L", "{}": 1"#,
            "k".repeat(5_000)
        )),
        &format!("a setting has no key \"{}…\"", "k".repeat(64)),
    );
}

#[test]
fn a_number_and_an_angle_have_a_range() {
    accepted(&with(r#""min": -2, "max": 3.5, "default": 3.5"#));
    accepted(&with(
        r#""type": "number", "min": 1, "max": 1, "default": 1"#,
    ));
    not_json(&with(r#""max": 1, "default": 1"#), "missing \"min\"");
    not_json(
        &with(r#""min": 0, "max": 1e39, "default": 1"#),
        "\"max\" is not a number",
    );
    not_json(
        &with(r#""min": 0, "max": 1, "default": 1, "options": []"#),
        "a number setting has no key \"options\"",
    );
    accepted(&with(r#""type": "angle", "default": 360"#));
    accepted(&with(
        r#""type": "angle", "min": -90, "max": 90, "default": -90"#,
    ));
    manifest(
        &with(r#""type": "angle", "default": 361"#),
        "setting \"x\": default 361 is outside 0 to 360",
    );
}

#[test]
fn a_switch_a_choice_and_a_color_have_their_own_defaults() {
    accepted(&with(r#""type": "switch", "default": true"#));
    not_json(
        &with(r#""type": "switch", "default": 1"#),
        "a switch's \"default\" is not true or false",
    );
    not_json(
        &with(r#""type": "switch", "default": true, "min": 0"#),
        "a switch setting has no key \"min\"",
    );
    let options = |count: usize| {
        let each: Vec<_> = (0..count).map(|i| format!("\"o{i}\"")).collect();
        with(&format!(
            r#""type": "choice", "options": [{}], "default": "o0""#,
            each.join(", ")
        ))
    };
    accepted(&options(2));
    accepted(&options(MAX_OPTIONS));
    not_json(&options(1), "a choice has 2 to 16 options, not 1");
    not_json(
        &options(MAX_OPTIONS + 1),
        "a choice has 2 to 16 options, not 17",
    );
    not_json(
        &with(r#""type": "choice", "options": ["a", "a"], "default": "a""#),
        "option \"a\" is listed twice",
    );
    not_json(
        &with(r#""type": "choice", "options": ["a", ""], "default": "a""#),
        "an option is empty",
    );
    not_json(
        &with(r#""type": "choice", "options": ["a", 2], "default": "a""#),
        "an option is not a string",
    );
    not_json(
        &with(&format!(
            r#""type": "choice", "options": ["a", "{}"], "default": "a""#,
            "b".repeat(65)
        )),
        "an option is longer than 64 characters",
    );
    accepted(&with(r##""type": "color", "default": "#09afAF""##));
    accepted(&with(r##""type": "color", "default": "#09afAF80""##));
    for bad in ["#09afA", "09afAF", "#09afAF8", "#09afAG", "#é9afA"] {
        manifest(
            &with(&format!(r#""type": "color", "default": "{bad}""#)),
            &format!(
                "setting \"x\": default \"{bad}\" is not a color written #rrggbb or #rrggbbaa"
            ),
        );
    }
}

#[test]
fn amount_is_a_number_from_zero() {
    let amount = |keys: &str| {
        file(
            &format!(r#"{{"name": "amount", "label": "A", {keys}}}"#),
            PASS,
            P,
        )
    };
    accepted(&amount(r#""min": 0, "max": 8, "default": 1"#));
    for keys in [
        r#""min": 0.1, "max": 1, "default": 1"#,
        r#""min": -1, "max": 1, "default": 1"#,
        r#""type": "angle", "default": 1"#,
        r#""type": "switch", "default": true"#,
    ] {
        manifest(
            &amount(keys),
            "setting \"amount\" is a number from 0, since a filter is skipped at 0",
        );
    }
}

#[test]
fn a_blur_step_stands_anywhere_and_is_held_to_its_settings() {
    let settings = r#"{"name": "r", "label": "R", "min": 0, "max": 2, "default": 1},
        {"name": "a", "label": "A", "type": "angle", "default": 0}"#;
    let passes = |passes: &str| file(settings, passes, P);
    let step = r#"{"blur": {"reach": 120, "by": "r", "angle": "a"}}"#;
    for listed in [
        step.to_owned(),
        format!("{step}, {PASS}"),
        format!(r#"{{"fn": "p", "scale": 0.25}}, {step}"#),
        format!("{PASS}, {step}, {PASS}"),
    ] {
        let checked = accepted(&passes(&listed));
        let said: Value = serde_json::from_str(checked.describe()).unwrap();
        let steps = said["passes"].as_array().unwrap().iter();
        let steps: Vec<_> = steps.filter_map(|pass| pass.get("blur")).collect();
        assert_eq!(steps.len(), 1);
        assert_eq!(
            steps[0].to_string(),
            r#"{"reach":120.0,"by":"r","angle":"a"}"#
        );
    }
    manifest(
        &passes(r#"{"blur": {"reach": 120.5}}"#),
        "pass 1 blurs by 120.5 units; at most 120",
    );
    manifest(
        &passes(r#"{"blur": {"reach": -3000}}"#),
        "pass 1 blurs by -3,000 units; a reach is above 0",
    );
    manifest(
        &passes(r#"{"blur": {"reach": 1, "by": "a"}}"#),
        "pass 1 blurs by \"a\", which is not one of its number settings",
    );
    manifest(
        &passes(r#"{"blur": {"reach": 1, "angle": "b"}}"#),
        "pass 1 blurs along \"b\", which is not one of its angle settings",
    );
    not_json(&passes(r#"{"blur": {}}"#), "missing \"reach\"");
    not_json(&passes(r#"{"blur": 3}"#), "\"blur\" is not an object");
    not_json(
        &passes(r#"{"blur": {"reach": 1}, "scale": 1}"#),
        "a blur step has no key \"scale\"",
    );
    not_json(
        &passes(r#"{"blur": {"reach": 1, "width": 1}}"#),
        "a blur step has no key \"width\"",
    );
    not_json(
        &passes(r#"{"fn": "p", "scale": 2}"#),
        "a pass's scale is 1, 0.5 or 0.25, not 2",
    );
    manifest(
        &passes(r#"{"blur": {"reach": 1}}, {"fn": "p", "scale": 0.25}"#),
        "the last pass draws at full size, not 0.25",
    );
}

#[test]
fn a_refusal_names_a_line_of_the_file_and_never_one_of_the_postlude() {
    let refusal = refused(&one(
        "fn picture(uv: vec2f) -> vec4f { return vec4f(0.0); }\n\
         fn p(uv: vec2f) -> vec4f { return picture(uv); }\n",
    ));
    assert_eq!((refusal.stage, refusal.line), (Stage::Parse, Some(2)));
    // A setting whose name WGSL keeps: the field is the postlude's.
    let text = with(r#""min": 0, "max": 1, "default": 0"#).replace("\"x\"", "\"while\"");
    let refusal = refused(&text);
    assert_eq!((refusal.stage, refusal.line), (Stage::Parse, None));
}

#[test]
fn a_place_after_a_comment_is_the_files_own() {
    let refusal = refused(&one(
        "/* one\n   /* two */\n   three */ // four\nfn p(uv: vec2f) -> vec4f {\n    let a = 1.0\n    return vec4f(a);\n}\n",
    ));
    assert_eq!(
        (refusal.stage, refusal.line, refusal.column),
        (Stage::Parse, Some(7), Some(5))
    );
    assert!(refusal.sentence.starts_with("line 7, column 5: "));
    // A column counts bytes: the comment is 12 of them, and the two characters take 5.
    let line = "/* é→ */ let a = nothing;";
    let refusal = refused(&one(&format!(
        "fn p(uv: vec2f) -> vec4f {{\n{line}\nreturn vec4f(a);\n}}\n"
    )));
    let column = line.find("nothing").unwrap() as u32 + 1;
    assert_eq!((refusal.line, refusal.column), (Some(3), Some(column)));
    assert!(column as usize > line.chars().count() - "nothing;".len() + 1);
}

#[test]
fn a_comment_ends_where_wgsl_ends_it() {
    let refusal = says(
        &one(&format!("{P}\n/* a /* b */ c\n")),
        Stage::Parse,
        "line 4: this comment is never closed",
    );
    assert_eq!((refusal.line, refusal.column), (Some(4), Some(1)));
    // The block ends at its first `*/`, whatever it holds.
    let text = one(P).replacen(r#""name": "t""#, r#""name": "/*""#, 1);
    let said: Value = serde_json::from_str(accepted(&text).describe()).unwrap();
    assert_eq!(said["name"], "/*");
}

#[test]
fn a_line_ends_at_a_line_feed_alone() {
    for (character, name) in [
        ('\u{b}', "U+000B"),
        ('\u{c}', "U+000C"),
        ('\u{85}', "U+0085"),
        ('\u{2028}', "U+2028"),
        ('\u{2029}', "U+2029"),
    ] {
        let refusal = says(
            &one(&format!("// a{character}\n{P}")),
            Stage::Manifest,
            &format!("line 2: a filter does not use the character {name}"),
        );
        assert_eq!((refusal.line, refusal.column), (Some(2), Some(5)));
        // In the block too.
        let text = one(P).replacen(r#""name": "t""#, &format!("\"name\": \"{character}\""), 1);
        manifest(
            &text,
            &format!("line 1: a filter does not use the character {name}"),
        );
    }
    let alone = "a filter does not use a carriage return without a line feed after it";
    manifest(&one(&format!("\r{P}")), &format!("line 2: {alone}"));
    manifest(&one(&format!("{P}\r\r\n")), &format!("line 3: {alone}"));
    manifest(&one(&format!("{P}\r")), &format!("line 3: {alone}"));
}

#[test]
fn a_file_declares_nothing_the_postlude_names() {
    for name in KEPT {
        for declared in [
            format!("fn {name}(x: f32) -> f32 {{ return x; }}"),
            format!("struct {name} {{ x: f32 }}"),
            format!("alias {name} = f32;"),
            format!("const {name} = 1.0;"),
            format!("var<private> {name}: f32;"),
            format!("var < private > {name}: f32;"),
            format!("fn\t/* a */\n{name}(x: f32) -> f32 {{ return x; }}"),
            format!("override {name}: f32 = 1.0;"),
        ] {
            let line = 3 + declared.split(name).next().unwrap().matches('\n').count();
            let refusal = says(
                &one(&format!("{P}{declared}\n")),
                Stage::Contract,
                &format!("line {line}: a filter declares nothing named {name}"),
            );
            assert_eq!(refusal.line, Some(line as u32));
        }
    }
}

#[test]
fn the_numeric_builtins_are_an_authors_to_name() {
    accepted(&one(
        "const step = 0.5;\n\
         fn clamp(x: f32) -> f32 { return min(x, step); }\n\
         fn samplers(x: f32) -> f32 { return clamp(x); }\n\
         fn p(uv: vec2f) -> vec4f { return picture(uv) * samplers(uv.x); }\n",
    ));
}

#[test]
fn a_file_names_nothing_that_starts_as_the_postlude_does() {
    for code in ["// fj_sampler\n", "const fj_mine = 1;\n"] {
        let refusal = refused(&one(&format!("{code}{P}")));
        assert_eq!(refusal.stage, Stage::Contract);
        assert!(refusal
            .sentence
            .starts_with("a filter names nothing that starts with fj_: fj_"));
    }
}

#[test]
fn a_pass_reads_every_field_of_frame_and_pixel() {
    accepted(&one("fn p(uv: vec2f) -> vec4f {\n\
         let place = pixel(uv) + frame.size + frame.origin;\n\
         let all = frame.unit + frame.frame + frame.time + frame.seed + frame.white;\n\
         return previous(place) * all;\n}\n"));
    assert!(fixture("good/every_type").contains("frame.unit"));
}
