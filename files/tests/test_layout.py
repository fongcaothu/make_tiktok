"""Bo cuc repo: file dung vai tro, va moi duong dan tai nguyen phai co that.

Hai lop lo hong ma bai kiem nay bit:

1. **Duong dan trôi sau khi xep lai thu muc.** Cac hang so kieu
   `Path(__file__).parent / "x.py"` khong bao gio bao loi luc import — chung
   chi hong luc chay dung tinh nang do. `hook.ready` / `cutout.ready` tren
   `/api/init` co the van `true` trong khi mot script khac da lech cho.

2. **File tai nguyen bien mat ma khong ai biet.** `files/engine/fx/dog.png`
   da tung bi xoa khoi dia trong khi git van theo doi no; khong co gi bao cho
   toi luc mot the chu dung preset `card` duoc render.
"""
import importlib.util
import sys
import unittest
from pathlib import Path

FILES = Path(__file__).resolve().parents[1]
ROOT = FILES.parent
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(FILES / _r))

SPEC = importlib.util.spec_from_file_location(
    "webui_layout_tests", FILES / "web" / "webui.py")
W = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(W)


class RoleLayoutTest(unittest.TestCase):
    """Moi module nam dung thu muc vai tro cua no."""

    EXPECT = {
        # voice_tone.py: bang hau ky giong, repo Video Audio nap theo duong dan
        # nay — doi ten/di chuyen thi sua ca engine/tts.py ben do.
        "web": {"webui.py", "cloudflare_auth_proxy.py", "voice_tone.py"},
        "engine": {"make_tiktok.py", "tpl_render.py", "text_render.py",
                   "make_bg.py", "vieneu_tts.py"},
        "ingest": {"article.py", "facebook_import.py", "video_understand.py",
                   "media_match.py"},
        # Telegram: Hermes telebot la duong DUY NHAT, va no song ben ngoai
        # repo (goi vao qua `bin/make-tiktok-api`). Bot/worker Telegram rieng
        # da bi bo — dung them file nao o day cho Telegram nua.
        "automation": {"source_finder.py", "source_find_worker.py",
                       "visual_planner.py", "tiktok_publisher.py",
                       "scene_sourcer.py", "video_planner.py",
                       "capcut_export.py", "logo_check.py",
                       "image_relevance.py"},
    }

    def test_every_module_sits_in_its_role_folder(self):
        for role, names in self.EXPECT.items():
            got = {p.name for p in (FILES / role).glob("*.py")}
            self.assertEqual(names, got, f"thu muc {role}/ lech")

    def test_no_python_module_left_loose_in_files(self):
        """`files/` chi con thu muc vai tro — khong con file .py nam roi."""
        self.assertEqual([], sorted(p.name for p in FILES.glob("*.py")))


class ResourcePathTest(unittest.TestCase):
    """Moi hang so tro toi mot file/thu muc deu phai ton tai that."""

    def test_engine_scripts_exist(self):
        for name in ("TPL_SCRIPT", "TEXT_SCRIPT", "VIENEU_RUNNER",
                     "CUTOUT_SWIFT"):
            p = Path(getattr(W, name))
            self.assertTrue(p.is_file(), f"{name} -> {p}")

    def test_static_dir_has_the_frontend(self):
        self.assertTrue((Path(W.STATIC_DIR) / "app.js").is_file())
        self.assertTrue((Path(W.STATIC_DIR) / "app.css").is_file())

    def test_repo_root_points_at_the_repo(self):
        self.assertTrue((Path(W.REPO_ROOT) / "AGENTS.md").is_file(),
                        f"REPO_ROOT lech: {W.REPO_ROOT}")

    def test_default_engine_script_exists(self):
        self.assertTrue((FILES / "engine" / "make_tiktok.py").is_file())

    def test_preset_icons_are_on_disk(self):
        """`files/engine/fx/` cap icon cho preset the chu — Pillow khong doc
        SVG nen day la PNG dung san, mat la preset `card` render hong."""
        fx = FILES / "engine" / "fx"
        self.assertTrue(fx.is_dir(), f"thieu {fx}")
        self.assertTrue(list(fx.glob("*.png")), "khong con icon nao trong fx/")

    def test_templates_are_reachable_from_engine(self):
        import text_render, tpl_render
        for mod in (text_render, tpl_render):
            self.assertTrue((Path(mod.ROOT) / "templates").is_dir(),
                            f"{mod.__name__}.ROOT lech: {mod.ROOT}")


class DocsLayoutTest(unittest.TestCase):
    """CLAUDE.md la MUC LUC, khong phai noi chua het tai lieu.

    No duoc nap vao context moi phien; de nguyen 335 KB la moi lan mo phien
    deu tra tien cho ca quyen sach.
    """

    def test_claude_md_stays_small(self):
        kb = (ROOT / "CLAUDE.md").stat().st_size / 1024
        self.assertLess(kb, 40, f"CLAUDE.md phinh lai: {kb:.0f} KB")

    def test_docs_tree_exists(self):
        for role in ("system", "engine", "webui", "automation"):
            d = ROOT / "docs" / role
            self.assertTrue(d.is_dir() and list(d.glob("*.md")), f"thieu {d}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
