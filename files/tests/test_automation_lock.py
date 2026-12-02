import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path


for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _r))
import webui  # noqa: E402


class AutomationLockTest(unittest.TestCase):
    def project(self, root):
        folder = Path(root) / "project"
        folder.mkdir()
        (folder / "_plan.json").write_text(json.dumps({
            "app": "make_tiktok", "project_id": "5ad9cfc8b7a64c30a87b95aa397e96cb",
            "version": 1, "created_at": "2026-08-29T00:00:00+07:00",
            "scenes": []}), "utf-8")
        return folder

    def test_heartbeat_does_not_change_content_revision(self):
        with tempfile.TemporaryDirectory() as root:
            folder = self.project(root)
            before = webui.project_revision(folder)
            webui.automation_lock_write(folder, {
                "token": "secret", "heartbeat": time.time(),
                "stage": "Đang tải ảnh", "progress": 20})
            self.assertEqual(before, webui.project_revision(folder))
            self.assertTrue(webui.automation_lock_public(folder)["locked"])

    def test_expired_lease_unlocks_project(self):
        with tempfile.TemporaryDirectory() as root:
            folder = self.project(root)
            webui.automation_lock_write(folder, {
                "token": "secret",
                "heartbeat": time.time() - webui.AUTOMATION_LOCK_TTL - 1})
            self.assertFalse(webui.automation_lock_public(folder)["locked"])
            self.assertFalse(webui.automation_lock_path(folder).exists())

    def test_locked_project_rejects_browser_save_but_accepts_owner(self):
        with tempfile.TemporaryDirectory(dir=Path.home()) as root:
            folder = self.project(root)
            server = webui.ThreadingHTTPServer(("127.0.0.1", 0), webui.Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"

            def post(path, payload, token=""):
                headers = {"Content-Type": "application/json"}
                if token:
                    headers["X-Automation-Token"] = token
                req = urllib.request.Request(base + path,
                    data=json.dumps(payload).encode(), headers=headers)
                with urllib.request.urlopen(req, timeout=3) as response:
                    return response.status, json.loads(response.read())

            try:
                _, acquired = post("/api/automation-lock", {
                    "action": "acquire", "folder": str(folder),
                    "job_id": "telegram-1"})
                token = acquired["token"]
                save = {"folder": str(folder), "plan": [], "clips": {}}
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    post("/api/plan-save", save)
                self.assertEqual(423, caught.exception.code)
                status, _ = post("/api/plan-save", save, token)
                self.assertEqual(200, status)
                post("/api/automation-lock", {
                    "action": "release", "folder": str(folder)}, token)
            finally:
                server.shutdown()
                server.server_close()

class WorkMarkerTest(unittest.TestCase):
    """Dau "dang xu ly" tren lease: canh nao, va file source nao.

    Ban dung ve animation loading tren dung o do va vien gradient quanh dung
    tam source dang duoc ghep vao no. Ca hai deu doc tu lease qua SSE
    `/api/project-events`, nen lease phai mang duoc hai truong nay va phai
    phan biet duoc "khong doi" voi "xoa dau".
    """

    def project(self, root):
        folder = Path(root) / "bai"
        folder.mkdir()
        (folder / "_plan.json").write_text(json.dumps({
            "app": "make_tiktok", "project_id": "5ad9cfc8b7a64c30a87b95aa397e96cb",
            "version": 1, "created_at": "2026-08-29T00:00:00+07:00",
            "scenes": []}), "utf-8")
        return folder

    def test_scene_va_asset_ra_toi_ban_dung(self):
        with tempfile.TemporaryDirectory() as root:
            folder = self.project(root)
            token = webui.automation_lock_acquire(folder, "j1", "s", "timeline", 0)
            webui.automation_lock_beat(folder, token, scenes=[4, 2],
                                       assets=["xe.jpg"])
            pub = webui.automation_lock_public(folder)
            self.assertEqual([2, 4], pub["scenes"])
            self.assertEqual(["xe.jpg"], pub["assets"])

    def test_beat_thuong_KHONG_xoa_dau(self):
        """`lock_loop()` beat moi 3 giay chi de gia han. Neu beat khong truyen
        `scene` ma bi hieu la "xoa" thi animation nhap nhay tat bat."""
        with tempfile.TemporaryDirectory() as root:
            folder = self.project(root)
            token = webui.automation_lock_acquire(folder, "j1", "s", "timeline", 0)
            webui.automation_lock_beat(folder, token, scenes=[2],
                                       assets=["a.jpg"])
            webui.automation_lock_beat(folder, token, progress=50)
            pub = webui.automation_lock_public(folder)
            self.assertEqual([2], pub["scenes"])
            self.assertEqual(["a.jpg"], pub["assets"])
            self.assertEqual(50, pub["progress"])

    def test_truyen_None_thi_xoa_dau(self):
        with tempfile.TemporaryDirectory() as root:
            folder = self.project(root)
            token = webui.automation_lock_acquire(folder, "j1", "s", "timeline", 0)
            webui.automation_lock_beat(folder, token, scenes=[2],
                                       assets=["a.jpg"])
            webui.automation_lock_beat(folder, token, scenes=None, assets=None)
            pub = webui.automation_lock_public(folder)
            self.assertEqual([], pub["scenes"])
            self.assertEqual([], pub["assets"])

    def test_lease_khong_khoa_thi_khong_co_dau(self):
        with tempfile.TemporaryDirectory() as root:
            folder = self.project(root)
            self.assertNotIn("scenes", webui.automation_lock_public(folder))

    def test_dau_khong_lam_doi_revision(self):
        """Danh dau la ghi vao lease — ma lease bi loai khoi
        `project_revision()`, nen no khong duoc lam ban dung nap lai timeline."""
        with tempfile.TemporaryDirectory() as root:
            folder = self.project(root)
            token = webui.automation_lock_acquire(folder, "j1", "s", "timeline", 0)
            before = webui.project_revision(folder)
            webui.automation_lock_beat(folder, token, scenes=[7],
                                       assets=["b.jpg"])
            self.assertEqual(before, webui.project_revision(folder))


if __name__ == "__main__":
    unittest.main()
