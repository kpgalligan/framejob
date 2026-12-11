import AppKit

#if FRAMEJOB_DEV_TOOLS
// Where a `scroll` step moves its scroll view to (spec §11 FV-61), off screen as well as on, and
// the kinds whose `choose` picks from a row's own menu (FV-62). The timeline's places are
// `TimelineLayout`'s, in the content view's space, with no on-screen check and no hit test: the
// step brings the point on screen, and the step after it checks what is there.

/// A scroll target's place: `view` is inside the scroll view that moves; `rect` is in `view`'s
/// space; `x` and `y` are the axes that move; `lead` is what the rect's left and top land past.
struct DemoScrollPlace {
    let view: NSView
    let rect: CGRect
    let x: Bool
    let y: Bool
    let lead: CGSize

    /// A view in a list: its top 8 pt under the visible top, the list moved vertically only.
    static func listed(_ view: NSView) -> DemoScrollPlace {
        DemoScrollPlace(view: view, rect: view.bounds, x: false, y: true,
                        lead: CGSize(width: 0, height: 8))
    }

    /// A point of the timeline's content (nil: that axis stays): 24 pt right of the header
    /// column and 8 pt below the ruler, both of which the timeline pins in place.
    static func timeline(_ content: TimelineContentView, x: CGFloat?, y: CGFloat?)
        -> DemoScrollPlace {
        DemoScrollPlace(view: content, rect: CGRect(x: x ?? 0, y: y ?? 0, width: 0, height: 0),
                        x: x != nil, y: y != nil,
                        lead: CGSize(width: TimelineLayout.headerWidth + 24,
                                     height: TimelineLayout.rulerHeight + 8))
    }
}

/// A kind that answers its own scroll place, whether or not it shows (FV-61); nil while it
/// names nothing in the window.
protocol DemoScrollKind: DemoTargetKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace?
}

/// A kind whose `choose` picks from its row's own context menu, which is never shown (FV-62).
protocol DemoRowMenu: DemoTargetKind {
    func menu(at hit: DemoDriverTargets.Hit) -> NSMenu?
}

// MARK: - The inspector's kinds

extension DemoSectionTarget: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        Self.section(name, among: views, showing: false).map { .listed($0.header) }
    }
}

extension DemoSectionScope: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let found = DemoSectionTarget.section(section, among: views, showing: false),
              found.isExpanded
        else { return nil }
        let inside = views.filter { $0.isDescendant(of: found) }
        return try DemoDriverTargets.view(for: inner, among: inside, showing: false)
            .map { .listed($0) }
    }
}

extension DemoLookTarget: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        views.lazy.compactMap { $0 as? LookTileButton }
            .first { $0.accessibilityLabel() == name }.map { .listed($0) }
    }
}

// MARK: - The timeline's kinds

extension DemoTimeline {
    /// The top of the display row a clip's track is drawn in.
    static func rowTop(of clip: ClipSnapshot, _ owner: TimelineView) -> CGFloat? {
        guard let index = owner.snapshot.trackIndex(of: clip.track) else { return nil }
        return owner.layout.rowTop(row(ofTrackIndex: index, owner))
    }

    /// The model index of the track a step names, nil when there is none.
    static func trackIndex(_ track: DemoClipRef.Track, _ owner: TimelineView) -> Int? {
        let tracks = owner.snapshot.tracks
        switch track {
        case .name(let name): return tracks.firstIndex { $0.name == name }
        case .index(let wanted): return tracks.indices.contains(wanted) ? wanted : nil
        }
    }
}

extension DemoClipTarget: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views),
              let clip = try ref.find(in: owner.snapshot),
              let rect = DemoTimeline.rect(of: clip, owner),
              let top = DemoTimeline.rowTop(of: clip, owner)
        else { return nil }
        return .timeline(content, x: x(along: rect), y: top)
    }
}

extension DemoEdgeTarget: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views),
              let clip = try ref.find(in: owner.snapshot),
              let rect = DemoTimeline.rect(of: clip, owner),
              let top = DemoTimeline.rowTop(of: clip, owner)
        else { return nil }
        return .timeline(content, x: side == .start ? rect.minX + 3 : rect.maxX - 3, y: top)
    }
}

extension DemoTimelineTarget: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views),
              let index = DemoTimeline.trackIndex(track, owner)
        else { return nil }
        let layout = owner.layout
        return .timeline(content, x: layout.x(for: TimelineLayout.ticks(fromSeconds: time)),
                         y: layout.rowTop(DemoTimeline.row(ofTrackIndex: index, owner)))
    }
}

extension DemoRulerTarget: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views) else { return nil }
        return .timeline(content, x: owner.layout.x(for: TimelineLayout.ticks(fromSeconds: time)),
                         y: nil)
    }
}

extension DemoPlayheadTarget: DemoScrollKind {
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views) else { return nil }
        return .timeline(content, x: owner.layout.x(for: owner.playhead), y: nil)
    }
}

extension DemoActionTarget: DemoScrollKind {
    /// The action numbered so on the clip's action lane and its band in content space; nil when
    /// the lane has no such band.
    func band(of clip: ClipSnapshot, in rect: CGRect, _ owner: TimelineView)
        -> (action: ActionSnapshot, band: CGRect)? {
        let ordered = ActionBands.ordered(clip)
        guard ordered.indices.contains(number - 1) else { return nil }
        let action = ordered[number - 1]
        let lane = TimelineContentView.actionLane(
            content: TimelineContentView.contentRect(rect), sizeIndex: owner.trackHeightIndex)
        return (action, TimelineContentView.bandRect(action, clip: clip, lane: lane,
                                                     layout: owner.layout))
    }

    /// The band's middle, or 2 pt inside the end the step names.
    func x(in band: CGRect) -> CGFloat {
        switch edge {
        case .start?: return band.minX + 2
        case .end?: return band.maxX - 2
        case nil: return band.midX
        }
    }

    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views),
              let clip = try ref.find(in: owner.snapshot),
              let rect = DemoTimeline.rect(of: clip, owner),
              let top = DemoTimeline.rowTop(of: clip, owner),
              let (_, band) = band(of: clip, in: rect, owner)
        else { return nil }
        return .timeline(content, x: x(in: band), y: top)
    }
}

extension DemoMarkerTarget: DemoScrollKind {
    /// The flag's x on the ruler, which the timeline pins vertically; with `field`, the
    /// Document tab's name field, whether or not its centre shows.
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views),
              let found = try find(in: owner.snapshot)
        else { return nil }
        if field {
            let wanted = "doc.marker.\(found.id).name"
            return views.first { DemoDriverTargets.matches($0, wanted) }.map { .listed($0) }
        }
        return .timeline(content, x: owner.layout.x(for: found.time) + 3, y: nil)
    }
}

extension DemoHeaderTarget: DemoScrollKind {
    /// The track's row; the header column is pinned horizontally.
    func scrollPlace(among views: [NSView], in window: NSWindow) throws -> DemoScrollPlace? {
        guard let (content, owner) = DemoTimeline.content(views),
              let index = DemoTimeline.trackIndex(track, owner)
        else { return nil }
        return .timeline(content, x: nil,
                         y: owner.layout.rowTop(owner.layout.row(forTrackIndex: index)))
    }
}
#endif
