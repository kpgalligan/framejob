import AppKit

/// What a sheet or a question says when the project it was about has changed under it (spec §11
/// #832): the window's own commands are off under a sheet, an agent's are not.
extension ProjectDocument {
    /// What a planning sheet says once none of its clips is left.
    static let sheetClipsGone =
        "The clips this sheet was opened with are no longer on the timeline."

    /// A beep, and `reason` at the inspector's foot as `op`'s refusal (CI-10). Nothing is edited.
    func refuse(_ op: String, _ reason: String) {
        NSSound.beep()
        NotificationCenter.default.post(
            name: .projectDocumentDidRefuse, object: self,
            userInfo: ["refusal": ReelRefusal(op: op, reason: reason)])
    }

    /// Whether the media `entry` was read from still names that file: neither relinked nor
    /// removed since. A package that moved took its own footage along, which is the same file.
    func stillNames(_ entry: MediaSnapshot) -> Bool {
        guard let now = project.snapshot.media(entry.id) else { return false }
        if now.path == entry.path, now.bookmark == entry.bookmark { return true }
        return carriedPath(entry.path) == now.path
    }
}

extension NSViewController {
    /// Closes the sheet when a change of the project left it nothing to do, unless it is already
    /// on its way out: `dismiss` raises for a controller nobody presents.
    func closeOvertakenSheet() {
        if presentingViewController != nil { dismiss(self) }
    }

    /// Whether the sheet is up with nothing asked on it: a question's sheet, or an open panel,
    /// keeps the one under it.
    var isSheetFree: Bool { presentingViewController != nil && view.window?.attachedSheet == nil }
}
