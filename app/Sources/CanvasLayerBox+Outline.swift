import AppKit

// A filmed clip's box on its card (road map "stage-3d" ST7, spec §11 ST-15 as amended at ST7
// (d)). The core publishes each 3D level's `outline`, the whole container's corners as the
// camera films them, carried to the canvas through every outer level (ST-7 as amended at ST7).
// A camera's picture of a plane, and a chain of them through `frame`s, is projective, so the
// four corner pairs fix the map from the container's rectangle to the outline exactly, and a
// layer's own rectangle in the container goes through it. Swift reads no camera.

/// Whether `point` lies inside the polygon `quad` (canvas px), by the even-odd rule.
func canvasQuadContains(_ quad: [CGPoint], _ point: CGPoint) -> Bool {
    guard quad.count >= 3 else { return false }
    var inside = false
    var j = quad.count - 1
    for i in quad.indices {
        let a = quad[i], b = quad[j]
        if (a.y > point.y) != (b.y > point.y),
           point.x < (b.x - a.x) * (point.y - a.y) / (b.y - a.y) + a.x {
            inside.toggle()
        }
        j = i
    }
    return inside
}

/// The projective map taking a container's rectangle (0,0)…(w,h) to its level's outline, in
/// canvas pixels: the closed-form square-to-quad map, the outline's corners TL TR BR BL the
/// images of the rectangle's.
struct CardProjection {
    private let size: CGSize
    private let a, b, c, d, e, f, g, h: Double

    /// Nil unless `outline` is four points with a solvable system: a degenerate quad is nil.
    init?(size: CGSize, outline: [CGPoint]) {
        guard outline.count == 4, size.width > 0, size.height > 0 else { return nil }
        let (x0, y0) = (Double(outline[0].x), Double(outline[0].y))
        let (x1, y1) = (Double(outline[1].x), Double(outline[1].y))
        let (x2, y2) = (Double(outline[2].x), Double(outline[2].y))
        let (x3, y3) = (Double(outline[3].x), Double(outline[3].y))
        let (dx1, dy1) = (x1 - x2, y1 - y2)
        let (dx2, dy2) = (x3 - x2, y3 - y2)
        let (dx3, dy3) = (x0 - x1 + x2 - x3, y0 - y1 + y2 - y3)
        let den = dx1 * dy2 - dx2 * dy1
        guard den.isFinite, abs(den) > 1e-9 else { return nil }
        let g = (dx3 * dy2 - dx2 * dy3) / den
        let h = (dx1 * dy3 - dx3 * dy1) / den
        let a = x1 - x0 + g * x1, b = x3 - x0 + h * x3
        let d = y1 - y0 + g * y1, e = y3 - y0 + h * y3
        let det = a * (e - y0 * h) - b * (d - y0 * g) + x0 * (d * h - e * g)
        guard det.isFinite, abs(det) > 1e-9 else { return nil }
        self.size = size
        (self.a, self.b, self.c, self.d, self.e, self.f, self.g, self.h) =
            (a, b, x0, d, e, y0, g, h)
    }

    /// A container pixel on the canvas; nil when the divisor (1 at the top-left corner) is not
    /// above 1e-9, a point the map puts behind the camera.
    func map(_ point: CGPoint) -> CGPoint? {
        let u = Double(point.x / size.width), v = Double(point.y / size.height)
        let w = g * u + h * v + 1
        guard w > 1e-9 else { return nil }
        let x = (a * u + b * v + c) / w, y = (d * u + e * v + f) / w
        guard x.isFinite, y.isFinite else { return nil }
        return CGPoint(x: x, y: y)
    }

    /// Container corners on the canvas; nil when any corner maps to nil.
    func quad(_ corners: [CGPoint]) -> [CGPoint]? {
        var out: [CGPoint] = []
        for corner in corners {
            guard let mapped = map(corner) else { return nil }
            out.append(mapped)
        }
        return out
    }
}

extension RecipeStage {
    /// The level's map from its container's rectangle to its outline; nil with no outline.
    var projection: CardProjection? {
        guard let outline, outline.count == 4, outline.allSatisfy({ $0.count == 2 }) else {
            return nil
        }
        return CardProjection(
            size: sizeCG, outline: outline.map { CGPoint(x: $0[0], y: $0[1]) })
    }
}

extension FrameRecipe {
    /// The outermost level `layer` is drawn into (`stage`'s first id): whether a nest clip is
    /// itself filmed.
    func outerStage(of layer: RecipeLayer) -> RecipeStage? {
        guard let id = layer.stage.first else { return nil }
        return stages.first { $0.id == id }
    }

    /// The innermost level `layer` is drawn into (`stage`'s last id): the card it is drawn on.
    func innerStage(of layer: RecipeLayer) -> RecipeStage? {
        guard let id = layer.stage.last else { return nil }
        return stages.first { $0.id == id }
    }
}

extension CanvasLayerBox {
    /// `box`'s corners (TL TR BR BL) in the pixels of the container `stage` films: the flat
    /// canvas corners moved by `size ÷ 2 − canvas.center`, zero for a level on the timeline.
    func containerCorners(of box: CGRect, stage: RecipeStage) -> [CGPoint] {
        let dx = stage.sizeCG.width / 2 - canvas.center.x
        let dy = stage.sizeCG.height / 2 - canvas.center.y
        return corners(of: box).map { CGPoint(x: $0.x + dx, y: $0.y + dy) }
    }
}

extension PreviewCanvasView {
    /// A drag on a filmed box would not follow the pointer: the refusal its first tick posts.
    func filmedRefusal(clip id: UInt32) -> ReelRefusal? {
        guard box(for: id)?.filmed == true else { return nil }
        return ReelRefusal(
            op: "set_video",
            reason: "This clip is filmed in 3D at the playhead, so a drag on the canvas would "
                + "not follow the pointer. Set its position in the Picture tab, or aim the "
                + "camera with Clip ▸ Aim 3D Camera.")
    }
}
