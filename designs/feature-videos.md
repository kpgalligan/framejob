# Road map "feature-videos": videos that explain Frame Job's features

- **Status:** draft, 2026-12-07. Nothing is built. Waiting on the owner's footage (below) before
  the first take; the demo driver (FV1) does not need it.
- **Goal:** a set of feature videos in the style of Doctored's (`~/devel/doctored`,
  `designs/demo-video-driver.md`, `scripts/demo-video/STYLE.md`): a title card, motion-graphics
  explainer beats, the feature used in the app by the app itself from a script, narration by the
  house voice, an outro. Every problem a take or an assembly meets is filed as a GitHub issue.
- **Template:** Doctored's pipeline, which recorded 56 videos and filed about 265 issues in five
  batches (2026-12-05..07).

## Owner decisions (2026-12-07)

- **Workflows:** batches run as Workflows, one subagent per video, one take at a time.
- **Cloud spend:** up to $20 in all, for the AssemblyAI and Anthropic calls the takes make
  (Remove Filler Words, cloud captions, the Assistant). Each run's dollars are reported. The
  narration (ElevenLabs) is the owner's subscription and is counted in characters, not here.
- **Hosting:** a Bunny Stream library of Frame Job's own (the owner makes it), not Doctored's.
- **Footage:** the owner records the clips listed under "Footage the owner records"; stock and
  synthetic material cover the rest.

## Keys and accounts

- **Anthropic and AssemblyAI:** already saved in Frame Job's Settings (the files under
  `~/Library/Application Support/Frame Job/`). A take lends COPIES to its own private folder
  through `-RCSecretFolder` and deletes them afterwards; no script prints, moves or edits them.
- **ElevenLabs:** the narration reuses the Keychain item Doctored's pipeline reads (service
  `doctored-demo-video`, account `elevenlabs`). Its key may not read the subscription endpoint
  (HTTP 401 there, 2026-12-07), so the characters left are checked on ElevenLabs' dashboard. About
  50 videos need roughly 50–75k characters with retakes.
- **Bunny Stream:** Keychain service `framejob-demo-video`, account `bunny-library` (the Video
  Library ID, not secret) and account `bunny-stream-key` (the library's API key, entered at a
  prompt so it is never on a command line).

## How Frame Job's videos differ from Doctored's

1. **No demo driver yet.** Doctored's (`DemoDriver*.swift`, about 2,600 lines) is ported: the
   event posting, dispatch clock and log as they are; targets for an editor: a clip by name, a
   clip's edge, a track at a time, the ruler and playhead, inspector tabs, sections and fields, a
   point in the viewer in canvas coordinates, a media item, a transcript word, the action lane.
2. **Frame Job records Frame Job.** The app under test is a renamed copy of the tree's Release
   build (`com.kgalligan.FrameJob.demo-video`); a second instance records and assembles. The
   recorder excludes applications by bundle identifier, so the copy is recorded; the first take
   confirms it. Bugs met in the assembling instance (cursor files, auto zoom, graphics,
   captions, export) are Frame Job's too and are filed the same way.
3. **Sound is part of the demo.** The take's system audio is kept as its own track. A "listen"
   beat stops the narration and brings that track up (before and after Enhance Voice, say);
   elsewhere it is muted.
4. **Footage, not photos:** below.
5. **One take lock for the machine.** Doctored's and Frame Job's takes share one lock, so no two
   ever record at once.

## Phases

- **FV0 — Set-up.** This road map and its §11 decisions; the pipeline copied into
  `tools/demo-video/` (builder, voice, music, catalog, cursor file, pages, publish) with `fj-`
  graphics and Frame Job's wordmark on the title and outro cards; output and footage outside the
  tree in `~/devel/framejob-videos/`.
- **FV1 — The demo driver** (litecode): the common steps and the editor targets, a background
  check, one prototype take.
