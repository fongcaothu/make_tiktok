# make_tiktok — dựng video tin tức dọc 1080×1920

Công cụ tự dựng video TikTok từ một folder nguồn: ảnh/video + giọng đọc + nhạc
nền + hai lớp phủ thương hiệu. Có web UI dạng bàn dựng với timeline nhiều layer
kiểu CapCut. Chạy hoàn toàn cục bộ — Python chuẩn + ffmpeg, không Flask, không npm.

**File này là MỤC LỤC.** Tài liệu chi tiết nằm trong `docs/`, chia theo đúng vai
trò của code. Đọc mục nào thì mở file đó, đừng nạp cả bộ.

> Trước 2026-09-03 toàn bộ tài liệu nằm gọn trong file này — **335 KB, 5.460
> dòng**, và nó được nạp vào context **mỗi phiên làm việc**. Tách ra là để mỗi
> phiên chỉ trả tiền cho phần thật sự cần đọc.

---

## Bốn vai trò — file nào là gì

| Thư mục | Vai trò | Được sửa? |
|---|---|---|
| `files/web/` | **Frontend + server web** — `webui.py`, `static/app.js`, `static/app.css` | có, đây là nơi làm UI |
| `files/engine/` | **Engine render — CỐ ĐỊNH** — `make_tiktok.py` và các bộ vẽ | rất hạn chế, xem cảnh báo dưới |
| `files/ingest/` | **Đọc nguồn ngoài** — bài báo, Facebook, hiểu video | có |
| `files/automation/` | **Skill / tự động hoá** — tìm source, planner, publisher | có, đây là chỗ mở rộng |

```
files/
  web/         webui.py · cloudflare_auth_proxy.py · static/{app.js,app.css}
  engine/      make_tiktok.py · tpl_render.py · text_render.py · make_bg.py
               remotion_bridge.py · vieneu_tts.py · cutout.swift · fx/
  ingest/      article.py · facebook_import.py · video_understand.py · media_match.py
  automation/  source_finder.py · source_find_worker.py · scene_sourcer.py
               video_planner.py · visual_planner.py · tiktok_publisher.py
               capcut_export.py · logo_check.py · logo_ocr.swift
  deploy/      plist mẫu của LaunchAgent
  tests/       toàn bộ test — chạy bằng `python3 <file>`, không cần mạng
bin/           make-tiktok-api — cầu nối CLI cho Hermes
remotion-v2/   engine Remotion (React), `npm install` một lần mỗi máy
templates/     bộ nhận diện: spec.json + font + ảnh nền
docs/          tài liệu, xem bảng dưới
```

**`files/engine/` là phần cố định.** Nó là chỗ mọi bài học ffmpeg đắt giá nằm
lại — đọc `docs/engine/pitfalls.md` **trước** khi sửa bất cứ dòng nào ở đó.
Đổi engine là đổi mọi bản render cũ.

---

## Tài liệu — file .md nào cho ai

| File | Nói về | Đọc khi |
|---|---|---|
| **`AGENTS.md`** | luật vận hành: cổng duyệt Telegram, quyền của Hermes, quy ước project | luôn — đây là luật, không phải mô tả |
| `docs/system/setup-structure.md` | cần gì để chạy, phụ thuộc, cách chạy | dựng máy mới, thiếu tính năng |
| `docs/system/testing.md` | cách đo, cách kiểm chứng một bản render | trước khi tin một kết quả |
| `docs/engine/pitfalls.md` | **những chỗ đã sai — đừng lặp lại** | trước khi sửa engine hoặc preview |
| `docs/engine/render-motion.md` | cảnh, chuyển động, tốc độ render | sửa `make_tiktok.py` |
| `docs/engine/voice.md` | VieNeu v3 Turbo, tiếng, ducking | sửa giọng đọc |
| `docs/engine/file-format.md` | quy ước tên file, `_plan.json` | sửa cách lưu/nạp project |
| `docs/webui/timeline.md` | bàn dựng, 8 layer, kho source, cắt/chọn/chép | sửa timeline |
| `docs/webui/inspector.md` | bảng Thuộc tính, căn lề, icon, ô màu | sửa panel phải |
| `docs/webui/preview-mobile.md` | khung xem thử, phóng to, bản điện thoại | sửa preview hoặc mobile |
| `docs/webui/overlays.md` | hook, nguồn, b-roll, thẻ chữ, preset | sửa lớp phủ |
| `docs/webui/remotion-transitions.md` | layer Remotion, thư viện chuyển cảnh | sửa hai layer đó |
| `docs/automation/pipeline.md` | pipeline dựng timeline theo lời đọc — **một bản cho cả ba đường**: bàn dựng, tự động, Telegram | sửa chế độ tự động hoặc Telegram |
| `docs/automation/ingest-article.md` | parser bài báo | sửa `ingest/article.py` |
| `docs/automation/ingest-facebook.md` | bậc thang hiểu bài Facebook | sửa `ingest/facebook_import.py` |
| `docs/automation/sources-editing.md` | tìm source, gợi ý biên tập, nhạc nền | sửa bộ tìm ảnh |
| `docs/automation/competitor-analysis.md` | **khuôn phân tích video đối thủ** — dùng cho mọi kênh | nghiên cứu một video để học |
| `.claude/skills/` · `.agents/skills/` | skill cho **hai agent khác nhau** (Claude Code / Hermes) | xem cảnh báo dưới |

