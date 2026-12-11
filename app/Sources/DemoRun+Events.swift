import AppKit

#if FRAMEJOB_DEV_TOOLS
/// A demo run's events (spec §11 FV-2, FV-10): pointer samples, presses, modifier keys and key
/// presses posted to the app's own queue, each logged as it is posted, and the dialogs in
/// front of the run's window.
extension DemoRun {
    /// One pointer sample. While the app is behind, a sample other than a movement's last is
    /// not posted, as AppKit coalesces a hardware drag (DV-11); a sample where the last posted
    /// event already was is not posted either, as a resting hand sends nothing (DV-19); and a
    /// sample whose successor is already due is stale and not posted, so a late tick posts only
    /// its latest sample, as the window server coalesces a hardware drag (DV-21).
    func movePointer(to point: CGPoint, window: NSWindow, type: NSEvent.EventType,
                     flags: NSEvent.ModifierFlags, final: Bool) {
        pointer = point
        let now = DemoDriver.hostNow()
        let stale = pending.first.map { $0.at <= now } ?? false
        if !final && (point == lastPosted || stale || clock.isBehind(now: now)) { return }
        let index = record(["kind": "move", "x": Double(point.x), "y": Double(point.y)])
        post(type, at: point, window: window, count: type == .mouseMoved ? 0 : 1, flags: flags,
             entry: index)
    }

    /// The pointer drawn at `point`: a `move` row (`drawn_only`) and nothing posted, a drawn
    /// drag's movement (spec §11 FV-17).
    func drawPointer(to point: CGPoint) {
        pointer = point
        record(["kind": "move", "x": Double(point.x), "y": Double(point.y), "drawn_only": true])
    }

    /// A posted press or release; a press's row carries the state as it is posted (`press`,
    /// FV-43) and becomes `lastPress`. Answers the row's log index.
    @discardableResult
    func click(_ type: NSEvent.EventType, at point: CGPoint, window: NSWindow, count: Int,
               flags: NSEvent.ModifierFlags) -> Int {
        var entry: [String: Any] = ["kind": type == .leftMouseDown ? "down" : "up",
                                    "x": Double(point.x), "y": Double(point.y), "button": 0,
                                    "count": count]
        if !flags.isEmpty { entry["modifiers"] = Self.names(flags) }
        let pressed = type == .leftMouseDown
        if pressed {
            let location = window.convertPoint(fromScreen: DemoDriver.screenPoint(point))
            entry["press"] = DemoPressState.read(at: location, in: window)
        }
        let index = record(entry)
        if pressed { lastPress = index }
        post(type, at: point, window: window, count: count, flags: flags, entry: index)
        return index
    }

    private func post(_ type: NSEvent.EventType, at point: CGPoint, window: NSWindow, count: Int,
                      flags: NSEvent.ModifierFlags, entry: Int) {
        lastPosted = point
        let location = window.convertPoint(fromScreen: DemoDriver.screenPoint(point))
        let pressed = type == .leftMouseDown || type == .leftMouseDragged
        guard let event = NSEvent.mouseEvent(
            with: type, location: location, modifierFlags: flags,
            timestamp: clock.stamp(logIndex: entry), windowNumber: window.windowNumber,
            context: nil, eventNumber: 0, clickCount: count,
            pressure: pressed ? 1 : 0)
        else { return }
        NSApp.postEvent(event, atStart: false)
    }

