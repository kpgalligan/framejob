# Text clips

Covers: Text clips
Decision records: no series of its own. The rules are spec §4.2 (text on the canvas), §4.3d (the
Text sections), §4.4 and §9 (Add Text, T), §5.2b (`text.*`), §6b (`add_text_clip`, a split), §6e
(`set_text`) and §7.3 (the reveal); `designs/spec/11-decisions/foundations.md` ("Text and shapes
are described, not rasterized"), `chrome-inspector-keys.md` (CI-5), `chrome-inspector-keys-2.md`
(K-2, K-3; CI-19's list of a text clip's handles), `word-captions.md` (W-5), `creator-jobs-11.md`
(VR-41), `deepening-8.md` (#779), `graphics.md` (G-16 (a), which states Add Text's placement),
`stage-3d.md` (ST-15 (d)); `designs/adr/roadmap-02-ten-phases.md` (phase 4, #36, #37, its "Known
limits") and `roadmap-08-word-captions.md` ("Known limits": a font's name). K-4, #746, #749 and
#730 (typing in a field) are the editor window's; CI-13, CI-19 and G-43 (an action on the clip)
are Actions'; the rest of W-1..W-17 (a caption page) is Captions'; K-7 and #524 (crop) are Picture
layout's.

## Intent
A text clip puts words on the picture: a title, a name strap, a line of explanation
(`text-and-shapes/text-clips`). Text was part of the first build's bar, "enough to make a real cut
with text, shapes, transitions and simple animation" (spec §1), and reveals came from road map 2's
question of what a cutter reaches for and does not find. The person Frame Job is for publishes
video and is not an editor (MAP.md), and the two things the owner has said about text are about
typing it on the canvas: "While typing, the UI should show what the user should expect to see when
they apply the text, as closely as is reasonable" (#36), and how to apply it must not have to be
guessed (#37). What a title must feel like beyond that is not recorded; see Open.

## Promises
*Adding one*
- P1 [agent, foundations] A text clip is words and a look kept in the project, with no file behind
  it. With nothing to run out of, it trims to any length.
- P2 [agent, spec §4.4] T, or Add Text (the Aa button) in the timeline bar, adds one at the
  playhead. There is no menu item for it.
- P3 [agent, spec §6b] A new text clip is the default title, centred on the canvas, and lasts 5
  seconds.
- P4 [inferred] The default title reads "Title" in white Source Sans 3 Bold at 72 px, the same on
  every canvas. It is not the Title preset, which works its size out from the canvas.
- P5 [agent, G-16] T puts the clip on the front track when it fits there by the overlap rule
  (`transitions.md` P2), else on a new track in front of everything, so T is never refused for
  want of room. With a nest open the front track is the nest's.
- P6 [inferred] T is one undo step, "Add Text". An overlap the rule allows is kept and becomes a
  Cross Dissolve. The new clip comes in selected, with its handles on the canvas and the Clip tab
  on Text; an inspector showing Transcript or Assistant stays there.
- P7 [agent, spec §6b] `add_text_clip` needs a track and a time, and takes a length (5 s when left
  out) and a `text` patch in `set_text`'s shape, merged over the default title (a bare string is
  the words, `agent-access.md` P17). Unlike T it never makes a track: a placement that breaks the
  overlap rule is refused.

*The words*
- P8 [agent, K-2] The words change in two places, by a double-click on the clip in the preview or
  in Text ▸ Content, and both end in the same edit: one undo step, "Edit Text", and none when the
  words did not change.
- P9 [owner asked 2026-09-24, #37] In the canvas editor Return applies the text and ⇧Return or
  ⌘Return starts a new line. Esc over changed text asks Cancel (back to typing), Revert (the
  changes dropped, the editor closed) or Apply (the changes kept, the editor closed).
- P10 [agent, K-2] The editor's other keys: keypad Enter applies as Return does, ⌥Return and
  ⌃Return are new lines too, Caps Lock counts as no modifier, and Esc over unchanged text closes
  at once. In the sheet Apply is the default, on Return, Esc is Cancel, and Revert makes no undo
  step. While an input method is composing, none of these keys reaches the editor.
- P11 [inferred] Tab (unless Full Keyboard Access is on) and a click elsewhere in the window apply
  the text too, as in any field (`editor-window.md` P18, P19, which also hold Content's keys);
  while Esc's sheet is up a click away applies nothing.
- P12 [owner asked 2026-09-24, #36] While a person types on the canvas the editor is resized as
  they type, to show what applying the text will give as closely as is reasonable.
- P13 [agent, K-3] The editor lays the words out in the clip's font, tracking and line spacing at
  the canvas's zoom, growing and wrapping as the applied text will. It draws them in the
  interface's own colours with no outline, since a clip's colours can vanish against the editor.
- P14 [agent, ST-15] A clip filmed in 3D at the playhead has no canvas editor: a double-click
  beeps, and Content changes its words.
- P15 [inferred] Only a clip showing on the canvas can be double-clicked, never one on a locked
  track; Content changes those words too. The editor opens with all the text selected, leaves crop
  mode, and always changes the clip's own words, even with an action selected.
- P16 [agent, spec §4.3d] UPPERCASE draws the text in capitals and keeps what was typed, so
  unticking it brings the typing back. It never changes the number of words, so it is safe on a
  caption timed word by word (`captions.md` P12 has the word-count rule).

*The look*
- P17 [agent, CI-5] A selection of text clips alone opens the Clip tab on its Text sub-tab
  (`editor-window.md` P26 will change which tab a new selection opens on), and a change there goes
  to every selected clip. A text clip also has Picture, and never Color or Sound.
- P18 [inferred] The defaults: colour white, Align centre, Vertical middle, UPPERCASE off, Line
  spacing 1×, Tracking 0 px, no outline, no backdrop, Auto-size, no reveal. An outline switched on
  starts 2 px black; a backdrop starts black at 60 % with 12 px padding and an 8 px radius.
- P19 [inferred] The fields stop at Size 6–800 px, Line spacing 0.5–4×, Tracking −20 to 100 px,
  outline Width 0–40 px, backdrop Padding and Radius 0–200 px, box Width 20–20,000 px, and reveal
  In and Out 0–10 s; a number typed past a stop is held to it (`editor-window.md` P14).
- P20 [agent, spec §6e] `set_text` merges its patch into every clip it names in one undo step: a
  key left out keeps its value, a nested object merges key by key, `null` clears `outline`,
  `backdrop`, `width` and `animation`, and a patch that changes nothing makes no step. An unknown
  key or a value of the wrong kind is an error naming the path to it and the value sent.
- P21 [inferred] An agent is not held to the fields' stops: a size, a line spacing and a wrap
  width need only be above 0, tracking is any number, an outline's width, a backdrop's padding and
  radius and a reveal's times are 0 or more, and a colour is four numbers from 0 to 1. Anything
  else is an error naming it, and a clip that is not text answers "clip 7 has no text properties".

*Fonts*
- P22 [inferred] Family lists every font family installed on the Mac and the seven Frame Job
  ships (Anton, Bebas Neue, Darker Grotesque, IBM Plex Mono, Montserrat, Source Sans 3, Source
  Serif 4), which draw the same on any Mac. An agent names a font by its one PostScript name.
- P23 [inferred] Changing Family keeps the current Style when the new family has one of that name,
  else takes Regular, else the family's first style.
- P24 [inferred] A project keeps a font's name, never its file. On a Mac without the font the
  project opens, the text draws in a stand-in and Family shows the first family in its list; the
  clip keeps the name until a person picks another, so it draws right again once the font is there.

*Outline, backdrop and box*
- P25 [inferred] An outline is a stroke centred on each letter's edge, half inside and half
  outside. A backdrop is one plate behind the whole text, filling the clip's box; the margin round
  the words is the larger of the outline's width and the backdrop's padding, never the sum, and a
  radius draws as at most half the plate's shorter side.
- P26 [inferred] Switching an outline or a backdrop off forgets its settings: switched on again it
  is back at the defaults.
- P27 [agent, spec §4.3d] The box is Auto-size, which fits the words and breaks a line only where
  the person did, or Fixed width, which wraps the words at Width.
- P28 [inferred] Fixed width starts at 60 % of the canvas's width. The box's height always follows
  its lines, Align works across the width set (in Auto-size, across the longest line), and a
  backdrop is as wide as Width plus its padding on each side.
- P29 [agent, CI-19] On the canvas a text clip's left and right handles set the wrap width, and
  its corners and top and bottom handles scale the text and leave the width alone.
- P30 [agent, #779] A side-handle drag on an auto-sized text starts from the width its words take
  up, the outline's or the backdrop's margin left out, so the backdrop does not jump wider.
- P31 [inferred] That drag makes the box Fixed width, keeps the text centred on the same point so
  it grows both ways, and holds the width between 4 and 20,000 px.

*Presets*
- P32 [agent, spec §4.3d] Title, Subtitle, Lower Third and Caption each set a text clip's face,
  size, alignment, backdrop and position in one click.
- P33 [agent, VR-41] A preset's size is a share of the canvas's shorter side and its position a
  share of its width and height, so a 1080 × 1920 canvas gets the text height a 1920 × 1080 one
  does. On a canvas taller than wide Caption sits a quarter of the height below centre. A preset
  also sets Vertical to middle and Opacity to 100 %.
- P34 [inferred] The four: Title, Source Sans 3 Bold at 9 %, centred, no backdrop; Subtitle,
  SemiBold at 5 %, 18 % of the height below centre, no backdrop; Lower Third, SemiBold at 4.5 %,
  left-aligned, 20 % of the width left of centre and 28 % of the height below it, on black at
  55 % with 18 px padding and a 6 px radius; Caption, Regular at 3.5 %, 38 % of the height below
  centre, on black at 60 % with 12 px padding and an 8 px radius.
- P35 [inferred] A preset is one undo step named after it, worked out once from the canvas at the
  click; a later change of canvas does not apply it again. It leaves the words, colour, outline,
  tracking, line spacing, UPPERCASE, box, reveal, scale and rotation alone.
- P36 [inferred] There is no preset tool: an agent sends the same values through `set_text` and
  `set_video`.

*Reveals*
- P37 [agent, spec §5.2b] A reveal is how the words arrive and leave: Typewriter, Word Fade or
  Line Rise, with In counted from the clip's own first frame and Out back from its last, either 0
  for an end that does not happen. A new reveal is a one-second Typewriter with no Out. It needs
  no action and has no easing control.
- P38 [agent, spec §7.3] The preview, a rendered frame and an export work a reveal out the same
  way at every frame.
- P39 [agent, spec §5.2b] In and Out together longer than the clip are not refused: the two
  overlap, the text never shows whole and a short clip gets a partial reveal. Both are measured on
  the clip's own length, so inside a nest the nest clip's edge cuts a reveal off where it falls.
- P40 [agent, spec §6b] A split gives the first piece the arrival and the second the departure,
  and a piece left with neither has its reveal off. A trim moves the reveal with the edge.
- P41 [inferred] Typewriter types one character at a time, spaces and line breaks counting, and
  backspaces out from the end. Word Fade fades the words in one after another, each overlapping
  the next by half, first in and first out. Line Rise fades each line in as it rises 35 % of its
  own height, top line first, cut off at the box's edge.
- P42 [inferred] A backdrop is there at full strength for the whole clip and the words arrive on
  it; an outline comes and goes with its letters. A transition into the clip plays over the start
  of its reveal.
- P43 [inferred] Switching from one reveal to another keeps In and Out; None, or the section's
  Reset, forgets them. Both times snap to whole frames.
- P44 [agent, W-5] On a caption page with a word style the word style is what is drawn. The Reveal
  section is greyed with "Word style wins; the reveal does not apply.", and an agent's `animation`
  there is accepted and shows nothing (X4: the section says so, the tool call does not).

*With an action*
- P45 [inferred] With an action selected the Text sections, a preset and the side handles write
  that action's end (`actions.md` P7, P9 and P25 hold the rules). Size, Color, Line spacing,
  Tracking, an outline's Width and a backdrop's Padding and Radius ramp; the words, Family, Style,
  Align, Vertical, UPPERCASE, a reveal's kind and an outline or backdrop switched on or off change
  at the action's end.

## Accepted limits
- L1 [agent, K-3] The canvas editor shows UPPERCASE text as typed, because capitals cannot be
  turned back into what was typed ("ß" becomes "SS"). A capital wider than its letter can
  therefore wrap in the editor where the picture does not.
- L2 [agent, K-3] A rotated clip is edited upright, and the editor is never smaller than
  60 × 24 pt, so it is wider than a box narrower than that.
- L3 [agent, #779] On a side-handle drag the width follows the pointer by the box's proportions,
  so a wide outline or padding makes the edge lag the pointer. A width an earlier drag stored with
  the margin counted in stays as it is.
- L4 [agent, roadmap-08-word-captions] A font name the Mac cannot resolve is drawn in Helvetica
  with no warning. `SourceSans3-Bold`, the default title's and the Title preset's font, resolves
  to a face macOS names differently: the right letters under another name (#666 is its symptom).
- L5 [inferred] In Auto-size a long line never wraps and can run off the canvas. Text is drawn at
  no more than 8,192 px on a side, whatever Width says.
- L6 [inferred] A text box is as tall as its words, so Vertical moves the text a pixel or two at
  most; in Auto-size Align does not move a single line.
- L7 [inferred] Typewriter can show the wrong part of a line when the text is right-to-left or
  mixes directions.
- L8 [inferred] Family is read once at launch: a font installed while Frame Job runs appears
  after a relaunch.

## Not wanted
- N1 [agent, spec §5.2b] An easing curve or a stored per-frame amount on a reveal: the shape of
  the motion is in its kind, and easing between two values is what actions are for.
- N2 [agent, spec §5.2b] Refusing In plus Out longer than the clip, or clamping them to it: a
  later trim would change the length they were clamped to.
- N3 [agent, K-2] Revert as the default answer when Esc asks: it is the one destructive answer,
  and Apply can be undone.
- N4 [agent, K-3] A rotated editor for a rotated clip: text editing in a rotated frame fights the
  input method.
- N5 [agent, W-5] Refusing a reveal on a word-styled caption page: a paste that lands a word style
  on an animated title must not fail for a reason nobody can see, so the style wins instead.

## Open
- Intent: what a title must feel like to someone who is not an editor is in no record. Best
  reading: add one with a key, type it where it will sit, pick a ready look, and never meet a
  number unless they want one. Is that right?
- Whose the canvas editor's rules are: K-2 and road map 2's record name #37 and #36 with no owner.
  Both issues are written in the first person on the owner's account, without the `ai-drafted`
  label ("Here is how it should work"), so the two lines taken from their bodies are tagged
  `owner asked`. Does the owner confirm they wrote them?
- Stale record: "Known limits" in `designs/adr/roadmap-02-ten-phases.md` still says the canvas
  editor "draws without case, tracking or line spacing" ("verified as still true on 2026-09-26").
  K-3 (2026-09-30) and `text-and-shapes/edit-text-on-canvas` say it uses the clip's tracking and
  line spacing. K-3 is the rule.
- T adds a track when the clip does not fit; `add_text_clip` is refused instead. X3 has a tool
  mirror the UI path. Is the difference wanted, or should the tool be able to ask for the new
  track?
- Presets have no tool, so an agent works the canvas shares out itself, from numbers only
  `text-and-shapes/text-presets` holds. A gap under X3, or fine as it is?
- A text clip may use any font on the Mac, so a project can draw differently on another Mac, where
  a graphic never may (`graphic-modules.md` N1). No record decides this for text, nor that a
  missing font draws in a stand-in with no warning, which sits badly with X1's "nothing is changed
  silently". Should a missing font be flagged?
- The Width field stops at 20 px and a side handle's drag at 4 px; no record gives either number.
  Which is the floor?
- No record holds the fields' stops and defaults, the four presets' numbers or how each reveal
  moves; the lines that state them are `inferred` from the docs pages. Are those numbers the
  owner's to settle, or defaults an agent may tune?
- Reveals in motion are a person's check, CAP-1 in `docs/manual-checks.md`, which still calls the
  section "Animation" (it is Reveal since road map 9, CI-5). No record says it has been run.
