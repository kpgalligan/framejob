import Foundation

// MARK: - Film in 3D in the model

// The read-only mirror of `core/src/model_stage.rs` (formats 45–47, road map "stage-3d" ST2,
// ST4 and ST6, spec §11 ST-5), and the sparse patch the 3D Camera and 3D Look sections and
// Clip ▸ Film in 3D write; the look's own types are `StageLookProps.swift`'s. **Rust decides
// the camera**: the eye, the basis and the outline are `core/src/stage_camera.rs`'s, published
// in the recipe's `stages` (`FrameRecipe+Stage.swift`); nothing here computes one. Every
// decode is lenient, the core's defaults standing in for a key that does not read, as the
// other snapshot types do.

/// A point on the card as fractions of its width and height from its
/// centre, y down (`video.stage.target`).
struct StagePoint: Codable, Equatable {
    var x: Double
    var y: Double

    init(x: Double = 0, y: Double = 0) {
        self.x = x
        self.y = y
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        x = c.lenient(.x, 0)
        y = c.lenient(.y, 0)
    }
}

/// Depth of field's method (`video.stage.dof`, ST-11): the base's at every time.
enum StageDepth: String, Codable {
    case accumulated, gathered
}

/// A sparse patch's `focus` (ST-5 as amended at ST4): `.follows` writes `null` (the target),
/// `.point` a sparse `{x, y}`, each coordinate only when set.
enum StageFocusPatch: Equatable {
    case follows
    case point(x: Double?, y: Double?)
}

/// A clip's `video.stage` (ST-5): its presence and its `dof` are the clip's base values at
/// every time; every number animates in an action.
struct StageProps: Codable, Equatable {
    var target: StagePoint
    /// 0.05…4: the fraction of the card's width the frame spans at the target.
    var framing: Double
    /// Degrees, −85…85.
    var tilt: Double
    /// Degrees, −85…85.
    var turn: Double
    /// Degrees, −180…180.
    var roll: Double
    /// mm on a 36 mm-wide sensor, 12…200.
    var lens: Double
    /// The point the lens focuses on; nil follows the target.
    var focus: StagePoint?
    /// f-stops, 1…22.
    var fNumber: Double
    var dof: StageDepth
    /// The light fixed to the stage (format 47).
    var light: StageLightProps
    /// The picture's light, × reference white, 0…8.
    var brightness: Double
    var bloom: StageBloomProps
    /// EV, −4…4.
    var exposure: Double
    /// The fraction of the output's range rolled toward its peak, 0…1.
    var shoulder: Double

    /// The core's ranges (`STAGE_*` in `model_stage.rs`).
    static let targetMax = 0.5
    static let framingRange = 0.05...4.0
    static let angleMax = 85.0
    static let rollMax = 180.0
    static let lensRange = 12.0...200.0
    static let fNumberRange = 1.0...22.0

    init(
        target: StagePoint = StagePoint(), framing: Double = 1, tilt: Double = 0,
        turn: Double = 0, roll: Double = 0, lens: Double = 50, focus: StagePoint? = nil,
        fNumber: Double = 2.8, dof: StageDepth = .accumulated,
        light: StageLightProps = StageLightProps(), brightness: Double = 1,
        bloom: StageBloomProps = StageBloomProps(), exposure: Double = 0, shoulder: Double = 0
    ) {
        self.target = target
        self.framing = framing
        self.tilt = tilt
        self.turn = turn
        self.roll = roll
        self.lens = lens
        self.focus = focus
        self.fNumber = fNumber
        self.dof = dof
        self.light = light
        self.brightness = brightness
        self.bloom = bloom
        self.exposure = exposure
        self.shoulder = shoulder
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        target = c.lenient(.target, StagePoint())
        framing = c.lenient(.framing, 1)
        tilt = c.lenient(.tilt, 0)
        turn = c.lenient(.turn, 0)
        roll = c.lenient(.roll, 0)
        lens = c.lenient(.lens, 50)
        focus = c.lenient(.focus)
        fNumber = c.lenient(.fNumber, 2.8)
        dof = c.lenient(.dof, StageDepth.accumulated)
        light = c.lenient(.light, StageLightProps())
        brightness = c.lenient(.brightness, 1)
        bloom = c.lenient(.bloom, StageBloomProps())
        exposure = c.lenient(.exposure, 0)
        shoulder = c.lenient(.shoulder, 0)
    }
}

/// A sparse stage: only the keys set are written, so each row of the 3D
/// Camera section writes its own key — on the base a merge, inside an
/// action an end naming that key alone. An empty patch writes `{}`, which
/// turns the group on at its defaults (Film in 3D). `look` carries the 3D Look
/// section's keys, written at the stage's own level.
struct StagePatch: Codable, Equatable {
    var targetX: Double?
    var targetY: Double?
    var framing: Double?
    var tilt: Double?
    var turn: Double?
    var roll: Double?
    var lens: Double?
    var focus: StageFocusPatch?
    var fNumber: Double?
    var dof: StageDepth?
    var look: StageLookPatch?

