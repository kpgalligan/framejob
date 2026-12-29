import AppKit

/// The timeline pane (spec §4.4): a toolbar row over one `NSScrollView`
/// whose document view draws the ruler, the lanes and the clips.
///
/// **Wiring and drawing only.** Every conversion is `TimelineLayout`'s and
/// every gesture's arithmetic is a session struct in `TimelineSessions.swift`;
/// what lives here is the view tree, the hit test, the paint, and the
/// dispatch from a mouse event to the session that owns it. The controller
/// pushes state in (`update`, `setPlayhead`) and receives intent back through
/// the `on*` closures — it, not this view, owns the document.
///
/// The header column and the ruler are floating subviews of the document
/// view, repositioned to the visible rectangle's origin whenever the clip
/// view's bounds change, so the headers stay put horizontally and the ruler
/// vertically. Both refuse to be hit themselves (`hitTest` returns nil unless
/// a real subview — an inline rename field — is under the point), which is
/// what lets `TimelineContentView` own ALL the mouse handling instead of
/// three views each re-deriving what is under the pointer.
final class TimelineView: NSView, NSTextFieldDelegate {
    /// The bar over the lanes — `TimelineBar.swift` builds it.
    static let toolbarHeight = DS.timelineBarHeight

    // MARK: - State pushed in by the controller

    private(set) var snapshot = ProjectSnapshot.empty
    private(set) var selection: Set<UInt32> = []
    private(set) var playhead: Ticks = 0
    private(set) var inOutRange: (start: Ticks, end: Ticks)?
    private(set) var cacheDirectory: URL?
    /// The source maps of the handle `snapshot` came from (spec §11 SR-20
    /// (d)), set by `refreshTimeline` beside `update(...)`; the filmstrip
    /// and the waveform read a ramped clip through them.
    var sourceMaps: SourceMaps = { _ in nil }
    var duckCurves: DuckCurves?
    var gateCurves: GateCurves?
    /// The volume line's envelopes, off the same handle (spec §11 AU-81).
    var volumeLines: VolumeLines?

    /// Remove Silences' candidate spans, washed over the lanes and the ruler
    /// while its sheet is up (`TimelineView+Candidates.swift` draws them).
    /// Deliberately NOT part of `update(...)`: they are the sheet's own view
    /// state, so the sheet sets them and clears them in `viewDidDisappear`.
    var candidateSpans: [SilenceDetector.Span] = [] {
        didSet {
            content.needsDisplay = true
            ruler.needsDisplay = true
        }
    }

    /// The nest scope's trail — "Timeline", then one component per level
    /// entered — drawn in the corner over the track headers and clicked to
    /// come back out (road map 2's phase 9, `TimelineView+NestScope.swift`).
    /// Empty at the top level, which is what makes the corner inert again.
    ///
    /// Like `candidateSpans` it is NOT part of `update(...)`: a scope is view
    /// state that belongs to the controller, and the snapshot this view is
    /// handed while one is open is already the nest's, so it carries no trace
    /// of where it came from.
    var breadcrumb: [String] = [] {
        didSet {
            guard breadcrumb != oldValue else { return }
            ruler.needsDisplay = true
            syncBreadcrumbTooltip()
        }
    }

    /// Clicking the breadcrumb: the level to come back OUT to, counted the
    /// way `ProjectDocument.nestPath` counts — 0 is the timeline.
    var onBreadcrumb: ((Int) -> Void)?

    /// Double-clicking a nest clip: go inside it.
    var onOpenNest: ((UInt32) -> Void)?

    /// Snapping (N) and the track height live on the controller — the menu,
    /// this toolbar and the canvas all have to read one flag — so they are
    /// pushed in and pushed back out through closures.
    var snappingEnabled = true {
        didSet { snapToggle?.refresh() }
    }

    var trackHeightIndex = 1 {
        didSet {
            guard trackHeightIndex != oldValue else { return }
            heightControl?.refresh()
            rebuildLayout()
        }
    }

    /// The document's selected action (spec §11 CI-1), pushed in like the playhead.
    var selectedAction: UInt32? { didSet { [content, ruler].forEach { $0.needsDisplay = true } } }

    /// Points per second.
    private(set) var zoom = TimelineLayout.defaultZoom

    private(set) var layout = TimelineLayout()

    // MARK: - Intent out

    var onSelectionChanged: ((Set<UInt32>) -> Void)?
    /// A marquee or a track's ⌥-click: a selection with no click on a clip.
    var onSelectionSwept: ((Set<UInt32>) -> Void)?
    /// A scrub: the playhead is view state, so this never becomes an op.
    var onScrub: ((Ticks) -> Void)?
    /// The scrub's mouse-up (its audio stops asking for grains, spec §11 AU-132).
    var onScrubEnded: (() -> Void)?
    var onLiveBegin: (() -> Void)?
    var onLiveUpdate: (([ReelOp]) -> Void)?
    /// A clip drag's tick, kept whole or dropped (`timelineDragUpdated`, spec §11 #465).
    var onDragUpdate: (([ReelOp]) -> Void)?
    var onLiveEnd: ((String) -> Void)?
    /// A one-shot edit (a header toggle) as one undo step.
    var onEdit: ((String, [ReelOp]) -> Void)?
    /// A rename's commit, as its OWN undo step even when the click that ended it edits too (#69).
    var onGroupedEdit: ((String, [ReelOp]) -> Void)?
    /// Applies ops to the current handle PURELY and hands back the result,
    /// only so a gesture can learn the id the core is about to mint for an
    /// `add_track`. Nothing is mutated and no undo step is registered —
    /// `applying` is pure (spec §5.5), so this is a question.
    var onProbe: (([ReelOp]) -> ProjectSnapshot?)?
    /// `snapCandidates(excluding:)`, asked once per gesture — never per
    /// refresh: it is an FFI round-trip and a selection change would
    /// otherwise pay for one on every mouse-moved.
    var onSnapCandidates: (([UInt32]) -> [Ticks])?
    var onSnappingToggled: (() -> Void)?
    var onTrackHeightChanged: ((Int) -> Void)?
    /// The track context menu's Remove Track (`TimelineView+TrackMenu.swift`):
    /// the controller asks first when the track still holds clips.
    var onRemoveTrack: ((UInt32) -> Void)?
    var onActionSelected: ((UInt32, UInt32) -> Void)?

    // MARK: - Views

    private let scrollView = NSScrollView()
    let content = TimelineContentView()
    let ruler = TimelineRulerView()
    let headers = TimelineHeaderView()
    /// The three bar controls this view keeps a handle on. Internal rather
    /// than private because `TimelineBar.swift` builds them (this file is
    /// frozen at wiring — app/CLAUDE.md).
    var snapToggle: OptionCheckboxControl?
    var heightControl: OptionSegmentedControl?
    var selectionBlock: TimelineSelectionBlock?
    let zoomSlider = BlockSlider(
        value: 0.5, minValue: 0, maxValue: 1, target: nil, action: nil)

    /// Content-space origin of the two floating bands, refreshed on every
    /// scroll. The hit test needs them: the ruler is only "the ruler" where
    /// it is currently drawn.
    private(set) var pinnedX: CGFloat = 0
    private(set) var pinnedY: CGFloat = 0

    // MARK: - Gesture sessions (one stored property each)

    var clipDrag: ClipDragSession?
    var trim: TrimSession?
    var slip: SlipSession?
    var roll: RollSession?
    var marquee: RangeSession?
    var scrub: PlayheadSession?
    var markerDrag: MarkerDragSession?
    var fadeDrag: FadeHandleSession?
    var volumeDrag: VolumeLineSession?
    var trackDrag: TrackDragSession?
    var actionDrag: ActionDragSession?
    /// The band under the pointer (`TimelineActionDrag.swift`); nil while a drag is live.
    var bandHover: ActionBandHover? {
        didSet { if bandHover != oldValue { content.needsDisplay = true } }
    }

    /// The handle a clip drag started from, kept because the live preview
    /// changes `snapshot` under the gesture (a previewed `add_track` restacks
    /// every row) and the row → track mapping must not move with it.
    private var dragBase: ProjectSnapshot?
    /// The lane heights the same gesture started with — by track id for the
    /// DRAWING (a track whose kind the preview changed must not resize under
    /// the pointer) and by row for the row ARITHMETIC (`unclampedRow` has to
    /// keep answering against the grid the drag began on, or a previewed
    /// `add_track` would renumber the rows mid-drag).
    private var dragHeights: [UInt32: CGFloat] = [:]
    private var dragRowHeights: [CGFloat] = []
    /// Internal, not private, because `EditorViewController+Edge.swift`
    /// builds the slip and roll sessions from there (the same reason
    /// `TimelineBar.swift` forced the toolbar controls internal).
    var dragSnapper = TimelineSnapper(
        fps: .thirty, candidates: [], threshold: 1, enabled: false)

