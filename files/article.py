#!/usr/bin/env python3
"""
article.py — lay tieu de, noi dung va anh tu mot link bai bao.

Chi dung thu vien chuan cua Python (urllib + html.parser). Khong can bs4,
newspaper3k hay Pillow — de con chay duoc bang chinh interpreter dang chay
webui.py (3.14, khong co goi ngoai nao).

Dung doc lap:

    python3 files/article.py "<link>"                  # chi doc, in JSON ra stdout
    python3 files/article.py "<link>" --out "<folder>"  # tai anh + ghi content_data.txt

Dung nhu thu vien:

    art = fetch_article(url)            # {title, site, desc, text, images[...]}
    saved = download_images(art["images"], folder, referer=url)
"""

import argparse
import gzip
import shutil
import subprocess
import io
import json
import re
import ssl
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.request
import zlib
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")

HTML_MAX = 8 << 20        # 8 MB — trang bao nang nhat cung khong toi
IMG_MAX = 24 << 20        # 24 MB moi anh
IMG_MIN_PX = 400          # be hon nay gan nhu chac chan la icon/avatar
# GIF DONG di theo nguong rieng, va do o chieu LON chu khong doi ca hai chieu:
# no la clip bien tap chu khong bao gio la icon, ma bao cat clip rat det —
# VietNamNet nhung canh rung lac 480x251 va 405x270, ca hai deu truot
# IMG_MIN_PX o chieu cao roi bi vut truoc khi kip tai xong.
GIF_MIN_PX = 240
TIMEOUT = 25

# The co noi dung KHONG phai HTML: HTMLParser doc chung o che do CDATA nen the
# dong bao gio cung ve dung — dem bang bien dem duoc.
RAW_TAGS = {"script", "style"}

# The khong bao gio chua chu cua bai. Dem bang STACK chu khong bang bien dem:
# mot the o day khong dong (bao Viet quen </head> la chuyen thuong) ma dem bang
# bien thi ca phan con lai cua trang bi coi la nam trong no -> mat sach bai.
SKIP_TAGS = {"noscript", "template", "svg", "iframe",
             "head", "nav", "footer", "aside", "select", "button"}

# KHONG co "form" o day: baotintuc.vn (va moi trang ASP.NET WebForms) boc CA
# <body> trong mot the <form runat=server>, bo qua form la bo qua ca bai. Chu
# nam trong o tim kiem that thi da bi JUNK ("search") va cham diem mat do loai.

# The mang chu cua bai
TEXT_TAGS = {"p", "h2", "h3", "h4", "blockquote", "li"}

VOID = {"img", "br", "hr", "input", "meta", "link", "source", "col", "area",
        "base", "embed", "param", "track", "wbr"}

# class/id cua khoi khong phai than bai — bat theo chuoi con, chu thuong
JUNK = ("comment", "related", "share", "social", "breadcrumb", "tag-list",
        "tags", "advert", "adsbygoogle", "banner", "sidebar", "menu", "widget",
        "newsletter", "subscribe", "recommend", "popular", "trending",
        "most-read", "most-view", "author-box", "footer", "nav",
        "pagination", "box-tinlienquan", "tin-lien-quan", "doc-them",
        "cung-chuyen-muc", "video-player", "outbrain", "taboola", "zone-",
        "list-news", "news-item", "item-news",
        # KHONG co "header" tran o day — no khop CA "article__header" cua Tien
        # Phong, ma do chinh la o chua sapo. Chi bat dau trang that:
        "site-header", "page-header", "main-header", "top-header", "masthead",
        # khoi "tin nhung" cua VietNamNet: mot the <article> cua bai KHAC nhet
        # vao giua than bai, keo theo ca anh lan tieu de khong lien quan
        "ck-cms-insert", "vnnembed", "vnn-template", "insert-news")

# ---------------------------------------------------------------- caption
# Chu thich anh KHONG phai noi dung bai: doc len video thanh "Mot cua hang kinh
# doanh vang cua Bao Tin Manh Hai, anh Bao Tin Manh Hai" giua chung mot cau
# chuyen. Bat theo ba tang, tang nao an cung duoc.
#
# Tang 1 — cau truc. Da soi markup that cua 9 dau bao, ca 9 deu boc caption
# trong <figure>/<figcaption>:
#     VnExpress   figure.tplCaption > figcaption > p.Image
#     Dan tri     figure.image      > figcaption > p
#     Thanh Nien  figure.VCSortableInPreviewMode > figcaption.PhotoCMS_Caption > p
#     VTC         figure.expNoEdit  > figcaption > p.expEdit
#     VietNamNet  figcaption (chu nam thang trong the, khong boc <p>)
CAP_TAGS = ("figure", "figcaption")

# Tang 2 — class/id. Vai cho de credit anh RA NGOAI figcaption, thanh mot hop
# rieng ben canh: Thanh Nien co div.PhotoCMS_Author ("ẢNH: T.N") va
# div.VideoCMS_Caption nam ngoai <figure>.
CAP_CLASS = ("caption", "photocms_author", "videocms_author", "photocms_caption",
             "videocms_caption", "img-desc", "imgdesc", "desc-img", "img-cap",
             "photo-cap", "image-cap", "media-cap", "chu-thich", "chuthich",
             "credit", "source-img", "img-source", "tplcaption")

# Tang 3 — hinh dang cau chu, cho bao nao khong danh dau gi ca. Chi soi doan
# NGAN: doan dai la van bai that, du co chua chu "Ảnh:" o giua.
CAP_MAX = 350
CAP_HEAD = re.compile(
    r"^\s*[\(\[\-–—]*\s*"
    r"(ảnh|anh|hình ảnh|hinh anh|hình|hinh|video|clip|đồ họa|do hoa|"
    r"biểu đồ|bieu do|infographic|nguồn ảnh|nguon anh|nguồn|nguon|photo|source)"
    r"\s*[::]", re.I)
CAP_TAIL = re.compile(
    r"[\(\[\-–—•|,.]\s*"
    r"(ảnh|anh|hình|hinh|video|clip|đồ họa|do hoa|nguồn ảnh|nguon anh|photo)"
    r"\s*[::][^.;:]{0,70}[\)\]]?\s*$", re.I)


def caption_block(g, path, text):
    """Doan chu nay co phai chu thich anh khong?"""
    for i in path:
        n = g.nodes.get(i)
        if not n:
            continue
        if n["tag"] in CAP_TAGS:
            return True
        s = n["cls"] + " " + n["eid"]
        if any(c in s for c in CAP_CLASS):
            return True
    t = (text or "").strip()
    return len(t) <= CAP_MAX and bool(CAP_HEAD.match(t) or CAP_TAIL.search(t))


# Anh chac chan khong phai anh cua bai — bat theo dia chi file.
#
# Hai chi tiet da tra gia moi biet:
#
# - PHAI co nhom quang cao ("banner", "quang-cao", "/ads/", "promo",
#   "sponsor"). Truoc day nhung chu do chi nam trong JUNK — la danh sach
#   CLASS cua khoi chu — nen banner "banner_introduce_tto.png" cua Tuoi Tre di
#   thang vao lam mot canh cua video.
#
# - "avatar" chi chan khi la mot DOAN DUONG DAN ("/avatar/"). Rat nhieu CDN bao
#   Viet dat ten ANH CHINH cua bai la "avatar<moc-gio>.jpg" — Tuoi Tre, Kenh14,
#   CafeF, Soha, VietnamBiz deu the. Chan chet chuoi "avatar" la vut dung tam
#   anh quan trong nhat, co bai vut xong khong con anh nao. Avatar nguoi dung
#   that thi be, da co IMG_MIN_PX loc.
IMG_JUNK_RE = re.compile(
    r"logo|icon|sprite|placeholder|blank|1x1|pixel|tracking|spacer|loading"
    r"|lazy\.gif|default\.jpg|noimage|no-image|watermark|qrcode"
    r"|banner|quang-?cao|/ads?/|[-_]ads?[-_]|advert|promo|sponsor"
    r"|/avatars?/", re.I)

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


# ------------------------------------------------------------------ tai trang
def _decode_body(raw, headers):
    """Giai nen theo Content-Encoding roi doan bang ma."""
    enc = (headers.get("Content-Encoding") or "").lower()
    if "gzip" in enc:
        try:
            raw = gzip.decompress(raw)
        except OSError:
            pass
    elif "deflate" in enc:
        try:
            raw = zlib.decompress(raw, -zlib.MAX_WBITS)
        except zlib.error:
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                pass

    cs = None
    m = re.search(r"charset=([\w-]+)", headers.get("Content-Type") or "", re.I)
    if m:
        cs = m.group(1)
    if not cs:
        head = raw[:4096].decode("ascii", "ignore")
        m = (re.search(r'<meta[^>]+charset=["\']?([\w-]+)', head, re.I)
             or re.search(r'charset=["\']?([\w-]+)', head, re.I))
        if m:
            cs = m.group(1)
    for c in (cs, "utf-8", "cp1258", "latin-1"):
        if not c:
            continue
        try:
            return raw.decode(c)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "ignore")


