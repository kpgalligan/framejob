import AppKit

#if FRAMEJOB_DEV_TOOLS
/// Finds a demo step's target on screen (spec §11 FV-6, FV-7): the window it is in and its
/// point in that window's base coordinates. The search order is the modal window's sheet chain,
/// the run window's sheets (deepest first), the app's visible floating panels and the panels
/// `DemoDriverExtensions.panels` accepts (each after its own sheets), then the window, so a
/// control in the window in front wins over a same-titled one behind it. A miss is nil, and the
/// run retries while a sheet is still opening; a house control whose reader is gone throws
/// (`DemoDriverControls`), and the step fails at once.
enum DemoDriverTargets {
    struct Hit {
        let window: NSWindow
        /// In `window`'s base coordinates.
        let point: NSPoint
        /// What was hit, for the run's log: it begins with the control's class name.
        var detail = ""
        /// The view hit, when the target names one (a click's `state`, a pop-up).
        weak var view: NSView?
        var global: CGPoint { DemoDriver.globalPoint(window.convertPoint(toScreen: point)) }
    }

    static func resolve(_ target: DemoTarget, in window: NSWindow) throws -> Hit? {
        for candidate in searchOrder(window) {
            guard let views = try visibleViews(candidate) else { continue }
            if var hit = try resolve(target, views: views, window: candidate) {
                let global = hit.global
                hit.detail += (candidate === window ? " in the window"
                    : candidate === NSApp.modalWindow ? " in the modal window"
                    : candidate.sheetParent == nil ? " in the panel \(candidate.title)" : " in a sheet")
                    + " at window \(Int(hit.point.x)),\(Int(hit.point.y))"
                    + ", global \(Int(global.x)),\(Int(global.y))"
                    + ", window frame \(DemoDriver.globalRect(candidate.frame).map(Int.init))"
                return hit
            }
        }
        return nil
    }

    /// What a `wait {until}` step's condition hit, or nil while it does not hold.
    static func holds(_ condition: DemoCondition, in window: NSWindow) throws -> String? {
        switch condition {
        case .target(let target):
            return try resolve(target, in: window)?.detail
        case .idle:
            guard ExportQueueController.shared.isIdle, AnalysisLane.shared.isIdle else { return nil }
            return "no export or analysis running"
        case .custom(let word):
            return DemoDriverExtensions.conditions[word]?.holds(window)
        }
    }

    /// The modal window's sheet chain, then the window's sheets (deepest first), then the
    /// accepted panels, each after its own sheets, then the window.
    static func searchOrder(_ window: NSWindow) -> [NSWindow] {
        func chain(_ root: NSWindow) -> [NSWindow] {
            var windows = [root]
            while let sheet = windows.last?.attachedSheet { windows.append(sheet) }
            return windows.reversed()
        }
        var order: [NSWindow] = []
        if let modal = NSApp.modalWindow, modal !== window, modal.sheetParent == nil {
            order = chain(modal)
        }
        return order + chain(window).dropLast()
            + NSApp.windows.filter { isPanel($0, of: window) }.flatMap(chain) + [window]
    }

    /// Whether `candidate` is a panel a run searches and accepts as key: a visible floating
    /// `NSPanel` (the recorder panel), or one `DemoDriverExtensions.panels` accepts.
    static func isPanel(_ candidate: NSWindow, of window: NSWindow) -> Bool {
        guard candidate.isVisible, candidate !== window, candidate.sheetParent == nil,
              candidate !== NSApp.modalWindow
        else { return false }
        if let panel = candidate as? NSPanel, panel.isFloatingPanel || panel.level == .floating {
            return true
        }
        return DemoDriverExtensions.panels.contains { $0(candidate, window) }
    }

    /// The window a `place` step moves: the app's visible window with this title that is
    /// neither the run's window nor a sheet.
    static func placeable(_ title: String, besides window: NSWindow) -> NSWindow? {
        NSApp.windows.first {
            $0.isVisible && $0.title == title && $0 !== window && $0.sheetParent == nil
        }
    }

