import AppKit

/// A borderless NSTextField gives no focus callback; this one reports
/// becoming first responder so its owner can swap the formatted rest
/// display ("24 px") for the bare editable number.
private final class FocusReportingTextField: NSTextField {
    var onFocus: (() -> Void)?

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("FocusReportingTextField does not support NSCoder")
    }

    override func becomeFirstResponder() -> Bool {
        let accepted = super.becomeFirstResponder()
        if accepted { onFocus?() }
        return accepted
    }
}

/// Numeric option field: a bordered container around an embedded borderless
/// mono field. At rest it shows the formatted value plus unit; while editing
/// it shows the bare number. Enter and end-editing commit (clamped to the
/// descriptor's range), Escape reverts. A non-empty `quick` list appends a
/// chevron zone on the right that pops a menu of those preset values.
final class OptionFieldControl: NSView, NSTextFieldDelegate, OptionControl {
    private let fixedWidth: CGFloat
    private let unit: String
    private let decimals: Int
    private let lower: Double
    private let upper: Double
    private let quick: [Double]
    private let read: () -> Double
    private let write: (Double) -> Void
    private let enabled: () -> Bool
    /// Whether the clips this field writes disagree about its value, so that
    /// giving them all the one shown is an edit (spec §11 #730).
    private let mixed: () -> Bool
    private let onEdit: () -> Void
    private let field = FocusReportingTextField(frame: .zero)
    private var isActive = true
    /// True while an Enter/Escape hand-off is resigning first responder, so
    /// the resulting end-editing notification doesn't commit a second time.
    private var finishing = false
    /// The text focus put in the field, while it is being edited; nil at rest.
    private var focusText: String?
    /// Whether the row was mixed when a key or a paste last changed the text:
    /// read then and not at the end, so clips selected or changed while the
    /// field is still focused are not written a value nobody gave them.
    private var typedOverMixed = false

    /// Width the quick-pick chevron zone adds beyond the text width.
    private static let quickZoneWidth: CGFloat = 15

    init(
        width: CGFloat, unit: String, decimals: Int, min: Double, max: Double,
        quick: [Double] = [],
        read: @escaping () -> Double, write: @escaping (Double) -> Void,
        enabled: @escaping () -> Bool, mixed: @escaping () -> Bool = { false },
        onEdit: @escaping () -> Void
    ) {
        self.fixedWidth = width
        self.unit = unit
        self.decimals = decimals
        self.lower = min
        self.upper = max
        self.quick = quick
        self.read = read
        self.write = write
        self.enabled = enabled
        self.mixed = mixed
        self.onEdit = onEdit
        super.init(frame: .zero)
        wantsLayer = true
        field.isBezeled = false
        field.isBordered = false
        field.drawsBackground = false
        field.focusRingType = .none
        field.font = DS.mono(11)
        field.textColor = DS.textStrong
        field.usesSingleLineMode = true
        field.lineBreakMode = .byClipping
        field.delegate = self
        field.onFocus = { [weak self] in self?.beginBareEditing() }
        addSubview(field)
        refresh()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("OptionFieldControl does not support NSCoder")
    }

    override var isFlipped: Bool { true }

    private var quickZone: CGFloat {
        quick.isEmpty ? 0 : Self.quickZoneWidth
    }

    override var intrinsicContentSize: NSSize {
        NSSize(width: fixedWidth + quickZone, height: DS.controlHeight)
    }

    override func layout() {
        super.layout()
        let height = ceil(DS.mono(11).boundingRectForFont.height)
        field.frame = NSRect(
            x: 7, y: floor((bounds.height - height) / 2),
            width: max(0, bounds.width - 14 - quickZone), height: height)
    }

    override func draw(_ dirtyRect: NSRect) {
        let path = NSBezierPath(
            roundedRect: bounds.insetBy(dx: 0.5, dy: 0.5),
            xRadius: DS.controlRadius, yRadius: DS.controlRadius)
        NSColor.controlBackgroundColor.setFill()
        path.fill()
        DS.border.setStroke()
        path.stroke()

        guard !quick.isEmpty else { return }
        if let icon = NSImage(
            systemSymbolName: "chevron.down", accessibilityDescription: "Quick values")?
            .withSymbolConfiguration(NSImage.SymbolConfiguration(pointSize: 8, weight: .semibold))
        {
            let tinted = icon.tinted(with: DS.textMuted)
            let size = tinted.size
            tinted.draw(
                in: NSRect(
                    x: bounds.width - 5 - size.width, y: (bounds.height - size.height) / 2,
                    width: size.width, height: size.height))
        } else {
            let attributes: [NSAttributedString.Key: Any] = [
                .font: DS.sans(9), .foregroundColor: DS.textMuted,
            ]
            let size = "▾".size(withAttributes: attributes)
            "▾".draw(
                at: NSPoint(
                    x: bounds.width - 5 - size.width, y: (bounds.height - size.height) / 2),
                withAttributes: attributes)
        }
    }

