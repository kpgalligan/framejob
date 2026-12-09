import AppKit

#if FRAMEJOB_DEV_TOOLS
/// Where a demo step acts (spec §11 FV-6, FV-7): resolved in the modal window, a sheet, an
/// accepted panel or the run's window at the moment the step begins (`DemoDriverTargets`).
/// The editor's own targets are FV1b's, through `DemoDriverExtensions.targetKinds`.
enum DemoTarget {
    /// A view whose accessibility identifier or `NSUserInterfaceItemIdentifier` is this.
    case identifier(String)
    /// A point inside the view with this identifier: fractions of its bounds, x from the left
    /// and y from the top (DV-19).
    case within(String, at: CGPoint)
    /// An enabled `NSButton` with this title, an `OptionButtonControl` with this title or an
    /// `OptionCheckboxControl` with this label.
    case button(String)
    /// The `NSSlider` or `InspectorSliderControl` right of the label with this text, on the
    /// label's row: its knob.
    case slider(String)
    /// The first control right of the label with this text on its row, or the
    /// `OptionCheckboxControl` whose own label it is: what the inspector's controls are named
    /// by, since they carry no identifiers.
    case label(String)
    /// The visible table row with this name: its first label's first line (DV-21).
    case row(String)
    /// The visible row at this index of the first table that has it, negative from the end
    /// (DV-24).
    case rowAt(Int)
    /// The inspector's tab with this title (`InspectorTab`), drawn by `PanelTabsView`.
    case tab(String)
    /// A kind of `DemoDriverExtensions.targetKinds` (FV1b's).
    case custom(any DemoTargetKind)

    /// The kinds this core parses itself.
    static let kinds = ["id", "button", "slider", "label", "row", "tab"]

    /// Exactly one key: `{"id": …}` (with `"at": [x, y]` beside it for a point inside the
    /// view), `{"button": …}`, `{"slider": …}`, `{"label": …}`, `{"row": name | index}`,
    /// `{"tab": …}`, or a key of `DemoDriverExtensions.targetKinds`.
    static func parse(_ value: Any?, step: Int) throws -> DemoTarget {
        let custom = DemoDriverExtensions.targetKinds.keys.sorted()
        let usage = DemoDriverError(message: "Step \(step): target is one of "
            + (kinds + custom).map { "{\"\($0)\": …}" }.joined(separator: ", ")
            + ", with \"at\": [x, y] beside an id for a point inside it.")
        guard var object = value as? [String: Any] else { throw usage }
        var at: CGPoint?
        if object.count == 2, let raw = object.removeValue(forKey: "at") {
            let fraction = try point(raw, step: step, name: "at")
            let takesAt = object.keys.first.map {
                $0 == "id" || DemoDriverExtensions.targetKinds[$0]?.takesAt == true
            } ?? false
            guard takesAt, (0...1).contains(fraction.x), (0...1).contains(fraction.y) else {
                throw DemoDriverError(message: "Step \(step): at is [x, y], each a fraction 0…1 "
                    + "of an {\"id\": …} target's bounds from its top left.")
            }
            at = fraction
        }
        guard object.count == 1, let (key, raw) = object.first else { throw usage }
        if let kind = DemoDriverExtensions.targetKinds[key] {
            return .custom(try kind.parse(raw, at, step))
        }
        if key == "row", let number = raw as? NSNumber, !(raw is String) {
            guard let index = Int(exactly: number.doubleValue) else {
                throw DemoDriverError(message: "Step \(step): row is a name or a whole index.")
            }
            return .rowAt(index)
        }
        guard kinds.contains(key) else {
            throw DemoDriverError(message: "Step \(step): \(key) is not a target kind.")
        }
        guard let text = raw as? String, !text.isEmpty else {
            throw DemoDriverError(message: "Step \(step): target \(key) is a non-empty string.")
        }
        switch key {
        case "id": return at.map { .within(text, at: $0) } ?? .identifier(text)
        case "button": return .button(text)
        case "slider": return .slider(text)
        case "label": return .label(text)
        case "row": return .row(text)
        default: return .tab(text)
        }
    }

    /// `[x, y]` as finite numbers.
    static func point(_ raw: Any?, step: Int, name: String) throws -> CGPoint {
        guard let pair = raw as? [Any], pair.count == 2,
              let x = (pair[0] as? NSNumber)?.doubleValue,
              let y = (pair[1] as? NSNumber)?.doubleValue, x.isFinite, y.isFinite
        else {
            throw DemoDriverError(message: "Step \(step): \(name) is [x, y].")
        }
        return CGPoint(x: x, y: y)
    }

    var label: String {
        switch self {
        case .identifier(let id): return "id \(id)"
        case .within(let id, let at): return "point (\(at.x), \(at.y)) of id \(id)"
        case .button(let title): return "button \(title)"
        case .slider(let label): return "slider \(label)"
        case .label(let text): return "the control labeled \(text)"
        case .row(let name): return "the table row \(name)"
        case .rowAt(let index): return "the table row at index \(index)"
        case .tab(let title): return "the \(title) tab"
        case .custom(let kind): return kind.label
        }
    }
}
#endif
