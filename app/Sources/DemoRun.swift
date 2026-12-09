import AppKit

#if FRAMEJOB_DEV_TOOLS
/// One scripted run over a project's window: its steps, the pointer's position and the log
/// (spec §11 FV-2…FV-5). A 120 Hz timer in the common modes, so it keeps firing while a control
/// tracks the mouse, performs each step's events when they fall due. A step's target is
/// resolved only when the step begins, so a sheet a menu step opened is found by the next step;
/// a target missing for 3 s fails the run. The step's plan is `DemoRun+Schedule.swift` and
/// `DemoRunPlan.swift`, its events `DemoRun+Events.swift`; `demo_status` reads the status the
/// run publishes to `DemoRunBoard` (FV-3).
final class DemoRun {
    enum State: String { case running, done, failed }

    typealias Atom = (at: Double, perform: () -> Void)

    private static var nextID = 1
    /// The runs kept alive (the last 8): the timer holds its run weakly.
    private static var runs: [Int: DemoRun] = [:]

    let id: Int
    let startedAt: Double
    let steps: [DemoStep]
    let clock = DemoDispatchClock()
    weak var window: NSWindow?
    var state = State.running
    var failure: String?
    var stepIndex = 0
    var log: [[String: Any]] = []
    var endedAt: Double?
    var pointer: CGPoint
    var pending: [Atom] = []
    var missingSince: Double?
    var activationAsked = false
    var timer: Timer?
    /// Where the run's last mouse event was posted; a sample there is not posted again.
    var lastPosted: CGPoint?
    /// The modifiers the last `flagsChanged` held down, so the release names their key.
    var lastFlags: NSEvent.ModifierFlags = []
    /// The sheets, modal windows and panels in front, by window number: the frame last seen,
    /// since when, and whether that frame is logged (`noteDialogs`).
    var dialogs: [Int: (frame: NSRect, since: Double, logged: Bool)] = [:]
    /// The modal windows `centreModal` has looked at, by window number: each is placed once.
    var centred: Set<Int> = []
    /// The log index of the last posted `down` (spec §11 FV-43).
    var lastPress: Int?

    /// Starts a run at once. `start` is the pointer's first global point (the window's centre
    /// when nil). Refused while another run is going.
    static func start(steps: [DemoStep], window: NSWindow, start: CGPoint?) throws -> DemoRun {
        if let going = runs.values.first(where: { $0.state == .running }) {
            throw DemoDriverError(message: "Run \(going.id) is still going; one run at a time.")
        }
        let center = NSPoint(x: window.frame.midX, y: window.frame.midY)
        let run = DemoRun(id: nextID, steps: steps, window: window,
                          pointer: start ?? DemoDriver.globalPoint(center))
        nextID += 1
        runs = runs.filter { $0.key > run.id - 8 }
        runs[run.id] = run
        run.begin()
        return run
    }

    private init(id: Int, steps: [DemoStep], window: NSWindow, pointer: CGPoint) {
        self.id = id
        self.steps = steps
        self.window = window
        self.pointer = pointer
        self.startedAt = DemoDriver.hostNow()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("DemoRun does not support NSCoder")
    }

    /// The status `demo_status` answers, but `host_now`, which is read at the answer.
    private var status: [String: Any] {
        var result: [String: Any] = [
            "run": id, "state": state.rawValue, "step": stepIndex, "steps": steps.count,
            "started": startedAt, "pointer": [Double(pointer.x), Double(pointer.y)],
        ]
        let counts = clock.counts
        result["dispatch"] = ["seen": counts.seen, "tagged": counts.tagged]
        if let endedAt { result["ended"] = endedAt }
        if let failure { result["failure"] = failure }
        if state != .running { result["log"] = log }
        return result
    }

    private func publish() { DemoRunBoard.shared.publish(id, status) }

    private func begin() {
        DemoDriverMenus.watch()
        record(["kind": "move", "x": Double(pointer.x), "y": Double(pointer.y)])
        clock.onDispatch = { [weak self] index, time, event in
            self?.dispatched(index, at: time, event: event)
        }
        clock.start()
        let timer = Timer(timeInterval: 1.0 / 120, repeats: true) { [weak self] _ in self?.tick() }
        RunLoop.main.add(timer, forMode: .common)
        self.timer = timer
        publish()
    }

    func finish(_ problem: String?) {
        state = problem == nil ? .done : .failed
        failure = problem
        endedAt = DemoDriver.hostNow()
        pending = []
        timer?.invalidate()
        timer = nil
        clock.stop()
        DemoDriver.clearAhead()
        // Dispatch re-timed entries can land after a later step's marker; the cursor file
        // needs its rows in time order.
        func time(_ entry: [String: Any]) -> Double { entry["t"] as? Double ?? 0 }
        log = log.enumerated().sorted {
            (time($0.element), $0.offset) < (time($1.element), $1.offset)
        }.map(\.element)
        publish()
    }

    /// A tagged event reached `sendEvent`: its entry's time becomes the dispatch time, and the
    /// post time is kept beside it (DV-11); a press's row also gains the state then (FV-43).
    private func dispatched(_ index: Int, at time: Double, event: NSEvent) {
        guard log.indices.contains(index) else { return }
        log[index]["posted"] = log[index]["t"]
        log[index]["t"] = time
        guard event.type == .leftMouseDown, let window = event.window ?? window else { return }
        log[index]["dispatched"] = DemoPressState.read(at: event.locationInWindow, in: window)
    }

