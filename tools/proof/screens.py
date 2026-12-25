#!/usr/bin/env python3
"""Road map 11's V3 — the screen catalog, captured from a Frame Job of its own.

    python3 tools/proof/screens.py [--app APP] [--screens DIR]
        [--out DIR] [--only ID,…] [--compare EARLIER_OUT]

It launches its OWN instance of the built app (`proof_app`'s choice, Debug unless
`RC_PROOF_APP=release`) on a scratch socket (`mcp.scratch_socket`;
the log names the path it bound), under a scratch home of its own
(`CFFIXED_USER_HOME` = `<out>/home.<look>`, rebuilt bare before each launch
and replacing one the caller exported; issue batch B86 phase 2), with every
`UserDefaults` key a captured screen draws pinned
as a launch argument (`PINS`), an empty `-RCSecretFolder`, a `-RCSpendFolder`
that does not exist (removed before each launch and never created, so
Settings' month line is an empty month and the person's ledger is never read,
spec §11 P-5, P-7), a dead loopback AssemblyAI endpoint and no recent
documents; builds the fixture projects the
screens name (`FIXTURES`) from `tools/proof/media/`, and for a fixture that
names `sound` clips waits until `detect_silence` answers no `pending_peaks`
for them (`wait_for_peaks`, printed as `fixture <name>: peaks cached after …`),
so a timeline capture never races a waveform band; walks every screen file
in `--screens` (default `designs/screens/`) in name order; captures each
screen light and dark through `snapshot_ui`; and writes `--out` (default
`tools/proof/work/screens/<YYYY-MM-DD-HHMMSS>/`): the PNGs, their layout
dumps, `screens.md` (each picture beside its prose and its layout problems)
and `results.json`. It kills only the processes it started.

**Each look is its own instance.** The walk runs twice: once on an instance
launched with `-RCDevAppearance light`, then on one launched with
`-RCDevAppearance dark` (`DevAppearance.swift`, a dev-only launch default that
sets `NSApp.appearance` before any window is built). `snapshot_ui` is never
asked for an appearance: switching a live window left the colours its views
took when they were built in the launch appearance, so such a capture was a
mix the app never draws. Every capture must answer the look its instance was
launched in, or the screen fails. Every launch also pins `-RCDevCaptureScale 2`
(`DevCaptureScale.swift`, spec §11 #539), so each capture is drawn at 2× on any
display, a 1× one included, with no window moved; a capture whose answered
`scale` is not 2 fails its screen.

A screen file is a JSON front block (```` ```json screen ```` … ```` ``` ````)
and prose; `designs/screens/README.md` is the format. Every step is checked
before the first one runs, so a broken screen file fails by name and runs
nothing.

Rows print as `<ID> <pass|fail|skip> — <reason>`: `P1.<look>` each launch
(which also requires that the scratch home took: `<home>/Library/Application
Support` is a directory once the instance listens, the other proofs' H0),
`P2` the pins cover every key, `P3.<look>` each instance's end, and one row
per screen, scored after both looks (a screen passes only if both did; each
look's result prints first as an indented progress line). Then the new layout
problems (reported, never scored), `recorder panel up`, `scores:`, `digest:`
(sha256 of the sorted `ID=state` lines) and `out:`. With `--compare`, each
PNG against the same name in an earlier run (not scored). Exit 0 iff no row
failed.

**The recorder panel.** File ▸ New Recording… puts up a non-activating panel
whose default button is Record. Shown with Frame Job in the background it no
longer takes key (spec §11, "The recorder panel takes key only from an active
Frame Job", #137), but an instance that is ACTIVE when New Recording… runs
still gets a key panel with Record on Return, and this script cannot hold its
child inactive. So it is allowed only in the LAST screen run, its captures
follow the perform at once, and the instance is stopped right after them;
the time from the perform's answer to the child's exit is printed per look as
`recorder panel up`, with the listing's `active` read before the perform
(`active before New Recording…`). It goes up once per instance, so twice a
run.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "graphics_spike"))
import bounded  # noqa: E402
import v2_snapshot  # noqa: E402
from dev_tools import DEV_TOOLS, dev_marker_count  # noqa: E402
from mcp import MCP, ToolError, remove_scratch, scratch_socket, wait_listening  # noqa: E402
import proof_app  # noqa: E402

SOURCES = os.path.join(ROOT, "app", "Sources")
MEDIA = os.path.join(HERE, "media")
WORK = os.path.join(HERE, "work", "screens")
FIXTURE_DIR = os.path.join(WORK, "fixtures")
DEFAULT_APP = str(proof_app.bundle())
DEFAULT_SCREENS = os.path.join(ROOT, "designs", "screens")
SECOND = 600_000

# The five `none` menu items a screen may perform: grading GR3's view toggles
# (spec §11 GR-4, GR-5), grading-2 G2-1's rename (GR-10), G2-4's Show
# Selection (GR-13), road map "audio" AP7's Loudness Meter (AU-75) and road map
# "stage-3d" ST7's Aim 3D Camera, a canvas mode that edits nothing until a drag
# (screen 04d), which persist nothing, so no instance's defaults move.
VIEW_SELECTORS = ("toggleShowUngraded:", "toggleScopes:", "toggleShowSelection:",
                  "toggleLoudnessMeter:", "aimStageCamera:")
# `transcript_view` is here for the Transcript tab's find bar (screen 11d, spec
# §11 TX-38): Edit ▸ Find… is a `none` menu item that is no view toggle, and
# the bar's text has no other door.
STEP_TOOLS = ("set_selection", "set_playhead", "detect_silence", "perform_menu_item",
              "cancel_sheet", "select_inspector_tab", "transcript_view")
LOOKS = ("light", "dark")
APPEARANCE_KEY = "RCDevAppearance"
# Every launch holds each analysis job (spec §11 CJ-21's dev hold) so the
# Analyzing sheet stays up, its rows "Waiting", for 15f's capture (road map
# "creator-jobs" CJ2b), and the `cutout` fixture's masks job waits too, so
# 05i's Background Status reads "Analyzing 0 %" (CO3, spec §11 CO-30). P2
# counts it pinned.
ANALYSIS_HOLD = ("RCDevAnalysisHold", "600")
# Every launch draws its captures at 2× whatever screen the window opened on
# (`-RCDevCaptureScale`, spec §11 #539), so a 1× display gives the same pixel
# sizes as a Retina one with no window moved; a capture whose answered `scale`
# is not 2 fails its screen. P2 counts it pinned.
CAPTURE_SCALE = ("RCDevCaptureScale", "2")
# The app opens a window no taller than 85 % of its screen, so on a short display
# the inspector's captures lost the rows their pages are about. `demo_prepare`,
# which this switch unlocks and nothing else reads, gives every project's window
# the size the 960 × 540 fixtures open at on a tall one: 960 + the inspector's
# 304, and 540 + the toolbar's 44 + the timeline's 300.
WINDOW_DRIVER = ("RCDevDemoDriver", "YES")
WINDOW_SIZE = {"width": 1264, "height": 884}
WINDOWS = ("welcome", "settings", "editor", "sheet", "recorder")
REGIONS = ("toolbar", "preview", "inspector", "timeline")
NEW_RECORDING = ["File", "New Recording…"]
FRONT_KEYS = {"title", "project", "steps", "captures", "after", "expect", "skip"}
STEP_KEYS = {"call", "args", "until_absent", "within"}

# Every section id (`id: "x.y", title:` in app/Sources) → COLLAPSED, pinned to
# its first-run state: `not defaultExpanded`, except the two a captured
# sub-tab opens through `ClipPane.makeSections()`'s `expandByDefault` walk
# (ClipPane.swift:210-214) because every section of that sub-tab defaults
# closed — Sound's `audio.volume` (09) and Clip's `clip.timing` (10). A pin
# stops the walk (InspectorSection.swift:143-146), so those two are pinned
# OPEN; 09's and 10's `expect`s catch a pin that drifts. `video.adjustment` is
# pinned OPEN as well, so 05c shows Strength: Light is pinned open there, so the
# walk never reaches it. `video.look` is pinned OPEN so 05d shows the gallery;
# it opens Look below Color on 05b and 05c too, whose `select_inspector_tab`
# steps therefore wait out `look_thumbnails_pending` as 05d's does.
# `video.wheels` is pinned OPEN so 05f shows the three wheels (grading-2 G2-2);
# it opens Wheels between Color and Look on 05b and 05c too. `video.curves` is
# pinned OPEN so 05g shows the curve plot (grading-2 G2-3); it opens Curves
# between Wheels and Look on 05b, 05c and 05f too. `video.qualifier` is pinned
# OPEN so 05h shows the ranges (grading-2 G2-4); it opens the Qualifier between
# Adjustment and Light on 05c too. `audio.eq` is pinned OPEN so 09b shows the
# drawn response and the slots (road map "audio" AP3); it opens EQ between
# Channels and Hum on 09 too. `audio.gate` and `audio.de_esser` are pinned OPEN
# so 09c shows both sections' rows and Status read-outs (road map "audio" AP4);
# on 09 and 09b they lie below the captured height. `audio.leveller` is pinned
# CLOSED (its default, AU-66): on 09c its header sits closed between the Gate and
# the De-esser. P2's scan of the declared
# ids reads an underscore since then, which is how `media.camera_log` (pinned at
# its default, open) was found unpinned.
SECTIONS = {
    "audio.channels": True, "audio.compressor": True, "audio.de_esser": False,
    "audio.duck": True, "audio.eq": False, "audio.fades": True, "audio.gate": False,
    "audio.hum": True, "audio.isolation": True, "audio.leveller": True, "audio.voice": True,
    "audio.limiter": True, "audio.mix": True, "audio.noise": True, "audio.volume": False,
    "clip.timing": False,
    "doc.appearance": False, "doc.canvas": False, "doc.markers": False, "doc.rate": False,
    "doc.summary": False,
    "graphic.properties": False, "graphic.size": True, "graphic.source": True,
    "graphic.timeline": True,
    "media.camera_log": False, "media.files": False,
    "shape.arrows": True, "shape.fill": True, "shape.gradient": True, "shape.kind": False,
    "shape.stroke": True,
    "text.animation": True, "text.backdrop": True, "text.box": True, "text.content": False,
    "text.font": True, "text.outline": True, "text.presets": True, "text.style": True,
    "video.adjustment": False, "video.chroma": True, "video.color": True, "video.corner": True,
    "video.crop": True,
    "video.filters": True, "video.light": False, "video.look": False, "video.motion": True,
    "video.obscure": True,
    "video.reflection": True, "video.shadow": True, "video.speed": True,
    "video.spotlight": True, "video.transform": False, "video.transition": True,
    "video.wheels": False, "video.curves": False, "video.qualifier": False,
    "video.cutout": False,
    # Road map creator-jobs: `video.layout` pinned OPEN so 05j shows the Layout section's rows
    # (CO7); the three sections earlier phases declared, at their defaults.
    "video.layout": False, "video.behind_subject": True, "video.cursor": True,
    "media.cursor": False,
    # CO9's Hide While Silent, at its default (shut).
    "video.hide_silent": True,
    # Road map "stage-3d" ST2: 3D Camera pinned OPEN so 05l shows its rows; ST6's 3D Look
    # likewise for 05m.
    "video.stage_camera": False,
    "video.stage_look": False,
}


def _plist(value):
    if value is True:
        return "<true/>"
    if value is False:
        return "<false/>"
    if isinstance(value, float):
        return f"<real>{value:g}</real>"
    if isinstance(value, int):
        return f"<integer>{value}</integer>"
    return value


# tools/proof/harness/main.swift:295-418's `pinDefaults` — every key and value
# — plus each section's collapsed state. Booleans and numbers go as plist fragments, which
# the argument domain parses into typed values. A scratch home does not move
# `UserDefaults` (#238), so these pins are still what pins it.
PINS = [(key, _plist(value)) for key, value in [
    ("FrameJobInspectorWidth", 304.0),
    ("FrameJobTimelineHeight", 300.0),
    ("FrameJobInspectorCollapsed", False),
    ("FrameJobTimelineTrackHeight", 1),
    ("FrameJobSnappingEnabled", True),
    ("FrameJobSafeGuidesVisible", False),
    ("FrameJobInspectorRescaleClips", False),
    ("FrameJobExportChoice", ""),
    ("FrameJobPreviewQuality", 0),
    ("NSWindow Frame FrameJobPreviewWindow", ""),
    ("FrameJobRecordingDisplay", 0),
    ("FrameJobRecordingMicrophone", ""),
    ("FrameJobRecordingSystemAudio", True),
    ("FrameJobRecordingShowClicks", False),
    ("FrameJobRecordingRate", 60),
    ("FrameJobRecordingSize", "nominal"),
    ("FrameJobRecordingIncludeFrameJobWindows", False),
    ("FrameJobRecordingCamera", ""),
    ("FrameJobRecordingCameraFormat", ""),
    ("FrameJobRecordingCameraBeside", False),
    ("FrameJobRecordingEnhanceMicrophone", False),
    ("FrameJobRecordingKeys", False),
    ("FrameJobRecordingCursor", ""),
    ("FrameJobRecordingAutoZoom", True),
    ("FrameJobRecordingShortcutOverlays", True),
    ("FrameJobRecordingSpeedUpTyping", False),
    ("FrameJobRecordingAutoZoomZoom", 2.0),
    ("FrameJobRecordingCameraLayout", "corner_square"),
    ("FrameJobRecordingCameraCutout", False),
    ("FrameJobCaptionEngine", "apple"),
    ("FrameJobAssemblyAIRegion", "us"),
    ("FrameJobCaptionStyle", "subtitles"),
    ("FrameJobCaptionSlide", False),
    ("FrameJobCaptionFill", False),
    ("FrameJobCaptionDim", False),
    ("FrameJobAssistantModel", ""),
    ("FrameJobAssistantAutoCompact", True),
    ("FrameJobAssistantAutoCompactTokens", 300000),
    ("FrameJobAssistantClearToolResults", False),
    ("FrameJobBackgroundRender", True),
    ("FrameJobBackgroundRenderDelay", 5),
    ("FrameJobTips", True),
    ("FrameJobNormalizeMode", "loudness"),
    ("FrameJobNormalizeTargetLUFS", -16.0),
    ("FrameJobSwitchSpeakerMinShot", 2.0),
    ("FrameJobSwitchSpeakerLead", 0.2),
    ("FrameJobSwitchSpeakerCrosstalk", "wide"),
    ("FrameJobSwitchSpeakerBleed", 15.0),
    ("FrameJobFollowKind", "subject"),
    ("FrameJobFollowWhereEmpty", "fit"),
    ("AppleShowScrollBars", "Always"),
]] + [(f"FrameJobInspectorSection.{sid}", _plist(collapsed))
      for sid, collapsed in sorted(SECTIONS.items())]

# A `static let …Key = "(FrameJob|RC)…"` literal no captured screen draws,
# and why. P2 requires every such literal in PINS or here.
NOT_SHOWN = {
    "FrameJobTipsExports": "how many exports have succeeded in a person's instance (spec "
                           "§11 TIP-5, TIP-8); read and written only when one does there, and "
                           "a screen's instance is a proof's, which counts nothing",
    "FrameJobTipsFirstExport": "when the first of those exports succeeded (TIP-5); read only "
                               "when one completes in a person's instance",
    "FrameJobTipsLastAsked": "when the Contribute dialog was last shown by itself or its "
                             "Contribute last pressed (TIP-5); read only when an export "
                             "completes in a person's instance",
    "RCDevTipsSuite": "a dev launch default that moves the contribution reminder's counting "
                      "keys into a named `framejob.` suite and counts the instance, for "
                      "`tips_proof.py` L4 and L5 (TIP-7); no screen launches with it",
    "FrameJobCompositorTiming": "a diagnostic switch for the compositor's timing log; nothing "
                               "on screen reads it",
    "RCFFmpegImport": "the opt-in ffmpeg rewrap policy, read at import; the fixtures import "
                      ".mov and .m4a files AVFoundation opens itself, and no screen shows it",
    "RCFFmpegPath": "the ffmpeg binary override, read only when a rewrap runs; none does",
    "RCRecordingFolder": "where a finished recording is written, read when one lands; the "
                         "recorder panel does not show it and nothing records",
    "RC_ASSEMBLYAI_KEY": "an environment variable, stripped from the child's environment at "
                         "launch",
    "RCDevAssistantSend": "a dev launch default that runs one assistant turn after launch "
                          "(DevAssistantLaunch.swift); no screen launches with it",
    "RCDevAssistantReport": "the report path beside RCDevAssistantSend; no screen launches "
                            "with it",
    "RCDevSyncHold": "a dev launch default that holds Synchronize Audio's background analysis "
                     "so a proof can act during it; no screen launches with it",
    "RCDevRampRenderHold": "a dev launch default that holds each speed-ramp audio render so "
                           "a proof can act while it is pending; no screen launches with it",
    "FrameJobScreenRecordingAsked": "whether the panel has put up the Screen Recording prompt "
                                   "once; read only by a press of Record, which no screen makes",
    "FrameJobInputMonitoringAsked": "whether the panel has asked for Input Monitoring once "
                                    "(spec §11 CU-62); read only by a press of Record with Record "
                                    "shortcuts on, which no screen makes",
    "RC_AGENT_SOCKET": "an environment variable, the agent server's socket path; each launch "
                       "here sets it to a scratch socket, and nothing on screen shows it",
    "RCWriteCatalog": "an argument-domain build step that writes the catalog snapshot and "
                      "exits before any window; no screen launches with it",
    "FrameJobGraphicPrefetchOff": "a measurement switch that draws every graphic on the "
                                 "compositor's queue alone; no screen shows it",
    "FrameJobGraphicKeepOff": "a measurement switch that keeps no graphic frame (spec §11 "
                             "G-37 (e)); no screen shows it",
    "FrameJobGraphicImageCacheOff": "a measurement switch that sets the engine's decoded-image "
                                   "cache's limit to 0 (spec §11 G-39 (d)); no screen shows it",
    "RCDevLookGalleryDump": "a dev launch default naming a folder the Look gallery writes "
                            "its thumbnails to (look_proof.py's G rows); no screen launches "
                            "with it",
    "RCCodecProbe": "an argument-domain switch that prints the bundled encoders' versions "
                    "for codecs_proof.py; no screen launches with it",
    "RCDevExportFault": "a dev launch default that puts a fault in an export's pumps "
                        "(spec §11 #378); no screen exports",
    "RCDevVerticalSaveFault": "a dev launch default naming the copy whose save "
                              "make_vertical_version fails (#460), read only with `path`; "
                              "no screen launches with it",
    "RCDevGraphicImportAccept": "a dev launch default with which the Import Graphic sheet "
                                "presses its own Import (spec §11 G-47); no screen launches "
                                "with it",
    "RCDevMatchAudioAccept": "a dev launch default with which the Match Audio sheet presses "
                             "its own Match (spec §11 AU-128); no screen launches with it",
    "RCDevAnalysisCanned": "a dev launch default with which a canned analysis marker is "
                           "honoured (spec §11 CJ-26); no screen launches with it",
    "RCDevCursorLoadHold": "a dev launch default that holds each cursor file's load "
                           "(CursorTracks.swift); no screen launches with it",
    "RCDevFrameReadFault": "a dev launch default that takes away a one-frame read's start "
                           "before a leading picture and sets its no-sample limit "
                           "(FrameSeek.swift, spec §11 #685); no screen launches with it",
    "RCDevRebuildHold": "a dev launch default that holds each preview rebuild's landing "
                        "(PlaybackRebuildLog.swift, spec §11 SW-4); no screen launches with it",
    "RCDevDerivedHidden": "a dev launch default with which new_project_from_range opens its "
                          "project without a window (spec §11 CJ-52); no screen launches with "
                          "it",
    "RCDevRetimeAccept": "a dev launch default with which the Retime Range sheet presses "
                         "its own Apply (spec §11 CU-90 (d)); no screen launches with it",
    "RCDevAutoZoomAccept": "a dev launch default with which the Auto Zoom sheet presses its "
                           "own Zoom (spec §11 CU-76); no screen launches with it",
    "FrameJobAutoZoomZoom": "Auto Zoom's remembered Zoom (spec §11 CU-76), written only when "
                            "the sheet's Zoom changes it; no screen shows the sheet",
    "FrameJobAutoZoomLead": "Auto Zoom's remembered Arrive (spec §11 CU-76); no screen shows "
                            "the sheet",
    "FrameJobAutoZoomStay": "Auto Zoom's remembered Stay (spec §11 CU-76); no screen shows "
                            "the sheet",
    "FrameJobAutoZoomFollow": "Auto Zoom's remembered Follow (spec §11 CU-76); no screen "
                              "shows the sheet",
    "FrameJobAutoZoomReplace": "Auto Zoom's remembered Replace (spec §11 CU-76); no screen "
                               "shows the sheet",
    "FrameJobAutoZoomMotionBlur": "Auto Zoom's remembered Motion blur (spec §11 CU-118 (d)), "
                                  "written only when the sheet's box changes it; no screen "
                                  "shows the sheet",
    "RCDevSpeedUpTypingAccept": "a dev launch default with which the Speed Up Typing sheet "
                                "presses its own Apply (spec §11 CU-93); no screen launches "
                                "with it",
    "FrameJobSpeedUpTypingRate": "Speed Up Typing's remembered Rate (spec §11 CU-93), written "
                                 "only when the sheet's Apply changes it; no screen shows the "
                                 "sheet",
    "FrameJobSpeedUpTypingShortest": "Speed Up Typing's remembered Shortest stretch (spec §11 "
                                     "CU-93); no screen shows the sheet",
    "FrameJobSpeedUpTypingKeepPitch": "Speed Up Typing's remembered Keep pitch (spec §11 "
                                      "CU-93); no screen shows the sheet",
    "RCDevSwitchSpeakerAccept": "a dev launch default with which the Switch by Speaker sheet "
                                "presses its own Switch (spec §11 SW-26 (b)); no screen launches "
                                "with it",
    "RCDevFollowAccept": "a dev launch default with which the Follow Subject sheet presses its "
                         "own Follow once it is first enabled (spec §11 VR-29 (h)); no screen "
                         "launches with it",
    "RCDevVerticalAccept": "a dev launch default with which the Make Vertical Version sheet "
                           "presses its own Make once it is first enabled (YES), or unticks "
                           "Make a copy first (in-place) (spec §11 VR-39 (h)); no screen "
                           "launches with it",
    "FrameJobAnalysisMergeOnly": "not a defaults key: the thread-dictionary mark "
                                 "AnalysisStore.publishCancelled sets around a cancelled job's "
                                 "publish (#435); nothing on screen reads it",
    "RCDevMeasureHandBackHold": "a dev launch default that holds the Measuring Sound sheet's "
                                "hand-back (spec §11 #546); no screen launches with it",
    "RCDevSaveHold": "a dev launch default that holds each save of a package after it is "
                     "written and before it is swapped in (spec §11 #429); no screen launches "
                     "with it",
}

# Filed layout defects, each named by its issue, and deliberate findings,
# each named by why. A problem's text is `views[problem.view].text`; an
# `overhang` key must equal the problem's `detail.overhang` exactly.
KNOWN = {
    # MediaPane.bar's doc comment: the Media pane's section bars are pinned
    # 10 pt past each side of the inset so the rule spans the panel; 10b's
    # prose names the three per capture.
    "deliberate: MediaPane.bar's 10 pt overhang": {
        "kind": "outside_superview", "class": "BarView", "overhang": [10, 0, 10, 0]},
    # AppKit's own caret, there while a field has the keys: `demo_prepare` makes
    # the window key, so 11d's find field shows one.
    "AppKit's caret, not the app's layout": {
        "kind": "ambiguous", "class": "NSTextInsertionIndicator"},
}

FIXTURES = {
    "empty": {"path": os.path.join(FIXTURE_DIR, "Empty.framejob"), "clips": []},
    "demo": {"path": os.path.join(FIXTURE_DIR, "Demo.framejob"),
             "clips": ["video", "text", "graphic", "shape", "tone"],
             "media": ["speech.mov", "toneA.m4a", "toneB.m4a"], "sound": ["video", "tone"]},
    # `demo`, with a cached filler transcript seeded for speech.mov
    # (`_seed_filler_transcript`), so Clip ▸ Remove Filler Words… is enabled
    # on the keyless instance (spec §11 CJ-12; screen 14b, #430).
    "fillers": {"path": os.path.join(FIXTURE_DIR, "Fillers.framejob"),
                "clips": ["video", "text", "graphic", "shape", "tone"],
                "media": ["speech.mov", "toneA.m4a", "toneB.m4a"], "sound": ["video", "tone"],
                "transcript": "speech.mov"},
    "animated": {"path": os.path.join(FIXTURE_DIR, "Animated.framejob"), "clips": ["graphic"]},
    "matte": {"path": os.path.join(FIXTURE_DIR, "Matte.framejob"),
              "clips": ["video", "window", "stray"], "media": ["speech.mov"],
              "sound": ["video"]},
    "adjust": {"path": os.path.join(FIXTURE_DIR, "Adjust.framejob"),
               "clips": ["video", "adjustment"], "media": ["speech.mov"], "sound": ["video"]},
    "look": {"path": os.path.join(FIXTURE_DIR, "Look.framejob"),
             "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
    "lut": {"path": os.path.join(FIXTURE_DIR, "Lut.framejob"),
            "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
    "wheels": {"path": os.path.join(FIXTURE_DIR, "Wheels.framejob"),
               "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
    "curves": {"path": os.path.join(FIXTURE_DIR, "Curves.framejob"),
               "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
    "qualifier": {"path": os.path.join(FIXTURE_DIR, "Qualifier.framejob"),
                  "clips": ["video", "adjustment"], "media": ["speech.mov"],
                  "sound": ["video"]},
    "ramp": {"path": os.path.join(FIXTURE_DIR, "Ramp.framejob"),
             "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
    "eq": {"path": os.path.join(FIXTURE_DIR, "Eq.framejob"),
           "clips": ["tone"], "media": ["toneA.m4a"], "sound": ["tone"]},
    "dynamics": {"path": os.path.join(FIXTURE_DIR, "Dynamics.framejob"),
                 "clips": ["tone"], "media": ["toneA.m4a"], "sound": ["tone"]},
    "cutout": {"path": os.path.join(FIXTURE_DIR, "Cutout.framejob"),
               "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
    "cutout_picture": {"path": os.path.join(FIXTURE_DIR, "CutoutPicture.framejob"),
                       "clips": ["picture"]},
    "layout": {"path": os.path.join(FIXTURE_DIR, "Layout.framejob"),
               "clips": ["screen", "camera"], "media": ["speech.mov"],
               "sound": ["screen", "camera"]},
    "stage": {"path": os.path.join(FIXTURE_DIR, "Stage.framejob"),
              "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
    # Road map "stage-3d" ST7: `stage` again at its own path, so 04d's armed aim mode reaches
    # no other screen.
    "stage_aim": {"path": os.path.join(FIXTURE_DIR, "StageAim.framejob"),
                  "clips": ["video"], "media": ["speech.mov"], "sound": ["video"]},
}
CANVAS = {"width": 960, "height": 540, "fps": [30, 1], "background": [0.0, 0.0, 0.0, 1.0],
          "fit_new_clips": True}
GRAPHIC_SOURCE = os.path.join(ROOT, "graphic", "tests", "graphics", "lower-third.js")


class LaunchError(RuntimeError):
    pass


class FixtureError(RuntimeError):
    pass


class ScreenError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# The instance.


def log_path(out, look=None):
    return os.path.join(out, "app.log" if look is None else f"app.{look}.log")


def home_path(out, look=None):
    """The instance's scratch home, inside the run's own folder: `log_path`'s
    naming, `<out>/home` or `<out>/home.<look>`."""
    return os.path.join(os.path.abspath(out), "home" if look is None else f"home.{look}")


def launch(app, out, look=None):
    """Start `app` with the pins, and with `look` as `-RCDevAppearance`, on a
    scratch socket and under a scratch home (`home_path`, removed and made
    bare first); answer the child and the socket it bound. Raises LaunchError
    when the socket's line is not in the log within 60 s."""
    os.makedirs(out, exist_ok=True)
    home = home_path(out, look)
    shutil.rmtree(home, ignore_errors=True)
    try:
        os.makedirs(home)
    except OSError as error:
        raise LaunchError(f"{home} could not be made bare: {error}")
    if os.listdir(home):
        raise LaunchError(f"{home} is not empty after it was rebuilt")
    secrets = os.path.join(os.path.dirname(os.path.abspath(out)), "secrets")
    shutil.rmtree(secrets, ignore_errors=True)
    os.makedirs(secrets)
    if os.listdir(secrets):
        raise LaunchError(f"{secrets} is not empty after it was rebuilt")
    spend = os.path.join(os.path.dirname(os.path.abspath(out)), "spend")
    shutil.rmtree(spend, ignore_errors=True)
    if os.path.exists(spend):
        raise LaunchError(f"{spend} is still there after it was removed")
    argv = [str(proof_app.executable(app)),
            "-ApplePersistenceIgnoreState", "YES",
            "-RCSecretFolder", secrets, "-RCSpendFolder", spend,
            "-RCAssemblyAIEndpoint", "http://127.0.0.1:9",
            "-NSRecentDocumentsLimit", "0"]
    for key, value in PINS:
        argv += [f"-{key}", value]
    if look is not None:
        argv += [f"-{APPEARANCE_KEY}", look]
    argv += [f"-{ANALYSIS_HOLD[0]}", ANALYSIS_HOLD[1]]
    argv += [f"-{CAPTURE_SCALE[0]}", CAPTURE_SCALE[1]]
    argv += [f"-{WINDOW_DRIVER[0]}", WINDOW_DRIVER[1]]
    socket_path = scratch_socket()
    env = bounded.child_env({"RC_AGENT_SOCKET": socket_path})
    env.pop("ANTHROPIC_API_KEY", None)
    # After `child_env`, so it REPLACES a scratch home the caller exported:
    # every launch here answers for its own.
    env["CFFIXED_USER_HOME"] = home
    log = log_path(out, look)
    handle = open(log, "w")
    try:
        child = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=handle,
                                 stderr=subprocess.STDOUT, start_new_session=True)
    finally:
        handle.close()
    SOCKETS[child.pid] = socket_path
    if wait_listening(log, socket_path, child=child, seconds=60):
        return child, socket_path
    exited = child.poll()
    stop(child)
    if exited is not None:
        raise LaunchError(f"the app exited ({exited}) before binding its socket; see {log}")
    raise LaunchError(f"no socket line in {log} after 60 s")


