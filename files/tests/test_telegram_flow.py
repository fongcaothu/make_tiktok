import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "telegram_bot_flow_tested", ROOT / "files" / "automation" / "telegram_bot.py")
BOT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BOT)


class FakeTelegram:
    def __init__(self):
        self.texts = []
        self.videos = []
        self.answers = []

    def text(self, chat, text, keyboard=None):
        self.texts.append((chat, text, keyboard))

    def video(self, chat, path, caption="", keyboard=None):
        self.videos.append((chat, str(path), caption, keyboard))

    def answer_callback(self, callback_id, text=""):
        self.answers.append((callback_id, text))

    def clear_keyboard(self, chat, message):
        pass


class TelegramFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_flow = BOT.FLOW_FILE
        self.old_log = BOT.LOG_FILE
        self.old_sync = getattr(BOT, "SYNC_CAP", False)
        BOT.FLOW_FILE = Path(self.tmp.name) / "flows.json"
        # log() doc LOG_FILE luc goi, nen khong doi huong o day thi ca bo test
        # ghi thang vao `.telegram-bot.log` THAT. Log san xuat khi do 100% la
        # luu luong test (chat_id=123, example.com) — dung luc can no de lan
        # mot loi that thi khong con gi doc duoc.
        BOT.LOG_FILE = Path(self.tmp.name) / "bot.log"
        BOT.SYNC_CAP = True
        self.tg = FakeTelegram()
        self.values = {"TELEGRAM_WORKER_COMMAND": "/usr/bin/python3 worker.py"}
        self.allowed = {123}

    def tearDown(self):
        BOT.FLOW_FILE = self.old_flow
        BOT.LOG_FILE = self.old_log
        BOT.SYNC_CAP = self.old_sync
        self.tmp.cleanup()

    def test_url_asks_caption_before_worker(self):
        BOT.handle(self.tg, self.values, self.allowed,
                   {"chat": {"id": 123}, "message_id": 1,
                    "text": "https://example.com/tin"})
        flows = BOT.load_flows()
        self.assertEqual(len(flows), 1)
        self.assertEqual(next(iter(flows.values()))["status"], "waiting_caption")
        keyboard = self.tg.texts[-1][2]
        self.assertEqual([x["text"] for x in keyboard[0]], ["Có", "Không"])

    def test_caption_then_publish_buttons(self):
        BOT.handle(self.tg, self.values, self.allowed,
                   {"chat": {"id": 123}, "message_id": 1,
                    "text": "https://example.com/tin"})
        flow_id = next(iter(BOT.load_flows()))
        meta = {"video_path": "/tmp/a.mp4", "publish_job_id": "job1",
                "command_token": "secret", "scheduled_at": "2026-08-27T12:00:00+07:00",
                "caption": "Hook"}
        query = {"id": "cb1", "data": f"cap:y:{flow_id}",
                 "message": {"chat": {"id": 123}, "message_id": 2}}
        with mock.patch.object(BOT, "run_worker", return_value=meta) as worker:
            BOT.handle_callback(self.tg, self.values, self.allowed, query)
        worker.assert_called_once_with(self.values["TELEGRAM_WORKER_COMMAND"],
                                       "https://example.com/tin", True)
        self.assertEqual(BOT.load_flows()[flow_id]["status"], "waiting_publish")
        buttons = self.tg.videos[-1][3][0]
        self.assertEqual([x["text"] for x in buttons], ["Đặt lịch", "Đăng luôn"])

        publish = {"id": "cb2", "data": f"pub:s:{flow_id}",
                   "message": {"chat": {"id": 123}, "message_id": 3}}
        with mock.patch.object(BOT, "publisher_command", return_value={"ok": True}) as command:
            BOT.handle_callback(self.tg, self.values, self.allowed, publish)
        command.assert_called_once_with("job1", "secret", "schedule")
        self.assertEqual(BOT.load_flows()[flow_id]["status"], "dispatched")

    def test_large_video_skips_upload_but_keeps_publish_buttons(self):
        BOT.handle(self.tg, self.values, self.allowed,
                   {"chat": {"id": 123}, "message_id": 1,
                    "text": "https://example.com/tin"})
        flow_id = next(iter(BOT.load_flows()))
        meta = {"video_path": "/tmp/large.mp4", "publish_job_id": "job-large",
                "command_token": "secret"}
        query = {"id": "cb-large", "data": f"cap:n:{flow_id}",
                 "message": {"chat": {"id": 123}, "message_id": 2}}
        with mock.patch.object(BOT, "run_worker", return_value=meta), \
             mock.patch.object(Path, "stat") as stat:
            stat.return_value.st_size = BOT.TELEGRAM_VIDEO_MAX + 1
            BOT.handle_callback(self.tg, self.values, self.allowed, query)

        flow = BOT.load_flows()[flow_id]
        self.assertEqual(flow["status"], "waiting_publish")
        self.assertEqual(flow["telegram_preview"], "skipped_large")
        self.assertFalse(self.tg.videos)
        buttons = self.tg.texts[-1][2][0]
        self.assertEqual([x["text"] for x in buttons], ["Đặt lịch", "Đăng luôn"])

    def test_preview_failure_does_not_mark_render_failed(self):
        BOT.handle(self.tg, self.values, self.allowed,
                   {"chat": {"id": 123}, "message_id": 1,
                    "text": "https://example.com/tin"})
        flow_id = next(iter(BOT.load_flows()))
        meta = {"video_path": "/tmp/small.mp4", "publish_job_id": "job-small",
                "command_token": "secret"}
        query = {"id": "cb-small", "data": f"cap:y:{flow_id}",
                 "message": {"chat": {"id": 123}, "message_id": 2}}
        with mock.patch.object(BOT, "run_worker", return_value=meta), \
             mock.patch.object(self.tg, "video", side_effect=BrokenPipeError()):
            BOT.handle_callback(self.tg, self.values, self.allowed, query)

        flow = BOT.load_flows()[flow_id]
        self.assertEqual(flow["status"], "waiting_publish")
        self.assertEqual(flow["telegram_preview"], "fallback_text")
        self.assertIn("Không gửi được bản xem trước", self.tg.texts[-1][1])
        self.assertIsNotNone(self.tg.texts[-1][2])


if __name__ == "__main__":
    unittest.main()
