import AppKit

#if FRAMEJOB_DEV_TOOLS
// The content's demo targets (spec §11 FV-13, FV-17): a media row, whose drag is drawn and lands
// as the pane's own drop, and a transcript word, checked by the view's own token hit test.

/// `{"media": name, "nth"?}`: the center of the visible media row of that name. A drag from it
/// is drawn, never posted: the press is the row's selection and the landing the pane's drop at
/// the end's place, on a timeline track or the canvas. A `choose` on it picks from the row's own
/// context menu, never shown (spec §11 FV-62).
struct DemoMediaTarget: DemoDrawnDrag, DemoRowMenu {
    let name: String
    let nth: Int?

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard let name = raw as? String, !name.isEmpty else {
            throw DemoDriverError(message: "Step \(step): media is a media row's name.")
        }
        return DemoMediaTarget(name: name, nth: try DemoArgs.nth(siblings["nth"], step: step))
    }

    var label: String { "the media row \(name)" + (nth.map { " (nth \($0))" } ?? "") }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        let rows = views.compactMap { $0 as? MediaRowView }
            .filter { $0.demoName == name && !$0.visibleRect.isEmpty }
        let row: MediaRowView
        if let nth {
            guard rows.indices.contains(nth) else { return nil }
            row = rows[nth]
        } else {
            guard rows.count <= 1 else {
                throw DemoDriverError(message: "\(rows.count) media rows are named \(name); add "
                    + "nth.")
            }
            guard let only = rows.first else { return nil }
            row = only
        }
        return DemoDriverTargets.center(row, window).map {
            var hit = $0
            hit.detail += ", media \(row.demoMedia)"
            return hit
        }
    }

    func menu(at hit: DemoDriverTargets.Hit) -> NSMenu? {
        (hit.view as? MediaRowView)?.demoMenu()
    }

    func landing(from start: DemoDriverTargets.Hit, at end: DemoDriverTargets.Hit,
                 flags: NSEvent.ModifierFlags) throws -> (press: () -> Void, land: () -> Bool)? {
        guard let row = start.view as? MediaRowView else { return nil }
        guard row.demoDrags else {
            throw DemoDriverError(message: "\(name) is a LUT: it is not dragged, it is applied to "
                + "a clip as a look.")
        }
        var destination: NSView?
        var target: MediaDropTarget?
        var view = end.view
        while let current = view, target == nil {
            if let timeline = current as? TimelineView {
                guard let dropped = timeline.mediaDropTarget(atWindowPoint: end.point, flags: flags)
                else { return nil }
                (destination, target) = (timeline, dropped)
            } else if let canvas = current as? PreviewCanvasView {
                (destination, target) = (canvas, .canvas)
            }
            view = current.superview
        }
        guard let destination, let target else { return nil }
        return (press: { [weak row] in row?.demoSelect() },
                land: { [weak row, weak destination] in
                    guard let row, let destination else { return false }
                    return row.demoDrop(on: destination, target: target)
                })
    }
}

/// `{"word": text, "nth"?}`: the middle of the first line rect of the transcript token whose
/// text is `text`, ignoring case and outer punctuation, checked `tokenIndex(at:)`.
struct DemoWordTarget: DemoTargetKind {
    let text: String
    let nth: Int?

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard let text = raw as? String, !Self.plain(text).isEmpty else {
            throw DemoDriverError(message: "Step \(step): word is a transcript word.")
        }
        return DemoWordTarget(text: text, nth: try DemoArgs.nth(siblings["nth"], step: step))
    }

    static func plain(_ text: String) -> String {
        text.trimmingCharacters(in: .punctuationCharacters.union(.whitespacesAndNewlines))
            .lowercased()
    }

    var label: String { "the word \(text)" + (nth.map { " (nth \($0))" } ?? "") }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let view = views.lazy.compactMap({ $0 as? TranscriptView })
            .first(where: { !$0.visibleRect.isEmpty })
        else { return nil }
        let wanted = Self.plain(text)
        let tokens = view.model.tokens
        let matches = tokens.indices.filter { Self.plain(tokens[$0].word.text) == wanted }
        let index: Int
        if let nth {
            guard matches.indices.contains(nth) else { return nil }
            index = matches[nth]
        } else {
            guard matches.count <= 1 else {
                throw DemoDriverError(message: "\(matches.count) transcript words read \(text); "
                    + "add nth.")
            }
            guard let only = matches.first else { return nil }
            index = only
        }
        guard let rect = view.rects(forToken: index).first else { return nil }
        let point = NSPoint(x: rect.midX, y: rect.midY)
        guard view.visibleRect.contains(point) else { return nil }
        let answer = view.tokenIndex(at: point)
        guard answer == index else {
            throw DemoDriverError(message: "The word \(text) is not where the transcript finds "
                + "it: token \(index) is drawn there, and a press answers "
                + (answer.map { "token \($0)" } ?? "no token") + ".")
        }
        return DemoDriverTargets.Hit(window: window, point: view.convert(point, to: nil),
                                     detail: "TranscriptView token \(index)", view: view)
    }
}
#endif
