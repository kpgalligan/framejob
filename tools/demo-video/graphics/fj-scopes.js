// Grading basics' explainer (road map "feature-videos" FV3f, batch 2): how to read the two
// scopes View ▸ Scopes opens first, drawn from one picture beside them. The picture is a drawn
// shot (a low sun in a blue sky, a bridge's dark underside, a strip of land and water with the
// sun's glare), and every trace dot is measured from the same picture by `sample` (with a little
// seeded noise, as a camera's picture has), so the scope agrees with what is drawn beside it. `scene` picks one of two diagrams:
// - "waveform": a line sweeps the picture left to right and the waveform's columns fill in
//   behind it (left to right in the scope is left to right in the frame); the 0 and 100 lines
//   light, black at the bottom and white at the top; then red marks on the top edge over the
//   columns where the sun clips, with the readout the Waveform shows under it;
// - "vectorscope": the trace fades in, each dot a pixel's Rec. 709 Cb across and Cr up (its
//   brightness taken away), with the six 75 % targets; an arrow from the centre toward the sky's
//   blue names the hue; then the picture's colour grows stronger and the trace stretches out
//   from the centre, along a ruler that names the strength.
// `marks` are the clip fractions the builder writes from the narration (`mark_words`), three
// per scene. `x`, `y` place the panel's top-left corner and `width` its width, in 1080-line
// units; its height is 0.475 of its width.
export const meta = { name: "Frame Job scopes", durationInFrames: 240 };

export const schema = {
  scene:    { type: "enum", default: "waveform", options: ["waveform", "vectorscope"] },
  title:    { type: "string", default: "THE WAVEFORM" },
  footer:   { type: "string", default: "VIEW  ▸  SCOPES  ·  ⌃⌘W" },
  marks:    { type: "string", default: "" },
  x:        { type: "number", default: 160 },
  y:        { type: "number", default: 110 },
  width:    { type: "number", default: 1600, min: 900, max: 1800 },
  fade_in:  { type: "boolean", default: true },
  fade_out: { type: "boolean", default: true },
};

const INK = "#101915", PAPER = "#FBF8F1", BRASS = "#F2C14E", EMBER = "#F4653F";
const SCOPE = "#0B0F0E", CLIP = "#E5484D";

// ---------------------------------------------------------------- small pieces

function marksOf(props, fallback) {
  const parsed = String(props.marks || "").split(",").map(Number).filter((n) => Number.isFinite(n));
  return parsed.length === fallback.length ? parsed : fallback;
}

function mono(x, y, text, size, fill, opacity = 1, anchor = "start") {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="'IBM Plex Mono'" font-weight="500"
    font-size="${size}" letter-spacing="${size * 0.15}" fill="${fill}" opacity="${opacity}">${escapeXml(text)}</text>`;
}

function sans(x, y, text, size, fill, weight = 600, opacity = 1, anchor = "start") {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="'Source Sans 3'" font-weight="${weight}"
    font-size="${size}" fill="${fill}" opacity="${opacity}">${escapeXml(text)}</text>`;
}

// 0 before `at`, 1 once `span` later, eased; a ramp that would run past 94 % of the clip is
// squeezed to end there, so the narration's last mark still lands before the clip fades.
function ramp(frame, T, at, span, easing = Easing.inOutCubic) {
  const end = Math.min(at + span, 0.94), start = Math.min(at, end - 0.04);
  return interpolate(frame, [start * T, end * T], [0, 1], { easing, clamp: true });
}

const mix = (a, b, t) => a + (b - a) * t;
const clamp01 = (v) => Math.max(0, Math.min(1, v));
const hexOf = (c) => "#" + c.map((v) => Math.round(clamp01(v) * 255).toString(16).padStart(2, "0")).join("");
const blend = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];

// ---------------------------------------------------------------- the picture

// The shot in unit coordinates (x right, y down): its shapes, drawn and sampled alike.
const SUN = [0.2, 0.26], CORE = 0.05, GLOW = 0.2;
const DECK = [[0.33, 0], [1, 0], [1, 0.1], [0.47, 0.52], [0.4, 0.56]];
const TOWER = [0.385, 0.3, 0.445, 0.665];
const HORIZON = 0.6, SHORE = 0.665;
const SKY_TOP = [0.16, 0.38, 0.74], SKY_LOW = [0.8, 0.8, 0.76];
const WARM = [1, 0.95, 0.84], LAND = [0.13, 0.15, 0.11], STEEL = [0.17, 0.2, 0.21];
const TOWER_C = [0.3, 0.33, 0.35], WATER_TOP = [0.38, 0.47, 0.54], WATER_LOW = [0.17, 0.24, 0.31];

