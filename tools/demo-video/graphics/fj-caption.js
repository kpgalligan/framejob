// The caption bar of a Frame Job feature video (road map "feature-videos" FV0, spec §11 FV-31):
// one sentence of the narration on a dark bar, one clip per sentence on the cut's Captions
// track. `x`, `y` place the bar's center in 1080-line units from the frame's center (the bar
// sits near the foot at 0, 410), and `width` is the wrap width. No fade: the clips touch, so a
// fade would blink the bar at every change.
export const meta = { name: "Frame Job caption", durationInFrames: 90 };

export const schema = {
  text:  { type: "string", default: "Choose Clip, Split, and the clip is cut at the playhead." },
  x:     { type: "number", default: 0 },
  y:     { type: "number", default: 410 },
  width: { type: "number", default: 1536, min: 200, max: 1900 },
};

const INK = "#101915", PAPER = "#FBF8F1";

export function render(frame, props, ctx) {
  const u = ctx.height / 1080;
  const font = { family: "Source Sans 3", size: 44 * u, weight: 600 };
  const padX = 28 * u, padY = 16 * u, lineHeight = 56 * u;
  const lines = wrapText(props.text, props.width * u - padX * 2, font);
  const widest = Math.max(...lines.map((line) => measureText(line, font).width), 1);
  const width = widest + padX * 2;
  const height = lines.length * lineHeight + padY * 2;
  const cx = ctx.width / 2 + props.x * u;
  const cy = ctx.height / 2 + props.y * u;
  const top = cy - height / 2;
  return svg(ctx, `
    <rect x="${cx - width / 2}" y="${top}" width="${width}" height="${height}" rx="${12 * u}"
          fill="${INK}" opacity="0.86"/>
    ${textLines(lines, { x: cx, y: top + padY + lineHeight * 0.74, lineHeight, anchor: "middle",
                         fill: PAPER, font })}`);
}