- **FV2 — Two pilots**, reviewed by the owner: `first-edit` (timeline targets) and
  `grading-basics` (inspector and viewer).
- **FV3 — Batches** of 8–14 videos as Workflows, from the list below, ranked in a backlog issue.
- **FV4 — The site:** a Videos section on `docs/site` (Doctored's `pages.py` and `Video.astro`,
  same design system), uploads to Bunny Stream.
- **Close:** the ADR, the archive, issues for what is left.

## Filing what the videos find

Every brief asks for app and UX problems, assembly-instance bugs, and every sheet or panel taller
than the recorded content (720 pt by default). A filer step searches the open issues, then files
one issue per problem with `ai-drafted`, `low-priority` (unless urgent by the root CLAUDE.md's
rule) and `feature-video`: what the take did, what happened, what was expected. A small, clear
fix, or one that blocks a video, is made in the batch through litecode; the rest stays filed.

## Footage the owner records

Put each file in `~/devel/framejob-videos/footage/` under its ID (`F1.mov`, `F1-rode.wav`, …);
the pipeline renames nothing else and never publishes a source file. Landscape on a tripod unless
a row says otherwise. Keep house numbers, mail and family members out of the frame unless you mean
them to be public. Two sessions cover the required clips: one at the desk (F1, F2, F3, F9, F6 if a
plain wall works) and one outdoors (F5–F8).

| ID | Required | Camera and settings | What should be in it | Used by |
|---|---|---|---|---|
| F1 | yes | iPhone 18 Pro, 4K 30 fps, HDR Video off; the RØDE recording its own file at the same time (start it a few seconds before the camera; no clap) | You reading **script A** to the camera, head and shoulders with space on both sides (vertical crops come from it), even light, a tidy background. 60–90 s. | tour, first edit, transcript, captions, graphics, vertical, music and voice, J and L cuts, picture-in-picture, Match Audio, Synchronize Audio |
| F2 | yes | Same set-up as F1, same RØDE file running | The same topic **ad-libbed**, 60–90 s: natural "um"s and "uh"s (a few of each), one restarted sentence ("So the — sorry, let me say that again. The first thing…"), two pauses of 3–4 s where you look at notes. | Remove Filler Words, Remove Silences, the Assistant |
| F3 | yes | GH5 in **V-Log L**, 4K 30p, its own microphone on, 30–45° to the side, running through F1 and F2 | The second angle of F1 and F2. | Synchronize Audio, multicam, camera log and LUTs |
| F4 | optional | One camera per person, or one wide; a mic per person if you have two | Two people at a table chatting, turns of about 10 s, about 60 s. Without it the Switch by Speaker video is dropped. | Switch by Speaker, camera layouts |
| F5 | yes | iPhone, 4K 30 fps, HDR off | Outdoors, wide: a person walking left to right across the frame (15 s), then walking towards the camera (10 s). Anyone; faces can be small. | Follow Subject, Make Vertical Version |
| F6 | yes | iPhone, 4K 30 fps, HDR off | A person standing still, waist up, against sky or a plain distant background, with room above the head for a big title; 10 s still, then a slow turn. | text behind the subject, remove background, mattes |
| F7 | yes | iPhone at its defaults (**HDR on**) | A bright sunny scene: sky, glints or reflections, deep shade. Three shots of 10 s, one a slow pan. | HDR |
| F8 | yes | iPhone, **Apple Log** (ProRes Log) | The same scene as F7, three shots of 10 s. | camera log and LUTs |
| F9 | yes | three recorders, same room | **Script C** read three times: (a) the MacBook's built-in microphone at arm's length in a bare, echoey room; (b) the iPhone's Voice Memos near a noise (running tap, fan, kitchen); (c) the RØDE, close. | Enhance Voice, Normalize, noise reduction, voice isolation, Match Audio, voice-over |
| F10 | yes | iPhone, **4K 120 fps** (normal video, not Slo-mo) | Motion: someone jumping or running, a dog, a splash, a thrown ball, passing traffic; 3–4 shots of 5–10 s. | speed ramps, reverse, freeze frame |
| F11 | optional | iPhone, 4K 30 fps, HDR off, a little underexposed | One strongly coloured object (a red jacket, a yellow door) with sky and skin in the frame, two shots of 10 s. Stock stands in without it. | grading, qualifiers, hue curves |
| F12 | optional | any | You in front of an evenly lit green or blue cloth, gesturing, 15 s (S-KEY1 in `samples/README.md` would serve). Stock stands in without it. | chroma key |

