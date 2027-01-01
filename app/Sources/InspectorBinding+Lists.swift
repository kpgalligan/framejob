import AppKit

/// One entry more, one fewer or none left in a list-valued video property (`video.filters`,
/// `video.obscure`; spec §11 #723).
enum ListEdit<Entry> {
    case append(Entry)
    case remove(at: Int)
    case clear
}

/// Which list-valued property an edit is of: how it is read off a clip and an action's end, how
/// it is written, and what tells its entries apart when an end holds them in another order (nil
/// where nothing reorders them).
struct ListProperty<Entry: Equatable> {
    let base: (VideoProps) -> [Entry]
    let end: (VideoPatch) -> [Entry]?
    let patch: ([Entry]) -> VideoPatch
    let kind: ((Entry) -> String)?
    let max: Int

    /// The index in `list` of the entry at `index` of `shown`: the same one, unless `list` holds
    /// the same kinds in another order (a filter reordered in an action), where it is the same
    /// kind's same occurrence.
    func index(_ index: Int, of shown: [Entry], in list: [Entry]) -> Int? {
        guard shown.indices.contains(index), list.count == shown.count else { return nil }
        guard let kind else { return index }
        let from = shown.map(kind), to = list.map(kind)
        guard from != to, from.sorted() == to.sorted() else { return index }
        let nth = from[..<index].filter { $0 == from[index] }.count
        return to.indices.filter { to[$0] == from[index] }.dropFirst(nth).first
    }
}

extension ListProperty where Entry == FilterProps {
    static var filters: Self {
        .init(
            base: { $0.filters }, end: { $0.filters }, patch: { VideoPatch(filters: $0) },
            // Two written filters are one kind only when they are one filter.
            kind: { $0.filter.map { "custom \($0)" } ?? $0.kind.rawValue }, max: FilterProps.max)
    }
}

extension ListProperty where Entry == ObscureProps {
    static var obscure: Self {
        .init(
            base: { $0.obscure }, end: { $0.obscure }, patch: { VideoPatch(obscure: $0) },
            kind: nil, max: ObscureProps.max)
    }
}

/// The writes behind Add Filter, Add Region, Place on Canvas, both Removes and both Resets. They
/// do not go through `ops(video:)`: that routes a WHOLE list by its count, and these edit each
/// list where it stands — the clip's own, and every action end's that pairs with it — so no
/// entry the user did not touch changes its value, and no action is left naming a list without
/// the entry.
extension InspectorBinding {
    /// The centre of what the first video clip SHOWS at the playhead, in the whole picture's
    /// frame: where a new region or spotlight goes (spec §11 #827). (0, 0) on a clip whose crop
    /// takes the same off each side; the clip's own crop with the playhead off it.
    var shownCentre: CGVector { at(.playhead) { videoProps.crop.regionShift } }

    /// What the Remove buttons' tooltips add for `canRemove` answering false.
    static let listsDisagree =
        "Off while the selected action holds a different number of them from the clip: press Esc "
        + "and edit the clip"

    /// The first video clip's own list, whatever is selected or shown.
    private func ownList<Entry>(_ property: ListProperty<Entry>) -> [Entry] {
        videoClips.first.map { property.base($0.videoProps) } ?? []
    }

    /// Room for one more on the clip and at the end of every action that names the list: an
    /// entry one of them could not take would be gone once that action ends.
    func canAdd<Entry>(_ property: ListProperty<Entry>) -> Bool {
        let ends = videoClips.flatMap(\.actions).compactMap { $0.end.video.flatMap(property.end) }
        return !videoClips.isEmpty
            && ([ownList(property)] + ends).allSatisfy { $0.count < property.max }
    }

    /// Whether a row names an entry of the clip's own: always with no action selected, and with
    /// one while the list shown has the clip's count.
    func canRemove<Entry>(_ property: ListProperty<Entry>) -> Bool {
        property.base(videoProps).count == ownList(property).count
    }

    /// `edit` on the first clip's own list, written to every selected clip, and on each of their
    /// action ends that names the list: appended to every one; removed where the end pairs with
    /// the clip by count, at the entry that is the row's; cleared from every one. A clip whose
    /// own list the first clip's replaces has it at its ends too, which know nothing of the new
    /// entries. Empty, `apply`'s beep, when there is nothing to do it to.
    func ops<Entry>(_ edit: ListEdit<Entry>, in property: ListProperty<Entry>) -> [ReelOp] {
        let own = ownList(property), shown = property.base(videoProps)
        func edited(_ list: [Entry]) -> [Entry]? {
            switch edit {
            case .append(let entry): return list + [entry]
            case .clear: return []
            case .remove(let row):
                guard let index = property.index(row, of: shown, in: list) else { return nil }
                var next = list
                next.remove(at: index)
                return next
            }
        }
        if case .append = edit, !canAdd(property) { return [] }
        guard !videoClips.isEmpty, let next = edited(own) else { return [] }
        var ops: [ReelOp] = [.setVideo(clips: videoClips.map(\.id), patch: property.patch(next))]
        for clip in videoClips {
            let replaced = property.base(clip.videoProps) != own
            for action in clip.actions {
                guard let end = action.end.video.flatMap(property.end),
                      let list = replaced ? next : edited(end)
                else { continue }
                ops.append(
                    .setActionEnd(
                        clip: clip.id, action: action.id,
                        patch: ActionPatch(video: property.patch(list))))
            }
        }
        return ops
    }
}
