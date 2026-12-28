// Road map "creator-jobs" CO-S3 (#439): the edge candidates `edge_probe.swift` measures.
// A spike's shaders, compiled from this source at run time; nothing here is the app's.
#include <metal_stdlib>
using namespace metal;

struct Params {
    uint kind;
    int radius;
    float edge, feather, space, colour, eps, pad;
};

struct Varyings {
    float4 position [[position]];
    float2 uv;
};

constexpr sampler samp(filter::linear, address::clamp_to_edge);

vertex Varyings corner(uint id [[vertex_id]]) {
    float2 p = float2(id & 1, id >> 1);
    return {float4(p.x * 2 - 1, 1 - p.y * 2, 0, 1), p};
}

// The guide is stored less this, so that half floats keep its covariances.
constant float kMiddle = 0.5;
constant float3 kLuma = float3(0.2126, 0.7152, 0.0722);

// The app's r0, `cutoutCover` in Compositor.metal, line for line.
static float remap(float m, float edge, float feather) {
    float c = 0.5 - 0.5 * clamp(edge, -1.0, 1.0);
    float w = 0.5 + 0.5 * clamp(feather, 0.0, 1.0);
    float lo = clamp(c - w * 0.5, 0.0, 1.0);
    float hi = clamp(c + w * 0.5, 0.0, 1.0);
    return smoothstep(lo, hi, m);
}

static float bilateral(texture2d<float> picture, texture2d<float> mask, float2 uv, Params p) {
    float2 size = float2(mask.get_width(), mask.get_height());
    float2 t = uv * size - 0.5;
    float2 centre = round(t);
    float3 here = picture.sample(samp, uv).rgb;
    float sum = 0, weight = 0;
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            float2 q = centre + float2(dx, dy);
            float2 quv = (q + 0.5) / size;
            float2 d = q - t;
            float3 c = picture.sample(samp, quv).rgb - here;
            float w = exp(-dot(d, d) / (2 * p.space * p.space)
                          - dot(c, c) / (2 * p.colour * p.colour)) + 1e-6;
            sum += w * mask.sample(samp, quv).r;
            weight += w;
        }
    }
    return sum / weight;
}

static float cover(texture2d<float> picture, texture2d<float> mask, texture2d<float> refined,
                   float2 uv, Params p) {
    float m;
    switch (p.kind) {
    case 0: return mask.sample(samp, uv).r;
    case 2: m = bilateral(picture, mask, uv, p); break;
    case 3: {
        // The filtered mask itself: a · I + b at the pass's own pixels, read bilinearly.
        float2 size = float2(refined.get_width(), refined.get_height());
        float2 t = uv * size - 0.5, f = fract(t);
        float v[4];
        for (int i = 0; i < 4; i++) {
            float2 q = (floor(t) + float2(i & 1, i >> 1) + 0.5) / size;
            float4 ab = refined.sample(samp, q);
            v[i] = dot(ab.rgb, picture.sample(samp, q).rgb - kMiddle) + ab.a;
        }
        m = mix(mix(v[0], v[1], f.x), mix(v[2], v[3], f.x), f.y);
        break;
    }
    case 4: {
        float4 ab = refined.sample(samp, uv);
        m = dot(ab.rgb, picture.sample(samp, uv).rgb - kMiddle) + ab.a;
        break;
    }
    case 5: {
        float4 ab = refined.sample(samp, uv);
        m = ab.r * (dot(picture.sample(samp, uv).rgb, kLuma) - kMiddle) + ab.g;
        break;
    }
    default: m = mask.sample(samp, uv).r;
    }
    return remap(saturate(m), p.edge, p.feather);
}

fragment float coverage(Varyings in [[stage_in]], texture2d<float> picture [[texture(0)]],
                        texture2d<float> mask [[texture(1)]],
                        texture2d<float> refined [[texture(2)]],
                        constant Params &p [[buffer(0)]]) {
    return cover(picture, mask, refined, in.uv, p);
}

