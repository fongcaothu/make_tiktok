"""Tim source theo TUNG CANH — shot-list, cong loc, ghim anh vao dung canh.

Ba lop lo hong ma bai kiem nay bit:

1. **Truy van van la cau loi doc.** Ca buoc nay sinh ra chi de doi "Theo ghi
   nhan cua phong vien..." thanh mot cau tim duoc anh. Neu `fallback_shot()`
   giu lai dong tu tuong thuat va bo mat ten rieng thi khong co gi bao — anh
   van ve, chi la sai.

2. **AI tra ve rac lam dung ca pipeline.** Model boc JSON trong ```json, tra
   thieu mot canh, hoac tra hang khong parse duoc. Moi truong hop deu phai ra
   mot shot hop le cho MOI canh.

3. **Anh dat hang cho canh 7 roi vao canh 3.** Ghim (`_src_pin.json`) la thu
   duy nhat noi duoc "tam nay tai ve cho canh nao"; bo ghep phai nghe theo no.

Chay: python3 files/tests/test_scene_sourcer.py — khong can mang, khong khoa API.
"""
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _r))
import scene_sourcer as SS      # noqa: E402
import webui                    # noqa: E402

if getattr(webui, "ENGINE", None) is None:
    webui.ENGINE = webui.load_engine(
        Path(webui.__file__).resolve().parents[1] / "engine" / "make_tiktok.py")

CLAIM = ("Chiec xe container mat lai lao xuong vuc sau gan 30 met "
         "tren deo Bao Loc, theo ghi nhan cua phong vien.")


class KeywordShotTest(unittest.TestCase):
    """Duong khong co AI van phai ra mot cau tim NHIN THAY duoc."""

    def test_keeps_proper_names_and_numbers(self):
        keys = [SS.norm(x) for x in SS.keywords(CLAIM, 5)]
        self.assertIn("bao loc", keys)          # ten rieng di truoc
        self.assertIn("container", keys)
        self.assertNotIn("chiec", keys)         # tu chi loai, khong ve ra hinh

    def test_drops_reporting_verbs(self):
        keys = " ".join(SS.norm(x) for x in SS.keywords(CLAIM, 5))
        for junk in ("theo", "ghi", "nhan", "phong vien"):
            self.assertNotIn(f" {junk} ", f" {keys} ")

    def test_keywords_keep_sentence_order(self):
        """"container lao xuong vuc" la mot cum; dao thu tu la mat nghia."""
        order = [SS.norm(k) for k in SS.keywords("Container lao xuong vuc", 4)]
        # "xuong" la tu chi huong, nam trong STOP — con lai phai giu thu tu.
        self.assertEqual(["container", "lao", "vuc"], order)

    def test_fallback_shot_is_always_usable(self):
        shot = SS.fallback_shot(3, CLAIM, "Tai nan tren deo Bao Loc", at=12.5)
        self.assertEqual(3, shot["index"])
        self.assertEqual(12.5, shot["at"])
        self.assertTrue(shot["query"])
        self.assertLessEqual(len(shot["query"].split()), SS.MAX_QUERY_WORDS)
        self.assertTrue(shot["must"])
        self.assertEqual("keyword", shot["by"])

    def test_empty_claim_still_returns_a_query(self):
        shot = SS.fallback_shot(0, "", "Tin nong")
        self.assertTrue(shot["query"])


class ParseShotsTest(unittest.TestCase):
    """Cau tra loi cua AI den duoi moi hinh dang — khong duoc nem loi lan nao."""

    CLAIMS = [{"index": 0, "claim": CLAIM, "at": 0.0, "dur": 4.0},
              {"index": 1, "claim": "Luc luong cuu ho dung xe cau keo len.",
               "at": 4.0, "dur": 3.5}]

    def test_reads_json_wrapped_in_markdown(self):
        raw = ('Day la ket qua:\n```json\n[{"i": 0, "subject": "hien truong",'
               ' "query": "hien truong container lao xuong vuc deo Bao Loc",'
               ' "query_en": "truck crash ravine", "must": ["container"],'
               ' "forbid": ["hoat hinh"]}]\n```')
        shots = SS.parse_shots(raw, self.CLAIMS)
        self.assertEqual(2, len(shots))
        self.assertEqual("ai", shots[0]["by"])
        self.assertEqual(["container"], shots[0]["must"])
        self.assertEqual("truck crash ravine", shots[0]["query_en"])

    def test_missing_scene_falls_back_not_drops(self):
        raw = '[{"i": 0, "query": "hien truong tai nan deo Bao Loc"}]'
        shots = SS.parse_shots(raw, self.CLAIMS)
        self.assertEqual([0, 1], [s["index"] for s in shots])
        self.assertEqual("keyword", shots[1]["by"])

    def test_garbage_answer_gives_keyword_shots(self):
        for raw in ("", "xin loi toi khong the", "[", "{}", "[1, 2, 3]"):
            shots = SS.parse_shots(raw, self.CLAIMS)
            self.assertEqual(2, len(shots), raw)
            self.assertTrue(all(s["query"] for s in shots), raw)

    def test_plan_shots_without_ai_never_calls_out(self):
        shots = SS.plan_shots("Tai nan deo Bao Loc", self.CLAIMS, ai=None)
        self.assertTrue(all(s["by"] == "keyword" for s in shots))

    def test_plan_shots_survives_ai_error(self):
        def boom(*_):
            raise RuntimeError("hermes timeout")
        shots = SS.plan_shots("x", self.CLAIMS, ai=boom)
        self.assertEqual(2, len(shots))


