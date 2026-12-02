#!/usr/bin/env python3
"""
video_planner.py — video cua bai bao vao timeline o VAI TRO nao, tieng nao.

Van de cua duong cu: bo ghep chon video CHO MOT O DA CHOT DO DAI. Ma do dai o
la do loi doc quyet dinh (`voice_scene_cuts()` cat theo ranh gioi cau, ra canh
3,4-6,5 giay), con do dai video thi khong ai hoi. Do duoc: mot GIF-mp4 2-3
giay khong bao gio vua o nao, va mot clip 45 giay cung chi duoc xet nhu mot
tam anh — ma no thuong thua vi video gan nhu khong co `alt`.

Module nay lat nguoc: video duoc PHAN TICH truoc, nhan mot VAI TRO, roi
timeline nhuong cho. Ba vai tro, dung cau truc voi duong video doi thu
(`competitor_scenes()` ben webui.py):

    A — HOOK   : dat truoc voice, tieng FULL. Voice doi het hook moi doc.
                 Chon clip BAM SAT BAI NHAT ma du ngan de khong bat cho lau.
    B — TAI LIEU: chay TRONG luc voice doc, tieng TAT HAN. Danh cho clip
                 khong co tieng noi — no minh hoa, khong ke chuyen.
    C — XEM VA NGHE: chay SAU khi voice xong, tieng FULL. Danh cho clip CO
                 tieng noi: loi khai, phong van, hien truong — thu can nghe.

Video dai thi cat lay doan bam bai nhat truoc (`pick_segment`), roi doan do
di vao dung ba vai tro tren nhu mot clip ngan.

Module KHONG import webui, KHONG ra mang, KHONG doc file: no chi bien so lieu
thanh quyet dinh. Moi thu can ffmpeg (ranh gioi canh, phan doan noi dung, co
tieng noi hay khong) duoc TIEM VAO qua callable, nen test chay offline duoc.
"""

import json
import re
import unicodedata

# ---- ngan sach thoi luong ------------------------------------------------
# Do tren cac clip da giao: trung binh 68 giay, va tran loi doc la ~75 giay
# (AUTO_SCRIPT_MAX ben webui.py). Hook + voice + duoi phai nam gon trong
# TOTAL_MAX, khong thi mot bai co clip 3 phut ra video 4 phut.
HOOK_MIN = 3.0             # ngan hon the thi chua kip nhin ra gi da het
HOOK_MAX = 10.0            # hook dai nhat — bat nguoi xem cho lau hon la mat ho
# Ngan hon the thi BO HAN, khong cat canh de nhet vao. Do tren bai that: bao
# Viet hay dinh kem GIF chuyen mp4 dai 2-3 giay — no khong phai tu lieu, no la
# mot cai anh dong. Nhet vao timeline thi duoc mot cai chop roi tra lai anh
# tinh, xau hon la khong co.
VIDEO_MIN_USE = 5.0
TAIL_MIN = 4.0             # duoi ngan hon the thi khong dang tra man hinh
# Video ngan hon MOT canh thi cat canh cho vua no, phan du di tiep bang anh cu.
# Phan du khong duoc ngan hon SPLIT_MIN_REST — bang SCENE_MIN ben webui.py —
# khong thi de ra mot canh 0,4 giay khong ai nhin thay.
SPLIT_MIN_REST = 2.4
VIDEO_TAIL_MAX = 40.0      # doan duoi dai nhat, con bi TOTAL_MAX ep xuong nua
TOTAL_MAX = 120.0          # tran tong ca clip
# Mot clip vai tro B duoc phu toi da bao nhieu phan cua khoang voice.
#
# Khong co tran nay thi `mid_block()` — von lay day canh DAI NHAT vua clip —
# nuot tron ca timeline: do duoc tren bai BYD Dolphin 2026 (voice 82,4s, clip
# 120s) la 16/16 canh cung MOT clip, moi anh tai ve deu thanh vo dung va hai
# clip con lai bao "khong canh nao du cho". Mot video tin ma tu dau den cuoi
# chi la mot doan quay cua nguoi khac thi khong con la tin nua.
MID_MAX_SHARE = 0.45

# Muc tieng cua canh video. Cung gia tri voi COMPETITOR_NAT_* ben webui.py —
# -60 dB = 0,001 bien do, coi nhu tat.
NAT_FULL = 0.0
NAT_MUTE = -60.0


def num(value, default=0.0):
    try:
        out = float(value)
    except (TypeError, ValueError):
        return default
    return out if out == out and out not in (float("inf"), float("-inf")) else default


def norm(text):
    value = unicodedata.normalize("NFD", str(text or ""))
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    return value.replace("đ", "d").replace("Đ", "d").lower()


def terms_of(text):
    return {w for w in re.findall(r"[a-z0-9]+", norm(text)) if len(w) > 1}


def seg_rows(segments):
    """Cache noi dung -> [(start, end, tu_khoa)]. Chiu duoc rac."""
    rows = []
    for seg in segments or []:
        if not isinstance(seg, dict):
            continue
        a, b = num(seg.get("source_start")), num(seg.get("source_end"))
        if b - a <= 0.05:
            continue
        text = seg.get("text") or seg.get("visual") or seg.get("transcript") or ""
        if isinstance(text, dict):
            text = " ".join(str(v) for v in text.values())
        rows.append((a, b, terms_of(text)))
    rows.sort()
    return rows


def relevance(video, terms, segments=None):
    """Video nay bam sat bai den dau — 0.0 toi 1.0.

    Bang chung theo thu tu tin cay: mo ta tung doan trong cache noi dung (do
    vision sinh ra), roi toi `alt` cua the video trong bai, cuoi cung la ten
    file. `alt` cua video thuong rong, nen diem 0 la chuyen binh thuong —
    khong duoc coi do la "video khong lien quan", chi la "khong co bang
    chung", va cho khac se quyet dinh bang do dai.
    """
    want = set(terms or ())
    if not want:
        return 0.0
    got = set()
    for _, _, tk in seg_rows(segments):
        got |= tk
    got |= terms_of(video.get("alt") or "")
    got |= terms_of(video.get("name") or "")
    return round(len(want & got) / len(want), 4)


