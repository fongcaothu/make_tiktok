#!/usr/bin/env python3
"""
Kiem duong nhap bai Facebook. Chay:

    python3 files/tests/test_facebook_import.py

Khong can mang, khong can khoa API, khong dung project nao cua nguoi dung —
moi thu nam trong mot thu muc tam bi xoa o tearDown.

Cai duoc kiem o day KHONG phai "ham co chay khong" ma la BAC THANG co dung
khong: caption du thi khong duoc cham vao ffmpeg, transcript du thi khong duoc
goi vision, va video khong bao gio duoc tai hai lan. Ba dieu do la dieu kien
nghiem thu, nen chung duoc dem bang BO DEM chu khong phai bang mat.

ffmpeg thi dung THAT (video mau 2-3 giay dung bang lavfi): bo gate im lang va
bo chon khung hinh la hai cho de sai nhat, mock chung di thi bai kiem chi con
kiem chinh cai mock.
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

import facebook_import as FBI                                   # noqa: E402
import video_understand as VU                                   # noqa: E402


def mkvideo(path, seconds=3, audio="sine", size="320x240"):
    """Video mau. audio: "sine" (co tieng) · "silence" · None (khong co luong)."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "lavfi", "-i", f"testsrc=d={seconds}:s={size}:r=10"]
    if audio == "sine":
        cmd += ["-f", "lavfi", "-i", f"sine=f=300:d={seconds}"]
    elif audio == "silence":
        cmd += ["-f", "lavfi", "-i",
                f"anullsrc=r=44100:cl=mono:d={seconds}"]
    cmd += ["-t", str(seconds), "-pix_fmt", "yuv420p"]
    if audio:
        cmd += ["-shortest"]
    else:
        cmd += ["-an"]
    cmd += [str(path)]
    subprocess.run(cmd, check=True, capture_output=True)
    return Path(path)


CAPTION_DAI = (
    "Sang 22/8, luc luong cuu ho da tiep can duoc khu vuc sat lo tai xa Muong "
    "Hoa, dua 12 nguoi dan ra ngoai an toan. Theo bao cao nhanh cua Ban chi "
    "huy phong chong thien tai tinh, vu sat lo xay ra khoang 4h sang, vui lap "
    "mot doan duong dai gan 80 met va lam hu hong 3 ngoi nha. Khong co thiet "
    "hai ve nguoi. Chinh quyen dia phuong da di doi 45 ho dan trong khu vuc "
    "nguy hiem den noi tam tru, va du kien thong duong trong ngay 23/8.")

CAPTION_NGAN = "Xem ngay clip nay 😱😱 #viral #tintuc https://fb.me/abc"


def fake_api(key="sk-test"):
    return {"key": key, "base": "https://api.openai.com/v1",
            "model": "m", "transcribe_model": "t", "vision_model": "v"}


class Dem:
    """Bo dem cho tung buoc ton kem. `assertEqual(dem.vision, 0)` la cach duy
    nhat chung minh duoc "khong goi vision" — nhin log thi khong chac."""

    def __init__(self):
        self.transcribe = self.vision = self.download = 0


