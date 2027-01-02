import Foundation
import Metal

/// The one-frame doors' and the export's wait for the written filters they draw (spec §11 WF-29
/// (c) to (e)), before the composition is built: the render queue never waits, and a filter still
/// compiling there would be left out. Never main.
extension Exporter {
    /// A filter the picture goes without. `state` is nil when the project has no file of it.
    struct UndrawnFilter {
        let name: String
        let state: WrittenFilterPrograms.State?
    }

    /// Returns once every one of `names` has its program, or cannot get one, or `limit` seconds are
    /// up: one deadline for them all. `retrying`: one answered `failed` is compiled once more, then
    /// waited for. Throws `cancelled` within a slice of `cancelled()` answering true. What has no
    /// program is answered, and logged in one line.
    @discardableResult static func waitForFilters(
        _ names: [String], in folder: URL, retrying: Bool,
        limit: TimeInterval = WrittenFilterPrograms.waitLimit,
        programs: WrittenFilterPrograms = .shared, cancelled: () -> Bool = { false }
    ) throws -> [UndrawnFilter] {
        guard !names.isEmpty, let device = MTLCreateSystemDefaultDevice() else { return [] }
        let deadline = Date(timeIntervalSinceNow: limit)
        var undrawn: [UndrawnFilter] = []
        for name in names {
            var retried = false, asksAgain = false
            waiting: while true {
                if cancelled() { throw ExportError.cancelled }
                let state = programs.wait(
                    named: name, in: folder, device: device,
                    until: min(deadline, Date(timeIntervalSinceNow: 0.25)), retrying: asksAgain)
                asksAgain = false
                switch state {
                case .ready?:
                    break waiting
                case .failed? where retrying && !retried:
                    retried = true
                    asksAgain = true
                case .compiling? where Date() < deadline:
                    continue
                default:
                    undrawn.append(UndrawnFilter(name: name, state: state))
                    break waiting
                }
            }
        }
        if !undrawn.isEmpty {
            NSLog(
                "[framejob] filter: drawn without %@",
                undrawn.map { "\($0.name) (\(why($0.state)))" }.joined(separator: ", "))
        }
        return undrawn
    }

    private static func why(_ state: WrittenFilterPrograms.State?) -> String {
        switch state {
        case nil: return "no file"
        case .notOwn?: return "not one of Frame Job's own"
        case .compiling?: return "still compiling"
        case .failed(let reason)?: return reason
        case .ready?: return "ready"
        }
    }

    /// One frame's: the filters the recipe at `t` names, nests and mattes included. A project with
    /// no folder returns before any recipe is read.
    @discardableResult static func waitForFrameFilters(
        project: ReelProject, key: Int, at t: Ticks, options: RecipeOptions, retrying: Bool
    ) -> [UndrawnFilter] {
        guard let folder = ReverseSource.shared.resolution(for: key).filters else { return [] }
        let layers = project.recipe(at: max(0, t), options: options)?.layers ?? []
        let names = Set(layers.flatMap(\.writtenFilters).compactMap(\.filter)).sorted()
        // Nothing cancels it, so `.cancelled`, its only throw, cannot happen.
        return (try? waitForFilters(names, in: folder, retrying: retrying)) ?? []
    }

    /// An export's: every file in the folder, whatever its range draws. An audio-only one draws none.
    @discardableResult static func waitForExportFilters(
        settings: ExportSettings, key: Int, cancelled: @escaping () -> Bool
    ) throws -> [UndrawnFilter] {
        guard !settings.isAudioOnly,
            let folder = ReverseSource.shared.resolution(for: key).filters
        else { return [] }
        let names: [String]
        do {
            names = try FilterFiles.names(in: folder)
        } catch {
            NSLog("[framejob] filter: the folder cannot be read: %@", error.localizedDescription)
            return []
        }
        return try waitForFilters(names, in: folder, retrying: true, cancelled: cancelled)
    }
}