# Trang chan bot kieu "dat cookie roi tai lai": tra ve vai tram byte chi co mot
# doan script. laodong.vn lam the — khong nhan ra thi ca bao do khong doc duoc.
COOKIE_JS = re.compile(r"""document\.cookie\s*=\s*["']([^"'=;]+=[^"';]+)""")

# UA du phong khi bi 403. vov.vn chan dung UA cua Chrome (WAF doi dau van tay
# JS di kem) nhung lai cho curl qua — nen cu bi tu choi thi hoi lai bang UA tran.
UA_FALLBACK = "curl/8.4.0"


def _get(url, headers, limit):
    req = urllib.request.Request(url, headers=headers)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
        raw = r.read(limit + 1)
        if len(raw) > limit:
            raise RuntimeError("Trang qua lon.")
        return raw, r.headers, r.geturl()


def _open(url, referer=None, limit=HTML_MAX):
    """GET mot URL, tra ve (bytes, headers, url_that_su_sau_khi_redirect)."""
    ref = {"Referer": referer} if referer else {}
    head = {
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.7",
        # KHONG xin "br": giai nen brotli can goi ngoai, khong co trong chuan
        "Accept-Encoding": "gzip, deflate",
        **ref,
    }
    try:
        raw, hd, real = _get(url, head, limit)
    except urllib.error.HTTPError as e:
        if e.code not in (403, 429):
            raise
        head = {"User-Agent": UA_FALLBACK, "Accept": "*/*", **ref}
        raw, hd, real = _get(url, head, limit)

    # Trang qua ngan ma co lenh dat cookie -> dat roi xin lai dung mot lan.
    # Phai GIAI NEN truoc khi tim: `raw` con dang gzip, tim thang tren no thi
    # khong bao gio khop ma cung khong bao loi — im lang tra ve trang 177 byte.
    if len(raw) < 4096:
        m = COOKIE_JS.search(_decode_body(raw, hd))
        if m:
            raw, hd, real = _get(url, {**head, "Cookie": m.group(1)}, limit)
    return raw, hd, real


def fetch_html(url):
    raw, headers, real = _open(url)
    return _decode_body(raw, headers), real


def fetch_bytes(url, referer=None, limit=IMG_MAX):
    """Tai nguyen byte mot file (anh). Tra ve (data, content_type)."""
    raw, headers, _ = _open(url, referer=referer, limit=limit)
    return raw, (headers.get("Content-Type") or "").split(";")[0].strip()


