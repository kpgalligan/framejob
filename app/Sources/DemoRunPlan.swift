import AppKit

#if FRAMEJOB_DEV_TOOLS
/// A demo step's timed events, built forward from the step's start and the pointer's position
/// (spec §11 FV-2, FV-5, FV-9). Each event is an atom the run performs when it falls due.
struct DemoRunPlan {
    var time: Double
    var pointer: CGPoint
    var atoms: [DemoRun.Atom] = []
    /// The first target the step glided to, for the log.
    var detail: String?
    /// The step's modifiers, carried on its presses, drags and releases (not its glide).
    var flags: NSEvent.ModifierFlags = []
    weak var run: DemoRun?
    /// The step's index, for a failure an atom finds after the step has begun.
    let step: Int

    init(start: Double, pointer: CGPoint, run: DemoRun) {
        self.time = start
        self.pointer = pointer
        self.run = run
        self.step = run.stepIndex
    }

    /// The pointer travels to `hit` with an ease in and out; by default the farther, the
    /// longer, within 0.25…0.8 s.
    mutating func glide(to hit: DemoDriverTargets.Hit, seconds: Double?) {
        if detail == nil { detail = hit.detail }
        let target = hit.global
        let distance = hypot(target.x - pointer.x, target.y - pointer.y)
        guard distance >= 0.5 else { return }
        let duration = seconds ?? Self.glideSeconds(distance)
        move(to: [pointer, target], window: hit.window, seconds: duration, eased: true,
             type: .mouseMoved)
    }

    /// A glide's default length: the farther, the longer, within 0.25…0.8 s (the step's own
    /// glide and a menu pick's drawn one).
    static func glideSeconds(_ distance: CGFloat) -> Double {
        0.25 + min(Double(distance) / 1800, 0.55)
    }

    mutating func drag(through points: [CGPoint], window: NSWindow, seconds: Double, eased: Bool) {
        move(to: points, window: window, seconds: seconds, eased: eased, type: .leftMouseDragged)
    }

    /// Samples the polyline at 60 Hz by arc length, so a movement keeps an even speed. A
    /// `drawn` movement posts nothing: each sample is a `move` row (`DemoRun.drawPointer`).
    private mutating func move(to points: [CGPoint], window: NSWindow, seconds: Double,
                               eased: Bool, type: NSEvent.EventType, drawn: Bool = false) {
        var lengths: [CGFloat] = [0]
        for (a, b) in zip(points, points.dropFirst()) {
            lengths.append((lengths.last ?? 0) + hypot(b.x - a.x, b.y - a.y))
        }
        let total = lengths.last ?? 0
        let samples = max(1, Int((seconds * 60).rounded()))
        let start = time
        let flags = type == .leftMouseDragged ? self.flags : []
        for i in 1...samples {
            let linear = Double(i) / Double(samples)
            let share = eased ? Self.ease(linear) : linear
            let point = Self.point(at: CGFloat(share) * total, points: points, lengths: lengths)
            let final = i == samples
            atoms.append((start + seconds * linear, { [weak run, weak window] in
                guard let run, let window else { return }
                if drawn { return run.drawPointer(to: point) }
                run.movePointer(to: point, window: window, type: type, flags: flags, final: final)
            }))
        }
        time = start + seconds
        pointer = points.last ?? pointer
    }

    mutating func mouse(_ type: NSEvent.EventType, _ window: NSWindow, after delay: Double,
                        count: Int) {
        time += delay
        let point = pointer, flags = self.flags
        atoms.append((time, { [weak run, weak window] in
            guard let run, let window else { return }
            run.click(type, at: point, window: window, count: count, flags: flags)
        }))
    }

    /// The step's modifier keys go down before its first press (a `flagsChanged`, as a hand
    /// pressing Option does), and `release` lifts them after its last release (DV-19).
    mutating func hold(_ window: NSWindow) {
        let held = flags
        guard !held.isEmpty else { return }
        atoms.append((time, { [weak run, weak window] in
            guard let window else { return }
            run?.postFlags(held, window: window)
        }))
        time += 0.05
    }

