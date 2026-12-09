// An explainer card (road map "feature-videos" FV0, spec §11 FV-31): a title, up to six rows of
// a label and its detail, and a footer, each row lit as the narration reaches it. `rows` is
// `label|detail` pairs joined by `;`; `marks` is one fraction 0-1 of the clip per row, joined by
// `,` (the builder writes it from a beat's `mark_words`): a row is dim until its mark. `x`, `y`
// place the card's top-left corner and `width` its width, in 1080-line units.
export const meta = { name: "Frame Job card", durationInFrames: 180 };

export const schema = {
  title:  { type: "string", default: "A FIRST EDIT" },
  rows:   { type: "string", default: "Split|Clip ▸ Split cuts at the playhead;Trim|Drag a clip's edge;Listen|Play the cut" },
  footer: { type: "string", default: "CLIP  ▸  SPLIT  ·  ⌘T" },
  marks:  { type: "string", default: "0.1,0.4,0.7" },
  x:      { type: "number", default: 360 },
  y:      { type: "number", default: 220 },
  width:  { type: "number", default: 1200, min: 400, max: 1800 },
};

const INK = "#101915", PAPER = "#FBF8F1", TEAL = "#1F8564", BRASS = "#F2C14E", EMBER = "#F4653F";

export function render(frame, props, ctx) {
  const u = ctx.height / 1080;
  const rows = props.rows.split(";").map((row) => row.split("|")).filter((r) => r[0]).slice(0, 6);
  const marks = props.marks.split(",").map(Number);
  const x0 = props.x * u, y0 = props.y * u, width = props.width * u;
  const pad = 48 * u, rowHeight = 104 * u;
  const height = pad * 2 + 70 * u + rows.length * rowHeight + 60 * u;
  const enter = interpolate(frame, [0, 12], [0, 1], { easing: Easing.outCubic, clamp: true });
  const leave = interpolate(frame, [ctx.durationInFrames - 10, ctx.durationInFrames - 1], [1, 0],
    { clamp: true });
  const labelFont = { family: "Source Sans 3", size: 46 * u, weight: 700 };
  const detailFont = { family: "Source Sans 3", size: 36 * u, weight: 400 };
  // The detail column clears the widest label (spec §11 FV-38), never nearer than 300.
  const widest = Math.max(0, ...rows.map(([label]) => measureText(label, labelFont).width));
  const column = Math.max(300 * u, 34 * u + widest + 32 * u);
  const items = rows.map(([label, detail], i) => {
    const at = Number.isFinite(marks[i]) ? marks[i] : (i + 1) / (rows.length + 1);
    const lit = interpolate(ctx.progress, [at, at + 0.04], [0, 1], { clamp: true });
    const y = y0 + pad + 70 * u + i * rowHeight;
    const detailLines = wrapText(detail || "", width - pad * 2 - column, detailFont).slice(0, 2);
    return `<g opacity="${0.28 + 0.72 * lit}">
      <rect x="${x0 + pad}" y="${y + 18 * u}" width="${10 * u}" height="${56 * u}" rx="${3 * u}"
            fill="${lit > 0.5 ? EMBER : TEAL}"/>
      <text x="${x0 + pad + 34 * u}" y="${y + 62 * u}" font-family="'Source Sans 3'" font-weight="700"
            font-size="${labelFont.size}" fill="${PAPER}">${escapeXml(label)}</text>
      ${textLines(detailLines, { x: x0 + pad + column, y: y + 58 * u, lineHeight: 42 * u,
                                 anchor: "start", fill: "#d9d5cb", font: detailFont })}
    </g>`;
  });
  return svg(ctx, `
    <g opacity="${enter * leave}" transform="translate(0 ${(1 - enter) * 24 * u})">
      <rect x="${x0}" y="${y0}" width="${width}" height="${height}" rx="${20 * u}" fill="${INK}" opacity="0.94"/>
      <rect x="${x0}" y="${y0}" width="${width}" height="${height}" rx="${20 * u}" fill="none"
            stroke="${PAPER}" stroke-opacity="0.16" stroke-width="${1.5 * u}"/>
      <text x="${x0 + pad}" y="${y0 + pad + 30 * u}" font-family="'IBM Plex Mono'" font-weight="500"
            font-size="${26 * u}" letter-spacing="${5 * u}" fill="${BRASS}">${escapeXml(props.title)}</text>
      ${items.join("")}
      <text x="${x0 + pad}" y="${y0 + height - pad + 10 * u}" xml:space="preserve" font-family="'IBM Plex Mono'" font-weight="500"
            font-size="${22 * u}" letter-spacing="${3 * u}" fill="${PAPER}" opacity="0.6">${escapeXml(props.footer)}</text>
    </g>`);
}
