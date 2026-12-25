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
  (e) Accepted. Retyping the very digits a rounded value shows writes nothing;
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
