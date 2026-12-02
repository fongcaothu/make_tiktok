#!/usr/bin/env python3
"""image_relevance.py — hỏi vision model xem ảnh có ĐÚNG cảnh đang cần không.

Vấn đề: mọi cổng lọc ảnh trong `auto_sources()` (webui.py) chỉ đọc TIÊU ĐỀ
và URL của kết quả tìm kiếm, không nhìn vào ảnh. Tiêu đề ảnh DuckDuckGo
thường rỗng hoặc một hai từ — và `media_topic_ok()` / `SS.accept()` còn cố ý
bỏ qua cổng chủ đề khi text ngắn dưới 3 từ. Ảnh chẳng liên quan lọt vào
timeline là hệ quả tất yếu của việc đó, không phải lỗi lẻ.

Module này là cổng CUỐI: chạy sau khi ảnh đã tải về, chấm 0-100 xem tấm ảnh
có minh hoạ đúng CÂU LỜI ĐỌC của cảnh không, và chỉ ảnh >= REL_MIN mới được
vào kho Source.

Đường gọi: CLI `hermes -z "<prompt>" -t vision`. Không dùng `hermes proxy`
(vốn là cầu OpenAI-compatible tiện hơn) vì proxy chỉ phục vụ upstream `nous`
và `xai`, còn tài khoản đang đăng nhập trên máy này là `openai-codex`.
hermes đọc ảnh THEO ĐƯỜNG DẪN, nên không cần base64 như
`video_understand.describe_frames()`.

Gọi theo LÔ, không phải mỗi ảnh một lần: một lần gọi mất ~15-20 giây bất kể
số ảnh, nên 6 ảnh một lô rẻ hơn 6 lần gọi gấp sáu.

Không có hermes / hermes lỗi -> trả `None`. Người gọi PHẢI hiểu `None` là
"chưa kiểm được" và báo ra, KHÔNG được lặng lẽ nhận bừa.

Chạy độc lập:
    python3 files/automation/image_relevance.py "<câu lời đọc>" <ảnh...>
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

# Ngưỡng nhận ảnh. 60 = "ảnh thể hiện đúng chủ thể/sự việc của câu lời đọc".
# Dưới đó thường là ảnh đúng chủ đề chung nhưng sai cảnh (vd câu đang nói về
# vụ va chạm mà ảnh là chân dung một lãnh đạo ngành).
REL_MIN = 60

# Một lô bao nhiêu ảnh. Nhiều hơn thì model bắt đầu lẫn thứ tự ảnh.
BATCH = 6

# hermes tự khởi động, nạp toolset rồi mới gọi model — đo được ~17s cho lô
# 2 ảnh. Cho rộng tay để lô 6 ảnh trên mạng chậm không bị cắt oan.
TIMEOUT = 240

CACHE = (Path.home() / "Library" / "Caches" if sys.platform == "darwin"
         else Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
         ) / "make_tiktok" / "imgrel"
_LOCK = threading.Lock()
_HAVE = None


def available():
    """Có gọi được hermes vision không. Nhớ trong phiên, không dò lại."""
    global _HAVE
    if _HAVE is None:
        _HAVE = bool(shutil.which("hermes"))
    return _HAVE


def _key(path, claim):
    """Khoá cache = nội dung ảnh + câu lời đọc.

    Phải có cả hai: cùng một tấm ảnh là đạt cho cảnh này mà trượt ở cảnh kia,
    nên cache chỉ theo sha256 ảnh sẽ trả lời sai cho cảnh sau.
    """
    h = hashlib.sha256()
    try:
        h.update(Path(path).read_bytes())
    except OSError:
        return None
    h.update(b"\x00")
    h.update(" ".join(str(claim or "").split()).lower().encode("utf-8"))
    return h.hexdigest()


def _cache_get(key):
    if not key:
        return None
    try:
        return json.loads((CACHE / (key + ".json")).read_text("utf-8"))
    except (OSError, ValueError):
        return None


def _cache_put(key, val):
    if not key:
        return
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        (CACHE / (key + ".json")).write_text(
            json.dumps(val, ensure_ascii=False), "utf-8")
    except OSError:
        pass


def _strip_fence(raw):
    """Bóc ```json ... ``` và chữ thừa quanh JSON. Giống video_understand."""
    t = str(raw or "").strip()
    m = re.search(r"```(?:json)?\s*(.+?)\s*```", t, re.S)
    if m:
        t = m.group(1).strip()
    if not t.startswith("["):
        i, j = t.find("["), t.rfind("]")
        if i >= 0 and j > i:
            t = t[i:j + 1]
    return t


def _prompt(paths, claim, shot=None):
    lines = [
        "Bạn đang duyệt ảnh minh hoạ cho MỘT cảnh của video tin tức.",
        "",
        f'Câu lời đọc của cảnh: "{" ".join(str(claim or "").split())}"',
    ]
    subject = (shot or {}).get("subject") if isinstance(shot, dict) else None
    if subject:
        lines.append(f"Cảnh cần thấy: {subject}")
    forbid = (shot or {}).get("forbid") if isinstance(shot, dict) else None
    if forbid:
        lines.append("Tránh: " + ", ".join(str(x) for x in forbid[:8]))
    lines += [
        "",
        "Chấm mỗi ảnh 0-100 theo mức nó MINH HOẠ ĐÚNG câu lời đọc trên:",
        "  90-100 đúng sự việc/chủ thể câu đang nói",
        "  60-89  đúng chủ đề và dùng được cho cảnh này",
        "  30-59  đúng chủ đề chung nhưng sai cảnh",
        "  0-29   không liên quan",
        "Cho 0 với: ảnh minh hoạ chung chung, clipart, tranh vẽ, meme,",
        "ảnh chụp màn hình chữ, ảnh stock dàn dựng, chân dung sai người.",
        "",
    ]
    for i, p in enumerate(paths):
        lines.append(f"Ảnh {i}: {Path(p).resolve()}")
    lines += [
        "",
        'Trả về DUY NHẤT JSON, không giải thích ngoài JSON:',
        '[{"i":0,"score":0,"why":"..."}]',
    ]
    return "\n".join(lines)


def _ask(paths, claim, shot=None, timeout=TIMEOUT):
    """Một lần gọi hermes cho một lô. Trả list dict, hoặc None nếu hỏng."""
    try:
        r = subprocess.run(
            ["hermes", "-z", _prompt(paths, claim, shot), "-t", "vision"],
            capture_output=True, text=True, timeout=timeout,
            cwd=str(Path.home()))
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    try:
        d = json.loads(_strip_fence(r.stdout))
    except ValueError:
        return None
    if not isinstance(d, list):
        return None
    out = [None] * len(paths)
    for row in d:
        if not isinstance(row, dict):
            continue
        try:
            i = int(row.get("i"))
            score = int(float(row.get("score")))
        except (TypeError, ValueError):
            continue
        if 0 <= i < len(paths):
            out[i] = {"score": max(0, min(100, score)),
                      "why": " ".join(str(row.get("why") or "").split())[:200]}
    return out


def score_batch(paths, claim, shot=None, on_log=None):
    """Chấm một lô ảnh. Trả list cùng độ dài `paths`.

    Mỗi phần tử: `{"score": int, "why": str}`, hoặc `None` khi KHÔNG kiểm
    được (thiếu hermes, gọi lỗi, model bỏ sót ảnh đó). `None` không phải là
    "trượt" — người gọi tự quyết, nhưng phải báo ra chứ đừng nhận im lặng.
    """
    say = on_log or (lambda *_: None)
    paths = list(paths or [])
    if not paths:
        return []
    out = [None] * len(paths)
    todo = []
    for i, p in enumerate(paths):
        key = _key(p, claim)
        hit = _cache_get(key)
        if hit is not None:
            out[i] = hit
        else:
            todo.append((i, p, key))
    if not todo:
        return out
    if not available():
        say("khong tim thay hermes — bo qua cong loc anh")
        return out
    for s in range(0, len(todo), BATCH):
        chunk = todo[s:s + BATCH]
        say(f"hoi vision {len(chunk)} anh...")
        got = _ask([p for _, p, _ in chunk], claim, shot)
        if got is None:
            say("hermes vision khong tra loi duoc")
            continue
        for (i, _, key), val in zip(chunk, got):
            if val is None:
                continue
            out[i] = val
            _cache_put(key, val)
    return out


def keep(verdict, threshold=REL_MIN):
    """Ảnh này có được nhận không. Chưa kiểm được (`None`) thì cho qua —
    cổng này là CỘNG THÊM, không được biến sự cố hermes thành timeline rỗng."""
    if not verdict:
        return True
    return int(verdict.get("score") or 0) >= threshold


def main(argv):
    if len(argv) < 3:
        print(__doc__.strip().splitlines()[-1])
        return 2
    claim, paths = argv[1], argv[2:]
    for p, v in zip(paths, score_batch(paths, claim,
                                       on_log=lambda m: print("..", m))):
        if v is None:
            print(f"?    {p}  (khong kiem duoc)")
        else:
            print(f"{v['score']:>3}  {p}  {v['why']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
