"""Duong automation (`bin/make-tiktok-api build-url` -> queue_import_url).

Day la duong CHAY THAT khi gui link cho bot Hermes — khong phai
telegram_worker.py. Bon loi duoi day deu tung nam tren duong nay va deu
khong co test nao che.
"""
import json
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(ROOT / "files" / _r))
import webui  # noqa: E402

if getattr(webui, "ENGINE", None) is None:
    webui.ENGINE = webui.load_engine(ROOT / "files" / "engine" / "make_tiktok.py")


def fake_voice_timeline(folder, total=12.0, parts=3):
    """`voice.wav` gia + `_voice_timeline.json` khop van tay cua no.

    `timeline_load()` doi ca hai: khong co wav thi no nem "Chua co voice.wav",
    con sai `sig` thi no di TINH LAI bang cach doc file am thanh that.
    """
    folder = Path(folder)
    (folder / "voice.wav").write_bytes(b"RIFF0000WAVEfmt ")
    step = total / parts
    (folder / webui.TL_FILE).write_text(json.dumps({
        "sig": webui.voice_sig(folder), "dur": total,
        "segments": [{"at": round(i * step, 3), "dur": round(step, 3)}
                     for i in range(parts)],
        "words": [{"at": round(i * total / 24, 3), "w": f"chu{i}"}
                  for i in range(24)],
    }), encoding="utf-8")


class AutomationRewriteTest(unittest.TestCase):
    """AGENTS.md muc 7: AI viet lai hong phai THANH LOI, khong doc bai goc.

    Ban truoc giu ban goc va chi ghi log — tuc mot lan rewrite truot la video
    giao ra doc nguyen van bai bao. Doi lai cho nghiem ngat nay khi Telegram
    chuyen sang goi chung pipeline: truoc do chi rieng telegram_worker bat
    loi, gio ca ba duong deu di qua day.
    """

    def test_failure_is_an_error_not_a_fallback(self):
        with mock.patch.object(webui, "ai_rewrite",
                               side_effect=RuntimeError("lam doi chu so")):
            with self.assertRaisesRegex(RuntimeError, "lam doi chu so"):
                webui.automation_rewrite("script", "Ban goc 15%", "t", "s")

    def test_empty_output_is_an_error(self):
        with mock.patch.object(webui, "ai_rewrite", return_value="   "):
            with self.assertRaisesRegex(RuntimeError, "tra ve rong"):
                webui.automation_rewrite("hook", "Tieu de goc", "t", "s")

    def test_success_uses_rewritten_text(self):
        with mock.patch.object(webui, "ai_rewrite", return_value=" Ban moi "):
            out, why = webui.automation_rewrite("script", "cu", "t", "s")
        self.assertEqual(out, "Ban moi")
        self.assertEqual(why, "")

    def test_import_stops_before_creating_a_folder_when_ai_is_off(self):
        """Chua co AI thi dung TRUOC new_project() — khong de lai folder rac."""
        job = {"status": "queued", "progress": 0, "log": [], "outputs": [],
               "folders": [], "made": False, "saved": [], "kept": False,
               "proc": None, "cancel": False, "video": None}
        with (mock.patch.dict(webui.JOBS, {"jid": job}, clear=False),
              mock.patch.object(webui.ART, "fetch_article",
                                return_value={"title": "T", "text": "than bai",
                                              "images": [], "videos": []}),
              mock.patch.object(webui, "ai_status",
                                return_value={"ready": False, "why": "chua co khoa"}),
              mock.patch.object(webui, "new_project") as made,
              mock.patch.object(webui, "don_job")):
            webui.run_import_url_job("jid", "https://example.com/bai")
        made.assert_not_called()
        self.assertEqual("error", job["status"])
        self.assertTrue(any("nguyen van bai bao" in x for x in job["log"]),
                        job["log"])