    /// The ghost drawn while a refused drop springs back (spec §4.4).
    private(set) var refusal: (from: CGRect, to: CGRect, progress: CGFloat)?
    private var refusalTimer: Timer?

    /// Thumbnails and peaks, kept off the draw path's disk.
    let caches = TimelineCaches()

    /// The inline editor used for a track or marker rename.
    // Internal, not private: TimelineView+Rename.swift relocates and ends
    // the field (the rule for the pieces an extension builds on).
    var renameField: NSTextField?
    var renameCommit: ((String) -> Void)?
    /// Where the open field belongs under the CURRENT layout — nil once its
    /// target is gone (`relocateRename`, TimelineView+Rename.swift).
    var renameRelocate: (() -> NSRect?)?

    // MARK: - Life cycle

    init() {
        super.init(frame: .zero)
        wantsLayer = true
        layer?.backgroundColor = DS.chromeBackground.cgColor

        let toolbar = buildToolbar()
        toolbar.translatesAutoresizingMaskIntoConstraints = false
        addSubview(toolbar)

        content.timeline = self
        ruler.timeline = self
        headers.timeline = self
        // ORDER, not habit: the header column goes in FIRST so the ruler
        // floats ABOVE it. The two bands overlap in exactly one square — the
        // 132 × 22 corner, and only once the pane has been scrolled
        // VERTICALLY — and that square is the RULER's: it fills it, borders
        // it and draws the nest breadcrumb in it, and the hit test answers
        // `.breadcrumb` for it. `TimelineView+NestScope.swift` carries the
        // argument and what was measured; the one line to keep in mind here
        // is that an open rename field is a real subview of a band, so
        // `beginRename` raises whichever band holds it.
        content.addSubview(headers)
        content.addSubview(ruler)

        scrollView.translatesAutoresizingMaskIntoConstraints = false
        scrollView.hasVerticalScroller = true
        scrollView.hasHorizontalScroller = true
        scrollView.autohidesScrollers = true
        scrollView.drawsBackground = true
        scrollView.backgroundColor = DS.timelineLane
        scrollView.documentView = content
        scrollView.contentView.postsBoundsChangedNotifications = true
        scrollView.contentView.postsFrameChangedNotifications = true
        addSubview(scrollView)

        NSLayoutConstraint.activate([
            toolbar.topAnchor.constraint(equalTo: topAnchor),
            toolbar.leadingAnchor.constraint(equalTo: leadingAnchor),
            toolbar.trailingAnchor.constraint(equalTo: trailingAnchor),
            toolbar.heightAnchor.constraint(equalToConstant: Self.toolbarHeight),
            scrollView.topAnchor.constraint(equalTo: toolbar.bottomAnchor),
            scrollView.leadingAnchor.constraint(equalTo: leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: trailingAnchor),
            scrollView.bottomAnchor.constraint(equalTo: bottomAnchor),
        ])

        NotificationCenter.default.addObserver(
            self, selector: #selector(clipViewMoved(_:)),
            name: NSView.boundsDidChangeNotification, object: scrollView.contentView)
        NotificationCenter.default.addObserver(
            self, selector: #selector(clipViewResized(_:)),
            name: NSView.frameDidChangeNotification, object: scrollView.contentView)
        NotificationCenter.default.addObserver(
            self, selector: #selector(mediaCacheChanged(_:)),
            name: .mediaCacheDidChange, object: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("TimelineView does not support NSCoder")
    }

    deinit {
        NotificationCenter.default.removeObserver(self)
        refusalTimer?.invalidate()
    }

    // NOTE: there is deliberately no `layout()` override — the property
    // `layout` (the metrics) already owns that name, and the two things a
    // resize has to do arrive as clip-view notifications anyway: a bounds
    // change is a scroll (re-pin the floating bands), a frame change is a
    // resize (rebuild the content size).

    // MARK: - Toolbar (spec §4.4's row)

    /// The 36 pt timeline bar. Its contents — the selection block, the eight
    /// edit actions the toolbar handed down, Snap, zoom and S/M/L — are
    /// `TimelineBar.swift`'s; only the three handles this view later refreshes
    /// come back here.
    private func buildToolbar() -> NSView {
        let parts = TimelineBar.build(owner: self)
        selectionBlock = parts.selection
        snapToggle = parts.snap
        heightControl = parts.size
        return parts.view
    }

    // MARK: - State in

    /// The one path from a changed project to the timeline. The controller
    /// calls it from `refreshFromDocument`, so a live gesture's every tick
    /// lands here too — which is exactly what makes the drag preview the
    /// core's own answer rather than a drawing of one.
    func update(
        snapshot: ProjectSnapshot, selection: Set<UInt32>, playhead: Ticks,
        inOutRange: (start: Ticks, end: Ticks)?, cacheDirectory: URL?
    ) {
        // The rows a header drag counted at its press are gone (spec §11 #780).
        if trackDrag != nil, self.snapshot.tracks.map(\.id) != snapshot.tracks.map(\.id) {
            trackDrag = nil
        }
        self.snapshot = snapshot
        self.selection = selection
        self.playhead = playhead
        self.inOutRange = inOutRange
        self.cacheDirectory = cacheDirectory
        selectionBlock?.update(snapshot: snapshot, selection: selection)
        rebuildLayout()
    }

    /// The cheap path: playback moves the playhead 30 times a second and
    /// nothing else changes.
    func setPlayhead(_ time: Ticks) {
        guard time != playhead else { return }
        playhead = time
        revealPlayhead()
        content.needsDisplay = true
        ruler.needsDisplay = true
    }

    // MARK: - Layout

    func rebuildLayout() {
        var next = TimelineLayout()
        next.canvas = snapshot.canvas
        next.trackCount = snapshot.tracks.count
        next.heightIndex = trackHeightIndex
        // Lane heights are per track KIND now, so they are classified here —
        // once per rebuild — and handed to the layout as plain numbers.
        next.rowHeights = TimelineLayout.rowHeights(
            for: snapshot, sizeIndex: trackHeightIndex,
            frozen: clipDrag == nil ? [:] : dragHeights)
        next.zoom = zoom
        next.duration = snapshot.duration
        next.viewport = scrollView.contentView.bounds.size
        layout = next

        let size = NSSize(width: layout.contentWidth, height: layout.contentHeight)
        if content.frame.size != size {
            content.frame = NSRect(origin: .zero, size: size)
        }
        pinFloatingBands()
        // A rename field sits at one layout's rects; it follows its target
        // to the new ones (TimelineView+Rename.swift says why it is not ended).
        relocateRename()
        content.needsDisplay = true
        zoomSlider.doubleValue = Double(Self.sliderValue(for: zoom))
        window?.invalidateCursorRects(for: content)
    }

    /// Spec §4.4's "pinned in `scroll(_:)`": AppKit delivers a scroll as a
    /// bounds change on the clip view, and this is the handler.
    private func pinFloatingBands() {
        let visible = scrollView.contentView.bounds
        invalidateMatteBrackets(movingTo: max(visible.minX, 0))
        pinnedX = max(visible.minX, 0)
        pinnedY = max(visible.minY, 0)
        ruler.frame = NSRect(
            x: 0, y: pinnedY, width: layout.contentWidth, height: TimelineLayout.rulerHeight)
        headers.frame = NSRect(
            x: pinnedX, y: TimelineLayout.rulerHeight, width: TimelineLayout.headerWidth,
            height: max(layout.contentHeight - TimelineLayout.rulerHeight, 0))
        ruler.needsDisplay = true
        headers.needsDisplay = true
        // The breadcrumb's tooltip is a RECT on the content view in content
        // coordinates, and the corner it covers moves with the scroll like
        // everything else pinned here.
        syncBreadcrumbTooltip()
    }

    @objc private func clipViewMoved(_ note: Notification) {
        pinFloatingBands()
    }

    /// The pane was resized: the content size (and so a Fit zoom) depends on
    /// the viewport, so the whole layout is rebuilt rather than re-pinned.
    @objc private func clipViewResized(_ note: Notification) {
        rebuildLayout()
    }

    @objc private func mediaCacheChanged(_ note: Notification) {
        guard let media = note.userInfo?[MediaImporter.mediaIDKey] as? UInt32 else { return }
        let kind = note.userInfo?[MediaImporter.cacheKindKey] as? String
        let replaced = note.userInfo?[MediaImporter.replacedKey] as? Bool ?? false
        caches.invalidate(media: media, kind: kind, replaced: replaced)
        content.needsDisplay = true
    }

    // MARK: - Zoom and scrolling

    static func sliderValue(for zoom: CGFloat) -> CGFloat {
        let span = log(TimelineLayout.maxZoom / TimelineLayout.minZoom)
        return min(max(log(zoom / TimelineLayout.minZoom) / span, 0), 1)
    }

    static func zoom(forSlider value: CGFloat) -> CGFloat {
        let span = log(TimelineLayout.maxZoom / TimelineLayout.minZoom)
        return TimelineLayout.minZoom * exp(min(max(value, 0), 1) * span)
    }

    /// Internal: the bar owns the slider and points it back here.
    @objc func zoomSliderChanged(_ sender: NSSlider) {
        let anchor = scrollView.contentView.bounds.midX
        setZoom(Self.zoom(forSlider: CGFloat(sender.doubleValue)), anchoredAt: anchor)
    }

    /// Zooms about a content-space x, keeping the time under it in place —
    /// what a pinch and ⌘= expect and what a naive "set the zoom" never does.
    func setZoom(_ next: CGFloat, anchoredAt anchorX: CGFloat) {
        let clamped = min(max(next, TimelineLayout.minZoom), TimelineLayout.maxZoom)
        guard abs(clamped - zoom) > 0.0001 else { return }
        let time = layout.time(atX: anchorX)
        let offset = anchorX - scrollView.contentView.bounds.minX
        zoom = clamped
        rebuildLayout()
        scroll(toX: layout.x(for: time) - offset)
    }

    /// ⇧Z — the whole project across the window (spec §4.4).
    func fit() {
        let width = scrollView.contentView.bounds.width
        guard width > 40 else { return }
        zoom = TimelineLayout.fitZoom(duration: snapshot.duration, width: width)
        rebuildLayout()
        scroll(toX: 0)
    }

    /// Internal, not private: `MediaReveal.swift` scrolls a clip found in the
    /// Media tab into view and must land it where `revealPlayhead` lands the
    /// playhead. The body stays here (this file is frozen at wiring), the
    /// caller is one line in an extension.
    func scroll(toX x: CGFloat) {
        let clip = scrollView.contentView
        let maxX = max(layout.contentWidth - clip.bounds.width, 0)
        clip.scroll(to: NSPoint(x: min(max(x, 0), maxX), y: clip.bounds.minY))
        scrollView.reflectScrolledClipView(clip)
        pinFloatingBands()
    }

    /// Auto-scroll: keeps the playhead in view while it runs (spec §4.4).
    ///
    /// Internal, not private, for `EditorViewController+NestScope.swift`:
    /// entering or leaving a nest re-roots the whole view, and `setPlayhead`
    /// above guards on `time != playhead` — which a scope change can leave
    /// equal — so that one caller has to ask for the reveal by name. The body
    /// stays here (this file is frozen at wiring), as `scroll(toX:)`'s does.
    func revealPlayhead() {
        let clip = scrollView.contentView
        let x = layout.x(for: playhead)
        let left = clip.bounds.minX + TimelineLayout.headerWidth + 24
        let right = clip.bounds.maxX - 24
        guard x < left || x > right else { return }
        scroll(toX: x - TimelineLayout.headerWidth - clip.bounds.width * 0.35)
    }

    // MARK: - Refusal

    /// A drop the core refused springs back instead of just beeping
    /// (spec §4.4). The ghost is drawn by `TimelineContentView`; this only
    /// runs the clock.
    func flashRefusal(from: CGRect, to: CGRect) {
        refusalTimer?.invalidate()
        refusal = (from: from, to: to, progress: 0)
        let started = Date()
        refusalTimer = Timer.scheduledTimer(withTimeInterval: 1.0 / 60, repeats: true) {
            [weak self] timer in
            guard let self = self else {
                timer.invalidate()
                return
            }
            let progress = CGFloat(Date().timeIntervalSince(started) / 0.22)
            if progress >= 1 {
                timer.invalidate()
                self.refusalTimer = nil
                self.refusal = nil
            } else {
                self.refusal?.progress = progress
            }
            self.content.needsDisplay = true
        }
    }

    // MARK: - Inline rename

    /// One editor for both renames (a track header, a marker). It is a real
    /// subview of the floating band it edits, which is why those bands let
    /// their subviews be hit even though they refuse hits themselves.
    func beginRename(
        in host: NSView, frame: NSRect, text: String, relocate: (() -> NSRect?)? = nil,
        commit: @escaping (String) -> Void
    ) {
        // Whatever else is being typed into commits FIRST, refresh and all:
        // a commit's refresh rebuilds the layout, and a field added before it
        // ran would be relocated (or ended) under the first-responder handoff.
        _ = window?.makeFirstResponder(nil)
        endRename()
        let field = NSTextField(string: text)
        field.frame = frame
        field.font = DS.sans(11)
        field.isBordered = true
        field.isBezeled = true
        field.drawsBackground = true
        field.focusRingType = .none
        field.delegate = self
        // While a field is open, the band that HOLDS it is the front-most
        // band — or a track's field, which sits at its ROW's top, disappears
        // under the ruler on the top, partly scrolled row (`init` above and
        // `TimelineView+NestScope.swift` for why the ruler is up there; that
        // file argues why this is unconditional and what it costs).
        // `endRename` gives the corner back.
        //
        // Before the field is added, never after:
        // `addSubview(_:positioned:relativeTo:)` MOVES a view that is already
        // a subview, which would take the field editor out of the hierarchy
        // and end the editing it had just been given.
        if host !== content { content.addSubview(host, positioned: .above, relativeTo: nil) }
        host.addSubview(field)
        renameField = field
        renameRelocate = relocate
        let original = text.trimmingCharacters(in: .whitespacesAndNewlines)
        renameCommit = { value in
            // Unchanged is not a rename: on a clip it would pin the fallback
            // as an own name; on a track or a marker it is the core's identity.
            guard value != original else { return }
            commit(value)
        }
        if window?.makeFirstResponder(field) != true {
            endRename()
            window?.makeFirstResponder(window?.contentView)
        }
    }

    func endRename() {
        guard let field = renameField else { return }
        field.removeFromSuperview()
        renameField = nil
        renameCommit = nil
        renameRelocate = nil
        // The corner belongs to the ruler again, whether or not `beginRename`
        // raised a band over it: this is the one place the order is restored,
        // and it runs only when a field was actually open.
        content.addSubview(ruler, positioned: .above, relativeTo: headers)
        // Removing the view that holds the field editor ends its editing —
        // the commit below runs from inside that — and AppKit then hands
        // first responder to the WINDOW, after the callback restored the
        // root. Back to the root, or the bare-key map is dead until a click.
        if window?.firstResponder === window { window?.makeFirstResponder(window?.contentView) }
    }

    func controlTextDidEndEditing(_ obj: Notification) {
        guard let field = obj.object as? NSTextField, field === renameField else { return }
        let value = field.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
        let commit = renameCommit
        endRename()
        // Back to the editor's root view: it is what holds the bare-key map
        // (Space, W, E …), and leaving the window itself as first responder
        // would silently drop every one of them.
        window?.makeFirstResponder(window?.contentView)
        guard !value.isEmpty else { return }
        commit?(value)
    }

    // MARK: - Gestures

    /// Everything a session needs to snap, built once per gesture so the
    /// candidate list is not re-fetched from the core on every mouse-moved.
    func makeSnapper(excluding clips: [UInt32], suppressed: Bool) -> TimelineSnapper {
        let core = onSnapCandidates?(clips) ?? []
        return TimelineSnapper(
            fps: snapshot.canvas.fps,
            candidates: TimelineSnapper.candidates(
                core: core, playhead: playhead, range: inOutRange),
            threshold: layout.snapThreshold,
            enabled: snappingEnabled && !suppressed)
    }

    /// Mouse-down. Picks the session that owns the hit and starts it; a click
    /// that only changes the selection starts none.
    func beginGesture(
        hit: TimelineHit, at point: CGPoint, flags: NSEvent.ModifierFlags, clicks: Int
    ) {
        endRename()
        let suppressed = flags.contains(.command)
        switch hit.resolvingVolumeLine(flags: flags, clicks: clicks) {
        case .none, .corner:
            break

        case .breadcrumb(let level):
            // The FIRST press only. AppKit delivers a double-click as two
            // mouse-downs (clickCount 1, then 2), and this cell is a BUTTON
            // that has already acted on the first: the trail is one component
            // shorter by the time the second arrives, `cornerHit` reads the
            // NEW trail, and the pair came out two levels for one gesture
            // (`TimelineView+NestScope.swift`).
            if clicks < 2 { onBreadcrumb?(level) }

        case .ruler(let time):
            var session = PlayheadSession(time: time, wasPlaying: false)
            dragSnapper = makeSnapper(excluding: [], suppressed: suppressed)
            session.update(time: time, snapper: dragSnapper)
            scrub = session
            onScrub?(session.time)

        case .marker(let id):
            guard let marker = snapshot.marker(id) else { break }
            if clicks == 2 {
                renameMarker(marker)
                break
            }
            dragSnapper = makeSnapper(excluding: [], suppressed: suppressed)
            markerDrag = MarkerDragSession(marker: id, original: marker.time, time: marker.time)
            onLiveBegin?()

        case .header(let row):
            guard let track = track(atRow: row) else { break }
            if clicks == 2 {
                renameTrack(track, row: row)
                break
            }
            if flags.contains(.option) {
                selectClipsOnTrack(track.id)
                break
            }
            trackDrag = TrackDragSession(
                track: track.id, originalRow: row, trackCount: snapshot.tracks.count, row: row)

        case .headerButton(let row, let button):
            toggleHeader(button, row: row)

        case .clip(let id):
            // ⌥⇧ before the selection, deliberately: `selectClip` reads ⇧ as
            // "toggle membership" and would drop the clip out of the
            // selection on the way into its own slip.
            if flags.contains(.option), flags.contains(.shift) {
                beginSlip(id, at: point, flags: flags)
                break
            }
            // A double-click on a NEST clip goes INSIDE it (road map 2's
            // phase 9) — above the rename branch, so opening wins where both
            // could apply, which is the stronger meaning of the gesture in
            // every editor that has both. The consequence is a REMOVAL and is
            // said out loud in `EditorViewController+NestScope.swift`: a nest
            // clip loses rename-by-double-click, keeping ⇧⌘R, Clip ▸ Rename…
            // and the Clip tab's header field. Like the ⌥⇧ slip above it
            // short-circuits before `selectClip`.
            if clicks == 2, snapshot.clip(id)?.source.nestID != nil {
                onOpenNest?(id)
                break
            }
            // A double-click renames (TimelineView+Rename.swift) — also
            // before the selection, for the same reason.
            if clicks == 2 {
                beginClipRename(id)
                break
            }
            selectClip(id, flags: flags)
            beginClipDrag(anchor: id, at: point, flags: flags)

        case .clipEdge(let id, let edge):
            if flags.contains(.option), flags.contains(.shift) {
                beginRoll(id, edge: edge, flags: flags)
                break
            }
            selectClip(id, flags: flags)
            beginTrim(id, edge: edge, flags: flags)

        case .fade(let id, let edge):
            guard let clip = snapshot.clip(id) else { break }
            let props = clip.audioProps
            fadeDrag = FadeHandleSession(
                clip: id, edge: edge, clipStart: clip.start, clipEnd: clip.end,
                length: edge == .start ? props.fadeIn : props.fadeOut)
            onLiveBegin?()

        case .volumeLine(let id, let time):
            selectClip(id, flags: [])
            beginVolumeLine(id, at: point, time: time, flags: flags)

        case .action(let clip, let action):
            selectClip(clip, flags: [])
            onActionSelected?(clip, action)
            beginActionDrag(clip: clip, action: action, mode: .move, at: point)

        case .actionEdge(let clip, let action, let edge):
            selectClip(clip, flags: [])
            onActionSelected?(clip, action)
            beginActionDrag(clip: clip, action: action, mode: .resize(edge), at: point)

        case .lane(let row, let time):
            // A double-click in empty lane space closes the gap it landed
            // in. The single click AppKit delivered first started and ended
            // a marquee, which registers nothing.
            if clicks == 2 {
                closeGap(row: row, at: time)
                break
            }
            beginMarquee(at: point, flags: flags)

        case .outside:
            // Above the first lane or below the last: the same band, with
            // no row to close a gap in, so a double-click is two bands.
            beginMarquee(at: point, flags: flags)
        }
        content.needsDisplay = true
    }

    /// Mouse-dragged. Exactly one session is live; each one turns the pointer
    /// into its own ops and pushes them at the document as a live edit.
    func continueGesture(at point: CGPoint, flags: NSEvent.ModifierFlags) {
        let time = layout.time(atX: point.x)
        // ⌘ suppresses snapping while the drag is in flight, not only at the
        // press — and the threshold follows a mid-drag zoom. Only the flags
        // and the radius are rebuilt; the candidate list stays the one the
        // gesture fetched, so this costs nothing.
        dragSnapper = TimelineSnapper(
            fps: dragSnapper.fps, candidates: dragSnapper.candidates,
            threshold: layout.snapThreshold,
            enabled: snappingEnabled && !flags.contains(.command))
        if var session = scrub {
            session.update(time: time, snapper: dragSnapper)
            scrub = session
            onScrub?(session.time)
        } else if var session = clipDrag {
            // Rows are read from the layout the gesture STARTED with: a
            // previewed `add_track` restacks the live one under the pointer.
            var base = layout
            base.trackCount = session.trackCount
            base.rowHeights = dragRowHeights
            session.update(time: time, row: base.unclampedRow(atY: point.y), snapper: dragSnapper)
            clipDrag = session
            onDragUpdate?(session.ops(destination: destination(for: session)))
        } else if var session = trim {
            session.update(time: time, snapper: dragSnapper)
            trim = session
            onLiveUpdate?([session.op])
        } else if var session = slip {
            session.update(time: time)
            slip = session
            onLiveUpdate?([session.op])
        } else if var session = roll {
            session.update(time: time, snapper: dragSnapper)
            roll = session
            onLiveUpdate?([session.op])
        } else if var session = markerDrag {
            session.update(time: time, snapper: dragSnapper)
            markerDrag = session
            onLiveUpdate?([session.op])
        } else if var session = fadeDrag {
            session.update(time: time, fps: snapshot.canvas.fps)
            fadeDrag = session
            onLiveUpdate?([session.op])
        } else if volumeDrag != nil {
            continueVolumeLine(at: point)
        } else if var session = marquee {
            session.current = point
            marquee = session
            selection = session.selection(in: snapshot, layout: layout)
            onSelectionSwept?(selection)
        } else if var session = trackDrag {
            session.update(row: layout.unclampedRow(atY: point.y))
            trackDrag = session
            headers.needsDisplay = true  // they draw its line, and nothing else marks them
        } else if actionDrag != nil {
            continueActionDrag(at: point)
        }
        content.needsDisplay = true
    }

    /// Mouse-up. Closes the live edit as ONE undo step, and springs a refused
    /// drop back to where it came from.
    func endGesture(at point: CGPoint, flags: NSEvent.ModifierFlags) {
        if scrub != nil {
            scrub = nil
            onScrubEnded?()
        } else if let session = clipDrag {
            clipDrag = nil
            onLiveEnd?(session.duplicating ? "Duplicate Clips" : "Move Clips")
            checkRefusal(of: session)
            dragBase = nil
            dragHeights = [:]
            dragRowHeights = []
        } else if let session = trim {
            trim = nil
            onLiveEnd?(session.isRateStretch ? "Rate Stretch" : "Trim Clip")
        } else if slip != nil {
            slip = nil
            onLiveEnd?("Slip")
        } else if roll != nil {
            roll = nil
            onLiveEnd?("Roll")
        } else if markerDrag != nil {
            markerDrag = nil
            onLiveEnd?("Move Marker")
        } else if fadeDrag != nil {
            fadeDrag = nil
            onLiveEnd?("Set Fade")
        } else if volumeDrag != nil {
            endVolumeLine()
        } else if marquee != nil {
            marquee = nil
        } else if let session = trackDrag {
            trackDrag = nil
            if let op = session.op, session.didMove {
                onEdit?("Reorder Track", [op])
            }
        } else if actionDrag != nil {
            endActionDrag()
        }
        content.needsDisplay = true
        headers.needsDisplay = true
    }

    /// Compares what the drag asked for with what the core did. `onLiveEnd`
    /// has already published, so `snapshot` is the answer: it landed when
    /// every dragged clip, or on ⌥ its copy, is where the core's rule puts
    /// it, past the lanes on the track the drop made
    /// (`ClipDragSession.landed`). Anything else springs back (#465).
    private func checkRefusal(of session: ClipDragSession) {
        let created = session.createdTrack
        guard session.didMove, !session.needsNewTrack || created != nil, let base = dragBase,
              let anchor = snapshot.clip(session.anchor)
        else { return }
        func lane(of clip: ClipSnapshot) -> Int? {
            snapshot.trackIndex(of: clip.track).map { layout.row(forTrackIndex: $0) }
        }
        let known = Set(base.clips.map { $0.id })
        let copies = snapshot.clips.filter { !known.contains($0.id) }
        let landed = session.landed(
            base: base, now: snapshot, destination: created ?? destination(for: session))
        guard !landed else { return }
        let nearest = copies.min {
            abs($0.start - session.proposedStart) < abs($1.start - session.proposedStart)
        }
        let clip = session.duplicating ? nearest ?? anchor : anchor
        guard let landedRow = lane(of: clip) else { return }
        let row = min(max(session.row, 0), max(layout.trackCount - 1, 0))
        // Both ends of the springback are the clip's BODY, not its lane rect:
        // the redesign insets a bar 3 pt top and bottom
        // (`TimelineContentView.bodyRect`), so a ghost built from the lane
        // would be a taller rectangle than the clip it claims to be — and it
        // is drawn on the clip's own corner radius, over the clip, where the
        // difference is the whole point of the animation.
        var ghost = TimelineContentView.bodyRect(layout.clipRect(clip, row: row))
        ghost.origin.x = layout.x(for: session.proposedStart)
        flashRefusal(
            from: ghost,
            to: TimelineContentView.bodyRect(layout.clipRect(clip, row: landedRow)))
    }

    private func beginClipDrag(anchor: UInt32, at point: CGPoint, flags: NSEvent.ModifierFlags) {
        guard let clip = snapshot.clip(anchor),
              let index = snapshot.trackIndex(of: clip.track),
              !snapshot.tracks[index].locked
        else { return }
        let ids = selection.contains(anchor) ? Array(selection) : [anchor]
        let dragged = snapshot.clips.filter { ids.contains($0.id) }
        guard !dragged.isEmpty else { return }

        // Every id the ops will need, probed against the handle the gesture
        // is about to snapshot — the ONE moment the current project and the
        // live-edit base are the same thing.
        let existingTracks = Set(snapshot.tracks.map { $0.id })
        let count = snapshot.tracks.count
        let top = probeTrack([.addTrack(index: count)], existing: existingTracks)
        let bottom = probeTrack([.addTrack(index: 0)], existing: existingTracks)

        dragBase = snapshot
        dragHeights = TimelineLayout.trackHeights(
            for: snapshot, sizeIndex: trackHeightIndex)
        dragRowHeights = layout.rowHeights
        dragSnapper = makeSnapper(excluding: ids, suppressed: flags.contains(.command))
        clipDrag = ClipDragSession(
            clips: ids, anchor: anchor, anchorStart: clip.start,
            anchorRow: layout.row(forTrackIndex: index),
            grabTime: layout.time(atX: point.x),
            spanStart: dragged.map { $0.start }.min() ?? clip.start,
            trackCount: count, duplicating: flags.contains(.option),
            newTrackTop: top, newTrackBottom: bottom,
            row: layout.row(forTrackIndex: index))
        onLiveBegin?()
    }

    private func probeTrack(_ ops: [ReelOp], existing: Set<UInt32>) -> UInt32? {
        guard let probed = onProbe?(ops) else { return nil }
        return probed.tracks.first { !existing.contains($0.id) }?.id
    }

    private func beginTrim(_ id: UInt32, edge: TimelineEdge, flags: NSEvent.ModifierFlags) {
        guard let clip = snapshot.clip(id),
              let index = snapshot.trackIndex(of: clip.track),
              !snapshot.tracks[index].locked
        else { return }
        let frame = max(snapshot.canvas.fps.frameDuration, 1)
        dragSnapper = makeSnapper(excluding: [id], suppressed: flags.contains(.command))
        trim = TrimSession(
            clip: id, edge: edge,
            stretch: flags.contains(.option) && clip.source.hasSourceBound,
            alone: clip.isLinkedSound,
            originalStart: clip.start, originalEnd: clip.end, frame: frame,
            time: edge == .start ? clip.start : clip.end)
        onLiveBegin?()
    }

    /// The destination track id for the row a drag is over, or nil to leave
    /// every clip on its own track. Read from the gesture's base handle.
    private func destination(for session: ClipDragSession) -> UInt32? {
        guard let base = dragBase, session.row != session.anchorRow,
              (0..<base.tracks.count).contains(session.row)
        else { return nil }
        return base.tracks[base.tracks.count - 1 - session.row].id
    }

    /// ⌥-click a track header: every clip on it (spec §9). Here rather than
    /// in `EditorViewController+Edge.swift` only because `selection` is
    /// `private(set)` — it is the same view-state channel `selectClip` and
    /// the marquee use, and registers no undo step.
    private func selectClipsOnTrack(_ track: UInt32) {
        let ids = Set(snapshot.clips.filter { $0.track == track }.map { $0.id })
        guard selection != ids else { return }
        selection = ids
        onSelectionSwept?(selection)
    }

    /// A press on empty timeline space — a lane's gap, or above or below
    /// the lanes: a bare press clears the selection and ⇧ keeps it, then the
    /// band starts (`RangeSession`). One body for `.lane` and `.outside`, so
    /// the two places a band can start cannot drift apart. The clear is
    /// posted at the press rather than at the first drag, which is what
    /// makes a bare CLICK on empty space deselect.
    private func beginMarquee(at point: CGPoint, flags: NSEvent.ModifierFlags) {
        if !flags.contains(.shift), !selection.isEmpty {
            selection = []
            onSelectionChanged?(selection)
        }
        marquee = RangeSession(
            origin: point, additive: flags.contains(.shift), base: selection, current: point)
    }

    private func selectClip(_ id: UInt32, flags: NSEvent.ModifierFlags) {
        if flags.contains(.shift) {
            if selection.contains(id) {
                selection.remove(id)
            } else {
                selection.insert(id)
            }
        } else if !selection.contains(id) {
            selection = [id]
        }
        onSelectionChanged?(selection)
    }

    private func toggleHeader(_ button: TimelineHeaderButton, row: Int) {
        guard let track = track(atRow: row) else { return }
        toggle(button, on: track)
    }

    private func renameTrack(_ track: TrackSnapshot, row: Int) {
        beginRename(
            in: headers, frame: trackRenameFrame(row: row), text: track.name,
            relocate: trackRenameRelocator(track.id)
        ) { [weak self] name in
            self?.onGroupedEdit?("Rename Track", [.setTrack(track: track.id, name: name)])
        }
    }

    private func renameMarker(_ marker: MarkerSnapshot) {
        beginRename(
            in: ruler, frame: markerRenameFrame(marker), text: marker.name,
            relocate: markerRenameRelocator(marker.id)
        ) { [weak self] name in
            self?.onGroupedEdit?("Rename Marker", [.setMarker(marker: marker.id, name: name)])
        }
    }

    // MARK: - Shared lookups (the drawing views use these too)

    func track(atRow row: Int) -> TrackSnapshot? {
        let index = layout.trackIndex(forRow: row)
        return snapshot.tracks.indices.contains(index) ? snapshot.tracks[index] : nil
    }

    /// True when the clip contributes samples, i.e. deserves a waveform and
    /// fade handles. A nest clip has no media but does have a mix — the core
    /// gives it audio props exactly when something inside it sings, and its
    /// fades apply to all of that (`core/src/audio.rs`) — so it gets the
    /// handles. There is no waveform to draw for one; `drawWaveform` finds no
    /// media and returns.
    func hasAudio(_ clip: ClipSnapshot) -> Bool {
        guard clip.enabled.audio else { return false }
        if case .nest = clip.source { return clip.audio != nil }
        guard let media = snapshot.media(for: clip) else { return false }
        return media.hasAudio
    }

    /// True when the clip contributes pixels — a filmstrip goes here.
    func hasVideo(_ clip: ClipSnapshot) -> Bool {
        guard clip.enabled.video else { return false }
        switch clip.source {
        case .media, .still, .image: return snapshot.media(for: clip)?.hasVideo ?? false
        case .text, .shape, .graphic, .nest, .adjustment: return false
        }
    }

    /// Source time under a timeline time, for the filmstrip and the waveform.
    /// Source advances at `speed` per timeline tick (spec §6 `set_speed`).
    ///
    /// **Mirrored when the clip plays backwards** (`ReverseMirror`, spec §11
    /// D4-6): the caches both callers index are the FORWARD file's, while `in`
    /// and this offset are measured in the stream the clip PLAYS. It is inside
    /// this function so the filmstrip and the waveform cannot diverge; the
    /// compositor needs no mirror because it swaps the asset instead.
    static func sourceTime(of clip: ClipSnapshot, in media: MediaSnapshot, at t: Ticks) -> Ticks {
        let rate = clip.speed > 0 ? clip.speed : 1
        let offset = Double(t - clip.start) * rate
        let source = clip.source.sourceIn + TimelineLayout.ticks(clamping: offset)
        guard clip.source.isReversed else { return source }
        return ReverseMirror.mirrored(source, about: media.duration)
    }
}

// MARK: - Caches

/// Thumbnails and waveform peaks, kept out of `draw(_:)`'s way.
///
/// `MediaImporter` writes both to the document's cache directory; reading a
/// peaks file is a whole-file read and a filmstrip is one file per tile, so a
/// redraw that went to disk every time would make scrolling crawl. Misses are
/// remembered too — a project whose caches have not been generated yet must
/// not re-stat the same missing file sixty times a second.
final class TimelineCaches {
    private var thumbnailCache: [String: CGImage] = [:]
    private var thumbnailMisses: Set<String> = []
    private var peakCache: [UInt32: [Float]] = [:]
    private var peakMisses: Set<UInt32> = []

