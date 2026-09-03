#!/usr/bin/env python3
"""Chot provider Gemini va cac lop an toan du kien khi viet lai."""

import importlib.util
import io
import json
import subprocess
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "webui_local_ai_tests", ROOT / "files" / "web" / "webui.py")
WEBUI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WEBUI)
WEBUI.REWRITE_AI = {
    "provider": "gemini",
    "gemini_key": "AIza-test",
    "gemini_model": WEBUI.GEMINI_MODEL,
}


class TestLocalAI(unittest.TestCase):
    def test_trang_thai_gemini_khong_phu_thuoc_model_local(self):
        self.assertEqual(WEBUI.ai_status()["provider"], "gemini")
        self.assertEqual(WEBUI.ai_status()["model"], "gemini-3.6-flash")

    def test_khoi_phuc_dung_cach_viet_don_vi(self):
        source = "Ngap 30 cm tu 6h30."
        self.assertEqual(
            WEBUI.restore_attached_numbers("Ngap 30cm tu 6h30.", source),
            source)

    def test_prompt_bat_tai_cau_truc_va_giu_danh_dau_video(self):
        prompt = WEBUI.REWRITE_SYS
        self.assertIn("Đổi cấu trúc câu và thứ tự trình bày", prompt)
        self.assertIn("không phải chép lại hoặc chỉ thay vài từ", prompt)
        self.assertNotIn("Giữ nguyên văn phong và các từ còn lại", prompt)
        self.assertIn("BỌC TRONG DẤU NGOẶC VUÔNG [ ]", prompt)
        self.assertIn("Bỏ hai dấu ngoặc đi phải ra", prompt)

    def test_chan_ban_lam_doi_chu_so(self):
        source = "Gia 5.000 ty dong, tang 15%."
        with patch.object(WEBUI, "ai_status", return_value={"ready": True}), \
             patch.object(WEBUI, "_gemini_call",
                          return_value="Gia 6.000 ty dong, tang 15%."):
            with self.assertRaisesRegex(RuntimeError, "doi chu so"):
                WEBUI.ai_rewrite(source)

    def test_tom_tat_duoc_phep_bo_chi_tiet_co_chu_so(self):
        source = "Luc 14h30 co 2 ngoi nha bi anh huong trong ngay 29/8."
        shorter = "Luc 14h30, su co anh huong 2 ngoi nha."
        with patch.object(WEBUI, "ai_status", return_value={"ready": True}), \
             patch.object(WEBUI, "_gemini_call", return_value=shorter):
            self.assertEqual(WEBUI.ai_rewrite(source), shorter)

    def test_nhac_lai_so_da_co_nhieu_lan_khong_phai_bia(self):
        """Bia so = so KHONG HE co trong goc, khong phai "dung nhieu lan hon".

        Ban cu tru Counter nen so sanh SO LAN, va no da giet mot bai that:
        bai kenh14 vu an Dong Nai co "2" dung mot lan ("mo cua tang 2"), ban
        viet lai dung "2" ba lan ("2 nguoi con") — khong them du kien nao — va
        bi tu choi voi "them so 2". Job hong, khong co video.
        """
        source = ("Nghi pham treo qua mai nha ben canh roi mo cua tang 2 de "
                  "dot nhap vao ben trong ngoi nha dang khoa cua. Nan nhan gom "
                  "mot phu nu va cac con nho dang ngu trong phong; ca gia dinh "
                  "duoc dua di cap cuu ngay trong dem hom do.")
        rewrite = ("Nghi pham mo cua tang 2 vao nha. Nguoi me cung 2 con tu "
                   "vong, 2 con duoc cap cuu nhung khong qua khoi.")
        with patch.object(WEBUI, "ai_status", return_value={"ready": True}), \
             patch.object(WEBUI, "_gemini_call", return_value=rewrite):
            out = WEBUI.ai_rewrite(source)
        # Ham tu boc them dau [ ] khi model quen — so sanh phan chu, khong so
        # sanh ca dau danh dau.
        self.assertEqual(rewrite, WEBUI.split_marks(out)[0])

    def test_van_chan_con_so_hoan_toan_moi(self):
        """Cong loc chinh phai con nguyen: so khong co trong goc = bia."""
        source = "Vu tai nan xay ra luc 14h30."
        rewrite = "Vu tai nan luc 14h30 lam 7 nguoi bi thuong."
        with patch.object(WEBUI, "ai_status", return_value={"ready": True}), \
             patch.object(WEBUI, "_gemini_call", return_value=rewrite):
            with self.assertRaisesRegex(RuntimeError, "them.*so"):
                WEBUI.ai_rewrite(source)

    def test_chan_ban_dai_hon_ban_goc(self):
        source = "Mua lon gay ngap 30 cm."
        longer = "Mua lon gay ngap 30 cm va them rat nhieu noi dung khong co."
        with patch.object(WEBUI, "ai_status", return_value={"ready": True}), \
             patch.object(WEBUI, "_gemini_call", return_value=longer):
            with self.assertRaisesRegex(RuntimeError, "dai hon"):
                WEBUI.ai_rewrite(source)

    def test_bai_thuong_duoc_gui_ngan_sach_ky_tu_cu_the(self):
        source = "Mot noi dung tin tuc du dai de model viet lai. " * 10
        seen = {}

        def fake(_system, user, *_args, **_kwargs):
            seen["user"] = user
            return "Ban viet gon."

        with patch.object(WEBUI, "ai_status", return_value={"ready": True}), \
             patch.object(WEBUI, "_gemini_call", side_effect=fake):
            WEBUI.ai_rewrite(source)
        self.assertIn(f"khoang {int(len(source) * .8)} ky tu", seen["user"])
        self.assertIn(f"khong vuot qua {len(source)} ky tu", seen["user"])
        self.assertGreater(seen["user"].find("CHOT DAU RA BAT BUOC"),
                           seen["user"].find("Noi dung goc"))
        self.assertIn("bat buoc boc 2-3 cum quan trong", seen["user"])

    def test_gemini_429_backoff_10_20_40_roi_thanh_cong(self):
        def limited():
            return urllib.error.HTTPError(
                "https://gemini.invalid", 429, "rate limited", {},
                io.BytesIO(json.dumps({"error": {
                    "code": 429, "status": "RESOURCE_EXHAUSTED",
                    "message": "quota exceeded"}}).encode()))

        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                self.close()

        ok = Response(json.dumps({"candidates": [{"content": {
            "parts": [{"text": "Da viet xong"}]},
            "finishReason": "STOP"}]}).encode())
        WEBUI._GEMINI_LAST_FINISHED = 0.0
        with patch.object(WEBUI.urllib.request, "urlopen",
                          side_effect=[limited(), limited(), limited(), ok]) as call, \
             patch.object(WEBUI.time, "sleep") as sleep, \
             patch.object(WEBUI.time, "monotonic", return_value=100.0):
            out = WEBUI._gemini_call("system", "user")
        self.assertEqual(out, "Da viet xong")
        self.assertEqual(call.call_count, 4)
        self.assertEqual([x.args[0] for x in sleep.call_args_list],
                         [10.0, 20.0, 40.0])

    def test_gemini_429_chuyen_sang_key_2(self):
        limited = urllib.error.HTTPError(
            "https://gemini.invalid", 429, "rate limited", {},
            io.BytesIO(b'{"error":{"message":"quota exceeded"}}'))

        class Response(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *_args): self.close()

        ok = Response(b'{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}')
        old = dict(WEBUI.REWRITE_AI)
        WEBUI.REWRITE_AI["gemini_fallback_keys"] = ["AIza-secondary-test-key-123456789"]
        WEBUI._GEMINI_LAST_FINISHED = 0.0
        try:
            with patch.object(WEBUI.urllib.request, "urlopen",
                              side_effect=[limited, ok]) as call, \
                 patch.object(WEBUI.time, "sleep"), \
                 patch.object(WEBUI.time, "monotonic", return_value=100.0):
                self.assertEqual(WEBUI._gemini_call("system", "user"), "ok")
            first = call.call_args_list[0].args[0].full_url
            second = call.call_args_list[1].args[0].full_url
            self.assertNotEqual(first, second)
            self.assertIn("secondary-test-key", second)
        finally:
            WEBUI.REWRITE_AI = old
    def test_hermes_rewrite_dung_openai_codex_subscription(self):
        old = dict(WEBUI.REWRITE_AI)
        WEBUI.REWRITE_AI = {
            "provider": "hermes",
            "hermes_bin": "/fake/hermes",
            "hermes_provider": "openai-codex",
            "hermes_model": "gpt-5.6-luna",
        }
        seen = {}

        def fake_run(argv, **kwargs):
            seen["argv"] = argv
            seen["prompt"] = Path(argv[argv.index("--query-file") + 1]).read_text(
                encoding="utf-8")
            seen["kwargs"] = kwargs
            return subprocess.CompletedProcess(argv, 0, "Bản viết lại", "")

        try:
            with patch.object(WEBUI.subprocess, "run", side_effect=fake_run):
                self.assertEqual(
                    WEBUI._hermes_call("SYSTEM", "Dữ liệu bài báo"),
                    "Bản viết lại")
            self.assertEqual(seen["argv"][:2], ["/fake/hermes", "chat"])
            self.assertIn("--provider", seen["argv"])
            self.assertEqual(
                seen["argv"][seen["argv"].index("--provider") + 1],
                "openai-codex")
            self.assertIn("--query-file", seen["argv"])
            self.assertIn("--max-turns", seen["argv"])
            self.assertIn("SYSTEM", seen["prompt"])
            self.assertIn("Dữ liệu bài báo", seen["prompt"])
            self.assertEqual(seen["kwargs"]["timeout"], WEBUI.HERMES_REWRITE_TIMEOUT)
        finally:
            WEBUI.REWRITE_AI = old

    def test_ai_status_reports_hermes_provider(self):
        old = dict(WEBUI.REWRITE_AI)
        WEBUI.REWRITE_AI = {
            "provider": "hermes",
            "hermes_bin": "/fake/hermes",
            "hermes_provider": "openai-codex",
            "hermes_model": "gpt-5.6-luna",
        }
        try:
            status = WEBUI.ai_status()
            self.assertTrue(status["ready"])
            self.assertEqual(status["provider"], "hermes/openai-codex")
            self.assertEqual(status["model"], "gpt-5.6-luna")
        finally:
            WEBUI.REWRITE_AI = old
    def test_ai_rewrite_routes_script_to_hermes(self):
        old = dict(WEBUI.REWRITE_AI)
        WEBUI.REWRITE_AI = {
            "provider": "hermes",
            "hermes_bin": "/fake/hermes",
            "hermes_provider": "openai-codex",
            "hermes_model": "gpt-5.6-luna",
        }
        try:
            with patch.object(WEBUI, "_hermes_call",
                              return_value="Mưa lớn gây ngập.") as call:
                out = WEBUI.ai_rewrite("Mưa lớn gây ngập tại nhiều tuyến phố.")
            self.assertEqual(out, "Mưa lớn gây ngập.")
            self.assertTrue(call.called)
        finally:
            WEBUI.REWRITE_AI = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
