// The stage-3d look spike's shaders: a picture on a card in 3D, filmed by a
// thin-lens camera, in linear light. Written from first principles for this
// spike (tools/proof/stage3d_spike/README.md); nothing here is copied.
//
// Geometry (mm): the card is the plane z = 0, centred on the origin, +X the
// picture's right, +Y its up. uv (0,0) is the picture's top-left. A pixel's
// pinhole ray is forward + x·right + y·up with x, y its offset from the centre
// over fPx; a lens point l on the unit disc moves the ray's origin to
// eye + apertureRadius·(l.x·right + l.y·up) and aims it at the pinhole ray's
// point at view depth s (the focus distance), so the focal plane holds still.

#include <metal_stdlib>
using namespace metal;

// One draw's camera and card. Every field is a float4 so Swift's SIMD4<Float>
// layout matches byte for byte.
struct Stage3DUniforms {
    float4 eye;      // xyz
    float4 right;    // xyz
    float4 up;       // xyz
    float4 forward;  // xyz
    float4 lens;     // xy lens point on the unit disc, zw sub-pixel jitter (px)
    float4 view;     // x width px, y height px, z fPx, w focus distance s (mm)
    float4 card;     // x width mm, y height mm, z corner radius mm, w aperture radius (mm)
    float4 light;    // xyz light position (mm), w intensity
    float4 glass;    // x light size sigma (rad), y pool, z environment, w pool width (mm)
    float4 misc;     // x emission gain, y draw weight, z circle-of-confusion cap px, w unused
};

// The post passes' parameters.
struct Stage3DPost {
    float4 p0;  // x width, y height, z fPx, w frame index
    float4 p1;  // x exposure EV, y shoulder knee, z vignette, w grain
    float4 p2;  // x bloom strength, y bloom threshold, z coc cap px, w gather taps
    float4 p3;  // x tile px, y view mode, z view a, w view b
    float4 p4;  // x destination width, y destination height, z bloom levels, w unused
};

constant float kNoHitDepth = 60000.0;
constant float kGoldenAngle = 2.39996322972865332;  // π (3 − √5)
constant float kPi = 3.14159265358979324;

struct Stage3DVaryings {
    float4 position [[position]];
};

vertex Stage3DVaryings stage3d_fullscreen_vertex(uint vid [[vertex_id]]) {
    // One triangle covering the target: (−1,−1), (3,−1), (−1,3).
    float2 p = float2(vid == 1 ? 3.0 : -1.0, vid == 2 ? 3.0 : -1.0);
    Stage3DVaryings out;
    out.position = float4(p, 0.0, 1.0);
    return out;
}

// ---- the card --------------------------------------------------------------

struct Stage3DHit {
    bool hit;        // the ray meets the plane in front of its origin
    float3 point;    // mm
    float3 dir;      // the ray's unit direction
    float depth;     // view depth from the eye along forward (mm)
    float2 uv;       // the picture's uv at the point
    float sdf;       // the rounded rectangle's signed distance (mm), < 0 inside
};

// The one function every pass finds the card through: the scene fragment
// samples the picture at `uv`, and the coc fragment writes the same `uv`.
static Stage3DHit stage3d_card_hit(constant Stage3DUniforms& u, float2 pixel) {
    Stage3DHit h;
    float x = (pixel.x - 0.5 * u.view.x) / u.view.z;
    float y = (0.5 * u.view.y - pixel.y) / u.view.z;
    float3 pinhole = u.forward.xyz + x * u.right.xyz + y * u.up.xyz;
    float3 target = u.eye.xyz + u.view.w * pinhole;
    float3 origin = u.eye.xyz + u.card.w * (u.lens.x * u.right.xyz + u.lens.y * u.up.xyz);
    float3 d = target - origin;
    h.dir = normalize(d);
    h.hit = false;
    h.point = float3(0.0);
    h.depth = kNoHitDepth;
    h.uv = float2(-1.0);
    h.sdf = 1e9;
    if (abs(d.z) < 1e-9) {
        return h;
    }
    float t = -origin.z / d.z;
    if (t <= 0.0) {
        return h;
    }
    float3 p = origin + t * d;
    h.hit = true;
    h.point = p;
    h.depth = dot(p - u.eye.xyz, u.forward.xyz);
    h.uv = float2(p.x / u.card.x + 0.5, 0.5 - p.y / u.card.y);
    float2 half_size = 0.5 * u.card.xy;
    float radius = u.card.z;
    float2 q = abs(p.xy) - (half_size - radius);
    h.sdf = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
    return h;
}

// Coverage one pixel wide across the rounded edge.
static float stage3d_coverage(Stage3DHit h) {
    float w = max(fwidth(h.sdf), 1e-6);
    return h.hit ? clamp(0.5 - h.sdf / w, 0.0, 1.0) : 0.0;
}

