import AppKit

/// The row marks of the Clip inspector (road map 9 §5, spec §11 CI-7): what
/// the SELECTED action does to one row, in a 14 pt gutter before its label.
///
/// A row's mark is derived from two lists of `"group.key"` paths: the keys
/// its control WRITES — taken from the row's own `ops(read())` at build time,
/// so a write that lands on the action's end patch and one that lands on the
/// base props name the same key — and the keys it only FOLLOWS (Gain follows
/// Volume). Both empty is `.none`, action or no action: a row that says
/// nothing about what it writes (a readout, a Document-tab row) is never
/// marked ⊘ by omission.
enum RowMark: Equatable {
    /// Nothing to say — the gutter stays blank.
    case none
    /// ◆ — the row writes a key the selected action's end patch holds.
    case keyed
    /// ◆ and "at end" — the same, for a discrete control, which switches at
    /// the action's end rather than ramping.
    case keyedAtEnd
    /// ◇ — ANOTHER action keys it; the number is that action's time-order
    /// number (`ActionBands.ordered`).
    case other(Int)
    /// ○ — the row follows a keyed value without writing it.
    case follows
    /// ⊘ — the row writes the clip whatever is selected (CI-3, motion, a
    /// list's length): the selected action cannot animate it.
    case notAnimatable
}

/// A section's marks, folded from its gutters: how many KEYS its rows write
/// that the selected action holds (CI-6's count, so a section's `◆N` agrees
/// with its sub-tab's), whether any row is ◇, whether every row that writes
/// is ⊘, whether the section differs from its default (spec §11 CI-9), and
/// the number of the action it is EDITING — the selected one, when any of
/// its rows animates — which is what turns its Reset slot into Clear.
struct SectionMarks: Equatable {
    var keyed: Int
    var other: Bool
    var allNotAnimatable: Bool
    var differs = false
    var editing: Int? = nil

    static let empty = SectionMarks(keyed: 0, other: false, allNotAnimatable: false)
}

/// A row's default (spec §11 CI-9): the undo name its reset runs under,
/// whether the row differs from its default now, and the ops that put the
/// default back — on the base props, or on the selected action's end.
struct InspectorRowDefault {
    let name: String
    let differs: () -> Bool
    let ops: () -> [ReelOp]

    /// A default asked of each selected clip alone (spec §11 #758): the row
    /// differs when any clip does, and only those are written, each with its
    /// own default. One clip's ops are answered whether or not it differs.
    static func perClip(
        _ binding: InspectorBinding, name: String, differs: @escaping () -> Bool,
        ops: @escaping () -> [ReelOp]
    ) -> InspectorRowDefault {
        InspectorRowDefault(
            name: name,
            differs: { [weak binding] in binding?.anyClip(differs) ?? false },
            ops: { [weak binding] in
                guard let binding else { return [] }
                guard binding.clips.count > 1 else { return ops() }
                return binding.eachClip { differs() ? ops() : [] }.flatMap { $0 }
            })
    }

    /// The default a typed row derives from its own `read` and `ops`: the
    /// value `read` answers in `.defaults`, written through `ops`.
    static func derived<T: Equatable>(
        _ binding: InspectorBinding, name: String, read: @escaping () -> T,
        ops: @escaping (T) -> [ReelOp]
    ) -> InspectorRowDefault {
        perClip(
            binding, name: name,
            differs: { [weak binding] in
                guard let binding else { return false }
                return read() != binding.at(.defaults, read)
            },
            ops: { [weak binding] in
                guard let binding else { return [] }
                return ops(binding.at(.defaults, read))
            })
    }
}

/// The 14 pt column in front of every `inspectorRow`, blank at `.none`. It is
/// the row's FIRST subview, so `refreshOptionControls(in:)` refreshes it
/// before the row's controls — which is what lets its `refresh()` set the
/// label's ink and the controls' keyed border with nothing after it undoing
/// them (`OptionFieldControl.refresh()` never touches its layer).
///
/// Hovered while keyed (spec §11 CI-9) its ◆ draws as a × and a click on it
/// removes the row's keys from the selected action. The row sets `hovered`
/// (`InspectorRowView`), because the pointer is over the row, not the gutter.
final class InspectorMarkGutter: NSView, OptionControl {
    let writes: [String]
    let follows: [String]
    private(set) var mark: RowMark = .none
    private(set) weak var binding: InspectorBinding?
    let animates: Bool
    let `default`: InspectorRowDefault?
    private let discrete: Bool
    private weak var label: InspectorRowLabel?
    private let controls: [NSView]

