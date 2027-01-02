// What the app reads of a clip's written filters in a recipe (FE3b part 2, phase 2a; spec §11
// WF-25).
//
// Compiled AS `main.swift` over every file in `app/Sources` but the app's own, by
// `filter_recipe_proof.py`, as `filter-recipe-probe`. It measures and prints one JSON object, which
// the script scores:
//
//   filter-recipe-probe <ticks> <project.json>…
//     {"projects": [{"recipe": <the core's text>, "layers": [{"frame": {…}|null, "written": […]}…]}…]}

import Foundation

let arguments = CommandLine.arguments
guard arguments.count > 2, let t = Int64(arguments[1]) else {
    FileHandle.standardError.write(Data("usage: filter-recipe-probe <ticks> <project.json>…\n".utf8))
    exit(2)
}

var projects: [[String: Any]] = []
for path in arguments.dropFirst(2) {
    let project = try ReelProject.from(json: String(contentsOfFile: path, encoding: .utf8))
    guard let text = project.recipeJSON(at: t), let recipe = project.recipe(at: t) else {
        FileHandle.standardError.write(Data("no recipe for \(path)\n".utf8))
        exit(1)
    }
    let layers: [[String: Any]] = recipe.layers.map { layer in
        var frame: Any = NSNull()
        if let read = layer.filterFrame {
            frame = ["frame": read.frame, "time": read.time, "seed": read.seed, "unit": read.unit]
        }
        return ["frame": frame, "written": layer.writtenFilters.map(\.dictionary)]
    }
    projects.append(["recipe": text, "layers": layers])
}
let data = try JSONSerialization.data(withJSONObject: ["projects": projects], options: [.sortedKeys])
FileHandle.standardOutput.write(data)
