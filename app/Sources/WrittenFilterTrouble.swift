import Foundation
import Metal

/// Why a written filter is not drawn, in the words each door says it in (spec §11 WF-30).
enum WrittenFilterTrouble {
    /// The reason as it stands inside a longer sentence; nil for a filter that draws.
    static func clause(_ state: WrittenFilterPrograms.State?, name: String) -> String? {
        switch state {
        case nil:
            return "this project has no filter named \"\(name)\""
        case .notOwn?:
            return "this version of Frame Job draws only its own filters"
        case .failed(WrittenFilterPrograms.blurStepSentence)?:
            return "this version of Frame Job does not draw a blur step yet"
        case .failed(let reason)?:
            return reason.hasSuffix(".") ? String(reason.dropLast()) : reason
        case .compiling?:
            return "it was still being compiled after \(Int(WrittenFilterPrograms.waitLimit)) seconds"
        case .ready?:
            return nil
        }
    }

    /// What its row in the inspector says; nil for a filter that draws, and for one still compiling.
    static func row(_ state: WrittenFilterPrograms.State?, name: String) -> String? {
        switch state {
        case nil:
            return "This project has no filter named \"\(name)\"."
        case .notOwn?:
            return "This version of Frame Job draws only its own filters."
        case .failed(WrittenFilterPrograms.blurStepSentence)?:
            return WrittenFilterPrograms.blurStepSentence
        case .failed?:
            return clause(state, name: name).map { "This filter does not draw: \($0)." }
        case .compiling?, .ready?:
            return nil
        }
    }

    /// The compositors' device.
    private static let device = MTLCreateSystemDefaultDevice()

    /// `row` for the filter as it stands in the project's published folder now. Main; never waits.
    static func row(named name: String, in folder: URL?) -> String? {
        guard let folder else { return row(nil, name: name) }
        guard let device else { return nil }
        return row(
            WrittenFilterPrograms.shared.state(named: name, in: folder, device: device), name: name)
    }

    /// One sentence a filter a frame was drawn without, by clip, then name.
    static func frameSentences(_ undrawn: [Exporter.UndrawnFilter]) -> [String] {
        undrawn.sorted { ($0.clip ?? 0, $0.name) < ($1.clip ?? 0, $1.name) }.compactMap { one in
            guard let clip = one.clip, let why = clause(one.state, name: one.name) else { return nil }
            return "Clip \(clip)'s filter \"\(one.name)\" is not drawn: \(why)."
        }
    }

    /// What a refused export says. A filter whose compile outlasted the wait has nothing to fix, so
    /// it comes first and the ending is the others'; with no others, it is to export again.
    static func exportSentence(
        _ refused: [(clip: UInt32, name: String, reason: String, late: Bool)]
    ) -> String {
        let broken = refused.filter { !$0.late }
        let each = (refused.filter(\.late) + broken).map {
            "Clip \($0.clip)'s filter \"\($0.name)\" cannot be drawn: \($0.reason)."
        }
        let way: String
        switch broken.count {
        case 0: way = "Export again in a moment."
        case 1: way = "Fix it, or take it off the clip."
        default: way = "Fix them, or take them off their clips."
        }
        return (each + [way]).joined(separator: " ")
    }
}
