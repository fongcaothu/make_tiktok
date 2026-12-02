"""Bo nhan dien mac dinh cua kenh: Gear1news, cho CA BA duong.

Ba duong dung video deu tu dat hook + vach nguon, va truoc 2026-09-05 moi
duong cam mot chuoi "khongsocho" rieng:

    lay tin tren ban dung   /api/article-timeline -> app.js -> /api/hook
    tu dong qua web UI      queue_import_url()
    tu dong qua Telegram    bin/make-tiktok-api build-url -> cung ham do

Sua mot cho ma quen hai cho kia thi khong co gi keu len — video van ra, chi la
ra sai bo. Test nay giu dung mot dieu: moi duong deu di qua HOOK_BO/DEFAULT_BO,
va id mau CU trong `_plan.json` da luu van chay chu khong vo.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(ROOT / "files" / _r))
import webui  # noqa: E402

BO = "Gear1news"


class BrandConstantsTest(unittest.TestCase):
    def test_hook_and_nguon_default_to_gear1news(self):
        self.assertEqual(webui.HOOK_BO, BO)
        self.assertEqual(webui.DEFAULT_BO, BO)

    def test_the_set_carries_both_layers(self):
        spec = webui.nguon_specs().get(BO)
        self.assertIsNotNone(spec, f"thieu templates/{BO}/spec.json")
        for part in ("hook", "nguon"):
            self.assertIn(part, spec, f"{BO} thieu phan {part}")
        d = ROOT / "templates" / BO
        self.assertTrue((d / spec["hook"]["background"]).is_file())
        self.assertTrue((d / spec["nguon"]["logo"]["file"]).is_file())

    def test_only_one_hook_template_is_offered(self):
        ids = [t["id"] for t in webui.hook_templates()]
        self.assertEqual(ids, [f"{BO}:"])

    def test_old_plans_still_resolve(self):
        """`_plan.json` luu tu truoc mang id cu — doc lai phai ra bo moi."""
        for old in ("", "khongsocho:", "dieucay:news", "news", "linh tinh"):
            self.assertEqual(webui.split_tpl(old), (BO, ""), old)

    def test_server_says_which_set_is_default(self):
        """app.js phai HOI server, khong duoc doan bang bo dau danh sach."""
        self.assertEqual(webui.nguon_status().get("default"), BO)
        js = (ROOT / "files" / "web" / "static" / "app.js").read_text(
            encoding="utf-8")
        self.assertIn("d.nguon.default", js)
        self.assertNotIn("'khongsocho'", js)


class NoStrayTemplateNamesTest(unittest.TestCase):
    def test_no_path_hardcodes_a_set_name(self):
        """Ba duong o tren khong duoc cam ten bo vao code nua."""
        src = (ROOT / "files" / "web" / "webui.py").read_text(encoding="utf-8")
        code = [ln for ln in src.splitlines()
                if not ln.lstrip().startswith("#")]
        bad = [ln.strip() for ln in code
               if re.search(r'"(khongsocho|dieucay)"', ln)]
        self.assertEqual(bad, [], "ten bo con cam trong code: %s" % bad)


class RenderTest(unittest.TestCase):
    """Ve that hai lop phu — chi chay khi may co Pillow."""

    def setUp(self):
        if not webui.PILLOW_PY:
            webui.PILLOW_PY = webui.find_pillow_python()
        if not webui.PILLOW_PY:
            self.skipTest("khong co python nao co Pillow")

    def ink(self, data):
        """Khung chu nhat co net ve cua mot PNG RGBA."""
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "a.png"
            f.write_bytes(data)
            r = subprocess.run(
                [str(webui.PILLOW_PY), "-c",
                 "from PIL import Image;import sys;"
                 "print(Image.open(sys.argv[1]).convert('RGBA')"
                 ".getchannel('A').getbbox())", str(f)],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return eval(r.stdout.strip())          # noqa: S307 - tuple cua PIL

    def test_hook_comes_from_gear1news_whatever_the_old_id_was(self):
        box = webui.nguon_specs()[BO]["hook"]["title"]
        for old in ("", "khongsocho:", "dieucay:news"):
            x0, y0, x1, y1 = self.ink(webui.render_hook_png("Tin thu nghiem", old))
            # nen cua bo nay trong suot hoan toan o nua tren -> net dau tien
            # phai bat dau o khoi nen, khong phai o dinh khung
            self.assertEqual((x0, x1), (0, 1080), old)
            self.assertGreater(y0, 800, old)
            self.assertLessEqual(y1, 1920, old)
            self.assertGreaterEqual(box["y"], y0)

    def test_nguon_is_text_plus_logo_on_a_bare_canvas(self):
        spec = webui.nguon_specs()[BO]["nguon"]
        x0, y0, x1, y1 = self.ink(webui.render_nguon_png("vietnamnet"))
        # khong co file nen -> chi con chu (le trai 78) va logo (mep phai 1002)
        self.assertLess(abs(x0 - spec["credit"]["x"]), 6)
        self.assertEqual(y0, spec["logo"]["y"])
        self.assertLess(x1, 1080)
        self.assertLess(y1, 400)

    def test_the_folder_written_for_a_job_gets_that_set(self):
        """make_hook/make_nguon la cua chung ca ba duong — go den day la du."""
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            h, _ = webui.make_hook(folder, "Tin thu nghiem", "khongsocho:")
            n, _ = webui.make_nguon(folder, "vietnamnet")
            self.assertEqual(h.read_bytes(),
                             webui.render_hook_png("Tin thu nghiem", f"{BO}:"))
            self.assertEqual(n.read_bytes(),
                             webui.render_nguon_png("vietnamnet", BO))


class OpenShotTest(unittest.TestCase):
    """Canh mo dau ngoi vao dai chuyen sac cua the hook.

    Hai rang buoc cua yeu cau, do bang so chu khong nhin bang mat:
    mep DUOI cua anh phai roi trong dai gradient, va anh phai con TRAN ra hai
    ben du de mot cu lia/phong khong lo vien blur.
    """

    def setUp(self):
        if getattr(webui, "ENGINE", None) is None:
            webui.ENGINE = webui.load_engine(
                ROOT / "files" / "engine" / "make_tiktok.py")
        self.py = webui.PILLOW_PY or webui.find_pillow_python()
        if not self.py:
            self.skipTest("khong co python nao co Pillow")
        self.dir = Path(tempfile.mkdtemp())

    def img(self, name, w, h):
        subprocess.run(
            [str(self.py), "-c",
             "from PIL import Image;import sys;"
             "Image.new('RGB',(int(sys.argv[2]),int(sys.argv[3])),"
             "(20,80,160)).save(sys.argv[1])", str(self.dir / name),
             str(w), str(h)], check=True, capture_output=True)
        return name

    def shot(self, name, w, h, motion="pan_lr"):
        src = self.img(name, w, h)
        return webui.automation_open_shot(
            self.dir, [{"src": src, "dur": 4.0, "motion": motion},
                       {"src": src, "dur": 4.0, "motion": "zoom_in"}])

    def test_the_template_declares_its_gradient(self):
        self.assertIsNotNone(webui.hook_gradient(),
                             "spec.json thieu hook.gradient")

    def test_landscape_bottom_edge_lands_inside_the_gradient(self):
        top, bot = webui.hook_gradient()
        W = webui.ENGINE.W
        for name, w, h in (("a.jpg", 1920, 1080), ("b.jpg", 1800, 1200),
                           ("c.jpg", 1600, 1200), ("d.jpg", 1440, 1200)):
            row = self.shot(name, w, h)[0]
            self.assertEqual(row["align"], "top", name)
            edge = W * (row["scale"] / 100) / (w / h)
            self.assertGreater(edge, top, f"{name}: mep duoi tren dai gradient")
            self.assertLess(edge, bot, f"{name}: mep duoi duoi dai gradient")

    def test_it_stays_wide_enough_to_animate(self):
        for name, w, h in (("a.jpg", 1920, 1080), ("d.jpg", 1440, 1200)):
            row = self.shot(name, w, h)[0]
            self.assertGreaterEqual(row["scale"] / 100, 1 + webui.OPEN_ZOOM,
                                    f"{name}: khong du be ngang de lia")

    def test_a_pan_is_traded_for_a_motion_that_reads_align_and_scale(self):
        """`pan_*` cat kin khung nen bo qua align/scale — de lai la vut ca hai."""
        row = self.shot("a.jpg", 1920, 1080, motion="pan_lr")[0]
        self.assertIn(row["motion"], webui.ENGINE.USES_FIT)
        self.assertNotEqual(row["motion"], "still")

    def test_only_the_first_scene_moves(self):
        rows = self.shot("a.jpg", 1920, 1080)
        self.assertNotIn("align", rows[1])
        self.assertNotIn("scale", rows[1])

    def vid(self, name, w, h):
        """Mot mp4 that, mau dac — chi can dung kich thuoc de `dims_of()` doc."""
        p = self.dir / name
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i", f"color=c=navy:s={w}x{h}:d=1",
             "-pix_fmt", "yuv420p", str(p)], check=True, capture_output=True)
        return name

    def test_a_landscape_video_is_seated_just_like_an_image(self):
        """Duong cat o mep duoi la HINH HOC, khong phai chuyen dong.

        Truoc 2026-09-05 video bi bo qua o buoc nay voi ly do "no da co chuyen
        dong cua chinh no" — nhung mot khung 16:9 dat giua khung 9:16 thi mep
        duoi nam tro giua vung trong suot cua the hook, video hay anh deu the.
        """
        if not shutil.which("ffmpeg"):
            self.skipTest("khong co ffmpeg")
        top, bot = webui.hook_gradient()
        src = self.vid("v.mp4", 1920, 1080)
        row = webui.automation_open_shot(
            self.dir, [{"src": src, "dur": 4.0, "motion": "still"}])[0]
        self.assertEqual(row["align"], "top")
        edge = webui.ENGINE.W * (row["scale"] / 100) / (1920 / 1080)
        self.assertGreater(edge, top)
        self.assertLess(edge, bot)

    def test_a_video_keeps_its_own_still_motion(self):
        """`still` cua video = "phat clip, khong them cu may" — va no da nam
        trong USES_FIT nen align/scale van an."""
        if not shutil.which("ffmpeg"):
            self.skipTest("khong co ffmpeg")
        src = self.vid("v2.mp4", 1920, 1080)
        row = webui.automation_open_shot(
            self.dir, [{"src": src, "dur": 4.0, "motion": "still"}])[0]
        self.assertEqual(row["motion"], "still")
        self.assertIn("still", webui.ENGINE.USES_FIT)

    def test_a_portrait_video_is_left_alone(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("khong co ffmpeg")
        src = self.vid("v3.mp4", 1080, 1440)
        row = webui.automation_open_shot(
            self.dir, [{"src": src, "dur": 4.0, "motion": "still"}])[0]
        self.assertNotIn("scale", row)

    def test_portrait_square_and_tiny_are_left_alone(self):
        for name, w, h in (("p.jpg", 1080, 1440), ("s.jpg", 1200, 1200),
                           ("t.jpg", 640, 360)):
            row = self.shot(name, w, h)[0]
            self.assertNotIn("scale", row, name)
            self.assertEqual(row["motion"], "pan_lr", name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
