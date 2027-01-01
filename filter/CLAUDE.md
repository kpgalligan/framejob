# filter/CLAUDE.md — the written filters' checker's rules

Applies to everything under `filter/`, the crate that reads one `.fjfilter`
file and answers either the checked filter (its description as JSON and its
Metal) or one refusal. The decisions are spec §11 WF-8 (the file), WF-9 (the
check and its limits) and WF-11 (the crate) in
`designs/spec/11-decisions/written-filters.md`; the design is
`designs/filters-engine.md` §5 to §7. Build commands are the root
`CLAUDE.md`'s: `make test` and `make lint` run this crate after `graphic/`.

`core/src/ffi_filter.rs` is the one file that names the crate (`rc_filter_*`),
and `ReelFilter` in `app/Sources/ReelCore+Filters.swift` the one wrapper.
`tools/proof/filter_check_proof.py` runs every fixture through that wrapper
and holds the crate's mutants.

## Module map

- `lib.rs` — `#![forbid(unsafe_code)]`, module declarations and re-exports
  only. No implementation code.
- `refusal.rs` — `Stage`, `Refusal` and its JSON (`{stage, message, line,
  column}`, that order), `place` (a byte's line and column), `shown` (at most
  64 characters of a file's own words in a sentence) and `grouped`.
- `manifest.rs` — the block: its format first, its top-level keys, its
  passes and the blur step; the helpers that read a JSON key or refuse it.
- `settings.rs` — the five setting types and the `amount` rule.
- `clean.rs` — the line-break characters refused, and the text naga is
  handed: the block and every comment blanked byte for byte, with its guard.
- `scan.rs` — the crate's own reading of the text before naga: `fj_` names,
  the names of `KEPT`, operators in a statement and in the file, bracket and
  block depth, `else` branches.
- `types.rs` — still before naga: the text's words and the types they write, an
  array's length a whole number or a constant that is one.
- `values.rs` — counts from those: the numbers a type holds, and the numbers of
  every constant and empty value at each place it is written.
- `postlude.rs` — what is added after the file's text: BASE (`Frame`,
  `Settings`, the bindings, `picture`, `previous`, `pixel`, the vertex
  function), FULL (one fragment entry for each function pass), and `KEPT`.
- `check.rs` — the fixed order, the check's own thread, `Checked`, and the
  one place naga parses and validates.
- `names.rs` — what is refused by name on the parsed module, the statement
  and expression allow-lists, and `each_statement`, the walk on its own stack.
- `contract.rs` — no binding, no entry point, no call from the postlude into
  the file, and each pass's function of the one shape.
- `loops.rs` — a loop's fixed count, or none.
- `weight.rs` — the one table of weights: what one emitted expression counts, by
  its kind and by the numbers it works on (spec §11 WF-9 (x)).
- `work.rs` — the reads, steps and work of each pass, a large constant counted
  where the Metal makes it, the filter's work by area, the blur step's price,
  `MAX_WORK`.
- `memory.rs` — the bytes of its own a filter keeps at once.
- `msl.rs` — naga's Metal writer, into a sink that stops at
  `MAX_METAL_BYTES`.
- `describe.rs` — the description, its keys in a fixed order.

## Rules

- **The crate takes bytes and answers text** (G-2): no file system,
  environment, network or clock in `src/`. `rg 'std::(fs|env|net|time)'
  filter/src` must print nothing. `std::thread` is in `check.rs` alone, for
  the check's own stack. No panic hook is installed. Tests may read files.
- `#![forbid(unsafe_code)]` stays in `lib.rs`. Every `src/` file stays under
  400 lines.
- **The file is hostile.** A count, length or number read from the block or
  the module is held to its limit before it is used, and every count
  saturates. No recursion follows the file's nesting except under `scan.rs`'s
  bounds.
