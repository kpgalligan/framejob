//! What a file's types and constants stand for, and the operators of a whole file: what naga writes
//! out or works out while it reads, before any other limit sees the file (spec §11 WF-9 (q)
//! to (t)).
//!
//! DANGER for a mutant: a row marked so was measured at about 1 GB, past it, or past 3 s with its
//! rule taken out, and running out of memory ends the process. Run such a mutant only in a process
//! that ends itself at 1 GB or 5 s. Every other row stayed under 110 MB and 0.2 s.

mod common;

use common::{accepted, body, file, one, refused};
use filter::{Stage, MAX_FILE_OPERATORS, MAX_TYPE_VALUES, MAX_VALUES};

const UNTYPED: &str = "an array's type is written with its length, as in array<f32, 4>";
const LENGTH: &str = "an array's length is a whole number, as in array<f32, 16>, or the name of a \
                      constant that is one, as in const TAPS = 16;";

/// `declared` on line 2 and its next, then a pass whose body is `code`.
fn with(declared: &str, code: &str) -> String {
    one(&format!(
        "{declared}\nfn p(uv: vec2f) -> vec4f {{\n{code}\nreturn vec4f(uv.x);\n}}\n"
    ))
}

#[track_caller]
fn limits(text: &str, line: u32, ends: &str) {
    let refusal = refused(text);
    assert_eq!(refusal.stage, Stage::Limits, "{}", refusal.sentence);
    assert_eq!(refusal.sentence, format!("line {line}: {ends}"));
    assert_eq!(refusal.line, Some(line));
}

#[track_caller]
fn too_large(text: &str, line: u32, count: &str) {
    let ends = format!("this type holds {count} values; at most 1,024; make it smaller");
    limits(text, line, &ends);
}

#[track_caller]
fn too_many(text: &str, line: u32, count: &str) {
    limits(
        text,
        line,
        &format!(
            "the filter's constants come to {count} values, each counted wherever it is used; at \
             most 150,000; put a large one in a let and read the let"
        ),
    );
}

/// `const a` of this many numbers.
fn table(length: usize) -> String {
    let numbers = vec!["1f"; length].join(",");
    format!("const a = array<f32, {length}>({numbers});")
}

/// `S0` of two numbers, and each struct two of the one before.
fn structs(last: usize) -> String {
    let each = (1..=last).map(|i| format!("struct S{i} {{ a: S{}, b: S{} }} ", i - 1, i - 1));
    format!(
        "struct S0 {{ a: f32, b: f32 }} {}",
        each.collect::<String>()
    )
}

#[test]
fn an_array_without_its_type_counts_what_is_in_it() {
    accepted(&with(
        "const a = array(1.0, 2.0); const b = array (vec2f(1f), vec2f(2f));",
        "let c = array(array(1.0), array(2.0)); var s = a[1] + b[i32(uv.x)].y; s += c[1][0];",
    ));
    // 998 each time it is written: its numbers, and the word `array`.
    let table = table(997).replace("<f32, 997>", "");
    accepted(&with(&table, &"_ = a[1];".repeat(149)));
    too_many(&with(&table, &"_ = a[1];".repeat(150)), 4, "150,698");
    // DANGER, both: each four times the one before, ten deep.
    let nest = (1..=10).map(|i| {
        let b = format!("b{}", i - 1);
        format!("const b{i} = array({b}, {b}, {b}, {b});")
    });
    let nest = format!(
        "const b0 = array(1., 1., 1., 1.); {}",
        nest.collect::<String>()
    );
    for text in [
        with(&nest, "let c = b10;"),
        with("", &format!("{nest}\nlet c = b10;")),
    ] {
        let said = refused(&text).sentence;
        assert!(said.contains("the filter's constants come to "), "{said}");
    }
}

