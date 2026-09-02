"""Duong automation (`bin/make-tiktok-api build-url` -> queue_import_url).

Day la duong CHAY THAT khi gui link cho bot Hermes — khong phai
telegram_worker.py. Bon loi duoi day deu tung nam tren duong nay va deu
khong co test nao che.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(ROOT / "files" / _r))
import webui  # noqa: E402

if getattr(webui, "ENGINE", None) is None:
    webui.ENGINE = webui.load_engine(ROOT / "files" / "engine" / "make_tiktok.py")


class AutomationRewriteTest(unittest.TestCase):
    """Rewrite hong KHONG duoc giet job — job chet thi don_job() xoa ca folder."""

    def test_failure_keeps_original_text(self):
        with mock.patch.object(webui, "ai_rewrite",
                               side_effect=RuntimeError("lam doi chu so")):
            out, why = webui.automation_rewrite("script", "Ban goc 15%", "t", "s")
        self.assertEqual(out, "Ban goc 15%")
        self.assertIn("giu ban goc", why)

    def test_empty_output_keeps_original_text(self):
        with mock.patch.object(webui, "ai_rewrite", return_value="   "):
            out, why = webui.automation_rewrite("hook", "Tieu de goc", "t", "s")
        self.assertEqual(out, "Tieu de goc")
        self.assertIn("giu ban goc", why)

    def test_success_uses_rewritten_text(self):
        with mock.patch.object(webui, "ai_rewrite", return_value=" Ban moi "):
            out, why = webui.automation_rewrite("script", "cu", "t", "s")
        self.assertEqual(out, "Ban moi")
        self.assertEqual(why, "")


class AutomationFillScenesTest(unittest.TestCase):
    """O do chan render ca project; lap anh lien tiep thi nhin ra ngay."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="autofill_", dir=ROOT))
        for n in ("a.jpg", "b.jpg", "c.jpg", "clip.mp4"):
            (self.d / n).write_bytes(b"x")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_fills_need_scenes_and_clears_flag(self):
        out = webui.automation_fill_scenes(
            self.d, [{"src": "a.jpg", "dur": 4},
                     {"src": "", "dur": 4, "need": True}],
            {"clip.mp4": True})
        self.assertTrue(all(r.get("src") for r in out))
        self.assertTrue(all("need" not in r for r in out))

    def test_never_fills_with_a_video(self):
        """`dur` da chot; nhet video ngan hon vao la bay -stream_loop."""
        out = webui.automation_fill_scenes(
            self.d, [{"src": "", "dur": 4, "need": True}] * 3,
            {"clip.mp4": True})
        self.assertNotIn("clip.mp4", [r["src"] for r in out])

    def test_breaks_adjacent_repeat_when_another_image_is_free(self):
        out = webui.automation_fill_scenes(
            self.d, [{"src": "a.jpg"}, {"src": "a.jpg"}], {"clip.mp4": True})
        self.assertNotEqual(out[0]["src"], out[1]["src"])

    def test_breaks_repeat_even_when_every_image_is_already_used(self):
        """Cho da sut: doi anh chi khi CON anh chua dung thi cap lap CUOI cung
        nam nguyen do. Pool >= 2 anh thi khong duoc con cap lap nao."""
        scenes = [{"src": "a.jpg"}, {"src": "b.jpg"}, {"src": "c.jpg"},
                  {"src": "a.jpg"}, {"src": "a.jpg"}]
        out = webui.automation_fill_scenes(self.d, scenes, {"clip.mp4": True})
        srcs = [r["src"] for r in out]
        self.assertEqual(
            0, sum(1 for i in range(1, len(srcs)) if srcs[i] == srcs[i - 1]),
            srcs)

    def test_spreads_usage_instead_of_piling_on_one_image(self):
        scenes = [{"src": "a.jpg"} for _ in range(6)]
        out = webui.automation_fill_scenes(self.d, scenes, {"clip.mp4": True})
        srcs = [r["src"] for r in out]
        self.assertEqual(0, sum(1 for i in range(1, len(srcs))
                                if srcs[i] == srcs[i - 1]), srcs)
        self.assertGreaterEqual(len(set(srcs)), 3, srcs)

    def test_single_image_pool_cannot_avoid_repeat_and_must_not_crash(self):
        one = Path(tempfile.mkdtemp(prefix="autoone_", dir=ROOT))
        try:
            (one / "only.jpg").write_bytes(b"x")
            out = webui.automation_fill_scenes(
                one, [{"src": "", "need": True}, {"src": "", "need": True}], {})
            self.assertEqual(["only.jpg", "only.jpg"], [r["src"] for r in out])
        finally:
            shutil.rmtree(one, ignore_errors=True)

    def test_does_not_mutate_input(self):
        scenes = [{"src": "", "dur": 4, "need": True}]
        webui.automation_fill_scenes(self.d, scenes, {})
        self.assertTrue(scenes[0]["need"])

    def test_no_images_at_all_leaves_scenes_alone(self):
        empty = Path(tempfile.mkdtemp(prefix="autoempty_", dir=ROOT))
        try:
            scenes = [{"src": "", "need": True}]
            self.assertEqual(webui.automation_fill_scenes(empty, scenes, {}),
                             scenes)
        finally:
            shutil.rmtree(empty, ignore_errors=True)