    func tick() {
        guard state == .running else { return }
        defer { if state == .running { publish() } }
        let now = DemoDriver.hostNow()
        while let next = pending.first, next.at <= now {
            pending.removeFirst()
            next.perform()
        }
        if let window, state == .running {
            centreModal(over: window)
            noteDialogs(window, now: now)
        }
        guard state == .running, pending.isEmpty else { return }
        guard stepIndex < steps.count else { return finish(nil) }
        guard let window else { return finish("The project's window closed.") }
        let step = steps[stepIndex]
        // A posted click on a window of an inactive app only activates it, and a nil-targeted
        // action finds no key window; another app may have taken the front since
        // `demo_prepare`. A step that posts nothing skips the check. Only the window
        // `demo_prepare` prepared is re-activated, once (FV-4).
        if !step.postsNothing {
            guard Self.isFrontmost(window) else {
                let prepared = DemoDriver.isPrepared(window)
                if !activationAsked, prepared {
                    activationAsked = true
                    record(["kind": "activate", "index": stepIndex])
                    DemoDriver.bringForward(window)
                }
                return wait(since: now, limit: 3, "Step \(stepIndex) (\(step.name)): the app is "
                    + "not active with this window key; "
                    + (prepared ? "another app has the front."
                        : "call demo_prepare on this project first: a run brings forward only "
                            + "the window demo_prepare prepared."))
            }
            activationAsked = false
        }
        let scheduled: (atoms: [Atom], detail: String?)?
        do {
            scheduled = try schedule(step, in: window, at: now)
        } catch {
            let why = (error as? DemoDriverError)?.message ?? error.localizedDescription
            return finish("Step \(stepIndex) (\(step.name)): \(why)")
        }
        guard let (atoms, detail) = scheduled else {
            return wait(since: now, limit: step.patience, "Step \(stepIndex) (\(step.name)): "
                + (step.waitsForCondition
                    ? "\(Self.subject(step)) did not appear within \(step.patience) s."
                    : "\(Self.subject(step)) is not on screen."))
        }
        var entry: [String: Any] = ["kind": "step", "index": stepIndex, "action": step.name]
        if let detail { entry["hit"] = detail }
        if step.waitsForCondition { entry["waited"] = now - (missingSince ?? now) }
        record(entry)
        missingSince = nil
        stepIndex += 1
        pending = atoms
    }

    /// Fails the run once a step has waited `limit` seconds for its target, its condition or
    /// the front.
    private func wait(since now: Double, limit: Double, _ failure: String) {
        let since = missingSince ?? now
        missingSince = since
        if now - since > limit { finish(failure) }
    }

    /// The app is active and its key window is `window`, the app's modal window, a sheet
    /// attached to either, or an accepted panel (FV-7).
    private static func isFrontmost(_ window: NSWindow) -> Bool {
        guard NSApp.isActive else { return false }
        var key = NSApp.keyWindow
        while let candidate = key {
            if candidate === window || candidate === NSApp.modalWindow
                || DemoDriverTargets.isPanel(candidate, of: window) { return true }
            key = candidate.sheetParent
        }
        return false
    }

    /// `perform` queued first, one tick on: a step that waits on the app (a menu pick, FV-40)
    /// runs a stage a tick and queues its next, holding the run's next step until it ends.
    func again(_ perform: @escaping () -> Void) {
        pending.insert((DemoDriver.hostNow() + 1.0 / 120, perform), at: 0)
    }

    @discardableResult
    func record(_ entry: [String: Any]) -> Int {
        var entry = entry
        entry["t"] = DemoDriver.hostNow()
        log.append(entry)
        return log.count - 1
    }

    /// Runs a menu item's, a pop-up's or a panel's action on the main run loop's
    /// next pass, outside this run's timer callout (DV-18, FV-5): a sheet's or a modal's own
    /// loop inside that callout would stop the run's clock until it returned. A run-loop block
    /// rather than a main-queue one, because a modal loop run inside a main-queue block drains
    /// no further main-queue blocks, and every agent call reaches main as one.
    static func later(_ body: @escaping () -> Void) {
        RunLoop.main.perform(inModes: [.common], block: body)
        CFRunLoopWakeUp(CFRunLoopGetMain())
    }

    /// `body` in one undo group of the window's project (FV-5): an edit made outside an event
    /// would land in the implicit event group AppKit never closes.
    static func grouped(_ window: NSWindow?, _ body: () -> Void) {
        guard let document = window?.windowController?.document as? ProjectDocument else {
            return body()
        }
        document.inUndoGroupIfRegistered(body)
    }

    /// A `place` straight after a menu step whose settle is 0 moves the window the menu's
    /// action just opened in that action's own pass, before a frame of it shows where AppKit
    /// put it (DV-21).
    func placeAtOnce() {
        guard state == .running, pending.isEmpty, stepIndex < steps.count,
              case .place = steps[stepIndex].action else { return }
        tick()  // plans the place, now that its window is on screen
        tick()  // and moves it
    }
}
#endif
