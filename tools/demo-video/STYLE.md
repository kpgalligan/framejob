# Writing a Frame Job feature-video storyboard

For whoever writes the next `stories/<name>.py`. The pipeline's decisions are spec §11 FV-22…FV-34
(`designs/spec/11-decisions/feature-videos-2.md`); the demo driver's steps, targets and log rows
are spec §7.9m (`designs/spec/07.9m-agent-demo-driver.md`, FV-1…FV-21); the road map, its
record and the list of videos are `designs/feature-videos.md`. The pipeline is Doctored's, ported
(`~/devel/doctored/scripts/demo-video/`, read-only). Copy `stories/prototype.py`: its docstring
names the code path each beat follows (the controller, the menu action), as every story's must.

## Formats

Set `"format"` and `"pages"` (the `docs/site/src/content/docs/<page>.mdx` paths, no extension,
the video belongs on).

- **long**, 90–110 s, a major feature: title, 2–3 explainer beats (motion graphics,
  `graphics/fj-*.js`), the app beats, outro.
- **short**, 30–60 s, one focused feature: title, at most one explainer beat (`"explain": []` is
  fine), 2–4 app beats, outro. Its title card may be 3 s instead of 4.5.

`python3 tools/demo-video/build.py <story> --plan` voices every line and prints each beat's least
length; check the total against the format before recording. A beat is estimated as the take
schedules it (FV-36): its steps in order, each cue moving the clock on to when the narration
reaches its words (never back), so a beat's steps that fit inside its narration add nothing. A
wait with `cut` counts as the seconds it keeps, as the video will (the recording still counts its
whole `expect`).

## Narration

- Short lines in Frame Job's own terms: the menu path, the button's title, the section's name.
- Never mention or compare with another editor.
- Say only what the code shows is true. Read the handler before writing the line; a line about
  behavior the take does not show does not go in.
- The story's `about` holds the title, the description and the tags (`<slug>.meta.json`).
- The house voice is ElevenLabs' Matilda; `"voice": "say"` (or `--voice say`) uses macOS `say`,
  free, for a draft or a prototype.
