#!/usr/bin/env python3
"""logo_check.py — phát hiện logo/watermark lạ trong ảnh nguồn bài báo.

Vấn đề: ảnh minh hoạ tải từ bài báo đôi khi đã bị trang gốc đóng sẵn logo
của một thương hiệu/trang khác (vd "VIETNAM BUSINESS INSIDER MẠNG XÃ HỘI"
nằm chình giữa ảnh). Những ảnh này lọt vào timeline thì video mang logo của
đối thủ. Module này chạy sau khi tải ảnh, dán nhãn `suspect` cho ảnh nghi
vấn để webui chuyển vào `_logo_suspect/` (thư mục "_" nên collect() không
quét làm cảnh).

Cơ chế: OCR bằng Vision của macOS qua `logo_ocr.swift` (biên dịch một lần,
cache như cutout.swift), rồi chấm điểm theo:
  - cụm từ đặc trưng của logo trang báo/kenh (MẠNG XÃ HỘI, BUSINESS,
    INSIDER, FANPAGE, CHANNEL, NEWS...), có trọng số
  - kích thước khối chữ (logo thường to, chiếm nhiều diện tích)
  - vị trí (giữa ảnh hoặc góc — nơi hay đóng logo)

Ngưỡng:  score >= SUSPECT  -> ảnh nghi vấn (cách ly)
        score >= WEAK      -> cảnh báo nhẹ, vẫn dùng được
        còn lại            -> bình thường

Chạy độc lập:
    python3 files/logo_check.py <ảnh...>          # in verdict từng ảnh
    python3 files/logo_check.py --folder <folder> # quét cả folder (chỉ file
                                                  # gốc, không vào thư mục _*)
"""

import json
import os
import re
import subprocess
import sys
import threading
import unicodedata
from pathlib import Path

SWIFT_SRC = Path(__file__).resolve().parent / "logo_ocr.swift"
BINDIR = (Path.home() / "Library" / "Caches" if sys.platform == "darwin"
         else Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
         ) / "make_tiktok" / "bin"
_LOCK = threading.Lock()

# Ngưỡng điểm. Với ảnh lỗi thực tế: "VIETNAM/BUSINESS INSIDER/MẠNG XÃ HỘI"
# đạt ~6-8 điểm; biển hiệu cửa hàng "PHÚC LONG HOÀN KIẾM xin chào !" = 0.
SUSPECT = 4
WEAK = 2

# Cụm từ đặc trưng logo trang báo/kenh, chuẩn hoá (bỏ dấu, lowercase).
# (pattern, weight, nhãn hiển thị)
PATTERNS = [
    (r"mang xa hoi", 3, "mạng xã hội"),
    (r"business", 2, "business"),
    (r"insider", 2, "insider"),
    (r"fanpage|fan page", 2, "fanpage"),
    (r"channel", 2, "channel"),
    (r"official", 1, "official"),
    (r"theo doi|dang ky|subscribe", 2, "theo dõi/đăng ký"),
    (r"www\.", 1, "www"),
    (r"\.com|\.vn\b", 1, "tên miền"),
    (r"bao dien tu|trang chu", 2, "báo điện tử/trang chủ"),
    (r"\bnews\b", 1, "news"),
    (r"\btv\b", 1, "tv"),
    (r"\bpress\b|\bmedia\b", 1, "press/media"),
    (r"tieu diem|tin tuc 24h|24h", 1, "tin tức"),
    (r"like & share|like va share|chia se", 1, "like/share"),
    (r"©|®|copyright", 2, "©/®"),
    (r"ket noi|khac biet|danh rieng", 1, "khẩu hiệu"),
]

# Chuẩn hoá: bỏ dấu tiếng Việt + lowercase (giống media_match.terms()).
def norm(s):
    v = unicodedata.normalize("NFD", str(s or ""))
    v = "".join(c for c in v if unicodedata.category(c) != "Mn")
    return v.lower()


def _ocr_bin():
    """Đường dẫn bản dịch logo_ocr.swift, biên dịch lần đầu rồi cache."""
    if not SWIFT_SRC.is_file():
        return None
    st = SWIFT_SRC.stat()
    binp = BINDIR / f"logo_ocr-{st.st_size}-{int(st.st_mtime)}"
    with _LOCK:
        if binp.is_file() and os.access(binp, os.X_OK):
            return binp
        if not shutil_which("swiftc"):
            return None
        BINDIR.mkdir(parents=True, exist_ok=True)
        tmp = binp.with_name(binp.name + f".build{os.getpid()}")
        try:
            r = subprocess.run(["swiftc", "-O", str(SWIFT_SRC), "-o", str(tmp)],
                               capture_output=True, text=True, timeout=300)
            if r.returncode != 0 or not tmp.is_file():
                return None
            tmp.replace(binp)
        finally:
            tmp.unlink(missing_ok=True)
        for f in BINDIR.glob("logo_ocr-*"):
            if f != binp:
                f.unlink(missing_ok=True)
        return binp