    init(
        targetX: Double? = nil, targetY: Double? = nil, framing: Double? = nil,
        tilt: Double? = nil, turn: Double? = nil, roll: Double? = nil, lens: Double? = nil,
        focus: StageFocusPatch? = nil, fNumber: Double? = nil, dof: StageDepth? = nil,
        look: StageLookPatch? = nil
    ) {
        self.targetX = targetX
        self.targetY = targetY
        self.framing = framing
        self.tilt = tilt
        self.turn = turn
        self.roll = roll
        self.lens = lens
        self.focus = focus
        self.fNumber = fNumber
        self.dof = dof
        self.look = look
    }

    /// This patch less `dof`, the one key an action's end refuses (ST-5 as amended at ST4).
    var animatable: StagePatch {
        var next = self
        next.dof = nil
        return next
    }

    private enum Keys: String, CodingKey {
        case target, framing, tilt, turn, roll, lens, focus, fNumber, dof, x, y
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Keys.self)
        let target = try? c.nestedContainer(keyedBy: Keys.self, forKey: .target)
        targetX = target.flatMap { $0.lenient(.x) }
        targetY = target.flatMap { $0.lenient(.y) }
        framing = c.lenient(.framing)
        tilt = c.lenient(.tilt)
        turn = c.lenient(.turn)
        roll = c.lenient(.roll)
        lens = c.lenient(.lens)
        if c.contains(.focus) {
            if let point = try? c.nestedContainer(keyedBy: Keys.self, forKey: .focus) {
                focus = .point(x: point.lenient(.x), y: point.lenient(.y))
            } else {
                focus = .follows
            }
        }
        fNumber = c.lenient(.fNumber)
        dof = c.lenient(.dof)
        let look = try StageLookPatch(from: decoder)
        self.look = look.isEmpty ? nil : look
    }

    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Keys.self)
        if targetX != nil || targetY != nil {
            var target = c.nestedContainer(keyedBy: Keys.self, forKey: .target)
            try target.encodeIfPresent(targetX, forKey: .x)
            try target.encodeIfPresent(targetY, forKey: .y)
        }
        try c.encodeIfPresent(framing, forKey: .framing)
        try c.encodeIfPresent(tilt, forKey: .tilt)
        try c.encodeIfPresent(turn, forKey: .turn)
        try c.encodeIfPresent(roll, forKey: .roll)
        try c.encodeIfPresent(lens, forKey: .lens)
        switch focus {
        case .none: break
        case .follows: try c.encodeNil(forKey: .focus)
        case .point(let x, let y):
            var point = c.nestedContainer(keyedBy: Keys.self, forKey: .focus)
            try point.encodeIfPresent(x, forKey: .x)
            try point.encodeIfPresent(y, forKey: .y)
        }
        try c.encodeIfPresent(fNumber, forKey: .fNumber)
        try c.encodeIfPresent(dof, forKey: .dof)
        try look?.encode(to: encoder)
    }

    var isEmpty: Bool {
        targetX == nil && targetY == nil && framing == nil && tilt == nil && turn == nil
            && roll == nil && lens == nil && focus == nil && fNumber == nil && dof == nil
            && (look?.isEmpty ?? true)
    }

    /// The set keys under the model's names, `target`'s two nested.
    var dictionary: [String: Any] {
        var d: [String: Any] = [:]
        var target: [String: Any] = [:]
        if let targetX { target["x"] = targetX }
        if let targetY { target["y"] = targetY }
        if !target.isEmpty { d["target"] = target }
        if let framing { d["framing"] = framing }
        if let tilt { d["tilt"] = tilt }
        if let turn { d["turn"] = turn }
        if let roll { d["roll"] = roll }
        if let lens { d["lens"] = lens }
        switch focus {
        case .none: break
        case .follows: d["focus"] = NSNull()
        case .point(let x, let y):
            var point: [String: Any] = [:]
            if let x { point["x"] = x }
            if let y { point["y"] = y }
            d["focus"] = point
        }
        if let fNumber { d["f_number"] = fNumber }
        if let dof { d["dof"] = dof.rawValue }
        if let look { d.merge(look.dictionary) { _, new in new } }
        return d
    }
}

extension ClipSnapshot {
    /// Whether the core takes `video.stage` on this clip's kind: every picture clip, a nest clip
    /// included (its tracks filmed as one card, ST3), but an adjustment clip (spec §11 ST-14).
    var canBeFilmed: Bool {
        switch source {
        case .adjustment: return false
        case .nest, .media, .still, .image, .text, .shape, .graphic: return true
        }
    }
}
