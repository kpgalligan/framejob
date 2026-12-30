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
- **#730, #658 — On a row marked mixed, the value shown is an edit once somebody types or
  picks it.** (Asked for by the owner, 2026-12-28, with the audit's third batch. Recorded
  before the code. Amends #746 (e), #749 and FV-35's last finding.)
  (a) A number field, a quick pick, a color swatch, Fit to's timecode and a graphic's
  one-line string take the row's mixed test. The value shown, typed or picked, is written to
  every clip the row applies to, as one undo step: the first clip's exact value, never its
  rounded text. Typed means a key or a paste changed the text since it took the focus, so
  typing a value and then the old one back counts. Whether the row is mixed is asked as the
  text is typed and again at the end, and only of the clips the field was built for
  (`InspectorBinding.here`), so a clip selected, or changed by an agent, while the field is
  still focused is not written.
  (b) A visit still writes nothing: clicking in and leaving, Return without typing, Esc, a
  text that says no number, and opening the color panel.
  (c) A control whose row speaks for more than it writes asks about what it writes: a
  wheel's master field, a curve point's fields, a qualifier range's fields.
  (d) **Multi-line text is left out**: Text ▸ Content and a graphic's multi-line string. A
  letter typed and deleted over forty selected captions would give them all the first
  one's words. The filter's position pop-up is a move, not a value, and is left out too.
  (e) #658: a swatch unbinds the shared color panel, gives it its own color and only then
  binds it. AppKit sends the panel's action when its color is set (measured at FV-35), so
  the swatch clicked before took the new one's color.
  Proof: `several_clips_proof.py` M1 to M12.
- **#758 — A row or a section differs when any selected clip does, and a reset gives each
  clip its own default.** (Recorded before the code, 2026-12-28. Amends CI-9.)
  (a) `InspectorBinding.anyClip` and `eachClip` run a test or a write for each selected
  clip as if it were the only one. The row's mixed test was not the answer: a shadow's Blur
  is "mixed" between a clip with no shadow and one with, and resetting both would turn the
  first one's shadow on. Only a clip that differs is written, so its other values stay. With
  one clip selected a row's write is what it was, whether or not it differs.
  (b) CI-9's rule that `differs` is false right after `reset` stands, and now holds for 3D
  Look with only some of the clips filmed: its Reset writes the filmed ones.
  (c) The header's words stay the first clip's, or the section's own word for a selection
  that disagrees (CO-94's "on"), except that a first clip's words which hide another clip's
  change read "mixed": "none" beside Reset would be false.
  (d) Hide While Silent's Pre-roll, Hold and Fade had no default to differ from, so their
  Reset to default was grey with one clip too; it works.
  Proof: `several_clips_proof.py` D1 to D10.
- **#750 — Fades' Reset is about the two lengths.** (Recorded before the code, 2026-12-28.
  Restores CI-9.) A shape with no length is nothing to clear, so it brings up no Reset;
  Reset keeps the shapes, as before, and a shape goes back through its row. Proof:
  `several_clips_proof.py` F1.
- **#751 — One current track: the earliest selected clip's, the front-most of those that
  start together, else the front-most track.** (Recorded before the code, 2026-12-28.)
  `ProjectDocument.targetTrack` is the one rule and `currentTrack` reads it. Close Gap,
  Select All on Track, Insert and Overwrite took the first clip in stored order. The tie goes
  to the front, not to the lower id, because synced cameras start together and a person can
  see a lane but not an id. Proof: `several_clips_proof.py` T1, T2.
- **#769 — A selection set after an edit is drawn.** (Recorded before the code,
  2026-12-28.) An edit posts before the selection moves, so Switch Angle, and Switch by
  Speaker's sheet and tool, left the window showing nothing selected, or too few.
  `ProjectDocument.selectAfterEdit(_:)` sets it and posts; it is called only once an edit
  has landed. Proof: `several_clips_proof.py` S1; `sheet_edits_proof.py` W3.
