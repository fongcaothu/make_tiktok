#!/usr/bin/env python3
"""Ve hai lop phu cua mot video: the HOOK va vach NGUON.

    hook   ngay + tieu de, chi hien vai giay dau
    nguon  "Theo: <nguon>" + logo, phu suot ca video

Chay bang python CO Pillow, doc mot goi JSON tren stdin, ghi ra PNG RGBA
1080x1920. Tach thanh file rieng vi webui chay tren python he thong khong co
Pillow.

    echo '{"part":"nguon","text":"vietnamnet","bo":"khongsocho",
           "out":"/tmp/a.png"}' | studio_python tpl_render.py

Moi bo template la mot thu muc templates/<bo>/ co spec.json + file nen + fonts.
Sua thiet ke thi sua spec.json, khong sua file nay.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TPL = ROOT / "templates"


def load_spec(bo):
    f = TPL / bo / "spec.json"
    if not f.is_file():
        raise SystemExit(f"khong co {f}")
    return json.loads(f.read_text(encoding="utf-8"))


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


def pick_font(bo, family, weight, size):
    """Font dung thiet ke; thieu thi lay font he thong gan nhat.

    Nhan ca file tinh (Family-Weight.ttf) lan file BIEN THIEN (Family[wght].ttf,
    Family[opsz,wght].ttf) — ban Google Fonts hien nay chi con phat hanh dang
    bien thien, phai chon ban weight bang set_variation_by_name.

    Tra ve (font, dung_that). Goi ben ngoai dung co thu hai de canh bao khi chu
    dang khong dung font mau."""
    from PIL import ImageFont
    px = max(1, int(round(float(size))))
    fdir = TPL / bo / "fonts"

    for c in (fdir / f"{family}-{weight}.ttf", fdir / f"{family}-{weight}.otf",
              Path.home() / "Library/Fonts" / f"{family}-{weight}.ttf"):
        if c.is_file():
            return ImageFont.truetype(str(c), px), True

    if fdir.is_dir():
        for c in sorted(fdir.glob(f"{family}[[]*[]].ttf")):
            try:
                f = ImageFont.truetype(str(c), px)
                f.set_variation_by_name(weight)
                return f, True
            except Exception:
                continue

    heavy = "bold" in str(weight).lower() or "black" in str(weight).lower()
    first = ("/System/Library/Fonts/Supplemental/Arial Black.ttf" if heavy
             else None)
    return fallback_font(True, px, first), False


def wrap(draw, text, font, max_w):
    """Xuong dong theo be ngang thuc te cua chu."""
    lines, cur = [], ""
    for word in text.split():
        cand = f"{cur} {word}".strip()
        if not cur or draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_block(canvas, spec_part, bo, text, defaults):
    """Ve mot khoi chu theo so do. Tra ve True neu font dung thiet ke."""
    from PIL import ImageDraw
    if not (text or "").strip():
        return True
    d = ImageDraw.Draw(canvas)
    font, real = pick_font(bo, spec_part.get("font", "Inter"),
                           spec_part.get("weight", "Bold"),
                           spec_part.get("size", 36))
    if spec_part.get("uppercase"):
        text = text.upper()
    x = spec_part.get("x")
    y = spec_part.get("y")
    x = float(x) if x is not None else defaults[0]
    y = float(y) if y is not None else defaults[1]
    fill = spec_part.get("color", "#FFFFFF")
    max_w = float(spec_part.get("w") or 0)
    max_h = float(spec_part.get("h") or 0)
    # thu nho dan cho vua o, giong min_font_size cua ban Studio
    mn = float(spec_part.get("min_size") or 0)
    if max_w > 0 and max_h > 0 and mn:
        size = float(spec_part.get("size", 36))
        lh0 = float(spec_part.get("line_height") or size * 1.2)
        while size > mn:
            n = len(wrap(d, text, font, max_w))
            if n * (lh0 * size / float(spec_part.get("size", 36))) <= max_h:
                break
            size -= 1
            font, real = pick_font(bo, spec_part.get("font", "Inter"),
                                   spec_part.get("weight", "Bold"), size)
        spec_part = dict(spec_part, size=size,
                         line_height=lh0 * size / float(spec_part.get("size", 36)))
    # 's' = neo theo baseline. Chu trong file nen co baseline co dinh, neo theo
    # dinh chu se lech vi moi font mot ascent khac nhau.
    bl = spec_part.get("baseline")
    if spec_part.get("align") == "right" and max_w > 0:
        d.text((x + max_w, bl if bl is not None else y), text, font=font,
               fill=fill, anchor="rs" if bl is not None else "ra")
        return real
    if bl is not None and not (max_w > 0):
        d.text((x, bl), text, font=font, fill=fill, anchor="ls")
        return real
    if max_w > 0:
        lh = float(spec_part.get("line_height")
                   or float(spec_part.get("size", 36)) * 1.2)
        for i, line in enumerate(wrap(d, text, font, max_w)):
            d.text((x, y + i * lh), line, font=font, fill=fill)
    else:
        d.text((x, y), text, font=font, fill=fill)
    return real


def draw_credit(canvas, part, bo, name):
    """Vach "Theo: <nguon>". Trong thiet ke 'Theo:' manh hon ten nguon nen ve
    lam hai doan lien nhau, moi doan mot weight."""
    from PIL import ImageDraw
    name = (name or "").strip()
    if not name:
        return True
    d = ImageDraw.Draw(canvas)
    fam = part.get("font", "Inter")
    size = part.get("size", 39)
    fill = part.get("color", "#FFFFFF")
    x, y = float(part.get("x", 0)), float(part.get("y", 0))
    fn, r2 = pick_font(bo, fam, part.get("weight", "Bold"), size)
    # Hai weight co ascent khac nhau -> neo theo BASELINE, khong neo theo dinh,
    # neu khong "Theo:" se doi cao hon ten nguon. Spec khai bao baseline thi
    # dung so do de thang hang voi chu "news" da co san trong file nen.
    base = part.get("baseline")
    base = float(base) if base is not None else y + fn.getmetrics()[0]
    pre = part.get("prefix") or ""
    ok = True
    if pre:
        fp, r1 = pick_font(bo, fam, part.get("prefix_weight")
                           or part.get("weight", "Bold"), size)
        d.text((x, base), pre, font=fp, fill=fill, anchor="ls")
        x += d.textlength(pre, font=fp)
        ok = ok and r1
    d.text((x, base), name, font=fn, fill=fill, anchor="ls")
    return ok and r2


def paste_logo(canvas, part, bo):
    """Dan logo (PNG co alpha) len canvas theo so do trong spec.

    Bo khongsocho nuong logo san trong file nen; bo Gear1news thi lop nguon
    KHONG co file nen, logo la mot file rieng nen phai dan o day. `w` de trong
    thi giu nguyen co goc cua file.
    """
    from PIL import Image
    lg = part.get("logo") or {}
    f = lg.get("file")
    if not f:
        return
    src = TPL / bo / f
    if not src.is_file():
        raise SystemExit(f"khong co logo {src}")
    with Image.open(src) as im:
        im = im.convert("RGBA")
        w = lg.get("w")
        if w:
            w = int(round(float(w)))
            im = im.resize((w, max(1, round(im.height * w / im.width))),
                           Image.Resampling.LANCZOS)
        canvas.alpha_composite(im, (int(round(float(lg.get("x", 0)))),
                                    int(round(float(lg.get("y", 0))))))


def main():
    from PIL import Image
    a = json.load(sys.stdin)
    bo = a.get("bo") or "khongsocho"
    part_name = a.get("part") or "nguon"
    spec = load_spec(bo)
    cv = spec.get("canvas", {})
    W, H = int(cv.get("w", 1080)), int(cv.get("h", 1920))

    sec = spec.get(part_name) or {}
    # bo co nhieu mau (vd Dieu Cay: news / video viral / tin viral he) -> mau
    # chi doi FILE NEN, con so do chu giu nguyen
    bg_name = sec.get("background") or ""
    want = a.get("variant") or ""
    for v in spec.get("variants") or []:
        if str(v.get("id")) == want and v.get("background"):
            bg_name = v["background"]
            break
    bg = TPL / bo / bg_name
    if bg.is_file():
        with Image.open(bg) as im:
            canvas = im.convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
        has_bg = True
    else:
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        has_bg = False

    real = True
    paste_logo(canvas, sec, bo)
    if part_name == "nguon":
        real = draw_credit(canvas, dict(sec.get("credit") or {}), bo,
                           a.get("text"))
    else:
        # hook: ngay o hang tren, tieu de nhieu dong o duoi
        dt = dict(sec.get("date") or {})
        if dt and a.get("date"):
            real &= draw_block(canvas, dt, bo, a["date"],
                               (W * 0.68, H * 0.637))
        ti = dict(sec.get("title") or {})
        if ti:
            real &= draw_block(canvas, ti, bo, a.get("text") or "",
                               (W * 0.115, H * 0.698))

    out = Path(a["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, "PNG")
    json.dump({"ok": True, "bg": has_bg, "font": real}, sys.stdout)


if __name__ == "__main__":
    main()
