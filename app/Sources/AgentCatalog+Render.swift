import Foundation

// MARK: - Catalog: rendering and export

/// The catalog's RENDERING rows: `render_frame`, the verification hook,
/// `export`, the movie, and since spec §11 #326 `export_status` and
/// `cancel_export`, which follow and stop the job `export` queued — four of
/// the thirteen `fileTools` publishes. The first two are the ones grading-2's
/// G2-1 went on to change (`render_frame`'s scope booleans, spec §11 GR-10).
///
/// A pure move out of `AgentCatalog+Files.swift`, which stood at 579 lines
/// against app/CLAUDE.md's ~600 cap with no seam named: grading-2's G2-0,
/// paid first and alone. `AgentCatalog+Captions.swift`'s header is the
/// model. The rows under the file's own `// MARK: Rendering and export` came here whole,
/// with its bodies untouched, and is SPLICED back in at the point it left —
/// after `export_captions`, before `record_screen` — so the catalog's order,
/// which `recording_probe.py` reads and `tools/list` publishes, is
/// byte-identical before and after the cut. The five hoisted locals only
/// these two rows read moved with them: `frameFormatNames` and
/// `frameFormatProperty`, `burnInProperty` (shared by the two),
/// `exportPresetProperty` and `exportSizeProperty`. `render_frame`'s `t`
/// row reads `ticks`, which the Projects and Markers groups read as well, so
/// it arrives as an argument, as it does in `fileTools`. Nothing arrived
/// widened, since `fileTools` and `renderTools` are members of the same
/// internal extension of `AgentServer`.
extension AgentServer {

