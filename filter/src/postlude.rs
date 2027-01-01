//! What is added after a filter file's own text, so naga's line numbers are the file's. BASE holds
//! the inputs, the three readers and the vertex function; FULL adds one fragment entry point for
//! each function pass, each calling the file's own function.

use std::fmt::Write;

use crate::manifest::Manifest;
use crate::settings::Kind;

pub const VERTEX: &str = "fj_vertex";
/// The binding of the `Settings` block.
pub const SETTINGS: u32 = 4;

/// The names a file may not declare, and the only predeclared types and builtin functions the
/// postlude names (spec §11 WF-8 (i)).
pub const KEPT: [&str; 17] = [
    "bool",
    "f32",
    "i32",
    "u32",
    "vec2",
    "vec3",
    "vec4",
    "vec2f",
    "vec3f",
    "vec4f",
    "vec2i",
    "vec2u",
    "texture_2d",
    "sampler",
    "textureDimensions",
    "textureLoad",
    "textureSampleLevel",
];

/// The entry point of the pass at `index` among all the passes.
pub fn pass_entry(index: usize) -> String {
    format!("fj_pass_{index}")
}

pub fn base(manifest: &Manifest) -> String {
    let mut fields = String::new();
    for setting in &manifest.settings {
        let kind = match setting.kind {
            Kind::Color { .. } => "vec4f",
            _ => "f32",
        };
        let _ = writeln!(fields, "    {}: {kind},", setting.name);
    }
    if fields.is_empty() {
        fields.push_str("    fj_unused: f32,\n");
    }
    format!(
        "
struct Frame {{ size: vec2f, origin: vec2f, unit: f32, frame: f32, time: f32, seed: f32, white: f32 }}
struct Settings {{
{fields}}}
@group(0) @binding(0) var fj_picture: texture_2d<f32>;
@group(0) @binding(1) var fj_previous: texture_2d<f32>;
@group(0) @binding(2) var fj_sampler: sampler;
@group(0) @binding(3) var<uniform> frame: Frame;
@group(0) @binding({SETTINGS}) var<uniform> settings: Settings;
struct FjVertex {{ @builtin(position) position: vec4f, @location(0) uv: vec2f }}
fn picture(uv: vec2f) -> vec4f {{ return textureSampleLevel(fj_picture, fj_sampler, uv, 0.0); }}
fn previous(uv: vec2f) -> vec4f {{ return textureSampleLevel(fj_previous, fj_sampler, uv, 0.0); }}
fn pixel(uv: vec2f) -> vec2f {{ return uv * frame.size + frame.origin; }}
@vertex fn {VERTEX}(@builtin(vertex_index) i: u32) -> FjVertex {{
    let corner = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
    return FjVertex(vec4f(corner.x * 2.0 - 1.0, 1.0 - corner.y * 2.0, 0.0, 1.0), corner);
}}
"
    )
}

pub fn full(manifest: &Manifest) -> String {
    let mut text = base(manifest);
    for (index, function, _) in manifest.functions() {
        let _ = writeln!(
            text,
            "@fragment fn {}(in: FjVertex) -> @location(0) vec4f {{ return {function}(in.uv); }}",
            pass_entry(index),
        );
    }
    text
}
