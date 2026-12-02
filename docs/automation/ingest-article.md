# Nhập bài báo — `files/ingest/article.py`

Một link cho ra bốn thứ:

| lấy được | đổ vào |
|---|---|
| ảnh và video trong bài | cảnh mới cuối track Cảnh chính |
| tiêu đề | chữ ảnh hook (`applyHook`) |
| tên báo | vạch `Theo: …` (`applyNguon`, ghi `nguon.png`) |
| thân bài | `[VOICE_CONTENT]` của `content_data.txt` |

`article.py` **chỉ dùng thư viện chuẩn** (`urllib` + `html.parser`) — không bs4,
không Pillow — để chạy được bằng interpreter của `webui.py`.

```bash
python3 files/ingest/article.py "<link>"                  # in ra màn hình
python3 files/ingest/article.py "<link>" --json
python3 files/ingest/article.py "<link>" --out "<folder>" [--videos]
```

## Tạo project từ Home / thanh nav

- **+ Tạo project**: folder rỗng ngoài `~/Desktop` (không có thì `--start`), tên
  `tin-<MMDD-HHMM>`. Ô link: tên từ tiêu đề (`ART.slugify`); trùng thêm `-1`,
  `-2`.
- **Đọc bài trước, tạo folder sau.** Folder chỉ ra đời khi bấm Áp dụng, do chính
  job tạo (`/api/article-import` nhận `{project: <tên>}` → `new_project()`, cờ
  `made`). Đóng popup hay Huỷ không để folder rác.
- Folder đang mở đã có bài mà dán link mới → hỏi: đè lên hay tạo project mới.
- Popup từ ô nav bỏ qua bước đọc (`openArticle(pre)`).

### Xoá project ở Home

Nút 🗑 → `/api/project-delete` → `trash_dir()` chuyển cả folder vào `~/.Trash`.

- Không `rmtree` (trừ máy không có `~/.Trash`).
- Nút xoá nằm ngoài `.homecard` (button lồng button bị tách) — lớp bọc
  `.homeitem`.
- Chỉ folder con trực tiếp của Desktop có mã project hợp lệ (chặn `../..`).
- Public route → 403.

### Huỷ job — `don_job()`

| folder | huỷ / lỗi |
|---|---|
| do job tạo (`made`) | `rmtree` cả folder |
| có sẵn | chỉ xoá file job vừa tải (`job["saved"]`) |

- Tải từng ảnh/video một (`download_images(start=…)`) để Huỷ dừng ngay và số
  thứ tự liên tục. Huỷ chỉ ăn giữa hai file.
- Kiểm `cancel` lần nữa **trước** khi ghi `content_data.txt`.
- Huỷ lúc đọc giọng ném `RuntimeError` chứ không `Cancelled` → `fail()` hỏi
  `job["cancel"]` trước.
- `grab_video(on_proc=…)` đẩy ffmpeg vào `job["proc"]` để `/api/cancel` giết được.

## Hai bước, không gộp

`POST /api/article-fetch` (đồng bộ ~2–3s) → popup: tiêu đề, nguồn, lưới ảnh có
tích, hàng "Video trong bài", ô lời đọc. `POST /api/article-import` mới tải
(job). Bộ lọc nào cũng sót ảnh tin liên quan; bỏ tích nhanh hơn xoá file.

## Chuyển động của cảnh nhập từ bài

`artMotions(from)` đặt **giá trị ban đầu**:

| cảnh | chuyển động |
|---|---|
| cảnh mở đầu (bàn dựng trắng) | random `pan_lr` / `pan_rl` |
| các cảnh sau | random trừ `still`, `pan_lr`, `pan_rl` |
| cảnh video | `still` |

- Lọc qua `MENUS[src]` vì chất lượng; `MENUS` phải được nạp lại **trước**
  (`loadPlan()` / `appendSrc()` gán lại), không thì mọi cảnh rơi về `still`.
- Nối thêm thì `from = PLAN.length - names.length`, không viết đè cảnh cũ.
- **Luật này không được đặt vào `redraw()`.** Đã cắn ba lần: ép lia ngang,
  rồi kẹp vào `MENUS`. `fixMotions()` trong `redraw()` chỉ kiểm `motion` là khoá
  engine biết, cho mọi cảnh. Chọn kiểu mang `⚠` (ngoài `MENUS`) thì `toast()`
  báo kém nét nhưng vẫn chạy đúng kiểu.

## Tìm thân bài

- `Grab` giữ stack tự tha thứ (thẻ đóng lùi về thẻ mở trùng tên gần nhất).
- `pick_body()` cộng ký tự cho từng tổ tiên, lấy tổ tiên **sâu nhất** còn ≥85%
  điểm cao nhất. Lọc caption ngay trong bước này.
- `ld+json` `articleBody` thắng nếu dài hơn 1,2 lần.
- `SKIP_TAGS` đếm bằng **stack**; gặp `<body>` thì `_unwind(0)` (báo thiếu
  `</head>`). `form` không nằm trong `SKIP_TAGS` (ASP.NET bọc cả body).
  `RAW_TAGS` đếm bằng biến.