**Script A** (F1, about 70 s):

> Hi there. Here are three quick ways to make your voice sound better when you record at home.
> First, get close to the microphone. About a hand's width away is plenty. The closer you are,
> the less of the room it hears. Second, pick a soft room. Curtains, a sofa, a rug: anything that
> stops your voice bouncing off bare walls. A closet full of clothes makes a great booth. Third,
> record a few seconds of silence before you start talking. That gives your editor a clean sample
> of the room's noise to take out later. That's it: get close, go soft, and leave a little
> silence. See you next time.

**F2's topic:** how you plan a short video, ad-libbed.

**Script C** (F9, about 25 s):

> This is a test of three microphones in the same room. The quick brown fox jumps over the lazy
> dog. She sells seashells by the seashore, and those S sounds are hard on a microphone. One,
> two, three, four, five.

## Material the pipeline makes

- **S1, B-roll:** 8–10 stock clips (city, nature, people, food) from Pexels, credited in
  `footage/CREDITS.md` as Doctored's photos are.
- **S2, a montage with hard cuts:** stock clips joined end to end, for Split at Shot Changes.
- **S3, screen recordings:** Frame Job recording a scratch app driven by a script (typing,
  clicks, shortcuts), with its cursor file, for the cursor, auto zoom, Speed Up Typing and 3D
  videos.
- **S4, the music bed:** synthesized, as Doctored's (no licence).
- **S5, hum and noise:** F9 (c) with a 60 Hz hum and a fan mixed in, for hum removal.
- Stock green screen and a coloured scene when F11 and F12 are not recorded.

## The videos

Long videos run 90–110 s, short ones 30–60 s. "Footage" names the clips above.

### Long

