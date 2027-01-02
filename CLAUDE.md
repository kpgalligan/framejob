# CLAUDE.md

Frame Job — a video editor for macOS: a Swift/AppKit UI over a
Rust staticlib core, the same shape as `~/devel/rasterize`, whose three
`CLAUDE.md` files are the parent text for anything not settled here. It
builds and runs.

Per-side rules live next to the code they govern and are loaded on demand —
read them before writing code on that side:

- `core/CLAUDE.md` — Rust rules: module map, size, purity, errors, times, FFI
  exports, format versioning, tests.
- `app/CLAUDE.md` — Swift rules: file map (which files are frozen), undo and
  dirty tracking, agent parity, state flow, hygiene.
- `filter/CLAUDE.md` — the written filters' checker's rules: module map, what
  naga is handed, the order of the check, its limits, tests.
- `mcp-proxy/CLAUDE.md` — `framejob-mcp`'s rules: module map, stdout as
  protocol only, what never launches Frame Job, the launch lock, tests.
- `agent/CLAUDE.md` — the assistant helper's rules: the Swift package, module
  map, stdout as protocol only, pricing, the pinned Slaude, the suite's scratch
  path, the drive's recordings.
- `docs/site/CLAUDE.md` — the public documentation site's rules: every claim from
  the code, who reads it, voice, page shape, what a capture may show.

**These files are the rulebook, and they hold no status and no
history.** A road map in progress lives in `designs/`, and its own document
holds each phase's record — what landed, what was measured, what its review
found, what is owed — including the past of any file the phase changed. When
a road map closes: condense it into `designs/adr/<name>.md` (any existing ADR
is the template), file each unfinished item as a GitHub issue (reviewed
against the tree first), `git mv` the original into `archive/`, and add its
row to `archive/INDEX.md`. Update a map entry or a rule when a phase
changes a file's role or adds a rule. Never append a status paragraph here.

**`archive/` is historical.** Don't consult it unless asked, or unless you
need to know why an earlier phase made a particular decision — and even then
read the condensed record in `designs/adr/` first; its "Where to look in the
original" section says which archived section holds the detail. The index is
`archive/INDEX.md`. Update `archive/INDEX.md` with each added file. A code
comment citing "road map N §x" refers to the archived original.

## Where to look