- **#772 — Marks and menu commands speak for what shows; the inspector holds what is
  stored.** (Recorded before the code, 2026-12-28. Amends CI-12, ST-15, CO-30 (e) and GR-7's
  menu.) `InspectorTab.showsPicture` is a clip with pixels whose picture is on. The strip's
  and the lane's motion marks, and Clip ▸ Motion, Look, Remove Background and Film in 3D, ask
  it, so a detached sound, or a camera Switch by Speaker turned off, claims and takes none of
  them. The inspector still asks `hasPixels`, because the settings are kept and come back with
  the picture; Motion presets' Preview is dimmed, and Import LUT…, the inspector's own
  button, still works, as Analyze Now does for a picture (a video clip that is off wants no
  masks until it is back). Clip ▸ Camera Layout, Follow Subject and Auto Zoom have
  the same gap under rules of their own (#844). Proof:
  `several_clips_proof.py` P1 to P4.
- **#782 — What counts as behind a blended clip is what draws there.** (Recorded before the
  code, 2026-12-28.) Not a sound, a clip with its picture off, a clip on a hidden or a matte
  track, or a nest holding none that draws. An adjustment clip draws nothing but grades the
  canvas too (GR-6), so it counts only when its grade can lift black, on the clip or at an
  action's end (`VideoPane.liftsBlack`, what each step of `framejob_adjust_fragment` does to
  black; any look counts, though not all lift it). A clip that is not drawn itself gets no
  note, since it "reads black" nowhere. A new grade key that lifts black is added there.
  Proof: `several_clips_proof.py` B1 to B5.
- **#776 — Add Media… lists the media types and `.cube`, never a project.** (Recorded before
  the code, 2026-12-28.) `readableTypes` keeps the project for File ▸ Open…, the Dock and a
  drop on the window, which open one. Relink… and Locate… still list nothing, since a
  missing file may be a kind no panel names. Proof: `several_clips_proof.py` O1.
- **#747 — The loop wraps forward play only.** (Asked for by the owner, 2026-12-28, with the
  second half of the audit's third batch. Recorded before the code.) `timeAdvanced` was the one
  wrap that asked for a moving player and not for a forward one, so J from past a loop's end
  jumped to its start. Reverse play runs on past both ends. Proof:
  `drags_and_keys_proof.py` L1 to L3.
- **#771 — A band drag's readout gives the times the project holds.** (Recorded before the
  code, 2026-12-28. Amends CI-11.) A tick the core refuses is still swallowed, and the text,
  and on the timeline its place, stay with the band (`ActionDragSession.placed(in:)`); each
  tick's op is still the base and the pointer's travel. An action removed under the drag
  leaves no readout. Proof: `drags_and_keys_proof.py` A1 to A4.
- **#777 — The nudge keys are the ones that type `,` and `.`, and ⇧ is read from the
  event.** (Recorded before the code, 2026-12-28.) `EditorKey.nudge` asks what was typed, then
  what the key types alone, then, for a punctuation key, what it types with ⇧.
  (a) What was typed comes first: ten of the installed layouts (Ukrainian, Azeri) have `,`
  over `.` on one key, and a typed `,` must not move a clip later.
  (b) What it types alone makes ⇧, and ⇧. work where they type `;` and `:` (German, Spanish,
  Italian, the Nordic ones and some seventy more).
  (c) French and Belgian type `.` only with ⇧, over `;`: that key alone moves one frame
  later. Only for punctuation, or a plain 7 on a Russian layout would nudge.
  (d) The separate `<` `>` key no longer nudges; it was never documented, and moved
  ten frames LATER with ⇧ and one earlier without. The keypad's keys stay out (#61).
  Two other faults of non-US layouts, the letter keys where a layout types no Latin letters
  and Turkish's I, are #846. Proof: `drags_and_keys_proof.py` K1 to K3.
- **#779 — An auto-sized text's side handle starts from the width of its words.** (Recorded
  before the code, 2026-12-28.) `text.width` is where the words wrap, and the renderer adds the
  outline's or the backdrop's margin, and a word caption's room, outside it; the drag
  started from the whole box. It measures the text it writes, the action's end when one is
  selected. A width stored by an earlier drag stays: nothing tells it from a chosen one.
  Accepted: the width follows the pointer by the box's proportions, as a fixed one's does, so a
  wide margin makes the edge lag the pointer. Proof: `drags_and_keys_proof.py` W1 to W3.
- **#780 — A dragged header's line marks the gap the track lands in, and is drawn while it is
  dragged.** (Recorded before the code, 2026-12-28.) Going down that is below the row under the
  pointer, since the tracks it passes move up (`TrackDragSession.lineRow`). A change to
  the track list under the drag ends it: its rows were counted at the press. Proof:
  `drags_and_keys_proof.py` H1 to H4.
