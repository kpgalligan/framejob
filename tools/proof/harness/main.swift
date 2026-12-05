// tools/proof/harness/main.swift — the offscreen chrome harness.
//
// This is the program CLAUDE.md's "Seeing the chrome" section describes:
// every file in `app/Sources` except the app's own `main.swift` is compiled
// together with THIS file (`build.sh` has the swiftc line), linked against
// `core/target/release/libframejob_core.a`, and the result opens a `.framejob`
// package from disk through `ProjectDocument.read(from:ofType:)`, puts an
// `EditorViewController` in an `NSWindow`, spins the runloop a few turns and
// `cacheDisplay(in:to:)`s the content view into a PNG. That is the same paint
// path the window uses, it needs no Screen Recording grant (`screencapture`
// silently writes a black PNG without one), and it renders either appearance
// on demand. The preview well comes out black — a Metal layer has no drawable
// offscreen — which does not matter, because the chrome is the point.
//
// Selection, the playhead and the S/M/L size are VIEW state and are not in
// the package, so the arguments set them:
//
//   harness <project.framejob|welcome> <out.png> <light|dark>
//           [w] [h] [selectIndex] [playheadSec] [sizeIndex 0-2] [clip|media|document]
//           [candidateSpans] [expandSections] [mediaFilter] [selectAction] [subTab]
//           [seeing]
//
// `selectIndex` picks the clip at that index in START order (-1 for none).
// The PNG is written at the main screen's backing scale (2x on a Retina
// Mac: a 1440x862 window is a 2880x1724 image), 8-bit RGBA.
//
// The last two arguments were added for `tools/proof/phase3_chrome.py`, and
// they are the SAME kind of thing as `selectIndex` and `playheadSec`: view
// state a package cannot carry, so the render has to be told it. Both default
// to "-" (nothing), which is exactly what every earlier caller got, so a
// nine-argument invocation renders the bytes it always did.
//
//   `candidateSpans`   Remove Silences' candidate wash (road map 2 phase 3a):
//                      comma-separated `start-end` pairs in SECONDS, e.g.
//                      "1-2,6-7". The sheet is the only thing that sets
//                      `TimelineView.candidateSpans` in the app and a sheet
//                      cannot be put up offscreen, so without this the wash
//                      could not be photographed at all.
//   `expandSections`   comma-separated `InspectorSection` ids to open, e.g.
//                      "video.obscure". A section's collapsed state is a
//                      `UserDefaults` key this file already pins (it CLEARS
//                      them, so `defaultExpanded` decides), and a section
//                      built `defaultExpanded: false` therefore shows nothing
//                      but its header — its rows cannot be seen at all. Each
//                      id here pins its key to "not collapsed".
//   `mediaFilter`      the Media tab's find band (road map 2 phase 8c):
//                      `search|order|unusedOnly`, e.g. "beta|1|0" or
//                      "|3|1". `search` is the text (empty = leave the field
//                      alone), `order` is `MediaListFilter.Order`'s raw value
//                      0–3 (empty = leave), `unusedOnly` is "1" to turn the
//                      switch on. Added for `tools/proof/phase8_chrome.py`
//                      and APPENDED, so every earlier caller's positions hold.
//
//                      It is here for `candidateSpans`' reason exactly: the
//                      band's state is view state no package carries, and the
//                      only thing that writes it in the app is a person typing
//                      into a field and clicking two controls, neither of which
//                      an offscreen render can do. Without it the NARROWED
//                      pane — a filtered list, "2 of 6 items", the "No media
//                      matches" line — cannot be photographed at all, and the
//                      narrowed pane is the whole of what phase 8c added.
//   `selectAction`     the selected action (road map 9, spec §11 CI-1): an
//                      index into `ActionBands.ordered` of the selected clip,
//                      or "-" for none, applied through `document.selectAction`
//                      before the editor exists and again after the late
//                      playhead (#198). Absent leaves whatever the playhead's
//                      entry selected. APPENDED, for `clip_inspector_proof.py`;
//                      compiled out of a `-D HARNESS_REFERENCE_BUILD` harness.
//   `subTab`           the Clip tab's sub-tab (road map 9 §3, spec §11 CI-5):
//                      text|shape|picture|sound|clip, or "-"/absent for the
//                      selection kind's default (its first tab). Applied after
//                      the tab switch through `selectClipSubTab`, the strip's
//                      own path, then four runloop turns. APPENDED, for
//                      `tools/proof/clip_inspector2_proof.py`; compiled out
//                      of a `-D HARNESS_REFERENCE_BUILD` harness.
//   `seeing`           grading GR3 and grading-2 G2-1 (spec §11 GR-4, GR-5,
//                      GR-10): comma-separated `scopes` (View ▸ Scopes on),
//                      `ungraded` (View ▸ Show Ungraded on), `ramp` (every
//                      slot shows a fixed trace of its kind: a 256 × 360 grey
//                      ramp's waveform, parade and histogram, and a
//                      vectorscope of lines from neutral to the six targets,
//                      at each zoom, stopping at the plot's edge),
//                      `top=<kind>` / `bottom=<kind>` (a slot's pick,
//                      through the panel's own `pick`) and `topzoom=<1|2|4>`
//                      / `bottomzoom=<1|2|4>` (a slot's vectorscope zoom,
//                      through the panel's own `zoom`, grading-4 T4-1),
//                      `loudness` (View ▸ Loudness Meter on, road map
//                      "audio" AP7; stdout gets `seeing loudness X Y W H`,
//                      the column's rect) and `loudnessfixed` (the column
//                      shows a fixed reading: M −18.4, S −16.9, I −17.3,
//                      TP −0.6, measuring), or
//                      "-"/absent for none. The toggles go through the editor's own
//                      commands; the panel's tap is then detached, so no live
//                      frame can replace the fixed traces and the capture is
//                      deterministic. With `scopes`, stdout gets `seeing
//                      panel X Y W H`, one `seeing slot <top|bottom> <kind> X
//                      Y W H` per visible slot (its body's rect: for a
//                      vectorscope, the square) and, when a waveform slot
//                      shows, `seeing trace X Y W H` (the first one's body),
//                      and one `seeing cells <top|bottom> X Y W H` per
//                      visible vectorscope slot (its zoom cells' rect),
//                      each in points, top-left origin. APPENDED, for
//                      `tools/proof/seeing_proof.py` and `scopes_proof.py`;
//                      compiled out of a `-D HARNESS_REFERENCE_BUILD`
//                      harness.
//
//                      **It drives the app's own controls and sets nothing
//                      itself**: `MediaPane.filter` is private and stays that
//                      way, so this walks the pane for the three views
//                      `MediaListFilter.controls` built and calls what AppKit
//                      would have called — `controlTextDidChange(_:)` on the
//                      search field after its `stringValue` is set,
//                      `itemPicked:` on the popup (the selector its own menu
//                      items carry; a popped-up `NSMenu` cannot be chosen from
//                      offscreen), and `mouseDown(with:)` on the checkbox. So
//                      what the render shows went through `apply` and
//                      `arrange()` the way a keystroke does. The field is NOT
//                      made first responder: a caret blinks, and a blinking
//                      caret would make the settle capture below a race.
//
// TWO MORE MODES, which render nothing:
//
//   harness settings <out.png> <light|dark>
//
// renders the Settings window (road map 6 §5d) the way `welcome` renders the
// no-document window: a WINDOW, so `cacheDisplay` can have it — a sheet
// cannot be put up offscreen at all, which is why the Generate Captions card
// is photographed as a window's content by the `transcribe` mode below and
// never as a sheet.
//
// **It builds its own controller with a `MemoryStore` and never touches
// `SettingsWindowController.shared` or `AssemblyAIConfiguration.store()`**,
// and that is a rule and not a convenience. `pinDefaults` REPLACES the
// argument domain a few lines below (`setVolatileDomain`), which wipes
// `-RCSecretFolder` and `-RCAssemblyAIEndpoint` — so after it `store()` is
// the person's REAL `FileStore` on `~/Library/Application Support/Frame Job/`,
// and the Save and Remove buttons in this window are exactly the code that
// would write and delete that file. The controller is also handed an EMPTY
// environment, so `RC_ASSEMBLYAI_KEY` in the shell that launched the harness
// cannot change what the window says: the photograph is of a Mac with no key
// set, whatever the machine taking it has. The same wipe takes
// `-RCSpendFolder`, so `AssistantSpend.folder()` would be the person's
// spend folder and `show()` would read their ledger into the picture (road
// map 13 P4, spec §11 P-5): the controller is handed a spend folder that
// does not exist, so the Assistant pane's month line is an empty month,
// answered synchronously — the two processes' renders stay byte-identical.
//
//   harness transcribe <project.framejob> <out.png> <light|dark> <style> [replace 0|1] [looks]
//
// renders the Generate Captions card (road map 8 §5e, W4b) over a package,
// hosted as a WINDOW's content view controller for `settings`' reason. It is
// built with a `MemoryStore`, an EMPTY environment, one synthetic installed
// language and `MemoryDefaults` — values in memory, no suite on disk — so it
// reads nothing on the machine and leaves no `~/Library/Preferences` plist
// behind (the class says why a removed suite still does). `<style>` is a
// `CaptionStyle` raw value, chosen the way AppKit chooses it — the row
// selected, then `styleChanged:` — and `replace` is the checkbox, set and
// then `controlChanged:`. `looks` (issue batch B86, spec §11 W-15) is letters
// of `sfd` — Slide, Fill, Dim — each box set on and `lookChanged:` sent with
// it, as a click does, after the style is chosen; absent or "" ticks none.
// The preview is drawn off-Metal, so unlike the
// editor's preview well it is not black here. `MemoryDefaults` is what the
// popup and the boxes read and write; `FrameJobCaptionStyle`'s pin below, and
// the three look keys' beside it, are defensive.
//
//   harness cues <words.json> <out.json>
//
// reads a word list and writes the cues `CaptionCues.build` makes of it. The
// app reaches `CaptionCues.build` through `CaptionPages` (the Subtitles style)
// once a transcription has produced words — `SpeechTranscriber`, which asks
// for no grant (spec §11 W-8), or the cloud engine — and `transcribe` reaches
// it over MCP. But a transcription hands the builder the words it heard, and
// this mode is the one place that hands it an ARBITRARY word list, which is
// why the four cue rules — at most two lines, at most 42 characters a line, at
// most six seconds a cue, at least a frame of gap between cues — are tested
// here, each at its boundary. The arithmetic has no `Speech` in it at all —
// words with times in, cues out.
//
// It is a MODE and not a fifth render argument because it shares nothing with
// a render: no window, no pinned defaults, no fonts, no appearance. It is
// answered before any of that is set up, the way `welcome` is answered before
// a package is opened, and every render argument below keeps the position it
// had — `phase2_chrome.py`, `phase3_chrome.py`, `phase4_chrome.py` and
// `phase5_chrome.py` all depend on that order, so this file grows by addition
// and never by rearrangement.
//
//   harness meter <request.json> <out.json>
//
// measures buffers of samples through the level meter's MODEL (road map 2
// phase 5b: `LevelMeterSink`, `LevelMeterReading`, `LevelMeterEnvelope`,
// `LevelMeter`) and writes what the model published. It is here for the cue
// mode's reason, one step further on: nothing in the app reaches the meter
// without a PLAYING transport — `Playback` installs the sinks on a metering
// composition build and reads them off a 30 Hz timer — and an offscreen
// process has no player, no output device and no window, so over MCP and in
// every chrome render the meter is silent by construction. The measurement
// itself is arithmetic over plain float buffers with no AVFoundation in it at
// all (`LevelMeter.swift`'s header says why the model was separated from the
// view for exactly this), so the way to test it is to hand it buffers, and
// this is the one place from which that can be done.
//
// **Phase 5 first tried to reach it WITHOUT touching this file**, by compiling
// `app/Sources/LevelMeter.swift` on its own against a two-type stand-in — and
// that is worth recording, because it worked until wave 6 moved
// `LevelMeterEnvelope`'s search into `MediaPeaks.envelope` so the app would
// have one spelling of the plan's mix rule instead of two. `MediaPeaks` needs
// `ProjectSnapshot`, `ReelTime` and `MediaImporter`, and a stand-in for THAT
// would be a proof measuring its own arithmetic rather than the app's. So the
// mode is here, where every type is the real one.
//
// `request.json` is
//
//   {"at": 300000, "then_stop": "same"|"other"|null,
//    "tracks": [{"id": 1, "samples": "tone.f32", "channels": 2, "frames": 4096,
//                "ramps": [{"start": 0, "duration": 600000,
//                           "from": 0.0, "to": 1.0}]}]}
//
// and `samples` names a raw little-endian float32 file holding `channels ×
// frames` samples, PLANAR — channel 0's frames, then channel 1's — which is
// the shape `AudioTap` hands `LevelMeterSink.measure` off the composition
// track's buffer list. The signal is a FILE rather than numbers in the JSON
// because the caller must author it: a tone this program synthesized would be
// a fixture nobody could check, and the phase's claim is that a −20 dBFS tone
// SOMEBODY ELSE wrote reads as −20 dBFS here. `ramps` is the plan's envelope
// over that track (absent or null = the plan gave none = unity, `audio.rs`'s
// meaning of an unmodified track) and `at` is the playhead tick it is read at.
//
// A track may carry `"store": {"peak_left": …, "peak_right": …, "rms_left": …,
// "rms_right": …}` INSTEAD of `samples`, and then those four magnitudes go
// straight into `LevelMeterSink.store` with nothing measured. It is there for
// the one reading a buffer cannot produce — an RMS above a peak, which is what
// the two relaxed words being written and read separately can hand a reader —
// and the struct's own doc says why a check over a measured buffer cannot
// stand in for it.
//
// The output carries, per track, the sink's own `raw` reading, the `gain` the
// envelope is applying at `at`, and the `scaled` product; then `published`,
// which is read back off `LevelMeter.shared` AFTER the total has been
// published into it, so it is the model's answer and not a local variable's.
// Each reading is reported as linear magnitude AND in dBFS, the model's own
// accessors, because the phase's tolerance is stated in dB.
//
// The fold from per-track readings to the total is CALLED, not quoted:
// `LevelMeterTrack.mix`, which is what `Playback.meterReading()` answers
// (`meterReading` itself cannot be called here — it reads `built`, the
// AVFoundation composition, which needs a player). Since #65 the fold counts a
// track only while one of its sounding spans holds `at`; a request's track
// may give `sounding` as `[[start, end], …]` (ticks, half-open), and one that
// does not sounds everywhere, so `phase5_chrome.py`'s requests keep their
// numbers. Each row reports `sounding`, and its `gain`/`raw`/`scaled` beside.
//
// **The mode compiles out under `-D HARNESS_REFERENCE_BUILD`**, and that flag
// exists for one caller: `phase5_chrome.py` builds a SECOND harness out of an
// older `app/Sources` — the tree from before the level meter existed — and
// compares the two renders, which is the only way to say "this is what the
// phase added to the chrome, and this is all of it". That older tree has none
// of the meter's types in it. With the flag, every other line of this file,
// the whole render path included, is the same source compiled twice, so a
// byte comparison between the two binaries is a comparison of the APP and
// never of two instruments.
//
// **The flag is GENERAL, and its name says so on purpose.** It was
// `HARNESS_WITHOUT_METER` for the length of phase 5 and that was the wrong
// name: the next phase to add a mode naming a type an older tree lacks would
// either have to guard it with a flag about the level meter or invent a
// second one, and a reference build passing only the flags it happens to know
// would stop compiling the day it did not. So there is ONE flag, meaning "this
// is a reference build against an older `app/Sources`; compile out every mode
// that names a type newer than the tree" — put every future non-render mode
// inside the same `#if !HARNESS_REFERENCE_BUILD` rather than pinning that
// tree's copy of this file, which would let the instrument drift a phase at a
// time. A reference compile failure is scored by its proof script, so a new
// mode must use this guard whenever it names types absent from older trees.
//
// `words.json` is `{"fps": [30, 1], "words": [{"text": "…", "start": 0,
// "end": 300000, "speaker": null}, …]}`, in TICKS rather than seconds — with
// `speaker` OPTIONAL, read when it is there and nil when it is not, which is
// road map 6 §5f's fifth rule and is why a fixture written before it exists
// still produces byte-identical cues. Ticks because the rules are
// measured in ticks and a frame at 30 fps is 20 000 of them and 0.0333… of a
// second: a fixture written in seconds could not say "exactly one frame"
// exactly. `fps` defaults to 30/1 and is what the gap is one frame OF. The
// output is `{"fps", "frame", "cues"}`, and each cue carries its `start`,
// `end`, `text` and `tag` plus `snapped_start` and `snapped_end` — those two
// times put on the frame grid by the same `ReelTime.snapToFrame` that
// `CaptionLayout.place` will call on them next, since the gap rule's whole
// point is that it is still there after the snap.
//
// Determinism: the app persists its pane sizes, the inspector's collapsed
// state, the track height, snapping and the Document tab's one checkbox in
// `UserDefaults`, and a bare binary shares the "harness" defaults domain
// with anything else called harness. So every key the CHROME reads — and
// AppKit's scroller-style switch — is pinned in the volatile ARGUMENT
// domain before the first view loads: that domain is searched first, and
// nothing the run writes back (`splitViewDidResizeSubviews` stores the pane
// sizes) can change the next run's answer. Two renders of one package are
// byte-identical; `tools/proof/phase2_chrome.py` checks that first. The
// keys the app reads and the chrome does NOT draw (`FrameJobCompositorTiming`,
// `RCFFmpegImport`, `RCFFmpegPath`) are left alone — with the exception
// `pinDefaults` argues one key at a time: a key nothing draws is pinned anyway
// when ORDINARY USE of the app writes it, since the render would then start
// moving with whatever the developer last did the day some chrome grew a
// readout of it. `FrameJobExportChoice` (phase 7) and phase 8's two are those.
import AppKit
import CoreText

