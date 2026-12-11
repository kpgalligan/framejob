import AppKit

#if FRAMEJOB_DEV_TOOLS
/// A target kind the core does not parse itself (spec §11 FV-11, FV-13): the editor's own
/// targets. `resolve` is handed one window's visible views, in view order, and answers the point
/// a step aims at in that window, or nil while it is not on screen (the step retries for 3 s); a
/// throw is a failed check or an ambiguity, and the step fails at once with its sentence. A
/// `Hit`'s `detail` begins with the class name of what was hit.
protocol DemoTargetKind {
    var label: String { get }
    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit?
}

/// A kind whose drag is an AppKit dragging session, which follows the real pointer and would
/// drop wherever that is (spec §11 FV-17): a run never posts it. `landing` answers what the
/// press does and how the drop lands at `end`, or nil when `end` is nowhere it lands; it throws
/// for a drag no hand can make.
protocol DemoDrawnDrag: DemoTargetKind {
    func landing(from start: DemoDriverTargets.Hit, at end: DemoDriverTargets.Hit,
                 flags: NSEvent.ModifierFlags) throws
        -> (press: () -> Void, land: () -> Bool)?
}

/// The demo driver's seam for the editor's own targets (spec §11 FV-11, FV-13): FV1b's rows,
/// each kind's code in a `DemoTargets+<Area>.swift` file.
enum DemoDriverExtensions {
    typealias Parse = (_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind

    /// A target key → the sibling keys it reads beside it, and its parse (the key's value, the
    /// siblings given, the step's index).
    static let targetKinds: [String: (siblings: Set<String>, parse: Parse)] = [
        "clip": (["track", "nth", "at"], DemoClipTarget.parse),
        "edge": ([], DemoEdgeTarget.parse),
        "timeline": ([], DemoTimelineTarget.parse),
        "ruler": ([], DemoRulerTarget.parse),
        "playhead": ([], DemoPlayheadTarget.parse),
        "action": ([], DemoActionTarget.parse),
        "inspector": ([], DemoInspectorTarget.parse),
        "section": ([], DemoSectionTarget.parse),
        "viewer": ([], DemoViewerTarget.parse),
        "handle": ([], DemoHandleTarget.parse),
        "media": (["nth"], DemoMediaTarget.parse),
        "word": (["nth"], DemoWordTarget.parse),
        "wheel": (["at"], DemoWheelTarget.parse),
        "strip": (["at"], DemoStripTarget.parse),
        "curve": ([], DemoCurveTarget.parse),
        "marker": (["field"], DemoMarkerTarget.parse),
        "header": ([], DemoHeaderTarget.parse),
        "channel": ([], DemoChannelTarget.parse),
        "look": ([], DemoLookTarget.parse),
    ]

    /// A `wait {until}` word → its label and whether it holds in the run's window: what it hit,
    /// or nil while it does not.
    static let conditions: [String: (label: String, holds: (_ window: NSWindow) -> String?)] = [
        "no-sheet": ("no sheet on the window and no modal window", { window in
            window.attachedSheet == nil && NSApp.modalWindow == nil
                ? "no sheet on the window and no modal window" : nil
        }),
    ]

    /// More panels the run searches after the floating ones and accepts as key (FV-7, FV-19):
    /// each answers whether `candidate` is one for the run's window `of`.
    static let panels: [(_ candidate: NSWindow, _ of: NSWindow) -> Bool] = [
        { candidate, _ in candidate.windowController is ExportQueueWindowController },
        { candidate, _ in candidate.windowController is SettingsWindowController },
    ]

    /// The identifiers of the buttons whose click pops a menu: a `choose` on one picks from that
    /// menu, and on any other plain button fails at once (spec §11 FV-40).
    static let menuButtons: Set<String> = ["timelinebar.addshape"]

    /// Whether the view a hit landed on is on, asked before the AppKit checkbox walk; nil when
    /// a row does not know the view (FV-13, FV-15).
    static let states: [(_ view: NSView) -> Bool?] = [
        { ($0 as? InspectorSectionHeader)?.isExpanded },
    ]
}
#endif