    /// Well past a screenful of tiles; the whole table is dropped rather than
    /// evicted one by one, because the next scroll refills what it needs.
    private static let thumbnailLimit = 800

    /// `index` is a whole second of SOURCE time, which is how
    /// `MediaImporter` names the files.
    func thumbnail(media: UInt32, index: Int, in directory: URL) -> CGImage? {
        let key = "\(media)/\(index)"
        if let image = thumbnailCache[key] { return image }
        if thumbnailMisses.contains(key) { return nil }
        guard let image = MediaImporter.loadThumbnail(for: media, index: index, in: directory)
        else {
            thumbnailMisses.insert(key)
            return nil
        }
        if thumbnailCache.count >= Self.thumbnailLimit {
            thumbnailCache.removeAll(keepingCapacity: true)
        }
        thumbnailCache[key] = image
        return image
    }

    /// 100 buckets per second of source, mono, max magnitude.
    func peaks(media: UInt32, in directory: URL) -> [Float]? {
        if let cached = peakCache[media] { return cached }
        if peakMisses.contains(media) { return nil }
        guard let loaded = MediaImporter.loadPeaks(for: media, in: directory) else {
            peakMisses.insert(media)
            return nil
        }
        peakCache[media] = loaded
        return loaded
    }

    /// Called for every `.mediaCacheDidChange`. Thumbnails post repeatedly as
    /// they land, so only the misses need clearing there — a tile already
    /// read is still the same tile. That is true while a strip is being
    /// filled in and false once it has been REPLACED (a relink, a changed
    /// file), which is what `replaced` says: then the hits go too, or the old
    /// film's tiles stay on screen until the 800-entry drop.
    func invalidate(media: UInt32, kind: String?, replaced: Bool = false) {
        if kind == MediaImporter.peaksKind || kind == nil {
            peakCache.removeValue(forKey: media)
            peakMisses.remove(media)
        }
        if kind == MediaImporter.thumbsKind || kind == nil {
            let prefix = "\(media)/"
            thumbnailMisses = thumbnailMisses.filter { !$0.hasPrefix(prefix) }
            if replaced { thumbnailCache = thumbnailCache.filter { !$0.key.hasPrefix(prefix) } }
        }
    }

