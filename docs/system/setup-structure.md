# Cài đặt, phụ thuộc và cấu trúc thư mục

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

## Chạy

```bash
python3 files/web/webui.py --port 8799
```

Mở `http://127.0.0.1:8799`. Cổng 8765 đã bị app khác của người dùng chiếm, đừng
dùng lại.

Tuỳ chọn dòng lệnh:

| cờ | mặc định | ý nghĩa |
|---|---|---|
| `--port` | 8799 | cổng web |
| `--start` | thư mục hiện tại | thư mục mở đầu trong trình duyệt file |
| `--outdir` | *(trống)* | thư mục xuất chung; để trống thì lưu ngay trong folder nguồn |
| `--musicdir` | `./Nhacnen` | kho nhạc nền dùng chung |
| `--rewrite-provider` | `hermes` | provider viết lại: Hermes dùng OpenAI subscription OAuth; `gemini` là lựa chọn tương thích |
| `--hermes-bin` | `~/.hermes/hermes-agent/venv/bin/hermes` | Hermes CLI dùng cho rewrite |
| `--hermes-model` | *(theo cấu hình Hermes)* | model dùng với provider `openai-codex` |
| `--gemini-key` | *(trống)* | khoá Gemini khi chọn `--rewrite-provider gemini` |
| `--gemini-model` | `gemini-3.6-flash` | model Gemini khi chọn provider Gemini |
| `--api-key` | *(trống)* | khoá OpenAI API cho transcription/vision video Facebook; trống thì đọc `OPENAI_API_KEY` rồi `~/.openai_key` |
| `--ai-model` | `gpt-5.5` | model OpenAI cho transcription/vision Facebook |
| `--google-key` | *(trống)* | khoá Google Custom Search cho nút **Tìm thêm source**; trống thì đọc `GOOGLE_API_KEY` rồi `~/.google_cse` |
| `--google-cx` | *(trống)* | Search engine ID đi kèm `--google-key` |
| `--transcribe-model` | `gpt-4o-transcribe` | model nghe lời nói trong video Facebook |
| `--vision-model` | *(theo `--ai-model`)* | model đọc keyframe; phải nhận image input |
| `--facebook-cookies` | *(trống)* | `cookies.txt` cho bài Facebook cần đăng nhập |

Dựng thẳng bằng CLI (web UI gọi lại đúng lệnh này):

```bash
python3 files/engine/make_tiktok.py "<folder>" --plan "<plan.json>" --out "<thư mục xuất>"
```

---

## Cần gì để chạy

### Bắt buộc

| thứ | phiên bản đang dùng | dùng để làm gì | kiểm |
|---|---|---|---|
| **Python 3** | 3.14.6 | chạy server + engine | `python3 -V` |
| **ffmpeg** | 8.1.2 | dựng video, trộn tiếng | `ffmpeg -version` |
| **ffprobe** | kèm ffmpeg | đọc độ dài, kích thước | `ffprobe -version` |
| **VieNeu-TTS v3 Turbo** | ONNX int8 | giọng đọc — xem mục riêng | `/api/init` → `tts.ready` |
| **Pillow** | 11.3.0 | vẽ ảnh hook, ảnh nguồn, thẻ chữ | xem mục dưới |

Không cần cài gói Python nào ngoài chuẩn — server dùng `http.server`, không
dùng Flask.

**Pillow nằm ở interpreter khác.** Python chạy server (3.14) *không* có Pillow.
Mọi việc vẽ ảnh gọi sang một Python khác qua `subprocess`.
`find_pillow_python()` dò theo thứ tự:

```
.vieneu-v3-turbo/src/.venv/bin/python   ← đang dùng cái này (Pillow 11.3.0)
sys.executable                          ← chốt chặn cuối
```

Venv của VieNeu nằm **ngay trong dự án** và sẵn có Pillow, nên ứng viên đầu
tiên cũng là ứng viên duy nhất cần tới. Không cái nào có Pillow thì `/api/init`
trả `hook.ready = false` và không tạo được ảnh hook/nguồn/thẻ chữ — phần còn
lại vẫn chạy.

### Tuỳ chọn — thiếu thì mất tính năng tương ứng

| thứ | thiếu thì mất gì | kiểm |
|---|---|---|
| **yt-dlp** (2026.07.04) | không tách được MP3 từ link YouTube/TikTok | `yt-dlp --version` |
| **swiftc** (Xcode CLT) | nút **Tách nền** của b-roll bị khoá | `/api/init` → `cutout.ready` |
| **khoá OpenAI API** | nút **AI viết lại** bị khoá, phải tự sửa lời đọc | `/api/init` → `ai.ready` |
| **khoá Google Custom Search** | popup "Tìm thêm source" chỉ ra link bài, không ra ảnh | `/api/init` → `search.engine` |
| **font** trong `templates/<bộ>/fonts/` | chữ rơi về Arial, sai nhận diện | xem `/api/init` → `nguon.missing` |
| **file nền** `hook-bg.png`, `nguon-bg.png` | chữ vẽ trên nền trong suốt | như trên |

UI tự khoá nút và ghi rõ lý do khi thiếu, không văng lỗi.

### Kết nối ra ngoài dự án

Từ **2026-08-14** dự án **tự chứa**, trừ mạng. Không còn móc nối nào tới
`~/Tiktok-news/` — engine giọng đọc, model, và cả Python có Pillow đều nằm
trong `.vieneu-v3-turbo/`.

**Mạng** chỉ cần khi tách nhạc/video từ link, nhập bài báo, và AI viết lại.
**Đọc giọng thì hoàn toàn offline.**

Bộ template cũng đã clone hẳn vào dự án (`templates/dieucay/`).

### Kiểm nhanh toàn bộ

