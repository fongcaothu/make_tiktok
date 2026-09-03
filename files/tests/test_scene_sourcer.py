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
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