/// Offscreen render of the editor chrome. Screen capture needs a TCC grant this
/// process does not have, so the views are asked to draw themselves instead:
/// `cacheDisplay(in:to:)` is the same paint path the window uses, minus the
/// compositor's Metal layer (which has no drawable offscreen and comes out
/// empty — the chrome is what this is for).
enum Harness {
    static func registerFonts(_ directory: URL) {
        guard let names = try? FileManager.default.contentsOfDirectory(atPath: directory.path)
        else { return }
        for name in names where name.hasSuffix(".ttf") || name.hasSuffix(".otf") {
            CTFontManagerRegisterFontsForURL(
                directory.appendingPathComponent(name) as CFURL, .process, nil)
        }
    }

    /// The editor's persisted view state, pinned so a render never depends on
    /// what an earlier run (or another program sharing the defaults domain)
    /// left behind. The keys are `EditorViewController`'s, `InspectorPane`'s
    /// and `DocumentPane`'s; the values are the app's own defaults.
    static func pinDefaults(sizeIndex: Int, expand: [String]) {
        var pinned: [String: Any] = [
            "FrameJobInspectorWidth": 304.0,       // DS.panelWidth
            "FrameJobTimelineHeight": 300.0,       // EditorViewController.defaultTimelineHeight
            "FrameJobInspectorCollapsed": false,
            "FrameJobTimelineTrackHeight": sizeIndex,
            "FrameJobSnappingEnabled": true,
            "FrameJobSafeGuidesVisible": false,
            // The Document tab's "Resize clips proportionally" checkbox is
            // drawn from this key at paint time (`DocumentPane.rescaleClipsKey`),
            // so a `document` render moved with the machine's stored value
            // until it was pinned. `false` is `bool(forKey:)` of an absent key.
            "FrameJobInspectorRescaleClips": false,
            // The export sheet's remembered choice (`ExportChoice`, phase 7).
            // "" is what `string(forKey:)` of an absent key reads as here —
            // the store treats an empty string as "nothing remembered" — so
            // pinning it is pinning the first-run card.
            //
            // **Nothing the harness photographs reads this key today**, and
            // that is worth saying rather than leaving to be rediscovered: the
            // harness renders the EDITOR's content view, a sheet is not in it,
            // and a sheet cannot be put up offscreen at all (which is why
            // phase 3's Remove Silences candidates arrive as an ARGUMENT). It
            // is pinned anyway because this key is unlike every other one
            // here — it is written by ORDINARY USE of the app on the machine
            // that runs the proofs, once per export, so the day any chrome
            // grows a "last export" affordance the renders would start moving
            // with whatever the developer last exported, and the symptom of
            // that (identical, stable, DIFFERENT output across processes) is
            // the one phase 4 spent a gate learning to read.
            "FrameJobExportChoice": "",
            // View ▸ Preview Quality (`PreviewQuality.defaultsKey`, phase 8a).
            // 0 is Full, which is what `integer(forKey:)` of an absent key
            // reads as and what `PreviewQuality.stored()` answers for one.
            // NOTHING the harness photographs reads it — it scales the
            // PLAYER's video composition, and the preview well is black
            // offscreen because a Metal layer has no drawable there — so this
            // is pinned for the `FrameJobExportChoice` reason above it rather
            // than for a render: it is written by ORDINARY USE of the app on
            // the machine that runs the proofs, so the day the chrome grows a
            // readout of the current quality (a toolbar badge, say) the renders
            // would start moving with whatever the developer last chose.
            "FrameJobPreviewQuality": 0,
            // The preview window's saved frame (phase 8b). AppKit spells the
            // key `"NSWindow Frame " + setFrameAutosaveName`'s name — measured,
            // not assumed — and "" is what an unsaved frame reads as, which is
            // the first-run window: `setFrameUsingName` answers false and the
            // panel centres itself. Pinned on the same terms as the two above:
            // the harness renders the EDITOR's content view and never makes a
            // preview window at all, but ordinary use of the app writes this
            // key on every move and resize of one.
            "NSWindow Frame FrameJobPreviewWindow": "",
            // The recorder panel's ten remembered choices (road map 3, R1c:
            // `RecorderPanelController.<key>` — spelled as LITERALS here, because this
            // file must also compile against a tree from before the recorder existed
            // under `-D HARNESS_REFERENCE_BUILD`, the phase-5 cross-build), pinned to their first-run
            // values — the display 0 (the main one), no microphone, system
            // audio ON (the one of the ten whose absent-key reading is not
            // the default, which the panel tests by name), clicks off, 60,
            // nominal, Frame Job's windows left out, no camera (the default
            // camera, camera-recording CR1c), Best (its format, CR2a), no
            // camera beside the screen (CR3c). NOTHING the harness photographs reads them: the panel
            // is a floating `NSPanel` and never in the editor's content
            // view. Pinned on `FrameJobExportChoice`'s terms — written by
            // ORDINARY USE of the app on the machine that runs the proofs,
            // every time a person changes a row — so that the day a chrome
            // grows a readout of the recorder's state the renders cannot
            // start moving with whatever the developer last recorded. The
            // panel keeps NO frame autosave name, so there is no
            // "NSWindow Frame …" key to pin for it.
            "FrameJobRecordingDisplay": 0,
            "FrameJobRecordingMicrophone": "",
            "FrameJobRecordingSystemAudio": true,
            "FrameJobRecordingShowClicks": false,
            "FrameJobRecordingRate": 60,
            "FrameJobRecordingSize": "nominal",
            "FrameJobRecordingIncludeFrameJobWindows": false,
            "FrameJobRecordingCamera": "",
            "FrameJobRecordingCameraFormat": "",
            "FrameJobRecordingCameraBeside": false,
            "FrameJobRecordingEnhanceMicrophone": false,
            "FrameJobRecordingKeys": false,
            "FrameJobRecordingCursor": "",
            // The "When it lands:" boxes (road map creator-jobs CU10, spec §11 CU-102 (a)), at
            // their absent-key readings: on, on, off.
            "FrameJobRecordingAutoZoom": true,
            "FrameJobRecordingShortcutOverlays": true,
            "FrameJobRecordingSpeedUpTyping": false,
            // Zoom in on clicks' amount (spec §11 CU-140 (c)), at its absent-key reading: 200%.
            "FrameJobRecordingAutoZoomZoom": 2.0,
            // The camera's Layout and Remove-background box (road map creator-jobs CO8, spec §11
            // CO-82), at their absent-key readings: Corner, off.
            "FrameJobRecordingCameraLayout": "corner_square",
            "FrameJobRecordingCameraCutout": false,
            // The two keys road map 6's chrome reads (`TranscriptionEngine.defaultsKey`
            // and `AssemblyAIConfiguration.regionKey` — spelled as LITERALS
            // here for the recorder keys' reason above, the phase-5
            // cross-build), pinned to their first-run values: the on-device
            // engine, the United States region. The Generate Captions card
            // reads both in the `transcribe` mode, and the Settings window's
            // region popup is drawn straight from the second of them, and
            // both are written by ORDINARY USE of the app on the machine
            // that runs the proofs — every time a person changes an engine
            // or a region — which is `FrameJobExportChoice`'s rule exactly.
            "FrameJobCaptionEngine": "apple",
            "FrameJobAssemblyAIRegion": "us",
            // The Generate Captions card's remembered style
            // (`CaptionStyle.defaultsKey`, road map 8's W4b), kept under
            // `pinDefaults`' own rule — a key ordinary use writes, every time
            // a person picks a style — and DEFENSIVE: no render reads it, since
            // `transcribe` hands the card `MemoryDefaults` and no other mode
            // builds the card.
            "FrameJobCaptionStyle": "subtitles",
            // The card's three remembered looks (`CaptionLooks.slideKey`,
            // `.fillKey`, `.dimKey`, spec §11 W-15), on the same terms and as
            // defensive — and spelled as LITERALS, never through
            // `CaptionLooks`: this function is outside the
            // `HARNESS_REFERENCE_BUILD` guard and compiles against old
            // `app/Sources` in the reference builds. `false` is
            // `bool(forKey:)` of an absent key.
            "FrameJobCaptionSlide": false,
            "FrameJobCaptionFill": false,
            "FrameJobCaptionDim": false,
            // Settings' Assistant pane's model field (`AssistantConfiguration.modelKey`,
            // road map 12 A2), a literal for the recorder keys' reason: written
            // by ordinary use whenever a person chooses a model, and drawn by
            // the `settings` mode. Blank is AI-11's default.
            "FrameJobAssistantModel": "",
            // The same pane's chat settings (`AssistantChatSettings`'s three
            // keys, spec §11 AI-20), literals for the same reason: written by
            // ordinary use whenever a person changes them, and drawn by the
            // `settings` mode. These are the defaults.
            "FrameJobAssistantAutoCompact": true,
            "FrameJobAssistantAutoCompactTokens": 300_000,
            "FrameJobAssistantClearToolResults": false,
            // Settings' Playback pane (`BackgroundRenderSettings`' two keys,
            // spec §11 G-38), literals for the same reason: written by ordinary
            // use whenever a person changes them, and drawn by the `settings`
            // mode. These are the defaults.
            "FrameJobBackgroundRender": true,
            "FrameJobBackgroundRenderDelay": 5,
            // Settings ▸ Contributions' toggle (`TipsSettings.enabledKey`, spec §11
            // TIP-6), a literal for the recorder keys' reason. Pinned OFF, the
            // one pin here that is not the first-run value, and deliberately
            // (TIP-7): on, the editor's toolbar ends Export… then a Contribute
            // button, and older chrome proofs read Export… at fixed points of
            // this harness's renders (`sharp_chrome.py`'s `EXPORT_RIGHT`,
            // `phase7_chrome.py`'s accent patch). Off is a state a person
            // reaches in Settings, so the renders are still the app's. The
            // button's own proof is `tips_proof.py`, and the `settings` mode
            // draws the Contributions pane with its box unticked.
            "FrameJobTips": false,
            // Normalize's chosen mode and loudness target (`NormalizeChoice`'s
            // two keys, spec §11 AU-15), literals for the same reason: written
            // by ordinary use whenever a person changes the Volume section's
            // Mode popup or Target field, and drawn by that section and the
            // Loudness Meter's target line. These are the defaults.
            "FrameJobNormalizeMode": "loudness",
            "FrameJobNormalizeTargetLUFS": -16.0,
            // AppKit picks legacy (16 pt, always visible) or overlay scrollers
            // by whether a MOUSE is attached, and the inspector pane is 16 pt
            // narrower under the legacy kind, which moves its header's right
            // end. Pinned to the legacy kind so the same package renders the
            // same bytes on a laptop alone as on a desk. Measured: this key is
            // honoured from the argument domain — `WhenScrolling` changes the
            // render, `Always` and `Automatic`-with-a-mouse are identical.
            "AppleShowScrollBars": "Always",
        ]
        // `InspectorSection` stores COLLAPSED, so `false` is "open". The loop
        // below drops every such key from the persistent domain and the
        // argument domain is searched first, so these decide.
        for id in expand where !id.isEmpty {
            pinned[InspectorSection.collapsedKeyPrefix + id] = false
        }
        // A tree from before rename R1 (spec §11 NM-6), painted by the meter
        // and welcome comparisons, reads each pin under its old name.
        for (key, value) in pinned where key.contains("FrameJob") {
            pinned[key.replacingOccurrences(of: "FrameJob", with: "Reelcut")] = value
        }
        UserDefaults.standard.setVolatileDomain(pinned, forName: UserDefaults.argumentDomain)
        // A section's collapsed state is stored per section id; any such key
        // left in the persistent domain would re-collapse one section on one
        // machine. Drop them so `defaultExpanded` applies everywhere.
        let defaults = UserDefaults.standard
        for key in defaults.dictionaryRepresentation().keys
        where key.hasPrefix("FrameJobInspectorSection.")
            || key.hasPrefix("ReelcutInspectorSection.") {
            defaults.removeObject(forKey: key)
        }
    }

