import AppKit

/// Picking the chroma key colour off the canvas (spec §4.3's "key color with
/// a canvas eyedropper"). One click, not a drag — and a session all the same,
/// because the sample cannot be taken while that click is being handled.
///
/// The preview's pixels belong to the Metal compositor, not to any view, so
/// the honest way to read one is to compose the frame again offline
/// (`Exporter.renderFrame` — the same `AVComposition` the export writes from,
/// so the pixel picked is the pixel the file would hold). That render opens
/// asset tracks and decodes, which has to happen off the main thread, and by
/// the time it lands the selection may have moved. Everything the click meant
/// is therefore captured here first: `EditorViewController+Eyedropper.swift`
/// runs it and compares this against the selection before it commits.
struct CanvasEyedropperSession {
    /// The clips the pick will key — the Video pane's video clips, in the
    /// order it offers them.
    let clips: [UInt32]
    /// The chroma those clips already carry, so a re-pick replaces the colour
    /// and keeps the tolerances the user dialled in.
    let base: ChromaProps?

    /// The project whose frame this samples FROM: a COPY of `project` — pure, never published,
    /// never on the undo stack, the way `EditorViewController+Inspector`'s probe is (§5.5).
    ///
    /// Every keyed clip keeps its place and its shape there, and loses whatever stands between
    /// the pixel on screen and the number `Compositor.metal` compares against the key (spec §11
    /// #753): its own chroma, since a keyed pixel is a HOLE and the most natural pick of all,
    /// "the green I can still see", would sample what shows through it; everything the shader
    /// does after the key (the grade, the filters, the hidden regions, the spotlight's dim, the
    /// 3D look); and everything that mixes in what lies behind (opacity, blend, a fade, a
    /// cutout, motion blur). The same go from its actions' ends, which are merged over the base,
    /// and every adjustment clip is off, since one in front grades the pick too.
    ///
    /// What is left is a layer drawn as the key sees it. A layer COVERED by another one is still
    /// covered: the pick is what is visible at that point, which is what a user aiming at it
    /// means. So a keyed clip that isn't drawn at `time` stays hidden while another of them is,
    /// or it would come up over the one that was clicked. `project` itself when there is nothing
    /// to take off.
    func bared(_ project: ReelProject, at time: Ticks) -> ReelProject {
        let shown = Self.drawn(in: project.recipe(at: time))
        let seen = clips.filter(shown.contains)
        let ops = Self.baring(seen.isEmpty ? clips : seen, in: project.snapshot)
        return (try? project.applying(ops)).project ?? project
    }

    /// The clips `recipe` draws at more than no opacity, a filmed clip's being its level's.
    private static func drawn(in recipe: FrameRecipe?) -> Set<UInt32> {
        guard let recipe else { return [] }
        let faded = Set(recipe.stages.filter { $0.opacity <= 0 }.map(\.id))
        return Set(
            recipe.layers.filter { $0.opacity > 0 && faded.isDisjoint(with: $0.stage) }.map(\.clip))
    }

    private static func baring(_ clips: [UInt32], in snapshot: ProjectSnapshot) -> [ReelOp] {
        var ops: [ReelOp] = snapshot.clips.compactMap { clip in
            guard case .adjustment = clip.source, clip.enabled.video else { return nil }
            return .setEnabled(clip: clip.id, video: false)
        }
        for clip in clips.compactMap({ snapshot.clip($0) }) {
            guard let video = clip.video else { continue }
            ops.append(.setVideo(clips: [clip.id], patch: baring(video)))
            for action in clip.actions {
                let end = baring(end: action.end.video?.dictionary ?? [:])
                guard !end.isEmpty else { continue }
                ops.append(
                    .setActionEndRaw(clip: clip.id, action: action.id, patch: ["video": end]))
            }
        }
        return ops
    }

