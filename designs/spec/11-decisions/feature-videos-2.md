# Spec §11 — decisions: feature videos, part 2 (road map "feature-videos" FV0, from 2026-12-07)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md). Part 1 is [`feature-videos.md`](feature-videos.md) (FV-1…FV-21, the
demo driver).

FV-22…FV-34 were recorded at FV0, before its code: the feature-video pipeline ported from
Doctored's (`~/devel/doctored/scripts/demo-video/`, its ADR `designs/demo-video-driver.md`,
decisions DV-1…DV-25, cited here as "DV-n") into `tools/demo-video/`, and two small fixes to
the driver's targets that fv1b's review asked for. The road map is `designs/feature-videos.md`;
the storyboard guide is `tools/demo-video/STYLE.md`.

- **FV-22 — Two renamed copies of the tree's Release app: the subject and the assembly.**
  `take.demo_copy(folder, kind)` first holds the Release executable to `proof_app.require_fresh`
  (a build older than an input is refused, naming it and `make app`), clones the bundle with
  `cp -c -R` (else `cp -R`), sets `CFBundleIdentifier` with `plutil` to
  `com.kgalligan.FrameJob.demo-video` (the subject, which a take drives) or
  `com.kgalligan.FrameJob.demo-assembly` (the instance that records and assembles), and signs
  the copy ad hoc (`codesign --force --deep --sign -`). A background check's copy takes a `tag`
  (letters, digits and hyphens, at most 40) and the identifier `…demo-video.<tag>`, so one
  agent's copy never clears another's domain (DV-22). A copy's preferences domain is cleared
  before every launch and deleted after it (`take.clear_domain`: `defaults delete` in
  `proof_defaults.read_env()`, then the plist under the real `~/Library/Preferences` unlinked;
  it refuses any identifier but the two and a tagged subject's), and `forget_demo_copy`
  unregisters the copy from Launch Services (`lsregister -u`). Why: a plain Release instance
  reads the owner's `com.kgalligan.FrameJob` domain and no environment moves `UserDefaults`
  (#238), so a take that opened a section or turned snapping off would write there; a copy
  writes its own, which `mcp.py`'s guard sees empty at the launch and gone before the compare.
  The recorder is a copy too, not the installed app (which lags the tree) nor the plain one
  (which shares the owner's domain). The risk accepted: the recorder leaves out its own
  bundle's windows by identifier (`ScreenRecorder+Content.swift`, `ownBundleID`), so the
  subject, under another identifier, is recorded; the first take confirms it (the FV0 record).

- **FV-23 — The assembly copy records the take.** `record_screen {project, display, size:
  "best", rate: 60, cursor: "separate", show_clicks: true, system_audio: true, seconds, path}`
  into the take's `work/takes.framejob` and `work/takes/`; `display` is 0 when the prepared
  screen's `display_id` is the main display's, 1 when it is the other of two, and with three or
  more it is refused before recording (`record.display_index`: the recorder lists the main
  display first and the rest in an order Python cannot read), and `seconds` is Doctored's estimate
  (`min(600, ceil(WARMUP + Σ estimate × 1.25 + 6))`), so a recorder whose builder died stops by
  itself. The recorded cursor file's `display_id` must be the prepared screen's, else the
  attempt fails naming both. The crop to the window's content is the assembly's, from that
  file's geometry (`cues.crop`). The Screen Recording grant is checked before anything is
  voiced or launched (`take.screen_recording_granted`, `CGPreflightScreenCaptureAccess`: the
  copy records under the grant of the process that launches it), and a take is refused
  without it. After a take one frame of the cropped content, at the middle of the first app
  beat, is measured (`take.flat_picture`, ffmpeg's `signalstats`): a `ymax − ymin` under 16 is
  the finding `flat-picture` (a black or blank capture).

- **FV-24 — One screen lock for the Mac, Doctored's file.** `~/devel/doctored-videos/.take.lock`,
  whatever `$FJ_DEMO_VIDEOS` says, so Doctored's and Frame Job's takes never overlap and no
  build runs beside either. A build holds it for the take and again for the assembly (its
  export takes every core), not across the gap. `tools/demo-video/screen_lock.py <command…>`
  holds it around any command and sets `FJ_SCREEN_LOCK_HELD` for its child, in which
  `take.take_lock` is a no-op; anything else that locks the same file sets nothing, so a
  `build.py` run under it would wait for itself forever and never is.

- **FV-25 — Idle, input, attempts and stopping, as DV-5 and DV-21, bounded.** Before each
  attempt the build waits for `--idle` seconds (60) without keyboard or mouse input, for at most
  `--idle-limit` seconds (300), and past it ends: "no N s without keyboard or mouse input in M s;
  nothing was recorded. Run it again when the Mac is free." During an attempt every key, press,
  release, drag or scroll, and a bare pointer move on the recorded screen, is an input reset
  with its time; an attempt with one is taken again, up to `--attempts` (3). A build prints
  `worst case N s` before it takes the lock: `attempts × (idle_limit + recorded +
  ATTEMPT_OVERHEAD) + ASSEMBLY_ALLOWANCE` (`record.worst_case`). A build is stopped by SIGTERM
  or SIGHUP, never SIGKILL: `take.on_signals` makes the first of either a `SystemExit(128 +
  signum)` in the main thread, with both then ignored so a second cannot cut the clean-up short,
  so every `finally` and `atexit` runs; `screen_lock.py` passes a signal on to its child as
  SIGTERM and waits for it. SIGKILL runs none of the clean-up (`mcp.py` starts each instance in
  a session of its own, so it outlives its builder) and is not survived: no pid file, no sweep.

- **FV-26 — An attempt is its own launch of the subject on a cleared domain.** A private home
  (`CFFIXED_USER_HOME`), `-RCDevDemoDriver YES`, `-RCSecretFolder` and `-RCSpendFolder` on the
  take's own folders, plus the story's `launch`; the story's media cloned into the take's
  folder and imported in order; then `new_project`, `import_media`, the story's `setup`,
  `save_project`, `close_project` and `open_project`, so the undo stack starts empty and what
  the take did is exactly what an undo walk reads back after it (`take.history`, oldest first);
  the take's Exports folder (where a `panel {file: "$EXPORTS/<name>"}` writes) is listed with
  each file's bytes. A launch goes through `mcp.launch`, so its defaults guard holds every copy's
  domain. Each attempt closes and stops its subject (`Instance.stop`: terminate, clear the
  domain, remove the scratch socket), so a retake starts from nothing a failed run left.

- **FV-27 — Keys are lent as copies and withdrawn.** A story that names `"cloud":
  ["assemblyai"]` or `"assistant": True` gets `0600` copies of the owner's `assemblyai-key` or
  `anthropic-key` (Frame Job's Application Support folder, read file to file, never into a log,
  an argument or the environment) in a `0700` folder that the take's `-RCSecretFolder` names;
  `take.withdraw_keys` deletes them in a `finally`, reached on SIGTERM and SIGHUP too (FV-25).
  `RC_ASSEMBLYAI_KEY`, `ANTHROPIC_API_KEY` and `RC_ASSISTANT_BASE_URL` are removed from every
  launch's environment, so a take reads no key but a lent one and reaches no stand-in server.
  No script opens `.secrets/`, prints a key or writes under the owner's support folder.

- **FV-28 — Spend: a $20 ledger, refused before voicing.** `spend.LEDGER` is
  `~/devel/framejob-videos/spend-ledger.jsonl`, fixed whatever `$FJ_DEMO_VIDEOS` says. A take's
  reserve (each attempt's AssemblyAI seconds at `AssemblyAIRates`' $0.21 + $0.02 an hour, and
  `assistant_budget`, $1 by default, an attempt with the Assistant) is refused before any line
  is voiced when the ledger's total plus it would pass `spend.CAP`, naming the total, the
  reserve and the cap. What was spent is written as one line per `record()` call, in its
  `finally`: AssemblyAI by the story's seconds per attempt, Anthropic summed from the take's own
  `spend.jsonl` (`dollars` per line, a line without one counted `unpriced`). report.json's
  `spend` carries the same and the ledger's total. ElevenLabs is the owner's subscription,
  counted in characters, not here.

- **FV-29 — The builder is Doctored's.** Every line voiced first (`voice.py`: macOS `say`, or
  ElevenLabs' house voice Matilda on `eleven_v4`, the key read from the Keychain item
  `doctored-demo-video` / `elevenlabs` by `security … -w` into the request header only), each
  mastered to −16 LUFS; the beats' least lengths, cues on the narration's words, one run per
  beat in one take, a `wait {until}` with `cut` taken out of the recording, chips for menus,
  keys, panels and any step's `chip`, auto zoom over the beats that keep `zoom`, a beat's
  `focus`, the synthesized bed ducked by the narration, and the export HEVC 10-bit at the sheet's
  Maximum normalized to −14 LUFS (`take.export_settings`); `--plan` (voice and time, no take),
  `--reuse` (assemble the last take again) and `--check` (FV-34's background check), stills at
  each beat's middle and end, and the sidecars. The files are cut by concern (`cues.py` pure
  arithmetic, `record.py` the take, `assemble.py` the cut, `build.py` the command). Left out: the
  terminal and Claude Code (DV-25), documents, photos, the model store and Doctored's own story
  keys, each refused by name by `cues.validate`.

- **FV-30 — Listen beats: the take's own sound, measured.** The recording keeps the system audio
  as its own track (`take.json`'s `audio_tracks`, `record_screen`'s answer). An app beat with
  `listen: True` has no narration (`say` refused) and a `min`; neither a `cue` step (a cue is
  timed from narration) nor a `cut` wait. In the cut, after the wait cuts and before the zooms,
  each listen beat's span is copied (`copy_pieces {video: false, audio: true}`) from the screen
  piece holding it onto a back track `Take audio`, which ducks every other clip to 0.1 with
  0.15 s fades, and every screen piece is then muted. A listen beat may name a `tone` (Hz; its
  `min` at least 2 s): a frequency its sound holds and the rest of the cut does not. After the
  export each one is measured in the exported movie, the band level (`take.band_db`: two 20 Hz
  band-passes, then `volumedetect`'s mean) inside the span less 0.5 s at each end against the
  louder of the spans before and after it; under 6 dB apart (`assemble.TONE_MARGIN_DB`) is the
  finding `listen-not-heard`. A take with `audio_tracks` 0 is the finding `take-audio-missing`,
  and a story with a listen beat stops there, before the assembly. A story with a listen beat is
  refused before anything is voiced when the Mac's output is muted (`take.output_muted`, read
  and never changed): a muted output records the system audio as silence, which would otherwise
  be filed as `listen-not-heard`.

- **FV-31 — Frame Job's own graphics.** `graphics/fj-title.js`, `fj-outro.js`, `fj-chip.js`,
  `fj-backdrop.js`, `fj-caption.js`, `fj-card.js` and `fj-timeline.js`, each named "Frame Job …"
  in its `meta`, in bundled fonts only, with no import: the title and outro draw the mark from
  `designs/frame-job/frame-job-icon.svg` and the wordmark's `letters` and `motif` paths from
  `designs/design_handoff_app_brand/frame-job-wordmark.json`, verbatim, held there by the
  selftest; nothing of Doctored's name, icon or `dr-` modules. The caption bar is a graphic:
  each sentence of the narration is an `fj-caption` clip on a `Captions` track under `Cards`, a
  beat's `caption` its props, cues touching with no gap, and the `.srt` still written beside the
  movie.

- **FV-32 — Findings, and who files them.** Every take reports problems: report.json's
  `findings` (`{kind, where: "take" | "assembly", what}`) hold each dialog past the recorded
  content (`dialog-too-tall`), a cursor problem, a graphic or export warning, loudness more than
  0.5 LU from −14, a moved key of the owner's domain, a `Frame Job: ` line in any of the three
  logs, a flat picture, `take-audio-missing` and `listen-not-heard`; the take's agent adds what
  it saw in `out/<slug>/notes.md`. The scripts file nothing: the batch's filer step searches the
  open issues and files one per problem with `ai-drafted`, `feature-video`, and `low-priority`
  unless it is urgent by the root CLAUDE.md's rule.

- **FV-33 — Two fixes to the driver's targets (amends FV-13, FV-14).** `DemoArgs.whole` answers
  nil for a JSON `true` or `false` (`CFBoolean`), so `clip`, `track` and `action`'s `number`
  refuse a boolean in their own sentences, as `nth` already did. `{"clip", "at"}` on a clip wider
  than `TimelineLayout.edgeGrab × 3` holds its point at least `edgeGrab + 1` pt inside each end,
  so `at` 0 and 1 land on the body and not in the trim zones; a narrower clip is unchanged, and
  a bad `at` is "Step N: at is a fraction 0…1 along the clip; the ends are kept clear of its trim
  edges." `demo_targets_proof.py` adds three refusals to TB2, two targets to TB3, and the mutants
  `flag-as-whole` and `at-unclamped`.

- **FV-34 — The pipeline's checks.** `tools/demo-video/selftest.py` (rows S1–S12: the cursor file,
  segments and step seconds, wait cuts, caption cues, the dialog report, listen spans and the
  listen refusals, spend on a scratch ledger, `clear_domain`'s refusals, the crop, the graphics'
  shape and wordmark, key lending and the prototype story, the worst case, the idle limit and the
  signal handlers) runs with no app and no ffmpeg, and is a `make test` line after
  `mutant_anchors.py`. `build.py <story> --check` is the background check (DV-22): a tagged copy
  never prepared, the story's project built as FV-26, every beat's driver steps with a bogus last
  step refused naming that step, and every distinct target not on a `late` step resolved by one
  `wait {until, timeout: 1}`; it voices nothing and reads no key. The acceptance is the prototype
  (`stories/prototype.py`, on generated media, voiced with `say`), built once end to end: a take,
  the assembly, `--reuse`, the stills looked at, and report.json read.
  **Amended at FV2a (FV-36):** the selftest gains S13 (`cues.beat_seconds` over a beat with
  cues: a cue moving the clock on to its words, a passed cue leaving it, a cut wait's keep), and
  S2's step seconds are FV-36's.

FV-35 and FV-36 were recorded at FV2a, before its code: `pick` on a house color swatch, which
the Motion graphics video's color beat needs (FV-6 (c)'s refusal lifted, as it said it would be
when a video needed it), and `--plan`'s estimate, which ran 13–18 % over both pilots' cuts.

- **FV-35 — `pick` sets a house color swatch through its own press and the color panel's
  action; the Colors panel is never shown in a take (amends FV-6 (c), FV-11, FV-12).**
  `pick {target, color: "#rrggbb"}` is taken: `target` is `{"id"}` or `{"label"}` (each with
  `in`) naming an `OptionSwatchControl` or a view holding one, `color` six hex digits of an
  opaque sRGB color, kept lowercased for the log. The click is drawn (`drawn_only`), never
  posted, and the Colors panel is never shown: AppKit puts it at its own remembered place,
  across or outside the recorded content; no posted event can choose an exact color in it; and
  `choose` and the save panel already draw rather than show. `OptionControls.swift` stays
  untouched and no closure is read through `Mirror` (FV-6). The route, as
  `tools/proof/cursor_layer_probe.swift` sets a ripple color, run as a run-loop block in one undo
  group (FV-5), all inside `DemoDriverControls.pick`: (a) `NSColorPanel.shared`'s `alphaValue`
  and whether it is visible remembered, its target and action set to nil, the panel ordered out
  and made transparent (`alphaValue = 0`), so the swatch's own `panel.color = read()` reaches no
  earlier swatch and no frame of the panel shows; (b) the swatch's own `mouseDown(with:)` with a
  `leftMouseDown` made at the hit (the swatch binds the panel to its file-private relay and
  orders it front), the panel's `alphaValue` read straight after; (c) the panel not visible is
  "The swatch is disabled: its press did not open the color panel."; (d) the panel's `target`
  read by key-value coding inside `ObjCException.catching` (a raise or nil is "NSColorPanel has
  no target the demo driver can read."), and `responds(to: colorChanged:)` false is "The color
  panel's target has no colorChanged: the demo driver can call."; (e) the panel's color set; (f)
  `colorChanged:` sent to that target with the panel, always (the writers' `changedRGBA` guard,
  `InspectorRows.swift`, makes a second write of the same color nothing); (g) on every path out,
  a throw included, the panel ordered out, its `alphaValue` restored and the hit's window made
  key again when it is not; (h) the answer: `shown`, the `alphaValue` above 0 after the press or
  the panel still visible after (g), and `was_open`. Each failure inside the pick is
  "Step N (pick): <why>" and ends the run. `DemoDriverTargets.swatch` finds the swatch: in the
  first window of the search order where the target names a view, the first
  `OptionSwatchControl` among its descendants that shows; a view with none throws when the step
  begins, at once and with no row logged, "<target> is <Class>, not a color swatch."; no view
  anywhere is nil (the 3 s retry). At parse: "Step N: pick needs color, "#rrggbb": six hex digits
  of an sRGB color." and "Step N: pick's target is {"id": …} or {"label": …} of a color
  swatch."; an unread key is the usual "pick takes no <key> (…)". The log row is
  `{kind: pick, color, shown, was_open}`, recorded from the pick's answer once its group has
  closed, after the step's drawn `down` and `up`; a pick that throws records none. A posted
  `click` on a swatch is unchanged and opens the Colors panel as a person's does; only `pick`
  hides it. **Measured at FV2a** (`demo_driver_proof.py` F9 on Debug and Release, macOS 26):
  `shown` and `was_open` false on the unedited tree; one pick is one undo step "Graphic Tint";
  and the mutant `pick-unsent`, which drops (f), SURVIVED: the panel is continuous, so AppKit
  sends its action when its color is set and the relay writes from (e) alone. (f) is kept, as a
  no-op behind the guard, for a panel that does not send on a set; `pick-unsent` is an expected
  survivor. The same send is a finding for the batch's filer, not fixed here (FV-6: the file is
  not edited): `OptionSwatchControl.mouseDown` sets the panel's color before it rebinds the
  relay, so a person's click on a second swatch while the panel is bound to a first writes the
  second's color into the first. The mutant `pick-ungrouped` (the pick outside
  `DemoRun.grouped`) also SURVIVED F9 (b), and again when (b) was tried as two picks in one run
  with nothing posted between them: an ungrouped pick in a run-loop block already lands as its
  own undo step (AppKit closes the manager's automatic group at the end of the pass), so no
  one-⌘Z row tells the two apart. `pick-ungrouped` is an expected survivor (no ⌘Z row can tell
  it apart; the pick stays grouped per FV-5).

- **FV-36 — `--plan` estimates a beat as the take schedules it.** Both pilots' `--plan` ran over
  their cuts: 125.3 s for Film in 3D's 105.57 s and 114.0 s for Motion graphics' 100.98 s
  (13–18 %). `cues.step_seconds` counted each cue step as 1.0 s and `build.plan` summed a beat's
  steps end to end, though a cue adds no time (it only holds its segment until the narration
  reaches its words); `type` was given a 0.9 s glide it does not make; and a pointer step's
  0.9 s allowance is 0.69 s measured over 15 clicks. The rule: a cue step is 0 s; any other step
  is its `seconds` (else the driver's 0.8 s default for `slide`, `drag` and `scroll`, else 1 s for
  a `wait` with neither `seconds` nor `until`), plus `expect` (with `cut`, at most its `keep`),
  plus a `type` step's characters at `max(1 / rate, 0.06)` s each, plus `settle` (0.3), plus for
  a pointer step (`move`, `click`, `slide`, `drag`, `choose`, `scroll`, `pick`) its `glide` else
  `GLIDE` 0.55 s (the middle of the driver's 0.25…0.8 s), plus its press (`PRESS`: 0.15 s a
  click, slide or drag, 0.35 s a drawn `choose` or `pick`, 0.06 s a key). `cues.beat_seconds`
  walks a beat's steps from 0, a cue moving the clock to `max(now, VOICE_LEAD + its words' time
  − lead)` with the word cursor carried from cue to cue as `record.record` carries it; `plan`
  takes `max(_floor, beat_seconds(beat))` and the same with `cut`. Computed from the two takes'
  `take.json`, `run-log.json` and cached voice lines, the rule gives 106.2 s and 100.5 s (+0.6 %,
  −0.5 %). `record.recorded_seconds` and `worst_case` still read `_estimate`; `_floor`,
  `CARD_OVERLAP` and the total's formula are unchanged.

FV-37 and FV-38 were recorded at FV3a, before its code: four of the pipeline's own problems that
FV3 batch 1 listed and did not file (`designs/feature-videos.md`, "Not filed", items 3–6).

- **FV-37 — A beat can show a file its take wrote, framed as the result; the take's Exports
  folder is kept (amends FV-26, FV-31).** An app beat takes `"show": {"file": "$EXPORTS/<name>",
  "seconds": 3.0, "label": "SAVED", "text": "<name>"}`; only `file` is required, `seconds`
  defaults to `cues.SHOW_SECONDS` (3.0), `label` to "SAVED" and `text` to the file's name.
  `cues.validate` refuses, each in `beat '<name>': …` naming the file: a key outside `file`,
  `seconds`, `label` and `text`; a `file` that is not `"$EXPORTS/<name>"` with a non-empty name
  holding no "/" (a panel's own test); a suffix outside `cues.SHOW_KINDS` (`.png`, `.jpg`,
  `.jpeg`, `.heic` a still; `.gif` a GIF; `.mp4`, `.mov` a movie); a name no `panel` step with
  `answer: "save"` and that `file` saves in this beat or an earlier one; `seconds` not a number of
  at least `SHOW_MIN` (2.0); `label` or `text` not a string. It reads nothing from disk. The show
  is the beat's LAST `seconds`, ending `SHOW_TAIL` (0.2 s) before the beat does: the take holds
  the beat `seconds + SHOW_TAIL` past the end of its last step (`record_once` ends a beat at
  `cues.beat_end(start, _floor, now, beat)`, `max(start + _floor, now + show_hold)`), and
  `cues.beat_seconds` counts the same hold, so `--plan` and the recorded length include it;
  `_floor` and `--reuse`'s check are unchanged. A take keeps its Exports folder:
  `record.keep_exports` replaces `work/exports/` with a copy of the attempt's Exports folder
  inside `record()`'s `try`, after its last check and before the `finally` removes the take's
  folder (`take.json` keeps listing names and bytes). In the cut, a story with a show gets two
  tracks, `Results` then `Result files`, after `Overlays` and before `Chips` (`Captions` and
  `Cards` stay in front); a story without one makes the same calls as before. Per show:
  `cues.show_span` answers its host span (`mark.end − SHOW_TAIL − seconds` to `mark.end −
  SHOW_TAIL`) and refuses, before the assembly copy launches, a beat whose last `step` row began
  after the span starts (a take not held for it: "record a new take"); `cues.shown_file` finds
  the file in `work/exports/`, refusing a name the take did not list and one it listed that the
  folder does not hold. A still is imported as it is; a GIF, which Frame Job imports as a still
  (`MediaImporter.imageTypes`), first becomes a ProRes `.mov` in `work/shown/`
  (`assemble.playable`: ffmpeg `-ignore_loop 0`, `fps=25`, an even size, held on its last frame
  when it does not loop, `seconds + 0.5` long); a movie is imported as it is, refused by name when
  shorter than `seconds` and muted when it has sound. The file is one clip on `Result files` over
  the span, scaled and placed by `cues.show_layout`: `scale = min(1224 / w, 688 / h, 2.0)`
  (`SHOW_BOX`, `SHOW_MAX_SCALE`), its plate (a 112-unit header, the window, 20 units of pad at
  the sides and foot) centred in the band y 60–880 (`SHOW_BAND`) and on the canvas's width, so
  the window's centre is (960, 516) and its `set_video` offset (0, −24); both fade in and out
  over `SHOW_FADE` (0.3 s). Behind it, on `Results`, `graphics/fj-result.js` ("Frame Job
  result", static: nothing in it depends on the frame) draws an ink scrim over the canvas at
  `scrim` (0.55) and a plate in the chip's look: `label` in IBM Plex Mono over `text` in Source
  Sans 3 (`xml:space="preserve"`), then the window's ink with the plate's stroke, the plate as
  wide as the widest of the window plus 40, its text plus 60 and its label plus 60, centred on
  the window. Each show is a still
  `show<NN>.png` at its middle, and a show beat's closing still (`beat<NN>b`) is taken 0.15 s
  before its show begins, as one before a focus zooms out is. report.json's `shows` lists each
  as `{beat, file, kind, size, from, to}` in the cut's seconds. A show beat sets no `caption`:
  `Captions` is in front of `Result files`, and the band clears only the default bar (one line at
  y 906–994); a bar lifted to y 310 spans 806–894 over a 1920 × 1080 file's window, whose foot is
  at 860. `validate` does not refuse the pair; `STYLE.md` says it. Why: nothing in the app shows
  a saved still or a written GIF (Save Frame's success shows nothing, Show in Finder leaves the
  app), so FV3 batch 1's Save a frame video showed the results by what Frame Job does show; the
  file itself, framed as the result in the cut, is what the viewer wanted to see. A show inserted
  between beats or timed by a cue, APNG, WebM and sound files, and a byte check against
  `take.json` are left out.

- **FV-38 — A step's chip at its step, `fj-card`'s label column and footer, and "/" in
  narration (amends FV-29, FV-31, FV-34).** (a) A chip on a step other than a menu, key or panel
  is placed by `cues.chip_time(run_log, entry, beat_end)`: the first `down` row inside the
  step's own window (from its `step` row to the next `step` row, else the beat's end); with none,
  where its last `move` row in that window came to rest; else the step's begin. Before, it was
  the first `down` row anywhere up to the beat's end, so a `move` step's chip landed at the next
  click's press. Every chip still ends 0.15 s before the next begins, and now also 0.15 s before
  the next show begins (the 0.5 s floor kept). (b) `fj-card`'s detail column starts at `max(300,
  34 + the widest label + 32)` units from the card's pad, the widest measured with
  `measureText(label, labelFont)` over the rows, and the wrap width shrinks by the same; a card
  whose labels fit the 300 draws byte for byte as before. Its footer `<text>` carries
  `xml:space="preserve"`, so a footer's doubled spaces draw: both cards in the tree (Save a
  frame's and the prototype's) have them, so a re-assembly of either moves its footer, and
  neither story is edited. (c) `build.py` prints `warning: <where>: the voice reads "/" aloud:
  <line>` for every line with a "/" (`cues.slash_lines`: the intro, an explainer beat's, an app
  beat's or the outro's), in every mode, after `validate`: the house voice spent 0.64 s reading
  the slash of "In/out" as a word. It refuses nothing and adds no finding. (d) `--plan` appends
  `(shows <name> N s)` to a show beat's line, and `--plan` and `--check` print `show: beat
  '<name>' holds <name> for N s` per show. (e) The selftest gains S14–S19: S14 `chip_time` (a
  move then a later click, a click, a move with no `move` rows), S15 `validate`'s show refusals
  one row each and one accepted, S16 `show_span` and its no-room refusal, `shown_file` (kept, not
  listed, listed and absent) and `record.keep_exports` replacing an older folder on scratch, S17
  `beat_seconds` and `beat_end` with a show and `show_layout` at 1920 × 1080 and 480 × 270, S18
  `slash_lines` (one per place, none for a listen beat or a clean story), S19 `fj-card.js`'s text
  pins (the footer's `xml:space="preserve"`, no `x0 + pad + 300 * u`, `measureText(` on the
  label). `tools/proof/demo_video_mutants.py` holds nine mutants of these decisions in a
  `MUTANTS` table (`{name: (file, anchor, replacement, [rows])}`), each run on a fresh mirror
  under `tools/proof/work/demo-video-mutants/<name>/` (a copy of `tools/demo-video`, the tree's
  `tools/proof`, `app` and `designs` linked) by the mirror's own selftest, and exits 0 only when
  each fails exactly its rows; it is not in `make test` or the gate (`mutant_anchors.py` counts
  its anchors there).
