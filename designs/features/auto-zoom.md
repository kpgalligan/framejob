# Auto Zoom

Covers: Auto Zoom
Decision records: `designs/spec/11-decisions/creator-jobs.md` (CU-5), `creator-jobs-6.md`
(CU-70..CU-77), `creator-jobs-8.md` (CU-116, CO-63), `creator-jobs-9b.md` (CU-118),
`creator-jobs-10.md` (CU-100, CU-101), `creator-jobs-10b.md` (CO-80 (d)), `creator-jobs-14.md`
(CU-140), `deepening-7.md` (#746, #832), `deepening-8.md` (#772); issue #844; the road map still in
progress, `designs/creator-jobs.md` (CU7, CU11, "The owner's answers (2026-11-01)"); no ADR yet

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for") records their
screen and wants a viewer to see what was clicked, without placing each zoom by hand
(`recording/auto-zoom`). It belongs to the cursor bet of road map "creator-jobs": polished screen
recordings were the job Frame Job lost to dedicated recorders, and the bet's edge is that these
zooms are actions on a real timeline, which a person can change and an agent can plan again
(`designs/creator-survey.md`, "The bets"; CU-5). What a good plan must feel like (how often, how
tight, how fast) is in no record; see Open.

## Promises
What it reads and what it makes
- P1 [agent, CU-5] Auto Zoom plans from the recording's cursor file and the project alone, on the
  Mac: no picture analysis, no key, nothing sent. A display or window recorded in Frame Job has a
  cursor file; a camera's clip, a voice-over, a title and a movie from elsewhere do not.
- P2 [agent, CU-5] Each zoom in, pan and zoom back out is an ordinary action on the clip's action
  lane, the kind Zoom to Region makes (X4). Nothing marks it as Auto Zoom's: a later run knows a
  zoom by what it changes (scale and position, nothing else), so a hand-made zoom counts as one.
- P3 [agent, CU-76] The whole plan is one undo step, "Auto Zoom". A plan that changes nothing makes
  no step: the sheet closes, and the tool answers `ok` with a note.

The plan
- P4 [agent, CU-70] A visit starts at a click with any button, or, with Zoom on typing, at a
  stretch of typing (three or more keys, each under 1 s after the last). The zoom in starts Arrive
  seconds before it and is fully in on the click or the first key.
- P5 [agent, CU-70] A later click or typing stretch within Stay of the last activity joins the
  visit; when it falls outside the middle 60 % of the view, the view pans to it, arriving on it.
  The zoom back out takes 0.8 s and starts Stay after the last click or key.
- P6 [agent, CU-70] Scrolling (three or more wheel events under 1 s apart) ends a visit: the zoom
  back out starts where the scrolling starts. When one visit would finish zooming out under 1 s
  before the next starts zooming in, the view pans across instead.
- P7 [agent, CU-70] With Follow the cursor while zoomed, a pointer that stays outside the middle
  70 % of the view for 0.3 s gets a 0.5 s pan: at most one a second, and none that would run into
  a pan to a coming click or the zoom back out.
- P8 [measured, CU-72] A typing zoom aims at the last click at or before the stretch, else at
  where the pointer was: a recording holds when keys were typed, never where (spike CU-S3).
- P9 [agent, CU-70] The zoomed view keeps the canvas's shape, at Zoom times the size the clip is
  placed at, and stays inside the picture, or inside a crop on the clip: near an edge the click
  sits off centre. Every action lands on the frame grid (X9) and eases in and out.
- P10 [agent, CU-70] Only what plays counts: a click in a trimmed-away part is ignored, and every
  time goes through the clip's speed and any speed ramp.

Actions already on the clip
- P11 [owner 2026-11-01, CU-71] Replace existing zooms is off by default, so a person's own zooms
  stay.
- P12 [agent, CU-71] Replace on or off, a planned zoom that would meet an action kept on the clip,
  of any kind, is left out and counted ("1 dropped where an action is already set."), piece by
  piece. No kept action is moved, and nothing is refused when the plan is applied.
- P13 [agent, CU-71] With Replace, the given clips' zooms go first, hand-made ones too, and only
  those meeting the tool's `from` and `to` when they are given. A layout, speed, colour or any
  other action is never removed (CO-63).

Across a split
- P14 [agent, CU-74] The halves of a split clip (side by side on one track, one file, playing
  forward, each carrying on where the last stopped) are planned as one recording. Every zoom back
  out returns to the first half's placement, and no zoom crosses a cut: one that would is moved to
  one side of it.
- P15 [agent, CU-74] A zoom held across a cut carries into the next half by setting that half's
  own scale and position. When that half was not selected, or has a kept action during the hold,
  the zoom goes back out at the cut. Zooms land only on the clips that were given.
- P32 [agent, CU-71] With Replace, a later selected half left zoomed by an earlier run goes back
  to the first half's placement, unless a kept action moves it.

Refusals
- P16 [agent, CU-75] A clip that cannot be planned stops the whole plan, named in its own
  sentence: not a media clip, no cursor file, a cursor file missing or unreadable, plays reversed
  ("…Auto Zoom plans only clips that play forward."), no picture.
- P17 [agent, CU-75] A clip placed smaller than the size a new clip of its file starts at, by over
  0.1 %, is refused: "…is placed smaller than the canvas; a zoom would fill the canvas. Nest it
  (Clip ▸ Nest) and run Auto Zoom inside the nest." A screen scaled up and moved is planned, and
  inside an open nest the canvas is the nest's.
- P18 [owner 2026-12-30, #844] Auto Zoom refuses, in a sentence, a clip whose picture is switched
  off, such as a detached sound, as #772 does for the marks and menu commands (X1); accepted as
  recommended. (Not yet built.)

The sheet
- P19 [agent, CU-76] Clip ▸ Auto Zoom… has no key. It is on when at least one clip is selected,
  every selected clip is a media clip whose file has a cursor file, and no sheet is up; it works
  inside an open nest.
- P20 [agent, CU-70] Zoom starts at 2× (1.25 to 4), Arrive at 0.6 s (0.2 to 2), Stay at 2.5 s
  (0.5 to 10), and Follow the cursor while zoomed on.
- P21 [agent, CU-76] Zoom on typing is ticked, and can be changed, only when a recording holds a
  typing stretch, which takes Record shortcuts at recording time. It is never remembered.
- P22 [agent, CU-76] The sheet reads the cursor files with Zoom dimmed ("Reading cursor files…"),
  then says what Zoom would make ("5 zooms in 2 visits.", each zoom in, pan and zoom back out
  counted as one) or the sentence that stops it, with Zoom dimmed.
- P23 [owner asked 2026-12-28, #832] The sheet plans again whenever the project, the range or the
  open nest changes under it, an agent's edit included, and reads a cursor file again when the
  clips need another (X10).
- P24 [owner asked 2026-12-22, #746] A number typed outside its range is pulled to the nearest end
  when the field is left, so the fields refuse no number and the sheet shows the one Zoom will use.
- P25 [agent, CU-76] Zoom, Arrive, Stay, Follow, Replace and Motion blur (CU-118) are remembered
  from one use to the next, each only when it was changed and Zoom was then chosen. Cancel keeps
  nothing.

Motion blur
- P26 [owner 2026-11-01, CU-118] The motion blur Auto Zoom gives a zoomed clip is 50 % (a 180°
  shutter); accepted as recommended.
- P27 [agent, CU-118] The sheet's Motion blur is on by default. In the same undo step it sets the
  blur on each clip that got a zoom and has none: a clip with its own keeps it, and unticking the
  box takes none away.

The agent's tool, and a recording that lands
- P28 [agent, CU-76] `auto_zoom` plans and applies the same zooms with the sheet's settings as
  arguments, at the sheet's starting values whatever the sheet remembers, in the timeline
  `set_scope` has open. It also takes `from` and `to`, which hold the plan and Replace to a
  stretch, and `motion_blur` from 0 to 1 (0 sets none).
- P29 [agent, CU-76] The tool refuses a value outside its range in the form "zoom is 5; it runs
  1.25–4" (CU-75), `to` not after `from`, and a project that changed while it read the files. It
  answers the counts (visits, added, replaced, dropped, closed at a cut, bases set, blurred) and
  each action it placed.
- P30 [agent, CU-101] Zoom in on clicks, in the recorder panel, runs Auto Zoom on a landed screen
  recording with no sheet, as its own undo step after the landing, with the sheet's remembered
  values and typing on when the recording holds typing. `record_screen`'s `auto_zoom` uses the
  tool's starting values. The box, its default and its order are the Screen recording brief's.
- P31 [owner asked 2026-12-05, CU-140] On landing, how far it zooms comes from the menu beside the
  box (or `auto_zoom_zoom`), never from the sheet's Zoom, which it neither reads nor changes.

## Accepted limits
- L1 [inferred] A click right at the start of a clip has no room before it: the zoom in starts on
  the clip's first frame and takes its full Arrive time, so it finishes after the click.
- L2 [inferred] Near the end of a clip the zoom back out starts early enough to finish by the
  clip's end, whatever Stay says, and is shorter than 0.8 s after a zoom in or pan that arrives
  under 0.8 s from the end. For the halves of a split clip, the end is the last half's.
- L3 [agent, CU-70] Where the picture is narrower or shorter than the zoomed view (a small window
  recorded at its own size, a tall window fitted to the canvas), the view centres on the picture
  in that direction and the canvas shows on both sides.
- L4 [agent, CU-71] A visit can lose its zoom in to a kept action and keep its zoom back out, and
  a second run without Replace meets the first run's zooms and drops most of its plan. The count
  is the only warning.
- L5 [agent, CO-80] After a recording lands with a camera layout, a visit that starts in a screen
  clip's first frame, or at a layout action in the middle of the clip, meets that one-frame action
  and is dropped and counted.
- L6 [agent, CU-75] With Fit new clips to canvas off, a recording bigger than the canvas is
  refused at any scale below 100 %, even one that fills the canvas (a 4K recording at 50 % in a
  1920 × 1080 project).
- L7 [inferred] Nesting a small clip is not enough by itself: inside the nest it keeps its small
  placement and is refused the same way until its scale and position are set back.

## Not wanted
- N1 [agent, CU-5] A mark on an action saying Auto Zoom made it: a later run finds zooms by what
  they change, and the action stays as ordinary as one made by hand.
- N2 [agent, CU-5] A plan for a clip that plays reversed: every cursor planner refuses it by name
  rather than map the recording backwards.
- N3 [agent, CU-75] Zooming a clip placed small where it stands (a screen beside a camera, a
  picture in picture): the zoom would fill the canvas, so the nest is the way.
- N4 [measured, CU-72] Aiming a typing zoom at where the text changed: the recording stores no
  changed regions to aim at (spike CU-S3, 0 of 10).

## Open
- Intent: how a good plan must feel is in no record. Every figure a person sees or feels (2×,
  0.6 s, 2.5 s, the 0.8 s zoom back, the 60 % and 70 % margins, the 1 s that joins two visits) is
  an agent's, and nobody was asked about any of them. Is the defaults' feel right?
- The owner found 200% too far for the recorder's Zoom in on clicks (CU-140) and got a menu there.
  The sheet's Zoom and `auto_zoom`'s `zoom` still start at 2×, as does that menu. Should any of
  the three start lower?
- The comment on #844 says "refuse in a sentence" and does not say where: the menu item dimmed, as
  #772's commands are, or the sheet's sentence with Zoom dimmed, and whether `auto_zoom` refuses
  too. Today "has no picture" covers only a clip with no picture at all. Best reading: the menu
  item dims, and the tool and the sheet refuse by name.
- The sheet reads "Arrive: 0.6 s before the click" and `auto_zoom`'s description says "a zoom-in
  arriving lead seconds before it". CU-70 and `recording/auto-zoom` have the zoom in start that
  long before the click and finish on it. The label and the description read as arriving early.
- JOB-25 (a real tutorial: are the zooms where a person would put them?), JOB-26 (the blur reads as
  motion), JOB-68 (a smaller Zoom at the recorder) and CU12, the owner's screen-tutorial trial that
  carries JOB-25's verdict: no record says a person has run them. Every proof used hand-worked
  fixtures.
- The lines L1, L2 and L7 are stated only by `recording/auto-zoom`. CU-70 says a span is "held
  inside the clip" and no more, so no record accepts a zoom in that finishes after its click.
- The box Motion blur being on by default (CU-118 (d)) was not among the owner's questions: only
  the 50 % was asked.
- `MAP.md`'s `decisions:` line for this entry names CU-76 and CU-140 only. CU-140 is the recorder
  panel's menu (the Screen recording brief's P44); the planner's decisions are CU-70..CU-75.
- Road map "creator-jobs" is still open, so there is no ADR: the phase record is
  `designs/creator-jobs.md`, "CU7 — Auto Zoom".