# --------------------------------------------------------------- bo doc HTML
class Grab(HTMLParser):
    """Duyet mot lan, ghi lai:

    - meta[...]        : og:title, og:image, og:site_name, description...
    - blocks[]         : tung doan chu, kem duong to tien (de biet no nam trong
                         khoi nao)
    - images[]         : tung the <img>, cung kem duong to tien
    - ldjson[]         : cac khoi application/ld+json (nhieu bao cho san
                         articleBody + image o day, chuan hon moi phong doan)

    Khong dung tren mot cay DOM that vi HTMLParser khong tu dong dong the;
    bao Viet dan the <p> khong dong la chuyen thuong. Stack o day tu tha long:
    gap the dong thi lui den the mo trung ten gan nhat, khong thay thi bo qua.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.nodes = {}        # id -> {tag, cls, eid, parent}
        self.stack = []        # [(tag, id)]
        self.meta = {}
        self.blocks = []       # {"path": (...), "tag": str, "text": str}
        self.images = []       # {"path": (...), "url": str, "w": int, "h": int}
        # {"path": (...), "url": str, "poster": str, "kind": video|iframe}
        # `url` o day moi la CHO CHUA video (trang embed, hoac file that) —
        # phai qua resolve_video() moi ra duong dan tai duoc.
        self.videos = []
        self.ldjson = []
        self.title = ""
        self._n = 0
        self._raw = 0          # dang trong <script>/<style> (dem duoc, xem RAW_TAGS)
        self._nskip = 0        # so the SKIP_TAGS dang mo TREN STACK
        self._buf = None       # doan chu dang gom
        self._ld = False
        self._title = False

    # ---- tien ich
    @property
    def _skip(self):
        return self._raw + self._nskip

    def _path(self):
        return tuple(i for _, i in self.stack)

    def _unwind(self, i):
        """Bo the thu i tro di khoi stack, tru lai so the SKIP dang mo."""
        for t, _ in self.stack[i:]:
            if t in SKIP_TAGS:
                self._nskip -= 1
        del self.stack[i:]

    def _flush(self):
        if not self._buf:
            return
        txt = clean_text("".join(self._buf["parts"]))
        if txt:
            self.blocks.append({"path": self._buf["path"],
                                "tag": self._buf["tag"], "text": txt,
                                # ti le chu nam trong mot <a>, va href cua no
                                "link": self._buf["link"] / max(1, self._buf["raw"]),
                                "href": self._buf["href"]})
        self._buf = None

    def _href(self):
        """href cua the <a> gan nhat dang mo, tinh tu trong ra."""
        for tag, nid in reversed(self.stack):
            if tag == "a":
                return self.nodes.get(nid, {}).get("href", "")
        return None

    # ---- HTMLParser
    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}

        if tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, a["content"].strip())
            return
        if tag in RAW_TAGS:
            if tag == "script" and "ld+json" in (a.get("type") or "").lower():
                self._ld = True
            self._raw += 1
            return
        if tag == "title":
            self._title = True
            return
        if tag == "img":
            self._img(a)
            return
        if tag == "source":
            # <source> nam trong <video> thi la nguon video, bat ke co thuoc
            # tinh type hay khong — nhieu trang bo han type di.
            if self._invideo() or "video" in (a.get("type") or "") \
                    or "audio" in (a.get("type") or ""):
                if "audio" not in (a.get("type") or ""):
                    self._vid(a, "video")
                return
            # <picture><source srcset>: nhieu bao de anh that o day con <img>
            # ben trong chi la placeholder.
            self._img(a)
            return
        if tag in ("video", "iframe"):
            # iframe nam trong SKIP_TAGS (khong chua chu cua bai) nhung src cua
            # no thi van phai lay: bao Viet nhung video bang mot trang embed
            # rieng, ca cai player nam gon trong iframe do.
            self._vid(a, tag)
        if tag in VOID:
            return

        # <body> dong het the con treo, y nhu trinh duyet lam. Khong the thi mot
        # <head> quen dong (suckhoedoisong.vn) lam ca trang bi coi la <head>.
        if tag == "body":
            self._flush()
            self._unwind(0)

        self._n += 1
        nid = self._n
        self.nodes[nid] = {
            "tag": tag,
            "cls": (a.get("class") or "").lower(),
            "eid": (a.get("id") or "").lower(),
            "href": (a.get("href") or "") if tag == "a" else "",
            "parent": self.stack[-1][1] if self.stack else 0,
        }
        self.stack.append((tag, nid))
        if tag in SKIP_TAGS:
            self._nskip += 1

        if tag in TEXT_TAGS:
            self._flush()
            self._buf = {"path": self._path(), "tag": tag, "parts": [],
                         "link": 0, "raw": 0, "href": None}

    def handle_startendtag(self, tag, attrs):
        if tag in ("img", "source", "meta"):
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in RAW_TAGS:
            if tag == "script":
                self._ld = False
            self._raw = max(0, self._raw - 1)
            return
        if tag == "title":
            self._title = False
            return
        if tag in VOID:
            return

        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if self._buf and len(self._buf["path"]) > i:
                    self._flush()
                self._unwind(i)
                return
        # the dong lac loai — bo qua, dung lam hong stack

    def handle_data(self, data):
        if self._title:
            self.title += data
            return
        if self._ld:
            self.ldjson.append(data)
            return
        if self._skip:
            return
        if self._buf is not None:
            self._buf["parts"].append(data)
            n = len(data.strip())
            self._buf["raw"] += n
            h = self._href()
            if h is not None and n:
                self._buf["link"] += n
                if not self._buf["href"]:
                    self._buf["href"] = h

    # ---- anh
    def _img(self, a):
        if self._skip:
            return
        url = pick_img_src(a)
        if not url:
            return
        self.images.append({
            "path": self._path(),
            "url": url,
            "w": int_or(a.get("width")),
            "h": int_or(a.get("height")),
            "alt": clean_text(a.get("alt") or "")[:200],
        })

    def _invideo(self):
        return any(t == "video" for t, _ in self.stack)

    def _vid(self, a, kind):
        """Ghi lai mot cho co the chua video.

        KHONG kiem `self._skip` nhu _img(): chinh the <iframe> nam trong
        SKIP_TAGS, ma no lai la cho hay chua video nhat.
        """
        url = ""
        for k in ("src", "data-src", "data-lazy-src", "data-url"):
            if a.get(k):
                url = a[k].strip()
                break
        if not url:
            return
        self.videos.append({
            "path": self._path(),
            "url": url,
            "kind": kind,
            "poster": (a.get("poster") or a.get("data-poster") or "").strip(),
            "alt": clean_text(a.get("title") or a.get("aria-label") or "")[:200],
            # data-vnnembedtype="video" cua VietNamNet, va cac bien the tuong tu
            "hint": " ".join(v for k, v in a.items()
                             if k.startswith("data-") and "embed" in k)[:80],
        })


def int_or(v, d=0):
    try:
        return int(re.sub(r"[^\d]", "", str(v or "")) or d)
    except ValueError:
        return d


def clean_text(s):
    s = unescape(s or "")
    s = s.replace(" ", " ").replace("​", "")
    return re.sub(r"\s+", " ", s).strip()


def pick_img_src(a):
    """Lay dia chi anh THAT trong mot the <img>.

    Bao Viet gan nhu deu lazy-load: `src` la anh 1x1 hoac base64, anh that nam
    o data-src / data-original / srcset. Doc thieu mot khoa la ca bai chi ra
    may tam placeholder.
    """
    for k in ("data-src", "data-original", "data-lazy-src", "data-echo",
              "data-original-src", "data-img", "data-url", "src"):
        v = (a.get(k) or "").strip()
        if v and not v.startswith("data:"):
            return v
    for k in ("data-srcset", "srcset", "data-lazy-srcset"):
        v = best_srcset(a.get(k))
        if v:
            return v
    return ""


def best_srcset(s):
    """srcset -> ban rong nhat."""
    best, bw = "", -1
    for part in (s or "").split(","):
        bits = part.strip().split()
        if not bits or bits[0].startswith("data:"):
            continue
        w = int_or(bits[1]) if len(bits) > 1 else 1
        if w > bw:
            best, bw = bits[0], w
    return best


# ------------------------------------------------------- chon khoi than bai
# "layout-no-sidebar" chua chuoi "sidebar" nhung y nghia nguoc lai. Znews dat
# class do cho CA THE <body>, the la moi doan cua trang deu "rac".
NEG_RE = re.compile(r"\b(?:no|not|non|without|khong|ko)[-_][a-z0-9_-]+")


def junky(node):
    # <body>/<html> khong bao gio la rac: VnExpress goi CHINH cot bai la
    # "sidebar-1", Znews dat "layout-no-sidebar" len <body> — dinh mot trong
    # hai la ca trang bi vut.
    if node["tag"] in ("html", "body"):
        return False
    s = NEG_RE.sub(" ", node["cls"] + " " + node["eid"])
    return any(j in s for j in JUNK)


def offsite(href, page_url):
    """href nay tro sang mot trang KHAC trang dang doc?"""
    h = (href or "").strip()
    if not h or h.startswith(("#", "javascript:", "mailto:")):
        return False
    p = urlparse(urljoin(page_url, h))
    if Path(p.path).suffix.lower() in IMG_EXT:
        return False                        # link mo to anh — van la anh cua bai
    return p.path.rstrip("/") != urlparse(page_url).path.rstrip("/")


# Bao nhieu phan tram chu cua mot doan phai nam trong <a> thi coi ca doan la
# mot cai tit dan sang bai khac. De 0.9 chu khong 1.0 vi tit hay dinh them mot
# hai ky tu ngoai the <a> (dau cach, gach dau dong, so thu tu).
LINK_RATIO = 0.9


# The bai nhung giu it hon bay nhieu phan chu cua the <article> ngoai cung
# thi coi la mot cai the dan sang bai khac.
EMBED_RATIO = 0.2


def node_chars(g):
    """Tong so ky tu chu nam duoi tung the — dung de do "khoi nay to den dau"."""
    c = {}
    for b in g.blocks:
        n = len(b["text"])
        for i in b["path"]:
            c[i] = c.get(i, 0) + n
    return c


def embedded(g, path):
    """Khoi nay co nam trong mot the <article> LONG trong <article> khac khong?

    Bao hay nhung nguyen mot the bai khac vao giua/cuoi than bai:
        VOV        <article class=detail> ... <article class=inner-article>
        VietNamNet <article class=ck-cms-insert-news>
    Nhung LONG NHAU thoi thi chua du: 24h.com.vn boc CHINH than bai cua no
    trong hai lop <article> ('cate-24h-foot-arti-deta-content-main' >
    '...-deta-info'), lay luat lam nhau la mat sach bai. Cai phan biet la
    LUONG CHU: the bai nhung chi giu mot cai tit + vai dong sapo, con lop
    <article> long nhau cua 24h giu gan nhu toan bo chu cua trang.
    """
    arts = [i for i in path if i in g.nodes and g.nodes[i]["tag"] == "article"]
    if len(arts) < 2:
        return False
    ch = getattr(g, "chars", None)
    if not ch:
        return True
    outer, inner = ch.get(arts[0], 0), ch.get(arts[-1], 0)
    return outer > 0 and inner < outer * EMBED_RATIO


def teaser(g, path, page_url, block=None):
    """Khoi chu/anh nay co phai mot cai tit dan sang BAI KHAC khong?

    Day la dau hieu chung nhat cua o "tin lien quan". Loc theo class thi moi
    bao mot kieu, loc theo cai nay thi bao nao cung an. Hai the nam:

    1. <a> boc CA khoi  (<a><img><h3>tit</h3></a>) -> <a> la TO TIEN, xet `path`
    2. <a> nam TRONG the chu (<h3><a>tit</a></h3>) -> <a> la CON CHAU, phai xet
       ti le chu nam trong link (`block`). Rat nhieu bao dung the nay —
       nhandan, eva, soha, dantri deu the — nen thieu ve nay la ca danh sach
       tin lien quan doc thang vao video.

    Chu trong than bai van co link, nhung khi do chi mot phan nho cua doan nam
    trong <a>, ti le khong toi LINK_RATIO nen khong dinh.
    """
    for i in path:
        n = g.nodes.get(i)
        if n and n["tag"] == "a" and offsite(n["href"], page_url):
            return True
    if block and block.get("link", 0) >= LINK_RATIO \
            and offsite(block.get("href"), page_url):
        return True
    return False


# Doan chi co-anh cua CDN bao Viet: cung mot tam anh duoc phat ra o nhieu co
# crop khac nhau (tuoitre bay ra 4 ban zoom/1200_630, 1200_900... cua dung mot
# file). Bo doan do di roi so ten file moi biet la trung.
CDN_SIZE = re.compile(
    r"/(?:zoom|thumb|thumb_w|thumb_h|resize|crop|w|h)/[\w.]*\d+[\w.]*(?:_\d+)?/", re.I)


def full_size(u):
    """Doan URL cua ban GOC, tu mot URL ban da cat co. "" neu khong doi gi.

    Bao hay chi nhung ban thu nho vao trong bai; ban 600x315 doc len khung
    1080x1920 la be nhoe, con bo di theo IMG_MIN_PX thi bai mat sach anh —
    ca ba bai vov.vn do duoc deu roi vao canh do.

        vov.vn      /sites/default/files/styles/og_image/public/2026-08/a.jpg
                 -> /sites/default/files/2026-08/a.jpg          600x315 -> 1200x728
        baotintuc  cdnthumb.baotintuc.vn/ha_w/470/https@@$$media.baotintuc.vn/...
                 -> media.baotintuc.vn/...                      470x306 -> 1498x1052
    """
    v = re.sub(r"/styles/[^/]+/public/", "/", u)      # Drupal (vov.vn)
    v = CDN_SIZE.sub("/", v)
    m = re.search(r"https?@@\$\$(.+)$", v)            # CDN goi ca URL goc vao trong
    if m:
        v = "https://" + m.group(1)
    # Co con nam o THAM SO TRUY VAN: vietnambiz "?width=600&height=315",
    # laodong "?w=800". Giu lai cac tham so khac (vov.vn can "?v=<moc-gio>").
    v = re.sub(r"[?&](?:width|height|w|h|size|quality|q)=\d+", "", v)
    v = re.sub(r"\?&*", "?", v).rstrip("?&")
    return v if v != u else ""


def img_key(u):
    p = urlparse(u)
    path = CDN_SIZE.sub("/", p.path)
    base = Path(path).name.lower()
    # ten file dai va rieng biet thi du de nhan dang; ten ngan chung chung
    # (photo.jpg) thi phai lay ca duong dan, khong thi gop nham hai anh khac nhau
    return base if len(base) > 16 else (p.netloc + path).lower()


def pick_body(g, page_url=""):
    """Chon the bao ngoai chua than bai.

    Cham diem moi to tien theo tong so ky tu cua cac doan chu nam trong no,
    roi lay to tien SAU CUNG con giu duoc >=85% so diem cao nhat. Lay thang
    diem cao nhat thi bao gio cung ra <body>; di sau vao mot chut moi ra dung
    khoi than bai, ma van chua bi cat mat doan cuoi.
    """
    # Loai caption ngay tu day chu khong doi den luc ghep chu: bai nhieu anh
    # thi cum <figure> co the tu gom du diem de thanh "to tien sau nhat con
    # giu >=85%", the la ca than bai chi con may dong chu thich.
    # Tit cua o "tin lien quan" cung phai loai tu day: bao nao cung nhet vai
    # chuc cai xuong cuoi bai, du diem de keo "to tien sau nhat" ra khoi than
    # bai that.
    def keep(b, use_junk):
        if use_junk and any(junky(g.nodes[i])
                            for i in b["path"] if i in g.nodes):
            return False
        return (not caption_block(g, b["path"], b["text"])
                and not embedded(g, b["path"])
                and not (page_url and teaser(g, b["path"], page_url, b)))

    # Buong bo loc theo class TUNG BUOC, khong buong mot phat ve g.blocks.
    # VnExpress goi cot bai la "sidebar-1" nen ca bai bi coi la rac; truoc kia
    # roi thang ve g.blocks, tuc mat luon ca loc chu thich anh lan loc tin lien
    # quan — do la duong ma cai tit "lai suat huy dong Ngan hang A Chau..." cua
    # Znews di thang vao loi doc.
    good = [b for b in g.blocks if keep(b, True)]
    if not good:
        good = [b for b in g.blocks if keep(b, False)]
    if not good:
        good = g.blocks
    if not good:
        return None, []

    score = {}
    for b in good:
        # doan cang dai cang chac la van bai; <li> de la menu nen tinh nhe hon
        w = len(b["text"]) * (0.3 if b["tag"] == "li" else 1.0)
        for i in b["path"]:
            score[i] = score.get(i, 0) + w
    if not score:
        return None, good

    top = max(score.values())
    best, depth = None, -1
    for nid, sc in score.items():
        if sc < top * 0.85:
            continue
        d = 0
        n = nid
        while n in g.nodes:
            d += 1
            n = g.nodes[n]["parent"]
        if d > depth:
            best, depth = nid, d
    return best, good


# Dong moi gan cuoi bai, khong phai noi dung: loi moi theo doi, ten tac gia,
# nut chia se. Chi cat o CUOI va chi khi dong do ngan — giua bai co the co cau
# van dai bat dau bang chinh nhung chu nay.
TAIL_JUNK = re.compile(
    r"^(chon|theo doi|theo dõi|xem them|xem thêm|nguon|nguồn|tag|tags|chia se"
    r"|chia sẻ|binh luan|bình luận|anh|ảnh|video|clip|doc them|đọc thêm"
    r"|ban co the quan tam|bạn có thể quan tâm|tu khoa|từ khóa"
    r"|thiet ke|thiết kế|do hoa|đồ họa|thuc hien|thực hiện|bien tap|biên tập"
    r"|noi dung|nội dung|anh bia|ảnh bìa)\b", re.I)


# --------------------------------------------------- rac trong tung dong chu
# Dia chi web / email: doc len thanh "hat te te pe hai cham gach cheo gach
# cheo..." giua cau chuyen. Chi bat URL day du, KHONG bat ten mien tran trong
# van ("doc gia cua Kenh14.vn") — cat cai do la vo cau.
URL_RE = re.compile(r"(?:https?://|www\.)\S+|[\w.+-]+@[\w-]+\.[\w.]{2,}", re.I)

# Doan ngan ma tru URL ra thi khong con gi la mot loi moi bam link, khong phai
# van bai. Doan DAI co URL thi giu lai (bo URL di) — kieu "Tra cuu tren cong
# thong tin BHXH: <link>, hoac goi tong dai 1900..." la huong dan that.
URL_LINE_MAX = 160

# Dau cua o "tin lien quan" / loi moi dang ky. Chung ngan, dung mot minh mot
# doan, va khong bao gio la van bai — vut CA DONG (chu khong cat tu do tro di:
# eva.vn nhet o "Tin lien quan" vao GIUA bai, cat den cuoi la mat nua bai).
DROP_LINE = re.compile(
    r"^\s*(tin liên quan|tin cùng chuyên mục|cùng chuyên mục|bài liên quan"
    r"|có thể bạn quan tâm|bạn có thể quan tâm|tin hay đừng bỏ lỡ|đừng bỏ lỡ"
    r"|đọc tiếp|đọc thêm|xem thêm|tin đọc nhiều|tin mới nhất|mới nhất trên"
    r"|tin nổi bật|tags?\s*:?\s*$|từ khóa\s*:?\s*$|xem video\s*:|xem clip\s*:"
    r"|video đang hot|đăng ký (ngay|vào|nhận|để)|theo dõi (chúng tôi|fanpage)"
    r"|infographics?\s*$|megastory\s*$|ảnh 360|xem nhiều\s*$"
    # o "Tuoi Tre Sao" — vi tien trong tai khoan doc gia, nam ngay giua bai
    r"|thông tin tài khoản|tài khoản được sử dụng|bạn đang có\b|tặng sao"
    r"|tuổi trẻ sao|số sao|nạp thêm sao|tổng số tiền thanh toán"
    r"|thông tin doanh nghiệp|đọc được sách hay)", re.I)

# Dong chi gom hashtag
HASH_LINE = re.compile(r"^\s*(#[\wÀ-ỹ_]+[\s,]*){1,}$")

# Dong chi co ngay gio ("08/08/2026 21:11 GMT+7", "Thu Bay, 9/8/2026, 07:00").
# Metadata cua bai, khong phai van bai. Phai vut TRUOC khi got dau toa soan:
# o VTV no la doan dau, day cai "VTV.vn - ..." that xuong doan thu hai.
DATE_LINE = re.compile(
    r"^\s*(?:(?:chủ nhật|thứ\s*\w+)\s*,?\s*)?"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"(?:[\s,]*\d{1,2}[:h]\d{2})?(?:\s*(?:gmt|utc)[+\-]?\d*)?\s*$", re.I)

# Dau bai bao gio cung dong dau ten toa soan: "(Chinhphu.vn) - ", "VTV.vn - ",
# "TPO - ", "(Dan tri) - ". Doc len nghe nhu doc dia chi web. Chi got o DOAN
# DAU, va chi khi cai dau la ten mien co dau cham hoac mot ma toa soan da biet
# — khong got bua, khong thi "PSG - Aston Villa" cung bi cat mat.
STAMP = re.compile(
    r"^\s*(?:\([^)]{2,24}\)"
    r"|[A-ZĐ][A-Za-z0-9]{1,9}\.[A-Za-z]{2,3}"
    r"|TPO|TTO|VOV|VTC|NLĐO|PLO|SKĐS|TTXVN|VNA|BNEWS|VNE|ANTD|CAND)"
    r"\s*[-–—:]\s+", re.I)


def strip_junk(lines):
    """Vut dong rac, got dau toa soan, xoa URL — tra ve danh sach da sach."""
    out = []
    for i, t in enumerate(lines):
        t = t.strip()
        if not t or DROP_LINE.match(t) or HASH_LINE.match(t) \
                or DATE_LINE.match(t):
            continue
        if not out:                       # chi doan dau moi co dau toa soan
            t = STAMP.sub("", t, count=1)
        if URL_RE.search(t):
            if len(t) <= URL_LINE_MAX:
                continue                  # ca dong chi de moi bam link
            t = re.sub(r"\s{2,}", " ", URL_RE.sub("", t)).strip(" ,;:-–—")
        if t:
            out.append(t)
    return out


# Chu ky tac gia o cuoi bai: "PV", "TTO", "HOAI THU", "theo TTXVN",
# "Thanh Quy (theo Telegraph)". Doc len video thanh mot cai ten lac long.
# Chi an o CUOI bai va chi voi dong ngan. Doi MOI chu deu viet hoa nen tieu
# muc that ("Gan dao tao voi yeu cau thuc te") khong dinh — chu thu hai thuong.
BYLINE = re.compile(
    r"(?:theo\s+[\w\s./&-]{2,30}"
    r"|(?:[A-ZĐÀ-Ỹ][\wÀ-ỹ.]*\s+){0,3}[A-ZĐÀ-Ỹ][\wÀ-ỹ.]*"
    r"(?:\s*\((?:theo\s+)?[^)]{2,40}\))?)")


# Boilerplate cuoi bai cua tung bao — gap dong nao khop thi cat tu do tro di.
# Khong co cach chung nao nhan ra chung: chung nam ngay trong khoi than bai,
# dai bang mot doan van that. Them bao moi thi them mot dong vao day.
CUT_FROM = re.compile(
    r"(chon vnexpress lam nguon|chọn vnexpress làm nguồn"
    r"|dang ky nhan ban tin|đăng ký nhận bản tin"
    r"|moi ban doc gui bai|mời bạn đọc gửi bài"
    r"|theo doi fanpage|theo dõi fanpage"
    r"|ban doc duoc mot cuon sach hay|bạn đọc được một cuốn sách hay"
    r"|tai app|tải app"
    r"|huong dan tat chan quang cao|hướng dẫn tắt chặn quảng cáo"
    r"|thuc hien theo cac buoc sau|thực hiện theo các bước sau"
    r"|tat tien ich chan quang cao|tắt tiện ích chặn quảng cáo)", re.I)


# Sapo (chapeau) nam NGOAI khoi than bai — no la mot the <div> anh em, khong
# phai con cua khoi chua cac doan van. Truoc kia no van lot vao vi cac o "tin
# lien quan" keo `root` len cao; loc sach roi thi `root` di dung vao than bai
# va sapo rot ra ngoai. Ma sapo la noi dung that, thuong la cau tom tat hay
# nhat de mo dau loi doc.
SAPO_CLASS = ("sapo", "summary", "description", "chapeau", "lead", "abstract",
              "detail-desc", "article-desc", "news-desc", "cms-desc")


SAPO_MAX = 600        # sapo dai hon the nay thi khong con la sapo
SAPO_BLOCKS = 2       # the chua nhieu doan hon the nay la mot khoi, khong phai sapo


def sapo_blocks(g, blocks, root, page_url):
    """Cac doan sapo nam NGOAI khoi than bai.

    Ba dieu kien, thieu cai nao cung dinh nham (da do tren bai that):

    - ngoai `root`: trong root thi da co roi, them lan nua la lap
    - the chua no giu <=2 doan: VietnamPlus co div.story__summary la ban RUT
      GON cua ca bai (31 doan, 5.7k ky tu) — khop chu "summary" nhung khong
      phai sapo
    - doan ngan: VnEconomy dat class 'text-description' cho DOAN VAN THUONG,
      ca bay doan than bai deu khop chu "description"
    """
    cnt, owner = {}, {}
    for b in blocks:
        for i in b["path"]:
            n = g.nodes.get(i)
            if n and any(c in n["cls"] + " " + n["eid"] for c in SAPO_CLASS):
                cnt[i] = cnt.get(i, 0) + 1
                owner[id(b)] = i
                break
    out = []
    for b in blocks:
        i = owner.get(id(b))
        if i is None or cnt[i] > SAPO_BLOCKS:
            continue
        if root is not None and root in b["path"]:
            continue
        if len(b["text"]) > SAPO_MAX:
            continue
        if caption_block(g, b["path"], b["text"]) \
                or (page_url and teaser(g, b["path"], page_url, b)):
            continue
        out.append(b["text"])
    return out[:SAPO_BLOCKS]


def body_text(g, root, blocks, page_url="", title=""):
    out, withcap, seen = [], [], set()
    for b in blocks:
        if root is not None and root not in b["path"]:
            continue
        if embedded(g, b["path"]) \
                or (page_url and teaser(g, b["path"], page_url, b)):
            continue                      # o "tin lien quan" / the bai nhung
        t = b["text"]
        if len(t) < 2 or t in seen:
            continue
        # menu/nut bam thuong la mot cum ngan khong dau cham
        if b["tag"] == "li" and len(t) < 80:
            continue
        seen.add(t)
        withcap.append(t)
        if not caption_block(g, b["path"], t):
            out.append(t)                 # chu thich anh khong phai van bai

    # Bai phong su anh: ca bai chi la anh + chu thich, loc sach thi con rong.
    # Tra ve rong thi nguoi dung khong biet bai co gi; giu lai con hon.
    if not out:
        out = withcap

    # Sapo dat len dau, va chi khi chua co trong bai (nhieu bao lap lai sapo
    # nguyen van thanh doan mo dau cua than bai).
    for s in reversed(sapo_blocks(g, blocks, root, page_url)):
        if s and not any(s in t or t in s for t in out[:3]):
            out.insert(0, s)

    out = strip_junk(out)
    while out and title and out[0].strip() == title.strip():
        out.pop(0)                        # tieu de lap lai ngay dau than bai
    for i, t in enumerate(out):
        if CUT_FROM.search(t):
            out = out[:i]
            break
    while out and ((len(out[-1]) < 90 and TAIL_JUNK.match(out[-1]))
                   or (len(out[-1]) < 60 and BYLINE.fullmatch(out[-1].strip()))):
        out.pop()
    return "\n\n".join(out)


# ------------------------------------------------------------------- ld+json
def walk_ld(obj, hit):
    if isinstance(obj, dict):
        ty = obj.get("@type")
        tys = ty if isinstance(ty, list) else [ty]
        if any(str(t).lower() in ("newsarticle", "article", "blogposting",
                                  "reportagenewsarticle", "webpage")
               for t in tys if t):
            hit.append(obj)
        for v in obj.values():
            walk_ld(v, hit)
    elif isinstance(obj, list):
        for v in obj:
            walk_ld(v, hit)


def ld_info(g):
    """Rut articleBody / headline / image tu cac khoi ld+json."""
    hits = []
    for chunk in g.ldjson:
        try:
            walk_ld(json.loads(chunk), hits)
        except (ValueError, RecursionError):
            continue
    out = {"title": "", "text": "", "images": [], "site": "", "date": ""}
    for h in hits:
        if not out["title"] and h.get("headline"):
            out["title"] = clean_text(str(h["headline"]))
        if h.get("articleBody"):
            t = clean_text(str(h["articleBody"]))
            if len(t) > len(out["text"]):
                out["text"] = t
        if not out["date"]:
            out["date"] = str(h.get("datePublished") or "")[:10]
        pub = h.get("publisher")
        if not out["site"] and isinstance(pub, dict) and pub.get("name"):
            out["site"] = clean_text(str(pub["name"]))
        im = h.get("image")
        for x in (im if isinstance(im, list) else [im]):
            if isinstance(x, dict):
                x = x.get("url")
            if isinstance(x, str) and x.strip():
                out["images"].append(x.strip())
    return out


# ------------------------------------------------------------------ lay bai
# Ten bao dung chinh ta, tra theo ten mien. Bang nay THANG og:site_name vi
# the meta do khong dang tin: nld.com.vn khai "TUOI TRE ONLINE" (dung chung CMS
# voi Tuoi Tre ma quen sua), soha.vn khai thang "https://soha.vn".
BRAND = {
    "vnexpress.net": "VnExpress", "tuoitre.vn": "Tuổi Trẻ",
    "thanhnien.vn": "Thanh Niên", "dantri.com.vn": "Dân Trí",
    "vietnamnet.vn": "VietNamNet", "laodong.vn": "Lao Động",
    "tienphong.vn": "Tiền Phong", "znews.vn": "Znews",
    "zingnews.vn": "Znews", "kenh14.vn": "Kenh14",
    "nld.com.vn": "Người Lao Động", "plo.vn": "Pháp Luật TP.HCM",
    "vtcnews.vn": "VTC News", "cafef.vn": "CafeF", "soha.vn": "Soha",
    "vov.vn": "VOV", "vtv.vn": "VTV", "baochinhphu.vn": "Báo Chính phủ",
    "suckhoedoisong.vn": "Sức khỏe & Đời sống", "vietnamplus.vn": "VietnamPlus",
    "nhandan.vn": "Nhân Dân", "cand.com.vn": "Công an Nhân dân", "cand.vn": "Công an Nhân dân",
    "vietnambiz.vn": "VietnamBiz", "vneconomy.vn": "VnEconomy",
    "genk.vn": "GenK", "eva.vn": "Eva", "24h.com.vn": "24h",
    "baotintuc.vn": "Tin Tức", "tuoitrethudo.vn": "Tuổi Trẻ Thủ Đô",
    "giadinh.suckhoedoisong.vn": "Gia đình & Xã hội",
}


def site_name(g, url, ld):
    host = re.sub(r"^(www|m|amp)\.", "", urlparse(url).netloc.lower())
    if host in BRAND:
        return BRAND[host]
    for k in ("og:site_name", "application-name", "twitter:site"):
        v = clean_text(g.meta.get(k, "")).lstrip("@")
        if not v:
            continue
        # soha.vn nhet ca dia chi vao day
        if v.startswith(("http://", "https://")):
            v = re.sub(r"^(www|m|amp)\.", "", urlparse(v).netloc)
        # vai bao khai thang ten mien ("vnexpress.net") — vach "Theo:" ma in ra
        # ca duoi .net thi xau, cat lay phan ten
        if re.fullmatch(r"[\w.-]+\.\w{2,4}", v):
            v = re.sub(r"^(www|m|amp)\.", "", v).split(".")[0].capitalize()
        if v:
            return v
    if ld.get("site"):
        return ld["site"]
    host = urlparse(url).netloc.lower()
    host = re.sub(r"^(www|m|amp)\.", "", host)
    return host.split(".")[0].capitalize() or host


def fetch_article(url, html=None):
    """Doc mot bai bao. Tra ve dict:

        {url, title, site, desc, date, text, images: [{url, alt, w, h}]}

    `html` co san thi khong tai lai — de test offline.
    """
    url = (url or "").strip()
    if not url.startswith(("http://", "https://")):
        raise RuntimeError("Link khong hop le (phai bat dau bang http).")
    if html is None:
        html, url = fetch_html(url)

    g = Grab()
    try:
        g.feed(html)
    except Exception:
        pass          # HTML rac giua chung: dung lai, dung phan da doc duoc
    g._flush()
    g.chars = node_chars(g)       # embedded() can so chu de phan biet the nhung

    ld = ld_info(g)
    root, blocks = pick_body(g, url)

    title = (clean_text(g.meta.get("og:title", ""))
             or ld["title"]
             or clean_text(g.meta.get("twitter:title", ""))
             or clean_text(g.title))
    # "Tieu de bai - Ten bao" -> bo duoi ten bao
    site = site_name(g, url, ld)
    if site and title.lower().endswith(site.lower()):
        title = re.sub(r"\s*[-–|]\s*$", "", title[: -len(site)]).strip() or title

    desc = (clean_text(g.meta.get("og:description", ""))
            or clean_text(g.meta.get("description", "")))

    text = body_text(g, root, blocks, url, title)
    if len(ld["text"]) > len(text) * 1.2:
        # ld+json day du hon thi tin no — nhung no la mot chuoi tho, khong di
        # qua duoc bo loc theo cau truc o tren, nen phai loc lai theo cau chu
        text = "\n\n".join(strip_junk(
            ln for ln in re.split(r"\n{2,}", ld["text"])
            if not (len(ln.strip()) <= CAP_MAX
                    and (CAP_HEAD.match(ln.strip()) or CAP_TAIL.search(ln.strip())))))

    # Anh: og:image + ld+json truoc (gan nhu luon la anh chinh), roi den anh
    # nam trong khoi than bai. Anh ngoai khoi do thuong la tin lien quan.
    seen, imgs = {}, []

    def push(u, alt="", w=0, h=0):
        if not u:
            return
        u = urljoin(url, u.strip())
        if not u.startswith(("http://", "https://")):
            return
        key = img_key(u)
        if key in seen:
            # Cung mot tam anh vao hai lan: <source srcset> truoc, <img> sau.
            # Ban <source> khong bao gio co `alt`, ma chu thich lai la thu duy
            # nhat noi cho nguoi dung tam anh nay chup gi (no la `title=` cua o
            # anh trong popup). Giu URL da nhan, chi dien not cho trong.
            if alt and not seen[key]["alt"]:
                seen[key]["alt"] = alt
            return
        if IMG_JUNK_RE.search(u):
            return
        if (w and w < 200) or (h and h < 200):
            return
        rec = {"url": u, "alt": alt, "w": w, "h": h}
        seen[key] = rec
        imgs.append(rec)

    for k in ("og:image", "og:image:url", "twitter:image", "twitter:image:src"):
        push(g.meta.get(k, ""))
    for u in ld["images"]:
        push(u)
    for im in g.images:
        path = im["path"]
        if root is not None:
            if root not in path:
                continue
            # Chi soi doan duong NAM TRONG than bai. Nhung the bao ngoai `root`
            # la khung trang, ma ten class cua khung trang thi khong noi duoc
            # gi ve tam anh: VnExpress goi CHINH cot bai la "sidebar-1", nen
            # soi ca len tren la MOI anh trong bai deu bi vut — bai chi con
            # dung tam og:image. Day la cung cai bay `pick_body()` da vap va
            # da vá bang cach buong bo loc theo class tung buoc.
            path = path[path.index(root):]
        if any(junky(g.nodes[i]) for i in path if i in g.nodes):
            continue
        if teaser(g, im["path"], url) or embedded(g, im["path"]):
            continue
        push(im["url"], im["alt"], im["w"], im["h"])

    return {"url": url, "title": title, "site": site, "desc": desc,
            "date": ld.get("date", "") or clean_text(
                g.meta.get("article:published_time", ""))[:10],
            "text": text, "images": imgs,
            "videos": video_targets(g, root, url)}


# --------------------------------------------------------------- tai ve anh
def img_size(b):
    """Doc kich thuoc anh tu vai byte dau. Tra ve (w, h) hoac (0, 0).

    Tu doc lay vi interpreter chay webui khong co Pillow — ma khong biet kich
    thuoc thi khong loc noi icon/logo lot qua bo loc ten file.
    """
    if b[:8] == b"\x89PNG\r\n\x1a\n" and b[12:16] == b"IHDR":
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return (int.from_bytes(b[6:8], "little"),
                int.from_bytes(b[8:10], "little"))
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        c = b[12:16]
        if c == b"VP8 ":
            return (int.from_bytes(b[26:28], "little") & 0x3FFF,
                    int.from_bytes(b[28:30], "little") & 0x3FFF)
        if c == b"VP8L":
            n = int.from_bytes(b[21:25], "little")
            return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
        if c == b"VP8X":
            return (int.from_bytes(b[24:27], "little") + 1,
                    int.from_bytes(b[27:30], "little") + 1)
        return 0, 0
    # AVIF/HEIF — hop ISOBMFF. Tien Phong, VietnamPlus, Nhan Dan, 24h deu tra
    # AVIF cho anh trong bai, va tra BAT KE header Accept xin gi. Khong doc
    # duoc kich thuoc thi bo loc anh nho (IMG_MIN_PX) mat tac dung: logo va
    # anh minh hoa be ti van chui vao thanh mot canh.
    if b[4:8] == b"ftyp" and b[8:12] in (b"avif", b"avis", b"heic", b"heix",
                                         b"mif1", b"msf1"):
        i = b.find(b"ispe", 0, 65536)
        if i > 0 and len(b) >= i + 16:
            return (int.from_bytes(b[i + 8:i + 12], "big"),
                    int.from_bytes(b[i + 12:i + 16], "big"))
        return 0, 0

    if b[:2] == b"\xff\xd8":
        i, n = 2, len(b)
        while i + 9 < n:
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            seg = int.from_bytes(b[i + 2:i + 4], "big")
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                return (int.from_bytes(b[i + 7:i + 9], "big"),
                        int.from_bytes(b[i + 5:i + 7], "big"))
            if seg <= 0:
                break
            i += 2 + seg
    return 0, 0


def is_heif(data):
    """AVIF / HEIC — hop ISOBMFF, khong phai anh "phang" nhu JPEG/PNG."""
    return data[4:8] == b"ftyp" and data[8:12] in (
        b"avif", b"avis", b"heic", b"heix", b"mif1", b"msf1")


def to_jpeg(data):
    """Doi AVIF/HEIF sang JPEG bang ffmpeg. None neu khong doi duoc.

    PHAI doi, khong duoc luu thang file .avif: engine dung `-loop 1 -t <dur>`
    de keo mot tam anh thanh mot canh, ma `-loop` la tuy chon cua demuxer
    image2 — AVIF di vao demuxer mov nen ffmpeg bao "Option loop not found"
    va ca lan render hong. Doi o day thi khong cho nao phia sau phai biet
    AVIF la gi.

    Phai qua FILE TAM chu khong pipe duoc: demuxer mov can seek, dua qua
    pipe:0 thi ffmpeg bao "partial file".
    """
    tmp = Path(tempfile.mkdtemp(prefix="avif_"))
    try:
        src = tmp / "in.avif"
        src.write_bytes(data)
        dst = tmp / "out.jpg"
        p = subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(src),
             "-frames:v", "1", "-q:v", "2", str(dst)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if p.returncode == 0 and dst.is_file():
            out = dst.read_bytes()
            return out if out[:2] == b"\xff\xd8" else None
        return None
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------- video
VID_MAX = 300 << 20       # 300 MB moi video — clip tin tuc khong bao gio toi
EMBED_MAX = 2 << 20       # trang embed chi la mot cai player, vai chuc KB

# Bo qua iframe cua quang cao / do dac / mang xa hoi: chung khong phai video
# cua bai, ma co cai (gtm, doubleclick) xuat hien o MOI trang.
IFRAME_JUNK = re.compile(
    r"googletagmanager|doubleclick|google\.com/(ads|recaptcha)|facebook\.com/plugins"
    r"|connect\.facebook|platform\.twitter|zalo\.me|disqus|/ads?/|adsystem"
    r"|analytics|gtm\.js|survey|poll", re.I)

# File media lay thang duoc, khong phai mo trang embed
MEDIA_RE = re.compile(r"\.(mp4|m3u8|webm|mov)(\?|$)", re.I)

# Moi link media nam trong HTML cua trang embed. Uu tien mp4: tai mot phat,
# khong phai ghep segment nhu HLS.
IN_PAGE_RE = re.compile(
    r"""https?://[^\s"'\\<>]+?\.(?:mp4|m3u8)(?:\?[^\s"'\\<>]*)?""", re.I)