    /// Every descendant of `view` of one type, in front-to-back subview
    /// order. The Media tab's find band holds exactly one of each of the
    /// three types `applyMediaFilter` looks for, and it asserts that.
    static func descendants<T: NSView>(_ type: T.Type, in view: NSView) -> [T] {
        var found: [T] = []
        for subview in view.subviews {
            if let hit = subview as? T { found.append(hit) }
            found.append(contentsOf: descendants(type, in: subview))
        }
        return found
    }

    /// The Media tab's find band, driven through the app's own controls —
    /// see the header for why this exists and why it does not touch
    /// `MediaPane.filter`.
    ///
    /// A part that names nothing leaves that control alone, so "beta||" and
    /// "beta" are the same request. A control this cannot find is a WARNING
    /// on stderr rather than a silent no-op: a render that quietly ignored
    /// the argument would come back as the resting band, which is exactly the
    /// picture the caller is comparing against.
    static func applyMediaFilter(_ spec: String, in controller: EditorViewController) {
        // `MediaSearchField`, `OptionPopupControl` and `OptionCheckboxControl` are
        // phase 8's, so this mode compiles out under -D HARNESS_REFERENCE_BUILD
        // (the cross-build convention above): a reference tree from before
        // the find band existed must still compile THIS instrument, or the
        // phase-5 comparison silently falls back to two builds of it.
        #if !HARNESS_REFERENCE_BUILD
        let parts = spec.split(separator: "|", omittingEmptySubsequences: false).map(String.init)
        let search = parts.count > 0 ? parts[0] : ""
        let order = parts.count > 1 ? Int(parts[1]) : nil
        let unused = parts.count > 2 && parts[2] == "1"
        guard let pane = descendants(MediaPane.self, in: controller.view).first else {
            warn("mediaFilter: the Media tab is not showing a MediaPane")
            return
        }
        if !search.isEmpty {
            guard let field = descendants(MediaSearchField.self, in: pane).first else {
                warn("mediaFilter: no MediaSearchField in the pane")
                return
            }
            field.stringValue = search
            // What AppKit calls when the field editor changes, and the only
            // thing `MediaSearchField` does with it.
            field.controlTextDidChange(
                Notification(name: NSControl.textDidChangeNotification, object: field))
        }
        if let order = order {
            // The pane holds more than the find band's popup (grading-3's
            // Camera Log section has one too), so the sort is the popup
            // carrying `MediaListFilter.controls`'s own tooltip.
            let popups = descendants(OptionPopupControl.self, in: pane)
                .filter { $0.toolTip?.hasPrefix("Import Order is the order") == true }
            guard popups.count == 1 else {
                warn("mediaFilter: expected one sort OptionPopupControl, found \(popups.count)")
                return
            }
            let item = NSMenuItem(title: "", action: nil, keyEquivalent: "")
            item.tag = order
            let picked = NSSelectorFromString("itemPicked:")
            guard popups[0].responds(to: picked) else {
                warn("mediaFilter: OptionPopupControl no longer answers itemPicked:")
                return
            }
            popups[0].perform(picked, with: item)
        }
        if unused {
            let boxes = descendants(OptionCheckboxControl.self, in: pane)
            guard boxes.count == 1 else {
                warn("mediaFilter: expected one OptionCheckboxControl, found \(boxes.count)")
                return
            }
            guard let event = NSEvent.mouseEvent(
                with: .leftMouseDown, location: .zero, modifierFlags: [],
                timestamp: 0, windowNumber: controller.view.window?.windowNumber ?? 0,
                context: nil, eventNumber: 0, clickCount: 1, pressure: 1)
            else {
                warn("mediaFilter: could not synthesize a mouse event")
                return
            }
            boxes[0].mouseDown(with: event)
        }
        #else
        warn("mediaFilter: this harness was built -D HARNESS_REFERENCE_BUILD, which compiles the mode out")
        #endif
    }

