"""Code Shorts Engine: render vertical short videos entirely with code."""

from .common import (caption_box, clamp, contact_sheet, encode, font,
                     hook_text, lerp, mixc, shade, smooth, text_c)
from .music import ensure_music, make_music

__version__ = "0.1.0"
__all__ = [
    "caption_box", "clamp", "contact_sheet", "encode", "ensure_music",
    "font", "hook_text", "lerp", "make_music", "mixc", "shade", "smooth",
    "text_c",
]
