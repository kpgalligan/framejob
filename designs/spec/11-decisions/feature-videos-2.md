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
  `take.take_lock` is a no-op; `fv-screen-lock.py` takes the same file but sets nothing, so a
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
