#!/usr/bin/env python3
"""
source_finder.py — tim video NGUON GOC nam ben trong video doi thu.

Y tuong (da kiem chung tren video thuc te):
- Moi kenh tin TikTok deu lay 1 video goc, trich 1 doan hook 5-10s dua len
  dau (de hook-PNG + voice cua ho len), roi phat video goc (day du hoac cat
  cut) o giua/cuoi, xen b-roll/meme.
- He thong: phat hien doan HOOK (overlay tinh) -> cat bo; roi tim "nguon goc"
  = cum phan doan cung camera/cung ban ghi (fingerprint median + dHash), co
  them kiem tra LAP LAI khung hinh (hook = ban sao time-shift cua doan goc).
  Cuoi cung khau noi cac doan cung nguon -> source-original.mp4.

Chay:
    python3 files/source_finder.py "<video.mp4>" --out <thu-muc-xuat>
    python3 files/source_finder.py "https://...tiktok..." --out <dir>   (co yt-dlp)

Chi dung thu vien chuan + ffmpeg/ffprobe. Phan tinh toan nang (numpy) chay
sang venv qua source_find_worker.py, dung mo hinh subprocess nhu
find_pillow_python() cua webui.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".ts"}
REPEAT_MAX = 12           # dHash: 2 khung "cung noi dung" <= 12/64
FAMILY_MAX = 0.25         # _seg_dist: gop cum cung nguon <= 0.25
MIN_OVERLAY_SEC = 1.0     # overlay phai dung im toi thieu bay nhieu giay
HOOK_MAX_SEC = 15.0       # chi tim hook trong khoang nay
ANALYSIS_MAX_SEC = 600.0  # tran do dai video phan tich
DEFAULT_FPS = 2.0         # 2 khung/giay: du de bat overlay ngan + khớp repeat mịn


def _ff(cmd, timeout=600):
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True,
                            encoding="utf-8", errors="ignore")
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
    return proc.returncode, out or "", err or ""


def probe(path):
    code, out, _ = _ff(["ffprobe", "-v", "error", "-show_format",
                        "-show_streams", "-of", "json", str(path)], timeout=120)
    if code != 0:
        return {"duration": 0.0, "has_audio": False, "width": 0, "height": 0}
    try:
        d = json.loads(out)
    except ValueError:
        return {"duration": 0.0, "has_audio": False, "width": 0, "height": 0}
    streams = d.get("streams") or []
    try:
        dur = float((d.get("format") or {}).get("duration") or 0)
    except (TypeError, ValueError):
        dur = 0.0
    vid = next((s for s in streams if s.get("codec_type") == "video"), {})
    return {"duration": dur,
            "has_audio": any(s.get("codec_type") == "audio" for s in streams),
            "width": int(vid.get("width") or 0),
            "height": int(vid.get("height") or 0)}


def scene_bounds(video, dur, threshold=0.06):
    """Ranh gioi doan theo diem DOI CANH (nguong thap de khong bo sot cat
    mem). Phan man qua cung khong sao — cum nguon goc se gom lai bang
    fingerprint; con gop nham hai nguon vao mot doan thi median bi tron, la
    loi khong the sua o buoc sau."""
    _, _, err = _ff(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(video),
         "-vf", f"select='gt(scene,{threshold})',showinfo",
         "-an", "-f", "null", "-"])
    cuts = []
    for m in __import__("re").finditer(r"pts_time:([\d.]+)", err or ""):
        try:
            t = float(m.group(1))
        except ValueError:
            continue
        if 0 < t < dur:
            cuts.append(t)
    pts = sorted({0.0, dur, *(round(t, 3) for t in cuts)})
    return [(a, b) for a, b in zip(pts, pts[1:]) if b - a >= 0.4]


def find_numpy_python():
    """Python co numpy (venv VieNeu dau tien) — chay source_find_worker."""
    root = Path(__file__).resolve().parents[2] / ".vieneu-v3-turbo"
    cands = [root / "src" / ".venv" / "bin" / "python", Path(sys.executable)]
    for c in cands:
        if c.is_file() and subprocess.run(
                [str(c), "-c", "import numpy"], capture_output=True,
                text=True).returncode == 0:
            return c
    return None


def hamming(a, b):
    return bin(a ^ b).count("1")


def run_worker(video, bounds, overlay_max):
    """Goi source_find_worker.py (venv numpy). Tra dict."""
    py = find_numpy_python()
    if not py:
        raise RuntimeError("Khong tim thay python co numpy (venv VieNeu).")
    worker = Path(__file__).resolve().parent / "source_find_worker.py"
    payload = json.dumps({"video": str(video), "fps": DEFAULT_FPS,
                          "bounds": bounds, "overlay_max": overlay_max})
    proc = subprocess.Popen([str(py), str(worker)],
                            stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True,
                            encoding="utf-8", errors="ignore")
    try:
        out, err = proc.communicate(input=payload, timeout=900)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError("worker loi: " + (err or out)[-300:])
    try:
        return json.loads(out)
    except ValueError:
        raise RuntimeError("worker tra ve khong phai JSON: " + (out or err)[-300:])


def detect_hook(worker, bounds, family_segments):
    """Khoang hook:
    1. overlay tinh duoc phat hien -> [0, disappear] (hook-PNG de len footage)
    2. khong co overlay -> doan dau cua NGUON GOC (chay lien tuc tu giay 0 cho
       toi khi gap insert/b-roll dau tien) — vi cac kenh thuong mo bang dung
       footage goc + overlay, khong phai bang b-roll.
    """
    ov = worker.get("overlay")
    if ov and ov.get("disappear", 0) - ov.get("appear", 0) >= MIN_OVERLAY_SEC:
        return {"start": 0.0, "end": round(ov["disappear"], 2),
                "reason": "overlay_tinh",
                "overlay": {k: ov[k] for k in ("x", "y", "w", "h")}}
    # chay lien tuc tu dau: cum cac doan trong source family, dung lai khi gap
    # doan khong thuoc family hoặc khong noi tiep
    fam = set(family_segments)
    end = 0.0
    for i, (a, b) in enumerate(bounds):
        if i in fam and abs(a - end) < 0.6:
            end = b
        elif i in fam and abs(a - end) >= 0.6 and end == 0.0:
            end = b                       # doan dau tien chinh la family
        else:
            break
    if end <= 0.2:
        end = min(bounds[0][1], HOOK_MAX_SEC)
    return {"start": 0.0, "end": round(min(end, HOOK_MAX_SEC), 2),
            "reason": "doan_dau_nguon_goc", "overlay": None}


def find_repeats(frames, hook_end, fps=DEFAULT_FPS):
    """Khung hook co xuat hien lai o phan sau khong (hook = ban sao time-shift)?

    Tra ve (anchors, runs): anchors = [(t_hook, t_later), ...] cac khung khop
    tung phan; runs = cac doan lien tuc khop [t0, t1] (giay, ben phai).
    """
    if not frames:
        return [], []
    n = len(frames)
    hook_frames = [f for f in frames if f["t"] <= hook_end]
    later = [f for f in frames if f["t"] > hook_end + 0.5]
    if not later:
        return [], []
    anchors = []
    for hf in hook_frames:
        best_d, best_t = REPEAT_MAX + 1, None
        for lf in later:
            d = min(hamming(hf["hash_center"], lf["hash_center"]),
                    hamming(hf["hash_top"], lf["hash_top"]))
            if d < best_d:
                best_d, best_t = d, lf["t"]
        if best_t is not None:
            anchors.append((hf["t"], best_t))
    # gom thanh cac run lien tuc ben phai (cung buoc thoi gian)
    runs = []
    if anchors:
        anchors.sort()
        cur = [anchors[0]]
        for a, b in anchors[1:]:
            if (a - cur[-1][0] <= 1.6 / fps) and (b - cur[-1][1] <= 1.6 / fps) \
                    and (b - cur[-1][1] >= -1.6 / fps):
                cur.append((a, b))
            else:
                runs.append(cur)
                cur = [(a, b)]                 # cum moi: giu tuple, KHONG [a]
        runs.append(cur)
    # cur co the con [float] neu cum cuoi bi ngat giua chang — loai hang rong
    runs = [r for r in runs if all(isinstance(t, tuple) for t in r)]
    runs = [(r[0][1], r[-1][1]) for r in runs if len(r) >= 2]
    return anchors, runs


def remove_hook_from_runs(runs, hook, min_keep=0.4):
    """Tru khoang hook doi thu khoi cac run footage goc.

    `detect_hook()` da ket luan khoang nao la hook thi khoang do khong duoc
    quay lai timeline, ke ca fingerprint chi tim thay cac frame lap roi rac
    va `repeat_runs` rong. Moi run giao hook duoc cat, con phan footage sach
    du dai van duoc giu lai.
    """
    try:
        h0 = float((hook or {}).get("start", 0.0))
        h1 = float((hook or {}).get("end", 0.0))
    except (TypeError, ValueError):
        return list(runs or [])
    if h1 <= h0:
        return list(runs or [])
    clean = []
    for a, b in runs or []:
        try:
            a, b = float(a), float(b)
        except (TypeError, ValueError):
            continue
        if b <= h0 or a >= h1:
            clean.append((a, b))
            continue
        if h0 - a >= min_keep:
            clean.append((a, h0))
        if b - h1 >= min_keep:
            clean.append((h1, b))
    return clean


def _seg_dist(mi, mj):
    """Khoang cach 0..1 giua hai doan: 70% pixel-diff median (48x17, 60% tren
    khung) + 30% dHash. Pixel-diff giu do lon (hai canh khac nhau thi khac
    that su); dHash chi ho tro khi layout giong nhung mau khac."""
    if mi.get("pix") and mj.get("pix"):
        a = mi["pix"]
        b = mj["pix"]
        pd = sum(abs(x - y) for x, y in zip(a, b)) / (255.0 * len(a))
    else:                                    # lui ve mau trung binh
        pd = (abs(mi["rgb"][0] - mj["rgb"][0]) + abs(mi["rgb"][1] - mj["rgb"][1])
              + abs(mi["rgb"][2] - mj["rgb"][2])) / 765.0
    h = hamming(mi["hash_top"], mj["hash_top"]) / 64.0
    return 0.7 * pd + 0.3 * h


def cluster_families(bounds, medians):
    """Gom phan doan thanh cum cung nguon (union-find tren _seg_dist).

    Tra ve list cac cum: [{"segments": [idx,...], "total": giay}].
    """
    n = len(bounds)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(n):
        for j in range(i + 1, n):
            mi, mj = medians.get(str(i)), medians.get(str(j))
            if not mi or not mj:
                continue
            if _seg_dist(mi, mj) <= FAMILY_MAX:
                union(i, j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out = []
    for g in groups.values():
        out.append({"segments": sorted(g),
                    "total": round(sum(bounds[i][1] - bounds[i][0]
                                       for i in g), 2)})
    out.sort(key=lambda x: -x["total"])
    return out


def pick_source_family(families, repeat_runs):
    """Cum nguon goc = cum dai nhat; neu co repeat (hook time-shift) thi cum
    chua vi tri anchor cung la cum dai nhat tuong ung."""
    if not families:
        return None
    # cum dai nhat (uong tien cho "video goc phat tron ven")
    return families[0]


# ---- gom them cac GOC MAY khac cua cung ban ghi --------------------------
# `cluster_families()` gom theo mau/bo cuc, nen mot ban ghi quay hai goc may
# (hoac cat sang can canh roi quay lai) ra HAI cum khac nhau — va ban cu chi
# giu cum dai nhat, tuc vut di mot nua footage goc. Nguoc lai, b-roll/meme
# doi thu chen vao cung la mot cum "khac".
#
# Phan biet hai thu do bang hai dau hieu do duoc, khong phai bang mau sac:
#
#   1. **Nam XEN GIUA cum chinh.** Mot goc may khac cua cung ban ghi luon bi
#      ke giua cac doan cua cum chinh (truoc no co doan cum chinh, sau no
#      cung co). B-roll chen vao thi thuong nam o dau/cuoi, hoac thanh mot
#      khoi lien tuc rieng.
#   2. **Doan DU DAI.** Mot goc may that duoc de chay vai giay; meme/b-roll
#      chen la nhung lat 1-2 giay.
ANGLE_MIN_SEC = 2.5        # mot doan cua cum phu phai dai bay nhieu
ANGLE_MIN_SHARE = 0.10     # va ca cum phai chiem bay nhieu so voi cum chinh


def merge_side_families(families, bounds, main=None):
    """Cum chinh + cac cum GOC MAY khac cua cung ban ghi.

    Tra ve list chi so doan (da sap xep). Khong co cum phu nao du dieu kien
    thi tra dung cum chinh — day la truong hop hay gap nhat, va no phai giong
    het hanh vi cu.
    """
    if not families:
        return []
    main = main or families[0]
    keep = set(main.get("segments") or [])
    if not keep:
        return []
    lo, hi = min(keep), max(keep)
    main_total = float(main.get("total") or 0) or 1.0
    for fam in families:
        segs = [i for i in (fam.get("segments") or [])]
        if not segs or set(segs) & keep:
            continue
        if not all(lo < i < hi for i in segs):       # phai nam XEN GIUA
            continue
        if float(fam.get("total") or 0) < ANGLE_MIN_SHARE * main_total:
            continue
        lengths = [bounds[i][1] - bounds[i][0] for i in segs
                   if 0 <= i < len(bounds)]
        if not lengths or min(lengths) < ANGLE_MIN_SEC:
            continue
        keep.update(segs)
    return sorted(keep)


# ---- lam sach danh sach run ---------------------------------------------
# Bo do canh cat o nguong thap (0.06) de khong bo sot cat mem, nen mot canh
# lien tuc hay bi bam thanh nhieu doan sat nhau. Giu nguyen thi timeline day
# nhung canh 0,4s — nhin ra la giat, chu khong phai "cat nhanh".
RUN_MERGE_GAP = 0.75       # hai run cach nhau duoi bay nhieu la MOT run
RUN_MIN_SEC = 1.0          # run ngan hon the la mot cai chop, khong phai canh


def tidy_runs(runs, gap=RUN_MERGE_GAP, floor=RUN_MIN_SEC):
    """Noi cac run sat nhau, roi bo cac manh vun. Giu thu tu thoi gian."""
    rows = []
    for a, b in runs or []:
        try:
            a, b = float(a), float(b)
        except (TypeError, ValueError):
            continue
        if b > a:
            rows.append((a, b))
    rows.sort()
    merged = []
    for a, b in rows:
        if merged and a - merged[-1][1] <= gap:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    out = [(round(a, 3), round(b, 3)) for a, b in merged if b - a >= floor]
    # Vut sach thi thoi giu lai manh dai nhat con hon tra ve rong: khong con
    # run nao la ca job doi thu roi ve "khong cat duoc".
    if not out and merged:
        a, b = max(merged, key=lambda r: r[1] - r[0])
        out = [(round(a, 3), round(b, 3))]
    return out


def pick_hook_window(runs, bounds, lo=5.0, hi=10.0):
    """Chon cua so 5-10s trong footage SACH dang mo dau nhat de lam hook.

    Heuristic don gian, deterministic, kiem chung duoc: diem hap dan = mat do
    cat canh (so moc cat trong cua so chia cho do dai) — doan cat day la doan
    dong, bat mat. Quet tung run cua footage sach, chon cua so co mat do cao
    nhat; trung diem thi chon cua so bat dau som nhat.

    Tra ve {"start", "end", "window", "density"} hoac None khi:
    - khong co run nao du 5s de cat cua so 5-10s;
    - cua so tot nhat da nam o dau footage (start <= 0.5s) — dua len dau la
      khong doi gi, tra None de goi ben khong gia vo da di chuyen.
    """
    runs = [r for r in (runs or []) if isinstance(r, (tuple, list)) and len(r) >= 2]
    if not runs:
        return None
    cut_pts = sorted({round(c, 3)
                      for b in (bounds or [])
                      if isinstance(b, (tuple, list)) and len(b) >= 2
                      for c in b})
    best = None          # (density, -start, (s, e))
    for a, b in runs:
        try:
            a, b = float(a), float(b)
        except (TypeError, ValueError):
            continue
        if b - a < lo:                  # khong du 5s -> khong cat duoc cua so
            continue
        win = min(hi, b - a)
        start = a
        while start + win <= b + 1e-9:
            s, e = start, start + win
            n = sum(1 for c in cut_pts if s + 0.4 < c < e - 0.4)
            density = n / win
            key = (density, -s)
            if best is None or key > best[0]:
                best = (key, (round(s, 2), round(e, 2)))
            start += 0.5
    if not best:
        return None
    (density, _), (s, e) = best
    if s <= 0.5:                        # da la dau footage — di chuyen la no-op
        return None
    return {"start": s, "end": e, "window": round(e - s, 2),
            "density": round(density, 3)}


def extract_runs(video, runs, dest):
    """Cat cac doan [a,b] roi ghep lai thanh mot file (re-encode de dong nhat
    codec). Tra ve (path, tong giay)."""
    tmp = Path(tempfile.mkdtemp(prefix="sfx_"))
    parts = []
    try:
        for i, (a, b) in enumerate(runs):
            p = tmp / f"p{i:02d}.mp4"
            code, _, err = _ff(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                 "-ss", f"{a:.3f}", "-i", str(video),
                 "-t", f"{b - a:.3f}",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                 "-c:a", "aac", "-b:a", "160k", "-pix_fmt", "yuv420p",
                 str(p)], timeout=300)
            if code != 0 or not p.is_file():
                raise RuntimeError(f"cat doan [{a},{b}] loi: {(err or '')[-200:]}")
            parts.append(p)
        if not parts:
            raise RuntimeError("Khong co doan nao de xuat.")
        if len(parts) == 1:
            shutil.move(str(parts[0]), dest)
        else:
            lst = tmp / "list.txt"
            lst.write_text("".join(f"file '{p}'\n" for p in parts),
                           encoding="utf-8")
            code, _, err = _ff(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                 "-f", "concat", "-safe", "0", "-i", str(lst),
                 "-c", "copy", str(dest)], timeout=300)
            if code != 0 or not dest.is_file():
                raise RuntimeError(f"ghep noi that bai: {(err or '')[-200:]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dest, round(sum(b - a for a, b in runs), 2)


def analyze(video, out_dir, on_log=None):
    """Chay toan bo. Tra ve dict bao cao + ghi source-original.mp4 vao out_dir."""
    say = on_log or (lambda *_: None)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    media = probe(video)
    dur = media["duration"]
    if dur <= 0:
        raise RuntimeError("Khong doc duoc do dai video.")
    if dur > ANALYSIS_MAX_SEC:
        raise RuntimeError(f"Video dai {int(dur)}s, vuot tran {ANALYSIS_MAX_SEC}s.")

    say("dang tim ranh gioi canh...")
    bounds = scene_bounds(video, dur)
    if not bounds:
        bounds = [(0.0, round(dur, 3))]
    say(f"  {len(bounds)} doan")

    say("dang tinh fingerprint (worker numpy)...")
    worker = run_worker(video, bounds, HOOK_MAX_SEC)
    frames = worker.get("frames") or []
    medians = worker.get("medians") or {}
    say(f"  {worker.get('n_frames')} khung @{DEFAULT_FPS}fps | overlay: "
        + json.dumps(worker.get("overlay"), ensure_ascii=False))

    # gom cum truoc: can family de xac dinh hook ("doan dau cua nguon goc")
    families = cluster_families(bounds, medians)
    for f in families:
        say(f"  cum nguon: {len(f['segments'])} doan, {f['total']}s")
    fam = pick_source_family(families, [])
    if not fam:
        raise RuntimeError("Khong gom duoc cum nguon nao.")

    hook = detect_hook(worker, bounds, fam["segments"])
    say(f"hook: [0, {hook['end']}s]  ({hook['reason']})")

    anchors, repeat_runs = find_repeats(frames, hook["end"])
    if anchors:
        say(f"lap lai: {len(anchors)} khung hook xuat hien lai o phan sau")
    if repeat_runs:
        say(f"  doan goc trung khop: {repeat_runs}")

    # Cum chinh + cac goc may khac cua CUNG ban ghi (xem merge_side_families).
    # Ban cu chi giu cum dai nhat, nen mot ban ghi hai goc may bi vut mat mot
    # nua footage — dung cai nguoi dung thay la "loc footage con so sai".
    seg_keep = merge_side_families(families, bounds, fam)
    if len(seg_keep) > len(fam["segments"]):
        say(f"  gom them {len(seg_keep) - len(fam['segments'])} doan goc may "
            f"khac cua cung ban ghi")
    family_runs = [(bounds[i][0], bounds[i][1]) for i in seg_keep]
    # `hook` la ket luan cua detector. Ban cu chi cat khi co `repeat_runs`,
    # nen overlay doi thu van lot vao timeline neu chi khop frame roi rac.
    # Luon tru khoang hook, nhung giu phan sach cua run neu bi cat ngang.
    runs = remove_hook_from_runs(family_runs, hook)
    # Noi lai cac doan sat nhau va bo manh vun: do canh cat chay o nguong
    # thap nen mot canh lien tuc hay bi bam thanh nhieu doan 0,4s.
    before = len(runs)
    runs = tidy_runs(runs)
    if len(runs) != before:
        say(f"  don run: {before} -> {len(runs)} doan (noi sat nhau, bo vun)")

    src, src_total = None, 0.0
    if runs:
        src_name = f"source-original-{Path(video).stem[:40]}.mp4"
        src, src_total = extract_runs(video, runs, out_dir / src_name)

    report = {
        "media": media,
        "bounds": [{"start": a, "end": b} for a, b in bounds],
        "hook": hook,
        "repeat": {"anchors": anchors[:20], "runs": repeat_runs},
        "families": families,
        "source_family": fam,
        "source_runs": [{"start": a, "end": b} for a, b in runs],
        "source_total": src_total,
        "source_file": src.name if src else None,
        "note": ("Hook = doan dau nguon goc (khong time-shift) -> nguon goc la "
                 "tong cac doan cung camera."
                 if not repeat_runs else
                 "Hook = ban sao time-shift cua doan goc -> nguon goc nam o "
                 "vi tri lap lai."),
    }
    (out_dir / "source-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    say("XONG -> " + json.dumps(
        {"hook": hook, "source_total": src_total, "file": report["source_file"]},
        ensure_ascii=False))
    return report


# Cache download: giai ma + timeline deu tai cung mot video doi thu — khong
# tai lai. Ngoai ra TikTok chan IP neu tai di tai lai nhieu (nguyen nhan block
# "Your IP address is blocked"). Cache theo SHA-256 cua URL, giu `CACHE_KEEP`
# bai moi nhat.
CACHE_DIR = Path(__file__).resolve().parents[2] / ".competitor-cache"
CACHE_KEEP = 12


def _download(url, dest_dir, on_log=None):
    """Tai video bang yt-dlp. Dung cache theo URL de khong tai lai cung mot
    video (giam nguy co TikTok chan IP). Chun bot ("rsal...", "IP blocked")
    thi thu lai vai lan co backoff — loi do GIAN DOAN, khong phai link sai."""
    say = on_log or (lambda *_: None)
    import hashlib
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / f"{key}.mp4"
    if cached.is_file() and cached.stat().st_size > 100_000:
        say("dung lai video da tai truoc (cache)...")
        dest = Path(dest_dir) / "competitor.mp4"
        shutil.copy2(cached, dest)
        return dest

    tmp = Path(tempfile.mkdtemp(prefix="sfs_"))
    try:
        got, err = None, ""
        for attempt in range(1, 6):
            say(f"dang tai video bang yt-dlp... (lan {attempt})")
            code, _, err = _ff(
                ["yt-dlp", "--no-playlist", "--no-warnings", "--retries", "5",
                 "--socket-timeout", "30",
                 "-f", "b[acodec!=none]/bv*+ba/b",
                 "--merge-output-format", "mp4",
                 "-o", str(tmp / "%(title).80B.%(ext)s"), url], timeout=600)
            got = sorted(p for p in tmp.iterdir()
                         if p.is_file() and p.suffix.lower() in
                         {".mp4", ".mov", ".mkv", ".webm"})
            if code == 0 and got:
                break
            if attempt < 5:
                time.sleep(5 * attempt)          # gian cach de tranh block
        if not got:
            raise RuntimeError(
                "Khong tai duoc video (TikTok co the dang chan bot/IP): "
                + (err or "")[-220:])
        v = got[0]
        dest = Path(dest_dir) / "competitor.mp4"
        shutil.move(str(v), dest)
        # ghi vao cache (LRU)
        try:
            dest_key = CACHE_DIR / f"{key}.mp4"
            shutil.copy2(dest, dest_key)
            olds = sorted(CACHE_DIR.glob("*.mp4"),
                          key=lambda p: p.stat().st_mtime, reverse=True)
            for old in olds[CACHE_KEEP:]:
                old.unlink(missing_ok=True)
        except OSError:
            pass
        return dest
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="duong dan file hoac URL (co yt-dlp)")
    ap.add_argument("--out", default=".", help="thu muc xuat (source-original.mp4 + report)")
    args = ap.parse_args()

    def log(m):
        print(m, flush=True)

    src = args.video
    if not str(src).startswith(("http://", "https://")):
        src = Path(src)
        if not src.is_file():
            sys.exit("Khong thay file: " + str(src))
    else:
        src = _download(src, Path(args.out), log)
    analyze(src, args.out, log)


if __name__ == "__main__":
    main()
