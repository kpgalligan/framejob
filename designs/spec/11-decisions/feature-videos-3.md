# Spec §11 — decisions: feature videos, part 3 (road map "feature-videos" FV3c, FV3d, FV3h, FV3i and FV3j, from 2026-12-09)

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
FV-52…FV-57 were recorded at FV3i, before its code: the pipeline's owed items that live in
`tools/demo-video/`'s Python (FV3f's "Not filed" items 3, 4, 6 and 9, FV3e's item 2) and
FV3g's missing `screens.py` row.
FV-58…FV-64 were recorded at FV3j, before its code: the pipeline's owed items that need the
driver (FV3f's "Not filed" items 2, 5 and 8, FV3e's (a), FV3h's two owed checks) and the rule that
keeps a machine path and a home folder off a take's screen.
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

- **FV-52 — A shortcut key step gets a keycap chip by itself; `"chip": False` drops it; a crowded
  automatic keycap chip is left out.** `cues.keycap(keys)` draws a shortcut as its keycap: the
  modifiers in the order ⌃ ⌥ ⇧ ⌘ (`KEY_GLYPHS`), then the key, named by `KEY_NAMES` (Return, Tab,
  Space, Delete, Esc, Left, Right, Up, Down), or else upper-cased if one character and capitalized if longer ("ctrl+cmd+u" is "⌃⌘U", "cmd+shift+z"
  "⇧⌘Z", "cmd+up" "⌘Up"); a key that is no shortcut by `fjcursor.is_shortcut` (a bare key, "opt"
  with a letter) has none. `cues.key_chip(step)` is the props a `key` step's chip lays over the
  chip base: none for `"chip": False`; a dict chip over `{"label": "KEY", "text": <keycap>}` (the
  text only when there is a keycap); with no `chip` key, the keycap's chip, or none for a bare
  key, which still needs its own `chip`. `"chip": False` is a key step's alone: `cues.validate`
  refuses it on any other step by name (`beat '<name>': "chip": False is a key step's alone (it
  drops the keycap chip)`), because the menu arm's `props.update(step.get("chip", {}))` would
  raise on it after the take. A keycap chip a step did not ask for (no `chip` key) is
  **automatic**, and `cues.thin_chips` drops it, deciding from the last planned chip to the first,
  when the next kept chip, or the first show starting after it, begins less than
  `CHIP_FLOOR + CHIP_GAP` (0.5 + 0.15 = 0.65 s, within 1e-6 s) after it: the chip loop's 0.5 s
  floor would otherwise lay it over the next chip, as a quick ⌘A before a short typed value or
  two ⌘Z in a row would. An authored chip is never dropped and keeps the loop's floor; the floor
  and the 0.15 s gap do not change.

- **FV-53 — "Rec. 709" ends no sentence.** `voice.sentences` does not split after a full stop
  that ends a whole word of `ABBREVIATIONS` ("Rec", "No", "Fig", "vs", "approx", case as
  written) when whitespace and a digit follow it: "Rec. 709" and "No. 2" stay in their sentence,
  and "No. It does" still splits. The dotted-initialism rule ("U.S. Web") stays. Every part stays
  a contiguous slice of the line, in order, so the alignment path's `text.index(part, at)` still
  finds each.

- **FV-54 — A show's clip is trimmed only when it runs past the show; a movie may end up to 0.1 s
  early.** The assembly reads the shown clip's end from `get_project` after `add_clip` and asks
  `cues.show_fit(still, clip_end, show_end)` (within 1e-6 s): a clip ending past the show is
  `"trim"`; a still ending before it is `"trim"` too (`trim_end` stretches it, as before); a movie
  ending at the show's end, or within `SHOW_SLACK` (0.1 s) before it, is `"whole"` and takes no
  `trim_end` (which answered "made no change" for a movie exactly `seconds` long and stopped the
  assembly); a movie ending earlier is `"short"`, refused in the old sentence with "(a movie may
  end at most 0.1 s before its show)". The media-duration check before `add_clip` goes.

