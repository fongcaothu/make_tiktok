#!/usr/bin/env python3
"""Deterministic visual planning for article voice timelines.

AI supplies asset annotations and visual beats; this module validates and resolves
those annotations without making network calls.  Keeping the resolver pure makes
it testable and prevents a model from directly writing unsafe timeline geometry.
"""
from __future__ import annotations

import json
import re
import unicodedata


MOTIONS = ("still", "zoom_in", "zoom_out", "drift_l2r", "drift_r2l")
DIRECT_MIN = 5.0
BROLL_MIN = 3.5


def canonical_total(scene_rows, voice_dur):
    """Use the rendered voice duration as the scene clock when available."""
    try:
        voice = float(voice_dur or 0)
    except (TypeError, ValueError):
        voice = 0.0
    if voice > 0:
        return round(voice, 3)
    return round(sum(float(x.get("dur") or 0) for x in scene_rows or []
                     if isinstance(x, dict)), 3)


def fallback_asset(row):
    """Make an explicit low-confidence annotation when AI is temporarily down."""
    row = dict(row or {})
    return dict(row, visual_type=row.get("kind") or "unknown",
                observations=[row.get("alt") or row.get("name") or ""],
                confidence=0.25, analysis_source="metadata_fallback")


def fallback_beats(segments):
    """Keep voice timestamps intact when the storyboard model is unavailable."""
    out = []
    for row in segments or []:
        if not isinstance(row, dict) or not (row.get("said") or row.get("text")):
            continue
        try:
            at, dur = float(row.get("at") or 0), float(row.get("dur") or 0)
        except (TypeError, ValueError):
            continue
        out.append({"at": max(0.0, at), "dur": max(0.1, dur),
                    "text": str(row.get("said") or row.get("text") or ""), "must_show": [],
                    "visual_intent": "context", "broll": False})
    return out


def terms(text):
    value = unicodedata.normalize("NFD", str(text or ""))
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    value = value.replace("đ", "d").replace("Đ", "d").lower()
    return [x for x in re.findall(r"[a-z0-9]+", value)
            if len(x) > 1 or x.isdigit()]


def parse_json_response(text):
    """Parse JSON from a model response, tolerating one markdown fence."""
    raw = str(text or "").strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
        raw = re.sub(r"\s*```$", "", raw).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        decoder = json.JSONDecoder()
        for i, char in enumerate(raw):
            if char not in "[{":
                continue
            try:
                value, _ = decoder.raw_decode(raw[i:])
                return value
            except json.JSONDecodeError:
                continue
    raise ValueError("Model visual tra ve khong phai JSON hop le.")


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return [value]


def asset_text(asset):
    values = []
    for key in ("name", "alt", "caption", "title", "article_title",
                "visual_type", "observations", "on_screen_text", "entities",
                "tags", "subjects", "objects"):
        values.extend(str(x) for x in _as_list(asset.get(key)) if x is not None)
    return " ".join(values)


def _phrase_set(values):
    return {" ".join(terms(v)) for v in _as_list(values) if terms(v)}


def rank_assets(beat, assets):
    """Return ``[(score, asset), ...]`` with entity matches weighted highest."""
    beat = beat if isinstance(beat, dict) else {}
    wanted = set(terms(beat.get("text") or beat.get("claim") or ""))
    must = _phrase_set(beat.get("must_show") or beat.get("entities"))
    out = []
    for order, asset in enumerate(assets or []):
        if not isinstance(asset, dict) or not asset.get("name"):
            continue
        text_terms = set(terms(asset_text(asset)))
        phrases = _phrase_set(
            list(_as_list(asset.get("entities")))
            + list(_as_list(asset.get("subjects")))
            + list(_as_list(asset.get("on_screen_text")))
            + list(_as_list(asset.get("caption")))
            + list(_as_list(asset.get("alt"))))
        score = 0.0
        for phrase in must:
            pterms = set(phrase.split())
            if phrase in phrases:
                score += 8.0
            elif pterms and pterms <= text_terms:
                score += 4.0
        common = wanted & text_terms
        score += min(4.0, float(len(common)))
        score += sum(1.0 for x in common if x.isdigit())
        if beat.get("visual_intent") and set(terms(beat["visual_intent"])) & text_terms:
            score += 0.5
        out.append((score, asset, order))
    out.sort(key=lambda item: (-item[0], item[2]))
    return out


def _beat_for(at, beats):
    rows = [b for b in beats or [] if isinstance(b, dict)]
    if not rows:
        return {}
    return min(rows, key=lambda b: abs(float(b.get("at") or 0) - at))


