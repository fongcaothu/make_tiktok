#!/usr/bin/env python3
"""
facebook_import.py — doc mot bai dang Facebook thanh dung cai schema ma popup
"Lay bai" cua web UI dang dung cho bao dien tu.

Vi sao KHONG ep article.py lam viec nay: article.py doc HTML roi cham diem mat
do chu de tim than bai. Facebook khong phuc vu HTML do — trang tra ve cho mot
client khong dang nhap gan nhu chi co mot khung <div id="ssrb_..."> rong va mot
dong script. Thu duy nhat lay duoc chac chan la META og: va thu ma yt-dlp boc
ra tu GraphQL. Do la hai duong hoan toan khac voi bo doc bai bao, nen chung o
mot file rieng.

Chi dung thu vien chuan + yt-dlp (subprocess). Khong Selenium, khong bs4,
khong doc cookie trinh duyet — cookie chi den tu duong nguoi dung KHAI RO
(--facebook-cookies).

Chay doc lap duoc:

    python3 files/facebook_import.py "<link>"            # in tom tat
    python3 files/facebook_import.py "<link>" --json     # in JSON
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlunparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import article as ART                                          # noqa: E402
# Tran thoi luong khai o video_understand.py — do la cho chay buoc phan tich.
# Chi mot chieu phu thuoc: video_understand khong biet gi ve Facebook.
from video_understand import FB_ANALYSIS_MAX_SECONDS           # noqa: E402

SCHEMA = 1          # doi cach doc/phan tich thi tang len, cache cu tu het han

# ------------------------------------------------------------------ nguong
#
# Caption "du" thi KHONG chay mot buoc phan tich nao — day la acceptance
# criterion, khong phai toi uu cho vui: mot lan transcription + vision ton vai
# chuc giay va tien API, trong khi caption cua fanpage tin tuc thuong da la
# nguyen mot ban tin.
#
# 280 ky tu ~ mot doan 3-4 cau, du de AI viet lai thanh 60-90 giay loi doc ma
# khong phai bia them gi. Duoi muc do thi ban viet lai chac chan phai phinh ra
# so voi nguon — tuc la bia.
# 45 tu la duong CHEO: caption tieng Viet nhieu dau cach nen 45 tu ~ 230-260 ky
# tu; giu ca hai de mot caption viet lien khong dau cach van qua duoc.
FB_TEXT_MIN_CHARS = 280
FB_TEXT_MIN_WORDS = 45

# Tran tai va tran phan tich. Video Facebook dai (livestream luu lai) co the
# vai GB — tai ve roi moi biet la qua muon.
FB_MAX_VIDEO_BYTES = 300 * 1024 * 1024

# Bao nhieu video duoc phan tich trong MOT lan nhap bai. Bai nhieu video thi
# nguoi dung tich chon; day chi la chot chan cuoi cho duong goi thang API.
FB_MAX_ANALYZE_VIDEOS = 2

YTDLP_TIMEOUT = 180                     # mot lan lay metadata
YTDLP_DL_TIMEOUT = 900                  # mot lan tai video

# ------------------------------------------------------------------- host
#
# So bang HOST DAY DU, khong so chuoi con: `"facebook.com" in host` cho
# `facebook.com.attacker.example` di qua. Phai la dung ten mien do, hoac mot
# ten mien con cua no.
FB_DOMAINS = ("facebook.com", "fb.watch", "fb.com", "facebookwkhpilnemxj7asaniu7vnjjbiltxjqhye3mhbshg7kx5tfyd.onion")

# Duong dan cua mot BAI DANG. Facebook con hang tram duong khac (trang chu,
# marketplace, group listing) ma khong co noi dung nao de nhap.
FB_PATH_RE = re.compile(
    r"^/(?:"
    r"(?:[^/]+/)?(?:posts|videos|reel|reels|photos|photo)(?:/|$)"
    r"|watch(?:/|$)"
    r"|reel/|video\.php|photo\.php|permalink\.php|story\.php"
    r"|share/(?:p|v|r)/"
    r"|groups/[^/]+/(?:posts|permalink)/"
    r"|[^/]+/posts/"
    r")", re.I)


def fb_host(url):
    """Ten mien cua mot URL http/https, hoac "" neu khong phai."""
    try:
        p = urlparse(url or "")
    except ValueError:
        return ""
    if p.scheme not in ("http", "https"):
        return ""
    return (p.hostname or "").lower().rstrip(".")


def fb_host_ok(url):
    """HOST cua URL nay co phai Facebook khong — KHONG doi duong dan.

    Dung cho URL do CHINH yt-dlp tra ve (webpage_url cua tung entry): chung
    luon la link bai that nhung dang duong dan thi khong bao dam khop
    FB_PATH_RE. Van phai chan o muc host — thieu no thi mot goi
    /api/facebook-analyze co the sai server tai bat ky URL nao.
    """
    h = fb_host(url)
    return bool(h) and any(h == d or h.endswith("." + d) for d in FB_DOMAINS)


def is_facebook_url(url):
    """URL nay co phai mot bai dang Facebook khong.

    Chi nhan http/https, va chi nhan HOST dung ten mien Facebook. `fb.watch`
    thi moi duong dan deu hop le (no chi la rut gon); `facebook.com` thi phai
    tro toi mot bai dang cu the — trang chu hay marketplace khong co gi de nhap.
    """
    h = fb_host(url)
    if not h:
        return False
    if not any(h == d or h.endswith("." + d) for d in FB_DOMAINS):
        return False
    if h == "fb.watch" or h.endswith(".fb.watch"):
        return True
    path = urlparse(url).path or "/"
    if FB_PATH_RE.match(path):
        return True
    # `?story_fbid=` / `?v=` / `?fbid=` — kieu link cu, duong dan khong noi len gi
    q = parse_qs(urlparse(url).query)
    return bool(q.get("story_fbid") or q.get("fbid") or q.get("v"))


def normalize_url(url):
    """Bo tham so theo doi, giu duong dan. LUON tra ve ca ban goc o cho goi.

    Chi bo nhung khoa chac chan la rac (`fbclid`, `__tn__`, `utm_*`...): cac
    khoa nhu `story_fbid`/`id`/`v` LA can cuoc cua bai, bo di la mat bai.
    """
    p = urlparse((url or "").strip())
    drop = re.compile(r"^(fbclid|__tn__|__cft__|__xts__|_rdr|"
                      r"utm_[a-z_]+|mibextid|rdid|ref|refsrc)", re.I)
    keep = []
    for part in (p.query or "").split("&"):
        if not part:
            continue
        k = part.split("=", 1)[0]
        if not drop.match(k):
            keep.append(part)
    # m./web./l. -> www. cho on dinh, nhung khong doi ten mien goc
    host = (p.hostname or "").lower()
    if host.startswith(("m.", "web.", "mbasic.", "l.")):
        host = "www." + host.split(".", 1)[1]
    netloc = host + (f":{p.port}" if p.port else "")
    return urlunparse((p.scheme or "https", netloc, p.path, "",
                       "&".join(keep), ""))


# --------------------------------------------------------------- lam sach
#
# Caption "rac" — co chu nhung khong noi len su kien nao. Day la nhung dong
# PHAI bi vut TRUOC khi do do dai, khong thi mot caption
# "Xem ngay 👇👇 #tintuc #viral https://..." dai 60 ky tu lai duoc coi la co
# noi dung.
CTA_RE = re.compile(
    r"^(?:xem\s*(?:ngay|them|chi\s*tiet|video|clip)?"
    r"|moi\s*(?:xem|ban|quy\s*vi|ca\s*nha)"
    r"|full\s*(?:clip|video)?"
    r"|chi\s*tiet(?:\s*tai)?"
    r"|link\s*(?:o|trong|duoi)"
    r"|nguon\s*:?"
    r"|theo\s*doi|follow|share|like|comment|dang\s*ky"
    r"|clip|video|hot|nong|xem\s*di|xem\s*ne"
    r")\W*$", re.I)
HASH_ONLY_RE = re.compile(r"^(?:#\S+\s*)+$")
URL_ONLY_RE = re.compile(r"^\s*(?:https?://\S+\s*)+$", re.I)
URL_RE = re.compile(r"https?://\S+", re.I)
# Reel/video Facebook do yt-dlp boc ra hay co title dang:
#   71K views · 962 reactions | "noi dung that" #KSC | Ten fanpage
# Hai cum o hai dau la thong ke/gắn nhan cua Facebook, khong phai loi doc.
# Chi bat prefix neu con so di kem DUNG mot nhan tuong tac — khong duoc vut
# con so that o dau ban tin nhu "12 nguoi duoc cuu...".
ENGAGEMENT_PREFIX_RE = re.compile(
    r"^\s*(?:(?:\d+(?:[.,]\d+)?\s*(?:K|M|B|TR|TRIỆU|NGHÌN)?\s*)"
    r"(?:views?|lượt\s*xem|reactions?|lượt\s*(?:cảm\s*xúc|thích)|"
    r"likes?|comments?|bình\s*luận|shares?|lượt\s*chia\s*sẻ)"
    r"\s*(?:[·•|]\s*)?)+", re.I)
HASHTAG_RE = re.compile(r"(?<!\w)#[\w]+", re.UNICODE)


def _strip_accents(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def _is_wordish(ch):
    """Ky tu nay co dong gop nghia khong — chu hoac so.

    Emoji, dau cau va ky hieu deu khong. Dung `unicodedata` thay vi mot danh
    sach emoji: danh sach thi lac hau ngay khi Unicode ra ban moi.
    """
    return ch.isalnum()


def _strip_page_tail(text, page_name=""):
    """Bo `| Ten fanpage` o CUOI caption, chi khi ten khop chinh xac.

    Bat buoc co dau phan cach. Khong xoa mot cau that chi vi no tinh co ket
    thuc bang ten fanpage.
    """
    page = " ".join(str(page_name or "").split())
    if not page:
        return text
    return re.sub(r"\s*[|·•]\s*" + re.escape(page) + r"\s*$", "", text,
                  flags=re.I)


def _strip_outer_quote(text):
    pairs = {'"': '"', "'": "'", "“": "”", "‘": "’"}
    t = (text or "").strip()
    if len(t) >= 2 and t[0] in pairs and t[-1] == pairs[t[0]]:
        return t[1:-1].strip()
    return t


def clean_caption(raw, page_name=""):
    """Caption tho -> caption dung duoc lam nguon cho AI.

    Vut: thong ke views/reactions o dau, hashtag, ten fanpage gan o cuoi, dong
    chi co link, va loi keu goi tuong tac. Giu nguyen so lieu/noi dung that.
    """
    out = []
    for line in (raw or "").replace("\r", "").split("\n"):
        t = line.strip()
        if not t:
            out.append("")
            continue
        if HASH_ONLY_RE.match(t) or URL_ONLY_RE.match(t):
            continue
        if CTA_RE.match(_strip_accents(t)):
            continue
        t = URL_RE.sub("", t).strip()
        t = ENGAGEMENT_PREFIX_RE.sub("", t).strip()
        t = _strip_page_tail(t, page_name)
        t = HASHTAG_RE.sub("", t)
        # Don dau ngan cach ma hai phep tren de lai; sau khi bo het phan rac,
        # cap ngoac kep boc TOAN caption cung khong con y nghia voi Voice.
        t = re.sub(r"^\s*[|·•]+\s*|\s*[|·•]+\s*$", "", t).strip()
        t = _strip_outer_quote(t)
        t = re.sub(r"[ \t]{2,}", " ", t).strip()
        # Con lai khong con chu/so nao (dong emoji thuan) thi vut
        if not any(_is_wordish(c) for c in t):
            continue
        out.append(t)
    # Gop nhieu dong trong lien tiep thanh mot
    txt = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return txt


def caption_quality(raw, page_name=""):
    """Caption nay co DU de viet lai khong.

    Tra ve dict: {text, chars, words, ok, why}. `text` la ban da lam sach —
    day chinh la ban se di vao AI, nen do do dai tren no chu khong tren ban
    tho: "Xem ngay #hot #viral https://fb.me/x" dai 38 ky tu ma sach thi con 0.
    """
    text = clean_caption(raw, page_name)
    chars = len(text)
    words = len(text.split())
    if not text:
        return {"text": "", "chars": 0, "words": 0, "ok": False,
                "why": "Bai khong co caption nao doc duoc "
                       "(chi co hashtag, emoji hoac link)."}
    ok = chars >= FB_TEXT_MIN_CHARS or words >= FB_TEXT_MIN_WORDS
    return {"text": text, "chars": chars, "words": words, "ok": ok,
            "why": None if ok else
                   (f"Caption chi {chars} ky tu / {words} tu — duoi nguong "
                    f"{FB_TEXT_MIN_CHARS} ky tu hoac {FB_TEXT_MIN_WORDS} tu.")}


# ---------------------------------------------------------------- yt-dlp
#
# Cac cau loi cua extractor Facebook. Doi thanh tieng Viet vi dong tho
# ("ERROR: [facebook] 123: Cannot parse data") khong noi cho nguoi dung biet
# phai lam gi.
ERR_MAP = (
    (r"login|log in|sign in|cookies|authenticat|not logged",
     "Bai nay doi dang nhap Facebook. Neu ban co quyen xem, chay web UI voi "
     "--facebook-cookies \"<duong dan cookies.txt>\"."),
    (r"private|not available|no longer available|content isn'?t available"
     r"|removed|deleted",
     "Bai da bi go, dat rieng tu, hoac khong con xem duoc bang link nay."),
    (r"checkpoint|suspicious|temporarily blocked|rate.?limit|too many",
     "Facebook dang chan tam thoi (checkpoint / gioi han truy cap). Doi mot "
     "lat roi thu lai, hoac dung cookie cua mot tai khoan co quyen xem."),
    (r"unsupported url|no video|unable to extract|cannot parse|regex",
     "yt-dlp khong doc duoc dang link nay (bai chi co anh, hoac Facebook vua "
     "doi cau truc trang). Thu dan link dang facebook.com/<page>/posts/<id>."),
    (r"unable to download webpage|timed out|connection|network|resolve",
     "Khong ket noi duoc toi Facebook. Kiem lai mang roi thu lai."),
)


def ytdlp_message(stderr):
    """Dong loi tho cua yt-dlp -> mot cau tieng Viet noi duoc phai lam gi."""
    low = (stderr or "").lower()
    for pat, msg in ERR_MAP:
        if re.search(pat, low):
            return msg
    line = ""
    for ln in (stderr or "").splitlines():
        if ln.strip().startswith("ERROR:"):
            line = ln.strip()
    return ("Khong doc duoc bai Facebook nay."
            + (f" ({line[:200]})" if line else ""))


def ytdlp_base(ytdlp="yt-dlp", cookies=None):
    """Bo co chung cho moi lan goi yt-dlp o duong Facebook.

    `--ignore-config` de mot ~/.config/yt-dlp/config cua nguoi dung khong am
    tham doi dinh dang hay thu muc xuat.
    KHONG bao gio them --cookies-from-browser: doc ca kho cookie cua trinh
    duyet la thu nguoi dung chua yeu cau.
    """
    cmd = [ytdlp, "--ignore-config", "--no-warnings", "--no-progress",
           "--socket-timeout", "30", "--retries", "3", "--extractor-retries", "2"]
    if cookies:
        cmd += ["--cookies", str(cookies)]
    return cmd


def ytdlp_ready(ytdlp="yt-dlp"):
    return bool(shutil.which(ytdlp) or Path(ytdlp).is_file())


def _run(cmd, timeout, stop=None, on_proc=None):
    """Chay mot lenh, tra ve (ma thoat, stdout, stderr).

    `on_proc` de nguoi goi day tien trinh vao job["proc"] — /api/cancel chi
    giet duoc thu nam o do.
    """
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", errors="ignore")
    if on_proc:
        on_proc(proc)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        err = (err or "") + "\nERROR: timed out"
    finally:
        if on_proc:
            on_proc(None)
    return proc.returncode, out or "", err or ""


# Tieu de rac ma extractor tra ve khi khong boc duoc caption. Lay lam tieu de
# hook thi ra mot the ghi "Facebook" — dung la thu tai lieu cam.
JUNK_TITLE_RE = re.compile(
    r"^(facebook|facebook watch|video|reel|photo|untitled"
    r"|facebook video|watch)\s*$", re.I)


def _entries(info):
    """Mot goi -J cua yt-dlp -> danh sach entry that su co media.

    Bai nhieu video ra `_type: playlist`; mot video / mot reel ra thang mot
    entry. Duyet de quy vi playlist long playlist la co that o bai chia se lai.
    """
    if not isinstance(info, dict):
        return []
    if info.get("_type") == "playlist":
        out = []
        for e in info.get("entries") or []:
            out += _entries(e)
        return out
    return [info] if info.get("id") or info.get("url") else []


def _best_thumb(entry):
    """Thumbnail to nhat cua mot entry, hoac ""."""
    best, area = entry.get("thumbnail") or "", 0
    for t in entry.get("thumbnails") or []:
        u = t.get("url") or ""
        if not u.startswith(("http://", "https://")):
            continue
        a = int(t.get("width") or 0) * int(t.get("height") or 0)
        # Khong co kich thuoc thi coi nhu nho nhat — nhung van hon khong co gi
        if a > area or (not best and a == 0):
            best, area = u, a
    return best


def _iso_date(entry, info):
    for src in (entry, info):
        ts = src.get("timestamp")
        if isinstance(ts, (int, float)) and ts > 0:
            return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")
        ud = str(src.get("upload_date") or "")
        if re.fullmatch(r"\d{8}", ud):
            return f"{ud[:4]}-{ud[4:6]}-{ud[6:]}"
    return ""


def _page_name(entry, info):
    for src in (entry, info):
        for k in ("uploader", "channel", "creator", "uploader_id", "channel_id"):
            v = " ".join(str(src.get(k) or "").split())
            # uploader_id cua Facebook hay la mot day so — khong phai ten
            if v and not v.isdigit():
                return v[:120]
    return ""


def _caption_of(entry, info):
    """Caption that su cua bai.

    Extractor Facebook dat NOI DUNG BAI o `description`; `title` thuong la
    caption bi cat cut, hoac tho han la chuoi "Facebook". Nen lay cai nao dai
    hon, va bo qua title rac.
    """
    cands = []
    for src in (entry, info):
        for k in ("description", "title"):
            v = str(src.get(k) or "").strip()
            if v and not JUNK_TITLE_RE.match(v):
                cands.append(v)
    if not cands:
        return ""
    return max(cands, key=len)


def _og_fallback(url):
    """Bai chi co ANH thi yt-dlp khong nhan — doc the og: cua chinh trang.

    Facebook van phuc vu og:title / og:description / og:image cho mot client
    khong dang nhap o phan lon bai CONG KHAI. Khong doc duoc thi tra ve dict
    rong; nguoi goi bao loi cua yt-dlp chu dung bao loi cua duong lui nay —
    cung nep voi bac thang media_cands() ben webui.
    """
    try:
        html, real = ART.fetch_html(url)
    except Exception:
        return {}
    g = ART.Grab()
    try:
        g.feed(html)
    except Exception:
        pass
    g._flush()
    meta = g.meta
    img = meta.get("og:image") or meta.get("og:image:url") or ""
    return {"url": real or url,
            "title": ART.clean_text(meta.get("og:title", "")),
            "desc": ART.clean_text(meta.get("og:description", "")),
            "image": img if str(img).startswith(("http://", "https://")) else ""}


def facebook_fetch(url, cookies=None, ytdlp="yt-dlp", on_log=None):
    """Doc mot bai Facebook. Tra ve dict cung khuon voi ART.fetch_article():

        {url, title, site, desc, text, date, images, videos, post_id,
         source, caption, caption_check, needs_analysis}

    - `images` = [{url, alt, w, h}]  (nhu bai bao — di thang vao popup)
    - `videos` = [{url, alt, kind, dl, duration, thumb, id}]
      `dl: "ytdlp"` bao cho article_import() biet phai tai bang yt-dlp chu
      khong phai bang ART.grab_video().
    """
    say = on_log or (lambda *_: None)
    raw_url = (url or "").strip()
    if not is_facebook_url(raw_url):
        raise RuntimeError(
            "Link nay khong phai mot bai dang Facebook. Dan link dang "
            "facebook.com/<page>/posts/<id>, /videos/<id>, /reel/<id> "
            "hoac fb.watch/<id>.")
    norm = normalize_url(raw_url)

    info, y_err = {}, ""
    if not ytdlp_ready(ytdlp):
        y_err = ("May chua co yt-dlp — khong lay duoc video hay metadata cua "
                 "Facebook. Cai bang: brew install yt-dlp")
        say(y_err)
    else:
        say("dang hoi yt-dlp ve bai nay...")
        code, out, err = _run(
            ytdlp_base(ytdlp, cookies) + ["-J", "--", norm], YTDLP_TIMEOUT)
        if code == 0 and out.strip():
            try:
                info = json.loads(out)
            except ValueError:
                y_err = "yt-dlp tra ve JSON khong doc duoc."
        else:
            y_err = ytdlp_message(err)
            say(y_err)

    entries = _entries(info)
    caption = _caption_of(entries[0] if entries else {}, info)
    page = _page_name(entries[0] if entries else {}, info)
    date = _iso_date(entries[0] if entries else {}, info)
    post_id = str(info.get("id") or (entries[0].get("id") if entries else "") or "")

    videos, images, seen = [], [], set()
    for e in entries:
        vid_url = (e.get("webpage_url") or e.get("original_url")
                   or e.get("url") or norm)
        vid = str(e.get("id") or "")
        key = vid or vid_url
        if key in seen:
            continue
        seen.add(key)
        dur = e.get("duration")
        alt = clean_caption(_caption_of(e, {}) or caption, page) or page
        videos.append({
            "url": vid_url, "id": vid, "kind": "ytdlp", "dl": "ytdlp",
            "alt": alt[:200],
            "duration": float(dur) if isinstance(dur, (int, float)) else 0.0,
            "thumb": _best_thumb(e),
        })
        th = _best_thumb(e)
        if th and th not in seen:
            seen.add(th)
            images.append({"url": th, "alt": alt[:200],
                           "w": 0, "h": 0, "poster": True})

    # Bai chi co ANH: yt-dlp khong tra ve gi. Doc the og: — Facebook van phuc
    # vu chung cho bai cong khai.
    og = {}
    if not entries:
        say("khong co video nao — thu doc the og: cua trang")
        og = _og_fallback(norm)
        if og.get("image"):
            images.append({"url": og["image"],
                           "alt": (og.get("title") or "")[:200], "w": 0, "h": 0})
        caption = caption or og.get("desc") or ""
        page = page or ""
        if not caption and not images:
            raise RuntimeError(
                y_err or "Khong lay duoc caption, anh hay video nao tu bai nay.")

    check = caption_quality(caption, page)
    title = check["text"].split("\n")[0][:160] if check["text"] else (
        og.get("title") or page or "Bai dang Facebook")
    site = page or "Facebook"

    return {
        "url": raw_url,                 # LUON la link goc nguoi dung dan vao
        "canonical": norm,
        "title": title,
        "site": site,
        "desc": (og.get("desc") or "")[:400],
        "text": check["text"],
        "caption": caption,
        "date": date,
        "images": images,
        "videos": videos,
        "post_id": post_id,
        "page_name": page,
        "source": "facebook",
        "caption_check": check,
        # Caption du thi KHONG phan tich gi ca. Day la co ma web UI doc de
        # noi cho nguoi dung biet buoc nao sap chay.
        "needs_analysis": bool(not check["ok"] and videos),
        "ytdlp_error": y_err or "",
    }


# ------------------------------------------------------------- tai video
def video_filename(entry_id, url):
    """Ten thu muc staging cho mot video — on dinh theo can cuoc cua no."""
    key = entry_id or url
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def download_video(url, dest_dir, cookies=None, ytdlp="yt-dlp",
                   max_bytes=FB_MAX_VIDEO_BYTES,
                   max_seconds=FB_ANALYSIS_MAX_SECONDS,
                   on_log=None, on_proc=None, stop=None):
    """Tai MOT video Facebook ve `dest_dir`. Tra ve Path, hoac nem RuntimeError.

    Da co file trong `dest_dir` thi tra lai luon — day la cho giu loi hua
    "khong tai cung mot video hai lan trong mot lan nhap bai": buoc phan tich
    tai vao staging, buoc Ap dung lay lai chinh file do.
    """
    say = on_log or (lambda *_: None)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    have = sorted(p for p in dest_dir.glob("video.*")
                  if p.is_file() and p.stat().st_size > 0)
    if have:
        say(f"dung lai ban da tai: {have[0].name}")
        return have[0]
    if not ytdlp_ready(ytdlp):
        raise RuntimeError("May chua co yt-dlp — khong tai duoc video Facebook.")
    if stop and stop():
        raise RuntimeError("cancelled")

    # `bv*+ba/b` giu ca hinh lan tieng; `--max-filesize` chan truoc khi tai chu
    # khong phai sau. `--match-filter` chan video qua dai — livestream luu lai
    # co the vai gio, tai ve roi moi biet la qua muon.
    cmd = ytdlp_base(ytdlp, cookies) + [
        "--no-playlist",
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b[ext=mp4]/b",
        "--merge-output-format", "mp4",
        "--max-filesize", str(int(max_bytes)),
        # Dau `?` la phep so sanh cho phep field duration bi thieu. Viet
        # `duration < 600 | !duration` trong MOT --match-filter la sai:
        # yt-dlp coi ca `600 | !duration` la chuoi, roi Python so float < str.
        "--match-filter", f"duration <? {int(max_seconds)}",
        "-o", str(dest_dir / "video.%(ext)s"),
        "--", url,
    ]
    code, out, err = _run(cmd, YTDLP_DL_TIMEOUT, on_proc=on_proc)
    if stop and stop():
        raise RuntimeError("cancelled")
    got = sorted(p for p in dest_dir.glob("video.*")
                 if p.is_file() and p.stat().st_size > 0)
    if got:
        return got[0]
    blob = (out or "") + "\n" + (err or "")
    if re.search(r"larger than|max-filesize", blob, re.I):
        raise RuntimeError(
            f"Video vuot tran {max_bytes // (1024 * 1024)} MB — khong tai de "
            f"phan tich. Tai tay roi keo vao timeline neu van can.")
    if re.search(r"does not pass filter|match.?filter", blob, re.I):
        raise RuntimeError(
            f"Video dai hon {max_seconds // 60} phut — khong phan tich. "
            f"Cat ngan roi dua vao tay neu van can.")
    raise RuntimeError(ytdlp_message(err) if code != 0
                       else "yt-dlp khong tra ve file video nao.")


# ----------------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(description="Doc mot bai dang Facebook.")
    ap.add_argument("url")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--cookies", default=None)
    a = ap.parse_args()
    try:
        d = facebook_fetch(a.url, cookies=a.cookies,
                           on_log=lambda m: print("  ..", m, file=sys.stderr))
    except RuntimeError as e:
        sys.exit(f"LOI: {e}")
    if a.json:
        print(json.dumps(d, ensure_ascii=False, indent=1))
        return
    print(f"nguon   : {d['site']}")
    print(f"ngay    : {d['date'] or '?'}")
    print(f"post id : {d['post_id'] or '?'}")
    c = d["caption_check"]
    print(f"caption : {c['chars']} ky tu / {c['words']} tu -> "
          f"{'DU' if c['ok'] else 'THIEU'}"
          + (f" ({c['why']})" if c["why"] else ""))
    print(f"anh     : {len(d['images'])}   video: {len(d['videos'])}")
    print(f"phan tich video: {'CO' if d['needs_analysis'] else 'KHONG'}")
    print()
    print(d["text"][:1500])


if __name__ == "__main__":
    main()
