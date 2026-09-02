#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

FILES = Path(__file__).resolve().parents[1]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(FILES / _r))

import visual_planner as VP  # noqa: E402


class VisualPlannerTest(unittest.TestCase):
    def test_metadata_fallback_is_explicitly_low_confidence(self):
        out = VP.fallback_asset({"name": "a.jpg", "kind": "image", "alt": "Toyota"})
        self.assertEqual(out["analysis_source"], "metadata_fallback")
        self.assertLess(out["confidence"], 0.5)

    def test_storyboard_fallback_keeps_voice_clock(self):
        out = VP.fallback_beats([{"at": 2, "dur": 3, "said": "Một câu"}])
        self.assertEqual(out, [{"at": 2.0, "dur": 3.0, "text": "Một câu",
                                "must_show": [], "visual_intent": "context",
                                "broll": False}])

    def test_voice_duration_is_canonical_scene_clock(self):
        self.assertEqual(VP.canonical_total([{"dur": 94.976}], 94.18), 94.18)
        self.assertEqual(VP.canonical_total([{"dur": 3.5}], 0), 3.5)

    def test_parse_json_accepts_markdown_fence(self):
        got = VP.parse_json_response('```json\n{"assets": []}\n```')
        self.assertEqual(got, {"assets": []})

    def test_exact_entity_beats_generic_related_asset(self):
        beat = {"text": "VF 3 vuon len dan dau", "must_show": ["VF 3"]}
        assets = [
            {"name": "generic.jpg", "kind": "image", "entities": ["VinFast"]},
            {"name": "vf3.jpg", "kind": "image", "entities": ["VinFast", "VF 3"]},
        ]
        got = VP.rank_assets(beat, assets)
        self.assertEqual(got[0][1]["name"], "vf3.jpg")
        self.assertGreater(got[0][0], got[1][0])

    def test_on_screen_text_is_evidence_for_exact_entity(self):
        beat = {"text": "VF 3 vuon len dan dau", "must_show": ["VF 3"]}
        assets = [{"name": "chart.jpg", "kind": "image", "entities": ["VinFast"],
                   "on_screen_text": ["VinFast VF 3", "5.564 xe"]}]
        got = VP.rank_assets(beat, assets)
        self.assertGreaterEqual(got[0][0], VP.DIRECT_MIN)

    def test_empty_scene_reuses_adjacent_verified_source_as_derived_shot(self):
        scenes = [{"src": "hero.jpg", "dur": 3.0}, {"src": "", "dur": 3.0}]
        assets = [{"name": "hero.jpg", "kind": "image", "entities": ["Toyota"]}]
        beats = [{"at": 0, "dur": 6, "text": "Một câu", "must_show": []}]
        out, stats = VP.resolve_scenes(scenes, beats, assets)
        self.assertEqual(out[1]["src"], "hero.jpg")
        self.assertEqual(out[1]["visual_quality"], "DERIVED_SHOT")
        self.assertTrue(out[1]["need"])
        self.assertEqual(stats["fallback"], 1)

    def test_must_show_without_direct_asset_is_blocked_not_contextual(self):
        scenes = [{"src": "generic.jpg", "dur": 4.0, "in": 0}]
        beats = [{"at": 0, "dur": 4, "text": "VF 3", "must_show": ["VF 3"]}]
        assets = [{"name": "generic.jpg", "kind": "image", "entities": ["VinFast"]}]
        out, stats = VP.resolve_scenes(scenes, beats, assets)
        self.assertTrue(out[0]["need"])
        self.assertEqual(out[0]["visual_quality"], "NEEDS_SOURCE")
        self.assertEqual(stats["needs_source"], 1)

    def test_reuse_same_asset_gets_virtual_treatment_not_identical_scene(self):
        scenes = [
            {"src": "vf3.jpg", "dur": 4.0, "in": 0},
            {"src": "vf3.jpg", "dur": 4.0, "in": 0},
        ]
        assets = [{"name": "vf3.jpg", "kind": "image", "entities": ["VF 3"]}]
        beats = [
            {"at": 0, "dur": 4, "must_show": ["VF 3"], "visual_intent": "hero"},
            {"at": 4, "dur": 4, "must_show": ["VF 3"], "visual_intent": "detail"},
        ]
        out, stats = VP.resolve_scenes(scenes, beats, assets)
        self.assertEqual([x["src"] for x in out], ["vf3.jpg", "vf3.jpg"])
        self.assertNotEqual(out[0].get("motion"), out[1].get("motion"))
        self.assertEqual(stats["direct"], 1)
        self.assertEqual(stats["derived"], 1)

    def test_first_scene_uses_best_hero_full_bleed_pan(self):
        scenes = [{"src": "chart.jpg", "dur": 4.0}, {"src": "detail.jpg", "dur": 4.0}]
        beats = [
            {"at": 0, "dur": 4, "text": "VF 3 dẫn đầu", "must_show": ["VF 3"],
             "visual_intent": "hero"},
            {"at": 4, "dur": 4, "text": "VF 3", "must_show": ["VF 3"],
             "visual_intent": "detail"},
        ]
        assets = [
            {"name": "chart.jpg", "kind": "image", "entities": ["VF 3"],
             "visual_type": "infographic", "hero_score": 0.2},
            {"name": "hero.jpg", "kind": "image", "entities": ["VF 3"],
             "visual_type": "vehicle photo", "hero_score": 0.95},
            {"name": "detail.jpg", "kind": "image", "entities": ["VF 3"],
             "visual_type": "vehicle photo", "hero_score": 0.7},
        ]
        out, _ = VP.resolve_scenes(scenes, beats, assets)
        self.assertEqual(out[0]["src"], "hero.jpg")
        self.assertEqual(out[0]["motion"], "pan_lr")
        self.assertEqual(out[0]["scale"], 100)
        self.assertEqual(out[0]["align"], "center")
        self.assertTrue(out[0]["full_bleed"])

    def test_diversity_prefers_distinct_asset_before_reuse(self):
        scenes = [{"src": "hero.jpg", "dur": 4.0} for _ in range(3)]
        beats = [{"at": 0, "dur": 12, "text": "VF 3", "must_show": ["VF 3"]}]
        assets = [
            {"name": "hero.jpg", "kind": "image", "entities": ["VF 3"],
             "hero_score": 0.8},
            {"name": "detail.jpg", "kind": "image", "entities": ["VF 3"],
             "hero_score": 0.7},
            {"name": "road.jpg", "kind": "image", "entities": ["VF 3"],
             "hero_score": 0.6},
        ]
        out, stats = VP.resolve_scenes(scenes, beats, assets)
        self.assertEqual([x["src"] for x in out[:3]],
                         ["hero.jpg", "detail.jpg", "road.jpg"])
        self.assertEqual(stats["derived"], 0)

    def test_same_visual_family_is_not_counted_as_new_asset(self):
        scenes = [{"src": "a.jpg", "dur": 4.0}, {"src": "b.jpg", "dur": 4.0}]
        beats = [{"at": 0, "dur": 8, "text": "VF 3", "must_show": ["VF 3"]}]
        assets = [
            {"name": "a.jpg", "kind": "image", "entities": ["VF 3"],
             "visual_family": "same-photo", "hero_score": 0.8},
            {"name": "b.jpg", "kind": "image", "entities": ["VF 3"],
             "visual_family": "same-photo", "hero_score": 0.7},
        ]
        out, stats = VP.resolve_scenes(scenes, beats, assets)
        self.assertEqual([x["src"] for x in out], ["a.jpg", "a.jpg"])
        self.assertEqual(stats["derived"], 1)

    def test_weak_alternative_breaks_adjacent_duplicate_with_review_flag(self):
        scenes = [{"src": "hero.jpg", "dur": 4.0}, {"src": "hero.jpg", "dur": 4.0}]
        beats = [{"at": 0, "dur": 8, "text": "VF 3 doanh số", "must_show": ["VF 3"]}]
        assets = [
            {"name": "hero.jpg", "kind": "image", "entities": ["VF 3"]},
            {"name": "related.jpg", "kind": "image", "entities": ["VF"]},
        ]
        out, _ = VP.resolve_scenes(scenes, beats, assets)
        self.assertEqual([x["src"] for x in out], ["hero.jpg", "related.jpg"])
        self.assertEqual(out[1]["visual_quality"], "NEEDS_REVIEW")
        self.assertTrue(out[1]["review"])

    def test_broll_skips_when_every_slot_overlaps_main_subject(self):
        scene = {"src": "main.jpg", "at": 10, "dur": 6}
        beat = {"at": 10, "dur": 6, "must_show": ["VF 3"], "broll": True}
        assets = [
            {"name": "detail.jpg", "kind": "image", "entities": ["VF 3"],
             "salient_regions": [{"x": .0, "y": .0, "w": 1.0, "h": 1.0}]},
        ]
        main = {"name": "main.jpg", "salient_regions": [{"x": .0, "y": .0, "w": 1.0, "h": 1.0}]}
        got = VP.plan_broll([scene], [beat], assets, {"main.jpg": main})
        self.assertEqual(got, [])

    def test_broll_has_gap_from_main_and_uses_distinct_asset(self):
        scene = {"src": "main.jpg", "at": 10, "dur": 6}
        beat = {"at": 10, "dur": 6, "must_show": ["VF 3"], "broll": True}
        assets = [
            {"name": "main.jpg", "kind": "image", "entities": ["VF 3"]},
            {"name": "detail.jpg", "kind": "image", "entities": ["VF 3"],
             "salient_regions": [{"x": .5, "y": .5, "w": .2, "h": .2}]},
        ]
        main = {"name": "main.jpg", "salient_regions": [{"x": .5, "y": .5, "w": .2, "h": .2}]}
        got = VP.plan_broll([scene], [beat], assets, {"main.jpg": main})
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["src"], "detail.jpg")
        self.assertGreaterEqual(got[0]["scale"], 20)
        self.assertNotEqual((got[0]["x"], got[0]["y"]), (50, 50))


if __name__ == "__main__":
    unittest.main(verbosity=2)
