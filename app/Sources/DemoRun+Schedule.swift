import AppKit

#if FRAMEJOB_DEV_TOOLS
/// A step's plan (spec §11 FV-2, FV-5, FV-6, FV-9): its timed events from the moment it begins,
/// and what its target hit, or nil while the target is not on screen. A house control whose
/// reader is gone throws, and the run fails at once.
extension DemoRun {
    func schedule(_ step: DemoStep, in window: NSWindow, at start: Double) throws
        -> (atoms: [Atom], detail: String?)? {
        var plan = DemoRunPlan(start: start, pointer: pointer, run: self)
        plan.flags = step.modifiers
        switch step.action {
        case .move(let target):
            guard let hit = try DemoDriverTargets.resolve(target, in: window) else { return nil }
            plan.glide(to: hit, seconds: step.glide)
        case .click(let target, let count, let state):
            guard let hit = try DemoDriverTargets.resolve(target, in: window) else { return nil }
            // A checkbox already in the wanted state keeps it: the click is drawn, not posted,
            // so a retake in the same launch ends where the first attempt did (DV-19).
            var already = false
            if let state {
                guard let isOn = try DemoDriverTargets.isOn(hit) else { return nil }
                already = isOn == state
            }
            plan.glide(to: hit, seconds: step.glide)
            if already {
                plan.detail = (plan.detail ?? "") + ", already \(state == true ? "on" : "off")"
                plan.drawnClick()
            } else {
                plan.hold(hit.window)
                for click in 1...count {
                    plan.mouse(.leftMouseDown, hit.window, after: 0.06, count: click)
                    plan.mouse(.leftMouseUp, hit.window, after: 0.07, count: click)
                }
                plan.release(hit.window)
            }
        case .slide(let target, let value, let seconds):
            guard let hits = try DemoDriverTargets.slide(target, to: value, in: window) else {
                return nil
            }
            plan.glide(to: hits.from, seconds: step.glide)
            plan.mouse(.leftMouseDown, hits.from.window, after: 0.08, count: 1)
            let path = hits.nudges ? Self.slidePath(hits.from.global, hits.to.global)
                : [hits.from.global, hits.to.global]
            plan.drag(through: path, window: hits.from.window, seconds: seconds, eased: true)
            plan.mouse(.leftMouseUp, hits.from.window, after: 0.05, count: 1)
        case .drag(let from, let to, let seconds):
            if case .custom(let kind) = from, let drawn = kind as? DemoDrawnDrag {
                return try drawnDrag(drawn, from: from, to: to, seconds: seconds, step: step,
                                     plan: plan, in: window)
            }
            guard let start = try DemoDriverTargets.resolve(from, in: window) else { return nil }
            let end: CGPoint
            switch to {
            case .target(let target):
                guard let hit = try DemoDriverTargets.resolve(target, in: window),
                      hit.window === start.window
                else { return nil }
                end = hit.global
            case .offset(let by):
                end = CGPoint(x: start.global.x + by.dx, y: start.global.y + by.dy)
            }
            plan.glide(to: start, seconds: step.glide)
            plan.hold(start.window)
            plan.mouse(.leftMouseDown, start.window, after: 0.08, count: 1)
            plan.drag(through: [start.global, end], window: start.window,
                      seconds: seconds, eased: true)
            plan.mouse(.leftMouseUp, start.window, after: 0.05, count: 1)
            plan.release(start.window)
        case .choose(let target, let item):
            // A media row's own menu (FV-62): built, never shown, and its item's action sent.
            if case .custom(let kind) = target, let rows = kind as? DemoRowMenu {
                guard let hit = try DemoDriverTargets.resolve(target, in: window),
                      let menu = rows.menu(at: hit)
                else { return nil }
                let items = DemoDriverMenus.rows(of: menu)
                guard let found = items.first(where: { $0.title == item }) else {
                    throw DemoDriverError(message: "\(target.label)'s menu has no item \(item) "
                        + "(it has \(items.map(\.title).joined(separator: ", "))).")
                }
                guard found.isEnabled else {
                    throw DemoDriverError(message: "\(item) is disabled in \(target.label)'s menu.")
                }
                plan.glide(to: hit, seconds: step.glide)
                plan.rowMenuChoose(found, title: item, window: hit.window)
                break
            }
            // A button that pops a menu (FV-40): the click posted and the item picked by the
            // pointer as the menu tracks; the pick holds the step's settle itself.
            if let (hit, _) = try DemoDriverTargets.menuButton(target, in: window) {
                plan.glide(to: hit, seconds: step.glide)
                plan.menuChoose(item, target: target.label, settle: step.settle, in: hit.window)
                return (plan.atoms, plan.detail)
            }
            guard let (hit, popUp) = try DemoDriverTargets.popUp(target, in: window),
                  let index = try popUp.index(of: item)
            else { return nil }
            plan.glide(to: hit, seconds: step.glide)
            plan.choose(item, index: index, in: popUp, window: window)
        case .pick(let target, let color, let hex):
            guard let (hit, swatch) = try DemoDriverTargets.swatch(target, in: window) else {
                return nil
            }
            plan.glide(to: hit, seconds: step.glide)
            plan.pick(color, hex: hex, in: swatch, at: hit, window: window)
        case .scroll(let target, let by, let seconds):
            guard let scroll = try DemoDriverTargets.scroll(to: target, by: by, in: window) else {
                return nil
            }
            plan.glide(to: scroll.over, seconds: step.glide)
            plan.scroll(scroll.clip, from: scroll.from, to: scroll.to, seconds: seconds)
        case .key(let key):
            plan.key(key)
        case .type(let keys, let rate):
            for key in keys {
                plan.key(key, typed: true)
                plan.time += max(1 / rate - 0.06, 0)
            }
        case .menu(let path, let state):
            guard case .item(let item) = UIMenu.lookup(path, window: window),
                  let target = UIMenu.target(for: item, window: window),
                  UIMenu.isEnabled(item, target: target)
            else { return nil }
            // `lookup` validated the item, which sets a toggle's checkmark (DV-23).
            if let state, (item.state == .on) == state {
                plan.detail = "already \(state ? "on" : "off")"
                plan.drawnMenu(path, state: state)
            } else {
                plan.menu(path, item: item, target: target, window: window)
            }
        case .wait(let seconds):
            plan.time += seconds
        case .waitUntil(let condition, _):
            guard let hit = try DemoDriverTargets.holds(condition, in: window) else { return nil }
            plan.detail = hit
        case .place(let title, let at):
            guard let moved = DemoDriverTargets.placeable(title, besides: window) else {
                return nil
            }
            plan.detail = "\(type(of: moved)) \(title) at "
                + "\(DemoDriver.globalRect(moved.frame).map(Int.init))"
            plan.place(moved, at: at, over: window)
        case .panel(let answer, let file, let seconds):
            if answer == .open, let file {
                plan.detail = "the next open panel opens \(file.lastPathComponent) and shows none"
                plan.openAhead(file, seconds: seconds)
            } else if answer == .save, let file {
                plan.detail = "the next save panel writes \(file.lastPathComponent) and shows none"
                plan.saveAhead(file, seconds: seconds)
            } else {
                guard let panel = DemoDriverTargets.filePanel(over: window) else { return nil }
                plan.detail =
                    "\(type(of: panel)) at \(DemoDriver.globalRect(panel.frame).map(Int.init))"
                plan.cancel(panel, seconds: seconds)
            }
        }
        plan.time += step.settle
        plan.atoms.append((plan.time, {}))
        return (plan.atoms, plan.detail)
    }

