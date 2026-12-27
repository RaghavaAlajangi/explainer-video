---
name: reel
description: Turn a story script or idea into a finished Instagram reel in this repo's house format (high-contrast white and red stickman on near-black, small centred scenes, captions that appear word by word, sound effects only, 9:16, seamless loop). `/reel voice` adds the user's ElevenLabs voiceover. Use whenever the user gives a story script, idea or topic and wants a reel or video, or wants a voice on one, unless they ask for a different style.
---

# Reel

Input: a story script, or a file of several. Output for each one:

- `out/<id>/<id>.mp4`
- `out/<id>/<id>-cover.png`
- `out/<id>/ig.txt`, caption and hashtags only, ready to paste

`<id>` is the folder name, which starts with the posting date: `2027-01-25-the-panic-sell`.
`reels/` holds only the shared scripts: never put a reel's files there. Git tracks `index.html`, `ig.txt` and
`voice.txt`, and ignores the video, cover and recording.

**Silent is the default**: sound effects only, no voice, one round, straight to the finished video.
Don't offer or prepare a voiceover. Voice is a switch: only when the user types `/reel voice ...`
or asks for a voice in words, follow "Voice switch" below as well. It applies to that request only.

This format is already agreed. Don't brainstorm, propose styles, or use the
explainer-video workflow. If the user gives only a topic, write the script
yourself and carry on. Ask only if the script can't be understood.

## Fixed format

- 1080x1920, 30 fps, about 25 to 35 seconds, 7 to 12 scenes.
- Small and centred: the scene fills the middle, captions sit just above it, the lower third stays empty.
- Sound effects only. No music, and no voice unless switched on. It must make sense on mute.
- Near-black background, white ink, glowing red accent (the page is called redink.logic), grey for background
  things. Pink only for strain (tired eyes, flushed face). In code the page is `slate`.
- White, red and yellow are the page's three colours, and **every reel uses all three**. Yellow is `gold` in code.
  It marks what shines: light, money, prizes, the thing being chosen. Give it one or two clear moments a reel,
  at least one of them on screen for a second or more. Never in captions, never more of it than red.
  This holds for wordless reels too, and when a script says only one thing is red: that limits red, not yellow.
  Only leave yellow out if the user asks for that.
- Text on a red-filled or gold-filled shape is `dark`, never white.
- The last frame wipes into the first, so it loops.
- Deadpan. The drawing carries the joke; the caption stays plain.

## 1. Script to scenes

- Scene 1 is the hook: it must land in the first 3 seconds.
- One idea per scene. Escalate, then turn. The final scene is the punchline,
  with one small extra visual joke.
- `say` is the caption, written as normal sentences that also sound right read aloud, so a voice can be added later.
  `*red words*` marks the red part, `|` starts a new caption in the same scene.
  Up to about 12 words a caption: three lines at most, longer throws an error.
- 50 to 70 words make 25 to 35 seconds. Short sentences: the pauses carry the deadpan.
- Keep the user's wording. Shorten only what runs too long, and tell them what changed.
- Lettering has A-Z, 0-9 and `. , ' " ? ! : - & $ % …`. Anything else is dropped from the caption.
- Facts: don't overclaim. Prefer "described" to "invented the first", and follow any accuracy notes in the script.
- Look at the existing reel folders in `out/`. If a new one is close to an old one, stage it differently and say so.

## 2. Write the scenes

Read `reels/narrate.js`, `reels/story.js` and `reels/reel.js` for the props and `man()` options, and
`out/2027-01-16-why-we-keep-boxes/index.html` as the quality bar. Reuse props before drawing new ones.
Pick a short kebab-case name without a date, then run this. It creates the folder with the first free posting
date in front and prints the folder name. Use that printed name as `<id>` everywhere else:

