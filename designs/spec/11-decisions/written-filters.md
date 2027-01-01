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
  the owner's word, and R5-1 is amended for filters by the decision that starts the engine. WF-2's
  timings again and WF-1's one stall run were made on 2026-12-31, on a quieter Mac. WF-4's three
  recorded runs (where the in-app route's cost goes, what the hidden loop counter costs, a cheaper
  blur) were made that day too; the result is on #903. The Assistant's paid part is on hold.

- **WF-4 — The written-filter trial's speed follow-up (#903), fixed before its run.**
  `tools/proof/filter_spike/filter_speed.py` asks three questions WF-1's and WF-2's runs left open,
  one command each: what naga's hidden loop counter costs and whether the picture survives turning
  it off (`--loops`), what a cheaper Blur and Directional Blur cost and how far their pictures are
  from the present ones (`--cheaper`), and where the 2.568 ms goes that a filter which does nothing
  adds in the app, against 0.267 ms on the bench (`--where`). `results.json` pins WF-1, WF-2 and
  this entry. Each command prints one line. No line has an overall word, and no word fails the trial
  or chooses anything for the owner. Every threshold here is the trial's; the 2.00 ms and 8.00 ms
  lines are WF-1's, the owner's. All timings are at 3840×2160. The gate is WF-2's Q0, read before
  each of three runs and after the last: a run it closes on is dropped, and fewer than two clean
  runs make every word `unmeasured`. A word that reads badly is a result: no filter, threshold or
  decider is changed to move one.
  - **`LOOPS counter=all|part|none pictures=same|differ:<rows>`.** WF-1's sample rule. The series
    are `copy` twice (C0, their difference) and `glow`, `directional_blur`, `vhs` and `blur` three
    ways each: as translated today (bounded), translated with `--unbounded-loops`, and the Metal
    twin. For each filter gain = bounded − unbounded, and left = unbounded − twin. The words are
    tested in this order. `none` iff every gain is at most C0: a gain within C0 for every filter
    names nothing, whatever is left. Else `all` iff every left is at most the larger of C0 and
    0.05 × the twin. Else `part`; each filter's gain ÷ (bounded − twin) is recorded.
    `pictures` is `same` iff the bounded and the unbounded draw have one SHA-256 for each of the
    fifteen files of `filters/` and the five candidates below at 960×540 (frame 12, seed 4242,
    `detail`; at defaults and at every setting's maximum), and for the four timed filters at
    3840×2160 too. Recorded with it, why the counter may be turned off: it guards against an
    infinite loop, and the checker refuses every loop without a fixed count before anything is
    translated, so such a loop cannot reach Metal. That is an argument plus twenty filters' bytes,
    not a proof about Metal's compiler. The counter stays on wherever the flag is absent; turning it
    off for good is the engine's decision.
  - **`CHEAPER blur=fits:<names>|none directional_blur=fits:<names>|none heavy4=fits:<names>|none`.**
    WF-1's sample rule. Five candidates in WGSL, in today's file format, each with exactly the
    settings of the filter it stands for. `blur_paired`: the present blur's 49 weights read as the
    centre and twelve pairs a side, a pair being one read at its weight-mean place through the
    linear sampler. `blur_half` and `blur_quarter`: the same bell drawn at half and at quarter size
    with 25 and 13 reads a pass, enlarged, and mixed with the untouched picture by 6 × and 3 × the
    amount up to 1, so an amount of 0 changes nothing. `directional_blur_paired`: the present 33
    taps as 17 reads. `directional_blur_half`: those 17 reads at half size, mixed in by 8 × the
    amount up to 1. A candidate fits iff it takes at most 2.00 ms at its defaults. A `heavy4`
    variant is WF-1's stack with its two blurs replaced (`paired`: `blur_paired` and
    `directional_blur_paired`; `half`: `blur_half` and `directional_blur_half`; `quarter`:
    `blur_quarter` and `directional_blur_half`) and fits iff it takes at most 8.00 ms. Recorded,
    with no word: each candidate at every setting's maximum and with `--unbounded-loops`; its
    distance from the present filter (the largest and the mean difference over all four channels in
    units of 1/1023, and the share of pixels whose largest channel differs by more than 2/1023 and
    8/1023) at amounts 0, 0.125, 0.25, 0.5 and 1 at 960×540, for the directional ones also at angle
    30, and at defaults at 3840×2160; and for each a sheet a person can look at: the present picture,
    the candidate's, and their difference times 16. **Whether a picture is close enough is the
    owner's eye; no figure decides it.**
  - **`WHERE cost=<parts joined by +>|unexplained reproduced=<b11 ÷ A>
    passes_timed=yes|no|disturbed`.** In the app, WF-2's sample, but each run is TWO `hevc_10bit`
    exports of one project whose clips are `plain`, `copy`, `blur`, `copy_b`, `plain_b` in that
    order, a clip's frames 5…204: the first with no `passes` key in the job, the second with
    `"passes": true`, which puts a timestamp on every render pass; the job is rewritten between them
    while the app is idle. **Every figure a part is named on is taken with pass sampling OFF.** From
    the first export: A = `copy` − `plain`, and the floor N, the larger of |`copy` − `copy_b`| and
    |`plain` − `plain_b`|. On the bench, with no `passes` key, WF-1's sample and a route that
    imitates the copy's pass for pass, added = `copy` − `plain` in the same cell, four cells: b00
    back to back into a private texture, b01 back to back into a pixel buffer's surface, b10 paced
    at g into a private texture, b11 paced at g into a surface. From the second export only: g, the
    median step of `wall_ms` between `copy`'s frames (a pace handed to the bench, never a compared
    figure); A_s, its own `copy` − `plain`; `between`, the sum of `copy`'s gaps between passes;
    and `edges` = `copy`'s head and tail less `plain`'s, the head being the time from the buffer's
    start to its first pass and the tail from its last pass to the buffer's end.
    A part is named iff its figure is at least 0.25 × A AND above N: `passes` (b00: the extra passes
    themselves), `surface` (b01 − b00: drawing into a pixel buffer), `clock` (b10 − b00: the card
    between frames that come slowly), `switching` (`between`) and `window` (`edges`). It is
    `unexplained` alone when none is named, and `+unexplained` is added when b11 is under 0.75 × A.
    `switching` and `window` can be named only when `passes_timed=yes`: the device has counters at
    the stage boundaries (else `no`) AND |A_s − A| ≤ N (else `disturbed`). A `copy` frame carries
    four sampled passes to a `plain` frame's one, so sampling that moves A by more than the floor has
    changed the cost it was to split, and `between` and `edges` are then recorded with no word.
    Recorded, with no word: A_s − A, what sampling costs; what `blur` adds in the app and in each
    cell; b00 and b11 once more with `"passes": true`, each pass's own time there beside the same
    pass in the app; `kernel_ms`; and WF-1's one-pass `copy`.

  **Risk accepted.** The bench's route imitates the copy's: its layer pass is one read, not the app's
  layer shader; its sleep idles the card where an export keeps an encoder running; its surfaces come
  from a pool of its own and no encoder takes or returns one, so a cost tied to a buffer the encoder
  still holds reads as `unexplained`, never `surface`. g and the split by pass come from sampled
  exports. The candidates were written by the agent that built the trial. The ramp that mixes the
  enlarged picture in is one choice among several. One Mac.