fragment float4 layer(Varyings in [[stage_in]], texture2d<float> picture [[texture(0)]],
                      texture2d<float> mask [[texture(1)]],
                      texture2d<float> refined [[texture(2)]],
                      constant Params &p [[buffer(0)]]) {
    float a = cover(picture, mask, refined, in.uv, p);
    return float4(picture.sample(samp, in.uv).rgb * a, a);
}

// MARK: - The guided filter

// The picture at the pass's size: four linear reads over the pixel's own area, each already
// the mean of up to four of the picture's pixels.
static float3 downed(texture2d<float> picture, float2 at, float2 size) {
    float3 sum = 0;
    for (int i = 0; i < 4; i++)
        sum += picture.sample(samp, (at + 0.25 + 0.5 * float2(i & 1, i >> 1)) / size).rgb;
    return sum / 4 - kMiddle;
}

kernel void guide_down(texture2d<float> picture [[texture(0)]],
                       texture2d<float, access::write> out [[texture(1)]],
                       uint2 id [[thread_position_in_grid]]) {
    float2 size = float2(out.get_width(), out.get_height());
    out.write(float4(downed(picture, float2(id), size), 1), id);
}

kernel void guide_moments(texture2d<float> guide [[texture(0)]], texture2d<float> mask [[texture(1)]],
                          texture2d<float, access::write> a [[texture(2)]],
                          texture2d<float, access::write> b [[texture(3)]],
                          texture2d<float, access::write> c [[texture(4)]],
                          texture2d<float, access::write> d [[texture(5)]],
                          uint2 id [[thread_position_in_grid]]) {
    float3 i = guide.read(id).rgb;
    float p = mask.sample(samp, (float2(id) + 0.5) / float2(guide.get_width(), guide.get_height())).r;
    a.write(float4(i, p), id);
    b.write(float4(i * p, 0), id);
    c.write(float4(i.r * i.r, i.r * i.g, i.r * i.b, i.g * i.g), id);
    d.write(float4(i.g * i.b, i.b * i.b, 0, 0), id);
}

// A box of 2r + 1 along one axis, r even: the centre, then the texels each side in pairs, a
// pair read once at its boundary, where a linear sampler answers its mean.
struct Taps {
    float2 at, unit, size;
    int pairs;
    float n;
    Taps(uint2 id, int axis, int radius, uint2 s) {
        size = float2(s);
        at = float2(id) + 0.5;
        unit = axis == 0 ? float2(1, 0) : float2(0, 1);
        pairs = radius / 2;
        n = 2 * radius + 1;
    }
    float4 mean(texture2d<float> t) const {
        float4 sum = t.sample(samp, at / size);
        for (int k = 0; k < pairs; k++) {
            float2 d = unit * (2 * k + 1.5);
            sum += 2 * (t.sample(samp, (at + d) / size) + t.sample(samp, (at - d) / size));
        }
        return sum / n;
    }
};

kernel void box4(texture2d<float> a [[texture(0)]], texture2d<float> b [[texture(1)]],
                 texture2d<float> c [[texture(2)]], texture2d<float> d [[texture(3)]],
                 texture2d<float, access::write> oa [[texture(4)]],
                 texture2d<float, access::write> ob [[texture(5)]],
                 texture2d<float, access::write> oc [[texture(6)]],
                 texture2d<float, access::write> od [[texture(7)]],
                 constant Params &p [[buffer(0)]], constant int &axis [[buffer(1)]],
                 uint2 id [[thread_position_in_grid]]) {
    Taps taps(id, axis, p.radius, uint2(a.get_width(), a.get_height()));
    oa.write(taps.mean(a), id);
    ob.write(taps.mean(b), id);
    oc.write(taps.mean(c), id);
    od.write(taps.mean(d), id);
}

kernel void box1(texture2d<float> a [[texture(0)]], texture2d<float, access::write> o [[texture(1)]],
                 constant Params &p [[buffer(0)]], constant int &axis [[buffer(1)]],
                 uint2 id [[thread_position_in_grid]]) {
    o.write(Taps(id, axis, p.radius, uint2(a.get_width(), a.get_height())).mean(a), id);
}

