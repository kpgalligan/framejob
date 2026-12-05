import Foundation

// MARK: - The 3D look in the model

// The read-only mirror of the look's keys in `core/src/model_stage.rs` (format 47, road map
// "stage-3d" ST6, spec §11 ST-5 as amended at ST6) — the light fixed to the stage, the screen's
// brightness, bloom, exposure and the shoulder — and the sparse patch the 3D Look section writes
// (`VideoPane+StageLook.swift`). **Rust decides the look's numbers**: the light's direction,
// its lobe's width and the exposure's gain are `core/src/recipe_stage.rs`'s, published in each
// level's `look` (`FrameRecipe+Stage.swift`); nothing here computes one. Every decode is
// lenient, the core's defaults standing in for a key that does not read.

/// The light fixed to the stage (`video.stage.light`, ST-5): degrees from above clockwise seen
/// from the front, degrees above the card's plane, a softness 0…1, a strength 0…4 and a colour
/// whose alpha scales the strength.
struct StageLightProps: Codable, Equatable {
    var around: Double
    var height: Double
    var softness: Double
    var strength: Double
    var color: RGBA

    init(
        around: Double = 45, height: Double = 35, softness: Double = 0.3, strength: Double = 1,
        color: RGBA = [1, 1, 1, 1]
    ) {
        self.around = around
        self.height = height
        self.softness = softness
        self.strength = strength
        self.color = color
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        around = c.lenient(.around, 45)
        height = c.lenient(.height, 35)
        softness = c.lenient(.softness, 0.3)
        strength = c.lenient(.strength, 1)
        color = c.lenient(.color, [1, 1, 1, 1])
    }
}

/// Bloom (`video.stage.bloom`, ST-5): its mix 0…1 and its threshold in reference whites 0…4.
struct StageBloomProps: Codable, Equatable {
    var strength: Double
    var threshold: Double

    init(strength: Double = 0, threshold: Double = 1) {
        self.strength = strength
        self.threshold = threshold
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        strength = c.lenient(.strength, 0)
        threshold = c.lenient(.threshold, 1)
    }
}

extension StageProps {
    /// The look's ranges (`STAGE_*` in `model_stage.rs`).
    static let lightAroundMax = 180.0
    static let lightHeightMax = 90.0
    static let lightStrengthMax = 4.0
    static let brightnessMax = 8.0
    static let bloomThresholdMax = 4.0
    static let exposureMax = 4.0
}

/// A sparse look, part of a `StagePatch`: only the keys set are written, at the stage's own
/// level (`light: {…}`, `brightness`, `bloom: {…}`, `exposure`, `shoulder`), so each row of the
/// 3D Look section writes its own key — on the base a merge, inside an action an end naming
/// that key alone.
struct StageLookPatch: Equatable {
    var lightAround: Double?
    var lightHeight: Double?
    var lightSoftness: Double?
    var lightStrength: Double?
    var lightColor: RGBA?
    var brightness: Double?
    var bloomStrength: Double?
    var bloomThreshold: Double?
    var exposure: Double?
    var shoulder: Double?

    init(
        lightAround: Double? = nil, lightHeight: Double? = nil, lightSoftness: Double? = nil,
        lightStrength: Double? = nil, lightColor: RGBA? = nil, brightness: Double? = nil,
        bloomStrength: Double? = nil, bloomThreshold: Double? = nil, exposure: Double? = nil,
        shoulder: Double? = nil
    ) {
        self.lightAround = lightAround
        self.lightHeight = lightHeight
        self.lightSoftness = lightSoftness
        self.lightStrength = lightStrength
        self.lightColor = lightColor
        self.brightness = brightness
        self.bloomStrength = bloomStrength
        self.bloomThreshold = bloomThreshold
        self.exposure = exposure
        self.shoulder = shoulder
    }

