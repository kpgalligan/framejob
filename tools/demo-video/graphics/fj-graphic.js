// Motion graphics' explainer (road map "feature-videos" FV2, the Motion graphics video): what a
// graphic is, drawn as Frame Job draws one. `scene` picks one of three diagrams:
// - "module": a module's file (its schema and its `render`) beside the frame it draws: the
//   frame starts clear (a checkerboard), a lower third slides in as the frame count ticks, a
//   strip of five frames lights as each is drawn, and then a picture shows through wherever the
//   graphic draws nothing (the tracks below);
// - "props": the schema's text, colour and number lit in turn, then the inspector's controls for
//   them (a field, a swatch, a slider), each changed in turn, the frame drawing each change;
// - "templates": the 23 bundled templates under their four categories, in the order the Insert
//   Graphic sheet lists them; the categories lit; then the Lower third copied into a project.
// `marks` are the clip fractions the builder writes from the narration (`mark_words`): three for
// "module" and "templates", four for "props". `x`, `y` place the panel's top-left corner and
// `width` its width, in 1080-line units; its height is 0.475 of its width.
export const meta = { name: "Frame Job graphic", durationInFrames: 240 };

export const schema = {
  scene:    { type: "enum", default: "module", options: ["module", "props", "templates"] },
  title:    { type: "string", default: "A GRAPHIC" },
  footer:   { type: "string", default: "CLIP  ▸  GRAPHIC" },
  marks:    { type: "string", default: "" },
  x:        { type: "number", default: 160 },
  y:        { type: "number", default: 110 },
  width:    { type: "number", default: 1600, min: 900, max: 1800 },
  fade_in:  { type: "boolean", default: true },
  fade_out: { type: "boolean", default: true },
};

const INK = "#101915", PAPER = "#FBF8F1", TEAL = "#1F8564", BRASS = "#F2C14E", EMBER = "#F4653F";
const PANEL = "#1B2421", MINT = "#6FD0A8";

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

function panel(x, y, w, h, u, lit = 1) {
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${12 * u}" fill="${PANEL}"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${12 * u}" fill="none" stroke="${PAPER}"
      stroke-opacity="${0.12 + 0.2 * lit}" stroke-width="${1.5 * u}"/>`;
}

// A line of code as coloured runs: [text, colour] pairs, set in IBM Plex Mono.
function codeLine(x, y, runs, size) {
  const spans = runs.map(([text, fill]) => `<tspan fill="${fill}">${escapeXml(text)}</tspan>`).join("");
  return `<text x="${x}" y="${y}" font-family="'IBM Plex Mono'" font-weight="400" font-size="${size}"
    xml:space="preserve">${spans}</text>`;
}

const KEY = MINT, STR = BRASS, PUN = "#8E9A95", NAME = PAPER;
const SCHEMA = [
  [["export const ", KEY], ["schema", NAME], [" = {", PUN]],
  [["  title", NAME], [":  { type: ", PUN], ["\"string\"", STR], [" },", PUN]],
  [["  accent", NAME], [": { type: ", PUN], ["\"color\"", STR], [" },", PUN]],
  [["  size", NAME], [":   { type: ", PUN], ["\"number\"", STR], [", min: 12, max: 200 },", PUN]],
  [["};", PUN]],
];
const RENDER = [
  [["export function ", KEY], ["render", NAME], ["(frame, props, ctx) {", PUN]],
  [["  const ", KEY], ["x = slide(frame);", NAME]],
  [["  return ", KEY], ["svg(ctx, bar(x, props));", NAME]],
  [["}", PUN]],
];

// ---------------------------------------------------------------- the frame a graphic draws

// The checkerboard of a clear frame, and the picture on the tracks below: a hazy valley under
// a pale sky with a stone wall across the foot.
function defs(u) {
  return `<pattern id="fjg-check" width="${24 * u}" height="${24 * u}" patternUnits="userSpaceOnUse">
      <rect width="${24 * u}" height="${24 * u}" fill="#2A3330"/>
      <rect width="${12 * u}" height="${12 * u}" fill="#3A4541"/>
      <rect x="${12 * u}" y="${12 * u}" width="${12 * u}" height="${12 * u}" fill="#3A4541"/>
    </pattern>
    <linearGradient id="fjg-valley" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#C9CCC2" stop-opacity="0.55"/><stop offset="1" stop-color="#4E5A55" stop-opacity="0.9"/>
    </linearGradient>
    <linearGradient id="fjg-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#B9C6CC"/><stop offset="0.55" stop-color="#E9E1D2"/><stop offset="1" stop-color="#C7CDC8"/>
    </linearGradient>`;
}

function landscape(x, y, w, h) {
  const p = (fx, fy) => `${(x + fx * w).toFixed(1)},${(y + fy * h).toFixed(1)}`;
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#fjg-sky)"/>
    <polygon points="${p(0, 0.5)} ${p(0.14, 0.36)} ${p(0.27, 0.46)} ${p(0.42, 0.3)} ${p(0.6, 0.44)} ${p(0.78, 0.34)} ${p(1, 0.47)} ${p(1, 1)} ${p(0, 1)}" fill="#8C9BA0"/>
    <polygon points="${p(0, 0.62)} ${p(0.2, 0.5)} ${p(0.38, 0.6)} ${p(0.55, 0.52)} ${p(0.74, 0.62)} ${p(1, 0.55)} ${p(1, 1)} ${p(0, 1)}" fill="#5E7078"/>
    <polygon points="${p(0.2, 0.74)} ${p(0.5, 0.66)} ${p(1, 0.6)} ${p(1, 1)} ${p(0.2, 1)}" fill="url(#fjg-valley)"/>
    <polygon points="${p(0, 0.66)} ${p(0.55, 0.88)} ${p(0.62, 1)} ${p(0, 1)}" fill="#6E655C"/>
    <polygon points="${p(0, 0.66)} ${p(0.55, 0.88)} ${p(0.55, 0.9)} ${p(0, 0.69)}" fill="#8F857A"/>`;
}