    /// ◆ or ◆ "at end".
    var isKeyed: Bool { mark == .keyed || mark == .keyedAtEnd }
    var hovered = false {
        didSet {
            guard hovered != oldValue else { return }
            needsDisplay = true
            updateToolTip()
        }
    }
    /// The × — hover alone is not enough, the row must be keyed.
    var showsRemove: Bool { hovered && isKeyed }

    init(
        binding: InspectorBinding?, writes: [ReelOp], follows: [ReelOp],
        label: InspectorRowLabel?, controls: [NSView], discrete: Bool,
        default: InspectorRowDefault?
    ) {
        self.writes = InspectorBinding.paths(of: writes)
        self.follows = InspectorBinding.paths(of: follows)
        self.binding = binding
        self.animates = InspectorBinding.animates(writes)
        self.default = `default`
        self.discrete = discrete
        self.label = label
        self.controls = controls
        super.init(frame: .zero)
        translatesAutoresizingMaskIntoConstraints = false
        widthAnchor.constraint(equalToConstant: InspectorMetrics.markGutter).isActive = true
        refresh()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("InspectorMarkGutter does not support NSCoder")
    }

    override var isFlipped: Bool { true }

    /// The keys this row writes that the selected action holds — what a
    /// section's `◆N` is the union of.
    func keyedWrites() -> Set<String> {
        guard let binding else { return [] }
        return binding.keyedPaths().intersection(writes)
    }

    /// Takes the row's keys out of the selected action's end patch — the ×
    /// and the menu's "Remove from action N".
    func removeFromAction() {
        guard let binding else { return }
        binding.apply("Remove from Action", binding.clearOps(keyedWrites()))
    }

    func refresh() {
        let next = binding?.mark(
            writes: writes, follows: follows, animates: animates, discrete: discrete) ?? .none
        if next != mark {
            mark = next
            needsDisplay = true
        }
        let ink = isKeyed ? DS.textStrong : mark == .notAnimatable ? DS.textFaint : DS.textMuted
        if let label, label.textColor != ink { label.textColor = ink }
        updateToolTip()
        paintBorders()
    }

    private func updateToolTip() {
        if showsRemove, let number = binding?.selectedActionNumber {
            toolTip = "Remove from action \(number)"
        } else if case .other(let number) = mark {
            toolTip = "Changed by action \(number)"
        } else {
            toolTip = nil
        }
    }

    /// The keyed rows' 1 pt action-ink border on their fields and popups.
    private func paintBorders() {
        let keyed = isKeyed
        for control in controls where control is OptionFieldControl
            || control is OptionPopupControl
        {
            if keyed { control.wantsLayer = true }
            guard let layer = control.layer else { continue }
            layer.borderWidth = keyed ? 1 : 0
            if keyed {
                effectiveAppearance.performAsCurrentDrawingAppearance {
                    layer.borderColor = DS.action.cgColor
                }
            }
        }
    }

    /// A `CGColor` does not follow the appearance, so the border is resolved
    /// again when it changes.
    override func viewDidChangeEffectiveAppearance() {
        super.viewDidChangeEffectiveAppearance()
        paintBorders()
    }

    override func mouseDown(with event: NSEvent) {
        guard showsRemove else {
            super.mouseDown(with: event)
            return
        }
        removeFromAction()
    }

    override func draw(_ dirtyRect: NSRect) {
        let glyph: String
        let ink: NSColor
        switch mark {
        case .none: return
        case .keyed, .keyedAtEnd:
            (glyph, ink) = showsRemove ? ("×", DS.textMuted) : ("◆", DS.action)
        case .follows: (glyph, ink) = ("○", DS.action)
        case .other: (glyph, ink) = ("◇", DS.textFaint)
        case .notAnimatable: (glyph, ink) = ("⊘", DS.textFaint)
        }
        let attributes: [NSAttributedString.Key: Any] = [.font: DS.mono(10), .foregroundColor: ink]
        let size = glyph.size(withAttributes: attributes)
        glyph.draw(
            at: NSPoint(x: (bounds.width - size.width) / 2, y: (bounds.height - size.height) / 2),
            withAttributes: attributes)
    }
}

/// A short mono tag after a row's controls — "at end" in the action ink, or
/// the coral "now …" of a field-only row. Hidden while `text` answers nil.
final class InspectorRowTag: NSTextField, OptionControl {
    private let text: () -> String?

