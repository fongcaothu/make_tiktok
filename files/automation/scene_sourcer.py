#!/usr/bin/env python3
"""
scene_sourcer.py — lap SHOT-LIST cho tung canh con thieu hinh.

Van de cua duong cu: cau di tim anh chinh la CAU LOI DOC cat cut 14 chu
(`automation_queries()` / `expandWebArticleSources()`). Mot cau nhu
"Theo ghi nhan cua phong vien, den chieu nay luc luong chuc nang van..." khong
co danh tu HINH ANH nao — bo tim tra ve anh chan dung nha bao, logo toa soan,
hoac khong tra ve gi. Va bo loc phia sau chi dem tu trung tieu de ket qua, nen
cai gi lot qua thi lot.

Module nay bien MOT CAU LOI DOC thanh MOT CANH QUAY:

    claim  "Chiec container mat lai lao xuong vuc sau gan 30 met"
      ->   subject  "hien truong xe container lao xuong vuc"
           query    "hien truong container lao xuong vuc deo"
           must     ["container"]
           forbid   ["hoat hinh", "minh hoa"]

Hai duong, cung mot dau ra:

1. **Co AI** (`ai=` la mot callable `(sys_prompt, user_msg) -> str`, tuc dung
   `ai_call()` cua webui — hermes/OpenAI/Gemini theo cau hinh san co): mot lan
   goi cho CA danh sach canh, tra JSON.
2. **Khong co AI / AI loi**: `fallback_shot()` rut tu khoa xac dinh tu chinh
   cau lo doc. Khong mang, khong khoa API — nho vay test chay offline duoc va
   may khong cau hinh AI van khong te hon truoc.

Module nay KHONG ra mang va KHONG import webui: no chi bien chu thanh chu, con
viec tim/tai anh van la cua `auto_sources()`.
"""

import json
import re
import unicodedata
from pathlib import Path

# Tu khong mang hinh anh nao. Giu rieng o day chu khong dung chung
# ARTICLE_MATCH_STOP cua webui: danh sach do dung de DO DO KHOP hai doan van,
# con danh sach nay dung de VUT bot chu khoi mot cau di tim anh — no phai bo
# them ca dong tu tuong thuat ("cho biet", "ghi nhan") von rat khop nhau giua
# hai bai bao nhung khong ve ra hinh gi.
STOP = {
    "anh", "video", "clip", "hinh", "minh", "hoa", "nguon", "theo", "va",
    "voi", "cua", "cho", "tu", "den", "tai", "tren", "duoi", "trong",
    "ngoai", "sau", "truoc", "khi", "dang", "da", "se", "bi", "duoc", "la",
    "co", "mot", "nhung", "cac", "nay", "do", "day", "ve", "vao", "ra",
    "len", "xuong", "lai", "cung", "van", "chi", "biet", "ghi",
    "nhan", "rang", "neu", "thi", "ma", "nen", "vi", "boi", "nhu",
    "cang", "hon", "rat", "qua", "kha", "hoi", "tuc", "la", "gan", "khoang",
    "hien", "nay", "gio", "hom", "qua", "toi", "chieu", "sang", "trua",
    "dem", "ngay", "thang", "nam", "phut", "giay", "nguoi", "viec", "dieu",
    "chuyen", "phai", "khong", "chua", "cung", "deu", "moi", "tat", "ca",
    "san", "sang", "tiep", "tuc", "dong", "thoi", "ben", "canh", "sau",
    "khi", "phong", "vien", "bao", "chi", "tin", "tuc",
    # Tu chi loai — chung di truoc danh tu that va an mat cho cua no trong
    # cau tim: "Chiec xe container" thi "chiec" khong ve ra hinh gi.
    "chiec", "cai", "con", "vu",
}

# `forbid` mac dinh: thu gan nhu luon SAI khi minh can anh hien truong tin tuc.
# Danh sach nay duoc CONG THEM vao `forbid` cua AI, khong thay the.
FORBID_ALWAYS = ("hoat hinh", "cartoon", "clipart", "vector", "illustration",
                 "minh hoa", "stock photo", "wallpaper", "logo", "meme")

# Cau tim ANH, khong phai cau tim BAI. Do tren bai BYD Dolphin 2026: cau 8-12
# tu ("BYD Dolphin 2026 vo-lang ban kinh he thong treo") ra rong, con cau 4-6
# tu ("BYD Dolphin 2026 noi that") thi ra. Khong ai dat ten mot tam anh bang
# ca mot menh de.
MAX_QUERY_WORDS = 6
MAX_SHOTS = 24             # tran mot lan goi AI


