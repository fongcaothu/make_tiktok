#!/usr/bin/env python3
"""
Kiem phan MEDIA SEGMENT trong video_understand.py — chia mot video nguon
thanh cac doan theo canh quay, moi doan mang transcript/visual/tags/confidence
rieng. Day la truc thoi gian "source" (do TREN VIDEO NGUON), khac han truc
"narration" (do tren voice.wav, o build_timeline()/_voice_timeline.json).

Chay:

    python3 files/tests/test_media_segments.py

Khong mang, khong khoa API that (transcribe/describe_segments deu bi stub).
ffmpeg thi dung THAT — bo chon ranh gioi canh (`segment_bounds`) va gate im
lang la hai cho de sai nhat, mock chung di thi bai kiem chi con kiem cai mock.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(HERE.parent / _r))

import video_understand as VU                                   # noqa: E402


def mkvideo(path, seconds=4, pattern="testsrc", audio="sine", size="320x240",
           rate=10):
    """Video mau MOT canh (mau/hoa tiet co dinh) dai `seconds` giay."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "lavfi", "-i", f"{pattern}=d={seconds}:s={size}:r={rate}"]
    if audio == "sine":
        cmd += ["-f", "lavfi", "-i", f"sine=f=300:d={seconds}"]
    elif audio == "silence":
        cmd += ["-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono:d={seconds}"]
    cmd += ["-t", str(seconds), "-pix_fmt", "yuv420p"]
    cmd += ["-shortest"] if audio else ["-an"]
    cmd += [str(path)]
    subprocess.run(cmd, check=True, capture_output=True)
    return Path(path)


def concat2(a, b, dest, audio=True):
    """Noi hai video lai — dung de dung mot clip co HAI CANH khac han nhau
    (mau/hoa tiet doi giua chung), de `_scene_times()` bat duoc mot ranh gioi
    that su. Re-encode qua concat filter, khong dung `-c copy` (hai input
    khac timebase do dung rieng le).

    `audio=False` khi ca hai nguon deu duoc dung bang audio=None — ghep
    `[0:a][1:a]` ma mot ben khong co luong tieng nao la ffmpeg thoat ma
    khong luong nao noi vi sao."""
    if audio:
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
               "-i", str(a), "-i", str(b),
               "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
               "-map", "[v]", "-map", "[a]", "-pix_fmt", "yuv420p", str(dest)]
    else:
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
               "-i", str(a), "-i", str(b),
               "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
               "-map", "[v]", "-pix_fmt", "yuv420p", "-an", str(dest)]
    subprocess.run(cmd, check=True, capture_output=True)
    return Path(dest)


def fake_api(key="sk-test"):
    return {"key": key, "base": "https://api.openai.com/v1",
            "model": "m", "transcribe_model": "t", "vision_model": "v"}


class Dem:
    def __init__(self):
        self.transcribe = self.vision = 0


