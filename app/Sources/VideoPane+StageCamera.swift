import AppKit

/// The Picture sub-tab's 3D Camera section (road map "stage-3d" ST2, ST4, spec §11 ST-15), right
/// after Transform: Film in 3D, then the camera's target, framing, angles and lens, then the
/// lens's focus (follows the target, or a point), f-number and depth of field's method. The
/// checkbox and Reset are the clip's — one base `set_video` named "Film in 3D" whatever is
/// selected, since the group's presence is the base's at every time (ST-5) and
/// `structural(video:for:)` sends a `stage` null, or any write to a clip with no base stage,
/// there. The checkbox reads and turns on the selection less any clip put behind a subject,
/// which a stage refuses (ST-14), and it is disabled with none; Clip ▸ Film in 3D also leaves out
/// a clip whose picture is off (spec §11 #772).
/// The camera rows write a sparse `StagePatch` through the inspector's one rule: the selected
/// action's end, else the base; they are enabled when every selected clip has a base stage.
/// Focus ▸ Point keys the evaluated target as the point, so nothing jumps; Follows Target writes
/// the null, which `structural(video:for:)` turns into the shown target over a base focus point
/// with an action selected (ST-5 as amended at ST4); Depth of Field always lands on the base.
/// Under Gathered with Motion Blur on, the section's note says the camera's move is not blurred
/// (ST-12 as amended at ST5). Rust decides what the camera films; nothing here computes it.
extension VideoPane {

    /// Every selected clip with pixels can be filmed: not an adjustment clip, the one kind the
    /// core refuses (ST-14); a nest clip is filmed as one card.
    var allStageable: Bool {
        let clips = binding.videoClips
        return !clips.isEmpty && clips.allSatisfy(\.canBeFilmed)
    }

    /// Every selected video clip has a BASE stage — the camera rows' gate.
    var allFilmed: Bool {
        let clips = binding.videoClips
        return !clips.isEmpty && clips.allSatisfy { $0.video?.stage != nil }
    }

    /// The section's note under Gathered (ST-12 as amended at ST5): the camera's move blurs only
    /// with Accumulated.
    static let gatheredBlurNote =
        "Gathered draws no camera motion blur. Choose Accumulated to blur the camera's move."

    /// The section's note for `clips` showing `shown`: `gatheredBlurNote` when every clip has a
    /// base stage, the shown method is Gathered and the shown Motion Blur is above 0; else nil.
    static func stageCameraNote(clips: [ClipSnapshot], shown: VideoProps) -> String? {
        let filmed = !clips.isEmpty && clips.allSatisfy { $0.video?.stage != nil }
        guard filmed, shown.stage?.dof == .gathered, shown.motionBlur > 0 else { return nil }
        return gatheredBlurNote
    }

