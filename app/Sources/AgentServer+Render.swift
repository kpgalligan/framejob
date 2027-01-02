import AppKit
import UniformTypeIdentifiers

/// The agent's two output tools: `render_frame`, the verification hook the
/// whole project's end-to-end checking depends on, here, and `export`, which
/// writes a file through the same `Exporter` the sheet uses, in
/// `AgentServer+Export.swift`.
///
/// Both run on the SERVER thread (`AgentServer.offMainTools`): each blocks on
/// decode or encode for as long as the work takes, and freezing the UI —
/// which is also the run loop AVFoundation delivers progress on — for the
/// whole of it is not acceptable. They hop to main through `onMain` for every
/// document touch.
extension AgentServer {

    // MARK: - Rendering

    /// `render_frame`'s `selection`: absent, or an id (a whole number in the
    /// id range), refused by name otherwise.
    private func selectionArg(_ a: [String: Any]) throws -> UInt32? {
        guard let value = try intArg(a, "selection") else { return nil }
        guard value >= 0, value <= Int(UInt32.max) else {
            throw ToolError(message: "selection is not a clip id: \(value)")
        }
        return UInt32(value)
    }

    /// `render_frame`'s `vectorscope_zoom`: absent is 1; 1, 2 or 4, and only
    /// beside `vectorscope: true` (`measured`); refused by name otherwise.
    private func vectorscopeZoomArg(_ a: [String: Any], measured: Bool) throws -> Int {
        guard let zoom = try intArg(a, "vectorscope_zoom") else { return 1 }
        guard VectorscopeTrace.zooms.contains(zoom) else {
            throw ToolError(message: "vectorscope_zoom must be 1, 2 or 4 (got \(zoom)).")
        }
        guard measured else {
            throw ToolError(message: "vectorscope_zoom needs vectorscope: true.")
        }
        return zoom
    }