    /// The modifier keys as a hand presses them: one `flagsChanged` with these flags down
    /// (none: all up), on the key of the first one. The presses themselves carry the flags
    /// too, which is what a view reads at mouse-down.
    func postFlags(_ flags: NSEvent.ModifierFlags, window: NSWindow) {
        let codes: [(NSEvent.ModifierFlags, CGKeyCode, CGEventFlags)] = [
            (.command, 55, .maskCommand), (.shift, 56, .maskShift),
            (.option, 58, .maskAlternate), (.control, 59, .maskControl),
        ]
        let held = (flags.isEmpty ? lastFlags : flags)
        guard let code = codes.first(where: { held.contains($0.0) })?.1,
              let source = CGEventSource(stateID: .privateState),
              let cg = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: !flags.isEmpty)
        else { return }
        cg.type = .flagsChanged
        cg.flags = CGEventFlags(codes.filter { flags.contains($0.0) }.map { $0.2 })
        lastFlags = flags
        guard let event = NSEvent(cgEvent: cg) else { return }
        NSApp.postEvent(event, atStart: false)
    }

    static func names(_ flags: NSEvent.ModifierFlags) -> [String] {
        [(NSEvent.ModifierFlags.command, "cmd"), (.shift, "shift"), (.option, "opt"),
         (.control, "ctrl")].filter { flags.contains($0.0) }.map { $0.1 }
    }

    /// A press or release drawn at `point` and not posted: a `down` or `up` row (`drawn_only`)
    /// for the cursor file (a menu pick's click on its item, FV-40; a row menu's secondary click,
    /// `button` 1, FV-62).
    func drawPress(_ down: Bool, at point: CGPoint, button: Int = 0) {
        record(["kind": down ? "down" : "up", "x": Double(point.x), "y": Double(point.y),
                "button": button, "count": 1, "drawn_only": true])
    }

    /// A key press or release; the press is logged as `key` (its spelling and code) or, typed,
    /// as `type` (its text), which the cursor file leaves out (DV-4, DV-16). An unlogged one
    /// (`logged` false) is a menu pick's own arrow or Return, which a hand's pointer stands for
    /// in the take (FV-40).
    func press(_ key: DemoKey, down: Bool, typed: Bool, logged: Bool = true) {
        guard let source = CGEventSource(stateID: .privateState),
              let cg = CGEvent(keyboardEventSource: source, virtualKey: key.code, keyDown: down)
        else { return }
        cg.flags = key.flags
        if typed {
            let text = Array(key.spelled.utf16)
            cg.keyboardSetUnicodeString(stringLength: text.count, unicodeString: text)
        }
        guard let event = NSEvent(cgEvent: cg) else { return }
        if down && logged {
            record(typed ? ["kind": "type", "text": key.spelled]
                : ["kind": "key", "keys": key.spelled, "code": Int(key.code)])
        }
        NSApp.postEvent(event, atStart: false)
    }

    // MARK: - Dialogs

    /// An app-modal window the run meets that reaches past the prepared content is centred
    /// over it once (`DemoDriver.placeModal`, which does nothing before `demo_prepare`): AppKit
    /// puts an alert on the screen, not over the window (DV-21). Logged as `kind: place`.
    func centreModal(over window: NSWindow) {
        guard let modal = NSApp.modalWindow, modal !== window, modal.sheetParent == nil,
              modal.isVisible, !centred.contains(modal.windowNumber)
        else { return }
        centred.insert(modal.windowNumber)
        let content = window.contentRect(forFrameRect: window.frame)
        let before = modal.frame
        guard !content.contains(before) else { return }
        DemoDriver.placeModal(modal)
        guard modal.frame != before else { return }
        record(["kind": "place", "window": modal.title, "modal": true,
                "from": DemoDriver.globalRect(before), "frame": DemoDriver.globalRect(modal.frame),
                "content": DemoDriver.globalRect(content)])
    }

    /// Every sheet, modal window or accepted panel in front of the run's window, once its frame
    /// has held still for 0.2 s (a sheet slides in): its title, controller, frame, the window's
    /// content rect and how far it reaches past each content edge (positive: past it), and
    /// whether it is a system open or save panel (`file_panel`, FV-59). A frame that settles
    /// somewhere new is logged again (DV-19, FV-10).
    func noteDialogs(_ window: NSWindow, now: Double) {
        let content = window.contentRect(forFrameRect: window.frame)
        var seen: Set<Int> = []
        for dialog in DemoDriverTargets.dialogs(over: window) {
            let number = dialog.windowNumber
            seen.insert(number)
            let frame = dialog.frame
            guard let known = dialogs[number], known.frame == frame else {
                dialogs[number] = (frame, now, false)
                continue
            }
            guard !known.logged, now - known.since >= 0.2 else { continue }
            dialogs[number]?.logged = true
            let controller = dialog.windowController.map { "\(type(of: $0))" }
                ?? dialog.contentViewController.map { "\(type(of: $0))" } ?? "\(type(of: dialog))"
            let past: [String: Double] = [
                "bottom": Double(content.minY - frame.minY), "top": Double(frame.maxY - content.maxY),
                "left": Double(content.minX - frame.minX), "right": Double(frame.maxX - content.maxX),
            ]
            record(["kind": "dialog", "title": dialog.title, "controller": controller,
                    "modal": dialog === NSApp.modalWindow,
                    "panel": dialog.sheetParent == nil && dialog !== NSApp.modalWindow,
                    "file_panel": dialog is NSSavePanel,
                    "frame": DemoDriver.globalRect(frame),
                    "content": DemoDriver.globalRect(content), "past": past])
        }
        dialogs = dialogs.filter { seen.contains($0.key) }
    }
}
#endif
