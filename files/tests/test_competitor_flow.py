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

    def test_all_link_flows_use_main_voice_profile(self):
        self.assertEqual("vieneu:Giọng nữ thánh thót", webui.LINK_TTS_PROFILE)
        app_js = (Path(__file__).resolve().parents[1] / "web" / "static" / "app.js")
        text = app_js.read_text("utf-8")
        self.assertIn("const MAIN_VOICE = 'vieneu:Giọng nữ thánh thót';", text)
        self.assertIn("voiceSel(MAIN_VOICE)", text)
        self.assertIn('id="awprof" style="width:100%" disabled', text)
        self.assertNotIn("voiceSel('vieneu:Mai Anh')", text)

    def test_competitor_voice_defaults_to_speed_1_2(self):
        self.assertEqual(1.2, webui.COMPETITOR_TTS_SPEED)

    def test_raw_article_text_cannot_reach_tts_silently(self):
        """AGENTS.md muc 7: khong tu roi ve ban bai goc de doc.

        AI viet lai hong thi popup Nhap bai giu nguyen van bai bao trong o
        chu, va bam Ap dung la ban do di thang vao TTS — do la duong da lam ra
        mot video doc y nguyen bai VnExpress ngay 3/9/2026. Gio phai hoi lai.
        """
        app_js = (Path(__file__).resolve().parents[1] / "web" / "static" / "app.js")
        text = app_js.read_text("utf-8")
        self.assertIn("ARAW = ", text)
        self.assertIn("text === ARAW", text)
        self.assertIn("NGUYÊN VĂN bài báo", text)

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

    def test_hook_window_lands_inside_the_clean_footage(self):
        """Cua so hook phai nam gon trong mot run footage sach.

        Ban cu con kiem ca `apply_hook_window()`; ham do da bo — hook gio do
        `competitor_scenes()` dat len dau, xem CompetitorThreePartTest.
        """
        runs = [(0.0, 6.0), (10.0, 20.0)]
        bounds = [(0.0, 6.0), (10.0, 12.0), (12.0, 14.0),
                  (14.0, 16.0), (16.0, 18.0), (18.0, 20.0)]
        win = sf.pick_hook_window(runs, bounds)
        self.assertIsNotNone(win)
        self.assertTrue(any(a <= win["start"] and win["end"] <= b
                            for a, b in runs), win)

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


class FootageFilterTest(unittest.TestCase):
    """Loc footage goc: gom du goc may, va khong de lai manh vun."""

    BOUNDS = [(0.0, 6.0), (6.0, 9.0), (9.0, 15.0), (15.0, 18.0), (18.0, 24.0),
              (24.0, 25.0)]

    def test_second_camera_angle_between_main_segments_is_kept(self):
        families = [{"segments": [0, 2, 4], "total": 18.0},
                    {"segments": [1, 3], "total": 6.0}]
        self.assertEqual([0, 1, 2, 3, 4],
                         sf.merge_side_families(families, self.BOUNDS))

    def test_short_broll_inserts_stay_out(self):
        bounds = [(0.0, 6.0), (6.0, 7.2), (7.2, 13.0), (13.0, 14.0),
                  (14.0, 20.0)]
        families = [{"segments": [0, 2, 4], "total": 17.8},
                    {"segments": [1, 3], "total": 2.2}]
        self.assertEqual([0, 2, 4], sf.merge_side_families(families, bounds))

    def test_family_outside_the_main_span_stays_out(self):
        families = [{"segments": [0, 1, 2], "total": 15.0},
                    {"segments": [4, 5], "total": 7.0}]
        self.assertEqual([0, 1, 2], sf.merge_side_families(families,
                                                           self.BOUNDS))

    def test_tidy_runs_joins_neighbours_and_drops_slivers(self):
        runs = [(0.0, 3.0), (3.2, 6.0), (9.0, 9.3), (12.0, 20.0)]
        self.assertEqual([(0.0, 6.0), (12.0, 20.0)], sf.tidy_runs(runs))

    def test_tidy_runs_never_returns_empty_when_there_was_footage(self):
        self.assertEqual([(1.0, 1.6)], sf.tidy_runs([(1.0, 1.6), (5.0, 5.2)]))

    def test_tidy_runs_survives_garbage(self):
        self.assertEqual([], sf.tidy_runs([]))
        self.assertEqual([(0.0, 4.0)],
                         sf.tidy_runs([("x", 2.0), (0.0, 4.0), (9.0, 8.0)]))


