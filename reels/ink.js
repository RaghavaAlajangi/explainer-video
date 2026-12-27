// Shared drawing kit for the Minimal Ink reels, adapted from styles/mindset-minimal-ink.
import { TAU, clamp, smoothstep, createRng, noise2D } from "/core/runtime/motion.js";

// High-contrast palette. `slate` is the page, `red` the ink accent, `gold` only what shines: light, money, prizes.
export const slate = "#0F0F11", white = "#FFFFFF", red = "#FF332D", gold = "#FFC81E", pink = "#FF5C7A", grey = "#A9A9AE", shade = "#242427";
const GLOW = { [red]: "rgba(255,40,35,0.6)", [gold]: "rgba(255,190,20,0.6)" };
let c, grain;
/** Call once with the stage canvas context before drawing. */
export function bind(ctx) { c = ctx; grain = paperGrain(); }
export function paintGrain(st) {
  c.save();
  c.fillStyle = grain;
  c.fillRect(0, 0, st.W, st.H);
  // Laid over the drawing, so page-coloured fills never show as patches.
  const g = c.createRadialGradient(st.W/2, st.H*0.55, 0, st.W/2, st.H*0.55, st.H*0.62);
  g.addColorStop(0, "rgba(255,255,255,0.05)"); g.addColorStop(1, "rgba(255,255,255,0)");
  c.fillStyle = g;
  c.fillRect(0, 0, st.W, st.H);
  c.restore();
}
const { cos, sin, PI } = Math;
export const ease = (t, a, b) => smoothstep(a, b, t);
export const pulse = (t, start, length) => sin(PI * clamp((t - start) / length));

// All contours share the same nib. Grain stays on the paper as the drawing moves.
function paperGrain() {
  const tile = document.createElement("canvas");
  tile.width = tile.height = 256;
  const g = tile.getContext("2d"), data = g.createImageData(256, 256);
  const rng = createRng(105);
  for (let i = 0; i < data.data.length; i += 4) {
    const tone = rng() < 0.5 ? 0 : 255;
    data.data[i] = data.data[i + 1] = data.data[i + 2] = tone;
    data.data[i + 3] = rng() * (tone ? 2 : 5);
  }
  g.putImageData(data, 0, 0);
  return c.createPattern(tile, "repeat");
}

export function place(x, y, scale, angle, draw) {
  c.save();
  c.translate(x, y);
  c.rotate(angle);
  c.scale(scale, scale);
  draw();
  c.restore();
}

export function ink(path, width = 9, color = white, fill = null) {
  const p = typeof path === "string" ? new Path2D(path) : path;
  if (fill) { c.fillStyle = fill; c.fill(p); }
  if (width > 0) {
    if (GLOW[color]) { c.shadowColor = GLOW[color]; c.shadowBlur = 24; }
    c.strokeStyle = color; c.lineWidth = width; c.stroke(p);
    c.shadowBlur = 0;
  }
}

// Pin both endpoints to the drawing, with a small sideways drift between them.
function line(x, y, ex, ey, width = 8, color = white, wobble = 1.65) {
  const dx = ex - x, dy = ey - y, length = Math.hypot(dx, dy);
  if (length < 0.1) return;
  const p = new Path2D();
  p.moveTo(x, y);
  for (let i = 9; i < length; i += 9) {
    const u = i / length, d = noise2D(i / 32, x * 0.007 + y * 0.01, 36) * sin(PI*u) * wobble;
    p.lineTo(x + dx*u - d*dy/length, y + dy*u + d*dx/length);
  }
  p.lineTo(ex, ey);
  ink(p, width, color);
}

export function oval(x, y, rx, ry, width = 7, color = white, fill = slate, end = 1) {
  if (end <= 0) return;
  const p = new Path2D();
  const n = Math.ceil((36 + rx * 0.44) * end);
  for (let i = 0; i <= n; i++) {
    const a = -1.75 + TAU * i * end / n;
    const r = 1 + 0.012 * sin(3*a + 1) + 0.008 * cos(5*a) + 0.005 * sin(9*a + 1);
    const px = x + rx * r * cos(a), py = y + ry * r * sin(a);
    if (i === 0) p.moveTo(px, py);
    else p.lineTo(px, py);
  }
  if (end === 1) p.closePath();
  ink(p, width, color, fill);
}
export const dot = (x, y, radius, color = white) => oval(x, y, radius, radius, 0, color, color);

