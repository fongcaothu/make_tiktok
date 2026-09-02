import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "telegram_worker_tested", ROOT / "files" / "automation" / "telegram_worker.py")
TW = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TW)


BOT_SPEC = importlib.util.spec_from_file_location(
    "telegram_bot_tested", ROOT / "files" / "automation" / "telegram_bot.py")


class TimeBudgetTest(unittest.TestCase):
    """Tran subprocess ben bot phai phu duoc ngan sach ben worker.

    Vuot tran thi bot bao that bai trong khi webui van render tiep — file ra
    xong ma khong ai lay ve. Hai con so nam o hai file nen chung troi ra khoi
    nhau la chuyen da xay ra; bat dang thuc nay la cho giu chung lai.
    """

    def test_bot_timeout_covers_worker_budget_with_slack(self):
        bot = importlib.util.module_from_spec(BOT_SPEC)
        BOT_SPEC.loader.exec_module(bot)
        self.assertGreaterEqual(bot.WORKER_TIMEOUT, TW.WORKER_BUDGET + 300)

    def test_worker_budget_counts_every_blocking_wait(self):
        self.assertEqual(
            TW.WORKER_BUDGET,
            TW.IMPORT_LIMIT + TW.RENDER_LIMIT + TW.SOURCE_BUDGET
            + TW.FIXED_OVERHEAD)


