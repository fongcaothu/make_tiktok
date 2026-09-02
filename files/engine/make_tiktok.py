#!/usr/bin/env python3
"""
make_tiktok.py v2 — Ghep 1 folder tin tuc thanh video doc 1080x1920 dang TikTok.

CAU TRUC FOLDER:
    tin-01/
        hook_5s.png     <- lop de len tren, 5 giay dau (ten bat dau bang "hook")
        voice*.wav      <- mot hoac nhieu nguon giong doc
        music*.mp3      <- mot hoac nhieu nguon nhac (TUY CHON)
        01.png  02.jpg  03.mp4 ...   <- source theo thu tu xuat hien

VI DU:
    python make_tiktok.py "~/Desktop/tin-01"
    python make_tiktok.py "~/Desktop/tin-01" --transition fade
    python make_tiktok.py "~/Desktop" --batch --seed 7

Yeu cau: Python 3.8+ va FFmpeg (ffmpeg + ffprobe trong PATH).
"""

import argparse
import concurrent.futures as futures
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

W, H, FPS = 1080, 1920, 30
# KHONG co ".avif": `-loop 1` la tuy chon cua demuxer image2, ma AVIF di vao
# demuxer mov -> "Option loop not found", hong ca lan render. article.py doi
# AVIF sang JPEG ngay luc tai ve (to_jpeg()), nen den day khong con file .avif.
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VID_EXT = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
AUD_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}

TAIL = 0.8            # giay dem sau khi voice ket thuc
MIN_CLIP = 1.8        # canh ngan nhat
MAX_CLIP = 6.0        # canh dai nhat -> vuot nguong thi dung lai source
VIDEO_WEIGHT = 1.7    # clip video duoc chia thoi luong nhieu hon anh tinh
VOICE_LUFS = -16      # chuan hoa do to giong doc
MAX_UPSCALE = 2.0     # khong phong source qua 2x -> vuot la be nhoe
FORCE_AMT = 0.10
HOOK_FADE = 0.5       # giay: the hook mo dan roi tat, khong bien mat dot ngot
PAN_OVER = 1.18       # pan_*: phong them bao nhieu de con cho truot (xem _pan)
PAN_AR_CAP = 4        # ty le toi da cua source truoc khi pan — xem pan_chain()
PRECROP = (f"crop=w='min(iw,ih*{PAN_AR_CAP})':h='min(ih,iw*{PAN_AR_CAP})'")

# Bao nhieu canh duoc dung CUNG LUC. Moi canh la mot lenh ffmpeg rieng, ghi ra
# mot file rieng, khong canh nao doc ket qua cua canh khac — nen chay song song
# duoc. Mot lenh x264 don doc khong bao gio an het may (do duoc 372% tren 8
# nhan), phan con lai la doc anh + zoompan chay mot luong.
# Khong tha het co: moi tien trinh con tu mo ~1.5x so nhan luong x264, 8 tien
# trinh la ~96 luong tren 8 nhan, doi luong an het phan vua gianh duoc.
SCENE_JOBS = max(1, min(4, (os.cpu_count() or 4)))
                      # FORCE_AMT: anh qua nho ma NGUOI DUNG van chon chuyen dong:
                      # cho muon bien do nay, chap nhan net kem hon chut.
                      # Tu dong chon thi van de tinh (xem pick_motion).


# ----------------------------------------------------------------- helpers
_PROBE_CACHE = {}
_PROBE_LOCK = threading.Lock()
_PROBE_MAX = 512


# File nguon hong (header doc duoc nhung du lieu khung trong/loi) co the lam
# mot bo loc nhu zoompan lap vo tan — da do duoc that: mot canh ~4s treo
# ffmpeg hon 15 phut, an 100% CPU, khong bao gio tu thoat, va khong co gi
# canh bao ca ThreadPoolExecutor ben chan_scenes(). 180s gap 30-60 lan thoi
# gian mot canh binh thuong can (1-5s), va van gap hon buoc nang nhat tung
# do duoc (~103s, 22 lop phu kin khung) — khong dung false-positive tren viec
# dang lam that, chi chan dung cai treo vo han.
RUN_TIMEOUT = 180


def run(cmd, timeout=RUN_TIMEOUT):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        # subprocess.run() da tu SIGKILL va cho tien trinh con thoat truoc khi
        # nem loi nay, nen khong con tien trinh mo coi nao o day.
        raise RuntimeError(
            f"ffmpeg khong phan hoi sau {timeout}s — rat co the file nguon bi "
            f"hong (doc duoc header nhung du lieu khung trong/loi). Lenh: "
            + " ".join(cmd[:4]) + " ...")
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "ignore")[-1200:])
    return p.stdout.decode("utf-8", "ignore")


def probe(path, streams=False):
    """Doc ffprobe, cache theo danh tinh hien tai cua file.

    Web UI can cung metadata mot source cho motion_menu(), zoom_room() va
    preview. Khong cache thi mot click project goi ffprobe 3 lan/anh; 10 anh
    mat hon mot giay truoc khi timeline hien. mtime_ns + size lam file vua bi
    thay the tu vo hieu cache, khong can nut lam moi rieng.
    """
    p = Path(path)
    try:
        st = p.stat()
        key = (str(p.resolve()), st.st_mtime_ns, st.st_size, bool(streams))
    except OSError:
        key = (str(p), 0, 0, bool(streams))
    with _PROBE_LOCK:
        got = _PROBE_CACHE.get(key)
    if got is not None:
        return got
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format"]
    if streams:
        cmd += ["-show_streams"]
    got = json.loads(run(cmd + [str(p)]))
    with _PROBE_LOCK:
        if len(_PROBE_CACHE) >= _PROBE_MAX:
            _PROBE_CACHE.clear()
        _PROBE_CACHE[key] = got
    return got


def duration_of(path):
    return float(probe(path)["format"]["duration"])


