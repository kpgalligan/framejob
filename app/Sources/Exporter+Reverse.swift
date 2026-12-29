import Foundation

/// A reversed clip an export wrote before its reversed copy was ready (spec §11 #734): what it
/// lost in that file. `export_status` answers it as a `reverse_warnings` entry.
struct ExportReverseWarning: Equatable {
    let clip: UInt32
    /// The media's name.
    let name: String
    /// Its picture is in the range: the file shows a slate there.
    let picture: Bool
    /// Its sound is in the range and would be heard: the file is silent there.
    let sound: Bool

    var message: String {
        let how =
            picture ? "as a slate" + (sound ? ", with no sound" : "") : "with no sound"
        return "“\(name)” (clip \(clip)) is written \(how): its reversed copy was not ready."
    }
}

/// What an export and an offline frame say of the reversed clips they drew as slates or left
/// silent (spec §11 #734). Nothing waits for a copy (§7.8); this names what went without one.
extension Exporter {
    /// The clips of `pending`, the set the export's own build read, that `settings` plays,
    /// ascending: a picture segment in the range unless the file is sound alone, or a sound
    /// segment that would be heard unless it is an image sequence.
    static func reverseWarnings(
        _ pending: Set<UInt32>, plan: CompositionPlan, snapshot: ProjectSnapshot,
        settings: ExportSettings
    ) -> [ExportReverseWarning] {
        guard !pending.isEmpty else { return [] }
        let range = settings.start..<(settings.start + max(settings.duration, 0))
        var names: [UInt32: String] = [:]
        var pictures: Set<UInt32> = []
        var sounds: Set<UInt32> = []
        func add(_ segment: PlanSegment, to clips: inout Set<UInt32>) {
            clips.insert(segment.clip)
            names[segment.clip] = snapshot.media(segment.media)?.name ?? "media \(segment.media)"
        }
        for segment in settings.isAudioOnly ? [] : plan.videoTracks.flatMap(\.segments)
        where pending.contains(segment.clip) && ExportSources.plays(segment, in: range) {
            add(segment, to: &pictures)
        }
        for track in settings.isImageSequence ? [] : plan.audioTracks {
            for segment in track.segments
            where pending.contains(segment.clip) && ExportSources.plays(segment, in: range)
                && ExportSources.isHeard(segment, on: track, in: range) {
                add(segment, to: &sounds)
            }
        }
        return pictures.union(sounds).sorted().map {
            ExportReverseWarning(
                clip: $0, name: names[$0] ?? "", picture: pictures.contains($0),
                sound: sounds.contains($0))
        }
    }

    /// An image sequence's: the clips its frames drew as slates. Each frame looks for the copy
    /// again, and one can land during the write.
    static func reverseWarnings(
        slated: Set<UInt32>, in snapshot: ProjectSnapshot
    ) -> [ExportReverseWarning] {
        guard !slated.isEmpty else { return [] }
        let clips = snapshot.clips + snapshot.nests.flatMap(\.clips)
        return slated.sorted().map { id in
            let media = clips.first { $0.id == id }?.source.mediaID
            return ExportReverseWarning(
                clip: id, name: media.flatMap { snapshot.media($0)?.name } ?? "", picture: true,
                sound: false)
        }
    }

    /// The clips of `pending` the recipe at `t` draws, ascending: each is a slate there.
    static func slated(
        _ pending: Set<UInt32>, in project: ReelProject, at t: Ticks, options: RecipeOptions
    ) -> [UInt32] {
        guard !pending.isEmpty, let recipe = project.recipe(at: max(0, t), options: options)
        else { return [] }
        return pending.intersection(recipe.layers.map(\.clip)).sorted()
    }

    /// `render_frame`'s sentence for each slated clip, in order.
    static func reverseSentences(_ slated: [UInt32]) -> [String] {
        slated.map { "Clip \($0) is drawn as a slate: its reversed copy is not ready." }
    }

    /// A finished export's count, after the cursor count: `cursorWarningSuffix`'s shape.
    static func reverseWarningSuffix(
        _ warnings: [ExportReverseWarning], hover: Bool = true
    ) -> String {
        guard !warnings.isEmpty else { return "" }
        let count = warnings.count == 1 ? "1 reverse warning" : "\(warnings.count) reverse warnings"
        return " " + count + (hover ? " (hover for details)." : ".")
    }

    /// The tooltip's list, one message per line; nil for none.
    static func reverseWarningDetails(_ warnings: [ExportReverseWarning]) -> String? {
        warnings.isEmpty ? nil : warnings.map(\.message).joined(separator: "\n")
    }
}
