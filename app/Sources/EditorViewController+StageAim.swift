import AppKit

/// Clip ▸ Aim 3D Camera and the 3D Camera section's Aim on Canvas (road map "stage-3d" ST7, spec
/// §11 ST-15 as amended at ST7 (e), (f)): a canvas mode in which a drag aims a filmed clip's
/// camera at the region (⇧ fills) and an ⌥-click puts its focus on the point, each one
/// `add_camera_action` at the playhead; and the refusal of Zoom to Region and Place on Canvas
/// on a clip filmed at the playhead, whose rectangle would not land on its picture.
///
/// The mode follows Zoom to Region's shape (`EditorViewController+ZoomRegion.swift`): the
/// overlay's PRESENCE is the mode, installed through `armCanvasMode`, its closures one-line
/// forwards, its sync hook closing it when its clip is no longer the one. The core decides every
/// number: the band goes to the core as the canvas rectangle drawn, center-origin.
extension EditorViewController {
    /// The armed aim mode. Nil is the answer to "is the mode on".
    var stageAim: StageAimView? {
        canvasContainer.subviews.compactMap { $0 as? StageAimView }.first
    }

    /// The one clip the mode may be armed for: the single selected clip, with a base stage,
    /// drawing at the playhead on an unlocked track.
    private func stageAimTarget() -> CanvasLayerBox? {
        guard let document, document.selection.count == 1, let id = document.selection.first,
              let clip = document.editedProject.snapshot.clip(id), clip.contains(document.playhead),
              clip.video?.stage != nil, let box = previewCanvas?.box(for: id), !box.locked
        else { return nil }
        return box
    }

    /// Clip ▸ Aim 3D Camera's validation, and whether the command can arm.
    var canAimStageCamera: Bool { previewCanvas != nil && stageAimTarget() != nil }

    // MARK: - The command

    /// Clip ▸ Aim 3D Camera and Aim on Canvas: a toggle, as Zoom to Region is.
    @objc func aimStageCamera(_ sender: Any?) {
        if stageAim != nil {
            endStageAim()
            return
        }
        guard previewCanvas != nil, let target = stageAimTarget() else {
            NSSound.beep()
            return
        }
        let aim = StageAimView(clip: target.id)
        // One-line forwards only (app/CLAUDE.md).
        aim.canvasPoint = { [weak self] point in self?.canvasPixel(atWindow: point) }
        aim.viewPoint = { [weak self] point in self?.stageAimViewPoint(point) ?? point }
        aim.canvasSize = { [weak self] in self?.stageAimCanvasSize() ?? .zero }
        aim.onAim = { [weak self] band, fill in self?.stageAimCommitted(band, fill: fill) }
        aim.onFocus = { [weak self] point in self?.stageFocusPicked(point) }
        aim.onCancel = { [weak self] in self?.endStageAim() }
        armCanvasMode(aim)
    }

    /// Disarms it: Esc, a second press, a commit, `syncStageAim`.
    func endStageAim() { dismissCanvasMode(stageAim) }

    /// From `refreshCanvas` and `canvasPlayheadMoved` (every playback tick and scrub): returns at
    /// once with neither the aim nor a region mode armed, so it reads no box and no recipe then.
    /// Otherwise the aim mode ends when its clip is no longer its target, and a region mode ends
    /// when its clip's box is filmed. Crop mode needs nothing here: `primaryRefusesCrop`, true on
    /// a filmed box, ends it in `PreviewCanvasView.update` and `setPlayhead`.
    func syncStageAim() {
        guard stageAim != nil || canvasRegion != nil else { return }
        if let aim = stageAim, stageAimTarget()?.id != aim.clip { endStageAim() }
        if let region = canvasRegion, previewCanvas?.box(for: region.clip)?.filmed == true {
            endRegionMode()
        }
    }

    /// The edited canvas's size: inside a nest, the nest's.
    private func stageAimCanvasSize() -> CGSize {
        document?.editedProject.snapshot.canvas.size ?? .zero
    }

    /// The canvas point in the overlay's own coordinates.
    private func stageAimViewPoint(_ point: CGPoint) -> CGPoint {
        guard let canvas = previewCanvas, let aim = stageAim else { return point }
        return aim.convert(canvas.canvasToView(point), from: canvas)
    }

    // MARK: - Zoom to Region and Place on Canvas on a filmed clip

    /// True, after the refusal's beep and sentence, when the single selected clip's box is
    /// filmed at the playhead: a rectangle drawn on it would not land on its picture.
    func refusesFilmedRegion(_ purpose: CanvasRegionPurpose) -> Bool {
        guard let document, document.selection.count == 1, let id = document.selection.first,
              previewCanvas?.box(for: id)?.filmed == true
        else { return false }
        canvasRefused(
            ReelRefusal(
                op: purpose == .zoom ? "add_zoom_action" : "set_video",
                reason: Self.filmedRegionSentence(purpose)))
        return true
    }

    static func filmedRegionSentence(_ purpose: CanvasRegionPurpose) -> String {
        let lead = "This clip is filmed in 3D at the playhead, so a rectangle drawn here would "
            + "not land on its picture."
        switch purpose {
        case .zoom: return lead + " Use Clip ▸ Aim 3D Camera."
        case .obscure: return lead + " Set the region's numbers in the Obscure section."
        }
    }

    // MARK: - The commits

    /// The clip the armed mode aims, when the playhead is on it; else a beep, nothing written
    /// and the mode left armed (`commitZoom`'s guard).
    private func stageAimClip() -> ClipSnapshot? {
        guard let document, let aim = stageAim,
              let clip = document.editedProject.snapshot.clip(aim.clip),
              clip.contains(document.playhead)
        else {
            NSSound.beep()
            return nil
        }
        return clip
    }

    /// A finished drag: `add_camera_action` at the playhead in CLIP time with the band as the
    /// region, center-origin, `fit` unless ⇧ was held and no curve, so the core's `smooth`
    /// applies. One undo step, "Aim 3D Camera"; the new action is selected.
    func stageAimCommitted(_ band: CGRect, fill: Bool) {
        guard let document, let clip = stageAimClip() else { return }
        endStageAim()
        let at = clip.clipTime(document.playhead)
        let size = document.editedProject.snapshot.canvas.size
        let region = ZoomRegion(
            x: canvasRound(Double(band.midX - size.width / 2)),
            y: canvasRound(Double(band.midY - size.height / 2)),
            width: canvasRound(Double(band.width)), height: canvasRound(Double(band.height)))
        document.applyEdit(
            "Aim 3D Camera",
            .addCameraAction(clip: clip.id, at: at, region: region, fit: fill ? .fill : .fit))
        selectAddedAction(on: clip.id, at: at, countBefore: clip.actions.count)
    }

    /// An ⌥-click: the same, with `focus` alone, "Set 3D Focus".
    func stageFocusPicked(_ point: CGPoint) {
        guard let document, let clip = stageAimClip() else { return }
        endStageAim()
        let at = clip.clipTime(document.playhead)
        let size = document.editedProject.snapshot.canvas.size
        let focus = (
            canvasRound(Double(point.x - size.width / 2)),
            canvasRound(Double(point.y - size.height / 2)))
        document.applyEdit("Set 3D Focus", .addCameraAction(clip: clip.id, at: at, focus: focus))
        selectAddedAction(on: clip.id, at: at, countBefore: clip.actions.count)
    }
}
