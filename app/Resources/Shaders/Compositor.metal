//
//  Compositor.metal — the ONE pipeline every layer of a frame goes through
//  (spec §7.5). Owned by `app/Sources/Compositor.swift`, which encodes one
//  pass per layer, back to front, source-over into the destination.
//
//  LAYOUT CONTRACT — read before touching `LayerUniforms`.
//  The Swift half of this struct is `LayerUniforms` in Compositor.swift and
//  it must stay field-for-field identical. Every field is a scalar `float`
//  on purpose: a struct of scalars has 4-byte alignment and sequential
//  layout in BOTH compilers, so no padding rule can drift between them. The
//  moment someone adds a `float2` or a `float4x4` here, the two layouts stop
//  being obviously equal and the frame silently renders with garbage
//  uniforms. Add fields at the END, in groups of four (the struct is
//  deliberately a multiple of 16 bytes — 128 floats, 512 bytes, as of the
//  wheels group, grading-2 G2-2), and mirror them in Swift in the same order.
//

#include <metal_stdlib>
using namespace metal;

// Transition kind codes. Mirrors `TransitionCode` in Compositor.swift, which
// maps `TransitionKind` (§5.2) onto these.
constant int kTransitionNone      = 0;
constant int kTransitionDissolve  = 1;
constant int kTransitionFadeBlack = 2;
constant int kTransitionFadeWhite = 3;
constant int kTransitionPush      = 4;
constant int kTransitionSlide     = 5;
constant int kTransitionWipe      = 6;
constant int kTransitionZoom      = 7;

// Filter kind codes. Mirrors `FilterKind.shaderCode` in
// `ProjectSnapshot.swift`, which is the model's declaration order plus one —
// so 0 can mean "this slot holds no filter". Re-ordering `FilterKind` there
// re-orders these, which is why that enum's doc comment says not to.
constant int kFilterNone     = 0;
constant int kFilterBlur     = 1;
constant int kFilterSharpen  = 2;
constant int kFilterPixelate = 3;
constant int kFilterSepia    = 4;
constant int kFilterNoir     = 5;
constant int kFilterVignette = 6;
constant int kFilterInvert   = 7;

// Obscure kind codes, on the same terms: `ObscureKind.shaderCode` in
// `ProjectSnapshot.swift` is the model's declaration order plus one, so 0 can
// mean "this slot holds no region". `ObscureKind` in `model_regions.rs` says a
// kind may be added at the END and the two here must never be swapped.
constant int kObscureNone     = 0;
constant int kObscureBlur     = 1;
constant int kObscurePixelate = 2;

// Blend mode codes (format version 6). Mirrors `BlendMode.shaderCode` in
// `ProjectSnapshot.swift`, which is `BlendMode`'s declaration order in
// `model_props.rs` — with NO `+1`, unlike the two lists above. There is
// nothing to reserve, because a layer has exactly one blend mode rather than
// four slots that may be empty, and 0 meaning `normal` is the property that
// makes the field safe to have added to a shipped schema: a zeroed uniform
// block, a recipe emitted by a core that predates the key, and a project file
// with no `blend` in it all render source-over, which is what every frame
// drew before phase 6.
//
// **APPEND ONLY.** This order is a contract with two other files, and it is
// checked nowhere but by reading the three side by side. A mode may be added
// at the END; the eight here may never be reordered or removed.
constant int kBlendNormal     = 0;
constant int kBlendMultiply   = 1;
constant int kBlendScreen     = 2;
constant int kBlendAdd        = 3;
constant int kBlendOverlay    = 4;
constant int kBlendDarken     = 5;
constant int kBlendLighten    = 6;
constant int kBlendDifference = 7;

// `TrackMatte` (format version 14, spec §11 MT-3) as the matte resolve
// pass's code: the case index of `core/src/model_matte.rs`'s enum and of
// `TrackMatte.swift`'s, `none` 0 to `luma_inverted` 4. **APPEND ONLY**, the
// same contract as the blend modes above, checked by reading the three.
constant int kMatteNone          = 0;
constant int kMatteAlpha         = 1;
constant int kMatteAlphaInverted = 2;
constant int kMatteLuma          = 3;
constant int kMatteLumaInverted  = 4;

// What `amount = 1` means for each of the three filters whose strength is a
// LENGTH. All three are SOURCE pixels, the frame every other length on a
// layer is measured in (the crop, the corner radius, the shadow's blur and
// distance, the spotlight's box) — so a filter, like all of those, grows
// with the layer when the layer is scaled up.
constant float kBlurMaxRadius    = 24.0;   // the outer tap ring at amount 1
constant float kPixelateMaxBlock = 64.0;   // block side at amount 1
// The reach of a Blur FILTER, in source pixels, at or below which its thirteen samples draw it alone
// and at or above which BLUR's picture does (spec §11 WF-7); between, a linear mix. Mirrored by
// `BlurPlan` in `Compositor+Blur.swift`.
constant float kBlurSmoothFrom   = 2.25;
constant float kBlurSmoothFull   = 2.75;
constant float kSharpenRadius    = 1.5;    // unsharp low-pass reach
// Unsharp gain at amount 1. Past about 2 the halo is louder than the detail.
constant float kSharpenMaxGain   = 2.0;

// What `amount = 1` means for an OBSCURED region — the same two lengths, by
// alias rather than by repetition, so "a region at amount 1" is exactly "that
// filter at amount 1" and nobody has to hold two numbers. They are named
// separately because the two are answering different questions: a filter's
// maximum is how strong an effect anyone would want to look at, a region's is
// how much it can hide, and the day those diverge this is the one line that
// changes. Know the caveat before raising the blur: thirteen taps at 24
// source pixels is a SOFT blur — a large password field can still be read
// through it — and the tap-count budget above refuses a wider kernel, so
// raising the radius alone buys radial ripple, not privacy. `pixelate` is the
// kind that actually hides, and it is a region's default for that reason.
constant float kObscureMaxBlur  = kBlurMaxRadius;
constant float kObscureMaxBlock = kPixelateMaxBlock;

/// Whether THIS SPECIALIZATION of the fragment stage carries the two filters
/// that gather neighbouring pixels — blur and sharpen. A function constant and
/// not a uniform, because the difference has to be made by the compiler and
/// not by a branch: `MetalRenderer` builds two pipeline states from this one
/// function and picks per layer (`FilterProps.needsGather`).
///
/// It is a function constant because it was MEASURED. A runtime `if` around
/// the gather is not free even when it is never taken: the tap loop's
/// accumulators and the unsharp's five live samples raise the register count
/// of the WHOLE shader, and an Apple GPU allocates registers per pipeline, so
/// the lower occupancy is paid by every fragment of every layer, filters or
/// not. One full-bleed 1080p layer with NO filters at all, 200 frames per
/// sample, three interleaved runs (the spread is the machine's clocks, which is
/// why the runs are interleaved and the ranges are quoted rather than a point):
///
///     the pre-M3 shader                        0.30 – 0.32 ms
///     this shader, kGatherFilters FALSE        0.30 – 0.33 ms
///     this shader, kGatherFilters TRUE         0.35 – 0.37 ms
///
/// The specialization without the gather is indistinguishable from the shader
/// that never had any of this in it. The one WITH it is consistently a sixth of
/// a frame slower — for code that did not run. The gather itself, when it does
/// run, is 0.46 ms on top of that.
constant bool kGatherFilters [[function_constant(0)]];

struct LayerUniforms {
    float canvasWidth;
    float canvasHeight;
    // Placement anchor in canvas pixels, y DOWN (§5.3): the canvas centre
    // plus the clip's (x, y), and the point rotation happens about — the
    // centre of the UNCROPPED rectangle, never of the cropped one.
    float anchorX;
    float anchorY;
    float sourceWidth;
    float sourceHeight;
    float scale;
    float rotation;      // radians, clockwise on screen
    float cropL;         // crop insets in SOURCE pixels
    float cropT;
    float cropR;
    float cropB;
    float cornerRadius;  // source pixels, applied to the CROPPED rectangle
    float opacity;
    float brightness;
    float contrast;
    float saturation;
    float hue;           // radians
    float chromaEnabled;
    float chromaKeyR;
    float chromaKeyG;
    float chromaKeyB;
    float chromaTolerance;
    float chromaSoftness;
    float chromaSpill;
    float transitionKind;
    float transitionProgress;   // 0…1 across the overlap
    float transitionIncoming;   // 1 = role "in", 0 = role "out"
    float transitionDirX;       // push/slide/wipe direction, unit vector
    float transitionDirY;
    float premultiplied;        // 1 for text/shape/image/graphic textures, and a
                                // video frame labelled PremultipliedAlpha (G-35)
    float slate;                // 1 = missing media, ignore the texture
    // A video track's frames arrive in the source's CODED orientation, while
    // the model measures the DISPLAY size (§7.7). These turn the sampling
    // coordinates instead of the quad, so a portrait phone clip samples right
    // way up with no change to the placement math.
    float sourceQuarterTurns;   // 0…3, clockwise, texture → display
    float sourceMirrored;       // 1 = also flipped horizontally
    // The transition PARTNER's canvas-space box and its own alpha, filled in
    // for the OUTGOING half of a dissolve only (see the fragment stage for
    // why). An empty box means "the partner covers nothing here".
    float partnerMinX;
    float partnerMinY;
    float partnerMaxX;
    float partnerMaxY;
    float partnerAlpha;
    // 1 = this pass is a shadow MASK pass and the fragment stage must return
    // the layer's COVERAGE instead of its colour, so the blur that follows
    // sees a clean silhouette (§7.5). Everything that shapes the alpha — the
    // crop, the corner radius, the chroma hole, the transition weight, the
    // layer's own opacity — still runs: that is the whole reason the mask is
    // drawn by this pipeline and not by a second, simpler one, which would
    // start agreeing with this one and quietly stop.
    float shadowMask;
    // ── The M3 effect block (§4.2), and the obscure block after it.
    // `CompositorEffects.swift` fills every field below and argues each one's
    // meaning; what they DO is the fragment stage's order of operations,
    // written out above `layerColorPremultiplied`. The four reserved floats
    // that used to sit here are the first four of the M3 block; the obscure
    // block brought a tail of three back, and phase 6's `blendMode` spent the
    // first of those, leaving TWO:
    // 40 + 28 + 36 = 104 floats = 416 bytes, and 416 is 26 × 16.
    //
    // Four filter slots, applied in slot order. `MAX_FILTERS` in `model.rs`
    // is four BECAUSE this block carries four (kind, amount) pairs — the cap
    // is this struct, not taste.
    float filterKind0;          // a kFilter* code; 0 = empty slot
    float filterKind1;
    float filterKind2;
    float filterKind3;
    float filterAmount0;        // 0…1
    float filterAmount1;
    float filterAmount2;
    float filterAmount3;
    // The mirrored copy below the layer. `reflectionPass` is 1 ONLY on the
    // extra draw `MetalRenderer.encodeReflection` puts in front of the
    // layer's own; on every other draw it is 0 and the four fields under it
    // are dead. Both stages branch on it — the vertex stage mirrors the quad,
    // the fragment stage fades it.
    float reflectionPass;
    float reflectionOpacity;    // 0…1, where the reflection meets the layer
    float reflectionHeight;     // fraction of the CROPPED height, 0…1
    float reflectionGap;        // source px between layer and reflection
    float reflectionFalloff;    // 0 = no fade, 1 = transparent at `height`
    // The spotlight. Centre and box are SOURCE pixels measured from the
    // centre of the CROPPED rectangle, the frame the layer is drawn in. The
    // stored one is the WHOLE picture's (spec §11 #827);
    // `CompositorEffects.swift` takes the crop's shift off.
    float spotEnabled;
    float spotShape;            // 0 = rect, 1 = ellipse
    float spotX;
    float spotY;
    float spotW;
    float spotH;
    float spotFeather;          // source px of ramp across the region's edge
    float spotDim;              // 0…1, how much darker OUTSIDE
    float spotZoom;             // 1…2, magnification INSIDE
    // The rectangle a layer flattened out of a nest is clipped to (§7.3's
    // `clip_rect`). ABSOLUTE canvas pixels, y down, origin at the canvas's
    // top-left corner — which is NOT the space `[[position]]` arrives in
    // whenever the destination is not the canvas, so the test converts
    // through `canvasPixels` below (this comment claimed the opposite until
    // phase 8d, and the claim was true only while `renderSize` was always the
    // canvas).
    float clipEnabled;
    float clipX;                // the rectangle's CENTRE
    float clipY;
    float clipW;
    float clipH;
    float clipRotation;         // radians, clockwise, about that centre
    // ── The obscured regions (phase 3c): up to four boxes on the layer whose
    // contents are blurred or pixelated. Centre, size and feather are SOURCE
    // pixels measured from the centre of the CROPPED rectangle — the
    // spotlight's frame above, field for field, which is why they share
    // `regionMask` and why `SpotShape` is one enum and not two.
    //
    // REGION-MAJOR: all eight of region 0, then region 1, and so on, where
    // the filter slots above are field-major. A filter's record is two
    // fields, so field-major fell into runs of four there; an eight-field
    // record laid out that way would be thirty-two lines nobody could line up
    // against Compositor.swift's, and reading the two lists side by side is
    // the ONLY way this contract is ever checked. `MAX_OBSCURE` in
    // `model_regions.rs` is four BECAUSE there are four slots here.
    float obscureEnabled;       // 1 when the layer carries at least one region
    float obscure0Shape;        // 0 = rect, 1 = ellipse, as `spotShape`
    float obscure0X;            // the region's CENTRE, from the cropped centre
    float obscure0Y;
    float obscure0W;
    float obscure0H;
    float obscure0Feather;      // source px of ramp across the region's edge
    float obscure0Kind;         // a kObscure* code; 0 = empty slot
    float obscure0Amount;       // 0…1
    float obscure1Shape;
    float obscure1X;
    float obscure1Y;
    float obscure1W;
    float obscure1H;
    float obscure1Feather;
    float obscure1Kind;
    float obscure1Amount;
    float obscure2Shape;
    float obscure2X;
    float obscure2Y;
    float obscure2W;
    float obscure2H;
    float obscure2Feather;
    float obscure2Kind;
    float obscure2Amount;
    float obscure3Shape;
    float obscure3X;
    float obscure3Y;
    float obscure3W;
    float obscure3H;
    float obscure3Feather;
    float obscure3Kind;
    float obscure3Amount;
    // How this layer combines with what is already on the canvas: a kBlend*
    // code (format version 6). It took the FIRST of the three reserved floats
    // the obscure block left behind, so phase 6 added zero bytes to this
    // struct — which is what that tail exists for.
    //
    // Read only by `framejob_layer_blend_fragment`. The plain entry point
    // never looks at it, and a layer whose mode is `normal` is drawn by the
    // plain one, so this field is 0 on nearly every draw of nearly every
    // frame.
    float blendMode;
    // ── The DESTINATION's size, as CANVAS PIXELS PER DESTINATION PIXEL on
    // each axis (phase 8d). These spent the last two floats of the padding
    // tail, so the struct was still 104 floats with an EMPTY tail, and the
    // tone group below came as twelve (nine, its flag and two reserved).
    //
    // **What they are for.** `[[position]]` is in DESTINATION pixels, and
    // until phase 8a the destination was always the canvas — `renderSize` was
    // written once, by `CompositionBuilder`, to the canvas size — so three
    // stages here read the fragment's position as canvas pixels and said so.
    // Preview Quality renders the player's composition at a FRACTION of the
    // canvas (`Playback.previewComposition`), and at Half a nest's clip
    // rectangle magnified about the canvas origin, a shadow sampled its
    // canvas-sized mask at a quarter of the frame, and a dissolve applied its
    // weight correction where its partner was not. So the conversion is
    // explicit now, at the three sites that need it and nowhere else.
    //
    // **ZERO MEANS ONE.** A zeroed uniform block must render exactly what
    // every frame rendered before this field existed, so 0 is read as "the
    // destination IS the canvas" rather than as a divide-by-zero to guard
    // against — see `canvasPixels`. Swift writes canvas ÷ destination, which
    // is 1 on every export, every `render_frame` and every Full preview, and
    // 1 on the shadow MASK pass whatever the destination is, because that
    // pass draws into a canvas-sized target of its own.
    float canvasPerDestX;
    float canvasPerDestY;
    // ── Tone (spec §11 GR-2, grading GR2): `video.color`'s nine tone keys in
    // the model's order, applied at step 4c by `gradeTone`. `toneEnabled` is
    // 1 exactly when one of the nine is not 0, and joins the effects gate's
    // sum, so an untoned layer never enters 4c and renders byte-identical
    // (GR0's route VF). Twelve floats: 104 + 12 = 116 floats = 464 bytes,
    // and 464 is 29 × 16. The group's last two are the LOOK's (spec §11
    // GR-7): `lookAmount` mixes step 4d's lattice in, and `lookEnabled`, 1
    // exactly when the layer has a look with an amount above 0, joins the
    // same sum, so a look-less layer never samples `texture(2)`.
    float exposure;             // −3…+3 EV, on linear light
    float temperature;          // −1…+1
    float tint;                 // −1…+1
    float highlights;           // −1…+1
    float shadows;              // −1…+1
    float whites;               // −1…+1
    float blacks;               // −1…+1
    float vibrance;             // −1…+1
    float fade;                 // 0…1
    float toneEnabled;          // 1 when any of the nine is not 0
    float lookAmount;           // 0…1
    float lookEnabled;          // 1 when the layer has a look above 0
    // ── Wheels (spec §11 GR-11, grading-2 G2-2): lift, gamma and gain, each
    // x, y and master, in the model's order, applied at step 4c.1 by
    // `gradeWheels`. `wheelsEnabled` is 1 exactly when one of the nine is
    // not 0 and joins the effects gate's sum, so an unwheeled layer never
    // enters 4c.1 and renders byte-identical. `curvesEnabled` (spec §11
    // GR-12, grading-2 G2-3) is 1 exactly when one of the four tone curves is
    // not the identity, and `hueCurvesEnabled` (spec §11 GR-32, grading-4
    // T4-2) exactly when a hue curve is not; both join the same sum, so a
    // layer without them never enters 4c.2 and never samples `texture(3)`.
    // Twelve floats: 116 + 12 = 128 floats = 512 bytes, and 512 is 32 × 16.
    float liftX;                // −1…1, inside the unit circle with liftY
    float liftY;
    float liftMaster;           // −1…1
    float gammaX;
    float gammaY;
    float gammaMaster;
    float gainX;
    float gainY;
    float gainMaster;
    float wheelsEnabled;        // 1 when any of the nine is not 0
    float curvesEnabled;        // 1 when any tone curve is not the identity
    float hueCurvesEnabled;     // 1 when a hue curve is not the identity
    // ── HLG (spec §11 HD-2, HD-13): `hlgOutput` is 1 in an HLG project —
    // the grade's BT.2020 weights and HLG transfer, the key's inverse lift —
    // and `liftedWhite` Fade Through White's white there (HD-3's lift of 1).
    // Both 0 in an SDR project. `linearLight` (spec §11 HD-16 (c)) is 1 when
    // the canvas blends in linear light, 0 otherwise. `keyReading` (spec §11
    // HD-19 (c), HD-20 (a)) is how an HLG project's key reads a keyed HLG, PQ
    // or camera-log source, and a guided cutout's filter its picture (CO-44): 1 GR-15's HLG arm, 2 GR-16's camera-log arm, ≤ −1
    // the PQ arm at white −keyReading, 0 the un-lift.
    // 128 + 4 = 132 floats = 528 bytes, 33 × 16.
    float hlgOutput;
    float liftedWhite;
    float linearLight;
    float keyReading;
    // ── The cursor (spec §11 CU-33): composited inside `layerSample`, before
    // the grade. The sprite's rect in source display px, top-left origin;
    // four ripples, each its centre in source px and its phase, oldest
    // first; the ripple colour (straight, lifted in an HLG project); then the
    // one gate `cursorEnabled`, the sprite's `cursorOpacity` (0 for none),
    // `rippleCount` (0…4) and `rippleRadius` (R, source px). The sprite is
    // `texture(5)`. 132 + 24 = 156 floats = 624 bytes, 39 × 16.
    float cursorX;
    float cursorY;
    float cursorW;
    float cursorH;
    float ripple0X;
    float ripple0Y;
    float ripple0Phase;
    float ripple1X;
    float ripple1Y;
    float ripple1Phase;
    float ripple2X;
    float ripple2Y;
    float ripple2Phase;
    float ripple3X;
    float ripple3Y;
    float ripple3Phase;
    float rippleR;
    float rippleG;
    float rippleB;
    float rippleA;
    float cursorEnabled;
    float cursorOpacity;
    float rippleCount;
    float rippleRadius;
    // ── The cutout (spec §11 CO-27): the person's mask at `texture(4)`,
    // multiplied into alpha at step 7b when `cutoutEnabled` is 1 (outside the
    // effects sum, as `linearLight`); `cutoutEdge` −1…1 and `cutoutFeather`
    // 0…1 are r0's remap (`cutoutCover`); `cutoutGuided` 1 when that texture
    // holds CO-44's coefficients rather than the mask.
    // 156 + 4 = 160 floats = 640 bytes, 40 × 16.
    float cutoutEnabled;
    float cutoutEdge;
    float cutoutFeather;
    float cutoutGuided;
    // ── The cursor's travel (spec §11 CU-117 (d)): with `cursorSamples` 2 or
    // more, `compositeCursor` averages that many sprite samples from
    // (cursorX, cursorY) along (cursorTravelX, cursorTravelY), the shutter's
    // move in source display px; below 1.5 the sprite draws once, as before.
    // 160 + 4 = 164 floats = 656 bytes, 41 × 16.
    float cursorTravelX;
    float cursorTravelY;
    float cursorSamples;
    // ── HIDE (spec §11 WF-6, `Compositor+Hide.swift`): 0 when it did not run,
    // so slots 0, 6 and 8 hold one texture; 1 when `texture(7)` is its cover
    // and `texture(8)` its Pixelate-hidden copy; 2 when `texture(0)` is its
    // full copy too, which Blur, Sharpen and Pixelate then read. 3 is not HIDE's: the
    // texture is the written filters' result, the cropped picture alone, which the vertex
    // stage samples by `local` (spec §11 WF-28 (c), `Compositor+Filters.swift`).
    float hideBound;
};

/// A fragment's `[[position]]` in CANVAS pixels — the frame the nest clip
/// rectangle, the shadow mask and the dissolve partner box are all measured
/// in (§5.3, §7.3).
///
/// A MULTIPLY and not a divide: Swift resolves canvas ÷ destination once per
/// layer, so this is two selects and two multiplies, and it is called inside
/// the branches that need it rather than at the top of the stage — a layer
/// with no nest rectangle and no dissolve pays nothing for it, which is the
/// property the cost table above `layerColorPremultiplied` states.
static inline float2 canvasPixels(float2 position, float2 canvasPerDest) {
    return position
        * float2(canvasPerDest.x > 0.0 ? canvasPerDest.x : 1.0,
                 canvasPerDest.y > 0.0 ? canvasPerDest.y : 1.0);
}

// Display-space UV back to the texture's own coded space. The inverse of the
// source's preferred transform, restricted to the quarter turns and the
// horizontal mirror that real files carry.
static inline float2 orientedUV(float2 uv, float quarterTurns, float mirrored) {
    float2 t = uv;
    int q = int(quarterTurns + 0.5);
    if (q == 1) {
        t = float2(uv.y, 1.0 - uv.x);
    } else if (q == 2) {
        t = float2(1.0 - uv.x, 1.0 - uv.y);
    } else if (q == 3) {
        t = float2(1.0 - uv.y, uv.x);
    }
    if (mirrored > 0.5) {
        t.x = 1.0 - t.x;
    }
    return t;
}

struct Varyings {
    float4 position [[position]];
    // Texture coordinates inside the crop window.
    float2 uv;
    // 0…1 across the CROPPED quad — the corner-radius mask, the slate
    // pattern, the vignette, the spotlight and the wipe threshold all work in
    // this space. The invariant every one of them relies on:
    // `uv * sourceSize == cropTopLeft + local * cropped`, on the reflection
    // pass as much as on the layer's own.
    float2 local;
};

// A triangle strip over the unit square: (0,0) (1,0) (0,1) (1,1).
constant float2 kQuad[4] = {
    float2(0.0, 0.0), float2(1.0, 0.0), float2(0.0, 1.0), float2(1.0, 1.0)
};

static inline float2 rotate2(float2 v, float radians) {
    // y-down space, so the standard rotation matrix turns CLOCKWISE on
    // screen — which is what the model's positive `rotation` means.
    float c = cos(radians);
    float s = sin(radians);
    return float2(c * v.x - s * v.y, s * v.x + c * v.y);
}

vertex Varyings framejob_layer_vertex(uint vid [[vertex_id]],
                                     constant LayerUniforms &u [[buffer(0)]]) {
    float2 canvas = max(float2(u.canvasWidth, u.canvasHeight), float2(1.0));
    float2 srcSize = max(float2(u.sourceWidth, u.sourceHeight), float2(1.0));
    float2 cropTL = float2(u.cropL, u.cropT);
    float2 cropBR = float2(u.cropR, u.cropB);
    float2 cropped = max(srcSize - cropTL - cropBR, float2(1.0));
    float2 anchor = float2(u.anchorX, u.anchorY);
    float2 corner = kQuad[vid];

    // Place the UNCROPPED rectangle centred on the anchor, then step in by
    // the crop: cropping removes edges in place and never moves content.
    float2 topLeft = anchor - srcSize * u.scale * 0.5 + cropTL * u.scale;
    float2 pos;
    // The point this vertex samples, in SOURCE pixels inside the crop window.
    float2 samplePx;
    float2 local;
    if (u.reflectionPass > 0.5) {
        // The mirrored copy: a quad as wide as the cropped rectangle and
        // `reflectionHeight` of it tall, hung under the layer's bottom edge
        // across `reflectionGap`, sampling the layer bottom-up.
        //
        // The mirror is done HERE and not by flipping the uv in the fragment
        // stage, because `local` has to be mirrored with it: the corner
        // radius, the vignette and the spotlight all read `local`, and a
        // reflection whose geometry ran the right way up while its pixels ran
        // upside down would round the wrong corners and light the wrong half.
        // One flip in one place keeps every later stage free of a special
        // case — the fragment stage's only mention of the reflection is its
        // fade.
        float reflH = max(cropped.y * clamp(u.reflectionHeight, 0.0, 1.0), 1e-4);
        pos = topLeft
            + float2(corner.x * cropped.x,
                     cropped.y + max(u.reflectionGap, 0.0) + corner.y * reflH)
                * u.scale;
        samplePx = cropTL + float2(corner.x * cropped.x, cropped.y - corner.y * reflH);
        local = float2(corner.x, 1.0 - corner.y * reflH / cropped.y);
    } else {
        pos = topLeft + corner * cropped * u.scale;
        samplePx = cropTL + corner * cropped;
        local = corner;
    }
    pos = anchor + rotate2(pos - anchor, u.rotation);

    int kind = int(u.transitionKind + 0.5);
    float p = clamp(u.transitionProgress, 0.0, 1.0);
    bool incoming = u.transitionIncoming > 0.5;
    float2 dir = float2(u.transitionDirX, u.transitionDirY);
    if (kind == kTransitionZoom) {
        // Outgoing pushes toward the viewer, incoming arrives from behind.
        float z = incoming ? mix(0.75, 1.0, p) : mix(1.0, 1.25, p);
        pos = anchor + (pos - anchor) * z;
    } else if (kind == kTransitionPush) {
        // Both move: the outgoing leaves along `dir`, the incoming arrives
        // from the opposite edge and lands exactly at p = 1.
        pos += dir * canvas * (incoming ? (p - 1.0) : p);
    } else if (kind == kTransitionSlide) {
        // Only the incoming moves; the outgoing stays put underneath.
        if (incoming) {
            pos += dir * canvas * (p - 1.0);
        }
    }

    Varyings out;
    out.position = float4(pos.x / canvas.x * 2.0 - 1.0,
                          1.0 - pos.y / canvas.y * 2.0, 0.0, 1.0);
    out.uv = u.hideBound > 2.5 ? local : samplePx / srcSize;
    out.local = local;
    return out;
}

