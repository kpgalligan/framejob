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

    /// The kinds this core parses itself, and the sibling keys each reads beside it (FV-13).
    static let siblings: [String: Set<String>] = [
        "id": ["at", "in"], "button": ["in"], "slider": ["in"], "label": ["in"], "row": [],
        "tab": [],
    ]

    static let kinds = ["id", "button", "slider", "label", "row", "tab"]

    /// Exactly one kind key, and beside it only the keys that kind reads: `{"id": …}` (with
    /// `"at": [x, y]` beside it for a point inside the view), `{"button": …}`,
    /// `{"slider": …}`, `{"label": …}` (each with `"in": section` beside it to look inside one
    /// inspector section, FV-15), `{"row": name | index}`, `{"tab": …}`, or a key of
    /// `DemoDriverExtensions.targetKinds` with its siblings.
    static func parse(_ value: Any?, step: Int) throws -> DemoTarget {
        let custom = DemoDriverExtensions.targetKinds.keys.sorted()
        let usage = DemoDriverError(message: "Step \(step): target is one of "
            + (kinds + custom).map { "{\"\($0)\": …}" }.joined(separator: ", ")
            + ", with at and in beside an id and in beside a button, slider or label.")
        guard let object = value as? [String: Any] else { throw usage }
        let named = object.keys.filter {
            siblings[$0] != nil || DemoDriverExtensions.targetKinds[$0] != nil
        }.sorted()
        if named.count > 1 {
            throw DemoDriverError(message: "Step \(step): a target holds one kind key; this one "
                + "holds \(named.joined(separator: " and ")).")
        }
        guard let key = named.first, let raw = object[key] else { throw usage }
        let reads = siblings[key] ?? DemoDriverExtensions.targetKinds[key]?.siblings ?? []
        if let extra = object.keys.sorted().first(where: { $0 != key && !reads.contains($0) }) {
            throw DemoDriverError(message: "Step \(step): target \(key) takes no \(extra) (it reads "
                + (reads.isEmpty ? "no other key" : reads.sorted().joined(separator: ", ")) + ").")
        }
        var rest = object
        rest.removeValue(forKey: key)
        if let kind = DemoDriverExtensions.targetKinds[key] {
            return .custom(try kind.parse(raw, rest, step))
        }
        var section: String?
        if let scope = rest["in"] {
            guard let title = scope as? String, !title.isEmpty else {
                throw DemoDriverError(message: "Step \(step): in is an inspector section's title "
                    + "or id.")
            }
            section = title
        }
        let target = try core(key, raw, at: rest["at"], step: step)
        return section.map { .custom(DemoSectionScope(inner: target, section: $0)) } ?? target
    }

    /// One of the core's own kinds, its siblings already checked.
    private static func core(_ key: String, _ raw: Any, at: Any?, step: Int) throws -> DemoTarget {
        if key == "row", let number = raw as? NSNumber, !(raw is String) {
            guard let index = Int(exactly: number.doubleValue) else {
                throw DemoDriverError(message: "Step \(step): row is a name or a whole index.")
            }
            return .rowAt(index)
        }
        guard let text = raw as? String, !text.isEmpty else {
            throw DemoDriverError(message: "Step \(step): target \(key) is a non-empty string.")
        }
        switch key {
        case "id":
            guard let at else { return .identifier(text) }
            let fraction = try point(at, step: step, name: "at")
            guard (0...1).contains(fraction.x), (0...1).contains(fraction.y) else {
                throw DemoDriverError(message: "Step \(step): at is [x, y], each a fraction 0…1 "
                    + "of an {\"id\": …} target's bounds from its top left.")
            }
            return .within(text, at: fraction)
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