class AcceptTest(unittest.TestCase):
    """Cong loc chu de cua RIENG mot canh."""

    SHOT = {"must": ["container", "deo bao loc"], "forbid": ["xe may"]}

    def test_must_needs_two_hits_when_two_given(self):
        self.assertTrue(SS.accept("Container lao xuong vuc o deo Bao Loc",
                                  self.SHOT)[0])
        self.assertFalse(SS.accept("Container hang tai cang Cat Lai",
                                   self.SHOT)[0])

    def test_one_must_term_is_enough_when_only_one_given(self):
        self.assertTrue(SS.accept("Xe container gap nan",
                                  {"must": ["container"]})[0])

    def test_forbid_wins_over_must(self):
        ok, why = SS.accept("Container va xe may o deo Bao Loc", self.SHOT)
        self.assertFalse(ok)
        self.assertTrue(why.startswith("forbid:"))

    def test_always_forbidden_kinds(self):
        for bad in ("Anh hoat hinh xe tai", "truck clipart vector",
                    "logo bao dien tu"):
            self.assertFalse(SS.accept(bad, {"must": []})[0], bad)

    def test_no_must_means_only_forbid_applies(self):
        self.assertTrue(SS.accept("mot tieu de bat ky", {})[0])

    def test_diacritics_do_not_matter(self):
        self.assertTrue(SS.accept("Đèo Bảo Lộc: container lao xuống vực",
                                  self.SHOT)[0])


class DomainTest(unittest.TestCase):
    """Von tu xe/o to/giao thong: neo cau tim, chan ket qua lac chu de."""

    TITLE = "Container mat lai lao xuong vuc tren deo Bao Loc"

    def test_multi_word_terms_survive_the_stopword_list(self):
        """"tai nan" khong duoc bien thanh "nan": "tai" nam trong STOP."""
        keys = [SS.norm(x) for x in
                SS.domain_phrases("Vu tai nan xay ra tren cao toc Long Thanh")]
        self.assertIn("tai nan", keys)
        self.assertIn("cao toc", keys)

    def test_query_gets_a_visual_anchor_when_the_claim_has_no_picture(self):
        shot = SS.fallback_shot(0, "Muc phat tang len 18 trieu dong", "Tin xe")
        self.assertTrue(SS.has_domain(shot["query"]),
                        f"cau tim khong co gi nhin thay duoc: {shot['query']}")

    def test_every_scene_carries_the_article_anchor(self):
        shot = SS.fallback_shot(4, "Luc luong chuc nang van phong toa",
                                self.TITLE)
        self.assertIn("bao loc", SS.norm(shot["query"]))

    def test_off_topic_result_is_rejected(self):
        shot = {"domain": True, "must": []}
        self.assertFalse(SS.accept("Ban thang cua cau thu tuyen Viet Nam",
                                   shot)[0])
        self.assertTrue(SS.accept("Hien truong tai nan tren cao toc", shot)[0])

    def test_domain_gate_stays_shut_for_articles_outside_the_beat(self):
        """Bai khong thuoc mang xe thi cong chan nay khong duoc bat."""
        shot = SS.fallback_shot(0, "Gia vang trong nuoc tang manh", "Gia vang")
        self.assertFalse(shot["domain"])
        self.assertTrue(SS.accept("Gia vang hom nay", shot)[0])

    def test_short_or_empty_titles_are_not_thrown_away(self):
        self.assertTrue(SS.accept("", {"domain": True, "must": []})[0])
        self.assertTrue(SS.accept("vnexpress.net", {"domain": True})[0])

    def test_video_queries_ask_for_footage_not_photos(self):
        shot = SS.fallback_shot(0, "Xe container lao xuong vuc", self.TITLE)
        rows = SS.video_queries(shot)
        self.assertTrue(rows)
        self.assertIn("camera hanh trinh", rows[0])
        self.assertTrue(all(len(q.split()) <= SS.MAX_QUERY_WORDS for q in rows))

    def test_policy_news_does_not_ask_for_dashcam(self):
        shot = SS.fallback_shot(0, "Nghi dinh 168 tang muc phat nguoi",
                                "Muc phat moi")
        self.assertNotIn("camera hanh trinh", " ".join(SS.video_queries(shot)))

    def test_article_video_queries_are_distinct_and_bounded(self):
        rows = SS.article_video_queries(
            self.TITLE, claims=[{"claim": "Xe container lao xuong vuc"}])
        self.assertTrue(rows)
        self.assertLessEqual(len(rows), 3)
        self.assertEqual(len(rows), len({q.casefold() for q in rows}))