| Slug | What it shows | Footage |
|---|---|---|
| `editor-tour` | The Welcome window, a new project, importing media, the Media tab, tracks, the viewer, the inspector's tabs, playing, the export sheet. | F1, S1 |
| `first-edit` | Cutting a talking head: adding clips, Clip ▸ Split, trimming edges, ripple delete, closing gaps, slip and roll, snapping, undo. | F1, S1 |
| `record-screen` | The recorder panel: a display or a window, microphone and system audio, the camera beside the screen, pause and stop, the recording landing in the project with its cursor kept separate. | live, S3 |
| `cursor-and-zoom` | Polishing a screen recording: the cursor's size, smoothing and click ripples, Auto Zoom, a zoom placed by hand, shortcut overlays, Speed Up Typing. | S3 |
| `edit-by-transcript` | The Transcript tab: transcribing on the Mac, following along, finding a word, deleting words to cut the video, shortening pauses. | F1 |
| `remove-fillers` | Remove Filler Words with AssemblyAI, Remove Silences, cutting a false start. | F2 (cloud) |
| `word-captions` | Generate Captions, word caption looks and styles, editing a word, re-laying, exporting SRT and burning in. | F1 |
| `better-voice` | Enhance Voice, Normalize to −16 LUFS, the loudness meter, the Sound tab's chain (EQ, hum, gate, de-esser, leveller), voice isolation; heard before and after. | F9 |
| `music-and-voice` | Music under a voice: track volume and pan, ducking by speech, fades and crossfades, J and L cuts, exporting stems. | F1, S1, S4 |
| `sync-and-multicam` | Synchronize Audio (the RØDE file to the cameras), a multicam set-up, switching angles while playing, copying pieces. | F1, F3 |
| `switch-by-speaker` | Switch by Speaker and camera layouts (only with F4). | F4 |
| `grading-basics` | The Color tab: Light, the wheels, curves, the waveform and vectorscope, Show Ungraded, copying a grade to other clips. | S1, F11 |
| `log-and-luts` | Camera log found on import (Apple Log, V-Log L), the media's colour setting, looks and a `.cube` LUT. | F8, F3 |
| `secondary-grading` | One colour changed: an adjustment clip, a qualifier with Show Selection, Hue vs Hue and Hue vs Sat. | F11 |
| `hdr` | An iPhone HDR clip: how it is read, the HDR scopes, Show SDR Version, exporting HLG or HDR10 with an SDR version. | F7 |
| `speed-ramps` | Changing speed, a speed ramp on the action lane, keeping pitch, Retime Range. | F10 |
| `animate-with-actions` | The action lane: adding an action, moving, scaling and rotating on the canvas, presets, entrances and exits, zoom to a region, motion blur. | S1 |
| `motion-graphics` | The graphic browser and templates: a lower third and a title, editing their properties, animating one. | F1 |
| `vertical-version` | Make Vertical Version, Follow Subject, reframing a clip, safe areas. | F1, F5 |
| `text-behind-subject` | Text behind the subject, removing a background, a matte track. | F6 |
| `film-in-3d` | Film in 3D: the card, aiming the camera on the canvas, depth of field, the light and bloom. | S3, S1 |
| `export` | The export sheet: presets, formats (H.264, HEVC, ProRes, AV1, VP9), the range, loudness, chapters, the Export Queue. | F1 |
| `assistant` | The Assistant tab asked to tighten a talking head (remove the silences, add captions), its edits on the timeline, its cost line. | F2 (Anthropic) |
| `agents-mcp` | Copy MCP Command, then Claude Code in a terminal editing the open project. | F1, S1 |

### Short

| Slug | What it shows | Footage |
|---|---|---|
| `projects-and-media` | Canvas size and frame rate, importing (WebM too), relinking, consolidating, a new project from a range. | S1 |
| `timeline-basics` | Tracks, track height, hiding and locking, zooming and scrolling, snapping. | S1 |
| `markers-and-range` | Markers, the in and out range, looping. | F1 |
| `split-at-shots` | Split at Shot Changes on a montage. | S2 |
| `j-and-l-cuts` | J and L cuts on linked sound. | F1, S1 |
| `freeze-and-reverse` | A freeze frame and a reversed clip. | F10 |
| `nests` | Nesting clips, editing inside, nest copies. | S1 |
| `picture-in-picture` | Move, scale, crop and corner radius: the presenter over B-roll. | F1, S1 |
| `backgrounds` | A blurred background behind a vertical clip in a landscape project. | F5 |
| `blend-modes` | Blend modes and a light leak. | S1 |
| `text-and-shapes` | A text clip, its style, outline and backdrop, shapes and arrows, a text reveal. | S1 |
| `chroma-key` | Keying a green screen. | F12 or stock |
| `effects` | Shadow, reflection, spotlight, obscuring a face or a plate. | S1 |
| `hide-while-silent` | A camera bubble that hides while nobody speaks. | F1, S3 |
| `voice-over` | Recording a voice-over onto the timeline. | F9 |
| `match-audio` | Match Audio: the phone-microphone clip made to sound like the RØDE. | F9 |
| `hum-and-noise` | Hum removal and noise reduction. | S5, F9 |
| `adjustment-clips` | Grading many clips at once with an adjustment clip. | S1 |
| `scopes` | The histogram, waveform, parade and vectorscope read on one shot. | S1 |
| `save-frame-and-gif` | Saving a frame, exporting a GIF. | S1 |
| `graphic-modules` | Editing a graphic's module in the Graphic tab. | S1 |

