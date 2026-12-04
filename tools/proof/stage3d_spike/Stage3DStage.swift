// The stage-3d look spike: the stage file's types, the keys' interpolation and
// the camera's maths. No Metal here; Stage3D.metal shares no code with it.
//
// Geometry (mm): the card is the plane z = 0, centred on the origin, +X the
// picture's right, +Y its up, normal +Z. uv (0,0) is top-left, (1,1)
// bottom-right. With T the look-at point and d, e, a the distance, elevation
// and azimuth: eye = T + d·(cos e·sin a, −cos e·cos a, sin e); up before roll
// = (−sin e·sin a, sin e·cos a, cos e); e = 90° is head-on. The 36 mm sensor
// width spans the output width.

import Foundation
import simd

struct Stage3DCard: Codable {
    var mm_per_point: Float
    var corner_radius_pt: Float
    var emission_gain: Float
}

struct Stage3DLight: Codable {
    var at_uv: [Float]
    var height_mm: Float
    var intensity: Float
    var size_deg: Float
    var pool: Float
    var environment: Float
}

struct Stage3DDof: Codable {
    var max_blur: Float
}

struct Stage3DBloom: Codable {
    var strength: Float
    var threshold: Float
}

struct Stage3DFilm: Codable {
    var exposure_ev: Float
    var shoulder_knee: Float
    var vignette: Float
    var grain: Float
}

struct Stage3DKey: Codable {
    var t: Float
    var focal_mm: Float
    var f_number: Float
    var distance_mm: Float
    var elevation_deg: Float
    var azimuth_deg: Float
    var roll_deg: Float
    var look_at_uv: [Float]
    var focus_uv: [Float]
}

struct Stage3DStage: Codable {
    var fps: Int
    var seconds: Float
    var card: Stage3DCard
    var light: Stage3DLight
    var dof: Stage3DDof
    var bloom: Stage3DBloom
    var film: Stage3DFilm
    var keys: [Stage3DKey]

    var frameCount: Int { max(1, Int((Float(fps) * seconds).rounded())) }
}

/// The keys' channels at one time, interpolated.
struct Stage3DPose {
    var focalMM: Float
    var fNumber: Float
    var distanceMM: Float
    var elevationDeg: Float
    var azimuthDeg: Float
    var rollDeg: Float
    var lookAtUV: SIMD2<Float>
    var focusUV: SIMD2<Float>
}

struct Stage3DCamera {
    var eye: SIMD3<Float>
    var right: SIMD3<Float>
    var up: SIMD3<Float>
    var forward: SIMD3<Float>
    var fPx: Float
    var focusDistance: Float
    var aperture: Float
    /// The frame's interpolated keys (the focus point's uv among them).
    var pose: Stage3DPose
}

enum Stage3DStageError: Error, CustomStringConvertible {
    case invalid(String)
    var description: String {
        switch self {
        case .invalid(let why): return why
        }
    }
}

func stage3dValidate(_ stage: Stage3DStage) throws {
    guard stage.fps > 0, stage.seconds > 0 else {
        throw Stage3DStageError.invalid("the stage's fps and seconds must be positive")
    }
    guard !stage.keys.isEmpty else { throw Stage3DStageError.invalid("the stage has no keys") }
    for (i, key) in stage.keys.enumerated() {
        guard key.look_at_uv.count == 2, key.focus_uv.count == 2 else {
            throw Stage3DStageError.invalid("key \(i): look_at_uv and focus_uv take two numbers")
        }
        if i > 0 && key.t <= stage.keys[i - 1].t {
            throw Stage3DStageError.invalid("key \(i): times must increase")
        }
    }
    guard stage.light.at_uv.count == 2 else {
        throw Stage3DStageError.invalid("light.at_uv takes two numbers")
    }
}

/// A monotone cubic Hermite spline through (times, values): Catmull–Rom
/// tangents, zero at the first and last key, limited so no segment overshoots
/// its two keys (a tangent is zero where the secants change sign, and at most
/// three times either neighbouring secant).
func stage3dMonotoneCubic(times: [Float], values: [Float], at t: Float) -> Float {
    let n = times.count
    if n == 1 || t <= times[0] { return values[0] }
    if t >= times[n - 1] { return values[n - 1] }
    var secants = [Float](repeating: 0, count: n - 1)
    for i in 0..<(n - 1) {
        secants[i] = (values[i + 1] - values[i]) / (times[i + 1] - times[i])
    }
    var tangents = [Float](repeating: 0, count: n)
    for i in 1..<max(1, n - 1) where i < n - 1 {
        let before = secants[i - 1], after = secants[i]
        if before == 0 || after == 0 || (before > 0) != (after > 0) {
            tangents[i] = 0
            continue
        }
        var m = (values[i + 1] - values[i - 1]) / (times[i + 1] - times[i - 1])
        let limit = 3 * min(abs(before), abs(after))
        m = max(-limit, min(limit, m))
        tangents[i] = m
    }
    var k = 0
    while k < n - 2 && t > times[k + 1] { k += 1 }
    let h = times[k + 1] - times[k]
    let s = (t - times[k]) / h
    let s2 = s * s, s3 = s2 * s
    let h00 = 2 * s3 - 3 * s2 + 1
    let h10 = s3 - 2 * s2 + s
    let h01 = -2 * s3 + 3 * s2
    let h11 = s3 - s2
    return h00 * values[k] + h10 * h * tangents[k] + h01 * values[k + 1] + h11 * h * tangents[k + 1]
}

