import AppKit

// MARK: - What a press landed on

/// Which end of a clip a gesture grabbed.
enum TimelineEdge: Equatable {
    case start
    case end
}

/// The five switches in a track header (spec §4.4): eye, speaker, lock,
/// — since format version 3 — the headphones that solo the track's audio
/// (its text fallback is S, as H/M/L are the other three's), and — since
/// format version 35 — the sliders that open the track's Volume and Pan
/// popover (fallback V, spec §11 AU-105), lit when either is not its default.
enum TimelineHeaderButton: Equatable {
    case hidden
    case muted
    case locked
    case solo
    case mix
}

/// What is under the pointer. `TimelineContentView` computes exactly one of
/// these from the layout and then hands it to the session that owns that
/// kind of drag — so "what did I grab" is decided once, in one function,
/// instead of being re-derived by every mouse handler.
enum TimelineHit: Equatable {
    /// Empty ruler: a scrub.
    case ruler(Ticks)
    case marker(UInt32)
    /// The square where the header column and the ruler cross — inert.
    case corner
    /// The same square while a nest is open, where it carries the breadcrumb
    /// out (road map 2's phase 9). A separate case rather than a flag on
    /// `corner`, so `beginGesture`'s `case .none, .corner: break` keeps
    /// meaning exactly what it says and the click is swallowed in the one
    /// state where there is nothing to go back to.
    case breadcrumb(level: Int)
    case header(row: Int)
    case headerButton(row: Int, button: TimelineHeaderButton)
    case clip(UInt32)
    case clipEdge(UInt32, TimelineEdge)
    case fade(UInt32, TimelineEdge)
    /// An action band in the clip's action lane (`TimelineActionBands.swift`):
    /// selects the clip and the action.
    case action(clip: UInt32, action: UInt32)
    /// One of a band's two grips, its outer 5 pt (`ActionBands.gripEdge`):
    /// selects the clip and the action, then resizes that end (spec §11
    /// CI-11). A band 15 pt wide or less has none and is all `.action`.
    case actionEdge(clip: UInt32, action: UInt32, TimelineEdge)
    /// The clip's volume line (`TimelineView+VolumeLine.swift`, spec §11
    /// AU-84): the clip and the project time of the press.
    case volumeLine(UInt32, Ticks)
    /// Empty lane: a marquee. The row is for the double-click, which closes
    /// the gap it landed in.
    case lane(row: Int, time: Ticks)
    /// Empty space ABOVE the first lane or BELOW the last, right of the
    /// header column: a marquee too. With two tracks most of the pane is
    /// this — the place a person naturally starts a band — and a press here
    /// once answered `.none` and did nothing. It names no row, so a
    /// double-click here closes no gap.
    case outside
    /// Nothing: the header column under the last lane, or a content view
    /// with no owner.
    case none
}

// MARK: - Snapping

/// Spec §4.4's snapping, as one value a gesture can consult.
///
/// Candidates are the core's (`ReelProject.snapCandidates(excluding:)` —
/// every other clip's edges and the markers) plus the playhead and the
/// in/out points, which the core does not know about because they are view
/// state. `enabled` folds together the N toggle and the ⌘ suppression, so a
/// session never has to look at modifier flags itself.
struct TimelineSnapper {
    let fps: Fps
    let candidates: [Ticks]
    /// Radius in ticks — `TimelineLayout.snapThreshold`, i.e. 8 points.
    let threshold: Ticks
    let enabled: Bool

    /// The time to actually use, and the guide to draw (nil when nothing
    /// was snapped). A candidate is already on the frame grid, so only the
    /// unsnapped case needs `snapToFrame` — but every tick that reaches an
    /// op leaves here on the grid either way (spec §6).
    func resolve(_ time: Ticks) -> (time: Ticks, guide: Ticks?) {
        guard enabled else { return (ReelTime.snapToFrame(time, fps: fps), nil) }
        let (resolved, snapped) = ReelSnap.resolve(candidates, time, threshold: threshold)
        if snapped { return (resolved, resolved) }
        return (ReelTime.snapToFrame(time, fps: fps), nil)
    }