## FV1a — the demo driver's core (2026-12-07)

**What landed** (uncommitted in the feature worktree at the time of writing): the switch
`-RCDevDemoDriver YES` and the three dev tools `demo_prepare`, `demo_run` and `demo_status`
(`app/Sources/Demo*.swift`, `AgentServer+DemoDriver.swift`, the rows in
`AgentServer+DevTools.swift`); parsing, the generic targets, the run, the status board and the
dispatch clock; `InspectorSliderControl.demoKnob(at:)` and `demoReading()`,
`AnalysisLane.isIdle` and `ProjectDocumentController.beginOpenPanel`'s open-ahead answer; the
decisions FV-1…FV-12 (spec §11 `feature-videos.md`); §7.9m, the §7.4 row,
`docs/developing.md`'s dev-tools paragraph; and `tools/proof/demo_driver_proof.py` with its
README section.

**The stop, and the owner's decision.** The first build stopped at FV-6: on Apple Swift 6.3.3
(arm64, macOS 26) a closure read out of a stored property through `Mirror` answers garbage when
called. A class holding `let count: () -> Int = { 42 }` gave back a function answering
6930127688 (42 when the same property is boxed into `Any` directly); a struct, a cast inside a
generic and a raw-bytes load gave the same; an `(Int) -> Void` received a garbage argument and a
`() -> NSColor` crashed. So the house checkbox's state, the pop-up's write and the swatch's write
could not be read through `Mirror`; a `choose` of "Milliseconds" had only looked right because
the pop-up maps any index but 0 to it. The owner chose to work around it (2026-12-07):
`OptionControls.swift` stays untouched; the driver reads three strings by `Mirror` (`title`,
`label`, `items`) and calls no closure; `choose` on the house pop-up calls the control's own
`itemPicked(_:)` with a menu item tagged by the index; a house checkbox is clicked without
`state`, and `state` on one fails the run when the step begins (parse sees no view, so this is
the first moment the class is known); `pick` is refused at parse. FV-6, FV-11 and FV-12 were
rewritten before the code.

