# The Export Queue

Covers: The Export Queue
Decision records: `designs/spec/11-decisions/deepening-4.md` (#326, #470), `deepening-5.md` (#395,
#531), `deepening-6.md` (#726), `deepening-8.md` (#734), `codec-export-2.md` (CX-18),
`graphics.md` (G-13, G-17), `graphics-2.md` (G-24), `creator-jobs-5.md` (CU-38), `tips.md`
(TIP-4), `assistant.md` (AI-16, amended by #326); `designs/adr/roadmap-02-ten-phases.md` (phase 7),
`app-file-history.md` ("Export queue"), `codec-export.md`. Spec §7.9l is the normative text for
the three tools and §9 for the menu item; #500 has no §11 entry, only its issue and spec §7.9l.
The owner's confirmation of 2026-12-30 is a comment on #326.

## Intent
A person queues an export and goes on editing: the job writes the same file Export… would, behind
the editor, and one window follows, cancels and reveals every job (`export/export-queue`). An
agent's `export` is the same kind of job: it answers an id at once and is asked after, so a long
export cannot outlive a client's timeout (#326). For someone who publishes video and wants the
tool to do the editing work, through the Assistant or an agent they connect (MAP.md, the owner,
2026-12-29), this is the door every agent's file comes out of. How the queue must feel to a person
at the window is not recorded; see Open.

## Promises
- P1 [inferred] Add to Queue, in the export sheet, is available whenever Export… is and asks for
  the file in the same save panel. The Export Queue window then opens with the job in it, and no
  progress sheet follows, so editing and playback go on while it writes.
- P2 [agent, rm2 ADR] Jobs run one at a time, in the order they were added; the only exception is
  the memory wait (P27).
- P3 [agent, spec §9] Window ▸ Export Queue opens the window at any time. It has no keyboard
  shortcut, is listed once in the Window menu, and does not remember where it was put.
- P4 [agent, app-file-history ADR] The list is not saved: it starts empty at every launch.
- P5 [inferred] Closing the window stops nothing. Its bottom line counts the jobs ("1 exporting ·
  2 waiting · 3 finished"), and an empty list says how a job gets there.
- P6 [inferred] A row shows the file's name and where the job is: `Waiting`, `Writing · 42 %` with
  a bar, `Measuring loudness… · 12 %`, `Stopping…`, then `Exported “name”.`, `Cancelled.`,
  `Cancelled before it started.` or the failure's own sentence.
- P7 [agent, #500] A running job reads `Preparing… · 0 %` from its start until its writer exists,
  while it waits for renders, masks and measurements; nothing is on disk yet. `export_status`
  answers `phase: "Preparing…"` for the same stretch.
- P8 [agent, G-24] A finished row counts, straight after `Exported “name”.` and ahead of the
  loudness figures, its stems, graphic warnings, cursor warnings (CU-38) and reverse warnings
  (#734), in that order, and its tooltip lists each warning.
- P9 [inferred] A row's tooltip gives the full path, the container, the size written and the frame
  rate, then the whole memory sentence while the job waits for memory, then the warnings.
- P10 [inferred] A row that has not ended offers Cancel; an exported one Show and Remove; any other
  ended row Remove. Remove takes the row out and leaves the file. Show reveals the file in the
  Finder, and beeps when it has been moved or deleted.
- P11 [inferred] Clear Finished removes every exported, cancelled and failed row, deletes no file
  and leaves the queue running. Cancel All stops the running job and every waiting one. Each is
  dimmed when it has nothing to act on.
- P12 [inferred] Cancel stops that job; a waiting one is cancelled before it starts. What a
  cancelled or failed job leaves at its path is `export.md` P27's rule.
- P13 [agent, #531] Two jobs may name one file. The earlier finished row reads `Overwritten by a
  later export to the same file.` and stops offering Show only when the later job succeeds; a
  later job that fails or is cancelled leaves the earlier file and its row as they were.
- P14 [agent, G-13] A job writes the timeline as it stood when it was queued, its graphics
  included. Edits, undos, a module saved meanwhile and closing the document do not change what it
  writes, so one version can be queued, cut further and queued again.
- P15 [owner asked 2026-12-22, #726] A queued export keeps the files it was queued with.
- P16 [agent, #726] While a job waits or runs, nothing Frame Job does deletes a file it reads:
  closing its document (a never-saved one included), a relink and a fresh reversed copy take
  nothing from it. A saved package renamed or moved while its project is open takes its jobs with
  it, and a Save As leaves the first package, and so its jobs, alone.
- P17 [measured, #726] A running job that still reads from a moved package starts again from the
  new place, so its progress can fall back to 0: left running, it wrote a slate and read
  "Exported". One that has begun writing and needs nothing more from the package goes on.
- P18 [agent, #726] A job fails sooner than write a gap when a file it plays in its range has
  gone: "“AV.mov” is no longer where it was when this export was asked for, so nothing was
  written. Export it again from the project." A file already missing when the job was queued
  draws its slate, and a file only a silenced track plays is not asked for.
- P19 [inferred] Quitting while a queued job runs or waits asks, after any unsaved documents: "An
  export is still being written.", naming the running file and how many more wait. Quit Anyway
  cancels the queue, removes the partly written file and quits; Cancel keeps both. (An Export…
  sheet refuses the quit instead: `export.md` P33.)
- P20 [owner 2026-10-22, #326] An agent's `export` goes through the Export Queue.
- P37 [owner 2026-12-30, #326] An agent's `export` never puts up a progress sheet ("Confirm").
- P38 [agent, #326] It is queued exactly as Add to Queue queues a person's.
- P21 [owner 2026-10-22, #326] `export_status` answers at once; it never waits for the job.
- P22 [agent, #326] `export` answers `{export_id, path, status}` and nothing else, with `status`
  `running` or `queued`. The job is a row like a person's and waits behind theirs; the window is
  not opened for it; the call pauses playback in that project's window; and the quit question
  (P19) covers it.
- P23 [agent, #326] Everything `export` can refuse comes back from the call itself, before
  anything is queued and with no `export_id`: the arguments, the settings, a folder that does not
  exist, a graphic that does not compile, and the rules of `export.md` P3 and P11. What goes
  wrong later is `export_status`'s `failed`, with the row's sentence as `reason`.
- P24 [agent, #326] `export_status {export_id}` always answers `export_id`, `status` (`queued`,
  `running`, `done`, `failed`, `cancelled`), `path` and `elapsed`, the seconds from the `export`
  call to now or to the finish. `running` adds `progress` (0 to 1) and `phase` when there is one;
  `failed` and `cancelled` add `reason`; `done` adds what the file holds.
- P25 [agent, #395] `done` also carries `message`, the row's own sentence, with its warning counts
  and loudness figures.
- P26 [agent, #326] `cancel_export {export_id}` is the row's Cancel and answers as `export_status`
  would then: a queued job reads `cancelled` at once, a running one may still read `running` until
  writing has stopped, and a finished one is left alone with its file.
- P27 [agent, CX-18] AV1 and VP9 exports running in Frame Job, the queue's job and every Export…
  sheet's, may hold a quarter of the Mac's memory between them (X12). A queued AV1 or VP9 job
  starts only when it fits there with what is running, and always when nothing else is.
- P28 [agent, CX-18] A held job says why in its row, at the end of its tooltip and in
  `export_status`'s `waiting`: "Waiting for memory: AV1 and VP9 exports running now hold about X
  GB of the Y GB this Mac allows them, and this one needs about Z GB." A later job that fits runs
  first, and a job in a format the Mac encodes itself always does.
- P29 [agent, CX-18] An Export… sheet is counted and never held: it writes at once, so sheets can
  take Frame Job past the quarter.
- P30 [measured, CX-18] A job is costed at its measured peak for its format, speed and bit depth,
  scaled by its pixels: about 1.2–2.4 GB for AV1 at 1080p and 4.4–8.1 GB at 4K, 0.4–0.5 and
  1.1–1.6 GB for VP9, 0.7 and 2.2 GB for VP9 with Alpha. A row never measured costs the whole
  quarter, so it runs alone.
- P31 [agent, CX-18] `queued` and `running` add `estimated_seconds`, the export sheet's estimate
  of the whole write, on `av1`, `av1_webm`, `vp9_webm` and `vp9_alpha_webm` only. A queue row
  shows no estimate.
- P32 [agent, #326] An `export_id` is known until Frame Job quits and outlives the row's Remove
  and Clear Finished. Only ids `export` returned are known; any other number is refused by name:
  "No export this launch has export_id 7 — ids come from export and last until Frame Job quits."
- P33 [inferred] `export`'s `path` must be in a folder that exists; Frame Job never makes one. A
  leading `~` is expanded, the file always ends in the preset's extension (added, or put in place
  of another media extension), and the `path` answered is the file that will be written.
- P34 [inferred] `export` takes `project`, the path of an open project, and writes the frontmost
  one without it. An id belongs to the launch, not to a project, so `export_status` and
  `cancel_export` take no `project`.
- P35 [owner 2026-11-14, TIP-4] An agent's `export` that completes counts toward the contribution
  reminder, as a person's export does.
- P36 [agent, TIP-4] A queued job is counted when it completes, never on a cancel, a failure or a
  refused call, and the Contribute window it may bring makes no tool call wait.

## Accepted limits
- L1 [agent, #326] An agent that never asks never learns how its export ended (the Assistant's
  side is `assistant.md` L14 and P41).
- L2 [agent, #326] A job a person queued from the sheet has no id, so an agent can follow and stop
  only the jobs it started (X3).
- L3 [agent, G-17] A job whose read never returns never completes, and every job behind it waits
  (`export.md` L1 has the cause, and #714 the one case being cured at import).
- L4 [agent, CX-18] A job's memory cost is a peak measured on one Mac and one picture, not a
  bound: a heavier timeline can use more.
- L5 [agent, #726] A package moved after its project was closed fails its jobs by P18. A project
  closed between an agent's `export` call and the job reaching the queue can fail it the same way.
- L6 [agent, #726] A Remove Background clip relinked while its job waits has its masks made again,
  and an edit during that write can take them away. A job that starts at once after a relink can
  still read the old file's measured level.
- L7 [agent, #726] A job from a never-saved duplicate leaves its 48 kHz sound copies in the
  temporary folder for macOS to clear.

## Not wanted
- N1 [agent, CX-18] Running several queue jobs at once up to the memory limit: the limit is a hold
  on one waiting job, not a pool size, and the queue stays one job at a time.

## Open
- Intent: how the queue must feel to a person is in no record. Best reading: queue it, forget it,
  and find either the finished file or a row that says in a sentence why there is none. Is that
  right?
- The owner's part of #326 (P20, P21) is attributed only in the issue's closing comment of
  2026-10-22 ("These were the owner's choices: queue-backed, and an immediate status"); the §11
  entry names no decider.
- Not in a repo document: the session note of 2026-10-22 quotes the owner on #326, "an export
  request should return an id, and the agent should have to poll for status updates", and says the
  owner also accepted `cancel_export` and did not want it over-architected. The id, the poll and
  `cancel_export` are tagged agent here.
- The rule that everything a person can do an agent can do (X3) has gaps here that no record
  calls decided: no tool lists the queue, removes a row, clears the finished ones, cancels all or
  reveals a file, and L2 keeps a person's jobs out of an agent's reach.
- No record holds the window's buttons, the row's words other than those cited, the quit
  question's wording, or why the list is not kept from one launch to the next;
  `export/export-queue` states them.
- Where the rows sit in the window is in no record or page (#692: they are drawn at the foot of
  the list, with the space above empty).
- `mcp/export` says a `done` answer reports `width` and `height` on audio presets "where they mean
  nothing", and that `export` has no frame rate; no record says either was decided
  (`export.md`'s Open has the frame rate).
- `export/export-queue` gives the memory figures in "GB" and CX-18 records them in GiB (1.32 to
  2.43 GiB for AV1 at 1080p); the page's numbers are the GiB values.
- Stale records: `roadmap-02-ten-phases` and `milestones-record` say the queue has no agent
  mirror, and G-33 that no tool adds a job (#326 replaced both); `app-file-history` says a failed
  job's file is kept (#531: it is removed); `roadmap-02-ten-phases` says two exports at once
  deadlock, while CX-18 and the page have an Export… sheet writing beside the queue's job.
