import Foundation

/// The filters Frame Job comes with (spec §11 WF-22), `app/Resources/Filters/`: their texts, and
/// what each one declares for an op's `filters` (WF-17, WF-23 (c)).
enum BundledFilters {
    /// Beside the bundled faces, where the offscreen harness looks for resources too.
    static var directory: URL {
        ProjectDocument.bundledFontsDirectory.deletingLastPathComponent()
            .appendingPathComponent("Filters", isDirectory: true)
    }

    static func names(in directory: URL = directory) -> [String] {
        (try? FilterFiles.names(in: directory)) ?? []
    }

    static func text(named stem: String, in directory: URL = directory) -> Data? {
        FilterFiles.bytes(of: stem, in: directory)
    }

    /// Main only: what each bundled text declares, by text, so each is checked once.
    private static var declared: [Data: [Any]] = [:]

    /// Main only. The settings `bytes` declares, as `ReelFilter.describeJSON` lists them, when it is byte
    /// for byte a bundled text; nil for any other, which is never checked here: the check can take
    /// seconds on a file of a person's.
    static func settings(ofText bytes: Data, in directory: URL = directory) -> [Any]? {
        if let known = declared[bytes] { return known }
        guard names(in: directory).contains(where: { text(named: $0, in: directory) == bytes }),
            let filter = try? ReelFilter.compile(bytes),
            let described = try? JSONSerialization.jsonObject(with: Data(filter.describeJSON().utf8)),
            let settings = (described as? [String: Any])?["settings"] as? [Any]
        else { return nil }
        declared[bytes] = settings
        return settings
    }
}
