import Foundation

/// The export queue (road map 2's phase 7e): the exports a person has
/// confirmed but does not want to sit and watch, run one after another while
/// the editor stays live.
///
/// **There is no AppKit in this file, and that is the design rather than
/// tidiness.** A queue window can be checked by neither of this project's two
/// instruments: the offscreen harness renders an `EditorViewController` into a
/// window and nothing else, and MCP drives the app through tools — and the
/// agent's `export` enqueues here, so a tool reaches this list but never the
/// window (below, spec §11 #326). What a proof CAN do is
/// compile a probe out of the whole of `app/Sources`
/// (`tools/proof/phase6_chrome.py`'s `build_probe`), make one of these,
/// enqueue two jobs, spin the main run loop until `isIdle` and read `jobs`
/// back — without an `NSWindow` ever being ordered front. So the job list and
/// its state machine live here, where a script can reach them, and
/// `ExportQueueWindowController.swift` is a READER of this and nothing else:
/// it holds no job, decides nothing, and closing it stops nothing.
/// `AudioNormalize.swift` and `CaptionLayout.swift` are the same split — the
/// arithmetic where a script can call it, the dialog around it — and phase 5's
/// level meter is the closest sibling, where the MODEL publishes a number
/// precisely so that a proof need not photograph a window.
///
/// **The agent's `export` is a job here (spec §11 #326).** It keeps its
/// refusals synchronous, then enqueues exactly as Add to Queue does and
/// answers the job's id at once; `export_status` follows the job and
/// `cancel_export` calls `cancel` (`AgentServer+ExportStatus.swift`). The
/// queue's own API is unchanged by it: the mirror reads `job(_:)` and
/// observes `didChangeNotification` like the window does, and no tool
/// exists for a person's own queued job.
///
/// **One job at a time, on the MAIN thread, a fresh `Exporter` for each.**
/// `Exporter.export`'s own doc says main-thread-only and one export at a time,
/// and it means both: it schedules a run-loop `Timer` — which must be
/// invalidated on the thread it was scheduled on — and calls its progress and
/// completion handlers on the main thread. So this is a CHAIN and not a pool:
/// `start()` runs the head of the list and each completion runs the next. A
/// `DispatchQueue` of exporters would be the wrong shape whatever the machine's
/// core count, and not only because of the timer — an `Exporter` carries
/// per-export state (`recipeKey`, `cancelRequested`, the loudness scratch
/// buffer), which is why each job gets its own rather than one being reset
/// between jobs. Every method below is main-thread-only for that reason, like
/// the exporter it drives.
///
/// **What a job holds is the whole of what it will write, captured when it was
/// confirmed.** The `ReelProject` is a handle and handles are immutable (spec
/// §5.5) — every edit and every undo makes a NEW one — so a queued write cannot
/// be reached by an edit made after it, and it needs no clone: `Exporter.export`
/// publishes it on a `RecipeSource` key it mints for itself, never the
/// document's, so even the frames the compositor serves this export come from
/// this handle. The document may be edited, undone or CLOSED while the job
/// waits; the handle is retained here and the Rust project behind it lives
/// until the job is gone.
///
/// **And the media URLs are resolved at ENQUEUE, which is what makes them part
/// of that same snapshot.** `ProjectDocument.mediaURLs()` resolves a bookmark
/// and asks the filesystem whether the file is there (`mediaURL(for:)`), so it
/// is a reading of the disk at the moment it is called: resolving at RUN time
/// would silently pick up a Relink… or a moved file from after the job was
/// queued, which is the exact change an immutable job exists to exclude. That
/// rule is structural here rather than remembered — `enqueue` takes a
/// `[UInt32: URL]` and a job holds no document, so there is nothing to ask
/// again later even if somebody wanted to.
///
/// **The REVERSE resolution is the third thing in that snapshot, and it was
/// missing.** Handle immutability covers the project and nothing beside it:
/// which clips play from a pre-rendered backwards file is a reading of the
/// disk too (`ProjectDocument.reverseState`, `ReverseCache.existing`), it
/// cannot be derived from a bare handle, and it lives in a side table keyed by
/// object IDENTITY — which the document overwrites on every edit and removes
/// when it closes. So a job queued from a timeline holding a reversed clip
/// used to answer `.none` the moment anything was edited, and `.none` means
/// "not reversed": the export took the forward asset at the mirrored source
/// window, unslated and unreported. It is captured here at enqueue, exactly as
/// the URLs are, and PINNED to this job's own handle for the length of its
/// write (`ReverseSource.pin`). Anything else the picture depends on that is
/// neither in the handle nor derivable from it joins that list — the measured
/// levels of the gate, the leveller and the de-esser are the latest.
///
/// **A path is not a file, so the files are kept too (spec §11 #726).** Closing
/// a never-saved project deleted its cache folder, and a relink's fresh render
/// the reversed copy before it, under a job that named them; the job then wrote
/// a gap and called it done. `ExportQueueController+Files.swift` holds what a
/// job reads until it ends, and follows an open project's package that moves.
///
/// **A bundled-encoder job also waits for memory (spec §11 CX-18).** An AV1 or VP9 job
/// starts only while `ExportEncoderLedger` admits it: nothing else booked, or the running
/// encoder exports — an Export… sheet's beside this queue's — fitting with it in a quarter
/// of physical memory. A held job says why in its `message` and is PASSED OVER by a later
/// job the ledger admits, an AVFoundation job always; the chain stays one job at a time.
/// The running job is booked from just before its `export` call to its finish, and a
/// booking's end — the queue's own or a sheet's — re-runs `start()` through the ledger's
/// notification.
final class ExportQueueController {
    /// The app's one queue: the export sheet's Add to Queue fills it and
    /// Window ▸ Export Queue shows it.
    static let shared = ExportQueueController()