    static func warn(_ message: String) {
        FileHandle.standardError.write("warning: \(message)\n".data(using: .utf8)!)
    }

    /// A comma-separated argument. "-" and "" both mean nothing, so an
    /// omitted argument and an explicit "no" are the same thing — every
    /// other argument here reads that way too.
    static func list(_ text: String) -> [String] {
        guard text != "-", !text.isEmpty else { return [] }
        return text.split(separator: ",").map { String($0) }
    }

    /// `list`'s entries as `start-end` pairs in SECONDS. A pair that is not
    /// two numbers is DROPPED rather than clamped: the caller is a proof
    /// script, and a silently mis-parsed span would show up as a missing
    /// wash, which is a failing check rather than a passing lie.
    static func spans(_ text: String) -> [SilenceDetector.Span] {
        list(text).compactMap { pair in
            let parts = pair.split(separator: "-")
            guard parts.count == 2, let from = Double(parts[0]), let to = Double(parts[1])
            else { return nil }
            return SilenceDetector.Span(
                start: Ticks(from * 600_000), end: Ticks(to * 600_000))
        }
    }

    /// The cue builder, run over a word list from a file — the second mode of
    /// the header, and the one place `CaptionCues.build` is handed an
    /// arbitrary word list rather than the words a transcription produced.
    ///
    /// Everything here is a translation: JSON into `CaptionCues.Word`s, the
    /// cues back into JSON. Nothing is computed that the app does not compute,
    /// which is the point — a proof that re-implemented the rules in order to
    /// check them would be checking itself. The one addition is the pair of
    /// snapped times, and even those are `ReelTime.snapToFrame`'s over
    /// `CaptionLayout.place`'s own `max(0, start)`: they are the first thing
    /// the placement does to a cue, before it has had any say of its own about
    /// one shorter than a frame or one that overlaps its successor.
    static func cues(from input: URL, to output: URL) throws {
        struct Request: Decodable {
            struct Word: Decodable {
                let text: String
                let start: Ticks
                let end: Ticks
                /// Road map 6 §5f's fifth rule. Absent in every fixture
                /// written before it existed, which is the point: with every
                /// speaker nil the output is byte-identical to what it was.
                let speaker: String?
            }
            /// `[num, den]`, the model's own spelling of a rate (§5.2).
            let fps: [Int]?
            let words: [Word]
        }
        let request = try JSONDecoder().decode(Request.self, from: Data(contentsOf: input))
        let rate = request.fps ?? [30, 1]
        let fps = Fps(num: rate.first ?? 30, den: rate.count > 1 ? rate[1] : 1)
        // `max(_, 1)` is `CaptionLayout.place`'s own guard against a
        // degenerate rate, and the builder is handed the same number the
        // placement will use.
        let frame = max(fps.frameDuration, 1)
        // `speaker:` is inside the guard because `phase5_chrome.py` and
        // `recording_probe.py` compile THIS file against OLDER trees under
        // `-D HARNESS_REFERENCE_BUILD`, and `CaptionCues.Word` had no such
        // argument before road map 6's C1. The three-argument call below is
        // what those builds take.
        #if !HARNESS_REFERENCE_BUILD
        let built = CaptionCues.build(
            from: request.words.map {
                CaptionCues.Word(
                    text: $0.text, start: $0.start, end: $0.end, speaker: $0.speaker)
            }, frame: frame)
        #else
        let built = CaptionCues.build(
            from: request.words.map {
                CaptionCues.Word(text: $0.text, start: $0.start, end: $0.end)
            }, frame: frame)
        #endif
        let rows = built.map { cue -> [String: Any] in
            [
                "start": cue.start,
                "end": cue.end,
                "snapped_start": ReelTime.snapToFrame(max(0, cue.start), fps: fps),
                "snapped_end": ReelTime.snapToFrame(cue.end, fps: fps),
                "text": cue.text,
                "tag": cue.tag,
            ]
        }
        let json: [String: Any] = ["fps": [fps.num, fps.den], "frame": frame, "cues": rows]
        try JSONSerialization
            .data(withJSONObject: json, options: [.prettyPrinted, .sortedKeys])
            .write(to: output)
    }

