"""Shared helpers for code-rendered vertical short videos.

Everything here is deliberately small: easing/color helpers, font lookup,
caption/hook text drawing, and an ffmpeg encoder that pipes PIL frames
straight into libx264 so no intermediate frame files hit the disk.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- easing --

def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def smooth(x: float) -> float:
    """Smoothstep easing on a clamped 0..1 input."""
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


def mixc(c1, c2, k: float):
    """Blend two RGB(A) tuples by k (0 = c1, 1 = c2)."""
    return tuple(int(lerp(a, b, k)) for a, b in zip(c1, c2))


def shade(c, k: float):
    """Multiply an RGB tuple by k, clamped to 0..255 per channel."""
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


# ------------------------------------------------------------------ font --
# No font is bundled with this project. We look for a heavy sans on the
# system (Noto Sans Display / Noto Sans / DejaVu Sans / Liberation Sans /
# Arial). Noto and DejaVu are open fonts (SIL OFL / permissive); if none is
# found we fall back to Pillow's built-in bitmap font so rendering still
# works, just uglier. Override with the CODE_SHORTS_FONT env var.

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDisplay-ExtraBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]

_font_cache: dict[int, ImageFont.ImageFont] = {}


def font_path() -> str | None:
    env = os.environ.get("CODE_SHORTS_FONT")
    if env and Path(env).exists():
        return env
    for candidate in _FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def font(size: int) -> ImageFont.ImageFont:
    if size not in _font_cache:
        path = font_path()
        if path:
            _font_cache[size] = ImageFont.truetype(path, size)
        else:
            try:
                _font_cache[size] = ImageFont.load_default(size=size)
            except TypeError:  # very old Pillow
                _font_cache[size] = ImageFont.load_default()
    return _font_cache[size]


# ------------------------------------------------------------------ text --

def text_c(d: ImageDraw.ImageDraw, xy, s: str, f, fill=(255, 255, 255),
           stroke: int = 6, stroke_fill=(8, 20, 28)) -> None:
    """Centered text with a dark outline, readable over any background."""
    d.text(xy, s, font=f, fill=fill, anchor="mm",
           stroke_width=stroke, stroke_fill=stroke_fill)


def caption_box(d: ImageDraw.ImageDraw, lines, width: int, y_center: int,
                size: int = 56, fill=(8, 26, 34, 232),
                outline=(255, 196, 64, 255)) -> None:
    """Rounded caption card centered horizontally at y_center."""
    f = font(size)
    widths = [d.textbbox((0, 0), s, font=f)[2] for s in lines]
    if widths and max(widths) > width - 170 and size > 40:
        return caption_box(d, lines, width, y_center, size - 8, fill, outline)
    bw = min(width - 70, (max(widths) if widths else 0) + 76)
    bh = 84 * len(lines) + 44
    x0, y0 = (width - bw) / 2, y_center - bh / 2
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 34,
                        fill=fill, outline=outline, width=4)
    for i, s in enumerate(lines):
        text_c(d, (width / 2, y0 + 64 + i * 84), s, f, stroke=3)


def hook_text(d: ImageDraw.ImageDraw, lines, width: int, alpha: int = 255,
              y: int = 300, size: int = 104,
              accent=(255, 214, 92)) -> None:
    """Big two-line hook in the upper third of the frame.

    Design rule learned the hard way: the first two seconds decide whether
    a viewer stays. Put a short, huge hook up top while the subject fills
    the frame; do not bury it in the bottom caption card.
    """
    for i, s in enumerate(lines):
        fill = (255, 255, 255, alpha) if i == 0 else accent + (alpha,)
        text_c(d, (width / 2, y + i * (size + 21)), s, font(size), fill=fill)


# ---------------------------------------------------------------- encode --

def encode(frame_fn, out: str | Path, duration: float, fps: int = 30,
           width: int = 1080, height: int = 1920,
           narration: str | Path | None = None,
           music: str | Path | None = None,
           music_volume: float = 0.30,
           narration_delay_ms: int = 0) -> Path:
    """Render frames from frame_fn(t) and encode to MP4 with ffmpeg.

    frame_fn receives the time in seconds and must return a PIL Image of
    size (width, height) in RGB mode. Narration and music are optional;
    with neither, a silent audio track is written so players stay happy.
    """
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH; install ffmpeg first")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{width}x{height}", "-r", str(fps), "-i", "-"]
    filters, inputs = [], 1
    if narration:
        cmd += ["-i", str(narration)]
        delay = f"adelay={narration_delay_ms}|{narration_delay_ms}," \
            if narration_delay_ms else ""
        filters.append(
            f"[{inputs}:a]{delay}apad=whole_dur={duration},"
            f"atrim=0:{duration},volume=1.0[voice]")
        inputs += 1
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music)]
        filters.append(
            f"[{inputs}:a]atrim=0:{duration},volume={music_volume}[music]")
        inputs += 1
    if narration and music:
        filters.append(
            "[voice][music]amix=inputs=2:duration=first:"
            "dropout_transition=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    elif narration:
        filters.append("[voice]loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    elif music:
        filters.append("[music]loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    else:
        cmd += ["-f", "lavfi", "-i",
                f"anullsrc=channel_layout=stereo:sample_rate=44100"]
        filters.append(f"[{inputs}:a]atrim=0:{duration}[a]")

    cmd += ["-filter_complex", ";".join(filters),
            "-map", "0:v", "-map", "[a]", "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", str(out)]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    total = int(fps * duration)
    try:
        for i in range(total):
            proc.stdin.write(frame_fn(i / fps).tobytes())
            if i % 150 == 0:
                print(f"frame {i}/{total}", flush=True)
        proc.stdin.close()
    except BrokenPipeError:
        pass
    stderr = proc.stderr.read().decode("utf-8", "replace")
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{stderr[-2000:]}")
    print(f"DONE {out} ({out.stat().st_size:,} bytes)")
    return out


def contact_sheet(frame_fn, times, out: str | Path, cols: int = 3,
                  thumb_w: int = 540) -> Path:
    """Save a grid of still frames; use it to eyeball the hook frame."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    first = frame_fn(times[0])
    thumb_h = int(thumb_w * first.height / first.width)
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (thumb_w * cols, thumb_h * rows), (0, 0, 0))
    for i, t in enumerate(times):
        im = frame_fn(t).resize((thumb_w, thumb_h))
        sheet.paste(im, ((i % cols) * thumb_w, (i // cols) * thumb_h))
    sheet.save(out)
    print(f"PREVIEW {out}")
    return out


def add_src_to_path() -> None:
    """Let examples run from a fresh clone without installing the package."""
    src = Path(__file__).resolve().parents[1]
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
