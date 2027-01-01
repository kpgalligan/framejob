// The speed follow-up's imitation of the route a written filter takes in the copy of the app
// (#903, spec §11 WF-4): the same passes in the same order, each as plain as it can be. The bench
// compiles it as the host of its `app` route.
//
// texture(0) what the pass reads, sampler(0).

#include <metal_stdlib>
using namespace metal;

struct RouteVaryings { float4 position [[position]]; float2 uv; };

vertex RouteVaryings route_vertex(uint i [[vertex_id]]) {
    float2 corner = float2(float((i << 1) & 2), float(i & 2));
    return { float4(corner.x * 2.0 - 1.0, 1.0 - corner.y * 2.0, 0.0, 1.0), corner };
}

// The clip placed on the canvas it fills: one read, where the app runs its whole layer shader.
fragment float4 route_layer(RouteVaryings in [[stage_in]], texture2d<float> source [[texture(0)]],
                            sampler samp [[sampler(0)]]) {
    return source.sample(samp, in.uv, level(0.0));
}

// The filtered layer laid once over what the destination already holds, which the tile hands
// over, and cut to 0…1.
fragment float4 route_composite(RouteVaryings in [[stage_in]], texture2d<float> layer [[texture(0)]],
                                float4 under [[color(0)]]) {
    float4 top = layer.read(uint2(in.position.xy));
    return saturate(top + under * (1.0 - top.a));
}