    /// Where a job is. A closed set with no associated values, so the two
    /// readers ask it different questions without either having to spell a
    /// message: the window's row draws its own wording (which carries a
    /// percentage the state cannot know), and a probe compares the case and
    /// reads `Job.message` for the sentence. The raw values are the same
    /// strings a probe writes into its JSON answer.
    enum State: String {
        /// Queued and not started. The only state a job can be enqueued in.
        case waiting
        /// The one job an `Exporter` is running. At most one at any moment.
        case running
        /// The file landed.
        case completed
        /// Stopped by a person, either before it started or mid-write — in
        /// which case its half-written sibling has been removed and the path
        /// keeps the file it had (spec §11 #531).
        case cancelled
        /// The exporter refused or failed. Its half-written sibling is
        /// removed and the path keeps the file it had, as for a cancel (spec
        /// §11 #531); the message says why.
        case failed

        /// Whether the job is over, however it ended — the test for "may be
        /// removed from the list" and for "no longer holds a project handle
        /// worth keeping".
        var isFinished: Bool { self == .completed || self == .cancelled || self == .failed }
    }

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
        /// What a COMPLETED job's sound measured, read off its exporter at the
        /// finish — the figures the row's message summarises, kept whole for
        /// `export_status`'s `loudness` (spec §11 #326). nil otherwise.
        var loudness: ExportLoudness? = nil

