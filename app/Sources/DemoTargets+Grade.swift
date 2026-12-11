import AppKit

#if FRAMEJOB_DEV_TOOLS
// The graders' demo targets (spec §11 FV-13, FV-18): a wheel's puck, a wheel's master strip and
// a point on the curve being edited, each through the control's own mapping. A drag between two
// of them lands the value the end names, because each gesture moves by the pointer's delta from
// the press; a curve press on the line adds a point the drag carries (DV-13). And (FV-48) a
// Curves channel cell, through the picker's accessibility cells (FV-49), and a Look tile.

/// The Wheels row's controls for one wheel, when the row shows.
enum DemoWheels {
    static func kind(_ raw: Any, step: Int, name: String) throws -> ColorWheelKind {
        guard let text = raw as? String,
              let kind = ColorWheelKind.allCases.first(where: { $0.title.lowercased() == text })
        else {
            throw DemoDriverError(message: "Step \(step): \(name) is lift, gamma or gain.")
        }
        return kind
    }

    static func row(_ views: [NSView]) -> ColorWheelsView? {
        views.lazy.compactMap { $0 as? ColorWheelsView }.first { !$0.visibleRect.isEmpty }
    }

    static func index(_ kind: ColorWheelKind) -> Int {
        ColorWheelKind.allCases.firstIndex(of: kind) ?? 0
    }
}

/// `{"wheel": "lift" | "gamma" | "gain", "at"?: [x, y]}`: the puck now, or where the push
/// (x, y), inside the unit disc, is drawn.
struct DemoWheelTarget: DemoTargetKind {
    let kind: ColorWheelKind
    let at: (x: Double, y: Double)?

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let kind = try DemoWheels.kind(raw, step: step, name: "wheel")
        guard let given = siblings["at"] else { return DemoWheelTarget(kind: kind, at: nil) }
        let push = try DemoTarget.point(given, step: step, name: "at")
        guard push.x * push.x + push.y * push.y <= 1 else {
            throw DemoDriverError(message: "Step \(step): at is [x, y], a push inside the unit "
                + "disc.")
        }
        return DemoWheelTarget(kind: kind, at: (Double(push.x), Double(push.y)))
    }

    var label: String {
        "the \(kind.title) wheel" + (at.map { " at (\($0.x), \($0.y))" } ?? "")
    }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let row = DemoWheels.row(views) else { return nil }
        let index = DemoWheels.index(kind)
        guard row.discs.indices.contains(index) else { return nil }
        let disc = row.discs[index]
        guard let point = disc.demoPuck(at: at), disc.visibleRect.contains(point) else {
            return nil
        }
        return DemoDriverTargets.Hit(
            window: window, point: disc.convert(point, to: nil),
            detail: "ColorWheelControl \(kind.title) puck"
                + (at.map { " for (\($0.x), \($0.y))" } ?? "") + ", \(1 / Double(disc.radius)) "
                + "per point",
            view: disc)
    }
}

/// `{"strip": "lift" | "gamma" | "gain", "at"?: −1…1}`: the master strip's knob now, or where
/// it sits at that value.
struct DemoStripTarget: DemoTargetKind {
    let kind: ColorWheelKind
    let at: Double?

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let kind = try DemoWheels.kind(raw, step: step, name: "strip")
        guard let given = siblings["at"] else { return DemoStripTarget(kind: kind, at: nil) }
        guard let value = DemoArgs.number(given), (-1...1).contains(value) else {
            throw DemoDriverError(message: "Step \(step): at is a strip value, −1…1.")
        }
        return DemoStripTarget(kind: kind, at: value)
    }

    var label: String { "the \(kind.title) strip" + (at.map { " at \($0)" } ?? "") }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let row = DemoWheels.row(views) else { return nil }
        let index = DemoWheels.index(kind)
        guard row.strips.indices.contains(index) else { return nil }
        let strip = row.strips[index]
        guard let point = strip.demoKnob(at: at), strip.visibleRect.contains(point),
              let low = strip.demoKnob(at: -1), let high = strip.demoKnob(at: 1)
        else { return nil }
        let perPoint = 2 / Double(max(high.x - low.x, 1))
        return DemoDriverTargets.Hit(
            window: window, point: strip.convert(point, to: nil),
            detail: "WheelStripControl \(kind.title) knob" + (at.map { " for \($0)" } ?? "")
                + ", \(perPoint) per point",
            view: strip)
    }
}