def image_dims(path):
    """Doc kich thuoc anh tu header, khong khoi dong ffprobe.

    Web UI goi dims_of nhieu lan khi mo project. Anh tinh khong can mot process
    ngoai chi de lay hai so; format la/EXIF qua lon thi tra (0, 0) de fallback
    sang ffprobe nhu cu.
    """
    try:
        with Path(path).open("rb") as f:
            b = f.read(65536)
    except OSError:
        return 0, 0
    if b[:8] == b"\x89PNG\r\n\x1a\n" and b[12:16] == b"IHDR":
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:2] == b"BM" and len(b) >= 26:
        return abs(int.from_bytes(b[18:22], "little", signed=True)), \
               abs(int.from_bytes(b[22:26], "little", signed=True))
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        c = b[12:16]
        if c == b"VP8 " and len(b) >= 30:
            return (int.from_bytes(b[26:28], "little") & 0x3FFF,
                    int.from_bytes(b[28:30], "little") & 0x3FFF)
        if c == b"VP8L" and len(b) >= 25:
            n = int.from_bytes(b[21:25], "little")
            return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
        if c == b"VP8X" and len(b) >= 30:
            return (int.from_bytes(b[24:27], "little") + 1,
                    int.from_bytes(b[27:30], "little") + 1)
    if b[:2] == b"\xff\xd8":
        i, n = 2, len(b)
        while i + 9 < n:
            if b[i] != 0xFF:
                i += 1
                continue
            marker = b[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = int.from_bytes(b[i + 2:i + 4], "big")
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                return (int.from_bytes(b[i + 7:i + 9], "big"),
                        int.from_bytes(b[i + 5:i + 7], "big"))
            if seg <= 0:
                break
            i += 2 + seg
    return 0, 0


def dims_of(path):
    if Path(path).suffix.lower() in IMG_EXT:
        w, h = image_dims(path)
        if w and h:
            return w, h
    for s in probe(path, streams=True).get("streams", []):
        if s.get("codec_type") == "video":
            return int(s["width"]), int(s["height"])
    return W, H


def has_audio(path):
    return any(s.get("codec_type") == "audio"
               for s in probe(path, streams=True).get("streams", []))


def db(x):
    return 10 ** (x / 20.0)


def is_img(p):
    return p.suffix.lower() in IMG_EXT


# ----------------------------------------------------------------- motion
# Khung nen: source giu nguyen ti le, phan thua lap bang chinh no da blur.
ALIGNS = {"center": "(H-h)/2", "top": "0", "bottom": "H-h"}


def sc_frac(scale):
    """Co cua anh nguon trong khung: 100 = vua khung. Kep 5..400."""
    return max(5.0, min(400.0, float(scale if scale is not None else 100))) / 100.0


def fit(align="center", bg=False, scale=100):
    """Chuoi dua source ve khung {W}x{H} ma khong meo.

    align  cho biet dat anh sat mep tren / duoi hay giua khung.
    scale  co cua anh nguon so voi khung: 100 = vua khung nhu cu, nho hon thi
           lo them nen, lon hon thi tran ra ngoai va bi overlay xen — dung y
           nghia "phong to canh".
    bg=True: nen lay tu [bgi] (anh nen nguoi dung chon) thay vi blur chinh no.
    """
    y = ALIGNS.get(align, ALIGNS["center"])
    s = sc_frac(scale)
    # Nen VAN phu kin {W}x{H} du anh nguon co nho di — phan lo ra la nen blur
    # (hoac anh nen), khong phai mau den.
    fw, fh = max(2, int(round(W * s))), max(2, int(round(H * s)))
    if bg:
        return (f"scale={fw}:{fh}:force_original_aspect_ratio=decrease[fg];"
                f"[bgi]scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H},setsar=1[bg];"
                f"[bg][fg]overlay=(W-w)/2:{y},setsar=1")
    return ("split[bgs][fgs];"
            f"[bgs]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},gblur=sigma=28,eq=brightness=-0.06[bg];"
            f"[fgs]scale={fw}:{fh}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:{y},setsar=1")


FIT = fit()


def _kb(dur, z0, z1, xmode, ymode, vid=False, ft=None):
    """Ken Burns tren khung letterbox (zoompan).

    'd' cua zoompan = so frame XUAT RA cho moi frame DAU VAO. Anh tinh thi d=n
    (mot frame keo dai ca canh) moi dung. Nhung voi VIDEO, d=n se lay frame dau
    tien nhan ra suot canh -> hinh dong bang trong khi zoom van chay. Video phai
    dung d=1: moi frame vao ra dung mot frame.
    """
    return f"{ft or FIT},{_zp(dur, z0, z1, xmode, ymode, vid, W, H)}"


def _zp(dur, z0, z1, xmode, ymode, vid, w, h):
    """Rieng phan zoompan, tren khung w x h bat ky."""
    n = max(2, int(round(dur * FPS)))
    z = f"{z0:.3f}+({z1 - z0:.3f})*on/{n}"
    xs = {"c": "iw/2-(iw/zoom/2)",
          "l2r": f"(iw-iw/zoom)*on/{n}",
          "r2l": f"(iw-iw/zoom)*(1-on/{n})"}[xmode]
    ys = {"c": "ih/2-(ih/zoom/2)",
          "d2u": f"(ih-ih/zoom)*(1-on/{n})"}[ymode]
    return (f"fps={FPS},scale={w * 2}:{h * 2},"
            f"zoompan=z='{z}':d={1 if vid else n}:x='{xs}':y='{ys}':"
            f"s={w}x{h}:fps={FPS}")


def pan_box(bw, bh, axis):
    """Khung PHU BI cho mot lan pan tren hop bw x bh.

    Doi chieu pan phai du ra PAN_OVER de con cho truot; chieu con lai chi can
    phu kin hop. Dua ca hai vao mot lan `scale=...:force_original_aspect_ratio=
    increase` la anh CHAC CHAN phu kin hop, ty le giu nguyen, va crop sau do
    khong bao gio doi mot canh lon hon anh co.
    """
    if axis == "h":
        return max(bw + 2, int(round(bw * PAN_OVER))), bh
    return bw, max(bh + 2, int(round(bh * PAN_OVER)))


def pan_chain(dur, axis, reverse, bw=W, bh=H):
    """Chuoi loc cua mot lan pan, chay duoc voi MOI ty le anh.

    Ban cu la `scale=-2:{H}` roi `crop={W}:{H}` — chi dung khi anh du ngang.
    Anh doc thi sau scale be ngang con ~886px, crop doi 1080 va ffmpeg giet CA
    ban render ("Invalid too big or non positive size for width"). Vi vay web UI
    phai khoa bon chuyen dong nay lai, va nguoi dung khong bao gio dung duoc.

    Cach dung la scale theo kieu PHU KIN (`increase`) mot hop da cong san phan
    du ra de truot — xem pan_box(). Anh doc lia ngang thi bi cat sau hon, do la
    dung nghia "kin khung", nhung khong con truong hop nao chet.

    `PRECROP` chan ty le cuc doan: anh 4000x3 phai phong 640 lan moi phu kin
    chieu cao, ra mot khung trung gian 2.5 trieu pixel be ngang -> ffmpeg bao
    "Picture size invalid". Cat giua cho ty le nam trong [1/4, 4] truoc thi moi
    ty le deu qua duoc, ma anh that (0.3..3) khong bi dong toi.
    """
    a, b = (0.9, -0.8) if reverse else (0.1, 0.8)
    sw, sh = pan_box(bw, bh, axis)
    fill = (f"{PRECROP},scale={sw}:{sh}:force_original_aspect_ratio=increase:"
            f"force_divisible_by=2")
    if axis == "h":
        e = f"(iw-ow)*({a}+({b})*t/{dur:.3f})"
        return f"{fill},crop={bw}:{bh}:x='{e}':y=(ih-oh)/2,setsar=1,fps={FPS}"
    e = f"(ih-oh)*({a}+({b})*t/{dur:.3f})"
    return f"{fill},crop={bw}:{bh}:x=(iw-ow)/2:y='{e}',setsar=1,fps={FPS}"


def _pan(dur, axis, reverse):
    """Pan that: crop full-bleed roi truot. Khong co vien blur."""
    return pan_chain(dur, axis, reverse, W, H)


# ft = chuoi fit da tinh san (theo can le + co dung anh nen khong). Cac motion
# pan_* cat full-bleed nen khong co vien -> can le va anh nen khong anh huong.
MOTIONS = {
    "zoom_in":   lambda d, a, v=False, ft=None: _kb(d, 1.0, 1.0 + a, "c", "c", v, ft),
    "zoom_out":  lambda d, a, v=False, ft=None: _kb(d, 1.0 + a, 1.0, "c", "c", v, ft),
    "drift_l2r": lambda d, a, v=False, ft=None: _kb(d, 1.0 + a * .6, 1.0 + a, "l2r", "c", v, ft),
    "drift_r2l": lambda d, a, v=False, ft=None: _kb(d, 1.0 + a, 1.0 + a * .6, "r2l", "c", v, ft),
    "drift_up":  lambda d, a, v=False, ft=None: _kb(d, 1.0 + a * .6, 1.0 + a, "c", "d2u", v, ft),
    "pan_lr":    lambda d, a, v=False, ft=None: _pan(d, "h", False),
    "pan_rl":    lambda d, a, v=False, ft=None: _pan(d, "h", True),
    "pan_ud":    lambda d, a, v=False, ft=None: _pan(d, "v", False),
    "pan_du":    lambda d, a, v=False, ft=None: _pan(d, "v", True),
    "still":     lambda d, a, v=False, ft=None: f"{ft or FIT},fps={FPS}",
}
# Tham so Ken Burns theo tung motion; dung lai duoc cho duong "nen dung im".
KBP = {
    "zoom_in":   lambda a: (1.0, 1.0 + a, "c", "c"),
    "zoom_out":  lambda a: (1.0 + a, 1.0, "c", "c"),
    "drift_l2r": lambda a: (1.0 + a * .6, 1.0 + a, "l2r", "c"),
    "drift_r2l": lambda a: (1.0 + a, 1.0 + a * .6, "r2l", "c"),
    "drift_up":  lambda a: (1.0 + a * .6, 1.0 + a, "c", "d2u"),
}
USES_FIT = {"zoom_in", "zoom_out", "drift_l2r", "drift_r2l", "drift_up", "still"}


def fit_size(path, scale=100):
    """Kich thuoc anh nguon sau khi thu vua khung {W}x{H} ma khong meo."""
    w, h = dims_of(path)
    if not w or not h:
        return W, H
    s = sc_frac(scale)
    k = min(W * s / w, H * s / h)
    return max(2, int(round(w * k / 2)) * 2), max(2, int(round(h * k / 2)) * 2)


def zoom_room(path, want=0.16):
    """Con bao nhieu bien do zoom truoc khi source bi phong qua nguong."""
    w, h = dims_of(path)
    fit = min(W / w, H / h)
    return max(0.0, min(want, MAX_UPSCALE / fit - 1.0))


def pan_upscale(path, motion, bw=W, bh=H):
    """Source bi phong bao nhieu lan khi pan `motion` tren hop bw x bh.

    Dung cho DUY NHAT mot viec: danh dau chat luong. Moi pan_* deu CHAY duoc
    voi moi ty le (xem pan_chain); con so nay chi noi truoc la se be den dau.
    """
    w, h = dims_of(path)
    if not w or not h:
        return 1.0
    ar = max(1 / PAN_AR_CAP, min(PAN_AR_CAP, w / h))   # PRECROP cat truoc
    w, h = (h * ar, h) if w / h > ar else (w, w / ar)
    sw, sh = pan_box(bw, bh, "h" if motion in ("pan_lr", "pan_rl") else "v")
    return max(sw / w, sh / h)


def motion_menu(path):
    """Chuyen dong nao HOP voi anh nay — khong phai chuyen dong nao chay duoc.

    Moi chuyen dong trong MOTIONS deu chay duoc voi moi anh. Bang nay chi tra
    loi cau "de may tu chon thi nen chon gi", va web UI dua vao no de danh dau
    nhung kieu se lam anh be. Nguoi dung van chon duoc moi kieu.
    """
    if not is_img(path):
        return ["still"]                       # video da co chuyen dong san
    menu = []
    if zoom_room(path) >= 0.04:                # du pixel de zoom ma khong be
        menu += ["zoom_in", "zoom_out", "drift_l2r", "drift_r2l", "drift_up"]
    # pan that rat ton pixel: no cat kin khung nen khong duoc phep letterbox.
    menu += [m for m in ("pan_lr", "pan_rl", "pan_ud", "pan_du")
             if pan_upscale(path, m) <= MAX_UPSCALE]
    return menu or ["still"]                   # anh qua nho -> de yen con hon lam be


def choose_motion(path, want, cfg, rng, prev):
    """want = chuyen dong do plan chi dinh; khong co thi tu chon."""
    if cfg.no_motion:
        return "still"
    if want and want in MOTIONS:
        # Plan chi dinh gi thi ra day, KHONG doi. Truoc kia pan_* bi doi sang
        # kieu khac khi anh khong du be ngang, vi _pan() cu se giet ca ban
        # render; pan_chain() gio chay duoc voi moi ty le nen khong con ly do
        # nao de dap len lua chon cua nguoi dung. Chi canh bao khi se be.
        if want.startswith("pan_"):
            k = pan_upscale(path, want)
            if k > MAX_UPSCALE:
                print(f"    ! {path.name} ({'x'.join(map(str, dims_of(path)))})"
                      f" phai phong {k:.1f}x cho '{want}' -> hoi kem net")
        return want
    return pick_motion(path, rng, prev)


def forced_amt(path, motion, chosen):
    """Bien do zoom/drift. Anh nho ma nguoi dung tu chon chuyen dong thi van cho
    chay — vi drift lay bien do truot tu chinh bien do zoom, zoom=0 la dung im."""
    if motion == "still":
        return None
    room = zoom_room(path)
    if chosen and room < 0.04:
        print(f"    ! {path.name} nho ({'x'.join(map(str, dims_of(path)))}), "
              f"'{motion}' phai phong them -> hoi kem net")
        return FORCE_AMT
    return None


def pick_motion(path, rng, prev):
    menu = motion_menu(path)
    ch = [m for m in menu if m != prev] or menu
    if prev and prev.startswith("pan"):        # khong hai pan that lien tiep
        soft = [m for m in ch if not m.startswith("pan")]
        ch = soft or ch
    return rng.choice(ch)


# ----------------------------------------------------------------- clips
AFMT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
VENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(FPS)]
AENC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
NULLA = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
# Concat o stitch() copy luong H.264. Chi dat `-pix_fmt yuv420p` o encoder
# khong du: JPEG co the ra yuvj420p/full-range/bt470bg, PNG lai ra
# yuv420p/limited/bt709. Decoder se doi thuoc tinh frame ngay giua timeline;
# filter overlay voi -reinit_filter 0 dung chinh tai ranh gioi do va de lai
# mot MP4 cut ngan. Chuyen range/matrix that su roi gan mot bo metadata duy
# nhat ngay trong TUNG scene truoc khi concat.
COLOR_NORM = ("scale=iw:ih:in_range=auto:out_range=limited:"
              "out_color_matrix=bt709,format=yuv420p,"
              "setparams=range=limited:color_primaries=bt709:"
              "color_trc=bt709:colorspace=bt709")


def seek_in(src, dur, start):
    """Doan video nao duoc lay: cat tu 'start' neu du dai, khong thi loop ca file.

    Kep start lai de doan luon nam gon trong file — tranh phai dua vao hanh vi
    nhap nhang cua -stream_loop khi cham day file.
    """
    vd = duration_of(src)
    if dur <= vd - 0.05:
        s = max(0.0, min(float(start or 0.0), vd - dur))
        return ["-ss", f"{s:.3f}", "-i", str(src)]
    return ["-stream_loop", "-1", "-i", str(src)]   # canh dai hon ca clip


def scene_is_custom(o):
    """Plan cu khong co cac khoa nay phai di nguyen duong render cu."""
    o = o or {}
    return bool(o.get("frame") or o.get("x") is not None or o.get("y") is not None
                or o.get("crop") or float(o.get("round") or 0) > 0
                or o.get("anim_in") not in (None, "none")
                or o.get("anim_out") not in (None, "none"))


