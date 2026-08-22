#!/usr/bin/env python3
"""
video_understand.py — hieu noi dung mot video, theo BAC THANG tang dan.

Dung cho duong nhap bai Facebook khi caption khong du chu de viet loi doc.
Nguyen tac xuyen suot: buoc sau chi chay khi buoc truoc KHONG du.

    caption du            -> khong chay gi trong file nay
    caption thieu         -> tach audio -> co tieng noi khong?
        co tieng noi      -> transcription. HET. Khong dung toi hinh anh.
        khong / qua it    -> trich toi da FB_MAX_KEYFRAMES khung -> vision

Chi dung thu vien chuan + ffmpeg/ffprobe. Goi OpenAI bang urllib (multipart
tu viet) dung nhu ai_rewrite() ben webui.py — khong keo SDK `openai` vao
interpreter chay server.

KHONG co gi trong file nay duoc chay luc render. Toan bo phan tich xay ra o
buoc NHAP BAI; make_tiktok.py khong biet file nay ton tai.
"""

import base64
import hashlib
import json
import mimetypes
import re
import subprocess
import unicodedata
import urllib.error
import urllib.request
import uuid
from pathlib import Path

# ------------------------------------------------------------------ nguong
#
# Transcript "du" thi KHONG trich khung hinh nao. Nguong thap hon caption
# (280/45) vi loi noi trong video co suc nang khac han mot dong caption: mot
# cau 120 ky tu do chinh nhan vat noi ra la mot bang chung, con 120 ky tu
# caption thi thuong moi la loi keu goi.
FB_TRANSCRIPT_MIN_CHARS = 120
FB_TRANSCRIPT_MIN_WORDS = 20

# Toi da 8 khung cho MOT lan goi vision. Hon nua thi gia mot request tang
# tuyen tinh ma thong tin them gan nhu bang khong — mot clip tin tuc 60 giay
# hiem khi co qua 8 canh khac han nhau.
FB_MAX_KEYFRAMES = 8

# Tran thoi luong cho CA buoc phan tich. Khai o day chu khong o
# facebook_import.py vi day moi la cho dung no — va no tung duoc dung o day
# trong khi chi duoc khai o ben kia, tuc moi lan phan tich that deu nem
# NameError. Mot hang so, mot cho khai.
FB_ANALYSIS_MAX_SECONDS = 600           # 10 phut

# Canh dai hon cua khung gui di. 768 la du de model doc duoc chu chay tren man
# hinh (banner, ten dia danh) ma van nhe.
FB_KEYFRAME_LONG_EDGE = 768
FB_KEYFRAME_QUALITY = 4                 # -q:v cua mjpeg, 2..31 (thap = net hon)

# Diem "doi canh" cua ffmpeg. 0.30 bat duoc cat canh that ma bo qua rung tay.
FB_SCENE_THRESHOLD = 0.30

# Audio tach ra: mono 16 kHz — dung dinh dang moi bo transcription deu nhan,
# va nho hon ban goc ~40 lan.
FB_AUDIO_RATE = 16000
FB_AUDIO_BITRATE = "32k"

# Gate im lang. Duoi nguong nay tren TOAN BO file thi coi nhu khong co tieng
# noi va di thang sang keyframe — khong ton mot lan goi transcription de nhan
# ve chuoi rong.
FB_SILENCE_DB = -35                     # nguong "coi la im lang"
FB_SILENCE_MIN = 0.5                    # doan im lang ngan hon thi bo qua
FB_SPEECH_MIN_SECONDS = 1.5             # tong phan KHONG im lang phai >= muc nay

FB_TRANSCRIBE_MAX_BYTES = 24 * 1024 * 1024   # tran cua /v1/audio/transcriptions
HTTP_TIMEOUT = 600


class AnalysisError(RuntimeError):
    """Loi cua mot buoc phan tich. Bat duoc thi van di tiep buoc sau."""


