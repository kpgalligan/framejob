import Foundation

/// The files a queued job reads, from the moment it is queued to its end (spec §11 #726): held
/// against the app's own deletions, cloned out of an unsaved package, and followed when the open
/// project's package moves.
extension ExportQueueController {

    // MARK: - An unsaved duplicate's footage

    /// A project and its files as a job reads them, and the folder made for them, if any.
    struct Footage {
        var project: ReelProject
        var urls: [UInt32: URL]
        var folder: URL?
    }

    /// `project` and `urls` with every file inside `draft`, an unsaved document's autosaved
    /// package, replaced by a clone in a folder of the job's own (#726 (b)): AppKit deletes that
    /// package when the document is discarded and at its first save. Unchanged when there is no
    /// draft, when nothing is in it, and when a clone fails: the job then reads the draft while
    /// it is there, and `ExportSources` stops it when it is not.
    static func footage(of project: ReelProject, urls: [UInt32: URL], draft: URL?) -> Footage {
        let same = Footage(project: project, urls: urls, folder: nil)
        guard let draft else { return same }
        let folders = ProjectDocument.mediaFolders(of: draft)
        let cursors = project.snapshot.media.compactMap(\.cursor?.path)
            .filter { FileManager.default.fileExists(atPath: $0) }
        let names = Set((urls.values.map(\.path) + cursors)
            .compactMap { ProjectDocument.ownName($0, in: folders) })
        guard !names.isEmpty else { return same }

        let folder = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true)
            .appendingPathComponent("FrameJob", isDirectory: true)
            .appendingPathComponent(UUID().uuidString + "-export", isDirectory: true)
        let files = names.map { "\(ProjectDocument.mediaDirectoryName)/\($0)" }.sorted()
        guard let made = try? DerivedCarry.copy(
                DerivedCarry.Listing(folders: [], files: files), from: draft, to: folder,
                naming: ""),
              made.files == files.count
        else {
            try? FileManager.default.removeItem(at: folder)
            return same
        }
        func cloned(_ path: String) -> URL? {
            ProjectDocument.ownName(path, in: folders).flatMap { name in
                names.contains(name)
                    ? folder.appendingPathComponent(ProjectDocument.mediaDirectoryName)
                        .appendingPathComponent(name) : nil
            }
        }
        return Footage(
            project: ProjectDocument.mapping(project) { cloned($0)?.path },
            urls: urls.mapValues { cloned($0.path) ?? $0 }, folder: folder)
    }

    /// `project`'s sound settings with their measured levels, for a job to keep (#726 (e)); nil
    /// when no clip asks for a level, one is still pending, or a cache they are read from is of
    /// another file: just after a relink the old one is still there, and the job measures later.
    static func levels(
        of project: ReelProject, urls: [UInt32: URL], settings: ExportSettings, cache: URL?
    ) -> AudioDSPParameters? {
        let snapshot = project.snapshot
        let wanting = AudioDynamicsLevels.wanting(snapshot)
        guard !settings.isImageSequence, !wanting.isEmpty, let cache else { return nil }
        for id in Set(wanting.compactMap(\.source.mediaID)) {
            // A file that is offline has only the level it was measured at.
            guard let media = snapshot.media(id), let url = urls[id] else { continue }
            guard let stamp = MediaImporter.CacheStamp.stamp(for: media, url: url),
                MediaImporter.readLoudnessStamp(
                    at: MediaImporter.loudnessMarkerURL(for: id, in: cache))?.source == stamp
            else { return nil }
            // The leveler's speech, where it is read from its cache.
            if media.speech == nil, let speech = MediaImporter.readSpeechStamp(
                at: MediaImporter.speechMarkerURL(for: id, in: cache)),
                speech != MediaImporter.SpeechStamp(stamp) {
                return nil
            }
        }
        let measured = AudioDSPParameters.measured(project: project, cache: cache)
        return measured.pendingLevels.isEmpty ? measured : nil
    }

    // MARK: - Held until the job ends

    /// Holds what `job` reads and the app may delete: its reversed copies, its cache folder and its
    /// written filters' (an unsaved project's, spec §11 WF-29 (f)).
    static func hold(_ job: Job) {
        ExportHeldFiles.shared.hold(
            Array(job.reverse.ready.values)
                + [job.reverse.cache, job.reverse.filters].compactMap { $0 },
            for: job.token)
    }

    /// The job is over, however it ended: what it held may go, and its own folder does.
    static func letGo(_ job: Job) {
        ExportHeldFiles.shared.release(job.token)
        if let folder = job.folder { try? FileManager.default.removeItem(at: folder) }
    }

    // MARK: - A package that moved

    /// `document`'s package moved from `old` to `new`: every job not over yet reads what came
    /// along from there (#726 (c)). Nothing changes while `old` still holds a project, which is
    /// a Save As, nor for a file that is still where it was. Main, from
    /// `ProjectDocument.packageHomeDidChange`, once the document knows its former home and
    /// before it re-points its own paths and asks for its renders again.
    func follow(_ document: ProjectDocument, from old: URL, to new: URL) {
        let files = FileManager.default
        // Its `project.json` and not the folder: a render landing just now can make that again.
        guard !files.fileExists(
            atPath: old.appendingPathComponent(ProjectDocument.projectFileName).path)
        else { return }
        let caches = ProjectDocument.folders(ProjectDocument.cacheDirectoryName, of: old)
        let cache = new.appendingPathComponent(
            ProjectDocument.cacheDirectoryName, isDirectory: true)
        let filterFolders = ProjectDocument.folders(ProjectDocument.filtersDirectoryName, of: old)
        let filters = new.appendingPathComponent(
            ProjectDocument.filtersDirectoryName, isDirectory: true)
        func carried(_ url: URL) -> URL? {
            if filterFolders.contains(ProjectDocument.comparable(url.path)) { return filters }
            if let name = ProjectDocument.ownName(url.path, in: filterFolders) {
                return filters.appendingPathComponent(name)
            }
            if caches.contains(ProjectDocument.comparable(url.path)) { return cache }
            return ProjectDocument.ownName(url.path, in: caches)
                .map { cache.appendingPathComponent($0) }
        }
        // The document maps every former home's files, and a Save As leaves the first one whole.
        func footage(_ path: String) -> String? {
            files.fileExists(atPath: path) ? nil : document.carriedPath(path)
        }
        ExportHeldFiles.shared.moved(carried)
        for job in jobs where !job.state.isFinished {
            var next = job
            next.project = ProjectDocument.mapping(job.project, footage)
            next.urls = job.urls.mapValues { url in
                footage(url.path).map { URL(fileURLWithPath: $0) } ?? url
            }
            next.reverse = job.reverse.moved(carried)
            let moved = next.project !== job.project || next.urls != job.urls
                || next.reverse.ready != job.reverse.ready
                || next.reverse.filters != job.reverse.filters
            guard moved || next.reverse != job.reverse else { continue }
            Self.hold(next)
            replace(next, startingAgain: moved || job.readsCacheWhileWriting)
        }
    }
}

