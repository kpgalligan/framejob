//! What a filter may cost: loops, reads, steps, work, bytes of its own, and the length of its
//! Metal. Every test but `the_work_limit_is_25_ms_of_the_measured_unit` reaches `MAX_WORK` through
//! the constant.

mod common;

use common::{accepted, body, counted, file, fixture, grouped, one, refused, says};
use filter::{Stage, BLUR_STEP_READS, BLUR_STEP_WORK, MAX_OWN_BYTES, MAX_WORK, READ_WORK};

fn steps(text: &str) -> u64 {
    accepted(text).passes()[0].steps
}

#[test]
fn a_loop_counts_from_one_constant_to_another_and_nothing_else() {
    for (code, turns) in [
        ("for (var i = 0; i < 8; i++) { c *= 0.9; }", 8),
        ("for (var i = -4; i <= 4; i += 3) { c *= 0.9; }", 3),
        (
            "for (var i = 0; i < 32; i++) { for (var j = 0; j < 32; j++) { c *= 0.9; } }",
            1_024,
        ),
        (
            "for (var i = 0; i < 3; i++) { c *= 0.9; } for (var i = 0u; i < 4; i++) { c *= 0.9; }",
            7,
        ),
        (
            "for (var i = 0; i < 8; i++) { if c > 1.0 { break; } c *= 0.9; }",
            8,
        ),
    ] {
        assert_eq!(
            steps(&body(&format!("var c = uv.x; {code}"))),
            turns,
            "{code}"
        );
    }
    for code in [
        "for (var i = 0; i < 8; i++) { i -= 1; }",
        "for (var i = 0; i < 8; i++) { let p = &i; *p = 0; }",
        "for (var i = 2147483640; i <= 2147483647; i++) { c *= 0.9; }",
        "for (var i = 0; i < 8; i -= 1) { c *= 0.9; }",
        "for (var i = 0; i < 8; i += 0) { c *= 0.9; }",
        "var i = 0; let j = i; for (; j < 8; i++) { c *= 0.9; }",
        "for (var k = 0; k < 8; k++) { for (var i = 0; k < 8; i++) { c *= 0.9; } }",
        "for (var i = 0.0; i < 8.0; i += 1.0) { c *= 0.9; }",
        "var i = 0; loop { if i < 8 {} else { break; } continuing { i += 1; } }",
    ] {
        says(
            &body(&format!("var c = uv.x;\n{code}")),
            Stage::Limits,
            "line 4: this loop has no fixed count; a loop counts from one constant to another by a \
             constant step",
        );
    }
}

#[test]
fn blanks_and_comments_do_not_change_a_loop() {
    let written = |start: &str| {
        let text = body(&format!(
            "var c = uv.x; {start} i = 0; i < 8; i++) {{ c *= 0.9; }}"
        ));
        let checked = accepted(&text);
        (checked.passes()[0], checked.work())
    };
    let plain = written("for (var");
    assert_eq!(plain.0.steps, 8);
    for start in [
        "for\u{200e}(var",
        "for\u{200f} (\u{200e}var",
        "for /* a /* b */ */ ( // c\n var",
        "for\n(\t\r\nvar",
    ] {
        assert_eq!(written(start), plain, "{start:?}");
    }
}