def video_targets(g, root, url):
    """Nhung cho co video trong bai, da bo rac va bo trung.

    Chi lay cai nam TRONG khoi than bai (`root`) — iframe ngoai khoi do gan
    nhu luon la video cua tin lien quan hoac quang cao. Nhung iframe la
    SKIP_TAGS nen no khong nam trong `blocks`; `path` van co, van so sanh
    duoc voi root.
    """
    out, seen = [], set()
    for v in g.videos:
        u = urljoin(url, v["url"])
        if not u.startswith(("http://", "https://")):
            continue
        if IFRAME_JUNK.search(u):
            continue
        if root is not None and v["kind"] == "iframe" and root not in v["path"]:
            continue
        if u in seen:
            continue
        seen.add(u)
        out.append({"url": u, "kind": v["kind"],
                    "poster": urljoin(url, v["poster"]) if v["poster"] else "",
                    "alt": v.get("alt", ""),
                    "hint": v.get("hint", "")})
    return out


def resolve_video(target, referer=None):
    """Doi mot "cho co video" thanh dia chi tai duoc.

    Ba duong, thu theo thu tu:

      1. chinh no da la file media (.mp4/.m3u8) -> dung luon
      2. la trang embed -> tai HTML cua trang do roi moi link media trong day.
         Day la duong cua bao Viet: VietNamNet nhung
         `embed.vietnamnet.vn/v/<id>.html`, ma yt-dlp KHONG nhan URL do
         (`Unsupported URL`) trong khi HTML cua no co san link mp4 truc tiep.
      3. thua -> tra ve None, de nguoi goi chuyen sang yt-dlp neu co

    Tra ve (dia_chi, referer_can_dung) hoac (None, None).
    """
    u = target["url"] if isinstance(target, dict) else str(target)
    if MEDIA_RE.search(u):
        return u, referer
    try:
        raw, _, real = _open(u, referer=referer, limit=EMBED_MAX)
    except (urllib.error.URLError, OSError, RuntimeError, ValueError):
        return None, None
    html = raw.decode("utf-8", "ignore")
    hits = [unescape(m.group(0)) for m in IN_PAGE_RE.finditer(html)]
    if not hits:
        return None, None
    # mp4 truoc: mot request la xong. m3u8 phai ghep segment bang ffmpeg.
    mp4 = [h for h in hits if ".mp4" in h.lower()]
    # Trang embed la referer dung cho CDN, khong phai trang bai
    return (mp4[0] if mp4 else hits[0]), real


