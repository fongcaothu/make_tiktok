#!/usr/bin/env python3
"""
Kiem phan Facebook NAM TRONG webui.py: job, cache, huy, va — quan trong khong
kem — nhung duong CU khong bi anh huong.

    python3 files/tests/test_facebook_webui.py

Khong mang, khong khoa API, khong dung project cua nguoi dung. FB_CACHE bi tro
sang mot thu muc tam ngay o setUp, nen khong lan nao dung toi
~/Library/Caches that.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(HERE.parent / _r))

import webui as W                                               # noqa: E402
import facebook_import as FBI                                   # noqa: E402
import video_understand as VU                                   # noqa: E402

# webui.py chi gan ENGINE trong main(). Moi ham dung ENGINE (collect,
# probe_duration...) deu di qua bien do — khong gan thi chung nem AttributeError
# ma khong noi vi sao.
if getattr(W, "ENGINE", None) is None:
    W.ENGINE = W.load_engine(HERE.parent / "engine" / "make_tiktok.py")
W.START_DIR = Path(tempfile.gettempdir()).resolve()

CAPTION_DAI = (
    "Sang 22/8, luc luong cuu ho da tiep can duoc khu vuc sat lo tai xa Muong "
    "Hoa, dua 12 nguoi dan ra ngoai an toan. Vu sat lo xay ra khoang 4h sang, "
    "vui lap mot doan duong dai gan 80 met va lam hu hong 3 ngoi nha. Chinh "
    "quyen da di doi 45 ho dan den noi tam tru va du kien thong duong 23/8.")

URL = "https://www.facebook.com/tintuc/videos/vid1"


def art_stub(caption):
    return {"url": URL, "canonical": URL, "title": "Sat lo Muong Hoa",
            "site": "Bao Tin Tuc", "page_name": "Bao Tin Tuc",
            "date": "2026-08-22", "post_id": "post1", "caption": caption,
            "text": caption, "source": "facebook",
            "caption_check": FBI.caption_quality(caption),
            "images": [], "videos": []}


class FbBase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fbw_"))
        self.old_cache, W.FB_CACHE = W.FB_CACHE, self.tmp / "cache"
        W.FB_CACHE.mkdir(parents=True, exist_ok=True)
        self.old_ai = dict(W.AI)
        W.AI = {"key": "sk-test", "model": "m", "transcribe_model": "t",
                "vision_model": "v"}
        self.old_rewrite_ai = dict(W.REWRITE_AI)
        W.REWRITE_AI = {"provider": "gemini", "gemini_key": "AIza-test",
                        "gemini_model": W.GEMINI_MODEL}
        self.old_jobs = dict(W.JOBS)
        # Moi thu di ra ngoai deu bi chan. Bat cu lan goi nao khong duoc stub
        # se lam bai kiem HONG chu khong lang le di ra mang.
        self.n_dl = self.n_understand = self.n_ai = 0
        self._dl, self._un, self._call = (FBI.download_video,
                                          VU.understand_video, W._gemini_call)

        def dl(url, dest, **k):
            self.n_dl += 1
            d = Path(dest); d.mkdir(parents=True, exist_ok=True)
            f = d / "video.mp4"
            if not f.exists():
                f.write_bytes(b"FAKEMP4" + bytes(64))
            return f

        def un(video, workdir, api, caption_ok, **k):
            self.n_understand += 1
            stop = k.get("stop")
            if stop and stop():
                raise VU.AnalysisError("cancelled")
            return {"steps": ["tach_audio", "transcription"], "errors": [],
                    "media": {"duration": 30.0, "has_audio": True},
                    "transcript": VU.transcript_quality("x " * 60),
                    "visual": None}

        def call(sys_prompt, user_msg, *_args, **_kwargs):
            self.n_ai += 1
            self.last_prompt = (sys_prompt, user_msg)
            return json.dumps(self.ai_reply)

        self.ai_reply = {"script": "Sang 22/8, [12 nguoi] da duoc dua ra ngoai.",
                         "hook": "12 NGUOI THOAT KHOI VU SAT LO",
                         "needs_review": False, "missing": []}
        FBI.download_video, VU.understand_video, W._gemini_call = dl, un, call

    def tearDown(self):
        FBI.download_video, VU.understand_video, W._gemini_call = (
            self._dl, self._un, self._call)
        W.FB_CACHE = self.old_cache
        W.AI = self.old_ai
        W.REWRITE_AI = self.old_rewrite_ai
        W.JOBS.clear(); W.JOBS.update(self.old_jobs)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_job(self, art, vids, wait=12):
        jid = "t" + str(len(W.JOBS))
        W.JOBS[jid] = {"status": "queued", "progress": 0, "log": [],
                       "outputs": [], "proc": None, "cancel": False,
                       "kind": "fbanalyze", "folders": [], "saved": [],
                       "result": None}
        W.run_fb_analyze_job(jid, art["url"], vids, art)
        return W.JOBS[jid]


# ============================================ 1. caption du -> khong phan tich
class TestCaptionDu(FbBase):
    def test_khong_tai_khong_nghe_khong_xem(self):
        job = self.run_job(art_stub(CAPTION_DAI),
                           [{"url": URL, "id": "vid1"}])
        self.assertEqual(job["status"], "done")
        self.assertEqual(self.n_dl, 0)              # KHONG tai video
        self.assertEqual(self.n_understand, 0)      # KHONG nghe, KHONG xem
        self.assertEqual(self.n_ai, 1)              # dung MOT lan viet lai
        self.assertFalse(job["result"]["script"]["needs_review"])
        self.assertIn("12 nguoi", job["result"]["script"]["script"])

    def test_goi_bang_chung_giu_caption_lam_bang_chung_chinh(self):
        self.run_job(art_stub(CAPTION_DAI), [])
        ev = json.loads(self.last_prompt[1])
        self.assertIn("Muong Hoa", ev["original_caption"])
        self.assertEqual(ev["audio_transcript"], "")
        self.assertEqual(ev["visual_observations"], [])
        self.assertEqual(ev["source_url"], URL)
        self.assertEqual(ev["page_name"], "Bao Tin Tuc")
        self.assertEqual(ev["published_at"], "2026-08-22")


# ================================== 2. caption ngan -> tai MOT lan, phan tich
class TestCaptionNgan(FbBase):
    def test_tai_dung_mot_lan_roi_phan_tich(self):
        job = self.run_job(art_stub("Xem ngay 😱 #viral"),
                           [{"url": URL, "id": "vid1"}])
        self.assertEqual(job["status"], "done")
        self.assertEqual(self.n_dl, 1)
        self.assertEqual(self.n_understand, 1)
        self.assertEqual(self.n_ai, 1)
        ev = json.loads(self.last_prompt[1])
        self.assertTrue(ev["audio_transcript"])     # transcript vao goi bang chung

    def test_ap_dung_KHONG_tai_lai_video(self):
        """Loi hua 'mot lan tai cho ca hai buoc' — do bang bo dem."""
        vid = {"url": URL, "id": "vid1", "alt": "sat lo"}
        self.run_job(art_stub("Xem ngay 😱 #viral"), [vid])
        self.assertEqual(self.n_dl, 1)
        folder = self.tmp / "proj"; folder.mkdir()
        row = W.fb_take_video(URL, vid, folder, "bai", 1)
        # download_video() that se tra lai ban trong staging; o day bo dem cho
        # thay no khong he tai them mot lan nao ca.
        self.assertEqual(self.n_dl, 2)   # goi lai, nhung...
        self.assertTrue(Path(row["path"]).is_file())
        self.assertEqual(row["kind"], "video")
        # ...va ban that thi tra ve file da co san chu khong tai lai: kiem
        # bang chinh download_video() that tren thu muc da co file.
        FBI.download_video = self._dl
        vdir = W.fb_video_dir(URL, vid)
        got = FBI.download_video(URL, vdir, on_log=lambda *_: None)
        self.assertEqual(got, vdir / "video.mp4")


# =============================================== 4. khong du -> khong tao Voice
class TestKhongDu(FbBase):
    def test_needs_review_thi_script_rong(self):
        self.ai_reply = {"script": "Mot vu tai nan xay ra o dau do.",
                         "hook": "", "needs_review": True,
                         "missing": ["Khong ro dia diem", "Khong ro thoi gian"]}
        job = self.run_job(art_stub("Xem ngay"), [{"url": URL, "id": "v"}])
        sc = job["result"]["script"]
        self.assertTrue(sc["needs_review"])
        # Ban do doan KHONG duoc di tiep: no se thanh VOICE_CONTENT roi vao TTS
        self.assertEqual(sc["script"], "")
        self.assertEqual(len(sc["missing"]), 2)

    def test_script_rong_cung_la_needs_review(self):
        self.ai_reply = {"script": "  ", "needs_review": False}
        job = self.run_job(art_stub("Xem ngay"), [{"url": URL, "id": "v"}])
        self.assertTrue(job["result"]["script"]["needs_review"])

    def test_json_hong_thi_bao_loi_chu_khong_lay_bua(self):
        W._gemini_call = lambda *a, **_k: "Xin loi, toi khong the viet bai nay."
        job = self.run_job(art_stub("Xem ngay"), [{"url": URL, "id": "v"}])
        self.assertEqual(job["status"], "error")
        self.assertIsNone(job["result"]["script"])
        # Phan da phan tich duoc thi GIU LAI — khong bat chay lai tu dau
        self.assertEqual(len(job["result"]["per_video"]), 1)


# ================================================= 5. cache -> khong lam lai
class TestCache(FbBase):
    def test_lan_hai_khong_nghe_lai_khong_xem_lai(self):
        vids = [{"url": URL, "id": "vid1"}]
        art = art_stub("Xem ngay 😱")
        self.run_job(art, vids)
        self.assertEqual(self.n_understand, 1)
        self.run_job(art, vids)
        self.assertEqual(self.n_understand, 1)      # <- khong tang
        self.assertEqual(self.n_ai, 2)              # chi viet lai la chay lai

    def test_van_tay_la_SHA_CUA_FILE_khong_phai_url(self):
        vids = [{"url": URL, "id": "vid1"}]
        art = art_stub("Xem ngay 😱")
        self.run_job(art, vids)
        # Facebook thay video trong cung mot bai — URL khong doi, file thi doi.
        (W.fb_video_dir(URL, vids[0]) / "video.mp4").write_bytes(b"KHAC HAN")
        self.run_job(art, vids)
        self.assertEqual(self.n_understand, 2)      # phai phan tich lai

    def test_doi_model_thi_cache_het_han(self):
        vids = [{"url": URL, "id": "vid1"}]
        art = art_stub("Xem ngay 😱")
        self.run_job(art, vids)
        W.AI["vision_model"] = "model-khac"
        self.run_job(art, vids)
        self.assertEqual(self.n_understand, 2)

    def test_cache_khong_giu_khoa_api_hay_cookie(self):
        vids = [{"url": URL, "id": "vid1"}]
        self.run_job(art_stub("Xem ngay 😱"), vids)
        blob = "\n".join(
            p.read_text(encoding="utf-8")
            for p in W.FB_CACHE.rglob("*.json"))
        self.assertNotIn("sk-test", blob)
        self.assertNotIn("authorization", blob.lower())
        self.assertNotIn("cookie", blob.lower())


# ================================================== 6. huy -> don, khong mat
class TestHuy(FbBase):
    def test_huy_don_staging_khong_dung_toi_project(self):
        folder = self.tmp / "proj"; folder.mkdir()
        (folder / "bai-01.jpg").write_bytes(b"anh da ban giao")
        vids = [{"url": URL, "id": "vid1"}]
        jid = "huy1"
        W.JOBS[jid] = {"status": "queued", "progress": 0, "log": [],
                       "outputs": [], "proc": None, "cancel": True,
                       "kind": "fbanalyze", "folders": [], "saved": [],
                       "result": None}
        W.run_fb_analyze_job(jid, URL, vids, art_stub("Xem ngay 😱"))
        job = W.JOBS[jid]
        self.assertEqual(job["status"], "cancelled")
        self.assertEqual(self.n_ai, 0)              # khong goi API sau khi huy
        # File tam CUA JOB bi don sach — fb_post_dir() tu tao lai thu muc khi
        # duoc goi, nen phai do bang chinh duong dan chu dung goi lai no.
        import hashlib
        key = hashlib.sha256(
            FBI.normalize_url(URL).encode("utf-8")).hexdigest()[:16]
        self.assertFalse((W.FB_CACHE / key).exists())
        # ...con media da ban giao vao project thi con nguyen
        self.assertTrue((folder / "bai-01.jpg").is_file())

    def test_khong_de_lai_tien_trinh(self):
        vids = [{"url": URL, "id": "vid1"}]
        jid = "huy2"
        W.JOBS[jid] = {"status": "queued", "progress": 0, "log": [],
                       "outputs": [], "proc": None, "cancel": True,
                       "kind": "fbanalyze", "folders": [], "saved": [],
                       "result": None}
        W.run_fb_analyze_job(jid, URL, vids, art_stub("Xem ngay 😱"))
        self.assertIsNone(W.JOBS[jid]["proc"])
        self.assertEqual(W.JOBS[jid]["progress"], 100)


# ============================================ 8. khong co khoa -> khoa dung AI
class TestKhongKhoa(FbBase):
    def test_media_van_lay_duoc_chi_AI_bi_khoa(self):
        W.AI = {"key": "", "model": "m"}
        st = W.fb_status()
        self.assertTrue(st["ready"])          # van doc duoc bai (co yt-dlp)
        self.assertFalse(st["ai"])            # nhung khong phan tich duoc
        self.assertIn("OpenAI", st["ai_why"])
        job = self.run_job(art_stub(CAPTION_DAI), [])
        self.assertEqual(job["status"], "error")
        self.assertIn("OpenAI", (job["log"] or [""])[-1])
        self.assertEqual(self.n_ai, 0)


# ================================== 9-12. duong CU khong duoc dong toi
class TestKhongPhaVoDuongCu(unittest.TestCase):
    def test_media_segment_analysis_requires_explicit_gate(self):
        self.assertFalse(W.want_media_segments({}))
        self.assertFalse(W.want_media_segments({"fb": {"url": URL}}))
        self.assertFalse(W.want_media_segments(
            {"smart_match": True, "media_only": True}))
        self.assertTrue(W.want_media_segments({"smart_match": True}))

    def test_article_fetch_va_src_url_con_nguyen(self):
        self.assertTrue(callable(W.ART.fetch_article))
        self.assertTrue(callable(W.video_from_url))
        self.assertTrue(callable(W.ai_rewrite))
        self.assertTrue(callable(W.split_marks))

    def test_link_bao_thuong_khong_bi_facebook_bat(self):
        for u in ("https://vnexpress.net/abc-123.html",
                  "https://www.youtube.com/watch?v=abc",
                  "https://www.tiktok.com/@a/video/123"):
            self.assertFalse(FBI.is_facebook_url(u), u)

    def test_facebook_khong_doi_luat_dat_ten_source(self):
        self.assertEqual(W.safe_src_stem("clip_tiktok hay"), "clip-tiktok hay")
        self.assertTrue(W.safe_src_stem("hookabc").startswith("src-"))

    def test_thu_muc__facebook_khong_bi_nhat_thanh_canh(self):
        """`_facebook/` bat dau bang `_` nen collect() khong quet toi — day la
        dieu duy nhat giu cho JSON phan tich khong thanh mot canh video."""
        d = Path(tempfile.mkdtemp(prefix="fbcol_"))
        try:
            (d / "anh.jpg").write_bytes(b"x")
            fb = d / "_facebook"; fb.mkdir()
            (fb / "source.json").write_text("{}", encoding="utf-8")
            (fb / "transcript.json").write_text("{}", encoding="utf-8")
            hook, voice, music, sources, nguon, bg = W.ENGINE.collect(d)
            names = [Path(s).name for s in sources]
            self.assertIn("anh.jpg", names)
            self.assertEqual([n for n in names if "json" in n], [])
            self.assertEqual(len(sources), 1)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_plan_json_giu_dung_can_cuoc_project(self):
        d = Path(tempfile.mkdtemp(prefix="fbplan_"))
        try:
            W.init_project(d)
            doc = W.project_doc(d)
            self.assertIsNotNone(doc)
            pid = doc["project_id"]
            (d / "_facebook").mkdir()
            (d / "_facebook" / "source.json").write_text("{}", encoding="utf-8")
            self.assertTrue(W.is_project(d))
            self.assertEqual(W.project_doc(d)["project_id"], pid)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestFbStore(FbBase):
    def test_ghi_ho_so_va_khong_ro_ri_bi_mat(self):
        vids = [{"url": URL, "id": "vid1"}]
        job = self.run_job(art_stub("Xem ngay 😱"), vids)
        folder = self.tmp / "proj2"; folder.mkdir()
        res = W.fb_read_analysis(URL)
        self.assertIsNotNone(res)
        d = W.fb_store(folder, art_stub("Xem ngay 😱"), res["per_video"],
                       res["evidence"], res["script"])
        self.assertTrue(d.name.startswith("_"))
        for f in ("source.json", "transcript.json", "visual-summary.json",
                  "analysis.json"):
            self.assertTrue((d / f).is_file(), f)
        src = json.loads((d / "source.json").read_text(encoding="utf-8"))
        self.assertEqual(src["url"], URL)
        self.assertEqual(src["schema"], W.FB_SCHEMA)
        blob = "\n".join((d / f).read_text(encoding="utf-8") for f in
                         ("source.json", "transcript.json",
                          "visual-summary.json", "analysis.json"))
        self.assertNotIn("sk-test", blob)
        # Anh keyframe base64 khong duoc nam trong ho so
        self.assertNotIn("data:image", blob)

    def test_prune_giu_so_bai_co_han(self):
        for i in range(14):
            d = W.FB_CACHE / f"p{i:02d}"
            d.mkdir(parents=True, exist_ok=True)
            # mtime tang dan de thu tu "moi nhat" xac dinh duoc
            import os
            os.utime(d, (1000 + i, 1000 + i))
        W.fb_prune_cache(keep=5)
        left = sorted(p.name for p in W.FB_CACHE.iterdir() if p.is_dir())
        self.assertEqual(len(left), 5)
        self.assertIn("p13", left)
        self.assertNotIn("p00", left)


if __name__ == "__main__":
    unittest.main(verbosity=2)
