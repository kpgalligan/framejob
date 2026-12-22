"""The dev tools (road map 11, spec §11 V-1..V-3; road map 12 A1), named once
for every proof.

A dev tool is compiled only under `FRAMEJOB_DEV_TOOLS` (Debug and Release, never
Distribution), so a Release catalog holds the PRODUCT tools plus these and a
Distribution one holds the product tools alone. A script that asserts an exact
set of tools subtracts `DEV_TOOLS` first; `op_argument_proof.py` counts them
apart.

`DEV_TOOLS` is in catalog order: `devTools()` in `AgentServer+DevTools.swift`
splices its rows in immediately before `import_media`, the first file tool:
`snapshot_ui` (road map 11's V2a), then `perform_menu_item` and `cancel_sheet`
(V2b), then `select_inspector_tab` (V3), then `assistant_send` and
`assistant_answer` (road map 12 A1), then `play_preview` (issue #127, spec §11
G-36), then `graphic_memory` (issue #127, spec §11 G-37), then `loudness_meter`
(road map "audio" AP7, spec §11 AU-77), then `land_recording` (road map "audio" AP6
part 3, spec §11 AU-69), then `analysis_job` (road map "creator-jobs" CJ2a, spec §11
CJ-27), then `transcript_view` (road map "creator-jobs" TX2a, spec §11 TX-23), then
`playback_rebuilds` (road map "creator-jobs" SW0, spec §11 SW-1), then
`open_link` (#385, spec §11 G-49), then `cache_ledger` (spec §11 #552), then
`package_command` (spec §11 #743), then
`demo_prepare`, `demo_run` and `demo_status` (road map "feature-videos" FV1a, spec §11
FV-1)."""

import re

DEV_TOOLS = ["snapshot_ui", "perform_menu_item", "cancel_sheet", "select_inspector_tab",
             "assistant_send", "assistant_answer", "play_preview", "graphic_memory",
             "loudness_meter", "land_recording", "analysis_job", "transcript_view",
             "playback_rebuilds", "open_link", "cache_ledger", "package_command",
             "demo_prepare", "demo_run", "demo_status"]

MARKER = re.compile(r"Frame Job agent server: framejob-dev-tools-compiled-in, (\d+) dev tools")


def dev_marker_count(log_path):
    """The dev-tool count the flag-on `devTools()` logged at startup, or None
    when the log holds no marker line (a Distribution build, or no log)."""
    try:
        with open(log_path, errors="replace") as handle:
            text = handle.read()
    except OSError:
        return None
    found = MARKER.findall(text)
    return int(found[-1]) if found else None
