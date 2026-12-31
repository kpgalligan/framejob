# Motion blur

Covers: Motion blur
Decision records: `designs/spec/11-decisions/creator-jobs-8.md` (CU-110..CU-116),
`creator-jobs-9b.md` (CU-117..CU-119), `stage-3d.md` (ST-12), `creator-jobs.md` (CJ-1),
`effects-motion.md` (R5-1); the road map `designs/creator-jobs.md` (CU11 and spike CU-S5; still
open, so no ADR) and its brief `designs/creator-survey.md`; `designs/adr/effects-survey.md` (the
proposed D6); `deepening-7.md` (#753); `docs/manual-checks.md` (JOB-26); issue #888 (the owner's
answer of 2026-12-31)

## Intent
Motion blur streaks a moving clip, and a recording's pointer, along the way it moved during each
frame, as a camera's shutter would, so a fast zoom, pan or slide stops reading as hard steps
(`motion/motion-blur`). It was built for screen recordings: road map "creator-jobs" took it up as
"motion blur on zooms and the cursor" (CU11) after the owner lifted every non-goal the spec named,
motion blur among them, on 2026-11-01 (CJ-1: "Remove all explicit non-goals"; lifting made it
allowed, not scheduled). Frame Job is for someone who publishes video and is not an editor
(`MAP.md`, the owner, 2026-12-29), and Auto Zoom gives the clips it zooms a blur without being
asked (`auto-zoom.md` P26, P27). Its bar is the person's check JOB-26: the blur reads as motion,
not as smear. Whether the owner asked for motion blur itself, and how it must feel, is under Open.

## Promises
The value and its control
- P1 [agent, CU-113] Motion Blur is one number on a clip: the share of each frame the shutter stays
  open, 0 to 100 % in the inspector and 0 to 1 as `motion_blur` in `set_video`. It is 0, off, by
  default, and 50 % is a 180° shutter.
- P2 [agent, CU-118] The row is in the Picture sub-tab's Transform section, after Blend, with quick
  picks 0, 25, 50 and 100. The section's Reset puts it back to 0 % with the section's other rows.
- P3 [agent, CU-113] It animates. With an action selected the row sets the value the action ends
  on, as `set_action_end` does, and the blur moves there along the action's curve from where it
  stood, which is 0 on a clip that has none.
- P4 [agent, CU-113] `set_video` refuses a value outside the range: "video.motion_blur must be
  between 0 and 1, not 1.5". An action's end is not refused; it is held to the range when the clip
  is drawn (`actions.md` P15).
- P5 [agent, CU-113] The value is saved only above 0, so setting 0 leaves no trace in the project. A
  split carries it to the second half as it stood at the cut.

What blurs
- P6 [agent, CU-114] The blur follows the clip's placement, its position, scale and rotation as
  they change across the shutter: a zoom or pan in an action, or the nest it sits in moving. What
  moves inside the footage is not blurred.
- P7 [inferred] A motion preset's movement, a During preset's included, blurs like any other.
- P8 [agent, CU-114] A clip that does not move in a frame draws exactly as it does with the blur
  off, so a clip that moves for part of its length blurs only while it moves.
- P9 [measured, CU-119] A clip that stands still, and a pointer at rest, render byte for byte the
  same with Motion Blur at 50 % as at 0 (MB2).
- P10 [agent, CU-114] The shutter is centred on the frame: the streak reaches as far before the
  frame's instant as after it. It never reads before the clip's first frame or past its last.
- P11 [agent, CU-117] A recording's drawn pointer streaks along its own path, even on a clip that
  stands still, and its click rings stay sharp: `recorded-cursor.md` P27 holds the rule.

How it is drawn
- P12 [agent, CU-112] The blur is made the same way in the preview, in a frame an agent renders
  and in every export: the clip drawn at 16 placements across the shutter and averaged, one count
  for all three.
- P13 [inferred] Save Frame draws the blur too.
- P14 [agent, CU-112] The shutter is a share of one frame at the project's frame rate, whatever
  rate an export is asked for, so a frame's blur is the same at any export rate.
- P15 [measured, CU-119] A rendered frame of a blurred zoom equals the mean of 16 sharp frames at
  the shutter's placements, within 1/255 a channel (MB1), and so does a moving pointer, on a still
  clip and under a zoom (MB5, MB6).
- P16 [measured, CU-110] Drawing 16 placements adds 1.7 ms a frame at 1920 × 1080 and 6.6 ms at
  3840 × 2160 on an Apple M2 Max, inside the road map's bounds of 4 ms and 8 ms (spike CU-S5).
- P17 [agent, CU-117] A clip with a blend mode blends its averaged picture once:
  `blend-modes.md` P12 holds the rule.
- P18 [measured, CU-119] A project saved before motion blur existed renders and exports byte for
  byte as it did (MB4).

Where it stays sharp
- P19 [agent, CU-111] These draw sharp whatever Motion Blur says, and the row keeps its value: a
  clip in a transition, for the frames of the overlap (`transitions.md` P25); a matte clip and a
  clip a matte cuts (`matte-tracks.md` P19); a clip cut by Text Behind Subject and the copy of the
  person (`text-behind-subject.md` L1); and a clip with a drop shadow
  (`shadow-and-reflection.md` P32). (The row says nothing until P31 is built.)