class AutomationFillScenesTest(unittest.TestCase):
    """O do chan render ca project; lap anh lien tiep thi nhin ra ngay."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="autofill_", dir=ROOT))
        for n in ("a.jpg", "b.jpg", "c.jpg", "clip.mp4"):
            (self.d / n).write_bytes(n.encode())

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

    def test_strict_visual_scenes_stay_red(self):
        """O da tim ba vong ma khong anh nao qua cong vision thi KHONG lap tam.

        Lap bang mot tam anh khac cua bai chi doi anh khong lien quan nay lay
        anh khong lien quan khac — nguoi dung chot: tha de o do.
        """
        out = webui.automation_fill_scenes(
            self.d, [{"src": "a.jpg", "dur": 4},
                     {"src": "", "dur": 4, "need": True, "strict_visual": True}],
            {"clip.mp4": True})
        self.assertEqual("", out[1]["src"])
        self.assertTrue(out[1]["need"])
        self.assertNotIn("filled", out[1])


    def test_anh_cua_bai_van_lap_duoc_o_strict_visual(self):
        """`strict_visual` chan lap bang anh NGOAI khong lien quan — no khong
        duoc chan luon anh CUA BAI. Do tren bai BYD Dolphin 2026: ba anh cua
        bai bi co nay chan het, roi video lap tron 15 o."""
        (self.d / "_from_article.json").write_text('["a.jpg", "b.jpg"]', "utf-8")
        out = webui.automation_fill_scenes(
            self.d, [{"src": "", "dur": 5.0, "need": True, "strict_visual": True},
                     {"src": "", "dur": 5.0, "need": True, "strict_visual": True}],
            {"clip.mp4": True})
        self.assertEqual({"a.jpg", "b.jpg"}, {r["src"] for r in out})
        self.assertTrue(all(r.get("filled") for r in out))

    def test_het_anh_cua_bai_thi_o_strict_visual_van_de_do(self):
        (self.d / "_from_article.json").write_text('["a.jpg"]', "utf-8")
        out = webui.automation_fill_scenes(
            self.d, [{"src": "", "dur": 5.0, "need": True, "strict_visual": True},
                     {"src": "", "dur": 5.0, "need": True, "strict_visual": True}],
            {"clip.mp4": True})
        self.assertEqual("a.jpg", out[0]["src"])
        self.assertEqual("", out[1]["src"], "lap bang anh ngoai khong lien quan")
        self.assertTrue(out[1]["need"])

    def test_strict_visual_does_not_block_the_other_reds(self):
        out = webui.automation_fill_scenes(
            self.d, [{"src": "", "dur": 4, "need": True, "strict_visual": True},
                     {"src": "", "dur": 4, "need": True}],
            {"clip.mp4": True})
        self.assertEqual("", out[0]["src"])
        self.assertTrue(out[1]["src"])
        self.assertTrue(out[1]["filled"])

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
        # Buoc 2a (tim clip) ra mang that. Bai kiem nay do vong lap tim ANH,
        # nen chan no lai — va chan bang mock chu khong bang co: buoc do phai
        # chay o duong that, quen chan la test treo o DuckDuckGo.
        self.clips = mock.patch.object(webui, "topic_videos", return_value=[])
        self.clips.start()
        self.addCleanup(self.clips.stop)

    def test_clips_are_looked_for_before_images(self):
        order = []
        with (mock.patch.object(webui, "topic_videos",
                                side_effect=lambda *a, **k: order.append("clip")
                                or ["clip.mp4"]),
              mock.patch.object(webui, "related_article_sources",
                                side_effect=lambda *a, **k: order.append("anh")
                                or {"added": [], "total": 1, "target": 9}),
              mock.patch.object(webui, "auto_sources",
                                return_value={"added": [], "total": 1,
                                              "target": 9})):
            got = webui.automation_expand_sources(
                self.job, "/x", "Xe container lao xuong vuc deo Bao Loc",
                "cau mot dai bon chu.", "", 40.0)
        self.assertEqual("clip", order[0])
        self.assertIn("clip.mp4", got)

    def test_clip_search_failure_does_not_kill_the_job(self):
        with (mock.patch.object(webui, "topic_videos",
                                side_effect=RuntimeError("yt-dlp chet")),
              mock.patch.object(webui, "related_article_sources",
                                return_value={"added": ["a.jpg"], "total": 9,
                                              "target": 9})):
            got = webui.automation_expand_sources(
                self.job, "/x", "t", "cau mot dai bon chu.", "", 40.0)
        self.assertEqual(["a.jpg"], got)
        self.assertTrue(any("yt-dlp chet" in x for x in self.job["log"]))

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


class LayoutMediaTest(unittest.TestCase):
    """Bo ghep phai nhin thay MOI anh trong project, khong chi anh cua bai.

    `layout_media()` la ban GOP: truoc day duong automation dung mot bo rieng,
    con route `/api/article-layout` dung mot khoi dung san khac. Hai bo cho ra
    hai danh sach khac nhau tren cung mot folder roi cung di vao mot ham ghep
    canh — tuc cung mot bai ra hai timeline tuy no di duong nao.
    """

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="automd_", dir=ROOT))
        for index, n in enumerate(("goc.jpg", "tim-them.jpg")):
            (self.d / n).write_bytes(b"x" * (index + 1))
        (self.d / "_src_alt.json").write_text(
            '{"tim-them.jpg": "Anh tim them ve chu de"}', encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_includes_images_that_are_not_in_job_outputs(self):
        """`automation_expand_sources()` chay TRUOC va tai them anh; nhung anh
        do khong nam trong job['outputs']."""
        outputs = [{"name": "goc.jpg", "kind": "image", "alt": "anh goc"}]
        names = [m["name"] for m in webui.layout_media(self.d, outputs=outputs)]
        self.assertIn("tim-them.jpg", names)
        self.assertIn("goc.jpg", names)

    def test_alt_comes_from_the_alt_store(self):
        rows = {m["name"]: m["alt"]
                for m in webui.layout_media(self.d, title="tieu de")}
        self.assertEqual("Anh tim them ve chu de", rows["tim-them.jpg"])

    def test_falls_back_to_title_when_no_alt_is_known(self):
        rows = {m["name"]: m["alt"]
                for m in webui.layout_media(self.d, title="tieu de bai")}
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


class TopicVideoTest(unittest.TestCase):
    """Buoc UU TIEN CLIP: tim video that cua su kien truoc khi tim anh.

    Ba lo hong bai kiem nay bit:
    1. Ket qua video cua bo tim bi bo khong — dung cai da xay ra: `v.js` tra
       ve 12 clip moi cau tim, con `auto_sources()` chi doc `images`.
    2. Tai bua: mot livestream 3 tieng hay mot GIF 3 giay deu khong dung duoc,
       ma tai ve roi moi biet thi mat vai tram MB.
    3. Tim clip hong lam chet ca bai — no chi la buoc CONG THEM.
    """

    def video(self, **kw):
        row = {"kind": "video", "page": "https://youtu.be/a", "title":
               "Hien truong xe container lao xuong vuc deo Bao Loc",
               "dur": "1:20", "_rel": 0.9}
        row.update(kw)
        return row

    def run_topic(self, videos, grab=None, **kw):
        got = []

        def fake_grab(folder, url, **_kw):
            got.append(url)
            if grab:
                return grab(folder, url)
            dest = Path(folder) / f"clip-{len(got)}.mp4"
            dest.write_bytes(b"x")
            return dest

        with tempfile.TemporaryDirectory() as tmp:
            with (mock.patch.object(webui, "find_sources",
                                    return_value={"videos": videos}),
                  mock.patch.object(webui, "grab_search_video", fake_grab)):
                added = webui.topic_videos(tmp, ["xe container lao xuong vuc"],
                                           **kw)
            return added, got

    def test_downloads_the_matching_clip(self):
        added, urls = self.run_topic([self.video()])
        self.assertEqual(1, len(added))
        self.assertEqual(["https://youtu.be/a"], urls)

    def test_stops_at_the_budget(self):
        rows = [self.video(page=f"https://youtu.be/{i}") for i in range(6)]
        added, _ = self.run_topic(rows, want=2)
        self.assertEqual(2, len(added))

    def test_too_short_and_too_long_clips_are_never_downloaded(self):
        rows = [self.video(page="https://youtu.be/s", dur="0:03"),
                self.video(page="https://youtu.be/l", dur="3:20:00")]
        added, urls = self.run_topic(rows)
        self.assertEqual([], added)
        self.assertEqual([], urls)

    def test_unknown_duration_is_still_tried(self):
        """Bao Viet thuong khong tra `dur` — "khong biet" khong phai "loai"."""
        added, _ = self.run_topic([self.video(dur="")])
        self.assertEqual(1, len(added))

    def test_off_topic_clip_is_skipped(self):
        rows = [self.video(title="Ban thang dep nhat vong 12", _rel=0.9)]
        added, urls = self.run_topic(rows)
        self.assertEqual([], urls, "clip lac chu de van bi tai ve")
        self.assertEqual([], added)

    def test_download_error_moves_on_to_the_next_clip(self):
        def boom(folder, url):
            if url.endswith("a"):
                raise RuntimeError("403")
            dest = Path(folder) / "clip.mp4"
            dest.write_bytes(b"x")
            return dest

        rows = [self.video(), self.video(page="https://youtu.be/b")]
        added, urls = self.run_topic(rows, grab=boom)
        self.assertEqual(2, len(urls))
        self.assertEqual(1, len(added))

    def test_search_failure_is_not_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(webui, "find_sources",
                                   side_effect=RuntimeError("DDG anomaly")):
                self.assertEqual([], webui.topic_videos(tmp, ["x"]))

    def test_clip_seconds_reads_both_shapes(self):
        self.assertEqual(200.0, webui.clip_seconds("3:20"))
        self.assertEqual(3723.0, webui.clip_seconds("1:02:03"))
        self.assertEqual(0.0, webui.clip_seconds(""))
        self.assertEqual(0.0, webui.clip_seconds("mot phut"))


class DomainGateTest(unittest.TestCase):
    """Cong loc chu de xe/giao thong o lop bo tim (`media_topic_ok`)."""

    def test_off_beat_image_is_dropped(self):
        item = {"title": "Ban thang cua tuyen Viet Nam",
                "page": "https://x.vn/bong-da/ban-thang"}
        self.assertFalse(webui.media_topic_ok(item, "tai nan xe container"))

    def test_on_beat_image_passes(self):
        item = {"title": "Hien truong xe container lao xuong vuc",
                "page": "https://x.vn/tai-nan"}
        self.assertTrue(webui.media_topic_ok(item, "tai nan xe container"))

    def test_result_without_a_title_is_not_thrown_away(self):
        self.assertTrue(webui.media_topic_ok({"title": "", "page": ""},
                                             "tai nan xe container"))

    def test_query_outside_the_beat_is_untouched(self):
        item = {"title": "Gia vang hom nay", "page": "https://x.vn/vang"}
        self.assertTrue(webui.media_topic_ok(item, "gia vang trong nuoc"))

    def test_on_beat_result_ranks_above_a_bare_word_match(self):
        items = [{"title": "tai nan lao dong trong nha may"},
                 {"title": "tai nan xe container tren cao toc"}]
        webui.rank_media(items, "tai nan xe container", None)
        self.assertEqual("tai nan xe container tren cao toc",
                         items[0]["title"])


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




class BuildArticleTimelineTest(unittest.TestCase):
    """MOT ban code cho ca hai duong: che do tu dong va nut Lay bai.

    Truoc day duong ban dung viet lai cac buoc nay bang JavaScript
    (`expandWebArticleSources` / `sceneSourceFill` / `artMotions`). Hai ban
    cho ra hai timeline khac nhau tren cung mot bai, va do la thu khong bao
    gio tu bao loi — no chi hien ra o ban render.
    """

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="autotl_", dir=ROOT))
        webui.init_project(self.d)
        # Ba "anh" khac byte nhau: unique_visual_paths() loai ban trung byte,
        # nen ba file cung noi dung se rut lai con mot.
        for index, name in enumerate(("a.jpg", "b.jpg", "c.jpg")):
            (self.d / name).write_bytes(b"x" * (index + 1))
        fake_voice_timeline(self.d)
        self.plan = [{"src": "a.jpg", "in": 0.0, "dur": 12.0, "motion": "still"}]

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def build(self, **kw):
        """Chay that ca chuoi, chi cat hai buoc RA MANG."""
        kw.setdefault("expand", False)
        with mock.patch.object(webui, "scene_sources",
                               return_value={"added": [], "pinned": 0,
                                             "missed": 0, "shots": []}):
            return webui.build_article_timeline(
                self.d, self.plan, webui.timeline_load(self.d), **kw)

    def bare(self):
        """Mot project KHONG co anh nao — de con o do that su."""
        d = Path(tempfile.mkdtemp(prefix="autobare_", dir=ROOT))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        webui.init_project(d)
        fake_voice_timeline(d)
        return d

    def test_runs_the_five_steps_in_order(self):
        seen = []
        d = self.bare()
        with (mock.patch.object(webui, "automation_expand_sources",
                                side_effect=lambda *a, **k: seen.append("expand") or []),
              mock.patch.object(webui, "scene_sources",
                                side_effect=lambda *a, **k: seen.append("scene") or
                                {"added": []}),
              mock.patch.object(webui, "automation_fill_scenes",
                                side_effect=lambda f, s, v=None: seen.append("fill") or s),
              mock.patch.object(webui, "automation_motions",
                                side_effect=lambda f, s, seed=None: seen.append("motion") or s)):
            webui.build_article_timeline(d, [{"src": "", "in": 0.0, "dur": 12.0}],
                                         webui.timeline_load(d))
        self.assertEqual("expand", seen[0])
        self.assertEqual("motion", seen[-1])

    def test_khong_ra_ngoai_tim_khi_media_cua_bai_da_du(self):
        """Thu tu nguoi dung chot: dung HET tu lieu cua bai truoc, thieu moi
        ra ngoai. Truoc day buoc tim ngoai chay DAU TIEN — bai nao cung tai ve
        ba clip YouTube va mot nam anh truoc khi biet minh thieu bao nhieu."""
        with mock.patch.object(webui, "weak_scenes", return_value=0), \
                mock.patch.object(webui, "automation_expand_sources") as expand:
            self.build(expand=True)
        expand.assert_not_called()

    def test_anh_chi_khop_mot_tu_chung_KHONG_tinh_la_du(self):
        """Bo ghep xoa `need` cho ca canh lap-cho-day, nen dem `need` ra ket
        luan "du" ngay ca khi 8 anh trai 18 canh. Do tren bai "7 mau PHEV":
        sau canh cung diem 2,099 — dung san, tuc chi trung MOT tu chung ma
        moi anh trong bai deu co."""
        scenes = [{"src": "a.jpg", "dur": 4.0} for _ in range(6)]
        stat = {"scene_matches": [
            {"index": i, "quality": "MATCH", "match_score": 2.099}
            for i in range(6)]}
        self.assertEqual(6, webui.weak_scenes(scenes, stat))

    def test_khop_that_thi_khong_tinh_la_thieu(self):
        scenes = [{"src": "a.jpg", "dur": 4.0} for _ in range(3)]
        stat = {"scene_matches": [
            {"index": 0, "quality": "MATCH", "match_score": 7.8},
            {"index": 1, "quality": "PINNED", "match_score": 1.0},
            {"index": 2, "quality": "FALLBACK", "match_score": 0.0}]}
        self.assertEqual(1, webui.weak_scenes(scenes, stat))

    def test_o_do_van_tinh_la_thieu_du_khong_co_scene_matches(self):
        scenes = [{"src": "", "dur": 4.0, "need": True},
                  {"src": "a.jpg", "dur": 4.0}]
        self.assertEqual(1, webui.weak_scenes(scenes, {}))

    def test_van_ra_ngoai_tim_khi_bai_khong_du_anh(self):
        d = self.bare()
        with (mock.patch.object(webui, "automation_expand_sources",
                                return_value=[]) as expand,
              mock.patch.object(webui, "scene_sources",
                                return_value={"added": []})):
            webui.build_article_timeline(d, [{"src": "", "in": 0.0, "dur": 12.0}],
                                         webui.timeline_load(d))
        expand.assert_called_once()


    def test_on_step_bao_ra_tung_moc_chu_khong_doi_toi_luc_xong(self):
        """Nguoi mo project giua chung phai thay moc cat canh hien ra TRUOC,
        roi tung o dan co hinh — khong phai mot man hinh trong toi luc xong."""
        seen = []
        d = self.bare()
        with mock.patch.object(webui, "automation_expand_sources", return_value=[]), \
                mock.patch.object(webui, "scene_sources",
                                  return_value={"added": []}):
            webui.build_article_timeline(
                d, [{"src": "", "in": 0.0, "dur": 12.0}],
                webui.timeline_load(d),
                on_step=lambda rows, stage, scene=None, asset=None:
                    seen.append((stage, len(rows or []))))
        stages = [x[0] for x in seen]
        self.assertIn("Đã cắt cảnh theo lời đọc", stages)
        self.assertEqual("Đã dựng xong timeline", stages[-1])
        self.assertGreater(len(seen), 2, "chi bao mot lan la khong realtime")
        self.assertTrue(all(n > 0 for _, n in seen), "bao ra timeline rong")

    def test_on_step_hong_khong_lam_hong_bai(self):
        """Ban giao tien do la thu phu — no khong duoc chan dung mot bai dang
        dung."""
        d = self.bare()
        with mock.patch.object(webui, "automation_expand_sources", return_value=[]), \
                mock.patch.object(webui, "scene_sources",
                                  return_value={"added": []}):
            scenes, info = webui.build_article_timeline(
                d, [{"src": "", "in": 0.0, "dur": 12.0}],
                webui.timeline_load(d),
                on_step=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")))
        self.assertTrue(scenes)

    def test_scene_sources_danh_dau_canh_roi_toi_file(self):
        """Thu tu quan trong: danh dau O truoc (may bat dau lam), roi moi toi
        FILE (da tim duoc, dang ghim vao o do)."""
        marks = []

        def fake(folder, q, **kw):
            return {"added": ["anh-1.jpg"], "total": 1, "target": 1}

        with tempfile.TemporaryDirectory() as tmp:
            old = webui.auto_sources
            webui.auto_sources = fake
            try:
                webui.scene_sources(
                    tmp, [{"index": 3, "at": 0.0, "dur": 4.0,
                           "voice": "Container lao xuong vuc o deo Bao Loc"}],
                    "Tai nan deo Bao Loc", use_ai=False,
                    on_mark=lambda **kw: marks.append(kw))
            finally:
                webui.auto_sources = old
        self.assertEqual({"scene": [3], "asset": []}, marks[0])
        self.assertEqual({"scene": [3], "asset": ["anh-1.jpg"]}, marks[1])
        self.assertEqual({"scene": [], "asset": []}, marks[-1],
                         "xong roi ma van con dau -> animation khong tat")


    def test_bai_co_video_rieng_thi_KHONG_ra_ngoai_tim(self):
        """Luat nguoi dung chot: dung HET source trong bai truoc.

        Do tren bai BYD Dolphin 2026: 3 anh + video 51s phu 13/14 canh, thieu
        dung MOT o — va o do keo ca bai di tai ba clip YouTube."""
        d = self.bare()
        (d / "bai-01.mp4").write_bytes(b"video gia")
        (d / "_from_article.json").write_text('["bai-01.mp4"]', "utf-8")
        with mock.patch.object(webui, "video_blocks", return_value=(
                [{"src": "bai-01.mp4", "dur": 12.0, "in": 0,
                  "from_video": True, "role": "mid"}], 0.0, {})), \
                mock.patch.object(webui, "probe_duration", return_value=51.0), \
                mock.patch.object(webui, "weak_scenes", return_value=3), \
                mock.patch.object(webui, "automation_expand_sources") as expand, \
                mock.patch.object(webui, "scene_sources",
                                  return_value={"added": []}):
            webui.build_article_timeline(
                d, [{"src": "", "in": 0.0, "dur": 12.0}],
                webui.timeline_load(d))
        expand.assert_not_called()

    def test_bai_co_video_rieng_thi_khong_dat_hang_tung_canh(self):
        """Buoc 4 cung la mot duong RA MANG — gac moi buoc 2b thi no van tai
        anh ngoai ve. Do la thu da xay ra: log noi "media cua bai du cho ca
        timeline" ngay tren hai dong "canh 0 <- image-29.png"."""
        d = self.bare()
        (d / "bai-01.mp4").write_bytes(b"video gia")
        (d / "_from_article.json").write_text('["bai-01.mp4"]', "utf-8")
        with mock.patch.object(webui, "video_blocks", return_value=(
                [{"src": "bai-01.mp4", "dur": 12.0, "in": 0,
                  "from_video": True, "role": "mid"}], 0.0, {})), \
                mock.patch.object(webui, "probe_duration", return_value=51.0), \
                mock.patch.object(webui, "weak_scenes", return_value=3), \
                mock.patch.object(webui, "automation_expand_sources"), \
                mock.patch.object(webui, "scene_sources") as scene:
            webui.build_article_timeline(
                d, [{"src": "", "in": 0.0, "dur": 12.0}],
                webui.timeline_load(d))
        scene.assert_not_called()

    def test_bai_khong_co_video_thi_van_ra_ngoai_tim(self):
        """Thieu that thi van phai tim — luat tren khong duoc bien thanh
        "khong bao gio tim ngoai"."""
        d = self.bare()
        with mock.patch.object(webui, "automation_expand_sources",
                               return_value=[]) as expand, \
                mock.patch.object(webui, "scene_sources",
                                  return_value={"added": []}):
            webui.build_article_timeline(
                d, [{"src": "", "in": 0.0, "dur": 12.0}],
                webui.timeline_load(d))
        expand.assert_called_once()

    def test_video_qua_ngan_khong_tinh_la_phu_duoc(self):
        d = self.bare()
        (d / "bai-01.mp4").write_bytes(b"video gia")
        (d / "_from_article.json").write_text('["bai-01.mp4"]', "utf-8")
        with mock.patch.object(webui, "probe_duration", return_value=1.5):
            scenes = [{"src": "", "dur": 5.0, "need": True} for _ in range(4)]
            self.assertEqual(0, webui.article_video_slots(d, scenes))


    def test_don_clip_tai_ve_khong_dung(self):
        """Ba clip 120 giay nam lai trong kho la hon tram MB moi bai, va bang
        Source day nhung o khong dung duoc."""
        d = self.bare()
        for n in ("bai.mp4", "ngoai-dung.mp4", "ngoai-thua.mp4"):
            (d / n).write_bytes(b"video gia")
        (d / "_from_article.json").write_text('["bai.mp4"]', "utf-8")
        n = webui.sweep_unused_clips(d, [{"src": "ngoai-dung.mp4"}])
        self.assertEqual(1, n)
        self.assertFalse((d / "ngoai-thua.mp4").exists())
        self.assertTrue((d / "_unused_source" / "ngoai-thua.mp4").exists())
        self.assertTrue((d / "bai.mp4").exists(), "dung vao media cua bai")
        self.assertTrue((d / "ngoai-dung.mp4").exists())

    def test_khong_dung_vao_ban_render(self):
        d = self.bare()
        (d / "bai_tiktok_cut_0906.mp4").write_bytes(b"ban render")
        self.assertEqual(0, webui.sweep_unused_clips(d, []))
        self.assertTrue((d / "bai_tiktok_cut_0906.mp4").exists())

    def test_cuts_scenes_by_the_voice_not_by_file_count(self):
        scenes, info = self.build()
        self.assertGreater(len(scenes), len(self.plan))
        self.assertAlmostEqual(12.0, sum(s["dur"] for s in scenes), places=2)
        self.assertIn("scene_claims", info)

    def test_no_red_cell_survives_when_images_exist(self):
        scenes, info = self.build()
        self.assertEqual(0, info["need"])
        self.assertTrue(all(s.get("src") and not s.get("need") for s in scenes))

    def test_filled_counts_only_what_was_really_filled(self):
        """Khong lap duoc o nao thi `filled` phai la 0, khong phai so o do."""
        empty = Path(tempfile.mkdtemp(prefix="autotl0_", dir=ROOT))
        try:
            webui.init_project(empty)
            fake_voice_timeline(empty)
            with mock.patch.object(webui, "scene_sources",
                                   return_value={"added": []}):
                scenes, info = webui.build_article_timeline(
                    empty, [{"src": "", "in": 0.0, "dur": 12.0}],
                    webui.timeline_load(empty), expand=False)
            self.assertEqual(0, info["filled"])
            self.assertEqual(info["reds"], info["need"])
        finally:
            shutil.rmtree(empty, ignore_errors=True)

    def test_expand_flag_really_gates_the_network_step(self):
        with mock.patch.object(webui, "automation_expand_sources") as expand:
            self.build(expand=False)
        expand.assert_not_called()

    def test_search_failure_still_returns_a_timeline(self):
        d = self.bare()
        with (mock.patch.object(webui, "automation_expand_sources",
                                side_effect=RuntimeError("mang hong")),
              mock.patch.object(webui, "scene_sources",
                                side_effect=RuntimeError("mang hong"))):
            with self.assertRaises(RuntimeError):
                webui.build_article_timeline(
                    d, [{"src": "", "in": 0.0, "dur": 12.0}],
                    webui.timeline_load(d))
        # scene_sources hong thi da duoc bat ben trong; chi buoc 2 la nem ra.
        with mock.patch.object(webui, "scene_sources",
                               side_effect=RuntimeError("mang hong")):
            scenes, info = webui.build_article_timeline(
                self.d, self.plan, webui.timeline_load(self.d), expand=False)
        self.assertTrue(scenes)

    def test_unreadable_image_does_not_kill_the_pipeline(self):
        """File anh hong chi lam canh do dung im, khong lam do ca timeline.

        Ham dat chuyen dong gio nam tren CA duong ban dung: mot file rac trong
        folder tung lam `zoom_room()` chia cho 0 va bien ca lan nhap bai thanh
        loi 500.
        """
        (self.d / "hong.jpg").write_bytes(b"khong phai anh")
        scenes, _ = self.build()
        self.assertTrue(scenes)
        self.assertTrue(all(s.get("motion") for s in scenes))