function inside(poly, x, y) {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
}

const glowAt = (x, y) => {
  const d = Math.hypot((x - SUN[0]) * 16 / 9, y - SUN[1]);
  return d <= CORE ? 1 : 0.9 * Math.pow(clamp01(1 - (d - CORE) / GLOW), 2);
};
const glareAt = (x, y) =>
  Math.exp(-Math.pow((x - SUN[0]) / 0.055, 2)) * (1 - 0.55 * (y - SHORE) / (1 - SHORE));

// The colour at (x, y), as encoded values 0–1, in the order the shapes are drawn.
function sample(x, y) {
  let c;
  if (y < HORIZON) {
    c = blend(SKY_TOP, SKY_LOW, Math.pow(y / HORIZON, 1.6));
    const g = glowAt(x, y);
    c = g >= 1 ? [1, 1, 1] : blend(c, WARM, g);
  } else if (y < SHORE) {
    c = LAND;
  } else {
    c = blend(WATER_TOP, WATER_LOW, (y - SHORE) / (1 - SHORE));
    c = blend(c, WARM, 0.85 * glareAt(x, y));
  }
  if (inside(DECK, x, y)) c = STEEL;
  if (x >= TOWER[0] && x <= TOWER[2] && y >= TOWER[1] && y <= TOWER[3]) c = TOWER_C;
  return c;
}

const luma = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
const chroma = (c) => {
  const y = luma(c);
  return [(c[2] - y) / 1.8556, (c[0] - y) / 1.5748];
};
// A colour's saturation scaled by `s` with its luma kept, as the scene's picture grows stronger.
const saturate = (c, s) => {
  const y = luma(c);
  return c.map((v) => clamp01(y + (v - y) * s));
};

