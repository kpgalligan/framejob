# Spec §11 — decisions: Creator jobs, Find's ⌘Return onward (road map "creator-jobs", from 2026-11-12)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

The IDs continue the series of [`creator-jobs-13.md`](creator-jobs-13.md), so a citation never has
to say which file. This file is new because `creator-jobs-13.md` reached 499 lines, at the spec's
~500-line split rule. It is the series' newest file: each new decision is appended here, before its
code; `creator-jobs.md` says what the road map builds and how its IDs are made (CJ-7).

## Find's ⌘Return, ⌘F on the Media tab, and on-device word ends (#559, #560, #442, 2026-11-12)

Recorded before the code. The owner decided all three on 2026-11-12 ("go with your
recommendations"): #559's and #560's first options, and #442's third.

- **TX-43 — ⌘Return in the Transcript tab's find field selects the current match, as a click on
  its word does.** The match's whole token range becomes the selection (a match inside a word
  selects that word, a phrase every word it touches), told as a person's selection, so TX-31
  widens it and makes its cut the in/out range. The playhead goes to the match's first word, by
  the click's seek (TX-22: playback goes on if it was playing). The transcript's text takes the
  keys, so ⌫ is Delete Words at once (TX-31) and the arrows move from the selection. The bar stays
  open with its marks, its current match and its anchor: the first Esc clears the selection and
  the next closes the bar (TX-37 (e)), and `openedFromText` is not changed, as a click does not
  change it. With no current match (an empty field, or "No matches") it beeps and the field keeps
  the keys. Exactly ⌘ is held, with ⇪ and the keypad and fn flags allowed, so ⌘ with keypad Enter
  does the same; ⌘⇧Return, ⌥Return and ⌃Return are left to AppKit. Never while an input method
  has marked text, never with a sheet attached. Return and ⇧Return still step and select nothing.
  **Where it is decided:** `TextFocus.keptReturn` answers which of the field's three kept Returns
  a key is (`KeptReturn`: next, previous, select), and the editor window asks it at two doors —
  `performKeyEquivalent(with:)`, for ⌘Return only, because `NSApplication` offers a ⌘ key-down to
  the key window's key equivalents and then to the menus before it dispatches the key through
  `sendEvent`; and `sendEvent`, for all three, as before. A key taken at one door is spent there,
  so it is never handled twice; no menu item and no view in the window has ⌘Return as its key
  equivalent. Which door a running app reaches first is not something a script here can watch
  (the probe's window is never key and its app never active), so both take it, and JOB-67 is the
  real key's check. ⌘Return was free in the field: K-4 (3) leaves ⌘ to AppKit and nothing else
  takes it. **No MCP mirror:** the selection, the range and the playhead are view state, which
  `set_range` and `set_playhead` already reach. Amends TX-37 (d) ("to act on a match the person
  clicks its word": ⌘Return does it too) and (e), and K-4 (3)'s exception (the find field keeps
  ⌘Return as well).
- **TX-44 — `transcript_view`'s `find_step` takes `"select"`.** ⌘Return's path (the pane's
  `findSelect()`), once, after `find`; refused while the bar would be closed, as `next` and
  `previous` are. The argument set is unchanged; the refusal of an unknown step names all three.
  Amends TX-38.
- **TX-45 — Edit ▸ Find… (⌘F) gives the keys to the Media tab's search field while that tab
  shows.** One item, one title, "Find…", decided by which tab shows: the Transcript tab opens its
  find bar (TX-37, unchanged); the Media tab makes its Search by name field first responder with
  its whole text selected, and pressed again selects the text again; on the Clip, Document and
  Assistant tabs, and with a sheet attached, the item stays disabled. The Media arm is offered
  only while the field is on screen: the inspector not hidden, the Media tab showing, the project
  holding media (with none the find band is not built, spec §4.3c) and the Media section open. A
  shut section keeps the item disabled rather than opening it, because whether it is shut is the
  person's saved preference; Find never switches tabs either. The field is scrolled into sight in
  the inspector. The hand-back is K-4's, unchanged: Return and a click outside give the keys to
  the content view, Tab as K-4 (2) says, and Esc empties the field (`MediaSearchField`'s own
  rule). **No MCP mirror:** the search is view state, as TX-37's bar is. The selector stays
  `findInTranscript(_:)` and its validator `validateTranscriptAction`: the frozen
  `EditorViewController.swift`'s validator line, `UIMenuTable.swift`, the menu inventory and the
  proof's mutants name them, and a rename buys nothing a comment does not say. The pane is found
  through a static table keyed by the inspector, `TranscriptPane`'s shape, because
  `InspectorViewController.swift` is frozen. Amends TX-37's first sentence ("enabled while the
  window's Transcript tab shows").
- **TX-46 — On-device word ENDS are the recogniser's: a known limit.** TX-19 moves an on-device
  word's start to where its sound begins (TX-15) and leaves its end where the recogniser put it.
  Measured on TX1b's fixtures, a synthetic voice (`word_onset_proof.py` O7, against each phrase's
  last sample over −40 dBFS): ends up to 227.5 ms late (`pause.wav`: dog +227.5, jugs +168.7,
  jump +137.9, vow +36.4 ms) and 315 ms early (`page.wav`, phrase 74, "afternoon."). TX-30 caps a
  word cut at the last deleted word's end plus 1 s, so an early end puts the cap early: deleting
  "afternoon." left 210.8 ms of pause before "Turn" (C1, reported, not scored), the one gap of
  101 past TX-19's acceptance of 0.2 s, by 10.8 ms. A late end lets the cut run that much further
  into the pause, never past the next kept word's start. **Not fixed now (the owner):** the error
  is measured on a synthetic voice only, and the same spike's real-speech rows, S-TH1 and S-RT1,
  are owed. If real speech shows it, the fix is to move ends by the evidence that moved starts
  (the last speech cell's end, refined on the peaks), not to measure the cap from the next word's
  moved start, because the pause token (TX-34) and on-device caption timing read the same ends;
  it needs its own measurement, as the starts did. Until then the site says that an on-device
  word's end is the recogniser's, so a little more or less of a long pause can stay than the
  one-second rule suggests, and JOB-11 is where the owner hears it on S-TH1. No code. Amends
  nothing: TX-19 and TX-30 stand, and their index rows point here.
- **TX-47 — The proof.** `tools/proof/transcript_find_proof.py` with `transcript_find_probe.swift`,
  Find's instrument since TX-39, over the app's own editor window, keys through the window as
  TX-39 says. Probe row **F17**, ⌘Return, each letter's verdict in its detail: (a) offered as
  `NSApplication` offers it, `window.performKeyEquivalent(with:)` answering true — the current
  match selected, the playhead at its first word, the in/out range set, the transcript's text
  first responder, the bar open with the same current match and count; (b) through `sendEvent`
  alone, the same; (c) a phrase, every word selected and the playhead at the first; (d) part of
  a word, the whole word; (e) no match, nothing moved and the field keeping the keys; (f) ⌘⇧Return
  taken at neither door, nothing selected; (g) the first Esc clears the selection and the next
  closes the bar, and after another ⌘Return ⌫ makes one "Delete Words". F4 stays the guard that
  Return and ⇧Return select nothing. Probe row **F18**, ⌘F on the Media tab: (a) the validator
  false on Clip, Document and Assistant and true on Media and Transcript; (b) after a name was
  typed and the keys handed back, the action makes the field's editor first responder with its
  whole text selected, and again from a caret at the end; (c) typing there narrows the list; (d) Return hands the keys to the content
  view and Space then plays; (e) with the Media section shut — set as a volatile argument-domain
  default, so the probe writes no preference — the validator is false and the action beeps
  without moving the keys; (f) the same with the inspector hidden — its container hidden
  directly, not by Hide Inspector, which writes a default; (g) with the field scrolled out of the
  inspector's sight, the action brings it back into sight. App rows: A1 also finds the item
  disabled on the Document tab; **A6** `find_step: "select"`: the answer's selection the current
  match, the view first responder and the field not, the current match unchanged, the playhead
  where a click on the match's first word puts it, the in/out range set where there was none,
  the project unedited, and the step refused with the bar closed; **A7** the item disabled on the Media tab
  of an empty project and run on the Media tab of one with media; Z0 also reads `find_step`'s
  enum as next, previous and select. **Mutants**, one per decision, each read by the letters it
  fails: #559's seven, `command-return-untaken` (F17 a–d, g), `key-equivalent-door-shut`
  (F17 a), `send-event-door-shut` (F17 b), `shifted-command-taken` (F17 f), `select-keeps-keys`
  (F17 a–d, g), `select-no-seek` (F17 a–d, g) and `select-first-word-only` (F17 c); #560's four,
  `media-arm-off` (F18 a), `media-find-unshown` (F18 e, f), `media-find-no-focus` (F18 b, c, g)
  and `media-find-no-scroll` (F18 g). Eleven, over the root rule's ten for one change because two
  issues' decisions share the instrument, which now carries forty-five with TX-39's thirty-four.
  JOB-67 adds a real ⌘Return and a real ⌘F on the Media tab. #442 has no row: its checks are
  `spec_index_proof.py` and `docs_site_proof.py`. Amends TX-39.

## The key-equivalent door asks for the key window (#603, 2026-11-12)

Recorded before the code. #603's first option, chosen by the issue loop's classifier as a defensive
guard (no owner choice).

- **TX-48 — The editor window's `performKeyEquivalent(with:)` takes ⌘Return only while it is the
  key window.** If AppKit offered an unclaimed ⌘ key-down to the key equivalents of a window that
  is not key, then with two documents open and B's find field left as B's first responder, a
  ⌘Return pressed in A (a new line in A's canvas text editor, K-2) would select and seek in B's
  transcript and never reach A. Whether AppKit does is not shown: no app is activated here and the
  probe's window is never key, so the guard is defensive. The window's own key status is asked
  BEFORE `keepReturn`, because `keepReturn` hands the field the key (`returnPressed`) before it
  answers; a window that is not key passes the key to `super` untouched. `sendEvent` asks nothing
  more: a key-down is dispatched only to the window it belongs to. In the key window nothing
  changes and both doors still take ⌘Return; were the window being typed in ever to answer not
  key at that moment, its `sendEvent` would still take the key (no menu item or view has
  ⌘Return, TX-43). **The seam:** the door reads `keyWindowStandIn ?? isKeyWindow`.
  `keyWindowStandIn` is an internal `Bool?` on `EditorWindow`
  that the app never sets; a probe sets it, because its window is never key and `EditorWindow` is
  final (`TranscriptView.laysOutWhenIdle` is the precedent, ungated by `FRAMEJOB_DEV_TOOLS`). A
  stored stand-in rather than a function the probe calls, so F17 (a) still goes through the real
  override and the new letter reads the real `isKeyWindow`. **The proof:** F17 (a)–(g) run with the
  stand-in true, as `NSApplication` presses a key in the key window; new letter **(h)**, the
  stand-in cleared on the probe's window, which is not key (asserted): ⌘Return offered at the
  key-equivalent door is answered with `super`'s answer, false, and the selection, the in/out range,
  the playhead, the field's keys and the bar's current match do not move. Two more mutants:
  `key-equivalent-any-window` (the door without the guard, the tree before #603: F17 h) and
  `key-test-after-take` (the guard asked after `keepReturn`: F17 h); `key-equivalent-door-shut`
  moves to the new line and still fails F17 (a). With TX-47's eleven that is thirteen for #559,
  #560 and #603 on one instrument, over the root rule's ten for TX-47's reason; the instrument now
  carries forty-seven. JOB-67 adds the real keys' check: ⌘Return in one project's canvas text
  editor while a second project's find field holds the keys.
  Amends TX-43 (the key-equivalent door asks for the key window) and TX-47 (F17 (h), the count).

## The recorder's Zoom in on clicks amount (2026-12-05)

Recorded before the code. The owner's ask: Zoom in on clicks zooms too far at Auto Zoom's 200%,
so the recorder panel says how far.

- **CU-140 — A Zoom pop-up beside "Zoom in on clicks", the zoom the landed recording's Auto Zoom
  plans at.**
  - (a) **The pop-up** sits beside the box in the same grid row (`sheetRow([autoZoom,
    autoZoomLevel])`), its seven items titled `"\(Int((v*100).rounded()))%"` for 1.25, 1.5,
    1.75, 2, 2.5, 3 and 4, each carrying `NSNumber(value: v)` and read from `selectedItem`, never
    by index (`+Rows`' rule). Percent, because the owner says 200% and Follow Subject's Zoom is in
    % (VR-29). It belongs to `RecorderPolishBoxes` but not to its `all`, which stays the three
    boxes. Its accessibility label is "Zoom in on clicks amount"; its tooltip says it is Auto
    Zoom's Zoom.
  - (b) **Live only while idle with a screen source AND the box ticked**; greyed, it keeps its
    value.
  - (c) **Its own key**, `FrameJobRecordingAutoZoomZoom`, the panel's nineteenth, a Double:
    absent, non-finite or not one of the seven reads 2. It is written ONLY when the pop-up
    changes (`autoZoomLevelChanged(_:)`, then `controlChanged`), never by `persistChoices`, so no
    other control, and no probe that ticks a box, writes it; restored on show. It is not the Auto
    Zoom sheet's `FrameJobAutoZoomZoom`: the sheet keeps its own Zoom, in ×.
  - (d) **The choice carries it** as `RecordingChoice.autoZoomZoom` (default
    `AutoZoomSettings().zoom`, 2), read only with `autoZoom`. The panel's follow plans with Auto
    Zoom's remembered sheet values but `zoom` = `result.choice.autoZoomZoom` (amends CU-101 (g));
    the tool door with `AutoZoomSettings()` but `zoom` = the choice's (amends CU-100's and CU-101
    (j)'s "tools' defaults").
  - (e) **`record_screen`'s `auto_zoom_zoom`**, a number, default 2, read right after the three
    polish booleans and before any grant: `doubleArg`'s own type refusal, then outside 1.25…4 (or
    non-finite) "auto_zoom_zoom is <v>; it runs 1.25–4." (`SpeedUpTyping.plain(v)`), then given
    without `auto_zoom: true` "auto_zoom_zoom sets how far auto_zoom zooms in, so it needs
    auto_zoom: true."; a JSON null is not given. With `voice_over` and `camera` it is a stranger
    refused by name, after `speed_up_typing` in both lists (amends CU-102 (b)).
  - (f) **`land_recording`'s same argument**, refused without `movie` with the other polish names
    ("auto_zoom_zoom cannot be given without movie — a voice-over has no screen clips."), then
    the same refusals; its choice carries it, so the panel door's zoom comes from the argument,
    not the pop-up (amends CU-102 (c)).
  - (g) **No core change**: `plan_zooms` already takes `zoom` in 1.25–4
    (`core/src/cursor_zoom.rs`).
- **CU-141 — The proof.** `tools/proof/cu10_probe.py`: **Q8** the panel, never shown — the pop-up
  in the box's grid row, the seven titles and values, its action `autoZoomLevelChanged:` on the
  panel; an absent key reads 2; ticking a box leaves the key absent; choosing 150% writes 1.5 and
  `currentChoice().autoZoomZoom` is 1.5; a stored 3 restores 300%, a stored 1.8 and a stored "x"
  read 200%; enabled only idle with a display and the box ticked (Microphone Only, Camera, a
  countdown and the box off grey it), greyed keeping its value. **Q9** `recordingAutoZoomZoom`:
  absent and null read 2; 1.25, 1.5 and 4 with auto_zoom read themselves; 1.2 and 4.5 the range
  sentence exactly; 1.5 with none asked the needs sentence exactly; 5 with none asked the range
  first; `"x"` refused; `recordingSourceKind` refuses it by name with voice_over (after
  speed_up_typing, before keys) and with camera. Q1 finds the "When it lands:" label by walking up
  from the box to its grid (as `gridRow(of:)`), since the box now sits in a row stack. Mutants
  `zoom-popup-ignored` (Q8), `zoom-written-on-any-change` (Q8), `zoom-range-admitted` (Q9) and
  `zoom-without-auto-zoom` (Q9). `tools/proof/cu10_proof.py`: **P8** the tool door with
  `auto_zoom: true, auto_zoom_zoom: 1.5` — the answer holds `auto_zoom`, the undo top is "Auto
  Zoom", and the project equals a fresh landing with none plus `auto_zoom {clips, zoom: 1.5}` by
  hand and differs from one at 2; **P8b** the same through the panel door; **P9** `auto_zoom_zoom:
  5` and `auto_zoom_zoom` without `auto_zoom` refused in the exact sentences through
  `land_recording` and `record_screen` (before any grant), and with `source: voice_over` by name,
  the project unchanged. Mutants `tool-zoom-default` (P8) and `panel-zoom-remembered` (P8b).
  `recording_probe.py` 5d's harness keys are nineteen. JOB-68 is the person's check: a real
  recording at 150% and at 125%.

## The cutout's edge refined, and masks read at 1920 (#439, 2026-12-27)

Recorded before the code. The owner answered CO-43's two questions with a yes to both, and that
masks made before may be made again.

- **CO-44 — The mask is refined by a guided filter before r0 (amends CO-27, CO-40).** CO-S3's pick:
  the picture's luma as the guide, radius 4 at twice the mask's size, eps 0.01.
  - **The pass.** `encodeCutouts` runs once a frame after step 0 and before the mattes and the
    destination pass, on the frame's own command buffer, so a converted source is read converted.
    For each (composition track, mask media) that a cut-out layer draws it looks the mask up once
    (CO-25's one `stat` stays one) and encodes three kernels: the moments of guide and mask, a box
    along each axis, the coefficients a and b, and the same box again. Its answer is one
    `rgba16Float` texture, a in `.r` and b in `.g`, at twice the mask's size, in display
    orientation. `prepare` reads that answer; it never looks a mask up itself.
  - **The draw.** The texture binds at `texture(4)` in the mask's place and the cutout group's spare
    float is `cutoutGuided`, 1 when it is coefficients. `cutoutCover` then reads
    `m = saturate(a·g + b)`, g the guide at the pixel's own `cutoutUV`, and remaps m by r0
    unchanged, so Edge and Feather mean on the refined mask what CO-40 says of a mask. Every draw
    through the layer fragments reads it alike: shadow, reflection, matte member, dissolve half,
    subject copy, 3D card and motion blur's samples.
  - **The guide is the picture as the chroma key reads it** (CO-7): straight colour, step 0's
    output, in an HLG project through `keyReading` or the un-lift, then Rec. 709 luma less 0.5. So
    `keyReading` is set for a guided layer as for a keyed one. It is read before the clip's own
    grade: a look never moves an outline.
  - **Video only.** A picture's one mask (CO-107) is drawn as it was: CO-S3 measured video masks,
    and a foreground mask is already the picture's size.
  - **What it costs.** CO-S3 measured +0.18 ms of GPU at 1080p and +0.39 at 4K, back to back. In a
    live preview, whose GPU idles between frames, composing took 4.1 ms a frame against 2.9 on a
    1080p clip and 5.9 against 5.1 on a 4K one (four plays each, no frame lost).
  - **A pass that cannot be made** (no texture, no encoder) draws the mask itself through r0.
- **CO-45 — Masks are read at a long side of 1920 (amends CO-10).** `AnalysisMasks` reads a larger
  source at 1920 and a smaller one at its own size; the stamp's read size is `1920`, so every
  stored video mask is made again. A picture is still read as it is decoded; its person mask shares
  the stamp, so a stored one is made again too, unchanged. A foreground mask has its own stamp.
- **CO-46 — The proof.** `co4_proof.py`: E1 and E2 hold the app to CO-S3's `r2g`, the edge that now
  ships; E3 as it was; E4's rows move off the bar code, whose blocks are edges the outline now
  follows; E5 a clip drawn small, whose outline must be no worse than the unrefined mask's; E6 a
  quarter-turned file, an HLG one and an Apple Log one, both converted at step 0, each cut as the plain one is; a subject copy is
  `co5_proof.py`'s. Mutants: the guide unread, the guide read as HLG, the orientation dropped, the
  picture read before step 0, the box one-way. `co2a_proof.py`'s D7 allows one level on average
  and 16 at worst (CO-27 held 1): the guide is read through the un-lift in an HLG project, and a
  coefficient can multiply its rounding by five. The proofs that call a pixel untouched now ask it
  of the mask five texels round, as far as the filter reaches.
