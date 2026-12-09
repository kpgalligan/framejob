import AppKit

#if FRAMEJOB_DEV_TOOLS
/// The app's state around a demo run's posted press (spec §11 FV-43): read when a `down` is
/// posted (its row's `press`) and again when `sendEvent` dispatches it (`dispatched`), so a click
/// that did nothing says what the app was doing as it went in.
enum DemoPressState {
    /// The state at `point`, in the window's base coordinates.
    static func read(at point: NSPoint, in window: NSWindow) -> [String: Any] {
        var state: [String: Any] = [
            "active": NSApp.isActive, "key": window.isKeyWindow, "main": window.isMainWindow,
            "frontmost": frontmost(), "hit": "", "responder": responder(of: window),
            "menu": DemoDriverMenus.open != nil, "modal": NSApp.modalWindow != nil,
            "mode": RunLoop.current.currentMode?.rawValue ?? "", "idle": idle(),
        ]
        // The theme frame has no superview, so its hit test takes window base coordinates.
        guard let hit = window.contentView?.superview?.hitTest(point) else { return state }
        state["hit"] = String(describing: type(of: hit))
        var view: NSView? = hit
        while let candidate = view, !(candidate is NSControl) { view = candidate.superview }
        if let control = view as? NSControl { state["enabled"] = control.isEnabled }
        return state
    }

    /// The frontmost app's name, `""` when it is this process.
    private static func frontmost() -> String {
        guard let app = NSWorkspace.shared.frontmostApplication,
              app.processIdentifier != ProcessInfo.processInfo.processIdentifier
        else { return "" }
        return app.localizedName ?? ""
    }

    /// The first responder's class; a field editor named by its delegate's.
    private static func responder(of window: NSWindow) -> String {
        guard let responder = window.firstResponder else { return "" }
        if let text = responder as? NSTextView, text.isFieldEditor {
            let owner = text.delegate.map { String(describing: type(of: $0)) } ?? "nothing"
            return "field editor of \(owner)"
        }
        return String(describing: type(of: responder))
    }

    /// Seconds since the last HARDWARE input of any type (`take.py`'s `idle_seconds`): a run's own
    /// posted events never reach the HID state.
    private static func idle() -> Double {
        guard let any = CGEventType(rawValue: ~0) else { return -1 }
        return CGEventSource.secondsSinceLastEventType(.hidSystemState, eventType: any)
    }
}
#endif