func stage3dPose(_ stage: Stage3DStage, frame: Int) -> Stage3DPose {
    let t = Float(frame) / Float(stage.fps)
    let times = stage.keys.map(\.t)
    func channel(_ value: (Stage3DKey) -> Float) -> Float {
        stage3dMonotoneCubic(times: times, values: stage.keys.map(value), at: t)
    }
    return Stage3DPose(
        focalMM: channel(\.focal_mm), fNumber: channel(\.f_number),
        distanceMM: channel(\.distance_mm), elevationDeg: channel(\.elevation_deg),
        azimuthDeg: channel(\.azimuth_deg), rollDeg: channel(\.roll_deg),
        lookAtUV: SIMD2(channel { $0.look_at_uv[0] }, channel { $0.look_at_uv[1] }),
        focusUV: SIMD2(channel { $0.focus_uv[0] }, channel { $0.focus_uv[1] }))
}

/// A uv on the card as a point in mm.
func stage3dCardPoint(uv: SIMD2<Float>, cardSizeMM: SIMD2<Float>) -> SIMD3<Float> {
    SIMD3((uv.x - 0.5) * cardSizeMM.x, (0.5 - uv.y) * cardSizeMM.y, 0)
}

func stage3dCamera(_ stage: Stage3DStage, frame: Int, cardSizeMM: SIMD2<Float>, width: Int,
                   height: Int, fNumber: Float? = nil) -> Stage3DCamera {
    let pose = stage3dPose(stage, frame: frame)
    let radians = Float.pi / 180
    let e = pose.elevationDeg * radians, a = pose.azimuthDeg * radians, r = pose.rollDeg * radians
    let target = stage3dCardPoint(uv: pose.lookAtUV, cardSizeMM: cardSizeMM)
    let outward = SIMD3<Float>(cos(e) * sin(a), -cos(e) * cos(a), sin(e))
    let eye = target + pose.distanceMM * outward
    let forward = simd_normalize(-outward)
    let up0 = SIMD3<Float>(-sin(e) * sin(a), sin(e) * cos(a), cos(e))
    let right0 = simd_normalize(simd_cross(forward, up0))
    let up = simd_normalize(cos(r) * up0 + sin(r) * right0)
    let right = simd_normalize(simd_cross(forward, up))
    let fPx = Float(width) * pose.focalMM / 36
    let focus = stage3dCardPoint(uv: pose.focusUV, cardSizeMM: cardSizeMM)
    let s = simd_dot(focus - eye, forward)
    let f = fNumber ?? pose.fNumber
    return Stage3DCamera(eye: eye, right: right, up: up, forward: forward, fPx: fPx,
                         focusDistance: s, aperture: pose.focalMM / f, pose: pose)
}

/// A uv on the card projected through the pinhole to pixel coordinates (origin
/// top-left, a pixel's centre at +0.5); nil behind the camera.
func stage3dProject(_ camera: Stage3DCamera, uv: SIMD2<Float>, cardSizeMM: SIMD2<Float>,
                    width: Int, height: Int) -> SIMD2<Float>? {
    let rel = stage3dCardPoint(uv: uv, cardSizeMM: cardSizeMM) - camera.eye
    let z = simd_dot(rel, camera.forward)
    guard z > 1e-3 else { return nil }
    let x = simd_dot(rel, camera.right) / z * camera.fPx + Float(width) / 2
    let y = Float(height) / 2 - simd_dot(rel, camera.up) / z * camera.fPx
    return SIMD2(x, y)
}

/// Lens point i of n on the unit disc: a golden-angle spiral.
func stage3dLensPoint(_ i: Int, of n: Int) -> SIMD2<Float> {
    let golden = Double.pi * (3 - 5.0.squareRoot())
    let r = ((Double(i) + 0.5) / Double(n)).squareRoot()
    let theta = Double(i) * golden
    return SIMD2(Float(r * cos(theta)), Float(r * sin(theta)))
}

/// The radical inverse of i in `base` (Halton).
func stage3dHalton(_ index: Int, base: Int) -> Float {
    var f = 1.0, result = 0.0, i = index
    while i > 0 {
        f /= Double(base)
        result += f * Double(i % base)
        i /= base
    }
    return Float(result)
}
