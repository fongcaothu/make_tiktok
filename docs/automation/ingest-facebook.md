# Automation — nhập bài Facebook

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

## Nhập bài từ link Facebook — `files/ingest/facebook_import.py`

Dán link Facebook (bài đăng, video, reel, `fb.watch`) vào **cùng ô** đang dùng
cho bài báo — ô link trên thanh nav, hoặc ô trong popup **Từ bài báo…**. Kết
quả trả về mang **đúng khuôn của một bài báo**, nên popup, lưới ảnh, bước chọn
video và `article_import()` dùng lại nguyên vẹn, không có popup thứ hai.

### Vì sao KHÔNG ép `article.py` xử lý Facebook

`article.py` chấm điểm mật độ chữ để tìm thân bài. Trang Facebook trả về cho
một client chưa đăng nhập gần như không có chữ nào — chấm điểm trên đó ra rỗng.
Hai thứ lấy được chắc chắn là **thẻ `og:`** và thứ **yt-dlp** bóc ra từ
GraphQL, cả hai đều là đường hoàn toàn khác. Nên có adapter riêng.

### Bậc thang tăng dần — bước sau chỉ chạy khi bước trước KHÔNG đủ

```
caption đủ ────────────────────► AI viết lại. HẾT.
                                 không ffmpeg, không transcription, không vision
caption thiếu
   └─ tải video (MỘT lần) → tách audio 16 kHz mono → có tiếng nói không?
         có  → transcription → caption + transcript → AI viết. HẾT.
                                 KHÔNG đụng tới hình ảnh
         không/quá ít → ≤ 8 keyframe theo điểm đổi cảnh → vision (MỘT request)
                        → caption + transcript + mô tả hình → AI viết
```

Ba điều là **ràng buộc**, không phải tối ưu — chúng có bộ đếm trong test:

| | đo bằng |
|---|---|
| caption đủ ⇒ 0 lần ffmpeg / transcription / vision | `test_khong_tai_khong_nghe_khong_xem` |
| transcript đủ ⇒ 0 lần vision | `test_co_loi_noi_thi_khong_xem_hinh` |
| video tải đúng 1 lần cho cả phân tích lẫn nhập | `test_ap_dung_KHONG_tai_lai_video` |

### Ngưỡng — khai một chỗ, không rải magic number

| hằng số | trị | ở đâu |
|---|---|---|
| `FB_TEXT_MIN_CHARS` | 280 | `facebook_import.py` |
| `FB_TEXT_MIN_WORDS` | 45 | `facebook_import.py` |
| `FB_MAX_VIDEO_BYTES` | 300 MB | `facebook_import.py` |
| `FB_MAX_ANALYZE_VIDEOS` | 2 | `facebook_import.py` |
| `FB_TRANSCRIPT_MIN_CHARS` | 120 | `video_understand.py` |
| `FB_TRANSCRIPT_MIN_WORDS` | 20 | `video_understand.py` |
| `FB_MAX_KEYFRAMES` | 8 | `video_understand.py` |
| `FB_ANALYSIS_MAX_SECONDS` | 600 | `video_understand.py` |

**280/45 là ngưỡng của caption ĐÃ LÀM SẠCH, không phải caption thô.**
`clean_caption()` vứt dòng chỉ có hashtag, dòng chỉ có link, dòng chỉ là lời
kêu gọi tương tác ("Xem ngay", "Full clip", "Mời xem video") và dòng chỉ có
emoji. Đo trên caption thô thì `"Xem ngay 😱 #viral https://fb.me/x"` dài 38 ký
tự được tính là "có nội dung"; sạch rồi thì nó còn **0**.

**Ngưỡng transcript thấp hơn ngưỡng caption (120/20 so với 280/45)** vì lời nói
trong video có sức nặng khác một dòng caption: một câu 120 ký tự do chính nhân
vật nói ra là một bằng chứng, còn 120 ký tự caption thì thường mới là lời mời.