def stream_to(url, dest, referer=None, limit=VID_MAX, on_prog=None, stop=None):
    """Tai mot file LON ve dia theo tung khuc. Tra ve so byte, hoac None.

    KHONG duoc doc het vao bo nho roi ghi mot lan nhu _open(): video tin tuc
    that co the toi vai tram MB — do duoc mot clip VietNamNet 288 MB — nen
    ngoai chuyen server phinh ra dung bay nhieu RAM, no con dung im vai phut
    khong co mot con so tien do nao va khong bam Huy duoc.
    """
    ref = {"Referer": referer} if referer else {}
    for ua in (UA, UA_FALLBACK):
        req = urllib.request.Request(
            url, headers={"User-Agent": ua, "Accept": "*/*", **ref})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT,
                                        context=ssl.create_default_context()) as r:
                total = int(r.headers.get("Content-Length") or 0)
                got = 0
                with open(dest, "wb") as f:
                    while True:
                        if stop and stop():
                            raise RuntimeError("da huy")
                        buf = r.read(1 << 20)
                        if not buf:
                            break
                        got += len(buf)
                        if got > limit:
                            raise RuntimeError("file qua lon")
                        f.write(buf)
                        if on_prog and total:
                            on_prog(got / total)
                return got
        except urllib.error.HTTPError as e:
            Path(dest).unlink(missing_ok=True)
            if e.code not in (403, 429) or ua is UA_FALLBACK:
                raise
        except Exception:
            Path(dest).unlink(missing_ok=True)
            raise
    return None


