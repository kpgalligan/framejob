# Transitions

Covers: Transitions
Decision records: spec §11 `effects-motion.md` (R5-1..R5-3), `foundations.md` (the overlap rule, an
unnumbered bullet), `deepening.md` (D2-1, D7-2, #42, #63, #88, #175), `deepening-5.md` (#427),
`deepening-6.md` (#601), `deepening-7.md` (#768), `audio-4.md` (AU-115), `mattes.md` (MT-8),
`grading.md` (GR-6), `creator-jobs-8.md` (CU-111), `hdr-2.md` (HD-13), `stage-3d` (ST-9); the ADRs
`roadmap-05-transitions-motion.md` (rm5 ADR), `roadmap-01-m1-m3.md` (rm1 ADR) and
`effects-survey.md`; spec §2, §4.3, §4.4 and §6d, which hold sentences §11 does not.

## Intent
A person cutting a recording, or an agent driving Frame Job, carries picture and sound from one
clip into the next by overlapping two clips on a track: the overlap is the transition, with no
transition track and no browser to drag from (spec §2, idea 4). Road map 5 fitted them to the
editor's main job, a Remove Silences cut or a jump between takes: a direction, easing, a sound
crossfade, and a way to add one at a hard cut without hand-trimming (rm5 ADR). The commonest cut,
two whole files back to back, must still take one (R5-3). How it must feel is not recorded; see
Open.

## Promises
- P1 [agent, spec §2] A transition is the overlap between two clips on one track: its length is
  the overlap's, and it is stored with the later clip. Clips on different tracks never transition.
- P2 [agent, foundations] The overlap rule: a clip overlaps at most one neighbour on each side,
  and an overlap is at most half the shorter clip. Clips never push; an edit past either is
  refused naming the clips and lengths ("clips 7 and 12 would overlap by 8000 ticks, more than
  half of the shorter clip (6000 ticks)").
- P3 [agent, rm1 ADR] An overlap always dissolves. An edit that leaves a clip overlapping the one
  before it, with no transition stored on it, gives it a Cross Dissolve, however the overlap came
  about; a clip that holds a transition keeps it.
- P4 [agent, R5-2] A transition Frame Job makes is eased (Ease In Out) and crossfades the sound at
  constant power, because a cut joins two unrelated moments. A project saved before those two keys
  existed looks and sounds as it did: linear, no crossfade.
- P5 [agent, R5-1] There are thirteen styles, a closed list: Cross Dissolve, Fade Through Black
  and White, four pushes, four wipes, Slide and Zoom.
- P6 [agent, rm5 ADR] Choosing a style for a clip that holds a transition changes the style alone;
  its curve and crossfade stay. Only a clip with none starts from P4's values.
- P7 [agent, spec §4.4] Clip ▸ Transition ▸ works on every selected clip in one undo step: at a
  hard cut it makes a half-second overlap centred on the cut, on an overlap it restyles, and a
  clip after a gap or first on its track is skipped, not refused. None is offered for any
  selection, because a clip can hold a transition the timeline does not draw.
- P8 [agent, R5-3] At a hard cut the overlap is made from footage the two clips are not showing:
  no third clip moves and the pair's outer edges stay. A request longer than the footage, the
  neighbours or the overlap rule allow lands shorter (X1's recorded exception: the same edit at a
  size that fits); a cut with nothing to spare is refused in its own sentence.
- P9 [owner 2026-09-16, R5-3] When a cut has no spare footage Frame Job offers to shift: the
  sheet's Shift Clips Left, an agent's `ripple: true`, slides the incoming clip and everything at
  or after the cut on every unlocked track left, so the project shortens and the tracks stay in
  step. A third clip moves only when a person was told and said yes, or an agent passed `ripple`.
- P10 [agent, spec §6d] A shift is capped at half the shorter clip, leaves markers where they are
  and gives a clip on another track pushed into its neighbour a Cross Dissolve. It is refused for
  an incoming clip on a locked track; making an overlap from footage reads no lock (rm5 ADR).
- P11 [agent, rm5 ADR] When a new transition shows footage before the incoming clip's first frame,
  the clip's actions stay on the frames they were drawn over, so a zoom stays on its click; its
  timed caption words (W-3) and a graphic's own timeline (G-18) follow the same way.
- P12 [agent, spec §6d] An agent's `add_transition` takes any length of one frame or more and an
  `align`: `center` (half from each clip, the odd frame from the incoming one, a short side
  passing its share on), `before` or `after`. Off a hard cut it fails saying which of first on its
  track, after a gap or already overlapping; under one frame it is refused naming the shortest
  length that passes (#88).
- P13 [agent, #88] Duration moves the later clip alone until the overlap is the length asked;
  clips after it stay. A length past half the shorter clip is refused naming that limit (#175), as
  is the first clip of a track: "…so there is no clip before it to overlap".
- P14 [inferred] The Duration row takes 0.02 to 10 s, pulls a number outside to the nearer end and
  offers 0.25, 0.5, 1 and 2. A value that rounds to no frames closes the overlap to a hard cut in
  the row, and is an error from `set_transition_duration`.
- P15 [agent, spec §4.3] The Transition section shows for one selected clip that overlaps the clip
  before it: Kind, Curve (Linear, Ease In, Ease Out, Ease In Out; Smooth is refused, ST-9),
  Crossfade Audio, Crossfade Shape and Duration. It shows what is stored: on an overlap with no
  transition it reads Linear and no crossfade, and changing either stores a Cross Dissolve with
  exactly the values shown and the one change.
- P16 [agent, rm1 ADR] None removes the stored transition, never the overlap: the pair goes on
  blending as a linear dissolve with no sound crossfade. A hard cut comes only from moving or
  trimming the clips apart.
- P17 [inferred] An overlap with a stored transition draws as a hatched zone with the style's name
  when the whole word fits; one set to None draws no hatch, and the next move, trim or Duration
  change on that track gives it a Cross Dissolve again.
- P18 [agent, AU-115] Crossfade Audio fades the outgoing sound out and the incoming sound in along
  the transition's curve, in one of four shapes: +3 dB (constant power, the default), Linear,
  S-Curve and −3 dB. Off, both clips play at their own level across the overlap.
- P19 [agent, rm5 ADR] `set_transition_style` sets curve, crossfade and shape, and a key left out
  keeps what is there. It stores on any clip, overlapped or not, giving one with no transition a
  Cross Dissolve in that style; called with no key it fails naming the call (D2-1).
- P20 [owner 2026-11-12, #427] A cut that would leave a piece too short for the transition it
  carries is refused whole, naming the clips and lengths ("…cut further from their transition, or
  shorten it first"), a batch of cuts with it. That covers Split, Lift and Ripple Delete of a
  range, Insert, Overwrite, Freeze Frame, Retime Range and Split at Shot Changes.
- P21 [owner 2026-11-13, #601] Ripple-deleting a clip that has a transition into the next clip
  closes only up to where that clip starts, so it takes the deleted clip's place and nothing
  slides under it. If a track the ripple moved would still break the overlap rule, the delete is
  refused whole.
- P22 [owner asked 2026-12-28, #768] Inserted time (Insert, Freeze Frame, `insert_time`) never
  slides a linked sound over a clip that stays: within the overlap rule it gets a Cross Dissolve,
  past it the edit is refused with nothing moved.
- P23 [agent, GR-6] An adjustment clip takes no transition and no overlap, on either side of a
  cut: "clip 12 is an adjustment clip and cannot take a transition; fade it with opacity instead".
- P24 [owner 2026-10-08, MT-8] A Cross Dissolve or Zoom into or out of a nest clip, or inside a
  nest, mixes the two halves exactly, each as one whole picture, and the layers of a half no
  longer show through each other. Push, Slide, the wipes and the fades play on each layer inside.
- P25 [agent, R5-4] While a clip is in a transition it blends Normal whatever its blend mode, and
  it draws without motion blur (CU-111).
- P26 [inferred] Slide comes in from the right only, over an outgoing clip that stays put; a Push
  or Slide travels one whole canvas width or height whatever the clip's size; Zoom grows the
  outgoing clip from 100% to 125% and the incoming one from 75% to 100%; a fade through a colour
  swaps the clips at the eased halfway point (about 71% along with Ease In, 29% with Ease Out).
- P27 [agent, HD-13] In an HLG project Fade Through White's white is SDR white as that project
  places it, not the brightest white HLG can show.

## Accepted limits
- L1 [agent, rm5 ADR] A wipe between two clips that differ in size, position, crop or rotation
  does not meet at one edge: each clip's edge is measured in its own box, the price of same-size
  pairs being exact and nested wipes working.
- L2 [agent, rm5 ADR] A fade through a colour fades the clip's own pixels, so a picture-in-picture
  fades to a black or white box, not to what is behind it.
- L3 [agent, rm5 ADR] A dissolve into or out of a rotated or spinning clip dips darker in the
  middle.
- L4 [agent, rm5 ADR] After Detach Audio, Crossfade Audio on the picture clips' transition does
  nothing; the detached sound clips need a transition of their own.
- L5 [agent, rm5 ADR] One edit has two undo names, by the door it came through (X2's twist): "Set
  Transition" from the menu and the tools, even when it adds one, and "Add Transition" from Shift
  Clips Left.
- L6 [agent, #63] A relink to a shorter file can leave a clip holding a transition longer than
  half its new length; nothing repairs it, and the next edit on that track is refused until the
  pair is fixed by hand.

## Not wanted
- N1 [owner 2026-09-16, R5-3] A shift that moves only the rest of that track, or only the incoming
  clip: the owner chose everything at or after the cut, so the tracks stay in step.
- N2 [owner 2026-11-12, #427] Shortening or removing a transition to let a cut through, the
  issue's other two options: refused, never repaired (X1).
- N3 [owner 2026-11-13, #601] Refusing a ripple delete whenever the later clips would slide under
  the deleted clip's neighbour (the issue's option 2 alone): the everyday refusal the owner
  turned down, kept only as the backstop behind P21.
- N4 [agent, R5-1] A transition package format, user shader or expression language: styles stay a
  closed list until a road map amends R5-1 (CJ-1 lifted the plug-in non-goal without scheduling
  one).
- N5 [agent, effects-survey ADR] A wipe measured in canvas space: withdrawn, because it broke the
  same-size pair, nested wipes and vertical wipes over a reflection.
- N6 [agent, #768] Leaving a linked sound behind when time is inserted: it would put the pair out
  of step.

## Deferred
- D1 [agent, effects-survey ADR] A wipe measured in the pair's union box, so clips of different
  sizes meet at one edge (ends L1): left for later with nothing it waits on, #110, iceboxed.
  Stays iced (the owner, 2026-12-30).

## Open
- Intent: who the feature is for is recorded (people cutting screencasts and takes); how a
  transition must feel is not. Best reading: one gesture or one menu choice, a sensible eased
  dissolve with crossfaded sound by default, and never a surprise move elsewhere. Is that right?
- "Overlap is a transition" and the half rule (P1, P2) carry no owner attribution, yet everything
  here rests on them. In particular two clips on a track can never overlap as a hard cut: None
  still dissolves (P16), and the next edit puts a Cross Dissolve back (P17, a page-only line).
  Does the owner confirm both?
- A request too long for the footage lands shorter from the menu and `add_transition` (P8), while
  the Duration row and `set_transition_duration` refuse a length past the limit (P13). R5-3
  records the first as an agent's choice; is the split wanted?
- Defaults nobody was asked about: half a second from the menu, Ease In Out, the crossfade on at
  +3 dB, and the Duration row's 0.02 to 10 s, which is in no record at all.
- A length that rounds to no frames closes the overlap from the Duration row and is an error from
  the tool (P14): stated only on `motion/transition-settings`, and the two doors differ (X3).
- The rm5 ADR says only a person's watched-and-heard checks remain and tracks them in #54, which
  is closed; `docs/manual-checks.md` still lists TRN-1, MAT-3 and SE-26, and no record says a
  person has run them.
- The session notes hold no statement by the owner about transitions.