    init(text: @escaping () -> String?, color: NSColor) {
        self.text = text
        super.init(frame: .zero)
        isEditable = false
        isBordered = false
        isBezeled = false
        drawsBackground = false
        font = DS.mono(10)
        textColor = color
        // One line: a wrapping tag gives its width away to its neighbours by
        // growing tall, so a row short of room squeezed "at end" into a
        // column instead of narrowing the field beside it (B87, G-34 (l)).
        maximumNumberOfLines = 1
        refresh()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("InspectorRowTag does not support NSCoder")
    }

    func refresh() {
        let next = text()
        if stringValue != (next ?? "") { stringValue = next ?? "" }
        isHidden = next == nil
    }
}

/// The handoff's boxed mono 9 "clip" tag after a lone ⊘ button in an
/// animatable section — Normalize, which writes the clip whatever action is
/// selected (#102), and the list add and remove buttons of Filters and
/// Obscure (CI-18), which write the clip and its actions (`lists`, #723). Shown while an action is selected, CI-7's ⊘ condition.
/// Its own view: `OptionButtonControl` is shared chrome and is not forked.
final class InspectorClipTag: NSView, OptionControl {
    static let text = "clip"
    private weak var binding: InspectorBinding?

    init(binding: InspectorBinding, lists: Bool = false) {
        self.binding = binding
        super.init(frame: .zero)
        toolTip = lists
            ? "Actions don't animate this. It changes the clip and its actions."
            : "Actions don't animate this. It changes the clip."
        refresh()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("InspectorClipTag does not support NSCoder")
    }

    override var isFlipped: Bool { true }

    override var intrinsicContentSize: NSSize {
        let width = Self.text.size(withAttributes: [.font: DS.mono(9)]).width
        return NSSize(width: ceil(width) + 10, height: 17)
    }

    func refresh() {
        isHidden = binding?.selectedAction == nil
    }

    override func draw(_ dirtyRect: NSRect) {
        DS.border.setStroke()
        let box = NSBezierPath(rect: bounds.insetBy(dx: 0.5, dy: 0.5))
        box.lineWidth = 1
        box.stroke()
        let attributes: [NSAttributedString.Key: Any] = [
            .font: DS.mono(9), .foregroundColor: DS.textMuted,
        ]
        let size = Self.text.size(withAttributes: attributes)
        Self.text.draw(
            at: NSPoint(x: (bounds.width - size.width) / 2, y: (bounds.height - size.height) / 2),
            withAttributes: attributes)
    }
}

// MARK: - The mark queries

extension InspectorBinding {
    /// The `"group.key"` paths a list of ops writes: `set_video`, `set_audio`,
    /// `set_text` and `set_shape` by their patch's keys, `set_graphic` and an end's
    /// `graphic` by `graphicPaths`, `set_action_end` by each group of its
    /// patch, and `set_speed` by `speed`, the end's top-level rate key (spec
    /// §11 SR-21 (c)); every other op (a trim, a reverse) writes none.
    static func paths(of ops: [ReelOp]) -> [String] {
        let groups = [
            "set_video": "video", "set_audio": "audio", "set_text": "text", "set_shape": "shape",
        ]
        var found = Set<String>()
        for op in ops {
            if op.name == "set_speed" {
                found.insert("speed")
                continue
            }
            guard let patch = op.args["patch"] as? [String: Any] else { continue }
            if let group = groups[op.name] {
                found.formUnion(patch.keys.map { group + "." + $0 })
            } else if op.name == "set_action_end" {
                found.formUnion(paths(inPatch: patch))
                found.formUnion(op.args["off"] as? [String] ?? [])  // keyed OFF (CI-14)
            } else if op.name == "set_graphic" { found.formUnion(graphicPaths(patch)) }
        }
        return found.sorted()
    }

    /// An end patch's paths, spelled as `paths(of:)` spells them: a top-level
    /// key that is not a group — `speed` (spec §11 SR-21 (c)) — by its own
    /// name.
    private static func paths(inPatch patch: [String: Any]) -> [String] {
        patch.flatMap { group, value -> [String] in
            if group == "graphic" { return graphicPaths(value) }
            guard let fields = value as? [String: Any] else { return group == "speed" ? [group] : [] }
            return fields.keys.map { group + "." + $0 }
        }
    }

    /// A `graphic` group's paths, `set_graphic`'s patch or an end's (spec §11
    /// G-34 (l)): `graphic.props.<key>` per prop, none for the core's
    /// `kinds`, and `graphic.<key>` for any other key — `set_graphic`'s
    /// `width`, `height` and `length`, which no end takes, so their rows are
    /// ⊘ while an action is selected.
    private static func graphicPaths(_ group: Any) -> [String] {
        guard let body = group as? [String: Any] else { return [] }
        var paths: [String] = []
        for (key, value) in body where key != "kinds" {
            if key == "props" {
                let props = (value as? [String: Any])?.keys.map { "graphic.props." + $0 }
                paths += props ?? []
            } else {
                paths.append("graphic." + key)
            }
        }
        return paths
    }

