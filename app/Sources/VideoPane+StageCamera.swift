import AppKit

/// The Picture sub-tab's 3D Camera section (road map "stage-3d" ST2, spec §11 ST-15), right
/// after Transform: Film in 3D, then the camera's target, framing, angles and lens. The
/// checkbox and Reset are the clip's — one base `set_video` named "Film in 3D" whatever is
/// selected, since the group's presence is the base's at every time (ST-5) and
/// `structural(video:for:)` sends a `stage` null, or any write to a clip with no base stage,
/// there. The camera rows write a sparse `StagePatch` through the inspector's one rule: the
/// selected action's end, else the base; they are enabled when every selected clip has a base
/// stage. Rust decides what the camera films; nothing here computes it.
extension VideoPane {

    /// Every selected clip with pixels can be filmed: neither a nest clip (until ST3) nor an
    /// adjustment clip, the two the core refuses (ST-14).
    var allStageable: Bool {
        let clips = binding.videoClips
        return !clips.isEmpty && clips.allSatisfy(\.canBeFilmed)
    }

    /// Every selected video clip has a BASE stage — the camera rows' gate.
    private var allFilmed: Bool {
        let clips = binding.videoClips
        return !clips.isEmpty && clips.allSatisfy { $0.video?.stage != nil }
    }

    func stageCameraSection() -> InspectorSection {
        let binding = self.binding
        func anyOn() -> Bool { binding.videoClips.contains { $0.video?.stage != nil } }
        let allOn: () -> Bool = { [weak self] in self?.allFilmed ?? false }
        func stage() -> StageProps { binding.videoProps.stage ?? StageProps() }
        // Only the clips without a stage take one, so a filmed clip keeps its camera.
        func onOps() -> [ReelOp] {
            binding.videoClips.filter { $0.video?.stage == nil }.flatMap {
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
            enabled: { true }, onEdit: { binding.edited() })
        let angle = StageProps.angleMax
        let roll = StageProps.rollMax
        let target = StageProps.targetMax * 100
        let framing = StageProps.framingRange
        let lens = StageProps.lensRange
        return InspectorSection(
            id: "video.stage_camera", title: "3D Camera",
            summary: { anyOn() ? "on" : "off" },
            reset: { binding.apply("Film in 3D", offOps()) },
            defaultExpanded: false,
            rows: [
                inspectorRow(
                    nil, [check], mixed: { anyOn() && !allOn() }, binding: binding,
                    writes: offOps(),
                    default: InspectorRowDefault(name: "Film in 3D", differs: anyOn, ops: offOps)),
                inspectorValueRow(
                    "Target X", binding, name: "3D Target X", unit: "%", decimals: 1,
                    min: -target, max: target, quick: [-25, 0, 25],
                    read: { stage().target.x * 100 },
                    ops: { camera(StagePatch(targetX: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.target.x } }, enabled: allOn),
                inspectorValueRow(
                    "Target Y", binding, name: "3D Target Y", unit: "%", decimals: 1,
                    min: -target, max: target, quick: [-25, 0, 25],
                    read: { stage().target.y * 100 },
                    ops: { camera(StagePatch(targetY: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.target.y } }, enabled: allOn),
                inspectorValueRow(
                    "Framing", binding, name: "3D Framing", unit: "%", decimals: 0,
                    min: framing.lowerBound * 100, max: framing.upperBound * 100,
                    quick: [25, 50, 100, 150],
                    read: { stage().framing * 100 },
                    ops: { camera(StagePatch(framing: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.framing } }, enabled: allOn),
                inspectorValueRow(
                    "Tilt", binding, name: "3D Tilt", unit: "°", decimals: 1,
                    min: -angle, max: angle, quick: [-30, 0, 30],
                    read: { stage().tilt },
                    ops: { camera(StagePatch(tilt: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.tilt } }, enabled: allOn),
                inspectorValueRow(
                    "Turn", binding, name: "3D Turn", unit: "°", decimals: 1,
                    min: -angle, max: angle, quick: [-30, 0, 30],
                    read: { stage().turn },
                    ops: { camera(StagePatch(turn: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.turn } }, enabled: allOn),
                inspectorValueRow(
                    "Roll", binding, name: "3D Roll", unit: "°", decimals: 1,
                    min: -roll, max: roll, quick: [-15, 0, 15],
                    read: { stage().roll },
                    ops: { camera(StagePatch(roll: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.roll } }, enabled: allOn),
                inspectorValueRow(
                    "Lens", binding, name: "3D Lens", unit: " mm", decimals: 0,
                    min: lens.lowerBound, max: lens.upperBound, quick: [24, 35, 50, 85],
                    read: { stage().lens },
                    ops: { camera(StagePatch(lens: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.lens } }, enabled: allOn),
            ])
    }
}