def build_custom_scene(src, dur, out, motion, nat_db, start, amt, align,
                       bgimg, scale, opts):
    """Dung Canh chinh nhu mot frame co the dat/crop/bo goc tren canvas.

    Day la nhanh co chu dich: plan cu van qua build_clip() cu de khong doi mot
    pixel. Khi nguoi dung keo khung scene, source thanh foreground tren nen
    blur/anh nen, cung he toa do va hieu ung voi B-roll.
    """
    iw, ih = dims_of(src)
    box = crop_box(iw, ih, crop_ratio(opts.get("crop")))
    cw, ch = (box[0], box[1]) if box else (iw, ih)
    sf = sc_frac(scale)
    k = min(W / max(1, cw), H / max(1, ch)) * sf
    fw = max(2, int(round(cw * k / 2)) * 2)
    fh = max(2, int(round(ch * k / 2)) * 2)
    xpc = float(opts.get("x", 50))
    if opts.get("y") is None:
        ypc = fh / H * 50 if align == "top" else \
              100 - fh / H * 50 if align == "bottom" else 50.0
    else:
        ypc = float(opts.get("y"))
    x = W * xpc / 100 - fw / 2
    y = H * ypc / 100 - fh / 2

    cmd = ["ffmpeg", "-y"]
    if is_img(src):
        cmd += ["-loop", "1", "-framerate", str(FPS), "-i", str(src)]
    else:
        cmd += seek_in(src, dur, start)

    fc = []
    next_i = 1
    if bgimg:
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}",
                "-i", str(bgimg)]
        fc.append(f"[{next_i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
                  f"crop={W}:{H},setsar=1,fps={FPS}[bg]")
        fg_in = "[0:v]"
        next_i += 1
    else:
        fc.append(f"[0:v]split=2[bgs][fgs];[bgs]scale={W}:{H}:"
                  f"force_original_aspect_ratio=increase,crop={W}:{H},"
                  "gblur=sigma=28,eq=brightness=-0.06,setsar=1[bg]")
        fg_in = "[fgs]"

    pre = ""
    if box:
        pre = f"crop={box[0]}:{box[1]}:{box[2]}:{box[3]},"
    if amt is None:
        amt = zoom_room(src)
    if motion in KBP:
        z0, z1, xm, ym = KBP[motion](amt)
        fg = pre + _zp(dur, z0, z1, xm, ym, not is_img(src), fw, fh)
    elif motion.startswith("pan_"):
        # Khung da co ty le rieng; pan ben trong khung do. Dung chung
        # pan_chain() voi canh thuong — ban cu o day chay `scale={sw}:{fh}`,
        # tuc EP anh vao dung hai so do => anh bi keo meo khi ty le cua no khac
        # ty le hop. `increase` giu nguyen ty le va van phu kin.
        fg = pre + pan_chain(dur, "h" if motion in ("pan_lr", "pan_rl") else "v",
                             motion in ("pan_rl", "pan_du"), fw, fh)
    else:
        fg = pre + f"scale={fw}:{fh},fps={FPS}"
    fc.append(f"{fg_in}{fg},format=rgba[fg0]")
    cur = "[fg0]"

    mask = None
    rr = max(0.0, min(50.0, float(opts.get("round") or 0))) / 100 * min(fw, fh)
    if rr >= 1:
        mask = out.parent / f".{out.stem}_scene_mask.png"
        round_mask(fw, fh, rr, mask)
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}",
                "-i", str(mask)]
        fc += [f"[{next_i}:v]format=gray[sm]", f"{cur}[sm]alphamerge[fgr]"]
        cur = "[fgr]"
        next_i += 1

    ad = max(0.05, min(float(opts.get("adur") or OV_AD), dur / 2))
    fin, vi, ki, ei = ov_anim(opts.get("anim_in"))
    fout, vo, ko, eo = ov_anim(opts.get("anim_out"))
    fades = ""
    if fin:
        fades += f",fade=t=in:st=0:d={ad:.3f}:alpha=1"
    if fout:
        fades += f",fade=t=out:st={dur - ad:.3f}:d={ad:.3f}:alpha=1"
    if fades:
        fc.append(f"{cur}{fades[1:]}[fgfx]")
        cur = "[fgfx]"
    xe = ov_expr(x, 0, dur, ad, vi[0], vo[0], W * OV_DX, ei, eo, ki, ko)
    ye = ov_expr(y, 0, dur, ad, vi[1], vo[1], H * OV_DY, ei, eo, ki, ko)
    fc.append(f"[bg]{cur}overlay=x='{xe}':y='{ye}',setsar=1,"
              f"{COLOR_NORM}[vout]")

    if not is_img(src) and has_audio(src):
        amap = "0:a"
        af = ["-af", f"{AFMT},volume={db(nat_db):.4f}"]
    else:
        cmd += NULLA
        amap = f"{next_i}:a"
        af = []
    try:
        run(cmd + ["-t", f"{dur:.3f}", "-filter_complex", ";".join(fc)]
            + af + ["-map", "[vout]", "-map", amap] + VENC + AENC + [str(out)])
    finally:
        if mask:
            mask.unlink(missing_ok=True)


def build_clip(src, dur, out, motion, nat_db, start=0.0, amt=None,
               align="center", bgimg=None, scale=100, frame=None):
    """Chuan hoa 1 source thanh clip 1080x1920 luon co track tieng.

    align  can source sat mep tren / duoi / giua khung.
    scale  co cua anh nguon trong khung (%), 100 = vua khung.
    bgimg  anh nen thay cho vien blur. Chi co tac dung voi cac motion dung
           khung letterbox (xem USES_FIT); pan_* cat full-bleed nen khong
           co vien de ma lap.

    align va scale cung chi an tren cac motion dung khung letterbox. Truoc day
    chuoi fit KHONG duoc truyen vao MOTIONS o duong khong co anh nen, nen
    MOTIONS roi ve FIT (luon can giua): chon "Sat tren"/"Sat duoi" tren bang
    dung thi xem thu doi ma render ra van can giua. Gio truyen ft o ca hai
    duong.
    """
    if scene_is_custom(frame):
        return build_custom_scene(src, dur, out, motion, nat_db, start, amt,
                                  align, bgimg, scale, frame)
    if amt is None:
        amt = zoom_room(src)          # video cung co bien do, khong ep ve 0
    use_bg = bool(bgimg) and motion in USES_FIT
    chain = MOTIONS[motion](dur, amt, not is_img(src),
                            fit(align, False, scale))

    # Co anh nen: NEN DUNG IM, chi anh nguon chuyen dong. Nen phai chay zoompan
    # tren rieng anh nguon (khung fw x fh) roi moi dan len nen tinh — neu chay
    # tren ca khung da ghep thi nen zoom theo, sai y do.
    bg_in = ["-loop", "1", "-i", str(bgimg)] if use_bg else []
    fg = ""
    if use_bg:
        fw, fh = fit_size(src, scale)
        fg = f"scale={fw}:{fh}"
        if motion in KBP:
            z0, z1, xm, ym = KBP[motion](amt)
            fg += "," + _zp(dur, z0, z1, xm, ym, not is_img(src), fw, fh)
        else:
            fg += f",fps={FPS}"
        y = ALIGNS.get(align, ALIGNS["center"])
        bgc = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
               f"crop={W}:{H},setsar=1")

    def vfilt(vin, extra_in):
        if not use_bg:
            return ["-vf", f"{chain},{COLOR_NORM}"], f"{vin}:v"
        return (["-filter_complex",
                 f"[{extra_in}:v]{bgc}[bg];[{vin}:v]{fg}[fg];"
                 f"[bg][fg]overlay=(W-w)/2:{y},setsar=1,"
                 f"{COLOR_NORM}[vout]"], "[vout]")

    if is_img(src):
        pre = ["ffmpeg", "-y", "-loop", "1", "-i", str(src)] + bg_in + NULLA
        fl, vmap = vfilt(0, 1)
        amap = "2:a" if use_bg else "1:a"
        run(pre + ["-t", f"{dur:.3f}"] + fl + ["-map", vmap, "-map", amap]
            + VENC + AENC + [str(out)])
        return

    cmd = ["ffmpeg", "-y"] + seek_in(src, dur, start) + bg_in
    if has_audio(src):
        fl, vmap = vfilt(0, 1)
        cmd += ["-t", f"{dur:.3f}"] + fl + [
            "-af", f"{AFMT},volume={db(nat_db):.4f}",
            "-map", vmap, "-map", "0:a"]
    else:
        cmd += NULLA
        fl, vmap = vfilt(0, 1)
        amap = "2:a" if use_bg else "1:a"
        cmd += ["-t", f"{dur:.3f}"] + fl + ["-map", vmap, "-map", amap]
    run(cmd + VENC + AENC + [str(out)])


# ----------------------------------------------------------------- plan
def audio_files(folder, kind):
    """Tat ca file cua mot track tieng, sap on dinh theo ten.

    Plan moi gan `src` tren tung clip, nen mot folder co the co nhieu voice*
    va music*. `collect()` van tra mot file dau tien de giu tuong thich voi
    CLI/plan cu, con UI va engine plan dung danh sach day.
    """
    prefix = str(kind).lower()
    return [f for f in sorted(Path(folder).iterdir(), key=lambda p: p.name.lower())
            if f.is_file() and not f.name.startswith(".")
            and f.stem.lower().startswith(prefix)
            and f.suffix.lower() in AUD_EXT]


def collect(folder):
    """Mot video co HAI anh phu bat buoc:
       hook*  -> the tieu de, chi hien vai giay dau
       nguon* -> vach nguon tin + logo, phu SUOT ca video
       bg*    -> anh nen thay cho vien blur (TUY CHON)
    Ca hai deu la PNG co alpha; phan trong suot de lo hinh ben duoi."""
    hook = nguon = bgimg = None
    sources = []
    for f in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if not f.is_file() or f.name.startswith("."):
            continue
        stem, ext = f.stem.lower(), f.suffix.lower()
        if "_tiktok" in stem and ext in VID_EXT:
            continue        # video thanh pham cua chinh tool -> khong phai source
        if stem.startswith("hook") and ext in IMG_EXT:
            hook = f
        elif stem.startswith("nguon") and ext in IMG_EXT:
            nguon = f
        elif stem.startswith("bg") and ext in IMG_EXT:
            bgimg = f
        elif stem.startswith(("voice", "music")) and ext in AUD_EXT:
            pass
        elif ext in IMG_EXT | VID_EXT:
            sources.append(f)
    voices, musics = audio_files(folder, "voice"), audio_files(folder, "music")
    return (hook, voices[0] if voices else None, musics[0] if musics else None,
            sources, nguon, bgimg)


def fit_hook(hook_dur, total):
    """Hook khong the dai hon ca video. Giong doc qua ngan thi hook co lai,
    neu khong body se am va moi thu tinh tu do deu sai."""
    if total <= 0:
        return 0.0
    if hook_dur + MIN_CLIP > total:
        return round(max(0.4, total * 0.5), 3)
    return hook_dur


