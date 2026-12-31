# Switch Angle

Covers: Switch Angle
Decision records: `designs/spec/11-decisions/creator-jobs-8b.md` (SW-11..SW-16; SW-10 is the
program track's, held by `switch-by-speaker.md`), `creator-jobs.md` (SW-3), `deepening-8.md`
(#769, #791); spec §6b (`copy_pieces`), §7.9h (the two tools), §9 (the menu). No ADR: road map
"creator-jobs" (`designs/creator-jobs.md`) is still open; its "SW1" section and "SW1's record"
hold what was measured, and its "The owner's answers (2026-11-01)" the two answers given. Issue
#893 holds the owner's answer of 2026-12-31 on the sentences a person reads.

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for", the owner,
2026-12-29) has several cameras lined up on tracks of their own and wants one shot of the program
to show another camera, without re-syncing or re-cutting anything: the shot is swapped "in sync,
with its dissolves kept, as one undo step" (`designs/creator-jobs.md`, SW1, "What a person gets").
It is the hand tool beside Switch by Speaker: that command makes the first cut, and this one fixes
a single shot of it, or picks shots by hand (`multicam/switch-angle`). The owner took it in on
2026-11-01 with "Add all: 1-6"; bet 5 of the creator survey names Switch Angle. `copy_pieces` is
the same idea given to an agent whole: it lays out a program from the cameras in one call a
camera clip. How much hand-picking the menu is meant to carry is not recorded; see Open.

## Promises

*What it is*
- P1 [agent, SW-13] Clip ▸ Switch Angle ▸ replaces the one selected clip, the shot, with another
  track's picture on the shot's own track, over exactly the same span, as one undo step "Switch
  Angle". The new clip shows the camera's own frame at every moment, so the cut stays where it
  was.
- P2 [agent, SW-13] An angle is a track, never a clip or a kind of source: any other track of the
  open timeline whose clips of a video file with a picture leave no part of the shot's span
  uncovered.
- P3 [agent, SW-15] Stills, freeze frames, text, shapes, graphics and nests never cover a span.
- P4 [agent, SW-13] A clip with its picture switched off, or on a hidden track, still covers, so
  the cameras stay on offer after Switch by Speaker hid them (`switch-by-speaker.md` P6, P25).
- P5 [owner 2026-11-01, SW-13] Switch Angle has no keyboard shortcut.

*The menu*
- P6 [agent, SW-15] The submenu sits after Camera Layout ▸ in the Clip menu and is written each
  time it opens: one row per covering track, front track first, named after the track, nine at
  most.
- P7 [agent, SW-15] A name two listed tracks share gets the track's position counted from the
  back, "Camera (2)" and "Camera (3)"; a name only one listed track has is shown as it is.
- P8 [agent, SW-15] With anything but exactly one clip selected, or no track covering it, the
  submenu holds the single item "No Covering Angle", which is never available.
- P9 [agent, SW-15] The cameras are listed but greyed while the shot's track is locked, the shot
  is linked to a detached sound, or a sheet is up on the window.
- P10 [agent, SW-15] It works inside an open nest, on the nest's own tracks.
- P11 [inferred] Only the shot's track must be unlocked: a locked camera track is listed and can
  be switched to, since nothing on it moves.
- P12 [inferred] The kind of clip selected is not tested: a text or picture clip that a camera
  covers is replaced the same way.

*What the switch writes*
- P13 [agent, SW-14] The shot keeps its span, whether its picture and its sound are on, and the
  transitions at both its edges with their kind, curve and audio shape. A shot with its sound
  off gives a new clip with its sound off, whatever the camera's clip has.
- P14 [owner 2026-11-01, SW-14] A re-picked shot does not keep its own video settings: a
  punch-in, a grade or an action on the old shot is not carried to the new camera's piece.
- P15 [agent, SW-14] Nothing else of the old shot carries either. The new piece is cut from the
  camera's own clip and has that clip's settings (P28).
- P16 [agent, SW-15] A shot that crosses several of the camera's clips, as when the camera
  stopped and started, becomes one piece per clip, meeting at plain cuts.
- P17 [agent, SW-15] Where two of the camera's clips overlap, as across a transition, the later
  one takes over at its own start, so a transition between the camera's clips never appears in
  the shot.
- P18 [agent, SW-14] When a piece is too short for an edge's transition to be formed again, that
  transition is dropped and the switch is still made, leaving a plain cut at that edge. The undo
  step is then "Switch Angle (transition removed)".
- P19 [agent, SW-15] After the menu's switch the new piece is selected, or all of them when the
  shot became several (drawn at once: `timeline.md` P24).
- P20 [measured, SW-16] A piece copied from a camera corrected to ×0.999 renders byte for byte as
  the camera shown alone, at five moments; a shot with a dissolve on its incoming edge, its
  outgoing edge and both reads back each overlap's span, kind, curve and audio shape unchanged.

*When it cannot be made*
- P21 [agent, SW-15] The switch is all or nothing: its edits are tried one at a time and the
  first one refused refuses the whole switch with nothing changed (P18's transition is the one
  thing given up). From the menu Frame Job beeps and gives the reason at the inspector's foot.
- P22 [agent, SW-15] The planner's own refusals, in this order: "track T is clip C's own track;
  an angle is another track"; "track T is locked, so clip C cannot be re-picked"; "clip C is
  linked to clip P (Detach Audio's pair); Switch Angle re-picks a clip with no link"; "track T
  does not cover clip C: nothing with a picture plays on it at tick X".
- P23 [agent, SW-15] A neighbour whose edge cannot give up the transition's frames, as a speed
  ramp at its media's end cannot, refuses the switch: "clip X's edge is held at tick Y, short of
  tick Z, so clip B cannot be re-picked". Any other edit of the switch that is refused gives
  that edit's own sentence.
- P24 [agent, #791] An error is shown the way a refusal is, at the inspector's foot and never in
  a later alert: a shot that would become several pieces past the project's limit says "too
  many clips: 4097 (max 4096)". With a nest open the switch is tried on the whole project first
  (`nests.md` P33).
- P25 [inferred] These sentences name clips and tracks by id number and give times in ticks,
  600,000 to the second, in the menu's refusal as in the tool's. (Until P37 is built.)
- P37 [owner 2026-12-31, #893] A person's sentence names the clip and gives the time as the
  timeline shows it. (Accepted as recommended. Not yet built.)

*An agent: `switch_angle`*
- P26 [agent, SW-15] `switch_angle {clip, angle}` makes the same switch as one undo step and
  answers `{ok, step, pieces, transitions_removed, project}`: the step's name, the new clips'
  ids in time order, and how many of the two transitions were dropped (0 to 2). It takes the
  track directly, so it is not held to the menu's nine, and it selects nothing.
- P27 [agent, SW-15] It takes no `scope`: it works in the nest `set_scope` has open. A track
  that does not cover the shot is refused naming the first uncovered tick (P22); an unknown clip
  or track is an error, "no clip with id N" or "no track with id N".

*An agent: `copy_pieces`*
- P28 [agent, SW-12] `copy_pieces {clip, track, ranges, video?, audio?}` copies the parts of a
  clip between the given project times onto another track at the same times. Each piece is
  exactly the middle a split at both its ends would leave: the same source frames at the same
  times, with the clip's speed, ramp, reversal and a graphic's own timeline, and its actions and
  timed words cut as a split cuts them.
- P29 [agent, SW-11] A piece gets a new id, no transition and no link to a detached sound.
  `video` and `audio`, when given, turn each piece's picture and sound on or off; left out, the
  piece keeps the clip's own.
- P30 [agent, SW-11] One call is one undo step, "Copy Pieces". It takes `scope`; inside a nest
  the times and tracks are the nest's.
- P31 [agent, SW-11] Each range's ends snap to the frame grid, a pair written backwards is the
  same range, ranges may touch, and a range empty on the grid is skipped; when none is left
  nothing changes and no step is made.
- P32 [agent, SW-11] Refused with nothing changed, the first that applies, in this order: "clip
  N is a nest: a piece of it would replay the nest from its first frame"; "range [a, b] is
  outside clip C, which runs from S to E"; "ranges [a, b] and [c, d] overlap"; "track T is
  locked, so no piece can be copied onto it"; "track T holds clip X between S and E". The clip
  copied from counts, so a piece cannot land on its own track over itself.
- P33 [agent, spec §7.9h] The tool refuses a missing or empty `ranges`: "ranges is empty — name
  at least one [from, to] pair." A lone `[from, to]` is read as one range.
- P34 [inferred] A copy that would take the project past 4,096 clips fails with nothing changed.
- P35 [agent, SW-11] It has no menu item of its own: a person reaches it only through Switch
  Angle and Switch by Speaker, which write with it (X3's one-way rule).
- P36 [measured, SW-16] Copying 1,000 ranges of a two-hour clip took a median 0.109 s over five
  calls, against a bound of 0.5 s.

## Accepted limits
- L1 [agent, SW-13] The menu lists nine covering tracks at most; a tenth, further back, can be
  switched to only by an agent naming it.
- L2 [agent, SW-11] A range must lie inside the one clip, so a camera that stopped and started
  takes one `copy_pieces` call for each of its clips.
- L3 [agent, SW-11] A nest clip cannot be copied from at all, and a nest never counts as a
  camera (P3).

## Not wanted
- N1 [owner 2026-11-01, creator-jobs-8b.md (the preamble to SW-10..SW-16; SW-13)] ⌥1–⌥9 as keys
  for Switch Angle: bare 1–9 are to come with switching while playing (`switch-by-speaker.md` D2).
- N2 [agent, SW-3] A multicam clip or source kind holding the angles: a shot is an ordinary clip
  and an angle an ordinary track (the owner's line is `switch-by-speaker.md` N2).

## Open
- Intent: no record says how much picking by hand this menu is meant to carry. With no key (P5)
  and no view of the other cameras, every re-pick is a trip to a submenu on one selected shot.
  Best reading: it is an occasional repair after Switch by Speaker, and cutting a whole show by
  hand waits for the Angle Viewer and switching while playing (`switch-by-speaker.md` D2, D7).
  Is that right, or should hand-picking be quicker before then?
- Standing of the owner lines: the road map lists "no ⌥1–⌥9 (bare 1–9 come in SW9b); a re-pick
  does not keep a shot's own video settings" under "Minor (taken as recommended)", items accepted
  unless the owner objected. Spec §11 records each as "the owner, 2026-11-01", so the lines on
  the key, the shot's video settings and the ⌥ keys are tagged `owner`.
- X1 says nothing is dropped silently. The dropped transition of the "transition removed" line
  is told to a person only by the undo step's name, which shows in the Edit menu, and to an
  agent by `step` and `transitions_removed`. No record says whether that is notice enough, or
  whether the inspector's foot should say it too.
- For #893's fix, not decided: what an agent is answered. The menu can only reach the held-edge
  and clip-limit sentences, since it lists covering tracks only.
- Nobody was asked about the menu's nine (L1). It matches Switch by Speaker's nine cameras and
  the keys 1 to 9 to come; no record gives a reason.
- #844 (the owner, 2026-12-30) has five commands refuse a clip whose picture is switched off.
  Switch Angle is not among them and is right not to be: a shot with its picture off is
  re-picked and stays off (P13), and a camera with its picture off still covers (P4).
- No real recording has been through it. Every proof row (SW-16) uses generated files, SW-16
  records "no manual check". `docs/manual-checks.md` has rows that re-pick a shot since
  2026-12-31 (JOB-58, JOB-59), with no run recorded; JOB-51 plays a Switch by Speaker cut and
  stops there. The sample it would use (S-PC1) is "not
  yet" in `samples/README.md`.
- The lines tagged `inferred` (a locked camera track still offered, any kind of clip replaced,
  the clip limit on `copy_pieces`) are stated by the pages and agree with the code; no decision
  record says them.
- `mcp/tools-multicam` calls `switch_angle`'s `clip` "a clip on the program track"; any clip a
  track covers is taken (P12). The page's wording is narrower than the tool.
- `multicam/copy-pieces`, one of this entry's two pages, gives half its length to "Switch by
  Speaker from an agent", which is Switch by Speaker's (`switch-by-speaker.md`, Open).
- SW-3 reads as if the Angle Viewer exists, and the road map's drafts for it give `switch_angle`
  an `at` argument (SW9a) and add a `switch_angles` tool (SW9b, SW-96 in draft). None is built or
  recorded in spec §11; `multicam/set-up` is right that there is no viewer.
- SW1's mutant `link-kept` survived as equivalent (the copy's one-sided link is cleared by the
  edit's own finish), so no proof row would notice the line "no link to a detached sound"
  changing in `copy_pieces` alone.