# ---- von tu chu de XE / O TO / GIAO THONG --------------------------------
# Tu 2026-09-05 kenh chay tin xoay quanh xe/o to/giao thong. Truoc do bo tim
# source khong biet gi ve chu de bai, nen no chi biet do TU TRUNG voi cau tim
# — ma mot cau nhu "muc phat tang len 18 trieu dong" khong co danh tu nhin
# thay duoc nao, va ket qua tra ve la anh tien, bieu do, hoac mot tam bat ky.
#
# Von tu nay lam ba viec, va chi ba viec do:
#
#   1. **NEO** cau tim vao mot danh tu NHIN THAY duoc — xe gi, duong nao, hien
#      truong gi (`visual_anchor`). Cau tim khong co danh tu hinh anh thi bo
#      tim tra ve cai gi cung dung, ke ca anh chan dung nha bao.
#   2. **CHAN** ket qua khong dinh MOT tu nao cua chu de (`has_domain` trong
#      `accept`). Anh bong da, showbiz, bieu do chung khoan roi o day.
#   3. Doi cau tim ANH thanh cau tim VIDEO (`video_queries`): "camera hanh
#      trinh", "clip hien truong" — hai loai tu khoa nay ra hai kho khac han,
#      va kho video moi la thu dua duoc chuyen dong that vao ban dung.
#
# Danh sach viet KHONG DAU vi moi phep so deu chay qua `norm()`.
DOM_VEHICLE = (
    "o to", "oto", "xe may", "xe tai", "xe khach", "xe buyt", "xe ben",
    "xe container", "container", "dau keo", "ro mooc", "xe cau", "xe bon",
    "xe cuu thuong", "xe cuu hoa", "xe cuu ho", "xe dien", "xe ba gac",
    "xe cong nong", "xe dau keo", "xe tai nang", "tau hoa", "tau lua",
    "xe", "moto", "mo to", "xe hoi", "ban tai", "suv", "sedan",
    "vinfast", "toyota", "honda", "hyundai", "kia", "ford", "mazda",
    "mercedes", "mitsubishi", "suzuki", "isuzu", "thaco", "nissan",
    "exciter", "winner", "wave", "air blade", "vision", "vespa", "tesla",
)
DOM_EVENT = (
    "tai nan", "va cham", "dam lien hoan", "lat xe", "lao xuong", "mat lai",
    "mat phanh", "chay xe", "boc chay", "ket xe", "un tac", "tac duong",
    "doi dau", "cuop lai", "truy duoi", "tong xe", "dam xe", "keo le",
    "lat ngua", "roi xuong vuc", "hien truong",
)
DOM_ROAD = (
    "cao toc", "quoc lo", "tinh lo", "deo", "ham chui", "nga tu", "nga ba",
    "vong xoay", "ben xe", "tram thu phi", "bai do xe", "lan duong",
    "dai phan cach", "bien bao", "den tin hieu", "vach ke duong", "cau vuot",
    "duong bo", "duong cao toc", "giao thong", "duong pho", "quoc lo 1",
)
DOM_ACTOR = (
    "csgt", "canh sat giao thong", "tai xe", "lai xe", "cuu ho", "cuu nan",
    "thanh tra giao thong", "dang kiem", "cong an giao thong", "chu xe",
)
DOM_RULE = (
    "phat nguoi", "xu phat", "nong do con", "giay phep lai xe", "bang lai",
    "bien so", "mu bao hiem", "tuoc bang", "dang ky xe", "kiem dinh",
    "luat giao thong", "vuot den do", "di nguoc chieu", "qua toc do",
    "lan ngan cach", "vi pham giao thong", "nghi dinh 168",
)

# Tu dung de NHAN RA chu de (rong) va tu dung de CHAN ket qua (hep).
# Hai danh sach khac nhau o cho: "xe", "deo", "giao thong" du de nhan ra bai
# thuoc chu de, nhung neu dung chung de chan thi mot tieu de "cau thu" hay
# "lao dong" cung lot — nen cong chan chi tinh cac cum ro rang.
DOMAIN_ANY = DOM_VEHICLE + DOM_EVENT + DOM_ROAD + DOM_ACTOR + DOM_RULE
# Tu mot minh no khong con la tu cua chu de nay nua: "vision"/"wave"/"winner"
# la ten xe nhung cung la tu tieng Anh binh thuong, con "deo" thi dinh ca
# "deo khau trang". Chung van nhan ra chu de duoc (DOMAIN_ANY), chi khong duoc
# dung mot minh de CHO QUA mot ket qua.
DOMAIN_WEAK = {"vision", "wave", "winner", "air blade", "deo", "suv", "sedan",
               "kia", "ford"}
DOMAIN_STRONG = tuple(w for w in DOMAIN_ANY if w not in DOMAIN_WEAK)

_WORD_RE = re.compile(r"[^\w]+", re.UNICODE)


def _pad(text):
    """Chuoi da bo dau, moi ky tu khong phai chu/so thanh khoang trang."""
    return " " + _WORD_RE.sub(" ", norm(text)).strip() + " "


def domain_terms(text, words=DOMAIN_ANY):
    """Cac cum thuoc chu de xe/giao thong xuat hien trong `text`, giu thu tu."""
    hay = _pad(text)
    return [w for w in words if f" {w} " in hay]


def has_domain(text, words=DOMAIN_STRONG):
    return bool(domain_terms(text, words))