/// `{"curve": [input] | [input, output]}`: a point on the curve being edited, in its domain's
/// units; with one number the output is the curve's own there, as a press on the line adds it.
struct DemoCurveTarget: DemoTargetKind {
    let input: Double
    let output: Double?

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let values = (raw as? [Any])?.compactMap(DemoArgs.number)
        guard let values, let list = raw as? [Any], values.count == list.count,
              (1...2).contains(values.count)
        else {
            throw DemoDriverError(message: "Step \(step): curve is [input] or [input, output].")
        }
        return DemoCurveTarget(input: values[0], output: values.count == 2 ? values[1] : nil)
    }

    var label: String {
        "the curve at [\(input)" + (output.map { ", \($0)" } ?? "") + "]"
    }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let view = views.lazy.compactMap({ $0 as? CurveEditorView })
            .first(where: { !$0.visibleRect.isEmpty })
        else { return nil }
        let domain = view.domain
        let list = view.points
        let y = output ?? (domain.isIdentity(list) ? domain.neutral ?? input
            : CurveTable.value(list, at: input, domain: domain))
        guard (domain.lower.x...domain.upper.x).contains(input),
              (domain.lower.y...domain.upper.y).contains(y)
        else {
            throw DemoDriverError(message: "[\(input), \(y)] is outside the curve's domain: x "
                + "\(domain.lower.x)…\(domain.upper.x), y \(domain.lower.y)…\(domain.upper.y).")
        }
        let point = view.screen(CurvePoint(x: input, y: y))
        guard view.visibleRect.contains(point) else { return nil }
        let bottom = view.screen(CurvePoint(x: input, y: domain.lower.y))
        let top = view.screen(CurvePoint(x: input, y: domain.upper.y))
        let perPoint = domain.span.y / Double(max(abs(top.y - bottom.y), 1))
        return DemoDriverTargets.Hit(
            window: window, point: view.convert(point, to: nil),
            detail: "CurveEditorView at [\(input), \(y)], \(perPoint) per point", view: view)
    }
}

/// `{"channel": "Master" | "Red" | "Green" | "Blue" | "Hue" | "Sat"}`: the middle of that
/// cell of the Curves channel picker, as its accessibility cell's frame says (FV-49).
struct DemoChannelTarget: DemoTargetKind {
    let channel: CurveChannel

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard let title = raw as? String,
              let channel = CurveChannel.allCases.first(where: { $0.title == title })
        else {
            throw DemoDriverError(message: "Step \(step): channel is Master, Red, Green, Blue, Hue "
                + "or Sat.")
        }
        return DemoChannelTarget(channel: channel)
    }

    var label: String { "the \(channel.title) channel" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let picker = views.lazy.compactMap({ $0 as? CurveChannelPicker })
            .first(where: { !$0.visibleRect.isEmpty })
        else { return nil }
        let cells = (picker.accessibilityChildren() ?? []).compactMap { $0 as? CurveChannelCell }
        guard let cell = cells.first(where: { $0.channel.title == channel.title }) else {
            return nil
        }
        let frame = cell.accessibilityFrameInParentSpace()
        let point = NSPoint(x: frame.midX, y: frame.midY)
        guard picker.visibleRect.contains(point) else { return nil }
        return DemoDriverTargets.Hit(
            window: window, point: picker.convert(point, to: nil),
            detail: "CurveChannelPicker \(cell.channel.title) cell", view: picker)
    }
}

/// `{"look": name}`: the middle of the Look tile the gallery shows with that name (`None`, a
/// look's name, a LUT's).
struct DemoLookTarget: DemoTargetKind {
    let name: String

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard let name = raw as? String, !name.isEmpty else {
            throw DemoDriverError(message: "Step \(step): look is a look tile's name, as the "
                + "gallery shows it.")
        }
        return DemoLookTarget(name: name)
    }

    var label: String { "the look \(name)" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let tile = views.lazy.compactMap({ $0 as? LookTileButton })
            .first(where: { $0.accessibilityLabel() == name && !$0.visibleRect.isEmpty })
        else { return nil }
        // Only a tile whose middle shows: one at the inspector's fold gets no click.
        guard tile.visibleRect.contains(CGPoint(x: tile.bounds.midX, y: tile.bounds.midY)) else {
            return nil
        }
        return DemoDriverTargets.center(tile, window)
    }
}
#endif
