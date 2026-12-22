import Foundation

// MARK: - The dev-tools seam: tools compiled only under FRAMEJOB_DEV_TOOLS

/// Where the dev tools live (road map 11, spec §11 V-1 and V-2).
///
/// **The flag.** `FRAMEJOB_DEV_TOOLS` is a Swift compilation condition that
/// Debug and Release set and the Distribution configuration does not
/// (`project.yml`), so every proof and agent session, which launch Release,
/// has the dev tools and the binary `make dist` builds has none of their
/// code (V-1). A dev tool is an ORDINARY tool (V-2): a handler in
/// `devHandlers`, a row from `devTools()`, and nothing else — the parity
/// check, the argument gate and the schema checks cover it as they cover a
/// product tool, in both builds, because both tables are merged before any
/// of them reads.
///
/// **Why the check greps a marker, not tool names.** Swift string literals
/// of 15 UTF-8 bytes or fewer are stored inline in the code of an `-O`
/// binary, not as contiguous bytes, so a short tool name such as
/// `snapshot_ui` (11) can never be found in either build and an absence
/// check on it would pass for nothing. `tools/proof/dist_check.py` reads
/// `devToolsMarker` out of this file instead — at least 16 bytes — and
/// requires it present in Release's binary and absent from Distribution's.
///
/// **What keeps the marker live.** The flag-on `devTools()` logs it, so the
/// optimiser cannot drop the literal. V2 adds rows and handlers here with no
/// edit to the check.
///
/// **Where the rows go.** `catalogJSON()` splices `devTools()` in
/// immediately BEFORE the file tools, never at the end: the catalog's last
/// eleven names are the file group plus `record_screen`, which
/// `recording_probe.py` asserts. Swift takes no `#if` inside a dictionary
/// literal, so `AgentServer.swift` merges `devHandlers` through
/// `withDevHandlers` and `devOffMainTools` by a union, one line each.
extension AgentServer {
    typealias ToolHandler = (AgentServer) -> ([String: Any]) throws -> String

    /// `product` with `devHandlers` merged in. A dev tool that reuses a
    /// product tool's name keeps the PRODUCT handler and complains the way
    /// the startup parity check does.
    static func withDevHandlers(_ product: [String: ToolHandler]) -> [String: ToolHandler] {
        var merged = product
        for (name, handler) in devHandlers.sorted(by: { $0.key < $1.key }) {
            if merged[name] != nil {
                let msg = "dev tool \(name) reuses a product tool's name"
                assertionFailure(msg)
                NSLog("Frame Job: %@", msg)
                continue
            }
            merged[name] = handler
        }
        return merged
    }

    /// Every dev tool's name, in either build (empty in Distribution): the
    /// assistant withholds each one (spec §11 AI-7, `AssistantToolTable`).
    static var devToolNames: Set<String> { Set(devHandlers.keys) }

    #if FRAMEJOB_DEV_TOOLS
    // dist_check.py parses the next line (D1) and requires it bare — nothing after the
    // closing quote — at least 16 bytes, present in Release's binary, absent from Distribution's.
    static let devToolsMarker = "framejob-dev-tools-compiled-in"

    private static let devHandlers: [String: ToolHandler] = [
        // AgentServer+Snapshot.swift
        "snapshot_ui": { $0.snapshotUI },
        // AgentServer+MenuItem.swift
        "perform_menu_item": { $0.performMenuItem },
        "cancel_sheet": { $0.cancelSheet },
        // AgentServer+InspectorTab.swift
        "select_inspector_tab": { $0.selectInspectorTab },
        // AgentServer+Assistant.swift
        "assistant_send": { $0.assistantSend },
        "assistant_answer": { $0.assistantAnswer },
        // AgentServer+PlayPreview.swift
        "play_preview": { $0.playPreview },
        // AgentServer+GraphicMemory.swift
        "graphic_memory": { $0.graphicMemory },
        // AgentServer+LoudnessMeter.swift
        "loudness_meter": { $0.loudnessMeter },
        // AgentServer+LandRecording.swift
        "land_recording": { $0.landRecording },
        // AgentServer+AnalysisJob.swift
        "analysis_job": { $0.analysisJob },
        // AgentServer+TranscriptView.swift
        "transcript_view": { $0.transcriptView },
        // AgentServer+PlaybackRebuilds.swift
        "playback_rebuilds": { $0.playbackRebuilds },
        // AgentServer+GraphicLink.swift
        "open_link": { $0.openLink },
        // AgentServer+CacheLedger.swift
        "cache_ledger": { $0.cacheLedger },
        // AgentServer+PackageCommand.swift
        "package_command": { $0.packageCommand },
        // AgentServer+DemoDriver.swift
        "demo_prepare": { $0.demoPrepare },
        "demo_run": { $0.demoRun },
        "demo_status": { $0.demoStatus },
    ]

    static let devOffMainTools: Set<String> = [
        "snapshot_ui", "perform_menu_item", "cancel_sheet", "assistant_send", "assistant_answer",
        "play_preview", "graphic_memory", "land_recording", "analysis_job", "transcript_view",
        "package_command",
        "open_link", "demo_status",
    ]

    /// The dev tools' catalog rows, in catalog order: `snapshot_ui` (V2a),
    /// `perform_menu_item` and `cancel_sheet` (V2b), `select_inspector_tab`
    /// (V3), `assistant_send` and `assistant_answer` (road map 12 A1),
    /// `play_preview` (issue #127, G-36), `graphic_memory` (issue #127,
    /// G-37), `loudness_meter` (road map "audio" AP7, AU-77), `land_recording`
    /// (road map "audio" AP6 part 3, AU-69), `analysis_job` (road map
    /// "creator-jobs" CJ2a, CJ-27), `transcript_view` (road map "creator-jobs"
    /// TX2a, TX-23), `playback_rebuilds` (road map "creator-jobs" SW0, SW-1), `open_link`
    /// (#385, G-49), `cache_ledger` (#552), `package_command` (#743), `demo_prepare`, `demo_run` and `demo_status`
    /// (road map "feature-videos" FV1a, FV-1). The log is what keeps `devToolsMarker` in the optimised binary;
    /// it never says `Frame Job: `, the prefix a proof reads as the parity
    /// check complaining.
    func devTools() -> [[String: Any]] {
        let rows: [[String: Any]] = [
            snapshotUITool(), performMenuItemTool(), cancelSheetTool(), selectInspectorTabTool(),
            assistantSendTool(), assistantAnswerTool(), playPreviewTool(), graphicMemoryTool(),
            loudnessMeterTool(), landRecordingTool(), analysisJobTool(), transcriptViewTool(),
            playbackRebuildsTool(), openLinkTool(), cacheLedgerTool(), packageCommandTool(),
            demoPrepareTool(), demoRunTool(), demoStatusTool(),
        ]
        NSLog("Frame Job agent server: %@, %ld dev tools", Self.devToolsMarker, rows.count)
        return rows
    }
    #else
    private static let devHandlers: [String: ToolHandler] = [:]

    static let devOffMainTools: Set<String> = []

    /// Distribution ships no dev tools.
    func devTools() -> [[String: Any]] {
        []
    }
    #endif
}