# ============================================================ segment_bounds
class TestSegmentBounds(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="segb_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_mot_canh_tinh_ra_dung_mot_doan(self):
        """Video khong cat canh -> _scene_times() rong -> DUNG MOT doan
        [0, dur], khong phai loi va khong phai danh sach rong."""
        v = mkvideo(self.tmp / "v.mp4", seconds=3, audio=None)
        segs = VU.segment_bounds(v, 3.0)
        self.assertEqual(segs, [(0.0, 3.0)])

    def test_hai_canh_ra_it_nhat_hai_doan(self):
        a = mkvideo(self.tmp / "a.mp4", seconds=2, pattern="testsrc", audio=None)
        b = mkvideo(self.tmp / "b.mp4", seconds=2, pattern="smptebars", audio=None)
        v = concat2(a, b, self.tmp / "v.mp4", audio=False)
        segs = VU.segment_bounds(v, 4.0)
        self.assertGreaterEqual(len(segs), 2)
        # Phu KIN [0, dur], khong ho khong de
        self.assertEqual(segs[0][0], 0.0)
        self.assertAlmostEqual(segs[-1][1], 4.0, delta=0.05)
        for (a1, b1), (a2, b2) in zip(segs, segs[1:]):
            self.assertAlmostEqual(b1, a2, delta=0.01)   # khong ho, khong de

    def test_doan_ngan_duoc_gop_khong_bi_cat_cut(self):
        """Ranh gioi gia lap dung `min_len` lon de chac chan phai gop. Tong
        do dai KHONG doi — gop la chuyen ghep, khong phai cat bo."""
        bounds = VU._merge_short([(0.0, 0.2), (0.2, 0.5), (0.5, 4.0)], min_len=1.0)
        self.assertEqual(bounds[0][0], 0.0)
        self.assertEqual(bounds[-1][1], 4.0)
        self.assertTrue(all(b - a >= 0 for a, b in bounds))
        total = sum(b - a for a, b in bounds)
        self.assertAlmostEqual(total, 4.0, delta=1e-6)

    def test_tran_so_doan_duoc_ep_bang_cach_gop_khong_cat(self):
        """20 ranh gioi gia -> ep ve MEDIA_MAX_SEGMENTS bang cach gop tung
        buoc, tong do dai van nguyen 100s."""
        bounds = [(i * 5.0, (i + 1) * 5.0) for i in range(20)]   # 100s, 20 doan
        while len(bounds) > VU.MEDIA_MAX_SEGMENTS:
            bounds = VU._merge_one_shortest(bounds)
        self.assertLessEqual(len(bounds), VU.MEDIA_MAX_SEGMENTS)
        self.assertEqual(bounds[0][0], 0.0)
        self.assertEqual(bounds[-1][1], 100.0)
        total = sum(b - a for a, b in bounds)
        self.assertAlmostEqual(total, 100.0, delta=1e-6)


# =============================================================== sha16 / cache
class TestCacheFingerprint(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="segc_"))
        self.v = self.tmp / "v.bin"
        self.v.write_bytes(b"noi dung video gia lap" * 100)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_van_tay_16_ky_tu_hex(self):
        h = VU.sha16(self.v)
        self.assertEqual(len(h), 16)
        int(h, 16)   # khong nem loi -> dung la hex

    def test_van_tay_theo_NOI_DUNG_khong_theo_ten(self):
        """Doi ten file, giu nguyen byte -> van tay KHONG doi. Doi byte, giu
        nguyen ten -> van tay PHAI doi. Day chinh la dieu kien dong y trong
        hop dong ('fingerprint SHA-256 file')."""
        h1 = VU.sha16(self.v)
        renamed = self.tmp / "khac_ten_hoan_toan.bin"
        shutil.copy2(self.v, renamed)
        self.assertEqual(VU.sha16(renamed), h1)
        self.v.write_bytes(b"noi dung KHAC HAN")
        self.assertNotEqual(VU.sha16(self.v), h1)

    def test_cache_valid_khop_du_ca_ba_dieu_kien(self):
        api = fake_api()
        payload = VU.media_cache_payload(self.v, api, {"segments": [], "steps": [],
                                                        "errors": [], "media": {}})
        self.assertTrue(VU.media_cache_valid(payload, self.v, api))

    def test_cache_invalid_khi_file_doi(self):
        api = fake_api()
        payload = VU.media_cache_payload(self.v, api, {"segments": []})
        self.v.write_bytes(b"noi dung KHAC HAN roi")
        self.assertFalse(VU.media_cache_valid(payload, self.v, api))

    def test_cache_invalid_khi_doi_model(self):
        api = fake_api()
        payload = VU.media_cache_payload(self.v, api, {"segments": []})
        api2 = dict(api, vision_model="model-khac-han")
        self.assertFalse(VU.media_cache_valid(payload, self.v, api2))

    def test_cache_invalid_khi_sai_schema(self):
        api = fake_api()
        payload = VU.media_cache_payload(self.v, api, {"segments": []})
        payload["schema"] = 999
        self.assertFalse(VU.media_cache_valid(payload, self.v, api))

    def test_cache_khong_hop_le_thi_tra_false_khong_nem_loi(self):
        api = fake_api()
        for bad in (None, {}, {"schema": 1}, "khong phai dict", 42, []):
            self.assertFalse(VU.media_cache_valid(bad, self.v, api))


