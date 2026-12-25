import AppKit

/// A package's own footage (spec §11 #743, #742): the files under its `media/`, which
/// Consolidate Media put there, and the cursor files beside them.
///
/// **On disk an own file is `media/<name>`, relative to the package; in memory it is
/// absolute.** That is what makes every copy of a package, whoever makes it, open on its own
/// footage. `packagedProject()` writes the relative form, `resolvingOwnMedia` reads it back.
///
/// **The home** is `fileURL`, else `autosavedContentsFileURL`: a duplicate has no `fileURL`
/// until its first save, and its footage is in its autosaved package.
///
/// **Nothing here is an edit.** A home that changes re-points the project's paths with no undo
/// step and no change count; undo and redo put the handle they restore through the same map,
/// because the stack holds handles from before the move.
extension ProjectDocument {
    static let mediaDirectoryName = "media"

    /// The package this document's own files are in, or nil when it has none on disk.
    var packageHome: URL? { fileURL ?? autosavedContentsFileURL }

    /// That package while the document has never been saved: AppKit deletes it when the document
    /// is discarded and at its first save. nil once there is a `fileURL`.
    var unsavedPackage: URL? { fileURL == nil ? autosavedContentsFileURL : nil }

    // MARK: - Which files are own

    /// `path` as it is compared: AppKit answers `/tmp/…` for a package that moved and
    /// `/private/tmp/…` for one that was opened, and a path that is gone cannot be resolved.
    static func comparable(_ path: String) -> String {
        for root in ["/tmp", "/var", "/etc"] where path.hasPrefix("/private\(root)/") {
            return String(path.dropFirst("/private".count))
        }
        return path
    }

    /// The spellings of `package`'s `media/`: as given, and with the links on the way to it
    /// resolved — its parent's, since a package that has moved is no longer there to resolve.
    static func mediaFolders(of package: URL) -> Set<String> {
        folders(mediaDirectoryName, of: package)
    }

    /// `mediaFolders(of:)` for any folder directly inside `package`.
    static func folders(_ name: String, of package: URL) -> Set<String> {
        let resolved = package.deletingLastPathComponent().resolvingSymlinksInPath()
            .appendingPathComponent(package.lastPathComponent, isDirectory: true)
        return Set(
            [package, resolved, package.resolvingSymlinksInPath()].map {
                comparable($0.appendingPathComponent(name, isDirectory: true).path)
            })
    }

    /// `path` below one of `folders`, or nil when it is in none of them.
    static func ownName(_ path: String, in folders: Set<String>) -> String? {
        let path = comparable(path)
        for folder in folders where path.hasPrefix(folder + "/") {
            let name = String(path.dropFirst(folder.count + 1))
            return name.isEmpty ? nil : name
        }
        return nil
    }

    /// The media ids whose movie or cursor file is one of `project`'s files under `folders`.
    static func ownMedia(of project: ReelProject, in folders: Set<String>) -> Set<UInt32> {
        Set(
            project.snapshot.media.filter {
                ownName($0.path, in: folders) != nil
                    || $0.cursor.flatMap { ownName($0.path, in: folders) } != nil
            }.map(\.id))
    }

    /// `project` with each movie and cursor path sent through `map`, which answers nil for a
    /// path it leaves alone. A path that changes loses its bookmark: one into a package names
    /// a file a later save may replace. Applied purely.
    static func mapping(
        _ project: ReelProject, _ map: (String) -> String?
    ) -> ReelProject {
        var ops: [ReelOp] = []
        for media in project.snapshot.media {
            if let path = map(media.path), path != media.path {
                ops.append(.relinkMedia(media: media.id, path: path))
            }
            if let cursor = media.cursor, let path = map(cursor.path), path != cursor.path {
                ops.append(
                    .setMediaCursor(
                        media: media.id,
                        cursor: MediaCursor(path: path, inPicture: cursor.inPicture)))
            }
        }
        guard !ops.isEmpty else { return project }
        // Only `.applied` changes a path; both other arms leave the project as it was.
        return (try? project.applying(ops)).project ?? project
    }

    // MARK: - On disk and back

    /// The project as `project.json` holds it: own files relative to the package.
    func packagedProject() -> ReelProject {
        guard let home = packageHome else { return project }
        let folders = Self.mediaFolders(of: home)
        return Self.mapping(project) { path in
            Self.ownName(path, in: folders).map { "\(Self.mediaDirectoryName)/\($0)" }
        }
    }

