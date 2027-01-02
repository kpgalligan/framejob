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

    static let shared: WrittenFilterPrograms = {
        let programs = WrittenFilterPrograms(
            own: BundledFilters.names().compactMap { BundledFilters.text(named: $0) })
        #if FRAMEJOB_DEV_TOOLS
        programs.compileHold = UserDefaults.standard.double(forKey: "RCDevFilterCompileHold")
        programs.compileFaults = UserDefaults.standard.integer(forKey: "RCDevFilterCompileFault")
        #endif
        return programs
    }()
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

    /// Two seams for a proof, set before the first ask: each compile waits `compileHold` seconds
    /// first, and each text's first `compileFaults` compiles end `failed`.
    var compileHold: TimeInterval = 0
    var compileFaults = 0
    private var faulted: [Key: Int] = [:]

    /// Once a process, off main: a project with a `filters/` folder is open (WF-29 (a)).
    private static let warmed: Void = {
        DispatchQueue.global(qos: .userInitiated).async {
            guard let device = MTLCreateSystemDefaultDevice() else { return }
            shared.warm(device: device)
        }
    }()

    init(own: [Data]) { self.own = own }

    /// Texts handed to `ReelFilter.compile` so far, and how many of them on the main thread.
    var checks: Int { locked { checked } }
    var checksOnMain: Int { locked { checkedOnMain } }

    static func warmOnce() { _ = warmed }

    /// Starts the compile of every own text not asked for yet.
    func warm(device: MTLDevice) {
        for text in own { _ = state(of: text, device: device) }
    }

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
        wait(for: text, device: device, until: Date(timeIntervalSinceNow: limit), retrying: false)
    }

    /// `state(named:in:device:)` once its compile has ended; `compiling` when `deadline` came first.
    /// `retrying`: a compile that had already failed when asked is tried once more (WF-29 (d)).
    func wait(
        named name: String, in folder: URL, device: MTLDevice, until deadline: Date,
        retrying: Bool = false
    ) -> State? {
        text(named: name, in: folder).map {
            wait(for: $0, device: device, until: deadline, retrying: retrying)
        }
    }

    private func wait(
        for text: Data, device: MTLDevice, until deadline: Date, retrying: Bool
    ) -> State {
        dispatchPrecondition(condition: .notOnQueue(.main))
        var asked = state(of: text, device: device)
        let key = Self.key(text, device)
        if retrying, case .failed = asked {
            retry(text, key, device)
            asked = .compiling
        }
        guard case .compiling = asked else { return asked }
        condition.lock()
        defer { condition.unlock() }
        while case .compiling? = states[key] {
            guard condition.wait(until: deadline) else { break }
        }
        return states[key] ?? .compiling
    }

    /// Queues a failed text's compile again, unless another wait has.
    private func retry(_ text: Data, _ key: Key, _ device: MTLDevice) {
        let mine: Bool = locked {
            guard case .failed? = states[key] else { return false }
            states[key] = .compiling
            return true
        }
        if mine { queue.async { [self] in make(text, key, device) } }
    }

    /// `state(of:)` for the filter file `name` in `folder`, read again only when its size or date
    /// has changed; nil when `FilterFiles.bytes` finds no file.
    func state(named name: String, in folder: URL, device: MTLDevice) -> State? {
        text(named: name, in: folder).map { state(of: $0, device: device) }
    }

    /// The filter file's text, through the memo.
    private func text(named name: String, in folder: URL) -> Data? {
        let path = FilterFiles.url(of: name, in: folder).path
        // Before the read, so a file replaced between the two is read again at the next ask.
        let attributes = try? FileManager.default.attributesOfItem(atPath: path)
        let size = attributes?[.size] as? Int, date = attributes?[.modificationDate] as? Date
        if let read = locked({ files[path] }), read.size == size, read.date == date {
            return read.text
        }
        let text = FilterFiles.bytes(of: name, in: folder)
        locked {
            if let text, let size, let date {
                files[path] = Read(size: size, date: date, text: text)
            } else {
                files[path] = nil
            }
        }
        return text
    }

    /// On `queue`: the check, Metal and the pipelines, then the state for whoever waits.
    private func make(_ text: Data, _ key: Key, _ device: MTLDevice) {
        locked {
            checked += 1
            if Thread.isMainThread { checkedOnMain += 1 }
        }
        if compileHold > 0 { Thread.sleep(forTimeInterval: compileHold) }
        let fault: Bool = locked {
            faulted[key, default: 0] += 1
            return faulted[key, default: 0] <= compileFaults
        }
        let made: State = autoreleasepool {
            do {
                if fault { throw ReelCoreError(message: "a compile failed as a proof asked") }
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