**Measured.**
- FV-4's activation call: candidate (a), `NSApp.activate(ignoringOtherApps: true)`; `make
  typecheck` kept exactly its four baseline warnings. On the Debug app F1 printed `active` and
  `key` true 0.22 s and 0.08 s after `demo_prepare`. Later the same day the app came active with
  the prepared window not key (AppKit gave key to another of its windows when the activation
  landed; a second `demo_prepare` made it key), so `bringForward` now also makes the window key
  once more on `didBecomeActiveNotification` when the app was inactive; F1 then printed 0.12 s
  and 0.13 s on Debug and 0.27 s on Release.
- `demo_driver_proof.py` whole on the Release app: 20 of 20 rows passed, no `DEFAULTS MOVED`.
  The foreground tier took 21.0 s (bound 45 s); F3 landed opacity 40.000 (a point worth 0.735)
  with `demo_status` answering `running` mid-slide in 0.000 s, and ⌘Z restored 100; F4's four
  parts passed (the house click and `choose` both ways, the house `state` refusal with no step or
  down row, "Burn in timecode" drawn "already on" and "already off"); F8 read 12 logs, 426 rows,
  366 re-timed at dispatch. The first Release run failed B3 and F3: a Release instance reads the
  owner's `com.kgalligan.FrameJob` domain, where Transform (Opacity, Fit to Canvas) is stored
  collapsed; the proof's switched-on launch now pins the inspector shown and Transform open in
  the argument domain, as `docs_bugs_c4_proof.py` does.
- Mutants, each against a Debug app built from a mutated tree copy (about 40 s a build): nine
  CAUGHT — `switch-ignored` (R1–R3), `unread-key-kept` (B2), `activate-unprepared` (B6),
  `reader-renamed` (B7), `selector-renamed` (B7), `post-times` (F8), `menu-ungrouped` (F2),
  `state-always-posted` (F4 (d)), `house-state-read` (F4 (c)). Three of them first scored
  SURVIVED with their row failing for the mutant's own reason, because the table's text did not
  match the row's words (`takes no`, `active`, `posted`); the text was corrected to the row's
  (`started run`, `ACTIVE`, ` 0 re-timed`) and each re-run CAUGHT.
- **`status-on-main` SURVIVED:** with `demo_status` moved off `devOffMainTools`, F3's question
  mid-slide still answered `running` in 0.000 s. A posted slide does not hold the main thread or
  the lane's live-gesture wait, so F3 does not show the off-main claim; the row it shows to be
  missing is one that asks `demo_status` while main is held (a modal loop, such as an alert
  that is up, or a live gesture the lane waits out).
- `make gate` passed.

**Owed:** `pick` (a house swatch's color) and `state` on a house checkbox, each when a video
needs it (FV-6, FV-11); a proof row that asks `demo_status` while main is held (the
`status-on-main` survivor); and FV1b: the editor's targets (clips, edges, tracks, ruler,
playhead, viewer, media items, transcript words, action lane, inspector sections and sub-tabs),
other windows as panels (Export Queue, Settings, Scopes, Preview), a "no sheet" condition, more
job kinds in `idle`, and every `save` and `choose` panel answer at the 14 `beginSheetModal` call
sites.

## FV1b — the demo driver's editor targets (2026-12-07)

**What landed** (uncommitted in the feature worktree): the decisions FV-13…FV-21, FV-9, FV-11
and FV-12 amended (spec §11 `feature-videos.md`); the seam's four tables
(`DemoDriverExtensions.swift`: fifteen target kinds with their sibling keys, `no-sheet`, the
Export Queue and Settings as panels, a section header's state), a throwing
`DemoTargetKind.resolve` and `DemoDrawnDrag`; the core's parse (one kind key and the siblings it
reads, `in` beside `id`, `button`, `slider` and `label`), the one `named` lookup that serves
`slide`, `scroll` and `choose`, and `isOn` asking `states` first; the editor's targets in five
files (`DemoTargets+Timeline.swift`, `+Inspector`, `+Viewer`, `+Content`, `+Grade`); the drawn
media drag; the save answered ahead, taken by the export sheet's commit and Save Frame (a closure
`land` above `beginSheetModal`, the take in a `#if FRAMEJOB_DEV_TOOLS` block); the accessors
`ColorWheelControl.demoPuck(at:)`, `WheelStripControl.demoKnob(at:)` and `MediaRowView`'s
`demoMedia`, `demoName`, `demoDrags`, `demoSelect()`, `demoDrop(on:target:)`; the product's
`TimelineView.mediaDropTarget(atWindowPoint:flags:)`, which `performDragOperation` now calls;
twenty-seven accessibility identifiers (FV-20; the scopes' slots and the transcript's text
already had theirs); FV1a's nits 1, 3 and 4 (`choose` fails its step on a throw, both notes
ahead cleared when a run ends, a bad `start` refused in its own sentence); §7.9m, §7.4,
`docs/developing.md`; and `tools/proof/demo_targets_proof.py` with its README section, and
`demo_driver_proof.py`'s B2, row keys and nine mutants.

**Measured.**
- `make gate` passed (620 s: names, typecheck, test 346 s, app 256 s; fmt and lint skipped as
  unchanged). `make typecheck` printed exactly its four baseline warnings. After a late proof
  fix (TF11's closing `no-sheet` wait) a second `make gate` passed (246 s, re-running names and
  test), and TF11 and the `save-ahead-untaken` mutant were re-run on the Release app and passed.
