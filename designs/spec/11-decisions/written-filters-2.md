# Spec §11 — decisions: Filters a person can write, 2: how one is saved (#903, from 2027-01-01)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md). Continues [`written-filters.md`](written-filters.md), whose WF-12, WF-13
and WF-15 these entries amend.

FE3b of `designs/filters-engine.md` is built in three parts, saving, drawing and controls. These
entries are recorded before the code they govern: WF-16 to WF-20 are saving's first phase's, WF-21 to
WF-24 its second's, WF-25 and WF-26 drawing's first phase's, WF-27 to WF-29 its second's: the
programs, the stage, and every door; and WF-30 and WF-31 its third's: what cannot be drawn. Each is the building agent's but where it names the owner or the
orchestrator.

- **WF-16 — A written filter on a clip is a `custom` entry of `video.filters`, format 49.** Settles
  WF-12 (a) and (c).
  - (a) The entry is `{"kind": "custom", "filter": "<name>", "settings": {"<setting>": <value>}}`,
    its keys written in that order. It has no `amount`: a filter with a strength declares a setting
    called `amount` (WF-8 (a)). The seven keep `{"kind", "amount"}`, byte for byte.
  - (b) `<name>` is the file's, `filters/<name>.fjfilter`, by a graphic's name rule (G-3): lowercase
    letters, digits and `-`, starting with a letter or a digit, at most 63 characters. `<setting>` is
    a letter, then letters, digits and `_`, at most 32, and an entry holds at most 12. Both are the
    `filter/` crate's limits (WF-8 (d)), restated by the core and held equal by a test.
  - (c) A value is saved by its setting's type: a number and an angle (in degrees) a number; a
    switch `true` or `false`; a choice its option's NAME, 1 to 64 characters, never its place, so an
    option added to a file moves no saved choice; a colour `[r, g, b, a]`, each 0 to 1. A colour is
    the only list, so a value says what it is with no file at hand.
  - (d) **Every number in `settings` is written as a float** (`1.0`, never `1`), a colour's channels
    included, and read in either spelling. The evaluator ramps a pair of whole numbers in whole
    numbers (`actions.rs`), and Swift's JSON writer spells `1.0` as `1`, so without this a 0 to 1
    ramp sent by the app would jump once, and an unchanged entry sent back would not equal the
    stored one. One function spells them, `model_filter.rs`'s `float_spelled`.
  - (e) A setting's name is the file's own word and names nothing of Frame Job's: `kind` and `media`
    are legal settings (the crate accepts them).
  - (f) On read a `custom` entry needs a string `filter`; `settings` absent is `{}`; any other key is
    ignored. Loading checks the shape of a clip's own entries, (b) and (c), and nothing else: an
    action's end is kept as found, as every end is. An older file loads unchanged, with no migration;
    an older Frame Job refuses a file at 49.

  **Permanent once committed:** the word `custom`, the three keys and their order, the name rule, a
  setting's name rule, how each of the five types is saved, and the float spelling. What a filter is
  called and what its settings are called are the files', fixed when the bundled ones land.

- **WF-17 — `set_video` and `set_action_end` carry what each filter declares, filled in by the app;
  the core checks an entry against it and stores it whole.** Amends WF-12 (d).
  - (a) The argument is `filters`, optional on both: `{"<name>": [<setting>, …]}`, each setting an
    entry of `rc_filter_describe`'s `settings` as it stands. The core reads `name`, `type`, `min`,
    `max`, `default` and `options` and ignores the rest. No tool publishes it and a caller's own is
    refused as a stranger, as a graphic's `schema` is (G-4). A declaration the core cannot read is an
    error by its path, `filters.<name>[i]`.
  - (b) A declared entry is checked setting by setting: a name the filter lacks is an unknown key; a
    value of the wrong kind, a number, angle or colour channel out of range and a choice not among
    the options are each refused in the sentence the rest of the patch uses. It is then stored
    COMPLETE: every declared setting in the declared order, one the caller left out at its default.
    So a later version of the file never changes what an old clip looks like through a default.
  - (c) An entry whose filter came with no declaration passes only when the clip's stored list
    already holds an equal one, and what is stored is that one, in its own key order. So a list sent
    back unchanged is an identity, and a clip whose filter's file is missing keeps its other edits.
    Any other is refused: `video.filters[0] names the filter "posterize", whose settings did not come
    with the op`.
  - (d) A `custom` entry that names `amount`, and one of the seven that names `filter` or `settings`,
    is an unknown key. The seven must still name both `kind` and `amount`.
  - (e) `paste` and `paste_attributes` carry no declaration: what they copy passes the shape check
    (WF-16 (b), (c)) and WF-19, as a graphic pasted without its module does.