    #if !HARNESS_REFERENCE_BUILD
    /// The level meter's model, run over buffers from a file — the third mode
    /// of the header, and the only way `LevelMeterSink` can be reached without
    /// a playing transport.
    ///
    /// Like the cue mode, everything here is a translation: a planar float
    /// file into the pointers `AudioTap` hands the sink, and the readings back
    /// into JSON. The one thing that is not a translation is the fold, and it
    /// is `LevelMeterTrack.mix`, called (the header says so): each sounding
    /// track's last buffer, multiplied by the mix envelope over it at `at`,
    /// summed — which is what makes the number POST-fader even though every
    /// tap is PreEffects.
    static func meter(from input: URL, to output: URL) throws {
        struct Request: Decodable {
            /// Four magnitudes written STRAIGHT into the sink, instead of a
            /// file being measured into it.
            ///
            /// It exists for one claim, and for a claim no measured buffer can
            /// carry: `rms ≤ peak` is arithmetic over any real buffer, so a
            /// check that a measured reading obeys it passes against a build
            /// whose clamp has been deleted. The skew the clamp is actually
            /// there for comes from the crossing — `LevelMeterSink` stores peak
            /// and RMS in two separate relaxed words and reads them back
            /// separately, so a reader can catch this buffer's RMS beside the
            /// previous, quieter buffer's peak. This is the only way to hand
            /// the model that pair.
            struct Store: Decodable {
                let peakLeft: Float
                let peakRight: Float
                let rmsLeft: Float
                let rmsRight: Float

                enum CodingKeys: String, CodingKey {
                    case peakLeft = "peak_left"
                    case peakRight = "peak_right"
                    case rmsLeft = "rms_left"
                    case rmsRight = "rms_right"
                }
            }

            struct Track: Decodable {
                let id: Int?
                /// A raw little-endian float32 file of `channels × frames`
                /// samples, planar. Relative paths resolve against the
                /// request's own directory. Absent only when `store` is given.
                let samples: String?
                let channels: Int?
                let frames: Int?
                /// Decoded by `PlanRamp`'s OWN decoder — the one the plan
                /// itself arrives through — rather than rebuilt from four
                /// numbers here, which its hand-written `init(from:)` would
                /// not have allowed anyway.
                let ramps: [PlanRamp]?
                /// Set instead of `samples` to write the sink directly.
                let store: Store?
                /// `[[start, end], …]` in ticks, half-open: the spans the
                /// track sounds over. Absent means everywhere.
                let sounding: [[Ticks]]?
            }
            let at: Ticks?
            /// After the total is published, publish silence from the SAME
            /// transport identity or from ANOTHER one — the model's one guard
            /// (a second document's stop may not blank a live meter).
            let thenStop: String?
            let tracks: [Track]

            enum CodingKeys: String, CodingKey {
                case at, tracks
                case thenStop = "then_stop"
            }
        }
        let request = try JSONDecoder().decode(Request.self, from: Data(contentsOf: input))
        let at = request.at ?? 0

        /// One reading, both ways round: linear magnitude (what the samples
        /// are) and dBFS (what the phase's tolerance is written in).
        func describe(_ reading: LevelMeterReading) -> [String: Any] {
            [
                "peak_left": Double(reading.peakLeft),
                "peak_right": Double(reading.peakRight),
                "rms_left": Double(reading.rmsLeft),
                "rms_right": Double(reading.rmsRight),
                "peak_left_db": Double(reading.peakLeftDB),
                "peak_right_db": Double(reading.peakRightDB),
                "rms_left_db": Double(reading.rmsLeftDB),
                "rms_right_db": Double(reading.rmsRightDB),
                "peak_db": Double(reading.peakDB),
                "is_silent": reading.isSilent,
            ]
        }

        var rows: [[String: Any]] = []
        var meters: [LevelMeterTrack] = []
        for (index, track) in request.tracks.enumerated() {
            let sink = LevelMeterSink()
            if let stored = track.store {
                // The audio thread's own two stores, called directly — the one
                // path that can put a skewed pair in front of the model.
                sink.store(
                    peakLeft: stored.peakLeft, peakRight: stored.peakRight,
                    rmsLeft: stored.rmsLeft, rmsRight: stored.rmsRight)
            } else {
                guard let samples = track.samples,
                    let channels = track.channels, let frames = track.frames
                else {
                    throw NSError(
                        domain: "harness", code: 5,
                        userInfo: [
                            NSLocalizedDescriptionKey:
                                "track \(index) has neither `samples` with `channels` "
                                + "and `frames` nor `store`"
                        ])
                }
                let url = URL(
                    fileURLWithPath: samples,
                    relativeTo: input.deletingLastPathComponent())
                let data = try Data(contentsOf: url)
                let wanted = channels * frames * MemoryLayout<Float>.size
                guard channels > 0, frames > 0, data.count >= wanted else {
                    throw NSError(
                        domain: "harness", code: 5,
                        userInfo: [
                            NSLocalizedDescriptionKey:
                                "\(url.lastPathComponent) holds \(data.count) bytes, "
                                + "\(channels) × \(frames) floats want \(wanted)"
                        ])
                }
                // The planar file becomes one base pointer per channel, which
                // is exactly what the tap rebases out of the buffer list.
                data.withUnsafeBytes { raw in
                    let base = raw.bindMemory(to: Float.self).baseAddress
                    var pointers: [UnsafeMutablePointer<Float>?] = (0..<channels).map {
                        UnsafeMutablePointer(mutating: base?.advanced(by: $0 * frames))
                    }
                    pointers.withUnsafeMutableBufferPointer { buffer in
                        sink.measure(buffer, count: channels, frames: frames)
                    }
                }
            }
            let sounding = track.sounding.map { spans in
                spans.compactMap { $0.count == 2 && $0[0] <= $0[1] ? $0[0]..<$0[1] : nil }
            } ?? [Ticks.min..<Ticks.max]
            let metered = LevelMeterTrack(
                id: track.id ?? index, ramps: track.ramps, sounding: sounding, sink: sink)
            meters.append(metered)

            // What each track brings, reported beside the fold below.
            let gain = Float(LevelMeterEnvelope.value(metered.ramps, at: at))
            let raw = metered.sink.read()
            let scaled = raw.scaled(by: gain)

            rows.append([
                "id": metered.id, "gain": Double(gain), "sounding": metered.isSounding(at: at),
                "raw": describe(raw), "scaled": describe(scaled),
            ])
        }
        // `Playback.meterReading()`'s fold, called.
        let total = LevelMeterTrack.mix(meters, at: at)

        // The publish, and the read BACK — `published` is the model's own
        // state, not the local total, so a model that dropped a publish on the
        // floor would be caught here rather than flattered.
        let transport = ObjectIdentifier(Harness.self)
        LevelMeter.shared.publish(total, from: transport)
        var json: [String: Any] = [
            "at": at,
            "tracks": rows,
            "total": describe(total),
            "published": describe(LevelMeter.shared.reading),
            "floor_db": Double(LevelMeterMath.floorDB),
        ]
        if let stop = request.thenStop {
            let other = ObjectIdentifier(NSObject.self)
            LevelMeter.shared.publish(.silent, from: stop == "same" ? transport : other)
            json["stopped_from"] = stop
            json["published_after_stop"] = describe(LevelMeter.shared.reading)
        }
        try JSONSerialization
            .data(withJSONObject: json, options: [.prettyPrinted, .sortedKeys])
            .write(to: output)
    }
    #endif

