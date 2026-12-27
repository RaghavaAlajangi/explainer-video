// node reels/make.mjs check  <id...>  stills of every scene + cover -> tmp/reels/sheet.png
// <id> is the folder name, with its posting date once it has one: 2026-12-27-how-sleep-works
// node reels/make.mjs render <id...>  <id>.mp4 + <id>-cover.png in reels/<id>/, then measures them
// node reels/make.mjs script <id...>  writes reels/<id>/voice.txt, the text to record
// Reels have sound effects only. Add --voice to check or render to use the recording saved as
// reels/<id>/voice.mp3 (or .wav, .m4a). Works for narrate() reels.
// Add --to=<dir> to render somewhere other than reels/<id>/.
import { execFile } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { promisify } from "node:util";
import { launchHeadlessBrowser } from "../core/render/browser.mjs";
import { REPO_ROOT, startStaticServer } from "../core/render/server.mjs";

const exec = promisify(execFile);
const run = (cmd, args, env = {}) => exec(cmd, args, { cwd: REPO_ROOT, maxBuffer: 1 << 26, env: { ...process.env, ...env } });
const ffmpeg = (...args) => run("ffmpeg", ["-hide_banner", "-nostats", "-y", ...args]);
const at = (...parts) => path.join(REPO_ROOT, ...parts);
const TMP = at("tmp", "reels");

async function python(...extra) {
  const dir = at("reels", ".venv"), bin = process.platform === "win32" ? path.join(dir, "Scripts", "python.exe") : path.join(dir, "bin", "python");
  if (!existsSync(bin)) await run(process.platform === "win32" ? "python" : "python3", ["-m", "venv", dir]);
  try { await run(bin, ["-c", "import numpy, scipy.signal, PIL"]); }
  catch { console.log("Installing audio tools (first run only)"); await run(bin, ["-m", "pip", "install", "-q", "numpy", "scipy", "pillow"]); }
  for (const [module, name] of extra) await run(bin, ["-c", `import ${module}`]).catch(() => {
    console.log(`Installing ${name} (first run only)`);
    return run(bin, ["-m", "pip", "install", "-q", name]);
  });
  return bin;
}

/** Up to four at once; one failure does not stop the others. */
async function each(ids, job) {
  const queue = [...ids];
  await Promise.all(Array.from({ length: Math.min(4, ids.length) }, async () => {
    for (let id; (id = queue.shift());) {
      try { await job(id); } catch (e) { process.exitCode = 1; console.log(`${id}: FAILED\n${(e.stdout ?? "").slice(-2500)}${e.stderr?.slice(-1500) ?? ""}${e.message.slice(0, 500)}`); }
    }
  }));
}

async function open(browser, server, id, query = "") {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } }), errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.goto(`${server.baseUrl}/reels/${id}/index.html?aspect=9:16&capture=1${query}`, { waitUntil: "networkidle" });
  await page.waitForFunction(() => window.READY === true, null, { timeout: 8000 }).catch(e => { throw new Error(errors.join("\n") || e.message); });
  return { page, errors };
}

const recording = id => ["mp3", "wav", "m4a"].map(x => at("reels", id, `voice.${x}`)).find(existsSync);

async function narration(browser, server, id) {
  const { page } = await open(browser, server, id);
  const lines = await page.evaluate(() => window.NARRATION ?? null);
  await page.close();
  return lines;
}

/** words.json (made from the recording) switches the page to the voice's timing, so it only exists in voice mode. */
async function timing(browser, server, id) {
  if (!VOICE) { rmSync(at("reels", id, "words.json"), { force: true }); return; }
  const lines = await narration(browser, server, id);
  if (!lines) throw new Error("--voice only works for narrate() reels");
  if (!recording(id)) throw new Error(`Save the recording as reels/${id}/voice.mp3 first`);
  await align(id, lines);
}

/** Times every scripted word against the recording. Skipped when words.json is still current. */
async function align(id, lines) {
  const voice = recording(id), out = at("reels", id, "words.json"), text = lines.join(" ");
  if (existsSync(out) && statSync(out).mtimeMs > statSync(voice).mtimeMs && JSON.parse(readFileSync(out, "utf8")).text === text) return;
  const script = path.join(TMP, `${id}-script.txt`);
  writeFileSync(script, text);
  const { stdout } = await run(await python(["faster_whisper", "faster-whisper"]), ["reels/align.py", voice, script, out], { PYTHONUTF8: "1" });
  console.log(`${id}: ${stdout.trim()}`);
}

async function script(ids, browser, server) {
  await each(ids, async id => {
    const lines = await narration(browser, server, id);
    if (!lines) throw new Error("not a narrate() reel");
    writeFileSync(at("reels", id, "voice.txt"), `${lines.join("\n\n")}\n`);
    console.log(`reels/${id}/voice.txt (${lines.join(" ").split(/\s+/).length} words)`);
  });
}

async function cover(browser, server, id, file) {
  const { page, errors } = await open(browser, server, id, "&cover=1");
  await page.evaluate(() => window.seekTo(0));
  await page.screenshot({ path: file });
  await page.close();
  if (errors.length) throw new Error(errors.join("\n"));
}

