// Film in 3D's explainer (road map "feature-videos" FV2, the Film in 3D pilot): a drawn
// picture (a skyline at sunset) on a card in perspective, as the 3D Camera section films it.
// The camera is the one `stage_camera.rs` describes (spec §11 ST-2): aimed at a target on the
// card, from `tilt` above and `turn` to its right, its distance framing × card width × lens ÷
// 36 mm, so a lens change keeps the target's size. `scene` picks one of three diagrams:
// - "card": the picture flat in the frame, then the camera leaves head-on so it is a card, then
//   the frame around the card is transparent and the tracks behind show through;
// - "camera": the stage seen from above and to one side, the camera aimed at its target with
//   its sight line, tilting and turning, moving in for a closer framing and changing its lens,
//   with what it films beside it;
// - "focus": the tilted card as filmed, sharp at the focus point and blurring away from it,
//   more as the f-number falls.
// `marks` are the clip fractions the builder writes from the narration (`mark_words`), three
// per scene. `x`, `y` place the panel's top-left corner and `width` its width, in 1080-line
// units; its height is 0.475 of its width.
export const meta = { name: "Frame Job 3D stage", durationInFrames: 240 };

export const schema = {
  scene:    { type: "enum", default: "card", options: ["card", "camera", "focus"] },
  title:    { type: "string", default: "FILM IN 3D" },
  footer:   { type: "string", default: "CLIP  ▸  FILM IN 3D" },
  marks:    { type: "string", default: "" },
  x:        { type: "number", default: 160 },
  y:        { type: "number", default: 110 },
  width:    { type: "number", default: 1600, min: 600, max: 1800 },
  fade_in:  { type: "boolean", default: true },
  fade_out: { type: "boolean", default: true },
};

const INK = "#101915", PAPER = "#FBF8F1", TEAL = "#1F8564", BRASS = "#F2C14E", EMBER = "#F4653F";
const CARD_W = 16, CARD_H = 9;  // the card, in units; its picture is drawn in these

// ---------------------------------------------------------------- vectors and the camera

const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => mul(a, 1 / Math.hypot(a[0], a[1], a[2]));
const rad = (d) => d * Math.PI / 180;

// A card point (u right, v down, from the card's center) in the world: the card lies in z = 0,
// its front facing +z, y up.
const onCard = (u, v) => [u, -v, 0];

// A camera aimed at `target` (a world point) from `tilt` degrees above and `turn` to the right,
// `distance` away, rolled `roll` degrees clockwise.
function aim(target, tilt, turn, distance, roll = 0) {
  const t = rad(tilt), p = rad(turn);
  const pos = add(target, mul([Math.sin(p) * Math.cos(t), Math.sin(t), Math.cos(p) * Math.cos(t)], distance));
  const f = unit(sub(target, pos));
  let r = unit(cross(f, [0, 1, 0]));
  let u = cross(r, f);
  if (roll) {
    const c = Math.cos(rad(roll)), s = Math.sin(rad(roll));
    [r, u] = [add(mul(r, c), mul(u, -s)), add(mul(r, s), mul(u, c))];
  }
  return { pos, r, u, f };
}

// The camera that films the card: framing × card width across the frame at the target.
function filming(params) {
  const lens = params.lens ?? 50;
  const distance = params.framing * CARD_W * lens / 36;
  const target = onCard(params.tu ?? 0, params.tv ?? 0);
  return { ...aim(target, params.tilt, params.turn, distance, params.roll ?? 0), lens };
}

// A world point on screen: [x, y, depth], through a camera whose frame is `fw` px wide (a 36 mm
// sensor at its lens) centered at (cx, cy).
function projector(cam, fw, cx, cy) {
  const focal = fw * cam.lens / 36;
  return (P) => {
    const d = sub(P, cam.pos);
    const z = Math.max(1e-3, dot(d, cam.f));
    return [cx + focal * dot(d, cam.r) / z, cy - focal * dot(d, cam.u) / z, z];
  };
}

const pts = (list) => list.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");

// ---------------------------------------------------------------- the picture

// A fixed sequence, so every frame draws the same skyline.
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

