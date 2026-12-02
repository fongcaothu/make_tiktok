---
name: competitor-video
description: >-
  Phân tích + tái biên tập một video đối thủ thành video của mình, ngay trên
  timeline make_tiktok. Dùng skill này bất cứ khi nào người dùng dán link video
  đối thủ (TikTok/YouTube) vào ô "Lấy bài" và muốn hệ thống tự: tải video, đưa
  lên Cảnh chính, NGHE TOÀN BỘ audio rồi chuyển nội dung thành của mình (AI viết
  lại + TTS đọc), tách bỏ hook của đối thủ để tìm footage gốc, cắt ghép lại và
  đối chiếu độ dài với voice. Cũng dùng làm khuôn mẫu để mở rộng thêm các skill
  cho nhiều DẠNG video đối thủ khác (hài, review, tin nóng…).
---

# Video đối thủ — phân tích & tái biên tập

Skill này đóng gói quy trình "giải mã" một video đối thủ và tự dựng lại theo
phong cách của mình. Kênh đối thủ thường: lấy 1 video gốc → trích 1 đoạn hook
đưa lên đầu (đè hook-PNG + voice của họ) → phát video gốc ở giữa/cuối, xen
b-roll/meme. Việc của hệ thống là **tìm ra video gốc nằm bên trong** video đối
thủ, rồi tự dựng lại với voice của mình.

Đây là **skill mẫu cho một DẠNG video đối thủ** (tin gây tranh cãi / phản cảm).
Đối thủ có nhiều dạng video khác nhau → sau này tạo thêm skill riêng cho từng
dạng, kế thừa phần khung chung ở đây.

---

## Quy trình (đúng THỨ TỰ bước — thứ tự là điểm mấu chốt)

```
link copy → dán vào ô "Lấy bài" → DETECT
   ├─ link báo            → flow Nhập bài như cũ (skill tiktok-news-video)
   └─ link video đối thủ  → vào workspace timeline (skill này)
```

Khi vào timeline, chạy lần lượt:

### 1. Download video đối thủ
- **Khoá thao tác người dùng** (chặn sửa timeline trong lúc job chạy).
- **Tooltip Downloading** hiện rõ trạng thái: `đang download` / `thành công` /
  `không thành công` (lấy từ log job, hiện trên thanh trạng thái `#status`).
- Dùng **cache theo URL** (`SF._download`): cùng một link không tải lại, tránh
  TikTok chặn IP (`"Your IP address is blocked"`). Retry 5 lần, backoff thưa.

### 2. Video đối thủ vào Cảnh chính
- Tải xong → **copy `goc-1.mp4` vào folder project, thêm làm Cảnh chính** ngay
  (đặt `media_done=true` để client thấy video hiện lên timeline).
- Video đối thủ xuất hiện trên track Cảnh chính trước khi mọi phân tích chạy.

### 3. Phân tích VOICE — hiện tại là NGHE TOÀN BỘ audio (chạy trước hình ảnh)
- **Tooltip "đang nghe audio video đối thủ"**.
- Chạy ngầm: tách audio (`VU.extract_audio`) → **transcribe TOÀN BỘ audio**
  (`gemini_transcribe`), tức là cả voice đối thủ lẫn tiếng footage/nhạc nền
  trộn chung một transcript. **Chưa tách riêng voice đối thủ ra khỏi footage**
  — chưa có mô hình tách nguồn. Với dạng tin bình luận (voice đối thủ đè
  tiếng footage) thì transcript xấp xỉ lời dẫn chính; khi footage có lời nói
  riêng (phỏng vấn, người trong clip nói) thì transcript lẫn cả hai — ghi chú
  này ở đây và trong log job, không tuyên bố đã tách voice.
- Transcript → **AI viết lại** thành nội dung của mình (`ai_rewrite`, giữ
  nguyên con số/tên riêng, mở bằng chi tiết đắt giá, trung lập). Ghi
  `content_data.txt` (`[VOICE_CONTENT]` sạch + `[VOICE_MARKS]` nếu có đoạn
  đánh dấu lên hình).

### 4. TTS đọc voice AI vừa viết
- **Loading TTS hiện trên layer Voice** (`voice.wav` + thanh tiến độ trên track
  Audio — cơ chế `isTtsJob('competitor-voice')` + `drawVoiceTrack`).
- Giọng mặc định `vieneu:Giọng nữ thánh thót` (giọng chính của hệ thống) speed 1.2; đây cũng
  là giọng bắt buộc cho flow link báo/Facebook để mọi nội dung tạo từ link có
  cùng một giọng.

