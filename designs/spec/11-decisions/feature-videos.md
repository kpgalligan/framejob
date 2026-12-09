# Spec §11 — decisions: feature videos (road map "feature-videos", from 2026-12-07)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md).

FV-1…FV-12 were recorded at FV1a, before its code: the demo driver's core, ported from
Doctored's (`~/devel/doctored`, its ADR `designs/demo-video-driver.md`, decisions DV-1…DV-25,
cited here as "DV-n"). Every DV entry is a lesson Doctored paid for in takes; an entry here says
which it carries over and what Frame Job's own shape changes. The road map is
`designs/feature-videos.md`; the tools are §7.9m.

- **FV-1 — The demo driver is three dev tools, under Doctored's names, behind a launch
  argument.** `demo_prepare`, `demo_run` and `demo_status` keep Doctored's names (DV-8) so the
  ported Python pipeline (FV0) needs no renames. They are dev tools (§11 V-1, V-2): compiled
  only under `FRAMEJOB_DEV_TOOLS`, so Debug and Release have them and Distribution has none of
  their code, and their rows and handlers are ordinary dev-tool rows (`AgentServer+DevTools.swift`).
  A launch enables them with `-RCDevDemoDriver YES`, read from the ARGUMENT domain only
  (`UserDefaults.argumentDomain`, `GraphicLinkController+App.swift`'s `launchPolicy` pattern), so
  a persisted default never opens the switch; without it each tool refuses with the switch's own
  sentence (`DemoDriver.disabledMessage`), naming the argument. Doctored's `DR_DEMO_DRIVER=1`
  environment switch and its "every build has the tools" are not carried over: Frame Job's dev
  tools already keep the code out of what ships.

- **FV-2 — A run posts ordinary events to the app's own queue, in real time, and logs them in
  host time and global points.** As DV-1…DV-4: `NSApp.postEvent` of mouse and key events, never
  a CGEvent tap, so the real pointer never moves and no Accessibility grant is needed; a step's
  target is found when the step begins and retried for 3 s (DV-2); `demo_run` answers a run id
  at once and the run's 120 Hz timer runs in the common modes, so it fires inside a control's
  tracking loop (DV-3); every pointer position, press, release, key and menu choice is logged
  with its host time (`CMClockGetHostTimeClock`) and its CoreGraphics global point (top-left
  origin, y down), the rows Doctored's `fjcursor.py` turns into a Frame Job cursor file (DV-4).
  Carried whole: each posted mouse event's own timestamp re-timed at dispatch by a local monitor
  with the post time kept as `posted` (DV-11); a sample where the last event was posted, and a
  sample whose successor is already due, not posted (DV-19, DV-21); a run's own move handed to
  the tracking-area owner under it with entries and exits unless ordinary dispatch reaches it
  (DV-17); modifiers ride on presses and drags with a `flagsChanged` before and after (DV-19);
  `type` posts one key per character on the current layout's key and refuses Return and control
  characters, because Return in a sheet presses its default button (DV-15, DV-16); a key an
  action does not read is refused by name (DV-19).

- **FV-3 — `demo_status` answers off the main thread, from a board the run publishes.** It is
  in `devOffMainTools`, so it never waits for main: not for a live gesture (the lane's AI-12
  wait, `AgentLane.onMainWhenIdle`, which holds every main-thread tool while an inspector slider
  drags), a control's tracking loop or a modal loop. `DemoRunBoard`, under an `NSLock`, holds
  the last 8 runs' status; the run publishes at its start, on every tick and at its end, on
  main, and `demo_status` reads it on any thread. `host_now` is read at the answer, not at the
  publish. This replaces Doctored's read lists (`refuseLiveGestureMutation`'s, the publication
  gate's, `allowedDuringBatch`), which Frame Job's lane does not have.

- **FV-4 — `demo_prepare` is the one call that brings Frame Job forward, through one function.**
  Frame Job has no background launch mode, so nothing is refused for one (DV-5's `DR_BACKGROUND`
  refusal has no counterpart). `DemoDriver.bringForward` is the one place the activation call is
  written: `makeKeyAndOrderFront`, then the call. It was chosen by measurement on the built app
  (FV1a, row F1 of `tools/proof/demo_driver_proof.py`), walking this order and taking the first
  that keeps `make typecheck` at exactly its four baseline warnings and passes F1: (a)
  `NSApp.activate(ignoringOtherApps: true)`, the call every Doctored take ran on from the same
  `subprocess.Popen` launch, which the SDK marks `API_TO_BE_DEPRECATED`; (b) `NSApp.activate()`;
  (c) `NSRunningApplication.current.activate(options: [.activateAllWindows])`. None passing
  stops the phase; no `TYPECHECK_BASELINE` row is added for it. **Measured (FV1a,
  2026-12-07):** (a) is used. With it `make typecheck` printed exactly the four baseline
  warnings (the SDK's `API_TO_BE_DEPRECATED` mark adds none), and on the Debug app F1 printed
  `active` and `key` true 0.22 s and then 0.08 s after `demo_prepare` (two runs); (b) and (c)
  were not tried. On a later run the same day the app came active with the prepared window
  neither key nor main (AppKit gave key to another of its windows when the activation landed;
  a second `demo_prepare` made it key), so `bringForward`, when the app is not active, also
  makes the window key again once, on `NSApplication.didBecomeActiveNotification`; with that F1
  printed 0.12 s and 0.13 s. A run re-activates once (through `bringForward`), logging `activate`,
  only for the window `demo_prepare` prepared in this launch; for any other window a step that
  posts events fails after 3 s naming `demo_prepare`, and nothing is activated. `wait {until}`,
  `place` and `panel` post nothing and skip the check (DV-15, DV-20).

- **FV-5 — An action outside an event runs as a run-loop block, its undo one step.** A `menu`
  step, a `choose` and a panel's answer run through `DemoRun.later`
  (`RunLoop.main.perform(inModes: [.common])`, DV-18), never a main-queue block, so a sheet's or
  a modal's own loop never runs inside the run's timer callout and never starves the agent's
  main-queue hops. When the window's document is a `ProjectDocument` the action runs inside
  `inUndoGroupIfRegistered`, so its edits are one undo step and an action that registers nothing
  leaves undo as it was. A `menu` step finds its item with `UIMenu.lookup` for the run's window,
  its target with `UIMenu.target` and its enabled state with `UIMenu.isEnabled`, and runs it
  with `UIMenu.perform` (which already holds that undo rule), with NO verdict refusal: a run may
  choose a `framework` or `modal` item (File ▸ Open…, Save As…), because the run, not the agent
  server, waits for it. A disabled or missing item is "not on screen" and retried for 3 s; a
  `state` step on a toggle already so is logged `drawn_only` with `already` and not performed
  (DV-23).

- **FV-6 — Targets as Frame Job lays its controls out; house controls read through `Mirror`
  only where a string can be read, never silently.** (Rewritten after FV1a's stop; owner,
  2026-12-07.) `{"id"}` is an accessibility or interface identifier, with `at` a point of its
  bounds (DV-19). `{"slider"}` is an `NSSlider` or an `InspectorSliderControl` right of the
  non-editable label on its row; the short-drag nudge (a drag under 10 pt goes 10 pt toward the
  value and back, DV-18) is `NSSlider`'s alone, because the inspector's slider maps x to a value
  directly. `{"label"}` is the first control right of that label on its row, inside the label's
  own superview and level with it, never an `OptionDisplayControl` readout, a mark gutter or a
  label whose `visibleRect` is empty; or the `OptionCheckboxControl` whose own label it is: what
  `choose`, `click` and `scroll` name in the inspector, whose controls carry no identifiers.
  `{"button"}` is an enabled `NSButton` by title, an `OptionButtonControl` by title or an
  `OptionCheckboxControl` by label. `{"tab"}` is a tab of the inspector's strip
  (`PanelTabsView`) by its `InspectorTab` title, at `PanelTabsView.tabRect`'s arithmetic as
  `InspectorTabBadge.tabRect` mirrors it. `{"row"}` is a visible `NSTableView` row by its first
  label's first line, or by a whole index, negative from the end (DV-21, DV-24). The first
  visible match in view order wins.
  **House controls, with `OptionControls.swift` untouched.** It is carried from Rasterize and not
  forked, and its properties are private. Measured at FV1a on Apple Swift 6.3.3 (arm64, macOS
  26): a closure read out of a stored property through `Mirror` answers garbage when called (a
  class holding `let count: () -> Int = { 42 }` gave 6930127688; a struct, a cast inside a
  generic and a raw-bytes load gave the same; an `(Int) -> Void` received a garbage argument; a
  `() -> NSColor` crashed), so the driver calls no closure it reads through `Mirror`; a `String`
  and a `[String]` read correctly. The driver reads exactly three properties by `Mirror`,
  `OptionButtonControl.title`, `OptionCheckboxControl.label` and `OptionPopupControl.items`, one
  name a line in `DemoDriverControls`, with the house pop-up's selector `itemPicked:`.
  (a) `choose` picks from an `NSPopUpButton` (its selection, then its action) or an
  `OptionPopupControl`; the click is drawn and nothing is posted (DV-13, DV-23). On the house
  pop-up the row is chosen by the control's own menu handler, `itemPicked(_:)` (which writes the
  item's tag and then calls the control's `onEdit`), called with `perform(_:with:)` and an
  `NSMenuItem` whose `tag` is the row's index in `items`.
  (b) A click on an `OptionCheckboxControl` is an ordinary posted click (its `mouseDown` toggles
  it); its state is never read. `click {state}` reads an AppKit checkbox only (an `NSButton`
  whose cell shows its state). Whether a target is a house checkbox is known only once the step
  finds it, so the refusal cannot be made at parse: a `click` carrying `state` whose target lands
  on an `OptionCheckboxControl` fails the run when the step begins, at once (no 3 s retry), before
  any row is logged or event posted for it, with "Step N (click): state is not read on an
  OptionCheckboxControl: click it without state, and set its starting value over MCP before the
  run." A storyboard sets a house checkbox's starting value with the op's own tool before the take.
  (c) `pick` is refused at parse, whatever its keys: "Step N: pick is not taken yet: a house color
  swatch cannot be set from outside its own file; set the color over MCP before the run." It comes
  back when a video needs it. An `OptionSwatchControl` is still a view a target can name (`move`,
  `wait {until}`); nothing of it is read.
  (d) A name that is gone is never "no such control" and never a step that worked: a `Mirror`
  reader that finds no child of that name and type throws "<Class> has no <property> the demo
  driver can read.", and `responds(to:)` false throws "OptionPopupControl has no itemPicked: the
  demo driver can call."; `resolve` and `holds` verify every house control among a window's
  visible views (`DemoDriverControls.verify`: the title; the label; the items and the selector;
  nothing for a swatch), and the step fails at once with that sentence, with no 3 s retry, before
  any row is logged for it.

- **FV-7 — The search order.** The modal window's sheet chain, then the run window's sheets,
  deepest first, then the app's visible floating panels (`NSPanel` with `isFloatingPanel` or at
  `.floating` level: the recorder panel) and any panel `DemoDriverExtensions.panels` accepts,
  each after its own sheets, then the window (DV-2, DV-18, DV-20, DV-22). A key panel of these
  passes the run's front check.