const HORIZON = 0.7;
const SKY = ["#1E4A5F", "#4F7A8C", "#C9B8A0", "#F2C48D", "#F4A259"];
const FAR = ["#7A6A62", "#8A7768", "#6B5E5A", "#93806F"];
const NEAR = ["#3A2F2B", "#4A3B33", "#2B2A2E", "#5A4436", "#33302F"];

// The skyline as card rectangles [u0, v0, u1, v1, fill, opacity], built once.
const PICTURE = (() => {
  const rand = lcg(11);
  const out = [];
  const strips = 36, top = -CARD_H / 2;
  for (let i = 0; i < strips; i++) {
    const a = top + (HORIZON - top) * i / strips, b = top + (HORIZON - top) * (i + 1) / strips;
    out.push([-CARD_W / 2, a, CARD_W / 2, b + 0.01,
      interpolateColors(i / (strips - 1), [0, 0.35, 0.6, 0.85, 1], SKY), 1]);
  }
  out.push([-CARD_W / 2, HORIZON, CARD_W / 2, 1.5, "#56606A", 1]);
  out.push([-CARD_W / 2, 1.5, CARD_W / 2, CARD_H / 2, "#2A2524", 1]);
  let u = -CARD_W / 2 - 0.2;
  while (u < CARD_W / 2) {
    const w = 0.35 + rand() * 0.45, h = 0.5 + rand() * 1.5;
    out.push([u, 1.6 - h, Math.min(u + w, CARD_W / 2), 1.7, FAR[Math.floor(rand() * FAR.length)], 1]);
    u += w + 0.04;
  }
  u = -CARD_W / 2 - 0.3;
  while (u < CARD_W / 2) {
    const w = 0.6 + rand() * 0.8, h = 1.6 + rand() * 3.0;
    const u1 = Math.min(u + w, CARD_W / 2), v0 = CARD_H / 2 - h;
    out.push([Math.max(u, -CARD_W / 2), v0, u1, CARD_H / 2, NEAR[Math.floor(rand() * NEAR.length)], 1]);
    const cell = 0.2;
    for (let wv = v0 + 0.16; wv < CARD_H / 2 - 0.2; wv += cell) {
      for (let wu = Math.max(u, -CARD_W / 2) + 0.1; wu < u1 - 0.12; wu += cell) {
        if (rand() < 0.42) out.push([wu, wv, wu + 0.08, wv + 0.08, "#FFD9A0", 0.85]);
      }
    }
    u += w + 0.06;
  }
  return out;
})();
const SUN = [-3.4, -0.1, 0.7];

// The picture through `project`, clipped to the card's projected outline.
function picture(project, id) {
  const corner = (u, v) => project(onCard(u, v));
  const card = [corner(-8, -4.5), corner(8, -4.5), corner(8, 4.5), corner(-8, 4.5)];
  const ring = (cu, cv, r) => {
    const out = [];
    for (let i = 0; i < 28; i++) {
      const a = i / 28 * Math.PI * 2;
      out.push(corner(cu + Math.cos(a) * r, cv + Math.sin(a) * r * 0.98));
    }
    return out;
  };
  let body = "";
  PICTURE.forEach(([u0, v0, u1, v1, fill, opacity], i) => {
    if (i === 36) {
      body += `<polygon points="${pts(ring(SUN[0], SUN[1], SUN[2] * 3.2))}" fill="#FFE2B0" opacity="0.18"/>
        <polygon points="${pts(ring(SUN[0], SUN[1], SUN[2] * 1.8))}" fill="#FFE9C4" opacity="0.35"/>
        <polygon points="${pts(ring(SUN[0], SUN[1], SUN[2]))}" fill="#FFF6E2"/>`;
    }
    body += `<polygon points="${pts([corner(u0, v0), corner(u1, v0), corner(u1, v1), corner(u0, v1)])}"
      fill="${fill}"${opacity < 1 ? ` opacity="${opacity}"` : ""}/>`;
  });
  return {
    card,
    svg: `<defs><clipPath id="fj3d-card-${id}"><polygon points="${pts(card)}"/></clipPath></defs>
      <g clip-path="url(#fj3d-card-${id})">${body}</g>`,
  };
}

// ---------------------------------------------------------------- helpers

function marksOf(props, fallback) {
  const parsed = String(props.marks || "").split(",").map(Number).filter((n) => Number.isFinite(n));
  return parsed.length === fallback.length ? parsed : fallback;
}