### 5. Phân tích HÌNH ẢNH trên Cảnh chính (sau khi voice đã vào layer Voice)
- **Tooltip đầy đủ từng bước**: dò cắt cảnh → fingerprint (pixel-median + dHash)
  → gom cụm nguồn → phát hiện hook/lặp lại → **tìm footage gốc**.
- Logic ở `source_finder.py`: `scene_bounds` → `run_worker` (fingerprint) →
  `cluster_families` (cùng camera = cùng nguồn) → `detect_hook` → `find_repeats`
  (hook = bản sao time-shift) → `extract_runs` khâu nối.
- **Lược bỏ hook của đối thủ**: đoạn hook (overlay tĩnh hoặc đoạn đầu nguồn) bị
  loại khỏi footage gốc; cảnh b-roll/meme chèn là cụm "lạc loài" → loại.
- **Gom đủ góc máy, bỏ mảnh vụn** *(thêm 2026-09-03)*: `cluster_families()` gom
  theo màu/bố cục nên một bản ghi quay **hai góc máy** ra hai cụm, và bản cũ chỉ
  giữ cụm dài nhất — tức vứt mất một nửa footage gốc.
  `merge_side_families()` nhận thêm cụm phụ khi nó **nằm xen giữa** cụm chính
  (`lo < i < hi`), mỗi đoạn dài `>= ANGLE_MIN_SEC` (2,5s) và cả cụm chiếm
  `>= ANGLE_MIN_SHARE` (10%) — hai dấu hiệu tách góc máy thật khỏi b-roll chèn
  (b-roll là những lát 1–2 giây, hay nằm ở đầu/cuối).
  Rồi `tidy_runs()` nối các run cách nhau `<= 0,75s` và bỏ run `< 1,0s`: dò cắt
  cảnh chạy ở ngưỡng 0,06 nên một cảnh liên tục hay bị băm thành nhiều đoạn
  0,4s — giữ nguyên thì timeline đầy những khung chớp. Vứt sạch thì giữ lại
  mảnh dài nhất, không bao giờ trả về rỗng.

### 6. Dựng ba đoạn HOOK / THÂN / ĐUÔI  *(`competitor_scenes()` trong webui.py)*

Đây là cấu trúc bắt buộc của một clip dựng từ footage gốc — **thứ tự và mức
tiếng của cả ba đoạn đều là một phần của thiết kế**, không phải mặc định:

| đoạn | hình | tiếng | hằng số |
|---|---|---|---|
| **A. HOOK** | 5–10s cắt từ chính footage gốc, đưa lên đầu | tiếng gốc **FULL**, chưa có voice | `COMPETITOR_NAT_FULL = 0.0` |
| **B. THÂN** | footage gốc chạy, **cắt theo ranh giới câu của lời đọc** | footage **TẮT TIẾNG** để nhường voice | `COMPETITOR_NAT_MUTE = -60.0` |
| **C. ĐUÔI** | phần footage còn lại | tiếng gốc **FULL** trở lại — người xem xem trọn bản gốc | `COMPETITOR_NAT_FULL` |

- **Voice bắt đầu ở `at = hết hook`, không phải giây 0.** Bản đầu đặt
  `at: 0.0`, tức voice đè lên chính đoạn hook — cả cấu trúc mất nghĩa. Engine
  đã đỡ được việc này sẵn: clip voice có `at`, và `nat_db` là **theo từng
  cảnh** (`make_tiktok.py`, `levels = [it.get("nat_db", cfg.nat_db)]`) nên
  không phải sửa một dòng nào trong `files/engine/`.
- **Hook lấy bằng `competitor_hook_window()`**: `SF.pick_hook_window()` (mật độ
  cắt cảnh cao nhất) trước; hàm đó trả `None` cả khi *không có run nào đủ 5s*
  lẫn khi *cửa sổ hay nhất đã nằm ở đầu* — trường hợp sau vẫn phải có hook, chỉ
  là hook trùng phần đầu, nên rơi về `dau_footage`.
- **Thân cắt theo câu bằng `voice_scene_cuts()`** — đúng cơ chế của đường nhập
  bài. Có cache nội dung video (`_media/<sha>.json`, dựng ở bước 6b bằng
  `media_segment_cache()`) thì `competitor_segment_pick()` gọi `MM.assign()` để
  **đoạn footage nói về gì rơi đúng vào câu nói về cái đó**; chưa có cache thì
  thân đi theo thứ tự thời gian — vẫn đúng cấu trúc, chỉ là không biết đoạn nào
  nói về gì. Ứng viên bị giới hạn **trong phạm vi footage sạch**: cho hook đối
  thủ và b-roll quay lại qua đường này là mất công loại ở bước 5.