// The missing-media slate: a dark plate with diagonal stripes, generated
// here so no asset ships with the app and a relink-pending clip still has
// something recognisable on the canvas.
static inline float3 slateColor(float2 px) {
    float stripe = fract((px.x + px.y) / 48.0);
    float3 plate = float3(0.10, 0.11, 0.13);
    float3 bar = float3(0.19, 0.20, 0.24);
    return stripe < 0.5 ? plate : bar;
}

// Signed distance to a rounded rectangle centred at the origin.
static inline float roundedBoxDistance(float2 p, float2 halfSize, float radius) {
    float2 q = abs(p) - halfSize + radius;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}

// MARK: - HLG (spec §11 HD-2, HD-13)

// The transfer pair and the inverse lift an HLG project's grade, chroma key
// and matte resolve read, declared above them; step 0's HLG arms use them too.
// ITU-R BT.2100, the HLG OETF's constants: a, b = 1 − 4a, c = 0.5 − a·ln(4a).
constant float kHlgA = 0.17883277;
constant float kHlgB = 0.28466892;
constant float kHlgC = 0.55991073;
// Luminance weights: BT.2020's (HLG's Ys, BT.2100, and an HLG project's
// grade, HD-13 (g)) and BT.709's (the lift).
constant float3 kLuma2020 = float3(0.2627, 0.6780, 0.0593);
constant float3 kLuma709 = float3(0.2126, 0.7152, 0.0722);
// Linear BT.2020 → linear BT.709, derived from the published primaries and
// D65 (`InputConversions.toBT709(from: .bt2020)`'s numbers), column-major.
constant float3x3 kBT2020ToBT709 = float3x3(
    float3(1.6604910021, -0.1245504745, -0.0181507634),
    float3(-0.5876411388, 1.1328998971, -0.1005788980),
    float3(-0.0728498633, -0.0083494226, 1.1187296614));
// The inverse lift's four numbers (`InputConversions`): BT.2100's nominal
// system gamma, HLG's nominal peak over SDR white (1000/203, BT.2408), Core
// Media 709's γ (`curv` 502/256) and the slope limit Core Graphics draws it
// with (16: its decode is max(s/16, s^γ), measured in H-2).
constant float kHlgNominalGamma = 1.2;
constant float kHlgPeakOverSDRWhite = 1000.0 / 203.0;
constant float kCoreMedia709Gamma = 502.0 / 256.0;
constant float kCoreMedia709Toe = 16.0;

// The HLG inverse OETF (BT.2100): signal → scene light, 0…1 at nominal peak.
// Floored at 0, never capped: a signal above 1 keeps rising.
static float3 hlgInverseOETF(float3 signal) {
    float3 v = max(signal, 0.0);
    float3 low = v * v / 3.0;
    float3 high = (exp((v - kHlgC) / kHlgA) + kHlgB) / 12.0;
    return select(high, low, v <= 0.5);
}

// The HLG OETF (BT.2100): scene light, floored at 0, → signal; 1 at 1.
static float3 hlgOETF(float3 light) {
    float3 e = max(light, 0.0);
    float3 low = sqrt(3.0 * e);
    float3 high = kHlgA * log(max(12.0 * e - kHlgB, 1e-6)) + kHlgC;
    return select(high, low, e <= 1.0 / 12.0);
}

// HD-3's lift undone (spec §11 HD-13 (h)), `InputConversions.unliftSDR`'s
// twin: the inverse OETF, the OOTF (γ 1.2 on BT.2020 luminance), × 1000/203,
// BT.2020 → BT.709 and Core Media 709's γ encode with its toe — the Rec. 709
// colour a lifted SDR value came from, unclamped above 1.
static inline float3 hlgUnliftSDR(float3 hlg) {
    float3 scene = hlgInverseOETF(hlg);
    float ys = dot(scene, kLuma2020);
    float3 display = ys > 0.0 ? scene * pow(ys, kHlgNominalGamma - 1.0) : float3(0.0);
    float3 linear = kBT2020ToBT709 * (display * kHlgPeakOverSDRWhite);
    float3 l = max(linear, 0.0);
    return min(l * kCoreMedia709Toe, pow(l, 1.0 / kCoreMedia709Gamma));
}

// Step 0's gamut lift and shoulder (GR-15), declared here, above the key that
// reads through them (`keyReadSDR`); step 0's arms and the output pass use
// them too.
// The gamut lift: a colour with a negative channel (outside Rec. 709) moves
// toward its BT.709 luminance until its lowest channel is 0 — black when its
// luminance is not positive. Every channel's distance from the luminance is
// scaled alike, so its hue in linear opponent space is kept.
static float3 inputLift(float3 l) {
    float low = min(l.r, min(l.g, l.b));
    if (low >= 0.0) {
        return l;
    }
    float y = dot(l, kLuma709);
    return y <= 0.0 ? float3(0.0) : y + (l - y) * (y / (y - low));
}

// The shoulder, on the largest channel m: unchanged up to the knee, then an
// extended Reinhard roll-off reaching 1 at `white` (and 1 above it), every
// channel scaled by the same S(m)/m so the colour's hue is kept.
static float3 inputShoulder(float3 l, float knee, float white) {
    float m = max(l.r, max(l.g, l.b));
    if (m <= knee) {
        return l;
    }
    float s = 1.0;
    if (m < white) {
        float t = (m - knee) / (1.0 - knee);
        float tw = (white - knee) / (1.0 - knee);
        s = knee + (1.0 - knee) * t * (1.0 + t / (tw * tw)) / (1.0 + t);
    }
    return l * (s / m);
}

// GR-15's HDR→SDR numbers the key's reading uses (spec §11 HD-19 (c)), twins
// of `InputConversions`' `hlgSystemGamma`, `hlgGain`, `shoulderKnee`,
// `hlgWhite` and `displayGamma` (step 0 has them in its uniform block); and
// the camera-log reading's (HD-20 (a)), twins of `logMidGrey` and
// `hlgLogGrey`.
constant float kKeyHlgSystemGamma = 0.96;
constant float kKeyHlgGain = 1.07;
constant float kKeyShoulderKnee = 0.39;
constant float kKeyHlgWhite = 1.07;
constant float kKeyDisplayGamma = 2.4;
constant float kKeyLogMidGrey = 0.42;
constant float kKeyHlgLogGrey = 0.38;

// The SDR colour an SDR project shows for an HLG project's working colour
// (spec §11 HD-19 (c), `KeyReading.sdr`'s twin), unclamped: `reading` 1 is
// GR-15's HLG arm over BT.2020 (its OOTF shape with Frame Job's system gamma
// and gain); 2 a camera-log source's scene light (HD-13 (e)'s reflection ×
// 0.38²/3/0.18) × the SDR arm's exposure over it, 3·0.42^2.4/0.38², through
// GR-16's arm, its shoulder reaching 1 at 64·0.42^2.4 (spec §11 HD-20 (a));
// ≤ −1 the PQ source's display light (the inverse OETF, BT.2100's OOTF γ 1.2,
// × 1000/203) through GR-15's PQ arm, its shoulder reaching 1 at −reading.
// Then BT.2020 → BT.709, the gamut lift, the shoulder and the encode.
static inline float3 keyReadSDR(float3 hlg, float reading) {
    float3 e = hlgInverseOETF(hlg);
    float ys = dot(e, kLuma2020);
    float3 light;
    float white;
    if (reading > 0.0) {
        if (reading > 1.5) {
            float m = pow(kKeyLogMidGrey, kKeyDisplayGamma);
            light = e * (3.0 * m / (kKeyHlgLogGrey * kKeyHlgLogGrey));
            white = 64.0 * m;
        } else {
            light = ys > 1e-6 ? kKeyHlgGain * e * pow(ys, kKeyHlgSystemGamma - 1.0) : float3(0.0);
            white = kKeyHlgWhite;
        }
    } else {
        float3 display = ys > 0.0 ? e * pow(ys, kHlgNominalGamma - 1.0) : float3(0.0);
        light = display * kHlgPeakOverSDRWhite;
        white = -reading;
    }
    float3 l = inputShoulder(inputLift(kBT2020ToBT709 * light), kKeyShoulderKnee, white);
    return pow(max(l, 0.0), 1.0 / kKeyDisplayGamma);
}

// MARK: - Hue (spec §11 GR-13, GR-32, GR-33)

// The fully saturated hue `degrees` (the textbook HSV ramp) less its own
// luma by `w` (Rec. 709's; BT.2020's in an HLG project's grade, spec §11
// HD-13 (g)): a push towards that hue that moves no brightness.
static inline float3 lookHueChroma(float degrees, float3 w) {
    float3 full = saturate(abs(fmod(degrees / 60.0 + float3(0.0, 4.0, 2.0), 6.0) - 3.0) - 1.0);
    return full - dot(full, w);
}

// The HSV hue of an encoded, saturated colour in degrees, [0, 360), 0 when
// it has no chroma (spec §11 GR-13's formula, one helper for the qualifier,
// the hue curves and Color's Hue): `mx` its largest channel, `chroma`
// max − min. Step 3's Color Hue passes an unclamped colour (GR-33); the
// formula holds for any colour with chroma > 0.
static inline float hsvHue(float3 c, float mx, float chroma) {
    float hue = 0.0;
    if (chroma > 0.0) {
        if (mx == c.r) {
            hue = 60.0 * fmod((c.g - c.b) / chroma + 6.0, 6.0);
        } else if (mx == c.g) {
            hue = 60.0 * ((c.b - c.r) / chroma + 2.0);
        } else {
            hue = 60.0 * ((c.r - c.g) / chroma + 4.0);
        }
    }
    return hue;
}

// Hue vs Hue's turn (spec §11 GR-32): an HSV-hue move of `degrees` in the
// curve's direction (+ is red → yellow → green), keeping Rec. 709 luma. The
// colour's own chroma Cr (max − min) along the fully saturated hue
// `hue + degrees` less its luma (`lookHueChroma`), added to its luma Y; k,
// the largest value in [0, 1] keeping every channel inside [min(0, min rgb),
// max(1, max rgb)], gives up chroma (toward the same-luma grey, which keeps
// the hue) only where the turned colour at that luma would leave the range.
// Color's Hue (step 3) calls it too, its degrees wrapped into [0, 360) and
// with no chroma guard (spec §11 GR-33). `w` the luma weights it keeps
// (BT.2020's in an HLG project, spec §11 HD-13 (g)).
static inline float3 gradeHueShift(float3 rgb, float hue, float degrees, float3 w) {
    float y = dot(rgb, w);
    float mx = max(rgb.r, max(rgb.g, rgb.b));
    float mn = min(rgb.r, min(rgb.g, rgb.b));
    float3 d = (mx - mn) * lookHueChroma(fmod(hue + degrees + 360.0, 360.0), w);
    float lo = min(0.0, mn);
    float hi = max(1.0, mx);
    float k = 1.0;
    for (int i = 0; i < 3; ++i) {
        if (d[i] > 0.0) {
            k = min(k, (hi - y) / d[i]);
        } else if (d[i] < 0.0) {
            k = min(k, (lo - y) / d[i]);
        }
    }
    return y + max(k, 0.0) * d;
}

// MARK: - The M3 effect helpers

/// One texture read expressed in the layer's own terms: straight (not
/// premultiplied) colour with the chroma key and the colour adjust already
/// applied, plus the alpha the key left behind.
///
/// It exists so that a filter which gathers neighbours gathers the SAME KIND
/// of pixel as the centre one. Every stage inside it is either affine in rgb
/// (brightness, contrast, saturation) or a continuous function of the
/// sampled colour (the spill, and the hue turn, spec §11 GR-33), which is
/// what makes the blur below exact rather than approximate — see the
/// order-of-operations note.
struct LayerSample {
    float3 rgb;
    float alpha;
};

/// The grade's luma weights for a block's `hlgOutput` flag: Rec. 709's, and
/// BT.2020's in an HLG project (spec §11 HD-13 (g)).
static inline float3 gradeWeights(float hlgOutput) {
    return hlgOutput > 0.5 ? kLuma2020 : float3(0.2126, 0.7152, 0.0722);
}

/// The chroma key and the colour adjust, on straight colour. Split from the
/// sample below so the missing-media slate goes through exactly the same
/// grade it always has — it is generated colour, not sampled, but a brightness
/// edit that stopped showing on a relink-pending clip would be a change nobody
/// asked for.
static inline LayerSample gradeSample(float3 rgb, float alpha,
                                      constant LayerUniforms &u) {
    // The luma weights: Rec. 709's, BT.2020's in an HLG project (spec §11
    // HD-13 (g)).
    float3 w = gradeWeights(u.hlgOutput);
    // Chroma key (M3): distance from the key colour opens a soft hole, then
    // the spill control pulls the remaining fringe toward its own luma. In
    // an HLG project the distance reads the working colour as an SDR project
    // shows it against the stored key: GR-15's HDR→SDR arm for an HLG or PQ
    // source and GR-16's for a camera-log one (`keyReading`, spec §11 HD-19
    // (c), HD-20 (a)), the inverse lift for every other layer (HD-13 (h)).
    if (u.chromaEnabled > 0.5) {
        float3 key = float3(u.chromaKeyR, u.chromaKeyG, u.chromaKeyB);
        float d = distance(u.hlgOutput > 0.5 ? saturate(u.keyReading != 0.0
            ? keyReadSDR(rgb, u.keyReading) : hlgUnliftSDR(rgb)) : rgb, key);
        float keyed = smoothstep(u.chromaTolerance,
                                 u.chromaTolerance + max(u.chromaSoftness, 1e-4), d);
        alpha *= keyed;
        float keyLuma = dot(rgb, w);
        rgb = mix(rgb, float3(keyLuma), u.chromaSpill * (1.0 - keyed));
    }

    rgb += u.brightness;
    rgb = (rgb - 0.5) * (1.0 + u.contrast) + 0.5;
    float luma = dot(rgb, w);
    rgb = mix(float3(luma), rgb, 1.0 + u.saturation);
    if (abs(u.hue) > 1e-4) {
        // Color's Hue (spec §11 GR-33): GR-32's exact HSV-hue shift, + red →
        // yellow → green, Rec. 709 luma kept. The degrees are wrapped into
        // [0, 360) first, since `lookHueChroma`'s `fmod` keeps a negative
        // sign; the hue is read once from the colour as the saturation leaves
        // it, unclamped, and there is no chroma guard (a constant turn tints
        // nothing, and a grey comes back as its luma).
        float degrees = u.hue * (180.0 / M_PI_F);
        float turn = degrees - 360.0 * floor(degrees / 360.0);
        float mx = max(rgb.r, max(rgb.g, rgb.b));
        float chroma = mx - min(rgb.r, min(rgb.g, rgb.b));
        rgb = gradeHueShift(rgb, hsvHue(rgb, mx, chroma), turn, w);
    }

    LayerSample out;
    out.rgb = rgb;
    out.alpha = alpha;
    return out;
}

/// One straight colour `c` at alpha `ca` over straight `rgb` at `alpha`, in place:
/// a′ = ca + a(1 − ca), rgb′ = (c·ca + rgb·a(1 − ca)) / max(a′, 1e-4).
static inline void cursorOver(thread float3 &rgb, thread float &alpha, float3 c, float ca) {
    float a = ca + alpha * (1.0 - ca);
    rgb = (c * ca + rgb * alpha * (1.0 - ca)) / max(a, 1e-4);
    alpha = a;
}

/// The recorded cursor and its click ripples over one source texel (spec §11
/// CU-33), at `px` in SOURCE display pixels — `uv × (sourceWidth,
/// sourceHeight)`, before `orientedUV`, so a cursor file's movie pixels are
/// read unrotated. Ripples first, oldest first: a ring of radius
/// R·(1 − (1 − phase)²), width R/8, a 1-px antialiased edge, alpha
/// `rippleA × (1 − phase)`. Then the sprite, PREMULTIPLIED, × `cursorOpacity`,
/// sampled with the layer's sampler inside its rect and nothing outside it.
/// With `cursorSamples` 2 or more (spec §11 CU-117 (f)) the sprite is the mean
/// of min(n, 16) premultiplied samples at origins cursorXY + travel·(k + 0.5)/n,
/// each zero outside its own rect, composited as the one sprite is.
static inline void compositeCursor(thread float3 &rgb, thread float &alpha, float2 px,
                                   texture2d<float> cursor, sampler samp,
                                   constant LayerUniforms &u) {
    int count = int(u.rippleCount + 0.5);
    float radius = u.rippleRadius;
    float3 ring = float3(u.rippleR, u.rippleG, u.rippleB);
    float3 ripples[4] = {
        float3(u.ripple0X, u.ripple0Y, u.ripple0Phase),
        float3(u.ripple1X, u.ripple1Y, u.ripple1Phase),
        float3(u.ripple2X, u.ripple2Y, u.ripple2Phase),
        float3(u.ripple3X, u.ripple3Y, u.ripple3Phase)
    };
    for (int i = 0; i < 4; ++i) {
        if (i >= count) { break; }
        float phase = saturate(ripples[i].z);
        float r = radius * (1.0 - (1.0 - phase) * (1.0 - phase));
        float d = distance(px, ripples[i].xy);
        float cover = saturate(radius / 16.0 + 0.5 - abs(d - r));
        float ca = u.rippleA * (1.0 - phase) * cover;
        if (ca > 0.0) { cursorOver(rgb, alpha, ring, ca); }
    }
    if (u.cursorOpacity > 0.0 && u.cursorW > 0.0 && u.cursorH > 0.0) {
        if (u.cursorSamples < 1.5) {
            float2 local = (px - float2(u.cursorX, u.cursorY)) / float2(u.cursorW, u.cursorH);
            if (all(local >= 0.0) && all(local < 1.0)) {
                float4 s = saturate(cursor.sample(samp, local));
                float sa = s.a * u.cursorOpacity;
                float a = sa + alpha * (1.0 - sa);
                rgb = (s.rgb * u.cursorOpacity + rgb * alpha * (1.0 - sa)) / max(a, 1e-4);
                alpha = a;
            }
        } else {
            int n = min(int(u.cursorSamples + 0.5), 16);
            float2 size = float2(u.cursorW, u.cursorH);
            float2 travel = float2(u.cursorTravelX, u.cursorTravelY);
            float4 s = float4(0.0);
            for (int k = 0; k < n; ++k) {
                float2 origin = float2(u.cursorX, u.cursorY)
                    + travel * ((float(k) + 0.5) / float(n));
                float2 local = (px - origin) / size;
                if (all(local >= 0.0) && all(local < 1.0)) {
                    s += saturate(cursor.sample(samp, local));
                }
            }
            s /= float(n);
            float sa = s.a * u.cursorOpacity;
            float a = sa + alpha * (1.0 - sa);
            rgb = (s.rgb * u.cursorOpacity + rgb * alpha * (1.0 - sa)) / max(a, 1e-4);
            alpha = a;
        }
    }
}

/// A coded-texture uv back to display uv: `orientedUV`'s inverse.
static inline float2 displayUV(float2 t, float quarterTurns, float mirrored) {
    float2 s = t;
    if (mirrored > 0.5) {
        s.x = 1.0 - s.x;
    }
    int q = int(quarterTurns + 0.5);
    if (q == 1) {
        return float2(1.0 - s.y, s.x);
    } else if (q == 2) {
        return float2(1.0 - s.x, 1.0 - s.y);
    } else if (q == 3) {
        return float2(s.y, 1.0 - s.x);
    }
    return s;
}

/// Whether a sample at display px `px` can read a texel the cursor covers: within 2 px of the
/// sprite's rect or of a ripple's ring. The 2 px margin covers `cursorFootprint`'s reach of
/// ±1 texel only while one texel is at most 2 display px, which holds while the bound texture
/// is the source's display size (`sourceWidth` × `sourceHeight`), as every source is today; a
/// texture bound smaller than that would need the margin scaled by the ratio.
/// A travelling sprite (`cursorSamples` 2 or more, spec §11 CU-117 (f)) is near
/// anywhere in the box spanning both ends; below that the travel reads as 0, so
/// the test is the one-rect test it always was.
static inline bool nearCursor(float2 px, constant LayerUniforms &u) {
    float2 travel = u.cursorSamples > 1.5
        ? float2(u.cursorTravelX, u.cursorTravelY) : float2(0.0);
    if (u.cursorOpacity > 0.0 && px.x > u.cursorX + min(travel.x, 0.0) - 2.0
        && px.y > u.cursorY + min(travel.y, 0.0) - 2.0
        && px.x < u.cursorX + u.cursorW + max(travel.x, 0.0) + 2.0
        && px.y < u.cursorY + u.cursorH + max(travel.y, 0.0) + 2.0) {
        return true;
    }
    if (u.rippleCount < 0.5) {
        return false;
    }
    float reach = u.rippleRadius * (1.0 + 1.0 / 16.0) + 2.0;
    return distance(px, float2(u.ripple0X, u.ripple0Y)) < reach
        || (u.rippleCount > 1.5 && distance(px, float2(u.ripple1X, u.ripple1Y)) < reach)
        || (u.rippleCount > 2.5 && distance(px, float2(u.ripple2X, u.ripple2Y)) < reach)
        || (u.rippleCount > 3.5 && distance(px, float2(u.ripple3X, u.ripple3Y)) < reach);
}

/// The cursor composited per source texel over the bilinear footprint of coded uv `coded`
/// (see `layerSample`): the four texels, each read at its centre with the cursor laid over
/// it there, weighted as the sampler weights them; in the texture's own representation.
///
/// `bound` leaves the cursor out of what a region hides (spec §11 WF-6), its ripples with it: 1
/// weights them by 1 − the cover the winning region put on that texel (`hidden.r`), 2 by
/// 1 − the cover a winning Pixelate region did (`hidden.g`). 0 is the cursor whole.
static inline float4 cursorFootprint(texture2d<float> source, sampler samp, float2 coded,
                                     constant LayerUniforms &u, texture2d<float> cursor,
                                     texture2d<float> hidden, float bound) {
    float2 srcPx = float2(u.sourceWidth, u.sourceHeight);
    float2 size = float2(source.get_width(), source.get_height());
    float2 tc = coded * size - 0.5;
    float2 base = floor(tc);
    float2 f = tc - base;
    float4 sum = float4(0.0);
    #pragma nounroll  // one copy of the composite, not four: every fragment carries this code
    for (int i = 0; i < 4; ++i) {
        float2 corner = float2(i & 1, i >> 1);
        float2 centre = (base + corner + 0.5) / size;
        float4 t = saturate(source.sample(samp, centre));
        float3 c = u.premultiplied > 0.5 ? t.rgb / max(t.a, 1e-4) : t.rgb;
        float a = t.a;
        compositeCursor(c, a, displayUV(centre, u.sourceQuarterTurns, u.sourceMirrored) * srcPx,
                        cursor, samp, u);
        if (bound > 0.5) {
            float2 covers = hidden.sample(samp, centre).rg;
            float cover = bound > 1.5 ? covers.g : covers.r;
            if (cover > 0.0) {
                float3 bare = u.premultiplied > 0.5 ? t.rgb : t.rgb * t.a;
                float kept = mix(a, t.a, cover);
                c = mix(c * a, bare, cover) / max(kept, 1e-4);
                a = kept;
            }
        }
        float2 w2 = mix(1.0 - f, f, corner);
        sum += (w2.x * w2.y) * (u.premultiplied > 0.5 ? float4(c * a, a) : float4(c, a));
    }
    return sum;
}

/// One graded sample of the layer's picture at display uv `uv`. `hidden` and `bound` are
/// `cursorFootprint`'s: how much of the cursor a region leaves out of this sample.
static inline LayerSample layerSample(texture2d<float> source, sampler samp,
                                      float2 uv, constant LayerUniforms &u,
                                      texture2d<float> cursor, texture2d<float> hidden,
                                      float bound) {
    float2 coded = orientedUV(uv, u.sourceQuarterTurns, u.sourceMirrored);
    // Clamped to [0, 1]: a 16-bit-float source can arrive outside it, and
    // every stage below assumes encoded values (spec §11 PR-1).
    // The cursor is part of the picture the grade reads (spec §11 CU-33),
    // composited PER SOURCE TEXEL (`cursorFootprint`) for a sample near it,
    // so a sample between texels (a zoom, a blur's tap, a region's
    // re-sample) reads what it would read from a pointer burned into the
    // picture. Away from the cursor the one sample is that same read.
    float4 texel = u.cursorEnabled > 0.5
            && nearCursor(uv * float2(u.sourceWidth, u.sourceHeight), u)
        ? cursorFootprint(source, samp, coded, u, cursor, hidden, bound)
        : saturate(source.sample(samp, coded));
    // Text, shape and image textures arrive PREMULTIPLIED (that is what
    // LayerRenderers hands over, and what this stage outputs); a video frame
    // is premultiplied only when its buffer is labelled so, and straight
    // otherwise (spec §11 G-35 (b)). Every effect wants straight colour, so
    // undo the premultiply here and redo it once at the end of the fragment.
    float3 rgb = u.premultiplied > 0.5 ? texel.rgb / max(texel.a, 1e-4) : texel.rgb;
    return gradeSample(rgb, texel.a, u);
}

/// The same with the cursor whole.
static inline LayerSample layerSample(texture2d<float> source, sampler samp,
                                      float2 uv, constant LayerUniforms &u,
                                      texture2d<float> cursor) {
    return layerSample(source, samp, uv, u, cursor, source, 0.0);
}

