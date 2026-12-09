// The plate behind a file a take wrote (road map "feature-videos" FV3a, spec §11 FV-37): an ink
// scrim over the canvas, and a plate in the chip's look whose header holds a small label
// ("SAVED") over one line of text (the file's name), then an ink window the file is placed over
// on the track in front. `x`, `y`, `width`, `height` are that window in 1080-line units
// (`cues.show_layout`). Static: the clip's own fades bring it in and out.
export const meta = { name: "Frame Job result", durationInFrames: 90 };

export const schema = {
  label:  { type: "string", default: "SAVED" },
  text:   { type: "string", default: "jellyfish.png" },
  x:      { type: "number", default: 348.44 },
  y:      { type: "number", default: 172 },
  width:  { type: "number", default: 1223.11 },
  height: { type: "number", default: 688 },
  scrim:  { type: "number", default: 0.55, min: 0, max: 1 },
};

const INK = "#101915", PAPER = "#FBF8F1", BUTTER = "#F2C14E";

export function render(frame, props, ctx) {
  const u = ctx.height / 1080;
  const labelFont = { family: "IBM Plex Mono", size: 19 * u, weight: 500, letterSpacing: 3 * u };
  const textFont = { family: "Source Sans 3", size: 34 * u, weight: 600, xmlSpace: "preserve" };
  const header = 112 * u, pad = 20 * u, inset = 30 * u;
  const wx = props.x * u, wy = props.y * u, ww = props.width * u, wh = props.height * u;
  const labelWidth = measureText(props.label, labelFont).width;
  const textWidth = measureText(props.text, textFont).width;
  const width = Math.max(ww + pad * 2, textWidth + inset * 2, labelWidth + inset * 2);
  const height = header + wh + pad;
  const x0 = wx + ww / 2 - width / 2, y0 = wy - header;
  const scrim = Math.min(Math.max(props.scrim, 0), 1);
  return svg(ctx, `
    <rect x="0" y="0" width="${ctx.width}" height="${ctx.height}" fill="${INK}" opacity="${scrim}"/>
    <rect x="${x0}" y="${y0}" width="${width}" height="${height}" rx="${16 * u}" fill="${INK}" opacity="0.94"/>
    <rect x="${x0}" y="${y0}" width="${width}" height="${height}" rx="${16 * u}" fill="none"
          stroke="${PAPER}" stroke-opacity="0.16" stroke-width="${1.5 * u}"/>
    <text x="${x0 + inset}" y="${y0 + 38 * u}" font-family="'IBM Plex Mono'" font-weight="500"
          font-size="${labelFont.size}" letter-spacing="${3 * u}" fill="${BUTTER}">${escapeXml(props.label)}</text>
    <text x="${x0 + inset}" y="${y0 + 86 * u}" xml:space="preserve" font-family="'Source Sans 3'"
          font-weight="600" font-size="${textFont.size}" fill="${PAPER}">${escapeXml(props.text)}</text>
    <rect x="${wx}" y="${wy}" width="${ww}" height="${wh}" fill="${INK}"/>
    <rect x="${wx}" y="${wy}" width="${ww}" height="${wh}" fill="none"
          stroke="${PAPER}" stroke-opacity="0.16" stroke-width="${1.5 * u}"/>`);
}
