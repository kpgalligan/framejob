import AppKit

#if FRAMEJOB_DEV_TOOLS
/// A `demo_run`'s steps read from their JSON (spec §7.9m). Every refusal names the step's index
/// and what it wanted; a key an action does not read is refused by name (DV-19).
extension DemoStep {
    static func parse(_ value: Any?) throws -> [DemoStep] {
        guard let list = value as? [Any], !list.isEmpty else {
            throw DemoDriverError(message: "steps is a non-empty array of step objects.")
        }
        guard list.count <= 500 else {
            throw DemoDriverError(message: "A run takes at most 500 steps.")
        }
        return try list.enumerated().map { try parse($0.element, step: $0.offset) }
    }

    /// The keys each action reads besides `action`, `glide` and `settle`. Any other key is
    /// refused: Doctored's unread `modifiers` once landed a click without Option (DV-19).
    private static let keys: [String: Set<String>] = [
        "move": ["target"], "click": ["target", "count", "state", "modifiers"],
        "slide": ["target", "value", "seconds"],
        "drag": ["from", "to", "by", "seconds", "modifiers"], "choose": ["target", "item"],
        "pick": ["target", "color"],
        "scroll": ["target", "by", "seconds"], "key": ["keys"],
        "type": ["text", "rate"], "menu": ["path", "state"],
        "wait": ["seconds", "until", "timeout"], "place": ["window", "at"],
        "panel": ["answer", "file", "seconds", "ahead"],
    ]

    private static let mouseModifiers: [String: NSEvent.ModifierFlags] = [
        "cmd": .command, "shift": .shift, "opt": .option, "ctrl": .control,
    ]

    /// The target kinds an action that acts on a control takes. A `DemoSectionScope` is read by
    /// its inner target; another custom kind names its control through its `Hit.view` (FV-13).
    private static func refuseTarget(_ target: DemoTarget, step: Int, action: String,
                                     kinds: String, allowed: (DemoTarget) -> Bool) throws {
        var inner = target
        if case .custom(let kind) = target {
            guard let scope = kind as? DemoSectionScope else { return }
            inner = scope.inner
        }
        guard allowed(inner) else {
            throw DemoDriverError(message: "Step \(step): \(action)'s target is \(kinds).")
        }
    }