- **#781 — Zoom to Region and Place on Canvas end when the playhead leaves the clip, however
  it moves**, as Aim 3D Camera does (ST-15). (Recorded before the code, 2026-12-28.) With Loop on
  over that clip they end at the first wrap, since its end is reported first.
  A mode that ends hands on the keys only when it held them, or nobody did, and to the canvas
  only while a selected clip is drawn there, else to the editor, whose arrows step frames: one the
  playhead closes must not take them from a field, the transcript or a curve, where ⌫ would then
  delete the clip. With no clip selected, or adjustment clips alone, which are never drawn there, there
  is nothing to nudge: they go to the canvas, so Space still pans after a Qualifier pick (2026-12-29). Crop mode has the same gap by playback and a scrub, and is left to #845, because a
  loop over the clip being cropped must not end it. Proof: `drags_and_keys_proof.py` R1 to R4.
- **#783 — A word clicked in the transcript is the word lit.** Recorded with TX-22, as its
  amendment, in [`creator-jobs-3.md`](creator-jobs-3.md). Proof: `transcript_tab_proof.py`.
- **#731 — `fitText` measures the size it answers.** (Recorded before the code, 2026-12-29, with
  the three below: the docs audit's Graphics batch.) It scaled one width measured at size 100, but
  a width is not in proportion to the size: `letterSpacing` is so many pixels at every size, and a
  face with an optical-size axis (Source Serif 4) narrows as it grows, so that one was wrong with
  no spacing too. It now closes in on the largest whole size whose measured width is at most
  `maxWidth`, from the old answer and then from the line through the last two widths, by halves
  once eight guesses have not closed it, which no fit tried has needed: three or four measures as a rule, each memoised. `max`
  itself, whole or not, is still the answer when it fits, `min` when nothing does, `max` for a text
  that measures zero. A graphic in a project that fits a spaced text or one in Source Serif 4
  draws it at another size from now on.
- **#759 — A line with nothing to draw keeps its height in `textLines`.** (Recorded before the
  code, 2026-12-29.) usvg keeps a tspan's `dy` on its characters, so an empty line lost its own,
  and so did the second of two lines of one space, which the default `xml:space` collapses. Such a
  line, empty or whitespace alone, is written with `dy="0"` and its height is added to the next line
  that draws; still one `<tspan>` per line. A `lineHeight` that is not a number (`"1.5em"`,
  outside the typings) cannot be added up and is written on each line as before.
- **#732 — End screen and Donut chart are held to the safe height in portrait, and 1080 × 1350 is a
  shape the templates are tested at.** (Recorded before the code, 2026-12-29. Amends G-44 (b) and
  (g), VR-44, VR-47.)
  (a) End screen's column: the two spaces and the circle, with 24 units spare above and below for
  its overshoot, shrink together, the circle at most 0.62
  of a space's height, as in landscape. Donut chart's: the ring gives way to the legend, but not
  below 0.55 of what the title leaves, and the rows take the rest. At 1080 × 1920, 1920 × 1080 and
  1080 × 1080 every frame is byte for byte what it was.
  (b) `templates.rs` holds the seventeen at 1080 × 1350 too, and `vertical_templates.rs` the six's
  text. Its "outside title-safe" is a pixel WHOLLY outside: 95 % of 1350 is half a pixel, which
  News ticker's band ends on. The three older shapes have whole edges.
  (c) **A project's older copy of either is brought up to date by Make Vertical**, as VR-44's six
  are, because that command is how a landscape end screen gets to 4:5: their two earlier texts and
  the new one join `shippedRevisions`, and the trap holds the table to those two as well. The
  other fifteen are still never rewritten.
- **#761 — The Bar chart's and Line chart's scale is 1 only when there is no range**, not whenever
  the data is below 1. (Recorded before the code, 2026-12-29. Amends VR-43 and VR-47's G2: Bar
  chart's text differs by more than its unit line, and its frames are the shipped ones for whole
  values that fit, but for (b)'s dip.)
  (a) A figure shows decimals: in Bar chart as many as the value with the most has, for every bar,
  up to three; in Line chart's callout as many as the last value has, up to three. Whole values are
  drawn without any.
  (b) So Bar chart's figures share one size, the largest from 8 to 34 units at which the widest final
  figure fits its bar's slot (at 8 a crowded chart's may still run together), and a figure stays at its value once its bar has first reached its
  height, where it used to dip with the spring.
  (c) A project's older Bar chart is a shipped revision that is no longer the current one, so Make
  Vertical updates it in a copy and lists it in place.
