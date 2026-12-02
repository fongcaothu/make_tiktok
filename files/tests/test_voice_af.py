#!/usr/bin/env python3
"""Hau ky rieng tung giong: giong nao duoc filter nao, va khong lan sang nhau."""

import sys
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
import webui  # noqa: E402


class VoiceAfTest(unittest.TestCase):
    def test_ngan_keeps_bright_chain(self):
        self.assertEqual(webui.BRIGHT_AF, webui.voice_af("Ngạn"))

    def test_high_clear_female_gets_own_chain(self):
        af = webui.voice_af("Giọng nữ thánh thót")
        self.assertEqual(webui.HIGH_CLEAR_AF, af)
        # BRIGHT_AF day dai xi cua giong nay len 5.1 dB — khong duoc dung lai.
        self.assertNotIn("aexciter", af)
        # x1.09 nghe "tre con" vi asetrate doi ca formant; giu o x1.04.
        self.assertIn("asetrate=48000*1.04", af)
        self.assertIn("atempo=1/1.04", af)
        self.assertIn("highshelf=f=6500:g=4", af)

    def test_vivibe_shares_high_clear_chain(self):
        self.assertEqual(webui.HIGH_CLEAR_AF, webui.voice_af("Vivibe"))

    def test_nfd_name_still_matches(self):
        nfd = unicodedata.normalize("NFD", "Giọng nữ thánh thót")
        self.assertEqual(webui.HIGH_CLEAR_AF, webui.voice_af(nfd))

    def test_shared_table_is_standalone(self):
        """Video Audio nap voice_tone.py bang duong dan, khong qua webui."""
        import importlib.util
        path = Path(__file__).resolve().parents[1] / "web" / "voice_tone.py"
        spec = importlib.util.spec_from_file_location("vt_standalone", path)
        vt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vt)
        self.assertEqual(webui.HIGH_CLEAR_AF, vt.voice_af("Giọng nữ thánh thót"))
        pitch, eq = vt.tone("Giọng nữ thánh thót")
        self.assertEqual(1.04, pitch)
        self.assertNotIn("asetrate", eq)   # Video Audio tu nang cao do
        self.assertEqual((1.0, ""), vt.tone("Nam Thanh"))

    def test_other_voices_untouched(self):
        for v in ("Nam Thanh", "Giọng nữ trong", "", None):
            self.assertEqual("", webui.voice_af(v))


if __name__ == "__main__":
    unittest.main()