// A lower third in a frame `w` wide at (x, y): `slide` 0-1 brings it in from the left.
function lowerThird(x, y, w, h, slide, look) {
  const k = w / 1920;
  const size = (look.size ?? 64) * k;
  const title = look.title ?? "Jane Doe", subtitle = look.subtitle ?? "Director of Photography";
  const titleW = measureText(title, { family: "Montserrat", size, weight: 900 }).width;
  const subW = measureText(subtitle, { family: "Montserrat", size: size / 2, weight: 800 }).width;
  const boxW = Math.max(titleW, subW) + 90 * k, boxH = size * 1.75 + 40 * k;
  const bx = x + mix(-boxW - 40 * k, 96 * k, slide), by = y + h - 110 * k - boxH;
  return `<g opacity="${Math.min(1, slide * 3)}">
      <rect x="${bx}" y="${by}" width="${boxW}" height="${boxH}" fill="#101014" opacity="0.88"/>
      <rect x="${bx}" y="${by}" width="${10 * k}" height="${boxH}" fill="${look.accent ?? EMBER}"/>
      <text x="${bx + 44 * k}" y="${by + 22 * k + size}" font-family="Montserrat" font-weight="900"
        font-size="${size}" fill="#FFFFFF">${escapeXml(title)}</text>
      <text x="${bx + 44 * k}" y="${by + 30 * k + size * 1.55}" font-family="Montserrat" font-weight="800"
        font-size="${size / 2}" fill="#E8E6E0">${escapeXml(subtitle)}</text>
    </g>`;
}

// One frame of the graphic: clear (`picture` 0) or over the picture (1), clipped to its rect.
function shot(id, x, y, w, h, u, slide, picture, look) {
  return `<clipPath id="fjg-${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath>
    <g clip-path="url(#fjg-${id})">
      <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#fjg-check)"/>
      <g opacity="${picture}">${landscape(x, y, w, h)}</g>
      ${lowerThird(x, y, w, h, slide, look)}
    </g>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="none" stroke="${PAPER}" stroke-opacity="0.45"
      stroke-width="${1.5 * u}"/>`;
}

// ---------------------------------------------------------------- the scenes

const LOOK = { title: "Ridge Lookout", subtitle: "Day three, above the valley" };