        /// What the row calls this job. The file name and not the path: the
        /// row is narrow, and the full path is the tooltip's job.
        var name: String { destination.lastPathComponent }
    }

    /// Posted after any change to `jobs` — an enqueue, a progress tick, a
    /// finish, a cancel, a removal — with the controller as the `object`, so
    /// an observer of the shared queue is never woken by a probe's own
    /// instance. Main thread, like everything else here.
    static let didChangeNotification = Notification.Name(
        "com.kgalligan.framejob.exportQueueDidChange")

    /// Every job this launch still knows about, in the order they were added.
    /// A finished one stays until it is removed, because "it is done and here
    /// is where it went" is the queue's other job.
    private(set) var jobs: [Job] = []

    /// The exporter running `runningID`'s job, and nil whenever nothing is
    /// running. Set and cleared together with the job's state, so `isIdle` can
    /// be answered from `jobs` alone.
    private var exporter: Exporter?

    /// The handle whose reverse resolution is pinned in `ReverseSource` right
    /// now — the running job's, and nil whenever nothing is running. Held
    /// separately from the job so that `launch` and `finished` are provably one
    /// pin and one release, whatever happens to the list in between.
    private var pinnedProject: ReelProject?

    /// The running job's booking in the encoder ledger (CX-18), nil whenever nothing runs
    /// or the running job is an AVFoundation one. Taken BEFORE `end` in `finished`: the
    /// ledger's post can launch — and book — the next job inside that call.
    private var ledgerToken: UInt64?

    /// The running job that starts again when its exporter has stopped, because
    /// the package it reads moved (#726 (c)); nil otherwise.
    private var restarting: UInt64?
    /// The running job a person asked to stop, which nothing starts again.
    private var stopping: UInt64?

    private let ledger = ExportEncoderLedger.shared

    /// A running job's phase until its exporter's writer exists (#500).
    private static let preparing = "Preparing…"

    /// True only while `start()` is inside `Exporter.export`. An early refusal
    /// — `noPlan`, `emptyTimeline` — completes SYNCHRONOUSLY, so `finished`
    /// can run before `export` has returned; without this flag the next job
    /// would be launched from inside the previous one's stack frame and a
    /// queue of refusals would recurse as deep as it is long. With it, a
    /// re-entrant `start()` is refused and the frame already on the stack
    /// picks the next job up in its own loop.
    private var isLaunching = false

    private var nextID: UInt64 = 1

    /// Internal rather than private, and deliberately: a proof compiles a
    /// probe out of `app/Sources` and makes its OWN queue, so that running two
    /// jobs in a script cannot disturb — or be disturbed by — the app's shared
    /// one. It is the same reason `ExportPresetsStore` is a value a test can
    /// make.
    init() {
        // A booking's end — a sheet's as much as this queue's — may admit a held job.
        NotificationCenter.default.addObserver(
            self, selector: #selector(ledgerChanged(_:)),
            name: ExportEncoderLedger.didChangeNotification, object: ledger)
    }

    @objc private func ledgerChanged(_ note: Notification) { start() }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("ExportQueueController does not support NSCoder")
    }

    // MARK: - Asking

    /// Nothing waiting and nothing running. The queue's own "are we there
    /// yet", and what a probe spins the run loop until.
    ///
    /// Answered from `jobs` rather than from `exporter`, so it means the same
    /// thing to a caller that cannot see the private state.
    var isIdle: Bool {
        !jobs.contains { $0.state == .waiting || $0.state == .running }
    }

    /// The job an exporter is writing right now, if any.
    var runningJob: Job? { jobs.first { $0.state == .running } }

    /// How many are still queued behind it.
    var waitingCount: Int { jobs.filter { $0.state == .waiting }.count }

    func job(_ id: UInt64) -> Job? { jobs.first { $0.id == id } }

    // MARK: - Filling

    /// Adds one confirmed export and starts the queue if it is not already
    /// running. Answers the job's id, so a caller can follow it.
    ///
    /// The arguments are `Exporter.export`'s, and that is not a coincidence:
    /// a job is exactly the call that will be made, held until its turn. Both
    /// `project` and `urls` are read by the CALLER, at the moment the save
    /// panel answered (`EditorViewController.enqueueExport`), which is what
    /// the type doc means by capturing at enqueue.
    ///
    /// **Two jobs may name one file, and the queue still does not refuse it —
    /// but it no longer pretends the person was warned.** The reason first
    /// given here was that "the save panel asked about replacing an existing
    /// file both times", and that is false in exactly the case that matters:
    /// `NSSavePanel` prompts only when something is at the path as Save is
    /// confirmed, and job 1 puts nothing at the destination until it
    /// succeeds — it writes a hidden sibling and renames it over the path only
    /// at its end (spec §11 #531) — so two Add to Queue actions in quick
    /// succession are never asked anything. Refusing here would still be wrong: overwriting your own
    /// export is a thing a person is allowed to do, and the queue must not be
    /// the one place in the app where they may not. What was wrong was the
    /// silence AFTERWARDS, and `finished` is where that is answered — the
    /// earlier row is marked `superseded` the moment a later job to its path
    /// succeeds, so no row goes on offering a file that another job has
    /// since replaced.
    ///
    /// `reverse` is the reverse resolution read with `project`, for a caller
    /// that lets go of the main thread between the two (the agent's `export`):
    /// an edit in between publishes another handle, and this one's answer is
    /// gone. nil reads it here. `draft` is the package of a document that has
    /// never been saved (`ProjectDocument.unsavedPackage`): what the project
    /// names in there is cloned for the job.
    @discardableResult
    func enqueue(
        project: ReelProject, urls: [UInt32: URL], settings: ExportSettings, to url: URL,
        options: RecipeOptions = .none, graphics: GraphicSet? = nil,
        reverse: ReverseResolution? = nil, draft: URL? = nil
    ) -> UInt64 {
        let id = nextID
        nextID += 1
        // The third piece of the enqueue-time snapshot; the type doc
        // says why it cannot be left to be asked again at run time.
        let reverse = reverse ?? ReverseSource.shared.resolution(publishedFor: project)
        let footage = Self.footage(of: project, urls: urls, draft: draft)
        let job = Job(
            id: id, project: footage.project, urls: footage.urls, reverse: reverse,
            settings: settings, destination: url, options: options, graphics: graphics,
            dsp: Self.levels(
                of: project, urls: urls, settings: settings, cache: reverse.cache),
            folder: footage.folder)
        Self.hold(job)
        jobs.append(job)
        didChange()
        start()
        return id
    }

    // MARK: - Running

    /// Runs the first waiting job the encoder ledger admits, if nothing is
    /// running already — passing over a held one (CX-18 (7)). Idempotent
    /// and safe to call at any time: `enqueue` calls it, every completion
    /// calls it, the ledger's change calls it, and a caller may call it itself.
    ///
    /// The loop is for the synchronous-refusal case `isLaunching` describes: a
    /// job the exporter refuses without ever going asynchronous has already
    /// finished by the time `launch` returns, and this frame takes the next
    /// one rather than recursing into it.
    func start() {
        guard !isLaunching else { return }
        isLaunching = true
        defer { isLaunching = false }
        while exporter == nil, let index = jobs.firstIndex(where: {
            $0.state == .waiting && ledger.admits($0.settings)
        }) {
            launch(at: index)
        }
        noteHeld()
    }

    /// Every waiting encoder job's `message` set to why it is held, or cleared when it is
    /// not — leaving out this queue's own running booking, which it waits behind anyway.
    private func noteHeld() {
        var changed = false
        for index in jobs.indices
        where jobs[index].state == .waiting && jobs[index].settings.writer != nil {
            let sentence = ledger.waitingSentence(for: jobs[index].settings, ignoring: ledgerToken)
            if jobs[index].message != sentence {
                jobs[index].message = sentence
                changed = true
            }
        }
        if changed { didChange() }
    }

    /// One job handed to one fresh `Exporter`. The exporter is stored BEFORE
    /// the call, because an early refusal calls back before `export` returns
    /// and `finished` has to find it there.
    private func launch(at index: Int) {
        let job = jobs[index]
        jobs[index].state = .running
        jobs[index].progress = 0
        jobs[index].message = nil
        jobs[index].phase = Self.preparing
        // The job's own reverse resolution, held against its own handle for
        // exactly the length of this write. At most one pin exists at a time,
        // which is the invariant `ReverseSource.pin` asks its callers for and
        // which this class keeps for free by running one job at a time.
        ReverseSource.shared.pin(job.reverse, for: job.project)
        pinnedProject = job.project
        // Booked BEFORE `export`, whose early refusals finish synchronously inside it.
        ledgerToken = ledger.begin(job.settings)
        let exporter = Exporter()
        self.exporter = exporter
        didChange()
        exporter.export(
            project: job.project, urls: job.urls, settings: job.settings, to: job.destination,
            options: job.options, graphics: job.graphics, dsp: job.dsp,
            progress: { [weak self] value in self?.progressed(job.id, value) },
            completion: { [weak self] result in self?.finished(job.id, result) })
    }

    private func progressed(_ id: UInt64, _ value: Double) {
        guard let index = jobs.firstIndex(where: { $0.id == id }),
            jobs[index].state == .running
        else { return }
        jobs[index].progress = min(max(value, 0), 1)
        // The exporter names its own phase while it has one. The progress
        // sheet asks the same question with the same call; a row that said
        // "Writing" through the measurement would be claiming a file that does
        // not exist yet — and so would one that said it before the writer
        // exists (#500).
        jobs[index].phase =
            exporter?.phaseDescription ?? (exporter?.isWriting == true ? nil : Self.preparing)
        didChange()
    }

    /// The one exit for all three outcomes, and the mirror of
    /// `ExportProgressSheetController.finished` — deliberately, because there
    /// must not be two accounts of what finishing an export means. The
    /// exporter is cleared first, so the `start()` at the foot can hand the
    /// next job a fresh one.
    private func finished(_ id: UInt64, _ result: Result<URL, any Error>) {
        // Read BEFORE the exporter is dropped: `Exporter.finish` publishes the
        // measurement and then calls this, so the report is there now and only
        // now.
        let report = exporter?.loudnessReport
        let measured = report.map { " \($0.summary)." } ?? ""
        let warnings = exporter?.graphicWarnings ?? []
        let cursorWarnings = exporter?.cursorWarnings ?? []
        exporter = nil
        // The pin goes with the exporter, and from `pinnedProject` rather than
        // from the job, so that releasing it cannot depend on the job still
        // being in the list. Exactly one release per `launch`, which is what
        // `ReverseSource.pin` asks for; a pin left behind would retain the
        // Rust project for the life of the process.
        if let pinned = pinnedProject {
            ReverseSource.shared.unpin(pinned)
            pinnedProject = nil
        }
        if let index = jobs.firstIndex(where: { $0.id == id }), restarting == id {
            // Whatever it wrote was from before the move: the next `start()` runs it again.
            restarting = nil
            jobs[index].phase = nil
            jobs[index].state = .waiting
            jobs[index].progress = 0
            jobs[index].message = nil
        } else if let index = jobs.firstIndex(where: { $0.id == id }) {
            Self.letGo(jobs[index])
            jobs[index].phase = nil
            switch result {
            case .success(let url):
                jobs[index].state = .completed
                jobs[index].progress = 1
                // Any other COMPLETED row naming this path stops claiming its
                // file now, when this job's file has replaced it (spec §11 #531).
                for other in jobs.indices
                where other != index && jobs[other].state == .completed
                    && jobs[other].destination == jobs[index].destination
                {
                    jobs[other].superseded = true
                }
                jobs[index].graphicWarnings = warnings
                jobs[index].cursorWarnings = cursorWarnings
                jobs[index].loudness = report
                // The count BEFORE the loudness figures: the row truncates
                // its tail (`ExportQueueRowView`).
                jobs[index].message = "Exported “\(url.lastPathComponent)”\(ExportStemsPipeline.summary(jobs[index].settings))."
                    + Exporter.graphicWarningSuffix(warnings, hover: false)
                    + Exporter.cursorWarningSuffix(cursorWarnings, hover: false) + measured
            case .failure(let error):
                if case Exporter.ExportError.cancelled = error {
                    // Nothing to remove: a cancelled job wrote only its hidden
                    // sibling, which `Exporter.finish` has removed, and the
                    // path keeps whatever file it had (spec §11 #531).
                    jobs[index].state = .cancelled
                    jobs[index].progress = 0
                    jobs[index].message = "Cancelled."
                } else {
                    jobs[index].state = .failed
                    jobs[index].progress = 0
                    jobs[index].message = error.localizedDescription
                }
            }
        }
        didChange()
        // Cleared before `end`, whose post may launch and book the next job.
        stopping = nil
        let token = ledgerToken
        ledgerToken = nil
        ledger.end(token)
        start()
    }

    // MARK: - Stopping and tidying

    /// Stops one job, whether it has started or not.
    ///
    /// A WAITING job is simply marked: it has no exporter to stop and no file
    /// to remove, because nothing has been written under its name. A RUNNING
    /// one is asked to stop and answers through `finished`, which is where its
    /// file is removed — one exit, so a cancel from the window and a cancel
    /// from a script clean up identically. A finished job is left alone.
    func cancel(_ id: UInt64) {
        guard let index = jobs.firstIndex(where: { $0.id == id }) else { return }
        switch jobs[index].state {
        case .waiting:
            jobs[index].state = .cancelled
            jobs[index].message = "Cancelled before it started."
            Self.letGo(jobs[index])
            didChange()
        case .running:
            restarting = nil
            stopping = id
            jobs[index].message = "Stopping…"
            exporter?.cancel()
            didChange()
        case .completed, .cancelled, .failed:
            break
        }
    }

    /// Takes `job`, whose files are at new paths, in place of the row it was (`follow`). With
    /// `startingAgain`, or while its exporter is still preparing, a running job is stopped and
    /// runs again from the new paths, unless a person is stopping it.
    func replace(_ job: Job, startingAgain: Bool) {
        guard let index = jobs.firstIndex(where: { $0.id == job.id }) else { return }
        jobs[index] = job
        guard job.state == .running, stopping != job.id,
            startingAgain || exporter?.isWriting != true
        else { return }
        restarting = job.id
        exporter?.cancelForMove()
    }

    /// Stops everything. The WAITING jobs go first and the running one last,
    /// and the order is load-bearing: cancelling the running job posts its
    /// completion, and a completion starts the next waiting job — so stopping
    /// the writer first would start the very jobs this is meant to stop.
    func cancelAll() {
        for job in jobs where job.state == .waiting { cancel(job.id) }
        if let running = runningJob { cancel(running.id) }
    }

    /// Drops one finished row. A job still waiting or running is not removed —
    /// cancel it first, which is what the window's one button does in its two
    /// states.
    func remove(_ id: UInt64) {
        guard let index = jobs.firstIndex(where: { $0.id == id }),
            jobs[index].state.isFinished
        else { return }
        jobs.remove(at: index)
        didChange()
    }

    /// Drops every finished row and leaves the queue itself running.
    func clearFinished() {
        let before = jobs.count
        jobs.removeAll { $0.state.isFinished }
        if jobs.count != before { didChange() }
    }

    private func didChange() {
        NotificationCenter.default.post(name: Self.didChangeNotification, object: self)
    }
}
