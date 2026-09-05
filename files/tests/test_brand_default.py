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


if __name__ == "__main__":
    unittest.main(verbosity=2)