# pid -> the scratch socket its launch made, removed once that pid is stopped.
SOCKETS = {}


def stop(child):
    """terminate(), then kill() after 10 s — that pid only — and its scratch
    socket's folder removed."""
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
    remove_scratch(SOCKETS.pop(child.pid, None))


def parity_lines(out, look=None):
    path = log_path(out, look)
    if not os.path.exists(path):
        return [f"no {os.path.basename(path)}"]
    return [line.rstrip() for line in open(path, errors="replace") if "Frame Job: " in line]


# ---------------------------------------------------------------------------
# Fixtures.


def _project(mcp, path):
    return mcp.call("get_project", project=path)["project"]


def _call(mcp, tool, project, **arguments):
    return mcp.call_with(tool, dict(arguments, project=project))


def build_fixture(mcp, name):
    """Write the package, open it, run the ops, save it. Answers the package
    path and clip name → id. Raises FixtureError."""
    spec = FIXTURES[name]
    for medium in spec.get("media", []):
        if not os.path.exists(os.path.join(MEDIA, medium)):
            raise FixtureError(
                f"tools/proof/media/{medium} is missing — make it with tools/proof/README.md's "
                "recipe (its \"Running one\" section)")
    path = spec["path"]
    os.makedirs(FIXTURE_DIR, exist_ok=True)
    v2_snapshot.write_package(path, dict(CANVAS), [])
    ids = {}
    try:
        mcp.call("open_project", path=path)
        if name in ("demo", "fillers"):
            ids = _demo_ops(mcp, path)
        elif name == "animated":
            ids = _animated_ops(mcp, path)
        elif name == "matte":
            ids = _matte_ops(mcp, path)
        elif name == "adjust":
            ids = _adjust_ops(mcp, path)
        elif name == "look":
            ids = _look_ops(mcp, path)
        elif name == "lut":
            ids = _lut_ops(mcp, path)
        elif name == "wheels":
            ids = _wheels_ops(mcp, path)
        elif name == "curves":
            ids = _curves_ops(mcp, path)
        elif name == "qualifier":
            ids = _qualifier_ops(mcp, path)
        elif name == "ramp":
            ids = _ramp_ops(mcp, path)
        elif name == "eq":
            ids = _eq_ops(mcp, path)
        elif name == "dynamics":
            ids = _dynamics_ops(mcp, path)
        elif name == "cutout":
            ids = _cutout_ops(mcp, path)
        elif name == "layout":
            ids = _layout_ops(mcp, path)
        elif name == "cutout_picture":
            ids = _cutout_picture_ops(mcp, path)
        elif name in ("stage", "stage_aim"):
            ids = _stage_ops(mcp, path)
        mcp.call("save_project", project=path)
    except ToolError as error:
        raise FixtureError(f"building {name}: {error}") from error
    return path, ids


