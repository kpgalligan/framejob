# Transparent and animated exports

Covers: Transparent and animated exports
Decision records: `designs/spec/11-decisions/graphics-4.md` (G-33: the HEVC with Alpha row, the
shape test), `graphics-5.md` (G-35), `codec-export-2.md` (CX-17), `precision.md` (PR-4),
`precision-2.md` (PR-8, PR-9, PR-11), `hdr-3.md` (HD-18 (e)), `deepening-4.md` (#470, #504, and
#326 as amended by #486), `deepening-8.md` (#754); `designs/adr/roadmap-01-m1-m3.md`,
`roadmap-02-ten-phases.md` (phase 7), `codec-export.md` (#383). Spec §7.8, §7.8b and §7.8c are
the normative text for the rows, `alpha`, GIF and APNG, and name no decider.

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for"), or an agent
driving Frame Job, exports a title, a lower third or an overlay with a transparent background to
sit on top of something else, or a short silent loop to send or drop into a page
(`export/transparency`, `export/gif-and-apng`). The format is the choice that matters: ProRes 4444
is the master for another editing application, HEVC with Alpha the delivery file for Safari and
Apple's apps, VP9 with Alpha the one Chrome and Firefox play (spec §7.8, CX-17). The file must
composite to the right colour wherever it lands, Frame Job included (G-35). How it must feel is not
recorded; see Open.

## Promises
- P1 [agent, spec §7.8b] Keeping transparency is a fact about the format, never about the project.
  Four formats keep a transparent canvas: ProRes 4444 (MOV), HEVC with Alpha (MOV), VP9 with Alpha
  (WebM) and Animated PNG; the sheet's footnote and `export`'s answer say `alpha` for them. Every
  other movie format writes the picture flattened onto black.
- P2 [agent, spec §7.8b] An Animated GIF is not one of the four: it can make a pixel fully
  transparent, never partly, so a soft edge goes hard.
- P3 [agent, G-33] While the canvas background is not fully opaque, the Document tab's Appearance
  section names the formats that keep it, never the ones that flatten it: one or two by name,
  three or more as a count ("Transparent — kept by 4 export formats."), and "Transparent — needs
  an alpha format." when it can name none.
- P4 [agent, spec §7.8] ProRes 4444 (MOV) is the master, for a file whose next reader is another
  application. It sits after ProRes 422 and keeps an odd edge.
- P5 [agent, G-33] HEVC with Alpha (MOV), `hevc_alpha` to an agent, is the delivery file: directly
  after HEVC (MP4), a `.mov` with AAC sound and HEVC's Quality and bit-rate controls, even-sized.
  It is always listed; a Mac whose encoder refuses it ends as `export.md` P31 says.
- P6 [agent, CX-17] VP9 with Alpha (WebM), `vp9_alpha_webm` to an agent, is the transparent movie
  for the web. Its row, its encoder and its transparency's own stream and quality are
  `av1-and-vp9-export.md` P1 to P3 and P26 to P28.
- P7 [owner 2026-10-09, G-35] Transparent movies are exported straight: the colour is not
  multiplied by the transparency.
- P8 [measured, G-35] ProRes 4444 and HEVC with Alpha say so in the file, and one imported back
  composites to the right colour: a half-opaque red card over white read (255,128,128) and
  (255,127,127). VP9's transparency is straight by its format (CX-17).
- P9 [measured, G-35] Transparent pixels within 4 px of a visible one take its colour and stay
  transparent, so a codec or a scaler cannot darken the edge: on HEVC with Alpha the worst edge
  error over white fell from 100 levels to 18. There is nothing to set.
- P10 [agent, G-35] A frame that cannot be written straight stops the export with "A frame's
  transparency could not be written straight."
- P11 [agent, G-33] The three transparent movies are written only at the canvas's shape: at any
  scale with the same proportions, an odd edge evened first where the format needs it, a miss
  within a pixel filled (`export.md` P7). Any other shape is refused naming both sizes, "An export
  that keeps transparency has to have the canvas's own shape. …" (`export.md` P11 holds where it
  is told, N3 why). Only a Custom… size or an agent's `[width, height]` can reach it.
- P12 [inferred] ProRes 4444 is the one format that keeps both HDR and transparency. HEVC with
  Alpha, VP9 with Alpha, Animated GIF and Animated PNG are 8-bit and write the SDR version in an
  HDR project (`hdr-projects.md` P25 and P28 hold the rule).
- P13 [measured, HD-18] ProRes 4444 from an HLG project with a transparent background keeps its
  transparency and straight colour at HLG, HDR10 and SDR: the alpha read 0.50013 against the
  frame's 0.50001, the colour within 0.3 of 1,023 levels.
- P14 [agent, rm1 ADR] Animated GIF and Animated PNG are formats like any other, in the sheet and
  to `export` (`gif`, `apng`), and neither has sound.
- P15 [inferred] Both loop forever and have no chapters. Quality, Loudness, Bit depth and Stems are
  greyed; Burn in timecode still works. A viewer that knows nothing of APNG shows the first frame.
- P16 [agent, spec §7.8c] A GIF starts at 480 × 270 and 12.5 fps, a rate a GIF's delay in
  hundredths of a second plays exactly; an APNG at 960 × 540 and 25 fps. Both are defaults that a
  size or a rate chosen replaces.
- P17 [agent, spec §7.8c] On these two a size (the default, a row, a Custom… size) is a box the
  picture is fitted inside: its shape kept, never enlarged, never letterboxed, an odd edge kept.
  The popup, the readout and `export` report the fitted numbers: a 1080 × 1920 project's GIF
  default is 152 × 270.
- P18 [inferred] The Size popup lists "GIF default" or "APNG default" first, on those two formats
  only, where it is the default; an agent's `size: "preset"` is the same row and no other format
  takes it.
- P19 [inferred] With no fixed rate chosen a GIF is written at 12.5 fps and an APNG at 25 fps, not
  at the project's rate. A fixed row of the Frame rate popup replaces it; of those only 25 and 50
  fps play back exactly in a GIF. An agent has no rate argument, and `done`'s `fps` says the rate.
- P20 [agent, rm1 ADR] A GIF or an APNG holds at most 600 frames (48 s at 12.5 fps, 24 s at 25
  fps). A longer range is refused: "An animated GIF is limited to 600 frames and this range is
  750. Shorten the range." (`export.md` P11 holds where it is told.)
- P21 [agent, #504] The sentence ends "Shorten the range, or lower the export frame rate." only
  when the chosen rate is above the format's own.
- P22 [measured, PR-9] A GIF or an APNG file is 8 bits a component whatever its sources' depth: a
  GIF 256 colours, an APNG lossless true colour.
- P23 [owner 2026-10-14, PR-11] Every frame of an Animated PNG carries the BT.709 colour label,
  whatever its sources.
- P24 [measured, PR-11] A GIF carries no colour label and is read as sRGB, so its frames are left
  as they are: labelling them moved pixels by up to 98.63 levels.
- P25 [owner asked 2026-12-28, #754] A GIF or an APNG answers its graphics' warnings as a movie
  does: on the finish line, on the queue row and in `graphic_warnings`.
- P26 [agent, spec §7.8c] The rest is Export's and holds for these two: the waits, the graphic
  that stops an export, the file put in place only on success (`export.md` P27, P28, P30).

## Accepted limits
- L1 [owner 2026-11-12, #383] A GIF or an APNG stays outside the Export Queue's memory wait: a
  4K one can use 8 to 12 GB, and the page says so in place of a limit or a warning.
- L2 [measured, codec-export ADR] Ten seconds at 4K peaked 11.48 GiB as a GIF and 7.85 GiB as an
  APNG above the app's own, on an Apple M2 Max.
- L3 [agent, CX-17] Of the three transparent movies only ProRes 4444 and HEVC with Alpha come
  back into Frame Job transparent; a VP9 with Alpha file imports opaque. Its players are
  `av1-and-vp9-export.md` P30 and L8; the owner's deferral of the cure (#381) is
  `webm-matroska-ffmpeg.md` D1.
- L4 [measured, G-33] HEVC with Alpha has no alpha-quality control: its transparency decoded off
  by at most 2 levels on a hard-edged card and 5 on a soft disc.
- L5 [agent, G-35] A reader that scales a transparent movie down by more than about 4×, or blurs
  it past the 4 px fill, can still pull black into an edge. The writer's own scaling was measured
  at one size, ×2; a downscale was not.
- L6 [agent, G-33] Only one Mac's encoders were measured. Whether ProRes 4444 and HEVC with Alpha
  play transparent in Safari, QuickTime Player and Final Cut is the person's check SE-9.
- L7 [owner 2026-10-09, G-35] Files exported before a change to how transparency is written are
  not looked after: "we don't generally need to worry about old files".
- L8 [agent, G-35] So a ProRes 4444 file exported before P7 still composites dark when imported;
  it is not relabelled or re-encoded.
- L9 [agent, #504] An APNG's 24 and 23.976 fps rows are below its 25, and the 600-frame sentence
  does not name them: they reach only ranges from 24 s to about 25 s.

## Not wanted
- N1 [owner 2026-10-11, PR-8] 10-bit HEVC with Alpha: its transparency stays 8-bit at every
  profile, and ProRes 4444 is the deep master with transparency.
- N2 [owner 2026-10-14, PR-9] A 16-bit Animated PNG from an encoder of Frame Job's own: "APNG is
  quite niche. I don't care about it." (X11)
- N3 [agent, rm1 ADR] A GIF or an APNG cut short at 600 frames: a longer range is refused, so the
  file is never a different length from the one asked for. (AV1 with transparency is
  `av1-and-vp9-export.md` N10.)

## Open
- Intent: how the feature must feel, and who the two animated formats are for, are in no record.
  Best reading: a creator who wants an overlay that lands with clean edges in the place it is
  going, and a loop small enough to send, with the format's limits said before the file is
  written. Is that right?
- No record names who chose 600 frames, 480 × 270 at 12.5 fps or 960 × 540 at 25 fps: spec §7.8c
  gives each a reason and no decider, and `roadmap-01` only says a longer range is refused.
- G-33 (a) says the HEVC with Alpha row was "accepted as recommended on 2026-10-04" without saying
  by whom, so its lines are tagged agent here, as `export.md` does.
- The Transparency note: G-33 (a) records "kept by 3 export formats."; the pages say 4 since CX-17
  added a row. `roadmap-02` names two formats that keep transparency, from before both.
- Spec §7.8b says a transparent canvas "composites onto black in every row that answers false";
  a GIF answers false and still writes fully transparent pixels, as the pages and the line on
  GIF say.
- On a GIF or an APNG the Frame rate popup's first row reads "Project rate" while the file takes
  the format's own rate (#682); `export/frame-rate` describes it that way. No line says what the
  row is called.
- The frame rate has no agent equivalent, so an agent's GIF is always 12.5 fps (X3; `export.md`'s
  Open holds the question).
- G-35 (h) still gives 61 ms for a 4K frame of scattered visible pixels; (f) measured 3.33 ms
  after the fill was rewritten (#254), so no limit is written for it here.
- SE-9 and SE-21 (transparent playback in Safari, QuickTime Player, Final Cut and the browsers)
  have no recorded run; `export/transparency` sends Safari to HEVC with Alpha meanwhile.
