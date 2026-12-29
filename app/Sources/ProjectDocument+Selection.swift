import Foundation

/// Which track a command without one acts on, and a selection set after an edit
/// (spec §11 #751, #769).
extension ProjectDocument {
    /// The track a command with no track argument of its own acts on: the
    /// EARLIEST selected clip's, the front-most of those that start together,
    /// else the front-most track (`tracks` is back to front, so the last).
    ///
    /// Every such command reads it: the Track menu, Close Gap, Select All on
    /// Track, and Insert and Overwrite at Playhead, which the media row has too
    /// and which cannot reach the editor. A second spelling would let two
    /// commands on one selection act on two tracks.
    var targetTrack: UInt32? {
        // The edited project: with a nest open, "the track a command with no
        // track argument acts on" is one of the NEST's, and the op that names
        // it carries the scope.
        let snapshot = editedProject.snapshot
        func depth(_ clip: ClipSnapshot) -> Int { snapshot.trackIndex(of: clip.track) ?? 0 }
        let first = snapshot.clips.filter { selection.contains($0.id) }.min {
            $0.start != $1.start ? $0.start < $1.start : depth($0) > depth($1)
        }
        return first?.track ?? snapshot.tracks.last?.id
    }

    /// Selects `ids` and draws it. An edit posts before the selection is moved,
    /// so a selection set after one is on no screen until something else posts.
    /// Only for an edit that has LANDED: a refused one made no such clips, and
    /// this would clear the selection instead.
    func selectAfterEdit(_ ids: Set<UInt32>) {
        selection = ids.intersection(editedProject.snapshot.clips.map(\.id))
        NotificationCenter.default.post(
            name: .projectDocumentDidChange, object: self, userInfo: ["isLive": false])
    }
}
