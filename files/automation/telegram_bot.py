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
import threading
import time
import uuid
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
FLOW_FILE = ROOT / ".telegram-publish-flows.json"
FLOW_LOCK = threading.Lock()
SYNC_CAP = False  # Dat True trong test de chay dong bo
WEBUI = "http://127.0.0.1:8799"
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

    def text(self, chat_id, text, keyboard=None):
        data = {"chat_id": chat_id, "text": text}
        if keyboard:
            data["reply_markup"] = json.dumps({"inline_keyboard": keyboard},
                                                ensure_ascii=False)
        result = self.call("sendMessage", data)
        log(f"sent text chat_id={chat_id} message_id={(result or {}).get('message_id')}")
        return result

    def video(self, chat_id, path, caption="", keyboard=None):
        path = Path(path)
        boundary = "----make-tiktok-telegram"
        # Khai ro hinh hoc thay vi de client Telegram tu doan tu thumbnail.
        # File render da la SAR 1:1 / DAR 9:16; width+height giu dung ty le
        # ngay ca tren client dung khung placeholder truoc khi doc het MP4.
        fields = {"chat_id": str(chat_id), "caption": caption[:1024],
                  "width": "1080", "height": "1920",
                  "supports_streaming": "true"}
        if keyboard:
            fields["reply_markup"] = json.dumps({"inline_keyboard": keyboard},
                                                  ensure_ascii=False)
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

    def answer_callback(self, callback_id, text=""):
        return self.call("answerCallbackQuery", {
            "callback_query_id": callback_id, "text": text[:180]})

    def clear_keyboard(self, chat_id, message_id):
        return self.call("editMessageReplyMarkup", {
            "chat_id": chat_id, "message_id": message_id,
            "reply_markup": json.dumps({"inline_keyboard": []})})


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
# = telegram_worker.WORKER_BUDGET (8700) + 300s du, dung nhu ghi chu tren.
# 6000 la con so CU va no khong du: rieng hai lan wait_job() da la 5400,
# con vong tim source thi truoc day khong co tran nao. Bat dang thuc nay
# duoc test_telegram_worker.py giu, khoi phai nho cong tay.
WORKER_TIMEOUT = 9000

# Telegram chi la kenh xem truoc. File lon da nam trong PublisherStore de
# extension TikTok Studio doc truc tiep tren may, nen khong can ep upload.
TELEGRAM_VIDEO_MAX = 49 * 1024 * 1024


def worker_argv(command):
    """Tach TELEGRAM_WORKER_COMMAND va kiem no co that tren may nay khong.

    Sau mot lan chuyen may, bien nay con tro vao `/Users/mac/...` — home cua
    MAY CU — nen moi yeu cau video deu chet ngay tu subprocess. Loi tho luc do
    la mot dong `can't open file` cua Python lot giua stderr, khong noi duoc
    phai sua o dau. Kiem ngay tai day de cau bao chi thang vao bien can sua.
    """
    argv = shlex.split(command or "")
    if not argv:
        raise RuntimeError("Chưa đặt TELEGRAM_WORKER_COMMAND")
    if not Path(argv[0]).is_file():
        raise RuntimeError(
            f"TELEGRAM_WORKER_COMMAND: không có trình thông dịch {argv[0]!r}")
    script = next((x for x in argv[1:] if x.endswith(".py")), None)
    if script and not Path(script).is_file():
        raise RuntimeError(
            f"TELEGRAM_WORKER_COMMAND: không thấy worker {script!r} — "
            "sửa lại đường dẫn trong .env.telegram")
    return argv


def run_worker(command, url, caption_from_hook=False):
    argv = worker_argv(command) + [url]
    if caption_from_hook:
        argv.append("--caption-from-hook")
    proc = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True,
                          timeout=WORKER_TIMEOUT)
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout or
                            "worker dựng video thất bại").strip()[-600:])
    lines = [x.strip() for x in proc.stdout.splitlines() if x.strip()]
    if not lines:
        raise RuntimeError("worker không trả đường dẫn MP4")
    try:
        meta = json.loads(lines[-1])
    except (ValueError, TypeError):
        meta = {"video_path": lines[-1]}
    output = Path(meta.get("video_path") or "").expanduser().resolve()
    if not output.is_file() or output.suffix.lower() != ".mp4":
        raise RuntimeError("worker trả kết quả không phải MP4")
    meta["video_path"] = str(output)
    return meta