- No "/" in a line: the voice reads it aloud (0.64 s on the slash of "In/out"). Say "the range
  you marked", "and" or "or" instead. Every mode of `build.py` prints `warning: <where>: the voice
  reads "/" aloud: <line>` for each line that has one (FV-38).
- "Rec. 709" stays one caption: a full stop after Rec, No, Fig, vs or approx (`voice.ABBREVIATIONS`,
  case as written) ends no sentence when a number follows it (FV-53). "No. It does" still splits.

## Timing

- A cue, `{"cue": "words", "lead": s}`, starts the steps after it when the narration reaches
  those words. Put the click that a line names on its words ("Click the ruler").
- Hold every visible result at least 2 s before the next change (`settle`, a beat's `tail`,
  `min`). A result shown for half a second is a retake.
- Slow work is waited for, never guessed: `wait {until: {"button": "Show in Finder"}}`,
  `{"until": "no-sheet"}`. A long wait takes `cut {keep, chip}` and `expect`. `wait {until:
  "idle"}` is the Export Queue and the analysis lane (FV-8): the export sheet's own Export…
  writes behind the Exporting sheet, not the queue, so wait for that sheet's Show in Finder.

## Steps and targets

Every step is §7.9m's: `move`, `click` (`count`, `state`, `modifiers`), `drag` (`from`, `to` or
`by`, `seconds`, `modifiers`), `slide`, `choose`, `pick` (`target`, `color: "#rrggbb"`), `scroll`
(`target`, `by`, `seconds`), `key`, `type`, `menu` (`path`, `state`), `wait` (`seconds`, or
`until` and `timeout`), `place` and `panel`. Each takes `glide` and `settle`; any other key is
refused by name.

- `scroll {"target": …}` brings a target on screen whether or not it shows (FV-61): an inspector
  target (a `{"label"}`, an `in` target, a `{"section"}` header, a `{"look"}` tile, a marker's
  name field) lands 8 pt under the inspector's top; a timeline target (`clip`, `edge`,
  `timeline`, `ruler`, `playhead`, `action`, `marker`, `header`) lands 24 pt right of the header
  column and its row 8 pt under the ruler, a hand scroll along the timeline. `scroll {"target":
  {"id": "timeline.content"}, "by": [-200, 0]}` moves by an offset instead (x right, y down).
  `--check` does not resolve a `scroll` step's target: bringing it on screen is the step's point.
- A timed `wait {seconds}` posts nothing (FV-60): it never brings the take's window back over a
  window the beat just opened (File ▸ Open…'s second project), so the next step that clicks
  decides what is in front.

- `pick {"target": {"label": "Tint", "in": "graphic.properties"}, "color": "#2a9d8f"}` sets an
  inspector color swatch (a graphic's color property, a text or shape color, a gradient stop):
  the pointer glides to the swatch, the click is drawn, and the color lands as one undo step
  through the swatch's own press and the color panel's action. The Colors panel is never shown
  in a take (FV-35): narrate the new color, not the panel.

- Generic targets: `{"id"}` (an accessibility identifier, with `at` fractions and `in`),
  `{"button"}`, `{"slider"}`, `{"label"}`, `{"row"}`, `{"tab"}`; `"in": "<section>"` narrows one to
  an open inspector section.
- The timeline: `{"clip": name, "track", "nth", "at"}` (a clip's shown name; a split's pieces
  share it, so name the piece with `nth`, 0-based in start order; `at` 0 and 1 are held clear of
  the trim edges), `{"edge": {clip, "side"}}` (a drag trims; with `["opt", "shift"]` it rolls),
  `{"timeline": {"time", "track"}}`, `{"ruler": seconds}`, `{"playhead": true}`,
  `{"action": {clip, "number", "edge"}}`.
- The inspector: `{"inspector": "Clip/Picture"}`, `{"section": "Transform"}` (a header; `click
  {state}` opens or closes it).
- The viewer: `{"viewer": [x, y]}` in canvas pixels, `{"handle": {clip, "which"}}`.
- `{"media": name}` (a drag from it is drawn, not posted, and lands in one undo step;
  `choose {"target": {"media": name}, "item": "Relink…"}` picks from the row's own menu, never
  shown, with a drawn secondary click: the one door to Relink…, FV-62), `{"word": text}`,
  `{"wheel"}`, `{"strip"}`, `{"curve"}`.
- The Curves channel picker: `{"channel": "Hue"}` (Master, Red, Green, Blue, Hue or Sat) clicks
  that cell; pick the channel before a `{"curve"}` drag on a hue curve (FV-48).
- Markers: `{"marker": name}` (or its whole id) is its flag on the ruler: `click` with `count: 2`
  renames it (then `key cmd+a`, `type`, `key return`), and a drag to `{"ruler": seconds}` moves
  it. Two markers of one name fail at once; name one by its id. `{"marker": name, "field":
  "name"}` is its name field in the Document tab's Markers section (`select_inspector_tab` to
  `doc.markers` in `setup`).
- A track header's switches: `{"header": {"track": name | index, "switch": "hide" | "mute" |
  "lock" | "solo" | "mix"}}`.
- The Look gallery: `{"look": "Black & White"}` clicks the tile of that name (`None` removes
  the look); the tile's middle must show, so bring the Look section on screen first.
- The scopes: `choose {"target": {"id": "scopes.top"}, "item": "Parade"}` picks a slot's scope
  (`scopes.<slot>`). `{"id": "scopes.<slot>.trace", "at": [x, y]}` is the whole trace, its
  0/50/100 gutter included: `cues.plot_at(x, y)` gives the `at` for fractions of a waveform's
  plot past the 24 pt gutter, and `cues.plot_at(x, y, well=0 | 1 | 2)` of a parade's red, green
  or blue well (FV-56).
- The toolbar and timeline bar have identifiers: `toolbar.play`, `timelinebar.split`, and the
  rest in FV-20.
- `choose {"target": {"id": "timelinebar.addshape"}, "item": "Arrow"}` picks from Add Shape's
  menu (FV-40): the click is posted, so the menu opens on screen, the pointer is drawn to Arrow
  and clicks it, and the shape lands as one undo step. No ↓ and Return steps; the keys the pick
  posts are its own and never logged. Add Shape is the one button that pops a menu the driver
  knows; `choose` on any other plain button fails at once.
- The Clip tab's action lane (FV-39): select the action first with `click {"action": {"clip":
  "Box", "number": 1}}`. Then `choose {"target": {"id": "actionlane.curve"}, "item": "In Out"}`
  sets its curve (Linear, In, Out, In Out, Smooth); its start and length are typed as a person
  does: `click {"id": "actionlane.start"}` (or `actionlane.length`), `key cmd+a`, `type` the
  seconds, `key return`. `actionlane.addaction`, `actionlane.zoomtoregion`,
  `actionlane.zoomback` and `actionlane.remove` are clicked.

Step keys the builder reads and the driver never sees: `{"cue", "lead"}`, `chip`, a wait's `cut`
and `expect`, and `late` (the step's target appears only mid-take, such as a split's second piece
or a sheet's button; `--check` does not resolve it).

## Zoom, focus and chips

- A beat inside a sheet takes `"zoom": False`: auto zoom chases the controls into a corner and
  loses the picture the sheet changes.
- A beat's `"focus": {"scale": 2, "beats": 1}` zooms on its drags when the detail is too small
  at 1080p; `"on": "moves"` centers it on where the beat's move steps rest, `"on": "presses"` also
  takes every click. Its zoom is placed in uncut time, so a story cannot have both a focus and a
  cut wait.
- Every menu step gets a chip over the top left of the canvas for 3 s; a step's `"chip"` props
  change its text or place. A shortcut key step (⌘, ⌃, or ⌥ with an arrow, Return, Tab, Delete
  or Esc) gets a KEY chip of its keycap by itself (⌃⌘U, ⇧⌘Z, ⌘Up; FV-52), and its `chip` props
  change it. A bare key (space, J, K, L) has no keycap, so give its step a `chip` naming the key
  and what it did. A save answered ahead shows nothing on screen: chip the click that writes it.
  A beat's `"chip": (label, text)` stays up through the beat.
- `"chip": False` drops a key step's keycap chip. It is a key step's alone: `validate` refuses
  it on any other step by name.
- A keycap chip a step did not ask for is left out when the next chip or show begins less than
  0.65 s after it, so a quick ⌘A before a short typed value shows no chip. An authored chip is
  never left out.
- Any other step's chip lands at that step (FV-38): at its own press, else where its last move
  came to rest (a `move` step's chip appears as its glide stops), else when it began. Every chip
  ends 0.15 s before the next chip, and before the next show.

## Showing a file the take wrote

A beat can show a file its take saved, framed as the result over the cut (FV-37):
`"show": {"file": "$EXPORTS/<name>", "seconds": 3.0, "label": "SAVED", "text": "<name>"}`, only
`file` required. The file must be saved by a `panel {answer: "save", file}` step in that beat or
an earlier one; a still (`.png`, `.jpg`, `.jpeg`, `.heic`), a `.gif` or a movie (`.mp4`, `.mov`,
muted; exactly `seconds` long, longer, or up to 0.1 s short, FV-54). `seconds` is at least 2.

- The show is the beat's last `seconds`, ending 0.2 s before the beat does: the take holds the
  beat that long after its last step ends (`--plan` counts it), so the last step's result stays
  on screen under the show's scrim. Put the step that writes the file early enough in the beat
  for the narration to say what the show then shows.
- The take copies its Exports folder to `out/<slug>/work/exports/`; a take recorded before the
  show existed kept none, so a story that adds a show takes a new take, not `--reuse`.
- In the cut the canvas dims, a plate with the label over the text appears, and the file sits in
  its window, at most 1224 × 688 and twice its size, centred above the caption bar; a GIF plays
  as it loops. Both fade over 0.3 s.
- **A show beat sets no `caption`.** The caption bar is in front of the shown file, and the show
  clears only the default bar (one line at y 906–994): a bar lifted to `"y": 310` spans 806–894,
  over a 1920 × 1080 file's window, whose foot is at 860.
- Drop a chip that only named the file the show now shows.

## Listen beats

The take records Frame Job's own sound as its own track (`system_audio`, FV-23), and the cut
mutes it everywhere but a **listen** beat: `"listen": True`, with `min` (seconds) and no `say`.
In the cut the beat's span of the recording's sound is copied onto a `Take audio` track that
ducks the narration and the bed, so the viewer hears what the app played (before and after
Enhance Voice, say). A listen beat takes no `cue` step (a cue is timed from narration) and no
`cut` wait.

Give a listen beat a `tone` (Hz; `min` at least 2) when the sound holds a frequency the rest of
the cut does not: the build measures it in the export (`report.json`'s `listens[].tone`, inside
the span against outside it), and under 6 dB apart is the finding `listen-not-heard`. The bed
holds 440 Hz and nothing above 523 Hz, so a test tone is 1000 Hz. A take whose recording has no
sound (`take.audio_tracks` 0) stops a listen story before the assembly, and a muted output
stops it before anything is voiced: unmute the Mac first.

## Captions

`"captions": True` puts the narration's sentences on screen as `fj-caption` clips on a
`Captions` track (near the foot). A beat's `"caption": {"x", "y", "width"}` moves the cues that
start in it (1080-line units from the frame's center, and the wrap width): beside a tall sheet,
or away from what the line is about.

A caption bar over a press is the finding `caption-covers-press` (FV-55), naming the beat, the
bar's place and the press: move that beat's caption. It is checked only in `"zoom": False` beats
under no focus, where the screen is unzoomed, and the bar's size is an estimate from
`fj-caption.js`'s type, so a bar near a press in a zoomed beat is still yours to see.

## What the take opens

A take launches its own copy of the Release app on a cleared domain and a private home (FV-26):
`"media"` lists files in `$FJ_DEMO_VIDEOS/footage/` (default `~/devel/framejob-videos/footage/`),
cloned into the take's folder and imported in order; a missing one is made by the story's
`"make": {name: callable(path)}`, which also writes its row in `footage/CREDITS.md`.
`"setup": callable(client, take)` makes MCP calls on the new project before the recording (place
a clip, name it, add a track): `take` holds `media` (`{name: id}`), `project` (pass it as every
call's `project`), `exports`, `folder` and `media_folder`. The project is then saved, closed and
opened again, so the undo stack starts empty and report.json's `take.history` is exactly what the
take did.

- `"unimported"` lists footage cloned into the take's media folder beside `media`'s and NOT
  imported (it shares no name with `media`): a file the take itself opens, with `panel {answer:
  "open", file: "$MEDIA/<name>", ahead: true}` before Add Media… (FV-59).
- Everything the subject is handed lives under `/Users/Shared/Frame Job Demo` (FV-59): the
  subject copy, the spend ledger and each attempt's home, media, Exports and project, so a path
  the take shows (the Missing media sheet's, Settings' MCP pane's, a refusal's) names no home
  folder and no machine folder. The lent keys, the recording copy and its folders stay in a
  per-user temporary folder. One take at a time uses the folder; a take empties it first. A
  `launch` value that is a path must be inside it, and a project that holds media outside the
  attempt's folder is refused.

- The copy starts from an empty preferences domain, so the inspector's sections and snapping are
  at their defaults. Snapping off goes in `"launch"` (`["-FrameJobSnappingEnabled", "NO"]`).
  A section is opened or closed by a click step, never a launch argument: a section pinned by
  `-FrameJobInspectorSection.<id>` snaps back to the pin whenever the pane rebuilds (the playhead
  entering an action, say), overriding the click that changed it (the Film in 3D pilot's trial).
- `"content": [w, h]` is the recorded window's content in points, 16:9, 1280 × 720 by default.
  At that size the inspector's scroll view may be only 206 pt tall (fv1b measured it against the
  curve editor's 292 pt plot): a Color-tab story takes a larger `content` (up to 1728 × 972 on
  the built-in display).
- `"cloud": ["assemblyai"]` and `"assistant": True` lend the take copies of the owner's keys
  (FV-27); give `"cloud_seconds"` (the audio a take sends) and `"assistant_budget"` (dollars an
  attempt) so the $20 ledger can refuse a take before it starts (FV-28).

## Panels and save panels

- A take never shows a system open or save panel: its sidebar shows the person's own folders.
  A take whose log has a `dialog` row with `file_panel` true is refused, and nothing is
  assembled (FV-59).
- A save is answered AHEAD: `panel {answer: "save", file: "$EXPORTS/<name>", ahead: true}` before
  the step that opens the save panel (the export sheet's Export…, File ▸ Save Frame…), which then
  shows no panel and writes into the take's own Exports folder; report.json's `take.exports`
  lists what landed, with its bytes. A plain `save` and `choose` are refused at parse.
- An open is answered AHEAD too: `panel {answer: "open", file: "$MEDIA/<name>", ahead: true}`,
  `<name>` in `media` or `unimported`, before the step that opens the open panel: File ▸ Open…,
  File ▸ Add Media… (imports it), a media row's Relink… (`choose {media, item: "Relink…"}`), the
  Missing media sheet's Locate… and Clip ▸ Add Background ▸ Image… (FV-58).
- A run that ends clears an answer given ahead (FV-19), and every cue starts a new run: put the
  `panel` step after the beat's last cue before the click it answers, in the same run. The
  prototype's first take put it first and the system save panel showed.
- The export sheet is 807 pt tall: at the default 720 pt content its Export… is off camera. A
  story that presses it takes `"content": [1440, 810]`.
- `panel {answer: "cancel"}` is refused in a story: a take never shows a panel to cancel.
- `place {window, at}` moves another window (the Export Queue, Settings) over the run's window.

## Pitfalls

- An inspector checkbox (`OptionCheckboxControl`) takes no `state`: click it without, and set its
  starting value over MCP in `setup` (FV-6). `pick` sets a swatch with the Colors panel never
  shown; a `click` on a swatch opens the panel as a person's does, so a take never clicks one.
- A move on the canvas inside a clip's action is held: put a handle drag before the action
  starts, as `demo_targets_proof.py` TF7 does.
- An inspector section must be open for `in`: open it with a `click {section, state: true}`;
  a `scroll` then reaches it, or the control in it, even below the fold.
- A `scroll` brings its target on screen; a click on a target still off screen waits 3 s and
  fails. Scroll to a far timeline time or an inspector row before the step that clicks it.
- The save answered ahead is taken only by the export sheet's commit and Save Frame (FV-19), and
  the open answered ahead only by the five open panels above (FV-58); the caption and graphic
  save panels, Import Captions…, Import LUT…, a cursor file, a graphic's font and asset and a
  camera log LUT show a system panel, which refuses the take.
- A JSON `true` is not a clip id, a track index or an action number, and an id above
  4294967295 is no id: each is refused (FV-33, FV-64).
- A switch and a channel cell take no `state`: click a header switch or a Curves channel cell
  without it, and set the track's switch over MCP in `setup` when a take needs a starting value.
- Return in a sheet's text field presses its default button; a click into a text field leaves
  the caret after the old value: `cmd+a`, then `type`.

## Story keys at a glance

- Story: `slug` (hyphens), `format`, `pages`, `media`, `make`, `setup`, `launch`, `content`,
  `title` (`fj-title`'s kicker, title, subtitle), `intro`, `explain`, `beats` (a list or a
  zero-argument callable), `outro` (`say`, optional `next`), `about` (`title`, `description`,
  `tags`); optional `captions`, `cloud`, `assistant`, `assistant_budget`, `cloud_seconds`,
  `voice`, `music`, `music_volume`, `chip_at`, `unimported`.
- Explainer beat: `name`, `say`, `overlays` (`[{name, props, at, duration, mark_words}]`: an
  `fj-card` or `fj-timeline` lights each row or clip as the narration reaches its words), `tail`
  (0.8 s past the line), `min`. An `fj-card`'s detail column starts 300 units in, or past its
  widest label when that is wider, and its footer draws every space it is given: write a
  footer's spaces as you want them seen (FV-38).
- App beat: `name`, `say`, `steps`, `tail` (0.7 s), `min`, `zoom`, `focus`, `chip`, `caption`,
  `show` (a file the take wrote; then no `caption`); or `listen: True` with `min` and an optional
  `tone`, and no `say`.
- Refused by name (Doctored's, not taken here): `photo`, `document`, `make_document`, `open`,
  `files`, `view`, `models`, `working_limit_gib`, `alerts`, `relaunch`, `unsaved_session`,
  `terminal`, `app_folder`, `youtube`.

## Finding problems is part of the job

Every take reports the problems it shows, in Frame Job and in the pipeline: confusing or wrong
labels, truncated text, flashes, slow or blank previews, layout problems, controls hard to reach,
wrong behavior, crashes, and bugs met in the assembly copy (cursor files, auto zoom, graphics,
captions, export), which are Frame Job's too. Say what you did, what happened and what you
expected.

Any sheet, panel or modal window taller than the recorded content (720 pt by default), or
reaching past one of its edges, is a **dialog-too-tall** problem: name it and its menu path, its
height and the content's. Report it even when the story enlarges `content` to make the video
work. The run logs every sheet and modal window it sees, and report.json lists them as `dialogs`,
with the ones past the content as `dialog_overflows`.

report.json's `findings` carry what the build saw itself (FV-32): each dialog past the content,
a cursor problem, a graphic or export warning, loudness more than 0.5 LU from −14, a moved key of
the owner's domain, a `Frame Job: ` line in a log, a flat picture, `take-audio-missing`,
`listen-not-heard` and `caption-covers-press`. What you see that the build cannot goes in `out/<slug>/notes.md`. The scripts
file nothing: the batch's filer step searches the open issues, then files one per problem with
`ai-drafted`, `feature-video` and `low-priority` (unless it is urgent by the root CLAUDE.md's
rule).

## Checking a video

1. `--plan`, then `--check`, then a plain run (one take, after the screen lock and 60 s without
   input, then the assembly); `--reuse` re-assembles the last take when every beat's length
   still fits.
2. Look at every still in `out/<slug>/stills/` (title, explain*, beat*a/b at the middle and end
   of each beat, the end taken before a focus zooms out, before a show begins and before the
   outro card; show*.png at the middle of each show), or one contact sheet of them:
   `montage -font /System/Library/Fonts/Supplemental/Arial.ttf out/<slug>/stills/*.png -tile 6x
   -geometry 480x270+4+4 out/<slug>/stills/contact.png` (without `-font` it fails here with
   "unable to read font").
   A video passes when its stills are clean: the result each line names is on screen, nothing is
   cut off, no chip covers what matters.
3. report.json: `take.history` holds the edits the story made, `shows` lists each show's file,
   kind, size and span, `take.owner_prefs_changed` is empty, `export.loudness` is −14 LUFS, each listen tone passes, `spend.dollars` is what you
   expected, and `findings` is read row by row.
4. `python3 tools/demo-video/catalog.py` adds it to `~/devel/framejob-videos/catalog.json` and
   `CATALOG.md`.

## Background checks

`python3 tools/demo-video/build.py <story> --check` checks a story without a take: a copy of the
Release app under `com.kgalligan.FrameJob.demo-video.check-<pid>` (a domain of its own, so it
never clears another agent's), never prepared, on the story's project; every beat's driver steps
with a bogus last step must be refused naming that step (every step before it parsed), and every
target not on a `late` step must resolve with one `wait {until, timeout: 1}`. It voices nothing
and reads no key. A background run posts no event: clicks, menus and sheets need a take.

## Builds, takes and stopping them

- Every build and every foreground run goes through `python3 tools/demo-video/screen_lock.py
  <command…>`: it holds the Mac's one screen lock (Doctored's file), because a build during a
  take drops frames from the recording. `build.py` takes the lock itself for the take and again
  for the assembly; never run it under anything else that locks the same file, or it waits for
  itself forever.
- A take prints `worst case N s` before it takes the lock. Run it in the background, wait for it
  once up to that bound, and stop it only with `kill -TERM <build.py's pid>`: its clean-up then
  stops both instances, withdraws lent keys, deletes the copies' domains and writes the spend
  line. SIGKILL runs none of that.
