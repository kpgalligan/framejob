import AppKit

#if FRAMEJOB_DEV_TOOLS
/// The demo driver's script vocabulary (spec §11 FV-2, §7.9m): what one step of a `demo_run`
/// says. Parsing is `DemoStep+Parse.swift`; `DemoDriverTargets` finds a target on screen and
/// `DemoRun` performs a step. Every step that touches the pointer glides to its target first,
/// so a script names destinations and never pointer paths.
struct DemoDriverError: Error, LocalizedError {
    let message: String
    var errorDescription: String? { message }
}

/// Where a `drag` ends: on a target, or this far in points from where it starts (global
/// points, y down), for a view with no target where the drag should end (DV-19).
enum DemoDragEnd {
    case target(DemoTarget)
    case offset(CGVector)
}

/// How a `panel` step answers (spec §11 FV-9, FV-19, FV-58): the open or save panel in front gets
/// its own Cancel, the next adopted open panel's choice is a file noted ahead (File ▸ Open…, Add
/// Media…, Relink…, Locate… and Add Background ▸ Image…), or the next adopted save panel's answer
/// is a file noted ahead (the export sheet's commit and Save Frame). A plain save and a choose are
/// refused at parse.
enum DemoPanelAnswer: String {
    case cancel, open, save

    /// The key a hand would press for it, for the log and a chip.
    var keys: String { self == .cancel ? "esc" : "return" }
}

/// What a `wait {until}` step waits for: work the run cannot time, so the run goes on the
/// moment it is done (DV-15).
enum DemoCondition {
    /// The target is on screen, as a step would resolve it.
    case target(DemoTarget)
    /// No export and no analysis runs (spec §11 FV-8).
    case idle
    /// A word of `DemoDriverExtensions.conditions` (FV1b's).
    case custom(String)

    /// `"idle"`, a word of `DemoDriverExtensions.conditions`, or a target object.
    static func parse(_ value: Any?, step: Int) throws -> DemoCondition {
        guard let word = value as? String else {
            return .target(try DemoTarget.parse(value, step: step))
        }
        if word == "idle" { return .idle }
        if DemoDriverExtensions.conditions[word] != nil { return .custom(word) }
        let words = ["\"idle\""] + DemoDriverExtensions.conditions.keys.sorted().map { "\"\($0)\"" }
        throw DemoDriverError(
            message: "Step \(step): until is \(words.joined(separator: ", ")) or a target.")
    }

    var label: String {
        switch self {
        case .target(let target): return target.label
        case .idle: return "the end of every export and analysis"
        case .custom(let word): return DemoDriverExtensions.conditions[word]?.label ?? word
        }
    }
}

/// One step of a run. `glide` overrides the pointer's travel time to the step's target and
/// `settle` the pause after the step; both are seconds.
struct DemoStep {
    enum Action {
        /// The pointer glides to the target and stays.
        case move(DemoTarget)
        /// The pointer glides to the target and clicks `count` times. With a `state`, the
        /// target is an AppKit checkbox and the click leaves it in that state: when it already
        /// is, the click is drawn, not posted (DV-19). A house checkbox's state is not read, so
        /// `state` on one fails the run when the step begins (spec §11 FV-6 (b)).
        case click(DemoTarget, count: Int, state: Bool?)
        /// The pointer glides to a slider's knob and drags it to `value` over `seconds`.
        case slide(DemoTarget, value: Double, seconds: Double)
        /// The pointer glides to `from`, presses, drags to `to` over `seconds` with an ease in
        /// and out, and releases.
        case drag(DemoTarget, to: DemoDragEnd, seconds: Double)
        /// The pointer glides to a pop-up and its click is drawn, not posted, and the item with
        /// this title is chosen as the pop-up's menu chooses it (DV-13, DV-19). On a button that
        /// opens a menu (`DemoDriverExtensions.menuButtons`) the click is posted, the menu opens
        /// on screen, and the pointer is drawn to the item and clicks it (FV-40).
        case choose(DemoTarget, item: String)
        /// The pointer glides to a house color swatch and its click is drawn, not posted; the
        /// color is set through the swatch's own press and the shared color panel's action, in
        /// one undo group, and the Colors panel is never shown (spec §11 FV-35). `hex` is the
        /// color as `#rrggbb`, lowercased, for the log.
        case pick(DemoTarget, color: NSColor, hex: String)
        /// The pointer glides over the scroll view holding the target, and the view scrolls
        /// over `seconds` until the target's top (and, on the timeline, its left) sits just
        /// inside the visible edge, or by `by` points (x right, y down) when given (DV-18,
        /// FV-61).
        case scroll(DemoTarget, by: CGVector?, seconds: Double)
        /// One key press.
        case key(DemoKey)
        /// Text typed into the focused field, one key press per character at `rate`
        /// characters a second (DV-16).
        case type([DemoKey], rate: Double)
        /// The menu item at this title path runs, as choosing it does (DV-7, FV-5). With a
        /// `state`, the item is a toggle and the step leaves it so (DV-23).
        case menu([String], state: Bool?)
        /// Nothing happens for `seconds`.
        case wait(Double)
        /// Nothing happens until the condition holds; the run fails after `timeout` seconds.
        case waitUntil(DemoCondition, timeout: Double)
        /// The app's visible window with this title (never the run's window or a sheet) moves
        /// so its top-left corner sits at `at`, fractions of the run's window's content (DV-20).
        case place(String, at: CGPoint)
        /// The open or save panel in front gets its own Cancel after `seconds`, or `file` is
        /// noted as the next adopted open or save panel's answer (spec §11 FV-9, FV-19,
        /// FV-58).
        case panel(DemoPanelAnswer, file: URL?, seconds: Double)
    }

    let action: Action
    let glide: Double?
    let settle: Double
    /// Keys held through a click's or drag's presses (`modifiers: ["opt"]`, DV-19).
    let modifiers: NSEvent.ModifierFlags

    /// The step waits for a condition rather than acting.
    var waitsForCondition: Bool {
        if case .waitUntil = action { return true }
        return false
    }

    /// The step posts no event (a wait, a window placed, a panel answered by its own action), so
    /// it needs no key window in an active app (DV-15, DV-20, FV-60).
    var postsNothing: Bool {
        switch action {
        case .wait, .waitUntil, .place, .panel: return true
        default: return false
        }
    }

    /// How long the step may wait for its target or condition before the run fails.
    var patience: Double {
        switch action {
        case .waitUntil(_, let timeout): return timeout
        // An out-of-process save panel can take a second or two to come up the first time.
        case .panel: return 10
        default: return 3
        }
    }

    var name: String {
        switch action {
        case .move: return "move"
        case .click: return "click"
        case .slide: return "slide"
        case .drag: return "drag"
        case .choose: return "choose"
        case .pick: return "pick"
        case .scroll: return "scroll"
        case .key: return "key"
        case .type: return "type"
        case .menu: return "menu"
        case .wait, .waitUntil: return "wait"
        case .place: return "place"
        case .panel: return "panel"
        }
    }
}
#endif
