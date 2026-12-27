#!/usr/bin/env python3
"""Template episode: counting dots, 1 -> 10,000.

Copy this file, rename it for your topic, and edit TITLE / HOOK /
CAPTIONS / draw_subject(). The pattern is the point: a deterministic
frame(t) that draws one 1080x1920 frame, a huge hook in the first
2.6 seconds, captions in a card, motion from frame one.

Facts used here: none beyond counting. When your episode states a
number or claim, verify it against a source and cite it in this
docstring before rendering.

Run:
    python template_episode.py --preview      # contact sheet PNG
    python template_episode.py                # full MP4 with music
    python template_episode.py --narration voice.mp3
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw

from engine import (caption_box, clamp, contact_sheet, encode,
                    ensure_music, font, hook_text, lerp, smooth, text_c)

W, H, FPS, DUR = 1080, 1920, 30, 20.0

TITLE = "HOW BIG IS 10,000?"
HOOK = ["THIS IS 1 DOT.", "NOW WATCH 10,000"]
CTA = "FOLLOW FOR MORE SCALE"
CAPTIONS = [
    (0.0, 3.4, ["ONE DOT.", "EASY TO PICTURE"]),
    (3.4, 7.4, ["NOW 100 OF THEM"]),
    (7.4, 11.4, ["1,000 DOTS"]),
    (11.4, 15.8, ["AND THIS IS 10,000"]),
    (15.8, 20.0, ["STILL SMALLER THAN", "YOUR FOLLOWER GOAL"]),
]

# (start_time, end_time, dot_count) — count eases between stages.
STAGES = [(0.0, 3.4, 1), (3.4, 7.4, 100), (7.4, 11.4, 1000),
          (11.4, 15.8, 10000), (15.8, 20.0, 10000)]


def dot_count(t):
    prev = 1
    for t0, t1, n in STAGES:
        if t < t0:
            return prev
        if t0 <= t < t1:
            k = smooth((t - t0) / min(1.2, t1 - t0))
            return max(1, int(round(math.exp(lerp(math.log(prev),
                                                  math.log(n), k)))))
        prev = n
    return STAGES[-1][2]


def draw_subject(d, t):
    """Replace this with your scene. Keep the subject big and moving."""
    n = dot_count(t)
    cols = max(1, math.ceil(math.sqrt(n * 0.72)))
    rows = math.ceil(n / cols)
    box_w, box_h = W - 140, 880
    cell = min(box_w / cols, box_h / rows)
    r = max(2.0, cell * 0.36)
    x0 = (W - cell * cols) / 2 + cell / 2
    y0 = 560 + (box_h - cell * rows) / 2 + cell / 2
    for i in range(n):
        cx = x0 + (i % cols) * cell
        cy = y0 + (i // cols) * cell
        pulse = 1 + 0.12 * math.sin(t * 3 + i * 0.01)
        rr = r * pulse if n <= 100 else r
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  fill=(255, 196, 64))
    if t >= 2.6:  # keep the counter clear of the hook text
        label = "1 DOT" if n == 1 else f"{n:,} DOTS"
        text_c(d, (W / 2, 470), label, font(88), fill=(255, 214, 92))


def frame(t):
    img = Image.new("RGB", (W, H), (8, 14, 34))
    d = ImageDraw.Draw(img, "RGBA")
    draw_subject(d, t)
    if t < 2.6:
        hook_text(d, HOOK, W,
                  alpha=int(255 * clamp((2.6 - t) / 0.4)))
    text_c(d, (W / 2, 92), TITLE, font(46), stroke=4)
    d.rectangle([0, 0, W * t / DUR, 10], fill=(255, 196, 64))
    for t0, t1, lines in CAPTIONS:
        if t0 <= t < t1:
            caption_box(d, lines, W, H - 430)
            break
    if t >= DUR - 2.2:
        text_c(d, (W / 2, H - 250), CTA, font(44),
               fill=(255, 214, 92), stroke=4)
    return img


def main():
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="output/template_episode.mp4")
    ap.add_argument("--narration", help="optional voice-over audio file")
    ap.add_argument("--music", help="music file (default: synthesized)")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--preview", action="store_true",
                    help="only render a contact sheet PNG")
    args = ap.parse_args()

    if args.preview:
        contact_sheet(frame, (0.4, 4.5, 8.5, 12.5, 16.0, 19.2),
                      "output/template_episode_preview.png")
        return
    music = None
    if not args.no_music:
        music = args.music or ensure_music("output/music.wav")
    encode(frame, args.out, DUR, fps=args.fps, width=W, height=H,
           narration=args.narration, music=music)


if __name__ == "__main__":
    main()
