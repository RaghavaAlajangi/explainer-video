---
name: reel
description: Turn a story script or idea into a finished Instagram reel in this repo's house format (high-contrast white and red stickman on near-black, hand-lettered captions, sound effects only, 9:16, seamless loop). Use whenever the user gives a story script, idea or topic and wants a reel or video, unless they ask for a different style.
---

# Reel

Input: a story script, or a file of several. Output for each one:

- `out/<id>.mp4`
- `out/<id>-cover.png`
- `reels/<id>/ig.txt`, caption and hashtags only, ready to paste

This format is already agreed. Don't brainstorm, propose styles, or use the
explainer-video workflow. If the user gives only a topic, write the script
yourself and carry on. Ask only if the script can't be understood.

## Fixed format

- 1080x1920, 30 fps, about 25 to 35 seconds, 9 to 12 scenes of 2 to 4.6 seconds.
- Near-black background, white ink, glowing red accent (the page is called redink.logic), grey for background
  things. Pink only for strain (tired eyes, flushed face). In code the page is `slate`.
- `gold` is a highlight for what shines: light, money, prizes, the thing being chosen. One or two
  moments a reel, never in captions, never more of it than red.
- Text on a red-filled or gold-filled shape is `dark`, never white.
- Sound effects only. No music, no voice. It must make sense on mute.
- The last frame wipes into the first, so it loops.
- Deadpan. The drawing carries the joke; the caption stays plain.

## 1. Script to scenes

- Scene 1 is the hook: readable at once, 3 to 3.8 seconds.
- One idea per scene. Escalate, then turn. The final scene is the punchline,
  with one small extra visual joke, and gets 3.2 to 4.6 seconds.
- Keep the user's wording. Shorten only what can't be read in time, and tell them what changed.
- Captions: capitals, `/` for a line break, a leading `*` for the red line.
  Aim for 20 characters a line; 4 lines at most.
- Lettering has A-Z, 0-9 and `. , ' " ? & …` only. No `!`, `:`, `-` or `$`: a missing glyph crashes the page.
- Facts: don't overclaim. Prefer "described" to "invented the first", and follow any accuracy notes in the script.
- Look at the existing `reels/` folders. If a new one is close to an old one, stage it differently and say so.

## 2. Write the scenes

Read `reels/story.js` and `reels/reel.js` for the props and `man()` options, and
`reels/sunk-cost-movie/index.html` as the quality bar. Reuse props before drawing new ones.
Pick a short kebab-case id, then:

```bash
python reels/page.py <id> "<Title>" <<'E'
import { story, man, floorLine, ease, hits } from "/reels/story.js";

story({
  id: "<id>", title: "<Title>",
  cover: { scene: 0, u: 2.4, text: "SHORT HOOK./*RED LINE." },
  scenes: [
    { len: 3.4, text: "PLAIN LINE/*RED LINE.", sfx: [[0.5, "pop", 0.7]],
      draw(u) { floorLine(); man(540, 1590, 1.2, { look: 0.6*ease(u, 0.4, 0.6) }); } }
  ]
});
E
```

- `u` is seconds into the scene. `cont: true` keeps the same set with no cut.
- Captions sit above y 560. Keep art between y 620 and 1600; nothing may cross the caption.
- Something must move in every scene. Vary the framing: close-up, crowd, dark room, object only.
- Scene 1 must also draw correctly for slightly negative `u`: the closing wipe shows it early.
- Draw only from `u`. Never use `Math.random()` or `Date.now()`.
- Cover: `scene` is the scene's index, from 0. Pick the strongest frame, and keep it inside
  y 240 to 1680, which survives the profile grid crop.
- Sounds: paper_flip, marker, whoosh, pop, click, keystroke, riser, sub_drop, chime,
  radar_ping, data_tick, glitch, shutter, stamp. Put each one on a visible action.

## 3. Caption file

`reels/<id>/ig.txt`: lowercase and deadpan, one or two short lines that add to the
joke instead of repeating it, then exactly 5 hashtags. Name the real concept if there is one.

## 4. Check, render, look

```bash
node reels/make.mjs check <id...>    # quick stills
node reels/make.mjs render <id...>   # about 2 minutes each, four at a time; run in the background
```

After `check`, open `tmp/reels/sheet.png` and fix anything overlapping the caption, cut off,
hidden or unclear. The loop must say "exact". Repeat until clean, then render.
The render runs the text layout check and fails if text overlaps or leaves the frame.
Afterwards open each `tmp/reels/<id>-final.png`: motion between scenes can still cross a caption.

## 5. Hand over

A table linking each video, cover and caption, then any wording you changed and any older reel it
resembles. Say that you can't hear the audio. If `reels/posting-plan.md` exists, offer to add
the reel to it. Don't commit unless asked.