def _motion_for(index, intent=""):
    options = list(MOTIONS[1:])
    if "detail" in str(intent).lower() or "close" in str(intent).lower():
        options = ["zoom_in", "drift_l2r", "zoom_out", "drift_r2l"]
    return options[index % len(options)]


def _asset_key(asset):
    """Identity of a visual, independent of a renamed/cropped duplicate file."""
    asset = asset if isinstance(asset, dict) else {}
    return str(asset.get("visual_family") or asset.get("sha16")
               or asset.get("name") or "")


def _number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _hero_score(asset):
    """Score opening-frame suitability, not just semantic relevance."""
    asset = asset if isinstance(asset, dict) else {}
    score = max(0.0, min(1.0, _number(asset.get("hero_score"), .5)))
    kind = str(asset.get("visual_type") or "").lower()
    if any(word in kind for word in ("infographic", "chart", "screenshot", "text-heavy")):
        score -= .45
    if asset.get("kind") == "video":
        score -= .05
    return score


def _eligible_ranked(ranked, beat):
    must = _phrase_set(beat.get("must_show") or beat.get("entities"))
    return [row for row in ranked
            if row[0] >= (DIRECT_MIN if must else 1.0)]


def _choose_asset(index, beat, ranked, recent_keys, recent_kinds):
    """Choose a verified candidate while treating visual diversity as a cost."""
    eligible = _eligible_ranked(ranked, beat)
    if not eligible:
        return 0.0, None
    if index == 0:
        # The first frame is a hero decision. A chart can match the claim yet be
        # a poor opener; prefer a strong, clean illustration among verified hits.
        eligible.sort(key=lambda row: (-row[0] - 3.0 * _hero_score(row[1]),
                                       -row[0], row[2]))
        return eligible[0][0], eligible[0][1]
    fresh = [row for row in eligible if _asset_key(row[1]) not in recent_keys]
    if fresh:
        # If both a photo and a video prove the same beat, alternate media types.
        type_fresh = [row for row in fresh
                      if str(row[1].get("kind") or "") not in recent_kinds]
        if type_fresh:
            fresh = type_fresh
        fresh.sort(key=lambda row: (-row[0], row[2]))
        return fresh[0][0], fresh[0][1]
    return eligible[0][0], eligible[0][1]


def resolve_scenes(scenes, beats, assets):
    """Resolve scenes with claim safety, hero-first framing and real diversity."""
    out = []
    previous = None
    recent_keys = []
    recent_kinds = []
    uses = {}
    stats = {"direct": 0, "derived": 0, "contextual": 0,
             "fallback": 0, "needs_source": 0, "total": 0}
    at = 0.0
    fallback_src = next((str(x.get("src")) for x in (scenes or [])
                         if isinstance(x, dict) and x.get("src")), None)
    for index, raw in enumerate(scenes or []):
        scene = dict(raw)
        dur = max(0.0, float(scene.get("dur") or 0))
        beat = _beat_for(at + dur / 2.0, beats)
        ranked = rank_assets(beat, assets)
        score, chosen = _choose_asset(index, beat, ranked,
                                      set(recent_keys), set(recent_kinds))
        weak_review = False
        chosen_key = _asset_key(chosen) if chosen else ""
        previous_key = _asset_key(next(
            (a for a in assets or [] if a.get("name") == previous), {}))
        if chosen and previous_key and chosen_key == previous_key:
            # A renamed/cropped copy of the previous frame is still a duplicate.
            alternatives = [row for row in _eligible_ranked(ranked, beat)
                            if _asset_key(row[1]) not in set(recent_keys)]
            if alternatives:
                score, chosen = _choose_asset(index, beat, alternatives,
                                              set(recent_keys), set(recent_kinds))
                chosen_key = _asset_key(chosen)
            else:
                # Break an adjacent duplicate if a weaker but related asset
                # exists. It is explicitly review-only, never a direct match.
                weak = [row for row in ranked
                        if row[0] > 0 and _asset_key(row[1]) not in set(recent_keys)]
                if weak:
                    score, chosen, _ = weak[0]
                    chosen_key = _asset_key(chosen)
                    weak_review = True
        required = DIRECT_MIN if _phrase_set(
            beat.get("must_show") or beat.get("entities")) else 1.0
        accepted = score >= required or weak_review
        if chosen and accepted:
            scene["src"] = chosen["name"]
            scene["in"] = 0.0
            if weak_review:
                scene["visual_quality"] = "NEEDS_REVIEW"
                scene["review"] = True
                stats["needs_source"] += 1
            else:
                scene["visual_quality"] = "DIRECT_MATCH"
                stats["direct"] += 1
            uses[chosen_key] = uses.get(chosen_key, 0) + 1
            if not weak_review and previous_key and chosen_key == previous_key:
                scene["motion"] = _motion_for(index, beat.get("visual_intent"))
                scene["visual_quality"] = "DERIVED_SHOT"
                stats["direct"] -= 1
                stats["derived"] += 1
            if index == 0:
                scene["motion"] = "pan_lr"
                scene["scale"] = 100
                scene["align"] = "center"
                scene["full_bleed"] = True
            previous = scene["src"]
            recent_keys.append(chosen_key)
            recent_kinds.append(str(chosen.get("kind") or ""))
            recent_keys = recent_keys[-3:]
            recent_kinds = recent_kinds[-2:]
        elif scene.get("src") and not beat.get("must_show"):
            scene["visual_quality"] = "CONTEXTUAL"
            stats["contextual"] += 1
            previous = scene.get("src")
        elif not scene.get("src") and (previous or fallback_src):
            scene["src"] = previous or fallback_src
            scene["need"] = True
            scene["visual_quality"] = "DERIVED_SHOT"
            scene["motion"] = _motion_for(index, "fallback")
            stats["fallback"] += 1
            previous = scene["src"]
        else:
            scene["need"] = True
            scene["visual_quality"] = "NEEDS_SOURCE"
            stats["needs_source"] += 1
        out.append(scene)
        at += dur
    stats["total"] = len(out)
    return out, stats


