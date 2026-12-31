# Retime Range

Covers: Retime Range
Decision records: `designs/spec/11-decisions/creator-jobs-4.md` (CU-90), `deepening-5.md` (#427,
its part (h)), `deepening-7.md` (#746 (c), #832 (d)), `audio-3.md` (AU-91, AU-94),
`speed-ramps-2.md` (SR-19), `deepening-2.md` (#190 and #212, the ×12 question), `graphics.md`
(G-9); spec §6a, §6b, §9; `designs/creator-jobs.md` (the road map, still open: CU9a's plan and
record, SW7a's draft; no ADR yet); issue #871 (the owner's answer of 2026-12-31)

## Intent
A person, or an agent driving Frame Job, speeds up or slows down one stretch of the whole
timeline: every unlocked track between In and Out plays faster or slower together, and what
follows moves to stay in step. "Use it to speed up a slow part of a screen recording with its
microphone and camera together" (`speed/retime-range`). It is also the edit Speed Up Typing is made
of (CU-91; `speed-up-typing.md` P12 to P14), so a change to a rule here changes that command too.
Frame Job is for someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29).
The road map put no question about it to the owner (CU-90's preamble); how it must feel is under
Open.

## Promises
What the edit does
- P1 [agent, CU-90] Retime Range plays the stretch between In and Out at one rate on every
  unlocked track at once, and moves everything after Out up or back by the length the range lost
  or gained: a 10 s range at ×2 lasts 5 s, and what follows starts 5 s earlier. It is one undo
  step, "Retime Range".
- P2 [measured, creator-jobs CU9a] In the proof a 10 s range at ×4 left the project 7.5 s shorter,
  and the first frame after the range was the same picture as before, in the export and in a
  rendered frame. The core's tests hold three tracks in step after the range, to one tick.
- P3 [agent, CU-90] A clip that crosses In or Out is cut there first, as Split cuts it. Only the
  pieces wholly inside the range change speed or length.
- P4 [agent, CU-90] Each clip of a video or audio file inside plays at its own rate times the
  rate, so a ×2 clip retimed by ×2 plays at ×4. A clip with a speed ramp keeps its shape and every
  rate in it scales (SR-19; `speed-ramps.md` P12).
- P5 [agent, CU-90] Text, shape, still, image, graphic and adjustment clips inside are stretched
  or squeezed by the same amount, so clips that touched still touch. A graphic with a length of
  its own keeps it (G-9).
- P6 [agent, CU-90] Actions keep their place in each changed clip, as a fraction of its length
  (`actions.md` P37).
- P7 [agent, CU-90] Markers inside the range move with it and markers after it move with the
  rest; `markers.md` P17 holds the rule and its refusal, and N3 there the drop that was turned
  down.
- P8 [agent, AU-91] A clip moved after Out takes its linked partner with it, wherever the partner
  starts. When that would put a partner before the timeline's start nothing moves, and the refusal
  names both clips ("clip 9 would start before 0: it leads its linked clip 8 by … ticks").
- P9 [agent, CU-90] Inside an open nest it retimes the nest's own tracks over the nest's own In
  and Out, and no marker moves or is checked (`markers.md` P20).
- P10 [agent, CU-90] A rate of exactly ×1 changes nothing and leaves no undo step. In the sheet,
  Apply at ×1 closes the sheet without a beep.
- P11 [agent, CU-90] Retime Range does not re-time captions as a clip's speed edit does
  (`captions.md` P15). A caption inside the range is squeezed like any text clip (P5), and a
  caption page with timed words stops the edit (P26).

The sheet
- P12 [agent, CU-90] Clip ▸ Retime Range… sits after Close Gap and has no key. It is live with an
  in/out range and no other sheet on the window, inside an open nest too.
- P13 [agent, CU-90] The sheet holds Rate, which opens at ×2 every time, with the Speed sheet's
  field, Presets and "×0.1 – ×1000" footnote (`clip-speed.md` P12), and Preserve pitch. Its hint
  reads "Every unlocked track between In and Out plays faster or slower, and everything after Out
  moves to stay in step. One undo step."
- P14 [agent, CU-90] Preserve pitch opens on the Keep pitch setting of the first video or audio
  clip on an unlocked track that overlaps the range, or on when there is none. Apply writes the
  box's state to every video or audio clip in the range, whether or not the box was touched.
  (Until P30 is built.)
- P30 [owner 2026-12-31, #871] Retime Range's sheet does not write its pitch box to every clip
  untouched: a change to one setting leaves the others alone. (Accepted as recommended. Not yet
  built.)
- P15 [owner asked 2026-12-22, #746] A rate typed outside the field's range is pulled to the
  nearest end of it when the field is left, so the sheet shows the number Apply will use.
- P16 [owner asked 2026-12-28, #832] When, while the sheet is up, another nest is open, the range
  is another one, or a clip was placed, cut or timed otherwise, Apply does nothing and says so. A
  grade, a volume or an import does not count. (X10's twist: this sheet does not follow the edit;
  its two times would name other footage.)
- P17 [inferred] In that case Frame Job beeps and the foot of the inspector says that the timeline
  or its in/out range changed while the sheet was open, that nothing was retimed, and to choose
  Retime Range again.
- P18 [agent, CU-90] When the rate would take a clip with sound from ×12 or below to above it, a
  person is asked first, with the question `clip-speed.md` P25 to P29 hold. A piece that a cut at
  In or Out makes is counted like any clip.
- P19 [inferred] From that question Set Speed closes the sheet and applies the edit; Cancel leaves
  the sheet open with nothing changed.

For an agent
- P20 [agent, CU-90] `retime_range` makes the same edit. It takes the range as two times, `from`
  and `to`, and never reads In and Out; it needs a `rate`; `keep_pitch` is optional, and left out
  each clip keeps its own setting, which the sheet cannot do (P14).
- P21 [agent, CU-90] Its answer lists the pieces the cuts made in `new_clips`. It never asks about
  ×12: the answer carries `audio_left_out` and `audio_note` (`clip-speed.md` P28).
- P22 [agent, CU-90] A rate that is not a positive number, and a `to` not after `from` once both
  are on the frame grid, are errors an agent can correct from, each naming the values sent.
- P23 [agent, CU-90] A rate outside ×0.1 to ×1000 is refused, never brought inside the range as
  `set_speed` brings it (`clip-speed.md` P3): "a range can be retimed by ×0.1 to ×1000, not ×2000".

What stops it
- P24 [agent, CU-90] A refusal changes nothing and gives its reason, at the foot of the inspector
  or as the tool's answer. The checks run in a fixed order and stop at the first that fails, so
  fixing one can show the next: the rate (P23), a range under two frames, a locked track (P25),
  the clips in the range (P26), a transition (P27), the markers (P7), each piece's new rate and
  length (P28), and last the overlap rule (P29).
- P25 [agent, CU-90] A locked track holding a clip that ends after In stops the whole edit: "track
  3 is locked, so its clips after the range's start would fall out of step with the retimed
  range". (X14's twist: a locked track is not worked around, because its clips would no longer
  match the others.)
- P26 [agent, CU-90] A clip only has to overlap the range to stop it when it is a nest clip ("clip
  5 is a nest, which has no speed; move the range off it, or retime inside the nest"), a caption
  page with timed words ("… which a retime cannot move; move the range off it") or half of a
  linked pair, in the sentence `clip-speed.md` P34 quotes.
- P27 [agent, CU-90] A transition that touches the range, even at In or Out exactly, stops it,
  naming the two clips and the transition's span: "… which touches the range; move the range off
  it or remove the transition".
- P28 [agent, CU-90] A clip that would play above ×1000 or below ×0.1 is refused, naming the clip
  and the rate it would reach ("clip 3 would play at ×1200, past ×1000, the fastest a clip can
  play"), and so is one that would last under one frame. A piece a cut would make is named by the
  clip it is cut from.
- P29 [agent, #427] The last check is whether a cut at In or Out would leave a piece too short for
  a transition near it; `transitions.md` P20 holds that rule, which is the owner's.

## Not wanted
- N1 [agent, CU-90] Re-timing a linked picture and its detached sound together when both are in
  the range: AU-94 is kept, so either half stops the edit (`clip-speed.md` N3 has the reason).

## Deferred
- D1 [agent, creator-jobs SW7a] A range that holds every member of a linked group is retimed, and
  only a group with a member outside the range stops it (the road map's draft SW-73). It waits on
  link groups (SW7a), which the owner's answers of 2026-11-01 list as yes; nothing of it is built
  or in spec §11 yet.

## Open
- Intent: no record says who Retime Range is for beyond the page's one sentence, or how it must
  feel. Best reading: someone hurrying a dull stretch of a screen recording who must never have to
  retime each track by hand or see the camera and the microphone fall out of step. Is that right?
- For #871's fix, not decided: what the Preserve pitch box shows when the clips in the range
  differ ("mixed", as the Speed sheet is to show), and what an agent's `retime_range` does when
  `keep_pitch` is left out (the P20 line).
- Rate opens at ×2 every time (the P13 line); the last rate used is not remembered, where Speed Up
  Typing remembers its own. Nobody was asked.
- An out-of-range rate is refused here and repaired by `set_speed`; `clip-speed.md`'s Open holds
  that question for all the speed tools.
- `speed/retime-range` says the edit is stopped when "the timeline" changes under the sheet; #832
  (d) counts only a clip placed, cut or timed otherwise, the range and the open nest. The page also
  leaves out that the sheet closes then, which the app does and no record states.
- The beep and the sentence at the inspector's foot (the P17 line), and what Set Speed and Cancel
  do to the sheet (the P19 line), are on pages only.
- The draft in D1 would change the P26 line and `speed-up-typing.md` P14; it is the road map's
  draft, and the owner's yes was to link groups, not to this rule.
- CU9a's review left one nit: a cut at In that was itself refused would be skipped without a word.
  No cut can be refused there today; a fix that lets Split refuse (#866) should check it.
- No record says a person has heard or watched a retimed range. `docs/manual-checks.md` has the
  rows since 2026-12-31 (JOB-70 to JOB-72), with no run recorded.