class PinTest(unittest.TestCase):
    """Ghim theo GIAY, khong theo chi so canh."""

    def test_round_trip_and_snap(self):
        with tempfile.TemporaryDirectory() as tmp:
            SS.pin_note(tmp, [{"name": "a.jpg", "at": 12.5, "claim": "x"},
                              {"name": "b.jpg", "at": 30.0, "claim": "y"}])
            pins = SS.pin_load(tmp)
            self.assertEqual(2, len(pins))
            self.assertEqual("a.jpg", SS.pin_for(pins, 12.5))
            self.assertEqual("a.jpg", SS.pin_for(pins, 12.9))   # trong SNAP
            self.assertIsNone(SS.pin_for(pins, 20.0))           # ngoai SNAP

    def test_second_note_replaces_the_first_for_same_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            SS.pin_note(tmp, [{"name": "a.jpg", "at": 1.0}])
            SS.pin_note(tmp, [{"name": "a.jpg", "at": 9.0}])
            self.assertEqual([9.0], [p["at"] for p in SS.pin_load(tmp)])

    def test_corrupt_file_is_ignored_not_raised(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / SS.PIN_FILE).write_text("{{{", encoding="utf-8")
            self.assertEqual([], SS.pin_load(tmp))

    def test_pin_drops_path_from_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            SS.pin_note(tmp, [{"name": "../../etc/passwd", "at": 0}])
            self.assertEqual(["passwd"], [p["name"] for p in SS.pin_load(tmp)])