def plan_scenes(sources, body):
    """Bao nhieu canh, canh nao dung source nao."""
    body = max(MIN_CLIP, body)                 # khong bao gio chia so am
    n = len(sources)
    if body / n > MAX_CLIP:                    # it source -> dung lai vong tron
        n = max(1, math.ceil(body / MAX_CLIP))
    elif body / n < MIN_CLIP:                  # thua source -> cat bot
        n = max(1, int(body // MIN_CLIP))
    return [sources[i % len(sources)] for i in range(n)]


def split_durations(scenes, body):
    """Video duoc chia dai hon anh tinh, nhung khong vuot do dai that cua no."""
    wts = [1.0 if is_img(s) else VIDEO_WEIGHT for s in scenes]
    caps = [None if is_img(s) else min(MAX_CLIP * 1.6, duration_of(s))
            for s in scenes]
    durs = [body * w / sum(wts) for w in wts]
    for _ in range(3):
        spare, free = 0.0, []
        for i, c in enumerate(caps):
            if c is not None and durs[i] > c:
                spare += durs[i] - c
                durs[i] = c
            else:
                free.append(i)
        if spare < 0.01:
            break
        if not free:
            # moi canh deu cham tran -> bo tran, cho video loop de du thoi luong
            tot = sum(wts)
            for i in range(len(durs)):
                durs[i] += spare * wts[i] / tot
            break
        tot = sum(wts[i] for i in free)
        for i in free:
            durs[i] += spare * wts[i] / tot
    return durs


# ------------------------------------------------------------- chuyen canh
# Danh sach transition doc THANG tu ffmpeg dang cai (`ffmpeg -h filter=xfade`),
# khong chep tay: ban nao co bao nhieu kieu thi UI hien dung bay nhieu, khong
# bao gio de nguoi dung chon mot kieu ma may khong dung duoc.
# `custom` (-1) bi loai: no doi mot bieu thuc rieng, khong phai mot kieu chon
# duoc tu danh sach.
XFADE_FALLBACK = (
    "fade wipeleft wiperight wipeup wipedown slideleft slideright slideup "
    "slidedown circlecrop rectcrop distance fadeblack fadewhite radial "
    "smoothleft smoothright smoothup smoothdown circleopen circleclose "
    "vertopen vertclose horzopen horzclose dissolve pixelize diagtl diagtr "
    "diagbl diagbr hlslice hrslice vuslice vdslice hblur fadegrays wipetl "
    "wipetr wipebl wipebr squeezeh squeezev zoomin fadefast fadeslow hlwind "
    "hrwind vuwind vdwind coverleft coverright coverup coverdown revealleft "
    "revealright revealup revealdown").split()

TD_MIN = 0.08         # ngan hon nua thi khong con nhin ra la mot chuyen canh
TD_MAX = 2.0          # dai hon nua thi an mat ca canh ngan
TD_DEF = 0.5

_XFADE_CACHE = None
_XF_RE = re.compile(r"^\s{4,}([a-z0-9]+)\s+(-?\d+)\s+\.\.FV", re.M)


def xfade_names():
    """Ten moi transition ma ffmpeg tren may nay ho tro, giu nguyen thu tu."""
    global _XFADE_CACHE
    if _XFADE_CACHE is None:
        got = []
        try:
            p = subprocess.run(["ffmpeg", "-hide_banner", "-h", "filter=xfade"],
                               capture_output=True, text=True, timeout=20)
            got = [m.group(1) for m in _XF_RE.finditer(p.stdout or "")
                   if m.group(1) != "custom" and int(m.group(2)) >= 0]
        except Exception:
            got = []
        _XFADE_CACHE = got or list(XFADE_FALLBACK)
    return _XFADE_CACHE


def scene_joins(items, scenes, durs, starts, cfg, rng):
    """(fx, td) cho tung ranh gioi giua hai canh — len(durs) - 1 phan tu.

    Nguon uu tien la khoa `tr` cua tung canh trong plan ({"fx","dur"}, la
    chuyen canh di VAO canh do). Plan khong khai gi thi roi ve co --transition
    cu cua CLI, ap chung cho moi ranh gioi.

    td bi kep ca hai phia: khong duoc dai hon 90% canh ngan hon trong hai
    canh (khong thi xfade an het mot canh), va voi canh trai la VIDEO thi
    khong duoc dai hon phan file con thua sau doan dang dung — thieu vat lieu
    thi seek_in() phai -stream_loop, tuc canh tu nhay ve dau file giua luc
    dang chuyen canh.
    """
    names = set(xfade_names())
    per = any((it or {}).get("tr") for it in (items or []))
    out = []
    for i in range(1, len(durs)):
        fx, td = None, 0.0
        if per:
            it = items[i] if items and i < len(items) else None
            tr = (it or {}).get("tr") or {}
            fx = str(tr.get("fx") or "").strip() or None
            td = float(tr.get("dur") or TD_DEF)
        elif cfg.transition != "cut":
            fx = rng.choice(["slideleft", "slideright"]) \
                if cfg.transition == "whip" else "fade"
            td = float(cfg.td)
        if fx not in names:
            fx = None
        if fx:
            td = min(td, TD_MAX, durs[i - 1] * 0.9, durs[i] * 0.9)
            left = scenes[i - 1]
            if not is_img(left):
                st = float(starts[i - 1]) if starts else 0.0
                room = duration_of(left) - 0.05 - st - durs[i - 1]
                td = min(td, max(0.0, room))
            if td < TD_MIN:
                print(f"  ! canh {i} khong du vat lieu cho chuyen canh — bo qua")
                fx = None
        out.append((fx, round(td, 3) if fx else 0.0))
    return out


# ----------------------------------------------------------------- assemble
def stitch(clips, durs, tmp, out, joins):
    """Noi cac clip lai. joins[i] = (fx, td) cho ranh gioi giua clip i va i+1.

    fx = None la cat thang. Clip i da duoc dung DAI THEM dung td cua ranh gioi
    ngay sau no (xem make_video), nen phan chong lap cua xfade an vao phan noi
    dai do — TONG DO DAI KHONG DOI du co bao nhieu chuyen canh. Nho vay lop
    phu, giong doc va nhac nen van dung dung giay nhu tren ban dung.
    """
    def concat(files, dest):
        lst = tmp / f"list_{dest.stem}.txt"
        lst.write_text("".join(f"file '{f.as_posix()}'\n" for f in files),
                       encoding="utf-8")
        # Video copy cho nhanh, nhung AUDIO phai ma hoa lai: concat copy de
        # lai timestamp dut quang khien amix o buoc sau cat tieng giua chung.
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
             "-c:v", "copy", "-af", "aresample=async=1:first_pts=0"]
            + AENC + [str(dest)])

    if len(clips) < 2 or not any(fx for fx, _ in joins):
        concat(clips, out)
        return

    # Gom cac clip KHONG co chuyen canh giua chung thanh mot doan roi concat
    # copy (khong ma hoa lai hinh). Chi nhung ranh gioi that su co chuyen canh
    # moi phai qua xfade — mot timeline 20 canh voi 2 chuyen canh vi vay chi
    # ton hai lan xfade, khong phai 19.
    groups, gj = [[0]], []
    for i, (fx, td) in enumerate(joins):
        if fx:
            groups.append([i + 1]); gj.append((fx, td))
        else:
            groups[-1].append(i + 1)
    segs = []
    for k, g in enumerate(groups):
        seg = tmp / f"seg{k:02d}.mp4"
        concat([clips[i] for i in g], seg)
        segs.append((seg, sum(durs[i] for i in g)))

    cmd = ["ffmpeg", "-y"]
    for s, _ in segs:
        cmd += ["-i", str(s)]
    parts, vlab, alab = [], "0:v", "0:a"
    acc = segs[0][1]
    for k in range(1, len(segs)):
        fx, td = gj[k - 1]
        nv, na = f"v{k}", f"a{k}"
        parts.append(f"[{vlab}][{k}:v]xfade=transition={fx}:"
                     f"duration={td:.3f}:offset={max(0.0, acc - td):.3f}[{nv}]")
        parts.append(f"[{alab}][{k}:a]acrossfade=d={td:.3f}:c1=tri:c2=tri[{na}]")
        vlab, alab = nv, na
        acc += segs[k][1] - td
    run(cmd + ["-filter_complex", ";".join(parts),
               "-map", f"[{vlab}]", "-map", f"[{alab}]"] + VENC + AENC
        + [str(out)])


def blank_timeline(out, dur, bgimg=None):
    """Tao canvas khi layer Canh chinh rong.

    Anh Nen (neu co) phu kin khung giong preview; khong co Nen thi dung mau
    den. Luon kem mot track audio im lang de mix_and_export() co [0:a].
    """
    dur = max(0.1, float(dur))
    if bgimg:
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},setsar=1,{COLOR_NORM}")
        run(["ffmpeg", "-y", "-loop", "1", "-i", str(bgimg)] + NULLA
            + ["-t", f"{dur:.3f}", "-vf", vf,
               "-map", "0:v", "-map", "1:a"] + VENC + AENC + [str(out)])
    else:
        run(["ffmpeg", "-y", "-f", "lavfi", "-i",
             f"color=c=black:s={W}x{H}:r={FPS}"] + NULLA
            + ["-t", f"{dur:.3f}", "-vf", COLOR_NORM,
               "-map", "0:v", "-map", "1:a"]
            + VENC + AENC + [str(out)])


def active_audio_clips(clips):
    """Loc cac clip audio thuc su phat duoc.

    `None` la che do CLI cu: co file thi phat tu dau. Voi plan, clip co `dur`
    bang 0/so am la clip da tat, khong duoc tinh vao tong va cung khong dua vao
    filter graph. Plan cu thieu khoa `dur` van co nghia la phat ca file.
    """
    if clips is None:
        return None
    if isinstance(clips, dict):
        clips = [clips]
    out = []
    for clip in clips:
        if not isinstance(clip, dict):
            continue
        if "dur" not in clip:
            out.append(clip)
            continue
        try:
            if float(clip.get("dur") or 0) > 0.01:
                out.append(clip)
        except (TypeError, ValueError):
            continue
    return out


def bind_audio_clips(folder, clips, fallback=None):
    """Gan file that cho tung clip audio va bo tham chieu hong.

    Plan cu khong co `src` thi dung file fallback cua track. `_path` chi ton
    tai trong bo nho luc render, khong ghi nguoc vao _plan.json.
    """
    clips = active_audio_clips(clips)
    if clips is None:
        clips = [{}] if fallback else []
    out = []
    root = Path(folder).resolve()
    for raw in clips:
        c = dict(raw)
        src = c.get("src")
        p = (root / str(src)).resolve() if src else fallback
        if not p or not Path(p).is_file() or Path(p).suffix.lower() not in AUD_EXT:
            print(f"  ! bo clip audio tro toi file khong co: {src or '(mac dinh)'}")
            continue
        p = Path(p).resolve()
        if p.parent != root:
            print(f"  ! bo clip audio ngoai folder: {src}")
            continue
        c["src"] = p.name
        c["_path"] = p
        if "dur" not in c:
            c["dur"] = duration_of(p)
        out.append(c)
    return out


def add_clips(cmd, fc, clips, idx, tag, each=None, tail=""):
    """Moi clip = mot input rieng cat bang -ss (tin cay hon atrim), roi adelay
    ve dung cho tren timeline. Tra ve (nhan gop, idx moi)."""
    labels = []
    for k, c in enumerate(clips):
        src = c["_path"]
        cin = float(c.get("in") or 0)
        dur = float(c.get("dur") or 0)
        at = float(c.get("at") or 0)
        cmd += (["-ss", f"{cin:.3f}"] if cin > 0.001 else []) + ["-i", str(src)]
        f = f"[{idx}:a]"
        if dur:
            f += f"atrim=duration={dur:.3f},"
        f += "asetpts=N/SR/TB,"
        if at > 0.001:
            f += f"adelay={int(at * 1000)}:all=1,"
        extra = each(src, c) if callable(each) else (each or "")
        fc.append(f + f"{AFMT}{extra}[{tag}{k}]")
        labels.append(f"[{tag}{k}]")
        idx += 1
    if len(labels) == 1:
        fc.append(f"{labels[0]}anull{tail}[{tag}]")
    else:
        fc.append("".join(labels)
                  + f"amix=inputs={len(labels)}:duration=longest:normalize=0"
                  + f"{tail}[{tag}]")
    return idx


def integrated_lufs(path, start=0.0, dur=0.0):
    """Do do to tich hop (LUFS) cua mot doan. Tra ve None neu khong doc duoc."""
    cmd = ["ffmpeg", "-hide_banner", "-nostdin"]
    if start > 0.001:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(path)]
    if dur > 0.001:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-af", "ebur128", "-f", "null", "-"]
    try:
        err = subprocess.run(cmd, capture_output=True, text=True,
                             encoding="utf-8", errors="ignore").stderr
    except OSError:
        return None
    m = re.findall(r"^\s*I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", err, re.M)
    return float(m[-1]) if m else None


def music_gain_db(music, clip, music_db):
    """Nhac phai ve cung moc do to voi giong thi con so dB tren UI moi co nghia.

    Nhung KHONG duoc dung loudnorm mot lan: no la bo chuan hoa DONG, gain chay
    theo thoi gian — do duoc bien do dao toi 6 dB o dau bai, nghe nhu nhac bi
    nhay. Thay bang: do mot lan roi nhan mot he so co dinh."""
    lufs = integrated_lufs(music, float(clip.get("in") or 0),
                           float(clip.get("dur") or 0))
    if lufs is None:
        return music_db                      # khong do duoc -> giu nguyen y nguoi dung
    # gioi han de file gan nhu im lang khong bi keo len thanh nhieu
    return music_db + max(-20.0, min(20.0, VOICE_LUFS - lufs))


