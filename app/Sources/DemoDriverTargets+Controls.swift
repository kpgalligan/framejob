import AppKit

#if FRAMEJOB_DEV_TOOLS
/// The controls a demo step acts on (spec §11 FV-6): a view by identifier, button title or row
/// label, a slider's knob and its path, a pop-up, a scroll view, an AppKit checkbox's state.
/// House controls are read through `DemoDriverControls`, which throws when a reader is gone.
extension DemoDriverTargets {
    /// The view an `{"id"}`, `{"button"}`, `{"label"}` or `{"slider"}` target names in one
    /// window's visible views; the first visible match in view order wins. With `showing` false
    /// a label scrolled out of view names its control too (a `scroll` step's, FV-61).
    static func view(for target: DemoTarget, among views: [NSView], showing: Bool = true) throws
        -> NSView? {
        switch target {
        case .identifier(let id), .within(let id, _):
            return views.first { matches($0, id) }
        case .button(let title):
            for view in views {
                if let button = view as? NSButton, button.isEnabled, button.title == title {
                    return button
                }
                if let button = view as? OptionButtonControl,
                   try DemoDriverControls.title(of: button) == title { return button }
                if let box = view as? OptionCheckboxControl,
                   try DemoDriverControls.label(of: box) == title { return box }
            }
            return nil
        case .label(let text):
            return try labelled(text, among: views, showing: showing) { isControl($0) }
        case .slider(let text):
            return try labelled(text, among: views, showing: showing) {
                ($0 as? NSSlider)?.isEnabled == true || $0 is InspectorSliderControl
            }
        default:
            return nil
        }
    }

    /// The view a target names among one window's visible views: a custom kind's `Hit.view`
    /// (a `DemoSectionScope`'s among its section), or the generic lookup's, so `slide`, `scroll`
    /// and `choose` reach both through this one lookup (spec §11 FV-13).
    static func named(_ target: DemoTarget, among views: [NSView], window: NSWindow) throws
        -> NSView? {
        if case .custom(let kind) = target {
            return try kind.resolve(among: views, in: window)?.view
        }
        return try view(for: target, among: views)
    }

    /// A control a `{"label"}` may name: an `NSControl` or a house control, but never a label,
    /// a tag or a note (a non-editable text field), never a read-only readout
    /// (`OptionDisplayControl`: the Document tab's summary reads "Background" too) and never
    /// the row's mark gutter.
    private static func isControl(_ view: NSView) -> Bool {
        if let field = view as? NSTextField, !field.isEditable { return false }
        if view is InspectorMarkGutter || view is OptionDisplayControl { return false }
        return view is NSControl || view is OptionControl
    }

    /// The first view `accepts` right of the non-editable label with this text, on the label's
    /// row (inside the label's own superview, level with it), or the `OptionCheckboxControl`
    /// whose own label it is (the checkbox draws its label, and its row's label column is
    /// empty). With `showing` false the label need not show.
    private static func labelled(_ text: String, among views: [NSView], showing: Bool,
                                 accepts: (NSView) -> Bool) throws -> NSView? {
        for view in views {
            if let box = view as? OptionCheckboxControl, accepts(box),
               try DemoDriverControls.label(of: box) == text { return box }
            guard let field = view as? NSTextField, !field.isEditable, field.stringValue == text,
                  !showing || !field.visibleRect.isEmpty, let parent = field.superview
            else { continue }
            let row = field.convert(field.bounds, to: nil)
            let onRow = views.filter { $0 !== field && $0.isDescendant(of: parent) && accepts($0) }
                .map { ($0, $0.convert($0.bounds, to: nil)) }
                .filter {
                    abs($0.1.midY - row.midY) <= max(row.height, $0.1.height) / 2
                        && $0.1.minX >= row.maxX - 1
                }
            if let nearest = onRow.min(by: { $0.1.minX < $1.1.minX }) { return nearest.0 }
        }
        return nil
    }

    /// A `{"slider"}` or a slider's `{"id"}`: its knob now.
    static func knob(_ target: DemoTarget, among views: [NSView], window: NSWindow) throws -> Hit? {
        guard let view = try named(target, among: views, window: window),
              !view.visibleRect.isEmpty
        else { return nil }
        if let slider = view as? InspectorSliderControl {
            guard let point = slider.demoKnob(at: nil) else { return nil }
            return Hit(window: window, point: slider.convert(point, to: nil),
                       detail: "InspectorSliderControl knob \(slider.demoReading())", view: slider)
        }
        guard let slider = view as? NSSlider, slider.isEnabled else { return nil }
        guard let cell = slider.cell as? NSSliderCell else { return center(slider, window) }
        let knob = cell.knobRect(flipped: slider.isFlipped)
        return Hit(window: window, point: slider.convert(NSPoint(x: knob.midX, y: knob.midY), to: nil),
                   detail: "NSSlider knob at \(slider.doubleValue)", view: slider)
    }