    /// Whether any of the ops reaches an action's end patch.
    static func animates(_ ops: [ReelOp]) -> Bool {
        ops.contains { $0.name == "set_action_end" }
    }

    /// The selected action's end patch, as paths.
    func keyedPaths() -> Set<String> {
        guard let action = selectedAction else { return [] }
        return Set(Self.paths(inPatch: action.end.dictionary))
    }

    /// The time-order numbers of the single selected clip's OTHER actions
    /// whose end patch holds any of `paths`. One clip only: an action's
    /// number is its clip's, and two clips' numbers would say nothing.
    func otherActions(keying paths: [String]) -> [Int] {
        guard isSingle, let clip = primary, !paths.isEmpty else { return [] }
        let wanted = Set(paths)
        let selected = selectedAction?.id
        return ActionBands.ordered(clip).enumerated().compactMap { index, action in
            guard action.id != selected,
                  !wanted.isDisjoint(with: Self.paths(inPatch: action.end.dictionary))
            else { return nil }
            return index + 1
        }
    }

    /// The selected action's time-order NUMBER on the single selected clip
    /// (`ActionBands.ordered`), nil with none selected.
    var selectedActionNumber: Int? {
        guard let id = selectedAction?.id, let clip = primary else { return nil }
        return ActionBands.ordered(clip).firstIndex { $0.id == id }.map { $0 + 1 }
    }

    /// The id of the single selected clip's action numbered `number`.
    func actionID(number: Int) -> UInt32? {
        guard isSingle, let clip = primary else { return nil }
        let ordered = ActionBands.ordered(clip)
        return ordered.indices.contains(number - 1) ? ordered[number - 1].id : nil
    }

    /// ONE `set_action_end` that nulls every `"group.key"` of `paths` in the
    /// selected action's end patch — a null REMOVES the key (spec §11 CI-9),
    /// so the value falls back to what was held. A one-part path (`speed`,
    /// spec §11 SR-21 (c)) is nulled at the patch's top. Nothing without a
    /// selected action on a single clip, or without a path.
    func clearOps(_ paths: Set<String>) -> [ReelOp] {
        guard let action = selectedAction, isSingle, let clip = primary, !paths.isEmpty
        else { return [] }
        var patch: [String: Any] = [:]
        for path in paths.sorted() {
            let parts = path.split(separator: ".", maxSplits: 1).map(String.init)
            if parts.count == 1 {
                patch[parts[0]] = NSNull()
                continue
            }
            guard parts.count == 2 else { continue }
            var group = patch[parts[0]] as? [String: Any] ?? [:]
            if parts[0] == "graphic", parts[1].hasPrefix("props.") {
                // An end's prop nests one level deeper (G-34 (a)).
                var props = group["props"] as? [String: Any] ?? [:]
                props[String(parts[1].dropFirst("props.".count))] = NSNull()
                group["props"] = props
            } else {
                group[parts[1]] = NSNull()
            }
            patch[parts[0]] = group
        }
        guard !patch.isEmpty else { return [] }
        return [.setActionEndRaw(clip: clip.id, action: action.id, patch: patch)]
    }

    /// Spec §11 CI-7's rule, in its order.
    func mark(writes: [String], follows: [String], animates: Bool, discrete: Bool) -> RowMark {
        if writes.isEmpty && follows.isEmpty { return .none }
        if selectedAction != nil {
            if !writes.isEmpty && !animates { return .notAnimatable }
            let keyed = keyedPaths()
            if !keyed.isDisjoint(with: writes) { return discrete ? .keyedAtEnd : .keyed }
            if !keyed.isDisjoint(with: follows) { return .follows }
        }
        if let number = otherActions(keying: writes + follows).first { return .other(number) }
        return .none
    }

    /// The value `read` answers at the PLAYHEAD, when the playhead is inside
    /// the first selected clip; nil otherwise.
    func nowValue(_ read: () -> Double) -> Double? {
        guard let clip = primary, clip.start <= playhead, playhead < clip.end else { return nil }
        return at(.playhead, read)
    }

    /// The value `read` answers at the selected action's START; nil with no
    /// action selected.
    func startValue(_ read: () -> Double) -> Double? {
        guard selectedAction != nil else { return nil }
        return at(.start, read)
    }
}
