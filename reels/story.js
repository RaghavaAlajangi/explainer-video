// Scene-by-scene stories on top of reel.js, plus the props they share.
import { reel, man, range, c, dark, TAU, ease, lerp, place, ink, oval, dot, slate, white, red, gold, grey } from "/reels/reel.js";
export * from "/reels/reel.js";

/**
 * scenes: [{ len, text, sfx: [[seconds, name, gain, pan]], cont, draw(u, t) }]
 * u is seconds into the scene. cont keeps the same set, so there is no cut.
 * small shrinks the set to the middle of the page, like narrate(); for reels without captions.
 */
export function story({ id, title, cover, scenes, small = false, hardCut = false }) {
  let total = 0;
  const starts = scenes.map(s => { const at = total; total += s.len; return at; });
  const duration = Math.round(total*30)/30;
  window.SCENE_LENGTHS = scenes.map(s => s.len); // read by make.mjs check
  reel({
    id, title, duration, hardCut, coverAt: starts[cover.scene]+cover.u, coverSay: { text: cover.text },
    says: scenes.flatMap((s, i) => s.text ? [{ start: starts[i]+0.1, end: i === scenes.length-1 ? duration+1 : starts[i]+s.len, text: s.text }] : []),
    events: scenes.flatMap((s, i) => [
      ...(i && !s.cont ? [{ t: starts[i], sfx: "whoosh", gain: 0.35 }] : []),
      ...(s.sfx ?? []).map(([u, sfx, gain = 0.6, pan = 0]) => ({ t: starts[i]+u, sfx, gain, pan }))
    ]),
    draw(t) {
      const i = Math.max(0, starts.findLastIndex(at => t >= at)), s = scenes[i], u = t-starts[i];
      const cut = i && !s.cont ? ease(u, 0, 0.16) : 1;
      const drift = s.cont || scenes[i+1]?.cont ? 0 : 0.03*u/s.len, z = lerp(0.93, 1, cut)+drift;
      if (small) { c.translate(540, 1300); c.scale(0.72, 0.72); c.translate(-540, -1592); }
      c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200);
      s.draw(u, t);
    }
  });
}

export const { sin, cos, abs, PI, sign, floor, max, min } = Math;
/** Repeated sound: n hits from a, gap apart. */
export const hits = (n, a, gap, name, gain = 0.5) => range(n, i => [a+i*gap, name, gain, i % 2 ? 0.25 : -0.25]);

export const floorLine = (y = 1592) => ink(`M-60 ${y} L1140 ${y}`, 8, grey);

export function clockFace(x, y, r, hour, { color = white, hands = true, w = 10 } = {}) {
  oval(x, y, r, r*0.98, w, color);
  for (const i of range(12, k => k)) { const a = i*TAU/12; ink(`M${x+r*0.84*sin(a)} ${y-r*0.84*cos(a)} L${x+r*0.72*sin(a)} ${y-r*0.72*cos(a)}`, w*0.5, color); }
  if (!hands) return;
  const a = hour*TAU/12, b = hour*TAU;
  ink(`M${x} ${y} L${x+r*0.42*sin(a)} ${y-r*0.42*cos(a)} M${x} ${y} L${x+r*0.64*sin(b)} ${y-r*0.64*cos(b)}`, w*0.8, color);
}

export function alarm(x, y, s, ring = 0, t = 0, color = white) {
  place(x+6*ring*sin(t*90), y-12*ring*abs(sin(t*31)), s, 0.12*ring*sin(t*70), () => {
    ink("M-34 56 L-50 82 M34 56 L50 82 M-50 -58 Q-70 -92 -28 -84 Z M50 -58 Q70 -92 28 -84 Z", 9, color, slate);
    oval(0, 0, 70, 68, 10, color);
    ink("M0 2 L0 -44 M0 2 L-20 28", 8, color);
    if (ring > 0.5) for (const k of [-1, 1]) ink(`M${k*92} -40 q${k*20} 32 0 66`, 7, red);
  });
}

export function trophy(x, y, s = 1) {
  place(x, y, s, 0, () => ink("M-52 -132 L52 -132 Q50 -52 0 -46 Q-50 -52 -52 -132 Z M0 -46 L0 -10 M-34 -4 L34 -4 M-52 -116 Q-92 -112 -46 -72 M52 -116 Q92 -112 46 -72", 10, gold, slate));
}

export function confetti(t, n = 26) {
  range(n, i => { const k = (t*0.5+i*0.137) % 1; ink(`M${40+(i*389)%1000+20*sin(k*9+i)} ${640+930*k} l${10*cos(i+t*6)} 14`, 8, i % 2 ? gold : white); });
}

export function cloud(x, y, rx, ry, color = white, w = 9) {
  const n = 11;
  let d = `M${x+rx} ${y}`;
  for (let i = 1; i <= n; i++) {
    const m = (i-0.5)*TAU/n, a = i*TAU/n;
    d += ` Q${x+1.3*rx*cos(m)} ${y+1.3*ry*sin(m)} ${x+rx*cos(a)} ${y+ry*sin(a)}`;
  }
  ink(d+" Z", w, color, slate);
}

export function phone(x, y, s, angle, screen) {
  place(x, y, s, angle, () => {
    ink("M-120 -220 Q-122 -240 -100 -240 L100 -240 Q122 -240 120 -220 L120 220 Q122 240 100 240 L-100 240 Q-122 240 -120 220 Z", 11, white, slate);
    c.save();
    c.beginPath(); c.rect(-108, -212, 216, 424); c.clip();
    screen?.();
    c.restore();
  });
}

