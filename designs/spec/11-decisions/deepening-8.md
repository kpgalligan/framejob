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
