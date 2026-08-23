#!/usr/bin/env python3
"""One URL -> rendered MP4 through the running make_tiktok WebUI."""

import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path


BASE = "http://127.0.0.1:8799"
RUNTIME = Path.home() / "Library" / "Application Support" / "make_tiktok"


def request(path, data=None, timeout=120):
    body = None
    headers = {}
    if data is not None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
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


# Tong tran cua moi lan goi wait_job() trong file nay (1800 nhap bai + 3600
# render, cong them auto-sources/tai file) phai nam duoi WORKER_TIMEOUT ben
# telegram_bot.py — do la tran subprocess boc ngoai CA tien trinh nay. Doi so
# o day thi phai cong lai va sua WORKER_TIMEOUT cho khop, khong thi bot giet
# tien trinh nay giua luc webui van con render, mat trang ket qua.
def wait_job(job_id, limit=1800):
    end = time.time() + limit
    while time.time() < end:
        job = request("/api/job?id=" + urllib.parse.quote(job_id), timeout=30)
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
    KHONG cat cut giua cau nhu clean_script(). Loi (thieu khoa, het han
    muc API) thi tra None de main() lui ve duong cu, khong lam hong ca job
    chi vi buoc lam dep nay."""
    try:
        out = request("/api/article-rewrite",
                      {"text": text, "title": title, "site": site,
                       "kind": "script"}, timeout=90)
    except Exception as exc:
        print("ai-rewrite warning:", exc, file=sys.stderr)
        return None
    rewritten = normalize_text(out.get("text") or "")
    return rewritten or None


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


def main(url):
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
    # Than bai day du di qua AI viet lai truoc de goi gon thanh loi doc tu
    # nhien 60-90s. AI khong chay duoc (thieu khoa, het han muc OpenAI) thi
    # KHONG cat — doc toan bo noi dung goc da lam sach, video se dai theo
    # dung do dai bai thay vi mat thong tin.
    script = rewrite_script(raw_script, title, nguon) or raw_script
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
    imported = wait_job(started["id"])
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
    plan = request("/api/plan?path=" + urllib.parse.quote(folder) + "&reset=1")
    voice_total = float(plan.get("voice_total") or 0)
    try:
        any_added = False
        for query in source_queries(title, script, article.get("date") or ""):
            expanded = request("/api/auto-articles", {
                "folder": folder, "q": query, "voice_total": voice_total,
                "when": article.get("date") or "", "original_url": url,
                "max_articles": 10},
                timeout=240)
            any_added = any_added or bool(expanded.get("added"))
            if int(expanded.get("total") or 0) >= int(expanded.get("target") or 1):
                break
        if any_added:
            plan = request("/api/plan?path=" + urllib.parse.quote(folder) + "&reset=1")
            voice_total = float(plan.get("voice_total") or voice_total)
    except Exception as exc:
        print("auto-source warning:", exc, file=sys.stderr)
    base_scenes = plan.get("scenes") or []
    layout = request("/api/article-layout", {
        "folder": folder, "plan": base_scenes, "media": original_media,
        "text": plan.get("text") or []}, timeout=300)
    scenes = layout.get("scenes") or []
    print("smart-layout:", json.dumps({k: layout.get(k) for k in
          ("split", "matched", "fallback", "media_match")},
          ensure_ascii=False), file=sys.stderr)
    if not scenes:
        raise RuntimeError("Không tạo được cảnh từ media đã tải")
    # Pool phai la TOAN BO anh dang co trong kho, khong chi 2 anh goc cua bai
    # (xem docstring backfill_unresolved()) — truoc day dung `original_media`
    # o day, nen khi matcher fail_safe hang loat thi may chuc anh auto-articles
    # vua tai ve nam chet trong folder, video ra chi lap di lap lai dung 2 anh
    # goc. base_scenes duoc auto_plan() dung tu collect(folder), tuc TOAN BO
    # file dang co trong project sau khi da tai them (ke ca cua auto-articles
    # o tren), nen loc video ra khoi do (`vids` chi co khoa cho video) la ra
    # dung danh sach anh day du de quay vong.
    vids = plan.get("vids") or {}
    image_pool = sorted({s.get("src") for s in base_scenes
                         if s.get("src") and s["src"] not in vids})
    scenes = backfill_unresolved(scenes, image_pool)
    unresolved = sum(1 for x in scenes if x.get("need") or not x.get("src"))
    if unresolved:
        raise RuntimeError(f"Phối cảnh thông minh còn {unresolved} cảnh chưa đủ tin cậy; không render cho có")
    scenes = polish_motions(scenes, plan)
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
                 "transition": "cut", "td": 0,
                 "nat_db": -25, "voice_db": 0, "music_db": -9,
                 "no_motion": False, "has_content": True}
    })
    done = wait_job(rendered["id"], limit=3600)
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
    print(dest)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: telegram_worker.py URL")
    main(sys.argv[1])
