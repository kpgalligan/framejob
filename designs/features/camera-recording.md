# Camera recording

Covers: Camera recording
Decision records: `designs/spec/11-decisions/camera-recording.md` (CAM-1..CAM-6),
`camera-recording-2.md` (CAM-7..CAM-11), `creator-jobs-10b.md` (CO-80..CO-83, and CO8's opening
paragraph for the owner's answer on the default layout), `creator-jobs-6.md` (CU-62, where the
Camera permission falls in a press); `designs/adr/camera-recording.md` ("the ADR" below); issue
#745 (the owner's answer of 2026-12-30, for what it leaves open here)

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) records a piece
to camera, or themselves as a talking head over a screencast, without leaving the project they
are cutting. The owner asked for it on 2026-10-26, reversing an earlier non-goal: "We should add
the option to record a feed from a camera" (the ADR, Context). The owner's four answers (CAM-1)
fix its shape: it is not a second recorder but one more thing the one recorder panel records,
with the same countdown and the same landing, and each capture is its own file on its own track.
The pages name the two jobs: "a piece to camera with no screen in it" (`recording/record-a-camera`)
and "a talking head over a screencast" (`recording/camera-beside-the-screen`). How good the
lining-up must be and how it must feel are in no record; see Open.

## Promises
*What is recorded*
- P1 [owner 2026-10-26, CAM-1] Frame Job records a camera on its own, or at the same time as a
  screen recording.
- P2 [owner 2026-10-26, CAM-1] Each capture lands as its own file on its own track.
- P3 [owner 2026-10-26, CAM-1] The door is the one recorder panel (File ▸ New Recording…, ⌥⌘N): a
  Camera source, and a camera row when the screen is recorded, with the one countdown, the one
  menu-bar item with Pause and Stop, and the same landing into the project.
- P4 [owner 2026-10-26, CAM-1] Built-in cameras, USB cameras and an iPhone used as a Continuity
  Camera can be recorded.
- P5 [owner 2026-10-26, CAM-1] The panel shows a live preview of the chosen camera.
- P6 [owner 2026-10-26, CAM-1] A person can choose a resolution and frame rate from the camera's
  own formats; otherwise the camera's best format is used.
- P7 [owner 2026-10-26, CAM-1] The chosen microphone, which can be the camera's own, is its own
  audio file on its own track, lined up to the picture.
- P8 [agent, CAM-1] Everything else the Screen recording brief promises holds for a camera unless
  a line here says otherwise: the folder and what undo leaves on disk (`screen-recording.md` P14,
  P33, P54 to P56), the microphone as a second file (P20, P21), pauses as stretches (P29, P30),
  where a picture lands (P32, P34 to P37), and the tool (P10, P47, P48, P50, P51).

*The panel's camera rows*
- P9 [agent, CAM-5] Source lists Camera between Window… and Microphone Only. With it chosen,
  System Audio, Show Clicks, Size, Include Frame Job windows and Rate grey out with their values
  kept; Microphone and Record Into stay live.
- P10 [agent, CAM-11] "Record the camera too" is off until ticked and remembered between launches.
  It is live only with a display or Window… as the source; Camera and Microphone Only grey it out
  with its value kept. With it ticked the screen's rows stay live and describe the screen.
- P11 [agent, CAM-11] Camera, Format and the preview are live when a camera is wanted (Source
  Camera, or the box ticked beside a display or a window) and nothing is being recorded; otherwise
  Camera and Format are greyed and the preview's row is not shown.
- P12 [agent, CAM-5] Camera lists each connected camera by name, or one row, None connected. It
  starts on the camera used last when that is connected, else the Mac's preferred camera, else the
  first built-in one, else the first connected. A Continuity Camera has "(Continuity Camera)"
  after its name (CAM-6).
- P13 [agent, CAM-6] Format lists Best first, naming what it will pick ("Best (1760×1328 at 30
  fps)"), then one row per size at its highest rate ("1920×1080 at 30 fps"): wider than tall
  first, then square, then taller than wide, each largest first. It starts on the format used
  last when the chosen camera has it, else Best; one format is remembered for every camera.
- P14 [agent, CAM-3] Best is the largest format wider than tall that reaches 30 fps, at that
  format's highest rate; a tie goes to the higher rate, then to the one the camera lists first.
  With none wider than tall, every shape is looked at the same way; with none at all, the format
  the camera is already set to.
- P15 [agent, CAM-6] With Source Camera the note under Size names the format: "1760×1328 at 30
  fps — the camera's best format", "1920×1080 at 30 fps — the chosen format", or "no camera
  connected".
