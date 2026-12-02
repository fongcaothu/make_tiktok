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
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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


class MidShareTest(LoopGuard):
    """Mot clip khong duoc nuot tron timeline.

    Do tren bai BYD Dolphin 2026 (voice 82,4s, clip 120s): `mid_block()` lay
    day canh DAI NHAT vua clip, ma clip dai hon ca bai nen day dai nhat la
    TOAN BO 16 canh. Ket qua: 16/16 canh cung mot clip, 9 anh tai ve thanh vo
    dung, hai clip con lai bao "khong canh nao du cho". Mot video tin ma tu
    dau den cuoi chi la mot doan quay cua nguoi khac thi khong con la tin.
    """

    def test_mot_clip_dai_khong_lay_het_moi_canh(self):
        scenes = scenes_of(16, dur=5.0)          # 80s
        block = VP.mid_block({"name": "v.mp4", "dur": 120.0}, scenes, 0)
        self.assertIsNotNone(block)
        self.assertLess(block["take"], len(scenes))
        covered = sum(r["dur"] for r in block["rows"])
        self.assertLessEqual(covered, 80.0 * VP.MID_MAX_SHARE + 5.0)

    def test_con_cho_cho_clip_thu_hai(self):
        """Truoc khi co tran, clip thu hai luon bao 'khong canh nao du cho'."""
        scenes = scenes_of(16, dur=5.0)
        first = VP.mid_block({"name": "a.mp4", "dur": 120.0}, scenes, 0)
        after = first["at"] + first["take"]
        second = VP.mid_block({"name": "b.mp4", "dur": 120.0}, scenes, after)
        self.assertIsNotNone(second, "clip thu hai van khong co cho")

    def test_tran_tinh_tren_ca_bai_chu_khong_phai_phan_con_lai(self):
        """Tinh tren phan con lai thi clip thu hai lai nuot tron phan du."""
        scenes = scenes_of(16, dur=5.0)
        second = VP.mid_block({"name": "b.mp4", "dur": 120.0}, scenes, 8)
        self.assertIsNotNone(second)
        self.assertLess(second["take"], 8)

    def test_clip_ngan_hon_tran_khong_bi_anh_huong(self):
        scenes = scenes_of(16, dur=5.0)
        block = VP.mid_block({"name": "v.mp4", "dur": 12.0}, scenes, 0)
        self.assertIsNotNone(block)
        self.assertEqual(2, block["take"])       # 12s clip -> 2 canh 5s

    def test_plan_blocks_khong_de_mot_clip_phu_het(self):
        scenes = scenes_of(16, dur=5.0)
        plan = VP.plan_blocks([{"name": "v.mp4", "dur": 120.0}], 80.0, scenes,
                              ai=lambda _s, _u:
                              '[{"name":"v.mp4","role":"B","start":0,"end":120}]')
        rows = assemble(plan, scenes)
        from_video = sum(1 for r in rows if r.get("from_video"))
        self.assertLess(from_video, len(scenes),
                        "mot clip phu het timeline")
        self.no_loop(rows, {"v.mp4": 120.0})


