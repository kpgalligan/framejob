import Foundation

/// The files queued exports read, kept on disk until the last job reading them ends (spec §11
/// #726 (a)).
///
/// The app deletes two things a waiting job can still need: a closed document's temporary cache
/// folder (`ProjectDocument.removeTemporaryCacheDirectory`) and the reversed copies a fresh render
/// makes obsolete (`ReverseCache.prune`, on the renderer's thread). Both delete through `remove`,
/// which deletes at once what nobody holds and remembers the rest until `release`.
///
/// It holds paths and deletes only paths it was handed. One lock, never held across a deletion.
final class ExportHeldFiles {
    static let shared = ExportHeldFiles()

    private let lock = NSLock()
    /// What each job reads, by the job's token.
    private var holds: [UUID: [URL]] = [:]
    /// What was asked to go while a job read it, by its key.
    private var leaving: [String: URL] = [:]

    init() {}

    /// The job `token` reads `urls` from now on, in place of what it held.
    func hold(_ urls: [URL], for token: UUID) {
        lock.lock()
        holds[token] = urls
        lock.unlock()
        sweep()
    }

    /// The job is over: everything asked to go that no other job reads goes now.
    func release(_ token: UUID) {
        lock.lock()
        holds[token] = nil
        lock.unlock()
        sweep()
    }

    /// Deletes `url`, a file or a folder, now or when the last job reading it ends.
    func remove(_ url: URL) {
        lock.lock()
        let held = isHeld(Self.key(url))
        if held { leaving[Self.key(url)] = url }
        lock.unlock()
        if !held { try? FileManager.default.removeItem(at: url) }
    }

    /// `url` is in use again: it no longer goes when its jobs end.
    func keep(_ url: URL) {
        lock.lock()
        leaving[Self.key(url)] = nil
        lock.unlock()
    }

    /// What is held, and what was asked to go, at a path `map` answers for is so at that path
    /// instead: a package that moved took it along. Every job's at once: with one job's paths new
    /// and the next one's old, what the next one reads would look free.
    func moved(_ map: (URL) -> URL?) {
        lock.lock()
        holds = holds.mapValues { $0.map { map($0) ?? $0 } }
        let urls = leaving.values.map { map($0) ?? $0 }
        leaving = Dictionary(urls.map { (Self.key($0), $0) }, uniquingKeysWith: { a, _ in a })
        lock.unlock()
    }

    private func sweep() {
        lock.lock()
        let free = leaving.filter { !isHeld($0.key) }
        for path in free.keys { leaving[path] = nil }
        lock.unlock()
        for url in free.values { try? FileManager.default.removeItem(at: url) }
    }

    /// Whether a job reads `path` or anything in it. Under the lock.
    private func isHeld(_ path: String) -> Bool {
        holds.values.joined().map(Self.key).contains { $0 == path || $0.hasPrefix(path + "/") }
    }

    /// `url` as it is compared, letter case aside: a package renamed in case alone is the same
    /// files under another spelling, and `follow` leaves its jobs' paths as they were.
    private static func key(_ url: URL) -> String {
        ProjectDocument.comparable(url.standardizedFileURL.path).lowercased()
    }
}
