// The folder of a project's written filters on the Swift side (FE3b part 1, phase 1b; spec §11 WF-21,
// WF-23).
//
// Compiled AS `main.swift` over every file in `app/Sources` but the app's own, by
// `filter_files_proof.py`, as `filter-files-probe`. It prints one JSON object, which the script scores:
//
//   filter-files-probe <an empty folder> <app/Resources/Filters>
//     {"checks": [{"name", "ok", "detail"}…]}

import Foundation

var checks: [[String: Any]] = []

func check(_ name: String, _ ok: Bool, _ detail: String = "") {
    checks.append(["name": name, "ok": ok, "detail": detail])
}

let scratch = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let bundled = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
let manager = FileManager.default

/// A fresh folder holding `files`, each name written as it is.
func folder(_ name: String, _ files: [String: Data] = [:]) -> URL {
    let made = scratch.appendingPathComponent(name, isDirectory: true)
    try? manager.createDirectory(at: made, withIntermediateDirectories: true)
    for (file, bytes) in files { try? bytes.write(to: made.appendingPathComponent(file)) }
    return made
}

func entries(_ folder: URL) -> [String] {
    ((try? manager.contentsOfDirectory(atPath: folder.path)) ?? []).sorted()
}

// ---- the name a text goes by ----

let mine = Data("this one".utf8), other = Data("another".utf8), third = Data("a third".utf8)
let held: [(String, [String: Data], String, Bool)] = [
    ("nothing there", [:], "a", false),
    ("the same text", ["a.fjfilter": mine], "a", true),
    ("another text", ["a.fjfilter": other], "a-2", false),
    ("another text, and this one numbered", ["a.fjfilter": other, "a-2.fjfilter": mine], "a-2", true),
    ("two others", ["a.fjfilter": other, "a-2.fjfilter": third], "a-3", false),
]
for (index, (name, files, want, isHeld)) in held.enumerated() {
    let got = FilterFiles.adoptedName(for: mine, stem: "a", in: folder("adopt-\(index)", files))
    check("the name with \(name)", got.name == want && got.held == isHeld, "\(got)")
}

// ---- a file in ----

let landing = folder("land")
try FilterFiles.land(mine, as: "a", in: landing)
check("a text lands", entries(landing) == ["a.fjfilter"]
    && FilterFiles.bytes(of: "a", in: landing) == mine, "\(entries(landing))")
var said = ""
do { try FilterFiles.land(other, as: "a", in: landing) } catch { said = error.localizedDescription }
check("a held name is refused", said == "filters/a.fjfilter already exists"
    && entries(landing) == ["a.fjfilter"] && FilterFiles.bytes(of: "a", in: landing) == mine, said)

// ---- what counts ----

let mixed = folder("mixed", [
    ".hidden.fjfilter": mine, "c.fjfilter.partial": mine, "Not Legal.fjfilter": mine,
    "b.fjfilter": mine, "a.fjfilter": mine, "notes.txt": mine,
])
_ = folder("mixed/folder.fjfilter")
let named = try FilterFiles.names(in: mixed)
check("the names", named == ["a", "b"], "\(named)")
check("no names where there is no folder",
    try FilterFiles.names(in: scratch.appendingPathComponent("absent")).isEmpty)
let scraps = folder("scraps", [".hidden": mine, "c.fjfilter.partial": mine])
check("scraps are nothing to keep", try !FilterFiles.holdsContent(scraps) && FilterFiles.holdsContent(mixed))
let long = folder("long", ["a.fjfilter": Data(count: ReelFilter.maxBytes + 1)])
check("a file longer than the check reads", FilterFiles.bytes(of: "a", in: long) == nil)

// ---- what the app's own texts declare ----

let wanted = [
    "posterize": ["amount", "steps"], "solarize": ["amount", "level"],
    "threshold": ["amount", "level", "softness"],
]
check("the app's own", BundledFilters.names(in: bundled) == wanted.keys.sorted())
for (stem, settings) in wanted.sorted(by: { $0.key < $1.key }) {
    let text = BundledFilters.text(named: stem, in: bundled) ?? Data()
    for turn in ["", " again"] {
        let got = BundledFilters.settings(ofText: text, in: bundled)?
            .compactMap { ($0 as? [String: Any])?["name"] as? String }
        check("\(stem) declares its settings\(turn)", got == settings, "\(got ?? [])")
    }
    // Still a filter the check accepts: its last line break is another space.
    var changed = text
    changed[changed.count - 1] = 0x20
    check("\(stem) with one byte changed declares nothing",
        BundledFilters.settings(ofText: changed, in: bundled) == nil
            && (try? ReelFilter.compile(changed)) != nil)
}

let data = try JSONSerialization.data(withJSONObject: ["checks": checks], options: [.sortedKeys])
FileHandle.standardOutput.write(data)