class ArticleTimelineRouteTest(unittest.TestCase):
    """Route cua ban dung phai ra ĐUNG ket qua cua che do tu dong."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="autotlr_", dir=ROOT))
        webui.init_project(self.d)
        for index, name in enumerate(("a.jpg", "b.jpg", "c.jpg")):
            (self.d / name).write_bytes(b"y" * (index + 1))
        fake_voice_timeline(self.d)
        self.server = webui.ThreadingHTTPServer(("127.0.0.1", 0), webui.Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        shutil.rmtree(self.d, ignore_errors=True)

    def post(self, path, payload):
        req = urllib.request.Request(
            self.base + path, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())

    def test_deck_route_matches_the_automation_call(self):
        plan = [{"src": "a.jpg", "in": 0.0, "dur": 12.0, "motion": "still"}]
        stub = {"added": [], "pinned": 0, "missed": 0, "shots": []}
        with (mock.patch.object(webui, "automation_expand_sources",
                                return_value=[]),
              mock.patch.object(webui, "scene_sources", return_value=stub)):
            direct, _ = webui.build_article_timeline(
                self.d, plan, webui.timeline_load(self.d))
            r = self.post("/api/article-timeline",
                          {"folder": str(self.d), "plan": plan, "media": [],
                           "text": [], "voice_total": 12.0})
        self.assertEqual([(s["src"], round(s["dur"], 3)) for s in direct],
                         [(s["src"], round(s["dur"], 3)) for s in r["scenes"]])

    def test_plain_layout_route_never_goes_to_the_network(self):
        """`/api/article-layout` van la buoc 3 don le — khong duoc tim source."""
        with (mock.patch.object(webui, "automation_expand_sources") as expand,
              mock.patch.object(webui, "scene_sources") as scene):
            r = self.post("/api/article-layout",
                          {"folder": str(self.d),
                           "plan": [{"src": "a.jpg", "dur": 12.0}],
                           "media": [], "text": []})
        expand.assert_not_called()
        scene.assert_not_called()
        self.assertTrue(r["scenes"])


class AutomationLeaseTest(unittest.TestCase):
    """Job tu dong phai GIU lease — do la thu ve ra giao dien "dang lam".

    The project ngoai Home lay `automation` tu `automation_lock_public()` de
    bat hieu ung + dong "Hệ thống đang tạo tự động tin này · <buoc> · <%>",
    con ban dung lay dung lease do de dat moc tooltip vao khu vuc dang chay.
    Truoc day chi job video doi thu giu lease, nen bat cong tac tu dong hay
    gui link cho Telegram deu khong hien gi ca.
    """

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="autolease_", dir=ROOT))
        webui.init_project(self.d)
        self.job = {"status": "queued", "progress": 0, "log": [], "outputs": [],
                    "folders": [], "made": False, "saved": [], "kept": False,
                    "proc": None, "cancel": False, "video": None}

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def run_job(self, render=False, article=None, boom=None):
        article = article or {"title": "Tin thu", "text": "than bai " * 30,
                              "url": "https://example.com/bai", "site": "Bao",
                              "images": [], "videos": []}
        seen = []

        def fake_article_job(job_id, folder, url, images, want, videos):
            seen.append(dict(webui.automation_lock_public(folder)))
            (Path(folder) / "a.jpg").write_bytes(b"x")
            webui.JOBS[job_id]["status"] = "done"
            webui.JOBS[job_id]["progress"] = 60
            webui.JOBS[job_id]["outputs"] = [
                {"name": "voice.wav", "kind": "voice", "dur": 12.0}]

        def fake_build(*a, **k):
            seen.append(dict(webui.automation_lock_public(self.d)))
            if boom:
                raise RuntimeError(boom)
            return [{"src": "a.jpg", "dur": 4.0, "in": 0.0}], {}

        def fake_render(job, folder):
            seen.append(dict(webui.automation_lock_public(folder)))
            out = Path(folder) / "x_tiktok.mp4"
            out.write_bytes(b"x")
            return out

        # `auto_plan()` va `timeline_load()` doc voice.wav THAT bang ffprobe;
        # bai kiem nay chi quan tam toi lease nen cat hai cho do ra.
        with (mock.patch.dict(webui.JOBS, {"jid": self.job}, clear=False),
              mock.patch.object(webui.ART, "fetch_article", return_value=article),
              mock.patch.object(webui, "ai_status", return_value={"ready": True}),
              mock.patch.object(webui, "auto_plan",
                                return_value=[{"src": "a.jpg", "dur": 4.0, "in": 0.0}]),
              mock.patch.object(webui, "timeline_load", return_value={"dur": 12.0}),
              mock.patch.object(webui, "automation_render", fake_render),
              mock.patch.object(webui, "automation_rewrite",
                                side_effect=lambda kind, text, a, b: (text, "")),
              mock.patch.object(webui, "new_project", return_value=self.d),
              mock.patch.object(webui, "run_article_job", fake_article_job),
              mock.patch.object(webui, "build_article_timeline", fake_build),
              mock.patch.object(webui, "automation_music", return_value=[]),
              mock.patch.object(webui, "make_hook"),
              mock.patch.object(webui, "make_nguon"),
              mock.patch.object(webui, "don_job")):
            webui.run_import_url_job("jid", "https://example.com/bai", render)
        return seen

    def test_lease_is_held_while_the_job_runs(self):
        seen = self.run_job()
        self.assertEqual("done", self.job["status"], self.job["log"])
        self.assertTrue(seen and all(x["locked"] for x in seen),
                        f"lease phai song suot job: {seen}")

    def test_stage_names_follow_the_step(self):
        seen = self.run_job(render=True)
        self.assertEqual("done", self.job["status"], self.job["log"])
        self.assertEqual(["source", "timeline", "render"],
                         [x["area"] for x in seen])
        self.assertEqual("Đang tải ảnh và video nguồn", seen[0]["stage"])
        self.assertIn("dựng timeline", seen[1]["stage"])
        self.assertEqual("Đang render video", seen[2]["stage"])

    def test_lease_is_released_when_the_job_finishes(self):
        self.run_job()
        self.assertFalse(webui.automation_lock_public(self.d)["locked"])

    def test_lease_is_released_even_when_the_job_fails(self):
        """Bo quen mot lan la folder do treo khoa, nguoi dung khong sua duoc."""
        self.run_job(boom="tim source hong")
        self.assertEqual("error", self.job["status"])
        self.assertFalse(webui.automation_lock_public(self.d)["locked"])


class JobStepReportTest(unittest.TestCase):
    """Job phai noi ra BUOC cua no, va client phai nghe theo buoc do.

    `media_done` chi co nghia "da tai xong media" va no bat len roi khong bao
    gio tat. Client lay mot minh no de doan job dang lam gi thi tu luc doc
    giong xong tro di doan gi cung sai: mo timeline cua mot job tu dong luc no
    dang RENDER van thay layer Voice chay "Đang tạo giọng đọc… 94%".
    """

    def test_job_api_reports_stage_and_area(self):
        src = (ROOT / "files" / "web" / "webui.py").read_text("utf-8")
        head = src[src.index('if u.path == "/api/job":'):]
        block = head[:head.index('if u.path == "/api/jobs"')]
        self.assertIn('"stage": job.get("stage")', block)
        self.assertIn('"area": job.get("area")', block)

    def test_reattach_api_reports_stage_and_area(self):
        src = (ROOT / "files" / "web" / "webui.py").read_text("utf-8")
        head = src[src.index('if u.path == "/api/jobs":'):]
        block = head[:head.index('if u.path == "/api/automation-jobs"')]
        self.assertIn('"stage": job.get("stage")', block)
        self.assertIn('"area": job.get("area")', block)

    def test_client_uses_area_not_media_done(self):
        app_js = (ROOT / "files" / "web" / "static" / "app.js").read_text("utf-8")
        self.assertIn("j.area ? j.area === 'voice' : j.media_done", app_js)
        self.assertIn("j.stage ? j.stage", app_js)

    def test_competitor_job_records_its_step_on_the_job(self):
        """Job doi thu cung phai ghi buoc vao job, khong chi vao lease."""
        src = (ROOT / "files" / "web" / "webui.py").read_text("utf-8")
        head = src[src.index("def run_competitor_timeline_job"):]
        block = head[:head.index("FB_CACHE_KEEP")]
        self.assertIn('job["stage"] = stage', block)
        self.assertIn('job["area"] = area', block)


class PendingCardTest(unittest.TestCase):
    """Job da chay nhung CHUA co folder van phai hien tren Home.

    Folder chi ra doi o `new_project()`, tuc sau khi doc bai va sau CA HAI
    luot AI viet lai — cham nhat la vai chuc giay. Truoc day trong khoang do
    Home khong ve gi ca, nen bam "Tạo video" xong nguoi dung nhin mot luoi
    rong va tuong link bi nuot.
    """

    def test_running_job_without_folder_is_reported(self):
        job = {"status": "running", "kind": "article", "folders": [],
               "stage": "Đang đọc bài", "area": "source", "progress": 3,
               "link_kind": "article"}
        with mock.patch.dict(webui.JOBS, {"j1": job}, clear=True):
            rows = webui.pending_automation_jobs()
        self.assertEqual(1, len(rows))
        self.assertEqual("Đang đọc bài", rows[0]["stage"])
        self.assertEqual("article", rows[0]["link_kind"])

    def test_job_with_a_folder_is_not_reported_twice(self):
        """Da co folder thi no nam trong `items` roi — ve them la nhan doi."""
        job = {"status": "running", "kind": "article",
               "folders": ["/Users/m/Desktop/x"], "progress": 40}
        with mock.patch.dict(webui.JOBS, {"j1": job}, clear=True):
            self.assertEqual([], webui.pending_automation_jobs())

    def test_finished_job_disappears(self):
        for status in ("done", "error", "cancelled"):
            job = {"status": status, "kind": "article", "folders": []}
            with mock.patch.dict(webui.JOBS, {"j1": job}, clear=True):
                self.assertEqual([], webui.pending_automation_jobs(), status)

    def test_render_job_is_not_a_pending_project(self):
        job = {"status": "running", "kind": "render", "folders": []}
        with mock.patch.dict(webui.JOBS, {"j1": job}, clear=True):
            self.assertEqual([], webui.pending_automation_jobs())

    def test_home_draws_the_pending_card(self):
        app_js = (ROOT / "files" / "web" / "static" / "app.js").read_text("utf-8")
        self.assertIn("function paintPendingCards", app_js)
        self.assertIn("paintPendingCards(d.pending)", app_js)
        self.assertIn('homeitem[data-job]', app_js)


class ScriptLengthBudgetTest(unittest.TestCase):
    """Duong tu dong phai co TRAN do dai loi doc, khong chi ti le bai goc.

    `ai_rewrite()` dat muc tieu 80% bai goc (50% khi bai dai) va khong co tran
    tuyet doi. Tren ban dung thi khong sao — nguoi dung nhin thay chu va tu
    cat. Duong tu dong thi ban viet lai di thang vao TTS: mot bai 5.000 ky tu
    ra loi doc 2.517 ky tu, doc 129 giay, gap doi cac clip da giao truoc do
    (trung binh 68 giay).
    """

    def prompt_for(self, text, max_chars=0):
        seen = {}

        def fake_call(sys_prompt, user_msg, *a, **k):
            seen["msg"] = user_msg
            return "Ban viet lai ngan."

        with (mock.patch.object(webui, "_rewrite_call", fake_call),
              mock.patch.object(webui, "ai_status", return_value={"ready": True})):
            webui.ai_rewrite(text, "Tieu de", "Bao", "script", max_chars=max_chars)
        return seen["msg"]

    def test_budget_caps_the_target_on_a_long_article(self):
        msg = self.prompt_for("Cau van day du. " * 400, max_chars=1462)
        self.assertIn("KHONG QUA 1462 ky tu", msg)
        self.assertIn("khoang 1462 ky tu", msg)

    def test_short_article_is_not_padded_up_to_the_budget(self):
        """Tran la tran, khong phai muc tieu: bai ngan van ra ban ngan."""
        short = "Mot cau ngan. " * 10          # ~140 ky tu
        msg = self.prompt_for(short, max_chars=1462)
        self.assertNotIn("khoang 1462 ky tu", msg)

    def test_deck_path_has_no_ceiling(self):
        msg = self.prompt_for("Cau van day du. " * 400)
        self.assertNotIn("KHONG QUA 1462", msg)

    def test_automation_passes_the_budget_for_the_script_only(self):
        calls = []

        def fake_rewrite(text, a, b, kind, max_chars=0):
            calls.append((kind, max_chars))
            return "x"

        with mock.patch.object(webui, "ai_rewrite", fake_rewrite):
            webui.automation_rewrite("script", "than bai", "t", "s")
            webui.automation_rewrite("hook", "tieu de", "t", "s")
        self.assertEqual([("script", webui.AUTO_SCRIPT_MAX), ("hook", 0)], calls)

    def test_budget_matches_the_declared_seconds(self):
        self.assertEqual(webui.AUTO_SCRIPT_MAX,
                         int(webui.AUTO_VOICE_SECONDS * webui.VOICE_CHARS_PER_SEC))
        self.assertLess(webui.AUTO_SCRIPT_MAX, 2517,
                        "tran phai ngan hon ban 129 giay da do duoc")


class VideoStepTest(unittest.TestCase):
    """Buoc 7: video cua bai vao timeline, va cong thuc A/B/C/D doc duoc.

    Truoc do video tai ve khong bao gio len hinh: bo ghep chon video cho mot o
    DA CHOT do dai, ma do dai o do loi doc quyet dinh — GIF-mp4 2-3 giay khong
    vua o nao, clip 45 giay thi thua vi video gan nhu khong co `alt`.
    """

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="vstep_", dir=ROOT))
        webui.init_project(self.d)
        for index, name in enumerate(("a.jpg", "b.jpg", "c.jpg")):
            (self.d / name).write_bytes(b"x" * (index + 1))
        (self.d / "clip.mp4").write_bytes(b"video")
        self.scenes = [{"src": "a.jpg", "dur": 5.0, "in": 0.0} for _ in range(6)]
        self.stat = {"scene_claims": [{"voice": "cau %d" % i} for i in range(6)]}
        self.media = [{"name": "a.jpg", "kind": "image", "dur": 0},
                      {"name": "clip.mp4", "kind": "video", "dur": 30.0}]

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def run_step(self, ai_reply, **facts):
        base = {"bounds": None, "segments": None, "speech": False}
        base.update(facts)
        with (mock.patch.object(webui, "video_facts", return_value=base),
              mock.patch.object(webui, "shot_ai",
                                return_value=(lambda s, u: ai_reply) if ai_reply
                                else None)):
            return webui.video_blocks(self.d, list(self.scenes), self.stat,
                                      self.media, 40.0, "Tieu de", "Loi doc",
                                      lambda *_: None)

    def test_hook_dat_truoc_va_voice_lui_lai(self):
        rows, voice_at, info = self.run_step(
            '[{"name":"clip.mp4","role":"A","start":2,"end":10}]')
        self.assertEqual(8.0, voice_at)
        self.assertEqual("clip.mp4", rows[0]["src"])
        self.assertEqual(0.0, rows[0]["nat_db"])
        self.assertEqual("A", rows[0]["role"])

    def test_duoi_dat_sau_va_giu_tieng(self):
        rows, voice_at, info = self.run_step(
            '[{"name":"clip.mp4","role":"C","start":0,"end":25}]')
        self.assertEqual(0.0, voice_at)
        self.assertEqual("clip.mp4", rows[-1]["src"])
        self.assertEqual(0.0, rows[-1]["nat_db"])

    def test_tai_lieu_giua_bai_tat_tieng_va_khong_lech_so_canh(self):
        rows, _, info = self.run_step('[{"name":"clip.mp4","role":"B"}]')
        self.assertEqual(len(self.scenes), len(rows))
        muted = [r for r in rows if r.get("nat_db") == -60.0]
        self.assertTrue(muted)
        self.assertTrue(all(r["src"] == "clip.mp4" for r in muted))

    def test_cong_thuc_co_du_bon_vai_tro(self):
        rows, _, info = self.run_step(
            '[{"name":"clip.mp4","role":"A","start":0,"end":8}]')
        self.assertIn("formula", info)
        self.assertTrue(info["formula"].startswith("A D"), info["formula"])
        self.assertEqual(len(rows), len(info["formula"].split()))

    def test_khong_video_thi_toan_D_va_khong_lui_voice(self):
        self.media = [x for x in self.media if x["kind"] == "image"]
        rows, voice_at, info = self.run_step(None)
        self.assertEqual(0.0, voice_at)
        self.assertEqual({"D"}, set(info["formula"].split()))

    def test_khong_canh_nao_doi_nhieu_hon_vat_lieu(self):
        """Bat bien chong `-stream_loop`: video khong bao gio bi keo qua file."""
        for reply in ('[{"name":"clip.mp4","role":"A","start":25,"end":40}]',
                      '[{"name":"clip.mp4","role":"C","start":20,"end":90}]',
                      '[{"name":"clip.mp4","role":"B"}]'):
            rows, _, _ = self.run_step(reply)
            for row in rows:
                if row.get("src") == "clip.mp4":
                    self.assertLessEqual(row["in"] + row["dur"], 30.0 + 0.05,
                                         reply)


if __name__ == "__main__":
    unittest.main(verbosity=2)