    func purge() {
        thumbnailCache.removeAll()
        thumbnailMisses.removeAll()
        peakCache.removeAll()
        peakMisses.removeAll()
    }
}

// MARK: - Drawing helpers

/// The few paint primitives the three timeline views share. Free of state so
/// either view can call them mid-`draw`.
enum TimelineDraw {
    /// A `CGImage` the right way up in a FLIPPED view — `CGContext.draw`
    /// alone puts every thumbnail on its head here.
    static func image(_ image: CGImage, in rect: CGRect) {
        guard let context = NSGraphicsContext.current?.cgContext, rect.width > 0, rect.height > 0
        else { return }
        context.saveGState()
        context.translateBy(x: rect.minX, y: rect.minY + rect.height)
        context.scaleBy(x: 1, y: -1)
        context.draw(image, in: CGRect(x: 0, y: 0, width: rect.width, height: rect.height))
        context.restoreGState()
    }

    /// 45° hatching — a locked track and a transition overlap both wear it.
    /// The transition asks for the redesign's 3 pt line on 7 pt spacing; the
    /// locked track keeps the hairline it has always had, which is why the
    /// width is a defaulted parameter rather than a new constant.
    static func hatch(
        _ rect: CGRect, color: NSColor, spacing: CGFloat = 7, lineWidth: CGFloat = 1
    ) {
        guard rect.width > 0, rect.height > 0 else { return }
        NSGraphicsContext.current?.saveGraphicsState()
        NSBezierPath(rect: rect).addClip()
        color.setStroke()
        let path = NSBezierPath()
        path.lineWidth = lineWidth
        var x = rect.minX - rect.height
        while x < rect.maxX {
            path.move(to: NSPoint(x: x, y: rect.maxY))
            path.line(to: NSPoint(x: x + rect.height, y: rect.minY))
            x += spacing
        }
        path.stroke()
        NSGraphicsContext.current?.restoreGraphicsState()
    }

