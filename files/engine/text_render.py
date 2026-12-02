#!/usr/bin/env python3
"""Ve mot the CHU thanh PNG RGBA 1080x1920 trong suot.

Layer text cua ban dung khong ve chu bang drawtext cua ffmpeg ma ve san ra PNG
roi phu len nhu hook/nguon. Ly do: web UI phai xem thu DUNG Y HET ban render —
cach chac chan nhat la trinh duyet hien thi CHINH tam PNG ma engine se dung.
drawtext con khong tu xuong dong va rat kho thoat ky tu tieng Viet.

Chay bang python CO Pillow (xem find_studio_python trong webui.py), doc mot goi
JSON tren stdin:

    echo '{"text":"Xin chao","size":72,"out":"/tmp/a.png"}' | py text_render.py

Tra ve JSON {"ok":true,"font":<dung font mau khong>,"lines":n}.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TPL = ROOT / "templates"
W, H = 1080, 1920

# Cac gia tri mac dinh — trung voi phia web UI, doi mot ben phai doi ca hai.
DEF = {
    "text": "", "font": "Montserrat", "weight": "Bold", "size": 64,
    "color": "#FFFFFF", "align": "center", "x": 50.0, "y": 50.0, "w": 84.0,
    "line": 1.25, "stroke": 0.0, "scolor": "#000000", "shadow": 0.0,
    "box": "", "bpad": 24.0, "bround": 18.0, "upper": False,
    # Preset hieu ung dong (xem FX). Chuoi rong = the chu thuong, MOT tam PNG.
    "fx": "", "fxop": 80.0,
}

# ------------------------------------------------------------------ preset FX
# Mot the chu thuong la MOT tam PNG voi MOT cap hieu ung vao/ra. Preset thi ve
# ra BA tam — nen gradient, vach mau, va chu — de ban dung xep chung thanh ba
# lop phu co gio VAO lech nhau. Khong co cach nao khac de mot the chu co ba
# doan animation noi tiep: `fade`/`overlay` cua ffmpeg deu tinh tren ca mot
# input, muon ba nhip thi phai la ba input.
#
# Nho vay engine KHONG phai sua mot dong nao: no van chi thay ba lop phu text
# binh thuong. Cho gian nhip nam o ensure_texts() ben webui.py, va `stage`
# duoi day la ban khai duy nhat cho ca render lan khung xem thu.
#
#   part  ve gi     — ten tu do, moi preset mot bo
#   lag   tre bao nhieu khi VAO, tinh theo BOI SO cua thoi luong hieu ung
#   ain   ten hieu ung vao, phai co trong OV_FX cua make_tiktok.py
#
# `style` la bo kieu chu ma web UI GHI THANG vao clip luc chon preset — khong
# ep trong luc ve. Nho the moi con so (co chu, mau, be ngang) van sua duoc nhu
# mot the chu thuong, con preset chi them phan nen + vach.
#
# `sel` = lop nao lam KHUNG CHON tren khung xem thu. Voi `quote` thi nen phu
# kin khung nen chon no la khung chon om ca man hinh — phai la lop chu. Voi
# `card` thi nguoc lai: thu nguoi dung keo la ca cai the trang.
#
# Moi lop deu tra ve `box` = (x, y, w, h) tren khung 1080x1920 trong goi meta,
# va do la ban khai DUY NHAT ve cho dat: ca engine lan khung xem thu deu doc
# no chu khong ben nao tu tinh lay.
FX = {
    "quote": {
        "label": "Khối tím + vạch hồng",
        # gradient doc tu tren xuong: (vi tri 0..1, mau, do duc rieng cua stop)
        "grad": [[0.00, "#1E0677", 0.0],
                 [0.30, "#3A1679", 1.0],
                 [0.95, "#110039", 1.0]],
        "line_color": "#FF5089",
        "line_w": 8,          # be ngang vach (px cua khung 1080)
        "line_gap": 46,       # khoang tu vach toi mep trai o chu
        "style": {"font": "Montserrat", "weight": "SemiBold", "size": 48,
                  "color": "#FFFFFF", "align": "left", "upper": True,
                  # 675px / 1080px = 62.5%. x = 52.5 de ca cum (vach + khe +
                  # o chu 675px) nam giua khung: 1080/2 - 729/2 = 175.5 dung
                  # bang mep trai cua vach.
                  "w": 62.5, "x": 52.5, "y": 28.0,
                  # 55 / 48 = 1.1458 — dung line-height cua ban thiet ke
                  "line": 1.146,
                  "stroke": 0.0, "shadow": 0.0, "box": ""},
        "sel": "text",
        "stage": [{"part": "bg",   "lag": 0.0, "ain": "fade_t2b"},
                  {"part": "line", "lag": 0.6, "ain": "move_t2b"},
                  {"part": "text", "lag": 1.2, "ain": "move_l2r"}],
    },
    # The trang bo goc + icon ben trai + chu den. Khac `quote` o cho quan
    # trong nhat: no KHONG phu kin khung ma tu co theo noi dung — ca ba lop
    # deu la anh nho dat o mot cho cu the.
    "card": {
        "label": "Thẻ trắng + icon",
        "card": True,
        "card_bg": "#FFFFFF",
        # Bo goc CO DINH 30px cua khung 1080, khong phai % canh: ban thiet ke
        # khai 50 nhung the thi cao thap tuy so dong chu, ma cung mot ban kinh
        # tren mot the thap se doc ra thanh "vien thuoc" con tren the cao lai
        # ra goc gan vuong — nhin nhu bo goc bi meo tuy the.
        "card_round": 30,
        "pad_x": 50,          # dem trai/phai trong the
        "pad_y": 30,          # dem tren/duoi
        "gap": 50,            # khoang giua icon va chu
        # Icon la PNG dung san trong `files/fx/`, khong phai SVG: Pillow khong
        # doc duoc SVG, ma keo them mot bo rasterize (cairosvg / ImageMagick)
        # vao duong chay cua server la them mot phu thuoc chi de ve mot hinh
        # KHONG BAO GIO DOI. Muon thay hinh khac thi rasterize lai mot lan:
        #   magick -background none -density 800 <file>.svg -depth 8 -strip \
        #          files/fx/<ten>.png
        "icon": "dog.png",
        "icon_w": 106,        # 105.248 cua ban thiet ke, lam chan cho yuv420p
        "icon_h": 102,
        "sel": "bg",
        "style": {"font": "Montserrat", "weight": "Bold", "size": 48,
                  "color": "#000000", "align": "left", "upper": True,
                  # 677px / 1080px = 62.69% — day la be ngang TOI DA cua o
                  # chu; `hug` duoi day thu no lai bang dong dai nhat, dung
                  # nhu "Hug" cua Figma.
                  "w": 62.69, "x": 50.0, "y": 50.0, "line": 1.146,
                  "stroke": 0.0, "shadow": 0.0, "box": ""},
        "hug": True,
        "stage": [{"part": "bg",   "lag": 0.0, "ain": "fade_r2l"},
                  {"part": "icon", "lag": 0.6, "ain": "fade_b2t"},
                  {"part": "text", "lag": 1.2, "ain": "fade_l2r"}],
    },
}


def card_boxes(a, fx, bw, blockh):
    """Cho dat cua the trang / icon / khoi chu tren khung 1080x1920.

    The tu co theo noi dung (`Hug` ben Figma): be ngang = dem + icon + khe +
    chu + dem, chieu cao = dem + phan cao hon giua icon va khoi chu + dem.
    `x`/`y` cua clip la TAM cua the — nho vay keo tren khung xem thu van la
    keo ca cum, khong phai keo rieng mot manh.
    """
    px, py, gap = float(fx["pad_x"]), float(fx["pad_y"]), float(fx["gap"])
    iw, ih = float(fx["icon_w"]), float(fx["icon_h"])
    cw = px + iw + gap + bw + px
    ch = py + max(ih, blockh) + py
    cx = W * float(a["x"]) / 100.0 - cw / 2.0
    cy = H * float(a["y"]) / 100.0 - ch / 2.0
    return {
        "bg":   (cx, cy, cw, ch),
        # Icon can TREN va TRAI trong the, khong can giua doc: khoi chu co the
        # cao hon icon (nhieu dong) va luc do icon phai o tren cung.
        "icon": (cx + px, cy + py, iw, ih),
        "text": (cx + px + iw + gap, cy + py, bw, blockh),
    }


def even_box(b):
    """(x, y, w, h) voi w/h lam tron len so CHAN — yuv420p doi canh chan."""
    x, y, w, h = b
    return (round(x, 2), round(y, 2),
            max(2, int(round(w / 2)) * 2), max(2, int(round(h / 2)) * 2))


def content_box(img, pad=2):
    """Hop bao phan CO CHU cua mot tam PNG kin khung -> [x, y, w, h] hay None.

    Khac han khoa `box`: `box` noi "tam PNG CHINH LA co nay", con `cbox` noi
    "tam PNG kin khung, nhung chu chi nam trong vung nay". Engine cat theo
    `cbox` ngay trong do thi loc, TRUOC buoc `loop`, nen `loop`/`fade`/
    `overlay` chi con lam viec tren vung co chu thay vi tren mot khung
    1080x1920 RGBA (8,3 MB) cho suot ca timeline. Do duoc tren video 58s:
    4,36s moi lop kin khung so voi 0,24s moi lop nho.

    Tam PNG tren dia VAN kin khung, nen khung xem thu khong phai doi gi.

    Doc rieng kenh ALPHA: getbbox() cua ca anh tinh ca pixel co mau ma alpha
    bang 0, tuc bong do da tan het van bi tinh la co noi dung.
    """
    b = img.getchannel("A").getbbox()
    if not b:
        return None                       # the chu trong — de duong cu lo
    x0, y0, x1, y1 = b
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(W, x1 + pad), min(H, y1 + pad)
    # GOC phai la so CHAN, khong chi be ngang/chieu cao. `overlay` tron o
    # yuv420 nen mau duoc lay mau theo luoi 2x2; cat tu mot dong le la luoi
    # lech di mot, va chu ra khac han ban cu — do duoc lech toi 220/255 tren
    # 57% so diem anh trong o chu. Chan thi trung khit tung diem anh.
    x0, y0 = x0 - x0 % 2, y0 - y0 % 2
    w, h = max(2, x1 - x0), max(2, y1 - y0)
    w, h = w + w % 2, h + h % 2
    # Tran ra ngoai khung thi lui goc lai — van giu chan.
    if x0 + w > W:
        x0 = max(0, W - w) & ~1
    if y0 + h > H:
        y0 = max(0, H - h) & ~1
    return [int(x0), int(y0), int(min(w, W - x0)), int(min(h, H - y0))]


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


def font_dirs():
    """Moi thu muc co the chua font, uu tien font DI KEM du an."""
    out = []
    if TPL.is_dir():
        out += [d / "fonts" for d in sorted(TPL.iterdir()) if (d / "fonts").is_dir()]
    out += [Path.home() / "Library/Fonts", Path("/Library/Fonts"),
            Path.home() / ".local/share/fonts", Path.home() / ".fonts"]
    return [d for d in out if d.is_dir()]


def font_files(family):
    """(file tinh dung weight, file bien thien, file bat ky) cua mot ho font."""
    static, var, any_ = {}, [], []
    for d in font_dirs():
        for f in sorted(d.iterdir()):
            if f.suffix.lower() not in (".ttf", ".otf"):
                continue
            stem = f.stem
            if stem.startswith(family + "-"):
                static.setdefault(stem[len(family) + 1:].lower(), f)
                any_.append(f)
            elif stem == family or stem.startswith(family + "["):
                # Google Fonts nay chi con phat hanh dang bien thien:
                # Montserrat[wght].ttf, Inter[opsz,wght].ttf
                var.append(f)
                any_.append(f)
    return static, var, any_


def pick_font(family, weight, px):
    """Tra ve (font, dung_font_mau). Thieu font thi ve bang Arial cho khoi vo,
    va bao ra ngoai de UI canh bao — chu khong im lang doi mat nhan dien."""
    from PIL import ImageFont
    px = max(6, int(round(float(px))))
    family = (family or "Montserrat").strip()
    weight = (weight or "Regular").strip()
    static, var, any_ = font_files(family)

    f = static.get(weight.lower())
    if f:
        return ImageFont.truetype(str(f), px), True
    for v in var:
        try:
            fo = ImageFont.truetype(str(v), px)
            fo.set_variation_by_name(weight)
            return fo, True
        except Exception:
            try:
                return ImageFont.truetype(str(v), px), True
            except Exception:
                continue
    if any_:
        # co ho font nhung khong co dung do day nay — van hon la roi ve Arial
        return ImageFont.truetype(str(any_[0]), px), True

    heavy = any(k in weight.lower() for k in ("bold", "black", "heavy"))
    return fallback_font(heavy, px), False


def rgba(c, default=(255, 255, 255, 255)):
    """#RGB / #RRGGBB / #RRGGBBAA -> tuple. Chuoi rong = khong ve."""
    s = str(c or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) == 6:
        s += "ff"
    if len(s) != 8:
        return default
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
    except ValueError:
        return default