def action(bounds, dur, want=None):
    """Mat do cat canh — bao nhieu cu cat moi giay trong cua so hay nhat.

    Day la thu do duoc gan nhat voi "canh gay soc": doan bi cat day la doan
    dong, bat mat. KHONG do duoc "soc" that su — muon vay phai co mo hinh
    nhin hieu noi dung. Noi ro cho nay de nguoi doc sau khong tuong ham nay
    dang danh gia noi dung.

    Cung heuristic voi `pick_hook_window()` ben source_finder.py, va cung la
    cach duong video doi thu dang chon hook.
    """
    dur = num(dur)
    cuts = sorted({num(b) for b in (bounds or []) if 0 < num(b) < dur})
    if not cuts or dur <= 0:
        return 0.0
    want = min(num(want) or min(HOOK_MAX, dur), dur)
    if want <= 0.1:
        return 0.0
    best, start = 0.0, 0.0
    while start + want <= dur + 1e-9:
        n = sum(1 for c in cuts if start + 0.4 < c < start + want - 0.4)
        best = max(best, n / want)
        start += 0.5
    return round(best, 4)


def claim_hits(video_terms, claims, i, j):
    """Loi doc trong khoang canh [i, j] noi trung bao nhieu tu voi video.

    Cong theo TUNG CANH chu khong gop thanh mot tap hop: hai canh cung noi ve
    "camera an ninh" phai an diem gap doi mot canh noi ve no. Gop tap hop thi
    hai cho do bang diem nhau, va cho dat rot ve day canh DAU TIEN vua — dung
    loi ma bai kiem `test_dat_vao_day_canh_khop_loi_doc` bat duoc.
    """
    total = 0
    for k in range(i, min(j + 1, len(claims or []))):
        row = claims[k]
        if isinstance(row, dict):
            total += len(video_terms & terms_of(row.get("voice")
                                                or row.get("claim") or ""))
    return total


def is_gif(name):
    """File GIF (ke ca da chuyen sang mp4) — bo, khong dung lam tu lieu.

    Ten kieu `0831-1-1.gif.mp4` la GIF da qua ffmpeg: khong tieng, vai giay,
    lap di lap lai. Do la mot cai anh dong chu khong phai mot doan quay.
    """
    return ".gif" in str(name or "").lower()


def classify(videos, min_use=VIDEO_MIN_USE):
    """Loc ra video dung duoc, kem LY DO cho cai bi bo.

    `dur` falsy (probe hong, file rac) khong duoc im lang bo qua — no di vao
    `skipped` kem ly do, vi "video khong vao timeline" phai la mot dong log
    chu khong phai mot bi an.
    """
    ok, skipped = [], []
    for raw in videos or []:
        if not isinstance(raw, dict) or not raw.get("name"):
            continue
        row = dict(raw, name=str(raw["name"]), dur=round(num(raw.get("dur")), 3))
        if raw.get("probe_failed"):
            skipped.append({"name": row["name"], "dur": row["dur"],
                            "reason": "khong doc duoc do dai"})
        elif is_gif(row["name"]):
            skipped.append({"name": row["name"], "dur": row["dur"],
                            "reason": "file GIF, khong phai tu lieu quay"})
        elif row["dur"] < min_use:
            skipped.append({"name": row["name"], "dur": row["dur"],
                            "reason": "qua ngan (%.1fs < %.0fs)"
                                      % (row["dur"], min_use)})
        else:
            ok.append(row)
    return ok, skipped


def tail_budget(voice_dur, hook_dur, total_max=TOTAL_MAX, tail_max=VIDEO_TAIL_MAX):
    """Con bao nhieu giay cho doan duoi, sau khi tru hook va voice."""
    left = num(total_max) - num(hook_dur) - num(voice_dur)
    return max(0.0, min(num(tail_max), left))


def snap_end(end, bounds, floor=0.0):
    """Keo `end` ve moc cat canh gan nhat KHONG vuot qua no.

    Cat mot doan tu lieu giua mot cu quay thi nguoi xem doc ra la loi dung.
    Khong co moc nao dung duoc thi giu nguyen `end`.
    """
    end = num(end)
    cands = [num(b) for b in (bounds or []) if floor < num(b) <= end + 1e-6]
    return max(cands) if cands else end


def dense_window(bounds, want, dur):
    """Cua so `want` giay co MAT DO CAT CANH cao nhat — doan dong, bat mat.

    Cung heuristic voi `pick_hook_window()` ben source_finder.py, khac o cho
    cua so dai bang ca ngan sach chu khong phai 5-10 giay. Khong co moc nao
    (khong chay duoc ffmpeg) thi lay tu dau clip: xac dinh, khong doan.
    """
    want = max(0.0, min(num(want), num(dur)))
    cuts = sorted({num(b) for b in (bounds or []) if 0 < num(b) < num(dur)})
    if want <= 0 or not cuts:
        return 0.0, want
    best, start = None, 0.0
    while start + want <= num(dur) + 1e-9:
        n = sum(1 for c in cuts if start + 0.4 < c < start + want - 0.4)
        key = (n / max(want, 0.1), -start)
        if best is None or key > best[0]:
            best = (key, start)
        start += 0.5
    start = best[1] if best else 0.0
    return round(start, 3), round(start + want, 3)


