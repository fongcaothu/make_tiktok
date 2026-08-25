import importlib.util
import json
import re
import sys
import tempfile
import unittest
import uuid
from pathlib import Path


FILES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FILES))
SPEC = importlib.util.spec_from_file_location(
    "webui_remotion_workspace", FILES / "webui.py")
WEBUI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WEBUI)


class RemotionWorkspaceTests(unittest.TestCase):
    def test_normalize_keeps_every_clip_property(self):
        raw = {
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "durationInFrames": 10,
            "background": "transparent",
            "layers": [{
                "id": "title",
                "type": "text",
                "text": "Xin chào",
                "from": 12,
                "durationInFrames": 60,
                "motion": "zoom-in",
                "motionFrames": 18,
                "fontSize": 88,
                "customFutureProperty": {"enabled": True},
                "style": {"x": 90, "zIndex": 7},
            }],
        }
        got = WEBUI.normalize_remotion(raw)
        clip = got["layers"][0]
        self.assertEqual(clip["customFutureProperty"], {"enabled": True})
        self.assertEqual(clip["style"], {"x": 90, "zIndex": 7})
        self.assertEqual(got["durationInFrames"], 72)

    def test_plan_autosave_persists_remotion_container(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            identity = {
                "app": "make_tiktok",
                "project_id": uuid.uuid4().hex,
                "version": 1,
                "created_at": "2026-08-25T00:00:00+07:00",
                "scenes": [],
            }
            (folder / WEBUI.PLAN_FILE).write_text(
                json.dumps(identity), encoding="utf-8")
            remotion = WEBUI.remotion_default(4)
            remotion["layers"].append({
                "id": "caption", "type": "text", "text": "A",
                "from": 0, "durationInFrames": 120,
            })
            WEBUI.save_plan(folder, [], remotion=remotion)
            saved = json.loads((folder / WEBUI.PLAN_FILE).read_text(encoding="utf-8"))

        self.assertEqual(saved["app"], "make_tiktok")
        self.assertEqual(saved["remotion"]["layers"][0]["id"], "caption")

    def test_render_manifest_resolves_project_relative_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "photo.png").write_bytes(b"png")
            raw = WEBUI.remotion_default(1)
            raw["layers"] = [{
                "type": "image", "src": "photo.png", "from": 0,
                "durationInFrames": 30,
            }]
            manifest = WEBUI.remotion_manifest(folder, raw)

        self.assertTrue(Path(manifest["layers"][0]["src"]).is_absolute())

    def test_transparent_manifest_stops_at_last_clip(self):
        raw = WEBUI.remotion_default(10)
        raw["layers"] = [{
            "type": "text", "text": "short", "from": 20,
            "durationInFrames": 30,
        }]

        manifest = WEBUI.remotion_manifest(Path("/tmp"), raw)

        self.assertEqual(manifest["durationInFrames"], 50)

    def test_opaque_manifest_keeps_root_duration(self):
        raw = WEBUI.remotion_default(10)
        raw["background"] = "#000000"
        raw["layers"] = [{
            "type": "text", "text": "short", "from": 20,
            "durationInFrames": 30,
        }]

        manifest = WEBUI.remotion_manifest(Path("/tmp"), raw)

        self.assertEqual(manifest["durationInFrames"], 300)

    def test_remotion_log_progress_covers_render_and_encode(self):
        self.assertEqual(WEBUI.remotion_progress("Rendered 50/100"), 0.025)
        self.assertEqual(WEBUI.remotion_progress("Encoded 50/100"), 0.435)
        self.assertIsNone(WEBUI.remotion_progress("Bundling 100%"))

    def test_alpha_webm_forces_the_libvpx_decoder(self):
        engine = WEBUI.load_engine(FILES / "make_tiktok.py")
        item = {
            "path": Path("remotion-layer.webm"),
            "at": 0, "dur": 1, "in": 0,
            "vid": True, "alpha": True,
            "src_wh": (1080, 1920), "w": 1080, "h": 1920,
            "x": 0, "y": 0, "rad": 0,
            "ain": "none", "aout": "none", "ad": 0.2,
        }
        command, filters = [], []
        engine.ov_chain(
            [item], command, filters, "[base]", 1, 1)

        self.assertEqual(command[:2], ["-c:v", "libvpx"])

    # Danh sach preset song o HAI noi: union MotionName ben types.ts (ban khai
    # goc, engine chay theo no) va REMOTION_MOTIONS ben webui.py (kiem manifest
    # + do vao o chon tren ban dung). Them mot preset ma quen mot ben thi hoac
    # server tu choi mot preset engine chay duoc, hoac o chon bay ra mot preset
    # engine khong hieu — ca hai deu im lang. Doc thang file TS de bat cho do.
    def test_motion_presets_match_the_engine(self):
        ts = (FILES.parent / "remotion-v2" / "src" / "types.ts").read_text("utf-8")
        block = re.search(r"export type MotionName\s*=(.*?);", ts, re.S)
        self.assertIsNotNone(block, "khong doc duoc union MotionName")
        names = re.findall(r"'([^']+)'", block.group(1))

        self.assertEqual(names, list(WEBUI.REMOTION_MOTIONS))
        self.assertEqual(sorted(WEBUI.REMOTION_MOTION_LBL), sorted(names))


if __name__ == "__main__":
    unittest.main()
