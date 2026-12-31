# Precision and bit depth

Covers: Precision and bit depth
Decision records: `designs/spec/11-decisions/precision.md` (PR-1, PR-2, PR-5, and its head, which
records the owner's seven answers of 2026-10-09), `precision-3.md` (PR-13's limit for an 8-bit
lossy export and its note that the compositor's output is not dithered), `audio.md` (AU-29);
`designs/adr/precision.md`, `precision-2.md`, `audio.md`; issue #258 (closed on the owner's call,
2026-10-10). The rest of the PR series belongs to the features it changed and is held in their
briefs: PR-3 in `export.md`, PR-4, PR-9, PR-11, PR-12, PR-14, PR-20 and PR-21 in `save-frame.md`,
PR-6 in `media-import.md`, PR-7 and PR-10 in `reverse.md`, PR-8 in `screen-recording.md` and
`transparent-and-animated-exports.md`, PR-13 and PR-15 in `motion-graphics.md` and
`graphic-modules.md`, PR-16 in `shape-clips.md`, PR-19 in `matte-tracks.md`, PR-22 to PR-25 in
`agent-access.md`.

## Intent
Before this, the picture was worked at 8 bits end to end, "so a 10-bit camera file lost its
gradients on the way in and a ProRes export wrote 8-bit pictures into a 10-bit file"
(`designs/adr/precision.md`, Context). The aim is that a 10-bit source survives to a 10-bit file,
and that a grade does not band on the way, with nothing for the person to turn on
(`hdr/precision`): the person Frame Job is for is not an editor (MAP.md, the owner 2026-12-29) and
is not asked to choose a depth. This is where X11 (precision is kept unless there is a serious
reason not to) is carried out for the picture, and its cost is paid in memory (X12). The entry
also holds the Export sheet's Bit depth row, which is about sound only. What the feature must feel
like, and whether a person should ever be shown which depth they are getting, are not recorded;
see Open.

## Promises

*The picture's working depth*

- P1 [owner 2026-10-09, PR-1] The picture is composited at 16-bit float.
- P2 [owner 2026-10-09, PR-2] Every video source is decoded deep, whatever depth its file has.
- P3 [owner 2026-10-09, PR-1] The preview shows the same deep frames an export is made from. A
  separate 8-bit preview comes only if a problem shows.
- P4 [inferred] There is nothing to turn on and no depth setting for the picture anywhere: no
  project switch, no export row for it and no 32-bit float mode (`hdr/precision`).
- P5 [measured, PR-2] A 10-bit source keeps its levels: a 10-bit ramp decodes to 816 to 877
  levels where an 8-bit decode kept 256, and through a ProRes 422 export it sits 0.707 of a
  10-bit step from the ideal, against 3.159 before (`designs/adr/precision.md`).
- P6 [measured, PR-5] An 8-bit picture is not changed by the deeper canvas: one 8-bit layer alone
  comes out byte for byte what it was, and a frame whose sources are all 8-bit is saved 8-bit
  (`save-frame.md` P22).
- P7 [agent, PR-1] Layers still blend on encoded values, as they did at 8 bits, so a blend looks
  as it did, to within a level or two. Blending in linear light is the opt-in switch
  `hdr-projects.md` P36 holds.

*What stays 8-bit*

- P8 [owner 2026-10-09, PR-5] The road map that made the picture deep left text, shapes,
  thumbnails and screen recordings 8-bit ("in this road map").