    /// A one-line label clipped to `rect`, drawn from its top-left.
    static func label(
        _ text: String, in rect: CGRect, font: NSFont, color: NSColor, centered: Bool = false
    ) {
        guard rect.width > 6, !text.isEmpty else { return }
        let attributes: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: color]
        let size = text.size(withAttributes: attributes)
        NSGraphicsContext.current?.saveGraphicsState()
        NSBezierPath(rect: rect).addClip()
        let x = centered ? rect.midX - size.width / 2 : rect.minX
        text.draw(at: NSPoint(x: x, y: rect.minY), withAttributes: attributes)
        NSGraphicsContext.current?.restoreGraphicsState()
    }

    /// An SF Symbol tinted and centred, falling back to a glyph — the
    /// `GhostButton` rule, for the header toggles that are not buttons.
    static func symbol(_ name: String, fallback: String, in rect: CGRect, tint: NSColor) {
        if let icon = NSImage(systemSymbolName: name, accessibilityDescription: nil)?
            .withSymbolConfiguration(NSImage.SymbolConfiguration(pointSize: 11, weight: .regular))?
            .tinted(with: tint)
        {
            let size = icon.size
            icon.draw(
                in: NSRect(
                    x: rect.midX - size.width / 2, y: rect.midY - size.height / 2,
                    width: size.width, height: size.height))
            return
        }
        label(
            fallback,
            in: CGRect(x: rect.minX, y: rect.midY - 6, width: rect.width, height: 12),
            font: DS.sans(10), color: tint, centered: true)
    }
}

