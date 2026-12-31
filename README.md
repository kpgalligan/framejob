<p align="center">
  <img src="designs/frame-job/frame-job-icon-1024.png" alt="Frame Job icon" width="128">
</p>

# Frame Job

**Note** Currently zero stars because I haven't told anybody. Was waiting for Apple to sort out a dev account transition so I could publish again, which got resolved 12/22. Now cleaning up docs, etc.

[![Frame Job in 90 seconds: watch on YouTube](https://img.youtube.com/vi/An7KjPoofzI/maxresdefault.jpg)](https://www.youtube.com/watch?v=_xkkMhgNRQU)

A native macOS video editor. Open a movie, arrange it on layered tracks over a
fixed canvas, then trim, cut, grade, caption, animate and export it. Every edit
you make in the window can also be made by an AI agent over MCP, or by the
built-in Assistant, and each one is an ordinary undo step.

Apple Silicon, macOS 26 or later. There is no account to make: every
AI feature runs on your own API key (Anthropic for the Assistant, AssemblyAI
for cloud transcription), and everything else works without one.

## Open a movie and start cutting

**File ▸ Open…** (⌘O) on a `.mov` or `.mp4` — or a drop on the Dock icon, or
**Open Video…** in the Welcome window — creates an *untitled* project sized and
rated to that file, with the file as the first clip on Track 1, ready to cut. A
portrait phone clip opens portrait, and a 29.97 fps file stays 29.97. **Save**
then writes a `.framejob` package, offered next to the source.

## Features

**Projects and media.** Movies, sound and pictures from everything macOS plays,
plus WebM and MKV copied in without re-encoding; missing files relinked;
Consolidate Media copies footage into the package.
→ [Projects and media](https://framejob.boppallewyn.com/projects/start-a-project/)

**Timeline.** One kind of track that holds any clip; a frame-accurate ruler,
filmstrips and waveforms, zoom about the cursor, snapping, markers, an in/out
range, track mute, solo, lock, volume, pan, compressor and limiter, clip names
and colour labels.
→ [The timeline and playback](https://framejob.boppallewyn.com/timeline/tracks/)

**Editing.** Move, nudge, trim, slip, roll, split, lift, ripple delete, close
gap, insert time, insert and overwrite, copy and paste, Paste Attributes, and
nests that group clips into one.
→ [Editing clips](https://framejob.boppallewyn.com/editing/how-edits-work/)

**Canvas and layers.** Move, scale, rotate and crop on the preview; opacity,
blend modes, shadows, filters, chroma key, spotlight and obscure; Remove
Background, which keeps the person (or a photo's subject) and drops the rest
with no green screen, found on your Mac, and Text Behind Subject, a title the person stands in front
of; text, shape, image and background clips; matte tracks that cut the track
behind them.
→ [Canvas, layers, text and shapes](https://framejob.boppallewyn.com/canvas/the-canvas/)

**Film in 3D.** Put any picture clip on a card in 3D and film it with a camera
that tilts, turns, rolls, frames and changes lens around it, the tracks behind
showing around the card, every move an action.
→ [Film in 3D](https://framejob.boppallewyn.com/canvas/film-in-3d/)

**Vertical and framing.** Faces, people and the regions the eye goes to, found
on your Mac and drawn over the preview by View ▸ Show Subjects; Clip ▸ Follow
Subject… frames landscape recordings for a vertical or square canvas, easing
onto the subject, cutting with the shots and filling the edges with a blurred
copy, as ordinary actions in one undo step. File ▸ Make Vertical Version… turns
a whole landscape edit into its 9:16, 4:5 or 1:1 version in a new project, each
full-frame shot following its subject — or, for a wide shot of two to four
people with a microphone each, whoever is talking — and titles and
pictures-in-picture kept as placed.
→ [Vertical and framing](https://framejob.boppallewyn.com/framing/what-is-found/)

**Motion and transitions.** Actions that ease any property to a new state over
a span — Zoom to Region for screencasts — motion presets for entrances, exits
and continuous movement, and thirteen transition styles.
→ [Motion, actions and transitions](https://framejob.boppallewyn.com/motion/actions/)

**Speed.** Constant speed or fit to a length, ⌥-drag rate stretch, keep pitch,
reverse, freeze frame, and speed ramps — **Clip ▸ Speed Ramp…** makes a Ramp
Up, Ramp Down, Speed Dip or Speed Burst in one step.
→ [Speed, reverse and freeze frames](https://framejob.boppallewyn.com/speed/overview/)

**Audio.** Per-clip volume, drawn as a line on each clip that you drag and
⌥-click to add points, fades in four shapes, ducking for a clip's length
or only while its speech plays, voice isolation (Apple's on-device voice model,
which also reduces room echo), sixteen voice effects (pitch, robot, telephone,
radio, echo, reverbs and more), channel selection, EQ with voice presets, hum
removal, noise reduction, a gate for the pauses, a leveler that evens out a
speaker who moves on and off the mic, phrase by phrase, and a de-esser, each
set from the clip's own loudness, compressor, pan, mono and a true-peak limiter, each
of them animated by actions as the volume is; each
clip's loudness and true peak in the inspector; Enhance Voice, which sets a
voice recording up for speech from its own measurements in one step; Match
Audio, which gives clips another clip's loudness and speech tone; and
Normalize to a loudness
target (−16 LUFS at −1 dBTP by default, turning the
limiter on when a clip's peaks need it) or to a peak, which matches clips; a
live loudness meter for the mix as it plays; Synchronize Audio lines up a
camera and a separate recorder by their sound, drift included. Detach Audio
keeps the sound linked to its picture, so J- and L-cuts stay in sync through
every edit, and Attach Audio puts it back.
→ [Audio](https://framejob.boppallewyn.com/audio/how-audio-works/)

**Clean-up tools.** Remove Silences cuts dead air by voice or by level; Remove
Filler Words cuts the ums and uhs on their own timings. Both preview the cuts
and make them as one undo step.
→ [Remove Silences and Remove Filler Words](https://framejob.boppallewyn.com/cleanup/how-cleanup-cuts-work/)

**Captions.** Import and export SubRip or WebVTT; generate captions on this Mac
or with AssemblyAI, as two-line subtitles or word-by-word captions in five
styles. Every caption is an ordinary text clip.
→ [Captions and transcription](https://framejob.boppallewyn.com/captions/how-captions-work/)

**Colour grading.** Light and colour controls, three wheels, curves, eight
built-in looks and your own `.cube` LUTs, adjustment clips with qualifiers,
Show Ungraded, and waveform, parade, vectorscope and histogram scopes.
→ [Colour grading](https://framejob.boppallewyn.com/color/color-tab/)

**HDR and colour management.** iPhone HDR, HDR10, wide gamut and camera log
read as what they are; SDR or HDR (HLG) projects; HLG, HDR10 and SDR-version
deliverables, with Show SDR Version to preview the last.
→ [HDR and colour management](https://framejob.boppallewyn.com/hdr/how-sources-are-read/)

**Motion graphics.** Graphic clips drawn every frame by a small JavaScript
module: 23 built-ins, browsed by category with a live looping preview in the
Graphic dialog: charts, a gauge and timers, screencast keys and window
frames, title, quote and logo cards, and social pop-ups; properties as
inspector controls, your own modules too, each saved to share as a
`.fjgraphic` file with only the fonts and pictures it uses, which Frame Job
opens to import into a project.
→ [Motion graphics](https://framejob.boppallewyn.com/graphics/what-is-a-graphic/)

**Several cameras.** Each camera on a track of its own and a program track cut
from them; **Clip ▸ Switch by Speaker…** cuts that program from the
microphones, showing whoever is talking and the wide while both talk, and
**Clip ▸ Switch Angle ▸** re-picks a shot from another camera in sync, keeping
its span and its dissolves, each in one undo step.
→ [Podcasts and several cameras](https://framejob.boppallewyn.com/multicam/set-up/)

**Screen recording.** A display or a window, with system audio, microphone and
click rings, at 30 or 60 fps, into a new project or at the playhead; a camera,
on its own or beside the screen as a corner talking head; or a
microphone-only voice-over. A screen recording's cursor is recorded separately
and drawn by Frame Job, so you can resize, smooth or hide it after the fact.
**Clip ▸ Auto Zoom…** zooms a recording in at its
clicks and typing and back out after, as ordinary actions you can edit, and
**Clip ▸ Add Shortcut Overlays** shows the shortcuts you pressed as keycaps.
**Clip ▸ Speed Up Typing…** plays the typing faster where nobody speaks.
→ [Screen recording](https://framejob.boppallewyn.com/recording/recorder-panel/)

**Export.** H.264, HEVC (8-bit, 10-bit, with alpha), AV1 in MP4 or WebM
(10-bit, with HDR, from its own encoder built in, at three speeds; Opus sound
in the WebM), VP9 in WebM for every browser (8-bit, or 10-bit with HDR, also
built in, with Opus) and with alpha for transparent web video, ProRes 422 and 4444,
M4A, WAV and AIFF (16- or 24-bit, with stems: a file per track beside the
mix), GIF and animated PNG; loudness targets
reached through a true-peak master limiter on every export, presets, an Export
Queue that runs while you edit, and single frames as stills.
→ [Exporting](https://framejob.boppallewyn.com/export/export-sheet/)

**The Assistant.** A conversation with Claude in the inspector that edits the
open project with the same tools an agent uses, asks before it saves or exports,
and shows what each turn cost.
→ [The Assistant](https://framejob.boppallewyn.com/assistant/set-up/)

**The Transcript.** Everything said on the timeline as text in the inspector,
in paragraphs with timecodes, read on this Mac or from an AssemblyAI
transcript; the spoken word lights up and the text follows it as the video
plays, and a click on a word moves the playhead there. Select words and press
⌫ to cut them out of every track at once; click a long pause and press ⌫ to
shorten it.
→ [The Transcript](https://framejob.boppallewyn.com/captions/transcript-tab/)

**Agents over MCP.** The whole editor as MCP tools — one per edit plus open,
save, render a frame, export and the rest — for Claude Code or any MCP client.
→ [Driving Frame Job from an AI agent](https://framejob.boppallewyn.com/mcp/overview/)

Also: [Settings](https://framejob.boppallewyn.com/reference/settings/),
[Menus](https://framejob.boppallewyn.com/reference/menus/) and [keyboard shortcuts](https://framejob.boppallewyn.com/reference/keyboard-shortcuts/).

## Getting Frame Job

The newest signed and notarized build is always at
<https://github.com/kpgalligan/framejob/releases/latest/download/FrameJob.dmg>.
Open the DMG and drag Frame Job to Applications. An installed copy
updates itself (Frame Job ▸ Check for Updates…, [Updates](https://framejob.boppallewyn.com/getting-started/updates/)).

To build it yourself, see [Developing Frame Job](docs/developing.md).

## Using it with an AI agent

Frame Job serves its editor as MCP tools on a local socket only programs you
run can open. An MCP client reaches it through `framejob-mcp`, a helper inside
the app, which starts Frame Job in the background on the first tool call if it
is not running. **Frame Job ▸ Settings… ▸ MCP ▸ Copy MCP Command** puts the
Claude Code registration line on the clipboard, with your copy's path:

```sh
claude mcp add --scope user framejob -- '/Applications/Frame Job.app/Contents/Helpers/framejob-mcp'
```

[MCP](https://framejob.boppallewyn.com/mcp/overview/) covers other clients and every tool;
[the Assistant](https://framejob.boppallewyn.com/assistant/set-up/) is the same tools inside the window.

## Documentation

- [The documentation site](https://framejob.boppallewyn.com/) — every feature, a page each.
- [The graphics API](docs/graphics-api.md) — writing a graphic module.
- [Manual checks](docs/manual-checks.md) — what only a person at the machine
  can confirm, run before each release.
- [The spec](designs/spec/README.md) — the normative design, one file per
  section.
- [Developing Frame Job](docs/developing.md) — building, testing, the
  architecture and publishing a release.

## Building

Xcode 26, Rust, xcodegen and cmake; then `make app`. Everything else is in
[docs/developing.md](docs/developing.md).

## Languages

The GitHub summary makes this look like a Python project, but Python is basically for tests. The app itself is Swift and Rust.

| Language    |    Code |    Test |
|-------------|--------:|--------:|
| Swift       | 124,592 |  93,293 |
| Rust        |  34,468 |  76,997 |
| Metal       |   1,863 |       — |
| JavaScript  |     755 |   2,670 |
| Python      |     709 | 194,464 |
| C header    |     174 |       6 |
| Shell       |      90 |     150 |
| C           |       — |     141 |
| Objective-C |       — |      37 |
| **Total**   | **162,651** | **367,758** |

Non-blank, non-comment lines: `cloc`'s code column over the tracked files
(`cloc` 2.08, 2026-11-12), each total the sum of its column. Run from the
repository root, these two commands print every row above:

```sh
# code
git ls-files app/Sources app/Bridging app/Resources/Shaders core/src core/include \
  graphic/src mcp-proxy/src agent/Sources agent/Package.swift agent/prices/update.py \
  tools/codecs tools/licenses tools/agent/build_helper.sh \
  ':!tools/licenses/acknowledgements_selftest.py' \
  | cloc --quiet --timeout=0 --list-file=-
# test
git ls-files core/tests graphic/tests mcp-proxy/tests agent/Tests tools/proof \
  tools/agent/agent_test.py tools/licenses/acknowledgements_selftest.py \
  | cloc --quiet --timeout=0 --list-file=-
```

`--timeout=0` keeps the count the same on a busy machine: by default `cloc`
gives each comment filter a second per thousand lines of the file (one at
least), and counts the code of a file that runs over as comment.

Code is the app (`app/Sources`, its bridging headers and Metal shaders), the
three Rust crates' `src` (`graphic/src` holds the graphics engine's
JavaScript library too) and the core's header, the assistant helper's Swift
package (`agent/Sources`, `agent/Package.swift`), and the tools that make
something the app ships (`tools/codecs`, `tools/licenses`,
`tools/agent/build_helper.sh`, `agent/prices/update.py`). Test is the crates'
`tests/`, `agent/Tests` and its runner `tools/agent/agent_test.py`, the
licence generator's self-test, and `tools/proof/` (the proof scripts, probes,
offscreen harness and spikes). The Markdown, JSON, TOML and text that `cloc`
also prints are not rows (the code run's JSON is the price table, which the
helper's sources link to). Left out altogether: `graphic/vendor` (vendored
third-party code), `docs/` (the documentation site included), `designs/`,
`archive/`, `samples/`, and the build's own files (`Makefile`, `project.yml`,
the crates' manifests, `.github/`). Everything else tracked is prose, data or
media.

## License

Frame Job is licensed under the [Apache License, Version 2.0](LICENSE). The
bundled fonts and the voice-activity model carry their own licences, beside
them in `app/Resources/Fonts/` and `app/Resources/Models/`, and the patched
copy of tiny-skia in `graphic/vendor/tiny-skia/` keeps its BSD-3-Clause
licence.
