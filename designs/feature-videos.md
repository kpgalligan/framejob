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
  Since 2026-12-09 it also holds five clips cut from the owner's own iPhone footage
  (`S1-leopard-rocks`, `S1-leopard-trees`, `S1-pigeon` in HLG portrait, `S1-bridge-a`,
  `S1-bridge-b` in 4K SDR), under the owner's rules for footage with people in it: only
  stretches where no face shows, of family or of strangers (a clip with no such stretch is left
  out); the clip's own sound muted; its metadata removed. The same rules hold for any clip added
  later.
- **S2, a montage with hard cuts:** stock clips joined end to end, for Split at Shot Changes.
- **S3, screen recordings:** Frame Job recording a scratch app driven by a script (typing,
  clicks, shortcuts), with its cursor file, for the cursor, auto zoom, Speed Up Typing and 3D
  videos.
- **S4, the music bed:** synthesized, as Doctored's (no licence).
- **S5, hum and noise:** F9 (c) with a 60 Hz hum and a fan mixed in, for hum removal.
- Stock green screen and a coloured scene when F11 and F12 are not recorded.

## The videos

Long videos run 90–110 s, short ones 30–60 s. "Footage" names the clips above. "Status" (2026-12-10):
"made" is cut and waiting for the owner's review (batch 2's were made with the S1 stock clips in place of the
footage named); "needs" names the owner's clips it waits for; any other text is what a video still owes.

### Long

| Slug | What it shows | Footage | Status |
|---|---|---|---|
| `editor-tour` | The Welcome window, a new project, importing media, the Media tab, tracks, the viewer, the inspector's tabs, playing, the export sheet. | F1, S1 | made |
| `first-edit` | Cutting a talking head: adding clips, Clip ▸ Split, trimming edges, ripple delete, closing gaps, slip and roll, snapping, undo. | F1, S1 | needs F1 |
| `record-screen` | The recorder panel: a display or a window, microphone and system audio, the camera beside the screen, pause and stop, the recording landing in the project with its cursor kept separate. | live, S3 | needs S3, a scripted screen recording, not made yet |
| `cursor-and-zoom` | Polishing a screen recording: the cursor's size, smoothing and click ripples, Auto Zoom, a zoom placed by hand, shortcut overlays, Speed Up Typing. | S3 | needs S3, a scripted screen recording, not made yet |
| `edit-by-transcript` | The Transcript tab: transcribing on the Mac, following along, finding a word, deleting words to cut the video, shortening pauses. | F1 | needs F1 |
| `remove-fillers` | Remove Filler Words with AssemblyAI, Remove Silences, cutting a false start. | F2 (cloud) | needs F2 |
| `word-captions` | Generate Captions, word caption looks and styles, editing a word, re-laying, exporting SRT and burning in. | F1 | needs F1 |
| `better-voice` | Enhance Voice, Normalize to −16 LUFS, the loudness meter, the Sound tab's chain (EQ, hum, gate, de-esser, leveller), voice isolation; heard before and after. | F9 | needs F9 |
| `music-and-voice` | Music under a voice: track volume and pan, ducking by speech, fades and crossfades, J and L cuts, exporting stems. | F1, S1, S4 | needs F1 |
| `sync-and-multicam` | Synchronize Audio (the RØDE file to the cameras), a multicam set-up, switching angles while playing, copying pieces. | F1, F3 | needs F1, F3 |
| `switch-by-speaker` | Switch by Speaker and camera layouts (only with F4). | F4 | needs F4 (optional; dropped without it) |
| `grading-basics` | The Color tab: Light, the wheels, curves, the waveform and vectorscope, Show Ungraded, copying a grade to other clips. | S1, F11 | made |
| `log-and-luts` | Camera log found on import (Apple Log, V-Log L), the media's colour setting, looks and a `.cube` LUT. | F8, F3 | needs F3, F8 |
| `secondary-grading` | One colour changed: an adjustment clip, a qualifier with Show Selection, Hue vs Hue and Hue vs Sat. | F11 | needs a retake with the hue curves once the Curves channel picker has a target (#687) |
| `hdr` | An iPhone HDR clip: how it is read, the HDR scopes, Show SDR Version, exporting HLG or HDR10 with an SDR version. | F7 | made |
| `speed-ramps` | Changing speed, a speed ramp on the action lane, keeping pitch, Retime Range. | F10 | needs F10 |
| `animate-with-actions` | The action lane: adding an action, moving, scaling and rotating on the canvas, presets, entrances and exits, zoom to a region, motion blur. | S1 | made |
| `motion-graphics` | The graphic browser and templates: a lower third and a title, editing their properties, animating one; custom graphics are best written by AI agents, over MCP or with the Assistant in the app (owner, 2026-12-08). | F1 | made |
| `vertical-version` | Make Vertical Version, Follow Subject, reframing a clip, safe areas. | F1, F5 | needs F1, F5 |
| `text-behind-subject` | Text behind the subject, removing a background, a matte track. | F6 | needs F6 |
| `film-in-3d` | Film in 3D: the card, aiming the camera on the canvas, depth of field, the light and bloom. | S3, S1 | made |
| `export` | The export sheet: presets, formats (H.264, HEVC, ProRes, AV1, VP9), the range, loudness, chapters, the Export Queue. | F1 | made |
| `assistant` | The Assistant tab asked to tighten a talking head (remove the silences, add captions), its edits on the timeline, its cost line. | F2 (Anthropic) | needs F2 |
| `agents-mcp` | Copy MCP Command, then Claude Code in a terminal editing the open project. | F1, S1 | needs F1 |

### Short

| Slug | What it shows | Footage | Status |
|---|---|---|---|
| `projects-and-media` | Canvas size and frame rate, importing (WebM too), relinking, consolidating, a new project from a range. | S1 | made |
| `timeline-basics` | Tracks, track height, hiding and locking, zooming and scrolling, snapping. | S1 | made |
| `markers-and-range` | Markers, the in and out range, looping. | F1 | made |
| `split-at-shots` | Split at Shot Changes on a montage. | S2 | made |
| `j-and-l-cuts` | J and L cuts on linked sound. | F1, S1 | needs F1 |
| `freeze-and-reverse` | A freeze frame and a reversed clip. | F10 | made |
| `nests` | Nesting clips, editing inside, nest copies. | S1 | made |
| `transitions` | Adding a transition, its style and length: a cross dissolve, a zoom, a push. | S1 | made |
| `picture-in-picture` | Move, scale, crop and corner radius: the presenter over B-roll. | F1, S1 | made |
| `backgrounds` | A blurred background behind a vertical clip in a landscape project. | F5 | made |
| `blend-modes` | Blend modes and a light leak. | S1 | made |
| `text-and-shapes` | A text clip, its style, outline and backdrop, shapes and arrows, a text reveal. | S1 | made |
| `chroma-key` | Keying a green screen. | F12 or stock | needs a green-screen clip (F12 or stock) |
| `effects` | Shadow, reflection, spotlight, obscuring a face or a plate. | S1 | made |
| `hide-while-silent` | A camera bubble that hides while nobody speaks. | F1, S3 | needs F1 |
| `voice-over` | Recording a voice-over onto the timeline. | F9 | needs F9 |
| `match-audio` | Match Audio: the phone-microphone clip made to sound like the RØDE. | F9 | needs F9 |
| `hum-and-noise` | Hum removal and noise reduction. | S5, F9 | needs F9 |
| `adjustment-clips` | Grading many clips at once with an adjustment clip. | S1 | made |
| `scopes` | The histogram, waveform, parade and vectorscope read on one shot. | S1 | made |
| `save-frame-and-gif` | Saving a frame, exporting a GIF. | S1 | made |
| `graphic-modules` | Editing a graphic's module in the Graphic tab, and that a custom one is best written by an AI agent, over MCP or with the Assistant (owner, 2026-12-08). | S1 | made |
| `data-graphics` | The Data & Time templates: a Counter, a Gauge and a Countdown, their properties typed. | S1 | made |
| `social-graphics` | The Social & YouTube templates: a Subscribe button, a Handle tag and an End screen. | S1 | made |
| `screencast-graphics` | The Screencast templates over a screen recording: a Step badge, Keyboard keys and an Arrow highlight. | S3 | made |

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

## FV0 — the feature-video pipeline (2026-12-07)

**What landed** (uncommitted in the feature worktree): the decisions FV-22…FV-34 (spec §11
`feature-videos-2.md`; FV-13, FV-14 and FV-21 amended in place); Doctored's pipeline ported into
`tools/demo-video/`, cut by concern — `take.py` (the screen lock, the idle and input clocks,
`on_signals`, the two renamed copies, `Instance`, key lending, `prepare`, the grant, the
flat-picture and band-level measures, the undo walk), `windows.py`, `spend.py` (the $20 ledger),
`cues.py` (the pure arithmetic and `validate`), `record.py` (the take, the attempts, the clean-up,
`--check`), `assemble.py` (the cut, the listen beats, the export, the tone measure), `build.py`
(the command, `plan`, the report and its findings), `voice.py`, `music.py`, `fjcursor.py`,
`catalog.py` and `screen_lock.py`; `selftest.py` (S1–S12) as a `make test` line; seven `fj-*`
graphics with Frame Job's mark and wordmark paths; `STYLE.md`; `stories/prototype.py`; and two
target fixes in the driver (FV-33: `DemoArgs.whole` refuses a JSON boolean; a `clip` target's
point held clear of the trim edges), with `demo_targets_proof.py`'s three TB2 refusals, two TB3
targets and the mutants `flag-as-whole` and `at-unclamped`. Not here (FV4): `pages.py`,
`publish.py`, the site's Videos section and Bunny.

**Measured** (the prototype, a 35 s short on `proto-bars.mp4`, voiced with `say`, on the tree's
Release app):
- `--check`: 4 beats parsed (each refused at its bogus last step), the 2 non-late targets
  resolved (`{"ruler": 4}`, `{"ruler": 1}`, at 42 pt a second), 5 late steps left out.
- Take 1 failed in its Export beat: the `panel` step answered the save ahead in the beat's first
  run, which ended before the cue's run pressed Export…, and a run that ends clears the note
  (FV-19), so the system save panel showed and Show in Finder never appeared within 120 s; and the
  export sheet is 807 pt tall, 87 pt past the default 720 pt content, so Export… was pressed off
  camera. The story now answers the save in the click's own run (STYLE.md's pitfall) and records
  1440 × 810 pt. Take 2 ran end to end, but the flat-picture measure read nothing (ffmpeg's
  `metadata=print` writes at the info level, which `-v error` hides); it now prints to stdout.
- Take 3, the recorded one: attempt 1 with no input reset; `record_screen` asked for 48 s; beats
  6.2, 3.2, 4.6 and 8.0 s; the history `Split`, `Trim Clip`; the project 2 clips, 6.5 s; the
  Exports folder `prototype.mp4`, 6,064,859 bytes — the export sheet's save answered ahead
  landed on the renamed copy (owed by FV1b); the owner's domain unchanged; the picture `ymin`
  15, `ymax` 236; `audio_tracks` 1. **The renamed recorder recorded the subject**: every still
  shows its window (the recorder leaves out only its own bundle identifier). The assembly took
  18.3 s, its export 11.6 s: HEVC Main 10, 1920 × 1080, 34.93 s, −14.0 LUFS integrated, −2.2
  dBTP; 4 chips, 4 auto-zoom actions over 2 visits, no cut (the Show in Finder wait held 1.12 s,
  under its 1.5 s keep). `record.ASSEMBLY_ALLOWANCE` is set from these: 120 s.
- The listen beat: **the recording's system-audio track was digital silence** (−91.0 dB over all
  48 s) while the subject played the 1 kHz tone (the playhead moved from 1 s, the meter showed a
  level). The Mac's output was muted (`output muted:true`), the host state road map 3's ADR
  records ("a muted output reaches the tap unreliably"). The measure caught it as designed:
  1000 Hz read −91.0 dB inside the span and −46.2 dB outside, the finding `listen-not-heard`.
  The tone's 6 dB pass is owed to a take on an unmuted output. The review's fix pass made a
  listen story refuse a muted output before anything is voiced (`take.output_muted`, FV-30), so
  a muted host is named rather than filed as `listen-not-heard`.
- `--reuse`: the same 34.93 s, 4 chips, no cut and the listen span 18.803–23.396 s; assembled in
  15 s (the export 7 s); its stills exist.