    /// `render_frame` — the offline twin of the preview: an
    /// `AVAssetImageGenerator` over the SAME `AVComposition` +
    /// `AVVideoComposition` an export writes, so what comes back is what the
    /// file would contain at `t` rather than a second opinion about it
    /// (`Exporter.renderFrame`, spec §7.9). It is the PREVIEW it twins and
    /// not the export, which decides what it renders while a nest is open —
    /// see the body.
    ///
    /// The frame comes back BOTH ways: base64 in an MCP image block, so a
    /// model can look at it, and as a file on disk whose path the result
    /// names, so a test can diff it or a human can open it. The block is a
    /// COPY (`FrameBlock`, spec §11 PR-22): an 8-bit PNG of a deep frame and of
    /// a HEIC, unless `full_depth_image` asks for the file's own bytes, with one
    /// sentence before the last saying so; it is the file's size and never
    /// scaled, whatever its size in bytes (PR-25); the file is what it always
    /// was.
    ///
    /// **The write is `FrameWriter`'s, and that is the point of it** (road map
    /// 2's phase 7a). This handler used to hold its own
    /// `CGImageDestination` — which made File ▸ Save Frame… and this tool two
    /// encoders that happened to agree — and now both call one `writeFrame`
    /// (it labels the frame BT.709, spec §11 PR-11). That
    /// is what makes "Save Frame's PNG is byte-identical to `render_frame`'s"
    /// a fact about the code rather than a claim, and it is the only way the
    /// line can ever be checked: a save panel cannot be driven over MCP or
    /// offscreen, so no proof script can press the menu item.
    ///
    /// **The last sentence of the text block is load-bearing.** A call that
    /// names neither `path` nor `format` still writes a PNG into the
    /// temporary directory and still ends "Written to <path>." byte for byte
    /// as it did before this phase: five proof scripts (phases 1, 2, 3, 4 and
    /// 6) read the path back out of it with `Written to (\S+\.png)\.` and
    /// every PNG comparison this project makes hangs off that one regular
    /// expression. Anything new to say goes BEFORE it.
    ///
    /// **`burn_in_timecode` is a recipe option and never an export override**
    /// (`RecipeOptions`): it changes the picture, so it travels with the
    /// description of the picture. It is here for parity with `export`, and
    /// because a burn-in lives only in rendered pixels — this is the one tool
    /// that can photograph one, so it is the instrument every claim about
    /// phase 7c's layer is made through.
    ///
    /// **`ungraded` and the four scope booleans are View ▸ Show Ungraded's
    /// and View ▸ Scopes' mirror** (spec §11 GR-4, GR-5, GR-10): the switch,
    /// the panel and its slot picks are view state and never reach this tool,
    /// so it is asked here. `ungraded` is a recipe option like
    /// `burn_in_timecode`; `waveform`, `parade`, `vectorscope` and `histogram`
    /// measure the frame just written through the panel's own analyser, once
    /// for all of them, and write each beside the image as
    /// `<path>.<scope>.json` with a sentence each, in that order
    /// (`writeScopes`, in `AgentServer+Scopes.swift`). `vectorscope_zoom`
    /// (1, 2 or 4, spec §11 GR-31) is a slot's zoom cells' mirror: the
    /// vectorscope counted at that zoom. Anything else is refused by name,
    /// and so is the zoom without `vectorscope: true`, both before the render.
    ///
    /// **`sdr_version` is View ▸ Show SDR Version's mirror** (spec §11 HD-7,
    /// HD-14): an HLG project's SDR version, a recipe option like `ungraded`;
    /// a JPEG of an HLG project is drawn so too, and an SDR project's frame is
    /// unchanged by it.
    ///
    /// **`selection` is View ▸ Show Selection's mirror** (spec §11 GR-13): an
    /// adjustment clip's id, a recipe option like `ungraded` — the clip's
    /// qualifier drawn as grey, every layer in front of it left out, black
    /// where the clip is not on the frame. An id naming no adjustment clip of
    /// the edited project is refused, naming `selection`.
    ///
    /// **A cut-out clip waits for its masks** (spec §11 CO-22 (f)): up to
    /// `Exporter.frameCutoutWait` (30 s), then drawn uncut and named, one
    /// sentence per clip just before the last.
    ///
    /// **A graphic that warned or failed is named** (G-8, G3c): one sentence
    /// per report the frame's pin held, before the last. The set is the
    /// DOCUMENT's (`recipeKey`), not the scoped handle's: a nest draws the
    /// package's modules too.
    func renderFrame(_ a: [String: Any]) throws -> String {
        let selection = try selectionArg(a)
        let context = try onMain {
            () throws -> (ReelProject, [UInt32: URL], Ticks, CGSize, GraphicSet?) in
            let document = try self.target(a)
            let t = try self.optionalTimeArg(a, "t", document) ?? document.playhead
            if let selection, !(document.editedProject.snapshot.clip(selection)
                .map(InspectorTab.isAdjustment) ?? false)
            {
                throw ToolError(
                    message: "selection must name an adjustment clip of this project; clip "
                        + "\(selection) is not one.")
            }
            // `editedProject`, not `project` — road map 2's phase 9. With a
            // nest open (`set_scope`) this renders THAT nest at its own
            // frozen canvas, from its own zero, with the outer transform not
            // applied: the same picture the preview panel is showing, which
            // is what makes a scoped edit checkable at all. It is the one
            // place in this file that side of the split is taken; `export`
            // below stays the DOCUMENT's, because an export writes the whole
            // timeline whatever the timeline happens to be showing. With no
            // nest open the two are the same handle and every earlier
            // phase's frame comparison is unaffected.
            //
            // The reversed copies are pinned with it: the wait for masks below
            // can outlast an edit, which publishes another handle (#734 (f)).
            ReverseSource.shared.pin(
                ReverseSource.shared.resolution(for: document.recipeKey), for: document.editedProject)
            return (
                document.editedProject, document.mediaURLs(), max(0, t),
                document.editedProject.snapshot.canvas.size,
                GraphicRegistry.shared.snapshot(for: document.recipeKey)
            )
        }
        let (project, urls, time, canvasSize, graphics) = context
        defer { ReverseSource.shared.unpin(project) }
        var maxWidth: Int?
        if let requested = try intArg(a, "max_width") {
            guard requested >= 16, requested <= 8192 else {
                throw ToolError(message: "max_width must be 16…8192 px (got \(requested)).")
            }
            maxWidth = requested
        }
        let burnIn = try boolArg(a, "burn_in_timecode") ?? false
        let ungraded = try boolArg(a, "ungraded") ?? false
        let sdrVersion = try boolArg(a, "sdr_version") ?? false
        var scopes: [ScopeKind] = []
        for kind in ScopeKind.allCases where try boolArg(a, kind.rawValue) ?? false {
            scopes.append(kind)
        }
        let vectorscopeZoom = try vectorscopeZoomArg(a, measured: scopes.contains(.vectorscope))
        let fullDepth = try boolArg(a, "full_depth_image") ?? false
        // Resolved BEFORE the render, so a mistyped folder is answered in a
        // millisecond rather than after a decode: `exportProject` orders its
        // own two the same way.
        let (url, format) = try frameDestination(a, at: time)
        // View ▸ Show SDR Version's mirror, and a JPEG of an HLG project, draw
        // its SDR version (spec §11 HD-14 (e), (g)); an SDR project's frame is
        // its own SDR version, the recipe unchanged.
        let output = project.snapshot.canvas.output
        let options = RecipeOptions(
            burnInTimecode: burnIn, ungraded: ungraded, selection: selection,
            dynamicRange: sdrVersion ? .sdr : nil
        ).forFrame(format, output: output)
        // Off the main thread by construction — `Exporter.renderFrame` opens
        // asset tracks and decodes, and says so. A PNG or HEIC keeps depth, so
        // `Exporter` reads a frame showing a graphic, a shape with a gradient, a
        // deep still or a deep VP9 track through the reader (spec §11 PR-20,
        // PR-21, PR-9, PR-12); Save Frame passes the same.
        let rendered = Exporter.renderFrameReported(
            project: project, urls: urls, at: time, maxWidth: maxWidth, options: options,
            graphics: graphics, keepsDepth: format.carriesDepth,
            cutoutWait: Exporter.frameCutoutWait, retriesFilters: true)
        // Spec §11 #685: a read with no picture for `FrameSeek.limit` seconds was stopped.
        if rendered.timedOut {
            throw ToolError(
                message: "The frame at \(time) ticks was not read: no picture arrived in "
                    + "\(Int(FrameSeek.limit)) seconds, so the read was stopped. Nothing was "
                    + "written.")
        }
        guard let image = rendered.image else {
            throw ToolError(
                message: "No frame at \(time). Either the time is past the end of the timeline, "
                    + "the media is missing, or the timeline is empty.")
        }
        do {
            try FrameWriter.writeFrame(image, as: format, to: url)
        } catch {
            // `FrameWriter.WriteError` names the path and the format in every
            // case it has, so the message passes through as it was written.
            throw ToolError(message: error.localizedDescription)
        }
        guard let data = try? Data(contentsOf: url) else {
            throw ToolError(message: "Wrote \(url.path) but could not read it back.")
        }
        var text =
            "Frame at \(time) ticks of a \(Int(canvasSize.width))×\(Int(canvasSize.height)) px "
            + "canvas, rendered at \(image.width)×\(image.height) px"
        if options.burnInTimecode {
            text += ", with the project timecode burnt in"
        }
        if options.ungraded {
            text += ", with every grade removed"
        }
        if let selection {
            text += ", drawn as clip \(selection)'s qualifier selection (white fully graded, "
                + "black untouched)"
        }
        if output == .hlg, options.dynamicRange == .sdr {
            text += ", as the project's SDR version"
        }
        text += "."
        // Said where the caller can see it rather than only in the schema: a
        // frame off a transparent canvas (phase 7b) has just lost its alpha,
        // and a note that arrives with the file is the one that is read.
        if !format.carriesAlpha {
            text += " " + FrameWriter.flattenNote
        }
        for report in rendered.graphics {
            text += " " + Self.graphicSentence(report)
        }
        // A cursor file the frame could not draw (spec §11 CU-37 (c)).
        for sentence in Exporter.cursorSentences(rendered.cursorWarnings) {
            text += " " + sentence
        }
        if !scopes.isEmpty {
            // The scopes read the frame drawn (spec §11 HD-15 (a), (b)): an HLG
            // project's own picture as HLG, its SDR version (and a JPEG) as SDR.
            let signal = ScopeSignal(output: output, dynamicRange: options.dynamicRange)
            text += " " + (try Self.writeScopes(
                scopes, vectorscopeZoom: vectorscopeZoom, signal: signal, of: image, beside: url))
        }
        // A cut-out clip whose masks were not ready within the wait (spec §11 CO-22 (f)); a
        // picture cut by its foreground names its foreground masks (CO-106).
        let foreground = Set(
            (project.snapshot.clips + project.snapshot.nests.flatMap(\.clips))
                .filter { CutoutWants.kind(of: $0) == .foreground }.map(\.id))
        for sentence in Exporter.cutoutSentences(rendered.uncut, foreground: foreground) {
            text += " " + sentence
        }
        // A reversed clip whose copy is not made (spec §11 #734).
        for sentence in Exporter.reverseSentences(rendered.slated) {
            text += " " + sentence
        }
        // A written filter the frame was drawn without (spec §11 WF-30 (d)).
        for sentence in WrittenFilterTrouble.frameSentences(rendered.undrawnFilters) {
            text += " " + sentence
        }
        // What the model sees (spec §11 PR-22): the file's bytes, or an 8-bit PNG copy of a deep
        // frame or a HEIC, which says so here; at the file's size and never scaled (PR-25).
        let block = FrameBlock.block(of: image, format: format, file: data, fullDepth: fullDepth)
        if let note = block.note {
            text += " " + note
        }
        text += " Written to \(url.path)."
        return try callResult(
            content: [
                [
                    "type": "image", "data": block.data.base64EncodedString(),
                    "mimeType": block.mimeType,
                ],
                ["type": "text", "text": text],
            ], isError: false)
    }

