# Spec §11 — decisions: Deepening, regions measured from the whole picture onward (road map 7)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

The entries continue [`deepening.md`](deepening.md), so a citation never has to say which file. This
file holds #827, and a new decision of this kind is appended here. It is new because
[`deepening-6.md`](deepening-6.md) had reached the spec's ~500-line split rule (2026-12-22).

- **#827 — `video.obscure` and `video.spotlight` are measured from the centre
  of the WHOLE picture, not the cropped one (format version 48).** (Owner,
  2026-12-22, asked after the review of a first fix. Recorded before the code.
  Amends §4.3's Spotlight and Obscure, §5.2, §5.3's "one region frame", #825
  and VR-25's backdrop.) Measured from the cropped picture's centre, a region
  slid across the picture by ((l − r) ÷ 2, (t − b) ÷ 2) of every crop, so
  Clip ▸ Camera Layout, which crops the camera round the person, showed what
  a region hid.
  (a) Tried first and dropped: moving the regions wherever a crop is
  written, in the layout's end and each later one. Its review found ten ways
  back to the leak, all from one cause: numbers true under one crop, stored
  where another can come into force. Deleting or retiming the layout, editing
  an action before it, one write to two camera pieces, a value dialled with a
  later zoom selected. The frame ends the class. A crop, made by hand too, no
  longer moves a region, and one list hides the same place on every clip that
  shows the picture.
  (b) What changes. `x` and `y` of both count from the picture's own centre,
  which is where `x`, `y`, `scale` and `rotation` already pivot (§5.3). The
  recipe carries them as stored; `LayerUniforms` takes the crop's shift off
  for the shader, whose frame stays the cropped rectangle. A clip with no
  crop, or one whose centre is the picture's, is drawn to the same bytes.
  `add_zoom_action`'s region, a cursor click's `q` and the Zoom to Region band
  stay in the cropped frame: they are arguments, solved once at a time whose
  crop is known, and nothing stores them.
  (c) A project of version 47 or earlier is converted when it is read
  (`format_regions.rs`): each clip's base and each action's end, in every
  nest too, hides and lights afterwards the part of the picture it did
  before. An end that crops and named no region slid it, so the end is given
  the list it settled at: a place a person had corrected for by eye stays
  corrected, and a project laid out before this keeps the regions it showed,
  wrong or right. Nothing guesses which was meant. A file saved since is
  refused by an older build in the usual sentence.
  (d) Add Region, Place on Canvas and the Spotlight checkbox put a new one
  where the picture SHOWS it at the playhead: on a cropped clip the centre of
  what is left, not of the whole.
  (e) The backdrop (#825) keeps its regions' numbers: it drops the crop, and
  the crop no longer places them. An action that moves one is still grown
  over.
  (f) Accepted. An agent's `x` and `y` mean another place on an off-centre
  crop than they did. Clips copied in an older Frame Job and pasted in this
  one are read as this one's. An end written by an agent that names a region
  without its `x` or `y` is given them by the conversion, so it ramps where it
  used to jump. In touching actions with a `smooth` one among them that crop
  off centre, a converted region can stand up to some tens of pixels off its
  old place partway through: that curve eases a sum and its parts apart. Every
  state between them is exact. A crop that eases while a region's list switches (another
  count, kind or shape) used to carry the region along until the end, and no
  longer does.
  (g) Proof: `core/tests/schema_v48.rs`, `core/tests/kept_regions.rs`,
  `core/tests/background_regions.rs`, `obscure_hides_proof.py` K1 and Y1…Y6,
  `docs_bugs_a3_proof.py` K14…K16, `obscure_handles_probe.py` (outlines, grips).

- **#746, #728, #729 — A number field writes only what was typed in it, and a
  sheet's number is read from its text, never through AppKit's validation.**
  (Asked for by the owner, 2026-12-22. Recorded before the code. Amends SR-24
  (d), VR-29, VR-39, SW-26, CU-76 and CU-93's number fields.) One cause: a
  field holds rounded TEXT, and its text was read back as its value.
  (a) **The inspector** (`OptionFieldControl`, `InspectorTimecodeField`).
  Focus puts the value's rounded text in the field; leaving it wrote that text
  back whenever it was off the exact value, so a visit to Rate made ×0.3333…
  ×0.33. A field now remembers the text focus gave it and writes nothing while
  that text stands. It also writes nothing over a value that changed under it:
  a clip dragged while its X or In field has the focus is not put back when the
  field is left.
  (b) **The sheets** (`SheetNumberField`, new). AppKit's `doubleValue` runs the
  field's formatter over text being typed. A text it refuses answers the typed
  number once and empties the field, so every later read is 0, clamped to the
  range's LOWEST value; a text it takes is rewritten, so "1." loses its point.
  The field keeps its value apart from its text: `value` answers the exact
  number while the text is the one that value was shown as, else what the text
  says, held to the range, and reading it changes nothing. It reads the Mac's
  own number format, or a point or a comma as the decimal mark, with the
  field's own unit typed or not. Text that says no number, or could say two,
  cannot be left and the button beeps. Two reviews set how strict that is: the
  first build put the last value back and applied it, and the second took "50%"
  for ×50, "300ms" for 300 s and "1,500" for ×1000. So another unit is refused,
  and so is one mark before exactly three digits, unless it is the Mac's own
  decimal mark, follows a lone 0, or is how the field itself writes a number in
  its range ("1,000").
  (c) Speed, Speed Ramp, Retime Range, Switch by Speaker, Follow Subject, Make
  Vertical Version, Auto Zoom and Speed Up Typing pull a number back to the
  nearest end of its range when the field is left, as their pages always said,
  so their fields refuse no number. Each ends the field's editing before its
  button acts: a sheet that stays up shows the number it would use.
  (d) Remove Silences and Export keep what their pages say: a number out of
  range stays in the field and the button beeps. Their fields (`holds`)
  refuse to be left, with no AppKit formatter, and are read by (b)'s rule:
  changing another
  control used to empty the field and then cut at 0.05 s, or export at
  16 pixels.
  (e) Accepted (amended by #730: not on a row marked mixed). Retyping the very
  digits a rounded value shows writes nothing;
  the menu beside the field, or another digit, does. A number typed in a sheet
  is taken to the decimals the field shows, as leaving the field always did.
  (f) Proof: `number_fields_proof.py`, `docs_bugs_a3_proof.py`'s inspector rows,
  `speed_sheet_probe.py`, `retime_proof.py`, `speed_audio_probe.py`.
- **#741 — A photo's size is the one it is shown at.** (Asked for by the
  owner, 2026-12-22. Recorded before the code.) `probeImage` stored the file's
  pixels as they lie, while every decode turns them by the EXIF orientation, so
  a portrait phone photo was measured on its side.
  (a) Orientations 5 to 8 swap width and height. The mirrored and upside-down
  ones, 2 to 4, keep them.
  (b) **A saved project is corrected when it is read**
  (`ProjectDocument.correctingTurnedStills`), the last of `repairingMedia`'s
  repairs: an image whose stored size is exactly its file's unturned one, and
  whose file says it is turned, takes the turned size. It is no edit, makes no
  undo step and dirties nothing; the next save writes it. At rest the picture
  does not move: a still is drawn at its DECODED size times the clip's scale.
  What changes is what reads the stored one: the selection box, Fit and Fill, a
  crop's limits, a framing, the Media row, and two things in the picture, both
  worked out wrong before. A Slide In or Out travels from the photo's true edge,
  so a finished project with a slide on such a photo exports that slide
  differently, and a dissolve or Zoom into it weighs the outgoing clip by the
  photo's true box. Keeping the wrong size to keep those frames was weighed and
  not chosen: every later Fit and selection would stay wrong. A clip placed
  before keeps its scale, so one that ran off the canvas still does until Fit
  is pressed.
  (c) A photo whose file is missing is left; Relink… probes it again. A canvas
  made from such a photo keeps its shape, since it is the project's.
  (d) Proof: `turned_photo_proof.py`.
- **#740 — A length nobody gave is a whole number of frames.** (Asked for by
  the owner, 2026-12-22. Recorded before the code.) The defaults of
  `freeze_frame` (2 s), a new text, shape, graphic or adjustment clip (5 s) and
  a new action (1 s) go through the snap a given length does, and hold at least
  one frame, as `whole_media_length` has always done for an image. At 23.976,
  29.97 and 59.94 fps a still now ends where the rest of its clip begins, so
  the cut takes a transition and a roll. At a rate that divides the timescale
  nothing changes. Clips already saved keep their lengths. Proof:
  `core/tests/default_lengths.rs`.

- **#831 — A save gives `graphics/` files of its own, and nothing the app
  writes in place is left read-only by one.** (Asked for by the owner,
  2026-12-25. Recorded before the code. Amends §5.6's save.) A save in place
  hard-links every unchanged file from the package it replaces. macOS then
  keeps that package as a version of the document and takes the write
  permission off its files (0444, the attribute
  `com.apple.genstore.orig_perms_v1`), and one file under two names has one
  mode. So everything but `project.json` was read-only from the first save on:
  an agent could not change its own graphic, an editor could not save one, and
  the masks of Remove Background could not grow.
  (a) Once the new package is in place, each linked file of its `graphics/` is
  replaced by a clone of itself (`COPYFILE_CLONE`: no space on APFS, dates
  kept), with the write permission macOS took given back. The kept version
  keeps the old file, so an edit in place no longer reaches into it either. A
  file that cannot be cloned keeps its link: a save never fails for this. Being
  replaced wakes the store's watch, which opens every file by path again. After the swap and not before it: a program that wrote the old
  file while the package was being saved would have written the one that was
  about to be thrown away. A file that changes while it is cloned is cloned
  again.
  (b) A package saved before this is mended the same way when it opens, and the seed of a
  restored untitled project with it. The attribute is on every file of a kept
  version and says which write bits macOS took (measured: 4 the owner's, 8 the
  group's, 16 the others', 0 none), so a file a person made read-only gets nothing back.
  (c) `GraphicStore.land` renames its `.partial` into place, which asks
  nothing of the file it replaces, as every other writer of the app does.
  A file the app copies in order to write in it is made writable first
  (`MaskPack`'s merge, the AV1 copy of #216-S), and so is a font or picture
  copied into `graphics/`. G-23 (f)'s verdict on a font holds for the same
  bytes under another file number, which every save now gives it.
  (d) `cache/` and `media/` keep their links and stay read-only. The app only
  ever replaces those files whole, and cloning gigabytes of footage at every
  save on a volume that cannot clone would copy it.
  (e) Proof: `saved_files_proof.py`.
- **#756 — A presets file that cannot be read is kept beside the new one.**
  (Asked for by the owner, 2026-12-25. Recorded before the code.)
  `ExportPresets.json` that is there and is not a list of presets reads as no
  presets, as before, and is moved to `ExportPresets.damaged.json` (then
  `-2`, `-3`; never over an earlier one) by the next Save…. A list with a record
  that has no name counts too: that one is not listed, and the rewrite would
  drop it. When the new file then cannot be written the old one is put back. When it cannot be
  moved nothing is written and the sheet beeps. The question that asks for the
  preset's name says so. Delete changes nothing and beeps: writing
  the rest back would drop what could not be read. No alert when the sheet opens,
  as the store's own rule has it. Proof: `input_fixes_proof.py` P1…
- **#748 — Remove Silences and Remove Filler Words follow an edit made under
  them.** (Asked for by the owner, 2026-12-25. Recorded before the code.) The
  window's commands are off under a sheet, but an agent's are not, and both
  sheets kept the times they had measured at open. They now read the project
  again at every change of it, an opened or closed nest included, so the
  count and the shading always describe the timeline they are over and Remove
  cuts what is shown. Remove Filler Words keeps the scope it opened with, those
  clips or all of them: one whose clips are gone has no cuts, and never becomes
  the whole timeline; Remove Silences' "Selected clips" are those selected at
  open too. The paid run keeps its row and its Stop, goes on while the app is
  hidden, and its transcript follows the project's first save. A hide and a
  minimize send the sheet the message a close does, so each sheet measures
  again when it is back on screen. The refusal other commands make (AU's weak match, CJ-29)
  was not taken: those have measured something that takes seconds, or asked a
  question about one state, while these two measure in one pass over what is
  in memory and show the result all the while. Remove Silences also left its
  shading on the timeline after Cancel: a number field that had the focus ended
  its editing after the teardown and measured once more. A sheet that has gone
  measures nothing. Proof:
  `input_fixes_proof.py` C1…
- **#786 — A caption time is bounded field by field.** (Asked for by the
  owner, 2026-12-25. Recorded before the code.) Each of hours, minutes and
  seconds, and the sum so far, is held to the 1,000,000 s limit before it is
  multiplied, so no number overflows: such an entry is skipped and named, as
  the limit always meant. Proof: `input_fixes_proof.py` T1…
- **#749 — Esc throws away what was typed in every inspector field.** (Asked
  for by the owner, 2026-12-25. Recorded before the code. Amends K-4 and
  #746.) The name field, the timecode field and the text area do as the number
  field does: the stored value comes back, the keys go to the editor, and
  nothing is written. No question first, unlike the canvas editor's K-2: the
  field is one value and Esc is the way to leave it alone. An input method
  composing keeps its own Esc. The name field and the text area also take
  #746 (a)'s rule, which they lacked: text nobody changed is not written over
  a value that changed under it. Proof: `input_fixes_proof.py` E1…
- **#722 — A drag that comes back to its start is no edit.** (Asked for by the
  owner, 2026-12-25. Recorded before the code. Amends #8's eighth decision.)
  Each tick of a live edit is applied to the project the gesture began with,
  so an answer of "nothing changed" says the gesture is back there: that
  project is put back, and letting go registers no step. A refused or invalid
  tick still leaves the last good frame.
  (a) One identity is not a return: `rate_stretch` past the speed range, or to
  under a frame, answers one too (#88). It goes on holding the last rate that
  fitted (`ReelOp.overreaches`).
  (b) `rate_stretch` to the clip's own end is an identity at any speed, as
  `set_speed`'s duration is. It wrote the rate again from the rounded source
  length, so a stretch brought back could leave the rate a hair off and a step.
  A trim, a stretch and a roll also take an edge's own time as it is, and the
  drag that sends them gives it, which at 7 fps may be a tick off the frame grid.
  (c) A curve reads back as none while its point crosses the straight line, so
  the plot shows the drag's own list until it ends.
  (d) Accepted: what adds up its travel in steps, a colour wheel or a curve
  point, comes back to its first value only when the sum does, and a scale or a
  crop measures from its handle, not from the press. With an action selected a
  value set back to the clip's own is still a value the action sets.
  Proof: `input_fixes_proof.py` L1…, `core/tests/edit_tests.rs`.
- **#721 — A fade length an action leaves behind has its own corners in the
  envelope.** (Asked for by the owner, 2026-12-25. Recorded before the code.
  Amends §7.2 and AU-114.) The envelope is straight lines between breakpoints,
  and the fades' came from the clip's own lengths alone. The gain at each one
  did read the ended action's length, so a fade out set by an action was one
  line from the action's end to the clip's. The corners, and a shaped fade's
  samples, now come from every distinct pair of fades the clip can have in
  force: its own, and the one after each audio action. A corner that is not in
  force where it falls lies on a straight line and is merged away. The plan of
  a clip whose actions change no fade is unchanged. Proof: `fade_shapes.rs`, `sound_timing_proof.py` F1.
- **#733 — `transcribe` places nothing on a project that changed under it.**
  (Asked for by the owner, 2026-12-25. Recorded before the code.) It keeps the
  project and the open nest it read the clips from, and before it places it
  refuses unless both are still the document's, as `split_at_shots` and
  `sync_audio` do. `place: false` edits nothing and answers as it did. The
  whole project is compared, not the clips alone, because the cues are also laid
  out against the tracks and the canvas. A refused AssemblyAI run has been paid
  for: the sentence says so, and, when every transcript is in the folder the
  project reads by then and is of the file its media names by then, that the
  same call without `refresh` is not billed again. A save during a run moves
  that folder, a first save too, so the transcripts are carried to it however
  the run ends, and never over another that is as new or still owes a deletion.
  Deletions still owed are named, billed or not. Proof:
  `sound_timing_proof.py` T1–T4, P1.
- **#736 — A whole AAC file whose reader ends early has a waveform.** (Asked
  for by the owner, 2026-12-25. Recorded before the code. Amends S1-23.)
  Measured over 600 files ffmpeg wrote: about one in seven at 16 to 48 kHz
  completes short of its track's end, by up to 1,088 frames. That is Apple's
  AAC decoder delay, 2,112 frames, less the 1,024 the file declares.
  (a) At the END of the last range of the track, a reader that COMPLETED may
  fall short by less than two of the track's packets (its format's frames per
  packet over its rate). PCM's packet is one frame and a format that states
  none gets nothing, so neither gains. The start, an internal gap and an end
  before the last range keep S1-23's rule.
  (b) When the last retry could not READ a file it found, the media is
  remembered in that project until a pass is asked for it again. Everything
  that said to try again in a moment says its sound could not be read instead,
  Duck by Speech, Hide while silent and Speed Up Typing too; `detect_silence`
  names it under `unreadable_media`, not under a key that says to call again;
  and an export that waits for a gate's, a leveler's or a de-esser's level
  fails at once, naming the clip. A cache that could not be written, or a file
  that was not there, reads as it did.
  (c) A project renamed, moved, saved elsewhere or saved for the first time asks
  for its caches again, since a pass under way wrote for the old folder (amends
  #178's first limit); that pass writes no more, which made the folder again where
  a moved package had been. Proof: `peaks_probe.py`,
  `sound_timing_proof.py` C1–C9, U1.
- **#737 — Synchronize Audio plans for a detached sound's picture.** (Asked for
  by the owner, 2026-12-25. Recorded before the code. Amends SY-4 and SY-16.)
  `move_clip` takes the linked partner with it, so the partner is part of the
  plan.
  (a) SY-16's head trim is made on each half by what that half would lose
  before 0, each `alone`; the partner under a frame long after it refuses.
  (b) SY-4's neighbour check covers the partner's span on its own track, its
  own other half left out, since one move carries both. Two clips the command
  itself moves are compared where they land as well as where they stand: the
  moves run in order, so one in the way now is named as in the way now.
  (c) Both halves of a pair in one command: refused when either would move,
  since one move carries both.
  (d) A partner on a locked track is not carried (AU-91), so it is not planned.
  (e) A row whose move carries a partner says so: `linked: {clip, start,
  trimmed}`.
  (f) A trim runs before the move, so a transition into the next clip may be
  over half of what it leaves, and the core refuses it while the move goes on.
  That is refused in the plan, for the clip itself as for its partner; so is a
  drift correction that leaves a clip too short for the transition before it.
  Proof: `sound_timing_proof.py` K1–K5, K7–K14, Y1, Y2.
- **#738 — A detached sound's drift is left, and said.** (Asked for by the
  owner, 2026-12-25. Recorded before the code. Amends SY-8.) A linked clip's
  speed may not change (AU-94), so the correction was refused by the core and
  the move landed alone, reported as corrected. A fourth case is left: a drift
  that would be corrected, on a linked clip. The clip is placed by the line's
  value at the overlap's middle, as every uncorrected drift is, and
  `drift_note` says to Attach Audio and call again. Refusing the command was
  the other choice; it would have thrown away a good move. The menu says it at
  the inspector's foot (AU-169's notice), after a move and when the clips are
  already in place. Proof: `sound_timing_proof.py` K6, Y3.