def wrap(draw, text, font, max_w):
    """Xuong dong theo be ngang THAT cua chu. Giu nguyen cac dau xuong dong ma
    nguoi dung tu go."""
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split():
            cand = f"{cur} {word}".strip()
            if not cur or draw.textlength(cand, font=font) <= max_w:
                cur = cand
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines or [""]


# Be ngang o wrap khi de AUTO (w <= 0): xuong dong o gan het khung, roi thu
# gon o lai bang dung dong dai nhat. Ket qua: o wrap OM SAT chu — khung chon
# tren ban dung vi vay bang dung do dai chu, va keo hai tay nam vao la chu
# xuong dong ngay chu khong phai keo qua mot khoang trong vo hinh truoc.
AUTO_MAX = 94.0


def box_w(draw, a, font):
    """Be ngang o wrap (pixel) va danh sach dong, da xu ly che do AUTO."""
    auto = float(a["w"]) <= 0
    bw = W * (AUTO_MAX if auto else float(a["w"])) / 100.0
    lines = wrap(draw, a["text"], font, bw)
    if auto:
        bw = max(1.0, max(draw.textlength(ln, font=font) for ln in lines))
    return bw, lines


def grad_col(stops, p):
    """Mau RGBA cua gradient tai vi tri p (0 = dinh khung, 1 = day khung)."""
    if p <= stops[0][0]:
        r, g, b, _ = rgba(stops[0][1])
        return (r, g, b, stops[0][2])
    for (p0, c0, a0), (p1, c1, a1) in zip(stops, stops[1:]):
        if p <= p1:
            t = (p - p0) / (p1 - p0) if p1 > p0 else 1.0
            x0, x1 = rgba(c0), rgba(c1)
            return tuple(x0[i] + (x1[i] - x0[i]) * t for i in range(3)) \
                + (a0 + (a1 - a0) * t,)
    r, g, b, _ = rgba(stops[-1][1])
    return (r, g, b, stops[-1][2])


