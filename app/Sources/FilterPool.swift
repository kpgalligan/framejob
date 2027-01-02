import Foundation
import Metal

/// The written filters' textures (spec §11 WF-28 (g)): keyed by size and format, given back as soon
/// as the next step has read them, so a list of one-pass filters borrows three at most. Past a frame's end it
/// keeps, for each key, the most that frame held at once and nothing else (WF-27 (e)): a picture
/// whose size moves every frame would otherwise hold thirty frames' sizes, as `HidePool` may.
/// `render` waits for its command buffer, so a texture is never reused while the GPU still reads it.
final class FilterPool {
    private struct Key: Hashable {
        let width: Int
        let height: Int
        let format: MTLPixelFormat

        init(_ width: Int, _ height: Int, _ format: MTLPixelFormat) {
            self.width = width
            self.height = height
            self.format = format
        }

        init(_ texture: MTLTexture) {
            self.init(texture.width, texture.height, texture.pixelFormat)
        }
    }

    /// `-RCDevFilterFault YES`: no texture can be made, so a proof can see the app's frame fail
    /// (WF-28 (g)).
    static let devFault: Bool = {
        #if FRAMEJOB_DEV_TOOLS
        return UserDefaults.standard.bool(forKey: "RCDevFilterFault")
        #else
        return false
        #endif
    }()

    private let device: MTLDevice
    private let fault: Bool
    private var free: [Key: [MTLTexture]] = [:]
    /// What the running stage has taken and not given back; after it, its result alone.
    private var taken: [MTLTexture] = []
    /// The most of each key this frame has held at once.
    private var most: [Key: Int] = [:]
    /// The frame's share of the full size (WF-28 (e)): above 0, and at most 1.
    private(set) var quality = 1.0
    /// Textures made so far.
    private(set) var made = 0

    /// `fault`: no texture can be made, so a proof can see the frame fail.
    init(device: MTLDevice, fault: Bool = false) {
        self.device = device
        self.fault = fault
    }

    /// Every texture the pool has, in use or not.
    var held: [(width: Int, height: Int, format: MTLPixelFormat)] {
        (free.values.flatMap { $0 } + taken).map { ($0.width, $0.height, $0.pixelFormat) }
    }

    func beginFrame(quality: Double) {
        self.quality = quality > 0 ? min(quality, 1) : 1
        most = [:]
    }

    func endFrame() {
        giveAll()
        for (key, textures) in free {
            let keep = most[key] ?? 0
            free[key] = keep == 0 ? nil : Array(textures.prefix(keep))
        }
    }

    /// Gives back the last stage's result: the layer it belongs to has been drawn.
    func beginStage() {
        giveAll()
    }

    /// nil when Metal cannot make one.
    func take(_ width: Int, _ height: Int, _ format: MTLPixelFormat) -> MTLTexture? {
        let key = Key(width, height, format)
        guard let texture = free[key]?.popLast() ?? make(key) else { return nil }
        taken.append(texture)
        most[key] = max(most[key] ?? 0, taken.filter { Key($0) == key }.count)
        return texture
    }

    func give(_ texture: MTLTexture) {
        guard let index = taken.firstIndex(where: { $0 === texture }) else { return }
        taken.remove(at: index)
        free[Key(texture), default: []].append(texture)
    }

    /// Gives back every other texture taken since `beginStage`.
    func endStage(keeping result: MTLTexture) {
        for texture in taken where texture !== result { give(texture) }
    }

    private func giveAll() {
        for texture in taken { give(texture) }
    }

    private func make(_ key: Key) -> MTLTexture? {
        guard !fault else { return nil }
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: key.format, width: key.width, height: key.height, mipmapped: false)
        descriptor.usage = [.renderTarget, .shaderRead]
        descriptor.storageMode = .private
        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }
        texture.label = "Frame Job filter"
        made += 1
        return texture
    }
}
