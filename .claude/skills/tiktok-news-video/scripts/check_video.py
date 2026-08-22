#!/usr/bin/env python3
"""Kiem tra mot video da render: hinh/tieng co khop nhau khong, co cho nao
cut tieng khong, duong bao am luong ra sao.

    python3 check_video.py <file.mp4> [--json]

Chi can ffmpeg/ffprobe, khong can thu vien ngoai. Ra ma thoat 1 neu phat hien
loi nang (lech hinh/tieng, goi tieng bi don).

Bon phep do, moi phep bat mot loai loi da tung xay ra that:

1. SO MAU vs DO DAI KHAI BAO
   Container khai 27.41s ma media chua 36.52s nghia la tieng bi nhoi. Xay ra
   khi tron hinh va tieng trong cung mot -filter_complex.

2. GOI TIENG BI DON
   Goi AAC binh thuong cach nhau 0.0213s. Thay hang tram goi cach nhau
   0.00002s la ca cum bi dun vao mot diem — tu do tro di tieng lech khoi hinh.

3. KHOANG IM LANG
   Tieng het truoc hinh (nhac nen ngan hon video, giong doc het som).

4. DUONG BAO AM LUONG
   Bien do dao lon bat thuong = gain chay (thuong do dung loudnorh mot luot
   cho nhac nen).
"""
import argparse
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

AAC_FRAME = 1024          # mau moi goi AAC-LC
SR = 48000                # chi dung cho phep do RMS; phep dem goi lay SR that
FADE_TAIL = 1.2           # engine fade out 0.6s cuoi -> im lang ngan o duoi la binh thuong


def ff(cmd):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="ignore")


def probe(path):
    out = {}
    r = ff(["ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,duration,sample_rate", "-of", "json", str(path)])
    try:
        for st in json.loads(r.stdout).get("streams", []):
            out[st["codec_type"]] = st
    except ValueError:
        pass
    return out


def packets(path):
    r = ff(["ffprobe", "-v", "error", "-select_streams", "a",
            "-show_entries", "packet=pts_time,duration_time",
            "-of", "csv=p=0", str(path)])
    rows = []
    for line in r.stdout.splitlines():
        f = line.strip().split(",")
        if len(f) >= 2 and f[0] and f[1]:
            try:
                rows.append((float(f[0]), float(f[1])))
            except ValueError:
                pass
    return rows


def envelope(path, win=1.0):
    """RMS theo cua so, tinh dB. Giai ma ra PCM roi tu tinh — dung
    volumedetect kem -ss se ra ket qua sai."""
    tmp = Path(tempfile.mkdtemp()) / "a.wav"
    try:
        ff(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-vn",
            "-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2", str(tmp)])
        if not tmp.is_file():
            return [], 0.0
        w = wave.open(str(tmp))
        n, ch = w.getnframes(), w.getnchannels()
        raw = w.readframes(n)
        w.close()
        step = int(SR * win)
        vals = []
        for i in range(0, max(0, n - step), step):
            seg = raw[i * ch * 2:(i + step) * ch * 2]
            sm = struct.unpack(f"<{len(seg) // 2}h", seg)
            r = math.sqrt(sum(x * x for x in sm) / len(sm)) if sm else 0
            vals.append(20 * math.log10(r / 32768) if r > 0 else -90.0)
        return vals, n / SR
    finally:
        for p in (tmp, tmp.parent):
            try:
                p.unlink() if p.is_file() else p.rmdir()
            except OSError:
                pass


def silences(path, thresh=-45, mind=0.3):
    r = ff(["ffmpeg", "-hide_banner", "-i", str(path),
            "-af", f"silencedetect=n={thresh}dB:d={mind}", "-f", "null", "-"])
    out = []
    start = None
    for m in re.finditer(r"silence_(start|end): (-?[\d.]+)", r.stderr):
        if m.group(1) == "start":
            start = float(m.group(2))
        elif start is not None:
            out.append((start, float(m.group(2))))
            start = None
    if start is not None:
        out.append((start, None))
    return out


def check(path):
    res = {"file": str(path), "problems": [], "info": {}}
    st = probe(path)
    if "audio" not in st:
        res["problems"].append("khong co luong tieng")
        return res

    vdur = float(st.get("video", {}).get("duration") or 0)
    adur = float(st["audio"].get("duration") or 0)
    res["info"]["video_s"] = round(vdur, 2)
    res["info"]["audio_khai_bao_s"] = round(adur, 2)

    pk = packets(path)
    # SR that cua luong, KHONG gia dinh 48000 — doan file 44100 se ra sai 8%
    asr = int(st["audio"].get("sample_rate") or SR)
    media = len(pk) * AAC_FRAME / asr
    res["info"]["sample_rate"] = asr
    res["info"]["audio_media_s"] = round(media, 2)
    if adur and abs(media - adur) > max(1.0, adur * 0.05):
        res["problems"].append(
            f"so mau tieng ({media:.2f}s) lech do dai khai bao ({adur:.2f}s) "
            f"{media - adur:+.2f}s — nhieu kha nang tron hinh+tieng chung mot "
            f"filter_complex")

    crammed = [t for t, d in pk if d < 0.001]
    res["info"]["goi_bi_don"] = len(crammed)
    if crammed:
        res["problems"].append(
            f"{len(crammed)} goi tieng bi don quanh giay {crammed[0]:.2f} — "
            f"tieng se lech khoi hinh tu diem nay")

    if vdur and adur and abs(vdur - adur) > 0.5:
        res["problems"].append(
            f"hinh {vdur:.2f}s nhung tieng {adur:.2f}s")

    # Im lang o giua = dut tieng. Im lang KEO DEN CUOI = tieng het truoc hinh,
    # cung la loi — tru dam fade 0.6s cua engine.
    sil = [(a, b) for a, b in silences(path)
           if b is None or b < vdur - 0.05 or a < vdur - FADE_TAIL]
    res["info"]["khoang_im_lang"] = [
        [round(a, 2), round(b, 2) if b else None] for a, b in sil]
    for a, b in sil:
        het = b is None or b >= vdur - 0.05
        res["problems"].append(
            f"im lang tu {a:.2f}s{'' if b is None else f' den {b:.2f}s'}"
            + (f" va keo den het video — tieng ngan hon hinh {vdur - a:.1f}s"
               if het else " — dut tieng giua chung"))

    env, dec = envelope(path)
    res["info"]["giai_ma_s"] = round(dec, 2)
    if env:
        body = [v for v in env[:-1] if v > -60]     # bo doan fade cuoi
        if body:
            swing = max(body) - min(body)
            res["info"]["dao_dong_dB"] = round(swing, 1)
            if swing > 18:
                res["problems"].append(
                    f"am luong dao {swing:.1f} dB — kiem tra xem nhac nen co "
                    f"dang chay qua loudnorm dong khong")
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = Path(a.video)
    if not p.is_file():
        print(f"khong thay file: {p}", file=sys.stderr)
        return 2
    r = check(p)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(f"\n{p.name}")
        for k, v in r["info"].items():
            print(f"  {k:22s} {v}")
        if r["problems"]:
            print("\n  VAN DE:")
            for x in r["problems"]:
                print(f"   - {x}")
        else:
            print("\n  khong phat hien van de")
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
