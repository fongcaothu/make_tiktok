"""Cong loc anh bang vision — chan anh khong lien quan cau loi doc.

Ba lo hong ma bai kiem nay bit:

1. **hermes tra rac ma pipeline tuong la diem.** JSON hong, bi boc trong
   ```json, thieu mot anh, hoac `i` nam ngoai lo. Moi truong hop deu phai ra
   `None` (chua kiem duoc) chu KHONG duoc thanh diem 0 — diem 0 gia se vut
   sach anh dung.

2. **Cache tra loi cho nham canh.** Cung mot tam anh dat cho canh nay va truot
   o canh kia; cache chi theo sha256 anh se tra loi sai cho canh sau.

3. **Khong co hermes thi timeline rong.** `keep(None)` phai la True: cong nay
   la CONG THEM, su co hermes khong duoc bien thanh video khong co hinh.

Chay: python3 files/tests/test_image_relevance.py — khong can mang, khong goi
hermes that (moi lan goi deu bi mock).
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
import image_relevance as IREL      # noqa: E402

CLAIM = "Chiec xe container mat lai lao xuong vuc tren deo Bao Loc"
def _fake_run(stdout, code=0):
    return mock.Mock(returncode=code, stdout=stdout, stderr="")


class ParseTest(unittest.TestCase):
    """Chu model tra ve -> diem. Rac thi phai ra None, khong ra 0."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.paths = []
        for i in range(2):
            p = Path(self.dir.name) / f"a{i}.jpg"
            p.write_bytes(b"anh gia " + str(i).encode())
            self.paths.append(str(p))
        self.addCleanup(self.dir.cleanup)

    def ask(self, stdout, code=0):
        with mock.patch.object(IREL.subprocess, "run",
                               return_value=_fake_run(stdout, code)):
            return IREL._ask(self.paths, CLAIM)

    def test_json_thuong(self):
        got = self.ask('[{"i":0,"score":88,"why":"dung hien truong"},'
                       ' {"i":1,"score":5,"why":"logo kenh"}]')
        self.assertEqual([x["score"] for x in got], [88, 5])
        self.assertEqual(got[0]["why"], "dung hien truong")

    def test_boc_trong_fence_va_chu_thua(self):
        got = self.ask('Day la ket qua:\n```json\n'
                       '[{"i":0,"score":70,"why":"ok"},{"i":1,"score":10,"why":"x"}]\n'
                       '```\nHet.')
        self.assertEqual([x["score"] for x in got], [70, 10])

    def test_json_hong_ra_None_chu_khong_ra_diem_0(self):
        self.assertIsNone(self.ask("Toi khong chac lam."))
        self.assertIsNone(self.ask('{"score": 90}'))     # dict, khong phai list
        self.assertIsNone(self.ask("[{"))

    def test_hermes_loi_thi_None(self):
        self.assertIsNone(self.ask("[]", code=1))

    def test_thieu_mot_anh_thi_rieng_anh_do_None(self):
        got = self.ask('[{"i":1,"score":80,"why":"ok"}]')
        self.assertIsNone(got[0])
        self.assertEqual(got[1]["score"], 80)

    def test_chi_so_ngoai_lo_bi_bo(self):
        got = self.ask('[{"i":9,"score":95,"why":"lac"},'
                       ' {"i":0,"score":64,"why":"ok"}]')
        self.assertEqual(got[0]["score"], 64)
        self.assertIsNone(got[1])

    def test_diem_bi_ket_ve_0_100(self):
        got = self.ask('[{"i":0,"score":900,"why":"a"},{"i":1,"score":-5,"why":"b"}]')
        self.assertEqual([x["score"] for x in got], [100, 0])

    def test_score_khong_phai_so_thi_bo(self):
        got = self.ask('[{"i":0,"score":"cao","why":"a"},{"i":1,"score":40,"why":"b"}]')
        self.assertIsNone(got[0])
        self.assertEqual(got[1]["score"], 40)


class KeepTest(unittest.TestCase):
    """Su co hermes khong duoc bien thanh timeline rong."""

    def test_chua_kiem_duoc_thi_cho_qua(self):
        self.assertTrue(IREL.keep(None))

    def test_nguong(self):
        self.assertTrue(IREL.keep({"score": IREL.REL_MIN}))
        self.assertFalse(IREL.keep({"score": IREL.REL_MIN - 1}))