# ============================================================ URL va caption
class TestUrl(unittest.TestCase):
    def test_nhan_dung_dang_link(self):
        for u in ("https://www.facebook.com/vnexpress/posts/123",
                  "https://facebook.com/watch/?v=99",
                  "https://m.facebook.com/reel/456",
                  "https://fb.watch/abc123/",
                  "https://web.facebook.com/story.php?story_fbid=1&id=2",
                  "https://www.facebook.com/share/v/xyz/",
                  "https://www.facebook.com/groups/abc/posts/77/"):
            self.assertTrue(FBI.is_facebook_url(u), u)

    def test_chan_host_gia(self):
        """Kiem HOST DAY DU chu khong phai chuoi con — day la cho de thung."""
        for u in ("https://facebook.com.attacker.example/posts/1",
                  "https://notfacebook.com/posts/1",
                  "https://evil.com/?x=facebook.com/posts/1",
                  "https://fb.watch.attacker.example/abc",
                  "file:///etc/passwd",
                  "ftp://facebook.com/posts/1",
                  "javascript:alert(1)",
                  ""):
            self.assertFalse(FBI.is_facebook_url(u), u)

    def test_khong_nhan_trang_thuong(self):
        for u in ("https://www.facebook.com/",
                  "https://www.facebook.com/marketplace/",
                  "https://www.facebook.com/settings"):
            self.assertFalse(FBI.is_facebook_url(u), u)

    def test_normalize_giu_can_cuoc_bo_theo_doi(self):
        u = ("https://m.facebook.com/story.php?story_fbid=9&id=8"
             "&fbclid=XYZ&utm_source=ig&__tn__=-R")
        n = FBI.normalize_url(u)
        self.assertIn("story_fbid=9", n)
        self.assertIn("id=8", n)
        self.assertNotIn("fbclid", n)
        self.assertNotIn("utm_source", n)
        self.assertNotIn("__tn__", n)
        self.assertTrue(n.startswith("https://www.facebook.com/"))


class TestCaption(unittest.TestCase):
    def test_caption_dai_la_du(self):
        q = FBI.caption_quality(CAPTION_DAI)
        self.assertTrue(q["ok"])
        self.assertGreaterEqual(q["chars"], FBI.FB_TEXT_MIN_CHARS)

    def test_caption_rac_khong_du(self):
        for raw in (CAPTION_NGAN, "#hot #viral #tintuc", "😱😱😱😱😱",
                    "https://fb.me/a https://fb.me/b", "Mời xem video",
                    "Full clip", ""):
            q = FBI.caption_quality(raw)
            self.assertFalse(q["ok"], raw)
            self.assertTrue(q["why"])

    def test_lam_sach_giu_chu_that(self):
        raw = "#nong\nCong an quan 1 vua bat 3 nghi pham.\nXem them: https://x.vn"
        q = FBI.caption_quality(raw)
        self.assertIn("Cong an quan 1 vua bat 3 nghi pham.", q["text"])
        self.assertNotIn("#nong", q["text"])
        self.assertNotIn("https://", q["text"])

    def test_bo_thong_ke_hashtag_va_ten_fanpage_cua_reel(self):
        raw = ('71K views · 962 reactions | "Phi mã, BitcoinDefi tăng phi mã. '
               'Em tin vào tiềm năng và sự bùng nổ của nó trong tương lai. '
               'Có đúng không ạ?" #KSC | Không Sợ Chó')
        q = FBI.caption_quality(raw, "Không Sợ Chó")
        self.assertEqual(
            q["text"],
            "Phi mã, BitcoinDefi tăng phi mã. Em tin vào tiềm năng và sự "
            "bùng nổ của nó trong tương lai. Có đúng không ạ?")
        self.assertNotIn("views", q["text"])
        self.assertNotIn("reactions", q["text"])
        self.assertNotIn("#KSC", q["text"])
        self.assertNotIn("Không Sợ Chó", q["text"])

    def test_bo_nhan_tuong_tac_nhung_giu_so_lieu_that(self):
        raw = "1,2 triệu lượt xem · 350 bình luận | 12 người được cứu an toàn."
        self.assertEqual(FBI.clean_caption(raw),
                         "12 người được cứu an toàn.")
        self.assertEqual(FBI.clean_caption("12 người được cứu an toàn."),
                         "12 người được cứu an toàn.")

    def test_khong_xoa_ten_fanpage_neu_khong_phai_hau_to(self):
        raw = "Không Sợ Chó đăng thông báo về vụ việc."
        self.assertEqual(FBI.clean_caption(raw, "Không Sợ Chó"), raw)


# ============================================================ facebook_fetch
FAKE_INFO = {
    "id": "vid1", "_type": "video", "title": "Facebook",
    "description": CAPTION_DAI, "uploader": "Bao Tin Tuc",
    "timestamp": 1787378400,   # 2026-08-22 06:00 UTC "duration": 42.0,
    "webpage_url": "https://www.facebook.com/tintuc/videos/vid1",
    "thumbnails": [{"url": "https://scontent.example/a.jpg", "width": 1280,
                    "height": 720},
                   {"url": "https://scontent.example/small.jpg", "width": 160,
                    "height": 90}],
}