# ------------------------------------------------------- layer b-roll / text
# Hai layer nay dung CHUNG mot co che: mot tam PNG co alpha, hien trong mot
# khoang thoi gian, co hieu ung VAO va RA. Khac nhau duy nhat la anh o dau ra:
# b-roll lay file anh cua nguoi dung, text lay PNG do files/text_render.py ve.
OV_DX = 0.14          # bien do truot ngang = 14% be ngang khung
OV_DY = 0.06          # truot doc it hon: khung dung 1920px, 6% da la 115px
OV_AD = 0.5           # do dai mac dinh cua mot hieu ung (giay)
# Ten hieu ung = "<kieu>_<huong>": move_l2r, fade_b2t... Huong luon la HUONG DI
# CHUYEN: vao thi di tu ngoai vao cho, ra thi di tu cho ra ngoai.
OV_VEC = {"l2r": (1, 0), "r2l": (-1, 0), "b2t": (0, -1), "t2b": (0, 1)}

# Thu vien hieu ung. Moi muc = (co mo dan, huong di chuyen, do manh, duong cong).
#
#   v = huong DI CHUYEN: vao thi di tu ngoai vao cho, ra thi tu cho ra ngoai
#   k = he so bien do, nhan voi OV_DX/OV_DY (1.0 = bien do goc)
#   e = duong cong: "cubic" (mac dinh), "quint" (bat dau rat nhanh roi ha han),
#       "back" (vuot qua dich mot chut roi lui ve — cu "nhun")
#
# Muoi muc dau la bo goc, dung cho ca b-roll lan the chu. Nhom sau tuned rieng
# cho LAYER CHU: chu la mot khoi nho tren khung nen bien do goc 14%/6% gan nhu
# khong nhin ra, va chu can mot cu "dung lai" dut khoat de doc duoc ngay.
#
# BANG NAY PHAI TRUNG voi OV_FX ben webui.py (ovAt/animOf) — sai mot he so la
# xem thu mot dang, render ra mot neo.
OV_FX = {
    "none":     {},
    "fade":     {"fade": True},
    "move_l2r": {"v": (1, 0)},
    "move_r2l": {"v": (-1, 0)},
    "move_b2t": {"v": (0, -1)},
    "move_t2b": {"v": (0, 1)},
    "fade_l2r": {"fade": True, "v": (1, 0)},
    "fade_r2l": {"fade": True, "v": (-1, 0)},
    "fade_b2t": {"fade": True, "v": (0, -1)},
    "fade_t2b": {"fade": True, "v": (0, 1)},
    # --- tuned cho layer Chu ---
    "rise":     {"fade": True, "v": (0, -1), "k": 2.6, "e": "quint"},
    "drop":     {"fade": True, "v": (0, 1), "k": 2.6, "e": "quint"},
    "slam_l2r": {"fade": True, "v": (1, 0), "k": 3.4, "e": "quint"},
    "slam_r2l": {"fade": True, "v": (-1, 0), "k": 3.4, "e": "quint"},
    "back_b2t": {"fade": True, "v": (0, -1), "k": 1.8, "e": "back"},
    "back_t2b": {"fade": True, "v": (0, 1), "k": 1.8, "e": "back"},
    "back_l2r": {"fade": True, "v": (1, 0), "k": 1.4, "e": "back"},
    "back_r2l": {"fade": True, "v": (-1, 0), "k": 1.4, "e": "back"},
}
OV_ANIMS = list(OV_FX)
# Nhung hieu ung sinh ra cho layer Chu — web UI xep chung vao mot optgroup
# rieng thay vi tron lan voi bo goc.
OV_TEXT_ANIMS = [k for k in OV_FX
                 if k.split("_")[0] in ("rise", "drop", "slam", "back")]


# Viet ro cach xu ly EOF cua overlay, nhung KHONG dua vao no de noi dai stream:
# ffmpeg co the khoa chet khi nhieu overlay noi tiep het truoc luong chinh. Moi
# stream phu duoc img_loop() tao phai song den het `total` — xem ffmpeg-notes #2.
EOFR = "eof_action=repeat:repeatlast=1"


def img_input(path, total):
    """Doc dung mot frame PNG; img_loop() noi stream den HET video.

    Khong dung `-loop 1` o demuxer: ffmpeg van doc/giai ma het hang chuc nghin
    frame PNG trung nhau luc dong file. Bo loc `loop` phia sau moi tao chuoi frame
    du timeline de fade noi suy va tranh nhanh overlay het som/deadlock.
    """
    return ["-framerate", str(FPS),
            # PNG tinh chi co mot frame. De auto, ffmpeg 8.1 mo 9 thread CHO
            # MOI input; 23 lop tren bai 58s da an toi ~40 GB va tranh RAM.
            "-threads", "1",
            "-i", str(path)]


def img_loop(total):
    """Lap frame PNG DA scale/doi mau, thay vi xu ly lai moi frame.

    Output cua bo loc la chuoi day du den het timeline (chot tranh deadlock).
    `loop` giu frame dau trong RAM va phat lai no voi PTS 30 fps; fade,
    chuyen dong va `enable` phia sau vi vay van co day du moc thoi gian. Khong
    co lop nay, mot bai 23 PNG / 58s phai giai ma hon 40.000 frame PNG giong
    nhau va ton vai phut o luot encode cuoi.
    """
    t = max(0.05, float(total))
    return (f"loop=loop=-1:size=1:start=0,setpts=N/{FPS}/TB,"
            f"trim=duration={t:.3f}")


def ov_anim(name):
    """-> (co mo dan khong, vector huong, he so bien do, ten duong cong)."""
    fx = OV_FX.get((name or "none").strip())
    if not fx:
        return False, (0, 0), 1.0, "cubic"
    return (bool(fx.get("fade")), fx.get("v", (0, 0)),
            float(fx.get("k", 1.0)), fx.get("e", "cubic"))


CROPS = ["", "1:1", "4:5", "3:4", "9:16", "4:3", "16:9"]


def crop_ratio(name):
    """'16:9' -> 1.777. Chuoi rong / khong hop le -> None (giu nguyen ti le)."""
    a, _, b = str(name or "").partition(":")
    try:
        a, b = float(a), float(b)
    except ValueError:
        return None
    return a / b if a > 0 and b > 0 else None


def crop_box(iw, ih, r):
    """Cat GIUA anh nguon ve dung ti le r. Tra ve (w, h, x, y) theo pixel nguon.

    Cat truoc roi moi thu nho, khong lam nguoc: thu nho truoc thi phan bi cat
    di da an vao pixel chung, anh ra be hon can thiet.
    """
    if not r or not iw or not ih:
        return None
    cw, ch = (int(round(ih * r)), ih) if iw / ih > r else (iw, int(round(iw / r)))
    cw, ch = max(2, min(iw, cw)), max(2, min(ih, ch))
    return cw, ch, (iw - cw) // 2, (ih - ch) // 2


def round_mask(w, h, rad, dest):
    """Ve mot tam mat na bo goc (trang trong, den ngoai) ra `dest`.

    Sinh bang chinh ffmpeg chu khong bang Pillow: make_tiktok.py chay doc lap
    duoc va KHONG duoc phep phu thuoc goi ngoai nao — webui goi no bang python
    he thong. geq day mot bieu thuc cho tung diem anh, nhung o day chi chay
    dung MOT frame nen re; dem chuoi frame thi moi dat.

    dx/dy = khoang cach ra ngoai o chu nhat trong (da lui vao `rad`), nen diem
    nao co hypot(dx,dy) <= rad la nam trong hinh bo goc. Cong 0.5 roi clip cho
    ra mot vien mem 1 pixel, khong thi goc bi rang cua.

    Phai do o TAM pixel (X+0.5) va lay mep ngoai la `w`, khong phai `w-1`:
    dat bien vao dung tam pixel 0 thi ca hang ngoai cung chi con 50% duc — do
    duoc canh giua tam mat na ra 127 thay vi 255, tuc b-roll bi vien mo quanh
    ca bon canh thang chu khong chi o goc.
    """
    r = max(1.0, float(rad))
    dx = f"max(max({r:.2f}-(X+0.5),(X+0.5)-{max(0.0, w - r):.2f}),0)"
    dy = f"max(max({r:.2f}-(Y+0.5),(Y+0.5)-{max(0.0, h - r):.2f}),0)"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:d=1",
         "-vf", f"format=gray,geq=lum='255*clip({r:.2f}-hypot({dx},{dy})+0.5,0,1)'",
         "-frames:v", "1", str(dest)])
    return dest


# Duong cong cua doan LECH KHOI CHO: nhan mot bieu thuc cho q (0 = dang o dung
# cho, 1 = lech han mot doan 'dist') va tra ve bieu thuc do lech.
#   cubic/quint : luon >= 0, chi cham dan lai khi ve toi noi
#   back        : co doan AM o giua, tuc vuot qua dich mot chut roi lui ve
OV_EASE = {
    "cubic": lambda q: f"pow({q},3)",
    "quint": lambda q: f"pow({q},5)",
    "back":  lambda q: f"(2.70158*pow({q},3)-1.70158*pow({q},2))",
}


def ov_expr(base, at, dur, ad, vin, vout, dist, ein="cubic", eout="cubic",
            kin=1.0, kout=1.0):
    """Bieu thuc toa do theo t cho mot truc.

    Easing phai KHOP y het ovAt() ben web UI, neu khong xem thu mot dang ma
    render ra mot neo. Vao: q chay 1 -> 0 (dang lech -> ve cho). Ra: q chay
    0 -> 1."""
    # Dau phay trong bieu thuc khong can thoat: ca chuoi nam trong nhay don cua
    # 'x=...', ma trong nhay don ffmpeg coi moi ky tu la chu thuong — dung dau
    # gach cheo o day lai thanh loi cu phap cho bo tinh bieu thuc.
    e = f"{base:.1f}"
    if vin:
        # q=1 -> lech han mot doan 'dist'; q=0 -> ve dung cho
        q = f"1-clip((t-{at:.3f})/{ad:.3f},0,1)"
        e += f"-({vin * dist * kin:.1f})*{OV_EASE[ein](q)}"
    if vout:
        st = at + dur - ad
        q = f"clip((t-{st:.3f})/{ad:.3f},0,1)"
        e += f"+({vout * dist * kout:.1f})*{OV_EASE[eout](q)}"
    return e