def wait_for_peaks(mcp, path, clips, within=60):
    """Poll `detect_silence` in level mode (read-only: no undo step, no
    selection change) every 0.5 s until its answer names no `pending_peaks`,
    so the timeline draws every sound clip's waveform band. Answers
    `(polls, ms)`. Raises FixtureError after `within` s."""
    started = time.monotonic()
    polls = 0
    while True:
        polls += 1
        answer = mcp.call("detect_silence", project=path, clips=clips, mode="level")
        pending = answer.get("pending_peaks") if isinstance(answer, dict) else None
        if not pending:
            return polls, int((time.monotonic() - started) * 1000)
        if time.monotonic() - started > within:
            raise FixtureError(f"{len(pending)} media still pending_peaks after {within} s")
        time.sleep(0.5)


# The seeded transcript's words, in AssemblyAI's milliseconds: one run of
# fillers (2450–2950 ms) between plain words, inside speech.mov's 5.2 s.
FILLER_WORDS = [
    {"text": "Hello", "start": 600, "end": 1120, "confidence": 0.98, "speaker": None},
    {"text": "there", "start": 1180, "end": 1600, "confidence": 0.96, "speaker": None},
    {"text": "everyone", "start": 1700, "end": 2400, "confidence": 0.91, "speaker": None},
    {"text": "um,", "start": 2450, "end": 2600, "confidence": 0.71, "speaker": None},
    {"text": "Uh", "start": 2650, "end": 2750, "confidence": 0.69, "speaker": None},
    {"text": "er", "start": 2800, "end": 2950, "confidence": 0.64, "speaker": None},
    {"text": "welcome", "start": 3000, "end": 3600, "confidence": 0.93, "speaker": None},
    {"text": "back", "start": 3700, "end": 4100, "confidence": 0.95, "speaker": None},
]