    private static func parse(_ value: Any, step: Int) throws -> DemoStep {
        guard let object = value as? [String: Any], let kind = object["action"] as? String else {
            throw DemoDriverError(message: "Step \(step): each step has an action.")
        }
        if let allowed = keys[kind],
           let extra = object.keys.sorted().first(where: {
               !allowed.contains($0) && !["action", "glide", "settle"].contains($0)
           }) {
            throw DemoDriverError(message: "Step \(step): \(kind) takes no \(extra) (it reads "
                + (allowed.sorted() + ["glide", "settle"]).joined(separator: ", ") + ").")
        }
        var modifiers: NSEvent.ModifierFlags = []
        if let raw = object["modifiers"] {
            guard let names = raw as? [String], !names.isEmpty else {
                throw DemoDriverError(message: "Step \(step): modifiers is a list such as [\"opt\"].")
            }
            for name in names {
                guard let flag = mouseModifiers[name.lowercased()] else {
                    throw DemoDriverError(
                        message: "Step \(step): \(name) is not a modifier (cmd, shift, opt, ctrl).")
                }
                modifiers.insert(flag)
            }
        }
        func number(_ key: String) -> Double? {
            (object[key] as? NSNumber)?.doubleValue ?? (object[key] as? String).flatMap(Double.init)
        }
        func seconds(_ key: String, _ fallback: Double, most: Double = 60) throws -> Double {
            let value = number(key) ?? fallback
            guard value.isFinite, value >= 0, value <= most else {
                throw DemoDriverError(message: "Step \(step): \(key) is 0…\(Int(most)) seconds.")
            }
            return value
        }
        func target(_ key: String = "target") throws -> DemoTarget {
            try DemoTarget.parse(object[key], step: step)
        }
        let action: Action
        switch kind {
        case "move":
            action = .move(try target())
        case "click":
            let count = Int(number("count") ?? 1)
            guard (1...3).contains(count), Double(count) == (number("count") ?? 1) else {
                throw DemoDriverError(message: "Step \(step): count is 1, 2 or 3.")
            }
            var state: Bool?
            if let raw = object["state"] {
                guard let wanted = raw as? Bool, count == 1 else {
                    throw DemoDriverError(message: "Step \(step): state is true or false, on a "
                        + "single click.")
                }
                state = wanted
            }
            action = .click(try target(), count: count, state: state)
        case "slide":
            guard let value = number("value"), value.isFinite else {
                throw DemoDriverError(message: "Step \(step): slide needs a numeric value.")
            }
            let slider = try target()
            try refuseTarget(slider, step: step, action: "slide",
                             kinds: "{\"slider\": …} or the {\"id\": …} of a slider") {
                if case .slider = $0 { return true }
                if case .identifier = $0 { return true }
                return false
            }
            action = .slide(slider, value: value, seconds: try seconds("seconds", 0.8))
        case "drag":
            let end: DemoDragEnd
            switch (object["to"], object["by"]) {
            case (let to?, nil):
                end = .target(try DemoTarget.parse(to, step: step))
            case (nil, let by?):
                let offset = try DemoTarget.point(by, step: step, name: "by")
                end = .offset(CGVector(dx: offset.x, dy: offset.y))
            default:
                throw DemoDriverError(message: "Step \(step): drag takes to (a target) or by "
                    + "([dx, dy] in points, y down), one of them.")
            }
            action = .drag(try target("from"), to: end, seconds: try seconds("seconds", 0.8))
        case "choose":
            guard let item = object["item"] as? String, !item.isEmpty else {
                throw DemoDriverError(message: "Step \(step): choose needs item, a menu item's title.")
            }
            let popUp = try target()
            try refuseTarget(popUp, step: step, action: "choose",
                             kinds: "{\"id\": …} or {\"label\": …} of a pop-up, or of a "
                                 + "button that opens a menu") {
                if case .identifier = $0 { return true }
                if case .label = $0 { return true }
                return false
            }
            action = .choose(popUp, item: item)
        case "pick":
            guard let hex = object["color"] as? String, let color = Self.color(hex) else {
                throw DemoDriverError(message: "Step \(step): pick needs color, \"#rrggbb\": six "
                    + "hex digits of an sRGB color.")
            }
            let swatch = try target()
            try refuseTarget(swatch, step: step, action: "pick",
                             kinds: "{\"id\": …} or {\"label\": …} of a color swatch") {
                if case .identifier = $0 { return true }
                if case .label = $0 { return true }
                return false
            }
            action = .pick(swatch, color: color, hex: hex.lowercased())
        case "scroll":
            let inside = try target()
            try refuseTarget(inside, step: step, action: "scroll",
                             kinds: "{\"id\": …}, {\"button\": …}, {\"slider\": …} or "
                                + "{\"label\": …}") {
                switch $0 {
                case .identifier, .button, .slider, .label: return true
                default: return false
                }
            }
            var by: CGVector?
            if let raw = object["by"] {
                guard let offset = try? DemoTarget.point(raw, step: step, name: "by") else {
                    throw DemoDriverError(message: "Step \(step): by is [dx, dy] in points: x to "
                        + "the right, y down.")
                }
                by = CGVector(dx: offset.x, dy: offset.y)
            }
            action = .scroll(inside, by: by, seconds: try seconds("seconds", 0.8))
        case "key":
            guard let keys = object["keys"] as? String else {
                throw DemoDriverError(message: "Step \(step): key needs keys, like cmd+z.")
            }
            action = .key(try DemoKey.parse(keys, step: step))
        case "type":
            guard let text = object["text"] as? String, (1...200).contains(text.count) else {
                throw DemoDriverError(message: "Step \(step): type needs text, 1…200 characters.")
            }
            let rate = number("rate") ?? 10
            guard rate.isFinite, (1...40).contains(rate) else {
                throw DemoDriverError(message: "Step \(step): rate is 1…40 characters a second.")
            }
            action = .type(try text.map { try DemoKey.typing($0, step: step) }, rate: rate)
        case "menu":
            guard let path = object["path"] as? [String], path.count >= 2 else {
                throw DemoDriverError(
                    message: "Step \(step): path is the menu's titles, like [\"Edit\", \"Undo\"].")
            }
            var state: Bool?
            if let raw = object["state"] {
                guard let wanted = raw as? Bool else {
                    throw DemoDriverError(message: "Step \(step): state is true or false: the "
                        + "toggle's checkmark the step leaves.")
                }
                state = wanted
            }
            action = .menu(path, state: state)
        case "wait":
            if let until = object["until"] {
                guard object["seconds"] == nil else {
                    throw DemoDriverError(message: "Step \(step): wait takes seconds or until, "
                        + "not both.")
                }
                action = .waitUntil(try DemoCondition.parse(until, step: step),
                                    timeout: try seconds("timeout", 20, most: 300))
            } else {
                guard object["timeout"] == nil else {
                    throw DemoDriverError(message: "Step \(step): timeout goes with until.")
                }
                action = .wait(try seconds("seconds", 1))
            }
        case "place":
            guard let title = object["window"] as? String, !title.isEmpty else {
                throw DemoDriverError(message: "Step \(step): place needs window, a window's "
                    + "title.")
            }
            let at = try DemoTarget.point(object["at"], step: step, name: "at")
            guard (0...1).contains(at.x), (0...1).contains(at.y) else {
                throw DemoDriverError(message: "Step \(step): at is [x, y], each a fraction 0…1 "
                    + "of the run's window's content from its top left.")
            }
            action = .place(title, at: at)
        case "panel":
            action = try panel(object, step: step, seconds: try seconds("seconds", 0, most: 10))
        default:
            throw DemoDriverError(message: "Step \(step): \(kind) is not an action (move, click, "
                + "slide, drag, choose, pick, scroll, key, type, menu, wait, place, panel).")
        }
        let glide = try number("glide").map { _ in try seconds("glide", 0) }
        return DemoStep(action: action, glide: glide, settle: try seconds("settle", 0.3),
                        modifiers: modifiers)
    }