    mutating func release(_ window: NSWindow) {
        guard !flags.isEmpty else { return }
        time += 0.05
        atoms.append((time, { [weak run, weak window] in
            guard let window else { return }
            run?.postFlags([], window: window)
        }))
    }

    /// A click drawn but not posted: its press and release are logged (`drawn_only`) for the
    /// cursor file, and nothing reaches the view.
    mutating func drawnClick() {
        for (kind, delay) in [("down", 0.06), ("up", 0.12)] {
            time += delay
            let point = pointer
            atoms.append((time, { [weak run] in
                run?.record(["kind": kind, "x": Double(point.x), "y": Double(point.y),
                             "button": 0, "count": 1, "drawn_only": true])
            }))
        }
    }

    /// A key press and its release 0.06 s later. A `typed` one carries its character as the
    /// event's text and is logged as `type`, never `key` (DV-16).
    mutating func key(_ key: DemoKey, typed: Bool = false) {
        atoms.append((time, { [weak run] in run?.press(key, down: true, typed: typed) }))
        time += 0.06
        atoms.append((time, { [weak run] in run?.press(key, down: false, typed: typed) }))
    }

    /// The item runs as a run-loop block through `UIMenu.perform`, which keeps its undo one
    /// step (FV-5), and its row names its path.
    mutating func menu(_ path: [String], item: NSMenuItem, target: AnyObject, window: NSWindow) {
        atoms.append((time, { [weak run, weak window] in
            run?.record(["kind": "menu", "path": path])
            DemoRun.later {
                _ = UIMenu.perform(item, target: target, window: window)
                run?.placeAtOnce()
            }
        }))
    }

    /// A toggle already in the step's `state`: the choice is logged (`drawn_only`, with
    /// `already`) and the item is not performed (DV-23).
    mutating func drawnMenu(_ path: [String], state: Bool) {
        atoms.append((time, { [weak run] in
            run?.record(["kind": "menu", "path": path, "drawn_only": true, "already": state])
        }))
    }

    /// A click on a pop-up drawn but not posted (posting it would open the menu's own tracking
    /// loop), then the row chosen as its menu chooses it, in one undo group (DV-13, FV-5).
    mutating func choose(_ item: String, index: Int, in popUp: DemoDriverTargets.PopUp,
                         window: NSWindow) {
        drawnClick()
        time += 0.15
        let step = self.step
        atoms.append((time, { [weak run, weak window] in
            run?.record(["kind": "choose", "item": item])
            DemoRun.later {
                var failure: Error?
                DemoRun.grouped(window) {
                    do { try popUp.choose(index) } catch { failure = error }
                }
                guard let failure else { return }
                let why = (failure as? DemoDriverError)?.message ?? failure.localizedDescription
                run?.finish("Step \(step) (choose): \(why)")
            }
        }))
    }

    /// A row's context menu chosen from (spec §11 FV-62): a secondary click drawn, not posted
    /// (`button: 1`, `drawn_only`), the `choose` row, and the item's action sent to its target as
    /// a run-loop block in one undo group (FV-5). The menu is never shown, as a pop-up's is not.
    mutating func rowMenuChoose(_ item: NSMenuItem, title: String, window: NSWindow) {
        for (down, delay) in [(true, 0.06), (false, 0.12)] {
            time += delay
            let point = pointer
            atoms.append((time, { [weak run] in run?.drawPress(down, at: point, button: 1) }))
        }
        time += 0.15
        atoms.append((time, { [weak run, weak window] in
            run?.record(["kind": "choose", "item": title])
            DemoRun.later {
                guard let action = item.action else { return }
                DemoRun.grouped(window) { NSApp.sendAction(action, to: item.target, from: item) }
            }
        }))
    }

    /// A click on a button that pops a menu, posted with a click's own delays, so the menu opens
    /// on screen and the item's edit lands in the app's own event (FV-40); then a
    /// `DemoMenuPick`, which runs a stage a tick until the menu has closed and the settle passed.
    mutating func menuChoose(_ item: String, target: String, settle: Double, in window: NSWindow) {
        mouse(.leftMouseDown, window, after: 0.06, count: 1)
        mouse(.leftMouseUp, window, after: 0.07, count: 1)
        let step = self.step
        atoms.append((time, { [weak run] in
            guard let run else { return }
            DemoMenuPick(run: run, item: item, target: target, step: step, settle: settle)
                .advance()
        }))
    }

