import Foundation

// The written filters' check (spec §11 WF-9, WF-11), the one file that calls `rc_filter_*`.

/// Why the check refused a `.fjfilter` file, in a sentence for a person. `line` and `column`
/// count from 1 in the file's own text, the column in bytes; nil where there is no one place.
struct FilterRefusal: Error, Decodable, Equatable {
    /// `manifest`, `contract`, `parse`, `validate`, `limits`, or `internal` for the check's own
    /// failure.
    let stage: String
    let message: String
    let line: Int?
    let column: Int?
}

/// One filter that passed every check (`RcFilter`). Immutable: read it from any thread.
final class ReelFilter {
    /// The header's `RC_FILTER_MAX_BYTES`, the longest file the check reads.
    static let maxBytes = Int(RC_FILTER_MAX_BYTES)
    private let handle: OpaquePointer

    private init(handle: OpaquePointer) { self.handle = handle }
    deinit { rc_filter_free(handle) }

    /// Checks one file's bytes; empty `Data` is the empty file. Throws `FilterRefusal`, nothing
    /// else. Up to seconds on a hostile file, so never on the main thread for a file of a
    /// person's.
    static func compile(_ text: Data) throws -> ReelFilter {
        var diag: UnsafeMutablePointer<CChar>? = nil
        let made = withByteBuffer(text) { rc_filter_compile($0, $1, &diag) }
        let said = takeString(diag)
        guard let handle = made else { throw refusal(said) }
        return ReelFilter(handle: handle)
    }

    /// The description, its keys in the crate's order (`filter/src/describe.rs`).
    func describeJSON() -> String {
        takeString(rc_filter_describe(handle)) ?? "{}"
    }

    /// The only text of a filter's that may be given to Metal (spec §11 WF-9).
    func metal() -> String {
        takeString(rc_filter_metal(handle)) ?? ""
    }

    private static func refusal(_ json: String?) -> FilterRefusal {
        guard let json = json,
              let refusal = ReelJSON.decode(FilterRefusal.self, from: json)
        else {
            return FilterRefusal(
                stage: "internal",
                message: "this filter could not be checked: the check gave no reason",
                line: nil, column: nil)
        }
        return refusal
    }
}