def load_flows():
    with FLOW_LOCK:
        try:
            data = json.loads(FLOW_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}


def save_flows(flows):
    with FLOW_LOCK:
        tmp = FLOW_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(flows, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        os.replace(tmp, FLOW_FILE)


def publisher_command(job_id, command_token, action):
    body = json.dumps({"job_id": job_id, "command_token": command_token,
                       "action": action}).encode("utf-8")
    req = urllib.request.Request(WEBUI + "/api/tiktok/telegram-command",
                                 data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read()).get("error")
        except Exception:
            detail = None
        raise RuntimeError(detail or f"WebUI HTTP {exc.code}") from None


def send_publish_prompt(tg, chat_id, flow_id, video_path):
    """Moi ra lenh publish; preview Telegram chi la tuy chon."""
    keyboard = [[
        {"text": "Đặt lịch", "callback_data": f"pub:s:{flow_id}"},
        {"text": "Đăng luôn", "callback_data": f"pub:y:{flow_id}"},
    ]]
    caption = ("Video đã dựng xong.\n"
               "Anh muốn đặt lịch tiếp theo cho video hay đăng luôn?")
    path = Path(video_path)
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    if size > TELEGRAM_VIDEO_MAX:
        mb = size / (1024 * 1024)
        tg.text(chat_id,
                f"Video đã dựng xong ({mb:.1f} MB) và đã nằm trong hàng chờ "
                "TikTok Studio. File quá lớn nên bot bỏ qua bước gửi video "
                "qua Telegram.\nAnh muốn đặt lịch tiếp theo hay đăng luôn?",
                keyboard)
        return "skipped_large"
    try:
        tg.video(chat_id, path, caption, keyboard)
        return "sent"
    except Exception as exc:
        # Job publisher da tao xong. Loi preview khong duoc bien render thanh
        # failed va cung khong duoc lam mat hai nut ra lenh cho extension.
        log(f"telegram preview upload error: {exc}")
        tg.text(chat_id,
                "Video đã dựng xong và đã nằm trong hàng chờ TikTok Studio. "
                "Không gửi được bản xem trước qua Telegram: " + str(exc)[:300]
                + "\nAnh muốn đặt lịch tiếp theo hay đăng luôn?",
                keyboard)
        return "fallback_text"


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
    flow_id = uuid.uuid4().hex[:12]
    flows = load_flows()
    flows[flow_id] = {"chat_id": chat_id, "url": url,
                      "status": "waiting_caption", "created_at": time.time()}
    save_flows(flows)
    tg.text(chat_id,
            "Anh có lấy nội dung trong ảnh Hook làm caption đăng TikTok không?",
            [[{"text": "Có", "callback_data": f"cap:y:{flow_id}"},
              {"text": "Không", "callback_data": f"cap:n:{flow_id}"}]])


def handle_callback(tg, values, allowed, query):
    message = query.get("message") or {}
    chat_id = int((message.get("chat") or {}).get("id") or 0)
    callback_id = str(query.get("id") or "")
    data = str(query.get("data") or "")
    if chat_id not in allowed:
        log(f"blocked callback chat_id={chat_id}")
        if callback_id:
            tg.answer_callback(callback_id, "Không có quyền")
        return
    match = re.fullmatch(r"(cap|pub):([yns]):([a-f0-9]{12})", data)
    if not match:
        tg.answer_callback(callback_id, "Nút không hợp lệ")
        return
    kind, choice, flow_id = match.groups()
    flows = load_flows()
    flow = flows.get(flow_id)
    if not flow or int(flow.get("chat_id") or 0) != chat_id:
        tg.answer_callback(callback_id, "Yêu cầu đã hết hạn")
        return
    worker = values.get("TELEGRAM_WORKER_COMMAND", "").strip()

    if kind == "cap":
        if flow.get("status") != "waiting_caption":
            tg.answer_callback(callback_id, "Lựa chọn này đã được xử lý")
            return
        use_hook = choice == "y"
        flow.update(status="building", caption_from_hook=use_hook,
                    updated_at=time.time())
        save_flows(flows)
        log(f"cap confirmed flow_id={flow_id} use_hook={use_hook} url={flow.get('url')}")
        try:
            tg.answer_callback(callback_id, "Đã xác nhận caption")
        except Exception as exc:
            log(f"answer_callback error: {exc}")
        try:
            tg.clear_keyboard(chat_id, message.get("message_id"))
        except Exception as exc:
            log(f"clear_keyboard error: {exc}")
        try:
            tg.text(chat_id, ("Đã lấy caption từ Hook. " if use_hook else
                              "Đã để trống caption TikTok. ") + "Bắt đầu dựng video…")
        except Exception as exc:
            log(f"send building text error: {exc}")

        # Khong block polling: chay worker tren thread rieng.
        def _build():
            try:
                meta = run_worker(worker, flow["url"], use_hook)
                required = ("publish_job_id", "command_token", "video_path")
                if any(not meta.get(k) for k in required):
                    raise RuntimeError("worker chưa trả đủ metadata đăng TikTok")
                cur = load_flows()
                cur_flow = cur.get(flow_id) or {}
                cur_flow.update(meta, status="waiting_publish", updated_at=time.time())
                cur[flow_id] = cur_flow
                save_flows(cur)
                log(f"worker done flow_id={flow_id} publish_job_id={meta.get('publish_job_id')}")
                preview = send_publish_prompt(tg, chat_id, flow_id, meta["video_path"])
                cur2 = load_flows()
                cf2 = cur2.get(flow_id) or {}
                cf2.update(telegram_preview=preview, updated_at=time.time())
                cur2[flow_id] = cf2
                save_flows(cur2)
            except Exception as exc:
                log(f"worker error flow_id={flow_id}: {exc}")
                cur = load_flows()
                cf = cur.get(flow_id) or flow
                cf.update(status="failed", error=str(exc)[:700],
                            updated_at=time.time())
                cur[flow_id] = cf
                save_flows(cur)
                try:
                    tg.text(chat_id, "Dựng video thất bại: " + str(exc)[:700])
                except Exception as e2:
                    log(f"send failed text error: {e2}")

        if SYNC_CAP:
            _build()
        else:
            threading.Thread(target=_build, daemon=True).start()
        return

    if flow.get("status") != "waiting_publish":
        tg.answer_callback(callback_id, "Lệnh đăng này đã được xử lý")
        return
    action = "schedule" if choice == "s" else "publish_now"
    try:
        publisher_command(flow["publish_job_id"], flow["command_token"], action)
        flow.update(status="dispatched", publish_action=action,
                    updated_at=time.time())
        save_flows(flows)
        tg.answer_callback(callback_id, "Đã chuyển lệnh cho extension")
        try:
            tg.clear_keyboard(chat_id, message.get("message_id"))
        except Exception:
            pass
        if action == "schedule":
            at = flow.get("scheduled_at") or "khung giờ tiếp theo"
            tg.text(chat_id, "Đã xếp lịch trên máy lúc " + at
                    + ". Đến giờ extension mới upload và đăng Now trên TikTok. "
                      "Anh vẫn có thể bấm Đăng luôn trong popup.")
        else:
            tg.text(chat_id, "Đã chuyển lệnh Đăng luôn cho extension. Theo dõi trạng thái trên popup TikTok Publisher.")
    except Exception as exc:
        log(f"publisher command error: {exc}")
        tg.answer_callback(callback_id, "Chưa chuyển được lệnh")
        tg.text(chat_id, "Không chuyển được lệnh cho extension: " + str(exc)[:500])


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
                "allowed_updates": json.dumps(["message", "callback_query"]),
            }, timeout=65)
            for update in updates or []:
                offset = max(offset, int(update.get("update_id", 0)) + 1)
                save_offset(offset)
                if isinstance(update.get("message"), dict):
                    handle(tg, values, allowed, update["message"])
                elif isinstance(update.get("callback_query"), dict):
                    handle_callback(tg, values, allowed, update["callback_query"])
        except KeyboardInterrupt:
            break
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read().decode()[:300]
            except Exception:
                body = ""
            log(f"telegram HTTP {exc.code} {body}")
            time.sleep(5)
        except Exception as exc:
            log(f"loop error: {exc}")
            time.sleep(3)


if __name__ == "__main__":
    main()
