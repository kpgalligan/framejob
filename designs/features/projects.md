# Projects, saving and undo

Covers: Projects, saving and undo
Decision records: spec §1 (the opening flow), §3 (the title bar, the Welcome window), §5.5 (undo),
§5.6 (the package, the format's versions, the save); spec §11 `deepening.md` (#40), `deepening-2.md`
(#178), `deepening-3.md` (#231, #234), `deepening-6.md` (#743 with #742), `deepening-7.md` (#736
(c)), `word-captions.md` (W-12, the newer-format sentence) and, owned by other entries,
`assistant.md` (AI-7, AI-21: what the Assistant asks before or cannot call) and `deepening-7.md`
(#831, a save's `graphics/` files). `foundations.md` holds one line for this entry (media is
referenced, not copied), and the ADRs `roadmap-01-m1-m3.md` and `roadmap-02-ten-phases.md` hold no
project decision: milestone 12, "Files", is spec §10.

## Intent
"The opening flow is the point" (spec §1): opening a movie makes an untitled project sized to it,
with the file as the first clip on Track 1, ready to cut, and Save writes a `.framejob` package
next to the source. After the first save a project keeps itself on disk, so a person can "try
things without worrying about losing it" (`getting-started/undo-and-saving`), and the rest is the
Mac's own document behaviour. An agent opens, saves and closes projects through tools that never
ask (X3). Who chose the Mac's document model, and what an unsaved project is owed, are in no
record; see Open.

## Promises
- P1 [agent, spec §1] Opening a movie (File ▸ Open…, the Welcome window, a drop on the Dock icon,
  Open With, `open_project`) makes an untitled project at the movie's size and frame rate with the
  file as the first clip on Track 1. Its first Save writes a `.framejob` package next to the source.
- P2 [inferred] A sound file opens as a 1920 × 1080, 30 fps project, a picture at its own size and
  30 fps as a 5-second clip, and File ▸ New Project as a blank 1920 × 1080, 30 fps project with one
  empty track, named "Untitled Project", with no dialog. A save never writes over the source file.
- P3 [inferred] A project made from a file opens already counted as changed, so Close asks to save
  it even untouched. A blank untitled project with no changes closes without asking, and a saved
  project writes its changes and closes without asking.
- P4 [inferred] Once saved, a project autosaves in place as Mac documents do, and the File menu
  carries the Mac's Duplicate, Rename…, Move To…, Revert To and Share. A project never saved has
  no package to write to.
- P5 [agent, spec §3] The window's subtitle reads the canvas size, the frame rate and, while
  changes are unwritten, the word `edited` (`1920 × 1080 · 30 fps · edited`).
- P6 [agent, spec §5.6] A project of any earlier format version opens, and the next save writes
  the current one. A damaged project, or one with a value out of range, fails to open naming the
  problem, and a failed open never rewrites the package.
- P7 [agent, W-12] A project saved by a newer build is refused: "project format version N is newer
  than this build understands (version M); update Frame Job to open it".
- P8 [agent, spec §5.6] A package holds `project.json`, `cache/` (rebuilt when missing, never
  needed to open), `media/` (only after Consolidate Media) and `graphics/`. Every save, autosaves
  included, writes the new package beside the old one and swaps it in.
- P9 [agent, spec §5.6] A project holds at most 4,096 clips, 64 tracks, 1,024 markers and 1,024
  media files, with nests 8 deep; one past a cap neither saves nor opens.
- P10 [owner 2026-12-22, #743] File ▸ Duplicate copies the footage a package holds into the new
  project, as a clone where the disk can, and the copy points at its own files. An open project
  whose package is renamed or moved keeps its media found.
- P11 [agent, #743] Save As carries the footage the same way. A Save As over another package whose
  `media/` holds a file the project uses is refused naming it, and an unsaved duplicate with its
  own footage refuses to lend it to another project until its first save ("… Save it first.").
- P12 [inferred] Revert To goes back to the last saved version or an earlier one and drops the
  changes since; the playhead returns to the start and the selection and the range are cleared.
- P13 [agent, spec §3] The Welcome window offers Open Video…, New Project, New Recording… and the
  recent projects.
- P14 [inferred] The Welcome window shows when Frame Job starts with nothing to open and on a Dock
  click with no window open, lists five recents, and goes when a project window comes up. Closing
  the last project leaves Frame Job running and does not bring it back.
- P15 [inferred] A file dropped on the Welcome window, the Dock icon or a project window outside
  the Media tab opens as a project of its own and is never added to the open one. Opening a saved
  project that is already open brings its window forward.
- P16 [agent, #234] `open_project` answers when the file is read and asks nothing. A file already
  open answers `already_open: true`; one a person is still opening ends as the same single project,
  or after 30 s is refused: "… is being opened in a window; call open_project again once it has
  opened."
- P17 [owner 2026-09-30, #40] `close_project` closes a project as File ▸ Close does and never
  writes it: with unsaved changes it is refused unless `discard: true`. `open_project` closes
  nothing, and `save_project` with a path another open project holds is refused.
- P18 [agent, #40] `close_project` is refused while the window has a sheet up, whatever `discard`
  says. `new_project` with a path another open project holds, or one a window is still opening
  (#234), is refused before anything is created; a save to the project's own path is a plain save.
- P19 [inferred] `save_project` needs a path the first time, adds `.framejob` when it is missing
  and answers only once the package is on disk. It and `new_project` replace a file at the path
  that no open project holds, without asking.
- P20 [inferred] Each project keeps its last 32 undo steps and a new edit clears what could be
  redone. The Edit menu names the step, and `undo` and `redo` answer its name and are refused when
  there is none.
- P21 [owner 2026-12-30, #425] An unsaved project that is restored at the next launch comes back
  with its media. (Accepted as recommended; not yet built: #425 is a case where the media is
  missing.)

## Accepted limits
- L1 [agent, #178] A cache file written while a save is in flight can be lost for the session:
  filmstrip frames between a save's listing and its swap leave holes in the strip until the next
  open, and a save that never completes holds cache writes for 120 s. A cache is never needed to
  open, and a first save, a Save As, a rename or a move asks for the media caches again (#736).
- L2 [agent, #743] A first save of an untitled project with no footage of its own does not ask
  again for a sound render still under way (a ramp, an isolated voice, a voice effect), so the
  package lacks that file until the next edit; playback and export still find it (#570).
- L3 [agent, #743] On a disk that cannot clone, Duplicate and Save As wait while every file is
  copied. A project that points into another package's `media/` loses that footage when the other
  package moves, and a package an older build duplicated without its footage cannot be repaired.
- L4 [agent, #231] An agent's `open_project` shows no progress and cannot be cancelled, and every
  other tool call waits until it answers.
- L5 [owner 2026-10-09, session note no-real-use-yet] Frame Job is not yet in real work, so a fix
  that leaves files made before it wrong builds no repair for them. P6's format rule still holds.

## Not wanted
- N1 [owner 2026-09-30, #40] `open_project` closing the agent's previous project: the owner chose
  a `close_project` tool, option A of the issue, and `open_project` stays as it was.
- N2 [agent, #40] A `close_project` that saves first: the tool never writes the package, and under
  autosave in place `discard` loses only what was not yet autosaved.

## Open
- Intent: no record says who chose the Mac's document model (autosave in place, versions,
  Duplicate in place of Save As) or why; milestone 12 lists "autosave" and nothing more. Best
  reading: a saved project should never lose work and should behave as any Mac document. Is that
  right, and is 32 undo steps (P20, on a page only) the wanted depth?
- What an unsaved project is owed is undecided, and the pages and records disagree.
  `projects/start-a-project` says it "exists only in its window until you save it" and
  `projects/save-and-revert` that it "has no package to write to"; #743 (c), G-14 and #831 (b)
  have macOS autosaving an untitled project elsewhere and restoring it at the next launch.
  P21 makes the restored draft's media a promise; the two pages still say otherwise.
- Spec §5.2a says the file reader "opens what a newer build wrote (§5.6)"; W-12,
  `projects/open-a-project` and the reader itself refuse a newer format version (the newer-build
  line under Promises). The spec sentence is the stale one.
- The title bar says the state twice, "· edited — Edited" (#695): the subtitle's word is the
  record's (spec §3, the chrome handoff) and "— Edited" is macOS's. The pages add that the close
  button shows no dot, which only a code comment records. Which one should say it?
- `MAP.md` and spec §9 list Save As… and Revert to Saved, the items the app builds; the pages
  describe Duplicate and Revert To ▸, which macOS puts in their place. No record says which a
  person sees, or decides Rename…, Move To… and Share.
- A save keeps only `project.json`, `cache/`, `media/` and `graphics/`: `reference/framejob-package`
  says any other file put inside a package is dropped at the next save, autosaves included. No
  record decides it. Is losing a person's own file there wanted, with nothing said?
- An agent's `save_project` and `new_project` replace a file at the path with no question (the
  `save_project` line under Promises, on `mcp/tools-projects` only). X3 rules out asking; is a
  refusal wanted when the path holds another project?
- `projects/open-a-project` says Frame Job cannot read or write another editor's project, or an
  XML, EDL or AAF timeline. No record says whether that is not wanted or deferred.
- The owner's "no real use yet" (2026-10-09, the line L5) is not in a repo document.
- The owner's choice of `close_project` (2026-09-30) is in issue #40's comment only; spec §11 #40
  does not name the owner. The record of #743 names the owner for Duplicate's footage and a moved
  package only; Save As, the refusals and the limits there are the implementer's.
- The cache limits of a save (#178) carry "(…; the owner, 2026-10-01)" in the record, with no
  sentence saying the owner accepted them, so the line L1 is tagged `agent`.
- No record says a person has checked a quit and reopen, a Revert To, or a Duplicate of a
  consolidated project by hand; the proofs drive `package_command` and `save_project`.
