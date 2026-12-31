# Blend modes

Covers: Blend modes
Decision records: no §11 series of its own. The rules are the spec's: §4.3b (the Blend row and
its note), §5.2 (`video.blend`), §5.3 (what a blend inside a nest meets), §6e (the nest clip's
refusal), §7.3 (the recipe's `blend`, forced to `normal` in a transition and on a matte layer).
§11: `deepening-8.md` (#782), `mattes.md` (MT-4, MT-7), `grading.md` (GR-6), `hdr-2.md` (HD-16),
`creator-jobs-9b.md` (CU-117), `stage-3d.md` (ST-14). ADRs `roadmap-02-ten-phases` (phase 6,
"looks", and its Known limits), `milestones-record` (P6), `app-file-history` (shadow and
reflection), `mattes`; issues #680 (the owner's answer of 2026-12-30), #646, #677

## Intent
No source holds an intent for blend modes in the owner's words. What the records support: blend
modes came with road map 2's phase 6, "looks", one of ten phases answering "what does a cutter
reach for and not find?" (`roadmap-02-ten-phases`). The page gives the jobs: "lay a glow over a
shot, darken with a texture, or mix two pictures" (`canvas/blend-modes`). The one thing the records
insist on is that a first try must not look broken: "the one trap the feature has is answered in
place rather than in a manual" (spec §4.3b). Who among the people MAP.md names reaches for a blend
mode, and whether an agent is expected to be the one choosing it, are under Open.

## Promises

*The modes and the control*
- P1 [agent, spec §5.2] Every clip that draws a picture has one blend mode: a video, a still
  image, a freeze frame, a text clip, a shape clip and a graphic clip (G-10) alike. There are
  eight, in this order: Normal, Multiply, Screen, Add, Overlay, Darken, Lighten, Difference.
- P2 [agent, spec §5.2] Normal is the default: it draws over what is under it, and it is what
  every project drew before blend modes existed, so an older project looks the same.
- P3 [inferred] Multiply darkens by multiplying with what is under it; Screen lightens, the
  inverse of Multiply; Add adds the colours; Overlay multiplies where what is under it is dark
  and screens where it is light; Darken and Lighten keep the darker or the lighter of the two
  colours; Difference gives their absolute difference.
- P4 [agent, spec §4.3b] The control is the Blend pop-up in Clip tab ▸ Picture ▸ Transform,
  beside Opacity.
- P5 [inferred] A choice is one undo step and, with several clips selected, reaches all of them.
  Transform's Reset puts Blend back to Normal with the rest of the section.
- P6 [agent, spec §6e] `set_video` takes `blend` as one of `normal`, `multiply`, `screen`, `add`,
  `overlay`, `darken`, `lighten`, `difference`. Any other value is an error naming `blend` and the
  value sent, as for every misspelt value in a video patch.
- P7 [agent, spec §4.3b] Blend is an ordinary action target. As a pop-up it never ramps through a
  mix of two modes: it holds, then switches at the action's end, and its row reads "at end"
  (`actions.md` P7, P23).

*What a mode blends with*
- P8 [agent, spec §5.2] A mode combines the layer with what is already drawn under it: every layer
  behind it and the canvas background. Track order decides what is under.
- P9 [measured, app-file-history] Where nothing at all is under the layer, as over a transparent
  canvas, the layer draws untouched whatever its mode.
- P10 [agent, roadmap-02-ten-phases] The modes work on the picture's encoded values unless the
  project's Blending is Linear light (`hdr-projects.md` P36 to P39): 50 % grey multiplied over 50 %
  grey reads 64 of 255, where blending as light would read about 61.
- P11 [agent, app-file-history] A clip's drop shadow is always drawn Normal. Its reflection takes
  the clip's blend mode.
- P12 [agent, CU-117] A clip with motion blur blends once, as its blurred picture: a screened clip
  screens the averaged picture over what is under it.

*The "Nothing behind" note*
- P13 [agent, spec §4.3b] Transform shows a note only when the trap is live: the mode is not
  Normal, nothing behind the clip draws, the clip itself is drawn, and the canvas background is
  black. It names which failure is on screen: "Nothing behind this clip — multiply reads black
  here." for Multiply, Darken and Overlay, and "… changes nothing here." for Screen, Add, Lighten
  and Difference.
- P14 [agent, spec §4.3b] The Blend pop-up's tooltip always carries the whole explanation and the
  answer, Clip ▸ Add Background (`backgrounds.md`).
- P15 [agent, #782] What counts as behind is what draws there. Not a sound, a clip with its picture
  off, a clip on a hidden track or a matte track, or a nest holding nothing that draws.
- P16 [agent, #782] An adjustment clip behind counts only when its grade can lift black, on the
  clip or at an action's end; any look counts. A clip that is not drawn itself gets no note.
- P17 [inferred] The note is about the clip's whole span, not the frame at the playhead: a picture
  behind any part of the span keeps the note away. With several clips selected it is about the
  first one. Over a canvas background that is not black, or not opaque, there is no note.

*Where a mode is refused or does nothing*
- P18 [agent, spec §6e] A nest clip takes no mode but Normal. `set_video`, `paste` and Paste
  Attributes answer the error "clip 7 shows a nest and cannot take a blend mode", filmed in 3D or
  not (`film-in-3d.md` P24; D4 there defers it, #646). `normal` on a nest clip is accepted and
  changes nothing, so pasting an ordinary look onto a nest clip does not fail over it.
- P19 [inferred] On a nest clip the Blend pop-up is greyed and Transform's note reads "A nest has
  no pixels of its own to blend — un-nest it (⇧⌘G) to blend the clips inside."
- P20 [owner 2026-12-30, #680] The note a selected nest clip shows about blending ("A nest has no
  pixels of its own to blend…") sits beside the Blend row it is about, not at the top of the
  Transform section (accepted as recommended). (Not yet built.)
- P21 [agent, #680] That note is shown whole. Today it is the first thing in the section and is
  cut off at the inspector's default width. (Not yet built.)
- P22 [agent, spec §5.3] A clip inside a nest takes any mode. What it blends against is
  `nests.md` L3, and inside a nest filmed in 3D `film-in-3d.md` P22.
- P23 [agent, GR-6] An adjustment clip takes no mode but Normal: `set_video`, `paste` and Paste
  Attributes answer the error "clip 12 is an adjustment clip and cannot take a blend mode".
- P24 [agent, spec §7.3] While a clip is in a transition it draws Normal (`transitions.md` P25),
  on the frames of the overlap only. The decision is made once for everything that draws a frame,
  so the preview, a saved frame and an export cannot disagree about it. (A mode on a matte track's
  clip, the owner's choice of 2026-10-07, and what is kept there: `matte-tracks.md` P20 and P22.)

## Accepted limits
- L1 [agent, roadmap-02-ten-phases] During a transition the Blend pop-up, and `get_project`, go on
  showing the clip's own mode while the frame draws Normal. Checked as still true on 2026-09-26.
- L2 [agent, spec §6e] `set_action_end` does not test the clip, so an agent can name a blend at an
  action's end on a nest clip. It is accepted and the clip draws Normal there. A person cannot
  reach this: the pop-up is greyed (P19).
- L3 [agent, spec §4.3b] Over the default black canvas with nothing behind, Multiply, Darken and
  Overlay read black and Screen, Add, Lighten and Difference change nothing. Neither is a defect;
  the note (P13) and the tooltip (P14) are the answer.

## Open
- Intent: who the feature is for and how it must feel are in no record. Best reading: a creator,
  or an agent working for one, laying a glow, a light leak or a texture over a shot and expecting
  the first try to show something. Is that right, and is a blend mode something the owner expects
  a person to pick by eye or an agent to pick for them?
- Not in a repo document: the only trace of the owner near this feature is the session note
  `feature-review-2026-09`. On 2026-09-06 the owner asked for a feature-gap review of "a capable
  video editing tool", and the review's list named "per-clip blend modes". The list was the
  review's, not the owner's.
- The eight modes: no record says who chose these eight or what was left out (Soft Light, Color
  Dodge, Color Burn, Hue, Color and others that editors offer). Is eight the set the owner wants?
- An action's end naming a blend on a nest clip is accepted and silently draws Normal (L2), where
  X1 says nothing is changed silently and the owner's answer on #877 (2026-12-30) has the other
  do-nothing controls on a nest clip refused with a sentence. #877's list does not name blend.
  Should `set_action_end` refuse it, as it refuses a corner radius there (#536)?
- The two nest refusals word the clip differently: "clip 7 shows a nest and cannot take a blend
  mode" here, "clip 7 is a nest clip and cannot take a corner radius" since #536. Should the blend
  sentence follow the newer one?
- Where the "Nothing behind" note sits: today it uses the same slot as the nest note, the top of
  Transform. The owner's answer on #680 moves the nest note beside the Blend row (P20) and does
  not mention this one. Does it move too?
- #677: a closed Transform section's summary names only the scale and the rotation, so nothing
  shows that a clip blends. `picture-layout.md`'s Open asks the same question; no line here
  answers it.
- Contradiction: `roadmap-02-ten-phases` and `milestones-record` say a clip inside a nest "blends
  against the canvas below the whole nest". Spec §5.3 and `canvas/blend-modes` say it blends with
  everything drawn under it, the nest's own clips included as well as the tracks behind the nest
  (`nests.md` L3 follows the spec).
- The undo step's name, "Blend Mode", is the app's and is in no record and on no page. The page
  says only "one undo step" (P5).
- The canvas being opaque as a condition of the note (P17) is the page's and the app's; spec §4.3b
  says only that the background "really is black".
- How the modes look on real footage has no recorded verdict: it is the standing check SE-4 in
  `docs/manual-checks.md` ("blends look as their names say"), owed since phase 6.