### `JUNK` khớp chuỗi con

- `NEG_RE` xoá cụm phủ định (`no-`, `not-`, `khong-`) trước khi so;
  `<html>`/`<body>` không bao giờ là rác.
- Không có `header` trần (Tiền Phong để sapo trong `article__header`); dùng
  `site-header`/`page-header`/`main-header`/`top-header`/`masthead`. Giữ
  `footer`, `nav`.
- Bộ lọc quét sạch thì buông từng bước (bỏ lọc class, vẫn giữ caption + teaser
  + embedded).
- Đường **ảnh** chỉ soi `junky()` trên đoạn đường **trong `root`**
  (`path[path.index(root):]`) — `sidebar-1` của VnExpress nằm trên root.
- `<source srcset>` và `<img>` cùng tấm: `push()` gặp URL trùng thì điền nốt
  `alt` trống.

### `strip_junk()` — theo từng dòng

Chạy cho cả thân bài lẫn `ld+json`:

| bắt | ghi chú |
|---|---|
| `DROP_LINE` | ô tin liên quan, lời mời đăng ký — vứt cả dòng (có báo nhét giữa bài) |
| `HASH_LINE` | dòng chỉ hashtag |
| `DATE_LINE` | vứt **trước** khi gọt dấu toà soạn |
| `STAMP` | `(Chinhphu.vn) -`, `TPO -`… chỉ ở đoạn đầu, chỉ tên miền có chấm hoặc mã đã biết |
| `URL_RE` | dòng ≤ `URL_LINE_MAX` (160) có URL thì vứt, dài thì chỉ xoá URL |
| `BYLINE` | chữ ký cuối bài, đòi mọi chữ viết hoa |

`CUT_FROM` cắt tới cuối bài — chỉ chứa chuỗi chắc chắn nằm cuối (24h để cảnh
báo adblock ở đầu). Boilerplate cuối bài phải liệt kê tay ở đây; `TAIL_JUNK`
lo dòng ngắn cuối.

### Sapo nằm ngoài root

`sapo_blocks()` nhặt lại: ngoài `root`, thẻ chứa giữ ≤ 2 đoạn, đoạn ≤
`SAPO_MAX` (600).

### Các bẫy khác

- Ảnh lazy-load: `pick_img_src()` dò `data-src` / `data-original` / `srcset`,
  đọc cả `<picture><source>`.
- Một ảnh nhiều cỡ crop: `img_key()` cắt đoạn cỡ CDN (`CDN_SIZE`); tên file
  ngắn thì so cả đường dẫn.
- Tin liên quan: `teaser()` (khối nằm gọn trong `<a>` trỏ đi nơi khác) và tỉ lệ
  chữ trong link ≥ `LINK_RATIO` (0,9) — bắt cả thế `<h3><a>`.
- Bài nhúng: `embedded()` chỉ khi lớp trong giữ < `EMBED_RATIO` (0,2) chữ lớp
  ngoài (24h bọc thân bài trong hai `<article>`).
- Tên file qua `safe_src_stem()` (slug có thể bắt đầu bằng `nguon-`).
- Tải trang: trang JS đặt cookie (`laodong.vn`) — giải nén gzip **trước** khi
  tìm `document.cookie=`, đặt cookie rồi xin lại; 403/429 thử lại bằng
  `UA_FALLBACK`.

## Video trong bài

`resolve_video()`: URL `.mp4`/`.m3u8` tải thẳng → trang embed (`<iframe>`) thì
moi link media trong HTML (yt-dlp không nhận embed VietNamNet) → không ra thì bỏ,
ghi log. Ưu tiên mp4; HLS ghép bằng ffmpeg `-c copy`.

- `_vid()` **không** kiểm `_skip` (iframe nằm trong `SKIP_TAGS`).
- `<source>` trong `<video>` nhận ra bằng `_invideo()`, không bằng `type`.
- `IFRAME_JUNK` bắt buộc (GTM, quảng cáo, Facebook).
- Chỉ iframe trong `root`.

## Lọc chú thích ảnh — `caption_block()`

1. Cấu trúc: `CAP_TAGS` (`figure`/`figcaption`).
2. Class/id: `CAP_CLASS` (credit để ngoài figcaption).
3. Hình dạng chữ: `CAP_HEAD`/`CAP_TAIL`, chỉ đoạn ≤ `CAP_MAX` (350).

Lọc sạch ra rỗng thì trả bản chưa lọc. `ld+json` lọc lại bằng tầng 3.

Sửa bộ lọc thì kiểm trên ~3 bài mỗi báo, soi đoạn đầu và cuối, **diff từng
đoạn** trước/sau — tổng ký tự không đủ.

## Lọc ảnh

- `IMG_JUNK_RE` có nhóm quảng cáo (`banner`, `quang-cao`, `/ads/`, `promo`,
  `sponsor`).
- `avatar` chỉ chặn khi là đoạn đường dẫn `/avatar/` (nhiều báo đặt tên ảnh
  chính `avatar<giờ>.jpg`).