**`FB_ANALYSIS_MAX_SECONDS` khai ở `video_understand.py`, không phải
`facebook_import.py`.** Bản đầu khai ở adapter nhưng lại **dùng** trong
`understand_video()` — tức mọi lần phân tích thật đều ném `NameError`, và
không một bài kiểm nào bắt được cho tới khi có test chạy thật hàm đó. Một hằng
số, một chỗ khai; `facebook_import.py` import lại từ đó, chiều phụ thuộc một
hướng (`video_understand` không biết gì về Facebook).

### `caption_ok` quyết định TRƯỚC, không phải trong lúc chạy

`understand_video(..., caption_ok=True)` trả về ngay ở dòng đầu. Nhưng đường
thật thì `run_fb_analyze_job()` **không gọi nó** khi caption đủ — nó nhảy thẳng
tới bước viết. Giữ cả hai lớp vì lớp trong là thứ test đo được, còn lớp ngoài
là thứ tiết kiệm cả một vòng tải video.

### Gate im lặng dùng `silencedetect`, KHÔNG dùng `volumedetect`

`volumedetect` cho một con số trung bình cho cả file: một clip nhạc nền đều đều
ra "có tiếng", còn một câu nói ngắn giữa nền im ra "không". `silencedetect` cho
từng **đoạn**, trừ đi là ra phần còn tiếng — đúng thứ cần biết. Dưới
`FB_SPEECH_MIN_SECONDS` = 1,5 s thì bỏ hẳn transcription và đi thẳng sang
keyframe, không tốn một lần gọi API để nhận về chuỗi rỗng.

Đây cũng là luật đã ghi ở mục "Những chỗ đã sai → ffmpeg": đo âm lượng chỉ tin
`silencedetect`.

### Transcription lỗi ≠ transcript rỗng

`transcribe()` **ném** `AnalysisError` khi hỏng, không bao giờ trả chuỗi rỗng
như thể thành công. Người gọi phải phân biệt được "video không có lời nói" với
"gọi API thất bại" — hai cái đó dẫn tới hai bước tiếp theo khác nhau. Hỏng ở
bước này **không** dừng cả bậc thang: vẫn đi tiếp sang keyframe, và lý do lỗi
được ghi vào `errors`.

### Keyframe: chọn theo đổi cảnh, tối đa 8, và là file TẠM

`pick_times()` neo ba mốc chắc chắn — khung đầu **có nội dung** (bỏ 3% đầu, rất
nhiều clip mở bằng một khung đen hoặc logo), khung giữa, khung cuối — rồi lấp
thêm bằng điểm `select='gt(scene,0.30)'`, và **loại mốc cách nhau dưới `gap`**
(hai khung cách nhau 0,2 s gần như là một, gửi đi chỉ tốn tiền). Video không
cắt cảnh thì rải đều.

Cạnh dài về `FB_KEYFRAME_LONG_EDGE` = 768 — đủ để model đọc được chữ chạy trên
màn hình mà vẫn nhẹ. **Xoá ngay sau khi phân tích xong** (`finally` trong
`understand_video()`): chúng không bao giờ được làm cảnh, và rơi vào folder
project là `collect()` nhặt ngay.

**Một request cho TOÀN BỘ khung**, không phải một request mỗi khung: model cần
nhìn cả chuỗi mới nói được diễn biến theo thời gian.

### Vision phải trả JSON, và JSON hỏng thì KHÔNG lấy bừa

`parse_vision()` kiểm từng trường. Model trả về không phải JSON, hoặc trả về
`{}`, hoặc `observations` sai kiểu → ném `AnalysisError`. Lấy nguyên câu trả
lời làm kết quả là chuỗi đó đi thẳng vào gói bằng chứng rồi vào lời đọc.

Prompt dặn rõ: không đoán tên người, không đoán địa điểm, không đoán ngày giờ,
không đoán nguyên nhân; chữ trên màn hình thì chép **nguyên văn**; không đủ thì
`enough_context = false`.

### Gói bằng chứng, và `needs_review`

`fb_write_script()` gửi cho model một object JSON có cấu trúc —
`original_caption`, `audio_transcript`, `visual_observations`,
`on_screen_text`, `uncertainties`, `page_name`, `published_at`, `source_url` —
kèm `FB_SCRIPT_SYS` nói rõ **sức nặng khác nhau** của từng trường: caption và
transcript là bằng chứng chính, hình ảnh chỉ bổ sung điều nhìn thấy trực tiếp,
và `uncertainties` **không phải là dữ kiện**.