def _ff(cmd, timeout=600, on_proc=None):
    """Chay ffmpeg/ffprobe. argv list, KHONG shell=True — moi duong dan va URL
    o day deu do nguoi dung/Facebook dua vao."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", errors="ignore")
    if on_proc:
        on_proc(proc)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        err = (err or "") + "\ntimed out"
    finally:
        if on_proc:
            on_proc(None)
    return proc.returncode, out or "", err or ""


# ------------------------------------------------------------------- probe
def probe_media(path):
    """{duration, has_audio, width, height} cua mot file. Doc khong ra thi
    tra ve gia tri an toan chu khong nem — buoc sau se tu bao loi cu the."""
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
    return {
        "duration": dur,
        "has_audio": any(s.get("codec_type") == "audio" for s in streams),
        "width": int(vid.get("width") or 0),
        "height": int(vid.get("height") or 0),
    }


# ------------------------------------------------------------------- audio
def extract_audio(video, dest, start=None, end=None, on_proc=None):
    """Tach audio mono 16 kHz. Tra ve Path.

    `start`/`end` la THEM MOI, mac dinh None ca hai — voi mac dinh do, dong
    lenh sinh ra GIONG HET ban truoc (khong `-ss`/`-t` nao them vao), nen moi
    noi goi cu (bac thang Facebook) khong doi hanh vi mot chut nao. Co
    `start` thi tach mot DOAN — dung cho build_media_segments() lay tieng
    rieng cua tung doan video thay vi ca file.

    `-ss` dat TRUOC `-i` de seek nhanh (input seeking, dung nep voi
    grab_frames()); `-t` dat SAU `-i` de gioi han do dai dau ra tinh tu diem
    da seek.

    libmp3lame khong co tren moi ban ffmpeg (build toi thieu), nen co duong
    lui sang WAV pcm_s16le — nang hon nhung khong bao gio thieu, va o 16 kHz
    mono thi mot phut van chi ~1,9 MB.
    """
    video, dest = Path(video), Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    base = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    if start is not None:
        base += ["-ss", f"{max(0.0, start):.3f}"]
    base += ["-i", str(video)]
    if end is not None:
        base += ["-t", f"{max(0.05, end - (start or 0.0)):.3f}"]
    base += ["-vn", "-ac", "1", "-ar", str(FB_AUDIO_RATE)]
    code, _, err = _ff(base + ["-c:a", "libmp3lame", "-b:a", FB_AUDIO_BITRATE,
                               str(dest)], on_proc=on_proc)
    if code == 0 and dest.is_file() and dest.stat().st_size > 0:
        return dest
    wav = dest.with_suffix(".wav")
    code2, _, err2 = _ff(base + ["-c:a", "pcm_s16le", str(wav)], on_proc=on_proc)
    if code2 == 0 and wav.is_file() and wav.stat().st_size > 0:
        return wav
    raise AnalysisError(
        "Khong tach duoc audio tu video (ffmpeg bao loi): "
        + ((err2 or err or "").strip().splitlines() or ["khong ro"])[-1][:200])


def speech_seconds(audio, on_proc=None):
    """So giay KHONG im lang trong mot file tieng.

    Dung `silencedetect` chu khong `volumedetect`: volumedetect chi cho mot con
    so trung binh cho ca file, mot clip nhac nen deu deu se ra "co tieng" con
    mot cau noi ngan giua nen im se ra "khong". silencedetect cho tung DOAN,
    tru di la ra phan con tieng — day dung la thu can biet.
    """
    dur = probe_media(audio)["duration"]
    if dur <= 0:
        return 0.0, 0.0
    _, _, err = _ff(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(audio),
         "-af", f"silencedetect=noise={FB_SILENCE_DB}dB:d={FB_SILENCE_MIN}",
         "-f", "null", "-"], on_proc=on_proc)
    silent = 0.0
    start = None
    for m in re.finditer(r"silence_(start|end):\s*(-?[\d.]+)", err or ""):
        kind, val = m.group(1), float(m.group(2))
        if kind == "start":
            start = val
        elif start is not None:
            silent += max(0.0, val - start)
            start = None
    if start is not None:                    # im lang keo toi het file
        silent += max(0.0, dur - start)
    return max(0.0, dur - silent), dur


def has_speech(audio, on_proc=None):
    spoken, dur = speech_seconds(audio, on_proc=on_proc)
    return spoken >= FB_SPEECH_MIN_SECONDS, spoken, dur


# ----------------------------------------------------------- transcription
def _multipart(fields, files):
    """Dung than multipart/form-data bang stdlib.

    `fields` = {ten: chuoi}, `files` = [(ten, ten_file, bytes, content_type)].
    Tra ve (content_type, body_bytes).
    """
    b = "----mtk" + uuid.uuid4().hex
    out = bytearray()
    for k, v in fields.items():
        out += (f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n"
                f"{v}\r\n").encode("utf-8")
    for name, fn, data, ctype in files:
        fn = Path(fn).name.replace('"', "")
        out += (f"--{b}\r\nContent-Disposition: form-data; name=\"{name}\"; "
                f"filename=\"{fn}\"\r\nContent-Type: {ctype}\r\n\r\n"
                ).encode("utf-8")
        out += data
        out += b"\r\n"
    out += f"--{b}--\r\n".encode("utf-8")
    return f"multipart/form-data; boundary={b}", bytes(out)


def _api_error(e):
    """HTTPError cua OpenAI -> mot cau tieng Viet. Cung bang voi api_err()
    ben webui.py; khong import cheo de file nay chay doc lap duoc."""
    msg = ""
    try:
        msg = (json.loads(e.read().decode("utf-8")).get("error") or {}
               ).get("message", "")
    except (OSError, ValueError, AttributeError):
        pass
    if e.code == 401:
        return "Khoa OpenAI API khong dung hoac da bi thu hoi (401)."
    if e.code == 404:
        return f"Tai khoan khong dung duoc model nay (404): {msg or e.reason}"
    if e.code == 413:
        return "File gui len qua lon (413)."
    if e.code == 429:
        return f"Vuot han muc OpenAI API (429): {msg or 'doi mot lat roi thu lai'}"
    if e.code >= 500:
        return f"OpenAI API dang loi ({e.code}), thu lai sau."
    return f"OpenAI API tu choi ({e.code}): {msg or e.reason}"


def _post(url, key, ctype, body, timeout=HTTP_TIMEOUT):
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"content-type": ctype,
                                          "authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        raise AnalysisError(_api_error(e)) from None
    except (OSError, ValueError) as e:
        raise AnalysisError(f"Khong goi duoc OpenAI API: {e}") from None


def clean_transcript(raw):
    """Lam sach transcript — KHONG sua noi dung.

    Chi bo khoang trang thua va nhung dong danh dau ky thuat ma vai model chen
    vao ("[Music]", "(tieng nhac)"). Khong dung chinh ta, khong doi so lieu,
    khong doi ten rieng: transcript la BANG CHUNG, sua no la bia.
    """
    txt = (raw or "").replace("\r", "")
    txt = re.sub(r"^\s*[\[(](?:music|nhac|applause|vo tay|laughter|silence|"
                 r"im lang|tieng dong)[^\])]*[\])]\s*$", "",
                 txt, flags=re.I | re.M)
    txt = re.sub(r"[ \t]+", " ", txt)
    return re.sub(r"\n{3,}", "\n\n", txt).strip()


def transcript_quality(text):
    t = clean_transcript(text)
    chars, words = len(t), len(t.split())
    ok = chars >= FB_TRANSCRIPT_MIN_CHARS or words >= FB_TRANSCRIPT_MIN_WORDS
    return {"text": t, "chars": chars, "words": words, "ok": ok,
            "why": None if ok else
                   (f"Transcript chi {chars} ky tu / {words} tu — duoi nguong "
                    f"{FB_TRANSCRIPT_MIN_CHARS} ky tu hoac "
                    f"{FB_TRANSCRIPT_MIN_WORDS} tu.")}


def transcribe(audio, api, language="vi", on_log=None):
    """Goi /v1/audio/transcriptions. Tra ve dict cua transcript_quality().

    `api` = {"key", "base", "transcribe_model"}.
    Nem AnalysisError khi hong — KHONG BAO GIO tra ve transcript rong nhu the
    la thanh cong: nguoi goi phai phan biet duoc "video khong co loi noi" voi
    "goi API that bai".
    """
    say = on_log or (lambda *_: None)
    audio = Path(audio)
    if not api.get("key"):
        raise AnalysisError("Chua co khoa OpenAI API — khong chuyen duoc "
                            "loi noi thanh chu.")
    size = audio.stat().st_size
    if size > FB_TRANSCRIBE_MAX_BYTES:
        raise AnalysisError(
            f"File tieng {size // (1024 * 1024)} MB vuot tran "
            f"{FB_TRANSCRIBE_MAX_BYTES // (1024 * 1024)} MB cua API.")
    ctype = mimetypes.guess_type(audio.name)[0] or "application/octet-stream"
    fields = {"model": api.get("transcribe_model") or "gpt-4o-transcribe",
              "response_format": "text"}
    if language:
        fields["language"] = language
    say(f"gui {size // 1024} KB tieng cho {fields['model']}...")
    ct, body = _multipart(fields, [("file", audio.name, audio.read_bytes(), ctype)])
    base = (api.get("base") or "https://api.openai.com/v1").rstrip("/")
    raw = _post(base + "/audio/transcriptions", api["key"], ct, body)
    # response_format=text tra ve chu tran; vai endpoint tuong thich van tra
    # JSON du da xin text — nuot ca hai.
    text = raw
    s = raw.strip()
    if s.startswith("{"):
        try:
            text = json.loads(s).get("text") or ""
        except ValueError:
            text = raw
    return transcript_quality(text)


# --------------------------------------------------------------- keyframe
def _scene_times(video, dur, on_proc=None):
    """Giay cua nhung diem DOI CANH trong video, theo ffmpeg.

    Loc bang `select='gt(scene,...)'` roi doc showinfo. Video quay tay khong
    cat canh se ra danh sach rong — nguoi goi phai co duong lui rai deu.
    """
    _, _, err = _ff(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(video),
         "-vf", f"select='gt(scene,{FB_SCENE_THRESHOLD})',showinfo",
         "-an", "-f", "null", "-"], on_proc=on_proc)
    out = []
    for m in re.finditer(r"pts_time:([\d.]+)", err or ""):
        try:
            t = float(m.group(1))
        except ValueError:
            continue
        if 0 <= t <= dur:
            out.append(t)
    return sorted(set(out))


def pick_times(video, dur, want=FB_MAX_KEYFRAMES, on_proc=None):
    """Chon toi da `want` moc thoi gian dai dien cho video.

    Uu tien: khung DAU co noi dung (bo 3% dau — rat nhieu clip mo bang mot
    khung den hoac logo), khung GIUA, khung CUOI, roi den cac diem doi canh
    manh nhat. Hai moc gan nhau hon `gap` thi bo cai den sau — hai khung cach
    nhau 0,2 giay gan nhu la mot, gui di chi ton tien.
    """
    if dur <= 0:
        return [0.0]
    head = min(dur * 0.03 + 0.15, max(0.0, dur - 0.05))
    tail = max(head, dur * 0.97 - 0.05)
    anchors = [head, dur / 2.0, tail]
    scenes = _scene_times(video, dur, on_proc=on_proc)
    # `want` khe deu nhau la khoang cach toi thieu tu nhien cho video nay
    gap = max(0.6, dur / (want * 2.0))
    picked = []

    def add(t):
        t = max(0.0, min(dur - 0.02, float(t)))
        if any(abs(t - p) < gap for p in picked):
            return False
        picked.append(t)
        return True

    for t in anchors:
        if len(picked) >= want:
            break
        add(t)
    # Diem doi canh: rai deu tren truc thoi gian chu khong lay lien mot cum
    for t in sorted(scenes, key=lambda x: abs(x - dur / 2)):
        if len(picked) >= want:
            break
        add(t)
    # Van chua du (video khong cat canh) -> rai deu phan con lai
    if len(picked) < want:
        n = want - len(picked)
        for i in range(1, n + 1):
            if len(picked) >= want:
                break
            add(dur * i / (n + 1))
    return sorted(picked)[:want]


def grab_frames(video, dest_dir, times, on_proc=None, stop=None):
    """Trich tung khung o cac moc `times` ra JPEG trong `dest_dir`.

    Mot lan ffmpeg cho MOT khung (`-ss` truoc `-i` nen no seek chu khong giai
    ma tuan tu) — nhanh hon nhieu so voi mot lan quet ca file, va bam Huy thi
    dung ngay giua chung.
    """
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    long = FB_KEYFRAME_LONG_EDGE
    # Canh dai ve `long`, canh kia tu tinh va lam tron ve so chan (yuv/mjpeg)
    vf = (f"scale='if(gt(iw,ih),min({long},iw),-2)':"
          f"'if(gt(iw,ih),-2,min({long},ih))'")
    out = []
    for i, t in enumerate(times):
        if stop and stop():
            break
        p = dest_dir / f"kf{i:02d}.jpg"
        code, _, _ = _ff(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                          "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                          "-vf", vf, "-q:v", str(FB_KEYFRAME_QUALITY), str(p)],
                         timeout=120, on_proc=on_proc)
        if code == 0 and p.is_file() and p.stat().st_size > 0:
            out.append({"path": str(p), "at": round(t, 2)})
    return out


# ----------------------------------------------------------------- vision
VISION_SYS = """\
Bạn xem các khung hình được trích từ MỘT video và mô tả đúng những gì nhìn thấy.