    /// A drag from a `DemoDrawnDrag` kind (spec §11 FV-17): its landing is asked before anything
    /// is planned, so a drag no hand can make throws and draws nothing; then the pointer glides
    /// to the start and the drag is drawn, never posted.
    private func drawnDrag(_ kind: DemoDrawnDrag, from: DemoTarget, to: DemoDragEnd,
                           seconds: Double, step: DemoStep, plan: DemoRunPlan,
                           in window: NSWindow) throws -> (atoms: [Atom], detail: String?)? {
        guard case .target(let target) = to else {
            throw DemoDriverError(message: "\(kind.label) is dragged to a target, never by an "
                + "offset: its drop lands where that target is.")
        }
        guard let start = try DemoDriverTargets.resolve(from, in: window),
              let end = try DemoDriverTargets.resolve(target, in: window),
              end.window === start.window,
              let landing = try kind.landing(from: start, at: end, flags: step.modifiers)
        else { return nil }
        var plan = plan
        plan.glide(to: start, seconds: step.glide)
        plan.drawnDrag(through: [start.global, end.global], seconds: seconds,
                       window: start.window, press: landing.press, land: landing.land)
        plan.time += step.settle
        plan.atoms.append((plan.time, {}))
        return (plan.atoms, plan.detail)
    }

    /// What a step was waiting for, for its failure sentence.
    static func subject(_ step: DemoStep) -> String {
        switch step.action {
        case .click(let target, _, let state?):
            return "\(target.label), a checkbox to turn \(state ? "on" : "off"),"
        case .drag(let target, .target(let end), _):
            return "\(target.label) or \(end.label) (in one window)"
        case .move(let target), .click(let target, _, nil), .slide(let target, _, _),
             .drag(let target, .offset, _):
            return target.label
        case .scroll(let target, _, _): return "\(target.label) in a scroll view"
        case .choose(let target, let item): return "\(target.label) with an item \(item)"
        case .pick(let target, _, _): return "\(target.label), a color swatch"
        case .menu(let path, _): return "an enabled menu item " + path.joined(separator: " > ")
        case .waitUntil(let condition, _): return condition.label
        case .place(let title, _): return "a visible window titled \(title) (not a sheet)"
        case .panel: return "an open or save panel"
        case .key, .type, .wait: return "its target"
        }
    }

    /// An `NSSlider` drag from the knob to the value's place (DV-18): a knob pressed and dragged
    /// less than a few points does not move, so a drag shorter than 10 pt first goes 10 pt
    /// toward the value, past it, and comes back to it.
    static func slidePath(_ from: CGPoint, _ to: CGPoint) -> [CGPoint] {
        let dx = to.x - from.x
        guard abs(dx) >= 0.5, abs(dx) < 10 else { return [from, to] }
        return [from, CGPoint(x: from.x + (dx > 0 ? 10 : -10), y: from.y), to]
    }
}
#endif
