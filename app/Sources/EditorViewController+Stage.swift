// app/Sources/EditorViewController+Stage.swift — Clip ▸ Film in 3D (road map "stage-3d" ST2,
// spec §11 ST-15), with its validator arm: the UI path `set_video`'s `stage` names. The 3D
// Camera section is `VideoPane+StageCamera.swift`.

import AppKit

extension EditorViewController {
    /// The selected clips Film in 3D acts on: those showing a picture the core takes a stage on
    /// (not an adjustment clip; a nest clip is filmed as one card) and not put behind a subject,
    /// which a stage refuses (ST-14). The 3D Camera section's checkbox takes the same clips, and
    /// those whose picture is off (spec §11 #772).
    private var stageTargets: [ClipSnapshot] {
        guard let document = document else { return [] }
        let snapshot = document.editedProject.snapshot
        return selectedClips.filter {
            InspectorTab.showsPicture($0, in: snapshot) && $0.canBeFilmed
                && $0.video?.behindSubject != true
        }
    }

    /// Clip ▸ Film in 3D: every target filmed → one `set_video {stage: null}` on them all;
    /// otherwise one `set_video {stage: {}}` on those without a stage, each filmed clip's camera
    /// kept. One undo step, "Film in 3D".
    @objc func toggleFilmIn3D(_ sender: Any?) {
        let targets = stageTargets
        guard let document = document, !targets.isEmpty else {
            NSSound.beep()
            return
        }
        let unfilmed = targets.filter { $0.video?.stage == nil }
        let op: ReelOp = unfilmed.isEmpty
            ? .setVideo(clips: targets.map(\.id), patch: VideoPatch(stage: .some(nil)))
            : .setVideo(clips: unfilmed.map(\.id), patch: VideoPatch(stage: .some(StagePatch())))
        document.applyEdit("Film in 3D", [op])
    }

    /// The half of `validateUserInterfaceItem` this file owns; nil is "not mine". Film in 3D's
    /// checkmark is on, mixed or off as every, some or none of the targets is filmed; Aim 3D
    /// Camera (`EditorViewController+StageAim.swift`) is enabled when it can arm.
    func validateStageAction(_ action: Selector, item: NSValidatedUserInterfaceItem?) -> Bool? {
        if action == #selector(aimStageCamera(_:)) { return canAimStageCamera }
        guard action == #selector(toggleFilmIn3D(_:)) else { return nil }
        let targets = stageTargets
        let filmed = targets.filter { $0.video?.stage != nil }.count
        (item as? NSMenuItem)?.state = filmed == 0
            ? .off : filmed == targets.count ? .on : .mixed
        return !targets.isEmpty
    }
}
