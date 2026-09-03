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

MAX_QUERY_WORDS = 12       # DDG tu 10 ket qua thanh RONG khi cau qua dai
MAX_SHOTS = 24             # tran mot lan goi AI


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


def clip_query(text):
    return " ".join(str(text or "").split()[:MAX_QUERY_WORDS]).strip()


def fallback_shot(index, claim, title="", at=0.0, dur=0.0):
    """Shot xac dinh, khong can AI. Luon tra ve mot shot dung dinh dang.

    Cau tim = tu khoa cua CHINH CAU nay + phan dac trung cua tieu de. Khong
    lay ca tieu de: tieu de dai lam loang truy van, va moi canh se ra cung mot
    ket qua — dung cai benh "12 anh giong nhau" cua duong cu.
    """
    keys = keywords(claim, 5)
    head = [w for w in (proper_names(title) or clip_query(title).split())[:2]]
    words, seen = [], set()
    for word in keys + head:
        key = norm(word)
        if key and key not in seen:
            seen.add(key)
            words.append(word)
    query = clip_query(" ".join(words)) or clip_query(title) or "tin tuc"
    must = [norm(w) for w in (keys[:2] or head[:1]) if len(norm(w)) > 2]
    return {"index": int(index), "at": round(float(at or 0), 3),
            "dur": round(float(dur or 0), 3), "claim": str(claim or ""),
            "subject": query, "query": query, "query_en": "",
            "must": must, "forbid": [], "by": "keyword"}


SHOT_SYS = (
    "Ban la bien tap hinh anh cho video tin tuc dang doc (TikTok, tieng Viet). "
    "Voi moi cau loi doc, hay noi ro CAN QUAY/CAN TIM TAM ANH GI. "
    "Chi tra ve JSON, khong giai thich, khong markdown."
)

SHOT_TASK = """Bai: {title}

Duoi day la cac canh con THIEU HINH. Moi canh la mot cau loi doc.
Voi moi canh, tra ve mot doi tuong JSON:
  "i"        so thu tu canh (giu nguyen so da cho)
  "subject"  chu the can thay trong khung hinh, tieng Viet, 3-8 tu
  "query"    cau tim anh tieng Viet, toi da 12 tu, chi gom danh tu/ten rieng
             co the NHIN THAY. Khong chep lai cau loi doc.
  "query_en" cung y do bang tieng Anh (de trong neu la su kien chi co o VN)
  "must"     1-3 tu BAT BUOC xuat hien trong tieu de anh thi anh moi dung
  "forbid"   0-3 tu ma neu tieu de anh co thi chac chan sai chu de

Tra ve DUNG mot mang JSON, moi canh mot phan tu, khong them chu nao khac.

Cac canh:
{scenes}
"""


def shot_prompt(title, claims):
    rows = []
    for row in claims:
        text = " ".join(str(row.get("claim") or row.get("voice") or "").split())
        rows.append(f'{int(row.get("index", 0))}. {text[:220]}')
    return SHOT_TASK.format(title=" ".join(str(title or "").split())[:160],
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
    out = []
    for claim in claims:
        index = int(claim.get("index", 0))
        text = str(claim.get("claim") or claim.get("voice") or "")
        base = fallback_shot(index, text, title,
                             claim.get("at") or 0, claim.get("dur") or 0)
        row = rows.get(index)
        if not row:
            out.append(base)
            continue
        query = clip_query(row.get("query") or row.get("subject") or "")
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
        raw = ai(SHOT_SYS, shot_prompt(title, rows))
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
    must = [w for w in ((shot or {}).get("must") or []) if w]
    if not must:
        return True, ""
    hits = sum(1 for w in must if w in haystack)
    need = min(2, len(must))
    if hits < need:
        return False, f"must:{hits}/{need}"
    return True, ""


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
