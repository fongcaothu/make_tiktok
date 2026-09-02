import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _r))
import webui  # noqa: E402


class RenderPublishGateTest(unittest.TestCase):
    def test_skip_publish_keeps_render_done_without_enqueue(self):
        class Publisher:
            def config(self):
                return {"auto_queue": True}

            def enqueue(self, *_args, **_kwargs):
                raise AssertionError("publisher must not be called")

        old_pub = webui.PUBLISHER
        old_jobs = dict(webui.JOBS)
        try:
            webui.PUBLISHER = Publisher()
            webui.JOBS.clear()
            webui.JOBS["gate"] = {"status": "queued", "outputs": [],
                                  "cancel": False, "log": []}
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / "video.mp4"
                with mock.patch.object(webui, "run_one", return_value=out):
                    webui.run_job("gate", [Path(td)], {"skip_publish": True})
            self.assertEqual(webui.JOBS["gate"]["status"], "done")
            self.assertFalse(webui.JOBS["gate"].get("publish"))
            self.assertFalse(webui.JOBS["gate"].get("publish_errors"))
        finally:
            webui.PUBLISHER = old_pub
            webui.JOBS.clear()
            webui.JOBS.update(old_jobs)
    def test_scene_claims_follow_voice_timestamps(self):
        claims = webui.scene_claims_from_timeline(
            [0.0, 3.0, 7.0],
            {"words": [
                {"at": 0.2, "w": "Mở"}, {"at": 1.0, "w": "đầu"},
                {"at": 3.2, "w": "Tháo"}, {"at": 4.0, "w": "chip"},
                {"at": 5.0, "w": "thẻ"}, {"at": 6.0, "w": "giả"},
            ]})
        self.assertEqual([(x["at"], x["dur"]) for x in claims],
                         [(0.0, 3.0), (3.0, 4.0)])
        self.assertEqual(claims[1]["voice"], "Tháo chip thẻ giả")


if __name__ == "__main__":
    unittest.main(verbosity=2)