// Schlick's approximation with F0 = 0.04 (glass).
static float stage3d_fresnel(float cos_theta) {
    float m = clamp(1.0 - cos_theta, 0.0, 1.0);
    float m2 = m * m;
    return 0.04 + 0.96 * m2 * m2 * m;
}

fragment float4 stage3d_scene_fragment(Stage3DVaryings in [[stage_in]],
                                       constant Stage3DUniforms& u [[buffer(0)]],
                                       texture2d<float> picture [[texture(0)]],
                                       sampler pictureSampler [[sampler(0)]]) {
    Stage3DHit h = stage3d_card_hit(u, in.position.xy + u.lens.zw);
    float coverage = stage3d_coverage(h);
    float weight = u.misc.y;
    if (!h.hit) {
        return float4(0.0, 0.0, 0.0, kNoHitDepth) * weight;
    }
    float3 n = float3(0.0, 0.0, 1.0);
    float cos_theta = clamp(-h.dir.z, 0.0, 1.0);
    float fresnel = stage3d_fresnel(cos_theta);
    // The key light: a soft disc above the card, seen in the reflected view ray.
    float3 reflected = reflect(h.dir, n);
    float3 to_light = normalize(u.light.xyz - h.point);
    float angle = acos(clamp(dot(reflected, to_light), -1.0, 1.0));
    float sigma = max(u.glass.x, 1e-4);
    float sheen = u.light.w * exp(-0.5 * (angle * angle) / (sigma * sigma));
    // The pool: the light's diffuse spread on the glass under it.
    float2 off = h.point.xy - u.light.xy;
    float pool_w = max(u.glass.w, 1e-3);
    float pool = u.glass.y * exp(-0.5 * dot(off, off) / (pool_w * pool_w));
    float3 glass = fresnel * (sheen + u.glass.z) + pool;
    float3 emitted = picture.sample(pictureSampler, h.uv).rgb * u.misc.x * (1.0 - fresnel);
    float3 radiance = (emitted + glass) * coverage;
    return float4(radiance, h.depth) * weight;
}

// The accumulation (rgba32Float) copied to the working depth.
fragment float4 stage3d_resolve_fragment(Stage3DVaryings in [[stage_in]],
                                         texture2d<float> accumulation [[texture(0)]]) {
    return accumulation.read(uint2(in.position.xy));
}

// ---- depth of field: gathered ------------------------------------------------

static float stage3d_coc_radius(float z, float s, constant Stage3DUniforms& u) {
    float r = u.card.w * u.view.z * abs(z - s) / max(s * z, 1e-6);
    return min(r, u.misc.z);
}

// r = the circle of confusion (px) at the pinhole scene's depth; g, b = the
// card uv at the pixel; a = the coverage.
fragment float4 stage3d_coc_fragment(Stage3DVaryings in [[stage_in]],
                                     constant Stage3DUniforms& u [[buffer(0)]],
                                     texture2d<float> scene [[texture(0)]]) {
    uint2 ip = uint2(in.position.xy);
    float z = scene.read(ip, 0).a;
    float r = stage3d_coc_radius(z, u.view.w, u);
    Stage3DHit h = stage3d_card_hit(u, in.position.xy + u.lens.zw);
    float coverage = stage3d_coverage(h);
    return float4(r, h.uv.x, h.uv.y, coverage);
}

// Each tile's largest r.
fragment float4 stage3d_coc_tile_fragment(Stage3DVaryings in [[stage_in]],
                                          constant Stage3DPost& p [[buffer(0)]],
                                          texture2d<float> coc [[texture(0)]]) {
    uint tile = uint(p.p3.x);
    uint2 origin = uint2(in.position.xy) * tile;
    uint w = coc.get_width();
    uint h = coc.get_height();
    float m = 0.0;
    for (uint y = origin.y; y < min(origin.y + tile, h); y++) {
        for (uint x = origin.x; x < min(origin.x + tile, w); x++) {
            m = max(m, coc.read(uint2(x, y)).r);
        }
    }
    return float4(m, 0.0, 0.0, 1.0);
}

// The 9 × 9 maximum of the tiles.
fragment float4 stage3d_coc_dilate_fragment(Stage3DVaryings in [[stage_in]],
                                            texture2d<float> tiles [[texture(0)]]) {
    int2 c = int2(in.position.xy);
    int w = int(tiles.get_width());
    int h = int(tiles.get_height());
    float m = 0.0;
    for (int dy = -4; dy <= 4; dy++) {
        for (int dx = -4; dx <= 4; dx++) {
            int2 q = c + int2(dx, dy);
            if (q.x >= 0 && q.y >= 0 && q.x < w && q.y < h) {
                m = max(m, tiles.read(uint2(q)).r);
            }
        }
    }
    return float4(m, 0.0, 0.0, 1.0);
}