    /// One graphic's report as `render_frame` says it: failed at a frame,
    /// did not compile, or warned — each diagnostic with its location.
    static func graphicSentence(_ report: GraphicReport) -> String {
        let said = report.diagnostics.map { $0.located }.joined(separator: "; ")
        guard let frame = report.frame else {
            return "Graphic \"\(report.name)\" does not compile: \(said)."
        }
        let verb = report.failed ? "failed" : "warned"
        return "Graphic \"\(report.name)\" \(verb) at frame \(frame): \(said)."
    }

    /// Where `render_frame` writes and in what container — its `path` and
    /// `format` arguments resolved together, because neither can be read
    /// without the other.
    ///
    /// **No `path` is the case every proof script takes**, and it is exactly
    /// what it was: a file in the temporary directory named for the tick it
    /// holds, ending in the format's own extension — `.png` unless a caller
    /// asked for something else.
    ///
    /// With a `path`, the format is `FrameWriter`'s answer and not a second
    /// opinion: an explicit `format` wins, else the path's own extension, else
    /// PNG — `export_captions`' rule, one file over. The path then goes
    /// through `destinationURL`, so a wrong extension is REPLACED rather than
    /// appended to: `{path: "shot.jpg", format: "png"}` writes `shot.png`, not
    /// the doubled `shot.jpg.png`, which is why the five image containers
    /// joined `replaceableExtensions` in this phase.
    ///
    /// The folder must already exist and is refused BY NAME when it does not,
    /// which is `export`'s posture at the same point: a tool that created
    /// directories would answer a mistyped path by scattering empty ones.
    private func frameDestination(
        _ a: [String: Any], at time: Ticks
    ) throws -> (url: URL, format: FrameWriter.Format) {
        let requested = try requestedFrameFormat(a)
        guard let given = try stringArg(a, "path") else {
            let format = requested ?? .png
            return (
                Self.temporaryOutput("framejob-frame-\(time)", extension: format.fileExtension),
                format
            )
        }
        let path = try Self.nonEmptyOutputPath(given)
        let (destination, format) = Self.namedFrameDestination(path, requested: requested)
        return (try Self.requireFolder(of: destination), format)
    }

    /// The `format` argument, refused BY NAME when it names no container —
    /// nil when it is absent, which is what lets `FrameWriter.format(for:)`
    /// fall back to the path. It is `export_captions`' `requestedFormat` with
    /// three rows instead of two.
    ///
    /// `jpg` is read as `jpeg` on purpose. `FrameWriter.Format`'s raw value is
    /// deliberately NOT its file extension — JPEG has two spellings and
    /// collapsing them would make one of them wrong — and `format(for:)`
    /// already reads both off a path, so refusing four letters here that are
    /// accepted in the argument beside it is an inconsistency a caller meets
    /// on its first try. The schema still advertises the three canonical
    /// names, which is what a caller reading the catalog will send.
    func requestedFrameFormat(_ a: [String: Any]) throws -> FrameWriter.Format? {
        guard let name = try stringArg(a, "format") else { return nil }
        let lowered = name.lowercased()
        guard let format = FrameWriter.Format(rawValue: lowered == "jpg" ? "jpeg" : lowered)
        else {
            let known = FrameWriter.Format.allCases.map { $0.rawValue }
            throw ToolError(
                message: "format must be one of " + known.joined(separator: ", ")
                    + " (got \"\(name)\").")
        }
        return format
    }
}
