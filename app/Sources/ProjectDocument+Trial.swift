import Foundation

extension ProjectDocument {
    /// Tries `ops` on the whole document, addressed as `applyEdit` addresses them, and throws the
    /// core's error if they cannot be made (spec §11 #791, #760). A plan made on an open nest's
    /// view needs it: the clip and track limits count the whole document, which that view cannot
    /// see (`core/src/scope.rs`). It edits nothing; a rule's refusal passes, for the commit to say.
    func tryEdit(_ ops: [ReelOp]) throws {
        guard !ops.isEmpty else { return }
        _ = try project.applying(addressed(ops))
    }
}
