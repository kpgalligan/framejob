import AppKit

#if FRAMEJOB_DEV_TOOLS
// The timeline's bands beside its lanes as demo targets (spec §11 FV-48): a marker's flag on the
// ruler band (or, with `field`, its name field in the Document tab) and a switch in a track's
// header. As FV-14's, every point is `TimelineLayout`'s, in the content view's space, and every
// check is `TimelineContentView.hit(at:)`, the hit a press there gets.

/// `{"marker": name | id, "field"?: "name"}`: the marker's flag, or its Document-tab name field.
struct DemoMarkerTarget: DemoTargetKind {
    enum Name { case text(String), id(UInt32) }

    let marker: Name
    let field: Bool

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let marker: Name
        switch raw {
        case let text as String where !text.isEmpty: marker = .text(text)
        case let number as NSNumber where DemoArgs.whole(number) != nil:
            marker = .id(UInt32(clamping: DemoArgs.whole(number) ?? 0))
        default:
            throw DemoDriverError(message: "Step \(step): marker is a marker's name or its whole "
                + "id.")
        }
        var field = false
        if let given = siblings["field"] {
            guard given as? String == "name" else {
                throw DemoDriverError(message: "Step \(step): field is name, the Document tab's "
                    + "name field for the marker.")
            }
            field = true
        }
        return DemoMarkerTarget(marker: marker, field: field)
    }

    /// The marker as the step names it, for a sentence.
    var name: String {
        switch marker {
        case .text(let text): return text
        case .id(let id): return "\(id)"
        }
    }

    var label: String { "the marker \(name)'s " + (field ? "name field" : "flag") }

    /// The marker it names in `snapshot`, nil when none does; two of its name throw.
    func find(in snapshot: ProjectSnapshot) throws -> MarkerSnapshot? {
        let matches = snapshot.markers.filter { candidate in
            switch marker {
            case .text(let text): return candidate.name == text
            case .id(let id): return candidate.id == id
            }
        }
        guard matches.count <= 1 else {
            throw DemoDriverError(message: "\(matches.count) markers are named \(name); name one "
                + "by its id.")
        }
        return matches.first
    }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (content, owner) = DemoTimeline.content(views),
              let found = try find(in: owner.snapshot)
        else { return nil }
        if field { return nameField(found.id, among: views, in: window) }
        let point = CGPoint(x: owner.layout.x(for: found.time) + 3, y: owner.pinnedY + 6)
        guard let hit = DemoTimeline.hit(point, lane: false, content, owner, window: window,
                                         detail: "marker \(found.id)'s flag")
        else { return nil }
        let answer = content.hit(at: point)
        guard answer == .marker(found.id) else {
            throw DemoDriverError(message: "\(label) is not grabbable there: the timeline answers "
                + "\(DemoTimeline.describe(answer)).")
        }
        return hit
    }

    /// The centre of the Document tab's name field for marker `id`, when its middle shows.
    private func nameField(_ id: UInt32, among views: [NSView], in window: NSWindow)
        -> DemoDriverTargets.Hit? {
        let wanted = "doc.marker.\(id).name"
        guard let view = views.first(where: {
            DemoDriverTargets.matches($0, wanted) && !$0.visibleRect.isEmpty
        }) else { return nil }
        // Only a field whose middle shows: one at the inspector's fold gets no click.
        guard view.visibleRect.contains(CGPoint(x: view.bounds.midX, y: view.bounds.midY)) else {
            return nil
        }
        return DemoDriverTargets.center(view, window)
    }
}

/// `{"header": {"track": name | index, "switch": "hide" | "mute" | "lock" | "solo" | "mix"}}`:
/// the middle of that switch in the track's header.
struct DemoHeaderTarget: DemoTargetKind {
    let track: DemoClipRef.Track
    let button: TimelineHeaderButton

    /// The switches as a step names them, in the header's order.
    static let switches: [(name: String, button: TimelineHeaderButton)] = [
        ("hide", .hidden), ("mute", .muted), ("lock", .locked), ("solo", .solo), ("mix", .mix),
    ]

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let object = try DemoArgs.object(raw, step: step, kind: "header",
                                         reads: ["track", "switch"])
        guard let given = object["track"],
              let track = try DemoClipRef.parse(["clip": "-", "track": given], step: step,
                                                kind: "header").track
        else {
            throw DemoDriverError(message: "Step \(step): header needs track, a track's name or "
                + "its index, 0 the back-most.")
        }
        guard let name = object["switch"] as? String,
              let button = switches.first(where: { $0.name == name })?.button
        else {
            throw DemoDriverError(message: "Step \(step): switch is hide, mute, lock, solo or mix.")
        }
        return DemoHeaderTarget(track: track, button: button)
    }

    var label: String {
        let name = Self.switches.first { $0.button == button }?.name ?? "\(button)"
        switch track {
        case .name(let track): return "the \(name) switch of track \(track)"
        case .index(let index): return "the \(name) switch of track \(index)"
        }
    }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (content, owner) = DemoTimeline.content(views) else { return nil }
        let tracks = owner.snapshot.tracks
        let index: Int?
        switch track {
        case .name(let name): index = tracks.firstIndex { $0.name == name }
        case .index(let wanted): index = tracks.indices.contains(wanted) ? wanted : nil
        }
        guard let index,
              let position = Self.switches.firstIndex(where: { $0.button == button })
        else { return nil }
        let layout = owner.layout
        let row = layout.row(forTrackIndex: index)
        let rect = TimelineHeaderView.buttonRect(position, height: layout.trackHeight(row: row))
        let point = CGPoint(x: owner.pinnedX + rect.midX, y: layout.rowTop(row) + rect.midY)
        guard content.visibleRect.contains(point),
              point.y >= owner.pinnedY + TimelineLayout.rulerHeight
        else { return nil }
        let answer = content.hit(at: point)
        guard answer == .headerButton(row: row, button: button) else {
            throw DemoDriverError(message: "\(label) is not grabbable there: the timeline answers "
                + "\(DemoTimeline.describe(answer)).")
        }
        return DemoDriverTargets.Hit(
            window: window, point: content.convert(point, to: nil),
            detail: "TimelineContentView \(label), row \(row)", view: content)
    }
}
#endif