- **FV-55 — The caption-over-press finding, `caption-covers-press`.** `cues.caption_covers` checks
  every `down` row with `x` and `y` (posted or drawn) inside a beat's mark whose beat has
  `"zoom": False` and lies under no beat's `focus` (a focus spans `focus.beats` beats): there the
  screen is unzoomed, so `cues.canvas_point` places the press on the canvas from `cues.crop`'s
  answer. A press is covered when its point is inside the box of the caption on screen at its
  cut time (`start <= t < end`), grown by `CAPTION_MARGIN` (8). The box is `cues.caption_box`,
  an estimate of `fj-caption.js`'s bar from its constants (21 px a character, pads 28 and 16, 56
  a line, the wrap width 1536 and `y` 410 by default; the default one-line bar is y 906–994),
  not a measurement. One row per beat and caption, its first covered press: `{"beat", "at",
  "point", "box", "text"}` in `assemble`'s answer as `caption_covers`, and one finding each,
  where `assembly`: `beat '<name>': the caption bar (about x <l>–<r>, y <t>–<b>) is over the
  press at (<x>, <y>), <at> s into the cut: move the beat's caption`. A zoomed beat, a measured
  bar and a keycap drawn by Frame Job's own `add_shortcut_overlays` are not taken.

- **FV-56 — `cues.plot_at` and its four constants, pinned to the Swift sources.** A scope slot's
  trace (`{"id": "scopes.<slot>.trace"}`) includes the waveform's 0/50/100 gutter, so a story's
  `at` fraction is not of the plot. `cues.plot_at(x, y, well=None)` answers the `at` for
  fractions of the plot: the body is `SCOPE_PANEL - 2 * SCOPE_INSET` (248 − 2 × 12 = 224) wide;
  a waveform's plot starts past `SCOPE_GUTTER` (24) and is 200 wide; a parade's wells 0, 1, 2
  (red, green, blue) are each 64 wide, `PARADE_GAP` (4) apart, after the gutter; another `well`
  raises `ValueError`. The constants are `ScopesPanelView.width`, `ScopeSlotView.inset`,
  `WaveformTraceView.gutter` and `ParadeView.gap`, and the selftest reads each from
  `app/Sources`.

- **FV-57 — The selftest's rows S21–S25, nine mutants and `screens.py`'s row.** `selftest.py`
  gains `S21 keycap`, `S21 crowded`, `S21 refused` (FV-52), `S22` (FV-53), `S23 exact`, `S23
  slack`, `S23 kinds` (FV-54), `S24 box`, `S24 point`, `S24 covers`, `S24 zoomed`, `S24 time`
  (FV-55) and `S25` (FV-56), in `make test`. `demo_video_mutants.py` gains nine mutants, each
  failing exactly its rows: `keycap-bare-keys` (S21 keycap), `auto-chip-crowded` (S21 crowded),
  `chip-false-anywhere` (S21 refused), `rec-ends-sentence` (S22), `show-trim-always` (S23 exact),
  `show-no-slack` (S23 slack), `cover-zoomed-beat` (S24 zoomed), `cover-any-time` (S24 time) and
  `plot-no-gutter` (S25); twenty-one in its table, not in `make test` or the gate. `screens.py`'s
  `NOT_SHOWN` gains `RCDevDemoDriver` (`DemoDriver.swift`, FV-1), which no screen launches with.

