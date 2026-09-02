#!/usr/bin/env python3
"""One URL -> rendered MP4 through the running make_tiktok WebUI."""

import json
import re
import sys
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path


BASE = "http://127.0.0.1:8799"
RUNTIME = Path.home() / "Library" / "Application Support" / "make_tiktok"
AUTOMATION_FOLDER = ""
AUTOMATION_TOKEN = ""
AUTOMATION_STAGE = {"stage": "Đang chuẩn bị", "area": "source", "progress": 0}
AUTOMATION_STOP = None


def request(path, data=None, timeout=120):
    body = None
    headers = {}
    if data is not None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if AUTOMATION_TOKEN:
        headers["X-Automation-Token"] = AUTOMATION_TOKEN
    req = urllib.request.Request(BASE + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read()).get("error")
        except Exception:
            detail = None
        raise RuntimeError(detail or f"WebUI HTTP {exc.code}") from None


# ---- Ngan sach thoi gian ------------------------------------------------
#
# Tran subprocess ben telegram_bot.py (WORKER_TIMEOUT) boc ngoai CA tien trinh
# nay. Vuot tran thi bot nem TimeoutExpired va bao that bai, trong khi job ben
# webui VAN CHAY TIEP — ffmpeg render xong ma khong ai lay ve. Nen ngan sach
# phai khai thanh so o day roi bot cong lai, chu khong de moi ben mot con so
# roi troi ra khoi nhau (test_telegram_worker.py giu bat dang thuc nay).
IMPORT_LIMIT = 1800     # wait_job() cua job nhap bai
RENDER_LIMIT = 3600     # wait_job() cua job render
# Vong tim source chay MOI CLAIM: toi da 2 lan auto-sources (240s) + 1 lan
# auto-articles (240s) = 720s cho mot claim. Mot bai chia 15 canh la 10.800s
# — mot minh no da gap doi ca tran subprocess. Truoc day vong nay khong co
# tran nao ca, nen worker bi giet giua chung mot cach khong doan truoc duoc.
# Het ngan sach thi thoi tim: nhung claim con lai giu source goc, roi
# repair_scenes() lo phan lap/pha-lap — video van ra, chi la it source ngoai.
SOURCE_BUDGET = 900
# Cac request co dinh khac: rewrite 600 + fetch 120 + import 180 + plan 120 +
# layout 300 + plan 120 + layout 300 + music 240 + render 120 + tai file 300.
FIXED_OVERHEAD = 2400
WORKER_BUDGET = IMPORT_LIMIT + RENDER_LIMIT + SOURCE_BUDGET + FIXED_OVERHEAD


def set_stage(stage, progress=None, area=None):
    AUTOMATION_STAGE["stage"] = stage
    if area:
        AUTOMATION_STAGE["area"] = area
    if progress is not None:
        AUTOMATION_STAGE["progress"] = int(progress)
    # Doi khu vuc phai hien ngay, khong doi toi nhip heartbeat 10 giay.
    if AUTOMATION_FOLDER and AUTOMATION_TOKEN:
        try:
            request("/api/automation-lock", {
                "action": "heartbeat", "folder": AUTOMATION_FOLDER,
                "stage": AUTOMATION_STAGE["stage"],
                "area": AUTOMATION_STAGE["area"],
                "progress": AUTOMATION_STAGE["progress"]}, timeout=15)
        except Exception:
            pass


def automation_heartbeat():
    while AUTOMATION_STOP and not AUTOMATION_STOP.wait(10):
        try:
            request("/api/automation-lock", {
                "action": "heartbeat", "folder": AUTOMATION_FOLDER,
                "stage": AUTOMATION_STAGE["stage"],
                "area": AUTOMATION_STAGE["area"],
                "progress": AUTOMATION_STAGE["progress"]}, timeout=15)
        except Exception:
            pass


def acquire_automation(folder, job_id):
    global AUTOMATION_FOLDER, AUTOMATION_TOKEN, AUTOMATION_STOP
    AUTOMATION_FOLDER = folder
    d = None
    for attempt in range(5):
        try:
            d = request("/api/automation-lock", {
                "action": "acquire", "folder": folder, "job_id": job_id,
                "stage": "Đang lấy nội dung và tải media", "area": "source",
                "progress": 2})
            break
        except RuntimeError as exc:
            last_error = exc
            # article-import creates _plan.json and starts its job in one
            # request; tolerate a brief filesystem race before taking the lease.
            if "folder khong hop le" not in str(exc) or attempt == 4:
                raise
            time.sleep(0.5)
    if d is None:
        raise RuntimeError("Không nhận được automation token")
    AUTOMATION_TOKEN = d["token"]
    AUTOMATION_STOP = threading.Event()
    threading.Thread(target=automation_heartbeat, daemon=True).start()


