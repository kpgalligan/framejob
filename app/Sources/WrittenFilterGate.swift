import Foundation

/// The one refusal that holds between saving a written filter and drawing one (spec §11 WF-20):
/// the core saves, checks and animates a `custom` entry of `video.filters`, and nothing draws it
/// yet, so no op of the app may put one on a clip. `ReelProject.applying(_:)` asks it first, which
/// is every edit there is. FE3b's drawing part deletes this file and that line.
///
/// `-RCDevWrittenFilters YES`, in a build with the dev tools only, opens it (WF-24), so a proof can
/// put one on a clip before then.
enum WrittenFilterGate {
    static let sentence =
        "This version of Frame Job does not draw written filters yet, so one cannot be put on a clip."

    /// Whether the dev switch has opened it. The switch's name is compiled under the dev tools alone.
    static var isOpen: Bool {
        #if FRAMEJOB_DEV_TOOLS
        return UserDefaults.standard.bool(forKey: "RCDevWrittenFilters")
        #else
        return false
        #endif
    }

    /// The refusal of an op that carries such an entry anywhere in its arguments: a patch, an
    /// action's end, a pasted clip's own list, its ends or its nests. The text is asked first, since
    /// almost no op holds the word.
    static func refusal(for op: ReelOp) -> ReelRefusal? {
        guard !isOpen, op.json.contains("\"custom\""), holdsEntry(op.args) else { return nil }
        return ReelRefusal(op: op.name, reason: sentence)
    }

    /// Whether an object in a list under a key `filters`, at any depth, is a `custom` one.
    private static func holdsEntry(_ value: Any) -> Bool {
        if let object = value as? [String: Any] {
            return object.contains { key, inner in
                let entries = key == "filters" ? inner as? [Any] ?? [] : []
                return entries.contains { ($0 as? [String: Any])?["kind"] as? String == "custom" }
                    || holdsEntry(inner)
            }
        }
        return (value as? [Any])?.contains(where: holdsEntry) ?? false
    }
}