/// The three neighbourhood filters, folded out of the slot loop into one
/// description of how the layer is to be sampled. See the order-of-operations
/// note for why they cannot run in slot order.
struct FilterPlan {
    float blurRadius;   // source px; 0 = no gather at all
    float sharpen;      // unsharp gain; 0 = no cross taps
    float block;        // pixelation block side in source px; ≤ 1 = none
    // Whether any slot holds one of the four PER-PIXEL filters. Every field
    // of this struct comes from the constant buffer and is therefore uniform
    // across the draw, so this flag is what turns "four empty slots" into a
    // branch not taken rather than four comparisons per fragment.
    float hasPoint;
};

/// Slot `i` as (kind code, amount). Metal cannot index a struct's fields, and
/// the four slots are scalars by the layout contract, so the switch is what
/// there is — it unrolls to nothing at all when the slots are empty.
static inline float2 filterSlot(constant LayerUniforms &u, int i) {
    if (i == 0) { return float2(u.filterKind0, u.filterAmount0); }
    if (i == 1) { return float2(u.filterKind1, u.filterAmount1); }
    if (i == 2) { return float2(u.filterKind2, u.filterAmount2); }
    return float2(u.filterKind3, u.filterAmount3);
}

static inline FilterPlan filterPlan(constant LayerUniforms &u) {
    FilterPlan plan;
    plan.blurRadius = 0.0;
    plan.sharpen = 0.0;
    plan.block = 0.0;
    plan.hasPoint = 0.0;
    // One test for "no filters at all", ahead of the slot walk. Kind codes are
    // never negative and 0 means an empty slot, so the sum is below a half
    // exactly when all four are empty. This is the fast path a layer with no
    // filters takes, and it is here because it was measured: the walk below is
    // four comparisons and a `sqrt` branch per slot, and leaving it
    // unconditional cost a full-bleed 1080p layer with no filters about a
    // tenth of a millisecond it had never paid before.
    if (u.filterKind0 + u.filterKind1 + u.filterKind2 + u.filterKind3 < 0.5) {
        return plan;
    }
    for (int i = 0; i < 4; ++i) {
        float2 slot = filterSlot(u, i);
        int kind = int(slot.x + 0.5);
        float amount = clamp(slot.y, 0.0, 1.0);
        if (kind == kFilterBlur) {
            // Two blurs in a row are one wider blur: Gaussians compose by
            // adding their variances, so the radii add in quadrature.
            float r = amount * kBlurMaxRadius;
            plan.blurRadius = sqrt(plan.blurRadius * plan.blurRadius + r * r);
        } else if (kind == kFilterSharpen) {
            plan.sharpen += amount * kSharpenMaxGain;
        } else if (kind == kFilterPixelate) {
            // Two pixelations are the coarser of the two: quantizing an
            // already-quantized grid to a finer one changes nothing.
            plan.block = max(plan.block, mix(1.0, kPixelateMaxBlock, amount));
        } else if (kind != kFilterNone) {
            plan.hasPoint = 1.0;
        }
    }
    return plan;
}

/// The blur's tap ring, in units of the blur radius: a hexagon at half the
/// radius and a second at the full radius, turned 30° off it.
///
/// TWELVE taps plus the centre is the budget, and it is a budget: measured at
/// 0.45 ms on a full-bleed 1080p layer, against the 8 ms the spec gives the
/// whole compositor — room for the rest of a layer stack, and not much room
/// for a wider kernel. A 5 × 5 grid (25 taps) would roughly double that for a
/// blur nobody would tell apart; a 3 × 3 grid (9) is cheaper but breaks into
/// nine visible copies of the picture as soon as the radius passes a few
/// pixels, which at `kBlurMaxRadius` = 24 it certainly does. Two staggered
/// rings is the arrangement that spends the taps on ANGLES instead of on a
/// grid, so what a large radius degrades into is a slight radial ripple
/// rather than ghosting. The tap count is fixed: four blur filters at once
/// cost the same thirteen taps as one, because `filterPlan` has already
/// added their radii together.
constant float2 kBlurRing[12] = {
    float2( 0.500,  0.000), float2( 0.250,  0.433), float2(-0.250,  0.433),
    float2(-0.500,  0.000), float2(-0.250, -0.433), float2( 0.250, -0.433),
    float2( 0.866,  0.500), float2( 0.000,  1.000), float2(-0.866,  0.500),
    float2(-0.866, -0.500), float2( 0.000, -1.000), float2( 0.866, -0.500)
};

static inline LayerSample gatherBlur(texture2d<float> source, sampler samp,
                                     float2 uv, float2 srcSize, float radius,
                                     constant LayerUniforms &u, texture2d<float> cursor,
                                     texture2d<float> hidden, float bound) {
    // Weights: 4 at the centre, 2 on the inner ring, 1 on the outer — a
    // coarse radial Gaussian summing to 22.
    float2 reach = radius / srcSize;
    LayerSample centre = layerSample(source, samp, uv, u, cursor, hidden, bound);
    // Accumulated PREMULTIPLIED and divided back out at the end. That is the
    // only way to average across an alpha edge: the straight colour of a
    // fully transparent texel is meaningless (it was divided by nothing), and
    // averaging it in would bleed black into every soft edge of a text layer.
    float3 rgb = centre.rgb * centre.alpha * 4.0;
    float alpha = centre.alpha * 4.0;
    for (int i = 0; i < 12; ++i) {
        float weight = i < 6 ? 2.0 : 1.0;
        LayerSample tap = layerSample(source, samp, uv + kBlurRing[i] * reach, u, cursor,
                                      hidden, bound);
        rgb += tap.rgb * tap.alpha * weight;
        alpha += tap.alpha * weight;
    }
    LayerSample out;
    out.alpha = alpha / 22.0;
    out.rgb = rgb / max(alpha, 1e-4);
    return out;
}

/// One of the four PER-PIXEL filters. The three neighbourhood ones are not
/// here — `filterPlan` took them — and reach this function as `kFilterNone`
/// would: unmatched, returning the colour untouched.
static inline float3 pointFilter(int kind, float amount, float3 rgb, float2 local) {
    if (kind == kFilterSepia) {
        // The photographic sepia matrix, mixed in by `amount` so the slider
        // runs from the original picture to the full tone.
        float3 toned = float3(dot(rgb, float3(0.393, 0.769, 0.189)),
                              dot(rgb, float3(0.349, 0.686, 0.168)),
                              dot(rgb, float3(0.272, 0.534, 0.131)));
        return mix(rgb, toned, amount);
    }
    if (kind == kFilterNoir) {
        // Not a plain desaturate — that is what `saturation: -1` already is,
        // and a filter that duplicated a colour control would not earn its
        // slot. Noir is monochrome plus contrast, so the luma goes through an
        // S-curve about mid grey before it is mixed back in.
        float luma = dot(rgb, float3(0.2126, 0.7152, 0.0722));
        float pushed = clamp((luma - 0.5) * 1.35 + 0.5, 0.0, 1.0);
        return mix(rgb, float3(pushed), amount);
    }
    if (kind == kFilterVignette) {
        // Radial darkening in the CROPPED rectangle's own 0…1 space, so the
        // fall-off is an ellipse that matches the layer's aspect ratio rather
        // than a circle that would leave a wide layer's corners untouched.
        // √2 puts the corner at exactly 1.
        float2 d = (local - 0.5) * 2.0;
        float r = length(d) * 0.70710678;
        return rgb * (1.0 - smoothstep(0.45, 1.0, r) * amount);
    }
    if (kind == kFilterInvert) {
        return mix(rgb, 1.0 - rgb, amount);
    }
    return rgb;
}

/// A rect-or-ellipse region as a 0…1 mask in the layer's own source pixels: 1
/// well inside the region, 0 well outside, `feather` pixels of ramp across the
/// edge. `rel` is the fragment's offset from the region's centre.
///
/// EVERY region-shaped effect on a layer comes through here — the spotlight's
/// dim, the spotlight's lens and each obscured region — because they are all
/// the same box in the same frame, and one distance field means a region of
/// one kind and a region of the other with the same numbers cover exactly the
/// same pixels. `halfSize`, `shape` and `feather` are all PARAMETERS rather
/// than reads off the block: the caller is the only one that knows which
/// slot's numbers it wants, and the spotlight's dim and lens want different
/// ramps from the same box — see the zoom, which argues why.
static inline float regionMask(float2 rel, float2 halfSize, float shape, float feather) {
    float d;
    if (shape > 0.5) {
        // Ellipse. |p / halfSize| − 1 is zero on the boundary but is not a
        // distance — along the long axis it is off by the aspect ratio, which
        // would make the feather band that much wider there. Dividing by its
        // own gradient turns it into one: exact for a circle, and accurate to
        // a fraction of a pixel near the edge of an ellipse, which is where
        // the dim's feather reads it. Far from the boundary — which only the
        // zoom's wider ramp reaches — the level sets go slightly boxy, and all
        // that decides there is how the magnification tapers.
        float2 q = rel / halfSize;
        float r = length(q);
        float2 grad = q / halfSize;
        d = r > 1e-4 ? (r - 1.0) * r / max(length(grad), 1e-6)
                     : -min(halfSize.x, halfSize.y);
    } else {
        float2 e = abs(rel) - halfSize;
        d = length(max(e, 0.0)) + min(max(e.x, e.y), 0.0);
    }
    return clamp(0.5 - d / max(feather, 1e-3), 0.0, 1.0);
}

/// Step (1)'s lens at `localPx`, for a zoom above 1.0001: the factor its offset from the
/// spotlight's centre is multiplied by to find where the picture is read from.
static inline float lensFactor(constant LayerUniforms &u, float2 localPx, float2 cropped) {
    float2 centre = cropped * 0.5 + float2(u.spotX, u.spotY);
    float2 halfSize = max(float2(u.spotW, u.spotH) * 0.5, float2(1e-3));
    float zoom = clamp(u.spotZoom, 1.0, 8.0);
    // Pull the sampling point toward the region's centre by 1/zoom,
    // faded in across the edge rather than switched. A hard switch
    // would TEAR the picture along the boundary — the pixel just
    // inside and the pixel just outside would come from places `zoom`
    // apart — whereas blending the factor keeps the map continuous,
    // and monotone in |r| (the factor only ever grows as the mask
    // falls), so the region magnifies without the coordinate folding
    // back on itself.
    //
    // The lens gets its OWN ramp, at least as wide as the distance the
    // magnification has to travel. Blending across a NARROW band
    // instead means the sampling point sweeps most of the way from
    // 1/zoom to 1 within a few pixels, and the picture bunches into a
    // hard bright ring at the region's edge — visible on any content
    // with a line in it, and the first thing anyone would report. The
    // width below bounds that stretch at about 1.5×, which reads as a
    // loupe. It makes the lens edge softer than the LIGHT edge, and
    // that is the intended difference: `feather` says how sharply the
    // light falls off, and the two are not the same question.
    float ramp = max(u.spotFeather,
                     max(halfSize.x, halfSize.y) * (1.0 - 1.0 / zoom));
    float lens = regionMask(localPx - centre, halfSize, u.spotShape, ramp);
    return mix(1.0, 1.0 / zoom, lens);
}

/// `lensFactor`'s map run backwards (spec §11 WF-6): the `localPx` that is drawn from
/// `shownPx`. The map moves a point along its ray to the spotlight's centre, by a factor that
/// only grows outward and by at most the zoom, so the answer is one place, at 1 to `zoom`
/// times `shownPx`'s distance, and 18 halvings find it. Called by `hidePlan` alone: the layer
/// fragments carry no search.
static inline float2 lensSource(constant LayerUniforms &u, float2 shownPx, float2 cropped) {
    float zoom = clamp(u.spotZoom, 1.0, 8.0);
    if (u.spotEnabled < 0.5 || zoom <= 1.0001 || lensFactor(u, shownPx, cropped) >= 1.0) {
        return shownPx;
    }
    float2 centre = cropped * 0.5 + float2(u.spotX, u.spotY);
    float2 ray = shownPx - centre;
    float near = 1.0, far = zoom;
    for (int i = 0; i < 18; ++i) {
        float t = 0.5 * (near + far);
        if (t * lensFactor(u, centre + ray * t, cropped) < 1.0) {
            near = t;
        } else {
            far = t;
        }
    }
    return centre + ray * (0.5 * (near + far));
}

/// One obscure slot, unpacked. A LOCAL struct, so it may hold `float2`s: the
/// layout contract binds the constant buffer and nothing else.
struct ObscureSlot {
    float shape;
    float kind;
    float feather;
    float amount;
    float2 centre;   // offset from the centre of the cropped rect, source px
    float2 size;
};

/// Slot `i`. The if-chain is `filterSlot`'s, for the same reason: Metal
/// cannot index a struct's fields, and the slots are scalars by the layout
/// contract. It unrolls to nothing when the slots are empty.
static inline ObscureSlot obscureSlot(constant LayerUniforms &u, int i) {
    ObscureSlot s;
    if (i == 0) {
        s.shape = u.obscure0Shape; s.kind = u.obscure0Kind;
        s.feather = u.obscure0Feather; s.amount = u.obscure0Amount;
        s.centre = float2(u.obscure0X, u.obscure0Y);
        s.size = float2(u.obscure0W, u.obscure0H);
    } else if (i == 1) {
        s.shape = u.obscure1Shape; s.kind = u.obscure1Kind;
        s.feather = u.obscure1Feather; s.amount = u.obscure1Amount;
        s.centre = float2(u.obscure1X, u.obscure1Y);
        s.size = float2(u.obscure1W, u.obscure1H);
    } else if (i == 2) {
        s.shape = u.obscure2Shape; s.kind = u.obscure2Kind;
        s.feather = u.obscure2Feather; s.amount = u.obscure2Amount;
        s.centre = float2(u.obscure2X, u.obscure2Y);
        s.size = float2(u.obscure2W, u.obscure2H);
    } else {
        s.shape = u.obscure3Shape; s.kind = u.obscure3Kind;
        s.feather = u.obscure3Feather; s.amount = u.obscure3Amount;
        s.centre = float2(u.obscure3X, u.obscure3Y);
        s.size = float2(u.obscure3W, u.obscure3H);
    }
    return s;
}

/// What the four regions ask of THIS fragment, folded into one blur and one
/// pixelation.
///
/// `blurRadius` and `block` are the strengths; `blurCover` and `pixelCover`
/// are how much of each to mix in, 0 outside every region of that kind and 1
/// well inside one. That split is the whole design: **the feather ramps the
/// MIX, never the strength**. A block size or a tap radius that varied across
/// the feather band would tear the grid into visible steps and swim as the
/// region moved; mixing two settled colours cannot, and it makes `feather`
/// mean for a region exactly what it means for the spotlight's dim.
///
/// Where two regions of ONE kind overlap, the one that hides MOST HERE wins per
/// fragment, whole: the slot with the greatest `strength × mask` gives both the
/// strength and the cover (spec §11 #724 (e)). Taking the strength from one and
/// the cover from another let the faint edge of a strong region thin out a
/// neighbour that hid fully, so adding a region uncovered what one hid. The
/// other blurs still add to the winner's radius in quadrature, each by its own
/// mask. Applying each region in slot order with its own sample would be up to
/// 52 taps for a picture nobody could tell from this one.
///
/// A slot at `amount` 0 has no strength, so it wins nothing and adds nothing:
/// the model documents it as "there but hides nothing". `strength × mask` is
/// also the shape of measure the fragment stage picks the winning KIND with, so
/// the two decisions are one idea in two places, and the price is the same: a
/// seam where the winner changes inside two feathered edges.
///
/// A region covers the fragment when it covers EITHER of two points (spec §11
/// #724): `localPx`, where the fragment is on the layer, and `shownPx`, where
/// the spotlight's lens reads its picture from. The first keeps the region
/// where it was put; the second keeps the lens from carrying what it hides out
/// from under it. Without a lens they are one point.
///
/// Which KIND is applied is the fragment stage's decision, not this one's: it
/// takes the greater of the two hidings and applies that one ALONE. Both are
/// planned here because the comparison needs both, and it costs one extra
/// sample path per fragment however many regions cover it.
struct ObscurePlan {
    float blurRadius;   // source px, the outer tap ring
    float blurCover;    // 0…1 mix factor for the blurred sample
    float block;        // source px, the pixelation's block side
    float pixelCover;   // 0…1 mix factor for the snapped sample
};

static inline ObscurePlan obscurePlan(constant LayerUniforms &u, float2 localPx,
                                      float2 shownPx, float2 cropped) {
    ObscurePlan plan;
    plan.blurRadius = 0.0;
    plan.blurCover = 0.0;
    plan.block = 0.0;
    plan.pixelCover = 0.0;
    // The greatest `strength × mask` of each kind so far. A pixelation's
    // strength is measured from 1 — `mix(1, kObscureMaxBlock, amount)` is the
    // block side and a block of ONE pixel is the identity — so that an amount
    // of 0 is a strength of 0 for both kinds. `blurOthers` sums, squared,
    // the blurs that did not win.
    float blurHidden = 0.0, blurOthers = 0.0;
    float blockHidden = 0.0;
    for (int i = 0; i < 4; ++i) {
        ObscureSlot slot = obscureSlot(u, i);
        int kind = int(slot.kind + 0.5);
        if (kind == kObscureNone) { continue; }
        // The region's frame, which is the spotlight's: its centre is an
        // offset in SOURCE pixels from the centre of the CROPPED rect, and
        // `localPx` is the fragment measured in exactly those pixels. The
        // layer's scale and rotation are the vertex stage's business, which
        // is what makes a region ride with its layer for free.
        float2 centre = cropped * 0.5 + slot.centre;
        float2 halfSize = max(slot.size * 0.5, float2(1e-3));
        float m = regionMask(localPx - centre, halfSize, slot.shape, slot.feather);
        if (any(shownPx != localPx)) {
            m = max(m, regionMask(shownPx - centre, halfSize, slot.shape, slot.feather));
        }
        if (m <= 0.0) { continue; }
        float amount = clamp(slot.amount, 0.0, 1.0);
        if (kind == kObscureBlur) {
            float r = amount * kObscureMaxBlur;
            if (r <= 0.0) { continue; }
            float hidden = r * m;
            if (hidden > blurHidden) {
                blurOthers += blurHidden * blurHidden;
                blurHidden = hidden;
                plan.blurRadius = r;
                plan.blurCover = m;
            } else {
                blurOthers += hidden * hidden;
            }
        } else if (kind == kObscurePixelate) {
            float b = mix(1.0, kObscureMaxBlock, amount) - 1.0;
            if (b <= 0.0) { continue; }
            if (b * m > blockHidden) {
                blockHidden = b * m;
                plan.block = b + 1.0;
                plan.pixelCover = m;
            }
        }
        // A code this shader does not know — a region out of some later
        // schema — hides nothing rather than guessing at a kind. It is the
        // reading a slot holding `kObscureNone` already gets.
    }
    if (blurOthers > 0.0) {
        plan.blurRadius = sqrt(plan.blurRadius * plan.blurRadius + blurOthers);
    }
    return plan;
}

/// The one kind that hides at a point, of the two an `ObscurePlan` holds.
struct ObscureWinner {
    float blur;    // 1 = the Blur wins, 0 = the Pixelate
    float cover;   // the winner's mix factor; 0 = nothing hides here
    float size;    // the winner's tap radius or block side, source px
};

/// WHICH KIND, decided once for a point. Each hiding is a
/// length in SOURCE pixels times the mix it would be applied at: a
/// block of side b destroys every detail smaller than b, a blur
/// whose outer tap ring sits at r spreads detail across a disc 2r
/// wide, and the mix is in the product because half of a strong
/// effect can hide less than all of a weak one.
///
/// The greater wins OUTRIGHT and the other is not applied at all:
/// running the two would let the second paint over what the first
/// hid. With the blur running second, a region at 5% blur dropped
/// over a full-strength pixelation used to put the face the blocks
/// had destroyed back on screen, softened by a pixel — adding a
/// region made the frame LESS hidden, which for this feature is the
/// one thing that must never happen. A tie goes to the pixelate,
/// which destroys where a blur only softens (`kObscureMaxBlur`'s
/// note says how soft). What it costs is a seam where the winner
/// changes inside an overlap of two FEATHERED regions of different
/// kinds; one sample path a fragment is worth that.
///
/// `gather` is whether the caller can blur at all: `kGatherFilters` in the
/// layer stage, true in HIDE, which no specialization splits.
static inline ObscureWinner obscureWinner(ObscurePlan hide, bool gather) {
    float hidePixel = hide.block > 1.0 ? hide.block * hide.pixelCover : 0.0;
    float hideBlur = gather && hide.blurRadius > 0.0
        ? 2.0 * hide.blurRadius * hide.blurCover : 0.0;
    ObscureWinner winner;
    winner.blur = 0.0;
    winner.cover = 0.0;
    winner.size = 0.0;
    if (hideBlur > hidePixel) {
        winner.blur = 1.0;
        winner.cover = hide.blurCover;
        winner.size = hide.blurRadius;
    } else if (hidePixel > 0.0) {
        winner.cover = hide.pixelCover;
        winner.size = hide.block;
    }
    return winner;
}

/// What the regions ask of one texel of the SOURCE (spec §11 WF-6): step (4b)'s own plan, at the
/// two places it asks about. `shownPx` is the texel's own place on the layer and `localPx` the
/// place the lens draws it at, so a texel is hidden exactly where the pixel showing it is.
/// `display` is handed back: the texel's display uv.
static inline ObscurePlan hidePlan(constant LayerUniforms &u, float2 codedUV,
                                   thread float2 &display) {
    float2 srcSize = max(float2(u.sourceWidth, u.sourceHeight), float2(1.0));
    float2 cropped = max(srcSize - float2(u.cropL + u.cropR, u.cropT + u.cropB), float2(1.0));
    display = displayUV(codedUV, u.sourceQuarterTurns, u.sourceMirrored);
    float2 shownPx = display * srcSize - float2(u.cropL, u.cropT);
    float2 localPx = lensSource(u, shownPx, cropped);
    return obscurePlan(u, localPx, shownPx, cropped);
}

/// `hidden` mixed over a layer's colour and coverage by `cover`, premultiplied:
/// the outline of what a region hides goes with its colour (spec §11 #725).
/// Where both coverages are 1 the coverage stays exactly 1 and this is the
/// plain colour mix.
static inline void hideUnder(thread float3 &rgb, thread float &alpha, LayerSample hidden,
                             float cover) {
    float covered = mix(alpha, hidden.alpha, cover);
    rgb = mix(rgb * alpha, hidden.rgb * hidden.alpha, cover) / max(covered, 1e-4);
    alpha = covered;
}

// MARK: - Tone (spec §11 GR-2)

// The sRGB transfer functions (IEC 61966-2-1), on [0, 1]. Textbook formulas
// only (the Concat rule, `designs/adr/grading.md`), carried over from GR0's spike
// with its names and numbers.
static inline float3 gradeDecode(float3 c) {
    c = clamp(c, 0.0, 1.0);
    return select(pow((c + 0.055) / 1.055, float3(2.4)), c / 12.92, c <= 0.04045);
}

static inline float3 gradeEncode(float3 c) {
    c = clamp(c, 0.0, 1.0);
    return select(1.055 * pow(c, float3(1.0 / 2.4)) - 0.055, c * 12.92, c <= 0.0031308);
}

// Linear-light blending's pair (spec §11 GR-18, HD-16 (b)): the project's own
// transfer as scene light, no OOTF — the IEC 61966-2-1 pair above in an SDR
// project, HLG's inverse OETF and OETF (BT.2100) when `hlg` is 1. On [0, 1].
static inline float3 blendDecode(float3 c, float hlg) {
    return hlg > 0.5 ? hlgInverseOETF(saturate(c)) : gradeDecode(c);
}

static inline float3 blendEncode(float3 c, float hlg) {
    return hlg > 0.5 ? hlgOETF(saturate(c)) : gradeEncode(c);
}

// Tone, on straight colour: exposure and white balance in LOCAL linear light
// — decoded, multiplied and re-encoded here, a colour transform like Color's
// hue turn, not the whole-pipeline linear light §7.5 and PR-5 defer — and the
// curve and saturation shapes on encoded values. At ±1 (Frame Job's own
// strengths, GR-2): exposure ×2^±1 on linear light; temperature red ×2^±0.3
// and blue ×2^∓0.3; tint +1 green ×2^−0.3; highlights and shadows ±0.25
// weighted to the top and bottom halves of luma; whites and blacks a ±15 %
// stretch held at black and at white; vibrance saturation ×(1 ± 1) where a
// colour has little; fade 1 black to 10 % and white to 95 %. Neutral (all
// zero) is the identity, but an untoned layer never comes here at all.
//
// In an HLG project (spec §11 HD-13 (g)) the local linear light is HLG's
// scene light — its inverse OETF and OETF, on [0, 1] — so exposure +1 still
// doubles the scene light, and the luma weights are BT.2020's.
static inline float3 gradeTone(float3 rgb, constant LayerUniforms &u) {
    bool hlg = u.hlgOutput > 0.5;
    float3 w = gradeWeights(u.hlgOutput);
    float3 gains = exp2(float3(0.3 * u.temperature, -0.3 * u.tint, -0.3 * u.temperature));
    float3 lin = (hlg ? hlgInverseOETF(saturate(rgb)) : gradeDecode(rgb))
        * exp2(u.exposure) * gains;
    rgb = hlg ? hlgOETF(saturate(lin)) : gradeEncode(lin);
    float luma = dot(rgb, w);
    rgb += 0.25 * u.highlights * smoothstep(0.5, 1.0, luma)
         + 0.25 * u.shadows * (1.0 - smoothstep(0.0, 0.5, luma));
    rgb += 0.15 * u.whites * rgb + 0.15 * u.blacks * (1.0 - rgb);
    float spread = max(rgb.r, max(rgb.g, rgb.b)) - min(rgb.r, min(rgb.g, rgb.b));
    luma = dot(rgb, w);
    rgb = mix(float3(luma), rgb, 1.0 + u.vibrance * (1.0 - saturate(spread)));
    rgb = mix(rgb, rgb * 0.85 + 0.1, u.fade);
    return rgb;
}

// MARK: - Looks (spec §11 GR-7)

// The split tone's uniforms, mirroring `LookBakeUniforms` in
// `LookTextures.swift` FIELD FOR FIELD: hues in degrees, amounts 0…1.
struct LookBakeUniforms {
    float shadowHue;
    float shadowAmount;
    float highlightHue;
    float highlightAmount;
};

// MARK: - Wheels (spec §11 GR-11)

