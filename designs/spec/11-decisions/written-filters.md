# Spec §11 — decisions: Filters a person can write (#903, from 2026-12-31)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

The owner decided on 2026-12-31 that a person should be able to write their own filters, that a
trial comes before any engine, and leaned to WGSL as the language (`designs/features/filters.md`
D3–D6; #903). WF-1 is recorded before the trial's code and before its run. It decides no
product: the decision that would replace R5-1 for filters, the file's format, the engine and
the thirteen kinds (#904 to #916) wait for the trial's figures and the owner's word. Those
decisions are WF-5 to WF-15, recorded after the trial, under "The engine" below.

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
  **Followed by WF-5 to WF-15** (2026-12-31): the file's format, the engine and how a filter is
  fitted in are decided there, and WF-5 amends R5-1. Building still waits for the owner's word.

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

## The engine (from 2026-12-31)

WF-5 to WF-15 record the engine's design, `designs/filters-engine.md` (cited below as "the
design"), before any of its code. **Of its phases only FE1, FE2, FE3a and FE3b are approved for building (the
owner, 2026-12-31 and 2027-01-01). FE3b is being built in three parts (WF-20): of the first, saving, how a filter is saved
in a project is built (WF-12 and WF-15 (a)'s refusal as WF-16 to WF-19 have them, in
[`written-filters-2.md`](written-filters-2.md)), and no written filter is drawn. The first three are built: FE1 and FE2 as WF-6, WF-7, and WF-5's (b) and (e) as they
bear on them; FE3a as WF-8, WF-9 (a) to (d) and (f) to (x), and WF-11 but its (c) and its pinned pictures. FE3a draws
nothing. The owner approved FE2's before-and-after pictures, the 50 % and 100 % ones on 2026-12-31 and those at 9 to 34 %
on 2027-01-01.** Until a phase lands, what Frame Job does today stands.

On 2026-12-31 the owner answered the design's six questions, "A for all". Each answer is marked
**The owner (Q1)** to **(Q6)** where it is recorded below, and is the owner's alone. Everything
else in these entries is a **default of the design**, chosen by the agent that wrote it, and may be
changed by the phase that builds it, in an amendment here. Two of the defaults were shown to the
owner, who did not object and did not choose them; they are still defaults (WF-10 (d), WF-12 (b)).
A figure marked "worked out" comes from reading the shader and was never run.

- **WF-5 — Three pieces draw filters, each only for a clip that needs it: HIDE, BLUR and PREPARE;
  a written filter works on the clip's own finished picture before the clip is placed.** Amends
  R5-1 for filters. All of it is the design's default (§1, §2 there); that a person can write a
  filter at all is the owner's (#903, `designs/features/filters.md` D4).
  - (a) HIDE is a copy of the clip's source with its hidden regions already hidden (WF-6). BLUR is
    a blurred copy, full size for a slight Blur and half size above (WF-7). Both keep the source's layout and are read by the layer pass
    at the coordinates it uses today. PREPARE is the layer pass drawn flat at the clip's own size,
    for a clip with a written filter only; the filters run on it in turn, and the layer pass then
    places the result on the canvas.
  - (b) A clip with none of them draws the bytes it draws today.
  - (c) The crop, the chroma key, Remove Background, the hidden regions and the grade come before
    a written filter. Corners, opacity, blend, mattes, transitions, shadow, reflection, a
    spotlight's dim and Film in 3D come after it. Pixelate, Color, Blur and Sharpen and the grade
    keep their order; after them the list's order holds.
  - (d) A filter reads nothing but its clip's picture and cannot draw outside the clip's frame.
    Its result is cut to 0…1 before the next filter or the canvas reads it. It works on at most
    6,144 pixels a side.
  - (e) A texture that cannot be made fails the frame. Drawing on without HIDE would bring the leak
    back.
  - (f) **R5-1, for filters:** a filter may be a program a person wrote, in one text file, checked
    (WF-9) and drawn by the one compositor. Transitions and motion presets stay closed
    vocabularies. No second renderer.

  **Risk accepted:** a filter's cost follows the size of the clip's file and not its size on
  screen, so a 4K clip in a small corner costs a full-screen one's. A light filter may be over the
  owner's 2 ms as the app reports it (WF-1, WF-2); each phase reports it both ways.

- **WF-6 — Hide first, then filter: Blur, Sharpen, Pixelate and every written filter read a
  picture whose hidden regions are already hidden.** Settles #917. Amends #724 (a)'s last sentence
  and (d)'s on a Blur filter.
  - **The owner (Q1), 2026-12-31, #917:** hide the regions first, then filter, for Blur, Sharpen,
    Pixelate and every new filter; a strip beside the region changes in old projects.
  - (a) Three filters leak today, by the code and not by a measurement: Blur up to its own radius,
    Sharpen about 1.5 pixels, and Pixelate where a block lies across a region's edge with its
    centre inside. #724 (a) left Pixelate's snap alone because it "shows one sample a block"; that
    sample can be a hidden one.
  - (b) The defaults. HIDE copies the source and redraws only the regions' boxes, by step 4b's own
    test. Under a spotlight's Zoom it runs the lens backwards, so a source pixel is hidden when its
    own place or the place the lens draws it is in a region, #724 (a)'s rule.
  - (c) What changes in an old project, worked out: only a clip with a region and one of the three,
    and only beside what the region hides. Up to 24 of the file's pixels for one Blur at 100 % and
    48 for four, 2 for Sharpen, 32 for Pixelate at 100 %, added up when two meet, and up to double
    under a Zoom. A region's own feather hides a little more.
  - (d) What stands: inside its feather a region hides only in part; a region set to Blur softens
    and does not fully hide (#724 (d), the owner, 2026-12-22); a pixelated region is not softened
    by a Blur filter.

  **Risk accepted:** a region set to Blur leaves something for a written filter to sharpen. The
  page is to say that Pixelate is the kind that hides.

  **Built as FE1, 2026-12-31** (`Compositor+Hide.swift`; `hide_first_proof.py`), amending (b) and
  (c). Each is the building agent's:
  - (e) **A Blur region never shows what a Pixelate region hides where the Pixelate wins.** Where the
    two overlap and the Blur hides more (at 100 %, over a Pixelate below about 75 %), the Blur wins
    there and that part is only softened, as before. A Blur region's own gather reads
    up to 24 pixels round it, 34 under a Blur filter at 100 % and 54 under four, so it could carry
    out what a Pixelate region beside or inside it hides, and HIDE's own Blur would have done the
    same. So HIDE is two passes: what Pixelate wins, then what Blur wins, read from the first pass's
    picture, which step 4b's Blur gathers too. It holds for a clip with both kinds of region and no
    filter, the one old picture outside (c) that changes: the Blur region, within 24 pixels of what
    the Pixelate region hides (34 where two at 100 % overlap).
  - (f) HIDE is encoded where the layer is drawn, on the frame's own command buffer with the pass
    suspended as a shadow suspends it, and not in a walk before the frame: `prepare` has one caller
    and a recipe layer no id. No change to the core.
  - (g) The recorded pointer is left out of a hidden sample by a cover HIDE writes beside its copy
    (two channels: the winner's, and Pixelate's where Pixelate won). The layer pass reads it at
    `texture(7)`, the original at `texture(6)` and the Pixelate-hidden copy at `texture(8)`; FE2's
    BLUR takes `texture(9)`.
  - (h) HIDE draws the whole texture and discards what no region hides, in place of (b)'s boxes: a
    feathered ellipse much longer than it is wide reaches far past its box and its feather, so a box
    is no safe bound.
  - (i) "A region's inside does not move" holds to rounding: one level in 255 at most.

  **Left as it was:** step 4b's Pixelate still reads its block's centre from the original, so a
  Pixelate region with finer blocks beside one with coarser blocks can show one colour a block from
  under it (`spotlight-and-obscure.md` L10). No filter is part of it.

- **WF-7 — The Blur filter is a smooth blur, drawn at full size while slight and at half size above,
  about as soft as today's at the same Amount.** Settles #704, whose smooth blur for the filter alone the owner had already chosen
  (2026-12-31).
  - **The owner (Q2), 2026-12-31, #704:** at 100 % the smooth Blur is about as soft as today's,
    everywhere, new blurred backgrounds included. The question told the owner they would see it on
    real footage before it is final and could change their mind until then, so that showing is part
    of the phase.
  - **The owner, 2026-12-31, second answer (#704):** "Sure", to drawing slight blurs, from about 9 %
    to about 25 %, at full size and keeping half size above, and to the 50 % and 100 % pictures, which
    they approved as they look. What they were told: it should remove the uneven text and the shimmer,
    and its cost in speed would be measured.
  - **The owner, 2027-01-01, third answer (#704):** "Accept it", to the two sizes meeting at 33 % and
    to the step at the clip's outermost pixel there ((n)). They see pictures from each side of 33 %
    before anything is committed.
  - (a) The defaults. BLUR applies the key, Color and the cursor at half size, blurs across and
    then down, and is read once where 13 samples were read. Today's 13 have a spread of about 10.9
    pixels at 100 % (worked out), and that is the spread kept.
  - (b) A Blur reaching 2.25 pixels or less, about 9 %, keeps today's drawing and its picture. From
    2.25 to 2.75 pixels the two are mixed; above, the half-size blur alone. The phase measures the
    exact figures.
  - (c) Blur still grows with the clip, two still combine, a clip's crop, lens and cut-out outline
    stay as they are, and a hidden region's own Blur is untouched.
  - (d) Today's Blur and the new one are timed side by side. Slower in the app is possible, and is
    brought to the owner (#704).

  **Risk accepted:** every Blur above about 9 % in an old project changes picture once. Changing
  what 100 % means afterwards would change them a second time.

  **Built as FE2, 2026-12-31** (`Compositor+Blur.swift`; `smooth_blur_proof.py`), amending (a) and
  (b). Each is the building agent's:
  - (e) BLUR is encoded where the layer is drawn, straight after HIDE, on the frame's own command
    buffer with the pass suspended, as WF-6 (f) has it. It reads what HIDE left, never the source.
  - (f) No uniform is added: the layer's block is 656 bytes with no spare float, and eight
    instruments pin that. The shader works the reach out from the filter slots as it did, and Swift
    from the filter list (`BlurPlan`), a hundredth of a pixel early, so the placeholder is never read.
  - (g) A half-size texel is the mean of its four, each read at its own centre with the key, Color and
    the cursor applied. Both textures are 16-bit float whatever the source is, and the cost follows
    the size of the clip's file (WF-5's risk).
  - (h) A texture that cannot be made fails the frame, as WF-5 (e) has it (`-RCDevBlurFault YES`).
  - (i) The band is (b)'s, 2.25 to 2.75 pixels (9.4 to 11.5 %). The two passes are given 1.0 texel²
    less than the spread wanted: what halving and the one read add, averaged over an edge's two places.
  - (j) A video's texture is its coded frame, on its side for a turned video and narrower or wider than
    the picture for pixels that are not square. So each pass's width is worked out along its own side
    of the texture, and a texel's place from the texture alone.
  - (k) **As first built, half size from the band up, an edge's softness depended on the column it fell
    on**, even or odd: at 12 % it spread 1.11 or 1.48 pixels (1.30 wanted), at 15 % 1.46 or 1.79, at 25 %
    2.61 or 2.79, and by 50 % they are a fiftieth apart. Half size does that. Small text was uneven, and
    shimmered as it moved: with the one-pixel movement lined up, a frame differed from the one before by
    up to 47 of 255 at 12 % and 12 at 20 %, where the thirteen samples differed by 1 and 0 (W1 and B5, from
    rendered frames). The second answer is about this; at full size it is 0.
  - (l) **"One-pixel stripes lose contrast steadily" does not hold between 9 and 9.5 %**, in this build or
    any like it: the thirteen samples alone rise there, 57 to 67 of 255 across and 11 to 21 down (B4). At
    9.5 % the mix has begun, and this build draws 57 to 63 and 11 to 19 (S1). A mix from just past 9 %
    would hold the rise to 6 of 255 and not to 0. From 11.5 % up, where BLUR draws alone, contrast only
    falls.

  **Slight Blurs at full size, 2026-12-31 and 2027-01-01**, amending (a), (b), (g) and (i) for a Blur
  reaching less than 8 pixels. Each is the building agent's but where it says the owner:
  - (m) **The sizes meet at 8 pixels of reach, a Blur of 33 %** (`BlurPlan.fullSizeTo`): below it BLUR is
    the texture's own size, from it up half. Of 6, 7 and 8 pixels (25, 29 and 33 %) it is the lowest at
    which half size's own shimmer on a sliding picture of the editor is at most 3 of 255: 6, 4 and 3 (W1).
    That is above the "about 25 %" of the second answer; the owner was told and accepted it (the third).
  - (n) **The sizes meet with no mix.** Both have the same mean softness, so the step between them is half
    the difference of (k). From one pixel in it is at most 3 of 255 on a still picture of the editor and on
    three-pixel stripes (J1), and 5 on one-pixel strokes every 7 pixels, which half size draws 6 and 8
    pixels apart. **On the clip's outermost pixel it is up to 11 of 255, a limit the owner accepted
    (2027-01-01):** half size's outermost texel is two pixels wide and is read no nearer the edge than its
    middle, so that row is drawn half a pixel from its place at every strength from 33 % up. Correcting it
    would change the 50 % and 100 % pictures the owner approved.
  - (o) No uniform and no shader constant is added. The layer pass tells the size from BLUR's texture, the
    source's own size or not, so no rounding can have the two sides disagree.
  - (p) A full-size copy is two 16-bit-float textures the source's size: 133 MB for a 4K clip against 33
    at half size, and 166 while an action crosses 33 %. Each is kept for 30 frames after the last that used
    it, for each blurred clip drawn in a frame.
  - (q) Its time at 4K (the design, §10.2): on the bench it adds 0.8 to 1.9 ms, the old 1.9. In the app it adds
    3.0 to 3.9 ms, the old 3.1 to 3.6, but 4.7 just under 33 %.

- **WF-8 — The file is one text, `<name>.fjfilter`, format 1: a JSON block and WGSL; its marks
  belong to the clip.** Takes #119's clock and seed, and replaces its screen grain.
  - **The owner (Q3), 2026-12-31, #903:** grain and lines belong to the clip and shrink with it.
    This changes #119's shared plan, which tied grain to the screen.
  - (a) The defaults. At most 12 settings, each a number, an angle, a switch, a choice or a colour,
    with a label. A setting called `amount` at 0 skips the filter. One to four passes, each a
    function or a blur step, which Frame Job draws: a reach of at most 120 units, along a line when
    it names an angle.
  - (b) A pass reads `picture`, `previous`, `settings` and `frame`: `size` and `origin` in the
    file's own pixels, `unit` (one 1080th of the uncropped picture's shorter side; of the canvas's
    for text, shapes and graphics), `frame` and `time` since the clip's first frame, `seed` (under
    2^24, a hash of the clip's id and its nest clip's) and `white`. `unit` is what makes grain look
    the same on an HD and a 4K clip.
  - (c) Time is a pure function of the clip and the frame, computed by the core and written in the
    recipe. Nothing reads a clock.

  **Risk accepted:** a split starts the right half's count again with a new seed, so a rolling line
  can jump at a cut. Grain for the whole screen waits for WF-15.

  **Amended for FE3a, 2027-01-01, before its code.** Each is the building agent's:
  - (d) **The block.** `/*filter` … `*/` opens the file and ends at the file's first `*/`; it is one JSON
    object, and an unknown key anywhere is refused. At the top: `format` (the integer 1), `name` (1 to 64
    characters), `author` (at most 64), `description` (optional, at most 256), `settings`, `passes`. Every
    setting has a `name` (a letter, then letters, digits and `_`; at most 32; no two alike), a `label` (1 to
    64), an optional `help` (at most 256) and a `type`: `number` when none is given (`min`, `max`,
    `default`), `angle` in degrees (`default`; `min` and `max` are 0 and 360 when not given), `switch`
    (`default` true or false), `choice` (2 to 16 `options`, no two alike, `default` one of them), `color`
    (`default` `#rrggbb` or `#rrggbbaa`).
  - (e) **A pass** is `{"fn": name, "scale": 1|0.5|0.25}` or `{"blur": {"reach", "by", "angle"}}`. `reach` is
    above 0 and at most 120. `by` names a number setting whose maximum is above 0, and `angle` an angle setting;
    both are optional. The last pass is a function at scale 1 or a blur step.
  - (f) **A setting called `amount` is a number whose `min` is 0**, since a filter is skipped at 0.
  - (g) **What WGSL sees.** Every `frame` field is an `f32` or a `vec2f`: `size`, `origin`, `unit`, `frame`, `time`,
    `seed`, `white`. `pixel(uv)` is `uv * frame.size + frame.origin`. `settings` has a `vec4f` for a color and an
    `f32` for every other type: a switch is 0 or 1, a choice its place in the list, from 0.
  - (h) **A line ends at U+000A.** U+000B, U+000C, U+0085, U+2028, U+2029 and a U+000D with no U+000A after it are
    refused anywhere in the file, the block and the comments included.
  - (i) **A file declares nothing named in `KEPT`:** `bool`, `f32`, `i32`, `u32`, `vec2`, `vec3`, `vec4`, `vec2f`,
    `vec3f`, `vec4f`, `vec2i`, `vec2u`, `texture_2d`, `sampler`, `textureDimensions`, `textureLoad`,
    `textureSampleLevel`. naga looks a name up among the file's own declarations before the predeclared ones, for a
    call and for a type (`front/wgsl/lower/mod.rs:4093, 2825`), so a file with a `textureSampleLevel` of its own
    would be what `picture` calls. In return FE3b's postlude names no predeclared type or builtin function outside
    `KEPT`: its arithmetic is operators, `if` and those constructors. `clamp`, `min`, `max`, `mix`, `step` and the
    other numeric builtins are left to authors, who may have functions of those names.

- **WF-9 — No WGSL reaches the graphics card except through one check, and only the check's output
  is compiled.** The design's defaults (§6 there), after WF-1's limits and the holes it reported.
  - (a) WF-1's limits stay (65,536 bytes, 64 reads and 1,024 loop steps for a pixel of a pass),
    with the settings raised to 12. Added: the WORK of one pixel, every expression and statement
    times its loops through every call, saturating; at most 4,096 bytes of a file's own variables
    alive at once; and refusals by name of `override`, `discard`, `dpdx` and its family, workgroup
    and storage memory, and atomics.
  - (b) A blur step is counted at its full price, at most two passes of 35 reads: a wider one is
    drawn smaller, never with more reads.
  - (c) The work limit's number is set by the phase that builds the check, by rule: at least four
    times the heaviest of the trial's twenty files, and at most 100 ms for one filter at 4K on an
    M1, taken as four times slower than the trial's Mac, which is a guess. If no number does both,
    that goes to the owner. **It did: the owner, 2027-01-01,** keeps the time, 25 ms on the trial's Mac for a filter at
    the limit, and accepts about 3.8 times the heaviest in place of four. `MAX_WORK` is 18,000, those 25 ms in (x)'s
    units. The heaviest, `blur`, takes 6.58 ms, so it fits about 3.8 times by time, the owner's figure. By count it fits
    about 2.9 times (18,000 ÷ 6,270). That figure is the building agent's, reported to the owner on 2027-01-01 and not
    a choice of theirs.
  - (d) Limits are raised later, never lowered, so a filter that works keeps working.
  - (e) A limit for the whole frame: past four filters' worth at the limit the preview skips those
    nearest the back and says so. An export and `render_frame` skip nothing, and hand their passes
    to the card in pieces.
  - (f) naga's hidden loop counter stays on (WF-4): turning it off later would change pictures.
  - (g) The translated Metal is never saved in a project and never read from one.

  **Amended for FE3a, 2027-01-01, before its code.** Each is the building agent's:
  - (h) **The design's "naga stops parsing at 200 levels, so nesting cannot crash the parser" is wrong.** naga
    31.0.1 builds unary, binary, `.` and `[]`, and `else if` chains in loops its counter never sees
    (`front/wgsl/parse/mod.rs:86-104, 562-629, 1298-1337`), lowers them by recursion inside the same `parse_str`,
    and its own doc asks the caller to supply the stack (`front/wgsl/mod.rs:74-85`). A stack overflow ends the
    app. So the crate reads the text itself first and holds it to 256 operators in a statement, brackets 64 deep,
    blocks 32 deep and 128 `else` branches, and the whole check runs on its own 16 MiB thread, where a panic comes
    back as a refusal.
  - (i) **No comment reaches naga.** naga ends a `//` comment at seven characters and nests `/* */`
    (`front/wgsl/parse/lexer.rs:326-391, 454-459`). A reading of comments in any other way let a function of 60,000
    operators past the bounds, and the 16 MiB thread aborted. So the crate blanks the block and every comment itself,
    byte for byte, so a place in the text is the file's own place, and hands naga only that text.
  - (j) **The work limit covers the filter by area**, a pass at half size counting a quarter, so there are two
    sentences: a pass alone over the limit, and the passes together.
  - (k) **A value counts once for every 16 bytes wherever it is made or copied:** by an expression, in a store, and
    through a call (its arguments, its result and the variables of the function called). naga never emits a
    constant, a zero value or a function's argument (`proc/mod.rs:385-395`), so a 2,000-byte store counted as 1 was a
    hole. An index into one was another: naga's Metal makes an empty value (`T()`) again wherever it is read, in a `let`
    too, and a composed constant where its one use is, in a loop the constant stands outside of. So an index, an
    operator or a builtin that reads such a constant of more than 16 bytes counts it too. It is never counted for one
    the Metal has a name for, which is read in place: one a `let` holds, one used twice, the file's own `const`, an
    argument, a call's result. What an expression itself counts, a read of the picture and the costly maths among them,
    is (x)'s table.
  - (l) **The blur step's 35 reads a pass are the built Blur filter's own ceiling at either size**
    (`Compositor+Blur.swift`, `maxReach = 33`). The step is charged at full area, so a slight step drawn at full size,
    as WF-7 draws the Blur filter, is inside its price.
  - (m) **The Metal text is at most 1,048,576 bytes.** naga passes every `var<private>` through every call
    (`back/msl/writer.rs:718-733`), and a file of 64,666 bytes inside every other limit wrote 41 MB. The writer is
    stopped at the limit, so a longer text is never held.
  - (n) **What a file's own 4,096 bytes are:** a function's variables, arguments and result and every array or struct
    it makes, an empty one at each use of it as (k) says, along the dearest chain of calls, and the file's
    `var<private>` globals.
  - (o) **`MAX_WORK` has a settled rule:** the owner's 25 ms in (c), at the 1,350 ns a unit of (x) takes, rounded down
    to the thousand. So it is 18,000, and it no longer follows the heaviest of the trial's twenty files. `filter_timing.py
    --measure` confirmed it, as (w) says, so (d)'s raise-only has started.
    The confirming run, 2027-01-01: arithmetic 24.8 ms, maths 21.9, memory 4.7, scattered reads 55.5, each within its bound; `blur` 6.50.
  - (p) The trial's sentence for too many settings becomes `a filter has at most 12 settings, not 13`. The trial's
    others stand.

  Added after the crate's first review, 2027-01-01, each the building agent's. naga does work of its own inside
  `parse_str`, before any limit above can see the file, and files of a few hundred bytes took more than 1 GB there.
  Running out of memory ends the app, as a stack overflow does. Four rules hold it, each read off the text before
  naga, each strict first and free to be relaxed later.
  **The owner, 2027-01-01:** "I don't want to be overly cautious here. If the user is building a custom filter, they'll
  have to assume some risk." So ordinary WGSL is accepted where a rule can allow it, and a hole is closed where that is small:
  - (q) **An array's type is written with its length**, a plain whole number or the name of a constant that is one
    (`const TAPS = 9;`), and no sum. A name declared twice counts as the largest. `array(…)` with no type is allowed:
    what is written in it counts under (s), which holds the nests of them that once took 1 GB.
  - (r) **A type holds at most 1,024 numbers** (`MAX_TYPE_VALUES`), through its arrays, structs and aliases: as many
    `f32`s as (a)'s 4,096 bytes. naga writes an empty value out number by number before it looks at the operator
    beside it, and walks a whole struct at each `S()`.
  - (s) **The filter's constants come to at most 150,000 values** (`MAX_VALUES`), each counted wherever it is used, and so
    is an empty value. naga copies a constant at every use inside a function. A constant counts what its initializer
    writes and what the constants in it count; one with no array and no type of the file's in it counts 16. So a table
    of 1,000 numbers can be written about 149 times, and a `let` holding it as often as one likes. A word
    after a `.` is a member and never a constant. Names are not told apart by scope, so a constant made from a table of
    its own name (`const s = s[0];`), and two made from constants of each other's names, are refused in a sentence of
    their own, which asks for another name.
  - (t) **The file has at most 2,048 operators** (`MAX_FILE_OPERATORS`), beside (h)'s 256 in a statement. naga works a
    product of constant matrices out as it reads it, and its time grows with their square.
  - (u) With the four, the worst files tried take 62 MB, and 1.3 to 1.4 s (2.1 s once, on a busy Mac):
    matrix products, table reads and then calls with 40 arguments each, in one function. A time limit for the check goes
    well above that. The 27 accepted files write no array and no type of their own, count at most 144 values and hold at
    most 122 operators. The rules answer the shapes that were tried and prove
    nothing about naga; the check in a process of its own, which would cap it from outside, is not built: **the
    owner, 2027-01-01,** dropped it for now, to be looked at again when filters can be imported from others (FE6).
  - (v) **A pass names a function the file itself declares**, never `picture` or `previous`, which would bind a later
    format to keep them.

  Added for FE3a's second part, 2027-01-01, before its code. The building agent's:
  - (w) **The timing run that confirms (o) is one command, `tools/proof/filter_timing.py`.** It draws the trial's files
    that cost most, the blur step's reference and four files it writes, each the heaviest of its kind the check accepts
    (reads, plain arithmetic, `pow` and its family, a function's own memory), at 3840 × 2160, lightest first by counted
    work. Each written kind has its own number of loop turns, so that its heaviest lands near the limit. For each of the
    four it prints the card's time and whether that is within its bound: 65 ms for the reads, which `MAX_READS` holds and
    not the work, and 50 ms for the other three, twice the 25. Then it prints one line, `CONFIRMED` or
    `NOT CONFIRMED: <names>`, and exits 0 or 1. No price for a unit is worked out from them: the dearest would be the
    scattered reads', which (x) counts low on purpose. **Its Metal comes only from the check**: the drawing half takes
    paths, checks each file itself and compiles the text that check answered, so no other text can reach the card. It
    ends at once, drawing nothing more, when the check refuses a file; when a first draw at a tenth of each side says the
    whole would take over 100 ms; and when a frame fails, takes over 100 ms of the card's time or is not finished in
    10 s. `--measure` is run once, by hand, on a quiet Mac; while a phase is built only `--smoke` is run, five light
    files of the trial's, which confirms nothing.

  Added when the work limit was settled, 2027-01-01, before its code. The building agent's but where it cites the owner:
  - (x) **The work is counted by measured weights, in one short table (`filter/src/weight.rs`).** Counting every
    expression once for each 16 bytes, as first built, made heavy arithmetic 12 times dearer a unit than the trial's Blur
    and a large indexed array about 90 times. The unit is now one operation on one number, 1,350 ns of the card's time
    for a 3840 × 2160 frame on the trial's Mac. An expression counts by the first row that fits:

    | Expression | Work |
    |---|---|
    | a read of the picture | 20 (`READ_WORK`), whatever it answers, and one read |
    | a swizzle, a member or a constant index | 0 |
    | a variable loaded | 0 for 16 bytes or less, otherwise 1 for every 16 bytes |
    | an index that is not a constant | 1 for every 16 bytes of the ARRAY indexed; 1 into a vector or a matrix |
    | `/` and `%` | 5 a component (`DIVIDE_WORK`) |
    | a matrix by a matrix | its multiplications: 64 for two `mat4x4f`, 8 for two `mat2x2f` |
    | `sqrt`, `inverseSqrt`, `exp`, `exp2`, `log`, `log2` | 4 a component (`MATH_WORK`) |
    | `pow` | 8 a component (`POW_WORK`) |
    | the trigonometry, plain, inverse and hyperbolic | 20 a component (`TRIG_WORK`) |
    | any other builtin | 2 a component (`BUILTIN_WORK`) |
    | anything else | 1 a component |

    A component is one number of a scalar, a vector or a matrix; any other type has 1 for every 16 bytes. An operator
    takes the most among its result and both operands, a builtin the most of its result and its first argument.
    - **What it rests on**, each measured alone on 2027-01-01, in units: an operation on a `vec4f` 4 to 5; division 5 a
      component; `sqrt` 3; `exp` 4; `pow` 7 to 12; `sin` 20 to 23; `mix` with `clamp` 5; an index into a local array about
      1 for each 16 bytes of the array. A whole file's time divided by its reads is about 50 for reads near the pixel
      and about 145 for scattered ones.
    - **`READ_WORK` is 20 and not that 50.** The 50 is all of `blur`'s 6.58 ms over its 98 reads, so it already holds the
      loop and the arithmetic the table counts beside each read. At 20 `blur` counts 6,270 for the 4,874 units it drew and
      the blur step's reference 3,478 for its 3,490, and a filter of near reads at the limit takes about 19 ms.
    - **A scattered read is then counted at about a third of what it costs, and `MAX_READS` holds it, not the work.**
      The check cannot tell it from a near one. The most a filter may read, 4 passes of 64, was measured at 57.3 ms and
      counts 11,916; with the 6,084 left spent on arithmetic it would take about 65 ms.
    - **The aim:** at the limit each measured kind is within about 2 times of 25 ms, and scattered reads take 57 to
      65 ms. Small files of each kind, timed before and recounted, would take 24 to 33 ms there. The one that writes and
      reads a large array would take about 10, a little outside the aim and on the strict side.
    - A copy still counts 1 for every 16 bytes, as (k) has it: a store, a call's arguments, result and variables, a
      constant the Metal makes anew, a load of more than 16 bytes. Only what an expression itself counts has changed. A
      loop still counts 1 a turn and a call 1, so an empty one stays bounded.
    - `BLUR_STEP_WORK` stays what the crate counts for the reference's two passes, 3,478.
    - It is a guard against runaways and not a model of the card: **the owner, 2027-01-01,** "I don't want to be overly
      cautious here."

- **WF-10 — A filter that cannot be drawn: the preview shows the clip without it and says why, and
  an export stops and says why.**
  - **The owner (Q6), 2026-12-31, #903:** an export stops, and says why, when a filter cannot be
    drawn. This is a graphic's rule (G-8) and not a missing LUT's.
  - (a) The defaults. In the preview the clip is drawn without the filter, its row in the inspector
    gives the reason, and the last good picture is never kept. `render_frame` says it beside the
    picture. A project always opens.
  - (b) The export's sentence: `Clip 12's filter "warm-fade" cannot be drawn: … Fix it, or take it
    off the clip.` An export and `render_frame` wait up to 10 s for a filter being compiled, then
    refuse.
  - (c) A bad file is refused before an import copies it and before `write_filter` writes it. One
    pasted from another project lands with its clip and does not draw.
  - (d) With a written filter in a frame, the frame's status is read. On a graphics-card error every
    filter that was in that frame is off, in every window, until someone turns it on or Frame Job is
    opened again; an export under way stops. Shown to the owner, not chosen by them. It is a state
    of the app: nothing is saved and there is no undo step. An agent has the same switch,
    `turn_on_filters`. While they are off such a filter cannot be drawn, so an export that needs one
    is refused: the design's reading of Q6, which did not name this case.

  **Risk accepted:** another app's error can turn a good filter off.

- **WF-11 — The check and the translator are a second crate, `filter/`, under G-2's rule.** The
  design's default (§7 there). Extends G-2.
  - (a) `filter/` sits beside `graphic/`: bytes in, text out, no files, no clock, no pixels.
    `core/src/ffi_filter.rs` is the only file that names it, through `rc_filter_compile`,
    `rc_filter_describe`, `rc_filter_metal` and `rc_filter_free`.
  - (b) naga is pinned exactly, at 31.0.1. An upgrade may move pictures slightly, so a few pinned
    pictures guard it, as `graphic/tests/pins.json` does. Its licences in the trial's build are
    permissive and none is copyleft; they are listed in the acknowledgements (PUB-10).
  - (c) Metal is compiled in the app, off the main thread, when a file is first seen, and the
    pipelines are kept by the SHA-256 of the text. An export pins the texts it was asked for with
    (G-13).

  **Amended for FE3a, 2027-01-01, before its code.** Each is the building agent's:
  - (d) The crate reads no file, environment, network or clock, as G-2 has it. `std::thread` is the one thing more,
    in `check.rs` alone, for WF-9 (h)'s thread. No panic hook is installed.
  - (e) naga is given one text, the blanked one (WF-9 (i)), in one place. An upgrade of naga re-reads the facts of
    its lexer and parser that WF-8 (i) and WF-9 (h), (i), (k) and (m) cite.
  - (f) The crate is built and tested first, with nothing linking it; (a)'s exports follow in FE3a's second part.

  Added for FE3a's second part, 2027-01-01, before its code. The building agent's:
  - (g) **(a)'s four exports are built in the app's process**, as (a) has them; a process of its own waits for FE6
    (WF-9 (u)). `rc_filter_compile(text, len, diag_out)` answers an immutable handle, read and freed from any thread, or
    NULL with `diag_out` one JSON object, `{"stage", "message", "line", "column"}` in that order: the crate's own
    refusal unchanged, never written on success, and NULL when the caller wants no reason. `text` NULL with `len` 0 is
    the empty file and gets the crate's refusal of one. NULL with a length, and a caught panic, are stage `internal`:
    `this filter could not be checked: …`. `rc_filter_describe` and `rc_filter_metal` answer NULL for NULL, and
    `rc_filter_free` takes it. `RC_FILTER_MAX_BYTES` is the crate's `MAX_BYTES`, held by a test. Nothing in the app
    calls them until FE3b.

- **WF-12 — Written filters join `video.filters` as one stack with today's seven, four on a clip in
  all.**
  - **The owner (Q4), 2026-12-31, #903:** four filters on a clip in all, old and new together.
  - (a) The defaults. An entry is `{"kind": "custom", "filter": "<name>", "settings": {…}}`. The
    limit is now about speed, and can be raised later; lowering it would break projects.
  - (b) The seven stay built in, keep `{kind, amount}`, and cannot be opened and edited. Shown to
    the owner, not chosen by them.
  - (c) The format version goes up with the engine's phase and again with WF-15's. Hiding first and
    the smooth Blur need none.
  - (d) The app fills in a filter's declared settings on `set_video` and `set_action_end`, as it
    does a graphic's schema (G-4); the core checks name, type and range. Drawing is lenient: a
    setting the file no longer has is ignored and a missing one takes its default.
  - (e) In an action numbers, angles and colours ramp (G-43), switches and choices change at the
    end, and an entry naming another filter switches at the end. An end's fifth filter and a
    strength out of range are refused (the owner, #886).

- **WF-13 — A filter is a file in the package, `filters/<name>.fjfilter`, kept as a graphic is.**
  The design's default (§9 there); G-3, G-14, G-16 (b) and G-27 to G-29 for filters.
  - (a) Not an undo step and never dirty; watched for changes; the last 10 texts kept; created at
    the app's first write; carried by every save, Save As and Duplicate, an untitled project's first
    save and autosave, New Project from Range and Make Vertical Version's copy.
  - (b) A bundled filter is COPIED into the project when it is added, so a later Frame Job never
    changes an old project's picture. A different text already under that name is left alone and the
    copy is numbered.
  - (c) `rename_filter` changes the name in every clip and every action's end, nests included, as
    one step. Deleting is refused while a clip or an action's end names the filter, naming them.
  - (d) No code editor in Frame Job: a filter opens in the person's own.

- **WF-14 — A filter is shared as its own file.** The design's default (§9 there); G-47 and G-49 for
  filters.
  - (a) Export… writes the `.fjfilter`; there is no package to build. The Finder, From File… and a
    `framejob://filter?src=…` link open an import sheet with a graphic's rules for links and for
    names already taken. The check (WF-9) runs before anything is copied.
  - (b) In the Assistant `export_filter` asks first, as `export_graphic` does (AI-7).

- **WF-15 — An adjustment clip takes every filter, old and new, and gets a Filters section; the last
  phase.** Amends GR-6.
  - **The owner (Q5), 2026-12-31, #903:** an adjustment clip takes every filter, old and new, and
    gets a Filters section, in the last phase. It reverses two of the owner's own choices: that of
    2026-10-09, by which it refuses Blur, Sharpen and Pixelate, and that of 2026-10-10, by which it
    has no Filters section and takes filters only from an agent or Paste Attributes. **Until that
    phase lands GR-6 stands as built.**
  - (a) The defaults. What is drawn behind the clip is copied, filtered, and mixed back by its
    Strength and its matte. Until the phase a written filter there is refused: `clip 12 is an
    adjustment clip and cannot take the Grain filter`. Its format version is its own (WF-12 (c)).
  - (b) What GR-6 keeps: the refusals of a blend mode, a nest, a transition and an overlap, and
    being inert on a matte track.
  - (c) **The owner, 2026-12-31:** the refusal of a blur, sharpen or pixelate filter at an action's
    end on an adjustment clip (#886, `designs/features/adjustment-clips.md` P37) stands until this
    phase, and goes with the clip's own refusal. The blend half of P37 is untouched.