extension ExportQueueController.Job {
    /// Whether the cache folder still matters once the file is being written: a clip's masks are
    /// looked up as it is drawn, each stem is built from there, and the sound's renders stay
    /// wanted there until the export ends — `RampAudioRenders` would make them, and the old
    /// package's folder, again (#726 (c)).
    var readsCacheWhileWriting: Bool {
        if !settings.stems.isEmpty { return true }
        let snapshot = project.snapshot
        let sound = AudioDSPParameters(snapshot: snapshot)
        if !settings.isImageSequence, sound.isolates || sound.voices
            || project.planJSON.contains("\"ramp\":") {
            return true
        }
        return (snapshot.clips + snapshot.nests.flatMap(\.clips)).contains {
            $0.video?.cutout != nil
        }
    }
}

extension ReverseResolution {
    /// The same resolution with each path `map` answers for in its new place.
    func moved(_ map: (URL) -> URL?) -> ReverseResolution {
        var next = ReverseResolution(ready: ready.mapValues { map($0) ?? $0 }, pending: pending)
        next.rampAudio = rampAudio.map { map($0) ?? $0 }
        next.isolated = isolated.map { map($0) ?? $0 }
        next.cache = cache.map { map($0) ?? $0 }
        next.filters = filters.map { map($0) ?? $0 }
        return next
    }
}