    /// `packagedProject()` read back: each relative own path made absolute, in the first of
    /// `packages` that holds the file, else in the last.
    static func resolvingOwnMedia(_ project: ReelProject, in packages: [URL]) -> ReelProject {
        mapping(project) { path in
            guard path.hasPrefix(mediaDirectoryName + "/") else { return nil }
            let files = packages.map { $0.appendingPathComponent(path).path }
            return files.first { FileManager.default.fileExists(atPath: $0) } ?? files.last
        }
    }

    /// Points missing media at the package's own `media/` directory when the
    /// file it names is in there under the same name.
    ///
    /// A package an older build saved holds ABSOLUTE paths, so moving or
    /// renaming it would otherwise break every link inside it and hand the
    /// user a Relink… sheet for footage that never left the package. This is
    /// the repair, and it is deliberately narrow: only media that resolves to
    /// NOTHING is touched, so a working link is never overridden by a
    /// same-named file that happens to sit in `media/`.
    ///
    /// Not an edit. It runs on the read queue before the document exists as
    /// far as AppKit is concerned, registers no undo step and dirties
    /// nothing; the new paths are written out by whatever save comes next.
    static func reanchoringConsolidatedMedia(
        _ project: ReelProject, package: URL
    ) -> ReelProject {
        let directory = package.appendingPathComponent(mediaDirectoryName, isDirectory: true)
        guard FileManager.default.fileExists(atPath: directory.path) else { return project }
        var ops: [ReelOp] = []
        for media in project.snapshot.media where mediaURL(for: media) == nil {
            let name = (media.path as NSString).lastPathComponent
            guard !name.isEmpty else { continue }
            let candidate = directory.appendingPathComponent(name)
            guard FileManager.default.fileExists(atPath: candidate.path) else { continue }
            ops.append(.relinkMedia(media: media.id, path: candidate.path))
        }
        guard !ops.isEmpty else { return project }
        // Only `.applied` is a repair; both other arms leave it as opened.
        return (try? project.applying(ops)).project ?? project
    }

    // MARK: - Writing

    /// `media/` as a LAZY wrapper, for a save in place: NSDocument keeps an unchanged file's
    /// inode from the package it replaces. Every other write clones (`cloneOwnMedia`).
    /// Throws when the folder is there and cannot be read: a save without it would delete it.
    func ownMediaWrapper() throws -> FileWrapper? {
        guard !clonesOwnMedia, let directory = ownMediaDirectory else { return nil }
        let wrapper = try FileWrapper(url: directory, options: [])
        wrapper.preferredFilename = Self.mediaDirectoryName
        return wrapper
    }

    /// The home's `media/`, when there is one on disk.
    var ownMediaDirectory: URL? {
        guard let directory = packageHome?.appendingPathComponent(
                Self.mediaDirectoryName, isDirectory: true),
              FileManager.default.fileExists(atPath: directory.path)
        else { return nil }
        return directory
    }

    /// Whether a write of this kind clones the footage: every one but a save in place, which
    /// keeps the files it has.
    static func clonesOwnMedia(for operation: NSDocument.SaveOperationType) -> Bool {
        operation != .saveOperation && operation != .autosaveInPlaceOperation
    }

    /// Whether a save of this kind to `url` is a Save As onto this document's own package,
    /// however spelled, which `save(to:…)` makes a plain save. AppKit writes some Save As
    /// straight at the destination and clears it first, so the footage would be gone before
    /// anything could carry it.
    func isSaveOntoItself(_ operation: NSDocument.SaveOperationType, _ url: URL) -> Bool {
        guard operation == .saveAsOperation, let fileURL else { return false }
        // Fresh URLs: these may hold values cached before the last save's swap.
        let ids = [url, fileURL].compactMap {
            try? URL(fileURLWithPath: $0.path).resourceValues(
                forKeys: [.fileResourceIdentifierKey]).fileResourceIdentifier
        }
        return ids.count == 2 && ids[0].isEqual(ids[1])
    }

    /// The home's `media/` cloned into the package just written at `url` (`DerivedCarry.copy`:
    /// a clone where the volume can, else a full copy; dates kept, so every cache stays
    /// current). A failure removes that package, which this write made, and is the save's error.
    func cloneOwnMedia(into url: URL) throws {
        guard let directory = ownMediaDirectory else { return }
        do {
            // Listed here, throwing: `DerivedCarry` was written for caches, and passes over a
            // folder it cannot read and a file that has gone.
            _ = try FileManager.default.subpathsOfDirectory(atPath: directory.path)
            let source = directory.deletingLastPathComponent()
            let listing = DerivedCarry.listing([Self.mediaDirectoryName], in: source)
            let made = try DerivedCarry.copy(listing, from: source, to: url, naming: "")
            guard made.files == listing.files.count else {
                throw ReelCoreError(
                    message: "The footage in the project's package changed while it was copied.")
            }
        } catch {
            try? FileManager.default.removeItem(at: url)
            throw error
        }
    }