- **FV-58 — An open answered ahead has five takers.** `panel {answer: open, file, ahead: true}`
  notes the file (`DemoDriver.noteOpenAhead`, unchanged), and the next of five sites to open an
  open panel takes it once (`takeOpenAhead`, unchanged) and shows no system open panel, whose
  sidebar shows the person's own folders: File ▸ Open… (`ProjectDocumentController.beginOpenPanel`,
  FV-9, unchanged), File ▸ Add Media… (`EditorViewController.addMediaFiles`, which imports
  `[url]`), the Media tab row's Relink… (`MediaPaneCommands.relink`), the Missing media sheet's
  Locate… (`RelinkSheetController.locate`) and Add Background ▸ Image…
  (`EditorViewController+AddClips.addImageBackground(_:)`); the last three call what their
  `.OK` arm calls. At each new site the take is FV-19's three lines directly before
  `beginSheetModal`, under `#if FRAMEJOB_DEV_TOOLS`: `if let url = DemoDriver.takeOpenAhead() {
  DemoRun.later { <the site's completion with url> }; return }`, holding no `beginSheetModal`
  or `runModal` and renaming no function (`inventory.py` finds sheet sites by token and
  enclosing function), so Distribution is unchanged. No other open or save panel is adopted
  (Import Captions…, Import LUT…, a cursor file, a graphic's font and asset, a camera log LUT:
  an issue, and a take that shows one is refused, FV-59 (d)). `DemoRun.finish` still clears
  both notes. The parse sentences: "Step N: open needs file, the absolute path the next open
  panel opens." and "Step N: an open answer is given ahead (ahead: true), before the step that
  opens the open panel; the system open panel is never shown."; the step's hit is "the next
  open panel opens <name> and shows none". **Amends FV-9** (one taker) and FV-19's "the open
  panels take the same three lines when a video needs them".

