#!/usr/bin/env python3
"""Voxel house timelapse: an original code-drawn blocky island.

A blocky character mines, then builds a house block by block while the
camera orbits and the sun sets. Every block, color and texture is drawn
by this code -- no game assets are used. 20 seconds, 1080x1920.

Run:
    python examples/voxel_house.py                  # music only
    python examples/voxel_house.py --narration voice.mp3
    python examples/voxel_house.py --preview        # contact sheet only
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from PIL import Image, ImageDraw

from code_shorts.common import (clamp, contact_sheet, encode, font, hook_text,
                                lerp, mixc, shade, smooth, text_c)
from code_shorts.music import ensure_music

W, H, FPS, DUR = 1080, 1920, 30, 20.0

# ---------- world ----------
rng = random.Random(42)
COLS = []   # (x,y,height,kind)
R = 7
for x in range(-R,R+1):
    for y in range(-R,R+1):
        d = math.hypot(x*0.92,y)
        if d > R+0.4: continue
        h = max(1, round(3.2 - d*0.42 + rng.uniform(-0.5,0.9)))
        if x<-3 and y<-3: h += 2          # mountain corner
        if x<-4 and y<-4: h += 2
        kind = "grass"
        if d > R-1.2: kind = "sand"
        if h >= 5: kind = "rock"
        if h >= 8: kind = "snow"
        COLS.append((x,y,h,kind))
TOP = {(x,y):h for x,y,h,k in COLS}
TREES = [(-2,3),(3,-4),(5,2),(-5,1),(-1,5)]
# house footprint center (1,-1), 4x3, walls 3 high
HX, HY = 0, -2
HOUSE = []  # (x,y,z,kind,order)
order = 0
for z in range(3):
    ring = [(HX+i,HY) for i in range(4)]+[(HX+3,HY+1),(HX+3,HY+2)]+[(HX+i,HY+2) for i in range(3,-1,-1)]+[(HX,HY+1)]
    for (x,y) in ring:
        if z<2 and (x,y)==(HX+3,HY+1): continue        # door gap (+x wall, camera-facing)
        kind = "glass" if (z==1 and (x,y) in [(HX+3,HY),(HX+3,HY+2),(HX+1,HY+2)]) else "plank"
        HOUSE.append((x,y,z,kind,order)); order+=1
for i in range(-1,5):                                # roof slabs
    for j in range(-1,4):
        z = 3 + (1 if j in (0,1) else 0)
        HOUSE.append((HX+i,HY+j,z,"roof",order)); order+=1
HOUSE.sort(key=lambda b:b[4])
for i,b in enumerate(HOUSE): HOUSE[i]=(b[0],b[1],b[2],b[3],i)
N_HOUSE = len(HOUSE)
BASE_Z = TOP.get((HX+1,HY+1),2)

COLORS = {
 "grass":(94,184,74),"sand":(232,214,150),"rock":(128,132,140),"snow":(240,246,250),
 "dirt":(138,96,58),"trunk":(110,76,44),"leaf":(52,148,62),"plank":(196,152,96),
 "roof":(178,74,54),"glass":(150,214,240),"stone":(150,152,158),
}
CAPTIONS = [
 ["I BUILT THIS TINY","VOXEL ISLAND"],
 ["FIRST, I MINED","THE BLOCKS BY HAND"],
 ["THEN THE WALLS WENT UP,","BLOCK BY BLOCK"],
 ["A ROOF, A DOOR, AND","WARM WINDOWS"],
 ["ONE SMALL HOUSE,","ONE PERFECT VIEW"],
]

def sky(t):
    k = smooth((t-13.5)/4.5)                       # sunset blend
    top = mixc((64,164,235),(58,52,120),k); bot = mixc((178,228,250),(250,150,80),k)
    grad = np.linspace(0,1,H)[:,None,None]
    arr = (np.array(top)*(1-grad)+np.array(bot)*grad).astype(np.uint8)
    img = Image.fromarray(np.repeat(arr,W,axis=1)).convert("RGBA")
    d = ImageDraw.Draw(img,"RGBA")
    # sun descending
    sx, sy = 820, lerp(300,1050,smooth(t/18))
    for r,a in ((150,40),(110,60),(78,255)):
        d.ellipse([sx-r,sy-r,sx+r,sy+r],fill=(255,214,110,a))
    # blocky clouds
    crng = random.Random(9)
    for i in range(5):
        cx = (crng.uniform(0,W)+t*(14+i*4))%(W+360)-180; cy = 180+i*150
        for j in range(4):
            w2 = 90-j*14
            d.rectangle([cx+j*52,cy+ (j%2)*16,cx+j*52+w2,cy+44+(j%2)*16],
                        fill=(255,255,255,120))
    return img,d

class Cam:
    def __init__(self,t):
        # hook: close on character, zoom out; then slow orbit; final push-in
        if t < 2.6:
            k = smooth(t/2.6); self.scale = lerp(102,62,k); self.az = lerp(-0.9,-0.55,k)
            self.cx = lerp(360,540,k); self.cy = lerp(1120,900,k)
        elif t < 15:
            k = (t-2.6)/12.4; self.scale = 62+6*math.sin(k*math.pi)
            self.az = -0.55 + k*0.85; self.cx=540; self.cy=900
        else:
            k = smooth((t-15)/5); self.scale = lerp(62,84,k)
            self.az = 0.30+k*0.25; self.cx=540; self.cy=lerp(900,960,k)
        self.cos, self.sin = math.cos(self.az), math.sin(self.az)
    def proj(self,x,y,z):
        xr = x*self.cos - y*self.sin; yr = x*self.sin + y*self.cos
        sx = self.cx + (xr-yr)*0.866*self.scale
        sy = self.cy + ((xr+yr)*0.5 - z)*self.scale
        return sx,sy, xr+yr

def cube(d,cam,x,y,z,sx=1,sy=1,sz=1,color=(200,200,200),side=None,glow=0):
    # 8 corners, draw 3 visible faces (top, +x side, +y side in rotated space approx via depth)
    pts = {}
    for dx in (0,sx):
        for dy in (0,sy):
            for dz in (0,sz):
                pts[(dx,dy,dz)] = cam.proj(x+dx,y+dy,z+dz)
    def face(keys,k):
        poly = [(pts[k2][0],pts[k2][1]) for k2 in keys]
        c = shade(color,k)
        if glow: c = mixc(c,(255,196,80),glow)
        d.polygon(poly,fill=c+(255,))
        d.line(poly+[poly[0]],fill=shade(color,k*0.72)+(255,),width=2)
    sc = side or color
    face([(sx,0,0),(sx,sy,0),(sx,sy,sz),(sx,0,sz)],0.78)   # right
    face([(0,sy,0),(sx,sy,0),(sx,sy,sz),(0,sy,sz)],0.60)   # left/front
    # top with checker texture dots
    face([(0,0,sz),(sx,0,sz),(sx,sy,sz),(0,sy,sz)],1.0)

def draw_world(d,cam,t):
    items = []  # (depth, fn)
    sunset = smooth((t-13.5)/4.5)
    # water
    wpts = [cam.proj(x,y,0.15) for x,y in [(-34,-34),(34,-34),(34,34),(-34,34)]]
    d.polygon([(p[0],p[1]) for p in wpts],fill=mixc((42,140,205),(70,90,170),sunset)+(235,))
    srng = random.Random(int(t*2))
    for i in range(46):
        x,y = srng.uniform(-10,10), srng.uniform(-10,10)
        if math.hypot(x,y) < 7.6: continue
        p = cam.proj(x,y,0.16); l = srng.uniform(14,40)
        d.line([(p[0]-l,p[1]),(p[0]+l,p[1])],fill=(190,235,255,120),width=3)
    for (x,y,h,kind) in COLS:
        depth = cam.proj(x+0.5,y+0.5,0)[2]
        def draw_col(x=x,y=y,h=h,kind=kind):
            side = COLORS["dirt"] if kind=="grass" else shade(COLORS[kind],0.9)
            cube(d,cam,x,y,0,1,1,h,COLORS[kind],side=side)
            # speckles on top
            r2 = random.Random(x*31+y*17)
            for _ in range(3):
                p = cam.proj(x+r2.uniform(0.15,0.85),y+r2.uniform(0.15,0.85),h+0.01)
                d.rectangle([p[0]-3,p[1]-2,p[0]+3,p[1]+2],fill=shade(COLORS[kind],0.8)+(255,))
        items.append((depth,draw_col))
    for (x,y) in TREES:
        z = TOP.get((x,y),2); depth = cam.proj(x+0.5,y+0.5,0)[2]+0.1
        def draw_tree(x=x,y=y,z=z):
            cube(d,cam,x+0.32,y+0.32,z,0.36,0.36,1.1,COLORS["trunk"])
            cube(d,cam,x-0.15,y-0.15,z+1.0,1.3,1.3,1.0,COLORS["leaf"])
            cube(d,cam,x+0.1,y+0.1,z+1.9,0.8,0.8,0.8,shade(COLORS["leaf"],1.12))
        items.append((depth,draw_tree))
    # house blocks appear 6.5s -> 14.5s
    built = clamp((t-6.5)/8.0)*N_HOUSE
    for (x,y,z,kind,idx) in HOUSE:
        if idx >= built: continue
        pop = clamp(built-idx)                     # drop-in animation
        zz = BASE_Z + z + (1-smooth(pop))*2.2
        depth = cam.proj(x+0.5,y+0.5,0)[2]+0.2
        glow = sunset*0.85 if kind=="glass" else 0
        def draw_hb(x=x,y=y,zz=zz,kind=kind,glow=glow):
            cube(d,cam,x,y,zz,1,1,1,COLORS[kind],glow=glow)
        items.append((depth,draw_hb))
    # door appears late
    if t > 13.2:
        depth = cam.proj(HX+1.5,HY+0.5,0)[2]+0.25
        def draw_door():
            cube(d,cam,HX+3.42,HY+1.08,BASE_Z,0.16,0.84,2.0,(120,80,44))
        items.append((depth,draw_door))
    # character
    cx,cy,cz,arm = char_pos(t)
    depth = cam.proj(cx,cy,0)[2]+0.3
    def draw_char():
        bob = abs(math.sin(t*7))*0.08 if t<15 else 0
        z0 = cz+bob
        S=1.32
        leg = math.sin(t*7)*0.16 if t<15 else 0
        cube(d,cam,cx-0.40,cy-0.21+leg,z0,0.34,0.42,0.82,(52,72,150))       # legs
        cube(d,cam,cx+0.07,cy-0.21-leg,z0,0.34,0.42,0.82,(52,72,150))
        cube(d,cam,cx-0.45,cy-0.26,z0+0.82,0.90,0.53,0.95,(232,120,52))     # torso orange
        cube(d,cam,cx-0.40,cy-0.40,z0+1.77,0.80,0.80,0.80,(240,196,150))    # head
        cube(d,cam,cx-0.40,cy-0.40,z0+2.45,0.80,0.80,0.18,(70,48,30))       # hair cap
        # eyes (front = +y face)
        for ex in (-0.16,0.10):
            p = cam.proj(cx+ex*1.3,cy+0.41,z0+2.14)
            d.rectangle([p[0]-4,p[1]-5,p[0]+4,p[1]+5],fill=(30,30,40,255))
        # swinging arm + pickaxe-ish tool while mining
        swing = math.sin(t*9)*0.5 if 2.6<t<6.5 else (math.sin(t*11)*0.4 if 6.5<t<14.5 else 0.1)
        ax, ay, az2 = cx+0.48, cy-0.18, z0+1.38+swing*0.4
        cube(d,cam,ax,ay,az2-0.72,0.32,0.40,0.82,(240,196,150))
        if t < 14.5:
            p1 = cam.proj(ax+0.12,ay+0.15,az2-0.5); p2 = cam.proj(ax+0.55,ay+0.75,az2-1.0+swing*0.3)
            d.line([p1[:2],p2[:2]],fill=(110,76,44,255),width=9)
            d.line([(p2[0]-26,p2[1]-8),(p2[0]+26,p2[1]+14)],fill=(170,175,185,255),width=11)
        # mining particles
        if 2.6 < t < 6.5:
            prng = random.Random(int(t*10))
            for _ in range(7):
                p = cam.proj(cx+0.7+prng.uniform(-0.3,0.5),cy+0.8+prng.uniform(-0.2,0.4),
                             cz+prng.uniform(0,0.9))
                s = prng.uniform(4,10)
                d.rectangle([p[0]-s/2,p[1]-s/2,p[0]+s/2,p[1]+s/2],fill=(150,150,155,255))
    items.append((depth,draw_char))
    for _,fn in sorted(items,key=lambda i:i[0]):
        fn()

def char_pos(t):
    if t < 2.6:   # mining close-up spot near tree
        return 1.6,2.6,TOP.get((2,3),2),0
    if t < 6.5:   # mine stone blocks beside mountain path
        k = (t-2.6)/3.9
        return lerp(1.6,-1.6,k), lerp(2.6,1.8,k), TOP.get((-2,2),2),0
    if t < 14.5:  # hop around house placing blocks
        k = (t-6.5)/8.0; ang = k*math.pi*3.2
        x = HX+1.5+math.cos(ang)*3.1; y = HY+1+math.sin(ang)*2.6
        gx,gy = round(x),round(y)
        z = TOP.get((gx,gy),BASE_Z)
        return x,y,z+abs(math.sin(t*6))*0.35,0
    # stand proudly in front of house
    k = smooth((t-14.5)/1.2)
    return lerp(HX+4.6,HX+4.9,k), lerp(HY+1,HY+1.2,k), TOP.get((5,-1),BASE_Z),0

def frame(t):
    img,d = sky(t)
    cam = Cam(t)
    draw_world(d,cam,t)
    d.rectangle([0,0,W*t/DUR,10],fill=(255,196,64,255))
    if t < 2.6:  # hook upper third
        a = int(255*clamp(t/0.25)*clamp((2.6-t)/0.4))
        hook_text(d, ["I BUILT THIS", "IN 20 SECONDS"], W, alpha=a)
    if t > 17.6:
        a = int(255*smooth((t-17.6)/0.6))
        text_c(d,(W/2,300),"A NEW BUILD",font(88),fill=(255,255,255,a))
        text_c(d,(W/2,405),"EVERY DAY",font(88),fill=(255,214,92,a))
    # captions
    idx = min(4,int(t/DUR*5)); lines = CAPTIONS[idx]
    f = font(56)
    widths = [d.textbbox((0,0),s,font=f)[2] for s in lines]
    bw = min(W-70,max(widths)+76); bh = 82*len(lines)+42
    x0,y0 = (W-bw)/2, H-420-bh/2
    d.rounded_rectangle([x0,y0,x0+bw,y0+bh],34,fill=(8,30,24,232),outline=(255,196,64,255),width=4)
    for i,s in enumerate(lines):
        text_c(d,(W/2,y0+62+i*82),s,f,stroke=3)
    return img.convert("RGB")


def main():
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="output/voxel_house.mp4")
    ap.add_argument("--narration", help="optional voice-over audio file")
    ap.add_argument("--music", help="music file (default: synthesized)")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--preview", action="store_true",
                    help="only render a contact sheet PNG")
    args = ap.parse_args()

    if args.preview:
        contact_sheet(frame, (0.4, 4.5, 9.0, 13.0, 16.5, 19.2),
                      "output/voxel_house_preview.png")
        return
    music = None
    if not args.no_music:
        music = args.music or ensure_music("output/music.wav")
    encode(frame, args.out, DUR, fps=args.fps, width=W, height=H,
           narration=args.narration, music=music,
           narration_delay_ms=900 if args.narration else 0)


if __name__ == "__main__":
    main()
