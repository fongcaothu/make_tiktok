import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _r))
import webui                  # noqa: E402
import source_finder as SF    # noqa: E402

# webui.py chi gan ENGINE trong main(). Moi ham dung ENGINE (save_plan ->
# audio_files, ...) can no — load giong test_facebook_webui.py.
if getattr(webui, "ENGINE", None) is None:
    webui.ENGINE = webui.load_engine(
        Path(webui.__file__).resolve().parents[1] / "engine" / "make_tiktok.py")


def home_tmp(prefix="cmp_"):
    """Tempdir NAM TRONG HOME.

    `safe_path()` chan moi duong dan ngoai HOME, ma tempdir mac dinh cua macOS
    la `/var/folders/...` — nen test di qua HTTP se an 400 "Ngoai pham vi cho
    phep" chu khong phai loi that cua route. Dat trong project (AGENTS.md muc 8:
    "Test tren thu muc tam trong project").
    """
    return tempfile.TemporaryDirectory(
        prefix=prefix, dir=str(Path(__file__).resolve().parents[2]))


def make_project(root, name="project"):
    """Folder project hop le voi _plan.json rong."""
    folder = Path(root) / name
    folder.mkdir(parents=True, exist_ok=True)
    webui.init_project(folder)
    return folder


def start_server():
    server = webui.ThreadingHTTPServer(("127.0.0.1", 0), webui.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_port}"


