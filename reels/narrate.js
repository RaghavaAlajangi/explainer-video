// The default reel: a small centred scene, an empty lower third, captions that appear word by word.
// Silent unless make.mjs runs with --voice, which times everything to the recording.
import { reel, range, c, ease, lerp, label, white, red, bed as fullBed, floorLine } from "/reels/story.js";
import { textWidth, drawable } from "/reels/ink.js";
export * from "/reels/story.js";

const SIZE = 0.72, GROUND = 1330;          // scenes are still drawn on the usual 1080-wide set with the floor at 1592
const CAP = { h: 52, width: 800, y: 440, gap: 80 };
const clean = text => drawable(text.toUpperCase().replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/[–—]/g, "-"));

/** Fills the whole page behind the scene. */
export const night = (k = 1) => { c.save(); c.globalAlpha *= k; c.fillStyle = "#000000"; c.fillRect(-2000, -2000, 5000, 6000); c.restore(); };
/** The bed stops at the floor instead of running off the page. */
export function bed(face, sit) {
  c.save(); c.beginPath(); c.rect(-2000, -2000, 5000, 3592); c.clip(); fullBed(face, sit); c.restore();
  floorLine();
}

/** Words of one scene with their caption chunk ("|" starts a new one) and colour (*red*). */
function parse(say) {
  let hot = false;
  return say.split("|").flatMap((part, chunk) => part.trim().split(/\s+/).map(raw => {
    const on = hot || raw.startsWith("*");
    if ((raw.match(/\*/g) ?? []).length % 2) hot = !hot;
    const word = raw.replaceAll("*", "");
    return { word, chunk, text: clean(word), color: on ? red : white };
  }));
}

/** Reading pace, used without a voice. */
function guess(words) {
  let t = 0.1;
  return words.map(({ word }) => { const a = t, b = a+0.14+0.05*word.length; t = b+(/[.?!…]$/.test(word) ? 0.7 : /,$/.test(word) ? 0.18 : 0.03); return [a, b]; });
}

/** Places a chunk's words on up to three centred lines. */
function wrap(words, limit) {
  const space = CAP.h*0.8, lines = [[]];
  let x = 0;
  for (const w of words) {
    const width = textWidth(w.text, CAP.h);
    if (x && x+width > limit) { lines.push([]); x = 0; }
    lines.at(-1).push({ ...w, x: x+width/2, width });
    x += width+space;
  }
  return lines;
}

function layout(words) {
  let lines = wrap(words, CAP.width);
  // Narrow the block while the line count holds, so no word is left alone on the last line.
  for (let limit = CAP.width-20; limit > 0; limit -= 20) {
    const tighter = wrap(words, limit);
    if (tighter.length > lines.length || tighter.flat().some(w => w.width > limit)) break;
    lines = tighter;
  }
  if (lines.length > 3) throw new Error(`Caption too long, split it with "|": ${words.map(w => w.word).join(" ")}`);
  return lines.flatMap((line, i) => {
    const end = line.at(-1), half = (end.x+end.width/2)/2;
    return line.map(w => ({ ...w, x: 540+w.x-half, y: CAP.y+(i-(lines.length-1)/2)*CAP.gap }));
  });
}

/**
 * scenes: [{ say, sfx: [[when, name, gain, pan]], cont, draw(u, { len, at }) }]
 * The words set every length. `when` and at() take a word from `say`, or seconds into the scene.
 */
export async function narrate({ id, title, cover, scenes, tail = 1.4 }) {
  const parsed = scenes.map(s => parse(s.say)), all = parsed.flat(), text = all.map(w => w.word).join(" ");
  const saved = await fetch(`/reels/${id}/words.json`).then(r => r.ok ? r.json() : null).catch(() => null);
  const times = saved?.text === text ? saved.words : guess(all);
  all.forEach((w, i) => { [w.start, w.end] = times[i]; });
  const starts = parsed.map((words, i) => i ? Math.max(0, words[0].start-0.12) : 0);
  const duration = Math.ceil((all.at(-1).end+tail)*30)/30;
  const lens = starts.map((at, i) => (starts[i+1] ?? duration)-at);
  window.SCENE_LENGTHS = lens;
  const find = (i, when) => {
    if (typeof when === "number") return when;
    const w = parsed[i].find(w => clean(w.word).replace(/[^A-Z0-9]/g, "") === clean(when).replace(/[^A-Z0-9]/g, ""));
    if (!w) throw new Error(`"${when}" is not said in scene ${i}`);
    return w.start-starts[i];
  };
  const chunks = parsed.flatMap((words, i) => range(words.at(-1).chunk+1, n => layout(words.filter(w => w.chunk === n)))
    .map((list, n) => ({ list, start: n ? list[0].start-0.06 : starts[i] })));

  const scene = (i, u) => {
    const s = scenes[i], cut = i && !s.cont ? ease(u, 0, 0.16) : 1;
    const z = lerp(0.93, 1, cut)+(s.cont || scenes[i+1]?.cont ? 0 : 0.03*u/lens[i]);
    c.save();
    c.translate(540, GROUND); c.scale(SIZE, SIZE); c.translate(-540, -1592);
    c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200);
    s.draw(u, { len: lens[i], at: word => find(i, word) });
    c.restore();
  };
  const covering = new URLSearchParams(window.location.search).get("cover") === "1";
  reel({
    id, title, duration, says: [], narration: parsed.map(words => words.map(w => w.word).join(" ")),
    coverAt: starts[cover.scene]+find(cover.scene, cover.u), coverSay: { text: cover.text },
    events: scenes.flatMap((s, i) => [
      ...(i && !s.cont ? [{ t: starts[i], sfx: "whoosh", gain: 0.3 }] : []),
      ...(s.sfx ?? []).map(([when, sfx, gain = 0.6, pan = 0]) => ({ t: starts[i]+find(i, when), sfx, gain, pan }))
    ]),
    draw(t) {
      const i = Math.max(0, starts.findLastIndex(at => t >= at));
      scene(i, t-starts[i]);
      if (covering) return;
      for (const w of chunks.findLast(k => t >= k.start)?.list ?? []) {
        const k = ease(t, w.start-0.05, w.start+0.09);
        if (k > 0) { c.save(); c.globalAlpha *= k; label(w.text, w.x, w.y+10*(1-k), { h: CAP.h, color: w.color }); c.restore(); }
      }
    }
  });
}