#[test]
fn an_array_has_a_length_that_is_a_whole_number_or_names_one() {
    limits(&with("alias array = f32;", ""), 2, UNTYPED);
    for written in [
        "array<f32>",
        "array<f32, M>",
        "array<f32, UNKNOWN>",
        "array<f32, 2 + 2>",
        "array<f32, N + 1>",
        "array<f32, (4)>",
        "array<f32, 0x4>",
        "array<f32, -1>",
        "array<array<f32, M>, 4>",
        "ptr<function, array<f32, M>>",
    ] {
        let text = with(
            &format!("const N = 4; const M = N * 2;\nalias A = {written};"),
            "",
        );
        limits(&text, 3, LENGTH);
    }
    for declared in [
        "const TAPS = 9;",
        "const TAPS : u32 = 9u;",
        "const TAPS: i32=9 ;",
    ] {
        accepted(&with(
            declared,
            "const k = array<f32, TAPS>(1, 1, 1, 1, 1, 1, 1, 1, 1);\n\
             var s = 0f; for (var i = 0; i < 9; i++) { s += k[i]; }",
        ));
    }
    // It is held to the limit as a number is, and a name declared twice is its largest.
    too_large(
        &with("const N = 1025;\nalias A = array<f32, N>;", ""),
        3,
        "1,025",
    );
    // DANGER: not measured with its rule out; it is the size of one that took 1 GB.
    let twice = with("const N = 4;", "const N = 50000000; _ = array<f32, N>();");
    too_large(&twice, 4, "50,000,000");
    let other = with("const N = 4;", "const N = 2 * 2; var a: array<f32, N>;");
    limits(&other, 4, LENGTH);
    for written in [
        "array<f32, 4>",
        "array < f32 , 4 >",
        "array<f32, 4u>",
        "array<f32, 4i,>",
        "array<vec4<f32>, 4>",
        "array<array<f32, 2>, 4>",
    ] {
        accepted(&with(&format!("alias A = {written};"), "var a: A;"));
    }
}

#[test]
fn a_type_holds_at_most_its_values() {
    assert_eq!(MAX_TYPE_VALUES, 1_024);
    for (most, over, count) in [
        ("array<f32, 1024>", "array<f32, 1025>", "1,025"),
        ("array<vec4f, 256>", "array<vec4f, 257>", "1,028"),
        ("array<vec2<f32>, 512>", "array<vec2<f32>, 513>", "1,026"),
        ("array<mat4x4f, 64>", "array<mat4x4f, 65>", "1,040"),
        (
            "array<mat2x3<f32>, 170>",
            "array<mat2x3<f32>, 171>",
            "1,026",
        ),
        (
            "array<array<f32, 32>, 32>",
            "array<array<f32, 32>, 33>",
            "1,056",
        ),
    ] {
        let declared = |ty: &str| with(&format!("\nalias A = {ty};"), "");
        accepted(&declared(most));
        too_large(&declared(over), 3, count);
        too_large(&with("", &format!("var a: {over};")), 4, count);
    }
    // Through names, in any order, and a struct's members together.
    let named = |length: u32| {
        with(
            &format!(
                "struct B {{ a: A, @size(4096) b: array<C, {length}>, }}\nalias C = vec4f;\n\
                 struct A {{ a: array<C, 128> }}"
            ),
            "",
        )
    };
    accepted(&named(127));
    too_large(&named(128), 2, "1,025");
    accepted(&with(&structs(9), ""));
    // Each level of one is a value too: it is a level to walk.
    let deep = (1..=1_023).map(|i| format!("struct A{i} {{ a: A{} }}", i - 1));
    let deep = format!("struct A0 {{ a: f32 }}{}", deep.collect::<String>());
    too_large(&with(&deep, ""), 2, "1,025");
}

