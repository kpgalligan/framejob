# Remove Filler Words

Covers: Remove Filler Words
Decision records: `designs/spec/11-decisions/cut-by-transcript.md` (TR-1..TR-10; TR-11, TR-13 and
TR-14 are `get_transcript`'s, in Edit by transcript, and TR-12 is Clean-up cuts'), `creator-jobs.md`
(CJ-3, TX-70), `creator-jobs-2.md` (CJ-10, CJ-12), `creator-jobs-4.md` (TX-33), `assistant.md`
(AI-6, AI-7), `deepening-7.md` (#748), `deepening-8.md` (#774, #788, #789, #790);
`designs/adr/cut-by-transcript.md` (the ADR, closed at TR-14); issue #853 (the owner's answer of
2026-12-30 on a false start).

## Intent
Someone who publishes video and is not an editor, and wants the tool to do the editing work
(MAP.md, the owner, 2026-12-29), says "remove the ums" and Frame Job cuts them on the words' own
timings (#92): the sheet shades what would go, one Remove cuts it, one undo puts it back, and there
is nothing to tune. The owner split the job by who judges (#92, 2026-09-30): a filler is a
spelling, so a command may cut it; a false start is a judgement of meaning, so only the Assistant
cuts one, and only when asked. How thorough the cut must be and what it must feel like are not
recorded; see Open.

## Promises
- P1 [owner 2026-09-30, TR-3] Two paths, split by who judges. A filler is a word on a closed list,
  found by its spelling and cut on its own timing by a command. A false start is found only by
  reading what was meant, so no command offers one; the Assistant may, when the person asks.
- P2 [owner 2026-09-30, TR-4] Clip ▸ Remove Filler Words… is shaped like Remove Silences: a
  sheet, shading on the timeline of what would go, Remove as one undo step, and a tool of its own,
  `detect_fillers`, that answers the same ranges and changes nothing.
- P3 [owner 2026-09-30, TR-1] Every AssemblyAI transcription asks for filler words, so a file
  captioned in the cloud is ready for filler removal with no second upload. Captions never show a
  filler: they are the same as captions made without the request.
- P4 [owner 2026-09-30, TR-2] A transcript made before Frame Job asked for filler words stays good
  for captions. It is made again only when the person asks for filler removal on that file, after
  the estimate has shown the cost; nothing is transcribed again on its own. That is a second paid
  transcription of the file.
- P5 [owner 2026-10-22, TR-7] Filler removal is cloud-only. A transcript made on this Mac is never
  read for fillers; for a file with no filler transcript the sheet says one is needed and offers
  the estimated Transcribe. A person with no AssemblyAI key and no such transcript has no filler
  removal.
- P6 [agent, TR-8] The fillers are um, uh, hmm, mhm, uh-huh, ah, huh, hm, m, er and erm, matched
  ignoring capitals and the punctuation at a word's ends. "Uh huh" as two words is two fillers.
  The list cannot be changed.
- P7 [agent, TR-10] The sheet has no controls to tune and cannot keep a single filler: it shows the
  count and the shading, and Remove cuts all of it.
- P8 [agent, TR-10] It reads the selected clips when the selection holds a clip with speech from a
  media file, and says "Only the selected clips are read."; otherwise it reads every clip. The
  sheet has no menu for this. An agent may name the clips (`clips`), and is told which ran.
- P9 [agent, TR-9] Each run of consecutive fillers is one cut, pauses between them included. It
  widens outward to the 32 ms speech grid, never into the words beside it, then its edges snap
  inward to whole frames. Cuts that touch or overlap join. There is no padding and no threshold.
- P10 [agent, TR-9] A run is left in whole, never trimmed, when it is too short to cut, or when
  cutting it would reach a word of another clip on an unlocked track (read or not), a nest clip,
  or an overlap between two clips on one track or the area around it. The sheet counts these in
  one sentence; the tool lists each under `dropped` with its reason.
- P11 [agent, TR-9] A clip on a locked track is not read, because the cut could neither cut nor
  move it (X14): its filler would stay and everything else would slide. A filler belongs to the
  clip it starts in.
- P12 [agent, #790] Only a clip that plays speech (a file with sound, played
  forwards, its sound on) is counted as locked: the sheet says how many, the tool names them under
  `locked`. A locked title or picture an agent names is answered under `skipped`, like an unlocked
  one.
- P13 [inferred] A clip in reverse, with its sound switched off, or whose file has no audio is
  passed over without a note. A missing file is named ("… is missing, so its fillers cannot be
  found. Relink it, then open this sheet again."). Words inside a nest are read only with that
  nest open. With nothing to read the sheet says "Nothing in scope plays speech from a media file,
  so nothing was read."
- P14 [inferred] A clip that cannot be heard is still read and cut: muted, on a muted track,
  silenced by a solo, or at volume 0. Its file is listed for paid transcription too. Remove
  Silences leaves such clips out; here the person selects, or switches the clip's sound off.
- P15 [agent, TR-10] Remove makes one undo step named "Remove Filler Words". The item sits right
  after Remove Silences… and has no key. The cut itself is a clean-up cut (across every unlocked
  track, all or nothing; Clean-up cuts), and an agent's `ripple_delete_ranges` of the same ranges
  is named "Ripple Delete" (TR-12).
- P16 [owner asked 2026-12-28, #774] The sheet's count ("3 cuts · removes 00:00:01:12") is written
  in the project's Timecode.
- P17 [owner asked 2026-12-25, #748] The sheet follows an edit an agent makes under it (X10): the
  count, the shading and what Remove cuts are the present timeline's. It keeps the scope it opened
  with: when those clips are gone it has no cuts, and never becomes the whole timeline. A paid run
  keeps its row and its Stop, goes on while the app is hidden, and its transcript follows the
  project's first save.
- P18 [owner 2026-11-01, CJ-10] With no AssemblyAI key the command stays usable when a file it
  would read has a current filler transcript. A keyed menu item that is off says so in its title
  as well as its tooltip.
- P19 [agent, CJ-12] The item is off, reading "Remove Filler Words… (needs your AssemblyAI key)"
  with the tooltip "No AssemblyAI API key is set. Set one in Frame Job ▸ Settings… ▸
  Transcription.", only when a clip plays sound from a file, no key is set and no file in scope
  has a current filler transcript. Scope follows the selection, so a selected clip can grey it.
  With no key the files that have no filler transcript stay listed with Transcribe off; saving a
  key turns the item and those buttons on at once.
- P20 [agent, TR-10] Transcribe sends one file per press, one at a time, and uploads the whole
  file's audio. It keeps the language, speaker labels and vocabulary the file was last transcribed
  with and adds filler words; a file never transcribed gets language detection, no speakers and no
  vocabulary. It places no captions and makes no undo step.
- P21 [agent, TR-10] Before any Transcribe can be pressed the sheet says where the audio goes, in
  which region, and that it is deleted once read back; each row shows what would be uploaded and
  its price. While a run goes its row reads Stop, the other rows are off, and Remove is off, so
  Return can neither cut nor cancel a paid upload. Closing the sheet stops the run.
- P22 [agent, #788] However a run ends, the sheet's note carries its report: a
  delete AssemblyAI has not confirmed, a transcript that could not be kept, a fallback model. They
  stay until the next run. A run that fetched its transcript and still has no words from it says
  why. A Stop that came once the transcript was fetched is no failure.
- P23 [agent, #789] A transcript with no words, or none but fillers, is a success
  of a filler run: the file drops off the list and the tool answers `ready`.
- P24 [inferred] A row whose Transcribe cannot run says why: "Save the project to transcribe it",
  "This file is missing. Relink it to transcribe it.", "Nothing to upload · 1 file could not be
  read", "Nothing to upload · 1 file waiting on an earlier delete" (Transcribe tries that delete
  first). A file whose transcript could not be saved stays listed, and Transcribe bills it again.
- P25 [agent, CJ-12] `detect_fillers` reads only kept transcripts, so it needs no key and never
  uses the network. It names the files with no filler transcript under `needs_transcript`.
- P26 [agent, TR-10] `transcribe_for_fillers` is the Transcribe button for a connected agent: the
  same paid upload of one file, answering `ready`. A file that is already ready uploads nothing
  and needs no key. It refuses a missing file, a file no clip plays, and an upload with no key, in
  the key's sentence. The `ready` answer is judged by the document as it is when the run ends
  (#788).
- P27 [agent, TR-10] The built-in Assistant can never call `transcribe_for_fillers` (X5): the
  refusal points at the sheet, which shows what is uploaded and what it costs. Asked to remove the
  filler words, it finds them only in files that already have a filler transcript and reports the
  rest.
- P28 [agent, TR-8] A word on the list is dropped from captions made from an AssemblyAI
  transcript, even one said on purpose; the kept transcript holds every word as heard. Captions
  made on this Mac are not filtered.
- P29 [agent, TR-2] A transcript made for filler removal also serves Generate Captions with no
  second upload, while the language, speaker labels and vocabulary asked for are the same.
- P30 [owner 2026-12-30, #853] A false start goes to the Assistant: when the person asks, it reads
  the clip's words and their times, makes its best guess, cuts, and says which words it cut. It
  does not propose and wait, and the cuts are ordinary and undoable. This replaces the owner's
  wording of 2026-09-30, TR-5 ("the assistant proposes"); the app already does it.
- P31 [agent, TX-33] The Assistant says which words it will cut and cuts them in one step, "Ripple
  Delete", over the range the Transcript tab cuts when the same words are deleted by hand. Reading
  the words never uploads audio and needs no AssemblyAI key (TR-5).
- P32 [owner 2026-12-30, #853] The Assistant does not wait for a go-ahead before it cuts (P30);
  the cuts are undoable.

## Accepted limits
- L1 [agent, TR-8] A real "ah" or "er", or the letter "M" said aloud, is cut as a filler and
  dropped from cloud captions. A filler the service returns that is not on the list stays, in the
  cut and in captions. AssemblyAI publishes no filler list for the model Frame Job asks for first.
- L2 [measured, ADR cut-by-transcript] The service misses fillers, and one it does not return is
  not cut: on the live run it returned seven fillers, all on the list, and missed one scripted
  "uh" of eight.
- L3 [agent, TR-9] The cut is only as tight as the words' timings. Up to a frame of a filler can
  remain at each end, and up to 32 ms more where a word touches it.
- L4 [agent, TR-9] Speech in another clip is protected from the cut only when that clip's file has
  a kept AssemblyAI transcript. Speech on another unlocked track with none is not protected.
- L5 [agent, TR-10] A file last transcribed with speaker labels is billed again with the speakers
  surcharge, and its vocabulary carries over unseen; the person sees the price first.
- L6 [inferred] An agent's `transcribe_for_fillers` run has no Stop.

## Not wanted
- N1 [owner 2026-10-22, TR-7] This Mac's recogniser as a filler source: on the owner's scripted
  sample it recognised 98.3 % of the other words and kept 1 of 8 fillers. One speaker, one script,
  one Mac; a later engine that keeps fillers would be a new decision.
- N2 [owner 2026-09-30, TR-3] A command or pipeline that picks a false start by its meaning: that
  is a judgement, and it stays in a conversation the person started.
- N3 [agent, TR-10] Tuning controls on the sheet: the cut has no threshold, so there is nothing to
  tune.
- N4 [agent, TR-9] Trimming a cut to fit beside a word, a nest or an overlap: the run is left in
  whole, so every edge that is cut is a grid edge.
- N5 [agent, #748] Refusing Remove because the project changed under the sheet, as other commands
  do: the sheet reads in one pass, so it reads again instead.
- N6 [agent, AI-7] The Assistant asking first and then starting the paid transcription: the tool
  is withheld outright, as cloud `transcribe` is, and the upload stays a person's press.

## Open
- Intent: no record says how thorough the cut should be (it leaves a filler in whole sooner than
  risk a word, and has no "keep this one"), which recordings matter most, or what it must feel
  like. The paragraph above is a reading of #92 and the pages. Owner to supply.
- TR-3 was amended by TX-70 (confirmed by the owner, CJ0a's question 7, 2026-11-01): a false start
  that repeats words is found by a review pass and offered struck for review. It is not built (no
  review pass, no `review_transcript` tool, no Fillers box of CJ-12), and `cleanup/false-starts`
  says there is no command for a false start. The owner, 2026-12-30 (#854): it is still wanted,
  and it strikes for review; it does not cut. The line is Edit by transcript's
  (`edit-by-transcript.md` D2).
- A clip that cannot be heard is read, cut and listed for a paid upload (P14), while Remove
  Silences leaves it out. No record decides this; the page is its only source.
- The filler list (P6) was built from AssemblyAI's pages for other models and one live run. Nobody
  was asked whether the list should be editable, or whether "ah", "er" and "m" belong on it.
- #748 and #774 are recorded "Asked for by the owner" (#774 by #734's head sentence, "with the
  seven below"): the ask is the owner's, the behaviour chosen is not attributed. #788, #789 and
  #790 sit under #766's "with the rest of the batch", which names no extent, so their lines are
  tagged `agent`.
- `cleanup/filler-transcripts` says closing the sheet stops a run; #748 says a hide or a minimize
  sends the sheet the message a close does, and that the paid run goes on while the app is hidden.
  Which of the two happens to a run when the window is minimized is not stated on the page.
- FIL-1 (a real recording's filler cut) and AS-10 (false starts with a real key) are person checks
  in `docs/manual-checks.md`; every proof used synthetic speech, and no record says a person has
  run them.
