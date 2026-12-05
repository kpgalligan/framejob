import AppKit

/// The aim mode's view (road map "stage-3d" ST7, spec §11 ST-15 as amended at ST7 (f)): a
/// transparent sheet over the picture that takes one drag or one ⌥-click, draws the drag and the
/// frame it asks for, wears the crosshair and says how to get back out.
///
/// It holds the clip, the drag's two corners, ⇧ and whether the pointer moved, and nothing
/// else; what the band means is the core's (`add_camera_action`), and where it lands on the
/// canvas is `PreviewCanvasView`'s, asked through the closures below, each a one-line forward
/// to `EditorViewController+StageAim.swift`.
final class StageAimView: CanvasModeOverlay {
    /// The clip the mode was armed for.
    let clip: UInt32

    /// A WINDOW point as canvas pixels; nil when there is no canvas to ask.
    var canvasPoint: ((CGPoint) -> CGPoint?)?
    /// A canvas point in this view's own coordinates.
    var viewPoint: ((CGPoint) -> CGPoint)?
    /// The edited canvas's size in pixels.
    var canvasSize: (() -> CGSize)?
    /// A finished drag: the band in canvas pixels, top-left origin, and whether ⇧ (fill) was
    /// held at its end.
    var onAim: ((CGRect, Bool) -> Void)?
    /// An ⌥-press: the canvas point it landed on.
    var onFocus: ((CGPoint) -> Void)?

    static let hint = "Drag a rectangle to aim the camera at it · ⇧ fills · "
        + "⌥-click sets the focus · Esc to cancel"
    /// The resolved frame's stroke against the band's, as the region mode draws its own.
    private static let frameAlpha: CGFloat = 0.45

    /// Live between mouse-down and mouse-up, and nil either side of it.
    private var anchor: CGPoint?
    private var current: CGPoint = .zero
    private var fill = false
    private var didMove = false

    init(clip: UInt32) {
        self.clip = clip
        super.init(frame: .zero)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("StageAimView does not support NSCoder")
    }

    /// The frame the camera will show once the aim lands, as a PREVIEW (the core decides the
    /// numbers, `ZoomRegionSession.frameRect`'s rule): centered on the band, `share` of the canvas,
    /// `share` the larger of the band's two shares for `fit` and the smaller for `fill`.
    static func resolvedFrame(band: CGRect, fill: Bool, canvas: CGSize) -> CGRect {
        guard canvas.width > 0, canvas.height > 0 else { return band }
        let across = band.width / canvas.width
        let down = band.height / canvas.height
        let share = fill ? min(across, down) : max(across, down)
        let width = canvas.width * share
        let height = canvas.height * share
        return CGRect(
            x: band.midX - width / 2, y: band.midY - height / 2, width: width, height: height)
    }

    /// The dragged rectangle in canvas pixels, however the two corners lie.
    private var band: CGRect? {
        guard let anchor else { return nil }
        return CGRect(
            x: min(anchor.x, current.x), y: min(anchor.y, current.y),
            width: abs(current.x - anchor.x), height: abs(current.y - anchor.y))
    }

    // MARK: Events

    /// An ⌥-press picks the focus and does nothing else; any other press starts the band,
    /// wherever it landed.
    override func mouseDown(with event: NSEvent) {
        guard let point = canvasPoint?(event.locationInWindow) else {
            NSSound.beep()
            return
        }
        if event.modifierFlags.contains(.option) {
            withExtendedLifetime(self) { onFocus?(point) }
            return
        }
        anchor = point
        current = point
        fill = event.modifierFlags.contains(.shift)
        didMove = false
        needsDisplay = true
    }

    override func mouseDragged(with event: NSEvent) {
        track(event)
    }

    /// The release tears this view down from inside this very call, so the last reference to
    /// it must not be the superview's. A band under `ZoomRegionSession.minBand` either way is a
    /// miss: it beeps and the mode stays armed.
    override func mouseUp(with event: NSEvent) {
        track(event)
        guard let finished = band else { return }
        anchor = nil
        needsDisplay = true
        let minimum = ZoomRegionSession.minBand
        guard didMove, finished.width >= minimum, finished.height >= minimum else {
            NSSound.beep()
            return
        }
        let filled = fill
        withExtendedLifetime(self) { onAim?(finished, filled) }
    }

    /// ⇧ is read at every step, so fit or fill can be chosen while the band is drawn.
    private func track(_ event: NSEvent) {
        guard anchor != nil, let point = canvasPoint?(event.locationInWindow) else { return }
        current = point
        fill = event.modifierFlags.contains(.shift)
        if point != anchor { didMove = true }
        needsDisplay = true
    }

    /// Esc drops a band in progress before the base runs `onCancel`.
    override func keyDown(with event: NSEvent) {
        if event.keyCode == 53 { anchor = nil }
        super.keyDown(with: event)
    }

    override func detachCallbacks() {
        canvasPoint = nil
        viewPoint = nil
        canvasSize = nil
        onAim = nil
        onFocus = nil
        super.detachCallbacks()
    }

    // MARK: Drawing

    override func draw(_ dirtyRect: NSRect) {
        drawBand()
        _ = drawPill(Self.hint, top: Self.hintTop)
    }

    /// The band in the region mode's inks, and the frame it resolves to, dashed and dimmed.
    private func drawBand() {
        guard let band, let convert = viewPoint else { return }
        let shown = rect(
            from: convert(CGPoint(x: band.minX, y: band.minY)),
            to: convert(CGPoint(x: band.maxX, y: band.maxY)))
        guard shown.width >= 1, shown.height >= 1 else { return }
        let path = NSBezierPath(rect: shown.insetBy(dx: 0.5, dy: 0.5))
        DS.selectionFill.setFill()
        path.fill()
        DS.marquee.setStroke()
        path.stroke()

        guard let canvas = canvasSize?() else { return }
        let resolved = Self.resolvedFrame(band: band, fill: fill, canvas: canvas)
        let frame = rect(
            from: convert(CGPoint(x: resolved.minX, y: resolved.minY)),
            to: convert(CGPoint(x: resolved.maxX, y: resolved.maxY)))
        guard frame.width >= 1, frame.height >= 1 else { return }
        let ghost = NSBezierPath(rect: frame.insetBy(dx: 0.5, dy: 0.5))
        let dash: [CGFloat] = [4, 3]
        ghost.setLineDash(dash, count: dash.count, phase: 0)
        DS.marquee.withAlphaComponent(Self.frameAlpha).setStroke()
        ghost.stroke()
    }

    private func rect(from a: CGPoint, to b: CGPoint) -> CGRect {
        CGRect(
            x: min(a.x, b.x), y: min(a.y, b.y), width: abs(b.x - a.x), height: abs(b.y - a.y))
    }
}
