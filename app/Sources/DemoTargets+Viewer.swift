import AppKit

#if FRAMEJOB_DEV_TOOLS
// The viewer's demo targets (spec §11 FV-13, FV-16): a point in canvas pixels, and a selected
// box's handle, each through the canvas view's own mapping (`canvasToView`) and, for a handle,
// checked by its own hit test.

/// The canvas view and its overlay, the view a press on the canvas lands on.
enum DemoCanvas {
    static func views(_ views: [NSView]) -> (CanvasOverlayView, PreviewCanvasView)? {
        for view in views {
            if let overlay = view as? CanvasOverlayView, let canvas = overlay.canvas,
               !overlay.visibleRect.isEmpty { return (overlay, canvas) }
        }
        return nil
    }

    /// The hit for a point in the canvas view's space, or nil outside the overlay's visible rect.
    static func hit(_ point: CGPoint, _ overlay: CanvasOverlayView, _ canvas: PreviewCanvasView,
                    window: NSWindow, detail: String) -> DemoDriverTargets.Hit? {
        guard overlay.visibleRect.contains(overlay.convert(point, from: canvas)) else {
            return nil
        }
        return DemoDriverTargets.Hit(window: window, point: canvas.convert(point, to: nil),
                                     detail: "CanvasOverlayView \(detail)", view: overlay)
    }
}

/// `{"viewer": [x, y]}`: a point in canvas pixels, y down.
struct DemoViewerTarget: DemoTargetKind {
    let point: CGPoint

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        DemoViewerTarget(point: try DemoTarget.point(raw, step: step, name: "viewer"))
    }

    var label: String { "the viewer at (\(point.x), \(point.y))" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (overlay, canvas) = DemoCanvas.views(views) else { return nil }
        let shown = canvas.canvasToView(point)
        return DemoCanvas.hit(shown, overlay, canvas, window: window,
                              detail: "canvas (\(point.x), \(point.y))")
    }
}

/// `{"handle": {clip ref, "which": …}}`: a scale handle, the rotation grip or the center of the
/// primary selected box that takes handles (else not on screen), checked by the canvas's
/// `hit(at:)`.
struct DemoHandleTarget: DemoTargetKind {
    enum Which: String, CaseIterable {
        case topLeft = "top-left", top, topRight = "top-right", right
        case bottomRight = "bottom-right", bottom, bottomLeft = "bottom-left", left
        case rotation, center

        var handle: CanvasHandle? {
            switch self {
            case .topLeft: return .topLeft
            case .top: return .top
            case .topRight: return .topRight
            case .right: return .right
            case .bottomRight: return .bottomRight
            case .bottom: return .bottom
            case .bottomLeft: return .bottomLeft
            case .left: return .left
            case .rotation, .center: return nil
            }
        }
    }

    let ref: DemoClipRef
    let which: Which

    static func parse(_ raw: Any, _ siblings: [String: Any], _ step: Int) throws
        -> any DemoTargetKind {
        let object = try DemoArgs.object(raw, step: step, kind: "handle",
                                         reads: DemoClipRef.keys.union(["which"]))
        guard let name = object["which"] as? String, let which = Which(rawValue: name) else {
            throw DemoDriverError(message: "Step \(step): which is "
                + Which.allCases.map(\.rawValue).joined(separator: ", ") + ".")
        }
        return DemoHandleTarget(ref: try DemoClipRef.parse(object, step: step, kind: "handle"),
                                which: which)
    }

    var label: String { "the \(which.rawValue) handle of \(ref.label)" }

    func resolve(among views: [NSView], in window: NSWindow) throws -> DemoDriverTargets.Hit? {
        guard let (overlay, canvas) = DemoCanvas.views(views),
              let clip = try ref.find(in: canvas.snapshot),
              let box = canvas.primaryBox, box.id == clip.id, box.takesHandles
        else { return nil }
        let at: CGPoint
        let wanted: CanvasHit
        if let handle = which.handle {
            at = canvas.cropMode ? box.cropHandlePoint(handle) : box.handlePoint(handle)
            wanted = canvas.cropMode ? .cropHandle(clip.id, handle) : .handle(clip.id, handle)
        } else if which == .rotation {
            at = box.rotationHandlePoint(
                offset: canvas.canvasDistance(PreviewCanvasView.rotationOffset))
            wanted = .rotation(clip.id)
        } else {
            at = box.rotated(CGPoint(x: box.rect.midX, y: box.rect.midY))
            wanted = .body(clip.id)
        }
        let shown = canvas.canvasToView(at)
        guard let hit = DemoCanvas.hit(shown, overlay, canvas, window: window,
                                       detail: "\(which.rawValue) of clip \(clip.id) at canvas "
                                           + "(\(Int(at.x.rounded())), \(Int(at.y.rounded())))")
        else { return nil }
        let answer = canvas.hit(at: shown)
        guard answer == wanted else {
            throw DemoDriverError(message: "\(ref.name)'s \(which.rawValue) handle is not "
                + "grabbable there: the canvas answers \(answer).")
        }
        return hit
    }
}
#endif