export function coin(x, y, r = 30, color = gold) {
  oval(x, y, r, r, r*0.26, color);
  ink(`M${x-r*0.16} ${y-r*0.3} L${x+r*0.08} ${y-r*0.45} L${x+r*0.08} ${y+r*0.45}`, r*0.2, color);
}

export function pizza(x, y, r, eaten = 0) {
  const a0 = -PI/2, a1 = a0+TAU*(1-eaten), full = eaten < 0.01;
  if (eaten > 0.98) return;
  const arc = k => range(41, i => { const a = lerp(a0, a1, i/40); return `${x+k*r*cos(a)} ${y+k*r*sin(a)}`; });
  ink(`M${full ? "" : `${x} ${y} L`}${arc(1).join(" L")} Z`, max(5, r*0.07), white, slate);
  ink(`M${arc(0.82).join(" L")}`, max(3, r*0.04), grey);
  range(7, i => { const a = a0+0.4+i*0.86; if (a < a1-0.2) dot(x+r*(i%2 ? 0.55 : 0.36)*cos(a), y+r*(i%2 ? 0.55 : 0.36)*sin(a), r*0.105, red); });
}

export function keys(x, y, s = 1, angle = 0) {
  place(x, y, s, angle, () => {
    oval(0, 0, 24, 24, 8, gold);
    ink("M-10 22 L-20 72 l-14 -3 M-17 56 l-12 -3 M10 22 L18 74 l14 -3 M15 58 l12 -3", 7, gold);
  });
}

/** Lamp above (x, y) with its beam. */
export function spotlight(x, y, h, w, k = 1) {
  if (k <= 0.01) return;
  c.save(); c.globalAlpha *= k;
  ink(`M${x-w*0.2} ${y-h} L${x+w*0.2} ${y-h} L${x+w} ${y} L${x-w} ${y} Z`, 0, white, "rgba(255,200,30,0.2)");
  oval(x, y, w, w*0.17, 6, gold, "rgba(255,200,30,0.28)");
  ink(`M${x-w*0.17} ${y-h-w*0.3} L${x+w*0.17} ${y-h-w*0.3} L${x+w*0.28} ${y-h+5} L${x-w*0.28} ${y-h+5} Z`, 8, gold, slate);
  c.restore();
}

export function sun(x, y, r, t) {
  oval(x, y, r, r, 9, gold, gold);
  range(12, i => { const a = i*TAU/12+t*0.3; ink(`M${x+1.35*r*cos(a)} ${y+1.35*r*sin(a)} L${x+1.75*r*cos(a)} ${y+1.75*r*sin(a)}`, 8, gold); });
}

/** Bed seen from the foot end. face goes to man(); sit 0..1 raises him. */
export function bed(face = {}, sit = 0) {
  ink("M230 1050 Q540 1020 850 1050 Q876 1200 856 1400 L224 1400 Q204 1200 230 1050 Z", 11, grey);
  man(540, 1740-130*sit, 1.3, face);
  ink("M110 2000 L118 1390 Q130 1362 180 1368 Q540 1338 900 1368 Q952 1362 962 1390 L970 2000 Z", 12, white, slate);
  ink("M120 1452 Q540 1416 960 1452", 6, grey);
  for (const k of [-1, 1]) oval(540+k*220, 1364, 38, 28, 11);
}

/** Small line icons: 0 film, 1 music, 2 storage, 3 gym, 4 news, 5 star, 6 heart, 7 game, 8 mystery. */
export function icon(n, x, y, s = 1, color = red) {
  if (s <= 0.02) return;
  place(x, y, s, 0, () => {
    ink("M-62 -62 L62 -62 L62 62 L-62 62 Z", 9, color, slate);
    if (n === 0) ink("M-20 -30 L32 0 L-20 30 Z", 8, color, color);
    if (n === 1) { ink("M-16 28 L-16 -30 L30 -38 L30 18", 8, color); oval(-27, 30, 12, 9, 6, color, color); oval(19, 20, 12, 9, 6, color, color); }
    if (n === 2) ink("M-34 20 C-52 18 -50 -8 -30 -8 C-28 -34 12 -38 18 -14 C42 -18 48 18 28 20 Z", 8, color);
    if (n === 3) ink("M-26 0 L26 0 M-26 -24 L-26 24 M26 -24 L26 24 M-40 -14 L-40 14 M40 -14 L40 14", 9, color);
    if (n === 4) ink("M-34 -32 L34 -32 M-34 -8 L-2 -8 M-34 12 L-2 12 M-34 32 L34 32 M12 -8 L34 -8 L34 12 L12 12 Z", 7, color);
    if (n === 5) ink("M0 -38 l11 25 l27 3 l-20 18 l6 27 l-24 -14 l-24 14 l6 -27 l-20 -18 l27 -3 Z", 7, color);
    if (n === 6) ink("M0 34 C-52 -4 -34 -40 -8 -26 L0 -16 L8 -26 C34 -40 52 -4 0 34 Z", 8, color);
    if (n === 7) { ink("M-40 -14 L40 -14 L44 24 L-44 24 Z M-22 -4 L-22 14 M-31 5 L-13 5", 7, color); dot(20, 5, 6, color); }
    if (n === 8) { dot(-18, -6, 8, color); dot(18, -6, 8, color); ink("M-14 24 q14 9 28 0", 6, color); }
  });
}