# ==================================================== vision theo chi so khung
class TestVisionIndexed(unittest.TestCase):
    def test_so_khung_khong_khop_thi_nem_loi(self):
        raw = json.dumps({"frames": [{"observations": ["a"]}], "uncertainties": []})
        with self.assertRaises(VU.AnalysisError):
            VU.parse_vision_indexed(raw, 3)          # gui 3 anh, tra ve 1

    def test_so_khung_khop_giu_dung_thu_tu(self):
        raw = json.dumps({"frames": [
            {"observations": ["canh 1"], "on_screen_text": []},
            {"observations": ["canh 2"], "on_screen_text": ["CHU MAN HINH"]},
        ], "uncertainties": ["khong ro dia diem"]})
        d = VU.parse_vision_indexed(raw, 2)
        self.assertEqual(len(d["per_frame"]), 2)
        self.assertEqual(d["per_frame"][0]["observations"], ["canh 1"])
        self.assertEqual(d["per_frame"][1]["on_screen_text"], ["CHU MAN HINH"])
        self.assertEqual(d["uncertainties"], ["khong ro dia diem"])

    def test_boc_rao_markdown(self):
        raw = "```json\n" + json.dumps({"frames": [{"observations": []}]}) + "\n```"
        d = VU.parse_vision_indexed(raw, 1)
        self.assertEqual(d["per_frame"], [{"observations": [], "on_screen_text": []}])

    def test_json_hong_nem_loi_chu_khong_lay_bua(self):
        for bad in ("khong phai json", "[1,2]", "",
                    json.dumps({"frames": "khong phai list"}),
                    json.dumps({"frames": [1, 2]})):
            with self.assertRaises(VU.AnalysisError, msg=bad):
                VU.parse_vision_indexed(bad, 2)

    def test_chuoi_don_thanh_danh_sach(self):
        raw = json.dumps({"frames": [{"observations": "mot dong", "on_screen_text": "X"}]})
        d = VU.parse_vision_indexed(raw, 1)
        self.assertEqual(d["per_frame"][0]["observations"], ["mot dong"])
        self.assertEqual(d["per_frame"][0]["on_screen_text"], ["X"])


# ================================================================ terms/tags
class TestTerms(unittest.TestCase):
    def test_bo_stopword_va_trung_lap(self):
        t = VU._terms("mot doan duong bi dat da vui lap tai xa Muong Hoa")
        self.assertIn("duong", t)
        self.assertIn("muong", t)
        self.assertNotIn("mot", t)     # stopword
        self.assertEqual(len(t), len(set(t)))   # khong trung

    def test_gioi_han_so_luong(self):
        t = VU._terms(" ".join(f"tuvungkhacnhau{i}" for i in range(30)))
        self.assertLessEqual(len(t), 12)


# ============================================================== confidence
class TestConfidence(unittest.TestCase):
    def test_thu_tu_hop_ly_khong_phai_con_so_da_hieu_chinh(self):
        """CHUA hieu chinh bang fixture — chi kiem THU TU tuong doi, dung
        khang dinh mot con so cu the la 'dung', tranh gia vo da calibrate."""
        both = VU._confidence({"transcript": "x", "visual": {"observations": ["y"]}})
        only_t = VU._confidence({"transcript": "x", "visual": None})
        only_v = VU._confidence({"transcript": None, "visual": {"observations": ["y"]}})
        neither = VU._confidence({"transcript": None, "visual": None})
        self.assertGreater(both, only_t)
        self.assertGreater(both, only_v)
        self.assertGreater(only_t, neither)
        self.assertGreater(only_v, neither)
        for v in (both, only_t, only_v, neither):
            self.assertTrue(0.0 <= v <= 1.0)


# ========================================================= extract_audio slice
class TestExtractAudioSlice(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="segx_"))
        self.v = mkvideo(self.tmp / "v.mp4", seconds=4, audio="sine")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _dur(self, p):
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(p)],
            capture_output=True, text=True)
        return float(r.stdout.strip() or 0)

    def test_khong_start_end_ra_dung_ca_video_nhu_truoc(self):
        a = VU.extract_audio(self.v, self.tmp / "full.mp3")
        self.assertAlmostEqual(self._dur(a), 4.0, delta=0.3)

    def test_co_start_end_ra_dung_mot_doan(self):
        a = VU.extract_audio(self.v, self.tmp / "slice.mp3", start=1.0, end=2.5)
        self.assertAlmostEqual(self._dur(a), 1.5, delta=0.3)


