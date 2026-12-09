import AppKit

#if FRAMEJOB_DEV_TOOLS
/// The menu a button pops, as a demo run sees it (spec §11 FV-40): the root menu tracking now,
/// its rows and each row's rect on screen. Read through public AppKit only (`items`, `title`,
/// `isEnabled`, `isHidden`, `isSeparatorItem`, `highlightedItem`, `accessibilityFrame()`,
/// `cancelTracking()`); nothing through `Mirror` (FV-6). Measured at FV3b: `NSMenu`'s begin
/// and end tracking notifications come with a popped menu as their object, for a posted Return
/// and for `cancelTracking()` alike, so the two observers set and clear `open` in every outcome.
enum DemoDriverMenus {
    private static var observers: [NSObjectProtocol] = []

    /// The root menu tracking now, or nil.
    private(set) static var open: NSMenu?

    /// The two tracking observers, added once.
    static func watch() {
        guard observers.isEmpty else { return }
        let center = NotificationCenter.default
        observers = [
            center.addObserver(forName: NSMenu.didBeginTrackingNotification, object: nil,
                               queue: nil) { note in
                guard let menu = note.object as? NSMenu, menu.supermenu == nil,
                      menu !== NSApp.mainMenu
                else { return }
                open = menu
            },
            center.addObserver(forName: NSMenu.didEndTrackingNotification, object: nil,
                               queue: nil) { note in
                guard let menu = note.object as? NSMenu, menu === open else { return }
                open = nil
            },
        ]
    }

    /// The rows a person sees, in order: no hidden item and no separator.
    static func rows(of menu: NSMenu) -> [NSMenuItem] {
        menu.items.filter { !$0.isHidden && !$0.isSeparatorItem }
    }

    /// The row's rect on screen (AppKit screen coordinates), or nil while it has none.
    static func rect(of item: NSMenuItem) -> CGRect? {
        let frame = item.accessibilityFrame()
        return frame.isEmpty ? nil : frame
    }
}

/// One `choose` on a button that pops a menu, after its posted click (spec §11 FV-40): a stage a
/// call, re-queued a tick on by `DemoRun.again` until it ends. It waits for the menu and the
/// item's rect, finds the item by its exact title, draws the pointer's glide to the item while
/// arrow keys, unlogged, bring the menu's highlight to it, draws the click there, logs the
/// `choose` row and sends an unlogged Return, which runs the item as a person's click does; then
/// it waits for the menu to close and holds the step's settle. Every failure after the click
/// cancels the menu's tracking first and ends the run once the menu has closed (3 s at most),
/// so a run never ends with its menu up and the next run's click never meets it closing.
final class DemoMenuPick {
    private enum Stage {
        case opening
        case gliding(from: CGPoint, to: CGPoint, began: Double, seconds: Double, drawn: Int)
        case homing(since: Double)
        case pressed(at: Double)
        case closing(since: Double)
        case settling(until: Double)
        case failing(sentence: String, since: Double)
    }

    private static let patience = 3.0
    private static let keyEvery = 0.08
    private static let homing = 0.5
    // Each key carries its character, as AppKit's own arrow and Return events do: a bare key
    // code does not move a popped menu's highlight while a text field in the key window is
    // being edited (measured at FV3b), so the keys are posted as typed ones, never logged.
    private static let down = DemoKey(spelled: "\u{F701}", code: 125, flags: [])
    private static let up = DemoKey(spelled: "\u{F700}", code: 126, flags: [])
    private static let enter = DemoKey(spelled: "\r", code: 36, flags: [])

    private weak var run: DemoRun?
    private let item: String
    private let target: String
    private let step: Int
    private let settle: Double
    private let began = DemoDriver.hostNow()
    private var stage = Stage.opening
    private var menu: NSMenu?
    private var chosen: NSMenuItem?
    private var rect = CGRect.zero
    private var keys = 0
    private var lastKey = -Double.infinity

    init(run: DemoRun, item: String, target: String, step: Int, settle: Double) {
        self.run = run
        self.item = item
        self.target = target
        self.step = step
        self.settle = settle
    }

