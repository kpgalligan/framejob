# Playback and the preview

Covers: Playback and the preview
Decision records: spec §4.1 (transport, Loop, the zoom popup), §7.6 (what an edit does to what
plays), §9 (the keys, Preview Quality, the Preview Window);
`designs/spec/11-decisions/chrome-inspector-keys-2.md` (K-1), `deepening-4.md` (#335),
`deepening-6.md` (#654), `deepening-8.md` (#747, #772), `audio-3.md` (AU-100), `audio-4.md`
(AU-130..AU-136, AU-153), `audio-5.md` (AU-171), `creator-jobs-8.md` (SW-1, SW-4, SW-6);
`designs/adr/app-file-history.md` ("Playback"),
`designs/adr/audio.md`

## Intent
A person watches the edit they are making: play, shuttle, step, loop a passage, scrub by ear, and
keep editing while it plays (`timeline/playback`). The preview shows the frame under the playhead,
and nothing here is ever exported (`timeline/preview`). How responsive it must feel, and on what
footage, is in no record; see Open.

## Promises
- P1 [agent, K-1] Space plays and pauses from any focus in the editor window, except: in a text
  being typed (it types a space), on a focused button or segmented control (it presses it), on the
  canvas (it toggles on release, because the press arms a pan) and under a sheet. ⇧Space does the
  same, and a held Space toggles once. K-4 says when typing ends.
- P2 [agent, spec §9] L plays forward, J in reverse, K pauses; the same key again steps ×1, ×2, ×4
  and stays at ×4. ← and → step one frame, ⇧ ten; Home and End go to the start and the end.
- P3 [inferred] The opposite key goes straight to ×1 the other way. Stepping pauses first and is
  silent. Playback stops at the timeline's end with the playhead there; on an empty timeline
  Play, J and L beep.
- P4 [agent, spec §4.1] Loop repeats the in/out range when one is set, else the whole timeline. A
  loop that ends at the timeline's very end goes round like any other (#466).
- P5 [inferred] Loop is a toolbar button with no menu item or key: off when a window opens, per
  window, never saved. It goes round at ×2 and ×4, and a play from before the loop's start plays
  from the playhead.
- P6 [agent, spec §7.6] An edit never stops playback. One that changes only a look redraws the
  frame in place; one that changes the timeline's shape or the sound rebuilds what plays in the
  background and keeps the place and the play state. During a drag the rebuild waits for an 80 ms
  pause, and the drag's end always rebuilds. A failed rebuild leaves the previous timeline playing.
- P7 [agent, #654] Across such a rebuild the canvas and the Preview Window keep the old picture
  until the new one shows: no black flash. The held picture goes at most 0.5 s after the playhead
  lands.
- P8 [measured, SW-6] A rebuild after a roll on a two-hour, 1,072-clip timeline landed in a median
  79 ms (the rule: within 1,500 ms), and the first frame after a seek into a three-hour file came
  within 0.53–0.59 s at every point tried.
- P9 [agent, spec §7.6] Paused, the preview shows the frame under the playhead with the latest edit
  drawn, and neither a redraw nor a rebuild moves the playhead or reports a move nobody asked for.
- P10 [measured, #335] The preview's sound is in sync with an export of the same timeline.
- P11 [owner asked 2026-12-26, AU-171] A pause after play came near a clip slowed below ×0.98,
  beside another audio track, never resumes with that clip's sound out of place. That one resume
  starts in about 0.5 s, as a play after a seek does, in place of 0.07 s.
- P12 [agent, spec §9] View ▸ Preview Quality draws the preview at Full, Half or Quarter of the
  canvas, always at the canvas's exact shape (so a little larger than the fraction on an awkward
  size, never smaller). It never changes an export, a saved frame or `render_frame`.
- P13 [agent, spec §9] View ▸ Preview Window (⇧⌘P, a checkmark toggle) shows the same picture from
  the same player, with no handles or guides. With it focused every editor ⌘ command still works.
  It keeps one position for all projects, and it is not in the Window menu.
- P14 [agent, spec §4.1] The canvas zoom's stops are Fit, 50%, 100% and 200%, by the popup, ⌘=, ⌘-,
  ⌘0 or a pinch; Space-drag pans a canvas larger than the pane (spec §4.2).
- P15 [inferred] Remembered between launches, for every project: Preview Quality (Full at first)
  and the Preview Window's position (640 × 360 at first, 320 × 200 at least). Not remembered:
  whether the Preview Window is open, and the zoom, which starts at Fit in each window, makes no
  undo step and is never saved.
- P16 [agent, AU-131] A click or drag on the ruler plays about 80 ms of the mix forward from each
  new frame, faded at both ends, dragging left too (AU-133). Holding still goes silent within
  0.12 s, and so does letting go (AU-132).
- P17 [agent, AU-134] A scrub is the mix playback plays, except that a clip's compressor, noise
  reduction and other stateful processing start fresh in each piece, a track's compressor and
  limiter are not in it (AU-153), and the level meter stays still.
- P18 [agent, AU-135] Scrub audio is always on, with no setting, key or tool; mute, solo or the
  Mac's volume silence it. Only a ruler scrub is heard: stepping and `set_playhead` are silent.
- P19 [agent, K-1] X3's twist: playing, Loop, Preview Quality, the Preview Window and the zoom are
  view state with no agent tool. `set_playhead` is what an agent has, and `render_frame` always
  answers the full-quality frame.
- P20 [owner asked 2026-12-28, #747] The loop wraps forward play only. Reverse play (J) runs on
  past both of the loop's ends, and J pressed past a loop's end does not jump to its start.
- P21 [agent, #772] Clip ▸ Motion ▸ Preview is on only when a selected clip shows a picture, and
  previews the first one that does: a sound, or a clip whose picture is off, is passed over.
- P22 [owner 2026-12-30, #707] A play that reaches the timeline's end holds its last frame; the
  preview does not go to the empty canvas. (Accepted as recommended; not yet built.)
- P23 [owner 2026-12-30, #660] Every rebuild holds the picture: L3's blanks are not accepted as
  final. The work begins by measuring them, since #660's are unmeasured. (Accepted as recommended;
  not yet built.)

## Accepted limits
- L1 [owner 2026-11-07, #544] With sound on the timeline the preview waits before it moves: about
  0.5–0.6 s when play starts from paused, about 0.7 s at each Loop wrap and about 0.5 s at each
  seek made while playing. With no sound the same moves take 0.01–0.04 s. Kept "for now".
- L2 [owner 2026-10-30, AU-100] Track and bus dynamics are approximate in the preview and exact in
  the export: a track limiter's ceiling up to +0.85 dB over through a crossfade, a nest's bus off
  by +1.4–1.8 dB, and no master chain in the preview. The meter and the docs say so.
- L3 [agent, #654] The picture can still blank across a rebuild in an HLG project, after an edit
  made paused at or past the timeline's end, and when a reversed copy or a loudness measurement
  lands. The gap itself (13–40 ms on a quiet Mac) was not shortened.
- L4 [inferred] Frame Job makes no proxies, optimised media or render cache for video: it plays the
  original files. Preview Quality saves drawing only; decoding, shadows and sound cost the same.
- L5 [inferred] The preview is an ordinary macOS window in the project's colour: no viewer LUT, no
  calibration setting, and no output for a reference monitor.

## Not wanted
- N1 [agent, AU-135] A switch for scrub audio (Final Cut Pro's Audio Skimming was not copied): it
  is silenced the way the preview is.
- N2 [agent, AU-133] A scrub played backwards when dragging left: a reversed 80 ms of speech
  carries no word, and finding a word is the point.
- N3 [agent, AU-171] Curing the slowed-clip resume with another pitch method for every slowed
  clip: the preview would not sound like the export.
- N4 [owner date not recorded, #544] Moving the metering taps after the effects on its own: it cut
  the start hold to about 0.3 s, but the level meter would have to learn stamps that arrive early.

## Deferred
- D1 [owner 2026-11-07, #544] Finding the rest of L1's hold, "as its own piece of work": #544, in
  the "Frame Job — Performance" project. Still parked until the features are done (the owner,
  2026-12-30).
- D2 [agent, AU-100] An exact audio preview through `AVAudioEngine`: it means rewriting the
  transport (the player's sound, the meter's feed, scrub audio, picture-to-sound sync), so it is a
  road-map candidate, #391. Still a candidate, not to be built now (the owner, 2026-12-30).
- D3 [owner 2026-10-22, session note features-before-performance] Performance work on the preview
  waits until existing features are complete; its issues stay open in the Performance project.

## Open
- Intent: no record says how playback must feel or on what footage (PB-2 asks a person for 60 fps;
  SW-6 measured long timelines). Best reading: a creator on their own recordings who must be able
  to edit while it plays and never lose their place. Is that right, and is there a floor for
  smoothness?
- The owner's "finish existing features before performance" (2026-10-22), which D3 rests on, is
  not in a repo document.
- `timeline/playback` and `timeline/loop` say nothing of L1's hold, and PB-15 expects no black
  flash at a wrap. The 0.10 s line #544 is "done" at is an agent's figure: is it the target?
- Spec §7.6 says the end tick composes the empty canvas, against P22; the fix records the change
  in §11. `timeline/preview-quality` says the preview "redraws straight away", against L3.
- No record says what the preview shows parked on an open-GOP file's leading picture (#715);
  #685 fixed `render_frame` and Save Frame only.
- Loop's rules in P5 and what P15 remembers have no decision record; they are the docs pages'.
  Only the forward-only wrap is recorded (#747).
- SW-6 left two rows (cuts on one composition track, angles at once) owed to a quiet Mac, and no
  record says a person has run PB-1..PB-4, PB-14, PB-15 or PB-20.