class AutomationQueryTest(unittest.TestCase):
    """Duong bridge phai tim source theo TUNG Y nhu duong WebUI.

    Truoc day no chi dung mot cau (`search_query(folder)`) nen tren cung mot
    bai no tim it anh han han duong WebUI.
    """

    TITLE = "Cong an canh bao thu doan lua dao the ngan hang"
    SCRIPT = ("Cau mot noi ve danh trao chip tren the ngan hang cua khach. "
              "Ngan. Cau hai noi ve doi tuong loi dung luc thanh toan; "
              "cau ba noi ve phoi the gia.")

    def test_title_comes_first(self):
        qs = webui.automation_queries(self.TITLE, self.SCRIPT)
        self.assertEqual(" ".join(self.TITLE.split()), qs[0])

    def test_sentences_are_capped_at_14_words(self):
        """DDG co the tu 10 ket qua dung thanh RONG khi cau qua dai."""
        long = " ".join(f"tu{i}" for i in range(40)) + "."
        qs = webui.automation_queries("", long)
        self.assertTrue(all(len(q.split()) <= 14 for q in qs[1:]), qs)

    def test_drops_sentences_shorter_than_four_words(self):
        qs = webui.automation_queries(self.TITLE, self.SCRIPT)
        self.assertNotIn("Ngan.", qs)

    def test_splits_on_semicolon_like_the_web_path(self):
        qs = webui.automation_queries("", "phan mot dai bon chu; phan hai dai bon chu")
        self.assertEqual(2, len(qs), qs)

    def test_deduplicates_and_caps_at_seven(self):
        script = " ".join(["cau nay lap di lap lai."] * 20)
        qs = webui.automation_queries("tieu de", script)
        self.assertLessEqual(len(qs), 7)
        self.assertEqual(len({q.casefold() for q in qs}), len(qs))

    def test_empty_input_gives_no_queries(self):
        self.assertEqual([], webui.automation_queries("", ""))


class AutomationExpandTest(unittest.TestCase):
    """Dung ngay khi da du target — moi cau la mot vong ra mang."""

    def setUp(self):
        self.job = {"log": []}

    def test_stops_as_soon_as_target_is_met(self):
        calls = []

        def fake_related(folder, q, *a, **k):
            calls.append(q)
            return {"added": ["a.jpg"], "total": 5, "target": 5}

        with (mock.patch.object(webui, "related_article_sources", fake_related),
              mock.patch.object(webui, "auto_sources") as direct):
            got = webui.automation_expand_sources(
                self.job, "/x", "tieu de", "cau mot dai bon chu. cau hai dai bon chu.",
                "", 40.0)
        self.assertEqual(1, len(calls))          # du roi thi khong goi cau hai
        direct.assert_not_called()               # va khong can tim anh truc tiep
        self.assertEqual(["a.jpg"], got)

    def test_falls_back_to_direct_image_search_per_sentence(self):
        seen = []

        def fake_direct(folder, q, *a, **k):
            seen.append(q)
            return {"added": [], "total": 1, "target": 9}

        with (mock.patch.object(webui, "related_article_sources",
                                return_value={"added": [], "total": 1, "target": 9}),
              mock.patch.object(webui, "auto_sources", fake_direct)):
            webui.automation_expand_sources(
                self.job, "/x", "tieu de",
                "cau mot dai bon chu. cau hai dai bon chu. cau ba dai bon chu.",
                "", 40.0)
        self.assertGreaterEqual(len(seen), 3)    # thu tung y, khong chi mot cau

    def test_search_failure_does_not_kill_the_job(self):
        with (mock.patch.object(webui, "related_article_sources",
                                side_effect=RuntimeError("mang hong")),
              mock.patch.object(webui, "auto_sources",
                                side_effect=RuntimeError("mang hong"))):
            got = webui.automation_expand_sources(
                self.job, "/x", "t", "cau mot dai bon chu.", "", 40.0)
        self.assertEqual([], got)
        self.assertTrue(any("mang hong" in x for x in self.job["log"]))

    def test_shortage_is_logged_not_raised(self):
        """Thieu source khong duoc lam do ca job — canh trong thanh o do."""
        with (mock.patch.object(webui, "related_article_sources",
                                return_value={"added": [], "total": 2, "target": 9}),
              mock.patch.object(webui, "auto_sources",
                                return_value={"added": [], "total": 2, "target": 9})):
            webui.automation_expand_sources(
                self.job, "/x", "t", "cau mot dai bon chu.", "", 40.0)
        self.assertTrue(any("o do" in x for x in self.job["log"]), self.job["log"])


