#!/usr/bin/env python3
"""Dung file nen cho bo template khongsocho.

Sinh ra ba file trong templates/khongsocho/:
    logo.png        dau hieu tron "cam cho" — VE LAI theo anh mau, khong phai
                    file goc cua kenh. Thay bang file that thi chi can ghi de.
    hook-bg-v1.png  gradient trang -> hong -> tim + logo + "khongsocho | news"
    nguon-bg.png    gan nhu trong suot, chi co logo nho + "news" o goc phai tren

KHONG con ghi de hook-bg.png: the hook dang dung xuat thang tu ban thiet ke
Figma (frame 422:1596, xem spec.json), khong dung duoc lai bang code. File nay
chi giu ban ve tay doi truoc do, de con doi chieu.

Chay lai bat cu luc nao:  studio_python files/make_bg.py
Chu (ngay, tieu de, "Theo: ...") KHONG nam trong nen — tpl_render.py ve len sau.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "templates" / "khongsocho"
W, H = 1080, 1920

# Cac chang mau doc tren anh mau, theo ty le chieu cao.
STOPS = [
    (0.00, (255, 255, 255)),
    (0.44, (255, 255, 255)),
    (0.50, (253, 226, 238)),
    (0.56, (255, 158, 196)),
    (0.62, (255, 92, 158)),
    (0.66, (250, 62, 142)),
    (0.72, (233, 60, 147)),
    (0.78, (201, 59, 176)),
    (0.85, (155, 53, 204)),
    (0.92, (107, 47, 216)),
    (1.00, (58, 24, 199)),
]


def lerp(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def gradient(w, h):
    from PIL import Image
    im = Image.new("RGB", (1, h))
    px = im.load()
    for y in range(h):
        f = y / (h - 1)
        for i in range(len(STOPS) - 1):
            p0, c0 = STOPS[i]
            p1, c1 = STOPS[i + 1]
            if p0 <= f <= p1:
                t = 0 if p1 == p0 else (f - p0) / (p1 - p0)
                px[0, y] = lerp(c0, c1, t)
                break
        else:
            px[0, y] = STOPS[-1][1]
    return im.resize((w, h))


# Font du phong khi thieu font mau. macOS giu nguyen Arial nhu cu (ban render
# cu khong doi); Linux/WSL va Windows khong co /System/Library nen thu tiep
# DejaVu/Liberation, Arial cua Windows, roi Montserrat di kem du an.
FALLBACK_FONTS = {
    True: ("/System/Library/Fonts/Supplemental/Arial Bold.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
           "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
           "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
           "C:/Windows/Fonts/arialbd.ttf"),
    False: ("/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf"),
}


def fallback_font(heavy, px, first=None):
    """Font he thong dau tien co that; khong co thi Montserrat cua du an."""
    from PIL import ImageFont
    cands = ([first] if first else []) + list(FALLBACK_FONTS[bool(heavy)])
    bundled = ROOT / "templates"
    cands += sorted(str(p) for p in bundled.glob("*/fonts/Montserrat*.ttf"))
    for c in cands:
        if c and Path(c).is_file():
            return ImageFont.truetype(c, px)
    return ImageFont.load_default(px)


def font(name, size):
    """Font cua bo; thieu thi lay font he thong gan nhat."""
    from PIL import ImageFont
    for c in (OUT / "fonts" / f"{name}.ttf", OUT / "fonts" / f"{name}.otf"):
        if c.is_file():
            return ImageFont.truetype(str(c), size)
    return fallback_font("Bold" in name, size)


def make_logo(d=464):
    """Dau hieu tron: vien hong, nen trang, hinh cho ngoi quay trai, gach cheo.

    Ve o do phan giai gap doi roi thu nho lai cho vien muot."""
    from PIL import Image, ImageDraw
    S = d * 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    PINK = (255, 77, 148, 255)
    WHITE = (255, 255, 255, 255)
    ring = int(S * 0.085)

    def P(*pts):
        return [(S * a, S * b) for a, b in pts]

    def E(x0, y0, x1, y1):
        return [S * x0, S * y0, S * x1, S * y1]

    g.ellipse([0, 0, S - 1, S - 1], fill=PINK)
    g.ellipse([ring, ring, S - ring, S - ring], fill=WHITE)

    # than: khoi tam giac bo tron chiem nua duoi-phai
    g.polygon(P((0.36, 0.79), (0.75, 0.79), (0.63, 0.42), (0.48, 0.40)),
              fill=PINK)
    g.ellipse(E(0.36, 0.70, 0.56, 0.84), fill=PINK)
    # co noi than voi dau
    g.polygon(P((0.38, 0.68), (0.52, 0.44), (0.60, 0.48), (0.50, 0.72)),
              fill=PINK)
    # dau
    g.ellipse(E(0.26, 0.33, 0.53, 0.58), fill=PINK)
    # mom nhon huong sang trai
    g.polygon(P((0.15, 0.50), (0.32, 0.41), (0.32, 0.57)), fill=PINK)
    # hai tai dung
    g.polygon(P((0.28, 0.36), (0.31, 0.17), (0.42, 0.34)), fill=PINK)
    g.polygon(P((0.43, 0.33), (0.53, 0.18), (0.55, 0.38)), fill=PINK)
    # mat
    for ex in (0.315, 0.415):
        g.ellipse(E(ex, 0.425, ex + 0.045, 0.475), fill=(25, 25, 25, 255))
    # no co trang o nguc
    g.polygon(P((0.40, 0.735), (0.485, 0.695), (0.485, 0.775)), fill=WHITE)
    g.polygon(P((0.57, 0.735), (0.485, 0.695), (0.485, 0.775)), fill=WHITE)
    g.ellipse(E(0.468, 0.722, 0.502, 0.752), fill=WHITE)

    # gach cheo: vet trang hai ben cho no tach han khoi hinh cho
    for wdt, col in ((int(S * 0.205), WHITE), (int(S * 0.115), PINK)):
        g.line(P((0.20, 0.20), (0.80, 0.80)), fill=col, width=wdt)

    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, S - 1, S - 1], fill=255)
    im.putalpha(mask)
    return im.resize((d, d), Image.Resampling.LANCZOS)


def main():
    from PIL import Image, ImageDraw
    OUT.mkdir(parents=True, exist_ok=True)

    logo = make_logo()
    logo.save(OUT / "logo.png")

    # ---------------- hook-bg ----------------
    bg = gradient(W, H).convert("RGBA")
    L = 232                                   # do tren anh mau
    bg.alpha_composite(logo.resize((L, L), Image.Resampling.LANCZOS), (124, 965))
    d = ImageDraw.Draw(bg)
    f1, f2 = font("Inter-Regular", 40), font("Inter-Bold", 40)
    base = 1258
    x = 124
    d.text((x, base), "khongsocho", font=f1, fill="#FFFFFF", anchor="ls")
    x += d.textlength("khongsocho", font=f1) + 26
    d.text((x, base), "|", font=f1, fill=(255, 255, 255, 150), anchor="ls")
    x += d.textlength("|", font=f1) + 26
    d.text((x, base), "news", font=f2, fill="#FFFFFF", anchor="ls")
    bg.save(OUT / "hook-bg-v1.png")

    # ---------------- nguon-bg ----------------
    ng = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s = 62
    ng.alpha_composite(logo.resize((s, s), Image.Resampling.LANCZOS), (845, 176))
    d = ImageDraw.Draw(ng)
    d.text((917, 224), "news", font=font("Inter-Bold", 46), fill="#FFFFFF",
           anchor="ls")
    ng.save(OUT / "nguon-bg.png")

    for f in ("logo.png", "hook-bg-v1.png", "nguon-bg.png"):
        print(f"  {f:14s} {(OUT / f).stat().st_size:>8,d} byte")


if __name__ == "__main__":
    sys.exit(main())