    /// The open or save panel a `panel` step answers: the deepest one in the search order.
    static func filePanel(over window: NSWindow) -> NSSavePanel? {
        searchOrder(window).lazy.compactMap { $0 as? NSSavePanel }.first { $0.isVisible }
    }

    /// The sheets, modal windows and accepted panels in front of the run's window: the dialogs
    /// a take checks against the recorded content (`DemoRun.noteDialogs`, FV-10).
    static func dialogs(over window: NSWindow) -> [NSWindow] {
        searchOrder(window).filter { $0 !== window && $0.isVisible }
    }

    /// The window's visible views in view order, every house control among them verified.
    static func visibleViews(_ window: NSWindow) throws -> [NSView]? {
        guard window.isVisible, let content = window.contentView else { return nil }
        content.layoutSubtreeIfNeeded()
        let views = descendants(content).filter { !$0.isHiddenOrHasHiddenAncestor }
        for view in views { try DemoDriverControls.verify(view) }
        return views
    }

    /// `target` among one window's visible views (a `DemoSectionScope` hands it a section's).
    static func resolve(_ target: DemoTarget, views: [NSView], window: NSWindow) throws
        -> Hit? {
        switch target {
        case .identifier, .button, .label:
            return try view(for: target, among: views).flatMap { center($0, window) }
        case .slider:
            return try knob(target, among: views, window: window)
        case .within(let id, let at):
            guard let view = views.first(where: { matches($0, id) }), !view.visibleRect.isEmpty
            else { return nil }
            let bounds = view.bounds
            let y = view.isFlipped ? bounds.minY + at.y * bounds.height
                : bounds.maxY - at.y * bounds.height
            let point = view.convert(NSPoint(x: bounds.minX + at.x * bounds.width, y: y), to: nil)
            return Hit(window: window, point: point,
                       detail: "\(type(of: view)) at (\(at.x), \(at.y))", view: view)
        case .tab(let title):
            return tab(title, among: views, window: window)
        case .row(let name):
            return row(named: name, among: views, window: window)
        case .rowAt(let index):
            return row(at: index, among: views, window: window)
        case .custom(let kind):
            return try kind.resolve(among: views, in: window)
        }
    }

    /// The inspector's tab titled `title`: `PanelTabsView.tabRect`'s arithmetic (equal widths,
    /// `.rounded()` edges) over `InspectorTab`'s titles, as `InspectorTabBadge.tabRect` mirrors
    /// it. The strip is the only `PanelTabsView`.
    private static func tab(_ title: String, among views: [NSView], window: NSWindow) -> Hit? {
        guard let index = InspectorTab.allCases.first(where: { $0.title == title })?.rawValue,
              let strip = views.lazy.compactMap({ $0 as? PanelTabsView })
                .first(where: { !$0.visibleRect.isEmpty })
        else { return nil }
        let width = strip.bounds.width / CGFloat(max(InspectorTab.allCases.count, 1))
        let left = (CGFloat(index) * width).rounded()
        let right = (CGFloat(index + 1) * width).rounded()
        let point = strip.convert(NSPoint(x: (left + right) / 2, y: strip.bounds.midY), to: nil)
        return Hit(window: window, point: point, detail: "PanelTabsView tab \(title)", view: strip)
    }

    /// The visible table row with this name, in any table on screen: its first label's first
    /// line, aimed at the middle of that label's text (DV-21).
    private static func row(named name: String, among views: [NSView], window: NSWindow) -> Hit? {
        for table in views.compactMap({ $0 as? NSTableView }) where !table.visibleRect.isEmpty {
            let shown = table.rows(in: table.visibleRect)
            for row in shown.lowerBound..<shown.upperBound {
                for column in 0..<table.numberOfColumns {
                    guard let cell = table.view(atColumn: column, row: row, makeIfNecessary: false),
                          let (text, label) = rowLabel(cell), text == name
                    else { continue }
                    return Hit(window: window, point: textPoint(label, in: table),
                               detail: "\(type(of: table)) row \(row) (\(type(of: cell)))",
                               view: table)
                }
            }
        }
        return nil
    }