class TestFetch(unittest.TestCase):
    def setUp(self):
        self.orig = FBI._run
        self.calls = []

    def tearDown(self):
        FBI._run = self.orig

    def stub(self, info, code=0, err=""):
        def run(cmd, timeout, stop=None, on_proc=None):
            self.calls.append(cmd)
            return code, (json.dumps(info) if info is not None else ""), err
        FBI._run = run

    def test_caption_du_thi_khong_can_phan_tich(self):
        self.stub(FAKE_INFO)
        d = FBI.facebook_fetch("https://www.facebook.com/tintuc/videos/vid1")
        self.assertEqual(d["site"], "Bao Tin Tuc")
        self.assertEqual(d["page_name"], "Bao Tin Tuc")
        self.assertEqual(d["date"], "2026-08-22")
        self.assertEqual(d["post_id"], "vid1")
        self.assertTrue(d["caption_check"]["ok"])
        self.assertFalse(d["needs_analysis"])          # <- dieu kien nghiem thu
        self.assertEqual(len(d["videos"]), 1)
        self.assertEqual(d["videos"][0]["dl"], "ytdlp")
        # Thumbnail TO NHAT, khong phai cai dau danh sach
        self.assertEqual(d["images"][0]["url"], "https://scontent.example/a.jpg")
        # Link goc LUON duoc giu de ghi vao [LINK]
        self.assertEqual(d["url"], "https://www.facebook.com/tintuc/videos/vid1")
        self.assertEqual(d["source"], "facebook")

    def test_title_rac_khong_thanh_tieu_de(self):
        self.stub(FAKE_INFO)
        d = FBI.facebook_fetch("https://www.facebook.com/tintuc/videos/vid1")
        self.assertNotEqual(d["title"].strip().lower(), "facebook")

    def test_fetch_lam_sach_caption_va_alt_media(self):
        raw = ('71K views · 962 reactions | "Nội dung thật của bài đăng." '
               '#KSC | Bao Tin Tuc')
        self.stub({**FAKE_INFO, "description": raw})
        d = FBI.facebook_fetch("https://www.facebook.com/tintuc/videos/vid1")
        self.assertEqual(d["text"], "Nội dung thật của bài đăng.")
        self.assertEqual(d["videos"][0]["alt"],
                         "Nội dung thật của bài đăng.")
        self.assertEqual(d["images"][0]["alt"],
                         "Nội dung thật của bài đăng.")

    def test_caption_ngan_thi_bao_can_phan_tich(self):
        self.stub({**FAKE_INFO, "description": CAPTION_NGAN, "title": "Video"})
        d = FBI.facebook_fetch("https://www.facebook.com/tintuc/videos/vid1")
        self.assertFalse(d["caption_check"]["ok"])
        self.assertTrue(d["needs_analysis"])

    def test_playlist_nhieu_video(self):
        self.stub({"_type": "playlist", "id": "post9",
                   "description": CAPTION_DAI, "uploader": "Trang A",
                   "entries": [dict(FAKE_INFO, id="a"),
                               dict(FAKE_INFO, id="b")]})
        d = FBI.facebook_fetch("https://www.facebook.com/a/posts/post9")
        self.assertEqual(len(d["videos"]), 2)
        self.assertEqual(d["post_id"], "post9")

    def test_khong_co_ytdlp_bao_ro_tieng_viet(self):
        orig, ohtml = FBI.ytdlp_ready, FBI.ART.fetch_html
        FBI.ytdlp_ready = lambda *_a, **_k: False
        # Chan ca duong lui og: — khong stub thi bai kiem nay di ra MANG that.
        def nohtml(*_a, **_k):
            raise AssertionError("khong duoc goi mang trong test")
        FBI.ART.fetch_html = nohtml
        try:
            with self.assertRaises(RuntimeError) as cm:
                FBI.facebook_fetch("https://fb.watch/zzz/")
            self.assertIn("yt-dlp", str(cm.exception))
        finally:
            FBI.ytdlp_ready, FBI.ART.fetch_html = orig, ohtml

    def test_link_khong_phai_facebook(self):
        with self.assertRaises(RuntimeError) as cm:
            FBI.facebook_fetch("https://facebook.com.attacker.example/posts/1")
        self.assertIn("Facebook", str(cm.exception))

    def test_loi_doi_dang_nhap_thanh_cau_tieng_viet(self):
        msg = FBI.ytdlp_message(
            "ERROR: [facebook] 1: Cannot parse data; you may need to log in")
        self.assertIn("dang nhap", msg.lower())
        self.assertIn("--facebook-cookies", msg)

    def test_loi_rieng_tu(self):
        self.assertIn("rieng tu",
                      FBI.ytdlp_message("ERROR: This content isn't available"))

    def test_khong_bao_gio_doc_cookie_trinh_duyet(self):
        base = FBI.ytdlp_base("yt-dlp", cookies=None)
        self.assertNotIn("--cookies-from-browser", base)
        self.assertNotIn("--cookies", base)
        self.assertIn("--ignore-config", base)
        self.assertIn("--cookies", FBI.ytdlp_base("yt-dlp", cookies="/tmp/c.txt"))