- **FV-8 — `idle` is no export and no analysis.** `wait {until: "idle"}` holds once
  `ExportQueueController.shared.isIdle` (nothing waiting or running on the Export Queue) and
  `AnalysisLane.shared.isIdle` (nothing queued or running on the analysis lane) are both true.
  More job kinds are FV1b's, through `DemoDriverExtensions.conditions`.

- **FV-9 — Panels: a cancel, and an open answered ahead; no save or choose yet.**
  `panel {answer: cancel}` sends the open or save panel in front its own `cancel:` as a run-loop
  block, looking for it 10 s; a panel still up 0.7 s later has its sheet ended, or its own modal
  session stopped, with `.cancel`, logged `panel_forced` (DV-20). `panel {answer: open, file,
  ahead: true}` notes the file, and `ProjectDocumentController.beginOpenPanel` answers it once,
  so File ▸ Open… shows no system panel (whose sidebar shows the person's folders) and opens
  through Frame Job's own open path (DV-23). A `save` answer (plain or ahead) and a `choose` are
  refused at parse in a sentence naming the answer: Doctored's forced save lands only because its
  call site reads the driver's URL (`takeForcedSave`), while Frame Job's call sites read
  `panel.url` (`ExportSheetCommit.swift`, `EditorViewController+SaveFrame.swift`), so a forced
  OK would log a URL nothing uses. Each needs its panel's call site (14 `beginSheetModal` sites),
  which FV1b adopts. `DemoPanelAnswer` has two cases, `cancel` and `open`.

- **FV-10 — The dialog log, and a modal kept over the content.** Every sheet, modal window or
  accepted panel in front of the run's window is logged once its frame has held still for 0.2 s
  (`dialog`: title, controller, modal, panel, frame, the window's content rect and `past`, how far
  it reaches past each content edge), and again when it settles somewhere new (DV-19). An
  app-modal window that reaches past the content is centred over it once, logged `place` with
  `modal: true` (DV-21); `DemoDriver.placeModal` does nothing before `demo_prepare`.

- **FV-11 — Left out of FV1a, and why.** `stroke` and `{"canvas"}` (Doctored's image canvas;
  Frame Job's viewer is FV1b's, in canvas coordinates); `{"screen"}` and `demo_prepare`'s `x`/`y`
  (DV-25's terminal region, FV0's); a new editor window taking the prepared frame
  (`placeNewEditor`, FV1b if a story opens one); the save folder (`DR_DEMO_SAVE_FOLDER`; no save
  answer yet, FV-9); the path guard on a panel's file (Frame Job has no `AgentPathGuard`);
  Doctored's canvas, tool, curve, eye, mask, swatch, rail, disclosure and navigator targets; and,
  since FV1a's stop, `pick` and `state` on a house checkbox (FV-6: no closure can be called
  through `Mirror` and `OptionControls.swift` is not edited; each waits for a video that needs
  it).
  FV1b adds the editor's own targets through `DemoDriverExtensions` (`targetKinds`, `conditions`,
  `panels`) and nowhere else in the core.