/// A pass of exactly `target` work: a loop for most of it, then stores of a constant, 1 each.
fn of_work(name: &str, target: u64) -> String {
    let turns = 200;
    let code = |each: u64, after: u64| {
        format!(
            "fn {name}(uv: vec2f) -> vec4f {{\nvar a = 0.0;\n\
             for (var i = 0; i < {turns}; i++) {{ {} }}\n{}\nreturn vec4f(a);\n}}\n",
            "a=1;".repeat(each as usize),
            "a=1;".repeat(after as usize)
        )
    };
    let whole = |code: &str| file("", &format!(r#"{{"fn": "{name}"}}"#), code);
    let rest = target - counted(&whole(&code(0, 0)));
    code(rest / turns, rest % turns)
}

#[test]
fn a_pass_is_held_to_the_work_limit_to_the_last_step() {
    for target in [MAX_WORK - 1, MAX_WORK] {
        assert_eq!(accepted(&one(&of_work("p", target))).work(), target);
    }
    says(
        &one(&of_work("p", MAX_WORK + 1)),
        Stage::Limits,
        &format!(
            "pass 1 does up to {} steps of work for one pixel; at most {}",
            grouped(MAX_WORK + 1),
            grouped(MAX_WORK)
        ),
    );
}

#[test]
fn the_passes_are_held_to_the_work_limit_together_and_by_area() {
    let (each, names) = (MAX_WORK / 4, ["a", "b", "c", "d"]);
    let code = |last: u64| {
        let works = [each, each, each, last];
        let each = names.iter().zip(works).map(|(n, work)| of_work(n, work));
        each.collect::<String>()
    };
    let passes = |scale: &str| {
        format!(r#"{{"fn": "a"{scale}}}, {{"fn": "b"}}, {{"fn": "c"}}, {{"fn": "d"}}"#)
    };
    let rest = MAX_WORK - 3 * each;
    assert_eq!(
        accepted(&file("", &passes(""), &code(rest))).work(),
        MAX_WORK
    );
    says(
        &file("", &passes(""), &code(rest + 1)),
        Stage::Limits,
        &format!(
            "the filter's passes do up to {} steps of work for one pixel together; at most {}",
            grouped(MAX_WORK + 1),
            grouped(MAX_WORK)
        ),
    );
    for (scale, share) in [("0.5", 4), ("0.25", 16)] {
        let checked = accepted(&file(
            "",
            &passes(&format!(r#", "scale": {scale}"#)),
            &code(rest + 1),
        ));
        assert_eq!(checked.passes()[0].work, each);
        assert_eq!(checked.work(), 2 * each + rest + 1 + each.div_ceil(share));
    }
}

#[test]
fn a_count_past_the_ceiling_says_more_than() {
    let sentence = format!(
        "pass 1 does more than 1,000,000,000,000 steps of work for one pixel; at most {}",
        grouped(MAX_WORK)
    );
    let text = fixture("refused/doubled_sixty_deep");
    says(&text, Stage::Limits, &sentence);
    // A small area makes no smaller number of it.
    let text = text.replace(
        r#"[{"fn": "main"}]"#,
        r#"[{"fn": "main", "scale": 0.25}, {"blur": {"reach": 1}}]"#,
    );
    assert!(text.contains("0.25"));
    says(&text, Stage::Limits, &sentence);
}

#[test]
fn a_blur_step_is_priced_as_the_two_passes_it_stands_for() {
    let reference = accepted(&fixture("blur_step_reference"));
    let sum = |of: fn(&filter::PassCost) -> u64| reference.passes().iter().map(of).sum::<u64>();
    assert_eq!(sum(|pass| pass.reads), BLUR_STEP_READS);
    assert_eq!(sum(|pass| pass.work), BLUR_STEP_WORK);
    let step = accepted(&file("", r#"{"blur": {"reach": 0.5}}"#, ""));
    assert_eq!(step.work(), BLUR_STEP_WORK);
    let cost = step.passes()[0];
    assert_eq!(
        (cost.reads, cost.steps, cost.work),
        (BLUR_STEP_READS, 0, BLUR_STEP_WORK)
    );
}

/// The one test that holds `MAX_WORK` to its rule: 25 ms at 1,350 ns a unit, down to the thousand,
/// with the heaviest of the trial's twenty files inside it two and a half times (spec §11 WF-9
/// (c), (o), (x)).
#[test]
fn the_work_limit_is_25_ms_of_the_measured_unit() {
    assert_eq!(MAX_WORK, 25_000_000 / 1_350 / 1_000 * 1_000);
    let twenty = [
        "blur",
        "chromatic_aberration",
        "copy",
        "directional_blur",
        "edges",
        "emboss",
        "fisheye",
        "glow",
        "grain",
        "mirror",
        "posterize",
        "scanlines",
        "solarize",
        "threshold",
        "vhs",
        "blur_half",
        "blur_paired",
        "blur_quarter",
        "directional_blur_half",
        "directional_blur_paired",
    ];
    let works = twenty.map(|name| accepted(&fixture(&format!("good/{name}"))).work());
    for (name, work) in twenty.iter().zip(works) {
        println!("{name}: {work}");
    }
    let heaviest = works.iter().max().unwrap();
    assert!(5 * heaviest <= 2 * MAX_WORK, "the heaviest is {heaviest}");
}

#[test]
fn a_large_value_counts_wherever_it_is_copied() {
    // The work of one more turn of a loop whose body is `each`, done often enough that the file is
    // refused by its work, whose sentence has the count, before its bytes are looked at.
    let often = MAX_WORK as usize / 100_000 + 1;
    let turn = |declared: &str, locals: &str, each: &str| {
        let of = |turns: u64| {
            counted(&one(&format!(
                "{declared}\nfn p(uv: vec2f) -> vec4f {{\nvar s = uv.x; {locals}\n\
                 for (var i = 0; i < {turns}; i++) {{ {} s += f32(i); }}\nreturn vec4f(s);\n}}\n",
                each.repeat(often)
            )))
        };
        let (fewer, all) = (of(1_023), of(1_024));
        let large = [declared, locals, each].concat().contains("500");
        assert!(!large || all > MAX_WORK, "{declared}{each}");
        all - fewer
    };
    // 2,000 bytes stored whole, a constant no expression under the loop makes; and an argument, a
    // result and a local of the function called. Each against 4 bytes, which count 1. Last, how many
    // times over the row counts its 2,000 bytes: the store, and the index into `x`; then the call.
    for (declared, locals, each, times) in [
        (
            "",
            "var x: array<f32, N>;",
            "x = array<f32, N>(); x[i & 1] = s;",
            2,
        ),
        (
            "fn take(a: array<f32, N>) -> f32 { return 1.0; }",
            "",
            "s += take(array<f32, N>());",
            1,
        ),
        (
            "fn give() -> array<f32, N> { return array<f32, N>(); }",
            "",
            "{ let r = give(); }",
            1,
        ),
        (
            "fn keep() -> f32 { var a: array<f32, N>; return 1.0; }",
            "",
            "s += keep();",
            1,
        ),
    ] {
        let of = |n: &str| {
            turn(
                &declared.replace('N', n),
                &locals.replace('N', n),
                &each.replace('N', n),
            )
        };
        let more = of("500") - of("1");
        // 2,000 bytes count 125, and 4 count 1.
        assert_eq!(more, times * 124 * often as u64, "{declared}{each}");
    }
}

/// The work of one more turn of a loop whose body is `each`.
fn turn(declared: &str, before: &str, each: &str) -> u64 {
    let of = |turns: u64| {
        counted(&one(&format!(
            "{declared}\nfn p(uv: vec2f) -> vec4f {{\nvar s = uv.x; {before}\n\
             for (var i = 0; i < {turns}; i++) {{ {each} }}\nreturn vec4f(s);\n}}\n"
        )))
    };
    of(3) - of(2)
}

#[test]
fn a_constant_counts_wherever_the_metal_makes_it() {
    // naga writes an empty value (Z) out at each use, and a table (V) no `let` holds and nothing
    // else reads. Each row: how many times one turn makes, or copies, its 960 bytes, and how many
    // indexes that are no constant it makes into them, each of which counts the whole array.
    for (declared, before, each, made, indexed) in [
        // Empty: read where it is written, through a `let`, a `const`, a struct and a function.
        ("", "", "s += Z[i];", 1, 1),
        ("", "let t = Z;", "s += t[i];", 1, 1),
        ("", "let t = Z; let u = t;", "s += u[i];", 1, 1),
        ("", "const t = Z;", "s += t[i];", 1, 1),
        ("", "", "let t = Z; s += t[i] + t[i + 1];", 2, 2),
        ("struct S { a: T }", "", "s += S().a[i];", 1, 1),
        (
            "fn g(i: i32) -> f32 { return Z[i]; }",
            "",
            "s += g(i);",
            1,
            1,
        ),
        // A table made outside the loop, and its Metal inside it.
        ("", "const t = V;", "s += t[i];", 1, 1),
        ("struct S { a: T }", "const t = S(V);", "s += t.a[i];", 1, 1),
        (
            "struct S { a: T } const m = S(V);",
            "const t = m.a;",
            "s += t[i];",
            1,
            1,
        ),
        // Its Metal has a name, made once outside: read twice, or held by a `let`.
        ("", "const t = V;", "s += t[i] + t[i + 1];", 0, 2),
        ("", "let t = V;", "s += t[i];", 0, 1),
        ("", "const t = V;", "let u = t; s += u[i];", 0, 1),
        // One of the file's own, a `constant` of the Metal's that is read by name; stored, a copy.
        ("const m = V;", "", "s += m[i];", 0, 1),
        ("const m = V;", "", "let t = m; s += t[i] + t[i + 1];", 0, 2),
        ("const m = V;", "var x: T;", "x = m; s += x[i];", 1, 1),
        // A call's argument and its result are copied by the call, and read by name after it.
        (
            "fn g(a: T, i: i32) -> f32 { return a[i] + a[i + 1]; }",
            "let t = V;",
            "s += g(t, i);",
            1,
            2,
        ),
        (
            "fn g() -> T { return Z; }",
            "",
            "let t = g(); s += t[i] + t[i + 1];",
            1,
            2,
        ),
    ] {
        let of = |length: usize| {
            let table = format!("T({})", vec!["1f"; length].join(","));
            let filled = |code: &str| code.replace('V', &table).replace('Z', "T()");
            let declared = format!("alias T = array<f32, {length}>; {}", filled(declared));
            turn(&declared, &filled(before), &filled(each))
        };
        // 60 for 960 bytes and 1 for 4, which is part of what reads it where naga makes it there. An
        // index counts 60 against 1 wherever its array is.
        let more = of(240) - of(1);
        assert!(
            ((made + indexed) * 59..=made * 60 + indexed * 59).contains(&more),
            "{declared} {before} {each}: {more}"
        );
    }
    // 3,600 bytes at each of a pass's 1,024 steps, whose work was once counted without them.
    let table = "var s = uv.x; for (var i = 0; i < 1024; i++) { s += array<f32, 900>()[i]; }";
    assert!(counted(&body(table)) > 1_024 * 225);
}

#[test]
fn a_constant_matrix_counts_wherever_the_metal_makes_it() {
    // A `mat4x4f` against a `mat2x2f`. Making it: 64 bytes count 4, and 16 are part of what reads
    // them. By a vector: 16 multiplications against 4, and 4 numbers against 2 in `W(s)`. Its
    // determinant: 2 for each of 16 numbers against 4.
    let (product, determinant) = (4 + 12 + 2, 4 + 2 * 12);
    for (before, each, more) in [
        ("", "s += (M() * W(s)).x;", product),
        ("", "s += (W(s) * M()).x;", product),
        ("const m = M(W(1f), R);", "s += (m * W(s)).x;", product),
        ("", "s += determinant(M());", determinant),
    ] {
        let of = |matrix: &str, vector: &str, rest: &str| {
            let filled = |code: &str| {
                let code = code.replace('R', rest).replace('M', matrix);
                code.replace('W', vector)
            };
            turn("", &filled(before), &filled(each))
        };
        let large = of("mat4x4f", "vec4f", "W(1f), W(1f), W(1f)");
        assert_eq!(large - of("mat2x2f", "vec2f", "W(1f)"), more, "{each}");
    }
}

#[test]
fn an_operation_counts_by_its_kind_and_its_components() {
    let before = "var v = vec4f(s);";
    let than = |each: &str, bare: &str| turn("", before, each) - turn("", before, bare);
    for (made, work) in [
        ("s * 1.5", 1),
        ("s / 1.5", 5),
        ("s % 1.5", 5),
        ("sqrt(s)", 4),
        ("exp(s)", 4),
        ("log(s)", 4),
        ("pow(s, 1.5)", 8),
        ("sin(s)", 20),
        ("atan2(s, 1.5)", 20),
        ("abs(s)", 2),
        ("mix(s, 1.5, 0.5)", 2),
        ("v.x", 0),
        // Two for each of the four numbers it takes, though it answers one.
        ("dot(v, v)", 8),
    ] {
        assert_eq!(than(&format!("s = {made};"), "s = s;"), work, "{made}");
    }
    for (made, work) in [
        ("v * 1.5", 4),
        ("v / v", 20),
        // naga writes the 1.5 out as a `vec4f` first, 4 more; it leaves the one of a product alone.
        ("v / 1.5", 24),
        ("sin(v)", 80),
        ("v.wzyx", 0),
        // The read, and the call of `picture`: itself, its argument, its result and its return.
        ("picture(uv)", READ_WORK + 4),
    ] {
        assert_eq!(than(&format!("v = {made};"), "v = v;"), work, "{made}");
    }
    // A product of two matrices counts its multiplications, and a sum its numbers.
    for (matrix, product, sum) in [("mat4x4f", 64, 16), ("mat2x2f", 8, 4)] {
        let of = |each: &str| turn("", &format!("var m = {matrix}();"), each);
        assert_eq!(of("m = m * m;") - of("m = m + m;"), product - sum);
    }
}

#[test]
fn a_dynamic_index_counts_the_array_it_reads() {
    for (before, each, more) in [
        ("", "v = a[i];", 99),
        ("", "a[i] = v;", 99),
        ("let b = a;", "v = b[i];", 99),
        ("", "v = a[3];", 0),
    ] {
        // 100 cells of 16 bytes against 1, and a constant index needs 4 to be inside.
        let of = |cells: u64| {
            let before = format!("var v = vec4f(s); var a: array<vec4f, {cells}>; {before}");
            turn("", &before, each)
        };
        let fewest = if more == 0 { 4 } else { 1 };
        assert_eq!(of(100) - of(fewest), more, "{before} {each}");
    }
}

#[test]
fn a_function_keeps_at_most_its_own_bytes() {
    // The local, the argument (8 bytes) and the result (4).
    let kept = |elements: u64| {
        one(&format!(
            "fn keep(uv: vec2f) -> f32 {{\nvar a: array<f32, {elements}>;\n\
             a[i32(uv.x)] = uv.y;\nreturn a[1];\n}}\n\
             fn p(uv: vec2f) -> vec4f {{ return vec4f(keep(uv)); }}\n"
        ))
    };
    let most = (MAX_OWN_BYTES - 12) / 4;
    let refusal = says(
        &kept(most + 1),
        Stage::Limits,
        "fn keep keeps 4,100 bytes of its own; at most 4,096",
    );
    assert_eq!(refusal.line, Some(2));
    // Alone it is inside, and the pass that calls it is over by what the pass itself keeps.
    let refusal = refused(&kept(most));
    assert_eq!(refusal.stage, Stage::Limits);
    let said = &refusal.sentence;
    assert!(said.starts_with("pass 1 keeps up to 4,"), "{said}");
    assert!(
        said.ends_with(" bytes of its own through its calls; at most 4,096"),
        "{said}"
    );
}

#[test]
fn a_pass_keeps_its_dearest_chain_of_calls_and_every_private_variable() {
    let bytes = |text: &str| {
        let said: serde_json::Value = serde_json::from_str(accepted(text).describe()).unwrap();
        said["bytes"].as_u64().unwrap()
    };
    let function = |name: &str, elements: u64, last: &str| {
        format!(
            "fn {name}(x: f32) -> f32 {{ var a: array<f32, {elements}>; a[i32(x)] = x; return {last}; }}\n"
        )
    };
    let pass = "fn p(uv: vec2f) -> vec4f { return vec4f(CALL); }\n";
    let bare = bytes(&one(&pass.replace("CALL", "uv.x")));
    // Each function: its array, its argument and its result. Of two calls, the dearer.
    let (small, large) = (
        function("small", 100, "a[1]"),
        function("large", 300, "a[1]"),
    );
    let both = pass.replace("CALL", "small(uv.x) + large(uv.x)");
    assert_eq!(bytes(&one(&format!("{small}{large}{both}"))), bare + 1_208);
    let outer = function("outer", 200, "small(x)");
    let chain = format!("{small}{outer}{}", pass.replace("CALL", "outer(uv.x)"));
    assert_eq!(bytes(&one(&chain)), bare + 808 + 408);
    let private = format!("var<private> kept: array<vec4f, 50>;\n{chain}");
    assert_eq!(bytes(&one(&private)), bare + 808 + 408 + 800);
    let private = private.replace("50>", "250>");
    says(
        &one(&private),
        Stage::Limits,
        &format!(
            "pass 1 keeps up to {} bytes of its own through its calls; at most 4,096",
            grouped(bare + 808 + 408 + 4_000)
        ),
    );
}

#[test]
fn an_empty_value_is_kept_at_each_of_its_uses() {
    // One `let` of 3,600 bytes, which the Metal makes again at each read of it.
    let text = body(
        "let t = array<f32, 900>(); let i = i32(uv.x); var s = t[i];\n\
         s = t[i] + t[i + 1] + t[i + 2];",
    );
    says(
        &text,
        Stage::Limits,
        "fn p keeps 14,428 bytes of its own; at most 4,096",
    );
    accepted(&text.replace("900", "200"));
}

#[test]
fn a_type_with_no_size_is_refused() {
    for declared in [
        "var<private> g: array<array<f32, 65535>, 65535>;",
        "fn q() -> f32 { var g: array<array<f32, 65535>, 65535>; return g[1][2]; }",
    ] {
        let refusal = refused(&one(&format!(
            "{declared}\nfn p(uv: vec2f) -> vec4f {{ return vec4f(uv.x); }}\n"
        )));
        assert_ne!(refusal.stage, Stage::Internal, "{}", refusal.sentence);
    }
}

#[test]
fn the_metal_is_held_to_its_length() {
    // naga hands every private variable a function reaches through every call to it.
    let globals = 600;
    let chain = 900;
    let mut code = String::new();
    for i in 0..globals {
        code += &format!("var<private> a{i}:bool;");
    }
    code += "\nfn g0(){";
    for i in 0..globals {
        code += &format!("a{i}=true;");
    }
    code += "}\n";
    for i in 1..=chain {
        code += &format!("fn g{i}(){{g{}();}}", i - 1);
    }
    code += &format!("\nfn p(uv: vec2f) -> vec4f {{ g{chain}(); return vec4f(uv.x); }}\n");
    says(
        &one(&code),
        Stage::Limits,
        "the filter is more than 1,048,576 bytes once written as Metal",
    );
}