class CompetitorThreePartTest(unittest.TestCase):
    """Ba doan A/B/C: hook tieng that -> than tat tieng cho voice -> duoi full.

    Day la cau truc nguoi dung mo ta, va tung sai het ca ba y: voice dat
    `at: 0` (de len hook), moi canh mang cung mot `nat_db` mac dinh (-25 dB),
    va footage bi cat cut theo do dai voice nen khong bao gio duoc xem tron.
    """

    RUNS = [(0.0, 20.0), (30.0, 50.0)]        # 40s footage sach, hai manh
    BOUNDS = [(0.0, 3.0), (3.0, 6.0), (6.0, 9.0), (9.0, 12.0), (12.0, 20.0),
              (30.0, 40.0), (40.0, 50.0)]

    def timeline(self, total, n=4):
        step = total / n
        return {"dur": total,
                "segments": [{"at": round(i * step, 3), "dur": round(step, 3)}
                             for i in range(n)],
                "words": [{"at": round(i * step, 3), "w": f"cau{i}"}
                          for i in range(n)]}

    def build(self, voice_dur=12.0):
        return webui.competitor_scenes(
            "goc-1.mp4", self.RUNS, self.BOUNDS, voice_dur,
            self.timeline(voice_dur))

    def test_hook_plays_first_at_full_natural_volume(self):
        scenes, info = self.build()
        self.assertIsNotNone(info["hook"])
        self.assertEqual(webui.COMPETITOR_NAT_FULL, scenes[0]["nat_db"])
        self.assertGreaterEqual(scenes[0]["dur"], webui.COMPETITOR_HOOK_MIN - .01)
        self.assertLessEqual(scenes[0]["dur"], webui.COMPETITOR_HOOK_MAX + .01)

    def test_voice_starts_after_the_hook_not_at_zero(self):
        scenes, info = self.build()
        self.assertAlmostEqual(scenes[0]["dur"], info["voice_at"], places=3)
        self.assertGreater(info["voice_at"], 0)

    def test_body_is_muted_and_lasts_exactly_the_voice(self):
        scenes, info = self.build(voice_dur=12.0)
        body = [s for s in scenes if s["nat_db"] == webui.COMPETITOR_NAT_MUTE]
        self.assertAlmostEqual(12.0, sum(s["dur"] for s in body), places=2)
        self.assertAlmostEqual(12.0, info["body"], places=2)

    def test_tail_returns_to_full_volume_and_shows_the_rest(self):
        scenes, info = self.build(voice_dur=12.0)
        tail = [s for s in scenes[1:]
                if s["nat_db"] == webui.COMPETITOR_NAT_FULL]
        self.assertAlmostEqual(28.0, sum(s["dur"] for s in tail), places=2)
        self.assertAlmostEqual(info["clean"], info["body"] + info["tail"],
                               places=2)

    def test_body_is_cut_at_sentence_boundaries(self):
        """Than phai doi hinh theo cau doc, khong phai mot canh 12 giay."""
        scenes, _ = self.build(voice_dur=12.0)
        body = [s for s in scenes if s["nat_db"] == webui.COMPETITOR_NAT_MUTE]
        self.assertGreaterEqual(len(body), 2)
        self.assertLessEqual(max(s["dur"] for s in body), webui.SCENE_MAX)

    def test_footage_is_never_looped_or_lost(self):
        scenes, info = self.build(voice_dur=12.0)
        self.assertAlmostEqual(40.0, info["clean"], places=2)
        for scene in scenes:
            end = scene["in"] + scene["dur"]
            self.assertTrue(any(a - .01 <= scene["in"] and end <= b + .01
                                for a, b in self.RUNS),
                            f"canh {scene} vuot ra ngoai footage sach")

    def test_voice_longer_than_footage_keeps_everything_muted(self):
        """Voice dai hon ca footage: khong con doan duoi, va khong lap hinh."""
        scenes, info = self.build(voice_dur=90.0)
        self.assertEqual(0.0, info["tail"])
        self.assertAlmostEqual(info["clean"] - info["voice_at"] + info["voice_at"],
                               info["body"] + info["tail"], places=2)

    def test_no_run_long_enough_means_no_hook_and_voice_at_zero(self):
        scenes, info = webui.competitor_scenes(
            "goc-1.mp4", [(0.0, 3.0)], [(0.0, 3.0)], 3.0, self.timeline(3.0, 1))
        self.assertIsNone(info["hook"])
        self.assertEqual(0.0, info["voice_at"])
        self.assertTrue(scenes)

    def test_empty_footage_is_not_a_crash(self):
        scenes, info = webui.competitor_scenes("goc-1.mp4", [], [], 10.0, {})
        self.assertEqual([], scenes)
        self.assertEqual(0.0, info["voice_at"])

    def test_take_runs_walks_across_the_gap(self):
        self.assertEqual([(15.0, 20.0), (30.0, 33.0)],
                         webui.take_runs(self.RUNS, 15.0, 8.0))
        self.assertEqual([], webui.take_runs(self.RUNS, 40.0, 5.0))


if __name__ == "__main__":
    unittest.main()
