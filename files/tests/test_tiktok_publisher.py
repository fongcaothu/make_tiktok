import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import sys
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _r))
from tiktok_publisher import PublisherStore, next_slots


TZ = ZoneInfo("Asia/Ho_Chi_Minh")


class PublisherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.now = datetime(2026, 8, 27, 10, 20, tzinfo=TZ)
        self.store = PublisherStore(Path(self.tmp.name) / "state",
                                    now=lambda: self.now)
        self.files = Path(self.tmp.name) / "videos"
        self.files.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def video(self, name):
        p = self.files / f"{name}.mp4"
        p.write_bytes(b"video-" + name.encode())
        return p

    def test_slots_skip_past_and_roll_tomorrow(self):
        got = next_slots(self.now, 8)
        self.assertEqual([x.hour for x in got[:6]], [11, 12, 13, 14, 15, 16])
        self.assertEqual(got[6].hour, 20)
        self.assertEqual(got[7].hour, 9)
        self.assertNotEqual(got[6].date(), got[7].date())

    def test_fifo_and_duplicate(self):
        a, made = self.store.enqueue(self.video("a"))
        self.assertTrue(made)
        b, _ = self.store.enqueue(self.video("b"))
        again, made = self.store.enqueue(a["video_path"])
        self.assertFalse(made)
        self.assertEqual(again["id"], a["id"])
        self.assertEqual(parse_hour(a["scheduled_at"]), 11)
        self.assertEqual(parse_hour(b["scheduled_at"]), 12)

    def test_persistence(self):
        job, _ = self.store.enqueue(self.video("a"))
        other = PublisherStore(Path(self.tmp.name) / "state", now=lambda: self.now)
        self.assertEqual(other.queue()[0]["id"], job["id"])

    def test_connection_uses_logged_in_studio_without_requiring_username(self):
        self.store.data["config"]["expected_username"] = "kenh_a"
        self.store.report_connection({"instance_id": "x", "studio_reachable": True,
                                      "logged_in": True, "detected_username": "kenh_a",
                                      "verified": True})
        self.assertTrue(self.store.connection()["connected"])
        self.store.report_connection({"instance_id": "x", "studio_reachable": True,
                                      "logged_in": True, "detected_username": "kenh_b",
                                      "verified": True})
        self.assertTrue(self.store.connection()["connected"])
        self.assertFalse(self.store.connection()["account_matches"])
        self.store.report_connection({"instance_id": "x", "studio_reachable": True,
                                      "logged_in": False, "detected_username": "",
                                      "verified": True})
        self.assertFalse(self.store.connection()["connected"])

    def test_claim_is_exclusive_and_result_reschedules(self):
        self.store.data["config"]["expected_username"] = "kenh"
        self.store.report_connection({"instance_id": "x", "studio_reachable": True,
                                      "logged_in": True, "detected_username": "kenh",
                                      "verified": True})
        a, _ = self.store.enqueue(self.video("a"))
        b, _ = self.store.enqueue(self.video("b"))
        job, lease = self.store.claim(a["id"], "publish_now", "x")
        with self.assertRaises(RuntimeError):
            self.store.claim(b["id"], "publish_now", "y")
        self.store.result(job["id"], lease, "published")
        self.assertEqual(parse_hour(self.store._job(b["id"])["scheduled_at"]), 11)

    def test_scheduled_job_is_not_returned_to_upload_queue(self):
        self.store.data["config"]["expected_username"] = "kenh"
        self.store.report_connection({"instance_id": "x", "studio_reachable": True,
                                      "logged_in": True, "detected_username": "kenh",
                                      "verified": True})
        a, _ = self.store.enqueue(self.video("a"))
        job, lease = self.store.claim(a["id"], "schedule", "x")
        done = self.store.result(job["id"], lease, "scheduled_on_tiktok")
        self.assertEqual(done["tiktok_scheduled_at"], a["scheduled_at"])
        with self.assertRaises(RuntimeError):
            self.store.claim(a["id"], "schedule", "x")

    def test_failed_job_keeps_first_slot(self):
        self.store.data["config"]["expected_username"] = "kenh"
        self.store.report_connection({"instance_id": "x", "studio_reachable": True,
                                      "logged_in": True, "detected_username": "kenh",
                                      "verified": True})
        a, _ = self.store.enqueue(self.video("a"))
        b, _ = self.store.enqueue(self.video("b"))
        job, lease = self.store.claim(a["id"], "publish_now", "x")
        self.store.result(job["id"], lease, "failed_retryable", "mang loi")
        self.assertEqual(parse_hour(self.store._job(a["id"])["scheduled_at"]), 11)
        self.assertEqual(parse_hour(self.store._job(b["id"])["scheduled_at"]), 12)

    def test_telegram_token_requests_exact_action(self):
        job, _ = self.store.enqueue(self.video("a"), caption="hook caption")
        with self.assertRaises(PermissionError):
            self.store.request_action(job["id"], "sai", "schedule")
        queued = self.store.request_action(job["id"], job["command_token"],
                                           "publish_now")
        self.assertEqual(queued["requested_action"], "publish_now")
        self.assertEqual(queued["caption"], "hook caption")
        self.assertNotIn("command_token_hash", self.store.queue()[0])

    def test_extension_can_arm_local_schedule(self):
        job, _ = self.store.enqueue(self.video("a"))
        armed = self.store.arm_schedule(job["id"])
        self.assertEqual(armed["requested_action"], "schedule")
        self.assertEqual(armed["status"], "queued")
        self.assertTrue(armed["requested_at"])


def parse_hour(value):
    return datetime.fromisoformat(value).hour


if __name__ == "__main__":
    unittest.main()