// Frame Job's own strengths (GR-11, owner choice 6; tuned by amending it): a
// push at the rim is the whole of `lookHueChroma`; lift +1 takes black to
// 25 %, gain ±1 is white ×1.5 / ×0.5, gamma +1 is the exponent ½.
constant float kWheelPush = 1.0;
constant float kLift = 0.25;
constant float kGain = 0.5;
constant float kGamma = 1.0;

// One wheel's per-channel offset: its master plus the puck's push — the hue
// at the puck's angle (0° red, 120° green, 240° blue: the split tone's HSV
// ramp) less its own luma, times the puck's distance. The angle is taken
// into [0, 360) HERE, because `lookHueChroma`'s `fmod` keeps a negative
// sign.
static inline float3 wheelOffset(float x, float y, float master) {
    float h = atan2(y, x) * (180.0 / M_PI_F);
    h = h < 0.0 ? h + 360.0 : h;
    return master + kWheelPush * length(float2(x, y)) * lookHueChroma(h, kLuma709);
}

// Step 4c.1, on encoded straight colour: lift (pivots at white), then gain
// (pivots at black), then gamma (a power, holding both ends) — the usual
// lift/gamma/gain form. A push is luma-neutral on a grey pixel only (GR-11).
static inline float3 gradeWheels(float3 rgb, constant LayerUniforms &u) {
    float3 lift = wheelOffset(u.liftX, u.liftY, u.liftMaster);
    float3 gamma = wheelOffset(u.gammaX, u.gammaY, u.gammaMaster);
    float3 gain = wheelOffset(u.gainX, u.gainY, u.gainMaster);
    float3 v = rgb;
    v += lift * kLift * (1.0 - v);
    v *= 1.0 + gain * kGain;
    v = pow(max(v, 0.0), exp2(-gamma * kGamma));
    return v;
}

// Step 4c.2, on encoded straight colour (spec §11 GR-12): each channel
// through its own composite curve, `channel(master(v))`, which `CurveTable`
// wrote into row 0 of the n × 2 strip at `texture(3)` — red's in the texels'
// r, green's in g, blue's in b — sampled linearly at the texel CENTRES' span
// (4d's rule), so the strip's first and last texels are exactly v = 0 and 1,
// and at row 0's centre (y 0.25, exact in y, GR-32).
static inline float3 gradeCurves(float3 rgb, texture2d<float> strip, sampler samp) {
    float n = float(strip.get_width());
    float3 at = saturate(rgb) * ((n - 1.0) / n) + 0.5 / n;
    return float3(strip.sample(samp, float2(at.r, 0.25)).r,
                  strip.sample(samp, float2(at.g, 0.25)).g,
                  strip.sample(samp, float2(at.b, 0.25)).b);
}

// Step 4c.2's second half, on encoded straight colour (spec §11 GR-32): the
// hue curves, after the channel curves and before the look. The colour's HSV
// hue h (`hsvHue`, of the saturated colour) is read ONCE and row 1 of the
// strip sampled there (y 0.75, the texel-centre rule in x): Hue vs Hue's
// turn in r (turns), Hue vs Sat's gain in g, both at the ORIGINAL hue. The
// turn applies only when it is not ~0, then the gain about Rec. 709 luma
// (Color's Saturation) only when it is not ~1, and the result is weighted by
// GR-13's chroma guard, so a grey or near-grey, whose hue is noise, is never
// tinted. `w` the luma weights (BT.2020's in an HLG project, spec §11 HD-13
// (g)).
static inline float3 gradeHueCurves(float3 rgb, texture2d<float> strip, sampler samp,
                                    float3 w) {
    float3 c = saturate(rgb);
    float mx = max(c.r, max(c.g, c.b));
    float chroma = mx - min(c.r, min(c.g, c.b));
    float h = hsvHue(c, mx, chroma);
    float n = float(strip.get_width());
    float4 curve = strip.sample(samp, float2((h / 360.0) * ((n - 1.0) / n) + 0.5 / n, 0.75));
    float3 out = rgb;
    if (abs(curve.r) > 1e-6) {
        out = gradeHueShift(out, h, 360.0 * curve.r, w);
    }
    if (abs(curve.g - 1.0) > 1e-6) {
        out = mix(float3(dot(out, w)), out, curve.g);
    }
    return mix(rgb, out, smoothstep(0.02, 0.06, chroma));
}

// The split tone, a look's one block Light does not have: the shadow hue
// weighted by (1 − Y)² and the highlight hue by Y², Y the saturated luma, at
// a fifth of the amount. Frame Job's own strength, tuned at GR7.
static inline float3 lookSplitTone(float3 rgb, constant LookBakeUniforms &b) {
    float y = saturate(dot(rgb, float3(0.2126, 0.7152, 0.0722)));
    return rgb + 0.2 * (b.shadowAmount * (1.0 - y) * (1.0 - y) * lookHueChroma(b.shadowHue, kLuma709)
                        + b.highlightAmount * y * y * lookHueChroma(b.highlightHue, kLuma709));
}

// Step 4d: the look's lattice (`LookTextures`, baked by `framejob_look_bake`
// below) sampled trilinearly at the texel CENTRES' span — so an identity
// lattice of any size returns its input — and mixed in by `lookAmount`.
static inline float3 gradeLook(float3 rgb, texture3d<float> look, sampler samp,
                               constant LayerUniforms &u) {
    float n = float(look.get_width());
    float3 coord = saturate(rgb) * ((n - 1.0) / n) + 0.5 / n;
    return mix(rgb, look.sample(samp, coord).rgb, u.lookAmount);
}

// Steps 4c to 4d, the grade, in their one order: what the layer stage runs
// after the obscured regions and the adjustment pass after its colour
// adjust, both before the point filters.
static inline float3 gradeSteps(float3 rgb, constant LayerUniforms &u, texture2d<float> curves,
                                texture3d<float> look, sampler samp) {
    // (4c) Tone (spec §11 GR-2): once per pixel, after the regions' own
    // re-sample and before the point filters. Behind `toneEnabled`, so an
    // untoned layer never enters it.
    if (u.toneEnabled > 0.5) {
        rgb = gradeTone(rgb, u);
    }

    // (4c.1) The wheels (spec §11 GR-11): once per pixel, after tone and
    // before the look. Behind `wheelsEnabled`, so an unwheeled layer never
    // enters it.
    if (u.wheelsEnabled > 0.5) {
        rgb = gradeWheels(rgb, u);
    }

    // (4c.2) The curves (spec §11 GR-12): once per pixel, after the wheels
    // and before the look, through the strip at `texture(3)`. Behind
    // `curvesEnabled`, so an uncurved layer never enters it.
    if (u.curvesEnabled > 0.5) {
        rgb = gradeCurves(rgb, curves, samp);
    }

    // (4c.2) The hue curves (spec §11 GR-32): once per pixel, after the
    // channel curves and before the look, through the strip's second row.
    // Behind `hueCurvesEnabled`, so a layer without them never enters it.
    if (u.hueCurvesEnabled > 0.5) {
        rgb = gradeHueCurves(rgb, curves, samp, gradeWeights(u.hlgOutput));
    }

    // (4d) The look (spec §11 GR-7): once per pixel, after the curves and
    // the hue curves and before the point filters. Behind `lookEnabled`, so
    // a look-less layer never samples `texture(2)`.
    if (u.lookEnabled > 0.5) {
        rgb = gradeLook(rgb, look, samp, u);
    }
    return rgb;
}

// MARK: - The layer fragment stage

// ORDER OF OPERATIONS. Fixed by the M3 contract, and each stage is where it
// is for a reason worth keeping:
//
//   0. the input conversion   NOT in this function: a pass of its own before
//                              every layer (`framejob_input_fragment`, spec §11
//                              GR-15), which converts an HLG, PQ or wide-gamut
//                              SDR source into the texture this stage samples,
//                              so every stage below sees encoded Rec. 709
//  0b. hide                    NOT in this function either: `Compositor+Hide
//                              .swift`'s two passes (spec §11 WF-6), only for a
//                              clip with a region and a blur, sharpen or
//                              pixelate filter, or with regions of both kinds.
//                              They copy the source with what its regions hide
//                              already hidden, and steps 2, 3 and 4 read that
//                              copy at `texture(0)`, so no filter carries
//                              hidden picture out of a region. Step 4b reads
//                              the original, at `texture(6)`, for Pixelate and
//                              the copy only Pixelate hid, at `texture(8)`,
//                              for Blur
//  0c. blur                    nor in this one: `Compositor+Blur.swift`'s three
//                              passes (spec §11 WF-7), only for a clip whose
//                              Blur filters reach past `kBlurSmoothFrom`. They
//                              leave the picture, at its own size for a slight
//                              Blur and at half size for a stronger one, keyed
//                              and coloured, blurred across and down, at
//                              `texture(9)`, which step 4 reads once
//   1. spotlight zoom remap    moves the sampling coordinate, so it can only
//                              run BEFORE the sample
//   2. pixelate                quantizes that same coordinate
//   3. sample, or the slate    `layerSample` — un-premultiply, the cursor
//                              and its ripples (spec §11 CU-33, `texture(5)`;
//                              never on a slate), chroma key
//                              and spill, brightness/contrast/saturation/hue
//                              (the hue by `gradeHueShift`, spec §11 GR-33)
//   4. blur, then sharpen      gather neighbours, each one through (3)
//  4b. obscure the regions     colour only, and AFTER the sharpen: see below
//  4c. tone                    `gradeTone`, once per pixel (spec §11 GR-2):
//                              after the regions' own re-sample, so hidden
//                              content is toned like the picture around it,
//                              and before the point filters, which act on
//                              the toned colour
// 4c.1 the wheels              `gradeWheels`, once per pixel (spec §11
//                              GR-11): after tone, so a wheel refines the
//                              exposure and white balance, and before the
//                              look, which grades the corrected colour
// 4c.2 the curves              `gradeCurves`, once per pixel (spec §11
//                              GR-12): after the wheels and before the look,
//                              through the strip at `texture(3)`; then the
//                              hue curves, `gradeHueCurves` (spec §11 GR-32):
//                              after the channel curves, at the hue they
//                              leave, through the strip's second row
//  4d. the look                `gradeLook`, once per pixel (spec §11 GR-7):
//                              after the curves and hue curves, so a look
//                              grades the corrected colour, and before the
//                              point filters
//   5. the point filters       sepia, noir, vignette, invert, IN SLOT ORDER
//   6. spotlight dim           after every colour stage: the dim is a light
//                              on the layer, not something the filters act on
//   7. coverage                corner radius × the cutout (spec §11 CO-27,
//                              `texture(4)`) × nest clip rectangle × matte;
//                              an adjustment layer's weight also × the
//                              qualifier's `q` (spec §11 GR-13), read from
//                              the destination before step 3
//   8. transition weight
//   9. opacity, then the reflection's fade
//  10. premultiply out
//  11. blend                   ONLY on the blend specialization, which reads
//                              the destination through `[[color(0)]]` and
//                              computes the combination itself — see
//                              `blendPremultiplied` and the note below
//
// **Step 11 is not in this function**, and cannot be: the stage below ends at
// step 10 and hands its premultiplied colour to whichever entry point called
// it. A `normal` layer's entry point returns it and the PIPELINE combines it
// with `(one, one_minus_source_alpha)`; a blended layer's reads the
// destination and combines it here. The two are the same function at
// `normal` — the general formula reduces to the fixed-function factors
// algebraically, which is written out over `blendPremultiplied` — so nothing
// about a `normal` layer's pixels depends on which one drew it.
//
// **A layer mid-TRANSITION always blends normal, and the CORE is what says
// so.** `recipe.rs::layer` emits `"normal"` for any layer whose `transition`
// is non-null, so the uniform arrives at 0 and this shader has no special
// case for it — do not add one here. The reason is step 8: the outgoing half
// of a dissolve divides its weight by the attenuation the incoming pass is
// about to apply, which is the exact algebraic inverse of a FIXED-FUNCTION
// destination factor, and a programmable blend on either half invalidates it.
// The decision lives in the core because everything that draws a frame reads
// that one description, so preview, `render_frame` and both export writers
// cannot disagree — and because a core test can read the layer's `blend` at a
// tick inside the overlap, where a renderer-side rule would need two PNGs.
// The visible consequence, said out loud because from here it reads as a bug:
// the inspector shows the MODEL's value while an overlap draws `normal`.
//
// **This compositor blends in the ENCODED sRGB space by default,
// deliberately** (spec §11 GR-3). Nothing in the pipeline uses an `_srgb`
// pixel format — the attachment is `.rgba16Float` holding encoded values
// clamped to [0, 1] (spec §11 PR-1) — so every stage above works on encoded
// values, and step 11 works on the same ones, kept at 16-bit float rather
// than rounded to 8 bits between layers. "Multiply of 50 % grey over 50 %
// grey is 25 %" is a statement about ENCODED values and is false in linear
// light, where the answer is about 24 % (61/255). A linearise/encode pair
// around this one stage would change every blended pixel, break the proof's
// measured 64 / 192 / 255, and make the compositor disagree with itself, so
// linear light is a decision for the WHOLE pipeline, and it is one: HD-16's
// opt-in `canvas.blending: "linear"` decodes each layer once after its grade
// (step 7 below), keeps the destination linear through every weight and
// blend, reads the adjustment pass, its qualifier and luma mattes encoded,
// and encodes once in the output pass. Off, every branch it adds is
// untaken.
//
// **Why the neighbourhood filters do not run in slot order.** Blur, sharpen
// and pixelate reach for neighbouring pixels, and in a single pass a second
// gather would have to gather the first gather's output — which does not
// exist, because there is no intermediate. So they are folded into the sample
// instead (steps 1, 2 and 4) and the four point filters run in order after.
//
// That reordering is EXACT, not a concession, for three of the four. Sepia
// and invert are affine in rgb and noir is affine up to its own clamp, and a
// blur is a convex average, so mean(f(x)) = f(mean(x)) — running them before
// or after the gather gives the same pixel. Pixelate is a point selection,
// which commutes with anything per-pixel by construction. The one filter with
// a spatial term is vignette, and even there the tap ring is symmetric, so the
// first-order error cancels and what is left is the SECOND derivative of a
// smoothstep across a blur radius: a fraction of a percent of brightness at
// `kBlurMaxRadius` (one 8-bit step is 0.39 %, one 10-bit step 0.1 %).
//
// **Why the obscured regions run at 4b and not at the end.** They must come
// after the SHARPEN, because the unsharp term is built from the RAW texture
// and added on top: hide first and a layer that also carries a sharpen filter
// has the hidden detail put straight back, on that layer only. And they must
// come before the POINT FILTERS, because a region replaces the colour with a
// second sample of the same texture, and a sample taken after the point
// filters would not have been through them — an obscured region on a sepia
// layer would show as an unsepia'd hole. Between the two is the one place
// that is right, and the region's own colour is then graded, lit and
// filtered exactly like the picture around it.
//
// **What a layer with no effects costs.** Measured, not asserted. A full-bleed
// 1080p layer with no filters, no spotlight, no reflection, no clip rect and
// no obscured region renders in 0.30–0.33 ms, which is what the same layer
// measured through the pre-M3 shader — the difference is inside the
// run-to-run spread of the machine's own GPU clocks. All that layer pays is
// the single comparison below and the eight uniform reads that answer it;
// everything else is behind that comparison, or compiled out of its pipeline
// entirely (`kGatherFilters`).
//
// TONE (spec §11 GR-2) joins that comparison as a ninth uniform read. GR0's
// spike measured what the flag costs a full-bleed UNGRADED layer at 0.000 ms
// at 1080p and 0.001 ms at 4K; a toned layer pays about 0.05 ms at 1080p and
// 0.20 ms at 4K (`designs/adr/grading.md`, GR0's T0 and T2).
//
// What each effect DOES cost on that same layer, over the no-effect baseline:
// a clip rectangle 0.02 ms, a reflection 0.02, a spotlight with its lens 0.04,
// a pixelate 0.03, four point filters together 0.08, a sharpen 0.18, a blur
// 0.46. Every one of them at once measured 1.05 ms — an eighth of the 8 ms the
// spec gives the whole compositor.
//
// A BLEND MODE (format version 6), measured the same way — same layer, 200
// frames a sample, three interleaved runs, the baseline reproducing at
// 0.293–0.295 ms: `add` 0.02 ms, `multiply`, `darken` and `difference` 0.07,
// `screen` 0.08, `overlay` 0.09. Most of that is the FORMULA and not the tile
// read: the same blend pipeline asked for `normal` — which reads the
// destination and then takes the early return, dividing nothing — costs 0.02,
// which is exactly what `add` costs, and `add` skips the divisions too. So a
// destination read is 0.02 and the un-premultiply pair plus the mode is the
// other 0.05, which is worth knowing before anyone tries to save one of the
// two reciprocals by assuming an opaque destination.
//
// **Why the whole stage is a helper and not the entry point.** Metal cannot
// call one `fragment` function from another, and phase 6 needs two entry
// points that differ only in what they do with the answer — one that hands
// the premultiplied colour to fixed-function source-over, and one that reads
// the destination and blends it here. So the stage below is an ordinary
// `static inline` function and both entry points forward to it. It is the
// same body, in the same order, with the same expressions: the refactor was
// landed and phases 1–5 re-proved BEFORE any blend code existed, so a
// one-LSB drift in the plain path could be attributed to the move rather
// than to the feature.
/// The cutout's guide (spec §11 CO-44): a source texel's luma less middle
/// grey, straight and as an SDR project shows it, which is how the chroma key
/// reads a picture (CO-7).
static inline float cutoutGuide(float4 texel, float premultiplied, float hlgOutput,
                                float reading) {
    float4 t = saturate(texel);
    float3 rgb = premultiplied > 0.5 ? t.rgb / max(t.a, 1e-4) : t.rgb;
    if (hlgOutput > 0.5) {
        rgb = saturate(reading != 0.0 ? keyReadSDR(rgb, reading) : hlgUnliftSDR(rgb));
    }
    return dot(rgb, kLuma709) - 0.5;
}

/// The cutout's coverage at display uv `uv` (spec §11 CO-27): the mask's `.r`,
/// stored at Vision's own size in display orientation, read with the layer's
/// sampler at the same display-space coordinate as the picture — after the
/// spotlight's lens and the pixelate snap, before `orientedUV` — and remapped
/// by r0: `edge` moves the threshold (`c = 0.5 − 0.5·edge`, so a positive edge
/// grows the outline), `feather` widens the ramp (`w = 0.5 + 0.5·feather`).
///
/// A guided mask (`cutoutGuided`, spec §11 CO-44) is `framejob_cutout_box`'s
/// answer instead, the coefficients a and b, and m is a·g + b for this
/// pixel's own guide, so the outline follows the picture's edges.
static inline float cutoutCover(texture2d<float> mask, texture2d<float> source, sampler samp,
                                float2 uv, constant LayerUniforms &u) {
    float4 texel = mask.sample(samp, uv);
    float m = texel.r;
    if (u.cutoutGuided > 0.5) {
        float2 coded = orientedUV(uv, u.sourceQuarterTurns, u.sourceMirrored);
        float g = cutoutGuide(source.sample(samp, coded), u.premultiplied, u.hlgOutput,
                              u.keyReading);
        m = saturate(texel.r * g + texel.g);
    }
    float c = 0.5 - 0.5 * clamp(u.cutoutEdge, -1.0, 1.0);
    float w = 0.5 + 0.5 * clamp(u.cutoutFeather, 0.0, 1.0);
    float lo = clamp(c - w * 0.5, 0.0, 1.0);
    float hi = clamp(c + w * 0.5, 0.0, 1.0);
    return smoothstep(lo, hi, m);
}

