import Foundation

#if FRAMEJOB_DEV_TOOLS
/// What `demo_status` answers (spec §11 FV-3): each run's status as the run last published it,
/// for the last 8 runs. The run publishes on main at its start, on every tick and at its end;
/// `demo_status` reads it on the agent server's thread, so it answers during a live gesture, a
/// control's tracking loop or a modal loop, none of which it waits for.
final class DemoRunBoard {
    static let shared = DemoRunBoard()

    private let lock = NSLock()
    private var statuses: [Int: [String: Any]] = [:]

    private init() {}

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("DemoRunBoard does not support NSCoder")
    }

    /// Main thread: the run's status now.
    func publish(_ id: Int, _ status: [String: Any]) {
        lock.lock()
        defer { lock.unlock() }
        statuses[id] = status
        statuses = statuses.filter { $0.key > id - 8 }
    }

    /// Any thread: the run's status as last published, or nil for an id no run has had (or one
    /// older than the last 8).
    func status(of id: Int) -> [String: Any]? {
        lock.lock()
        defer { lock.unlock() }
        return statuses[id]
    }
}
#endif