class ClipWindowTest(unittest.TestCase):
    """Gac DOAN duoc cat ra dung, va gac NHIEU doan chu khong mot dai.

    Hai ban truoc deu hong:
    1. Lay ba khung o 25/50/75% roi lay diem CAO NHAT — clip qua duoc cong,
       roi `plan_blocks()` van cat doan 0-32s ma khong ai cham. Bay canh dau
       cua ban dung la nguyen phan intro cua mot clip review.
    2. Lay MOT dai lien tuc dai nhat va coi moi thu ben trong la dung duoc —
       the bumper "Ngam XE" cua kenh nam o giay 22-28, GIUA dai, van len hinh.
       Mui tham deu moi 13 giay khong bao gio nhin thay mot the 6 giay.
    """

    def setUp(self):
        for r in ("engine", "ingest", "automation", "web"):
            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / r))
        global webui
        import webui as _w
        webui = _w
        if getattr(webui, "ENGINE", None) is None:
            webui.ENGINE = webui.load_engine(
                Path(webui.__file__).resolve().parents[1] / "engine"
                / "make_tiktok.py")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        old = webui.probe_duration
        webui.probe_duration = lambda _p: 120.0
        self.addCleanup(setattr, webui, "probe_duration", old)
        (self.d / "clip.mp4").write_bytes(b"gia")
        self.vids = [{"name": "clip.mp4", "dur": 120.0}]
        self.log = []
        self.times = []

    def run_scan(self, score_at, bounds=None):
        """`score_at(t)` -> diem cua khung tai giay `t` (None = chua cham duoc)."""
        def frames(video, dest, times, **_k):
            self.times = list(times)
            out = []
            for k, t in enumerate(times):
                q = self.d / f"kf{k}.jpg"
                q.write_bytes(b"k" + str(k).encode())
                out.append({"path": str(q), "at": float(t)})
            return out

        def score(paths, *_a, **_k):
            base = len([x for x in self.times]) - len(paths)
            out = []
            for k in range(len(paths)):
                v = score_at(self.times[base + k])
                out.append(None if v is None else {"score": v, "why": "w"})
            return out

        facts = {"clip.mp4": {"bounds": bounds}}
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(webui.VU, "grab_frames", side_effect=frames), \
                mock.patch.object(webui.IREL, "score_batch", side_effect=score):
            return webui.clip_windows(self.d, self.vids, facts,
                                      "BYD Dolphin 2026", self.log.append)

    def test_bumper_giua_clip_bi_cat_ra(self):
        """Cai ma ban mot dai lien tuc de lot."""
        bounds = [10.0, 22.0, 28.0, 60.0, 90.0]
        keep, off, wins = self.run_scan(
            lambda t: 5 if 22.0 <= t <= 28.0 else 90, bounds)
        self.assertEqual(1, len(keep))
        runs = wins["clip.mp4"]
        self.assertGreater(len(runs), 1, "van chi ra mot dai lien tuc")
        for a, b in runs:
            self.assertFalse(a < 25.0 < b, f"doan {a}-{b} van chua bumper")

    def test_moc_chuyen_canh_sinh_mui_tham_rieng_cho_shot_ngan(self):
        """Mot the 6 giay phai co khung cua rieng no."""
        times = webui.probe_times(120.0, [10.0, 22.0, 28.0, 60.0])
        self.assertTrue(any(22.0 < t < 28.0 for t in times),
                        f"khong mui tham nao roi vao shot 22-28s: {times}")

    def test_intro_bi_cat_khoi_doan_duoc_dung(self):
        keep, off, wins = self.run_scan(lambda t: 5 if t < 40 else 90,
                                        [40.0, 80.0])
        runs = wins["clip.mp4"]
        self.assertTrue(all(a >= 30.0 for a, _ in runs), runs)

    def test_clip_khong_co_doan_nao_dung_thi_bi_loai(self):
        keep, off, wins = self.run_scan(lambda t: 5)
        self.assertEqual([], keep)
        self.assertIn("khong doan nao dung chu de", off[0]["reason"])

    def test_khung_chua_cham_duoc_khong_pha_doan(self):
        keep, off, wins = self.run_scan(lambda t: None if 30 < t < 40 else 90)
        self.assertEqual(1, len(keep))
        self.assertEqual(1, len(wins["clip.mp4"]), "mot khung None da cat doan")

    def test_ca_clip_dat_thi_doan_la_ca_clip(self):
        keep, off, wins = self.run_scan(lambda t: 90)
        (a, b), = wins["clip.mp4"]
        self.assertAlmostEqual(0.0, a, delta=0.1)
        self.assertAlmostEqual(120.0, b, delta=0.1)

    def test_so_mui_tham_co_tran(self):
        """Clip nhieu moc canh khong duoc bien thanh nua phut goi vision."""
        many = [float(x) for x in range(1, 120)]
        self.assertLessEqual(len(webui.probe_times(120.0, many)),
                             webui.CLIP_PROBE_MAX)

    def test_video_trong_bai_khong_bi_cham(self):
        (self.d / webui.FROM_ARTICLE).write_text('["clip.mp4"]', "utf-8")
        with mock.patch.object(webui.IREL, "available", return_value=True), \
                mock.patch.object(webui.IREL, "score_batch") as sb, \
                mock.patch.object(webui.VU, "grab_frames") as gf:
            keep, off, wins = webui.clip_windows(self.d, self.vids, {}, "t",
                                                 self.log.append)
        sb.assert_not_called()
        gf.assert_not_called()
        self.assertEqual(1, len(keep))
        self.assertEqual({}, wins)

    def test_khong_co_hermes_thi_giu_nguyen_va_bao_ra(self):
        with mock.patch.object(webui.IREL, "available", return_value=False):
            keep, off, wins = webui.clip_windows(self.d, self.vids, {}, "t",
                                                 self.log.append)
        self.assertEqual(1, len(keep))
        self.assertEqual({}, wins)
        self.assertTrue(any("hermes" in x for x in self.log))

    def test_chua_cham_duoc_khung_nao_thi_KHONG_loai(self):
        keep, off, wins = self.run_scan(lambda t: None)
        self.assertEqual(1, len(keep))
        self.assertEqual([], off)