def cache_window(segments, want, dur, terms):
    """Cua so `want` giay BAM SAT BAI nhat, dua tren cache noi dung video.

    Chon day doan LIEN NHAU co tong diem tu khoa cao nhat ma van trong ngan
    sach — lien nhau vi mot doan tu lieu ghep tu nhung manh roi rac thi nguoi
    xem doc ra ngay. Khong co cache / khong doan nao khop thi tra None de goi
    ben roi ve `dense_window()`.
    """
    rows = seg_rows(segments)
    if not rows or not terms:
        return None
    best = None
    for i in range(len(rows)):
        score, end = 0.0, rows[i][0]
        for j in range(i, len(rows)):
            a, b, tk = rows[j]
            if b - rows[i][0] > want + 0.05:
                break
            score += len(tk & terms)
            end = b
        if end - rows[i][0] < min(want * 0.4, 4.0):
            continue                      # cua so qua ngan de goi la mot doan
        key = (score, -(rows[i][0]))
        if best is None or key > best[0]:
            best = (key, (rows[i][0], end))
    if not best or best[0][0] <= 0:
        return None
    a, b = best[1]
    return round(a, 3), round(min(b, num(dur)), 3)


def norm_windows(window, dur):
    """`window` -> danh sach doan [(a,b)] da kep trong [0, dur], bo doan rong.

    Nhan ca `(a, b)` lan `[(a1,b1), (a2,b2)...]`: bo quet clip tra ve NHIEU
    doan (mot clip review co bumper cua kenh chen giua), con cac cho goi cu
    van truyen mot doan.
    """
    if not window:
        return []
    rows = window if isinstance(window[0], (list, tuple)) else [window]
    out = []
    for w in rows:
        try:
            a, b = max(0.0, num(w[0])), min(num(w[1]), num(dur))
        except (TypeError, IndexError):
            continue
        if b - a > 0:
            out.append((a, b))
    return sorted(out)


def clamp_window(a, b, window, dur):
    """Keo doan (a,b) vao trong vung duoc phep, giu nguyen do dai neu duoc.

    `window` la cac doan DA DUOC NHIN va xac nhan dung chu de. Ngoai chung
    thi khong duoc cat, du cache noi dung hay mat do cat canh co "chi" ra do.

    Nhieu doan thi chon doan CHUA DU do dai va gan `a` nhat; khong doan nao du
    thi lay doan dai nhat. Do tren bai BYD Dolphin 2026: mot dai lien tuc duy
    nhat van chua nguyen mot the bumper "Ngam XE" cua kenh o giay 22-28.
    """
    wins = norm_windows(window, dur)
    if not wins:
        return a, b
    want = b - a
    fit = [w for w in wins if w[1] - w[0] >= want]
    if fit:
        w0, w1 = min(fit, key=lambda w: abs(w[0] - a))
        a = min(max(a, w0), w1 - want)
        return a, a + want
    w0, w1 = max(wins, key=lambda w: w[1] - w[0])
    return w0, w1


def window_span(window, dur):
    """Doan dai nhat trong vung duoc phep — tran cho mot lan cat."""
    wins = norm_windows(window, dur)
    return max((b - a for a, b in wins), default=num(dur))


def pick_segment(video, want, *, bounds=None, segments=None, terms=(),
                 window=None):
    """Lay doan nao cua mot video. Tra (start, end).

    Bac thang: cache noi dung (bam sat bai) -> mat do cat canh -> tu dau clip.
    Video ngan hon `want` thi lay tron ven.

    `window` (2026-09-05) la vung da duoc CHAM BANG MAT va xac nhan dung chu
    de — xem `webui.clip_windows()`. Khong co no thi bac thang duoi day chon
    "tu dau clip" lam duong lui, ma dau mot clip YouTube la intro: logo kenh,
    thumbnail cau view, bang gia. Do tren bai BYD Dolphin 2026: bay canh dau
    cua video giao ra deu lay tu giay 0-32 cua mot clip review, tuc toan bo
    la phan branding — mot con ca heo ve, mot chiec xe cam khong phai BYD, va
    mot cai bang "$30,000".
    """
    dur = num(video.get("dur"))
    want = max(0.0, min(num(want), dur))
    if want <= 0:
        return 0.0, 0.0
    if dur - want <= 0.05:
        return 0.0, round(dur, 3)
    hit = cache_window(segments, want, dur, set(terms or ()))
    if hit:
        a, b = hit
    else:
        a, b = dense_window(bounds, want, dur)
    b = snap_end(b, bounds, floor=a + VIDEO_MIN_USE)
    if b - a < VIDEO_MIN_USE:
        a, b = 0.0, want
    a, b = clamp_window(a, b, window, dur)
    return round(a, 3), round(min(b, dur), 3)


# Vai tro cua MOT CANH tren timeline. Ba vai tro dau la video, D la anh —
# tuc moi canh deu co vai tro, va ca clip doc duoc thanh mot cong thuc:
#
#     A D D B B D D C
#
# Doc: moi dau bang canh soc (tieng that) -> ke bang anh -> chen tu lieu tat
# tieng dung luc loi doc noi toi no -> ke tiep -> het loi doc thi tra man hinh
# cho tu lieu can nghe.
ROLE_HOOK, ROLE_DOC, ROLE_LISTEN, ROLE_IMAGE = "A", "B", "C", "D"


def scene_of(name, start, end, nat_db, role):
    """Mot canh video. `role` + `from_video` de goi ben doc ra cong thuc."""
    return {"src": name, "in": round(num(start), 3),
            "dur": round(num(end) - num(start), 3),
            "motion": "still", "nat_db": nat_db, "role": role,
            "from_video": True}


