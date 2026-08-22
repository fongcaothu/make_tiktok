import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "telegram_worker_tested", ROOT / "files" / "telegram_worker.py")
TW = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TW)


class BackfillUnresolvedTest(unittest.TestCase):
    def test_fills_need_scenes_round_robin_from_images(self):
        scenes = [
            {"src": "a.jpg", "dur": 4, "in": 0},
            {"src": "", "dur": 4, "in": 0, "need": True},
            {"src": "", "dur": 4, "in": 0, "need": True},
            {"src": "", "dur": 4, "in": 0, "need": True},
        ]
        out = TW.backfill_unresolved(scenes, ["x.jpg", "y.jpg"])
        self.assertEqual([s["src"] for s in out],
                         ["a.jpg", "x.jpg", "y.jpg", "x.jpg"])
        self.assertTrue(all("need" not in s for s in out))

    def test_leaves_scenes_alone_when_no_image_pool(self):
        scenes = [{"src": "", "dur": 4, "need": True}]
        out = TW.backfill_unresolved(scenes, [])
        self.assertEqual(out, scenes)

    def test_does_not_mutate_input_list(self):
        scenes = [{"src": "", "dur": 4, "need": True}]
        TW.backfill_unresolved(scenes, ["x.jpg"])
        self.assertTrue(scenes[0]["need"])
        self.assertEqual(scenes[0]["src"], "")

    def test_leaves_already_resolved_scenes_untouched(self):
        scenes = [{"src": "a.jpg", "dur": 4, "in": 2.5}]
        out = TW.backfill_unresolved(scenes, ["x.jpg"])
        self.assertEqual(out, scenes)


if __name__ == "__main__":
    unittest.main()
