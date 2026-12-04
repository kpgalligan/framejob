import AppKit

// The document's canvas, `CanvasSnapshot`: a pure move out of
// `ProjectSnapshot.swift` (road map stage-3d ST1, toll T3).

// MARK: - Canvas

/// The document's fixed canvas (spec §5.2 `canvas`).
struct CanvasSnapshot: Codable, Equatable {
    let width: Int
    let height: Int
    let fps: Fps
    let background: RGBA
    /// Fit a dropped clip that exceeds the canvas (§6 `add_clip`).
    let fitNewClips: Bool
    /// Timecode shows `HH:MM:SS:FF` when true, `HH:MM:SS.mmm` when false.
    let timecodeFrames: Bool
    /// The dynamic range (format 23, `CanvasOutput.swift`); `.sdr` when absent.
    let output: CanvasOutput
    /// The blending (format 24, `CanvasOutput.swift`); `.encoded` when absent.
    let blending: CanvasBlending

    init(
        width: Int = 1920, height: Int = 1080, fps: Fps = .thirty,
        background: RGBA = [0, 0, 0, 1], fitNewClips: Bool = true,
        timecodeFrames: Bool = true, output: CanvasOutput = .sdr,
        blending: CanvasBlending = .encoded
    ) {
        self.width = width
        self.height = height
        self.fps = fps
        self.background = background
        self.fitNewClips = fitNewClips
        self.timecodeFrames = timecodeFrames
        self.output = output
        self.blending = blending
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        width = c.lenient(.width, 1920)
        height = c.lenient(.height, 1080)
        fps = c.lenient(.fps, Fps.thirty)
        background = c.lenient(.background, [0, 0, 0, 1])
        fitNewClips = c.lenient(.fitNewClips, true)
        timecodeFrames = c.lenient(.timecodeFrames, true)
        output = c.lenient(.output, .sdr)
        blending = c.lenient(.blending, .encoded)
    }

    var size: CGSize { CGSize(width: width, height: height) }
    /// The canvas centre, the origin of every clip's `(x, y)` (§5.3).
    var center: CGPoint { CGPoint(x: Double(width) / 2, y: Double(height) / 2) }
    var aspect: Double { height == 0 ? 1 : Double(width) / Double(height) }
}