class BackfillUnresolvedTest(unittest.TestCase):
    def test_fills_need_scenes_round_robin_from_images(self):
        scenes = [
            {"src": "a.jpg", "dur": 4, "in": 0},
            {"src": "", "dur": 4, "in": 0, "need": True},
            {"src": "", "dur": 4, "in": 0, "need": True},
            {"src": "", "dur": 4, "in": 0, "need": True},
        ]
        out = TW.backfill_unresolved(scenes, ["x.jpg", "y.jpg"])
        self.assertEqual([s["src"] for s in out],
                         ["a.jpg", "x.jpg", "y.jpg", "x.jpg"])
        self.assertTrue(all("need" not in s for s in out))

    def test_leaves_scenes_alone_when_no_image_pool(self):
        scenes = [{"src": "", "dur": 4, "need": True}]
        out = TW.backfill_unresolved(scenes, [])
        self.assertEqual(out, scenes)

    def test_does_not_mutate_input_list(self):
        scenes = [{"src": "", "dur": 4, "need": True}]
        TW.backfill_unresolved(scenes, ["x.jpg"])
        self.assertTrue(scenes[0]["need"])
        self.assertEqual(scenes[0]["src"], "")

    def test_leaves_already_resolved_scenes_untouched(self):
        scenes = [{"src": "a.jpg", "dur": 4, "in": 2.5}]
        out = TW.backfill_unresolved(scenes, ["x.jpg"])
        self.assertEqual(out, scenes)

    def test_diversify_uses_unused_images_before_repeating(self):
        scenes = [
            {"src": "a.jpg", "dur": 4},
            {"src": "b.jpg", "dur": 4},
            {"src": "a.jpg", "dur": 4},
            {"src": "b.jpg", "dur": 4},
        ]
        out = TW.diversify_scenes(
            scenes, ["a.jpg", "b.jpg", "c.jpg", "d.jpg"])
        self.assertEqual([s["src"] for s in out],
                         ["a.jpg", "b.jpg", "c.jpg", "d.jpg"])

    def test_repair_fills_then_diversifies_before_the_gate(self):
        """Bo doi sua-truoc-chan-sau: canh trong duoc lap, lap lien tiep bi pha,
        va visual_preflight() sau do KHONG con gi de nem."""
        scenes = [{"src": "a.jpg"}, {"src": "", "need": True}, {"src": "a.jpg"}]
        rows, matches = TW.repair_scenes(
            scenes, ["a.jpg", "b.jpg", "c.jpg"],
            [{"src": "a.jpg", "match_score": 3}, {}, {}])
        self.assertEqual([r["src"] for r in rows], ["a.jpg", "b.jpg", "c.jpg"])
        self.assertTrue(all("need" not in r for r in rows))
        TW.visual_preflight(rows, matches)

    def test_repair_drops_match_row_of_scene_it_replaced(self):
        """Hang match mo ta ANH CU. Giu lai la preflight danh truot dung canh
        vua duoc sua — day la ly do backfill mot minh khong du."""
        rows, matches = TW.repair_scenes(
            [{"src": "", "need": True}], ["x.jpg"],
            [{"src": "old.jpg", "match_score": 0, "quality": "FAIL_SAFE"}])
        self.assertEqual(rows[0]["src"], "x.jpg")
        self.assertEqual(matches[0], {})
        TW.visual_preflight(rows, matches)

    def test_repair_keeps_match_row_of_untouched_scene(self):
        rows, matches = TW.repair_scenes(
            [{"src": "a.jpg"}], ["a.jpg"],
            [{"src": "a.jpg", "match_score": 0}])
        self.assertEqual(matches[0]["match_score"], 0)
        with self.assertRaisesRegex(RuntimeError, "khong khop claim|không khớp claim"):
            TW.visual_preflight(rows, matches)

    def test_repair_clears_stale_visual_family_of_replaced_scene(self):
        """Doi src ma giu `visual_family` cu thi phep do lap lien tiep dua tren
        mot gia tri khong con mo ta canh do nua."""
        rows, _ = TW.repair_scenes(
            [{"src": "a.jpg", "visual_family": "fam-a"},
             {"src": "a.jpg", "visual_family": "fam-a"}],
            ["a.jpg", "b.jpg"], [])
        self.assertEqual(rows[1]["src"], "b.jpg")
        self.assertNotIn("visual_family", rows[1])

    def test_repair_does_not_mutate_input(self):
        scenes = [{"src": "", "need": True}]
        TW.repair_scenes(scenes, ["x.jpg"], [])
        self.assertEqual(scenes[0]["src"], "")
        self.assertTrue(scenes[0]["need"])

    def test_diversify_does_not_mutate_input(self):
        scenes = [{"src": "a.jpg"}, {"src": "a.jpg"}]
        TW.diversify_scenes(scenes, ["a.jpg", "b.jpg"])
        self.assertEqual(scenes[1]["src"], "a.jpg")


    def test_visual_review_draft_clears_only_existing_source_need_flag(self):
        scenes = [
            {"src": "verified.jpg", "need": True,
             "visual_quality": "NEEDS_SOURCE"},
            {"src": "", "need": True,
             "visual_quality": "NEEDS_SOURCE"},
        ]
        out = TW.renderable_visual_scenes(scenes, allow_review=True)
        self.assertNotIn("need", out[0])
        self.assertEqual(out[0]["visual_quality"], "NEEDS_REVIEW")
        self.assertTrue(out[0]["review"])
        self.assertTrue(out[1]["need"])

    def test_visual_review_draft_does_not_block_render(self):
        self.assertFalse(TW.visual_plan_gate({"needs_source": 5}, allow_review=True))
        with self.assertRaisesRegex(RuntimeError, "5"):
            TW.visual_plan_gate({"needs_source": 5}, allow_review=False)

    def test_acquire_retries_transient_invalid_folder(self):
        TW.AUTOMATION_FOLDER = ""
        TW.AUTOMATION_TOKEN = ""
        TW.AUTOMATION_STOP = None
        with (patch.object(TW, "request", side_effect=[
                    RuntimeError("folder khong hop le"), {"token": "tok"}]) as req,
              patch.object(TW.time, "sleep") as pause):
            TW.acquire_automation("/tmp/project", "job-1")
        self.assertEqual(req.call_count, 2)
        pause.assert_called_once_with(0.5)
        self.assertEqual(TW.AUTOMATION_TOKEN, "tok")
        TW.AUTOMATION_STOP.set()

    def test_waits_long_enough_for_local_model(self):
        with patch.object(TW, "request", return_value={"text": "Bản viết mới"}) as req:
            self.assertEqual(TW.rewrite_script("Bản gốc", "Tiêu đề", "Báo"),
                             "Bản viết mới")
        self.assertEqual(req.call_args.kwargs["timeout"], 600)

    def test_ai_error_does_not_fallback_to_original_article(self):
        with patch.object(TW, "request", side_effect=TimeoutError("quá chậm")):
            with self.assertRaisesRegex(RuntimeError, "AI viết lại lời đọc thất bại"):
                TW.rewrite_script("Bản gốc", "Tiêu đề", "Báo")

    def test_empty_ai_output_is_an_error(self):
        with patch.object(TW, "request", return_value={"text": ""}):
            with self.assertRaisesRegex(RuntimeError, "nội dung rỗng"):
                TW.rewrite_script("Bản gốc", "Tiêu đề", "Báo")

    def test_normal_flow_still_requires_ai_rewrite(self):
        with patch.object(TW, "rewrite_script", return_value="Bản viết mới") as rewrite:
            out = TW.narration_script("Bản gốc", "Tiêu đề", "Báo")
        self.assertEqual(out, "Bản viết mới")
        rewrite.assert_called_once_with("Bản gốc", "Tiêu đề", "Báo")

    def test_hook_fallback_skips_ai_and_uses_safe_script(self):
        raw = "Một nội dung rất dài " * 100
        with patch.object(TW, "rewrite_script") as rewrite:
            out = TW.narration_script(raw, "Tiêu đề", "Báo", True)
        rewrite.assert_not_called()
        self.assertLessEqual(len(out), 901)
        self.assertTrue(out.endswith("."))

    def test_fallback_source_queries_include_claim_sentences(self):
        rows = TW.fallback_source_queries(
            "Cảnh báo thẻ ngân hàng",
            "Kẻ gian đánh tráo chip trên thẻ. Công an Cà Mau khuyến cáo người dân.")
        self.assertTrue(any("đánh tráo chip" in row for row in rows))
        self.assertTrue(any("Công an Cà Mau" in row for row in rows))

    def test_scene_query_variants_use_the_claim_not_only_article_title(self):
        rows = TW.scene_query_variants({
            "voice": "Kẻ gian tháo chip thẻ ngân hàng để làm thẻ giả.",
            "at": 3.0, "dur": 4.0}, "Cảnh báo thủ đoạn lừa đảo mới")
        self.assertIn("thẻ ngân hàng giả", rows)
        self.assertTrue(any("chip" in row and "thẻ" in row for row in rows))

    def test_scene_query_variants_include_article_topic_anchor(self):
        rows = TW.scene_query_variants(
            {"voice": "Nhân viên yêu cầu khách đưa thẻ để thanh toán."},
            "Cảnh báo đánh tráo chip thẻ ngân hàng")
        self.assertTrue(any("thẻ ngân hàng" in row for row in rows))

    def test_scene_queries_keep_the_timestamp_for_source_matching(self):
        rows = TW.scene_query_payloads([
            {"at": 3.0, "dur": 4.0, "voice": "Tháo chip thẻ ngân hàng để làm thẻ giả."}
        ], "Cảnh báo")
        self.assertEqual(rows[0]["at"], 3.0)
        self.assertEqual(rows[0]["dur"], 4.0)
        self.assertIn("thẻ ngân hàng giả", rows[0]["queries"])

    def test_visual_preflight_rejects_adjacent_visual_repeat(self):
        with self.assertRaisesRegex(RuntimeError, "lặp visual liên tiếp"):
            TW.visual_preflight([
                {"src": "a.jpg", "visual_family": "fam-a"},
                {"src": "b.jpg", "visual_family": "fam-a"},
            ])

    def test_visual_preflight_rejects_unresolved_scene(self):
        with self.assertRaisesRegex(RuntimeError, "chưa có source"):
            TW.visual_preflight([{"src": "", "need": True}])

    def test_visual_preflight_rejects_zero_claim_match(self):
        with self.assertRaisesRegex(RuntimeError, "không khớp claim"):
            TW.visual_preflight(
                [{"src": "a.jpg"}], [{"src": "a.jpg", "match_score": 0}])

    def test_original_sources_skip_external_search_when_every_claim_is_covered(self):
        self.assertTrue(TW.original_sources_sufficient({
            "scenes": [{"src": "a.jpg"}, {"src": "b.jpg"}],
            "fallback": 0,
            "scene_matches": [
                {"src": "a.jpg", "match_score": 3},
                {"src": "b.jpg", "match_score": 2},
            ]}, [{"name": "a.jpg"}, {"name": "b.jpg"}]))

    def test_original_sources_are_not_sufficient_for_adjacent_repeat(self):
        self.assertFalse(TW.original_sources_sufficient({
            "scenes": [{"src": "a.jpg"}, {"src": "a.jpg"}],
            "fallback": 0,
            "scene_matches": [
                {"src": "a.jpg", "match_score": 3},
                {"src": "a.jpg", "match_score": 3},
            ]}, [{"name": "a.jpg"}]))

    def test_only_uncovered_scene_claims_are_sent_to_external_search(self):
        claims = [
            {"index": 0, "at": 0, "dur": 4, "voice": "A"},
            {"index": 1, "at": 4, "dur": 4, "voice": "B"},
        ]
        missing = TW.scene_claims_needing_sources({
            "scenes": [{"src": "a.jpg"}, {"src": ""}],
            "fallback": 1,
            "scene_matches": [
                {"src": "a.jpg", "match_score": 3},
                {"src": "", "match_score": 0},
            ]}, claims, [{"name": "a.jpg"}])
        self.assertEqual([x["index"] for x in missing], [1])

    def test_visual_preflight_accepts_distinct_visual_families(self):
        out = TW.visual_preflight([
            {"src": "a.jpg", "visual_family": "fam-a"},
            {"src": "b.jpg", "visual_family": "fam-b"},
        ])
        self.assertEqual(out["adjacent_repeats"], 0)
        self.assertEqual(out["unique_visual_families"], 2)

if __name__ == "__main__":
    unittest.main()