def ov_chain(items, vcmd, vfc, cur, n, total, tmp=None):
    """Noi cac lop phu vao do thi loc. Tra ve (nhan moi, so input da dung).

    Moi input phu phai keo den HET video; `enable=` tu an no ngoai khoang clip.
    Voi b-roll VIDEO thi `-loop` khong dung duoc (do la tuy chon cua demuxer
    image2), phai la `-stream_loop -1`, nhung `-t` van phai bang `total`.
    """
    for k, it in enumerate(items):
        at, dur = float(it["at"]), float(it["dur"])
        ad = max(0.05, min(float(it.get("ad") or OV_AD), dur / 2))
        fin, vi, ki, ei = ov_anim(it.get("ain"))
        fout, vo, ko, eo = ov_anim(it.get("aout"))

        # ---- 1. input + cat/thu nho
        if it.get("vid"):
            # WebM VP8 co alpha mang tag alpha_mode=1, nhung decoder VP8 mac
            # dinh cua ffmpeg chi nhả yuv420p va lam mat alpha. Composite
            # Remotion danh dau `alpha`; ep libvpx moi doc ra yuva420p that.
            if it.get("alpha"):
                vcmd += ["-c:v", "libvpx"]
            vcmd += ["-ss", f"{float(it.get('in') or 0):.3f}",
                     "-stream_loop", "-1",
                     "-t", f"{max(0.05, total):.3f}",
                     "-i", str(it["path"])]
            f = f"[{n}:v]fps={FPS},"
        else:
            vcmd += img_input(it["path"], total)
            f = f"[{n}:v]"
        n += 1
        cur_wh = it.get("src_wh")
        if it.get("crop"):
            cw, ch, cx, cy = it["crop"]
            f += f"crop={cw}:{ch}:{cx}:{cy},"
            cur_wh = (cw, ch)
        # So voi co SAU khi cat, khong phai co goc: cat theo `cbox` cho ra dung
        # {w}x{h} nen them `scale` o day chi la mot luot swscale vo ich.
        if (it["w"], it["h"]) != cur_wh:
            f += f"scale={it['w']}:{it['h']},"
        f += "format=rgba"
        if not it.get("vid"):
            # Cache SAU crop/scale/format: day moi la tam anh thuc su duoc dan.
            # Dat loop o truoc se van scale + doi mau lai 30 lan/giay/layer.
            f += "," + img_loop(total)
        if it.get("vid") and at > 0.001:
            # Khong co tpad thi doan nhin thay bat dau tu giay `at` CUA FILE,
            # tuc nguoi dung dat clip cang xa thi cang nhay mat phan dau. Chen
            # `at` giay trong suot vao truoc de frame dau tien cua file roi
            # dung vao luc clip hien ra.
            f += (f",tpad=start_duration={at:.3f}:start_mode=add"
                  f":color=0x00000000")
        vfc.append(f + f"[ovb{k}]")
        lbl = f"[ovb{k}]"

        # ---- 2. bo goc: thay han kenh alpha bang tam mat na
        if it.get("rad", 0) >= 1 and tmp is not None:
            m = round_mask(it["w"], it["h"], it["rad"], tmp / f"ovm{k}.png")
            vcmd += img_input(m, total)
            vfc += [f"[{n}:v]format=gray,{img_loop(total)}[ovg{k}]",
                    f"{lbl}[ovg{k}]alphamerge[ovr{k}]"]
            lbl = f"[ovr{k}]"
            n += 1

        # ---- 3. fade PHAI nam sau alphamerge, khong duoc gop vao buoc 1:
        # alphamerge GHI DE ca kenh alpha, lam mo truoc thi bi no xoa sach.
        # Chi 'fade' moi lam mo; 'move' tho la truot vao, khong doi do mo.
        # fade cua ffmpeg chi noi suy TUYEN TINH — preview cung phai tuyen tinh.
        ff = ""
        if fin:
            ff += f",fade=t=in:st={at:.3f}:d={ad:.3f}:alpha=1"
        if fout:
            ff += f",fade=t=out:st={at + dur - ad:.3f}:d={ad:.3f}:alpha=1"
        if ff:
            vfc.append(f"{lbl}{ff[1:]}[ovs{k}]")
            lbl = f"[ovs{k}]"

        # ---- 4. dan len khung
        xe = ov_expr(it["x"], at, dur, ad, vi[0], vo[0], W * OV_DX, ei, eo, ki, ko)
        ye = ov_expr(it["y"], at, dur, ad, vi[1], vo[1], H * OV_DY, ei, eo, ki, ko)
        vfc.append(f"{cur}{lbl}overlay=x='{xe}':y='{ye}':{EOFR}:"
                   f"enable='between(t,{at:.3f},{at + dur:.3f})'[ovd{k}]")
        cur = f"[ovd{k}]"
    return cur, n


def overlay_items(folder, doc):
    """Doc hai layer phu tu plan -> danh sach da tinh san o dat tren khung.

    B-roll neo theo TAM anh (x, y la % cua khung), be ngang la % be ngang khung
    — trung dung cach preview dat the <img>, nen hai ben khong the lech nhau.
    The text da duoc ve san dung kich thuoc khung nen dan thang vao goc 0,0.

    Moi layer co nhieu LAN (lane): lan 0 duoi cung, lan cao chong len tren. Sap
    lai theo (lane, at) o day thay vi tin vao thu tu mang — plan cu khong co
    'lane', va render hang loat doc thang tu _plan.json chu khong qua UI."""

    def by_lane(items):
        return sorted(items, key=lambda x: (int(x.get("lane") or 0),
                                            float(x.get("at") or 0)))

    out = []
    for it in by_lane(doc.get("broll") or []):
        p = folder / str(it.get("src") or "")
        if not p.is_file():
            print(f"  ! b-roll bo qua, khong co file: {it.get('src')}")
            continue
        try:
            iw, ih = dims_of(p)
        except Exception:
            print(f"  ! b-roll bo qua, khong doc duoc anh: {p.name}")
            continue
        # Cat theo ti le TRUOC, roi moi lay ti le da cat de tinh chieu cao.
        box = crop_box(iw, ih, crop_ratio(it.get("crop")))
        cw, ch = (box[0], box[1]) if box else (iw, ih)
        w = max(2, int(round(W * float(it.get("scale") or 60) / 100)))
        h = max(2, int(round(w * ch / max(1, cw))))
        # yuv420p / scale doi be ngang va chieu cao chan
        w, h = w - w % 2, h - h % 2
        # Ban kinh bo goc tinh theo % CANH NGAN cua tam b-roll — khong theo tung
        # truc nhu `border-radius: %` cua CSS, de goc luon tron chu khong bi
        # keo thanh elip tren tam anh det.
        rad = max(0.0, min(50.0, float(it.get("round") or 0))) / 100 * min(w, h)
        out.append({
            "path": p, "src_wh": (iw, ih), "crop": box, "rad": rad,
            "vid": not is_img(p), "in": float(it.get("in") or 0),
            "alpha": bool(it.get("alpha")),
            "volume_db": float(it.get("volume_db", -25)),
            "w": w, "h": h,
            "x": W * float(it.get("x", 50)) / 100 - w / 2,
            "y": H * float(it.get("y", 50)) / 100 - h / 2,
            "at": float(it.get("at") or 0), "dur": float(it.get("dur") or 0),
            "ain": it.get("anim_in"), "aout": it.get("anim_out"),
            "ad": it.get("adur")})
    for it in by_lane(doc.get("text") or []):
        p = folder / str(it.get("png") or "")
        if not p.is_file():
            print(f"  ! text bo qua, chua ve ra PNG: {it.get('png')}")
            continue
        # The chu thuong la PNG kin khung, dan thang vao goc 0,0. Nhung cac
        # lop cua mot PRESET (nen gradient, vach mau) la anh HEP — mot dai
        # 2x1920 hay 8x1920 — nen chung mang theo `box` = (x, y, w, h) tren
        # khung 1080x1920. Anh nguon hep hon o dat thi ov_chain() tu them mot
        # buoc `scale` (no so (w,h) voi src_wh), khong phai lam gi them.
        #
        # Vi sao khong de PNG kin khung cho gon: moi tam 1080x1920 la 8,3 MB
        # bitmap trong trinh duyet, ma khung xem thu giu MOI lop cua MOI the
        # chu cung luc. 5 the chu dung preset la 124 MB va tab Chrome chet.
        bx = it.get("box")
        crop = None
        if isinstance(bx, (list, tuple)) and len(bx) == 4:
            x, y, w, h = (float(v) for v in bx)
            w, h = max(2, int(round(w))), max(2, int(round(h)))
            try:
                src_wh = dims_of(p)
            except Exception:
                src_wh = (w, h)
        else:
            x, y, w, h, src_wh = 0.0, 0.0, W, H, (W, H)
        # `box` LUON co, va no bang (0, 0, W, H) khi tam PNG kin khung — do
        # moi la lop dat, khong phai lop khong co `box`.
        if (x, y, w, h) == (0.0, 0.0, W, H):
            # Tam kin khung ma chu chi chiem mot manh: cat trong DO THI LOC
            # ngay truoc `loop`, roi dan dung vao cho vua cat ra. Ngoai vung
            # do tam PNG trong suot hoan toan, ma truot/mo dan mot vung trong
            # suot thi khong doi mot pixel nao — nen day la phep bien doi dung
            # tung diem anh, chi bot viec. Do duoc: 4,36s -> 0,60s moi lop.
            cb = it.get("cbox")
            if isinstance(cb, (list, tuple)) and len(cb) == 4:
                cx, cy, cw, ch = (int(round(float(v))) for v in cb)
                if 0 <= cx < W and 0 <= cy < H and cw >= 2 and ch >= 2 \
                        and cx + cw <= W and cy + ch <= H \
                        and (cw, ch) != (W, H):
                    x, y, w, h = float(cx), float(cy), cw, ch
                    crop, src_wh = (cw, ch, cx, cy), (W, H)
        out.append({
            "path": p, "src_wh": src_wh, "crop": crop,
            "w": w, "h": h, "x": x, "y": y,
            "at": float(it.get("at") or 0), "dur": float(it.get("dur") or 0),
            "ain": it.get("anim_in"), "aout": it.get("anim_out"),
            "ad": it.get("adur")})
    return [it for it in out if it["dur"] > 0.01]


def run_progress(cmd, total):
    """Nhu run() nhung IN TIEN DO — danh cho luot encode cuoi.

    Luot nay la buoc ton nhat cua ca lan render, ma truoc day run() nuot het
    output nen thanh tien do cua web UI dung im o 90% suot ca buoc. `-progress
    pipe:1` cho ffmpeg ghi `out_time_us=` ra stdout theo TUNG DONG (khac
    `-stats`, thu ghi de mot dong tren stderr, khong doc theo dong duoc).

    Phai co luong rieng hut stderr: ffmpeg loi thi ghi ra do rat nhieu, doi
    doc het stdout truoc se day pipe stderr day va khoa chet ca hai ben.
    """
    cmd = [cmd[0], "-progress", "pipe:1", "-nostats"] + list(cmd[1:])
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, bufsize=1)
    # Cung mot rui ro nhu RUN_TIMEOUT (xem run()) neu mot lop phu — hook, vach
    # nguon, mot tam b-roll, mot the chu — doc duoc header nhung du lieu khung
    # hong lot toi buoc nay. Deadline theo DO DAI VIDEO THAT (khong phai mot
    # hang so cung): buoc nay co the that su can lau hon voi video dai/nhieu
    # lop phu (do duoc toi 103s cho 22 lop kin khung), nen 4x thoi luong video,
    # san 300s, la muc khong dung false-positive tren mot lan encode that.
    deadline = max(300.0, float(total) * 4)
    finished = threading.Event()
    killed = {"v": False}

    def _watchdog():
        if not finished.wait(deadline):
            killed["v"] = True
            p.kill()
    wd = threading.Thread(target=_watchdog, daemon=True)
    wd.start()
    err = []
    t = threading.Thread(target=lambda: err.append(p.stderr.read()),
                         daemon=True)
    t.start()
    last = -5
    for line in p.stdout:
        if not line.startswith("out_time_us="):
            continue
        try:
            sec = int(line.split("=", 1)[1]) / 1e6
        except ValueError:
            continue
        pct = int(min(100.0, max(0.0, sec / max(0.01, total) * 100)))
        if pct >= last + 5:
            last = pct
            print(f"    [encode {pct}%]", flush=True)
    p.wait()
    finished.set()
    wd.join(timeout=2)
    t.join(timeout=5)
    if p.returncode != 0:
        if killed["v"]:
            raise RuntimeError(
                f"ffmpeg khong tien trien qua {deadline:.0f}s luc encode cuoi "
                f"— rat co the mot lop phu (hook/vach nguon/b-roll/the chu) "
                f"doc duoc header nhung du lieu khung hong.")
        raw = "".join(err)
        # Phan chan thuong la thong ke libx264, trong khi dong gay loi nam
        # truoc do vai KB. Giu cac dong chan doan de WebUI bao dung nguyen nhan
        # thay vi chi hien "Conversion failed" va mot bang thong ke encoder.
        clues = [line for line in raw.splitlines()
                 if any(x in line.lower() for x in
                        ("error", "invalid", "failed", "changing video frame"))]
        detail = "\n".join(clues[-12:])
        tail = raw[-1200:]
        raise RuntimeError((detail + "\n" + tail).strip())