#[test]
fn an_empty_value_is_never_written_out_past_the_limit() {
    // DANGER, down to the two structs.
    for code in [
        "let a = array<f32, 50000000>() == array<f32, 50000000>();",
        "let a = array<f32, 50000000>() + array<f32, 50000000>();",
        "_ = all(array<f32, 50000000>());",
        "const a = array<f32, 50000000>() == array<f32, 50000000>();",
    ] {
        too_large(&with("", code), 4, "50,000,000");
    }
    for code in [
        "let a = S26() == S26();",
        "_ = S26(); _ = S26(); _ = S26();",
    ] {
        too_large(&with(&structs(26), code), 2, "2,048");
    }
    let most = "9".repeat(60_000);
    let text = with("", &format!("var a: array<f32, {most}>;"));
    too_large(&text, 4, "more than 1,000,000,000,000");
    // Inside that limit an empty value still counts at each place it is written.
    let text = with(&structs(7), &"_ = S7() + S7();\n".repeat(300));
    too_many(&text, 296, "153,600");
    let text = with("const a = array<f32, 1000>();", &"_ = a + a;".repeat(100));
    too_many(&text, 4, "202,603");
}

#[test]
fn constants_are_held_to_the_limit_to_the_last_value() {
    // The table counts 1,000 each time it is written: its numbers, and `array`, `f32` and its
    // length.
    assert_eq!(MAX_VALUES, 150_000);
    let uses = |count: usize| with(&table(997), &"_ = a[1];".repeat(count));
    accepted(&uses(149));
    too_many(&uses(150), 4, "151,000");
    // A let is read and not written out again.
    accepted(&with(
        &table(997),
        &format!("let b = a;\n{}", "_ = b[1];".repeat(500)),
    ));
}

#[test]
fn a_constant_counts_what_is_in_it() {
    let indexed = "_ = a[1];".repeat(600);
    too_many(&with(&table(1_000), &indexed), 4, "602,803");
    too_many(
        &with("", &format!("{}{indexed}", table(1_000))),
        4,
        "602,803",
    );
    let alias = table(1_000).replace("= array<f32, 1000>", "= T");
    let alias = format!("alias T = array<f32, 1000>;{alias}");
    too_many(&with(&alias, &indexed), 4, "601,601");
    // Structs of constants, each two of the one before.
    let each = (1..=9).map(|i| format!("const s{i} = S{i}(s{}, s{});", i - 1, i - 1));
    let nest = format!(
        "{}\nconst s0 = S0(1f, 1f);{}",
        structs(9),
        each.collect::<String>()
    );
    too_many(&with(&nest, &"_ = s9.a;".repeat(200)), 5, "417,552");
    // More elements than its type says: what is written is what counts.
    let more = format!(
        "{}\nconst b = array<array<f32, 997>, 1>({});",
        table(997),
        ["a"; 100].join(", ")
    );
    too_many(&with(&more, "_ = b[0][0];"), 3, "301,010");
    // A name naga reads and ASCII does not.
    for name in ["é", "aé", "éa"] {
        let text = with(&table(1_000), &indexed);
        let text = text.replace("const a ", &format!("const {name} "));
        let text = text.replace("_ = a[", &format!("_ = {name}["));
        too_many(&text, 4, "602,803");
    }
    // Abstract matrices, written out again as each takes its type.
    let ones = ["1."; 16].join(",");
    let arrays =
        (0..200).map(|i| format!("let c{i} = array<mat4x4f, 64>({});", ["m"; 64].join(",")));
    let text = with(
        &format!("const m = mat4x4({ones});"),
        &arrays.collect::<String>(),
    );
    too_many(&text, 4, "204,816");
}

#[test]
fn a_small_constant_is_used_freely() {
    // Each of these is worked out from the one before it twice; none holds more than it can.
    let each = (1..=100).map(|i| format!("const c{i} = (c{} + c{}) / 2.0;", i - 1, i - 1));
    let chain = format!("const c0 = 1.0;{}", each.collect::<String>());
    accepted(&with(&chain, "_ = c100;"));
    // A local constant made from the file's own of the same name.
    accepted(&with(
        "const s = 2.0;",
        "{ const t = s * 2.0; const s = t; _ = s; }",
    ));
    accepted(&with("const s = 2.0;", "{ const s = s * 2.0; _ = s; }"));
}