# Cau loi doc KHONG co danh tu hinh anh nao thi phai duoc neo vao mot canh
# quay co that. Bang nay doc tu tren xuong, dung o dong dau tien khop.
ANCHOR_HINTS = (
    (("nong do con",), "csgt do nong do con tai xe"),
    (("phat nguoi", "xu phat", "vi pham giao thong", "nghi dinh 168",
      "luat giao thong", "tuoc bang", "bang lai", "giay phep lai xe"),
     "csgt xu ly vi pham giao thong"),
    (("dang kiem", "kiem dinh"), "trung tam dang kiem xe"),
    (("bien so", "dang ky xe"), "bien so xe"),
    (("ket xe", "un tac", "tac duong"), "un tac giao thong duong pho"),
    (("tai nan", "va cham", "lat xe", "lao xuong", "dam lien hoan",
      "tong xe", "dam xe", "mat lai", "mat phanh"), "hien truong tai nan"),
    (("chay xe", "boc chay"), "hien truong xe chay"),
)


def visual_anchor(*texts):
    """Cum tu neo mot cau khong co hinh vao mot canh quay co that ("").

    Doc ca cau loi doc lan tieu de: mot cau giua bai thuong bo chu the ("muc
    phat tang len 18 trieu"), con tieu de thi gan nhu luon con.
    """
    hay = " ".join(_pad(t) for t in texts if t)
    for keys, anchor in ANCHOR_HINTS:
        if any(f" {k} " in hay for k in keys):
            return anchor
    return ""


def norm(text):
    """Bo dau, ve chu thuong — dung chung cho moi phep so tu."""
    value = unicodedata.normalize("NFD", str(text or ""))
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    return value.replace("đ", "d").replace("Đ", "d").lower()


def proper_names(text):
    """Cum viet hoa giua cau — ten rieng, dia danh, ten to chuc.

    Day la phan DANG GIA nhat cua mot cau tin: "deo Bao Loc", "Mitsubishi
    Triton". Bo tu khoa chung chung thi bo tim tra ve ca the gioi.
    """
    words = re.findall(r"[^\W\d_]+", str(text or ""), flags=re.UNICODE)
    out, run = [], []
    for i, word in enumerate(words):
        first = word[:1]
        if i > 0 and first == first.upper() and first != first.lower():
            run.append(word)
        else:
            if run:
                out.append(" ".join(run))
            run = []
    if run:
        out.append(" ".join(run))
    return [x for x in out if len(norm(x)) > 1]


def keywords(claim, limit=5):
    """Tu khoa hinh anh rut tu mot cau loi doc, GIU THU TU trong cau.

    Uu tien: ten rieng > so > tu dai. Giu thu tu goc vi "container lao xuong
    vuc" la mot cum co nghia, con "vuc container lao" thi khong.
    """
    picked, seen = [], set()
    for name in proper_names(claim):
        key = norm(name)
        if key not in seen:
            seen.add(key)
            picked.append((0, len(picked), name))
    for word in re.findall(r"[^\W_]+", str(claim or ""), flags=re.UNICODE):
        key = norm(word)
        if key in seen or key in STOP or len(key) < 2:
            continue
        if not any(key in s.split() for s in seen):
            seen.add(key)
            rank = 1 if any(ch.isdigit() for ch in key) else 2
            picked.append((rank, len(picked), word))
    # Chon theo do dang gia (ten rieng > so > tu thuong), roi TRA LAI THU TU
    # trong cau: "container lao xuong vuc" la mot cum co nghia, con
    # "vuc container lao" thi bo tim doc thanh ba tu roi rac.
    picked.sort(key=lambda x: (x[0], x[1]))
    top = sorted(picked[:limit], key=lambda x: x[1])
    return [w for _, _, w in top]


DOMAIN_SET = set(DOMAIN_ANY)
DOMAIN_MAX_WORDS = max(len(w.split()) for w in DOMAIN_ANY)


def domain_phrases(text):
    """Cum chu de NHIEU TU trong cau, giu nguyen ban co dau va thu tu.

    Day la thu `keywords()` mot minh khong lam duoc, va no la nguyen nhan
    thuc su cua nhieu cau tim tra ve rac: bo tach tu xet TUNG TU mot, ma
    "tai nan" thi tu "tai" nam trong STOP (no trung voi "tai" cua "tai day"
    sau khi bo dau), nen ca cum bien thanh mot chu "nan" vo nghia. Tuong tu:
    "xe may" -> "may", "cao toc" -> "toc", "nong do con" -> "nong".

    Lay cum dai truoc, va mot tu da nam trong cum thi khong duoc lay lai.
    """
    words = re.findall(r"[^\W_]+", str(text or ""), flags=re.UNICODE)
    keys = [norm(w) for w in words]
    taken, out = set(), []
    for size in range(DOMAIN_MAX_WORDS, 1, -1):
        for i in range(len(words) - size + 1):
            if any(j in taken for j in range(i, i + size)):
                continue
            if " ".join(keys[i:i + size]) in DOMAIN_SET:
                taken.update(range(i, i + size))
                out.append((i, " ".join(words[i:i + size])))
    return [text for _, text in sorted(out)]