# ================================================= bac thang understand_video
class TestBacThang(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fbtest_"))
        self.dem = Dem()
        self._tr, self._vi = VU.transcribe, VU.describe_frames

        def tr(audio, api, language="vi", on_log=None):
            self.dem.transcribe += 1
            return VU.transcript_quality(self.transcript)

        def vi(frames, api, hint="", on_log=None):
            self.dem.vision += 1
            self.frames_seen = list(frames)
            return VU.parse_vision(json.dumps(self.vision))

        VU.transcribe, VU.describe_frames = tr, vi
        self.transcript = ("Toi dang co mat tai hien truong vu sat lo o xa "
                           "Muong Hoa. Luc luong cuu ho vua dua duoc muoi hai "
                           "nguoi ra ngoai an toan trong sang nay.")
        self.vision = {"observations": ["Mot doan duong bi dat da vui lap"],
                       "on_screen_text": ["MUONG HOA"], "sequence": ["a", "b"],
                       "uncertainties": ["Khong ro dia diem cu the"],
                       "enough_context": True}
        self.frames_seen = []

    def tearDown(self):
        VU.transcribe, VU.describe_frames = self._tr, self._vi
        shutil.rmtree(self.tmp, ignore_errors=True)

    # --- 1. caption du -> khong mot buoc nao chay ---------------------------
    def test_caption_du_khong_cham_gi(self):
        v = mkvideo(self.tmp / "v.mp4", audio="sine")
        res = VU.understand_video(v, self.tmp / "w", fake_api(),
                                  caption_ok=True)
        self.assertEqual(self.dem.transcribe, 0)
        self.assertEqual(self.dem.vision, 0)
        self.assertIsNone(res["transcript"])
        self.assertIsNone(res["visual"])
        self.assertIn("caption_du_bo_qua_phan_tich", res["steps"])
        # Khong file tam nao duoc sinh ra
        self.assertFalse((self.tmp / "w" / "audio.mp3").exists())

    # --- 2. caption ngan, video CO loi -> transcript, KHONG vision ----------
    def test_co_loi_noi_thi_khong_xem_hinh(self):
        v = mkvideo(self.tmp / "v.mp4", audio="sine")
        res = VU.understand_video(v, self.tmp / "w", fake_api(),
                                  caption_ok=False)
        self.assertEqual(self.dem.transcribe, 1)
        self.assertEqual(self.dem.vision, 0)          # <- dieu kien nghiem thu
        self.assertTrue(res["transcript"]["ok"])
        self.assertIsNone(res["visual"])
        self.assertIn("du_transcript_bo_qua_vision", res["steps"])

    # --- 3. caption ngan, video KHONG loi -> keyframe + vision --------------
    def test_im_lang_thi_xem_hinh(self):
        v = mkvideo(self.tmp / "v.mp4", audio="silence")
        res = VU.understand_video(v, self.tmp / "w", fake_api(),
                                  caption_ok=False)
        self.assertEqual(self.dem.transcribe, 0)      # khong goi API vo ich
        self.assertEqual(self.dem.vision, 1)          # dung MOT lan
        self.assertIn("gan_nhu_im_lang", res["steps"])
        self.assertTrue(res["visual"]["observations"])
        self.assertLessEqual(len(self.frames_seen), VU.FB_MAX_KEYFRAMES)
        self.assertGreater(len(self.frames_seen), 0)
        # Khung hinh la file TAM — khong duoc de lai
        self.assertFalse((self.tmp / "w" / "frames").exists())

    def test_khong_co_luong_tieng(self):
        v = mkvideo(self.tmp / "v.mp4", audio=None)
        res = VU.understand_video(v, self.tmp / "w", fake_api(),
                                  caption_ok=False)
        self.assertEqual(self.dem.transcribe, 0)
        self.assertEqual(self.dem.vision, 1)
        self.assertIn("khong_co_audio", res["steps"])

    # --- transcript qua it -> van phai xem hinh -----------------------------
    def test_transcript_qua_it_thi_van_xem_hinh(self):
        self.transcript = "A lo."
        v = mkvideo(self.tmp / "v.mp4", audio="sine")
        res = VU.understand_video(v, self.tmp / "w", fake_api(),
                                  caption_ok=False)
        self.assertEqual(self.dem.transcribe, 1)
        self.assertEqual(self.dem.vision, 1)
        self.assertFalse(res["transcript"]["ok"])

    # --- transcription hong -> di tiep, KHONG coi la thanh cong -------------
    def test_transcription_hong_thi_di_tiep(self):
        def boom(*a, **k):
            self.dem.transcribe += 1
            raise VU.AnalysisError("Vuot han muc OpenAI API (429)")
        VU.transcribe = boom
        v = mkvideo(self.tmp / "v.mp4", audio="sine")
        res = VU.understand_video(v, self.tmp / "w", fake_api(),
                                  caption_ok=False)
        self.assertEqual(self.dem.transcribe, 1)
        self.assertIsNone(res["transcript"])       # KHONG phai chuoi rong
        self.assertEqual(self.dem.vision, 1)       # van di tiep
        self.assertTrue(any("429" in e for e in res["errors"]))

    # --- 6. Huy: dung ngay, don file tam ------------------------------------
    def test_huy_giua_chung(self):
        v = mkvideo(self.tmp / "v.mp4", audio="sine")
        with self.assertRaises(VU.AnalysisError):
            VU.understand_video(v, self.tmp / "w", fake_api(),
                                caption_ok=False, stop=lambda: True)
        self.assertEqual(self.dem.transcribe, 0)
        self.assertEqual(self.dem.vision, 0)

    def test_video_qua_dai_bo_qua(self):
        v = mkvideo(self.tmp / "v.mp4", audio="sine")
        old = VU.FB_ANALYSIS_MAX_SECONDS
        VU.FB_ANALYSIS_MAX_SECONDS = 1
        try:
            res = VU.understand_video(v, self.tmp / "w", fake_api(),
                                      caption_ok=False)
        finally:
            VU.FB_ANALYSIS_MAX_SECONDS = old
        self.assertEqual(self.dem.transcribe, 0)
        self.assertEqual(self.dem.vision, 0)
        self.assertIn("qua_dai_bo_qua", res["steps"])


# ==================================================== ffmpeg: gate va keyframe
class TestFfmpeg(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fbff_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_tach_audio_16k_mono(self):
        v = mkvideo(self.tmp / "v.mp4", audio="sine")
        a = VU.extract_audio(v, self.tmp / "a.mp3")
        self.assertTrue(a.is_file() and a.stat().st_size > 0)
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a:0",
             "-show_entries", "stream=channels,sample_rate",
             "-of", "default=nw=1", str(a)],
            capture_output=True, text=True)
        got = dict(ln.split("=", 1) for ln in p.stdout.split() if "=" in ln)
        self.assertEqual(got["channels"], "1")               # mono
        self.assertEqual(got["sample_rate"], str(VU.FB_AUDIO_RATE))

    def test_gate_im_lang_phan_biet_duoc(self):
        loud = VU.extract_audio(mkvideo(self.tmp / "a.mp4", audio="sine"),
                                self.tmp / "a.mp3")
        quiet = VU.extract_audio(mkvideo(self.tmp / "b.mp4", audio="silence"),
                                 self.tmp / "b.mp3")
        self.assertTrue(VU.has_speech(loud)[0])
        self.assertFalse(VU.has_speech(quiet)[0])

    def test_khong_qua_8_khung_va_khong_trung_moc(self):
        v = mkvideo(self.tmp / "v.mp4", seconds=6, audio=None)
        times = VU.pick_times(v, 6.0)
        self.assertLessEqual(len(times), VU.FB_MAX_KEYFRAMES)
        self.assertEqual(times, sorted(times))
        for a, b in zip(times, times[1:]):
            self.assertGreater(b - a, 0.3)          # khong hai khung gan y het
        frames = VU.grab_frames(v, self.tmp / "f", times)
        self.assertEqual(len(frames), len(times))
        for f in frames:
            p = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height", "-of",
                 "default=nw=1:nk=1", f["path"]], capture_output=True, text=True)
            w, h = (int(x) for x in p.stdout.split())
            self.assertLessEqual(max(w, h), VU.FB_KEYFRAME_LONG_EDGE)