// The grey guide: (I, p, I·p, I·I) in one texture, then a and b.
kernel void grey_moments(texture2d<float> picture [[texture(0)]], texture2d<float> mask [[texture(1)]],
                         texture2d<float, access::write> out [[texture(2)]],
                         uint2 id [[thread_position_in_grid]]) {
    float2 size = float2(out.get_width(), out.get_height());
    float i = dot(downed(picture, float2(id), size) + kMiddle, kLuma) - kMiddle;
    float p = mask.sample(samp, (float2(id) + 0.5) / size).r;
    out.write(float4(i, p, i * p, i * i), id);
}

kernel void grey_solve(texture2d<float> mean [[texture(0)]],
                       texture2d<float, access::write> out [[texture(1)]],
                       constant Params &p [[buffer(0)]], uint2 id [[thread_position_in_grid]]) {
    float4 m = mean.read(id);
    float a = (m.z - m.x * m.y) / (max(m.w - m.x * m.x, 0.0) + p.eps);
    out.write(float4(a, m.y - a * m.x, 0, 0), id);
}

kernel void guide_solve(texture2d<float> a [[texture(0)]], texture2d<float> b [[texture(1)]],
                        texture2d<float> c [[texture(2)]], texture2d<float> d [[texture(3)]],
                        texture2d<float, access::write> out [[texture(4)]],
                        constant Params &p [[buffer(0)]], uint2 id [[thread_position_in_grid]]) {
    float4 mean = a.read(id);
    float3 i = mean.rgb;
    float4 cc = c.read(id), dd = d.read(id);
    float rr = cc.x - i.r * i.r + p.eps, rg = cc.y - i.r * i.g, rb = cc.z - i.r * i.b;
    float gg = cc.w - i.g * i.g + p.eps, gb = dd.x - i.g * i.b, bb = dd.y - i.b * i.b + p.eps;
    float3 v = b.read(id).rgb - i * mean.a;
    float x = gg * bb - gb * gb, y = gb * rb - rg * bb, z = rg * gb - gg * rb;
    float det = rr * x + rg * y + rb * z;
    float3 row0 = float3(x, y, z);
    float3 row1 = float3(y, rr * bb - rb * rb, rb * rg - rr * gb);
    float3 row2 = float3(z, rb * rg - rr * gb, rr * gg - rg * rg);
    float3 s = det > 1e-20 ? float3(dot(row0, v), dot(row1, v), dot(row2, v)) / det : float3(0);
    out.write(float4(s, mean.a - dot(s, i)), id);
}

// MARK: - The score

// |coverage − truth| over the band in thousandths, the band's pixels, the IoU's two counts, and
// |coverage − the last frame's| over the band in thousandths.
kernel void score(texture2d<float> cover [[texture(0)]], texture2d<float> truth [[texture(1)]],
                  texture2d<float> band [[texture(2)]], texture2d<float> last [[texture(3)]],
                  device atomic_uint *sums [[buffer(0)]],
                  uint2 id [[thread_position_in_grid]]) {
    float c = cover.read(id).r, t = truth.read(id).r;
    if (band.read(id).r > 0.5) {
        atomic_fetch_add_explicit(&sums[0], uint(abs(c - t) * 1000 + 0.5), memory_order_relaxed);
        atomic_fetch_add_explicit(&sums[1], 1, memory_order_relaxed);
        atomic_fetch_add_explicit(&sums[4], uint(abs(c - last.read(id).r) * 1000 + 0.5),
                                  memory_order_relaxed);
    }
    if (c > 0.5 && t > 0.5) atomic_fetch_add_explicit(&sums[2], 1, memory_order_relaxed);
    if (c > 0.5 || t > 0.5) atomic_fetch_add_explicit(&sums[3], 1, memory_order_relaxed);
}

kernel void copy_truth(texture2d<float> truth [[texture(0)]],
                       texture2d<float, access::write> out [[texture(1)]],
                       uint2 id [[thread_position_in_grid]]) {
    out.write(truth.read(id), id);
}