# Don vi do luong hay di kem con so trong bai xe/cong nghe. Mot cau tim ANH
# mang chung thi khong bao gio ra ket qua: khong ai dat ten anh la "435 km
# NEDC" hay "50,25 kWh".
SPEC_UNITS = ("mm", "cm", "m", "km", "kwh", "kw", "wh", "nm", "hp", "ps",
              "kg", "lit", "l", "trieu", "ty", "dong", "%", "giay", "phut",
              "inch", "cho", "ma luc", "phan tram", "km h", "trieu dong")

# So co dau ngan cach thap phan / hang nghin: "50,25" "4.290" "1.000".
_SPEC_NUM = re.compile(r"^\d{1,3}([.,]\d{3})+$|^\d+[.,]\d+$")


def _unit_len(words, i):
    """So TU cua don vi bat dau tai `words[i]`, 0 neu khong phai don vi.

    Xet cum hai tu truoc ("ma luc", "trieu dong") roi moi toi mot tu — nguoc
    lai thi "94 ma luc" chi rung mat "94".
    """
    def at(k):
        return norm(words[k]).strip(".,;:()") if k < len(words) else ""
    if f"{at(i)} {at(i + 1)}" in SPEC_UNITS:
        return 2
    return 1 if at(i) in SPEC_UNITS else 0


# Tu dem cua tieu de dang danh sach: "7 lua chon...", "5 mau...", "10 dieu...".
# Cum nay khong ve ra hinh gi ca, nhung no dung DAU tieu de nen chiem gan het
# mot cau tim 6 tu va keo ve dung nghia den cua no. Do tren bai "7 lua chon
# plug-in hybrid pho thong tai Viet Nam": ba clip tai ve la "Tap 7 | Lua chon
# con duong lam giau", "MUNG 5S FASHION LEN 7", va "7 lua chon thong minh
# khien nha hoan thien hon".
LIST_HEAD = ("lua chon", "mau", "dieu", "cach", "buoc", "ly do", "loai", "thu",
             "diem", "meo", "kieu", "phien ban", "cai", "chiec", "bi quyet")


def drop_list_head(text):
    """Bo "7 lua chon" / "5 mau" o DAU chuoi. Giua chuoi thi giu nguyen."""
    words = str(text or "").split()
    if len(words) < 2 or not norm(words[0]).strip(".,").isdigit():
        return " ".join(words)
    for k in (3, 2, 1):                 # cum dai truoc: "bi quyet" > "mau"
        if len(words) > k and " ".join(norm(w) for w in words[1:1 + k]) in LIST_HEAD:
            return " ".join(words[1 + k:])
    return " ".join(words)


def drop_specs(text):
    """Bo THONG SO KY THUAT khoi cau tim anh, giu ten rieng va so dinh danh.

    Do tren bai BYD Dolphin 2026: AI nhoi thong so vao ca 12 cau tim —
    "BYD Dolphin 2026 pin 50,25 kWh 435 km NEDC 4.290 mm" — va ket qua la
    0/12 canh tim duoc anh. Khong ai dat ten mot tam anh la "435 km NEDC".
    `SHOT_TASK` da cam viec nay tu truoc ("chi gom danh tu... co the NHIN
    THAY") nhung AI khong nghe, nen cong nay phai nam trong CODE.

    Chi bo SO DO — mot con so DI LIEN mot don vi, hoac mot so co dau ngan
    cach. Giu nguyen so DINH DANH: "quoc lo 1A", "nghi dinh 168", "VF5" — do
    la ten chu khong phai so do. Don vi dung mot minh cung duoc giu: "5 cho"
    mat so thi "cho" van la mot tu that cua cau.
    """
    words = str(text or "").split()
    out, i = [], 0
    while i < len(words):
        bare = norm(words[i]).strip(".,;:()")
        n = _unit_len(words, i + 1)
        if _SPEC_NUM.match(bare):
            i += 1 + n              # so co dau ngan cach: bo, keo theo don vi
            continue
        if bare.isdigit() and n:
            i += 1 + n              # "165 mm", "94 ma luc"
            continue
        out.append(words[i])
        i += 1
    return " ".join(out)


def clip_query(text):
    return " ".join(drop_specs(drop_list_head(text)).split()
                    [:MAX_QUERY_WORDS]).strip()


# Tu mo dau tieu de thuong la tu thuong — khong phai ten rieng.
HEAD_STOP = {"nu", "nam", "vi sao", "tai sao", "co", "khong", "sau", "truoc",
             "mot", "hai", "ba", "nguoi", "chiec", "xe", "nhung", "cac", "day",
             "day la", "vi", "khi", "tu", "den", "cho", "voi", "van", "da"}