- **FV-12 — The proof.** `tools/proof/demo_driver_proof.py`, three tiers on a fixture built over
  MCP from text clips: off (no switch: R1–R3 each tool refuses with the switch's sentence; Z2 the
  three names close `dev_tools.DEV_TOOLS`' run immediately before `import_media`, and the log's
  marker count is its length); background (switch on, never prepared: B1 every action but `pick`
  and every target kind parsed, refused at a bogus last step; B2 the refusals by name, a
  well-formed `pick` among them; B3–B5 `wait {until}` over the generic targets, `idle` and a
  timeout, posting nothing; B6 a `click` failing naming `demo_prepare` with the app still
  inactive; B7 the Document tab's Appearance rows and the marker row's Go found on live controls
  of the four house classes, so `verify` read a title, a label, the items and the `itemPicked:`
  selector); foreground (after `demo_prepare`, all runs under 45 s: F1 the activation measured;
  F2 a menu step and ⌘Z; F3 an inspector slide, its undo, and `demo_status` asked mid-slide; F4 a
  house checkbox clicked and a house `choose` both ways, so a wrong index cannot pass, the house
  `state` refusal, and `state` on the Export sheet's AppKit "Burn in timecode" checkbox; F5 the
  dialog log; F6 a save panel cancelled; F7 File ▸ Open… answered ahead; F8 the log's shapes);
  and Z1, no `Frame Job: ` line. Ten mutants: `switch-ignored` (R1–R3), `unread-key-kept` (B2),
  `activate-unprepared` (B6), `reader-renamed` (B7, `popupItems`), `selector-renamed` (B7,
  `popupPick`), `status-on-main` (F3), `post-times` (F8), `menu-ungrouped` (F2),
  `state-always-posted` (F4 (d)) and `house-state-read` (F4 (c)). The proof drives the app and is
  not in `make test` or the gate.
