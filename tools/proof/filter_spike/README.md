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

## Inside a copy of the app (WF-2)

`filter_in_app.py` copies the tree to `work/filter_in_app/tree/`, adds `app_patch/WrittenTrial.swift`
and two edits (`EDITS`) to the COPY's compositor, builds it with `make app-debug`, and drives it over
MCP. The tree's `app/`, `core/` and `graphic/` are never edited. The copy is reused while its stamp
matches (the tree's `app/`, `project.yml` and the patch) and the launcher's own freshness test passes;
otherwise it is made again. WF-2 fixes what each word of `IN_APP picture=… region=… speed=…` means.

```sh
python3 tools/proof/filter_spike/filter_in_app.py --selftest             # the deciders; no build, no app
python3 tools/proof/filter_spike/filter_in_app.py --build                # the patched copy
python3 tools/proof/filter_spike/filter_in_app.py --check [--only ROWS]  # every picture row, 960×540
python3 tools/proof/filter_spike/filter_in_app.py --measure              # the 4K timings, on a quiet Mac
python3 tools/proof/filter_spike/filter_in_app.py --mutant NAME          # exit 0 when killed
python3 tools/proof/filter_spike/filter_in_app.py --clean                # removes the copy
```

Needs `make rust codecs` once, as part 1 does. `--only` takes row names or prefixes (`A:sdr,P:sdr,H`).
Exit 0 when the instruments worked, whatever the line says; 1 when one failed; 2 when `--measure`
found the quiet gate Q0 shut (another build, proof, video job or publish run, or the power gate) or
had fewer than two clean runs. It launches the Debug app, on the Debug build's own defaults, and stops
only the instance it launched.

A **door** is one way to ask for a picture: `render_frame`, the paused preview at three Preview
Qualities (`-FrameJobPreviewQuality`, never the menu), each export preset, two presets again at a
smaller size, and in the HLG project the SDR version and PQ. What is compared is the 64RGBAHalf buffer
the compositor hands on, logged for every frame it finishes. An export asked for at a smaller size is
still composited at the canvas's size and scaled afterwards, so only the Half and Quarter previews draw
smaller, and no other door draws at their sizes.

| Row | What it asks |
|---|---|
| C0, C1, C2, C3 | the copy and its patch; its build; every filter translated; each instance listened, with no parity complaint and no job error |
| F0 | the pictures, and that `region_a` and `region_b` differ exactly where stated |
| A1 | `copy` is the unfiltered clip, byte for byte, at every door |
| A2 | each of the fourteen changes the picture |
| A3 | `frame.size` is the canvas's at three draw sizes |
| A4 | grain, scanlines and vhs change with time |
| P | three launches draw one picture |
| D | every frame a door drew is every other door's; UNPAIRED when no other door drew at that size and range |
| H0, H | the app's own region hides; the pixels of each filter that show what it hides; `H:today` recorded, and blind near the region's edge (below) |
| Q | the Half and Quarter previews against the full frame averaged down, recorded |
| T1, T2 | today's four filters beside four written ones; the core's refusal of a fifth of today's, recorded |
| Q0, M0, M1, M4, M:route, M:today | with `--measure`: the gate, the noise floor, and what each filter, stack, the route and today's filters add |

| Mutant | Rows |
|---|---|
| `time-clock` | P:sdr:grain, P:sdr:vhs (P:sdr:scanlines printed, not judged: its roll repeats) |
| `stack-ignored` · `size-of-draw` | A2:sdr, all fourteen · A3:sdr |
| `group-ignored` · `leak-ignored` · `speed-line-off` · `unpaired-held` | S2 · S4 · S3 · S7 |

The job is one JSON file named by `-FJWrittenTrialJob`: `log`, `raw_dir`, `raw_n`, `digest`,
`frame_ticks`, `clip_frames`, `mutant`, and `clips`, clip id → `start`, `seed` and `stack` (the entries
the bench's job takes). It is read again whenever it changes. The log is JSON lines: one `event: job` a
read, with its errors, and one line a frame: `seq`, `pid`, `key`, `ticks`, `clip`, `n`, `width`,
`height`, `arm`, `sha256`, `gpu_ms`, `raw`. Output is under `work/filter_in_app/<check|measure|mutant-NAME>/`:
`results.json` (with WF-1's and WF-2's hash), `summary.md`, `frames.jsonl`, the pictures and the instances' logs.

What the in-app part does not measure: footage (the clips are stills), what an encoder does to a frame
after the compositor, a clip that does not fill the canvas, and a layer with a shadow, motion blur, a
dissolve, a matte, a nest, a 3D level, an adjustment clip or a linear-light canvas. The copy draws a
filter after the layer's own pass and cuts its values at 0 and 1 where they meet the canvas, which the
bench does not. Nor can H see a leak near the region's edge: `region_a` and `region_b` differ only 64
pixels or more inside it, today's Blur reaches 24 and Sharpen 1.5, and Pixelate's 64-pixel blocks line up
with its edges. So an `H:today` count of 0 does not say today's filters leak nothing: today's Blur is known
to spread up to 24 pixels of hidden picture past the edge (`designs/features/spotlight-and-obscure.md`, L2).

## What it does not measure

- On the bench, the real compositor: a filter there is passes of its own over a texture. The in-app part
  above draws it in the app's compositor, with its own limits.
- The Assistant writing a filter or converting GLSL: `assistant` is a later, paid phase. Every filter,
  twin and conversion here was written by the agent that built the trial.
- Arithmetic. The limits count loops and texture reads. A short file whose functions each call the one
  before twice, sixty deep, is accepted and asks for 2^60 steps, and so is one with an enormous local
  array. An engine needs a limit on both. Nothing here hands such a file to Metal.
- An `override` in a file, which naga's Metal writer cannot write: the crate exits 1
  with the writer's message in place of a refusal.
