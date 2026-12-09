import AppKit

#if FRAMEJOB_DEV_TOOLS
/// A target kind the core does not parse itself (spec §11 FV-11): the editor's own targets,
/// FV1b's. `resolve` is handed one window's visible views, in view order, and answers the point
/// a step aims at in that window, or nil while it is not on screen. A `Hit`'s `detail` begins
/// with the class name of what was hit.
protocol DemoTargetKind {
    var label: String { get }
    func resolve(among views: [NSView], in window: NSWindow) -> DemoDriverTargets.Hit?
}

/// The demo driver's seam for the editor's own targets (spec §11 FV-11): FV1b adds rows to
/// these three tables and edits nothing else in the core. All three are empty in FV1a.
enum DemoDriverExtensions {
    /// A target key → whether it takes `"at": [x, y]` beside it, and its parse (the key's
    /// value, the `at` fraction when given, the step's index).
    static let targetKinds: [String: (takesAt: Bool,
        parse: (_ raw: Any, _ at: CGPoint?, _ step: Int) throws -> any DemoTargetKind)] = [:]

    /// A `wait {until}` word → its label and whether it holds in the run's window: what it hit,
    /// or nil while it does not.
    static let conditions: [String: (label: String, holds: (_ window: NSWindow) -> String?)] =
        [:]

    /// More panels the run searches after the floating ones and accepts as key (FV-7): each
    /// answers whether `candidate` is one for the run's window `of`.
    static let panels: [(_ candidate: NSWindow, _ of: NSWindow) -> Bool] = []
}
#endif