// "module": the file beside the frame it draws.
function moduleScene(frame, T, fps, props, u, box) {
  const [mProgram, mFrame, mClear] = marksOf(props, [0.1, 0.4, 0.7]);
  const cw = 690 * u, ch = 560 * u, cx = box.x, cy = box.y + 20 * u;
  const lit = ramp(frame, T, mProgram, 0.06);
  const size = 21 * u, pitch = 38 * u;
  const lines = [...SCHEMA, [], ...RENDER];
  const code = lines.map((runs, i) => {
    const shown = ramp(frame, T, mProgram + i * 0.012, 0.03);
    return `<g opacity="${0.15 + 0.85 * shown}">${codeLine(cx + 30 * u, cy + 96 * u + i * pitch, runs, size)}</g>`;
  }).join("");
  const draws = ramp(frame, T, mFrame, 0.05);
  const renderBar = `<rect x="${cx + 12 * u}" y="${cy + 96 * u + 5.3 * pitch}" width="${6 * u}"
      height="${pitch * 4}" rx="${3 * u}" fill="${EMBER}" opacity="${draws}"/>`;
  // The frame count runs at the clip's rate from the mark; the lower third enters over its
  // first 20 frames, as the template's own entrance does.
  const start = mFrame * T;
  const drawn = Math.max(0, frame - start);
  const slide = Easing.outCubic(Math.min(1, drawn / 20));
  const picture = ramp(frame, T, mClear + 0.03, 0.08);
  const pw = 720 * u, ph = pw * 9 / 16, px = box.x + box.w - pw, py = box.y + 20 * u;
  const strip = [0, 5, 10, 15, 20].map((f, i) => {
    const tw = 128 * u, th = tw * 9 / 16, tx = px + i * (tw + 20 * u), ty = py + ph + 72 * u;
    const on = drawn >= f && draws > 0 ? 1 : 0.25;
    return `<g opacity="${on}">${shot(`strip${i}`, tx, ty, tw, th, u, Easing.outCubic(f / 20), picture, LOOK)}
      ${mono(tx, ty + th + 26 * u, `FRAME ${f}`, 14 * u, PAPER, 0.7)}</g>`;
  }).join("");
  const count = String(Math.floor(drawn)).padStart(3, "0");
  const caption = picture > 0.05 ? "CLEAR WHERE IT DRAWS NOTHING: THE TRACKS BELOW SHOW"
    : draws > 0.05 ? "RENDER DRAWS EACH FRAME AFRESH" : "A MODULE: ONE .JS FILE IN YOUR PROJECT";
  return `${panel(cx, cy, cw, ch, u, lit)}
    ${mono(cx + 30 * u, cy + 44 * u, "graphics/lower-third.js", 16 * u, BRASS, 0.9)}
    ${code}${renderBar}
    ${shot("main", px, py, pw, ph, u, slide, picture, LOOK)}
    <g opacity="${draws}">
      ${mono(px, py + ph + 44 * u, `FRAME ${count}`, 22 * u, BRASS)}
      ${mono(px + pw, py + ph + 44 * u, "RENDER(FRAME) → A PICTURE", 16 * u, PAPER, 0.7, "end")}
    </g>
    ${strip}
    ${mono(box.x + box.w / 2, box.y + box.h - 6 * u, caption, 17 * u, PAPER, 0.85, "middle")}`;
}