def fill_red_with_video(rows, videos, durs=None, used_from=None, windows=None):
    """Lap o do bang VIDEO khi khong tim duoc anh nao dat. Tra `(rows, n)`.

    Vi sao ton tai: tu 2026-09-05 o nao khong co anh qua duoc cong vision thi
    mang co `strict_visual` va KHONG duoc lap bang anh khac cua bai — doi mot
    anh khong lien quan lay mot anh khong lien quan khac thi khong duoc gi.
    Nhung de nguyen thi `/api/render` tu choi ca bai: do tren bai BYD Dolphin
    2026, ba o do con lai lam ca job khong ra video nao.

    Clip da qua cong chu de (`video_on_topic`) thi la tu lieu DUNG bai — dat
    no vao o do la lua chon dung nhat con lai. Day la ngoai le CO Y cua
    `MID_MAX_SHARE`: tran do chan mot clip nuot tron timeline khi con cho
    chon, o day thi khong con gi de chon.

    Bat bien `-stream_loop`: `in + dur` khong bao gio duoc vuot do dai file.
    Moi clip mang mot con tro rieng, chay het VUNG thi quay ve dau vung.

    `videos` phai da duoc goi ben xep theo THANG UU TIEN (video cua bai truoc)
    va da loai nhung clip ma `plan_blocks()` tu choi — ham nay lay theo dung
    thu tu nhan duoc.
    """
    rows = [dict(x) if isinstance(x, dict) else x for x in (rows or [])]
    vids = [v for v in (videos or []) if v.get("name")]
    if not vids:
        return rows, 0
    durs = dict(durs or {v["name"]: num(v.get("dur")) for v in vids})
    wins = dict(windows or {})
    cur = dict(used_from or {})
    n, k = 0, 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        if not (row.get("need") or not row.get("src")):
            continue
        d = round(num(row.get("dur")), 3)
        if d <= 0:
            continue
        placed = False
        for _ in range(len(vids)):          # thu tung clip, khong ket o mot cai
            v = vids[k % len(vids)]
            k += 1
            name = v["name"]
            total = num(durs.get(name))
            # Chi duoc cat trong VUNG da nhin va xac nhan dung chu de. Thieu
            # cho nay thi o do duoc lap bang dung phan intro ma
            # `clip_windows()` vua cat cong xac dinh la khong dung duoc — do
            # tren bai BYD Dolphin 2026, canh 2 lay `in: 0.0` cua mot clip
            # YouTube, tuc logo kenh.
            w0, w1 = wins.get(name) or (0.0, total)
            w0, w1 = max(0.0, num(w0)), min(num(w1), total)
            if w1 - w0 < d:
                continue
            at = num(cur.get(name))
            if at < w0 or at + d > w1:
                at = w0                     # het vung: quay ve dau VUNG
            keep = dict(row)
            keep.update(scene_of(name, at, at + d, NAT_MUTE, ROLE_DOC))
            keep["dur"] = d
            keep.pop("need", None)
            # Giu dau vet: o nay dung tu lieu chung cua bai, khong phai hinh
            # dat rieng cho no. AGENTS.md muc 8.
            keep["visual_quality"] = "NEEDS_REVIEW"
            keep["filled"] = True
            keep.pop("strict_visual", None)
            row.clear()
            row.update(keep)
            cur[name] = at + d
            n += 1
            placed = True
            break
        if not placed:
            continue
    return rows, n


def formula(scenes):
    """Cong thuc cua ca clip: "A D D B B D D C".

    Canh khong mang `role` la canh anh — vai tro D. Mot dong nay noi duoc ca
    bo cuc ma khong phai mo `_plan.json`.
    """
    return " ".join(str((s or {}).get("role") or ROLE_IMAGE)
                    for s in (scenes or []) if isinstance(s, dict))


def video_terms(video, segments=None):
    """Tu khoa mo ta noi dung mot video."""
    out = terms_of(video.get("alt") or "") | terms_of(video.get("name") or "")
    for _, _, tk in seg_rows(segments):
        out |= tk
    return out


def mid_block(video, scenes, start_at, bounds=None, segments=None, terms=(),
              claims=None, share=MID_MAX_SHARE, window=None):
    """Doan B: thay MOT DAY canh lien nhau bang video, tieng tat.

    Thay 1-1 chu khong chen moc moi, nen so canh khong doi va chi so
    `scene_claims` van khop — day la ly do vai tro B khong lam lech bat cu thu
    gi o ha nguon (`red_scene_claims`, `automation_scene_fill`).

    Tra (chi_so_dau, [canh moi]) hoac None khi khong day nao vua.
    """
    dur = num(video.get("dur"))
    rows = [x for x in (scenes or []) if isinstance(x, dict)]
    vt = video_terms(video, segments)
    # Tran phu: clip dai hon ca bai thi khong duoc lay ca bai. Tinh tren TOAN
    # BO khoang voice chu khong phai phan con lai tu `start_at` — neu khong,
    # clip thu hai lai nuot tron phan du.
    span = sum(num(r.get("dur")) for r in rows)
    # Tran phu, hai tang:
    #
    # - `share` chan mot clip nuot tron timeline khi CON CHO CHON. Anh (vai
    #   tro D) da duoc ghep vao dung cau loi doc cua no; day clip len tren la
    #   vut ket qua ghep do di.
    # - Nhung O DO thi khong co gi de vut. Tran duoc nang len bang tong do dai
    #   cac o do: clip duoc phep lap het chung, du vuot `share`.
    #
    # Do tren bai BYD Dolphin 2026: voice 69s, video cua bai 51s + 3 anh du
    # cho 13/14 canh — nhung tran 45% cat con 31s nen bo tim ket luan "thieu 5
    # canh" va ra mang tim nguon ngoai khong can thiet.
    red_span = sum(num(r.get("dur")) for r in rows[start_at:]
                   if r.get("need") or not r.get("src"))
    cap = max(VIDEO_MIN_USE, span * share, red_span) if span else dur
    # Khong day nao duoc dai hon DOAN dung duoc dai nhat cua clip: cat qua
    # ranh doan la cat vao dung phan vua bi loai.
    cap = min(cap, window_span(window, dur))
    best = None
    for i in range(start_at, len(rows)):
        total = 0.0
        for j in range(i, len(rows)):
            d = num(rows[j].get("dur"))
            if total + d > min(dur + 0.05, cap):
                break
            total += d
            if total < VIDEO_MIN_USE:
                continue
            # Vai tro B la "tai lieu tham khao bam sat noi dung voice dang
            # doc", nen cho dat khong phai la day canh DAU TIEN vua, ma la day
            # canh ma LOI DOC noi dung thu video dang cho thay. Khong co bang
            # chung (video khong alt, khong cache) thi diem = 0 o moi cho va
            # luat lui la day dai nhat — van xac dinh, chi la khong biet gi.
            # UU TIEN O DO. Anh (vai tro D) da duoc ghep vao dung cau loi
            # doc cua no; day mot clip len tren la vut ket qua ghep do di.
            # Do tren bai BYD Dolphin 2026: hai clip ngoai phu tron 14/14
            # canh, cong thuc ra "B B B ... B" — nam tam anh vua tim dung
            # theo tung canh khong len hinh lay mot giay.
            red = sum(1 for r in rows[i:j + 1]
                      if r.get("need") or not r.get("src"))
            hit = claim_hits(vt, claims or [], i, j) if vt else 0
            key = (red, hit, total)
            if best is None or key > best[0]:
                best = (key, i, j)
    if best is None:
        # Khong day canh nao vua: video ngan hon CA canh ngan nhat. Do la
        # truong hop pho bien nhat cua bao Viet — GIF chuyen mp4 dai 2-3 giay,
        # con canh cat theo cau doc thi 3,4-6,5 giay.
        #
        # Luc do CAT CANH cho vua video: phan dau la video, phan du van la
        # tam anh cu chay tiep. Doi lai: moc cat moi KHONG phai moc cau, tuc
        # pha nguyen tac "mot canh = mot y tron ven" cua `voice_scene_cuts()`.
        # Day la danh doi da duoc nguoi dung chot; khong co cach nao vua dung
        # duoc video ngan vua giu moi moc la moc cau.
        return split_one(video, rows, start_at, bounds, segments, terms,
                         claims, window)

    (_, _, total), i, j = best
    a, _ = pick_segment(video, total, bounds=bounds, segments=segments,
                        terms=terms, window=window)
    out, cur = [], a
    for k in range(i, j + 1):
        # Giu DUNG do dai canh cu — day la cho luat "thay 1-1" duoc ep: tong
        # thoi luong khong doi, so canh khong doi, chi so khong lech.
        d = round(num(rows[k].get("dur")), 3)
        row = scene_of(video["name"], cur, cur + d, NAT_MUTE, ROLE_DOC)
        row["dur"] = d
        out.append(row)
        cur += d
    return {"at": i, "take": j - i + 1, "rows": out, "split": False}


