import Foundation

/// An AV1 movie whose `sdtp` calls a sample disposable, opened through a copy (spec §11
/// #216-S). ffmpeg writes that table for an SVT-AV1 track whose temporal units hold hidden
/// reference frames, and AVFoundation skips such samples when it seeks, so every frame
/// between two keyframes fails to decode. The copy is the file cloned (`copyfile` with
/// `COPYFILE_CLONE`, which falls back to a copy where the volume cannot clone) into
/// `Rewrapped/` under `FFmpegRewrap.destination(for:)`'s digest name, with the core renaming
/// the table `free` (`ReelContainer.dropDisposableAV1`): four bytes, nothing else moved. It is
/// #216-R's built-in copy in every other respect: probed by `MediaImporter.probeCopy`,
/// recorded with the file as its `original` (#228-O), made again at open when it is gone, and
/// reused by a second import of the same file. It reports no progress and has no Cancel
/// (#216-S (d)).
///
/// Await-free (spec §11 W-8).
enum AV1DisposableCopy {
    /// Whether `url` is a movie with such a table (`rc_container_has_disposable_av1`); false
    /// for anything the core cannot walk as a movie.
    static func needed(_ url: URL) -> Bool {
        ReelContainer.hasDisposableAV1(at: url)
    }

    /// Held across the existence re-check and the copy, so two imports of one file copy it
    /// once (`ContainerRewrap.assist`'s rule).
    private static let lock = NSLock()

    /// The copy of `source`: one already at its digest name, else a new one. A failure leaves
    /// no file, and throws a `ContainerRewrapError` naming `source`.
    static func assist(_ source: URL) throws -> URL {
        if let existing = FFmpegRewrap.existingRewrap(of: source) { return existing }
        guard let destination = FFmpegRewrap.destination(for: source) else {
            throw ContainerRewrapError.failed(source, reason: "the copy folder could not be found")
        }
        lock.lock()
        defer { lock.unlock() }
        let manager = FileManager.default
        if manager.fileExists(atPath: destination.path) { return destination }
        let folder = destination.deletingLastPathComponent()
        do {
            try AppSupport.ensureDirectory(folder)
        } catch {
            throw ContainerRewrapError.failed(source, reason: "the copy folder could not be created")
        }
        try checkSpace(source, folder: folder)
        let partial = destination.deletingPathExtension().appendingPathExtension("partial.mov")
        try? manager.removeItem(at: partial)
        do {
            guard copyfile(source.path, partial.path, nil, copyfile_flags_t(COPYFILE_CLONE)) == 0
            else {
                throw ReelCoreError(message: String(cString: strerror(errno)))
            }
            SavedFileLock.makeWritable(partial)  // the clone has the original's mode (#831)
            try ReelContainer.dropDisposableAV1(at: partial)
            try manager.moveItem(at: partial, to: destination)
        } catch {
            try? manager.removeItem(at: partial)
            let reason = (error as? ReelCoreError)?.message ?? error.localizedDescription
            throw ContainerRewrapError.failed(source, reason: reason)
        }
        return destination
    }

    /// Refuses, in #216-R's sentence, a copy onto another volume with less free space than the
    /// file's size. A clone on the file's own volume takes no space, so it is never refused;
    /// a size or a capacity that cannot be read refuses nothing.
    private static func checkSpace(_ source: URL, folder: URL) throws {
        let from = try? source.resourceValues(forKeys: [.volumeIdentifierKey, .fileSizeKey])
        let to = try? folder.resourceValues(forKeys: [
            .volumeIdentifierKey, .volumeAvailableCapacityForImportantUsageKey,
            .volumeLocalizedNameKey, .volumeNameKey,
        ])
        if let a = from?.volumeIdentifier as? NSObject, let b = to?.volumeIdentifier as? NSObject,
            a.isEqual(b)
        {
            return
        }
        guard let free = to?.volumeAvailableCapacityForImportantUsage, let size = from?.fileSize
        else { return }
        let needed = Int64(size)
        guard free < needed else { return }
        let volume = to?.volumeLocalizedName ?? to?.volumeName ?? "the disk"
        throw ContainerRewrapError.noSpace(
            source,
            sentence: ContainerRewrap.spaceRefusal(
                fileName: source.lastPathComponent, needed: needed, free: free, volume: volume))
    }
}
