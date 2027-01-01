// A written filter's entry on the Swift side (FE3b part 1, phase 1a; spec §11 WF-16, WF-20).
//
// Compiled AS `main.swift` over every file in `app/Sources` but the app's own, by
// `filter_saving_proof.py`, as `filter-saving-probe`. It measures and prints one JSON object, which
// the script scores:
//
//   filter-saving-probe <with.json> <without.json> <ticks>
//     {"checks": [{"name", "ok", "detail"}…], "recipes_equal": Bool}
//
// The two files are one project with written filters and the same without them.

import Foundation

var checks: [[String: Any]] = []

func check(_ name: String, _ ok: Bool, _ detail: String = "") {
    checks.append(["name": name, "ok": ok, "detail": detail])
}

func object(_ text: String) -> NSDictionary? {
    (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? NSDictionary
}

func contents(_ path: String) -> String {
    (try? String(contentsOfFile: path, encoding: .utf8)) ?? ""
}

// ---- both shapes, read and written back by value ----

let written = """
    {"kind": "custom", "filter": "two-tone", "settings": {"amount": 1.0, "my_level": 0.25,
     "flip": true, "off": false, "mode": "soft edge", "tint": [0.1, 0.2, 0.3, 1.0]}}
    """
for (name, text) in [("custom", written), ("sepia", #"{"kind": "sepia", "amount": 0.4}"#)] {
    let read = ReelJSON.decode(FilterProps.self, from: text)
    let back = (read?.dictionary).map { NSDictionary(dictionary: $0) }
    check("\(name) written back by dictionary", back != nil && back == object(text), "\(back ?? [:])")
    let encoded = read.flatMap { try? JSONEncoder().encode($0) }
        .flatMap { String(data: $0, encoding: .utf8) } ?? ""
    check("\(name) written back by encode", object(encoded) == object(text), encoded)
}
let custom = FilterProps(custom: "glow", settings: ["a": .number(1), "b": .flag(true)])
check(
    "a made entry is the one read",
    ReelJSON.decode(
        FilterProps.self,
        from: #"{"kind": "custom", "filter": "glow", "settings": {"a": 1, "b": true}}"#) == custom)
check("an unknown kind is still a blur", FilterProps(kind: .blur, amount: 0.5)
    == ReelJSON.decode(FilterProps.self, from: #"{"kind": "sparkle"}"#))

// ---- the shader's codes ----

check(
    "shader codes", FilterKind.builtIn.map(\.shaderCode) == Array(1...7)
        && FilterKind.custom.shaderCode == 0
        && FilterKind.builtIn.map(\.rawValue)
            == ["blur", "sharpen", "pixelate", "sepia", "noir", "vignette", "invert"],
    "\(FilterKind.allCases.map(\.shaderCode))")

// ---- the gate ----

let list: [Any] = [["kind": "sepia", "amount": 1.0], custom.dictionary]
let plain: [Any] = [["kind": "sepia", "amount": 1.0]]
func nested(_ filters: [Any]) -> [String: Any] {
    let inner: [String: Any] = ["id": 9, "video": ["filters": filters]]
    return [
        "clips": [["id": 1, "video": ["filters": plain]]], "media": [Any](),
        "nests": [["id": 4, "clips": [inner]]],
    ]
}
func ops(_ filters: [Any]) -> [(String, ReelOp)] {
    [
        ("a patch", .setVideoRaw(clips: [1], patch: ["filters": filters])),
        ("an end patch", .setActionEndRaw(clip: 1, action: 2, patch: ["video": ["filters": filters]])),
        ("a pasted nest", .paste(at: 0, track: nil, payload: nested(filters))),
    ]
}
for (name, op) in ops(list) {
    let said = WrittenFilterGate.refusal(for: op)
    check("the gate refuses \(name)", said?.reason == WrittenFilterGate.sentence && said?.op == op.name)
}
// The word alone is not an entry: a title of that text, and no `filters` list around an object.
let word: [String: Any] = ["content": "custom", "filters": "custom", "kind": "custom"]
for (name, op) in ops(plain) + [("the word", .setTextRaw(clips: [1], patch: word))] {
    check("the gate passes \(name)", WrittenFilterGate.refusal(for: op) == nil)
}

// ---- the recipe ----

let arguments = CommandLine.arguments
var equal = false
if arguments.count == 4, let t = Int64(arguments[3]),
   let with = try? ReelProject.from(json: contents(arguments[1])),
   let without = try? ReelProject.from(json: contents(arguments[2])),
   let recipe = with.recipeJSON(at: t) {
    equal = recipe == without.recipeJSON(at: t)
}
let answer: [String: Any] = ["checks": checks, "recipes_equal": equal]
let data = try JSONSerialization.data(withJSONObject: answer, options: [.sortedKeys])
FileHandle.standardOutput.write(data)