// A disc gathered on a golden-angle spiral whose radius is the dilated
// maximum: a tap counts when its own disc reaches this pixel; one behind the
// pixel spreads no wider than the pixel's own; each counts by its area share
// over its own disc's area.
fragment float4 stage3d_gather_fragment(Stage3DVaryings in [[stage_in]],
                                        constant Stage3DPost& p [[buffer(0)]],
                                        texture2d<float> scene [[texture(0)]],
                                        texture2d<float> coc [[texture(1)]],
                                        texture2d<float> dilated [[texture(2)]],
                                        sampler linearSampler [[sampler(0)]]) {
    float2 pix = in.position.xy;
    uint2 ip = uint2(pix);
    float2 size = p.p0.xy;
    uint tile = uint(p.p3.x);
    float big_r = dilated.read(ip / tile).r;
    float4 centre = scene.read(ip, 0);
    if (big_r < 0.5) {
        return centre;
    }
    float rc = coc.read(ip).r;
    float zc = centre.a;
    int taps = int(p.p2.w);
    float share = kPi * big_r * big_r / float(taps);
    float spacing = sqrt(share);
    float lod = log2(max(spacing, 1.0));
    float rc_floor = max(rc, 0.5);
    float w0 = share / (kPi * rc_floor * rc_floor);
    float3 sum = centre.rgb * w0;
    float wsum = w0;
    for (int i = 0; i < taps; i++) {
        float rad = big_r * sqrt((float(i) + 0.5) / float(taps));
        float ang = float(i) * kGoldenAngle;
        float2 q = pix + rad * float2(cos(ang), sin(ang));
        if (q.x < 0.0 || q.y < 0.0 || q.x >= size.x || q.y >= size.y) {
            continue;
        }
        uint2 iq = uint2(q);
        float rt = coc.read(iq).r;
        float zt = scene.read(iq, 0).a;
        if (zt > zc) {
            rt = min(rt, rc);
        }
        float reach = clamp(rt - rad + 0.5, 0.0, 1.0);
        if (reach <= 0.0) {
            continue;
        }
        float rt_floor = max(rt, 0.5);
        float w = reach * share / (kPi * rt_floor * rt_floor);
        float3 c = scene.sample(linearSampler, q / size, level(lod)).rgb;
        sum += c * w;
        wsum += w;
    }
    return float4(sum / wsum, zc);
}

// ---- bloom -------------------------------------------------------------------

static float3 stage3d_bloom_threshold(float3 c, float threshold) {
    if (threshold <= 0.0) {
        return c;
    }
    float b = max(c.r, max(c.g, c.b));
    float knee = 0.5 * threshold;
    float excess = b - threshold;
    float kept;
    if (excess <= -knee) {
        kept = 0.0;
    } else if (excess >= knee) {
        kept = excess;
    } else {
        kept = (excess + knee) * (excess + knee) / (4.0 * knee);
    }
    return c * (kept / max(b, 1e-6));
}

// T: the part of the scene above the soft threshold.
fragment float4 stage3d_bloom_prefilter_fragment(Stage3DVaryings in [[stage_in]],
                                                 constant Stage3DPost& p [[buffer(0)]],
                                                 texture2d<float> scene [[texture(0)]]) {
    float3 c = max(scene.read(uint2(in.position.xy)).rgb, 0.0);
    return float4(stage3d_bloom_threshold(c, p.p2.y), 1.0);
}

// Half size by four bilinear taps, each the mean of a 2 × 2 block.
fragment float4 stage3d_bloom_down_fragment(Stage3DVaryings in [[stage_in]],
                                            constant Stage3DPost& p [[buffer(0)]],
                                            texture2d<float> src [[texture(0)]],
                                            sampler linearSampler [[sampler(0)]]) {
    float2 uv = in.position.xy / p.p4.xy;
    float2 texel = 1.0 / float2(src.get_width(), src.get_height());
    float3 c = src.sample(linearSampler, uv + texel * float2(-1.0, -1.0)).rgb
             + src.sample(linearSampler, uv + texel * float2(1.0, -1.0)).rgb
             + src.sample(linearSampler, uv + texel * float2(-1.0, 1.0)).rgb
             + src.sample(linearSampler, uv + texel * float2(1.0, 1.0)).rgb;
    return float4(0.25 * c, 1.0);
}

