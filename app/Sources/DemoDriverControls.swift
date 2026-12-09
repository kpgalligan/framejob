import AppKit

#if FRAMEJOB_DEV_TOOLS
/// The house controls a demo step reads and sets (spec §11 FV-6). `OptionControls.swift` is
/// carried from Rasterize and not forked, and the properties a step needs are private. Three
/// strings are read through `Mirror` by name; no closure is, because a closure read through
/// `Mirror` answers garbage when called (FV-6). The house pop-up is set through its own menu
/// handler, by selector. A name that is gone, or holds another type, is never "no such control"
/// and never a step that worked: every reader throws naming the class and the property, and
/// `DemoDriverTargets` verifies a house control wherever it visits one, so the step fails at
/// once with that sentence.
enum DemoDriverControls {
    /// The property and selector names, one a line.
    private enum Name {
        static let buttonTitle = "title"
        static let checkboxLabel = "label"
        static let popupItems = "items"
        static let popupPick = "itemPicked:"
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
}
#endif
