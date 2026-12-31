// Tint wave: a warm and a cool colour washing across the picture.
// Written for Frame Job's written-filter trial (#903), in the style of a Shadertoy image shader.

const vec3 WARM = vec3(1.0, 0.72, 0.45);
const vec3 COOL = vec3(0.45, 0.70, 1.0);

void mainImage(out vec4 fragColor, in vec2 fragCoord)
{
    vec2 uv = fragCoord / iResolution.xy;
    vec3 col = texture(iChannel0, uv).rgb;

    float wave = 0.5 + 0.5 * sin(uv.x * 6.0 + uv.y * 2.0 - iTime * 1.5);
    vec3 tint = mix(COOL, WARM, wave);

    float grey = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(col, grey * tint * 1.4, 0.6);
    fragColor = vec4(col, 1.0);
}