    /// One capture of the view, as PNG bytes.
    private static func capture(_ view: NSView) throws -> Data {
        view.layoutSubtreeIfNeeded()
        view.displayIfNeeded()
        guard let rep = view.bitmapImageRepForCachingDisplay(in: view.bounds) else {
            throw NSError(domain: "harness", code: 1)
        }
        view.cacheDisplay(in: view.bounds, to: rep)
        guard let data = rep.representation(using: .png, properties: [:]) else {
            throw NSError(domain: "harness", code: 2)
        }
        return data
    }

    /// Captures the view once it has STOPPED MOVING, rather than after a fixed
    /// number of runloop turns.
    ///
    /// A fixed spin count is a guess about how long the last relayout takes,
    /// and waiting for the answer is better than guessing at it whatever else
    /// is true.
    ///
    /// It is NOT, however, what makes a render reproducible, and the history
    /// is worth keeping so nobody re-reads it the same way. This was landed
    /// in phase 4 as the cure for a bistable inspector — the Actions pane
    /// sometimes at its intrinsic height and sometimes stretched, a render
    /// deterministic within a process and different across processes — and it
    /// cured nothing, because a settle can only wait out a layout that is
    /// still MOVING and both of those layouts had already stopped. The cause
    /// was an ambiguous constraint in `InspectorPane.swift` (a bottom pin at
    /// `.defaultLow` tying with a section's own default hugging of 250), and
    /// it is fixed there. Keep this loop for what it actually buys — no magic
    /// number to re-tune when a view is added — and do not reach for it again
    /// when two runs disagree: identical, stable, DIFFERENT output is an
    /// ambiguity to find, not a race to out-wait.
    ///
    /// So the instrument waits for its subject: capture, spin, capture again,
    /// and only write when two consecutive captures are byte-identical. A
    /// layout that has stopped changing produces the same bytes twice; one
    /// still settling does not. The bound is generous because the cost of an
    /// extra turn is milliseconds and the cost of a flaky proof is a person
    /// re-running it and learning to distrust it.
    static func png(_ view: NSView, to url: URL) throws {
        var previous = try capture(view)
        for _ in 0..<40 {
            RunLoop.current.run(until: Date().addingTimeInterval(0.02))
            view.layoutSubtreeIfNeeded()
            let next = try capture(view)
            if next == previous {
                try next.write(to: url)
                return
            }
            previous = next
        }
        FileHandle.standardError.write(
            "warning: the layout never settled; writing the last capture\n".data(using: .utf8)!)
        try previous.write(to: url)
    }
}

#if !HARNESS_REFERENCE_BUILD
/// The `transcribe` mode's defaults: values in memory, NOTHING written. A
/// named suite removed with `removePersistentDomain(forName:)` was MEASURED
/// (road map 8 §10.10) to leave `~/Library/Preferences/<suite>.plist`
/// behind — cfprefsd writes the emptied domain seconds after the process
/// has exited, so no removal inside the process can win that race. The
/// sheet reaches three calls: `string(forKey:)`, `set(_:forKey:)` and, on a
/// keyed cloud start, `volatileDomain(forName: UserDefaults.argumentDomain)`
/// (`AssemblyAIConfiguration`'s endpoint read). This class answers every
/// keyed call from memory, the argument domain empty, and every domain write
/// traps. `tools/proof/word_captions_sheet_support.swift` holds the same text.
final class MemoryDefaults: UserDefaults {
    private var values: [String: Any] = [:]

    // Keyed reads, off `values`.
    override func object(forKey defaultName: String) -> Any? { values[defaultName] }
    override func string(forKey defaultName: String) -> String? { values[defaultName] as? String }
    override func array(forKey defaultName: String) -> [Any]? { values[defaultName] as? [Any] }
    override func dictionary(forKey defaultName: String) -> [String: Any]? {
        values[defaultName] as? [String: Any]
    }
    override func data(forKey defaultName: String) -> Data? { values[defaultName] as? Data }
    override func stringArray(forKey defaultName: String) -> [String]? {
        values[defaultName] as? [String]
    }
    override func url(forKey defaultName: String) -> URL? { values[defaultName] as? URL }
    override func integer(forKey defaultName: String) -> Int {
        (values[defaultName] as? NSNumber)?.intValue ?? 0
    }
    override func float(forKey defaultName: String) -> Float {
        (values[defaultName] as? NSNumber)?.floatValue ?? 0
    }
    override func double(forKey defaultName: String) -> Double {
        (values[defaultName] as? NSNumber)?.doubleValue ?? 0
    }
    override func bool(forKey defaultName: String) -> Bool {
        (values[defaultName] as? NSNumber)?.boolValue ?? false
    }

    // Keyed writes, into `values`; a nil removes.
    override func set(_ value: Any?, forKey defaultName: String) { values[defaultName] = value }
    override func set(_ value: Int, forKey defaultName: String) { values[defaultName] = value }
    override func set(_ value: Float, forKey defaultName: String) { values[defaultName] = value }
    override func set(_ value: Double, forKey defaultName: String) { values[defaultName] = value }
    override func set(_ value: Bool, forKey defaultName: String) { values[defaultName] = value }
    override func set(_ url: URL?, forKey defaultName: String) { values[defaultName] = url }
    override func removeObject(forKey defaultName: String) { values[defaultName] = nil }

    // Domain reads. The volatile domains are EMPTY: an in-memory argument
    // domain holds no `-RCAssemblyAIEndpoint`, which is what the sheet's keyed
    // cloud start reads through `AssemblyAIConfiguration`.
    override func dictionaryRepresentation() -> [String: Any] { values }
    override func volatileDomain(forName domainName: String) -> [String: Any] { [:] }
    override func objectIsForced(forKey key: String) -> Bool { false }
    override func objectIsForced(forKey key: String, inDomain domain: String) -> Bool { false }

    // Everything else would reach the real defaults domain: a trap, which is
    // a crash and so a scored FAILURE, never a silent write to disk.
    override func register(defaults registrationDictionary: [String: Any]) { trap() }
    override func addSuite(named suiteName: String) { trap() }
    override func removeSuite(named suiteName: String) { trap() }
    override func persistentDomain(forName domainName: String) -> [String: Any]? { trap() }
    override func setPersistentDomain(_ domain: [String: Any], forName domainName: String) {
        trap()
    }
    override func removePersistentDomain(forName domainName: String) { trap() }
    override func setVolatileDomain(_ domain: [String: Any], forName domainName: String) {
        trap()
    }
    override func removeVolatileDomain(forName domainName: String) { trap() }
    override func synchronize() -> Bool { trap() }
    private func trap(_ function: String = #function) -> Never {
        fatalError("MemoryDefaults: \(function) would reach the real defaults domain")
    }
}

