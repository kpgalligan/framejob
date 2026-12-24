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
