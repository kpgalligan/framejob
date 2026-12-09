import AppKit

#if FRAMEJOB_DEV_TOOLS
// The timeline's demo targets (spec §11 FV-13, FV-14): a clip, a clip's edge, a point on a
// track at a time, the ruler, the playhead and an action band. Every point is
// `TimelineLayout`'s, in the content view's space, and every check is
// `TimelineContentView.hit(at:)`, the hit a press there gets.

/// A clip named by a step (FV-13): its shown name or whole id, the track it is on, and which of
/// the matches in start order.
struct DemoClipRef {
    enum Name { case text(String), id(UInt32) }
    enum Track { case name(String), index(Int) }

    static let keys: Set<String> = ["clip", "track", "nth"]

    let clip: Name
    let track: Track?
    let nth: Int?

    /// The clip, track and nth keys of `object`; any other key is the caller's to check.
    static func parse(_ object: [String: Any], step: Int, kind: String) throws -> DemoClipRef {
        let clip: Name
        switch object["clip"] {
        case let text as String where !text.isEmpty: clip = .text(text)
        case let number as NSNumber where DemoArgs.whole(number) != nil:
            clip = .id(UInt32(clamping: DemoArgs.whole(number) ?? 0))
        default:
            throw DemoDriverError(message: "Step \(step): \(kind) needs clip, a clip's shown name "
                + "or its whole id.")
        }
        var track: Track?
        switch object["track"] {
        case nil: break
        case let text as String where !text.isEmpty: track = .name(text)
        case let number as NSNumber where DemoArgs.whole(number) != nil:
            track = .index(DemoArgs.whole(number) ?? 0)
        default:
            throw DemoDriverError(message: "Step \(step): track is a track's name or its index, 0 "
                + "the back-most.")
        }
        return DemoClipRef(clip: clip, track: track,
                           nth: try DemoArgs.nth(object["nth"], step: step))
    }

    /// The clip as the step names it, for a sentence.
    var name: String {
        switch clip {
        case .text(let text): return text
        case .id(let id): return "clip \(id)"
        }
    }

    var label: String {
        var text = name
        switch track {
        case .name(let track)?: text += " on track \(track)"
        case .index(let index)?: text += " on track \(index)"
        case nil: break
        }
        return nth.map { text + " (nth \($0))" } ?? text
    }

    /// The clip it names in `snapshot`, nil when none does; two matches with no `nth` throw.
    func find(in snapshot: ProjectSnapshot) throws -> ClipSnapshot? {
        var matches = snapshot.clips.filter { candidate in
            switch clip {
            case .text(let text): return snapshot.name(of: candidate) == text
            case .id(let id): return candidate.id == id
            }
        }
        if let track {
            let index: Int?
            switch track {
            case .name(let name): index = snapshot.tracks.firstIndex { $0.name == name }
            case .index(let wanted): index = snapshot.tracks.indices.contains(wanted) ? wanted : nil
            }
            guard let index else { return nil }
            matches = matches.filter { $0.track == snapshot.tracks[index].id }
        }
        matches.sort { ($0.start, $0.id) < ($1.start, $1.id) }
        if let nth { return matches.indices.contains(nth) ? matches[nth] : nil }
        guard matches.count <= 1 else {
            throw DemoDriverError(message: "\(matches.count) clips are named \(name); add track "
                + "or nth.")
        }
        return matches.first
    }
}

/// The timeline's view and its own arithmetic, for every timeline kind.
enum DemoTimeline {
    static func content(_ views: [NSView]) -> (TimelineContentView, TimelineView)? {
        for view in views {
            if let content = view as? TimelineContentView, let owner = content.timeline,
               !content.visibleRect.isEmpty { return (content, owner) }
        }
        return nil
    }

    /// The display row of model track `index` (spec §4.4: the front-most on top).
    static func row(ofTrackIndex index: Int, _ owner: TimelineView) -> Int {
        owner.layout.row(forTrackIndex: index)
    }