/// `picture` is what the plain sample and the three neighbourhood filters read, `source` always
/// the original, `hidden` HIDE's cover and `pixelHidden` what step (4b)'s blur gathers: one
/// texture in three of the four places unless HIDE ran (`hideBound`, step 0b above). `blurred` is
/// BLUR's picture (step 0c), read only for a Blur filter reaching past `kBlurSmoothFrom`.
static inline float4 layerColorPremultiplied(Varyings in,
                                             constant LayerUniforms &u,
                                             texture2d<float> picture,
                                             sampler samp,
                                             texture2d<float> matte,
                                             texture3d<float> look,
                                             texture2d<float> curves,
                                             texture2d<float> cursor,
                                             texture2d<float> cutout,
                                             texture2d<float> source,
                                             texture2d<float> hidden,
                                             texture2d<float> pixelHidden,
                                             texture2d<float> blurred) {
    float2 srcSize = max(float2(u.sourceWidth, u.sourceHeight), float2(1.0));
    float2 cropped = max(srcSize - float2(u.cropL + u.cropR, u.cropT + u.cropB), float2(1.0));

    // The fragment's position inside the cropped rectangle, in source pixels.
    // The slate, the corner radius and the spotlight all measure from it, and
    // the vertex stage guarantees `uv * srcSize == cropTopLeft + localPx` —
    // which is what lets the spotlight compute its remap here and hand the
    // result back as a uv displacement.
    float2 localPx = in.local * cropped;

    // ONE test for "does this layer carry any M3 effect at all", read by both
    // of the two blocks below. Kind codes and flags are all non-negative and
    // all zero when nothing is set, so a single sum-and-compare answers it.
    //
    // It is here because it was MEASURED. The natural shape — one `if` per
    // effect, spread down the stage in the order of operations — is nine tests
    // an Apple GPU evaluates per fragment, and they showed up on a layer that
    // has none of the effects. Collapsing the nine into one leaves the
    // effect-free layer paying a single comparison, which is what leaves it
    // measuring the same as the pre-M3 shader.
    bool effects = (u.filterKind0 + u.filterKind1 + u.filterKind2 + u.filterKind3
                    + u.spotEnabled + u.clipEnabled + u.reflectionPass
                    + u.obscureEnabled + u.toneEnabled + u.lookEnabled
                    + u.wheelsEnabled + u.curvesEnabled + u.hueCurvesEnabled) > 0.5;

    float2 uv = in.uv;
    // Where the lens reads this fragment's picture from, in `localPx`'s frame.
    float2 shownPx = localPx;
    float spot = 1.0;
    FilterPlan plan;
    plan.blurRadius = 0.0;
    plan.sharpen = 0.0;
    plan.block = 0.0;
    plan.hasPoint = 0.0;
    if (effects) {
        // (1) The spotlight region. Evaluated once and read twice: to bend the
        // sampling coordinate now, and to darken the outside at step (6).
        if (u.spotEnabled > 0.5) {
            float2 centre = cropped * 0.5 + float2(u.spotX, u.spotY);
            float2 halfSize = max(float2(u.spotW, u.spotH) * 0.5, float2(1e-3));
            spot = regionMask(localPx - centre, halfSize, u.spotShape, u.spotFeather);
            // The model's own ceiling is 2 (`SPOT_ZOOM_MAX`) and Swift already
            // clamps to it; 8 here is only a guard against a uniform from some
            // future version, not a second opinion on the range.
            float zoom = clamp(u.spotZoom, 1.0, 8.0);
            if (zoom > 1.0001) {
                float k = lensFactor(u, localPx, cropped);
                shownPx = centre + (localPx - centre) * k;
                uv += (shownPx - localPx) / srcSize;
            }
        }

        // (2) and (4): the three neighbourhood filters, folded into the sample.
        plan = filterPlan(u);
        if (plan.block > 1.0) {
            // Pixelate: snap the sampling point to the centre of its block. The
            // GEOMETRY is untouched — `localPx` still runs smoothly — so a
            // pixelated layer keeps its clean rounded corners and its clean edge.
            float2 px = uv * srcSize;
            uv = ((floor(px / plan.block) + 0.5) * plan.block) / srcSize;
        }
    }

    // The cutout's sampling point (spec §11 CO-27): display space, after the
    // lens and the snap above. Read at step 7b only when a mask is drawn.
    float2 cutoutUV = uv;

    // (3) The sample, of HIDE's copy when it made one; the cursor is then left
    // out of what a region hid (spec §11 WF-6).
    float pictureBound = u.hideBound > 1.5 ? 1.0 : 0.0;
    LayerSample base;
    if (u.slate > 0.5) {
        base = gradeSample(slateColor(localPx), 1.0, u);
    } else if (kGatherFilters && plan.blurRadius > 0.0) {
        // The thirteen samples, BLUR's picture, or from the one to the other a mix (spec §11 WF-7).
        // One call for both arms that take the samples: a second copy of them costs every Blur.
        float t = clamp((plan.blurRadius - kBlurSmoothFrom) / (kBlurSmoothFull - kBlurSmoothFrom),
                        0.0, 1.0);
        if (t < 1.0) {
            base = gatherBlur(picture, samp, uv, srcSize, plan.blurRadius, u, cursor, hidden,
                              pictureBound);
        }
        if (t > 0.0) {
            // BLUR of the source's own size lies on it texel for texel. At half size BLUR's texel p
            // holds the source's texels 2p and 2p + 1, so a source of an odd size is half a texel
            // short of BLUR's far edge. The textures say which, never the reach: a threshold here
            // could round the other way from `BlurPlan`'s.
            bool fullSize = blurred.get_width() == picture.get_width()
                && blurred.get_height() == picture.get_height();
            float2 scale = fullSize ? float2(1.0) : float2(picture.get_width(), picture.get_height())
                / (2.0 * float2(blurred.get_width(), blurred.get_height()));
            float4 soft = blurred.sample(
                samp, orientedUV(uv, u.sourceQuarterTurns, u.sourceMirrored) * scale);
            if (t < 1.0) {
                soft = mix(float4(base.rgb * base.alpha, base.alpha), soft, t);
            }
            base.rgb = soft.rgb / max(soft.a, 1e-4);
            base.alpha = soft.a;
        }
    } else {
        base = layerSample(picture, samp, uv, u, cursor, hidden, pictureBound);
    }
    float3 rgb = base.rgb;
    float alpha = base.alpha;
    // The reflection's own fade, computed in the block below and applied with
    // the layer's opacity at the very end. It is a plain multiply, so where it
    // is worked out cannot show, and computing it here keeps the tail of this
    // stage free of a branch every ordinary layer would have to test.
    float reflectFade = 1.0;

    if (effects) {
        if (kGatherFilters && plan.sharpen > 0.0 && u.slate < 0.5) {
            // Unsharp mask, as a DETAIL TERM added on top rather than as a
            // multiply of what is already there: four cross taps a pixel and a
            // half out give the low frequency, and the centre minus that low
            // frequency is the detail. With no blur in front, `sharpCentre` is
            // the pixel itself and this is the textbook `x + k·(x − lowpass(x))`.
            //
            // With a blur in front it takes ONE more tap and stays meaningful:
            // the detail comes from the unblurred texture, so what is added back
            // is exactly the high frequency the blur removed. Taking the detail
            // from the BLURRED value instead would invert the sign — blur(x)
            // minus a narrower low-pass of x is negative detail — and a
            // blur-then-sharpen pair would come out blurrier than the blur alone.
            //
            // Alpha is left alone deliberately: sharpening coverage rings a
            // bright halo round every glyph of a text layer.
            float2 reach = kSharpenRadius / srcSize;
            float3 sharpCentre = plan.blurRadius > 0.0
                ? layerSample(picture, samp, uv, u, cursor, hidden, pictureBound).rgb : rgb;
            float3 lo = (layerSample(picture, samp, uv + float2(reach.x, 0.0), u, cursor,
                                     hidden, pictureBound).rgb
                         + layerSample(picture, samp, uv - float2(reach.x, 0.0), u, cursor,
                                       hidden, pictureBound).rgb
                         + layerSample(picture, samp, uv + float2(0.0, reach.y), u, cursor,
                                       hidden, pictureBound).rgb
                         + layerSample(picture, samp, uv - float2(0.0, reach.y), u, cursor,
                                       hidden, pictureBound).rgb)
                        * 0.25;
            rgb += plan.sharpen * (sharpCentre - lo);
        }

        // (4b) The obscured regions: colour AND coverage (`hideUnder`, spec
        // §11 #725). A letter's or a shape's coverage IS its picture, so a
        // region that only recoloured it left it readable. This same stage
        // draws the layer's shadow silhouette with `shadowMask` raised, and
        // that is wanted: a hard shadow of the letters would spell what the
        // region hides. A pixel no region covers takes neither branch below
        // and is byte-identical, which is the claim the feature is proved by.
        //
        // The `slate` guard is not optional: on a missing-media layer the
        // bound texture is a 1×1 white placeholder and `base` came from
        // `slateColor`, so re-sampling would paint a white block over the
        // slate's own stripes. The sharpen above guards the same way.
        if (u.obscureEnabled > 0.5 && u.slate < 0.5) {
            ObscurePlan hide = obscurePlan(u, localPx, shownPx, cropped);
            // Sample with `uv`, mask with `localPx` and `shownPx`. `uv` has
            // already been bent by the spotlight's lens and quantized by a
            // global pixelate, so sampling it keeps the region showing the
            // same picture the rest of the layer shows; `localPx` is pure
            // geometry and keeps the region sitting where it was put, and
            // `shownPx` hides what the lens carried out of it (#724).
            //
            // The block grid is anchored at the TEXTURE origin, not at the
            // region's corner — `filterPlan`'s pixelate is too — so blocks
            // inside a region are full-size and stay put when the region
            // moves, at the price of the region's edge cutting the blocks it
            // crosses. One consequence to know: a layer carrying a global
            // BLUR shows its pixelated regions unblurred, because this takes
            // a single raw sample rather than a second thirteen-tap gather.
            // Twelve extra taps to soften a 64-pixel block is not a trade
            // worth making, and the coarser of the two is what hides.
            //
            // WHICH KIND is `obscureWinner`'s, whole. Both arms take a fresh
            // sample: the Pixelate of the original, at its block's centre,
            // and the Blur of `pixelHidden`, in which what a Pixelate
            // region hides is hidden already, so its thirteen taps cannot carry
            // that picture into the Blur region beside it (spec §11 WF-6).
            ObscureWinner winner = obscureWinner(hide, kGatherFilters);
            if (winner.blur > 0.5) {
                // In quadrature with whatever blur the layer already carries,
                // so a region is always at LEAST as blurred as the picture
                // around it — a region that came out sharper than its
                // surroundings would advertise exactly what it was hiding.
                float r = sqrt(plan.blurRadius * plan.blurRadius
                               + hide.blurRadius * hide.blurRadius);
                hideUnder(rgb, alpha,
                          gatherBlur(pixelHidden, samp, uv, srcSize, r, u, cursor, hidden,
                                     u.hideBound > 0.5 ? 2.0 : 0.0),
                          hide.blurCover);
            } else if (winner.cover > 0.0) {
                float2 px = uv * srcSize;
                float2 snapped = ((floor(px / hide.block) + 0.5) * hide.block) / srcSize;
                hideUnder(rgb, alpha, layerSample(source, samp, snapped, u, cursor),
                          hide.pixelCover);
            }
        }

        // (4c)–(4d) The grade (`gradeSteps`), after the regions' own re-sample.
        rgb = gradeSteps(rgb, u, curves, look, samp);

        // (5) The four point filters, in the order the model lists them. A slot
        // holding a neighbourhood filter — or nothing — falls through untouched.
        if (plan.hasPoint > 0.0) {
            for (int i = 0; i < 4; ++i) {
                float2 slot = filterSlot(u, i);
                rgb = pointFilter(int(slot.x + 0.5), clamp(slot.y, 0.0, 1.0), rgb, in.local);
            }
        }

        // (6) The spotlight's dim: everything outside the region goes darker, by
        // `spotDim` at full strength. Colour only — the layer is still there, it
        // is just unlit, and taking its alpha would show the canvas through it.
        if (u.spotEnabled > 0.5) {
            rgb *= mix(1.0 - clamp(u.spotDim, 0.0, 1.0), 1.0, spot);
        }

        // (7a) The nest clip rectangle: a rotated box in ABSOLUTE canvas pixels
        // — hence no anchor, no scale and no crop in this test. It is
        // deliberately NOT in the layer's own space: a nest clips the flattened
        // layers to ITS canvas, and those layers carry the nest's transform
        // folded into their own, so the only frame all of them share is the
        // canvas. The fragment is converted INTO that frame rather than tested
        // in the destination's, which is the whole of phase 8d's defect here: a
        // rectangle in canvas pixels compared against a half-size destination's
        // position is a rectangle magnified about the canvas origin, and at
        // Quarter it left the frame entirely.
        if (u.clipEnabled > 0.5) {
            float2 canvasPoint = canvasPixels(
                in.position.xy, float2(u.canvasPerDestX, u.canvasPerDestY));
            float2 p = rotate2(canvasPoint - float2(u.clipX, u.clipY), -u.clipRotation);
            float2 e = abs(p) - max(float2(u.clipW, u.clipH), float2(0.0)) * 0.5;
            float d = length(max(e, 0.0)) + min(max(e.x, e.y), 0.0);
            // One CANVAS pixel of feather — no 1/scale, unlike the corner
            // radius below. At a reduced preview size that is less than a
            // destination pixel, so the edge is as hard as the resample makes
            // it, which is the same edge the upsample would have given it.
            alpha *= clamp(0.5 - d, 0.0, 1.0);
        }

        // (9a) The mirrored copy fades LINEARLY down its own height, because that
        // is what the model's `falloff` is documented to mean: 0 does not fade at
        // all, 1 reaches transparent exactly at `height`. Anything curved here
        // would make the two endpoints the only honest readings of the number.
        //
        // `depth` — 0 where the mirrored copy touches the layer, 1 at the far end
        // of `reflectionHeight` — is recovered from `local` rather than carried as
        // a varying of its own: the vertex stage set `local.y = 1 − cornerY ·
        // height`, so this inverts that in two instructions inside a branch a
        // normal layer never enters. A fifth interpolant would have cost every
        // layer of every frame something, and Apple GPUs interpolate in the
        // fragment stage.
        if (u.reflectionPass > 0.5) {
            float depth = (1.0 - in.local.y) / max(clamp(u.reflectionHeight, 0.0, 1.0), 1e-4);
            reflectFade = clamp(u.reflectionOpacity, 0.0, 1.0)
                * max(1.0 - clamp(u.reflectionFalloff, 0.0, 1.0) * clamp(depth, 0.0, 1.0), 0.0);
        }
    }

    // (7) Linear light (spec §11 GR-18, HD-16 (c)): on a linear canvas the
    // graded colour is decoded here, once, after every colour stage above
    // and before every weight below — coverage, the transition, opacity, the
    // reflection's fade and the blend all act on linear values, and the
    // output pass encodes the frame once. GR0's route: a uniform flag, 0 on
    // every encoded canvas, outside the effects sum.
    if (u.linearLight > 0.5) {
        rgb = blendDecode(rgb, u.hlgOutput);
    }

    // (7b) Coverage. The corner radius and the clip rectangle above are both
    // pure alpha, so nothing else can tell where among the colour stages they
    // ran.
    //
    // Corner radius: a rounded-rect SDF in SOURCE pixels over the cropped
    // rectangle, feathered by one screen pixel (which is 1/scale source
    // pixels) so the curve does not stair-step on a scaled-up layer.
    float radius = clamp(u.cornerRadius, 0.0, min(cropped.x, cropped.y) * 0.5);
    if (radius > 0.0) {
        float d = roundedBoxDistance(localPx - cropped * 0.5, cropped * 0.5, radius);
        float feather = max(1.0 / max(u.scale, 1e-4), 1e-4);
        alpha *= clamp(0.5 - d / feather, 0.0, 1.0);
    }
    // The cutout (spec §11 CO-27): the person's mask, pure alpha like the
    // corner radius. Gated by its own uniform, outside the effects sum, so a
    // layer with no mask drawn runs exactly the arithmetic it ran before.
    if (u.cutoutEnabled > 0.5) {
        alpha *= cutoutCover(cutout, source, samp, cutoutUV, u);
    }

    // (7c) The matte coverage (spec §11 MT-3, MT-6): the product of every
    // matte cutting this layer, resolved into one coverage texture (`r8Unorm`,
    // or `r16Unorm` in a frame delivered deep, spec §11 PR-19) the size of the
    // destination, sampled at the fragment's canvas-normalised position — so
    // Preview Quality, the shadow's canvas-sized silhouette pass and the
    // reflection, which lands where it lands, all read one coverage. An
    // unmatted layer binds the 1×1 white placeholder, which reads 1
    // everywhere (MT0's spike chose that route over a specialization: its
    // cost per layer was within the measured bound). Kept as a value: the
    // outgoing half of a dissolve weighs its partner's cover by it below.
    float matteCover = matte.sample(samp, canvasPixels(
        in.position.xy, float2(u.canvasPerDestX, u.canvasPerDestY))
        / max(float2(u.canvasWidth, u.canvasHeight), float2(1.0))).r;
    alpha *= matteCover;

    // Transitions. The recipe hands the pair as two adjacent layers with the
    // same kind and progress, so each pass only needs its own half: every
    // kind decomposes into a per-layer weight (here) plus a per-layer offset
    // (in the vertex stage), which is why no offscreen intermediate exists
    // for a timeline pair. A dissolve or zoom with a nested half never reaches
    // here as a transition: it is routed through two offscreen halves and
    // `framejob_dissolve_fragment` (spec §11 MT-8).
    int kind = int(u.transitionKind + 0.5);
    float p = clamp(u.transitionProgress, 0.0, 1.0);
    bool incoming = u.transitionIncoming > 0.5;
    if (kind == kTransitionDissolve || kind == kTransitionZoom) {
        if (incoming) {
            alpha *= p;
        } else {
            // A dissolve must hold its total weight at 1: (1-p) of the
            // outgoing plus p of the incoming. But the pair is TWO
            // source-over passes, and the incoming pass multiplies whatever
            // this pass leaves behind by (1 - p·alphaIncoming). Weighting
            // this layer by (1-p) as well therefore lands it at (1-p)² and
            // the whole frame dips ~25 % dark at the midpoint. Dividing by
            // the incoming pass's own attenuation is the exact inverse of
            // that second multiply — algebraically identical to the one-pass
            // mix(out, in, p) spec §7.5 describes.
            //
            // Where the incoming does NOT cover this pixel there is no
            // second multiply, the divisor is 1, and the layer correctly
            // fades to whatever is behind it.
            //
            // `partnerBox` builds that box in CANVAS pixels, so the fragment
            // is converted into them — the local was named `canvasPoint` and
            // assigned the destination's position, which was the same thing
            // only while `renderSize` was always the canvas. A PiP dissolve
            // at Half corrected nothing and dipped ~25 % dark across the
            // whole overlap; two full-frame clips hid it, because a partner
            // covering the whole canvas is the case where the box's own
            // edges never fall inside the frame.
            float2 canvasPoint = canvasPixels(
                in.position.xy, float2(u.canvasPerDestX, u.canvasPerDestY));
            bool insidePartner =
                canvasPoint.x >= u.partnerMinX && canvasPoint.x <= u.partnerMaxX &&
                canvasPoint.y >= u.partnerMinY && canvasPoint.y <= u.partnerMaxY;
            //
            // Under a matte the incoming pass's attenuation is
            // (1 - p·alphaIncoming·m), m the coverage at this pixel: both
            // halves on one matted track are cut by the same mattes (spec
            // §11 MT-3), so this layer's own `matteCover` is the partner's
            // m, and the composite stays m·mix(out, in, p) + (1 - m)·bg
            // under a soft matte as well as a hard one.
            float cover = insidePartner ? clamp(u.partnerAlpha, 0.0, 1.0) * matteCover : 0.0;
            alpha *= (1.0 - p) / max(1.0 - p * cover, 1e-4);
        }
    } else if (kind == kTransitionFadeBlack || kind == kTransitionFadeWhite) {
        // First half: the outgoing clip fades to the colour. Second half:
        // the incoming clip fades up from it.
        // An HLG project's white is the lifted SDR white (spec §11 HD-13 (f)).
        float3 fade = kind == kTransitionFadeWhite
            ? (u.hlgOutput > 0.5 ? float3(u.liftedWhite) : float3(1.0)) : float3(0.0);
        // A linear canvas fades through the colour's linear light (HD-16 (d)).
        if (u.linearLight > 0.5) {
            fade = blendDecode(fade, u.hlgOutput);
        }
        if (incoming) {
            rgb = mix(fade, rgb, clamp((p - 0.5) * 2.0, 0.0, 1.0));
            alpha *= p >= 0.5 ? 1.0 : 0.0;
        } else {
            rgb = mix(rgb, fade, clamp(p * 2.0, 0.0, 1.0));
            alpha *= p < 0.5 ? 1.0 : 0.0;
        }
    } else if (kind == kTransitionWipe) {
        // A moving edge along the wipe direction, in the layer's own 0…1
        // space, with a 0.5 % soft edge so it does not crawl.
        float axis = abs(u.transitionDirY) > abs(u.transitionDirX) ? in.local.y : in.local.x;
        if (u.transitionDirX < 0.0 || u.transitionDirY < 0.0) {
            axis = 1.0 - axis;
        }
        float edge = smoothstep(p - 0.005, p + 0.005, axis);
        alpha *= incoming ? (1.0 - edge) : edge;
    }

    alpha = clamp(alpha * u.opacity * reflectFade, 0.0, 1.0);
    if (u.shadowMask > 0.5) {
        // Coverage, not colour. The blur downstream only reads the alpha
        // channel; writing it to all four keeps the mask legible in a GPU
        // capture and is still a valid premultiplied pixel (white × alpha).
        // The colour work above is dead in this pass and is left in the
        // common path anyway: the branch is uniform across the draw, and the
        // pass is only ever encoded for a layer that HAS a shadow.
        return float4(alpha);
    }
    rgb = clamp(rgb, 0.0, 1.0);
    // PREMULTIPLIED out: the plain pipeline blends source-over with
    // (one, one_minus_source_alpha), which is only correct premultiplied —
    // and `blendPremultiplied` takes premultiplied operands for the same
    // reason, so both entry points below want exactly this value.
    return float4(rgb * alpha, alpha);
}

// The layer stage as every layer before phase 6 drew it: the premultiplied
// colour handed straight to the pipeline's fixed-function source-over. Every
// layer whose blend mode is `normal` still comes through here, and so does
// every shadow MASK pass, whatever the layer's mode (`encodeShadow`).
fragment float4 framejob_layer_fragment(Varyings in [[stage_in]],
                                       constant LayerUniforms &u [[buffer(0)]],
                                       texture2d<float> picture [[texture(0)]],
                                       sampler samp [[sampler(0)]],
                                       texture2d<float> matte [[texture(1)]],
                                       texture3d<float> look [[texture(2)]],
                                       texture2d<float> curves [[texture(3)]],
                                       texture2d<float> cutout [[texture(4)]],
                                       texture2d<float> cursor [[texture(5)]],
                                       texture2d<float> source [[texture(6)]],
                                       texture2d<float> hidden [[texture(7)]],
                                       texture2d<float> pixelHidden [[texture(8)]],
                                       texture2d<float> blurred [[texture(9)]]) {
    return layerColorPremultiplied(in, u, picture, samp, matte, look, curves, cursor, cutout,
                                   source, hidden, pixelHidden, blurred);
}

/// Step 11: one layer's colour combined with the destination under a
/// `kBlend*` mode. Both operands are PREMULTIPLIED — `src` is what the stage
/// above returns and `dst` is what the attachment holds — and so is the
/// result, because the pipeline that runs this has fixed-function blending
/// DISABLED and whatever comes back here is written to the tile verbatim.
///
/// With `as = src.a`, `ab = dst.a` and the straight colours
/// `Cs = src.rgb/as`, `Cb = dst.rgb/ab`, the six separable modes are the
/// W3C compositing formula:
///
///     rgb = (1-as)·dst.rgb + (1-ab)·src.rgb + as·ab·B(Cs, Cb)
///     a   = as + ab·(1-as)
///
/// with `B` the mode's own two-colour function. Three properties of that
/// shape are worth knowing, because each one is a thing that could have gone
/// wrong and did not:
///
/// · **`normal` reduces to the fixed-function factors.** Put `B = Cs` in and
///   the middle two terms collapse: `(1-ab)·as·Cs + as·ab·Cs = as·Cs =
///   src.rgb`, leaving `rgb = src.rgb + (1-as)·dst.rgb`, which is exactly
///   `(one, one_minus_source_alpha)`. The plain path and this one are
///   provably the same function at `normal`, which is what lets the fast
///   path stay fixed-function without the two drifting apart.
/// · **A fully transparent fragment leaves the destination alone.** At
///   `as = 0` a premultiplied `src.rgb` is 0 — which is what a `clip_rect`,
///   a corner radius or a crop leaves behind — so `Cs` is 0, the last two
///   terms vanish and `rgb = dst.rgb`, `a = ab`, to the bit. Coverage still
///   works, and a blended layer flattened out of a NEST cannot paint outside
///   its nest.
/// · **The destination-alpha term is kept** rather than assumed to be 1. It
///   costs one multiply on a path nothing else is close to saturating, and
///   the frame is not always opaque: phase 7 wants a transparent canvas for
///   ProRes 4444, and a formula written for `ab = 1` would be wrong there in
///   a way nobody would think to look for.
///
/// `add` is NOT a separable blend and does not go through that formula at
/// all: it is plus-lighter, `min(src + dst, 1)` on both the colour and the
/// alpha, which is what makes a glow add light to the frame rather than
/// average with it.
///
/// The general path needs no final clamp. Every `B` above lands in 0…1 for
/// operands in 0…1, `Cs` and `Cb` are bounded because both inputs are
/// well-formed premultiplied pixels (`rgb <= a`, which source-over
/// preserves), and the three weights `(1-as)`, `(1-ab)·as` and `as·ab` sum to
/// EXACTLY 1 — the result is a convex combination of three values that are
/// each already in range. The `max(a, 1e-4)` guards divide a zero by a zero,
/// not a colour by a small number.
static inline float4 blendPremultiplied(int mode, float4 src, float4 dst) {
    // `normal` first and on its own: it is the mode nearly every blended
    // frame's OTHER layers are in, and this is the fixed-function formula
    // spelled out, so a blend pipeline that happened to draw one is still
    // exactly source-over.
    if (mode == kBlendNormal) {
        return float4(src.rgb + dst.rgb * (1.0 - src.a),
                      src.a + dst.a * (1.0 - src.a));
    }
    // Plus-lighter, before the separable machinery, because it shares none
    // of it — no un-premultiply, no destination-alpha weighting.
    if (mode == kBlendAdd) {
        return float4(min(src.rgb + dst.rgb, 1.0), min(src.a + dst.a, 1.0));
    }

    float as = src.a;
    float ab = dst.a;
    float3 Cs = src.rgb / max(as, 1e-4);
    float3 Cb = dst.rgb / max(ab, 1e-4);
    float3 B = Cs;
    if (mode == kBlendMultiply) {
        B = Cs * Cb;
    } else if (mode == kBlendScreen) {
        B = Cs + Cb - Cs * Cb;
    } else if (mode == kBlendOverlay) {
        // HardLight with the operands swapped, which is what `overlay` is.
        // The comparison is on the BACKDROP and it is `<=`, so a backdrop at
        // 128/255 — which is 0.50196 and not 0.5 — takes the screen half.
        // That is not a detail: it is why the proof measures overlay with a
        // BASE of 64 rather than of 128 — a 192 source over a 64 base gives
        // 2 × 0.753 × 0.251 = 96.4, which reads back as 96 and cannot round
        // either way, where 128 over 128 lands on 128.5 and can.
        B = select(1.0 - 2.0 * (1.0 - Cs) * (1.0 - Cb), 2.0 * Cs * Cb, Cb <= 0.5);
    } else if (mode == kBlendDarken) {
        B = min(Cs, Cb);
    } else if (mode == kBlendLighten) {
        B = max(Cs, Cb);
    } else if (mode == kBlendDifference) {
        B = abs(Cs - Cb);
    }
    return float4((1.0 - as) * dst.rgb + (1.0 - ab) * src.rgb + as * ab * B,
                  as + ab * (1.0 - as));
}

/// The same layer stage, for a layer whose blend mode is not `normal`: it
/// READS the destination through `[[color(0)]]` and returns the combination
/// itself. `MetalRenderer` builds this one with `isBlendingEnabled = false`,
/// so what comes back is written to the tile as it stands.
///
/// **There is no `shadowMask` guard here because none is needed**, and the
/// reason is the same term that makes coverage work. A shadow's mask pass
/// draws into a texture cleared to transparent black, so `ab` is 0, and
/// `blendPremultiplied` at `ab` = 0 reduces to `(1 - as)·0 + 1·src.rgb + 0`
/// — the source, exactly, for all eight modes with `add` included. The
/// silhouette comes out right whichever pipeline draws it.
///
/// **This comment used to say the opposite and state it as fact**: that a
/// `multiply` against a cleared destination is 0, so a blended layer's
/// shadow would vanish, so `MetalRenderer.render`'s separate `maskState`
/// was holding a bug back. That is true of a naive `src · dst` and false of
/// the premultiplied composite above. Phase 6's mutation run settled it —
/// a build passing `state` to `encodeShadow` renders every shadow correctly
/// and the proof scores full marks against it — and four other documents
/// were corrected then; this one, where the formula actually lives, was
/// missed until an audit found it. `maskState` stays because it costs
/// nothing and names what a mask pass means, not because it is load-bearing.
fragment float4 framejob_layer_blend_fragment(Varyings in [[stage_in]],
                                             constant LayerUniforms &u [[buffer(0)]],
                                             texture2d<float> picture [[texture(0)]],
                                             sampler samp [[sampler(0)]],
                                             float4 dst [[color(0)]],
                                             texture2d<float> matte [[texture(1)]],
                                             texture3d<float> look [[texture(2)]],
                                             texture2d<float> curves [[texture(3)]],
                                             texture2d<float> cutout [[texture(4)]],
                                             texture2d<float> cursor [[texture(5)]],
                                             texture2d<float> source [[texture(6)]],
                                             texture2d<float> hidden [[texture(7)]],
                                             texture2d<float> pixelHidden [[texture(8)]],
                                             texture2d<float> blurred [[texture(9)]]) {
    float4 src = layerColorPremultiplied(in, u, picture, samp, matte, look, curves, cursor,
                                         cutout, source, hidden, pixelHidden, blurred);
    // Clamped, because the 16-bit-float canvas keeps whatever is returned
    // and a blend can step past 1 or below 0 (spec §11 PR-1).
    return saturate(blendPremultiplied(int(u.blendMode + 0.5), src, dst));
}

// MARK: - The shadow pass (spec §7.5)

// A drop shadow is three steps, encoded by `MetalRenderer.encodeShadow`
// BEFORE the layer's own pass: (1) the layer is drawn into a canvas-sized
// offscreen texture with `shadowMask = 1`, (2) `MPSImageGaussianBlur` blurs
// that silhouette, (3) the pair below draws a full-canvas quad sampling the
// blurred texture, displaced by the shadow's (distance, angle) and tinted
// with its colour. `Compositor.swift` argues the canvas-sized textures.
//
// The quad is the WHOLE canvas rather than the layer's own rectangle because
// the blur spreads coverage well past the layer's edges and the offset moves
// it further still; a quad clipped to the layer would cut the shadow off
// exactly where it is meant to be softest.

// The shadow pass's own uniform block, deliberately NOT part of
// `LayerUniforms`: this stage shares none of the layer block's placement
// fields, and a separate struct costs `LayerUniforms` one float instead of
// six. The same layout contract applies — scalars only, mirrored
// field-for-field by `ShadowUniforms` in Compositor.swift, 12 floats = 48
// bytes.
struct ShadowUniforms {
    float canvasWidth;
    float canvasHeight;
    // The displacement in CANVAS pixels, y DOWN. Swift resolves the model's
    // (distance, angle) into it — `encodeShadow` is where the sign of the
    // angle is argued.
    float offsetX;
    float offsetY;
    float colorR;
    float colorG;
    float colorB;
    float opacity;      // already folded in: the shadow colour's own alpha
    // Canvas pixels per DESTINATION pixel, `LayerUniforms`' two fields under
    // the same rule — 0 means the destination is the canvas. This pass needs
    // them more than any other stage does: the mask it samples is CANVAS
    // sized whatever the destination is (`shadowSilhouette` allocates it at
    // the recipe canvas's size, and phase 8a's own doc leaned on that fact —
    // to argue about COST, without noticing it was also a wrong picture), so
    // both the sampling coordinate and the offset subtracted from it are in
    // canvas pixels and the fragment must be converted into them.
    float canvasPerDestX;
    float canvasPerDestY;
    // The padding tail this pair brought with it: 12 floats, 48 bytes, three
    // times 16. Eight and twelve are multiples of 16 bytes and ten is not,
    // which is why two fields cost four.
    float reserved0;
    float reserved1;
};

struct ShadowVaryings {
    float4 position [[position]];
};

// No uniforms: the quad is the whole canvas, which in clip space is the unit
// square doubled and flipped, the same for every shadow ever drawn.
vertex ShadowVaryings framejob_shadow_vertex(uint vid [[vertex_id]]) {
    float2 corner = kQuad[vid];
    ShadowVaryings out;
    out.position = float4(corner.x * 2.0 - 1.0, 1.0 - corner.y * 2.0, 0.0, 1.0);
    return out;
}

