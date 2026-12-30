// The graphics standard library's text helpers — road map 10 §5c. Evaluated as
// a SCRIPT after `stdlib.js` and before `noise.js`, so every declaration is a
// global; the host functions `stdlib.js` names are installed before it runs.

// The host measures and memoises (its key has letter-spacing and xmlSpace
// in it); a family the set lacks throws the host's sentence naming the
// families, and an xmlSpace other than "default" / "preserve" its own (G-22).
function measureText(text, font) {
  const { family = "Montserrat", size = 16, weight = 400, style = "normal", letterSpacing = 0,
    xmlSpace = "default" } = font || {};
  const m = JSON.parse(__measureText(String(text), String(family), Number(size), Number(weight),
    String(style), Number(letterSpacing), String(xmlSpace)));
  if (m.error) throw new Error(m.error);
  return m;
}

function wrapText(text, maxWidth, font) {
  const lines = [];
  let line = "";
  const fits = (s) => measureText(s, font).width <= maxWidth;
  for (const word of String(text).split(/\s+/).filter((w) => w.length)) {
    const candidate = line ? line + " " + word : word;
    if (fits(candidate)) {
      line = candidate;
      continue;
    }
    if (line) lines.push(line);
    line = "";
    if (fits(word)) {
      line = word;
      continue;
    }
    let piece = "";
    for (const ch of word) {
      if (piece && !fits(piece + ch)) {
        lines.push(piece);
        piece = "";
      }
      piece += ch;
    }
    line = piece;
  }
  if (line) lines.push(line);
  return lines;
}

// A width is not in proportion to the size: letterSpacing is so many pixels
// at every size, and a face with an optical-size axis narrows as it grows. So
// the size answered is measured (#731): `lo` fits and `hi` does not, each end
// taken so until it is measured, and the next guess is where the line through
// the last two widths meets maxWidth, or halfway after eight guesses.
function fitText(text, maxWidth, font, options) {
  const o = options || {};
  const min = o.min === undefined ? 8 : Number(o.min);
  const max = o.max === undefined ? 400 : Number(o.max);
  const width = (size) => measureText(text, Object.assign({}, font, { size })).width;
  let from = 100;
  let was = width(from);
  if (!(was > 0)) return max;
  if (!(max > min)) return min;
  let guess = Math.floor((from * maxWidth) / was);
  if (guess >= max && isFinite(max) && width(max) <= maxWidth) return max;
  let lo = Math.max(0, Math.floor(min));
  let hi = Math.ceil(Math.min(max, 1e6));
  for (let tries = 0; hi - lo > 1; tries++) {
    if (tries >= 8 || !isFinite(guess)) guess = Math.floor((lo + hi) / 2);
    const size = Math.max(lo + 1, Math.min(hi - 1, guess));
    const now = width(size);
    if (now <= maxWidth) lo = size;
    else hi = size;
    guess = Math.floor(size + ((maxWidth - now) * (size - from)) / (now - was));
    from = size;
    was = now;
  }
  if (lo + 1 >= max && width(max) <= maxWidth) return max;
  return Math.max(min, lo);
}

// `<text>` + one `<tspan>` per line. The family is QUOTED (G-6), so a name
// with a word that starts with a digit (`Source Sans 3`) parses — except a
// CSS generic keyword, written bare as `measureText`'s probe writes it.
// `xmlSpace: "preserve"` is written on the `<text>` (G-22), and a style or
// letterSpacing other than normal / 0 as the probe writes them, normalised
// as the host does, so what is drawn is what was measured (#348).
const __GENERIC_FAMILIES = ["serif", "sans-serif", "cursive", "fantasy", "monospace"];

function textLines(lines, options) {
  const o = options || {};
  const f = o.font || {};
  const name = String(f.family || "Montserrat");
  const family = __GENERIC_FAMILIES.includes(name)
    ? name
    : `'${escapeXml(name.replace(/'/g, ""))}'`;
  const space = f.xmlSpace === "preserve" ? ` xml:space="preserve"` : "";
  const style = f.style === "italic" || f.style === "oblique" ? ` font-style="${f.style}"` : "";
  const spacing = Number(f.letterSpacing) || 0;
  const tracking = spacing ? ` letter-spacing="${spacing}"` : "";
  const anchor = o.anchor || "start";
  const size = f.size || 16;
  const lineHeight = o.lineHeight || size * 1.2;
  const x = o.x || 0;
  // usvg keeps a tspan's `dy` on its characters, so a line with none to draw
  // would lose its own: it is written with 0, and its height goes to the next
  // line that draws (#759). A lineHeight with a unit cannot be added up.
  const adds = isFinite(Number(lineHeight));
  let owed = 0;
  const spans = lines
    .map((l, i) => {
      let dy = i === 0 ? 0 : lineHeight;
      if (adds && !/\S/.test(String(l))) {
        owed += Number(dy);
        dy = 0;
      } else if (owed) {
        dy = Number(dy) + owed;
        owed = 0;
      }
      return `<tspan x="${x}" dy="${dy}">${escapeXml(l)}</tspan>`;
    })
    .join("");
  const fill = o.fill ? ` fill="${escapeXml(o.fill)}"` : "";
  return `<text x="${x}" y="${o.y || 0}" font-family="${family}" ` +
    `font-size="${size}" font-weight="${f.weight || 400}"${style}${tracking} text-anchor="${anchor}"${fill}${space}>` +
    `${spans}</text>`;
}

function escapeXml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

// quickjs-ng has no `Intl`: the integer part grouped, `-` kept.
function formatNumber(n, options) {
  const { decimals = 0, separator = "," } = options || {};
  if (!isFinite(n)) return String(n);
  const fixed = Number(n).toFixed(decimals);
  if (fixed.includes("e")) return fixed;
  const negative = fixed[0] === "-";
  const digits = negative ? fixed.slice(1) : fixed;
  const dot = digits.indexOf(".");
  const whole = dot < 0 ? digits : digits.slice(0, dot);
  const fraction = dot < 0 ? "" : digits.slice(dot);
  let grouped = "";
  for (let i = 0; i < whole.length; i++) {
    if (i > 0 && (whole.length - i) % 3 === 0) grouped += separator;
    grouped += whole[i];
  }
  return (negative ? "-" : "") + grouped + fraction;
}

// The href the rasterizer resolves for a file in `graphics/assets/`; an
// unknown name is a warning naming the folder's files.
function asset(name) {
  const names = JSON.parse(__assetNames());
  if (names.includes(name)) return name;
  const has = names.length ? names.join(", ") : "(no assets)";
  __warn(`asset("${name}") is not in graphics/assets/; the folder has: ${has}`);
  return escapeXml(name);
}
