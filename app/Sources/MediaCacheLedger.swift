import Foundation

/// The bookkeeping under `generateCaches`: which pass is current for a media,
/// which task a new pass waits for, and which saves of a package are in
/// flight. Nothing here awaits — the awaiting is `MediaImporter.swift`'s —
/// so it is an `extension MediaImporter` in a file of its own, the shape
/// `MediaCacheFiles.swift` has for the same reason.
extension MediaImporter {

    /// One pass as the ledger handed it out: its key (cache directory and
    /// media id), the generation it belongs to, and its ticket. A pass asks
    /// `isCurrent()` before each write it makes and publishes its markers,
    /// waveform and voice file only through `CacheLedger.publish`, which asks
    /// the same question under the ledger's lock.
    ///
    /// `hold` is a probe's pause, run first in `isCurrent()` and never under
    /// the lock; it is nil in the product.
    struct CachePass: Sendable {
        let key: String
        let generation: Int
        let ticket: Int
        var hold: (@Sendable () -> Void)? = nil

        /// `hold`, then whether this pass's generation is still its key's
        /// latest.
        func isCurrent() -> Bool {
            hold?()
            return CacheLedger.shared.isCurrent(self)
        }

        /// Called last, on every path out of the pass's task.
        func done() {
            CacheLedger.shared.finish(self)
        }
    }

    /// One CURRENT pass per (cache directory, media id): a superseded pass
    /// may still be finishing beside it, writing nothing more. And no
    /// publication while a save of the package is in flight.
    ///
    /// **Order.** Each pass carries the URL the media resolved to when it
    /// was asked for, so passes for one URL run in the order they were asked
    /// for: `enqueue` calls `make` under the lock with the task enqueued
    /// before it, and the task awaits that one. A lock rather than an actor,
    /// because an actor is reached from synchronous code only through a
    /// `Task` hop, and two hops from one thread are not ordered.
    ///
    /// **Generations.** A pass asked for ANOTHER file (a relink, a file
    /// changed under the same id) starts a new generation. The running task
    /// is cancelled, the new pass waits for it at most `waitLimit`, and every
    /// pass of an older generation stops writing: each frame, each head
    /// clear and each publication asks whether its generation is still the
    /// latest. So a pass stuck inside one AVFoundation call on a stalled
    /// volume no longer holds a relink AWAY from it, and when it wakes it
    /// certifies nothing. A pass for the same file keeps the generation and
    /// waits in call order, as before; the record of the last URL asked for
    /// outlives `finish`. A pass asked with another Camera Log `input` than
    /// the last (spec §11 GR-21) starts a new generation the same way.
    ///
    /// **Saves.** A save of a titled document lists the package for its lazy
    /// `cache/` wrapper and later swaps the new package in, so a file written
    /// between the two goes with the old package. `ProjectDocument`'s save
    /// override announces each save (`saveBegan` … `saveEnded`), and
    /// `publish` runs its body only while no save of that directory is in
    /// flight, waiting up to `waitLimit` for one to end; a save waits the
    /// same limit for a publication already being written. A save whose
    /// completion never arrives stops counting `saveLimit` after it began.
    ///
    /// One `NSCondition` guards all of it, and under it the ledger touches
    /// only its own state: never `CachePass.isCurrent()`, a `hold`, a
    /// `publish` body or another public method of its own.
    final class CacheLedger: @unchecked Sendable {
        static let shared = CacheLedger()
        /// How long a superseding pass waits for the one it cancelled, a
        /// publication for a save, and a save for a publication.
        static let waitLimit: TimeInterval = 30
        /// How long a save counts as in flight without its completion:
        /// `save_project`'s own ceiling (`AgentServer+Project.swift`).
        static let saveLimit: TimeInterval = 120

        private let condition = NSCondition()
        private var running: [String: (ticket: Int, task: Task<Void, Never>)] = [:]
        private var latest: [String: (generation: Int, path: String, input: MediaColor?)] = [:]
        private var nextTicket = 0
        private var saves: [String: [Int: Date]] = [:]
        private var nextSave = 0
        private var publishing: [String: Int] = [:]
        /// The media whose sound no attempt of a pass could read: the file's
        /// path under its pass key.
        private var unread: [String: String] = [:]
        /// The tickets of the passes whose latest attempt read a file it could
        /// open and did not get all of its sound.
        private var misread: Set<Int> = []