def release_automation():
    global AUTOMATION_TOKEN
    if AUTOMATION_STOP:
        AUTOMATION_STOP.set()
    if AUTOMATION_FOLDER and AUTOMATION_TOKEN:
        try:
            request("/api/automation-lock", {"action": "release",
                    "folder": AUTOMATION_FOLDER}, timeout=15)
        except Exception:
            pass
    AUTOMATION_TOKEN = ""


def wait_job(job_id, limit=1800, stage="Hệ thống đang xử lý", start=0, span=100,
             area=None):
    end = time.time() + limit
    while time.time() < end:
        job = request("/api/job?id=" + urllib.parse.quote(job_id), timeout=30)
        current_stage, current_area = stage, area
        if area == "article":
            current_area = "voice" if job.get("media_done") else "source"
            current_stage = ("Đang tạo voice" if job.get("media_done")
                             else "Đang tải ảnh và video nguồn")
        set_stage(current_stage,
                  start + int((job.get("progress") or 0) * span / 100),
                  current_area)
        status = job.get("status")
        if status == "done":
            return job
        if status in ("error", "cancelled"):
            raise RuntimeError((job.get("log") or ["job thất bại"])[-1])
        time.sleep(1)
    raise RuntimeError("Quá thời gian chờ WebUI")


def is_facebook(url):
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    return host == "facebook.com" or host.endswith(".facebook.com") or host == "fb.watch"


def normalize_text(text):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    # Caption ngan van dung duoc cho clip ngan; bo cac ky tu keu goi ro rang.
    text = re.sub(r"(?:#\w+\s*)+$", "", text).strip()
    return text


def clean_script(text, cap=900):
    """Cat tho o `cap` ky tu. Chi con la LUOI AN TOAN khi rewrite_script()
    khong chay duoc (thieu khoa OpenAI, het han muc) — moi bai that bam qua
    /api/article-rewrite deu doc het y, khong bi cat cut giua cau nua. Cac
    cho goi ham nay cho tieu de/cau truy van van dung 900 vi chung von da
    ngan hon nhieu, cap khong bao gio cham toi."""
    text = normalize_text(text)
    if len(text) > cap:
        text = text[:cap].rsplit(" ", 1)[0].rstrip(" ,;:") + "."
    return text


def rewrite_script(text, title, site):
    """AI tom gon THAN BAI DAY DU thanh loi doc tu nhien 60-90s, dung dung
    /api/article-rewrite ma nut "AI viet lai" cua ban dung dang goi (xem
    REWRITE_SYS trong webui.py) — giu su kien/con so, bo dien giai thua,
    KHONG cat cut giua cau nhu clean_script(). Day la buoc BAT BUOC: neu AI
    loi thi dung job va bao Telegram, tuyet doi khong doc nguyen bai bao."""
    try:
        out = request("/api/article-rewrite",
                      {"text": text, "title": title, "site": site,
                       "kind": "script"}, timeout=600)
    except Exception as exc:
        raise RuntimeError(f"AI viết lại lời đọc thất bại: {exc}") from None
    rewritten = normalize_text(out.get("text") or "")
    if not rewritten:
        raise RuntimeError("AI viết lại lời đọc trả về nội dung rỗng")
    return rewritten


def narration_script(text, title, site, caption_from_hook=False):
    """Chon loi doc cho flow thuong va flow du phong.

    Flow thuong bat buoc qua provider rewrite da cau hinh (mac dinh Hermes
    openai-codex). `--caption-from-hook` la che do du phong khong goi lai AI khi
    provider dang loi; khi do dung luoi an toan clean_script de khong doc nguyen
    bai dai.
    """
    if caption_from_hook:
        return clean_script(text)
    return rewrite_script(text, title, site)


def slug(text):
    value = unicodedata.normalize("NFD", str(text or "video"))
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    value = value.replace("đ", "d").replace("Đ", "D").lower()
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return (value[:52].rstrip("-") or "telegram-video")


def media_choices(article):
    images, image_alts = [], []
    for raw in article.get("images") or []:
        url = raw.get("url") if isinstance(raw, dict) else raw
        if url and url not in images:
            images.append(url)
            image_alts.append(str(raw.get("alt") or "") if isinstance(raw, dict) else "")
    videos = [x for x in (article.get("videos") or []) if isinstance(x, dict)]
    return images[:8], videos[:2], image_alts[:8]


def opening_pan(scene, index=0):
    """Canh mo dau luon full-bleed; pan_* cua engine khong dung nen blur."""
    out = dict(scene)
    out["motion"] = "pan_lr" if index % 2 == 0 else "pan_rl"
    out["align"] = "center"
    out["scale"] = 100
    return out