class CacheTest(unittest.TestCase):
    """Cache phai theo CA anh lan cau loi doc."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cache = Path(self.dir.name) / "cache"
        patch = mock.patch.object(IREL, "CACHE", self.cache)
        patch.start()
        self.addCleanup(patch.stop)
        self.img = Path(self.dir.name) / "x.jpg"
        self.img.write_bytes(b"cung mot tam anh")

    def test_khoa_doi_theo_cau_loi_doc(self):
        a = IREL._key(str(self.img), "canh mot noi ve tai nan")
        b = IREL._key(str(self.img), "canh hai noi ve gia xang")
        self.assertNotEqual(a, b)

    def test_khoa_bo_qua_khoang_trang_va_hoa_thuong(self):
        self.assertEqual(IREL._key(str(self.img), "Tai  Nan Deo"),
                         IREL._key(str(self.img), "tai nan deo"))

    def test_anh_khong_doc_duoc_thi_khong_co_khoa(self):
        self.assertIsNone(IREL._key(str(self.img) + ".khong-co", CLAIM))

    def test_hoi_lai_lan_hai_thi_khong_goi_hermes(self):
        with mock.patch.object(IREL, "available", return_value=True), \
                mock.patch.object(IREL, "_ask",
                                  return_value=[{"score": 77, "why": "ok"}]) as ask:
            first = IREL.score_batch([str(self.img)], CLAIM)
            second = IREL.score_batch([str(self.img)], CLAIM)
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(first, second)
        self.assertEqual(second[0]["score"], 77)

    def test_doi_cau_loi_doc_thi_hoi_lai(self):
        with mock.patch.object(IREL, "available", return_value=True), \
                mock.patch.object(IREL, "_ask",
                                  return_value=[{"score": 77, "why": "ok"}]) as ask:
            IREL.score_batch([str(self.img)], "canh mot")
            IREL.score_batch([str(self.img)], "canh hai")
        self.assertEqual(ask.call_count, 2)


class BatchTest(unittest.TestCase):
    """Chia lo va duong khong co hermes."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        patch = mock.patch.object(IREL, "CACHE",
                                  Path(self.dir.name) / "cache")
        patch.start()
        self.addCleanup(patch.stop)
        self.paths = []
        for i in range(IREL.BATCH + 2):
            p = Path(self.dir.name) / f"b{i}.jpg"
            p.write_bytes(b"anh " + str(i).encode())
            self.paths.append(str(p))

    def test_chia_dung_kich_thuoc_lo(self):
        calls = []

        def fake(paths, claim, shot=None):
            calls.append(len(paths))
            return [{"score": 90, "why": "ok"}] * len(paths)

        with mock.patch.object(IREL, "available", return_value=True), \
                mock.patch.object(IREL, "_ask", side_effect=fake):
            got = IREL.score_batch(self.paths, CLAIM)
        self.assertEqual(calls, [IREL.BATCH, 2])
        self.assertEqual(len(got), len(self.paths))
        self.assertTrue(all(x["score"] == 90 for x in got))

    def test_khong_co_hermes_thi_tra_toan_None_va_khong_goi(self):
        with mock.patch.object(IREL, "available", return_value=False), \
                mock.patch.object(IREL, "_ask") as ask:
            got = IREL.score_batch(self.paths, CLAIM)
        ask.assert_not_called()
        self.assertTrue(all(x is None for x in got))
        # Va tat ca deu duoc nhan — cong nay la CONG THEM.
        self.assertTrue(all(IREL.keep(x) for x in got))

    def test_mot_lo_hong_khong_lam_hong_lo_kia(self):
        with mock.patch.object(IREL, "available", return_value=True), \
                mock.patch.object(IREL, "_ask",
                                  side_effect=[None,
                                               [{"score": 80, "why": "ok"}] * 2]):
            got = IREL.score_batch(self.paths, CLAIM)
        self.assertTrue(all(x is None for x in got[:IREL.BATCH]))
        self.assertEqual([x["score"] for x in got[IREL.BATCH:]], [80, 80])

    def test_danh_sach_rong(self):
        self.assertEqual(IREL.score_batch([], CLAIM), [])


class PromptTest(unittest.TestCase):
    """Prompt phai mang du cau loi doc, duong dan tuyet doi, va don dat hang."""

    def test_co_cau_loi_doc_va_duong_dan_tuyet_doi(self):
        txt = IREL._prompt(["a.jpg", "b.jpg"], CLAIM)
        self.assertIn(CLAIM, txt)
        self.assertIn("Ảnh 0: " + str(Path("a.jpg").resolve()), txt)
        self.assertIn("Ảnh 1: " + str(Path("b.jpg").resolve()), txt)

    def test_mang_subject_va_forbid_cua_shot(self):
        txt = IREL._prompt(["a.jpg"], CLAIM,
                           {"subject": "hien truong xe container",
                            "forbid": ["hoat hinh", "clipart"]})
        self.assertIn("hien truong xe container", txt)
        self.assertIn("hoat hinh", txt)

    def test_khong_co_shot_van_chay(self):
        self.assertIn(CLAIM, IREL._prompt(["a.jpg"], CLAIM, None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