def _seed_filler_transcript(mcp, path, name):
    """Write a cached AssemblyAI transcript with filler words for the media
    whose file is `name`, into the open package's `cache/transcripts/`: the
    file (`MediaTranscript.Header`'s keys and `words`) and its marker
    (`TranscriptStamp`), which serves filler removal for the file as it is
    now (`FillerDetector.transcriptFile`). The marker's request is the file's
    own `requested`, so the two cannot differ. Never creates `cache/`: the app
    made it for the fixture's caches, and making it from outside would move
    the package's date under the open document. Answers the media's id.
    Raises FixtureError."""
    media = [m for m in _project(mcp, path)["media"]
             if os.path.basename(m.get("path") or "") == name]
    if len(media) != 1:
        raise FixtureError(f"seeding the filler transcript: {len(media)} media named {name}, "
                           "not 1")
    medium = media[0]
    source = medium["path"]
    cache = os.path.join(path, "cache")
    if not os.path.isdir(cache):
        raise FixtureError(f"seeding the filler transcript: {cache} is not there after the "
                           "fixture's caches were waited for")
    try:
        stat = os.stat(source)
    except OSError as error:
        raise FixtureError(f"seeding the filler transcript: {source}: {error}") from error
    requested = {"disfluencies": True, "keyterms_prompt": [], "language_code": None,
                 "speaker_labels": False, "speech_models": ["universal-3-5-pro"]}
    seconds = medium["duration"] / SECOND
    document = {
        "audio_duration": int(seconds) + (0 if seconds == int(seconds) else 1),
        "audio_track_start_ms": 0, "extracted_seconds": seconds,
        "fetched_at": "2026-01-01T00:00:00Z", "language_code": "en_us",
        "language_confidence": 0.99, "provider": "assemblyai",
        # True, so nothing lists it for a DELETE at AssemblyAI (R6-4).
        "remote_deleted": True, "requested": requested,
        "speech_model_used": requested["speech_models"][0],
        "transcript_id": "t_screens_fillers", "uploaded_format": "flac",
        "words": FILLER_WORDS,
    }
    marker = {
        # Swift's `.rounded()` is half away from zero; Python's `round` is not.
        "source": {"size": stat.st_size, "modified": int(stat.st_mtime + 0.5),
                   "duration": medium["duration"], "hasAudio": True},
        "provider": document["provider"],
        "speech_models": requested["speech_models"],
        "language_code": requested["language_code"],
        "speaker_labels": requested["speaker_labels"],
        "keyterms_prompt": requested["keyterms_prompt"],
        "disfluencies": requested["disfluencies"],
    }
    folder = os.path.join(cache, "transcripts")
    try:
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"{medium['id']}.json"), "w") as handle:
            json.dump(document, handle, sort_keys=True)
        with open(os.path.join(folder, f"{medium['id']}.complete.json"), "w") as handle:
            json.dump(marker, handle, sort_keys=True)
    except OSError as error:
        raise FixtureError(f"seeding the filler transcript: {error}") from error
    return medium["id"]


def _demo_ops(mcp, path):
    _call(mcp, "set_track", path, track=1, name="Video")
    for track in ("Titles", "Graphics", "Shapes", "Music"):
        _call(mcp, "add_track", path, name=track)
    tracks = {t["name"]: t["id"] for t in _project(mcp, path)["tracks"]}

    def clip_on(track):
        clips = [c for c in _project(mcp, path)["clips"] if c["track"] == tracks[track]]
        if len(clips) != 1:
            raise FixtureError(f"building demo: track {track} holds {len(clips)} clips, not 1")
        return clips[0]["id"]

    ids = {}
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=tracks["Video"], at=0)
    ids["video"] = clip_on("Video")
    _call(mcp, "add_text_clip", path, track=tracks["Titles"], at=0, duration=5 * SECOND,
          text="Frame Job")
    ids["text"] = clip_on("Titles")
    with open(GRAPHIC_SOURCE) as handle:
        source = handle.read()
    # An earlier text first (the source plus one trailing comment line), so
    # `demo` holds one kept version of lower-third — what File ▸ Restore
    # Graphic Version…'s sheet lists (15d). The second write is the module.
    earlier = source + ("" if source.endswith("\n") else "\n") + "// an earlier version\n"
    _call(mcp, "write_graphic", path, name="lower-third", source=earlier)
    wrote = _call(mcp, "write_graphic", path, name="lower-third", source=source)
    if isinstance(wrote, dict) and wrote.get("ok") is False:
        raise FixtureError(f"building demo: lower-third.js did not compile: {wrote}")
    deadline = time.monotonic() + 5
    while True:
        try:
            _call(mcp, "add_graphic_clip", path, name="lower-third", track=tracks["Graphics"],
                  at=0)
            break
        except ToolError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.2)
    ids["graphic"] = clip_on("Graphics")
    _call(mcp, "add_shape_clip", path, track=tracks["Shapes"], at=0, duration=5 * SECOND,
          shape="ellipse")
    ids["shape"] = clip_on("Shapes")
    tone = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "toneA.m4a"))
    _call(mcp, "add_clip", path, media=_media_id(tone), track=tracks["Music"], at=0)
    ids["tone"] = clip_on("Music")
    # Imported last, so every earlier media and clip id is unchanged.
    _media_id(_call(mcp, "import_media", path, path=os.path.join(MEDIA, "toneB.m4a")))
    return ids


def _animated_ops(mcp, path):
    """Issue batch B87 phase 3 (#239, G-34 (l)): `lower-third` on one track,
    "Graphics", with one action at CLIP 1–3 s whose end keys a number, a
    colour and a boolean — the Graphic tab under a selected action (07b)."""
    _call(mcp, "set_track", path, track=1, name="Graphics")
    with open(GRAPHIC_SOURCE) as handle:
        source = handle.read()
    wrote = _call(mcp, "write_graphic", path, name="lower-third", source=source)
    if isinstance(wrote, dict) and wrote.get("ok") is False:
        raise FixtureError(f"building animated: lower-third.js did not compile: {wrote}")
    deadline = time.monotonic() + 5
    while True:
        try:
            _call(mcp, "add_graphic_clip", path, name="lower-third", track=1, at=0)
            break
        except ToolError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.2)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building animated: {len(clips)} clips, not 1")
    clip = clips[0]["id"]
    added = _call(mcp, "add_action", path, clip=clip, at=600000, duration=1200000)
    actions = added.get("new_actions") if isinstance(added, dict) else None
    if not actions:
        raise FixtureError(f"building animated: add_action answered no new_actions: {added}")
    _call(mcp, "set_action_end", path, clip=clip, action=actions[0], patch={
        "graphic": {"props": {"size": 96, "accent": "#2d7ff9", "boxed": False}}})
    return {"graphic": clip}