# Be ngang tam gradient nen. Gradient chi doi theo truc DOC nen mot dai hep
# keo ngang ra la ra dung tam phu kin khung — khong mat mot pixel nao.
#
# Va day khong phai chuyen toi uu vun: mot the chu dung preset no ra BA the
# <img>, moi tam 1080x1920 la 8,3 MB bitmap trong trinh duyet. Project cua
# nguoi dung co 5 the chu -> 15 tam -> 124 MB, cong hang chuc the <video>
# thumbnail, va tab Chrome chet voi "Aw, Snap! ma loi 5" (het bo nho). Ha
# xuong 2px thi tam nen chi con 15 KB.
#
# 2 chu khong phai 1: yuv420p doi be ngang va chieu cao CHAN, ma engine dan
# thang tam nay vao do thi loc.
GRAD_W = 2


def grad_img(stops, op):
    """Dai gradient doc GRAD_W x 1920. `op` = do duc chung (0..1)."""
    from PIL import Image
    col = []
    for y in range(H):
        r, g, b, a = grad_col(stops, y / (H - 1))
        col.append((int(round(r)), int(round(g)), int(round(b)),
                    int(round(max(0.0, min(1.0, a * op)) * 255))))
    im = Image.new("RGBA", (1, H))
    im.putdata(col)
    return im.resize((GRAD_W, H), Image.NEAREST)