    /// A slider's knob now and where its centre sits at `value`, and whether the drag takes
    /// `NSSlider`'s short-drag nudge (DV-18): the inspector's slider maps x to a value directly.
    static func slide(_ target: DemoTarget, to value: Double, in window: NSWindow) throws
        -> (from: Hit, to: Hit, nudges: Bool)? {
        for candidate in searchOrder(window) {
            guard let views = try visibleViews(candidate),
                  let from = try knob(target, among: views, window: candidate)
            else { continue }
            if let slider = from.view as? InspectorSliderControl {
                guard let point = slider.demoKnob(at: value) else { return nil }
                return (from, Hit(window: candidate, point: slider.convert(point, to: nil)), false)
            }
            guard let slider = from.view as? NSSlider, let cell = slider.cell as? NSSliderCell
            else { return nil }
            let knob = cell.knobRect(flipped: slider.isFlipped)
            let bar = cell.barRect(flipped: slider.isFlipped)
            let travel = max(bar.width - knob.width, 1)
            let span = slider.maxValue - slider.minValue
            func fraction(_ v: Double) -> CGFloat {
                span > 0 ? CGFloat(min(max((v - slider.minValue) / span, 0), 1)) : 0
            }
            let x = knob.midX + (fraction(value) - fraction(slider.doubleValue)) * travel
            let to = slider.convert(NSPoint(x: x, y: knob.midY), to: nil)
            return (from, Hit(window: candidate, point: to), true)
        }
        return nil
    }

    /// What a `choose` step picks from: a pop-up button or an `OptionPopupControl`.
    enum PopUp {
        case button(NSPopUpButton)
        case option(OptionPopupControl)

        func index(of item: String) throws -> Int? {
            switch self {
            case .button(let button):
                let index = button.indexOfItem(withTitle: item)
                return index >= 0 ? index : nil
            case .option(let control):
                return try DemoDriverControls.items(of: control).firstIndex(of: item)
            }
        }

        /// Picks the row as its menu does: the button's selection and action, or the control's
        /// own menu handler.
        func choose(_ index: Int) throws {
            switch self {
            case .button(let button):
                button.selectItem(at: index)
                if let action = button.action {
                    NSApp.sendAction(action, to: button.target, from: button)
                }
            case .option(let control):
                try DemoDriverControls.choose(index, in: control)
            }
        }
    }

    /// The pop-up a `choose` target names (the pop-up itself, or a view holding one) and the
    /// point a click on it aims at.
    static func popUp(_ target: DemoTarget, in window: NSWindow) throws -> (hit: Hit, popUp: PopUp)? {
        let found = try control(target, in: window) { view -> PopUp? in
            if let button = view as? NSPopUpButton, button.isEnabled { return .button(button) }
            return (view as? OptionPopupControl).map { .option($0) }
        }
        return found.map { (hit: $0.0, popUp: $0.1) }
    }

    /// The button a `choose` target names when that button pops a menu (spec §11 FV-40): in the
    /// first window of the search order where the target names a view, that view when it is an
    /// `NSButton` and not a pop-up, and the point a click on it aims at. A plain button whose
    /// identifier is not in `DemoDriverExtensions.menuButtons` throws, so the step fails at once
    /// with nothing posted; nil while the button is disabled (the step waits, as for a disabled
    /// pop-up) and for any other view, which the pop-up path then takes.
    static func menuButton(_ target: DemoTarget, in window: NSWindow) throws
        -> (hit: Hit, button: NSButton)? {
        for candidate in searchOrder(window) {
            guard let views = try visibleViews(candidate),
                  let view = try named(target, among: views, window: candidate)
            else { continue }
            guard let button = view as? NSButton, !(button is NSPopUpButton) else { return nil }
            guard DemoDriverExtensions.menuButtons.contains(where: { matches(button, $0) }) else {
                let known = DemoDriverExtensions.menuButtons.sorted().joined(separator: ", ")
                throw DemoDriverError(message: "\(target.label) is \(type(of: button)), not a "
                    + "pop-up or a button that opens a menu (the demo driver knows \(known)).")
            }
            guard button.isEnabled, var hit = center(button, candidate) else { return nil }
            hit.detail += " in \(candidate === window ? "the window" : candidate.title)"
            return (hit, button)
        }
        return nil
    }

