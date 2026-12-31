# Export

Covers: Export
Decision records: `designs/spec/11-decisions/deepening-4.md` (#337, #378, #470, #477),
`deepening-5.md` (#531), `deepening-6.md` (#727), `deepening-7.md` (#746, #755, #756, #832),
`deepening-8.md` (#734, #757, #774),
`graphics.md` (G-8, G-17), `graphics-4.md` (G-33), `precision.md` (PR-3), `audio.md` (AU-27, AU-29,
AU-42); `designs/adr/roadmap-01-m1-m3.md`, `roadmap-02-ten-phases.md` (phase 7), `audio.md`; issue
#879 (the owner's boundary decision of 2026-12-31, which moved the Bit depth page here). Spec §7.8
is the normative text for the formats, sizes and rates and names no decider. `foundations.md`
holds no export entry.

## Intent
A person, or an agent driving Frame Job, turns the finished timeline into a movie or a sound file
for somewhere else: an upload, a web page, another editing application, a reviewer. The sheet says
what the file will be (its size, rate, length and codec) before anything is written
(`export/export-sheet`), a size the writer would quietly change is never offered (spec §7.8), and
the file holds what the preview showed (`export/what-an-export-includes`). Who it is for and how it
must feel are not recorded; see Open.

## Promises
- P1 [inferred] File ▸ Export… (⌘E, the toolbar's Export…) opens one sheet over the editor. It is
  greyed out while the timeline is empty; a timeline of only text, shapes, images and graphics
  exports. The project cannot be edited by hand while the sheet is up.
- P2 [agent, rm2 ADR] An export writes the top-level timeline, whole or its in/out range, even
  with a nest open. Inside a nest Range is greyed on Whole project and its tooltip says why.
- P3 [owner asked 2026-12-22, #727] An agent's `export` with `range: "in_out"` is refused while a
  nest is open, whether or not the nest has a range, in the tooltip's sentence.
- P4 [inferred] The sheet opens on H.264 (MP4), Document size, Project rate, Format default,
  Loudness Off, Whole project and no burn-in. A control the format cannot use is greyed, not
  hidden, and its value never reaches the file.
- P5 [inferred] The readout shows the size, rate and length the file will really have, and the
  footnote what it is made of. When no valid file can be worked out the readout says what to fix
  and Export… and Add to Queue are greyed.
- P6 [owner 2026-10-05, G-33] An odd size is never refused. On a format that needs even dimensions
  the odd edge is written one pixel smaller, the row is named "Document (even)", and the sheet and
  `export` report the size written.
- P7 [owner 2026-10-05, G-33] A size within a pixel of the canvas's shape fills the frame edge to
  edge instead of being padded, on every movie format, ProRes 4444 included.
- P8 [owner 2026-12-29, #693] The footnote names the format readably, the same way on every row
  ("HEVC 10-bit · MP4"), short enough for its slot (L6). Decided, not yet built: until #693 lands
  it prints the core's codec id (`HEVC_10BIT`, `PRORES422`), the owner's answer of 2026-10-05
  (G-33). The wording of each row's name is not the owner's.
- P9 [inferred] Size rows are Document size, 4K, 1440p, 1080p and 720p, named by the short edge
  with the long edge following the canvas's shape; a row repeating earlier numbers is hidden.
  Custom… takes 16–8192 pixels each way. A movie may be scaled up; any other shape is letterboxed
  with black.
- P10 [owner asked 2026-12-22, #746] A custom number out of range stays in its field and Export…
  beeps; changing another control never empties the field or exports at a size nobody typed.
- P11 [agent, #470] A rule that can only stop an export (the 600-frame limit, a transparent format
  at another shape than the canvas) is told in the readout, with both buttons greyed, and by
  `export`, before anything is queued or any file is touched.
- P12 [inferred] Frame rate is Project rate, or 24, 23.976, 25, 30, 29.97, 50 or 60 fps. The export
  runs the same length; its start and length snap to the export's frames, moving under a frame.
- P13 [inferred] Format default asks 0.14 bits per pixel per frame of H.264 and 0.07 of the HEVC
  formats, held between 1 and 200 Mbps (about 8.7 and 4.4 Mbps at 1080p, 30 fps). Low, Medium,
  High and Maximum scale with the frame's area, rise by half above 30.5 fps, ask 60 % of H.264's
  rate on HEVC, and set the sound to 128, 192, 256 or 320 kbps; the default sound is 192 kbps.
- P14 [measured, rm1 ADR] Every movie and sound file is written one way, so its chapters, rates
  and size do not depend on how the export was started. A rate asked for came within 3–7 %.
- P15 [owner 2026-10-09, PR-3] HEVC 10-bit (MP4) keeps a deep source's depth and ProRes 422 and
  4444 take the deep frames as they are; H.264 and HEVC (MP4) stay 8-bit, from a 10-bit source too.
- P16 [inferred] Every file with sound is 48 kHz stereo, with no control for either. H.264 and the
  HEVC formats have a keyframe at least every 2 seconds; MP4 and M4A are written with fast start.
- P17 [measured, #337] A file's sound is exactly as long as the range it exports: cut at the
  range's end, and filled with silence when the sound runs out early.
- P18 [measured, AU-27] Every export with sound goes through a master limiter, −1 dBTP by default,
  with no off switch; sound under the ceiling is written unchanged. The preview has no master.
- P19 [measured, rm2 ADR] Loudness is measured on every export with sound, target or not, and the
  finish line reports it. It costs about 0.1× a picture export's time, 0.5× an audio-only one's.
- P20 [agent, rm2 ADR] Burn in timecode draws the project's timecode into the exported picture
  only, on top of everything, in project time: a range's first frame reads its timeline time.
- P21 [inferred] The sheet reopens on the last choices exported with, in every document; Export…
  and Add to Queue record them and Cancel does not. Dynamic Range is never remembered.
- P22 [agent, rm2 ADR] A preset stores the sheet's choices, never the numbers they resolve to, so
  "4K, High" comes out right on a project of any size. `export` does not read presets.
- P23 [inferred] Presets belong to the macOS user. Changing any control puts the popup back on
  Custom; Delete does not ask; a name that exists, ignoring case, is replaced in place.
- P24 [owner asked 2026-12-25, #756] A presets file that cannot be read reads as no presets and is
  never written over: the next Save… renames it `ExportPresets.damaged.json` and its question says
  so. Delete then changes nothing and beeps.
- P25 [owner asked 2026-12-28, #832] The sheet reads its range and sizes again at every edit made
  under it, keeping the chosen rows while they exist, and goes on behind the save panel (X10). A
  range cleared there, or settings the project no longer takes, write nothing, and the
  inspector's foot says so.
- P26 [inferred] Export… writes behind a progress sheet (Preparing, Measuring loudness, Writing),
  never joins the queue and never waits for memory. The file is the timeline as it was when
  confirmed. The save panel suggests the project's name with the format's extension.
- P27 [owner 2026-11-06, #531] Every export is written beside its destination under a hidden name
  and put in place only when it succeeds. A cancel or failure at any point leaves the path as it
  was, an existing file byte for byte. The folder needs room for both files meanwhile.
- P28 [agent, AU-42] An export waits for what its file needs (masks, cursor files, rendered sound,
  measured loudness) and fails naming the clip sooner than write it silent or uncut. Only the
  loudness wait has a limit, five minutes; a missing cursor file is a warning (CU-37).
- P29 [owner asked 2026-12-28, #755] An audio-only export waits for no mask and no cursor file.
- P30 [agent, G-8] A graphic that does not compile stops the export before it starts; one that
  fails part-way stops it at that frame, named, with no file. Warnings never stop an export.
- P31 [agent, G-33] A Mac with no encoder for a format ends with "This Mac cannot export with the
  “…” preset." and no file.
- P32 [measured, #378] A failure writing the picture or the sound, or a Cancel while the other is
  held, ends the export within 10 s.
- P33 [agent, #477] Frame Job does not quit while an Export… progress sheet writes, on screen or
  not: no alert, a hidden app is shown and a minimised window brought back.
- P34 [inferred] A clip whose file is missing exports as its slate with no sound. Every frame is
  drawn and encoded again, and view-only settings never reach the file.
- P35 [inferred] An agent's `export` takes the sheet's choices with exact rates in place of the
  Quality tiers, has no frame rate, always goes through the Export Queue and replaces a file at
  its path (X3).
- P36 [owner asked 2026-12-28, #734] An export never waits for a reversed clip's backwards copy: the
  clip is written as a slate, without its sound, or both, and the finish line counts a reverse
  warning after the cursor count, each clip named in its tooltip. An edit made during the export's
  waits never turns such a clip forwards.
- P37 [agent, #757] The Save preset question names every choice a preset stores: format, encoder
  speed, size, frame rate, quality, bit depth, stems, loudness, range and burn-in. In an HLG
  project it adds that Dynamic Range is not stored.
- P38 [owner asked 2026-12-28, #774] The readout's movie length is written in the project's Timecode; an audio-only
  file's length is always in milliseconds.
- P39 [owner 2026-12-30, #649] The export sheet reaches every control and its buttons in a window
  whose content is 1280 × 720 pt (X15): without scrolling where it can be made to fit, by
  scrolling where it cannot. (Not yet built: the sheet is 807 pt tall and its buttons sit below
  such a window.)

*Sound: the Bit depth row* (moved here from `precision-and-bit-depth.md` on 2026-12-31, where the
lines were P10 to P17 and N3; tags unchanged)

- P40 [agent, AU-29] The Export sheet's Bit depth row, after Quality, offers 16-bit and 24-bit
  for Audio only (WAV) and Audio only (AIFF). 16-bit is the default.
- P41 [agent, AU-29] On every other format the row is greyed out. The choice is remembered with
  the rest of the sheet.
- P42 [inferred] While greyed out the row keeps the last choice, a saved preset stores it, and a
  24-bit file's footnote says so ("LPCM · WAV · 24-bit") (`export/bit-depth`).
- P43 [agent, AU-29] Both depths are rounded once from the float mix (P18), to the nearest value,
  clipped at full scale first and never dithered, so one project exports the same bytes each
  time.
- P44 [agent, AU-29] ProRes sound stays 16-bit.
- P45 [inferred] AAC and Opus sound is encoded from 16-bit samples (`export/bit-depth`).
- P46 [agent, AU-29] `export` takes `audio_bits`, 16 or 24, on `audio_wav` and `audio_aiff` only.
  On any other format it is refused by name: "h264 has no bit depth; audio_bits applies to
  audio_wav and audio_aiff". Any other number is refused on every format: "export audio_bits
  must be 16 or 24, not 20".
- P47 [inferred] An export's finished answer repeats the `audio_bits` it wrote (`mcp/export`).

## Accepted limits
- L1 [agent, G-17] A read that never returns (a volume that stops answering) is not woken: the
  export never completes and the queue stalls behind it. "Revisit only if one is observed."
  One was, on another cause: a clip that starts on an open-GOP file's leading picture (#714),
  to be cured at import (the Media import brief's P26), not by a bound on the read.
- L2 [measured, #337] With Keep pitch on, a read that ends short is made up with silence at the
  end, up to about 25 ms.
- L3 [agent, #531] A crash or forced quit during the write leaves a hidden `.framejob-export-*`
  partial in the folder; nothing removes it at launch.
- L4 [agent, rm2 ADR] The burnt-in timecode is non-drop, so at 29.97 fps it runs about 3.6 s
  behind the wall clock at the hour. H.264 is not byte-deterministic from run to run.
- L5 [agent, #477] Whether ⌘Q reaches Frame Job at all with the sheet up is unmeasured (SE-44),
  and a logout is cancelled while a sheet writes.
- L6 [agent, G-33] The footnote's slot beside the buttons is 88 pt, so a long line (144 pt for
  "HEVC_ALPHA · MOV · alpha") is drawn cut with an ellipsis; its tooltip is the whole line.

## Not wanted
- N1 [agent, rm1 ADR] A second writing path beside the one writer: chapters, rates and size would
  depend on which one ran.
- N2 [owner 2026-10-05, G-33] Refusing an odd size in a sentence of its own: the even size is
  written and reported instead.
- N3 [measured, rm2 ADR] Padding a format that keeps transparency to another shape: the padded
  ProRes 4444 came out with inverted alpha, so that size is refused.
- N4 [measured, G-17] A watchdog that cancels a stuck read from another thread: that mechanism
  crashed 12 of 30 cancels made mid-export.
- N5 [agent, AU-29] Dither on a 16-bit or 24-bit sound file: 24-bit's rounding sits at −144 dBFS,
  and 16-bit follows the picture's rule (`precision-and-bit-depth.md` N1) and keeps every export
  repeatable.

## Open
- Intent: who Export is for and how it must feel are in no record. Best reading: a creator who
  wants the defaults to be right for an upload, and must never find a surprise in the file or lose
  the file that was there. Is that right?
- No decision record names who chose the format list's order, the size rows, the frame-rate rows,
  the Quality numbers in the promise on Format default, or the remembered choice; spec §7.8 and the
  pages state them. Format default at 1080p, 30 fps (8.7 Mbps) is above High (8.0): intended?
- Contradiction: spec §7.8 says an absent video rate means "the encoder decides";
  `export/quality` and `export/h264-and-hevc` give a rule (0.14 and 0.07 bits per pixel per frame).
- G-33 (a) says the HEVC with Alpha row and the missing-encoder sentence were "accepted as
  recommended on 2026-10-04" without saying by whom, so they are tagged agent here.
- Nothing says the sheet's rows stay put when a line is added (#698). How the sheet is made to
  fit P39 (rare rows collapsed, or the options scrolled) is left to the fix.
- The frame rate and the presets have no agent equivalent (X3); no record says that was decided.
  `export/frame-rate` also warns that a remembered fixed rate follows into every document.
- The pages say there is no MP3, no XML, EDL or AAF, no upload step, no smart rendering, no
  full-range or display-gamma choice, no other ProRes profile and no sample-rate or channel
  control. No record says which were turned down and which were never considered.
- Whether 24-bit should be the default for WAV and AIFF was never put to the owner: 16 is AU-29's
  default, an agent's (the P40 line).
- `roadmap-02-ten-phases` still says the gain has no limiter, WAV and AIFF are 16-bit only, an
  un-normalised hot mix stays clipped and the queue has no agent mirror; AU-27, AU-29 and #326
  replaced each.
- `export/progress-and-report` states the refused quit as fact; #477 leaves ⌘Q unmeasured and
  SE-44 is provisional. SE-5 and PRC-2 (the remembered choice, deep exports) have no recorded run.
- Not in a repo document: the owner's note of 2026-10-09 that Frame Job is not yet in real use, so
  a fix that changes what an exported file holds strands no one.