// "props": the schema's entries lit, then the inspector's controls for them, each changed.
function propsScene(frame, T, fps, props, u, box) {
  const [mText, mColor, mNumber, mInspector] = marksOf(props, [0.1, 0.2, 0.3, 0.5]);
  const cw = 690 * u, cx = box.x, cy = box.y + 20 * u;
  const size = 21 * u, pitch = 40 * u;
  const lights = [null, mText, mColor, mNumber, null];
  const code = SCHEMA.map((runs, i) => {
    const on = lights[i] === null ? 0 : ramp(frame, T, lights[i], 0.04);
    const y = cy + 84 * u + i * pitch;
    return `<rect x="${cx + 14 * u}" y="${y - pitch * 0.72}" width="${cw - 28 * u}" height="${pitch * 0.95}"
        rx="${5 * u}" fill="${EMBER}" opacity="${0.16 * on}"/>
      <rect x="${cx + 14 * u}" y="${y - pitch * 0.72}" width="${5 * u}" height="${pitch * 0.95}" fill="${EMBER}" opacity="${on}"/>
      ${codeLine(cx + 30 * u, y, runs, size)}`;
  }).join("");
  // The inspector builds in at its mark; the three changes share what is left of the clip.
  const shown = ramp(frame, T, mInspector, 0.06);
  const span = Math.max(0.12, 0.94 - (mInspector + 0.07));
  const step = span / 3;
  const typed = ramp(frame, T, mInspector + 0.07, step * 0.8, Easing.linear);
  const recolor = ramp(frame, T, mInspector + 0.07 + step, step * 0.7);
  const grow = ramp(frame, T, mInspector + 0.07 + step * 2, step * 0.8);
  const name = "Ridge Lookout";
  const title = typed <= 0 ? "Jane Doe" : name.slice(0, Math.max(1, Math.round(typed * name.length)));
  const accent = interpolateColors(recolor, [0, 1], [EMBER, "#2EB88A"]);
  const value = Math.round(mix(64, 96, grow));
  const iy = cy + 300 * u, ih = 270 * u;
  const row = (i, label, control, on) => {
    const y = iy + 76 * u + i * 62 * u;
    return `<g opacity="${shown}" transform="translate(0 ${(1 - shown) * -24 * u})">
        <rect x="${cx + 14 * u}" y="${y - 38 * u}" width="${cw - 28 * u}" height="${54 * u}" rx="${5 * u}"
          fill="${BRASS}" opacity="${0.12 * on}"/>
        ${sans(cx + 34 * u, y, label, 24 * u, PAPER, 600)}${control(cx + 200 * u, y)}</g>`;
  };
  const field = (x, y) => `<rect x="${x}" y="${y - 30 * u}" width="${440 * u}" height="${40 * u}" rx="${4 * u}"
      fill="#0E1513" stroke="${PAPER}" stroke-opacity="0.3" stroke-width="${1.2 * u}"/>
    ${sans(x + 14 * u, y - 2 * u, title + (typed > 0 && typed < 1 ? "|" : ""), 22 * u, PAPER, 500)}`;
  const swatch = (x, y) => `<rect x="${x}" y="${y - 30 * u}" width="${40 * u}" height="${40 * u}" rx="${4 * u}"
      fill="${accent}" stroke="${PAPER}" stroke-opacity="0.4" stroke-width="${1.2 * u}"/>`;
  const slider = (x, y) => {
    const tx = x, tw = 300 * u, knob = tx + tw * (value - 12) / 188;
    return `<rect x="${tx}" y="${y - 12 * u}" width="${tw}" height="${4 * u}" rx="${2 * u}" fill="#3A4541"/>
      <rect x="${tx}" y="${y - 12 * u}" width="${knob - tx}" height="${4 * u}" rx="${2 * u}" fill="#2D7FF9"/>
      <rect x="${knob - 6 * u}" y="${y - 22 * u}" width="${12 * u}" height="${24 * u}" rx="${2 * u}" fill="${PAPER}"/>
      <rect x="${tx + tw + 30 * u}" y="${y - 30 * u}" width="${110 * u}" height="${40 * u}" rx="${4 * u}"
        fill="#0E1513" stroke="${PAPER}" stroke-opacity="0.3" stroke-width="${1.2 * u}"/>
      ${mono(tx + tw + 46 * u, y - 2 * u, String(value), 20 * u, PAPER)}`;
  };
  const pw = 760 * u, ph = pw * 9 / 16, px = box.x + box.w - pw, py = box.y + 70 * u;
  const caption = shown > 0.05 ? "THE INSPECTOR GIVES EACH ONE A CONTROL" : "THE MODULE NAMES WHAT YOU CAN CHANGE";
  return `${panel(cx, cy, cw, 260 * u, u, 1)}
    ${mono(cx + 30 * u, cy + 40 * u, "SCHEMA", 16 * u, BRASS, 0.9)}
    ${code}
    <g opacity="${shown}">${panel(cx, iy, cw, ih, u, 1)}
      ${mono(cx + 30 * u, iy + 36 * u, "PROPERTIES", 16 * u, BRASS, 0.9)}</g>
    ${row(0, "title", field, typed > 0 && typed < 1 ? 1 : 0)}
    ${row(1, "accent", swatch, recolor > 0 && recolor < 1 ? 1 : 0)}
    ${row(2, "size", slider, grow > 0 && grow < 1 ? 1 : 0)}
    ${shot("props", px, py, pw, ph, u, 1, 1, { title, accent, size: value })}
    ${mono(px, py - 16 * u, "THE FRAME IT DRAWS", 15 * u, PAPER, 0.6)}
    ${mono(box.x + box.w / 2, box.y + box.h - 6 * u, caption, 17 * u, PAPER, 0.85, "middle")}`;
}

