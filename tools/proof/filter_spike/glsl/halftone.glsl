// Halftone: the picture as rows of ink dots on paper, larger where it is darker.
// Written for Frame Job's written-filter trial (#903), in the style of a Shadertoy image shader.

mat2 rot(float a)
{
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

float dots(vec2 p, float cell, float a, float ink)
{
    vec2 q = rot(a) * p / cell;
    vec2 f = fract(q) - 0.5;
    float r = sqrt(clamp(ink, 0.0, 1.0)) * 0.72;
    return smoothstep(r + 0.08, r - 0.08, length(f));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord)
{
    const float CELL = 9.0;
    vec3 ink = vec3(0.0);
    float angles[3] = float[3](0.26, 1.31, 0.0);

    vec3 col = texture(iChannel0, fragCoord / iResolution.xy).rgb;
    for (int i = 0; i < 3; ++i)
        ink[i] = dots(fragCoord, CELL, angles[i], 1.0 - col[i]);

    fragColor = vec4(1.0 - ink, 1.0);
}
