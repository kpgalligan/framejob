// A drawn timeline for an explainer (road map "feature-videos" FV0, spec §11 FV-31): named tracks
// of labeled clips over a ruler, each clip lit as the narration reaches it, and a playhead that
// moves across the clip's length. `tracks` is `name:start-end label,start-end label` joined by
// `;` (seconds on the drawn ruler, `seconds` long); `playhead` is `from>to` in those seconds;
// `marks` is one fraction 0-1 per clip in reading order, joined by `,`. `x`, `y` place the
// drawing's top-left corner and `width` its width, in 1080-line units.
export const meta = { name: "Frame Job timeline", durationInFrames: 180 };

export const schema = {
  title:    { type: "string", default: "THE TIMELINE" },
  tracks:   { type: "string", default: "Video:0-4 Bars,4-8 Bars;Sound:0-8 Tone" },
  seconds:  { type: "number", default: 8, min: 1, max: 600 },
  playhead: { type: "string", default: "0>8" },
  marks:    { type: "string", default: "0.2,0.5,0.8" },
  x:        { type: "number", default: 260 },
  y:        { type: "number", default: 300 },
  width:    { type: "number", default: 1400, min: 400, max: 1800 },
};

const INK = "#101915", PAPER = "#FBF8F1", TEAL = "#1F8564", BRASS = "#F2C14E", EMBER = "#F4653F";

function parseTracks(text) {
  return text.split(";").filter(Boolean).map((track) => {
    const colon = track.indexOf(":");
    const name = colon < 0 ? track : track.slice(0, colon);
    const clips = (colon < 0 ? "" : track.slice(colon + 1)).split(",").filter(Boolean).map((clip) => {
      const space = clip.indexOf(" ");
      const range = (space < 0 ? clip : clip.slice(0, space)).split("-").map(Number);
      return { start: range[0] || 0, end: range[1] || 0, label: space < 0 ? "" : clip.slice(space + 1) };
    });
    return { name: name.trim(), clips };
  });
}

export function render(frame, props, ctx) {
  const u = ctx.height / 1080;
  const tracks = parseTracks(props.tracks);
  const marks = props.marks.split(",").map(Number);
  const [from, to] = props.playhead.split(">").map(Number);
  const x0 = props.x * u, y0 = props.y * u, width = props.width * u;
  const header = 200 * u, rowHeight = 96 * u, rulerHeight = 48 * u, pad = 36 * u;
  const lane = width - header - pad * 2;
  const xOf = (s) => x0 + pad + header + lane * Math.min(1, Math.max(0, s / props.seconds));
  const height = pad * 2 + 60 * u + rulerHeight + tracks.length * rowHeight;
  const enter = interpolate(frame, [0, 12], [0, 1], { easing: Easing.outCubic, clamp: true });
  const leave = interpolate(frame, [ctx.durationInFrames - 10, ctx.durationInFrames - 1], [1, 0],
    { clamp: true });
  const top = y0 + pad + 60 * u;
  const ticks = [];
  const step = props.seconds > 30 ? 10 : props.seconds > 10 ? 5 : 1;
  for (let s = 0; s <= props.seconds + 1e-9; s += step) {
    ticks.push(`<line x1="${xOf(s)}" y1="${top + rulerHeight - 14 * u}" x2="${xOf(s)}" y2="${top + rulerHeight}"
      stroke="${PAPER}" stroke-opacity="0.4" stroke-width="${2 * u}"/>
      <text x="${xOf(s) + 6 * u}" y="${top + rulerHeight - 18 * u}" font-family="'IBM Plex Mono'" font-weight="400"
      font-size="${18 * u}" fill="${PAPER}" opacity="0.55">${s}s</text>`);
  }
  let index = 0;
  const rows = tracks.map((track, row) => {
    const y = top + rulerHeight + row * rowHeight;
    const clips = track.clips.map((clip) => {
      const at = Number.isFinite(marks[index]) ? marks[index] : 0;
      index += 1;
      const lit = interpolate(ctx.progress, [at, at + 0.04], [0, 1], { clamp: true });
      const left = xOf(clip.start), right = xOf(clip.end);
      return `<g opacity="${0.3 + 0.7 * lit}">
        <rect x="${left + 2 * u}" y="${y + 12 * u}" width="${Math.max(4 * u, right - left - 4 * u)}"
              height="${rowHeight - 24 * u}" rx="${4 * u}" fill="${row === 0 ? TEAL : BRASS}"
              opacity="${row === 0 ? 0.9 : 0.75}"/>
        <text x="${left + 16 * u}" y="${y + rowHeight / 2 + 10 * u}" font-family="'Source Sans 3'" font-weight="600"
              font-size="${28 * u}" fill="${row === 0 ? PAPER : INK}">${escapeXml(clip.label)}</text>
      </g>`;
    });
    return `<text x="${x0 + pad}" y="${y + rowHeight / 2 + 10 * u}" font-family="'Source Sans 3'" font-weight="600"
      font-size="${28 * u}" fill="${PAPER}" opacity="0.8">${escapeXml(track.name)}</text>${clips.join("")}`;
  });
  const head = xOf(interpolate(ctx.progress, [0, 1], [from || 0, Number.isFinite(to) ? to : 0]));
  return svg(ctx, `
    <g opacity="${enter * leave}">
      <rect x="${x0}" y="${y0}" width="${width}" height="${height}" rx="${20 * u}" fill="${INK}" opacity="0.94"/>
      <text x="${x0 + pad}" y="${y0 + pad + 26 * u}" font-family="'IBM Plex Mono'" font-weight="500"
            font-size="${26 * u}" letter-spacing="${5 * u}" fill="${BRASS}">${escapeXml(props.title)}</text>
      ${ticks.join("")}
      ${rows.join("")}
      <line x1="${head}" y1="${top}" x2="${head}" y2="${top + rulerHeight + tracks.length * rowHeight}"
            stroke="${EMBER}" stroke-width="${4 * u}"/>
      <path d="M ${head - 12 * u} ${top} H ${head + 12 * u} L ${head} ${top + 18 * u} Z" fill="${EMBER}"/>
    </g>`);
}