**Hai thư mục skill KHÔNG phải bản sao của nhau**: `.claude/` cho Claude Code,
`.agents/` cho Hermes. Chúng đã từng trôi khỏi nhau (cùng tên file, nội dung
khác) — sửa một bên thì đối chiếu bên kia.

*(2026-09-03)* `.agents/skills/tu-dong-tao-video-tin/` là skill **duy nhất** của
Hermes telebot, và nó nằm trong repo chứ không ở `~/.hermes/skills/` nữa — xem
`AGENTS.md` mục 2.0 để biết cách nối (`hermes skills trust` + symlink).

*(2026-09-03)* `.agents/skills/tiktok-news-video/` đã bỏ, kèm bản `check_video.py`
của nó. Hermes giờ chỉ làm ba việc — nhận link, gọi pipeline, gửi video — và bị
cấm sửa code lẫn chạy QA (`AGENTS.md` mục 1 và 2.0), nên một skill hướng dẫn
dựng/gỡ lỗi/kiểm chứng không còn việc gì ở phía nó. Bản của Claude Code
(`.claude/skills/tiktok-news-video/`, có `scripts/check_video.py`) giữ nguyên:
đó là bộ đo dùng khi sửa engine.

---

## Chạy

```bash
python3 files/web/webui.py --port 8799
```

Mở `http://127.0.0.1:8799`. **Cổng 8765 đã bị app khác chiếm, đừng dùng lại.**

Dựng thẳng bằng CLI (web UI gọi đúng lệnh này):

```bash
python3 files/engine/make_tiktok.py "<folder>" --plan "<plan.json>" --out "<thư mục xuất>"
```

Cầu nối cho Hermes — chạy **chế độ tự động tạo video** (xem `AGENTS.md` mục 1):

```bash
bin/make-tiktok-api build-url "<URL báo / Facebook / TikTok / YouTube>"
```

Tham số dòng lệnh đầy đủ: `docs/system/setup-structure.md`.

---

## Kiểm chứng

```bash
for t in files/tests/test_*.py; do python3 "$t"; done
python3 .claude/skills/tiktok-news-video/scripts/check_video.py "<file.mp4>"
```

Test chạy **không cần mạng, không cần khoá API, không đụng project của người
dùng**. `files/tests/test_layout.py` giữ chính bố cục thư mục và mọi đường dẫn
tài nguyên — thêm/di chuyển file thì sửa nó trước.

**Đừng test trên folder thật của người dùng**: mọi thao tác trên bàn dựng đều
ghi đè `_plan.json`, nên chỉ thêm một thẻ chữ để thử cũng đã sửa dự án của họ.

---

## Bốn luật không được phá

Chi tiết và số đo nằm trong `docs/`, nhưng bốn điều này đúng ở mọi chỗ:

1. **Không trộn hình và tiếng trong một `-filter_complex`.** ffmpeg lập lịch hai
   nhánh độc lập rồi dồn mẫu — đo được lệch tới 6,9 dB. Trộn tiếng ra WAV
   trước, rồi mới ghép hình. (`docs/engine/pitfalls.md`)

2. **Khung xem thử phải khớp bản render.** Mọi công thức vị trí / opacity /
   chuyển động viết ở hai nơi (engine + `app.js`) thì phải kiểm chéo bằng số.
   "Xem thử một đằng render một nẻo" không bao giờ tự phát ra lỗi.

3. **Output phải có `_tiktok` trong tên.** `collect()` phân loại nguồn theo tiền
   tố tên file; thiếu quy ước này là bản render bị nhặt lại làm cảnh.

4. **Thiếu source thì đánh dấu ô đỏ (`need: true`), không xoá timeline.** Đã có
   một lần `PLAN = []` rồi `throw` — kết quả là mất sạch bố cục theo lời đọc chứ
   không phải "để trống như dự định".

   *(từ 2026-09-03)* Bước **lấp** ô đỏ bằng ảnh sẵn có (`automation_fill_scenes()`)
   giờ chạy trên **cả** bàn dựng lẫn chế độ tự động — nhưng nó nằm **sau** bộ
   ghép, không thay nó: bộ ghép vẫn phải đánh dấu ô đỏ, và số ô được lấp tạm
   phải báo ra (`filled`), không được lấp im lặng. Xem
   `docs/automation/pipeline.md`.
