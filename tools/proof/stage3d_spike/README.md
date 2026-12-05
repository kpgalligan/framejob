# The stage-3d look spike

A standalone Metal renderer that puts a still of Frame Job's editor on a card
in 3D and films it: a keyframed thin-lens camera, a key light on the card's
glass, depth of field done two ways, bloom and a film finish, in linear light
at 16-bit float as the app's compositor works. It answers one question for the
owner's eyes: does it look good, and how good can the depth of field and bloom
be made? It judges by no spec §11 rule. Its record is ST0's in `archive/stage-3d.md`,
condensed in `designs/adr/stage-3d.md`.

## Run it

```sh
make rust codecs        # once per worktree: swift_build.py needs the staticlib and build/codecs/
python3 tools/proof/stage3d_spike/stage3d_spike.py                        # everything at 1920 × 1080
python3 tools/proof/stage3d_spike/stage3d_spike.py --size 2160 --only video   # the move at 3840 × 2160
```

Options: `--picture FILE` (any image ImageIO reads; default
`docs/site/src/assets/screens/07-clip-graphic.window.dark.webp`, the editor at
2×, dark, a project open), `--picture-scale 2` (picture pixels per point),
`--move FILE` (a stage file; default `default_move.json`), `--size 1080|2160`,
`--run NAME` (default the time), `--only build,video,passes,variants,timings,determinism`,
`--pass-frame 120` (the frame the passes and variants show), `--lens-samples 256`,
`--gather-taps 256`. Exit 0 when no row is FAIL. The whole default run takes
about a minute on an M2 Max; the 4K video about thirty seconds.

The default picture is a lossy 1800 × 1259 capture, so the close shots are
soft from the source, not the lens. A sharper, lossless capture of the editor
(for example a `snapshot_ui` capture from a running Debug build at
`-RCDevCaptureScale 3`) can be passed with `--picture`.

## The files

| File | What it is |
|---|---|
| `stage3d_spike.py` | The driver: builds, runs the binary once per mode, scores the rows, writes `summary.md`. |
| `Stage3D.metal` | Every shader: the card, both depths of field, bloom, the finish, the pass views. |
| `stage3d_main.swift` | The binary's entry, compiled as `main.swift`: reads a job, runs its mode, prints one JSON line. |
| `Stage3DStage.swift` | The stage file's types, the keys' monotone cubic interpolation and the camera's maths (no Metal). |
| `Stage3DRenderer.swift` | The device, pipelines, targets, passes, GPU timing and the focus read-back. |
| `Stage3DOutput.swift` | The picture's load, PNG writes, the HEVC writers, labelled sheets, SHA-256. |
| `default_move.json` | The default stage: the move and the look. |

The Swift compiles only through `tools/proof/swift_build.py` `build()`; the
shader through `xcrun metal` and `metallib`. Build products land in
`tools/proof/work/stage3d_spike/build/`.

## How it renders

- **The card** is the plane z = 0 in mm, sized (picture px ÷ scale) pt ×
  `mm_per_point`, with rounded corners and coverage one pixel wide. Each
  pixel's lens ray is intersected with it in the fragment shader (no
  geometry); radiance is the picture (linear) × `emission_gain` × (1 − Fresnel)
  plus the glass: Schlick Fresnel (F0 0.04) times a Gaussian key light seen in
  the reflected view ray and a constant environment, plus a Gaussian pool under
  the light. Alpha holds view depth.
- **The camera**: focal length on a 36 mm-wide sensor, distance, elevation,
  azimuth and roll about a look-at point on the card, focus distance the depth
  of a focus point on the card, aperture focal ÷ f-number. Every key channel is
  a monotone cubic Hermite spline (no overshoot, zero slope at the ends).
- **Accumulated depth of field**: `--lens-samples` draws in one pass, each from
  a lens point on a golden-angle spiral with a Halton(2,3) sub-pixel jitter,
  summed at weight 1/N into `rgba32Float`, then copied to `rgba16Float`. With
  one flat card this is exact: the ground truth.
- **Gathered depth of field**: one pinhole pass (mipmapped); the circle of
  confusion r(z) = (A/2)·f_px·|z − s| ÷ (s·z), capped at `max_blur`·width;
  tiles of width/120 px holding their largest r, dilated 9 × 9; then
  `--gather-taps` taps on a golden-angle spiral of the dilated radius, a tap
  counting when its own disc reaches the pixel (a tap behind the pixel no wider
  than the pixel's own), weighted by its area share over its disc's area, each
  reading the mip that matches the tap spacing.
- **Bloom**, on the depth-of-field result: T = the scene above a soft
  threshold; floor(log2(height)) − 4 half-size levels down by four bilinear taps
  and back up by a nine-tap tent, normalised; the finish mixes
  scene + strength·(blur(T) − T).
- **Finish**: exposure, cos⁴ vignette, a shoulder above the knee, the sRGB
  encode, and grain from an integer hash of (x, y, frame), so a frame is a
  function of its index.
- **Focus read-back**: the `coc` texture (`rgba16Float`) holds r, the card uv
  the scene samples the picture at, and the coverage. Row V2 reads r and uv at
  the texel Swift's own projection puts the focus point on.

## Outputs

Under `tools/proof/work/stage3d_spike/<run>/`: `move-accumulated.mov`,
`move-gathered.mov`, `move-compare.mov` (accumulated left, gathered right; 1080
only), `passes/{scene,depth,coc,gathered,accumulated,difference,bloom,final-accumulated,final-gathered}.png`
and `passes.png`, `variants/<name>.png` (accumulated and gathered at f/1.4,
f/2.8, f/8; bloom off, subtle and strong) and `variants.png`, `timings.json`,
`result.json`, `stage.json`, `summary.md` (every file and what to look at in it).

## Rows

B0 the metallib and B1 the binary build; R1–R3 every video, pass and variant
file exists and is non-empty; D1 one shot per method rendered in two
processes has the same SHA-256; V1 the final accumulated frame's mean luma is
at least 0.02; V2 on every variant the focus point is on the picture, the card
uv read back there is within 0.005 of the frame's focus uv, its r is at most
0.5 px, and at the stage's f-number the largest r on the card is at least 4 px;
V3 bloom off and strong differ; T the GPU timings (1920 × 1080 and 3840 × 2160,
three frames, 3 warm-up then 12 samples, with `pmset`'s power mode and source),
recorded and never a failure.

## Out, and later rounds

- The subpixel "display pixels" mask and the cursor macro look.
- A movie as the card's source (each frame a still today).
- More than one card; shadows or a floor.
- Audio, HDR output, labels burned into the videos, a 4K compare video.
- Any product change: nothing under `app/`, `core/`, `graphic/` or
  `mcp-proxy/` changes, and nothing here feeds the compositor.
