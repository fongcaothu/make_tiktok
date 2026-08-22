#!/usr/bin/env python3
"""Global narration-to-media matching for imported news videos.

This module is deliberately independent from ``webui.py``.  It consumes small
plain dictionaries and returns decisions that can be translated to the
existing scene schema (``src``, ``in``, ``dur``, ``need``).  No project format
change is required.
"""

from __future__ import annotations

import math
import re
import unicodedata
import json
from pathlib import Path

import video_understand as VU


MIN_AUTO_CONFIDENCE = 0.58
MIN_REVIEW_CONFIDENCE = 0.28
CACHE_SCHEMA = VU.MEDIA_SCHEMA


def terms(text):
    """Normalize Vietnamese text to stable matching tokens."""
    value = unicodedata.normalize("NFD", str(text or ""))
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    value = value.replace("đ", "d").replace("Đ", "d").lower()
    return [x for x in re.findall(r"[a-z0-9]+", value) if len(x) > 1 or x.isdigit()]


def _float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def load_asset_cache(project_folder, media, api=None):
    """Attach verified per-file segment caches to media rows.

    Returns ``(assets, cache_count)``.  A corrupt, stale or unknown cache is
    ignored.  Uncached videos remain candidates as one whole range, preserving
    the old asset-level behavior when a mixed project is analyzed gradually.
    """
    project_folder = Path(project_folder)
    cache_dir = project_folder / "_media"
    assets, cache_count = [], 0
    for raw in media or []:
        if not isinstance(raw, dict) or not raw.get("name"):
            continue
        row = dict(raw)
        path = project_folder / Path(str(row["name"])).name
        segments = []
        if row.get("kind") == "video" and path.is_file() and cache_dir.is_dir():
            sha = VU.sha16(path)
            cache_file = cache_dir / f"{sha}.json"
            try:
                saved = json.loads(cache_file.read_text(encoding="utf-8"))
            except (OSError, ValueError, TypeError):
                saved = {}
            valid = (VU.media_cache_valid(saved, path, api)
                     if api is not None else
                     saved.get("schema") == CACHE_SCHEMA and
                     saved.get("video_sha256") == sha)
            if valid and isinstance(saved.get("segments"), list):
                segments = saved["segments"]
                cache_count += 1
        if row.get("kind") == "video" and not segments:
            duration = max(0.0, _float(row.get("dur")))
            if duration:
                segments = [{"source_start": 0.0, "source_end": duration,
                             "visual": row.get("alt") or row.get("hint") or row["name"],
                             "confidence": 0.35}]
        row["segments"] = segments
        assets.append(row)
    return assets, cache_count


def _segment_text(segment):
    visual = segment.get("visual") or ""
    if isinstance(visual, dict):
        values = []
        for key in ("observations", "on_screen_text"):
            value = visual.get(key) or []
            values.extend(value if isinstance(value, list) else [value])
        visual = " ".join(str(v) for v in values if isinstance(v, (str, int, float)))
    tags = segment.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    return " ".join([str(segment.get("transcript") or ""), str(visual),
                     " ".join(str(x) for x in tags)])


def candidates_for_unit(unit, assets):
    """Return candidates that can cover ``unit`` without looping a video.

    Segment duration is a hard constraint.  This prevents ffmpeg from
    restarting a short source range in the middle of a narration scene.
    """
    need = max(0.0, _float(unit.get("dur")))
    out = []
    for asset_order, asset in enumerate(assets or []):
        if not isinstance(asset, dict) or not asset.get("name"):
            continue
        kind = asset.get("kind") or "image"
        segments = asset.get("segments") or []
        if kind != "video":
            segments = segments or [{"source_start": 0.0, "source_end": need,
                                     "visual": asset.get("alt") or asset.get("hint") or "",
                                     "confidence": 0.5}]
        for segment_order, segment in enumerate(segments):
            if not isinstance(segment, dict):
                continue
            start = max(0.0, _float(segment.get("source_start", segment.get("start"))))
            end = max(start, _float(segment.get("source_end", segment.get("end"))))
            if kind == "video" and end - start < need - 0.05:
                continue
            out.append({
                "src": str(asset["name"]), "kind": kind, "source_at": start,
                "source_end": end, "asset_order": asset_order,
                "segment_order": segment_order, "text": _segment_text(segment),
                "evidence_confidence": max(0.0, min(1.0, _float(segment.get("confidence"), 0.5))),
            })
    return out