```bash
curl -s http://127.0.0.1:8799/api/init | python3 -m json.tool | head -40
```

Đọc `tts.ready`, `tts.vieneu.ready`, `hook.ready`, `nguon.missing`, `ytdlp`,
`ai.ready`.

---


## CSS và JS nằm ở `files/web/static/`, không nhúng trong `webui.py` nữa

Từ **2026-08-21**, `PAGE` chỉ còn khung HTML (~18 KB) cộng hai dòng khai
`app.css` và `app.js`; hai file đó nằm ở `files/web/static/`. `webui.py` từ
**18.996 dòng xuống 6.727**, trang HTML từ **612 KB xuống 17,9 KB**.

Việc tách là **chép nguyên văn**, không sửa một dòng CSS/JS nào: bytes trình
duyệt nhận được sau khi tách dựng lại đúng **từng byte** bản cũ (đo bằng cách
ghép ngược ba file rồi so với bản `curl` trước đó). JS vẫn là **một thẻ
`<script>` cổ điển ở cuối `<body>`** — không phải `type="module"` — nên mọi
`function`/`const` top-level vẫn nằm ở phạm vi toàn cục dùng chung, đúng như
lúc còn nhúng.

| | Cache-Control | vì sao |
|---|---|---|
| trang HTML | `no-store` như cũ | nó là chỗ khai URL của hai file kia |
| `/static/*` | `public, max-age=31536000, immutable` | URL đã mang vân tay nội dung |

**Vân tay (`?v=<8 ký tự sha1>`) là thứ thay cho `no-store` của CSS/JS.** Nỗi lo
cũ ghi ở `send_html()` — trình duyệt giữ bản cũ rồi chạy code selection cũ
trong khi file trên đĩa đã đổi — không còn đường xảy ra: file đổi thì trang
HTML (vốn `no-store`) trỏ sang một URL khác hẳn.

Ba chỗ phải để ý:

- **Vân tay tính theo `(mtime_ns, cỡ file)` rồi mới hash**, nhớ ở `ASSET_SIG`.
  Nhờ vậy sửa `static/app.js` xong **chỉ cần F5, không phải nạp lại server** —
  khác hẳn code Python, vẫn phải `launchctl kickstart`.
- **`send_asset()` chỉ nhận tên trần nằm ngay trong `static/`** và chỉ đuôi
  `.css`/`.js`. Thiếu chốt đó thì `/static/%2e%2e%2fwebui.py` đọc được mã
  nguồn — đã thử cả hai kiểu `..`, đều trả 404.
- **Route `/static/` phải đứng trước cửa bắt-tất-cả của public** trong
  `do_GET`. Cửa đó biến mọi path một đoạn không có dấu chấm thành trang chủ;
  `/static/app.js` có dấu `/` nên hôm nay chưa lọt, nhưng đừng dựa vào đó.

Việc **tách tiếp JS thành nhiều module** (navigation, audio, drag/drop,
inspector) thì chưa làm, và nó là loại việc khác hẳn: 9.901 dòng kia có
**248 hàm top-level, 208 biến top-level** cùng một mớ lệnh nối dây rải rác,
mà dự án lại không có test tự động. Muốn làm thì cắt thành **nhiều thẻ
`<script>` cổ điển giữ nguyên thứ tự** (đừng đổi sang ES module — `const` và
`function` top-level tụt vào phạm vi module là hàng trăm chỗ gọi chéo chết
ngay), cắt từng nhóm một, mỗi nhóm mở lại bàn dựng kiểm một lượt.


## Cấu trúc

| đường dẫn | vai trò |
|---|---|
| `files/web/webui.py` | server + API + khung HTML của web UI — xem mục dưới |
| `files/web/static/app.css` · `app.js` | toàn bộ CSS và JS của bàn dựng |
| `files/engine/make_tiktok.py` | engine dựng video, chạy được độc lập |
| `files/engine/vieneu_tts.py` | runner giọng đọc — chạy bằng interpreter của venv VieNeu, không phải Python của server |
| `files/engine/tpl_render.py` | vẽ ảnh hook và ảnh nguồn bằng Pillow |
| `files/engine/text_render.py` | vẽ thẻ chữ của layer Chữ bằng Pillow |
| `files/engine/remotion_bridge.py` | cầu nối sang engine Remotion — chỉ được import khi project khởi tạo layer |
| `remotion-v2/` | engine Remotion (React 19 + bộ thư viện animation), `npm install` một lần cho mỗi máy |
| `files/engine/cutout.swift` | tách nền ảnh b-roll bằng Vision của macOS — tự biên dịch vào cache lần đầu dùng |
| `files/engine/make_bg.py` | dựng file nền template (chỉ chạy tay khi cần) |
| `files/ingest/article.py` | đọc bài báo từ link: chữ + ảnh, chạy độc lập được |
| `files/ingest/facebook_import.py` | đọc bài đăng Facebook (caption, media, ngày, fanpage) — chạy độc lập được |
| `files/ingest/video_understand.py` | bậc thang hiểu video: tách tiếng → transcript → keyframe → vision |
| `files/tests/` | test chạy bằng `python3 <file>`, không cần mạng lẫn khoá API |
| `google-source-ext/` | extension Chrome cho nút **Google** ở popup Tìm source — xem chương riêng |
| `.vieneu-v3-turbo/` | VieNeu-TTS v3 Turbo: venv riêng, model, bộ giọng — **và Python có Pillow** |
| `templates/<bộ>/spec.json` | toạ độ, font, màu cho từng bộ nhận diện |
| `Nhacnen/` | kho nhạc nền dùng chung — mọi bài tách từ link đều lưu vào đây |
| `.claude/skills/tiktok-news-video/` | skill: quy trình + script kiểm video |

---
