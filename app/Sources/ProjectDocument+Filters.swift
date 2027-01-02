import AppKit

/// The document's side of the package's `filters/` folder (spec §11 WF-21, WF-23): where it is, how a
/// save carries it, what an unsaved project does with it, and the app's own filters copied into it.
///
/// **It is the person's, and the save is a whitelist**: a save without it would delete it, so one that
/// cannot read it fails. It is made at the app's first write (`landFilter`), never at open. Nothing
/// here writes over, renames or removes a file in it, and nothing watches it (FE4a's).
extension ProjectDocument {
    static let filtersDirectoryName = FilterFiles.folderName

    /// `<package>/filters`, or the unsaved project's own folder, filled first from the autosaved package
    /// the project came from. Made here only by that filling, and a throw when it fails.
    var filtersFolder: URL {
        get throws {
            if let fileURL {
                return fileURL.appendingPathComponent(Self.filtersDirectoryName, isDirectory: true)
            }
            let root = untitledFiltersRoot
                ?? URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true)
                .appendingPathComponent("FrameJob", isDirectory: true)
                .appendingPathComponent(UUID().uuidString + "-filters", isDirectory: true)
            untitledFiltersRoot = root
            try seedUntitledFilters(into: root)
            return root
        }
    }

    /// `filtersFolder` for the compositions, nil when it is not on disk or cannot be filled; the next
    /// publish asks again (WF-29 (a)). Main only.
    var publishedFilters: URL? {
        guard let folder = try? filtersFolder,
            FileManager.default.fileExists(atPath: folder.path)
        else { return nil }
        return folder
    }

    /// The folder as a LAZY wrapper, `graphicsWrapper()`'s choice of folder and `ownMediaWrapper()`'s
    /// rule: nil with nothing to carry, and a throw when it is there and cannot be read.
    func filtersWrapper() throws -> FileWrapper? {
        let folder = try filtersFolder
        guard FileManager.default.fileExists(atPath: folder.path) else { return nil }
        if fileURL == nil, try !FilterFiles.holdsContent(folder) { return nil }
        let wrapper = try FileWrapper(url: folder, options: [])
        wrapper.preferredFilename = Self.filtersDirectoryName
        return wrapper
    }

    // MARK: - An unsaved project

    /// From `filtersFolder`, so before any use: an unsaved project that came from an autosaved package,
    /// a duplicate or one macOS restored, takes that package's filters, all of them or none. `root`
    /// stands only once they are all in it, so a failure is the caller's error and the next use tries
    /// again; until then no save replaces the package they are in.
    private func seedUntitledFilters(into root: URL) throws {
        let files = FileManager.default
        guard !files.fileExists(atPath: root.path),
            let seed = autosavedContentsFileURL?.appendingPathComponent(
                Self.filtersDirectoryName, isDirectory: true),
            files.fileExists(atPath: seed.path)
        else { return }
        let partial = root.appendingPathExtension("partial")
        defer { try? files.removeItem(at: partial) }
        try files.createDirectory(at: partial, withIntermediateDirectories: true)
        for entry in try files.contentsOfDirectory(at: seed, includingPropertiesForKeys: nil) {
            try files.copyItem(at: entry, to: partial.appendingPathComponent(entry.lastPathComponent))
        }
        SavedFileLock.unshare(partial)
        try files.moveItem(at: partial, to: root)
    }

    /// From `stopGraphicStore()`, at the close only: until then a save may still read it. A queued
    /// export that draws from it keeps it until the job ends (WF-29 (f)).
    func removeUntitledFilters() {
        guard let root = untitledFiltersRoot else { return }
        ExportHeldFiles.shared.remove(root)
    }

    // MARK: - A file in

    /// Main only. `bytes` as the project's new filter `name`; throws when the name is held. The one
    /// place that makes the folder: in a saved package that moves the package's date, so the date is
    /// taken again, and only when it was ours before (`cacheDirectory`'s rule, #138).
    func landFilter(named name: String, bytes: Data) throws {
        guard FilterFiles.isFilterName(name) else {
            throw ReelCoreError(
                message: "filter name \"\(name)\" is not a filter name (lowercase letters, digits "
                    + "and -, starting with a letter or a digit, at most 63 characters)")
        }
        let folder = try filtersFolder
        if !FileManager.default.fileExists(atPath: folder.path) {
            let before = fileURL.flatMap { try? URL(fileURLWithPath: $0.path)
                .resourceValues(forKeys: [.contentModificationDateKey]).contentModificationDate }
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            if let before, before == fileModificationDate { packageContentsDidChangeOnDisk() }
        }
        try FilterFiles.land(bytes, as: name, in: folder)
    }

    /// Main only. The bundled filter `stem` in this project, and the name it has here: the file that
    /// already holds the same text, else a new one, numbered when another text has the name.
    func adoptBundledFilter(_ stem: String) throws -> String {
        guard let bytes = BundledFilters.text(named: stem) else {
            throw ReelCoreError(message: "Frame Job has no filter of its own named \"\(stem)\"")
        }
        let (name, held) = FilterFiles.adoptedName(for: bytes, stem: stem, in: try filtersFolder)
        if !held { try landFilter(named: name, bytes: bytes) }
        return name
    }

    /// Main only. An op's `filters` for the filters `names`: what the project's own file of each
    /// declares, when that file is one of Frame Job's texts. One the project has no file of and Frame
    /// Job has is copied in first, under its own name; a copy that fails is passed over, and the core
    /// then says what is missing. Nil when nothing is declared, as when the folder cannot be read.
    func filterDeclarations(named names: Set<String>) -> [String: Any]? {
        guard let folder = try? filtersFolder else { return nil }
        var declared: [String: Any] = [:]
        for name in names.sorted() where FilterFiles.isFilterName(name) {
            if !FilterFiles.holds(name, in: folder), let text = BundledFilters.text(named: name) {
                try? landFilter(named: name, bytes: text)
            }
            if let bytes = FilterFiles.bytes(of: name, in: folder),
                let settings = BundledFilters.settings(ofText: bytes)
            {
                declared[name] = settings
            }
        }
        return declared.isEmpty ? nil : declared
    }
}
