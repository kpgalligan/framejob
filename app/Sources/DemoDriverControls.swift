import AppKit

#if FRAMEJOB_DEV_TOOLS
/// The house controls a demo step reads and sets (spec §11 FV-6). `OptionControls.swift` is
/// carried from Rasterize and not forked, and the properties a step needs are private. Three
/// strings are read through `Mirror` by name; no closure is, because a closure read through
/// `Mirror` answers garbage when called (FV-6). The house pop-up is set through its own menu
/// handler, by selector. A name that is gone, or holds another type, is never "no such control"
/// and never a step that worked: every reader throws naming the class and the property, and
/// `DemoDriverTargets` verifies a house control wherever it visits one, so the step fails at
/// once with that sentence. A house color swatch is set through its own press and the shared
/// color panel's action (FV-35): the panel's target read by key-value coding, its action by
/// selector, nothing of the swatch read.
enum DemoDriverControls {
    /// The property and selector names, one a line.
    private enum Name {
        static let buttonTitle = "title"
        static let checkboxLabel = "label"
        static let popupItems = "items"
        static let popupPick = "itemPicked:"
        static let panelTarget = "target"
        static let panelAction = "colorChanged:"
    }

    /// The stored property `name` of `object`, as a `T`; throws when there is none of that type.
    private static func child<T>(_ object: AnyObject, _ name: String, as _: T.Type) throws -> T {
        let found = Mirror(reflecting: object).children.first { $0.label == name }?.value
        guard let value = found as? T else {
            throw DemoDriverError(
                message: "\(type(of: object)) has no \(name) the demo driver can read.")
        }
        return value
    }

    /// The house pop-up's own menu handler; throws when it does not answer to it.
    private static func pickSelector(of popup: OptionPopupControl) throws -> Selector {
        let selector = NSSelectorFromString(Name.popupPick)
        guard popup.responds(to: selector) else {
            throw DemoDriverError(
                message: "OptionPopupControl has no \(Name.popupPick) the demo driver can call.")
        }
        return selector
    }

    /// What can be read or asked of `view`, for a house control: the title; the label; the
    /// items and the selector. A no-op for a swatch and any other view.
    static func verify(_ view: NSView) throws {
        switch view {
        case let button as OptionButtonControl:
            _ = try title(of: button)
        case let box as OptionCheckboxControl:
            _ = try label(of: box)
        case let popup as OptionPopupControl:
            _ = try items(of: popup)
            _ = try pickSelector(of: popup)
        default:
            break
        }
    }

    static func title(of button: OptionButtonControl) throws -> String {
        try child(button, Name.buttonTitle, as: String.self)
    }

    static func label(of box: OptionCheckboxControl) throws -> String {
        try child(box, Name.checkboxLabel, as: String.self)
    }

    static func items(of popup: OptionPopupControl) throws -> [String] {
        try child(popup, Name.popupItems, as: [String].self)
    }

    /// The pop-up's row at `index` chosen as its menu chooses it: its own `itemPicked(_:)`
    /// with a menu item tagged `index`. `perform(_:with:)`'s answer is undefined for a method
    /// that returns nothing, so it is discarded unread.
    static func choose(_ index: Int, in popup: OptionPopupControl) throws {
        let selector = try pickSelector(of: popup)
        let item = NSMenuItem(title: "", action: nil, keyEquivalent: "")
        item.tag = index
        _ = popup.perform(selector, with: item)
        popup.needsDisplay = true
    }

    /// `color` set on a house swatch as a pick in the Colors panel sets it (spec §11 FV-35),
    /// called on main inside one undo group: the panel unbound, hidden and made transparent
    /// first, so the swatch's own `panel.color = read()` reaches no earlier swatch and no frame
    /// of the panel shows; the swatch's own press at `hit`, which binds the panel to its relay;
    /// the panel's color set and its action sent to its target (the relay's write guards an
    /// unchanged color, so a second write is nothing). The panel is put away, its transparency
    /// restored and the hit's window made key again on every path out, before the answer:
    /// whether the panel showed (its `alphaValue` above 0 when the press returned, or still
    /// visible after it was put away) and whether it was open when the pick reached it.
    static func pick(_ color: NSColor, on swatch: OptionSwatchControl,
                     at hit: DemoDriverTargets.Hit) throws -> (shown: Bool, wasOpen: Bool) {
        let panel = NSColorPanel.shared
        let alpha = panel.alphaValue
        let wasOpen = panel.isVisible
        panel.setTarget(nil)
        panel.setAction(nil)
        panel.orderOut(nil)
        panel.alphaValue = 0
        var pressAlpha: CGFloat = 0
        let outcome = Result<Void, Error> {
            guard let press = NSEvent.mouseEvent(
                with: .leftMouseDown, location: hit.point, modifierFlags: [],
                timestamp: ProcessInfo.processInfo.systemUptime,
                windowNumber: hit.window.windowNumber, context: nil, eventNumber: 0,
                clickCount: 1, pressure: 1)
            else {
                throw DemoDriverError(message: "The demo driver could not make a press on the "
                    + "swatch.")
            }
            swatch.mouseDown(with: press)
            pressAlpha = panel.alphaValue
            guard panel.isVisible else {
                throw DemoDriverError(
                    message: "The swatch is disabled: its press did not open the color panel.")
            }
            let found = ObjCException.catching { panel.value(forKey: Name.panelTarget) }
            guard let target = (try? found.get()) as? NSObject else {
                throw DemoDriverError(message: "NSColorPanel has no target the demo driver can read.")
            }
            let selector = NSSelectorFromString(Name.panelAction)
            guard target.responds(to: selector) else {
                throw DemoDriverError(message: "The color panel's target has no "
                    + "\(Name.panelAction) the demo driver can call.")
            }
            panel.color = color
            _ = target.perform(selector, with: panel)
        }
        panel.orderOut(nil)
        panel.alphaValue = alpha
        if !hit.window.isKeyWindow { hit.window.makeKey() }
        try outcome.get()
        return (pressAlpha > 0 || panel.isVisible, wasOpen)
    }
}
#endif
