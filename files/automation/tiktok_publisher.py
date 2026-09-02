"""Hang cho dang TikTok cuc bo cho make_tiktok.

Module doc lap voi WebUI de logic xep lich/test khong phai khoi dong server.
Khong luu cookie hay token TikTok; Chrome profile tu giu phien dang nhap.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


TZ_NAME = "Asia/Ho_Chi_Minh"
TZ = ZoneInfo(TZ_NAME)
SLOTS = (9, 10, 11, 12, 13, 14, 15, 16, 20)
ACTIVE = {"claimed", "opening_studio", "checking_account", "uploading",
          "processing", "filling_metadata", "scheduling_on_tiktok",
          "ready_to_publish", "publishing"}
TERMINAL = {"published", "scheduled_on_tiktok", "cancelled", "failed_final"}
WAITING = {"queued", "failed_retryable", "manual_action_required",
           "login_required", "account_mismatch", "captcha_required"}


def iso(dt=None):
    return (dt or datetime.now(TZ)).astimezone(TZ).isoformat(timespec="seconds")


def parse_dt(value):
    dt = datetime.fromisoformat(value)
    return dt.replace(tzinfo=TZ) if dt.tzinfo is None else dt.astimezone(TZ)


def normalize_username(value):
    return str(value or "").strip().lstrip("@").lower()


def next_slots(start, count):
    """Tra count moc tuong lai, bat dau tu slot dau tien lon hon start."""
    start = start.astimezone(TZ)
    out, day = [], start.date()
    while len(out) < count:
        for hour in SLOTS:
            at = datetime(day.year, day.month, day.day, hour, tzinfo=TZ)
            if at > start:
                out.append(at)
                if len(out) == count:
                    return out
        day += timedelta(days=1)
    return out


class PublisherStore:
    def __init__(self, root, now=None):
        self.root = Path(root)
        self.path = self.root / "state.json"
        self.backup = self.root / "state.backup.json"
        self.lock = threading.RLock()
        self._now = now or (lambda: datetime.now(TZ))
        self.data = self._load()

    def now(self):
        dt = self._now()
        return dt.replace(tzinfo=TZ) if dt.tzinfo is None else dt.astimezone(TZ)

    def defaults(self):
        return {
            "version": 1,
            "config": {
                "timezone": TZ_NAME,
                "slots": list(SLOTS),
                "auto_queue": True,
                "publisher_mode": "manual_control",
                "expected_username": "",
                "pairing_code": f"{secrets.randbelow(1000000):06d}",
                "token_hash": "",
            },
            "connection": {},
            "jobs": [],
            "events": [],
        }

    def _load(self):
        self.root.mkdir(parents=True, exist_ok=True)
        for candidate in (self.path, self.backup):
            try:
                raw = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(raw, dict) and isinstance(raw.get("jobs"), list):
                    base = self.defaults()
                    base.update(raw)
                    base["config"].update(raw.get("config") or {})
                    return base
            except (OSError, ValueError):
                pass
        data = self.defaults()
        self.data = data
        self.save()
        return data

    def save(self):
        with self.lock:
            self.root.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(self.data, ensure_ascii=False, indent=2)
            tmp = self.root / f"state.{os.getpid()}.tmp"
            tmp.write_text(payload, encoding="utf-8")
            if self.path.exists():
                try:
                    self.backup.write_bytes(self.path.read_bytes())
                except OSError:
                    pass
            os.replace(tmp, self.path)

    def event(self, kind, job=None, detail=""):
        self.data["events"].append({"at": iso(self.now()), "kind": kind,
                                    "job_id": job, "detail": str(detail)[:500]})
        del self.data["events"][:-500]

    def config(self, changes=None):
        with self.lock:
            if changes:
                allowed = {"auto_queue", "publisher_mode", "expected_username"}
                for key in allowed:
                    if key in changes:
                        self.data["config"][key] = changes[key]
                if self.data["config"]["publisher_mode"] not in (
                        "manual_control", "automatic_immediate"):
                    raise ValueError("publisher_mode khong hop le")
                self.data["config"]["expected_username"] = normalize_username(
                    self.data["config"].get("expected_username"))
                self.save()
            out = dict(self.data["config"])
            out.pop("pairing_code", None)
            out.pop("token_hash", None)
            return out

    def pair(self, code):
        with self.lock:
            if not secrets.compare_digest(str(code or ""),
                                          self.data["config"]["pairing_code"]):
                raise PermissionError("Ma ket noi khong dung")
            token = secrets.token_urlsafe(32)
            self.data["config"]["token_hash"] = hashlib.sha256(
                token.encode()).hexdigest()
            self.event("paired")
            self.save()
            return token

    def authorized(self, token):
        got = hashlib.sha256(str(token or "").encode()).hexdigest()
        want = self.data["config"].get("token_hash") or "-"
        return secrets.compare_digest(got, want)

    def fingerprint(self, path):
        p = Path(path).resolve()
        st = p.stat()
        return hashlib.sha256(f"{p}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()

    def reschedule(self):
        pending = [j for j in self.data["jobs"] if j["status"] in WAITING]
        pending.sort(key=lambda j: (j["queued_at"], int(j.get("queue_seq") or 0),
                                    j["id"]))
        slots = next_slots(self.now(), len(pending))
        for job, at in zip(pending, slots):
            job["scheduled_at"] = iso(at)

    def enqueue(self, video_path, project_path="", caption=None, name="",
                channel_id="default"):
        with self.lock:
            p = Path(video_path).resolve()
            if not p.is_file() or p.suffix.lower() != ".mp4" or p.stat().st_size <= 0:
                raise ValueError("File MP4 khong hop le")
            fp = self.fingerprint(p)
            old = next((j for j in self.data["jobs"] if j["fingerprint"] == fp
                        and j["status"] != "cancelled"), None)
            if old:
                return old, False
            now = iso(self.now())
            command_token = secrets.token_urlsafe(24)
            job = {
                "id": uuid.uuid4().hex,
                "queue_seq": max((int(j.get("queue_seq") or 0)
                                  for j in self.data["jobs"]), default=0) + 1,
                "channel_id": channel_id,
                "expected_username": normalize_username(
                    self.data["config"].get("expected_username")),
                "video_path": str(p), "video_name": name or p.stem,
                "project_path": str(project_path or ""),
                "caption": p.stem if caption is None else str(caption),
                "fingerprint": fp, "queued_at": now, "scheduled_at": "",
                "status": "queued", "action": "", "requested_action": "",
                "requested_at": "", "attempt_count": 0,
                "last_error": "", "lease_owner": "", "lease_token_hash": "",
                "command_token_hash": hashlib.sha256(command_token.encode()).hexdigest(),
                "lease_expires_at": "", "started_at": "", "uploaded_at": "",
                "submitted_at": "", "tiktok_scheduled_at": "",
                "published_at": "", "created_at": now, "updated_at": now,
            }
            self.data["jobs"].append(job)
            self.reschedule()
            self.event("enqueued", job["id"], job["scheduled_at"])
            self.save()
            result = dict(job)
            result["command_token"] = command_token
            return result, True

    def queue(self):
        with self.lock:
            self.expire_leases()
            rows = [dict(j) for j in sorted(self.data["jobs"],
                    key=lambda x: (x.get("scheduled_at") or "9999", x["queued_at"]))
                    if j["status"] not in TERMINAL or j["status"] == "scheduled_on_tiktok"]
            for row in rows:
                row.pop("command_token_hash", None)
                row.pop("lease_token_hash", None)
            return rows

    def connection(self):
        c = dict(self.data.get("connection") or {})
        fresh = False
        try:
            fresh = self.now() - parse_dt(c.get("last_verified_at", "")) < timedelta(minutes=5)
        except (ValueError, TypeError):
            pass
        expected = normalize_username(self.data["config"].get("expected_username"))
        detected = normalize_username(c.get("detected_username"))
        matches = None if not (expected and detected) else expected == detected
        # Chrome Profile đang giữ phiên TikTok nào thì dùng chính phiên đó.
        # Username chỉ để hiển thị tham khảo, tuyệt đối không chặn việc đăng.
        connected = bool(fresh and c.get("studio_reachable") and c.get("logged_in"))
        return {**c, "expected_username": expected, "detected_username": detected,
                "account_matches": matches, "fresh": fresh, "connected": connected}

    def report_connection(self, body):
        with self.lock:
            self.data["connection"] = {
                "instance_id": str(body.get("instance_id") or "")[:100],
                "studio_reachable": bool(body.get("studio_reachable")),
                "logged_in": bool(body.get("logged_in")),
                "detected_username": normalize_username(body.get("detected_username")),
                "reason": str(body.get("reason") or "")[:300],
                "last_seen_at": iso(self.now()),
                "last_verified_at": iso(self.now()) if body.get("verified") else "",
            }
            self.save()
            return self.connection()

    def bind_account(self, username):
        with self.lock:
            name = normalize_username(username)
            detected = normalize_username(self.data.get("connection", {}).get(
                "detected_username"))
            if not name or name != detected:
                raise ValueError("Tai khoan xac nhan khong khop voi TikTok Studio")
            self.data["config"]["expected_username"] = name
            for job in self.data["jobs"]:
                if job["status"] in WAITING:
                    job["expected_username"] = name
            self.event("account_bound", detail=name)
            self.save()
            return self.connection()

    def _job(self, job_id):
        job = next((j for j in self.data["jobs"] if j["id"] == job_id), None)
        if not job:
            raise KeyError("Khong tim thay video")
        return job

    def expire_leases(self):
        changed = False
        for job in self.data["jobs"]:
            if job["status"] not in ACTIVE or not job.get("lease_expires_at"):
                continue
            try:
                expired = parse_dt(job["lease_expires_at"]) <= self.now()
            except ValueError:
                expired = True
            if expired and job["status"] != "publishing":
                job.update(status="queued", action="", lease_owner="",
                           lease_token_hash="", lease_expires_at="",
                           last_error="Extension mat ket noi; da tra ve hang cho")
                changed = True
        if changed:
            self.reschedule()
            self.save()

    def claim(self, job_id, action, owner):
        with self.lock:
            self.expire_leases()
            if action not in ("schedule", "publish_now"):
                raise ValueError("Hanh dong khong hop le")
            if any(j["status"] in ACTIVE for j in self.data["jobs"]):
                raise RuntimeError("Kenh dang xu ly mot video khac")
            if not self.connection().get("connected"):
                raise RuntimeError("Extension chua ket noi dung tai khoan TikTok")
            job = self._job(job_id)
            if job["status"] not in WAITING:
                raise RuntimeError("Video khong o trang thai co the dang")
            if not Path(job["video_path"]).is_file():
                raise RuntimeError("File video khong con tren may")
            token = secrets.token_urlsafe(24)
            now = self.now()
            job.update(status="claimed", action=action, lease_owner=str(owner)[:100],
                       requested_action="", requested_at="",
                       lease_token_hash=hashlib.sha256(token.encode()).hexdigest(),
                       lease_expires_at=iso(now + timedelta(minutes=10)),
                       started_at=iso(now), updated_at=iso(now),
                       attempt_count=int(job.get("attempt_count") or 0) + 1,
                       last_error="")
            self.event("claimed", job_id, action)
            self.save()
            return dict(job), token

    def request_action(self, job_id, command_token, action):
        """Nhan lenh da duoc nguoi dung bam tren Telegram.

        Token gan rieng voi job, khong phai token extension; endpoint loopback
        co bi mot trang web goi thu cung khong the dieu khien job khac.
        """
        with self.lock:
            if action not in ("schedule", "publish_now"):
                raise ValueError("Hanh dong khong hop le")
            job = self._job(job_id)
            got = hashlib.sha256(str(command_token or "").encode()).hexdigest()
            if not secrets.compare_digest(got, job.get("command_token_hash") or "-"):
                raise PermissionError("Ma lenh Telegram khong hop le")
            if job["status"] not in WAITING:
                raise RuntimeError("Video khong o trang thai co the dang")
            job["requested_action"] = action
            job["requested_at"] = iso(self.now())
            job["updated_at"] = iso(self.now())
            self.event("telegram_requested", job_id, action)
            self.save()
            return {k: v for k, v in job.items()
                    if k not in ("command_token_hash", "lease_token_hash")}

    def arm_schedule(self, job_id):
        """Xếp job để extension đăng Now khi tới scheduled_at."""
        with self.lock:
            job = self._job(job_id)
            if job["status"] not in WAITING:
                raise RuntimeError("Video khong o trang thai co the dat lich")
            job["requested_action"] = "schedule"
            job["requested_at"] = iso(self.now())
            job["updated_at"] = iso(self.now())
            self.event("local_schedule_armed", job_id, job.get("scheduled_at") or "")
            self.save()
            return {k: v for k, v in job.items()
                    if k not in ("command_token_hash", "lease_token_hash")}

    def heartbeat(self, job_id, lease_token, status=None):
        with self.lock:
            job = self._job(job_id)
            got = hashlib.sha256(str(lease_token).encode()).hexdigest()
            if not secrets.compare_digest(got, job.get("lease_token_hash") or "-"):
                raise PermissionError("Lease khong hop le")
            if status:
                allowed = ACTIVE | {"failed_retryable", "manual_action_required"}
                if status not in allowed:
                    raise ValueError("Trang thai khong hop le")
                job["status"] = status
            job["lease_expires_at"] = iso(self.now() + timedelta(minutes=10))
            job["updated_at"] = iso(self.now())
            self.save()
            return dict(job)

    def result(self, job_id, lease_token, status, error=""):
        with self.lock:
            job = self._job(job_id)
            got = hashlib.sha256(str(lease_token).encode()).hexdigest()
            if not secrets.compare_digest(got, job.get("lease_token_hash") or "-"):
                raise PermissionError("Lease khong hop le")
            allowed = {"scheduled_on_tiktok", "published", "failed_retryable",
                       "manual_action_required", "login_required",
                       "account_mismatch", "captcha_required"}
            if status not in allowed:
                raise ValueError("Ket qua khong hop le")
            now = iso(self.now())
            job.update(status=status, updated_at=now, last_error=str(error or "")[:500],
                       lease_owner="", lease_token_hash="", lease_expires_at="")
            if status == "published":
                job["published_at"] = now
            elif status == "scheduled_on_tiktok":
                job["submitted_at"] = now
                job["tiktok_scheduled_at"] = job["scheduled_at"]
            self.event(status, job_id, error)
            self.reschedule()
            self.save()
            return dict(job)