    func stageCameraSection() -> InspectorSection {
        let binding = self.binding
        // The checkbox's clips: the selection less any put behind a subject, as Clip ▸ Film in
        // 3D's (`EditorViewController+Stage.swift`).
        func targets() -> [ClipSnapshot] {
            binding.videoClips.filter { $0.video?.behindSubject != true }
        }
        func anyOn() -> Bool { targets().contains { $0.video?.stage != nil } }
        func allOn() -> Bool {
            let clips = targets()
            return !clips.isEmpty && clips.allSatisfy { $0.video?.stage != nil }
        }
        let cameraOn: () -> Bool = { [weak self] in self?.allFilmed ?? false }
        func stage() -> StageProps { binding.videoProps.stage ?? StageProps() }
        // Only the targets without a stage take one, so a filmed clip keeps its camera.
        func onOps() -> [ReelOp] {
            targets().filter { $0.video?.stage == nil }.flatMap {
                binding.ops(video: VideoPatch(stage: .some(StagePatch())), for: $0)
            }
        }
        // Base whatever is selected: `structural(video:for:)` sends a null stage there.
        func offOps() -> [ReelOp] { binding.ops(video: VideoPatch(stage: .some(nil))) }
        func camera(_ patch: StagePatch) -> [ReelOp] {
            binding.ops(video: VideoPatch(stage: .some(patch)))
        }
        let check = OptionCheckboxControl(
            label: "Film in 3D", read: allOn,
            write: { value in binding.apply("Film in 3D", value ? onOps() : offOps()) },
            enabled: { !targets().isEmpty }, onEdit: { binding.edited() })
        let angle = StageProps.angleMax
        let roll = StageProps.rollMax
        let target = StageProps.targetMax * 100
        let framing = StageProps.framingRange
        let lens = StageProps.lensRange
        let fNumber = StageProps.fNumberRange
        let focusOn: () -> Bool = { cameraOn() && stage().focus != nil }
        // Clip ▸ Aim 3D Camera's mode (ST-15 as amended at ST7): one filmed clip.
        let aim = commandButton(
            "Aim on Canvas", #selector(EditorViewController.aimStageCamera(_:)),
            toolTip:
                "Drag a rectangle on the canvas to aim the camera at it; ⌥-click to set the "
                + "focus (Esc cancels). Each adds an action at the playhead",
            enabled: { [weak self] in (self?.allFilmed ?? false) && binding.isSingle })
        return InspectorSection(
            id: "video.stage_camera", title: "3D Camera",
            summary: { anyOn() ? "on" : "off" },
            note: { VideoPane.stageCameraNote(clips: binding.videoClips, shown: binding.videoProps) },
            reset: { binding.apply("Film in 3D", offOps()) },
            defaultExpanded: false,
            rows: [
                inspectorRow(
                    nil, [check], mixed: { anyOn() && !allOn() }, binding: binding,
                    writes: offOps(),
                    default: InspectorRowDefault(name: "Film in 3D", differs: anyOn, ops: offOps)),
                inspectorButtonRow([aim]),
                inspectorValueRow(
                    "Target X", binding, name: "3D Target X", unit: "%", decimals: 1,
                    min: -target, max: target, quick: [-25, 0, 25],
                    read: { stage().target.x * 100 },
                    ops: { camera(StagePatch(targetX: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.target.x } }, enabled: cameraOn),
                inspectorValueRow(
                    "Target Y", binding, name: "3D Target Y", unit: "%", decimals: 1,
                    min: -target, max: target, quick: [-25, 0, 25],
                    read: { stage().target.y * 100 },
                    ops: { camera(StagePatch(targetY: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.target.y } }, enabled: cameraOn),
                inspectorValueRow(
                    "Framing", binding, name: "3D Framing", unit: "%", decimals: 0,
                    min: framing.lowerBound * 100, max: framing.upperBound * 100,
                    quick: [25, 50, 100, 150],
                    read: { stage().framing * 100 },
                    ops: { camera(StagePatch(framing: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.framing } }, enabled: cameraOn),
                inspectorValueRow(
                    "Tilt", binding, name: "3D Tilt", unit: "°", decimals: 1,
                    min: -angle, max: angle, quick: [-30, 0, 30],
                    read: { stage().tilt },
                    ops: { camera(StagePatch(tilt: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.tilt } }, enabled: cameraOn),
                inspectorValueRow(
                    "Turn", binding, name: "3D Turn", unit: "°", decimals: 1,
                    min: -angle, max: angle, quick: [-30, 0, 30],
                    read: { stage().turn },
                    ops: { camera(StagePatch(turn: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.turn } }, enabled: cameraOn),
                inspectorValueRow(
                    "Roll", binding, name: "3D Roll", unit: "°", decimals: 1,
                    min: -roll, max: roll, quick: [-15, 0, 15],
                    read: { stage().roll },
                    ops: { camera(StagePatch(roll: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.roll } }, enabled: cameraOn),
                inspectorValueRow(
                    "Lens", binding, name: "3D Lens", unit: " mm", decimals: 0,
                    min: lens.lowerBound, max: lens.upperBound, quick: [24, 35, 50, 85],
                    read: { stage().lens },
                    ops: { camera(StagePatch(lens: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.lens } }, enabled: cameraOn),
                inspectorPopupRow(
                    "Focus", binding, name: "3D Focus", items: ["Follows Target", "Point"],
                    read: { stage().focus == nil ? 0 : 1 },
                    ops: { index in
                        let target = stage().target
                        return camera(
                            StagePatch(
                                focus: index == 1 ? .point(x: target.x, y: target.y) : .follows))
                    },
                    mixed: { binding.mixedVideo { $0.stage?.focus == nil } }, enabled: cameraOn),
                inspectorValueRow(
                    "Focus X", binding, name: "3D Focus X", unit: "%", decimals: 1,
                    min: -target, max: target, quick: [-25, 0, 25],
                    read: { (stage().focus?.x ?? stage().target.x) * 100 },
                    ops: { camera(StagePatch(focus: .point(x: $0 / 100, y: nil))) },
                    mixed: { binding.mixedVideo { $0.stage?.focus?.x } }, enabled: focusOn),
                inspectorValueRow(
                    "Focus Y", binding, name: "3D Focus Y", unit: "%", decimals: 1,
                    min: -target, max: target, quick: [-25, 0, 25],
                    read: { (stage().focus?.y ?? stage().target.y) * 100 },
                    ops: { camera(StagePatch(focus: .point(x: nil, y: $0 / 100))) },
                    mixed: { binding.mixedVideo { $0.stage?.focus?.y } }, enabled: focusOn),
                inspectorValueRow(
                    "f-number", binding, name: "3D f-number", decimals: 1,
                    min: fNumber.lowerBound, max: fNumber.upperBound, quick: [1.4, 2.8, 5.6, 11],
                    read: { stage().fNumber },
                    ops: { camera(StagePatch(fNumber: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.fNumber } }, enabled: cameraOn),
                inspectorPopupRow(
                    "Depth of Field", binding, name: "3D Depth of Field",
                    items: ["Accumulated", "Gathered"],
                    read: { stage().dof == .gathered ? 1 : 0 },
                    ops: { camera(StagePatch(dof: $0 == 1 ? .gathered : .accumulated)) },
                    mixed: { binding.mixedVideo { $0.stage?.dof } }, enabled: cameraOn),
            ])
    }
}
