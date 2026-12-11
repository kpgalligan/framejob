import AppKit
import CoreMedia

#if FRAMEJOB_DEV_TOOLS
/// Scripted UI driving for feature-video takes (spec §11 FV-1…FV-12, §7.9m; ported from
/// Doctored's demo driver, its ADR's DV-1…DV-25). A run (`DemoRun`) walks its steps in real
/// time and posts ordinary mouse and key events to this process's own event queue
/// (`NSApp.postEvent`), so AppKit dispatches them as it dispatches hardware events: buttons and
/// sliders track them, menu key equivalents resolve, undo steps are the UI's own. The real
/// pointer never moves and no Accessibility grant is involved. Each pointer position, press,
/// release, key and menu choice is logged with its host time and global point: the record a
/// video build turns into the cursor file Frame Job draws the pointer from.
///
/// Coordinates in the log and in `describe` are CoreGraphics global points: origin at the
/// primary display's top-left, y down, the space a Frame Job cursor file uses. Times are
/// `CMClockGetHostTimeClock` seconds, the clock that file's anchor is read on.
///
/// **The switch** (FV-1): the three tools refuse unless the launch passed
/// `-RCDevDemoDriver YES`, read from the ARGUMENT domain only, so a persisted default never
/// opens it.
enum DemoDriver {
    static let enableKey = "RCDevDemoDriver"
    static let isEnabled: Bool = enabledByLaunch()
    static let disabledMessage =
        "The demo driver is off for this launch. Launch with -RCDevDemoDriver YES to enable it."

    /// The argument domain's `-RCDevDemoDriver`, as `GraphicLinkController.launchPolicy` reads
    /// its own switch: a persisted default must never open it.
    private static func enabledByLaunch() -> Bool {
        let arguments = UserDefaults.standard.volatileDomain(forName: UserDefaults.argumentDomain)
        let value = arguments[enableKey]
        return (value as? String).map { ["yes", "true", "1"].contains($0.lowercased()) }
            ?? (value as? NSNumber)?.boolValue ?? false
    }

    static func hostNow() -> Double { CMClockGetTime(CMClockGetHostTimeClock()).seconds }

    // MARK: - Coordinates

    /// AppKit screen point (primary display's bottom-left origin, y up) → global point.
    static func globalPoint(_ point: NSPoint) -> CGPoint {
        CGPoint(x: point.x, y: primaryHeight - point.y)
    }

    static func screenPoint(_ global: CGPoint) -> NSPoint {
        NSPoint(x: global.x, y: primaryHeight - global.y)
    }

    /// `[x, y, width, height]` of an AppKit screen rect, in global points.
    static func globalRect(_ rect: NSRect) -> [Double] {
        [rect.minX, primaryHeight - rect.maxY, rect.width, rect.height].map { Double($0) }
    }

    /// `NSScreen.screens` puts the primary display, the one at the origin, first.
    private static var primaryHeight: CGFloat { NSScreen.screens.first?.frame.height ?? 0 }

    // MARK: - The prepared window

    /// The window the last `demo_prepare` sized: the one a take records, and the only one a run
    /// re-activates (FV-4).
    private static weak var preparedWindow: NSWindow?

    static func isPrepared(_ window: NSWindow) -> Bool { preparedWindow === window }

    /// Sizes the window's content to `contentSize`, centres it on the first Retina screen it
    /// fits (any screen it fits otherwise), re-applies the stored pane sizes, which the resize
    /// rescaled (FV-63), brings it to the front and activates the app: a take records an ACTIVE
    /// window, since AppKit draws an inactive one differently and a key press needs a key
    /// window (DV-5). Frame Job has no background launch mode to refuse. Answers `describe` and
    /// `panes`, the timeline's height and the inspector's width (0 while hidden) in points.
    static func prepare(_ window: NSWindow, contentSize: NSSize) throws -> [String: Any] {
        let size = window.frameRect(forContentRect: NSRect(origin: .zero, size: contentSize)).size
        let fitting = NSScreen.screens.filter {
            $0.visibleFrame.width >= size.width && $0.visibleFrame.height >= size.height
        }
        guard let screen = fitting.first(where: { $0.backingScaleFactor >= 2 }) ?? fitting.first
        else {
            throw DemoDriverError(
                message: "No screen fits a \(Int(size.width))×\(Int(size.height)) pt window.")
        }
        let visible = screen.visibleFrame
        let frame = NSRect(
            origin: NSPoint(x: (visible.midX - size.width / 2).rounded(),
                            y: (visible.midY - size.height / 2).rounded()),
            size: size)
        window.setFrame(frame, display: true)
        window.contentView?.layoutSubtreeIfNeeded()
        let editor = window.contentViewController as? EditorViewController
        editor?.applyStoredPanes()
        window.contentView?.layoutSubtreeIfNeeded()
        preparedWindow = window
        bringForward(window)
        var answer = describe(window)
        if let editor {
            let inspector = editor.inspectorContainer
            answer["panes"] = [
                "timeline": Double(editor.timelineContainer.frame.height),
                "inspector": inspector.isHidden ? 0 : Double(inspector.frame.width),
            ]
        }
        return answer
    }