def cbox_of(v):
    """(x, y, w, h) hop le tren khung {W}x{H}, hay None.

    `cbox` = vung CO NOI DUNG ben trong mot tam PNG kin khung. Cat theo no
    ngay trong do thi loc thi `loop`/`fade`/`overlay` chi con lam viec tren
    vung do — xem content_box() ben text_render.py.
    """
    if not isinstance(v, (list, tuple)) or len(v) != 4:
        return None
    try:
        x, y, w, h = (int(round(float(i))) for i in v)
    except (TypeError, ValueError):
        return None
    if x % 2 or y % 2:
        return None              # goc le -> luoi mau yuv420 lech, xem ghi chu
    if x < 0 or y < 0 or w < 2 or h < 2 or x + w > W or y + h > H:
        return None
    return None if (w, h) == (W, H) else (x, y, w, h)


def mix_and_export(timeline, total, out, music_db, voice_db=0.0,
                   hook=None, hk=None, vos=None, mus=None, nguon=None,
                   overlays=None, ncb=None):
    """Tron tieng. vos/mus la DANH SACH clip {src, at, in, dur} — moi clip co
    the dung mot file rieng, cat va doi cho tuy y nhu CapCut.

    overlays = b-roll + text, da qua overlay_items(). Thu tu chong lop tu duoi
    len: canh -> b-roll -> text -> hook -> nguon, dung nhu thu tu track tren
    timeline doc tu duoi len tren."""
    hk = hk or {}
    vos = active_audio_clips(vos) or []
    mus = active_audio_clips(mus) or []

    cmd = ["ffmpeg", "-y", "-i", str(timeline)]
    fc = [f"[0:a]{AFMT},asetpts=N/SR/TB[nat]"]
    idx = 1

    # Audio cua video B-roll la mot lop tieng doc lap. Hinh cua no van duoc
    # ghep o luot encode thu hai; o day chi lay audio de khong quay lai loi
    # ffmpeg lap lich hai nhanh hinh/tieng lam PTS bi don cuc.
    br_audio = []
    for it in overlays or []:
        if not it.get("vid") or not has_audio(it["path"]):
            continue
        br_audio.append({"_path": it["path"], "at": it.get("at", 0),
                         "in": it.get("in", 0), "dur": it.get("dur", 0),
                         "volume_db": it.get("volume_db", -25)})
    if br_audio:
        idx = add_clips(cmd, fc, br_audio, idx, "br", each=lambda _src, clip:
                        f",volume={db(float(clip.get('volume_db', -25))):.4f}")

    has_voice = bool(vos)
    has_music = bool(mus)
    if has_voice:
        gain = f",volume={db(voice_db):.4f}" if abs(voice_db) > 1e-6 else ""
        idx = add_clips(cmd, fc, vos, idx, "vn", tail=
                        f",loudnorm=I={VOICE_LUFS}:TP=-1.5:LRA=11{gain}")

    # Luot nay chi ra tieng: khong dua hook/nguon vao lam input. Anh phu thuoc
    # ve luot hinh ben duoi.
    hkd = float(hk.get("dur") or 0)

    if has_music:
        # Ha ve dung muc bang MOT he so co dinh do truoc (xem music_gain_db):
        # con so dB tren UI van co nghia voi moi bai, ma khong bi gain chay.
        def music_gain(src, clip):
            gdb = music_gain_db(src, clip, music_db)
            return f",volume={db(gdb):.4f}"
        idx = add_clips(cmd, fc, mus, idx, "mu", each=music_gain)
        if has_voice:
            fc += ["[vn]asplit=2[vo][sc0]",
                   # sidechaincompress dung khi tin hieu dieu khien het -> phai keo
                   # dai nhanh nay, neu khong nhac se tat theo giong doc
                   f"[sc0]apad=whole_dur={total:.3f}[sc]",
                   # ratio 9 nhan chim han nhac; 3 chi ha khoang 5 dB khi co giong
                   "[mu][sc]sidechaincompress=threshold=0.1:ratio=3:"
                   "attack=20:release=500[duck]",
                   "[vo][duck][nat]amix=inputs=3:duration=longest:normalize=0[base]"]
        else:
            fc += ["[mu][nat]amix=inputs=2:duration=longest:normalize=0[base]"]
    elif has_voice:
        fc += ["[vn][nat]amix=inputs=2:duration=longest:normalize=0[base]"]
    else:
        fc += ["[nat]anull[base]"]

    if br_audio:
        fc += ["[base][br]amix=inputs=2:duration=longest:normalize=0[mx]"]
    else:
        fc += ["[base]anull[mx]"]

    fade = max(0.0, total - 0.6)
    fc.append(f"[mx]apad=whole_dur={total:.3f},"
              f"afade=t=out:st={fade:.2f}:d=0.6,alimiter=limit=0.95[aout]")

    # HAI LUOT, khong tron hinh va tieng trong mot lenh.
    # Gop ca hai vao mot do thi loc thi ffmpeg lap lich hai nhanh doc lap nhau:
    # do duoc 9.1s mau tieng thua bi don vao mot diem giua video (goi AAC pts
    # cach nhau 0.00002s), tu do tro di tieng lech khoi hinh toi 6.9 dB — nghe
    # nhu tieng bat tat. Xuat tieng ra WAV truoc roi ghep la het han.
    wav = out.parent / f"{out.stem}_mix.wav"
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[aout]",
               "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
               "-t", f"{total:.3f}", str(wav)])

    # Cac canh duoc concat bang video copy de giu toc do. Neu hai source mang
    # metadata mau khac nhau (vi du WebP bt470bg -> PNG sRGB), decoder se bao
    # thay doi color space giua timeline va ffmpeg mac dinh KHOI TAO LAI toan
    # bo filter graph. Dong ho `t` cua chuoi overlay khi do quay ve 0: the chu
    # dang hien bi cat, con moi lop dat sau moc doi canh bien mat. Kich thuoc,
    # pix_fmt va SAR cua build_clip() da duoc chuan hoa; chi metadata mau doi,
    # nen giu nguyen graph la dung va tranh reset timestamp.
    vcmd = ["ffmpeg", "-y", "-reinit_filter", "0", "-i", str(timeline)]
    vfc = []
    vmap, cur = "0:v", "[0:v]"
    n = 1
    # Cho de mat na bo goc cua b-roll. Sinh ngay truoc khi encode va vut ngay
    # sau — chung phu thuoc kich thuoc da tinh ra nen khong cache duoc giua
    # hai lan render co so do khac nhau.
    mtmp = Path(tempfile.mkdtemp(prefix="ovm_"))
    if overlays:
        cur, n = ov_chain(overlays, vcmd, vfc, cur, n, total, mtmp)
        vmap = cur
    if hook and hkd > 0.01:
        a0 = float(hk.get("at") or 0)
        # The hook mo dan o cuoi. Muon fade thi anh phai thanh MOT CHUOI frame
        # (-loop + -framerate + -t), mot khung hinh tinh thi khong co gi de
        # noi suy. setpts day chuoi ve dung cho tren timeline khi hook khong
        # bat dau tu giay 0.
        fd = max(0.0, min(HOOK_FADE, hkd / 2))
        # Input van keo den het video; `enable=` an hook sau khi tat. Cat input
        # o cuoi hook co the khoa chuoi overlay. Van phai la mot CHUOI frame:
        # `fade` khong noi suy duoc tren mot khung tinh.
        vcmd += img_input(hook, total)
        # Cat ve dung vung co hinh: the hook chi chiem phan duoi khung nen
        # phan tren la trong suot hoan toan, ma `fade` + `overlay` van phai
        # chay tren no tung frame neu khong cat.
        hb = cbox_of((hk or {}).get("cbox"))
        hx, hy = (hb[0], hb[1]) if hb else (0, 0)
        f = f"[{n}:v]scale={W}:{H},"
        if hb:
            f += f"crop={hb[2]}:{hb[3]}:{hb[0]}:{hb[1]},"
        f += f"format=rgba,{img_loop(total)}"
        if fd > 0.01:
            # dong ho cua input trung voi timeline nen moc fade la tuyet doi
            f += f",fade=t=out:st={a0 + hkd - fd:.3f}:d={fd:.3f}:alpha=1"
        vfc += [f + "[hkv]",
                f"{cur}[hkv]overlay={hx}:{hy}:{EOFR}:"
                f"enable='between(t,{a0:.3f},{a0 + hkd:.3f})'[vhk]"]
        vmap, cur = "[vhk]", "[vhk]"
        n += 1
    if nguon:
        # Vach nguon phu SUOT video va khong bao gio mo dan -> mot khung tinh la
        # du, overlay tu lap lai no (eof_action=repeat). Day la lop duy nhat
        # duoc phep chi mot khung: no khong co `fade` nao de mat.
        #
        # Va vi no phu suot video nen day la lop dat nhat neu de kin khung:
        # vach chu that chi chiem ~2,6% dien tich khung.
        nb = cbox_of(ncb)
        nx, ny = (nb[0], nb[1]) if nb else (0, 0)
        vcmd += ["-i", str(nguon)]
        ng = f"[{n}:v]scale={W}:{H}"
        if nb:
            ng += f",crop={nb[2]}:{nb[3]}:{nb[0]}:{nb[1]}"
        vfc += [ng + "[ngv]",
                f"{cur}[ngv]overlay={nx}:{ny}:{EOFR}[vout]"]
        vmap = "[vout]"
        n += 1
    vcmd += ["-i", str(wav)]
    try:
        run_progress(vcmd + (["-filter_complex", ";".join(vfc)] if vfc else [])
            + ["-map", vmap, "-map", f"{n}:a",
               # "veryfast" chu KHONG "medium": do tren timeline that (32.8s,
               # 8 canh anh + hook + nguon) ra 3.94s so voi 7.78s, VMAF 89.07
               # so voi 89.80, va file con NHO hon (12.0 MB so voi 13.7 MB).
               # Mat 0.73 VMAF de lay lai gan mot nua thoi gian cua ca lan
               # render — day la buoc ton nhat, chiem 57.6% tong thoi gian.
               # Da thu h264_videotoolbox (phan cung, may M1 Pro): 5.29s, tuc
               # CHAM HON veryfast, vi luot nay nghen o giai ma + overlay chu
               # khong o ma hoa (do duoc 154% CPU). Dung ep no vao day.
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
               "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
               "-r", str(FPS), "-g", str(FPS * 2)] + AENC
            + ["-movflags", "+faststart", "-t", f"{total:.3f}", str(out)],
            total)
    finally:
        wav.unlink(missing_ok=True)
        shutil.rmtree(mtmp, ignore_errors=True)