- **naga is handed one text, the clean one and the postlude, in one place**:
  `rg parse_str filter/src` prints one call. naga ends a `//` comment at seven
  characters and nests `/* */`; a scan that read comments in another way let a
  function past its bounds that overflowed the stack. So no comment reaches
  naga, and `clean.rs`'s guard checks on every file that the text holds no
  `//` and no `/*`. Nothing after `scan::reserved` reads the file's own text.
- **Neither a stack overflow nor the end of memory can be caught**, a panic
  can. `scan.rs`'s bounds of nesting and the 16 MiB thread are what stands between a file and the end
  of the process; `tests/nesting.rs` is the oracle. Each bound may count too
  many and never too few.
- **`values.rs` and the file's operators stand for what naga does inside
  `parse_str`**: it writes a constant out again at each use, an empty value
  number by number, and works a constant product out as it reads. The worst
  files tried take 62 MB, and 1.4 s; without them, hundreds of bytes take
  more than 1 GB. They answer the shapes tried and prove nothing about naga.
  Both read the text once, in time that grows with its length.
- **The order of the check is fixed**, and the first refusal answers. A
  failure of FULL or of the Metal writer is the crate's own (`internal`),
  never the file's.
- **Sentences are load-bearing** and shown to people: American spelling
  (spec §11 #526), a line number always the file's own, a place in the
  postlude with none. `tests/fixtures/refused/expect.json` holds them.
- **The postlude names no predeclared type or builtin function outside
  `KEPT`**, because naga reads a file's own declaration first; `KEPT` is what
  a format 1 file may not declare, so it never grows (spec §11 WF-8 (i)).
- **No file the check refuses is ever given to Metal**, by a test, a proof or
  a mutant. No test here compiles or draws a shader.
- `MAX_WORK` is one literal under its rule, 25 ms at 1,350 ns a unit of
  `weight.rs`, down to the thousand (spec §11 WF-9 (c), (o), (x)), and one test,
  `the_work_limit_is_25_ms_of_the_measured_unit`, holds it there; every other
  test reaches it through the constant. `BLUR_STEP_WORK` is pinned to
  `tests/fixtures/blur_step_reference.fjfilter`, so a change to a weight or to
  what `work.rs` counts moves it. The weights are a few classes, each measured,
  and never one a function: they catch runaways and do not model the card.
  `tools/proof/filter_timing.py --measure` is what confirms them and the limit
  (WF-9 (w)).
- No mutant switch in `src/`: a proof's mutants are edits of its text. None is
  of `clean.rs`, `scan.rs`, `types.rs` or `values.rs`, where one ends the test
  process or takes 1 GB.

## Tests

Black-box in `tests/`, through `filter::` only, and every claim is an exact
sentence, an exact number or two answers compared.

- `good.rs` — the accepted files of `tests/fixtures/good/` and their
  descriptions. The trial's keep `tools/proof/filter_spike/`'s WGSL byte for
  byte, and its reads and steps.
- `refused.rs` — every file of `tests/fixtures/refused/` against
  `expect.json`, where `{MAX_WORK}` stands for the limit.
- `format.rs` — the block, line ends, comments, `KEPT`.
- `limits.rs` — loops, work, bytes, the length of the Metal.
- `nesting.rs` — each bound met and passed, and functions hidden in comments.
- `values.rs` — arrays, types, constants and the file's operators. Its rows
  marked DANGER take 1 GB or 5 s when their rule is taken out: run such a
  mutant only in a process that ends itself there.
- `thread.rs` — the check's own thread.

## Dependencies, and why each

- `naga` `=31.0.1`, `default-features = false`, features `wgsl-in` and
  `msl-out`: WGSL parsed and validated, Metal written. Pinned exactly: an
  upgrade can move pictures, and it re-reads the facts of naga's lexer, its
  parser and its Metal writer that `clean.rs`, `scan.rs`, `types.rs`, `values.rs`,
  `names.rs`, `weight.rs` and `work.rs` stand on
  (spec §11 WF-8 (i), WF-9 (h), (i), (k), (m), (q) to (t), (x)), then `NAGA`.
- `serde_json` with `preserve_order`: the block, and the order of keys in the
  description and a refusal.