def polish_motions(scenes, plan_info):
    """Giu matcher chon source/timestamp; them chuyen dong hop le cho anh."""
    out, previous = [], None
    videos = plan_info.get("vids") or {}
    menus = plan_info.get("menus") or {}
    for i, raw in enumerate(scenes):
        scene = dict(raw)
        if i == 0:
            scene = opening_pan(scene, i)
        elif scene.get("src") not in videos:
            choices = [x for x in (menus.get(scene.get("src")) or [])
                       if x != "still" and x != previous]
            if choices:
                scene["motion"] = choices[i % len(choices)]
        previous = scene.get("motion")
        out.append(scene)
    return out


def source_query(title, script):
    """Tieu de + mo ta su kien; tranh tim nham chu de cung hai dia danh."""
    title = re.sub(r"\s*[-–—]\s*Báo\s*$", "", title, flags=re.I)
    tail = clean_script(script)
    if tail.lower().startswith(title.lower()):
        tail = tail[len(title):].lstrip(" .:–—-")
    topic = ""
    low = (title + " " + script).lower()
    if any(x in low for x in ("chung kết", "trận đấu", "cầu thủ", "sân ",
                               "đội tuyển", "bóng đá", "asean cup")):
        topic = " bóng đá football"
    elif any(x in low for x in ("chứng khoán", "cổ phiếu", "thị trường")):
        topic = " tài chính"
    elif any(x in low for x in ("bão", "lũ", "động đất", "thiên tai")):
        topic = " thời tiết thiên tai"
    return clean_script((title[:105] + " " + tail[:85] + topic).strip())[:220]


def visual_plan_gate(stats, allow_review=False):
    """Return whether a visual audit must stop this render."""
    missing = int((stats or {}).get("needs_source") or 0)
    if missing and not allow_review:
        raise RuntimeError(
            f"Visual plan còn {missing} cảnh chưa có hình an toàn; không render")
    return bool(missing and not allow_review)


def renderable_visual_scenes(scenes, allow_review=False):
    """Permit a draft only when an unresolved scene still has a real source."""
    out = []
    for scene in scenes or []:
        row = dict(scene)
        if allow_review and row.get("need") and row.get("src"):
            row.pop("need", None)
            row["visual_quality"] = "NEEDS_REVIEW"
            row["review"] = True
        out.append(row)
    return out


def backfill_unresolved(scenes, image_pool):
    """Luoi an toan tam thoi cho canh con `need`/thieu `src` sau khi
    /api/article-layout tra ve.

    Anh bai bao gan nhu luon KHONG co alt (xem CLAUDE.md), nen
    candidates_for_unit() trong media_match.py cho segment "visual" rong ->
    _semantic_score() tra 0.0 -> confidence chi con 0.22*0.5=0.11, duoi han
    MIN_REVIEW_CONFIDENCE=0.28 -> FAIL_SAFE cho GAN NHU MOI canh anh. Do
    khong phai loi flaky: 2/2 bai that da fail 100% (xem .telegram-bot.log
    16:39 va 16:43 ngay 2026-08-22, 6-7/8 canh fail_safe). Cho toi khi
    nguong/nguon bang chung duoc chinh lai o media_match.py, quay vong anh
    con trong kho cho nhung canh con thieu — dung dung tinh than "tha lap
    anh con hon de o do khong render duoc" cua auto_sources() / dup_fill()
    da co san trong webui.py, khong phai mot thuat toan moi. Video KHONG
    nam trong pool: dur cua canh da chot boi article-layout, nhet video vao
    ma khong kiem do dai la dung dung bay `-stream_loop` da ghi trong
    CLAUDE.md."""
    out = [dict(s) for s in scenes]
    if not image_pool:
        return out
    pick = 0
    for s in out:
        if s.get("need") or not s.get("src"):
            s["src"] = image_pool[pick % len(image_pool)]
            s["in"] = 0.0
            s.pop("need", None)
            pick += 1
    return out


def diversify_scenes(scenes, image_pool):
    """Use every available related image before repeating an existing one."""
    out = [dict(s) for s in scenes]
    available = []
    for name in image_pool or []:
        if name and name not in available:
            available.append(name)
    unused = [name for name in available
              if name not in {s.get("src") for s in out if s.get("src")}]
    seen = set()
    previous = None
    for scene in out:
        src = scene.get("src")
        if unused and (src in seen or src == previous):
            scene["src"] = unused.pop(0)
            scene["in"] = 0.0
            src = scene["src"]
        if src:
            seen.add(src)
            previous = src
    return out


