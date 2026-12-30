# An honest copy for an open-GOP HEVC file at import (#714)

**Status: designed 2026-12-29, not started.** The owner asked for the design and the decisions to
be stored and for no work to begin. Nothing here is built, and no spec §11 entry is written yet:
phase P0 records `#714-S` and `#714` before its code, as "Decisions to record" below says.

**The owner's decisions (2026-12-29).** A clip that starts on an open-GOP file's leading picture is
cured by a rewrapped copy made at import, not by a bound on the export's read; design first. Then,
on this design's five questions, each as recommended:

- Q1 A project that already holds such a file is left alone; Relink… to the same file makes the copy.
- Q2 Footage on another disk is copied whole onto the boot disk, with the progress window, Cancel
  and a refusal when there is no room. It does not wait for #226. (The owner, 2026-12-30, #226:
  the Rewrapped folder stays shared and can be changed in Settings, so "the boot disk" here and
  below reads "the Rewrapped folder, on the boot disk unless changed".)
- Q3 When the copy cannot be made, the import is refused in a sentence.
- Q4 Nothing new is said at import beyond the existing tooltip.
- Q5 An H.264 file with an open GOP joins under the same rule if the spike shows it fails the same way.

Also recorded on issue #714 and in `designs/features/media-import.md` (P26–P31). The design below is
the litecode spec as its adversarial review left it (five objections, all accepted).

## Goal
An HEVC movie whose sync table lists a CRA as a full sync sample and labels no leading picture is imported through a copy of Frame Job's
own in `Rewrapped/` whose sync table is honest, so every reader gets the picture and no export stalls. Nothing is built; P0 is the first phase when the owner starts the work.
(Over the ~150-line bound on purpose: the request asks for the whole design, eight answers, with only P0 specified to the file.)

## Files
Authoritative per phase. P0 is the next run; P1a–P3 follow only if P0 passes.
- P0 `designs/spec/11-decisions/deepening-8.md` — append two entries before the spike runs: `#714-S` (the spike's rule, never edited after
  the run) and `#714` (Decisions below); after the run only `#714` gains its "Measured" paragraph.
- P0 `designs/spec/11-decisions/README.md` — rows `#714` and `#714-S`, `deepening-8.md`'s Lines cell and ID list; "amended by #714" on rows
  #685, #228-O, G-17.