def split_one(video, rows, start_at, bounds, segments, terms, claims,
              window=None):
    """Cat MOT canh lam hai: phan dau la video, phan du la tam anh cu.

    Chon canh ma loi doc dang noi dung thu video cho thay; hoa diem thi lay
    canh dai nhat (phan du con rong rai nhat).
    """
    # Doan dung duoc CUA CLIP, khong phai ca file: `window` co the cat bot
    # phan intro. Tinh truoc `v` roi moi do voi do dai canh — lay ca file lam
    # `v` rồi kep sau la `rest` bi tinh sai va tong thoi luong lech.
    dur = num(video.get("dur"))
    wa, wb = clamp_window(0.0, dur, window, dur)
    v = round(wb - wa, 3)
    vt = video_terms(video, segments)
    best = None
    for k in range(start_at, len(rows)):
        d = num(rows[k].get("dur"))
        if d - v < SPLIT_MIN_REST:
            continue
        key = (claim_hits(vt, claims or [], k, k) if vt else 0, d)
        if best is None or key > best[0]:
            best = (key, k)
    if best is None:
        return None
    k = best[1]
    old = rows[k]
    rest = dict(old)
    rest["dur"] = round(num(old.get("dur")) - v, 3)
    # Khong mac dinh lay tu giay 0: dau mot clip YouTube la intro/branding.
    head = scene_of(video["name"], wa, wa + v, NAT_MUTE, ROLE_DOC)
    return {"at": k, "take": 1, "rows": [head, rest], "split": True}


# ---- BO PHAN TICH NOI DUNG: video nay thuoc A, B hay C -------------------
#
# Ba vai tro khac nhau o NOI DUNG, khong o do dai:
#   A = canh gay soc, giu chan nguoi xem ngay giay dau
#   B = tu lieu minh hoa, bam sat dieu loi doc dang ke — xem la du, khong can nghe
#   C = tu lieu can CA XEM LAN NGHE: loi khai, phong van, tieng hien truong
#
# Mat do cat canh va "co tieng noi khong" chi la SUY DOAN tu tin hieu ky thuat.
# Muon biet mot doan co gay soc hay khong thi phai hieu no dang cho thay cai
# gi — do la viec cua bo phan tich video (`video_understand.build_media_segments`
# sinh mo ta tung doan bang vision, ghi vao `_media/<sha>.json`).
#
# Nen: co mo ta thi HOI AI; khong co thi roi ve suy doan. Cung nep voi
# `scene_sourcer.plan_shots()` — AI truoc, tu khoa xac dinh lam duong lui.
ROLE_SYS = (
    "Ban la bien tap hinh anh cho video tin tuc dang doc (TikTok, tieng Viet). "
    "Voi moi video tu lieu, hay noi no nen dung o dau trong clip. "
    "Chi tra ve JSON, khong giai thich, khong markdown."
)

ROLE_TASK = """Bai: {title}

Loi doc: {script}

Duoi day la cac video tu lieu da tai ve, kem mo ta noi dung tung doan.
Voi moi video, chon MOT vai tro:

  "A" — canh GAY SOC / dat gia nhat, dat truoc loi doc lam moi mo dau, bat
        tieng that. Chi chon A cho video co canh that su giu duoc chan nguoi
        xem trong 5-10 giay dau.
  "B" — tu lieu minh hoa, chay TRONG luc loi doc, TAT TIENG. Chon B khi xem
        la du hieu, khong can nghe.
  "C" — tu lieu can CA XEM LAN NGHE (loi khai, phong van, tieng hien truong),
        chay SAU khi loi doc xong, bat tieng that.
  "bo" — khong dung duoc: mo, khong lien quan, hoac chi la quang cao.

Voi A va C, chon them doan dep nhat: "start"/"end" tinh bang giay trong video.

Tra ve DUNG mot mang JSON, moi video mot phan tu:
[{{"name": "...", "role": "A|B|C|bo", "start": 0, "end": 8, "why": "..."}}]

Cac video:
{videos}
"""