class AutomationMediaTest(unittest.TestCase):
    """Bo ghep phai nhin thay MOI anh trong project, khong chi anh cua bai."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="automd_", dir=ROOT))
        for n in ("goc.jpg", "tim-them.jpg"):
            (self.d / n).write_bytes(b"x")
        (self.d / "_src_alt.json").write_text(
            '{"tim-them.jpg": "Anh tim them ve chu de"}', encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_includes_images_that_are_not_in_job_outputs(self):
        """`automation_expand_sources()` chay TRUOC va tai them anh; nhung anh
        do khong nam trong job['outputs']."""
        outputs = [{"name": "goc.jpg", "kind": "image", "alt": "anh goc"}]
        names = [m["name"] for m in webui.automation_media(self.d, outputs)]
        self.assertIn("tim-them.jpg", names)
        self.assertIn("goc.jpg", names)

    def test_alt_comes_from_the_alt_store(self):
        rows = {m["name"]: m["alt"]
                for m in webui.automation_media(self.d, [], "tieu de")}
        self.assertEqual("Anh tim them ve chu de", rows["tim-them.jpg"])

    def test_falls_back_to_title_when_no_alt_is_known(self):
        rows = {m["name"]: m["alt"]
                for m in webui.automation_media(self.d, [], "tieu de bai")}
        self.assertEqual("tieu de bai", rows["goc.jpg"])


class AutomationMotionTest(unittest.TestCase):
    """`article_scene_layout()` tra ve `still` cho MOI canh; duong automation
    khong co ai chua lai nen video giao ra la chuoi anh dung im."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="automo_", dir=ROOT))
        import subprocess
        for n in ("a.jpg", "b.jpg", "c.jpg"):
            subprocess.run(["ffmpeg", "-y", "-v", "quiet", "-f", "lavfi", "-i",
                            "color=c=blue:s=1600x900:d=1", "-frames:v", "1",
                            str(self.d / n)], check=True)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_no_scene_is_left_still(self):
        sc = [{"src": n, "motion": "still"} for n in ("a.jpg", "b.jpg", "c.jpg")]
        out = webui.automation_motions(self.d, sc, seed=1)
        self.assertNotIn("still", [x["motion"] for x in out])

    def test_never_repeats_the_previous_motion(self):
        sc = [{"src": "a.jpg", "motion": "still"} for _ in range(8)]
        m = [x["motion"] for x in webui.automation_motions(self.d, sc, seed=7)]
        self.assertEqual(0, sum(1 for i in range(1, len(m)) if m[i] == m[i - 1]), m)

    def test_video_scene_stays_still(self):
        """Video da tu co chuyen dong; chong them zoompan len la thua."""
        import subprocess
        subprocess.run(["ffmpeg", "-y", "-v", "quiet", "-f", "lavfi", "-i",
                        "color=c=red:s=320x240:d=1", str(self.d / "v.mp4")],
                       check=True)
        out = webui.automation_motions(self.d, [{"src": "v.mp4"}], seed=1)
        self.assertEqual("still", out[0]["motion"])

    def test_missing_file_is_left_untouched(self):
        out = webui.automation_motions(self.d, [{"src": "khong-co.jpg"}], seed=1)
        self.assertNotIn("motion", out[0])

    def test_does_not_mutate_input(self):
        sc = [{"src": "a.jpg", "motion": "still"}]
        webui.automation_motions(self.d, sc, seed=1)
        self.assertEqual("still", sc[0]["motion"])