def _matte_ops(mcp, path):
    """Mattes MT4 (#240, spec §11 MT-7): back to front "Video" (`speech.mov`),
    "Window" (a white-filled rectangle, an `alpha` matte that cuts Video) and "Stray" (a
    text clip, a `luma_inverted` matte with a matte behind it, so it cuts
    nothing) — both header tags, both lanes and the Clip tab's note (10c)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    for track in ("Window", "Stray"):
        _call(mcp, "add_track", path, name=track)
    tracks = {t["name"]: t["id"] for t in _project(mcp, path)["tracks"]}

    def clip_on(track):
        clips = [c for c in _project(mcp, path)["clips"] if c["track"] == tracks[track]]
        if len(clips) != 1:
            raise FixtureError(f"building matte: track {track} holds {len(clips)} clips, not 1")
        return clips[0]["id"]

    ids = {}
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=tracks["Video"], at=0)
    ids["video"] = clip_on("Video")
    _call(mcp, "add_shape_clip", path, track=tracks["Window"], at=0, duration=5 * SECOND,
          shape="rectangle")
    ids["window"] = clip_on("Window")
    # Filled, so the preview shows the video through a solid window.
    _call(mcp, "set_shape", path, clips=[ids["window"]], patch={"fill": [1.0, 1.0, 1.0, 1.0]})
    _call(mcp, "add_text_clip", path, track=tracks["Stray"], at=0, duration=5 * SECOND,
          text="Frame Job")
    ids["stray"] = clip_on("Stray")
    _call(mcp, "set_track", path, track=tracks["Window"], matte="alpha")
    _call(mcp, "set_track", path, track=tracks["Stray"], matte="luma_inverted")
    return ids


def _adjust_ops(mcp, path):
    """Grading GR4b (spec §11 GR-6): back to front "Video" (`speech.mov`) and
    "Adjustment" (an adjustment clip over 0–5 s at saturation −1 and opacity
    0.75, so the preview shows the video three-quarters grey) — the Color tab an
    adjustment clip gets (05c)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    _call(mcp, "add_track", path, name="Adjustment")
    tracks = {t["name"]: t["id"] for t in _project(mcp, path)["tracks"]}

    def clip_on(track):
        clips = [c for c in _project(mcp, path)["clips"] if c["track"] == tracks[track]]
        if len(clips) != 1:
            raise FixtureError(f"building adjust: track {track} holds {len(clips)} clips, not 1")
        return clips[0]["id"]

    ids = {}
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=tracks["Video"], at=0)
    ids["video"] = clip_on("Video")
    _call(mcp, "add_adjustment_clip", path, track=tracks["Adjustment"], at=0,
          duration=5 * SECOND)
    ids["adjustment"] = clip_on("Adjustment")
    _call(mcp, "set_video", path, clips=[ids["adjustment"]],
          patch={"color": {"saturation": -1.0}, "opacity": 0.75})
    return ids