# ====================================================== build_media_segments
class TestBuildMediaSegments(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="segfull_"))
        self.dem = Dem()
        self._tr, self._ds = VU.transcribe, VU.describe_segments

        def tr(audio, api, language="vi", on_log=None):
            self.dem.transcribe += 1
            return VU.transcript_quality("Day la doan noi trong canh nay " * 3)

        def ds(frames, api, hint="", on_log=None):
            self.dem.vision += 1
            self.n_frames_sent = len(frames)
            payload = {"frames": [{"observations": [f"canh {i}"],
                                   "on_screen_text": []}
                                  for i in range(len(frames))],
                      "uncertainties": []}
            return VU.parse_vision_indexed(json.dumps(payload), len(frames))

        VU.transcribe, VU.describe_segments = tr, ds

    def tearDown(self):
        VU.transcribe, VU.describe_segments = self._tr, self._ds
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_hai_canh_co_tieng_ra_hai_doan_co_transcript_va_visual(self):
        a = mkvideo(self.tmp / "a.mp4", seconds=2, pattern="testsrc", audio="sine")
        b = mkvideo(self.tmp / "b.mp4", seconds=2, pattern="smptebars", audio="sine")
        v = concat2(a, b, self.tmp / "v.mp4")
        res = VU.build_media_segments(v, self.tmp / "w", fake_api())
        segs = res["segments"]
        self.assertGreaterEqual(len(segs), 2)
        self.assertAlmostEqual(sum(s["source_end"] - s["source_start"] for s in segs),
                               4.0, delta=0.1)
        self.assertTrue(all(s["transcript"] for s in segs))
        self.assertTrue(all(s["visual"] for s in segs))
        self.assertTrue(all(0.0 <= s["confidence"] <= 1.0 for s in segs))
        # MOT lan goi vision cho CA video, du co bao nhieu doan
        self.assertEqual(self.dem.vision, 1)
        self.assertEqual(self.n_frames_sent, len(segs))
        # Khung tam khong con sau khi xong
        self.assertFalse((self.tmp / "w" / "frames").exists())

    def test_im_lang_thi_khong_goi_transcribe_nhung_van_co_visual(self):
        a = mkvideo(self.tmp / "a.mp4", seconds=2, pattern="testsrc", audio="silence")
        b = mkvideo(self.tmp / "b.mp4", seconds=2, pattern="smptebars", audio="silence")
        v = concat2(a, b, self.tmp / "v.mp4")
        res = VU.build_media_segments(v, self.tmp / "w", fake_api())
        self.assertEqual(self.dem.transcribe, 0)       # <- dieu kien nghiem thu
        self.assertEqual(self.dem.vision, 1)
        self.assertTrue(all(s["transcript"] is None for s in res["segments"]))
        self.assertTrue(all(s["visual"] for s in res["segments"]))

    def test_khong_co_luong_tieng_bo_qua_transcript(self):
        v = mkvideo(self.tmp / "v.mp4", seconds=2, audio=None)
        res = VU.build_media_segments(v, self.tmp / "w", fake_api())
        self.assertEqual(self.dem.transcribe, 0)
        self.assertIn("khong_co_audio", res["steps"])

    def test_video_qua_dai_bo_qua_khong_goi_gi(self):
        v = mkvideo(self.tmp / "v.mp4", seconds=2, audio="sine")
        old = VU.FB_ANALYSIS_MAX_SECONDS
        VU.FB_ANALYSIS_MAX_SECONDS = 1
        try:
            res = VU.build_media_segments(v, self.tmp / "w", fake_api())
        finally:
            VU.FB_ANALYSIS_MAX_SECONDS = old
        self.assertEqual(self.dem.transcribe, 0)
        self.assertEqual(self.dem.vision, 0)
        self.assertIn("qua_dai_bo_qua", res["steps"])
        self.assertEqual(res["segments"], [])

    def test_huy_giua_chung_khong_goi_api(self):
        v = mkvideo(self.tmp / "v.mp4", seconds=2, audio="sine")
        with self.assertRaises(VU.AnalysisError):
            VU.build_media_segments(v, self.tmp / "w", fake_api(),
                                    stop=lambda: True)
        self.assertEqual(self.dem.transcribe, 0)
        self.assertEqual(self.dem.vision, 0)

    def test_ket_qua_di_qua_media_cache_payload_van_hop_le(self):
        """Chuoi tich hop: build_media_segments() -> media_cache_payload() ->
        media_cache_valid() phai khop nhau — day la hop dong giua ba ham."""
        v = mkvideo(self.tmp / "v.mp4", seconds=2, audio="sine")
        api = fake_api()
        res = VU.build_media_segments(v, self.tmp / "w", api)
        payload = VU.media_cache_payload(v, api, res)
        self.assertTrue(VU.media_cache_valid(payload, v, api))
        self.assertEqual(payload["segments"], res["segments"])
        self.assertNotIn("sk-test", json.dumps(payload))   # khong ro ri khoa API


if __name__ == "__main__":
    unittest.main(verbosity=2)