Các khung được đưa theo đúng thứ tự thời gian, kèm mốc giây.

LUẬT — không có ngoại lệ:
- Chỉ mô tả điều NHÌN THẤY trong khung hình.
- KHÔNG đoán tên người. Không nhận dạng một người là nhân vật cụ thể nào,
  kể cả khi trông quen, trừ khi chính trong khung hình có chữ ghi tên đó.
- KHÔNG đoán địa điểm, tỉnh thành hay quốc gia nếu không có biển hiệu, biển số
  hay dòng chữ nào trong khung ghi ra.
- KHÔNG đoán ngày giờ.
- KHÔNG đoán nguyên nhân sự việc, không suy diễn điều xảy ra ngoài khung hình.
- Chữ chạy trên màn hình thì chép lại NGUYÊN VĂN vào on_screen_text, kể cả khi
  bạn nghĩ nó sai chính tả. Không đọc được rõ thì bỏ, đừng đoán.
- Điều gì không xác định được thì ghi vào uncertainties.
- enough_context = true CHỈ KHI các khung hình đủ cho một người viết được một
  tin ngắn trung thực mà không phải suy đoán gì thêm.

Trả về DUY NHẤT một object JSON, không kèm giải thích, không markdown, không
rào ```:

{"observations": ["..."], "on_screen_text": ["..."], "sequence": ["..."],
 "uncertainties": ["..."], "enough_context": true}
"""

VISION_KEYS = ("observations", "on_screen_text", "sequence", "uncertainties")


def _strip_fence(s):
    """Model van hay boc JSON trong ```json ... ``` du da dan la dung."""
    t = (s or "").strip()
    m = re.search(r"```(?:json)?\s*(.+?)\s*```", t, re.S)
    if m:
        t = m.group(1).strip()
    if not t.startswith("{"):
        i, j = t.find("{"), t.rfind("}")
        if i >= 0 and j > i:
            t = t[i:j + 1]
    return t


def parse_vision(raw):
    """Chu model tra ve -> dict da kiem. Nem AnalysisError neu khong dung dang.

    KHONG bao gio lay nguyen cau tra loi lam ket qua khi JSON hong: chuoi do
    di thang vao goi bang chung roi vao loi doc.
    """
    try:
        d = json.loads(_strip_fence(raw))
    except ValueError:
        raise AnalysisError(
            "Model phan tich hinh anh tra ve khong phai JSON hop le.") from None
    if not isinstance(d, dict):
        raise AnalysisError("Model phan tich hinh anh tra ve sai kieu du lieu.")
    out = {}
    for k in VISION_KEYS:
        v = d.get(k)
        if v is None:
            v = []
        if isinstance(v, str):
            v = [v]
        if not isinstance(v, list):
            raise AnalysisError(f"Truong '{k}' trong ket qua vision sai kieu.")
        out[k] = [" ".join(str(x).split())[:400] for x in v
                  if str(x or "").strip()][:20]
    out["enough_context"] = bool(d.get("enough_context"))
    if not (out["observations"] or out["on_screen_text"] or out["sequence"]):
        raise AnalysisError("Model khong mo ta duoc gi tu cac khung hinh.")
    return out


def describe_frames(frames, api, hint="", on_log=None):
    """Mot lan goi vision cho TOAN BO khung hinh.

    Mot request chu khong phai mot request moi khung: model can nhin ca chuoi
    moi noi duoc dien bien theo thoi gian, ma goi rieng thi moi lan no chi
    thay mot tam roi tu bia ra phan con lai.
    """
    say = on_log or (lambda *_: None)
    if not api.get("key"):
        raise AnalysisError("Chua co khoa OpenAI API — khong phan tich duoc hinh.")
    if not frames:
        raise AnalysisError("Khong trich duoc khung hinh nao tu video.")
    parts = [{"type": "text", "text":
              (f"Video dài khoảng {hint} giây. " if hint else "")
              + f"Dưới đây là {len(frames)} khung hình theo thứ tự thời gian."}]
    for f in frames:
        data = Path(f["path"]).read_bytes()
        parts.append({"type": "text", "text": f"Khung tại giây {f['at']}:"})
        parts.append({"type": "image_url", "image_url": {
            "url": "data:image/jpeg;base64,"
                   + base64.b64encode(data).decode("ascii"),
            "detail": "low"}})
    body = json.dumps({
        "model": api.get("vision_model") or api.get("model"),
        "messages": [{"role": "system", "content": VISION_SYS},
                     {"role": "user", "content": parts}],
    }).encode("utf-8")
    base = (api.get("base") or "https://api.openai.com/v1").rstrip("/")
    say(f"gui {len(frames)} khung cho {api.get('vision_model') or api.get('model')}...")
    raw = _post(base + "/chat/completions", api["key"], "application/json", body)
    try:
        d = json.loads(raw)
    except ValueError:
        raise AnalysisError("Model vision tra ve khong phai JSON.") from None
    ch = (d.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    if msg.get("refusal"):
        raise AnalysisError(f"Model tu choi phan tich video nay: {msg['refusal']}")
    txt = (msg.get("content") or "").strip()
    if not txt:
        fin = ch.get("finish_reason")
        # Model khong nhan anh thi thuong tra 400 o tren; ra day ma rong thi
        # gan nhu luon la finish_reason=length.
        raise AnalysisError(
            f"Model vision tra ve rong (finish_reason={fin}). Neu model dang "
            f"dung khong nhan anh, dat --vision-model sang mot model co "
            f"image input.")
    return parse_vision(txt)


# ----------------------------------------------------------- bac thang day du
def understand_video(video, workdir, api, caption_ok, on_log=None,
                     on_proc=None, stop=None, language="vi"):
    """Chay bac thang tren MOT video. Tra ve goi bang chung.

        {"steps": [...], "transcript": {...}|None, "visual": {...}|None,
         "media": {...}, "errors": [...]}

    `caption_ok=True` thi ham nay khong bao gio duoc goi — nguoi goi kiem
    truoc. Van nhan tham so de mot lan goi nham cung khong lam gi ton tien.
    """
    say = on_log or (lambda *_: None)
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    res = {"steps": [], "transcript": None, "visual": None, "errors": [],
           "media": probe_media(video)}
    if caption_ok:
        res["steps"].append("caption_du_bo_qua_phan_tich")
        return res

    dur = res["media"]["duration"]
    if dur > FB_ANALYSIS_MAX_SECONDS:
        res["errors"].append(
            f"Video dai {int(dur)}s, vuot tran phan tich "
            f"{FB_ANALYSIS_MAX_SECONDS}s — bo qua buoc hieu video.")
        res["steps"].append("qua_dai_bo_qua")
        return res

    # --- 1. tieng noi -----------------------------------------------------
    tq = None
    if not res["media"]["has_audio"]:
        say("video khong co luong tieng nao")
        res["steps"].append("khong_co_audio")
    else:
        try:
            if stop and stop():
                raise AnalysisError("cancelled")
            say("dang tach tieng...")
            audio = extract_audio(video, work / "audio.mp3", on_proc=on_proc)
            res["steps"].append("tach_audio")
            ok, spoken, total = has_speech(audio, on_proc=on_proc)
            say(f"co tieng {spoken:.1f}s / {total:.1f}s")
            res["speech_seconds"] = round(spoken, 2)
            if not ok:
                res["steps"].append("gan_nhu_im_lang")
            else:
                if stop and stop():
                    raise AnalysisError("cancelled")
                say("dang chuyen loi noi thanh chu...")
                tq = transcribe(audio, api, language=language, on_log=say)
                res["steps"].append("transcription")
                res["transcript"] = tq
                say(f"transcript {tq['chars']} ky tu / {tq['words']} tu -> "
                    + ("du" if tq["ok"] else "chua du"))
        except AnalysisError as e:
            if str(e) == "cancelled":
                raise
            # Hong o day KHONG dung ca bac thang: di tiep sang keyframe.
            say(f"! {e}")
            res["errors"].append(str(e))
            res["steps"].append("transcription_loi")

    if tq and tq["ok"]:
        # Transcript du -> KHONG dung toi hinh anh. Day la acceptance criterion.
        res["steps"].append("du_transcript_bo_qua_vision")
        return res

    # --- 2. hinh anh (chi khi den duoc day) --------------------------------
    try:
        if stop and stop():
            raise AnalysisError("cancelled")
        say("dang chon cac canh dai dien...")
        times = pick_times(video, dur, on_proc=on_proc)
        frames = grab_frames(video, work / "frames", times,
                             on_proc=on_proc, stop=stop)
        res["steps"].append(f"keyframe_{len(frames)}")
        if stop and stop():
            raise AnalysisError("cancelled")
        say(f"dang phan tich {len(frames)} khung hinh...")
        res["visual"] = describe_frames(frames, api, hint=str(int(dur)),
                                        on_log=say)
        res["visual"]["frames"] = [f["at"] for f in frames]
        res["steps"].append("vision")
    except AnalysisError as e:
        if str(e) == "cancelled":
            raise
        say(f"! {e}")
        res["errors"].append(str(e))
        res["steps"].append("vision_loi")
    finally:
        # Khung hinh la file TAM. Khong de lai — chung khong bao gio duoc lam
        # canh, va neu roi vao folder project thi collect() nhat ngay.
        fdir = work / "frames"
        if fdir.is_dir():
            for p in fdir.glob("*.jpg"):
                p.unlink(missing_ok=True)
            try:
                fdir.rmdir()
            except OSError:
                pass
    return res


# ================================================================ media segment
#
# Phan phia tren la bac thang cho LOI DOC Facebook — mot video, mot ket qua
# gop chung. Phan nay khac: chia MOT video nguon thanh nhieu DOAN theo canh
# quay, moi doan mang transcript/hinh anh RIENG cua no. Dung khi ghep cau
# lời đọc voi dung khoanh khac cua mot video dai, thay vi gan ca file cho mot
# canh (xem article_scene_layout() ben webui.py — no chon CA FILE, khong chon
# doan nao trong file).
#
# Day la mot TRUC THOI GIAN KHAC HAN "moc cau cua giong doc"
# (_voice_timeline.json, build_timeline()): moc o day do TREN VIDEO NGUON,
# khong do tren voice.wav. Dat ten ham/bien luon co "segment"/"source" de
# khong lan voi "narration"/"voice" — nham lan hai truc nay la loai bug de
# xay ra nhat trong toan bo tinh nang.
#
# File nay KHONG biet gi ve webui.py, KHONG doc/ghi vao thu muc project — no
# chi nhan video + noi lam viec (workdir) roi tra ve dict. Ben goi (webui.py,
# ngoai pham vi cua lan sua nay) tu lo cho O DAU va LUC NAO ghi cache xuong
# `_media/<sha16>.json`.

MEDIA_SCHEMA = 1              # doi cau truc segment/cache thi tang len

# Doan ngan hon muc nay bi GOP vao doan ke ben — mot doan 0,3s khong du de
# tach tieng rieng cho no. CHUA hieu chinh bang fixture (dung nguyen tac cua
# chinh Codex: "nguong phai hieu chinh bang fixture, khong tu bia") — day la
# mot diem khoi dau hop ly, khong phai so da do.
MEDIA_SEG_MIN_SECONDS = 1.2

# Tran so doan phan tich cho MOT video. Video cat canh day dac (nhac, MV) co
# the ra hang tram diem doi canh; khong co tran nay thi mot video nhu vay ra
# hang tram lan goi transcribe() + hang tram khung gui vision. Cung bac do
# voi FB_MAX_KEYFRAMES (8) nhung roi rai hon vi don vi o day la DOAN chu
# khong phai KHUNG DAI DIEN cho ca video — CHUA hieu chinh bang fixture.
MEDIA_MAX_SEGMENTS = 12

SEGMENT_VISION_SYS = """\
Bạn xem NHIỀU khung hình, mỗi khung đại diện cho MỘT đoạn khác nhau của cùng
một video nguồn, theo đúng thứ tự thời gian.

Với MỖI khung, mô tả đúng những gì nhìn thấy TRONG KHUNG ĐÓ — không suy diễn
sang khung khác, không giả định khung sau giống khung trước.

LUẬT — không có ngoại lệ, giống hệt khi xem một khung đơn:
- Chỉ mô tả điều NHÌN THẤY trong đúng khung đó.
- KHÔNG đoán tên người, địa điểm, ngày giờ hay nguyên nhân.
- Chữ trên màn hình thì chép NGUYÊN VĂN; không đọc rõ thì bỏ qua, đừng đoán.

Trả về DUY NHẤT một object JSON, không markdown, không rào ```:

