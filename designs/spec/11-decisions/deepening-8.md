# Spec §11 — decisions: Deepening, what the app and its tools say onward (road map 7)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

The entries continue [`deepening.md`](deepening.md), so a citation never has to say which file. This
file holds #766 (the docs audit's second batch) onward, and a new decision of this kind is appended
here. It is new because [`deepening-7.md`](deepening-7.md) had come near the spec's ~500-line split
rule (2026-12-28).

- **#766 — Captions that can't be placed after a paid run say what the run cost.**
  (Asked for by the owner, 2026-12-28, with the rest of the batch. Recorded before
  the code. Extends #733.) `transcribe` adds to the placement's sentence what #733
  adds to a stale project's: the bill, that the same call is not billed again when
  every transcript was kept, and any delete still owed. The Generate Captions card
  adds the lines it adds in its other two arms, and no bill, as there.
  Proof: `cloud_captions_proof.py` row B, `sheet_edits_proof.py` G14.
- **#788 — Remove Filler Words says what its run's report says.** (Recorded before
  the code, 2026-12-28. Amends TR-10; completes R6-4, R6-8 and R6-20 for this
  sheet.) (a) However a run ends, the sheet's note carries the Generate Captions
  card's lines but the detected language, and the error only when no line says it: a delete AssemblyAI has not confirmed, a
  transcript that could not be kept, a fallback model. They stay until the next run.
  (b) A run that fetched its transcript and still has no words from it says why, when
  the report does not: the transcript could not be carried to the folder a save
  moved the project to, the file or its transcript changed meanwhile, or the media
  was removed. The last two go when they stop being so. A Stop that came once the
  transcript was fetched is no failure.
  (c) `transcribe_for_fillers` carries its transcript as the sheet does and
  `transcribe` does (#733), and judges `ready` by the folder and the file the
  document has when the run ends; (b)'s sentence goes in its `note`, or that the
  file is missing, or that the project was closed unsaved.
  Proof: `filler_sheet_proof.py` S8 to S10, S12, S13.
- **#789 — A transcript with no words, or none but fillers, is no failure of a filler
  run.** (Recorded before the code, 2026-12-28. Amends TR-10.) The run was asked for a
  transcript, not for captions, so `nothingRecognized` is success to both its callers
  (`FillerTranscription.failure`): the tool answers `ready`, the sheet counts. A caption
  run keeps the sentence. A run path that builds no captions was dropped: it would fork
  `CloudTranscriber` for one guard. Proof: `filler_sheet_proof.py` S11, T7.
- **#790 — Only a clip that plays speech is counted as locked.** (Recorded before the
  code, 2026-12-28. Clarifies TR-9.) `Transcriber.playsSpeech` — a file with sound,
  played forwards, its sound on, the file there or not — is the one test, the menu
  item's too. A locked title or picture is refused like an unlocked one, so a caller
  who names it finds it under `skipped`. Proof: `fillers_proof.py` P9, M6.
- **#784 — One request that got no answer has its own sentence.** (Recorded before the
  code, 2026-12-28.) `ClientError.unanswered`, "AssemblyAI did not answer in time.", is
  a request whose idle time ran out; `timedOut` is only `poll`'s ceiling (R6-18). It
  retries, and sends a lost submit to its recovery (R6-14), wherever `timedOut` did.
  Proof: `cloud_captions_probe.py` DR0 and section 15.
- **#785 — A key that could not be removed is not "could not be saved".** (Recorded
  before the code, 2026-12-28.) `SecretStoreError.unremovable`: "The API key could not
  be removed: …", in both of Settings' key sections. Proof: `cloud_captions_probe.py`
  section 18.
- **#787 — A file this Mac could not transcribe is named.** (Recorded before the code,
  2026-12-28.) `TranscriptFill` words `TranscribeError.failed` as "“name” could not be
  transcribed: …", for the Transcript tab and `get_timeline_transcript` alike. The error's
  own sentence stays: Generate Captions wraps a whole run's reasons in it.
  Proof: `timeline_transcript_probe.swift` T12.
- **#767 — No string a person or an agent reads cites this document.** (Recorded before
  the code, 2026-12-28. Amends CJ-11, CU-7 and CU-30's quoted sentences.) Taken out of
  `detect_fillers`' note and description, the keyed clause ("Keyed: where it would send
  to …"), `set_video`'s, the cursor file's two refusals, `click_color`'s, and the
  Assistant's catalog error. A dev tool's text may cite: only this repository reads it.
  Proof: `tool_text_proof.py` C1, C2.
- **#762 — The tool descriptions say what the app does.** (Recorded before the code,
  2026-12-28. No rule changes.) Nine sentences, among them `scope`'s, whose list of the
  ops with no meaning inside a nest is built from `ReelOp.documentLevelNames`, held
  against the core's own by a proof. Proof: `tool_text_proof.py` D1 to D7,
  `phase9_proof.py`, `phase9_probe.py` 1.
- **#763 — `set_media_color`'s `color` and `set_media_cursor`'s `cursor` publish their
  null.** (Recorded before the code, 2026-12-28.) Two rows of `AgentDeclaration`; both
  keys stay required. Proof: `tool_text_proof.py` N1, `op_argument_proof.py`.
- **#757 — The Save preset dialog names every choice a preset stores**, encoder speed,
  bit depth and stems with the rest, and in an HLG project says Dynamic Range is not one
  (HD-14 (h)). **#792 — The Media tab's Unused only says "nest".** (Both recorded before
  the code, 2026-12-28; read, not proved: one string each.)
