// The written-filter trial's baseline (#903, spec §11 WF-1): each filter of filters/ written by
// hand in Metal Shading Language, the same arithmetic in the same order, on the same slots, and
// the host's own passes. The bench compiles it with makeLibrary(source:), as it does naga's.
//
// texture(0) the picture, texture(1) the pass before, sampler(0), buffer(0) Frame, buffer(1)
// that filter's settings in its file's order.

#include <metal_stdlib>
using namespace metal;

struct Frame { float2 size; float frame; float seed; };
struct Varyings { float4 position [[position]]; float2 uv; };

vertex Varyings base_vertex(uint i [[vertex_id]]) {
    float2 corner = float2(float((i << 1) & 2), float(i & 2));
    return { float4(corner.x * 2.0 - 1.0, 1.0 - corner.y * 2.0, 0.0, 1.0), corner };
}

#define INPUTS Varyings in [[stage_in]], texture2d<float> picture [[texture(0)]], \
    texture2d<float> previous [[texture(1)]], sampler samp [[sampler(0)]], \
    constant Frame &frame [[buffer(0)]]
#define PICTURE(at) picture.sample(samp, (at), level(0.0))
#define PREVIOUS(at) previous.sample(samp, (at), level(0.0))

constant float3 kLuma = float3(0.2126, 0.7152, 0.0722);
constant float kDegree = 0.017453292519943295;

// ---- the host's region pass: one rectangle as 32-pixel blocks, each its centre texel ----

fragment float4 host_obscure(Varyings in [[stage_in]], texture2d<float> picture [[texture(0)]],
                             constant uint4 &region [[buffer(0)]]) {
    uint2 at = uint2(in.position.xy);
    bool inside = all(at >= region.xy) && all(at < region.xy + region.zw);
    return picture.read(inside ? at / 32 * 32 + 16 : at);
}

// ---- copy, posterize, threshold, solarize ----

fragment float4 base_copy_0(INPUTS) { return PICTURE(in.uv); }

struct Posterize { float amount, levels; };
fragment float4 base_posterize_0(INPUTS, constant Posterize &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    float3 color = source.rgb / max(source.a, 0.0001);
    float steps = floor(s.levels) - 1.0;
    float3 stepped = floor(clamp(color, 0.0, 1.0) * steps + 0.5) / steps;
    return float4(mix(color, stepped, s.amount) * source.a, source.a);
}

struct Threshold { float amount, level, softness; };
fragment float4 base_threshold_0(INPUTS, constant Threshold &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    float3 color = source.rgb / max(source.a, 0.0001);
    float cut = smoothstep(s.level - s.softness, s.level + s.softness, dot(color, kLuma));
    return float4(mix(color, float3(cut), s.amount) * source.a, source.a);
}

struct Solarize { float amount, level; };
fragment float4 base_solarize_0(INPUTS, constant Solarize &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    float3 color = source.rgb / max(source.a, 0.0001);
    float3 turned = select(color, 1.0 - color, color > s.level);
    return float4(mix(color, turned, s.amount) * source.a, source.a);
}

// ---- emboss, edges ----

struct Emboss { float amount, angle, depth; };
fragment float4 base_emboss_0(INPUTS, constant Emboss &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    float turn = s.angle * kDegree;
    float2 reach = float2(cos(turn), -sin(turn)) * s.depth / frame.size;
    float3 lit = PICTURE(in.uv + reach).rgb;
    float3 shaded = PICTURE(in.uv - reach).rgb;
    float relief = dot(lit - shaded, kLuma);
    float3 grey = float3(clamp(0.5 + relief, 0.0, 1.0)) * source.a;
    return float4(mix(source.rgb, grey, s.amount), source.a);
}

