// The custom graphic of the Motion graphics video's closing beat (road map "feature-videos" FV2): a
// hike's elevation profile drawn on over a picture, a marker climbing it, the height counting up
// and each camp named as the marker passes. No bundled template draws this. An AI agent wrote it,
// and the story's `setup` puts it in the take's project over MCP (`write_graphic`), as "Trail map".
// It is transparent but for the profile across the foot and the readout at the right.
export const meta = { name: "Frame Job trail map", durationInFrames: 150 };

export const schema = {
  title:   { type: "string", default: "THREE DAYS UP" },
  heights: { type: "string", default: "620, 900, 840, 1260, 1180, 1520, 1850", animate: false },
  camps:   { type: "string", default: "Village, Forest camp, High camp, Lookout", animate: false },
  accent:  { type: "color",  default: "#ff5a36" },
};

export function render(frame, props, ctx) {
  const u = Math.min(ctx.width, ctx.height) / 1080, W = ctx.width, H = ctx.height;
  const heights = props.heights.split(",").map(Number).filter((n) => Number.isFinite(n));
  const camps = props.camps.split(",").map((s) => s.trim()).filter(Boolean);
  if (heights.length < 2) return svg(ctx, "");
  const T = ctx.durationInFrames;
  const enter = interpolate(frame, [0, 10], [0, 1], { easing: Easing.outCubic, clamp: true });
  const leave = interpolate(frame, [T - 14, T - 1], [1, 0], { clamp: true });
  const walk = interpolate(frame, [8, T * 0.62], [0, 1], { easing: Easing.inOutCubic, clamp: true });

  // The profile: a smooth line through the heights, from the left edge of the title-safe area.
  const x0 = W * 0.06, x1 = W * 0.94, base = H * 0.93, top = H * 0.56;
  const low = Math.min(...heights), high = Math.max(...heights);
  const pts = heights.map((h, i) => [x0 + (x1 - x0) * i / (heights.length - 1),
    base - 70 * u - (base - 70 * u - top) * (h - low) / Math.max(1, high - low)]);
  let d = `M ${pts[0][0]} ${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) {
    const mx = (pts[i - 1][0] + pts[i][0]) / 2;
    d += ` C ${mx} ${pts[i - 1][1]} ${mx} ${pts[i][1]} ${pts[i][0]} ${pts[i][1]}`;
  }
  const tip = getPointAtLength(d, getLength(d) * walk);
  const dash = evolvePath(walk, d);

  const share = (base - 70 * u - tip.y) / (base - 70 * u - top);
  const height = Math.round(low + (high - low) * share);
  const posts = camps.map((name, i) => {
    const at = camps.length < 2 ? 1 : i / (camps.length - 1);
    const p = pts[Math.round(at * (pts.length - 1))], x = p[0];
    const on = interpolate(tip.x, [x - 30 * u, x + 4 * u], [0, 1], { clamp: true });
    const anchor = i === 0 ? "start" : i === camps.length - 1 ? "end" : "middle";
    return `<g opacity="${on}">
      <line x1="${x}" y1="${p[1]}" x2="${x}" y2="${base - 44 * u}" stroke="#ffffff" stroke-opacity="0.5"
        stroke-width="${2 * u}" stroke-dasharray="${6 * u} ${6 * u}"/>
      <circle cx="${p[0]}" cy="${p[1]}" r="${9 * u}" fill="#101014" stroke="#ffffff" stroke-width="${4 * u}"/>
      <text x="${x}" y="${base - 12 * u}" text-anchor="${anchor}" font-family="Montserrat" font-weight="800"
        font-size="${27 * u}" fill="#ffffff">${escapeXml(name)}</text></g>`;
  }).join("");

  return svg(ctx, `
    <defs>
      <linearGradient id="shade" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#101014" stop-opacity="0"/><stop offset="0.55" stop-color="#101014" stop-opacity="0.62"/>
        <stop offset="1" stop-color="#101014" stop-opacity="0.86"/></linearGradient>
      <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="${props.accent}" stop-opacity="0.55"/><stop offset="1" stop-color="${props.accent}" stop-opacity="0.04"/></linearGradient>
      <clipPath id="walked"><rect x="0" y="0" width="${tip.x}" height="${H}"/></clipPath>
    </defs>
    <g opacity="${enter * leave}">
      <rect x="0" y="${H * 0.42}" width="${W}" height="${H * 0.58}" fill="url(#shade)"/>
      <g clip-path="url(#walked)">
        <path d="${d} L ${x1} ${base - 44 * u} L ${x0} ${base - 44 * u} Z" fill="url(#fill)"/></g>
      <path d="${d}" fill="none" stroke="#ffffff" stroke-opacity="0.28" stroke-width="${4 * u}"/>
      <path d="${d}" fill="none" stroke="${props.accent}" stroke-width="${9 * u}" stroke-linecap="round"
        stroke-dasharray="${dash.strokeDasharray}" stroke-dashoffset="${dash.strokeDashoffset}"/>
      ${posts}
      <circle cx="${tip.x}" cy="${tip.y}" r="${24 * u}" fill="${props.accent}" opacity="0.35"/>
      <circle cx="${tip.x}" cy="${tip.y}" r="${13 * u}" fill="#ffffff"/>
      <text x="${W * 0.94}" y="${H * 0.2}" text-anchor="end" font-family="'IBM Plex Mono'" font-weight="500"
        font-size="${30 * u}" letter-spacing="${5 * u}" fill="#101014">${escapeXml(props.title)}</text>
      <text x="${W * 0.94}" y="${H * 0.31}" text-anchor="end" font-family="Montserrat" font-weight="900"
        font-size="${118 * u}" fill="#101014">${formatNumber(height)} m</text>
    </g>`);
}
