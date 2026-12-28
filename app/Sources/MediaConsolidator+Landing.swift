import Foundation

/// A finished copy held against the project it lands on (spec §11 #832 (c)). The sheet copies on
/// another queue, and an agent can relink or remove a media meanwhile: an op for one would point
/// it back at the old file's copy, and one for a media that has gone would lose the whole edit.
/// `consolidate_media` copies on the main thread, where nothing changes under it.
extension MediaConsolidator {

    /// `outcome` with the ops of every file that is still the one planned from. A copy whose op is
    /// left out, and which nothing else names, is removed from the package.
    static func landing(_ outcome: Outcome, of plan: Plan, in document: ProjectDocument)
        -> Outcome
    {
        let snapshot = document.project.snapshot
        var planned: [UInt32: MediaSnapshot] = [:]
        for entry in plan.entries { planned[entry.id] = entry }
        func stands(_ op: ReelOp) -> Bool {
            guard let id = (op.args["media"] as? NSNumber)?.uint32Value, let then = planned[id]
            else { return true }
            guard op.name == "set_media_cursor" else { return document.stillNames(then) }
            guard let now = snapshot.media(id) else { return false }
            return now.cursor?.path == then.cursor?.path
                && now.cursor?.bookmark == then.cursor?.bookmark
        }
        let kept = outcome.ops.filter(stands)
        guard kept.count < outcome.ops.count else { return outcome }

        var named = Set(kept.flatMap(paths))
        for entry in snapshot.media {
            named.insert(entry.path)
            if let cursor = entry.cursor { named.insert(cursor.path) }
        }
        let sizes = Dictionary(
            plan.copies.map { ($0.destination, $0.bytes) }
                + plan.cursorCopies.map { ($0.destination, $0.bytes) },
            uniquingKeysWith: { first, _ in first })
        var (copied, bytes) = (outcome.copied, outcome.bytes)
        // Only the copies this run made; a package that moved meanwhile took them along.
        let made = Set(outcome.ops.flatMap(paths))
        for (file, size) in sizes where made.contains(file.path) {
            let places = [file.path, document.carriedPath(file.path)].compactMap { $0 }
            guard named.isDisjoint(with: places) else { continue }
            for place in places { try? FileManager.default.removeItem(atPath: place) }
            copied -= 1
            bytes -= size
        }
        let left = Set(outcome.ops.filter { !stands($0) }.compactMap { op in
            (op.args["media"] as? NSNumber)?.uint32Value
        })
        // A media already inside the package cost no copy: only its spelling would have changed.
        let tidied = Set(plan.relinks.map(\.media) + plan.cursorRelinks.map(\.media))
        return Outcome(
            ops: kept, copied: copied, bytes: bytes, missing: outcome.missing,
            failures: outcome.failures, cancelled: outcome.cancelled,
            missingCursors: outcome.missingCursors, overtaken: left.subtracting(tidied).count)
    }

    private static func paths(_ op: ReelOp) -> [String] {
        [op.args["path"] as? String, (op.args["cursor"] as? [String: Any])?["path"] as? String]
            .compactMap { $0 }
    }
}
