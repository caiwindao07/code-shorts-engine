---
name: code-shorts
description: Render vertical short videos (YouTube Shorts, TikTok, Reels) entirely with code — Pillow frames piped into ffmpeg by default, optional Three.js path for 3D episodes, synthesized music, no editor, no stock footage, no AI video quota. Use when the user asks to make a faceless short, a map story, a size/scale comparison, a voxel or blocky build timelapse, a 3D globe/planet short, a counting/data visualization short, or a batch/queue of daily short episodes.
license: MIT
compatibility: Requires Python 3.10+, Pillow, numpy, and ffmpeg on PATH. The optional Three.js path also needs Node and a headless Chrome.
---

# Code Shorts

Make one episode = one Python `frame(t)` function that draws a
1080×1920 frame. Frames pipe straight into ffmpeg; music is
synthesized from scratch. Nothing is downloaded and no AI video
quota is spent, so a week of episodes can render unattended.

## Setup (once per project)

```bash
python3 -c "import PIL, numpy" || pip install Pillow numpy
ffmpeg -version   # must exist; tell the user to install it if missing
```

The bundled engine is `scripts/engine.py` next to this file. Copy it
into the user's project (or import it by path) — do not rewrite the
encoder, hook text, caption box, or music synth from scratch.

## Workflow

1. **Verify the facts first.** Every number, label, and claim in the
   captions gets checked against a source before rendering. A wrong
   fact in a daily queue repeats daily. Keep the source in a comment
   at the top of the episode script.
2. **Start from the template.** Copy `scripts/template_episode.py`
   to the project, rename it for the topic, and edit the constants
   and the `draw_subject()` function. For richer scenes, adapt the
   pattern: deterministic drawing from `t` only, no randomness
   without a fixed seed, motion from frame one.
3. **Preview before encoding.** Run with `--preview` and actually
   look at the contact sheet. Check the first frame and the ~1s
   frame at phone size (see hook rules below). Fix the opening
   before rendering the full video.
4. **Render.** `python episode.py --out output/episode.mp4`, adding
   `--narration voice.mp3` when the user has a voice-over. Music is
   synthesized automatically; `--no-music` disables it.
5. **Verify the output.** Confirm the MP4 exists, is 1080×1920,
   20–28s, and has an audio track (`ffprobe`). Report the real
   duration and file size, not the intended ones.
6. **Queue, if asked.** Episodes are data: keep a manifest
   (channel, title, publish date/time with timezone, file, status)
   and render the whole batch in one run. Read
   `references/format-rules.md` before building a queue.

## Choosing the renderer

Pillow is the default: light, deterministic, runs anywhere, right
for data, counting, flat maps, and caption-led episodes. For
genuinely 3D episodes — voxel builds the camera orbits, rotating
planets, a globe that spins to the story's location — use the
optional Three.js path in `references/threejs-episodes.md`: same
deterministic `frame(t)` contract, headless Chrome captures each
frame, hook/captions still composited with this skill's Pillow
helpers. If WebGL or the headless browser fails, fall back to the
Pillow version instead of blocking the queue.

## Hook rules (learned from real channel analytics)

These decide whether anyone stays past the swipe:

- **First 2 seconds:** the subject fills ≥60% of the frame, huge
  hook text (≤6 words) in the upper third via `hook_text()`, and
  something already moving. An empty opening with a small subject
  and no label can send stayed-to-watch from ~50% to ~7%.
- **Start close, then reveal.** Open zoomed in on the subject, pull
  back to the wide scene once the viewer knows what they are
  looking at, keep the hook on screen through the reveal.
- **One idea, payoff early,** 20–28 seconds, follow CTA in the
  last 2 seconds. Captions in `caption_box()` near the bottom,
  clear of platform UI.
- If an episode underperforms, read stayed-to-watch before views:
  low stayed share means the opening failed, not the topic.

## Guardrails

- Draw original assets with code. A blocky voxel style is a genre;
  a named game's textures, characters, maps, or footage belong to
  its owner — never copy them in.
- If narration or visuals are synthetic/AI-generated, remind the
  user to make the platform's AI/synthetic-content disclosure on
  upload.
- Never promise revenue or views. A first spike is not a trend,
  and monetization thresholds (subscribers, watch hours/views)
  gate any income.
- Keep account country and identity details truthful; English
  content reaches an international audience on its own.

## Files

- `scripts/engine.py` — standalone engine: easing/color helpers,
  font lookup, `hook_text()`, `caption_box()`, `encode()`,
  `contact_sheet()`, `ensure_music()`.
- `scripts/template_episode.py` — working counting-dots episode to
  copy and edit; accepts `--out`, `--narration`, `--music`,
  `--no-music`, `--fps`, `--preview`.
- `references/format-rules.md` — hook checklist, queue manifest,
  publishing and analytics rules.
- `references/threejs-episodes.md` — optional 3D path: when to
  choose Three.js over Pillow, deterministic headless capture,
  performance rules, scene recipes, fallback.