    /// The house color swatch a `pick` target names (spec §11 FV-35): in the first window of the
    /// search order where the target names a view, the first `OptionSwatchControl` in it that
    /// shows, and the point a click on it aims at. A view that holds no swatch throws, so the
    /// step fails at once; nil while the target is not on screen.
    static func swatch(_ target: DemoTarget, in window: NSWindow) throws
        -> (hit: Hit, swatch: OptionSwatchControl)? {
        for candidate in searchOrder(window) {
            guard let views = try visibleViews(candidate),
                  let root = try named(target, among: views, window: candidate)
            else { continue }
            for case let swatch as OptionSwatchControl in descendants(root) {
                guard var hit = center(swatch, candidate) else { continue }
                hit.detail += " in \(candidate === window ? "the window" : candidate.title)"
                return (hit, swatch)
            }
            throw DemoDriverError(
                message: "\(target.label) is \(type(of: root)), not a color swatch.")
        }
        return nil
    }

    private static func control<T>(_ target: DemoTarget, in window: NSWindow,
                                   _ found: (NSView) -> T?) throws -> (Hit, T)? {
        for candidate in searchOrder(window) {
            guard let views = try visibleViews(candidate) else { continue }
            guard let root = try named(target, among: views, window: candidate) else { continue }
            for view in descendants(root) {
                if let value = found(view), var hit = center(view, candidate) {
                    hit.detail += " in \(candidate === window ? "the window" : candidate.title)"
                    return (hit, value)
                }
            }
        }
        return nil
    }

    /// Where a `scroll` step's target sits (spec §11 FV-61): a `DemoScrollKind`'s own place,
    /// else a generic kind's view found whether or not it shows (its bounds, moved vertically to
    /// 8 pt under the top), else the view the target names on screen.
    static func scrollPlace(_ target: DemoTarget, among views: [NSView], window: NSWindow) throws
        -> DemoScrollPlace? {
        if case .custom(let kind) = target, let scrolled = kind as? DemoScrollKind {
            return try scrolled.scrollPlace(among: views, in: window)
        }
        if let view = try view(for: target, among: views, showing: false) {
            return .listed(view)
        }
        return try named(target, among: views, window: window).map { .listed($0) }
    }

    /// What a `scroll` step moves (DV-18, FV-61): the clip view of the scroll view holding the
    /// target's place, its origin now and the origin that brings the place's left and top past
    /// its lead (each axis the place moves), or the origin moved by `offset` (x right, y down as
    /// a person sees it), clamped to the scroll view's range; and the point the pointer rests
    /// on: the middle of the scroll view's visible width, a third of the way down.
    static func scroll(to target: DemoTarget, by offset: CGVector?, in window: NSWindow) throws
        -> (clip: NSClipView, from: NSPoint, to: NSPoint, over: Hit)? {
        for candidate in searchOrder(window) {
            guard let views = try visibleViews(candidate),
                  let place = try scrollPlace(target, among: views, window: candidate),
                  let scroll = place.view.enclosingScrollView, let document = scroll.documentView
            else { continue }
            let clip = scroll.contentView
            let rect = document.convert(place.rect, from: place.view)
            let visible = clip.bounds
            var to = visible.origin
            if let offset {
                to.x += offset.dx
                to.y += document.isFlipped ? offset.dy : -offset.dy
            } else {
                if place.x { to.x = rect.minX - place.lead.width }
                if place.y {
                    to.y = document.isFlipped ? rect.minY - place.lead.height
                        : rect.maxY + place.lead.height - visible.height
                }
            }
            let mostX = max(0, document.frame.width - visible.width)
            let mostY = max(0, document.frame.height - visible.height)
            to = NSPoint(x: min(max(to.x, 0), mostX), y: min(max(to.y, 0), mostY))
            let frame = scroll.convert(scroll.bounds, to: nil)
            let over = Hit(window: candidate,
                           point: NSPoint(x: frame.midX, y: frame.maxY - frame.height / 3),
                           detail: "NSScrollView at \(Int(frame.minX)),\(Int(frame.minY)) "
                               + "\(Int(frame.width))x\(Int(frame.height)), scrolling by "
                               + "\(Int(to.x - visible.minX)), \(Int(to.y - visible.minY))")
            return (clip, visible.origin, to, over)
        }
        return nil
    }

    /// Whether the view a hit landed on is on: a `DemoDriverExtensions.states` row's answer
    /// first (a section header, FV-15), else whether the AppKit checkbox there (an `NSButton`
    /// whose cell shows its state) is checked, or nil when it is neither. An
    /// `OptionCheckboxControl`'s state cannot be read (FV-6 (b)), so a `state` step on one fails
    /// at once.
    static func isOn(_ hit: Hit) throws -> Bool? {
        guard let named = hit.view else { return nil }
        for state in DemoDriverExtensions.states {
            if let on = state(named) { return on }
        }
        for view in descendants(named) {
            if view is OptionCheckboxControl {
                throw DemoDriverError(message: "state is not read on an OptionCheckboxControl: "
                    + "click it without state, and set its starting value over MCP before the run.")
            }
            if let button = view as? NSButton,
               let cell = button.cell as? NSButtonCell, !cell.showsStateBy.isEmpty {
                return button.state == .on
            }
        }
        return nil
    }
}
#endif