- **#734 — A reversed clip whose copy is not ready is named wherever it is drawn or
  written.** (Asked for by the owner, 2026-12-28, with the seven below. Recorded before
  the code. Extends CU-37 (c), CU-38 (c) and CO-22 (f) to it; adds a key to #326's
  `done` answer.) Nothing waits: §7.8 and SR-12 (h) stand. The tools said a first
  render "may take a moment", and answered a slate as a finished picture.
  (a) `BuiltComposition.pendingReverses` is what the build itself read. A list read
  before an export's waits would name a clip whose copy landed during them.
  (b) `render_frame` says "Clip N is drawn as a slate: its reversed copy is not ready."
  for each such clip in the recipe at `t`, ascending, before its last sentence. Save
  Frame stays silent, as it is for a graphic: the canvas shows the slate.
  (c) A finished export answers `reverse_warnings [{clip, message}]`, absent when none,
  counted on the finish line and the queue row after the cursor count and listed in
  their tooltips. Only clips the range plays are named, by the test `ExportSources`
  uses (`plays`, `isHeard`), and the message says what each lost in that file: a slate
  with no sound, a slate, or its sound alone. A GIF or an APNG resolves the reverse
  again for every frame, so it names what its frames drew.
  (d) `set_reversed` answers `reversed_copy`, `ready` or `pending`, and with `pending` a
  `note`: what the clip shows and plays until then, and what makes the copy: nothing in a
  project with no window, nothing after a render that was stopped or failed until it is
  asked for again, the window once its open sheet ends, or the window now.
  `pending_reverses`, the clips still waiting, is in every `project` summary and in
  `get_project`, absent when none: a relink, a paste, an undo and an open reach this
  state too.
  (e) `ensureReversedMedia` under another sheet asks again when that sheet ends. It gave
  up until the next edit, and the Clip tab read "Rendering…" with nothing rendering.
  (f) A render keeps the resolution it was asked with. `render_frame`, Save Frame, the
  qualifier's pick and Export…'s own sheet pin it, as the queue does: an edit during
  their waits published another handle, and a reversed clip then played forwards, neither
  slated nor named. The Look gallery pins its trial handles, which had always drawn a
  reversed clip forwards and a cut-out one whole. Pins are counted, since a queued job may
  write from the same handle, and a copy either found stays ready.
  Proof: `unsaid_proof.py` V1 to V10; Save Frame's and the qualifier's pins were read, not
  driven.
- **#754 — A GIF or an APNG answers its graphics' warnings.** (Recorded before the
  code, 2026-12-28. G-24 (c) has no exception for them.) Each frame is drawn on a key of
  its own; what it warned is recorded on the export's key once the frame is known not to
  have failed. Proof: `unsaid_proof.py` G1.
- **#760 — A graphic that cannot be placed is refused before anything is written, and
  Insert ▸ Graphic… stays open.** (Recorded before the code, 2026-12-28. Extends G-45
  (f).) (a) A graphic whose `meta` leaves a side to a canvas, or a nest, over 8,192 px
  is refused in a sentence that names which; the core's "pass width and height" stays
  for `add_graphic_clip`, which takes them. (b) The placement is tried on the whole
  document, a template's under the name its copy would get, so the clip and track limits
  are answered there too and no copy is left. From File… copies first, since a module
  must be in the folder to compile. (c) Add Shortcut Overlays, through all three of its
  doors, does both. Proof: `unsaid_proof.py` I1 to I5.
- **#764 — Match Audio's sheet counts clips, not renders.** (Recorded before the code,
  2026-12-28. Restores AU-65.) The reference is clip 1, and a clip measured for its tone
  and again for its loudness keeps its number, so the total never grows and the count
  goes back once. Proof: `unsaid_proof.py` A1.
- **#773 — Voice Isolation's and Voice Effect's Status describe the one selected clip
  with sound**, whatever starts first. (Recorded before the code, 2026-12-28. Clarifies
  AU-56 and AU-146.) Several with sound still read "—". Proof: `unsaid_proof.py` A2.
- **#774 — The Media tab, the sheets' readouts and a failed frame's sentence follow the
  project's Timecode.** (Recorded before the code, 2026-12-28.) Export, Speed, Speed Ramp,
  Remove Silences and Remove Filler Words. An audio-only export's length stays in
  milliseconds, Switch by Speaker's reasons in frames (SW-24), and Match Audio's and the
  measurement note's clock in m:ss (AU-121). Proof: `unsaid_proof.py` T1, T2;
  `filler_sheet_proof.py` S1.
- **#775 — Consolidate Media names the cursor files it could not find when there is
  nothing else to do, and counts the ones it copies.** (Recorded before the code,
  2026-12-28. Extends CU-51, whose rule that a missing one is no work stands.) The alert
  and the tool's `note` are one sentence, naming up to three; the tool adds
  `missing_cursors`, absent when none, to both its answers. The sheet's first line counts
  cursor files with movies, so one left behind because its movie's copy failed is listed
  with the failures. A file two media share is named once. Proof: `unsaid_proof.py` C1 to C3.
- **#791 — Switch Angle says why it failed, and a plan made inside a nest is tried on the
  whole document.** (Recorded before the code, 2026-12-28. Extends SW-15 (c).) An error
  goes to the inspector's foot like a refusal. A nest's view cannot count the timeline's
  own clips, so the plan could pass and the edit fail in an alert, with clips selected
  that were never made. `ProjectDocument.tryEdit` is that trial; #760, the Switch by
  Speaker, Speed Up Typing and Generate Captions sheets, `transcribe` (so a paid run's bill
  is still given, #766), File ▸ Import Captions… and a recording's Speed up typing use it
  too. Split at Shot Changes already counts the document's clips.
  Proof: `unsaid_proof.py` N1; `sheet_edits_proof.py` W2, T2, G15; the last three were
  read, not driven.
