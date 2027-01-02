import Foundation

/// Which of the project's media are on disk, and which are gone.
extension ProjectDocument {
    /// Every media entry that resolves to a file on disk. `Playback` and
    /// `CompositionBuilder` take this; an id missing from it is missing
    /// media and renders as a slate (spec §5.6).
    func mediaURLs() -> [UInt32: URL] {
        var urls: [UInt32: URL] = [:]
        for media in project.snapshot.media {
            if let url = mediaURL(for: media) { urls[media.id] = url }
        }
        return urls
    }

    /// Media whose file is gone. The Media tab badges these and offers
    /// Relink…; the project opened anyway.
    var missingMedia: [MediaSnapshot] {
        project.snapshot.media.filter { mediaURL(for: $0) == nil }
    }
}
