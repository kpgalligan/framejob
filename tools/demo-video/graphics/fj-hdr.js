// HDR footage's explainer (road map "feature-videos", batch 2): the Waveform's scale in an HDR
// (HLG) project, drawn as the Scopes panel labels it (the site's "Scopes in an HDR project"):
// five lines at 0, 25, 50, 75 and 100 % of the HLG signal, labelled 0, 10, 51, 203 and 1000
// cd/m², the 75 % line dashed (HDR reference white). A drawn trace fills in left to right: rock
// and leaves under the dashed line, a band of bright sky and pale rock rising above it to about
// 95 %, as the leopard shot's own waveform does (its first frame: a quarter of its pixels above
// 75 %, notes.md). Three callouts light as the narration reaches their marks: reference white
// and its dashed line; the highlights above it, which turn brass; and a plate saying this video
// is recorded in SDR, so the brightness above the line cannot show in it, and the scopes
// measure it instead.
// `marks` are three clip fractions the builder writes from the narration (`mark_words`). `x`,
// `y` place the panel's top-left corner and `width` its width, in 1080-line units; its height
// is 0.5 of its width.
export const meta = { name: "Frame Job HDR scale", durationInFrames: 300 };

export const schema = {
  title:  { type: "string", default: "THE WAVEFORM IN AN HDR PROJECT" },
  footer: { type: "string", default: "VIEW  ▸  SCOPES  ·  ⌃⌘W" },
  marks:  { type: "string", default: "" },
  top:    { type: "number", default: 0.95, min: 0.76, max: 1 },
  x:      { type: "number", default: 200 },
  y:      { type: "number", default: 110 },
  width:  { type: "number", default: 1520, min: 1000, max: 1800 },
};

const INK = "#101915", PAPER = "#FBF8F1", BRASS = "#F2C14E", EMBER = "#F4653F";
const SCOPE = "#0B0F0E", TRACE = "#9FE3B8";
const LINES = [[0, "0"], [0.25, "10"], [0.5, "51"], [0.75, "203"], [1, "1000"]];

function marksOf(props, fallback) {
  const parsed = String(props.marks || "").split(",").map(Number).filter((n) => Number.isFinite(n));
  return parsed.length === fallback.length ? parsed : fallback;
}

