# Canvas settings

Covers: Canvas settings
Decision records: no series of its own. The rules are spec §4.2 (what the preview shows), §4.3
(the Document tab's Canvas, Frame Rate and Appearance groups), §5.1 (frame rates, the frames
timecode), §5.2 (`canvas`), §5.3 (Fit), §6a and §6c (`set_canvas`);
`designs/spec/11-decisions/deepening.md` (D2-1, D3-1, #22, D7-3), `deepening-5.md` (#532),
`deepening-8.md` (#774), `chrome-inspector-keys-2.md` (#495), `graphics.md` (G-7);
`designs/adr/roadmap-07-deepening.md` (the published size range, the rate change's walk) and
`remaining-closed.md` (#26). `canvas.output` and `canvas.blending` (HD-2, HD-13, HD-16) are HDR
projects'; G-33 (an odd size at export, the transparency note) is Export's and Transparent and
animated exports'; #849 (markers at a rate change) is Markers'.

## Intent
The canvas is the fixed frame every clip is composited into: every export starts from its size,
and its frame rate is the grid every edit lands on (`projects/canvas-size`,
`projects/frame-rate`; X9). A person sets it in the Document tab and an agent with `set_canvas`
(spec §4.3, §6c). MAP.md files it as foundation: behaviour every editor has, where the decisions
are rules more than choices. Who changes a canvas after starting, and what must survive the
change, are in no record; see Open.

## Promises
*The canvas and its one tool*
- P1 [agent, spec §6c] A project has one canvas: a size, a frame rate, a background colour, a
  timecode style and Fit new clips to canvas. `set_canvas` changes only what it names; a value
  the canvas already has changes nothing and makes no undo step. (Dynamic Range and Blending:
  `hdr-projects.md` P2 to P4, P37, P38. A call naming nothing: `agent-access.md` P36. A call
  with a `scope`: `nests.md` P43.)

*Size*
- P2 [agent, D3-1] `set_canvas` takes a width and a height from 16 to 16,384 pixels and publishes
  that range. A number outside it is an error naming it ("height must be 16…16384 px (got 8)."),
  nothing changes, and it is never pulled into range.
- P3 [inferred] A width or a height must be even. An odd one is refused by name, "canvas width
  must be even (h.264 encodes in macroblocks), not 1081", as an alert in the Document tab and an
  error from the tool, and the size stays as it was.
- P4 [agent, spec §4.3] The Document tab's Preset lists 1080p (1920 × 1080), 4K (3840 × 2160),
  720p (1280 × 720), Vertical (1080 × 1920), Square (1080 × 1080), 1440p (2560 × 1440) and
  Source Size, and reads Custom for any other size.
- P5 [inferred] Source Size is the size of the first media file that has a picture size, and
  beeps when none has; choosing Custom beeps and changes nothing. A typed Width or Height is
  rounded to a whole pixel and pulled to the nearest limit of P2's range. A project opened from
  an odd-sized movie keeps that size until a size is changed, and then both sides are checked.
- P6 [agent, spec §6c] A size change leaves every clip's scale and its offset in pixels from the
  canvas centre alone, unless the change rescales clips (`rescale_clips`, or Resize clips
  proportionally). Then each clip's x follows the width's ratio, its y the height's and its
  scale the smaller of the two, so a clip that fitted the old canvas fits the new one.
- P7 [inferred] A rescale moves each clip's own placement only: an action keeps its old target,
  clips inside a nest are untouched (`nests.md` N2) and a graphic keeps its size (G-7). Resize
  clips proportionally is a preference of this Mac, off to begin with, remembered across
  launches, not saved in the project and not an undo step; `set_canvas` never reads it, so
  leaving `rescale_clips` out means no rescale.

*Frame rate*
- P8 [agent, #495] The Rate popup offers 24, 23.976, 25, 30, 29.97, 50, 60 and Match First Clip.
  For a project rate it does not list, such as 48 or 59.94 fps from a file or an agent, it shows
  Custom, checked; choosing Custom beeps and changes nothing.
- P9 [inferred] Match First Clip takes, once, the rate of the earliest clip on the timeline whose
  file has video (a picture counts, at 30 fps) and beeps when there is none. `set_canvas` takes
  `fps` as any `[numerator, denominator]`, so an agent can set a rate the popup lacks; a 0 in
  either place is an error and the rate stays.
- P10 [agent, D7-3] A rate change moves every clip start and length, action span, motion and text
  timing, graphic In and Length and marker onto the new grid, in every nest too. A clip's length
  is held to the media it has left and to at least one frame, and an action stays inside its
  clip. Where a clip reads its source, sound fades and action end values do not change, and a
  change of size alone, or to the same rate, rewrites no time. (Two markers on one frame:
  `markers.md` P19. A ramp's Speed actions: `speed-ramps.md`, SR-19.)
- P11 [agent, spec §5.1] Footage at another rate is not retimed to fit: a clip plays in real time
  and each project frame shows the source's picture at that moment, so cameras at different
  rates share a timeline with nothing converted first.

*Background, timecode and new clips*
- P12 [inferred] The background may be partly or fully transparent. The Document summary's
  Background row then reads `Transparent`, or the colour with its opacity, and the swatch shows
  a checkerboard. `set_canvas` takes `background` as four numbers from 0 to 1; three numbers, or
  one out of range, is an error and nothing changes. (The note naming the formats that keep
  transparency: `transparent-and-animated-exports.md` P3.)
- P13 [agent, spec §4.3] Timecode is the project's own choice between Frames (`HH:MM:SS:FF`) and
  Milliseconds (`HH:MM:SS.mmm`), saved with it; `set_canvas` takes it as `timecode_frames`.
- P14 [agent, #532] Frames never drops frames. At 29.97 and 23.976 fps a second counts 30 or 24
  frames, so the count falls behind the clock (`export.md` L4). At any other fractional rate the
  seconds are real seconds: at 12.5 fps a second holds 13 frames and then 12, and 500 frames
  read `00:00:40:00`.
- P15 [owner asked 2026-12-28, #774] The Media tab and the sheets' readouts follow the project's
  Timecode. (Each readout's own line: `media-import.md` P24, `export.md` P38, `clip-speed.md`
  P15, `speed-ramps.md` P17, `remove-silences.md` P17, `remove-filler-words.md` P16.)
- P16 [agent, #774] Three readouts keep a form of their own whatever Timecode says: an audio-only
  export's length, in milliseconds; Switch by Speaker's reasons, in frames
  (`switch-by-speaker.md` P35); and the clock in Match Audio's list and in the note after a
  loudness measurement, in minutes and seconds.
- P17 [inferred] The count starts at zero and there is no start-timecode setting. Frame Job reads
  no file's source timecode and writes no timecode track; the only timecode in a file is the
  burn-in (`export.md` P20).
- P18 [agent, spec §5.3] With Fit new clips to canvas on, a new clip wider or taller than the
  canvas starts at Fit scale, scaled down until all of it shows; any other clip, and every clip
  with it off, starts at 100 %. Fit never scales a clip up, changing the setting leaves the clips
  already placed alone, and `add_clip` follows it as a drop does. (`shape-clips.md` P7; a picture
  background ignores it, `backgrounds.md` P9.)
- P19 [inferred] A project starts with an opaque black background, Timecode at Frames and Fit new
  clips to canvas on (spec §4.3 records the last). Reset on the Appearance header puts all three
  back in one undo step, and is offered only while one differs. (The size and rate a project
  starts at: `projects.md` P1, P2.)

*In the preview*
- P20 [agent, spec §4.2] The preview shows the composition at the playhead at the project's size,
  centred with a 24 pt margin, over the background colour, which shows wherever no clip covers
  the canvas. The line under the picture states the size and the rate (`1920 × 1080 · 30 fps`).
- P21 [inferred] A thin line marks the canvas's edge, a clip larger than the canvas is cut off at
  it, and a track higher in the timeline draws in front of the ones below. (Selecting and
  dragging on the picture: `picture-layout.md`. One canvas mode at a time:
  `spotlight-and-obscure.md` P13.)

## Accepted limits
- L1 [agent, #22] A clip never reads past its file, so its length is snapped down to the grid: a
  whole-file clip may end up to one frame before its file's last sample, and a rate change may
  shorten such a clip by a frame.
- L2 [agent, D7-3] A rate change is not checked against the overlap rule and is never refused for
  it. Each edge moves by less than a frame, so an overlap can grow by one frame at most.

## Not wanted
- N1 [agent, #22] Holding a file's last partial frame so its final sample always plays: it would
  put a sub-frame time in the project, and nothing sub-frame is stored.
- N2 [agent, D7-3] Putting an older project's off-grid times on the grid when it is opened: only
  a change of rate does that.

## Open
- Intent: who changes a canvas once a project is under way, and what they must be able to count
  on afterwards, are in no record. Best reading: someone who publishes one video in several
  shapes and at their camera's rate, who must never find a clip moved, cut or dropped without
  being told. Is that right?
- The even rule (P3) has no decision record: it is in the core's own notes and on
  `projects/canvas-size`. `export.md` P6 (the owner, G-33) has an odd size written one pixel
  smaller and never refused, and a project opened from an odd movie keeps its odd canvas. Should
  the canvas go on refusing an odd size that the export would accept?
- With both sides odd a field cannot get out, because a field changes one side and both are
  checked; the page says to choose a preset. Nobody decided that.
- Resize clips proportionally is off by default and is a Mac preference, not the project's, and
  the tool's `rescale_clips` defaults to off as well. No record says who chose either default, or
  that an action's target should stay where it was after a rescale (P7).
- Spec §6c, D7-3 and `projects/frame-rate` still say that of two markers landing on one frame the
  first stays. The owner decided on 2026-12-29 that the change is refused (#849, `markers.md`
  P19); it is not built, and D7-3 is not yet amended.
- `projects/background-and-timecode` lists three more readouts that keep their own form than #774
  records (P16): a transcription estimate, the travel of an action drag, and a caption report.
- No start timecode, no source timecode and no drop-frame count (P14, P17) are stated on the page
  and in #532 only as how it works. Does the owner want any of them?
- The page says a change to Timecode or to Fit new clips is one undo step and is silent on the
  Background swatch, where the colour panel changes the colour as it is dragged.
- `projects/frame-rate` says a file at an unlisted rate is kept to three decimals; no record
  holds that rule. Spec §4.3 lists the Rate popup's rates in another order than the popup has.