- `img_size()` đọc header PNG/JPEG/WebP/GIF và hộp `ispe` của AVIF bằng tay
  (không Pillow). `IMG_MIN_PX` = 400 cả hai chiều.
- **AVIF**: `to_jpeg()` đổi ngay lúc tải, qua file tạm (demuxer `mov` cần seek).
  `.avif` không có trong `IMG_EXT` vì `-loop 1` chỉ chạy với image2.
- **GIF động**: `from_gif()` — nhiều khung ra `.mp4`, một khung ra `.jpg`;
  `scale=trunc(iw/2)*2:trunc(ih/2)*2`. `GIF_MIN_PX` = 240 đo ở chiều lớn.
  `.gif` không thêm vào `IMG_EXT` (cùng bẫy `-loop`).
- `full_size()` thử bản gốc trước: Drupal `/styles/…/public/`, baotintuc
  `ha_w/470/https@@$$…`, `?width=&height=`, Tuổi Trẻ `/zoom/1200_630/`. Giữ
  tham số truy vấn khác.

## Tên báo

`BRAND` tra theo tên miền của **URL sau redirect** và thắng `og:site_name`
(nhiều báo khai sai). Không có trong bảng mới rơi về meta, rồi tên miền.

## Linh tinh

- Bài ảnh / mục lục báo in / infographic ra ít chữ là đúng.
- Xem trước ảnh qua `GET /api/article-img?u=…&ref=…` (gửi `Referer` của bài);
  ảnh không tải nổi thì ô bị khoá (`.bad`).
- `write_content_data()` merge từng khoá, chép bản cũ sang `_article_backup/`.
- Nội dung là của báo gốc — popup có cảnh báo; AI viết lại là bước bắt buộc
  trước khi đọc.

## AI viết lại

### Tự động sau "Lấy bài"

`doRewrite()` viết lại **tiêu đề hook** và **lời đọc** song song
(`Promise.allSettled`) rồi đè vào form — ở bước Lấy bài để người dùng còn đọc
và sửa. `rewriteScript()` lúc Áp dụng cố ý để trống.

- Một bên hỏng thì vẫn dùng bên kia; dòng trạng thái nói rõ.
- Đứt kết nối (`Failed to fetch`) thử lại **một** lần; lỗi API thì không.
- `AIPREV` giữ nguyên văn; **↩ bản gốc** trả cả hai ô, rồi hiện nút
  **✨ AI viết lại** (`#airw`). Nút cũng hiện khi cả hai lượt hỏng.
- `AIRUN` giữ lượt đang chạy: không mở lượt hai, Áp dụng đợi nó xong.
- Trong lúc chạy, `#atitle`/`#atext` có `.aiload` (vệt sáng bằng
  `background-image` của chính textarea) và `readOnly`.
- Hàng nút một dòng: `.airow .hint` `nowrap` + `text-overflow`, chữ đầy đủ ở
  `title`.

### `HOOK_SYS`

Prompt riêng cho tiêu đề: một dòng, 40–65 ký tự, vào thẳng chi tiết đắt nhất,
bỏ chữ dẫn nhập, giữ chữ số. Kèm 1.200 ký tự thân bài làm ngữ cảnh + dặn
"KHÔNG tóm tắt". Server gọt `kind: "hook"`: bỏ ngoặc kép, lấy dòng đầu.

### `/api/article-rewrite`

`kind` = `script` (mặc định) | `hook`. `ai_rewrite()` mặc định gọi Hermes CLI
one-shot (provider `openai-codex`): nội dung qua file tạm UTF-8,
`--query-file --oneshot --toolsets skills --max-turns 1 --ignore-rules`, timeout
300s, file tạm luôn xoá. Tìm Hermes theo `--hermes-bin`, `HERMES_BIN`, rồi
`~/.hermes/hermes-agent/venv/bin/hermes`. Gemini chọn bằng
`--rewrite-provider gemini`. Khoá OpenAI API chỉ cho transcription/vision.
Thiếu provider → `/api/init` trả `ai.ready = false`.

Luật prompt và xử lý:

- Từ chối vẫn là HTTP 200 (`message.refusal`); `finish_reason: "length"` là bị
  cắt → phải thành lỗi (AGENTS.md mục 7).
- 404 → `api_err()` báo "kiểm lại tên model".
- **Không** bắt model viết số thành chữ — VieNeu đã chuẩn hoá, và `raw_hints()`
  cần chữ số. Chỉ chuẩn hoá tiếng lóng: `50k` → `50 nghìn đồng`.
- Model bọc đoạn đáng lên hình trong `[ ]` (xem
  [`sources-editing.md`](sources-editing.md)); textarea giữ ngoặc, `marks` chỉ để
  báo số đoạn.
- `REWRITE_SYS` viết **có dấu**.
- Không bảo model "thu thập thêm thông tin" (không có công cụ tìm → bịa).
- Không thêm `max_tokens`/`temperature`/`reasoning_effort` khi chưa thử với
  đúng model.
