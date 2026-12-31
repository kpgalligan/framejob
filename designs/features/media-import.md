# Media import and the Media tab

Covers: Media import and the Media tab
Decision records: `designs/spec/11-decisions/foundations.md` ("Media is referenced, not copied",
"No left panel"); the deepening series, `deepening.md` (#63), `deepening-2.md` (#216),
`deepening-5.md` (#497, #534), `deepening-7.md` (#741, #832 (f) and (i)) and `deepening-8.md`
(#774, #776, #792); `hdr-3.md` (#487);
`precision-2.md` (PR-6); `creator-jobs-14.md` (TX-45); spec §4.3c, §5.6, §6a, §6c and §7.7;
`designs/adr/roadmap-02-ten-phases.md` (phase 8: the find band, "is this media used")

## Intent
A person brings movies, sound, pictures and LUTs into a project and finds, places, removes and
relinks them from one list in the inspector; an agent does the same through four tools. The records
support three aims: files are read where they are, so nothing is copied (X8); a project opens
whatever has gone missing (spec §5.6); and a relink is "the recovery path for moved media", which
must not become a refusal (#63). Who it is for and how it must feel are not recorded; see Open.

## Promises
- P1 [agent, spec §7.7] File ▸ Add Media… (⇧⌘I), a Finder drop on the Media tab and `import_media`
  put files in the media list, never on the timeline. The panel lists movies, M4A, MP3, WAV, AIFF,
  PNG, JPEG, HEIC and `.cube`; a drop and the tool try any file.
- P2 [agent, #497] A folder dropped on the Media tab or given to `import_media` adds the media files
  directly inside it, one level down, in Finder name order, and a drop is one undo step ("Add 2
  Media Files"). Subfolders, packages, hidden and non-media files are left out with no alert; the
  tool lists them under `skipped`.
- P3 [agent, #497] A folder that cannot be read says "Nothing in Shoot was added: it could not be
  read.", as the drop's alert, with the rest of the drop still added, and as the tool's refusal. A
  folder with nothing to add says nothing on a drop and is refused by the tool.
- P4 [inferred] One file that will not read does not stop the others: an alert names it ("Could not
  read *file*.", "*file* has no video or audio the app can open.", or "Timed out reading *file*."
  after 30 seconds) and the rest are added.
- P5 [owner 2026-10-02, #216] A video is added only if its first frame decodes on this Mac.
  Otherwise nothing is added and the sentence names the codec ("*file* is AV1 video, which needs an
  M3 or later Mac.", VP8, VP9 Profile 1 or 3), with no ffmpeg offer. Damaged data in a codec this
  Mac decodes still imports.
- P6 [agent, #534] A file already in the list adds nothing. A path is stored and compared exactly as
  given, so `A.mov ` and `A.mov` are two files, and a blank one is the error `media path must not
  be empty`.
- P7 [agent, spec §5.6] A project holds at most 1,024 media files.
- P8 [agent, spec §5.6] A project opens even when its files are gone: their clips keep their place
  and show a slate, silent, in the preview and in an export (#336), and their rows wear "missing".
- P9 [agent, #63] Relink…, from a row's menu, the Missing media sheet or `relink_media`, reads the
  new file as an import does: the row takes its length, size, frame rate and flags and keeps its
  Camera Log. A file of another kind is refused. It works on a file that is not missing too.
- P10 [agent, #63] A clip that runs past a shorter new file's end is shortened to end with it, on
  the timeline and in every nest; one that starts past the end becomes one frame. Nothing else on
  the clip changes and nothing else moves. Shortening was chosen over refusing (X1).
- P11 [inferred] In the Missing media sheet, Locate… for one file fills the other rows by name from
  that file's folder only. Relink applies every located file as one undo step, "Relink Media"; the
  rest stay missing. `relink_media` takes one file and searches no folder.
- P12 [owner asked 2026-12-28, #832] The Missing media sheet drops the row of a file an agent
  relinked or removed, and closes with the last. A relink lands only on an entry that still names
  the file it named when the new one was chosen, else an alert names it; a person's own later
  choice wins over their first.
- P13 [agent, spec §4.3c] Remove takes a file off the list and never deletes a file on disk. An
  unused file goes at once ("Remove Media"); a used one asks first, and Remove and Delete Clips
  takes its clips from the timeline and every nest, leaving their time empty.
- P14 [agent, spec §6c] `remove_media` asks nothing: with clips using the file it is refused naming
  them, unless the call passes `with_clips: true`.
- P15 [owner asked 2026-12-28, #832] Remove's question acts only on the clips it counted. If others
  use the file by the time it is answered, nothing is removed and the inspector's foot says so.
- P16 [agent, spec §6a] Importing, relinking and removing act on the whole project, with a nest
  open too (X14); the same ops naming a nest as their `scope` are refused.
- P17 [agent, spec §4.3c] The Media tab's Search by name, Sort (Import Order by default, then Name,
  Duration, Kind) and Unused only are the window's: not saved, not an edit, with no tool. A file
  used only inside a nest counts as used.
- P18 [owner 2026-11-12, TX-45] Edit ▸ Find… (⌘F) gives the keys to Search by name with its text
  selected, only while that field is on screen. It never switches tabs or opens a shut section.
- P19 [agent, #487] Nine still types import: PNG, JPEG, HEIC, HEIF, TIFF, GIF, BMP, WebP and AVIF.
  Add Media… and File ▸ Open… list only the first three; the rest come in by a Media tab drop,
  `import_media` or Clip ▸ Add Background ▸ Image….
- P20 [inferred] A picture lands as a five-second clip that trims to any length down to one frame,
  with no Speed section, Reverse or Sound tab. One over 8,192 px on its long side is read at 8,192
  px, and an animated GIF or WebP shows its first frame.
- P21 [owner asked 2026-12-22, #741] A photo's size is the one it is shown at: a turned phone photo
  (EXIF orientations 5 to 8) has its width and height swapped. A saved project is corrected when
  it is read, with no undo step, and a clip already placed keeps its scale.
- P22 [owner 2026-10-11, PR-6] A still deeper than 8 bits a component is drawn at 16-bit float, and
  an 8-bit still as before. Thumbnails stay 8-bit.
- P23 [agent, #776] Add Media… never lists a Frame Job project. File ▸ Open…, the Dock and a drop on
  the window do, and open it in a window of its own. Relink… and Locate… grey out no file, since a
  missing file may be of a kind no panel names.
- P24 [owner asked 2026-12-28, #774] A row's length in the Media tab is written in the project's Timecode, and is
  drawn again when that setting changes.
- P25 [agent, #792] Unused only's tooltip says "nest": "Show only files no clip uses. A file used
  inside a nest counts as used."
- P26 [owner 2026-12-29, #714] An HEVC file with an open GOP whose keyframes are mislabelled
  gets a rewrapped copy of Frame Job's own at import, as a WebM does, so a clip that starts on a
  leading picture draws its picture, plays and exports. Decided, not yet built; the design is
  `designs/open-gop-copy.md`, and no work starts until the owner says. Until it lands such a
  clip's first frame is drawn empty and its movie export never finishes.
- P27 [owner 2026-12-29, #714] A project that already holds such a file is left alone when it
  opens; Relink… to the same file makes the copy. (Not yet built.)
- P28 [owner 2026-12-29, #714] Footage on another disk is copied whole into the Rewrapped folder,
  with the progress window, Cancel and a refusal when there is no room. The folder is on the boot
  disk unless the person has changed it (P33; the owner, 2026-12-30, #226). (Not yet built.)
- P29 [owner 2026-12-29, #714] When the copy cannot be made, the import is refused in a sentence;
  the file is not imported as it is. (Not yet built.)
- P30 [owner 2026-12-29, #714] Nothing new is said at import beyond the existing tooltip. (Not
  yet built.)
- P31 [owner 2026-12-29, #714] An H.264 file with an open GOP joins under the same rule if the
  design's spike shows it fails the same way. (Not yet built.)
- P32 [owner 2026-12-30, #226] The copies Frame Job makes of files it cannot read as they are (a
  WebM, a Matroska file, some AV1, the ffmpeg fallback's, and P26's when built) live in one folder
  shared by every project, `~/Library/Application Support/Frame Job/Rewrapped/` until changed.
  An untitled project can import such a file, and two projects that use one file share one copy.
  (What Consolidate Media carries into the package: `consolidate-media.md` P18.)
- P33 [owner 2026-12-30, #226] A person can change the folder those copies go into, in Settings.
  (Not yet built.)
- P34 [owner 2026-12-30, #226] Settings shows that folder's size, with Reveal and Clear. (Not yet
  built.)
- P35 [owner 2026-12-30, #226] A copy that is gone is made again from its original when the
  project opens, the ffmpeg fallback's included, so Clear loses nothing whose original is still
  there. (Built for WebM, Matroska and AV1 copies; not yet for the ffmpeg fallback's.)
- P36 [owner 2026-12-30, #226] Changing the folder moves nothing: the copies already made stay
  where they are, and the projects that use them still find them. Only new copies go to the new
  folder. (Not yet built.)
- P37 [owner 2026-12-30, #226] When the chosen folder cannot be reached, a drive that is unplugged
  for one, an import that needs a copy is refused in a sentence naming the folder. Frame Job never
  falls back to the default folder on its own. (Not yet built.)

## Accepted limits
- L1 [agent, #63] A relink does not re-check the overlap rule: a shortened clip may hold a
  transition longer than half its length, and the next edit on that track is refused until it is
  fixed.
- L2 [agent, #216] AV1 media already in a project opened on an M1 or M2 Mac shows black: nothing
  checks again at open.
- L3 [agent, #487] An AVIF cut short whose header survives imports as a still and draws black or
  wrong.

## Not wanted
- N1 [agent, #63] A relink that leaves an over-long clip as it is, or one refused over a single
  clip: the first would resample or hold a frame, the second blocks the way back for moved media.
- N2 [owner 2026-10-02, #216] A bundled software decoder for AV1, and VP8 at all: AV1 software
  decoding was dropped and VP8 put out of scope.
- N3 [agent, #497] A folder read more than one level down, and a folder at Add Media…, File ▸
  Open…, a window or Dock drop, Add Background, `relink_media` or `open_project`: listed as out,
  with no reason recorded beyond the panel choosing no folder.

- N4 [owner 2026-12-30, #226] Frame Job's own copies kept inside the project package: a project
  would have to be saved before such an import, and each project would pay for its own copy. The
  package's `cache/`, `media/` and `graphics/` stay as they are.

## Deferred
- D1 [owner 2026-09-30, #112] A left-hand media browser with bins. "No left panel" stands until
  real users' libraries, not only the owner's, show that search, sort and Unused only are not
  enough; tags, colour labels or a larger Media tab are to be weighed then. Still iced until the
  owner is editing real work in Frame Job (2026-12-30).

## Open
- Intent: who the feature is for and how it must feel are in no record. Best reading: a creator
  with footage in ordinary folders who must never lose a project to a moved file, and never have
  footage copied or touched without asking. Is that right?
- #131: the owner reported on 2026-09-26 that a project whose media had moved failed to open, which
  is the opposite of P8. Two agent runs did not reproduce it, and PB-8 in `docs/manual-checks.md`
  waits on the owner's retry.
- Two exceptions to X1 that no record puts to the owner: a relink shortens clips where it could
  refuse (P10), and an import adds the files it can read and alerts the rest (P4). Does the owner
  accept both?
- Against X3: Locate…'s search of the same folder (P11) has no tool, by the page's own account,
  and the Media tab's search, sort and filter have none by TX-45 ("the search is view state").
- No record or page gives what a person sees at the 1,025th file (P7).
- Lines with no decision record: P4's three sentences and the 30 seconds, P11's folder search, and
  P20. The five seconds and the 8,192 px appear in records only in passing (the road map 2 ADR,
  #740, HD-19). `projects/relink-media` also says a file in the Trash is not missing yet, which no
  record states.
- #216's refusal is the owner's "for now": the issue says the goal is to support AV1 and VP9, and
  AV1 on an M1 or M2 was dropped later (N2). Is N2 final, or deferred?
- The map: this entry's menu item "Image…" is Clip ▸ Add Background ▸ Image…, whose page
  (`canvas/backgrounds`) and tool sit in the backgrounds entry; #216 is shared with "WebM,
  Matroska and ffmpeg conversion"; and `.cube` rows in the list follow GR-8, the LUT entry's
  (`looks-and-luts.md` P28 to P30).