function mono(x, y, text, size, fill, opacity = 1, anchor = "start") {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="'IBM Plex Mono'" font-weight="500"
    font-size="${size}" letter-spacing="${size * 0.15}" fill="${fill}" opacity="${opacity}">${escapeXml(text)}</text>`;
}

// 0 before `at`, 1 once `span` later, eased; a ramp that would run past 94 % of the clip is
// squeezed to end there, so the narration's last mark still lands before the clip fades.
function ramp(frame, T, at, span, easing = Easing.inOutCubic) {
  const end = Math.min(at + span, 0.94), start = Math.min(at, end - 0.04);
  return interpolate(frame, [start * T, end * T], [0, 1], { easing, clamp: true });
}

const mix = (a, b, t) => a + (b - a) * t;

// A focus reticle: four brass corners around (x, y).
function reticle(x, y, s, u, opacity) {
  const c = (dx, dy) => `M ${x + dx * s} ${y + dy * s * 0.6} L ${x + dx * s} ${y + dy * s} L ${x + dx * s * 0.6} ${y + dy * s}`;
  return `<g opacity="${opacity}">
    <path d="${c(-1, -1)} ${c(1, -1)} ${c(1, 1)} ${c(-1, 1)}" fill="none" stroke="${INK}" stroke-opacity="0.55" stroke-width="${7 * u}"/>
    <path d="${c(-1, -1)} ${c(1, -1)} ${c(1, 1)} ${c(-1, 1)}" fill="none" stroke="${BRASS}" stroke-width="${3 * u}"/>
    <circle cx="${x}" cy="${y}" r="${3.5 * u}" fill="${BRASS}"/></g>`;
}

// ---------------------------------------------------------------- the scenes

// "card": the camera's own view. Head-on the card fills the frame; then it leaves head-on.
function cardScene(frame, T, props, u, box) {
  const [mCard, mClear, mTracks] = marksOf(props, [0.12, 0.45, 0.72]);
  const turn = ramp(frame, T, mCard, 0.2);
  const clear = ramp(frame, T, mClear, 0.08);
  const tracks = ramp(frame, T, mTracks, 0.1);
  const fw = box.h * 0.72 * 16 / 9, fh = box.h * 0.72;
  const cx = box.x + box.w / 2, cy = box.y + box.h * 0.53;
  const cam = filming({ framing: mix(1, 1.35, turn), tilt: mix(0, 16, turn), turn: mix(0, -30, turn), lens: 35 });
  const shot = picture(projector(cam, fw, cx, cy), "a");
  const fx = cx - fw / 2, fy = cy - fh / 2;
  const caption = tracks > 0.05 ? "THE TRACKS BEHIND SHOW THROUGH"
    : clear > 0.05 ? "AROUND THE CARD THE FRAME IS TRANSPARENT" : turn > 0.05 ? "A FLAT CARD, FILMED BY A CAMERA" : "THE CLIP'S PICTURE";
  return `<defs>
      <pattern id="fj3d-check" width="${28 * u}" height="${28 * u}" patternUnits="userSpaceOnUse">
        <rect width="${28 * u}" height="${28 * u}" fill="#2A3330"/>
        <rect width="${14 * u}" height="${14 * u}" fill="#3A4541"/>
        <rect x="${14 * u}" y="${14 * u}" width="${14 * u}" height="${14 * u}" fill="#3A4541"/>
      </pattern>
      <linearGradient id="fj3d-tracks" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="${TEAL}"/><stop offset="1" stop-color="#0E3B2E"/>
      </linearGradient>
      <clipPath id="fj3d-frame"><rect x="${fx}" y="${fy}" width="${fw}" height="${fh}"/></clipPath>
    </defs>
    <g clip-path="url(#fj3d-frame)">
      <rect x="${fx}" y="${fy}" width="${fw}" height="${fh}" fill="url(#fj3d-check)" opacity="${clear * (1 - tracks)}"/>
      <rect x="${fx}" y="${fy}" width="${fw}" height="${fh}" fill="url(#fj3d-tracks)" opacity="${tracks}"/>
      <g opacity="${tracks}">${mono(fx + fw - 24 * u, fy + 38 * u, "TRACKS BEHIND", 17 * u, PAPER, 0.85, "end")}</g>
      ${shot.svg}
      <polygon points="${pts(shot.card)}" fill="none" stroke="${PAPER}" stroke-opacity="${0.55 * turn}" stroke-width="${2 * u}"/>
    </g>
    <rect x="${fx}" y="${fy}" width="${fw}" height="${fh}" fill="none" stroke="${PAPER}" stroke-opacity="0.45"
      stroke-width="${1.5 * u}" stroke-dasharray="${10 * u} ${7 * u}"/>
    ${mono(fx, fy - 14 * u, "THE FRAME", 15 * u, PAPER, 0.6)}
    ${mono(cx, fy + fh + 40 * u, caption, 17 * u, PAPER, 0.85, "middle")}`;
}

// A box around a camera at `cam`, as faces in the world, drawn far to near.
function cameraBody(cam, project, u) {
  const { pos, r, u: up, f } = cam;
  const corner = (a, b, c, size) => add(pos, add(mul(r, a * size[0]), add(mul(up, b * size[1]), mul(f, c * size[2]))));
  const box = (size, shift) => {
    const P = (a, b, c) => add(corner(a, b, c, size), mul(f, shift));
    const faces = [
      [P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1)],
      [P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1)],
      [P(-1, -1, -1), P(-1, 1, -1), P(-1, 1, 1), P(-1, -1, 1)],
      [P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1)],
      [P(-1, 1, -1), P(1, 1, -1), P(1, 1, 1), P(-1, 1, 1)],
      [P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1)],
    ];
    return faces.map((face) => {
      const shown = face.map(project);
      return { depth: shown.reduce((s, p) => s + p[2], 0) / 4, shown };
    });
  };
  const faces = [...box([1.5, 1.0, 1.6], -1.6), ...box([0.7, 0.7, 0.8], 0.8)];
  faces.sort((a, b) => b.depth - a.depth);
  return faces.map(({ shown }, i) => `<polygon points="${pts(shown)}" fill="${i % 2 ? "#26302C" : "#1B2421"}"
    stroke="${PAPER}" stroke-opacity="0.7" stroke-width="${1.4 * u}" stroke-linejoin="round"/>`).join("");
}

// "camera": the stage from above and to one side, and what the camera films beside it.
function cameraScene(frame, T, props, u, box) {
  const [mAim, mMove, mFrame] = marksOf(props, [0.1, 0.35, 0.65]);
  const aimIn = ramp(frame, T, mAim, 0.08);
  const move = ramp(frame, T, mMove, 0.22);
  const closer = ramp(frame, T, mFrame, 0.16);
  const lensIn = ramp(frame, T, mFrame + 0.16, 0.14);
  const params = {
    framing: mix(1.2, 0.75, closer), tilt: mix(0, 18, move), turn: mix(0, -34, move),
    lens: mix(50, 28, lensIn), tu: mix(0, 2.2, aimIn), tv: mix(0, 1.4, aimIn),
  };
  const cam = filming(params);
  // The observer: high and to the right of the stage, looking between the card and the camera.
  const stageW = box.w * 0.6;
  const observer = { ...aim([0, -0.5, 10], 22, 42, 44), lens: 30 };
  const project = projector(observer, stageW * 1.1, box.x + stageW * 0.56, box.y + box.h * 0.47);
  const shot = picture(project, "s");
  const target = project(onCard(params.tu, params.tv));
  const lensTip = project(add(cam.pos, mul(cam.f, 1.6)));
  const corners = shot.card;
  // The frame's footprint on the card (the rays through the frame's corners met with z = 0),
  // drawn on the card only, and a short pyramid in front of the lens for its field of view.
  const half = 18 / cam.lens, halfY = half * 9 / 16;
  const rays = [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([sx, sy]) =>
    add(cam.f, add(mul(cam.r, sx * half), mul(cam.u, sy * halfY))));
  const footprint = rays.map((d) => project(add(cam.pos, mul(d, d[2] < -1e-6 ? -cam.pos[2] / d[2] : 1e3))));
  const near = rays.map((d) => project(add(cam.pos, mul(d, 6))));
  const frustum = near.map((c) => `<line x1="${lensTip[0]}" y1="${lensTip[1]}" x2="${c[0]}" y2="${c[1]}"
      stroke="${BRASS}" stroke-opacity="0.6" stroke-width="${1.5 * u}"/>`).join("")
    + `<polygon points="${pts(near)}" fill="${BRASS}" fill-opacity="0.1" stroke="${BRASS}" stroke-opacity="0.7"
      stroke-width="${1.5 * u}"/>
    <g clip-path="url(#fj3d-card-s)"><polygon points="${pts(footprint)}" fill="${BRASS}" fill-opacity="0.16"
      stroke="${BRASS}" stroke-width="${3 * u}"/></g>`;
  const sight = `<line x1="${lensTip[0]}" y1="${lensTip[1]}" x2="${target[0]}" y2="${target[1]}" stroke="${BRASS}"
      stroke-width="${2.5 * u}" stroke-dasharray="${9 * u} ${6 * u}" opacity="${aimIn}"/>`;
  // What it films, in a frame on the right.
  const iw = box.w * 0.3, ih = iw * 9 / 16;
  const ix = box.x + box.w - iw - 34 * u, iy = box.y + box.h * 0.5 - ih / 2;
  const view = picture(projector(cam, iw, ix + iw / 2, iy + ih / 2), "v");
  const viewTarget = projector(cam, iw, ix + iw / 2, iy + ih / 2)(onCard(params.tu, params.tv));
  const readout = `TILT ${params.tilt.toFixed(0)}°   TURN ${params.turn.toFixed(0)}°   FRAMING ${(params.framing * 100).toFixed(0)}%   LENS ${params.lens.toFixed(0)} MM`;
  return `<g>${shot.svg}
      <polygon points="${pts(corners)}" fill="none" stroke="${PAPER}" stroke-opacity="0.55" stroke-width="${2 * u}"/>
      ${frustum}${sight}
      ${reticle(target[0], target[1], 16 * u, u, aimIn)}
      ${cameraBody(cam, project, u)}
    </g>
    <defs><clipPath id="fj3d-view"><rect x="${ix}" y="${iy}" width="${iw}" height="${ih}"/></clipPath></defs>
    <rect x="${ix}" y="${iy}" width="${iw}" height="${ih}" fill="#1B2421"/>
    <g clip-path="url(#fj3d-view)">${view.svg}${reticle(viewTarget[0], viewTarget[1], 10 * u, u, aimIn)}</g>
    <rect x="${ix}" y="${iy}" width="${iw}" height="${ih}" fill="none" stroke="${PAPER}" stroke-opacity="0.5" stroke-width="${1.5 * u}"/>
    ${mono(ix, iy - 14 * u, "WHAT THE CAMERA FILMS", 15 * u, PAPER, 0.7)}
    ${mono(box.x + box.w / 2, box.y + box.h - 22 * u, readout, 17 * u, PAPER, 0.85, "middle")}`;
}

// "focus": the card as filmed at an angle, sharp at the focus and blurring away from it.
function focusScene(frame, T, props, u, box) {
  const [mFocus, mDepth, mOpen] = marksOf(props, [0.1, 0.4, 0.68]);
  const focusIn = ramp(frame, T, mFocus, 0.08);
  const depthIn = ramp(frame, T, mDepth, 0.1);
  const open = ramp(frame, T, mOpen, 0.2);
  const fw = box.h * 0.66 * 16 / 9;
  const cx = box.x + box.w / 2, cy = box.y + box.h * 0.47;
  const cam = filming({ framing: 1.2, tilt: 12, turn: -40, lens: 35 });
  const project = projector(cam, fw, cx, cy);
  const sharp = picture(project, "f");
  const soft = picture(project, "g");
  // The blur grows with the distance from the focus plane over the depth (a circle of
  // confusion), sampled along the card's width and laid on screen as a gradient.
  const focusU = 0.5;
  const zf = dot(sub(onCard(focusU, 0), cam.pos), cam.f);
  const samples = [];
  for (let i = 0; i <= 12; i++) {
    const cu = -8 + 16 * i / 12;
    const p = project(onCard(cu, 0));
    samples.push([p[0], Math.abs(p[2] - zf) / p[2]]);
  }
  const most = Math.max(...samples.map((s) => s[1]));
  const left = Math.min(...samples.map((s) => s[0])), right = Math.max(...samples.map((s) => s[0]));
  const stops = samples.map(([x, c]) => `<stop offset="${((x - left) / (right - left)).toFixed(3)}"
      stop-color="#FFFFFF" stop-opacity="${Math.min(1, Math.sqrt(c / most) * 1.15).toFixed(3)}"/>`).join("");
  const fNumber = mix(11, 1.4, open);
  const blur = (1.2 + 9 * (1 - (fNumber - 1.4) / (11 - 1.4))) * u * (0.35 + 0.65 * depthIn);
  const focus = project(onCard(focusU, 0));
  const near = project(onCard(-7, 3.6)), far = project(onCard(7, 3.6));
  return `<defs>
      <linearGradient id="fj3d-coc" gradientUnits="userSpaceOnUse" x1="${left}" y1="0" x2="${right}" y2="0">${stops}</linearGradient>
      <mask id="fj3d-mask" maskUnits="userSpaceOnUse" x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}">
        <rect x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}" fill="url(#fj3d-coc)"/></mask>
      <filter id="fj3d-blur" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="${blur.toFixed(2)}"/></filter>
    </defs>
    ${sharp.svg}
    <g mask="url(#fj3d-mask)" opacity="${focusIn}"><g filter="url(#fj3d-blur)">${soft.svg}</g></g>
    <polygon points="${pts(sharp.card)}" fill="none" stroke="${PAPER}" stroke-opacity="0.45" stroke-width="${2 * u}"/>
    ${reticle(focus[0], focus[1], 22 * u, u, focusIn)}
    <g opacity="${depthIn}">
      ${mono(near[0] + 10 * u, near[1] + 70 * u, "NEAR", 17 * u, PAPER, 0.85)}
      ${mono(far[0] - 10 * u, far[1] + 50 * u, "FAR", 17 * u, PAPER, 0.85, "end")}
    </g>
    <g opacity="${focusIn}">
      <rect x="${box.x + box.w - 220 * u}" y="${box.y + 24 * u}" width="${186 * u}" height="${58 * u}" rx="${8 * u}" fill="${INK}" stroke="${BRASS}" stroke-width="${1.5 * u}"/>
      <text x="${box.x + box.w - 127 * u}" y="${box.y + 64 * u}" text-anchor="middle" font-family="'IBM Plex Mono'" font-weight="500"
        font-size="${30 * u}" fill="${BRASS}">f/${fNumber.toFixed(1)}</text>
    </g>
    ${mono(cx, box.y + box.h - 22 * u, open > 0.05 ? "A LOWER F-NUMBER BLURS MORE" : depthIn > 0.05 ? "THE CARD BLURS AWAY FROM THE FOCUS" : "THE CAMERA FOCUSES ON ONE POINT", 17 * u, PAPER, 0.85, "middle")}`;
}

export function render(frame, props, ctx) {
  const u = ctx.height / 1080;
  const T = ctx.durationInFrames;
  const x0 = props.x * u, y0 = props.y * u, w = props.width * u, h = w * 0.475;
  const box = { x: x0 + 30 * u, y: y0 + 60 * u, w: w - 60 * u, h: h - 100 * u };
  const fadeIn = props.fade_in ? interpolate(frame, [0, 10], [0, 1], { clamp: true }) : 1;
  const fadeOut = props.fade_out
    ? interpolate(frame, [T - 10, T - 1], [1, 0], { clamp: true }) : 1;
  const scene = props.scene === "camera" ? cameraScene : props.scene === "focus" ? focusScene : cardScene;
  return svg(ctx, `
    <g opacity="${fadeIn * fadeOut}">
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="${INK}" opacity="0.94"/>
      <rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="${20 * u}" fill="none" stroke="${PAPER}"
            stroke-opacity="0.16" stroke-width="${1.5 * u}"/>
      ${mono(x0 + 30 * u, y0 + 42 * u, props.title, 22 * u, BRASS)}
      ${scene(frame, T, props, u, box)}
      ${mono(x0 + w - 30 * u, y0 + 42 * u, props.footer, 17 * u, PAPER, 0.6, "end")}
    </g>`);
}