function mono(x, y, text, size, fill, opacity = 1, anchor = "start") {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="'IBM Plex Mono'" font-weight="500"
    font-size="${size}" letter-spacing="${size * 0.12}" fill="${fill}" opacity="${opacity}">${escapeXml(text)}</text>`;
}

// 0 before `at`, 1 once `span` later, eased; held to end by 94 % of the clip.
function ramp(frame, T, at, span) {
  const end = Math.min(at + span, 0.94), start = Math.min(at, end - 0.04);
  return interpolate(frame, [start * T, end * T], [0, 1], { easing: Easing.inOutCubic, clamp: true });
}

// A seeded generator, so every frame draws the same trace.
function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}

// The trace as [column 0-1, signal 0-1] dots, like the leopard frame's own: rock and leaves
// from 0.1 to 0.72 in every column, and in most columns a band of bright sky and pale rock from
// 0.66 up to `top`, thicker toward the middle.
function traceDots(top) {
  const r = rng(7), dots = [];
  const columns = 160;
  for (let i = 0; i < columns; i++) {
    const c = i / (columns - 1);
    for (let k = 0; k < 11; k++) dots.push([c, 0.1 + 0.62 * Math.pow(r(), 1.15)]);
    const bright = 0.45 + 0.55 * Math.exp(-Math.pow((c - 0.5) / 0.32, 2));
    const n = Math.round(7 * bright * (0.6 + 0.8 * r()));
    for (let k = 0; k < n; k++) dots.push([c, 0.66 + (top - 0.66) * Math.pow(r(), 0.8) * (0.7 + 0.3 * bright)]);
  }
  return dots;
}

export function render(frame, props, ctx) {
  const u = ctx.height / 1080, T = ctx.durationInFrames;
  const [m1, m2, m3] = marksOf(props, [0.25, 0.5, 0.75]);
  const x0 = props.x * u, y0 = props.y * u, w = props.width * u, h = 0.5 * w;
  const pad = 44 * u;
  const enter = interpolate(frame, [0, 12], [0, 1], { easing: Easing.outCubic, clamp: true });
  const leave = interpolate(frame, [T - 10, T - 1], [1, 0], { clamp: true });
  // The scope: its labels' column, then the plot.
  const sx = x0 + pad + 130 * u, sy = y0 + 140 * u, sw = 0.5 * w, sh = h - 140 * u - 92 * u;
  const yOf = (v) => sy + sh * (1 - v);
  const sweep = ramp(frame, T, 0.02, 0.16);
  const lit1 = ramp(frame, T, m1, 0.05), lit2 = ramp(frame, T, m2, 0.05), lit3 = ramp(frame, T, m3, 0.05);
  const top = Math.max(0.76, Math.min(1, props.top));
  const lines = LINES.map(([v, label]) => {
    const y = yOf(v), white = v === 0.75;
    const stroke = white ? (lit1 > 0.5 ? BRASS : PAPER) : PAPER;
    const opacity = white ? 0.35 + 0.65 * lit1 : 0.22;
    return `<line x1="${sx}" y1="${y}" x2="${sx + sw}" y2="${y}" stroke="${stroke}" stroke-opacity="${opacity}"
              stroke-width="${(white ? 2.5 : 1.2) * u}" ${white ? `stroke-dasharray="${10 * u} ${7 * u}"` : ""}/>
            ${mono(sx - 18 * u, y + 9 * u, label, 26 * u, white && lit1 > 0.5 ? BRASS : PAPER, white ? 0.6 + 0.4 * lit1 : 0.6, "end")}`;
  }).join("");
  const dots = traceDots(top).filter(([c]) => c <= sweep).map(([c, v]) => {
    const high = v > 0.75;
    const fill = high && lit2 > 0 ? BRASS : TRACE;
    const opacity = high ? 0.55 + 0.4 * lit2 : 0.42;
    return `<circle cx="${(sx + 6 * u + c * (sw - 12 * u)).toFixed(1)}" cy="${yOf(v).toFixed(1)}" r="${2.0 * u}" fill="${fill}" fill-opacity="${opacity.toFixed(2)}"/>`;
  }).join("");
  // The callouts, right of the plot.
  const cx = sx + sw + 56 * u, cw = x0 + w - pad - cx;
  const head = { family: "Source Sans 3", size: 40 * u, weight: 700 };
  const body = { family: "Source Sans 3", size: 31 * u, weight: 400 };
  const callout = (y, lit, color, title, text) => {
    const lines = wrapText(text, cw, body).slice(0, 3);
    return `<g opacity="${0.18 + 0.82 * lit}">
      <rect x="${cx}" y="${y - 34 * u}" width="${9 * u}" height="${46 * u}" rx="${3 * u}" fill="${color}"/>
      <text x="${cx + 28 * u}" y="${y}" font-family="'Source Sans 3'" font-weight="700" font-size="${head.size}" fill="${PAPER}">${escapeXml(title)}</text>
      ${textLines(lines, { x: cx + 28 * u, y: y + 44 * u, lineHeight: 38 * u, anchor: "start", fill: "#d9d5cb", font: body })}
    </g>`;
  };
  const c1 = callout(yOf(0.75) + 12 * u - 120 * u, lit1, BRASS, "Reference white",
    "203 cd/m², the dashed line at 75 %. Titles and SDR clips sit on it.");
  const c2 = callout(yOf(0.75) + 12 * u + 30 * u, lit2, BRASS, "HDR highlights",
    "Rise above it, toward the top line, 1,000 cd/m².");
  const c3 = callout(yOf(0.75) + 12 * u + 180 * u, lit3, EMBER, "This video is SDR",
    "It can't show that brightness. The scopes measure it.");
  return svg(ctx, `
    <g opacity="${enter * leave}" transform="translate(0 ${(1 - enter) * 24 * u})">
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="${INK}" opacity="0.95"/>
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="none"
            stroke="${PAPER}" stroke-opacity="0.16" stroke-width="${1.5 * u}"/>
      ${mono(x0 + pad, y0 + pad + 26 * u, props.title, 26 * u, BRASS)}
      ${mono(sx - 18 * u, sy - 24 * u, "cd/m²", 22 * u, PAPER, 0.5, "end")}
      <rect x="${sx}" y="${sy}" width="${sw}" height="${sh}" fill="${SCOPE}"/>
      ${lines}
      ${dots}
      ${c1}${c2}${c3}
      <text x="${x0 + pad}" y="${y0 + h - pad + 6 * u}" xml:space="preserve" font-family="'IBM Plex Mono'" font-weight="500"
            font-size="${22 * u}" letter-spacing="${3 * u}" fill="${PAPER}" opacity="0.6">${escapeXml(props.footer)}</text>
    </g>`);
}
