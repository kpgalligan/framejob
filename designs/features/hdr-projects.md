# HDR projects

Covers: HDR projects
Decision records: `designs/spec/11-decisions/hdr.md` (HD-1..HD-5, HD-7, HD-9), `hdr-2.md` (HD-13,
HD-14, HD-16), `hdr-3.md` (HD-19 (c), HD-20 (a), HD-22 (g), (h)), `grading-3b.md` (GR-18..GR-20),
`codec-export.md` and `codec-export-2.md` (CX-14..CX-17, the HDR formats); `designs/adr/hdr.md`;
issues #694 and #862 (the owner's answers of 2026-12-30)

## Intent
A person who wants to deliver an HDR file makes the project HDR, edits as before, and exports an
HLG master, an HDR10 file or an SDR version of the same grade (`hdr/dynamic-range`,
`hdr/export-hdr`). The owner wants HDR for video in general, what is imported, edited and exported,
and not from the recorder (`screen-recording.md` P57 and N9, #690). The rule the SDR version was
chosen by: a title that is white in the HDR master has to be white in its SDR version (HD-4).
Blending in linear light is a preference offered beside it, not a fix (GR-18). Who the feature is
for and how it must feel are not recorded; see Open.

## Promises
- P1 [owner 2026-10-19, HD-2] A project can work in HDR: HLG-encoded values over BT.2020
  (Rec. 2100 HLG), the HDR timeline GR-19 designed.
- P2 [agent, HD-2] The choice is the whole project's, SDR (Rec. 709) or HDR (HLG), and the
  preview, saved frames and every export follow it. A new project is SDR, and switching is one
  undo step that changes no clip and no grade value.
- P3 [agent, HD-13] The Document tab's Color row reads "SDR — Rec. 709" or "HDR — Rec. 2100 HLG",
  and the Canvas section's Dynamic Range popup offers "SDR" and "HDR (HLG)".
- P4 [inferred] The undo step is named Dynamic Range. With a nest open the popup still sets the
  project; `set_canvas` takes `output` as `sdr` or `hlg`, is refused when the call passes `scope`,
  and `new_project` has no option for it.
- P5 [measured, hdr ADR] An SDR project with Encoded blending draws what it drew before any of
  this existed: 12 SDR scenes were byte-identical in every phase of the road map.
- P6 [owner 2026-12-30, HD-3, #862] In an HDR project SDR white sits at HDR reference white,
  203 cd/m², fixed, with no setting ("Confirm 203").
- P42 [agent, HD-3] That is HLG 75 %. SDR footage, stills and screen recordings (always SDR,
  `screen-recording.md` P57) and everything Frame Job draws are lifted by one curve, so they look
  as they did.
- P7 [agent, HD-13] What Frame Job draws is text, captions, the burn-in timecode, shapes, graphics,
  and the background and shadow colours: a white title sits at reference white, never in the
  highlights. The missing-media slate is not lifted.
- P8 [measured, HD-3] The lift puts SDR 50 % grey at HLG 0.5059 and SDR white at 0.7500, and a
  title and a recording of the same grey stay equal within one 10-bit level.
- P9 [agent, HD-2] HDR footage keeps its range in an HDR project: HLG over BT.2020 passes through
  unchanged, and PQ and camera log become HDR. How each source is read, in either kind of project,
  belongs to the entry Source colour and camera log.
- P10 [agent, HD-2] A grade's numbers keep their meaning across a switch and run on the project's
  working colour. A `.cube` look still reads its values as Rec. 709, and the Look section says
  "This project is HDR (HLG): a .cube LUT reads its values as Rec. 709." (HD-13).
- P11 [agent, HD-13] For SDR sources and drawn layers a chroma key and a luma matte cut after the
  switch exactly what they cut before it: a white title as a luma matte still covers fully.
- P12 [owner 2026-10-20, HD-19] On an HDR source the chroma key means the SDR colour: a key picked
  in an SDR project keys the same colour after a switch to HDR.
- P13 [agent, HD-19] The eyedropper in an HDR project stores the colour an SDR project would show,
  so a key picked in either dynamic range means the same thing in the other.
- P14 [agent, HD-13] A qualifier is not carried across: its ranges are measured on the HLG values
  in an HDR project, Pick from Canvas stores the HLG value it reads, and the ranges are picked
  again after a switch.
- P15 [agent, HD-2] Save Frame… and `render_frame` in an HDR project write a 16-bit PNG or a
  10-bit HEIC labelled BT.2100 HLG, whatever the sources. A JPEG writes the SDR version, labelled
  BT.709 (HD-14).
- P16 [owner 2026-10-19, HD-4] The SDR version of an HDR project is the inverse of the lift with a
  shoulder above reference white, so a white title stays white. (It stands until D1's design is
  decided.)
- P17 [agent, HD-4] Everything up to near reference white comes back as it went in, and only
  brighter highlights are compressed. It is one picture wherever it is used: Show SDR Version, the
  SDR export, the 8-bit formats and JPEG frames.
- P18 [measured, HD-14] The shoulder starts at 0.9 of reference white: a white title reads
  248 of 255, highlights reach full white at 1,000 cd/m², and an SDR picture comes back within
  half a 10-bit level up to SDR 0.95.
- P19 [inferred] The SDR version has no settings and no trim pass: both pictures come from one
  grade, so a grade changed to suit one changes the other.
- P20 [owner 2026-10-22, HD-22] A gain-map photo's SDR version is its HDR picture toned down, not
  the ordinary picture stored in the photo.
- P21 [agent, HD-7] View ▸ Show SDR Version puts the SDR version in the window's preview, with a
  tag reading "SDR Version" in the canvas corner. It is a way of looking and never reaches an
  export, a saved frame, `render_frame` or the eyedropper.
- P22 [agent, HD-14] Show SDR Version has no shortcut, is always enabled and is not remembered. In
  an SDR project it changes no pixel and its tag still shows.
- P23 [inferred] Show SDR Version reaches the Preview Window too, its tag sits after the Ungraded
  and Selection tags, and a click or drag on the canvas passes through the tag.
- P24 [agent, HD-14] `render_frame` draws the SDR version only when the call passes
  `sdr_version: true` (`agent-access.md` P51), and in an SDR project that frame is byte-identical
  to the one without.
- P25 [owner 2026-10-19, HD-5] An HDR project's export is a choice of HLG, HDR10 (PQ) or SDR on
  the 10-bit formats; the 8-bit formats, GIF, APNG and a JPEG frame write the SDR version.
- P26 [agent, HD-5] HLG is the default where a format carries HDR. The choice belongs to the one
  export and is not part of the project (`export.md` P21 and P37 for what is remembered).
- P27 [agent, CX-16] Six formats carry HDR: HEVC 10-bit (MP4), AV1 (MP4), AV1 (WebM), VP9 (WebM),
  ProRes 422 (MOV) and ProRes 4444 (MOV). VP9 (WebM) writes HLG and HDR10 at 10 bits and the SDR
  version at 8.
- P28 [agent, CX-17] VP9 with Alpha (WebM) is not one of them: in an HDR project it writes the SDR
  version, as H.264, HEVC, HEVC with Alpha, Animated GIF and Animated PNG do.
- P29 [owner 2026-10-19, HD-5] Every HDR10 file carries the same metadata: a P3 D65 mastering
  display at 0.005–1,000 cd/m², MaxCLL 1,000 and MaxFALL 0.
- P30 [measured, hdr ADR] An HDR10 picture never exceeds 1,000 cd/m², so that metadata is true of
  every file; the proof read the same values back from all three HDR10 files it wrote.
- P31 [agent, HD-14] The export sheet has a Dynamic Range row under Format only in an HDR project:
  "HDR (HLG)", "HDR10 (PQ)" and "SDR version", HDR (HLG) by default. On a format that cannot carry
  HDR the row is disabled and shows "SDR version". The sheet follows an edit made under it
  (`export.md` P25).
- P32 [inferred] The row's choice lasts while the sheet is open: after a visit to a format that
  cannot carry HDR, the earlier choice returns.
- P33 [agent, HD-14] `export` takes `dynamic_range` as `hlg`, `pq` or `sdr`, and any other word is
  refused naming the three. `hlg` or `pq` on a format that cannot carry it is refused naming the
  formats that can, and in an SDR project refused saying to make the project HDR first.
- P34 [agent, HD-14] `sdr` in an SDR project changes nothing, and an audio-only format reads the
  argument and ignores it. A finished job's answer names the picture written as `dynamic_range`
  in an HDR project (spec §7.9l).
- P35 [inferred] One export writes one picture, so an HDR master and its SDR version are two
  exports. No HDR10+ is written.
- P36 [owner 2026-10-11, GR-18] Linear-light blending is an opt-in project switch, off for every
  project.
- P37 [agent, HD-16] Document tab ▸ Canvas ▸ Blending offers "Encoded", the default, and "Linear
  light", in SDR and HDR projects alike. It is the whole project's, a nest shares it, each change
  is one undo step named Blending, and the preview, frames and exports follow it.
- P38 [agent, HD-16] `set_canvas` takes `blending` as `encoded` or `linear`, and an unknown value
  is refused naming both. `get_project` shows `blending` only when it is linear.
- P39 [agent, HD-16] With Linear light, opacity, dissolves and other transitions, soft edges, blend
  modes, shadows and mattes mix as light: the project's own curve decoded, HLG's scene light in an
  HDR project. Blur and sharpen stay on encoded values.
- P40 [measured, hdr ADR] With Linear light white at 50 % over black reads 187 of 255 where
  Encoded reads about 128, and a red to green dissolve's midpoint keeps a luminance of 0.463 where
  Encoded dips to 0.199.
- P41 [agent, HD-16] Blending changes no clip and no grade. Grades, the chroma key, qualifiers and
  Show Selection, luma mattes, the scopes, picks and the eyedropper read the same values on either
  setting.

## Accepted limits
- L2 [measured, HD-14] Until D1 is built, phone HDR footage reads brighter in an HDR project's SDR
  version than the same clip does in an SDR project: HLG 50 % reads 125.7 of 255 against 97.1,
  and #694 saw an iPhone clip about 1.3 to 1.4 times brighter. No longer an accepted limit (D1).
- L3 [agent, HD-19] A key carried across a switch is close, not exact, on HLG footage over P3 or
  BT.709 primaries, on PQ highlights above 1,000 cd/m², on a Camera Log clip's very brightest
  highlights (HD-20) and when picked on a gain-map photo in an SDR project (HD-22).
- L4 [agent, HD-1] Every proof used synthetic fixtures: no HDR clip of the owner's reached the road
  map, and how an HDR picture looks on a display is left to the person checks.
- L5 [measured, hdr ADR] An HDR project costs frame time: a heavy 4K frame took 3.4 ms, 0.8 ms more
  than the same project in SDR, and Linear light 2.5 ms against 2.3 ms. Recorded on one loaded Mac,
  not budgets.

## Not wanted
- N1 [owner 2026-10-11, GR-20] A wide-gamut working space for SDR projects: closed as not wanted.
  It was the owner's verdict, so a road map that would build it asks first (CJ-1).
- N7 [agent, GR-20] A wider working gamut in an SDR project, the reason recorded for N1: SDR
  deliverables are Rec. 709, and wide gamut comes only as BT.2020 inside an HDR project.
- N2 [owner 2026-10-19, HD-5] Dolby Vision in an export: it is switched off.
- N8 [agent, HD-5] Leaving Dolby Vision to the encoder, the reason recorded for N2: VideoToolbox
  otherwise adds it to an HLG file by itself (measured, HD-5's M7), and with it off every player
  shows the HLG that was graded.
- N3 [agent, HD-4] An SDR version made by the conversion SDR projects use for HDR sources, the
  alternative put beside P16's choice: a white title would come back grey (154 of 255).
- N4 [agent, HD-5] PQ as a project's working space: HDR (HLG) is the one HDR working space and
  HDR10 is a choice made at export.
- N5 [owner 2026-12-30, HD-3, #862] A setting for reference white: it is fixed at 203 cd/m²
  ("Confirm 203").
- N9 [agent, HD-3] The settings looked at for N5 were 100, 203 or 300 cd/m²; HD-3 says one can
  follow if someone asks.
- N6 [agent, HD-13] Carrying a qualifier across a switch as the key is carried: everything above
  SDR white would read as one value, so a range could never separate the highlights an HDR grade
  exists for.

## Deferred
- D1 [owner 2026-12-30, #694] An HDR project's SDR version that matches what an SDR project gives
  for the same footage: the owner wants the difference fixed, not only stated ("I actually think
  we should fix it"). It replaces the limit the owner accepted on 2026-10-19 (HD-4: phone HDR
  footage reads brighter there) and the "Confirm" given to it minutes earlier (#862). (Not yet
  built.)
- D2 [agent, #694] D1 waits on a design that measures the options and brings them back to the
  owner with pictures; nothing is built until then, and the docs page states the difference
  meanwhile. This was the recommendation put to the owner on 2026-12-30, and it is not yet
  answered.
- D3 [owner 2026-12-30, #694] If the design finds that the SDR version cannot both keep a white
  title white (the P16 line) and match the SDR project's footage, the white title wins: the title
  stays white and the footage gets as close as it can (accepted as recommended).

## Open
- Intent: who the feature is for and how it must feel are in no record. GR-19 called "a
  screen-recording editor's HDR deliverables" rare, and the feature was built anyway. Best reading:
  someone who shoots HDR on a phone or camera and wants an HDR upload and an SDR file from one
  grade, with titles and recordings looking as they always did. Is that right?
- Not in a repo document: on 2026-10-14 the owner said they have done little HDR work themself but
  expect future users to want HDR support expanded, so an HDR gap is kept open and never closed as
  not wanted (session memory only). The 2026-12-30 answer on #690 records the limit, not this.
- Three of the choices behind this brief were stated to the owner as taken, not asked
  (`archive/hdr.md`, "The owner's choices"). On 2026-12-30 the owner confirmed the first,
  reference white fixed at 203 cd/m² with no setting (the P6 and N5 lines), and left the other
  two as agent defaults (#862): Show SDR Version as a preview-only view (HD-7) and linear light
  built last (HD-9). Their lines stay `agent`.
- No page states the difference the L2 line measures (#694). Whether the page states it while
  D1's design is made is part of the recommendation the owner has not answered.
- `hdr/dynamic-range` lists SDR footage with BT.2020 or P3 D65 primaries as keyed "close, not
  exact" after a switch; HD-13 (h) says every SDR source keys exactly, and no record names the
  exception.
- The step name Dynamic Range, the refusal of `scope` on `set_canvas`, the tag's order and the
  sheet's choice returning are on the pages and in a manual check only (P4, P23 and P32 are
  `inferred`).
- HD-2's named risk is unanswered: if a person at an XDR display finds the HDR preview tone-mapped
  instead of shown in HDR, the fallback that replaces the preview layer is the owner's call. No
  record says HDR-1, HDR-2, HDR-3, HDR-8 or LIN-1 in `docs/manual-checks.md` has been run.
- An HDR project's preview can still blank across a rebuild where an SDR project's is held;
  `playback-and-preview.md` L3 holds it as a limit and its P23 (#660) asks for the hold; #659 was
  closed into #660 on 2026-12-30.
- Linear light was offered "when asked" (GR-18) and nothing records anyone using it. Should it stay
  off by default in an HDR project, where a glow or a dissolve between bright clips shows the
  difference most?