- P0 `designs/spec/11-decisions/deepening-6.md` (#685 (g)), `deepening-2.md` (#228-O), `graphics.md` (G-17) — one "Amended by #714" line each.
- P0 `tools/proof/sync_spike/sync_spike.py` (new) — fixtures, the arms' `moov` patcher (Python, throwaway), runs the probe, `results.json`.
- P0 `tools/proof/sync_spike/sync_readers_probe.swift` (new) — rows R1–R7 and C3's reads on one file; built only through `swift_build.py`.
- P0 `tools/proof/spec_rule.py` — `RULES["sync_spike"] = ("#714-S",)` and its `SPIKES` row.
- P0 `designs/features/media-import.md` (P26), `designs/features/export.md` (L1) — the owner's answers; both hold another session's unstaged hunks.
- P1a (a pure move, gated alone) `core/src/mov_box.rs` (takes `rebuild`, `pub(crate)`), `core/src/mov_priming.rs` (imports it; line 56 today).
- P1b `core/src/mov_box.rs` (`appendable`; its module doc and `core/CLAUDE.md`'s entry say three edits), `core/src/mov_sync.rs` (new),
  `core/src/mov_samples.rs` (new: `stss`/`ctts`/`stts`/`stsz`/`stsc`/`stco`/`co64` readers), `core/src/lib.rs`, `core/src/ffi_container.rs`,
  `core/include/framejob_core.h`, `app/Sources/ReelCore+MediaFiles.swift`, `core/tests/mov_sync.rs` (new), `core/tests/model_tests.rs`
  (both exports in `sweep_every_export_with_nulls`, beside `rc_container_drop_disposable_av1`'s rows), `core/CLAUDE.md`, `app/CLAUDE.md`.
- P2 `app/Sources/OpenGOPCopy.swift` (new), `app/Sources/MediaImporter+Probe.swift`, `app/Sources/ProjectDocument+MissingCopies.swift`,
  `app/Sources/AgentCatalog+Files.swift` (the copy clause of `import_media`, `relink_media`), `tools/proof/open_gop_copy_proof.py` (new),
  `tools/proof/open_gop_copy_probe.swift` (new), `tools/proof/leading_frames_proof.py` (launches with `-RCDevOpenGOPCopy NO`),
  `tools/proof/README.md`, `docs/manual-checks.md`, `designs/spec/07.7-import.md`, `designs/spec/07.4-swift-file-map.md`, `designs/spec/README.md`,
  `docs/site/src/content/docs/{reference/file-formats,reference/file-locations,projects/import-media,projects/consolidate-media,projects/relink-media,projects/webm-and-matroska,mcp/tools-media}.mdx`,
  `docs/site/src/data/features.json`, `app/CLAUDE.md`.
- P3 `app/Sources/MediaImporter+Probe.swift` (`probeCopy`, `probeConversion` mend Frame Job's own copies), the proof's P rows.

## Interfaces
Core (P1b), header and Rust in lockstep; both false/NULL-tolerant and panic-caught as `rc_container_has_disposable_av1` is:
```c
bool rc_container_needs_honest_sync(const char *path);                 /* recognition, read-only */
bool rc_container_write_honest_sync(const char *path, char **err_out); /* in place; lowercase clause on failure */
```
```rust
pub fn needs_honest_sync(path: &Path) -> bool;                  // mov_sync.rs
pub fn write_honest_sync(path: &Path) -> Result<usize, String>; // tracks rewritten; 0 is no error
// mov_box.rs: moved from mov_priming.rs unchanged (P1a), then one addition (P1b)
pub(crate) fn rebuild(kind: &[u8; 4], children: &[Box4], each: impl FnMut(&Box4) -> Option<Vec<u8>>, tail: &[Vec<u8>]) -> Result<Vec<u8>, String>;
pub(crate) fn appendable(file: &mut File) -> Result<bool, String>; // the top-level walk ends at the file's length on a box that states its size
```
`read_moov`'s signature and answers do not change (callers `mov_priming.rs:269`, `mov_sdtp.rs:20`); it and `appendable` share one private walk.
Swift (P1b, P2):
```swift
extension ReelContainer { static func needsHonestSync(at url: URL) -> Bool; static func writeHonestSync(at url: URL) throws }
enum OpenGOPCopy {                                   // await-free, shape of AV1DisposableCopy
    static let devOffKey = "RCDevOpenGOPCopy"        // dev tools only: "NO" makes `needed` false
    static func needed(_ url: URL) -> Bool
    static func assist(_ source: URL, watch: RewrapWatch? = nil) throws -> URL   // throws ContainerRewrapError
    static func mend(_ copy: URL) throws             // P3: a file already in Rewrapped/, via a .partial clone renamed over it
}
```
Unchanged and relied on: `MediaOriginal`, `media[].original` (format 11), `FFmpegRewrap.destination(for:)`/`existingRewrap(of:)`,
`MediaImporter.probeCopy`, `RewrapProgress`, `ContainerRewrap.spaceRefusal`, `MediaRowView.toolTip`, `import_media`'s `path`/`original`.

## Approach
1. **P0, the spike (the fact reading cannot give: which table AVFoundation honours).** Fixtures by `leading_frames_proof.py`'s recipe (x265
   `keyint=32:open-gop=1:bframes=3`, 1/600 s offset): `bt709.mov`, `hlg.mov`, `iso.mp4` (isom brand, `+faststart`, `moov` first), `long.mov`
   (10 min), `x264.mp4` (libx264 `open-gop=1:bframes=3`), and an ffmpeg remux of an iPhone clip beside its original when the owner supplies one
   (its video `stbl` children are dumped: what Apple writes). Arms, each a patched clone: **G** `sgpd`+`sbgp` type `sync` naming each sync
   sample's NAL type, `stss` kept; **D** `sdtp` with `is_leading` 1 on RASL, 3 on RADL; **G+D**; **P** each CRA with RASL moved from `stss`
   to `stps`; **K** the file re-muxed by `AVAssetWriter` passthrough with `kCMSampleAttachmentKey_HEVCSyncSampleNALUnitType`, `NotSync` and
   `DependsOnOthers` set per sample (its tables dumped); **N** each CRA with RASL dropped from `stss`, nothing added. Rows per arm and file:
   R1 `AVAssetReader` over a composition segment that STARTS on each leading picture of GOPs 2 and 3 (I1's shape), 8-bit and 64RGBAHalf: the
   bar right, each sample in 5 s. R2 `AVAssetImageGenerator` at zero tolerance there: right. R3 `AVPlayer` seek at zero tolerance read through
   an `AVPlayerItemVideoOutput`: right; played through, every frame right in order. R4 `AVAssetReaderVideoCompositionOutput` over
   `[lead, lead + 6 frames)`: six frames in 10 s, the first right. R5 (the arm's `long.mov` only) an exact read three quarters through: at
   most 2 × the unpatched file's time. R6 (a measurement, never scored) `AVSampleCursor`: how many samples answer leading by `FrameSeek`'s
   rule (`FrameSeek.isLeading`, which reads only `sampleIsFullSync` and presentation order, so G, D and G+D may leave them all leading).
   R7 (control) every non-leading frame's pixels equal the unpatched file's. C1 clone + patch of a ≥ 4 GB x265 file on one volume: seconds
   and the `df` change. C2 the same file copied from another volume (a second disk, else an `hdiutil` image; printed unscored if neither).
   C3 recognition's reads (step 2: the `moov` whole, one read per candidate), in ms with the count of payload reads, on three 60-min 30 fps
   x265 files: (a) the open-GOP recipe (the walk ends at the second GOP), (b) `radl=3` (an IDR with RADL at every keyframe, about 3,400
   candidates each ruled out by a payload read; the costly case), (c) the winning arm's labelled copy of (a). H1 the unpatched `x264.mp4`
   under R1, R2: does H.264 fail the same way.
   **Pass:** the first arm in the order G, D, G+D, P, K, N green on R1–R4 and R7 for `bt709.mov`, `hlg.mov` and `iso.mp4`, and on R5 for
   `long.mov`, is "the label"; K winning means the core writes K's dumped tables. R6 decides one thing only: whether step 7 may say
   `FrameSeek` answers `.clean` on a copy. **Fail:** only N passes R1–R4 and fails R5, or none passes: P1a–P3 do not start, the
   measurements go to #714 and the owner chooses again (the bound on the export's read is the other candidate).
2. **Recognition** (`needs_honest_sync`, P1b). A track is mislabelled when all hold: handler `vide`; sample entry `hvc1` or `hev1`; the `moov`
   has no `mvex`; its `stbl` has `stss` and `ctts`; a sample s in `stss`, not the track's first, is followed in decode order, before the next
   `stss` sample, by a sample whose composition time is earlier than s's; the track does not already carry the label for s; and, read from the
   file, s's first VCL NAL unit is type 21 (CRA) or 16–18 (BLA) and one of those followers' is 8 or 9 (RASL). A file is copied when any video
   track is AND the file can take the new `moov`: its `moov` is its last top-level box, or `appendable` is true (the top-level walk ends
   exactly at the file's length on a box with a stated size; `read_moov` accepts a size-0 last box and up to 7 trailing bytes, where an
   appended box would land inside `mdat` or off a boundary). Cost: the `moov` read whole (as #216-S's test reads it on every movie import),
   no payload for a file with no such s or already labelled, else NAL headers only (a few bytes per candidate, the `hvcC` length size),
   stopping at the first mislabelled s; C3 measures all three cases. MOV and MP4 alike.
   NOT copied (each imports as it does today): a file the label already describes (Apple's encoders, camera originals, Frame Job's exports
   and recordings); an IDR followed by RADL; closed GOP; no `ctts`; H.264 (Q5); fragmented movies; `dvh1`/`dvhe`; AV1 (#216-S's); a file
   whose `moov` is not last and that is not `appendable`; anything `read_moov` cannot walk.
3. **The copy** (`OpenGOPCopy.assist`, P2): `copyfile(COPYFILE_CLONE)` of the whole file to `<digest>.partial.mov` in `Rewrapped/`,
   `SavedFileLock.makeWritable`, `writeHonestSync`, then moved to `FFmpegRewrap.destination(for:)`'s name; any failure removes the partial.
   No re-encode and no sample moved: every `mdat` byte, every other track (all audio tracks, timecode, metadata), edits, rotation, colour
   labels, `mdcv`/`clli` and `udta` are the original's bytes. The core writes it, not `AVAssetWriter`: a passthrough writer copies every
   sample (full size, disk speed, on one volume too) and carries only what Swift re-states; the core already rewrites a `moov` (`mov_priming.rs`).
   `write_honest_sync` rebuilds each mislabelled track's `stbl` with the label (through `mov_box.rs`'s `rebuild`, up `minf`, `mdia`, `trak`)
   and writes the new `moov` as the file's last box: from the old `moov`'s offset when it was last, else appended and the old box's type
   set to `free`; no chunk offset changes. It applies step 2's last-box test itself and answers an error with the file untouched when it
   fails. A cursor file is not looked beside a copy (§7.7's rule; recordings are never mislabelled).
4. **Where, and the project** (#216-R, #228-O unchanged): `~/Library/Application Support/Frame Job/Rewrapped/<stem>-<16 hex>.mov`; `path` and
   `bookmark` the copy's, `original` the file's; reused by a second import; a changed original gets a new digest. One volume: a clone, no
   progress window. Another volume: the whole file copied, free space checked first (#216-R's sentence), reported to `RewrapProgress` from
   `copyfile`'s status callback so click doors show Copying Movie after 1 s with Cancel; a tool call passes no watch. Consolidate copies the
   `.mov` and keeps `original`; Relink… goes through the same funnel (an open-GOP file records `original`, any other clears it); Remove never
   deletes the copy; a copy gone or in the Trash is made again on open when `OpenGOPCopy.needed(original)` (no undo step, no alert).
   **#226:** assumes the shared folder. If #226 moves copies into the package, only the destination, the reuse across projects and which
   volume the space check reads change; recognition, the core patch and the proof do not.
5. **Projects that already hold such a file** open as they are: nothing is copied or rewritten at open (Q1). Relink… to the same file makes
   the copy, as #216-S (e). `FrameSeek` (#685) stays for them. The owner's stance is recorded in passing only: "old files need no
   compatibility care" (2026-10-15, `grading-4.md`) and "no real use yet" (2026-10-09, `graphics-6.md`); no entry of its own holds it.
6. **What is told.** Import: nothing for a clone; the Copying Movie window for a copy across volumes. Media tab: the original's name and the
   existing tooltip line "`<path>` — copied into Frame Job's Rewrapped folder." `import_media`, `relink_media`: `path` the copy, `original`
   the file; their descriptions gain the clause. Docs: the pages in Files.
7. **Readers cured**, because each reads `media.path`: the one-frame render (`FrameSeek` answers `.clean` on a copy if P0's R6 counted no
   leading sample under the label, else `.from`, which still draws the right frame, #685 (b), (c)), playback (#715), the movie export,
   thumbnails and filmstrip (`AVAssetImageGenerator`), analysis (`AnalysisFrames`), Reverse (`ReverseRenderer+Read`). `ScrubGrains` reads
   sound only. Not cured: media already in a project until relinked; step 2's NOT list; an MKV's or an ffmpeg conversion's HEVC until P3.
8. **Phases.** P0 spike and record. P1a `rebuild` moved to `mov_box.rs`, nothing else, gated. P1b core + FFI + tests (no app behaviour
   changes). P2 the copy, the re-copy, the dev default, docs, proof and mutants. P3 `mend` in `probeCopy` and `probeConversion`, so
   #216-R's and ffmpeg's own HEVC copies are honest (a reused older copy too). No format bump: nothing persisted changes
   (`RC_FORMAT_VERSION` stays 48).
9. **Proof** (P2, Release; fixtures of step 1 plus controls `closed.mov` (`open-gop=0`), `radl.mov` (`radl=3`), `apple.mov`
   (`hevc_videotoolbox`), `size0.mp4` (`iso.mp4` with its `mdat` size written 0), `rich.mov` (two audio tracks, `-timecode`, rotation 90,
   PQ with master-display)). `open_gop_copy_proof.py`: F1 (c) fixtures. I1 `import_media` answers a `path` in `Rewrapped/` and `original`;
   every packet's bytes and times equal the source's (`ffmpeg -c copy -f framecrc`). I2 (c) the four controls and a Frame Job `hevc`
   export import by their own path. I3 a second import reuses the copy. I4 `rich.mov`'s copy lists the source's streams, tags and side
   data (ffprobe). R1 `render_frame` on a clip trimmed to start on each leading picture, SDR; R2 HLG, 60 s each. R3 an `h264` export from
   a leading picture done in 60 s, six frames right, and a second queued export finishes after it. R4 `play_preview`: `seek_to` each
   leading picture gives its played-through digest, distinct from its neighbours'. E1 a project saved under `-RCDevOpenGOPCopy NO` reopens
   with its path, `Rewrapped/` empty. E2 `relink_media` to the same file: the copy, `original`, clips unchanged. M1 the copy deleted,
   reopened: made again. M2 original gone too: missing. K1 `consolidate_media`: the `.mov` in `media/`, `original` kept, R1 again. P1, P2
   (P3): an MKV's and an ffmpeg conversion's x265 copy pass R1. Z1 (c). `open_gop_copy_probe.swift`: S1 the space refusal's sentence with
   nothing written, S2 Cancel leaves no partial (seams as `ContainerRewrap.rewrap`'s), G1 generator and G2 reader-from-a-leading-picture
   on the copy (#716's doors). `core/tests/mov_sync.rs`: the recognition matrix, parse-back, idempotence, `moov` first and last, `co64`,
   `ctts` v1, a cut-short table refused with the file untouched; a first `moov` followed by a size-0 `mdat`, and a file with 1 and with 7
   trailing bytes: `needs` false, `write` an error, the file's bytes untouched. `core/tests/model_tests.rs`: both exports called with NULL.
   Mutants (9): `no-detect`, `idr-too` (NAL test dropped; `radl.mov` copied), `patch-skipped`, `first-gop-only`, `old-moov-kept`,
   `recopy-none`, `no-space-check`, `own-copies-unmended`, `append-anywhere` (the last-box test dropped; I2's `size0.mp4` copied). A row
   only a person can judge (the preview on a leading picture looks right; a real remux of an iPhone clip) goes in `docs/manual-checks.md`.

## Decisions to record (spec §11, in `deepening-8.md`, before the code)
Two entries, because `spec_rule.py` hashes an entry's head line and every indented line after it, so an amended entry no longer matches
the hash a run recorded:
- **`#714-S`** — the spike's rule: step 1's fixtures, arms, rows, which rows score and which only measure, Pass and Fail. Written before
  the run and never edited after it; a change of rule is a new entry. `sync_spike.py` pins it (`spec_rule.pin("sync_spike")`).
- **`#714`** — the design, not pinned, so its "Measured" paragraph (the arm named, R6, C1–C3, H1) is added after the run:
  (a) the copy at import, the owner's, 2026-12-29, over a bound on the export's read; (b) recognition, step 2, with the last-box test;
  (c) the label is the arm #714-S's run names; (d) container-only, written by the core on a clone; (e) the new `moov` last, the old one
  `free`; (f) folder, name, `original` and reuse as #216-R/#228-O; (g) clone on one volume, whole copy with the space check, window and
  Cancel across volumes; (h) the re-copy on open (amends #228-O); (i) existing projects untouched (Q1); (j) failure refuses the import
  (Q3); (k) `-RCDevOpenGOPCopy`; (l) `FrameSeek` kept (amends #685 (g)); (m) Frame Job's own copies mended (P3); (n) not done, step 2's
  list; (o) G-17: this cause cured at import, a volume that stops answering still accepted, the export's read still unbounded (amends G-17).

## Owner's questions (answered 2026-12-29: each as recommended)
- Q1 Projects that already hold such a file: leave them, Relink… to the same file makes the copy (recommended, #216-S (e)); or copy at open.
- Q2 Footage on another disk is copied whole onto the boot disk: accept with the window, Cancel and the space refusal (recommended), or wait on #226.
- Q3 A copy that cannot be made (no room, a write error): refuse the import in #216-R's sentence (recommended, X1), or import the file as it is.
- Q4 Nothing new is said at import beyond the tooltip (recommended), or a note that a copy was made.
- Q5 H.264 open GOP joins under the same rule if P0's H1 fails the same way (recommended), else stays out.

## Constraints
- FFI in three files in lockstep; only `ReelCore*.swift` calls `rc_*`; the core reads NAL headers, never a sample (#216-R's VP9/Opus precedent).
- `core/tests/model_tests.rs`'s `null_safety_sweep_covers_every_export_in_the_header` fails `make test` for a header export the sweep
  never calls with NULL: both new exports get rows there in P1b.
- One implementation per algorithm (`core/CLAUDE.md`): `mov_sync.rs` rebuilds boxes only through `mov_box.rs`'s `rebuild`; no second copy.
  P1a moves it byte for byte; `mov_priming.rs`'s three call sites (lines 226, 235, 247) keep their arguments.
- `probeAllowingRewrap` (`MediaImporter+Probe.swift`) is every door's funnel and can run on the main thread (a read AppKit runs on main
  passes no watch), which is why C3's costly case is measured: add the test after #216-S's, `direct.hasVideo` first; `probeBuiltInCopy`
  becomes three-way. `MediaImporter.swift` and `FFmpegRewrap.swift` are at the 600-line cap: not touched.
- `ProjectDocument+MissingCopies.swift`: the new term goes on its own continuation line after
  `ContainerRewrap.isMatroska(source) || AV1DisposableCopy.needed(source)`, so `container_rewrap_probe.py`'s `recopy-any-file` and
  `no-recopy-av1` anchors still count once (`mutant_anchors.py`, `make test`).
- `AV1DisposableCopy.swift` is not touched (its rows run only on an AV1-decoding Mac); `OpenGOPCopy` repeats its clone and space steps.
- `ContainerRewrap*.swift`, `RewrapProgress*.swift`, `MediaRowView.swift`, `AgentServer+Media*.swift`, `MediaConsolidator.swift`,
  `RelinkSheetController.swift`: unchanged; the design relies on them as they are.
- A tool call's copy shows no window and asks nothing (MC-5); `open_project` reads inside `withoutAsking`.
- libx265's default is open GOP: from P2 the fixtures of `analysis_fixtures.py`, `co1_proof.py`, `co4_proof.py`, `hdr_proof.py`,
  `log_proof.py`, `log_thumbs_proof.py`, `precision_proof.py`, `formats_probe.py`, `reader_wedge_proof.py`, `raster_dither_proof.py`,
  `docs_bugs_b3_proof.py`, `face_fixtures.py` import through a copy; P2 checks each for a read of the import's `path`.
- A spike's rule is recorded before its run and pinned by name; `#714-S` is not edited once `results.json` exists. A probe that will
  not build is a scored failure.
- New files ≤ 400 lines; `await` nowhere new (W-8); every agent-created issue carries `ai-drafted`.

## Verification
This run: nothing to run (no file in the repo changes). For the phases:
Targeted:
```
python3 tools/proof/swift_build.py typecheck tools/proof/sync_spike/sync_readers_probe.swift   # P0
python3 tools/proof/sync_spike/sync_spike.py                                                    # P0; needs ffmpeg with libx265, libx264
python3 tools/proof/spec_rule.py && python3 tools/proof/spec_index_proof.py                     # P0
cd core && cargo test --release --test mov_sync                                                 # P1b
cd core && cargo test --release --test model_tests null_safety_sweep                            # P1b
make lint                                                                                       # P1a, P1b
make typecheck                                                                                  # P1b, P2 (0 errors, 4 warnings)
make app-debug && python3 tools/proof/open_gop_copy_proof.py --only I1,I2,R1,R3                 # P2
```
Full:
```
make gate                                                              # each phase, once (P1a alone, before P1b's edits)
RC_PROOF_APP=release python3 tools/proof/open_gop_copy_proof.py        # covers: the copy, the cure, the re-copy (P2, P3), then each --mutant
RC_PROOF_APP=release python3 tools/proof/leading_frames_proof.py       # covers: FrameSeek still judged on the uncopied file (P2)
python3 tools/proof/container_rewrap_probe.py                          # covers: the re-copy on open's guard and probeBuiltInCopy (P2)
```
Passing means: P0 names one arm green on R1–R4 and R7 for the three files and on R5 for `long.mov`, with R6, C1–C3 and H1 recorded in
#714 and `spec_rule.py` still printing the `rule_sha256` that `results.json` holds; P1a–P3 `make gate` exits 0, every scored row PASS on
Release, each mutant CAUGHT, and `grep "Frame Job: "` on each launch's log prints nothing.

## Out of scope
- A bound on, or a cancel of, an export's stuck read (G-17 stands; a volume that stops answering is still accepted).
- Copying or rewriting media already in a project at open; removing `FrameSeek`; settling #226; clearing `Rewrapped/`.
- Fragmented movies, Dolby Vision sample entries, a file that cannot take an appended `moov` (a size-0 last box, trailing bytes), and
  H.264 unless Q5 says so: each filed as an issue when P2 lands.
- A reference movie (a `moov` pointing at the original's samples) in place of the copy; folding `AV1DisposableCopy` and `OpenGOPCopy`.
- Any re-encode; any change to `ContainerRewrapWriter`; a progress window for the ffmpeg step; any change to `read_moov`'s answers.

## Objections addressed
1. The spike pins `#714` and then edits it, so the recorded hash matches nothing — change made: the rule is its own entry `#714-S`, written
   before the run and never edited; `RULES["sync_spike"] = ("#714-S",)`; measurements and the chosen label go in the unpinned `#714`
   (Files, Decisions, Constraints, Passing means). Confirmed against `spec_rule.py`'s `entry()`.
2. R6 scored by `FrameSeek`'s rule can fail a label that cures every reader, and R5 was asked of files it is not defined for — change
   made: the label is scored on R1–R4 and R7 for the three files plus R5 on `long.mov`; R6 is a measurement that decides only step 7's
   `.clean` wording (step 1, step 7, Passing means). Confirmed against `FrameSeek.isLeading`.
3. The appended-`moov` branch assumes the file ends on a sized box — change made: `needs_honest_sync` answers false unless the `moov` is
   last or `appendable` holds, `write_honest_sync` refuses the same with the file untouched, `core/tests/mov_sync.rs` gains the size-0
   `mdat` and trailing-bytes rows, and the class is named in the NOT list and Out of scope. Also added, as the new refusal's own guard:
   control `size0.mp4` in I2 and mutant `append-anywhere` (9 mutants). Confirmed against `mov_box.rs:146-153`.
4. P1's list omitted `model_tests.rs`, `mov_box.rs` and `mov_priming.rs` — change made: P1 split into P1a (the pure move of `rebuild`,
   gated alone) and P1b, with all three files listed and the sweep test named in Constraints and Targeted. Confirmed against
   `model_tests.rs`'s sweep and `mov_priming.rs:56`.
5. C3 timed only recognition's cheapest case — change made: C3 now times three 60-min files, (a) open GOP, (b) `radl=3`, (c) the labelled
   copy of (a), each with its count of payload reads, recorded in `#714`; the main-thread caller is named in Constraints.