{"frames": [{"observations": ["..."], "on_screen_text": ["..."]}, ...],
 "uncertainties": ["..."]}

Mảng "frames" PHẢI có ĐÚNG số phần tử bằng số khung được đưa vào, theo đúng
thứ tự. Khung nào không có gì đáng nói thì để observations rỗng — đừng bịa
cho mảng "khớp đủ số".
"""


def _merge_short(segs, min_len):
    """Gop moi doan ngan hon `min_len` vao doan KE SAU no; doan cuoi cung thi
    gop nguoc vao doan truoc. Lap toi khi khong con doan nao qua ngan."""
    if not segs:
        return segs
    out = list(segs)
    changed = True
    while changed and len(out) > 1:
        changed = False
        for i, (a, b) in enumerate(out):
            if b - a < min_len:
                if i < len(out) - 1:
                    na, nb = out[i + 1]
                    out[i:i + 2] = [(a, nb)]
                else:
                    pa, _pb = out[i - 1]
                    out[i - 1:i + 1] = [(pa, b)]
                changed = True
                break
    return out


def _merge_one_shortest(segs):
    """Gop DOAN NGAN NHAT hien tai vao mot hang xom — dung khi so doan van
    con vuot `MEDIA_MAX_SEGMENTS` sau khi da gop het cac doan duoi
    `min_len`. Gop tung buoc mot (khong cat het mot luot) de khong lam mat
    doan dai gan doan ngan bi gop nham."""
    if len(segs) <= 1:
        return segs
    i = min(range(len(segs)), key=lambda k: segs[k][1] - segs[k][0])
    out = list(segs)
    if i < len(out) - 1:
        a, _b = out[i]
        _a2, b = out[i + 1]
        out[i:i + 2] = [(a, b)]
    else:
        a, _b = out[i - 1]
        _a2, b = out[i]
        out[i - 1:i + 1] = [(a, b)]
    return out


def segment_bounds(video, dur, min_len=MEDIA_SEG_MIN_SECONDS,
                   max_segments=MEDIA_MAX_SEGMENTS, on_proc=None):
    """Danh sach `(start, end)` chia het `[0, dur]` — ranh gioi la diem DOI
    CANH cua chinh video (tai dung `_scene_times()`, cung nguong
    `FB_SCENE_THRESHOLD` voi bo chon keyframe cua bac thang Facebook).

    Video KHONG cat canh (mot canh tinh, quay lien mach) thi `_scene_times()`
    tra ve rong — ket qua la DUNG MOT doan `[0, dur]`, khong phai loi.

    Doan qua ngan thi gop vao hang xom (`_merge_short`); van con qua nhieu
    doan sau khi gop thi gop tiep tung buoc tu doan ngan nhat cho toi khi
    khong vuot `max_segments` — TRUNG BINH gop chu KHONG cat cut duoi video,
    cat cut la mat han mot khoang thoi gian ra khoi ket qua.
    """
    if dur <= 0:
        return []
    cuts = _scene_times(video, dur, on_proc=on_proc)
    bounds = sorted({0.0, dur, *(round(t, 3) for t in cuts if 0 < t < dur)})
    segs = list(zip(bounds, bounds[1:])) or [(0.0, dur)]
    segs = _merge_short(segs, min_len)
    while len(segs) > max_segments:
        segs = _merge_one_shortest(segs)
    return [(round(a, 2), round(b, 2)) for a, b in segs]


_STOP_TERMS = {
    "mot", "hai", "ba", "va", "la", "co", "khong", "cua", "cho", "tai", "voi",
    "nay", "do", "tu", "the", "nguoi", "duoc", "se", "da", "con", "nhu",
    "hon", "rat", "trong", "ra", "ve", "cac", "nhung", "khi", "sau", "truoc",
}


def _terms(text, limit=12):
    """Tach tu tho de gan TAG cho mot doan.

    CO Y KHONG dung diem IDF nhu `article_match_terms()` ben webui.py — module
    nay khong duoc phep import nguoc ve webui.py (chieu phu thuoc phai mot
    huong, video_understand khong biet gi ve webui). Day chi la nhan tam de
    xep hang so bo; ben ghep noi dung that su (media_match.py hoac lop DP)
    nen tu tinh diem khop tren van ban goc, dung dung danh sach nay lam
    trong tai cuoi cung.
    """
    t = unicodedata.normalize("NFD", (text or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    out, seen = [], set()
    for w in re.findall(r"[a-z0-9]+", t):
        if len(w) < 3 or w in _STOP_TERMS or w in seen:
            continue
        seen.add(w)
        out.append(w)
        if len(out) >= limit:
            break
    return out


def parse_vision_indexed(raw, n):
    """Nhu `parse_vision()` nhung doi hoi output THEO CHI SO KHUNG.

    Dung rieng cho `describe_segments()` — KHONG sua `parse_vision()`: nhanh
    Facebook con dung no cho MOT quan sat gop chung ca video, doi dang o do
    la lam vo 54 test da co cua tinh nang Facebook. Hai ham, hai dang JSON,
    dung cho hai muc dich khac nhau.

    So khung khop SAI thi nem loi — day la "parsing nghiem" theo dung yeu
    cau: khong co cach nao gan quan sat cho dung doan neu model tra ve thieu
    hoac thua phan tu so voi so anh da gui.
    """
    try:
        d = json.loads(_strip_fence(raw))
    except ValueError:
        raise AnalysisError(
            "Model phan tich hinh anh (theo doan) tra ve khong phai JSON "
            "hop le.") from None
    if not isinstance(d, dict):
        raise AnalysisError("Model tra ve sai kieu du lieu.")
    frames = d.get("frames")
    if not isinstance(frames, list) or len(frames) != n:
        got = len(frames) if isinstance(frames, list) else "?"
        raise AnalysisError(
            f"Model tra ve {got} khung, can dung {n} — khong khop so anh "
            f"da gui, khong the gan quan sat cho dung doan.")
    out = []
    for fr in frames:
        if not isinstance(fr, dict):
            raise AnalysisError("Mot phan tu trong 'frames' sai kieu du lieu.")
        row = {}
        for k in ("observations", "on_screen_text"):
            v = fr.get(k)
            if v is None:
                v = []
            if isinstance(v, str):
                v = [v]
            if not isinstance(v, list):
                raise AnalysisError(f"Truong '{k}' trong mot khung sai kieu.")
            row[k] = [" ".join(str(x).split())[:400] for x in v
                      if str(x or "").strip()][:10]
        out.append(row)
    unc = d.get("uncertainties")
    if unc is None:
        unc = []
    if isinstance(unc, str):
        unc = [unc]
    if not isinstance(unc, list):
        raise AnalysisError("Truong 'uncertainties' sai kieu du lieu.")
    return {"per_frame": out,
           "uncertainties": [" ".join(str(x).split())[:400] for x in unc
                             if str(x or "").strip()][:16]}


def describe_segments(frames, api, hint="", on_log=None):
    """MOT request vision cho TOAN BO khung dai dien cua moi doan.

    Nhu `describe_frames()` (mot request cho ca video) nhung yeu cau ket qua
    GAN THEO CHI SO khung — moi khung ung voi mot doan. Van chi mot lan goi
    API du co bao nhieu doan, dung nguyen tac cua bac thang Facebook
    ("mot request cho toan bo khung, khong phai mot request moi khung").
    """
    say = on_log or (lambda *_: None)
    if not api.get("key"):
        raise AnalysisError("Chua co khoa OpenAI API — khong phan tich duoc hinh.")
    if not frames:
        raise AnalysisError("Khong co khung hinh nao de phan tich.")
    parts = [{"type": "text", "text":
              (f"Video dài khoảng {hint} giây. " if hint else "")
              + f"Dưới đây là {len(frames)} khung, mỗi khung một đoạn, theo "
                f"đúng thứ tự thời gian."}]
    for i, f in enumerate(frames):
        data = Path(f["path"]).read_bytes()
        parts.append({"type": "text",
                      "text": f"Khung {i + 1}/{len(frames)} (đoạn tại giây {f['at']}):"})
        parts.append({"type": "image_url", "image_url": {
            "url": "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii"),
            "detail": "low"}})
    body = json.dumps({
        "model": api.get("vision_model") or api.get("model"),
        "messages": [{"role": "system", "content": SEGMENT_VISION_SYS},
                     {"role": "user", "content": parts}],
    }).encode("utf-8")
    base = (api.get("base") or "https://api.openai.com/v1").rstrip("/")
    say(f"gui {len(frames)} khung (theo doan) cho "
        f"{api.get('vision_model') or api.get('model')}...")
    raw = _post(base + "/chat/completions", api["key"], "application/json", body)
    try:
        d = json.loads(raw)
    except ValueError:
        raise AnalysisError("Model vision tra ve khong phai JSON.") from None
    ch = (d.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    if msg.get("refusal"):
        raise AnalysisError(f"Model tu choi phan tich video nay: {msg['refusal']}")
    txt = (msg.get("content") or "").strip()
    if not txt:
        fin = ch.get("finish_reason")
        raise AnalysisError(f"Model vision tra ve rong (finish_reason={fin}).")
    return parse_vision_indexed(txt, len(frames))


def _confidence(seg):
    """Uoc luong THO — 4 muc theo co transcript/visual hay khong.

    CHUA HIEU CHINH BANG FIXTURE. Day la mot khoi diem co thu tu hop ly
    (co-ca-hai > chi-tieng > chi-hinh > khong-gi), KHONG phai con so da do
    tren du lieu that. Dung dung con so nay lam nguong AUTO_PASS/FAIL_SAFE
    mot minh — ben tieu thu phai tu hieu chinh theo fixture that, dung nguyen
    tac da thong nhat ("nguong phai hieu chinh bang fixture, khong tu bia").
    """
    has_t = bool(seg.get("transcript"))
    v = seg.get("visual") or {}
    has_v = bool(v.get("observations") or v.get("on_screen_text"))
    if has_t and has_v:
        return 0.85
    if has_t:
        return 0.6
    if has_v:
        return 0.45
    return 0.15


def build_media_segments(video, workdir, api, on_log=None, on_proc=None,
                         stop=None):
    """Chia MOT video nguon thanh cac doan, moi doan mang transcript/visual
    rieng. Tra ve:

        {"schema": MEDIA_SCHEMA, "segments": [{"source_start", "source_end",
         "transcript", "visual", "tags", "confidence"}, ...],
         "steps": [...], "errors": [...], "media": {...}}

    KHONG doc/ghi cache — ben goi (ngoai pham vi file nay) tu quyet dinh luc
    nao goi ham nay (sau khi kiem `media_cache_valid()` khong con hop le) va
    ghi ket qua bang `media_cache_payload()`.
    """
    say = on_log or (lambda *_: None)
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    media = probe_media(video)
    dur = media["duration"]
    result = {"schema": MEDIA_SCHEMA, "segments": [], "steps": [],
             "errors": [], "media": media}
    if dur <= 0:
        result["errors"].append("Khong doc duoc do dai video.")
        return result
    if dur > FB_ANALYSIS_MAX_SECONDS:
        result["errors"].append(
            f"Video dai {int(dur)}s, vuot tran phan tich "
            f"{FB_ANALYSIS_MAX_SECONDS}s — bo qua chia doan.")
        result["steps"].append("qua_dai_bo_qua")
        return result

    say("dang tim ranh gioi canh trong video...")
    bounds = segment_bounds(video, dur, on_proc=on_proc)
    result["steps"].append(f"shot_{len(bounds)}")
    segs = [{"source_start": a, "source_end": b, "transcript": None,
            "visual": None, "tags": [], "confidence": 0.0}
           for a, b in bounds]

    if media["has_audio"]:
        n_spoken = 0
        for i, (a, b) in enumerate(bounds):
            if stop and stop():
                raise AnalysisError("cancelled")
            aud = extract_audio(video, work / f"seg{i:02d}.mp3",
                                start=a, end=b, on_proc=on_proc)
            try:
                ok_speech, _spoken, _total = has_speech(aud, on_proc=on_proc)
                if ok_speech:
                    n_spoken += 1
                    try:
                        tq = transcribe(aud, api, on_log=say)
                        # `ok` la nguong cua CA MOT VIDEO (FB_TRANSCRIPT_MIN_*),
                        # khong hop cho mot doan vai giay — giu chu du no
                        # ngan, chi bo khi that su rong.
                        if tq.get("text"):
                            segs[i]["transcript"] = tq["text"]
                    except AnalysisError as e:
                        result["errors"].append(f"doan {i}: {e}")
            finally:
                aud.unlink(missing_ok=True)
        result["steps"].append(f"transcript_theo_doan_{n_spoken}")
    else:
        result["steps"].append("khong_co_audio")

    say("dang chon khung dai dien cho tung doan...")
    times = [round((a + b) / 2, 2) for a, b in bounds]
    if stop and stop():
        raise AnalysisError("cancelled")
    frames = grab_frames(video, work / "frames", times, on_proc=on_proc,
                         stop=stop)
    if len(frames) == len(bounds):
        try:
            vis = describe_segments(frames, api, hint=str(int(dur)), on_log=say)
            for i, fr in enumerate(vis.get("per_frame") or []):
                segs[i]["visual"] = fr
                segs[i]["tags"] = _terms(
                    " ".join((fr.get("observations") or [])
                            + (fr.get("on_screen_text") or [])
                            + ([segs[i]["transcript"]] if segs[i]["transcript"] else [])))
            result["steps"].append("vision_theo_doan")
        except AnalysisError as e:
            result["errors"].append(str(e))
            result["steps"].append("vision_loi")
    elif frames:
        result["errors"].append(
            f"Chi trich duoc {len(frames)}/{len(bounds)} khung dai dien — "
            f"bo qua vision cho video nay.")
    fdir = work / "frames"
    if fdir.is_dir():
        for p in fdir.glob("*.jpg"):
            p.unlink(missing_ok=True)
        try:
            fdir.rmdir()
        except OSError:
            pass

    for s in segs:
        s["confidence"] = round(_confidence(s), 2)
    result["segments"] = segs
    return result


# --------------------------------------------------------------- van tay cache
def sha16(path):
    """16 ky tu dau cua SHA-256 file — van tay cache theo NOI DUNG, khong
    theo ten/URL. Cung cong thuc voi `_sha_file()`/`video_filename()` ben
    webui.py/facebook_import.py, giu do dai 16 cho khop quy uoc dat ten thu
    muc cache (`_media/<sha16>.json`)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()[:16]