// MARK: - Content view

/// The scroll view's document view: the lanes, the clips, the playhead line,
/// and ALL of the timeline's mouse handling (the ruler and the header column
/// float above it but refuse hits, so this view alone decides what is under
/// the pointer — see `TimelineView`'s note).
///
/// One clip's paint is `TimelineClipDrawing.swift` — the body, the name strip,
/// the filmstrip and the waveform — because that is where the redesign's work
/// went and this file is frozen at wiring (app/CLAUDE.md).
final class TimelineContentView: NSView {
    weak var timeline: TimelineView?

    override var isFlipped: Bool { true }

    /// The editor's root view keeps first responder so the bare-key map
    /// (Space, W, E, …) keeps working while the timeline is clicked.
    override var acceptsFirstResponder: Bool { false }

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("TimelineContentView does not support NSCoder")
    }

    // MARK: Regions

    /// Spec §4.4's split: a filmstrip over a waveform on a video clip with
    /// sound, the whole bar for one that has only the one.
    static func regions(
        in rect: CGRect, hasVideo: Bool, hasAudio: Bool
    ) -> (video: CGRect, audio: CGRect) {
        switch (hasVideo, hasAudio) {
        case (true, true):
            let top = (rect.height * 0.56).rounded()
            return (
                CGRect(x: rect.minX, y: rect.minY, width: rect.width, height: top),
                CGRect(
                    x: rect.minX, y: rect.minY + top, width: rect.width,
                    height: rect.height - top)
            )
        case (true, false): return (rect, .zero)
        case (false, true): return (.zero, rect)
        case (false, false): return (.zero, .zero)
        }
    }

    /// The square handle for one fade, at the audio region's corner when the
    /// fade is zero and at the fade's end once it has been dragged in.
    static func fadeRect(
        _ clip: ClipSnapshot, edge: TimelineEdge, audio: CGRect, layout: TimelineLayout
    ) -> CGRect {
        let props = clip.audioProps
        let side = TimelineLayout.fadeHandle
        let time = edge == .start ? clip.start + props.fadeIn : clip.end - props.fadeOut
        let x = min(max(layout.x(for: time), audio.minX), max(audio.maxX - side, audio.minX))
        return CGRect(x: x - (edge == .start ? 0 : side), y: audio.minY, width: side, height: side)
    }

    // MARK: Hit testing

    func hit(at point: CGPoint) -> TimelineHit {
        guard let owner = timeline else { return .none }
        let layout = owner.layout
        let snapshot = owner.snapshot

        if point.y >= owner.pinnedY, point.y < owner.pinnedY + TimelineLayout.rulerHeight {
            if point.x < owner.pinnedX + TimelineLayout.headerWidth { return owner.cornerHit }
            for marker in snapshot.markers
            where abs(layout.x(for: marker.time) - point.x) <= 6 {
                return .marker(marker.id)
            }
            return .ruler(max(layout.time(atX: point.x), 0))
        }

        if point.x < owner.pinnedX + TimelineLayout.headerWidth {
            guard let row = layout.row(atY: point.y) else { return .none }
            let local = CGPoint(x: point.x - owner.pinnedX, y: point.y - layout.rowTop(row))
            let lane = layout.trackHeight(row: row)
            if let button = TimelineHeaderView.button(at: local, height: lane) {
                return .headerButton(row: row, button: button)
            }
            return .header(row: row)
        }

        guard let row = layout.row(atY: point.y) else { return .outside }
        guard let track = owner.track(atRow: row) else { return .none }
        for clip in snapshot.clips(onTrack: track.id) {
            let rect = layout.clipRect(clip, row: row)
            guard point.x >= rect.minX - 1, point.x <= rect.maxX + 1 else { continue }
            guard !track.locked else { return .clip(clip.id) }
            if owner.hasAudio(clip) {
                // The same rectangle the waveform is drawn in
                // (`TimelineClipDrawing.contentRect`), never the lane rect —
                // the fade handles sit under the clip's name strip.
                let audio = Self.regions(
                    in: Self.contentRect(rect), hasVideo: owner.hasVideo(clip), hasAudio: true
                ).audio
                for edge in [TimelineEdge.start, TimelineEdge.end]
                where Self.fadeRect(clip, edge: edge, audio: audio, layout: layout)
                    .insetBy(dx: -2, dy: -2).contains(point) {
                    return .fade(clip.id, edge)
                }
            }
            if let hit = actionHit(clip, rect: rect, at: point) { return hit }
            // A bar too narrow to hold two grab zones is all body: trimming a
            // 3 pt clip by eye is not an interaction, it is a trap.
            if rect.width > TimelineLayout.edgeGrab * 3 {
                if point.x - rect.minX <= TimelineLayout.edgeGrab {
                    return .clipEdge(clip.id, .start)
                }
                if rect.maxX - point.x <= TimelineLayout.edgeGrab {
                    return .clipEdge(clip.id, .end)
                }
            }
            if let hit = volumeLineHit(clip, rect: rect, at: point) { return hit }
            return .clip(clip.id)
        }
        return .lane(row: row, time: max(layout.time(atX: point.x), 0))
    }

    // MARK: Mouse

    private func flags(_ event: NSEvent) -> NSEvent.ModifierFlags {
        event.modifierFlags.intersection(.deviceIndependentFlagsMask)
    }

    /// A track's header or empty lane (`TimelineView+TrackMenu.swift`).
    override func menu(for event: NSEvent) -> NSMenu? {
        timeline?.trackMenu(for: hit(at: convert(event.locationInWindow, from: nil)))
    }

    override func mouseDown(with event: NSEvent) {
        let point = convert(event.locationInWindow, from: nil)
        timeline?.beginGesture(
            hit: hit(at: point), at: point, flags: flags(event), clicks: event.clickCount)
    }

    override func mouseDragged(with event: NSEvent) {
        timeline?.continueGesture(
            at: convert(event.locationInWindow, from: nil), flags: flags(event))
    }

    override func mouseUp(with event: NSEvent) {
        timeline?.endGesture(at: convert(event.locationInWindow, from: nil), flags: flags(event))
    }

    override func updateTrackingAreas() { super.updateTrackingAreas(); installBandTracking() }
    override func mouseMoved(with event: NSEvent) { bandHoverMoved(with: event) }
    override func mouseExited(with event: NSEvent) { bandHoverExited() }

    /// Pinch to zoom about the pointer (spec §4.4).
    override func magnify(with event: NSEvent) {
        guard let owner = timeline else { return }
        let point = convert(event.locationInWindow, from: nil)
        owner.setZoom(owner.layout.zoom * (1 + event.magnification), anchoredAt: point.x)
    }

    /// ⌥/⌘ + wheel zooms about the pointer; everything else scrolls.
    override func scrollWheel(with event: NSEvent) {
        let modifiers = flags(event)
        guard modifiers.contains(.option) || modifiers.contains(.command), let owner = timeline
        else {
            super.scrollWheel(with: event)
            return
        }
        let point = convert(event.locationInWindow, from: nil)
        let step = event.hasPreciseScrollingDeltas ? event.scrollingDeltaY / 90 : event.deltaY / 6
        owner.setZoom(owner.layout.zoom * (1 + step), anchoredAt: point.x)
    }

    override func resetCursorRects() {
        guard let owner = timeline else { return }
        let layout = owner.layout
        let visible = visibleRect
        for (index, track) in owner.snapshot.tracks.enumerated() where !track.locked {
            let row = layout.row(forTrackIndex: index)
            for clip in owner.snapshot.clips(onTrack: track.id) {
                let rect = layout.clipRect(clip, row: row)
                guard rect.intersects(visible), rect.width > TimelineLayout.edgeGrab * 3 else {
                    continue
                }
                let grab = TimelineLayout.edgeGrab
                addCursorRect(
                    CGRect(x: rect.minX, y: rect.minY, width: grab, height: rect.height),
                    cursor: .resizeLeftRight)
                addCursorRect(
                    CGRect(x: rect.maxX - grab, y: rect.minY, width: grab, height: rect.height),
                    cursor: .resizeLeftRight)
            }
        }
        addActionBandCursorRects(owner: owner, layout: layout, visible: visible)
    }

    // MARK: Drawing

    override func draw(_ dirtyRect: NSRect) {
        guard let owner = timeline else { return }
        let layout = owner.layout
        let snapshot = owner.snapshot

        DS.timelineLane.setFill()
        dirtyRect.fill()

        for row in 0..<max(layout.trackCount, 0) {
            let rect = layout.rowRect(row, width: layout.contentWidth)
            guard rect.intersects(dirtyRect) else { continue }
            (row.isMultiple(of: 2) ? DS.timelineLaneAlt : DS.timelineLane).setFill()
            rect.fill()
        }

        if let range = owner.inOutRange, range.end > range.start, layout.trackCount > 0 {
            DS.timelineRangeShade.setFill()
            NSRect(
                x: layout.x(for: range.start), y: layout.lanesTop,
                width: layout.width(of: range.end - range.start),
                height: layout.lanesHeight
            ).fill()
        }
        drawCandidateSpans(owner: owner, layout: layout)

        for (index, track) in snapshot.tracks.enumerated() {
            let row = layout.row(forTrackIndex: index)
            let lane = layout.rowRect(row, width: layout.contentWidth)
            guard lane.intersects(dirtyRect) else { continue }
            drawClips(
                snapshot.clips(onTrack: track.id), row: row, track: track, owner: owner,
                dirtyRect: dirtyRect)
            if track.locked {
                TimelineDraw.hatch(lane, color: DS.textFaint.withAlphaComponent(0.55))
            }
        }

        drawOverlays(owner: owner, layout: layout)
    }

    private func drawOverlays(owner: TimelineView, layout: TimelineLayout) {
        if let marquee = owner.marquee {
            let rect = marquee.rect
            DS.selectionFill.setFill()
            rect.fill()
            DS.marquee.setStroke()
            NSBezierPath(rect: rect.insetBy(dx: 0.5, dy: 0.5)).stroke()
        }

        let guide =
            owner.clipDrag?.guide ?? owner.trim?.guide ?? owner.roll?.guide
            ?? owner.markerDrag?.guide
        if let guide = guide {
            DS.snapGuide.setFill()
            NSRect(x: layout.x(for: guide) - 0.5, y: 0, width: 1, height: bounds.height).fill()
        }

        DS.playhead.setFill()
        NSRect(
            x: (layout.x(for: owner.playhead) - 0.5).rounded(), y: layout.lanesTop - 2,
            width: 1, height: max(layout.lanesHeight + 4, 0)
        ).fill()

        if let refusal = owner.refusal {
            let t = min(max(refusal.progress, 0), 1)
            // The SIZE is interpolated too, not just the origin. Lanes used to
            // be one height, so carrying `from`'s size was free; they are now
            // per kind (`DS.trackHeights`), and a refused drop from a 60 pt
            // audio lane onto a 44 pt text lane would land a ghost 16 pt taller
            // than the clip it springs back to.
            let rect = CGRect(
                x: refusal.from.minX + (refusal.to.minX - refusal.from.minX) * t,
                y: refusal.from.minY + (refusal.to.minY - refusal.from.minY) * t,
                width: refusal.from.width + (refusal.to.width - refusal.from.width) * t,
                height: refusal.from.height + (refusal.to.height - refusal.from.height) * t)
            DS.playhead.withAlphaComponent(0.75 * (1 - t) + 0.25).setStroke()
            let path = NSBezierPath(
                roundedRect: rect.insetBy(dx: 1, dy: 1),
                xRadius: TimelineLayout.clipRadius, yRadius: TimelineLayout.clipRadius)
            path.lineWidth = 2
            path.stroke()
        }
        drawActionDragOverlay(owner: owner, layout: layout)
    }
}

