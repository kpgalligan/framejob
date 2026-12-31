# Feature map (principles, tiers and boundaries settled with the owner 2026-12-29)

What Frame Job's features ARE, one level above the documentation site's listing: the unit a product
decision belongs to. Each entry would get one brief in this folder (`speed-ramps.md`,
`remove-silences.md` and `captions.md` are the samples). Names, boundaries and tiers are the owner's
to change, and were gone through with the owner on 2026-12-29.

How it was derived: the site's 354 pages, the app's menu items, the 126 agent tools and spec §11's
decision series, clustered by what a person would name in a sentence and by how the decisions were
made. Every page, menu item and tool is assigned to exactly one entry.

Who Frame Job is for (the owner, 2026-12-29): someone who publishes video, is not an editor, and
wants the tool to do the editing work for them. They would use AI, the Assistant or an agent they
connect, for the parts an editor does by hand, motion graphics among them.

Tiers: **headline** (a reason someone picks Frame Job; full brief, the owner's intent first),
**standard** (a named feature; a shorter brief), **foundation** (behaviour every editor has, where
the decisions are rules more than choices; one thin brief).

`decisions:` names the §11 series or file and the ADR; a series shared by several entries (AU, CU,
CO, the `deepening` issue series) is split entry by entry when the brief is written.

## Principles (cross-cutting; gone through with the owner on 2026-12-29)

Rules no single feature owns. A fix in any feature can break one, so they get their own record.

- X1 **Refused, never repaired.** A command or a tool call that cannot be made is refused in a
  sentence naming what is in the way; nothing is half-done. A field or a drag stops at its limit.
  Nothing is ever dropped or changed silently. [spec §5.5; owner 2026-11-12, #427; wording
  confirmed by the owner 2026-12-29]
- X2 **One command, one undo step**, named after the command; an edit that changes nothing makes
  no step. [spec §5.5; put to the owner 2026-12-29, no change asked]
- X3 **Everything a person can do, an agent can do**, through a tool that mirrors the UI path; a
  tool call never puts up a question. The rule runs one way: something only an agent can do is a
  gap in the UI, not a breach. [spec §7.9; MC; one-way confirmed by the owner 2026-12-29]
- X4 **What a command makes is ordinary project content**: its words, timing and placement can
  always be changed by hand. Captions are text clips, a ramp is Speed actions, Auto Zoom makes
  ordinary actions. Where its look comes from somewhere else, such as a caption track's style, the
  clip's own look controls say so and never silently do nothing. [W, SR-1, CU; wording confirmed
  by the owner 2026-12-29]
- X5 **None of the person's audio or picture leaves the Mac unless they, or an agent they
  connected, asked for it**, with the price in front of a person who is asked. The built-in
  Assistant can never start a paid upload. [R6, AI; wording confirmed by the owner 2026-12-29]
- X6 **AI features run on the person's own keys**; no account. Selling prepaid credits has been
  talked about and is not planned: it may never happen, so nothing is built toward it or to rule
  it out. [owner 2026-11-01, CJ-3; owner 2026-12-29]
- X7 **Analysis and transcription run on the Mac first**, a cloud service only where the Mac cannot
  do the job. [R6, TR-1; scope confirmed by the owner 2026-12-29]
- X8 **Media stays where it is** (by reference) until Consolidate; Frame Job itself never needs
  ffmpeg. [foundations; put to the owner 2026-12-29, no change asked]