// Single-stroke lettering. Cap line at 0, baseline at 100, descenders to 127.
const letters = {
  Z: [54, "M2 1 L53 0 L1 99 L54 98"],
  5: [50, "M46 1 L8 2 L4 44 C30 28 56 48 48 76 C40 104 12 104 0 88"],
  6: [50, "M42 3 C14 14 -4 50 3 78 C10 106 50 104 48 72 C46 44 14 42 3 68"],
  7: [50, "M0 2 L50 0 Q26 44 18 100"],
  9: [50, "M47 32 C40 60 4 58 2 30 C0 -6 46 -8 47 30 Q48 76 22 100"],
  "'": [5, "M4 0 L2 24"],
  ",": [8, "M5 94 L0 116"],
  X: [56, "M1 0 L56 100 M55 0 L0 99"],
  3: [50, "M3 8 C24 -12 56 2 44 28 C38 44 22 46 16 46 C50 46 62 78 40 96 C26 106 6 100 0 88"],
  "&": [64, "M62 100 C30 60 10 44 14 20 C18 -8 48 -4 42 20 C36 44 0 50 2 78 C6 112 52 106 60 56"],
  '"': [20, "M2 0 L4 24 M18 0 L17 24"],
  Q: [62, "M34 1 C-7 -10 -13 96 29 100 C69 104 69 2 30 1 M38 72 L62 106"],
  V: [60, "M0 0 L31 100 L60 -1"],
  "?": [48, "M1 20 C4 -12 52 -8 47 26 C44 46 22 44 23 70 M23 97 l1 2"],
  C: [58, "M56 14 C40 -12 0 -4 1 50 C2 110 44 108 58 84"],
  F: [50, "M51 0 L1 2 L3 100 M3 48 L42 46"],
  0: [50, "M27 1 C-7 -4 -9 98 24 100 C58 102 58 2 25 1"],
  1: [22, "M0 20 L19 0 L21 100"],
  2: [52, "M2 20 C8 -12 56 -8 50 28 C46 50 14 72 1 99 L54 97"],
  4: [56, "M40 100 L38 1 L0 66 L56 64"],
  8: [52, "M28 46 C-6 36 2 -2 27 0 C54 2 54 36 28 46 C-12 58 -6 102 27 100 C62 98 58 56 28 46"],
  R: [57, "M3 100 L1 2 C68 -14 68 56 4 52 M28 52 L57 100"],
  D: [58, "M3 99 L1 1 C76 0 78 98 3 99"],
  L: [50, "M2 0 Q-1 50 2 99 L51 96"],
  K: [57, "M2 0 L3 100 M55 1 Q32 34 4 55 M21 43 Q38 70 58 99"],
  Y: [60, "M0 0 Q12 32 30 51 M60 -1 Q44 30 30 51 L31 100"],
  A: [64, "M0 100 L31 0 L64 99 M12 66 L53 64"],
  B: [55, "M3 100 L1 2 C64 -14 64 48 4 47 C75 42 72 108 3 99"],
  J: [52, "M47 1 L47 69 C48 112 3 107 1 78 M16 1 L58 0"],
  U: [57, "M1 1 Q-1 40 3 74 C6 110 53 111 55 73 L57 0"],
  S: [57, "M53 12 C31 -16 -13 8 8 37 C17 50 67 49 54 82 C47 103 17 108 0 88"],
  T: [61, "M-1 2 L62 0 M29 3 Q30 54 33 101"],
  O: [60, "M34 1 C-7 -10 -13 96 29 100 C69 104 69 2 30 1"],
  N: [58, "M0 99 L2 1 Q35 58 57 98 L58 -1"],
  E: [51, "M52 0 L1 2 L3 99 L53 97 M3 49 L43 48"],
  P: [55, "M4 100 L1 2 C73 -15 73 67 4 56"],
  I: [9, "M5 0 Q2 47 6 100"],
  G: [62, "M56 17 C46 -12 2 -7 1 50 C-1 116 62 112 60 74 L60 56 L35 57"],
  H: [56, "M0 0 L2 100 M55 1 L56 99 M2 52 L54 50"],
  M: [76, "M0 100 L3 1 L38 61 L73 0 L76 98"],
  W: [91, "M0 1 Q5 55 19 99 L44 31 Q60 72 71 100 L91 0"],
  a: [48, "M45 46 C13 14 -16 80 10 97 Q27 108 44 76 M45 36 Q40 77 48 98"],
  e: [47, "M3 70 Q50 69 45 49 C37 21 -4 39 1 78 Q9 113 48 91"],
  g: [48, "M46 45 C16 16 -11 68 6 86 Q20 103 45 76 M46 38 Q56 152 4 119"],
  i: [6, "M3 37 L4 99 M3 8 l1 1"],
  n: [49, "M1 36 L2 99 Q0 40 32 35 Q54 33 48 100"],
  p: [49, "M1 35 L3 126 M3 47 C49 1 71 100 5 94"],
  t: [37, "M16 10 Q11 109 38 97 M0 39 L36 36"],
  l: [13, "M2 0 Q-1 98 13 99"],
  s: [41, "M40 41 C18 24 -18 52 17 66 C65 83 29 111 0 93"],
  d: [47, "M44 43 C14 12 -12 76 7 94 Q23 109 44 76 M46 0 L45 99"],
  o: [46, "M26 36 C-3 31 -13 96 20 100 C52 103 58 37 25 36"],
  u: [48, "M1 37 C-4 124 33 105 46 72 M46 36 L48 100"],
  r: [38, "M1 35 L2 99 Q0 37 36 36"],
  ".": [8, "M4 96 l1 2"],
  "…": [65, "M0 96 l1 1 M32 96 l1 2 M64 96 l1 1"],
  "!": [8, "M4 0 L4 68 M4 96 l1 2"],
  ":": [8, "M4 44 l1 2 M4 94 l1 2"],
  "-": [34, "M0 54 L34 52"],
  "$": [54, "M50 18 C31 -8 -10 10 8 38 C17 50 64 50 52 80 C45 100 17 104 0 86 M28 -10 L26 112"],
  "%": [66, "M58 0 L8 100 M16 4 C-2 4 -2 38 16 38 C34 38 34 4 16 4 Z M50 62 C32 62 32 96 50 96 C68 96 68 62 50 62 Z"],
  " ": [22, ""]
};
/** Painted width of upper-case text at cap height h. */
export const textWidth = (text, h) => ([...text].reduce((n, k) => n+letters[k][0]+29, -29)+16)*h/100;
export const drawable = text => [...text].filter(k => letters[k]).join("");
export function marker(st, text, cx, cy, limit, height, color, t) {
  const glyphs = [...text].map(k => letters[k]);
  const mixed = /[a-z]/.test(text), gap = mixed ? 23 : 29;
  const width = glyphs.reduce((n,[w]) => n+w+gap, -gap);
  const scale = Math.min(height/100, limit/(width+32));
  let left = -width/2;
  place(cx,cy,scale,0,() => {
    glyphs.forEach(([w,d],i) => {
      const enter = ease(t,0.026*i,0.026*i+0.24);
      if (d && enter > 0) {
        const drift = 2.6*sin(i*7.8);
        place(left+w/2, 8*(1-enter)+drift, 0.94+0.06*enter, 0.051*cos(i*4.6+3), () => {
          c.globalAlpha = enter;
          c.translate(-w/2,-50);
          ink(d,(mixed ? 13 : 15.5) + sin(i*8.3),color);
        });
      }
      left += w+gap;
    });
  });
  // Register the full painted bounds including the brief rise of the letters.
  const half = (width/2+14)*scale;
  if (t>0) st.frameTexts.push({
    text, role: "caption", alpha: ease(t,0,0.24), x0: cx-half, x1: cx+half,
    y0: cy-65*scale, y1: cy+(/[gp]/.test(text) ? 98 : 73)*scale
  });
}