def line_x(a, fx, bw):
    """Mep trai cua vach, tinh bang pixel khung. `bw` = be ngang o wrap (px)."""
    bl = W * float(a["x"]) / 100.0 - bw / 2.0
    return bl - float(fx["line_gap"]) - float(fx["line_w"])


def icon_img(fx, w, h):
    """Icon cua preset, da thu ve dung co. PNG dung san trong `files/fx/`."""
    from PIL import Image
    p = Path(__file__).resolve().parent / "fx" / str(fx["icon"])
    im = Image.open(p).convert("RGBA")
    return im.resize((int(w), int(h)), Image.LANCZOS)


def layout(draw, a, size):
    """Do khoi chu o mot co chu: (lines, font, line_height, ascent, cao khoi)."""
    font, real = pick_font(a["font"], a["weight"], size)
    bw, lines = box_w(draw, a, font)
    asc, desc = font.getmetrics()
    lh = size * float(a["line"])
    return lines, font, real, lh, asc, (len(lines) - 1) * lh + asc + desc


def main():
    from PIL import Image, ImageDraw, ImageFilter
    a = dict(DEF, **json.load(sys.stdin))
    out = Path(a["out"])
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fx = FX.get(str(a.get("fx") or "").strip())
    part = str(a.get("part") or "").strip()

    if fx and part == "bg" and not fx.get("card"):
        # Nen cua `quote` KHONG dinh gi toi chu — ve truoc va thoat luon, khoi
        # phai di qua ca duong do chu (va khoi bi chan boi nhanh "chua go chu
        # nao"). Nen cua `card` thi nguoc lai: no om lay khoi chu nen phai doi
        # do xong moi ve duoc.
        op = max(0.0, min(100.0, float(a.get("fxop", 80)))) / 100.0
        out.parent.mkdir(parents=True, exist_ok=True)
        grad_img(fx["grad"], op).save(out, "PNG")
        # `box` = cho dat tam nay tren khung 1080x1920. Anh nguon hep hon o
        # dat nen engine se scale no ra — xem overlay_items().
        json.dump({"ok": True, "font": True, "lines": 0,
                   "box": [0, 0, W, H]}, sys.stdout)
        return

    text = str(a["text"] or "")
    if a.get("upper"):
        text = text.upper()
    a["text"] = text
    if not text.strip():
        out.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out, "PNG")
        json.dump({"ok": True, "font": True, "lines": 0}, sys.stdout)
        return

    d = ImageDraw.Draw(canvas)
    size = max(8.0, float(a["size"]))
    lines, font, real, lh, asc, blockh = layout(d, a, size)
    # Chu qua nhieu so voi co da chon thi thu nho dan — tran ra ngoai khung
    # 1920px la mat han phan duoi, nguoi dung khong hieu vi sao.
    while blockh > H * 0.92 and size > 10:
        size = max(10.0, size * 0.94)
        lines, font, real, lh, asc, blockh = layout(d, a, size)

    bw, _ = box_w(d, a, font)
    bl = W * float(a["x"]) / 100.0 - bw / 2.0
    top = H * float(a["y"]) / 100.0 - blockh / 2.0
    align = a["align"]

    cbox = None
    if fx and fx.get("card"):
        # "Hug" cua Figma: o chu xuong dong o be ngang toi da roi THU LAI bang
        # dong dai nhat. Khong thu thi mot dong ngan van keo the trang rong
        # het 677px va the nhin nhu bi thua mot mang trong ben phai.
        if fx.get("hug"):
            bw = max(1.0, max(d.textlength(ln, font=font) for ln in lines))
        cbox = card_boxes(a, fx, bw, blockh)
        # Chu can TREN-TRAI trong o cua no, khong phai giua khung nhu the chu
        # thuong — `bl`/`top` o tren tinh theo tam, phai dat lai.
        bl, top = cbox["text"][0], cbox["text"][1]

        if part == "bg":
            x, y, cw, ch = even_box(cbox["bg"])
            card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            r = max(0.0, min(float(fx["card_round"]), cw / 2.0, ch / 2.0))
            ImageDraw.Draw(card).rounded_rectangle(
                [0, 0, cw - 1, ch - 1], radius=r, fill=rgba(fx["card_bg"]))
            out.parent.mkdir(parents=True, exist_ok=True)
            card.save(out, "PNG")
            json.dump({"ok": True, "font": real, "lines": len(lines),
                       "size": round(size, 1), "w": round(bw / W * 100.0, 2),
                       "box": [x, y, cw, ch]}, sys.stdout)
            return

        if part == "icon":
            x, y, iw, ih = even_box(cbox["icon"])
            out.parent.mkdir(parents=True, exist_ok=True)
            icon_img(fx, iw, ih).save(out, "PNG")
            json.dump({"ok": True, "font": real, "lines": len(lines),
                       "size": round(size, 1), "w": round(bw / W * 100.0, 2),
                       "box": [x, y, iw, ih]}, sys.stdout)
            return

    if fx and part == "line":
        # Vach nam BEN TRAI o chu va cao dung bang khoi chu. Phai di qua y
        # nguyen doan do khoi chu o tren (ke ca vong thu nho co chu) thi hai
        # tam PNG moi khop nhau tung pixel — day la ly do khong tach ra mot
        # ham rieng chi ve hinh chu nhat.
        #
        # Tam nay chi rong bang chinh vach chu KHONG kin khung: mot hinh chu
        # nhat 8px ma tra ve mot PNG 1080x1920 la 8,3 MB bitmap trong trinh
        # duyet cho moi the chu. Xem chu thich o GRAD_W.
        lw = max(2, int(round(float(fx["line_w"]) / 2)) * 2)   # chan cho yuv420p
        x0 = max(0.0, min(W - lw, line_x(a, fx, bw)))
        y0 = max(0.0, min(H - 2.0, top))
        y1 = max(y0 + 2.0, min(float(H), top + blockh))
        strip = Image.new("RGBA", (lw, H), (0, 0, 0, 0))
        ImageDraw.Draw(strip).rectangle([0, y0, lw - 1, y1], fill=rgba(fx["line_color"]))
        out.parent.mkdir(parents=True, exist_ok=True)
        strip.save(out, "PNG")
        json.dump({"ok": True, "font": real, "lines": len(lines),
                   "size": round(size, 1), "w": round(bw / W * 100.0, 2),
                   "box": [round(x0, 2), 0, lw, H]}, sys.stdout)
        return

    xs = []
    for ln in lines:
        lw = d.textlength(ln, font=font)
        xs.append(bl if align == "left" else
                  bl + bw - lw if align == "right" else bl + (bw - lw) / 2.0)

    box = rgba(a["box"], (0, 0, 0, 0)) if str(a["box"]).strip() else None
    if box:
        pad = float(a["bpad"])
        x0 = min(xs) - pad
        x1 = max(x + d.textlength(ln, font=font)
                 for x, ln in zip(xs, lines)) + pad
        r = max(0.0, min(float(a["bround"]), (x1 - x0) / 2, (blockh + 2 * pad) / 2))
        ImageDraw.Draw(canvas).rounded_rectangle(
            [x0, top - pad, x1, top + blockh + pad], radius=r, fill=box)

    fill = rgba(a["color"])
    sw = max(0.0, float(a["stroke"]))
    sc = rgba(a["scolor"], (0, 0, 0, 255))

    def paint(target, dx=0.0, dy=0.0, color=None, stroke_only=False):
        dr = ImageDraw.Draw(target)
        for i, ln in enumerate(lines):
            dr.text((xs[i] + dx, top + asc + i * lh + dy), ln, font=font,
                    fill=color if color else fill, anchor="ls",
                    stroke_width=int(round(sw)) if sw >= 1 else 0,
                    stroke_fill=(color if stroke_only else sc) if sw >= 1 else None)

    sh = float(a["shadow"])
    if sh > 0:
        # Bong do ve tren mot lop rieng roi lam mo — ve thang len canvas thi
        # phan chu chinh se de len bong da bi mo, vien chu bi banh ra.
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paint(lay, sh, sh, (0, 0, 0, 165), stroke_only=True)
        canvas.alpha_composite(lay.filter(ImageFilter.GaussianBlur(sh * 0.8)))
    paint(canvas)

    meta = {"ok": True, "font": real, "lines": len(lines),
            # `w` la be ngang o wrap THUC TE dang dung (% khung) — o che do
            # AUTO no la do dai chu do duoc, va ban dung lay dung so nay lam
            # khung chon.
            "size": round(size, 1), "w": round(bw / W * 100.0, 2)}
    if cbox:
        # The chu cua `card` chi la mot manh nho tren khung. Ve tren canvas
        # kin khung roi CAT ra — de nguyen ca khung thi lai la 8,3 MB bitmap
        # cho moi the chu, dung cai da lam tab Chrome chet (xem GRAD_W).
        x, y, tw, th = even_box(cbox["text"])
        canvas = canvas.crop((int(round(x)), int(round(y)),
                              int(round(x)) + tw, int(round(y)) + th))
        meta["box"] = [x, y, tw, th]
    else:
        # Tam nay KIN KHUNG. Khong cat file (khung xem thu dang doc alpha cua
        # no), chi noi cho engine biet chu nam o dau de no cat trong do thi loc.
        meta["box"] = [0, 0, W, H]
        cb = content_box(canvas)
        if cb:
            meta["cbox"] = cb
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, "PNG")
    json.dump(meta, sys.stdout)


if __name__ == "__main__":
    main()