- P31 [owner 2026-12-31, #888] Where motion blur silently draws sharp (a clip with a drop shadow,
  on or under a matte, or cut by Text Behind Subject), the Motion Blur row says why. (Accepted
  as recommended. Not yet built.)
- P20 [agent, CU-111] Every clip inside a nest clip that is in a transition draws sharp for those
  frames too.
- P21 [agent, CU-111] Show Ungraded and Show Selection keep the blur: they change the grade, not
  where a clip is.
- P22 [agent, ST-12] The blur from a 3D camera's move is separate (`film-in-3d.md` P16, P17): a
  filmed clip keeps it through a transition and when a matte cuts it.

Nest clips and adjustment clips
- P23 [agent, CU-111] A nest clip takes no motion blur of its own. `set_video`, a paste and Paste
  Attributes refuse a value above 0 on one ("clip 9 shows a nest and cannot take motion blur: set
  it on the clips inside"), and 0 always goes through.
- P24 [agent, CU-118] The row is greyed for a nest clip and for any selection with a nest clip in
  it. The clips inside the nest take the blur, and blur when the nest moves.
- P25 [agent, ST-12] A nest clip filmed in 3D is the exception, for its camera's move
  (`film-in-3d.md` P17). `set_video {stage: null}` on one that also names `motion_blur` above 0 is
  refused in the nest's sentence, and an action's end left on a nest that is no longer filmed
  draws as 0.
- P26 [agent, CU-111] An adjustment clip takes none either: a value above 0 is refused ("clip 4 is
  an adjustment clip and cannot take motion blur"), and 0 always goes through.
- P27 [inferred] An adjustment clip has no Picture sub-tab, so there is no row to set on one, nor
  on a selection with one in it.

With other features
- P28 [agent, CU-118] Auto Zoom sets Motion Blur on the clips it zooms that have none, and
  `auto_zoom` takes a `motion_blur` of its own: `auto-zoom.md` P26 to P28 hold the amount, the
  sheet's box and the tool's argument.
- P29 [agent, CU-113] A blurred background copy does not carry the clip's Motion Blur:
  `backgrounds.md` P19 holds it.
- P30 [agent, #753] Pick from Canvas reads the keyed clip without its motion blur:
  `chroma-key.md` P15 holds it.

## Accepted limits
- L1 [measured, CU-119] An export's blurred frame is not identical to the rendered frame, as the
  road map had asked: on a ProRes 4444 export it is within 8/255 a channel (MB3), because the
  export is lossy.
- L2 [agent, CU-117] A blurred clip and its own reflection add where they meet at a gap of 0, by
  never more than about one pixel row: `shadow-and-reflection.md` L3 holds it.
- L3 [agent, CU-119] Under a blend mode that clips at white, such as Add, blending the averaged
  picture once is not the mean of 16 blended frames wherever a sum would pass full white (MB1b
  proves the equality only below it).

## Not wanted
- N1 [agent, CU-112] A lighter blur in the preview than in the export: one sample count serves
  both, so the preview shows what the export writes.
- N2 [agent, CU-112] Motion blur as a plug-in, a script or a filter with a runtime of its own: it
  is a closed property of the clip (R5-1 stands).

## Open
- Intent: no record says the owner asked for motion blur itself. The survey kept it "out of scope"
  for zooms and said "stay out until a spike"; the owner's answer was "Remove all explicit
  non-goals" (CJ-1), the road map then scheduled CU11 behind its spike, and the one question put
  to the owner was the amount Auto Zoom sets (50 %). Best reading: it is there so a zoomed screen
  recording looks filmed, and the person who is not an editor never has to find the row. Is that
  right?
- For #888's fix, not decided: the note's words, whether a clip in a transition gets one (P19
  lists it; the answer does not), and whether an agent's `set_video` answer says the same. Auto
  Zoom turns the blur on by default, so a zoomed recording with a shadow is sharp until then.
- Every number here is an agent's or a spike's: 16 placements, the centred shutter, the quick
  picks, off by default. Only Auto Zoom's 50 % was put to the owner.
- JOB-26 (the blur reads as motion, not as smear) and S3D-5 (a camera move with Motion Blur) are
  in `docs/manual-checks.md`; no record says a person has run either.
- CU-118 (b) says the row is disabled for an adjustment clip; `color/adjustment-clips` and the
  motion blur page say such a clip has no Picture sub-tab at all (the P27 line). The page is the
  later text.
- `motion/motion-blur` says the blur "is the same" in the preview, Save Frame, every export and a
  rendered frame. CU-119 holds an export to within 8/255 of the rendered frame, not to identity
  (the L1 line), and no proof row names Save Frame.
- More blur than this is neither in nor out. The road map lists "live-compositor motion blur
  beyond CU11" as not built and not excluded, and `designs/adr/effects-survey.md`'s proposed D6
  ("echo, trails and true motion blur stay out", repeated in #119) predates CU11 and was never
  recorded in spec §11. Blur of what moves inside the footage would need a decision.