def title_head(title):
    """Cum THUONG HIEU + DOI o dau tieu de: "BYD Dolphin 2026", "VinFast VF5".

    `proper_names()` co y BO QUA tu dau cau — giua bai thi tu dau cau nao
    chang viet hoa. Nhung o TIEU DE, cum dau moi la thu bai dang noi ve:
    "BYD Dolphin 2026 tang 165 mm" ra neo "Dolphin" (mat ca thuong hieu lan
    doi), trong khi tu khoa that cua bai la ca ba tu.

    Cung vi the ma ham nay chi doc TIEU DE, va tra "" khi cum dau la tu
    thuong ("Nu co nen mua BYD Dolphin...") — luc do `proper_names()` dung
    hon.
    """
    words = re.findall(r"[^\W_]+", str(title or ""), flags=re.UNICODE)
    run = []
    for w in words[:4]:
        first = w[:1]
        is_name = first == first.upper() and first != first.lower()
        is_model = w.isdigit() and len(w) <= 4
        if not (is_name or is_model):
            break
        run.append(w)
    if len(run) < 2 or norm(run[0]) in HEAD_STOP:
        return ""
    return " ".join(run[:3])


def article_anchor(title, script=""):
    """Cum tu NEO CUA CA BAI — thu phai co trong moi cau tim cua bai do.

    Uu tien ten rieng dau tien cua tieu de ("deo Bao Loc", "Vinfast"), roi toi
    cum chu de dac trung nhat cua tieu de ("xe container", "cao toc"). Neu ca
    hai deu khong co thi tra "" — luc do khong co gi de neo, va ep mot tu bua
    vao con te hon la de trong.

    Day la thu chua tinh trang "moi canh mot cau tim, cau nao cung troi noi":
    canh 7 di tim "muc phat 18 trieu dong" khong dinh gi toi bai, nhung
    "muc phat 18 trieu dong + nghi dinh 168" thi dinh.
    """
    head = title_head(title)
    if head:
        return head
    names = proper_names(title)
    if names:
        return " ".join(names[0].split()[:3])
    terms = domain_phrases(title) or domain_terms(title) or domain_terms(script)
    if terms:
        return max(terms, key=len)
    return ""


def fallback_shot(index, claim, title="", at=0.0, dur=0.0, anchor=None):
    """Shot xac dinh, khong can AI. Luon tra ve mot shot dung dinh dang.

    Cau tim = tu khoa cua CHINH CAU nay + neo cua ca bai. Khong lay ca tieu
    de: tieu de dai lam loang truy van, va moi canh se ra cung mot ket qua —
    dung cai benh "12 anh giong nhau" cua duong cu.

    Hai thu them vao tu 2026-09-05, ca hai deu de cau tim BAM VAO BAI:

    - `anchor`: neo cua ca bai (`article_anchor`). Canh nao cung mang no, nen
      khong con canh nao di lac sang mot su kien khac.
    - `visual_anchor()`: cau khong co danh tu nhin thay duoc thi duoc neo vao
      mot canh quay co that ("hien truong tai nan", "csgt xu ly vi pham") —
      truoc day nhung cau nhu vay tra ve anh bat ky.
    """
    # Cum chu de di TRUOC: "tai nan xe container" la mot canh quay, con ba
    # tu roi "nan", "xe", "container" thi bo tim doc thanh ba thu khac nhau.
    phrases = domain_phrases(claim)[:2]
    keys = keywords(claim, 5)
    if anchor is None:
        anchor = article_anchor(title)
    head = [w for w in (proper_names(title) or clip_query(title).split())[:2]]
    words, seen = [], set()
    # Neo di DAU: `clip_query()` cat tu duoi, nen neo dat cuoi la thu bi cat
    # dau tien — dung tu khoa chinh cua bai (xem `anchored()`, cung ly do).
    for word in ([anchor] if anchor else []) + phrases + keys + head:
        key = norm(word)
        if not key or key in seen:
            continue
        # Tu da nam trong mot cum da lay ("nan" trong "tai nan") thi bo — no
        # chi lam dai cau tim ma khong them nghia nao.
        if any(k in s.split() for s in seen for k in key.split()):
            continue
        seen.add(key)
        words.append(word)
    query = " ".join(words)
    if not has_domain(query, DOMAIN_ANY):
        # Cau nay khong ve ra hinh gi — neo no vao mot canh quay co that.
        query = " ".join(x for x in (visual_anchor(claim, title), query) if x)
    query = clip_query(query) or clip_query(title) or "tin tuc"
    # `must` la tu BAT BUOC co trong tieu de ket qua. Mot cum chu de ("tai
    # nan", "nghi dinh 168") hay mot ten rieng dang gia han hai tu chung do
    # bo tach tu nhat duoc: `accept()` doi DU hai tu khi co hai, nen hai tu
    # yeu vua loc sach ket qua dung vua cho lot ket qua sai.
    strong = [norm(w) for w in (domain_phrases(claim)[:1]
                                + proper_names(claim)[:1]) if len(norm(w)) > 2]
    must = strong[:1] or [norm(w) for w in (keys[:2] or head[:1])
                          if len(norm(w)) > 2]
    return {"index": int(index), "at": round(float(at or 0), 3),
            "dur": round(float(dur or 0), 3), "claim": str(claim or ""),
            "subject": query, "query": query, "query_en": "",
            "must": must, "forbid": [], "by": "keyword",
            "anchor": anchor or "",
            "domain": has_domain(" ".join([str(claim or ""), str(title or "")]))}


