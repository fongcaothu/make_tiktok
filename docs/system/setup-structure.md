# Cài đặt, phụ thuộc, tham số CLI

## Chạy

Máy mới (Linux, WSL2, macOS): `./setup.sh` cài uv, Python 3.14, yt-dlp, VieNeu
+ model; `./run.sh` chạy server ở 8799. Hướng dẫn cho người dùng: `README.md`.

```bash
python3 files/web/webui.py --port 8799        # cổng 8765 đã bị app khác chiếm
python3 files/engine/make_tiktok.py "<folder>" --plan "<plan.json>" --out "<thư mục xuất>"
```

| cờ | mặc định | ý nghĩa |
|---|---|---|
| `--port` | 8799 | cổng web |
| `--start` | thư mục hiện tại | thư mục mở đầu trong trình duyệt file |
| `--outdir` | *(trống)* | thư mục xuất chung; trống thì lưu trong folder nguồn |
| `--musicdir` | `./Nhacnen` | kho nhạc nền dùng chung |
| `--rewrite-provider` | `hermes` | provider viết lại (`hermes` = OpenAI subscription OAuth; `gemini` tương thích) |
| `--hermes-bin` | `~/.hermes/hermes-agent/venv/bin/hermes` | Hermes CLI cho rewrite |
| `--hermes-model` | *(theo Hermes)* | model với provider `openai-codex` |
| `--gemini-key` / `--gemini-model` | *(trống)* / `gemini-3.6-flash` | khi chọn provider Gemini |
| `--api-key` | *(trống)* | khoá OpenAI cho transcription/vision; trống thì `OPENAI_API_KEY` → `~/.openai_key` |
| `--ai-model` | `gpt-5.5` | model OpenAI viết/xem |
| `--google-key` / `--google-cx` | *(trống)* | Google Custom Search; trống thì `GOOGLE_API_KEY` → `~/.google_cse` |
| `--transcribe-model` | `gpt-4o-transcribe` | nghe lời nói trong video |
| `--vision-model` | *(theo `--ai-model`)* | đọc keyframe, phải nhận ảnh |
| `--facebook-cookies` | *(trống)* | `cookies.txt` cho bài Facebook cần đăng nhập |

## Phụ thuộc

Bắt buộc: **Python 3.14** (server dùng `int.bit_count`, Python 3.9 hệ thống vỡ),
**ffmpeg/ffprobe**, **VieNeu-TTS v3 Turbo** (`.vieneu-v3-turbo/`, xem
[`../engine/voice.md`](../engine/voice.md)), **Pillow**. Ngoài ra chỉ thư viện
chuẩn — `http.server`, không Flask.

**Pillow nằm ở interpreter khác.** Python của server không có Pillow; mọi việc
vẽ ảnh gọi qua `subprocess`. `find_pillow_python()` dò
`.vieneu-v3-turbo/src/.venv/bin/python` rồi `sys.executable`. Không có thì
`/api/init` trả `hook.ready = false`, phần còn lại vẫn chạy.

Tuỳ chọn — thiếu thì UI khoá nút kèm lý do, không văng lỗi:

| thứ | thiếu thì mất | kiểm |
|---|---|---|
| yt-dlp | tách nhạc/video từ link, Facebook | `/api/init` → `ytdlp` |
| swiftc (Xcode CLT) | nút **Tách nền** b-roll | `cutout.ready` |
| khoá AI | **AI viết lại** | `ai.ready` |
| Google Custom Search | popup tìm source chỉ ra link bài | `search.engine` |
| font / `hook-bg.png` / `nguon-bg.png` trong `templates/<bộ>/` | sai nhận diện | `nguon.missing` |

Trên Linux/WSL: cache ở `$XDG_CACHE_HOME/make_tiktok` (macOS
`~/Library/Caches/make_tiktok`, hàm `cache_root()`); font dự phòng
`fallback_font()` thử Arial macOS → DejaVu/Liberation → Arial Windows →
Montserrat của dự án. Tách nền, OCR logo (Swift/Vision) và CapCut chỉ có trên Mac.

Dự án tự chứa trừ mạng; mạng chỉ cần khi tải từ link, nhập bài, AI. Đọc giọng
hoàn toàn offline.

```bash
curl -s http://127.0.0.1:8799/api/init | python3 -m json.tool | head -40
```

## CSS/JS ở `files/web/static/`

`PAGE` trong `webui.py` chỉ là khung HTML + hai dòng khai `app.css`/`app.js`.

- JS là **một thẻ `<script>` cổ điển cuối `<body>`**, không `type="module"` —
  mọi `function`/`const` top-level dùng chung phạm vi toàn cục. Muốn tách nhiều
  file thì nhiều thẻ `<script>` cổ điển giữ thứ tự, **đừng** đổi sang ES module.
- Trang HTML `no-store`; `/static/*` cache `immutable`, URL mang vân tay
  `?v=<sha1 8 ký tự>` tính từ `(mtime_ns, cỡ)` nhớ ở `ASSET_SIG`. Sửa
  `app.js`/`app.css` chỉ cần F5; sửa Python phải `launchctl kickstart`.
- `send_asset()` chỉ nhận tên trần trong `static/`, đuôi `.css`/`.js` (chặn
  `..`). Route `/static/` đứng **trước** cửa bắt-tất-cả của public trong `do_GET`.

## Những thư mục ngoài `files/`

| đường dẫn | vai trò |
|---|---|
| `google-source-ext/` | extension Chrome cho nút **Google** ở popup Tìm source |
| `.vieneu-v3-turbo/` | VieNeu: venv riêng, model, giọng — và Python có Pillow |
| `templates/<bộ>/spec.json` | toạ độ, font, màu của bộ nhận diện |
| `Nhacnen/` | kho nhạc nền dùng chung |
| `.claude/skills/tiktok-news-video/` | skill + `scripts/check_video.py` |
