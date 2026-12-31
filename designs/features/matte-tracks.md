# Matte tracks

Covers: Matte tracks
Decision records: `designs/spec/11-decisions/mattes.md` (MT-1..MT-7, MT-9; MT-8's mix is held by
`transitions.md`), `precision-4.md` (PR-19, which withdrew `precision-3.md`'s PR-17 and PR-18),
`creator-jobs-8.md` (CU-111); `designs/adr/mattes.md`, whose "The owner's choices" are in
`archive/mattes.md`; issues #240, #252, #253, #597, #862, and #839 and #879 (the owner's answers
of 2026-12-31). Held by neighbours: K-7, #524 and #535
(the crop a matte track keeps, `picture-layout.md` P6 and P17), HD-13 (`hdr-projects.md` P11), ST-14
(`film-in-3d.md` P23), GR-13 (`qualifiers.md` P8), #251 (`motion-graphics.md` D1), GR-6's matte
clause (an adjustment clip on a track a matte cuts and on a matte track, `adjustment-clips.md` P22
to P24, P31 and N2).

## Intent
A person, or an agent driving Frame Job, makes one track cut the track behind it, so that a title,
a shape, a graphic or a movie becomes a window onto footage: text filled with video, or video
inside a shaped, animated window (`canvas/matte-tracks`, #251). The owner wanted it built,
"significant, but useful" (#240), and on 2026-10-07 chose the matte alone, to be tried as a
compromise before video drawn inside a graphic is designed (`motion-graphics.md` D1). It is also
how a grade is kept to a shape (`grading.md` N3). No edit may break it: nothing ties a matte clip
to the clip it cuts (MT-2). How the person MAP.md names is meant to reach a matte, and how it must
feel, are not recorded; see Open.

## Promises

*What a matte is*
- P1 [owner 2026-10-07, archive/mattes.md (choice 3; #240)] A matte is a track: a track switched
  to "matte for the track below". Nothing on it is drawn, and whatever it shows at each moment
  cuts the track directly behind it.
- P2 [owner 2026-10-07, archive/mattes.md (choice 2; #240)] Any clip that draws can be a matte:
  text, shape, image, graphic, video or nest.
- P3 [owner 2026-10-07, #240] There are four kinds: alpha, inverted alpha, luma and inverted luma.
- P4 [agent, MT-3] The track behind shows where the matte is opaque (Alpha), transparent (Inverted
  Alpha), bright (Luma) or dark (Inverted Luma). Brightness is Rec. 709 luma with transparency
  counted as black, so a half-transparent white is half bright.
- P5 [inferred] Everything outside a matte clip's box is transparent: while a matte clip plays,
  Alpha and Luma hide the track behind outside the clip, and the two inverted modes show it there.
- P6 [agent, MT-1] A clip is a matte only by the track it is on: moved off, it is an ordinary clip,
  and moved on, it is part of the matte. Duplicate keeps the clip's track; the tracks Paste adds
  are ordinary.
- P7 [agent, MT-1] Every track starts Off. The mode is saved with the track, and only when it is
  not Off, so a project with no matte is saved exactly as before.
- P8 [agent, MT-2] Only the track directly behind is cut, in the same container (the timeline, or
  one nest's own tracks); tracks further back and the canvas show through the hole. Adding, moving
  or removing a track changes which track that is, and the picture with it.
- P9 [agent, MT-2] A matte with nothing to cut, on the back-most track or directly in front of
  another matte track, cuts nothing, and its clips still draw nothing. Two matte tracks in a row
  never combine.
- P10 [owner 2026-10-07, MT-2] Where the matte track has no clip, the track behind shows normally.
- P11 [agent, MT-2] That holds in every mode, and the track behind also shows uncut while the
  matte track is hidden (Hide Video) or a matte clip's picture is off, which is how a cut is
  turned off for a while.
- P12 [agent, MT-2] A matte is read moment by moment and no clip names another, so a split, move,
  delete, paste, nest or undo cannot break a link between a matte and what it cuts.
- P13 [owner 2026-10-08, MT-2] A matte track's sound plays as on any track, and Mute Audio
  silences it.
- P14 [measured, ADR mattes] A matte cuts the same way in the preview at every Preview Quality, in
  a rendered frame and in every export (`matte_proof.py` 46/46 on Release, `matte_probe.py`).

*What is cut*
- P15 [owner 2026-10-07, MT-3] The cut clip's own drop shadow follows the shape that is left.
- P16 [owner 2026-10-08, MT-3] The cut clip's reflection is cut where it lands.
- P17 [agent, MT-3] Two clips dissolving on one cut track are cut by the same matte, so the
  dissolve stays exact under a soft-edged matte. (A dissolve with a nested half: `transitions.md`
  P24.)
- P19 [agent, CU-111] Motion Blur has no effect on a matte clip or on a clip a matte cuts: both
  draw sharp. (A 3D camera's own blur: `film-in-3d.md` P17.)

*The matte clip's own settings*
- P20 [owner 2026-10-07, MT-4] A matte clip's position, scale, rotation, crop, corner radius,
  opacity, actions, motion presets and transitions with other matte clips shape the window. Its
  blend mode, drop shadow and reflection do nothing, and the inspector says so.
- P21 [agent, MT-4] Its colour controls, chroma key and filters shape the window too, as its
  spotlight and obscured regions do (`spotlight-and-obscure.md` P29). The owner was asked on
  2026-12-30 and left these as an agent's default (#862).
- P22 [agent, MT-7] The blend mode, drop shadow and reflection are kept and their controls stay
  live: they apply again when the track stops being a matte. (A text, shape or graphic clip takes
  a crop only on a matte track: `picture-layout.md` P6, P17.)

*Depth and memory*
- P23 [measured, PR-19] With an 8-bit cut, a 10-bit Luma matte banded in a ProRes 422 export:
  banding RMS 0.3431 against 0.1126 for the same clip placed plainly.
- P24 [owner 2026-11-12, PR-19] Because it banded, mattes are drawn at 16 bits "in deep exports
  only".
- P25 [agent, PR-19] A frame saved deep by `render_frame` or Save Frame… is cut at 16 bits too, so
  it agrees with the export of the same frame. The preview and every 8-bit export or frame keep
  the 8-bit cut, byte for byte. A gradient shape or a graphic on a matte track is drawn at its
  frame's depth like any other clip.
- P26 [owner 2026-10-08, MT-9] A picture is never dropped to save memory, so the mattes have no
  hard cap.

*Inside nests*
- P27 [agent, MT-5] The rule holds in every container: with a nest open, Track ▸ Matte works on
  the nest's own tracks, and a matte cuts the track directly behind it among them.
- P28 [agent, MT-5] A nest clip on a matte track makes its whole picture the matte, any matte
  inside it included. A nest clip on a cut track has every layer it draws cut.
- P29 [agent, MT-5] A clip inside nests is read from its own track outward through each nest clip
  around it. Every matte that cuts a track on the way cuts the clip, their strengths multiplying;
  the first matte track reached makes the clip part of that matte, and nothing further out applies.
- P30 [agent, MT-5] Two clips showing the same nest at the same moment each have their own matte.
- P31 [agent, MT-5] With a matte track in the selection, Nest puts the nest clip on the front-most
  track that is not a matte (the front-most of all when every one is, so the whole nest becomes a
  matte). A matte goes on cutting inside the nest only when the track it cuts goes in with it.
- P32 [agent, MT-5] Un-nest lines the nest's front-most non-matte track up with the nest clip's
  track and puts carried matte tracks back in front, so Nest then Un-nest restores the picture. It
  makes no track a matte: a matte clip with no track in front, or no room on it, lands on a new
  ordinary track and draws.
- P33 [owner 2026-10-08, MT-5] Nesting a matte's clips without the track it cuts, beside other
  clips, is allowed: the selection is nested as asked.
- P34 [agent, MT-5] Those matte clips then draw inside the nest as ordinary clips, so the picture
  changes unless the nest clip itself lands on a matte track; undo restores it.
- P35 [agent, MT-8] A matte inside a nest clip that is in a Cross Dissolve or Zoom is drawn whole
  and fades once with its side (`transitions.md` P24 holds the mix). A nest filmed in 3D:
  `film-in-3d.md` P23.

*Setting it and seeing it*
- P36 [owner 2026-10-08, MT-7] A matte is set by Track ▸ Matte ▸ Off / Alpha / Inverted Alpha /
  Luma / Inverted Luma, and by the same submenu in the track's context menu. The undo step is
  "Track Matte".
- P37 [agent, MT-7] Track ▸ Matte works on the current track and the context menu on the track
  clicked. A checkmark shows the track's mode, and choosing the mode it already has beeps and
  makes no undo step.
- P38 [agent, MT-1] An agent sets it with `set_track`'s `matte`: `none`, `alpha`,
  `alpha_inverted`, `luma` or `luma_inverted`; `scope` reaches a nest's own tracks.
- P39 [owner 2026-10-08, MT-7] The track's header carries a tag by its name, such as "Matte ·
  Alpha", dimmed and reading "Matte · nothing behind" when the matte cuts nothing.
- P40 [owner 2026-12-31, MT-7, #879] The tag's words are ordinary label text on a faint tint of
  the accent colour, not words in the accent colour. ("Confirmed": the owner had chosen "an
  accent tag" on 2026-10-08.)
- P48 [measured, ADR mattes] On most accents a person can pick, text in the accent colour
  measured under 3:1, too faint to read.
- P49 [owner 2026-12-31, #839] In the Track menu and a track's own menu the order is Solo, Mix…,
  Matte. ("OK, confirm": Matte still comes after Solo, as chosen on 2026-10-08.)
- P41 [agent, MT-7] The tag sits on its own line under the name where the row has room (every
  Medium and Large row, the Small video row), else on the name's line, where it reads "Matte"
  alone when its full words would leave the name less than 40 pt.
- P42 [owner 2026-10-08, MT-7] A matte track's clips are drawn at half opacity with a dashed
  outline, and an accent bracket joins the track to the track below.
- P43 [agent, MT-7] A matte that cuts nothing has no bracket.
- P44 [owner 2026-10-08, MT-7] On a matte-track clip every Clip sub-tab opens with a note: "Matte
  for the track below (Alpha). Not drawn: its blend mode, drop shadow and reflection have no
  effect.", or "Nothing is behind this matte track, so it cuts nothing." Every control stays live.
- P45 [agent, MT-7] The note shows when every selected clip is on a matte track and those tracks
  share one mode, and it names that mode.
- P46 [owner 2026-10-08, MT-7] On the canvas a matte clip is the topmost hit inside its box.
- P47 [agent, MT-7] There it is selected and dragged like any clip, though it is not drawn.

## Accepted limits
- L1 [agent, MT-5] At a soft matte edge, the overlapping layers inside a cut nest clip show
  through each other: nest opacity's recorded limit (spec §7.3).
- L2 [measured, MT-6] At 3840×2160 every full-frame layer that no matte cuts costs about 0.05 ms
  more a frame than before mattes existed (0.054 ms in the tree). One Alpha matte costs 0.033 ms
  at 1920×1080 and 0.070 ms at 3840×2160, against budgets of 0.50 ms and 2.00 ms.
- L3 [measured, MT-9] Mattes hold memory while they draw: ten matte pairs in one 3840×2160 frame
  hold 149.4 MB, or 232.3 MB in a frame delivered deep. A frame fails only when the Mac cannot
  supply the memory.

## Not wanted
- N1 [owner 2026-10-08, MT-7] A header toggle for the matte: the tag by the name shows it.
- N2 [owner 2026-10-08, MT-7] A keyboard shortcut for a matte.
- N3 [agent, MT-1] A matte as a shader, an expression or a graphics package: effects stay closed
  vocabularies (R5-1), and a graphic on a matte track is called as it is anywhere.

## Open
- Intent: no record says who reaches for a matte or how it must feel. Best reading: a creator who
  wants a title filled with footage, footage in a moving shape, or a grade kept to one area, and
  who mostly asks the Assistant or an agent for it. Is that right?
- The matte was to be "evaluated as a compromise" for video drawn inside a graphic (#240, choice
  7). No record says the owner has used it and judged it; #251 stays iced (2026-12-30).
- MT-1 itself names no owner. The tags of P1 to P3 rest on #240's comment "Owner's choices
  (2026-10-07)" and on `archive/mattes.md`'s list of them.
- MT-2 attributes "the track hidden, a clip's video off" to the owner's choice 5, which names only
  a matte track with no clip; P11 is tagged `agent` for that reason. The owner left it as an
  agent's default on 2026-12-31 (#879).
- The cut clip's shadow following the shape (P15) is in MT-3 ("owner choice 6") and in the
  archive's list, and is missing from #240's own comment of the choices.
- X12 gives every memory limit as a share of the Mac's memory; the mattes have no limit at all
  (P26, L3). Is that the twist the owner meant, at any number of mattes?
- MAT-2 (`docs/manual-checks.md`) still asks the owner to look at the tag as built (P40), which
  they confirmed on 2026-12-31 without a recorded look.
- O2's words were "No fifth header toggle"; the mix has since added a fifth header switch
  (AU-105), and the matte still has none (N1). The menus' order is the P49 line; #839 moves the
  proofs to match.
- MT-6 says "Risk accepted" of L2's cost without saying by whom: an agent's default, left as such
  by the owner on 2026-12-31 (#879).
- `canvas/matte-tracks` says "every export"; `matte_proof.py`'s export rows predate the AV1 and
  VP9 formats, and no record measures a matte in one.
- `designs/adr/mattes.md` predates MT-8, MT-9, PR-1 and PR-19: its "MT-1..MT-7", "The coverage is
  r8" and its memory figures are each amended in spec §11.
- Agent lines nobody was asked about: two matte tracks in a row never combine (P9), no motion blur
  under or on a matte (P19), the order in which nested mattes apply (P29), and where Nest and
  Un-nest put a matte's tracks (P31, P32).
- MAT-1 to MAT-4 (`docs/manual-checks.md`: a matte plays, the chrome reads right, a nested
  dissolve, a 10-bit Luma matte in ProRes): no record says a person has run them.