    static func rect(of clip: ClipSnapshot, _ owner: TimelineView) -> CGRect? {
        guard let index = owner.snapshot.trackIndex(of: clip.track) else { return nil }
        return owner.layout.clipRect(clip, row: row(ofTrackIndex: index, owner))
    }

    /// The middle of a clip's name strip, the band above its content.
    static func stripY(_ rect: CGRect) -> CGFloat {
        (rect.minY + TimelineContentView.contentRect(rect).minY) / 2
    }

    /// The hit for a content-space point, or nil when it is not on screen: outside the visible
    /// content, left of the header column, or (for a `lane` point) above the ruler's bottom.
    static func hit(_ point: CGPoint, lane: Bool, _ content: TimelineContentView,
                    _ owner: TimelineView, window: NSWindow, detail: String)
        -> DemoDriverTargets.Hit? {
        guard content.visibleRect.contains(point),
              point.x >= owner.pinnedX + TimelineLayout.headerWidth,
              !lane || point.y >= owner.pinnedY + TimelineLayout.rulerHeight
        else { return nil }
        return DemoDriverTargets.Hit(
            window: window, point: content.convert(point, to: nil),
            detail: "TimelineContentView \(detail), \(Double(owner.layout.zoom)) pt a second",
            view: content)
    }

    /// What a press there gets, for a sentence.
    static func describe(_ hit: TimelineHit) -> String {
        switch hit {
        case .clip(let id): return "clip \(id)"
        case .clipEdge(let id, let edge): return "clip \(id)'s \(edge) edge"
        case .fade(let id, let edge): return "clip \(id)'s \(edge) fade handle"
        case .volumeLine(let id, _): return "clip \(id)'s volume line"
        case .action(let clip, let action): return "action \(action) of clip \(clip)"
        case .actionEdge(let clip, let action, let edge):
            return "the \(edge) edge of action \(action) of clip \(clip)"
        case .ruler(let time):
            return "the ruler at \(DemoArgs.seconds(Double(time) / Double(ReelTime.perSecond))) s"
        case .marker(let id): return "marker \(id)"
        case .lane(let row, _): return "the empty lane in row \(row)"
        default: return "\(hit)"
        }
    }

    /// A ruler point at `time`, checked `.ruler`: a marker there throws.
    static func ruler(_ time: Ticks, _ views: [NSView], window: NSWindow, what: String) throws
        -> DemoDriverTargets.Hit? {
        guard let (content, owner) = content(views) else { return nil }
        let point = CGPoint(x: owner.layout.x(for: time),
                            y: owner.pinnedY + TimelineLayout.rulerHeight / 2)
        guard let hit = hit(point, lane: false, content, owner, window: window, detail: what)
        else { return nil }
        let seconds = DemoArgs.seconds(Double(time) / Double(ReelTime.perSecond))
        switch content.hit(at: point) {
        case .ruler: return hit
        case .marker:
            throw DemoDriverError(message: "A marker sits on the ruler at \(seconds) s.")
        case let other:
            throw DemoDriverError(message: "The ruler at \(seconds) s is not the ruler there: "
                + "the timeline answers \(describe(other)).")
        }
    }
}

