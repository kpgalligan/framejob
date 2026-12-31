# The editor window, inspector and keys

Covers: The editor window, inspector and keys
Decision records: spec §3 (window layout) and §9 (keys and menus);
`designs/spec/11-decisions/chrome-inspector-keys.md` (SH-1, SH-2, CI-5, CI-7, CI-9, CI-10, CI-15)
and `chrome-inspector-keys-2.md` (K-1, K-4, K-5, K-6, SH-3..SH-5); `assistant.md` (AI-14);
`creator-jobs-3.md` (TX-20); `graphics-7.md` (G-48); `deepening-7.md` (#746, #749);
`deepening-8.md` (#730 with #658, #758, #772, #777); `publishing.md` (PUB-14);
`designs/adr/roadmap-09-clip-inspector.md`; the handoff READMEs `designs/design_handoff_chrome/`
and `designs/design_handoff_sharp/`, normative for metrics and radii. The rest of the CI series is
the Actions brief's; K-2, K-3, K-7, CI-16..CI-19 and #529..#540 belong to the canvas and text.
The page `getting-started/refused-edits` (its one decision is the P11 line) and the Window menu's
Zoom, the standard window command, joined this entry on 2026-12-31: the owner's boundary
decision, #879.

## Intent
One window per project, laid out so the canvas gets the width: what applies to the whole project
sits in the toolbar, what acts on a clip beside the timeline, and the numbers behind the picture in
the inspector (spec §3). The chrome handoff answers three problems the owner named: the toolbar was
a grab bag, Export looked out of place, and the timeline's clips needed work. The keys belong to the
editor unless a person is typing or a sheet is up, as "in almost every tool with a play timeline"
(#35). Who the window is laid out for, and at what size, is not recorded; see Open.

## Promises
- P1 [owner asked date not recorded, design_handoff_chrome] The toolbar holds only what applies to
  the whole project at all times: transport, timecode, preview zoom, Safe and Export…. Everything
  that acts on a clip is in the timeline bar, and the project's name, canvas size, frame rate and
  "edited" are in the title bar.
- P2 [agent, spec §3] The inspector opens 304 pt wide and drags between 280 and 440; the timeline
  opens 300 pt tall and drags between 140 pt and 60 %. Both sizes are remembered between launches.
  The divider never hides the inspector: View ▸ Hide Inspector (⌥⌘I) does, and dragging a hidden
  one back out shows it and is remembered as shown.
- P3 [inferred] A new window sizes itself to the canvas, up to 1280 × 720 plus its panes, never
  over 85 % of the screen and never under 900 × 620 pt; the canvas keeps at least 380 pt of width.
  Only a divider drag saves a pane size. The subtitle follows the canvas, after an agent's change
  too.
- P4 [agent, design_handoff_sharp] Every chrome corner is square in both appearances; a timeline
  clip alone keeps 2 pt, and a slider's knob is a block. Sheet, Settings and Welcome buttons are
  square blocks too (SH-4).
- P5 [owner 2026-09-23, SH-2] A design handoff is a guideline: where its value would make Frame
  Job work worse, Frame Job deviates and records the deviation in §11. The first is the slider's
  track, drawn quieter than the handoff's copy so the knob shows against it.
- P6 [agent, AI-14] The inspector has five tabs, always there: Clip, Media, Document, Transcript,
  Assistant (TX-20). A click on a clip shows Clip from any tab but Transcript, which stays and
  scrolls to the clip's first word. A selection changed any other way (a paste, ⌘A, an agent)
  shows Clip only from Media or Document.
- P7 [owner date not recorded, roadmap-09-clip-inspector] The Clip tab is sub-tabs under a block
  pinned above its scrolling sections: the selection header, the action lane, the sub-tab strip.
- P8 [agent, CI-5] The sub-tabs are only those the selection can use (Text, Shape, Graphic,
  Picture, Color, Sound), absent and never greyed, with Clip always last.
- P26 [owner 2026-12-30, #689] A new selection keeps the sub-tab that was open when it has one of
  that name, so grading clips in turn stays on Color; otherwise it starts on its first sub-tab.
  (Not yet built: today every new selection starts on its first sub-tab, CI-5.)
- P27 [owner 2026-12-30, #652] The smallest window a person must be able to work in is one whose
  content is 1280 × 720 pt (X15). Every sheet is checked at that size (#851). The window can
  still be made smaller, down to P3's 900 × 620 pt; nothing is promised below 1280 × 720.
- P28 [owner 2026-12-30, #846] On a keyboard layout that types no Latin letters (Russian, Greek,
  Arabic), a single-letter key is the Latin letter macOS uses for ⌘ shortcuts on that layout, and
  Turkish has a rule of its own so Set In works on the key marked I. On every other layout a key
  is the letter it types. (Not yet built: today the letter keys do nothing on those layouts, and
  on Turkish Set In needs İ.)
- P9 [agent, CI-9] Reset shows on a section's header only while the section differs from its
  default. A row whose selected clips disagree shows a "mixed" badge and stays live (CI-15). A
  section's fold is the inspector's one animation, and Reduce Motion turns it off.
- P10 [owner 2026-09-30, #102] A section header shows a hover, faded in and out; rows show none.
- P11 [agent, CI-10] An edit a person makes that Frame Job refuses beeps and shows "Refused: " and
  the rule's own sentence at the inspector's foot, until the project next changes or the strip is
  clicked. It has no timer, and an agent's refusal never shows there (X1's place in the window).
- P12 [owner asked 2026-12-22, #746] A number field writes only what was typed in it: clicking in
  and leaving is no edit and no undo step, and a value that changed under the field (a clip dragged
  meanwhile) is not put back.
- P13 [owner asked 2026-12-25, #749] Esc in any inspector field (number, name, timecode,
  multi-line) throws the typing away, puts the stored value back and hands the keys to the editor,
  with no question.
- P14 [inferred] A number field at rest shows its value and unit (`24 px`). A typed number past the
  range is held to the range's end, text that is no number changes nothing, and decimals take a
  full stop whatever the Mac's region. A slider press, from mouse-down to mouse-up, is one undo
  step.
- P15 [owner asked 2026-10-30, G-48] A one-line text field (a graphic's string, a marker's name)
  takes the whole width of its row at any inspector width.
- P16 [agent, K-1] Space plays and pauses from anywhere in the editor window, ⇧ and Caps Lock
  ignored. The exceptions: text being typed, a sheet, a button focused under Full Keyboard Access,
  and the focused canvas, where holding Space pans and a tap still plays.
- P17 [inferred] The single-letter keys (J K L, I O, W E, M, T, C, Z, N, the arrows, `,` and `.`)
  take no modifier, with ⇧ and Caps Lock counted as none. They never fire while a person types,
  and none works while a sheet is up (K-6), in the editor window or the Preview Window.
- P18 [owner asked 2026-10-30, K-4] Typing is focus-averse. Only a click in a field, or a command
  that exists to type (a rename, View ▸ Assistant), gives text the keys. A click outside the text,
  Tab or ⇧Tab, and Return in a one-line field each apply what was typed and hand the keys back, so
  Space plays at once. In a multi-line field Return applies and a modified Return is a new line.
- P19 [agent, K-4] Its exceptions: with Full Keyboard Access on, Tab walks the controls as macOS
  has it; an input method that is composing keeps Return and Tab; the Transcript tab's find field
  keeps the keys on Return (TX-37); a click on the title bar ends no typing; and sheets, Settings
  and Welcome keep the system's dialog keys.
- P20 [agent, spec §9] While text is being edited ⌫, ⌘⌫, ⌘↓ and ⌘↑ are text keys: Delete, Ripple
  Delete, Open Nest and Close Nest are off. Esc leaves crop mode if it is on, otherwise deselects
  the selected action (K-6); with neither it is not consumed.
- P21 [owner asked 2026-12-28, #730] On a row marked mixed, typing or picking the value it already
  shows is an edit: every clip the row applies to gets the first clip's exact value, in one undo
  step. A visit still writes nothing: clicking in and leaving, Return with nothing typed, Esc,
  text that is no number, or opening a colour swatch, which never takes the colour of the swatch
  clicked before it (#658).
- P22 [owner asked 2026-12-28, #730] Multi-line text (Text ▸ Content, a graphic's multi-line
  string) is left out of that: it changes only when its text does, so a letter typed and deleted
  leaves every selected clip's words alone.
- P23 [agent, #758] With several clips selected, a section's Reset and a row's Reset to default
  show when any of them differs, and write only the clips that differ, each back to its own
  default. A folded header's summary is the first clip's, or "mixed" where the first clip's words
  would hide another clip's change.
- P24 [agent, #772] The inspector holds what is stored: a clip whose picture is off (a detached
  sound, a camera Switch by Speaker turned off) keeps its picture settings there, still editable.
  The timeline's marks and Clip ▸ Motion, Look, Remove Background and Film in 3D speak only for a
  picture that shows.
- P25 [agent, #777] The nudge keys are whichever keys type `,` and `.` on the person's keyboard,
  and ⇧ with the same key nudges ten frames whatever it then types. Where `.` needs ⇧ (French,
  Belgian) that key nudges later; the separate `<` `>` key and the keypad never nudge.
- P29 [owner 2026-12-30, #631] The inspector's tab strip and Settings' tab strip can be reached by
  the keyboard and by VoiceOver. (Accepted as recommended; not yet built.)
- P30 [owner asked 2026-12-30, PUB-14] Help ▸ Frame Job Help opens the documentation site in the
  person's browser, with or without a project open.

## Accepted limits
- L1 [agent, AI-14] A selection made by an agent or a menu item while the Assistant or Transcript
  tab shows does not bring the clip's properties forward; a click on the clip does.
- L2 [agent, K-1] Keys, focus and playback have no agent tool: they are view state, X3's
  exception. `set_playhead` is what an agent has.
- L3 [owner asked 2026-10-02, SH-5] One rounded shape in the square chrome: the popover behind a
  Settings section's ⓘ keeps the system's bubble, for its arrow, material and VoiceOver reach.

## Not wanted
- N1 [agent, design_handoff_sharp] A tool rail, options bar, layers panel, status bar or zoom HUD,
  or a left media panel: the media library is an inspector tab, so the canvas gets the width.
- N2 [owner 2026-09-30, #102] The inspector handoff's 64 pt label column and its 8/10 body
  padding: 76 pt stands so long labels fit (CI-7), and the spacing had passed the redesign review.
- N3 [agent, CI-10] The handoff's "rule plus what to do" wording for a refusal, and a timer on the
  strip: the sentence is the core's own.

## Deferred
- D1 [owner 2026-12-30, #852] Key sets for common keyboard layouts other than QWERTY, each placing
  the single-letter keys where they make sense on that layout, Colemak first (the owner types in
  it), and a way for a person to make a key set of their own and save it on their Mac. The keys
  are placed for QWERTY; a set per layout is wanted over one general rule, which would be odd on
  some layout. Not to be done now.

## Open
- Intent: who the window is laid out for is in no record.
- At 1280 × 720 the inspector holds few rows (#652: 3D Camera's 14 and 3D Look's 10 do not fit).
  It scrolls, so it meets P27 as the owner worded it for sheets; whether it should be roomier
  (denser rows, a shorter default timeline, a section that keeps its controls together) is not
  decided. #662 (a 58 pt number field cuts "-480 px") is a separate fit question.
- Keyboard layouts: P28's Turkish rule is not worded (which of `ı`, `i` and `İ` count as I, and
  whether ⇧ and Caps Lock are ignored there as P17 says); the fix for #846 settles it.
- Not in a repo document: the session note of 2026-10-30 says the focus-averse typing of P18 and
  the full-width field of P15 were "owner's own requests" and the Full Keyboard Access carve-out
  the agent's call. K-4, G-48, SH-4 and SH-5 name "the owner" beside their date without saying
  whether the owner chose the behaviour or asked for the change, so they are tagged `owner asked`
  (SH-4 sits untagged inside P4).
- Not in a repo document: the owner's sentence behind P5 (2026-09-23), "it is more important that
  [Frame Job] work well than that you follow strict design specifications that don't make sense".
  SH-2 records only "the user's call".
- #631 cites spec §11 SET-1 and Settings as three tabs (General, AI, MCP); neither is in this
  tree, and spec §9 still describes five panes.
- K-1 came from #35, which reads as the owner's own words, but no record says the owner asked.
- Spec §3 gives the timeline's ceiling as 60 % of the window; `getting-started/editor-window` says
  60 % of the height under the toolbar. Spec §3's toolbar list also lacks Contribute.
- The lines tagged `inferred` (window sizing, what saves a pane size, a field's range and decimal
  rules, the letter keys' modifier rule) have no decision record; nor do which sections start open
  and the per-section fold being remembered, which `getting-started/inspector` states.
