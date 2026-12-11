// Road map "feature-videos" FV3h — the Curves channel picker's accessibility
// cells (spec §11 FV-49). `demo_names_proof.py` builds it through
// `swift_build.build` and runs it; never compiled any other way.
//
// Compiled AS `main.swift` over every file in `app/Sources` but the app's own
// `main.swift`, against `libframejob_core.a`, so every row drives the app's
// own `CurveChannelPicker` and `CurveChannelCell`. No window, no document.
//
//   demo_names_probe <answer.json>
//
// One JSON object out: `rows`, each a name, ok and detail, the name starting
// with its P-number.
//   P1: a 224 × 24 pt picker is an accessibility element, role radio group,
//       label "Curve channel", identifier `curves.channels`; its six children
//       in `CurveChannel.allCases` order, each a radio button with its spoken
//       name, `curves.channel.<raw>`, frame `cellRect(i)` and value 1 only on
//       the channel edited, before and after `state.channel = .hueHue`.
//   P2: `accessibilityPerformPress()` on the Sat cell answers true and
//       `onSelect` got `.hueSat` once.
import AppKit

let out = URL(fileURLWithPath: CommandLine.arguments[1])
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

var rows: [[String: Any]] = []
func check(_ name: String, _ ok: Bool, _ detail: String = "") {
    rows.append(["name": name, "ok": ok, "detail": String(detail.prefix(1200))])
}

let names = ["Master", "Red", "Green", "Blue", "Hue vs Hue", "Hue vs Saturation"]
let state = CurveEditorState()
let picker = CurveChannelPicker(state: state, curves: { ColorCurves() })
picker.frame = NSRect(x: 0, y: 0, width: 224, height: CurveChannelPicker.height)

/// What is wrong with the picker's children while `chosen` is edited.
func childProblems(_ chosen: CurveChannel) -> [String] {
    var problems: [String] = []
    let children = picker.accessibilityChildren() ?? []
    let cells = children.compactMap { $0 as? CurveChannelCell }
    guard cells.count == 6, children.count == 6 else {
        return ["\(children.count) children, \(cells.count) cells (want 6)"]
    }
    for (index, cell) in cells.enumerated() {
        let channel = CurveChannel.allCases[index]
        let value = (cell.accessibilityValue() as? NSNumber)?.intValue
        let want = channel == chosen ? 1 : 0
        let parent = cell.accessibilityParent() as AnyObject?
        if cell.channel != channel { problems.append("cell \(index) is \(cell.channel)") }
        if cell.accessibilityRole() != .radioButton {
            problems.append("cell \(index) role \(String(describing: cell.accessibilityRole()))")
        }
        if cell.accessibilityLabel() != names[index] {
            problems.append("cell \(index) label \(cell.accessibilityLabel() ?? "nil")")
        }
        if cell.accessibilityIdentifier() != "curves.channel.\(channel.rawValue)" {
            problems.append("cell \(index) identifier \(cell.accessibilityIdentifier())")
        }
        if cell.accessibilityFrameInParentSpace() != picker.cellRect(index) {
            problems.append("cell \(index) frame \(cell.accessibilityFrameInParentSpace()) "
                + "for \(picker.cellRect(index))")
        }
        if value != want {
            problems.append("cell \(index) value \(value.map(String.init) ?? "nil") (want \(want))")
        }
        if parent !== picker { problems.append("cell \(index)'s parent is not the picker") }
    }
    return problems
}

var p1: [String] = []
if !picker.isAccessibilityElement() { p1.append("not an accessibility element") }
if picker.accessibilityRole() != .radioGroup {
    p1.append("role \(String(describing: picker.accessibilityRole()))")
}
if picker.accessibilityLabel() != "Curve channel" {
    p1.append("label \(picker.accessibilityLabel() ?? "nil")")
}
if picker.accessibilityIdentifier() != "curves.channels" {
    p1.append("identifier \(picker.accessibilityIdentifier())")
}
p1 += childProblems(.master).map { "Master edited: \($0)" }
state.channel = .hueHue
p1 += childProblems(.hueHue).map { "Hue edited: \($0)" }
check("P1 the picker is a radio group of six named cells", p1.isEmpty,
      p1.isEmpty ? "six cells, values following the channel" : p1.joined(separator: "; "))

var picked: [CurveChannel] = []
picker.onSelect = { picked.append($0) }
let sat = picker.cells.first { $0.channel == .hueSat }
let pressed = sat?.accessibilityPerformPress()
check("P2 a press on the Sat cell selects it", pressed == true && picked == [.hueSat],
      "press answered \(pressed.map(String.init) ?? "nil"); onSelect got \(picked)")

let data = try JSONSerialization.data(withJSONObject: ["rows": rows])
try data.write(to: out)
