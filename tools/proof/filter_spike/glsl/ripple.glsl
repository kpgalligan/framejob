// Ripple: rings running out from the mouse, bending the picture as they pass.
// Written for Frame Job's written-filter trial (#903), in the style of a Shadertoy image shader.

#define RINGS 40.0
#define SPEED 4.0
#define HEIGHT 0.012

void mainImage(out vec4 fragColor, in vec2 fragCoord)
{
    vec2 uv = fragCoord / iResolution.xy;
    vec2 middle = iMouse.z > 0.0 ? iMouse.xy / iResolution.xy : vec2(0.5);

    vec2 away = uv - middle;
    away.x *= iResolution.x / iResolution.y;
    float d = length(away);

    float ring = sin(d * RINGS - iTime * SPEED);
    float fade = exp(-3.0 * d);
    vec2 push = d > 0.0 ? away / d : vec2(0.0);
    push.x *= iResolution.y / iResolution.x;

    vec4 col = texture(iChannel0, uv + push * ring * fade * HEIGHT);
    col.rgb += 0.15 * ring * fade;
    fragColor = col;
}