- `demo_targets_proof.py` whole on the Release app: 17 of 17 rows passed, no `DEFAULTS MOVED`.
  The foreground tier took 43.3 s (bound 60 s). TB4's three at-once failures ended in 0.010–0.011
  s. TF2's trim landed Alpha's end at 1.5000 s, and 29 of 38 `demo_status` answers came back
  `running` between the drag's `down` and `up`, the slowest in 0.013 s. TF5's action grew
  2.0000 → 2.5333 s against 2.5476 s by the pointer's travel at 42 pt a second (inside a frame).
  TF6 landed the reflection's opacity at 60.000 (a point 0.735) and left Transform's at 1. TF7
  put Box's center at (768.00, 486.00) for [768, 486]. TF8 drew 48 moves between the press and
  the release and landed one clip on track 1 at 15.0 s. TF10 landed the gain push at (0.3000,
  −0.2000) (a point 0.0216) and a master point at [0.75, 0.9000] (a point 0.0034). TF11's PNG
  was complete at the first poll.
- `demo_driver_proof.py` whole on the Release app: 20 of 20 rows passed, no `DEFAULTS MOVED`;
  F1 0.10 s, F8 12 logs, 426 rows, 366 re-timed at dispatch.
- Found on the way, and fixed in the instrument: a JSON 0 or 1 bridges to Swift's `Bool`, so
  `nth` and the number readers test `CFBoolean` instead of `is Bool`; a move on the canvas
  inside a clip's action is held (`refusesHeld`), so TF7 sits at 5.5 s, before Box's action; a
  shape's handles resize its box, not its scale, so TF7 reads the shape's width and height; on
  the Release app (the owner's domain) the inspector's scroll view at 1280 × 720 is 206 pt tall
  against a 292 pt curve plot, and the Reflection section sits below it, so the proof pins the
  Picture and Color sub-tabs' other sections closed in the argument domain, scrolls a section
  into view first (`select_inspector_tab {section}`, a `scroll` to its header), and drags the
  curve's upper half ([0.75] to [0.75, 0.9]).
- Mutants, each against a Debug app built from a mutated tree copy: all ten CAUGHT —
  `status-on-main` (TF2: 10 `demo_status` answers, none `running` between the `down` and the
  `up`, the slowest 3.053 s, so the lane did hold main for the live trim and FV1a's survivor is
  closed), `sibling-kept` (TB2: the run started), `clip-first-match` and `hit-unchecked` (TB4:
  each ran `done` in 0.017–0.018 s), `row-unreflected` (TF1: "Beta is not grabbable there: the
  timeline answers clip 6."), `viewer-view-points` (TF7: the viewer point off screen),
  `scope-unnarrowed` (TF6: the reflection's opacity stayed 35), `section-state-unread` (TF6: the
  header's state step failed as not on screen, nothing posted), `save-ahead-untaken` (TF11) and
  `ahead-kept` (TF12: the cancel found no panel, and `never.png` was written). The first
  `save-ahead-untaken` run scored CAUGHT only by waiting out the file's 30 s bound: the panel's
  `dialog` row had not been logged inside the run's 1 s settle. TF11's run now ends with
  `wait {until: "no-sheet", timeout: 3}`, which holds at once with no panel; the re-run caught it
  in that wait with a `dialog` row naming `NSSavePanel`, and TF11 re-ran on the Release app and
  passed. FV1a's nine mutants' anchor lines were not touched here, so they were not re-run.

**Owed:** the export sheet's save-ahead landing, proved by FV0's first take on the renamed copy
(no proof row presses Export… on the tree's bundle: it writes `FrameJobExportChoice` and counts
toward the contribution reminder); a drag image for the drawn media drag (none shows in a take);
a save ahead at the other two save panels (`CaptionExporter.swift`,
`GraphicBrowserSheetController.swift`) and an open ahead at the open panels (Add Media…, a LUT,
Relink…), each three lines when a video needs it; `pick` on a house swatch and `state` on a house
checkbox (FV-6); the Clip tab's own action lane, a track header and its switches, markers, fade
handles, the volume line, the Preview window as a panel, timeline scroll and zoom steps, a word or
row scrolled out of view, more job kinds in `idle`.
