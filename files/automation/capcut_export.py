#!/usr/bin/env python3
"""Tao CapCut Desktop draft theo yeu cau tu project make_tiktok.

CapCut khong cong bo schema draft. Exporter vi vay clone cac object mac dinh
tu draft do chinh phien ban CapCut tren may tao ra, roi chi thay media, track
va time range. Khong co tien trinh dong bo nen: ham nay chi chay khi nguoi dung
bam "Chinh sua bang CapCut".
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path


APP = "make_tiktok"
EXPORT_VERSION = 3
MANIFEST = "_make_tiktok.json"
PROJECT_LINK = "_capcut.json"
VISUAL_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif",
              ".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus"}
MATERIAL_LISTS = ("videos", "audios", "texts", "material_animations",
                  "canvases", "speeds")


def _uid() -> str:
    return str(uuid.uuid4()).upper()


def _local_uid() -> str:
    return str(uuid.uuid4()).lower()


def _us(value) -> int:
    try:
        return max(0, int(round(float(value or 0) * 1_000_000)))
    except (TypeError, ValueError):
        return 0


def _read(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _atomic_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False, separators=(",", ":"))
        os.replace(raw, path)
    finally:
        try:
            os.unlink(raw)
        except OSError:
            pass


def capcut_root(home: Path | None = None) -> Path:
    home = (home or Path.home()).resolve()
    return home / "Movies" / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"


def _drafts(root: Path):
    rows = []
    for info in root.glob("*/draft_info.json"):
        doc = _read(info)
        meta = _read(info.with_name("draft_meta_info.json"))
        if isinstance(doc, dict) and isinstance(meta, dict):
            rows.append((info.parent, doc, meta))
    return rows


def status(home: Path | None = None):
    root = capcut_root(home)
    app = Path("/Applications/CapCut.app")
    drafts = _drafts(root) if root.is_dir() else []
    why = None
    if not app.is_dir():
        why = "Chưa cài CapCut Desktop trong /Applications."
    elif not root.is_dir():
        why = "CapCut chưa tạo kho project local; hãy mở CapCut một lần."
    elif not drafts:
        why = "Hãy tạo một project CapCut rỗng một lần để lấy schema của phiên bản đang cài."
    return {"ready": why is None, "why": why, "root": str(root),
            "app": str(app), "templates": len(drafts)}


def _templates(root: Path):
    drafts = _drafts(root)
    if not drafts:
        raise RuntimeError(status(root.parents[5]).get("why") or "Không có draft mẫu")
    # Draft nho nhat thuong sach nhat de lam khung tong. Lay object photo,
    # video va audio tu bat ky draft nao co chung.
    base = min(drafts, key=lambda x: (x[0] / "draft_info.json").stat().st_size)
    out = {"base": base}
    for folder, doc, meta in drafts:
        mats = doc.get("materials") or {}
        for mat in mats.get("videos") or []:
            kind = "photo" if mat.get("type") == "photo" else "video"
            out.setdefault(kind + "_material", mat)
        for track in doc.get("tracks") or []:
            segs = track.get("segments") or []
            if track.get("type") == "video" and segs:
                out.setdefault("visual_segment", segs[0])
                out.setdefault("visual_track", track)
                out.setdefault("visual_doc", doc)
            if track.get("type") == "audio" and segs:
                out.setdefault("audio_segment", segs[0])
                out.setdefault("audio_track", track)
                out.setdefault("audio_doc", doc)
        if (mats.get("audios") or []):
            out.setdefault("audio_material", mats["audios"][0])
    need = ("visual_segment", "visual_track", "photo_material",
            "video_material", "audio_segment", "audio_track", "audio_material")
    missing = [x for x in need if x not in out]
    if missing:
        raise RuntimeError("Draft mẫu CapCut thiếu: " + ", ".join(missing))
    return out


def _probe(path: Path):
    cmd = ["ffprobe", "-v", "error", "-show_entries",
           "format=duration:stream=codec_type,width,height,duration",
           "-of", "json", str(path)]
    try:
        raw = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        doc = json.loads(raw.stdout or "{}") if raw.returncode == 0 else {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        doc = {}
    streams = doc.get("streams") or []
    visual = next((s for s in streams if s.get("codec_type") == "video"), {})
    duration = (doc.get("format") or {}).get("duration") or visual.get("duration") or 0
    try:
        duration = float(duration)
    except (TypeError, ValueError):
        duration = 0
    return int(visual.get("width") or 0), int(visual.get("height") or 0), duration


def _plan_hash(doc) -> str:
    raw = json.dumps(doc, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _unique_folder(root: Path, name: str) -> Path:
    clean = "".join(c if c not in '/\\:\0' else "-" for c in name).strip(" .")
    clean = clean[:70] or "make_tiktok"
    dest, n = root / clean, 2
    while dest.exists():
        dest = root / f"{clean} {n}"
        n += 1
    return dest


def _resolve(folder: Path, raw) -> Path | None:
    text = str(raw or "")
    if not text:
        return None
    p = Path(text)
    p = p if p.is_absolute() else folder / p
    try:
        p = p.resolve()
    except OSError:
        return None
    return p if p.is_file() else None


def _ref_index(doc):
    found = {}
    for key, rows in (doc.get("materials") or {}).items():
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict) and row.get("id"):
                    found[row["id"]] = (key, row)
    return found


def _clone_refs(base_doc, new_doc, segment):
    index, refs = _ref_index(base_doc), []
    for old in segment.get("extra_material_refs") or []:
        pair = index.get(old)
        if not pair:
            continue
        key, obj = pair
        clone = copy.deepcopy(obj)
        clone["id"] = _uid()
        (new_doc["materials"].setdefault(key, [])).append(clone)
        refs.append(clone["id"])
    segment["extra_material_refs"] = refs


def _keyframe(prop, points):
    return {"id": _uid(), "material_id": "", "property_type": prop,
            "keyframe_list": [
                {"id": _uid(), "curveType": "Line", "time_offset": int(t),
                 "left_control": {"x": 0.0, "y": 0.0},
                 "right_control": {"x": 0.0, "y": 0.0},
                 "values": [float(v)], "string_value": "", "graphID": ""}
                for t, v in points]}


def _put_keyframes(segment, dur, start, end):
    """start/end = (x, y, scale, alpha), toa do CapCut da chuan hoa."""
    stop = max(1, _us(dur))
    props = (("KFTypePositionX", 0), ("KFTypePositionY", 1),
             ("KFTypeScaleX", 2), ("KFTypeScaleY", 2),
             ("KFTypeAlpha", 3))
    rows = []
    for prop, i in props:
        if abs(start[i] - end[i]) > 1e-6:
            rows.append(_keyframe(prop, [(0, start[i]), (stop, end[i])]))
    segment["common_keyframes"] = rows
    clip = segment.setdefault("clip", {})
    clip["transform"] = {"x": end[0], "y": end[1]}
    clip["scale"] = {"x": end[2], "y": end[2]}
    clip["alpha"] = end[3]
    segment.setdefault("uniform_scale", {}).update({"on": True, "value": end[2]})


def _scene_motion(path, motion):
    w, h, _ = _probe(path)
    if not w or not h or path.suffix.lower() not in IMAGE_EXT:
        amount = 0.0
    else:
        fit = min(1080 / w, 1920 / h)
        amount = max(0.0, min(.16, 2.0 / fit - 1.0))
        if amount < .04 and motion != "still": amount = .10
    one = (0.0, 0.0, 1.0, 1.0)
    if motion == "zoom_in": return one, (0, 0, 1 + amount, 1)
    if motion == "zoom_out": return (0, 0, 1 + amount, 1), one
    if motion == "drift_l2r":
        return (-.10, 0, 1 + amount * .6, 1), (.10, 0, 1 + amount, 1)
    if motion == "drift_r2l":
        return (.10, 0, 1 + amount, 1), (-.10, 0, 1 + amount * .6, 1)
    if motion == "drift_up":
        return (0, -.08, 1 + amount * .6, 1), (0, .08, 1 + amount, 1)
    # Pan phai cover khung va du them 18% theo truc chay. Scale la ti le
    # cover/contain trong CapCut; position quet qua phan du hai ben.
    if motion and motion.startswith("pan_") and w and h:
        contain = min(1080 / w, 1920 / h)
        cover = max(1080 / w, 1920 / h)
        scale = max(1.0, cover / contain) * 1.18
        if motion == "pan_lr": return (-.16, 0, scale, 1), (.16, 0, scale, 1)
        if motion == "pan_rl": return (.16, 0, scale, 1), (-.16, 0, scale, 1)
        if motion == "pan_ud": return (0, .12, scale, 1), (0, -.12, scale, 1)
        if motion == "pan_du": return (0, -.12, scale, 1), (0, .12, scale, 1)
    return one, one


OV_FX = {
    "fade": {"fade": True}, "move_l2r": {"v": (1, 0)},
    "move_r2l": {"v": (-1, 0)}, "move_b2t": {"v": (0, -1)},
    "move_t2b": {"v": (0, 1)}, "fade_l2r": {"fade": True, "v": (1, 0)},
    "fade_r2l": {"fade": True, "v": (-1, 0)}, "fade_b2t": {"fade": True, "v": (0, -1)},
    "fade_t2b": {"fade": True, "v": (0, 1)}, "rise": {"fade": True, "v": (0, -1), "k": 2.6},
    "drop": {"fade": True, "v": (0, 1), "k": 2.6},
    "slam_l2r": {"fade": True, "v": (1, 0), "k": 3.4},
    "slam_r2l": {"fade": True, "v": (-1, 0), "k": 3.4},
    "back_b2t": {"fade": True, "v": (0, -1), "k": 1.8},
    "back_t2b": {"fade": True, "v": (0, 1), "k": 1.8},
    "back_l2r": {"fade": True, "v": (1, 0), "k": 1.4},
    "back_r2l": {"fade": True, "v": (-1, 0), "k": 1.4}}


def _overlay_keyframes(segment, row):
    x = (float(row.get("x", 50)) - 50) / 50
    y = -(float(row.get("y", 50)) - 50) / 50
    scale = max(.01, float(row.get("scale", 100)) / 100)
    dur = max(.05, float(row.get("dur") or 0))
    ad = max(.05, min(float(row.get("adur") or .5), dur / 2))
    points = {"KFTypePositionX": [(0, x)], "KFTypePositionY": [(0, y)],
              "KFTypeScaleX": [(0, scale)], "KFTypeScaleY": [(0, scale)]}
    for entering, name in ((True, row.get("anim_in")), (False, row.get("anim_out"))):
        fx = OV_FX.get(str(name or ""))
        if not fx: continue
        vx, vy = fx.get("v", (0, 0)); k = float(fx.get("k", 1))
        if entering:
            t0, t1, sign = 0, _us(ad), -1
        else:
            t0, t1, sign = _us(dur - ad), _us(dur), 1
        if vx:
            shifted = x + sign * vx * .28 * k
            points["KFTypePositionX"] += [(t0, shifted), (t1, x)] if entering else [(t0, x), (t1, shifted)]
        if vy:
            shifted = y - sign * vy * .12 * k
            points["KFTypePositionY"] += [(t0, shifted), (t1, y)] if entering else [(t0, y), (t1, shifted)]
    rows = []
    for prop, vals in points.items():
        # Cung mot time co the co moc base + moc animation; moc animation sau
        # cung moi la gia tri dung.
        merged = {int(t): float(v) for t, v in vals}
        seq = sorted(merged.items())
        if len(seq) > 1 or prop in ("KFTypePositionX", "KFTypePositionY"):
            rows.append(_keyframe(prop, seq))
    segment["common_keyframes"] = rows
    # Alpha keyframe hien trong preview cua CapCut nhung mot so ban Desktop
    # bo qua no khi export. Fade duoc gan bang material_animations o duoi.
    segment["clip"]["alpha"] = 1.0


FADE_ANIM = {
    "in": {"name": "Fade In", "resource_id": "6798320778182922760"},
    "out": {"name": "Fade Out", "resource_id": "6798320902548230669"}}


def _material_fades(doc, segment, row):
    """Gan fade anh native cua CapCut vao material animation da clone."""
    refs = set(segment.get("extra_material_refs") or [])
    mats = doc.setdefault("materials", {}).setdefault("material_animations", [])
    material = next((m for m in mats if m.get("id") in refs), None)
    if material is None:
        material = {"id": _uid(), "animations": [], "type": "sticker_animation"}
        mats.append(material)
        segment.setdefault("extra_material_refs", []).append(material["id"])
    animations, dur = [], max(.05, float(row.get("dur") or 0))
    ad = max(.05, min(float(row.get("adur") or .5), dur / 2))
    for where, field in (("in", "anim_in"), ("out", "anim_out")):
        fx = OV_FX.get(str(row.get(field) or ""))
        if not fx or not fx.get("fade"):
            continue
        spec = FADE_ANIM[where]
        animations.append({
            "id": _uid(), "name": spec["name"], "type": where,
            "category_id": "", "category_name": "ruchang" if where == "in" else "chuchang",
            "resource_id": spec["resource_id"], "effect_id": spec["resource_id"],
            "material_type": "video", "platform": "cc", "request_id": "",
            "duration": _us(ad), "start": 0 if where == "in" else _us(dur - ad)})
    material["animations"] = animations
    material["type"] = "sticker_animation"


def _canvas_blur(doc, segment, amount=.75):
    refs = set(segment.get("extra_material_refs") or [])
    for canvas in doc.get("materials", {}).get("canvases") or []:
        if canvas.get("id") in refs:
            canvas.update({"type": "canvas_blur", "blur": float(amount),
                           "color": "", "image": "", "album_image": ""})
            return True
    return False


def _visual_material(template, path: Path, duration_us: int):
    mat = copy.deepcopy(template)
    w, h, source_duration = _probe(path)
    photo = path.suffix.lower() in IMAGE_EXT
    mat.update({"id": _uid(), "unique_id": uuid.uuid4().hex,
                "local_material_id": _local_uid(), "path": str(path),
                "media_path": "", "material_name": path.name,
                "type": "photo" if photo else "video", "width": w,
                "height": h, "has_audio": False})
    mat["duration"] = (10_800_000_000 if photo else
                       max(duration_us, _us(source_duration)))
    return mat


def _audio_material(template, path: Path, duration_us: int):
    mat = copy.deepcopy(template)
    _, _, source_duration = _probe(path)
    mat.update({"id": _uid(), "unique_id": uuid.uuid4().hex,
                "local_material_id": _local_uid(), "path": str(path),
                "name": path.stem, "duration": max(duration_us, _us(source_duration)),
                "type": "extract_music", "music_source": "local"})
    return mat


def _track(template, name: str, kind: str):
    tr = copy.deepcopy(template)
    tr.update({"id": _uid(), "type": kind, "name": name,
               "is_default_name": False, "segments": []})
    return tr


def _visual_segment(templates, base_doc, doc, material, at, dur, source_in=0,
                    x=50, y=50, scale=100, render_index=0):
    seg = copy.deepcopy(templates["visual_segment"])
    seg.update({"id": _uid(), "material_id": material["id"],
                "source_timerange": {"start": _us(source_in), "duration": _us(dur)},
                "target_timerange": {"start": _us(at), "duration": _us(dur)},
                "render_timerange": {"start": 0, "duration": 0},
                "speed": 1.0, "volume": 0.0, "last_nonzero_volume": 1.0,
                "render_index": render_index, "track_render_index": render_index,
                "keyframe_refs": [], "common_keyframes": [], "visible": True})
    clip = seg.setdefault("clip", {})
    clip["scale"] = {"x": max(.01, float(scale or 100) / 100),
                     "y": max(.01, float(scale or 100) / 100)}
    clip["transform"] = {"x": (float(x or 50) - 50) / 50,
                         "y": -(float(y or 50) - 50) / 50}
    clip["alpha"] = 1.0
    _clone_refs(base_doc, doc, seg)
    return seg


def _audio_segment(templates, base_doc, doc, material, at, dur, source_in=0,
                   volume=1.0):
    seg = copy.deepcopy(templates["audio_segment"])
    seg.update({"id": _uid(), "material_id": material["id"],
                "source_timerange": {"start": _us(source_in), "duration": _us(dur)},
                "target_timerange": {"start": _us(at), "duration": _us(dur)},
                "render_timerange": {"start": 0, "duration": 0},
                "speed": 1.0, "volume": max(0.0, float(volume if volume is not None else 1)),
                "last_nonzero_volume": max(0.0, float(volume if volume is not None else 1)),
                "keyframe_refs": [], "common_keyframes": []})
    _clone_refs(base_doc, doc, seg)
    return seg


def _visual_entry(folder, raw, at, dur, **extra):
    path = _resolve(folder, raw)
    if not path or dur <= 0:
        return None
    return {"path": path, "at": at, "dur": dur, **extra}


def _entries(folder: Path, plan: dict, scan: dict, text_plan=None):
    layers = plan.get("layers") or {}
    off = lambda key: bool(isinstance(layers.get(key), dict)
                           and layers[key].get("off"))
    total = 0.0
    scene_at, scenes = 0.0, []
    for row in ([] if off("src") else (plan.get("scenes") or [])):
        dur = max(0.0, float(row.get("dur") or 0))
        item = _visual_entry(folder, row.get("src"), scene_at, dur,
                             source_in=row.get("in") or 0, x=50, y=50, scale=100)
        if item:
            item["motion"] = row.get("motion") or "still"
            scenes.append(item)
        scene_at += dur
    total = max(total, scene_at)

    def overlays(rows, source_key="src"):
        nonlocal total
        out = []
        for row in rows or []:
            at, dur = float(row.get("at") or 0), max(0.0, float(row.get("dur") or 0))
            item = _visual_entry(folder, row.get(source_key), at, dur,
                                 source_in=row.get("in") or 0,
                                 x=row.get("x", 50), y=row.get("y", 50),
                                 scale=row.get("scale", 100), lane=int(row.get("lane") or 0))
            if item:
                item.update({"anim_in": row.get("anim_in") or "none",
                             "anim_out": row.get("anim_out") or "none",
                             "adur": row.get("adur") or .5})
                out.append(item); total = max(total, at + dur)
        return out

    broll = overlays([] if off("broll") else (plan.get("broll") or []))
    texts = overlays([] if off("text") else (text_plan or []), "png")
    hook = None
    hk = plan.get("hook") or {}
    if not off("hook") and hk and scan.get("hook"):
        hook = _visual_entry(folder, scan["hook"], float(hk.get("at") or 0),
                             max(0.0, float(hk.get("dur") or 5)))
        if hook:
            hook.update({"anim_in": "none", "anim_out": "fade", "adur": .5,
                         "x": 50, "y": 50, "scale": 100})
            total = max(total, hook["at"] + hook["dur"])
    nguon = None if off("hook") else scan.get("nguon")
    bg = None if off("bg") else scan.get("bgimg")

    def audio(rows):
        nonlocal total
        out = []
        for row in rows or []:
            path = _resolve(folder, row.get("src"))
            if not path: continue
            at, dur = float(row.get("at") or 0), max(0.0, float(row.get("dur") or 0))
            if dur <= 0:
                dur = _probe(path)[2]
            if dur <= 0: continue
            out.append({"path": path, "at": at, "dur": dur,
                        "source_in": row.get("in") or 0,
                        "volume": row.get("volume", 1), "lane": int(row.get("lane") or 0)})
            total = max(total, at + dur)
        return out
    voice = audio([] if off("audio") else plan.get("voice"))
    music = audio([] if off("audio") else plan.get("music"))
    if total <= 0 and (bg or nguon): total = 5.0
    if bg: bg = _visual_entry(folder, bg, 0, total)
    if nguon: nguon = _visual_entry(folder, nguon, 0, total)
    return {"total": total, "scenes": scenes, "broll": broll, "texts": texts,
            "hook": hook, "nguon": nguon, "bg": bg, "voice": voice, "music": music}


def _library(folder: Path, scan: dict, entries, plan=None):
    paths = set()
    for p in scan.get("sources") or []:
        if Path(p).is_file(): paths.add(Path(p).resolve())
    for key in ("hook", "nguon", "bgimg"):
        if scan.get(key) and Path(scan[key]).is_file(): paths.add(Path(scan[key]).resolve())
    for key in ("voices", "musics"):
        for row in scan.get(key) or []:
            if row.get("path") and Path(row["path"]).is_file(): paths.add(Path(row["path"]).resolve())
    for key in ("scenes", "broll", "texts", "voice", "music"):
        for row in entries.get(key) or []: paths.add(row["path"])
    for key in ("hook", "nguon", "bg"):
        if entries.get(key): paths.add(entries[key]["path"])
    # Remotion chua co object timeline tuong duong on dinh trong CapCut, nhung
    # media local cua layer van phai co trong Library de nguoi dung keo lai.
    rem = (plan or {}).get("remotion") or {}
    for row in rem.get("layers") or []:
        path = _resolve(folder, row.get("src")) if isinstance(row, dict) else None
        if path: paths.add(path)
    return sorted(paths, key=lambda p: (p.suffix.lower(), p.name.lower()))


def _stage_media(dest: Path, paths):
    """Dua media vao Movies/CapCut bang hard link, khong nhan doi data block.

    CapCut macOS la app sandbox. Mot absolute path tren Desktop du ton tai van
    bi bao "Tep khong truy cap duoc" neu no khong den tu NSOpenPanel. Vung
    Movies thi CapCut co entitlement doc/ghi; hard link tai day vua cap quyen
    theo path vua khong ton them dung luong tren cung filesystem.
    """
    media = dest / "media"
    media.mkdir(parents=True, exist_ok=True)
    out, copied = {}, 0
    for source in paths:
        source = Path(source).resolve()
        tag = hashlib.sha1(str(source).encode("utf-8")).hexdigest()[:10]
        target = media / f"{tag}-{source.name}"
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)
            copied += 1
        out[source] = target.resolve()
    return out, copied


def _remap_entries(entries, staged):
    for key in ("scenes", "broll", "texts", "voice", "music"):
        for row in entries.get(key) or []:
            row["path"] = staged.get(row["path"], row["path"])
    for key in ("hook", "nguon", "bg"):
        row = entries.get(key)
        if row:
            row["path"] = staged.get(row["path"], row["path"])


def _media_meta(path: Path, material, now_s, now_us):
    w, h, duration = _probe(path)
    photo = path.suffix.lower() in IMAGE_EXT
    return {"ai_group_type": "", "create_time": int(path.stat().st_mtime),
            "duration": 5_000_000 if photo else _us(duration), "enter_from": 0,
            "extra_info": path.name, "file_Path": str(path), "height": h,
            "id": material.get("local_material_id") or _local_uid(),
            "import_time": now_s, "import_time_ms": now_us, "item_source": 1,
            "material_color_tag": "", "md5": "",
            "metetype": "photo" if photo else ("audio" if path.suffix.lower() in AUDIO_EXT else "video"),
            "roughcut_time_range": {"duration": -1 if photo else _us(duration), "start": -1 if photo else 0},
            "sub_time_range": {"duration": -1, "start": -1}, "type": 0,
            "width": w}


def export_project(folder: Path, plan: dict, scan: dict, text_plan=None,
                   open_app=True):
    folder = folder.resolve()
    root = capcut_root()
    st = status()
    if not st["ready"]:
        raise RuntimeError(st["why"])
    digest = _plan_hash(plan)
    link_path = folder / PROJECT_LINK
    old = _read(link_path, {}) or {}
    old_dir = Path(old.get("draft_path") or "")
    old_manifest = _read(old_dir / MANIFEST, {}) if old_dir.is_dir() else {}
    if old_manifest and old_manifest.get("export_version") == EXPORT_VERSION \
            and old_manifest.get("project_id") == plan.get("project_id") \
            and old_manifest.get("plan_hash") == digest:
        was_running = _open_capcut() if open_app else False
        return {"ok": True, "created": False, "draft_id": old_manifest.get("draft_id"),
                "name": old_manifest.get("name"), "path": str(old_dir),
                "restart_required": was_running,
                "message": "Timeline chưa đổi — đã mở lại bản CapCut hiện tại."}

    templates = _templates(root)
    base_dir, base_doc, base_meta = templates["base"]
    doc, meta = copy.deepcopy(base_doc), copy.deepcopy(base_meta)
    entries = _entries(folder, plan, scan, text_plan)
    if entries["total"] <= 0:
        raise RuntimeError("Project chưa có layer nào để đưa sang CapCut.")

    name = folder.name + " — CapCut"
    dest = _unique_folder(root, name)
    name = dest.name
    draft_id, now_us = _uid(), int(time.time() * 1_000_000)
    now_s = now_us // 1_000_000
    dest.mkdir(parents=True)

    # Tinh thu vien tren duong dan GOC truoc, sau do doi moi reference trong
    # timeline sang hard link nam trong draft (vung CapCut duoc sandbox cho doc).
    originals = _library(folder, scan, entries, plan)
    staged, copied = _stage_media(dest, originals)
    _remap_entries(entries, staged)

    # Giu cac key top-level va danh sach material ma CapCut phien ban nay doi
    # hoi, nhung bo sach noi dung cua project mau.
    for key, rows in list((doc.get("materials") or {}).items()):
        if isinstance(rows, list): doc["materials"][key] = []
    doc["tracks"] = []
    doc.update({"id": draft_id, "name": name, "duration": _us(entries["total"]),
                "create_time": now_us, "update_time": now_us})
    doc["canvas_config"] = {"ratio": "9:16", "width": 1080, "height": 1920,
                            "background": None}
    material_by_path = {}

    def visual_material(path, dur):
        if path in material_by_path: return material_by_path[path]
        tpl = templates["photo_material" if path.suffix.lower() in IMAGE_EXT else "video_material"]
        mat = _visual_material(tpl, path, _us(dur))
        doc["materials"]["videos"].append(mat); material_by_path[path] = mat
        return mat

    def add_visual_track(label, rows, render_index):
        if not rows: return
        tr = _track(templates["visual_track"], label, "video")
        for row in rows:
            mat = visual_material(row["path"], row["dur"] + row.get("source_in", 0))
            seg = _visual_segment(
                templates, templates["visual_doc"], doc, mat, row["at"], row["dur"],
                row.get("source_in", 0), row.get("x", 50), row.get("y", 50),
                row.get("scale", 100), render_index)
            if label == "CẢNH CHÍNH":
                start, end = _scene_motion(row["path"], row.get("motion"))
                _put_keyframes(seg, row["dur"], start, end)
                if not entries.get("bg"):
                    _canvas_blur(doc, seg)
            elif row.get("anim_in") not in (None, "none") or row.get("anim_out") not in (None, "none"):
                _overlay_keyframes(seg, row)
                _material_fades(doc, seg, row)
            tr["segments"].append(seg)
        doc["tracks"].append(tr)

    # CapCut ve track sau cao hon track truoc; render_index giu cung y nghia.
    add_visual_track("NỀN", [entries["bg"]] if entries["bg"] else [], 0)
    add_visual_track("CẢNH CHÍNH", entries["scenes"], 1000)
    for lane in sorted({r.get("lane", 0) for r in entries["broll"]}):
        add_visual_track(f"B-ROLL — lớp {lane + 1}",
                         [r for r in entries["broll"] if r.get("lane", 0) == lane],
                         2000 + lane)
    for lane in sorted({r.get("lane", 0) for r in entries["texts"]}):
        add_visual_track(f"CHỮ — lớp {lane + 1}",
                         [r for r in entries["texts"] if r.get("lane", 0) == lane],
                         4000 + lane)
    add_visual_track("HOOK", [entries["hook"]] if entries["hook"] else [], 6000)
    add_visual_track("NGUỒN", [entries["nguon"]] if entries["nguon"] else [], 7000)

    def add_audio_tracks(label, rows):
        for lane in sorted({r.get("lane", 0) for r in rows}):
            tr = _track(templates["audio_track"], f"{label} — line {lane + 1}", "audio")
            for row in [r for r in rows if r.get("lane", 0) == lane]:
                path = row["path"]
                mat = material_by_path.get(path)
                if mat is None:
                    mat = _audio_material(templates["audio_material"], path,
                                          _us(row["dur"] + row.get("source_in", 0)))
                    doc["materials"]["audios"].append(mat); material_by_path[path] = mat
                tr["segments"].append(_audio_segment(
                    templates, templates["audio_doc"], doc, mat, row["at"], row["dur"],
                    row.get("source_in", 0), row.get("volume", 1)))
            doc["tracks"].append(tr)
    add_audio_tracks("GIỌNG", entries["voice"])
    add_audio_tracks("NHẠC", entries["music"])

    # Them ca media chua dung vao thu vien CapCut; timeline chi dung material
    # can thiet, thu vien van dong bo toan bo kho Source cua project.
    for original in originals:
        path = staged[original]
        if path in material_by_path: continue
        if path.suffix.lower() in AUDIO_EXT:
            mat = _audio_material(templates["audio_material"], path, 0)
            doc["materials"]["audios"].append(mat)
        else:
            mat = _visual_material(
                templates["photo_material" if path.suffix.lower() in IMAGE_EXT else "video_material"],
                path, 5_000_000)
            doc["materials"]["videos"].append(mat)
        material_by_path[path] = mat

    meta.update({"draft_id": draft_id, "draft_name": name,
                 "draft_fold_path": str(dest), "draft_root_path": str(root),
                 "draft_cover": "draft_cover.jpg", "tm_draft_create": now_us,
                 "tm_draft_modified": now_us, "tm_duration": doc["duration"],
                 "draft_is_invisible": False})
    values = [_media_meta(path, mat, now_s, now_us)
              for path, mat in material_by_path.items()]
    groups = meta.get("draft_materials") or []
    group0 = next((g for g in groups if g.get("type") == 0), None)
    if group0 is None:
        group0 = {"type": 0, "value": []}; groups.insert(0, group0)
    group0["value"] = values
    meta["draft_materials"] = groups

    _atomic_json(dest / "draft_info.json", doc)
    _atomic_json(dest / "draft_meta_info.json", meta)
    # File phu clone tu template, nhung khong mang draft JSON/meta cu sang.
    for src in base_dir.iterdir():
        if src.name in {"draft_info.json", "draft_info.json.bak",
                        "draft_meta_info.json", "draft_cover.jpg", MANIFEST}:
            continue
        if src.is_file(): shutil.copy2(src, dest / src.name)
    cover_src = next((staged[p] for p in originals
                      if p.suffix.lower() in IMAGE_EXT), None)
    if cover_src:
        # CapCut chap nhan cover JPEG; neu nguon khac JPEG thi giu cover mau
        # de tranh them mot phu thuoc chuyen anh vao duong export.
        if cover_src.suffix.lower() in {".jpg", ".jpeg"}:
            shutil.copy2(cover_src, dest / "draft_cover.jpg")
    if not (dest / "draft_cover.jpg").is_file() and (base_dir / "draft_cover.jpg").is_file():
        shutil.copy2(base_dir / "draft_cover.jpg", dest / "draft_cover.jpg")

    manifest = {"app": APP, "export_version": EXPORT_VERSION,
                "project_id": plan.get("project_id"),
                "draft_id": draft_id, "name": name, "plan_hash": digest,
                "created_at": now_us, "source": str(folder),
                "media_mode": "hardlink" if not copied else "hardlink+copy",
                "copied_files": copied,
                "capcut_version": str(doc.get("new_version") or doc.get("version") or "")}
    _atomic_json(dest / MANIFEST, manifest)
    _atomic_json(link_path, {"app": APP, "project_id": plan.get("project_id"),
                             "draft_id": draft_id, "draft_path": str(dest),
                             "plan_hash": digest})
    _register(root, meta, doc, dest)
    was_running = _open_capcut() if open_app else False
    warnings = []
    rem = plan.get("remotion") or {}
    if rem.get("layers") and not ((plan.get("layers") or {}).get("remotion") or {}).get("off"):
        warnings.append("Media Remotion đã vào Library nhưng clip Remotion chưa đặt lên timeline CapCut.")
    return {"ok": True, "created": True, "draft_id": draft_id,
            "name": name, "path": str(dest),
            "restart_required": was_running,
            "warnings": warnings,
            "message": "Đã tạo bản CapCut mới và đồng bộ thư viện cùng timeline."
                       + ((" " + warnings[0]) if warnings else "")}


def _register(root: Path, meta: dict, doc: dict, dest: Path):
    path = root / "root_meta_info.json"
    root_doc = _read(path, {}) or {}
    rows = [r for r in (root_doc.get("all_draft_store") or [])
            if r.get("draft_id") != meta["draft_id"]]
    # Clone dung shape ma CapCut dang ghi o root, khong day ca
    # `draft_materials` (thu vien chi tiet) len index cap root.
    row = copy.deepcopy(rows[0]) if rows else {
        "cloud_draft_cover": False, "cloud_draft_sync": False,
        "draft_is_invisible": False, "tm_draft_removed": 0}
    row.update({"draft_cover": str(dest / "draft_cover.jpg"),
                "draft_fold_path": str(dest),
                "draft_json_file": str(dest / "draft_info.json"),
                "draft_root_path": str(root), "streaming_edit_draft_ready": True,
                "draft_id": meta["draft_id"], "draft_name": meta["draft_name"],
                "tm_draft_create": meta["tm_draft_create"],
                "tm_draft_modified": meta["tm_draft_modified"],
                "draft_timeline_materials_size": 0, "tm_duration": doc["duration"]})
    rows.insert(0, row)
    root_doc.update({"all_draft_store": rows, "draft_ids": len(rows),
                     "root_path": str(root)})
    _atomic_json(path, root_doc)


def _capcut_running():
    probe = subprocess.run(["pgrep", "-x", "CapCut"], capture_output=True,
                           timeout=5)
    return probe.returncode == 0


def _open_capcut():
    was_running = _capcut_running()
    opener = shutil.which("open")
    if not opener:
        raise RuntimeError("Máy không có lệnh open để mở CapCut.")
    proc = subprocess.run([opener, "-a", "CapCut"], capture_output=True,
                          text=True, timeout=10)
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout or "Không mở được CapCut").strip())
    return was_running


def restart_capcut():
    """Thoat co Apple Event de CapCut van co co hoi hoi luu, roi mo lai."""
    if _capcut_running():
        script = subprocess.run(
            ["osascript", "-e", 'tell application "CapCut" to quit'],
            capture_output=True, text=True, timeout=10)
        if script.returncode:
            raise RuntimeError((script.stderr or "Không yêu cầu CapCut thoát được").strip())
        deadline = time.time() + 30
        while _capcut_running() and time.time() < deadline:
            time.sleep(.25)
        if _capcut_running():
            raise RuntimeError("CapCut chưa thoát — hãy xử lý hộp thoại lưu trong CapCut rồi thử lại.")
    _open_capcut()
    return {"ok": True, "message": "Đã khởi động lại CapCut để nạp project mới."}