- The findings: `dialog-too-tall` (the export sheet, `ExportSheetController`, 480 × 807 pt,
  taller than the default 720 pt content), filed as
  [#649](https://github.com/kpgalligan/framejob/issues/649) with the new `feature-video` label;
  and the host-state `listen-not-heard` above, not filed (a muted output, not Frame Job).
- Dollars spent: $0 (three ledger lines of $0; the ledger's total unchanged). No ElevenLabs call:
  `voices/` holds only `say` lines.
- FV-33: `demo_targets_proof.py --only TB2,TB3` passed on Debug and on the Release app (TB2 12
  refused by name, TB3 8 runs; no `DEFAULTS MOVED`); `make typecheck` printed its four baseline
  warnings; `DemoTargets+Timeline.swift` is 399 lines. Both new mutants CAUGHT: `flag-as-whole`
  (TB2: `{"clip": true}` started a run) and `at-unclamped` (TB3: "Beta is not grabbable there:
  the timeline answers clip 3's end edge."). The ten earlier mutants' anchors were not touched.
- `selftest.py`: 18 rows (S1–S12, S6 as seven) passed, with no app and no ffmpeg.

**Owed:** a take with the tone heard (an unmuted output, with the owner's agreement); VID-1
(`docs/manual-checks.md`).

## FV2 — the Film in 3D pilot (2026-12-07)

The owner asked for this pilot first ("Start Film in 3D pilot", 2026-12-07), ahead of the two
pilots the phase list names; it is for the owner's review before any batch. Uncommitted in the
feature worktree.

**What landed:** `tools/demo-video/stories/film_in_3d.py` (long; the title, three explainer
beats, eight app beats, the outro) and `tools/demo-video/graphics/fj-stage.js`, the explainer:
a drawn skyline on a card in perspective, projected through the camera `stage_camera.rs`
describes (target, tilt, turn, distance framing × card width × lens ÷ 36 mm), in three scenes:
`card` (the picture flat, then a card, the frame around it transparent, the tracks behind),
`camera` (the stage from above and aside, the camera's sight line, its frame's footprint on the
card and what it films) and `focus` (the tilted card blurring away from its focus as the
f-number falls). Footage `chicago-sunset.jpg` (Kevin Young on Unsplash, Doctored's copy) with its
row in `footage/CREDITS.md`. No Swift, core, graphic or pipeline Python changed. The project is
built in `setup` (the photo filling the canvas for 12 s, named Skyline, a dark plate behind it
from `add_background`); Film in 3D is off when the take starts.

**The app beats** (each on its own code path, named in the story's docstring): Clip ▸ Film in 3D
(nothing changes at the default camera); 3D Camera's Tilt 15°, Turn −30°, Framing 150%;
f-number 1.4; 3D Look's Light Strength 400%, Light Around 150°, Brightness 150%, Bloom 80%;
Clip ▸ Aim 3D Camera and an ⌥-click on the towers, played (a rack focus, "Set 3D Focus"); Aim 3D
Camera again and a drag over the towers, played (the camera glides into a close-up, "Aim 3D
Camera"); Clip ▸ Add Action, a click on its band (which parks the playhead at the action's end,
so the preview shows the end the rows set), Turn 25° and Framing 150% (the camera swings out);
Esc, Transform's Motion Blur 50%, played, and parked mid-move. Left out: Roll, Lens and Depth of
Field's method in the app (time; the explainer's readout shows a lens change), and a nest as one
card (one photo reads the depth more plainly).

**Taken and measured.**
- `--check`: 10 targets resolved, the 18 inspector steps `late` (their sections exist only once
  the clip is selected and filmed), 0 problems.
- A foreground trial before the first take (a scratch script under `screen_lock.py`: the take's
  launch and project, each beat's steps with no cue waits, `snapshot_ui` after each): all eight
  beats `done`, the history exactly the story's 15 edits.
- `--plan` with the house voice: intro 4.6 s, explainer 25.8 s, app floors 65.2 s, outro 5.3 s;
  its estimate said about 125 s ("outside 90–110 s"), the cut came out at 105.6 s.
- Take 1 (attempt 1, after one build refused at its 300 s idle limit while the owner worked):
  103.88 s, no findings. Its stills failed: auto zoom chased the inspector's sliders and the
  ruler's clicks, so beats 2, 4, 7 and 8 showed the inspector or the timeline while the picture
  changed off screen; explain3 ended at f/9.2 (its last mark came late and the ramp ran past
  the clip); the light at 300%, 135° hardly read; two-line captions covered the canvas's foot.
- Take 2: zoom off on the five inspector beats, the light at 400%, 150°, the explainer's ramps
  held to end by 94 % of the clip with a 1.4 s tail, one short sentence per caption. 105.55 s;
  the remaining zoom (beats 1, 5, 6) jumped to the unnarrated ruler click and hid the aim mode's
  hint above the canvas.
- **Take 3, the cut:** every app beat `"zoom": False`. `out/film-in-3d/film-in-3d.mp4`, 105.57 s,
  HEVC 10-bit 1920 × 1080, 27.4 MB, −14.0 LUFS integrated, −2.16 dBTP; attempt 1, no input
  reset; beats 9.1, 9.9, 5.5, 12.1, 8.1, 7.2, 9.2 and 9.3 s; `take.history` the 15 edits (Film
  in 3D, 3D Tilt, 3D Turn, 3D Framing, 3D f-number, 3D Light Strength, 3D Light Around, 3D
  Brightness, 3D Bloom, Set 3D Focus, Aim 3D Camera, Add Action, 3D Turn, 3D Framing, Motion
  Blur); `owner_prefs_changed` empty; no dialogs; `findings` empty; 12 chips, 0 zooms, no cut;
  assembly 32.8 s, its export 18.9 s; $0 (no cloud call; the narration was ElevenLabs'
  characters). No `Frame Job: ` line in any of the three instances' logs.
- Playback in the cut: the 1 s camera move with motion blur changed on 30 of its 30 frames; the
  aim's glide held 2 of about 45 (take 1). No one-frame flash in a whole-cut scan. The take's own
  recording is HEVC Main 8-bit, 3456 × 2234 at 120 fps, about 13 Mbps; its skies show no banding
  at full size.

**Found** (for the batch's filer; none filed here):
- A section pinned closed by a launch argument (`-FrameJobInspectorSection.video.transform
  <true/>`, as STYLE.md's "What the take opens" suggests for a section) re-closes whenever the
  pane is rebuilt after a click opened it, because the argument domain outranks the click's
  write; the foreground trial showed Transform shut itself when the playhead entered an action.
  The story closes Transform with a click instead. A pipeline and STYLE.md matter, not the app's.
- The stage light's sheen adds nothing visible at its defaults (100%, 45°, 35°, 30%) on this
  bright photo at tilt 15°, turn −30°; it read only near the maximum, 400%, around 150°, as a
  milky veil over the card's lower half.
- The aim mode's hint ("Drag a rectangle to aim the camera at it · ⇧ fills · ⌥-click sets the
  focus · Esc to cancel") is a small pill at the top of the preview pane, above the canvas, not
  across the picture as the site's page says; it is easy to miss.
- After Clip ▸ Add Action the playhead stays at the action's start, so camera rows edited for the
  action's end change nothing in the preview until the band is clicked (which parks the playhead
  at the end). Read from the code (`addActionAtPlayheadCommand` against `selectAction(_:on:)`);
  the takes click the band, so no still shows it.
- The 3D Camera section's 14 rows and 3D Look's 10 do not fit the inspector at 1280 × 720 pt;
  the story records 1600 × 900 pt and closes Transform and then 3D Camera to keep each section's
  rows on screen (a target scrolled wholly out of view cannot be named, so a scroll back up would
  not resolve).
- `--plan`'s estimate (cue steps 1 s, every other step 0.9 s on top) ran about 18 % over the real
  cut and warned "outside its 90-110 s" for a video that fit.
- STYLE.md's contact-sheet line fails on this Mac without a font: `montage: unable to read font`;
  `-font /System/Library/Fonts/Supplemental/Arial.ttf` makes it work.

**Owed:** the owner's review of the cut (`out/film-in-3d/film-in-3d.mp4`, the contact sheet
`out/film-in-3d/stills/contact.png`).

**Filed from the pilot (2026-12-08):**
[#650](https://github.com/kpgalligan/framejob/issues/650) the stage light's sheen at its defaults,
[#651](https://github.com/kpgalligan/framejob/issues/651) the Aim 3D Camera hint and its docs,
[#652](https://github.com/kpgalligan/framejob/issues/652) the inspector at 1280 × 720,
[#653](https://github.com/kpgalligan/framejob/issues/653) an action's end edits not shown (read from
code, `unverified`). The section-pinning advice and the `montage` line in `tools/demo-video/STYLE.md`
were corrected by hand. Owed to the pipeline (a small litecode run before the batch): `--plan`
overestimates (about 125 s planned for a 105.6 s cut).

## FV2 — Motion graphics (2026-12-08)

The owner asked for it after the Film in 3D pilot ("Continue with motion graphics", 2026-12-08); a
second pilot for review before the batch. Uncommitted in the feature worktree. The cut is take 6, of
the second round below (the colour beat, the owner's line about AI agents, and the #654 check); the
first round's text describes the story as it was then.

**What landed:** `tools/demo-video/stories/motion_graphics.py` (long; the title, three explainer
beats, eight app beats, the outro) and `tools/demo-video/graphics/fj-graphic.js`, the explainer, in
three scenes: `module` (a module's file, its schema and `render`, beside the frame it draws: a
checkerboard until a lower third slides in as the frame count runs, a strip of five frames lit as
each is drawn, then a drawn valley showing through where the graphic draws nothing), `props` (the
schema's text, colour and number lit on the narration's words, then the inspector's field, swatch
and slider, each changed in turn and drawn in the frame) and `templates` (the 23 templates under
their four categories in the sheet's order, the categories lit, then the Lower third copied into
"your project · graphics/" as `lower-third.js`). Footage `lookout-wall.jpg` (Joshua Earle on
Unsplash, Doctored's copy; 2592 × 1459, filling the canvas at scale 0.7407) with its row in
`footage/CREDITS.md`. No Swift, core, graphic or pipeline Python changed. `setup` places the photo
for 16 s, named Lookout; no graphic is in the project when the take starts.

**The app beats** (each on its own code path, named in the story's docstring): Insert ▸ Graphic…,
the categories Screencast, Social & YouTube and Titles & Text clicked with the preview looping, then
Title card; Insert (a new track above the photo) and a ruler click to 2 s; the title field retyped
"Above the Valley" with Return; the playhead to 4.5 s, Insert ▸ Graphic…, Titles & Text, Lower
third, Insert, the ruler to 6.2 s; Title "Ridge Lookout" and subtitle "Day three, above the
valley"; Clip ▸ Add Action, a click on its band, size 64 → 104 at the action's end, played (the
name grows over one second); the playhead to 10 s, Insert ▸ Graphic…, Data & Time, Bar chart,
Insert; played (the bars grow). **Left out:** changing a colour, which the brief asked for — every
template's colour is an `OptionSwatchControl` and the driver refuses `pick` (FV-6 (c)), so no step
can set one (a STOP item for the orchestrator: the driver's `pick` on a house swatch).

**Taken and measured.**
- `--check`: 6 targets resolved, 16 late steps (the sheet's rows and buttons and the Properties
  rows exist only mid-take), 0 problems.
- A foreground trial (a scratch script under `screen_lock.py`, the take's launch and project, each
  beat's steps with no cue waits): all seven beats of the draft `done`, the history exactly the
  eight edits; every late target resolved (the sheet's rows as `NSTableView row N in a sheet`,
  `graphicbrowser.insert`, `{label: "title", in: "Properties"}` as a 191 × 22 `InspectorNameField`,
  the action band by `nth`, the size slider at 1.567 a point). With the default M track height the
  168 pt timeline showed only the graphics track once the title card landed, so the launch adds
  `-FrameJobTimelineTrackHeight 0` (S), and both tracks show.
- `--plan` with the house voice: intro 4.5 s, explainer 29.0 s, app floors 49.4 s, outro 4.7 s; it
  estimated 114 s ("outside 90–110 s") for a 101.0 s cut.
- Take 1 (attempt 3; two spoiled by the owner's input): 99.69 s, no findings. Its stills: the
  caption at the canvas's foot covered the Insert Graphic sheet's button row, and the "Space · stop"
  chip at the default top left covered the Bar chart's title.
- Take 2 (attempt 1): the sheet beats' captions moved over the sheet's empty lists (y +130), the
  chart beat split in two with its Space chips at the canvas's top right; 100.02 s, clean but for
  the chart beat's end still, taken while the sheet was still fading.
- Take 3, the first round's cut (attempt 3): the chart's Insert held 1.2 s. `out/motion-graphics/
  motion-graphics.mp4`, 100.98 s, HEVC Main 10 1920 × 1080, 20.6 MB, −14.0 LUFS integrated,
  −1.9 dBTP; beats 10.6, 6.6, 7.5, 8.5, 7.6, 11.2, 5.9 and 5.2 s; `take.history` the eight edits
  (Insert Graphic, Graphic title, Insert Graphic, Graphic Title, Graphic subtitle, Add Action,
  Graphic size, Insert Graphic); `owner_prefs_changed` empty; one dialog, the Insert Graphic sheet
  (920 × 568 pt in 1600 × 900, no overflow); `findings` empty; 11 chips, 0 zooms, no cut; assembly
  41 s, its export 18 s; $0. No `Frame Job: ` line in any instance's log. Contact sheet
  `out/motion-graphics/stills/contact.png`. Every app beat is `"zoom": False` (the pilot's lesson);
  no `focus`: a focus centred on an inspector field clamps to the window's right and would crop
  the title card's title and the lower third at the canvas's left, and each result reads large on
  the canvas while the inspector's 11 pt rows draw about 13 px in the cut.

**Found** (for the batch's filer; none filed here; detail and stills in
`out/motion-graphics/notes.md` and `out/motion-graphics/findings/`):
- Every Insert from the Insert Graphic sheet draws the canvas well black for one or two frames
  before the new picture. Corrected in the second round, when all three raw recordings were read
  frame by frame: 9 of 9 Inserts, 25–67 ms each (first written here as "about 17 ms", from two
  Inserts of one recording). No flash was seen at a `set_graphic` edit.
- After Insert the playhead sits on the clip's first frame, where most templates have not entered:
  the Title card shows its bare gradient and the Lower third nothing, so the person sees nothing of
  what they inserted until they move the playhead; the sheet's looping preview of the Lower third
  also starts on an empty checkerboard.
- Every graphic clip reads "{} Graphic" on the timeline until it is named, so a Title card, a Lower
  third and a Bar chart cannot be told apart there.
- The Lower third's Properties rows mix a label and raw keys: "Title", then "subtitle", "accent",
  "size", "boxed", "align".
- The driver cannot set a colour (`pick`, FV-6 (c)): the STOP item above.
- `--plan`'s estimate ran about 13 % over the cut (114 s planned, 101.0 s cut), as the pilot found.

**Filed from the Motion graphics video (2026-12-08):**
[#654](https://github.com/kpgalligan/framejob/issues/654) inserting a graphic flashes the canvas black
for two frames (visible in the cut),
[#655](https://github.com/kpgalligan/framejob/issues/655) nothing visible on the playhead's frame
after an insert, [#656](https://github.com/kpgalligan/framejob/issues/656) every graphic clip reads
"{} Graphic", [#657](https://github.com/kpgalligan/framejob/issues/657) the Lower third's mixed
property labels. Owed before a retake with a colour beat: `pick` on a house swatch (FV-6 (c)'s
refusal lifted now that a video needs it) and the #654 fix; `--plan`'s overestimate (114 s planned
for a 101 s cut) with them.

**Second round: the colour beat, the agent line and the #654 check (2026-12-08).** After FV2a and
the #654 fix (both below), on the rebuilt Release app.
- **"Its colours"**, after the title is typed: `pick` sets the Title card's `from` to `#0b5563` and
  `to` to `#e07a2f` ("Its swatches set the gradient: from teal, to orange."). The gradient, not the
  Lower third's accent, because it changes the whole frame. Two undo steps, "Graphic from" and
  "Graphic to"; both `pick` rows `shown` false.
- **"Your own graphics"**, the closing beat, from the owner's note that custom graphics are best
  made by AI agents, "over MCP or using the Assistant in the app": "A custom graphic is a small
  program too. It's best to have an AI agent write it. Ask the Assistant in the app, with your
  Anthropic key. Or connect your own agent over MCP." It shows a custom graphic,
  `tools/demo-video/graphics/fj-trail.js` (a hike's elevation profile, which no template draws). An
  AI agent wrote it, and `setup` puts it in the project over MCP (`write_graphic` as `trail-map`,
  `add_graphic_clip` at 15.5 s; the photo now runs 21 s), so the chip "Written by an AI agent" is
  what happened. The beat opens Source (`trail-map.js`, with Open in Editor for writing one by
  hand), plays the graphic and opens the Assistant tab, whose own text with no key is "Add your
  Anthropic API key in Settings to use the assistant."; a last chip reads Settings ▸ MCP ▸ Copy MCP
  Command. No turn is sent. It is an app beat and not a fourth explainer because explainer overlays
  come only before the app beats, and the app would not have shown before about 43 s.
- **Trimmed to stay under 110 s:** the template browsing (Screencast and Social & YouTube are no
  longer clicked; Data & Time is, and the line is shorter), the Bar chart's two beats made one with
  no line about its bars, explainer 1 (no longer says a graphic is clear where it draws nothing; its
  picture still shows it), explainer 3 (no longer says "in four categories"), and the Title card's
  insert and title lines.
- `--check`: 9 targets, 19 late steps, 0 problems. `--plan`: 108 s. `selftest.py` 19/19.
- Take 4 was stopped with SIGTERM between attempts, both spoiled by input, so the owner's line could
  go in. Take 5 (attempt 1), 108.36 s: the Bar chart stayed on the canvas through the closing beat's
  first sentence with a chip over its title, and the Assistant tab opened 2.3 s late.
- **Take 6, the cut** (attempt 1, no input): `out/motion-graphics/motion-graphics.mp4`, 108.08 s,
  23.0 MB, −14.0 LUFS integrated, −1.9 dBTP, $0; beats 8.1, 5.9, 6.3, 5.6, 8.3, 7.6, 11.3, 8.5 and
  13.0 s; `take.history` ten edits (the first round's eight, and Graphic from and Graphic to);
  `owner_prefs_changed` and `findings` empty; no dialog overflow; 15 chips, 0 zooms; assembly 91 s,
  its export 42 s; no `Frame Job: ` line. Contact sheet re-made, `catalog.py` run.
- **#654: no black frame is left.** The raw recording `Screen Recording 2026-12-08 at 20.01.23.mov`,
  Insert released at 10.821, 33.407 and 59.403 s. Every decoded frame from 0.1 s before to 0.9 s
  after each was read over the canvas (36, 37 and 51 frames: 10.750–11.500, 33.345–34.187 and
  59.333–60.300 s): at most 0.2 % of the canvas is black in any, and the old picture stands until
  the new one (the photo at 11.1833 and the card at 11.2000; the photo at 59.7667 and the chart at
  59.7833; the Lower third's first frame is empty, so its swap shows no change). All 2,013 frames of
  the recording, and takes 4's and 5's three recordings (2,015, 2,180 and 2,252 frames), hold none
  either, read over a strip of the canvas's left side that the sheet never covers: 12 of 12
  Inserts. The controls on the unfixed takes: the canvas reading is 100 % black for three frames at
  13.717–13.758 s of take 3, and the strip reading finds all 9 of takes 1 to 3's Inserts. Frames:
  `out/motion-graphics/findings/take6-inserts-raw.png`; the first round's cut, with the flashes, is
  kept as `findings/first-round-cut.mp4`.

**Owed:** the owner's review of the cut.

## FV2a — `pick` and the plan's estimate (2026-12-08)

The Motion graphics video's colour beat needs the driver to set a house colour swatch, and both
pilots' `--plan` ran 13–18 % over their cuts. Recorded in spec §11 FV-35 and FV-36, written after
the code so FV-35 could carry step 7's measurement (FV-6 (c), FV-11, FV-12 and FV-34 amended). Uncommitted in the feature worktree.

**What landed:** `pick {target, color: "#rrggbb"}` (`DemoStep`, `DemoStep+Parse`,
`DemoDriverTargets.swatch`, `DemoDriverControls.pick`, `DemoRunPlan.pick`, the schedule's arm and
`demo_run`'s description): the click drawn, the colour set through the `OptionSwatchControl`'s own
press and `NSColorPanel`'s action in one undo group, the panel unbound, ordered out and transparent
first and put away after, key handed back; the `pick` row with `shown` and `was_open` read from the
panel. `OptionControls.swift` is untouched. `cues.step_seconds` reworked and `cues.beat_seconds`
added (a cue places the clock on the narration, a pointer step's glide 0.55 s and its press, `type`
with no glide); `build.plan` estimates each beat with it. The selftest's S2 takes the new seconds
and S13 is new. `demo_driver_proof.py`: B1 and B2's `pick` rows, F9, `PICK_PINS`, six mutants.
§7.9m, §7.4's driver row, `STYLE.md` and `tools/proof/README.md` follow.

**What each run printed:**
- `selftest.py`: 19/19 ok (S13 "beat 23.1500 s, cut 14.6500 s"; S10 "9 modules"). S10 first
  failed on the two pilots' explainer modules, `graphics/fj-graphic.js` and `fj-stage.js` ("Frame
  Job 3D stage"); it now holds every module in `graphics/` to `fj-*.js` with no fixed list, and
  `meta.name` to `Frame Job [A-Za-z0-9][A-Za-z0-9 ]*`.
- `--plan`: Film in 3D "about 106 s" (4.6 + 25.8 + 71.0 + 5.3 − 0.5 = 106.2 s) for the 105.57 s
  cut; Motion graphics "about 100 s" (100.4 s) for the 100.98 s cut. Neither outside 90–110 s.
- `demo_driver_proof.py --only B1,B2,B7,F9` on Debug: 5/5; F9 (a) `tint` "#2a9d8f", one `pick`
  row `shown` false, `was_open` false; (b) one ⌘Z took back the second pick alone, `redo`/`undo`/
  `undo` "Graphic Tint"; (c) "is InspectorSliderControl, not a color swatch." in 0.01 s.
- Mutants (each a tree copy's Debug app): `pick-color-unchecked` CAUGHT (B2: "FA8C32" started a
  run), `pick-any-view` CAUGHT (F9 (c): "a color swatch is not on screen" after 3.02 s),
  `pick-panel-left` CAUGHT (F9 (a): `shown` true and a `dialog` row), `pick-panel-opaque` CAUGHT
  (F9 (a): `shown` true). `pick-unsent` SURVIVED (F9 passed whole): AppKit sends a continuous
  colour panel's action when its colour is set, so the relay writes from `panel.color =` alone;
  recorded in FV-35 and the table's row made an expected survivor. `pick-ungrouped` SURVIVED
  F9 (b) as specified, and again with (b) tried as two picks in one run with nothing posted
  between them (two steps, one ⌘Z took back one): an ungrouped pick in a run-loop block is
  already its own undo step. It is an expected survivor (no ⌘Z row can tell it apart; the pick
  stays grouped per FV-5), and the review's fix pass ran it as one: "SURVIVED, as expected".
  The same pass made `color` refuse a non-ASCII hex digit (`isASCII && isHexDigit`, then
  `UInt32(_:radix:)` with no fallback to black) and re-anchored `pick-color-unchecked`, CAUGHT
  again (B2: "FA8C32" started a run).
- `make gate`: PASS in 713 s (names 2 s, typecheck 12 s with 0 errors and the 4 baseline
  warnings, fmt and lint skipped as unchanged, test 293 s, app 404 s). The first gate had failed
  at `test` on S10 alone.
- `RC_PROOF_APP=release demo_driver_proof.py`: 21/21, the foreground tier 25.1 s of 45; F9 (a)
  `shown` and `was_open` false, (b) "Graphic Tint" through `redo` and two `undo`s, (c) 0.01 s;
  Z1 nothing in either log.

**Owed:** the finding in FV-35 (a click on a second swatch writes its colour into the first) for
the batch's filer; the Motion graphics colour beat and its retake; the CLAUDE.md lines in the
impl notes.

**#654, the insert flash (2026-12-08).** Fixed in the worktree through litecode (`fix-654-insert-flash`):
a `PreviewHold` layer shows the outgoing compositor's last frame across a structural rebuild's item
swap (spec §11 #654 in `deepening-6.md`, §7.6 rule 3, manual check PB-20). On the unfixed tree the
player layer showed no frame for 13–40 ms after each swap; on the fixed tree, on a quiet host, every
gap was covered. `make gate` passed. The recorded probe runs on the final instrument (after the owner
lifted MonitorControl's window shade, under which the player layer redraws about once a second): the
tree 18/18, the three timing mutants caught, the baseline 10/18 with every C row uncovered. Owed: the
review's three small nits (holds the Preview window leaves behind, a landed hold kept by
`begin(nil)`, the hold's frame on a relayout); #654 closes after the Motion graphics retake shows no
flash. Filed from it: [#659](https://github.com/kpgalligan/framejob/issues/659) HLG not held,
[#660](https://github.com/kpgalligan/framejob/issues/660) `invalidate()`/`recompose()` (unmeasured),
[#661](https://github.com/kpgalligan/framejob/issues/661) rapid `setPlayhead` starving the new item.

## FV3 batch 1 (2026-12-08/09)

Ten videos that need none of the owner's footage, made overnight as one Workflow, one agent per
video, each take under the one screen lock. Uncommitted in the feature worktree: ten storyboards
in `tools/demo-video/stories/` and two new explainer and custom graphics, `graphics/fj-actions.js`
and `graphics/fj-forecast.js` (`selftest.py` 19/19 with them). No Swift, core, graphic or pipeline
Python changed. Each photo is an Unsplash photo from Doctored's folder, its row in
`footage/CREDITS.md`; Screencast graphics' `footage/fj-screen.mp4` is three pieces of the Film in
3D take's raw recording, Frame Job's own window only. Another session was building on the host
the whole night (1-minute load up to about 700); each take started at a 1-minute load of 24 or
less.

Every cut: HEVC Main 10 1920 × 1080, −14.0 LUFS, $0 (ElevenLabs narration only, Matilda), no
input, owner prefs unchanged, no `Frame Job: ` line, every still looked at full size, contact
sheet in `out/<slug>/stills/contact.png`, only the cut's raw recording kept. Status: all ten
**clean**.

| Video | Format | Cut | Takes | Shows | Filed from it |
|---|---|---|---|---|---|
| `animate-with-actions` | long | 107.79 s, −1.9 dBTP | 2 | Add Action, the end set on the canvas (scale, move, rotate), Motion presets, Zoom to Region, Motion Blur; three `fj-actions` explainers | #664 |
| `text-and-shapes` | short | 58.08 s, −1.9 dBTP | 2 | T, text on the canvas, Font, Outline and Backdrop, an arrow, a Typewriter reveal | #665, #666, #667, #662 |
| `blend-modes` | short | 41.89 s, −1.8 dBTP | 2 | a radial gradient light leak, Blend Screen and Overlay, Opacity 60 % | #677, #662 |
| `nests` | short | 49.23 s, −2.1 dBTP | 2 | Clip ▸ Nest, the nest scaled and moved, a copy, editing inside, Close Nest | #678, #679, #680, #662 |
| `transitions` | short | 40.41 s, −2.0 dBTP | 2 | Cross Dissolve from the menu, Kind Zoom and Duration 2 s, Push Left | #672, #674, #675, #676 |
| `save-frame-and-gif` | short | 55.53 s, −2.0 dBTP | 3 | Save Frame…, Loop over an in and out range, Animated GIF export | #681, #682 |
| `data-graphics` | short | 55.22 s, −1.8 dBTP | 1 | Counter, Gauge and Countdown, their properties typed | #662, #663, #668 |
| `social-graphics` | short | 54.48 s, −1.8 dBTP | 2 | the four Social & YouTube templates; Subscribe button, Handle tag, End screen | #671 |
| `screencast-graphics` | short | 58.29 s, −2.1 dBTP | 3 | Step badge, Keyboard keys, Arrow highlight over a screen recording, played | #669, #670, #671 |
| `graphic-modules` | short | 56.54 s, −2.0 dBTP | 2 | a custom graphic's Source and Properties, Restore Graphic Version… twice, played | #673 |

`findings` was empty in every report but Save a frame's: the export sheet, 480 × 807 pt in
1600 × 900 (#649). Seen again, not refiled: #655 (Data, Social and Screencast graphics), #656
(Social and Screencast graphics), #657 (Social graphics' Subscribe button and End screen).

**Lessons.** A background render trial over MCP, under the lock, chose each video's values before
any take. One-line caption sentences: four retakes split a sentence that had wrapped onto a sheet or
the timeline. A cue schedule from `cues.beat_seconds` against Matilda's timings kept each step
inside its words; at her pace a first draft ran 64 s, so a short story is voiced before it is
polished. A story that cannot show a step honestly leaves it out (the curve beat, the saved
files).

**Filed** (`ai-drafted`, `low-priority`, `feature-video`; #676 also `unverified`, read in the code):
#662 narrow number fields cut a unit or digit (four videos' reports merged), #663 `snapshot_ui`
misses a cut-off editable field, #664 a cropped clip's corner scale jumps, #665 a new arrow clipped
by its box, #666 Font ▸ Style reads Regular for Source Sans 3 Bold, #667 comments name a Clip ▸ Add
Text item, #668 the Gauge's needle over its label, #669 the Arrow highlight's label meets its box,
#670 its x slider past the title-safe clamp, #671 the Insert Graphic sheet reopens on its first
category (two videos' reports merged), #672 the action lane's hatch over its placeholder, #673 the
action lane's playhead during playback, #674 "Crossfade Sha…", #675 Crossfade Audio for clips with
no sound, #676 the four wipes split, #677 Transform's summary hides blend and opacity, #678 typing
over canvas text, #679 Close Nest's stale selection box, #680 the nest's truncated Blend note,
#681 Save Frame silent on success, #682 "Project rate" for a GIF.

**Not filed.** Settings opens on its MCP pane, whose helper path names the person's home folder
in any capture: deliberate (spec §11 MC-7), a note for videos and help pages. The pipeline's own
problems, owed to the pipeline:
1. The action lane's Start, Length and Curve controls have no label or identifier, so `choose`
   cannot name them; Animate with actions dropped its curve beat.
2. `choose` cannot pick an item of a button's pop-up menu (Add Shape); the take picks Arrow with
   ↓ ×4 and Return, which a toy app showed drives the menu.
3. No story key places a file the take wrote (a saved still, a GIF) in the cut.
4. `assemble.py` places a chip on a `move` step at the beat's next mouse-down, not at the move.
5. `fj-card`'s fixed 300 px label column lets a long label ("Animated GIF") run into its detail,
   and SVG collapses a footer's repeated spaces.
6. `STYLE.md` could warn that the house voice reads "/" aloud (0.64 s on the slash of "In/out").
7. The batch's agents share one scratch folder, and two chose the same subfolder, so one take log
   holds both builds' lines; a brief should name a scratch folder per slug.

`catalog.py`: 13 videos, no page missing.

**Owed:** the owner's review of the ten cuts; the seven pipeline items above; the commit.

## FV3a — four pipeline fixes (2026-12-09)

Items 3–6 of FV3 batch 1's "Not filed" list, recorded in spec §11 FV-37 and FV-38 before the code
(FV-26, FV-29, FV-31 and FV-34 amended). Items 1 and 2 (the driver) are the sibling run's;
item 7 is done. Uncommitted in the feature worktree.

**What landed:**
- A beat's `show {file: "$EXPORTS/<name>", seconds, label, text}` (FV-37): `cues.validate`'s
  show arm; `cues.show_hold`, `beat_end`, `show_span`, `shown_file`, `show_layout`;
  `beat_seconds` and the take (`record_once`) hold a show beat `seconds + 0.2` past its last
  step; `record.keep_exports` keeps the attempt's Exports folder in `work/exports/`; in the cut,
  `Results` and `Result files` tracks (only when a story has a show), the file (a GIF made a
  ProRes `.mov` by `assemble.playable`) over the new `graphics/fj-result.js` plate and scrim,
  both faded 0.3 s; `show<NN>.png`, a show beat's `b` still taken before its show, and
  report.json's `shows`.
- A step's chip at its own step (`cues.chip_time`), every chip ended 0.15 s before the next
  show; `fj-card`'s detail column past its widest label and its footer's spaces kept; `build.py`
  warns of a "/" in any narration line in every mode, and `--plan` and `--check` print each show
  (FV-38).
- `selftest.py` S14–S19 (39 rows); `tools/proof/demo_video_mutants.py`, nine mutants; `STYLE.md`
  (the show section, a step chip's place, the card, the "/" rule, the stills) and
  `tools/proof/README.md` follow.

**What each run printed:**
- `selftest.py`: 39/39 ok (S14 "move 10.5, click 11.6, bare move 12.0"; S17 layout
  [348.44, 172.0, 1223.11, 688.0] and [480.0, 246.0, 960.0, 540.0]; S10 "13 modules" with
  `fj-result.js`).
- `demo_video_mutants.py --all`: 9/9 caught at exactly their rows: `chip-next-press` S14,
  `show-outside` S15 keys, `show-unsaved` S15 unsaved, `show-missing` S16 absent,
  `show-no-room` S16 no-room, `show-untimed` S17 seconds, `show-unheld` S17 end,
  `slash-unwarned` S18, `card-column-fixed` S19. `mutant_anchors.py`: PASS, the new table's 9
  anchors read.
- The card, rendered by an assembly copy at frame 150 against 2c90a252's `fj-card.js`: K1 (Save
  a frame's props) and K2 (the prototype's), the old card as written against the new with the
  footer single-spaced, byte-equal; K3, both as written, differ, and the new cards show the
  footers' doubled spaces with nothing else moved; K4, a row "Animated GIF": before, the label
  ran into "A silent loop…"; after, the detail column starts clear of it.
- The fixture: Save a frame's kept take (`take.json`, `run-log.json` copied into a scratch
  `$FJ_DEMO_VIDEOS`; the raw recording read where it is), its "Save Frame" and "Export" beats
  given a 2.0 s show of a 1920 × 1080 PNG and a 480 × 270 12.5 fps 4 s GIF made from
  `jellyfish-blue.jpg`, their caption and last-step chips dropped; `--reuse` exit 0 in 15 s (the
  export 7 s), 55.52 s, −14.0 LUFS, 7 chips. `shows`: jellyfish.png still 1920 × 1080 at
  18.691–20.691 s, jellyfish.gif gif 480 × 270 at 47.834–49.834 s. `findings`: the export
  sheet's `dialog-too-tall` alone (#649), no `graphic-warning`. Looked at: `show01.png` and
  `show02.png` (the plate, the label and name, the file in its window, the caption bar at the
  foot clear of both); the export at 48.4 s and 49.2 s (the GIF's frames differ, the jellyfish
  moved); `beat01b.png` and `beat04b.png` (no scrim and no plate). The only file written under
  `~/devel/framejob-videos` was the take's `.demo.fjcursor`, rewritten from the same run log.
- `make gate` (under the screen lock): PASS in 148 s (names 2 s, test 145 s; typecheck, fmt,
  lint and app skipped as unchanged).

**Owed:** the Save a frame story's `show` beats, its stale comment ("a move's chip is placed at the
beat's next press") and its retake, with the next video batch: its kept take's files were in the
take's temporary folder, which `record()` removes, so only a new take has them. A re-assembly of
Save a frame or the prototype now draws its card's footer with the doubled spaces it was written
with. The commit.

## FV3b — the driver names the action lane and picks from a button's menu (2026-12-09)

Items 1 and 2 of FV3 batch 1's "Not filed" list, and FV3a's review's three pipeline nits,
recorded in spec §11 FV-39…FV-42 before the code (FV-5, FV-6 (a), FV-11, FV-20, FV-34, FV-37 and
FV-38 amended). Uncommitted in the feature worktree.

**The spike** (a toy AppKit app outside the tree, under the screen lock, three runs): a button
whose action pops a four-item `NSMenu` with `popUp(positioning: nil, at:in:)`, a click and keys
posted with `NSApp.postEvent` from a 120 Hz common-modes timer. Q1a yes (the begin notification
with the menu, 1–4 ms after the pop); Q1b yes for a posted Return (0.34 s; the pop returned 2–4
ms later) and for `cancelTracking()` (0.24 s; 0.1 ms); Q2 yes (each row a 93 × 24 pt rect on
screen); Q3 yes (17 of 18 keys moved the highlight one row; the first ↓ of the first run was
lost), and Return ran the highlighted item. So neither `note` nor `ended`, and
`showAddShapeMenu` untouched. Two more variants after the proof's first runs: with an
`NSTextField` being edited, four bare ↓ left no row highlighted, and the same keys carrying their
characters (U+F701, U+F700; or `NSEvent.keyEvent` with them) moved it row by row.

**What landed:**
- `ActionLaneView`: seven accessibility identifiers (FV-39), the only change outside the dev
  tools: `actionlane.zoomtoregion`, `.zoomback`, `.addaction` from the button specs,
  `actionlane.start`, `.length`, `.curve`, `.remove` on the detail row. Never spoken or shown.
- `choose` on a button that opens a menu (FV-40): `DemoDriverExtensions.menuButtons`
  (`timelinebar.addshape`), `DemoDriverTargets.menuButton`, the `choose` arm asking it first,
  `DemoRunPlan.menuChoose` (a posted click), `DemoDriverMenus.swift` (the tracking observers,
  `open`, `rows`, `rect`, and `DemoMenuPick`, a stage a tick through `DemoRun.again`),
  `press(…, logged:)` and `drawPress`; the `choose` row's `rect` and `keys`; the refusal and the
  tool's description name the button. The keys carry their characters and a failed pick ends its
  run only once its menu has closed (both measured, FV-40).
- The pipeline (FV-42): `cues.chip_time` held inside the beat, `assemble.playable` under
  `PLAYABLE_BOUND` (60 s) plus the movie's length, `record.keep_exports` copied beside and
  swapped in; selftest `S14 beat-end`, `S16 keep-failed`, `S20 bound`, `S20 expired` (43 rows);
  `demo_video_mutants.py` twelve mutants.
- `tools/proof/demo_lane_proof.py` (FV-41) and its six mutants; `demo_driver_proof.py`'s
  `choose` row keys; §7.9m, §7.4, `STYLE.md`, `docs/developing.md`, `tools/proof/README.md`.

**What each run printed:**
- `make typecheck`: 0 errors, the 4 baseline warnings. `selftest.py`: 43/43.
- `demo_video_mutants.py --all`: 12/12 caught at exactly their rows (`chip-next-press` S14 and
  S14 beat-end, `chip-past-beat` S14 beat-end, `keep-exports-in-place` S16 keep-failed,
  `playable-unbounded` S20 bound, FV3a's eight as before). Its first `--all` caught 11: S16
  keep-failed read a folder the mutant had removed and raised, failing `S16` whole; the row now
  reads a missing folder as a failure of its own.
- `demo_lane_proof.py` on Release: 8/8, the foreground tier 18.6 s (bound 60 s). LF4: `rect`
  [647, 773, 93, 24] for a button at [647, 673, 28, 24], 4 keys, the rows in order, the clip an
  arrow, gone after ⌘Z; LF5 (b) failed in 0.009 s. On Debug while iterating: LF4 failed after LF2
  (the highlight did not reach Arrow: bare key codes with the length field being edited), fixed
  by the characters; LF5 (a)'s next run once picked from the Hexagon run's closing menu and added
  no clip, fixed by ending a failed run after the close; and LF1 once failed its band click (the
  action not selected, 10 rows) in the first run after `demo_prepare` and passed in the seven
  whole runs and two LF1 runs since.
- The six Swift mutants, each a tree copy's Debug app: 6/6 CAUGHT (`lane-curve-unnamed` LF1
  "id actionlane.curve with an item In Out is not on screen"; `menu-any-button` LF5 (b), Split
  clicked and "opened no menu"; `menu-item-first` LF5 (a), Rectangle added; `menu-keys-logged`
  LF4, 4 key rows; `menu-one-key` LF4, the highlight; `menu-pointer-undrawn` LF4, no drawn move).
  `lane-curve-unnamed`'s first run was not caught for its reason: the row pressed ⌘Z after a
  failed choose and undid the fixture's action; the proof now presses ⌘Z (and LF2's undos) only
  after a run that made its edit, and the rerun caught it.
- `demo_driver_proof.py` on Release: 21/21 (F4's pop-up `choose` unchanged, F8 every row's
  shape). `demo_targets_proof.py` on Release: 17/17, the foreground tier 43.4 s.
- `make gate` (under the screen lock): PASS in 580 s (names 2 s, typecheck 9 s, test 317 s, app
  251 s; fmt and lint skipped as unchanged), then again after this record.

**The review's pass** (one should-fix, three nits, all fixed): LF4 refuses `type` rows as well as
`key` rows, and `menu-keys-logged` now only logs the keys (`typed: true, logged: true`), CAUGHT
at LF4 as "0 key rows, 4 type rows" with the arrow clip landed; `DemoRunPlan.glideSeconds` is
the one default glide length, used by the plan and the pick; `assemble.playable` passes
`timeout=bound` (the `playable-unbounded` anchor with it, still caught at S20 bound);
`menuButton` answers nil for a disabled button, so the step waits as for a disabled pop-up.
Then: typecheck at its 4 warnings, selftest 43/43, `demo_video_mutants.py --all` 12/12,
`demo_lane_proof.py` 8/8 on Debug and on Release (foreground 18.8 s), `demo_driver_proof.py`
21/21 and `demo_targets_proof.py` 17/17 on Release, `make gate` PASS in 514 s. Not explained:
posted clicks that did nothing on this host in this pass, unrelated to the fixes. LF4 once
"opened no menu within 3 s" on Release, and on Debug `--only LF4,LF5` failed LF5 twice ("opened
no menu"; "the highlight did not reach Rectangle"). TF6's Clip tab click once left the Document
tab on Release. Each passed when run again. After a take's leftover instance from batch 1 was stopped, 1 of 3
back-to-back Release lane runs still lost one click (LF3's Add Action; LF5 then raised). Filed as #683.

**Owed:** the stories, with the next video batch: Text and shapes' ↓ ×4 and Return beat becomes
`choose {"id": "timelinebar.addshape"}` Arrow, and Animate with actions gets its curve beat back
(`choose {"id": "actionlane.curve"}`) and loses its stale comment (line 34); both retaken.
`OptionFieldControl`'s quick-value menu and right-click context menus stay untaken (FV-40).
`app/CLAUDE.md`'s map gains `DemoDriverMenus.swift`, the fifth table and the lane's seven
identifiers (an agent edits no CLAUDE.md). The commit.

## FV3c — the lost clicks (2026-12-09)

#683: a click the demo driver posts sometimes does nothing. Recorded in spec §11 FV-43 and FV-45
before the code and FV-44 after the measurement, before any fix's code
(`designs/spec/11-decisions/feature-videos-3.md`, a new file: `feature-videos-2.md` was at 433
lines). Uncommitted in the feature worktree.

**What landed:**
- `DemoPressState.swift` (dev only): the app's state at a point — active, key, main, the
  frontmost app, the hit view's class, the nearest control's `isEnabled`, the first responder,
  a popped menu, a modal window, the run loop's mode, and the seconds since the last hardware
  input (FV-43).
- `DemoRun.click` writes a posted `down`'s `press` and answers its log index (`lastPress`);
  `DemoDispatchClock.onDispatch` hands over the event, and `DemoRun.dispatched` writes the down's
  `dispatched` beside the re-timing. No other row changes.
- `demo_driver_proof.py`: `post_time`, `press_pairs` (a press and its release paired by post time:
  `finish` sorts by `t`, where an early release sits before its press), `PRESS_CLASSES`,
  `press_classes`, `press_report`; `check` appends the report of every run `Doc.run` ended since
  the last check to a failed row (the lane and targets proofs gain it through their import); F8
  pairs through `press_pairs` and wants `press` on every posted down and `dispatched` on one;
  mutant `press-dispatch-unlogged` (sixteen). `demo_lane_proof.py`: LF3 removes only what its Add
  added; LF5 (c) guarded. `tools/proof/demo_click_soak.py`, the measurement (FV-45).
- §7.9m's log rows, §7.4's row, `tools/proof/README.md` (FV1a, FV1b, FV3b and a new FV3c section).

**The measurement before** (Release, `/Applications/Frame Job.app` the only other instance, under
the screen lock): (a) the soak at its defaults, 262 s: 216 clicks, 216 delivered, 0 lost, 0 failed
otherwise, hardware input within 1 s of 0 presses. (b) `--launches 12 --cycles 3`, 274 s: 216
clicks, 208 delivered, 1 lost, 7 failed otherwise, hardware input within 1 s of 58 presses. Something
was lost, so (c) did not run. Tallies: lost `{delivered: 1, front-at-post: 0}`; delivered
`{delivered: 424, front-at-post: 0}`. The lost press, 5.2 `menu` ("opened no menu within 3 s"):
classes `[delivered]`, on `GhostButton` (enabled), active and key at its post and its dispatch,
its release posted 0.066 s after its post and after its dispatch, no hardware input for 10.3 s.
The seven FAILED, all `menu`, all "the menu's highlight did not reach Arrow." (1.3, 3.1, 6.1, 6.2,
8.1, 9.2, 10.3), all in (b), the run with hardware input near 58 presses.

**The cause:** not found. The one lost press carries `delivered` alone, which every delivered
press carries, so by FV-45's rule no key selects a fix and neither fix A (the front checked at the
press) nor fix B (a release after its press's dispatch) was built (FV-44). The press reached the
enabled button it was aimed at, in front, with its release after its dispatch: what failed is past
the press (the button's action, the menu's begin-tracking, or the item's rect).

**The measurement after** (the gate's Release app, the same code), 265 s: 216 clicks, 214
delivered, 1 lost, 1 failed otherwise (exit 1); lost `{delivered: 1, front-at-post: 0}`;
delivered `{front: 1, delivered: 213, front-at-post: 1}`; hardware input within 1 s of 16
presses. The lost press, 1.1 `menu` ("opened no menu"): `[delivered]` again, on `GhostButton`,
active and key, with hardware input 0.006 s before it. CARRIED 1.6 `remove`: `[front]`, Brave
Browser in front at its post and its dispatch with hardware input 0.029 s before, and the click
still removed the action (a `GhostButton` takes a first click). FAILED 2.1 `menu`: the highlight
again. In all, 801 s of soak: 648 clicks, 2 lost (both `menu`, both `[delivered]`), 8 failed on
the menu's highlight.

**What each run printed:**
- `make typecheck`: 0 errors, the 4 baseline warnings. `mutant_anchors.py`: PASS.
  `spec_index_proof.py`: every check passed.
- On Debug: `demo_driver_proof.py --only F8` 2/2 (15 logs, 8 downs with `dispatched`);
  `demo_lane_proof.py --only LF3,LF5` 3/3; the soak `--launches 1 --cycles 2` 12 of 12 delivered.
- `make gate` (under the screen lock): PASS in 314 s (names 2 s, typecheck 11 s, test 292 s, app
  8 s; fmt and lint skipped as unchanged); after `press_report` stopped writing a clause for a run
  with no posted press, PASS in 144 s (test 141 s).
- Release, five and five: `demo_lane_proof.py` 10 of 10 at 8/8; `demo_driver_proof.py` 10 of 10 at
  21/21; `demo_targets_proof.py` 0 of 10: eight at 9/17 (TB3, TF1–TF3, TF5, TF6, TF8, TF9: their
  targets "not on screen") and the last two at 4/17 ("another app has the front": the console had
  locked). The 9/17 is the owner's own defaults domain, which a Release instance reads: it now
  holds `FrameJobTimelineHeight` 161 (the Debug domain's 334) and `FrameJobInspectorWidth` 439, and
  `demo_targets_proof.LAUNCH` pins neither, so the timeline is too short for track 1 and TB3's
  Box action. The same proof on Debug, on the same sources, passed 17/17.
- The mutants `press-dispatch-unlogged` and `post-times`, each a tree copy's Debug app: neither
  could be scored: F1 failed in both ("the window was never active and key") with the console
  locked (`CGSSessionScreenIsLocked` true, no hardware input for 25 minutes), a host condition.

**Owed:** #683 stays open: a longer soak (about 1,300 clicks, some 27 minutes, for three lost
presses) and a reading past the press inside the control — whether `showAddShapeMenu` ran, when
`NSMenu`'s begin-tracking came, and whether the item's `accessibilityFrame()` stayed empty (FV-44).
FV-40's pick failed on the menu's highlight 8 times, all in the two soaks with hardware input
near their presses and none in the one without: a real pointer over a popped menu moves its
highlight. `demo_targets_proof.LAUNCH` pins `-FrameJobTimelineHeight` and
`-FrameJobInspectorWidth` in the argument domain, and its ten Release runs are taken again. The
two mutants are run with the console unlocked. `app/CLAUDE.md`'s demo-driver entry gains
`DemoPressState.swift` (an agent edits no CLAUDE.md). The commit.

## FV3d — the proofs wait for an idle, unlocked Mac and pin their layout (2026-12-09)

FV3c's record owed two things: `demo_targets_proof.py`'s ten Release runs at 9/17 on the owner's
pane sizes, and the two mutants unscored on a locked console. Recorded in spec §11 FV-46 and
FV-47 before the code (`designs/spec/11-decisions/feature-videos-3.md`). Uncommitted in the
feature worktree.

**What landed:**
- `tools/proof/demo_idle.py` (new): the wait (FV-25's 60 s in at most 300 s on
  `take.idle_seconds`, imported), the console's lock read before each idle reading
  (`IOConsoleLocked`, `insert_flash_probe.py`'s parse) and refused at once, "input since", the
  proofs' `gate` (a refusal fails each selected foreground row by name through `check`, never a
  skip, and is kept in `refused`) and `--selftest` I1–I7 (FV-46).
- `demo_driver_proof.py`, `demo_targets_proof.py`, `demo_lane_proof.py`: the gate before the
  foreground tier, outside `foreground_rows` and so outside `FOREGROUND_BOUND`; a `--mutant` run
  whose wait refused ends "the control could not be performed — <sentence>", exit 2, before any
  verdict. `demo_driver_proof.LAYOUT` (timeline 300, inspector 304, track height 1, safe guides
  off: the app's defaults) in the driver's "on" launch and `demo_targets_proof.LAUNCH`, which the
  lane proof and the soak launch with (FV-47).
- `demo_click_soak.py`: the wait after each launch's fixture and before its `prepare` (a refusal
  `FAILED <n> idle: …` ends the launch); the wait subtracted from both bound checks and printed on
  the time line; each cycle buffered and tallied by the pure `Tally.cycle`, a cycle with hardware
  input after its set-up set aside as `TOUCHED` (`touched` on the last line); `exit_code` (2 when
  every click was set aside or none ran); `--selftest` S1–S4. The FV3c review's nits: `add` takes
  back an action a raised or failed run left, `menu` undoes a new clip in a `finally`, and a
  launch not active and key ends (nit 1, nit 2); the README's time is "about 4–5 minutes at its
  defaults … plus any idle wait" (nit 3).
- `tools/proof/README.md`'s FV1a, FV1b, FV3b and FV3c sections.

**What each run printed** (under the screen lock, `/Applications/Frame Job.app` the only other
instance, never signalled):
- `demo_idle.py --selftest`: I1–I7 PASS, 7/7. `demo_click_soak.py --selftest`: S1–S4 PASS, 4/4.
  `py_compile` of the five files: clean. `mutant_anchors.py`: PASS (the `MUTANTS` tables
  untouched). `spec_index_proof.py`: 1472/1472.
- Debug (`make app-debug` built): the soak `--launches 1 --cycles 2`, 40 s, 24 s of it the idle
  wait (one "waiting for 60 s" line): 12 clicks, 12 delivered, 0 lost, 0 failed otherwise, 0
  touched; exit 0.
- Release (the tree's Release app was current, so `make app` was not run): `demo_targets_proof.py`
  ten runs back to back, each 17/17, 51–53 s a run, the foreground tier 43.7–44.2 s, no idle wait:
  `LAYOUT` puts every target FV3c's runs found off screen back on it. `demo_lane_proof.py` three
  runs, each 8/8 (21–22 s, the tier 19.1 s). `demo_driver_proof.py` three runs, each 21/21 (33 s,
  the tier 25.4–25.5 s). No `Frame Job: ` line and no `DEFAULTS MOVED` in any of the sixteen.
- Release soak `--launches 2 --cycles 3`: 120 s, 75 s of it the idle wait (launch 1 waited once:
  hardware input under 60 s before it); 36 clicks, 36 delivered, 0 lost, 0 failed otherwise, 0
  touched; hardware input within 1 s of 0 presses; exit 0.
- The mutants, each a tree copy's Debug app: `press-dispatch-unlogged` CAUGHT (F8 "0 downs with
  dispatched"), 75 s; `post-times` CAUGHT (F8 "0 re-timed at dispatch"), 70 s. Neither waited or
  was refused.
- `make gate`: PASS in 159 s (names 2 s, test 155 s; typecheck, fmt, lint and app skipped as
  unchanged).

**Idle waits, lock refusals, touched cycles seen:** two idle waits, both in the soak (24 s on
Debug, 75 s on Release), neither refused; no lock refusal; no touched cycle. So the lock
refusal, the bound's refusal, a row proof's gate refusing and a mutant run's exit 2 ran only
under `demo_idle.py --selftest` (I1, I5, I6); the soak's touched path and exit 2 only under its
selftest (S1–S3); and nit 1's undo branches (`add`'s take-back of an action a raised or failed
run left, `menu`'s undo after a raise) and nit 2's return (a launch never active and key) ran in
no run: every click in these runs was delivered.

**Owed:** #683 is unchanged (a longer soak and a reading past the press inside the control,
FV-44). The review's one code nit goes with it: in `demo_click_soak.py`'s `add` and `menu`
clicks, a read-back in the `finally` that raises hides the run's own error, so the FAILED line
would name the wrong cause. (The `app/CLAUDE.md` line for `DemoPressState.swift` landed with
FV3c.) Review: pass, two nits; the wrapping nit was fixed before the commit.

## FV3e retakes (2026-12-09)

Three batch-1 videos retaken with FV3a and FV3b's fixes, one agent each, every take under the
screen lock and waiting for an idle Mac (`--idle-limit 2400`). Uncommitted in the feature
worktree: the three storyboards only; no graphic, footage, Swift, core or pipeline Python
changed. Each batch-1 cut and contact sheet is kept in `out/<slug>/previous/`. Every cut: HEVC
Main 10 1920 × 1080, −14.0 LUFS, $0 (ElevenLabs narration only, Matilda), no input, owner prefs
unchanged, every still looked at. Status: all three **clean**.

| Video | Cut (batch 1) | Takes | What changed | Filed from it |
|---|---|---|---|---|
| `animate-with-actions` | 105.78 s, −1.95 dBTP (107.79 s) | 2 | The curve beat batch 1 dropped: "Its curve" after "Play it" clicks the band again and sets Curve to In Out with `choose` on `actionlane.curve` (FV-39), then plays it; the In Out play ramps up and down frame by frame in the cut. Room made by cutting the "Motion presets" explainer (the exit moving with a trimmed edge is no longer told). Captions moved from y 185 to 145 for the take's taller timeline. | #684 |
| `save-frame-and-gif` | 55.87 s, −1.9 dBTP (55.53 s) | 2 | jellyfish.png held 4 s after Save Frame… and jellyfish.gif played 4 s after the export, each with `show` (FV-37) in its own beat with no caption, in place of the chips that stood for the files; six beats. Caption moved to y 265, clear of the ruler the I and O clicks use. | — (#681, #682, #649 seen again) |
| `text-and-shapes` | 58.33 s, −2.0 dBTP (58.08 s) | 1, re-assembled once | Arrow picked from Add Shape's menu with `choose` on `timelinebar.addshape` (FV-40) in place of ↓ ×4 and Return; the menu opened on the first try. The arrow beat's caption bar moved right (`ARROW_CAPTION`, x 200): at its default place it covered the Add Shape click, as it did in batch 1's cut. | — (#662 seen again) |

`findings` was empty in every report but Save a frame's: the export sheet, 480 × 807 pt in
1600 × 900 (#649).

**Filed** (`ai-drafted`, `low-priority`, `feature-video`): #684 the action lane's Curve pop-up
reads "Linea" at the default inspector width (seen in batch 1's cut; the pop-up asks for 70 pt,
which holds the title, but gives up width when the row is short).

**Not filed** (the pipeline's, owed to it):
1. A take's pane sizes differ from one take to the next for the same story: the same 1600 × 900
   content and `-FrameJobTimelineHeight 245` gave a timeline about 206 pt and an inspector about
   307 pt on 2026-12-08, and about 237 pt and 331 pt in both takes on 2026-12-09, moving the
   canvas's foot from frame y 776 to 737 and the ruler 27 pt. Probable cause, read and not
   measured: the stored timeline height is clamped to 60 % of the split view at the window's
   first size, and the split view rescales its panes when `demo_prepare` sizes the window. Two of
   the three stories moved their captions for it. FV-47 pins the proofs' layout, not a take's.
2. Nothing flags a caption bar over the control a line names: the arrow beat's bar hid the Add
   Shape click in batch 1's cut and in this retake's first assembly, and neither still nor
   `report.json` showed it; only cut frames did. The run log holds both the bar's span and the
   `down` rows, so the assembly could flag it as it flags a dialog past the content.

`catalog.py`: 13 videos.

**Owed:** the owner's review of the three cuts; the two pipeline items above; the commit.

## FV3f batch 2 (2026-12-10)

Fifteen videos made overnight from 00:30 as one Workflow, one agent per video in three lanes, every
take under the one screen lock and waiting for an idle Mac (`--idle-limit 2400`): 30 takes between
00:42 and 02:57. The owner's S1 stock clips stand in for the footage the tables name, and each
story shows only what they can show honestly. Uncommitted in the feature worktree: fifteen
storyboards in `tools/demo-video/stories/` and two new explainer graphics, `graphics/fj-scopes.js`
(a drawn shot beside its waveform or vectorscope; Grading basics) and `graphics/fj-hdr.js` (the
Waveform's HDR scale in cd/m²; HDR), `selftest.py` 43/43 with them. No Swift, core, graphic or
pipeline Python changed. New footage, each with its `footage/CREDITS.md` row: S2,
`footage/S2-montage.mov`, five S1 shots joined with hard cuts by Split at shot changes'
`make_montage` (the HLG clips converted to SDR by `avconvert` first; Frame Job's cut rule run over
it in Python finds exactly its four cuts), and `blue-van.jpg` (Unsplash, from Doctored's folder) in
place of F11. Every project is a new SDR one, so the HLG clips show converted to Rec. 709 and no
line claims HDR brightness.

Every cut: HEVC Main 10 1920 × 1080, −14.0 LUFS, $0 (ElevenLabs narration only, Matilda), owner
prefs unchanged, every still looked at, contact sheet in `out/<slug>/stills/contact.png`, only the
cut's raw recording kept. Status: fourteen **clean**; `secondary-grading` **needs work**: the
brief's Hue vs Hue and Hue vs Sat beats were left out, because no driver target reaches the Curves
channel picker (#687).

| Video | Format | Cut | Takes | Shows | Filed from it |
|---|---|---|---|---|---|
| `editor-tour` | long | 104.12 s, −1.8 dBTP | 2 | the editor's parts, the Media tab, two clips dragged onto Track 1 and a third dropped on the preview (a new track in front), play, the Clip and Document tabs, Transcript and Assistant, the export sheet; the Welcome window told on an `fj-card` | #686 |
| `secondary-grading` | long | 102.96 s, −2.1 dBTP | 2, re-assembled once | an adjustment clip, Hue −165° on everything, Qualifier ▸ Pick from Canvas on the van, Show Selection, Saturation widened and Blur 25 %, Invert, Show Ungraded; no hue curves | #687, #688, #662 |
| `grading-basics` | long | 106.43 s, −2.0 dBTP | 2 | View ▸ Scopes, Exposure, Contrast, the Gain and Lift wheels, an S curve, Show Ungraded, Copy and Paste Attributes; `fj-scopes` explainers | #689, #662 |
| `hdr` | long | 104.73 s, −1.9 dBTP | 3 | the HLG clip in the Media tab, Dynamic Range HDR (HLG), the HDR Waveform (a 2× focus), Show SDR Version, the export sheet's Dynamic Range choices, an HLG file and an SDR version queued; an `fj-hdr` explainer | #685, #690, #691, #692, #693, #694 |
| `export` | long | 106.49 s, −1.8 dBTP | 2 | a chapter marker, a range, a saved preset, HEVC, ProRes, AV1 and VP9, AV1 at 720p and −14 LUFS queued, H.264 queued, both finished, the file shown with `show` | #692, #697, #698 |
| `projects-and-media` | short | 47.37 s, −2.1 dBTP | 3 | Canvas ▸ Vertical, Frame Rate 24, Consolidate…, File ▸ New Project from Range… | #695, #696 |
| `split-at-shots` | short | 52.63 s, −1.9 dBTP | 1 | S2 toured, Split at Shot Changes, the five pieces, one ripple-deleted | #699, #700 |
| `markers-and-range` | short | 55.18 s, −2.1 dBTP | 2 | M and the bar's marker button, flags renamed on the ruler, the Markers list, Previous and Next Marker, a looped range | #701, #702, #696 |
| `timeline-basics` | short | 47.78 s, −1.8 dBTP | 2 | track heights S and L, hide and lock, a snap and Snap off, the zoom slider, the view following play, Fit | #686, #703 |
| `backgrounds` | short | 52.43 s, −1.5 dBTP | 2 | Add Blurred Background, its blur's Amount, undo, Add Background ▸ Solid Color recoloured | #704, #705, #706 |
| `picture-in-picture` | short | 47.07 s, −2.2 dBTP | 2 | a corner-handle scale, a move, a crop, Corner Radius, a drop shadow, played | #707, #708 |
| `freeze-and-reverse` | short | 49.58 s, −2.0 dBTP | 2 | Freeze Frame, the hold played, Reverse and its sheet, the reversed clip played | #709, #710, #711, #660 |
| `effects` | short | 58.44 s, −1.6 dBTP | 1 | Spotlight typed onto the leopard, Obscure placed on a photo's sign, Reflection | #712, #713, #662 |
| `scopes` | short | 56.62 s, −1.7 dBTP | 2 | the waveform's clip marks, the Histogram with Highlights, the Parade with Temperature, the Vectorscope with Saturation | — |
| `adjustment-clips` | short | 57.83 s, −2.0 dBTP | 2 | Insert ▸ Adjustment Clip over three clips, Exposure, Look ▸ Black & White, its start trimmed | #662 |

`findings` was empty in every report but three: the export sheet's height in 1600 × 900 (#649),
807 pt (821 with the AV1 estimate line) in Editor tour and Exporting, 841 pt in HDR.

**The people rule.** `S1-bridge-b.mov`'s CREDITS row says "no faces", but four agents found people
in it: hands with phones from about 1.4 s, the back of a head at its bottom left about 1.6–2.3 s,
an arm at its left about 2–3.6 s, a hand with a phone at its bottom right from about 4.4 s, the
side of a head at its right edge from about 6.5 s, and glasses and part of a face there from about
7–7.5 s to its end. Exporting's take 1 showed the face in its `show`; that cut was replaced, every
copy of those frames deleted, and take 2 frames the bridge so the canvas ends at source x 3400.
The other cuts keep clear of the face: Editor tour plays its first 0.5 s, Picture in picture
0–1.3 s, Scopes places 4.0–6.0 s; Markers and range and S2 crop the edges away, and Adjustment clips pushes the right edge
off the canvas. Grading basics places 4.0–8.0 s full frame but never plays it, and its thumbnails
are about 10 px tall: no face reads in its cut. The orchestrator walked the four cuts that place the clip past 4 s (Adjustment clips, Grading basics, Markers and range, Exporting, and Exporting's written file) and S2's bridge shot frame by frame, and looked at the other ten contact sheets: no face in any. At the owner's choice the clip's lower-right corner (x 3440–3840, y 1400–2160) is blurred from 6.5 s to its end, outside every framing the stories use, and its `footage/CREDITS.md` row says where the people are.

**Lessons.** The iPhone HLG clips are open GOP: `render_frame` at a leading picture draws black in
an SDR project and hangs in an HLG one (#685), so later rigs and set-up edits kept to other frames
(Effects made every edit on a first frame), and stories kept clear of two files' filmstrip holes
(#686). Render rigs over MCP, under the lock, again chose each grade's values before any take. A
frame walk of the cut found what the stills missed (Freeze and reverse's two black flashes), so most
agents scanned their cuts over the canvas as well as looking at the stills.

**Filed** (`ai-drafted`, `feature-video`, and `low-priority` on all but #685, a hang; #687 also
`unverified`, read in the code): #685 `render_frame` at an open-GOP file's leading pictures, black
in an SDR project and the agent socket stuck in an HLG one; #686 two iPhone HLG files' filmstrips
keep dark gaps (two videos' reports merged); #687 the Curves channel picker has no accessibility
element or identifier; #688 the Qualifier's summary cut before its blur; #689 a new selection sends
the inspector back to Picture; #690 Frame Job's screen recording clips an EDR preview to white;
#691 the Media tab never names a file's colour; #692 the Export Queue's rows at the list's foot
(two videos merged); #693 the footnote's "HEVC_10BIT"; #694 docs: an HLG clip's SDR version is
brighter than in an SDR project; #695 "edited" twice in the title bar; #696 the In–Out range hard
to see (two videos merged); #697 the Loudness field's hyphen; #698 the export sheet jumps for AV1
and VP9; #699 a split piece's filmstrip shows the neighbouring shot; #700 the Analyzing sheet's
sub-second flicker; #701 a marker's name nowhere on the timeline; #702 a flag over the ruler's
label; #703 the zoom's anchor drifts while the project is narrower than the pane; #704 the 100 %
blur's honeycomb; #705 the blurred copy's Filters out of reach; #706 docs: a Fill "row"; #707 black
at the timeline's end after play; #708 Layout's summary on a clip with no layout; #709 black for
about 108 ms on play after Freeze Frame; #710 a freeze frame named after its file; #711
"AVFoundation" in the Reversing sheet; #712 Spotlight has no canvas placement; #713 docs: a
reflection carries obscured regions. Comments: #660 (its path 1 measured, about 300 ms of black as
a reversed copy lands, both takes) and #662 (Exposure's "EV", Spotlight's Center Y, a plate's Width
and Height, and the Qualifier's 41 pt fields, four videos). Seen again, not refiled: #649.

**Not filed** (the pipeline's, owed to it):
1. A take cannot record the Welcome window or start a project from it: it opens its project before
   `demo_prepare` and is cropped to that window (Editor tour told it on a card).
2. `panel {answer: open, ahead: true}` serves only File ▸ Open…: Add Media…, Relink…, the Missing
   media sheet's Locate… and Add Background ▸ Image… show the person's folders, so importing,
   relinking and an image background were left out; the Missing media sheet also lists each file's
   old path.
3. No keycap is drawn for a shortcut key step, though `STYLE.md` implies only a bare key lacks one
   (Change one colour chipped its ⌃⌘U presses).
4. `voice.sentences` ends a sentence at "Rec." before a number, leaving "709." alone on a caption
   (HDR's spoken lines avoid "Rec.").
5. A timed `wait {seconds}` runs the frontmost check and re-activates the prepared window over a
   document window the beat just opened; `wait {until}`, `place` and `panel` skip it (Projects and
   media ends on `place`).
6. A `show` of a movie exactly `seconds` long stops the assembly at `trim_end` ("made no change"):
   a GIF is padded, a movie is not (Exporting shows 3.8 s of a 4 s file).
7. Missing targets: a marker's flag (`{ruler}` and `{playhead}` refuse a point with a marker, so a
   story aims at a computed fraction of `timeline.ruler`, and a miss types the name into the editor
   as commands), the Document tab's marker name field, a track header's switches (clicked as
   `timeline.headers` fractions, exact only while the rows overflow the pane), and a Look gallery
   tile (an empty title and no identifier). Taken by FV3h (`marker`, `field`, `header`, `look`).
8. `scroll` cannot bring an off-screen `{section}` into view, because the target must be on screen
   to resolve, though `STYLE.md` says to scroll to a section first (three trials met it); and it
   moves only vertically, so no hand scroll along the timeline.
9. `STYLE.md` does not say `choose` works on a scope slot's popup through `scopes.<slot>`, and
   `scopes.<slot>.trace` on a waveform or parade includes the 0/50/100 gutter, so an `at` fraction
   is not of the plot.

`catalog.py`: 28 videos, no page missing.

**Owed:** the owner's review of the fourteen clean cuts; Change one colour's retake with a Hue vs
Hue and a Hue vs Sat beat once #687 gives the picker a target (#687 taken by FV3h: `channel`); the
nine pipeline items above (item 7 taken by FV3h).

## FV3g — a one-frame render at an open-GOP file's leading pictures (#685, phase 1; 2026-12-10)

`Exporter.renderFrameReported`, the one function behind `render_frame`, File ▸ Save Frame…, a
GIF's or an APNG's frames, the eyedropper, the qualifier pick and the look thumbnails, now draws
the right picture at an open-GOP file's leading picture, and every reader read it makes is
bounded, so a read that never returns ends in a refusal and the agent's one serving thread is
released (spec §11 #685, recorded in `deepening-6.md`).

**What landed.** `FrameSeek.swift` (new): the leading rule over `AVSampleCursor` (`leadIn`: a
sample leads when the first full sync found stepping back from it in decode order presents later
than it does), the clean start (`start`: the nearest earlier composition frame inside the segment
that shows no leading picture, mapped through the segment and the asset track's own rate-1 edit
to media time, moved at most 8 times while another track leads there), `readLimit` 120 s and
`-RCDevFrameReadFault <s>`. `DeepStillFrame.read` takes a start and a limit, reads on its own
`com.kgalligan.framejob.frame-read` thread that owns and alone cancels its reader, waits each
sample under an `NSCondition`, and answers `FrameRead` (`.image`, `.noFrame`, `.timedOut`).
`Exporter+Frame.swift` asks `FrameSeek.start` after the build; a leading frame goes to the reader
from that start with its key's first drawn tick set (`RecipeSource.setDrawsFrom`), and
`Compositor.serve` finishes the requests before that tick undrawn. `RenderedFrame.timedOut`
carries the timeout out: `render_frame` refuses "The frame at <t> ticks was not read: no picture
arrived in <N> seconds, so the read was stopped. Nothing was written." before any write, and Save
Frame's alert says "The frame at the playhead could not be read: no picture arrived in <N>
seconds. Nothing was saved." Spec §7.9l and §7.4 mirror it; `screens.py`'s `NOT_SHOWN` has
`RCDevFrameReadFault`; `tools/proof/README.md` has the proof's section.

**The fixture, and a deviation from the brief.** The brief's x265 settings (`keyint=30`, adaptive
B-frames) gave the first CRA only one leading picture, so the fixture is `keyint=32:
min-keyint=32:…:b-adapt=0`: three leading pictures after each of keyframes 32, 64 and 96. With
frames exactly on the 1/30 s grid the unfixed tree drew every leading picture black in both
projects but never hung (in-app, and in a stand-alone `AVAssetReaderVideoCompositionOutput`
harness, which sees the compositor asked with no source track at all). The owner's Trees clip
hung the unfixed Debug app at 14.0 s in an HLG project (a 30 s client timeout; Rocks at 0.85,
0.9 and 13.95 s answered): its pictures present 1/600 s after their frame times, so the time that
shows a GOP's last leading picture holds the CRA inside the frame after it. The fixture copies
that with `-video_track_timescale 600 -output_ts_offset 1/600 s`, which reproduced the hang in
the harness and in the app; each row asks for the first frame time that shows a source frame.

**The unfixed tree** (Debug built from `b3a864fc`, `--expect-red`): F1, L3, Z1 pass; L1, L2, T1 no
bar at any of the nine leading pictures; G1's leading frame black; T2 and H1 frames 29 and 30
black, frame 31 no answer in 60 s (instance stopped and relaunched); H2 a new client timed out at
10 s; B1 no answer in 60 s (no refusal), B2 a new client timed out and the keyframe call no
answer. "expected red … held". G1 was then moved to frame times 93–105 (the export snaps its range
start to its 12.5 fps grid, which put the first range's leading frames off its frames); that form
ran only on the fixed tree.

**The final run** (Release after `make gate` PASS 574 s, `RC_PROOF_APP=release
leading_frames_proof.py`): 12/12 rows, exit 0. Every leading picture right in all four render
rows at 0.04–0.17 s a call; G1 93, 95, 98, 100, 103 right; H2 144 tools in 0.10 s; B1 the
sentence in 5.12 s with no file; B2 144 tools in 0.14 s and keyframe 32 right. `make typecheck`
0 errors and the 4 baseline warnings. All six mutants CAUGHT, each with every named row red and Z1 green (`--mutant`, each a tree copy built on Debug): `no-preroll` (L1 L2 T1 T2 G1 H1), `generator-kept` (L1 L2 T1 G1), `first-sample` (L1 H1), `skips-asked-frame` (L1 H1), `window-one` (L1), `no-bound` (B1 B2).

**I1** (unscored): a clip trimmed to start on leading picture 30: `render_frame` there draws no bar
(phase 1 does not reach it: no clean frame inside the segment), and its `h264` export from that
point was still running after 60 s and was cancelled (on the unfixed tree too, after 300 s). A
movie export that starts on a leading picture stalls in the export's own reader (G-17's accepted
risk), so the queue stalls behind it.

**P1** (unscored): `play_preview {digests: true}` played through leading picture 29 in order and
`seek_to` it gave the same digest (`59311cdee4d82f58`) on both trees, while `render_frame` there
is right only on the fixed tree; the digest itself was not compared with a picture, so whether
the preview shows the bar there is not known from this run.

**Not run:** `--fore --only S1` (Save Frame through the demo driver) needs an idle, unlocked Mac,
so the orchestrator asks the owner first. `screens.py --only 01-welcome` against Release: P2
fails on `RCDevDemoDriver` (`DemoDriver.swift`, FV1a), which no `PINS` or `NOT_SHOWN` row holds,
on the base too; `RCDevFrameReadFault` is held, and the brief allows no other `screens.py` edit.
Every other row passed (5 of 6).

**Filed and applied after the review** (pass, two nits: `FrameSeek.start` opens an asset per call, and every reader read now skips samples before `t`, which no off-grid row reads): #714 I1's clip that starts on a leading picture (render, and the movie export stalling the queue; not low-priority), #715 phase 2 (the preview at a leading picture, P1's reading), #716 the other exact seeks (thumbnails, analysis, Reverse, scrub; unverified). The orchestrator applied the map entries in `app/CLAUDE.md` (`FrameSeek.swift`, `DeepStillFrame.swift`, `RecipeSource.swift`, `Compositor.swift`, `Exporter+Frame.swift`, and the frame-read `Thread` under "Hygiene") and `-RCDevFrameReadFault` in the root `CLAUDE.md`; #685 closed with the commit.

**Owed:** S1's run (Save Frame through the demo driver, an idle Mac; the owner is asked); `screens.py`'s missing `RCDevDemoDriver` row (FV1a's, taken by the FV3i run).

## FV3h — the driver names the Curves channel picker, a marker, a track header's switches and a Look tile (#687; 2026-12-10)

#687 and item 7 of FV3f's "Not filed" list, recorded in spec §11 FV-48…FV-51 before the code (the
next free ids; none was taken by another run).

**What landed.** Four editor target kinds, each a row in `DemoDriverExtensions.targetKinds` and a
struct in a `DemoTargets+<Area>.swift` file, the core's files untouched: `marker` (with `field`)
and `header` in the new `DemoTargets+TimelineBands.swift`, `channel` and `look` appended to
`DemoTargets+Grade.swift`; `demo_run`'s `target` sentence names them. `{"marker": name | id}` is
the flag (`x(for: time) + 3`, `pinnedY + 6`), checked `.marker(id)` (a flag another marker's 6 pt
zone answers fails at once), two markers of a name fail at once, and `field: "name"` is the
Document tab's name field; `{"header": {track, switch}}` is the switch's `buttonRect` at the
track's display row, checked `.headerButton`; `{"channel": title}` the middle of the cell's
accessibility frame; `{"look": name}` the tile with that label. `look` and `field` answer not on
screen unless the view's centre shows. In every build: `CurveChannelPicker` is an accessibility
radio group `curves.channels` ("Curve channel") of six `CurveChannelCell`s
(`curves.channel.<raw>`, spoken "Hue vs Hue" and "Hue vs Saturation" for the hue cells, value 1 on
the edited channel, a press is `onSelect`), and `DocumentPane.markerRow`'s name field is
`doc.marker.<id>.name` ("Marker name"). §7.9m, `STYLE.md` ("Steps and targets", and the pitfall
"a switch and a channel cell take no `state`"), `tools/proof/README.md` and `docs/manual-checks.md`
(GRD-21, VoiceOver) follow.

**A deviation.** NB4's two refusals run as `wait {until}`, not `click`: the background tier is
never prepared, and a click there is refused first by "the app is not active with this window key;
call demo_prepare on this project first" (the first Debug run's NB4 failed so). A wait resolves
the same target and its throw ends the run at once, so the sentences, the under-1 s bound and the
no-`down` check are the spec's; `marker-hit-unchecked` and `marker-first-match` turn the wait
`done`.

**The runs.** `make typecheck`: 0 errors, the 4 baseline warnings. `make gate` PASS 516 s (names
2 s, typecheck 9 s, fmt and lint skipped, test 259 s, app 245 s). `RC_PROOF_APP=release
demo_names_proof.py`: 12/12 rows, exit 0; NB3's hits `CurveChannelPicker Hue cell`,
`LookTileButton`, `TimelineContentView marker 5's flag, 42.0 pt a second`, `TimelineContentView the
lock switch of track 1, row 0`, `InspectorNameField`; NB4 a frame 1.40 pt, both refusals in 0.009–
0.010 s; NF1 `hue_hue` [120, 60] and `hue_sat` [240, 1.5] (a point 2.03° and 0.0113), master
unchanged; NF2 Leopard, then 7.0 s; NF3 Bridge; NF4 lock and hide each restored by ⌘Z; NF5
`black_white` then no look; the foreground tier 19.2 s. The Debug rows passed the same before it.

**The mutants** (`--mutant`, each a tree copy's Debug app; Z1 green in each): `channel-cells-gone`
CAUGHT (NF1: "the Hue channel is not on screen."), `channel-any-cell` CAUGHT (NF1: Master taken,
"[120.0, 120.0] is outside the curve's domain"), `marker-hit-unchecked` CAUGHT (NB4: Near B's wait
`done`), `marker-first-match` CAUGHT (NB4: Twin's wait `done`), `marker-field-unnamed` CAUGHT (NF3:
"the marker Marker 2's name field is not on screen."), `header-kind-gone` CAUGHT (NF4: "target is
one of …" without `header`), `look-kind-gone` CAUGHT (NF5: the same without `look`).
`header-row-unreflected` is NOT scored: its first two runs printed "CAUGHT", but NF4 failed
because no click was posted ("the app is not active with this window key; another app has the
front."), with `loginwindow` the frontmost app and the console not locked (`IOConsoleLocked`
false), so the idle wait let it through. Two controls against the tree's Debug app at that time
(`--only NF4`, `--only NF3`) failed the same way, so it is the host, not the mutant. The review
then narrowed the mutant's needle from "FAIL lock" to its own fingerprint, `→ [(True, False),
(False, False)] (want track 1 locked)` (the row taken as the index locks track 0 when asked for
track 1). A third run met the same host refusal and printed SURVIVED ("NF4 failed, but not for the
mutant's reason"), which is not a score either.

**Not filed, owed:** `header-row-unreflected`'s run with the Mac awake (the orchestrator, or the
owner); a row or mutant for the centre check of `look` and `marker` with `field` (a tile held half
under the inspector's fold is not a state the proof can pin without moving a default); the
timeline's drawn marker flags and header switches have no accessibility element (their views are
in the frozen `TimelineView.swift`): residue for an issue; the stories' retakes with the new
targets (`secondary_grading.py`'s hue beats, `markers_and_range.py`, `timeline_basics.py`,
`adjustment_clips.py`), owed to the next video batch; GRD-21, the owner's. Since FV3j the proof
treats "another app has the front" as owed, never scored (a `--mutant` run exits 2), so the
scoring run stays owed.

**After the review** (pass on the third review; two fix passes, the needle and this record): the orchestrator applied the `app/CLAUDE.md` and root `CLAUDE.md` edits below, corrected §7.9m's header to FV-48…FV-51 (a nit), and filed the timeline residue as #717. The marker id's `UInt32(clamping:)` nit and the centre guard's missing row go to the FV3i run; `header-row-unreflected`'s scoring run waits for an idle, awake Mac with FV3g's S1.

**CLAUDE.md edits (applied by the orchestrator):** `app/CLAUDE.md`'s demo-driver entry gains
`DemoTargets+TimelineBands.swift` (marker, header), `channel` and `look` in
`DemoTargets+Grade.swift`, and the identifiers `curves.channels`, `curves.channel.<raw>`,
`doc.marker.<id>.name`; its `VideoPane+Curves.swift` entry the radio group and `CurveChannelCell`;
its `DocumentPane.swift` entry the name field's identifier and label; the root `CLAUDE.md`'s list
of the driver's targets gains marker, header, channel and look.

## FV3i — the pipeline's owed items, phase 1 (2026-12-11)

The owed items that live in `tools/demo-video/`'s Python and one proof table: FV3f's "Not filed"
items 3, 4, 6 and 9, FV3e's item 2, and FV3g's missing `screens.py` row. Recorded in spec §11
FV-52…FV-57 before the code (the next free ids). The driver's items are phase 2, a second spec.

**What landed, per item.**
- FV3f 3, a shortcut key's keycap (FV-52): `cues.keycap` draws a shortcut as its keycap (⌃ ⌥ ⇧ ⌘,
  then the key: "⌃⌘U", "⇧⌘Z", "⌘Up"; none for a bare key or opt with a letter), and
  `cues.key_chip` gives a `key` step a KEY chip of it by itself; a dict `chip` lays over it, a bare
  key still needs its own, and `"chip": False` drops it. `cues.validate` refuses `"chip": False` on
  any step that is no key step (the menu arm would raise on it after the take). In `assemble.py`
  each planned chip carries whether it is automatic (a keycap chip with no `chip` key on its step),
  and `cues.thin_chips` drops an automatic one when the next kept chip, or the next show, begins
  less than 0.65 s after it, so it never meets the chip loop's 0.5 s floor over the next chip; an
  authored chip is never dropped, and the loop that floors and places the chips is unchanged.
- FV3f 4, "Rec." (FV-53): `voice.sentences` ends no sentence after a whole word of
  `voice.ABBREVIATIONS` (Rec, No, Fig, vs, approx) when whitespace and a digit follow; "No. It
  does" still splits, and every part stays a slice of the line.
- FV3f 6, a show exactly as long as its file (FV-54): the assembly reads the shown clip's end after
  `add_clip` and asks `cues.show_fit`: a clip past the show, or a shorter still, is trimmed; a
  movie ending at the show's end or up to 0.1 s before it is left whole (no `trim_end`, which made
  no change and stopped the assembly); earlier is refused in the old sentence with "(a movie may
  end at most 0.1 s before its show)". The media-duration check before `add_clip` is gone.
- FV3e 2, a caption over a press (FV-55): `cues.caption_covers` places every `down` row of a
  `"zoom": False` beat under no focus on the canvas (`cues.canvas_point`) and checks it against
  `cues.caption_box`, an estimate of `fj-caption.js`'s bar, grown by 8 px, of the caption on
  screen then. `assemble` answers the rows as `caption_covers`, and `build.findings` adds one
  `caption-covers-press` finding each.
- FV3f 9, a scope's plot (FV-56): `cues.plot_at(x, y, well=None)` gives a waveform's or a parade
  well's `at` past the 24 pt gutter, its four constants read against `ScopesPanelView.width`,
  `ScopeSlotView.inset`, `WaveformTraceView.gutter` and `ParadeView.gap`. `STYLE.md` names
  `choose` on `scopes.<slot>` and `plot_at`.
- FV3g, `screens.py`: `NOT_SHOWN` gains `RCDevDemoDriver`.
- `selftest.py` S21–S25 (thirteen rows), nine mutants in `demo_video_mutants.py` (twenty-one in
  its table), `tools/proof/README.md`'s section and `STYLE.md` (Narration, Steps and targets, Zoom,
  focus and chips, Showing a file, Captions, the findings list) follow (FV-57).
- FV3f 1, the Welcome window: filed as #718, not built.

**The runs.** `selftest.py`: 56/56 rows (the 43 before and the 13 new). All 28 stories pass
`cues.validate`. `demo_video_mutants.py --all`: 21/21 mutants caught at exactly their rows; FV3i's
nine: `keycap-bare-keys` [S21 keycap], `auto-chip-crowded` [S21 crowded], `chip-false-anywhere`
[S21 refused], `rec-ends-sentence` [S22], `show-trim-always` [S23 exact], `show-no-slack` [S23
slack], `cover-zoomed-beat` [S24 zoomed], `cover-any-time` [S24 time], `plot-no-gutter` [S25].
`mutant_anchors.py` PASS (2,424 mutants); `spec_index_proof.py` 1483/1483. `make gate` PASS 140 s
(names 2 s, test 137 s; typecheck, fmt, lint and app skipped, their inputs unchanged).
`RC_PROOF_APP=release screens.py --only 01-welcome`: 6/6, P2 pass (102 key literals: 52 pinned,
50 not shown). `build.py prototype --reuse` on a clone of the kept prototype take
(`tools/proof/work/fv3i/`, nothing written under `~/devel/framejob-videos`): exit 0, 34.93 s, 4
chips (as the kept report's), `caption_covers` [] (of its two `zoom: False` beats, Listen has
no caption, and Export's two presses land at canvas y 1028 and 631, clear of the default bar's
906–994), −14.0 LUFS at −2.2 dBTP; `findings`, row by
row: `dialog-too-tall` (take: the export sheet, 480 × 807 pt in 1440 × 810 pt of content, taller
than the default 720 pt), and `listen-not-heard` (assembly: the Listen beat's 1000 Hz at −91.0 dB
inside its span and −46.2 dB outside). Both are in the kept report of 2026-12-07 with the same
numbers, so neither is FV3i's.

**Filed:** #718 (`ai-drafted`, `low-priority`, `feature-video`), a take cannot record the Welcome
window or start a project from it.

CLAUDE.md edits owed: none.

**Owed:** phase 2, the driver: FV3f 2 (`panel {answer: open}` at Add Media…, Relink…, Locate…
and Add Background ▸ Image…), FV3f 5 (a timed `wait` posts nothing), FV3f 8 (`scroll` to an
off-screen section, and along the timeline), FV3e (a) (`demo_prepare` re-applies the stored pane
sizes), and FV3h's two (the marker id above `UInt32.max`, and the center guard's proof row and
mutant). The keycap chip, the crowded drop and the show fit ran in `assemble.py` on no take: the
prototype has no shortcut key and no show, and `selftest.py` holds only the pure functions; they
are owed to the next batch's first story with a shortcut key and a show. The stories whose key
steps change at their next assembly: `backgrounds.py`'s two ⌘Z (the first dropped, the second
chipped), and the ⌘A before a typed value, in `retype` (`effects.py`, `data_graphics.py`,
`motion_graphics.py`, `screencast_graphics.py`, `social_graphics.py`) and in `transitions.py`'s
Duration beat (its own steps, not `retype`): dropped when the typed value is short, chipped
otherwise.

**Review** (FV3i phase 1): pass, three nits. The orchestrator corrected FV-52's wording to the code (a key outside `KEY_NAMES` is upper-cased when one character and capitalized when longer). Left: two lines in `STYLE.md` and `tools/proof/README.md` run past the usual width, and a key step with `"chip": None` or `{}` counts as authored, so its keycap chip is never thinned (no story does this).

## FV3j — the pipeline's owed items, phase 2: the driver (2026-12-11)

The owed items that need the driver: FV3f's "Not filed" items 2, 5 and 8, FV3e's (a) and FV3h's
two owed checks, and the rule that keeps a machine path and a home folder off a take's screen.
Recorded in spec §11 FV-58…FV-64 before the code.

**What landed, per item.**
- FV3f 2, open panels answered ahead (FV-58): the take of FV-19's three lines before
  `beginSheetModal` at File ▸ Add Media… (`EditorViewController.addMediaFiles`, imports the file;
  8 lines added to the frozen file with `applyStoredPanes`), a media row's Relink…
  (`MediaPaneCommands.relink`), the Missing media sheet's Locate… (`RelinkSheetController.locate`)
  and Clip ▸ Add Background ▸ Image… (`EditorViewController+AddClips.swift`); File ▸ Open… is
  unchanged. The open's parse sentences and hit name "the next open panel". Relink… had no door a
  run could reach, so `choose {media, item}` picks from a media row's own menu
  (`MediaRowView.demoMenu()`, `DemoRowMenu`, a drawn secondary click with `button: 1`, FV-62).
- The private-path rule (FV-59): what a take can show lives under `/Users/Shared/Frame Job Demo`
  (`take.DEMO_ROOT`, `take.demo_folder()`: emptied, `0700`, refused as a symlink, another user's,
  or under a home, the temporary folder or `/private`, `/var`, `/tmp`): the subject copy, the
  spend ledger and each attempt's home, media, Exports and project, every one passed through
  `record.subject_paths` and `take.shown`. The lent keys, the assembly copy and the recorder stay
  in the per-user `mkdtemp` folder. `$MEDIA/<name>` and the story key `unimported`; a project
  holding media outside the attempt refused (`record.outside_media`); a `dialog` row's
  `file_panel` and `cues.system_panels` refuse a take that showed a system file panel, in
  `record.record` and before `build.py` assembles. `record.make_media` also makes the
  `unimported` files, and `validate`'s `make` check takes them.
- FV3f 5, a timed wait (FV-60): `.wait` in `DemoStep.postsNothing`.
- FV3f 8, `scroll` (FV-61): `DemoTargets+Scroll.swift` (`DemoScrollPlace`, `DemoScrollKind` and
  the conformances), `scrollPlace` and `scroll(to:by:in:)` in `DemoDriverTargets+Controls.swift`,
  `view(for:among:showing:)` and `section(_:among:showing:)`; `by` on the step; the log row's
  `dx`; `cues.targets` leaves a scroll's target out. The action band's arithmetic moved to
  `DemoTargets+Scroll.swift`, and the clip's x into `DemoClipTarget.x(along:)` in its own file
  (`demo_targets_proof.py`'s `at-unclamped` anchor stays there); `DemoTargets+Timeline.swift` is
  392 lines.
- FV3e (a), the panes (FV-63): `EditorViewController.applyStoredPanes()` and `demo_prepare`'s
  `panes`.
- FV3h's two (FV-64): `DemoArgs.id`; NB2's two refusals, NF6 and NF7 with their mutants.

**The runs.** `make typecheck`: 0 errors, the 4 baseline warnings. `selftest.py` 62/62 (S26
media, S27 panels, S28 root, S29 shown, S29 layout, S30 targets new). `demo_video_mutants.py`:
the seven new each CAUGHT at exactly its row (`media-any-name`, `cancel-in-story` [S26 media],
`system-panels-unread` [S27 panels], `root-under-home` [S28 root], `media-outside-nested` [S29
shown], `keys-under-shown` [S29 layout], `scroll-target-checked` [S30 targets]). All stories pass
`cues.validate`. `mutant_anchors.py` PASS; `spec_index_proof.py` 1490/1490. `make gate` PASS
(533 s; test 271 s, app 249 s) before the proof fixes below, and again at the end (`04-checks.txt`).
- `demo_reach_proof.py`, Release: RB1, RB2, RF1–RF6, RF8, RF9, Z1 ok in one run (foreground 22.5
  s): RF1 panes 245 / 320 at 1280 × 720 and 1600 × 900, the regions agreeing; RF4 one drawn
  `down` with `button` 1 and a `choose` row; RF5 the sheet reading the chosen path and
  "Change…"; RF8 `dx` 1446, the ruler 24 pt right of the header column, `by` −200; RF9 a
  `file_panel` row (`NSSavePanel` "Save"). RF7 failed its first form ("label below"): see #720
  below; with the fold read from the hit's frame in a 1280 × 480 window, RF7 ok on Release (the
  label 376 pt under the scroll view's bottom, then 8 pt under its top after `dy` 556; Markers 8
  pt under after `dy` 61).
- Its mutants (Debug tree copies): CAUGHT `addmedia-panel-shown`, `background-panel-shown` (each
  `(panel) FAIL file panels [('NSOpenPanel', 'Open')]`, once RF2–RF5 end with a 3 s timed wait:
  the first runs ended before the out-of-process panel came up and SURVIVED on the media part
  alone), `timed-wait-posts` (RB2 and RF6: one `activate` row), `panes-not-reapplied` (162 / 259
  at 1280 × 720, 205 / 324 at 1600 × 900), `timeline-scroll-vertical`, `file-panel-unflagged`.
  `section-onscreen-only` and `label-onscreen-only` SURVIVED (RF7 passed under both): expected
  survivors, marked so in the table (#720). `relink-panel-shown` and `locate-panel-shown` met
  "another app has the front" (the lock screen came up mid-run) and exited 2: owed.
- `demo_names_proof.py`: Debug 8/8 foreground (NF1–NF7, Z1; NF6 16 pt of the 65 pt tile showing,
  NF7 6 pt of the 22 pt field), NB1–NB4 ok; Release P1, P2, NB1–NB4, NF2–NF4, NF7 ok, NF1, NF5 and
  NF6 failed before the fix below. Mutants CAUGHT: `clip-id-clamped`, `marker-id-clamped` (NB2:
  "started run"), `look-centre-unchecked` (NF6), `field-centre-unchecked` (NF7).
- `demo_driver_proof.py` 21/21, `demo_targets_proof.py` 17/17, `demo_lane_proof.py` 8/8, Release.

**Found.** (1) FV-63 makes the proofs' pinned 300 pt timeline hold exactly at 1280 × 720, where
`demo_prepare`'s rescale had left about 225 pt: the Color sub-tab's Curves and Look then sat
below the inspector's fold, and NF1 and NF5 failed on Release. `demo_names_proof.py`'s foreground
tier is now prepared at 1280 × 800 (NF6 at 720, NF7 at 560, each where its section scrolls past
the strip); the driver, targets and lane proofs pass unchanged. (2) #720: an inspector control
scrolled below the fold is answered on screen, because AppKit answers a non-empty `visibleRect`
for it (`OptionPopupControl at 1066,-182` in a 480 pt window). On that Release run NF1's drag was
posted at such a point and landed on the pane divider, and `mcp.py` printed `DEFAULTS MOVED in
com.kgalligan.FrameJob: FrameJobTimelineHeight` (other Frame Job pids: none): the owner's own
timeline height now reads 339. Its value before is not known (FV-47 recorded 161 on 2026-12-09);
it is the owner's to set back. Nothing else was written to the owner's domain.

**Filed:** #719 (`ai-drafted`, `low-priority`, `feature-video`), the open panels no take can
answer ahead (Import Captions…, Import LUT…, a cursor file, a graphic's font and asset, a camera
log LUT), which now refuse a take; #720 (the same labels), the on-screen rule of the generic
inspector targets.

**Owed** (the orchestrator's, with the owner, on an awake and unlocked Mac): the final whole
Release run of `demo_reach_proof.py` (RF2–RF5 gained the 3 s wait after the Release run) and of
`demo_names_proof.py` (at 1280 × 800); the mutants `relink-panel-shown` and `locate-panel-shown`;
the first full take under `/Users/Shared/Frame Job Demo` (no check here records one); and the
owner's `FrameJobTimelineHeight`.

**Review** (pass on the second review; one fix pass: `demo_names_proof.py` now treats "another app has the front" as owed, a `--mutant` run exiting 2). The orchestrator applied the `CLAUDE.md` edits below and three doc nits (the names proof's README section and docstring, FV3h's front sentence). The owner's `FrameJobTimelineHeight` (339 after the Release run; 161 when FV-47 measured it) is the owner's to set; no foreground Release run until the owner is at the Mac (#720).

**CLAUDE.md edits (applied by the orchestrator):** `app/CLAUDE.md`'s demo-driver entry: the new `DemoTargets+Scroll.swift`
(`DemoScrollPlace`, `DemoScrollKind`, `DemoRowMenu`, the scroll conformances), the open answered
ahead's five takers (`addMediaFiles`, `MediaPaneCommands.relink`, `RelinkSheetController.locate`,
`addImageBackground(_:)`, File ▸ Open…), `EditorViewController.applyStoredPanes()` and
`MediaRowView.demoMenu()`; the root `CLAUDE.md`'s driver paragraph: the open answered ahead
(Add Media…, Relink…, Locate…, Add Background ▸ Image… beside File ▸ Open…) and `demo_prepare`'s
`panes`.
