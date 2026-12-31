# Import and export captions

Covers: Import and export captions
Decision records: `designs/spec/11-decisions/`: `cloud-captions.md` (#467, #498), `deepening.md`
(#43), `deepening-7.md` (#765, #786), `deepening-8.md` (#791), `creator-jobs-11.md` (VR-41, the
report's over-two-lines sentence), `assistant.md` (AI-7 and AI-21, the Assistant's question, held
by `assistant.md`); spec §4.3c, §7.9e; `designs/adr/`: `roadmap-02-ten-phases.md` (the cue rules,
the round trip), `app-file-history.md` ("Captions"), `milestones-record.md`,
`roadmap-08-word-captions.md` (the not-built list). No entry of `foundations.md` names this
feature. R6 and W (captions made from speech, a word caption page) are Captions'. Issue #864
holds the owner's answer of 2026-12-31 on a WebM or Matroska file's subtitles.

## Intent
Someone whose captions are already written brings the file onto the timeline, where each caption
is an ordinary text clip burned into the picture like any other (spec §4.3c;
`captions/import-captions`). Someone whose platform or player takes a separate subtitle file
writes one track out as SubRip or WebVTT (`captions/export-captions`). The reader is someone who
publishes video and is not an editor (MAP.md, the owner, 2026-12-29); the import page's stance is
that real caption files vary and are coped with, not turned away. What it must feel like is not
recorded; Open has the question.

## Promises
Import:
- P1 [agent, spec §4.3c] File ▸ Import Captions… reads a SubRip (`.srt`) or WebVTT (`.vtt`) file
  and lays it out as text clips in the Caption preset on a track of their own, one clip per
  caption. What a caption is from then on is `captions.md` P1; the preset is `text-clips.md` P32.
- P2 [inferred] The track is new, at the front, named Captions or Captions with the next free
  number. The import is one undo step, "Import Captions", and a clean import shows no message.
  The item has no key and is on whenever the window has no sheet open.
- P3 [inferred] The open panel takes `.srt`, `.vtt` and any plain-text file, so a caption file
  saved as `.txt` imports. A caption file comes in through this command, never as media.
- P4 [agent, #467] The file's text is read as UTF-8, as UTF-16 only when it starts with a
  byte-order mark, and otherwise as Windows-1252, then Latin-1.
- P5 [agent, #498] A file is WebVTT by its contents, never its name: its first non-blank line is
  `WEBVTT`. Then the header and any `NOTE`, `STYLE` or `REGION` block are left out with no
  message, and a time tag inside a cue (`<00:00:03.500>`) is removed; any other block with no
  timing line is still reported. Without the header the file is read as SubRip: a `NOTE` block is
  reported and a time tag stays as text.
- P6 [inferred] Read without complaint: a byte-order mark; CRLF or bare CR line endings; no index
  line above the timing line; a comma or a dot before the milliseconds; the `MM:SS` and `SS`
  shorthands; up to nine digits after the seconds; position settings after the end time, ignored.
- P7 [inferred] Markup is removed, never shown as angle brackets: anything shaped like a tag
  (`<i>`, `</font>`), a `{\an8}`-style override, and the entities `&amp;` `&lt;` `&gt;` `&quot;`
  `&apos;` `&#39;` `&nbsp;` decoded. Text that only looks like a tag (`<<`, `a < b`) stays. A
  long line wraps inside the caption box, 80 % of the canvas width.
- P8 [agent, roadmap-02-ten-phases] The file's own line breaks are kept. Generate Captions' cue
  rules (two lines, 42 characters, 6 s) apply only where Frame Job invents the line breaks, never
  to an imported file.
- P9 [inferred] Each start and end snaps to the nearest frame (X9), and a caption that would snap
  to no length gets one frame. A caption that starts before the previous one ends cuts the earlier
  one back to meet it, counted as shortened; one left shorter than a frame is skipped and reported.
- P10 [agent, spec §4.3c] An entry that cannot be read is skipped, the rest is imported, and the
  entry is reported with its line number. Nothing is skipped in silence.
- P11 [inferred] The report is an alert headed "Imported 42 captions from “interview.srt”.", with
  how many captions were shortened to fit and what was skipped by line: the first eight, then
  "…and N more." The reasons: no “-->” timing line in this entry; “…” is not a HH:MM:SS,mmm time;
  two “-->” in one timing line; N lines before the timing line; ends at or before it starts; no
  caption text; starts less than a frame before the next caption.
- P12 [inferred] A time past 1,000,000 seconds, about 277 hours, counts as unreadable.
- P13 [owner asked 2026-12-25, #786] A time with an absurdly long hours, minutes or seconds
  number is skipped and named like any other unreadable time.
- P14 [agent, VR-41] On a canvas taller than wide the report also says how many captions wrap to
  more than two lines.
- P15 [inferred] Nothing is imported and the project is unchanged when not one caption can be read
  ("No captions could be read from “name.srt”.", with the first three reasons), when the file is
  not text ("“name.srt” could not be read as text."), or when it would pass the project's clips
  (`projects.md` P9): "“name.srt” holds 5000 captions, more than this project has room for: 900
  more clips would fit, out of 4096."
- P16 [inferred] With a nest open the new track goes at the front of the nest, and Export
  Captions… lists that nest's tracks. The import is tried on the whole project first
  (`nests.md` P33).
- P17 [inferred] `import_captions {path, track?}` does what the menu does and answers `cues` (how
  many survived), `captions` (the clips made), `track_name`, `trimmed` and `skipped`, every entry
  it could not read or place. It refuses "No file at …" and a `track` that names no track.
- P18 [inferred] `track` puts the captions on a track that already exists, which the menu cannot.
  A cue that would break the overlap rule there is left out; one that overlaps a neighbour by up
  to half of the shorter clip is placed, and the later of the two gets a Cross Dissolve.
- P19 [owner asked 2026-12-28, #765] Each cue a named track had no room for is listed under
  `skipped` with its line and the clips in its way. When none lands, the error names the first few.

Export:
- P20 [agent, spec §4.3c] File ▸ Export Captions… writes one track of text clips out as SubRip or
  WebVTT: each clip's own times and words as they are now, so a caption that was dragged exports
  where it was dragged. It edits nothing and makes no undo step (spec §7.9e).
- P21 [agent, spec §4.3c] The track is never guessed. Nothing marks a track as the caption track,
  so every track whose clips are all text is a candidate, a titles track included; a person
  chooses in the Track pop-up.
- P22 [agent, spec §7.9e] `export_captions` with no candidate, or with several and no `track`,
  writes nothing: it refuses and lists the candidates by id and name.
- P23 [inferred] A track counts only with caption text on at least one clip, and the menu item is
  greyed until one does. The pop-up lists them front-most first with the front-most chosen, each
  as "Captions — 12 cues (track 4)", and is greyed when there is one. `export_captions` refuses a
  `track` that names no track, holds a clip that is not text, or has no caption text.
- P24 [inferred] Format is SubRip (`.srt`), the default, or WebVTT (`.vtt`). The name starts as
  the project's name with `.srt`; changing Format changes the extension and keeps the name typed.
- P25 [inferred] Both files hold the same words and times. WebVTT starts with `WEBVTT`, has no
  number above a cue, writes `00:00:04.133` where SubRip writes `00:00:04,133`, and escapes `&`,
  `<` and `>`. Both use LF line endings and end with one newline.
- P26 [inferred] A clip with no text is left out; blank lines inside a caption and spaces at the
  ends of its lines are removed. Styling plays no part. A word caption track is one cue per page,
  the page's words as written: the style's UPPERCASE and the word timings are not in the file.
- P27 [agent, spec §4.3c] A track written out and imported again puts every cue back on the frame
  it came from, at every ordinary frame rate.
- P28 [owner 2026-09-30, #43] In a name, only an extension Frame Job itself writes (`srt`, `vtt`)
  is replaced by the format's own; any other is part of the name, so `chart.png` is written as
  `chart.png.srt`. It is the save panel's rule, and `export_captions` follows it.
- P29 [inferred] `export_captions {track?, path, format?}`: with no `format` it follows the path's
  `.srt` or `.vtt`, else SubRip, and a `format` named wins over the extension. The folder must
  exist. A file that cannot be written is refused saying why, as the panel's alert does. The
  answer names the file really written, `format`, `track`, `track_name` and `cues`. The built-in
  Assistant asks before it runs the tool (`assistant.md` P29).

## Accepted limits
- L1 [agent, #467] A UTF-16 file with no byte-order mark is not read, in either byte order; it
  answers "No captions could be read".
- L2 [agent, #467] A file in an older encoding other than Windows-1252 or Latin-1 imports with the
  wrong letters.
- L3 [agent, #498] Cue settings, regions and styling are lost on import, a SubRip file's as much
  as a WebVTT file's: a text clip holds one plain string.
- L4 [agent, spec §4.3c] The file is not exact across a round trip, because import moves each
  time onto a whole frame: at 30 fps `00:00:04,120` comes back as `00:00:04,133`. Byte for byte
  needs cue times already on frames and a frame of a whole number of milliseconds, 25 or 50 fps.
- L5 [agent, #43] An agent that names `talk.mp4` gets `talk.mp4.srt`.

## Not wanted
- N1 [owner 2026-10-05, roadmap-08-word-captions] WebVTT inline timestamps: no player the owner
  uses shows them.
- N2 [agent, #765] Refusing the whole file when a named track turns some cues away: the rest is
  what was asked for.

## Deferred
- D1 [owner 2026-12-31, #864] When a WebM or Matroska file's subtitles are imported, they become
  ordinary caption clips. (A leaning, accepted, for #864's design; it waits on that design,
  `webm-matroska-ffmpeg.md` D2.)

## Open
- Intent: is this the feel? A caption file from anywhere comes in without a fight, whatever is
  left out is named by its line, and a track goes out to a file that comes back on the same frames.
- Who asked for caption import and export is in no repo document. A session note of September
  2026 lists "on-device auto-captions plus SRT export" among the gaps the owner's feature review
  found.
- Spec §4.3c says a candidate track is one whose clips are all text, and that "with none or with
  more than one the command names the candidates and offers a popup". The page and the app ask
  for caption text on at least one clip, grey the menu item with none, and always show the pop-up,
  opened on the front-most track (the line on the Track pop-up, under Export).
- On a page, with no decision record found: the variations read and the markup removed, the
  snapping and shortening rules, the report's first eight, a named track's half-overlap Cross
  Dissolve, the two files' shape, and a word caption track written one cue per page.
- The record behind N1 is one line of a not-built list and does not say more. Today an exported
  file carries no word timings, and import removes a time tag from a WebVTT cue.
- `import_captions` can place on an existing track and File ▸ Import Captions… cannot. By X3 that
  is a gap in the UI, not a breach; whether the menu should offer it was never decided. The page
  calls a new track "the safer choice".
- Recorded as accepted without saying by whom: #43's `talk.mp4.srt`, #467's two limits and #498's
  lost styling.
- On no page and in no record: what `import_captions` answers for a `track` that is locked or
  hidden (X14), and that `export_captions` writes over a file already at its path (AI-21 has the
  Assistant's question say so).
- #864's design has not been written. The D1 line is the leaning it starts from; which of this
  reader's rules (the snapping, the markup removed, the report) apply to a file's own subtitles
  is for that design.
- #719 is tooling: a feature video cannot show the Import Captions… or Export Captions… panel
  until the demo driver answers each ahead. It changes no line here.