        /// Hands `make` the task to wait for, whether that wait is bounded
        /// (a superseded task), and the new pass; `make` only creates the
        /// task, under the lock.
        func enqueue(
            cacheDir: URL, media: UInt32, url: URL, input: MediaColor? = nil,
            _ make: (Task<Void, Never>?, Bool, CachePass) -> Task<Void, Never>
        ) {
            let key = "\(cacheDir.standardizedFileURL.path)\u{0}\(media)"
            let path = url.standardizedFileURL.path
            condition.lock()
            defer { condition.unlock() }
            unread[key] = nil
            let previous = running[key]?.task
            var bounded = false
            var generation = latest[key]?.generation ?? 0
            if latest[key]?.path != path || latest[key]?.input != input {
                generation += 1
                latest[key] = (generation, path, input)
                if let previous {
                    previous.cancel()
                    bounded = true
                }
            }
            nextTicket += 1
            let pass = CachePass(key: key, generation: generation, ticket: nextTicket)
            running[key] = (nextTicket, make(previous, bounded, pass))
        }

        /// The `input` the last pass asked for `media` in `cacheDir` carried;
        /// nil when none was asked or the last asked nil.
        func lastInput(cacheDir: URL, media: UInt32) -> MediaColor? {
            let key = "\(cacheDir.standardizedFileURL.path)\u{0}\(media)"
            condition.lock()
            defer { condition.unlock() }
            return latest[key]?.input ?? nil
        }

        /// Supersedes every pass of `cacheDir`, a folder its document has
        /// left: they write nothing more, and so do not make the folder again
        /// where a package used to be (spec §11 #736).
        func abandon(cacheDir: URL) {
            let folder = "\(cacheDir.standardizedFileURL.path)\u{0}"
            condition.lock()
            defer { condition.unlock() }
            for (key, pass) in running where key.hasPrefix(folder) {
                latest[key]?.generation += 1
                pass.task.cancel()
            }
        }

        /// Whether a pass for `media` in `cacheDir` has not ended yet.
        func passRunning(for media: UInt32, cacheDir: URL) -> Bool {
            condition.lock()
            defer { condition.unlock() }
            return running["\(cacheDir.standardizedFileURL.path)\u{0}\(media)"] != nil
        }

        func isCurrent(_ pass: CachePass) -> Bool {
            condition.lock()
            defer { condition.unlock() }
            return currentLocked(pass)
        }

        /// Whether `pass`'s attempt failed at READING its file, as against a
        /// cache that could not be written or a file that was not there.
        func attempt(_ pass: CachePass, misread failed: Bool) {
            condition.lock()
            defer { condition.unlock() }
            if failed { misread.insert(pass.ticket) } else { misread.remove(pass.ticket) }
        }

        /// Remembers that `pass` tried every retry and the last could not read
        /// its file's sound, until a pass is asked for that media again (spec
        /// §11 #736). Answers false when the last attempt failed otherwise,
        /// and for a superseded pass or one with another queued behind it.
        func giveUp(_ pass: CachePass) -> Bool {
            condition.lock()
            defer { condition.unlock() }
            guard misread.contains(pass.ticket), currentLocked(pass),
                running[pass.key]?.ticket == pass.ticket, let path = latest[pass.key]?.path
            else { return false }
            unread[pass.key] = path
            return true
        }

        /// The path of the file whose sound the last pass for `media` in
        /// `cacheDir` gave up on; nil when it did not.
        func gaveUp(on media: UInt32, cacheDir: URL) -> String? {
            condition.lock()
            defer { condition.unlock() }
            return unread["\(cacheDir.standardizedFileURL.path)\u{0}\(media)"]
        }

        /// Drops the entry a finished pass made, unless a later pass has
        /// already replaced it — that one is still owed its wait.
        func finish(_ pass: CachePass) {
            condition.lock()
            defer { condition.unlock() }
            misread.remove(pass.ticket)
            if running[pass.key]?.ticket == pass.ticket { running[pass.key] = nil }
        }