def _rect(x, y, w, h):
    return (max(0.0, x - w / 2), max(0.0, y - h / 2),
            min(1.0, x + w / 2), min(1.0, y + h / 2))


def _overlap(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    if inter <= 0:
        return 0.0
    area = max(1e-9, (a[2] - a[0]) * (a[3] - a[1]))
    return inter / area


def _salient(meta):
    rows = [] if not isinstance(meta, dict) else meta.get("salient_regions")
    out = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        try:
            x, y = float(row["x"]), float(row["y"])
            w, h = float(row["w"]), float(row["h"])
        except (KeyError, TypeError, ValueError):
            continue
        out.append(_rect(x + w / 2, y + h / 2, w, h))
    return out


def plan_broll(scenes, beats, assets, manifest):
    """Create conservative picture-in-picture b-roll entries.

    Coordinates are chosen from a small set of safe slots.  The function refuses
    an overlay when its box intersects salient regions of either image.
    """
    manifest = manifest if isinstance(manifest, dict) else {}
    result = []
    at = 0.0
    slots = ((.20, .22), (.80, .22), (.20, .68), (.80, .68))
    for index, scene in enumerate(scenes or []):
        dur = max(0.0, float(scene.get("dur") or 0))
        beat = _beat_for(at + dur / 2.0, beats)
        if not beat.get("broll") or dur < 4.2:
            at += dur
            continue
        ranked = rank_assets(beat, [a for a in assets or []
                                    if a.get("name") != scene.get("src")])
        if not ranked or ranked[0][0] < BROLL_MIN:
            at += dur
            continue
        score, asset, _ = ranked[0]
        main_regions = _salient(manifest.get(scene.get("src")) or {})
        chosen_slot = None
        box = None
        for x, y in slots:
            candidate = _rect(x, y, .28, .28)
            if y > .76:
                continue
            if any(_overlap(candidate, r) > .28 for r in main_regions):
                continue
            chosen_slot, box = (x, y), candidate
            break
        if chosen_slot is None:
            at += dur
            continue
        x, y = chosen_slot
        result.append({
            "src": asset["name"], "at": round(at + 0.55, 3),
            "in": 0.0, "dur": round(min(2.8, dur - 0.8), 3),
            "lane": 0, "x": round(x * 100, 2), "y": round(y * 100, 2),
            "scale": 28, "round": 10, "anim_in": "fade_l2r",
            "anim_out": "fade_r2l", "adur": 0.35,
            "visual_quality": "DIRECT_MATCH", "confidence": round(min(1.0, score / 10), 3),
        })
        at += dur
    return result


def merge_manifest(media, analyses):
    """Merge AI rows into media without trusting unknown keys."""
    rows = analyses.get("assets") if isinstance(analyses, dict) else analyses
    rows = rows if isinstance(rows, list) else []
    by_index = {int(x.get("index")): x for x in rows if isinstance(x, dict)
                and str(x.get("index", "")).isdigit()}
    out = []
    for i, raw in enumerate(media or []):
        item = dict(raw)
        ann = by_index.get(i) or {}
        for key in ("entities", "subjects", "objects", "tags", "observations",
                    "on_screen_text", "salient_regions", "visual_type",
                    "confidence"):
            if key in ann:
                item[key] = ann[key]
        out.append(item)
    return out