def post(base, path, payload):
    req = urllib.request.Request(base + path,
        data=json.dumps(payload).encode(), headers={
            "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as response:
        return response.status, json.loads(response.read())


class CompetitorHostKindTest(unittest.TestCase):
    """Detect host: chi TikTok/YouTube vao giai ma doi thu; bao + FB giu cu."""

    def test_video_hosts(self):
        for u in ("https://www.tiktok.com/@x/video/123",
                  "https://tiktok.com/@x/video/123",
                  "https://www.youtube.com/watch?v=abc",
                  "https://youtu.be/abc",
                  "https://m.youtube.com/watch?v=abc",
                  "https://www.youtube-nocookie.com/embed/abc"):
            self.assertEqual(webui.competitor_host_kind(u), "video", u)

    def test_facebook_hosts_stay_old_flow(self):
        for u in ("https://www.facebook.com/watch?v=123",
                  "https://m.facebook.com/video.php?v=1",
                  "https://fb.watch/abc",
                  "https://fb.com/reel/1"):
            self.assertEqual(webui.competitor_host_kind(u), "facebook", u)

    def test_article_hosts_stay_old_flow(self):
        for u in ("https://vnexpress.net/tin-tuc.html",
                  "https://example.com/a",
                  "https://example.com.vn/b",
                  "https://tuoitre.vn/c"):
            self.assertEqual(webui.competitor_host_kind(u), "article", u)

    def test_garbage(self):
        for u in ("", None, "khong phai url", "file:///tmp/a.html", 42):
            self.assertEqual(webui.competitor_host_kind(u), "article", u)


class CompetitorRouteHostGuardTest(unittest.TestCase):
    """Route /api/competitor-timeline tu choi link khong phai video host."""

    def test_route_rejects_article_and_facebook_links(self):
        server, base = start_server()
        try:
            for url, hint in (("https://vnexpress.net/tin-tuc.html", "khong phai video"),
                              ("https://www.facebook.com/watch?v=1", "khong phai video")):
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    post(base, "/api/competitor-timeline", {"url": url, "project": "x"})
                self.assertEqual(400, caught.exception.code)
                body = json.loads(caught.exception.read())
                self.assertIn(hint, body["error"])
        finally:
            server.shutdown()
            server.server_close()

    def test_route_queues_competitor_job_for_tiktok(self):
        server, base = start_server()
        try:
            with home_tmp() as root:
                folder = make_project(root)
                with mock.patch.object(webui, "run_competitor_timeline_job",
                                       return_value=None):
                    status, body = post(base, "/api/competitor-timeline",
                                        {"url": "https://www.tiktok.com/@x/video/1",
                                         "folder": str(folder)})
                    self.assertEqual(200, status)
                    job = webui.JOBS[body["id"]]
                    # media_done chi bat sau khi video da import vao canh chinh.
                    self.assertFalse(job["media_done"])
                    self.assertEqual("competitor", job["kind"])
                    self.assertFalse(job["made"])
                    self.assertEqual([str(folder)], job["folders"])
        finally:
            server.shutdown()
            server.server_close()


class HookWindowTest(unittest.TestCase):
    """Heuristic chon hook 5-10s trong footage sach: phai co test, deterministic."""

    def test_picks_denser_window_and_moves_it_to_front(self):
        runs = [(0.0, 20.0)]
        bounds = [(0, 4), (4, 8), (8, 10), (10, 12), (12, 14), (14, 16), (16, 20)]
        win = SF.pick_hook_window(runs, bounds)
        self.assertIsNotNone(win)
        # Vung 6.5-16.5 co mat do cat canh cao nhat: 5 moc cat (8,10,12,14,16)
        # tren 10s = 0.5 cat/s. Vung [0,10] chi co 0.3.
        self.assertEqual((6.5, 16.5), (win["start"], win["end"]))
        self.assertEqual(10.0, win["window"])
        self.assertEqual(0.5, win["density"])
        scenes = [{"src": "goc-1.mp4", "in": 0.0, "dur": 20.0, "motion": "still"}]
        out, moved = SF.apply_hook_window(scenes, win)
        self.assertTrue(moved)
        self.assertEqual([10.0, 6.5, 3.5],
                         [round(s["dur"], 2) for s in out])   # hook + truoc + sau
        # Khong mat, khong lap: tong thoi luong giu nguyen, cua so chi xuat hien 1 lan.
        self.assertEqual(20.0, sum(s["dur"] for s in out))
        self.assertEqual((6.5, 16.5),
                         (out[0]["in"], round(out[0]["in"] + out[0]["dur"], 2)))
        timings = [(s["in"], round(s["in"] + s["dur"], 2)) for s in out]
        self.assertEqual(len(timings), len({t for t in timings}))

    def test_best_window_already_at_front_returns_none(self):
        runs = [(0.0, 20.0)]
        bounds = [(0, 2), (2, 4), (4, 6), (6, 20)]   # cat day o dau
        win = SF.pick_hook_window(runs, bounds)
        self.assertIsNone(win)                       # di chuyen la no-op -> trung thuc

    def test_no_run_long_enough_returns_none(self):
        runs = [(0.0, 3.0), (3.0, 6.0)]
        self.assertIsNone(SF.pick_hook_window(runs, [(0, 3), (3, 6)]))

    def test_apply_hook_window_noop_when_already_first(self):
        scenes = [{"src": "g.mp4", "in": 0.0, "dur": 20.0}]
        out, moved = SF.apply_hook_window(scenes, {"start": 0.0, "end": 8.0})
        self.assertFalse(moved)
        self.assertIs(out, scenes)

    def test_apply_hook_window_splits_second_scene(self):
        scenes = [{"src": "g.mp4", "in": 0.0, "dur": 5.0},
                  {"src": "g.mp4", "in": 5.0, "dur": 20.0}]
        out, moved = SF.apply_hook_window(scenes, {"start": 12.0, "end": 20.0})
        self.assertTrue(moved)
        self.assertEqual(4, len(out))
        self.assertEqual(25.0, round(sum(s["dur"] for s in out), 2))
        # Cua so 12-20 o dau; cac phan khac giu nguyen thu tu.
        self.assertEqual((12.0, 20.0), (out[0]["in"], round(out[0]["in"] + out[0]["dur"], 2)))
        self.assertEqual((0.0, 5.0), (out[1]["in"], round(out[1]["in"] + out[1]["dur"], 2)))
        self.assertEqual((5.0, 12.0), (out[2]["in"], round(out[2]["in"] + out[2]["dur"], 2)))
        self.assertEqual((20.0, 25.0), (out[3]["in"], round(out[3]["in"] + out[3]["dur"], 2)))

    def test_apply_hook_window_invalid_input(self):
        scenes = [{"src": "g.mp4", "in": 0.0, "dur": 20.0}]
        for win in (None, {}, {"start": 0, "end": 0.4}, {"start": "x", "end": "y"}):
            out, moved = SF.apply_hook_window(scenes, win)
            self.assertFalse(moved)
            self.assertIs(out, scenes)


class CompetitorAutofillTest(unittest.TestCase):
    """Footage ngan hon voice: auto_sources truoc, fallback deterministic sau."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = make_project(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_missing_too_small_returns_empty(self):
        self.assertEqual([], webui.competitor_autofill(
            self.folder, [{"src": "a.jpg", "dur": 4.0}], 0.3))

    def test_no_scenes_returns_empty(self):
        # Search tat thi khong co scene nao de fallback lap lai -> rong.
        with mock.patch.object(webui, "search_status",
                               return_value={"ready": False, "why": "test"}):
            self.assertEqual([], webui.competitor_autofill(self.folder, [], 10.0))

    def test_search_ready_appends_image_scenes_covering_missing(self):
        scenes = [{"src": "goc-1.mp4", "in": 0.0, "dur": 6.0, "motion": "still"}]
        with mock.patch.object(webui, "search_status",
                               return_value={"ready": True, "engine": "google"}):
            with mock.patch.object(webui, "search_query", return_value="oto moi"):
                with mock.patch.object(webui, "article_date",
                                       return_value="2026-08-31"):
                    with mock.patch.object(webui, "auto_sources",
                                           return_value={"added": ["a1.jpg", "a2.jpg"],
                                                         "engine": "google"}):
                        extra = webui.competitor_autofill(self.folder, scenes, 15.0)
        self.assertTrue(extra)
        self.assertGreaterEqual(sum(s["dur"] for s in extra), 15.0)
        for s in extra:
            self.assertEqual("still", s.get("motion"))
            self.assertEqual(0.0, s.get("in"))
        # Khong dung vao scenes goc.
        self.assertEqual(1, len(scenes))
        self.assertEqual(6.0, scenes[0]["dur"])

    def test_search_not_ready_falls_back_deterministic(self):
        scenes = [{"src": "goc-1.mp4", "in": 0.0, "dur": 3.0, "motion": "still"},
                  {"src": "goc-1.mp4", "in": 3.0, "dur": 4.0, "motion": "still"}]
        before = [dict(s) for s in scenes]
        with mock.patch.object(webui, "search_status",
                               return_value={"ready": False, "why": "test"}):
            extra = webui.competitor_autofill(self.folder, scenes, 10.0)
        self.assertTrue(extra)
        self.assertGreaterEqual(sum(s["dur"] for s in extra), 10.0)
        # Fallback lap dung doan dai nhat (4.0s) -> 4+4+2.
        self.assertEqual([4.0, 4.0, 2.0], [round(s["dur"], 2) for s in extra])
        for s in extra:
            self.assertEqual("goc-1.mp4", s["src"])
            self.assertEqual(3.0, s["in"])
        # Scenes goc khong bi sua.
        self.assertEqual(before, scenes)

    def test_search_ready_but_nothing_found_falls_back(self):
        scenes = [{"src": "goc-1.mp4", "in": 0.0, "dur": 5.0, "motion": "still"}]
        with mock.patch.object(webui, "search_status",
                               return_value={"ready": True, "engine": "ddg"}):
            with mock.patch.object(webui, "auto_sources", return_value={
                    "added": [], "engine": "ddg"}):
                extra = webui.competitor_autofill(self.folder, scenes, 8.0)
        self.assertTrue(extra)
        self.assertGreaterEqual(sum(s["dur"] for s in extra), 8.0)

    def test_autofill_error_does_not_raise(self):
        scenes = [{"src": "goc-1.mp4", "in": 0.0, "dur": 5.0, "motion": "still"}]
        with mock.patch.object(webui, "search_status",
                               return_value={"ready": True}):
            with mock.patch.object(webui, "auto_sources",
                                   side_effect=RuntimeError("network down")):
                extra = webui.competitor_autofill(self.folder, scenes, 8.0)
        # search loi thi van ra fallback, khong nem ra ngoai.
        self.assertTrue(extra)
        self.assertGreaterEqual(sum(s["dur"] for s in extra), 8.0)


class CompetitorJobTest(unittest.TestCase):
    """Lock lifecycle + thu tu voice-truoc-hinh + media_done + autofill + release."""

    VIDEO_DUR = 20.0
    VOICE_DUR = 12.0

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = make_project(self._tmp.name)
        self.url = "https://www.tiktok.com/@x/video/1"
        self.calls = []
        self.lock_seen = None

    def tearDown(self):
        self._tmp.cleanup()

    def _job(self):
        jid = "job-test-1"
        webui.JOBS[jid] = {"status": "queued", "progress": 0, "log": [],
                           "outputs": [], "proc": None, "cancel": False,
                           "kind": "competitor", "folders": [str(self.folder)],
                           "saved": [], "made": False,
                           "media_done": False, "kept": False}
        return jid

    def _patch_job_deps(self, analyze_side_effect=None):
        """Mock toan bo buoc ngoai (download/audio/gemini/tts/hook/analyze)."""
        video = Path(self._tmp.name) / "video-src.mp4"
        video.write_bytes(b"fake-video")

        def _probe(path):
            p = str(path)
            return self.VIDEO_DUR if p.endswith(".mp4") else self.VOICE_DUR

        def _run_tts(job, folder, text, profile, speed):
            self.calls.append("tts")
            wav = Path(folder) / "voice.wav"
            wav.write_bytes(b"fake-wav")
            return wav

        def _analyze(video_path, work, on_log=None):
            self.calls.append("analyze")
            self.lock_seen = webui.automation_lock_public(self.folder)
            if analyze_side_effect is not None:
                raise analyze_side_effect
            return {"source_runs": [{"start": 2.0, "end": 6.0},
                                    {"start": 8.0, "end": 12.0}],
                    "bounds": [{"start": 0.0, "end": 2.0},
                               {"start": 2.0, "end": 6.0},
                               {"start": 6.0, "end": 8.0},
                               {"start": 8.0, "end": 12.0},
                               {"start": 12.0, "end": 20.0}]}

        def _extract_audio(video, dest, on_proc=None):
            self.calls.append("audio")
            Path(dest).parent.mkdir(parents=True, exist_ok=True)
            Path(dest).write_bytes(b"fake-audio")
            return Path(dest)

        patchers = [
            mock.patch.object(webui.SF, "_download",
                              return_value=video),
            mock.patch.object(webui.VU, "extract_audio",
                              side_effect=_extract_audio),
            mock.patch.object(webui, "gemini_transcribe",
                              return_value="Toyota ra mat xe moi. Doanh so tang 10%."),
            mock.patch.object(webui, "ai_rewrite",
                              side_effect=lambda t, ti, s, k:
                                  ("Hook cau chuyen" if k == "hook" else
                                   "Toyota ra mat xe moi. Doanh so tang 10%.")),
            mock.patch.object(webui, "run_tts", side_effect=_run_tts),
            mock.patch.object(webui, "make_hook", return_value=None),
            mock.patch.object(webui, "make_nguon", return_value=None),
            mock.patch.object(webui, "probe_duration", side_effect=_probe),
            mock.patch.object(webui, "search_status",
                              return_value={"ready": False, "why": "test"}),
            mock.patch.object(webui.SF, "analyze", side_effect=_analyze),
        ]
        for p in patchers:
            p.start()
        self.addCleanup(lambda: [p.stop() for p in patchers])

    def test_success_lock_lifecycle_and_order(self):
        jid = self._job()
        self._patch_job_deps()
        # Lock chua co truoc job.
        self.assertFalse(webui.automation_lock_public(self.folder)["locked"])
        webui.run_competitor_timeline_job(jid, self.url, self.folder, False)
        job = webui.JOBS[jid]
        self.assertEqual("done", job["status"])
        self.assertTrue(job["media_done"])
        # Voice truoc phan tich hinh (yeu cau thu tu cua skill).
        self.assertEqual(["audio", "tts", "analyze"], self.calls)
        # Lock dang giu dung stage trong luc analyze...
        self.assertTrue(self.lock_seen["locked"])
        self.assertEqual("Đang phân tích hình ảnh (tìm footage gốc)",
                         self.lock_seen["stage"])
        # ...va da release sau khi xong (ke ca thanh cong).
        self.assertFalse(webui.automation_lock_public(self.folder)["locked"])
        # Footage 8s < voice 12s -> autofill fallback da chen them scene.
        doc = webui.read_plan_doc(self.folder)
        total = sum(float(s.get("dur") or 0) for s in doc.get("scenes") or [])
        self.assertGreaterEqual(total, self.VOICE_DUR)
        voice = doc.get("voice") or []
        self.assertEqual(1, len(voice))
        self.assertEqual("voice.wav", voice[0]["src"])

    def test_error_releases_lock(self):
        jid = self._job()
        self._patch_job_deps(analyze_side_effect=RuntimeError("boom"))
        webui.run_competitor_timeline_job(jid, self.url, self.folder, False)
        job = webui.JOBS[jid]
        self.assertEqual("error", job["status"])
        # don_job (kept=True) ghi them dong cuoi; loi that phai nam trong log.
        self.assertTrue(any("boom" in line for line in job["log"]))
        self.assertFalse(webui.automation_lock_public(self.folder)["locked"])

    def test_cancel_releases_lock(self):
        jid = self._job()
        self._patch_job_deps(analyze_side_effect=webui.Cancelled())
        webui.run_competitor_timeline_job(jid, self.url, self.folder, False)
        job = webui.JOBS[jid]
        self.assertEqual("cancelled", job["status"])
        self.assertFalse(webui.automation_lock_public(self.folder)["locked"])

    def test_cancel_before_import_keeps_plan_untouched(self):
        jid = self._job()
        self._patch_job_deps()
        # Huy ngay sau download: chua import media, chua bat media_done.
        webui.JOBS[jid]["cancel"] = True
        webui.run_competitor_timeline_job(jid, self.url, self.folder, False)
        job = webui.JOBS[jid]
        self.assertEqual("cancelled", job["status"])
        self.assertFalse(job["media_done"])
        self.assertFalse(webui.automation_lock_public(self.folder)["locked"])

    def test_own_lock_not_rejected_by_route(self):
        """Job giu lease cua chinh no: re-acquire cung token khong bi tu choi."""
        token = webui.automation_lock_acquire(
            self.folder, "job-x", "stage", "source", 5)
        self.assertTrue(webui.automation_lock_beat(
            self.folder, token, "stage2", "voice", 50))
        self.assertTrue(webui.automation_lock_release(self.folder, token))
        self.assertFalse(webui.automation_lock_public(self.folder)["locked"])


if __name__ == "__main__":
    unittest.main()
