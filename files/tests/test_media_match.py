#!/usr/bin/env python3
import sys
import json
import tempfile
import unittest
from pathlib import Path

FILES = Path(__file__).resolve().parents[1]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(FILES / _r))
import media_match as MM


class TestMediaMatch(unittest.TestCase):
    def test_same_video_selects_semantic_second_half(self):
        units = [{"at": 0, "dur": 4, "text": "Bitcoin tang gia"},
                 {"at": 4, "dur": 4, "text": "Nha dau tu Defi"}]
        assets = [{"name": "news.mp4", "kind": "video", "segments": [
            {"source_start": 0, "source_end": 8, "transcript": "Bitcoin tang gia", "confidence": 1},
            {"source_start": 8, "source_end": 16, "transcript": "Nha dau tu Defi", "confidence": 1},
        ]}]
        got, stat = MM.assign(units, assets)
        self.assertEqual([x["src"] for x in got], ["news.mp4", "news.mp4"])
        self.assertEqual([x["in"] for x in got], [0.0, 8.0])
        self.assertEqual(stat["auto_pass"], 2)

    def test_short_segment_is_hard_rejected(self):
        got, _ = MM.assign([{"dur": 5, "text": "bitcoin"}], [{
            "name": "short.mp4", "kind": "video", "segments": [
                {"source_start": 0, "source_end": 2, "transcript": "bitcoin", "confidence": 1}
            ]}])
        self.assertEqual(got[0]["quality"], "FAIL_SAFE")
        self.assertTrue(got[0]["need"])
        self.assertEqual(got[0]["src"], "")

    def test_weak_evidence_uses_existing_need_contract(self):
        got, _ = MM.assign([{"dur": 3, "text": "thi truong"}], [{
            "name": "x.mp4", "kind": "video", "segments": [
                {"source_start": 2, "source_end": 8, "visual": "con meo", "confidence": 0}
            ]}])
        self.assertEqual(got[0]["quality"], "FAIL_SAFE")
        self.assertEqual(got[0]["need"], True)

    def test_image_is_valid_for_any_scene_duration(self):
        got, _ = MM.assign([{"dur": 9, "text": "Bitcoin"}], [
            {"name": "bitcoin.jpg", "kind": "image", "alt": "Bitcoin"}])
        self.assertEqual(got[0]["src"], "bitcoin.jpg")
        self.assertEqual(got[0]["in"], 0.0)

    def test_cache_must_match_file_sha(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            video = root / "news.mp4"
            video.write_bytes(b"video-v1")
            sha = MM.VU.sha16(video)
            (root / "_media").mkdir()
            cache = {"schema": MM.CACHE_SCHEMA, "video_sha256": sha,
                     "segments": [{"source_start": 5, "source_end": 12}]}
            (root / "_media" / f"{sha}.json").write_text(json.dumps(cache))
            assets, count = MM.load_asset_cache(root, [
                {"name": "news.mp4", "kind": "video", "dur": 20}])
            self.assertEqual(count, 1)
            self.assertEqual(assets[0]["segments"][0]["source_start"], 5)
            video.write_bytes(b"video-v2")
            assets, count = MM.load_asset_cache(root, [
                {"name": "news.mp4", "kind": "video", "dur": 20}])
            self.assertEqual(count, 0)
            self.assertEqual(assets[0]["segments"][0]["source_start"], 0.0)

    def test_visual_lists_are_searchable_evidence(self):
        segment = {"visual": {"observations": ["đất đá vùi lấp đường"],
                              "on_screen_text": ["MƯỜNG HOA"]}}
        text = MM._segment_text(segment)
        self.assertIn("đất đá vùi lấp đường", text)
        self.assertIn("MƯỜNG HOA", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