def shutil_which(name):
    # tránh import shutil ở module (chỉ cần which)
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = Path(d) / name
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return None


def ocr_lines(path):
    """Chạy OCR -> list {text, conf, x, y, w, h} (toạ độ chuẩn hoá 0..1)."""
    binp = _ocr_bin()
    if not binp:
        return None                      # không có swiftc -> không kiểm tra được
    try:
        r = subprocess.run([str(binp), str(path)], capture_output=True,
                           text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    try:
        data = json.loads(r.stdout or "[]")
    except ValueError:
        return None
    return [d for d in data if isinstance(d, dict)]


def score_image(path, allow_terms=()):
    """Chấm điểm một ảnh -> (score, reasons, lines).

    `allow_terms`: các chuỗi được phép (vd tên báo gốc "kenh14") — dòng OCR
    nào chứa chúng thì bỏ qua, tránh chặn nhầm logo của chính nguồn bài.
    """
    lines = ocr_lines(path)
    if lines is None:
        return 0, ["không OCR được (thiếu swiftc?)"], []
    allow = [norm(a) for a in allow_terms if a]
    score = 0
    reasons = []
    for ln in lines:
        text = str(ln.get("text") or "")
        n = norm(text)
        if not n or float(ln.get("conf") or 0) < 0.3:
            continue
        if any(a and a in n for a in allow):
            continue
        hits = []
        for pat, w, label in PATTERNS:
            if re.search(pat, n):
                hits.append((w, label))
        if not hits:
            continue
        w_frac = float(ln.get("w") or 0)
        h_frac = float(ln.get("h") or 0)
        cx = float(ln.get("x") or 0) + w_frac / 2
        cy = float(ln.get("y") or 0) + h_frac / 2
        s = sum(w for w, _ in hits)
        # Logo thật thường TO (>= 25% chiều rộng ảnh) hoặc chiếm >= 2.5%
        # diện tích; chữ nhỏ trong ảnh nội dung thì không tính.
        big = w_frac >= 0.25 or (w_frac * h_frac) >= 0.025
        center = 0.35 <= cx <= 0.65 and 0.30 <= cy <= 0.70
        corner = (cx <= 0.18 or cx >= 0.82) and (cy <= 0.18 or cy >= 0.82)
        if big:
            s += 1
        if center or corner:
            s += 1
        if s >= 2:
            score += s
            reasons.append(f"{text[:40]} ({', '.join(l for _, l in hits)})")
    return score, reasons, lines


def verdict(path, allow_terms=()):
    """Trả về dict kết quả cho một ảnh."""
    score, reasons, lines = score_image(path, allow_terms)
    if score >= SUSPECT:
        v = "suspect"
    elif score >= WEAK:
        v = "weak"
    else:
        v = "ok"
    return {"path": str(path), "verdict": v, "score": score,
            "reasons": reasons, "n_lines": len(lines or [])}


def scan_folder(folder):
    """Quét toàn bộ ảnh gốc trong folder (không vào thư mục _*)."""
    out = []
    folder = Path(folder)
    if not folder.is_dir():
        return out
    for f in sorted(folder.iterdir()):
        if not f.is_file() or f.name.startswith(".") or f.name.startswith("_"):
            continue
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
            out.append(verdict(f))
    return out


# --------------------------------------------------------------------- CLI
def main():
    import argparse
    ap = argparse.ArgumentParser(description="Phát hiện logo/watermark lạ.")
    ap.add_argument("paths", nargs="*", help="ảnh hoặc folder cần kiểm tra")
    ap.add_argument("--folder", help="quét cả folder (ảnh gốc, bỏ thư mục _*)")
    ap.add_argument("--allow", action="append", default=[],
                    help="chuỗi được phép (tên báo gốc), lặp lại được")
    args = ap.parse_args()

    targets = list(args.paths)
    if args.folder:
        targets.append(args.folder)
    results = []
    for t in targets:
        p = Path(t)
        if p.is_dir():
            results += scan_folder(p)
        elif p.is_file():
            results.append(verdict(p, args.allow))
        else:
            print(f"! không tồn tại: {t}", file=sys.stderr)
    print(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
