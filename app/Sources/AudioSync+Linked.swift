import Foundation

/// Synchronize Audio on a detached pair (spec §11 #737, #738): what a move
/// does to the picture or sound a mover is linked to, and what the person is
/// told of a drift the link holds.
///
/// `move_clip` carries a linked partner by the same delta and stops the
/// earliest of the two at 0, so the partner is planned for like the mover: the
/// head it would lose before 0, and the clips on its own track. A partner on a
/// locked track is not carried (AU-91), so it is not planned.
///
/// Pure, as `AudioSync.plan` is; `notice` alone reads a snapshot, for names.
extension AudioSync {

    /// The clip a mover's move carries with it.
    struct Partner: Equatable {
        let clip: UInt32
        let trackIndex: Int
        let start: Ticks
        let end: Ticks
        let neighbours: [Neighbour]
    }

    /// What the move does to the partner: where it lands, and the head it lost
    /// to start at 0.
    struct Follow: Equatable {
        let clip: UInt32
        let start: Ticks
        let trimmed: Ticks
    }

    /// One clip the command moves, as the span it lands on.
    struct Landing: Equatable {
        let clip: UInt32
        let trackIndex: Int
        let start: Ticks
        let end: Ticks
    }

    /// The other half of `clip`'s pair, when a move carries it.
    static func partner(of clip: ClipSnapshot, in snapshot: ProjectSnapshot) -> Partner? {
        guard let id = clip.linked, let other = snapshot.clip(id), other.linked == clip.id,
              let index = snapshot.tracks.firstIndex(where: { $0.id == other.track }),
              !snapshot.tracks[index].locked
        else { return nil }
        return Partner(
            clip: id, trackIndex: index, start: other.start, end: other.start + other.duration,
            neighbours: neighbours(of: other, in: snapshot))
    }

    /// The other clips on `clip`'s track.
    static func neighbours(of clip: ClipSnapshot, in snapshot: ProjectSnapshot) -> [Neighbour] {
        snapshot.clips
            .filter { $0.track == clip.track && $0.id != clip.id }
            .map { Neighbour(clip: $0.id, start: $0.start, end: $0.start + $0.duration) }
    }

    /// What a mover's move does to its partner.
    enum Carried: Equatable {
        /// It has none, the partner's track is locked, or it does not move.
        case nothing
        case lands(Landing, trimmed: Ticks)
        /// Why the move cannot be made, after "clip N: ".
        case refused(String)
    }

    /// `mover`'s partner under a move by `delta`: SY-16's head trim and SY-4's
    /// neighbour check, made on the partner's own span.
    static func carried(
        _ mover: Reading, delta: Ticks, among readings: [Reading], anchor: UInt32, fps: Fps
    ) -> Carried {
        guard delta != 0, let partner = mover.partner else { return .nothing }
        let linked = "is linked to clip \(partner.clip), which "
        if readings.contains(where: { $0.clip == partner.clip }) {
            return .refused(
                linked + "is being synchronized too, and the two move as one. Leave one of them "
                    + "out.")
        }
        let excess = max(0, -(partner.start + delta))
        let landing = Landing(
            clip: partner.clip, trackIndex: partner.trackIndex,
            start: partner.start + delta + excess, end: partner.end + delta)
        guard landing.end - landing.start >= fps.frameDuration else {
            let seconds = Double(excess) / Double(ReelTime.perSecond)
            return .refused(
                linked + "moves with it and would have to lose "
                    + String(format: "%.2f", seconds)
                    + " s of its head to start at 0, leaving under a frame of it.")
        }
        if let cut = trimProblem(
            partner.neighbours, start: partner.start, end: partner.end, losing: excess) {
            return .refused(linked + "moves with it and " + cut)
        }
        // Its own other half moves by the same move, so they never meet.
        if let hit = partner.neighbours.first(where: {
            $0.clip != mover.clip && landing.start < $0.end && $0.start < landing.end
        }) {
            return .refused(linked + "moves with it and " + overlap(
                hit.clip, among: readings.filter { $0.clip != anchor }))
        }
        return .lands(landing, trimmed: excess)
    }