SHOT_SYS = (
    "Ban la bien tap hinh anh cho video tin tuc dang doc (TikTok, tieng Viet). "
    "Kenh chay tin XE / O TO / GIAO THONG, nen cau tim phai neu ro LOAI XE, "
    "LOAI DUONG va CHUYEN GI DANG XAY RA — khong duoc chung chung. "
    "Voi moi cau loi doc, hay noi ro CAN QUAY/CAN TIM TAM ANH GI. "
    "Chi tra ve JSON, khong giai thich, khong markdown."
)

SHOT_TASK = """Bai: {title}
Neo cua bai (moi cau tim phai giu su kien nay, khong duoc di lac): {anchor}

Duoi day la cac canh con THIEU HINH. Moi canh la mot cau loi doc.
Voi moi canh, tra ve mot doi tuong JSON:
  "i"        so thu tu canh (giu nguyen so da cho)
  "subject"  chu the can thay trong khung hinh, tieng Viet, 3-8 tu
  "query"    cau tim anh tieng Viet, toi da 12 tu, chi gom danh tu/ten rieng
             co the NHIN THAY. Khong chep lai cau loi doc.
  "query_en" cung y do bang tieng Anh (de trong neu la su kien chi co o VN)
  "must"     1-3 tu BAT BUOC xuat hien trong tieu de anh thi anh moi dung
  "forbid"   0-3 tu ma neu tieu de anh co thi chac chan sai chu de

Luat cho cau tim:
- Cau nao khong co danh tu NHIN THAY duoc (chi co con so, muc phat, phat bieu)
  thi phai doi thanh canh quay co that: "csgt xu ly vi pham", "hien truong
  tai nan", "trung tam dang kiem"...
- Neu la tai nan/va cham: neu ro loai xe + loai duong (cao toc, quoc lo, deo).
- Khong dung tu chung chung "giao thong Viet Nam", "an toan giao thong".

Tra ve DUNG mot mang JSON, moi canh mot phan tu, khong them chu nao khac.

Cac canh:
{scenes}
"""


def shot_prompt(title, claims, anchor=""):
    rows = []
    for row in claims:
        text = " ".join(str(row.get("claim") or row.get("voice") or "").split())
        rows.append(f'{int(row.get("index", 0))}. {text[:220]}')
    return SHOT_TASK.format(title=" ".join(str(title or "").split())[:160],
                            anchor=anchor or "(khong co)",
                            scenes="\n".join(rows))


def _json_rows(raw):
    """Boc mang JSON ra khoi cau tra loi cua AI.

    Model hay boc them ```json ... ``` hoac mot cau dan. Bat dau tu dau ngoac
    vuong dau tien va lui dan tu dau ngoac vuong cuoi — re hon mot parser, va
    khong bao gio nem loi ra ngoai.
    """
    text = str(raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text).strip()
    start = text.find("[")
    if start < 0:
        return []
    for end in range(len(text), start, -1):
        if text[end - 1] != "]":
            continue
        try:
            rows = json.loads(text[start:end])
        except ValueError:
            continue
        return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    return []


def _clean_list(value, limit=3):
    if isinstance(value, str):
        value = [value]
    out, seen = [], set()
    for item in (value or []):
        key = norm(item).strip()
        if key and key not in seen and len(key) > 1:
            seen.add(key)
            out.append(key)
    return out[:limit]


def anchored(query, anchor):
    """Cau tim cua AI CONG neo cua bai, neu no chua co.

    AI hay tra ve mot cau dep nhung chung chung ("hien truong tai nan nghiem
    trong"). Cong neo vao la cach re nhat de cau do van tro dung su kien cua
    bai — va no lam sau khi AI tra loi, nen khong phu thuoc AI co nghe loi hay
    khong.
    """
    query = " ".join(str(query or "").split())
    anchor = " ".join(str(anchor or "").split())
    if not anchor or f" {norm(anchor)} " in _pad(query):
        return clip_query(query)
    # Chi cong PHAN CON THIEU cua neo, khong cong ca cum.
    #
    # Bai BYD Dolphin 2026: neo la "DOLPHIN XE DIEN", cau AI la "BYD Dolphin
    # ngoai that xe dien". Ca cum khong xuat hien nguyen ven nen ban cu cong
    # het vao -> "BYD Dolphin ngoai that xe dien DOLPHIN XE DIEN". Ba tu lap
    # lai lam loang truy van, va do la mot phan ly do 12/12 canh cua bai do
    # khong tim duoc anh nao.
    have = _pad(query)
    missing = [w for w in anchor.split() if f" {norm(w)} " not in have]
    if not missing:
        return clip_query(query)
    # Neo di TRUOC chu khong phai sau. `clip_query()` cat tu duoi, nen neo dat
    # o cuoi la thu bi cat dau tien — dung tu khoa chinh cua bai. Phan bi cat
    # phai la chi tiet rieng cua canh, khong phai thu neo ca bai vao su kien.
    return clip_query(" ".join(missing) + " " + query)


