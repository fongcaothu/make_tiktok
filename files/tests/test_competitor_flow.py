import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock


import sys
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _r))
import source_finder as sf  # noqa: E402
import webui  # noqa: E402


class CompetitorFlowTest(unittest.TestCase):
    def test_competitor_transcribe_retries_temporary_503(self):
        def unavailable():
            return urllib.error.HTTPError(
                "https://gemini.invalid", 503, "busy", {},
                io.BytesIO(b'{"error":{"message":"high demand"}}'))

        class Response(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *_args): self.close()

        ok = Response(b'{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}')
        notices = []
        config = {"gemini_key": "AIza-primary", "gemini_model": "test"}
        webui._GEMINI_LAST_FINISHED = 0.0
        with mock.patch.object(webui.urllib.request, "urlopen",
                               side_effect=[unavailable(), ok]) as call, \
             mock.patch.object(webui.time, "sleep") as sleep, \
             mock.patch.object(webui.time, "monotonic", return_value=100.0):
            out = webui._gemini_parts("system", [{"text": "audio"}],
                                      config=config, on_retry=notices.append)
        self.assertEqual("ok", out)
        self.assertEqual(2, call.call_count)
        self.assertEqual([10.0], [x.args[0] for x in sleep.call_args_list])
        self.assertTrue(any("HTTP 503" in x for x in notices))

    def test_competitor_transcribe_retries_read_timeout(self):
        class Response(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *_args): self.close()

        ok = Response(b'{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}')
        notices = []
        config = {"gemini_key": "AIza-primary", "gemini_model": "test"}
        webui._GEMINI_LAST_FINISHED = 0.0
        with mock.patch.object(webui.urllib.request, "urlopen",
                               side_effect=[TimeoutError("read timed out"), ok]) as call, \
             mock.patch.object(webui.time, "sleep") as sleep, \
             mock.patch.object(webui.time, "monotonic", return_value=100.0):
            out = webui._gemini_parts("system", [{"text": "audio"}],
                                      config=config, on_retry=notices.append)
        self.assertEqual("ok", out)
        self.assertEqual(2, call.call_count)
        self.assertEqual([10.0], [x.args[0] for x in sleep.call_args_list])
        self.assertTrue(any("read timed out" in x for x in notices))

    def test_competitor_transcribe_uses_config_separate_from_rewrite(self):
        with tempfile.TemporaryDirectory() as root:
            audio = Path(root) / "audio.mp3"
            audio.write_bytes(b"audio-test")
            rewrite = {"provider": "hermes", "hermes_bin": "/bin/hermes"}
            transcribe = {"gemini_key": "AIza-competitor",
                          "gemini_model": "gemini-audio-test"}
            with mock.patch.object(webui, "REWRITE_AI", rewrite), \
                 mock.patch.object(webui, "COMPETITOR_TRANSCRIBE_AI", transcribe), \
                 mock.patch.object(webui, "_gemini_parts",
                                   return_value="noi dung") as call:
                self.assertEqual("noi dung", webui.gemini_transcribe(audio))
            self.assertIs(call.call_args.kwargs["config"], transcribe)

    def test_all_link_flows_use_nam_thanh_profile(self):
        self.assertEqual("vieneu:Nam Thanh", webui.LINK_TTS_PROFILE)
        app_js = (Path(__file__).resolve().parents[1] / "web" / "static" / "app.js")
        text = app_js.read_text("utf-8")
        self.assertIn("voiceSel('vieneu:Nam Thanh')", text)
        self.assertIn('id="awprof" style="width:100%" disabled', text)
        self.assertNotIn("voiceSel('vieneu:Mai Anh')", text)

    def test_competitor_voice_defaults_to_speed_1_2(self):
        self.assertEqual(1.2, webui.COMPETITOR_TTS_SPEED)

    def test_preview_media_url_is_revisioned_between_recreated_projects(self):
        app_js = (Path(__file__).resolve().parents[1] / "web" / "static" / "app.js")
        text = app_js.read_text("utf-8")
        self.assertIn("fileURL(cur + '/' + n) + '&t=' + WKEY", text)
        self.assertIn("vid.dataset.p !== wanted", text)
        self.assertIn("vid.src = wanted; vid.load()", text)

    def test_nested_desktop_project_resolves_but_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root)
            nested = home / "Desktop" / "workspace" / "project"
            nested.mkdir(parents=True)
            (nested / "_plan.json").write_text(json.dumps({
                "app": "make_tiktok",
                "project_id": "5ad9cfc8b7a64c30a87b95aa397e96cb",
                "version": 1,
                "created_at": "2026-08-31T00:00:00+07:00",
                "scenes": [],
            }), "utf-8")
            outside = home / "outside"
            outside.mkdir()
            with mock.patch.object(webui, "HOME", home):
                self.assertEqual(nested.resolve(),
                                 webui.desktop_project_path(nested))
                with self.assertRaises(ValueError):
                    webui.desktop_project_path(outside)

    def test_host_detection_preserves_article_and_facebook_flows(self):
        self.assertEqual("video", webui.competitor_host_kind(
            "https://www.tiktok.com/@x/video/1"))
        self.assertEqual("video", webui.competitor_host_kind(
            "https://youtu.be/abc"))
        self.assertEqual("facebook", webui.competitor_host_kind(
            "https://www.facebook.com/x/videos/1"))
        self.assertEqual("article", webui.competitor_host_kind(
            "https://example.com/tin-tuc"))
        self.assertEqual("article", webui.competitor_host_kind(
            "https://youtube.com.attacker.example/video"))

    def test_lock_owner_can_beat_and_release(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            token = webui.automation_lock_acquire(
                folder, "job-1", "download", "source", 2)
            self.assertTrue(webui.automation_lock_public(folder)["locked"])
            self.assertTrue(webui.automation_lock_beat(
                folder, token, "voice", "voice", 40))
            state = webui.automation_lock_public(folder)
            self.assertEqual("voice", state["area"])
            self.assertEqual(40, state["progress"])
            self.assertFalse(webui.automation_lock_release(folder, "wrong"))
            self.assertTrue(webui.automation_lock_release(folder, token))
            self.assertFalse(webui.automation_lock_public(folder)["locked"])

    def test_hook_window_moves_without_duplicate_duration(self):
        runs = [(0.0, 6.0), (10.0, 20.0)]
        bounds = [(0.0, 6.0), (10.0, 12.0), (12.0, 14.0),
                  (14.0, 16.0), (16.0, 18.0), (18.0, 20.0)]
        win = sf.pick_hook_window(runs, bounds)
        self.assertIsNotNone(win)
        scenes = [
            {"src": "goc.mp4", "in": 0.0, "dur": 6.0},
            {"src": "goc.mp4", "in": 10.0, "dur": 10.0},
        ]
        moved, ok = sf.apply_hook_window(scenes, win)
        self.assertTrue(ok)
        self.assertAlmostEqual(sum(x["dur"] for x in scenes),
                               sum(x["dur"] for x in moved), places=3)
        self.assertAlmostEqual(win["start"], moved[0]["in"], places=2)

    def test_detected_competitor_hook_is_always_removed_from_source_runs(self):
        runs = [(0.034, 6.862), (7.276, 8.31), (8.31, 34.112)]
        hook = {"start": 0.0, "end": 15.0,
                "reason": "doan_dau_nguon_goc"}
        self.assertEqual([(15.0, 34.112)], sf.remove_hook_from_runs(runs, hook))

    def test_hook_subtraction_preserves_clean_sides_of_overlapping_run(self):
        runs = [(0.0, 30.0), (35.0, 40.0)]
        hook = {"start": 5.0, "end": 12.0, "reason": "overlay_tinh"}
        self.assertEqual([(0.0, 5.0), (12.0, 30.0), (35.0, 40.0)],
                         sf.remove_hook_from_runs(runs, hook))

    def test_autofill_fallback_covers_long_missing_duration(self):
        logs = []
        scenes = [{"src": "goc.mp4", "in": 3.0, "dur": 2.0}]
        with tempfile.TemporaryDirectory() as root, \
                mock.patch.object(webui, "search_status",
                                  return_value={"ready": False, "why": "off"}):
            extra = webui.competitor_autofill(
                Path(root), scenes, 30.0, on_log=logs.append)
        self.assertGreater(len(extra), 12)
        self.assertGreaterEqual(sum(x["dur"] for x in extra), 29.6)
        self.assertTrue(all(x["src"] == "goc.mp4" for x in extra))


if __name__ == "__main__":
    unittest.main()