#[test]
fn a_member_named_as_its_constant_is_no_constant() {
    for code in [
        "const r = array<vec4f, 2>(vec4f(1f), vec4f(2f))[1].r; _ = r;",
        "const x = points[0].x; _ = x;",
        "const x = points[0] .\n x; _ = x;",
        "const d = Ray(vec3f(1f)).d; _ = d;",
    ] {
        let declared = "struct Ray { d: vec3f }\n\
                        const points = array<vec2f, 2>(vec2f(1f), vec2f(2f));";
        accepted(&with(declared, code));
    }
    accepted(&with(
        "struct Ray { d: vec3f }\nconst d = Ray(vec3f(1f)).d;",
        "_ = d;",
    ));
    // Nor does it count as the constant of its name; the constant itself still does.
    let declared = format!("struct K {{ a: f32 }}\n{}", table(1_000));
    let members = "_ = K(1f).a;".repeat(300);
    accepted(&with(&declared, &members));
    let code = format!("{members}{}", "_ = a[1];".repeat(150));
    let refusal = refused(&with(&declared, &code));
    let said = &refusal.sentence;
    assert!(said.contains("the filter's constants come to 15"), "{said}");
}

#[test]
fn a_constant_made_from_one_of_its_own_name_is_refused_by_name() {
    let of = |name: &str| format!("const {name} = array<f32, 2>(1f, 2f);");
    limits(
        &with(&of("s"), "\nconst s = s[0]; _ = s;"),
        5,
        "the constant s is made from a constant also named s; give one of them another name",
    );
    // Two functions' constants, each made from the file's own of the other's name.
    let declared = format!("{}{}\nfn q() {{ const a = b[0]; }}", of("a"), of("b"));
    limits(
        &with(&declared, "const b = a[0]; _ = b;"),
        3,
        "the constants a and b are made from constants of each other's names; give one of them \
         another name",
    );
    // A name of its own is the repair.
    accepted(&with(&of("s"), "const t = s[0]; _ = t;"));
}

#[test]
fn a_file_has_at_most_its_operators() {
    // `_ =` is one, and every `+` one more.
    let chains = |operators: usize| {
        let whole = "_ = 1f".to_owned() + &"+1f".repeat(199) + ";\n";
        let rest = operators - operators / 200 * 200;
        let last = "_ = 1f".to_owned() + &"+1f".repeat(rest - 1) + ";";
        body(&(whole.repeat(operators / 200) + &last))
    };
    let others = 3; // `->` and `uv.x`
    accepted(&chains(MAX_FILE_OPERATORS - others));
    limits(
        &chains(MAX_FILE_OPERATORS - others + 1),
        14,
        "the filter has 2,049 operators; at most 2,048; write a step that repeats as a loop or a \
         function",
    );
    // DANGER, both: matrices multiplied as the file is read, in time that grows with the square.
    let one = "1f,0f,0f,0f,0f,1f,0f,0f,0f,0f,1f,0f,0f,0f,0f,1f";
    let matrix = format!("const m = mat4x4<f32>({one});");
    let products = ("_ = m".to_owned() + &"*m".repeat(199) + ";").repeat(160);
    for text in [
        with(&matrix, &products),
        with("", &(matrix.clone() + &products)),
    ] {
        let refusal = refused(&text);
        assert_eq!(refusal.stage, Stage::Limits);
        let said = &refusal.sentence;
        assert!(said.contains(" operators; at most 2,048; "), "{said}");
    }
}

#[test]
fn a_pass_names_a_function_of_the_files_own() {
    for name in ["picture", "previous"] {
        common::says(
            &file("", &format!(r#"{{"fn": "{name}"}}"#), ""),
            Stage::Contract,
            &format!(
                "pass 1 names \"{name}\", which is not declared as fn {name}(uv: vec2f) -> vec4f"
            ),
        );
    }
}