def parse_shots(raw, claims, title=""):
    """Doi tra loi AI thanh danh sach shot. Canh nao AI bo qua thi lay fallback.

    Khong bao gio nem loi: mot canh khong co shot van phai co duong di tim anh,
    neu khong thi ca buoc tim source dung lai vi mot dong JSON hong.
    """
    rows = {}
    for row in _json_rows(raw):
        try:
            index = int(row.get("i", row.get("index")))
        except (TypeError, ValueError):
            continue
        rows[index] = row
    anchor = article_anchor(title)
    out = []
    for claim in claims:
        index = int(claim.get("index", 0))
        text = str(claim.get("claim") or claim.get("voice") or "")
        base = fallback_shot(index, text, title,
                             claim.get("at") or 0, claim.get("dur") or 0,
                             anchor=anchor)
        row = rows.get(index)
        if not row:
            out.append(base)
            continue
        query = anchored(row.get("query") or row.get("subject") or "", anchor)
        if not query:
            out.append(base)
            continue
        base.update({
            "subject": " ".join(str(row.get("subject") or query).split())[:120],
            "query": query,
            "query_en": clip_query(row.get("query_en") or ""),
            "must": _clean_list(row.get("must"), 3) or base["must"],
            "forbid": _clean_list(row.get("forbid"), 3),
            "by": "ai",
        })
        out.append(base)
    return out


def plan_shots(title, claims, ai=None, on_log=None):
    """Shot-list cho `claims` = [{index, claim/voice, at, dur}].

    `ai` la callable `(sys_prompt, user_msg) -> str`. None / nem loi / tra rac
    => toan bo roi ve `fallback_shot()`, va viec do duoc ghi log chu khong im
    lang: "da co AI" va "khong co AI" ra hai chat luong truy van khac han.
    """
    say = on_log or (lambda *_: None)
    rows = [r for r in (claims or []) if isinstance(r, dict)][:MAX_SHOTS]
    if not rows:
        return []
    if ai is None:
        say("shot-list: khong co AI — dung tu khoa rut tu loi doc")
        return parse_shots("", rows, title)
    try:
        raw = ai(SHOT_SYS, shot_prompt(title, rows, article_anchor(title)))
    except Exception as exc:                    # AI hong khong duoc chan pipeline
        say(f"shot-list: AI loi ({exc}) — dung tu khoa rut tu loi doc")
        return parse_shots("", rows, title)
    shots = parse_shots(raw, rows, title)
    n_ai = sum(1 for s in shots if s.get("by") == "ai")
    say(f"shot-list: {n_ai}/{len(shots)} canh do AI dat hang")
    return shots


def accept(text, shot):
    """Tieu de/duong dan mot ket qua tim co dung chu de cua canh nay khong?

    Tra (ok, ly_do). Day la cong loc CONG THEM vao `_rel` cua auto_sources(),
    khong thay the no — muc dich la chan anh dung chu de bai nhung sai CANH.

    - `forbid`: dinh mot tu la loai. Nghiem, vi day toan la tu chi ro sai loai
      anh (hoat hinh, clipart...).
    - `must`: doi tieu de co it nhat `min(2, len(must))` tu. Khong doi du ca
      ba: tieu de anh bao thuong rat ngan, doi du la loai sach ket qua.
    """
    haystack = " " + norm(text) + " "
    for word in (shot or {}).get("forbid") or []:
        if word and word in haystack:
            return False, f"forbid:{word}"
    for word in FORBID_ALWAYS:
        if word in haystack:
            return False, f"forbid:{word}"
    # Cong CHU DE: bai thuoc mang xe/giao thong thi ket qua phai dinh it nhat
    # MOT tu cua mang do. Do la thu chan duoc loai sai nhieu nhat ma `must`
    # khong chan noi — anh bong da, showbiz, bieu do — vi nhung tam do khong
    # bao gio co "xe", "csgt", "cao toc" trong tieu de hay duong dan.
    #
    # Chi chan khi CO CHU DE thay o hai dau (`shot["domain"]`) va ket qua co
    # du chu de doc: tieu de anh cua DDG doi khi rong hoac chi mot hai tu, luc
    # do khong doc duoc gi ma van chan la vut sach ket qua dung.
    if (shot or {}).get("domain") and len(haystack.split()) >= 3 \
            and not has_domain(haystack):
        return False, "sai mang"
    must = [w for w in ((shot or {}).get("must") or []) if w]
    if not must:
        return True, ""
    hits = sum(1 for w in must if w in haystack)
    need = min(2, len(must))
    if hits < need:
        return False, f"must:{hits}/{need}"
    return True, ""