    /// Every key at the core's default: the 3D Look section's Reset.
    static let defaults: StageLookPatch = {
        let light = StageLightProps()
        let bloom = StageBloomProps()
        return StageLookPatch(
            lightAround: light.around, lightHeight: light.height, lightSoftness: light.softness,
            lightStrength: light.strength, lightColor: light.color, brightness: 1,
            bloomStrength: bloom.strength, bloomThreshold: bloom.threshold, exposure: 0,
            shoulder: 0)
    }()

    var isEmpty: Bool {
        lightAround == nil && lightHeight == nil && lightSoftness == nil && lightStrength == nil
            && lightColor == nil && brightness == nil && bloomStrength == nil
            && bloomThreshold == nil && exposure == nil && shoulder == nil
    }

    /// The set keys under the model's names, `light`'s and `bloom`'s nested.
    var dictionary: [String: Any] {
        var d: [String: Any] = [:]
        var light: [String: Any] = [:]
        if let lightAround { light["around"] = lightAround }
        if let lightHeight { light["height"] = lightHeight }
        if let lightSoftness { light["softness"] = lightSoftness }
        if let lightStrength { light["strength"] = lightStrength }
        if let lightColor { light["color"] = lightColor }
        if !light.isEmpty { d["light"] = light }
        if let brightness { d["brightness"] = brightness }
        var bloom: [String: Any] = [:]
        if let bloomStrength { bloom["strength"] = bloomStrength }
        if let bloomThreshold { bloom["threshold"] = bloomThreshold }
        if !bloom.isEmpty { d["bloom"] = bloom }
        if let exposure { d["exposure"] = exposure }
        if let shoulder { d["shoulder"] = shoulder }
        return d
    }

    private enum Keys: String, CodingKey {
        case light, brightness, bloom, exposure, shoulder
        case around, height, softness, strength, color, threshold
    }

    /// The look's keys read from a stage patch's own container (`StagePatch.init(from:)`).
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Keys.self)
        let light = try? c.nestedContainer(keyedBy: Keys.self, forKey: .light)
        lightAround = light.flatMap { $0.lenient(.around) }
        lightHeight = light.flatMap { $0.lenient(.height) }
        lightSoftness = light.flatMap { $0.lenient(.softness) }
        lightStrength = light.flatMap { $0.lenient(.strength) }
        lightColor = light.flatMap { $0.lenient(.color) }
        brightness = c.lenient(.brightness)
        let bloom = try? c.nestedContainer(keyedBy: Keys.self, forKey: .bloom)
        bloomStrength = bloom.flatMap { $0.lenient(.strength) }
        bloomThreshold = bloom.flatMap { $0.lenient(.threshold) }
        exposure = c.lenient(.exposure)
        shoulder = c.lenient(.shoulder)
    }

    /// The set keys written into a stage patch's own container (`StagePatch.encode(to:)`).
    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Keys.self)
        if lightAround != nil || lightHeight != nil || lightSoftness != nil
            || lightStrength != nil || lightColor != nil
        {
            var light = c.nestedContainer(keyedBy: Keys.self, forKey: .light)
            try light.encodeIfPresent(lightAround, forKey: .around)
            try light.encodeIfPresent(lightHeight, forKey: .height)
            try light.encodeIfPresent(lightSoftness, forKey: .softness)
            try light.encodeIfPresent(lightStrength, forKey: .strength)
            try light.encodeIfPresent(lightColor, forKey: .color)
        }
        try c.encodeIfPresent(brightness, forKey: .brightness)
        if bloomStrength != nil || bloomThreshold != nil {
            var bloom = c.nestedContainer(keyedBy: Keys.self, forKey: .bloom)
            try bloom.encodeIfPresent(bloomStrength, forKey: .strength)
            try bloom.encodeIfPresent(bloomThreshold, forKey: .threshold)
        }
        try c.encodeIfPresent(exposure, forKey: .exposure)
        try c.encodeIfPresent(shoulder, forKey: .shoulder)
    }
}