    /// `render_frame`, `export`, `export_status` and `cancel_export`, in that
    /// order: the rows `fileTools` splices in after the Captions group and
    /// before Recording.
    func renderTools(ticks: String) -> [[String: Any]] {
        // `render_frame`'s three image containers, read off `FrameWriter`'s
        // own enum rather than restated, and hoisted for the type checker's
        // budget.
        let frameFormatNames = FrameWriter.Format.allCases.map { $0.rawValue }
        let frameFormatProperty: [String: Any] = [
            "type": "string", "enum": frameFormatNames,
            "description": "The container to write. Default: the path's own extension when it "
                + "is one of those (.jpg counts as jpeg), else png — so a call with no path "
                + "and no format writes a PNG, as it always has. An explicit format WINS and "
                + "the path's extension is REPLACED rather than appended to, so {path: "
                + "\"shot.jpg\", format: \"png\"} writes shot.png. png and heic keep the "
                + "canvas's alpha; \(FrameWriter.flattenNote)",
        ]
        // The burn-in argument, written ONCE and shared by `render_frame` and
        // `export`: the two are the same question about the same layer, and
        // two spellings of it would drift the first time either was edited.
        let burnInProperty: [String: Any] = [
            "type": "boolean",
            "description": "Draw the project timecode over the picture, topmost — the export "
                + "sheet's Burn in timecode checkbox. Default: false. It is a review copy's "
                + "reference, so it reads the DOCUMENT'S timecode in the document's own "
                + "spelling (the toolbar's, HH:MM:SS:FF — non-drop at an NTSC rate, real "
                + "seconds at any other fractional rate — or HH:MM:SS.mmm), and it "
                + "shows PROJECT time even in a file written from the in/out range: a range "
                + "export starting at 00:00:10:00 begins at 00:00 carrying a burn-in that "
                + "reads 00:00:10:00, which is the number a note about that frame needs.",
        ]
        // `export`'s two alpha-bearing arguments, hoisted for the type checker's
        // budget and because both had to grow the same sentence.
        //
        // **A capability an agent cannot read is a capability it does not
        // have.** Phase 7b gave the table two rows that keep a transparent
        // canvas and gave `ExportWriter` a refusal for one of them, and
        // neither reached the schema — so the tool promised a letterbox where
        // the build throws, and the row to ask for was named nowhere a caller
        // could see it. There are four such rows since CX-17, and the refusal
        // is the MOVIE rows', `prores_4444`, `hevc_alpha` and `vp9_alpha_webm`:
        // `apng` takes the ImageIO path, which FITS instead of padding.
        let exportPresetProperty: [String: Any] = [
            "type": "string",
            "description": "Export preset id — one per encoding, a container and a codec with "
                + "no size of its own (that is size's). h264 is what the export sheet opens "
                + "on. Four rows keep a transparent canvas transparent: prores_4444, "
                + "hevc_alpha and vp9_alpha_webm (the movie rows — see size, which constrains "
                + "them) and apng. "
                + "gif is not one of them: it can show a transparent pixel but has no alpha "
                + "channel, so nothing partial survives it. prores_422, prores_4444 and "
                + "hevc_10bit keep the compositor's 16-bit frames at 10 bits (ProRes 4444 at "
                + "12); h264, hevc and hevc_alpha are 8-bit. av1 is AV1 in an MP4 with AAC "
                + "and av1_webm the same AV1 in a WebM with Opus, both 10-bit, encoded by "
                + "the bundled SVT-AV1 at encoder_speed; Macs before M3 cannot play them "
                + "back. vp9_webm is VP9 in a WebM with Opus from the bundled libvpx, at "
                + "one speed: 8-bit (Profile 0) for an SDR picture, 10-bit (Profile 2) for "
                + "HLG and PQ. vp9_alpha_webm is that VP9 with its alpha, always 8-bit (the "
                + "SDR version in an HLG project), the transparent movie Chrome and Firefox "
                + "play; Safari's is hevc_alpha. Pass a wrong one and the error lists them all.",
        ]
        let exportSizeProperty: [String: Any] = [
            "type": ["string", "array"],
            "items": ["type": "integer"], "minItems": 2, "maxItems": 2,
            "description": "Output size — the sheet's Size popup. A row id: document (the "
                + "default, the document's own size, evened on the formats that need it), "
                + "1080p, 720p, 1440p or 2160p (the number is the SHORT edge and the long "
                + "edge follows the document's aspect, rounded to even, so a vertical "
                + "project's 1080p is 1080 × 1920), or preset for an "
                + "image format's cap (gif and apng, where it is the default) — or an explicit "
                + "[width, height] in px, the sheet's Custom…. Every row exists on every "
                + "document — a 1920 × 1080 project's 1080p is its own size and is listed "
                + "anyway — so an id means the same thing wherever it is sent; only preset is "
                + "confined to gif and apng. Omit for the document size or the image format's "
                + "cap; a wrong id's error lists the ids. A movie is written at exactly the "
                + "size asked for, letterboxed if the shape differs by more than a pixel "
                + "(within a pixel the picture fills the frame instead) — except on "
                + "prores_4444, hevc_alpha and vp9_alpha_webm, where a size of a DIFFERENT "
                + "SHAPE from the "
                + "canvas is refused rather than written, because the padding destroys the "
                + "alpha channel those rows are chosen for; every row id is already the "
                + "document's own shape, so this only bites on a [width, height] of another "
                + "shape. h264, hevc, hevc_alpha, hevc_10bit, av1, av1_webm, vp9_webm, "
                + "vp9_alpha_webm and prores_422 need even dimensions: an odd width or height "
                + "— the document size on a canvas "
                + "with an odd edge, or an odd [width, height] — is written one pixel smaller "
                + "on that edge, and the width and height reported back are the file's. "
                + "The shape is judged on that even frame: a [width, height] in the canvas's "
                + "own proportions is never refused for being odd, at any scale; one of "
                + "another shape is judged as the even size it becomes, which is the size "
                + "hevc_alpha's refusal names. "
                + "prores_4444, gif and apng keep an odd edge. On gif and apng a size — the "
                + "cap, a row, or [width, height] — is a box the picture is fitted inside, aspect "
                + "kept and never upscaled, and the width and height reported back are the "
                + "file's: a vertical 1080 × 1920 project's GIF default is 152 × 270.",
        ]
        return [
            tool(
                "render_frame",
                "Renders one frame of the finished timeline as a picture so you can SEE the "
                    + "result — the verification hook. It goes through the same composition and "
                    + "the same Metal compositor an export does, so this is what the file will "
                    + "contain at that moment, not a preview of it. The image comes back both "
                    + "as an image block and as a file on disk whose path the text names. Use it "
                    + "before and after every edit. It writes a PNG to a temporary file unless "
                    + "path or format says otherwise, so a call that names neither is exactly "
                    + "the call it always was. When a graphic in the frame warned or failed, a "
                    + "sentence before the last names the graphic, its frame and the "
                    + "diagnostic; a failed graphic draws its error card in the picture. A "
                    + "media with a cursor file not in its picture (add_media's cursor) has its "
                    + "recorded cursor and click ripples drawn in its clips; when the file "
                    + "cannot be read the clip draws without one and a sentence says \"The "
                    + "cursor of media M is not drawn: <why>.\" A clip with set_video cutout "
                    + "waits up to 30 s for its masks (a picture with subject foreground, its "
                    + "foreground masks; any other, its person masks); past that it is drawn "
                    + "uncut and a sentence before the last names it. A clip set_reversed whose "
                    + "reversed copy is not made yet is drawn as a slate, with no wait, and a "
                    + "sentence before the last names it. A PNG or HEIC of a frame "
                    + "showing a graphic, a shape with a gradient, a still deeper than 8 bits or "
                    + "a 10-bit VP9, HEVC or ProRes clip is 16-bit (a HEIC 10-bit), about two "
                    + "and a half times an 8-bit PNG's size for camera footage; a JPEG is always "
                    + "8-bit. The image block of such a PNG, and of any HEIC, is an 8-bit PNG "
                    + "copy of the frame and a sentence before the last says so; the file keeps "
                    + "its depth. full_depth_image puts the file itself in the image block "
                    + "instead: a 16-bit PNG of a 1080p frame of camera footage can pass the "
                    + "5 MB limit below, so pass max_width with it. "
                    // Spec §11 PR-24 (#612), PR-25 (#618): the API's limits on an image; the
                    // block is never capped or scaled for them, on its bytes or its sides.
                    + "What the API does with an image: its base64 may be at most 5 MB on "
                    + "Amazon Bedrock and 10 MB on the Anthropic API itself; an image past "
                    + "8000 px on a side is refused; once a request holds more than 20 images "
                    + "(a long conversation's earlier frames count) a stricter limit applies, "
                    + "which 3000 px a side stays under on every platform; and the newest "
                    + "Claude models downscale an image past 2576 px on its long edge, so more "
                    + "is not seen. Frame Job never caps or scales the image block for these "
                    + "limits, on its bytes or its sides: the block is the file's size, so a "
                    + "3840 × 2160 frame's can pass 5 MB and is sent as it is, and max_width is "
                    + "the caller's control. It sets the width and the height follows the "
                    + "aspect, so on a tall canvas choose a max_width that brings the height "
                    + "under too. In an "
                    + "HLG project (set_canvas output) the frame is a 16-bit PNG or a 10-bit "
                    + "HEIC labeled BT.2100 HLG; a JPEG, and any frame asked with "
                    + "sdr_version, is the project's SDR version, labeled BT.709. Its scopes "
                    + "read the picture it draws: in an HLG project the HLG signal, each JSON "
                    + "adding signal \"hlg\" and, for the waveform, parade and histogram, scale "
                    + "(the HLG % ticks in cd/m², reference white at 75 %), the luma and "
                    + "vectorscope taking Rec. 2020's weights and targets; the SDR version's "
                    + "scopes are an SDR project's.",
                [
                    "t": [
                        "type": "integer",
                        "description": "The moment to render, \(ticks) Default: the playhead.",
                    ],
                    // Spec §11 PR-24 (#612), PR-25 (#618): the caller's control over the API's
                    // limits on an image, its bytes and its sides; the range stays 16…8192.
                    "max_width": [
                        "type": "integer", "minimum": 16, "maximum": 8192,
                        "description": "Cap the image's width in px, aspect kept and never "
                            + "upscaled; the height follows the width. This is the caller's "
                            + "control over the API's limits on an image, which Frame Job does "
                            + "not enforce and never scales the image to meet: its base64 may "
                            + "be at most 5 MB on Amazon Bedrock and 10 MB on the Anthropic API, "
                            + "an image past 8000 px on a side is refused, 3000 px a side stays "
                            + "under the stricter limit once a request holds more than 20 "
                            + "images, and the newest Claude models downscale past 2576 px on "
                            + "the long edge. Default: the canvas's own size.",
                    ],
                    // Spec §11 PR-22: the image block, never the file's depth.
                    "full_depth_image": [
                        "type": "boolean",
                        "description": "Put the file itself in the image block, the 16-bit PNG "
                            + "or the HEIC, instead of the 8-bit PNG copy a deep frame's PNG and "
                            + "every HEIC get. The file written is the same either way. A "
                            + "full-depth 1080p frame can pass the 5 MB image limit; max_width "
                            + "keeps it under. Default false.",
                    ],
                    "path": [
                        "type": "string",
                        "description": "Where to write the file, e.g. ~/Desktop/shot.png. The "
                            + "folder must exist. Omit for a temporary file; either way the "
                            + "text block's last sentence names the file that was written. "
                            + "This is the same writer File ▸ Save Frame… uses, so a PNG "
                            + "written here and one saved from the menu are byte-identical.",
                    ],
                    "format": frameFormatProperty,
                    "burn_in_timecode": burnInProperty,
                    "ungraded": [
                        "type": "boolean",
                        "description": "Render as if no clip were graded — every clip's "
                            + "video.color (Light and Color), video.wheels and video.curves "
                            + "neutral and no video.look: View ▸ Show Ungraded's picture. The view switch itself never "
                            + "reaches this tool or an export. Default false.",
                    ],
                    // View ▸ Show SDR Version's mirror (spec §11 HD-7, HD-14).
                    "sdr_version": [
                        "type": "boolean",
                        "description": "Draw an HDR (HLG) project's SDR version — what h264, "
                            + "hevc, hevc_alpha, gif, apng, JPEG frames and dynamic_range "
                            + "\"sdr\" write: the inverse of the lift, white titles near white, "
                            + "highlights above reference white rolled off. View ▸ Show SDR "
                            + "Version's picture; the switch itself never reaches this tool or "
                            + "an export. An SDR project's frame is its own SDR version, "
                            + "byte-identical. Default false.",
                    ],
                    "selection": [
                        "type": "integer",
                        "description": "An adjustment clip's id: draw what its video.qualifier "
                            + "selects instead of grading — gray, white fully graded, black "
                            + "untouched, its blurred selection when video.qualifier.blur is "
                            + "above 0, times any matte cutting it, its strength not applied "
                            + "— with every layer in front of it left out; black where the clip "
                            + "is not on the frame. View ▸ Show Selection's picture; the view "
                            + "switch itself never reaches this tool or an export. Refused "
                            + "unless it names an adjustment clip. Default: none.",
                    ],
                    "waveform": [
                        "type": "boolean",
                        "description": "Also measure the frame's luma waveform, View ▸ "
                            + "Scopes' Waveform: the text says what share of pixels clips high "
                            + "and low, and <image path>.waveform.json holds the 256 × 256 "
                            + "counts (one array per column bin, indexed by level), the clip "
                            + "marks and both percentages. Default false.",
                    ],
                    "parade": [
                        "type": "boolean",
                        "description": "Also measure the frame's RGB parade, View ▸ Scopes' "
                            + "Parade: R′, G′ and B′ each binned as the waveform bins Y′. The "
                            + "text says what share of pixels each channel clips high and low, "
                            + "and <image path>.parade.json holds the counts keyed red, green "
                            + "and blue (each 256 arrays by column bin, indexed by level) with "
                            + "each channel's clip marks and clip counts. Default false.",
                    ],
                    "vectorscope": [
                        "type": "boolean",
                        "description": "Also measure the frame's vectorscope, View ▸ Scopes' "
                            + "Vectorscope: Rec. 709 Cb and Cr of the encoded values in "
                            + "256 × 256 bins centered on neutral (bin 128). The text says what "
                            + "share of pixels is neutral, and <image path>.vectorscope.json "
                            + "holds the counts (256 arrays by Cr bin, indexed by Cb bin), the "
                            + "zoom, off_plot (the pixels left off the plot at a zoom, 0 at 1), "
                            + "the six 75 % targets' bins at the zoom (null off the plot) and the "
                            + "skin line's angle. Default false.",
                    ],
                    // A vectorscope slot's zoom cells, "1× 2× 4×" (spec §11 GR-31).
                    "vectorscope_zoom": [
                        "type": "integer", "enum": [1, 2, 4],
                        "description": "The vectorscope's zoom, as a vectorscope slot's 1× 2× "
                            + "4× cells: each pixel is binned 128 + round(255 × zoom × Cb) (and "
                            + "Cr), so ×2 and ×4 spread a near-gray picture over more bins; at "
                            + "2 and 4 a pixel off the plot is not counted and the text says "
                            + "what share lie off it. Needs vectorscope: true. Default 1.",
                    ],
                    "histogram": [
                        "type": "boolean",
                        "description": "Also measure the frame's histogram, View ▸ Scopes' "
                            + "Histogram: R′, G′, B′ and Y′ counts per 256 levels. The text says "
                            + "what share of pixels clips high and low by Y′, and <image "
                            + "path>.histogram.json holds the four planes' counts and both "
                            + "percentages. Default false.",
                    ],
                ]),
            tool(
                "export",
                "Starts writing the timeline to a file and answers AT ONCE with "
                    + "{export_id, path, status} — ⌘E, the export sheet's controls in the "
                    + "sheet's own vocabulary, all but a saved Preset (this tool's preset is the "
                    + "sheet's Format), Quality, which is exact rates here, and the frame rate: "
                    + "this exports at the document's "
                    + "rate, or on gif and apng at the format's own rate (12.5 and 25 fps). The "
                    + "export is a job in the Export Queue, run one at a time behind any other "
                    + "export already there; status is queued or running. An av1, av1_webm, "
                    + "vp9_webm or vp9_alpha_webm job also waits while the app's other AV1 and VP9 exports "
                    + "would hold more than a quarter of this Mac's memory with it, and a later "
                    + "job may run first meanwhile (export_status's waiting says so). Follow "
                    + "it with "
                    + "export_status, which never waits — call it again after a pause until "
                    + "status is done, failed or cancelled — and stop it with cancel_export. "
                    + "The export_id lasts until Frame Job quits. Every refusal comes back "
                    + "from this call, before anything is queued: a bad argument, a missing "
                    + "folder, a graphic clip whose module does not compile, a gif or apng "
                    + "range over 600 frames, and a transparent movie preset at a size of "
                    + "another shape than the canvas; a failure "
                    + "while writing comes back from export_status, failed with its reason "
                    + "(a graphic that fails during the export stops it with no file left, "
                    + "naming the graphic and the frame). The preset is the ENCODING only and "
                    + "the size a separate choice defaulting to the document's own, or on gif "
                    + "and apng to the format's cap; the core resolves both into concrete "
                    + "settings (container, codec, size, rate, range) and hands them to the "
                    + "same exporter the sheet uses, so an agent export and a menu export "
                    + "cannot disagree. An existing file at the path is replaced, and the "
                    + "container's extension is added when the path has none. In an HLG "
                    + "project (set_canvas output) hevc_10bit, av1, av1_webm, vp9_webm, "
                    + "prores_422 and prores_4444 write HLG unless dynamic_range says pq or sdr, and every "
                    + "other video preset writes the project's SDR version. What the finished "
                    + "file holds is export_status's done answer.",
                [
                    "preset": exportPresetProperty,
                    "path": [
                        "type": "string",
                        "description": "Where to write, e.g. ~/Movies/cut.mp4. The folder must "
                            + "exist.",
                    ],
                    "size": exportSizeProperty,
                    "range": [
                        "type": "string",
                        "enum": ["project", "in_out"],
                        "description": "What to write: the whole timeline (default), or just "
                            + "the in/out range set_range set — the sheet's Range popup.",
                    ],
                    "video_bitrate": [
                        "type": "integer", "minimum": 1,
                        "description": "Target video rate in BITS per second (8000000 is "
                            + "8 Mbps) — the sheet's Quality popup. Omit to let the preset's "
                            + "own encoder settings decide. Ignored by presets that carry no "
                            + "rate of their own: ProRes is fixed by its profile, and GIF and "
                            + "APNG have no bitrate at all. On av1 and av1_webm it is a soft "
                            + "cap: SVT-AV1 "
                            + "encodes at a constant quality matched to HEVC at this rate (HEVC's "
                            + "0.07 bits per pixel per frame when omitted), and the file usually "
                            + "stays under it; very detailed footage can go up to about 1.25 "
                            + "times over. On vp9_webm it is a soft cap too: libvpx encodes at a "
                            + "constant quality matched to HEVC at this rate (HEVC 10-bit's in an "
                            + "HDR export), and the file usually stays under it; up to about "
                            + "1.15 times it was measured; on vp9_alpha_webm the cap is the "
                            + "picture's alone, its alpha at a constant quality.",
                    ],
                    "audio_bitrate": [
                        "type": "integer", "minimum": 1,
                        "description": "Target AAC or Opus rate in BITS per second (192000 "
                            + "is 192 kbps) — the sheet's Quality popup. Omit for 192 "
                            + "kbps. Ignored where the sound is neither: ProRes, WAV and AIFF "
                            + "all write LPCM, whose rate is its sample format.",
                    ],
                    "loudness_lufs": [
                        "type": "number", "minimum": -70, "maximum": 0,
                        "description": "Normalize the whole mix to this integrated loudness, "
                            + "in LUFS — the sheet's Loudness popup, whose rows are -14 "
                            + "(streaming), -16 (podcast) and -23 (EBU R 128 broadcast). The "
                            + "export measures itself first and then applies ONE gain to "
                            + "everything, solved through the master limiter every export "
                            + "runs at peak_dbtp, so the file lands on the target and its "
                            + "loudest peaks are limited rather than the whole mix capped. "
                            + "Omit not to normalize: the export still measures, still "
                            + "limits at the ceiling and still reports. Ignored where there "
                            + "is no sound to measure (gif, apng).",
                    ],
                    "peak_dbtp": [
                        "type": "number", "minimum": -20, "maximum": 0,
                        "description": "The ceiling of the master limiter every export with "
                            + "sound runs, in dBTP: the file's true peak stays at or under it. "
                            + "Omit for -1 (the sheet's fixed value); 0 is the loosest, and "
                            + "there is no off. Legal with or without loudness_lufs. How far "
                            + "the limiter turned the hottest peak down is the result's "
                            + "limited_db.",
                    ],
                    // The sheet's Bit depth popup (spec §11 AU-29).
                    "audio_bits": [
                        "type": "integer", "enum": [16, 24],
                        "description": "audio_wav's and audio_aiff's bit depth — the sheet's "
                            + "Bit depth popup: 16 (the default) or 24, rounded once from the "
                            + "float mix, never dithered. Refused on every other preset "
                            + "(ProRes keeps 16).",
                    ],
                    // The sheet's Stems popup (spec §11 AU-108).
                    "stems": [
                        "type": "string", "enum": ["tracks", "names"],
                        "description": "Also write stems beside the mix, on audio_m4a, "
                            + "audio_wav and audio_aiff — the sheet's Stems popup: tracks (one "
                            + "file per heard timeline track) or names (heard tracks whose "
                            + "names match, ignoring case, share one file). Each is named "
                            + "'<file> - <track name>.<ext>' (an unnamed track 'Track N'), "
                            + "replacing any file there, and holds its tracks' sound before "
                            + "the master: no loudness gain and no limiter, so the stems sum "
                            + "to the mix where the master changed nothing. Muted and "
                            + "solo-silenced tracks have none. Refused on a movie preset, "
                            + "when no track is heard, and when a stem's path is one of the "
                            + "project's media. Omit for none.",
                    ],
                    "burn_in_timecode": burnInProperty,
                    // The sheet's Dynamic Range popup (spec §11 HD-5, HD-14).
                    "dynamic_range": [
                        "type": "string", "enum": ["hlg", "pq", "sdr"],
                        "description": "An HDR (HLG) project's picture on hevc_10bit, av1, "
                            + "av1_webm, vp9_webm, prores_422 and prores_4444 — the sheet's Dynamic "
                            + "Range popup: hlg (the default; BT.2100 HLG, no Dolby Vision), pq (HDR10: "
                            + "BT.2100 PQ at 1,000 cd/m², mastering display P3-D65 0.005–1,000 "
                            + "cd/m², MaxCLL 1,000, MaxFALL 0) or sdr (the SDR version). Every "
                            + "other video preset (vp9_alpha_webm too) writes the SDR version; "
                            + "hlg and pq are refused "
                            + "there and in an SDR project, where sdr changes nothing.",
                    ],
                    // The sheet's Speed popup (spec §11 CX-2, CX-12 (2)).
                    "encoder_speed": [
                        "type": "string", "enum": ["faster", "balanced", "smaller"],
                        "description": "av1's and av1_webm's encoder speed — the sheet's "
                            + "Speed popup: faster "
                            + "(SVT-AV1 preset 8), balanced (preset 6, the default) or smaller "
                            + "(preset 4, the smallest file for the picture and the slowest). "
                            + "Refused on every other preset, vp9_webm and vp9_alpha_webm "
                            + "included (libvpx has one speed).",
                    ],
                ], required: ["preset", "path"]),
            // Window ▸ Export Queue's row for the job (spec §11 #326).
            tool(
                "export_status",
                "How an export this launch started is going — Window ▸ Export Queue's row "
                    + "for it, read now: it never waits, so call it again after a pause. "
                    + "Always export_id, status (queued, running, done, failed or "
                    + "cancelled), path and elapsed (seconds since export was called, or to "
                    + "the finish once it has finished). queued adds waiting, the queue row's "
                    + "sentence, while the job waits for memory behind other AV1 and VP9 "
                    + "exports; queued and running add estimated_seconds on av1, av1_webm, "
                    + "vp9_webm and vp9_alpha_webm, the export sheet's estimate of the whole "
                    + "write in whole seconds, only an estimate. running adds progress (0 to 1) "
                    + "and phase while it has one: \"Preparing…\" until the file's writer "
                    + "exists (renders, masks and measurements still being made, nothing on "
                    + "disk) and \"Measuring loudness…\" during the loudness pass. done "
                    + "adds message, the queue row's sentence (\"Exported “name”\", then "
                    + "\" and N stems\" when stems were written), and "
                    + "what the file holds: ok, bytes, the settings that were used "
                    + "(preset, container, codec, width, height, fps [num, den], start, "
                    + "duration), burn_in_timecode, dynamic_range in an HLG project (the "
                    + "picture written), encoder_speed on av1 and av1_webm, audio_bits on "
                    + "audio_wav and audio_aiff, stems [{name, tracks, path}] when stems was "
                    + "asked (each file beside the mix), loudness for every format "
                    + "that carries sound, normalized or not — summary, integrated_lufs, "
                    + "true_peak_dbtp, "
                    + "sample_peak_dbfs, gain_db, ceiling_dbtp (the master limiter's), "
                    + "limited_db (how far it turned the hottest peak down), capped_by_gain "
                    + "(the +40 dB cap decided the gain) and target_lufs "
                    + "when one was asked, from the mix as written — and "
                    + "graphic_warnings [{name, frame, message}], each distinct warning a "
                    + "graphic gave while the file was drawn, absent when none, and "
                    + "cursor_warnings [{media, path, message}], each media whose cursor file "
                    + "could not be drawn (its clips drew without one), absent when none, and "
                    + "reverse_warnings [{clip, message}], each reversed clip written as a slate, "
                    + "without its sound, or both, because its reversed copy was not made yet, "
                    + "absent when none. "
                    + "failed and "
                    + "cancelled add reason, the queue row's sentence. Only ids export "
                    + "returned are known, until Frame Job quits.",
                [
                    "export_id": [
                        "type": "integer", "minimum": 1,
                        "description": "The export_id export answered.",
                    ]
                ], required: ["export_id"]),
            // The Export Queue row's Cancel (spec §11 #326).
            tool(
                "cancel_export",
                "Stops an export this launch started — the Export Queue row's Cancel. A "
                    + "queued one is cancelled before it starts; a running one stops and "
                    + "its half-written file is removed, though the answer may still read "
                    + "running until the writer has stopped (export_status then reads "
                    + "cancelled). A finished one is left alone. Answers as export_status "
                    + "does.",
                [
                    "export_id": [
                        "type": "integer", "minimum": 1,
                        "description": "The export_id export answered.",
                    ]
                ], required: ["export_id"]),
        ]
    }
}
