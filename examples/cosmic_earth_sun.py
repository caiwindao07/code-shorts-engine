#!/usr/bin/env python3
"""Earth vs the Sun: a code-rendered size comparison.

Earth shrinks away as the Sun is revealed, a row of 109 Earths crosses
its face, and a counter climbs to 1.3 million. Facts: the Sun is about
109 Earths wide and roughly 1.3 million Earths fit inside by volume
(NASA fact-sheet figures). 20 seconds, 1080x1920.

Run:
    python examples/cosmic_earth_sun.py
    python examples/cosmic_earth_sun.py --narration voice.mp3
    python examples/cosmic_earth_sun.py --preview
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from PIL import Image, ImageDraw

from code_shorts.common import (caption_box, clamp, contact_sheet, encode,
                                font, lerp, smooth, text_c)
from code_shorts.music import ensure_music

W, H, FPS, DUR = 1080, 1920, 30, 20.0

STARS = [(random.Random(i).uniform(0, W), random.Random(i+999).uniform(0, H),
          random.Random(i+55).uniform(1, 3.4)) for i in range(260)]

def earth(d, cx, cy, r):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(38,110,200),
              outline=(170,220,255), width=max(2, int(r*0.03)))
    rng = random.Random(4)
    for i in range(7):
        a = rng.uniform(0, 6.28); dist = rng.uniform(0, r*0.62)
        x, y = cx+dist*math.cos(a), cy+dist*math.sin(a)
        rr = r*rng.uniform(0.16, 0.34)
        d.ellipse([x-rr, y-rr*0.7, x+rr, y+rr*0.7], fill=(64,168,96))
    d.ellipse([cx-r*0.42, cy-r*0.95, cx+r*0.42, cy-r*0.55], fill=(240,248,255))

def sun(d, cx, cy, r, t):
    for k in range(6, 0, -1):
        rr = r*(1+0.05*k) + 6*math.sin(t*2+k)
        d.ellipse([cx-rr, cy-rr, cx+rr, cy+rr],
                  fill=(255,140,30,16))
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255,176,32),
              outline=(255,226,150), width=5)
    rng = random.Random(8)
    for i in range(26):
        a = rng.uniform(0, 6.28); dist = rng.uniform(0, r*0.85)
        x, y = cx+dist*math.cos(a), cy+dist*math.sin(a)
        rr = r*rng.uniform(0.05, 0.16)
        d.ellipse([x-rr, y-rr*0.75, x+rr, y+rr*0.75],
                  fill=(255,140,26,120) if i % 2 else (255,214,92,120))

CAPTIONS = [
    (0.0, 3.4, ["THIS IS EARTH.", "NOW WATCH IT DISAPPEAR"]),
    (3.4, 7.6, ["THE SUN IS 109 EARTHS WIDE"]),
    (7.6, 11.4, ["109 EARTHS IN A LINE", "ONLY CROSS ITS FACE"]),
    (11.4, 15.6, ["ABOUT 1.3 MILLION EARTHS", "FIT INSIDE BY VOLUME"]),
    (15.6, 20.0, ["AND THE SUN IS JUST", "AN AVERAGE STAR"]),
]

def frame(t):
    top = np.array([4, 8, 30]); bot = np.array([10, 16, 48])
    grad = np.linspace(0, 1, H)[:, None, None]
    arr = (top*(1-grad)+bot*grad).astype(np.uint8)
    img = Image.fromarray(np.repeat(arr, W, axis=1)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    for i, (x, y, r) in enumerate(STARS):
        tw = 0.55+0.45*math.sin(t*2+i)
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255,255,255,int(200*tw)))
    cx, cy = W/2, H*0.42
    zoom = smooth((t-2.2)/4.6)          # Earth shrinks, Sun revealed
    earth_r = lerp(320, 7, zoom)
    sun_r = lerp(340, 372, zoom)
    if zoom > 0.02:
        sun(d, cx, cy, sun_r, t)
    # row of Earths across the Sun
    row = smooth((t-7.4)/2.6)
    if row > 0:
        n = int(109*row)
        for i in range(n):
            x = cx-sun_r+ (2*sun_r)*(i+0.5)/109
            earth(d, x, cy, max(4.2, sun_r/109*0.92))
    # hero Earth (front, shrinking to a dot at Sun edge)
    if t < 11.4:
        ex = lerp(cx, cx-sun_r+14, zoom)
        earth(d, ex, cy, max(6, earth_r))
        if earth_r > 60:
            text_c(d, (cx, cy+earth_r+72), "EARTH", font(64))
    if zoom > 0.55 and t < 15.6:
        text_c(d, (cx, cy-sun_r-66), "THE SUN", font(72),
               fill=(255,214,92))
    # counter
    a = smooth((t-11.6)/1.4)
    if a > 0 and t < 17.5:
        val = int(1300000*a)
        text_c(d, (cx, cy+sun_r+96), f"{val:,} EARTHS", font(84),
               fill=(255,214,92))
    # header/progress
    text_c(d, (W/2, 92), "EARTH VS THE SUN", font(46), stroke=4)
    d.rectangle([0, 0, W*t/DUR, 10], fill=(255,176,32))
    for t0, t1, lines in CAPTIONS:
        if t0 <= t < t1:
            caption_box(d, lines, W, H - 430,
                        fill=(4, 10, 30, 232), outline=(255, 176, 32, 255))
            break
    if t >= 17.6:
        text_c(d, (W/2, H-250), "FOLLOW TO FEEL SMALL",
               font(44), fill=(255,214,92), stroke=4)
    return img.convert("RGB")


def main():
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="output/cosmic_earth_sun.mp4")
    ap.add_argument("--narration", help="optional voice-over audio file")
    ap.add_argument("--music", help="music file (default: synthesized)")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--preview", action="store_true",
                    help="only render a contact sheet PNG")
    args = ap.parse_args()

    if args.preview:
        contact_sheet(frame, (0.4, 4.5, 8.5, 12.5, 16.0, 19.2),
                      "output/cosmic_earth_sun_preview.png")
        return
    music = None
    if not args.no_music:
        music = args.music or ensure_music("output/music.wav")
    encode(frame, args.out, DUR, fps=args.fps, width=W, height=H,
           narration=args.narration, music=music)


if __name__ == "__main__":
    main()
