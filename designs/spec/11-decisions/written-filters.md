# Spec §11 — decisions: Filters a person can write (#903, from 2026-12-31)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

The owner decided on 2026-12-31 that a person should be able to write their own filters, that a
trial comes before any engine, and leaned to WGSL as the language (`designs/features/filters.md`
D3–D6; #903). WF-1 is recorded before the trial's code and before its run. It decides no
product: the decision that would replace R5-1 for filters, the file's format, the engine and
the thirteen kinds (#904 to #916) wait for the trial's figures and the owner's word.

- **WF-1 — The written-filter trial's rule (#903), fixed before its run.**
  `tools/proof/filter_spike/` takes a filter as one text file (WGSL and a block naming its
  settings and passes), checks it and translates it to Metal with naga in a scratch crate, and
  draws it on a bench of its own into `rgba16Float`, beside a twin written by hand in Metal.
  `results.json` pins this entry (`tools/proof/spec_rule.py`). The verdict line reads
  `VERDICT language=… speed=… wgsl_cost=… safety=… hidden_region=… one_picture=…
  in_app=unmeasured assistant=unmeasured`. There is no overall word, and no word of the line
  fails the trial or chooses the fixed way of building filters over written ones: that choice is
  the owner's.
  - **`language`** is `wgsl-enough` iff all fourteen filters (#119's thirteen and a two-pass
    smooth `blur`) are accepted by the checker (W) and draw within 2/1023 of their Metal twins
    on every channel of every pixel, at their defaults, frame 12, seed 4242, 960×540 (K1).
    Otherwise it is `wgsl-short:<names>`.
  - **`speed`** is `fits` iff every filter at its defaults takes at most 2.00 ms and every stack
    of four (`point4`: posterize, solarize, scanlines, grain; `mixed4`: fisheye, chromatic
    aberration, grain, vhs; `heavy4`: blur, glow, directional blur, emboss) at most 8.00 ms of
    graphics-card time at 3840×2160. **Both lines are the owner's (2026-12-31).** Otherwise it
    is `over-the-line:<names>`, which is not a failed trial; the owner's words: "if it is worse,
    that doesn't mean failure. We'll discuss." It is `unmeasured` when the host gate H0 is shut:
    H0 wants AC power and the low-power key `pmset -g` prints (`powermode`, or `lowpowermode` on
    a Mac that prints that one) to be there and not 1. A figure is the median of three runs'
    medians, each 200 frames after 5, one command buffer a frame, `gpuEndTime − gpuStartTime`,
    every series taking its turn in each run.
  - **`wgsl_cost`** is `none` iff the median over the fourteen of (WGSL − twin) ÷ twin, at
    defaults, is at most 0.10, or every |WGSL − twin| is within C0, the difference between two
    interleaved series of the same `copy` filter. Otherwise it is that median to two places.
  - **`safety`** is `holds` iff every file under `refused/` is refused at its stage in its exact
    sentence, with nothing handed to Metal (R). Otherwise it is `leaks:<cases>`. The limits
    tried: a file of 65,536 bytes, 8 settings, 4 passes, loops that count from one constant to
    another by a constant step with a counter the body only reads, 64 texture reads and 1,024
    loop steps for one pixel of one pass. They are the trial's, not a product's.
  - **`hidden_region`** is `regions-first` iff no filter's picture depends on what a hidden
    region covers when the region is drawn before the filter (`regions_first`), and when it is
    drawn both before and after (`both`), while drawing it only after (`filter_first`) lets the
    covered pixels show for `fisheye` and `mirror`. Otherwise it is `open:<rows>`, for the owner.
    The test draws two pictures that differ only inside one rectangle, and there at every texel
    but each 32-pixel block's centre, the one texel the region's pixelate reads. For a W×H
    picture the rectangle starts at x = 32·⌊W/128⌋, y = 32·⌊H/128⌋ and is 32·⌊3W/512⌋ by
    32·⌊H/128⌋ (960×540: x 224–384, y 128–256; 3840×2160: x 960–1664, y 512–1024). It lies in
    the left half, which `mirror` keeps and reflects, and off the centre, within the reach of
    `fisheye`, so both filters carry its pixels out of it and the after-only count means
    something.
  - **`one_picture`** is `bench-agrees` iff `copy` returns its input byte for byte and every
    filter's picture of values below 0 and above 1 is finite (N1), two processes draw each
    filter to one SHA-256 (D1), and frame 12 drawn alone is frame 12 drawn after frames 0–11,
    with grain, scanlines and vhs changing between frames 12 and 13 and grain and vhs between
    two seeds (D2). Otherwise it is `differs:<rows>`.
  - **`in_app`** and **`assistant`** stay `unmeasured`: the real compositor, preview, exports
    and an HDR project, and a filter written by the Assistant or converted from GLSL by it, are
    later phases of the trial, the second waiting for a talk with the owner about its cost.
  - **The stall** is a run of its own, allowed ONCE by the owner (2026-12-31), with a line of its
    own (`STALL status=… seconds=… error=… recovered=…`): a record, never a verdict. A filter
    whose loop never ends, let past the checker by a mutant, is one 64×64 command buffer in a
    process of its own, waited on for at most 30 s, and only while the publish runner is idle
    and no other build or proof runs (Z0). A marker written before it starts spends the run; a
    second is the owner's to allow.

  Recorded and not judged: a half-size render against the full-size one, the 4K figure against
  sixteen times the 960×540 one, the milliseconds a filter takes to check, translate and compile,
  every filter with every setting at its maximum, and a region pass's cost beside `fisheye`. **Risk
  accepted:** the bench stands in for the compositor (a filter is its own passes over an
  `rgba16Float` texture, not a step inside a layer's pass). Every filter, twin and conversion was
  written by the agent that built the trial, which is weaker evidence than a person's or the
  Assistant's would be. A filter that is a function of its input alone counts 0 under
  `regions_first` and `both` by construction, so what that row measures is `filter_first`: that a
  filter which moves pixels does carry hidden ones out. The limits count loops and texture reads,
  not arithmetic: a short file whose functions each call the one before twice, sixty deep, is
  accepted and asks for 2^60 steps of work, and so is one with a very large local array. Both were
  found by hand, on the checker alone, while the trial was built; they are holes `safety=holds`
  does not speak for, and are reported with it. How written filters sit beside today's seven and
  the limit of four gets figures (one pass's floor, stacks of four), not a verdict.

- **WF-2 — The written-filter trial inside a copy of the app (#903), fixed before its run.**
  `tools/proof/filter_spike/filter_in_app.py` copies the tree, patches the COPY's compositor to
  draw WF-1's translated WGSL filters, builds it as the Debug app and drives it over MCP; the
  tree's `app/`, `core/` and `graphic/` are never edited. `results.json` pins WF-1 and this entry
  (`tools/proof/spec_rule.py`): the owner's two lines, the power gate H0, the three stacks and the
  sample rule are WF-1's. The line reads `IN_APP picture=… region=… speed=…`. There is no overall
  word, and no word of it fails the trial or chooses fixed filters over written ones: that choice
  is the owner's.
  - **What is compared** is the 64RGBAHalf buffer the compositor hands on, one SHA-256 a frame
    over its rows' pixels, logged for every frame it finishes, whatever asked for it: a **door**
    is `render_frame`, the paused preview at Preview Quality Full, Half and Quarter, and an export
    by every preset, two of them also at a smaller size (`hevc_10bit` at 480×270, `prores_4444` at
    240×135), and in an HLG project also the SDR version and PQ. Two projects, SDR and HLG,
    960×540 at 30 fps, hold a still per clip: no filter, `copy`, WF-1's fourteen, a filter that
    draws `frame.size` as a colour, WF-1's three stacks, and today's filters beside them.
  - **`picture`** is `one` iff every one of these rows holds in both projects: `copy` is the
    unfiltered clip byte for byte at every door that drew both (A1); each of the fourteen changes
    the picture (A2); `frame.size` is the canvas's at 960×540, 480×270 and 240×135, and fewer
    sizes than those three fail the row (A3); grain, scanlines and vhs change between frames 12
    and 13 (A4); three launches of the app draw each filter to one SHA-256 (P); and every frame a
    door drew has the SHA-256 of every other door's frame of the same clip, frame number, width,
    height and dynamic range (D). It is `differs:<rows>` when any of them fails. Otherwise, when
    nothing differed and a door drew a width, height and dynamic range at which no other door drew
    any of its frames, it is `unpaired:<rows>`: a door compared with nothing is said, never counted
    as agreeing.
  - **`region`** is `regions-first` iff the host's own region works (H0) and every `H:<filter>`
    counts 0; otherwise it is `open:<rows>`, for the owner. A pair of clips shows two pictures that
    differ only inside x 256–384, y 192–256, and there at every texel but the 4×4 round each
    64-pixel block's centre; the app's own `pixelate` region at amount 1 covers x 192–448,
    y 128–320. The two clips of a pair are drawn with one seed and one frame number (12, from each
    clip's own start), so the only thing that differs between them is what the region covers. H0 is
    the region alone at 0 differing pixels and `copy` with no region at more than 0; `H:<filter>`
    counts the differing pixels for the fourteen and `copy` with the region.
  - **`speed`** is `unmeasured` without two clean runs. It is `fits` iff every filter ADDS at most
    2.00 ms (M1) and every stack at most 8.00 ms (M4) of graphics-card time at 3840×2160; otherwise
    it is `over-the-line:<names>`. A series is one clip of an SDR project; a run is one `hevc_10bit`
    export of the whole project, its figure the median of the frame buffer's `gpuEndTime −
    gpuStartTime` over the clip's frames 5…204; three runs, and the figure is the median of the
    clean ones; `added` is a figure less the unfiltered clip's. The host gate Q0 is H0 and no other
    build, proof, video job or publish run on the Mac, read before each run and after the last: a
    run it closes on is dropped, and shut before the first run nothing is timed. The lines are the
    owner's (2026-12-31); over a line is not a failed trial: "if it is worse, that doesn't mean
    failure. We'll discuss."
  - **Recorded, with no word:** the smaller draw of Preview Quality, and of a smaller export,
    against the full one averaged down (Q); today's filters beside four written ones, and the
    core's refusal of a fifth of today's (T1, T2); today's seven kinds under the region (`H:today`);
    the noise floor (M0), the cost of the route itself (`M:route`, `copy` less the unfiltered clip)
    and today's filters' timings.

  **Risk accepted.** The copy draws a written filter AFTER the layer's own pass, on the layer as
  placed on the canvas at the size being drawn, so `uv` spans the canvas and every trial clip fills
  it. A filter on the source before the layer's pass is not built, and WF-1's `filter_first` stands
  for it, so `H:<filter>` counts 0 by construction for a function of that picture, and what the
  rows add is that the app's own region and a written pass after it leak nothing. **The route's
  last draw clamps to 0…1** (the compositor's composite, PR-1): a written filter's values below 0
  and above 1 survive between its passes and through a stack and are cut where the result meets the
  canvas, while WF-1's bench kept them (N1); `grain` at its defaults passes 1 on white. Every door
  clamps alike, so `picture` does not see it; the copy's picture is therefore not the bench's
  wherever a filter overshoots. In an HLG project the working values are the HLG signal (HD-2),
  whose top is 1: the clamp cuts only what a filter pushes past the brightest value the project can
  hold, or under black, and none of the project's own highlights; whether a product keeps
  over-range values between a filter and the canvas is not answered here. What an encoder does to a
  frame after the compositor is not compared. The clips are stills, not footage. No shadow, motion
  blur, dissolve, matte, nest, 3D level, adjustment clip or linear-light canvas (where a filter
  would be handed linear values, against the contract) is tried. The timed frames are pumped by an
  export whose encoder shares the machine. It is a Debug build, one Mac, and filters written by the
  agent that built WF-1's trial.

- **WF-3 — The language of a written filter is WGSL (the owner, 2026-12-31, #903).** "Go with WGSL",
  said after WF-1's and WF-2's runs. It settles the language only. The file's format, the engine,
  how a filter is fitted into the compositor and the thirteen kinds (#904 to #916) still wait for
  the owner's word, and R5-1 is amended for filters by the decision that starts the engine. Owed
  first, on an idle Mac: where the in-app route's cost goes, a cheaper blur, WF-2's timings again
  and WF-1's one stall run. The Assistant's paid part is on hold.
