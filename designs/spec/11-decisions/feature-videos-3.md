# Spec §11 — decisions: feature videos, part 3 (road map "feature-videos" FV3c, FV3d and FV3h, from 2026-12-09)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md). Part 1 is [`feature-videos.md`](feature-videos.md) (FV-1…FV-21, the
demo driver), part 2 [`feature-videos-2.md`](feature-videos-2.md) (FV-22…FV-42, the pipeline and
FV2a…FV3b).

FV-43 and FV-45 were recorded at FV3c, before its code; FV-44 after its first measurement and
before any fix's code. FV3c is #683: a click the demo driver posts sometimes does nothing (FV3b's
record: LF3's Add Action once, LF4 and LF5's "opened no menu", TF6's Clip tab, LF1's band once).
FV-46 and FV-47 were recorded at FV3d, before its code: the four demo-driver proofs wait for an
idle, unlocked Mac and pin their layout (FV3c's record: the targets proof's ten Release runs at
9/17 on the owner's pane sizes, and two mutants unscored on a locked console).
FV-48…FV-51 were recorded at FV3h, before its code: #687 and FV3f's "Not filed" item 7, the
controls a story step could not name (the Curves channel picker, a marker's flag and its
Document-tab name field, a track header's switches and a Look tile).
The road map is `designs/feature-videos.md`; the tools are §7.9m.

- **FV-43 — A posted press logs the app's state when it is posted and when it is dispatched;
  presses pair by post time and fall into five classes.** `DemoPressState.read(at:in:)` (dev only)
  reads, at a point in the window's base coordinates: `active` (`NSApp.isActive`), `key` and
  `main` (the window's), `frontmost` (the frontmost app's `localizedName`, `""` when it is this
  process), `hit` (the class of what the content view's superview's `hitTest` answers, `""` for
  none), `enabled` (the nearest `NSControl` at or above that view; absent when there is none),
  `responder` (the first responder's class; "field editor of <delegate class>" for a field
  editor), `menu` (`DemoDriverMenus.open != nil`), `modal` (`NSApp.modalWindow != nil`), `mode`
  (the run loop's current mode) and `idle` (seconds since the last HARDWARE input of any type,
  `CGEventSource.secondsSinceLastEventType(.hidSystemState, …)`, the clock
  `tools/demo-video/take.py`'s `idle_seconds` reads). A posted `leftMouseDown`'s `down` row gains
  `press` (the state when it is posted, written by `DemoRun.click`, which answers the row's index
  and sets `DemoRun.lastPress`), and, when `sendEvent` dispatches it, `dispatched` (the state then,
  written by `DemoRun.dispatched`, which `DemoDispatchClock.onDispatch` now hands the event). No
  other row changes; `t` and `posted` keep their meaning (FV-2: a dispatched row's `t` is its
  dispatch time and `posted` its post time), and a down a control's tracking loop dequeues has no
  `dispatched`. The log's readers (`fjcursor.py`, `cues.py`, `assemble.py`) select rows by `kind`
  and read named keys, so the new keys pass them by.
  Since `finish` sorts the log by `t`, and a release a tracking loop dequeues keeps its post time
  while its press's `t` is its dispatch time, an early release sorts before its press: nothing
  pairs a press with its release by log position. `post_time(row)` is `posted`, else `t`; a
  log's `down` and `up` rows ordered by post time (ties by log position) pair each down with the
  next row when it is an `up`. A posted down falls into every class that applies, in this order:
  `undispatched` (no `dispatched`); `front` (`active` or `key` false in `press` or in
  `dispatched`); `stale-target` (`press.hit` differs from `dispatched.hit`); `early-up` (its up
  was posted before the down's `t`, its dispatch: the release was in the queue before the press
  was handled); else `delivered` alone. The classes describe a press; whether the click did
  anything is read from the project (FV-45).

- **FV-44 — Measured: one lost press in 432 clicks, of no class a delivered press lacks; no fix is
  built.** Measured on the Release app before any fix, under the screen lock, with the owner's
  `/Applications/Frame Job.app` the only other instance: (a) `demo_click_soak.py` at its defaults
  (6 launches × 6 cycles, 262 s): 216 clicks, 216 delivered, 0 lost, 0 failed otherwise, hardware
  input within 1 s of 0 presses; (b), since (a) lost nothing, `--launches 12 --cycles 3` (274 s):
  216 clicks, 208 delivered, 1 lost, 7 failed otherwise, hardware input within 1 s of 58 presses.
  Something was lost, so (c) (`demo_lane_proof.py` five times) was not run; 536 s of proof time
  in all. The tallies: lost `{delivered: 1, front-at-post: 0}` (L = 1); delivered `{delivered:
  424, front-at-post: 0}` (D = 424, the two runs summed). The lost press, (b) 5.2 `menu` (`choose`
  Arrow on `timelinebar.addshape`, the run failing "id timelinebar.addshape opened no menu within
  3 s."): press 10 since `demo_prepare`, classes `[delivered]`, the step's hit `GhostButton`, the
  first step of its run, no `activate`, 0.059 s since the posted row before it, down→up 0.066 s;
  `press` `{active: true, key: true, main: true, frontmost: "", hit: GhostButton, enabled: true,
  responder: FileDropView, menu: false, modal: false, mode: kCFRunLoopDefaultMode, idle: 10.30}`,
  `dispatched` the same but `mode: ""` (no run-loop mode inside `sendEvent`) and `idle` 10.30: the
  press was dispatched, in front, onto the enabled button it was aimed at, with its release posted
  after its dispatch, and no hardware input for 10 s. The seven FAILED runs, all (b) `menu`, each
  "Step 0 (choose): the menu's highlight did not reach Arrow." (1.3, 3.1, 6.1, 6.2, 8.1, 9.2,
  10.3): each after a delivered press (the menu opened), all in the run with hardware input near
  58 presses and none in the run with none; a real pointer over a popped menu moves its
  highlight, which FV-40's pick does not expect. Out of FV3c's scope (its spec: a pick that fails
  after a delivered press is owed, not fixed). **The decision:** a tally key selects a fix only
  when a lost press carries it and at most 1 in 20 delivered presses does (FV-45). The lost
  press carries `delivered` alone, which 424 of 424 delivered presses carry too, and neither
  `front-at-post` nor `early-up`; so neither fix A (the front checked at the press) nor fix B (a
  release after its press's dispatch) is built, and nothing else is. The cause is not found:
  every state FV-43 reads was a delivered press's. What it would take: a longer soak (at 1 in 432,
  three lost presses want about 1,300 clicks, some 27 minutes of soak at the measured 1.24 s a
  click), and, since the five classes cannot tell this press from a landed one, a further design
  that reads past the press inside the control: whether the button's action was sent
  (`showAddShapeMenu`), whether `NSMenu`'s begin-tracking came and when, and whether the item's
  `accessibilityFrame()` stayed empty (FV-40's "opened no menu within 3 s" covers both a menu
  that never opened and one whose rect never became readable). FV-43's log rows and FV-45's
  reports stay, so the next lost click in any proof or take carries its state.

- **FV-45 — Every proof reports a lost press's state, and a soak counts lost and delivered presses
  by class.** `demo_driver_proof.py` keeps the statuses `Doc.run` ended since the last `check`
  (`recent`) and the number of posted downs since the last `demo_prepare`, and `check` (its
  signature unchanged, so `demo_lane_proof.py` and `demo_targets_proof.py` gain it through their
  import) appends to a FAILED row "; presses: " and `press_report` of each: one clause per posted
  down, with its ordinal since `demo_prepare`, its classes, the step's `hit` class, the previous
  step's action (or "run start"), an `activate` row before it, the seconds since the previous
  posted row and from down to up (by post time), and `press` and `dispatched` in full, with
  "hardware input <s> s before" when either `idle` is under 1 s. F8 pairs through the post-time
  rule, wants every posted `down` to carry `press` and at least one to carry `dispatched` ("0
  downs with dispatched" otherwise); mutant `press-dispatch-unlogged` (F8) removes the line that
  writes `dispatched`. `demo_lane_proof.py`'s LF3 presses Remove only after Add added one action
  (otherwise the row fails with its counts and the fixture's action stays), and LF5 (c) reads the
  action through a guard, failing as "(c) FAIL Box has no action (want 1)" rather than raising.
  `tools/proof/demo_click_soak.py` is the measurement: launches as the lane proof's, each cycle
  six clicks, one run each, each read back — `band` (the action's band, then `wait {until: {"id":
  "actionlane.curve"}, timeout: 1}`), `add` and `remove` (`actionlane.addaction` at 8 s and
  `actionlane.remove`, the action count; a lost or failed add skips the remove), `menu` (`choose`
  Arrow on `timelinebar.addshape`, one new clip, taken back with `undo`), `tab-document` and
  `tab-clip` (`select_inspector_tab` read back). A click is LOST when its run ended `done` and
  nothing changed; for `band` when the run failed on its `wait`; for `menu` only on "opened no
  menu within 3 s", which also covers a menu whose item rect never became readable (no log row
  tells the two apart, and both count as lost). Any other failed run is FAILED, with its
  sentence, and counts in neither tally; a delivered click whose press has a class other than
  `delivered` prints CARRIED. Its last line tallies every class of the lost and of the delivered
  presses, with `front-at-post` (not a class: `press.active` or `press.key` false) beside them,
  and the presses with hardware input within 1 s. Exit 0 with nothing lost or failed, 1 with a
  press lost, 3 with only other failures, 2 when nothing ran; not in `make test` or the gate. A
  fix is chosen from the two tallies (FV-44): a key selects one only when a lost press carries it
  and at most 1 in 20 delivered presses does, since a class that marks clicks that land too is
  not their cause.

- **FV-46 — The demo-driver proofs wait for an idle, unlocked Mac before they post, and refuse by
  name past the bound.** `tools/proof/demo_idle.py` holds the wait. It runs before each row
  proof's foreground tier (`demo_driver_proof.py`, `demo_targets_proof.py`,
  `demo_lane_proof.py`: in `app_rows`, outside `foreground_rows`) and before each soak launch's
  `prepare` (`demo_click_soak.py`, after the fixture); a background row never waits. The wait is
  FV-25's: 60 s without keyboard or mouse input, for at most 300 s, on the clock
  `tools/demo-video/take.py`'s `idle_seconds` reads (imported, never copied). Before each idle
  reading it reads the console's lock (`IOConsoleLocked` in `ioreg -n Root -d1 -a`, the parse
  of `insert_flash_probe.py`'s `console_locked`; a failed read answers unlocked), and a locked
  console refuses at once: "the idle wait: the console is locked; nothing was posted. Run it
  again with the Mac unlocked." Past the bound: "the idle wait: no 60 s without keyboard or mouse
  input in 300 s; nothing was posted. Run it again when the Mac is free." `record.wait_for_idle`
  is not reused: its sentence says "nothing was recorded" and it raises `SystemExit`. A refusal
  fails each selected foreground row by name with the sentence (through `check`, so a run since
  adds its press report) and never skips one (only the recording proof's granted tier skips for a
  host condition); in a `--mutant` run it ends the run with exit 2 as "mutant <name>: the control
  could not be performed — <sentence>", before any verdict, so a refused run is re-run, never
  scored CAUGHT or SURVIVED. The wait is outside each proof's `FOREGROUND_BOUND` (measured from
  after it) and outside the soak's `--bound`: no new soak launch or cycle starts once `--bound`
  seconds of the soak's own time have passed, the idle wait (at most 300 s a launch) not
  counted. The soak reads "input since" at each cycle's end (the hardware clock under the
  seconds since the cycle began, after its set-up): a cycle a person touched is set aside, its
  clicks counted as `touched` and in no other tally, printed `TOUCHED <launch>.<cycle>: hardware
  input during the cycle; <k> clicks set aside`; its exit is 2 when every click was set aside
  (none ran included): nothing was measured. A soak launch whose wait refuses prints `FAILED <n>
  idle: <sentence>` and ends that launch; a launch whose `prepare` does not make the window
  active and key ends too, cycling nothing. Not in `make test` or the gate, like the proofs they
  serve; the check of this change is `demo_idle.py --selftest` (I1–I7: the bound, at once, a
  clock reaching 60, input since, a lock at once and mid-wait, the gate, the lock's parse, all
  with stand-ins, no real input, no `ioreg`, no app) and `demo_click_soak.py --selftest` (S1–S4:
  a touched cycle, the exit codes, the last line; stand-in statuses, no app).

- **FV-47 — The demo-driver proofs pin the editor's layout at the app's defaults in the argument
  domain.** A Release instance reads the owner's own `com.kgalligan.FrameJob`, where
  `FrameJobTimelineHeight` 161 and `FrameJobInspectorWidth` 439 put TB3, TF1–TF3, TF5, TF6, TF8
  and TF9's targets off screen (FV3c's ten Release runs at 9/17). `demo_driver_proof.LAYOUT` is
  `-FrameJobTimelineHeight 300 -FrameJobInspectorWidth 304 -FrameJobTimelineTrackHeight 1
  -FrameJobSafeGuidesVisible <false/>`: the app's own defaults (`EditorViewController`'s
  `defaultTimelineHeight`, `defaultInspectorWidth` = `DS.panelWidth`, `trackHeight = 1`, safe
  guides off), plain digit strings because `double(forKey:)` and `integer(forKey:)` read a
  string, so a parse failure cannot silently become 0. The driver proof's "on" launch takes it
  (`SWITCH + PINS + LAYOUT + PICK_PINS`), and `demo_targets_proof.LAUNCH` (`ddp.SWITCH + PINS +
  ddp.LAYOUT + …`), which `demo_lane_proof.py` and `demo_click_soak.py` launch with. It is never a
  write to a domain: the argument domain only, `mcp.py`'s `DEFAULTS MOVED` guard silent, and no
  proof drags a pane divider, so `savePaneSize` writes nothing. `PINS` is unchanged.

- **FV-48 — Four more editor target kinds: `channel`, `marker` (with `field`), `header` and
  `look`.** Each is a row in `DemoDriverExtensions.targetKinds` and a struct in a
  `DemoTargets+<Area>.swift` file (`marker` and `header` in `DemoTargets+TimelineBands.swift`,
  `channel` and `look` in `DemoTargets+Grade.swift`); the core's files are not edited. `field` is
  `marker`'s sibling, never a kind key, and no new kind key is a sibling another kind reads.
  (a) `{"marker": name | id}` names a marker of the timeline's `snapshot.markers` by its exact
  name or its whole id (`DemoArgs.whole`, so a JSON boolean is refused, FV-33); none there (a
  nest open, or no such marker) is not on screen, and two of that name fail at once: "2 markers
  are named Twin; name one by its id." Its point is the flag, the content point
  (`layout.x(for: time) + 3`, `pinnedY + 6`) through `DemoTimeline.hit(…, lane: false, …)`,
  checked `.marker(id)` by `TimelineContentView.hit(at:)`; any other answer fails at once: "the
  marker 9's flag is not grabbable there: the timeline answers marker 8." (the hit test answers
  the first marker within 6 pt, so a flag under 3 pt from an earlier one is that one's). (b)
  `{"marker": name | id, "field": "name"}` is the centre of the visible view identified
  `doc.marker.<id>.name` (the Document tab's name field, FV-50). (c)
  `{"header": {"track": name | index, "switch": "hide" | "mute" | "lock" | "solo" | "mix"}}`
  is the middle of that switch, `TimelineHeaderView.buttonRect(position, height:
  layout.trackHeight(row:))` offset by (`pinnedX`, `layout.rowTop(row)`), `row =
  layout.row(forTrackIndex:)` and `position` the switch's place in hidden, muted, locked, solo,
  mix; on screen when inside the content's visible rect and below the ruler; checked
  `.headerButton(row:button:)`, else "<label> is not grabbable there: the timeline answers …".
  `track` is parsed and resolved as `timeline`'s is. (d) `{"channel": "Master" | "Red" | "Green"
  | "Blue" | "Hue" | "Sat"}` is the middle of that cell's `accessibilityFrameInParentSpace()`,
  read from the visible `CurveChannelPicker`'s `accessibilityChildren()` (FV-49), never from
  `cellRect`; `Hit.view` the picker. (e) `{"look": name}` is the centre of the first visible
  `LookTileButton` in view order (the built-ins, then the LUTs) whose `accessibilityLabel()` is
  the name the gallery shows (`None`, a look's `displayName`, a LUT's `LookGallery.lutName`).
  `look` and `marker` with `field` are not on screen unless the view's centre is inside its
  `visibleRect`, as `channel`'s point must be inside the picker's: a tile or field showing only
  an edge at the inspector's fold gets no click (nil, retried 3 s). Every point but the two
  timeline ones' checks follows FV-13 (nil not on screen, a throw fails at once); the timeline
  ones follow FV-14. The parse sentences: "Step N: marker is a marker's name or its whole id.",
  "Step N: field is name, the Document tab's name field for the marker.", "Step N: header needs
  track, a track's name or its index, 0 the back-most.", "Step N: switch is hide, mute, lock,
  solo or mix." (`header`'s object read through `DemoArgs.object`, `track` and `switch`), "Step
  N: channel is Master, Red, Green, Blue, Hue or Sat.", "Step N: look is a look tile's name, as
  the gallery shows it." The labels: "the marker <name | id>'s flag", "the marker <name | id>'s
  name field", "the <switch> switch of track <name | index>", "the <title> channel", "the look
  <name>". Each hit's detail begins with `TimelineContentView`, `InspectorNameField`,
  `CurveChannelPicker` or `LookTileButton`. A switch and a channel cell take no `state`.

- **FV-49 — The Curves channel picker is an accessibility radio group of six cells.**
  `CurveChannelPicker` is an accessibility element in every build (not under the dev flag), role
  radio group, label "Curve channel", identifier `curves.channels`; its `accessibilityChildren()`
  answers six `CurveChannelCell`s (`NSAccessibilityElement`), made once in `init` in
  `CurveChannel.allCases` order and each brought up to date as it is answered: parent the
  picker, role radio button, label the spoken name (the cell's title, but "Hue vs Hue" and "Hue
  vs Saturation" for Hue and Sat), identifier `curves.channel.<raw value>`, frame in parent space
  `cellRect(index)`, value 1 for the channel being edited and 0 for the rest. A cell's
  `accessibilityPerformPress()` is the picker's `onSelect(channel)` and answers true.
  `mouseDown`, `menu(for:)`, `cellRect`, `draw` and `init(state:curves:)` are unchanged. The
  `channel` target (FV-48 (d)) reads the cells, so its point is the frame VoiceOver is told.

- **FV-50 — The Document tab's marker name field is named.** `DocumentPane.markerRow` sets the
  name field's identifier `doc.marker.<id>.name` and its label "Marker name", unconditionally,
  as FV-39's `actionlane.*` are; `marker` with `field: "name"` finds it by the identifier. The
  row's Chapter, Go and Delete and the Look tiles get no identifier here.

- **FV-51 — The proof `demo_names_proof.py`; the timeline's flags and switches get no
  accessibility element.** One launch on a scratch home with `ddp.SWITCH + ddp.PINS +
  ddp.LAYOUT`, the Curves, Look and Markers sections pinned open, `demo_targets_proof.CLOSED`
  less `video.look` and the Wheels, Summary, Canvas, Rate and Appearance sections pinned closed,
  and snapping off, all in the argument domain. The fixture over MCP: track 0 and a track named
  Titles, a text clip on track 0, an adjustment clip 10–14 s on track 1, markers Marker 1 (2 s),
  Marker 2 (6 s), two named Twin (11 s, 12 s), Near A (4 s) and Near B (one frame later), in
  that order. Rows: P1 and P2 (the probe `demo_names_probe.swift`, built through
  `swift_build.build`: the picker's element, role, label, identifier and six cells with their
  names, identifiers, frames and values before and after a channel change; a press on the Sat
  cell answering true with one `onSelect(.hueSat)`; a probe that does not build fails both by
  name); background NB1 (one step list per kind, a bogus last step refused by its index), NB2
  (seven refusals by name), NB3 (`wait {until}` over each of the five, a hit per step starting
  with its class, no `down` row), NB4 ("2 markers are named Twin…" and Near B's flag answered as
  Near A's, each at once, under 1 s, no `down` row; the zoom read from an NB3 hit, a frame of 3
  pt or more failing the row as its instrument); foreground, after `demo_idle.gate`, NF1 (Hue
  and Sat chosen by `channel`, a point dragged on each hue curve within one point's worth,
  master unchanged), NF2 (a marker renamed by a double-click on its flag, another moved by a
  flag drag to the ruler at 7 s, to the frame), NF3 (a marker renamed through its Document-tab
  field), NF4 (track 1's lock and track 0's eye switched, one ⌘Z each, pressed only after a run
  that made its edit), NF5 (Black & White and None from the Look tiles); Z1. Eight mutants:
  `channel-cells-gone`, `channel-any-cell` (NF1), `marker-hit-unchecked`, `marker-first-match`
  (NB4), `marker-field-unnamed` (NF3), `header-kind-gone`, `header-row-unreflected` (NF4),
  `look-kind-gone` (NF5); no mutant only removes a marker kind's row (`marker-hit-unchecked`
  holds the flag's check). Not in `make test` or the gate, like FV-12, FV-21 and FV-41. The
  timeline's drawn marker flags and header switches get no accessibility element here: their
  views are in the frozen `TimelineView.swift` (residue for an issue), and no row or mutant
  holds the centre check of `look` and `marker` with `field` (owed in the record).