    /// `resolve` for an edge that began at `own`: back at that edge's frame is
    /// back at the edge, which at a rate whose frame is no whole number of
    /// ticks may be a tick off the grid (spec §11 #722).
    func resolve(_ time: Ticks, own: Ticks) -> (time: Ticks, guide: Ticks?) {
        let resolved = resolve(time)
        return resolved.time == ReelTime.snapToFrame(own, fps: fps)
            ? (own, resolved.guide) : resolved
    }

    /// The candidate list for a gesture that must not snap to the very clips
    /// it is moving. `core` comes from `snapCandidates(excluding:)`.
    static func candidates(
        core: [Ticks], playhead: Ticks, range: (start: Ticks, end: Ticks)?
    ) -> [Ticks] {
        var all = core
        all.append(playhead)
        if let range = range {
            all.append(range.start)
            all.append(range.end)
        }
        return Array(Set(all)).sorted()
    }
}

// MARK: - Clip drag

/// Moving clips in time and across tracks (spec §4.4, §6 `move_clip`).
///
/// The preview *is* the edit: every tick calls `ProjectDocument.updateLiveEdit`
/// with `ops`, which re-applies to the handle the gesture started from, so
/// the bars the user drags are the core's own answer and a tick the core
/// refuses simply leaves the last good frame on screen (spec §7.6).
///
/// ⌥ duplicates, and nothing else decides that: a tick is one `duplicate`
/// naming the drop's `delta` and `track` where a plain drag's is a `move_clip`,
/// so the overlap rule is asked once, at the landing, and a drop it refuses
/// springs back rather than turning into a move (spec §11 #465).
struct ClipDragSession {
    /// Every dragged clip, the anchor first is not required — `anchor` names
    /// it explicitly.
    let clips: [UInt32]
    let anchor: UInt32
    let anchorStart: Ticks
    let anchorRow: Int
    /// Time under the pointer at mouse-down, so the bar does not jump to
    /// centre itself on the cursor.
    let grabTime: Ticks
    /// Earliest start in the dragged set: the group's own origin, which is
    /// what snapping tests against a candidate.
    let spanStart: Ticks
    let trackCount: Int
    let duplicating: Bool
    /// Ids `add_track` will mint for a drop above the top lane / below the
    /// bottom one, probed with `add_track` alone, the op that comes first in
    /// the drop's list, so the core mints them in the same order. nil
    /// disables that end.
    let newTrackTop: UInt32?
    let newTrackBottom: UInt32?

    var delta: Ticks = 0
    var row: Int
    /// Non-nil while the drag is locked to a snap candidate.
    var guide: Ticks?
    /// False until the pointer actually leaves the press point — a click
    /// that merely selects must not register an undo step.
    var didMove = false

    /// True when the drop is past either end of the stack, which spec §4.4
    /// turns into a new track rather than a refusal.
    var needsNewTrack: Bool { row < 0 || row >= trackCount }

    /// Where `add_track` inserts it: model index `trackCount` (the front) for
    /// a drop above the top lane, 0 (the back) for one below the bottom.
    var newTrackIndex: Int { row < 0 ? trackCount : 0 }

    /// The track this drop would make: nil unless it is past an end of the
    /// stack and that end was probed.
    var createdTrack: UInt32? {
        guard needsNewTrack else { return nil }
        return row < 0 ? newTrackTop : newTrackBottom
    }

    /// The anchor's proposed start — what the refusal check compares against
    /// once the core has had its say.
    var proposedStart: Ticks { anchorStart + delta }