// The 23 templates as the Insert Graphic sheet lists them: categories alphabetically, each
// category's graphics by title, each with a small generic drawing of what it is.
const CATEGORIES = [
  ["DATA & TIME", [["Bar chart", "bars"], ["Countdown", "ring"], ["Counter", "number"],
    ["Donut chart", "donut"], ["Gauge", "dial"], ["Line chart", "line"], ["Progress bar", "progress"]]],
  ["SCREENCAST", [["Arrow highlight", "arrow"], ["Callout", "callout"], ["Keyboard keys", "keys"],
    ["Step badge", "badge"], ["Window frame", "window"]]],
  ["SOCIAL & YOUTUBE", [["End screen", "screens"], ["Handle tag", "pill"], ["Social popup", "heart"],
    ["Subscribe button", "button"]]],
  ["TITLES & TEXT", [["Chapter card", "chapter"], ["Kinetic type", "kinetic"], ["Logo reveal", "logo"],
    ["Lower third", "lower"], ["News ticker", "ticker"], ["Quote card", "quote"], ["Title card", "title"]]],
];

// A 72 x 40 drawing at (x, y) for `kind`, in units of `k` (1080-line units scaled).
function glyph(kind, x, y, k) {
  const r = (a, b, w, h, fill, o = 1, rx = 1) => `<rect x="${x + a * k}" y="${y + b * k}" width="${w * k}"
    height="${h * k}" rx="${rx * k}" fill="${fill}" opacity="${o}"/>`;
  const c = (a, b, rad, fill, stroke = "none", sw = 0) => `<circle cx="${x + a * k}" cy="${y + b * k}" r="${rad * k}"
    fill="${fill}" stroke="${stroke}" stroke-width="${sw * k}"/>`;
  const line = (pts, stroke, sw = 2.5) => `<polyline points="${pts.map(([a, b]) => `${x + a * k},${y + b * k}`).join(" ")}"
    fill="none" stroke="${stroke}" stroke-width="${sw * k}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const arc = (a, b, rad, from, to, stroke, sw) => {
    const p = (d) => [x + (a + rad * Math.cos(d * Math.PI / 180)) * k, y + (b + rad * Math.sin(d * Math.PI / 180)) * k];
    const [x0, y0] = p(from), [x1, y1] = p(to);
    return `<path d="M ${x0} ${y0} A ${rad * k} ${rad * k} 0 ${to - from > 180 ? 1 : 0} 1 ${x1} ${y1}" fill="none"
      stroke="${stroke}" stroke-width="${sw * k}" stroke-linecap="round"/>`;
  };
  const kinds = {
    bars: () => r(10, 24, 9, 12, "#2D7FF9") + r(24, 14, 9, 22, "#2D7FF9") + r(38, 20, 9, 16, "#2D7FF9") + r(52, 6, 9, 30, "#2D7FF9"),
    ring: () => arc(36, 20, 14, -90, 270, "#3A4541", 4) + arc(36, 20, 14, -90, 120, EMBER, 4),
    number: () => mono(x + 36 * k, y + 28 * k, "1,284", 15 * k, PAPER, 1, "middle"),
    donut: () => arc(36, 20, 13, -90, 70, EMBER, 7) + arc(36, 20, 13, 70, 180, "#2D7FF9", 7) + arc(36, 20, 13, 180, 270, BRASS, 7),
    dial: () => arc(36, 24, 15, 135, 405, "#3A4541", 3) + arc(36, 24, 15, 135, 330, EMBER, 3) + line([[36, 24], [46, 14]], PAPER, 2),
    line: () => line([[8, 32], [22, 24], [34, 28], [48, 14], [64, 8]], "#2D7FF9", 3),
    progress: () => r(8, 17, 56, 7, "#3A4541", 1, 3) + r(8, 17, 38, 7, "#2D7FF9", 1, 3),
    arrow: () => `<rect x="${x + 40 * k}" y="${y + 6 * k}" width="${24 * k}" height="${16 * k}" rx="${3 * k}" fill="none" stroke="${BRASS}" stroke-width="${2.5 * k}"/>` + line([[10, 34], [36, 18]], BRASS, 2.5),
    callout: () => c(46, 16, 10, "none", EMBER, 2.5) + line([[12, 34], [36, 22]], EMBER, 2.5),
    keys: () => r(12, 10, 20, 20, "#E8E6E0", 1, 4) + r(38, 10, 20, 20, "#E8E6E0", 1, 4) + r(16, 26, 12, 2, EMBER),
    badge: () => c(16, 20, 11, EMBER) + r(26, 13, 38, 14, "#3A4541", 1, 7),
    window: () => `<rect x="${x + 8 * k}" y="${y + 4 * k}" width="${56 * k}" height="${32 * k}" rx="${4 * k}" fill="none" stroke="${PAPER}" stroke-width="${2 * k}"/>` + c(14, 9, 1.8, EMBER) + c(20, 9, 1.8, BRASS) + c(26, 9, 1.8, MINT),
    screens: () => r(6, 6, 27, 15, "#3A4541", 1, 2) + r(39, 6, 27, 15, "#3A4541", 1, 2) + c(36, 31, 5, "none", EMBER, 2),
    pill: () => r(8, 10, 20, 20, EMBER, 1, 4) + r(24, 13, 40, 14, "#E8E6E0", 1, 7),
    heart: () => `<path d="M ${x + 36 * k} ${y + 33 * k} C ${x + 14 * k} ${y + 20 * k} ${x + 22 * k} ${y + 2 * k} ${x + 36 * k} ${y + 13 * k}
      C ${x + 50 * k} ${y + 2 * k} ${x + 58 * k} ${y + 20 * k} ${x + 36 * k} ${y + 33 * k} Z" fill="${EMBER}"/>`,
    button: () => r(12, 11, 48, 18, "#E5322D", 1, 4) + r(20, 18, 32, 4, "#FFFFFF", 0.9, 2),
    chapter: () => mono(x + 22 * k, y + 30 * k, "01", 22 * k, "none", 1, "middle").replace('fill="none"', `fill="none" stroke="${EMBER}" stroke-width="${1.2 * k}"`) + r(40, 18, 24, 3, EMBER),
    kinetic: () => r(8, 10, 18, 7, PAPER) + r(30, 10, 30, 7, BRASS) + r(14, 23, 26, 7, PAPER) + r(44, 23, 16, 7, PAPER),
    logo: () => r(8, 18, 56, 4, EMBER) + r(18, 8, 36, 7, PAPER, 0.9),
    lower: () => r(6, 22, 40, 12, "#101014") + r(6, 22, 3, 12, EMBER) + r(12, 25, 24, 3, PAPER) + r(12, 30, 16, 2, PAPER, 0.7),
    ticker: () => r(4, 26, 64, 10, "#101014") + r(4, 26, 14, 10, "#E5322D") + c(32, 31, 1.6, EMBER) + r(36, 29.5, 26, 3, PAPER, 0.8),
    quote: () => mono(x + 14 * k, y + 30 * k, "“", 30 * k, BRASS) + r(30, 12, 32, 4, PAPER, 0.85) + r(30, 21, 26, 4, PAPER, 0.85),
    title: () => `<rect x="${x + 4 * k}" y="${y + 2 * k}" width="${64 * k}" height="${36 * k}" rx="${2 * k}" fill="url(#fjg-title)"/>` + r(16, 18, 40, 6, "#FFFFFF"),
  };
  return `<rect x="${x}" y="${y}" width="${72 * k}" height="${40 * k}" rx="${4 * k}" fill="#0E1513"/>${(kinds[kind] || (() => ""))()}`;
}

