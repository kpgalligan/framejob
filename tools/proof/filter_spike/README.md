# The written-filter trial (#903, spec §11 WF-1)

Can a person write a filter as one small text file and have it drawn fast, safely and the same
everywhere? A filter here is WGSL with a block naming its settings and passes
([`CONTRACT.md`](CONTRACT.md) is what an author reads). A scratch Rust crate checks it and
translates it to Metal with naga; a bench of this folder's own draws it into a 16-bit float texture
beside a twin written by hand in Metal. WF-1 (`designs/spec/11-decisions/written-filters.md`) fixes
what each word of the verdict means. The answers are on #903. Nothing here is a product: the format,
the limits and the extension `.fjfilter` are the trial's.

## Running it

Once per tree, `make rust codecs` (the bench is built through `swift_build.py`, which wants both).

```sh
python3 tools/proof/filter_spike/filter_spike.py --check [--only K1,D1:grain]   # about 20 s; no timings
python3 tools/proof/filter_spike/filter_spike.py --measure                      # the recorded run: on AC, low power off
python3 tools/proof/filter_spike/filter_spike.py --selftest                     # the deciders; no graphics card
python3 tools/proof/filter_spike/filter_spike.py --mutant loop-unchecked        # exit 0 when killed
cd tools/proof/filter_spike && cargo test --release                             # the checker alone
```

`--measure` is the one command to run on another Mac. **`--stall` is not for an agent to repeat:**
the owner allowed one run (2026-12-31). It hands Metal a loop that never ends and writes
`work/filter_spike/stall/attempt.json` first; a second run is refused while that file is there, and
the file is the owner's to remove.

Exit 0 when the instruments worked, whatever the verdict says; 1 when one failed; 2 when
`--measure` found the host gate shut, or `--stall` found something else running or its run spent.

## The rows

| Row | What it asks |
|---|---|
| B0, B1, B2 | the crate, the bench, every filter's Metal and `Baseline.metal` compile |
| W | each filter is accepted; its texture reads and loop steps for one pixel of a pass |
| R | each file of `refused/` is refused at its stage in `expect.json`'s sentence, and no Metal is written |
| G | each filter converted from `glsl/` is accepted and changes the picture |
| K1 | WGSL and the twin agree within 2/1023 on every channel of every pixel |
| N1 | `copy` is its input byte for byte; values below 0 and above 1 come out finite |
| D1, D2 | two processes draw one picture; a frame does not depend on the frames before it; time and seed do change grain, scanlines (time) and vhs |
| H | the pixels that depend on what a hidden region covers, with the region drawn before the filter, after it, and both |
| Q1 | a half-size render against the full-size one, recorded |
| H0, C0 | with `--measure`: the power gate, and the noise floor (one filter timed twice) |
| P0, P1, P4 | a pass's floor, each filter (WGSL and twin, at defaults and at every maximum), four at once |
| X1, A1, T1 | the region pass's cost, 4K against 16 × 960×540, and what a filter costs before its first frame |
| Z0, Z1, Z2 | with `--stall`: nothing else is running, what Metal did, whether the card draws afterwards |

A timing is `gpuEndTime − gpuStartTime` of one command buffer a frame, frames drawn back to back: the
median of 200 after 5, and of three runs with every series in turn.

| Mutant | Rows |
|---|---|
| `loop-unchecked` | R:loop_forever, R:while_setting, R:counter_pointer |
| `reads-uncounted` · `binding-allowed` · `reserved-allowed` | R:too_many_reads · R:own_binding · R:own_texture_read |
| `time-clock` | D1:grain, D1:vhs (D1:scanlines printed, not judged: its roll repeats) |
| `speed-line-off` · `leak-ignored` | S2 · S4 |

## The files

`src/` the crate: `manifest.rs` the block, `postlude.rs` what is added after the file's text,
`check.rs` the steps in order, `limits.rs` the loop and read counts, `msl.rs` naga's Metal writer,
`main.rs` the commands (`check`, `translate --out`, `postlude`). `tests/cases.rs` runs it over every
file. `bench.swift` the bench; `Baseline.metal` the twins and the host's region pass. `filters/`
#119's thirteen, `blur` and `copy`; `refused/` eighteen files that each break one rule; `glsl/` three
samples written for the trial and `converted/` the same three as filters. `filter_spike.py` runs it all.

The bench's job is one JSON file: `mode` (`compile`, `render`, `time`, `stall`), `width`, `height`,
`clip_size`, `picture` (`detail`, `wide`, `region_a`, `region_b`), `route` (`none`, `regions_first`,
`filter_first`, `both`), `stack` (up to four of `msl`, `vertex`, `passes`, `settings`), `frame`,
`seed`, `frames` (how many to time; in `render`, how many to draw, ending at `frame`), `warmup`,
`runs`, `mutant`, `out`, and for a render `name` and `png`, and `host` (`Baseline.metal`, for a route).

Output, under `tools/proof/work/filter_spike/<check|measure|stall|mutant-NAME>/`: `results.json` (with
WF-1's hash, the host and every figure), `summary.md`, `pictures/<filter>.png`, `metal/`.

## What it does not measure

- The real compositor, the preview, `render_frame`, an export or an HDR project: `in_app` is a later
  phase. The bench draws a filter as passes of its own; the app may not.
- The Assistant writing a filter or converting GLSL: `assistant` is a later, paid phase. Every filter,
  twin and conversion here was written by the agent that built the trial.
- Arithmetic. The limits count loops and texture reads. A short file whose functions each call the one
  before twice, sixty deep, is accepted and asks for 2^60 steps, and so is one with an enormous local
  array. An engine needs a limit on both. Nothing here hands such a file to Metal.
- An `override` in a file, which naga's Metal writer cannot write: the crate exits 1
  with the writer's message in place of a refusal.