// The level here plus the smaller level, read through a nine-tap tent;
// p4.z = the divisor (1 between levels, the level count at the last step).
// `level` is unbound at the last step, which writes the tent alone.
fragment float4 stage3d_bloom_up_fragment(Stage3DVaryings in [[stage_in]],
                                          constant Stage3DPost& p [[buffer(0)]],
                                          texture2d<float> smaller [[texture(0)]],
                                          texture2d<float> level [[texture(1)]],
                                          sampler linearSampler [[sampler(0)]]) {
    float2 uv = in.position.xy / p.p4.xy;
    float2 texel = 1.0 / float2(smaller.get_width(), smaller.get_height());
    float3 c = float3(0.0);
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            float w = float((2 - abs(dx)) * (2 - abs(dy)));
            c += w * smaller.sample(linearSampler, uv + texel * float2(dx, dy)).rgb;
        }
    }
    c /= 16.0;
    if (p.p4.w > 0.5) {
        c += level.read(uint2(in.position.xy)).rgb;
    }
    return float4(c / max(p.p4.z, 1.0), 1.0);
}

// ---- the finish --------------------------------------------------------------

static float stage3d_shoulder(float x, float knee) {
    if (x <= knee) {
        return x;
    }
    float span = 1.0 - knee;
    return knee + span * (1.0 - exp(-(x - knee) / span));
}

static float stage3d_srgb_encode(float x) {
    x = clamp(x, 0.0, 1.0);
    return x <= 0.0031308 ? 12.92 * x : 1.055 * pow(x, 1.0 / 2.4) - 0.055;
}

static float3 stage3d_srgb_encode3(float3 c) {
    return float3(stage3d_srgb_encode(c.r), stage3d_srgb_encode(c.g), stage3d_srgb_encode(c.b));
}

// An integer hash: multiply, xor-shift, three rounds.
static uint stage3d_hash(uint x) {
    x ^= x >> 16;
    x *= 0x7feb352dU;
    x ^= x >> 15;
    x *= 0x846ca68bU;
    x ^= x >> 16;
    return x;
}

fragment float4 stage3d_finish_fragment(Stage3DVaryings in [[stage_in]],
                                        constant Stage3DPost& p [[buffer(0)]],
                                        texture2d<float> scene [[texture(0)]],
                                        texture2d<float> threshold [[texture(1)]],
                                        texture2d<float> bloom [[texture(2)]]) {
    uint2 ip = uint2(in.position.xy);
    float3 c = scene.read(ip).rgb;
    float strength = p.p2.x;
    if (strength > 0.0) {
        c += strength * (bloom.read(ip).rgb - threshold.read(ip).rgb);
    }
    c = max(c, 0.0);
    c *= exp2(p.p1.x);
    // The off-axis angle's cos⁴.
    float2 off = (in.position.xy - 0.5 * p.p0.xy) / p.p0.z;
    float cos2 = 1.0 / (1.0 + dot(off, off));
    c *= mix(1.0, cos2 * cos2, p.p1.z);
    float knee = p.p1.y;
    c = float3(stage3d_shoulder(c.r, knee), stage3d_shoulder(c.g, knee), stage3d_shoulder(c.b, knee));
    float3 encoded = stage3d_srgb_encode3(c);
    uint frame = uint(p.p0.w);
    uint seed = stage3d_hash(ip.x + stage3d_hash(ip.y + stage3d_hash(frame * 2654435761U + 1U)));
    float u1 = float(stage3d_hash(seed) >> 8) / 16777216.0;
    float u2 = float(stage3d_hash(seed ^ 0x9e3779b9U) >> 8) / 16777216.0;
    float grain = (u1 + u2 - 1.0) * p.p1.w;
    return float4(clamp(encoded + grain, 0.0, 1.0), 1.0);
}

// ---- pass pictures -------------------------------------------------------------

// p3.y = mode: 0 linear radiance through exposure and the sRGB encode; 1 depth
// as grey between p3.z (near, white) and p3.w (far, black), covered texels only
// (the coc texture's a, bound as `second`); 2 the coc texture's r ÷ p2.z;
// 3 |first − second| × 8 through exposure and the encode.
fragment float4 stage3d_view_fragment(Stage3DVaryings in [[stage_in]],
                                      constant Stage3DPost& p [[buffer(0)]],
                                      texture2d<float> first [[texture(0)]],
                                      texture2d<float> second [[texture(1)]]) {
    uint2 ip = uint2(in.position.xy);
    int mode = int(p.p3.y);
    float4 a = first.read(ip);
    float gain = exp2(p.p1.x);
    if (mode == 1) {
        float cover = second.read(ip).a;
        float t = clamp((a.a - p.p3.z) / max(p.p3.w - p.p3.z, 1e-6), 0.0, 1.0);
        float g = (1.0 - t) * cover;
        return float4(g, g, g, 1.0);
    }
    if (mode == 2) {
        float g = clamp(a.r / max(p.p2.z, 1e-6), 0.0, 1.0);
        return float4(g, g, g, 1.0);
    }
    if (mode == 3) {
        float3 d = abs(a.rgb - second.read(ip).rgb) * 8.0;
        return float4(stage3d_srgb_encode3(d * gain), 1.0);
    }
    return float4(stage3d_srgb_encode3(max(a.rgb, 0.0) * gain), 1.0);
}
