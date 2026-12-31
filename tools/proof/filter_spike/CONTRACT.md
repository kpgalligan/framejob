# Writing a filter

A filter is one text file. It says what every pixel of a clip becomes, in WGSL, and it lists the
settings a person can change. It cannot read a file, reach the network, know the time of day or
see an earlier frame. (This is the trial's contract, #903; it is not a product's yet.)

## The file

It starts with a block that holds one JSON object, then WGSL:

```wgsl
/*filter
{"name": "Warm Fade", "author": "your name",
 "settings": [{"name": "amount", "min": 0, "max": 1, "default": 0.5}],
 "passes": [{"fn": "warm_fade"}]}
*/

// The picture moved toward a warm grey.
fn warm_fade(uv: vec2f) -> vec4f {
    let source = picture(uv);
    let grey = dot(source.rgb, vec3f(0.2126, 0.7152, 0.0722));
    let warm = grey * vec3f(1.1, 1.0, 0.85);
    return vec4f(mix(source.rgb, warm, settings.amount), source.a);
}
```

- `settings`: up to 8, each a number with a `name`, `min`, `max` and `default`. A filter with a
  strength calls it `amount`, 0 to 1, and lists it first; at 0 the picture is unchanged.
- `passes`: 1 to 4 functions, drawn in order. Each is `fn name(uv: vec2f) -> vec4f`. `scale` draws
  one at `0.5` or `0.25` of the size, which is what a wide blur wants; the last pass is at 1.

## What a pass can use

| | |
|---|---|
| `uv` | where the pixel is: (0, 0) the top-left corner, (1, 1) the bottom-right |
| `picture(at: vec2f) -> vec4f` | the clip's picture at a place, smoothed between pixels; past an edge it is the edge's colour |
| `previous(at: vec2f) -> vec4f` | what the pass before drew; in the first pass, the picture |
| `settings.<name>` | a setting's value now, an `f32` |
| `frame.size` | the picture's width and height in pixels, the same when a preview draws it smaller |
| `frame.frame` | the frame's number, counted from the clip's start |
| `frame.seed` | a whole number that differs from clip to clip, for noise |

Colours are what the picture stores, not linear light, and are multiplied by their alpha: divide
`rgb` by `max(a, 0.0001)` before bending a colour, and multiply it back. A value may be below 0 or
above 1. To move by whole pixels, divide by `frame.size`. For noise, stir whole numbers (`u32`)
made of the pixel, `frame.frame` and `frame.seed`; do not use `fract(sin(…))`. The same frame
number, seed and settings must always give the same picture.

## Limits

- At most 65,536 bytes.
- A loop is written `for (var i = 0; i < 16; i++)`: from one constant to another, by a constant
  step, with `<` or `<=`. Its body may read `i` and `break`, and never changes `i` or takes its
  address. There is no `while` and no `loop`.
- One pass reads a texture at most 64 times for one pixel, and runs at most 1,024 loop steps. Loops
  inside loops multiply, and a function counts wherever it is called.
- No `@group`, no `@binding`, no entry point (`@fragment`, `@vertex`, `@compute`), no `override`,
  and no name that starts with `fj_`, comments included.

## When a filter is refused

The checker answers one sentence, and nothing reaches the graphics card. Passes are counted from 1.

- `the file must start with a /*filter … */ block holding its name, settings and passes`
- `the filter block is not JSON: …`
- `a filter has at most 8 settings, not 9` · `a filter has 1 to 4 passes, not 5`
- `setting "amount": default 1.5 is outside 0 to 1`
- `the last pass draws at full size, not 0.5`
- `line 8, column 5: expected ;, found "return"` (the WGSL itself; the line is the file's)
- `pass 2 names "finish", which is not declared as fn finish(uv: vec2f) -> vec4f`
- `a filter declares no binding of its own: secret` · `a filter declares no entry point of its own: …`
- `a filter names nothing that starts with fj_: fj_picture`
- `line 13: this loop has no fixed count; a loop counts from one constant to another by a constant step`
- `pass 1 reads the picture up to 65 times for one pixel; at most 64`
- `pass 1 runs up to 1,056 loop steps for one pixel; at most 1,024`

## Coming from GLSL

`texture(iChannel0, p)` is `picture(p)`. `fragCoord / iResolution.xy` is `uv`, but GLSL's y runs up
and this one runs down. `iTime` is `frame.frame / 30.0`. A mouse becomes two settings. A
`smoothstep` whose first edge is the larger must be turned round. `mix`, `fract`, `clamp`, `dot`,
`length` keep their names; `mod(a, b)` is `a - b * floor(a / b)`.
