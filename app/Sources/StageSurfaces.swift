import Metal

/// Film in 3D's offscreen surfaces (road map "stage-3d" ST2, ST4, spec §11 ST-8, ST-10, ST-11):
/// a pool keyed by size, pixel format and whether a texture is mipmapped, because a level's surface is its
/// container's size at the destination's scale (doubled below framing 0.75), not the
/// destination's, and `MattePool`'s targets have neither mips nor `.shaderWrite`. Every
/// texture is premultiplied, in the working format (`rgba16Float`, spec §11 PR-1) unless a
/// depth-of-field pass asks for its own (`rgba32Float` for the accumulation, `r16Float` for the
/// tiles), usable as a render target, read and written by a shader. Within a frame a texture is taken and given
/// back; a texture no frame has taken for `MattePool.keepFrames` frames is released when a
/// frame begins. One renderer serves one serial render queue and waits for each frame's GPU
/// work, so every texture is free again by the next frame.
final class StageSurfaces {
    private struct Entry {
        let texture: MTLTexture
        let mipmapped: Bool
        let format: MTLPixelFormat
        var taken: Bool
        /// The frame that last took it.
        var used: Int
    }

    private let device: MTLDevice
    private var entries: [Entry] = []
    private var frame = 0

    init(device: MTLDevice) {
        self.device = device
    }

    @available(*, unavailable) required init?(coder: NSCoder) {
        fatalError("StageSurfaces does not support NSCoder")
    }

    /// Starts a frame: every texture is free, and one untaken for `MattePool.keepFrames`
    /// frames is released.
    func beginFrame() {
        frame += 1
        entries.removeAll { frame - $0.used > MattePool.keepFrames }
        for index in entries.indices { entries[index].taken = false }
    }

    /// A free texture `width` × `height` in `format`, with a full mip chain when `mipmapped`;
    /// made when none is free. Nil only when Metal cannot make one.
    func take(
        width: Int, height: Int, mipmapped: Bool,
        format: MTLPixelFormat = MetalRenderer.workingFormat
    ) -> MTLTexture? {
        let width = max(1, width)
        let height = max(1, height)
        if let index = entries.firstIndex(where: {
            !$0.taken && $0.mipmapped == mipmapped && $0.format == format
                && $0.texture.width == width && $0.texture.height == height
        }) {
            entries[index].taken = true
            entries[index].used = frame
            return entries[index].texture
        }
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: format, width: width, height: height,
            mipmapped: mipmapped)
        descriptor.usage = [.renderTarget, .shaderRead, .shaderWrite]
        descriptor.storageMode = .private
        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }
        entries.append(
            Entry(texture: texture, mipmapped: mipmapped, format: format, taken: true, used: frame))
        return texture
    }

    /// Gives `texture` back to this frame's free textures; one the pool did not make is
    /// ignored.
    func give(_ texture: MTLTexture) {
        guard let index = entries.firstIndex(where: { $0.texture === texture }) else { return }
        entries[index].taken = false
    }
}
