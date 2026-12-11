import AppKit

#if FRAMEJOB_DEV_TOOLS
// The inspector's demo targets (spec §11 FV-13, FV-15): a tab or a Clip sub-tab, a section's
// header, and `in`, which narrows a generic target to one open section; and the argument
// readers every editor kind shares.

/// `{"inspector": title}`: an `InspectorTab` title at FV-6's `{"tab"}` point, else a
/// `ClipSubTab` title at the middle of its cell; `"Clip"` is the main tab and `"Clip/<title>"`
/// always a sub-tab. A title not in the strip shown is not on screen.
struct DemoInspectorTarget: DemoTargetKind {
    let title: String

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard let title = raw as? String, !title.isEmpty else {
            throw DemoDriverError(message: "Step \(step): inspector is a tab's or a Clip sub-tab's "
                + "title.")
        }
        return DemoInspectorTarget(title: title)
    }

    var label: String { "the inspector's \(title)" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        let sub: String
        if title.hasPrefix("Clip/") {
            sub = String(title.dropFirst("Clip/".count))
        } else if InspectorTab.allCases.contains(where: { $0.title == title }) {
            return try DemoDriverTargets.resolve(.tab(title), views: views, window: window)
        } else {
            sub = title
        }
        guard let strip = views.lazy.compactMap({ $0 as? ClipSubTabsView })
                .first(where: { !$0.visibleRect.isEmpty }),
              let index = strip.tabs.firstIndex(where: { $0.title == sub })
        else { return nil }
        let cell = strip.cellRect(index)
        guard strip.visibleRect.intersects(cell) else { return nil }
        return DemoDriverTargets.Hit(
            window: window, point: strip.convert(NSPoint(x: cell.midX, y: cell.midY), to: nil),
            detail: "ClipSubTabsView sub-tab \(sub)", view: strip)
    }
}

/// `{"section": title | id}`: the section's header, 24 pt in from its left at mid height. A
/// `click {state}` reads its `isExpanded` (`DemoDriverExtensions.states`).
struct DemoSectionTarget: DemoTargetKind {
    let name: String

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard let name = raw as? String, !name.isEmpty else {
            throw DemoDriverError(message: "Step \(step): section is an inspector section's title "
                + "or id.")
        }
        return DemoSectionTarget(name: name)
    }

    /// The visible section with this id or title, the first in view order; with `showing`
    /// false, one whose header is scrolled out of view too (a `scroll` step's, FV-61).
    static func section(_ name: String, among views: [NSView], showing: Bool = true)
        -> InspectorSection? {
        views.lazy.compactMap { $0 as? InspectorSection }.first {
            ($0.id == name || $0.title == name) && (!showing || !$0.header.visibleRect.isEmpty)
        }
    }

    var label: String { "the section \(name)" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let section = Self.section(name, among: views) else { return nil }
        let header = section.header
        let point = NSPoint(x: header.bounds.minX + 24, y: header.bounds.midY)
        guard header.visibleRect.contains(point) else { return nil }
        return DemoDriverTargets.Hit(
            window: window, point: header.convert(point, to: nil),
            detail: "InspectorSectionHeader \(section.title) (\(section.id), "
                + (header.isExpanded ? "open" : "closed") + ")",
            view: header)
    }
}

/// A generic target with `"in": section` beside it (FV-15): looked up among that expanded
/// section's descendants only; a collapsed section is not on screen.
struct DemoSectionScope: DemoTargetKind {
    let inner: DemoTarget
    let section: String

    var label: String { "\(inner.label) in the section \(section)" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let found = DemoSectionTarget.section(section, among: views), found.isExpanded
        else { return nil }
        let inside = views.filter { $0.isDescendant(of: found) }
        guard var hit = try DemoDriverTargets.resolve(inner, views: inside, window: window)
        else { return nil }
        hit.detail += " in the section \(found.title)"
        return hit
    }
}

/// Argument readers the editor's target kinds share.
enum DemoArgs {
    /// A JSON true or false: `is Bool` holds for every 0 and 1 a JSON number bridges to.
    static func isFlag(_ number: NSNumber) -> Bool {
        CFGetTypeID(number) == CFBooleanGetTypeID()
    }

    /// A whole number from 0, never a JSON true or false (spec §11 FV-33).
    static func whole(_ number: NSNumber) -> Int? {
        guard !isFlag(number), let value = Int(exactly: number.doubleValue), value >= 0 else {
            return nil
        }
        return value
    }

    /// A clip's or a marker's id: a whole number 0…`UInt32.max`, never a JSON true or false
    /// (spec §11 FV-64); a larger one is no id, never a clamped one.
    static func id(_ number: NSNumber) -> UInt32? {
        whole(number).flatMap { UInt32(exactly: $0) }
    }

    static func nth(_ raw: Any?, step: Int) throws -> Int? {
        guard let raw else { return nil }
        guard let number = raw as? NSNumber, !isFlag(number), let value = whole(number) else {
            throw DemoDriverError(message: "Step \(step): nth is a whole number from 0.")
        }
        return value
    }

    static func number(_ raw: Any?) -> Double? {
        guard let number = raw as? NSNumber, !isFlag(number) else { return nil }
        let value = number.doubleValue
        return value.isFinite ? value : nil
    }

    /// An object target's value, every key of it read by its kind.
    static func object(_ raw: Any, step: Int, kind: String, reads: Set<String>) throws
        -> [String: Any] {
        guard let object = raw as? [String: Any] else {
            throw DemoDriverError(message: "Step \(step): \(kind) is an object of "
                + reads.sorted().joined(separator: ", ") + ".")
        }
        if let extra = object.keys.sorted().first(where: { !reads.contains($0) }) {
            throw DemoDriverError(message: "Step \(step): \(kind) takes no \(extra) (it reads "
                + reads.sorted().joined(separator: ", ") + ").")
        }
        return object
    }

    static func edge(_ raw: Any?, step: Int, name: String) throws -> TimelineEdge? {
        guard let raw else { return nil }
        switch raw as? String {
        case "start"?: return .start
        case "end"?: return .end
        default: throw DemoDriverError(message: "Step \(step): \(name) is start or end.")
        }
    }

    static func seconds(_ value: Double) -> String { String(format: "%g", value) }
}

#endif
