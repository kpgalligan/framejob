# Scopes

Covers: Scopes
Decision records: `designs/spec/11-decisions/grading.md` (GR-1, GR-5), `grading-2.md` (GR-10, and
the file's opening paragraph for the tier-2 choices), `grading-4.md` (GR-24's T4-1 item, GR-26,
GR-29, GR-31), `hdr.md` (HD-1, HD-8), `hdr-2.md` (HD-15), `hdr-3.md` (HD-18 (d)), `audio-3.md`
(AU-75); `designs/adr/grading.md`, `grading-2.md`, `grading-4.md`, `hdr.md`; issues #834, #851
and #879 (the owner's answers of 2026-12-31)

## Intent
A person grading a picture measures it instead of trusting their eyes or their display: where it
clips, whether it leans toward a colour, where skin sits (`color/scopes`). The scopes came in as
"a way to see the grade" (GR-1), and tier 2 built them first because "the scopes are how the other
three are judged", the wheels, curves and qualifiers (`archive/grading-2.md`, "The owner's
choices", choice 1, accepted as recommended on 2026-10-10). An agent gets the same counts as
numbers from `render_frame`. MAP.md's person publishes video and is not an editor; whether that
person is expected to read a vectorscope, and how the panel must feel, is in no record; see Open.

## Promises
*The panel*
- P1 [owner 2026-10-09, GR-1] Frame Job has one luma waveform as a way to see the grade (tier-1
  choice 2c, accepted as recommended: "with marks where highlights and shadows clip, in a panel
  beside the preview"). Kept by the owner's verdict of 2026-10-10.
- P2 [owner 2026-10-10, GR-10] A parade, a vectorscope and a histogram joined it (tier-2 choice
  1a). The panel is two scopes stacked, each picked in its own header from Waveform, Parade,
  Vectorscope and Histogram, opening as Waveform over Vectorscope, under View ▸ Scopes with ⌃⌘W
  (choice 2b). Both accepted as recommended.
- P3 [owner 2026-10-10, GR-10] When the preview pane cannot hold both slots at their full sizes,
  both shrink to fit; below 360 pt of pane height only the top slot shows (G2-1's choice 5,
  option B).
- P4 [agent, GR-5] The menu item is a checkmark toggle. The panel is a fixed column 248 pt wide
  and the preview pane's full height, between the picture and the inspector, and it cannot be
  resized. The picture shrinks to what is left and takes the pane back when the panel closes. The
  Loudness Meter's column sits to its left (AU-75; `normalize-and-loudness.md` P21).
- P5 [agent, GR-10] The panel and its two picks belong to the window and are never saved: a new
  window starts with the panel off and Waveform over Vectorscope. A pick has no menu item and no
  key.
- P6 [inferred] The menu item is always available. The picks survive hiding and showing the
  panel. Waveform and Parade want 200 pt of height, Vectorscope a 224 pt square and Histogram
  140 pt; shrinking, both slots give up the same proportion, a vectorscope stays square and
  centred, and a hidden bottom slot comes back with its pick.

*What is measured*
- P7 [agent, GR-5] The scopes measure the frame the preview draws, at Preview Quality's size, so
  they read whatever picture the preview shows: the ungraded one under Show Ungraded (`grading.md`
  P60 and P63), the selection under Show Selection (`qualifiers.md` P38), the SDR version as P29
  says. Linear-light blending changes no reading (`hdr-projects.md` P41).
- P8 [agent, GR-5] Paused, a scope is exact and follows every edit: the last frame drawn after an
  edit is always the one measured. The scopes run only while the panel is open. Until a frame is
  measured a slot is empty and its readouts read "—".
- P9 [agent, GR-10] No scope reads an export, the Preview Window or Save Frame…. The scopes
  change nothing in the project and nothing in an export.
- P10 [agent, GR-10] No agent tool opens the panel, picks a slot or sets a zoom: they are view
  state, and X3 is met another way. An agent asks `render_frame` for a scope of any frame, and it
  counts with the panel's own analyser, so the two cannot count differently (`agent-access.md`
  P52).
- P11 [measured, GR-10] Each scope takes at most 1.1 ms of GPU time per analysed 4K frame, the
  worst of six fixtures at every zoom: parade 0.688 ms, vectorscope 0.452 at ×1, histogram 0.668;
  in an HDR project the vectorscope 0.401 and the histogram 0.559 (ADR grading-4, ADR hdr).
