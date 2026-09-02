#!/usr/bin/env python3
"""Test heuristic của logo_check mà không cần swiftc/ảnh thật:
monkeypatch `ocr_lines` trả về dòng OCR giả, kiểm tra verdict."""

import sys
import unittest
from pathlib import Path

FILES = Path(__file__).resolve().parents[1]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(FILES / _r))
import logo_check as LC


class TestLogoCheck(unittest.TestCase):
    def setUp(self):
        self._orig = LC.ocr_lines

    def tearDown(self):
        LC.ocr_lines = self._orig

    def test_clean_storefront_ok(self):
        # Biển hiệu cửa hàng có chữ nhưng không phải logo trang báo.
        LC.ocr_lines = lambda p: [
            {"text": "PHÚC LONG HOÀN KIẾM xin chào !", "conf": 0.9,
             "x": 0.1, "y": 0.8, "w": 0.6, "h": 0.05},
        ]
        v = LC.verdict("fake.jpg")
        self.assertEqual(v["verdict"], "ok")

    def test_business_insider_logo_suspect(self):
        # Đúng dạng lỗi thực tế: VIETNAM / BUSINESS INSIDER / MẠNG XÃ HỘI
        LC.ocr_lines = lambda p: [
            {"text": "VIETNAM", "conf": 0.9, "x": 0.3, "y": 0.5,
             "w": 0.4, "h": 0.08},
            {"text": "BUSINESS INSIDER", "conf": 0.9, "x": 0.2, "y": 0.4,
             "w": 0.6, "h": 0.08},
            {"text": "MẠNG XÃ HỘI", "conf": 0.9, "x": 0.25, "y": 0.3,
             "w": 0.5, "h": 0.08},
        ]
        v = LC.verdict("fake.jpg")
        self.assertEqual(v["verdict"], "suspect")
        self.assertGreaterEqual(v["score"], LC.SUSPECT)

    def test_small_word_ok(self):
        # Chữ nhỏ, lệch góc — không phải logo, không đủ điểm.
        LC.ocr_lines = lambda p: [
            {"text": "news", "conf": 0.9, "x": 0.05, "y": 0.4,
             "w": 0.1, "h": 0.02},
        ]
        v = LC.verdict("fake.jpg")
        self.assertEqual(v["verdict"], "ok")

    def test_allow_terms_ignore_source_logo(self):
        # Logo của chính nguồn bài (kenh14) được phép -> không chặn.
        LC.ocr_lines = lambda p: [
            {"text": "KENH14.VN", "conf": 0.9, "x": 0.1, "y": 0.9,
             "w": 0.3, "h": 0.05},
        ]
        v = LC.verdict("fake.jpg", allow_terms=["kenh14"])
        self.assertEqual(v["verdict"], "ok")

    def test_ocr_failure_is_ok(self):
        # Thiếu swiftc / OCR lỗi -> không chặn nhập bài.
        LC.ocr_lines = lambda p: None
        v = LC.verdict("fake.jpg")
        self.assertEqual(v["verdict"], "ok")


if __name__ == "__main__":
    unittest.main()