def grab_video(src, dest, referer=None, on_log=None, on_proc=None,
               on_prog=None, stop=None):
    """Tai mot video ve `dest`. True neu duoc.

    HLS (.m3u8) khong tai thang duoc — phai de ffmpeg ghep segment lai. `-c
    copy` de khong ma hoa lai: nhanh hon nhieu va khong mat chat luong.

    `on_proc` nhan tien trinh ffmpeg vua tao. Bat buoc phai co: ghep mot
    playlist dai co the mat vai phut, ma /api/cancel chi biet giet nhung gi
    nam o job["proc"] — khong dua ra thi bam Huy xong van phai ngoi cho.
    """
    say = on_log or (lambda *_: None)
    if ".m3u8" in src.lower():
        cmd = ["ffmpeg", "-v", "error", "-y"]
        if referer:
            cmd += ["-headers", f"Referer: {referer}\r\n"]
        cmd += ["-i", src, "-c", "copy", "-bsf:a", "aac_adtstoasc", str(dest)]
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
            if on_proc:
                on_proc(p)
            _, err = p.communicate(timeout=900)
            code = p.returncode
        except (OSError, subprocess.SubprocessError) as e:
            say(f"  ffmpeg hong: {e}")
            return False
        finally:
            if on_proc:
                on_proc(None)
        if code != 0 or not Path(dest).is_file():
            say(f"  ffmpeg hong: {(err or b'').decode('utf-8', 'ignore')[:150]}")
            return False
        return True
    try:
        got = stream_to(src, dest, referer=referer, on_prog=on_prog, stop=stop)
    except (urllib.error.URLError, OSError, RuntimeError, ValueError) as e:
        Path(dest).unlink(missing_ok=True)
        say(f"  tai hong: {e}")
        return False
    if not got or got < 10000:
        Path(dest).unlink(missing_ok=True)
        say("  file qua nho, bo qua")
        return False
    return True


