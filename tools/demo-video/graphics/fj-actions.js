// Animate with actions' explainer (road map "feature-videos", batch 1): a drawn photo on a
// canvas over the clip it is, with the clip's actions as numbered bands, as the timeline draws
// them. `scene` picks one of three diagrams:
// - "span": an action's band drawn on the clip, then the playhead crossing it while the picture
//   goes from how it was to the end you set, its scale, position and rotation counting along;
// - "held": past the band the picture stays at that end, until a second band takes it on (a
//   close-up), as a later action does;
// - "presets": a shape clip with an entrance and an exit drawn as wedges at its two ends, the
//   shape sliding in and out, then the clip's end trimmed and the exit's wedge moving with it.
// `marks` are the clip fractions the builder writes from the narration (`mark_words`): three for
// "span", four for "held" and "presets". `x`, `y` place the panel's top-left corner and `width`
// its width, in 1080-line units; its height is 0.475 of its width.
export const meta = { name: "Frame Job actions", durationInFrames: 240 };

export const schema = {
  scene:    { type: "enum", default: "span", options: ["span", "held", "presets"] },
  title:    { type: "string", default: "AN ACTION" },
  footer:   { type: "string", default: "CLIP  ▸  ADD ACTION" },
  marks:    { type: "string", default: "" },
  x:        { type: "number", default: 160 },
  y:        { type: "number", default: 110 },
  width:    { type: "number", default: 1600, min: 900, max: 1800 },
  fade_in:  { type: "boolean", default: true },
  fade_out: { type: "boolean", default: true },
};

const INK = "#101915", PAPER = "#FBF8F1", BRASS = "#F2C14E", EMBER = "#F4653F";
const PANEL = "#1B2421", MINT = "#5CD6B0", VIOLET = "#6A4B93", VIOLET_DARK = "#4A3467";
const TEAL = "#247686", TEAL_DARK = "#19525D";

// ---------------------------------------------------------------- small pieces

function marksOf(props, fallback) {
  const parsed = String(props.marks || "").split(",").map(Number).filter((n) => Number.isFinite(n));
  return parsed.length === fallback.length ? parsed : fallback;
}

function mono(x, y, text, size, fill, opacity = 1, anchor = "start") {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="'IBM Plex Mono'" font-weight="500"
    font-size="${size}" letter-spacing="${size * 0.12}" fill="${fill}" opacity="${opacity}">${escapeXml(text)}</text>`;
}

function sans(x, y, text, size, fill, weight = 600, opacity = 1, anchor = "start") {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="'Source Sans 3'" font-weight="${weight}"
    font-size="${size}" fill="${fill}" opacity="${opacity}">${escapeXml(text)}</text>`;
}

// 0 before the clip fraction `from`, 1 from `to` on, eased; a ramp that would run past 94 % of
// the clip is squeezed to end there, so the last move lands before the clip fades.
function ramp(frame, T, from, to, easing = Easing.inOutCubic) {
  const end = Math.min(to, 0.94), start = Math.min(from, end - 0.04);
  return interpolate(frame, [start * T, end * T], [0, 1], { easing, clamp: true });
}

const mix = (a, b, t) => a + (b - a) * t;

// A place on the canvas: scale and rotation, and the centre's offset as fractions of the canvas.
const WHOLE = { s: 1, x: 0, y: 0, r: 0 };
const PRINT = { s: 0.6, x: -0.13, y: -0.02, r: -6 };
const CLOSE = { s: 1.9, x: 0.01, y: -0.16, r: -6 };
const blend = (a, b, t) => ({ s: mix(a.s, b.s, t), x: mix(a.x, b.x, t), y: mix(a.y, b.y, t), r: mix(a.r, b.r, t) });

// ---------------------------------------------------------------- the picture

