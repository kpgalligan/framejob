import Foundation
import Metal

/// The one-frame doors' and the export's wait for the written filters they draw (spec §11 WF-29
/// (c) to (e)), before the composition is built: the render queue never waits, and a filter still
/// compiling there would be left out. Never main.
extension Exporter {
    /// A filter the picture goes without. `state` is nil when the project has no file of it, and
    /// `clip` is the lowest-numbered clip that has it there.
    struct UndrawnFilter {
        let name: String
        let state: WrittenFilterPrograms.State?
        var clip: UInt32? = nil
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

    /// The written filters an export of `range` can show (spec §11 WF-30 (e)): each name, and the
    /// lowest id among the clips that show and name it. A clip shows when its picture is on and its
    /// track is not hidden; an adjustment clip draws none. A nest met counts whole, whatever its
    /// clips' times. A nil range: every time.
    static func filterUses(in snapshot: ProjectSnapshot, range: Range<Ticks>?) -> [String: UInt32] {
        var uses: [String: UInt32] = [:]
        var visited = Set<UInt32>()
        func collect(_ clips: [ClipSnapshot], on tracks: [TrackSnapshot], in range: Range<Ticks>?) {
            let hidden = Set(tracks.filter(\.hidden).map(\.id))
            for clip in clips where clip.enabled.video {
                if hidden.contains(clip.track) { continue }
                if let range, clip.start >= range.upperBound || clip.end <= range.lowerBound { continue }
                if let id = clip.source.nestID {
                    if visited.insert(id).inserted, let nest = snapshot.nest(id) {
                        collect(nest.clips, on: nest.tracks, in: nil)
                    }
                    continue
                }
                if InspectorTab.isAdjustment(clip) { continue }
                var entries = clip.video?.filters ?? []
                for action in clip.actions {
                    // An end's list is drawn no sooner than its action.
                    if let range, clip.start + action.start >= range.upperBound { continue }
                    entries += action.end.video?.filters ?? []
                }
                for name in entries.compactMap(\.filter) {
                    uses[name] = min(uses[name] ?? clip.id, clip.id)
                }
            }
        }
        collect(snapshot.clips, on: snapshot.tracks, in: range)
        return uses
    }

    /// One frame's: the filters the recipe at `t` names, nests and mattes included. A project with
    /// no folder and no clip naming a filter returns before any recipe is read.
    @discardableResult static func waitForFrameFilters(
        project: ReelProject, key: Int, at t: Ticks, options: RecipeOptions, retrying: Bool
    ) -> [UndrawnFilter] {
        let folder = ReverseSource.shared.resolution(for: key).filters
        guard folder != nil || !filterUses(in: project.snapshot, range: nil).isEmpty else { return [] }
        var clips: [String: UInt32] = [:]
        for layer in project.recipe(at: max(0, t), options: options)?.layers ?? [] {
            for name in layer.writtenFilters.compactMap(\.filter) {
                clips[name] = min(clips[name] ?? layer.clip, layer.clip)
            }
        }
        let names = clips.keys.sorted()
        // A project with no folder has no file of any filter.
        guard let folder else {
            return names.map { UndrawnFilter(name: $0, state: nil, clip: clips[$0]) }
        }
        // Nothing cancels it, so `.cancelled`, its only throw, cannot happen.
        let undrawn = (try? waitForFilters(names, in: folder, retrying: retrying)) ?? []
        return undrawn.map { UndrawnFilter(name: $0.name, state: $0.state, clip: clips[$0.name]) }
    }

    /// An export's: every file in the folder, and every filter its range can show. Throws
    /// `filtersUndrawn` for those of the second that have no program, before anything is written
    /// (spec §11 WF-30 (e)). An audio-only one draws none.
    @discardableResult static func waitForExportFilters(
        settings: ExportSettings, key: Int, cancelled: @escaping () -> Bool
    ) throws -> [UndrawnFilter] {
        guard !settings.isAudioOnly else { return [] }
        let range = settings.start..<(settings.start + max(settings.duration, 0))
        let uses = RecipeSource.shared.project(for: key).map {
            filterUses(in: $0.snapshot, range: range)
        } ?? [:]
        let undrawn: [UndrawnFilter]
        if let folder = ReverseSource.shared.resolution(for: key).filters {
            var names = Set(uses.keys)
            do {
                names.formUnion(try FilterFiles.names(in: folder))
            } catch {
                NSLog("[framejob] filter: the folder cannot be read: %@", error.localizedDescription)
            }
            undrawn = try waitForFilters(
                names.sorted(), in: folder, retrying: true, cancelled: cancelled)
        } else {
            undrawn = uses.keys.sorted().map { UndrawnFilter(name: $0, state: nil) }
        }
        typealias Refused = (clip: UInt32, name: String, reason: String, late: Bool)
        let refused = undrawn.compactMap { one -> Refused? in
            guard let clip = uses[one.name],
                let reason = WrittenFilterTrouble.clause(one.state, name: one.name)
            else { return nil }
            if case .compiling? = one.state { return (clip, one.name, reason, true) }
            return (clip, one.name, reason, false)
        }.sorted { ($0.clip, $0.name) < ($1.clip, $1.name) }
        if !refused.isEmpty { throw ExportError.filtersUndrawn(refused) }
        return undrawn
    }
}