def _look_ops(mcp, path):
    """Grading GR5b (spec §11 GR-7): one track, "Video", holding `speech.mov`
    at 0 with the look `{teal_orange, 0.8}` — the Look section's gallery,
    its outline and its Amount row (05d)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building look: the project holds {len(clips)} clips, not 1")
    ids = {"video": clips[0]["id"]}
    _call(mcp, "set_video", path, clips=[ids["video"]],
          patch={"look": {"kind": "teal_orange", "amount": 0.8}})
    return ids


def _ramp_ops(mcp, path):
    """Speed ramps SR5 (spec §11 SR-21): one track, "Video", holding `speech.mov`
    at 0 cut to 2 s, with one action at clip 0.5–1.5 s whose end names `speed`
    ×2 — a speed ramp, so the Clip tab's Speed section under the selected
    action shows Rate keyed at its end (10d)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building ramp: the project holds {len(clips)} clips, not 1")
    ids = {"video": clips[0]["id"]}
    _call(mcp, "trim_end", path, clip=ids["video"], to=2 * SECOND)
    added = _call(mcp, "add_action", path, clip=ids["video"], at=SECOND // 2, duration=SECOND)
    actions = added.get("new_actions") if isinstance(added, dict) else None
    if not actions:
        raise FixtureError(f"building ramp: add_action answered no new_actions: {added}")
    _call(mcp, "set_action_end", path, clip=ids["video"], action=actions[0],
          patch={"speed": 2})
    return ids


def _cutout_ops(mcp, path):
    """Road map "creator-jobs" CO3 (spec §11 CO-30): one track, "Video",
    holding `speech.mov` at 0 with Remove Background on (`set_video {cutout:
    {}}`) — the Picture sub-tab's Background section, its rows and its Status,
    which reads "Analyzing 0 %" under the launches' analysis hold (05i)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building cutout: the project holds {len(clips)} clips, not 1")
    ids = {"video": clips[0]["id"]}
    _call(mcp, "set_video", path, clips=[ids["video"]], patch={"cutout": {}})
    return ids


def _stage_ops(mcp, path):
    """Road map "stage-3d" ST2 (spec §11 ST-15): one track, "Video", holding `speech.mov` at 0
    filmed in 3D (`set_video {stage: {…}}`, tilt 20, turn −25, framing 1.3) — the Picture
    sub-tab's 3D Camera section with its rows enabled and the filmed card in the preview
    (05l)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building stage: the project holds {len(clips)} clips, not 1")
    ids = {"video": clips[0]["id"]}
    _call(mcp, "set_video", path, clips=[ids["video"]],
          patch={"stage": {"tilt": 20, "turn": -25, "framing": 1.3}})
    return ids


def _picture_png(path, width=320, height=180):
    """A `width` × `height` 8-bit RGB PNG at `path`: a red-to-blue ramp across, green down,
    written with `zlib` and `struct`."""
    rows = b"".join(
        b"\x00" + bytes(v for x in range(width)
                        for v in (x * 255 // (width - 1), y * 255 // (height - 1),
                                  255 - x * 255 // (width - 1)))
        for y in range(height))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with open(path, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def _cutout_picture_ops(mcp, path):
    """Road map "creator-jobs" CO10b (spec §11 CO-108): one track, "Picture", holding a
    320 × 180 RGB PNG written into `FIXTURE_DIR`, with Remove Background on and its subject
    the foreground (`set_video {cutout: {subject: "foreground"}}`) — the Background section's
    Subject pop-up and its Status, which reads "Analyzing 0 %" under the launches' analysis
    hold (05k)."""
    picture = os.path.join(FIXTURE_DIR, "picture.png")
    _picture_png(picture)
    _call(mcp, "set_track", path, track=1, name="Picture")
    image = _call(mcp, "import_media", path, path=picture)
    _call(mcp, "add_clip", path, media=_media_id(image), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(
            f"building cutout_picture: the project holds {len(clips)} clips, not 1")
    ids = {"picture": clips[0]["id"]}
    _call(mcp, "set_video", path, clips=[ids["picture"]],
          patch={"cutout": {"subject": "foreground"}})
    return ids


def _layout_ops(mcp, path):
    """Road map "creator-jobs" CO7 (spec §11 CO-71, CO-72): back to front "Screen" and
    "Camera", each holding `speech.mov` at 0; the screen zooms at its 1 s (`add_zoom_action`,
    1 s long), so Clip ▸ Camera Layout ▸ Side by Side at 0.5 s with the camera selected is
    refused for the zoom and offers Nest and Switch (15g); the camera's Picture sub-tab shows
    the Layout section (05j)."""
    _call(mcp, "set_track", path, track=1, name="Screen")
    _call(mcp, "add_track", path, name="Camera")
    tracks = {t["name"]: t["id"] for t in _project(mcp, path)["tracks"]}
    ids = {}
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    for name, track in (("screen", "Screen"), ("camera", "Camera")):
        _call(mcp, "add_clip", path, media=_media_id(video), track=tracks[track], at=0)
        clips = [c for c in _project(mcp, path)["clips"] if c["track"] == tracks[track]]
        if len(clips) != 1:
            raise FixtureError(f"building layout: track {track} holds {len(clips)} clips, not 1")
        ids[name] = clips[0]["id"]
    _call(mcp, "add_zoom_action", path, clip=ids["screen"], at=SECOND,
          region={"x": 0, "y": 0, "width": 320, "height": 180})
    return ids


def _eq_ops(mcp, path):
    """Road map "audio" AP3 (spec §11 AU-32..AU-34, AU-38): one track, "Music",
    holding `toneA.m4a` at 0 with Rumble Cut and Presence (high_pass {80, 24},
    band_3 {4000, +3, 1}), the hum notch at its defaults (60 Hz × 4, 30 dB) and
    the left channel picked — the EQ section's curve, its slots and its summary
    (09b)."""
    _call(mcp, "set_track", path, track=1, name="Music")
    tone = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "toneA.m4a"))
    _call(mcp, "add_clip", path, media=_media_id(tone), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building eq: the project holds {len(clips)} clips, not 1")
    ids = {"tone": clips[0]["id"]}
    _call(mcp, "set_audio", path, clips=[ids["tone"]],
          patch={"eq": {"high_pass": {"frequency": 80, "slope": 24},
                        "band_3": {"frequency": 4000, "gain_db": 3, "q": 1}},
                 "hum": {}, "channels": "left"})
    return ids


def _dynamics_ops(mcp, path):
    """Road map "audio" AP4 (spec §11 AU-43, AU-45, AU-48): one track, "Music",
    holding `toneA.m4a` at 0 with the gate and the de-esser at their defaults —
    the Gate and De-esser sections' rows and Status read-outs (09c). Waits up
    to 60 s for the media's loudness cache, so the read-outs show the measured
    threshold rather than the wait."""
    _call(mcp, "set_track", path, track=1, name="Music")
    tone = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "toneA.m4a"))
    _call(mcp, "add_clip", path, media=_media_id(tone), track=1, at=0)
    marker = os.path.join(path, "cache", "loudness", f"{_media_id(tone)}.complete.json")
    deadline = time.monotonic() + 60
    while not os.path.exists(marker):
        if time.monotonic() > deadline:
            raise FixtureError("building dynamics: toneA.m4a's loudness cache was never written")
        time.sleep(0.1)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building dynamics: the project holds {len(clips)} clips, not 1")
    ids = {"tone": clips[0]["id"]}
    _call(mcp, "set_audio", path, clips=[ids["tone"]], patch={"gate": {}, "de_esser": {}})
    return ids


def _wheels_ops(mcp, path):
    """Grading-2 G2-2 (spec §11 GR-11): one track, "Video", holding `speech.mov`
    at 0 with lift pushed toward red-orange (x 0.3, y 0.2) at master 0.1 and gain
    at master 0.2 — the Wheels section's pucks and strips off their rests (05f)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building wheels: the project holds {len(clips)} clips, not 1")
    ids = {"video": clips[0]["id"]}
    _call(mcp, "set_video", path, clips=[ids["video"]],
          patch={"wheels": {"lift": {"x": 0.3, "y": 0.2, "master": 0.1},
                            "gain": {"master": 0.2}}})
    return ids


def _curves_ops(mcp, path):
    """Grading-2 G2-3 (spec §11 GR-12): one track, "Video", holding `speech.mov`
    at 0 with an S-curve on master and red's shadows lifted — the Curves
    section's plot with its points, a faint red curve behind and two channel
    dots (05g)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building curves: the project holds {len(clips)} clips, not 1")
    ids = {"video": clips[0]["id"]}
    _call(mcp, "set_video", path, clips=[ids["video"]],
          patch={"curves": {"master": [[0, 0], [0.25, 0.18], [0.75, 0.84], [1, 1]],
                            "red": [[0, 0.08], [0.5, 0.52], [1, 1]]}})
    return ids


def _qualifier_ops(mcp, path):
    """Grading-2 G2-4 (spec §11 GR-13): `adjust`'s two tracks, the adjustment
    clip at saturation −1 and full strength with a qualifier — hue {25, 30, 15}
    and saturation {0.15, 1, 0.05}, luma off — so only the card's warm,
    saturated pixels go grey: the Qualifier section with two ranges on (05h)."""
    ids = _adjust_ops(mcp, path)
    _call(mcp, "set_video", path, clips=[ids["adjustment"]],
          patch={"opacity": 1.0,
                 "qualifier": {"hue": {"center": 25, "width": 30, "softness": 15},
                               "saturation": {"low": 0.15, "high": 1, "softness": 0.05}}})
    return ids


def _cube(path, function):
    """A size-2 `.cube` file written here (the Concat rule): `function(r, g,
    b)` at each lattice point, red fastest, six decimals."""
    rows = [" ".join(f"{v:.6f}" for v in function(r, g, b))
            for b in (0, 1) for g in (0, 1) for r in (0, 1)]
    with open(path, "w") as handle:
        handle.write("LUT_3D_SIZE 2\n" + "\n".join(rows) + "\n")


def _lut_ops(mcp, path):
    """Grading GR6b (spec §11 GR-8 [b]): `look`'s one track, "Video", holding
    `speech.mov` at 0, then two script-written size-2 LUTs imported after it,
    "Warm Print.cube" and "Bleach.cube", and the clip's look `{lut, Warm
    Print, 0.8}` — the Look section's Imported group, its outline and Import
    LUT… (05e)."""
    _call(mcp, "set_track", path, track=1, name="Video")
    video = _call(mcp, "import_media", path, path=os.path.join(MEDIA, "speech.mov"))
    _call(mcp, "add_clip", path, media=_media_id(video), track=1, at=0)
    clips = _project(mcp, path)["clips"]
    if len(clips) != 1:
        raise FixtureError(f"building lut: the project holds {len(clips)} clips, not 1")
    ids = {"video": clips[0]["id"]}
    warm = os.path.join(FIXTURE_DIR, "Warm Print.cube")
    bleach = os.path.join(FIXTURE_DIR, "Bleach.cube")
    _cube(warm, lambda r, g, b: (0.1 + 0.9 * r, 0.04 + 0.9 * g, 0.8 * b))
    _cube(bleach, lambda r, g, b: tuple(0.5 * c + (r + g + b) / 6 for c in (r, g, b)))
    lut = _media_id(_call(mcp, "import_media", path, path=warm))
    _media_id(_call(mcp, "import_media", path, path=bleach))
    _call(mcp, "set_video", path, clips=[ids["video"]],
          patch={"look": {"kind": "lut", "media": lut, "amount": 0.8}})
    return ids


def _media_id(answer):
    media = answer.get("media") if isinstance(answer, dict) else None
    if isinstance(media, dict):
        return media["id"]
    if isinstance(media, int):
        return media
    raise FixtureError(f"import_media answered no media id: {answer}")


# ---------------------------------------------------------------------------
# Screen files.


def read_screen(path):
    """(front block, prose). Raises ScreenError("front block: …")."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is None or lines[first].strip() != "```json screen":
        raise ScreenError("front block: the first non-blank line is not ```json screen")
    end = next((i for i in range(first + 1, len(lines)) if lines[i] == "```"), None)
    if end is None:
        raise ScreenError("front block: no closing ``` line")
    try:
        front = json.loads("\n".join(lines[first + 1:end]))
    except json.JSONDecodeError as error:
        raise ScreenError(f"front block: not JSON — {error}") from error
    if not isinstance(front, dict):
        raise ScreenError("front block: not a JSON object")
    return front, "\n".join(lines[end + 1:]).strip()


def clip_names(value):
    """Every `$clip:<name>` anywhere in a JSON value."""
    if isinstance(value, str):
        return [value[6:]] if value.startswith("$clip:") else []
    if isinstance(value, list):
        return [n for item in value for n in clip_names(item)]
    if isinstance(value, dict):
        return [n for item in value.values() for n in clip_names(item)]
    return []


def substitute(value, ids):
    if isinstance(value, str) and value.startswith("$clip:"):
        return ids[value[6:]]
    if isinstance(value, list):
        return [substitute(item, ids) for item in value]
    if isinstance(value, dict):
        return {k: substitute(v, ids) for k, v in value.items()}
    return value


def validate(front, menu, last):
    """Every check a screen's front block must pass before anything runs.
    `menu` is the startup listing's leaves by path tuple; `last` whether this
    screen is the run's last. Raises ScreenError("front block: …")."""
    def bad(text):
        raise ScreenError(f"front block: {text}")

    unknown = sorted(set(front) - FRONT_KEYS)
    if unknown:
        bad(f"unknown key {unknown[0]!r}")
    if not isinstance(front.get("title"), str) or not front.get("title"):
        bad("title is required and must be a string")
    skip = front.get("skip")
    if skip is not None and not isinstance(skip, str):
        bad("skip must be a string (the reason)")
    if skip:
        return
    if "project" not in front:
        bad("project is required (null, \"empty\" or \"demo\")")
    project = front["project"]
    if project is not None and project not in FIXTURES:
        bad(f"project {project!r} is not null, \"empty\" or \"demo\"")
    known_clips = FIXTURES[project]["clips"] if project else []

    def steps(key):
        value = front.get(key, [])
        if not isinstance(value, list):
            bad(f"{key} must be a list")
        for n, step in enumerate(value):
            where = f"{key}[{n}]"
            if not isinstance(step, dict):
                bad(f"{where} is not an object")
            extra = sorted(set(step) - STEP_KEYS)
            if extra:
                bad(f"{where} has unknown key {extra[0]!r}")
            call = step.get("call")
            if call not in STEP_TOOLS:
                bad(f"{where} calls {call!r}, which is not one of {', '.join(STEP_TOOLS)}")
            args = step.get("args", {})
            if not isinstance(args, dict):
                bad(f"{where}.args is not an object")
            if "project" in args:
                bad(f"{where} names its own project; screens.py adds the fixture's")
            for name in clip_names(args):
                if name not in known_clips:
                    bad(f"{where} names $clip:{name}, which the "
                        f"{project or 'no-project'} fixture does not have")
            if "until_absent" in step:
                if not isinstance(step["until_absent"], str):
                    bad(f"{where}.until_absent must be a key name")
                if not isinstance(step.get("within"), (int, float)):
                    bad(f"{where}.until_absent needs within, in seconds")
            elif "within" in step:
                bad(f"{where}.within needs until_absent")
            if call == "perform_menu_item":
                path = args.get("path")
                if not isinstance(path, list) or not all(isinstance(t, str) for t in path):
                    bad(f"{where}.path must be a list of titles")
                leaf = menu.get(tuple(path))
                if leaf is None:
                    bad(f"{where}: {' ▸ '.join(path)} is not a menu leaf")
                if (leaf.get("verdict") not in ("sheet", "window")
                        and leaf.get("selector") not in VIEW_SELECTORS):
                    bad(f"{where}: {' ▸ '.join(path)} has verdict {leaf.get('verdict')!r}, "
                        "not sheet or window, and is not one of the view toggles "
                        f"{', '.join(VIEW_SELECTORS)}")
                if leaf.get("selector") == "newRecording:" or path == NEW_RECORDING:
                    if path != NEW_RECORDING or key != "steps" or not last:
                        bad("New Recording… must be the last screen run")

    steps("steps")
    steps("after")
    # The recorder screen's instance is stopped straight after its captures,
    # so an `after` step there would run against a dead instance. It stays
    # last and stopped: an instance active when New Recording… runs still
    # gets a key panel with Record on Return (#137's decision), and the
    # script cannot hold its child inactive.
    if any(isinstance(s, dict) and s.get("call") == "perform_menu_item"
           and (s.get("args") or {}).get("path") == NEW_RECORDING
           for s in front.get("steps", []) or []) and front.get("after"):
        bad("the New Recording… screen cannot have after steps")
    captures = front.get("captures", [])
    if not isinstance(captures, list) or not captures:
        bad("captures must be a non-empty list")
    names = set()
    for n, cap in enumerate(captures):
        where = f"captures[{n}]"
        if not isinstance(cap, dict) or set(cap) - {"name", "window", "view"}:
            bad(f"{where} must be {{name, window, view?}}")
        name = cap.get("name")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9-]+", name) or name in names:
            bad(f"{where}.name must be a unique [a-z0-9-]+ name")
        names.add(name)
        if cap.get("window") not in WINDOWS:
            bad(f"{where}.window must be one of {', '.join(WINDOWS)}")
        if "view" in cap:
            if cap["window"] != "editor":
                bad(f"{where}.view is for window editor only")
            if cap["view"] not in REGIONS:
                bad(f"{where}.view must be one of {', '.join(REGIONS)}")
        if cap["window"] in ("editor", "sheet") and project is None:
            bad(f"{where}: window {cap['window']} needs a project")
    expect = front.get("expect", [])
    if not isinstance(expect, list):
        bad("expect must be a list")
    for n, item in enumerate(expect):
        where = f"expect[{n}]"
        if not isinstance(item, dict) or item.get("capture") not in names:
            bad(f"{where}.capture must name a capture")
        tests = set(item) - {"capture"}
        if len(tests) != 1 or not tests <= {"visible_text", "no_visible_text"}:
            bad(f"{where} needs exactly one of visible_text, no_visible_text")
        if not isinstance(item[tests.pop()], str):
            bad(f"{where}'s text must be a string")


# ---------------------------------------------------------------------------
# The run.


class Run:
    def __init__(self, args):
        self.args = args
        self.out = args.out
        self.rows = []
        self.states = {}
        self.new_problems = []
        self.results = []
        self.records = {}
        self.looks = {}
        self.recorder_ms = {}
        self.recorder_facts = {}
        self.recorder_before = {}
        self.child = None
        self.begin(None)

    def begin(self, look):
        """A fresh instance's state, for `look`."""
        self.look = look
        self.fixtures = {}
        self.blocked = None
        self.mcp = None
        self.p3 = None

    def score(self, rid, state, reason, extra=None):
        self.states[rid] = state
        self.rows.append(dict({"id": rid, "state": state, "reason": reason}, **(extra or {})))
        print(f"{rid} {state} — {reason}", flush=True)

    def call(self, tool, arguments):
        return self.mcp.call_with(tool, arguments)

    def snap(self, arguments):
        answer = v2_snapshot.snap(self.mcp, **arguments)
        v2_snapshot.captures.clear()
        answer.pop("_image", None)
        answer.pop("_bytes", None)
        return answer

    # -- P rows ------------------------------------------------------------

    def row_p1(self, look):
        self.begin(look)
        rid = f"P1.{look}"
        notes, ok = [], True
        try:
            self.child, bound = launch(self.args.app, self.out, look)
        except LaunchError as error:
            self.score(rid, "fail", f"launch: {error}")
            return f"launch: {error}"
        print(f"app: pid {self.child.pid} socket {bound}", flush=True)
        try:
            self.mcp = MCP(bound, timeout=180)
            deadline = time.monotonic() + 15
            welcome = False
            while time.monotonic() < deadline and not welcome:
                listing = self.snap({})
                welcome = any(w.get("kind") == "welcome" for w in listing.get("windows", []))
                if not welcome:
                    time.sleep(0.25)
            tools = self.mcp.tools()
        except (OSError, RuntimeError) as error:
            self.score(rid, "fail", f"MCP: {error}")
            return f"MCP: {error}"
        alive = self.child.poll() is None
        parity = parity_lines(self.out, look)
        marker = dev_marker_count(log_path(self.out, look))
        missing = [n for n in DEV_TOOLS if n not in tools]
        home = home_path(self.out, look)
        homed = os.path.isdir(os.path.join(home, "Library", "Application Support"))
        ok = (alive and welcome and homed and not parity and not missing
              and marker == len(DEV_TOOLS))
        notes = [f"pid {self.child.pid} alive {alive}", f"socket {bound}",
                 f"scratch home {home} took (its Library/Application Support is a directory) "
                 f"{homed}",
                 f"welcome {welcome}", f"`Frame Job: ` lines {len(parity)}",
                 f"dev tools missing {missing}", f"marker count {marker} (want {len(DEV_TOOLS)})"]
        self.score(rid, "pass" if ok else "fail", "; ".join(notes))
        return None if ok else "; ".join(notes)

    def row_p2(self):
        declared = set()
        literals = set()
        for name in sorted(os.listdir(SOURCES)):
            if not name.endswith(".swift"):
                continue
            text = open(os.path.join(SOURCES, name), encoding="utf-8").read()
            declared |= set(re.findall(r'id: "([a-z]+\.[a-zA-Z._]+)", title:', text))
            literals |= set(re.findall(r'static let \w*Key = "((?:FrameJob|RC)[^"]*)"', text))
        pinned = {key for key, _ in PINS} | {APPEARANCE_KEY, ANALYSIS_HOLD[0],
                                               CAPTURE_SCALE[0], WINDOW_DRIVER[0]}
        problems = []
        if declared != set(SECTIONS):
            problems.append(f"sections in app/Sources but not SECTIONS "
                            f"{sorted(declared - set(SECTIONS))}, in SECTIONS but not app/Sources "
                            f"{sorted(set(SECTIONS) - declared)}")
        uncovered = sorted(k for k in literals if k not in pinned and k not in NOT_SHOWN)
        if uncovered:
            problems.append(f"keys neither pinned nor in NOT_SHOWN {uncovered}")
        stale = sorted(k for k in NOT_SHOWN if k not in literals)
        if stale:
            problems.append(f"NOT_SHOWN keys that are no such literal {stale}")
        self.score("P2", "fail" if problems else "pass",
                   "; ".join(problems) or f"{len(declared)} section ids pinned; {len(literals)} "
                   f"key literals: {len(literals & pinned)} pinned (one, {APPEARANCE_KEY}, "
                   f"per look), {len(literals & set(NOT_SHOWN))} not shown")

    def row_p3(self):
        alive = self.child is not None and self.child.poll() is None
        parity = parity_lines(self.out, self.look)
        self.p3 = (alive and not parity,
                   f"child alive {alive}; `Frame Job: ` lines {len(parity)}"
                   + (f" ({parity[0][:120]})" if parity else ""))

    def finish(self):
        """P3's reading, then the child stopped, then P3 scored."""
        if self.p3 is None:
            self.row_p3()
        if self.child is not None:
            stop(self.child)
        ok, reason = self.p3
        self.score(f"P3.{self.look}", "pass" if ok else "fail", reason)

    # -- screens -----------------------------------------------------------

    def fixture(self, name):
        if name not in self.fixtures:
            try:
                path, ids = build_fixture(self.mcp, name)
                sound = FIXTURES[name].get("sound")
                if sound:
                    polls, ms = wait_for_peaks(self.mcp, path, [ids[c] for c in sound])
                    print(f"fixture {name}: peaks cached after {polls} poll(s), {ms} ms",
                          flush=True)
                transcript = FIXTURES[name].get("transcript")
                if transcript:
                    seeded = _seed_filler_transcript(self.mcp, path, transcript)
                    print(f"fixture {name}: a filler transcript seeded for media {seeded} "
                          f"({transcript})", flush=True)
                self.fixtures[name] = ("ok", (path, ids))
            except FixtureError as error:
                self.fixtures[name] = ("fail", str(error))
            except (ToolError, OSError, RuntimeError) as error:
                self.fixtures[name] = ("fail", f"building {name}: {error}")
        state, value = self.fixtures[name]
        if state != "ok":
            raise ScreenError(value)
        return value

    def run_steps(self, steps, path, ids):
        for step in steps:
            args = substitute(step.get("args", {}), ids)
            if path:
                args["project"] = path
            answer = self.call(step["call"], args)
            if "until_absent" in step:
                deadline = time.monotonic() + step["within"]
                while isinstance(answer, dict) and step["until_absent"] in answer:
                    if time.monotonic() > deadline:
                        raise ScreenError(f"{step['call']} still answered "
                                          f"{step['until_absent']} after {step['within']} s")
                    time.sleep(0.5)
                    answer = self.call(step["call"], args)
            yield step, answer

    def run_screen(self, sid, front, prose):
        project = front["project"]
        path, ids = (None, {})
        if project:
            path, ids = self.fixture(project)
            self.call("open_project", {"path": path})
            self.call("demo_prepare", dict(WINDOW_SIZE, project=path))
        if any(isinstance(s, dict) and s.get("call") == "perform_menu_item"
               and (s.get("args") or {}).get("path") == NEW_RECORDING
               for s in front.get("steps", []) or []):
            self.recorder_before[self.look] = self.snap({}).get("active")
        performed_recorder = None
        for step, answer in self.run_steps(front.get("steps", []), path, ids):
            if step["call"] == "perform_menu_item" and step["args"].get("path") == NEW_RECORDING:
                performed_recorder = time.monotonic()
        captures = []
        look = self.look
        try:
            for cap in front["captures"]:
                base = f"{sid}.{cap['name']}.{look}"
                arguments = {"window": cap["window"],
                             "path": os.path.join(self.out, base + ".png")}
                if "view" in cap:
                    arguments["view"] = cap["view"]
                if path and cap["window"] in ("editor", "sheet"):
                    arguments["project"] = path
                answer = self.snap(arguments)
                captures.append((cap, look, answer))
        except BaseException:
            # The recorder panel is key when Frame Job was active before it, and
            # its Return is Record: a failed capture stops the instance NOW,
            # not at finish(). The script cannot hold its child inactive.
            if performed_recorder is not None:
                stop(self.child)
                self.recorder_ms[look] = int(round((time.monotonic() - performed_recorder) * 1000))
            raise
        if performed_recorder is not None:
            self.recorder_facts[look] = [a.get("window_facts") for _, _, a in captures]
            self.row_p3()
            stop(self.child)
            self.recorder_ms[look] = int(round((time.monotonic() - performed_recorder) * 1000))
        wrong = [f"{cap['name']} answered {a.get('appearance')!r}" for cap, _, a in captures
                 if a.get("appearance") != look]
        if wrong:
            raise ScreenError(f"the instance was launched {look}, but "
                              + "; ".join(wrong))
        scaled = [f"{cap['name']} answered scale {a.get('scale')!r}" for cap, _, a in captures
                  if a.get("scale") != float(CAPTURE_SCALE[1])]
        if scaled:
            raise ScreenError(f"the instance was launched with -{CAPTURE_SCALE[0]} "
                              f"{CAPTURE_SCALE[1]}, but " + "; ".join(scaled))
        list(self.run_steps(front.get("after", []), path, ids))
        return captures

    def check_expect(self, front, captures):
        for item in front.get("expect", []):
            for cap, look, answer in captures:
                if cap["name"] != item["capture"]:
                    continue
                views = load_layout(answer)["views"]
                visible = {v.get("text") for v in views if not v.get("hidden")}
                if "visible_text" in item and item["visible_text"] not in visible:
                    return (f"expect: no visible view reads {item['visible_text']!r} in "
                            f"{cap['name']} ({look})")
                if "no_visible_text" in item and item["no_visible_text"] in visible:
                    return (f"expect: a visible view reads {item['no_visible_text']!r} in "
                            f"{cap['name']} ({look})")
        return None

    def sheet_check(self, sid):
        """After a screen: an attached sheet fails it and is cancelled."""
        if self.child is None or self.child.poll() is not None:
            return None
        listing = self.snap({})
        for window in listing.get("windows", []):
            sheet = window.get("sheet")
            if window.get("kind") == "editor" and sheet:
                try:
                    self.call("cancel_sheet", {"project": window.get("project")})
                except ToolError:
                    pass
                again = self.snap({})
                if any(w.get("kind") == "editor" and w.get("sheet")
                       for w in again.get("windows", [])):
                    self.blocked = f"a sheet from {sid} could not be closed"
                return f"left a sheet attached: {sheet.get('class')}"
        return None

    def classify(self, sid, captures):
        rows = []
        for cap, look, answer in captures:
            layout = load_layout(answer)
            views = layout["views"]
            known, new = [], []
            for problem in layout.get("problems", []):
                text = views[problem["view"]].get("text") if problem["view"] < len(views) else None
                issue = next((i for i, k in KNOWN.items() if matches(k, problem, text)), None)
                entry = {"kind": problem["kind"], "class": problem["class"], "text": text,
                         "frame": problem["frame"], "detail": problem.get("detail")}
                if issue:
                    known.append(dict(entry, issue=issue))
                else:
                    new.append(entry)
                    self.new_problems.append((f"{sid}.{cap['name']}.{look}", entry))
            png = answer["path"]
            rows.append({
                "name": cap["name"], "look": look, "window": cap["window"],
                "view": cap.get("view"), "png": os.path.basename(png),
                "sha256": sha256_file(png) if os.path.exists(png) else None,
                "scale": answer.get("scale"), "points": answer.get("points"),
                "width_px": answer.get("width_px"), "height_px": answer.get("height_px"),
                "window_facts": answer.get("window_facts"), "known": known, "new": new,
                "private_problems": len(layout.get("private_problems", [])),
            })
        return rows

    def screen(self, file, sid, menu, last, p1_error):
        """This instance's look of one screen, kept in `self.looks[sid]` and
        printed as a progress line; `conclude` scores the screen."""
        record = self.records.get(sid)
        if record is None:
            record = {"id": sid, "file": os.path.relpath(file, ROOT), "title": sid, "prose": "",
                      "captures": []}
            self.records[sid] = record
            self.results.append(record)

        def done(state, reason, captures=()):
            self.looks.setdefault(sid, {})[self.look] = (state, reason, list(captures))
            print(f"  {sid} {self.look}: {state} — {reason}", flush=True)

        try:
            front, prose = read_screen(file)
            record["title"] = front.get("title") if isinstance(front.get("title"), str) else sid
            record["prose"] = prose
            validate(front, menu, last)
        except ScreenError as error:
            return done("fail", str(error))
        if front.get("skip"):
            return done("skip", front["skip"])
        if p1_error:
            return done("fail", f"P1.{self.look}: {p1_error}")
        if self.blocked:
            return done("fail", self.blocked)
        if self.child is None or self.child.poll() is not None:
            return done("fail", "the instance is not running")
        failure = None
        captures = []
        try:
            captures = self.run_screen(sid, front, prose)
            failure = self.check_expect(front, captures)
        except (ScreenError, ToolError, OSError, RuntimeError, KeyError, ValueError) as error:
            failure = str(error) or type(error).__name__
        try:
            sheet = self.sheet_check(sid)
        except (ToolError, OSError, RuntimeError) as error:
            sheet = f"listing the windows after the screen: {error}"
        failure = failure or sheet
        done("fail" if failure else "pass", failure or f"{len(captures)} captures", captures)

    def conclude(self, sid):
        """Both looks of one screen, scored as one row. A failed `expect` in
        either look deletes every capture of the screen."""
        record = self.records[sid]
        looks = self.looks.get(sid, {})
        results = [(look, looks.get(look, ("fail", "never run", []))) for look in LOOKS]
        failed = [(look, reason) for look, (state, reason, _) in results if state == "fail"]
        captures = [c for _, (_, _, caps) in results for c in caps]
        if any(reason.startswith("expect:") for _, reason in failed):
            for _, _, answer in captures:
                for key in ("path", "layout_path"):
                    if answer.get(key) and os.path.exists(answer[key]):
                        os.remove(answer[key])
            captures = []
        names = []
        for cap, _, _ in captures:
            if cap["name"] not in names:
                names.append(cap["name"])
        captures.sort(key=lambda c: (names.index(c[0]["name"]), LOOKS.index(c[1])))
        record["captures"] = self.classify(sid, captures) if captures else []
        if failed:
            reasons = {reason for _, reason in failed}
            if len(reasons) == 1 and len(failed) == len(LOOKS):
                reason = reasons.pop()
            else:
                reason = "; ".join(f"{look}: {reason}" for look, reason in failed)
            record["reason"] = reason
            self.score(sid, "fail", reason)
        elif all(state == "skip" for _, (state, _, _) in results):
            record["reason"] = results[0][1][1]
            self.score(sid, "skip", record["reason"])
        else:
            shots = len(record["captures"])
            news = sum(len(c["new"]) for c in record["captures"])
            record["reason"] = f"{shots} captures, {news} new problems"
            self.score(sid, "pass", record["reason"])
        record["state"] = self.states[sid]


def matches(known, problem, text):
    if problem.get("kind") != known["kind"] or problem.get("class") != known["class"]:
        return False
    if "overhang" in known and (problem.get("detail") or {}).get("overhang") != known["overhang"]:
        return False
    prefix = known.get("text_prefix")
    return prefix is None or (text or "").startswith(prefix)


def load_layout(answer):
    path = answer.get("layout_path")
    if not path:
        raise ScreenError(f"snapshot_ui wrote no layout dump for {answer.get('path')}")
    with open(path) as handle:
        return json.load(handle)


def sha256_file(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


# ---------------------------------------------------------------------------
# Output.


def write_markdown(run, scores, digest):
    app = run.args.app
    binary = str(proof_app.executable(app))
    mtime = (datetime.datetime.fromtimestamp(os.path.getmtime(binary)).isoformat(timespec="seconds")
             if os.path.exists(binary) else "missing")
    lines = [
        "# Frame Job screens",
        "",
        f"- Captured: {datetime.datetime.now().isoformat(timespec='seconds')}",
        f"- App: `{app}` (binary modified {mtime})",
        f"- Scores: {scores}",
        f"- Digest: `{digest}`",
        f"- New layout problems: {len(run.new_problems)}",
        "",
    ]
    for record in run.results:
        lines += [f"## {record['title']}", "",
                  f"`{record['id']}` — {run.states.get(record['id'], 'fail')}", ""]
        if record.get("prose"):
            lines += [record["prose"], ""]
        if run.states.get(record["id"]) != "pass":
            lines += [f"**Not captured:** {record.get('reason', '')}", ""]
            continue
        for cap in record["captures"]:
            lines += [f"### {cap['name']} — {cap['look']}", "",
                      f"![{record['id']} {cap['name']} {cap['look']}]({cap['png']})", "",
                      f"Scale {cap['scale']}, {cap['points'][0]:g} × {cap['points'][1]:g} pt "
                      f"({cap['width_px']} × {cap['height_px']} px)."]
            if cap["known"]:
                lines.append("Known layout problems: " + "; ".join(
                    f"{p['issue']} {p['kind']} {p['class']} {p['text']!r}" for p in cap["known"]))
            if cap["new"]:
                lines.append("**New layout problems:** " + "; ".join(
                    f"{p['kind']} {p['class']} {p['text']!r} at {p['frame']}" for p in cap["new"]))
            if not cap["known"] and not cap["new"]:
                lines.append("No layout problems.")
            lines.append("")
    with open(os.path.join(run.out, "screens.md"), "w") as handle:
        handle.write("\n".join(lines))


def compare(out, earlier):
    """Per PNG in either run: same, differs (n px in a box), size differs, or
    only in one run. Not scored."""
    ours = {n for n in os.listdir(out) if n.endswith(".png")}
    theirs = {n for n in os.listdir(earlier) if n.endswith(".png")} if os.path.isdir(earlier) \
        else set()
    same = 0
    names = sorted(ours | theirs)
    for name in names:
        if name not in ours or name not in theirs:
            print(f"{name}: only in one run")
            continue
        a, b = os.path.join(earlier, name), os.path.join(out, name)
        if open(a, "rb").read() == open(b, "rb").read():
            same += 1
            print(f"{name}: same")
            continue
        if v2_snapshot.png_size(a) != v2_snapshot.png_size(b):
            print(f"{name}: size differs ({v2_snapshot.png_size(a)} vs {v2_snapshot.png_size(b)})")
            continue
        pixels = v2_snapshot.differing(v2_snapshot.decode_png(a), v2_snapshot.decode_png(b))
        if not pixels:
            same += 1
            print(f"{name}: same (pixels; the files differ)")
            continue
        xs = [x for x, _ in pixels]
        ys = [y for _, y in pixels]
        print(f"{name}: differs: {len(pixels)} px in [{min(xs)},{min(ys)},{max(xs)},{max(ys)}]")
    print(f"compare: {same}/{len(names)} byte-identical")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--app", default=DEFAULT_APP)
    parser.add_argument("--screens", default=DEFAULT_SCREENS)
    parser.add_argument("--out")
    parser.add_argument("--only")
    parser.add_argument("--compare")
    args = parser.parse_args()
    args.app = os.path.abspath(args.app)
    if not args.out:
        args.out = os.path.join(WORK, datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S"))
    args.out = os.path.abspath(args.out)
    os.makedirs(args.out, exist_ok=True)

    files = sorted(f for f in os.listdir(args.screens)
                   if f.endswith(".md") and f != "README.md")
    if args.only:
        wanted = [s.strip() for s in args.only.split(",") if s.strip()]
        files = [f for f in files if f[:-3] in wanted]
    ids = [f[:-3] for f in files]

    run = Run(args)
    exit_code = 1
    try:
        run.row_p2()
        for look in LOOKS:
            p1_error = run.row_p1(look)
            menu = {}
            if not p1_error:
                try:
                    listing = run.call("perform_menu_item", {})
                    menu = {tuple(item["path"]): item for item in listing["items"]}
                except (ToolError, OSError, RuntimeError) as error:
                    p1_error = f"the startup menu listing: {error}"
            for n, (file, sid) in enumerate(zip(files, ids)):
                run.screen(os.path.join(args.screens, file), sid, menu, n == len(files) - 1,
                           p1_error)
            run.finish()
        for sid in ids:
            run.conclude(sid)
    finally:
        if run.child is not None:
            stop(run.child)

    print(f"new problems: {len(run.new_problems)}")
    for where, problem in run.new_problems:
        print(f"  {where}: {problem['kind']} {problem['class']} {problem['text']!r} "
              f"at {problem['frame']} {problem.get('detail')}")
    for look in LOOKS:
        if look in run.recorder_ms:
            print(f"recorder panel up ({look}): {run.recorder_ms[look]} ms; active before New "
                  f"Recording… {run.recorder_before.get(look)}")
            for facts in run.recorder_facts.get(look) or []:
                print(f"  recorder capture: key {facts.get('key')} active {facts.get('active')} "
                      f"occluded {facts.get('occluded')}")
        else:
            print(f"recorder panel up ({look}): not shown (no New Recording… screen ran)")
    order = ([f"P1.{look}" for look in LOOKS] + ["P2"] + ids
             + [f"P3.{look}" for look in LOOKS])
    counts = {s: sum(1 for rid in order if run.states.get(rid, "fail") == s)
              for s in ("pass", "fail", "skip")}
    scores = (f"{counts['pass']} pass, {counts['fail']} fail, {counts['skip']} skip of "
              f"{len(order)}")
    digest = hashlib.sha256("\n".join(sorted(f"{rid}={run.states.get(rid, 'fail')}"
                                             for rid in order)).encode()).hexdigest()
    print(f"scores: {scores}")
    print(f"digest: {digest}")
    print(f"out: {args.out}")
    write_markdown(run, scores, digest)
    with open(os.path.join(args.out, "results.json"), "w") as handle:
        json.dump({"rows": run.rows, "scores": scores, "digest": digest,
                   "recorder_panel_up_ms": run.recorder_ms,
                   "new_problems": [dict(p, where=w) for w, p in run.new_problems],
                   "screens": run.results}, handle, indent=1)
    if args.compare:
        compare(args.out, os.path.abspath(args.compare))
    exit_code = 1 if counts["fail"] else 0
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