class LayoutHonorsPinTest(unittest.TestCase):
    """`article_scene_layout()` phai lay anh da ghim cho dung canh do."""

    def project(self, tmp):
        folder = Path(tmp) / "proj"
        folder.mkdir()
        webui.init_project(folder)
        return folder

    # Ba cau, ba tam anh — moi tam khop dung mot cau. Khong co ghim thi bo
    # cham diem chia dung 1-1 theo tu trung; do la cai lam phep thu nay co
    # nghia: doi mot tam sang canh khac chi co the la do GHIM.
    SAID = ["container lao xuong vuc deo bao loc",
            "luc luong cuu ho dung xe cau keo",
            "canh sat phong toa hien truong ca dem"]
    MEDIA = [{"name": "a.jpg", "kind": "image", "alt": "container deo bao loc"},
             {"name": "b.jpg", "kind": "image", "alt": "cuu ho xe cau"},
             {"name": "c.jpg", "kind": "image", "alt": "canh sat phong toa"}]

    def timeline(self):
        words = []
        for index, said in enumerate(self.SAID):
            for k, word in enumerate(said.split()):
                words.append({"at": index * 4.0 + k * 0.4, "w": word})
        return {"dur": 12.0,
                "segments": [{"at": i * 4.0, "dur": 4.0} for i in range(3)],
                "words": words}

    def scene_at(self, scenes, second):
        at = 0.0
        for scene in scenes:
            if abs(at - second) < 0.5:
                return scene.get("src")
            at += float(scene.get("dur") or 0)
        return None

    def test_pinned_image_lands_on_its_own_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.project(tmp)
            tl = self.timeline()
            plan = [{"src": "a.jpg", "in": 0.0, "dur": 12.0, "motion": "still"}]

            plain, _ = webui.article_scene_layout(plan, self.MEDIA, tl,
                                                  folder=folder)
            self.assertEqual("b.jpg", self.scene_at(plain, 4.0),
                             f"khong ghim thi canh giay 4 phai la b.jpg: {plain}")

            SS.pin_note(folder, [{"name": "c.jpg", "at": 4.0,
                                  "claim": self.SAID[1]}])
            pinned, stat = webui.article_scene_layout(plan, self.MEDIA, tl,
                                                      folder=folder)
            self.assertEqual("c.jpg", self.scene_at(pinned, 4.0),
                             f"canh giay 4 phai lay anh da ghim: {pinned}")
            self.assertIn("PINNED", [x.get("quality")
                                     for x in stat["scene_matches"]])

    def test_pin_never_makes_one_image_run_twice(self):
        """Ghim mot tam DA dung o canh truoc thi bo qua ghim, khong lap anh."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.project(tmp)
            tl = self.timeline()
            plan = [{"src": "a.jpg", "in": 0.0, "dur": 12.0, "motion": "still"}]
            SS.pin_note(folder, [{"name": "a.jpg", "at": 4.0}])
            scenes, _ = webui.article_scene_layout(plan, self.MEDIA, tl,
                                                   folder=folder)
            self.assertNotEqual("a.jpg", self.scene_at(scenes, 4.0))

    def test_pin_to_a_missing_file_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.project(tmp)
            media = [{"name": "a.jpg", "kind": "image", "alt": "mot tam anh"}]
            tl = {"dur": 6.0, "segments": [{"at": 0.0, "dur": 6.0}], "words": []}
            plan = [{"src": "a.jpg", "in": 0.0, "dur": 6.0, "motion": "still"}]
            SS.pin_note(folder, [{"name": "khong-co.jpg", "at": 0.0}])
            scenes, _ = webui.article_scene_layout(plan, media, tl, folder=folder)
            self.assertTrue(all(s.get("src") == "a.jpg" for s in scenes))


class RedSceneClaimsTest(unittest.TestCase):
    """Chi nhung canh CON DO moi duoc dat hang — va dung loi doc cua no."""

    STAT = {"scene_claims": [{"index": 0, "at": 0.0, "dur": 4.0, "voice": "cau mot"},
                             {"index": 1, "at": 4.0, "dur": 3.0, "voice": "cau hai"},
                             {"index": 2, "at": 7.0, "dur": 3.0, "voice": "cau ba"}]}

    def test_picks_only_need_scenes(self):
        scenes = [{"src": "a.jpg", "dur": 4.0},
                  {"src": "", "need": True, "dur": 3.0},
                  {"src": "b.jpg", "dur": 3.0}]
        rows = webui.red_scene_claims(scenes, self.STAT)
        self.assertEqual([1], [r["index"] for r in rows])
        self.assertEqual("cau hai", rows[0]["claim"])
        self.assertEqual(4.0, rows[0]["at"])

    def test_scene_without_src_counts_as_red(self):
        rows = webui.red_scene_claims([{"src": ""}], self.STAT)
        self.assertEqual([0], [r["index"] for r in rows])

    def test_shorter_claim_list_does_not_pin_wrong_scene(self):
        scenes = [{"src": ""}, {"src": ""}, {"src": ""}, {"src": ""}]
        rows = webui.red_scene_claims(scenes, {"scene_claims":
                                               self.STAT["scene_claims"][:2]})
        self.assertEqual([0, 1], [r["index"] for r in rows])


class SceneSourcesLoopTest(unittest.TestCase):
    """Vong lap chay theo CANH, va moi canh chi lay dung MOT tam."""

    def test_one_call_per_scene_and_pins_written(self):
        calls = []

        def fake_auto_sources(folder, q, **kw):
            calls.append((q, kw.get("min_new"), kw.get("exact_need")))
            return {"added": [f"anh-{len(calls)}.jpg"], "total": len(calls),
                    "target": 3}

        with tempfile.TemporaryDirectory() as tmp:
            claims = [{"index": 0, "at": 0.0, "dur": 4.0,
                       "voice": "Container lao xuong vuc o deo Bao Loc"},
                      {"index": 1, "at": 4.0, "dur": 3.0,
                       "voice": "Luc luong cuu ho dung xe cau keo len"}]
            old = webui.auto_sources
            webui.auto_sources = fake_auto_sources
            try:
                r = webui.scene_sources(tmp, claims, "Tai nan deo Bao Loc",
                                        use_ai=False)
            finally:
                webui.auto_sources = old
            self.assertEqual(2, len(calls))
            self.assertTrue(all(c[1] == 1 and c[2] is True for c in calls))
            self.assertEqual(2, r["pinned"])
            pins = SS.pin_load(tmp)
            self.assertEqual([0.0, 4.0], sorted(p["at"] for p in pins))

    def test_scene_with_no_result_stays_red(self):
        def nothing(*_a, **_k):
            return {"added": []}

        with tempfile.TemporaryDirectory() as tmp:
            old = webui.auto_sources
            webui.auto_sources = nothing
            try:
                r = webui.scene_sources(
                    tmp, [{"index": 0, "at": 0.0, "voice": "mot cau day du"}],
                    "tieu de", use_ai=False)
            finally:
                webui.auto_sources = old
            self.assertEqual(0, r["pinned"])
            self.assertEqual(1, r["missed"])
            self.assertEqual([], SS.pin_load(tmp))

    def test_search_error_does_not_stop_the_other_scenes(self):
        seen = []

        def flaky(folder, q, **kw):
            seen.append(q)
            if len(seen) == 1:
                raise RuntimeError("DuckDuckGo anomaly")
            return {"added": ["ok.jpg"]}

        with tempfile.TemporaryDirectory() as tmp:
            claims = [{"index": 0, "at": 0.0, "voice": "cau mot day du chu"},
                      {"index": 1, "at": 5.0, "voice": "cau hai day du chu"}]
            old = webui.auto_sources
            webui.auto_sources = flaky
            try:
                r = webui.scene_sources(tmp, claims, "t", use_ai=False)
            finally:
                webui.auto_sources = old
            self.assertEqual(1, r["pinned"])

    def test_scene_without_voice_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = webui.scene_sources(tmp, [{"index": 0, "at": 0.0, "voice": ""}],
                                    "t", use_ai=False)
            self.assertEqual([], r["shots"])


class VisionGateTest(unittest.TestCase):
    """Cong loc bang anh trong `auto_sources()` — cong CUOI, sau khi tai ve.

    Moi cong loc truoc no chi doc TIEU DE va URL cua ket qua tim kiem. Tieu
    de anh DuckDuckGo thuong rong hoac mot hai tu, nen ba lo hong duoi day la
    ly do anh khong lien quan van lot vao timeline.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.saved = {}
        for name in ("find_sources", "fetch_media", "visual_hash",
                     "place_file", "alt_note", "smart_source_target",
                     "media_is_recent", "media_topic_ok"):
            self.saved[name] = getattr(webui, name)
        self.addCleanup(self._restore)

        webui.smart_source_target = lambda *_a, **_k: 9
        webui.media_is_recent = lambda *_a, **_k: True
        webui.media_topic_ok = lambda *_a, **_k: True
        webui.visual_hash = lambda *_a, **_k: None
        webui.alt_note = lambda *_a, **_k: None
        webui.fetch_media = lambda url, page: (
            b"anh gia " + str(url).encode(), ".jpg", str(url))
        webui.place_file = lambda folder, name, kind, raw, tmp: {"name": name}
        self.old_size = webui.ART.img_size
        webui.ART.img_size = lambda _b: (1200, 800)
        self.addCleanup(setattr, webui.ART, "img_size", self.old_size)

    def _restore(self):
        for name, fn in self.saved.items():
            setattr(webui, name, fn)

    def _found(self, n, label="ddg"):
        return {"label": label, "images": [
            {"url": f"https://x/{i}.jpg", "page": "https://x/bai-viet",
             "title": f"anh so {i}", "w": 1200, "h": 800, "_rel": 0.9}
            for i in range(n)]}

    def test_anh_duoi_nguong_bi_loai_va_duoc_bao_ra(self):
        webui.find_sources = lambda *_a, **_k: self._found(2)
        scores = [{"score": 95, "why": "dung hien truong"},
                  {"score": 10, "why": "logo kenh"}]
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(webui.IREL, "score_batch",
                                  return_value=scores):
            r = webui.auto_sources(self.d, "tai nan deo bao loc", min_new=2,
                                   scene_claim="Container lao xuong vuc",
                                   exact_need=True)
        self.assertEqual(1, len(r["added"]))
        self.assertEqual("on", r["vision"])
        self.assertEqual(1, len(r["vision_cut"]))
        self.assertEqual(10, r["vision_cut"][0]["score"])
        self.assertIn("logo kenh", r["vision_cut"][0]["why"])

    def test_cham_theo_cau_loi_doc_cua_dung_canh(self):
        """Cong nay hoi ve CANH, khong phai ve bai — nham la chan sai."""
        webui.find_sources = lambda *_a, **_k: self._found(1)
        seen = []

        def spy(paths, claim, shot=None):
            seen.append((claim, shot))
            return [{"score": 90, "why": "ok"}] * len(paths)

        shot = {"query": "q", "subject": "hien truong", "must": [], "forbid": []}
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(webui.IREL, "score_batch", side_effect=spy):
            webui.auto_sources(self.d, "q", min_new=1,
                               scene_claim="Container lao xuong vuc", shot=shot,
                               exact_need=True)
        self.assertEqual("Container lao xuong vuc", seen[0][0])
        self.assertEqual(shot, seen[0][1])

    def test_khong_co_hermes_thi_bao_off_chu_khong_nhan_bua_im_lang(self):
        webui.find_sources = lambda *_a, **_k: self._found(1)
        with mock.patch.object(webui.IREL, "available", return_value=False), \
                mock.patch.object(webui.IREL, "score_batch") as sb:
            r = webui.auto_sources(self.d, "q", min_new=1, scene_claim="c",
                                   exact_need=True)
        sb.assert_not_called()
        self.assertEqual(1, len(r["added"]))     # cong CONG THEM, khong chan
        self.assertEqual("off", r["vision"])
        self.assertIn("warn", r)

    def test_moi_anh_deu_truot_thi_o_van_do_chu_khong_lay_bua(self):
        webui.find_sources = lambda *_a, **_k: self._found(4)
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(
                    webui.IREL, "score_batch",
                    side_effect=lambda p, *a, **k: [{"score": 5, "why": "x"}
                                                    for _ in p]):
            r = webui.auto_sources(self.d, "q", min_new=1, scene_claim="c",
                                   exact_need=True)
        self.assertEqual([], r["added"])
        self.assertGreaterEqual(r["skipped"], 4)

    def test_tim_them_vong_khi_vong_dau_bi_loai_sach(self):
        """Nguoi dung chot: bo anh roi TIM TIEP, khong lap tam."""
        queries = []

        def find(q, **_k):
            queries.append(q)
            got = self._found(1)
            # Vong sau phai ra ung vien MOI; url trung se bi `seen_url` loai.
            got["images"][0]["url"] = f"https://x/{len(queries)}.jpg"
            return got

        webui.find_sources = find
        rounds = [[{"score": 5, "why": "truot"}],
                  [{"score": 92, "why": "dat"}]]
        shot = {"query": "cau tieng viet", "query_en": "vietnamese query",
                "subject": "hien truong", "must": [], "forbid": []}
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(webui.IREL, "score_batch",
                                  side_effect=lambda *a, **k: rounds.pop(0)):
            r = webui.auto_sources(self.d, "cau tieng viet", min_new=1,
                                   scene_claim="c", shot=shot,
                                   exact_need=True)
        self.assertEqual(1, len(r["added"]))
        self.assertEqual(["cau tieng viet", "vietnamese query"], queries)

    def test_vong_sau_noi_cong_chu_nhung_KHONG_noi_cong_anh(self):
        """Diem then chot: tim rong hon, nhung nguong anh giu nguyen."""
        webui.find_sources = lambda *_a, **_k: self._found(1)
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(
                    webui.IREL, "score_batch",
                    side_effect=lambda p, *a, **k: [{"score": webui.IREL.REL_MIN - 1,
                                                     "why": "sat nguong"}
                                                    for _ in p]):
            r = webui.auto_sources(self.d, "q", min_new=1, scene_claim="c",
                                   exact_need=True)
        self.assertEqual([], r["added"])

    def test_khong_hoi_lai_cung_mot_url_o_vong_sau(self):
        webui.find_sources = lambda *_a, **_k: self._found(2)
        seen = []
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(
                    webui.IREL, "score_batch",
                    side_effect=lambda p, *a, **k: (seen.extend(p) or
                                                    [{"score": 1, "why": "x"}
                                                     for _ in p])):
            webui.auto_sources(self.d, "q", min_new=2, scene_claim="c",
                                   exact_need=True)
        self.assertEqual(2, len(seen))     # 2 anh, khong phai 2 x 3 vong