    /// The ops for the current drag state, as ONE undo step.
    ///
    /// Order matters and is the order the probes assumed: `add_track` first,
    /// so it mints the id they learned, then the one op that places the
    /// clips. `destination` is the id of an EXISTING track to land on, or nil
    /// to leave every clip where it is vertically.
    func ops(destination: UInt32?) -> [ReelOp] {
        var ops: [ReelOp] = []
        var target = destination
        if let created = createdTrack {
            ops.append(.addTrack(index: newTrackIndex))
            target = created
        }
        ops.append(
            duplicating
                ? .duplicate(clips: clips, delta: delta, track: target)
                : .moveClip(clips: clips, delta: delta, track: target))
        return ops
    }

    /// Whether the drop landed where the core's rule puts it, read back from
    /// `now`, the project after the drop, against `base`, the gesture's
    /// (spec §11 #465). The rule is `move_clips`' and `duplicate_clips`':
    /// the named clip on the back-most track, then the earliest, lands on
    /// `destination` and every named clip shifts by the same number of
    /// tracks, none when `destination` is nil, each `delta` later. Track
    /// indices are read in `now`, after any `add_track`, as the core reads
    /// them. Every named clip, or on ⌥ a copy the base did not have, must
    /// sit at its expected start on its expected track.
    func landed(base: ProjectSnapshot, now: ProjectSnapshot, destination: UInt32?) -> Bool {
        let selected = base.clips.filter { clips.contains($0.id) }
        let keyed = selected.compactMap { c in
            now.trackIndex(of: c.track).map { (index: $0, start: c.start, id: c.id) }
        }
        guard !selected.isEmpty, keyed.count == selected.count,
              let back = keyed.min(by: { ($0.index, $0.start, $0.id) < ($1.index, $1.start, $1.id) })
        else { return false }
        var shift = 0
        if let destination {
            guard let index = now.trackIndex(of: destination) else { return false }
            shift = index - back.index
        }
        let known = Set(base.clips.map { $0.id })
        let pool = duplicating
            ? now.clips.filter { !known.contains($0.id) }
            : now.clips.filter { clips.contains($0.id) }
        return keyed.allSatisfy { c in
            let to = c.index + shift
            guard now.tracks.indices.contains(to) else { return false }
            return pool.contains { $0.start == c.start + delta && $0.track == now.tracks[to].id }
        }
    }

    /// Advances the drag. `time` is the time under the pointer and `row` the
    /// lane under it; snapping is applied to the GROUP's start so the whole
    /// selection clicks into place together.
    mutating func update(time: Ticks, row: Int, snapper: TimelineSnapper) {
        let raw = time - grabTime
        let resolved = snapper.resolve(spanStart + raw)
        delta = resolved.time - spanStart
        guide = resolved.guide
        // A clip can never start before zero (§6 clamps it); keeping the
        // preview honest about that stops the group sliding while the core
        // refuses to follow.
        if spanStart + delta < 0 { delta = -spanStart }
        self.row = row
        didMove = true
    }
}

// MARK: - Trim

/// Dragging a clip edge (spec §6 `trim_start` / `trim_end`), or with ⌥ a
/// rate stretch of the end.
///
/// **Pitfall:** `rate_stretch` only takes `to_end`, so ⌥ on the START edge
/// has nothing to express — it trims like a bare drag rather than pretending
/// to stretch and silently doing something else.
struct TrimSession {
    let clip: UInt32
    let edge: TimelineEdge
    let stretch: Bool
    /// The grabbed clip is a linked SOUND half, so its edge moves without
    /// its picture's — the J- or L-cut (spec §11 AU-93). A picture's edge
    /// carries to a sound whose edge coincides.
    let alone: Bool
    let originalStart: Ticks
    let originalEnd: Ticks
    /// One frame of the document's grid: the minimum a clip may keep.
    let frame: Ticks

    var time: Ticks
    var guide: Ticks?
    var didMove = false

    /// True when ⌥ actually changes the op.
    var isRateStretch: Bool { stretch && edge == .end }

    var op: ReelOp {
        switch edge {
        case .start:
            return .trimStart(clip: clip, to: min(time, originalEnd - frame), alone: alone)
        case .end:
            let to = max(time, originalStart + frame)
            return isRateStretch
                ? .rateStretch(clip: clip, toEnd: to)
                : .trimEnd(clip: clip, to: to, alone: alone)
        }
    }