def download_videos(targets, folder, referer=None, prefix="bai",
                    on_log=None, start=0, on_proc=None):
    """Tai video ve `folder`, dat ten <prefix>-NN-<alt>.mp4.

    Dung chung bo dem voi download_images() (qua `start`) de mot bai ra day
    file danh so lien tuc, khong co hai file cung ten.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    say = on_log or (lambda *_: None)
    out, n = [], start
    for t in targets:
        u = t["url"] if isinstance(t, dict) else str(t)
        alt = clean_text((t.get("alt") or t.get("hint") or "")
                         if isinstance(t, dict) else "")[:200]
        src, ref = resolve_video(t if isinstance(t, dict) else {"url": u}, referer)
        if not src:
            say(f"  bo qua {u[:70]} — khong tim thay file video trong do")
            continue
        n += 1
        label = slugify(alt, 48)
        stem = f"{prefix}-{n:02d}" + (f"-{label}" if alt else "")
        dest = free_path(folder, stem, ".mp4")
        if not grab_video(src, dest, referer=ref or referer, on_log=say,
                          on_proc=on_proc):
            dest.unlink(missing_ok=True)
            n -= 1
            continue
        sz = dest.stat().st_size
        out.append({"path": str(dest), "name": dest.name, "url": u,
                    "kind": "video", "alt": alt, "w": 0, "h": 0})
        say(f"  {dest.name}  {sz // 1024}KB  (video)")
    return out


def gif_frames(path):
    """So khung hinh cua mot GIF. Doc khong ra thi coi nhu anh tinh."""
    try:
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-count_frames", "-show_entries", "stream=nb_read_frames",
             "-of", "default=nw=1:nk=1", str(path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        return int((p.stdout or b"").decode().strip() or 1) or 1
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1


def from_gif(data):
    """GIF -> mp4 (neu dong) hoac jpg (neu tinh). Tra ve (bytes, duoi, so khung).

    Bao Viet nhung clip ngan trong bai duoi dang GIF DONG — VietNamNet dung
    cach nay cho canh camera an ninh, va nguoi dung nhin thay no chay trong
    popup nen dinh ninh do la video.

    PHAI doi, khong duoc luu thang file .gif, vi hai le:

      - `.gif` khong nam trong IMG_EXT lan VID_EXT cua make_tiktok.py nen
        collect() bo qua han: file ve toi folder ma khong thanh canh nao, nhin
        nhu la "khong tai duoc"
      - ma them `.gif` vao IMG_EXT cung hong: engine keo mot tam anh thanh
        canh bang `-loop 1 -t`, `-loop` la tuy chon cua demuxer image2, GIF di
        vao demuxer gif nen ffmpeg bao "Option loop not found" — dung cai bay
        da gap voi AVIF (xem to_jpeg()).

    Doi ra mp4 thi no thanh mot canh VIDEO that, giu nguyen chuyen dong.
    scale=trunc(iw/2)*2 la bat buoc: yuv420p doi be ngang va chieu cao chan,
    ma GIF cua bao thi 405x270 hay 481x251 deu co.
    """
    tmp = Path(tempfile.mkdtemp(prefix="gif_"))
    try:
        src = tmp / "in.gif"
        src.write_bytes(data)
        n = gif_frames(src)
        if n <= 1:
            dst, ext = tmp / "out.jpg", ".jpg"
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src),
                   "-frames:v", "1", "-q:v", "2", str(dst)]
        else:
            dst, ext = tmp / "out.mp4", ".mp4"
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src),
                   "-vf", "fps=25,scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos",
                   "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(dst)]
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=180)
        if p.returncode != 0 or not dst.is_file() or dst.stat().st_size < 1000:
            return None, None, n
        out = dst.read_bytes()
        if ext == ".jpg" and out[:2] != b"\xff\xd8":
            return None, None, n
        return out, ext, n
    except (OSError, subprocess.SubprocessError):
        return None, None, 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ext_of(data, url, ctype=""):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:2] == b"\xff\xd8":
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[4:8] == b"ftyp" and data[8:12] in (b"avif", b"avis"):
        return ".avif"
    e = Path(urlparse(url).path).suffix.lower()
    if e in IMG_EXT:
        return e
    if "png" in ctype:
        return ".png"
    if "webp" in ctype:
        return ".webp"
    if "avif" in ctype:
        return ".avif"
    return ".jpg"


def slugify(s, n=40):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("đ", "d").replace("Đ", "D")
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return (s or "bai")[:n].strip("-") or "bai"


def free_path(folder, stem, ext):
    p = folder / f"{stem}{ext}"
    i = 1
    while p.exists():
        p = folder / f"{stem}_{i}{ext}"
        i += 1
    return p


def download_images(images, folder, referer=None, prefix="bai",
                    min_px=IMG_MIN_PX, limit=0, on_log=None, start=0):
    """Tai anh ve `folder`, dat ten <prefix>-01-<alt>.jpg...

    `start` cho biet da co bao nhieu anh truoc do — nguoi goi tai tung anh mot
    (de con bam Huy duoc giua chung) thi phai dem tiep, khong thi tam nao cung
    la "-01" roi free_path() de ra "-01_1", "-01_2"...

    Bo qua anh nho hon `min_px` o CA HAI chieu — do sau khi tai vi thuoc tinh
    width/height trong HTML thuong khong co hoac la co hien thi, khong phai co
    that cua file.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    say = on_log or (lambda *_: None)
    out, n = [], start
    for im in images:
        if limit and len(out) >= limit:
            break
        u = im["url"] if isinstance(im, dict) else str(im)
        alt = clean_text(im.get("alt") or "")[:200] if isinstance(im, dict) else ""
        # Ban goc truoc, ban da cat co sau: anh to hon thi canh 1080x1920 moi
        # co cho lia/zoom (MAX_UPSCALE ben engine chan phong qua 2x).
        data = headers = None
        for cand in [c for c in (full_size(u), u) if c]:
            try:
                data, headers, _ = _open(cand, referer=referer, limit=IMG_MAX)
                break
            except (urllib.error.URLError, OSError, RuntimeError, ValueError) as e:
                err = e
        if data is None:
            say(f"  bo qua {u[:70]} — {err}")
            continue
        if is_heif(data):
            conv = to_jpeg(data)
            if conv is None:
                say(f"  bo qua {u[:70]} — AVIF ma khong doi duoc sang JPEG")
                continue
            data, headers = conv, {"Content-Type": "image/jpeg"}
        ctype = (headers.get("Content-Type") or "").lower()
        if "image" not in ctype and ext_of(data, u) == ".jpg" \
                and data[:2] != b"\xff\xd8":
            say(f"  bo qua {u[:70]} — khong phai anh")
            continue
        # Do CO tren file GIF goc roi moi doi: mp4 xong thi img_size() chiu.
        w, h = img_size(data)
        forced, frames = None, 0
        if data[:6] in (b"GIF87a", b"GIF89a"):
            conv, forced, frames = from_gif(data)
            if conv is None:
                say(f"  bo qua {u[:70]} — GIF ma khong doi duoc")
                continue
            data = conv
        if frames > 1:
            if max(w or 0, h or 0) < GIF_MIN_PX:
                say(f"  bo qua {u[:70]} — clip {w}x{h} qua nho")
                continue
        elif min_px and w and h and (w < min_px or h < min_px):
            say(f"  bo qua {u[:70]} — {w}x{h} qua nho")
            continue
        n += 1
        label = slugify(alt, 48)
        stem = f"{prefix}-{n:02d}" + (f"-{label}" if alt else "")
        dest = free_path(folder, stem,
                         forced or ext_of(data, u, ctype))
        dest.write_bytes(data)
        out.append({"path": str(dest), "name": dest.name, "w": w, "h": h,
                    "url": u, "alt": alt,
                    "kind": "video" if forced == ".mp4" else "image"})
        say(f"  {dest.name}  {w}x{h}  {len(data)//1024}KB"
            + (f"  (GIF {frames} khung -> video)" if frames > 1 else ""))
    return out