- **WF-18 — In an action a filter's settings ramp one by one; an end's fifth filter and a strength out
  of range are refused.** Amends WF-12 (e).
  - (a) `filter` joins the keys that say which thing a list's entry is, so an entry that names another
    filter switches at the end. Between two entries of one filter numbers and angles ramp, and
    switches and choices change at the end. An angle ramps as the number it is, not the short way
    round.
  - (b) **Inside `settings` no name is a discriminant.** Everywhere else an object whose `kind` or
    `media` changes is held whole until the end, so a filter with a choice called `kind` would have
    stopped its numbers ramping. Both walks (`actions.rs`'s and `actions_smooth.rs`'s) go through an
    object under the key `settings` key by key without that test, the smooth curve's neighbours
    included. No other object in the model has that key.
  - (c) A colour blends as every colour does (G-43): when the two lists are of one length, at each
    place where both hold one filter, a setting that is four numbers at both ends is the OKLab blend
    of the two, strictly inside the action.
  - (d) `set_action_end` checks and completes an end's entries as WF-17 has it; "already holds" looks
    at the action's stored end and at the clip's own list.
  - (e) **The owner, 2026-12-31, #886:** an end's fifth filter and a strength out of range are refused
    in a sentence, `set_video`'s own. A project saved with such an end still opens and plays as it
    did: the evaluator's cut to four and its bound stay. Nothing else of #886 is built here.

  **Risk accepted:** an end no op wrote, a hand-made file's or payload's, is evaluated as it is spelled,
  as every end is, so two whole numbers there step in whole numbers.

- **WF-19 — A written filter is refused on an adjustment clip and on a nest clip, at the clip and at an
  action's end.** Amends WF-15 (a)'s sentence.
  - (a) `clip 12 is an adjustment clip and cannot take the posterize filter`: the SAVED name, since
    the core never reads the file and its title. It stands until WF-15's phase. An end that holds one
    anyway, from a file, draws without it.
  - (b) `clip 12 shows a nest and cannot take a filter; put it on the clips inside`, for a written
    filter only. The seven on a nest clip stay with #877.

- **WF-20 — Saving lands before drawing, and until drawing lands no door of the app puts a written
  filter on a clip.** FE3b's three parts are saving, drawing and controls, each checked and committed
  alone; saving itself is two phases, the format with the core's rules, and then the package's
  `filters/` folder with the bundled files and everything that carries them (WF-13).
  - (a) The rule this keeps is CLAUDE.md's, that a field lands with what renders it: nobody may be told
    a filter is on a clip that then draws nothing.
  - (b) `WrittenFilterGate` refuses any op whose arguments hold a `custom` entry in a list called
    `filters`, at any depth, a pasted clip's and an action's end included: `This version of Frame Job
    does not draw written filters yet, so one cannot be put on a clip.` It is one line, first in
    `ReelProject.applying(_:)`, the only caller of `rc_project_apply`, so it covers the inspector,
    every tool and any door nobody listed.
  - (c) The recipe's layer leaves `custom` entries out of its `filters`. (Replaced by WF-25.)
  - (d) Drawing removes (b) and (c).

  **Risk accepted, for the interval:** a hand-made file at format 49 with such an entry opens, keeps it
  and draws without it, and an edit that sends that clip's filter list again is refused by (b).

WF-21 to WF-24 are phase 1b's, recorded before its code.