# ========================================================== JSON cua vision
class TestVisionJson(unittest.TestCase):
    def test_boc_rao_markdown(self):
        d = VU.parse_vision('```json\n{"observations":["a"],'
                            '"enough_context":true}\n```')
        self.assertEqual(d["observations"], ["a"])
        self.assertTrue(d["enough_context"])

    def test_json_hong_thi_nem_chu_khong_lay_bua(self):
        for bad in ("khong phai json", "[1,2]", "", "{}",
                    '{"observations":"x","on_screen_text":{"a":1}}'):
            with self.assertRaises(VU.AnalysisError, msg=bad):
                VU.parse_vision(bad)

    def test_chuoi_don_thanh_danh_sach(self):
        d = VU.parse_vision('{"observations":"mot dong","enough_context":false}')
        self.assertEqual(d["observations"], ["mot dong"])
        self.assertFalse(d["enough_context"])


class TestTranscriptSach(unittest.TestCase):
    def test_khong_sua_so_lieu_va_ten_rieng(self):
        raw = "[Music]\nCo 12 nguoi tai xa Muong Hoa, thiet hai 5.000 ty dong."
        t = VU.clean_transcript(raw)
        self.assertNotIn("[Music]", t)
        self.assertIn("12 nguoi", t)
        self.assertIn("5.000 ty dong", t)
        self.assertIn("Muong Hoa", t)

    def test_nguong_transcript(self):
        self.assertFalse(VU.transcript_quality("A lo.")["ok"])
        self.assertTrue(VU.transcript_quality("x " * 40)["ok"])


class TestMultipart(unittest.TestCase):
    def test_than_multipart_dung_dang(self):
        ct, body = VU._multipart({"model": "t", "response_format": "text"},
                                 [("file", "a b\".mp3", b"\x00\x01", "audio/mpeg")])
        self.assertTrue(ct.startswith("multipart/form-data; boundary="))
        b = ct.split("boundary=")[1]
        self.assertIn(b'name="model"', body)
        self.assertIn(b'filename="a b.mp3"', body)   # dau nhay kep bi go
        self.assertTrue(body.endswith(f"--{b}--\r\n".encode()))
        self.assertIn(b"\x00\x01", body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