/// `{"clip": name | id, "track"?, "nth"?, "at"?: 0…1}`: along the clip's name strip.
struct DemoClipTarget: DemoTargetKind {
    let ref: DemoClipRef
    let at: Double

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        var object = siblings
        object["clip"] = raw
        var at = 0.5
        if let given = siblings["at"] {
            guard let value = DemoArgs.number(given), (0...1).contains(value) else {
                throw DemoDriverError(message: "Step \(step): at is a fraction 0…1 along the clip; "
                    + "the ends are kept clear of its trim edges.")
            }
            at = value
        }
        return DemoClipTarget(ref: try DemoClipRef.parse(object, step: step, kind: "clip"), at: at)
    }

    var label: String { "the clip \(ref.label)" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (content, owner) = DemoTimeline.content(views),
              let clip = try ref.find(in: owner.snapshot),
              let rect = DemoTimeline.rect(of: clip, owner)
        else { return nil }
        var x = rect.minX + CGFloat(at) * rect.width
        if rect.width > TimelineLayout.edgeGrab * 3 {  // clear of the trim zones (FV-33)
            let grab = TimelineLayout.edgeGrab + 1
            x = min(max(x, rect.minX + grab), rect.maxX - grab)
        }
        let point = CGPoint(x: x, y: DemoTimeline.stripY(rect))
        guard let hit = DemoTimeline.hit(point, lane: true, content, owner, window: window,
                                         detail: "clip \(clip.id) at \(at)")
        else { return nil }
        let answer = content.hit(at: point)
        guard answer == .clip(clip.id) else {
            throw DemoDriverError(message: "\(ref.name) is not grabbable there: the timeline "
                + "answers \(DemoTimeline.describe(answer)).")
        }
        return hit
    }
}

/// `{"edge": {clip ref, "side": "start" | "end"}}`: 3 pt inside that end of the clip.
struct DemoEdgeTarget: DemoTargetKind {
    let ref: DemoClipRef
    let side: TimelineEdge

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let object = try DemoArgs.object(raw, step: step, kind: "edge",
                                         reads: DemoClipRef.keys.union(["side"]))
        guard let side = try DemoArgs.edge(object["side"], step: step, name: "side") else {
            throw DemoDriverError(message: "Step \(step): side is start or end.")
        }
        return DemoEdgeTarget(ref: try DemoClipRef.parse(object, step: step, kind: "edge"),
                              side: side)
    }

    var label: String { "the \(side) edge of \(ref.label)" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (content, owner) = DemoTimeline.content(views),
              let clip = try ref.find(in: owner.snapshot),
              let rect = DemoTimeline.rect(of: clip, owner)
        else { return nil }
        let point = CGPoint(x: side == .start ? rect.minX + 3 : rect.maxX - 3,
                            y: DemoTimeline.stripY(rect))
        guard let hit = DemoTimeline.hit(point, lane: true, content, owner, window: window,
                                         detail: "clip \(clip.id)'s \(side) edge")
        else { return nil }
        let answer = content.hit(at: point)
        guard answer == .clipEdge(clip.id, side) else {
            throw DemoDriverError(message: "\(ref.name)'s \(side) edge is not grabbable there: the "
                + "timeline answers \(DemoTimeline.describe(answer)) (the clip is "
                + "\(Int(rect.width.rounded())) pt wide).")
        }
        return hit
    }
}

/// `{"timeline": {"time": s, "track": name | index}}`: a point on a track at a time, unchecked.
struct DemoTimelineTarget: DemoTargetKind {
    let time: Double
    let track: DemoClipRef.Track

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let object = try DemoArgs.object(raw, step: step, kind: "timeline",
                                         reads: ["time", "track"])
        guard let time = DemoArgs.number(object["time"]), time >= 0 else {
            throw DemoDriverError(message: "Step \(step): timeline's time is seconds from 0.")
        }
        guard let given = object["track"],
              let track = try DemoClipRef.parse(["clip": "-", "track": given], step: step,
                                                kind: "timeline").track
        else {
            throw DemoDriverError(message: "Step \(step): timeline needs track, a track's name or "
                + "its index, 0 the back-most.")
        }
        return DemoTimelineTarget(time: time, track: track)
    }

    var label: String {
        switch track {
        case .name(let name): return "track \(name) at \(DemoArgs.seconds(time)) s"
        case .index(let index): return "track \(index) at \(DemoArgs.seconds(time)) s"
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
        guard let index else { return nil }
        let layout = owner.layout
        let row = DemoTimeline.row(ofTrackIndex: index, owner)
        let point = CGPoint(x: layout.x(for: TimelineLayout.ticks(fromSeconds: time)),
                            y: layout.rowRect(row, width: layout.contentWidth).midY)
        return DemoTimeline.hit(point, lane: true, content, owner, window: window,
                                detail: "\(label), where the timeline answers "
                                    + DemoTimeline.describe(content.hit(at: point)))
    }
}

