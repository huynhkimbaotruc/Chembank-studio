"""Vẽ biểu tượng ứng dụng ChemBank Studio bằng Pillow rồi xuất đủ định dạng cho electron-builder.

    python desktop/tools/make_icon.py

Kết quả trong desktop/build/:  icon.png (1024), icon.ico (16…256), icon.icns (16…1024)
và desktop/app/assets/icon.png (512, dùng cho cửa sổ + màn hình chờ).
Thiết kế: nền vuông bo góc xanh navy, vòng lục giác (benzen) xanh ngọc có 6 nguyên tử ở đỉnh,
bên trong là bình tam giác (Erlenmeyer) chứa dung dịch xanh ngọc và bọt khí.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SS = 4                      # vẽ ở 4096 px rồi thu nhỏ => khử răng cưa
N = 1024 * SS
HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / "build"
ASSETS = HERE.parent / "app" / "assets"

NAVY_TOP = (14, 42, 82)
NAVY_BOTTOM = (6, 20, 45)
TEAL_LIGHT = (94, 234, 212)
TEAL = (20, 184, 166)
TEAL_DEEP = (13, 148, 136)
ICE = (240, 253, 250)


def s(v: float) -> int:
    return int(round(v * SS))


def gradient(size: tuple[int, int], top, bottom, diagonal=True) -> Image.Image:
    w, h = size
    g = Image.new("RGB", (1, 256))
    for y in range(256):
        t = y / 255
        g.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    g = g.resize((w, h), Image.BICUBIC) if not diagonal else g.resize((w * 2, h * 2), Image.BICUBIC).rotate(-30, Image.BICUBIC).crop((w // 2, h // 2, w // 2 + w, h // 2 + h))
    return g


def rounded_mask(box, radius) -> Image.Image:
    m = Image.new("L", (N, N), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    return m


def hexagon(cx, cy, r, rot=-90):
    return [(cx + r * math.cos(math.radians(rot + 60 * k)), cy + r * math.sin(math.radians(rot + 60 * k))) for k in range(6)]


def paste_gradient(base: Image.Image, mask: Image.Image, top, bottom):
    base.paste(gradient((N, N), top, bottom), (0, 0), mask)


def draw_icon() -> Image.Image:
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    margin, radius = s(72), s(200)
    box = (margin, margin, N - margin, N - margin)

    # bóng đổ mềm của khối nền
    shadow = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((box[0], box[1] + s(18), box[2], box[3] + s(18)), radius=radius, fill=(2, 10, 25, 110))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(s(22))))

    # nền navy
    bg_mask = rounded_mask(box, radius)
    paste_gradient(img, bg_mask, NAVY_TOP, NAVY_BOTTOM)
    # vầng sáng xanh ngọc phía sau lục giác
    glow = Image.new("L", (N, N), 0)
    ImageDraw.Draw(glow).ellipse((s(232), s(250), s(792), s(810)), fill=120)
    glow = ImageChops.multiply(glow.filter(ImageFilter.GaussianBlur(s(90))), bg_mask)
    img.paste(Image.new("RGBA", (N, N), TEAL + (255,)), (0, 0), glow.point(lambda v: v * 0.55))
    # viền sáng mảnh ở mép trên
    rim = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle(box, radius=radius, outline=(255, 255, 255, 38), width=s(4))
    img.alpha_composite(rim)

    cx, cy, R = s(512), s(522), s(318)
    pts = hexagon(cx, cy, R)

    # vòng lục giác (benzen)
    ring = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(ring)
    d.line(pts + [pts[0]], fill=255, width=s(46), joint="curve")
    paste_gradient(img, ring, TEAL_LIGHT, TEAL_DEEP)

    # 6 nguyên tử ở đỉnh
    atoms = ImageDraw.Draw(img)
    for x, y in pts:
        atoms.ellipse((x - s(46), y - s(46), x + s(46), y + s(46)), fill=NAVY_BOTTOM + (255,))
        atoms.ellipse((x - s(34), y - s(34), x + s(34), y + s(34)), fill=TEAL_LIGHT + (255,))
        atoms.ellipse((x - s(14), y - s(22), x + s(4), y - s(4)), fill=(255, 255, 255, 170))

    # bình tam giác
    fx, fy = cx, cy + s(18)
    flask = [(fx - s(52), fy - s(196)), (fx - s(52), fy - s(70)), (fx - s(178), fy + s(150)),
             (fx + s(178), fy + s(150)), (fx + s(52), fy - s(70)), (fx + s(52), fy - s(196))]
    glass = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    gd.polygon(flask, fill=ICE + (34,))
    # dung dịch: phần thân dưới mực chất lỏng
    level = fy + s(30)
    t = (level - (fy - s(70))) / (s(220))
    half = s(52) + (s(178) - s(52)) * t
    liquid_mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(liquid_mask).polygon([(fx - half, level), (fx - s(178), fy + s(150)), (fx + s(178), fy + s(150)), (fx + half, level)], fill=255)
    liquid = gradient((N, N), TEAL_LIGHT, TEAL_DEEP, diagonal=False).convert("RGBA")
    glass.paste(liquid, (0, 0), liquid_mask)
    gd.line([(fx - half + s(10), level), (fx + half - s(10), level)], fill=ICE + (200,), width=s(8))
    # bọt khí
    for bx, by, br in ((-50, 95, 18), (30, 70, 12), (70, 115, 22), (-5, 55, 8), (-95, 125, 10)):
        gd.ellipse((fx + s(bx - br), fy + s(by - br), fx + s(bx + br), fy + s(by + br)), fill=ICE + (190,))
    # miệng bình + viền thủy tinh
    gd.line(flask, fill=ICE + (255,), width=s(22), joint="curve")
    gd.rounded_rectangle((fx - s(76), fy - s(214), fx + s(76), fy - s(184)), radius=s(14), fill=ICE + (255,))
    img.alpha_composite(glass)
    return img.resize((1024, 1024), Image.LANCZOS)


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    icon = draw_icon()
    icon.save(BUILD / "icon.png")
    icon.resize((512, 512), Image.LANCZOS).save(ASSETS / "icon.png")
    icon.save(BUILD / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    icon.save(BUILD / "icon.icns", sizes=[(16, 16), (32, 32), (64, 64), (128, 128), (256, 256), (512, 512), (1024, 1024)])
    for name in ("icon.png", "icon.ico", "icon.icns"):
        print(f"{BUILD / name}  {(BUILD / name).stat().st_size:,} B")


if __name__ == "__main__":
    main()
