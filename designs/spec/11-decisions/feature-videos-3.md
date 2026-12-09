# Spec §11 — decisions: feature videos, part 3 (road map "feature-videos" FV3c, from 2026-12-09)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md). Part 1 is [`feature-videos.md`](feature-videos.md) (FV-1…FV-21, the
demo driver), part 2 [`feature-videos-2.md`](feature-videos-2.md) (FV-22…FV-42, the pipeline and
FV2a…FV3b).

FV-43 and FV-45 were recorded at FV3c, before its code; FV-44 after its first measurement and
before any fix's code. FV3c is #683: a click the demo driver posts sometimes does nothing (FV3b's
record: LF3's Add Action once, LF4 and LF5's "opened no menu", TF6's Clip tab, LF1's band once).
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