// MARK: - Ruler

/// The floating ruler band: adaptive ticks, the in/out shading, the marker
/// flags and the playhead's coral head (spec §4.4).
///
/// Its frame's x is always 0 and its width the whole content, so its local x
/// IS content x and every tick can be placed straight from the layout. Only
/// its y floats. It refuses hits so `TimelineContentView` owns the mouse; the
/// one exception is a real subview, which is how the inline rename field
/// still works.
final class TimelineRulerView: NSView {
    weak var timeline: TimelineView?

    override var isFlipped: Bool { true }

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("TimelineRulerView does not support NSCoder")
    }

    override func hitTest(_ point: NSPoint) -> NSView? {
        let hit = super.hitTest(point)
        return hit === self ? nil : hit
    }

    override func draw(_ dirtyRect: NSRect) {
        guard let owner = timeline else { return }
        let layout = owner.layout
        DS.chromeBackground.setFill()
        bounds.fill()

        if let range = owner.inOutRange, range.end > range.start {
            DS.timelineRangeShade.setFill()
            NSRect(
                x: layout.x(for: range.start), y: 0,
                width: layout.width(of: range.end - range.start), height: bounds.height
            ).fill()
        }
        drawSelectedActionSpan(owner: owner, layout: layout)
        drawCandidateSpans(owner: owner, layout: layout)

        let steps = layout.rulerSteps()
        let range = layout.visibleRange(dirtyRect)
        drawTicks(steps: steps, range: range, layout: layout)
        drawMarkers(owner: owner, layout: layout)

        // The corner covers the ticks that would otherwise slide under the
        // header column, and it is drawn last for exactly that reason.
        let corner = NSRect(
            x: owner.pinnedX, y: 0, width: TimelineLayout.headerWidth, height: bounds.height)
        DS.chromeBackground.setFill()
        corner.fill()
        DS.border.setFill()
        NSRect(x: corner.maxX - 1, y: 0, width: 1, height: bounds.height).fill()
        NSRect(x: 0, y: bounds.height - 1, width: bounds.width, height: 1).fill()
        drawBreadcrumb(owner: owner, in: corner)

        drawPlayheadHead(owner: owner, layout: layout)
    }

    /// Minors and majors walk their OWN grids rather than the majors being
    /// "every nth minor".
    ///
    /// **Pitfall:** at 29.97 a frame is 20 020 ticks and a second is 600 000,
    /// which is not a multiple of it — testing `time.isMultiple(of: major)`
    /// inside the minor loop would land only on zero and the ruler would lose
    /// every label on exactly the rates that need them most.
    private func drawTicks(
        steps: (minor: Ticks, major: Ticks), range: (start: Ticks, end: Ticks),
        layout: TimelineLayout
    ) {
        guard steps.minor > 0, steps.major > 0 else { return }
        DS.borderStrong.setFill()
        var minor = max((range.start / steps.minor) * steps.minor, 0)
        while minor <= range.end {
            NSRect(x: layout.x(for: minor).rounded(), y: bounds.height - 6, width: 1, height: 5)
                .fill()
            minor += steps.minor
        }
        var major = max((range.start / steps.major) * steps.major, 0)
        while major <= range.end {
            defer { major += steps.major }
            NSRect(x: layout.x(for: major).rounded(), y: bounds.height - 10, width: 1, height: 9)
                .fill()
            TimelineDraw.label(
                layout.rulerLabel(major),
                in: CGRect(
                    x: layout.x(for: major) + 3, y: 2, width: layout.width(of: steps.major) - 4,
                    height: 12),
                font: DS.mono(9), color: DS.textMuted)
        }
    }

    private func drawMarkers(owner: TimelineView, layout: TimelineLayout) {
        for marker in owner.snapshot.markers {
            let x = layout.x(for: marker.time).rounded()
            let flag = NSBezierPath()
            flag.move(to: NSPoint(x: x, y: 3))
            flag.line(to: NSPoint(x: x + 9, y: 6))
            flag.line(to: NSPoint(x: x, y: 9))
            flag.close()
            let color = markerColor(marker.color)
            if marker.chapter {
                color.setFill()
                flag.fill()
            } else {
                color.setStroke()
                flag.lineWidth = 1
                flag.stroke()
            }
            color.setFill()
            NSRect(x: x, y: 3, width: 1, height: bounds.height - 5).fill()
        }
    }

    /// The model stores a colour NAME (spec §5.2), not components; the
    /// vocabulary is `ClipLabel`'s, shared with the clip label dot.
    private func markerColor(_ name: String) -> NSColor {
        ClipLabel.color(named: name)
    }

    private func drawPlayheadHead(owner: TimelineView, layout: TimelineLayout) {
        let x = layout.x(for: owner.playhead).rounded()
        guard x >= owner.pinnedX + TimelineLayout.headerWidth else { return }
        DS.playhead.setFill()
        let head = NSBezierPath()
        head.move(to: NSPoint(x: x - 5, y: bounds.height - 10))
        head.line(to: NSPoint(x: x + 5, y: bounds.height - 10))
        head.line(to: NSPoint(x: x, y: bounds.height - 1))
        head.close()
        head.fill()
        NSRect(x: x - 0.5, y: 0, width: 1, height: bounds.height).fill()
    }
}

