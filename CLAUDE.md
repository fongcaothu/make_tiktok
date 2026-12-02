# make_tiktok — dựng video tin tức dọc 1080×1920

Dựng video TikTok từ một folder nguồn: ảnh/video + giọng đọc + nhạc nền + lớp
phủ thương hiệu. Có web UI dạng bàn dựng, timeline nhiều layer kiểu CapCut.
Chạy cục bộ — Python chuẩn + ffmpeg, không Flask, không npm.

**File này là MỤC LỤC.** Chi tiết nằm trong `docs/`; cần mục nào mở file đó.
Luật vận hành (Hermes, Telegram, quyền sửa code) ở **`AGENTS.md`** — đó là luật,
đọc mỗi phiên.

---

## Bốn vai trò

| Thư mục | Vai trò | Được sửa? |
|---|---|---|
| `files/web/` | server + frontend: `webui.py`, `static/app.js`, `static/app.css` | có — nơi làm UI |
| `files/engine/` | engine render — **CỐ ĐỊNH** | rất hạn chế, đọc `docs/engine/pitfalls.md` trước |
| `files/ingest/` | đọc nguồn ngoài: bài báo, Facebook, hiểu video | có |
| `files/automation/` | tìm source, planner, publisher, CapCut | có — chỗ mở rộng |

```
files/
  web/         webui.py · voice_tone.py · cloudflare_auth_proxy.py · static/{app.js,app.css}
  engine/      make_tiktok.py · tpl_render.py · text_render.py · make_bg.py
               vieneu_tts.py · cutout.swift · fx/
  ingest/      article.py · facebook_import.py · video_understand.py · media_match.py
  automation/  source_finder.py · source_find_worker.py · scene_sourcer.py
               image_relevance.py · video_planner.py · visual_planner.py
               tiktok_publisher.py · capcut_export.py · logo_check.py · logo_ocr.swift
  deploy/      plist mẫu của LaunchAgent
  tests/       test chạy bằng `python3 <file>`, không cần mạng
bin/           make-tiktok-api (cầu nối cho Hermes) · vieneu-say (đọc ra WAV)
templates/     bộ nhận diện: spec.json + font + ảnh nền
docs/          tài liệu, xem bảng dưới
```

Đổi engine là đổi mọi bản render cũ.

---

## Tài liệu

| File | Đọc khi |
|---|---|
| `docs/system/setup-structure.md` | dựng máy mới, thiếu phụ thuộc, tham số CLI |
| `docs/system/testing.md` | trước khi tin một kết quả render |
| `docs/engine/pitfalls.md` | **trước khi sửa engine hoặc preview** |
| `docs/engine/render-motion.md` | sửa cảnh, chuyển động, tốc độ render |
| `docs/engine/voice.md` | sửa giọng đọc VieNeu, ducking |
| `docs/engine/file-format.md` | sửa cách lưu/nạp project, `_plan.json` |
| `docs/webui/timeline.md` | sửa bàn dựng, 7 layer, kho source |
| `docs/webui/inspector.md` | sửa bảng Thuộc tính |
| `docs/webui/preview-mobile.md` | sửa khung xem thử, bản điện thoại |
| `docs/webui/overlays.md` | sửa hook, nguồn, b-roll, thẻ chữ |
| `docs/webui/transitions.md` | sửa chuyển cảnh |
| `docs/automation/pipeline.md` | sửa pipeline tự động — một bản cho bàn dựng, tự động, Telegram |
| `docs/automation/timeline-presentation.md` | sửa timeline tự động, `_automation_timeline.json` |
| `docs/automation/ingest-article.md` | sửa `ingest/article.py` |
| `docs/automation/ingest-facebook.md` | sửa `ingest/facebook_import.py` |
| `docs/automation/sources-editing.md` | sửa bộ tìm ảnh, gợi ý biên tập, nhạc nền |
| `docs/automation/competitor-analysis.md` | phân tích video đối thủ |

**Skill — hai agent khác nhau, không phải bản sao:**
`.claude/skills/tiktok-news-video/` cho Claude Code (kèm `scripts/check_video.py`);
`.agents/skills/` cho Hermes (`tu-dong-tao-video-tin`, `competitor-video`).
Sửa một bên thì đối chiếu bên kia.

---

## Chạy

```bash
python3 files/web/webui.py --port 8799          # http://127.0.0.1:8799 — KHÔNG dùng cổng 8765
python3 files/engine/make_tiktok.py "<folder>" --plan "<plan.json>" --out "<thư mục xuất>"
bin/make-tiktok-api build-url "<URL báo / Facebook / TikTok / YouTube>"
bin/vieneu-say --text "<nội dung>" --out voice.wav
```

Server chạy thường trực qua LaunchAgent `com.tiktok.webui`; khung HTML nằm trong
`webui.py` nên sửa server/UI xong phải
`launchctl kickstart -k gui/$(id -u)/com.tiktok.webui`.

## Kiểm chứng

```bash
for t in files/tests/test_*.py; do python3 "$t"; done
node files/tests/test_timeline_frontend.cjs
python3 .claude/skills/tiktok-news-video/scripts/check_video.py "<file.mp4>"
```

`test_layout.py` giữ bố cục thư mục — thêm/di chuyển file thì sửa nó trước.
**Đừng test trên folder thật của người dùng**: mọi thao tác trên bàn dựng đều
ghi đè `_plan.json`.

---

## Năm luật không được phá

1. **Không trộn hình và tiếng trong một `-filter_complex`** — đo được lệch tới
   6,9 dB. Trộn tiếng ra WAV trước, rồi mới ghép hình.
2. **Khung xem thử phải khớp bản render.** Công thức vị trí / opacity / chuyển
   động viết ở cả engine lẫn `app.js` thì phải kiểm chéo bằng số.
3. **Output phải có `_tiktok` trong tên** — không thì `collect()` nhặt lại bản
   render làm cảnh.
4. **Thiếu source thì đánh dấu ô đỏ (`need: true`), không xoá timeline.** Ô lấp
   tạm phải báo ra (`filled`, `visual_quality: NEEDS_REVIEW`), không lấp im lặng.
5. **Nguồn NGOÀI phải được NHÌN, không chỉ đọc tên.** Ảnh tìm trên mạng và clip
   tải về đi qua `image_relevance.py` (vision model); với clip thì gác **đoạn
   được cắt ra dùng**. Media của chính bài (`_from_article.json`) không bị chấm.
   Cổng này cộng thêm: gọi không được thì báo `vision: "off"` và chạy như cũ —
   không nhận bừa trong im lặng, không để timeline rỗng.