def describe(video, segments, speech, dur):
    """Mo ta mot video cho AI doc — do dai, co tieng noi, va noi dung tung doan."""
    lines = ["- %s | dai %.1fs | %s" % (
        video.get("name"), num(dur),
        "co tieng noi" if speech else "khong co tieng noi")]
    if video.get("alt"):
        lines.append("  chu thich: " + str(video["alt"])[:160])
    for seg in (segments or [])[:12]:
        if not isinstance(seg, dict):
            continue
        text = seg.get("transcript") or ""
        vis = seg.get("visual")
        if isinstance(vis, dict):
            bits = []
            for key in ("observations", "on_screen_text"):
                val = vis.get(key) or []
                bits += [str(x) for x in (val if isinstance(val, list) else [val])]
            vis = " · ".join(bits)
        lines.append("  %.1f-%.1fs: %s" % (
            num(seg.get("source_start")), num(seg.get("source_end")),
            (str(vis or "") + (" | noi: " + str(text) if text else ""))[:200]))
    return "\n".join(lines)


def role_prompt(videos, facts, title, script):
    rows = [describe(v, facts[v["name"]]["segments"],
                     facts[v["name"]]["speech"], v["dur"]) for v in videos]
    return ROLE_TASK.format(title=" ".join(str(title or "").split())[:160],
                            script=" ".join(str(script or "").split())[:900],
                            videos="\n".join(rows))


def parse_roles(raw, videos):
    """Doc tra loi AI thanh {ten: {"role", "start", "end", "why"}}.

    Khong bao gio nem loi: video nao AI khong noi toi, hoac noi khong hieu
    duoc, thi khong co mat trong dict va goi ben tu suy doan cho no.
    """
    text = str(raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text).strip()
    start = text.find("[")
    rows = []
    if start >= 0:
        for end in range(len(text), start, -1):
            if text[end - 1] != "]":
                continue
            try:
                got = json.loads(text[start:end])
            except ValueError:
                continue
            if isinstance(got, list):
                rows = [r for r in got if isinstance(r, dict)]
            break
    names = {str(v.get("name")) for v in videos or []}
    out = {}
    for row in rows:
        name = str(row.get("name") or "")
        # Lay NGUYEN chu roi so khop, khong cat ky tu dau: "bo" (AI noi khong
        # dung duoc) ma cat mot ky tu thi thanh "B", tuc mot clip quang cao bi
        # AI loai lai duoc dat vao giua bai lam tu lieu minh hoa.
        role = norm(row.get("role")).strip()
        role = role.upper() if role in ("a", "b", "c") else ""
        if name not in names or role not in ("A", "B", "C"):
            if name in names:
                out[name] = {"role": "", "why": str(row.get("why") or "")[:200]}
            continue
        out[name] = {"role": role, "start": num(row.get("start")),
                     "end": num(row.get("end")),
                     "why": str(row.get("why") or "")[:200]}
    return out


def analyze_roles(videos, facts, title="", script="", ai=None, on_log=None):
    """Vai tro cua tung video theo NOI DUNG. `ai(sys, user) -> str`.

    Khong co AI / AI loi -> tra {} va goi ben roi ve suy doan ky thuat. Viec
    do duoc ghi log chu khong im lang: hai duong cho ra hai chat luong khac
    han, nguoi doc log phai biet minh dang xem duong nao.
    """
    say = on_log or (lambda *_: None)
    if not videos:
        return {}
    if ai is None:
        say("phan tich video: khong co AI — dung suy doan ky thuat "
            "(mat do cat canh + co tieng noi)")
        return {}
    try:
        raw = ai(ROLE_SYS, role_prompt(videos, facts, title, script))
    except Exception as exc:
        say("phan tich video: AI loi (%s) — dung suy doan ky thuat" % exc)
        return {}
    roles = parse_roles(raw, videos)
    say("phan tich video: AI xep vai tro cho %d/%d clip"
        % (sum(1 for r in roles.values() if r.get("role")), len(videos)))
    return roles