extension Harness {
    /// The `transcribe` mode.
    static func transcribe(_ arguments: [String]) -> Int32 {
        guard arguments.count >= 6 else {
            FileHandle.standardError.write("transcribe: too few arguments\n".data(using: .utf8)!)
            return 64
        }
        let appearance = NSAppearance(named: arguments[4] == "dark" ? .darkAqua : .aqua)
        NSApp.appearance = appearance
        let package = URL(fileURLWithPath: arguments[2])
        let document = ProjectDocument()
        do {
            try document.read(from: package, ofType: ProjectDocument.projectTypeIdentifier)
            document.fileURL = package
        } catch {
            FileHandle.standardError.write("read failed: \(error)\n".data(using: .utf8)!)
            return 1
        }
        guard let suite = MemoryDefaults(suiteName: nil) else { return 3 }
        let sheet = TranscribeSheetController(
            document: document, store: MemoryStore(), defaults: suite, environment: [:],
            languages: [
                Transcriber.Language(
                    identifier: "en-US", displayName: "English (United States)", installed: true)
            ])
        let window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 420, height: 400), styleMask: [.titled],
            backing: .buffered, defer: false)
        window.appearance = appearance
        window.contentViewController = sheet
        guard let index = sheet.stylePopup.itemArray.firstIndex(where: {
            $0.representedObject as? String == arguments[5]
        }) else {
            FileHandle.standardError.write(
                "transcribe: no style row \(arguments[5])\n".data(using: .utf8)!)
            return 64
        }
        sheet.stylePopup.selectItem(at: index)
        sheet.perform(#selector(TranscribeSheetController.styleChanged(_:)), with: nil)
        sheet.replaceCheckbox.state = arguments.count > 6 && arguments[6] == "1" ? .on : .off
        sheet.controlChanged(nil)
        // The looks: each named box set on and its action sent, as a click does.
        let wanted = arguments.count > 7 ? arguments[7] : ""
        for (letter, look) in zip("sfd", CaptionLooks.Look.allCases) where wanted.contains(letter) {
            let box = sheet.checkbox(for: look)
            box.state = .on
            sheet.lookChanged(box)
        }
        for _ in 0..<10 {
            RunLoop.current.run(until: Date().addingTimeInterval(0.05))
            sheet.view.layoutSubtreeIfNeeded()
        }
        window.setContentSize(sheet.view.fittingSize)
        sheet.view.layoutSubtreeIfNeeded()
        do {
            try Harness.png(sheet.view, to: URL(fileURLWithPath: arguments[3]))
            print("wrote \(arguments[3])")
            return 0
        } catch {
            FileHandle.standardError.write("render failed: \(error)\n".data(using: .utf8)!)
            return 2
        }
    }

    /// The `selectAction` argument: an index into `ActionBands.ordered` of the
    /// selected clip, through `document.selectAction` — never the editor's
    /// `selectAction(_:)`, which moves the playhead to the action's end.
    static func applySelectAction(
        _ spec: String, to document: ProjectDocument, refreshing controller: EditorViewController?
    ) {
        guard !spec.isEmpty else { return }
        let ordered = document.singleSelectedClip.map { ActionBands.ordered($0) } ?? []
        let index = Int(spec) ?? -1
        document.selectAction(ordered.indices.contains(index) ? ordered[index].id : nil)
        controller?.viewStateDidChange()
    }

    /// The `seeing` argument (see the header); a nonzero exit code for an
    /// unknown item.
    static func applySeeing(_ items: [String], to controller: EditorViewController) -> Int32? {
        var picks: [(Int, ScopeKind)] = []
        var zooms: [(Int, Int)] = []
        for item in items where !["scopes", "ungraded", "ramp", "loudness", "loudnessfixed"]
            .contains(item)
        {
            let parts = item.split(separator: "=", maxSplits: 1).map(String.init)
            if parts.count == 2, let slot = ["topzoom", "bottomzoom"].firstIndex(of: parts[0]),
                let zoom = Int(parts[1]), VectorscopeTrace.zooms.contains(zoom)
            {
                zooms.append((slot, zoom))
                continue
            }
            guard parts.count == 2, let slot = ["top", "bottom"].firstIndex(of: parts[0]),
                let kind = ScopeKind(rawValue: parts[1])
            else {
                FileHandle.standardError.write("seeing: unknown item \(item)\n".data(using: .utf8)!)
                return 64
            }
            picks.append((slot, kind))
        }
        if items.contains("scopes") { controller.toggleScopes(nil) }
        if items.contains("ungraded") { controller.toggleShowUngraded(nil) }
        if items.contains("loudness") { controller.toggleLoudnessMeter(nil) }
        if items.contains("loudnessfixed") {
            var reading = LiveLoudnessReading.empty
            reading.momentaryLUFS = -18.4
            reading.shortTermLUFS = -16.9
            reading.integratedLUFS = -17.3
            reading.truePeakDBTP = -0.6
            reading.measuring = true
            controller.loudnessPanel?.show(reading)
        }
        if items.contains("loudness"), let column = controller.loudnessPanel {
            controller.view.layoutSubtreeIfNeeded()
            let r = column.convert(column.bounds, to: controller.view)
            let top = controller.view.isFlipped ? r.minY : controller.view.bounds.height - r.maxY
            print("seeing loudness \(r.minX) \(top) \(r.width) \(r.height)")
        }
        guard let panel = controller.scopesPanel else { return nil }
        for (slot, kind) in picks { panel.pick(kind, slot: slot) }
        for (slot, zoom) in zooms { panel.zoom(zoom, slot: slot) }
        controller.view.layoutSubtreeIfNeeded()
        if let key = controller.document?.recipeKey { WaveformTaps.shared.detach(key: key) }
        if items.contains("ramp") { panel.show(rampTraces()) }
        controller.view.layoutSubtreeIfNeeded()
        guard items.contains("scopes") else { return nil }
        let root = controller.view
        func rect(_ view: NSView) -> String {
            let r = view.convert(view.bounds, to: root)
            let top = root.isFlipped ? r.minY : root.bounds.height - r.maxY
            return "\(r.minX) \(top) \(r.width) \(r.height)"
        }
        print("seeing panel \(rect(panel))")
        for slot in panel.slotViews where !slot.isHidden {
            print("seeing slot \(slot.name) \(slot.kind.rawValue) \(rect(slot.body))")
        }
        if let waveform = panel.slotViews.first(where: { !$0.isHidden && $0.kind == .waveform }) {
            print("seeing trace \(rect(waveform.body))")
        }
        for slot in panel.slotViews where !slot.isHidden {
            guard let vectorscope = slot.body as? VectorscopeView else { continue }
            print("seeing cells \(slot.name) \(rect(vectorscope.cells))")
        }
        return nil
    }

    /// The `ramp` item's fixed traces, by pass: a 256 × 360 grey ramp's
    /// waveform, parade and histogram, and at each zoom lines from neutral
    /// toward the six targets, stopping at the plot's edge.
    static func rampTraces() -> [ScopePass: ScopeTrace] {
        let side = WaveformTrace.columns
        var diagonal = [UInt32](repeating: 0, count: side * side)
        for column in 0..<side { diagonal[column * side + column] = 360 }
        var traces: [ScopePass: ScopeTrace] = [
            ScopePass(.waveform): .waveform(WaveformTrace(
                counts: diagonal, width: side, height: 360)),
            ScopePass(.parade): .parade(ParadeTrace(
                counts: diagonal + diagonal + diagonal, width: side, height: 360)),
            ScopePass(.histogram): .histogram(HistogramTrace(
                counts: [UInt32](repeating: 360, count: 4 * side), width: side, height: 360)),
        ]
        for zoom in VectorscopeTrace.zooms {
            var vectors = [UInt32](repeating: 0, count: side * side)
            for target in VectorscopeTrace.targets {
                let cb = Int((255 * Double(zoom) * target.cb).rounded())
                let cr = Int((255 * Double(zoom) * target.cr).rounded())
                let steps = max(abs(cb), abs(cr), 1)
                for step in 0...steps {
                    let x = VectorscopeTrace.centre + cb * step / steps
                    let y = VectorscopeTrace.centre + cr * step / steps
                    guard (0..<side).contains(x), (0..<side).contains(y) else { break }
                    vectors[y * side + x] = 360
                }
            }
            traces[ScopePass(.vectorscope, zoom: zoom)] = .vectorscope(VectorscopeTrace(
                counts: vectors, width: side, height: 360, zoom: zoom))
        }
        return traces
    }
}
#endif

let arguments = CommandLine.arguments
guard arguments.count >= 4 else {
    FileHandle.standardError.write(
        ("usage: harness <project.framejob|welcome|settings> <out.png> <light|dark> "
            + "[w] [h] [selectIndex] [playheadSec] [sizeIndex 0-2] [clip|media|document] "
            + "[candidateSpans] [expandSections] [mediaFilter] [selectAction] [subTab]\n"
            + "       harness transcribe <project.framejob> <out.png> <light|dark> <style> "
            + "[replace 0|1] [looks: letters of sfd]\n"
            + "       harness cues <words.json> <out.json>\n"
            + "       harness meter <request.json> <out.json>\n")
            .data(using: .utf8)!)
    exit(64)
}

// The two non-rendering modes, answered first and answered here: neither opens
// a package, wakes AppKit or reads a default, so none of the setup below them
// applies. Their three arguments sit inside the render form's own count, so
// the guard above serves all three and no render argument moved.
if arguments[1] == "cues" {
    do {
        try Harness.cues(
            from: URL(fileURLWithPath: arguments[2]), to: URL(fileURLWithPath: arguments[3]))
        print("wrote \(arguments[3])")
        exit(0)
    } catch {
        FileHandle.standardError.write("cues failed: \(error)\n".data(using: .utf8)!)
        exit(4)
    }
}
if arguments[1] == "meter" {
    #if HARNESS_REFERENCE_BUILD
    FileHandle.standardError.write(
        "meter: this harness was built -D HARNESS_REFERENCE_BUILD\n".data(using: .utf8)!)
    exit(5)
    #else
    do {
        try Harness.meter(
            from: URL(fileURLWithPath: arguments[2]), to: URL(fileURLWithPath: arguments[3]))
        print("wrote \(arguments[3])")
        exit(0)
    } catch {
        FileHandle.standardError.write("meter failed: \(error)\n".data(using: .utf8)!)
        exit(5)
    }
    #endif
}

