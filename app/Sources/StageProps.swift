import Foundation

// MARK: - Film in 3D in the model

// The read-only mirror of `core/src/model_stage.rs` (format 45, road map
// "stage-3d" ST2, spec §11 ST-5), and the sparse patch the 3D Camera section
// and Clip ▸ Film in 3D write. **Rust decides the camera**: the eye, the
// basis and the outline are `core/src/stage_camera.rs`'s, published in the
// recipe's `stages` (`FrameRecipe+Stage.swift`); nothing here computes one.
// Every decode is lenient, the core's defaults standing in for a key that
// does not read, as the other snapshot types do.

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

/// A clip's `video.stage` (ST-5): its presence is the clip's base value at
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

    /// The core's ranges (`STAGE_*` in `model_stage.rs`).
    static let targetMax = 0.5
    static let framingRange = 0.05...4.0
    static let angleMax = 85.0
    static let rollMax = 180.0
    static let lensRange = 12.0...200.0

    init(
        target: StagePoint = StagePoint(), framing: Double = 1, tilt: Double = 0,
        turn: Double = 0, roll: Double = 0, lens: Double = 50
    ) {
        self.target = target
        self.framing = framing
        self.tilt = tilt
        self.turn = turn
        self.roll = roll
        self.lens = lens
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        target = c.lenient(.target, StagePoint())
        framing = c.lenient(.framing, 1)
        tilt = c.lenient(.tilt, 0)
        turn = c.lenient(.turn, 0)
        roll = c.lenient(.roll, 0)
        lens = c.lenient(.lens, 50)
    }
}

/// A sparse stage: only the keys set are written, so each row of the 3D
/// Camera section writes its own key — on the base a merge, inside an
/// action an end naming that key alone. An empty patch writes `{}`, which
/// turns the group on at its defaults (Film in 3D).
struct StagePatch: Codable, Equatable {
    var targetX: Double?
    var targetY: Double?
    var framing: Double?
    var tilt: Double?
    var turn: Double?
    var roll: Double?
    var lens: Double?

    init(
        targetX: Double? = nil, targetY: Double? = nil, framing: Double? = nil,
        tilt: Double? = nil, turn: Double? = nil, roll: Double? = nil, lens: Double? = nil
    ) {
        self.targetX = targetX
        self.targetY = targetY
        self.framing = framing
        self.tilt = tilt
        self.turn = turn
        self.roll = roll
        self.lens = lens
    }

    private enum Keys: String, CodingKey {
        case target, framing, tilt, turn, roll, lens, x, y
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
    }

    var isEmpty: Bool {
        targetX == nil && targetY == nil && framing == nil && tilt == nil && turn == nil
            && roll == nil && lens == nil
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