class WindowClampTest(unittest.TestCase):
    """Moi duong cat deu phai bi kep vao vung da duoc nhin."""

    V = {"name": "v.mp4", "dur": 120.0}

    def test_doan_ngoai_vung_bi_keo_vao_trong(self):
        a, b = VP.clamp_window(0.0, 32.0, (40.0, 120.0), 120.0)
        self.assertEqual((40.0, 72.0), (a, b))
        self.assertEqual(32.0, b - a, "do dai doan bi doi")

    def test_vung_ngan_hon_doan_thi_lay_ca_vung(self):
        self.assertEqual((40.0, 60.0),
                         VP.clamp_window(0.0, 90.0, (40.0, 60.0), 120.0))

    def test_khong_co_vung_thi_giu_nguyen(self):
        self.assertEqual((0.0, 32.0), VP.clamp_window(0.0, 32.0, None, 120.0))


    def test_nhieu_doan_thi_chon_doan_chua_du_va_gan_nhat(self):
        wins = [(0.0, 6.0), (30.0, 90.0), (100.0, 120.0)]
        a, b = VP.clamp_window(20.0, 50.0, wins, 120.0)
        self.assertEqual((30.0, 60.0), (a, b))

    def test_khong_doan_nao_du_thi_lay_doan_dai_nhat(self):
        wins = [(0.0, 6.0), (30.0, 44.0)]
        a, b = VP.clamp_window(0.0, 40.0, wins, 120.0)
        self.assertEqual((30.0, 44.0), (a, b))

    def test_mot_doan_van_nhan_dang_cu(self):
        self.assertEqual((40.0, 72.0),
                         VP.clamp_window(0.0, 32.0, (40.0, 120.0), 120.0))

    def test_mid_block_khong_cat_qua_ranh_doan(self):
        """Day canh khong duoc dai hon DOAN dung duoc dai nhat."""
        scenes = [{"src": "a.jpg", "dur": 5.0} for _ in range(12)]
        block = VP.mid_block({"name": "v.mp4", "dur": 120.0}, scenes, 0,
                             window=[(10.0, 25.0), (60.0, 72.0)])
        self.assertIsNotNone(block)
        covered = sum(r["dur"] for r in block["rows"])
        self.assertLessEqual(covered, 15.0 + 0.05)
        self.assertGreaterEqual(block["rows"][0]["in"], 10.0)

    def test_pick_segment_khong_lay_intro_khi_co_vung(self):
        a, b = VP.pick_segment(self.V, 30.0, window=(45.0, 120.0))
        self.assertGreaterEqual(a, 45.0)

    def test_mid_block_cat_trong_vung(self):
        scenes = [{"src": "a.jpg", "dur": 5.0} for _ in range(8)]
        block = VP.mid_block(self.V, scenes, 0, window=(50.0, 120.0))
        self.assertIsNotNone(block)
        self.assertGreaterEqual(block["rows"][0]["in"], 50.0)

    def test_split_one_khong_con_mac_dinh_giay_0(self):
        """`split_one()` von lay tron tu giay 0 — dung dau clip YouTube."""
        scenes = [{"src": "a.jpg", "dur": 20.0}]
        block = VP.mid_block({"name": "v.mp4", "dur": 15.0}, scenes, 0,
                             window=(5.0, 15.0))
        self.assertIsNotNone(block)
        self.assertTrue(block["split"])
        self.assertGreaterEqual(block["rows"][0]["in"], 5.0)

    def test_split_one_giu_dung_tong_thoi_luong(self):
        """Kep vung lam doan video ngan lai thi phan du phai dai them —
        khong thi ca timeline lech mat may giay."""
        scenes = [{"src": "a.jpg", "dur": 20.0}]
        block = VP.mid_block({"name": "v.mp4", "dur": 15.0}, scenes, 0,
                             window=(5.0, 15.0))
        self.assertAlmostEqual(20.0, sum(r["dur"] for r in block["rows"]),
                               places=2)