- P18 [agent, PR-5] They are 8-bit still. (A shape's gradient has moved since; see below.)
- P9 [agent, PR-5] Captions are 8-bit as text is, and so are poster frames. Each of these is an
  8-bit source on the deeper canvas and draws exactly as it did.

The owner's answer of 2026-10-09 also left graphics, stills and a reversed clip's backwards copy
8-bit "in this road map". Each has moved since, and its line is with its feature: a deep still
(`media-import.md` P22), the backwards copy (`reverse.md` P23), a graphic (`motion-graphics.md`
P54, P55; `graphic-modules.md` L5), a shape's gradient (`shape-clips.md` P34) and a matte's cut
(`matte-tracks.md` P23 to P25).

*Which files carry the depth*

Held by the features that write the files: the HEVC 10-bit and ProRes rows against the 8-bit
H.264 and HEVC rows (`export.md` P15), AV1 and VP9 (`av1-and-vp9-export.md` P14 to P16), GIF and
Animated PNG (`transparent-and-animated-exports.md` P22), a saved frame and `render_frame`
(`save-frame.md` P22 to P31), the image an agent is shown (`agent-access.md` P48, P59), and an HDR
project's files (`hdr-projects.md` P15, P27).

*Sound: the Bit depth row*

- P10 [agent, AU-29] The Export sheet's Bit depth row, after Quality, offers 16-bit and 24-bit
  for Audio only (WAV) and Audio only (AIFF). 16-bit is the default.
- P11 [agent, AU-29] On every other format the row is greyed out. The choice is remembered with
  the rest of the sheet.
- P12 [inferred] While greyed out the row keeps the last choice, a saved preset stores it, and a
  24-bit file's footnote says so ("LPCM · WAV · 24-bit") (`export/bit-depth`).
- P13 [agent, AU-29] Both depths are rounded once from the float mix (`export.md` P18), to the
  nearest value, clipped at full scale first and never dithered, so one project exports the same
  bytes each time.
- P14 [agent, AU-29] ProRes sound stays 16-bit.
- P15 [inferred] AAC and Opus sound is encoded from 16-bit samples (`export/bit-depth`).
- P16 [agent, AU-29] `export` takes `audio_bits`, 16 or 24, on `audio_wav` and `audio_aiff` only.
  On any other format it is refused by name: "h264 has no bit depth; audio_bits applies to
  audio_wav and audio_aiff". Any other number is refused on every format: "export audio_bits
  must be 16 or 24, not 20".
- P17 [inferred] An export's finished answer repeats the `audio_bits` it wrote (`mcp/export`).

## Accepted limits
- L1 [owner 2026-10-09, PR-1] An export holds about twice the frame memory it did at 8 bits. The
  rise was accepted as measured: "We shouldn't worry about 8g macs at all, and give only minimal
  concern to 16g macs." (X12)
- L2 [measured, PR-1] The figures accepted, each a ProRes 422 export's peak: a typical 1080p
  project 285.3 → 422.5 MB, a typical 4K one 618.0 → 1,236.1 MB, a heavy 4K one 1,238.7 →
  2,090.4 MB. A Mac with 8 GB was not measured, by L1's ruling.
- L3 [measured, ADR precision] A heavy 4K frame takes 7.38 to 7.585 ms to composite against the
  8 ms budget (M2 Max), up from 6.0 ms before sources were decoded deep, about 1.27 times. The
  export as a whole got faster, because the deep decode is quicker.
- L4 [owner 2026-10-27, PR-13] An 8-bit H.264 or HEVC (MP4) file can still band a smooth gradient:
  the encoder strips the fine pattern that hides the steps. "I don't really care about
  low-bitrate exports. I only care about higher quality exports."
- L5 [measured, PR-13] A higher bit rate or a wider pattern does not get a gradient through
  those two formats (H.264 at 16 Mbit/s kept 0.97 of the banding on a still gradient). A file
  keeps a gradient smooth at 10 bits or in ProRes: HEVC 10-bit read 0.1185 against 0.1729 without
  the pattern, ProRes 422 0.0943 against 0.3249.
- L6 [measured, ADR precision] How the deep frames look in the preview is checked by a person
  (`docs/manual-checks.md` PRC-1): no script can see what the preview layer displays.

## Not wanted
- N1 [owner 2026-10-27, PR-13] Dithering the picture's own 8-bit output: the 8-bit lossy formats
  would strip it, ProRes and the 10-bit formats keep the levels anyway, and what is left (8-bit
  PNG and JPEG frames, GIF, Animated PNG) was not worth it.
- N2 [owner 2026-10-10, #258] Decoding each source to a 10-bit two-plane picture instead of
  16-bit float, to win back 4K frame time: measured to recover 0.131 ms of a 1.75 ms difference,
  so it would not pay L3 back.
- N3 [agent, AU-29] Dither on a 16-bit or 24-bit sound file: 24-bit's rounding sits at −144 dBFS,
  and 16-bit follows the picture's rule (N1) and keeps every export repeatable.

Turned down in a neighbour's brief: 10-bit HEVC with Alpha
(`transparent-and-animated-exports.md` N1), 10-bit screen recording (`screen-recording.md` N1), a
wide-gamut working space for an SDR project (`hdr-projects.md` N1), and a depth choice for a
saved frame (`save-frame.md` N2).

## Open
- For the owner: should a person ever be shown which depth they are getting (in the Export sheet's
  format list or its footnote, say), or is "nothing to turn on, nothing to read" the intent? No
  source says, and the format names carry it only for HEVC 10-bit.
- The page says there is no 32-bit float mode (P4). No record turns one down or defers it.
- The owner's call that closed #258 (N2) is recorded only in that issue's closing comment, not in
  a repo document: `designs/adr/grading.md` still says "#258 stays open for the owner", and
  `designs/adr/precision.md`'s Open items list it with no word of how it closed.
- PR-1 still reads "no EDR and no HDR flag" for the preview, and PR-2 "HDR stays tone-mapped".
  Since the HDR road map an HDR project's preview and files are `hdr-projects.md`'s. PR-2 carries
  GR-15's amendment; PR-1's entry carries none from the HD series, so it reads as a rule for
  every project.
- PR-5's list of what stays 8-bit is "not edited" by its amendments, so the record never
  states today's list in one place. P8, P18 and P9 are the list as `hdr/precision` gives it.
- The Bit depth row's page, `export/bit-depth`, is in this entry, while its decision is in the
  audio series (AU-29) and its control is on the Export sheet. Whether it belongs with Export is
  the owner's to say.
- Whether 24-bit should be the default for WAV and AIFF was never put to the owner: 16 is AU-29's
  default, an agent's.
