import AppKit

/// One project's own footage named by another (spec §11 #743 (e)): a clip pasted into another
/// project, or a project derived from this one, points at the file inside this package.
///
/// That holds while the package is saved. An UNSAVED duplicate's footage is in its autosaved
/// package, which goes at its first save, so sharing it is refused rather than left to go
/// missing. A payload copied before a package moved is re-pointed at where the package is.
extension ProjectDocument {

    /// The refusal, naming the project to save.
    static func unsavedFootage(_ owner: ProjectDocument) -> ReelCoreError {
        ReelCoreError(
            message: "“\(owner.displayName ?? "Untitled")” holds its own footage and has never "
                + "been saved, so another project cannot use that footage yet. Save it first.")
    }

    /// Throws when a Save As to `url` would replace a package whose `media/` holds a file this
    /// project uses: the save would delete the footage it is about to name. Its own package is
    /// `isSaveOntoItself`'s.
    func requireFootageKept(savingTo url: URL) throws {
        let folders = Self.mediaFolders(of: url)
        guard FileManager.default.fileExists(atPath: url.path),
              !Self.ownMedia(of: project, in: folders).isEmpty
        else { return }
        throw ReelCoreError(
            message: "This project uses footage inside “\(url.lastPathComponent)”, and saving "
                + "over it would delete that footage. Save under another name, or run "
                + "Consolidate Media first.")
    }

    /// Throws when `derived`, made from this document's project, would name this document's
    /// own footage while it is unsaved. Main only.
    func requireSavedFootage(for derived: ReelProject) throws {
        guard fileURL == nil, let home = packageHome,
              !Self.ownMedia(of: derived, in: Self.mediaFolders(of: home)).isEmpty
        else { return }
        throw Self.unsavedFootage(self)
    }

    /// `payload` (Copy's, `core/src/edit_paste.rs`) as this document may paste it: each media
    /// and cursor path that is an open project's own file, where that file is now. With
    /// `attributes`, only the rows Paste Attributes can bring across, a look's LUT and a
    /// gate's sound: the copied clip's own movie is in the payload and never taken. Main only.
    func pastable(_ payload: [String: Any], attributes: Bool = false) throws -> [String: Any] {
        guard let rows = payload["media"] as? [[String: Any]] else { return payload }
        let taken = attributes
            ? Set((payload["clips"] as? [[String: Any]] ?? []).flatMap { clip in
                EditorViewController.payloadMediaIDs(clip.filter { $0.key != "source" })
            }) : nil
        var payload = payload
        payload["media"] = try rows.map { row in
            var row = row
            if let taken {
                guard let id = (row["id"] as? NSNumber)?.uint32Value, taken.contains(id) else {
                    return row
                }
            }
            if let path = row["path"] as? String { row["path"] = try sharedPath(path) }
            if var cursor = row["cursor"] as? [String: Any], let path = cursor["path"] as? String {
                cursor["path"] = try sharedPath(path)
                row["cursor"] = cursor
            }
            return row
        }
        return payload
    }

    private func sharedPath(_ path: String) throws -> String {
        // This document's own file from before it moved or was saved elsewhere: its present one,
        // so the paste finds the row it has.
        if let file = carriedPath(path) { return file }
        let open = NSDocumentController.shared.documents.compactMap { $0 as? ProjectDocument }
        // Whoever holds the file now, before anyone who held it once: a Save As leaves the
        // first package in place, and it may be open again.
        for document in open {
            guard let home = document.packageHome,
                  Self.ownName(path, in: Self.mediaFolders(of: home)) != nil
            else { continue }
            guard document === self || document.fileURL != nil else {
                throw Self.unsavedFootage(document)
            }
            return path
        }
        guard !FileManager.default.fileExists(atPath: path) else { return path }
        for document in open {
            guard let file = document.carriedPath(path) else { continue }
            guard document.fileURL != nil else { throw Self.unsavedFootage(document) }
            return file
        }
        return path
    }
}