    /// The one place the activation call is written (FV-4): `demo_prepare` and a run's single
    /// re-activation both come here. The call was chosen by measurement (row F1 of
    /// `tools/proof/demo_driver_proof.py`; the FV1a record names it and the seconds measured).
    static func bringForward(_ window: NSWindow) {
        window.makeKeyAndOrderFront(nil)
        guard !NSApp.isActive else { return }
        // The activation lands later, and AppKit may then hand key to another window of the
        // app (measured at FV1a: active, the prepared window not key), so the window is made
        // key again once, when the app becomes active.
        if let pending = activationObserver { NotificationCenter.default.removeObserver(pending) }
        activationObserver = NotificationCenter.default.addObserver(
            forName: NSApplication.didBecomeActiveNotification, object: NSApp, queue: .main
        ) { [weak window] _ in
            if let pending = activationObserver {
                NotificationCenter.default.removeObserver(pending)
            }
            activationObserver = nil
            window?.makeKeyAndOrderFront(nil)
        }
        NSApp.activate(ignoringOtherApps: true)
    }

    /// `bringForward`'s one-shot observer of the activation, while one is pending.
    private static var activationObserver: NSObjectProtocol?

    /// Centres a modal window over the prepared window's content (DV-18, DV-21): the take
    /// crops its recording to that content, and an alert or a card is a window of its own.
    /// Nothing happens before `demo_prepare`, so a modal opens where it always does otherwise.
    static func placeModal(_ card: NSWindow) {
        guard let recorded = preparedWindow, recorded.isVisible, recorded !== card else { return }
        let content = recorded.contentRect(forFrameRect: recorded.frame)
        let size = card.frame.size
        card.setFrameOrigin(NSPoint(x: (content.midX - size.width / 2).rounded(),
                                    y: (content.midY - size.height / 2).rounded()))
    }

    /// The window as a take needs it: its number (the CGWindowID a recorder names), frame and
    /// content rect, its screen, and whether the app is active and the window key.
    static func describe(_ window: NSWindow) -> [String: Any] {
        var result: [String: Any] = [
            "window_number": window.windowNumber,
            "frame": globalRect(window.frame),
            "content": globalRect(window.contentRect(forFrameRect: window.frame)),
            "active": NSApp.isActive, "key": window.isKeyWindow, "host_now": hostNow(),
        ]
        if let screen = window.screen {
            let number = screen.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")]
            result["screen"] = [
                "frame": globalRect(screen.frame), "scale": Double(screen.backingScaleFactor),
                "display_id": (number as? NSNumber)?.intValue ?? 0,
            ] as [String: Any]
        }
        return result
    }

    // MARK: - An open panel answered ahead (FV-9, FV-58)

    /// The file a run's `panel {answer: open, file, ahead: true}` noted as the next open panel's
    /// answer. Five sites take it once and show no system open panel, whose sidebar shows the
    /// person's own folders (DV-23): File ▸ Open… (`ProjectDocumentController.beginOpenPanel`),
    /// Add Media… (`EditorViewController.addMediaFiles`), a media row's Relink…
    /// (`MediaPaneCommands.relink`), the Missing media sheet's Locate…
    /// (`RelinkSheetController.locate`) and Add Background ▸ Image…
    /// (`EditorViewController.addImageBackground(_:)`).
    private static var openAhead: URL?

    static func noteOpenAhead(_ file: URL) { openAhead = file }

    /// The file noted ahead, removed as it is read; nil when none is, or the driver is off.
    static func takeOpenAhead() -> URL? {
        guard isEnabled else { return nil }
        defer { openAhead = nil }
        return openAhead
    }

    // MARK: - A save panel answered ahead (FV-19)

    /// The file a run's `panel {answer: save, file, ahead: true}` noted as the next adopted save
    /// panel's answer: the export sheet's commit or Save Frame takes it once and shows no system
    /// save panel.
    private static var saveAhead: URL?

    static func noteSaveAhead(_ file: URL) { saveAhead = file }

    /// The file noted ahead, removed as it is read; nil when none is, or the driver is off.
    static func takeSaveAhead() -> URL? {
        guard isEnabled else { return nil }
        defer { saveAhead = nil }
        return saveAhead
    }

    /// Both notes cleared: a run that ends never leaves an answer for a panel it did not reach.
    static func clearAhead() {
        openAhead = nil
        saveAhead = nil
    }
}
#endif
