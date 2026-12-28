// app/Sources/ProjectDocument+Import.swift — File > Add Media… and every drop
// into an open project, and the Media tab's and the missing-media sheet's
// relinks: the probe chain and the one grouped commit, for both.
//
// A pure move out of `ProjectDocument.swift` (road map 10, G3a), which is
// over the ~600-line cap and gave this up before taking the `graphics/`
// store's lines. `present(_:)`, internal so this file can reach it, lives in
// `+Alerts`.

import AppKit

extension ProjectDocument {
    // MARK: - Media import

    /// File > Add Media… and every drop that adds files to an OPEN project.
    /// A folder among `urls` is replaced, in place, by the media files
    /// directly inside it (`MediaFolder.expand`, spec §11 #497), so one with
    /// nothing to add adds nothing and says nothing. A folder whose items
    /// cannot be listed is presented first, in `MediaFolder.Unreadable`'s
    /// sentence (the one `import_media` refuses with), and the rest of `urls`
    /// still goes on. Probing is asynchronous, so the files are probed one at
    /// a time and the whole batch commits as ONE undo step; `completion` gets
    /// the new media ids in the order the files were given, on the main
    /// thread.
    func importMedia(_ urls: [URL], completion: (([UInt32]) -> Void)? = nil) {
        let (files, unreadable) = MediaFolder.expand(urls)
        for folder in unreadable { present(folder) }
        guard !files.isEmpty else {
            completion?([])
            return
        }
        probeNext(files, index: 0, descriptors: [], completion: completion)
    }

    private func probeNext(
        _ urls: [URL], index: Int, descriptors: [MediaDescriptor],
        completion: (([UInt32]) -> Void)?
    ) {
        guard index < urls.count else {
            // Two statements, never `completion?(commitImport(descriptors))`:
            // optional chaining skips the ARGUMENT too, so with no completion
            // — File ▸ Add Media… and a Media-tab drop pass none — the files
            // were probed and never added, with no beep and no error.
            let added = commitImport(descriptors)
            completion?(added)
            return
        }
        MediaImporter.probe(url: urls[index], mayAsk: true, watch: Self.copyWatch) {
            [weak self] result in
            guard let self = self else { return }
            var collected = descriptors
            switch result {
            case .success(let descriptor):
                collected.append(descriptor)
            case .failure(let error) where Self.isCancelledCopy(error):
                break  // the person's Cancel: the file is left out, unannounced
            case .failure(let error):
                // One unreadable file must not lose the rest of the drop.
                self.present(error)
            }
            self.probeNext(
                urls, index: index + 1, descriptors: collected, completion: completion)
        }
    }

    private func commitImport(_ descriptors: [MediaDescriptor]) -> [UInt32] {
        guard !descriptors.isEmpty else { return [] }
        let before = Set(project.snapshot.media.map { $0.id })
        performGroupedEdit(
            descriptors.count == 1 ? "Add Media" : "Add \(descriptors.count) Media Files",
            descriptors.map { ReelOp.addMedia(descriptor: $0) })
        let added = project.snapshot.media.filter { !before.contains($0.id) }
        generateCaches()
        return added.map { $0.id }
    }

    // MARK: - Relink (spec §11, #63)

    /// The Media tab's Relink… and the missing-media sheet's Relink: each
    /// chosen file is probed in order through import's own
    /// `MediaImporter.probe` (ffmpeg's opt-in step included), an unreadable
    /// one is presented and skipped, and every probed relink commits as ONE
    /// undo step, then the cache pass. The path and bookmark are the
    /// descriptor's — the rewrapped `.mov` when ffmpeg converted — and the
    /// core takes the file's duration, size, rate and flags from its probe,
    /// refuses a file of another kind in its own sentence, and holds a clip
    /// that runs past a shorter file's end to it.
    ///
    /// `alertingRefusals` is the sheet's (#180): #88's fold answers a list
    /// that applied with no refusal, so the ops are tried first on the
    /// project as it stands, and after the commit and the cache pass each
    /// refused sentence is presented, verbatim and in order. The Media tab
    /// passes one op and keeps the default: the fold's beep and CI-10 strip.
    /// On both doors an unreadable file is presented at once; `present(_:)`
    /// shows each alert in turn.
    func relinkMedia(_ choices: [(media: UInt32, url: URL)], alertingRefusals: Bool = false) {
        let asked = choices.compactMap { project.snapshot.media($0.media) }
        relinksAsked += 1
        relinkNext(
            choices, asked: asked, number: relinksAsked, index: 0, ops: [],
            alertingRefusals: alertingRefusals)
    }

