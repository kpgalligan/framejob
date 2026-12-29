import AppKit

/// The Picture sub-tab's 3D Look section (road map "stage-3d" ST6, spec §11 ST-13, ST-15), right
/// after 3D Camera: the light fixed to the stage (around, height, softness, strength, colour),
/// the screen's brightness, bloom (strength, threshold), exposure and the shoulder. Each row
/// writes a sparse `StagePatch(look:)` through the inspector's one rule — the selected action's
/// end, else the base — and every write, a row's default and Reset included, goes through one
/// gate, `look(_:)`, which answers no ops unless every clip it is asked about has a BASE stage
/// (`allFilmed`; the selection for a row's edit, each clip alone for a default and Reset): a write to a clip with no base stage would land on the base
/// (`structural(video:for:)`) and turn Film in 3D on, which is the 3D Camera section's
/// checkbox's to do. The rows are enabled by the same test. Rust decides the light's direction,
/// its lobe and the exposure's gain (`recipe_stage.rs`); nothing here computes one.
extension VideoPane {

    func stageLookSection() -> InspectorSection {
        let binding = self.binding
        let filmed: () -> Bool = { [weak self] in self?.allFilmed ?? false }
        func stage() -> StageProps { binding.videoProps.stage ?? StageProps() }
        // The one door every write of this section goes through (module doc).
        func look(_ patch: StageLookPatch) -> [ReelOp] {
            guard filmed() else { return [] }
            return binding.ops(video: VideoPatch(stage: .some(StagePatch(look: patch))))
        }
        func differs() -> Bool {
            let shown = stage()
            let rest = StageProps()
            return shown.light != rest.light || shown.brightness != rest.brightness
                || shown.bloom != rest.bloom || shown.exposure != rest.exposure
                || shown.shoulder != rest.shoulder
        }
        let around = StageProps.lightAroundMax
        let height = StageProps.lightHeightMax
        let strength = StageProps.lightStrengthMax * 100
        let brightness = StageProps.brightnessMax * 100
        let threshold = StageProps.bloomThresholdMax * 100
        let exposure = StageProps.exposureMax
        return InspectorSection(
            id: "video.stage_look", title: "3D Look",
            summary: { differs() ? "adjusted" : "default" },
            reset: {
                // The filmed clips of the selection: `look` alone answers for none
                // while one is not filmed (spec §11 #758).
                let ops = binding.eachClip { look(.defaults) }.flatMap { $0 }
                if !ops.isEmpty { binding.apply("3D Look", ops) }
            },
            defaultExpanded: false,
            rows: [
                inspectorValueRow(
                    "Light Around", binding, name: "3D Light Around", unit: "°", decimals: 0,
                    min: -around, max: around, quick: [-90, 0, 45, 90],
                    read: { stage().light.around },
                    ops: { look(StageLookPatch(lightAround: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.light.around } }, enabled: filmed),
                inspectorValueRow(
                    "Light Height", binding, name: "3D Light Height", unit: "°", decimals: 0,
                    min: 0, max: height, quick: [15, 35, 60, 90],
                    read: { stage().light.height },
                    ops: { look(StageLookPatch(lightHeight: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.light.height } }, enabled: filmed),
                inspectorValueRow(
                    "Light Softness", binding, name: "3D Light Softness", unit: "%", decimals: 0,
                    min: 0, max: 100, quick: [10, 30, 60, 100],
                    read: { stage().light.softness * 100 },
                    ops: { look(StageLookPatch(lightSoftness: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.light.softness } }, enabled: filmed),
                inspectorValueRow(
                    "Light Strength", binding, name: "3D Light Strength", unit: "%", decimals: 0,
                    min: 0, max: strength, quick: [0, 50, 100, 200],
                    read: { stage().light.strength * 100 },
                    ops: { look(StageLookPatch(lightStrength: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.light.strength } }, enabled: filmed),
                inspectorColorRow(
                    "Light Color", binding, name: "3D Light Color",
                    read: { stage().light.color },
                    ops: { look(StageLookPatch(lightColor: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.light.color } }, enabled: filmed),
                inspectorValueRow(
                    "Brightness", binding, name: "3D Brightness", unit: "%",
                    decimals: 0, min: 0, max: brightness, quick: [100, 150, 200, 400],
                    read: { stage().brightness * 100 },
                    ops: { look(StageLookPatch(brightness: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.brightness } }, enabled: filmed),
                inspectorValueRow(
                    "Bloom", binding, name: "3D Bloom", unit: "%", decimals: 0,
                    min: 0, max: 100, quick: [0, 25, 50, 100],
                    read: { stage().bloom.strength * 100 },
                    ops: { look(StageLookPatch(bloomStrength: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.bloom.strength } }, enabled: filmed),
                inspectorValueRow(
                    "Threshold", binding, name: "3D Bloom Threshold", unit: "%",
                    decimals: 0, min: 0, max: threshold, quick: [50, 100, 150, 200],
                    read: { stage().bloom.threshold * 100 },
                    ops: { look(StageLookPatch(bloomThreshold: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.bloom.threshold } }, enabled: filmed),
                inspectorValueRow(
                    "Exposure (EV)", binding, name: "3D Exposure", decimals: 2,
                    min: -exposure, max: exposure, quick: [-1, 0, 0.5, 1],
                    read: { stage().exposure },
                    ops: { look(StageLookPatch(exposure: $0)) },
                    mixed: { binding.mixedVideo { $0.stage?.exposure } }, enabled: filmed),
                inspectorValueRow(
                    "Shoulder", binding, name: "3D Shoulder", unit: "%", decimals: 0,
                    min: 0, max: 100, quick: [0, 25, 50, 100],
                    read: { stage().shoulder * 100 },
                    ops: { look(StageLookPatch(shoulder: $0 / 100)) },
                    mixed: { binding.mixedVideo { $0.stage?.shoulder } }, enabled: filmed),
            ])
    }
}
