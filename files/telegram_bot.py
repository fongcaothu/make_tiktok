#!/usr/bin/env python3
"""Telegram front door for make_tiktok (stdlib only).

Secrets live in ``.env.telegram`` and are never logged.  The bot accepts only
configured chat IDs, persists update offsets, and can hand URLs to a separate
worker command via ``TELEGRAM_WORKER_COMMAND``.  The worker prints the final
MP4 path on its last non-empty stdout line.
"""

import json
import os
import re
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


HERE = Path(__file__).resolve().parent
# Repo: script nam trong `files/`, config nam o parent. LaunchAgent runtime:
# script va config duoc copy cung mot thu muc ngoai Desktop de tranh macOS TCC.
#
# TUNG doan bang is_file(): (HERE / ".env.telegram").is_file(). Pathlib nuot
# MOI OSError thanh False (khong chi FileNotFoundError) — nen mot lan stat()
# bi TCC/race lam gian doan la ROOT nhay sang HERE.parent, .env.telegram
# "bien mat", process crash roi KeepAlive nap lai. Do CHINH LA
# `/Users/mac/Library/Logs/make_tiktok-telegram.err`: FileNotFoundError lien
# tuc tren HERE.parent trong khi file that van nam yen o HERE, quyen 600,
# khong doi tu 14:54. Doan bang cach nay tung "tinh cach" (co luc chay dung
# vai gio) dung y het kieu loi TCC im lang.
#
# Sua: doc ROOT tu bien moi truong `TELEGRAM_ROOT` — plist khai thang, khong
# con phai doan qua mot phep stat co the that bai. HERE.parent chi con la
# duong lui khi chay truc tiep tu repo (dev, chua deploy, khong co bien nay).
_env_root = os.environ.get("TELEGRAM_ROOT", "").strip()
if _env_root:
    ROOT = Path(_env_root)
elif (HERE / ".env.telegram").is_file():
    ROOT = HERE
else:
    ROOT = HERE.parent
ENV_FILE = ROOT / ".env.telegram"
STATE_FILE = ROOT / ".telegram-offset.json"
LOG_FILE = ROOT / ".telegram-bot.log"
URL_RE = re.compile(r"https?://\S+", re.I)


def load_env(path=ENV_FILE):
    values = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        # Chi bo ngoac khi TOAN BO gia tri duoc boc cung mot cap. `strip('"')`
        # cu tung xoa rieng dau `"` CUOI cua lenh dang:
        #   /usr/bin/python3 "/duong dan co khoang trang/worker.py"
        # bien no thanh lenh thieu ngoac va shlex bao "No closing quotation".
        if len(value) >= 2 and value[0] == value[-1] \
                and value[0] in ('"', "'"):
            value = value[1:-1]
        values[key.strip()] = value
    token = values.get("TELEGRAM_BOT_TOKEN", "")
    allowed = {int(x.strip()) for x in
               values.get("TELEGRAM_ALLOWED_CHAT_IDS", "").split(",")
               if x.strip().lstrip("-").isdigit()}
    if not token or not allowed:
        raise RuntimeError("Thiếu TELEGRAM_BOT_TOKEN hoặc TELEGRAM_ALLOWED_CHAT_IDS")
    return values, token, allowed


class Telegram:
    def __init__(self, token):
        self.base = f"https://api.telegram.org/bot{token}/"

    def call(self, method, data=None, timeout=70):
        body = urllib.parse.urlencode(data or {}).encode() if data else None
        req = urllib.request.Request(self.base + method, data=body)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result = json.loads(response.read())
        if not result.get("ok"):
            raise RuntimeError(result.get("description") or "Telegram API lỗi")
        return result.get("result")

    def text(self, chat_id, text):
        result = self.call("sendMessage", {"chat_id": chat_id, "text": text})
        log(f"sent text chat_id={chat_id} message_id={(result or {}).get('message_id')}")
        return result

    def video(self, chat_id, path, caption=""):
        path = Path(path)
        boundary = "----make-tiktok-telegram"
        # Khai ro hinh hoc thay vi de client Telegram tu doan tu thumbnail.
        # File render da la SAR 1:1 / DAR 9:16; width+height giu dung ty le
        # ngay ca tren client dung khung placeholder truoc khi doc het MP4.
        fields = {"chat_id": str(chat_id), "caption": caption[:1024],
                  "width": "1080", "height": "1920",
                  "supports_streaming": "true"}
        body = bytearray()
        for key, value in fields.items():
            body.extend((f"--{boundary}\r\nContent-Disposition: form-data; "
                         f"name=\"{key}\"\r\n\r\n{value}\r\n").encode())
        body.extend((f"--{boundary}\r\nContent-Disposition: form-data; "
                     f"name=\"video\"; filename=\"{path.name}\"\r\n"
                     "Content-Type: video/mp4\r\n\r\n").encode())
        body.extend(path.read_bytes())
        body.extend(f"\r\n--{boundary}--\r\n".encode())
        req = urllib.request.Request(
            self.base + "sendVideo", data=bytes(body),
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.loads(response.read())
        if not result.get("ok"):
            raise RuntimeError(result.get("description") or "Không gửi được video")
        sent = result.get("result")
        log(f"sent video chat_id={chat_id} message_id={(sent or {}).get('message_id')}")
        return sent


def log(message):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}\n"
    with LOG_FILE.open("a", encoding="utf-8") as stream:
        stream.write(line)