    /// The base's patch. The spotlight keeps its lens, which moves the picture, and the 3D
    /// camera its angle. A cutout keeps its background and stays: a title behind the subject is
    /// still covered by it.
    private static func baring(_ video: VideoProps) -> VideoPatch {
        var patch = VideoPatch(
            opacity: 1, color: ColorPatch(.identity), chroma: .some(nil), filters: [],
            obscure: [], blend: .normal, look: .some(nil), wheels: .neutral, curves: .reset,
            motionBlur: 0, hideSilent: .some(nil))
        if var spotlight = video.spotlight {
            spotlight.dim = 0
            patch.spotlight = .some(spotlight)
        }
        if let motion = video.motion {
            patch.motion = .some(
                motion.with {
                    if $0.inEdge?.kind == .fade { $0.inEdge = nil }
                    if $0.out?.kind == .fade { $0.out = nil }
                })
        }
        if var cutout = video.cutout, cutout.background == .remove {
            cutout.background = .keep
            patch.cutout = .some(cutout)
        }
        if video.stage != nil { patch.stage = .some(StagePatch(look: plainLook)) }
        return patch
    }

    /// The 3D look that changes no colour.
    private static let plainLook = StageLookPatch(
        lightStrength: 0, brightness: 1, bloomStrength: 0, exposure: 0, shoulder: 0)

    /// The keys an end loses whole, so the base's value stands to the action's end.
    private static let colourKeys = [
        "opacity", "color", "chroma", "filters", "obscure", "blend", "look", "wheels", "curves",
        "motion_blur",
    ]

    /// An end's patch: a null for each colour key it holds, and the groups that stay in part
    /// written plain.
    private static func baring(end: [String: Any]) -> [String: Any] {
        var patch: [String: Any] = [:]
        for key in colourKeys where end[key] != nil { patch[key] = NSNull() }
        if end["spotlight"] is [String: Any] { patch["spotlight"] = ["dim": 0] }
        if end["stage"] is [String: Any] { patch["stage"] = plainLook.dictionary }
        if (end["cutout"] as? [String: Any])?["background"] != nil {
            patch["cutout"] = ["background": CutoutBackground.keep.rawValue]
        }
        return patch
    }

    /// The sampled colour as the props to write. A first pick keeps
    /// `Chroma::default`'s tolerances (0.2 / 0.1 / 0.5, `model.rs`), which is
    /// also what the section's on-switch writes.
    func chroma(picked color: RGBA) -> ChromaProps {
        let previous = base ?? ChromaProps()
        return ChromaProps(
            key: chromaKeyComponents(color), tolerance: previous.tolerance,
            softness: previous.softness, spill: previous.spill)
    }

    /// The colour of the canvas pixel at `point` in a frame composed from
    /// `canvas`, or nil when there is nothing there to pick.
    ///
    /// **The rendered frame is not the canvas.** Its size is whatever the
    /// composition asked for, so a canvas coordinate indexes it as a
    /// FRACTION and never as a pixel number; get that wrong and a project
    /// whose plan was built for another canvas size picks the wrong colour
    /// silently. Its rows do run top-down, which is the same sense canvas
    /// space does, so no flip belongs here.
    ///
    /// The readback is sRGB. The shader compares the values the decoder
    /// handed it, so a wide-gamut source can put a pick a per cent or two
    /// off the number the key needs — which is what `tolerance` is for, and
    /// why the pick sets a colour rather than a threshold.
    static func color(at point: CGPoint, in frame: CGImage, canvas: CanvasSnapshot) -> RGBA? {
        let size = canvas.size
        guard size.width >= 1, size.height >= 1, frame.width >= 1, frame.height >= 1 else {
            return nil
        }
        let column = Int((point.x / size.width * CGFloat(frame.width)).rounded(.down))
        let row = Int((point.y / size.height * CGFloat(frame.height)).rounded(.down))
        guard column >= 0, row >= 0, column < frame.width, row < frame.height else { return nil }
        guard let pixel = frame.cropping(to: CGRect(x: column, y: row, width: 1, height: 1)),
              let space = CGColorSpace(name: CGColorSpace.sRGB)
        else { return nil }

        var bytes = [UInt8](repeating: 0, count: 4)
        let drawn = bytes.withUnsafeMutableBytes { raw -> Bool in
            guard let base = raw.baseAddress,
                  let context = CGContext(
                      data: base, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4,
                      space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
            else { return false }
            context.draw(pixel, in: CGRect(x: 0, y: 0, width: 1, height: 1))
            return true
        }
        guard drawn else { return nil }
        let alpha = Double(bytes[3]) / 255
        // Nothing on the canvas there. Refused rather than picked: a
        // transparent pixel un-premultiplies to black, and keying black is
        // never what a click on empty canvas meant.
        guard alpha > 0 else { return nil }
        return (0..<3).map { min(Double(bytes[$0]) / 255 / alpha, 1) }
    }
}
