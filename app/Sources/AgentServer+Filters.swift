import Foundation

/// What `set_video` and `set_action_end` declare for the written filters they carry (spec §11 WF-17,
/// WF-23), a caller's own `filters` being refused by the argument gate. Its UI path is Clip ▸ Picture ▸
/// Filters' Add Filter, which comes with the controls (FE3b part 3).
extension AgentServer {
    /// The op's `filters` for the entries of `list`, the patch's own filter list as the caller sent
    /// it, each bundled filter the project lacks copied in first. Nil while the gate is shut, so
    /// nothing is written behind it (WF-24). It reads the `filter` names of `custom` entries and
    /// nothing else, and never throws: what a missing declaration means is the core's to say.
    func filterDeclarations(_ list: Any?, _ document: ProjectDocument) -> [String: Any]? {
        guard WrittenFilterGate.isOpen, let entries = list as? [Any] else { return nil }
        let names = entries.compactMap { entry -> String? in
            guard let entry = entry as? [String: Any],
                entry["kind"] as? String == FilterKind.custom.rawValue
            else { return nil }
            return entry["filter"] as? String
        }
        return names.isEmpty ? nil : document.filterDeclarations(named: Set(names))
    }
}
