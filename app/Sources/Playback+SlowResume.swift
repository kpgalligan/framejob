import AVFoundation

/// A pause after a slowed clip (#835, spec §11 AU-171).
///
/// macOS can go on after a pause with a slowed clip's sound seconds from its
/// place: beside another audio track, once a run of play has reached a clip
/// slowed inside the composition, and long after that clip has ended. It is
/// the player's own (measured with none of this app's code), and it goes
/// wrong in the sound the player holds ready across the pause. So a stop
/// after such a play makes the player drop that sound. The next play then
/// starts as one after moving the playhead does, about half a second in
/// place of 0.07, which is why a play that reached no slowed clip is left
/// alone.
extension Playback {
    /// How near a slowed span the playhead must have come for the player to
    /// hold some of it: seen to 0.43 s ahead of one at ×1, so 2 s at ×1.
    static let slowReach: Ticks = 2 * ReelTime.perSecond

    /// Playing at `t`: whether this run of play has reached a slowed clip.
    /// Asked as a play starts and by the periodic observer, never by the stop:
    /// a `pause()` while paused (an arrow key's step) has nothing to clear.
    func noteSlowedSound(at t: Ticks, rate: Float) {
        guard !reachedSlowed, let slowed = built?.slowedSound, !slowed.isEmpty else { return }
        let reach = Ticks(Double(Self.slowReach) * Double(max(1, abs(rate))))
        reachedSlowed = slowed.contains { $0.lowerBound <= t + reach && t - reach < $0.upperBound }
    }

    /// The transport stopped, by whichever door: the rate KVO's, after the
    /// meter has let go of the old stream.
    ///
    /// Changing the item's pitch algorithm is what makes the player drop what
    /// it holds, and putting it back leaves every sound as it was: each
    /// track's own algorithm is the mix's. No tap is made and no seek is
    /// reported, and the picture stays up: the player composes the paused
    /// frame again. At the item's end there is no sound to go on with, so
    /// nothing is asked of it there.
    func clearSlowedSound() {
        guard reachedSlowed, rate == 0, let item = currentItem else { return }
        reachedSlowed = false
        guard let built, currentTime < CompositionBuilder.ticks(built.composition.duration) else { return }
        let own = item.audioTimePitchAlgorithm
        item.audioTimePitchAlgorithm = own == .timeDomain ? .spectral : .timeDomain
        item.audioTimePitchAlgorithm = own
        // During a seek the playhead is its target, which nothing has played.
        if !isSeeking { loudness.restarts(at: currentTime) }
    }
}

extension BuiltComposition {
    /// Speeds this near ×1 play right: the core gives them `time_domain`
    /// (spec §11 SY-26) or, nearer still, varispeed too slight to matter.
    static let slowedBelow = 0.98

    /// The spans of `retimed` macOS can lose its place in after a pause: those
    /// slowed below `slowedBelow`, in a build of two or more audio tracks.
    static func slowedSound(in retimed: [AudioRetimedSpan], audioTracks: Int) -> [Range<Ticks>] {
        guard audioTracks > 1 else { return [] }
        return retimed.filter { $0.end > $0.start && $0.stretch * slowedBelow > 1 }
            .map { $0.start..<$0.end }
    }
}