fragment float4 framejob_shadow_fragment(ShadowVaryings in [[stage_in]],
                                        constant ShadowUniforms &u [[buffer(0)]],
                                        texture2d<float> mask [[texture(0)]],
                                        sampler samp [[sampler(0)]]) {
    float2 canvas = max(float2(u.canvasWidth, u.canvasHeight), float2(1.0));
    // The mask was rendered in CANVAS pixels, y down, so the fragment is
    // converted into them before anything is subtracted from it: `position`
    // is the DESTINATION's, and at Half this whole expression used to reach
    // only uv 0.5 — a 2× magnified slab of the mask, sitting nowhere near
    // the layer that cast it. Displacing the SAMPLE by -offset moves the
    // shadow by +offset, which is the direction the model means.
    float2 uv = (canvasPixels(in.position.xy, float2(u.canvasPerDestX, u.canvasPerDestY))
        - float2(u.offsetX, u.offsetY)) / canvas;
    // The sampler clamps to the edge, so a fragment that lands outside the
    // mask would otherwise smear its border row right across the canvas.
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
        return float4(0.0);
    }
    float alpha = clamp(mask.sample(samp, uv).a * u.opacity, 0.0, 1.0);
    // Premultiplied, like every other pass: the blend factor is one.
    return float4(float3(u.colorR, u.colorG, u.colorB) * alpha, alpha);
}

// MARK: - HIDE, a clip's hidden regions hidden first (spec §11 WF-6)

// Two full-texture passes over a COPY of a layer's source, encoded by
// `MetalRenderer.hideFirst` (`Compositor+Hide.swift`) before the layer is
// drawn, with the layer's own uniform block. Pass 1 hides what Pixelate wins;
// pass 2, over a copy of pass 1's picture, hides what Blur wins, from pass
// 1's picture, so its taps read nothing a Pixelate region hides. A texel no
// region hides is discarded and keeps the source's own bits. No cursor, key
// or grade: those are `layerSample`'s, on whatever texture it reads.
//
// The cover goes to a second attachment (`rg8Unorm`, cleared to 0): `.r` the
// winner's, `.g` the Pixelate's where Pixelate won.
struct HideOut {
    float4 picture [[color(0)]];
    float4 cover [[color(1)]];
};

/// A texel as PREMULTIPLIED, from the source's own representation.
static inline float4 hideRead(texture2d<float> picture, sampler samp, float2 coded,
                              constant LayerUniforms &u) {
    float4 t = saturate(picture.sample(samp, coded));
    return u.premultiplied > 0.5 ? t : float4(t.rgb * t.a, t.a);
}

/// `hidden` over `texel` by `cover`, both premultiplied, back in the source's representation.
/// At full cover it is `hidden` itself, so no trace of the texel is left in the rounding.
static inline float4 hideWrite(float4 texel, float4 hidden, float cover,
                               constant LayerUniforms &u) {
    float4 c = cover >= 1.0 ? hidden : mix(texel, hidden, cover);
    return u.premultiplied > 0.5 ? c : float4(c.rgb / max(c.a, 1e-4), c.a);
}

/// Pass 1: where a Pixelate wins, its block's one colour, the sample step (4b) takes.
fragment HideOut framejob_hide_fragment(ShadowVaryings in [[stage_in]],
                                        constant LayerUniforms &u [[buffer(0)]],
                                        texture2d<float> source [[texture(0)]],
                                        sampler samp [[sampler(0)]]) {
    float2 coded = in.position.xy / float2(source.get_width(), source.get_height());
    float2 display;
    ObscureWinner winner = obscureWinner(hidePlan(u, coded, display), true);
    if (winner.blur > 0.5 || winner.cover <= 0.0) {
        discard_fragment();
    }
    float2 srcSize = max(float2(u.sourceWidth, u.sourceHeight), float2(1.0));
    float block = max(winner.size, 1.0);
    float2 snapped = ((floor(display * srcSize / block) + 0.5) * block) / srcSize;
    float4 hidden = hideRead(
        source, samp, orientedUV(snapped, u.sourceQuarterTurns, u.sourceMirrored), u);
    HideOut out;
    out.picture = hideWrite(hideRead(source, samp, coded, u), hidden, winner.cover, u);
    out.cover = float4(winner.cover, winner.cover, 0.0, 0.0);
    return out;
}

/// Pass 2: where a Blur wins, `gatherBlur`'s thirteen taps of pass 1's picture.
fragment HideOut framejob_hide_blur_fragment(ShadowVaryings in [[stage_in]],
                                             constant LayerUniforms &u [[buffer(0)]],
                                             texture2d<float> pixelHidden [[texture(0)]],
                                             sampler samp [[sampler(0)]]) {
    float2 coded = in.position.xy
        / float2(pixelHidden.get_width(), pixelHidden.get_height());
    float2 display;
    ObscureWinner winner = obscureWinner(hidePlan(u, coded, display), true);
    if (winner.blur < 0.5 || winner.cover <= 0.0) {
        discard_fragment();
    }
    float2 reach = winner.size / max(float2(u.sourceWidth, u.sourceHeight), float2(1.0));
    float4 texel = hideRead(pixelHidden, samp, coded, u);
    float4 hidden = texel * 4.0;
    for (int i = 0; i < 12; ++i) {
        float2 tap = display + kBlurRing[i] * reach;
        hidden += (i < 6 ? 2.0 : 1.0) * hideRead(
            pixelHidden, samp, orientedUV(tap, u.sourceQuarterTurns, u.sourceMirrored), u);
    }
    HideOut out;
    out.picture = hideWrite(texel, hidden / 22.0, winner.cover, u);
    out.cover = float4(winner.cover, 0.0, 0.0, 0.0);
    return out;
}

// MARK: - BLUR, a clip's picture blurred at its own size or at half (spec §11 WF-7)

// Three full-texture passes encoded by `MetalRenderer.blurFirst` (`Compositor+Blur.swift`) before
// the layer is drawn, into two 16-bit-float textures the source TEXTURE's size below
// `BlurPlan.fullSizeTo` and half it from there up; a turned or a non-square-pixel video's
// `sourceWidth` × `sourceHeight` is not that size. The first takes the picture as it is, or down to
// half, with the key, Color and the cursor applied to every texel it reads; the second blurs that
// across the texture, the third down it. PREMULTIPLIED, so clear picture leaves no colour, and
// unclamped, as `gatherBlur`'s sum is.

/// Scalars only, 4 floats, 16 bytes; mirrored by `BlurUniforms` in `Compositor+Blur.swift`.
struct BlurUniforms {
    float variance;  // BLUR's texels²: the kernel's own below 0.5, else the Gaussian's it is cut from
    float stepX;     // one of BLUR's texels along the pass, in uv
    float stepY;
    float reach;     // BLUR's texels to each side
};

/// One full-size texel: the source's own, read at its centre.
fragment float4 framejob_blur_copy_fragment(ShadowVaryings in [[stage_in]],
                                            constant LayerUniforms &u [[buffer(0)]],
                                            texture2d<float> picture [[texture(0)]],
                                            sampler samp [[sampler(0)]],
                                            texture2d<float> cursor [[texture(5)]],
                                            texture2d<float> hidden [[texture(7)]]) {
    float2 coded = in.position.xy / float2(picture.get_width(), picture.get_height());
    float coverBound = u.hideBound > 1.5 ? 1.0 : 0.0;
    LayerSample s = layerSample(picture, samp,
                                displayUV(coded, u.sourceQuarterTurns, u.sourceMirrored), u, cursor,
                                hidden, coverBound);
    return float4(s.rgb * s.alpha, s.alpha);
}

/// One half-size texel: the mean of the source's four, each read at its own centre.
fragment float4 framejob_blur_gather_fragment(ShadowVaryings in [[stage_in]],
                                              constant LayerUniforms &u [[buffer(0)]],
                                              texture2d<float> picture [[texture(0)]],
                                              sampler samp [[sampler(0)]],
                                              texture2d<float> cursor [[texture(5)]],
                                              texture2d<float> hidden [[texture(7)]]) {
    float2 size = float2(picture.get_width(), picture.get_height());
    float2 corner = 2.0 * floor(in.position.xy);
    float bound = u.hideBound > 1.5 ? 1.0 : 0.0;
    float4 sum = float4(0.0);
    #pragma nounroll  // one copy of `layerSample`, not four
    for (int i = 0; i < 4; ++i) {
        float2 coded = (corner + float2(i & 1, i >> 1) + 0.5) / size;
        LayerSample s = layerSample(picture, samp,
                                    displayUV(coded, u.sourceQuarterTurns, u.sourceMirrored), u,
                                    cursor, hidden, bound);
        sum += float4(s.rgb * s.alpha, s.alpha);
    }
    return sum * 0.25;
}

/// One way of the blur: a normalised kernel, two neighbours to a read, so at most 35 reads.
fragment float4 framejob_blur_pass_fragment(ShadowVaryings in [[stage_in]],
                                            constant BlurUniforms &b [[buffer(0)]],
                                            texture2d<float> picture [[texture(0)]],
                                            sampler samp [[sampler(0)]]) {
    float2 uv = in.position.xy / float2(picture.get_width(), picture.get_height());
    float2 along = float2(b.stepX, b.stepY);
    float4 centre = picture.sample(samp, uv);
    if (b.variance < 0.5) {
        // A Gaussian this narrow falls between texels; three weights hold the variance exactly.
        float side = 0.5 * b.variance;
        return centre * (1.0 - b.variance)
            + (picture.sample(samp, uv - along) + picture.sample(samp, uv + along)) * side;
    }
    // e^(−i² / 2v) by multiplying on: each weight is the last times `ratio`, and `ratio` shrinks.
    float shrink = exp(-1.0 / b.variance);
    float ratio = exp(-0.5 / b.variance);
    float weight = 1.0;
    float total = 1.0;
    float4 sum = centre;
    int reach = int(b.reach + 0.5);
    for (int i = 1; i <= reach; i += 2) {
        weight *= ratio;
        ratio *= shrink;
        float near = weight;
        weight *= ratio;
        ratio *= shrink;
        float far = i < reach ? weight : 0.0;
        float pair = near + far;
        float2 offset = along * (float(i) + far / max(pair, 1e-20));
        sum += (picture.sample(samp, uv - offset) + picture.sample(samp, uv + offset)) * pair;
        total += 2.0 * pair;
    }
    return sum / total;
}

// MARK: - The matte resolve pass (spec §11 MT-3, MT-6)

// The matte resolve pass's uniform block: the mode's code and a padding
// tail to 16 bytes, mirrored by `MatteUniforms` in `Compositor+Matte.swift`
// under `LayerUniforms`' layout contract.
struct MatteUniforms {
    float mode;
    float hlgOutput;  // 1 in an HLG project (spec §11 HD-13 (h))
    float linearLight;  // 1 on a linear canvas (spec §11 HD-16 (e))
    float reserved2;
};

// One matte's value at this pixel, from its composite — PREMULTIPLIED, in
// encoded sRGB like every stage above — multiplied into the coverage
// (`r8Unorm`, or `r16Unorm` in a frame delivered deep, spec §11 PR-19) by the
// pipeline (source factor zero, destination factor sourceColor), so a layer
// cut by two mattes reads their product. The composite and the
// coverage are both the destination's size, so the pixel is read, not
// sampled. Luma is Rec. 709 over the premultiplied colour, the saturation
// stage's weights, so a transparent pixel counts as black.
fragment float4 framejob_matte_resolve_fragment(ShadowVaryings in [[stage_in]],
                                               constant MatteUniforms &u [[buffer(0)]],
                                               texture2d<float> mask [[texture(0)]]) {
    float4 m = mask.read(uint2(in.position.xy));
    int mode = int(u.mode + 0.5);
    // A linear canvas's composite holds linear light (spec §11 HD-16 (e)):
    // its straight colour is encoded first, premultiplied again, so a luma
    // matte cuts what it cut before.
    if (u.linearLight > 0.5) {
        m.rgb = m.a > 0.0 ? blendEncode(saturate(m.rgb / m.a), u.hlgOutput) * m.a : float3(0.0);
    }
    float luma = dot(m.rgb, float3(0.2126, 0.7152, 0.0722));
    if (u.hlgOutput > 0.5) {
        // An HLG project (spec §11 HD-13 (h)): Rec. 709 luma of the un-lifted,
        // saturated straight colour, premultiplied again; a white title
        // covers 1, as in an SDR project.
        luma = m.a > 0.0
            ? dot(saturate(hlgUnliftSDR(saturate(m.rgb / m.a))) * m.a,
                  float3(0.2126, 0.7152, 0.0722))
            : 0.0;
    }
    float v = 1.0;
    if (mode == kMatteAlpha) {
        v = m.a;
    } else if (mode == kMatteAlphaInverted) {
        v = 1.0 - m.a;
    } else if (mode == kMatteLuma) {
        v = luma;
    } else if (mode == kMatteLumaInverted) {
        v = 1.0 - luma;
    }
    return float4(clamp(v, 0.0, 1.0));
}

// MARK: - The dissolve mix (spec §11 MT-8)

// The dissolve mix's uniform block, mirrored by `DissolveUniforms` in
// `Compositor+Dissolve.swift` FIELD FOR FIELD under `LayerUniforms`' layout
// contract: 12 floats, 48 bytes. Anchors are canvas pixels, top-left frame.
struct DissolveUniforms {
    float progress;
    float zoom;
    float canvasPerDestX;
    float canvasPerDestY;
    float canvasWidth;
    float canvasHeight;
    float outAnchorX;
    float outAnchorY;
    float inAnchorX;
    float inAnchorY;
    float reserved0;
    float reserved1;
};

// One half of a routed zoom at canvas point `c`: its destination-sized target
// scaled by `z` about `anchor`, sampled bilinearly, transparent outside it.
static inline float4 zoomedHalf(texture2d<float> picture, sampler samp, float2 c,
                                float2 anchor, float z, float2 canvas) {
    float2 uv = (anchor + (c - anchor) / z) / canvas;
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
        return float4(0.0);
    }
    return picture.sample(samp, uv);
}

// A routed dissolve's two halves, each drawn alone into a destination-sized
// target, laid on the pass as (1 − p)·out + p·in, PREMULTIPLIED, so the
// pipeline's source-over leaves (1 − alpha) of what is behind. A dissolve
// reads each half's own pixel — the targets are the destination's size, so
// nothing is resampled; a zoom scales each half about its anchor by the
// vertex stage's own ramps (out 1 → 1.25, in 0.75 → 1), the fragment taken
// into CANVAS pixels first, as every canvas measurement here is.
fragment float4 framejob_dissolve_fragment(ShadowVaryings in [[stage_in]],
                                          constant DissolveUniforms &u [[buffer(0)]],
                                          texture2d<float> outgoing [[texture(0)]],
                                          texture2d<float> incoming [[texture(1)]],
                                          sampler samp [[sampler(0)]]) {
    float p = clamp(u.progress, 0.0, 1.0);
    float4 o;
    float4 i;
    if (u.zoom < 0.5) {
        uint2 px = uint2(in.position.xy);
        o = outgoing.read(px);
        i = incoming.read(px);
    } else {
        float2 canvas = max(float2(u.canvasWidth, u.canvasHeight), float2(1.0));
        float2 c = canvasPixels(in.position.xy, float2(u.canvasPerDestX, u.canvasPerDestY));
        float zOut = mix(1.0, 1.25, p), zIn = mix(0.75, 1.0, p);
        o = zoomedHalf(outgoing, samp, c, float2(u.outAnchorX, u.outAnchorY), zOut, canvas);
        i = zoomedHalf(incoming, samp, c, float2(u.inAnchorX, u.inAnchorY), zIn, canvas);
    }
    return saturate(mix(o, i, p));
}

// MARK: - Motion blur's composite (spec §11 CU-117)

// The composite's uniform block, mirrored by `MotionBlurUniforms` in
// `Compositor+MotionBlur.swift` FIELD FOR FIELD under `LayerUniforms`' layout
// contract: 4 floats, 16 bytes. `blendMode` is the layer's
// `BlendMode.shaderCode`.
struct MotionBlurUniforms {
    float blendMode;
    float reserved0;
    float reserved1;
    float reserved2;
};

// A motion-blurred layer's N samples, already averaged into a
// destination-sized target (PREMULTIPLIED, the mean of the layer fragment's
// output), laid on the pass ONCE with the layer's blend mode. It reads the
// destination through `[[color(0)]]` and returns the finished pixel, so its
// pipeline has blending OFF (`MetalRenderer.pipelineDescriptor`'s
// programmable-blend rule); at `normal` `blendPremultiplied` is source-over.
fragment float4 framejob_motion_blur_fragment(ShadowVaryings in [[stage_in]],
                                             constant MotionBlurUniforms &u [[buffer(0)]],
                                             texture2d<float> accumulated [[texture(0)]],
                                             float4 dst [[color(0)]]) {
    return saturate(blendPremultiplied(int(u.blendMode + 0.5),
                                       accumulated.read(uint2(in.position.xy)), dst));
}

// MARK: - Film in 3D (spec §11 ST-7, ST-8)

// A 3D level's three passes (`Compositor+Stage.swift`), all on
// `framejob_shadow_vertex`'s full-frame quad: the level's surface — its layer
// drawn flat, premultiplied, in what the canvas holds — DECODED into a second,
// mipmapped surface in linear light relative to reference white; that surface
// FILMED by the level's pinhole camera into a destination-sized target; and
// the filmed picture COMPOSITED on the pass with the level's opacity, blend
// mode, matte cut and transition (a push, slide or wipe in the film, a fade at
// the composite; ST-8 as amended at ST3). The uniform blocks are mirrored FIELD
// FOR FIELD in
// `StagePipelines.swift` under `LayerUniforms`' layout contract: scalars only,
// a multiple of 16 bytes. In every block `hlg` is 1 in an HLG project and
// `linear` is 1 when the canvas blends in linear light (HD-16), where the
// surface already holds scene light and the transfer is the identity.

struct StageDecodeUniforms {
    float hlg;
    float linear;
    // The level's screen brightness, × reference white (ST-13 as amended at
    // ST6 (a)); 1 leaves the decode as it was.
    float brightness;
    float reserved1;
};

struct StageFilmUniforms {
    // Canvas pixels per destination pixel, and the canvas (`LayerUniforms`'
    // rule).
    float canvasPerDestX;
    float canvasPerDestY;
    float canvasWidth;
    float canvasHeight;
    // The container canvas in pixels, and its placement in the canvas: its
    // centre's offset from the canvas centre, its scale and its rotation in
    // radians (the identity on the timeline).
    float sizeWidth;
    float sizeHeight;
    float frameX;
    float frameY;
    float frameScale;
    float frameRotation;
    // The container's clip rectangle in canvas pixels (`clip_rect`).
    float clipEnabled;
    float clipX;
    float clipY;
    float clipW;
    float clipH;
    float clipRotation;
    // The card in mm, the lens in frame widths, and the camera.
    float cardWidth;
    float cardHeight;
    float focal;
    float eyeX;
    float eyeY;
    float eyeZ;
    float rightX;
    float rightY;
    float rightZ;
    float upX;
    float upY;
    float upZ;
    float forwardX;
    float forwardY;
    float forwardZ;
    // A push or slide's offset of the filmed picture in canvas pixels, taken
    // off the canvas pixel; a wipe (1, else 0), its progress, whether this is
    // the incoming half, and its direction (`TransitionCode`).
    float offsetX;
    float offsetY;
    float wipe;
    float wipeProgress;
    float wipeIncoming;
    float wipeDirX;
    float wipeDirY;
    float reserved0;
    float reserved1;
};

struct StageCompositeUniforms {
    float blendMode;
    float opacity;
    float hlg;
    float linear;
    float destWidth;
    float destHeight;
    // The level's transition (`TransitionCode`); only the two fades are read
    // here, and `liftedWhite` is Fade Through White's white in HLG (HD-13 (f)).
    float transitionKind;
    float transitionProgress;
    float transitionIncoming;
    float liftedWhite;
    // Bloom's mix (0: no bloom and no spill) and threshold in reference
    // whites, the exposure's gain and the shoulder (ST-13 as amended at ST6
    // (c)–(e)); each skipped by an exact test at its default.
    float bloom;
    float threshold;
    float gain;
    float shoulder;
    float reserved0;
    float reserved1;
};

// The light block at `buffer(2)` of the film and lens passes (ST-13 as amended
// at ST6 (b)), mirrored by `StageLightUniforms` in `StagePipelines.swift` FIELD
// FOR FIELD: 12 floats, 48 bytes. `dir` is the unit vector toward the light in
// the CARD's frame and `sigma` its lobe's width in radians (the core's);
// `color` the light's colour as the canvas holds it; `strength` the level's
// strength times the colour's alpha; `hlg` 1 in an HLG project.
struct StageLightUniforms {
    float dirX;
    float dirY;
    float dirZ;
    float sigma;
    float colorR;
    float colorG;
    float colorB;
    float strength;
    float hlg;
    float reserved0;
    float reserved1;
    float reserved2;
};

// The sheen's constants (ST-13 as amended at ST6 (b)): Schlick's F0 for glass;
// sin 20°, the axis's angle from head-on at which the F0 term is whole; the
// spike's key light, in reference whites; and its environment term.
constant float kStageSheenF0 = 0.04;
constant float kStageSheenFull = 0.3420201433;
constant float kStageLightWhites = 1.8;
constant float kStageEnvironment = 0.04;

// Reference white in the pass's light: 1 in SDR, HLG's scene light at its
// 0.75 signal in HLG (spec §11 ST-8).
static inline float stageWhite(float hlg) {
    return hlg > 0.5 ? hlgInverseOETF(float3(0.75)).x : 1.0;
}

// The surface's pixel decoded: straight colour, the project's transfer
// undone (none on a linear canvas), over reference white, premultiplied
// again. Mips made from this are averages of light, not of code values.
fragment float4 framejob_stage_decode_fragment(ShadowVaryings in [[stage_in]],
                                               constant StageDecodeUniforms &u [[buffer(0)]],
                                               texture2d<float> surface [[texture(0)]]) {
    float4 p = surface.read(uint2(in.position.xy));
    float a = saturate(p.a);
    float3 c = p.rgb / max(a, 1e-4);
    if (u.linear < 0.5) {
        c = blendDecode(c, u.hlg);
    }
    c /= stageWhite(u.hlg);
    if (u.brightness != 1.0) {
        c *= u.brightness;
    }
    // Rounded to the half the surface holds here, to nearest, rather than by the
    // target's conversion on write, which can lose the last step of a white.
    return float4(half4(float4(c * a, a)));
}

// The film's geometry, shared by the pinhole and the lens (ST-11 as amended at
// ST4), each step in the pinhole's own order so its output is unchanged.
//
// The destination pixel `position` in canvas pixels, tested against the
// container's clip rectangle (`clipped`), moved by a push or slide, then in
// the container's pixels through the inverse of its placement.
static inline float2 stageContainerPixel(float2 position, constant StageFilmUniforms &u,
                                         thread bool &clipped) {
    float2 px = canvasPixels(position, float2(u.canvasPerDestX, u.canvasPerDestY));
    float2 canvasCentre = float2(u.canvasWidth, u.canvasHeight) * 0.5;
    clipped = false;
    if (u.clipEnabled > 0.5) {
        float2 rel = rotate2(px - float2(u.clipX, u.clipY), -u.clipRotation);
        clipped = abs(rel.x) > u.clipW * 0.5 || abs(rel.y) > u.clipH * 0.5;
    }
    // A push or slide moves the filmed picture inside its clip rectangle, as a
    // flat layer moves inside its nest's: off the canvas pixel after the
    // rectangle's test, before the inverse placement, so nothing is resampled.
    px -= float2(u.offsetX, u.offsetY);
    float2 size = max(float2(u.sizeWidth, u.sizeHeight), float2(1.0));
    return rotate2(px - canvasCentre - float2(u.frameX, u.frameY), -u.frameRotation)
        / max(u.frameScale, 1e-4) + size * 0.5;
}

// The pinhole's ray through the container pixel `q`: forward times the lens in
// frame widths, plus the pixel's place on the frame along right and up. Its
// forward component is `focal`, so a point `k × dir` from the eye lies at view
// depth `k × focal`.
static inline float3 stageRay(float2 q, constant StageFilmUniforms &u) {
    float2 size = max(float2(u.sizeWidth, u.sizeHeight), float2(1.0));
    float fx = q.x / size.x - 0.5;
    float fy = (size.y * 0.5 - q.y) / size.x;
    return u.focal * float3(u.forwardX, u.forwardY, u.forwardZ)
        + fx * float3(u.rightX, u.rightY, u.rightZ) + fy * float3(u.upX, u.upY, u.upZ);
}

// A ray from `origin` along `dir` meeting the card's plane z = 0, as the uv of
// the card; `t` is the ray's parameter at the hit and `parallel` says it never
// meets the plane (its denominator guarded).
static inline float2 stageCardUV(float3 origin, float3 dir, constant StageFilmUniforms &u,
                                 thread float &t, thread bool &parallel) {
    parallel = abs(dir.z) < 1e-9;
    t = -origin.z / (parallel ? 1e-9 : dir.z);
    float3 hit = origin + t * dir;
    float2 card = max(float2(u.cardWidth, u.cardHeight), float2(1e-6));
    return float2(hit.x / card.x + 0.5, 0.5 - hit.y / card.y);
}

// A wipe's factor at the container pixel `q` (ST-8 as amended at ST3), the
// layer stage's rule with the container pixel in place of the layer's box, so
// it meets a flat partner's edge in the same container.
static inline float stageWipeFactor(float2 q, constant StageFilmUniforms &u) {
    float2 size = max(float2(u.sizeWidth, u.sizeHeight), float2(1.0));
    float2 at = q / size;
    float axis = abs(u.wipeDirY) > abs(u.wipeDirX) ? at.y : at.x;
    if (u.wipeDirX < 0.0 || u.wipeDirY < 0.0) {
        axis = 1.0 - axis;
    }
    float p = clamp(u.wipeProgress, 0.0, 1.0);
    float edge = smoothstep(p - 0.005, p + 0.005, axis);
    return u.wipeIncoming > 0.5 ? (1.0 - edge) : edge;
}

// The sheen's weight for a camera whose axis is `forward` (ST-13 as amended at
// ST6 (b)): Schlick's F with its F0 term faded in from head-on, `0.04 × ramp
// + 0.96 × m⁵`, `ramp` a smooth step of the axis's sine over sin 20° and `m`
// one less the cosine of its angle from the card's normal. 0 head-on, the
// spike's own F from 20° on, with no crease as a camera crosses head-on.
static inline float stageSheenWeight(float3 forward) {
    float s = min(1.0, length(forward.xy) / kStageSheenFull);
    float ramp = s * s * (3.0 - 2.0 * s);
    float m = clamp(1.0 + forward.z, 0.0, 1.0);
    float m2 = m * m;
    return kStageSheenF0 * ramp + (1.0 - kStageSheenF0) * m2 * m2 * m;
}