- **#739 — A `scope` that is not the open nest needs `at`.** (Asked for by the
  owner, 2026-12-25. Recorded before the code.) The playhead is counted from the
  open container's zero, so it means nothing in another one. `paste`, `split`
  and `freeze_frame` refuse, naming `at`, when it is left out and `scope` names
  a nest that is not the one open. Mapping the playhead through the clip that
  shows the nest was dropped: two clips can show one nest, and a nest inside a
  nest has no single path. Proof: `sound_timing_proof.py` N1, N2.
- **#832 — Eleven more sheets, and two questions, follow an edit made under
  them.** (Asked for by the owner, 2026-12-28. Recorded before the code. Extends
  #748.) A sheet whose reading is quick reads again at every change of the
  project, of the range or of the open nest, over the clips it was opened with,
  so what it shows is what its button does. One that ran for minutes, or asked
  about one state, checks at the end what it was measured from, that and no
  more: an edit elsewhere never throws the work away.
  (a) **Generate Captions** reads again until Generate. A run is then held
  against the timeline it lands on, clip by clip. A clip that only moved takes
  its captions with it. One that was cut, trimmed or re-timed, or all of them
  when the canvas changed, is read again, the pieces a cut made of it with it,
  and only from files the run had: from the transcript it has just made with
  AssemblyAI, with no key in hand, so nothing is uploaded or paid for twice.
  A piece is a clip made since that plays what a clip of the run played and
  that clip no longer does, so a copy, or a piece of a clip nobody chose, gets
  nothing. A clip that has gone gets none; one that plays another file, or whose
  transcript was not kept, gets none and is named, the others keeping theirs. A
  file merely out of reach, on a drive that has gone, was heard already and
  counts. Replace takes the tracks the card named, less one that was given a
  clip meanwhile, which is said. With another nest open, or no clip of the run
  left, nothing is placed and the card says so. A transcript goes along with a
  project saved meanwhile, as #748's does.
  Refusing any changed project (#733's rule for the tool) was dropped: the tool
  answers a caller that can ask again, and here a person has waited.
  (b) **Export** reads its range, its sizes and its Dynamic Range row again,
  the chosen rows kept while they exist, and goes on doing so behind the save
  panel, so the file is made by the settings of the project it is made from. A
  range cleared behind the panel, or settings the project no longer takes,
  write nothing, and the inspector's foot says so.
  (c) **Consolidate Media** leaves alone, and counts in its report, each file
  that was relinked or removed while it copied, and removes the copy it made
  for it. It never writes over a file that took one of its names meanwhile, an
  agent's `consolidate_media` being the one way there is: that copy is a failure
  in the report.
  (d) **Retime Range** does nothing, and says so, with another nest or range
  than it was opened on, or a clip placed, cut or timed otherwise: its two times
  name other footage then, and nothing says where they went. A grade, a volume
  or an import is no matter.
  (e) **Speed** and **Speed Ramp** show the clips as they are now. A rate or a
  Preserve pitch nobody has set here follows the clip's own. A ramp's span is
  worked out from the range each time, so a trim leaves it on its footage. With
  no clip left the sheet closes.
  (f) **Missing media** drops the row of a file that was relinked or removed,
  and closes with the last. A relink lands only on an entry that still names the
  file it named when the new one was chosen, whichever door it came from, since
  reading that file can take minutes; an alert names one that does not.
  A person's own second choice for a media still wins over their first.
  (g) **Auto Zoom, Speed Up Typing, Switch by Speaker** and **Follow Subject**
  plan again, and read a cursor file or an analysis again when the clips need
  another. Switch by Speaker keeps the clips it was opened with, whatever is
  selected under it.
  (h) The question a speed above the audio ceiling asks (#212) is about one
  edit: when the sheet under it would now make another, Set Speed makes none
  and the sheet stays with its new readout. In the inspector SR-27 (h) stands.
  (i) The questions before **Remove Track** and **Remove Media** act only on
  the clips they counted; with others there now nothing is removed, and the
  inspector's foot says so.
  Proof: `sheet_edits_proof.py`.
- **#768 — Inserted time never slides a sound over another clip.** (Asked for by
  the owner, 2026-12-28. Recorded before the code. Extends #427 and AU-91.)
  Clips that start at or after the point move by one length, so among them, and
  against those that stay, distances only grow. A linked partner that starts
  before the point moves too, and that one can land on a clip that stays. So
  `insert_time` holds each track such a partner is on against the overlap rule
  and refuses, nothing moved, in the rule's sentence; an overlap within the rule
  gets its Cross Dissolve. The other tracks are not judged: nothing there came
  closer, and an old overlap there is not this edit's. `freeze_frame` and
  `insert_clip` open their room with it and refuse alike. A still that takes a
  dissolving clip's place in its overlap gets a Cross Dissolve too, the still
  alone.
  Leaving the partner behind was dropped: it would put the pair out of step.
  Proof: `core/tests/link.rs`.
- **#778 — A shape's Stroke is on by default.** (Asked for by the owner,
  2026-12-28. Recorded before the code. Amends CI-9.) The core's new shape has a
  6 px white stroke, the page says On, and the section's Reset writes it; only
  Swift's `ShapeProps()`, which a row's default is read from, had none, so the
  row's Reset to Default made a new shape vanish. Swift's now is the core's, its
  `from` and `to` too. The section differs whenever the stroke is not the
  default one, switched off included. Proof: `wrong_edits_proof.py` S1.
- **#735 — A blurred backdrop is not filmed in 3D.** (Asked for by the owner,
  2026-12-28. Recorded before the code. Extends VR-25.) The copy drops
  `video.stage` with its motion: a card leaves the canvas showing round it, the
  one thing a background exists to prevent. `reframe_clip`'s backdrop is the
  same copy. Proof: `core/tests/background.rs`.
- **#752 — Text Behind Subject says when the clip is filmed in 3D.** (Asked for
  by the owner, 2026-12-28. Recorded before the code. Amends CO-53, CO-55.) A
  subject cuts only what is on its own card (ST-14), and a title behind a subject
  takes no camera of its own, so there is no such title to make. A clip on a card
  at the title's start, as the recipe there has it, is passed over when the pick
  is free. Named, or the only kind selected, or the only one there, it is refused
  in a sentence that names Film in 3D and the way to film both, a nest of the
  clip with its title, its own Film in 3D off; the menu item
  stays on for that and puts the sentence at the inspector's foot. The section's
  note says the clip behind is filmed in 3D when that is the reason. A camera
  that leaves flat only later in the title is not refused: the title is right
  where it starts, and the note says the rest. Proof: `wrong_edits_proof.py`
  B1 to B4.
