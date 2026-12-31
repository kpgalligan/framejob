# AV1 and VP9 export

Covers: AV1 and VP9 export
Decision records: `designs/spec/11-decisions/codec-export.md` (CX-1..CX-15), `codec-export-2.md`
(CX-16..CX-18), `deepening-4.md` (#378); `designs/adr/codec-export.md` (closed 2026-10-29; residue
#379, #381, #382, #383). Three neighbours hold parts of the series: `export-queue.md` the memory
wait (CX-18), `hdr-projects.md` the HDR formats (CX-14..CX-17 on HD-5 and HD-14), and
`transparent-and-animated-exports.md` VP9 with Alpha (CX-17, #381, #383). Issue #862 holds the
owner's answers of 2026-12-30 (CX-1, CX-2); #875 the pages' figures.

## Intent
A person who publishes video (MAP.md, the owner, 2026-12-29), or an agent driving Frame Job,
delivers the timeline in the open codecs: AV1 for HEVC's picture or better at the same rate, and
WebM for a web page, with VP9 there for web playback and transparency, not efficiency (CX-3). The
owner asked for it with the encoders inside the app: "It is super valuable to me. Bundle the
encoders." (#377, CX-1). What an open codec saves goes to the picture, not the file size, "because
the owner wants quality" (CX-9, 2026-10-27). Why it is valuable to the owner, and how it must
feel, are not recorded; see Open.

## Promises
- P1 [owner 2026-10-27, CX-1] Frame Job exports AV1 and VP9 with encoders built into the app, in
  four formats: AV1 in MP4 with AAC sound, AV1 in WebM with Opus, VP9 in WebM with Opus, and VP9
  with alpha in WebM.
- P2 [agent, CX-4] The encoders are two libraries inside Frame Job, not ffmpeg (X8): nothing is
  installed beside the app to export these formats.
- P3 [agent, CX-12] The Format popup names them AV1 (MP4), AV1 (WebM), VP9 (WebM) and VP9 with
  Alpha (WebM), in that order after HEVC 10-bit (MP4); `export` names them `av1`, `av1_webm`,
  `vp9_webm` and `vp9_alpha_webm` (CX-15, CX-16, CX-17).
- P4 [owner 2026-10-27, CX-2] AV1 has three speeds: Faster, Balanced and Smaller file.
- P5 [owner 2026-12-30, CX-2, #862] Balanced is AV1's starting speed ("Confirm").
- P31 [agent, CX-12] The Speed row sits under Format, or under Dynamic Range when that shows; on
  any other format it is greyed and keeps the last choice, which is remembered with the rest of
  the sheet and stored in presets (`export.md` P21, P37).
- P6 [owner 2026-10-27, CX-3] VP9 has one speed.
- P7 [agent, CX-16] So Speed is greyed on both VP9 formats, and an agent's `encoder_speed`
  (`faster`, `balanced`, `smaller`) on any format but the two AV1 ones is refused naming it:
  "vp9_webm has no encoder speed; encoder_speed applies to av1 and av1_webm".
- P8 [measured, CX-18] What a speed costs, on 10 s of 4K camera footage on an idle M2 Max: Faster,
  Balanced and Smaller file took 2.4, 4.2 and 5.8 s at 1080p and 7.1, 14.0 and 19.9 s at 4K.
  Against Balanced, Faster's file was 4 % larger at 1080p and 27 % at 4K; Smaller file's was 5 %
  and 12 % smaller.
- P9 [owner 2026-10-28, CX-13] On the AV1 formats the video rate is a soft cap, quality first: the
  encoder works at a constant quality under the cap, not to a target rate.
- P10 [agent, CX-13] The cap is the rate the format would otherwise ask: `video_bitrate` or the
  Quality tier's (60 % of H.264's, as HEVC), else HEVC's 0.07 bits per pixel per frame, and never
  above 100 Mbps on AV1. The tier titles, the footnote, the site and `video_bitrate`'s description
  say so ("usually ≤ …").
- P11 [measured, CX-13] The quality at each cap and speed is calibrated to match or beat HEVC's
  picture at that rate (HEVC 10-bit's on the owner's clip, CX-14), so a Quality tier moves it. A
  file usually stays under its cap; the hardest footage reached 1.254 times it, told as "about
  1.25".
- P12 [agent, CX-16] VP9's rate is the same soft cap, matched against HEVC for an 8-bit picture
  and HEVC 10-bit for an HDR one.
- P13 [measured, CX-16] VP9 files came in at 0.75–0.95 of the cap on the owner's clip and at most
  1.143 times it on the hardest, told as "about 1.15".
- P14 [agent, CX-14] AV1 is always 10-bit, in SDR and HDR projects alike (X11): there is one AV1
  picture, not an 8-bit and a 10-bit one.
- P15 [agent, CX-16] VP9 (WebM) takes its depth from the picture: 8-bit (Profile 0) for SDR and
  10-bit (Profile 2) for HDR. Which formats carry HDR, their defaults and the refusals are
  `hdr-projects.md` P26 to P28 and P33.
- P16 [agent, CX-17] VP9 with Alpha (WebM) is the fourth format, always 8-bit SDR. Its
  transparency's own stream, quality, rate and players are P26 to P30, L7 and L8; that it is kept,
  straight, canvas-shaped and opaque on import is `transparent-and-animated-exports.md` P1, P7 to
  P12 and L3, and the cure deferred (#381) is `webm-matroska-ffmpeg.md` D1.
- P17 [agent, CX-12] All four write a keyframe at least every 2 seconds and need even dimensions,
  so an odd edge is written one pixel smaller (`export.md` P6; CX-16, CX-17).
- P18 [agent, CX-6] A WebM export is not a lesser one: its chapters, range, size, rates and the
  sound's exact length are those of every other movie (`export.md` P17).
- P19 [agent, CX-15] WebM sound is Opus, 48 kHz stereo, 192 kbps by default; `audio_bitrate` and
  the Quality tiers pass through, snapped to a rate the Opus encoder offers. A project with no
  sound exports a WebM with no sound track.
- P20 [measured, CX-15] On the WebM formats a failure writing the sound or the picture, or a
  Cancel while the sound is held, ends the export within 10 s with no file (the MP4 formats:
  `export.md` P32).
- P21 [owner asked 2026-12-19, CX-12] An AV1 (MP4) file's seek points are exactly its keyframes on
  every macOS, so brought back into Frame Job it seeks and draws every frame; written on macOS
  27.3 before this, it drew only its keyframes.
- P22 [agent, CX-18] On these four formats only, the readout adds "Estimated time: about …",
  following Speed: to 5 s under a minute, whole minutes under an hour, then hours and minutes.
  An agent reads the same figure from `export_status` (`export-queue.md` P31).
- P23 [measured, CX-18] The estimate's figures are idle medians on an M2 Max. On an export it was
  not fitted on (30 s at 1440p) it was within 14 % on every format; a slower or busy Mac, or a
  heavy timeline, takes longer.
- P24 [agent, CX-18] AV1 and VP9 exports share a quarter of the Mac's memory, and a queued one
  that would pass it waits. The rule, its sentence and each format's cost are `export-queue.md`
  P27 to P30; what stays outside it is `transparent-and-animated-exports.md` L1.
- P25 [inferred] An agent's finished `av1` or `av1_webm` export names the speed it used, and
  `encoder_speed` left out means `balanced`.
- P26 [agent, CX-17] On VP9 with Alpha the transparency is a second stream beside the picture, in
  the same WebM file, at a constant quality of its own: no Quality tier and no `video_bitrate`
  moves it.
- P27 [agent, CX-17] That quality has a floor that holds at every size: on the calibration's
  moving soft-edged disc no frame's transparency is under 48 dB against its source, a smaller
  picture's being encoded finer to hold it.
- P28 [measured, CX-17] Through the app the worst frame read 48.79 dB at 640 × 360, 49.88 at
  1280 × 720 and 50.54 at 1920 × 1080, the same at the Low and Maximum tiers, and 65.03 on a
  still title; fully transparent and fully opaque areas came back exactly 0 and 255. The 4K
  figure, 48.18 dB, is the encoder's own tool's: the app was not scored there.
- P29 [agent, CX-17] On VP9 with Alpha the rate (the soft cap, a Quality tier's, an agent's
  `video_bitrate`) is the picture's alone. The transparency is written on top of it, so the file
  is larger than the rate says.
- P30 [agent, spec §7.8] VP9 with Alpha is the transparent movie Chrome and Firefox play, on a
  web page; Safari's is HEVC with Alpha.

## Accepted limits
- L1 [measured, CX-1] These formats are encoded in software: 1.5–5.4 times slower than HEVC's
  hardware encoder per 1080p frame on an M2 Max, and the app is about 5 MB larger for them.
- L2 [owner 2026-10-28, CX-14] Faster at Maximum sits 0.059 VMAF under HEVC 10-bit. It is the best
  measured: below that setting the cap binds and a finer one gains nothing.
- L3 [measured, CX-13] The calibration is four clips at 1080p, one of them binding, and other sizes
  are placed by bits per pixel alone, so other footage can land a little under HEVC. Two VP9
  cells are kept by 0.016 and 0.029 VMAF (CX-16).
- L4 [agent, CX-10] An M1 or M2 Mac exports AV1 but cannot play, preview or re-import the file,
  MP4 or WebM (`media-import.md` P5 is the refusal). The site says so.
- L5 [agent, CX-16] VP9 cannot name HLG or PQ itself; only the WebM file's colour information
  does, so a player that ignores it shows an HDR file wrongly. No player's HDR rendering of an
  AV1 or VP9 file was measured (HDR-8).
- L6 [measured, codec-export ADR] Opus comes in under the rate asked: 192 kbps wrote about
  119 kbps on the proof's sound.
- L7 [measured, CX-17] The transparency's floor costs size, most on a small picture: on that disc
  it was 14.4 % of the video's bytes at the Low tier and 6.4 % at Maximum at 1920 × 1080, 20.6
  and 9.3 % at 1280 × 720, and 38.8 and 20.6 % at 640 × 360. On a still title, whose picture is
  nearly empty, it was 43.5 and 44.3 %.
- L8 [agent, CX-17] The transparency shows only where VP9 is decoded by libvpx's decoder: ffmpeg's
  own VP9 decoder shows the picture opaque. Whether Safari shows it is unconfirmed, the person's
  check SE-21.

## Not wanted
- N1 [owner 2026-10-27, CX-1] VP9 in MP4: it carries no alpha and is less efficient than AV1 in
  MP4, so it does nothing another format does not.
- N2 [owner 2026-10-27, CX-2] A second AV1 encoder (libaom): SVT-AV1 alone.
- N3 [measured, CX-2] A fourth, faster AV1 speed: the two faster settings tried came within
  0.7 VMAF of HEVC at 2–3 times its work. SVT-AV1 ran about 3 times libaom's speed at matched
  quality.
- N4 [measured, CX-3] A second VP9 speed: a slower one bought 0.14–0.43 VMAF for about 35 % more
  time, and a faster one only matched HEVC.
- N5 [owner 2026-10-28, CX-13] A strict cap on AV1's rate: held to 12 % over, the owner's clip at
  Faster fell under HEVC while its file was far under the cap.
- N6 [measured, CX-9] AV1 encoded to a target rate in one pass: it came in at 0.667–0.670 of the
  rate asked on the owner's 55 s clip. Two passes would draw every frame twice.
- N7 [agent, CX-14] An 8-bit AV1 format, or a separate 10-bit one: every AV1 player decodes both
  depths, and only the higher-quality export matters.
- N8 [owner 2026-10-27, CX-6] Google's libwebm as the WebM writer: Frame Job writes the file
  itself.
- N9 [agent, CX-7] A bundled Opus encoder (libopus): Opus comes from macOS, and libopus is the
  fallback only if a quality or control gap shows.
- N10 [owner 2026-12-30, CX-1, #862] AV1 with transparency: not wanted ("Confirm").
- N11 [agent, CX-1] The reason recorded for N10: none exists in practice. Neither AV1 encoder
  looked at (SVT-AV1, libaom) takes transparency in, and WebM's AV1 mapping defines none.

## Open
- Intent: why these codecs are "super valuable" to the owner, who needs them and how an export
  must feel are in no record. Best reading: a creator who wants the smallest good-looking upload
  and a movie a web page can play, transparent where needed, without installing anything. Is
  that right?
- No record says a person has run SE-17 to SE-20 or HDR-8 (playback in QuickTime and the
  browsers, the estimate and the held row read on screen, the HDR rendering). CX-12's amendment
  of 2026-12-19 records the first AV1 decode on an M3-or-later Mac and nothing more.
- Two unreproduced stalls are open: #379 (a WebM sound pump stopping early, once) and #382 (an
  AV1 (MP4) export whose picture read never returned, once, in a probe). The promise on a
  failure ending within 10 s covers a failure, not a read that never returns (`export.md` L1).
- Three figures on the pages are wrong and are to be corrected (#875; the owner, 2026-12-30: a
  docs fix, nothing to decide). `export/av1-and-vp9` says the transparency "added" 6–15 %, 9–21 %
  and 21–39 % to the video's size, where CX-17's figures are its SHARE of the video's bytes, so a
  39 % share adds about 63 %. `export/encoder-speed` says each speed is tuned to match HEVC's
  picture and leaves out the limit on Faster at Maximum. `export/av1-and-vp9` and
  `export/quality` give Opus as 192 kbps and leave out that it comes in under.
- `export.md` says every movie is written one way and turns a second writing path down (its
  promise on one writer, its first "Not wanted"). CX-15 makes the WebM writer a second one,
  "an exception", sharing each decision. Which wording stands?
- The index row for CX-13 in `11-decisions/README.md` gives the proof's tolerance as 1.25 times
  the cap; CX-13's own text raised it to 1.30.
- The amendment behind the promise on seek points cites the owner's "fix all 3" of 2026-12-19
  with no issue number, and no record lists the three.
- The ADR calls these "the orchestrator's defaults, each the owner's to change": Opus from macOS
  at 192 kbps, VP9's soft cap, AV1 always 10-bit, the M1 and M2 gap told and not cured, the
  wording and rounding of the estimate. The owner left them, and the transparency's floor at
  every size (CX-17), as agent defaults on 2026-12-30 (#862).
- Nothing says whether the sheet's rows stay put when the estimate line appears (#698); see
  `export.md`'s Open.