class AnchorTailTest(unittest.TestCase):
    """Neo chi cong PHAN CON THIEU, khong cong ca cum.

    Bai BYD Dolphin 2026: neo la "DOLPHIN XE DIEN", cau AI la "BYD Dolphin
    ngoai that xe dien". Ban cu doi ca cum xuat hien NGUYEN VEN nen cong het
    vao -> "BYD Dolphin ngoai that xe dien DOLPHIN XE DIEN". Ba tu lap lam
    loang truy van, va do la mot phan ly do 12/12 canh cua bai do khong tim
    duoc anh nao.
    """

    def test_khong_lap_tu_da_co_du_khac_thu_tu(self):
        got = SS.anchored("BYD Dolphin ngoại thất xe điện", "DOLPHIN XE ĐIỆN")
        self.assertEqual("BYD Dolphin ngoại thất xe điện", got)

    def test_van_cong_neo_that_su_thieu(self):
        """Neo di TRUOC: `clip_query()` cat tu duoi, neo dat cuoi la thu bi
        cat dau tien — dung tu khoa chinh cua bai."""
        self.assertEqual("nghị định 168 mức phạt",
                         SS.anchored("mức phạt 18 triệu đồng", "nghị định 168"))
        self.assertEqual("đèo Bảo Lộc hiện trường tai",
                         SS.anchored("hiện trường tai nạn", "đèo Bảo Lộc"))

    def test_cong_dung_phan_thieu_khi_neo_chi_trung_mot_nua(self):
        got = SS.anchored("hiện trường xe container", "xe container đèo")
        self.assertEqual("đèo hiện trường xe container", got)

    def test_khong_co_neo_thi_giu_nguyen(self):
        self.assertEqual("cau tim", SS.anchored("cau tim", ""))

    def test_khong_dau_van_tinh_la_trung(self):
        """`norm()` bo dau — "DIEN" va "điện" phai la mot tu."""
        self.assertEqual("xe điện BYD", SS.anchored("xe điện BYD", "XE DIEN"))