    // MARK: - A home that changed

    /// Main, from the setters of `fileURL` and `autosavedContentsFileURL`, after the change:
    /// a rename, a move, a Save As or a first save. `old` is the home before it and `titled`
    /// whether that was a `fileURL`. Does nothing for a read, a close, or a save in place.
    func packageHomeDidChange(from old: URL?, titled: Bool) {
        guard Thread.isMainThread, let old, let home = packageHome,
              Self.comparable(old.path) != Self.comparable(home.path)
        else { return }
        // What came along, by name: the only files a path under the old home may be mapped to.
        // After a Save As the old package is still somebody's project, and may gain others.
        let carried = ownMediaDirectory.flatMap {
            try? FileManager.default.subpathsOfDirectory(atPath: $0.path)
        }
        if let carried, !carried.isEmpty {
            for folder in Self.mediaFolders(of: old) {
                formerMedia[folder, default: []].formUnion(carried)
            }
        }
        // The exports queued from here, or from a project that uses this one's footage (#726).
        // An unsaved package needs none: a job from one reads clones. Before this document asks
        // for its renders again, so that a stopped export no longer wants them at the old place.
        if titled { ExportQueueController.shared.follow(self, from: old, to: home) }
        repointCarriedFiles(always: titled)
    }

    /// Main, from the setter of `fileURL`: the caches asked for at the new home, a first save's
    /// included, since a pass under way writes for the old folder and a file given up on was so
    /// there (spec §11 #736). On the next turn, after the setter and whatever save it is part
    /// of; a cache that came along costs a stamp. The passes for the old folder write no more.
    func cacheHomeDidChange(from old: URL?) {
        guard Thread.isMainThread, graphicStore != nil, let home = fileURL,
              old.map({ Self.comparable($0.path) }) != Self.comparable(home.path)
        else { return }
        let former = old?.appendingPathComponent(Self.cacheDirectoryName, isDirectory: true)
        if let folder = former ?? temporaryCacheDirectory {
            MediaImporter.CacheLedger.shared.abandon(cacheDir: folder)
        }
        DispatchQueue.main.async { [weak self] in
            guard let self, self.graphicStore != nil else { return }
            self.generateCaches()
        }
    }

    /// The live handles through `rehomed`, and the window told when they changed, or `always`:
    /// a home that changed, or an edit planned before it did (Consolidate Media's copies, when
    /// the package moved meanwhile). Main only.
    func repointCarriedFiles(always: Bool = false) {
        let before = project
        replaceHandles(rehomed)
        // Without a window there is no preview, and no `cache/` reader, to tell. A first save
        // of a project with no own files changes nothing they read.
        guard graphicStore != nil, always || project !== before else { return }
        projectDidChange(isLive: isLiveEditing)
        // The plan names no file, so §7.6's rebuild rule sees no change: the paths, and the
        // folders of the reversed and rendered sound, did.
        NotificationCenter.default.post(name: .reversedMediaDidChange, object: self)
    }

    /// `handle` with each file that came along from a former home pointed at the present one.
    /// The same handle back when this document never moved. The open-time repair by name does
    /// NOT run here: a live project may hold an offline file of the same name.
    func rehomed(_ handle: ReelProject) -> ReelProject {
        guard !formerMedia.isEmpty else { return handle }
        return Self.mapping(handle, carriedPath)
    }

    /// Where the file at `path` under a former home is now, or nil when it did not come along
    /// from one or is no longer in the present home. A file that is still at `path`, or is
    /// there again, must be the same one: another project may be saved where this one was.
    func carriedPath(_ path: String) -> String? {
        for (folder, names) in formerMedia {
            guard let name = Self.ownName(path, in: [folder]), names.contains(name),
                  let file = ownMediaDirectory?.appendingPathComponent(name).path,
                  let present = Self.identity(of: file)
            else { continue }
            if let old = Self.identity(of: path), !Self.isSameFootage(old, present) { continue }
            return file
        }
        return nil
    }

    private static func identity(of path: String) -> (size: Int64, modified: Date)? {
        guard let found = try? FileManager.default.attributesOfItem(atPath: path),
              let size = found[.size] as? NSNumber, let date = found[.modificationDate] as? Date
        else { return nil }
        return (size.int64Value, date)
    }

    /// A clone and a full copy keep the date; a volume may round it, FAT's to 2 s.
    private static func isSameFootage(
        _ a: (size: Int64, modified: Date), _ b: (size: Int64, modified: Date)
    ) -> Bool {
        a.size == b.size && abs(a.modified.timeIntervalSince(b.modified)) <= 2
    }
}
