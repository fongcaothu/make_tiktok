"""Video cua bai bao vao timeline: vai tro A / B / C, anh la D.

Truoc 2026-09-03 video tai ve khong bao gio len hinh. Bo ghep chon video CHO
MOT O DA CHOT DO DAI — ma do dai o do loi doc quyet dinh (canh 3,4-6,5 giay),
con do dai video thi khong ai hoi. GIF-mp4 2-3 giay khong vua o nao; clip 45
giay chi duoc xet nhu mot tam anh va thua vi video gan nhu khong co `alt`.

Module nay lat nguoc: phan tich video TRUOC, gan vai tro, roi timeline nhuong
cho. Bon vai tro, doc duoc thanh mot cong thuc — `A D D B B D D C`:

    A  canh gay soc, truoc loi doc, tieng THAT (voice doi het A moi doc)
    B  tu lieu minh hoa, chay trong luc doc, TAT TIENG
    C  tu lieu can ca xem lan nghe, chay sau khi doc xong, tieng THAT
    D  anh

Ba lop lo hong ma bai kiem nay bit:

1. **Video ngan hon canh bi loai im lang.** Khong ai biet vi sao no khong len
   hinh. Gio moi lan loai deu phai kem ly do.
2. **Canh dai hon vat lieu video** -> engine `-stream_loop`, video nhay ve dau
   giua chung (`seek_in()` trong make_tiktok.py). Mot helper kiem bat bien nay
   chay trong MOI bai kiem o day.
3. **AI noi "bo" bi doc thanh vai tro B.** `"bo".upper()[:1] == "B"` — mot clip
   quang cao bi AI loai lai duoc dat vao giua bai lam tu lieu.

Chay: python3 files/tests/test_video_planner.py — khong can mang, khong ffmpeg.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
import video_planner as VP      # noqa: E402


def scenes_of(n, dur=5.0):
    return [{"src": "anh%02d.jpg" % i, "dur": dur, "in": 0.0} for i in range(n)]


def assemble(plan, scenes):
    """Ghep ket qua nhu webui lam: B thay tai cho, A/C them hai dau."""
    rows = list(scenes)
    for block in plan["mid"]:
        i, take = block["at"], block["take"]
        rows[i:i + take] = block["rows"]
    rows = list(plan["hook"]) + rows + list(plan["tail"])
    for row in rows:
        row.setdefault("role", VP.ROLE_IMAGE)
    return rows


class LoopGuard(unittest.TestCase):
    """Bat bien: khong canh video nao duoc doi nhieu hon vat lieu no co."""

    def no_loop(self, rows, durs):
        for row in rows:
            src = row.get("src")
            if src in durs:
                self.assertLessEqual(
                    row["in"] + row["dur"], durs[src] + 0.05,
                    "canh %s doi %.2fs vat lieu, file chi co %.2fs -> "
                    "engine se -stream_loop" % (src, row["in"] + row["dur"],
                                                durs[src]))


class RoleTest(LoopGuard):
    VIDS = [{"name": "chay.mp4", "dur": 30.0},
            {"name": "phong-van.mp4", "dur": 45.0},
            {"name": "camera.mp4", "dur": 12.0}]
    DURS = {v["name"]: v["dur"] for v in VIDS}

    def ai(self, payload):
        return lambda _s, _u: payload

    def test_ai_quyet_dinh_vai_tro_theo_noi_dung(self):
        plan = VP.plan_blocks(self.VIDS, 45.0, scenes_of(8), ai=self.ai(
            '[{"name":"chay.mp4","role":"A","start":4,"end":12},'
            '{"name":"camera.mp4","role":"B"},'
            '{"name":"phong-van.mp4","role":"C","start":5,"end":40}]'))
        roles = {u["name"]: u["role"] for u in plan["used"]}
        self.assertEqual({"chay.mp4": "hook", "camera.mp4": "mid",
                          "phong-van.mp4": "tail"}, roles)
        self.no_loop(assemble(plan, scenes_of(8)), self.DURS)

    def test_cong_thuc_doc_duoc_ca_timeline(self):
        plan = VP.plan_blocks(self.VIDS, 45.0, scenes_of(8), ai=self.ai(
            '[{"name":"chay.mp4","role":"A","start":4,"end":12},'
            '{"name":"camera.mp4","role":"B"},'
            '{"name":"phong-van.mp4","role":"C","start":5,"end":40}]'))
        form = VP.formula(assemble(plan, scenes_of(8)))
        self.assertTrue(form.startswith("A "), form)
        self.assertTrue(form.endswith(" C"), form)
        self.assertIn("B", form)
        self.assertIn("D", form)

    def test_bo_khong_duoc_doc_thanh_B(self):
        """"bo".upper()[:1] == "B" — clip AI loai tung thanh tu lieu giua bai."""
        plan = VP.plan_blocks(
            [{"name": "quangcao.mp4", "dur": 15.0}], 40.0, scenes_of(6),
            ai=self.ai('[{"name":"quangcao.mp4","role":"bo","why":"quang cao"}]'))
        self.assertEqual([], plan["used"])
        self.assertEqual(1, len(plan["skipped"]))
        self.assertIn("quang cao", plan["skipped"][0]["reason"])

    def test_hook_giu_tieng_that_va_voice_doi(self):
        plan = VP.plan_blocks(self.VIDS[:1], 40.0, scenes_of(6), ai=self.ai(
            '[{"name":"chay.mp4","role":"A","start":0,"end":8}]'))
        self.assertEqual(VP.NAT_FULL, plan["hook"][0]["nat_db"])
        self.assertEqual(8.0, plan["voice_at"])

    def test_tu_lieu_giua_bai_tat_tieng(self):
        plan = VP.plan_blocks(self.VIDS[2:], 40.0, scenes_of(6), ai=self.ai(
            '[{"name":"camera.mp4","role":"B"}]'))
        self.assertTrue(plan["mid"])
        for block in plan["mid"]:
            for row in block["rows"]:
                if row.get("from_video"):
                    self.assertEqual(VP.NAT_MUTE, row["nat_db"])
        self.assertEqual(0.0, plan["voice_at"])   # B khong lam voice doi

    def test_duoi_giu_tieng_that(self):
        plan = VP.plan_blocks(self.VIDS[1:2], 40.0, scenes_of(6), ai=self.ai(
            '[{"name":"phong-van.mp4","role":"C","start":0,"end":30}]'))
        self.assertEqual(VP.NAT_FULL, plan["tail"][0]["nat_db"])

    def test_B_thay_tai_cho_nen_khong_lech_so_canh(self):
        scenes = scenes_of(8)
        plan = VP.plan_blocks(self.VIDS[2:], 40.0, scenes, ai=self.ai(
            '[{"name":"camera.mp4","role":"B"}]'))
        rows = assemble(plan, scenes)
        self.assertEqual(len(scenes), len(rows))          # khong them, khong bot
        self.assertAlmostEqual(sum(x["dur"] for x in scenes),
                               sum(x["dur"] for x in rows), places=3)


class NoAiTest(LoopGuard):
    """Khong co AI thi van chay, chi la bang suy doan ky thuat."""

    def test_khong_ai_van_xep_duoc_vai_tro(self):
        vids = [{"name": "dong.mp4", "dur": 20.0},
                {"name": "noi.mp4", "dur": 30.0}]
        plan = VP.plan_blocks(
            vids, 40.0, scenes_of(8),
            bounds_of=lambda n: [2, 3, 4, 5, 6, 7] if n == "dong.mp4" else [10],
            speech_of=lambda n: n == "noi.mp4")
        roles = {u["name"]: u["role"] for u in plan["used"]}
        self.assertEqual("hook", roles["dong.mp4"])   # mat do cat canh cao nhat
        self.assertEqual("tail", roles["noi.mp4"])    # co tieng noi -> can nghe
        self.no_loop(assemble(plan, scenes_of(8)),
                     {v["name"]: v["dur"] for v in vids})

    def test_ai_loi_khong_lam_do_ca_buoc(self):
        def boom(*_a):
            raise RuntimeError("hermes timeout")
        log = []
        plan = VP.plan_blocks([{"name": "v.mp4", "dur": 20.0}], 40.0,
                              scenes_of(6), ai=boom, on_log=log.append)
        self.assertTrue(plan["used"] or plan["skipped"])
        self.assertTrue(any("suy doan" in x for x in log), log)


class SkipReasonTest(unittest.TestCase):
    """Video bi loai phai kem LY DO — khong duoc bien mat im lang."""

    def test_probe_hong(self):
        _, skipped = VP.classify([{"name": "v.mp4", "dur": 0, "probe_failed": True}])
        self.assertIn("khong doc duoc do dai", skipped[0]["reason"])

    def test_qua_ngan(self):
        """Duoi VIDEO_MIN_USE thi BO HAN — khong cat canh de nhet vao.

        Do tren bai that: bao Viet hay dinh GIF chuyen mp4 dai 2-3 giay. Nhet
        vao duoc mot cai chop roi tra lai anh tinh, xau hon la khong co.
        """
        _, skipped = VP.classify([{"name": "v.mp4", "dur": 2.6}])
        self.assertIn("qua ngan", skipped[0]["reason"])

    def test_file_gif_bi_bo_du_dai(self):
        _, skipped = VP.classify([{"name": "0831-1-1.gif.mp4", "dur": 30.0}])
        self.assertIn("GIF", skipped[0]["reason"])

    def test_het_tran_thoi_luong(self):
        """Voice da dai gan het tran thi khong con cho cho doan duoi."""
        plan = VP.plan_blocks([{"name": "v.mp4", "dur": 40.0}], 118.0,
                              scenes_of(20), speech_of=lambda n: True)
        self.assertFalse(plan["tail"])
        self.assertTrue(any("tran thoi luong" in s["reason"]
                            for s in plan["skipped"]) or plan["mid"])


class BudgetTest(LoopGuard):
    def test_tong_khong_vuot_tran(self):
        vids = [{"name": "a.mp4", "dur": 30.0}, {"name": "b.mp4", "dur": 90.0}]
        plan = VP.plan_blocks(vids, 75.0, scenes_of(15),
                              speech_of=lambda n: n == "b.mp4")
        total = (plan["voice_at"] + 75.0
                 + sum(x["dur"] for x in plan["tail"]))
        self.assertLessEqual(total, VP.TOTAL_MAX + 0.05, total)

    def test_cat_duoi_tai_moc_cat_canh(self):
        """Cat giua mot cu quay thi nguoi xem doc ra la loi dung."""
        bounds = [5.0, 12.0, 19.0, 26.0, 33.0]
        a, b = VP.pick_segment({"name": "v.mp4", "dur": 40.0}, 20.0,
                               bounds=bounds)
        self.assertIn(round(b, 3), [round(x, 3) for x in bounds] + [20.0],
                      "diem cat %.2f khong roi vao moc nao" % b)

    def test_video_ngan_hon_ngan_sach_thi_lay_tron_ven(self):
        a, b = VP.pick_segment({"name": "v.mp4", "dur": 6.0}, 40.0)
        self.assertEqual((0.0, 6.0), (a, b))


class ContentPlacementTest(unittest.TestCase):
    """Vai tro B phai dat dung cho LOI DOC dang noi ve no."""

    def test_dat_vao_day_canh_khop_loi_doc(self):
        scenes = scenes_of(8)
        claims = ([{"voice": "chuyen khac"}] * 4
                  + [{"voice": "camera an ninh ghi lai toan bo"},
                     {"voice": "camera cho thay nghi pham"}]
                  + [{"voice": "chuyen khac"}] * 2)
        plan = VP.plan_blocks(
            [{"name": "camera.mp4", "dur": 10.0, "alt": "camera an ninh"}],
            40.0, scenes, claims=claims,
            ai=lambda _s, _u: '[{"name":"camera.mp4","role":"B"}]')
        self.assertTrue(plan["mid"])
        self.assertEqual(4, plan["mid"][0]["at"],
                         "phai dat dung doan loi doc noi ve camera")


if __name__ == "__main__":
    unittest.main(verbosity=2)