def load_offset():
    try:
        return int(json.loads(STATE_FILE.read_text()).get("offset", 0))
    except (OSError, ValueError, TypeError):
        return 0


def save_offset(offset):
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps({"offset": offset}), encoding="utf-8")
    os.replace(tmp, STATE_FILE)


# Phai lon hon TONG cac wait_job() ben telegram_worker.py, khong phai chi
# bang muc render. Worker cho toi 1800s job nhap bai + 240s auto-sources +
# 3600s job render + ~300s tai file ve = ~5940s o kich ban cham nhung VAN
# THANH CONG. Timeout o day tung dat = 3600 (dung bang mot minh wait_job cua
# render) nen mot lan nhap bai + render deu cham la subprocess bi giet giua
# chung: telegram_worker.py van dang cho webui tra ket qua, con o day da nem
# TimeoutExpired roi bao that bai cho nguoi dung — trong khi job ben webui
# (JOBS trong webui.py) van chay tiep, ffmpeg render xong ma khong ai lay ve.
# Sua hai cho neu doi wait_job() ben telegram_worker.py: tong cong lai roi
# cong them it nhat 300s du.
WORKER_TIMEOUT = 6000


def run_worker(command, url):
    argv = shlex.split(command) + [url]
    proc = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True,
                          timeout=WORKER_TIMEOUT)
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout or
                            "worker dựng video thất bại").strip()[-600:])
    lines = [x.strip() for x in proc.stdout.splitlines() if x.strip()]
    if not lines:
        raise RuntimeError("worker không trả đường dẫn MP4")
    output = Path(lines[-1]).expanduser().resolve()
    if not output.is_file() or output.suffix.lower() != ".mp4":
        raise RuntimeError("worker trả kết quả không phải MP4")
    return output


def handle(tg, values, allowed, message):
    chat_id = int((message.get("chat") or {}).get("id") or 0)
    if chat_id not in allowed:
        log(f"blocked chat_id={chat_id}")
        return
    text = str(message.get("text") or "").strip()
    log(f"received chat_id={chat_id} message_id={message.get('message_id')} "
        f"kind={'command' if text.startswith('/') else 'url' if URL_RE.search(text) else 'text'}")
    if text.startswith("/start"):
        tg.text(chat_id, "Bot đã sẵn sàng. Gửi một link bài viết/video để dựng clip.")
        return
    if text.startswith("/status"):
        worker = bool(values.get("TELEGRAM_WORKER_COMMAND"))
        tg.text(chat_id, "Bot Telegram: đang chạy\nWorker tự động: " +
                ("đã cấu hình" if worker else "chưa cấu hình"))
        return
    if text.startswith("/testvideo"):
        demo = ROOT / "outputs" / "bitcoin-defi-final.mp4"
        if not demo.is_file():
            tg.text(chat_id, "Chưa có video kiểm thử trên máy.")
        else:
            tg.video(chat_id, demo, "Video kiểm thử từ make_tiktok")
        return
    match = URL_RE.search(text)
    if not match:
        tg.text(chat_id, "Hãy gửi một URL bắt đầu bằng http:// hoặc https://")
        return
    worker = values.get("TELEGRAM_WORKER_COMMAND", "").strip()
    if not worker:
        tg.text(chat_id, "Đã nhận link nhưng worker dựng tự động chưa được cấu hình.")
        log(f"url deferred chat_id={chat_id} reason=no_worker")
        return
    url = match.group(0).rstrip(".,);]")
    tg.text(chat_id, "Đã nhận link. Bắt đầu dựng video…")
    try:
        output = run_worker(worker, url)
        tg.video(chat_id, output, "Video đã dựng xong")
    except Exception as exc:
        log(f"worker error: {exc}")
        tg.text(chat_id, "Dựng video thất bại: " + str(exc)[:700])


def load_env_retry(tries=3, delay=1.0):
    """Luoi an toan thu hai: neu van dinh mot OSError thoang qua luc khoi
    dong (TCC/race, xem chu thich o ROOT phia tren) thi thu lai vai lan thay
    vi crash ngay — KeepAlive se nap lai process cho ca vong lap nay, ton hon
    han la doi 1-2s tai cho."""
    last = None
    for i in range(tries):
        try:
            return load_env()
        except OSError as exc:
            last = exc
            if i + 1 < tries:
                time.sleep(delay)
    raise last


def main():
    values, token, allowed = load_env_retry()
    tg = Telegram(token)
    offset = load_offset()
    log("started")
    while True:
        try:
            updates = tg.call("getUpdates", {
                "offset": offset, "timeout": 50,
                "allowed_updates": json.dumps(["message"]),
            }, timeout=65)
            for update in updates or []:
                offset = max(offset, int(update.get("update_id", 0)) + 1)
                save_offset(offset)
                if isinstance(update.get("message"), dict):
                    handle(tg, values, allowed, update["message"])
        except KeyboardInterrupt:
            break
        except urllib.error.HTTPError as exc:
            log(f"telegram HTTP {exc.code}")
            time.sleep(5)
        except Exception as exc:
            log(f"loop error: {exc}")
            time.sleep(3)


if __name__ == "__main__":
    main()
