# Nhập bài Facebook — `files/ingest/facebook_import.py`

Dán link Facebook (bài, video, reel, `fb.watch`) vào cùng ô với bài báo. Kết
quả mang **đúng khuôn của một bài báo**, nên popup, lưới ảnh, bước chọn video
và `article_import()` dùng lại nguyên vẹn. Adapter riêng vì trang Facebook chưa
đăng nhập gần như không có chữ — nguồn chắc chắn là thẻ `og:` và yt-dlp.

## Bậc thang — bước sau chỉ chạy khi bước trước không đủ

```
caption đủ ──► AI viết. HẾT. (không ffmpeg, không transcription, không vision)
caption thiếu
   └─ tải video (MỘT lần) → audio 16 kHz mono → có lời nói?
         có  → transcription → AI viết. HẾT. (không đụng hình)
         không → ≤ 8 keyframe theo đổi cảnh → vision (MỘT request) → AI viết
```

Ba ràng buộc có bộ đếm trong test: `test_khong_tai_khong_nghe_khong_xem`,
`test_co_loi_noi_thi_khong_xem_hinh`, `test_ap_dung_KHONG_tai_lai_video`.

| hằng số | trị | ở |
|---|---|---|
| `FB_TEXT_MIN_CHARS` / `_WORDS` | 280 / 45 | `facebook_import.py` |
| `FB_MAX_VIDEO_BYTES` | 300 MB | `facebook_import.py` |
| `FB_MAX_ANALYZE_VIDEOS` | 2 | `facebook_import.py` |
| `FB_TRANSCRIPT_MIN_CHARS` / `_WORDS` | 120 / 20 | `video_understand.py` |
| `FB_MAX_KEYFRAMES` | 8 | `video_understand.py` |
| `FB_ANALYSIS_MAX_SECONDS` | 600 | `video_understand.py` (adapter import lại; `video_understand` không biết gì về Facebook) |

- Ngưỡng caption đo trên caption **đã làm sạch** (`clean_caption()` bỏ dòng chỉ
  hashtag / link / lời kêu gọi / emoji).
- `run_fb_analyze_job()` không gọi `understand_video()` khi caption đủ;
  `understand_video(caption_ok=True)` cũng trả ngay (lớp test đo được).
- Gate im lặng dùng **`silencedetect`**, không `volumedetect`; dưới
  `FB_SPEECH_MIN_SECONDS` = 1,5s thì sang keyframe.
- `transcribe()` hỏng thì **ném** `AnalysisError` (không trả rỗng); bậc thang
  vẫn đi tiếp, lỗi ghi vào `errors`.
- `pick_times()`: khung đầu có nội dung (bỏ 3% đầu), giữa, cuối, rồi lấp bằng
  `select='gt(scene,0.30)'`, loại mốc quá gần. Cạnh dài
  `FB_KEYFRAME_LONG_EDGE` = 768. Keyframe là file **tạm**, xoá trong `finally`.
- Vision một request cho toàn bộ khung; `parse_vision()` kiểm từng trường, JSON
  hỏng thì ném lỗi. Prompt cấm đoán tên người, địa điểm, ngày giờ, nguyên nhân;
  chữ trên màn hình chép nguyên văn.

## Gói bằng chứng và `needs_review`

`fb_write_script()` gửi JSON `original_caption`, `audio_transcript`,
`visual_observations`, `on_screen_text`, `uncertainties`, `page_name`,
`published_at`, `source_url` + `FB_SCRIPT_SYS` (caption và transcript là bằng
chứng chính; `uncertainties` không phải dữ kiện). Model trả
`{script, hook, needs_review, missing}`.

**`needs_review = true` thì server đặt `script` về rỗng.** Bàn dựng hiện
`.fbwarn` liệt kê `missing`, ô Lời đọc để caption gốc, `autoTts = false`.

`autoRewrite()` không chạy cho bài Facebook. Nút AI viết lại trong popup vẫn
dùng `REWRITE_SYS`.

## Cache

- Staging ở `~/Library/Caches/make_tiktok/facebook/<sha(url)>/v-<sha(id)>/`
  (project có thể chưa ra đời).
- `analysis.json` ghi `video_sha256` + `schema` + tên hai model — vân tay là
  **SHA-256 của file**, không phải URL.
- `fb_prune_cache()` giữ `FB_CACHE_KEEP` = 10 bài.
- Sau khi nhập, hồ sơ chép vào `<project>/_facebook/` (`source.json`,
  `transcript.json`, `visual-summary.json`, `analysis.json`). Không ghi khoá API,
  cookie, `Authorization`, keyframe base64.

## Bảo mật

- `fb_host_ok()` / `is_facebook_url()` so **host đầy đủ**, chỉ `http`/`https`.
- URL video vào yt-dlp qua `fb_host_ok()` lần nữa ở `/api/facebook-analyze` và
  `fb_take_video()`.
- Cookie chỉ từ `--facebook-cookies`, không `--cookies-from-browser`; có
  `--ignore-config`; sai đường dẫn báo lúc khởi động.
- argv list, không `shell=True`. Không log bí mật.
- `--max-filesize` và `--match-filter "duration < N"` chặn trước khi tải.

## Job

Chạy qua `JOBS`; yt-dlp/ffmpeg đẩy vào `job["proc"]`. Huỷ thì
`fb_clean_staging()` chỉ xoá staging của job này. Lỗi ở bước viết thì giữ phần
đã phân tích trong `job["result"]` (`per_video` + `evidence`).

## Cấu hình

| | cách đặt |
|---|---|
| khoá OpenAI | `--api-key` → `OPENAI_API_KEY` → `~/.openai_key` |
| model viết | `--ai-model` (mặc định `gpt-5.5`) |
| model nghe | `--transcribe-model` (mặc định `gpt-4o-transcribe`) |
| model xem | `--vision-model` (trống thì dùng `--ai-model`, phải nhận ảnh) |
| cookie | `--facebook-cookies "<cookies.txt>"` |

Thiếu yt-dlp → `facebook.ready = false`. Thiếu khoá OpenAI → `facebook.ai =
false` (vẫn nhập được media và caption).

## Hạn chế

- Bài chỉ ảnh: đọc `og:`, chỉ được một ảnh.
- Bài riêng tư: cần `--facebook-cookies`.
- Extractor Facebook của yt-dlp hay hỏng — `ytdlp_message()` dịch lỗi; nâng yt-dlp.
- Phân tích chạy trước bước chọn media; chỉ 2 video đầu được nghe (`.fbnote`).

## Kiểm chứng

```bash
python3 files/tests/test_facebook_import.py
python3 files/tests/test_facebook_webui.py
```

Không mạng, không khoá API (yt-dlp và OpenAI bị stub, `FB_CACHE` trỏ thư mục
tạm), nhưng **ffmpeg dùng thật** với video `lavfi`. Đo "không gọi vision" bằng
**bộ đếm**. Kiểm đường HTTP thì dựng server ở cổng riêng (`--port 8791`), stub
`FBI._run` / `FBI.download_video` / `VU.understand_video` / `W._ai_call`.
