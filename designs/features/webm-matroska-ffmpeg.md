# WebM, Matroska and ffmpeg conversion

Covers: WebM, Matroska and ffmpeg conversion
Decision records: `designs/spec/11-decisions/foundations.md` ("AVFoundation, not ffmpeg");
`deepening-2.md` (#216, #216-R, #228-P, #228-V, #228-O, #232; #235 is inside #228-V);
`deepening-3.md` (#231, #233, #227); `deepening-5.md` (#497); `agent-connection.md` (MC-5);
`hdr-3.md` (HD-18, HD-19 (b)); `codec-export-2.md` (CX-16 (10), CX-17 (7)); spec §7.7. It has no
ADR of its own: `designs/adr/codec-export.md` holds the import's colour labels and #381. Where the
copies live is `media-import.md` P26 to P37 and N4 (#714, #226). Issues #226, #862, #864, #865
and #867 hold the owner's answers of 2026-12-30

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for") brings in what a
browser, OBS or a download gave them, and a `.webm` or `.mkv` imports like any other file: no
question, nothing re-encoded, the original untouched (#216-R; PB-10 in `docs/manual-checks.md`
names the three). #216 records the owner's goal (2026-10-01) as "to SUPPORT AV1 and VP9, not just
refuse them", with a refusal only for what cannot decode. For the rest of what macOS cannot open,
a person who has their own ffmpeg may let Frame Job use it; without it the import fails as it did
before the feature existed (foundations). This is X8's own exception: these files are read from a
copy Frame Job keeps, and ffmpeg is never Frame Job's. How it must feel is not recorded; see Open.

## Promises
- P1 [owner 2026-10-02, #216] A WebM or Matroska file is rewrapped on import without asking, with a
  disk-space check first: if the copied streams will not fit, an error is shown and nothing starts.
- P2 [agent, #216-R] The copy holds the file's first video and first audio stream, unchanged, in a
  QuickTime movie in the Rewrapped folder (`media-import.md` P32). It is made at every door: Add
  Media…, a drop, File ▸ Open…, Relink…, `import_media`, `relink_media` and `open_project`.
- P3 [agent, #216-R] It carries VP9, AV1, H.264 and HEVC video, and Opus, AAC and Vorbis (#228-V)
  sound. A file is known by its first bytes, not its name, so one with no extension imports (#497).
- P4 [agent, #216-R] A stream the copy does not carry, or a compressed or encrypted track, refuses
  the file by name: "*file* has FLAC audio, which Frame Job cannot copy out of a WebM or Matroska
  file." Only this refusal goes on to the ffmpeg step (P20); every other one is final.
- P5 [agent, #216-R] A codec this Mac cannot decode is refused before anything is copied, in
  `media-import.md` P5's sentences and, as there, with no ffmpeg offer: "a rewrap would carry the
  same codec" (#216).
- P6 [agent, spec §7.7] The space refusal reads "Not enough free space to open *file*: its video
  and sound need about *size* on “*volume*”, which has *size* free. Nothing was copied." A copy
  that fails leaves no file and says "Could not copy *file* into a movie: *reason*."
- P7 [agent, #216-R] A constant-rate file's frames are written exactly on its frame rate's grid, so
  a step lands on the file's own frame. A variable-rate file, as most browser recordings are, keeps
  its millisecond times.
- P8 [agent, foundations] Importing the same file again, in any project, uses the finished copy
  with no window. A file whose path, size or modification date changed is copied afresh.
- P9 [owner asked 2026-12-19, #216-R] A file whose AAC sound starts before zero, as ffmpeg writes
  it, imports and plays in step with its picture. Measured before the fix: every such copy hung,
  and with only its first half the sound played 1,088 samples early.
- P10 [agent, HD-18] An HDR10 (PQ) file's copy is labelled PQ and carries its HDR10 metadata, so
  its peak is read as for any movie; an HLG file's copy is labelled HLG (HD-19 (b)). A file that
  states no colour is shown as macOS reads it.
- P11 [measured, CX-16] An SDR copy carries the BT.709, BT.601 or BT.2020 colour its file states,
  or for VP9 the stream's own. Without it a 640 × 360 BT.709 file came back as BT.601: cyan read
  (23, 255, 255).
- P12 [owner 2026-10-03, #228-P] A person's WebM or Matroska copy shows its progress in a small
  window with Cancel, and a tool call's copy shows nothing.
- P13 [agent, #228-P] The window is "Copying Movie", the same at every door, and appears only when
  a copy is still running after 1 second. It never takes the keyboard from a Frame Job window:
  Escape cancels only when it is the key window.
- P14 [agent, #228-P] Cancel stops the copy at once, removes the partial file and adds nothing,
  with no alert. The other files of the same import still land, and File ▸ Open… of the file opens
  no project.
- P15 [agent, #231] An agent's `import_media`, `relink_media` or `open_project` waits for the copy
  and answers as for any file, with no progress message and no way for the agent or the person to
  cancel (#228-P). During an `open_project` every window stays usable and other tool calls wait.
- P16 [owner 2026-10-03, #228-O] The media is named after its original, not after the copy.
  Reveal in Finder opens the original, or the copy when the original is gone. A relink to another
  WebM or Matroska file records the new original.
- P35 [agent, #228-O] A relink to any other file clears the recorded original.
- P17 [owner 2026-10-03, #228-O] The Media tab row's tooltip says where the copy lives, above the
  drag hint: "*original path* — copied into Frame Job's Rewrapped folder.", or "… — copied into
  this project's package." after Consolidate.
- P18 [agent, #228-O] `import_media` and `relink_media` answer the copy as `path` and the file as
  `original`, and `get_project` carries `original`. A copy that is gone, or in the Trash, is made
  again when the project opens (`media-import.md` P35), with no undo step and no alert.
- P19 [owner 2026-10-03, #228-O] When the copy made again at open is cancelled or fails, the
  project opens with that media missing (the slate, the badge, Relink…) and no alert, and the next
  open tries again.
- P20 [agent, foundations] When macOS cannot open a file and the person has ffmpeg, Frame Job
  offers to rewrap or transcode it with that ffmpeg into the Rewrapped folder. With neither ffmpeg
  nor a finished conversion the import fails as it did before. Frame Job bundles no ffmpeg (X8).
- P21 [inferred] The offer is an alert, "Frame Job cannot open “*file*”.", naming the codecs, the
  size and the time. Its first button is Repackage when every stream is copied and Convert when
  one is re-encoded; Cancel then shows why the file could not be read. Files are asked about one
  at a time.
- P22 [inferred] Copied unchanged: H.264, HEVC, ProRes, MJPEG, MPEG-4, QuickTime Animation and DV
  video; AAC, ALAC and 16-, 24- and 32-bit PCM sound. Anything else becomes H.264 (x264 at CRF 18,
  else VideoToolbox at 2 to 60 Mbps; always 8-bit 4:2:0) and 256 kbps AAC. Only the first video
  and first audio stream are kept.
- P23 [measured, #227] VP9 Profile 0 or 2 at a constant rate is copied, not re-encoded, and kept
  only when every frame of the copy sits on its rate's grid: an unchecked copy answered 20 of 60
  exact-frame requests, the snapped one 60 of 60. A copy that fails the check, or will not open,
  is re-encoded to H.264 once.
- P24 [agent, #227] The question for a file whose VP9 is copied keeps the same
  texts as any other stream copy.
- P25 [agent, #227] When a VP9 copy is thrown away and the answer is still `ask`, the person is
  asked again, with the Convert text, before the re-encode.
- P26 [agent, foundations] The setting `RCFFmpegImport` chooses the policy and `RCFFmpegPath` the
  ffmpeg to use.
- P27 [inferred] The policy is `ask` (the default), `always` or `never`. "Do this automatically
  from now on" in the alert stores `always` with Repackage or Convert and `never` with Cancel. No
  control forgets the answer: only `defaults delete` in Terminal.
- P28 [agent, MC-5] An agent's import is never asked (`agent-access.md` P25). Its refusal names the
  setting, and with `always` stored the tools convert without asking, for as long as that takes.
- P29 [agent, #233] A conversion records the file it was made from, as the built-in copy does: the
  name, the tooltip, Reveal in Finder and the tools' `original` are P16 to P18's.
- P30 [agent, #233] The tooltip of a re-encoded conversion keeps the same
  sentence, "… — copied into Frame Job's Rewrapped folder."
- P31 [agent, #233] A conversion that is gone is not made again when the project opens: the media
  stays missing until a Relink, and a relink to the original goes through the ffmpeg step again.
  `media-import.md` P35 (the owner, 2026-12-30, #226) changes this when it is built.
- P32 [inferred] A failure says "Could not convert *file* with ffmpeg: *reason*" or "ffmpeg gave
  up converting *file*." A Repackage gets 5 minutes or twice the file's length, a Convert 30
  minutes or 30 times it, neither more than 4 hours. No partial file is left, and a conversion
  macOS still cannot open is thrown away with the original error shown.
- P33 [inferred] ffmpeg is not offered for a `.cube` or a picture that will not read, a file that
  timed out, a WebM or Matroska file stopped by the space check, or a file in which ffprobe finds
  no video or audio.
- P34 [inferred] The step needs both `ffmpeg` and `ffprobe`, looked for once per launch: on `PATH`,
  then in `/opt/homebrew/bin`, `/usr/local/bin`, `/opt/local/bin`, `/usr/bin` and `/bin`.
- P36 [owner 2026-12-30, #865] A WebM or Matroska copy tells the person what it left out ("I
  think we keep this and tell the user"; X1). (Not yet built.)
- P37 [owner 2026-12-30, #226] When a lost ffmpeg conversion is made again at open
  (`media-import.md` P35): with ffmpeg no longer installed the file opens as missing with
  Relink…, as a failed copy does today; a stored `never` is obeyed at open; and a long conversion
  shows the Copying Movie window with Cancel. Accepted as recommended. (Not yet built.)
- P38 [owner 2026-12-30, #867] The question that offers an ffmpeg conversion says that a 10-bit
  file becomes 8-bit (accepted as recommended). (Not yet built: today only the docs page says
  so.)

## Accepted limits
- L1 [owner 2026-12-30, #865] A WebM or Matroska copy leaves out a second audio track, subtitles
  and chapters. The limit is kept for now ("I think we keep this").
- L8 [agent, #216-R] The copy also drops every video track after the first, and attachments. It
  says nothing of anything it leaves out (until P36 is built).
- L2 [agent, #228-P] An ffmpeg conversion shows no progress window, though by its own alert a
  re-encode takes at least as long as the clip runs.
- L3 [agent, #228-P] Quitting during a copy leaves its `.partial.mov` in the Rewrapped folder until
  the next import of that file removes it.
- L4 [agent, #232] A copy already in the Rewrapped folder is reused as it is. A later change to how
  copies are written (#232's timing, CX-16's colour labels) reaches a file only when its copy is
  deleted or the original changes.
- L5 [agent, #228-V] A Vorbis copy's sound may run up to one packet past the source's: 144,384
  samples decoded where ffmpeg decodes 144,000.
- L6 [agent, #228-O] A copy that is gone while its original has also moved stays missing until a
  Relink.
- L7 [agent, #227] A variable-rate VP9 file costs one discarded copy before its re-encode, and
  under `ask` two questions. Conversions run one at a time, so an agent's import that arrives
  during a person's can time out before its own ends (read from the code, not measured).

## Deferred
- D1 [owner 2026-12-30, #381] Keeping a VP9 WebM's transparency on import: a candidate, not now
  (accepted as recommended). A VP9 WebM with alpha that Frame Job exported still imports opaque
  (CX-17 (7)). It waits on nothing named.
- D2 [owner 2026-12-30, #864] Keeping more than one audio track from a WebM or Matroska file, and
  working out how to import its subtitles and chapters: an enhancement with an issue of its own
  ("I think we should add an issue to enhance this"). It waits on a design.

## Open
- Intent: how the feature must feel is in no record. Best reading: a creator never has to know
  what a container is; a WebM or an MKV behaves like a movie, and ffmpeg is a courtesy for people
  who already have it, never a requirement. Is that right?
- Not in a repo document: the texts of the choices #228-P and #228-O cite ("the owner, 2026-10-03,
  O1–O8", "O10–O13 and Q1–Q4") and of #233's "choice 1" and #227's "choices 2 and 3" are only in
  the session's handoff folders. The owner tags of P12, P16, P17 and P19 rest on those
  citations; by the handoff the owner accepted O1 to O13 as written, which would make P13, P14 and
  L3 the owner's too. P24 and P30 are tagged agent: no record says the owner answered #227's or
  #233's choices. #228 itself says its parts 2 and 3 "follow under the same owner choices". On
  2026-12-30 the owner left P24, P30 and P35 (a relink forgetting the original) as agent defaults
  (#862).
- Against X1: the ffmpeg step drops subtitles and data streams and says nothing (P22). The
  owner's answer of 2026-12-30 (#865) was about the built-in copy. Does the ffmpeg step say what
  it left out too? Where the copy says it, and whether later video tracks and attachments are
  named, are for #865's fix.
- Against X11: the ffmpeg re-encode is always 8-bit 4:2:0 H.264 (P22). The question is to say so
  (the P38 line); whether a 10-bit re-encode should be offered instead was not asked.
- The reason quoted in P5 covers a rewrap only. The ffmpeg step also re-encodes, so a person's
  own ffmpeg could bring in VP8, or AV1 on an M1 or M2, as H.264. The owner ruled VP8 out of scope
  and a bundled AV1 decoder out (`media-import.md` N2); was a conversion by the person's ffmpeg
  ruled out too?
- When a lost ffmpeg conversion is made again at open, the P37 line settles a missing ffmpeg, a
  stored `never` and what a person sees. Not said: whether a stored `ask` raises the question at
  open, when #228-O says the copy made at open never asks.
- The stored answer can only be undone in Terminal (P27). #226 adds a Settings section for the
  Rewrapped folder; should the answer, and the ffmpeg path, be set there too?
- Lines with no decision record: P21, P22's codec lists and numbers (CRF 18, 2 to 60 Mbps, 256
  kbps), P27, P32's sentences and time limits (only the 4 hours is in #227), P33 and P34. Three
  statements on `projects/webm-and-matroska` have none either: a file damaged at its end is copied
  up to that point (a core test holds it), a copy goes ahead when the free space cannot be read,
  and "Copies happen one at a time".
- A page and a record: CX-17 (7) says the lost transparency is "recorded in the guide"; the guide
  is retired, and the sentence is on `export/av1-and-vp9`, not on `projects/webm-and-matroska`,
  whose list of what stays behind leaves out transparency, chapters and attachments.
- `designs/open-gop-copy.md` (#714) says the HEVC in a Matroska copy and in an ffmpeg conversion
  is mislabelled the same way as `media-import.md` P26's files, and mends both in its last phase.
  Until then such a clip can draw its first frame empty.
- The map: #216-S (an AV1 movie made by ffmpeg, opened through a copy in the Rewrapped folder) is
  neither a WebM nor an ffmpeg conversion and has no line here; it is `media-import.md`'s, where
  only P32 and P35 mention it. #237 (which doors read a person's open on the main thread while
  the ffmpeg question is up) is unmeasured and changes no line here; the owner left it parked on
  2026-12-30.
- PB-10 to PB-13 in `docs/manual-checks.md` (real WebM and MKV files, the window, the name and the
  copy made again, the ffmpeg VP9 copy): every proof used generated files, and no record says a
  person has run them.
