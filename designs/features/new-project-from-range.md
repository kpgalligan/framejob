# New Project from Range

Covers: New Project from Range
Decision records: `designs/spec/11-decisions/creator-jobs.md` (CJ-50), `creator-jobs-4.md` (CJ-51,
CJ-52 and the owner's answer above them), `creator-jobs-3.md` (CO-4, which amends CJ-51),
`creator-jobs-8b.md` (CO-92), `creator-jobs-13.md` (#459), `deepening-6.md` (#743 (e), (f)),
`deepening.md` (#40), `assistant.md` (AI-7 as CJ-52 amends it, AI-21); spec §5.6 (a derived
package), §7.9e, §9.
No ADR: road map "creator-jobs" (`designs/creator-jobs.md`, CJ5a and CJ5b) is still open. Issue
#893 holds the owner's answer of 2026-12-31 on the sentences a person reads.

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for", the owner,
2026-12-29) has a long edit and wants one stretch of it as a project of its own, such as a short
from a full episode, with the long edit left as it is (`projects/new-project-from-range`). It must
open at once and ready to work in: nothing is asked, and nothing already measured is measured
again. It began as the first two phases of the Find Clips bet and was made a shared phase because
Make Vertical Version's copy opens through the same door (`designs/creator-jobs.md`, CJ5a); Find
Clips, whose shorts were designed on it, is not built. What the owner wants it for is not
recorded; see Open.

## Promises

*The command*
- P1 [agent, CJ-52] File ▸ New Project from Range… opens the top-level timeline's In–Out range as
  a new project in its own window, straight away. It asks nothing and has no key.
- P2 [agent, CJ-52] The item is offered only with an In–Out range set, no nest open and no sheet
  on the window.
- P3 [agent, CJ-50] The new project holds exactly the range, from the In frame up to but not
  including the Out frame, moved to start at 0, with both ends on the frame grid.
- P4 [owner 2026-11-01, CJ-52] The new project opens with the range as its first state: no undo
  step leads back to the whole timeline.
- P5 [agent, CJ-52] It opens untitled with unsaved changes, named "<source name> (range)" until it
  is saved.
- P6 [inferred] Closing it unsaved asks whether to save (`projects/new-project-from-range`).
- P7 [agent, CJ-51] The project it was made from never changes and gains no undo step. Its twist
  on X2: this command makes no undo step in either project.
- P8 [measured, road map "creator-jobs" CJ5b D2] The new project plays what the range played: its
  export matched the source's export of the range frame for frame (90 frames) and sample for
  sample (144,000 samples), away from 0.1 s at each end.

*What is kept*
- P9 [agent, CJ-50] A clip an edge falls inside is cut there as Split cuts it, on every track. A
  speed ramp, a timed caption page and a linked pair follow Split's own rules, so a linked pair
  stays linked.
- P10 [agent, CJ-50] Locked tracks are cut too, and stay locked in the new project. Its twist on
  X14: the project the tracks are locked in is never edited.
- P11 [agent, CJ-50] Clips wholly inside the range are kept and everything outside it goes. Every
  track stays, empty or not, with its settings, and the canvas is unchanged.
- P12 [agent, CJ-50] A transition an edge falls inside becomes a hard start or end: the piece
  beyond the edge is dropped, and at In the incoming piece starts with no transition. The edges
  stay where they were asked. Its twist on X1: only a transition under an edge is settled this
  way (P26 refuses the rest).
- P13 [agent, CJ-50] A dropped piece's linked partner stays, unlinked, unless its own track's
  transition drops it too.
- P14 [agent, CJ-50] New Project from Range keeps the markers inside the range, counted from the
  new project's start, and drops the rest. A marker exactly on the Out frame is not kept.
- P15 [agent, CJ-50] Media no kept clip plays is left out, unless a kept clip's look or a kept
  file's colour setting uses it as a LUT. A nest no kept clip reaches is left out too.
- P16 [agent, CO-92] A file that a kept clip's Hide While Silent follows is kept.

*What comes with it*
- P17 [agent, CJ-51] Media files are never copied: the new project points at the same files as
  the source (X8).
- P18 [agent, CJ-51] For each kept file it brings what the source had already made: filmstrips,
  waveforms, loudness, voice detection, the sound-matching features, transcripts read on this
  Mac, and every analysis, masks included (CO-4).
- P19 [measured, road map "creator-jobs" CJ5b D3, D9] Nothing is measured again when it opens: 58
  carried files were byte-identical to the source's and no pass had started 15 s later. Bringing
  40 files (458,492 bytes) took 11 ms.
- P20 [agent, CJ-51] New Project from Range brings along the backwards copies its kept clips play.
- P21 [agent, CJ-51] A cloud transcript comes along only once AssemblyAI has been told to delete
  its copy. One still owed that delete stays in the source project.
- P22 [agent, CJ-51] Speed ramp, isolated voice and voice effect renders do not come along; they
  are made again when needed.
- P23 [agent, CJ-51] The graphics the kept clips draw come along, with every font and picture of
  the project's graphics, used or not. A graphic's kept versions do not.
- P24 [agent, #459] A cache file that vanishes while it is being brought is skipped, and the new
  project makes it again. Any other failure stops the command ("cache/<path> could not be
  carried: <reason>"): the half-made project is closed, and a package the tool wrote is removed
  (CJ-51 (d)).

*When it is refused*
- P25 [agent, CJ-52] A range that cannot be kept beeps and shows its sentence at the foot of the
  inspector, and no project opens. The tool answers the same sentence as its error.
- P26 [agent, CJ-50] Refused, never repaired, in this order: a nest clip an edge falls inside
  ("Clip N is a nest across the range's edge; a nest clip has no in point, so a cut there would
  replay it from its start. Move the edge, or open the nest and unnest it."); a range holding no
  clip ("Nothing plays between F and T ticks."); and an edge that leaves a piece too short for a
  transition wholly inside the range ("Keeping F to T ticks would leave clips A and B overlapping
  by D ticks, more than half of the shorter piece (L ticks); move an edge further from their
  transition."), A and B being the clips the pieces were cut from.
- P27 [agent, CJ-50] A nest clip exactly at an edge, wholly inside or wholly outside is kept or
  dropped like any clip.
- P28 [agent, #743] From a never-saved project that holds its own footage it is refused:
  "“<name>” holds its own footage and has never been saved, so another project cannot use that
  footage yet. Save it first."
- P29 [inferred] With In and Out on the same frame the command beeps and makes nothing
  (`projects/new-project-from-range`).

*With an agent*
- P30 [agent, CJ-52] `new_project_from_range` does what the menu item does, taking `from` and `to`
  as times on the top-level timeline, so it needs no In–Out range. It answers the new project,
  `saved` when it was given a path, and `carried` with the files, bytes and seconds brought.
- P31 [agent, CJ-50] `from` and `to` are snapped to the frame grid and a negative time is taken as
  0. A `to` not after `from` is refused: "keep_range's to must be after its from (from F, to T
  ticks, on the frame grid)".
- P32 [agent, CJ-52] With a nest open it is refused: "new_project_from_range works on the
  top-level timeline: set_scope with no nest first."
- P33 [agent, CJ-52] With `path` the new project is saved there first, `.framejob` added when it
  is missing. It never replaces anything: "<path> already exists, so new_project_from_range did
  not write there: pass a new path."
- P34 [agent, #40] A `path` another open project holds is refused, naming that project and
  `close_project`.
- P35 [agent, CJ-52] The Assistant asks the person before a call that names `path` and runs one
  without it unasked (`assistant.md` P30 holds what the question says).
- P36 [inferred] The new project opens in front, so a later call that names no project reaches it
  (`mcp/tools-projects`).
- P37 [owner 2026-12-31, #893] A person's sentence names the clip and gives the time as the
  timeline shows it. (Accepted as recommended. Not yet built: today the sentences give clip
  numbers and times in ticks.)

## Accepted limits
- L1 [agent, CJ-51] Frame Job waits while the caches are brought. They are clones where the disk
  can clone, and plain copies, which take as long as their size, where it cannot.
- L2 [agent, CJ-51] What the source was still measuring when the command ran does not come along;
  the new project measures it itself.
- L3 [agent, #743] A new project made from a package that holds its own footage points into that
  package (`projects.md` L3 holds what happens when it moves).

## Open
- Intent: no record says what job the owner wants this for, or whether it should do more than cut.
  Best reading, from the page: lifting a short out of a long edit, then running Make Vertical
  Version in it. Is that the job, and is two commands for a vertical short what is wanted?
- Locked tracks: X14 says an edit never cuts anything on a locked track. This command cuts a
  locked track's clips in the new project (the line on locked tracks, CJ-50 (c)) because the
  source is not edited. The recommendation the owner accepted on 2026-12-31 for the lock (#880)
  noted that this should stay; it was not a line of the answer.
- The menu item's title ends in "…" although the command asks nothing; the page says "There's no
  sheet to fill in". No record gives a reason for the ellipsis.
- For #893's fix, not decided: what an agent is answered (ids and ticks are what its tools
  take), and how a clip with no name is named.
- Page against record: with In and Out on the same frame the page says only that the command
  beeps. By CJ-52 (a) every refusal or error also shows its sentence, which here would be the
  `keep_range` sentence of the `to`-not-after-`from` line, naming an op a person never meets. Not
  checked in the app, and the page's table of messages does not list it.
- `mcp/tools-projects` says "What's kept follows the sheet"; there is no sheet. One answer fits
  (the sentence goes): #902 holds the fix.
- Only the tool can save the new project somewhere first or take times with no In–Out range. X3
  calls that a gap in the UI; a person saves with File ▸ Save afterwards. Is more wanted?
- The export comparison left out 0.1 s at each end, and its fixture kept ducking, levellers and
  transitions away from the edges. What a duck or a leveller that reached across an edge sounds
  like in the new project has no line and no measurement.
- CJ-51 (b) says "SW-44 later adds every per-source cache key"; no SW-44 is in the decisions
  index, so whether every sound track's caches come along is unrecorded.
- The carry's time on a real two-camera, two-microphone project (sample S-PC1) is owed; the 11 ms
  is a small fixture's. `docs/manual-checks.md` covers the command since 2026-12-31 (JOB-3 to
  JOB-5), with no run recorded.
- #695 (the title bar says "· edited — Edited") was seen on a project this command opened; it is
  every edited window's, and `projects.md` holds it.