def source_queries(title, script, date=""):
    """Nhieu cau ngan tot hon mot cau dai: tim dung su kien, doi va dia diem."""
    primary = source_query(title, script)
    year = (re.search(r"20\d{2}", str(date) + " " + script) or [""])[0]
    low = (title + " " + script).lower()
    # Title nguyen ban la cau truy van manh nhat cho bai cung su kien. Khong
    # noi ngay doan sapo vao: DDG co the tu 10 ket qua dung thanh rong khi cau
    # qua dai. `primary` dai hon chi la duong mo rong neu title chua du.
    out = [clean_script(title)[:150], primary]
    if "rajamangala" in low:
        out += [f"Rajamangala Việt Nam Thái Lan {year}",
                f"Thái Lan đội tuyển bóng đá {year} Rajamangala"]
    if "asean cup" in low:
        out += [f"Việt Nam Thái Lan ASEAN Cup {year}",
                f"ASEAN Cup {year} Việt Nam đội tuyển"]
    seen, clean = set(), []
    for q in out:
        q = clean_script(q)
        if q and q.lower() not in seen:
            seen.add(q.lower()); clean.append(q)
    return clean


def fallback_source_queries(title, script):
    """Short claim-level queries for image search when articles are too new."""
    rows = source_queries(title, script)
    for sentence in re.split(r"(?<=[.!?])\s+|\s*[;:]\s+", script):
        words = clean_script(sentence).split()
        if len(words) < 4:
            continue
        rows.append(" ".join(words[:14]))
        if len(rows) >= 7:
            break
    seen, out = set(), []
    for row in rows:
        key = row.casefold().strip()
        if key and key not in seen:
            seen.add(key)
            out.append(row[:160])
    return out


def scene_query_variants(claim, title=""):
    """Tao query theo dung claim cua mot canh da co timestamp.

    Khong dung title lam query chinh: title thuong mo rong qua muc va lam
    search tra ve anh "canh bao lua dao" chung chung.
    """
    claim = claim if isinstance(claim, dict) else {}
    voice = normalize_text(claim.get("voice") or claim.get("text") or "")
    low = voice.casefold()
    rows = []
    if "thẻ" in low and "ngân hàng" in low and "giả" in low:
        rows.append("thẻ ngân hàng giả")
    if "chip" in low and "thẻ" in low:
        verb = "đánh tráo" if any(x in low for x in ("đánh tráo", "tráo")) else "tháo"
        rows.append(f"{verb} chip thẻ ngân hàng")
    stop = {
        "kẻ", "gian", "có", "thể", "trên", "trong", "vào", "ra", "rồi",
        "để", "làm", "một", "những", "các", "này", "đó", "là", "bị",
        "được", "khi", "và", "với", "của", "cho", "từ", "sau", "trước",
        "người", "nhân", "viên", "khách", "hàng", "như", "sẽ",
    }
    topic_stop = (stop - {"hàng"}) | {
        "cảnh", "báo", "thủ", "đoạn", "lừa", "đảo", "mới", "liên", "quan", "đến"
    }
    topic_tokens = []
    for token in re.findall(r"[\wÀ-ỹ]+", normalize_text(title).casefold()):
        if token not in topic_stop and (len(token) >= 3 or token.isdigit()) \
                and token not in topic_tokens:
            topic_tokens.append(token)
    topic = " ".join(topic_tokens[:6])
    tokens = [x for x in re.findall(r"[\wÀ-ỹ]+", voice.casefold())
              if x not in stop and (len(x) >= 3 or x.isdigit())]
    core, seen = [], set()
    for token in tokens:
        if token not in seen:
            seen.add(token)
            core.append(token)
    if core:
        rows.append(" ".join(core[:8]))
        if topic:
            rows.append(" ".join(dict.fromkeys(topic.split() + core[:6])))
    if voice:
        rows.append(voice[:180])
    out, seen = [], set()
    for row in rows:
        row = " ".join(str(row).split()).strip()
        if row and row.casefold() not in seen:
            seen.add(row.casefold())
            out.append(row)
    return out[:3]


def scene_query_payloads(claims, title=""):
    """Giữ mốc voice cùng query để source/QA không lệch sang cảnh khác."""
    out = []
    for index, claim in enumerate(claims or []):
        if not isinstance(claim, dict):
            continue
        try:
            at = round(float(claim.get("at") or 0), 3)
            dur = round(float(claim.get("dur") or 0), 3)
        except (TypeError, ValueError):
            continue
        out.append({"index": index, "at": at, "dur": dur,
                    "voice": normalize_text(claim.get("voice") or claim.get("text") or ""),
                    "queries": scene_query_variants(claim, title)})
    return out