// "templates": the categories and their tiles, then the Lower third copied into a project.
function templatesScene(frame, T, fps, props, u, box) {
  const [mAll, mCategories, mCopy] = marksOf(props, [0.1, 0.4, 0.7]);
  const gap = 28 * u, cw = (box.w - gap * 3) / 4, tileH = 58 * u, pitch = 68 * u;
  const heads = ramp(frame, T, mCategories, 0.06);
  const copy = ramp(frame, T, mCopy, 0.12);
  const fly = ramp(frame, T, mCopy + 0.04, 0.12, Easing.inOutCubic);
  let index = 0, chosen = null;
  const columns = CATEGORIES.map(([name, items], col) => {
    const x = box.x + col * (cw + gap);
    const head = `${mono(x, box.y + 30 * u, name, 18 * u, heads > 0.5 ? BRASS : PAPER, 0.45 + 0.55 * heads)}
      <rect x="${x}" y="${box.y + 42 * u}" width="${cw * heads}" height="${3 * u}" fill="${EMBER}"/>`;
    const tiles = items.map(([title, kind], i) => {
      const order = index++;
      const pop = ramp(frame, T, mAll + order * 0.006, 0.05, Easing.outBack);
      const y = box.y + 62 * u + i * pitch;
      const isChosen = title === "Lower third";
      if (isChosen) chosen = { x, y };
      const dim = isChosen ? 1 : 1 - 0.55 * copy;
      return `<g opacity="${Math.min(1, pop) * dim}" transform="translate(${x + cw / 2} ${y + tileH / 2}) scale(${0.85 + 0.15 * pop}) translate(${-(x + cw / 2)} ${-(y + tileH / 2)})">
          <rect x="${x}" y="${y}" width="${cw}" height="${tileH}" rx="${8 * u}" fill="${PANEL}"
            stroke="${isChosen && copy > 0 ? EMBER : PAPER}" stroke-opacity="${isChosen && copy > 0 ? copy : 0.14}" stroke-width="${(isChosen ? 2.5 : 1.2) * u}"/>
          ${glyph(kind, x + 10 * u, y + 9 * u, u)}
          ${sans(x + 98 * u, y + 37 * u, title, 25 * u, PAPER, 600)}
        </g>`;
    }).join("");
    return head + tiles;
  }).join("");
  const count = Math.min(23, Math.round(23 * ramp(frame, T, mAll, 0.14, Easing.linear)));
  // The project: a folder chip at the foot, and the chosen tile's copy flying into it.
  const fw = 760 * u, fh = 74 * u, fx = box.x + box.w - fw, fy = box.y + box.h - fh;
  const copyX = mix(chosen.x, fx + fw - 330 * u, fly), copyY = mix(chosen.y, fy + 8 * u, fly);
  const copyW = mix(cw, 310 * u, fly);
  return `<defs><linearGradient id="fjg-title" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1b2a6b"/><stop offset="1" stop-color="#c2185b"/></linearGradient></defs>
    ${columns}
    ${mono(box.x, box.y + box.h - 18 * u, `${count} TEMPLATES · 4 CATEGORIES`, 18 * u, PAPER, 0.75 * (1 - copy))}
    <g opacity="${copy}">
      <rect x="${fx}" y="${fy}" width="${fw}" height="${fh}" rx="${10 * u}" fill="${INK}" stroke="${BRASS}" stroke-width="${1.5 * u}"/>
      ${mono(fx + 24 * u, fy + 44 * u, "YOUR PROJECT · GRAPHICS/", 17 * u, BRASS, 0.95)}
    </g>
    <g opacity="${fly > 0 ? 1 : 0}">
      <rect x="${copyX}" y="${copyY}" width="${copyW}" height="${tileH}" rx="${8 * u}" fill="${PANEL}" stroke="${EMBER}" stroke-width="${2 * u}"/>
      ${glyph("lower", copyX + 10 * u, copyY + 9 * u, u)}
      ${sans(copyX + 98 * u, copyY + 37 * u, fly > 0.6 ? "lower-third.js" : "Lower third", 24 * u, PAPER, 600)}
    </g>`;
}