    override func mouseDown(with event: NSEvent) {
        // The 7pt margins around the embedded field still read as the
        // control; a click anywhere on it starts editing — except the
        // quick-pick chevron zone, which pops the preset menu.
        guard isActive else { return }
        let point = convert(event.locationInWindow, from: nil)
        if !quick.isEmpty, point.x >= bounds.width - Self.quickZoneWidth {
            showQuickMenu()
            return
        }
        window?.makeFirstResponder(field)
    }

    /// The chevron's preset menu: each value formatted exactly as the field
    /// shows it at rest, checkmarked on the current value.
    private func showQuickMenu() {
        if field.currentEditor() != nil { finishEditing(commit: true) }
        let menu = NSMenu()
        let current = read()
        for (index, value) in quick.enumerated() {
            let item = NSMenuItem(
                title: String(format: "%.\(decimals)f", value) + unit,
                action: #selector(quickPicked(_:)), keyEquivalent: "")
            item.target = self
            item.tag = index
            item.state = abs(value - current) < 0.0001 ? .on : .off
            menu.addItem(item)
        }
        menu.minimumWidth = bounds.width
        menu.popUp(positioning: nil, at: NSPoint(x: 0, y: bounds.height + 2), in: self)
    }

    @objc private func quickPicked(_ sender: NSMenuItem) {
        guard quick.indices.contains(sender.tag) else { return }
        let value = Swift.min(upper, Swift.max(lower, quick[sender.tag]))
        // Same unchanged-value guard as typed commits: setters that do real
        // work (the selection-morphology fields) must not re-fire on a
        // pick of the value already showing, unless other clips lack it.
        guard abs(value - read()) > 0.0001 || mixed() else { return }
        write(value)
        onEdit()
        field.stringValue = restText()
    }

    func refresh() {
        isActive = enabled()
        alphaValue = isActive ? 1 : 0.42
        field.isEditable = isActive
        field.isSelectable = isActive
        guard field.currentEditor() == nil else { return }
        field.stringValue = restText()
    }

    // MARK: Editing

    private func restText() -> String {
        bareText() + unit
    }

    private func bareText() -> String {
        String(format: "%.\(decimals)f", read())
    }

    private func beginBareEditing() {
        let text = bareText()
        focusText = text
        typedOverMixed = false
        field.stringValue = text
        if let editor = field.currentEditor() as? NSTextView {
            editor.drawsBackground = false
        }
        field.currentEditor()?.selectAll(nil)
    }

    private func parsedValue(_ text: String) -> Double? {
        var trimmed = text.trimmingCharacters(in: .whitespaces)
        let bareUnit = unit.trimmingCharacters(in: .whitespaces)
        if !bareUnit.isEmpty, trimmed.hasSuffix(bareUnit) {
            trimmed = String(trimmed.dropLast(bareUnit.count))
                .trimmingCharacters(in: .whitespaces)
        }
        return Double(trimmed)
    }

    /// Writes what was TYPED. The text focus put here is the value rounded to
    /// `decimals`, so writing it back would round a value nobody touched, and
    /// undo a change made while the field had the focus (spec §11 #746). On a
    /// mixed row the value shown, typed, is written to every clip, and as the
    /// exact value rather than its rounded text (#730).
    private func commitCurrentText() {
        let untouched = field.stringValue == focusText
        let restates = typedOverMixed && mixed()
        focusText = nil
        typedOverMixed = false
        guard !untouched || restates, let value = parsedValue(field.stringValue) else { return }
        if restates, value == Double(bareText()) {
            write(read())
            onEdit()
            return
        }
        let clamped = Swift.min(upper, Swift.max(lower, value))
        // An unchanged value is not an edit: some setters do real work on
        // write (the selection-morphology fields apply their op), so merely
        // focusing a field and tabbing away must not fire them.
        guard abs(clamped - read()) > 0.0001 || restates else { return }
        write(clamped)
        onEdit()
    }

    private func finishEditing(commit: Bool) {
        finishing = true
        if commit {
            commitCurrentText()
        } else {
            focusText = nil
            typedOverMixed = false
        }
        window?.makeFirstResponder(window?.contentView)  // #60
        finishing = false
        field.stringValue = restText()
    }

    func controlTextDidChange(_ obj: Notification) { typedOverMixed = mixed() }

    func control(
        _ control: NSControl, textView: NSTextView, doCommandBy commandSelector: Selector
    ) -> Bool {
        if commandSelector == #selector(NSResponder.insertNewline(_:)) {
            finishEditing(commit: true)
            return true
        }
        if commandSelector == #selector(NSResponder.cancelOperation(_:)) {
            finishEditing(commit: false)
            return true
        }
        return false
    }

    func controlTextDidEndEditing(_ obj: Notification) {
        // Click-away and Tab land here directly; Enter/Escape came through
        // finishEditing and already handled the commit.
        guard !finishing else { return }
        commitCurrentText()
        field.stringValue = restText()
    }
}