    mutating func update(time: Ticks, snapper: TimelineSnapper) {
        let resolved = snapper.resolve(time, own: edge == .start ? originalStart : originalEnd)
        // Clamped here as well as in the core: the preview must not show an
        // inverted bar for the ticks the core is busy refusing.
        switch edge {
        case .start:
            self.time = max(0, min(resolved.time, originalEnd - frame))
        case .end:
            self.time = max(resolved.time, originalStart + frame)
        }
        guide = resolved.guide
        didMove = true
    }
}

// MARK: - The edge moves

/// ⌥⇧-dragging a clip's BODY: the source slides under a fixed clip
/// (spec §6 `slip`).
///
/// The op's `delta` is the TOTAL travel since mouse-down, not this tick's
/// increment, because `updateLiveEdit` re-applies against the handle the
/// gesture started from. It is also deliberately unsnapped: the thing being
/// moved is inside the media, where the timeline's candidates — other
/// clips' edges, the markers, the playhead — mean nothing. The core rounds
/// it to the frame grid, so the film still steps a frame at a time.
struct SlipSession {
    let clip: UInt32
    /// Time under the pointer at mouse-down, so the film keeps pace with
    /// the cursor.
    let grabTime: Ticks

    var delta: Ticks = 0
    var didMove = false

    var op: ReelOp { .slip(clip: clip, delta: delta) }

    mutating func update(time: Ticks) {
        delta = time - grabTime
        didMove = true
    }
}

/// ⌥⇧-dragging a clip's EDGE: the hard cut moves and nothing else does
/// (spec §6 `roll`).
///
/// Either edge rolls, but they roll DIFFERENT cuts, and the op only ever
/// names the clip on the cut's right: grabbing the start edge rolls this
/// clip against its predecessor, and grabbing the end edge rolls the
/// SUCCESSOR against this one. `clip` is resolved at mouse-down, so the
/// session itself has one job.
///
/// Clamped in the preview as well as in the core, for `TrimSession`'s
/// reason: the bar must not be drawn inverted for the ticks the core is
/// busy refusing. The bounds here are the frame minimums only — the source
/// clamps need the media, which the core has and the view does not — so a
/// drag past those still looks live and lands where the core allows.
struct RollSession {
    let clip: UInt32
    /// The grabbed clip is a linked sound half: its cut rolls without the
    /// picture's (spec §11 AU-93).
    let alone: Bool
    let earliest: Ticks
    let latest: Ticks
    /// Where the cut was.
    let original: Ticks

    var time: Ticks
    var guide: Ticks?
    var didMove = false

    var op: ReelOp { .roll(clip: clip, to: time, alone: alone) }

    mutating func update(time: Ticks, snapper: TimelineSnapper) {
        let resolved = snapper.resolve(time, own: original)
        self.time = max(earliest, min(resolved.time, latest))
        guide = resolved.guide
        didMove = true
    }
}

// MARK: - Marquee

/// Rubber-band selection from empty timeline space — a lane's gap, or the
/// room above the first lane and below the last (`TimelineHit.lane` and
/// `.outside`). ⇧ adds to what was already selected; a bare drag replaces it.
struct RangeSession {
    let origin: CGPoint
    let additive: Bool
    let base: Set<UInt32>
    var current: CGPoint

    var rect: CGRect {
        CGRect(
            x: min(origin.x, current.x), y: min(origin.y, current.y),
            width: abs(current.x - origin.x), height: abs(current.y - origin.y))
    }

    /// Every clip whose bar intersects the band, unioned with `base` when ⇧
    /// was held. Locked tracks are skipped: a marquee that selects clips no
    /// edit can touch is a trap.
    func selection(in snapshot: ProjectSnapshot, layout: TimelineLayout) -> Set<UInt32> {
        var hit = additive ? base : []
        let band = rect
        for (index, track) in snapshot.tracks.enumerated() where !track.locked {
            let row = layout.row(forTrackIndex: index)
            for clip in snapshot.clips(onTrack: track.id)
            where layout.clipRect(clip, row: row).intersects(band) {
                hit.insert(clip.id)
            }
        }
        return hit
    }
}

