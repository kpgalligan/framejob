import AppKit

/// The rate controls the Speed and Speed Ramp sheets share: the field, the
/// presets pull-down, the row they sit on and the range footnote (#359).
/// The rates themselves are `SpeedSheetController`'s statics — `rateRange`,
/// `presets` and `title(for:)` — which both sheets and the probes read.
enum SpeedRateControls {
    /// The rate field, holding §6's clamp, so a rate outside it goes to the
    /// nearest end in the field and not silently in the core.
    static func styleRateField(
        _ field: SheetNumberField, initial: Double, delegate: NSTextFieldDelegate
    ) {
        field.configure(
            range: SpeedSheetController.rateRange, decimals: 3, value: initial,
            units: ["×", "x"], width: 80,
            delegate: delegate)
    }

    /// The presets pull-down. A pull-down's first item is its title and is
    /// never chosen, so it carries no rate; every other item carries its
    /// rate as an `NSNumber`.
    static func fillPresets(_ popup: NSPopUpButton, target: AnyObject, action: Selector) {
        popup.menu?.addItem(item("Presets", nil))
        for preset in SpeedSheetController.presets {
            popup.menu?.addItem(
                item(SpeedSheetController.title(for: preset), NSNumber(value: preset)))
        }
        popup.font = DS.sans(13)
        popup.target = target
        popup.action = action
        popup.widthAnchor.constraint(equalToConstant: 96).isActive = true
    }

    /// The rate the chosen preset carries; nil for the pull-down's face.
    static func preset(of popup: NSPopUpButton) -> Double? {
        (popup.selectedItem?.representedObject as? NSNumber)?.doubleValue
    }

    /// The field, its "×" and the presets, on one grid row.
    static func rateRow(field: NSTextField, presets: NSPopUpButton) -> NSStackView {
        sheetRow([field, sheetUnitLabel("×"), presets])
    }

    /// The rate range, "×min – ×max": the button row's footnote.
    static func rangeFootnote() -> NSTextField {
        let range = SpeedSheetController.rateRange
        return sheetFootnote(String(format: "×%g – ×%g", range.lowerBound, range.upperBound))
    }

    private static func item(_ title: String, _ value: Any?) -> NSMenuItem {
        let item = NSMenuItem(title: title, action: nil, keyEquivalent: "")
        item.representedObject = value
        return item
    }
}
