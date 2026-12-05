import AppKit

/// The recorder panel's "When it lands:" boxes (road map "creator-jobs" CU10, spec §11
/// CU-102 (a)): Zoom in on clicks, Show shortcuts and Speed up typing, each running its command
/// on the landed screen clips as its own undo step after the landing (`RecordingPolish`).
/// `RecorderPanelController.swift`'s thirteenth file, NEW rather than cut: the base file,
/// `+Rows`, `+Choices` and `+VoiceOver` learn it by a line each.
///
/// **The rows** sit under the Record shortcuts note and before Rate. Zoom in on clicks is live
/// only while idle with a screen source (a display, the Window row); Show shortcuts and Speed up
/// typing only then AND with Record shortcuts ticked, because without it the cursor file holds
/// no shortcut and no typing. Greyed, each keeps its value. **The keys** are the panel's
/// fourteenth to sixteenth, written on change and restored on show; an absent key reads on, on
/// and off (the owner, 2026-11-01), tested by `object(forKey:) == nil` because
/// `bool(forKey:)` of an absent key is false.
///
/// **The Zoom pop-up** (spec §11 CU-140) sits beside Zoom in on clicks in its grid row: how far
/// the landed recording's Auto Zoom zooms, 125%…400%, each item's value read from `selectedItem`.
/// Live only while the box is live AND ticked; greyed, it keeps its value. Its key, the panel's
/// nineteenth, is written ONLY when the pop-up changes (never by `persistPolish`), and an absent
/// or stale value reads 200%. It is not the Auto Zoom sheet's own Zoom key.
final class RecorderPolishBoxes {
    let autoZoom = NSButton(checkboxWithTitle: "Zoom in on clicks", target: nil, action: nil)
    let shortcutOverlays = NSButton(checkboxWithTitle: "Show shortcuts", target: nil, action: nil)
    let speedUpTyping = NSButton(checkboxWithTitle: "Speed up typing", target: nil, action: nil)
    /// Zoom in on clicks' amount (CU-140 (a)); not one of `all`.
    let autoZoomLevel = NSPopUpButton(frame: .zero, pullsDown: false)
    /// The pop-up's levels, Auto Zoom's `zoom` (1.25–4).
    static let autoZoomLevels: [Double] = [1.25, 1.5, 1.75, 2, 2.5, 3, 4]

    /// The three, in the grid's order (and `RecordingPolish.Command.allCases`').
    var all: [NSButton] { [autoZoom, shortcutOverlays, speedUpTyping] }

    /// The selected level; Auto Zoom's default when none is selected.
    var autoZoomZoom: Double {
        (autoZoomLevel.selectedItem?.representedObject as? NSNumber)?.doubleValue
            ?? AutoZoomSettings().zoom
    }

    init() {
        autoZoom.toolTip = RecordingPolish.tooltip(.autoZoom)
        shortcutOverlays.toolTip = RecordingPolish.tooltip(.shortcutOverlays)
        speedUpTyping.toolTip = RecordingPolish.tooltip(.speedUpTyping)
        autoZoomLevel.font = DS.sans(13)
        autoZoomLevel.toolTip =
            "How far Zoom in on clicks zooms in, as Auto Zoom's Zoom: at 200% the zoomed region "
            + "is half the picture's width."
        autoZoomLevel.setAccessibilityLabel("Zoom in on clicks amount")
        for level in Self.autoZoomLevels {
            let item = NSMenuItem(
                title: "\(Int((level * 100).rounded()))%", action: nil, keyEquivalent: "")
            item.representedObject = NSNumber(value: level)
            autoZoomLevel.menu?.addItem(item)
        }
        selectAutoZoom(AutoZoomSettings().zoom)
    }

    /// The row whose value is exactly `zoom`, else the 200% row.
    func selectAutoZoom(_ zoom: Double) {
        let items = autoZoomLevel.itemArray
        let value = { (item: NSMenuItem) in (item.representedObject as? NSNumber)?.doubleValue }
        let item =
            items.first { value($0) == zoom }
            ?? items.first { value($0) == AutoZoomSettings().zoom }
        autoZoomLevel.select(item)
    }
}

