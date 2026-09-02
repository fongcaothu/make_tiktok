import importlib.util
import json
import re
import sys
import tempfile
import unittest
import uuid
from pathlib import Path


FILES = Path(__file__).resolve().parents[1]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(FILES / _r))
SPEC = importlib.util.spec_from_file_location(
    "webui_remotion_workspace", FILES / "web" / "webui.py")
WEBUI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WEBUI)


class RemotionWorkspaceTests(unittest.TestCase):
    def test_normalize_keeps_every_clip_property(self):
        raw = {
            "width": 1080, "height": 1920, "fps": 30,
            "background": "transparent",
            "layers": [{
                "id": "title", "type": "text", "text": "Xin chào",
                "at": 0.4, "dur": 2, "lane": 1,
                "x": 50, "y": 80, "scale": 70, "round": 0,
                "anim_in": "zoom-in", "adur": 0.6,
                "fontSize": 88,
                "customFutureProperty": {"enabled": True},
            }],
        }
        got = WEBUI.normalize_remotion(raw)
        clip = got["layers"][0]
        self.assertEqual(clip["customFutureProperty"], {"enabled": True})
        self.assertEqual(clip["fontSize"], 88)
        self.assertEqual((clip["at"], clip["dur"], clip["lane"]), (0.4, 2.0, 1))

    # Clip Remotion dung dung bo truong cua b-roll: giay va % khung. Plan cu thi
    # ghi frame va hop pixel, phai doi mot lan luc nap — thieu buoc nay thi mo
    # lai mot project cu la moi clip nhay ve giay 0 voi do dai 0.
    def test_old_frame_plan_migrates_to_seconds_and_percent(self):
        raw = {
            "width": 1080, "height": 1920, "fps": 30,
            "background": "transparent",
            "layers": [{
                "type": "text", "text": "cũ", "from": 30, "durationInFrames": 60,
                "motion": "pop", "motionFrames": 15,
                # Hop cu neo GOC TREN-TRAI; hop moi neo TAM.
                "style": {"x": 0, "y": 900, "width": 1080, "height": 200},
            }],
        }
        clip = WEBUI.normalize_remotion(raw)["layers"][0]
        self.assertEqual((clip["at"], clip["dur"]), (1.0, 2.0))
        self.assertEqual((clip["x"], clip["scale"]), (50.0, 100.0))
        self.assertAlmostEqual(clip["y"], 52.083, places=2)
        self.assertEqual((clip["anim_in"], clip["adur"]), ("pop", 0.5))
        self.assertNotIn("style", clip)

    # Layer tieng cua Remotion da bo: giong doc va nhac deu co track rieng roi.
    def test_audio_clips_are_dropped(self):
        raw = {"width": 1080, "height": 1920, "fps": 30, "layers": [
            {"type": "audio", "src": "a.mp3", "at": 0, "dur": 1},
            {"type": "text", "text": "giữ", "at": 0, "dur": 1},
        ]}
        got = WEBUI.normalize_remotion(raw)
        self.assertEqual([c["type"] for c in got["layers"]], ["text"])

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

    # Khong con "do dai container" rieng nua: composite dai bang clip cuoi ket
    # thuc o dau, dung nhu track b-roll / the chu. Timeline chinh van giu nguyen
    # do dai — overlay WebM ngan hon chi la mot lop tu het hieu luc.
    def test_manifest_duration_follows_the_last_clip(self):
        raw = WEBUI.remotion_default()
        raw["layers"] = [
            {"type": "text", "text": "một", "at": 0.5, "dur": 1},
            {"type": "text", "text": "hai", "at": 2.0, "dur": 1.5, "lane": 1},
        ]
        manifest = WEBUI.remotion_manifest(Path("/tmp"), raw)
        self.assertEqual(manifest["durationInFrames"], 105)   # (2.0 + 1.5) * 30

    # % khung + giay cua ban dung -> pixel + frame cua engine. Day la cho DUY
    # NHAT biet ca hai he don vi, nen no phai co bai kiem rieng.
    def test_manifest_converts_percent_and_seconds_to_pixels_and_frames(self):
        raw = WEBUI.remotion_default()
        raw["layers"] = [{
            "type": "element", "el": "data/number-counter",
            "at": 1.0, "dur": 2.0, "x": 50, "y": 25, "scale": 50,
            "round": 10, "anim_in": "pop", "adur": 0.4,
        }]
        layer = WEBUI.remotion_manifest(Path("/tmp"), raw)["layers"][0]
        self.assertEqual((layer["from"], layer["durationInFrames"]), (30, 60))
        self.assertEqual((layer["motion"], layer["motionFrames"]), ("pop", 12))
        self.assertTrue(layer["centered"])
        # x/y la TAM chu khong phai goc tren-trai.
        self.assertEqual((layer["style"]["x"], layer["style"]["y"]), (540.0, 480.0))
        self.assertEqual(layer["style"]["width"], 540.0)
        # Hop giu dung ti le goc cua element (1920x1080).
        self.assertAlmostEqual(layer["style"]["height"], 303.75, places=2)

    def test_element_clip_needs_a_slug_the_library_knows(self):
        raw = WEBUI.remotion_default()
        raw["layers"] = [{"type": "element", "el": "khong/co-that",
                          "at": 0, "dur": 1}]
        with self.assertRaises(ValueError):
            WEBUI.remotion_manifest(Path("/tmp"), raw)

    def test_remotion_log_progress_covers_render_and_encode(self):
        self.assertEqual(WEBUI.remotion_progress("Rendered 50/100"), 0.025)
        self.assertEqual(WEBUI.remotion_progress("Encoded 50/100"), 0.435)
        self.assertIsNone(WEBUI.remotion_progress("Bundling 100%"))

    def test_alpha_webm_forces_the_libvpx_decoder(self):
        engine = WEBUI.load_engine(FILES / "engine" / "make_tiktok.py")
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