```bash
python reels/page.py <name> "<Title>" <<'E'
import { narrate, man, floorLine, ease } from "/reels/narrate.js";

narrate({
  id: "<name>", title: "<Title>",
  cover: { scene: 0, u: 2, text: "SHORT HOOK./*RED LINE." },
  scenes: [
    { say: "You bought *a plant.*", sfx: [["plant.", "pop", 0.7]],
      draw(u, { len, at }) { floorLine(); man(540, 1590, 1.2, { look: 0.6*ease(u, at("plant."), at("plant.")+0.2) }); } }
  ]
});
E
```

- `u` is seconds into the scene. `cont: true` keeps the same set with no cut.
- The words set every scene's length, so never write one. `len` is that length, and `at("word")` is when
  the word appears. Put each reveal and sound on its word, not on a fixed second. If a word comes
  twice in a scene, `at` means the first.
- Draw on the usual set: floor at y 1592, art between y 620 and 1600, x 0 to 1080. It is then shrunk to
  the middle of the page, so off-screen means x below -270 or above 1350.
- Dark rooms use `night()`. Never fill a page-sized rectangle, its edges would show.
- Something must move in every scene. Vary the framing: close-up, crowd, dark room, object only.
- Scene 1 must also draw correctly for slightly negative `u`: the closing wipe shows it early.
- Draw only from `u`, `len` and `at`. Never use `Math.random()` or `Date.now()`.
- Cover: `scene` is the scene's index, from 0. `u` is a second or a word from `say`. Pick the strongest frame.
  `text` uses `/` for a line break and a leading `*` for the red line.
- Sounds: paper_flip, marker, whoosh, pop, click, keystroke, riser, sub_drop, chime,
  radar_ping, data_tick, glitch, shutter, stamp, plus birds, sip, ahh, scratch, slowmo, ringing, crash, dun,
  dun_low, clang, tom, torch, plink, choir, creak, exhale, slide_down, squeak from `reels/foley.py`.
  Put each one on a visible action. If a script needs another, add a function there.
- No words at all, when the script says so: use `story({ small: true, ... })` with a `len` per scene. Give only
  scene 1 a `text`: a short heading that names the topic. As in `out/2027-01-22-the-heavy-crown/index.html`. Check several moments of each scene, since no caption explains it.

## 3. Caption file

`out/<id>/ig.txt`: lowercase and deadpan, one or two short lines that add to the
joke instead of repeating it, then exactly 5 hashtags. Name the real concept if there is one.

## 4. Check, render, look

```bash
node reels/make.mjs check <id...>    # quick stills
node reels/make.mjs render <id...>   # about 1 to 2 minutes each, four at a time; run in the background
```

After `check`, open `tmp/reels/sheet.png` and fix anything cut off, hidden or unclear, a reel with no yellow, or a caption
touching the scene. The loop must say "exact". Repeat until clean, then render.
The render runs the text layout check and fails if text overlaps or leaves the frame.
Afterwards open each `tmp/reels/<id>-final.png`: motion between scenes can still cross a caption.

## 5. Hand over

A table linking each video, cover and caption, then any wording you changed and any older reel it
resembles. Say that you can't hear the audio. Don't commit unless asked.

Add the reel to `out/posting-plan.md` on the date in its folder name, without asking: the table row, its own
section and the results row, like the others. Tell the user the date.

If the date changes, or an old reel without one gets one, rename the folder, the video and the cover, and update the paths in the plan. The `id` in `index.html` stays undated.

## Voice switch (`/reel voice <script, idea or existing id>`)

Works on a new script or on any existing reel made with `narrate()`. The first 22 reels use the older
`story()` and can't take a voice unless they are rewritten; say so if asked.

1. Write and `check` the scenes as above (skip for an existing reel). Then run
   `node reels/make.mjs script <id>`, give the user the text of `out/<id>/voice.txt`, ask them to save
   the ElevenLabs download as `out/<id>/voice.mp3`, and stop. If that file is already there, go on.
2. Run `check` and then `render` with `--voice`. Every word is timed to the recording on this computer,
   so scenes may need adjusting to the real pace. If too little of the script is heard, the
   recording and the script don't match. If `say` changes, the voice must be recorded again.

`--voice` replaces `out/<id>/<id>.mp4`; running without it makes the silent version again.
Never commit a recording without asking: the repo may be public.