extension RecorderPanelController {
    /// Zoom in on clicks (spec §11 CU-102 (a)); an absent key reads as on.
    static let autoZoomKey = "FrameJobRecordingAutoZoom"
    /// Show shortcuts; an absent key reads as on.
    static let shortcutOverlaysKey = "FrameJobRecordingShortcutOverlays"
    /// Speed up typing; an absent key reads as off.
    static let speedUpTypingKey = "FrameJobRecordingSpeedUpTyping"
    /// Zoom in on clicks' amount (CU-140 (c)), a Double; absent or stale reads 2.
    static let autoZoomZoomKey = "FrameJobRecordingAutoZoomZoom"

    /// The grid's rows: "When it lands:" beside Zoom in on clicks and its Zoom pop-up, then the
    /// other two under it.
    func polishRows() -> [[NSView]] {
        polishBoxes.autoZoomLevel.target = self
        polishBoxes.autoZoomLevel.action = #selector(autoZoomLevelChanged(_:))
        return [
            [
                fieldLabel("When it lands:"),
                sheetRow([polishBoxes.autoZoom, polishBoxes.autoZoomLevel]),
            ],
            [NSGridCell.emptyContentView, polishBoxes.shortcutOverlays],
            [NSGridCell.emptyContentView, polishBoxes.speedUpTyping],
        ]
    }

    /// The boxes into the choice: Auto Zoom with a screen source, the other two only with
    /// Record shortcuts (`choice.keys`, which `currentChoice` sets for a screen source alone).
    func applyPolish(to choice: inout RecordingChoice) {
        choice.autoZoom = polishBoxes.autoZoom.state == .on && screenSourceSelected
        choice.autoZoomZoom = polishBoxes.autoZoomZoom
        choice.shortcutOverlays =
            polishBoxes.shortcutOverlays.state == .on && choice.keys == .shortcuts
        choice.speedUpTyping = polishBoxes.speedUpTyping.state == .on && choice.keys == .shortcuts
    }

    /// Every box's state, written on each change; never the Zoom pop-up's (CU-140 (c)).
    func persistPolish(_ defaults: UserDefaults) {
        defaults.set(polishBoxes.autoZoom.state == .on, forKey: Self.autoZoomKey)
        defaults.set(polishBoxes.shortcutOverlays.state == .on, forKey: Self.shortcutOverlaysKey)
        defaults.set(polishBoxes.speedUpTyping.state == .on, forKey: Self.speedUpTypingKey)
    }

    /// The stored states; an absent key reads on, on and off (the owner's defaults).
    func restorePolish(_ defaults: UserDefaults) {
        func stored(_ key: String, absent: Bool) -> NSControl.StateValue {
            let on = defaults.object(forKey: key) == nil ? absent : defaults.bool(forKey: key)
            return on ? .on : .off
        }
        polishBoxes.autoZoom.state = stored(Self.autoZoomKey, absent: true)
        polishBoxes.shortcutOverlays.state = stored(Self.shortcutOverlaysKey, absent: true)
        polishBoxes.speedUpTyping.state = stored(Self.speedUpTypingKey, absent: false)
        // CU-140 (c): absent, non-finite or not a level reads 2 (`selectAutoZoom`'s fallback).
        let zoom = defaults.object(forKey: Self.autoZoomZoomKey) as? NSNumber
        polishBoxes.selectAutoZoom(zoom?.doubleValue ?? AutoZoomSettings().zoom)
    }

    /// The Zoom pop-up changed: its key alone, then the panel's usual change.
    @objc func autoZoomLevelChanged(_ sender: Any?) {
        UserDefaults.standard.set(polishBoxes.autoZoomZoom, forKey: Self.autoZoomZoomKey)
        controlChanged(sender)
    }

    /// Live only while idle with a screen source; the last two also need Record shortcuts, and
    /// the Zoom pop-up its box ticked. `syncControlsEnabled()`'s last statement, after the
    /// camera's locks.
    func syncPolishControls() {
        let screen = phase == .idle && screenSourceSelected
        polishBoxes.autoZoom.isEnabled = screen
        polishBoxes.autoZoomLevel.isEnabled = screen && polishBoxes.autoZoom.state == .on
        let keys = screen && recordShortcutsCheckbox.state == .on
        polishBoxes.shortcutOverlays.isEnabled = keys
        polishBoxes.speedUpTyping.isEnabled = keys
    }
}