// The photo, drawn in a w x h box centred on the origin: a street between two rows of houses
// and a red tram on its rails.
function street(w, h) {
  const p = (fx, fy) => `${((fx - 0.5) * w).toFixed(1)},${((fy - 0.5) * h).toFixed(1)}`;
  const r = (fx, fy, fw, fh, fill, o = 1) => `<rect x="${((fx - 0.5) * w).toFixed(1)}" y="${((fy - 0.5) * h).toFixed(1)}"
    width="${(fw * w).toFixed(1)}" height="${(fh * h).toFixed(1)}" fill="${fill}" opacity="${o}"/>`;
  const windows = [];
  for (const [x0, y0, dx, dy, n, m, fw, fh] of [[0.03, 0.1, 0.09, 0.17, 3, 3, 0.035, 0.09], [0.72, 0.08, 0.09, 0.17, 3, 3, 0.035, 0.09]]) {
    for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) windows.push(r(x0 + i * dx, y0 + j * dy, fw, fh, "#5C5A55", 0.75));
  }
  return `${r(0, 0, 1, 1, "#E6E9E6")}
    <polygon points="${p(0, 0)} ${p(0.31, 0)} ${p(0.37, 0.62)} ${p(0, 0.74)}" fill="#C9B79A"/>
    <polygon points="${p(0.31, 0)} ${p(0.36, 0.06)} ${p(0.41, 0.6)} ${p(0.37, 0.62)}" fill="#9C8B72"/>
    <polygon points="${p(1, 0)} ${p(0.69, 0)} ${p(0.6, 0.6)} ${p(1, 0.74)}" fill="#DDC49A"/>
    <polygon points="${p(0.69, 0)} ${p(0.61, 0.05)} ${p(0.56, 0.6)} ${p(0.6, 0.6)}" fill="#4F7F68"/>
    ${windows.join("")}
    ${r(0.68, 0.0, 0.035, 0.3, "#F0C93C")}
    <polygon points="${p(0, 0.74)} ${p(0.37, 0.61)} ${p(0.6, 0.6)} ${p(1, 0.74)} ${p(1, 1)} ${p(0, 1)}" fill="#8D8C88"/>
    <polygon points="${p(0.45, 0.78)} ${p(0.46, 0.78)} ${p(0.5, 1)} ${p(0.48, 1)}" fill="#5C5B58"/>
    <polygon points="${p(0.53, 0.78)} ${p(0.54, 0.78)} ${p(0.71, 1)} ${p(0.685, 1)}" fill="#5C5B58"/>
    <path d="M ${p(0.49, 0.32)} L ${p(0.5, 0)}" stroke="#3B3A38" stroke-width="${w * 0.003}"/>
    ${r(0.41, 0.4, 0.13, 0.22, "#EFE6D2")}
    ${r(0.44, 0.345, 0.07, 0.05, "#C0281F")}
    ${r(0.425, 0.44, 0.03, 0.13, "#39424A")}${r(0.462, 0.44, 0.03, 0.13, "#39424A")}${r(0.499, 0.44, 0.03, 0.13, "#39424A")}
    ${r(0.405, 0.6, 0.14, 0.15, "#D0261E")}
    ${r(0.415, 0.75, 0.12, 0.035, "#26231F")}
    <circle cx="${((0.475 - 0.5) * w).toFixed(1)}" cy="${((0.68 - 0.5) * h).toFixed(1)}" r="${w * 0.013}" fill="#F4E7C2"/>`;
}

const placed = (at, f) => `translate(${f.x + f.w / 2 + at.x * f.w} ${f.y + f.h / 2 + at.y * f.h}) rotate(${at.r}) scale(${at.s})`;

function outline(at, f, u, color, dash, opacity) {
  return `<g transform="${placed(at, f)}" opacity="${opacity}"><rect x="${-f.w / 2}" y="${-f.h / 2}" width="${f.w}" height="${f.h}"
    fill="none" stroke="${color}" stroke-width="${3 * u / at.s}" ${dash ? `stroke-dasharray="${12 * u / at.s} ${8 * u / at.s}"` : ""}/></g>`;
}

// The canvas with the photo at `at`, and whatever `over` draws in front, clipped to the frame.
function canvas(f, at, u, over = "") {
  return `<clipPath id="fja-frame"><rect x="${f.x}" y="${f.y}" width="${f.w}" height="${f.h}"/></clipPath>
    <rect x="${f.x}" y="${f.y}" width="${f.w}" height="${f.h}" fill="#0C1210"/>
    <g clip-path="url(#fja-frame)"><g transform="${placed(at, f)}">${street(f.w, f.h)}</g>${over}</g>
    <rect x="${f.x}" y="${f.y}" width="${f.w}" height="${f.h}" fill="none" stroke="${PAPER}" stroke-opacity="0.45" stroke-width="${1.5 * u}"/>`;
}

// ---------------------------------------------------------------- the clip on the timeline

