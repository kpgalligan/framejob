import Foundation

/// A file whose sound Frame Job could not read to its end (spec §11 #736): its
/// cache pass and both retries are over and the last could not decode it, so
/// nothing more is coming until a pass is asked for it again. Every sentence
/// that says a file is still being analyzed asks here first, because "try again
/// in a moment" is wrong about such a file however long the person waits. A
/// cache missing for another reason (a folder that cannot be written, a file
/// that is offline) is not this.
enum UnreadSound {
    /// After "clip N: ", or a file's name.
    static let reason = "has sound Frame Job couldn't read all of, so it can't be measured. Play "
        + "the file in another app: if it stops early, relink it to a good copy, and if it "
        + "plays through, convert it and import that."

    /// `reason` for a clip playing `media`, else `waiting`.
    static func reason(
        _ media: UInt32?, in document: ProjectDocument, else waiting: String
    ) -> String {
        media.map(document.soundUnread) == true ? reason : waiting
    }

    /// Whether the last pass for `media` in `cacheDirectory` gave up on the
    /// sound of the file the media still names.
    static func holds(_ media: MediaSnapshot, in cacheDirectory: URL?) -> Bool {
        guard let cacheDirectory,
            let path = MediaImporter.CacheLedger.shared.gaveUp(on: media.id, cacheDir: cacheDirectory),
            let url = mediaURL(for: media)
        else { return false }
        return url.standardizedFileURL.path == path
    }
}

extension ProjectDocument {
    /// `generateCaches`, for a caller that asks again and again: a pass asked
    /// for while one runs for the same media takes its place, so asked often
    /// enough none would ever get to give up on its file.
    func generateCachesUnlessRunning() {
        guard let cache = cacheDirectory else { return }
        let urls = mediaURLs()
        for media in project.snapshot.media {
            guard let url = urls[media.id],
                !MediaImporter.CacheLedger.shared.passRunning(for: media.id, cacheDir: cache)
            else { continue }
            MediaImporter.generateCaches(for: media, url: url, in: cache, urls: urls)
        }
    }

    /// Whether this session gave up on reading the sound of `media`'s file.
    func soundUnread(_ media: UInt32) -> Bool {
        project.snapshot.media(media).map {
            UnreadSound.holds($0, in: intendedCacheDirectory)
        } ?? false
    }
}