- X9 **Everything lands on the project's frame grid.** [foundations, deepening; put to the owner 2026-12-29, no change asked]
- X10 **A sheet follows an edit an agent makes under it**, and a new sheet is built that way.
  [#832, asked for by the owner 2026-12-28; confirmed as a principle 2026-12-29]
- X11 **Precision is kept unless there is a serious reason not to**; a niche format is not worth
  extra work for it. [put to the owner 2026-12-29, no change asked]
- X12 **Memory limits are a share of the Mac's memory**, never a fixed cap; a Mac with less than
  16 GB is not a target. [owner 2026-10-21, G-37; put to the owner 2026-12-29, no change asked]
- X13 **No telemetry for now**; a crash report, when Frame Job has them, is asked for each time.
  Likely to be relaxed: the owner wants crash reports (#848). [owner 2026-12-29]
- X14 **An edit never moves, cuts or removes anything on a locked track**; selecting a clip there
  or renaming it is allowed. A command works on the timeline that is open (a nest when one is
  open). [foundations, deepening; wording confirmed by the owner 2026-12-29]
- X15 **The smallest window Frame Job must work in is 1280 × 720 pt.** Every sheet is checked at
  that size and reaches all its controls and buttons there. A sheet that must scroll to fit may;
  one that fits without scrolling is better. [owner 2026-12-30, #652, #649; the check is #851]

## Projects and media

### Projects, saving and undo · foundation
Start, open, save, revert and close a project; the Welcome window; the `.framejob` package; undo.
- pages: projects/start-a-project, projects/welcome-window, projects/open-a-project, projects/save-and-revert, projects/document-tab, getting-started/undo-and-saving, reference/framejob-package
- tools: new_project, open_project, save_project, close_project, undo, redo
- menus: New Project, Open…, Save, Save As…, Revert to Saved, Close, Rename…, Undo, Redo
- decisions: deepening (#40, #178, #231, #234, #736, #743), word-captions (W-12); spec §1, §3, §5.5, §5.6

### New Project from Range · standard
Turn a stretch of one project into a project of its own.
- pages: projects/new-project-from-range
- tools: new_project_from_range
- menus: New Project from Range…
- decisions: CJ (creator-jobs)

### Canvas settings · foundation
The project's size, frame rate, background and timecode.
- pages: projects/canvas-size, projects/frame-rate, projects/background-and-timecode, canvas/the-canvas
- tools: set_canvas
- decisions: foundations, deepening

### Media import and the Media tab · foundation
Bring files in, see them, remove and relink them; still images as clips.
- pages: projects/import-media, projects/media-tab, projects/remove-media, projects/relink-media, text-and-shapes/image-clips
- tools: import_media, add_media, remove_media, relink_media
- menus: Add Media…
- decisions: foundations, deepening (#63, #216, #497, #534, #741, #832), hdr (#487), precision-2 (PR-6), creator-jobs (TX-45); ADR roadmap-02; deepening-8 (#774, #776, #792)

### WebM, Matroska and ffmpeg conversion · standard
Read WebM and Matroska directly, and convert what macOS cannot read with the person's own ffmpeg.
- pages: projects/webm-and-matroska, projects/ffmpeg-conversion
- decisions: foundations, deepening (#216-R, #228-P, #228-V, #228-O, #232, #235, #231, #233, #227, #497), agent-connection (MC-5), hdr (HD-18, HD-19), codec-export (CX-16, CX-17); ADR codec-export; #226, #862, #864, #865, #867

### Consolidate Media · standard
Copy a project's media into its package so it can move to another Mac.
- pages: projects/consolidate-media
- tools: consolidate_media
- menus: Consolidate Media…
- decisions: deepening

### On-device media analysis · standard
What Frame Job works out about a file on the Mac (speech, shots, faces, sound events), kept per file.
- pages: projects/media-analysis
- tools: get_media_analysis
- decisions: CJ (CJ-20..CJ-28, CJ-30..CJ-35: creator-jobs-1b, creator-jobs-2, creator-jobs-4b; CJ-3), FC (FC-30..FC-34, creator-jobs-7), VR-11, VR-14, VR-15 (creator-jobs-7), CO-4, CO-6, CO-14 (creator-jobs-3, creator-jobs-3b), silence (S1-23), AU-10 (audio), SY-11, SY-17 (audio-sync-2), deepening (#367, #736), #435 (creator-jobs-1b); #700; road map creator-jobs CJ2a, CJ2b, CJ3, FC3; #428

## Timeline and editing

### Tracks · foundation
Add, name, reorder, hide, lock and size tracks.
- pages: timeline/tracks, timeline/manage-tracks, timeline/hide-and-lock-tracks, timeline/track-height
- tools: add_track, remove_track, move_track, set_track, remove_empty_tracks
- menus: New Track, Remove Track, Remove Empty Tracks, Lock Track, Hide Video, Timeline Track Height
- decisions: foundations, chrome-inspector-keys

### Timeline, playhead and selection · foundation
Read clips on the timeline, move around it, zoom it, select, snap, and set the in/out range.
- pages: timeline/reading-a-clip, timeline/ruler-and-playhead, timeline/move-the-playhead, timeline/zoom-and-scroll, timeline/selecting-clips, timeline/snapping, timeline/in-out-range, timeline/names-and-labels
- tools: set_playhead, set_range, set_selection, set_clip
- menus: Select All, Select All on Track, Select After Playhead, Snapping, Set In, Set Out, Clear Range, Fit Timeline, Label
- decisions: chrome-inspector-keys (SH-2, K-4), deepening (#770); spec §4.4, §4.1, §5.2, §6e, §7.7, §7.9e; ADR roadmap-02; handoffs chrome, sharp; deepening-8 (#751, #769, #772); #699

### Playback and the preview · foundation
Play, shuttle, loop and scrub; the preview, its quality and the separate Preview Window.
- pages: timeline/playback, timeline/loop, timeline/preview, timeline/preview-quality, timeline/preview-window, audio/scrub-audio, canvas/zoom-and-pan
- menus: Preview Quality, Preview Window, Preview, Zoom In, Zoom Out, Zoom to Fit
- decisions: chrome-inspector-keys (K-1), deepening (#335, #654), audio (AU-100, AU-130..AU-136, AU-153, AU-171), creator-jobs (SW-6); spec §4.1, §7.6, §9; ADR app-file-history; deepening-8 (#747, #772)

### Markers · standard
Mark moments on the timeline, jump between them, and carry them into an export as chapters.
- pages: timeline/markers, export/chapters
- tools: add_marker, set_marker, remove_marker
- menus: Add Marker, Next Marker, Previous Marker
- decisions: no series of its own (spec §4.3c, §4.4, §5.2b, §5.6, §6a..§6c, §9); deepening, codec-export, creator-jobs, graphics, feature-videos; ADR roadmap-01, roadmap-02, remaining-closed

### Core timeline edits · foundation
Add, insert, overwrite, move, nudge, trim, slip, roll, split, delete, lift, close gaps and duplicate.
- pages: editing/how-edits-work, editing/add-clips, editing/insert-and-overwrite, editing/move-clips, editing/nudge-clips, editing/trimming, editing/timing-section, editing/slip-and-roll, editing/splitting, editing/delete-clips, editing/close-gaps, editing/duplicate-clips, editing/enable-picture-and-sound, getting-started/refused-edits
- tools: add_clip, insert_clip, overwrite_clip, move_clip, trim_start, trim_end, slip, roll, split, delete, ripple_delete, ripple_delete_range, lift_range, close_gap, insert_time, duplicate, set_enabled
- menus: Insert at Playhead, Overwrite at Playhead, Split, Delete, Ripple Delete, Close Gap, Duplicate, Trim Start to Playhead, Trim End to Playhead
- decisions: foundations, deepening; ADR roadmap-02, roadmap-07

### Copy, paste and Paste Attributes · standard
Copy clips between places and projects, and paste one clip's settings onto others.
- pages: editing/copy-and-paste, editing/paste-attributes
- tools: paste, paste_attributes
- menus: Copy, Cut, Paste, Paste Attributes
- decisions: deepening

### Split at Shot Changes · standard
Cut a clip wherever its picture changes shot.
- pages: editing/split-at-shot-changes
- tools: split_at_shots
- menus: Split at Shot Changes
- decisions: creator-jobs (CJ-28, CJ-29 in creator-jobs-2; CJ-24, the detector, in creator-jobs-1b), deepening (#427, #791); spec §7.9j; #428, #862, #866

### Nests · standard
Fold clips into one clip with a timeline of its own, open it, and share or separate its copies.
- pages: editing/nests, editing/inside-a-nest, editing/nest-copies, mcp/nests
- tools: nest, unnest, set_scope
- menus: Nest, Un-nest, Open Nest, Close Nest
- decisions: no series of its own (spec §4.4, §5.2, §5.3, §6a, §6b, §7.9, §9); deepening (#536, #739, #791, #841); audio (AU-91, AU-102, AU-104, AU-150, AU-155); grading (GR-6); mattes (MT-5); ADR roadmap-01, roadmap-02, roadmap-05, remaining-closed; #680, #876, #877

## Canvas and layers

### Picture layout on the canvas · foundation
Select, move, scale, rotate and crop a picture; opacity, corner radius, snapping and safe areas.
- pages: canvas/select-on-canvas, canvas/move-scale-rotate, canvas/canvas-snapping, canvas/safe-areas, canvas/crop, canvas/picture-tab, canvas/transform, canvas/corner-radius
- tools: set_video
- menus: Safe Areas
- decisions: no series of its own (spec §4.1, §4.2, §4.3b, §5.3, §5.4, §6e); chrome-inspector-keys (CI-9, CI-16, K-5..K-7); deepening (#524, #535, #536); deepening-8 (#781)

### Blend modes · standard
How a picture mixes with what is behind it.
- pages: canvas/blend-modes
- decisions: no series of its own found (mentions in mattes, creator-jobs-9b)

### Backgrounds · standard
Put a colour, a picture or a blurred copy behind a clip that does not fill the canvas.
- pages: canvas/backgrounds
- tools: add_background, add_blurred_background
- menus: Add Background, Add Blurred Background, Solid Color, Image…
- decisions: spec §6b (add_background, add_blurred_background), §9, §5.3; deepening (D4-4), deepening-6 (#825), deepening-7 (#827, #735); CO-20 (creator-jobs-3b), CO-52 (creator-jobs-5), CU-113 (creator-jobs-8), CO-92 (creator-jobs-8b), VR-25 (creator-jobs-9), AU-96 (audio-3), #487 (hdr-3); ADR roadmap-02, core-file-history; #705; #872

### Matte tracks · standard
A track that cuts the shape of the track behind it.
- pages: canvas/matte-tracks, canvas/mattes-in-nests
- menus: Matte
- decisions: MT (mattes); ADR mattes

### Film in 3D · headline
Film any picture as a card in 3D space, with a camera that moves, depth of field, light and bloom.
- pages: canvas/film-in-3d
- tools: add_camera_action
- menus: Film in 3D, Aim 3D Camera
- decisions: ST (stage-3d), deepening (#735, #752); ADR stage-3d; deepening-8 (#758, #772)

## Text and shapes

### Text clips · standard
Titles and labels: font, style, outline, backdrop, box, presets, reveals, and editing on the canvas.
- pages: text-and-shapes/text-clips, text-and-shapes/text-style, text-and-shapes/edit-text-on-canvas, text-and-shapes/text-presets, text-and-shapes/text-outline-and-backdrop, text-and-shapes/text-box, text-and-shapes/text-reveal, text-and-shapes/fonts
- tools: add_text_clip, set_text
- decisions: foundations, chrome-inspector-keys (CI-5), chrome-inspector-keys-2 (K-2, K-3, CI-19), word-captions (W-5), creator-jobs-11 (VR-41), deepening-8 (#779), graphics (G-16), stage-3d (ST-15); spec §4.2, §4.3d, §5.2b, §6b, §6e, §7.3; ADR roadmap-02, roadmap-08

### Shape clips · standard
Rectangles, ellipses, lines and arrows, with fills, strokes and gradients.
- pages: text-and-shapes/shape-clips, text-and-shapes/shape-settings, text-and-shapes/lines-and-arrows, text-and-shapes/gradients
- tools: add_shape_clip, set_shape
- decisions: foundations ("Text and shapes are described, not rasterized"), chrome-inspector-keys (CI-9, CI-13, CI-16, CI-18, CI-19), precision-3 (PR-16; PR-17 withdrawn by PR-19), precision-4 (PR-21), deepening-7 (#740, #778); spec §4.2, §4.3d, §4.4, §5.2b, §5.3, §6b, §6e; ADR roadmap-02 (phase 6), milestones-record; #665

## Effects

### Chroma Key · standard
Remove a green or blue screen.
- pages: effects/chroma-key
- decisions: deepening

### Remove Background · headline
Cut a person out of ordinary video with no green screen.
- pages: effects/remove-background
- tools: analyze_cutout
- menus: Remove Background
- decisions: CO-1..CO-46 and CO-100..CO-109, less CO-50..CO-56 (creator-jobs-3, -3b, -4, -4b, -5, -12, -14); #438 (creator-jobs-13); #540 (chrome-inspector-keys-2); #726, #772, #831 (deepening); road map creator-jobs (open); ADR effects-survey (E9); #432, #439

### Text Behind Subject · standard
Put a title behind the person in the shot.
- pages: effects/text-behind-subject
- tools: text_behind_subject
- menus: Text Behind Subject
- decisions: CO

### Shadow and reflection · standard
A drop shadow or a mirrored reflection under a picture.
- pages: effects/shadow, effects/reflection
- decisions: deepening

### Filters · standard
Blur, sharpen and the other picture filters.
- pages: effects/filters
- decisions: deepening; ADR effects-survey

### Spotlight and Obscure · standard
Draw the eye to a region, or blur or pixelate one.
- pages: effects/spotlight, effects/obscure
- decisions: no series of its own (spec §4.2, §4.3b, §5.2, §5.3, §5.4, §6e); chrome-inspector-keys-2 (CI-16); deepening-6 (#724, #725); deepening-7 (#827); deepening-8 (#781); #712 (owner 2026-12-30); ADR roadmap-02, milestones-record; #868

### Hide While Silent · standard
Show a picture only while its sound is speaking.
- pages: effects/hide-while-silent
- decisions: creator-jobs-8b

## Motion

### Actions · headline
Animate almost any setting over a stretch of a clip, as a band on the clip's action lane.
- pages: motion/actions, motion/what-can-animate, motion/add-an-action, motion/select-an-action, motion/edit-an-action, motion/change-an-action, motion/action-lane, motion/how-edits-move-actions
- tools: add_action, set_action, set_action_end, remove_action
- menus: Add Action
- decisions: CI (chrome-inspector-keys), effects-motion (R5-4), deepening (#535, #723, #740), graphics (G-34, G-40..G-43), audio (AU-80, AU-85..AU-88), stage-3d (ST-9), speed-ramps (SR-10, SR-22); spec §2, §5.4, §6c; ADR roadmap-09, roadmap-07, roadmap-05; deepening-8 (#771, #772)

### Zoom to Region · standard
Zoom the picture into a chosen region and back.
- pages: motion/zoom-to-region
- tools: add_zoom_action
- menus: Zoom
- decisions: no series of its own found (mentions in stage-3d, deepening-7)

### Motion presets · standard
Ready-made entrances, exits and moves.
- pages: motion/motion-presets, motion/entrances-and-exits, motion/during-presets
- menus: Motion
- decisions: effects-motion, deepening

### Motion blur · standard
Blur that follows a picture's movement.
- pages: motion/motion-blur
- decisions: CU (creator-jobs-8, -9b)

### Transitions · standard
Dissolves, wipes and the other transitions between two clips.
- pages: motion/transitions, motion/transition-styles, motion/add-a-transition, motion/transition-settings
- tools: add_transition, set_transition, set_transition_duration, set_transition_style
- menus: Transition
- decisions: R5-1..R5-3 (effects-motion), the overlap rule (foundations), #88, #175, D7-2 (deepening), #427 (deepening-5), #601 (deepening-6), #768 (deepening-7), AU-115 (audio-4), MT-8 (mattes), GR-6 (grading); ADR roadmap-05, roadmap-01, effects-survey

## Speed

### Clip speed · standard
Play a clip faster or slower, fit it to a length, stretch it, and keep or drop its pitch.
- pages: speed/overview, speed/change-speed, speed/fit-to-duration, speed/speed-section, speed/rate-stretch, speed/keep-pitch, speed/sound-at-high-speed
- tools: set_speed, rate_stretch
- menus: Speed…
- decisions: deepening (D4-3, D4-6), deepening-2 (#190, #211, #212), deepening-7 (#722, #746, #832), deepening-8 (#774), SY-26, SY-37, SY-39, SY-41, SR-19, SR-21, SR-28, AU-94, CI-3; ADR roadmap-07; #590, #862, #871

### Speed ramps · headline
A clip's rate changes over time while the clip keeps its place.
- pages: speed/speed-ramps, speed/make-a-ramp, speed/build-a-ramp, speed/edit-a-ramped-clip, speed/ramp-audio, speed/captions-and-speed
- tools: add_speed_ramp
- menus: Speed Ramp…
- decisions: SR (speed-ramps); ADR speed-ramps; deepening-8 (#774)

### Retime Range · standard
Speed up or slow down one stretch of the timeline.
- pages: speed/retime-range
- tools: retime_range
- menus: Retime Range…
- decisions: CU-90

### Reverse · standard
Play a clip backwards.
- pages: speed/reverse
- tools: set_reversed
- decisions: precision-2 (PR-7, PR-10), deepening (D4-6, #726, #734, #841, #743 (f)), grading-3 (GR-16), grading-3b (GR-22, GR-23), audio (AU-94), creator-jobs (CJ-51), speed-ramps (SR-12), foundations ("Speed and pitch"); spec §4.3b, §5.2a, §5.6, §6, §7.8; ADR roadmap-01, roadmap-07, precision-2; #274, #873

### Freeze frame · standard
Hold one frame as a still.
- pages: speed/freeze-frame
- tools: freeze_frame
- menus: Freeze Frame
- decisions: "Freeze frame keeps sync" (foundations), SR-18 (speed-ramps-2), CU-30, CU-32 (creator-jobs-2), AU-55 (audio-2), #427 (deepening-5), #739, #740, #768 (deepening-7); spec §6b; ADR roadmap-05, roadmap-07; #710; #874

## Audio

### Clip volume, fades and pan · foundation
A clip's volume and volume line, fades, crossfades, pan, channels, and animating sound.
- pages: audio/how-audio-works, audio/sound-tab, audio/volume, audio/volume-line, audio/animate-sound, audio/fades, audio/crossfades, audio/pan-and-mono, audio/channels
- tools: set_audio
- menus: Mute Audio
- decisions: AU (audio); ADR audio

### Normalize and loudness · standard
Bring a clip or an export to a target loudness, and read loudness live.
- pages: audio/normalize, audio/level-meter, audio/loudness-meter, export/loudness
- tools: normalize_clip
- menus: Normalize, Loudness Meter
- decisions: AU (audio: AU-4, AU-10..AU-17, AU-24, AU-25, AU-27, AU-28; audio-2: AU-64, AU-65; audio-3: AU-70..AU-78; audio-4: AU-154, AU-159; audio-5: AU-160 on, bar AU-162 and AU-166); ADR audio, roadmap-02

### Enhance Voice · headline
One command that makes a spoken recording sound finished.
- pages: audio/enhance-voice
- tools: enhance_voice
- menus: Enhance Voice
- decisions: AU (audio-2: AU-60..AU-65, AU-67, AU-68, AU-69; audio-4: AU-150, AU-159; audio-5: AU-162, AU-167..AU-169); CI-10 (chrome-inspector-keys); ADR audio; #590

### Clip sound tools · standard
Voice Isolation and noise reduction, the fixed chain (hum removal, gate, de-esser, EQ, leveler,
compressor, limiter) and the voice effects: what Enhance Voice sets for the person, by hand.
- pages: audio/voice-isolation, audio/noise-reduction, audio/hum-removal, audio/gate, audio/de-esser, audio/eq, audio/leveler, audio/compressor, audio/limiter, audio/voice-effects
- menus: Voice
- decisions: AU (AU-50 on for voice isolation; #123 for voice effects)

### Match Audio · standard
Make one clip sound like another.
- pages: audio/match-audio
- tools: match_audio
- menus: Match Audio…
- decisions: AU-128

### Ducking · standard
Lower music under speech, by level or by the speech itself.
- pages: audio/ducking, audio/duck-by-speech
- tools: set_media_speech
- decisions: AU-110 on (audio-4)

### Detached audio and J- and L-cuts · standard
Separate a clip's sound from its picture, rejoin them, and let one lead the other across a cut.
- pages: audio/detach-and-attach, audio/j-and-l-cuts
- tools: detach_audio, attach_audio
- menus: Detach Audio, Attach Audio
- decisions: AU

### Track mixing and stems · standard
Mute, solo, volume, pan, compressor and limiter per track, and tracks exported as separate files.
- pages: audio/mute-and-solo, audio/track-volume-and-pan, audio/track-dynamics, export/stems
- menus: Solo, Mix…
- decisions: AU

### Synchronize Audio · headline
Line up separately recorded sound and cameras by what they heard.
- pages: audio/synchronize-audio, audio/weak-sync-matches
- tools: sync_audio
- menus: Synchronize Audio
- decisions: audio-sync (SY-1..SY-22, SY-28..SY-34), speed-ramps (SR-20, SR-28), deepening (#737, #738); ADR audio-sync

## Clean-up and transcript

### Clean-up cuts · foundation
How a command that removes many stretches at once cuts, ripples and is undone.
- pages: cleanup/how-cleanup-cuts-work
- tools: ripple_delete_ranges
- decisions: TR-12, deepening (#427, #601)

### Remove Silences · headline
Take the dead air out of a spoken recording in one pass.
- pages: cleanup/remove-silences, cleanup/voice-or-level
- tools: detect_silence
- menus: Remove Silences…
- decisions: silence; ADR roadmap-04; deepening-8 (#774)

### Remove Filler Words · headline
Cut the ums and uhs, and with the Assistant the false starts.
- pages: cleanup/remove-filler-words, cleanup/filler-transcripts, cleanup/false-starts
- tools: detect_fillers, transcribe_for_fillers
- menus: Remove Filler Words…
- decisions: TR-1..TR-10 (cut-by-transcript); CJ-10, CJ-12 (creator-jobs-2); TX-33 (creator-jobs-4); TX-70 (creator-jobs); AI-7 (assistant); deepening-7 (#748); deepening-8 (#774, #788, #789, #790); ADR cut-by-transcript

### Edit by transcript · headline
Read a recording as text, find in it, and cut by deleting words or shortening pauses.
- pages: captions/transcript-tab, captions/transcript-words, captions/follow-the-transcript, captions/find-in-the-transcript, captions/delete-words, captions/shorten-pauses, captions/transcript-keys
- tools: get_transcript, get_timeline_transcript
- menus: Transcript, Find…
- decisions: TX-10..TX-48 but TX-35, and TX-70 not built (creator-jobs); TR-5, TR-11, TR-13, TR-14 (cut-by-transcript); deepening-5 (#521), deepening-8 (#783, #787); ADR cut-by-transcript (get_transcript); road map creator-jobs still open, no ADR

## Captions

### Generate Captions and subtitles · headline
Turn speech into captions on the Mac, as ordinary text clips burned into the picture.
- pages: captions/how-captions-work, captions/generate-captions, captions/what-can-be-transcribed, captions/on-device-transcription, captions/subtitles, captions/edit-captions
- tools: transcribe
- menus: Generate Captions…
- decisions: deepening, W; ADR roadmap-02, roadmap-08; deepening-8 (#766, #791)

### Cloud transcription with AssemblyAI · headline
Better words, speakers and fillers from a cloud service on the person's own key.
- pages: captions/assemblyai-transcription, captions/assemblyai-privacy, captions/assemblyai-key
- decisions: R6 (cloud-captions); ADR roadmap-06; deepening-8 (#784, #785)

### Word captions · headline
Large word-by-word captions for shorts, in five styles, re-laid for a new canvas.
- pages: captions/word-caption-styles, captions/word-caption-looks, captions/restyle-captions, captions/re-lay-captions
- tools: relay_captions
- menus: Re-lay Captions for This Canvas
- decisions: W (word-captions), VR-45; ADR roadmap-08

### Import and export captions · standard
Read and write SubRip and WebVTT files.
- pages: captions/import-captions, captions/export-captions
- tools: import_captions, export_captions
- menus: Import Captions…, Export Captions…
- decisions: foundations, deepening

## Colour

### Grading · standard
Light, colour, wheels and curves on a clip, animated, copied, and compared with the ungraded picture.
- pages: color/color-tab, color/light, color/color-section, color/wheels, color/curves, color/hue-curves, color/animate-a-grade, color/copy-a-grade, color/show-ungraded
- menus: Show Ungraded
- decisions: GR-1..GR-4 (grading), GR-11, GR-12, GR-14 (grading-2), GR-24, GR-25, GR-27, GR-30, GR-32..GR-34 (grading-4), CI-5, CI-6 (chrome-inspector-keys), HD-2 (hdr), FV-49 (feature-videos-3), #722 (deepening-7), #272, #689; ADR grading, grading-2, grading-4; #862, #863

### Looks and LUTs · standard
Built-in looks and the person's own `.cube` files.
- pages: color/looks, color/luts
- menus: Look
- decisions: GR

### Adjustment clips · standard
A clip that grades everything under it.
- pages: color/adjustment-clips
- tools: add_adjustment_clip
- menus: Adjustment Clip
- decisions: GR

### Qualifiers · standard
Grade only a chosen colour range, picked from the canvas.
- pages: color/qualifiers, color/pick-from-canvas, color/show-selection
- menus: Show Selection
- decisions: GR-13, GR-24, GR-28, GR-35, GR-36, GR-38 (grading-2, grading-4), HD-2, HD-13 (hdr, hdr-2), deepening (#730, #781); ADR grading-2, grading-4; #688, #862, #869, #870

### Scopes · standard
Waveform, parade, vectorscope and histogram, in SDR and HDR.
- pages: color/scopes, color/waveform-and-parade, color/vectorscope, color/histogram, hdr/hdr-scopes
- menus: Scopes
- decisions: GR-10, GR-24, HD

## HDR and colour management

### Source colour and camera log · standard
Read each file's colour honestly: HDR sources, camera log, and log from the person's own LUT.
- pages: hdr/how-sources-are-read, hdr/camera-log, hdr/log-luts, hdr/hdr10-peak
- tools: set_media_color
- decisions: GR-15, GR-16 (grading-3), GR-21..GR-23 (grading-3b), GR-37 (grading-4), HD-6, HD-10, HD-12 (hdr), HD-13 (b)..(e), HD-17 (hdr-2), HD-18..HD-22, #487 (hdr-3), #763 (deepening-8); ADR grading-3, hdr; #278

### HDR projects · standard
Edit and deliver in HDR (HLG, HDR10) with an SDR version, and choose how layers blend.
- pages: hdr/dynamic-range, hdr/show-sdr-version, hdr/blending, hdr/export-hdr
- menus: Show SDR Version
- decisions: hdr (HD-1..HD-5, HD-7, HD-9), hdr-2 (HD-13, HD-14, HD-16), hdr-3 (HD-19, HD-20, HD-22), grading-3b (GR-18..GR-20), codec-export (CX-14, CX-15), codec-export-2 (CX-16, CX-17); ADR hdr; #694, #862

### Precision and bit depth · foundation
The picture is worked at 16-bit float and delivered at 10 bits where the format allows.
- pages: hdr/precision, export/bit-depth
- decisions: PR (precision); ADR precision, precision-2

## Graphics

### Motion graphics · headline
Animated graphics as clips: insert one, set its properties, animate them, manage them in a project.
- pages: graphics/what-is-a-graphic, graphics/insert-a-graphic, graphics/graphic-tab, graphics/properties, graphics/size-and-timing, graphics/animate-properties, graphics/copy-properties, graphics/manage-graphics, graphics/video-inside-a-graphic, graphics/graphics-in-exports, graphics/vertical-graphics, graphics/playback-and-memory
- tools: add_graphic_clip, insert_graphic, set_graphic, list_graphics, delete_graphic, rename_graphic, restore_graphic, render_graphic
- menus: Graphic…, Paste Graphic Properties
- decisions: G (graphics … graphics-7, less G-44, G-46, G-47, G-49 and the engine's), VR-42, VR-44 (creator-jobs-11b), PR-13, PR-15 (precision-3), MT-4 (mattes), deepening-5 (#524), deepening-7 (#740); ADR roadmap-10; deepening-8 (#730, #732, #754, #760)

### Bundled graphic templates · standard
The graphics that ship in the app.
- pages: graphics/templates
- decisions: G-44, G-45 (graphics-6), G-16 (graphics), VR-43, VR-44, VR-47 (creator-jobs-11b), CU-80..CU-82 (creator-jobs-7); ADR roadmap-10; deepening-8 (#732, #761)

### Share a graphic · standard
Send a graphic to someone as a file or a link.
- pages: graphics/share-a-graphic
- tools: export_graphic, import_graphic
- decisions: G-46, G-47, G-49

### Graphic modules · headline
A graphic written for the person by the Assistant or an agent, or by hand in JavaScript, with its
own fonts and pictures. Critical to motion graphics: the person Frame Job is for has AI write it.
- pages: graphics/edit-a-module, graphics/write-a-module, graphics/module-api, graphics/fonts-and-pictures, graphics/agents-and-graphics
- tools: write_graphic, get_graphic, graphic_reference, import_graphic_font, import_graphic_asset
- menus: Graphics Reference, Add Font to Graphics…, Add Image to Graphics…
- decisions: G-2, G-3, G-5, G-6, G-11..G-15, G-19 (c) (graphics), G-20..G-25, G-29 (graphics-2), G-31 (graphics-3), G-45 (graphics-6), AI-21 (assistant), PR-15 (precision-3), deepening-7 (#831), deepening-8 (#731, #759); ADR roadmap-10, svg-motion-plan

## Framing and multicam

### Follow Subject · headline
Keep a person in frame as they move, and see who Frame Job found in the picture.
- pages: framing/what-is-found, framing/show-subjects, framing/follow-subject, framing/reframe-clip
- tools: reframe_clip
- menus: Follow Subject…, Show Subjects
- decisions: VR (creator-jobs VR-1, VR-2, VR-4..VR-7; creator-jobs-7 VR-10..VR-16; creator-jobs-7b VR-20..VR-23; creator-jobs-9 VR-24..VR-26, VR-28; creator-jobs-9b VR-27; creator-jobs-10 VR-29; creator-jobs-11b VR-50, VR-51; creator-jobs-12 VR-53, VR-60..VR-63), CJ-20 (creator-jobs-1b), deepening (#735, #746, #772, #832), stage-3d (ST-15), #844; no ADR, the road map designs/creator-jobs.md is open

### Make Vertical Version · headline
Make a vertical cut of a project, reframed on the speaker, with captions and graphics re-laid.
- pages: framing/make-vertical-version, framing/vertical-what-changes, framing/follow-speaker
- tools: make_vertical_version
- menus: Make Vertical Version…
- decisions: VR-3 (creator-jobs), VR-30..VR-37 (creator-jobs-10b), VR-39, VR-40 (f), VR-45 (d, e) (creator-jobs-11), VR-50..VR-52 (creator-jobs-11b), VR-53, VR-54, VR-60..VR-62 (creator-jobs-12), VR-64..VR-66, #459, #460 (creator-jobs-13), deepening-5 (#527, #536), deepening-6 (#743), deepening-7 (#746), AI-7 (assistant); no ADR, road map creator-jobs still open

### Camera layouts · headline
Arrange a camera and a screen side by side, stacked or picture in picture, and switch between them.
- pages: framing/camera-layouts, framing/layout-section
- tools: switch_layout
- menus: Camera Layout
- decisions: CO-60..CO-73 (creator-jobs-8, -8b), chrome-inspector-keys-2 (CI-17, #529, #530), deepening-5 (#524, #535, #536), deepening-7 (#827), deepening-8 (#772); #844

### Switch by Speaker · headline
Cut between cameras by who is talking.
- pages: multicam/set-up, multicam/switch-by-speaker, multicam/switch-settings, multicam/one-microphone
- tools: switch_by_speaker
- menus: Switch by Speaker…
- decisions: SW (creator-jobs SW-3; creator-jobs-8b SW-10, SW-13; creator-jobs-9 SW-20..SW-27; creator-jobs-10 SW-80..SW-88), VR (creator-jobs-12 VR-60 (c)), creator-jobs-13 (#456), deepening (#526, #602, #746, #832), deepening-8 (#769, #772, #774); no ADR, road map creator-jobs open

### Switch Angle · standard
Change which camera shows for a stretch, by hand.
- pages: multicam/switch-angle, multicam/copy-pieces
- tools: switch_angle, copy_pieces
- menus: Switch Angle, No Covering Angle
- decisions: SW

## Recording

### Screen recording · headline
Record a display or a window with system sound and a microphone, and land it on the timeline.
- pages: recording/recorder-panel, recording/record-a-display, recording/record-a-window, recording/voice-overs, recording/system-audio-and-microphone, recording/pause-and-stop, recording/menu-bar-item, recording/where-it-lands, recording/when-it-lands, recording/files-and-formats, recording/permissions, recording/when-a-recording-stops, mcp/record-screen
- tools: record_screen
- menus: New Recording…, Pause Recording
- decisions: recording, creator-jobs (CJ-1, CJ-4, CU-62, CU-100..CU-102, CU-140, #458, #546), audio (AU-68, AU-69), precision (PR-8), assistant (AI-7); ADR roadmap-03; deepening-8 (#760, #791)

### Camera recording · standard
Record a camera alone or beside the screen.
- pages: recording/record-a-camera, recording/camera-beside-the-screen
- decisions: CAM (camera-recording); ADR camera-recording

## Polishing a screen recording

### The recorded cursor · headline
The cursor is recorded as data, so it can be restyled, smoothed or hidden after.
- pages: recording/cursor, recording/cursor-settings, recording/cursor-files
- tools: set_media_cursor, get_cursor_events
- decisions: CU (CU-1, CU-2, CU-4..CU-6, CU-8, CU-10..CU-26, CU-30..CU-43, CU-50..CU-55, CU-114, CU-115, CU-117; creator-jobs, -2, -5, -6, -8, -9b), recording ("Amended by CU-1", "Amended by CU-2"), deepening-8 (#763, #767, #775); road map designs/creator-jobs.md (no ADR yet)

### Auto Zoom · headline
Zoom into where the clicks happened.
- pages: recording/auto-zoom
- tools: auto_zoom
- menus: Auto Zoom…
- decisions: creator-jobs (CU-5, CU-70..CU-77, CU-116, CU-118, CU-101, CU-140, CO-63, CO-80 (d)), deepening-7 (#746, #832), deepening-8 (#772), #844; road map creator-jobs CU7, CU11 (still open, no ADR)

### Shortcut overlays · headline
Show the keys that were pressed.
- pages: recording/record-shortcuts, recording/shortcut-overlays
- tools: add_shortcut_overlays
- menus: Add Shortcut Overlays
- decisions: creator-jobs (CJ-4, CU-1, CU-3, CU-5..CU-7, CU-60..CU-63, CU-80..CU-85, CU-91, CU-100..CU-102); deepening-7 (#744), deepening-8 (#760)

### Speed Up Typing · headline
Fast-forward through the typing in a screen recording.
- pages: recording/speed-up-typing
- tools: speed_up_typing
- menus: Speed Up Typing…
- decisions: CU (CU-91..CU-94, creator-jobs-7b; CU-25, CU-90), deepening (#736, #744, #746, #791, #832); road map creator-jobs CU9b

## Export

### Export · headline
Deliver a movie or a sound file: format, size, rate, quality, range, presets, progress and report.
- pages: export/export-sheet, export/formats, export/h264-and-hevc, export/prores, export/audio-only, export/size, export/frame-rate, export/quality, export/range, export/burn-in-timecode, export/presets, export/progress-and-report, export/what-an-export-includes
- menus: Export…
- decisions: deepening (#337, #378, #470, #477, #531, #727, #746, #755, #756, #832), graphics (G-8, G-17, G-33), precision (PR-3), audio (AU-27, AU-42); ADR roadmap-01, roadmap-02; deepening-8 (#734, #757, #774)

### AV1 and VP9 export · standard
The open codecs, in MP4 and WebM.
- pages: export/av1-and-vp9, export/encoder-speed
- decisions: codec-export (CX-1..CX-16; CX-18 (9) and C6b, the estimate; CX-17 with Transparent and animated exports, CX-18 (1)..(8) with The Export Queue, the HDR rows of CX-14..CX-16 with HDR projects, CX-16 (10) with WebM, Matroska and ffmpeg conversion), deepening-4 (#378); ADR codec-export; #862, #875

### Transparent and animated exports · standard
Movies with transparency, animated GIF and PNG.
- pages: export/transparency, export/gif-and-apng
- decisions: graphics (G-33 the HEVC with Alpha row and the shape test, G-35), codec-export (CX-17), precision (PR-4, PR-8, PR-9, PR-11), hdr (HD-18 (e)), deepening (#470, #486, #504, #754); spec §7.8, §7.8b, §7.8c; ADR roadmap-01, roadmap-02 (phase 7), codec-export (#383)

### The Export Queue · standard
Exports run in a queue while editing goes on; an agent starts one and asks after it.
- pages: export/export-queue, mcp/export
- tools: export, export_status, cancel_export
- menus: Export Queue
- decisions: deepening (#326, #395, #470, #531, #726), CX-18 (codec-export), TIP-4 (tips), G-13, G-17, G-24 (graphics); ADR roadmap-02, codec-export, app-file-history; spec §7.9l, §9; #500

### Save Frame · standard
Save the frame under the playhead as a picture.
- pages: export/save-frame
- menus: Save Frame…
- decisions: precision (PR-4, PR-7, PR-9, PR-11, PR-12, PR-14, PR-20, PR-21), hdr (HD-2, HD-14), grading (GR-4, GR-13), deepening (#685, #841), deepening-8 (#734); spec §7.3b, §9; ADR roadmap-02, app-file-history; #681; #862

## Assistant and agents

### The Assistant · headline
Ask for an edit in words, inside the editor, on the person's own Anthropic key.
- pages: assistant/set-up, assistant/chat, assistant/conversation, assistant/what-it-can-do, assistant/what-it-will-not-do, assistant/stop-a-turn, assistant/context-and-compaction, assistant/privacy, getting-started/ai-and-your-keys
- menus: Assistant
- decisions: AI-1..AI-21 (assistant), SA-2, SA-4, SA-14 (swift-helper), CJ-3, CJ-10..CJ-12 (creator-jobs), TR-5, TR-10, TR-11 (cut-by-transcript), deepening (#40, #326), PR-25 (precision); ADR roadmap-12, swift-helper

### Assistant cost and spend · standard
What a conversation costs, shown as it is spent.
- pages: assistant/cost
- decisions: P (pricing); ADR roadmap-13

### Agent access · headline
Any agent can drive Frame Job: read the project, make every edit, and check the picture.
- pages: mcp/overview, mcp/connect-a-client, mcp/helper-and-socket, mcp/tool-calls, mcp/units-and-ids, mcp/patches, mcp/what-a-call-answers, mcp/typical-session, mcp/get-project, mcp/render-frame, mcp/tools
- tools: get_project, render_frame
- decisions: agent-connection (MC-1..MC-7), deepening (D2-1, D3-1, #21, #525, #734, #763, #841), assistant (AI-2, AI-3, AI-10, AI-12), precision (PR-22, PR-24, PR-25), creator-jobs (CJ-25, CO-6), grading (GR-4, GR-5, GR-10), graphics (G-38), cloud-captions (R6-12); spec §5.1, §5.5, §7.9; ADR roadmap-07, roadmap-14

## The app

### The editor window, inspector and keys · foundation
The window's layout, the inspector and its fields, the menus, keys and typing.
- pages: getting-started/editor-window, getting-started/inspector, getting-started/inspector-fields, getting-started/keys-and-typing
- menus: File, Edit, Insert, Clip, Track, Mark, View, Window, Help, Frame Job, Hide Inspector, None, Clear Menu, Minimize, Bring All to Front, Hide Frame Job, Hide Others, Show All, Quit Frame Job, About Frame Job, Settings…, Frame Job Help
- decisions: spec §3, §9; SH, K-1, K-4..K-6, CI-5, CI-7, CI-9, CI-10, CI-15 (chrome-inspector-keys); AI-14 (assistant); TX-20 (creator-jobs); G-48 (graphics); #746, #749 (deepening); ADR roadmap-09; handoffs chrome, sharp; deepening-8 (#730, #658, #758, #772, #777); PUB-14 (publishing)

### Install and updates · foundation
What Frame Job needs, how it is installed, and how it updates itself.
- pages: getting-started/requirements-and-install, getting-started/updates
- menus: Check for Updates…
- decisions: PUB (publishing)

### Contribute · standard
A voluntary contribution, asked for rarely.
- pages: reference/contribute
- decisions: TIP (tips)

## Reference pages (not features)

Pages that list or teach across features; they follow the features and carry no decisions of their own.
- pages: getting-started/first-edit, getting-started/core-concepts, mcp/tools-set-video, mcp/tools-clip-properties, mcp/tools-animation, mcp/tools-tracks-and-markers, mcp/tools-set-audio, mcp/tools-clean-up, mcp/tools-captions, mcp/tools-analysis, mcp/tools-framing, mcp/tools-multicam, mcp/tools-graphics, mcp/tools-graphic-files, reference/menus, reference/clip-menu, reference/keyboard-shortcuts, reference/gestures, reference/context-menus, reference/settings, reference/remembered-choices, reference/file-locations, reference/file-formats, reference/limits, reference/troubleshooting, reference/glossary, reference/open-source

## Decision series with no feature

Not product features, so no brief: `dev-tools` (V), `rename` (NM), `feature-videos` (FV), and the
build side of `swift-helper` and `publishing`.