Model trả về `{script, hook, needs_review, missing}`. **`needs_review = true`
thì `script` bị đặt về rỗng ở server**, không phải chỉ gắn cờ: một bản do AI
đoán mà vẫn đi tiếp thì nó thành `VOICE_CONTENT` rồi vào TTS, và không ai đọc
lại trước khi render. Bàn dựng khi đó:

- hiện khối `.fbwarn` liệt kê `missing`
- ô Lời đọc để lại **caption gốc** — chữ thật duy nhất đang có
- `autoTts = false`: Áp dụng vẫn nhập ảnh/video và chữ, nhưng **không tự tạo
  Voice**. Người dùng sửa xong thì bấm "Nghe thử" / "Tạo lại voice" như thường

Prompt riêng chứ không dùng `REWRITE_SYS`: đầu vào ở đây là một **gói bằng
chứng nhiều nguồn**, không phải một bài đã viết sẵn. Ngược lại, nút **AI viết
lại** trong popup vẫn dùng `REWRITE_SYS` và đó là đúng — lúc đó đầu vào đã là
một bản lời đọc rồi.

`autoRewrite()` **không chạy** cho bài Facebook: lời đọc đã do chính bậc thang
viết ra, viết lại lần nữa trên chính bản đó là để AI diễn dịch lên trên một bản
đã diễn dịch, tức xa nguồn thêm một bước.

### Cache: vân tay là SHA-256 CỦA FILE, không phải URL

Staging nằm ở `~/Library/Caches/make_tiktok/facebook/<sha(url)>/v-<sha(id)>/`
— **không** nằm trong folder project, vì lúc phân tích thì project có thể chưa
ra đời (đường ô link trên thanh nav chỉ tạo folder lúc bấm Áp dụng).

`analysis.json` ở đó ghi `video_sha256` + `schema` + tên hai model. Lấy URL hay
post id làm vân tay là **sai**: Facebook thay video trong một bài là chuyện có
thật và URL thì không đổi. Đổi model cũng làm cache hết hạn — kết quả của hai
model khác nhau không so sánh được.

`fb_prune_cache()` giữ `FB_CACHE_KEEP` = 10 bài mới nhất. Mỗi bài giữ cả file
video (tới 300 MB) để lần nhập sau không phải tải lại; không dọn thì sau vài
chục bài là vài GB nằm trong `~/Library/Caches` mà không ai biết.

Sau khi nhập, hồ sơ được chép vào **`<project>/_facebook/`** — `source.json`,
`transcript.json`, `visual-summary.json`, `analysis.json`. Thư mục bắt đầu bằng
`_` nên `collect()` không quét tới. **Không ghi** khoá API, cookie,
`Authorization`, hay ảnh keyframe base64 vào đó (có test đo).

### Bảo mật và giới hạn

- **`fb_host_ok()` / `is_facebook_url()` so HOST ĐẦY ĐỦ**, không so chuỗi con:
  `"facebook.com" in host` cho `facebook.com.attacker.example` đi qua. Chỉ
  `http`/`https`. Có test cho cả `file://`, `javascript:`, `ftp:`.
- **URL video đi vào yt-dlp phải qua `fb_host_ok()` một lần nữa** ở cả
  `/api/facebook-analyze` lẫn `fb_take_video()` — `videos[]` đến từ trang web
  nên không được tin. Thiếu chốt này thì một gói tự chế sai được server đi tải
  bất kỳ URL nào.
- **Cookie chỉ đến từ `--facebook-cookies`.** Không bao giờ
  `--cookies-from-browser`; `--ignore-config` để một `~/.config/yt-dlp/config`
  không âm thầm đổi định dạng hay thư mục xuất. Sai đường dẫn thì báo **lúc mở
  cổng**, không đợi tới lúc dán link.
- Mọi subprocess truyền **argv list**, không `shell=True`.
- Không log cookie, khoá API, hay `Authorization`.
- `--max-filesize` và `--match-filter "duration < N"` chặn **trước** khi tải,
  không phải sau.