- P12 [owner 2026-10-14, ADR grading-4] The vectorscope's slowdown on a flat saturated colour is
  fixed (tier-4 choice 2, named in the owner's answer to choice 1, as recommended).
- P13 [measured, GR-26] A flat saturated colour, such as a solid-colour slide, took the
  vectorscope 7.29–7.33 ms per 4K frame before the fix and takes 0.357 ms after; it is the bound's
  sixth fixture.

*The four scopes*
- P14 [agent, GR-5] The Waveform plots Rec. 709 luma: left to right is left to right across the
  frame, black at the bottom and white at the top, with lines at 0, 25, 50, 75 and 100 % and 0,
  50 and 100 labelled. The trace is white on a near-black well in both appearances, brighter
  where more pixels sit, on a log scale.
- P15 [agent, GR-5] A pixel clips high at the level an 8-bit file writes as 255 and low at 0. A
  red mark sits on the scope's top edge over each column where at least 0.5 % of that column's
  pixels clip high, and on its bottom edge for low. Two readouts under the trace give the share
  of the whole frame to one decimal: "Highlights clipped 12.5 %", "Shadows clipped 0.0 %".
- P16 [agent, GR-10] The Parade is red, green and blue as three waveforms side by side, each in
  its own tint with its own clip marks. The Histogram overlays the counts of red, green, blue and
  luma at each of 256 levels, with the Waveform's two readouts.
- P17 [agent, GR-10] The Vectorscope plots colour with brightness taken away: Cb across, Cr up, a
  grey exactly at the centre, brighter where more pixels sit. Six boxes mark where 75 % colour
  bars land. The skin line runs at 123.3° anticlockwise from the right, computed from the
  ColorChecker "light skin" patch and not copied from another tool's graticule.
- P18 [agent, GR-10] A slot's caption says what its scope reads. In an SDR project every scope
  reads "Rec. 709 · encoded": the picture's stored values, not the light they stand for.
- P19 [inferred] The Parade and the Vectorscope have no readouts, and the Vectorscope draws no
  circles. The Histogram's colours are translucent fills under a white luma line, all four on one
  log scale set by the tallest count. The readouts go by luma and count the whole frame, so a
  black background beside a smaller picture counts as clipped shadows.

*The vectorscope's zoom*
- P20 [owner 2026-10-14, GR-24] The Vectorscope zooms ×1, ×2 and ×4 about the centre, and the
  pixels are counted again at the zoom, not drawn larger. At ×2 and ×4 a colour too strong to fit
  on the plot is left out, not piled against the edge (tier-4 choices 1 and 3a, "Count at the
  zoom", as recommended).
- P21 [owner 2026-10-14, GR-24] A target that no longer fits shows as a tick on the rim toward
  it. Three cells, "1× 2× 4×", sit in the square's bottom-right corner. The zoom is per slot and
  per window, is not saved, and is ×1 in a new window (choice 3a, as the brief described it).
- P22 [agent, GR-31] A slot keeps its zoom when the panel is hidden and shown, and when
  another scope is picked and the Vectorscope picked again (T4-1's choice 1, as recommended).
- P23 [agent, GR-31] A rim tick is 6 pt long with its label just inside it. A click on a cell
  sets the zoom, and the current cell is filled; there is no menu item and no key. Both slots can
  show a Vectorscope at different zooms. A zoom change empties the slot until the next reading.
- P24 [agent, GR-31] An agent's `vectorscope_zoom` that is not 1, 2 or 4, or that comes
  without `vectorscope: true`, is refused by name, not ignored and not taken to ask for the scope
  (T4-1's choice 2). In the JSON a target off the plot is `null` (choice 3). Both as recommended.
- P25 [agent, GR-31] The refusals read "vectorscope_zoom must be 1, 2 or 4 (got 3)." and
  "vectorscope_zoom needs vectorscope: true.". The JSON gains `zoom` and `off_plot`, the pixels
  left out, and a zoomed answer says what share lies off the plot.

*In an HDR project*
- P26 [owner 2026-10-19, HD-1] The scopes are built for an HDR (HLG) project too (the HDR brief's
  choice 1, "Everything").
- P27 [agent, HD-8] In an HLG project the Waveform and the Parade read the HLG signal and label
  their five lines in cd/m²: 0, 10, 51, 203 and 1000. The 75 % line, reference white, where
  titles and SDR material sit, is dashed. The clip marks stay on the top and bottom edges, so the
  top one means 100 %, 1,000 cd/m².
- P28 [agent, HD-8] There the Vectorscope uses BT.2020's weights and its 75 % targets, with the
  skin line at 139.9°, and the Histogram counts the HLG signal's levels with BT.2020's luma and
  no cd/m² labels (HD-15). An SDR project's scopes are unchanged by any of it.
- P29 [agent, HD-15] With Show SDR Version on, the scopes read the SDR version exactly as an SDR
  project's do. Show Ungraded keeps the HLG reading; with both on they read the ungraded SDR
  version (HD-18).
- P30 [agent, HD-15] The caption reads "HLG · cd/m²" over a Waveform or Parade and "Rec. 2100
  HLG" over a Vectorscope or Histogram, and follows the frame measured, not the window's
  switches. A slot takes its caption only from a reading of its own scope (HD-18).
- P31 [agent, HD-15] For an agent, an HLG frame's scope JSON adds `signal: "hlg"`; the Waveform's,
  Parade's and Histogram's add a `scale` (cd/m², each line's percent, level and nits, reference
  white at 75, clip at 100) and the Vectorscope's `matrix: "Rec. 2020"`. A frame asked for as the
  SDR version, or as a JPEG, gets an SDR project's scopes with nothing added. No scope ever reads
  an HDR10 (PQ) signal.
- P32 [owner 2026-12-31, #851] The Scopes, the Loudness Meter and the inspector, all showing, are
  added to the 1280 × 720 check (X15) as a look, with no number promised. (Accepted as
  recommended. Not yet done.)

## Accepted limits
- L1 [agent, GR-5] While the preview plays, a scope may run ahead of the frame on screen by the
  few frames composed ahead.
- L2 [agent, GR-10] Two scopes shown take up to about 1.7 ms of GPU time per analysed 4K frame,
  reasoned from a spike and not measured in the app. A slow pass drops scope readings and never
  stalls playback, but it still takes GPU time from the preview.
- L3 [measured, ADR grading-2] The scopes were timed on one M2 Max only, whose GPU changed clock
  state between sessions; the bound in P11 is not measured on any other Mac (ADR grading-4).
- L4 [agent, HD-15] With Show SDR Version on, the scopes cannot read the HDR picture under it: it
  would take a second composite, and the HDR picture is one toggle away.
- L5 [agent, GR-24] Every figure and drawing here was judged on synthetic fixtures; no real
  footage has been read on the scopes.
- L6 [owner 2026-12-31, #834] The bound in P11 is one Mac's. The scopes are measured again on the
  M6 Mac and a figure is recorded for each Mac; it is not speed work. (Accepted as recommended.
  Not yet done: on the M6 the Histogram took 1.67 ms.)

## Not wanted
- N1 [owner 2026-10-14, GR-29] 1,024-level scopes. A road map that would build them asks the
  owner first (CJ-1).
- N2 [owner 2026-10-14, GR-24] A zoom that only draws the trace larger: a one-level cast is half
  a bin at ×1, which a larger drawing cannot show, and at ×4 it moves two bins.
- N3 [measured, GR-24] At a zoom, colours off the plot clamped to its edge: it took 1.67 ms at ×4
  on a gradient and piled a false ring on the rim.
- N4 [agent, GR-29] The record's reason for closing 1,024-level scopes (the N1 line): a scope
  already holds about 2.5 levels per drawn pixel, a grade never quantizes the picture, and an
  agent that needs 10-bit truth reads `render_frame`'s deep PNG.

## Open
- Intent: who reads the scopes is in no record. Best reading: a person who grades their own
  footage checks clipping and colour casts on the panel, and an agent, which cannot see the
  picture, reads the same counts from `render_frame`. Is that right, and is a non-editor expected
  to read a vectorscope at all?
- The HDR scale (HLG signal with cd/m² labels, the 75 % reference line, the BT.2020 vectorscope;
  the lines P27 and P28) was choice 9 of the HDR brief, "taken as recommended, stated to the
  owner before the questions" on 2026-10-19, never asked. The owner left it as an agent's default
  on 2026-12-31 (#879), with the Vectorscope zoom's details (the lines P22 to P25, GR-31) and the
  reasons recorded for closing 1,024-level scopes (N4, GR-29).
- GR-5 credits its entry to the owner's "All as recommended" to eleven choices, and G2-1's record
  to choices 1–10, without listing them. This brief tags as the owner's only what a record lists:
  the waveform itself, the stacked slots, the short-pane rule, the zoom and the 1,024-level
  verdict. The 248 pt column, the 0.5 % mark, the readouts' words and the targets are `agent`.
- #834: three more rows of the scopes' proof are red on the M6 Mac (T2, T3, S14). They are
  measured again with the Histogram's (the L6 line); how the proof holds a figure for each Mac
  is for that work.
- Things the pages say and no record holds (the lines P6 and P19): the item is always available;
  the slots' 200, 224 and 140 pt sizes; a zoom cell works on the first click even in an inactive
  window; the histogram's one shared log scale. And things the pages say Frame Job does not
  have, which no record turned down: a broadcast-safe limiter, a gamut warning and a false-colour
  view (`color/waveform-and-parade`). Not wanted, deferred, or only not built?
- `color/scopes` leaves out the limit in L1 (it says the scopes jump to the newest frame when
  they fall behind) and what the scopes read with Show Ungraded and Show SDR Version both on.
- How small the picture may get in a 1280 × 720 pt window (X15) with the Scopes panel, the
  Loudness Meter and the inspector all showing has no number: the P32 line adds them to the
  check as a look.
- GRD-2, GRD-11 and HDR-6 in `docs/manual-checks.md` (the scopes on real footage, a solid-colour
  slide playing with the vectorscope shown, the HDR scale on real HDR footage) have no recorded
  run.