export function feature(kind, side, x, y, { size = 1, angle = 0, blink = 0, worry = 0, look = 0, up = 0, tug = 0 } = {}) {
  place(x, y, size, angle, () => {
    if (kind === "brow") ink(`M-38 ${2-side*14*worry} Q0 ${-20-14*worry} 38 ${2+side*14*worry}`, 13);
    if (kind === "eye") {
      if (blink > 0.75) ink("M-22 0 Q0 13 23 -1", 11);
      else oval(look*16, up*-15, 17, 35*(1-blink), 0, white, white);
    }
    if (kind === "mouth") ink(`M-46 0 Q0 ${20-44*worry-tug} 46 -2`, 12);
  });
}

export function cup(x, y, t) {
  place(x, y, 1.15, 0, () => {
    ink("M38 -88 C102 -107 97 -35 37 -37", 9);
    ink("M-46 -105 Q-43 -6 -28 -4 Q-1 2 26 -4 Q41 -9 46 -104 Z", 9, white, slate);
    oval(0, -105, 46, 10, 7, white, shade);
    for (let i = 0; i < 2; i++) {
      const drift = 14*sin(t*2.4+i);
      ink(`M${-17+i*29} -134 q${-23+drift} -20 0 -42 t${drift} ${-38+i*12}`, 5, grey);
    }
  });
}