    /// `#rrggbb`, six hex digits, as an opaque sRGB color (spec §11 FV-35); nil otherwise.
    private static func color(_ hex: String) -> NSColor? {
        let digits = hex.dropFirst()
        let hexDigits = digits.allSatisfy { $0.isASCII && $0.isHexDigit }
        guard hex.hasPrefix("#"), digits.count == 6, hexDigits,
              let value = UInt32(digits, radix: 16) else { return nil }
        func channel(_ shift: UInt32) -> CGFloat { CGFloat((value >> shift) & 0xFF) / 255 }
        return NSColor(srgbRed: channel(16), green: channel(8), blue: channel(0), alpha: 1)
    }

    /// `panel {answer: cancel, seconds}`, `panel {answer: open, file, ahead: true, seconds}` or
    /// `panel {answer: save, file, ahead: true, seconds}` (spec §11 FV-9, FV-19, FV-58). A plain
    /// save and a choose are refused by name.
    private static func panel(_ object: [String: Any], step: Int, seconds: Double) throws -> Action {
        let answers = "Step \(step): panel's answer is cancel, open or save."
        guard let raw = object["answer"] as? String else {
            throw DemoDriverError(message: answers)
        }
        if raw == "choose" {
            throw DemoDriverError(message: "Step \(step): panel's answer choose is not taken: "
                + "Frame Job has no folder chooser.")
        }
        guard let answer = DemoPanelAnswer(rawValue: raw) else {
            throw DemoDriverError(message: answers)
        }
        let ahead = object["ahead"]
        switch answer {
        case .cancel:
            guard object["file"] == nil, ahead == nil else {
                throw DemoDriverError(message: "Step \(step): a cancel answer takes no file and "
                    + "no ahead.")
            }
            return .panel(.cancel, file: nil, seconds: seconds)
        case .open:
            guard let text = object["file"] as? String, text.hasPrefix("/") else {
                throw DemoDriverError(message: "Step \(step): open needs file, the absolute path "
                    + "the next open panel opens.")
            }
            guard ahead as? Bool == true else {
                throw DemoDriverError(message: "Step \(step): an open answer is given ahead "
                    + "(ahead: true), before the step that opens the open panel; the system open "
                    + "panel is never shown.")
            }
            return .panel(.open, file: URL(fileURLWithPath: text, isDirectory: false),
                          seconds: seconds)
        case .save:
            guard ahead as? Bool == true else {
                throw DemoDriverError(message: "Step \(step): a save answer is given ahead (file, "
                    + "ahead: true), before the step that opens the save panel; the system save "
                    + "panel shows the person's own folders and is never answered.")
            }
            guard let text = object["file"] as? String, text.hasPrefix("/") else {
                throw DemoDriverError(message: "Step \(step): save needs file, the absolute path "
                    + "the next save panel writes.")
            }
            return .panel(.save, file: URL(fileURLWithPath: text, isDirectory: false),
                          seconds: seconds)
        }
    }
}
#endif