// One film or lens sample `c` (premultiplied, over reference white) with the
// stage's light on its glass (ST-13 as amended at ST6 (b)): `dir` the sample's
// ray, reflected in the card and compared with the light's direction for the
// lobe; the weight is the sample's CAMERA axis's, so a head-on frame's corners
// are not lit. Skipped exactly when the camera is head-on or the light's
// strength is 0, so the frame's bytes are the unlit ones.
static inline float4 stageSheen(float4 c, float3 dir, constant StageFilmUniforms &u,
                                constant StageLightUniforms &light) {
    float3 forward = float3(u.forwardX, u.forwardY, u.forwardZ);
    if ((forward.x == 0.0 && forward.y == 0.0) || light.strength == 0.0) {
        return c;
    }
    float3 d = normalize(dir);
    float3 r = float3(d.x, d.y, -d.z);
    float3 toward = float3(light.dirX, light.dirY, light.dirZ);
    float phi = atan2(length(cross(r, toward)), dot(r, toward));
    float x = phi / max(light.sigma, 1e-6);
    float lobe = exp(-0.5 * x * x);
    float3 colour = blendDecode(float3(light.colorR, light.colorG, light.colorB), light.hlg)
        / stageWhite(light.hlg);
    c.rgb += c.a * stageSheenWeight(forward) * light.strength * colour
        * (kStageLightWhites * lobe + kStageEnvironment);
    return c;
}

// The level filmed: the destination pixel in canvas pixels, then in the
// container's pixels through the inverse of its placement (transparent
// outside its clip rectangle), then the camera's ray through it meeting the
// card's plane z = 0, sampled trilinearly with anisotropy at the hit's uv;
// transparent where the ray does not meet the card in front or leaves it.
// No sub-pixel jitter: head-on, every sample lands on a texel centre (ST-8).
// Every fragment computes its uv, denominators guarded, and takes the uv's
// derivatives before any return, so the mip level and anisotropy are defined
// in every quad, along the card's outline and a clip edge included. The
// stage's light is added before the wipe's factor (ST-13 as amended at ST6).
fragment float4 framejob_stage_film_fragment(ShadowVaryings in [[stage_in]],
                                             constant StageFilmUniforms &u [[buffer(0)]],
                                             constant StageLightUniforms &light [[buffer(2)]],
                                             texture2d<float> linearSurface [[texture(0)]],
                                             sampler samp [[sampler(0)]]) {
    bool clipped;
    float2 q = stageContainerPixel(in.position.xy, u, clipped);
    float3 eye = float3(u.eyeX, u.eyeY, u.eyeZ);
    float3 dir = stageRay(q, u);
    float t;
    bool parallel;
    float2 uv = stageCardUV(eye, dir, u, t, parallel);
    float2 uvDx = dfdx(uv);
    float2 uvDy = dfdy(uv);
    if (clipped || parallel || t <= 0.0
        || uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
        return float4(0.0);
    }
    float4 c = stageSheen(linearSurface.sample(samp, uv, gradient2d(uvDx, uvDy)), dir, u, light);
    if (u.wipe > 0.5) {
        c *= stageWipeFactor(q, u);
    }
    // Rounded to nearest, as the decode's output is.
    return float4(half4(c));
}

// MARK: - Depth of field (spec §11 ST-11 as amended at ST4)

// The lens block, at `buffer(1)` of the five depth-of-field passes, mirrored by
// `StageLensUniforms` in `StageDepthPipelines.swift` FIELD FOR FIELD: 8
// floats, 32 bytes. `lensX`, `lensY` are this sample's lens point in card mm
// along the camera's right and up; `focus` the focus distance and `aperture`
// the opening's radius, card mm; `pxPerFrame` the destination pixels across
// one frame width; `cocCap` the largest circle of confusion, `taps` N and
// `tile` the tile's side, destination pixels.
struct StageLensUniforms {
    float lensX;
    float lensY;
    float focus;
    float aperture;
    float pxPerFrame;
    float cocCap;
    float taps;
    float tile;
};

// The golden angle, π(3 − √5): the lens points' and the taps' spiral.
constant float kStageGoldenAngle = 2.39996322972865332;

// The circle of confusion at the destination pixel `position`, in destination
// pixels: the thin lens's `aperture × focal × pxPerFrame × |1/z − 1/focus|`,
// capped, `z` the pinhole ray's view depth where it meets the card's plane.
// `inverseDepth` answers 1/z, 0 where the ray meets no plane in front. Depth
// is analytic — one plane — so no pass stores it.
static inline float stageCoc(float2 position, constant StageFilmUniforms &u,
                             constant StageLensUniforms &l, thread float &inverseDepth) {
    bool clipped;
    float2 q = stageContainerPixel(position, u, clipped);
    float3 eye = float3(u.eyeX, u.eyeY, u.eyeZ);
    float t;
    bool parallel;
    stageCardUV(eye, stageRay(q, u), u, t, parallel);
    inverseDepth = (parallel || t <= 0.0) ? 0.0 : 1.0 / (t * max(u.focal, 1e-6));
    float r = l.aperture * u.focal * l.pxPerFrame
        * abs(inverseDepth - 1.0 / max(l.focus, 1e-6));
    return min(r, l.cocCap);
}

// One accumulated sample: the ray from the lens point `eye + lensX·right +
// lensY·up` aimed at the pinhole ray's point at the focus distance, `eye +
// (focus ÷ focal)·dir`, sampled as the pinhole samples (clip, push or slide
// and wipe alike), premultiplied and NOT rounded: the additive pipeline sums N
// of them at 1/N each in `rgba32Float`.
fragment float4 framejob_stage_lens_fragment(ShadowVaryings in [[stage_in]],
                                             constant StageFilmUniforms &u [[buffer(0)]],
                                             constant StageLensUniforms &l [[buffer(1)]],
                                             constant StageLightUniforms &light [[buffer(2)]],
                                             texture2d<float> linearSurface [[texture(0)]],
                                             sampler samp [[sampler(0)]]) {
    bool clipped;
    float2 q = stageContainerPixel(in.position.xy, u, clipped);
    float3 eye = float3(u.eyeX, u.eyeY, u.eyeZ);
    float3 offset = l.lensX * float3(u.rightX, u.rightY, u.rightZ)
        + l.lensY * float3(u.upX, u.upY, u.upZ);
    float3 aim = (l.focus / max(u.focal, 1e-6)) * stageRay(q, u);
    float t;
    bool parallel;
    float2 uv = stageCardUV(eye + offset, aim - offset, u, t, parallel);
    float2 uvDx = dfdx(uv);
    float2 uvDy = dfdy(uv);
    if (clipped || parallel || t <= 0.0
        || uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
        return float4(0.0);
    }
    float4 c = stageSheen(linearSurface.sample(samp, uv, gradient2d(uvDx, uvDy)),
                          aim - offset, u, light);
    if (u.wipe > 0.5) {
        c *= stageWipeFactor(q, u);
    }
    return c;
}

// The accumulation (already the mean: each sample was added at 1/N) into the
// filmed target, rounded to nearest half as the film's output is.
fragment float4 framejob_stage_resolve_fragment(ShadowVaryings in [[stage_in]],
                                                texture2d<float> accumulated [[texture(0)]]) {
    return float4(half4(accumulated.read(uint2(in.position.xy))));
}

// Each tile's largest circle of confusion: the maximum of `stageCoc` over the
// tile's four corners, since 1/z is affine across the frame for a plane and
// |affine| is largest at a corner of a rectangle.
fragment float4 framejob_stage_tiles_fragment(ShadowVaryings in [[stage_in]],
                                              constant StageFilmUniforms &u [[buffer(0)]],
                                              constant StageLensUniforms &l [[buffer(1)]]) {
    float tile = max(l.tile, 1.0);
    float2 origin = floor(in.position.xy) * tile;
    float m = 0.0;
    float unused;
    for (int k = 0; k < 4; k++) {
        float2 corner = origin + tile * float2(float(k & 1), float(k >> 1));
        m = max(m, stageCoc(corner, u, l, unused));
    }
    return float4(m, 0.0, 0.0, 1.0);
}

// The 9 × 9 maximum of the tiles, so a tap's disc reaching a pixel from a
// neighbouring tile is gathered there.
fragment float4 framejob_stage_dilate_fragment(ShadowVaryings in [[stage_in]],
                                               texture2d<float> tiles [[texture(0)]]) {
    int2 c = int2(in.position.xy);
    int w = int(tiles.get_width());
    int h = int(tiles.get_height());
    float m = 0.0;
    for (int dy = -4; dy <= 4; dy++) {
        for (int dx = -4; dx <= 4; dx++) {
            int2 at = c + int2(dx, dy);
            if (at.x >= 0 && at.y >= 0 && at.x < w && at.y < h) {
                m = max(m, tiles.read(uint2(at)).r);
            }
        }
    }
    return float4(m, 0.0, 0.0, 1.0);
}

// The gathered method's pixel: N taps on the golden-angle disc of the dilated
// tile radius, read from the mipmapped pinhole picture at the taps' spacing. A
// tap counts when its own circle reaches this pixel; a tap farther than the
// pixel spreads no wider than the pixel's own circle; each counts by its area
// share over its own disc's area, the pixel itself first. Colour and coverage
// are summed together, PREMULTIPLIED, so a defocused edge fades with no
// fringe. The clip rectangle and the wipe apply to the gathered pixel.
fragment float4 framejob_stage_gather_fragment(ShadowVaryings in [[stage_in]],
                                               constant StageFilmUniforms &u [[buffer(0)]],
                                               constant StageLensUniforms &l [[buffer(1)]],
                                               texture2d<float> pinhole [[texture(0)]],
                                               texture2d<float> dilated [[texture(1)]],
                                               sampler samp [[sampler(0)]]) {
    float2 pix = in.position.xy;
    float2 size = float2(pinhole.get_width(), pinhole.get_height());
    uint tile = uint(max(l.tile, 1.0));
    uint2 at = uint2(pix);
    float wide = dilated.read(min(at / tile, uint2(dilated.get_width() - 1,
                                                   dilated.get_height() - 1))).r;
    float4 sum = pinhole.read(at, 0);
    if (wide >= 0.5) {
        float pixelInverseDepth;
        float rc = stageCoc(pix, u, l, pixelInverseDepth);
        int taps = max(int(l.taps + 0.5), 1);
        float share = M_PI_F * wide * wide / float(taps);
        float lod = log2(max(sqrt(share), 1.0));
        float rcFloor = max(rc, 0.5);
        float w0 = share / (M_PI_F * rcFloor * rcFloor);
        sum *= w0;
        float weights = w0;
        for (int i = 0; i < taps; i++) {
            float rad = wide * sqrt((float(i) + 0.5) / float(taps));
            float angle = float(i) * kStageGoldenAngle;
            float2 tap = pix + rad * float2(cos(angle), sin(angle));
            if (tap.x < 0.0 || tap.y < 0.0 || tap.x >= size.x || tap.y >= size.y) {
                continue;
            }
            float tapInverseDepth;
            float rt = stageCoc(tap, u, l, tapInverseDepth);
            if (tapInverseDepth < pixelInverseDepth) {
                rt = min(rt, rc);
            }
            float reach = clamp(rt - rad + 0.5, 0.0, 1.0);
            if (reach <= 0.0) {
                continue;
            }
            float rtFloor = max(rt, 0.5);
            float w = reach * share / (M_PI_F * rtFloor * rtFloor);
            sum += pinhole.sample(samp, tap / size, level(lod)) * w;
            weights += w;
        }
        sum /= weights;
    }
    bool clipped;
    float2 q = stageContainerPixel(pix, u, clipped);
    if (clipped) {
        return float4(0.0);
    }
    if (u.wipe > 0.5) {
        sum *= stageWipeFactor(q, u);
    }
    return float4(half4(sum));
}

// Bloom's soft threshold (ST-13 as amended at ST6 (c)): the straight colour `c`
// scaled by k(b) ÷ b, b its largest channel and e = b − threshold: 0 for e ≤ 0,
// e² ÷ 2w below w = threshold ÷ 2, e − w ÷ 2 above. The knee lies wholly above
// the threshold, so a white at the threshold keeps nothing.
static inline float3 stageBloomKept(float3 c, float threshold) {
    float b = max(c.r, max(c.g, c.b));
    float w = threshold * 0.5;
    float e = b - threshold;
    if (e <= 0.0 || b <= 0.0) {
        return float3(0.0);
    }
    float k = e < w ? e * e / (2.0 * w) : e - w * 0.5;
    return c * (k / b);
}

// The shoulder (ST-13 as amended at ST6 (d)), per channel: above the knee
// `peak × (1 − shoulder)`, `knee + span × (1 − exp(−(x − knee) ÷ span))`, span
// `peak × shoulder`, so values roll toward the output's peak.
static inline float3 stageShoulder(float3 x, float peak, float shoulder) {
    float span = peak * shoulder;
    float knee = peak - span;
    float3 rolled = knee + span * (1.0 - exp(-(x - knee) / max(span, 1e-6)));
    return select(x, rolled, x > knee);
}

// Bloom's spill `spill` (scene light, the canvas's own light) added over the
// finished pixel `r` as light (ST-13 as amended at ST6 (e)): over what `r`
// covers it is added to its decoded colour, over what it does not it is its
// own encoded light.
static inline float4 stageSpill(float4 r, float3 spill, float hlg, float linear) {
    float3 e = linear > 0.5 ? spill : blendEncode(spill, hlg);
    float3 own = r.rgb / max(r.a, 1e-4);
    float3 lit = linear > 0.5 ? own + spill : blendEncode(blendDecode(own, hlg) + spill, hlg);
    return float4(r.a * lit + (1.0 - r.a) * e, r.a + (1.0 - r.a) * max(e.r, max(e.g, e.b)));
}

// The bloom chain (ST-13 as amended at ST6 (c)), all reading the renderer's
// clamp-to-edge sampler, under `StageBloomUniforms` (`StageBloomPipelines.swift`,
// FIELD FOR FIELD: 8 floats, 32 bytes).
struct StageBloomUniforms {
    float threshold;
    float texelX;
    float texelY;
    float divisor;
    float add;
    float reserved0;
    float reserved1;
    float reserved2;
};

// The filmed picture's light above the threshold, times its coverage.
fragment float4 framejob_stage_bloom_threshold_fragment(ShadowVaryings in [[stage_in]],
                                                        constant StageBloomUniforms &u [[buffer(0)]],
                                                        texture2d<float> filmed [[texture(0)]]) {
    float4 f = filmed.read(uint2(in.position.xy));
    float a = saturate(f.a);
    return float4(a * stageBloomKept(f.rgb / max(a, 1e-4), u.threshold), 1.0);
}

// One half-size step: four bilinear taps at ±1 source texel around the
// target pixel's centre. The target is the source's size halved, rounded up.
fragment float4 framejob_stage_bloom_down_fragment(ShadowVaryings in [[stage_in]],
                                                   constant StageBloomUniforms &u [[buffer(0)]],
                                                   texture2d<float> source [[texture(0)]],
                                                   sampler samp [[sampler(0)]]) {
    float2 size = ceil(float2(source.get_width(), source.get_height()) * 0.5);
    float2 uv = in.position.xy / size;
    float2 t = float2(u.texelX, u.texelY);
    float3 sum = source.sample(samp, uv + float2(-t.x, -t.y)).rgb
        + source.sample(samp, uv + float2(t.x, -t.y)).rgb
        + source.sample(samp, uv + float2(-t.x, t.y)).rgb
        + source.sample(samp, uv + float2(t.x, t.y)).rgb;
    return float4(sum * 0.25, 1.0);
}

// One up step: a nine-tap tent (1 2 1 ⊗ 1 2 1 ÷ 16) of the smaller level at
// ±1 of its texels, plus this level's own (`own`, whose size is the target's)
// when `add` is 1, all over `divisor`.
fragment float4 framejob_stage_bloom_up_fragment(ShadowVaryings in [[stage_in]],
                                                 constant StageBloomUniforms &u [[buffer(0)]],
                                                 texture2d<float> smaller [[texture(0)]],
                                                 texture2d<float> own [[texture(1)]],
                                                 sampler samp [[sampler(0)]]) {
    float2 uv = in.position.xy / float2(own.get_width(), own.get_height());
    float2 t = float2(u.texelX, u.texelY);
    float3 sum = float3(0.0);
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            float w = float((2 - abs(dx)) * (2 - abs(dy)));
            sum += smaller.sample(samp, uv + float2(float(dx), float(dy)) * t).rgb * w;
        }
    }
    sum /= 16.0;
    if (u.add > 0.5) {
        sum += own.read(uint2(in.position.xy)).rgb;
    }
    return float4(sum / max(u.divisor, 1.0), 1.0);
}

// The filmed picture laid on the pass once: straight colour, with bloom mixed
// in, times the exposure's gain and rolled by the shoulder (each skipped at
// its default, ST-13 as amended at ST6 (d)), times reference white, the
// project's transfer applied (none on a linear canvas), faded as the layer
// stage fades a fade through black or white, clamped to the working range
// (PR-1), premultiplied, weighed by the level's opacity and its matte cut, and
// blended with the level's mode; then bloom's spill outside the card is added
// over the result as light, inside the level's own clip rectangle and off the
// half a wipe removed (`level`, the level's own film block, (e)). It reads the
// destination through `[[color(0)]]`, so its pipeline has blending OFF.
fragment float4 framejob_stage_composite_fragment(ShadowVaryings in [[stage_in]],
                                                  constant StageCompositeUniforms &u [[buffer(0)]],
                                                  constant StageFilmUniforms &level [[buffer(1)]],
                                                  texture2d<float> filmed [[texture(0)]],
                                                  texture2d<float> matte [[texture(1)]],
                                                  texture2d<float> bloom [[texture(2)]],
                                                  sampler samp [[sampler(0)]],
                                                  float4 dst [[color(0)]]) {
    float4 f = filmed.read(uint2(in.position.xy));
    float a = saturate(f.a);
    float3 c = f.rgb / max(a, 1e-4);
    float3 blurred = float3(0.0);
    if (u.bloom > 0.0) {
        blurred = bloom.read(uint2(in.position.xy)).rgb;
        float3 kept = stageBloomKept(c, u.threshold);
        c += u.bloom * (blurred - kept);
    }
    if (u.gain != 1.0) {
        c *= u.gain;
    }
    if (u.shoulder > 0.0) {
        float peak = 1.0 / stageWhite(u.hlg);
        c = stageShoulder(c, peak, u.shoulder);
    }
    c *= stageWhite(u.hlg);
    if (u.linear < 0.5) {
        c = blendEncode(c, u.hlg);
    }
    float keep = 1.0;
    int kind = int(u.transitionKind + 0.5);
    if (kind == kTransitionFadeBlack || kind == kTransitionFadeWhite) {
        float p = clamp(u.transitionProgress, 0.0, 1.0);
        float3 fade = kind == kTransitionFadeWhite
            ? (u.hlg > 0.5 ? float3(u.liftedWhite) : float3(1.0)) : float3(0.0);
        if (u.linear > 0.5) {
            fade = blendDecode(fade, u.hlg);
        }
        if (u.transitionIncoming > 0.5) {
            float w = clamp((p - 0.5) * 2.0, 0.0, 1.0);
            c = mix(fade, c, w);
            a *= p >= 0.5 ? 1.0 : 0.0;
            keep = p >= 0.5 ? w : 0.0;
        } else {
            float w = clamp(p * 2.0, 0.0, 1.0);
            c = mix(c, fade, w);
            a *= p < 0.5 ? 1.0 : 0.0;
            keep = p < 0.5 ? 1.0 - w : 0.0;
        }
    }
    c = saturate(c);
    float cover = matte.sample(samp, in.position.xy
        / max(float2(u.destWidth, u.destHeight), float2(1.0))).r;
    float4 src = float4(c * a, a) * saturate(u.opacity) * cover;
    float4 r = blendPremultiplied(int(u.blendMode + 0.5), src, dst);
    if (u.bloom > 0.0) {
        bool clipped;
        float2 q = stageContainerPixel(in.position.xy, level, clipped);
        float inside = clipped ? 0.0 : 1.0;
        float wiped = level.wipe > 0.5 ? stageWipeFactor(q, level) : 1.0;
        float3 spill = u.bloom * (1.0 - saturate(f.a)) * blurred * u.gain * stageWhite(u.hlg)
            * saturate(u.opacity) * cover * keep * inside * wiped;
        // No spill is no change: the round trip through the transfer is skipped exactly.
        if (max(spill.r, max(spill.g, spill.b)) > 0.0) {
            r = stageSpill(saturate(r), spill, u.hlg, u.linear);
        }
    }
    return saturate(r);
}

// MARK: - The qualifier (spec §11 GR-13)

// The adjustment pass's second uniform block, at `buffer(1)` of that pass
// only, so `LayerUniforms` does not grow for it. Mirrors `QualifierUniforms`
// in `QualifierProps.swift` field for field: sixteen scalar floats, 64
// bytes, the same layout contract as `LayerUniforms`. Each range is a group
// of four — enabled, then its three numbers (hue in degrees, the two levels
// in 0…1) — then `invert`, `selection` (draw `q` × coverage as grey instead
// of grading: Show Selection), `enabled` (0 skips the reading, so an
// unqualified pass weighs exactly as it did) and `blurred` (1: read `q` from
// the blurred map at `texture(0)` instead of computing it, spec §11 GR-35;
// the block's one reserved float until then).
struct QualifierUniforms {
    float hueEnabled;
    float hueCenter;
    float hueWidth;
    float hueSoftness;
    float satEnabled;
    float satLow;
    float satHigh;
    float satSoftness;
    float lumaEnabled;
    float lumaLow;
    float lumaHigh;
    float lumaSoftness;
    float invert;
    float selection;
    float enabled;
    float blurred;
    // 1 in an HLG project: Y′ by BT.2020's weights (spec §11 HD-13 (g)).
    float hlgOutput;
    // 1 on a linear canvas: the map encodes the destination before reading
    // it (spec §11 HD-16 (e)).
    float linearLight;
    float reserved1;
    float reserved2;
};

// 1 at or inside `edge`, falling to 0 across `softness` OUTSIDE it by
// Metal's Hermite `smoothstep`; a hard step at softness 0 (never
// `smoothstep(e, e, x)`, which is undefined).
static inline float qualifierFall(float x, float edge, float softness) {
    if (softness <= 0.0) {
        return x <= edge ? 1.0 : 0.0;
    }
    return 1.0 - smoothstep(edge, edge + softness, x);
}

// A level range: 1 from `low` to `high`, falling outside each edge.
static inline float qualifierLevel(float v, float low, float high, float softness) {
    return qualifierFall(low - v, 0.0, softness) * qualifierFall(v - high, 0.0, softness);
}

// The qualifier's weight `q` of an encoded, saturated, un-premultiplied
// colour (GR-13): HSV hue against the band (wrapping), times the chroma
// guard (no hue below C 0.02, full from 0.06); HSV saturation C / max
// times the near-black guard (dark noise reads unsaturated: 0 at V ≤ 0.03,
// full from 0.10); Y′ on Rec. 709's weights, BT.2020's in an HLG project
// (spec §11 HD-13 (g)). The product of the ranges present, then its
// complement when inverted. S and Y′ are saturated: a fast-math division can
// put C / max an ulp past 1, which a hard edge at 1 would refuse.
static inline float qualifierWeight(float3 c, constant QualifierUniforms &q) {
    float mx = max(c.r, max(c.g, c.b));
    float mn = min(c.r, min(c.g, c.b));
    float chroma = mx - mn;
    float w = 1.0;
    if (q.hueEnabled > 0.5) {
        float hue = hsvHue(c, mx, chroma);
        float d = abs(hue - q.hueCenter);
        d = min(d, 360.0 - d);
        w *= qualifierFall(d, 0.5 * q.hueWidth, q.hueSoftness);
        w *= smoothstep(0.02, 0.06, chroma);
    }
    if (q.satEnabled > 0.5) {
        float s = mx > 0.0 ? saturate(chroma / mx) : 0.0;
        s *= smoothstep(0.03, 0.10, mx);
        w *= qualifierLevel(s, q.satLow, q.satHigh, q.satSoftness);
    }
    if (q.lumaEnabled > 0.5) {
        float y = saturate(dot(c, gradeWeights(q.hlgOutput)));
        w *= qualifierLevel(y, q.lumaLow, q.lumaHigh, q.lumaSoftness);
    }
    return q.invert > 0.5 ? 1.0 - w : w;
}

// MARK: - The selection map (spec §11 GR-35)

// The qualifier's cleanup blur, first half: `q` of every destination pixel,
// read as the adjustment pass reads it (un-premultiplied, saturated), into an
// `r16Float` map of the destination's size (`Compositor+Selection.swift`),
// which `MPSImageGaussianBlur` then blurs into its pair. Only `q`: the
// coverage is multiplied after, unblurred, by the adjustment pass.
fragment float4 framejob_qualifier_map_fragment(ShadowVaryings in [[stage_in]],
                                               constant QualifierUniforms &q [[buffer(0)]],
                                               texture2d<float> destination [[texture(0)]]) {
    float4 dst = destination.read(uint2(in.position.xy));
    float a = saturate(dst.a);
    float3 c = saturate(dst.rgb / max(a, 1e-4));
    if (q.linearLight > 0.5) {
        c = blendEncode(c, q.hlgOutput);
    }
    return float4(qualifierWeight(c, q), 0.0, 0.0, 1.0);
}

// MARK: - The adjustment pass (spec §11 GR-6)