def media_cache_payload(video, api, result):
    """Goi du lieu san sang de GHI ra `_media/<sha16(video)>.json`.

    Ham nay khong dong cham dia — chi dung tay dict theo dung schema thoa
    thuan, cung khuon voi `fb_save_cache()` ben webui.py."""
    return {"schema": MEDIA_SCHEMA, "video_sha256": sha16(video),
           "model": {"transcribe": api.get("transcribe_model"),
                     "vision": api.get("vision_model")},
           "segments": result.get("segments") or [],
           "steps": result.get("steps") or [],
           "errors": result.get("errors") or [],
           "media": result.get("media") or {}}


def media_cache_valid(cache, video, api):
    """Cache doc tu `_media/<sha16>.json` con dung khong.

    Van tay la SHA-256 CUA CHINH FILE VIDEO, khong phai ten hay URL — bai hoc
    da tra gia mot lan roi o cache Facebook (`fb_cached()` ben webui.py):
    Facebook/nguoi dung co the thay video ma van giu nguyen ten. Doi model
    (transcribe hoac vision) cung lam cache het han — hai model khac nhau ra
    ket qua khong so sanh duoc voi nhau.

    Khong doc dia gi khac ngoai chinh `video` de tinh sha16 — moi I/O cache
    con lai (doc/ghi file JSON, thu muc `_media/`) thuoc ve ben goi.
    """
    if not isinstance(cache, dict) or cache.get("schema") != MEDIA_SCHEMA:
        return False
    try:
        if cache.get("video_sha256") != sha16(video):
            return False
    except OSError:
        return False
    return cache.get("model") == {"transcribe": api.get("transcribe_model"),
                                  "vision": api.get("vision_model")}