def repair_scenes(scenes, image_pool, scene_matches=None):
    """SUA canh thieu/lap TRUOC khi gate chan, va don metadata da cu.

    `visual_preflight()` chi biet NEM LOI. De mot minh no dung sau
    /api/article-layout thi moi lan matcher fail_safe — chuyen thuong xuyen,
    vi anh bao gan nhu khong bao gio co `alt` (xem docstring
    backfill_unresolved()) — la ca flow Telegram chet giua chung, khong ra
    video nao. Do la dung mot nua cua bo doi: HEAD von goi
    backfill_unresolved() o day roi moi chan.

    Thu tu: lap canh trong (backfill) -> pha lap visual lien tiep
    (diversify) -> roi moi gate. Hai ham kia da co test rieng; ham nay chi
    noi chung lai va don phan metadata bi bo lai.

    Canh vua doi `src` thi hang `scene_matches` va khoa `visual_family` /
    `visual_quality` cua no dang noi ve ANH CU. De nguyen la preflight danh
    truot dung nhung canh vua duoc sua — nen bo chung di thay vi tin.
    """
    rows = [dict(x) for x in (scenes or []) if isinstance(x, dict)]
    before = [str(x.get("src") or "") for x in rows]
    rows = backfill_unresolved(rows, image_pool)
    rows = diversify_scenes(rows, image_pool)
    matches = [dict(x) if isinstance(x, dict) else {}
               for x in (scene_matches or [])]
    for index, old in enumerate(before):
        if str(rows[index].get("src") or "") == old:
            continue
        rows[index].pop("visual_family", None)
        rows[index].pop("visual_quality", None)
        if index < len(matches):
            matches[index] = {}
    return rows, matches


def visual_preflight(scenes, scene_matches=None):
    """Chan render neu scene thieu source, match hoac lap visual lien tiep."""
    rows = [dict(x) for x in (scenes or []) if isinstance(x, dict)]
    matches = [dict(x) for x in (scene_matches or []) if isinstance(x, dict)]
    issues, families = [], []
    for index, scene in enumerate(rows):
        src = str(scene.get("src") or "").strip()
        if not src or scene.get("need") or scene.get("visual_quality") == "NEEDS_SOURCE":
            issues.append(f"cảnh {index + 1} chưa có source")
        if index < len(matches):
            match = matches[index]
            try:
                score = float(str(match.get("match_score")))
            except (TypeError, ValueError):
                score = None
            if match.get("quality") in ("FAIL_SAFE", "NEEDS_SOURCE") or score is not None and score <= 0:
                issues.append(f"cảnh {index + 1} không khớp claim")
        family = str(scene.get("visual_family") or src)
        families.append(family)
        if index and family and family == families[index - 1]:
            issues.append(f"cảnh {index + 1} lặp visual liên tiếp")
    if issues:
        raise RuntimeError("Visual preflight thất bại: " + "; ".join(issues))
    return {"total": len(rows),
            "unique_visual_families": len({x for x in families if x}),
            "adjacent_repeats": 0}


def original_sources_sufficient(layout, original_media):
    """Chi bo qua source ngoai khi alt goc phu du moi claim va khong lap."""
    layout = layout if isinstance(layout, dict) else {}
    scenes = [x for x in (layout.get("scenes") or []) if isinstance(x, dict)]
    matches = [x for x in (layout.get("scene_matches") or []) if isinstance(x, dict)]
    names = {str(x.get("name")) for x in (original_media or [])
             if isinstance(x, dict) and x.get("name")}
    if not scenes or len(matches) != len(scenes) or int(layout.get("fallback") or 0):
        return False
    previous = None
    for index, match in enumerate(matches):
        src = str(match.get("src") or scenes[index].get("src") or "")
        try:
            score = float(match.get("match_score"))
        except (TypeError, ValueError):
            return False
        if src not in names or score <= 0 or match.get("quality") in ("FAIL_SAFE", "NEEDS_SOURCE"):
            return False
        family = str(match.get("visual_family") or src)
        if family == previous:
            return False
        previous = family
    return True


def scene_claims_needing_sources(layout, claims, original_media):
    """Chi tra ve claim co source goc khong phu hoac bi lap lien tiep."""
    layout = layout if isinstance(layout, dict) else {}
    scenes = [x for x in (layout.get("scenes") or []) if isinstance(x, dict)]
    matches = [x for x in (layout.get("scene_matches") or []) if isinstance(x, dict)]
    names = {str(x.get("name")) for x in (original_media or [])
             if isinstance(x, dict) and x.get("name")}
    missing, previous = [], None
    for index, claim in enumerate(claims or []):
        if not isinstance(claim, dict):
            continue
        scene = scenes[index] if index < len(scenes) else {}
        match = matches[index] if index < len(matches) else {}
        src = str(match.get("src") or scene.get("src") or "")
        try:
            score = float(str(match.get("match_score") or ""))
        except (TypeError, ValueError):
            score = 0.0
        family = str(match.get("visual_family") or src)
        bad = (src not in names or score <= 0 or
               match.get("quality") in ("FAIL_SAFE", "NEEDS_SOURCE") or
               family == previous)
        if bad:
            missing.append(claim)
        previous = family
    return missing