| Document | What it is |
|---|---|
| `designs/spec/` | **The normative spec, one file per section — never read it whole.** Start at its `README.md` (the index: each file, its size, what it answers), then read only the file you need; "spec §7.3" is `07.3-frame-recipe.md`. §5 schemas, §6 op table, §7 architecture, §9 keys and menus, §10 acceptance steps, §11 decisions already made — not to be re-litigated, indexed by ID in `11-decisions/README.md`. An ADR cites §11's IDs; it never replaces them. |
| `designs/features/` | **What each feature promises, and who decided it.** `MAP.md` is the feature set: each feature with its tier, its docs pages, tools and menu items, and the principles that cut across features. A brief per feature holds its intent, its promises, its accepted limits and what was turned down, each line tagged as the owner's decision, a measurement or an agent's default. `README.md` is the folder's rulebook: the format, how a line may change, and the triage test. Read the feature's brief before triaging or fixing an issue that changes what a person sees. |
| GitHub issues | **What is left**, and the one place it is kept: open defects, proof residue, candidates, accepted limits, work the user deferred (`gh issue list`), and one-off asks of the owner — a spend, a choice, a permission an agent was refused (`--label ready-for-human`). Nothing open is tracked in a document. |
| `docs/manual-checks.md` | **What only a person at the machine can confirm**, as a standing list the owner runs periodically and before every release — not open work, so not an issue. A change that creates such a check adds or edits its row in the same change. |
| `designs/adr/` | One condensed decision record per closed road map, survey or file history: why the code is the shape it is. Start with the one for the area: `roadmap-03` the recorder · `roadmap-04` `detect_silence` · `roadmap-05` transitions and `video.motion` · `roadmap-06` transcription (C2, the relay, designed and deferred) · `roadmap-07` how a patch is checked, what an op answers, where its arguments are written down, the source window, the argument gate · `roadmap-08` word captions · `roadmap-09` the Clip tab, the action lane, band drags · `roadmap-10` graphics · `roadmap-11` the dev tools (snapshot_ui, perform_menu_item, the screen catalog) and `make dist` · `roadmap-12` the assistant (the bundled helper, since rebuilt in Swift by `swift-helper`, the agent lane, withheld and ask-first tools, the Assistant tab and its prompt) · `roadmap-13` pricing and spend (LiteLLM's table, the price function in the helper and the proofs, the spend ledger, the proofs' budgets, the tab's and Settings' spend figures) · `roadmap-14` the agent socket (the Unix socket, `framejob-mcp` and its catalog snapshot, a tool call never asking, Copy MCP Command) · `mattes` the matte track (MT-1..MT-7): a track that cuts the one behind it, the recipe's matte roles, the compositor's matte pass, the chrome · `precision` the 16-bit-float compositor, deep decode and the 10-bit exports (PR-1..PR-5) · `precision-2` the paths PR-5 left 8-bit (PR-6..PR-8, #257): a deep still drawn at 16-bit float, the 10-bit reverse (HEVC Main 10, ProRes 422 at an odd size) keeping the source's colour labels, 10-bit `hevc_alpha` and recording not wanted · `grading` the grading road map (GR-1..GR-9): tone at step 4c, adjustment clips, looks and `.cube` LUTs at 4d, Show Ungraded and the waveform, the owner's trial and verdict, and format 15's renumbering of the branch's 1015 · `grading-2` grading tier 2 (GR-10..GR-14): the scopes and their counting rule, the wheels at 4c.1, the curves' strip at 4c.2, qualifiers and Show Selection on adjustment clips, formats 16–18 · `grading-3` grading tier 3 (GR-15..GR-20): honest sources and Frame Job's own HDR→SDR at step 0 (`ConvertingCompositor`, chosen per composition), camera log on the media (`media.color`, `set_media_color`, Apple Log and Apple Log 2 detected, format 19), linear light and the HDR timeline deferred (since built by `hdr`), wide gamut for SDR projects not wanted · `grading-4` grading tier 4 (GR-24..GR-35): the vectorscope zoom counted at the zoom and its same-bin add, Hue vs Hue and Hue vs Sat curves with the curve editor's hover readout and ⇧ axis lock, Color's Hue as the exact HSV shift, curves of different point counts blended in an action, the qualifier's cleanup blur, formats 20–21, and an Offset wheel, picture-clip qualifiers, 1,024-level scopes and a histogram behind the curves not wanted · `rename` the product's name, Frame Job (NM-1..NM-11): the spelling table, what history keeps, the residue check `name_residue.py` and its pins, no migration code, the owner's hand steps, the Rasterize side's three lines · `rename-2` the old name out of what is not history (NM-12..NM-14): the archive's and the handoffs' new names and the link rule, the issue rule, the prose rule and its kept classes, `TEXT_HISTORY`, the sweep, the safety nets, dropped by #288 except where an old tree needs them (NM-15) · `build-velocity` the probe builder (`swift_build.py`), the Debug app and its identity, the stale refusals (`proof_app.py`), Debug against Release, the gate · `app-file-history` / `core-file-history` why a file or module is cut where it is, and its named next cut · `rust-build-settings` why release builds are incremental with no LTO · `effects-survey` E3–E9 (deferred by the user) and **the Concat rule: it is AGPL-3.0; none of its code, shaders, chains or colour tables may be carried over** · `audio-sync` Synchronize Audio (SY-1..SY-22): round 1 the anchor rule (a clip with video stays), frame-snapped `move_clip`, drift corrected by `set_speed` at varispeed under a significance test; round 2 (the owner's real project) standardised MFCC features matched on speech frames, played windows first, confident and weak tiers (the Weak match sheet, `accept_weak`), the head trim, GCC-PHAT refinement, a robust drift line, and the analysis off the main thread behind the Synchronizing Audio sheet · `hdr` the HDR road map (H-0..H-7, HD-1..HD-17): the PQ peak read at import (#281), the HLG working space and SDR lifted to 203 cd/m², the deliverables (HLG, HDR10, the SDR version) and Show SDR Version, HDR scopes, opt-in linear-light blending (`canvas.blending`), Canon Log 2 and 3 with Cinema Gamut, formats 22–25 · `cut-by-transcript` Remove Filler Words and `get_transcript` (TR-1..TR-14): fillers from AssemblyAI's `disfluencies`, kept out of captions, cut on the 32 ms grid by `detect_fillers` and one `ripple_delete_ranges` (an agent's step named "Ripple Delete"), filler removal cloud-only, false starts through the assistant, `get_transcript`'s `from`/`to` window and its per-media on-device cache · `speed-ramps` speed ramps (SR-1..SR-22, #111): a ramp as a Speed action on the action lane, the clip keeping its slot and an edit past the media's end refused naming the rate that fits; `end.speed`, the source map S in closed form (`speed_map.rs`), per-frame video segments, format 27; ramp audio rendered offline into `cache/ramp-audio/` as one ×1 segment (a Kaiser-windowed-sinc tape glide with Keep pitch off, Apple's time-pitch in rate mode with a 56 ms lead with it on), the five spikes that chose it and the ≈ 22 ms lateness after a deep slow-down the owner accepted; edits, scaling and carries through S; `rc_project_source_map` and Swift's readers; the Speed section's Rate inside an action, the ×12 question for an end rate, and `set_action` refusing only a further overrun · `camera-recording` camera recording (CAM-1..CAM-11): a camera alone or beside a screen recording through the one recorder panel and `record_screen`; `AVAssetWriter` and the warm-up hold; the landscape best format and the Format popup; the preview on the prepared capture and one shared session queue (#373); hot-plug; E2 and the frame watch off the stream for a resume; the front Camera track in the bottom-right corner; the "Record the camera too" box · `codec-export` AV1 and VP9 export (CX-1..CX-18): bundled SVT-AV1 and libvpx built by `make codecs` from pinned tarballs, the spike that chose SVT-AV1 over libaom; the `av1` row in MP4 (`av1C`, temporal delimiters and the `av01` brand in the core) and `av1_webm`, `vp9_webm` and `vp9_alpha_webm` through the core's WebM writer (`rc_webm_*`) with Opus from AudioToolbox, one reader per output; capped CRF and CQ as a soft cap calibrated against HEVC through the app; AV1 always 10-bit and VP9 Profile 2 with HLG, PQ and HDR10, SDR WebM imports labelled from their colour; VP9 alpha as a second encoder and BlockAdditional, its level banded by size; the encoder memory ledger at a quarter of physical memory and the sheet's time estimate fitted on idle 4K runs · `audio` the audio road map (AP0–AP14, AU-2…AU-156), from the owner's RØDE USB recording: Frame Job's own DSP in the tap and Apple's units only offline (spike S1), the 10 ms loudness cache and Normalize to a loudness (−16 LUFS at −1 dBTP), the clip limiter told the base volume and the export's always-on float master (24-bit WAV and AIFF, #86), EQ, hum, channels, gate, de-esser and the look-ahead leveller in one fixed chain, voice isolation (`AUSoundIsolation`, de-reverb with it) and voice effects (#123) rendered offline, Enhance Voice with its volume solved on the processed sound and Enhance when a recording lands, the live loudness meter from the taps, the volume line and every audio parameter through actions, J- and L-cuts as linked pairs, track volume, pan, compressor and limiter (exact in the export, approximate in the preview) and stems, ducking by speech and fade shapes, Match Audio, scrub audio, formats 28–37; tier C filed as candidates · `swift-helper` the assistant helper in Swift (SA0–SA5, SA-1..SA-13, #599): a SwiftPM package in `agent/` on Slaude pinned by exact revision, in place of `roadmap-12`'s Bun-compiled TypeScript; its own turn loop and one explicit compaction rule; pricing ported into it; the system block's cache breakpoint and the app's sorted keys; `tools/agent/build_helper.sh`, its stamp and the clone rule; the suite on its own scratch path and the drive held to recordings; the notices without npm, Bun or the LGPL notice; what a build costs, and the paid acceptance · `stage-3d` 3D on a clip (ST0–ST8, ST-1..ST-15): any picture or nest clip filmed on a glass card by a camera aimed at it (`video.stage`, Clip ▸ Film in 3D), the `smooth` action curve, each level filmed by analytic ray–plane hits onto its own surface, depth of field accumulated or gathered, camera motion blur from sixteen sub-frame cameras, the stage light, bloom, exposure and shoulder, aiming on the canvas (Clip ▸ Aim 3D Camera, `add_camera_action`), formats 44–47 · `remaining-closed` the debts already paid. |
| `designs/design_handoff_chrome/` | The shipped chrome cleanup and the old identity; its README is normative for the redesign's metrics. |
| `designs/frame-job/` | The owner's Frame Job icon and mark (spec §11 NM-11): `frame-job-icon.svg` is `BrandMark`'s geometry, `AppIcon.appiconset` the app's icon set. |
| `designs/design_handoff_sharp/` | The sharp pass (2026-09-23): square chrome, 2 pt clips, the zoom slider's block knob. Its README is normative for radii and the knob, with spec §11 SH-2 as the deviation (SH-4 squared `StickerButton`, superseding SH-1). |
| `designs/design_handoff_docs_theme/` | The documentation site's move to the new Boppa Llewyn design system (Geist, neutral greys, the blocks mark): `Docs Theme.html` is the spec, `tokens.css` the generated tokens, its README the Starlight mapping and the file-by-file change. |
| `designs/design_handoff_app_brand/` | The product wordmark in the app: the Welcome lockup draws Frame Job's wordmark (outlined Geist 650 with the coral playhead) from `frame-job-wordmark.json`, and the About panel's copyright names Boppa Llewyn. Its README is the brief; `ProductWordmark.swift` there is an uncompiled reference. |
| `designs/design_handoff_clip_inspector/` | The clip inspector handoff road map 9 built from; `designs/adr/roadmap-09-clip-inspector.md` records the deviations. |
| `designs/screens/` | The screen catalog (road map 11's V3). One file per screen: a JSON front block (the fixture, the MCP steps that reach it, the captures) and prose for a designer. `tools/proof/screens.py` captures them light and dark into `tools/proof/work/screens/<date>/screens.md`; its `README.md` has the format and how to add a screen. |
| `agent/prices/` | The price table (spec §11 P-1, P-2, P-5, SA-3): `anthropic.json` is LiteLLM's Anthropic rows in $/MTok with the LiteLLM commit it came from, written only by `make prices` and embedded in the helper, which refreshes its own daily copy into the spend folder (`agent/Sources/FrameJobAgentKit/PriceRefresh.swift`); `cases.json` the hand-checked cases the helper's `Pricing.swift` and `tools/proof/prices.py` both answer; `reduce_cases.json` the LiteLLM document both reducers (`update.py`, the helper's `PriceTable.swift`) answer. A `make prices` refresh is followed by `tools/proof/agent_helper_drive.py --record` (spec §11 SA-13). `designs/adr/roadmap-13-pricing.md` holds the record. |
| `tools/proof/README.md` | The proof scripts, the MCP client and the offscreen harness. |
| `README.md` | User-facing front page: the feature highlights, each linking its page on the published site, `https://framejob.boppallewyn.com/` (spec §11 PUB-14). |
| `docs/site/` | **The public documentation site** (Astro Starlight), published at `https://framejob.boppallewyn.com/` (spec §11 PUB-14): a page per feature or tight family of features, and `src/data/features.json`, the full feature list. A user-visible change edits its page here, and `tools/proof/docs_site_proof.py` fails `make test` on a menu item or agent tool the site doesn't document, and `make gate` on a `docs/guide/` (the retired user guide) or a link into it. |
| `docs/feature-book/` | **The feature book**: a local, read-only Starlight site generated from `designs/features/` for whoever makes product decisions (the map by area, a page per brief with each line's tag as a badge, the principles, and lists of open questions, agent defaults by area, deferred, not wanted and the owner's decisions by date). `make feature-book` builds and serves it. Nothing in it is written by hand: `tools/proof/feature_book_data.py` writes its one data file. Local only for now (whether to publish it is undecided); the public site does not link to it. |
| `docs/developing.md` | Building, the make targets, the layout, publishing a release, driving a build over MCP — for a contributor. |

## Commands

```sh
make app        # cargo build --release + xcodegen + xcodebuild → "build/Build/Products/Release/Frame Job.app"
make app-debug  # make rust + make project + xcodebuild Debug → "build/Build/Products/Debug/Frame Job Debug.app", "Frame Job Debug" (com.kgalligan.FrameJob.debug; seconds after a one-file edit)
make test       # make rust, make codecs, tools/codecs/build_codecs.py --selftest (its key, reuse and digest rules over scratch folders), tools/licenses/acknowledgements.py --selftest (the third-party notices' generator over fixtures: crates, licence files, Slaude's entry from a synthetic SwiftPM scratch path, spec §11 PUB-10, SA-10; no app), cd core && cargo test --release, cd graphic && cargo test --release, cd filter && cargo test --release (the written filters' checker over fixture files, spec §11 WF-9, WF-11; nothing is drawn), cd mcp-proxy && cargo test --release (black-box tests), then tools/proof/assistant_lane_proof.py (the agent lane's probe, with the assistant's credential rows, the support folder's `0700` rows, and B1, the first POST of the release helper tools/agent/build_helper.sh builds, configured with the app's catalog and prompt, against the proofs' body bound, #594, spec §11 P-9, SA-9), tools/proof/assistant_prompt_proof.py --probe (the prompt texts' drift checks), tools/proof/prices_proof.py (the price function: prices.py and the Swift helper's PricingTests and PriceTableTests, through tools/agent/agent_test.py --filter, against agent/prices/cases.json, and update.py's reducer against reduce_cases.json, no network) and tools/agent/agent_test.py --selftest (the Swift helper suite's scratch-path guard over scratch folders, spec §11 SA-12; no SwiftPM) and tools/proof/agent_build_proof.py (tools/agent/build_helper.sh's rules over toy packages: the stamp, a clone served at another path, a scratch path made elsewhere emptied, the tree from PROJECT_DIR, a failed build, the scrubbed environment, spec §11 SA-8; seconds, no network) and make agent-test and tools/proof/agent_helper_drive.py (road map "swift-helper" SA2 and SA4: the release helper tools/agent/build_helper.sh builds, run as the app runs it over scripted conversations on the stand-in API and held to its recordings in tools/proof/agent_helper_recorded/, every event and request with its key order, spec §11 SA-13; loopback only, dummy keys) and tools/proof/budget_proof.py (the proofs' ledger and the monthly budgets, over scratch ledgers, no network) and tools/proof/capture_spike/inventory.py --check (the menu inventory's sites, found by token and enclosing function, and its other citations, found by anchor, against app/Sources; no app) and tools/proof/spec_index_proof.py (the spec indexes' Lines cells against `wc -l`, a row for every spec file, and every decision row naming the file that holds its entry; no app) and tools/proof/spec_rule.py --selftest then tools/proof/spec_rule.py (a spike's rule hash: the §11 entries each spike is judged by, found by ID and hashed entry by entry, over scratch folders and then the tree, where each spike must call `spec_rule.pin` by name; no app) and tools/proof/swift_build.py --selftest (the probe builder's key, reuse and digest check, the stale-core refusal against the core's dep-info, and that no proof carries its own app swiftc line; one tiny build, no app) and tools/proof/proof_app.py --selftest (the stale-app refusal, the app choice and the Debug bundle id against project.yml, over scratch trees; no app) and tools/proof/gate.py --selftest (the gate's input classes, its stamp rule and its warning baseline, over synthetic digests; no tree, no app) and tools/proof/proof_defaults.py --ran assistant_lane_probe --ran assistant_prompt_probe (the defaults removal recipe on a throwaway domain, its refusals over scratch folders, then the sweep of the proofs' own idle domains, and of the two probes this target ran, out of `~/Library/Preferences`; no app) and tools/proof/appcast.py --selftest (the appcast writer and its signature parse, no network) and tools/proof/name_residue.py --selftest then tools/proof/name_residue.py (no line or path spells the old name outside its allow-list: HISTORY, TEXT_HISTORY, KEPT_PATTERNS and the exact COUNTED pins, spec §11 NM-8; no app) and tools/proof/docs_site_proof.py --selftest then tools/proof/docs_site_proof.py (the documentation site against the tree: every menu item and product tool documented, every feature's page and anchor there, no internal word or local path on a page, no `{` in a page's prose, which breaks the site's build, no `docs/guide/` and no link into it, and D14 the site's address, spec §11 PUB-14: `site` in astro.config.mjs, README.md's links and the app's Help item on one address and on pages the tree has; no app, no node) and tools/proof/feature_map_proof.py --selftest then tools/proof/feature_map_proof.py (designs/features against the tree: every docs page, product tool and menu item in exactly one MAP.md entry, every §11 decision file named there, and each brief's Covers line, sections, numbers and tags as the folder's README.md has them; no app, no node) and tools/proof/feature_book_data.py --selftest then tools/proof/feature_book_data.py --check (the feature book's data step: the map, briefs, principles and decision index read into the book's data over scratch copies and then the tree, a file it cannot read failing by file and line, the theme files the book shares with docs/site there, no set:html in the book's source but the wordmark's own; nothing written, no app, no node) and tools/proof/ai_docs_r2c_proof.py --only T1,T2,T3 (T3, spec §11 TIP-9: no whole-word "tip" in a string literal of `app/Sources`, `core/src`, `graphic/src` or `filter/src`, on a site page, in `sidebar.mjs`, `features.json` or `README.md`, outside `WORD_KEPT`; T1 and T2 the spelling scan, spec §11 #526: no British form and no `levell…` form but the key `leveller` in a string literal of `app/Sources`, `core/src`, `graphic/src` or `filter/src`, on a site page, in `sidebar.mjs`, `features.json` or `README.md`; no app, nothing written) and tools/proof/mutant_anchors.py --selftest then tools/proof/mutant_anchors.py (every proof's mutant table read without importing the proof, each anchor counted exactly once in the file it names; a table, entry or anchor it cannot read or find fails by name unless its exact pin says why; no app) and tools/demo-video/selftest.py (the feature-video pipeline's pure rows, spec §11 FV-34; no app, no ffmpeg)
make agent-test # the Swift assistant helper's suite (road map "swift-helper"; agent/Package.swift, agent/Tests): tools/agent/agent_test.py empties build/agent-swift-test when its marker names another path (spec §11 SA-12), then swift test with FJ_AGENT_STRICT=1 (the package's own warnings are errors); no network after the first fetch of Slaude, dummy keys; part of make test. The app bundles the release helper tools/agent/build_helper.sh builds on build/agent-swift (spec §11 SA-8), never this debug build
make lint       # cargo clippy --all-targets -- -D warnings, in core/, graphic/, filter/ then mcp-proxy/
make typecheck  # make codecs, then swiftc -typecheck -D FRAMEJOB_DEV_TOOLS -Xcc -Ibuild/codecs/include of app/Sources/*.swift in batch mode on every core (seconds) — the ONLY authoritative Swift check
make gate       # the one Full verification command: names (tools/proof/name_residue.py, spec §11 NM-8, and tools/proof/docs_site_proof.py --guide, no `docs/guide/` and no link into it; every file, `*.md` included, is its input), typecheck (builds or reuses the codecs first; exactly its four baseline warnings), cargo fmt --check, lint, test, app (and the Release app's entitlements and seal, dist_check D25/D26); serial, stops at the first failure, skips a step whose inputs and tools are byte-identical to its last pass (build/gate/; `cmake --version` is in the tools' fingerprint)
make codecs     # tools/codecs/build_codecs.py: SVT-AV1 and libvpx as arm64 static archives (pinned tarballs, SHA-256-checked, built with cmake) into build/codecs/, reused while its stamp's key and output digests match (spec §11 CX-8); app, app-debug, typecheck and test depend on it, so they need cmake (`brew install cmake`), the system perl and, for the first fetch, network
make project    # xcodegen generate with VERSION injected — never run a bare xcodegen, it leaves the version blank (FrameJob.xcodeproj is generated; project.yml is the source of truth)
make run        # make app, then launch
make dist       # make app, then the Distribution build (no dev tools, spec §11 V-1), tools/proof/dist_check.py and tools/proof/published_check.py (the check the publish workflow runs over the app it packs, spec §11 PUB-4), both run even when the first fails; D28–D35 and P17–P21 are Sparkle's (PUB-6..PUB-9: embedded, signed, the feed and key in Distribution only, D35 no Sparkle load command in Release); D44–D47 and P26, P27 are the `framejob://` link's (spec §11 G-49: its dev switch out of Distribution's binary, the one scheme `framejob` in both Info.plists); D48 and D49 are the written filters' dev switch's (WF-24: in Release's binary, out of Distribution's); the owner's EdDSA public key is in project.yml, and D31 and P20 fail without it
make prices     # NETWORK: regenerate agent/prices/anthropic.json from LiteLLM (spec §11 P-1); its only writer, never run by another target
make feature-book # NETWORK on its first run: tools/proof/feature_book_data.py writes docs/feature-book/src/data/book.json from designs/features (a map out of step with the tree is warned of, a brief or map it cannot read stops it), pnpm (or corepack pnpm) installs and builds the site with its search index, feature_book_data.py --built checks the built pages, links and anchors, then astro preview opens http://localhost:4331 until Ctrl-C; node ≥ 22.23.4; never part of make test or make gate (make feature-book-build stops before serving)
```

- Single Rust test: `cd core && cargo test --release --test edge slip`
  (test-file name, then a name filter). Finish Rust work with `cargo fmt` in
  `core/` (and `graphic/`, `filter/` and `mcp-proxy/`) and a clean `make lint`.
- There are no Swift unit tests. App-side verification is `make typecheck`
  plus driving the built app over MCP and the probes in `tools/proof/`.
- `make typecheck` takes seconds; run it before `make app` (~90 s). Its baseline is
  **0 errors and 4 warnings**; the warnings are all
  AVFoundation deprecations (1 in `CompositionBuilder.swift`, 1 in
  `CompositionBuilder+HeldFrame.swift`, 1 in
  `CompositionBuilder+Orientation.swift`, 1 in `Exporter+Frame.swift`), deliberate because their replacements are `async`-only
  and `async` is confined to `MediaImporter.swift` and `SpeechEngine.swift`
  (spec §11 W-8). Any fifth warning is new and yours; `make gate` holds the
  check to exactly those four (`TYPECHECK_BASELINE` in `tools/proof/gate.py`),
  and a change that fixes one deletes its row there. It stops before
  SILGen, so a clean typecheck does not prove the app builds; only `make app`
  does.
- A probe or the harness compiles ONLY through `tools/proof/swift_build.py`
  (`build()`; `python3 tools/proof/swift_build.py typecheck <probe.swift>…`
  checks a probe's types in seconds): one swiftc line on every core, a build
  reused only when every input is byte-identical.
- `make app`/`make app-debug`/`make dist` build the assistant helper in their
  "Build Agent Helper" Xcode step with `tools/agent/build_helper.sh`
  (SwiftPM release on `build/agent-swift`, skipped by its stamp while
  `agent/` is unchanged; a worktree's first build fetches and compiles
  Slaude, which needs the network; spec §11 SA-8). Nothing in the tree
  builds with Bun or TypeScript since road map "swift-helper" SA4 (SA-11).
- `FrameJob.xcodeproj` is generated; never commit it. xcodegen and
  `make typecheck` both glob `app/Sources/`, so a new Swift file needs no
  registration anywhere.
- **A build for another Mac comes only from a push to the `publish` branch**
  (`.github/workflows/publish.yml`, spec §11 PUB-1..PUB-5): Distribution,
  Developer ID-signed, checked by `published_check.py`, notarized, a DMG on a
  GitHub Release. Pushing there publishes, so it is the owner's to ask for.
  The base version is the `VERSION` file (MAJOR.MINOR), as in Rasterize;
  the workflow file's NAME owns the run counter and is never changed. Every
  local build stays ad-hoc signed.

## File map

```
core/                Rust staticlib — the model, the ops, the plan, the recipe,
  include/…_core.h     export settings, the generic MCP server, the index of a
                       WebM/Matroska file being imported and the WebM file an
                       `av1_webm`, `vp9_webm` or `vp9_alpha_webm` export writes.
                       THE FFI CONTRACT
  src/                 core/CLAUDE.md has the module map
  tests/               black-box, through the FFI
graphic/             Rust crate — the graphics engine (road map 10): a Module run in
  src/                 sandboxed QuickJS returns SVG per frame; rasterize (usvg →
  tests/               resvg → BGRA), measure_text. graphic/CLAUDE.md has its rules
  vendor/              tiny-skia 0.12.0 with the gradient-dither patch (spec §11 PR-13) and the
                       deep-pixmap patch (PR-15)
filter/              Rust crate — the written filters' checker (spec §11 WF-8, WF-9, WF-11): one
  src/                 `.fjfilter` text in, its description and naga's Metal out, or one refusal;
  tests/               core/src/ffi_filter.rs links it; the app checks only its own three files.
                       filter/CLAUDE.md has its rules
mcp-proxy/           Rust crate — `framejob-mcp` (road map 14 MC3, spec §11 MC-3): the stdio
  src/                 MCP server bundled in Contents/Helpers; answers initialize, ping and
  tests/               tools/list itself (the build's catalog snapshot when no Frame Job runs),
                       forwards the rest over the agent socket and launches its own bundle
                       for a tools/call. std + serde_json; mcp-proxy/CLAUDE.md has its rules
agent/               the assistant helper (spec §11 SA-1): a SwiftPM package on Slaude
  Package.swift        (Package.resolved committed), Frame Job's own, ported once from
  Sources/ Tests/      Doctored's b524babc with no identity rule (SA-11); agent/CLAUDE.md
                       has its rules; make agent-test runs its suite and
                       tools/proof/agent_helper_drive.py holds the release helper to its
                       recordings (SA-13)
  prices/              anthropic.json (LiteLLM's Anthropic rows, $/MTok; written only by
                       `make prices` → update.py; embedded in the helper), cases.json
                       (the fixture both price readers run), reduce_cases.json (the
                       fixture update.py's and PriceTable.swift's LiteLLM reducers run)
app/
  Sources/             AppKit app, programmatic UI (app/CLAUDE.md has the map)
  Resources/Shaders/   Compositor.metal — the per-layer compositing pass, and a 3D level's
                       three passes (decode, film, composite; spec §11 ST-8);
                       ExportI010.metal — the bundled encoders' 64RGBAHalf → planar 10-bit
                       I010 (or, for `vp9_webm`'s SDR picture, 8-bit I420) conversion, and
                       `vp9_alpha_webm`'s alpha as a second 8-bit picture
                       (`framejob_export_alpha8`)
  Resources/Models/    silero_vad.mlmodelc, vendored compiled (PROVENANCE.md)
  Resources/Filters/   the bundled written filters, one `.fjfilter` each (spec §11 WF-22); a file's
                       name and its settings' names and types are permanent
  Bridging/            the bridging header importing core/include/framejob_core.h,
                       and FrameJobObjCCatch.h, the `@try` shim (spec §11 #525)
designs/             the spec, adr/ (condensed records), the handoffs — the table above
samples/             the owner's real recordings for real-material work; README.md says what
                     each is and how it measures
archive/             closed road maps and histories, verbatim; INDEX.md — read only when asked
docs/site/           the public documentation site: Astro Starlight, pnpm; its own CLAUDE.md and README.md
docs/feature-book/   the feature book: a local Starlight site generated from designs/features by tools/proof/feature_book_data.py (make feature-book); its README.md
docs/agents/         what the engineering skills read: tracker, labels, domain docs
docs/graphics-api.md the graphics reference an agent reads; graphic/tests/reference.rs runs every js block
tools/proof/         mcp.py, the per-phase proof scripts, harness/ (offscreen chrome),
                     swift_build.py (the one probe build line and its cache),
                     proof_app.py (which app a proof drives, and the stale refusal),
                     gate.py (make gate: the Full tier, skipping what already passed)
                     mutant_anchors.py (make test: every proof's mutant anchors counted in the tree)
                     agent_helper_recorded/ (the helper drive's recordings, one per case;
                     rewritten only by agent_helper_drive.py --record, spec §11 SA-13)
tools/demo-video/    the feature-video pipeline (road map "feature-videos" FV0, spec §11
                     FV-22..FV-34): build.py (a storyboard voiced, one take of a renamed
                     Release copy recorded by a second, assembled and exported), take.py,
                     record.py, assemble.py, cues.py, spend.py (the $20 ledger), voice.py,
                     music.py, catalog.py, screen_lock.py (every build while videos are
                     made; a take is stopped only with SIGTERM), selftest.py (`make test`),
                     graphics/fj-*.js, stories/; STYLE.md says how to write a storyboard;
                     footage and output live in ~/devel/framejob-videos/
tools/codecs/        build_codecs.py (the encoders' pins, fetch, build and stamp; `make codecs`)
                     and PROVENANCE.md; the archives and headers land in build/codecs/
tools/agent/         build_helper.sh (every app build's assistant helper: SwiftPM release on
                     build/agent-swift from $PROJECT_DIR, its stamp and path record, strip and the
                     signature, spec §11 SA-8) and agent_test.py (make agent-test: the Swift
                     helper's suite and its scratch-path guard)
tools/licenses/      acknowledgements.py (+ _selftest.py): writes Contents/Resources/Acknowledgements.txt
                     in every build from cargo metadata, the helper's resolved Slaude checkout under
                     build/agent-swift and the bundled text (spec §11 PUB-10, SA-10); spdx/MIT.txt,
                     PROVENANCE.md
.github/             workflows/publish.yml (the publish branch's signed, notarized DMG, spec §11
                     PUB-1..PUB-5; the `build/codecs` Actions cache, PUB-12; run on the owner's self-hosted Mac,
                     PUB-13) and ExportOptions.plist (its developer-id export)
project.yml          xcodegen definition; Makefile; README.md (user-facing, linking the site's pages)
VERSION              the base version, MAJOR.MINOR; `make project` feeds it to xcodegen and
                     the publish workflow appends its run number (spec §11 PUB-2)
```

## Architecture

**Rust decides, AVFoundation and Metal do** (spec §7). The core holds the
project (JSON, spec §5.2), every edit, the composition plan, the per-frame
recipe, the index of a WebM/Matroska file being imported and the WebM file an
`av1_webm`, `vp9_webm` or `vp9_alpha_webm` export writes (its container only; the packets come from Swift). Swift owns windows, gestures, undo, AVFoundation playback and export,
the Metal compositor, media import and its caches and on-device analysis of
the media (Vision and Sound Analysis on the analysis lane, cached per media
in `cache/analysis/`; the core reads only what a tool or op hands it), and
agent dispatch. No
pixel or sample work in Rust; no ffmpeg dependency in the product. The AV1 and
VP9 encoders (SVT-AV1, libvpx; `designs/adr/codec-export.md`) are
platform-side like AVFoundation: Swift calls them through the bridging header,
no `rc_*` export wraps them (spec §11 CX-4).

### FFI contract

- `core/include/framejob_core.h` is a **hand-maintained** C header, the single
  contract between the worlds. **The FFI is three files in lockstep**: a Rust
  `#[no_mangle]` export, its entry in the header, and its wrapper in
  `app/Sources/ReelCore.swift` and its `ReelCore+<Area>.swift` files, **the
  only files that call `rc_*`** (spec §11 CJ-8 (l)); a new wrapper goes in
  the file of its area.
- A handle is an immutable project. **Every edit is pure and answers one of
  three arms** (`core/src/outcome.rs`, spec §5.5): applied with the new
  project, an identity, or refused in the rule's own sentence. Only the first
  is an undo step. `ProjectDocument` is the single mutation point and undo is
  its stack of handles.
- Edits are JSON ops through `rc_project_apply`. **The op table is two
  halves**: what an op MEANS is the module doc of `core/src/edit.rs`, and
  what it TAKES — every argument's name, kind and required-ness — is
  `core/src/op_table.rs`, as data, published as JSON Schema by
  `rc_op_schemas`. `ReelOps.swift`'s typed builders,
  `AgentCatalog*.swift`'s tools and spec §6 mirror them — change one, change
  all four — **except that every op TOOL prints the arguments half instead of
  restating it** (`AgentCatalog.opTool`), so an argument added to an op costs
  a sentence of prose there and no schema. A tool that takes more or less
  than its op does says so in `AgentCatalog+Declarations.swift`, one row and
  one reason each. The envelope's `scope` key addresses an edit inside a
  nest.
- Persisted-state changes bump `RC_FORMAT_VERSION` in `core/src/format.rs`
  **and** the header.
- Errors: `rc_project_apply` returns NULL three distinguishable ways, and the
  two message channels are never both written. NULL with NEITHER written is
  an identity; NULL with `reason_out` set is a refusal and that string is the
  rule's own sentence; NULL with `err_out` set is invalid input. The first two
  make no undo step and only the third is an error. `"internal error: …"` is a
  caught panic.

### Where a feature lands — the standard recipe

Every shipped feature follows the same shape; putting a step's code anywhere
else is what bloats files:

1. **Core:** the op's semantics in an `impl Project` block in the module of
   its own concern (a new concern is a new module); the row in `edit.rs`'s
   enum and module-doc table, and its arguments in `op_table.rs` (which is
   where `OP_NAMES` comes from); a persisted field with a serde default and a
   `schema_vN.rs`; a new `core/tests/*.rs`. A field lands in the same phase as
   the thing that renders it.
2. **FFI**, only when a new `rc_*` export is needed: Rust → header →
   the ReelCore file of its area.
3. **Swift:** the typed builder in `ReelOps.swift`; a small value or model
   file; an `EditorViewController+<Feature>.swift` with its validator arm; an
   inspector section REGISTERED in `ClipPane.makeSections()`; a menu item in
   `AppDelegate+Menus.swift`; a gesture as a session struct.
4. **MCP mirror:** a handler in `AgentServer+<Feature>.swift`, a catalog entry
   declaring `scope`, and a comment naming the UI path it mirrors.
5. **Documents:** spec §5.2 / §6 / §7.10 for anything they mirror; the map
   entry in the per-side `CLAUDE.md` if a file's role changed; the feature's
   page in `docs/site/` (and its README highlight and its rows on the site's
   menu and keyboard reference pages when it adds one), with its row in
   `src/data/features.json`; its entry in `designs/features/MAP.md` and the
   lines of its brief; the phase's record in its
   road map.
6. **Verify:** as "Verification" below says; then read the change back
   adversarially before committing.

## Rules

- Conventions are Rasterize's — `~/devel/rasterize`'s three `CLAUDE.md`
  files are the parent text for anything not settled here.
- **Every user-visible edit gets an MCP mirror** (spec §7.9): a handler, a
  catalog entry, and a comment naming the UI path. The startup parity check
  in `AgentServer.prepareCatalog()` has SIX parts: catalog names against handler
  names, every op in the core's table against the tools (through
  `rc_op_names`, with an explicit allow-list for ops that deliberately have
  none), each tool's schema shape, that every op tool declares `scope`,
  that every op tool declares the CORE's own arguments for its op — each one
  described, and no description for an argument no op has
  (`AgentServer+Parity.swift`), and that every tool `ModelKeys.keyed` names
  exists and its description carries its key's clause
  (`AgentServer+Parity.swift`, spec §11 CJ-13). What it cannot see is a CALL, which two
  things guard at dispatch: the argument GATE in `AgentServer+Gate.swift`
  compares the caller's keys to the schema the tool published and refuses a
  stranger by name, for all one hundred and twenty-six product tools (and the dev tools,
  road map 11), before any handler runs;
  and the throwing helpers in `AgentServer+Arguments.swift` refuse a value a
  handler cannot read by name rather than dropping it.
- **A feature that needs a language or cloud model tests its key through
  `ModelKeys`** (spec §11 CJ-3): presence, the sentence, the control's or
  menu item's mark, the tool's refusal where it would send, and a row in
  `ModelKeys.keyed`.
- **A file at the ~600-line cap gives something up before it takes anything
  on**, as a pure move landed and gated alone; new files are capped at 400
  lines. Frozen files take wiring only. `core/src/edit.rs` and
  `app/Sources/ReelOps.swift` are exempt (tables, one row per op), and proof
  instruments in `tools/proof/` are held to neither cap. The ledger is
  `wc -l app/Sources/*.swift core/src/*.rs graphic/src/*.rs filter/src/*.rs | sort -rn`; the
  seam a record already named for a file is under "Named next cuts" in
  `designs/adr/app-file-history.md` / `core-file-history.md`.
- **Size rules are per FILE, never per feature.** A brief, design, road map,
  spec or proof never sets a budget on how many lines a feature may add,
  never measures a feature's total against one, and never names code size as
  a reason to cut, trim or drop a feature: a feature takes as much code as it
  needs. Keeping files small is the cap above and its pure moves, nothing
  else (owner, 2026-10-10).
- **A decision in spec §11 is not re-litigated** (`designs/spec/11-decisions/`). A phase that needs a new
  one records it there before the code, not after.
- **A fix never changes what a feature promises on its own authority**
  (`designs/features/README.md`). Before an issue is batched, triage reads the
  feature's brief and the principles in `designs/features/MAP.md`: an issue
  that would contradict a line, or that the brief is silent on where there is
  a real choice, takes the `product-decision` label and waits for the owner;
  where the brief is silent and only one answer fits, the fix adds the line,
  tagged `agent`; a feature with no brief gets one first. A fix that changes an
  `agent` or `inferred` line edits that line in the same change. A new page,
  tool or menu item joins its `MAP.md` entry in the same change, and a new
  feature gets its entry and a brief with the owner's intent before its code.
- **`.secrets/` (gitignored) holds the owner's own keys for proofs**, e.g.
  `.secrets/anthropic-key`, read ONLY by `anthropic_key()` in
  `tools/proof/assistant_prompt_eval.py`. Never open, print, grep, copy or
  list its contents; never move a key from it into an argument, the
  environment of a build, a log or a file. A run that spends money still
  needs its explicit flags (`--live --cap <dollars>`); the file's presence
  spends nothing. Every paid proof request is also held to the month's
  budget (spec §11 P-3, P-6) in
  `~/Library/Application Support/Frame Job Proofs/spend.jsonl`; an agent
  never edits it, raises a budget, or points a verification at it.
- **A check only a person at the machine can make is a row in
  `docs/manual-checks.md`**, added in the change that creates it — never a
  `ready-for-human` issue, and never an instrument built to stand in for the
  person (how a pane looks, whether audio plays, a real key's conversation).
  Automate what a script can truly measure; list only the residue.
- Commit only when asked. A commit message says what was verified and what
  is owed, and the road map's record says the same.

## Verifying a build

A local Distribution build is only ever checked, never launched: it loads
Sparkle, which library validation refuses in an ad-hoc signed hardened app
(spec §11 PUB-7). Debug and Release link with `-dead_strip_dylibs`, so they
never load it.

The app is verified by driving the built binary over MCP and comparing what
it renders — not by reading code. Launch your own instance on your own socket
and only ever kill that one (`pgrep -f "MacOS/Frame Job"` lists them, Debug
and Release alike; the products folder tells them apart; another session may
have one running):

```sh
make app-debug
python3 tools/proof/proof_app.py launch   # prints folder, socket, log, pid
```

Each later command names the printed folder literally
(`mcp.MCP("<dir>/agent.sock")`, `python3 tools/proof/phaseN_proof.py
<dir>/agent.sock`, `grep "Frame Job: " <dir>/framejob.log`), because a shell
variable does not survive from one agent command to the next; stop it by the
pid the launcher prints.

The log line `Frame Job agent socket listening at <dir>/agent.sock` says it is
up (`not bound: <reason>` says why not). Drive it with `tools/proof/mcp.py`'s
`mcp.MCP("<dir>/agent.sock")` (streamable HTTP over the Unix socket), or with
the bundled stdio helper `framejob-mcp` with `RC_AGENT_SOCKET` set to the same
path: one tool per §6 op, each taking the `scope`
envelope key, plus the app-state tools — `open_project`, `new_project`,
`new_project_from_range`, `save_project`, `close_project`, `get_project`, `import_media`,
`import_captions`, `export_captions`, `transcribe`, `consolidate_media`, `detect_silence`,
`detect_fillers`, `transcribe_for_fillers`, `get_transcript`, `get_timeline_transcript`, `get_media_analysis`, `split_at_shots`, `normalize_clip`, `enhance_voice`, `match_audio`, `set_playhead`, `set_range`, `set_selection`, `set_scope`,
`undo`, `redo`, `render_frame`, `export`, `export_status`, `auto_zoom`, `add_shortcut_overlays`, `speed_up_typing`, `cancel_export`,
`record_screen`, `write_graphic`,
`get_graphic`, `graphic_reference`, `render_graphic`, `import_graphic_font`,
`import_graphic_asset`, `delete_graphic`, `rename_graphic`,
`restore_graphic`, `list_graphics`, `insert_graphic`, `export_graphic` and `import_graphic`. A Debug or Release build also has the dev tools
(`snapshot_ui`, `perform_menu_item`, `cancel_sheet`, `select_inspector_tab`;
"Seeing the chrome" below; `play_preview`, which plays a window's preview
for a while and answers the frames composed (#127, spec §11 G-36);
`graphic_memory`, which answers the graphic rasters' memory budget, what is
held and kept, and simulates memory pressure (G-37); `loudness_meter`, which
answers a window's live loudness meter (momentary, short-term, integrated,
true peak, the frames measured and its resets) and resets it (road map
"audio" AP7, AU-77); `land_recording`, which lands fixture files as a
finished recording through the recorder panel's door or `record_screen`'s,
so a proof can watch Enhance the microphone when it lands without a
microphone grant (spec §11 AU-69); and
`analysis_job`, which wants a media's analysis under a document's stand-in
owner and returns at once, or waits for every such job and answers their
runs (spec §11 CJ-27); and `-RCDevAnalysisHold <s>`, which holds each
analysis job before its first frame, polling cancellation, so a proof can
act during it; and `-RCDevAnalysisCanned YES`, with which a canned analysis
marker is honoured (spec §11 CJ-26); and `transcript_view`, which answers
what a window's Transcript tab shows — its tokens, paragraphs, highlight,
selection, fill and status — after focusing its view, selecting words or
clicking one, or driving its find bar (`find`, `find_step`, spec §11 TX-38) (road map "creator-jobs" TX2a, spec §11 TX-23); and
`playback_rebuilds`, which answers a window's preview rebuilds since the last
reset, each with the milliseconds to its build and to its landing (road map
"creator-jobs" SW0, spec §11 SW-1), with the dev-only launch default
`-RCDevRebuildHold <s>`, which holds each rebuild's landing so a proof can
make two edits inside one flight (SW-4); and
`open_link`, which hands the app a `framejob://graphic?src=…` link as a
browser's click does and answers how it ended in place of the alert, with the
dev-only launch argument `-RCDevGraphicLinkLoopbackHTTP YES`, with which that
link's `src` and a redirect may be `http://127.0.0.1` so a proof's local
listener can serve the fetch (spec §11 G-49 (l)); and
`demo_prepare`, `demo_run` and `demo_status`, the demo driver, which in an
instance launched with `-RCDevDemoDriver YES` sizes and fronts an editor
window and drives its UI from a script with posted events, logging the
pointer for a cursor file; its steps name the editor's own targets (clip,
edge, timeline, ruler, playhead, action, inspector, section and `in`,
viewer, handle, media, word, wheel, strip, curve, channel, look, marker,
header), a save is answered ahead
for an export or Save Frame and an open at File ▸ Open…, Add Media…, Relink…,
Locate… and Add Background ▸ Image…, `demo_prepare` answers the panes it
re-applies, and `wait {until: "no-sheet"}` waits out a
sheet (road map "feature-videos" FV1a and FV1b, spec §7.9m, §11
FV-1..FV-21); and
`assistant_send` / `assistant_answer`, which
drive a window's assistant turn against a stand-in server, with the dev-only
launch default `-RCDevAssistantSend <text> -RCDevAssistantReport <path>` for
a turn in a launch without the server; and `-RCDevSyncHold <s>`, which holds
Synchronize Audio's background analysis so a proof can act during it; and
`-RCDevRampRenderHold <s>`, which holds each speed-ramp audio render so a
proof can act while it is pending; and `-RCDevCursorLoadHold <s>`, which
holds each cursor track's load so a proof can act while it is pending (road
map creator-jobs CU2, spec §11 CU-26); and `-RCDevFrameReadFault <s>`, with
which a one-frame render never pre-rolls and waits only s seconds for a
sample, so a proof sees the bound end a read that never returns (spec §11
#685); and `-RCDevHideFault YES`, with which no texture can be made for a
clip's hidden copy, so a proof sees the frame fail rather than draw what an
Obscure region hides (spec §11 WF-6); and `-RCDevBlurFault YES`, the same for a
Blur filter's blurred copy (spec §11 WF-7); and `-RCDevWrittenFilters YES`,
which opens `WrittenFilterGate`, so a proof can put a written filter on a clip
before the app may (spec §11 WF-24); and `-RCDevFilterCompileHold <s>`, which
holds each compile of a written filter for s seconds so a proof can act while it
is pending, `-RCDevFilterCompileFault <n>`, with which each filter's first n
compiles fail, and `-RCDevFilterFault YES`, with which no texture can be made for
a written filter, so a proof sees the frame fail (spec §11 WF-29); and `-RCDevWebMFault audio@N|video@N|audio-hold@N`,
which puts a fault in an `av1_webm` export's audio pump or video sink so a
proof can time the stop, spec §11 CX-15 (6); and
`-RCDevGraphicImportAccept YES`, with which the Import Graphic sheet presses
its own Import so a proof can see a package land (spec §11 G-47); and
`-RCDevMatchAudioAccept YES`, with which the Match Audio sheet presses its own
Match so a proof can drive Clip ▸ Match Audio… to its edit (spec §11 AU-128);
and `-RCDevAutoZoomAccept YES`, with which the Auto Zoom sheet presses its own
Zoom once its first plan exists, so a proof can drive Clip ▸ Auto Zoom… to its
edit (spec §11 CU-76);
and `-RCDevSpeedUpTypingAccept YES`, with which the Speed Up Typing sheet
presses its own Apply once its first plan with ops exists (spec §11 CU-93);
and `-RCDevRetimeAccept YES`, with which the Retime Range sheet presses its
own Apply so a proof can drive Clip ▸ Retime Range… to its edit (spec §11
CU-90 (d)); and `-RCDevSwitchSpeakerAccept YES`, with which the Switch by
Speaker sheet presses its own Switch once its first plan exists (spec §11
SW-26); and `-RCDevFollowAccept YES`, with which the Follow Subject sheet
presses its own Follow once it is first enabled (spec §11 VR-29 (h)); and
`-RCDevVerticalAccept YES` (or `in-place`, which unticks Make a copy first),
with which the Make Vertical Version sheet presses its own Make once it is
first enabled (spec §11 VR-39 (h)); and `-RCDevDerivedHidden YES`, with which `new_project_from_range` opens its
document with no window (`display: false`), so a proof can see the windowless
door (spec §11 CJ-52); and `-RCDevVerticalSaveFault <name>`, with which
`make_vertical_version`'s save to a `path` whose last component is `<name>` fails,
so a proof can see the copy closed and its package removed (spec §11 #460); and
`-RCDevMeasureHandBackHold <s>`, which holds the Measuring Sound sheet's
hand-back after the sheet has gone, so a proof can act in that gap (spec §11
#546); and
`-RCDevSaveHold <s>`, which holds each save of a package for s seconds after it is
written and before it is swapped in, so a proof can publish a cache file during one
(spec §11 #429; `analysis_job`'s rows answer `save_waits`, the publishes that waited
a save out); and `cache_ledger`, which answers, for a document's cache folder, how many
publishes of each cache writer met a save and waited it out, and arms a gate that holds a
named writer's next publish until a save of that folder is inside its `-RCDevSaveHold`
(spec §11 #552); and `package_command`, which runs the File menu commands AppKit adds
itself on a project: `duplicate` (File ▸ Duplicate), `move` (Rename… and Move To…),
`save_as` (the save behind Save As…'s panel) and `autosave` (spec §11 #743); and `-RCDevTipsSuite <name>`, which keeps the contribution
reminder's counting state in a throwaway suite and counts the instance, so a
proof can see an agent's export counted and the Contribute window open without
moving the bundle's domain (spec §11 TIP-7, TIP-8, TIP-9); and
`-RCDevExportFault audio@N|video@N|audio-hold@N`, the same for an
`ExportWriter` export's pumps, spec §11 #378), which
Distribution does not. `rc_op_names`
and the catalog are the authority for the counts; the parity check compares
them at startup. `render_frame` writes a PNG and returns its path; `export`
puts the job on the Export Queue and answers an `export_id` at once, and
`export_status` answers it until `done` (`mcp.py`'s `export_with` waits; spec
§11 #326).

A proof picks its app through `tools/proof/proof_app.py`: `RC_PROOF_APP` is
`debug` (the default), `release` or a `.app` path. `mcp.launch`, `mcp.MCP` and
`python3 tools/proof/proof_app.py launch` refuse a tree's built app when any
input is newer than its last complete build (its
`_CodeSignature/CodeResources`), or an instance started before an input
changed, naming the file, its time and the `make` target.

Release-only proofs pass `release_only=` (`git grep release_only= tools/proof`);
recording_proof's socket instance is started with
`python3 tools/proof/proof_app.py launch --app release`.

**Before trusting any MCP proof, `grep "Frame Job: " <dir>/framejob.log`
must print nothing** — that prefix is the startup parity check complaining.
On a Debug build the same complaint is an `assertionFailure` that traps first
(`AgentServer.prepareCatalog`), so `make app-debug` fails at Write Agent
Catalog with `Fatal error: …` instead of logging the line.

A proof's instance shares its bundle's defaults domain (the owner's
`com.kgalligan.FrameJob` for a Release build, `com.kgalligan.FrameJob.debug`
for a Debug build, spec §11 V-5): no
environment moves `UserDefaults` (#238). Never perform a persisting menu item
(View ▸ Snapping, Safe Areas, Hide Inspector, Timeline Track Height, Preview
Quality) on either build: `mcp.py` ends the script with status 3 and
`DEFAULTS MOVED` last on stderr when its session moved a key and no other
Frame Job shares the domain, and only prints the line when one does;
`defaults_proof.py` is its proof. The guard reads the domain with
`CFFIXED_USER_HOME` taken out of `defaults`' environment
(`proof_defaults.read_env`), so a proof run under a scratch home that does
not exist yet, or is removed before the script ends, is compared with
itself: `defaults export` answers no key under a variable naming an absent
folder.

**`tools/proof/` holds the scripts that do this** — an MCP script per phase
over a dependency-free client (`mcp.py`), and beside most of them an
offscreen-chrome script or a probe. Every claim in them is a placement read
back through `get_project`, a BYTE comparison of two PNGs, or a
sample-for-sample comparison of two exports decoded to PCM (which needs
`ffmpeg` at proof time). Its README says how to make the test media, run
one, and which scores are known host-state skips (a locked console, a
Bluetooth output). Add the next phase's proof there rather than writing a
throwaway. Every open document costs an instance threads and memory
(`tools/proof/README.md`, "Relaunch the instance between proof sessions", has
the measured cost and what closing one gives back): a proof that closes what
it opens (`close_project`) can share an instance, and one that does not
relaunches between proof sessions.

Spec §10's per-step verifications are the acceptance tests. What no script
can answer — step 4's "the clip plays with audio", step 5's 60 fps, and the
rest — is a row in `docs/manual-checks.md`, which the owner runs.

## Verification

- **In the loop:** a targeted test (`cd core && cargo test --release --test
  <file> <filter>`), `make lint` after Rust edits, `make typecheck` after Swift
  edits, `make app-debug` before driving the app, and the phase's own rows
  (`--only` where the proof has it) against Debug.
- **Once, when the code is complete:** `make gate`, in the foreground, under
  the 600 s tool cap (`make gate GATE_ARGS=--force` only when a stamp itself is
  in doubt). It stops at the first failure and skips a step whose inputs and
  tools are byte-identical to its last pass, so after a fix it re-runs only
  what the fix can change. Never run one of its steps by hand to stand in for
  it, never re-run an unchanged step, and never run anything twice with no
  edit between.
- **The proof a phase records** runs whole once, on the final instrument,
  against Release (`RC_PROOF_APP=release` after the gate's `make app`), with
  any `release_only` proof the change touches. This is a rule: nothing checks
  which build a recorded run drove.
- **A proof that fails only on Debug** is pinned `release_only="<reason>"` in
  the change that finds it (spec §11 V-4); an assert trap on Debug is a defect
  to fix, never a pin.
- **Mutants** target the decisions the phase adds: about one per new branch,
  threshold, refusal or ordering, usually 3–8; more than 10 only with a reason
  written in the spec. The full set runs once, at the end, on the final
  instrument. A mutant's anchor is counted by `tools/proof/mutant_anchors.py` in
  `make test`: a proof taking `--mutant` holds its mutants in a top-level
  table (tree text as file, anchor, replacement; switches as names), and a new
  table shape or a mutant with no tree text gets its row there in the same
  change, and a table's expression stays pure, because the check evaluates it.
- **A fix pass** re-runs only the rows whose instrument code it changed and
  the mutants whose anchor lines it touched, then `make gate`.
- **Background** only for a command that cannot fit 600 s, waited on once with
  a bound; never a poll loop.

## Seeing the chrome

`screencapture` needs a Screen Recording grant the agent's terminal may or
may not have (it varies by host and session), and without it `screencapture`
silently writes a black PNG. Assume neither: a proof that needs the grant
probes for it and skips its granted tier by name, and a capture is never
trusted until it is checked non-black. The way to LOOK at the chrome is
**`tools/proof/harness/`**: it compiles every file in `app/Sources` except
`main.swift` with a `main.swift` of its own, links the staticlib, opens a
`.framejob` package, puts an `EditorViewController` in an `NSWindow` and
`cacheDisplay`s it into a PNG at the display's backing scale — the same paint
path the window uses, no TCC grant, either appearance, captured on SETTLE.
The preview well comes out as the canvas background (an `AVPlayerLayer` or
Metal layer does not draw into `cacheDisplay`), so nothing about the PICTURE
is ever claimed offscreen; pixel claims go over MCP. `tools/proof/README.md`'s
"offscreen harness" section has the build line, the argument list and the
pinned `UserDefaults`.

To look at the LIVE app, a Debug or Release build (`make app-debug`,
`make app`; never Distribution) has dev tools over MCP (road map 11, spec §11 V-1).
`snapshot_ui` captures the editor, a sheet, Settings, Welcome or the recorder panel, with a
layout dump. `perform_menu_item` runs a menu item by path to put a sheet or
Settings up, `cancel_sheet` closes the sheet, and `select_inspector_tab`
picks an inspector tab and sub-tab. All four work with the
app inactive and its window covered. A capture's look is set at launch with
the dev-only `-RCDevAppearance light|dark`, never switched live. Its scale is
`-RCDevCaptureScale 1|2|3` (spec §11 #539), which `screens.py` pins to 2, so a
capture is 2× on a 1× display without moving a window. To see every
catalogued screen at once, `python3 tools/proof/screens.py` walks
`designs/screens/`, once per look, each time on its own pinned instance. It
writes each screen's PNGs and layout dumps and one `screens.md` with the
prose and each capture's layout problems. The last screen is the recorder
panel: shown from the background it no longer takes key (#137), but an
instance that is active when it runs still gets a key panel with Record on
Return, so the script stops each instance straight after capturing it.

Two rules from it worth carrying into any proof: **identical, stable,
DIFFERENT output across processes is an Auto Layout ambiguity to find, not a
race to out-wait** — reach for constraint priorities, not for more run-loop
turns (on an `NSStackView` that is `setHuggingPriority(_:for:)`;
`setContentHuggingPriority` is inert on a stack); and **when the thing to
check is app ARITHMETIC or app STRUCTURE with
no caller a script can reach** (a menu, a validator, a cue builder, a queue),
the answer is a probe compiled from `app/Sources` through
`tools/proof/swift_build.py`, not a photograph. A probe that will not build is a scored
FAILURE, never an exit, so a rotted instrument cannot take a score down with
it. **That rule applies to historical instruments too.** The meter and welcome
comparisons build old `app/Sources` with the matching old core and header in
isolated output directories, using the current guarded `harness/main.swift`
for both paints; `cloud_captions_probe.py`'s W and SP baselines build the
same way through `reference_build.py`, each in its own folder. A proof that
compares with the base's built APP (`co2a_proof.py` D15, `ramp_proof.py` U1)
finds its base with `tree_copy.default_base()` and builds it whole with
`tree_copy.make_base_copy`; it never pins a commit's `app/` against the
tree's core. A failed current or reference build is a scored failure,
including an FFI diagnostic; it is never a historical skip or a reason to
fall back to the old harness. Only the recording proof's granted tier can
skip rows for a named host condition such as a locked console.

## Agent skills

### Issue tracker

GitHub Issues on `kpgalligan/framejob`, through the `gh` CLI. See `docs/agents/issue-tracker.md`.
**Every issue an agent creates carries the `ai-drafted` label**, beside any
triage label: `gh issue create --label ai-drafted …`. **It also carries
`low-priority` unless it is urgent** — data loss or a corrupt project reachable
in ordinary use, a crash or hang reachable in ordinary use, a secret leak, or
something blocking other work now.

### Triage labels

The five default role strings (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one root `CONTEXT.md`, with spec §11 as the decision record in place of `docs/adr/`. See `docs/agents/domain.md`.