// MARK: - Playhead

/// Scrubbing from the ruler. Playback stops for the duration of the drag —
/// seeking under a running player fights the rate observer — and the time is
/// pushed straight at the controller, never at an op: the playhead is view
/// state (spec §5.2). What is heard meanwhile is not the player but short
/// grains of the mix at the playhead (`ScrubAudio`, spec §11 AU-132).
struct PlayheadSession {
    var time: Ticks
    let wasPlaying: Bool

    mutating func update(time: Ticks, snapper: TimelineSnapper) {
        self.time = max(0, snapper.resolve(time).time)
    }
}

// MARK: - Marker drag

/// Dragging a marker flag along the ruler (spec §6 `set_marker`). Two
/// markers may not share a time, so a drag onto another one is refused by
/// the core and the flag stays where it was.
struct MarkerDragSession {
    let marker: UInt32
    let original: Ticks
    var time: Ticks
    var guide: Ticks?
    var didMove = false

    var op: ReelOp { .setMarker(marker: marker, time: max(0, time)) }

    mutating func update(time: Ticks, snapper: TimelineSnapper) {
        let resolved = snapper.resolve(time)
        self.time = max(0, resolved.time)
        guide = resolved.guide
        didMove = true
    }
}

// MARK: - Fade handles

/// The small squares at the audio corners, dragged inward to set
/// `audio.fade_in` / `audio.fade_out` (spec §4.4). The length is a duration,
/// not a time, so it never snaps to a clip edge — it clamps to the clip.
struct FadeHandleSession {
    let clip: UInt32
    let edge: TimelineEdge
    let clipStart: Ticks
    let clipEnd: Ticks
    var length: Ticks
    var didMove = false

    var op: ReelOp {
        var patch = AudioPatch()
        switch edge {
        case .start: patch.fadeIn = length
        case .end: patch.fadeOut = length
        }
        return .setAudio(clips: [clip], patch: patch)
    }

    /// `time` is the pointer's time; the fade is the distance from the
    /// matching edge, capped at the clip's own length.
    mutating func update(time: Ticks, fps: Fps) {
        let span = max(clipEnd - clipStart, 0)
        let raw: Ticks
        switch edge {
        case .start: raw = time - clipStart
        case .end: raw = clipEnd - time
        }
        length = ReelTime.snapToFrame(max(0, min(raw, span)), fps: fps)
        didMove = true
    }
}

// MARK: - Track reorder

/// Dragging a track header to restack it (spec §4.4). The drag is in display
/// rows (0 = top = front-most); `op` converts back to the model's index,
/// where 0 is the BACK of the stack.
struct TrackDragSession {
    let track: UInt32
    let originalRow: Int
    let trackCount: Int
    var row: Int
    var didMove = false

    var op: ReelOp? {
        guard row != originalRow, (0..<trackCount).contains(row) else { return nil }
        return .moveTrack(track: track, index: trackCount - 1 - row)
    }

    /// The row whose TOP edge is the gap the track lands in; nil when it
    /// stays. Going down it lands below the row under the pointer, since the
    /// tracks it passes move up (spec §11 #780).
    var lineRow: Int? {
        guard didMove, row != originalRow else { return nil }
        return row > originalRow ? row + 1 : row
    }

    mutating func update(row: Int) {
        self.row = min(max(row, 0), max(trackCount - 1, 0))
        didMove = true
    }
}

extension ClipSnapshot {
    /// A linked SOUND half — Detach Audio's sound, its picture off — whose
    /// edge a trim or roll moves alone (spec §11 AU-93): the half you grab
    /// decides.
    var isLinkedSound: Bool { linked != nil && !enabled.video }
}
