# Make Vertical Version

Covers: Make Vertical Version
Decision records: `designs/spec/11-decisions/creator-jobs.md` (VR-1..VR-3), `creator-jobs-10b.md`
(VR-30..VR-37), `creator-jobs-11.md` (VR-39; VR-40 (f) and VR-45 (d), (e) for its captions),
`creator-jobs-11b.md` (VR-42, VR-44 for its graphics; VR-50..VR-52), `creator-jobs-12.md` (VR-53,
VR-54, VR-60..VR-62), `creator-jobs-13.md` (VR-64..VR-66, #459, #460), `deepening-5.md` (#527,
#536), `deepening-6.md` (#743), `deepening-7.md` (#746), `assistant.md` (AI-7 as VR-36 amends it);
issues #853 and #855 (the owner's answers of 2026-12-30).
No ADR: road map "creator-jobs" (`designs/creator-jobs.md`) is still open.

## Intent
Someone who publishes video and is not an editor (MAP.md, "Who Frame Job is for", the owner,
2026-12-29) has a finished landscape edit and wants a tall or square version of it for shorts,
reels or a square post, without framing each clip by hand. One command changes the canvas and
treats every clip by what it is, keeping the subject in shot (`framing/make-vertical-version`).
The owner took it into the product on 2026-11-01 with "Add all: 1-6" (`designs/creator-jobs.md`,
"The owner's answers"; it is bet 3 of the creator survey), and the road map builds it for shorts,
after talking heads and screen tutorials (CJ-2). What it makes is ordinary placement and actions a
person can change afterwards (VR-1), from analysis on the Mac with no key (VR-2). How good the
result must be before it is posted is not recorded; see Open.

## Promises

*The command and the copy*
- P1 [agent, VR-30] Make Vertical Version changes the canvas and re-frames the whole top-level
  timeline in one step. With Make a copy the result opens as a new untitled project carrying every
  media, cache and analysis, and the source does not change and gains no undo step; without it the
  step is applied to the project itself.
- P2 [owner 2026-11-01, VR-31] The copy opens with the step as its one undo step, so undoing
  there shows the landscape edit.
- P46 [agent, VR-31] That undo step is named "Make Vertical".
- P3 [agent, VR-31] The copy is named "<source> (9:16)", "(4:5)" or "(1:1)" until it is saved. A
  copy the step would not change is closed and nothing is made: "Make Vertical did not apply to
  the copy, so nothing was made."
- P4 [agent, VR-39] File ▸ Make Vertical Version… has no key and is offered when the project has a
  clip, no nest is open, no sheet is up and nothing is recording. It always covers the whole
  top-level timeline: a nest is one clip, and what is inside it is never re-framed (VR-33).
- P5 [agent, #743] A copy from a never-saved project that holds its own footage is refused:
  "“<name>” holds its own footage and has never been saved, so another project cannot use that
  footage yet. Save it first."

*Shapes and the sheet*
- P6 [owner 2026-11-01, VR-32] The shapes are 9:16, 4:5 and 1:1; 4:5 is there on the owner's
  answer.
- P7 [agent, VR-32] The new canvas keeps the old short side, rounded down to even, and its height
  follows from the shape: from 1920 × 1080, 1080 × 1920, 1080 × 1350 and 1080 × 1080. A shape the
  canvas already has is not in the sheet's list, and the tool refuses it ("the canvas is already
  W × H, so there is no <shape> version to make.").
- P8 [agent, VR-39] The sheet's rows are Shape (each titled by ratio and size), Follow, Zoom
  (100–400 %, whole numbers), Where Empty (Show Whole or Center, dimmed while Follow is Center),
  Make a copy, and the summary. Shape opens on the first shape offered, Zoom at 100 % and Make a
  copy ticked every time; none of the three is remembered.
- P9 [agent, VR-39] Follow and Where Empty are the same remembered choice as Follow Subject's
  (starting on Subject and Show Whole, VR-29), written at Make and never at Cancel. Speaker is
  remembered there too, and Follow Subject, which has no Speaker, reads it as Subject (VR-66).
- P10 [owner asked 2026-12-22, #746] A Zoom typed outside 100–400 is pulled back to the nearest
  end of the range when the field is left, and text that says no number cannot be left.

*What happens to each clip*
- P11 [agent, VR-33] Each top-level clip with a picture is judged on the old canvas, and the
  first class that fits decides: a blurred copy behind a clip, a background plate, a camera or
  screen of a camera layout (VR-53), a clip that fills the old frame, a graphic exactly the old
  canvas's size, everything else. A clip fills the frame when, at its first frame, it covers the
  canvas on one side to within 1 px and on the other is centred within 2 % or covers that too.
- P12 [agent, VR-34] A full-frame movie follows what Follow names, as Follow Subject frames it,
  around the moves and actions it already has. A still, picture or nest that fills the frame is
  centred. Everything else is kept as placed: moved by each side's ratio and scaled by the smaller
  of the two, as a canvas change that rescales clips does.
- P13 [agent, VR-34] A movie whose file is missing is kept as placed and listed (under Center it
  is centred like any other). A clip the framing refuses (on a matte track or cut by one, rotated,
  spinning) is kept as placed with the refusal's own sentence; when keeping is refused too, the
  whole step stops, naming the clip, and nothing is made.
- P14 [agent, VR-34] Where a followed clip shows its whole picture, a blurred copy of it goes
  behind it on a "Backgrounds" track at the back, with further tracks behind that where copies
  overlap in time. The track is removed when no copy needs it.
- P15 [agent, VR-34] A blurred copy already behind a clip is removed when that clip is framed, and
  otherwise re-filled to cover the new canvas. A background plate is re-filled.
- P16 [agent, VR-42] A top-level graphic exactly the old canvas's size is re-sized to the new
  canvas; `motion-graphics.md` (its P51 to P53 and P65) holds that rule and the one for a
  project's older copies of bundled templates.
- P17 [owner 2026-11-01, VR-40] Word caption tracks are paged again for the new canvas from the
  words their pages already hold, never from the transcript, so every typed correction is kept.
- P50 [owner 2026-12-30, #855] A locked caption track is left alone: its pages are not replaced,
  and the result says so (X14). (Not yet built.)
- P18 [agent, VR-40] A re-laid caption track keeps its name, its place in the stack and its hidden
  or locked state (until P50 is built a locked track's pages are replaced and the new track is
  locked again). One that cannot be re-laid (a matte track, a page with no word timings such as
  Subtitles, a style Frame Job does not make, more than one style, pages that would not fit) is
  kept as placed and named with its reason (`captions.md`, its P13).

*Screen recordings and camera layouts*
- P19 [agent, VR-51] A full-frame screen recording whose media has a cursor file follows the
  pointer, never faces, under every Follow but Center, and is never analysed. When its cursor file
  cannot be read it is shown whole on a blurred copy and listed: "its cursor file could not be
  read, so it is shown whole".
- P20 [owner 2026-11-01, VR-52] A clip that follows its cursor has its own auto zooms replaced
  and not composed with.
- P47 [agent, VR-52] The replacing takes all of the clip's own zooms and pans, Auto Zoom's among
  them, and the summary says so.
- P21 [agent, VR-50] The frame that follows a pointer moves only when the pointer strays more than
  20 % of the frame's width or 12 % of its height from the middle. It arrives on a click outside
  that area by the click's frame, and holds still during typing.
- P22 [owner 2026-11-01, VR-53] A camera and the screen behind it in a camera layout are re-laid,
  never following the cursor. Side by Side becomes Stacked on a tall canvas.
- P48 [agent, VR-53] A re-laid camera and screen are not re-framed: never followed, and given no
  blurred copy.
- P23 [agent, VR-53] Each layout switch is made again at its old time, length and curve. A Corner
  keeps its corner, Camera Full stays, a square canvas keeps Side by Side (4:5 counts as tall), and
  a zoom on the screen keeps showing the same part of the picture.
- P24 [agent, VR-53] A layout changed by hand (position, crop or corner radius by more than 1 px,
  scale or opacity by more than 0.001) is no longer one Frame Job made: the camera and its screen
  are kept as placed and listed, "its camera layout was edited by hand, so it is kept as placed".

*Follow Speaker*
- P25 [agent, VR-64] With Follow on Speaker, a full-frame movie with its file present and no cursor
  file, off the microphone tracks, that plays beside clips with sound on at least two of the two
  to four microphones, is framed on whoever is talking. Every other movie follows its faces.
- P26 [agent, VR-61] Each change of speaker is a cut, not a move, and each framing holds at least
  2 s. Two people talking at once are framed together when they fit, else the frame stays on one;
  while nobody talks the last speaker stays. Who talks when is read as Switch by Speaker reads it.
- P27 [owner 2026-11-01, VR-64] Faces are matched to microphones automatically, and the sheet has
  the person confirm them.
- P49 [agent, VR-66] The sheet has one Faces row per ticked microphone.
- P28 [agent, VR-66] The sheet presets a match only when it is sure (every microphone agrees with
  its face to at least 0.2; a face counts when it is in a quarter of the shot, four at most);
  otherwise each pop-up reads "Choose a face". Make needs two to four ticked microphones (the
  first four open ticked), a shot beside two of them, and for each a face of its own.
- P29 [agent, VR-66] When an analysis must run first, the sheet comes back after it on the same
  settings so the faces can be confirmed, and nothing is made until Make there.
- P30 [owner 2026-11-06, #527] A microphone with no speech under a shot counts as that person not
  talking there, so the frame stays on whoever else talks. A shot none of whose microphones has
  speech follows its faces, with the reason.
- P31 [agent, VR-64] A shot that cannot be framed by who is talking follows its faces and is
  listed: "it follows its faces, not who is talking, because …" and the reason. A microphone still
  being measured stops the command in Switch by Speaker's own sentence (#527).

*Analysis*
- P32 [agent, VR-2] Nothing is sent anywhere and no control waits on a key: faces, people and shot
  changes are found on the Mac.
- P33 [agent, VR-37] Analysis runs before anything is made, on the source project and into its
  cache, over the files that are present. The copy carries it, so making another shape from the
  landscape project needs none; Center analyses nothing.
- P34 [agent, VR-39] The summary says when files must be analysed first ("Finds the faces, people
  and shot changes in N files on this Mac first, then makes a W × H version."), and Make then
  shows the Analyzing sheet. Stop makes nothing: no project opens and this one does not change. A
  failed analysis makes nothing and names the file.
- P35 [owner 2026-12-30, #700] The Analyzing sheet shows only after about a second, so short work
  shows no sheet (accepted as recommended). (Not yet built.)
- P36 [agent, VR-39] If the project changes while the sheet is open or while the analysis runs,
  nothing is made, and the inspector's foot says which, ending "Choose Make Vertical Version
  again."

*The summary*
- P37 [agent, VR-35] The summary under the controls says what Make will do before anything does,
  and changes with the controls. It gives the new size, then each count that is not zero (followed,
  following the cursor, following the speaker, layouts re-laid, shown whole, kept, re-filled,
  removed, graphics, tracks added, actions re-eased or carrying a move, caption tracks re-laid).
- P38 [agent, VR-35] After the counts comes one line per layout switch made again, per clip that is
  not followed or only partly followed with its reason, and per caption track or graphic module
  left as it is (VR-54, VR-45 (e)).
- P39 [agent, VR-39] When the version cannot be made, the summary says why and Make stays dimmed.
  A project with no room for one more track is one case, since the step needs a track for the
  blurred copies (VR-34; `framing/make-vertical-version` gives the limit as 64, nests included).

*With an agent*
- P40 [agent, VR-36] `make_vertical_version` makes the same version and reads no remembered
  choice: `shape` is required, and the rest default to follow subject, zoom 1 (of 1 to 4), where
  empty shown whole, a copy, and captions re-laid. It is refused with a nest open, with `path` and
  no copy, and for a shape the canvas has; a bad argument is refused before any analysis is asked.
- P41 [agent, VR-36] The tool does two things the sheet cannot (X3 calls these gaps in the UI): it
  saves the copy to a `path`, and with `captions: false` it leaves caption tracks as placed
  (VR-45 (d)). The Assistant asks first only when the call names `path` (AI-7).
- P42 [agent, VR-37] The tool waits up to 60 s for analysis. Past that it answers `analyzing` with
  nothing made, and calling it again carries on; a project that changed while it read the analysis
  is refused with nothing made.
- P43 [agent, VR-64] Nobody confirms a match for an agent. `mics` names two to four clips, each
  standing for its track, and `mic_faces` may name the faces; without it a shot whose match is not
  sure follows its faces, and the answer says why.
- P44 [agent, VR-36] The answer gives every clip's treatment and reason, the clips that followed
  their cursor, each layout switch made again, each speaker shot's microphones and faces, the
  caption and graphic outcomes, and the summary.
- P45 [agent, #460] When saving the copy to `path` fails, the copy is closed, its package is
  removed and the save's own error is the answer.

## Accepted limits
- L1 [agent, VR-39] A 1080p source framed on 1080 × 1920 is enlarged ×1.78 and can look soft on a
  phone, and a Zoom above 100 % enlarges it further; the page says to shoot 4K. Whether ×1.78 is
  acceptable is JOB-33's to judge.
- L2 [agent, VR-53] A circle or panel crop is re-centred on the middle of the crop it had, so it
  can sit nearer the middle of the camera's picture than a switch made directly on the new canvas.
- L3 [agent, VR-53] A clip of other media that a layout switch only reached is not re-laid with
  the pair; it takes the other classes.
- L4 [agent, VR-66] The faces confirmed come from the longest shot and apply to every shot by
  number, counted left to right. A shot where people sit in another order frames the wrong person.
- L5 [agent, VR-62] The 0.2 agreement that makes a match sure is provisional: only a no-speech
  control was measured, and the real two-shot sample (S-PC3) is owed.
- L6 [inferred] A re-laid caption page is drawn fresh from its style, so a colour or position
  changed on a page by hand goes (`framing/vertical-what-changes`).
- L7 [owner 2026-12-30, #853] The sheet refuses when the project changed under it (P36), where X10
  has a sheet follow the edit. Accepted as a limit for now; only a new sheet is held to X10.

## Not wanted
- N1 [owner 2026-11-01, VR-31] A copy that opens with the vertical step as its first state, with
  no undo back to the landscape edit.
- N2 [owner 2026-11-01, VR-40] A vertical's captions made again from the cached transcript: the
  corrections typed on the pages would be lost.
- N3 [owner 2026-11-01, VR-52] A cursor follow composed with the clip's own 16:9 auto zooms: they
  are replaced.
- N4 [owner 2026-11-01, VR-53] A screen behind its camera in a layout following the cursor
  full-frame: the pair is re-laid.
- N5 [owner 2026-11-01, VR-44] A project's older template copies only listed in a vertical copy:
  they are updated there.
- N6 [owner 2026-11-01, VR-64] Always asking the person to choose each microphone's face: the
  match is automatic and the sheet confirms it.
- N7 [owner 2026-11-06, #527] Follow Speaker refused because one microphone is silent under a
  shot: that person is read as not talking there.

## Deferred
- D1 [owner 2026-11-01, VR-3] Linked versions: one cut holding a framing per shape, so a vertical
  version follows every later edit of the master (road map phases VR7a to VR9). It waits on the
  owner's vertical trial (VR-38, JOB-35), which may withdraw the yes, and on the road map reaching
  VR7a.
- D2 [owner asked 2026-12-29, #847] Paging again a caption track whose style is a graphic module,
  measured through the module. It waits on caption graphics being built again, whose design is to
  say how Make Vertical Version behaves on a styled caption.

## Open
- Intent: no record says how good a vertical version must be. Best reading: someone who posts
  shorts gets a version they would post as it is, and making it again after an edit of the master
  costs little. VR-38, the owner's verdict after the trial (JOB-35), was to settle this and is not
  recorded. Is that the bar?
- Not in a repo document: a session note of 2026-11-01 gives the owner's reason for the creator
  jobs, to do the jobs that send creators to other tools, on the Mac and with no credits.
- Locked tracks: the owner's answer (the line on #855) is for a locked caption track. No record
  says what the step does to any other clip on a locked track, and it was not checked.
- `framing/vertical-what-changes` says a clip with its video turned off is left alone; VR-33 names
  only sound-only and adjustment clips. The line has no record.
- Defaults nobody was asked about: Shape opening on 9:16, Make a copy ticked, this sheet's Zoom at
  100 % (the owner's "fill" answer was for Follow Subject, VR-29), the first four microphones
  ticked, the 2 s hold, the 2 % and 1 px of the fills-the-frame test.
- The sheet has no way to leave captions as placed or to save the copy somewhere; only the tool
  does (the two-things line under With an agent). X3 calls that a gap in the UI. Is it wanted?
- JOB-33, JOB-34, JOB-36, JOB-37 and JOB-39 (how a vertical reads on a phone) have no recorded
  run, and three wait on samples that do not exist yet (S-ST1, S-ST2, S-PC3).
- #839: `vr4_proof.py` R8 finds re-laid caption pages wider than the caption width (1284 px of
  928.8). Not looked into; if the re-lay is at fault, the pages-that-fit rule of VR-40 is broken.