let projectURL = URL(fileURLWithPath: arguments[1])
let outURL = URL(fileURLWithPath: arguments[2])
let appearanceName: NSAppearance.Name = arguments[3] == "dark" ? .darkAqua : .aqua
let width = arguments.count > 4 ? Double(arguments[4]) ?? 1440 : 1440
let height = arguments.count > 5 ? Double(arguments[5]) ?? 862 : 862
/// Selection and the playhead are VIEW state and never reach the package, so
/// the render has to be told what to pick.
let selectIndex = arguments.count > 6 ? Int(arguments[6]) ?? -1 : -1
let playheadSeconds = arguments.count > 7 ? Double(arguments[7]) ?? 0 : 0
let sizeIndex = arguments.count > 8 ? min(max(Int(arguments[8]) ?? 1, 0), 2) : 1
let tabName = arguments.count > 9 ? arguments[9] : "clip"
/// Two more pieces of view state a package cannot carry — see the header.
let candidateSpans = Harness.spans(arguments.count > 10 ? arguments[10] : "-")
let expandSections = Harness.list(arguments.count > 11 ? arguments[11] : "-")
/// The Media tab's find band — the twelfth argument, appended for
/// `phase8_chrome.py`. See the header: view state a package cannot carry, and
/// the only thing that writes it in the app is a person at the controls.
let mediaFilterSpec = arguments.count > 12 && arguments[12] != "-" ? arguments[12] : ""
/// The selected action — the thirteenth argument (see the header).
let selectActionSpec = arguments.count > 13 ? arguments[13] : ""
/// The Clip tab's sub-tab — the fourteenth argument (see the header).
let subTabSpec = arguments.count > 14 && arguments[14] != "-" ? arguments[14] : ""
/// Grading GR3's and grading-2 G2-1's seeing — the fifteenth argument (see
/// the header).
let seeingSpec = Harness.list(arguments.count > 15 ? arguments[15] : "-")

Harness.pinDefaults(sizeIndex: sizeIndex, expand: expandSections)
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
NSApp.appearance = NSAppearance(named: appearanceName)
Harness.registerFonts(URL(fileURLWithPath: arguments[0]).deletingLastPathComponent()
    .appendingPathComponent("Fonts"))

// "settings" renders road map 6 §5d's window — its own controller, an
// in-memory store and an empty environment, so nothing on this machine is
// read or written. See the header: `pinDefaults` has already wiped the two
// launch arguments that would have made `store()` safe.
#if !HARNESS_REFERENCE_BUILD
if arguments[1] == "settings" {
    let absentSpend = URL(fileURLWithPath: "/nonexistent/framejob-harness-spend", isDirectory: true)
    let settings = SettingsWindowController(
        store: { MemoryStore() }, assistantStore: { MemoryStore() }, environment: [:],
        spendFolder: { absentSpend },
        mcpHelper: URL(fileURLWithPath: "/nonexistent/Frame Job.app/Contents/Helpers/framejob-mcp"))
    settings.show()
    for _ in 0..<10 { RunLoop.current.run(until: Date().addingTimeInterval(0.05)) }
    guard let root = settings.window?.contentView else { exit(3) }
    root.layoutSubtreeIfNeeded()
    do {
        try Harness.png(root, to: outURL)
        print("wrote \(outURL.path)")
        exit(0)
    } catch {
        FileHandle.standardError.write("render failed: \(error)\n".data(using: .utf8)!)
        exit(2)
    }
}
// "transcribe" renders road map 8 §5e's card — see the header.
if arguments[1] == "transcribe" {
    exit(Harness.transcribe(arguments))
}
#endif

// "welcome" renders the no-document window instead of an editor.
if arguments[1] == "welcome" {
    WelcomeWindowController.shared.show()
    for _ in 0..<10 { RunLoop.current.run(until: Date().addingTimeInterval(0.05)) }
    guard let root = WelcomeWindowController.shared.window?.contentView else { exit(3) }
    root.layoutSubtreeIfNeeded()
    do {
        try Harness.png(root, to: outURL)
        print("wrote \(outURL.path)")
        exit(0)
    } catch {
        FileHandle.standardError.write("render failed: \(error)\n".data(using: .utf8)!)
        exit(2)
    }
}

// The supplemental VP9/AV1 decoders (#216, issue batch B72). A tree from
// before them has no `DecoderSupport`, so the call compiles out of a
// `-D HARNESS_REFERENCE_BUILD` harness, the cross-builds' (recording_probe 6b).
#if !HARNESS_REFERENCE_BUILD
DecoderSupport.enable()
#endif
let document = ProjectDocument()
do {
    try document.read(from: projectURL, ofType: ProjectDocument.projectTypeIdentifier)
    document.fileURL = projectURL
} catch {
    FileHandle.standardError.write("read failed: \(error)\n".data(using: .utf8)!)
    exit(1)
}
#if !HARNESS_REFERENCE_BUILD
// The package's `graphics/` compiled, as `makeWindowControllers()` does in
// the app, so a graphic clip's Graphic sub-tab has its schema (road map 10 G5a).
document.startGraphicStore()
#endif

let clips = document.project.snapshot.clips.sorted { $0.start < $1.start }
if selectIndex >= 0, clips.indices.contains(selectIndex) {
    document.selection = [clips[selectIndex].id]
}
document.playhead = Ticks(playheadSeconds * 600_000)
#if !HARNESS_REFERENCE_BUILD
Harness.applySelectAction(selectActionSpec, to: document, refreshing: nil)
#endif
let controller = EditorViewController(document: document)
controller.trackHeight = sizeIndex
let window = NSWindow(
    contentRect: NSRect(x: 0, y: 0, width: width, height: height),
    styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
window.contentViewController = controller
window.appearance = NSAppearance(named: appearanceName)
window.setContentSize(NSSize(width: width, height: height))
// The view tree needs a few runloop turns: the splits restore their positions
// from viewDidAppear, and the timeline's thumbnails land through a notification.
controller.viewWillAppear()
controller.viewDidAppear()
controller.refreshFromDocument(isLive: false)
for _ in 0..<12 {
    RunLoop.current.run(until: Date().addingTimeInterval(0.05))
    controller.view.layoutSubtreeIfNeeded()
}
// #198: Playback's first report (0 ticks, the new item's time) reached
// `playbackTimeChanged` during the turns above and wrote `document.playhead =
// 0`, so the asked playhead is set again here through the editor's own path,
// and `selectAction` after it, since the playhead's entry may select an action.
// At 0 nothing runs: the report wrote the same tick.
if playheadSeconds != 0 {
    controller.setPlayhead(Ticks(playheadSeconds * 600_000))
    #if !HARNESS_REFERENCE_BUILD
    Harness.applySelectAction(selectActionSpec, to: document, refreshing: controller)
    #endif
}
// The candidate wash is the sheet's own view state and is deliberately not
// part of `TimelineView.update(...)`, so it is pushed in here — after the
// refresh that would otherwise have run over it — and the last few runloop
// turns below let its `didSet` redisplay land.
if !candidateSpans.isEmpty {
    controller.timeline?.candidateSpans = candidateSpans
}
switch tabName {
case "media": controller.inspector?.select(.media)
case "document": controller.inspector?.select(.document)
default: break
}
for _ in 0..<4 {
    RunLoop.current.run(until: Date().addingTimeInterval(0.05))
    controller.view.layoutSubtreeIfNeeded()
}
#if !HARNESS_REFERENCE_BUILD
if !subTabSpec.isEmpty {
    guard let subTab = ClipSubTab(rawValue: subTabSpec) else {
        FileHandle.standardError.write("subTab: unknown tab \(subTabSpec)\n".data(using: .utf8)!)
        exit(64)
    }
    controller.inspector?.selectClipSubTab(subTab)
    for _ in 0..<4 {
        RunLoop.current.run(until: Date().addingTimeInterval(0.05))
        controller.view.layoutSubtreeIfNeeded()
    }
}
#endif
// The find band, after the pane it lives in exists — a control cannot be
// driven before it has been built, and `select(.media)` is what builds it.
if !mediaFilterSpec.isEmpty {
    Harness.applyMediaFilter(mediaFilterSpec, in: controller)
    for _ in 0..<4 {
        RunLoop.current.run(until: Date().addingTimeInterval(0.05))
        controller.view.layoutSubtreeIfNeeded()
    }
}
#if !HARNESS_REFERENCE_BUILD
if !seeingSpec.isEmpty {
    if let failed = Harness.applySeeing(seeingSpec, to: controller) { exit(failed) }
    for _ in 0..<4 {
        RunLoop.current.run(until: Date().addingTimeInterval(0.05))
        controller.view.layoutSubtreeIfNeeded()
    }
}
#endif
do {
    try Harness.png(controller.view, to: outURL)
    print("wrote \(outURL.path)")
} catch {
    FileHandle.standardError.write("render failed: \(error)\n".data(using: .utf8)!)
    exit(2)
}
exit(0)