// An adjustment clip's layer: no texture, one full-frame quad, blending OFF.
// It reads what is already drawn behind it — the target `encodeLayers` is
// drawing into — un-premultiplies it, grades it as step 3's colour adjust
// (`gradeSample`, the chroma key off), steps 4c to 4d's `gradeSteps` and
// step 5's point filters would (the canvas's uv as the filters' local position), and
// premultiplies it back by the destination's own alpha, so alpha is
// preserved. The weight is the layer's opacity, its strength, times the
// matte coverage sampled as step 7c samples it, times the qualifier's `q`
// (spec §11 GR-13), read from the destination BEFORE the grade so the grade
// never moves what it selects — or, with `q.blurred` set, read from the
// blurred map at `texture(0)` the selection pass made from that same
// destination (spec §11 GR-35). With `q.selection` set the pass writes
// `q` × coverage as opaque grey instead (Show Selection); the coverage is
// never blurred. On a linear canvas (spec §11 HD-16 (e)) the destination is
// encoded before the qualifier and the grade read it and the graded colour
// decoded before the strength mix, which stays in linear light like every
// other opacity; Show Selection's grey is decoded, so the frame shows the
// grey it showed before.
fragment float4 framejob_adjust_fragment(ShadowVaryings in [[stage_in]],
                                        constant LayerUniforms &u [[buffer(0)]],
                                        constant QualifierUniforms &q [[buffer(1)]],
                                        float4 dst [[color(0)]],
                                        texture2d<float> selectionMap [[texture(0)]],
                                        texture2d<float> matte [[texture(1)]],
                                        texture3d<float> look [[texture(2)]],
                                        texture2d<float> curves [[texture(3)]],
                                        sampler samp [[sampler(0)]]) {
    float a = saturate(dst.a);
    float3 c = saturate(dst.rgb / max(a, 1e-4));
    bool linear = u.linearLight > 0.5;
    if (linear) {
        c = blendEncode(c, u.hlgOutput);
    }
    float2 local = canvasPixels(in.position.xy, float2(u.canvasPerDestX, u.canvasPerDestY))
        / max(float2(u.canvasWidth, u.canvasHeight), float2(1.0));
    float coverage = matte.sample(samp, local).r;
    float selected = 1.0;
    if (q.enabled > 0.5) {
        selected = q.blurred > 0.5 ? selectionMap.read(uint2(in.position.xy)).r
            : qualifierWeight(c, q);
    }
    if (q.selection > 0.5) {
        float3 grey = float3(saturate(selected * coverage));
        return float4(linear ? blendDecode(grey, u.hlgOutput) : grey, 1.0);
    }
    c = gradeSample(c, 1.0, u).rgb;
    c = gradeSteps(c, u, curves, look, samp);
    for (int i = 0; i < 4; ++i) {
        float2 slot = filterSlot(u, i);
        c = pointFilter(int(slot.x + 0.5), clamp(slot.y, 0.0, 1.0), c, local);
    }
    c = saturate(c);
    if (linear) {
        c = blendDecode(c, u.hlgOutput);
    }
    float4 g = float4(c * a, a);
    float w = saturate(u.opacity * coverage * selected);
    return mix(dst, g, w);
}

// MARK: - The input pass (spec §11 GR-15)

// Step 0: one source frame converted once per frame into a pooled
// `rgba16Float` target the layer stage samples instead (`Compositor+Input
// .swift`). Only the STANDARDS' and the MAKERS' constants live here — the
// BT.2100 HLG inverse OETF's a, b, c; SMPTE ST 2084's m1, m2, c1, c2, c3 (as
// BT.2100 reproduces them); the BT.2020 and BT.709 luminance weights; and the
// camera log curves' constants from Apple's, Sony's and Panasonic's own
// documents (spec §11 GR-16's append) — with the formulas' shapes. Every
// number Frame Job chose or derived (the system gamma and gain, the knee, the
// whites, PQ's reference white, log's exposure and code domains, the matrix)
// arrives in the uniform block from `InputConversions.swift`.
//
// The block is mirrored FIELD FOR FIELD by `InputUniforms` in
// `Compositor+Input.swift`, under `LayerUniforms`' layout contract (scalars
// only, a multiple of 16 bytes: 28 floats, 112 bytes). The matrix is row-major:
// source → BT.709, or source → BT.2020 in an HLG project.
struct InputUniforms {
    float kind;
    float premultiplied;
    float systemGamma;
    float hlgGain;
    float knee;
    float white;
    float nitsScale;
    float encodePower;
    float decodePower;
    float exposure;
    float codeScale;
    float codeOffset;
    float m00;
    float m01;
    float m02;
    float m10;
    float m11;
    float m12;
    float m20;
    float m21;
    float m22;
    float output;        // 1 in an HLG project (spec §11 HD-2): the HLG ending
    float liftScale;     // 203/1000, the lift's SDR white over HLG's peak
    float ootfGamma;     // 1.2, BT.2100's nominal system gamma
    float eetfSourcePQ;  // BT.2390's EETF: the peak's PQ signal; 0 = none
    float eetfMaxLum;    // the 1,000 cd/m² target's signal over it
    float eetfKnee;      // KS = 1.5·maxLum − 0.5
    float decodeToe;     // 1/16: Core Media 709's γ curve's toe, max(s/16, s^γ)
};

// `InputUniforms.kind`, mirrored by `InputUniforms.hlg`… in Swift.
constant int kInputHLG     = 1;
constant int kInputPQ      = 2;
constant int kInputSDRWide = 3;
constant int kInputSRGB    = 4;
constant int kInputAppleLog = 5;
constant int kInputSlog3   = 6;
constant int kInputVlog    = 7;
constant int kInputLUT     = 8;
// 9 is SDR into an HLG project (`InputUniforms.sdr`, HD-3's lift), which only
// `inputToHLG`'s SDR ending reads, with the other SDR arms.
constant int kInputCanonLog2 = 10;
constant int kInputCanonLog3 = 11;

// (BT.2100's HLG constants, the luminance weights, the gamut lift
// `inputLift` and the shoulder `inputShoulder` are declared above the grade,
// `MARK: - HLG`.)
// SMPTE ST 2084 (BT.2100's PQ): m1 = 2610/16384, m2 = 2523/4096 × 128,
// c1 = 3424/4096, c2 = 2413/4096 × 32, c3 = 2392/4096 × 32.
constant float kPqM1 = 0.1593017578125;
constant float kPqM2 = 78.84375;
constant float kPqC1 = 0.8359375;
constant float kPqC2 = 18.8515625;
constant float kPqC3 = 18.6875;
// IEC 61966-2-1, the sRGB EOTF's break and its two pieces' constants.
constant float kSrgbBreak = 0.04045;
constant float kSrgbSlope = 12.92;
constant float kSrgbOffset = 0.055;
constant float kSrgbGamma = 2.4;
// Apple Log (Apple's Apple Log 2 White Paper, September 2025, whose curve is
// Apple Log's): R0, Rt, c, β, γ, δ of P = γ·log2(R + β) + δ above Rt and
// c·(R − R0)² below it.
constant float kAppleLogR0 = -0.05641088;
constant float kAppleLogRt = 0.01;
constant float kAppleLogC = 47.28711236;
constant float kAppleLogBeta = 0.00964052;
constant float kAppleLogGamma = 0.08550479;
constant float kAppleLogDelta = 0.69336945;
// S-Log3 (Sony's Technical Summary for S-Gamut3.Cine/S-Log3 and
// S-Gamut3/S-Log3), in 10-bit code values: the break, black (0 %) and 18 %
// grey, the log's scale, and the reflection at the break.
constant float kSlog3Break = 171.2102946929;
constant float kSlog3Black = 95.0;
constant float kSlog3Grey = 420.0;
constant float kSlog3Scale = 261.5;
constant float kSlog3BreakReflection = 0.01125;
// V-Log (Panasonic's V-Log/V-Gamut Reference Manual, Rev. 1.0): cut2, b, c,
// d of the log piece, and the linear piece's slope and offset.
constant float kVlogCut2 = 0.181;
constant float kVlogB = 0.00873;
constant float kVlogC = 0.241514;
constant float kVlogD = 0.598206;
constant float kVlogSlope = 5.6;
constant float kVlogOffset = 0.125;
// Canon Log 2 (Canon's *Canon Log Gamma Curves* white paper, November 1st,
// 2018, Appendix [2]; spec §11 HD-17 (c)): x = ±(10^(±(y − C)/A) − 1)/B on
// either side of the break y = C.
constant float kCanonLog2A = 0.24136077;
constant float kCanonLog2B = 87.099375;
constant float kCanonLog2C = 0.092864125;
constant float kCanonLog2Break = 0.092864125;
// Canon Log 3 (the same paper, Appendix [3]): a log piece below the low
// break, a straight piece between the breaks, a log piece above the high one.
constant float kCanonLog3A = 0.36726845;
constant float kCanonLog3B = 14.98325;
constant float kCanonLog3LowC = 0.12783901;
constant float kCanonLog3HighC = 0.12240537;
constant float kCanonLog3Slope = 1.9754798;
constant float kCanonLog3LinearC = 0.12512219;
constant float kCanonLog3BreakLow = 0.097465473;
constant float kCanonLog3BreakHigh = 0.15277891;
// Canon's reflection is its scene linear × 0.9 (HD-17 (d)).
constant float kCanonReflection = 0.9;

// The PQ EOTF (ST 2084): signal clamped to 0…1 → light, 1.0 at 10,000 cd/m².
static float3 pqEOTF(float3 signal) {
    float3 p = pow(clamp(signal, 0.0, 1.0), 1.0 / kPqM2);
    return pow(max(p - kPqC1, 0.0) / (kPqC2 - kPqC3 * p), 1.0 / kPqM1);
}

// The sRGB EOTF (IEC 61966-2-1), per channel, of a signal floored at 0.
static float3 srgbEOTF(float3 signal) {
    float3 s = max(signal, 0.0);
    float3 low = s / kSrgbSlope;
    float3 high = pow((s + kSrgbOffset) / (1.0 + kSrgbOffset), kSrgbGamma);
    return select(high, low, s <= kSrgbBreak);
}

// Apple Log's decoding function (the paper's): P → scene reflection R;
// below 0, R0.
static float3 appleLogInverse(float3 p) {
    float span = kAppleLogRt - kAppleLogR0;
    float pt = kAppleLogC * span * span;
    float3 high = exp2((p - kAppleLogDelta) / kAppleLogGamma) - kAppleLogBeta;
    float3 low = sqrt(max(p, 0.0) / kAppleLogC) + kAppleLogR0;
    return select(select(high, low, p < pt), float3(kAppleLogR0), p < 0.0);
}

// S-Log3 to scene linear reflection (Sony's): y = code/1023.
static float3 slog3Inverse(float3 y) {
    float3 code = y * 1023.0;
    float3 high = exp10((code - kSlog3Grey) / kSlog3Scale) * (0.18 + 0.01) - 0.01;
    float3 low = (code - kSlog3Black) * kSlog3BreakReflection / (kSlog3Break - kSlog3Black);
    return select(high, low, code < kSlog3Break);
}

// V-Log to scene linear reflection (Panasonic's §3.2): in = code/1023.
static float3 vlogInverse(float3 v) {
    float3 high = exp10((v - kVlogD) / kVlogC) - kVlogB;
    float3 low = (v - kVlogOffset) / kVlogSlope;
    return select(high, low, v < kVlogCut2);
}

// Canon Log 2 to scene reflection (Canon's): y the normalized signal.
static float3 canonLog2Inverse(float3 y) {
    float3 high = (exp10((y - kCanonLog2C) / kCanonLog2A) - 1.0) / kCanonLog2B;
    float3 low = -(exp10((kCanonLog2C - y) / kCanonLog2A) - 1.0) / kCanonLog2B;
    return kCanonReflection * select(high, low, y < kCanonLog2Break);
}

// Canon Log 3 to scene reflection (Canon's): y the normalized signal.
static float3 canonLog3Inverse(float3 y) {
    float3 low = -(exp10((kCanonLog3LowC - y) / kCanonLog3A) - 1.0) / kCanonLog3B;
    float3 middle = (y - kCanonLog3LinearC) / kCanonLog3Slope;
    float3 high = (exp10((y - kCanonLog3HighC) / kCanonLog3A) - 1.0) / kCanonLog3B;
    float3 x = select(select(high, middle, y <= kCanonLog3BreakHigh), low,
                      y < kCanonLog3BreakLow);
    return kCanonReflection * x;
}

// Whether `kind` is a built-in camera log curve: 5–7, 10 and 11.
static bool inputIsLog(int kind) {
    return (kind >= kInputAppleLog && kind <= kInputVlog) || kind == kInputCanonLog2
        || kind == kInputCanonLog3;
}

// A built-in curve's inverse to scene reflection, by kind.
static float3 logInverse(int kind, float3 y) {
    if (kind == kInputAppleLog) {
        return appleLogInverse(y);
    }
    if (kind == kInputSlog3) {
        return slog3Inverse(y);
    }
    if (kind == kInputCanonLog2) {
        return canonLog2Inverse(y);
    }
    if (kind == kInputCanonLog3) {
        return canonLog3Inverse(y);
    }
    return vlogInverse(y);
}

// The uniform block's source → BT.709 matrix, row-major, applied to `c`.
static float3 inputMatrix(constant InputUniforms &u, float3 c) {
    return float3(dot(float3(u.m00, u.m01, u.m02), c),
                  dot(float3(u.m10, u.m11, u.m12), c),
                  dot(float3(u.m20, u.m21, u.m22), c));
}

// BT.2100's inverse OOTF at system gamma `gamma` on BT.2020 luminance:
// display light (1 at the nominal peak) → scene light, E = Fd·Yd^((1−γ)/γ).
static float3 hlgInverseOOTF(float3 display, float gamma) {
    float yd = dot(display, kLuma2020);
    return yd > 0.0 ? display * pow(yd, (1.0 - gamma) / gamma) : float3(0.0);
}

// BT.2390's EETF on a PQ signal (spec §11 HD-13 (c)): Lb 0, the target
// 1,000 cd/m², `KS = 1.5·maxLum − 0.5` and its Hermite spline, on the signal
// over the source's peak (held at 1), back on the PQ scale.
static float3 pqEETF(float3 signal, constant InputUniforms &u) {
    float3 e1 = min(clamp(signal, 0.0, 1.0) / u.eetfSourcePQ, 1.0);
    float ks = u.eetfKnee;
    float3 t = (e1 - ks) / (1.0 - ks);
    float3 t2 = t * t;
    float3 t3 = t2 * t;
    float3 spline = (2.0 * t3 - 3.0 * t2 + 1.0) * ks + (t3 - 2.0 * t2 + t) * (1.0 - ks)
                  + (-2.0 * t3 + 3.0 * t2) * u.eetfMaxLum;
    return min(select(spline, e1, e1 < ks), 1.0) * u.eetfSourcePQ;
}

// Step 0 in an HLG project (spec §11 HD-2, HD-13 (a)–(e)), every arm into
// HLG-encoded BT.2020 by the block's matrix: HLG over P3 or BT.709 in scene
// light; PQ as display light at 1,000 cd/m² (the EETF above it); camera log
// in scene light at `exposure` with no shoulder; every SDR arm — BT.709 and
// untagged (`kInputSDR`), sRGB, wide-gamut SDR and a LUT's Rec. 709 output —
// by HD-3's lift: its decode, the matrix, × `liftScale`, the inverse OOTF.
static float3 inputToHLG(float3 signal, int kind, constant InputUniforms &u,
                         texture3d<float> lut) {
    if (kind == kInputHLG) {
        return hlgOETF(max(inputMatrix(u, hlgInverseOETF(signal)), 0.0));
    }
    if (kind == kInputPQ) {
        float3 s = u.eetfSourcePQ > 0.0 ? pqEETF(signal, u) : signal;
        float3 display = max(inputMatrix(u, min(pqEOTF(s) * u.nitsScale, 1.0)), 0.0);
        return hlgOETF(hlgInverseOOTF(display, u.ootfGamma));
    }
    if (inputIsLog(kind)) {
        float3 y = signal * u.codeScale + u.codeOffset;
        float3 r = logInverse(kind, y);
        return hlgOETF(max(inputMatrix(u, r * u.exposure), 0.0));
    }
    float3 encoded = signal;
    if (kind == kInputLUT) {
        constexpr sampler lutSampler(coord::normalized, filter::linear,
                                     address::clamp_to_edge);
        float n = float(lut.get_width());
        encoded = lut.sample(lutSampler, saturate(signal) * ((n - 1.0) / n) + 0.5 / n).rgb;
    }
    float3 linear = kind == kInputSRGB ? srgbEOTF(encoded)
        : max(max(encoded, 0.0) * u.decodeToe, pow(max(encoded, 0.0), u.decodePower));
    float3 display = max(inputMatrix(u, linear), 0.0) * u.liftScale;
    return hlgOETF(hlgInverseOOTF(display, u.ootfGamma));
}

// One texel of step 0, on STRAIGHT colour: a premultiplied source (its
// buffer labelled so) is divided by its alpha first, with the layer stage's
// own floor, and multiplied back after; alpha passes through. The target is
// the source's size, so the texel is read, not sampled.
fragment float4 framejob_input_fragment(ShadowVaryings in [[stage_in]],
                                       constant InputUniforms &u [[buffer(0)]],
                                       texture2d<float> source [[texture(0)]],
                                       texture3d<float> lut [[texture(1)]]) {
    float4 texel = source.read(uint2(in.position.xy));
    float a = texel.a;
    float3 signal = u.premultiplied > 0.5 ? texel.rgb / max(a, 1e-4) : texel.rgb;
    int kind = int(u.kind + 0.5);
    float3 rgb;
    if (u.output > 0.5) {
        // An HLG project's arms (spec §11 HD-2); an SDR project never comes here.
        rgb = inputToHLG(signal, kind, u, lut);
    } else if (kind == kInputSRGB) {
        // The sRGB arm (GR-15 as amended): the EOTF, the source's primaries
        // to BT.709 in linear light, then the encode (`encodePower`, the
        // inverse of the gamma ColorSync reads a converted frame through).
        float3 linear = max(inputMatrix(u, srgbEOTF(signal)), 0.0);
        rgb = pow(linear, u.encodePower);
    } else if (kind == kInputSDRWide) {
        // BT.1886's decode, the matrix, the encode; no lift and no shoulder:
        // the layer stage's clamp bounds it (spec §11 PR-1).
        float3 linear = inputMatrix(u, pow(max(signal, 0.0), u.decodePower));
        rgb = pow(max(linear, 0.0), u.encodePower);
    } else if (inputIsLog(kind)) {
        // Camera log (GR-16): the signal into the maker's code domain, the
        // maker's inverse to scene reflection, the exposure, the camera
        // gamut's matrix, the lift, the shoulder, the encode.
        float3 y = signal * u.codeScale + u.codeOffset;
        float3 r = logInverse(kind, y);
        float3 l = inputShoulder(inputLift(inputMatrix(u, r * u.exposure)), u.knee, u.white);
        rgb = pow(max(l, 0.0), u.encodePower);
    } else if (kind == kInputLUT) {
        // A `lut` media as the input conversion (GR-16): the signal sampled
        // trilinearly at the lattice's texel CENTRES (`gradeLook`'s way), its
        // output taken as encoded Rec. 709.
        constexpr sampler lutSampler(coord::normalized, filter::linear,
                                     address::clamp_to_edge);
        float n = float(lut.get_width());
        float3 coord = saturate(signal) * ((n - 1.0) / n) + 0.5 / n;
        rgb = lut.sample(lutSampler, coord).rgb;
    } else {
        float3 light = float3(0.0);
        if (kind == kInputHLG) {
            // BT.2100's OOTF shape with Frame Job's system gamma, then the gain.
            float3 e = hlgInverseOETF(signal);
            float ys = dot(e, kLuma2020);
            light = ys > 1e-6 ? u.hlgGain * e * pow(ys, u.systemGamma - 1.0) : float3(0.0);
        } else if (kind == kInputPQ) {
            // cd/m² over the reference white: reference white is 1.0.
            light = pqEOTF(signal) * u.nitsScale;
        }
        float3 l = inputShoulder(inputLift(inputMatrix(u, light)), u.knee, u.white);
        rgb = pow(max(l, 0.0), u.encodePower);
    }
    if (u.premultiplied > 0.5) {
        rgb *= a;
    }
    return float4(rgb, a);
}

// MARK: - The output pass (spec §11 HD-14 (b))

// `OutputUniforms` (`OutputTransform.swift`), sixteen bytes: `mode` 1 draws
// the SDR version, 2 PQ; `knee` is the SDR version's knee; `linearLight` 1
// when the destination holds linear light (spec §11 HD-16 (f)), `hlgOutput`
// 1 when that light is HLG's scene light.
struct OutputUniforms {
    float mode;
    float knee;
    float linearLight;
    float hlgOutput;
};

// ST 2084's inverse EOTF (BT.2100's PQ): light, 1 at 10,000 cd/m², clamped to
// 0…1, → signal.
static float3 pqInverseEOTF(float3 light) {
    float3 y = pow(clamp(light, 0.0, 1.0), kPqM1);
    return pow((kPqC1 + kPqC2 * y) / (1.0 + kPqC3 * y), kPqM2);
}

// An HLG project's finished frame as the key asked (spec §11 HD-4, HD-14):
// un-premultiplied (alpha 0 reads 0), scene light by HLG's inverse OETF,
// display light by BT.2100's OOTF (γ 1.2 on BT.2020 luminance, 1 = 1,000
// cd/m²). The SDR version: over reference white (× 1000/203), BT.2020 to
// BT.709, GR-15's gamut lift and shoulder at `knee` reaching 1 at 1000/203,
// then Core Media 709's encode with Core Graphics' toe — the inverse of HD-3's
// lift below the knee. PQ: display light at 1,000 cd/m² on ST 2084's scale.
// Premultiplied back by the destination's own alpha.
//
// A linear canvas (spec §11 HD-16 (f)) holds linear light: `mode` 0 encodes
// it by the project's own transfer (the sRGB encode, or HLG's OETF for an
// HLG master), and modes 1 and 2 take it as the scene light directly.
fragment float4 framejob_output_fragment(ShadowVaryings in [[stage_in]],
                                        float4 dst [[color(0)]],
                                        constant OutputUniforms &u [[buffer(0)]]) {
    float a = saturate(dst.a);
    float3 signal = a > 0.0 ? dst.rgb / a : float3(0.0);
    bool linear = u.linearLight > 0.5;
    if (linear && u.mode < 0.5) {
        return float4(blendEncode(signal, u.hlgOutput) * a, a);
    }
    float3 scene = linear ? saturate(signal) : hlgInverseOETF(saturate(signal));
    float ys = dot(scene, kLuma2020);
    float3 display = ys > 0.0 ? scene * pow(ys, kHlgNominalGamma - 1.0) : float3(0.0);
    float3 rgb;
    if (u.mode > 1.5) {
        rgb = pqInverseEOTF(display * 0.1);
    } else {
        float3 l = inputShoulder(inputLift(kBT2020ToBT709 * (display * kHlgPeakOverSDRWhite)),
                                 u.knee, kHlgPeakOverSDRWhite);
        l = max(l, 0.0);
        rgb = min(l * kCoreMedia709Toe, pow(l, 1.0 / kCoreMedia709Gamma));
    }
    return float4(rgb * a, a);
}

// MARK: - The look bake (spec §11 GR-7)

// One look's lattice: the identity lattice — texel (r, g, b) holds its own
// coordinate — run through the layer stage's own colour functions with the
// look's definition as their uniforms: step 3's colour adjust, step 4c's
// tone, then the split tone. Each runs only when its block is not neutral,
// so a neutral definition writes the identity exactly. `LookTextures`
// dispatches it once per definition and caches the texture.
kernel void framejob_look_bake(texture3d<float, access::write> lattice [[texture(0)]],
                              constant LayerUniforms &u [[buffer(0)]],
                              constant LookBakeUniforms &b [[buffer(1)]],
                              uint3 gid [[thread_position_in_grid]]) {
    uint n = lattice.get_width();
    if (gid.x >= n || gid.y >= n || gid.z >= n) {
        return;
    }
    float3 c = float3(gid) / float(max(n, 2u) - 1u);
    if (u.brightness != 0.0 || u.contrast != 0.0 || u.saturation != 0.0 || u.hue != 0.0) {
        c = gradeSample(c, 1.0, u).rgb;
    }
    if (u.toneEnabled > 0.5) {
        c = gradeTone(c, u);
    }
    if (b.shadowAmount != 0.0 || b.highlightAmount != 0.0) {
        c = lookSplitTone(c, b);
    }
    lattice.write(float4(saturate(c), 1.0), gid);
}

// MARK: - The cutout's guided filter (spec §11 CO-44)

// Mirrors `CutoutGuideUniforms` in `CutoutGuide.swift`, field for field.
struct CutoutGuideUniforms {
    float quarterTurns;
    float mirrored;
    float premultiplied;
    float hlgOutput;
    float keyReading;
    float axis;  // the box's: 0 across, 1 down
    float reserved0;
    float reserved1;
};

// CO-S3's: the box reaches 4 pixels each side at twice the mask's size.
constant int kCutoutPairs = 2;
constant float kCutoutEps = 0.01;

// (g, p, g·p, g·g) at each pixel of the pass: the guide from four reads over
// the pixel's own area, the mask from one.
kernel void framejob_cutout_moments(texture2d<float> source [[texture(0)]],
                                    texture2d<float> mask [[texture(1)]],
                                    texture2d<float, access::write> out [[texture(2)]],
                                    constant CutoutGuideUniforms &u [[buffer(0)]],
                                    sampler samp [[sampler(0)]],
                                    uint2 gid [[thread_position_in_grid]]) {
    uint2 n = uint2(out.get_width(), out.get_height());
    if (gid.x >= n.x || gid.y >= n.y) {
        return;
    }
    float2 size = float2(n);
    float g = 0.0;
    for (int i = 0; i < 4; i++) {
        float2 uv = (float2(gid) + 0.25 + 0.5 * float2(i & 1, i >> 1)) / size;
        g += 0.25 * cutoutGuide(source.sample(samp, orientedUV(uv, u.quarterTurns, u.mirrored)),
                                u.premultiplied, u.hlgOutput, u.keyReading);
    }
    float p = mask.sample(samp, (float2(gid) + 0.5) / size).r;
    out.write(float4(g, p, g * p, g * g), gid);
}

// The mean of nine pixels along one axis: the centre, then the pixels each
// side in pairs, a pair read once at its boundary, where the sampler answers
// its mean.
kernel void framejob_cutout_box(texture2d<float> source [[texture(0)]],
                                texture2d<float, access::write> out [[texture(1)]],
                                constant CutoutGuideUniforms &u [[buffer(0)]],
                                sampler samp [[sampler(0)]],
                                uint2 gid [[thread_position_in_grid]]) {
    uint2 n = uint2(out.get_width(), out.get_height());
    if (gid.x >= n.x || gid.y >= n.y) {
        return;
    }
    float2 size = float2(n);
    float2 at = float2(gid) + 0.5;
    float2 along = u.axis > 0.5 ? float2(0.0, 1.0) : float2(1.0, 0.0);
    float4 sum = source.sample(samp, at / size);
    for (int k = 0; k < kCutoutPairs; k++) {
        float2 d = along * (2.0 * float(k) + 1.5);
        sum += 2.0 * (source.sample(samp, (at + d) / size) + source.sample(samp, (at - d) / size));
    }
    out.write(sum / float(4 * kCutoutPairs + 1), gid);
}

// The line p ≈ a·g + b that fits each pixel's box best, `kCutoutEps` keeping a
// near 0 where the guide has no edge to follow.
kernel void framejob_cutout_solve(texture2d<float> mean [[texture(0)]],
                                  texture2d<float, access::write> out [[texture(1)]],
                                  uint2 gid [[thread_position_in_grid]]) {
    if (gid.x >= out.get_width() || gid.y >= out.get_height()) {
        return;
    }
    float4 m = mean.read(gid);
    float a = (m.z - m.x * m.y) / (max(m.w - m.x * m.x, 0.0) + kCutoutEps);
    out.write(float4(a, m.y - a * m.x, 0.0, 0.0), gid);
}