- **#753 — Pick from Canvas reads the clip's own pixels.** (Asked for by the
  owner, 2026-12-28. Recorded before the code.) The copy that is rendered for the
  pick keeps each keyed clip's geometry and nothing else that changes a colour or
  lets one through: besides its key, opacity and grade, its filters, its hidden
  regions, the spotlight's dim (not its lens, which moves the picture), its blend,
  its motion blur, a fade preset, Hide While Silent and the 3D look (not the
  camera). A cutout stays, keeping its background, so a title behind the subject
  is still covered. The same go from its actions' ends, so an action's key is off
  for the pick as the clip's own is. Adjustment clips are off in the copy: one in
  front graded the pick like a filter would. Of several keyed clips, one not
  drawn at that moment stays as it is while another is. The copy is lent the
  document's caches, or a reversed clip and a mask would be missing from it.
  Left as they are: a transition's mix, a zoom or pop preset's fade, which come
  with a move, and whatever covers the clip.
  Proof: `wrong_edits_proof.py` K1 to K7.
- **#841 — A frame of an open nest is rendered with the document's caches.**
  (Recorded before the code, 2026-12-28; found reviewing #753.) They were
  published for the whole project's handle only, and Save Frame, `render_frame`
  and a pick render the open nest's own, so there a reversed clip was drawn
  forwards and a cut-out one whole. They are published for both handles.
  Proof: `wrong_edits_proof.py` K7.
- **#755 — An audio-only export waits for nothing it doesn't draw.** (Asked for
  by the owner, 2026-12-28. Recorded before the code. Amends CO-22 (e), CU-37
  (b).) No mask and no cursor file is waited for, wanted or warned about, so
  neither can hold up or fail a sound file. Proof: `wrong_edits_proof.py` X1, X2.
- **#765 — `import_captions` names each cue a track had no room for.** (Asked
  for by the owner, 2026-12-28. Recorded before the code.) `CaptionLayout.place`
  tries the cues one at a time, and each one refused becomes a `skipped` entry
  with its line and the clips in its way; the rule's own sentence would name the
  caption by an id it never got. When none lands the error says the first few.
  Refusing the whole file was dropped: the rest is what was asked for.
  Proof: `wrong_edits_proof.py` C1, C2.
- **#744 — Only what is drawn over a recording is a shortcut's overlay.** (Asked
  for by the owner, 2026-12-28. Recorded before the code. Amends CU-91 (2b).) A
  clip of a video or sound file, or a still of one, on a track named "Shortcuts"
  is footage that landed there, the recording itself for one, and protects
  nothing; nor does an adjustment clip, which draws nothing. Graphics, text, shapes, pictures and nests there still do. Where a
  recording lands is unchanged. Proof: `core/tests/speed_up_typing.rs`.
- **#770 — `set_range` fills in the open nest's end.** (Asked for by the owner,
  2026-12-28. Recorded before the code.) With only a `start` and no range, the
  end is the edited container's, as Mark ▸ Set In has it. Proof:
  `wrong_edits_proof.py` N1.