struct Edges { float amount, strength; };
fragment float4 base_edges_0(INPUTS, constant Edges &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
#define BRIGHTNESS(x, y) dot(PICTURE(in.uv + float2(x, y) / frame.size).rgb, kLuma)
    float nw = BRIGHTNESS(-1.0, -1.0), n = BRIGHTNESS(0.0, -1.0), ne = BRIGHTNESS(1.0, -1.0);
    float w = BRIGHTNESS(-1.0, 0.0), e = BRIGHTNESS(1.0, 0.0);
    float sw = BRIGHTNESS(-1.0, 1.0), so = BRIGHTNESS(0.0, 1.0), se = BRIGHTNESS(1.0, 1.0);
    float across = (ne + 2.0 * e + se) - (nw + 2.0 * w + sw);
    float down = (sw + 2.0 * so + se) - (nw + 2.0 * n + ne);
    float edge = min(length(float2(across, down)) * s.strength, 1.0);
    return float4(mix(source.rgb, float3(edge) * source.a, s.amount), source.a);
}

// ---- glow ----

struct Glow { float amount, level, radius; };
fragment float4 base_glow_0(INPUTS, constant Glow &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    return float4(max(source.rgb - s.level * source.a, 0.0), source.a);
}

static float4 glowSpread(texture2d<float> previous, sampler samp, float2 uv, float2 direction,
                         float radius, float2 size) {
    float gap = radius / 10.0;
    float4 sum = 0.0;
    float weights = 0.0;
    for (int i = -10; i <= 10; ++i) {
        float x = float(i) / 10.0 * 2.5;
        float weight = exp(-0.5 * x * x);
        sum += PREVIOUS(uv + direction * float(i) * gap / size) * weight;
        weights += weight;
    }
    return sum / weights;
}

fragment float4 base_glow_1(INPUTS, constant Glow &s [[buffer(1)]]) {
    return glowSpread(previous, samp, in.uv, float2(1.0, 0.0), s.radius, frame.size);
}

fragment float4 base_glow_2(INPUTS, constant Glow &s [[buffer(1)]]) {
    return glowSpread(previous, samp, in.uv, float2(0.0, 1.0), s.radius, frame.size);
}

fragment float4 base_glow_3(INPUTS, constant Glow &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    float3 light = PREVIOUS(in.uv).rgb * s.amount * 2.0;
    return float4(source.rgb + light * source.a, source.a);
}

// ---- directional blur, fisheye, mirror, chromatic aberration ----

struct DirectionalBlur { float amount, angle; };
fragment float4 base_directional_blur_0(INPUTS, constant DirectionalBlur &s [[buffer(1)]]) {
    float turn = s.angle * kDegree;
    float2 line = float2(cos(turn), -sin(turn)) * s.amount * 64.0 / frame.size;
    float4 sum = 0.0;
    for (int i = -16; i <= 16; ++i) { sum += PICTURE(in.uv + line * float(i) / 16.0); }
    return sum / 33.0;
}

struct Fisheye { float amount; };
fragment float4 base_fisheye_0(INPUTS, constant Fisheye &s [[buffer(1)]]) {
    float halfHeight = frame.size.y * 0.5;
    float2 place = (in.uv - 0.5) * frame.size / halfHeight;
    float radius = length(place);
    if (radius >= 1.0) { return PICTURE(in.uv); }
    float pull = pow(max(radius, 0.00001), s.amount);
    return PICTURE(0.5 + place * pull * halfHeight / frame.size);
}

struct Mirror { float line; };
fragment float4 base_mirror_0(INPUTS, constant Mirror &s [[buffer(1)]]) {
    float x = in.uv.x > s.line ? 2.0 * s.line - in.uv.x : in.uv.x;
    return PICTURE(float2(x, in.uv.y));
}

struct ChromaticAberration { float amount; };
fragment float4 base_chromatic_aberration_0(INPUTS, constant ChromaticAberration &s [[buffer(1)]]) {
    float2 place = in.uv - 0.5;
    float2 shift = place * dot(place, place) * s.amount * 0.02 * 4.0;
    float4 source = PICTURE(in.uv);
    float red = PICTURE(in.uv - shift).r;
    float blue = PICTURE(in.uv + shift).b;
    return float4(red, source.g, blue, source.a);
}

// ---- grain, scanlines, vhs ----

static uint stir(uint x) {
    x = (x ^ (x >> 16)) * 0x7feb352du;
    x = (x ^ (x >> 15)) * 0x846ca68bu;
    return x ^ (x >> 16);
}

