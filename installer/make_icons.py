"""Draws the Twenny app icon (a retro sunburst with a big question mark) into installer/assets/.

Run once after changing the design:  python installer/make_icons.py
Writes icon.png (512), icon.ico (Windows) and icon.icns (macOS). Needs Pillow.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "assets"
CREAM, INK, ORANGE, MUSTARD, RUST, TEAL = "#FFF3DC", "#2B1B17", "#E8702A", "#F2B134", "#C1440E", "#2A9D8F"


def _font(size: int):
    for name in ("Arial Black.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def draw(size: int = 1024) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = size * 0.04
    radius = size * 0.22
    d.rounded_rectangle([pad, pad, size - pad, size - pad], radius=radius, fill=INK)
    inner = pad + size * 0.035
    d.rounded_rectangle([inner, inner, size - inner, size - inner], radius=radius * 0.85, fill=MUSTARD)

    # sunburst rays, clipped to the inner square
    rays = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    cx, cy, r = size / 2, size * 0.58, size
    for i in range(16):
        a0 = math.radians(i * 22.5)
        a1 = math.radians(i * 22.5 + 11.25)
        rd.polygon([(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))], fill=ORANGE)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([inner, inner, size - inner, size - inner], radius=radius * 0.85, fill=255)
    img.paste(rays, (0, 0), Image.composite(rays, Image.new("RGBA", (size, size)), mask).split()[3])

    # cream disc with a question mark and a teal "20" badge
    disc = size * 0.30
    d.ellipse([cx - disc, cy - disc - size * 0.06, cx + disc, cy + disc - size * 0.06], fill=CREAM, outline=INK, width=int(size * 0.025))
    font = _font(int(size * 0.42))
    d.text((cx, cy - size * 0.06), "?", font=font, fill=RUST, anchor="mm", stroke_width=int(size * 0.012), stroke_fill=INK)
    bx, by, br = size * 0.76, size * 0.24, size * 0.13
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=TEAL, outline=INK, width=int(size * 0.02))
    d.text((bx, by), "20", font=_font(int(size * 0.12)), fill=CREAM, anchor="mm")
    return img


def main() -> None:
    OUT.mkdir(exist_ok=True)
    big = draw(1024)
    big.resize((512, 512), Image.LANCZOS).save(OUT / "icon.png")
    big.save(OUT / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    big.save(OUT / "icon.icns")
    print("wrote", ", ".join(p.name for p in sorted(OUT.iterdir())))


if __name__ == "__main__":
    main()