class SoftRoundTest(unittest.TestCase):
    """Vong 2-3 bo cong CHU de ung vien den duoc cong ANH.

    Do tren bai BYD Dolphin 2026: 12/12 canh do khong tim duoc anh, va cong
    vision KHONG duoc goi lay mot lan — khong ung vien nao song sot qua
    `SS.accept()` / `media_topic_ok()` de den duoc cong anh. Hai cong chu do
    von siet chat chinh vi truoc day khong co gi kiem pixel.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.saved = {n: getattr(webui, n) for n in
                      ("find_sources", "fetch_media", "visual_hash",
                       "place_file", "alt_note", "smart_source_target",
                       "media_is_recent", "media_topic_ok")}
        self.addCleanup(lambda: [setattr(webui, n, f)
                                 for n, f in self.saved.items()])
        webui.smart_source_target = lambda *a, **k: 9
        webui.media_is_recent = lambda *a, **k: True
        webui.visual_hash = lambda *a, **k: None
        webui.alt_note = lambda *a, **k: None
        webui.fetch_media = lambda url, page: (
            b"x" + str(url).encode(), ".jpg", str(url))
        webui.place_file = lambda f, n, k, r, t: {"name": n}
        old = webui.ART.img_size
        webui.ART.img_size = lambda _b: (1200, 800)
        self.addCleanup(setattr, webui.ART, "img_size", old)
        self.n = 0

        def find(q, **_k):
            self.n += 1
            return {"label": "ddg", "images": [
                {"url": f"https://x/{self.n}.jpg", "page": "https://x/p",
                 "title": "anh", "w": 1200, "h": 800, "_rel": 0.9}]}

        webui.find_sources = find

    def run_it(self, shot=None):
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(
                    webui.IREL, "score_batch",
                    side_effect=lambda p, *a, **k: [{"score": 90, "why": "ok"}
                                                    for _ in p]):
            return webui.auto_sources(self.d, "cau tim", min_new=1,
                                      scene_claim="c", shot=shot,
                                      exact_need=True)

    def test_vong_1_van_chay_cong_chu(self):
        seen = []
        webui.media_topic_ok = lambda it, q: (seen.append(q) or False)
        self.run_it()
        self.assertEqual(1, len(seen), "cong chu phai chay o vong 1")

    def test_vong_2_3_bo_media_topic_ok(self):
        """Vong 1 chan het; neu vong 2-3 van chay cong do thi khong bao gio
        co anh nao — dung tinh trang 0/12 canh cua bai BYD."""
        webui.media_topic_ok = lambda it, q: False
        shot = {"query": "cau tim", "query_en": "english query",
                "subject": "chu the", "must": [], "forbid": []}
        r = self.run_it(shot)
        self.assertEqual(1, len(r["added"]))

    def test_vong_2_3_bo_SS_accept(self):
        webui.media_topic_ok = lambda *a, **k: True
        shot = {"query": "cau tim", "query_en": "english query",
                "subject": "chu the", "must": ["tu khong bao gio co"],
                "forbid": []}
        r = self.run_it(shot)
        self.assertEqual(1, len(r["added"]))

    def test_cong_ANH_khong_bao_gio_duoc_noi(self):
        """Diem then chot: nới cổng CHỮ, KHÔNG nới cổng ẢNH."""
        webui.media_topic_ok = lambda *a, **k: False
        shot = {"query": "cau tim", "query_en": "english query",
                "subject": "chu the", "must": [], "forbid": []}
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(
                    webui.IREL, "score_batch",
                    side_effect=lambda p, *a, **k: [
                        {"score": webui.IREL.REL_MIN - 1, "why": "sat nguong"}
                        for _ in p]):
            r = webui.auto_sources(self.d, "cau tim", min_new=1,
                                   scene_claim="c", shot=shot, exact_need=True)
        self.assertEqual([], r["added"])


class QueryLengthTest(unittest.TestCase):
    """Cau tim ANH phai NGAN va phai giu TU KHOA CHINH cua bai.

    Do tren bai BYD Dolphin 2026: ca 12 cau tim deu 8-12 tu va nhoi thong so
    ky thuat — "BYD Dolphin 2026 pin 50,25 kWh 435 km NEDC 4.290 mm" — ra
    0/12 canh co anh. Khong ai dat ten mot tam anh bang ca mot menh de, va
    khong ai dat ten anh la "435 km NEDC".
    """

    T = "BYD Dolphin 2026 tăng 165 mm, thêm trang bị tiện nghi"

    def test_bo_thong_so_giu_so_dinh_danh(self):
        self.assertEqual("BYD Dolphin 2026 pin NEDC",
                         SS.clip_query("BYD Dolphin 2026 pin 50,25 kWh "
                                       "435 km NEDC 4.290 mm"))
        # "1A" va "168" la TEN, khong phai so do — phai giu.
        self.assertEqual("quốc lộ 1A nghị định 168",
                         SS.clip_query("quốc lộ 1A nghị định 168"))

    def test_bo_don_vi_hai_tu(self):
        self.assertEqual("mô-tơ cầu trước",
                         SS.clip_query("mô-tơ cầu trước 94 mã lực"))

    def test_cau_tim_khong_dai_qua_nguong(self):
        for q in ("BYD Dolphin 2026 nội thất ghế điện khoang hành lý sàn phẳng",
                  "trạm sạc AC 7 kW sạc DC 60 kW tại đại lý"):
            self.assertLessEqual(len(SS.clip_query(q).split()),
                                 SS.MAX_QUERY_WORDS, q)

    def test_neo_lay_ca_cum_dau_tieu_de(self):
        """`proper_names()` bo qua tu dau cau nen ra "Dolphin" — mat ca thuong
        hieu lan doi, trong khi tu khoa that cua bai la ca ba tu."""
        self.assertEqual("BYD Dolphin 2026", SS.article_anchor(self.T))
        self.assertEqual("VinFast VF5",
                         SS.article_anchor("VinFast VF5 ra mắt bản nâng cấp"))

    def test_tieu_de_mo_dau_bang_tu_thuong_thi_khong_lay_cum_dau(self):
        self.assertEqual(
            "BYD Dolphin",
            SS.article_anchor("Nữ có nên mua BYD Dolphin đi chợ đón con"))
        self.assertEqual(
            "Bảo Lộc",
            SS.article_anchor("Xe container lao xuống vực trên đèo Bảo Lộc"))

    def test_neo_song_sot_qua_cat_ngan(self):
        """Neo dat CUOI cau la thu bi cat dau tien — dung tu khoa chinh."""
        a = SS.article_anchor(self.T)
        for q in ("nội thất ghế điện khoang hành lý sàn phẳng",
                  "trạm sạc AC tại đại lý toàn quốc"):
            got = SS.anchored(q, a)
            self.assertTrue(got.startswith(a), got)

    def test_fallback_shot_cung_giu_neo(self):
        shot = SS.fallback_shot(4, "Lực lượng chức năng vẫn phong toả",
                                "Container mất lái lao xuống vực trên đèo Bảo Lộc")
        self.assertIn("bao loc", SS.norm(shot["query"]))


class ClaimedStoreTest(unittest.TestCase):
    """Kho chong trung dung chung khi cac canh chay song song.

    Moi lan goi `auto_sources()` tu doc kho anh cua folder o dau ham, nen hai
    luong chay cung luc khong thay anh cua nhau — ket qua la hai canh cung
    mot tam. Va ban dau tien cua buoc chay song song con quen han tham so nay:
    `auto_sources() got an unexpected keyword argument 'claimed'` lam ca 12
    canh gay, ma bai kiem khong bat duoc vi no mock chinh `auto_sources`.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.saved = {n: getattr(webui, n) for n in
                      ("find_sources", "fetch_media", "visual_hash",
                       "place_file", "alt_note", "smart_source_target",
                       "media_is_recent", "media_topic_ok")}
        self.addCleanup(lambda: [setattr(webui, n, f)
                                 for n, f in self.saved.items()])
        webui.smart_source_target = lambda *a, **k: 9
        webui.media_is_recent = lambda *a, **k: True
        webui.media_topic_ok = lambda *a, **k: True
        webui.visual_hash = lambda *a, **k: 12345      # moi tam "giong nhau"
        webui.alt_note = lambda *a, **k: None
        webui.place_file = lambda f, n, k, r, t: {"name": n}
        old = webui.ART.img_size
        webui.ART.img_size = lambda _b: (1200, 800)
        self.addCleanup(setattr, webui.ART, "img_size", old)

    def _found(self, url):
        return {"label": "ddg", "images": [
            {"url": url, "page": "https://x/p", "title": "anh",
             "w": 1200, "h": 800, "_rel": 0.9}]}

    def run_once(self, url, body, claimed):
        webui.find_sources = lambda *a, **k: self._found(url)
        webui.fetch_media = lambda u, p: (body, ".jpg", u)
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(
                    webui.IREL, "score_batch",
                    side_effect=lambda ps, *a, **k: [{"score": 90, "why": "ok"}
                                                     for _ in ps]):
            return webui.auto_sources(self.d, "q", min_new=1, scene_claim="c",
                                      exact_need=True, claimed=claimed)

    def test_auto_sources_nhan_tham_so_claimed(self):
        """Chinh cai da gay ca 12 canh."""
        claimed = {"lock": threading.Lock(), "sig": set(), "vh": []}
        r = self.run_once("https://x/1.jpg", b"anh mot", claimed)
        self.assertEqual(1, len(r["added"]))

    def test_luong_thu_hai_khong_lay_lai_tam_luong_dau_da_lay(self):
        claimed = {"lock": threading.Lock(), "sig": set(), "vh": []}
        first = self.run_once("https://x/1.jpg", b"cung mot tam", claimed)
        second = self.run_once("https://x/2.jpg", b"cung mot tam", claimed)
        self.assertEqual(1, len(first["added"]))
        self.assertEqual([], second["added"], "hai canh cung mot tam anh")

    def test_khong_co_kho_chung_thi_chay_nhu_cu(self):
        a = self.run_once("https://x/1.jpg", b"cung mot tam", None)
        b = self.run_once("https://x/2.jpg", b"cung mot tam", None)
        self.assertEqual(1, len(a["added"]))
        self.assertEqual(1, len(b["added"]))

    def test_anh_gan_giong_cung_bi_chan(self):
        """Chan bang visual_hash, khong chi bang sha256."""
        claimed = {"lock": threading.Lock(), "sig": set(), "vh": []}
        self.run_once("https://x/1.jpg", b"tam mot", claimed)
        r = self.run_once("https://x/2.jpg", b"tam hai khac byte", claimed)
        self.assertEqual([], r["added"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
