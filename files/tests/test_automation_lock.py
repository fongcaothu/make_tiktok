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

if __name__ == "__main__":
    unittest.main()