/// `{"ruler": s}`: the ruler at that time, checked `.ruler`.
struct DemoRulerTarget: DemoTargetKind {
    let time: Double

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard let time = DemoArgs.number(raw), time >= 0 else {
            throw DemoDriverError(message: "Step \(step): ruler is seconds from 0.")
        }
        return DemoRulerTarget(time: time)
    }

    var label: String { "the ruler at \(DemoArgs.seconds(time)) s" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        try DemoTimeline.ruler(TimelineLayout.ticks(fromSeconds: time), views, window: window,
                               what: "ruler at \(DemoArgs.seconds(time)) s")
    }
}

/// `{"playhead": true}`: the ruler under the playhead's head, for a scrub.
struct DemoPlayheadTarget: DemoTargetKind {
    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        guard raw as? Bool == true else {
            throw DemoDriverError(message: "Step \(step): playhead is true.")
        }
        return DemoPlayheadTarget()
    }

    var label: String { "the playhead" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (_, owner) = DemoTimeline.content(views) else { return nil }
        let at = owner.playhead
        return try DemoTimeline.ruler(at, views, window: window, what: "playhead at "
            + DemoArgs.seconds(Double(at) / Double(ReelTime.perSecond)) + " s")
    }
}

/// `{"action": {clip ref, "number": 1…, "edge"?}}`: an action's band on the clip's action lane,
/// its middle or 2 pt inside that end.
struct DemoActionTarget: DemoTargetKind {
    let ref: DemoClipRef
    let number: Int
    let edge: TimelineEdge?

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let object = try DemoArgs.object(raw, step: step, kind: "action",
                                         reads: DemoClipRef.keys.union(["number", "edge"]))
        guard let given = object["number"] as? NSNumber, let number = DemoArgs.whole(given),
              number >= 1
        else {
            throw DemoDriverError(message: "Step \(step): action's number is 1 or more, as the "
                + "lane numbers its bands.")
        }
        return DemoActionTarget(ref: try DemoClipRef.parse(object, step: step, kind: "action"),
                                number: number,
                                edge: try DemoArgs.edge(object["edge"], step: step, name: "edge"))
    }

    var label: String {
        (edge.map { "the \($0) edge of " } ?? "") + "action \(number) of \(ref.label)"
    }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (content, owner) = DemoTimeline.content(views),
              let clip = try ref.find(in: owner.snapshot),
              let rect = DemoTimeline.rect(of: clip, owner)
        else { return nil }
        let ordered = ActionBands.ordered(clip)
        guard ordered.indices.contains(number - 1) else { return nil }
        let action = ordered[number - 1]
        let lane = TimelineContentView.actionLane(
            content: TimelineContentView.contentRect(rect), sizeIndex: owner.trackHeightIndex)
        let band = TimelineContentView.bandRect(action, clip: clip, lane: lane,
                                                layout: owner.layout)
        let x: CGFloat
        switch edge {
        case .start?: x = band.minX + 2
        case .end?: x = band.maxX - 2
        case nil: x = band.midX
        }
        let point = CGPoint(x: x, y: band.midY)
        guard let hit = DemoTimeline.hit(point, lane: true, content, owner, window: window,
                                         detail: label)
        else { return nil }
        let wanted: TimelineHit = edge.map { .actionEdge(clip: clip.id, action: action.id, $0) }
            ?? .action(clip: clip.id, action: action.id)
        let answer = content.hit(at: point)
        guard answer == wanted else {
            throw DemoDriverError(message: "\(label) is not grabbable there: the timeline answers "
                + "\(DemoTimeline.describe(answer)) (the band is \(Int(band.width.rounded())) pt "
                + "wide).")
        }
        return hit
    }
}
#endif
