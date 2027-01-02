import Foundation

/// The written filters of one folder, a project's `filters/` or the app's own (spec §11 WF-21,
/// WF-23): their names, their bytes, and the one way a file gets in. A file already there is never
/// written over, renamed or removed.
enum FilterFiles {
    static let folderName = "filters", fileExtension = "fjfilter"

    /// WF-16 (b): a graphic's name rule (G-3).
    static func isFilterName(_ name: String) -> Bool { GraphicStore.isModuleName(name) }

    static func url(of name: String, in folder: URL) -> URL {
        folder.appendingPathComponent(name + "." + fileExtension)
    }

    /// The names of the folder's filters, sorted: regular files only, under a legal name. None when
    /// there is no folder, and a throw when it is there and cannot be read.
    static func names(in folder: URL) throws -> [String] {
        guard FileManager.default.fileExists(atPath: folder.path) else { return [] }
        let entries = try FileManager.default.contentsOfDirectory(
            at: folder, includingPropertiesForKeys: [.isRegularFileKey])
        return try entries.filter {
            try $0.pathExtension == fileExtension
                && $0.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true
        }
        .map { $0.deletingPathExtension().lastPathComponent }.filter(isFilterName).sorted()
    }

    /// Nil when there is no such file, or one longer than the check reads.
    static func bytes(of name: String, in folder: URL) -> Data? {
        let file = url(of: name, in: folder)
        guard let size = (try? file.resourceValues(forKeys: [.fileSizeKey]))?.fileSize,
            size <= ReelFilter.maxBytes
        else { return nil }
        return try? Data(contentsOf: file)
    }

    /// Whether anything at all stands at the filter's path, a folder or a broken link included.
    static func holds(_ name: String, in folder: URL) -> Bool {
        (try? FileManager.default.attributesOfItem(atPath: url(of: name, in: folder).path)) != nil
    }

    /// Whether the folder has anything to keep: an entry neither hidden nor a `.partial`.
    /// Throws when it cannot be read.
    static func holdsContent(_ folder: URL) throws -> Bool {
        try FileManager.default.contentsOfDirectory(
            at: folder, includingPropertiesForKeys: nil, options: [.skipsHiddenFiles]
        ).contains { $0.pathExtension != "partial" }
    }

    /// The name `bytes` goes by in `folder`: the first of `stem`, `stem-2`, `stem-3`, … that is free
    /// (`held` false) or already holds exactly these bytes (`held` true).
    static func adoptedName(
        for bytes: Data, stem: String, in folder: URL
    ) -> (name: String, held: Bool) {
        var name = stem
        var n = 1
        while holds(name, in: folder) {
            if Self.bytes(of: name, in: folder) == bytes { return (name, true) }
            n += 1
            name = "\(stem)-\(n)"
        }
        return (name, false)
    }

    /// `bytes` as the new file `name`, through a `.partial` renamed into place; throws when the name
    /// is held.
    static func land(_ bytes: Data, as name: String, in folder: URL) throws {
        guard !holds(name, in: folder) else {
            throw ReelCoreError(message: "\(folderName)/\(name).\(fileExtension) already exists")
        }
        let files = FileManager.default
        let target = url(of: name, in: folder)
        let partial = target.appendingPathExtension("partial")
        try? files.removeItem(at: partial)
        do {
            try bytes.write(to: partial)
            // `moveItem` refuses an existing target, so a file that appeared meanwhile stays.
            try files.moveItem(at: partial, to: target)
        } catch {
            try? files.removeItem(at: partial)
            throw error
        }
    }
}
