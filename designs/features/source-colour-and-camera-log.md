# Source colour and camera log

Covers: Source colour and camera log
Decision records: `designs/spec/11-decisions/grading-3.md` (GR-15, GR-16), `grading-3b.md`
(GR-21..GR-23), `grading-4.md` (GR-37), `hdr.md` (HD-6, HD-10, HD-12), `hdr-2.md` (HD-13 (b)–(e),
HD-17), `hdr-3.md` (HD-18 (a)–(c), HD-19 (a), (b), HD-20 (b), HD-21, HD-22 (a)–(f), #487),
`deepening-8.md` (#763); `designs/adr/grading-3.md`, `designs/adr/hdr.md`; issues #279, #691 and
#278 (the owner's answers of 2026-12-30 on the last two), and #878 (the community ask for samples)

## Intent
A person brings in whatever their phone or camera wrote and it looks right with nothing set: the
file's own colour labels say how to read it, and camera log is the one kind they may have to name
(`hdr/how-sources-are-read`). That suits who Frame Job is for, someone who publishes video and is
not an editor (MAP.md, the owner, 2026-12-29). GR-15's bar: the preview, every export, a saved
frame and the eyedropper show one picture, and the owner's iPhone HDR footage keeps the brightness
Apple's conversion gave it. How far HDR and log support should go for that person is not recorded;
see Open.

## Promises
- P1 [owner 2026-10-11, GR-15] In an SDR project Frame Job converts HLG and PQ sources into the
  project's colour itself, once, before anything else is done to the picture. An ordinary
  Rec. 709 or untagged source is drawn exactly as it was.
- P2 [owner 2026-10-11, GR-15] In an SDR project an HLG clip keeps the brightness Apple's
  conversion gave it.
- P40 [agent, GR-15] In that conversion highlights roll off instead of clipping, and colours
  outside Rec. 709 are eased in, not clipped.
- P3 [measured, ADR grading-3] The conversion sits within 3/255 of Apple's six measured points
  (worst 0.96 of a level). A clip's first frame equals its later ones, and a rendered frame, the
  eyedropper's pick and the export agree within 3 levels.
- P4 [owner 2026-10-11, GR-15] Wide-gamut SDR (BT.2020 or P3 D65 primaries with an SDR transfer
  curve) is converted to the project's colours too, from the file's labels.
- P5 [owner 2026-10-12, GR-15] A project whose sources need no conversion is not converted at
  all: an SDR-only project keeps its pixels and its labels exactly.
- P6 [measured, ADR grading-3] Twelve single-source SDR scenes and two mixed projects rendered
  byte-identical, with equal eyedropper picks, to the build before the conversion existed.
- P7 [owner 2026-10-12, GR-15] A source labelled with the sRGB transfer curve is read as sRGB,
  not as Rec. 709.
- P8 [agent, GR-15] Edge rules of the labels: an HLG or PQ file with absent or unknown primaries
  reads as BT.2020. Wide-gamut SDR in an SDR project clips what Rec. 709 cannot show, with no
  roll-off. An sRGB file with BT.709 primaries never starts a conversion by itself and looks the
  same either way.
- P9 [agent, HD-13] In an HDR (HLG) project: HLG over BT.2020 is used as it is, HLG over P3 or
  BT.709 is moved into BT.2020, PQ keeps its light up to 1,000 cd/m² with a higher peak rolled
  off to fit, and a built-in Camera Log becomes real HDR with 18 % grey at HLG 38 % and no
  roll-off. A LUT's output counts as SDR and is lifted, so it gains no HDR highlights. The lift
  itself (P8) and the chroma key across a switch (P12, L3) are `hdr-projects.md`'s.
- P10 [owner 2026-10-11, GR-16] Camera Log is one setting on the media file. Every clip of the
  file follows it.
- P41 [agent, GR-16] A file's reverse follows its Camera Log too, and a file's setting decides
  before its labels.
- P11 [owner 2026-10-11, GR-16] View ▸ Show Ungraded keeps the conversion: it is how the file
  is read, not a grade.
- P42 [agent, GR-16] The conversion happens before the chroma key and every grade step.
- P12 [owner 2026-10-11, GR-16] Apple Log is recognised from the file's label at import and
  converted from that moment. None is the override that shows the log picture. S-Log3 and V-Log
  are chosen by hand.
- P13 [agent, GR-16] Apple Log 2 is detected the same way, with Apple Wide Gamut. A detected
  file's line reads "Apple Log — from the file" and `get_project` shows `detected: true`, which
  only import writes ("color.detected is written by import, not set").
- P14 [owner 2026-10-11, GR-16] A built-in curve is the maker's own published curve and gamut,
  then Frame Job's display transform. A person's own `.cube` can do the conversion instead,
  through Use LUT….
- P15 [owner 2026-10-12, GR-16] In an SDR project a built-in curve puts 18 % grey at 42 % of the
  scale.
- P16 [agent, GR-16] 90 % white then lands near 78 %, and highlights roll off up to about six
  stops over grey.
- P17 [measured, ADR grading-3] Apple Log, S-Log3 and V-Log each rendered within one 8-bit level
  of the maker's formula on its ramp, and Use LUT… within one level of ffmpeg's `lut3d`.
- P18 [owner 2026-10-19, HD-10] Canon Log 2 and Canon Log 3 are built-in curves.
- P19 [owner 2026-10-20, HD-17] Each Canon curve pairs with Cinema Gamut or with BT.2020, and
  Cinema Gamut's primaries come from the ACES project's Canon transform.
- P20 [agent, HD-17] The Log popup lists None, Apple Log, Apple Log 2, S-Log3 / S-Gamut3.Cine,
  S-Log3 / S-Gamut3, V-Log / V-Gamut and C-Log2 and C-Log3 each with Cinema Gamut and BT.2020. An
  agent's `log` with no `gamut` takes the curve's first, Cinema Gamut for Canon.
- P21 [agent, GR-22] S-Log3 and V-Log are read by the file's full-range flag, a VP9 track's from
  its own record (GR-23), video range with neither. A file flagged against its codes is read by
  its flag. Apple's and Canon's curves read the same whatever the flag.
- P22 [agent, HD-20] Camera Log is for video files only. The popup is disabled on any other row,
  and `set_media_color` refuses: "media N is an image; Camera Log is a setting on a video file".
- P23 [agent, GR-16] A LUT's output is taken as Rec. 709 as it stands. A file takes a curve or a
  LUT, never both ("color takes log or lut, not both"). A LUT that is missing or cannot be drawn
  leaves the footage unconverted, as flat log. The `.cube` format rules are the LUT entry's (GR-8).
- P24 [inferred] Use LUT… adds the LUT to the media list and sets it in one undo step, "Camera
  Log"; a file already in the list is reused; every `.cube` in the project is offered as "LUT:
  name". An agent takes two steps, `import_media` then `set_media_color`.
- P25 [agent, GR-37] Removing a LUT that is some file's Camera Log asks first, on a button that
  names what it clears (Remove and Clear Camera Log, or Remove and Clear Looks and Camera Log).
  Those files go back to no conversion and keep any peak. `remove_media` refuses, naming the
  files, unless `with_clips` is passed (`media-import.md` P13, P14).
- P26 [agent, GR-16] The Look section warns when a clip's look is a LUT and its file has a Camera
  Log: "…a camera LUT here converts it twice." It is only a warning, and nothing is changed.
- P27 [owner asked 2026-10-14, #281] A PQ file's highlights roll off at the file's own peak, not
  at a fixed 1,000 cd/m².
- P28 [agent, HD-12] The peak is read once, at import: MaxCLL when present and not zero, else the
  mastering display's maximum, from the track's description, else the stream itself, a WebM's
  Colour element (HD-18) or a PQ still's own boxes (HD-20). A file naming neither is treated as
  1,000 cd/m². In an SDR project a peak below 203 cd/m² counts as 203.
- P29 [agent, HD-12] The Media tab's HDR10 section has Peak (whole cd/m², 1 to 10,000, quick
  picks 1,000, 2,000, 4,000 and 10,000), Use File's, which clears the override, and a line saying
  where the peak came from. A change is one undo step, "PQ Peak".
- P30 [agent, HD-12] For a person, Camera Log and the peak keep each other, None included. An
  agent's `color` replaces both together, and `null` clears both, the peak going back to the
  file's own reading.
- P31 [agent, HD-12] `set_media_color` refuses by name: "media N is not a PQ file; only a PQ file
  takes a peak", "color.peak must be 1–10000 cd/m², not N", a `pq` an agent sends, a `color` with
  none of `log`, `lut` and `peak`, a gamut its curve does not take, and a `lut` naming no LUT.
- P32 [inferred] `set_media_color` with a `scope` is refused, because the setting is the file's;
  with a nest open it still reaches the file. `agent-access.md` holds the `color` key's null.
- P33 [inferred] The Camera Log section shows once the project has a video file, and the HDR10
  section once it has a PQ file. Each acts on the row selected in the list, repeats that file's
  setting in its header, and with another kind of row reads "Select a video in the list" or
  "Select a PQ file in the list", disabled. A typed peak outside the range is held to its nearest
  end.
- P34 [agent, HD-19] A still labelled HLG or PQ (PNG, HEIC, AVIF) is treated as HDR in both kinds
  of project, as a video of its kind is; its primaries read as Display P3, BT.709, or else
  BT.2020. A PQ still takes a peak and no Camera Log (HD-20). An AVIF comes in by a drop on the
  Media tab, `import_media` or Add Background, not through Add Media… (#487).
- P35 [agent, HD-22] A photo with an ISO 21496-1 or Apple HDR gain map shows its HDR highlights
  in an HDR (HLG) project only. In an SDR project and in every thumbnail it is its ordinary
  picture, byte for byte. It has no peak and no HDR10 section.
- P36 [owner 2026-10-22, HD-22] In an HDR (HLG) project a gain-map photo is drawn as its gain map
  defines it: parts with no gain are the photo's own light, not the lift other SDR stills get, so
  its mid-tones may sit darker than a lifted still's. Its SDR version is `hdr-projects.md` P20.
- P37 [agent, GR-21] The filmstrip and the Media tab's thumbnails of a file with a Camera Log
  show the converted picture, and a change of the setting or of a PQ peak draws them again. In an
  HDR (HLG) project they show what an SDR project would. An HLG or PQ still's row shows no
  picture until its converted tile lands (HD-21).
- P38 [owner 2026-10-12, GR-21] An HLG or PQ file's thumbnails are converted too. A wide-gamut
  SDR file's are not.
- P39 [owner 2026-12-30, #691] The Media tab says, in one row, how a file's colour was read
  (HLG, PQ, Rec. 709). Accepted as recommended. (Not yet built.)
- P43 [owner 2026-12-30, #691] The row's exact words are left to the fix (accepted as
  recommended).

## Accepted limits
- L1 [owner 2026-10-14, GR-23] A full-range AV1 track in the Professional profile (profile 2)
  reads as video range. The case is rare and cannot be tested on real media here.
- L2 [agent, GR-15] A file whose description lacks the colour labels its frames carry is read as
  AVFoundation reads it, not by Frame Job's conversion.
- L3 [agent, HD-17] A Canon file that is not ProRes, flagged video range but storing full-range
  codes, looks too contrasty after C-Log2 or C-Log3 (GRD-19).
- L4 [agent, HD-12] The peak is not read again on a relink, and a file that was not PQ at import
  cannot take a peak after a relink to one.

## Not wanted
- N1 [owner 2026-10-11, GR-15] ITU-R BT.2408's mapping for HDR to SDR, with reference white at
  full SDR white: Apple's measured brightness was taken instead, so iPhone footage keeps its look.
- N2 [owner 2026-10-11, GR-16] Bundling a camera maker's LUT: their redistribution terms were not
  found, and a lattice is up to 3 levels off the published curve.
- N3 [owner 2026-10-14, #279] Reading a ProRes header's colour tags when the file has no `colr`
  atom, or warning about it: such a file is decoded as AVFoundation decodes it.

## Deferred
- D1 [owner 2026-12-30, #278] Recognising a camera's log file by itself: potentially, once there
  is a good set of sample files ("When we have a good set of samples, we can add the LOG curves
  and potentially the automatic recognition").
- D2 [owner 2026-12-30, #278] More built-in camera log curves: not now ("We don't need to build
  more camera LOG curves now"). They are added when there is a good set of samples, and the
  curves wanted are listed on the issue that asks for the samples.
- D3 [owner 2026-12-30, #278] The samples are asked of the community: one GitHub issue asking for
  specific log sample files, and a callout on the docs home page pointing at it, since "a GitHub
  issue probably won't be noticed by itself". A person sends a file through an upload form, not
  by hosting it and posting a link ("I don't want the user to figure out if their clip is small
  enough and make decisions"). (Posted 2026-12-30: #878, pinned, with the owner's form; the
  callout is on the home page.)
- D4 [agent, HD-10] Recognition means S-Log3, V-Log and Canon Log read from the maker's own
  metadata. A parser built blind could convert a normal clip as log, so it waits for one
  camera-original file per maker (#878 asks for them; #318, #319 and #320 were closed into it);
  until then those files import with Camera Log None.
- D5 [agent, GR-16] The curves named so far are ARRI LogC, Fujifilm F-Log2 and DJI D-Log, each to
  be built from its maker's published document. Use LUT… covers them meanwhile.

## Open
- Intent: who needs HDR and log, and how far it should go, is in no repo record. A session note
  of 2026-10-14 (not in a repo document) has the owner saying they have done little HDR
  themself but expect future users to want it expanded; the repo holds only #281's "keep as a
  potential new feature" (`archive/hdr.md`). Best reading: a publisher whose phone shoots HDR
  must never have to learn colour management, and log is there for the few who shoot it. Is
  that right?
- Real footage: every proof used synthetic fixtures (the owner's "Synthetic now", 2026-10-11).
  GRD-16 to GRD-19, HDR-4 and HDR-7 in `docs/manual-checks.md` wait on a person, and no record
  says any was run.
- The Media tab's new row (#691): the owner settled "one row", its three example labels, and that
  its exact words are left to the fix. Where the row sits was not said.
- Camera log samples (#878): the owner's GH5 can supply the Panasonic sample only if it has
  Panasonic's paid V-Log L upgrade; the owner looks when home. The curves #878 lists as wanted
  (ARRI LogC, Fujifilm F-Log and F-Log2, DJI D-Log and D-Log M, Nikon N-Log, RED Log3G10, Sony
  S-Log2, Blackmagic Film) are a list of what to ask for ("Sure, add whatever"), not a promise to
  build each.
- An agent's `null` clears a PQ file's peak override where a person's None keeps it (HD-12). The
  difference is deliberate and recorded, but nobody was asked whether an agent should differ.
- Numbers the owner was told of but never asked about (`hdr.md`, "taken as recommended, stated
  to the owner"): MaxCLL over the mastering maximum, and 1,000 cd/m² for a PQ file naming no
  peak. The 203 cd/m² floor and 18 % grey at HLG 38 % are agent lines.
- Record out of date: GR-16 says the popup reads "Apple Log (from the file)"; the page and the
  tree put "Apple Log — from the file" on the line under the popup.
- Record out of date: `designs/adr/grading-3.md` still says #279's question "is put to the
  owner"; the answer is only on the issue (2026-10-14), and no §11 entry holds it.
- `hdr/how-sources-are-read` says a chroma key on wide-gamut SDR footage is close, not exact,
  after a switch to HDR (HLG); HD-19 (c) and `hdr-projects.md` L3 name only HLG over P3 or
  BT.709 and PQ above 1,000.
- A wide-gamut working space for SDR projects (GR-20, the owner's) is `hdr-projects.md` N1; this
  feature's pages state it too ("An SDR project always works in Rec. 709").
- Apple Log 2 was built under the owner's "do a leftover now when it can be done" (2026-10-12),
  a working rule, not a decision about the curve; its line is tagged as an agent's.