    /// A click on a house color swatch drawn but not posted, then the color set through the
    /// swatch's own press and the shared color panel's action as a run-loop block in one undo
    /// group, the Colors panel never shown (spec §11 FV-35, FV-5). The `pick` row is recorded
    /// from the pick's answer once the group has closed; a pick that throws records none and
    /// fails the run.
    mutating func pick(_ color: NSColor, hex: String, in swatch: OptionSwatchControl,
                       at hit: DemoDriverTargets.Hit, window: NSWindow) {
        drawnClick()
        time += 0.15
        let step = self.step
        atoms.append((time, { [weak run, weak window] in
            DemoRun.later {
                var answer: (shown: Bool, wasOpen: Bool)?
                var failure: Error?
                let body = {
                    do { answer = try DemoDriverControls.pick(color, on: swatch, at: hit) } catch {
                        failure = error
                    }
                }
                DemoRun.grouped(window, body)
                if let answer {
                    run?.record(["kind": "pick", "color": hex, "shown": answer.shown,
                                 "was_open": answer.wasOpen])
                    return
                }
                let why = (failure as? DemoDriverError)?.message
                    ?? failure?.localizedDescription ?? "the pick did not run."
                run?.finish("Step \(step) (pick): \(why)")
            }
        }))
    }

    /// A drag an AppKit dragging session would run (spec §11 FV-17): its press, moves and
    /// release drawn (`drawn_only`), nothing posted; `press` runs at the drawn press, and `land`
    /// as a run-loop block in one undo group at the drawn release, the step failing when it
    /// answers false.
    mutating func drawnDrag(through points: [CGPoint], seconds: Double, window: NSWindow,
                            press: @escaping () -> Void, land: @escaping () -> Bool) {
        time += 0.08
        let down = pointer
        atoms.append((time, { [weak run] in
            run?.record(["kind": "down", "x": Double(down.x), "y": Double(down.y), "button": 0,
                         "count": 1, "drawn_only": true])
            press()
        }))
        move(to: points, window: window, seconds: seconds, eased: true, type: .leftMouseDragged,
             drawn: true)
        time += 0.05
        let up = pointer, step = self.step
        atoms.append((time, { [weak run, weak window] in
            run?.record(["kind": "up", "x": Double(up.x), "y": Double(up.y), "button": 0,
                         "count": 1, "drawn_only": true])
            DemoRun.later {
                var landed = false
                DemoRun.grouped(window) { landed = land() }
                if !landed { run?.finish("Step \(step) (drag): the drop was refused where it landed.") }
            }
        }))
    }

    /// A file noted as the next adopted open panel's answer, held `seconds` (FV-9, FV-58).
    /// Logged as `kind: panel` with `ahead`.
    mutating func openAhead(_ file: URL, seconds: Double) {
        atoms.append((time, { [weak run] in
            DemoDriver.noteOpenAhead(file)
            run?.record(["kind": "panel", "answer": DemoPanelAnswer.open.rawValue,
                         "ahead": true, "drawn_only": true, "file": file.lastPathComponent])
        }))
        time += seconds
    }

    /// A file noted as the next adopted save panel's answer, held `seconds` (FV-19). Logged as
    /// `kind: panel` with `ahead`, the file's name and its folder.
    mutating func saveAhead(_ file: URL, seconds: Double) {
        atoms.append((time, { [weak run] in
            DemoDriver.noteSaveAhead(file)
            run?.record(["kind": "panel", "answer": DemoPanelAnswer.save.rawValue,
                         "ahead": true, "drawn_only": true, "file": file.lastPathComponent,
                         "directory": file.deletingLastPathComponent().path])
        }))
        time += seconds
    }

