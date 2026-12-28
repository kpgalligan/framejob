import AVFoundation
import Metal

// Remove Background drawn from the cached masks (road map creator-jobs CO2a2, spec §11
// CO-24…CO-28): the layer's uniform block's cutout group and the mask bound at `texture(4)`,
// which step 7b multiplies into the layer's alpha, a video's refined first (CO-44). Never waits: a frame whose mask is not
// cached draws the layer uncut (CO-6), and CO2b's waits are elsewhere. Names no `rc_*`
// (CJ-8 (l)): the plan and the snapshot come through `ReelProject`.

extension MetalRenderer {
    /// Every cut-out video this frame draws, its mask looked up once and refined against its
    /// picture (spec §11 CO-44), on the frame's own `buffer`: after step 0, whose converted
    /// textures it reads, and before the mattes and the destination pass, whose layers read
    /// `cutoutGuide.masks`. A track with no frame has nothing to cut.
    func encodeCutouts(
        layers: [RecipeLayer], request: AVAsynchronousVideoCompositionRequest,
        instruction: RecipeInstruction?, buffer: MTLCommandBuffer, live: inout [CVMetalTexture],
        output: CanvasOutput
    ) {
        var seen = Set<CutoutGuide.Key>()
        for layer in layers {
            guard let key = Self.cutoutKey(layer), seen.insert(key).inserted,
                let mask = mediaMask(key, request: request, instruction: instruction),
                case .textured(let picture, _, let premultiplied, let orientation) = source(
                    for: layer, request: request, instruction: instruction, live: &live,
                    output: output)
            else { continue }
            var u = CutoutGuideUniforms()
            u.quarterTurns = Float(orientation & 3)
            u.mirrored = orientation & 4 != 0 ? 1 : 0
            u.premultiplied = premultiplied ? 1 : 0
            if output == .hlg {
                u.hlgOutput = 1
                u.keyReading =
                    keyReading(for: layer, request: request, instruction: instruction).uniform
            }
            cutoutGuide.record(
                mask, for: key, picture: picture, uniforms: u, sampler: sampler, buffer: buffer)
        }
    }

    /// What `encodeCutouts` keys a layer's mask by; nil for a layer it has none for — no cutout,
    /// `background` keep, a picture's mask, or a source other than a composition track.
    private static func cutoutKey(_ layer: RecipeLayer) -> CutoutGuide.Key? {
        guard let cutout = layer.cutout, cutout.background == .remove,
            cutout.mask.kind == .media, case .track(let track) = layer.source
        else { return nil }
        return CutoutGuide.Key(track: track, media: cutout.mask.media)
    }

    /// Fills `uniforms`' cutout group for `layer` and answers the texture for `texture(4)`: what
    /// `encodeCutouts` made for it this frame, or `placeholder` with `cutoutEnabled` 0 where it
    /// found no mask. The caller never asks on a slate. A picture's layer draws through
    /// `imageCutoutMask`.
    func cutoutMask(
        for layer: RecipeLayer, instruction: RecipeInstruction?, uniforms: inout LayerUniforms
    ) -> MTLTexture {
        if layer.cutout?.mask.kind == .image {
            return imageCutoutMask(for: layer, instruction: instruction, uniforms: &uniforms)
        }
        guard let cutout = layer.cutout, let key = Self.cutoutKey(layer),
            let mask = cutoutGuide.masks[key]
        else { return placeholder }
        uniforms.cutoutEnabled = 1
        uniforms.cutoutEdge = Float(min(max(cutout.edge, -1), 1))
        uniforms.cutoutFeather = Float(min(max(cutout.feather, 0), 1))
        uniforms.cutoutGuided = mask.guided ? 1 : 0
        return mask.texture
    }

    /// The mask of the analysed frame CO-24's lookup finds for a track's media at the request's
    /// time; nil on any miss — no project or plan segment under the time, a segment of another
    /// media, no cache folder or URL, a pack that does not answer (CO-25), a window that found no
    /// subject (CO-26), a frame outside the coverage, or a mask that will not upload.
    private func mediaMask(
        _ key: CutoutGuide.Key, request: AVAsynchronousVideoCompositionRequest,
        instruction: RecipeInstruction?
    ) -> MTLTexture? {
        guard let instruction,
            let project = RecipeSource.shared.project(for: instruction.recipeKey)
        else { return nil }
        let t = CompositionBuilder.ticks(request.compositionTime)
        let plan = cutoutMasks.plan(for: instruction.recipeKey, project: project)
        guard let segment = plan.covering(track: key.track, at: t),
            segment.media == key.media, let media = project.snapshot.media(key.media),
            let cacheDir = ReverseSource.shared.resolution(for: instruction.recipeKey).cache
        else { return nil }
        let urls = RecipeSource.shared.lookURLs(for: instruction)
        guard let url = urls[media.id],
            let pack = cutoutMasks.pack(media: media, url: url, cacheDir: cacheDir, urls: urls),
            let window = plan.window(clip: segment.clip, media: media.id),
            cutoutMasks.found(pack, clip: segment.clip, window: window),
            let slot = CutoutLookup.slot(
                pack: pack.pack, ends: pack.ends, coverage: pack.coverage, grid: pack.grid,
                sourceTick: CutoutLookup.sourceTick(segment, at: t),
                pivot: plan.pivots[segment.clip])
        else { return nil }
        return cutoutMasks.texture(pack, slot: slot)
    }

    /// A picture's cutout (road map creator-jobs CO10b, spec §11 CO-107): the one mask of its
    /// image, of the kind its subject asks (`masks` for a person, `foreground`), at source tick
    /// 0 with no pivot, bound as the media branch binds it; `placeholder` with `cutoutEnabled` 0
    /// on any miss — `background` keep, a source other than the mask's own picture, no project,
    /// cache folder or URL, a pack that does not answer, no subject found, or a mask that will
    /// not upload. The mask is in display orientation, as the decode `LayerRenderers.image`
    /// draws is, so the shader is the media branch's.
    private func imageCutoutMask(
        for layer: RecipeLayer, instruction: RecipeInstruction?, uniforms: inout LayerUniforms
    ) -> MTLTexture {
        guard let cutout = layer.cutout, cutout.background == .remove,
            cutout.mask.kind == .image, case .image(let id) = layer.source,
            id == cutout.mask.media, let instruction,
            let project = RecipeSource.shared.project(for: instruction.recipeKey),
            let media = project.snapshot.media(id),
            let cacheDir = ReverseSource.shared.resolution(for: instruction.recipeKey).cache
        else { return placeholder }
        let urls = RecipeSource.shared.lookURLs(for: instruction)
        let kind: AnalysisKind = cutout.mask.subject == .foreground ? .foreground : .masks
        guard let url = urls[media.id],
            let pack = cutoutMasks.pack(
                kind: kind, media: media, url: url, cacheDir: cacheDir, urls: urls),
            cutoutMasks.found(pack, clip: layer.clip, window: 0...1),
            let slot = CutoutLookup.slot(
                pack: pack.pack, ends: pack.ends, coverage: pack.coverage, grid: pack.grid,
                sourceTick: 0, pivot: nil),
            let texture = cutoutMasks.texture(pack, slot: slot)
        else { return placeholder }
        uniforms.cutoutEnabled = 1
        uniforms.cutoutEdge = Float(min(max(cutout.edge, -1), 1))
        uniforms.cutoutFeather = Float(min(max(cutout.feather, 0), 1))
        return texture
    }
}