static float chance(uint a, uint b, constant Frame &frame) {
    uint moment = stir(uint(frame.frame) + stir(uint(frame.seed)));
    return float(stir(a + stir(b + moment)) >> 8) / 16777215.0;
}

struct Grain { float amount, size; };
fragment float4 base_grain_0(INPUTS, constant Grain &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    uint2 cell = uint2(in.uv * frame.size / s.size);
    float noise = chance(cell.x, cell.y, frame) - 0.5;
    float luma = clamp(dot(source.rgb, kLuma), 0.0, 1.0);
    float strength = s.amount * 0.4 * (0.25 + 3.0 * luma * (1.0 - luma));
    return float4(source.rgb + noise * strength * source.a, source.a);
}

struct Scanlines { float amount, spacing, roll; };
fragment float4 base_scanlines_0(INPUTS, constant Scanlines &s [[buffer(1)]]) {
    float4 source = PICTURE(in.uv);
    float y = in.uv.y * frame.size.y - frame.frame * s.roll;
    float wave = 0.5 + 0.5 * cos(fract(y / s.spacing) * 6.2831853);
    return float4(source.rgb * (1.0 - s.amount * wave), source.a);
}

constant float3 kTapeLuma = float3(0.299, 0.587, 0.114);
struct Vhs { float amount, tracking, noise; };
fragment float4 base_vhs_0(INPUTS, constant Vhs &s [[buffer(1)]]) {
    uint row = uint(in.uv.y * frame.size.y / 2.0);
    float wobble = (chance(row, 1, frame) - 0.5) * 3.0 * s.amount;
    float band = smoothstep(0.92, 1.0, in.uv.y) * s.tracking;
    float tear = band * (chance(row, 2, frame) - 0.5) * 80.0;
    float2 place = float2(in.uv.x + (wobble + tear) / frame.size.x, in.uv.y);
    float4 sharp = PICTURE(place);
    float3 smeared = 0.0;
    for (int i = 0; i < 8; ++i) {
        float back = float(i) * 3.0 * s.amount / frame.size.x;
        smeared += PICTURE(float2(place.x - back, place.y)).rgb;
    }
    smeared = smeared / 8.0;
    float3 color = smeared - dot(smeared, kTapeLuma) + dot(sharp.rgb, kTapeLuma);
    return float4(color, sharp.a);
}

fragment float4 base_vhs_1(INPUTS, constant Vhs &s [[buffer(1)]]) {
    float2 reach = float2(s.amount * 1.5 / frame.size.x, 0.0);
    float4 source = PREVIOUS(in.uv);
    float4 soft = (PREVIOUS(in.uv - reach) + source * 2.0 + PREVIOUS(in.uv + reach)) * 0.25;
    uint2 place = uint2(in.uv * frame.size / 2.0);
    float noise = chance(place.x, place.y + 65536, frame) - 0.5;
    float3 faded = mix(soft.rgb, float3(dot(soft.rgb, kTapeLuma)), 0.3 * s.amount);
    return float4(faded + noise * 0.2 * s.noise * soft.a, soft.a);
}

// ---- the smooth blur ----

struct Blur { float amount; };
static float4 blurLine(texture2d<float> previous, sampler samp, float2 uv, float2 gap) {
    float4 sum = 0.0;
    float weights = 0.0;
    for (int i = -24; i <= 24; ++i) {
        float deviations = float(i) / 24.0 * 2.5;
        float weight = exp(-0.5 * deviations * deviations);
        sum += PREVIOUS(uv + float(i) * gap) * weight;
        weights += weight;
    }
    return sum / weights;
}

fragment float4 base_blur_0(INPUTS, constant Blur &s [[buffer(1)]]) {
    return blurLine(previous, samp, in.uv,
                    float2(s.amount * 24.0 * 2.5 / 24.0 / frame.size.x, 0.0));
}

fragment float4 base_blur_1(INPUTS, constant Blur &s [[buffer(1)]]) {
    return blurLine(previous, samp, in.uv,
                    float2(0.0, s.amount * 24.0 * 2.5 / 24.0 / frame.size.y));
}