- **FV-59 — No take shows a machine path or a home folder: what a take can show lives under one
  presentable folder, and a take that showed a system file panel is refused.** (a) Two folders.
  `take.DEMO_ROOT` is `/Users/Shared/Frame Job Demo`, the same path on every Mac, naming no
  account; one take at a time holds it (the screen lock, FV-24), and `take.demo_folder()` empties
  a leftover and makes it `0700` first, refusing, in order, a symlink, a folder another user
  owns, and a path `take.private_reason` names: "<root> cannot hold a take: <reason>", the
  reason one of under the home folder, under the temporary folder (`tempfile.gettempdir()`) and
  under `/private`, `/var` or `/tmp` (`SYSTEM_PREFIXES`), each on resolved paths. Under it, only
  what a take can show: `subject/` (Settings' MCP pane draws the helper's path inside the copy,
  `MCPSettingsPane.helperLabel`), `spend` (the spend ledger's failure sentence names its path,
  `AssistantSpend.swift`) and `attempt-N/` with `home`, `media`, `Exports` and the project. The
  take's private folder stays `tempfile.mkdtemp(prefix="fj-take-")`, `0700`, per user and reaped
  by the system: the lent keys (`secrets`), the assembly copy and the recorder's home, keys and
  ledger (never recorded). No key is ever under `DEMO_ROOT`, so a take killed with SIGKILL
  leaves there only a project, clones, a home, a ledger and a copy, which the next take empties,
  and its key copies where the system reaps them; `--check`, `--reuse` and `--plan` never touch
  `DEMO_ROOT`. (b) `record_once` takes the take's shown folder beside its attempt folder, and
  every path it hands the subject comes from `record.subject_paths(story, shown, exe, secrets,
  spend_folder, attempt_folder)`: the bundle (`Path(exe).parents[2]`), the ledger, the home,
  the project, `media` and Exports, and each story `launch` value starting with "/", each passed
  through `take.shown(path, shown)` (inside the folder on resolved paths, no sibling prefix, else
  `ValueError` naming it); a `secrets` inside the shown folder is refused: "the lent keys'
  folder is inside the shown folder: <secrets>". `-RCSecretFolder` names `secrets`, outside.
  (c) A story's `unimported` lists footage names cloned beside `media`'s and not imported (an
  open answered ahead imports them in the take); `build_project` answers `media_folder` in the
  story's `take`, and after its reopen refuses the take when `record.outside_media(project,
  folder)`, every `path` string anywhere under the project's `media`, holds one outside the
  attempt's folder: "the project holds media outside the take's folder: <paths>". A panel's
  `file` is `"$MEDIA/<name>"` on `open` (`<name>` in `media` or `unimported`; `cues.sent_step`
  resolves it under the attempt's `media` folder) and `"$EXPORTS/<name>"` on `save`;
  `unimported` shares no name with `media`; `answer: "cancel"` is refused in a story: "a take
  never shows a system file panel". (d) The driver's `dialog` row gains `file_panel` (`dialog is
  NSSavePanel`, an open panel included); `cues.system_panels(run_log)` answers `{title,
  controller, t}` for each such row, and a take with any writes `run-log-failed.json` and is
  refused before its failure check: "the take showed a system file panel (<controller>
  <title>): answer it ahead with a panel step; nothing was assembled"; `build.py` refuses the
  same from `work/run-log.json` before it assembles (a `--reuse`). (e) Not covered, by name: a
  path the system makes (a temporary file in an error's text); text Frame Job draws without a
  label; and the two paths the subject is handed and draws nowhere, the agent socket
  (`RC_AGENT_SOCKET`, `mcp.launch`'s scratch socket under the temporary folder, which the app
  only logs, `AgentServer+Socket.swift`) and `-RCSecretFolder` (no sentence in
  `SecretStore.swift`, `AssistantConfiguration.swift` or `AssemblyAIConfiguration.swift`
  carries it). The first full take under `DEMO_ROOT` is the owner's, with the orchestrator.

- **FV-60 — A timed wait posts nothing.** `wait {seconds}` joins `DemoStep.postsNothing` beside
  `wait {until}`, `place` and `panel`, so it needs no key window in an active app and never
  re-activates the prepared window over a document window the beat just opened (FV3f's item 5).
  A step after it that posts still checks the front.

- **FV-61 — `scroll` reaches an off-screen target, along either axis, and by an offset.**
  `DemoDriverTargets.scrollPlace(_:among:window:)` answers a `DemoScrollPlace` (`view`, inside
  the scroll view that moves; `rect`, in `view`'s space; `x`, `y`, the axes that move; `lead`,
  what the rect's left and top land past): a `DemoScrollKind`'s own place, else a generic kind's
  view found with `showing: false` (`rect` its bounds, `y` only, `lead` (0, 8)), else FV-6's
  lookup on screen (`named`). `showing: false` drops only the `visibleRect` guards (`labelled`'s
  label, `DemoSectionTarget.section`'s header); a hidden view stays out because `visibleViews`
  drops it, and every lookup with `showing: true` (the default: `resolve`, `named`, `popUp`,
  `swatch`, `slide`, `DemoSectionScope.resolve`) is unchanged. The `DemoScrollKind`s
  (`DemoTargets+Scroll.swift`): `section` (its header), `in` (the inner target among the
  expanded section's descendants, the section found with `showing: false`), `marker` with
  `field` and `look` (their view whether or not its centre shows), all `y` only with lead (0, 8);
  and the timeline's `clip`, `edge`, `timeline`, `ruler`, `playhead`, `action`, `marker` and
  `header`: `view` the `TimelineContentView`, `rect` a point in content space, its x the x that
  kind's `resolve` aims at (`x` false for `header`) and its y the row's top (`y` false for
  `ruler`, `playhead` and `marker`), lead (`TimelineLayout.headerWidth` + 24,
  `TimelineLayout.rulerHeight` + 8), with no on-screen check and no hit test. With no `by`, each
  moving axis's origin is `rect.min − lead`, clamped to the scroll view's range (a non-flipped
  document keeps FV1a's y); `scroll {target, by: [dx, dy], seconds}` instead moves the origin by
  the offset (x right, y down as a person sees it), clamped, the target only naming the scroll
  view; a bad `by` is "Step N: by is [dx, dy] in points: x to the right, y down." The pointer
  rests where FV1a put it. The clip view is moved as before, so `TimelineView.clipViewMoved`
  re-pins the ruler and headers; the frozen `TimelineView.swift` is not edited (its `layout`,
  `pinnedX`, `pinnedY` and the content's `enclosingScrollView` are read). The `scroll` log row
  gains `dx`. `cues.targets` leaves a `scroll` step's `target` out (an off-screen target is the
  point of the step). Out of scope: a table row with no view yet.

- **FV-62 — `choose` on a media row picks from the row's own menu, never shown.** The Media
  tab's Relink… has no other door, so `choose {target: {media: name}, item}` (a `DemoRowMenu`
  kind: `DemoMediaTarget`) resolves the row, builds its menu through `MediaRowView.demoMenu()`
  (its own `menu(for:)` over a synthetic `rightMouseDown`), finds the item by its exact title
  among `DemoDriverMenus.rows(of:)`, glides to the row, draws a secondary click (`down` and `up`
  with `button: 1`, `drawn_only`), logs `choose {item}` and sends the item's action to its
  target as a run-loop block in one undo group (FV-5). The menu is never shown, as a pop-up's is
  not (FV-6). A missing or disabled item fails the step at once with nothing drawn: "<label>'s
  menu has no item <item> (it has <titles, comma-separated>)." and "<item> is disabled in
  <label>'s menu." No other context menu and no posted secondary click are adopted.

- **FV-63 — `demo_prepare` re-applies the stored pane sizes and answers them.** The first window's
  split is laid out at the size `EditorWindowController` gave it, and `demo_prepare`'s
  `setFrame` then rescaled it proportionally (FV3e's 206 and 237 pt for a stored 245). Now
  `EditorViewController.applyStoredPanes()` (internal) is `restorePanesIfNeeded`'s body after
  its guard and its `didRestorePanes = true` (wiring only in the frozen file), and
  `DemoDriver.prepare`, after `setFrame`, lays out the content view, calls it on the window's
  editor, and lays out again. The answer gains `panes: {timeline, inspector}` in points, read from
  `timelineContainer` and `inspectorContainer` (0 while the inspector is hidden). It writes no
  default (`isAdjustingPanes` holds `savePaneSize` off, and it saves only a divider a person
  drags). A proof's pinned timeline (FV-47's 300 pt) now holds exactly where the rescale had
  left about 225 pt at 1280 × 720, so `demo_names_proof.py`'s foreground tier is prepared at
  1280 × 800 for the Color sub-tab's Curves and Look (measured at FV3j).

- **FV-64 — An id above `UInt32.max` is no id, and the proofs.** **Amends FV-33 and FV-48:** a
  clip's and a marker's whole id is read through `DemoArgs.id` (whole, 0…`UInt32.max`, never a
  JSON flag), so `{"clip": 4294967296}` and `{"marker": 4294967296}` are refused in their own
  sentences ("Step N: clip needs clip, a clip's shown name or its whole id.", "Step N: marker
  is a marker's name or its whole id.") instead of naming the clamped id. The proofs:
  `tools/proof/demo_reach_proof.py` (RB1, RB2 background; RF1–RF9 foreground after
  `demo_idle.gate`; Z1; launch pins timeline 245, inspector 320; ten mutants
  `addmedia-panel-shown`, `background-panel-shown`, `relink-panel-shown`,
  `locate-panel-shown`, `timed-wait-posts`, `panes-not-reapplied`, `section-onscreen-only`,
  `label-onscreen-only`, `timeline-scroll-vertical`, `file-panel-unflagged`);
  `demo_names_proof.py` gains NB2's two id refusals, NF6 and NF7 (a Look tile and a marker name
  field scrolled so a strip of each shows with its centre above the fold: not on screen), and
  four mutants `clip-id-clamped`, `marker-id-clamped`, `look-centre-unchecked`,
  `field-centre-unchecked`; `demo_driver_proof.py`'s log-key table gains `scroll`'s `dx` and
  `dialog`'s `file_panel`; `selftest.py` gains `S26 media`, `S27 panels`, `S28 root`, `S29
  shown`, `S29 layout` and `S30 targets` (in `make test`), and `demo_video_mutants.py` seven
  mutants (`media-any-name`, `cancel-in-story`, `system-panels-unread`, `root-under-home`,
  `media-outside-nested`, `keys-under-shown`, `scroll-target-checked`), twenty-eight in its
  table. Twenty-one new mutants in all, past ten because the phase is six items, each one
  item's one decision. None of the proofs is in `make test` or the gate but the selftest.
  Measured at FV3j: `section-onscreen-only` and `label-onscreen-only` are expected survivors,
  because AppKit answers a non-empty `visibleRect` for an inspector view its clip view has
  scrolled out, so the guards they restore never bind; the same makes a generic inspector target
  below the fold answer on screen (#720, not fixed here: it changes FV-6's rule), and RF7 reads
  that label's fold from its hit's frame.