def make_video(folder, out_path, cfg):
    folder = Path(folder)
    hook, voice, music, sources, nguon, bgimg = collect(folder)
    # Layer Nen dang tat mat tren ban dung -> quay ve vien blur cua chinh canh.
    if getattr(cfg, "no_bg", False):
        bgimg = None
    rng = random.Random(cfg.seed)

    voice_dur = 0.0
    motions = starts = aligns = levels = sizes = scene_opts = None
    if cfg.plan:
        # Web UI quyet dinh. Track nguon KHONG con canh hook rieng — hook la mot
        # lop phu doc lap, do dai cua no khong dinh gi toi canh 1.
        doc = json.loads(Path(cfg.plan).read_text(encoding="utf-8"))
        items = doc.get("scenes") or []
        scene_opts = items
        if "hook" in doc and not doc.get("hook"):
            hook = None               # UI chu dong xoa/tat hook
        for it in items:
            if not (folder / it["src"]).is_file():
                raise SystemExit(f"[BO QUA] {folder.name}: plan tro toi file "
                                 f"khong co: {it['src']}")
        HK = doc.get("hook") or {}
        NGB = (doc.get("nguon") or {}).get("cbox")
        VO = doc.get("voice") or []
        MU = doc.get("music") or []
        OVL = overlay_items(folder, doc)
        if isinstance(VO, dict): VO = [VO]     # tuong thich plan cu
        if isinstance(MU, dict): MU = [MU]
        VO = bind_audio_clips(folder, VO, voice)
        MU = bind_audio_clips(folder, MU, music)
        hook_dur = float(HK.get("dur", cfg.hook))
        scenes = [folder / it["src"] for it in items]
        durs = [float(it["dur"]) for it in items]
        motions = [it.get("motion") for it in items]
        aligns = [it.get("align") or "center" for it in items]
        starts = [float(it.get("in") or 0.0) for it in items]
        # Plan cu khong co 'scale' -> 100, tuc y het hanh vi truoc day.
        sizes = [float(it.get("scale") or 100) for it in items]
        # Am thanh goc cua moi video co muc rieng. Plan cu khong co nat_db thi
        # giu dung mac dinh CLI (-25 dB), nen mo lai du an cu khong doi tieng.
        levels = [float(it.get("nat_db", cfg.nat_db)) for it in items]
    else:
        HK = {}; OVL = []; NGB = None
        VO = bind_audio_clips(folder, None, voice)
        MU = bind_audio_clips(folder, None, music)
        voice_dur = duration_of(voice) if voice else 0.0
        need = voice_dur + TAIL if voice else 0.0
        if sources and voice:
            scenes = plan_scenes(sources, need)
            durs = split_durations(scenes, need)
        elif sources:
            # Khong co voice: moi source tu quyet do dai, giong auto_plan UI.
            scenes = list(sources)
            durs = [duration_of(s) if not is_img(s) else 4.0 for s in scenes]
        else:
            scenes, durs = [], []
        hook_dur = fit_hook(cfg.hook, max(need, sum(durs), cfg.hook))

    # Do dai video = layer DAI NHAT (hook / nguon / giong), tru khi web UI dat
    # tong tuong minh. Hinh thieu thi noi dai CANH CUOI, khong co lai ca timeline.
    want = None
    if cfg.plan:
        want = json.loads(Path(cfg.plan).read_text(encoding="utf-8")).get("total")
    def span(d, full):                          # lop chiem den giay thu may
        return float(d.get("at") or 0) + float(d.get("dur") or full)
    # Nhac chi keo dai video khi nguoi dung TU dat clip nhac. Khong dat thi no
    # la nen, tu lap/cat theo video — file nhac 5 phut khong duoc bien video
    # tin tuc thanh 5 phut.
    def far(clips, full):                       # clip xa nhat cua mot track
        return max((span(c, full) for c in clips), default=0.0)
    voice_active = bool(VO)
    music_active = bool(MU)
    if voice_active and not voice_dur:
        voice_dur = max((duration_of(c["_path"]) for c in VO), default=0.0)
    hook_active = bool(hook and hook.is_file() and hook_dur > 0.01)
    scene_active = any(float(d) > 0.01 for d in durs)
    renderable = bool(scene_active or hook_active or bgimg or nguon or OVL
                      or voice_active or music_active)
    if not renderable:
        # `total` chi la do dai, khong phai noi dung. Plan rong co total=5 van
        # phai bi tu choi, de UI/CLI khong xuat mot file den im lang ngoai y muon.
        raise SystemExit(f"[BO QUA] {folder.name}: tat ca layer deu trong")
    total = float(want) if want else max(
        sum(durs), span(HK, hook_dur) if hook_active else 0.0,
        far(VO, voice_dur + TAIL) if voice_active else 0.0,
        far(MU, 5.0) if music_active else 0.0,
        # b-roll / text keo dai video giong hook: dat mot the chu o cuoi ma
        # video cat truoc do thi the chu coi nhu khong ton tai
        far(OVL, 0.0),
        # Nen / nguon khong co duration; neu la layer duy nhat thi 5 giay.
        5.0 if (bgimg or nguon) else 0.0)
    if total <= 0.01:
        raise SystemExit(f"[BO QUA] {folder.name}: tat ca layer deu trong")
    if durs and sum(durs) < total - 0.01:
        gap = total - sum(durs)
        durs[-1] = round(durs[-1] + gap, 3)
        print(f"  ! nguon ngan hon video {gap:.1f}s — noi dai canh cuoi cho du")
    elif sum(durs) > total + 0.01:
        over = sum(durs) - total                    # tong bi dat ngan lai
        while over > 0.01 and durs:
            take = min(over, durs[-1] - MIN_CLIP)
            if take > 0.01:
                durs[-1] = round(durs[-1] - take, 3); over -= take
            if over > 0.01 and len(durs) > 1:
                over -= durs[-1]; durs.pop(); scenes.pop()
                if motions: motions.pop()
                if starts: starts.pop()
                if levels: levels.pop()
                if sizes: sizes.pop()
                if scene_opts: scene_opts.pop()
            else:
                break
        print(f"  ! tong dat ngan hon nguon — cat bot tu cuoi")
    hook_dur = max(0.0, min(hook_dur, total))

    weak = [s for s in scenes if is_img(s) and zoom_room(s) < 0.04]
    if weak:
        print("  ! source qua nho, phai de tinh: "
              + ", ".join(sorted({w.name for w in weak})))

    # Chuyen canh cua TUNG ranh gioi. Phai tinh SAU vong cat bot canh o tren —
    # scenes/durs/scene_opts moi vua bi pop, joins tinh truoc do se lech chi so.
    joins = scene_joins(scene_opts, scenes, durs, starts, cfg, rng)
    # Clip i duoc dung dai them dung td cua ranh gioi ngay SAU no; phan noi dai
    # do chinh la vat lieu ma xfade an vao, nen tong khong doi.
    pads = [(joins[i][1] if i < len(joins) else 0.0) for i in range(len(durs))]
    nfx = sum(1 for fx, _ in joins if fx)

    extra = total - (voice_dur + TAIL if voice_active else 0.0)
    print(f"  voice {voice_dur:.1f}s | {len(scenes)} canh | "
          f"transition {nfx if nfx else cfg.transition} | tong {total:.1f}s"
          + (f"  (+{extra:.1f}s sau khi het giong)" if extra > 0.05 else "")
          + ("  [plan]" if cfg.plan else ""))
    if not cfg.plan and len(scenes) > len(sources):
        print(f"  it source -> {len(sources)} file dung cho {len(scenes)} canh")

    tmp = Path(tempfile.mkdtemp(prefix="tt_"))
    try:
        # Chon chuyen dong TRUOC va TUAN TU: choose_motion() phai biet canh lien
        # truoc dung gi (khong de hai pan that lien tiep), nen buoc nay khong
        # song song duoc. Doi lai no chi doc metadata da nam trong _PROBE_CACHE
        # -> do duoc 0.05s cho ca 8 canh, khong dang ke.
        jobs, prev = [], None
        for i, (src, d) in enumerate(zip(scenes, durs)):
            m = choose_motion(src, motions[i] if motions else None, cfg, rng, prev)
            st = starts[i] if starts else 0.0
            c = tmp / f"{i:03d}.mp4"
            jobs.append((i, src, d, m, st, c))
            prev = m
            cut = "" if is_img(src) or not st else f"  tu {st:.1f}s"
            tx = "" if not i or not joins[i - 1][0] else \
                f"  <{joins[i - 1][0]} {joins[i - 1][1]:.2f}s>"
            print(f"    [{i+1}/{len(scenes)}] {src.name}  {d:.1f}s  [{m}]{cut}{tx}")

        def one(job):
            i, src, d, m, st, c = job
            build_clip(src, d + pads[i], c, m,
                       levels[i] if levels else cfg.nat_db, st,
                       forced_amt(src, m, bool(motions and motions[i])),
                       aligns[i] if aligns else "center", bgimg,
                       sizes[i] if sizes else 100,
                       scene_opts[i] if scene_opts else None)

        # Dung canh song song. ThreadPool chu khong ProcessPool: moi job chi
        # ngoi cho mot tien trinh ffmpeg con, GIL duoc nha trong luc do.
        # as_completed() cho marker tien do theo canh THUC SU xong; result() van
        # nem lai loi cua bat ky job nao that bai, dung nhu vong for cu.
        if len(jobs) > 1 and SCENE_JOBS > 1:
            with futures.ThreadPoolExecutor(max_workers=SCENE_JOBS) as ex:
                pending = [ex.submit(one, job) for job in jobs]
                for done, future in enumerate(futures.as_completed(pending), 1):
                    future.result()
                    # Dong lap ke hoach [i/n] o tren duoc in TRUOC khi ffmpeg
                    # chay, nen khong the dung no lam progress. Marker nay chi
                    # xuat hien sau khi mot canh da encode that su xong.
                    print(f"    [xong {done}/{len(jobs)}] canh")
        else:
            for done, job in enumerate(jobs, 1):
                one(job)
                print(f"    [xong {done}/{len(jobs)}] canh")
        clips = [job[5] for job in jobs]

        all_durs = [d + pads[i] for i, d in enumerate(durs)]
        timeline = tmp / "timeline.mp4"
        if clips:
            stitch(clips, all_durs, tmp, timeline, joins)
        else:
            blank_timeline(timeline, total, bgimg)
        HK = dict(HK); HK["dur"] = hook_dur
        if hook:
            print(f"    hook phu {hook_dur:.1f}s tu giay {float(HK.get('at') or 0):.1f}")
        if OVL:
            print(f"    {len(OVL)} lop phu b-roll/text")
        print("    dang encode video cuoi — buoc nay co the mat vai phut...")
        mix_and_export(timeline, total, out_path, cfg.music_db,
                       cfg.voice_db, hook, HK, VO, MU, nguon, OVL,
                       ncb=NGB)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"  => {out_path.name}  ({out_path.stat().st_size/1_048_576:.1f} MB)\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--batch", action="store_true", help="Xu ly moi folder con")
    ap.add_argument("--hook", type=float, default=5.0, help="Do dai hook (giay)")
    ap.add_argument("--transition", choices=["cut", "fade", "whip"],
                    default="cut", help="cut nhanh nhat; fade/whip encode lai")
    ap.add_argument("--td", type=float, default=0.2,
                    help="Do dai transition (giay), nen 0.15-0.25")
    ap.add_argument("--no-motion", action="store_true", help="Tat chuyen dong")
    ap.add_argument("--no-bg", action="store_true",
                    help="Bo qua anh nen bg* (layer Nen dang tat mat)")
    ap.add_argument("--seed", type=int, default=None,
                    help="Co dinh ngau nhien de render lai ra y het")
    ap.add_argument("--voice-db", type=float, default=0.0,
                    help="Chinh am luong giong doc so voi chuan (dB)")
    ap.add_argument("--music-db", type=float, default=-9.0,
                    help="Muc nhac nen so voi giong, sau khi da chuan hoa (mac dinh -9)")
    ap.add_argument("--nat-db", type=float, default=-25.0,
                    help="Muc tieng goc cua source video (mac dinh -25)")
    ap.add_argument("--plan", default=None,
                    help="File JSON dinh san tung canh (web UI dung)")
    ap.add_argument("--out", default=None, help="Thu muc xuat")
    cfg = ap.parse_args()

    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            sys.exit(f"Khong tim thay '{t}'. Cai FFmpeg va them vao PATH.")

    root = Path(cfg.path).expanduser().resolve()
    if not root.is_dir():
        sys.exit(f"Khong phai thu muc: {root}")
    outdir = Path(cfg.out).expanduser().resolve() if cfg.out else None

    if cfg.batch:
        targets = sorted(p for p in root.iterdir()
                         if p.is_dir() and not p.name.startswith((".", "_"))
                         and p != outdir)
    else:
        targets = [root]
    if not targets:
        sys.exit("Khong tim thay folder nao de xu ly.")
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)

    ok = fail = 0
    for t in targets:
        print(f"[{t.name}]")
        try:
            make_video(t, (outdir or t.parent) / f"{t.name}_tiktok.mp4", cfg)
            ok += 1
        except SystemExit as e:
            print(f"  {e}\n"); fail += 1
        except Exception as e:
            print(f"  [LOI] {t.name}: {e}\n"); fail += 1
    print(f"Xong: {ok} thanh cong, {fail} loi.")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