    private func relinkNext(
        _ choices: [(media: UInt32, url: URL)], asked: [MediaSnapshot], number: Int, index: Int,
        ops: [ReelOp], alertingRefusals: Bool
    ) {
        guard index < choices.count else {
            // Reading a file can take minutes, and an agent may relink or remove the media
            // meanwhile: that choice is dropped, and said (spec §11 #832 (f)).
            // Between two choices of the person's own the later one stands, with nothing to say.
            func own(_ entry: MediaSnapshot) -> Int? {
                guard let last = relinksLanded[entry.id],
                    last.path == project.snapshot.media(entry.id)?.path
                else { return nil }
                return last.asked
            }
            let changed = asked.filter { !stillNames($0) }
            for entry in changed where own(entry) == nil {
                present(RelinkOvertakenAlert(name: entry.name))
            }
            let late = Set(changed.filter { own($0).map { $0 > number } ?? true }.map(\.id))
            let ops = ops.filter { op in
                !((op.args["media"] as? NSNumber).map { late.contains($0.uint32Value) } ?? false)
            }
            guard !ops.isEmpty else { return }
            let refusals = alertingRefusals ? relinkRefusals(ops) : []
            // The probe's completion is not an AppKit event: the grouped
            // entry point is mandatory (app/CLAUDE.md's undo pitfall).
            performGroupedEdit("Relink Media", ops)
            for entry in asked where !late.contains(entry.id) {
                relinksLanded[entry.id] = project.snapshot.media(entry.id).map { ($0.path, number) }
            }
            generateCaches()
            for refusal in refusals { present(RelinkRefusalAlert(refusal: refusal)) }
            return
        }
        let choice = choices[index]
        MediaImporter.probe(url: choice.url, mayAsk: true, watch: Self.copyWatch) {
            [weak self] result in
            guard let self = self else { return }
            var collected = ops
            switch result {
            case .success(let probed):
                // The cursor file beside the new movie, else the one kept (spec §11 CU-38 (a)).
                let descriptor = MediaImporter.relinkProbe(
                    probed, current: self.project.snapshot.media(choice.media))
                collected.append(
                    .relinkMedia(
                        media: choice.media, path: descriptor.path,
                        bookmark: descriptor.bookmark, probe: descriptor))
            case .failure(let error) where Self.isCancelledCopy(error):
                break  // the person's Cancel: this relink is left out, unannounced
            case .failure(let error):
                // One unreadable file must not lose the rest of the sheet.
                self.present(error)
            }
            self.relinkNext(
                choices, asked: asked, number: number, index: index + 1, ops: collected,
                alertingRefusals: alertingRefusals)
        }
    }

    /// Every refusal `ops` would meet, in order: walked over `project` as
    /// `ReelProject.applying(_:)` walks a list, each op on the last applied
    /// result. A throw ends the walk; the commit presents it.
    private func relinkRefusals(_ ops: [ReelOp]) -> [ReelRefusal] {
        var current = project
        var refusals: [ReelRefusal] = []
        for op in ops {
            guard let edit = try? current.applying(op) else { break }
            switch edit {
            case .applied(let next): current = next
            case .identity: break
            case .refused(let refusal): refusals.append(refusal)
            }
        }
        return refusals
    }

    /// One refused relink as an alert: the core's sentence, verbatim.
    struct RelinkRefusalAlert: LocalizedError {
        let refusal: ReelRefusal
        var errorDescription: String? { refusal.reason }
    }

    /// A relink that came too late, as an alert.
    struct RelinkOvertakenAlert: LocalizedError {
        let name: String
        var errorDescription: String? {
            "“\(name)” was relinked or removed while the file you chose was being read, so it was "
                + "left as it is now."
        }
    }

    // MARK: - The copy's progress window (spec §11 #228-P)

    /// The watch `probeNext` and `relinkNext` pass, so a WebM or Matroska
    /// copy shows its progress window. Main-only; a probe wraps it, and the
    /// app never reassigns it.
    static var copyWatch: RewrapWatch = RewrapProgressWindowController.watch

    /// `readMediaFile`'s probe: File ▸ Open, a Finder double-click and a
    /// drop on the Dock or a window read on NSDocumentController's
    /// concurrent queue, so a copy there shows the window. On the main
    /// thread no watch is passed; an agent's `open_project` reads off main
    /// inside `withoutAsking`, where `probeBlocking` drops it (#231). The
    /// person's Cancel answers `CocoaError(.userCancelled)`, which opens no
    /// project and which no door presents.
    static func probeForOpening(
        _ url: URL, watch: RewrapWatch? = RewrapProgressWindowController.watch
    ) throws -> MediaDescriptor {
        do {
            return try MediaImporter.probeBlocking(
                url: url, watch: Thread.isMainThread ? nil : watch)
        } catch ContainerRewrapError.cancelled {
            throw CocoaError(.userCancelled)
        }
    }

    /// Whether `error` is the person's Cancel of a copy, which is never
    /// presented.
    static func isCancelledCopy(_ error: any Error) -> Bool {
        if case ContainerRewrapError.cancelled = error { return true }
        return false
    }
}
