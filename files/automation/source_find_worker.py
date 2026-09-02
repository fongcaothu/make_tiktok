#!/usr/bin/env python3
"""source_find_worker.py — chay bang python CO numpy (venv VieNeu).

Nhan JSON tu stdin:
    {"video": "...", "fps": 1.0, "bounds": [[a,b], ...],
     "overlay_max": 15.0}
Tra ve JSON stdout (KHONG in gi khac ra stdout):
    {"frames": [{"t": s, "hash_top": int64, "hash_center": int64,
                 "rgb": [r,g,b]}],
     "overlay": {"appear": s, "disappear": s, "x": 0..1, "y": 0..1,
                 "w": 0..1, "h": 0..1} | null,
     "medians": {"<idx>": {"hash_top": int64, "rgb": [r,g,b]}},
     "n_frames": N}

Ghi chu:
- hash 64-bit dHash: hash_top = 50% tren khung (tranh overlay/watermark o duoi),
  hash_center = bo 10% bien.
- overlay: vung pixel "dung im" (variance thap) xuat hien o dau video — do la
  hook-PNG cua doi thu. Neu khong thay thi tra null.
"""
import json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np


def run_ff(*cmd):
    subprocess.run([str(c) for c in cmd], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dhash(img):
    """img HxWx3 uint8 -> int 64-bit (8x8 dHash)."""
    g = img.mean(axis=2).astype(np.float64)
    H, W = g.shape
    sm = np.zeros((9, 9))
    for i in range(9):
        for j in range(9):
            sm[i, j] = g[int(i * H / 9):int((i + 1) * H / 9),
                         int(j * W / 9):int((j + 1) * W / 9)].mean()
    bits = (sm[:-1, :-1] < sm[1:, 1:]).flatten()
    out = 0
    for k, b in enumerate(bits):
        out |= int(b) << k
    return out


def load_frames(video, fps):
    """Doc TOAN BO video ve numpy array n x 180 x 102 x 3 (1 khung/giay).

    Khong trim: repeat detection can frame o moi noi; overlay chi xet tren
    phan dau (goi detect_overlay voi slice)."""
    t = tempfile.mkdtemp(prefix="sfw_")
    rawp = Path(t) / "f.rgb"
    run_ff("ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", video,
           "-vf", f"fps={fps},scale=102:180", "-f", "rawvideo",
           "-pix_fmt", "rgb24", str(rawp))
    data = rawp.read_bytes()
    n = len(data) // (180 * 102 * 3)
    arr = np.frombuffer(data, dtype=np.uint8).reshape(n, 180, 102, 3)
    rawp.unlink(missing_ok=True)
    return arr


def detect_overlay(frames, fps):
    """Vung pixel dung im o dau video -> (bbox, appear, disappear) hoac None.

    Overlay (hook PNG) la mot khoi lien vung ma moi pixel cua no dung im mot
    khoang >= min_run giay trong luc khung canh chuyen dong. Pixel cua canh
    tinh (bau troi, tuong) cung dung im nhung khong tao thanh mot khoi co
    vien ro — loc bang: run dai + dien tich khoi >= 2% khung + khoi gom cum.
    """
    n, H, W, _ = frames.shape
    if n < 4:
        return None
    prev = frames[:-1].astype(np.int16)
    nxt = frames[1:].astype(np.int16)
    diff = np.abs(prev - nxt).mean(axis=3)      # (n-1) x H x W
    changed = diff > 10

    # do dai run "khong doi" lien tuc cho tung pixel (cap nhat tung frame)
    run = np.zeros((H, W), dtype=np.int32)
    best = np.zeros((H, W), dtype=np.int32)
    for i in range(n - 1):
        run = np.where(changed[i], 0, run + 1)
        best = np.maximum(best, run)

    min_run = max(3, int(1.2 * fps))
    mask = best >= min_run
    if mask.sum() < 0.01 * H * W:
        return None
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    # khoi phai du lon (>= 3% chieu rong va >= 2% chieu cao) va co ranh gioi
    if (x1 - x0) < 0.03 * W or (y1 - y0) < 0.02 * H:
        return None

    # thoi gian: khung dau/khung cuoi ma trong bbox co >= 50% pixel dang nam
    # tren mot run dung im (>= min_run frame lien tiep khong doi)
    cur = np.zeros((H, W), dtype=np.int32)
    pct = []
    for i in range(n):
        if i < n - 1:
            cur = np.where(changed[i], 0, cur + 1)
        inside = cur[y0:y1 + 1, x0:x1 + 1]
        pct.append(float((inside >= min_run).mean()))
    active = [i for i, p in enumerate(pct) if p >= 0.5]
    if not active:
        return None
    t0, t1 = active[0], active[-1]
    if (t1 - t0) < min_run:
        return None
    return {"appear": round(t0 / fps, 2), "disappear": round(t1 / fps, 2),
            "x": round(x0 / W, 3), "y": round(y0 / H, 3),
            "w": round((x1 - x0) / W, 3), "h": round((y1 - y0) / H, 3)}


def main():
    arg = json.loads(sys.stdin.read())
    video = arg["video"]
    fps = float(arg.get("fps", 1.0))
    bounds = arg.get("bounds") or []
    omax = float(arg.get("overlay_max", 15.0))

    frames = load_frames(video, fps)
    n = len(frames)
    out_frames = []
    for i in range(n):
        f = frames[i]
        rgb = [int(f[:, :, c].mean()) for c in range(3)]
        out_frames.append({
            "t": round(i / fps, 2),
            "hash_top": dhash(f[:90]),
            "hash_center": dhash(f[18:162, 10:92]),
            "rgb": rgb,
        })

    # overlay chi xet tren phan dau (hook luon o giay dau)
    probe_n = max(4, min(n, int(omax * fps)))
    overlay = detect_overlay(frames[:probe_n], fps)

    # median cua tung doan (dung cho gom cum nguon) — chi khi bounds co.
    # Tinh tren 60% TREN khung o do phan giai nho (48x17): overlay/watermark
    # cua doi thu thuong nam o nua duoi; pixel-diff o do phan giai nay tach
    # "cung camera" ra khoi "khac nguon" tot hon dHash don thuan.
    medians = {}
    if bounds:
        for idx, (a, b) in enumerate(bounds):
            i0, i1 = int(a * fps), min(n, int(b * fps))
            if i1 <= i0:
                continue
            # median tren 60% tren, o do phan giai 48x17 (scale rieng)
            seg = frames[i0:i1, :108]
            med = np.median(seg, axis=0).astype(np.uint8)   # 180x102x3
            small = np.zeros((17, 48, 3), dtype=np.uint8)
            for r in range(17):
                for c in range(48):
                    y0, y1 = int(r * 108 / 17), int((r + 1) * 108 / 17)
                    x0, x1 = int(c * 102 / 48), int((c + 1) * 102 / 48)
                    small[r, c] = med[y0:y1, x0:x1].mean(axis=(0, 1))
            medians[str(idx)] = {
                "hash_top": dhash(med[:90]),
                "rgb": [int(med[:, :, c].mean()) for c in range(3)],
                "pix": small.reshape(-1).tolist(),
            }

    print(json.dumps({"frames": out_frames, "overlay": overlay,
                      "medians": medians, "n_frames": n},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
