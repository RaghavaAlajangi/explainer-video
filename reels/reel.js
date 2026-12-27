// Shared shell for the stickman reels: stage setup, captions, loop wipe, cover, cast.
import { ExplainerStage } from "/core/runtime/stage.js";
import { TAU, clamp, lerp } from "/core/runtime/motion.js";
import { bind, paintGrain, ease, pulse, place, ink, oval, marker, feature, slate, white, red, pink, grey } from "/reels/ink.js";
export { TAU, clamp, lerp } from "/core/runtime/motion.js";
export { ease, pulse, place, ink, oval, dot, cup, slate, white, red, gold, pink, grey } from "/reels/ink.js";

export const dark = "#000000";
/** Canvas context, available once reel() has run. */
export let c;
let st, base;

export const range = (n, f) => Array.from({ length: n }, (_, i) => f(i));
export const during = (t, a, b, fade = 0.12) => ease(t, a, a+fade) - ease(t, b-fade, b);
export const bounce = (t, hit) => t < hit ? 0 : 1 - Math.exp(-(t-hit)*12)*Math.cos((t-hit)*24);
export const steps = (a, b, gap = 0.2, gain = 0.4) => range(Math.floor((b-a)/gap), i => ({ t: a+i*gap, sfx: "click", gain, pan: i % 2 ? 0.2 : -0.2 }));

/** Hand-lettered text inside the scene. The layout check sees its true on-screen box. */
export function label(text, x, y, { h = 60, color = white, limit = 900, age = 9 } = {}) {
  const count = st.frameTexts.length;
  marker(st, text, x, y, limit, h, color, age);
  if (st.frameTexts.length === count) return;
  const box = st.frameTexts.at(-1), m = base.inverse().multiply(c.getTransform());
  const corners = [[box.x0, box.y0], [box.x1, box.y0], [box.x0, box.y1], [box.x1, box.y1]].map(([px, py]) => m.transformPoint({ x: px, y: py }));
  const xs = corners.map(p => p.x), ys = corners.map(p => p.y);
  Object.assign(box, { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) });
}

/** A sentence over up to four lines: "/" breaks a line, a leading "*" makes it red. */
function sentence(text, age) {
  const lines = text.split("/"), longest = Math.max(...lines.map(l => l.replace("*", "").length));
  const h = Math.min(108, 1250/longest, 265/lines.length), gap = h*1.42;
  lines.forEach((line, i) => label(line.replace("*", ""), 540, 412+(i-(lines.length-1)/2)*gap, {
    h, limit: 950, color: line.startsWith("*") ? red : white, age: age-0.14*i
  }));
}

function heading({ lines: [first, last] = [], text }, age) {
  if (text) return sentence(text, age);
  if (first) label(first, 540, 322, { h: 122, limit: 936, age });
  if (last) label(last, 540, 486, { h: 146, limit: 936, color: red, age: age-(first ? 0.25 : 0) });
}

/**
 * Run a 9:16 loop. draw(t) must accept slightly negative t: the final page wipe
 * reveals draw(t - duration), so idle motion has to use whole cycles per loop.
 * hardCut drops the wipe, for a last frame that already matches the first.
 */
export function reel({ id, title, duration, says, events, draw, coverAt, coverSay = says[0], narration = null, hardCut = false }) {
  const cover = new URLSearchParams(window.location.search).get("cover") === "1";
  const captions = says.map(({ start, end, lines, text }) => ({ start, end, text: (text?.replaceAll("*", "").replaceAll("/", " ") ?? lines.join(" ")).trim() }));
  const stage = new ExplainerStage({
    id, title, fps: 30, duration, bg: slate, captions,
    chapters: captions.map(({ start, end, text }) => ({ start, end, title: text })),
    events: [...events, ...(hardCut ? [] : [{ t: duration-0.5, sfx: "paper_flip", gain: 0.9 }])].sort((a, b) => a.t - b.t)
  });
  stage.meta.bgm = "none";
  window.NARRATION = narration; // read by make.mjs
  bind(stage.ctx);
  c = stage.ctx;

  const shot = t => {
    c.fillStyle = slate;
    c.fillRect(0, 0, 1080, 1920);
    c.save(); draw(t); c.restore();
    const say = says.find(s => t >= s.start && t < s.end);
    if (say) heading(say, t-say.start);
  };
  stage.start((t, s) => {
    st = s;
    base = c.getTransform();
    c.save();
    c.lineJoin = c.lineCap = "round";
    c.fillStyle = slate;
    c.fillRect(0, 0, st.W, st.H);
    const fit = Math.min(st.W/1080, st.H/1920);
    c.translate((st.W-1080*fit)/2, (st.H-1920*fit)/2);
    c.scale(fit, fit);
    if (cover) {
      c.save(); draw(coverAt); c.restore();
      heading(coverSay, 9);
      c.restore();
      paintGrain(st);
      return;
    }
    shot(t);
    const wipe = hardCut ? 0 : ease(t, duration-0.5, duration-0.04);
    if (wipe > 0) {
      const edge = 1080*(1-wipe);
      const old = st.frameTexts.filter(b => b.x1 < edge);
      st.frameTexts.length = 0;
      c.save();
      c.beginPath(); c.rect(edge, 0, 1080, 1920); c.clip();
      shot(t-duration);
      c.restore();
      st.frameTexts = [...old, ...st.frameTexts.filter(b => b.x0 > edge)];
      if (wipe < 1) ink(`M${edge} 0 Q${edge-26} 960 ${edge} 1920`, 11);
    }
    c.restore();
    paintGrain(st);
  });
}