    /// One stage; queues the next a tick on until the pick has ended.
    func advance() {
        guard let run, run.state == .running else { return }
        let now = DemoDriver.hostNow()
        switch stage {
        case .opening:
            if let failure = open(run, now: now) { fail(failure, now: now) }
        case .gliding(let from, let to, let start, let seconds, let drawn):
            let share = seconds > 0 ? min((now - start) / seconds, 1) : 1
            let sample = Int(share * seconds * 60)
            if sample > drawn || share >= 1 {
                let eased = CGFloat(DemoRunPlan.ease(share))
                let point = CGPoint(x: from.x + (to.x - from.x) * eased,
                                    y: from.y + (to.y - from.y) * eased)
                run.drawPointer(to: point)
                stage = .gliding(from: from, to: to, began: start, seconds: seconds, drawn: sample)
            }
            home(run, now: now)
            if share >= 1 { stage = .homing(since: now) }
        case .homing(let since):
            if chosen.map({ menu?.highlightedItem === $0 }) == true {
                run.drawPress(true, at: run.pointer)
                stage = .pressed(at: now)
            } else if now - since > Self.homing {
                fail("the menu's highlight did not reach \(item).", now: now)
            } else {
                home(run, now: now)
            }
        case .pressed(let at):
            guard now - at >= 0.08 else { break }
            run.drawPress(false, at: run.pointer)
            run.record(["kind": "choose", "item": item, "rect": DemoDriver.globalRect(rect),
                        "keys": keys])
            run.press(Self.enter, down: true, typed: true, logged: false)
            run.press(Self.enter, down: false, typed: true, logged: false)
            stage = .closing(since: now)
        case .closing(let since):
            if DemoDriverMenus.open == nil {
                stage = .settling(until: now + settle)
            } else if now - since > Self.patience {
                fail("\(target)'s menu did not close within 3 s of choosing \(item).", now: now)
            }
        case .settling(let until):
            if now >= until { return }
        case .failing(let sentence, let since):
            if DemoDriverMenus.open == nil || now - since > Self.patience {
                return run.finish("Step \(step) (choose): \(sentence)")
            }
        }
        run.again { [self] in advance() }
    }

    /// Waiting for the menu: its item by title, enabled, with a rect on screen; then the glide
    /// begins. Answers a failure's sentence.
    private func open(_ run: DemoRun, now: Double) -> String? {
        let late = now - began > Self.patience
        guard let shown = DemoDriverMenus.open else {
            return late ? "\(target) opened no menu within 3 s." : nil
        }
        menu = shown
        let rows = DemoDriverMenus.rows(of: shown)
        guard let item = rows.first(where: { $0.title == self.item }) else {
            let titles = rows.map(\.title).joined(separator: ", ")
            return "\(target)'s menu has no item \(self.item) (it has \(titles))."
        }
        guard item.isEnabled else { return "\(self.item) is disabled in \(target)'s menu." }
        guard let frame = DemoDriverMenus.rect(of: item) else {
            return late ? "\(target) opened no menu within 3 s." : nil
        }
        chosen = item
        rect = frame
        let to = DemoDriver.globalPoint(NSPoint(x: frame.midX, y: frame.midY))
        let from = run.pointer
        let distance = hypot(to.x - from.x, to.y - from.y)
        stage = .gliding(from: from, to: to, began: now,
                         seconds: DemoRunPlan.glideSeconds(distance), drawn: 0)
        return nil
    }

    /// One arrow key toward the item, every `keyEvery` seconds while the highlight is elsewhere:
    /// ↓ from no row or a row above it, ↑ from a row below; at most twice the rows in all.
    private func home(_ run: DemoRun, now: Double) {
        guard let menu, let chosen, now - lastKey >= Self.keyEvery else { return }
        let rows = DemoDriverMenus.rows(of: menu)
        let lit = menu.highlightedItem
        guard keys < 2 * rows.count, lit !== chosen else { return }
        let want = rows.firstIndex { $0 === chosen } ?? 0
        let at = lit.flatMap { lit in rows.firstIndex { $0 === lit } }
        let arrow = (at ?? -1) < want ? Self.down : Self.up
        run.press(arrow, down: true, typed: true, logged: false)
        run.press(arrow, down: false, typed: true, logged: false)
        keys += 1
        lastKey = now
    }

    /// The step's failure, once the menu it cancels here has closed.
    private func fail(_ sentence: String, now: Double) {
        DemoDriverMenus.open?.cancelTracking()
        stage = .failing(sentence: sentence, since: now)
    }
}
#endif