- **Mốc đối chiếu độ dài là `hook + voice`, không phải riêng `voice`.** Hook
  nằm *trước* voice nên nó không bù được một giây nào cho phần voice; lấy tổng
  cảnh so với riêng `voice_dur` thì một hook 10s che mất đúng 10s thiếu hình.
- **Lồng meme** nếu là video hài: hiện **chưa có thư viện meme → tạm bỏ qua**
  (thêm sau khi có kho meme).

### 7. Đối chiếu độ dài footage vs voice
- So tổng độ dài Cảnh chính (`sum(scenes.dur)`) với tổng độ dài Voice.
  - Cảnh chính **dài hơn** voice → OK.
  - Cảnh chính **ngắn hơn** voice → gọi ngay `competitor_autofill()` trong
    webui.py, bên trong chính job: nó dùng **cơ chế `auto_sources` hiện có**
    (Google CSE / DuckDuckGo) tải ảnh bổ sung và gắn vào cuối timeline, chia
    đều phần thiếu. Search không sẵn sàng hoặc không tìm được ảnh thì
    **fallback deterministic an toàn**: lặp lại đúng đoạn footage sạch dài
    nhất (cùng `src`/`in`/`dur`) đủ phủ phần thiếu — không cần mạng, không
    đụng vào các scene sạch đang có. Mọi trường hợp đều log rõ đã làm gì.

---

## Vai trò các file backend

| file | vai trò |
|---|---|
| `files/automation/source_finder.py` | Tìm footage gốc trong video đối thủ (scene, fingerprint, clustering, hook, repeat, extract) + download có cache |
| `files/source_find_worker.py` | Worker numpy (venv VieNeu): dHash khung hình, pixel-median, phát hiện overlay tĩnh |
| `files/web/webui.py` | Job `run_competitor_timeline_job` (timeline) + `run_competitor_decode_job` (modal) + `gemini_transcribe` + route `/api/competitor-timeline` + `/api/competitor-decode` |
| `files/web/static/app.js` | `startCompetitorTimeline()` (vào timeline + poll), `decodeComp()` (modal), `isVideoHost()`, `poll()` hiện tooltip/state, `jobKind`→`competitor-voice` |

## Luồng UI (realtime)

- `isVideoHost(url)` quyết định: TikTok/YouTube → competitor; báo/Facebook → cũ.
- `startCompetitorTimeline(url)` → POST `/api/competitor-timeline` → vào folder
  → `poll()` 700ms.
- `poll()` cập nhật `#status` (state) + **tooltip = dòng log mới nhất** (hành
  động đang chạy). `media_done` → loadPlan (video hiện lên Cảnh chính). Done →
  `refreshProject()` (nạp đầy đủ cảnh + voice + hook).
- Nút "Giải mã video đối thủ" (modal `decodeComp`) vẫn là đường thứ hai — chỉ xem
  kết quả, không vào timeline.

## Giới hạn đã biết & việc cần làm tiếp

- **Tách voice đối thủ vs footage**: hiện dùng toàn bộ audio → transcript (log
  và skill ghi rõ "nghe toàn bộ", không tuyên bố đã tách); khi footage có lời
  nói riêng cần mô hình tách nguồn/tách giọng.
- **Hook trong footage sạch**: heuristic mật độ cắt cảnh (`pick_hook_window`),
  deterministic và có test; cửa sổ tốt nhất đã ở đầu footage thì hook chính là
  phần đầu (`competitor_hook_window`, lý do `dau_footage`).
- **Ghép thân theo nội dung** chỉ chạy khi có khoá phân tích (`AI["key"]`) để
  dựng cache `_media`. Không có khoá thì thân đi theo thứ tự thời gian — log
  nói rõ, không tuyên bố đã ghép theo nội dung.
- **Chặn IP TikTok**: cache theo URL + retry thưa. Khi IP bị chặn tạm thời, thử
  lại sau; video chưa từng tải bắt buộc cần mạng.
- **Thư viện meme**: chưa có — bỏ qua bước lồng meme, thêm sau.
- **"Tìm thêm source" để lấp thời lượng**: đã nối trong job qua
  `competitor_autofill()` (auto_sources + fallback deterministic). Với cấu trúc
  A/B/C thì đường này gần như không chạy: voice chỉ phủ phần thân, mà tổng
  hình luôn là `hook + toàn bộ footage`.
- **DẠNG video đối thủ khác**: tạo skill mới kế thừa khung này (vd
  `competitor-comedy`, `competitor-review`) — chỉ khác bước nhận diện voice &
  cách cắt ghép.

## Cách chạy

```bash
python3 files/web/webui.py --port 8799     # mở web UI
# Dán link video đối thủ vào ô "Lấy bài" → hệ thống tự detect → vào timeline
```
