import importlib.util
import shlex
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "telegram_bot_tested", ROOT / "files" / "telegram_bot.py")
BOT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BOT)


class TelegramEnvTest(unittest.TestCase):
    def load(self, worker):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / ".env.telegram"
            env.write_text(
                "TELEGRAM_BOT_TOKEN=test-token\n"
                "TELEGRAM_ALLOWED_CHAT_IDS=951590678\n"
                f"TELEGRAM_WORKER_COMMAND={worker}\n",
                encoding="utf-8")
            return BOT.load_env(env)[0]

    def test_keeps_quotes_inside_worker_command(self):
        raw = '/usr/bin/python3 "/Users/mac/Library/Application Support/make_tiktok/telegram_worker.py"'
        values = self.load(raw)
        self.assertEqual(shlex.split(values["TELEGRAM_WORKER_COMMAND"]), [
            "/usr/bin/python3",
            "/Users/mac/Library/Application Support/make_tiktok/telegram_worker.py",
        ])

    def test_removes_only_a_pair_wrapping_whole_value(self):
        values = self.load('"/usr/bin/python3"')
        self.assertEqual(values["TELEGRAM_WORKER_COMMAND"], "/usr/bin/python3")


if __name__ == "__main__":
    unittest.main()