    /// The visible row at `index` (negative from the end) of the first table that has it.
    private static func row(at index: Int, among views: [NSView], window: NSWindow) -> Hit? {
        for table in views.compactMap({ $0 as? NSTableView }) where !table.visibleRect.isEmpty {
            let row = index < 0 ? table.numberOfRows + index : index
            let shown = table.rows(in: table.visibleRect)
            guard row >= 0, row < table.numberOfRows,
                  (shown.lowerBound..<shown.upperBound).contains(row)
            else { continue }
            let label = (0..<table.numberOfColumns).lazy
                .compactMap { table.view(atColumn: $0, row: row, makeIfNecessary: false) }
                .compactMap { rowLabel($0) }.first?.label
            let rect = table.rect(ofRow: row)
            let point = label.map { textPoint($0, in: table) }
                ?? table.convert(NSPoint(x: rect.midX, y: rect.midY), to: nil)
            return Hit(window: window, point: point,
                       detail: "\(type(of: table)) row \(row) of \(table.numberOfRows)",
                       view: table)
        }
        return nil
    }

    /// A row's name and the label a `{"row"}` click aims at: its first label with text, that
    /// label's first line, less everything from its first "·" on.
    private static func rowLabel(_ cell: NSView) -> (name: String, label: NSTextField)? {
        guard let field = descendants(cell).lazy.compactMap({ $0 as? NSTextField })
            .first(where: { !$0.isHiddenOrHasHiddenAncestor && !$0.stringValue.isEmpty })
        else { return nil }
        var rest = Substring(field.stringValue)
        if let line = rest.firstIndex(where: \.isNewline) { rest = rest[..<line] }
        if let dot = rest.firstIndex(of: "·") { rest = rest[..<dot] }
        return (rest.trimmingCharacters(in: .whitespaces), field)
    }

    /// The middle of a label's text, not of its frame: a table stretches a one-label cell to
    /// the column's width. Kept inside the table's visible rect.
    private static func textPoint(_ label: NSTextField, in table: NSTableView) -> NSPoint {
        let frame = label.convert(label.bounds, to: nil)
        let text = label.intrinsicContentSize
        let width = text.width > 0 ? min(text.width, frame.width) : frame.width
        let height = text.height > 0 ? min(text.height, frame.height) : frame.height
        let visible = table.convert(table.visibleRect, to: nil).insetBy(dx: 2, dy: 2)
        return NSPoint(x: min(max(frame.minX + width / 2, visible.minX), visible.maxX),
                       y: min(max(frame.maxY - height / 2, visible.minY), visible.maxY))
    }

    static func matches(_ view: NSView, _ id: String) -> Bool {
        view.accessibilityIdentifier() == id || view.identifier?.rawValue == id
    }

    /// The centre of the view's bounds; `visibleRect` only says whether any of it shows (a
    /// sheet's button answered its whole sheet as its visible rect, DV prototype).
    static func center(_ view: NSView, _ window: NSWindow) -> Hit? {
        guard !view.visibleRect.isEmpty else { return nil }
        let frame = view.convert(view.bounds, to: nil)
        return Hit(window: window, point: NSPoint(x: frame.midX, y: frame.midY),
                   detail: "\(type(of: view)) at \(Int(frame.minX)),\(Int(frame.minY)) "
                       + "\(Int(frame.width))x\(Int(frame.height))",
                   view: view)
    }

    static func descendants(_ view: NSView) -> [NSView] {
        [view] + view.subviews.flatMap(descendants)
    }
}
#endif