def _semantic_score(unit, candidate):
    wanted = terms(unit.get("text"))
    found = terms(candidate.get("text"))
    if not wanted or not found:
        return 0.0
    ws, fs = set(wanted), set(found)
    overlap = sum(1.5 if any(ch.isdigit() for ch in x) else 1.0 for x in ws & fs)
    big_w = set(zip(wanted, wanted[1:]))
    big_f = set(zip(found, found[1:]))
    raw = overlap + 1.25 * len(big_w & big_f)
    normalizer = max(1.0, sum(1.5 if any(ch.isdigit() for ch in x) else 1.0 for x in ws)
                     + 1.25 * max(0, len(wanted) - 1))
    return min(1.0, raw / normalizer)


def _transition(previous, current):
    """Penalty for visually awkward global paths; lower is better."""
    penalty = 0.0
    if previous["src"] == current["src"]:
        penalty += 0.20
        expected = previous["source_at"]
        if previous["kind"] == "video":
            expected = min(previous["source_end"], previous["source_at"] + previous["unit_dur"])
            penalty += min(0.35, abs(current["source_at"] - expected) / 20.0)
    else:
        penalty += 0.04
    return penalty


def assign(units, assets):
    """Viterbi assignment over ordered narration units and media segments.

    Returns ``(decisions, stats)``.  A unit without a viable candidate becomes
    an explicit fail-safe decision instead of silently looping media.
    """
    units = [x for x in (units or []) if isinstance(x, dict) and _float(x.get("dur")) > 0]
    layers = []
    for unit in units:
        layer = candidates_for_unit(unit, assets)
        for cand in layer:
            semantic = _semantic_score(unit, cand)
            cand["unit_dur"] = _float(unit.get("dur"))
            cand["semantic"] = semantic
            cand["confidence"] = 0.78 * semantic + 0.22 * cand["evidence_confidence"]
            cand["emission_cost"] = 1.0 - cand["confidence"]
        layers.append(layer)

    decisions, run_start = [None] * len(units), 0
    while run_start < len(units):
        if not layers[run_start]:
            decisions[run_start] = _fail_safe(units[run_start])
            run_start += 1
            continue
        run_end = run_start
        while run_end < len(units) and layers[run_end]:
            run_end += 1
        costs = [c["emission_cost"] for c in layers[run_start]]
        backs = []
        for idx in range(run_start + 1, run_end):
            prev_layer, layer = layers[idx - 1], layers[idx]
            next_costs, back = [], []
            for cur in layer:
                choices = [(costs[j] + _transition(prev, cur), j)
                           for j, prev in enumerate(prev_layer)]
                best, parent = min(choices, key=lambda x: (x[0], x[1]))
                next_costs.append(best + cur["emission_cost"])
                back.append(parent)
            costs, backs = next_costs, backs + [back]
        pick = min(range(len(costs)), key=lambda j: (costs[j], j))
        path = [pick]
        for back in reversed(backs):
            pick = back[pick]
            path.append(pick)
        path.reverse()
        for offset, candidate_index in enumerate(path):
            idx = run_start + offset
            decisions[idx] = _decision(units[idx], layers[idx][candidate_index])
        run_start = run_end

    counts = {"auto_pass": 0, "needs_review": 0, "fail_safe": 0}
    for decision in decisions:
        if decision:
            counts[decision["quality"].lower()] += 1
    counts["total"] = len(decisions)
    return decisions, counts


def _decision(unit, candidate):
    confidence = candidate["confidence"]
    quality = ("AUTO_PASS" if confidence >= MIN_AUTO_CONFIDENCE else
               "NEEDS_REVIEW" if confidence >= MIN_REVIEW_CONFIDENCE else "FAIL_SAFE")
    failed = quality == "FAIL_SAFE"
    return {"src": "" if failed else candidate["src"],
            "in": 0.0 if failed else round(candidate["source_at"], 3),
            "dur": round(_float(unit.get("dur")), 3), "need": failed,
            "quality": quality, "confidence": round(confidence, 4)}


def _fail_safe(unit):
    return {"src": "", "in": 0.0, "dur": round(_float(unit.get("dur")), 3),
            "need": True, "quality": "FAIL_SAFE", "confidence": 0.0}