// The ruler and one clip under it: `clip` {from, to, name, shape}, `bands` [{n, from, to, draw,
// lit}] in seconds, the playhead at `head` (null hides it), `extra` drawn over the clip.
function timeline(box, u, seconds, clip, bands, head, extra = "", headOpacity = 1) {
  const xOf = (s) => box.x + box.w * s / seconds;
  const ruler = [];
  for (let s = 0; s <= seconds; s++) {
    ruler.push(`<line x1="${xOf(s)}" y1="${box.y + 8 * u}" x2="${xOf(s)}" y2="${box.y + 24 * u}" stroke="${PAPER}" stroke-opacity="0.4" stroke-width="${1.5 * u}"/>
      ${s < seconds ? mono(xOf(s) + 8 * u, box.y + 18 * u, `${s} s`, 15 * u, PAPER, 0.55) : ""}`);
  }
  const top = box.y + 30 * u, strip = 34 * u, lane = 34 * u, height = box.h - 30 * u;
  const left = xOf(clip.from), right = xOf(clip.to);
  const rows = bands.map((band) => {
    const a = xOf(band.from), b = mix(a, xOf(band.to), band.draw);
    if (band.draw <= 0) return "";
    return `<rect x="${a}" y="${top + strip}" width="${Math.max(0, b - a)}" height="${height - strip}" fill="${MINT}" opacity="${0.14 + 0.1 * band.lit}"/>
      <rect x="${a}" y="${top + strip}" width="${Math.max(0, b - a)}" height="${lane}" fill="${MINT}" opacity="${0.55 + 0.45 * band.lit}"/>
      ${band.draw > 0.3 ? mono(a + 12 * u, top + strip + 25 * u, String(band.n), 21 * u, INK) : ""}`;
  }).join("");
  const needle = head === null ? "" : `<g opacity="${headOpacity}"><line x1="${xOf(head)}" y1="${box.y + 14 * u}" x2="${xOf(head)}" y2="${box.y + box.h + 8 * u}" stroke="${EMBER}" stroke-width="${3.5 * u}"/>
    <path d="M ${xOf(head) - 11 * u} ${box.y + 4 * u} H ${xOf(head) + 11 * u} V ${box.y + 14 * u} L ${xOf(head)} ${box.y + 26 * u} L ${xOf(head) - 11 * u} ${box.y + 14 * u} Z" fill="${EMBER}"/></g>`;
  return `${ruler.join("")}
    <rect x="${left}" y="${top}" width="${right - left}" height="${height}" fill="${clip.shape ? TEAL : VIOLET}" rx="${3 * u}"/>
    <rect x="${left}" y="${top}" width="${right - left}" height="${strip}" fill="${clip.shape ? TEAL_DARK : VIOLET_DARK}" rx="${3 * u}"/>
    ${sans(left + 16 * u, top + 25 * u, clip.name, 23 * u, PAPER, 600)}
    ${rows}${extra}${needle}`;
}

// ---------------------------------------------------------------- the readouts at the right