// The same shapes as SVG in a w × h frame at (x, y); `sat` is the saturation the vectorscope
// scene raises.
function picture(id, x, y, w, h, sat) {
  const p = (fx, fy) => `${(x + fx * w).toFixed(1)},${(y + fy * h).toFixed(1)}`;
  const hex = (c) => hexOf(saturate(c, sat));
  const glowR = (CORE + GLOW) * h;
  return `<defs>
      <linearGradient id="${id}-sky" x1="0" y1="0" x2="0" y2="1">
        ${[0, 0.25, 0.5, 0.75, 1].map((t) => `<stop offset="${t}" stop-color="${hex(blend(SKY_TOP, SKY_LOW, Math.pow(t, 1.6)))}"/>`).join("")}
      </linearGradient>
      <radialGradient id="${id}-sun" cx="0.5" cy="0.5" r="0.5">
        ${[0, CORE / (CORE + GLOW) - 0.005, CORE / (CORE + GLOW) + 0.005, 0.4, 0.7, 1].map((t) => {
          const d = t * (CORE + GLOW);
          const g = d <= CORE ? 1 : 0.9 * Math.pow(clamp01(1 - (d - CORE) / GLOW), 2);
          return `<stop offset="${t}" stop-color="${g >= 1 ? "#ffffff" : hex(WARM)}" stop-opacity="${g >= 1 ? 1 : g.toFixed(3)}"/>`;
        }).join("")}
      </radialGradient>
      <linearGradient id="${id}-water" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="${hex(WATER_TOP)}"/><stop offset="1" stop-color="${hex(WATER_LOW)}"/>
      </linearGradient>
      <linearGradient id="${id}-glare" x1="0" y1="0" x2="1" y2="0">
        ${[-1, -0.6, -0.3, 0, 0.3, 0.6, 1].map((k) => `<stop offset="${(k + 1) / 2}" stop-color="${hex(WARM)}" stop-opacity="${(0.85 * Math.exp(-Math.pow(k * 0.11 / 0.055, 2))).toFixed(3)}"/>`).join("")}
      </linearGradient>
      <linearGradient id="${id}-fall" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0.45"/>
      </linearGradient>
      <mask id="${id}-gm"><rect x="${x}" y="${y + SHORE * h}" width="${w}" height="${(1 - SHORE) * h}" fill="url(#${id}-fall)"/></mask>
      <clipPath id="${id}-clip"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath>
    </defs>
    <g clip-path="url(#${id}-clip)"><g>
      <rect x="${x}" y="${y}" width="${w}" height="${HORIZON * h}" fill="url(#${id}-sky)"/>
      <circle cx="${x + SUN[0] * w}" cy="${y + SUN[1] * h}" r="${glowR}" fill="url(#${id}-sun)"/>
      <rect x="${x}" y="${y + HORIZON * h}" width="${w}" height="${(SHORE - HORIZON) * h + 1}" fill="${hex(LAND)}"/>
      <rect x="${x}" y="${y + SHORE * h}" width="${w}" height="${(1 - SHORE) * h}" fill="url(#${id}-water)"/>
      <rect x="${x + (SUN[0] - 0.11) * w}" y="${y + SHORE * h}" width="${0.22 * w}" height="${(1 - SHORE) * h}"
        fill="url(#${id}-glare)" mask="url(#${id}-gm)"/>
      <polygon points="${DECK.map(([a, b]) => p(a, b)).join(" ")}" fill="${hex(STEEL)}"/>
      <rect x="${x + TOWER[0] * w}" y="${y + TOWER[1] * h}" width="${(TOWER[2] - TOWER[0]) * w}"
        height="${(TOWER[3] - TOWER[1]) * h}" fill="${hex(TOWER_C)}"/>
    </g></g>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="none" stroke="${PAPER}" stroke-opacity="0.45"
      stroke-width="1.5"/>`;
}

// The sample grid both scopes plot: COLS × ROWS points, each at a seeded place inside its cell
// and with a little seeded noise on each channel, as a camera's picture has (the clipped core
// keeps none), so the traces are clouds rather than the drawn gradients' straight lines.
const COLS = 160, ROWS = 90, NOISE = 0.05;
const GRID = (() => {
  const out = [];
  for (let i = 0; i < COLS; i++) {
    for (let j = 0; j < ROWS; j++) {
      const fx = (i + random(`x${i}.${j}`)) / COLS, fy = (j + random(`y${i}.${j}`)) / ROWS;
      let c = sample(fx, fy);
      if (luma(c) < 0.995) {
        c = c.map((v, k) => clamp01(v + (random(`c${k}.${i}.${j}`) - 0.5) * NOISE));
      }
      out.push({ i, fx, c, y: luma(c), cbcr: chroma(c) });
    }
  }
  return out;
})();
const CLIPPED = GRID.filter((g) => g.y >= 0.995);
const CLIPPED_COLS = [...new Set(CLIPPED.map((g) => g.i))];
// The share of the sampled picture that clips, as the Waveform's readout words it.
const CLIPPED_SHARE = (100 * CLIPPED.length / GRID.length).toFixed(1);

// Dots as one path of small squares.
function dots(points, s) {
  return points.map(([x, y]) => `M${(x - s / 2).toFixed(1)} ${(y - s / 2).toFixed(1)}h${s.toFixed(1)}v${s.toFixed(1)}h${(-s).toFixed(1)}z`).join("");
}

// ---------------------------------------------------------------- the waveform

function waveformScene(frame, T, props, u, box) {
  const [m0, m1, m2] = marksOf(props, [0.1, 0.4, 0.7]);
  const sweep = ramp(frame, T, m0, 0.26, Easing.inOutSine);
  const scale = ramp(frame, T, m1, 0.08);
  const clips = ramp(frame, T, m2, 0.08);
  const pw = box.w * 0.5, ph = pw * 9 / 16;
  const px = box.x, py = box.y + (box.h - ph) / 2 - 10 * u;
  const sx = px + pw + 110 * u, sw = box.x + box.w - sx - 96 * u, sh = ph, sy = py;
  const scanX = sweep * COLS;
  const shown = GRID.filter((g) => g.i < scanX);
  const pts = shown.map((g) => [sx + g.fx * sw, sy + (1 - g.y) * sh]);
  const lines = [0, 0.25, 0.5, 0.75, 1].map((v) => {
    const yy = sy + (1 - v) * sh, lit = (v === 0 || v === 1) ? scale : 0;
    return `<line x1="${sx}" y1="${yy}" x2="${sx + sw}" y2="${yy}" stroke="${lit > 0.5 ? BRASS : PAPER}"
      stroke-opacity="${0.16 + 0.5 * lit}" stroke-width="${(1 + lit) * u}"/>`;
  }).join("");
  const label = (v, text) => mono(sx - 14 * u, sy + (1 - v) * sh + 8 * u, text, 20 * u, PAPER, 0.55, "end");
  const scanLine = sweep > 0 && sweep < 1
    ? `<line x1="${px + sweep * pw}" y1="${py - 8 * u}" x2="${px + sweep * pw}" y2="${py + ph + 8 * u}" stroke="${BRASS}" stroke-width="${3 * u}"/>
       <line x1="${sx + sweep * sw}" y1="${sy - 8 * u}" x2="${sx + sweep * sw}" y2="${sy + sh + 8 * u}" stroke="${BRASS}" stroke-width="${3 * u}"/>`
    : "";
  const colW = sw / COLS;
  const marks = CLIPPED_COLS.map((i) =>
    `<rect x="${sx + i * colW}" y="${sy - 6 * u}" width="${colW + 0.5}" height="${6 * u}" fill="${CLIP}"/>`).join("");
  const sunBox = `<circle cx="${px + SUN[0] * pw}" cy="${py + SUN[1] * ph}" r="${46 * u}" fill="none"
    stroke="${CLIP}" stroke-width="${3 * u}"/>`;
  const sides = `<g opacity="${scale}">
      ${sans(sx + sw + 18 * u, sy + 10 * u, "white", 26 * u, BRASS, 600, 1)}
      ${sans(sx + sw + 18 * u, sy + sh + 4 * u, "black", 26 * u, BRASS, 600, 1)}
      <path d="M${sx + sw + 40 * u} ${sy + sh - 30 * u} V${sy + 34 * u}" stroke="${BRASS}" stroke-width="${3 * u}"/>
      <path d="M${sx + sw + 30 * u} ${sy + 50 * u} L${sx + sw + 40 * u} ${sy + 32 * u} L${sx + sw + 50 * u} ${sy + 50 * u}"
        fill="none" stroke="${BRASS}" stroke-width="${3 * u}"/>
    </g>`;
  return `${picture("fjs-w", px, py, pw, ph, 1)}
    ${mono(px, py + ph + 44 * u, "THE PICTURE", 18 * u, PAPER, 0.6)}
    <rect x="${sx}" y="${sy}" width="${sw}" height="${sh}" fill="${SCOPE}"/>
    ${lines}
    ${label(1, "100")}${label(0.5, "50")}${label(0, "0")}
    <path d="${dots(pts, 2.6 * u)}" fill="#ffffff" fill-opacity="0.35"/>
    ${scanLine}
    ${sides}
    <g opacity="${clips}">${marks}${sunBox}
      ${mono(sx, sy + sh + 44 * u, `HIGHLIGHTS CLIPPED ${CLIPPED_SHARE} %`, 18 * u, CLIP, 1)}</g>
    ${mono(sx + sw, sy + sh + 44 * u, "WAVEFORM", 18 * u, PAPER, 0.6, "end")}`;
}

// ---------------------------------------------------------------- the vectorscope

const TARGETS = [["R", [0.75, 0, 0]], ["Mg", [0.75, 0, 0.75]], ["B", [0, 0, 0.75]],
                 ["Cy", [0, 0.75, 0.75]], ["G", [0, 0.75, 0]], ["Yl", [0.75, 0.75, 0]]];

function vectorscopeScene(frame, T, props, u, box) {
  const [m0, m1, m2] = marksOf(props, [0.1, 0.4, 0.7]);
  const trace = ramp(frame, T, m0, 0.1);
  const hue = ramp(frame, T, m1, 0.1);
  const strength = ramp(frame, T, m2, 0.22);
  const sat = 1 + 0.7 * strength;
  const pw = box.w * 0.5, ph = pw * 9 / 16;
  const px = box.x, py = box.y + (box.h - ph) / 2 - 10 * u;
  const side = Math.min(box.h - 90 * u, box.w - pw - 140 * u);
  const sx = px + pw + 110 * u + (box.x + box.w - (px + pw + 110 * u) - side) / 2, sy = box.y + (box.h - side) / 2 - 10 * u;
  const cx = sx + side / 2, cy = sy + side / 2, k = side;  // ±0.5 fills the square
  const at = ([cb, cr]) => [cx + cb * k, cy - cr * k];
  const pts = GRID.map((g) => at([g.cbcr[0] * sat, g.cbcr[1] * sat]));
  const targets = TARGETS.map(([name, c]) => {
    const [tx, ty] = at(chroma(c));
    const len = Math.hypot(tx - cx, ty - cy), ox = (tx - cx) / len, oy = (ty - cy) / len;
    return `<rect x="${tx - 9 * u}" y="${ty - 9 * u}" width="${18 * u}" height="${18 * u}" fill="none"
        stroke="${PAPER}" stroke-opacity="0.6" stroke-width="${1.5 * u}"/>
      ${mono(tx + ox * 30 * u, ty + oy * 30 * u + 7 * u, name, 19 * u, PAPER, 0.75, "middle")}`;
  }).join("");
  // The sky's direction: the mean of the blue samples.
  const sky = GRID.filter((g) => g.cbcr[0] > 0.05);
  const mean = sky.reduce((a, g) => [a[0] + g.cbcr[0], a[1] + g.cbcr[1]], [0, 0]).map((v) => v / sky.length);
  const ang = Math.atan2(mean[1], mean[0]);
  const reach = 0.36;
  const [hx, hy] = at([Math.cos(ang) * reach, Math.sin(ang) * reach]);
  const arrow = (x1, y1, x2, y2, color, w) => {
    const a = Math.atan2(y2 - y1, x2 - x1), hl = 18 * u;
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${w}"/>
      <path d="M${x2} ${y2} L${x2 - hl * Math.cos(a - 0.45)} ${y2 - hl * Math.sin(a - 0.45)} M${x2} ${y2} L${x2 - hl * Math.cos(a + 0.45)} ${y2 - hl * Math.sin(a + 0.45)}"
        stroke="${color}" stroke-width="${w}" fill="none"/>`;
  };
  // The strength ruler: ticks along the sky's direction, out from the centre.
  const nx = Math.sin(ang), ny = Math.cos(ang);
  const ticks = [0.1, 0.2, 0.3].map((r) => {
    const [tx, ty] = at([Math.cos(ang) * r, Math.sin(ang) * r]);
    return `<line x1="${tx - nx * 10 * u}" y1="${ty - ny * 10 * u}" x2="${tx + nx * 10 * u}" y2="${ty + ny * 10 * u}"
      stroke="${EMBER}" stroke-width="${3 * u}"/>`;
  }).join("");
  const [mx, my] = at([Math.cos(ang) * 0.2, Math.sin(ang) * 0.2]);
  const lx = mx + nx * 40 * u, ly = my + ny * 40 * u;
  return `${picture("fjs-v", px, py, pw, ph, sat)}
    ${mono(px, py + ph + 44 * u, "THE PICTURE", 18 * u, PAPER, 0.6)}
    <rect x="${sx}" y="${sy}" width="${side}" height="${side}" fill="${SCOPE}"/>
    <line x1="${cx - side / 2}" y1="${cy}" x2="${cx + side / 2}" y2="${cy}" stroke="${PAPER}" stroke-opacity="0.12" stroke-width="${u}"/>
    <line x1="${cx}" y1="${cy - side / 2}" x2="${cx}" y2="${cy + side / 2}" stroke="${PAPER}" stroke-opacity="0.12" stroke-width="${u}"/>
    ${targets}
    <path d="${dots(pts, 3.4 * u)}" fill="#ffffff" fill-opacity="${0.3 * trace}"/>
    <g opacity="${hue}">
      ${arrow(cx, cy, hx, hy, BRASS, 4 * u)}
      ${sans(hx + 16 * u, hy + 40 * u, "hue", 30 * u, BRASS, 700)}
    </g>
    <g opacity="${strength > 0 ? Math.min(1, strength * 4) : 0}">
      ${ticks}
      ${sans(lx, ly + 10 * u, "strength", 30 * u, EMBER, 700, 1, "end")}
    </g>
    <circle cx="${cx}" cy="${cy}" r="${7 * u}" fill="none" stroke="${PAPER}" stroke-opacity="${0.5 * trace}" stroke-width="${2 * u}"/>
    ${mono(sx + side, sy + side + 44 * u, "VECTORSCOPE", 18 * u, PAPER, 0.6, "end")}`;
}