class FillRedWithVideoTest(LoopGuard):
    """O do con lai sau moi vong tim thi lap bang VIDEO cua bai.

    Tu 2026-09-05, o khong co anh nao qua duoc cong vision mang co
    `strict_visual` va khong duoc lap bang anh khac cua bai. Nhung de nguyen
    thi `/api/render` tu choi CA bai: do tren bai BYD Dolphin 2026, ba o do
    con lai lam ca job khong ra video nao. Clip da qua cong chu de la tu lieu
    DUNG bai — dat no vao o do la lua chon dung nhat con lai.
    """

    VIDS = [{"name": "a.mp4", "dur": 60.0}, {"name": "b.mp4", "dur": 60.0}]
    DURS = {"a.mp4": 60.0, "b.mp4": 60.0}

    def test_o_do_duoc_lap_va_danh_dau(self):
        rows = [{"src": "anh.jpg", "dur": 4.0},
                {"src": "", "dur": 5.0, "need": True, "strict_visual": True}]
        out, n = VP.fill_red_with_video(rows, self.VIDS, self.DURS)
        self.assertEqual(1, n)
        self.assertIn(out[1]["src"], self.DURS)
        self.assertNotIn("need", out[1])
        self.assertNotIn("strict_visual", out[1])
        self.assertEqual("NEEDS_REVIEW", out[1]["visual_quality"])
        self.assertTrue(out[1]["filled"])
        self.assertTrue(out[1]["from_video"])
        self.no_loop(out, self.DURS)

    def test_khong_dung_lai_cung_mot_giay(self):
        rows = [{"src": "", "dur": 5.0, "need": True} for _ in range(4)]
        out, n = VP.fill_red_with_video(rows, self.VIDS[:1], {"a.mp4": 60.0})
        self.assertEqual(4, n)
        self.assertEqual(4, len({r["in"] for r in out}), "lap lai cung mot doan")
        self.no_loop(out, {"a.mp4": 60.0})

    def test_het_file_thi_quay_ve_dau_chu_khong_vuot(self):
        rows = [{"src": "", "dur": 4.0, "need": True} for _ in range(5)]
        durs = {"a.mp4": 10.0}
        out, n = VP.fill_red_with_video(rows, [{"name": "a.mp4", "dur": 10.0}],
                                        durs)
        self.assertEqual(5, n)
        self.no_loop(out, durs)

    def test_canh_dai_hon_ca_clip_thi_bo_qua(self):
        rows = [{"src": "", "dur": 30.0, "need": True}]
        out, n = VP.fill_red_with_video(rows, [{"name": "a.mp4", "dur": 8.0}],
                                        {"a.mp4": 8.0})
        self.assertEqual(0, n)
        self.assertTrue(out[0]["need"], "o do phai o nguyen, khong duoc lap bua")

    def test_khong_co_clip_thi_khong_dung_gi(self):
        rows = [{"src": "", "dur": 4.0, "need": True}]
        out, n = VP.fill_red_with_video(rows, [], {})
        self.assertEqual(0, n)
        self.assertTrue(out[0]["need"])

    def test_khong_dung_vao_o_da_co_hinh(self):
        rows = [{"src": "anh.jpg", "dur": 4.0, "motion": "zoom_in"}]
        out, n = VP.fill_red_with_video(rows, self.VIDS, self.DURS)
        self.assertEqual(0, n)
        self.assertEqual("anh.jpg", out[0]["src"])

    def test_khong_sua_input(self):
        rows = [{"src": "", "dur": 4.0, "need": True}]
        VP.fill_red_with_video(rows, self.VIDS, self.DURS)
        self.assertTrue(rows[0]["need"])


