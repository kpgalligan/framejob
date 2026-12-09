// The custom graphic of the Graphic modules video (road map "feature-videos", batch 1): a
// forecast card for a made-up hill road, mist drifting across the frame and rain falling as
// thick as its `rain` property says. No bundled template draws this. An AI agent wrote it in two
// drafts: the story's `setup` writes its first draft (`DRAFT` in stories/graphic_modules.py) and
// then this revision into the take's project over MCP (`write_graphic`), as `hill-forecast`, so
// Frame Job keeps the first draft and File ▸ Restore Graphic Version… can put it back. The
// revision added the card, its cloud, the units, the accent and the mist.
export const meta = { name: "Frame Job forecast", durationInFrames: 600 };

export const schema = {
  place:  { type: "string",  default: "Ridge Road", label: "Place" },
  temp:   { type: "number",  default: 11, min: -20, max: 40, step: 1, label: "Temperature" },
  units:  { type: "enum",    default: "°C", options: ["°C", "°F"], label: "Units" },
  rain:   { type: "number",  default: 0, min: 0, max: 100, step: 1, label: "Rain" },
  accent: { type: "color",   default: "#f2c14e", label: "Accent" },
  card:   { type: "boolean", default: true, label: "Card" },
};

const INK = "#0e1714", PAPER = "#fbf8f1";

// What the sky is doing, from the rain alone.
function condition(rain) {
  if (rain < 5) return "Mist";
  if (rain < 35) return "Drizzle";
  if (rain < 70) return "Rain";
  return "Heavy rain";
}

// Rain streaks: `rain` 0-100 is 0-260 of them, each with its own place, speed and length from
// `random`, falling with the wind from the left. Every streak's height is worked out from the
// time alone, so any frame draws on its own.
function rainStreaks(rain, t, W, H, u) {
  const count = Math.round(rain * 2.6);
  const wind = 0.2;
  let out = "";
  for (let i = 0; i < count; i++) {
    const len = (46 + 50 * random(`len${i}`)) * u;
    const speed = (1100 + 700 * random(`speed${i}`)) * u;
    const span = H + len;
    const y = ((random(`y${i}`) * span + t * speed) % span) - len;
    const x = random(`x${i}`) * W * 1.25 - W * 0.2 + y * wind;
    const alpha = 0.22 + 0.34 * random(`a${i}`);
    out += `<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${(x + len * wind).toFixed(1)}"
      y2="${(y + len).toFixed(1)}" stroke="#eef3f1" stroke-opacity="${alpha.toFixed(2)}"
      stroke-width="${(2.2 * u).toFixed(2)}" stroke-linecap="round"/>`;
  }
  return out;
}

// Three soft bands of mist drifting across the hills, each a radial gradient (no filter, so a
// frame stays cheap), moving with smooth noise.
function mist(t, W, H, u) {
  return [[0.36, 0.9, 1], [0.52, 1.2, 0.85], [0.68, 0.8, 0.7]].map(([fy, width, alpha], i) => {
    const drift = noise2D(`mist${i}`, t * 0.12, i) * W * 0.12 + t * 22 * u * (i % 2 ? -1 : 1);
    const cx = W * (0.25 + 0.3 * i) + drift;
    return `<ellipse cx="${cx.toFixed(1)}" cy="${(H * fy).toFixed(1)}" rx="${(W * width * 0.5).toFixed(1)}"
      ry="${(150 * u).toFixed(1)}" fill="url(#fc-mist)" opacity="${alpha}"/>`;
  }).join("");
}

// A cloud of four circles, with drops under it once it rains, at (x, y), `s` across.
function cloud(x, y, s, rain, frame, accent) {
  const k = s / 100;
  const drops = rain < 5 ? "" : [0, 1, 2].map((i) => {
    const fall = ((frame * 2.2 + i * 13) % 34) * k;
    return `<line x1="${x + (28 + 22 * i) * k}" y1="${y + 62 * k + fall}" x2="${x + (24 + 22 * i) * k}"
      y2="${y + 74 * k + fall}" stroke="${accent}" stroke-width="${5 * k}" stroke-linecap="round"
      opacity="${1 - fall / (34 * k)}"/>`;
  }).join("");
  return `<g fill="${PAPER}">
      <circle cx="${x + 30 * k}" cy="${y + 40 * k}" r="${20 * k}"/>
      <circle cx="${x + 54 * k}" cy="${y + 28 * k}" r="${26 * k}"/>
      <circle cx="${x + 78 * k}" cy="${y + 42 * k}" r="${18 * k}"/>
      <rect x="${x + 12 * k}" y="${y + 40 * k}" width="${82 * k}" height="${20 * k}" rx="${10 * k}"/>
    </g>${drops}`;
}

export function render(frame, props, ctx) {
  const W = ctx.width, H = ctx.height, u = Math.min(W, H) / 1080, t = ctx.time;
  const T = ctx.durationInFrames;
  const enter = interpolate(frame, [0, 14], [0, 1], { easing: Easing.outCubic, clamp: true });
  const leave = interpolate(frame, [T - 12, T - 1], [1, 0], { clamp: true });

  const degrees = props.units === "°F" ? Math.round(props.temp * 9 / 5 + 32) : Math.round(props.temp);
  const x = 96 * u, y = 84 * u + (1 - enter) * -40 * u, w = 560 * u, h = 236 * u;
  const tempText = `${degrees}°`;
  const tempFont = { family: "Source Sans 3", size: 128 * u, weight: 800 };
  const tempWidth = measureText(tempText, tempFont).width;

  const card = props.card
    ? `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${18 * u}" fill="${INK}" opacity="0.66"/>
       <rect x="${x}" y="${y}" width="${10 * u}" height="${h}" rx="${4 * u}" fill="${props.accent}"/>`
    : "";

  return svg(ctx, `
    <defs>
      <radialGradient id="fc-mist">
        <stop offset="0" stop-color="#ffffff" stop-opacity="0.3"/>
        <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
      </radialGradient>
    </defs>
    <g opacity="${leave}">
      ${mist(t, W, H, u)}
      ${rainStreaks(props.rain, t, W, H, u)}
    </g>
    <g opacity="${enter * leave}">
      ${card}
      <text x="${x + 44 * u}" y="${y + 58 * u}" font-family="'IBM Plex Mono'" font-weight="500"
        font-size="${26 * u}" letter-spacing="${5 * u}" fill="${PAPER}" opacity="0.85">${escapeXml(props.place.toUpperCase())}</text>
      ${cloud(x + 36 * u, y + 92 * u, 118 * u, props.rain, frame, props.accent)}
      <text x="${x + 184 * u}" y="${y + 196 * u}" font-family="'Source Sans 3'" font-weight="800"
        font-size="${tempFont.size}" fill="${PAPER}">${escapeXml(tempText)}</text>
      <text x="${x + 184 * u + tempWidth + 8 * u}" y="${y + 120 * u}" font-family="'Source Sans 3'" font-weight="600"
        font-size="${44 * u}" fill="${props.accent}">${escapeXml(props.units.replace("°", ""))}</text>
      <text x="${x + 184 * u + tempWidth + 8 * u}" y="${y + 188 * u}" font-family="'Source Sans 3'" font-weight="600"
        font-size="${38 * u}" fill="${PAPER}" opacity="0.9">${escapeXml(condition(props.rain))}</text>
    </g>`);
}