# ---- cau tim VIDEO -------------------------------------------------------
# Cau tim ANH va cau tim VIDEO khong giong nhau. Kho video cua tin giao thong
# Viet Nam nam o mot vai dang rat cu the: trich xuat camera hanh trinh, camera
# an ninh, ban tin hien truong. Them dung mot cum do vao la khac han giua
# "ra mot loat anh tinh cua bai bao" va "ra dung doan clip cua vu viec".
VIDEO_HINTS = ("camera hanh trinh", "clip hien truong", "video")


def video_queries(shot, limit=2):
    """Cac cau di tim CLIP cho mot shot. Nang nhat truoc, chung nhat sau."""
    base = " ".join(str((shot or {}).get("query") or "").split()[:9])
    if not base:
        return []
    hay = _pad(base)
    hints = list(VIDEO_HINTS)
    if not any(f" {w} " in hay for w in DOM_EVENT):
        # Khong phai tin hien truong (chinh sach, phat nguoi, ra mat xe) thi
        # "camera hanh trinh" la cau tim sai — no keo ve clip tai nan.
        hints = ["video", "ban tin"]
    out, seen = [], set()
    for hint in hints:
        # Chua cho cho `hint` TRUOC khi ghep: `clip_query()` cat tu duoi, ma
        # hint dat o cuoi — khong chua thi cau tim clip mat dung chu "video".
        room = max(2, MAX_QUERY_WORDS - len(hint.split()))
        q = clip_query(" ".join(base.split()[:room]) + " " + hint)
        if q.casefold() not in seen:
            seen.add(q.casefold())
            out.append(q)
    return out[:max(1, int(limit or 1))]


def article_video_queries(title, script="", claims=(), limit=3):
    """Cau tim CLIP cho CA BAI — dung o buoc tim source cua che do tu dong.

    Khac `video_queries()`: cho nay chua co canh nao ca, chi co tieu de va loi
    doc. Ba cau, tu sat toi rong, va dung ngay khi da du clip:

        1. tieu de + "camera hanh trinh" (hoac "video" neu khong phai hien truong)
        2. neo cua bai + cum chu de dac trung nhat
        3. cau dau tien cua loi doc
    """
    title = " ".join(str(title or "").split())
    anchor = article_anchor(title, script)
    head = fallback_shot(0, title or script, title, anchor=anchor)
    out = list(video_queries(head, 2))
    for row in (claims or [])[:2]:
        text = row.get("claim") if isinstance(row, dict) else row
        shot = fallback_shot(0, str(text or ""), title, anchor=anchor)
        out += video_queries(shot, 1)
    seen, rows = set(), []
    for q in out:
        if q and q.casefold() not in seen:
            seen.add(q.casefold())
            rows.append(q)
    return rows[:max(1, int(limit or 1))]


# ---- ghim anh vao dung CANH da dat hang no -------------------------------
# `auto_sources()` tai anh ve roi ghi chu thich vao `_src_alt.json`, va
# `article_scene_layout()` khop lai bang tu trung. Nhung mot tam anh duoc tai
# ve CHO canh 7 ma lai roi vao canh 3 thi ca buoc tim theo canh thanh vo
# nghia. File nay giu lai quyet dinh do.
#
# Ghim theo GIAY BAT DAU cua canh chu khong theo chi so: chi so canh doi moi
# lan cat lai timeline, con moc thoi gian thi bam theo chinh loi doc.
PIN_FILE = "_src_pin.json"
PIN_SNAP = 0.6              # ghim khop canh khi lech duoi bay nhieu giay


def pin_load(folder):
    try:
        rows = json.loads((Path(folder) / PIN_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(rows, list):
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("name"):
            continue
        try:
            at = float(row.get("at") or 0)
        except (TypeError, ValueError):
            continue
        out.append({"name": Path(str(row["name"])).name, "at": round(at, 3),
                    "claim": str(row.get("claim") or "")[:300]})
    return out


def pin_note(folder, rows):
    """Ghi them cac ghim moi. Mot file chi ghim cho MOT canh (ghim sau de len)."""
    folder = Path(folder)
    cur = {(r["name"]): r for r in pin_load(folder)}
    for row in rows or []:
        name = Path(str((row or {}).get("name") or "")).name
        if not name:
            continue
        try:
            at = float(row.get("at") or 0)
        except (TypeError, ValueError):
            continue
        cur[name] = {"name": name, "at": round(at, 3),
                     "claim": str(row.get("claim") or "")[:300]}
    try:
        (folder / PIN_FILE).write_text(
            json.dumps(sorted(cur.values(), key=lambda r: r["at"]),
                       ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
    return list(cur.values())


def pin_for(pins, at, snap=PIN_SNAP):
    """Ten file da ghim cho canh bat dau o giay `at` (None neu khong co)."""
    best, gap = None, snap + 1
    for row in pins or []:
        d = abs(float(row.get("at") or 0) - float(at or 0))
        if d <= snap and d < gap:
            best, gap = row.get("name"), d
    return best