class ArticleVideoFirstTest(LoopGuard):
    """Video CUA CHINH BAI phai duoc xep cho truoc clip tai ve tu YouTube.

    Do tren bai BYD Dolphin 2026: hai clip YouTube nuot het timeline truoc,
    va video cua chinh bai — clip DUY NHAT da di qua `understand_video`, tuc
    thu duy nhat ta that su biet quay gi — bi bo voi ly do "khong canh nao du
    cho". Xep thu tu chi bang diem tu trung la de no thua vi mot ly do khong
    lien quan gi toi bien tap.
    """

    SEGS = [{"source_start": 0.0, "source_end": 30.0,
             "visual": {"observations": ["xe dien mau bac"]}}]

    def ai(self, payload):
        return lambda _s, _u: payload

    def test_clip_co_segments_duoc_xep_truoc(self):
        vids = [{"name": "youtube.mp4", "dur": 120.0, "alt": "BYD Dolphin 2026"},
                {"name": "cua-bai.mp4", "dur": 120.0}]
        plan = VP.plan_blocks(
            vids, 60.0, scenes_of(12, dur=5.0),
            segments_of=lambda n: self.SEGS if n == "cua-bai.mp4" else None,
            ai=self.ai('[{"name":"youtube.mp4","role":"B"},'
                       ' {"name":"cua-bai.mp4","role":"B"}]'))
        used = [u["name"] for u in plan["used"] if u["role"] == "mid"]
        self.assertTrue(used, "khong clip nao duoc dung")
        self.assertEqual("cua-bai.mp4", used[0])

    def test_video_cua_bai_khong_bi_bo_vi_het_cho(self):
        """Truoc khi sua: hai clip YouTube lay het, clip thu ba bao 'khong
        canh nao du cho' — va clip thu ba do la video cua chinh bai."""
        vids = [{"name": "yt1.mp4", "dur": 120.0},
                {"name": "yt2.mp4", "dur": 120.0},
                {"name": "cua-bai.mp4", "dur": 120.0}]
        plan = VP.plan_blocks(
            vids, 60.0, scenes_of(12, dur=5.0),
            segments_of=lambda n: self.SEGS if n == "cua-bai.mp4" else None,
            ai=self.ai('[{"name":"yt1.mp4","role":"B"},'
                       ' {"name":"yt2.mp4","role":"B"},'
                       ' {"name":"cua-bai.mp4","role":"B"}]'))
        skipped = {s["name"] for s in plan["skipped"]}
        self.assertNotIn("cua-bai.mp4", skipped)


