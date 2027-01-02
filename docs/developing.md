# Developing Frame Job

Frame Job is a Swift/AppKit app over a Rust staticlib core. This page is for
someone building it from source or changing it: what you need, the `make`
targets, how the repository is laid out, the shape of the architecture,
publishing a release, and driving a build over MCP to check it. The rules a
change must follow live in the `CLAUDE.md` files next to the code they govern;
this page points to them rather than repeating them.

## Requirements

- **Xcode 26 or later** (the macOS 26 SDK). The build compiles a Metal shader;
  if `xcrun metal --version` fails, install the Metal toolchain with
  `xcodebuild -downloadComponent MetalToolchain`.
- **Rust** (stable, through `rustup`/`cargo`).
- **[xcodegen](https://github.com/yonaskolb/XcodeGen)**, which generates the
  Xcode project.
- **The network, once per worktree**, for the assistant helper: every app
  build makes it with SwiftPM (`tools/agent/build_helper.sh`), and a
  worktree's first build fetches and compiles its dependency, Slaude, from
  GitHub (Xcode's toolchain builds it; nothing else is installed for it).
- **[cmake](https://cmake.org)** (`brew install cmake`), which builds the
  bundled AV1 and VP9 encoders (SVT-AV1 and libvpx, spec §11 CX-5) with the
  system's `/usr/bin/perl` and Xcode's clang; no nasm, yasm, meson or ninja.
  `make app`, `make app-debug`, `make typecheck` and `make test` build them
  first; without cmake they fail, naming `brew install cmake`.
- **Python 3** for the scripts in `tools/proof/` and `tools/codecs/`, and `ffmpeg` for the proofs
  that compare exported sound sample for sample (proof time only — the product
  has no ffmpeg dependency).
- **Network access for the first build.** The app links
  [Sparkle](https://sparkle-project.org) 2 (the published build's updater,
  spec §11 PUB-6..PUB-9) as a Swift package, pinned in `project.yml`; the
  first `make app`, `make app-debug` or `make dist` fetches it into
  `build/SourcePackages/`, and later builds reuse that copy. The first
  `make codecs` (which those targets and `make typecheck` and `make test` run)
  likewise fetches the encoders' two pinned tarballs, about 17 MB, into
  `build/codecs-downloads/`, checks each by SHA-256, and builds them into
  `build/codecs/` in about a minute; later builds reuse them by their stamp.
  The first `make test` (through `make agent-test`) likewise fetches
  [Slaude](https://github.com/kpgalligan/Slaude), the Swift client for the
  Claude API that the assistant helper is built on, at the
  revision `agent/Package.swift` pins, and builds it in debug into
  `build/agent-swift-test/` in about two minutes; later runs reuse it.

## Make targets

| Target | What it does |
|---|---|
| `make app` | Builds the Rust core (release) and the bundled encoders (`make codecs`), generates the Xcode project, and builds the Release app into `build/Build/Products/Release/Frame Job.app` (about 90 s). Its "Build Agent Helper" step builds the Swift assistant helper with `tools/agent/build_helper.sh` (SwiftPM release on `build/agent-swift`, skipped by its stamp when `agent/` is unchanged); a worktree's first build fetches and compiles Slaude, about two minutes more. |
| `make codecs` | Builds the bundled encoders, SVT-AV1 v4.2.0 and libvpx v1.17.0 (spec §11 CX-2..CX-5), with `tools/codecs/build_codecs.py`: each pinned tarball fetched and checked by SHA-256 (a mismatch fails, naming both digests), built arm64, static and encoder-only, and installed with its headers and licence texts into `build/codecs/`. A stamp keyed on the script, the pins and the tool versions makes a repeat a no-op; Xcode's "Build Codecs" step runs the same script. `tools/codecs/PROVENANCE.md` records the pins. |
| `make app-debug` | The same (the Rust core and `make codecs` first) with the Debug configuration: `build/Build/Products/Debug/Frame Job Debug.app`, an app called "Frame Job Debug" with its own bundle id (`com.kgalligan.FrameJob.debug`) and settings. Unoptimised, so it rebuilds in seconds after a one-file edit. |
| `make run` | `make app`, then opens it. |
| `make typecheck` | `make codecs` first (the bridging header includes the encoders' headers, found with `-Xcc -Ibuild/codecs/include`), then typechecks every Swift file in `app/Sources` with `swiftc` (with the dev tools compiled in). Seconds. It is the only authoritative Swift check, but it stops before code generation, so only `make app` proves the app builds. |
| `make test` | `make codecs` first, then the Rust tests of `core/`, `graphic/`, `filter/` and `mcp-proxy/`, then the scripted checks that need no app: the assistant's agent lane and prompt texts (the agent lane's B1 builds the release helper and measures its first request), the price function and the proofs' spend budgets (no network), the helper build script's rules over toy packages (`tools/proof/agent_build_proof.py`), the Swift assistant helper's suite (`make agent-test`) and its drive over scripted conversations on the stand-in API, every event and request held to its recording (`tools/proof/agent_helper_drive.py`), the menu inventory and spec index against the tree, the self-tests of the encoder build, the acknowledgements' generator, the probe build, app-choice, gate and appcast scripts, the defaults clean-up, the old-name residue check, the spelling scan of the app's strings, the site and `README.md`, the count of every proof's mutant anchors in the tree, and the feature book's data step over scratch copies and the tree (`tools/proof/feature_book_data.py`; no node). |
| `make agent-test` | The suite of the Swift assistant helper in `agent/` (the SwiftPM package the app bundles, road map "swift-helper", `designs/adr/swift-helper.md`; the app's build makes its release product, never this debug build): `swift test` with the package's own targets held to no warnings, on `build/agent-swift-test/`, which `tools/agent/agent_test.py` empties first when it was copied from another tree. No network after the first fetch, dummy keys only. Part of `make test`. |
| `make lint` | `cargo clippy --all-targets -- -D warnings` in `core/`, `graphic/`, `filter/` and `mcp-proxy/`. |
| `make fmt` | `cargo fmt` in the same four crates. |
| `make gate` | The one full verification: the name residue check, typecheck (held to exactly its known warnings), `cargo fmt --check`, lint, test, then `make app` with the Release app's entitlements and signature checked. Serial, stops at the first failure, and skips a step whose inputs and tools are byte-identical to its last pass (its state is in `build/gate/`). `make gate GATE_ARGS=--force` runs every step. |
| `make dist` | `make app`, then the Distribution configuration — Release without the dev tools — into `build/Build/Products/Distribution/Frame Job.app`, then the binary and signature checks (`tools/proof/dist_check.py`) and the check the publish workflow runs on what it ships (`tools/proof/published_check.py`); both run, and it fails if either does. Only this target compiles the updater (Sparkle, `FRAMEJOB_UPDATER`), so only its build loads Sparkle.framework, and, signed ad hoc, it cannot be launched: library validation refuses the framework (spec §11 PUB-7). It is only ever checked, never run. |
| `make project` | `xcodegen generate`, with the base version from `VERSION`. |
| `make prices` | **Network.** Regenerates `agent/prices/anthropic.json` from LiteLLM's price table; the file's only writer, never run by another target. A refresh moves the prices in the helper drive's recordings, so follow it with `python3 tools/proof/agent_helper_drive.py --record`, whose printed changes must be only `dollars` and the bundled table's `as_of` (spec §11 SA-13). |
| `make feature-book` | **Network on its first run.** Builds the feature book, a local, read-only site generated from `designs/features/`, and serves it at `http://localhost:4331` until Ctrl-C: `tools/proof/feature_book_data.py` writes its data, pnpm (or `corepack pnpm`) installs and builds it, and the built pages, links and anchors are checked. Needs Node 22.23.4 or later. `make feature-book-build` stops before serving. Never part of `make test` or `make gate`. |
| `make clean` | Removes `build/` (the built encoders and their downloaded tarballs with it, so the next build fetches them again), the generated project and `app/Info.plist`, and runs `cargo clean` in the three crates. |

A single Rust test runs as `cd core && cargo test --release --test edge slip`
(the test file's name, then a name filter). Finish Rust work with `make fmt`
and a clean `make lint`.

There are no Swift unit tests. The app is checked with `make typecheck`, by
driving the built app over MCP, and with the probes in `tools/proof/` (see
[Verifying a build](#verifying-a-build)).

### The Xcode project is generated

`FrameJob.xcodeproj` is generated from `project.yml`, the source of truth.
Never commit it. Run `make project` after editing `project.yml`, never a bare
`xcodegen generate`: `make project` feeds the base version from `VERSION` into
the project, and a bare run leaves the version blank. Both xcodegen and
`make typecheck` glob `app/Sources/`, so a new Swift file needs no
registration.

## Repository layout

```
core/            Rust staticlib: the project model, every edit, the composition
  include/         plan, the per-frame recipe, export settings, the MCP server,
  src/             the WebM/Matroska index. include/framejob_core.h is the
  tests/           hand-maintained C header, the FFI contract. Tests are
                   black-box, through the FFI.
graphic/         Rust crate (a path dependency of core): the graphics engine —
  src/ tests/      a JavaScript module in sandboxed QuickJS returns SVG per
                   frame, rasterized to BGRA.
filter/          Rust crate (a path dependency of core): the checker of a filter
  src/ tests/      a person writes — one WGSL text in, its description and its
                   Metal out, or one refusal. The app runs its own filters' texts
                   through it.
mcp-proxy/       Rust crate: framejob-mcp, the stdio MCP server bundled in
  src/ tests/      Contents/Helpers, which forwards to the app's socket and
                   launches the app on a tool call.
agent/           The assistant helper, a SwiftPM package on Slaude (road map
  Package.swift    swift-helper), built into Contents/Helpers/framejob-agent by
  Sources/ Tests/  tools/agent/build_helper.sh and tested by `make agent-test`.
  prices/          The Anthropic price table and the fixtures its readers run.
app/
  Sources/         The AppKit app, programmatic UI (no storyboards).
  Resources/       Shaders/Compositor.metal, Models/ (the voice model),
                   Fonts/ (the bundled typefaces), and bundled media.
  Bridging/        The bridging header importing framejob_core.h and the
                   encoders' headers.
designs/         spec/ (the normative spec, one file per section), adr/
                 (condensed decision records), the design handoffs, screens/
                 (the screen catalog).
docs/            site/ (the public documentation site), feature-book/ (the
                 local site generated from designs/features), graphics-api.md,
                 manual-checks.md, agents/ (what the engineering skills read),
                 this file.
tools/agent/     build_helper.sh (every app build's assistant helper: SwiftPM release on
                 build/agent-swift, its stamp, strip and signature) and agent_test.py
                 (`make agent-test`: the Swift helper's suite and its scratch-path guard).
tools/codecs/    build_codecs.py (`make codecs`: the bundled encoders' pins, their
                 fetch, digest check, build and stamp) and PROVENANCE.md.
tools/licenses/  acknowledgements.py (every build's third-party notices,
                 Contents/Resources/Acknowledgements.txt) and its selftest
                 (acknowledgements_selftest.py), the one vendored text it needs
                 (spdx/MIT.txt) and PROVENANCE.md.
tools/demo-video/ The feature-video pipeline (road map "feature-videos" FV0):
                 build.py (a storyboard voiced, recorded in one take of a renamed
                 Release copy, assembled and exported), take.py, record.py,
                 assemble.py, cues.py, spend.py, voice.py, music.py, catalog.py,
                 screen_lock.py (every build while videos are made), selftest.py
                 (`make test`), graphics/fj-*.js, stories/ and STYLE.md (how to
                 write a storyboard). Footage and output live in
                 ~/devel/framejob-videos/.
tools/proof/     The verification scripts: mcp.py (the MCP client), the
                 per-feature proofs and probes, harness/ (the offscreen chrome
                 capture), swift_build.py, proof_app.py, gate.py.
archive/         Closed road maps and histories, verbatim; INDEX.md.
.github/         workflows/publish.yml and ExportOptions.plist.
project.yml      The xcodegen definition.
Makefile         Build orchestration.
VERSION          The base version, MAJOR.MINOR.
```

## Architecture

**Rust decides, AVFoundation and Metal do.** The core holds the project (as
JSON), every edit, the composition plan and the per-frame recipe, and reads a
WebM or Matroska file's index for the import's copy. Swift owns the windows,
gestures, undo, AVFoundation playback and export, the Metal compositor, media
import and its caches, and agent dispatch. There is no pixel or sample work in
Rust and no ffmpeg dependency in the product. The preview and the export share
one description of the movie, so a frame that differs between them is a bug in
the compositor or the builder, never in a second rendering path.

**The FFI contract.** `core/include/framejob_core.h` is a hand-maintained C
header and the single contract between the two worlds. It is three files in
lockstep: a Rust `#[no_mangle]` export, its entry in the header, and its
wrapper in `app/Sources/ReelCore.swift` and its `ReelCore+<Area>.swift` files, the only files
that call `rc_*` (spec §11 CJ-8 (l)); a new wrapper goes in the file of its area.

- A project handle is **immutable**. Every edit is pure and returns a new
  handle, so undo is a stack of handles and publishing a handle to the
  compositor's queue is safe. Complex data crosses as UTF-8 JSON, which also
  gives an MCP agent the same vocabulary the app has.
- Edits are JSON ops through `rc_project_apply`, which answers one of three
  ways: applied (a new project, the only one that makes an undo step), an
  identity (NULL with no message: nothing needed to change), or a refusal
  (NULL with `reason_out` set: the rule's own sentence). NULL with `err_out`
  set means the input could not be read, and only that is an error.
- What an op means is the module doc of `core/src/edit.rs`; what it takes is
  `core/src/op_table.rs`, published as JSON Schema. The Swift builders, the
  MCP tool catalog and spec §6 mirror them.
- A change to persisted state bumps `RC_FORMAT_VERSION` in
  `core/src/format.rs` and in the header.

**Where the maps are.** The module map, file sizes and per-side rules are in
the `CLAUDE.md` beside each side's code: [`core/CLAUDE.md`](../core/CLAUDE.md),
[`app/CLAUDE.md`](../app/CLAUDE.md) (which also has the Swift file map),
[`graphic/CLAUDE.md`](../graphic/CLAUDE.md) and
[`mcp-proxy/CLAUDE.md`](../mcp-proxy/CLAUDE.md). The spec's
[§7](../designs/spec/07-architecture.md) is the architecture, with the Swift
file map in [§7.4](../designs/spec/07.4-swift-file-map.md) and the Rust module
map in [§7.10](../designs/spec/07.10-rust-module-map.md). The root
[`CLAUDE.md`](../CLAUDE.md) has the standard recipe for where each part of a new
feature lands, and the rules every change follows (an MCP mirror for every
user-visible edit, the per-file line caps, the decisions in spec §11 that are
not re-opened).

## Publishing a release

A build for another Mac comes only from a push to the `publish` branch, which
runs `.github/workflows/publish.yml`. Pushing there publishes, so it is the
owner's call. The workflow:

1. stops at once when the `SPARKLE_ED_PRIVATE_KEY` secret is missing, so
   nothing ships without an update signature;
2. archives the Distribution configuration signed with Developer ID and
   exports it;
3. checks the exported app with `tools/proof/published_check.py`;
4. packs it, with an Applications link, into `FrameJob.dmg`, signs the DMG,
   notarizes and staples it;
5. signs the stapled DMG with the EdDSA key (Sparkle's `sign_update`, from the
   package the archive resolved) and writes a one-item `appcast.xml` for it
   (`tools/proof/appcast.py`);
6. attaches both to a GitHub Release tagged `v<version>`, creating the release
   or replacing both files on a re-run. A new release is made Latest unless
   the current Latest has a higher run number (an old run re-run), because
   every installed copy reads its updates from
   `https://github.com/kpgalligan/framejob/releases/latest/download/appcast.xml`
   (spec §11 PUB-6). The repository must be public for that feed and the DMG
   to download.

The version is the `VERSION` file (MAJOR.MINOR) plus the workflow's run
number, and the build number is the run number, so bump `VERSION` for a new
minor line. The run counter belongs to the workflow file's name; never rename
it. The newest build is always at
`https://github.com/kpgalligan/framejob/releases/latest/download/FrameJob.dmg`.

The workflow runs no tests: run `make gate` and `make dist` on what you push.
The runner builds the bundled encoders itself: the archive's "Build Codecs"
step fetches the pinned tarballs and builds them with the machine's cmake, as
a local build does.

**The runner (spec §11 PUB-13).** The job runs on the owner's always-on Mac,
not on a GitHub-hosted machine: a self-hosted runner registered to this
repository as `framejob-mac` with the label `framejob-publish`, installed in
`~/actions-runner/framejob` and kept running by its LaunchAgent. A push to
`publish` waits until that Mac is on and its runner is up
(`~/actions-runner/framejob/svc.sh status`; `svc.sh start` starts it). The
workflow uses the machine's own tools: a missing `cargo`, `rustc`, `xcodegen`,
`cmake`, `jq`, `gh` or `python3` stops the run naming it, and none is installed
or upgraded. The one exception is Xcode's Metal toolchain, which it downloads
when `xcrun metal --version` fails. To move the runner to another Mac, remove it
there with `./config.sh remove` (after `./svc.sh uninstall`) and register a new
one with the same label.

**The encoders' cache (spec §11 PUB-12).** A "Read the pins" step computes
`tools/codecs/build_codecs.py --print-key` under the "Build Codecs" step's
PATH prefix (`/usr/bin:/opt/homebrew/bin:/usr/local/bin`), so cmake and
`python3` resolve as they do inside Xcode, and `build/codecs` is restored from
the Actions cache under `codecs-<key>`, with no `restore-keys`. After the
Archive, whatever its outcome, a step compares `build/codecs/stamp.json`'s key
with that key: a missing stamp or another key is a `::warning::` naming both,
and the folder is not saved; on a cache miss with equal keys it is saved, so a
later failed step does not lose the build. The stamp, not the cache, decides
whether Build Codecs reuses the folder, so a stale cache can never ship. A
change to the script, the pins, cmake or the SDK changes the key and builds
the encoders again once.

**The acknowledgements (spec §11 PUB-10, PUB-11).** Every build writes
`Contents/Resources/Acknowledgements.txt` (project.yml's "Write
Acknowledgements", `tools/licenses/acknowledgements.py`): each shipped crate
(`cargo metadata` over every non-dev edge of `core/` and `mcp-proxy/`), Slaude,
the assistant helper's one dependency (its revision and its texts read from the
helper's resolved SwiftPM checkout under `build/agent-swift`, spec §11 SA-10:
its own Apache-2.0 licence and the Anthropic Python SDK's it is transformed
from), Sparkle, the encoders, the voice-activity model and each font, each with
its full licence text. A crate with no licence file gets the canonical SPDX
text from `tools/licenses/spdx/` under its authors, and the build fails naming
it when that text is not vendored; a licence file nested in a package must be
listed in the generator's `NESTED`, or the build fails naming it. `make dist`'s
`dist_check.py` D42/D43 and the workflow's `published_check.py` P25 hold the
file to every shipped component (D44–D47 and P26, P27 hold the `framejob://`
link's dev switch out of Distribution and its scheme to `framejob`, and D48/D49
the written filters' dev switch out of Distribution); P22–P24 hold the encoders (each one's own
string in the binary, which the archive's strip keeps; the load commands; the
licence texts).

**The assistant helper on the runner.** The Archive's "Build Agent Helper"
step runs `tools/agent/build_helper.sh`, so SwiftPM fetches Slaude from GitHub
and compiles it in release on every publish (no cache is kept for it); the
workflow installs no Bun (spec §11 SA-10).

What only a real publish shows: a cache save on its first run, and on the
second a hit, `codecs: reused <key>` in the Archive's log and no stamp
warning; the Developer ID export keeping `Acknowledgements.txt` (P25 over the
exported app); and SwiftPM building the helper inside the Archive, signed with
the Developer ID identity and a timestamp, within the job's 60 minutes.

The signing and notarization credentials are secrets in the repository's
`publish` environment (Settings ▸ Environments), whose deployment branches are
restricted to `publish`:

| Secret | What it is |
|---|---|
| `DEVELOPER_ID_P12_BASE64` | The Developer ID Application certificate with its private key, exported as a `.p12` and base64-encoded. |
| `DEVELOPER_ID_P12_PASSWORD` | That `.p12`'s export password. |
| `KEYCHAIN_PASSWORD` | Any random string, for the temporary signing keychain. |
| `APPLE_TEAM_ID` | The Apple Developer team id. |
| `ASC_KEY_ID`, `ASC_ISSUER_ID` | An App Store Connect API key's id and issuer, for notarization. |
| `ASC_KEY_P8_BASE64` | That key's `.p8`, base64-encoded. |
| `SPARKLE_ED_PRIVATE_KEY` | Sparkle's EdDSA private key, as `generate_keys -x` exports it (spec §11 PUB-8). Its public half is `RC_SPARKLE_PUBLIC_KEY` in `project.yml`. |

Every local build stays ad-hoc signed and needs none of them.

The update key is the owner's to make, once, and no agent ever handles it:

1. Run Sparkle's `generate_keys`, from the Sparkle 2.10.1 release's `bin/`
   or from `build/SourcePackages/artifacts/sparkle/Sparkle/bin/` after a
   `make app`. It keeps the private key in your login Keychain, which is its
   backup, and prints the public key.
2. Export the private key to a scratch file and store it as the secret, then
   delete the file:

   ```sh
   generate_keys -x <tmpfile>
   gh secret set SPARKLE_ED_PRIVATE_KEY --env publish --repo kpgalligan/framejob < <tmpfile>
   rm <tmpfile>
   ```
3. Put the printed public key in `project.yml`'s Distribution
   `RC_SPARKLE_PUBLIC_KEY` and commit it. Until then `make dist` fails D31 and
   P20, and the workflow's `published_check.py` refuses to publish.

Losing the private key means installed copies can no longer be updated: keep
the Keychain item.

## Verifying a build

The app is verified by driving the built binary over MCP and comparing what it
renders, not by reading code. Launch your own instance on its own socket, and
only ever stop that one (another session may have one running):

```sh
make app-debug
python3 tools/proof/proof_app.py launch   # prints folder, socket, log, pid
```

The launcher gives the instance a scratch socket (`RC_AGENT_SOCKET`) and a
scratch home folder, launches "Frame Job Debug" unless told `--app release`
(or `RC_PROOF_APP=release`), and refuses a build older than its sources,
naming the file and the `make` target. Point `tools/proof/mcp.py`'s
`mcp.MCP("<folder>/agent.sock")`, or `framejob-mcp` with `RC_AGENT_SOCKET` set
to the same path, at the socket it prints, and stop it by the printed pid.

Before trusting any run, `grep "Frame Job: " <folder>/framejob.log` must print
nothing: that prefix is the startup check that the tool catalog matches the
core's op table. On a Debug build the same mismatch traps instead.

The instance still shares its bundle's settings domain, so never perform a
menu item that persists a setting (the View menu's Snapping, Safe Areas, Hide
Inspector, Timeline Track Height, Preview Quality) from a script.

A Debug or Release build, never Distribution, also has dev-only tools over
MCP: `snapshot_ui` (a capture of the editor, a sheet, Settings, Welcome or the
recorder panel, with a layout dump; launch with `-RCDevCaptureScale 1|2|3` to
draw every capture at that scale whatever screen its window is on, as
`screens.py` does at 2), `perform_menu_item`, `cancel_sheet`,
`select_inspector_tab`, `play_preview` (plays a preview and answers the frames
composed; launch with `-RCDevHideFault YES` to have a clip's hidden copy fail
to be made, so its frame fails instead of showing what an Obscure region hides,
or with `-RCDevBlurFault YES` for a Blur filter's blurred copy; or with
`-RCDevWrittenFilters YES` to let a written filter on to a clip, which no build
does without it, and then `-RCDevFilterCompileHold <s>`, `-RCDevFilterCompileFault
<n>` or `-RCDevFilterFault YES` to hold each filter's compile, to fail its first n,
or to have no texture for one), `graphic_memory` (the graphic rasters' memory budget, and a
simulated memory-pressure event), `loudness_meter` (the live loudness meter's
reading, and its reset), `land_recording` (fixture files landed as a finished
recording through the recorder panel's door or `record_screen`'s, for the
recorder's Enhance the microphone when it lands), `analysis_job` (wants a
media's analysis under a document's stand-in owner and returns at once — or,
with `clips`, every analysis a framing command reads: each clip's played window
plus 1 s each side, in shots, faces and subjects — or waits for every such job
and answers their runs, and always answers `lane_queued`, the requests the
analysis lane has queued since launch; launch with `-RCDevAnalysisHold <s>`
to hold each job, `-RCDevAnalysisCanned YES` to honour canned analyses),
`cache_ledger` (for a project's cache folder, how many publishes of each cache
writer met a save and waited it out, and a gate that holds a named writer's
next publish until a save is inside its `-RCDevSaveHold <s>`),
`transcript_view` (what a window's Transcript tab and its bar show, after
setting the bar's Words from or Language, pressing Read, focusing its view,
selecting words or clicking one; `stop_after` presses the bar's Stop that many
seconds after its answer; `find` opens the tab's find bar and types into it, or
closes it with null, and `find_step` steps to the next or previous match),
`playback_rebuilds` (each preview rebuild of a
window since the last reset, with the milliseconds to its build and to its
landing; launch with `-RCDevRebuildHold <s>` to hold each rebuild's landing),
`open_link` (hands the app a `framejob://graphic?src=…` link as a browser's
click does and answers how it ended, in place of the alert; launch with
`-RCDevGraphicLinkLoopbackHTTP YES` to let it fetch from a listener on
`http://127.0.0.1`),
`demo_prepare`, `demo_run` and `demo_status` (the demo driver for feature
videos: size and front a project's window, run a script of steps that posts
the events a person's hands would to Frame Job's own UI, and read the run's
pointer and key log; a step names its target as the editor lays it out — a
control by identifier, title or label (optionally `in` one inspector section),
a clip, its edge or an action band on the timeline, a time on a track or the
ruler, the playhead, an inspector tab or section, a point or handle on the
canvas in canvas pixels, a media row, a transcript word, a color wheel, its
strip or a curve point, or an item of a button's menu — and a save is answered
ahead for an export or Save Frame; each refuses unless the launch passed `-RCDevDemoDriver YES`; spec
§7.9m)
and `assistant_send` / `assistant_answer` (an assistant turn against a
stand-in server). To look at the chrome without a
running app or a Screen Recording grant, use the offscreen harness in
`tools/proof/harness/`.

**Keys in a proof.** A feature that sends to Claude or AssemblyAI works only
with its key present (spec §11 CJ-3), and the person-facing sentence names
only Settings. A proof supplies a key three ways, and never the owner's own:
`-RCSecretFolder <folder>` points both keys' stores at a disposable folder
(an empty folder is "no key"; the files are `assemblyai-key` and
`anthropic-key`); `RC_ASSEMBLYAI_KEY` and `ANTHROPIC_API_KEY` are read when no
key is stored, so a proof sets them to a dummy such as `proof-key` against a
stand-in server (`tools/proof/assemblyai_fake.py`, `anthropic_fake.py`); and
a keyless run is started under `env -u RC_ASSEMBLYAI_KEY -u
ANTHROPIC_API_KEY`. `-RCAssemblyAIEndpoint` (AssemblyAI) and
`RC_ASSISTANT_BASE_URL` (Anthropic) point at the stand-in, and either one
without `-RCSecretFolder` leaves the stored key unopened.

The root [`CLAUDE.md`](../CLAUDE.md) ("Verifying a build", "Verification",
"Seeing the chrome") has the full rules: what a proof may claim, which build a
recorded run drives, and the dev-only launch defaults.
[`tools/proof/README.md`](../tools/proof/README.md) lists the proofs, says how
to make their test media, and describes the MCP client and the harness. What no
script can confirm is a row in [`docs/manual-checks.md`](manual-checks.md),
which the owner runs before each release.
