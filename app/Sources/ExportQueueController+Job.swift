import Foundation

/// One job of the export queue: what was asked for, as it stood when it was queued, and how it is
/// going. A pure move out of `ExportQueueController.swift`, whose type doc says why each piece is
/// captured then.
extension ExportQueueController {
    /// One confirmed export. Everything it needs was read when it was
    /// enqueued; see the type doc for why that is the whole point of it.
    struct Job {
        /// Monotonic within one launch. The window's rows and every method
        /// below address a job by this rather than by index, because a job can
        /// be removed from the middle of the list while a later one runs.
        let id: UInt64
        /// This job's name in `ExportHeldFiles`, unique across queues.
        let token = UUID()
        /// The timeline as it was confirmed — immutable, and retained here, so
        /// the document behind it may be edited, undone or closed.
        ///
        /// A FINISHED job goes on holding it, and that is a real cost stated
        /// rather than hidden: a handle is the project's model and not its
        /// media, so it is JSON-sized, and Clear Finished (or Remove) is what
        /// releases it along with the row that says where the file went.
        /// Dropping the handle at the finish would buy those bytes back and
        /// cost the field its `let` — an immutable job whose contents change
        /// once is a harder thing to reason about than a list somebody tidies.
        ///
        /// It and the two below change only when the package they name moves
        /// (`follow`, #726 (c)): the same files at their new paths.
        var project: ReelProject
        /// The media files as they resolved AT ENQUEUE.
        var urls: [UInt32: URL]
        /// Which of this timeline's clips play from a pre-rendered backwards
        /// file, as that resolved AT ENQUEUE — the type doc's third piece of
        /// the snapshot. Read from `ReverseSource` here and published back to
        /// it under this job's own handle while the job runs, because the
        /// document's copy is overwritten by the next edit and dropped when it
        /// closes.
        var reverse: ReverseResolution
        let settings: ExportSettings
        let destination: URL
        /// What this export asks of the PICTURE besides the timeline — the
        /// burn-in (`RecipeOptions`). Carried per job, because two jobs from
        /// one document may legitimately differ in it.
        let options: RecipeOptions
        /// The document's compiled graphics as they stood AT ENQUEUE (G-13) —
        /// the type doc's list again: a module saved after Add to Queue is not
        /// in the handle, and the document's set is swapped by that save and
        /// dropped when it closes. `Exporter.export` pins it for the write.
        let graphics: GraphicSet?
        /// The sound settings with every level they are relative to, measured
        /// AT ENQUEUE (#726 (e)): the loudness cache is per media id, so a
        /// relink changes what a later reading answers. nil when nothing asks
        /// for a level, or one was still pending: the job then measures.
        let dsp: AudioDSPParameters?
        /// The job's own folder of clones, for one queued from an unsaved
        /// duplicate (#726 (b)); removed when the job ends.
        let folder: URL?
        var state: State = .waiting
        /// 0…1, and only meaningful while `state` is `.running`.
        var progress: Double = 0
        /// The line a person reads when it is over: what was written and what
        /// the file measured, or why it stopped — plus the one thing worth
        /// saying mid-flight, that a cancel is in hand. While it waits, the
        /// ledger's sentence when the memory limit holds it (CX-18), else nil.
        var message: String?
        /// What the exporter says it is doing right now, or nil for "writing",
        /// which is the caller's own wording. Two phases: "Preparing…" from
        /// `launch` until the exporter's writer exists — the renders, masks and
        /// measurements a job waits for, with nothing on disk (#500) — and the
        /// loudness measurement, which on an audio-only export is half the wait
        /// and the half where nothing is on disk yet.
        ///
        /// A field of its own rather than a use of `message`, because the two
        /// are written by different things at the same time: the progress tick
        /// arrives ten times a second and would otherwise wipe the "Stopping…"
        /// a person had just asked for.
        var phase: String?
        /// Set on a COMPLETED job when a later job to the same path SUCCEEDS,
        /// because from that moment this row's file is not this row's any more
        /// (spec §11 #531). Until then it is: every export writes a hidden
        /// sibling and renames it over the path only on its success, so a
        /// later job that fails or is cancelled leaves this row's file as it
        /// was.
        ///
        /// The row stops claiming "Exported …" and stops offering Show in
        /// Finder. It is a fact about what happened rather than a state: the
        /// job really did complete, and rewriting its `state` would lose that.
        var superseded: Bool = false
        /// What the graphics warned while a COMPLETED job's file was drawn
        /// (G-24 (c)): the row's count and its tooltip's list.
        var graphicWarnings: [ExportGraphicWarning] = []
        var cursorWarnings: [ExportCursorWarning] = []  // spec §11 CU-37 (c)
        var reverseWarnings: [ExportReverseWarning] = []  // spec §11 #734 (c)
        /// What a COMPLETED job's sound measured, read off its exporter at the
        /// finish — the figures the row's message summarises, kept whole for
        /// `export_status`'s `loudness` (spec §11 #326). nil otherwise.
        var loudness: ExportLoudness? = nil

        /// What the row calls this job. The file name and not the path: the
        /// row is narrow, and the full path is the tooltip's job.
        var name: String { destination.lastPathComponent }
    }
}