class PriorityLadderTest(LoopGuard):
    """Thang uu tien nguon, dung nhu nguoi dung chot:

    1. Media CUA BAI truoc het. Co ca anh lan video thi video di theo A/B/C,
       anh la D tron vao theo dung cau loi doc.
    2. Video tim NGOAI xep sau. Video cua bai da giu A thi clip ngoai CHI
       duoc lam B — tat tieng, chay trong luc voice doc.
    3. Anh tim ngoai lap not o do con lai.
    """

    def ai(self, payload):
        return lambda _s, _u: payload

    def test_video_cua_bai_gianh_vai_tro_A(self):
        vids = [{"name": "ngoai.mp4", "dur": 60.0},
                {"name": "cua-bai.mp4", "dur": 60.0}]
        plan = VP.plan_blocks(
            vids, 40.0, scenes_of(8, dur=5.0),
            own_of=lambda n: n == "cua-bai.mp4",
            ai=self.ai('[{"name":"ngoai.mp4","role":"A"},'
                       ' {"name":"cua-bai.mp4","role":"A"}]'))
        hook = [u for u in plan["used"] if u["role"] == "hook"]
        self.assertTrue(hook, "khong co hook")
        self.assertEqual("cua-bai.mp4", hook[0]["name"])

    def test_clip_ngoai_khong_lam_doan_duoi_khi_bai_da_giu_hook(self):
        vids = [{"name": "cua-bai.mp4", "dur": 60.0},
                {"name": "ngoai.mp4", "dur": 60.0}]
        plan = VP.plan_blocks(
            vids, 40.0, scenes_of(8, dur=5.0),
            own_of=lambda n: n == "cua-bai.mp4",
            speech_of=lambda n: n == "ngoai.mp4",
            ai=self.ai('[{"name":"cua-bai.mp4","role":"A"},'
                       ' {"name":"ngoai.mp4","role":"C"}]'))
        tails = [u["name"] for u in plan["used"] if u["role"] == "tail"]
        self.assertNotIn("ngoai.mp4", tails)
        why = {s["name"]: s["reason"] for s in plan["skipped"]}
        self.assertIn("ngoai.mp4", why)
        self.assertIn("video cua bai da giu hook", why["ngoai.mp4"])

    def test_clip_ngoai_van_duoc_lam_C_khi_bai_khong_giu_hook(self):
        vids = [{"name": "ngoai.mp4", "dur": 60.0}]
        plan = VP.plan_blocks(
            vids, 40.0, scenes_of(8, dur=5.0),
            own_of=lambda n: False,
            speech_of=lambda n: True,
            ai=self.ai('[{"name":"ngoai.mp4","role":"C"}]'))
        tails = [u["name"] for u in plan["used"] if u["role"] == "tail"]
        self.assertEqual(["ngoai.mp4"], tails)

    def test_vai_tro_B_video_cua_bai_di_truoc(self):
        vids = [{"name": "ngoai.mp4", "dur": 120.0},
                {"name": "cua-bai.mp4", "dur": 120.0}]
        plan = VP.plan_blocks(
            vids, 60.0, scenes_of(12, dur=5.0),
            own_of=lambda n: n == "cua-bai.mp4",
            ai=self.ai('[{"name":"ngoai.mp4","role":"B"},'
                       ' {"name":"cua-bai.mp4","role":"B"}]'))
        mids = [u["name"] for u in plan["used"] if u["role"] == "mid"]
        self.assertEqual("cua-bai.mp4", mids[0])

    def test_anh_van_la_D_va_khong_bi_video_day_het(self):
        """Co ca anh lan video thi anh phai con cho tren timeline."""
        scenes = scenes_of(12, dur=5.0)
        plan = VP.plan_blocks(
            [{"name": "cua-bai.mp4", "dur": 120.0}], 60.0, scenes,
            own_of=lambda n: True,
            ai=self.ai('[{"name":"cua-bai.mp4","role":"B"}]'))
        rows = assemble(plan, scenes)
        self.assertIn(VP.ROLE_IMAGE, [r.get("role") for r in rows])


    def test_tran_45_phan_tram_KHONG_ap_cho_video_cua_bai(self):
        """Voice 69s, video cua bai 51s: tran 45% cat con 31s nen bo tim ket
        luan "thieu 5 canh" va ra mang — du bai da du tu lieu."""
        scenes = scenes_of(3, dur=5.0) + [
            {"src": "", "dur": 5.0, "need": True} for _ in range(11)]
        plan = VP.plan_blocks(
            [{"name": "cua-bai.mp4", "dur": 51.0}], 70.0, scenes,
            own_of=lambda n: True,
            ai=self.ai('[{"name":"cua-bai.mp4","role":"B"}]'))
        mid = [u for u in plan["used"] if u["role"] == "mid"]
        self.assertTrue(mid)
        covered = mid[0]["end"] - mid[0]["start"]
        self.assertGreater(covered, 70.0 * VP.MID_MAX_SHARE + 1,
                           "video cua bai van bi tran 45% chan")

    def test_clip_NGOAI_van_bi_tran_45_phan_tram(self):
        """Khong con o do thi tran 45% van chan — anh giu duoc cho cua chung."""
        scenes = scenes_of(14, dur=5.0)
        plan = VP.plan_blocks(
            [{"name": "ngoai.mp4", "dur": 120.0}], 70.0, scenes,
            own_of=lambda n: False,
            ai=self.ai('[{"name":"ngoai.mp4","role":"B"}]'))
        mid = [u for u in plan["used"] if u["role"] == "mid"]
        covered = mid[0]["end"] - mid[0]["start"]
        self.assertLessEqual(covered, 70.0 * VP.MID_MAX_SHARE + 5.0)


    def test_mot_clip_cua_bai_lam_ca_hook_LAN_b_roll(self):
        """Bai chi co MOT video: loai no sau khi lam hook thi ra "A D D D ...
        D" — hook 9 giay roi 15 canh anh tinh lap lai, du trong kho con 42
        giay hinh dong CUA CHINH BAI."""
        scenes = scenes_of(12, dur=5.0)
        plan = VP.plan_blocks(
            [{"name": "cua-bai.mp4", "dur": 51.0}], 60.0, scenes,
            own_of=lambda n: True,
            ai=self.ai('[{"name":"cua-bai.mp4","role":"A","start":0,"end":9}]'))
        roles = [u["role"] for u in plan["used"]]
        self.assertIn("hook", roles)
        self.assertIn("mid", roles, "clip cua bai chi lam hook roi bien mat")
        self.no_loop(assemble(plan, scenes), {"cua-bai.mp4": 51.0})

    def test_doan_lam_hook_khong_bi_phat_lai_o_giua(self):
        scenes = scenes_of(12, dur=5.0)
        plan = VP.plan_blocks(
            [{"name": "cua-bai.mp4", "dur": 51.0}], 60.0, scenes,
            own_of=lambda n: True,
            ai=self.ai('[{"name":"cua-bai.mp4","role":"A","start":0,"end":9}]'))
        hook = next(u for u in plan["used"] if u["role"] == "hook")
        mid = next(u for u in plan["used"] if u["role"] == "mid")
        self.assertTrue(mid["start"] >= hook["end"] or mid["end"] <= hook["start"],
                        f'doan giua {mid} trung doan hook {hook}')

    def test_clip_da_lam_hook_khong_duoc_lam_ca_doan_duoi(self):
        """Mot bai co dung mot clip ra "A ... C" voi doan duoi 41 giay chay
        SAU khi het loi doc — video 77 giay thanh 119 giay."""
        scenes = scenes_of(12, dur=5.0)
        plan = VP.plan_blocks(
            [{"name": "cua-bai.mp4", "dur": 51.0}], 60.0, scenes,
            own_of=lambda n: True, speech_of=lambda n: True,
            ai=self.ai('[{"name":"cua-bai.mp4","role":"A","start":0,"end":9}]'))
        roles = [u["role"] for u in plan["used"]]
        self.assertIn("hook", roles)
        self.assertNotIn("tail", roles)
        self.assertIn("mid", roles)
        self.assertEqual([], plan["tail"])

    def test_clip_NGOAI_van_chi_duoc_mot_vai_tro(self):
        scenes = scenes_of(12, dur=5.0)
        plan = VP.plan_blocks(
            [{"name": "ngoai.mp4", "dur": 51.0}], 60.0, scenes,
            own_of=lambda n: False,
            ai=self.ai('[{"name":"ngoai.mp4","role":"A","start":0,"end":9}]'))
        self.assertEqual(["hook"], [u["role"] for u in plan["used"]])

    def test_AI_khong_duoc_phu_quyet_video_cua_bai(self):
        """Do tren bai BYD Dolphin 2026: AI bo video 51 giay cua chinh bai voi
        ly do "khong co mo ta noi dung cu the" — trong khi do la clip DUY NHAT
        co `segments` (12 doan, cache doc duoc, schema khop). Ly do sai, va ca
        timeline thanh clip cua nguoi khac."""
        vids = [{"name": "cua-bai.mp4", "dur": 60.0},
                {"name": "ngoai.mp4", "dur": 60.0}]
        plan = VP.plan_blocks(
            vids, 40.0, scenes_of(8, dur=5.0),
            own_of=lambda n: n == "cua-bai.mp4",
            ai=self.ai('[{"name":"cua-bai.mp4","role":"bo",'
                       '  "why":"khong du can cu"},'
                       ' {"name":"ngoai.mp4","role":"B"}]'))
        skipped = {s["name"] for s in plan["skipped"]}
        self.assertNotIn("cua-bai.mp4", skipped)
        used = {u["name"] for u in plan["used"]}
        self.assertIn("cua-bai.mp4", used)

    def test_AI_van_phu_quyet_duoc_clip_ngoai(self):
        vids = [{"name": "ngoai.mp4", "dur": 60.0}]
        plan = VP.plan_blocks(
            vids, 40.0, scenes_of(8, dur=5.0),
            own_of=lambda n: False,
            ai=self.ai('[{"name":"ngoai.mp4","role":"bo","why":"quang cao"}]'))
        why = {s["name"]: s["reason"] for s in plan["skipped"]}
        self.assertIn("ngoai.mp4", why)
        self.assertIn("quang cao", why["ngoai.mp4"])

    def test_video_khong_day_anh_da_khop_ra_khoi_timeline(self):
        """Anh da duoc ghep vao dung cau loi doc cua no; clip phai lay O DO
        truoc. Truoc khi sua: hai clip phu tron 14/14 canh, nam tam anh vua
        tim dung theo tung canh khong len hinh lay mot giay."""
        scenes = [{"src": "anh%02d.jpg" % i, "dur": 5.0} for i in range(4)]
        scenes += [{"src": "", "dur": 5.0, "need": True} for _ in range(4)]
        block = VP.mid_block({"name": "v.mp4", "dur": 60.0}, scenes, 0)
        self.assertIsNotNone(block)
        self.assertGreaterEqual(block["at"], 4,
                                "clip lay vao day canh da co anh")

    def test_het_o_do_thi_van_lay_day_dai_nhat(self):
        """Khong con o do thi luat cu (bam cau loi doc / day dai nhat) van
        chay — khong duoc vi uu tien o do ma tu choi dat clip."""
        scenes = [{"src": "anh%02d.jpg" % i, "dur": 5.0} for i in range(8)]
        block = VP.mid_block({"name": "v.mp4", "dur": 60.0}, scenes, 0)
        self.assertIsNotNone(block)



if __name__ == "__main__":
    unittest.main(verbosity=2)