class AutomationMusicTest(unittest.TestCase):
    """Truoc day duong nay luon luu `music: None` — video giao ra khong co nhac."""

    def test_no_voice_means_no_music(self):
        self.assertIsNone(webui.automation_music("/bat/ky", 0))

    def test_prefers_a_track_long_enough_for_the_whole_video(self):
        lib = [{"name": "ngan.mp3", "dur": 10}, {"name": "dai.mp3", "dur": 300}]
        with (mock.patch.object(webui, "music_library_full", return_value=lib),
              mock.patch.object(webui, "set_music",
                                return_value=Path("/x/dai.mp3"))):
            clip = webui.automation_music("/x", 90.0)
        self.assertEqual(clip[0]["src"], "dai.mp3")
        self.assertEqual(clip[0]["dur"], 90.0)

    def test_empty_library_is_not_an_error(self):
        with mock.patch.object(webui, "music_library_full", return_value=[]):
            self.assertIsNone(webui.automation_music("/x", 90.0))


class SearchStatusTest(unittest.TestCase):
    """`images` phai noi DUNG kha nang thuc te cua bo tim kiem dang dung."""

    def test_duckduckgo_does_find_images(self):
        """find_media() goi ddg_media(q,'image',..) bat ke engine nao — endpoint
        i.js khong can khoa. Bao `images: False` la sai, va sai theo huong lam
        nguoi dung tuong bo tim anh dang tat."""
        with mock.patch.dict(webui.SEARCH, {"key": "", "cx": ""}, clear=False):
            st = webui.search_status()
        self.assertEqual("ddg", st["engine"])
        self.assertTrue(st["images"])
        self.assertNotIn("khong tim duoc anh", st["why"])

    def test_google_key_still_reported_as_google(self):
        with mock.patch.dict(webui.SEARCH, {"key": "k", "cx": "c"}, clear=False):
            st = webui.search_status()
        self.assertEqual("google", st["engine"])
        self.assertTrue(st["images"])


class ClaimRankingTest(unittest.TestCase):
    """`scene_claim` CONG diem, khong duoc noi long cong loc `_rel`."""

    def test_claim_match_ranks_higher(self):
        items = [{"title": "anh chung chung"},
                 {"title": "anh co cau bien Vinh Tuy sap"}]
        webui.rank_media(items, "tai nan", None, claim="cau bien Vinh Tuy sap")
        self.assertEqual("anh co cau bien Vinh Tuy sap", items[0]["title"])

    def test_claim_does_not_change_rel_gate(self):
        """`_rel` van chi tinh tren cau tim — do chinh xac khong bi noi long."""
        a = [{"title": "hoan toan lac de"}]
        webui.rank_media(a, "tai nan giao thong", None, claim="")
        base = a[0]["_rel"]
        b = [{"title": "hoan toan lac de"}]
        webui.rank_media(b, "tai nan giao thong", None,
                         claim="hoan toan lac de")
        self.assertEqual(base, b[0]["_rel"])

    def test_no_claim_behaves_exactly_as_before(self):
        items = [{"title": "mot hai ba"}]
        webui.rank_media(items, "mot hai", None)
        self.assertEqual(0.0, items[0]["_claim_rel"])


class SceneSecondsTest(unittest.TestCase):
    """Goi JSON den tu client — float() tho se nem ra giua endpoint."""

    def test_reads_real_numbers(self):
        self.assertEqual(12.5, webui.scene_seconds(12.5))
        self.assertEqual(8.0, webui.scene_seconds("8"))

    def test_garbage_means_unknown_not_crash(self):
        for bad in (None, "x", "", [], {}, -3, float("nan"), float("inf")):
            self.assertEqual(0.0, webui.scene_seconds(bad), repr(bad))