/** Full-body stickman. (x, y) is the ground between his feet; he is 493 units tall. Hands are in his own units. */
export function man(x, y, size, {
  look = 0, up = 0, blink = 0, worry = 0, wide = 0, mouth = 0, angle = 0, tilt = 0, walk = null, sit = false, legs = null,
  hands = [[-62, -165], [62, -165]], color = white, bags = 0, beard = 0, aid = false
} = {}) {
  const w = 10/Math.sqrt(size), drop = sit ? 140 : 0;
  place(x, y, size, angle, () => {
    const swing = walk === null ? 0 : 46*Math.sin(walk), bob = walk === null ? 0 : -8*Math.abs(Math.cos(walk));
    const hip = -150+drop+bob, neck = -300+drop+bob;
    if (legs) ink(legs, w, color);
    else if (sit) ink(`M0 ${hip} Q-60 -62 -118 0 M0 ${hip} Q60 -62 118 0`, w, color);
    else ink(`M0 ${hip} L${-30+swing} ${walk === null ? 0 : -16*Math.max(0, Math.cos(walk))} M0 ${hip} L${30-swing} ${walk === null ? 0 : -16*Math.max(0, -Math.cos(walk))}`, w, color);
    ink(`M0 ${neck} L0 ${hip}`, w, color);
    for (const [hx, hy] of hands) {
      const side = Math.sign(hx) || 1;
      ink(`M0 ${neck+34} Q${hx*0.5+side*26} ${(neck+34+hy+drop+bob)/2+24} ${hx} ${hy+drop+bob}`, w, color);
      oval(hx, hy+drop+bob, 13, 12, w*0.8, color);
    }
    place(0, -395+drop+bob, 98/270, tilt, () => {
      oval(0, 0, 270, 268, w*2.75, color);
      const fx = look*62, fy = -up*56;
      if (beard > 0) {
        const l = beard*620;
        ink(`M-200 104 C-214 ${210+l*0.4} -90 ${200+l*0.8} 0 ${250+l} C90 ${200+l*0.8} 214 ${210+l*0.4} 200 104 Q96 60 0 110 Q-96 60 -200 104 Z`, w*2.4, color, slate);
      }
      for (const side of [-1, 1]) {
        feature("eye", side, fx+side*92, fy+36, { blink, size: 1.45+0.45*wide });
        feature("brow", side, fx+side*106, fy-50-34*wide, { worry, size: 1.4 });
        if (bags > 0) ink(`M${fx+side*92-42*bags} ${fy+104} q${42*bags} 28 ${84*bags} 0`, 16, pink);
      }
      if (mouth > 0) oval(fx, fy+156, 46, 10+52*mouth, 20, color, dark);
      else feature("mouth", 0, fx, fy+160, { worry, size: 1.5 });
      if (aid) place(-120, -165, 1.6, -0.7, () => {
        ink("M-70 -26 L70 -26 Q90 0 70 26 L-70 26 Q-90 0 -70 -26 Z", 16, red, slate);
        ink("M-14 -8 l1 1 M14 -8 l1 1 M-14 10 l1 1 M14 10 l1 1", 13, red);
      });
    });
  });
}

const strand = range(620, i => {
  const r = 0.3 + 0.7*Math.sqrt(i/620);
  return [r*Math.sin(i*0.223 + 1.8*Math.sin(i*0.031)), r*Math.cos(i*0.177 + 2.1*Math.sin(i*0.023))];
});
/** Red tangle. amount 0..1 is how much of the strand is wound up. */
export function tangle(x, y, rx, ry, amount, width = 6) {
  const n = Math.floor(amount*strand.length);
  if (n > 1) ink("M" + strand.slice(0, n).map(([a, b]) => `${x+a*rx} ${y+b*ry}`).join(" L"), width, red);
}