- **WF-21 — A project's filters are files in its package, `filters/<name>.fjfilter`, and every save and
  copy carries them.** Amends WF-13 (a): what of it is built, and when.
  - (a) The folder is made at the app's first write, never at open, so a project that never gets a filter
    never has one. A file is not an undo step, and a change to one does not mark the project edited.
  - (b) **A save carries the folder, or fails.** `fileWrapper(ofType:)` is a whitelist, so a folder it
    leaves out is deleted by the save. It reads the folder lazily, as it does `graphics/`; but where a
    `graphics/` that cannot be read is left out, a `filters/` that cannot be read fails the save and the
    package stays as it was, `media/`'s rule (#743). New Project from Range and Make Vertical answer an
    error there too, and leave no copy.
  - (c) After every save its files are the package's own, not links to the version macOS keeps (#831).
  - (d) An unsaved project's filters are in `<the temporary folder>/FrameJob/<UUID>-filters`, filled from
    the autosaved package the project came from, if any, and removed when it is closed. It is filled at
    its first use, with every file or none; until that succeeds nothing is added to it and every save of
    the project fails, so the autosaved package, which has the only copy, is never replaced.
  - (e) Making the folder in a saved package moves the package's date. The app takes the new date as its
    own only when the old one was (#138), so its next save is not refused as another program's change.
  - (f) **Nothing is watched, and no old text is kept or restored, until FE4a. No text is lost
    meanwhile:** the app only adds a file, under a name nothing holds. It never replaces, renames or
    removes one.
  - (g) Every door, from the code:

    | Door | What carries `filters/` | Row |
    |---|---|---|
    | Save, `save_project`, autosave of a saved project | `fileWrapper(ofType:)` → `filtersWrapper()`; `ownGraphics(in:)` | S1, S2 |
    | The same save when `filters/` cannot be read | `filtersWrapper()` throws; the save fails and the package is as it was | S10 |
    | The first save after the app made `filters/` in a saved package | `landFilter`'s date rule | A6 |
    | Save As | the same wrapper, read from the old package | S3 |
    | Duplicate | `duplicate()` writes through the wrapper; the copy's `filtersFolder` is filled from that package | S4 |
    | An unsaved project's autosave, and one restored from it | the wrapper of its own folder, filled the same way | U1, S4 |
    | The same when the autosaved package's `filters/` cannot be read | `filtersFolder` throws; the save fails and that package is as it was | S11 |
    | An unsaved project's first save | the same wrapper; `filtersFolder` then follows `fileURL` | S5 |
    | Move and Rename | nothing to copy: `filtersFolder` is worked out from `fileURL` | S6 |
    | New Project from Range, saved and unsaved | `ProjectDocument.derived` → `carryFilters` | S7 |
    | Make Vertical's copy, saved and unsaved | `verticalCopy` → `derived`; the saved one's save needs the date rule too | S8 |
    | Those two when the source's `filters/` cannot be read | `carryFilters` throws; an error, and the copy is closed and its package removed | S12 |
    | Consolidate Media | none needed: it writes `media/` only | S9 |
    | Close of an unsaved project | `removeUntitledFilters()` | C1 |
    | Open | reads `project.json` alone; the folder is not touched | S1 |
    | Revert To a version | none of the app's: macOS puts the version it kept, a whole package with its `filters/` as it was then, in place of the live one, as it does `graphics/`. A file added since that version is not in the live package afterwards, and whether the newer state survives as a version is AppKit's and is not claimed here | none: a named limit |

    The rows are `tools/proof/filter_files_proof.py`'s.

- **WF-22 — Frame Job comes with three filters, in the app's `Resources/Filters/`: Posterize, Threshold
  and Solarize (#904, #905, #906).**

  | File | Name | Settings, in order: `name` "Label", range, default |
  |---|---|---|
  | `posterize.fjfilter` | Posterize | `amount` "Amount" 0 to 1, 0.5 · `steps` "Steps" 2 to 32, 5 |
  | `threshold.fjfilter` | Threshold | `amount` "Amount" 0 to 1, 0.5 · `level` "Level" 0 to 1, 0.5 · `softness` "Softness" 0 to 0.5, 0.02 |
  | `solarize.fjfilter` | Solarize | `amount` "Amount" 0 to 1, 0.5 · `level` "Level" 0 to 1, 0.6 |

  - (a) **Permanent once committed:** the three file names, and each setting's `name` and type, all of them
    `number`. A saved project names them. A range may widen later, never narrow. A default may move until
    the owner has approved the three looks, in FE3b's third part; an old clip holds its own value either
    way (WF-17 (b)).
  - (b) They are the trial's functions. Posterize's steps were called `levels`, which reads as Threshold's
    `level`. A brightness is read as a part of `frame.white` and written back as one, so an HDR project's
    white is its own; Posterize steps what is brighter than white too. Threshold's softness goes to 0,
    drawn as 0.0001, the least a ramp can be.
  - (c) `core/tests/bundled_filters.rs` holds the folder, the check's answer and the table.

- **WF-23 — A bundled filter is copied into the project when a clip first names it, and the app declares
  only what is, byte for byte, one of its own texts.** Amends WF-13 (b) and WF-17 (b).
  - (a) **The name a text gets** is the first of `posterize`, `posterize-2`, `posterize-3`, … that is free
    or already holds that very text. Add Filter (part 3) is the one door that can reach a numbered name.
  - (b) At `set_video` and `set_action_end`, a written filter the project has no file of and Frame Job has
    is copied in under its own name before the op runs. An op then refused leaves the file (G-16's rule).
    A name the project does have means the project's file, whatever its text.
  - (c) The app fills the op's `filters` from the project's own file, and only when that file is byte for
    byte a text this build bundles. So no file of a person's is checked on the main thread, which could
    take seconds. Any other file gets the core's sentence for a filter not declared (WF-17 (c)). FE4a
    widens this.
  - (d) **The core keeps an entry equal to a stored one as it is stored, declared or not.** A list sent
    back unchanged is therefore never refused over a setting its file no longer has. An entry that changed
    and still names that setting is refused as an unknown key.
  - (e) New Project from Range and Make Vertical's copy carry every filter file, used by a clip or not. A
    filter is a few kilobytes, and one left behind would be a text lost from the copy.

- **WF-24 — `-RCDevWrittenFilters YES` opens WF-20's gate, in a build with the dev tools only.** Until the
  drawing part nothing a person or an agent can do puts a written filter on a clip, so the proof needs a
  way past.
  - (a) With the switch off, the two handlers copy nothing in and declare nothing: no file is written
    behind the gate.
  - (b) The switch's name is compiled only under `FRAMEJOB_DEV_TOOLS`. `dist_check.py` holds it in
    Release's binary (D48) and out of Distribution's (D49).
  - (c) The drawing part removes the gate, the switch and the two rows together.

WF-25 and WF-26 are phase 2a's, drawing's first, recorded before its code.

- **WF-25 — The recipe carries a clip's written filters, and the four numbers a filter draws from.** The
  building agent's. Amends WF-20 (c) and (d).
  - (a) A layer's `filters` is the clip's evaluated list whole, in the stored order, `custom` entries with
    their settings at this instant included. A new key, `filter_frame`, the thirty-second and last, is
    `null` or `{"frame", "time", "seed", "unit"}`. It is set exactly when the clip is not an adjustment
    clip and its list holds a `custom` entry, and `filters` holds one exactly when it is set.
  - (b) What each is:
    - `frame`: the whole frames of the canvas's grid from the clip's own first frame to this one, 0 or
      more. It is counted between two positions on that grid (`time::frames_between`, #42), so it rises
      by exactly one each canvas frame, at every rate and wherever the clip starts. It is never the index
      of a difference of ticks, which at 7 or 90 frames a second repeats one count and skips the next.
    - `time`: `frame` divided by the canvas's rate, in seconds.
    - `seed`: a whole number below 2^24, which a 32-bit float holds exactly, from the clip's id and the
      ids of the nest clips around it. So two clips differ, a nest shown twice gives its clip two, and
      one clip has the same seed at every frame and every door.
    - `unit`: the shorter side of the clip's picture divided by 1080, the picture being the file's for a
      video, a still or an image. A text, shape or graphic clip, or one whose size is not known, takes the
      canvas it is placed in: a nest's inside one.
  - (c) An adjustment clip's layer has no written filter and a `null` `filter_frame`: the evaluator already
    drops one there (WF-19 (a)), and the recipe makes no second check.
  - (d) **A layer gets no id.** The design's §2 asked for one, for a walk over the layers before the frame
    is drawn. HIDE and BLUR are encoded where the layer is drawn instead (WF-6 (e), WF-7 (e)), and PREPARE
    will be, so nothing looks a layer up. A subject copy carries its original's list and frame.
  - (e) Left to the app, when it draws: skipping a filter at `amount` 0, the default for a setting the
    entry does not hold, a choice's place in its options, `frame.size`, `frame.origin` and `frame.white`,
    and the slate's rule.
  - (f) WF-20 (c), the recipe's leave-out, goes with this phase. WF-20 (b), the gate, stays until WF-26's
    last.

- **WF-26 — Drawing is built in four phases, and the gate stays shut until the last.** The building
  agent's. Each is checked and committed alone.
  - (a) **2a**, this one: the recipe carries the filters and the app reads them. Nothing is compiled or
    drawn, and every frame is the bytes it was.
  - (b) **2b** (built in two phases, WF-27): the programs and the draw, PREPARE, the filters' passes and PLACE, at every door, reached
    only past `-RCDevWrittenFilters`.
  - (c) **2c**: what cannot be drawn (WF-10 (a) to (c)) and the limit for a whole frame (WF-9).
  - (d) **2d**: the gate, the switch, D48 and D49 go together (WF-24 (c)); what `set_video` says of a
    written filter; the pinned pictures (WF-11 (b)).

  **Risk accepted, for the interval:** until 2b a hand-made file's written filter is in the recipe and
  draws nothing.

- **WF-27 — A written filter's program: only Frame Job's own text, checked once, compiled away from the main
  thread, kept by its SHA-256; what it is handed, and how its result is cut.** The building agent's. Amends
  WF-26 (b): 2b is two phases, 2b-1 the programs, this one, and 2b-2 the draw. Nothing in the app asks for a
  program until 2b-2, and every frame is the bytes it was.
  - (a) A text is compiled only when it is byte for byte one this build bundles (WF-23 (c)). Any other is
    `notOwn`: never checked, and never given to Metal.
  - (b) One serial queue of its own (`com.kgalligan.framejob.filter-programs`, user-initiated) runs the check,
    `metal()`, `makeLibrary(source:options:)` and a pipeline for each function pass: never the main thread, nor
    a compositor's render queue. The options set `languageVersion` to `.version3_1` and nothing else: what the
    crate writes for (`filter/src/msl.rs`) and what FE3a's timing compiled with (`filter_check_probe.swift`).
    The first ask starts it and answers `compiling`. `wait` holds a caller that is not on main, up to 10 s
    (WF-10 (b)). Who waits is 2b-2's to say.
  - (c) A program is kept for the life of the process by the text's SHA-256 and the device (WF-11 (c)). A file
    is read again only when its size or its date changes. An export's pin of texts (G-13) waits for FE4a
    (WF-21 (f)).
  - (d) The app's part in WF-25 (e): `Settings` is filled at the description's offsets. A number or an angle is
    held to its range; a switch is 0 or 1; a choice is its option's place, from 0; a colour is four floats held
    to 0 to 1, its red, green and blue lifted in an HLG project as the canvas background is. A setting the entry
    lacks or holds as another kind, a number that is not finite and an option the file lacks take the file's
    default; one the file lacks is ignored. A filter whose setting `amount` is at or below 0 is skipped.
  - (e) **A pass reads the whole of its input as the picture.** The crate's `picture(uv)` samples from 0 to 1
    (`filter/src/postlude.rs`) and the sampler holds the edge's colour, so a filter is handed a texture of
    exactly the cropped picture's size. The design's §2 drew the crop in the corner of a larger texture, in
    steps of 64 pixels. That needs arithmetic in the postlude, which WF-8 (i) allowed for and FE3a did not
    write, and it would move every file's work count: not reopened. A pass at `scale` s is its input's size
    times s, each side rounded up, at least 1.
    **Risk accepted:** a picture whose size changes every frame (an action on the crop's size, an animated font
    size) needs textures of a new size every frame, where §2 needed none. A crop that only moves keeps its size.
    So the pool 2b-2 gives a filter's targets keeps, from one frame to the next, no texture of a size the frame
    just drawn did not use: `InputStage`'s rule (`Compositor+Input.swift`) would hold thirty frames' sizes,
    gigabytes at 4K. §8's memory rows hold for a picture of fixed size. The time it takes to make them is 2b-2's
    to measure, and to report against the owner's lines.
  - (f) **The last pass draws into `rgba16Unorm`, every other into `rgba16Float`, and each pass's pipeline is
    made for its own target's format.** The attachment's conversion cuts the result to 0 to 1, and makes a value
    that is not a number 0, before anything reads it (WF-5 (d)), with no extra pass and no test a compiler can
    remove. Amends the design's §2, Format. **Risk accepted:** it is coarser than half float below 1/32.
  - (g) A file with a blur step answers `failed` with `This version of Frame Job does not draw a blur step yet.`
    and has no pipeline, until FE5b. A program that cannot be made logs one line, `[framejob] filter: <reason>`;
    telling a person is 2c's.
- **WF-28 — A written filter is drawn where its layer is drawn: PREPARE and PLACE are the layer pass under a
  rewritten block.** The building agent's, but for (j). Amends WF-27's opening: the draw is two phases, 2b-2
  the stage, this one, and 2b-3 every door and who waits.
  - (a) One hook, `filterFirst` (`Compositor+Filters.swift`), in `encodeLayers` straight after `blurFirst`.
    `MetalRenderer.render` is the only door a frame is composed through, so the canvas, a matte's members, a
    dissolve's halves and a 3D card all pass it. It rewrites `PreparedLayer`: `texture`, `original` and
    `pixelHidden` the result, `hidden` and `blurred` the placeholder, the block PLACE's. So the shadow, the
    reflection and Motion Blur follow with no edit of their own.
  - (b) **PREPARE** draws the layer once with `pipelineState(gather: layer.needsGather, blend: false)` into a
    target of `MetalRenderer.workingFormat` cleared to transparent, the ten textures bound as `drawLayer` binds
    them with the white placeholder as the matte, under the layer's block with: `canvasWidth` and
    `canvasHeight` the cropped size (the source less the crop, each at least 1); `canvasPerDestX` and
    `canvasPerDestY` that size ÷ the target's; `anchorX` `sourceWidth`/2 − `cropL`; `anchorY`
    `sourceHeight`/2 − `cropT`; `scale` 1; `rotation`, `cornerRadius` 0; `opacity` 1; `blendMode`,
    `clipEnabled`, `spotDim`, `linearLight`, `transitionKind`, `partnerAlpha`, `shadowMask`, `reflectionPass`
    0; and (d)'s slots. Everything else stands: steps 1 to 5 and the cut-out run, on HIDE's and BLUR's copies.
  - (c) **PLACE** is `drawLayer` as it is, under the layer's block with: `hideBound` 3; `premultiplied` 1;
    `sourceQuarterTurns`, `sourceMirrored` 0; `chromaEnabled`, `brightness`, `contrast`, `saturation`, `hue`,
    `toneEnabled`, `wheelsEnabled`, `curvesEnabled`, `hueCurvesEnabled`, `lookEnabled`, `obscureEnabled`,
    `cutoutEnabled`, `cursorEnabled`, `cursorSamples` 0; `spotZoom` 1; and (d)'s slots. **`hideBound` 3 is the
    flag, and no field is added:** above 2.5 the vertex stage samples `local`, since the result is the cropped
    picture alone. PLACE never hides, and the field's other readers are off in PLACE or never see its block.
    Moving the anchor instead breaks the Zoom transition and Motion Blur on an unevenly cropped clip.
  - (d) **Order.** Blur, Sharpen and Pixelate, and each point filter before the first drawn written filter, are
    PREPARE's. Each point filter after the last is PLACE's. One between two is a draw of its own:
    `pipelineState(gather: false, blend: false)` into a working-format target of the stage's size cleared to
    transparent, the written filter's result at `texture(0)`, `(6)` and `(8)`, the white placeholder as the
    matte, the placeholder at `(7)` and `(9)`. **Its block is the layer's with the whole of (b)'s list and then
    the whole of (c)'s**, `spotEnabled` 0 and that one slot. So corners, opacity, the clip rectangle, the matte,
    the transition's weight and its move, and linear light's decode are applied once, in PLACE, and the next
    written filter reads encoded, unweighted values. A slot is emptied by an entry whose shader code is 0.
  - (e) **Size.** Every target is the cropped size in the layer's own units × min(1, 6,144 ÷ its longer side) ×
    the frame's quality, each side rounded to the nearest whole pixel, at least 1. The quality is min(1,
    destination width ÷ canvas width), taken once in `render`: Preview Quality, and any door that delivers
    smaller. `frame.size` is the cropped size before the cap and the quality, `frame.origin` is (`cropL`,
    `cropT`), and `frame.white` 1, or the block's `liftedWhite` in an HLG project. `unit`, `frame`, `time` and
    `seed` are the recipe's.
  - (f) **Not drawn:** a slate; a filter whose block skips (`amount` 0); one whose state is not `ready` (not
    Frame Job's own, compiling, failed, no file, no folder). The clip draws without that filter. With none
    drawn there is no stage and no texture, and the bytes are the clip's without written filters.
  - (g) The pool keeps, past a frame's end, for each size and format the most that frame held at once, and
    nothing else (WF-27 (e)). A stage's result is held until the next stage begins. A texture that cannot be
    made throws `FilterDrawError.noTarget` and the frame fails.
  - (h) The project's folder reaches the render queue as `ReverseResolution.filters`. **Nothing publishes it
    until 2b-3**, so until then no frame in the app draws a written filter, a hand-made file's included.
  - (i) **Risks accepted:** a cropped edge reads the edge's color, so a scaled clip's one-pixel rim there
    differs from the unfiltered clip's; a crop that is not whole pixels is stretched by under a pixel; PLACE of
    a clip with Blur or Sharpen uses the gathering pipeline with nothing to gather.
  - (j) **A default, the orchestrator's (2027-01-02), shown to the owner and not chosen by them: a filtered
    clip mixes premultiplied values.** Only a source that is straight alpha differs for it: a video with an
    alpha channel not labelled premultiplied (`Compositor+Sources.swift`); text, shapes, pictures and graphics
    arrive premultiplied. Unfiltered, such a clip placed off the pixel grid mixes color and alpha apart
    (`layerSample`), so an edge between opaque and clear picks up the clear pixel's hidden color; filtered, it
    does not. Where a sample's opaque share is W, the two differ by W·(1 − W) × (hidden color − edge color): at
    most a quarter of that difference, 64 levels of 255, in color only, alpha the same. Inside the edge, and
    for a premultiplied source, the 1/255 rule holds. `filter_draw_proof.py`'s S2 measures and prints it.

- **WF-29 — Every door draws a project's written filters: the folder is published with the plan, the preview
  never waits, a frame and an export wait up to 10 s.** The building agent's. Amends WF-28 (h), WF-21 (d),
  WF-22 (b), WF-27 (b) and CJ-51 (c).
  - (a) `publishReverseResolution` publishes the folder as `ReverseResolution.filters`, nil when it is not on
    disk; every other door has it through its pin. **The first publish is a use of an unsaved project's folder**
    (WF-21 (d)): it is filled then, on main. A fill that fails publishes nil and the next publish tries again.
    The first publish with a folder starts, once a process and off main, a compile of every one of Frame Job's
    own texts, for `MTLCreateSystemDefaultDevice()`, which is the compositors' device. **The derived door (New
    Project from Range, `new_project_from_range`) makes no edit, so its one publish is its window's**: it
    carries the source's filters before that, straight after the document is opened. That adds a step to
    CJ-51 (c)'s order, between its 2 and its 3. No decision placed the carry; WF-23 (e) only asks for it.
  - (b) **The preview never waits**: a filter still compiling is left out. When a compile ends, a window whose
    document has a published folder composes its paused frame again, with no edit and no rebuild.
  - (c) **One frame waits for the written filters the recipe at that frame names; an export waits for every file
    in the folder**, the simpler for a range. FE4a revisits it, when a folder can hold a person's own texts that
    compile. One deadline of 10 s covers them all (WF-10 (b)). The export's wait hears Cancel within 0.25 s, and
    an audio-only export waits for none. Every door that draws one frame waits: `render_frame`, Save Frame, each
    GIF and APNG frame, `snapshot_ui`, the look thumbnails and the two canvas picks.
  - (d) **A failed compile is tried once more by a wait that asks** (an export, `render_frame`, Save Frame), when
    a filter is answered `failed` at its first ask or after waiting out a compile that was already running: once
    a call for each filter. Under the lock the state goes back to `compiling`, and the compile is queued again.
    `state(of:)`, which the render queue asks every frame, and the other one-frame doors never do.
  - (e) Past the limit, and for a filter that is `failed`, not Frame Job's own or has no file, the frame or the
    export goes on without it and logs one `[framejob] filter:` line. The sentences and the refusal are 2c's.
  - (f) **A queued job holds its folder until it ends.** An unsaved project's root is removed at its close
    through `ExportHeldFiles`. A package that moves takes each job's folder with it, and a job whose folder
    moved while it is being written starts again, since what it pinned holds the old path.
  - (g) **Limits:** a document with no window publishes at its first edit. After a first save the temporary
    root, which holds the same files, is read until the next edit. A folder made by hand is seen at the next
    edit. `snapshot_ui` pins no folder.
  - (h) Three switches in the builds with the dev tools: `-RCDevFilterCompileHold <s>` has each compile wait s
    seconds first, `-RCDevFilterCompileFault <n>` has each text's first n compiles fail, and `-RCDevFilterFault
    YES` lets the stage make no texture, so the frame fails. `render_frame {max_width}` is not changed here; the
    record (`designs/filters-engine.md` §10.4) says what it does.
  - (i) **The three bundled texts divide by an alpha of at least 0.000001, where they had 0.0001** (WF-22 (b)).
    Under that least alpha a color reads darker than it is, so a filter that compares it with a level can land on the
    wrong side: along a cut-out's outline, where alpha runs down to nothing, 8 pixels of a 640 × 360 frame were drawn
    wrong by up to 0.0001, too little to see. 0.0001 is the layer pass's own, and stays there. 0.000001 is safe
    because a filter's last target, `rgba16Unorm`, holds no alpha under about 0.000008.

- **WF-30 — What Frame Job says of a written filter it cannot draw, and where an export stops.** The building
  agent's. Builds WF-10 (a) to (c); amends WF-10 (b), whose ending a wait's refusal does not have, and WF-29 (e).
  - (a) The reasons and their words. `clause` stands inside a longer sentence, `row` is the inspector's:

    | The filter | `clause` | `row` |
    |---|---|---|
    | has no file, or the project has no folder | `this project has no filter named "N"` | `This project has no filter named "N".` |
    | is not one of Frame Job's own | `this version of Frame Job draws only its own filters` | `This version of Frame Job draws only its own filters.` |
    | has a blur step | `this version of Frame Job does not draw a blur step yet` | `This version of Frame Job does not draw a blur step yet.` |
    | did not compile, for the reason r | r, one closing full stop dropped | `This filter does not draw: <clause>.` |
    | was still compiling when a wait ran out | `it was still being compiled after 10 seconds` | nothing |

    A frame: `Clip 12's filter "N" is not drawn: <clause>.` An export: each `Clip 12's filter "N" cannot be drawn:
    <clause>.` joined by a space, then ` Fix it, or take it off the clip.`, or for several ` Fix them, or take them off
    their clips.` **A wait that ran out has nothing to fix:** when it is every filter's reason the ending is ` Export
    again in a moment.` With other reasons beside it, its sentences come first and have no advice of their own, and the
    ending is the other filters', for one or for several. A project with no published folder has no file of any filter.
  - (b) A filter a clip names counts whatever its settings, `amount` 0 included. Each door names a filter once, at
    the lowest-numbered clip that has it there.
  - (c) The preview draws the clip without it (WF-28 (f)). Its row in Clip ▸ Picture ▸ Filters says why under the
    name, and nothing while it compiles. The row is read when the inspector refreshes, which a compile's end makes
    it do.
  - (d) `render_frame` draws the picture and says each sentence before its last. **Save Frame saves the picture
    without the filter, then says why in an informational sheet**, as for a cut-out that was not ready (CO-22 (f)):
    a failing graphic does not refuse a Save Frame either (its error card is in the saved picture, G-8), nor does a
    missing LUT. **The agent's choice, to be shown to the owner.**
  - (e) **An export stops before anything is written**, in WF-10 (b)'s sentence, at `waitForExportFilters`, which the
    Export… sheet and the queue (so `export`) both pass, GIF and APNG included. What stops it is a filter its range
    can show. **A clip SHOWS when its picture is on and its track is not hidden**, the core's one rule
    (`shows_video`, `core/src/nest.rs`). At the top level, each clip meeting the range that shows and is neither an
    adjustment clip nor a nest clip gives its own list, and the end of each of its actions that starts before the
    range's end (an end's list is drawn no sooner than its action). From a nest clip meeting the range that shows,
    every clip of its nest that shows, by the nest's own tracks, gives its own list and every action's end, whatever
    their times (the whole nest in time, as G-8's gate), and so on from each nest clip there that shows, however
    deep. A sound file, and a range that shows none, go on. It still waits for every file in the folder (WF-29 (c)).
    A folder that cannot be listed is asked for the uses' names alone, each answered by its own file, so the export
    is still refused.
  - (f) Each GIF and APNG frame, `snapshot_ui`, the look thumbnails and the canvas picks draw without it and say
    nothing. New Project from Range writes no picture: it carries clips and folder as they are. **Limits:** a
    document with no window (a dev switch's) has no published folder before its first edit, so its filters read as
    having no file. A file put back is drawn at the preview's next frame, and its row cleared at the inspector's next
    refresh. An action that starts inside the range and ends past it counts, though a list of another length or of
    other names switches only at the action's end. A clip's own list counts too where an action that ended before the
    range has replaced it, so an export can be refused for a filter its range does not show. A filter's file that is
    there but cannot be read is said to be missing: `this project has no filter named "N"`.

- **WF-31 — The whole frame's limit (WF-9 (e)) waits for FE4a.** The building agent's. Amends WF-26 (c). The three
  bundled texts' work is 128 (Posterize), 95 (Solarize) and 86 (Threshold) of 18,000 (`filter_programs_proof.py`'s U3),
  so four filters' worth takes over 500 filter draws in one frame. What the limit needs is first needed by a person's own text, which is FE4a's: a walk
  of a frame's layers before any is drawn, which WF-25 (d) left out; a renderer told it is the preview, which
  `MetalRenderer.render` cannot tell; the Filters section's sentence; and an export's passes handed over in pieces.
  Until then no door skips.