class AutoVideoModeTest(unittest.TestCase):
    """Che do "Tu dong tao video": MOT cua vao cho ca ba loai link.

    Web UI (cong tac) va Hermes (`make-tiktok-api build-url`) phai di chung
    duong — day la yeu cau chinh, va cung la thu de troi ra nhat.
    """

    def _queue(self, url, render=True):
        made = {}

        def fake_thread(target=None, args=(), daemon=None):
            made["target"] = getattr(target, "__name__", "")
            made["args"] = args

            class T:
                def start(self_inner):
                    pass
            return T()

        with (mock.patch.object(webui.threading, "Thread", fake_thread),
              mock.patch.object(webui, "new_project",
                                return_value=Path("/tmp/x"))):
            jid = webui.queue_import_url(url, render)
        return jid, webui.JOBS[jid], made

    def test_article_link_uses_the_shared_import_job(self):
        jid, job, made = self._queue("https://vnexpress.net/a.html")
        self.assertEqual("article", job["link_kind"])
        self.assertEqual("run_import_url_job", made["target"])
        self.assertTrue(job["render"])

    def test_facebook_link_is_accepted_now(self):
        """Truoc day link Facebook bi tu choi thang o day."""
        jid, job, made = self._queue("https://www.facebook.com/watch?v=1")
        self.assertEqual("facebook", job["link_kind"])
        self.assertEqual("run_import_url_job", made["target"])

    def test_competitor_video_link_uses_the_competitor_job(self):
        jid, job, made = self._queue("https://www.tiktok.com/@x/video/1")
        self.assertEqual("video", job["link_kind"])
        self.assertEqual("run_competitor_auto_job", made["target"])

    def test_bad_link_is_rejected(self):
        for bad in ("", "khong phai url", "file:///tmp/a", "ftp://x/y"):
            with self.assertRaises(ValueError, msg=bad):
                webui.queue_import_url(bad, True)

    def test_render_flag_defaults_off_for_the_old_bridge_call(self):
        """`build-url` cu (khong gui `render`) khong duoc tu nhien render."""
        jid, job, made = self._queue("https://vnexpress.net/a.html", False)
        self.assertFalse(job["render"])


class CompetitorSourceLabelTest(unittest.TestCase):
    """Vach `Theo: ...` phai la ten kenh THAT.

    Ban render that truoc khi vá hien nguyen van "Theo: (nguon goc)" — mot
    chuoi giu cho lot ra ban giao.
    """

    def test_tiktok_handle_from_the_url(self):
        self.assertEqual("TikTok @kosocho.official", webui.competitor_source_label(
            "https://www.tiktok.com/@kosocho.official/video/7680771552194972936"))

    def test_tiktok_without_handle(self):
        self.assertEqual("TikTok", webui.competitor_source_label(
            "https://www.tiktok.com/video/123"))

    def test_youtube(self):
        for u in ("https://youtu.be/abc", "https://www.youtube.com/watch?v=abc"):
            self.assertEqual("YouTube", webui.competitor_source_label(u), u)

    def test_never_returns_the_old_placeholder(self):
        for u in ("", None, "khong phai url", "https://x.example/a"):
            self.assertNotIn("nguon goc", webui.competitor_source_label(u))

    def test_garbage_still_gives_something_printable(self):
        self.assertTrue(webui.competitor_source_label(None).strip())


class ProjectVideoTest(unittest.TestCase):
    """Thumb project phai chi ra duoc ban render de bam vao xem."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="autovid_", dir=ROOT))

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_none_when_project_has_no_render(self):
        (self.d / "anh.jpg").write_bytes(b"x")
        self.assertIsNone(webui.project_video(self.d))

    def test_finds_the_output_by_the_tiktok_naming_rule(self):
        (self.d / "ban-tin_tiktok.mp4").write_bytes(b"x")
        self.assertEqual("ban-tin_tiktok.mp4", webui.project_video(self.d).name)

    def test_a_source_video_is_not_mistaken_for_the_output(self):
        """Quy uoc: output CO `_tiktok` trong ten; source thi khong."""
        (self.d / "clip-nguon.mp4").write_bytes(b"x")
        self.assertIsNone(webui.project_video(self.d))

    def test_picks_the_newest_render(self):
        import time as _t
        (self.d / "cu_tiktok.mp4").write_bytes(b"x")
        _t.sleep(0.02)
        (self.d / "moi_tiktok.mp4").write_bytes(b"x")
        self.assertEqual("moi_tiktok.mp4", webui.project_video(self.d).name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