- P16 [agent, CAM-8] While the panel is up the Camera, Format and Microphone lists follow what is
  plugged in or taken away. A camera taken away falls back to the default camera or None
  connected; one that comes back is chosen again with its format. Plugging changes nothing the
  panel remembers, and a change made during a countdown or a recording shows when it is over.

*The preview*
- P17 [agent, CAM-7] The preview sits under Format, shows the whole picture of the chosen camera
  at the chosen format, and is not mirrored: what is seen is what lands. It stays live through the
  countdown and the recording.
- P18 [agent, CAM-7] Showing the panel never asks for the Camera permission. Without it the
  preview reads "The preview shows once Frame Job may use the camera."; with no camera, "No camera
  is connected."; while an agent records a camera, "The camera is recording."
- P19 [agent, CAM-7] A camera that could not start shows its reason in the preview and is not
  tried again until the person leaves the camera and comes back to it, or reopens the panel.
- P20 [agent, CAM-7] Once Frame Job has the permission, the camera runs, its light on, for as long
  as the panel shows a camera is wanted, and is let go when another source is chosen, the box is
  unticked or the panel closes.

*Starting*
- P21 [agent, CAM-5] With Source Camera, a press of Record checks, in order: a camera ("No camera
  is connected."), the Camera permission, the Microphone permission when one is chosen, then the
  countdown. Screen Recording is neither read nor asked for.
- P22 [agent, CAM-5] The first press without the Camera permission shows macOS's prompt; after a
  denial a press opens System Settings at the Camera pane and the note says so. A prompt that is
  not allowed stops the press there: no Microphone prompt and no countdown.
- P23 [agent, CAM-11] With "Record the camera too" ticked the order is: a window when Window… has
  none picked, a camera, Screen Recording, Input Monitoring when Record shortcuts is ticked
  (CU-62), Camera, Microphone, the countdown. With the box off the Camera permission is never read.
- P24 [measured, CAM-3] A recording begins only once the camera runs steadily at its format's
  rate, waiting at most 1 s: a camera started cold kept 97.5 % of its first stretch's frames,
  against 99.9 % once warm. At the panel the wait is spent inside the countdown.
- P25 [agent, CAM-3] A camera that has not settled within the second never fails the start. The
  recording begins anyway and the note names the rate: "The camera ran at 24.3 fps, not its 30,
  in the 1 s it was given to settle; the recording began anyway."

*While it records*
- P26 [agent, CAM-5] While a camera alone records, the panel stays up, because nothing on screen
  is filmed: the rows lock, the meter stays live, the footnote shows ● or ❚❚ with the time, and
  Record reads Stop with Pause or Resume beside it. Close leaves the recording running under the
  menu-bar item.
- P27 [agent, CAM-11] A camera beside the screen is a screen recording: the panel leaves the
  screen and the menu-bar item holds the controls (`screen-recording.md` P22), and the camera is
  paused and resumed with the screen, one camera file for each stretch (CAM-9).
- P28 [agent, CAM-3] A camera alone that stops on its own, unplugged for one, ends the recording.
  What it wrote lands, and the note gives the camera's reason, then "What was captured was added."
- P29 [agent, CAM-9] Beside the screen, a camera that stops never ends or fails the recording: the
  screen carries on, what the camera wrote lands, later stretches have no camera, and the note
  gives the reason. Only a camera that fails while the recording is starting stops it from starting.
- P30 [agent, CAM-3] A microphone that stops on its own does not end a camera recording. The
  picture keeps recording, the note says so, and the microphone is started again at the next
  resume.
- P31 [inferred] In a camera recording, a microphone that stopped on its own is not added to the
  project even when its file is whole; the file stays on disk and the note names it.

*The files*
- P32 [agent, CAM-3] A camera alone is `Camera Recording <date> at <time>.mov`; beside the screen
  each stretch's camera is its screen movie's name with ` (Camera)` added (CAM-9). The movie is
  HEVC where the Mac can write it at that size, else H.264, and holds no sound.
- P33 [agent, CAM-3] A stretch in which the camera delivered no frame is dropped. A recording in
  which it delivered none at all fails: "The camera delivered no frame."

*Landing a camera alone*
- P34 [agent, CAM-3] In an open project the movie lands as a screen recording's picture does
  (`screen-recording.md` P32). As a new project, the canvas is the movie's size at the format's
  frame rate, rounded to a whole number.
- P35 [agent, CAM-3] The microphone's clip is placed by the gap measured between the camera's
  first frame and the microphone's start, on the Microphone track (`screen-recording.md` P20).

*Landing a camera beside the screen*
- P36 [owner 2026-10-26, CAM-1] With a screen recording the camera goes on a track above the
  screen, placed as a corner picture-in-picture that can be moved.
- P37 [agent, CAM-10] That track is one new track named Camera, in front of everything, added in
  the same undo step as the screen and the microphone: Add Recording in an open project; in a new
  project Add Camera, Add Camera and Microphone, or Add Recording Segments for a paused recording.
- P38 [measured, CAM-10] Each camera clip is placed against its own stretch's screen clip by the
  gap measured between their starts. Every gap measured had the camera starting first, so the
  clip's first frames are trimmed: a camera clip never starts before its screen clip and never
  overlaps the camera clip before it.
- P39 [agent, CAM-10] A camera file that would keep less than a frame after that trim lands in the
  Media tab with no clip, and the note says so. If no camera clip can be placed, no Camera track
  is added.
- P40 [agent, CAM-10] When a stretch is left out because its screen movie will not read, its
  camera file stays on disk, named in the note, and is never added.
- P41 [owner 2026-11-01, CO-82] The panel's Layout starts on Corner.
- P42 [agent, CAM-10] Corner is the bottom-right corner: the camera fitted in a box a quarter of
  the canvas wide and a third tall, inside the 90 % guide of View ▸ Safe Areas.
- P43 [agent, CO-82] Layout offers Corner, Rounded Corner, Circle, Side by Side and Camera Full,
  and under it "Remove the camera's background when it lands", off until ticked. Both are live
  only with "Record the camera too" ticked, are greyed with their values kept otherwise, and are
  remembered between launches. `camera-layouts.md` P2 to P5 hold what each layout does.
- P44 [agent, CO-80] The layout is one layout switch at each camera clip's first frame, the kind
  Clip ▸ Camera Layout makes, reaching to the later end of that stretch's screen or camera clip.
  So the screen keeps its full picture until the camera arrives, a clip already in the project
  never moves, and a later stretch's screen with no camera of its own stays full.
- P45 [agent, CO-80] When a stretch's screen clip is missing, or is not playing where its camera
  starts, that camera goes in the bottom-right corner whatever the layout, and the landing never
  fails for it. Any crop a layout makes at landing centres on the picture, not on the person.
- P46 [agent, CO-81] The background box runs Remove Background on the camera's clips as its own
  undo step, "Remove Background", right after the landing and before the other when-it-lands
  steps (`screen-recording.md` P41), so undo takes it off and keeps the recording. With no camera
  clip landed the panel says nothing.
- P47 [agent, CAM-10] A landed camera clip is an ordinary clip (X4): it can be moved, given
  another layout or cut like any other. `camera-layouts.md` P30 holds how a drag moves it.

*An agent*
- P48 [agent, CAM-4] `record_screen` records a camera alone with `source: "camera"`. `camera` is a
  camera's id or its name in any case; left out, it is the default camera of P12's last three
  steps. `microphone: true` records the default microphone; choosing one is the panel's.
- P49 [agent, CAM-6] `camera_format` is `1920x1080@30`, `1920x1080` for that size's highest rate,
  or `best`, in any case; left out or blank it is `best`.
- P50 [agent, CAM-4] A camera that is not there is refused with every connected camera named, or
  "No camera is connected."; a format the camera lacks, "The camera <name> has no format <wanted>.
  Its formats are best, …" (CAM-6). Both come before the Camera permission is read.
- P51 [agent, CAM-4] With `source: "camera"` the screen's arguments are refused together, by name:
  "With source camera, <a, b> cannot be given — a camera recording records the camera alone, at
  the camera's own format."
- P52 [agent, CAM-10] With `source: "screen"`, `camera` records that camera beside the screen, as
  the panel's box does. `camera_format`, `camera_layout` and `camera_cutout` each need `camera`
  ("With source screen, camera_format needs camera — name the camera to record beside the
  screen."), and all four are refused with a voice-over (CO-83).
- P53 [agent, CO-83] An agent's `camera_layout` is `corner_square` and its `camera_cutout` false
  unless given, whatever the panel remembers. Each needs `place: true` and says so when refused.
  With `place: false` the camera files land in the Media tab with no clip and no Camera track.
- P54 [agent, CAM-4] An agent's `seconds` count from the camera's first recorded frame, so the
  wait of P24, which a tool call always pays, is not in them.
- P55 [agent, CAM-4] The answer's `camera` holds the camera's `name`, `id` and `format`, with
  `problem` when it stopped on its own and `note` when it had not settled; each stretch carries
  its own camera file, length and offset (CAM-10). A camera alone that stopped answers
  `stopped_by: "system_stopped"`.
- P56 [agent, CO-81] With `camera_cutout: true` the answer lists the clips cut out, or says "No
  camera clip landed on the timeline, so Remove Background did not run."

## Accepted limits
- L1 [agent, CAM-6] A camera records at a format's highest frame rate; a lower rate inside a
  format's range is not offered. A camera that lists a rate as a format of its own, as an iPhone
  does with 30 and 60, shows both.
- L2 [agent, CO-80] The panel offers no other corner, no size or inset for the corner picture,
  and no Stacked or Screen Only; Clip ▸ Camera Layout ▸ and a drag change it after the landing.
- L3 [measured, the ADR] How far the camera's start is from the screen's varies from run to run:
  32 to 179 ms ahead in the probe's runs, 161.5 and 170.4 ms in two runs of the tool. The clip is
  placed by each run's own figure; whether a talking head then looks lined up is a person's check
  (REC-18).
- L4 [measured, the ADR] The microphone's placement against a camera's picture rests on one of two
  ways of timing the starts, which differ by about 63 ms; only a person's clap says which is true
  (REC-12).
- L5 [agent, CAM-7] An agent's camera recording never uses the camera the panel has warmed up, so
  it pays the wait itself (about 0.77 s measured), and an open panel's preview reads "The camera
  is recording." until it ends.
- L6 [measured, CAM-9] When a stretch's screen start cannot be read from the picture, as on a
  still screen, its camera is placed by a coarser reading, which was up to 21 ms out when
  measured. The note says so only when a resume was the cause.
- L7 [agent, the ADR] A virtual camera was measured only with its own application running, and no
  measurement was recorded from an iPhone; pairing one is a person's check (REC-16).
- L8 [agent, CO-80] The layout's one-frame switch at a screen clip's first frame can cost an Auto
  Zoom visit that starts there; `auto-zoom.md` holds the line.

## Not wanted
- N1 [agent, CAM-11] An "Off" row in the Camera list in place of the "Record the camera too" box:
  it would change what the remembered camera means for Source Camera and for plugging in.
- N2 [agent, CAM-1] A separate tool for recording a camera: a new source is an argument of
  `record_screen`, as the voice-over is.
- N3 [agent, CAM-7] A mirrored preview: what is seen should be what lands.
- N4 [agent, the ADR] Landing the camera file of a stretch whose screen movie was left out:
  recorded as a decided limit; only that stretch's microphone takes its slot (P40).

## Open
- Intent: no record holds the owner's words on how a camera recording must feel or how closely
  the camera, the screen and the voice must line up. Best reading: one tick or one Source row,
  and a talking head lands already placed and in step, with nothing to line up by hand. Is that
  right?
- The owner asked for "a choice of resolution and frame rate from the camera's formats" (P6).
  What was built offers each size at its highest rate only (L1), and the ADR lists that as a
  decided limit with no word that the owner was asked. Is a lower rate, 30 on a format that can
  do 60, wanted?
- The owner's answer on #745 (2026-12-30) is that a microphone which stops on its own, with its
  file whole, lands shortened with a note; the issue and the line that holds it
  (`screen-recording.md` P58) speak of a screen recording. A camera recording leaves that file
  out today (the P31 line, which only `recording/when-a-recording-stops` states). Does the
  answer cover a camera recording too?
- The corner's numbers (a quarter wide, a third tall, the 90 % guide; the P42 line) were left to
  the phase by the owner's first answer ("the corner, the scale and the inset are CR3's to
  decide"), and no record says the owner saw what was chosen. `camera-layouts.md` asks the same of
  every layout's fixed sizes.
- The ADR's limit "the corner is fixed" predates CO-80: the panel now offers five layouts, and
  what remains fixed is the L2 line.
- The Source row Camera is forgotten at quit while "Record the camera too" is remembered between
  launches (CAM-5, CAM-11). No record says why they differ beyond following Microphone Only.
- An agent cannot choose which microphone is recorded (the P48 line), with a camera or with the
  screen; under X3 that is a gap in the tool. Is it wanted?
- `recording/system-audio-and-microphone` says of a screen or camera recording that the stopped
  stretch's microphone file "isn't added"; `recording/when-a-recording-stops` says a screen
  recording adds it when it reads and a camera recording never does.
- REC-12 to REC-18 in `docs/manual-checks.md` (the clap, the Camera prompt from the app itself,
  the preview's look, an iPhone, plugging in, a talking head lined up): no record says a person
  has run them.
