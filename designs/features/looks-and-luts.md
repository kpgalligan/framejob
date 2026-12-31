# Looks and LUTs

Covers: Looks and LUTs
Decision records: `designs/spec/11-decisions/grading.md` (GR-1, GR-7, GR-8), `grading-3.md` (GR-16:
the Look section's warning and GR-8's amended risk), `grading-4.md` (GR-37), `hdr.md` (HD-2),
`hdr-2.md` (HD-13 (g), (k)), `deepening-8.md` (#734 (f), #772); `designs/adr/grading.md`;
`archive/grading.md` ("The owner's choices", for choice 5 alone);
`archive/grading-owner-choices.md` (GR5's thirteen choices, GR5b's four points and GR6's eleven
choices as they were put to the owner on 2026-10-10); issue #879 (the owner's answers of
2026-12-31). Held by neighbours and not
restated here: where the look sits among Light, Color, the wheels and the curves, and that a
neutral clip draws as it always did (`grading.md` P3, P42, P43); Show Ungraded taking every look
out of the preview and never out of an export (`grading.md` P60, P62); Paste Attributes carrying
the look and its amount (`grading.md` P57) and a LUT's file travelling with a paste into another
project (`copy-paste-and-paste-attributes.md` P15, P18); an agent's `set_video` reaching clips the
Clip tab does not (`grading.md` P4); the import doors and what a folder brings
(`media-import.md` P1, P2), Relink… and Remove on any row (`media-import.md` P9, P13 to P15); a
LUT consolidated like footage (`consolidate-media.md` P19, P20); a `.cube` as a file's Camera Log
and that use's own Remove button (`source-colour-and-camera-log.md` P14, P23 to P25); a LUT in an
HDR project (`hdr-projects.md` P10); a LUT refused as a background (`backgrounds.md`); a LUT kept
by New Project from Range (`new-project-from-range.md` P15); Show Selection never reaching the
gallery (`qualifiers.md` P51); a look behind a blended clip (`blend-modes.md` P16).

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) puts a finished
colour treatment on a clip in one click and dials it back to taste (`color/looks`), or brings a
grade from another grading tool, a camera maker or a LUT pack as a `.cube` file (`color/luts`); an
agent does both with `set_video`. The owner put both off on 2026-09-15 ("we'll eventually add color
grading and LUT import, but not now"), started them with grading's first tier on 2026-10-09 and
kept them on 2026-10-10 (ADR grading, GR-1). What the owner chose was about eight looks of Frame
Job's own, with LUT import as "how a person gets more" (`archive/grading.md`, choice 5). How a
look must feel, and whether these eight are the right eight, are not recorded; see Open.

## Promises

*The eight looks*

- P1 [owner 2026-10-10, GR-1] Looks and `.cube` LUT import are part of grading's first tier, which
  was built as a trial and kept on the owner's verdict.
- P2 [owner 2026-10-09, archive/grading.md (choice 5)] The built-in looks are about eight, Frame
  Job's own, built from the same building blocks as the tone controls. Importing a LUT is how a
  person gets more.
- P3 [owner 2026-10-10, GR-7 choice 1, as recommended] The eight are Warm, Cool, Teal & Orange,
  Vivid, Faded, Vintage, Dramatic and Black & White, in that order in the gallery and the menu.
- P4 [owner 2026-10-10, GR-7 choice 1, as recommended] Each look is fixed values of Color and
  Light plus a tint pushed into the shadows, the highlights or both: the numbers of the table
  that was put (GR-7's table), Frame Job's own.
- P55 [agent, GR-7] The list is closed: a new look is added at its end, and the order never
  changes.
- P5 [owner 2026-10-10, GR-7 choice 2, as recommended] A look has an Amount from 0 to 100 %, and
  100 % is the default.
- P6 [agent, GR-7] At 0 % the look stays on the clip and draws nothing, so it can come back at any
  amount.
- P7 [owner 2026-10-10, GR-7 choice 3, as recommended] Correct first, then the look: a look acts
  after the clip's own corrections and before the point filters and opacity. (`filters.md` names
  those filters: Sepia, Noir, Vignette and Invert.)
- P8 [owner 2026-10-10, GR-7 choice 3, as recommended] On an adjustment clip the look does the
  same to everything drawn behind the clip. (What else an adjustment clip does with its grade is
  the entry Adjustment clips'.)
- P9 [agent, GR-8] A clip holds one look at a time: a built-in look replaces a LUT, and a LUT
  replaces a built-in look.
- P10 [agent, ADR grading] A look draws the same in the preview, a rendered frame and an export.

*The Look section and its gallery*

- P11 [owner 2026-10-10, GR-7 choice 5, as recommended] Look is a section of the Clip tab's Color
  sub-tab, closed until opened.
- P12 [owner 2026-10-10, GR-7 choice 6, as recommended] The gallery is a 3 × 3 grid, None first and
  then the eight, each tile a thumbnail with its name under it. The look every selected clip
  shares is outlined.
- P13 [owner 2026-10-10, GR-7 choice 6, as recommended] Under the gallery an Amount row shows only
  when every selected clip has a look, with 0, 25, 50, 75 and 100 % as quick values. The header
  reads "Warm 80%", "none" or "mixed", and Reset removes the look.
- P14 [owner 2026-10-10, GR-7 choice 7, as recommended] A tile shows what clicking it would give:
  the real frame at the playhead when the playhead is inside the first selected clip, else that
  clip's first frame, with the tile's look on every selected clip.
- P15 [owner 2026-10-10, GR-7 choice 7, as recommended] Tiles are drawn by the renderer
  `render_frame` uses. They refresh 0.3 s after
  the selection, the project or the playhead stops changing, never during playback, and only while
  the section is open.
- P16 [owner 2026-10-10, GR-7 choice 8, as recommended] A click on a tile sets that look and keeps
  each clip's amount, 100 % for a clip that had none. None removes the look. Either is one undo
  step for every selected clip.
- P17 [owner 2026-10-10, GR-7 (b), as described] A thumbnail renders the click's own edit, so every
  tile is drawn at the amount each clip would keep. Thumbnails ignore Show Ungraded, as an export
  does.
- P18 [owner 2026-10-10, GR-7 (b), as described] When the selected clips differ no tile is
  outlined, None is outlined when no selected clip has a look, and the header reads "mixed" when
  the looks or the amounts differ.
- P19 [agent, GR-7] The undo step is named "Look" for a tile, None, Reset and every menu item, and
  "Amount" for the Amount row.
- P20 [owner asked 2026-12-28, #734] A tile draws a reversed clip reversed and a cut-out clip cut
  out, as the frame it stands for does.

*Clip ▸ Look*

- P21 [owner 2026-10-10, GR-7 choice 9, as recommended] Clip ▸ Look does what the gallery does:
  the eight, then None, with a checkmark on the look the clips share and no keyboard shortcut. A
  choice is one undo step.
- P22 [owner 2026-10-10, GR-7 (b), as described] The menu puts a dash on each item that some but
  not all of the clips carry; for None, that is a clip with no look.
- P23 [agent, #772] The menu speaks for the selected clips that take a grade (video, image, still
  and adjustment clips) and whose picture is on, and is off when there is none. Other selected
  clips are left alone. The Look section keeps a clip whose picture is off, and its tiles and
  Import LUT… still work on it (`editor-window.md` P24).
- P24 [inferred] The gallery and the menu offer no look for a text, shape, graphic or nest clip.
  The way to put a look over one, or over several clips at once, is an adjustment clip above it.

*Animating a look*

- P25 [owner 2026-10-10, GR-7 choice 11, as recommended] Amount animates like any number, so a look
  fades in by animating Amount from 0. A change to another look never blends: it switches at the
  action's end.
- P26 [owner 2026-10-10, GR-7 (b), as described] With an action selected a tile, None and Clip ▸
  Look still change the clip's own look. Only the Amount row writes the action's end.
- P59 [owner 2026-12-31, #879] With an action selected the Look section hides Reset, and shows
  Clear when the action animates the Amount, as other sections do. (The app's way stands; the
  record, which listed Reset among the controls that change the clip's own look, is corrected.
  Accepted as recommended.)
- P27 [agent, GR-7] Naming a different look at an action's end is an agent's alone
  (`set_action_end`): the gallery cannot (X3 runs one way). An end that names a look without
  saying which, on a clip with no look, draws no look and keeps the end's other values.

*A LUT is a file of the project*

- P28 [owner 2026-10-10, GR-8 choice 2, as recommended] An imported LUT is media, like a video
  file: a row of the Media tab, read where it lies (X8), relinked like footage, and never placed on
  the timeline as a clip.
- P29 [owner 2026-10-10, GR-8 choice 2, as recommended] Its row has a cube icon, the word "LUT"
  and no thumbnail. It cannot be dragged to the timeline, Insert and Overwrite at Playhead are
  off for it, and Reveal in Timeline selects the clips whose look it is.
- P30 [agent, GR-8] `add_clip`, `insert_clip` and `overwrite_clip` refuse it in a sentence that says
  what to do instead: "media 7 is a LUT: apply it as a look (set_video {look: {kind: "lut",
  media: 7}}), it is not placed as a clip".
- P31 [owner 2026-10-10, GR-8 choice 1, as recommended] A `.cube` comes in through File ▸ Add
  Media…, a drop on the Media tab or `import_media`, without being applied. Import LUT…, under the
  gallery, imports one and applies it to the selected clips as one undo step, "Import LUT".
- P32 [agent, GR-8] Import LUT… reuses a file the project already has and never adds it twice. A
  file Frame Job cannot read shows its sentence and changes nothing. With an action selected it
  writes the clip's own look, as a tile does.
- P33 [inferred] A file whose name ends in `.cube`, in any letter case, counts as a LUT. A LUT
  relinks only to another `.cube`. The Media tab's Unused only leaves out a LUT that a clip's look
  or a file's Camera Log uses.

*A LUT as a look*

- P34 [owner 2026-10-10, GR-8 choice 3, as recommended] Every LUT in the project is offered in an
  Imported group under the gallery's grid, a tile each, named after its file without `.cube`, and
  in Clip ▸ Look after the eight and before None.
- P35 [agent, GR-8] They are listed in the order they were added, whatever the Media tab's sort or
  search. A LUT whose file is missing keeps its tile and its item. Two LUTs with one name show two
  tiles with that name, and the header of a LUT look reads "<name> 80%".
- P36 [owner 2026-10-10, GR-8 choice 4, as recommended] A LUT on a clip is a look: it has the
  look's own Amount (100 % by default, animatable), and a change of LUT inside an action switches
  at its end.
- P37 [owner 2026-10-10, GR-8 choice 8, as recommended] A LUT is applied where a built-in look is,
  to the picture's encoded values, which is what camera and creative LUTs expect.
- P38 [owner 2026-10-10, GR-8 choices 7 and 8, as recommended] Between the table's points Frame
  Job interpolates trilinearly. Table values outside 0 to 1 are accepted and held to 0 to 1 when
  drawn.
- P39 [measured, ADR grading] A 33-point LUT drawn by Frame Job is within 2 levels of ffmpeg's
  `lut3d` on the same frame (the same frame with no LUT differs by 56).
- P40 [agent, GR-16] The Look section warns, and stops nothing, when a selected clip's look is a
  LUT and its file has a Camera Log (`source-colour-and-camera-log.md` P26) or the project is HDR
  (`hdr-projects.md` P10). A built-in look brings up neither warning.

*What Frame Job reads*

- P41 [owner 2026-10-10, GR-8 choice 7, as recommended] Frame Job reads 3D LUTs in a text `.cube`
  file with a `LUT_3D_SIZE` from 2 to 65. Anything else is refused by name, never guessed at:
  "“Film.cube” is not a LUT Frame Job reads: line 2: LUT_3D_SIZE 200 is outside 2–65."
- P42 [owner 2026-10-10, GR-8 choice 7, as recommended] It reads past `TITLE`, `#` comments, blank
  lines, Windows line endings and a UTF-8 byte order mark, and accepts the default `DOMAIN_MIN`,
  `DOMAIN_MAX` and `LUT_3D_INPUT_RANGE` lines.
- P43 [owner 2026-10-10, GR-8 choice 7, as recommended] Refused: a 1D LUT, a size outside 2 to 65,
  a domain or input range that is not the default, any other keyword, a keyword after the table,
  a table too short or too long, a value that is not a number, and a file that is not text or
  is over 32 MB (the choice's figure).
- P56 [agent, GR-8] The size limit the app holds is 32 MiB (33,554,432 bytes), and a value must
  be a finite number. A refused file stays out of the project.

*A missing, changed or removed LUT*

- P44 [owner 2026-10-10, GR-8 choice 5, as recommended] A clip whose LUT is missing draws without
  the look, with no slate over the footage. The Media tab marks the file missing, the Missing
  media sheet lists it when the project opens, and a relink brings the look back.
- P45 [owner 2026-10-10, GR-8 choice 5, as recommended] A `.cube` changed on disk is read again
  the next time a frame is drawn, with nothing to import again.
- P57 [agent, GR-8] A missing LUT's tile shows the frame without the look.
- P46 [inferred] A file that is there but can no longer be read as a LUT has no missing badge, and
  the look does not draw until the file is fixed or relinked. The look stays on the clip
  throughout.
- P47 [owner 2026-10-10, GR-8 choice 6, as recommended] Removing a LUT that clips use asks first,
  counting them: "It is the look of N clips, which keep their place and lose the look." The clips
  stay, and the removal can be undone.
- P48 [agent, GR-37] The question's button names what it clears: Remove and Clear Looks when the
  LUT is only a look.
- P49 [agent, GR-8] A LUT counts as used by every clip whose own look it is, on the timeline and
  in every nest. `remove_media` refuses naming them ("media 7 is the look of clip 3; pass
  with_clips: true to remove it and clear their looks"), and with `with_clips` clears those looks.

*With an agent*

- P50 [owner 2026-10-10, GR-7 choices 12 and 13, as recommended] A look has no tool of its own:
  `set_video` sets it with `look: {kind, amount}` and removes it with `look: null`. A new kind
  keeps the clip's amount, and a clip with no look gets 1.
- P51 [agent, GR-7] The kinds are `warm`, `cool`, `teal_orange`, `vivid`, `faded`, `vintage`,
  `dramatic` and `black_white`. An unknown kind is refused naming them, and an amount with no kind
  on a clip that has no look is refused.
- P52 [owner 2026-10-10, GR-7 choice 2, as recommended] An amount outside 0 to 1 is refused, never
  pulled to the limit (X1).
- P58 [agent, GR-7] The refusal is the rule's sentence (`video.look.amount must be between 0 and
  1, not 1.5`). An action's end is held to the range as it plays.
- P53 [agent, GR-8] A LUT is `{kind: "lut", media: <id>}`, the id `import_media` answered. `media`
  is required with `lut`, refused with any other kind, and must name a LUT of the project, each in
  its own sentence. `add_media` refuses a LUT row that carries video, audio, alpha or a duration.
- P54 [owner 2026-10-10, GR-7 choice 10, as recommended] The chroma-key eyedropper takes the look
  off while it picks, as it does Light and Color.

## Accepted limits
- L1 [agent, GR-8] A LUT made for log or linear footage draws wrong as a look unless the clip's
  picture is what the LUT expects. Since GR-16 a file's Camera Log converts log footage first and
  the Look section warns in that one case (P40); otherwise nothing warns.
- L2 [agent, GR-8] An action's end that names a LUT is not checked against the project, and
  removing the LUT leaves that end alone. Once such an action ends the clip draws no look.
- L3 [agent, ADR grading] A built-in look is defined at 33 points a side. Whether a finer one is
  worth having was not measured. An imported LUT keeps its own size.

## Not wanted
- N1 [owner 2026-10-10, GR-7] Night as the eighth look: the eighth is Black & White.
- N2 [owner 2026-10-10, GR-7 choice 4, as recommended] A split-tone control of its own, as a row
  of Light: split tone lives only inside looks.
- N3 [owner 2026-10-10, GR-8 choice 3, as recommended] A separate picker for LUTs: the gallery and
  the menu list them.
- N4 [agent, ADR grading] Core Image's photo effects as the looks: not Frame Job's own. Nothing of
  Concat's is used either (the Concat rule, GR-7).

## Open
- Intent: how a look must feel, and whether these are the right eight, are in no record. Best
  reading: the door to colour for someone who is not an editor, one click and one slider, with
  Light, wheels and curves for those who want them. Is that right? (`grading.md` asks the same of
  grading as a whole.)
- GR-7 said the eight's numbers were "tuned by the owner by eye at GR7". On 2026-12-31 the owner
  had the record corrected to their actual words at the verdict, "T1 and T3 look good to me" (T3
  is a built-in look); no tuning is recorded (#879). Whether the numbers in the line P4 are
  final, or still to be tuned, was not asked.
- The owner's trial of a LUT used test LUTs, not one of the owner's own ("LUT worked", GR-1), and
  GRD-4, GRD-5 and GRD-6 (the gallery, a LUT in the Media tab, imported LUTs) have no reported run.
- The thirteen and eleven choices as they were put to the owner are now in the repository
  (`archive/grading-owner-choices.md`, copied in on 2026-12-31 at the owner's word, #879), and
  the lines whose content is one of them are tagged the owner's, dated as the lists are: the P4,
  P8, P15, P29, P38, P42, P43, P45 and P52 lines joined those already tagged. What stays `agent`
  is what the lists do not hold (the P6, P9, P19, P27, P30, P49, P51, P53 and P55 to P58 lines
  among them). GR-8's "How GR6b reads choices 1 and 3" says of itself "decided, not asked"; the
  lines P32 and P35 rest on it and nobody was asked.
- `speed-ramps.md` records, for the Speed section, the disagreement the P59 line settles for the
  Look section (Reset with an action selected).
- GR-8 writes the size limit as "32 MB"; `color/luts` writes 32 MiB, which is what the app does
  (33,554,432 bytes).
- `color/looks` and `color/copy-a-grade` say a person cannot save a look of their own and Frame
  Job cannot write a grade out as a `.cube`. No record turns either down; `grading.md` asks the
  same under Open. `color/luts` also has the owner's "refuse rather than guess" covering 1D LUTs,
  with no record saying whether reading them is wanted later.
- Only `color/luts` states the lines P33 and P46 and the undo name "Remove Media" for a removal
  that clears looks; no decision record was found for them.
- In an HDR project a built-in look keeps its Rec. 709 numbers (HD-13 (g)) and brings up no
  warning, while a LUT does (P40). No record says a person has judged a built-in look in HDR.