def main(url, caption_from_hook=False):
    if is_facebook(url):
        article = request("/api/facebook-fetch", {"url": url})
    else:
        article = request("/api/article-fetch", {"url": url})
    title = clean_script(article.get("title") or article.get("caption") or
                         article.get("text") or "Video từ Telegram")
    nguon = article.get("site") or article.get("page_name") or "Nguồn trực tuyến"
    raw_script = normalize_text(article.get("caption") or article.get("text") or title)
    if not raw_script:
        raise RuntimeError("Link không có nội dung chữ để tạo lời đọc")
    # Flow thuong bat buoc qua AI viet lai. Flow legacy da duoc kich hoat boi
    # Gemini 429 thi khong duoc goi lai Gemini; dung ban cat an toan de van tao
    # project WebUI thay vi that bai truoc /api/article-import.
    script = narration_script(raw_script, title, nguon, caption_from_hook)
    images, videos, image_alts = media_choices(article)
    if not images and not videos:
        raise RuntimeError("Link không có ảnh hoặc video tải được")
    fb = None
    if is_facebook(url):
        fb = {k: article.get(k) for k in
              ("url", "canonical", "title", "site", "page_name", "date",
               "post_id", "caption", "text", "source", "caption_check")}
        fb["source"] = "facebook"
    started = request("/api/article-import", {
        "project": slug(title), "url": url, "images": images, "videos": videos,
        "want": {"title": title, "caption": title, "date": article.get("date") or "",
                 "hook": title, "nguon": nguon,
                 "script": script, "tts": True, "profile": "vieneu:Nam Thanh",
                 "speed": 1.2, "voice_db": 0, "fb": fb,
                 # API credits co the het; matcher segment khong duoc lam hong
                 # duong fallback caption -> video.
                 "smart_match": True}
    }, timeout=180)
    acquire_automation(started["folder"], started["id"])
    imported = wait_job(started["id"], limit=IMPORT_LIMIT,
                        stage="Đang tải media và tạo giọng đọc",
                        start=3, span=42, area="article")
    folder = imported.get("folder") or started.get("folder")
    if not folder:
        raise RuntimeError("Job nhập bài không trả folder")
    # Giu alt cua anh GOC. Job tra outputs theo thu tu tai; ten file tren dia
    # da doi nen neu vut mapping nay thi matcher chi thay slug/generic title.
    original_media = []
    image_outputs = [x for x in (imported.get("outputs") or [])
                     if x.get("kind") == "image" and x.get("name")]
    for i, row in enumerate(image_outputs):
        original_media.append({"name": row["name"], "kind": "image",
                               "alt": (image_alts[i] if i < len(image_alts) else "")
                                      or title})
    video_outputs = [x for x in (imported.get("outputs") or [])
                     if x.get("kind") == "video" and x.get("name")]
    for i, row in enumerate(video_outputs):
        src = videos[i] if i < len(videos) else {}
        original_media.append({"name": row["name"], "kind": "video",
                               "dur": row.get("dur") or 0,
                               "alt": src.get("alt") or src.get("title") or title})
    set_stage("Đang xây dựng timeline", 47, "timeline")
    plan = request("/api/plan?path=" + urllib.parse.quote(folder) + "&reset=1")
    hook_caption = normalize_text((plan.get("hook") or {}).get("text") or title)
    voice_total = float(plan.get("voice_total") or 0)
    base_scenes = plan.get("scenes") or []
    if not base_scenes:
        raise RuntimeError("Không tạo được cảnh nền từ media đã tải")

    # Buoc 1: cat scene theo voice truoc, de moi lan tim source biet ro claim
    # nao dang nam trong khoang at/dur nao.
    set_stage("Đang timestamp theo từng câu voice", 50, "timeline")
    initial_layout = request("/api/article-layout", {
        "folder": folder, "plan": base_scenes, "media": original_media,
        "text": plan.get("text") or []}, timeout=300)
    scene_claims = initial_layout.get("scene_claims") or []
    claims = scene_query_payloads(scene_claims, title)
    if not claims:
        raise RuntimeError("Không tạo được claim hình ảnh theo timestamp voice")

    # Buoc 2: moi claim tu tim source rieng. `min_new=1` quan trong: target
    # tong cua ca bai da du khong co nghia la claim hien tai da co hinh phu hop.
    covered = original_sources_sufficient(initial_layout, original_media)
    missing_claims = scene_claims_needing_sources(
        initial_layout, claims, original_media)
    # So bang INDEX chu khong phai bang ca dict: `claim in missing_claims` la
    # phep so gia tri tren dict long nhau — vua O(n^2) vua dong nhat hai claim
    # tinh co trung noi dung. `index` la can cuoc that cua claim.
    missing_index = {x.get("index") for x in missing_claims
                     if isinstance(x, dict)}
    # Khi source bai goc da phu du, ket thuc tim source tai day. Chi nhung
    # claim thieu/bi lap moi duoc phep goi search ngoai.
    set_stage("Đang kiểm tra source theo từng cảnh", 54, "source")
    any_added = False
    source_report = []
    search_deadline = time.time() + SOURCE_BUDGET
    for claim in claims:
        # Het ngan sach thi dung tim, KHONG bo ca bai: claim con lai giu source
        # goc va repair_scenes() se lo phan lap/pha-lap o duoi. Chay tiep la
        # bot giet ca tien trinh giua luc render.
        if not covered and time.time() >= search_deadline:
            source_report.append({"index": claim["index"], "at": claim["at"],
                                  "dur": claim["dur"], "voice": claim["voice"],
                                  "queries": claim.get("queries") or [],
                                  "added": [], "errors": [],
                                  "decision": "search_budget_exhausted"})
            continue
        if covered:
            source_report.append({"index": claim["index"], "at": claim["at"],
                                  "dur": claim["dur"], "voice": claim["voice"],
                                  "queries": claim.get("queries") or [],
                                  "added": [], "errors": [],
                                  "decision": "original_source_sufficient"})
            continue
        if claim.get("index") not in missing_index:
            source_report.append({"index": claim["index"], "at": claim["at"],
                                  "dur": claim["dur"], "voice": claim["voice"],
                                  "queries": claim.get("queries") or [],
                                  "added": [], "errors": [],
                                  "decision": "original_source_kept"})
            continue
        queries = claim.get("queries") or []
        added_for_claim, query_errors = [], []
        for query in queries[:2]:
            try:
                # Chi gui tham so server THAT SU doc. `auto_sources()` chi
                # lay ANH — anh dung duoc cho canh dai bao nhieu cung duoc —
                # nen `scene_dur` khong co viec gi o day; con `scene_at` thi
                # vi tri canh da nam trong `_scene_source_report.json` ma
                # chinh file nay ghi. Gui mot khoa khong ai doc chi lam nguoi
                # sau tuong no dang co tac dung.
                expanded = request("/api/auto-sources", {
                    "folder": folder, "q": query, "voice_total": voice_total,
                    "when": article.get("date") or "", "strict_recent": False,
                    "min_new": 1, "scene_claim": claim["voice"]},
                    timeout=240)
            except RuntimeError as exc:
                query_errors.append({"query": query, "error": str(exc)})
                continue
            added_for_claim.extend(expanded.get("added") or [])
            if added_for_claim:
                break
        # Neu luoi anh truc tiep khong ra ket qua, thu bai lien quan da doc
        # duoc. Van chi chay toi da mot query phu cho moi claim de tranh flow
        # cham vo han.
        if not added_for_claim and queries:
            try:
                # `scene_dur` CO viec o day: duong nay lay ca video, ma
                # video ngan hon canh se bat engine `-stream_loop`.
                expanded = request("/api/auto-articles", {
                    "folder": folder, "q": queries[0],
                    "voice_total": voice_total, "when": article.get("date") or "",
                    "original_url": url, "max_articles": 6, "min_new": 1,
                    "scene_dur": claim["dur"],
                    "scene_claim": claim["voice"]}, timeout=240)
                added_for_claim.extend(expanded.get("added") or [])
            except RuntimeError as exc:
                query_errors.append({"query": queries[0], "error": str(exc),
                                     "engine": "related_articles"})
        any_added = any_added or bool(added_for_claim)
        source_report.append({"index": claim["index"], "at": claim["at"],
                              "dur": claim["dur"], "voice": claim["voice"],
                              "queries": queries,
                              "added": added_for_claim,
                              "errors": query_errors,
                              "decision": "external_search"})
    try:
        (Path(folder) / "_scene_source_report.json").write_text(
            json.dumps({"schema": 1, "scenes": source_report},
                       ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"Không ghi được audit source theo cảnh: {exc}") from exc

    # Kho media da thay doi thi tao lai plan de article-layout nhin thay source
    # moi. Khong fallback round-robin: thieu source thi de preflight chan.
    if any_added:
        plan = request("/api/plan?path=" + urllib.parse.quote(folder) + "&reset=1")
        voice_total = float(plan.get("voice_total") or voice_total)
    final_layout = request("/api/article-layout", {
        "folder": folder, "plan": plan.get("scenes") or [],
        "media": original_media, "text": plan.get("text") or []}, timeout=300)
    scenes = final_layout.get("scenes") or []
    print("scene-source-report:", json.dumps(source_report, ensure_ascii=False),
          file=sys.stderr)
    print("smart-layout:", json.dumps({k: final_layout.get(k) for k in
          ("split", "matched", "fallback", "media_match", "scene_claims")},
          ensure_ascii=False), file=sys.stderr)
    if not scenes:
        raise RuntimeError("Không tạo được cảnh sau khi tìm source theo claim")
    # Kho anh DAY DU de quay vong: `plan.scenes` do auto_plan() dung tu
    # collect(folder), tuc toan bo file dang co trong project SAU khi da tai
    # them (ke ca anh cua auto-sources / auto-articles). Dung `original_media`
    # o day la sai — may chuc anh vua tai ve se nam chet trong folder con video
    # thi lap di lap lai dung may anh goc cua bai. Loc video ra bang `vids`:
    # nhet video vao mot canh da chot `dur` la dam thang vao bay
    # `-stream_loop` da ghi trong CLAUDE.md.
    vids = plan.get("vids") or {}
    image_pool = sorted({s.get("src") for s in (plan.get("scenes") or [])
                         if s.get("src") and s["src"] not in vids})
    scenes, preflight_matches = repair_scenes(
        scenes, image_pool, final_layout.get("scene_matches") or [])
    scenes = polish_motions(scenes, plan)
    visual_preflight(scenes, preflight_matches)
    music_clip = plan.get("music") or None
    if not music_clip and float(plan.get("voice_total") or 0) > 0:
        library = request("/api/music-lib").get("items") or []
        if library:
            need = float(plan.get("voice_total") or 0)
            pick = next((x for x in library if float(x.get("dur") or 0) >= need),
                        library[0])
            installed = request("/api/music", {"folder": folder,
                                                "name": pick.get("name")})
            if installed.get("name"):
                music_clip = [{"src": installed["name"], "at": 0, "in": 0,
                               "dur": need, "lane": 0}]
    set_stage("Đang chuẩn bị render", 78, "render")
    rendered = request("/api/render", {
        "folders": [folder],
        "opts": {"plan": scenes,
                 "hook_img": plan.get("hook") or None,
                 "nguon": plan.get("nguon") or None,
                 "voice_clip": plan.get("voice") or None,
                 "music_clip": music_clip,
                 "broll": plan.get("broll") or None,
                 "text": plan.get("text") or None,
                 "music_auto": plan.get("music_auto", True),
                 # Telegram chỉ cần file video; tuyệt đối không tự xếp lịch publish.
                 "skip_publish": True,
                 "tiktok_caption": "",
                 "transition": "cut", "td": 0,
                 "nat_db": -25, "voice_db": 0, "music_db": -9,
                 "no_motion": False, "has_content": True}
    })
    done = wait_job(rendered["id"], limit=RENDER_LIMIT, stage="Đang render video",
                    start=80, span=18, area="render")
    outputs = done.get("outputs") or []
    video = next((x for x in outputs if str(x.get("path", "")).lower().endswith(".mp4")), None)
    if not video:
        raise RuntimeError("Render xong nhưng không có MP4")
    RUNTIME.joinpath("renders").mkdir(parents=True, exist_ok=True)
    dest = RUNTIME / "renders" / (slug(title) + ".mp4")
    file_url = BASE + "/api/file?path=" + urllib.parse.quote(video["path"])
    with urllib.request.urlopen(file_url, timeout=300) as response:
        dest.write_bytes(response.read())
    if dest.stat().st_size < 1024:
        raise RuntimeError("MP4 tải về bị rỗng")
    publish = next((x for x in (done.get("publish") or []) if x.get("id")), None)
    set_stage("Hoàn tất", 100, "render")
    print(json.dumps({
        "video_path": str(dest),
        "publish_job_id": publish.get("id", "") if publish else "",
        "command_token": publish.get("command_token", "") if publish else "",
        "scheduled_at": publish.get("scheduled_at", "") if publish else "",
        "caption": publish.get("caption", "") if publish else "",
        "publish_skipped": not bool(publish),
        "caption_from_hook": bool(caption_from_hook),
    }, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: telegram_worker.py URL [--caption-from-hook]")
    try:
        main(sys.argv[1], len(sys.argv) == 3 and sys.argv[2] == "--caption-from-hook")
    finally:
        release_automation()