// MARK: - Track headers

/// The floating 132 pt header column: name, then eye / speaker / lock
/// (spec §4.4). Like the ruler it refuses hits so the content view can own
/// the mouse, and like the ruler it still lets a rename field through.
final class TimelineHeaderView: NSView {
    weak var timeline: TimelineView?

    static let buttonSize: CGFloat = 17
    private static let buttonInset: CGFloat = 6

    override var isFlipped: Bool { true }

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("TimelineHeaderView does not support NSCoder")
    }

    override func hitTest(_ point: NSPoint) -> NSView? {
        let hit = super.hitTest(point)
        return hit === self ? nil : hit
    }

    /// The five switches (eye, speaker, lock, headphones, sliders), laid out
    /// from the row's bottom-left. `local` is the
    /// point relative to the ROW's top-left corner; the content view's hit
    /// test is the only caller, which is why the geometry lives here beside
    /// the drawing that has to agree with it.
    static func buttonRect(_ index: Int, height: CGFloat) -> CGRect {
        CGRect(
            x: buttonInset + CGFloat(index) * (buttonSize + 3),
            // Never above 16 pt: on a Small track the name label owns the top
            // of the row and the toggles have to clear it. The outer `min`
            // then keeps them INSIDE the row — a 30 pt small text lane has no
            // 16 + 17 pt to give, and an overflowing toggle would paint over
            // the lane below, which is drawn before it.
            y: min(max(height - buttonSize - 2, 16), max(height - buttonSize, 0)),
            width: buttonSize, height: buttonSize)
    }

    static func button(at local: CGPoint, height: CGFloat) -> TimelineHeaderButton? {
        let buttons: [TimelineHeaderButton] = [.hidden, .muted, .locked, .solo, .mix]
        for (index, button) in buttons.enumerated()
        where buttonRect(index, height: height).insetBy(dx: -1, dy: -1).contains(local) {
            return button
        }
        return nil
    }

    override func draw(_ dirtyRect: NSRect) {
        guard let owner = timeline else { return }
        let layout = owner.layout
        DS.chromeBackground.setFill()
        bounds.fill()

        for (index, track) in owner.snapshot.tracks.enumerated() {
            let row = layout.row(forTrackIndex: index)
            // Local y: the column's frame starts at the ruler's height.
            let top = layout.rowTop(row) - TimelineLayout.rulerHeight
            let height = layout.trackHeight(row: row)
            let rect = CGRect(x: 0, y: top, width: bounds.width, height: height)
            guard rect.intersects(dirtyRect) else { continue }
            DS.chromeBackground.setFill()
            rect.fill()
            DS.border.setFill()
            NSRect(x: 0, y: rect.maxY, width: bounds.width, height: 1).fill()

            TimelineDraw.label(
                track.name.isEmpty ? "Track \(index + 1)" : track.name,
                in: CGRect(
                    x: 8, y: rect.minY + 2,
                    width: bounds.width - 14 - matteTagWidth(track, rowHeight: height), height: 13),
                font: DS.sans(11, weight: .semibold), color: DS.textStrong)
            drawMatteTag(track, row: rect, tracks: owner.snapshot.tracks)

            let toggles: [(TimelineHeaderButton, String, String, Bool)] = [
                (.hidden, track.hidden ? "eye.slash" : "eye", "H", track.hidden),
                (.muted, track.muted ? "speaker.slash" : "speaker.wave.2", "M", track.muted),
                (.locked, track.locked ? "lock" : "lock.open", "L", track.locked),
                (.solo, "headphones", "S", track.solo),
                (.mix, "slider.horizontal.3", "V", track.mixIsSet),
            ]
            for (position, toggle) in toggles.enumerated() {
                var box = Self.buttonRect(position, height: height)
                box.origin.y += rect.minY
                if toggle.3 {
                    DS.selectionFill.setFill()
                    box.fill()
                }
                TimelineDraw.symbol(
                    toggle.1, fallback: toggle.2, in: box,
                    tint: toggle.3 ? DS.accent : DS.textMuted)
            }
        }

        // The drop line for a header reorder in flight.
        if let row = timeline?.trackDrag?.lineRow {
            DS.playhead.setFill()
            let y = layout.rowTop(row) - TimelineLayout.rulerHeight
            NSRect(x: 0, y: y - 1, width: bounds.width, height: 2).fill()
        }

        DS.border.setFill()
        NSRect(x: bounds.width - 1, y: 0, width: 1, height: bounds.height).fill()
    }
}