export function render(frame, props, ctx) {
  const u = ctx.height / 1080;
  const T = ctx.durationInFrames;
  const x0 = props.x * u, y0 = props.y * u, w = props.width * u, h = w * 0.475;
  const box = { x: x0 + 34 * u, y: y0 + 74 * u, w: w - 68 * u, h: h - 104 * u };
  const fadeIn = props.fade_in ? interpolate(frame, [0, 10], [0, 1], { clamp: true }) : 1;
  const fadeOut = props.fade_out
    ? interpolate(frame, [T - 10, T - 1], [1, 0], { clamp: true }) : 1;
  const scene = props.scene === "props" ? propsScene
    : props.scene === "templates" ? templatesScene : moduleScene;
  return svg(ctx, `
    <defs>${defs(u)}</defs>
    <g opacity="${fadeIn * fadeOut}">
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="${INK}" opacity="0.94"/>
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="none" stroke="${PAPER}"
            stroke-opacity="0.16" stroke-width="${1.5 * u}"/>
      ${mono(x0 + 34 * u, y0 + 46 * u, props.title, 22 * u, BRASS)}
      ${scene(frame, T, ctx.fps, props, u, box)}
      ${mono(x0 + w - 34 * u, y0 + 46 * u, props.footer, 17 * u, PAPER, 0.6, "end")}
    </g>`);
}