    /// Why a clip over `start..<end` cannot lose `excess` of its head: the trim
    /// runs before the move, where a transition into the next clip may then be
    /// over half of what is left, which the core refuses.
    static func trimProblem(
        _ neighbours: [Neighbour], start: Ticks, end: Ticks, losing excess: Ticks
    ) -> String? {
        guard excess > 0, let next = neighbours.first(where: {
            $0.start < end && $0.end > end
                && end - $0.start > min(end - start - excess, $0.end - $0.start) / 2
        }) else { return nil }
        return "would have to lose "
            + String(format: "%.2f", Double(excess) / Double(ReelTime.perSecond))
            + " s of its head to start at 0, leaving it too short for its transition with clip "
            + "\(next.clip)."
    }

    /// "would overlap clip N on its track", or, for a clip the command may
    /// move too, where it stands: the moves run in order, so it is in the way
    /// even when it would not be afterwards.
    static func overlap(_ hit: UInt32, among readings: [Reading]) -> String {
        guard readings.contains(where: { $0.clip == hit || $0.partner?.clip == hit })
        else { return "would overlap clip \(hit) on its track." }
        return "would land where clip \(hit) is now. Put one of them on another track first."
    }

    /// Why a clip whose drift is corrected cannot be made shorter: `set_speed`
    /// runs before the move, where a transition out of the clip before may then
    /// be over half of it, which the core refuses.
    static func shrinkProblem(
        _ neighbours: [Neighbour], start: Ticks, duration: Ticks, to shorter: Ticks
    ) -> String? {
        guard shorter < duration, let before = neighbours.first(where: {
            $0.start < start && $0.end > start
                && $0.end - start > min(shorter, $0.end - $0.start) / 2
        }) else { return nil }
        return "would be too short for its transition with clip \(before.clip) once its drift is "
            + "corrected. Shorten that transition first."
    }

    /// Clips of two different moves that would land on each other: each was
    /// checked against where the other stood, not against where it goes.
    static func collisions(_ moves: [[Landing]]) -> [Problem] {
        var problems: [Problem] = []
        for (index, first) in moves.enumerated() {
            for other in moves[(index + 1)...].joined() {
                for landing in first
                where landing.trackIndex == other.trackIndex && landing.start < other.end
                    && other.start < landing.end {
                    problems.append(
                        Problem(
                            clip: landing.clip,
                            reason: "would overlap clip \(other.clip) on its track."))
                }
            }
        }
        return problems
    }

    // MARK: - The drift a link holds (#738)

    /// SY-8's fourth case: `correction`, left when the clip is linked, since
    /// the core refuses a linked clip's speed (AU-94).
    static func held(_ correction: Correction, clip: UInt32, linked: UInt32?, drift: Double)
        -> Correction {
        guard case .apply = correction, let linked else { return correction }
        return .leave(
            note: "a drift of " + String(format: "%.2f", drift) + " ms over the overlap is left: "
                + "clip \(clip) is linked to clip \(linked), so its speed can't change. Attach "
                + "Audio, then synchronize again, to correct it.")
    }

    /// The inspector's foot after the menu's command left a drift for a link;
    /// nil when it left none. `AudioMeasureNotice`'s shape and strip.
    static func notice(_ synced: [Synced], in snapshot: ProjectSnapshot) -> AudioMeasureNotice? {
        let lines = synced.compactMap { row -> String? in
            guard let linked = row.heldByLink, case .measured(let drift) = row.drift else {
                return nil
            }
            let name = snapshot.clip(row.clip).map { AudioMeasureNotice.label($0, in: snapshot) }
            let half = snapshot.clip(linked)?.enabled.video == true ? "picture" : "sound"
            return "\(name ?? "Clip \(row.clip)") still drifts by "
                + String(format: "%.0f", abs(drift.milliseconds))
                + " ms over the overlap: it's linked to its \(half), so its speed can't change. "
                + "Attach Audio, then synchronize again, to correct it."
        }
        guard !lines.isEmpty else { return nil }
        return AudioMeasureNotice(
            text: lines.joined(separator: " "), detail: lines.joined(separator: "\n"))
    }
}