function readout(x, y, w, u, title, rows, note) {
  const items = rows.map(([label, value, on], i) => {
    const ry = y + 92 * u + i * 84 * u;
    return `<rect x="${x + 20 * u}" y="${ry - 34 * u}" width="${6 * u}" height="${48 * u}" rx="${3 * u}" fill="${on > 0.05 ? MINT : "#3A4541"}"/>
      ${sans(x + 46 * u, ry, label, 29 * u, PAPER, 600, 0.6 + 0.4 * on)}
      ${mono(x + w - 26 * u, ry, value, 28 * u, on > 0.05 ? MINT : PAPER, 0.6 + 0.4 * on, "end")}`;
  }).join("");
  const h = 92 * u + rows.length * 84 * u + 46 * u;
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${12 * u}" fill="${PANEL}" stroke="${PAPER}" stroke-opacity="0.16" stroke-width="${1.5 * u}"/>
    ${mono(x + 24 * u, y + 40 * u, title, 17 * u, BRASS, 0.9)}${items}
    ${sans(x + 24 * u, y + h - 24 * u, note, 25 * u, PAPER, 500, 0.85)}`;
}

const values = (at, on) => [
  ["Scale", `${Math.round(at.s * 100)}%`, on],
  ["Position X", `${Math.round(at.x * 1920)}`.replace("-", "−"), on],
  ["Rotation", `${at.r.toFixed(1).replace("-", "−")}°`.replace("−0.0", "0.0"), on],
];

// ---------------------------------------------------------------- the scenes

// "span": the band, then the playhead crossing it.
function spanScene(frame, T, props, u, at) {
  const [mSpan, mMoves, mEnd] = marksOf(props, [0.2, 0.5, 0.78]);
  const draw = ramp(frame, T, mSpan - 0.02, mSpan + 0.08);
  const lead = ramp(frame, T, mSpan + 0.1, mMoves, Easing.linear);
  const go = ramp(frame, T, mMoves, mEnd + 0.06, Easing.linear);
  const head = go > 0 ? mix(1, 2, go) : mix(0.2, 1, lead);
  const state = blend(WHOLE, PRINT, go);
  const ends = ramp(frame, T, mEnd - 0.04, mEnd + 0.04);
  const over = outline(WHOLE, at.frame, u, PAPER, true, go > 0 ? 0.5 * go : 0) + outline(PRINT, at.frame, u, BRASS, true, ends);
  const note = ends > 0.3 ? "The end you set" : go > 0.01 ? "Moving, over one second" : draw > 0.05 ? "One second of the clip" : "How the clip is";
  return `${canvas(at.frame, state, u, over)}
    ${readout(at.side.x, at.side.y, at.side.w, u, go > 0 ? "DURING ACTION 1" : "THE CLIP", values(state, go > 0 ? 1 : 0), note)}
    ${timeline(at.line, u, 6, { from: 0, to: 6, name: "Photo" }, [{ n: 1, from: 1, to: 2, draw, lit: 1 }], head)}`;
}

// "held": past the band the end stays, then a second band takes it on.
function heldScene(frame, T, props, u, at) {
  const [mOver, mStays, mAnother, mMoves] = marksOf(props, [0.1, 0.3, 0.55, 0.75]);
  const rest = ramp(frame, T, mOver, mAnother + 0.1, Easing.linear);
  const draw = ramp(frame, T, mAnother - 0.02, mAnother + 0.07);
  const go = ramp(frame, T, Math.max(mMoves - 0.04, mAnother + 0.1), 0.9, Easing.inOutSine);
  const line = ramp(frame, T, Math.max(mMoves - 0.04, mAnother + 0.1), 0.9, Easing.linear);
  const head = line > 0 ? mix(4, 5, line) : mix(2, 4, rest);
  const state = blend(PRINT, CLOSE, go);
  const xOf = (s) => at.line.x + at.line.w * s / 6;
  const stays = ramp(frame, T, mStays - 0.03, mStays + 0.05);
  const y = at.line.y + 30 * u + 34 * u + 17 * u;
  const reach = Math.min(head, 4);
  const hold = `<g opacity="${stays}"><line x1="${xOf(2) + 4 * u}" y1="${y}" x2="${Math.max(xOf(2) + 4 * u, xOf(reach) - 4 * u)}" y2="${y}" stroke="${MINT}" stroke-width="${4 * u}" stroke-dasharray="${10 * u} ${7 * u}"/>
    ${mono(xOf(2) + 14 * u, y + 46 * u, "STAYS AT THE END OF 1", 17 * u, PAPER, 0.9)}</g>`;
  const note = line > 0 ? "Action 2 moves it on" : "Still where action 1 left it";
  return `${canvas(at.frame, state, u)}
    ${readout(at.side.x, at.side.y, at.side.w, u, line > 0 ? "DURING ACTION 2" : "AFTER ACTION 1", values(state, line > 0 ? 1 : stays * 0.9), note)}
    ${timeline(at.line, u, 6, { from: 0, to: 6, name: "Photo" },
      [{ n: 1, from: 1, to: 2, draw: 1, lit: 0 }, { n: 2, from: 4, to: 5, draw, lit: 1 }], head, hold)}`;
}

// "presets": the wedges at the two ends of a shape clip, and the end trimmed.
function presetsScene(frame, T, props, u, at) {
  const [mTied, mIn, mOut, mTrim] = marksOf(props, [0.15, 0.35, 0.5, 0.7]);
  const f = at.frame;
  const tied = ramp(frame, T, mTied - 0.02, mTied + 0.08);
  const enter = ramp(frame, T, mIn - 0.02, mIn + 0.1, Easing.outCubic);
  const leave = ramp(frame, T, mOut, mOut + 0.1, Easing.inCubic);
  const back = ramp(frame, T, mTrim - 0.02, mTrim + 0.02);
  const trim = ramp(frame, T, mTrim + 0.02, mTrim + 0.2);
  const end = mix(5, 3.6, trim), xOf = (s) => at.line.x + at.line.w * s / 6;
  const away = 0.62 * f.w;
  const slide = back > 0 ? away * (1 - back) : leave > 0 ? away * leave : away * (1 - enter);
  const ax = f.x + f.w * 0.43 + slide, ay = f.y + f.h * 0.56, k = f.w / 1920;
  const arrow = `<g><line x1="${ax + 100 * k}" y1="${ay}" x2="${ax + 930 * k}" y2="${ay}" stroke="${BRASS}" stroke-width="${26 * k}"/>
    <polygon points="${ax},${ay} ${ax + 104 * k},${ay - 52 * k} ${ax + 104 * k},${ay + 52 * k}" fill="${BRASS}"/></g>`;
  const top = at.line.y + 30 * u + 34 * u, low = at.line.y + at.line.h, half = xOf(0.5) - xOf(0)  /* a preset's 0.5 s */;
  const wedge = (points, label, x, anchor, on) => `<g opacity="${tied}"><polygon points="${points}" fill="${BRASS}" opacity="${0.35 + 0.6 * on}"/>
    ${mono(x, top + 28 * u, label, 19 * u, on > 0.5 ? INK : PAPER, 1, anchor)}</g>`;
  const inLit = enter > 0 && leave <= 0 ? 1 : back, outLit = leave > 0 ? 1 : 0;
  const wedges = wedge(`${xOf(1)},${top} ${xOf(1) + half},${top} ${xOf(1)},${low}`, "IN", xOf(1) + 12 * u, "start", inLit)
    + wedge(`${xOf(end)},${top} ${xOf(end) - half},${top} ${xOf(end)},${low}`, "OUT", xOf(end) - 12 * u, "end", outLit)
    + (back > 0 ? `<rect x="${xOf(end)}" y="${at.line.y + 30 * u}" width="${xOf(5) - xOf(end)}" height="${at.line.h - 30 * u}" fill="none" stroke="${PAPER}" stroke-opacity="${0.45 * trim}" stroke-width="${1.5 * u}" stroke-dasharray="${8 * u} ${6 * u}"/>
      <rect x="${xOf(end) - 7 * u}" y="${at.line.y + 30 * u}" width="${7 * u}" height="${at.line.h - 30 * u}" fill="${EMBER}" opacity="${back}"/>` : "");
  const head = back > 0 ? null : leave > 0 ? mix(4.5, 5, leave) : mix(1, 1.5, enter);
  const note = back > 0.5 ? "Trimmed: Out moves with the end" : leave > 0 ? "Leaving" : enter > 0.02 ? "Arriving" : "Tied to the clip's ends";
  const rows = [["In", "Slide Left", inLit], ["Out", "Slide Right", outLit]];
  return `${canvas(f, PRINT, u, arrow)}
    ${readout(at.side.x, at.side.y, at.side.w, u, "MOTION PRESETS", rows, note)}
    ${timeline(at.line, u, 6, { from: 1, to: end, name: "Arrow", shape: true }, [], head, wedges)}`;
}

export function render(frame, props, ctx) {
  const u = ctx.height / 1080, T = ctx.durationInFrames;
  const x0 = props.x * u, y0 = props.y * u, width = props.width * u, height = width * 0.475;
  const v = width / 1600;  // the panel's own unit: its layout is drawn for 1600 wide
  const enter = props.fade_in ? interpolate(frame, [0, 12], [0, 1], { easing: Easing.outCubic, clamp: true }) : 1;
  const leave = props.fade_out ? interpolate(frame, [T - 10, T - 1], [1, 0], { clamp: true }) : 1;
  const pad = 52 * v;
  const at = {
    frame: { x: x0 + pad, y: y0 + 82 * v, w: 840 * v, h: 472.5 * v },
    side: { x: x0 + pad + 890 * v, y: y0 + 82 * v, w: 606 * v },
    line: { x: x0 + pad, y: y0 + 578 * v, w: width - pad * 2, h: 148 * v },
  };
  const scenes = { span: spanScene, held: heldScene, presets: presetsScene };
  return svg(ctx, `<g opacity="${enter * leave}" transform="translate(0 ${(1 - enter) * 24 * u})">
      <rect x="${x0}" y="${y0}" width="${width}" height="${height}" rx="${20 * v}" fill="${INK}" opacity="0.96"/>
      <rect x="${x0}" y="${y0}" width="${width}" height="${height}" rx="${20 * v}" fill="none" stroke="${PAPER}"
        stroke-opacity="0.16" stroke-width="${1.5 * v}"/>
      ${mono(x0 + pad, y0 + 52 * v, props.title, 25 * v, BRASS)}
      ${mono(x0 + width - pad, y0 + 52 * v, props.footer, 18 * v, PAPER, 0.6, "end")}
      ${(scenes[props.scene] || spanScene)(frame, T, props, v, at)}
    </g>`);
}
