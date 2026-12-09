import AVFoundation
import AppKit

/// One player layer's hold picture (#654): the outgoing item's last composed frame, kept on
/// the canvas across a structural rebuild's item swap until the new item displays a frame.
///
/// A structural edit swaps the player's item (`Playback.finishRebuild`), and the
/// `AVPlayerLayer` holds no frame from the swap until the new item's first composed one —
/// measured 13–40 ms on a paused Insert ▸ Graphic…, longer than a 60 Hz frame, because
/// AVFoundation makes a new `Compositor` per item and its caches start empty. The canvas
/// background showed through as a black flash. The hold is a plain `CALayer` beside the
/// player layer, above it, showing the frame's IOSurface (a `cacheDisplay` paints it, so a
/// capture taken while a hold is up shows the held picture in the well). It begins just before
/// the swap and is released once the new item is seen: playing, at the first completed seek
/// on the new item; paused, at the first poll after that seek where the layer displays a
/// frame that is not the held one, and never later than `limit` after that seek.
///
/// Main thread only, as `Playback` is; the poll and the limit are run-loop `Timer`s.
final class PreviewHold {
    /// The hold layer's `name`; `insert_flash_probe.py` finds it by this.
    static let layerName = "FrameJobPreviewHold"
    /// The longest a hold outlives its landing.
    static let limit: TimeInterval = 0.5
    static let pollInterval: TimeInterval = 1.0 / 120

    private weak var layer: AVPlayerLayer?
    private let hold = CALayer()
    /// The frame on show, retained so its IOSurface stays alive and its id unique.
    private var held: CVPixelBuffer?
    private var heldSurface: IOSurfaceID = 0
    /// True from this hold's first landing until the next `begin`.
    private var hasLanded = false
    private var pollTimer: Timer?
    private var limitTimer: Timer?

    init(layer: AVPlayerLayer) {
        self.layer = layer
        hold.name = Self.layerName
        hold.contentsGravity = .resizeAspect
        hold.zPosition = 1
        hold.isHidden = true
    }

    deinit {
        pollTimer?.invalidate()
        limitTimer?.invalidate()
        hold.removeFromSuperlayer()
    }

    var isHolding: Bool { held != nil }

    /// Puts `frame` up over the player layer and flushes it to the screen. A frame with no
    /// IOSurface, or a layer no longer on a superlayer, changes nothing: a hold already up
    /// stays.
    @discardableResult func begin(_ frame: CVPixelBuffer?) -> Bool {
        guard let frame = frame,
            let surface = CVPixelBufferGetIOSurface(frame)?.takeUnretainedValue(),
            let layer = layer, let superlayer = layer.superlayer
        else { return isHolding }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        if hold.superlayer !== superlayer {
            superlayer.addSublayer(hold)
        }
        hold.frame = layer.frame
        hold.contents = surface
        hold.isHidden = false
        CATransaction.commit()
        CATransaction.flush()
        held = frame
        heldSurface = IOSurfaceGetID(surface)
        stopTimers()
        hasLanded = false
        return true
    }

    /// The first completed seek on the new item; heard once per hold, so a scrub's later
    /// seeks never restart `limit`.
    func landed(playing: Bool) {
        guard isHolding, !hasLanded else { return }
        hasLanded = true
        if playing {
            end()
            return
        }
        poll()
        guard isHolding else { return }
        pollTimer = Self.schedule(Self.pollInterval, repeats: true) { [weak self] in
            self?.poll()
        }
        limitTimer = Self.schedule(Self.limit, repeats: false) { [weak self] in
            self?.end()
        }
    }

    func end() {
        stopTimers()
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        hold.isHidden = true
        hold.contents = nil
        CATransaction.commit()
        held = nil
        heldSurface = 0
    }

    /// Ends the hold once the player layer displays a frame that is not the held one.
    private func poll() {
        guard let shown = layer?.displayedPixelBuffer(),
            CVPixelBufferGetIOSurface(shown).map({ IOSurfaceGetID($0.takeUnretainedValue()) })
                != heldSurface
        else { return }
        end()
    }

    private func stopTimers() {
        pollTimer?.invalidate()
        pollTimer = nil
        limitTimer?.invalidate()
        limitTimer = nil
    }

    private static func schedule(
        _ interval: TimeInterval, repeats: Bool, _ fire: @escaping () -> Void
    ) -> Timer {
        let timer = Timer(timeInterval: interval, repeats: repeats) { _ in fire() }
        RunLoop.main.add(timer, forMode: .common)
        return timer
    }
}

/// `Playback`'s three doors to its holds (`holds`: `playerLayer`'s, then each
/// `makePreviewLayer()` layer's).
extension Playback {
    /// Just before `finishRebuild` swaps the item: every hold takes the outgoing compositor's
    /// last frame. Reads `built`, so it runs while `built` is still the outgoing composition.
    /// Not for an HLG composition (a plain `CALayer` is not known to show an HLG surface as
    /// the player layer does), and not paused at or past the end, where the end tick displays
    /// black whatever was composed last (`refreshPausedFrame`'s test).
    func beginHolds() {
        if built?.output == .hlg { return }
        let end = built.map { CompositionBuilder.ticks($0.composition.duration) } ?? 0
        if rate == 0, currentTime >= end { return }
        let frame = (currentItem?.customVideoCompositor as? Compositor)?.lastComposedFrame
        holds.forEach { $0.begin(frame) }
    }

    /// A completed seek: the first on the new item lands every hold, and each later one is a
    /// no-op. Reads `rate` only.
    func holdsLanded() {
        holds.forEach { $0.landed(playing: rate != 0) }
    }

    /// The item dropped with no new one coming: every hold ends now.
    func endHolds() {
        holds.forEach { $0.end() }
    }
}