// ---------------------------------------------------------------- the panel

export function render(frame, props, ctx) {
  const u = ctx.height / 1080;
  const T = ctx.durationInFrames;
  const x0 = props.x * u, y0 = props.y * u, w = props.width * u, h = w * 0.475;
  const box = { x: x0 + 34 * u, y: y0 + 74 * u, w: w - 68 * u, h: h - 104 * u };
  const fadeIn = props.fade_in ? interpolate(frame, [0, 10], [0, 1], { clamp: true }) : 1;
  const fadeOut = props.fade_out
    ? interpolate(frame, [T - 10, T - 1], [1, 0], { clamp: true }) : 1;
  const scene = props.scene === "vectorscope" ? vectorscopeScene : waveformScene;
  return svg(ctx, `
    <g opacity="${fadeIn * fadeOut}">
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="${INK}" opacity="0.94"/>
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="none" stroke="${PAPER}"
            stroke-opacity="0.16" stroke-width="${1.5 * u}"/>
      ${mono(x0 + 34 * u, y0 + 46 * u, props.title, 22 * u, BRASS)}
      ${scene(frame, T, props, u, box)}
      ${mono(x0 + w - 34 * u, y0 + 46 * u, props.footer, 17 * u, PAPER, 0.6, "end")}
    </g>`);
}
