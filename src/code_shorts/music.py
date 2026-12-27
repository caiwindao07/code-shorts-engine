"""Original background music, synthesized from scratch (no samples).

Warm documentary pad + pluck arpeggio + soft pulse over an
Am - F - C - G progression, generated with numpy only. Because every
sample is computed here, the output is free to use in your own videos
under the same MIT license as the rest of this project.
"""
from __future__ import annotations

import struct
import wave
from pathlib import Path

import numpy as np


def make_music(out_path: str | Path, duration: float = 30.0) -> Path:
    """Synthesize the background track and write it as a WAV file."""
    DUR = duration
    SR = 44100
    t = np.arange(int(SR*DUR)) / SR
    out = np.zeros((len(t), 2))

    def note(freq, start, dur, amp, kind="pluck", pan=0.0):
        i0, i1 = int(start*SR), min(len(t), int((start+dur)*SR))
        if i0 >= i1:
            return
        tt = t[i0:i1] - start
        if kind == "pluck":
            env = np.exp(-tt*3.2) * (1-np.exp(-tt*90))
            wave_ = (np.sin(2*np.pi*freq*tt) + 0.35*np.sin(4*np.pi*freq*tt)
                     + 0.12*np.sin(6*np.pi*freq*tt))
        elif kind == "pad":
            env = np.minimum(1, tt/0.9) * np.minimum(1, (dur-tt)/1.1)
            wave_ = (np.sin(2*np.pi*freq*tt) + 0.5*np.sin(2*np.pi*freq*1.003*tt)
                     + 0.25*np.sin(4*np.pi*freq*tt))
        else:  # bass
            env = np.exp(-tt*2.0) * (1-np.exp(-tt*60))
            wave_ = np.sin(2*np.pi*freq*tt) + 0.2*np.sin(4*np.pi*freq*tt)
        sig = amp * env * wave_
        out[i0:i1, 0] += sig * (1-max(0, pan)*0.6)
        out[i0:i1, 1] += sig * (1+min(0, pan)*0.6)

    # chord progression, one chord per 3.75s bar, 8 bars
    CHORDS = [  # (bass, [pad/pluck notes])  Am F C G x2, last bar resolves Am
        (55.00, [220.00, 261.63, 329.63, 440.00]),
        (43.65, [174.61, 220.00, 261.63, 349.23]),
        (65.41, [261.63, 329.63, 392.00, 523.25]),
        (49.00, [196.00, 246.94, 293.66, 392.00]),
        (55.00, [220.00, 261.63, 329.63, 440.00]),
        (43.65, [174.61, 220.00, 261.63, 349.23]),
        (65.41, [261.63, 329.63, 392.00, 523.25]),
        (55.00, [220.00, 261.63, 329.63, 440.00]),
    ]
    BAR = DUR/8
    rng = np.random.default_rng(3)
    for bar, (bass, notes) in enumerate(CHORDS):
        start = bar*BAR
        for f in notes:
            note(f/2, start, BAR+0.4, 0.055, "pad", pan=rng.uniform(-0.4, 0.4))
        for beat in range(4):
            note(bass*2, start+beat*BAR/4, BAR/4, 0.16, "bass")
        # arpeggio: 8 eighth-notes, gentle pattern
        pattern = [0, 1, 2, 3, 2, 1, 2, 3]
        for step, idx in enumerate(pattern):
            note(notes[idx]*2, start+step*BAR/8, 0.9, 0.075, "pluck",
                 pan=-0.5+step/7)
        # soft pulse (filtered noise tick on beats 2 and 4)
        for beat in (1, 3):
            i0 = int((start+beat*BAR/4)*SR); n = int(0.09*SR)
            noise = rng.normal(0, 1, n)
            noise = np.convolve(noise, np.ones(24)/24, mode="same")
            env = np.exp(-np.arange(n)/SR*45)
            out[i0:i0+n] += (0.10*env*noise)[:, None]

    # whoosh sweeps at story beats
    for start in (3.3, 8.6, 17.2, 24.2):
        i0 = int(start*SR); n = int(0.7*SR)
        noise = rng.normal(0, 1, n)
        k = np.linspace(4, 60, n).astype(int)
        swept = np.array([noise[max(0, i-k[i]):i+1].mean() for i in range(n)])
        env = np.sin(np.pi*np.arange(n)/n)**2
        out[i0:i0+n] += (0.16*env*swept)[:, None]

    # gentle stereo delay for space
    delay = int(0.28*SR)
    out[delay:, 1] += out[:-delay, 0]*0.18
    out[delay:, 0] += out[:-delay, 1]*0.12

    # fade in/out + normalize
    fade = np.minimum(1, t/1.2) * np.minimum(1, (DUR-t)/2.0)
    out *= fade[:, None]
    out /= max(1e-9, np.abs(out).max())
    out *= 0.72

    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(struct.pack("<%dh" % out.size,
                                  *(out*32767).astype(np.int16).ravel()))

    return Path(out_path)


def ensure_music(out_path: str | Path, duration: float = 30.0) -> Path:
    """Generate the track only if it does not exist yet."""
    out_path = Path(out_path)
    if not out_path.exists():
        out_path.parent.mkdir(parents=True, exist_ok=True)
        make_music(out_path, duration)
    return out_path


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="output/music.wav")
    ap.add_argument("--duration", type=float, default=30.0)
    args = ap.parse_args()
    print("wrote", make_music(args.out, args.duration))
