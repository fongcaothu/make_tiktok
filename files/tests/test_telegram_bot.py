import importlib.util
import shlex
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "telegram_bot_tested", ROOT / "files" / "automation" / "telegram_bot.py")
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


class WorkerArgvTest(unittest.TestCase):
    """Duong dan worker sai phai bao thang ra, dung de subprocess chet tho.

    Day la loi da xay ra that: sau khi chuyen may, lenh worker con tro vao
    `/Users/mac/...` nen moi yeu cau video deu that bai.
    """

    def test_missing_worker_script_names_the_env_var(self):
        with self.assertRaisesRegex(RuntimeError, "TELEGRAM_WORKER_COMMAND"):
            BOT.worker_argv('/usr/bin/python3 "/Users/mac/khong-co/w.py"')

    def test_missing_interpreter_is_reported(self):
        with self.assertRaisesRegex(RuntimeError, "trình thông dịch"):
            BOT.worker_argv("/khong/co/python3 w.py")

    def test_empty_command_is_reported(self):
        with self.assertRaisesRegex(RuntimeError, "Chưa đặt"):
            BOT.worker_argv("")

    def test_real_repo_worker_passes(self):
        root = Path(__file__).resolve().parents[2]
        argv = BOT.worker_argv(
            f'/usr/bin/python3 "{root / "files" / "automation" / "telegram_worker.py"}"')
        self.assertEqual(argv[0], "/usr/bin/python3")

    def test_configured_command_actually_resolves_on_this_machine(self):
        """Bien that trong .env.telegram phai chay duoc — day la cho da hong."""
        env = Path(__file__).resolve().parents[2] / ".env.telegram"
        if not env.is_file():
            self.skipTest("khong co .env.telegram tren may nay")
        values = BOT.load_env(env)[0]
        BOT.worker_argv(values.get("TELEGRAM_WORKER_COMMAND", ""))


if __name__ == "__main__":
    unittest.main()
