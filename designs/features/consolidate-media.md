# Consolidate Media

Covers: Consolidate Media
Decision records: spec §5.6 ("Consolidate Media": the rules it follows), §4.3c (the Media tab's
button, the progress sheet), §7.9e (the tool); spec §11 `foundations.md` ("Media is referenced,
not copied … Consolidate is M3"), `deepening-7.md` (#832 (c)), `deepening-6.md` (#743 (b), (d),
(g), with #742) and `grading.md` (GR-8, choice 2: a LUT's row). Owned by other entries and read
here: `creator-jobs-6.md` (CU-51, CU-52) and `deepening-8.md` (#775) for cursor files,
`deepening-2.md` (#228-O) and #226 for the copies Frame Job makes, `assistant.md` (AI-7),
`recording.md` ("The file lives in"). ADRs `roadmap-01-m1-m3.md` (it landed in milestone 3) and
`remaining-closed.md` §2a (the caches). Issue #897 holds the owner's answer of 2026-12-31 on free
space.

## Intent
A project points at its footage where it lies (X8). Consolidate Media is the one command that
copies it in: every file the project references goes into the `.framejob` package, "so the package
becomes the whole edit and survives the footage being moved or deleted" (spec §5.6), to hand over,
to move to another Mac or to back up (`projects/consolidate-media`). It may be stopped or fail part
way and "the project still opens" (spec §5.6). Who asked for it, and whether a person who is not
an editor (`MAP.md`) should ever have to run it by hand, are in no record; see Open.

## Promises
The command
- P1 [agent, spec §5.6] File ▸ Consolidate Media…, and Consolidate… at the foot of the Media tab,
  copy every file the project references into the package's `media/` folder and point the project
  at the copies. The package then opens with the originals moved or deleted.
- P2 [inferred] Every file in the media list is copied, whether a clip uses it or not. Both
  commands are off while the project has no media.
- P3 [agent, spec §5.6] An untitled project has no package, so the command offers the Save that
  makes one and never invents a destination.
- P4 [inferred] That offer reads "Save this project first?" with Save… and Cancel. After the save
  the command carries on where it left off, and cancelling the Save panel stops it.
- P5 [agent, spec §5.6] Names are made unique inside `media/` (`intro.mov`, `intro-2.mov`), two
  rows that resolve to one file share one copy, and a file already inside `media/` is never copied
  again.
- P6 [inferred] Names are compared without regard to case, and a name already in the `media/`
  folder counts as taken.
- P7 [agent, spec §5.6] Nothing is pointed at a copy until that copy is on disk. A failure or a
  Cancel part-way leaves the rest pointing at the originals, and the project always still opens.
- P8 [agent, spec §4.3c] The copying runs behind a progress sheet with a Cancel.
- P9 [inferred] The sheet is titled "Consolidating Media" and shows a bar, a line such as "Copying
  4 files (2.1 GB) into the package…" (or "Relinking 2…" when only links need correcting) and the
  file being copied. Cancel stops between files ("Stopping…"); running the command again copies
  the rest.
- P10 [inferred] When it ends the sheet reports and offers Show in Finder, which shows the
  package's `media` folder and closes the sheet, and Close. The report says "Copied 4 files
  (2.1 GB) into the package." or "No files needed copying.", "Stopped before the rest." after a
  Cancel, and "2 files could not be copied." with the first file's reason underneath.
- P11 [inferred] A missing file is left alone and named, up to three: "1 missing file was left
  alone — relink intro.mov."
- P12 [inferred] With nothing to do no sheet opens. An alert reads "Nothing to consolidate." and
  why: "Every file this project uses is already inside the package.", or "Every file this project
  can find is already inside the package. 2 missing files need relinking first."
- P13 [inferred] The changes to the project are one undo step, "Consolidate Media". Undo points
  the project back at the originals and leaves the copies in the package, so consolidating again
  makes second copies (`intro-2.mov`).
- P14 [inferred] Nothing checks for free space first. A copy that runs out of room is reported
  with the files that could not be copied, and those keep pointing at their originals. (Until
  P31 is built.)
- P31 [owner 2026-12-31, #897] Consolidate Media checks free space first and refuses, as a WebM
  copy does. (Accepted as recommended. Not yet built.)
- P15 [owner asked 2026-12-28, #832] The sheet follows an edit made under it (X10): a file
  relinked or removed while it copied keeps that change, is counted in the report ("1 file was
  relinked or removed meanwhile and left alone.") and the copy made for it is removed.
- P16 [agent, #832] It never writes over a file that took one of its names in the package
  meanwhile; that copy is a failure in the report.
- P17 [agent, #743] When the package moved while it copied, the project is pointed at the copies
  where the package now is.

What is copied
- P18 [owner 2026-12-30, #226] For a file Frame Job plays from a copy of its own making,
  Consolidate carries the copy into the package, not the original it was made from. The package's
  `cache/`, `media/` and `graphics/` stay as they are. (Which files those are and where the copy
  lives before: `media-import.md` P32. The name and the tooltip after: `webm-matroska-ffmpeg.md`
  P16, P17.)
- P19 [owner 2026-10-10, GR-8] A LUT is consolidated like footage. (Accepted as recommended. That
  it is a row of the media list, read where it lies: `looks-and-luts.md` P28.)
- P20 [inferred] A LUT is copied used or not, and the looks and Camera Logs that use it then read
  the copy in the package.
- P21 [agent, CU-51] A screen recording's cursor file goes in beside its movie, and counts as a
  file copied. Its rules, the missing ones and the alert that names them are `recorded-cursor.md`
  P16 and P17; the recording itself is carried in like any file (`screen-recording.md` P14).
- P22 [agent, remaining-closed §2a] Consolidating rebuilds no filmstrip and no waveform: a cache
  is current for the copy as it was for the original.

A package that moves
- P23 [agent, spec §5.6] Opening a package points any media it cannot find at the file of the
  same name in its own `media/` folder.
- P24 [agent, spec §5.6] That repair is no edit: it makes no undo step and does not mark the
  project as changed.
- P25 [inferred] It shows no sheet. A file outside the package that Frame Job can still find is
  never touched, even when a file of the same name sits in `media/`, and anything still missing
  brings up the Missing media sheet.
- P26 [agent, #743] A consolidated package copied, moved or renamed in the Finder while it is
  closed opens on its own copies. Duplicate, Save As and a move of an open project are
  `projects.md` P10 and P11.

An agent
- P27 [inferred] `consolidate_media` does the same work with no sheet (X3). It answers `copied`,
  `bytes`, `directory` and `summary`, with `failures`, `missing` and `missing_cursors` when there
  are any. When every file it can find is already inside it answers `copied: 0` and a `note`
  saying why, and makes no undo step.
- P28 [inferred] The tool is refused on a project never saved ("… Call save_project with a path
  first."), on one with no media ("This project references no media files.") and when nothing
  could be copied, the report being the refusal.
- P29 [inferred] The tool shows no progress and has no Cancel, and Frame Job's own window does
  not respond until the copy is done.
- P30 [agent, AI-7] The Assistant asks the person before it runs the tool, naming where it
  writes (`assistant.md` P29).

## Accepted limits
- L1 [agent, #743] A package moved in the middle of the copying (P17) is read from the code, not
  proved by a run: a clone finishes too fast to time.

## Open
- Intent: no record says who asked for Consolidate Media or what it must feel like; it is a line
  of milestone 3. `MAP.md` says Frame Job is for someone who is not an editor: should that person
  have to know a project points at files elsewhere, or should Frame Job offer to consolidate (at
  a save, at a hand-over) on its own? X8 says media stays where it is until Consolidate.
- The page tells a person they can "back it up and delete the originals", and
  `reference/framejob-package` that `media/` "may be the only copy". No record says a consolidated
  package is meant as the archive, or how much it must then be trusted (a verified copy, a check
  before the originals go).
- For #897's fix, not decided: the refusal's sentence (the WebM copy's is
  `webm-matroska-ffmpeg.md` P6) and what `consolidate_media` answers.
- Undo leaves the copies behind and a second run makes `intro-2.mov` beside `intro.mov` (a page
  only). Should undo remove the copies it made, or a second run take up a copy that is already
  there?
- Nothing ever removes a file from `media/`: `projects/remove-media` says a removed file's copy
  stays in the package. Is a package that only grows wanted, or should removing the media, or
  some clean-up, take the copy out?
- Unused files are copied too (a page only). Copying only what a clip uses was never put to
  anyone; the page tells the person to remove what they do not need first.
- An agent's `consolidate_media` holds Frame Job's window until the copy ends, with no progress
  and no Cancel; only a code comment says so, and no record accepts it. An agent's `open_project`
  was taken off the main thread for the same complaint (#231). Is the same wanted here?
- The owner's line on what is carried for a copied file is in issue #226's comment and in
  `media-import.md` only; spec §11 has no #226 entry. #228-O's entry says the same of a WebM copy
  ("Consolidate still copies the `.mov`", Q2).
- `projects/media-analysis` says consolidating keeps the analysis caches and CJ-22 says a
  consolidate invalidates them; `media-analysis.md` holds the question under its Open.
- No record says a person has consolidated a project, moved the originals away and opened it
  again; `roadmap-01-m1-m3.md` records that it worked when it landed. `docs/manual-checks.md` has
  the rows since 2026-12-31 (PB-24 to PB-26), with no run recorded.
