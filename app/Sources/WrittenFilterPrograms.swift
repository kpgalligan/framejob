import CryptoKit
import Foundation
import Metal

/// The written filters' programs (spec §11 WF-27): each of Frame Job's own texts checked once and
/// compiled once a device, on a queue of its own, and kept for the life of the process. Any other
/// text is `notOwn`: never checked, never given to Metal. Every call is good from any thread.
final class WrittenFilterPrograms {
    enum State {
        case notOwn, compiling, ready(WrittenFilterProgram), failed(String)
    }

    static let shared = WrittenFilterPrograms(
        own: BundledFilters.names().compactMap { BundledFilters.text(named: $0) })
    /// Posted on main once a compile ends, whether or not it made a program.
    static let didChange = Notification.Name("FrameJobWrittenFilterProgramsDidChange")
    /// How long `wait` holds its caller, in seconds (WF-10 (b)).
    static let waitLimit: TimeInterval = 10
    static let blurStepSentence = "This version of Frame Job does not draw a blur step yet."

    private struct Key: Hashable {
        let digest: String
        let device: UInt64
    }
    /// A file's text as last read, and the size and date it had before that read.
    private struct Read {
        let size: Int
        let date: Date
        let text: Data
    }

    private let own: [Data]
    private let queue = DispatchQueue(
        label: "com.kgalligan.framejob.filter-programs", qos: .userInitiated)
    /// Over everything below. Never held across the check, Metal, a file's read or the post.
    private let condition = NSCondition()
    private var states: [Key: State] = [:]
    private var files: [String: Read] = [:]
    private var checked = 0, checkedOnMain = 0

    init(own: [Data]) { self.own = own }

    /// Texts handed to `ReelFilter.compile` so far, and how many of them on the main thread.
    var checks: Int { locked { checked } }
    var checksOnMain: Int { locked { checkedOnMain } }

    /// Where `text`'s program is; never waits. The first ask of an own text starts its compile.
    func state(of text: Data, device: MTLDevice) -> State {
        guard own.contains(text) else { return .notOwn }
        let key = Self.key(text, device)
        let known: State? = locked {
            if let state = states[key] { return state }
            states[key] = .compiling
            return nil
        }
        if let known { return known }
        queue.async { self.make(text, key, device) }
        return .compiling
    }

    /// `state(of:)` once its compile has ended; `compiling` when `limit` seconds were not enough.
    func wait(for text: Data, device: MTLDevice, limit: TimeInterval = waitLimit) -> State {
        dispatchPrecondition(condition: .notOnQueue(.main))
        let asked = state(of: text, device: device)
        guard case .compiling = asked else { return asked }
        let key = Self.key(text, device)
        let deadline = Date(timeIntervalSinceNow: limit)
        condition.lock()
        defer { condition.unlock() }
        while case .compiling? = states[key] {
            guard condition.wait(until: deadline) else { break }
        }
        return states[key] ?? .compiling
    }

    /// `state(of:)` for the filter file `name` in `folder`, read again only when its size or date
    /// has changed; nil when `FilterFiles.bytes` finds no file.
    func state(named name: String, in folder: URL, device: MTLDevice) -> State? {
        let path = FilterFiles.url(of: name, in: folder).path
        // Before the read, so a file replaced between the two is read again at the next ask.
        let attributes = try? FileManager.default.attributesOfItem(atPath: path)
        let size = attributes?[.size] as? Int, date = attributes?[.modificationDate] as? Date
        if let read = locked({ files[path] }), read.size == size, read.date == date {
            return state(of: read.text, device: device)
        }
        let text = FilterFiles.bytes(of: name, in: folder)
        locked {
            if let text, let size, let date {
                files[path] = Read(size: size, date: date, text: text)
            } else {
                files[path] = nil
            }
        }
        return text.map { state(of: $0, device: device) }
    }

    /// On `queue`: the check, Metal and the pipelines, then the state for whoever waits.
    private func make(_ text: Data, _ key: Key, _ device: MTLDevice) {
        locked {
            checked += 1
            if Thread.isMainThread { checkedOnMain += 1 }
        }
        let made: State = autoreleasepool {
            do {
                let filter = try ReelFilter.compile(text)
                return .ready(
                    try WrittenFilterProgram(checked: filter, digest: key.digest, device: device))
            } catch {
                let reason = (error as? FilterRefusal)?.message ?? error.localizedDescription
                NSLog("[framejob] filter: %@", reason)
                return .failed(reason)
            }
        }
        locked {
            states[key] = made
            condition.broadcast()
        }
        DispatchQueue.main.async {
            NotificationCenter.default.post(name: Self.didChange, object: self)
        }
    }

    private static func key(_ text: Data, _ device: MTLDevice) -> Key {
        Key(digest: GraphicStore.hex(SHA256.hash(data: text)), device: device.registryID)
    }

    private func locked<T>(_ body: () -> T) -> T {
        condition.lock()
        defer { condition.unlock() }
        return body()
    }
}