def plan_blocks(videos, voice_dur, scenes=None, *, claims=None, bounds_of=None,
                segments_of=None, speech_of=None, window_of=None, own_of=None,
                terms=(), ai=None, title="", script="", on_log=None,
                total_max=TOTAL_MAX, tail_max=VIDEO_TAIL_MAX,
                hook_max=HOOK_MAX):
    """Xep moi video vao mot vai tro A / B / C.

    Tra dict:
      hook     : [canh] dat TRUOC voice, tieng FULL (co the rong)
      mid      : [(chi_so_dau, [canh])] thay tai cho trong khoang voice, tat tieng
      tail     : [canh] dat SAU voice, tieng FULL (co the rong)
      voice_at : giay voice bat dau = tong do dai hook
      used     : [{"name", "role", "start", "end"}]
      skipped  : [{"name", "dur", "reason"}]

    Luat gan vai tro:
      A (hook) — clip DONG nhat (mat do cat canh), diem bam bai la tieu chi
                 phu. Chi mot cai; bat nguoi xem doi hai lan la mat ho.
      C (duoi) — clip CO TIENG NOI: loi khai, phong van, hien truong. Thu can
                 nghe thi phai duoc nghe, ma trong luc voice doc thi khong the.
      B (giua) — con lai: tai lieu minh hoa, tat tieng, dat vao day canh ma
                 LOI DOC dang noi dung thu no cho thay (xem `mid_block`).

    THANG UU TIEN (`own_of` — clip lay tu chinh bai hay tim ben ngoai):
      1. Video CUA BAI nhan cho truoc o CA BA vai tro. No la tu lieu cua chinh
         toa soan dang dan bai.
      2. Video cua bai da giu A -> clip tim ngoai CHI duoc lam B: chay tat
         tieng trong luc voice doc. Vai tro C tra ca man hinh lan TIENG cho
         mot clip — do la thu chi danh cho tu lieu cua bai.
      3. Anh (vai tro D) tron vao theo dung cau loi doc; anh tim ngoai chi lap
         nhung o con do sau khi da dung het media cua bai.

    `bounds_of` / `segments_of` / `speech_of` deu co the None — ham van chay,
    chi kem thong minh hon.
    """
    ok, skipped = classify(videos)
    voice_dur = num(voice_dur)
    scenes = [x for x in (scenes or []) if isinstance(x, dict)]
    facts = {}
    for v in ok:
        segs = segments_of(v["name"]) if segments_of else None
        bnds = bounds_of(v["name"]) if bounds_of else None
        facts[v["name"]] = {
            "segments": segs,
            "bounds": bnds,
            "score": relevance(v, terms, segs),
            "action": action(bnds, v["dur"], min(hook_max, v["dur"])),
            "speech": bool(speech_of(v["name"])) if speech_of else False,
            # Vung DA DUOC NHIN va xac nhan dung chu de. Ngoai vung nay khong
            # duoc cat, du bac thang chon doan co "chi" ra do.
            "window": window_of(v["name"]) if window_of else None,
            # Clip nay lay tu CHINH BAI hay tim tu ben ngoai.
            "own": bool(own_of(v["name"])) if own_of else False,
        }

    # Bo phan tich noi dung noi truoc; suy doan ky thuat chi lo phan no khong
    # noi toi. `roles[ten]["role"]` rong = AI da xem va khong dung duoc.
    roles = analyze_roles(ok, facts, title, script, ai, on_log)
    say = on_log or (lambda *_: None)
    for v in list(ok):
        r = roles.get(v["name"])
        if r is not None and not r.get("role"):
            if facts[v["name"]]["own"]:
                # Video CUA BAI khong bi AI phu quyet. AI chi duoc GOI Y vai
                # tro cho no, khong duoc loai no.
                #
                # Do tren bai BYD Dolphin 2026: AI bo video 51 giay cua chinh
                # bai voi ly do "khong co mo ta noi dung cu the cua cac doan
                # video" — trong khi do la clip DUY NHAT co `segments` (12
                # doan, cache doc duoc, schema khop). Ly do sai, va hau qua la
                # ca timeline thanh clip cua nguoi khac. Thang uu tien khong
                # duoc phu thuoc vao viec AI co doc dung hay khong.
                say("giu video cua bai du AI bo (%s)" % (r.get("why") or "")[:80])
                roles.pop(v["name"], None)
                continue
            skipped.append({"name": v["name"], "dur": v["dur"],
                            "reason": "AI danh gia khong dung duoc"
                                      + (": " + r["why"] if r.get("why") else "")})
            ok = [x for x in ok if x["name"] != v["name"]]

    def wanted(name, role):
        return (roles.get(name) or {}).get("role") == role

    def ai_cut(video, want):
        """Doan AI chi dinh, kep lai cho nam gon trong file va trong ngan sach.

        Kep them vao `window`: AI xep vai tro chi doc TEN FILE va mo ta doan
        (neu co), no khong nhin thay khung hinh nao — do tren bai BYD Dolphin
        2026 no chon `start: 0` cho mot clip co 32 giay dau la intro.
        """
        r = roles.get(video["name"]) or {}
        a, b = num(r.get("start")), num(r.get("end"))
        a, b = clamp_window(a, b, (facts.get(video["name"]) or {}).get("window"),
                            num(video.get("dur")))
        if b - a < VIDEO_MIN_USE:
            return None
        a = max(0.0, min(a, num(video["dur"]) - VIDEO_MIN_USE))
        b = min(b, num(video["dur"]), a + num(want))
        return (round(a, 3), round(b, 3)) if b - a >= VIDEO_MIN_USE else None

    used, hook, mid, tail = [], [], [], []
    left = list(ok)
    only_mid = set()      # clip da giu mot vai tro, chi con duoc lam B

    # ---- A: hook -----------------------------------------------------------
    # Clip du ngan de dat truoc voice. Clip dai cung duoc, nhung phai cat con
    # <= hook_max — luc do no vao vai tro nay bang mot doan, khong tron ven.
    # Vai tro A can canh GAY SOC — thu giu chan nguoi xem o giay dau. Cai do
    # khong do duoc truc tiep, nen xep theo DO DONG (mat do cat canh) truoc,
    # roi moi toi do bam bai. Clip khong co moc cat (khong chay duoc ffmpeg)
    # deu co `action = 0`, luc do diem bam bai quyet dinh — vẫn xac dinh.
    cands = [v for v in left if wanted(v["name"], "A")] or \
            ([] if roles else [v for v in left if v["dur"] >= VIDEO_MIN_USE])
    # THANG UU TIEN: video CUA CHINH BAI nhan cho truoc. Con clip cua bai vua
    # vai tro nay thi khong xet clip tai ve — hook la ba giay dat nhat cua
    # video, va tu lieu cua chinh toa soan dang dan bai la thu xung dang nhat
    # dat vao do.
    own_cands = [v for v in cands if facts[v["name"]]["own"]]
    if own_cands:
        cands = own_cands
    if cands and voice_dur + VIDEO_MIN_USE <= total_max:
        pick = max(cands, key=lambda v: (facts[v["name"]]["action"],
                                         facts[v["name"]]["score"], -v["dur"]))
        # Con it hon HOOK_MIN giay truoc loi doc thi thoi: mot hook 2 giay la
        # mot cai chop, va no van an mat 2 giay dau cua nguoi xem.
        want = min(hook_max, pick["dur"], max(0.0, total_max - voice_dur))
        if want >= HOOK_MIN:
            f = facts[pick["name"]]
            cut = ai_cut(pick, want)
            a, b = cut if cut else pick_segment(
                pick, want, bounds=f["bounds"], segments=f["segments"],
                terms=terms, window=f["window"])
            if b - a >= HOOK_MIN:
                hook = [scene_of(pick["name"], a, b, NAT_FULL, ROLE_HOOK)]
                used.append({"name": pick["name"], "role": "hook",
                             "start": a, "end": b, "score": f["score"],
                             "action": f["action"]})
                # Video CUA BAI duoc giu lai de con lam vai tro B: mot clip 51
                # giay cho 9 giay hook van con 42 giay tu lieu. Loai no khoi
                # `left` nhu clip ngoai thi bai chi co MOT clip se ra "A D D D
                # ... D" — hook 9 giay roi 15 canh anh tinh lap lai, du trong
                # kho co san 42 giay hinh dong CUA CHINH BAI.
                #
                # Doan da dung lam hook bi cat khoi vung con lai, khong thi
                # nguoi xem gap lai dung canh vua thay o giay dau.
                spare = []
                if f["own"]:
                    dur = num(pick["dur"])
                    for x, y in (norm_windows(f["window"], dur)
                                 or [(0.0, dur)]):
                        for lo, hi in ((x, min(y, a)), (max(x, b), y)):
                            if hi - lo >= VIDEO_MIN_USE:
                                spare.append((lo, hi))
                if spare:
                    f["window"] = spare
                    # Giu lai CHI de lam vai tro B. Cho no lam luon C thi mot
                    # bai co dung mot clip ra "A ... C" voi doan duoi 41 giay
                    # chay SAU khi het loi doc — video 77 giay thanh 119 giay.
                    # Vai tro B moi la cho cua tu lieu trong luc voice doc.
                    only_mid.add(pick["name"])
                else:
                    left = [v for v in left if v["name"] != pick["name"]]

    hook_dur = sum(num(s["dur"]) for s in hook)

    # ---- C: duoi (clip co tieng noi) ---------------------------------------
    talkers = [v for v in left if wanted(v["name"], "C")
               and v["name"] not in only_mid] or \
              ([] if roles else [v for v in left
                                 if facts[v["name"]]["speech"]
                                 and v["name"] not in only_mid])
    own_talkers = [v for v in talkers if facts[v["name"]]["own"]]
    if own_talkers:
        talkers = own_talkers
    elif hook and facts[hook[0]["src"]]["own"]:
        # Video cua bai da giu A. Clip tim ngoai luc nay CHI duoc lam B — tu
        # lieu chay tat tieng trong luc voice doc. Vai tro C tra man hinh va
        # tra CA TIENG cho mot clip, do la thu chi danh cho tu lieu cua bai.
        for v in talkers:
            skipped.append({"name": v["name"], "dur": v["dur"],
                            "reason": "clip ngoai khong lam doan duoi khi "
                                      "video cua bai da giu hook"})
        names = {v["name"] for v in talkers}
        left = [v for v in left if v["name"] not in names]
        talkers = []
    # Cung ly le voi HOOK_MIN: mot doan duoi 2 giay khong ai kip xem, ma van
    # keo dai clip. Khong du cho thi noi thang la het cho.
    budget = tail_budget(voice_dur, hook_dur, total_max, tail_max)
    if talkers and budget >= TAIL_MIN:
        pick = max(talkers, key=lambda v: (facts[v["name"]]["score"], v["dur"]))
        f = facts[pick["name"]]
        cut = ai_cut(pick, budget)
        a, b = cut if cut else pick_segment(
            pick, budget, bounds=f["bounds"], segments=f["segments"],
            terms=terms, window=f["window"])
        if b - a >= TAIL_MIN:
            tail = [scene_of(pick["name"], a, b, NAT_FULL, ROLE_LISTEN)]
            used.append({"name": pick["name"], "role": "tail",
                         "start": a, "end": b, "score": f["score"]})
            left = [v for v in left if v["name"] != pick["name"]]
    elif talkers and budget < TAIL_MIN:
        for v in talkers:
            skipped.append({"name": v["name"], "dur": v["dur"],
                            "reason": "het tran thoi luong cho doan duoi"})
        left = [v for v in left if not facts[v["name"]]["speech"]]

    # ---- B: giua bai, tat tieng --------------------------------------------
    #
    # Thu tu: clip CO `segments` di truoc, roi moi toi diem bam bai.
    #
    # `segments` chi co voi clip da di qua `understand_video` — trong thuc te
    # do la video CUA CHINH BAI BAO. No la clip duy nhat ta that su biet quay
    # gi (mo ta tung doan do vision sinh ra), va la tu lieu cua chinh toa soan
    # dang dan bai. Xep no ngang hang voi clip tai ve tu YouTube roi so diem
    # tu trung la de no thua vi mot ly do khong lien quan gi toi bien tap: do
    # tren bai BYD Dolphin 2026, hai clip YouTube nuot het timeline truoc, va
    # video cua chinh bai bi bo voi ly do "khong canh nao du cho".
    at = 0
    for v in sorted(left, key=lambda v: (not facts[v["name"]]["own"],
                                         not facts[v["name"]]["segments"],
                                         -facts[v["name"]]["score"])):
        f = facts[v["name"]]
        block = mid_block(v, scenes, at, bounds=f["bounds"],
                          segments=f["segments"], terms=terms, claims=claims,
                          window=f["window"])
        if not block:
            skipped.append({"name": v["name"], "dur": v["dur"],
                            "reason": "khong canh nao du cho, ke ca sau khi cat"})
            continue
        mid.append(block)
        at = block["at"] + block["take"]
        vrows = [r for r in block["rows"] if r.get("from_video")]
        used.append({"name": v["name"], "role": "mid",
                     "start": vrows[0]["in"],
                     "end": round(vrows[-1]["in"] + vrows[-1]["dur"], 3),
                     "score": f["score"], "split": block["split"]})

    return {"hook": hook, "mid": mid, "tail": tail,
            "voice_at": round(hook_dur, 3), "used": used, "skipped": skipped}
