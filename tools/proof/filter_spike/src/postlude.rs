//! What the trial adds after a filter file's own text, so naga's line numbers are the file's.
//! BASE holds the inputs, the two readers and the vertex function; FULL adds one fragment entry
//! point for each pass, each calling the file's own function.

use std::fmt::Write;

use crate::manifest::Manifest;

pub const VERTEX: &str = "fj_vertex";

pub fn pass_entry(index: usize) -> String {
    format!("fj_pass_{index}")
}

pub fn base(manifest: &Manifest) -> String {
    let mut fields = String::new();
    for setting in &manifest.settings {
        let _ = writeln!(fields, "    {}: f32,", setting.name);
    }
    if fields.is_empty() {
        fields.push_str("    fj_unused: f32,\n");
    }
    format!(
        "
struct Frame {{ size: vec2f, frame: f32, seed: f32 }}
struct Settings {{
{fields}}}
@group(0) @binding(0) var fj_picture: texture_2d<f32>;
@group(0) @binding(1) var fj_previous: texture_2d<f32>;
@group(0) @binding(2) var fj_sampler: sampler;
@group(0) @binding(3) var<uniform> frame: Frame;
@group(0) @binding(4) var<uniform> settings: Settings;
struct FjVertex {{ @builtin(position) position: vec4f, @location(0) uv: vec2f }}
fn picture(uv: vec2f) -> vec4f {{ return textureSampleLevel(fj_picture, fj_sampler, uv, 0.0); }}
fn previous(uv: vec2f) -> vec4f {{ return textureSampleLevel(fj_previous, fj_sampler, uv, 0.0); }}
@vertex fn {VERTEX}(@builtin(vertex_index) i: u32) -> FjVertex {{
    let corner = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
    return FjVertex(vec4f(corner.x * 2.0 - 1.0, 1.0 - corner.y * 2.0, 0.0, 1.0), corner);
}}
"
    )
}

pub fn full(manifest: &Manifest) -> String {
    let mut text = base(manifest);
    for (index, pass) in manifest.passes.iter().enumerate() {
        let _ = writeln!(
            text,
            "@fragment fn {}(in: FjVertex) -> @location(0) vec4f {{ return {}(in.uv); }}",
            pass_entry(index),
            pass.function
        );
    }
    text
}