async function check(ids, browser, server) {
  const rows = new Map();
  await each(ids, async id => {
    await timing(browser, server, id);
    const file = n => path.join(TMP, `${id}-${String(n).padStart(2, "0")}.png`);
    await cover(browser, server, id, file(0));
    const { page, errors } = await open(browser, server, id);
    const lens = await page.evaluate(() => window.SCENE_LENGTHS);
    if (!lens) throw new Error("not a story() reel");
    let total = 0;
    const times = [0, ...lens.map(l => { const t = total+l*0.78; total += l; return t; }), Math.round(total*30)/30];
    for (const [i, t] of times.entries()) { await page.evaluate(x => window.seekTo(x), t); await page.screenshot({ path: file(i+1) }); }
    await page.close();
    if (errors.length) throw new Error([...new Set(errors)].join("\n"));
    const { stderr } = await ffmpeg("-i", file(1), "-i", file(times.length), "-lavfi", "psnr", "-f", "null", "-");
    const row = path.join(TMP, `row-${id}.png`);
    await ffmpeg("-start_number", "0", "-i", path.join(TMP, `${id}-%02d.png`), "-frames:v", "1", "-vf", `trim=end_frame=${times.length+1},scale=190:-1,tile=16x1`, row);
    rows.set(id, row);
    const seam = stderr.match(/average:(\S+)/)[1];
    console.log(`${id}: ${lens.length} scenes, ${total.toFixed(1)} s, loop ${seam === "inf" ? "exact" : `MISMATCH (PSNR ${seam})`}`);
  });
  const ok = ids.filter(id => rows.has(id));
  if (!ok.length) return;
  await ffmpeg(...ok.flatMap(id => ["-i", rows.get(id)]), ...(ok.length > 1 ? ["-filter_complex", `vstack=${ok.length}`] : []), path.join(TMP, "sheet.png"));
  console.log("tmp/reels/sheet.png (cover, first frame, each scene, last frame)");
}

async function loudness(file) {
  const { stderr } = await ffmpeg("-i", file, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-");
  const end = stderr.slice(stderr.lastIndexOf("Summary:"));
  return { lufs: +end.match(/I:\s+(\S+)/)[1], peak: +end.match(/Peak:\s+(\S+)/)[1] };
}

/** Reels that use a sound from foley.py get their effects track remade with it. */
async function foley(browser, server, id, mp4, bin) {
  const { page } = await open(browser, server, id);
  const { events, duration } = await page.evaluate(() => window.EXPLAINER_META);
  await page.close();
  const list = path.join(TMP, `${id}-events.json`), wav = path.join(TMP, `${id}-foley.wav`), mixed = at(outDir(id), `${id}.tmp.mp4`);
  writeFileSync(list, JSON.stringify(events));
  const { stdout } = await run(bin, ["reels/foley.py", list, String(duration), wav]);
  if (!stdout.includes("mixed")) return;
  await ffmpeg("-i", mp4, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", mixed);
  renameSync(mixed, mp4);
}

async function render(ids, browser, server) {
  const EXPLAINER_PYTHON = await python();
  await each(ids, async id => {
    const mp4 = at(outDir(id), `${id}.mp4`);
    mkdirSync(at(outDir(id)), { recursive: true });
    await timing(browser, server, id);
    await run(process.execPath, ["core/build-film.mjs", `reels/${id}/index.html`, "--aspect", "9:16", "--bgm", "none", "--no-voice", "--out", `${outDir(id)}/${id}.mp4`], { EXPLAINER_PYTHON });
    await foley(browser, server, id, mp4, EXPLAINER_PYTHON);
    await cover(browser, server, id, path.join(TMP, `${id}-cover.png`));
    copyFileSync(path.join(TMP, `${id}-cover.png`), at(outDir(id), `${id}-cover.png`));
    if (VOICE) {
      // Effects sit under the voice and dip while it speaks.
      const mixed = at(outDir(id), `${id}.tmp.mp4`);
      await ffmpeg("-i", mp4, "-i", recording(id), "-filter_complex",
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-2,aresample=48000,apad,asplit[voice][key];" +
        "[0:a]aresample=48000,volume=-9dB[fx];[fx][key]sidechaincompress=threshold=0.03:ratio=4:attack=10:release=250[low];" +
        "[low][voice]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.8:level=false[out]",
        "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", mixed);
      renameSync(mixed, mp4);
    }
    let sound = await loudness(mp4);
    if (sound.peak > -0.5) {
      const fixed = at(outDir(id), `${id}.tmp.mp4`);
      await ffmpeg("-i", mp4, "-c:v", "copy", "-af", "aresample=192000,alimiter=limit=0.7:level=false:attack=1:release=60,aresample=48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", fixed);
      renameSync(fixed, mp4);
      sound = await loudness(mp4);
    }
    const { stdout } = await run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4]);
    await ffmpeg("-i", mp4, "-vf", `fps=12/${stdout.trim()},scale=200:-1,tile=12x1`, "-frames:v", "1", path.join(TMP, `${id}-final.png`));
    const ig = at("reels", id, "ig.txt"), tags = existsSync(ig) ? readFileSync(ig, "utf8").match(/#\w+/g)?.length ?? 0 : null;
    console.log(`${id}: ${(+stdout).toFixed(1)} s, ${sound.lufs} LUFS, peak ${sound.peak} dB${sound.peak > 0 ? " TOO HIGH" : ""}, ${tags === null ? "ig.txt MISSING" : `${tags} hashtags`}, frames tmp/reels/${id}-final.png`);
  });
}

const args = process.argv.slice(2), TO = args.find(a => a.startsWith("--to="))?.slice(5), outDir = id => TO || `reels/${id}`, VOICE = args.includes("--voice");
const [mode, ...ids] = args.filter(a => !a.startsWith("--")), job = { check, render, script }[mode];
const missing = ids.filter(id => !existsSync(at("reels", id, "index.html")));
if (!job || !ids.length || missing.length) {
  console.error(missing.length ? `No such reel: ${missing.join(", ")}` : "Usage: node reels/make.mjs script|check|render <id...> [--voice]");
  process.exit(1);
}
mkdirSync(TMP, { recursive: true });
const browser = await launchHeadlessBrowser(), server = await startStaticServer({ rootDir: REPO_ROOT });
try { await job(ids, browser, server); } finally { await browser.close(); await server.close(); }