    /// The window moves at once so its top-left corner sits at `at` (fractions of the run's
    /// window's content from its top left), and its new frame is logged (DV-20).
    mutating func place(_ moved: NSWindow, at: CGPoint, over window: NSWindow) {
        atoms.append((time, { [weak run, weak moved, weak window] in
            guard let run, let moved, let window else { return }
            let content = window.contentRect(forFrameRect: window.frame)
            moved.setFrameTopLeftPoint(NSPoint(
                x: (content.minX + at.x * content.width).rounded(),
                y: (content.maxY - at.y * content.height).rounded()))
            run.record(["kind": "place", "window": moved.title,
                        "frame": DemoDriver.globalRect(moved.frame),
                        "content": DemoDriver.globalRect(content)])
        }))
    }

    /// The panel's own Cancel after `seconds`, sent as a run-loop block; logged as
    /// `kind: panel` with the key a hand would press. A panel still up 0.7 s later (macOS
    /// serves it out of process) has its sheet ended, or its own modal session stopped, with
    /// `.cancel`, logged as `kind: panel_forced` (DV-20, FV-9).
    mutating func cancel(_ panel: NSSavePanel, seconds: Double) {
        time += seconds
        atoms.append((time, { [weak run, weak panel] in
            guard let run, let panel else { return }
            run.record(["kind": "panel", "answer": DemoPanelAnswer.cancel.rawValue,
                        "keys": DemoPanelAnswer.cancel.keys, "drawn_only": true,
                        "directory": panel.directoryURL?.path ?? "",
                        "name": panel.nameFieldStringValue,
                        "class": String(describing: type(of: panel))])
            DemoRun.later { panel.cancel(nil) }
        }))
        atoms.append((time + 0.7, { [weak run, weak panel] in
            guard let run, let panel, panel.isVisible else { return }
            if let parent = panel.sheetParent {
                parent.endSheet(panel, returnCode: .cancel)
            } else if NSApp.modalWindow === panel {
                NSApp.stopModal(withCode: .cancel)
            }
            run.record(["kind": "panel_forced", "answer": DemoPanelAnswer.cancel.rawValue,
                        "url": NSNull(), "visible": panel.isVisible])
        }))
        time += 0.8
    }

    /// The clip view's origin eased from `from` to `to` over `seconds` at 60 Hz, with the
    /// pointer resting over the scroll view, as a two-finger scroll moves a list under a still
    /// pointer (DV-18). The view is moved directly: AppKit offers no scroll-wheel constructor.
    mutating func scroll(_ clip: NSClipView, from: NSPoint, to: NSPoint, seconds: Double) {
        guard abs(to.y - from.y) >= 0.5 || abs(to.x - from.x) >= 0.5 else { return }
        let point = pointer
        atoms.append((time, { [weak run] in
            run?.record(["kind": "scroll", "x": Double(point.x), "y": Double(point.y),
                         "dx": Double(to.x - from.x), "dy": Double(to.y - from.y)])
        }))
        let samples = max(1, Int((seconds * 60).rounded()))
        let start = time
        for i in 1...samples {
            let share = CGFloat(Self.ease(Double(i) / Double(samples)))
            let origin = NSPoint(x: from.x + (to.x - from.x) * share,
                                 y: from.y + (to.y - from.y) * share)
            atoms.append((start + seconds * Double(i) / Double(samples), { [weak clip] in
                guard let clip else { return }
                clip.scroll(to: origin)
                clip.enclosingScrollView?.reflectScrolledClipView(clip)
            }))
        }
        time = start + seconds
    }

    static func ease(_ t: Double) -> Double {
        t < 0.5 ? 4 * t * t * t : 1 - pow(-2 * t + 2, 3) / 2
    }

    private static func point(at distance: CGFloat, points: [CGPoint], lengths: [CGFloat])
        -> CGPoint {
        guard let last = points.last else { return .zero }
        for i in 1..<max(points.count, 1) where lengths[i] >= distance {
            let span = lengths[i] - lengths[i - 1]
            let f = span > 0 ? (distance - lengths[i - 1]) / span : 1
            let a = points[i - 1], b = points[i]
            return CGPoint(x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f)
        }
        return last
    }
}
#endif