        /// Records a save of `cacheDir`, after waiting up to `waitLimit` for
        /// any publication being written there. Runs on main.
        @discardableResult
        func saveBegan(cacheDir: URL) -> Int {
            let directory = cacheDir.standardizedFileURL.path
            let deadline = Date().addingTimeInterval(Self.waitLimit)
            condition.lock()
            defer { condition.unlock() }
            while (publishing[directory] ?? 0) > 0, Date() < deadline {
                condition.wait(until: deadline)
            }
            nextSave += 1
            saves[directory, default: [:]][nextSave] = Date()
            return nextSave
        }

        /// Ends the save `save`; an id the ledger does not hold does nothing.
        func saveEnded(cacheDir: URL, save: Int) {
            let directory = cacheDir.standardizedFileURL.path
            condition.lock()
            defer { condition.unlock() }
            guard saves[directory]?.removeValue(forKey: save) != nil else { return }
            if saves[directory]?.isEmpty == true { saves[directory] = nil }
            condition.broadcast()
        }

        /// Runs `body` — a marker, a waveform or a voice file and its post —
        /// when no save of `cacheDir` is in flight and `pass` (when given)
        /// is current. Waits up to `waitLimit` for a save to end; answers
        /// false, without running `body`, when that wait runs out or the pass
        /// is superseded. `body` never calls the ledger.
        ///
        /// `writer` names the caller, and every caller names itself: `thumbs`,
        /// `peaks`, `loudness`, `sync-features`, `speech`, `device-transcript`,
        /// an offline render's folder (`ramp-audio`, `isolated`, `voiced`),
        /// `analysis/<kind>/<media>`. Under dev tools the publishes that found
        /// a save in flight when the call came are counted per folder and
        /// writer, whatever the answer, and an armed writer is first held at
        /// its gate (`CacheLedgerDev`, spec §11 #552, #429); the product reads
        /// the name nowhere.
        @discardableResult
        func publish(
            in cacheDir: URL, for pass: CachePass?, as writer: String, _ body: () -> Void
        ) -> Bool {
            let directory = cacheDir.standardizedFileURL.path
            #if FRAMEJOB_DEV_TOOLS
            CacheLedgerDev.shared.arrive(directory, writer)
            #endif
            let deadline = Date().addingTimeInterval(Self.waitLimit)
            condition.lock()
            #if FRAMEJOB_DEV_TOOLS
            let met = saveExpiryLocked(directory) != nil
            #endif
            var refused = false
            while let expiry = saveExpiryLocked(directory) {
                guard Date() < deadline else {
                    refused = true
                    break
                }
                condition.wait(until: min(deadline, expiry))
            }
            if !refused, let pass, !currentLocked(pass) { refused = true }
            if !refused { publishing[directory, default: 0] += 1 }
            condition.unlock()
            #if FRAMEJOB_DEV_TOOLS
            if met { CacheLedgerDev.shared.noteWait(directory, writer) }
            #endif
            if refused { return false }
            body()
            condition.lock()
            publishing[directory, default: 1] -= 1
            if publishing[directory] == 0 { publishing[directory] = nil }
            condition.broadcast()
            condition.unlock()
            return true
        }

        /// The lock is held. Whether `pass`'s generation is its key's latest.
        private func currentLocked(_ pass: CachePass) -> Bool {
            latest[pass.key]?.generation == pass.generation
        }

        /// The lock is held. When the earliest in-flight save of `directory`
        /// stops counting, or nil when none is in flight; expired saves are
        /// dropped here.
        private func saveExpiryLocked(_ directory: String) -> Date? {
            guard let began = saves[directory] else { return nil }
            let now = Date()
            let live = began.filter { now.timeIntervalSince($0.value) < Self.saveLimit }
            saves[directory] = live.isEmpty ? nil : live
            return live.values.min().map { $0.addingTimeInterval(Self.saveLimit) }
        }
    }

    /// Resumes its continuation exactly once, whichever caller is first.
    final class ResumeOnce: @unchecked Sendable {
        private let lock = NSLock()
        private var continuation: CheckedContinuation<Void, Never>?

        init(_ continuation: CheckedContinuation<Void, Never>) {
            self.continuation = continuation
        }

        func resume() {
            lock.lock()
            let pending = continuation
            continuation = nil
            lock.unlock()
            pending?.resume()
        }
    }
}