# ------------------------------------------------------- ghi content_data.txt
CD_ORDER = ["CAPTION", "SAPO_HOOK", "VOICE_CONTENT", "VOICE_MARKS",
            "NGUON", "LINK"]


def read_blocks(path):
    """Doc cac khoi [KEY] — cung dinh dang parse_content_data() cua webui."""
    if not Path(path).is_file():
        return {}
    out, key, buf = {}, None, []
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.fullmatch(r"\[([A-Z0-9_]+)\]", line.strip())
        if m:
            if key:
                out[key] = "\n".join(buf).strip()
            key, buf = m.group(1), []
        elif key:
            buf.append(line)
    if key:
        out[key] = "\n".join(buf).strip()
    return out


def write_content_data(folder, updates):
    """Ghi de CHI nhung khoa duoc dua vao, giu nguyen phan con lai.

    Nguoi dung co the da tu tay sua VOICE_CONTENT roi; nhap bai moi ma xoa sach
    file la mat het cong do.
    """
    f = Path(folder) / "content_data.txt"
    cur = read_blocks(f)
    cur.update({k: v for k, v in updates.items() if v})
    keys = [k for k in CD_ORDER if k in cur] + \
           [k for k in cur if k not in CD_ORDER]
    body = "\n\n".join(f"[{k}]\n{cur[k]}" for k in keys)
    f.write_text(body + "\n", encoding="utf-8")
    return f


# ----------------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(
        description="Lay noi dung + anh tu mot link bai bao.")
    ap.add_argument("url")
    ap.add_argument("--out", help="Thu muc nguon: tai anh + ghi content_data.txt")
    ap.add_argument("--max-img", type=int, default=12, help="So anh toi da")
    ap.add_argument("--min-px", type=int, default=IMG_MIN_PX,
                    help="Bo anh nho hon so nay (moi chieu)")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--videos", action="store_true",
                    help="Tai ca video nhung trong bai (mac dinh khong)")
    ap.add_argument("--json", action="store_true", help="In JSON thay vi chu")
    a = ap.parse_args()

    art = fetch_article(a.url)

    if not a.out:
        if a.json:
            print(json.dumps(art, ensure_ascii=False, indent=2))
        else:
            print(f"TIEU DE : {art['title']}")
            print(f"NGUON   : {art['site']}")
            print(f"NGAY    : {art['date']}")
            print(f"SAPO    : {art['desc'][:300]}")
            print(f"ANH     : {len(art['images'])}")
            for im in art["images"][:20]:
                print("   -", im["url"][:110])
            print(f"VIDEO   : {len(art['videos'])}")
            for v in art["videos"][:10]:
                print(f"   - [{v['kind']}] {v['url'][:100]}")
            print(f"CHU     : {len(art['text'])} ky tu\n")
            print(art["text"][:2000])
        return

    folder = Path(a.out).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    if not a.no_images:
        print(f"Tai anh vao {folder} ...")
        saved = download_images(art["images"], folder, referer=art["url"],
                                prefix=slugify(art["title"], 24),
                                min_px=a.min_px, limit=a.max_img,
                                on_log=print)
    vids = []
    if a.videos and art["videos"]:
        print(f"Tai {len(art['videos'])} video ...")
        vids = download_videos(art["videos"], folder, referer=art["url"],
                               prefix=slugify(art["title"], 24),
                               start=len(saved), on_log=print)
    f = write_content_data(folder, {
        "CAPTION": art["title"],
        "SAPO_HOOK": art["title"],
        "VOICE_CONTENT": art["text"],
        "NGUON": art["site"],
        "LINK": art["url"],
    })
    print(f"\n{len(saved)} anh · {len(vids)} video · "
          f"{len(art['text'])} ky tu -> {f}")


if __name__ == "__main__":
    main()