### Job, tiến độ, huỷ

`/api/facebook-analyze` chạy qua **JOBS** như mọi job khác. `/api/cancel` giết
được yt-dlp và ffmpeg vì cả hai đều được đẩy vào `job["proc"]`. Huỷ thì
`fb_clean_staging()` xoá thư mục staging của **chính job này** — và chỉ nó:
media đã bàn giao vào project là của người dùng rồi, đúng luật `kept` của
`don_job()`.

Lỗi ở bước **viết** thì phần đã phân tích được **giữ lại** trong `job["result"]`
(`per_video` + `evidence`): bắt người dùng tải lại video 200 MB chỉ vì API trả
429 là vô ích.

### Cấu hình

| thứ | cách đặt |
|---|---|
| khoá OpenAI | `--api-key`, rồi `OPENAI_API_KEY`, rồi `~/.openai_key` — y như cũ |
| model viết lời | `--ai-model` (mặc định `gpt-5.5`) |
| model nghe | `--transcribe-model` (mặc định `gpt-4o-transcribe`) |
| model xem hình | `--vision-model` — để trống thì dùng `--ai-model`, mà model đó **phải nhận image input** |
| cookie Facebook | `--facebook-cookies "<đường dẫn cookies.txt>"` (tuỳ chọn) |

Thiếu **yt-dlp** → `facebook.ready = false`, nút bị khoá và ghi rõ lý do.
Thiếu **khoá OpenAI** → `facebook.ai = false`: vẫn nhập được ảnh/video và
caption, chỉ bước AI bị khoá — không làm mất project.

### Hạn chế còn lại

- **Bài chỉ có ảnh**: yt-dlp không nhận, đường lui là đọc thẻ `og:` của trang.
  Facebook phục vụ chúng cho phần lớn bài **công khai** nhưng không bảo đảm, và
  `og:image` chỉ cho **một** ảnh chứ không cho cả album.
- **Bài riêng tư / cần đăng nhập / bị checkpoint**: chỉ chạy được khi có
  `--facebook-cookies` của một tài khoản có quyền xem.
- **Extractor Facebook của yt-dlp hay hỏng** khi Facebook đổi cấu trúc trang.
  `ytdlp_message()` đổi dòng lỗi thô thành câu tiếng Việt nói được phải làm gì,
  nhưng không sửa được chuyện đó — nâng yt-dlp lên bản mới.
- **Phân tích chạy TRƯỚC bước chọn media** (phải thế, vì lời đọc phải có sẵn
  lúc form hiện ra), nên bài nhiều video thì `FB_MAX_ANALYZE_VIDEOS` = 2 video
  đầu được nghe bất kể sau đó người dùng bỏ tích cái nào. Khối `.fbnote` nói
  thẳng con số đó ra.
- **Không có mốc từng chữ của transcript** — cùng lý do với VieNeu: muốn thế
  thì phải forced-align riêng.

### Kiểm chứng

```bash
python3 files/tests/test_facebook_import.py
python3 files/tests/test_facebook_webui.py
```

Cả hai chạy **không cần mạng, không cần khoá API, không đụng project nào**:
yt-dlp và OpenAI đều bị stub, `FB_CACHE` bị trỏ sang thư mục tạm ngay ở
`setUp`. Nhưng **ffmpeg thì dùng thật** — video mẫu 2-3 giây dựng bằng `lavfi`
— vì gate im lặng và bộ chọn khung hình là hai chỗ dễ sai nhất, mock chúng đi
thì bài kiểm chỉ còn kiểm chính cái mock.

Cách đo "không gọi vision": **bộ đếm**, không phải đọc log. `assertEqual(dem.vision, 0)`
là thứ duy nhất chứng minh được điều đó.

Muốn kiểm cả đường HTTP thì dựng server ở **một cổng riêng** (`--port 8791`,
đừng dùng 8799 của LaunchAgent), stub `FBI._run` / `FBI.download_video` /
`VU.understand_video` / `W._ai_call`, rồi bắn thẳng vào `/api/facebook-fetch`
và `/api/facebook-analyze`.

---
