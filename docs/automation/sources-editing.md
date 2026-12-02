# Source, gợi ý biên tập, nhạc nền

Code chính: `webui.py` (server), `static/app.js` (bàn dựng),
`automation/scene_sourcer.py`, `automation/image_relevance.py`.

## `retime()` chỉ đổi độ dài

`retime()` khớp lại timeline với giọng mới bằng cách co/giãn `dur`. Không đổi
thứ tự cảnh, không đổi source, không xoá cảnh.

## Chọn vùng giọng (VSEL)

- Kéo trên track Giọng để chọn một đoạn; mép bắt dính vào ranh câu rồi ranh
  mệnh đề (`vselSnap`, ngưỡng `VSEL_SNAP` = 0,28s).
- `words` lấy từ `_voice_timeline.json`; vẽ lại theo `syncPh`.
- Nút Submit đặt theo `offsetTop` thật của track, không theo hằng số.

## Gợi ý biên tập (hint)

### Đánh dấu của AI

- AI viết lại bài được phép đánh dấu cụm cần chữ nổi bằng `[ ]`.
  `split_marks()` tách ra **`VOICE_CONTENT` sạch** (đem đọc) + **`VOICE_MARKS`**
  (JSON vị trí).
- `split_marks` phải chạy ở **mọi** đường nhập lời đọc: `/api/tts`,
  `/api/tts-replace`, `/api/tts-preview`, `/api/article-import`. Sót một đường
  là VieNeu đọc to dấu ngoặc.
- `save_script()` là nơi **duy nhất** ghi lời đọc ra đĩa. `msig` là dấu vân tay
  thứ hai của marks — đổi marks mà không đổi chữ vẫn phải tính lại.
- Có marks thì **không** chạy `raw_hints`.
- Độ dài tối thiểu của chữ nổi: `MARK_READ_LAG` + độ dài chữ / `MARK_READ_CPS`.
- Sau mọi đường tạo giọng phải gọi `peekHints()`.

### Phân tích đọc `voice.wav` đang có

Không tạo giọng lại để lấy mốc thời gian.

### `align_units()` — khớp câu với thời gian

- DP toàn cục trên **tốc độ đọc**, chi phí `(log(rate/avg))²`.
- Hai tầng: câu trước, mệnh đề sau (`CLAUSE_MIN` = 3 từ); tốc độ nằm trong
  `RATE_LO`..`RATE_HI`.
- Neo theo chỗ nối chunk TTS đã thử và sai — đừng làm lại.
- Đổi thuật toán thì **tăng `ALIGN_ALG`** (hiện 4) để cache cũ bị bỏ.

### `raw_hints` — gợi ý khi không có marks

- Chạy trên **chữ viết**, rồi map sang mốc thời gian bằng `map_w2s`
  (difflib, **bắt buộc `autojunk=False`** — không thì bài dài lệch hết).
- `TAG_RE` bỏ thẻ `<en>`.
- Ưu tiên: tiền > tỉ lệ > thông số > số lượng.
- Danh từ đếm dùng danh sách `STOP_NOUN`, không dùng luật "≥100". Cố ý **không**
  có giờ/phút/giây.
- Bẫy: regex trong f-string phải viết `{{0,2}}`.
- `TAIL_STOP` cắt đuôi cụm.
- `min_gap` = 1,0s; ghost chồng nhau thì `stackGhosts` xếp tầng theo
  `offsetWidth` đo thật.

### Hai file

| file | chứa | mất thì |
|---|---|---|
| `_voice_timeline.json` | mốc từ/câu, suy lại được | tính lại |
| `_hints.json` | trạng thái ✓/✕ của từng hint | mất lựa chọn của người dùng |

Cả hai gắn `voice_sig`; giọng đổi thì hint cũ bị bỏ.

### Vẽ và nộp

- `drawHintGhosts` gọi **bên trong** `drawOvTrack`. Popover `position:fixed`;
  `#hintbar` nằm **ngoài** `.tracks`.
- Submit gom theo lô. Thẻ chữ đặt sớm `HINT_LEAD` = 0,4s, `w: 0`,
  `anim_in: 'rise'`. Hint đã làm không vẽ ghost nữa.

## Nhạc nền từ link (yt-dlp)

`music_from_url()` tách MP3. Bản gốc lưu vào kho `MUSICDIR` bằng `lib_keep()`:
trùng tên **và** trùng cỡ thì dùng lại, không đẻ `_1`, `_2`.

```bash
yt-dlp --no-playlist --newline --progress \
  --progress-template "download:%(progress._percent_str)s" \
  --retries 10 --fragment-retries 10 --extractor-retries 5 \
  --socket-timeout 30 --concurrent-fragments 4 \
  -f <định dạng> -x --audio-format mp3 --audio-quality 0 \
  -o "<tmp>/%(title).120B.%(ext)s" "<link>"
```

| nguồn | `-f` |
|---|---|
| tiktok.com | `ba/b/download` (TikTok chỉ có định dạng đã ghép, `b` mới ăn) |
| còn lại | `ba/b` |

**`download` không được đứng đầu dãy** — đó là bản có watermark và nhiều clip
không có nó.

- Tên làm sạch, cắt 100 ký tự. Trong kho để tên trần; bản chép sang folder thêm
  tiền tố `music_` (`music_name()` cắt đi là ra tên trong kho).
- Bài cũ vào `_music_backup/`. Chạy nền theo job (`/api/job?id=…`).
- Thiếu yt-dlp: `/api/init` trả `ytdlp: false`, nút Tách MP3 khoá.

### Kho nhạc — popup

- Mở thẳng danh sách `MUSICDIR`; nút **Duyệt máy…** cho file chỗ khác.
- Nghe thử bằng đối tượng `Audio` rời; `closeModal()` **phải** gọi `mlStop()`.
- Nhãn "đang dùng" là thẻ riêng, **không** là `::after` của `.nm` (bị
  `text-overflow` cắt mất).
- Độ dài bài đo ở `/api/music-lib` (`music_library_full()`, cache theo
  đường dẫn+mtime+cỡ), **không** ở `/api/init`.
- Sắp theo mtime giảm dần. ▶ gọi `stopPropagation()`.

## Kéo thả từ Finder

| file | vào layer |
|---|---|
| tiếng | Nhạc |
| video | Nguồn |
| ảnh | B-roll nếu thả trên track B-roll, còn lại Nguồn |

- Đuôi file lấy từ `/api/init → exts` (đọc `ENGINE.IMG_EXT/VID_EXT/AUD_EXT`),
  không chép tay sang JS.
- Trình duyệt không cho đường dẫn thật → đẩy byte lên
  `POST /api/upload?folder=…&name=…&to=src|broll|music`.
- Server đọc body từng khúc 1 MB (`_spool`); lỗi validate vẫn phải `_drain`
  hết body, không thì keep-alive lệch khung.
- `document` chặn `dragover`/`drop` để thả trượt không mở file thay trang.

## Dán ảnh — Ctrl/⌘+V

| clipboard | đi đường |
|---|---|
| file trong `dt.files` (Chrome) | `/api/upload` |
| file chỉ ở `dt.items` (Safari, Firefox) | `getAsFile()` rồi upload |
| một dòng URL ở `text/plain` | `/api/paste-url`, server tải hộ |
| chỉ `text/html` `<img src>` | moi `src`/`srcset` rồi như trên |
| `data:image/…` trong HTML | `fetch()` tại trình duyệt rồi upload |

- Đã nhận ra có ảnh thì mọi nhánh hỏng phải `toast()`, không im lặng.
- `image/tiff`, `image/gif` không có trong `IMG_EXT` → `toPngFile()` vẽ lại
  PNG. Đuôi suy từ MIME, không tin tên file (`.jfif`).
- Gửi `referer` (gốc miền của ảnh) cho `/api/paste-url`. `paste_url()` dùng
  lại bộ đọc ảnh của `article.py` (AVIF/HEIF, GIF động).
- `e.target` có thể là `document` → hỏi `t.closest &&` trước.
- `text/plain` chỉ nhận khi **cả đoạn** là link (`IMG_URL_RE`).
- Đang gõ trong ô nhập hoặc popup đang mở thì không cướp Ctrl+V.
- Đổi tên `image.png` thành `paste-MMDDHHMMSS.png`.
- Vào B-roll nếu đang chọn clip B-roll hoặc con trỏ trên track B-roll; còn lại
  nối cảnh mới vào cuối Cảnh chính.
- `place_file()` dùng chung cho kéo thả, dán ảnh, dán link.

## Video từ link vào layer Nguồn

Popup `pickSrc()`: dán link (`POST /api/src-url` → `video_from_url()`) hoặc
chọn file có sẵn.

| nguồn | `-f` |
|---|---|
| tiktok.com | `b[acodec!=none]/bv*+ba/b` — bản sạch, không watermark |
| còn lại | `bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b` + `--merge-output-format mp4` |

- **Không** dùng `-f download` cho TikTok: có watermark, và nhiều clip không có
  định dạng đó nên yt-dlp chết ngay. Chỉ khi bản sạch câm tiếng
  (`ENGINE.has_audio()`) mới lui về `download`.
- Lỗi báo ra là dòng `ERROR:` nguyên văn của yt-dlp (`ytdlp_err()`). Bộ cờ chung
  ở `YTDLP_FLAGS`, một lượt chạy ở `ytdlp_once()`; nhạc và video cùng đi qua
  `ytdlp_fetch()`.

### YouTube 403 — lui qua client khác

Client mặc định (`android_vr`) bị 403 ở một số video. `YT_CLIENTS` thử lần
lượt, `web_embedded` đứng đầu (client duy nhất giữ chất lượng).

- **Không** gộp `player_client=a,b,c` trong một lần gọi — yt-dlp vẫn chọn URL
  của client mặc định. Phải chạy lại mỗi lần một client.
- Dọn thư mục tạm trước mỗi lần thử (file `.f397.mp4` câm còn sót sẽ bị nhặt).
- Chỉ thử lại với lỗi có thể do client (`YT_RETRY_RE`: 403, unable to download,
  format not available, needs reload, PO token, SABR).
- Lỗi báo ra là lỗi của lượt đầu.

### Tên file

`safe_src_stem()` bắt buộc: `_tiktok` → `-tiktok` (không thì `collect()` bỏ
qua), thêm tiền tố `src-` để không bị xếp nhầm layer theo `hook`/`nguon`/`bg`/
`voice`/`music`. Tải xong `appendSrc()` nối cảnh vào cuối, không nạp lại folder.

## Thiếu source: tìm theo TỪNG CẢNH

`scene_sourcer.py` + `scene_sources()` trong `webui.py`, chạy ở bước 4 của
`build_article_timeline()` (xem [`pipeline.md`](pipeline.md)):

```
article-layout → ô đỏ → shot-list (AI) → tìm từng cảnh → ghim → layout lại
```

### Shot-list

`SS.plan_shots()` gọi AI **một lần** cho mọi cảnh đỏ (provider của nút AI viết
lại). Mỗi cảnh: `subject`, `query`/`query_en` (≤12 từ, danh từ nhìn thấy được),
`must` (1–3 từ), `forbid`.

- Không có AI vẫn chạy: `fallback_shot()` rút tên riêng → số → từ nội dung, giữ
  thứ tự trong câu.
- AI trả rác không chặn pipeline: `parse_shots()` lấy fallback cho cảnh thiếu
  hoặc toàn bộ.
- Hermes phải được dặn trả JSON (`HERMES_WANT`).

### `must` / `forbid` — cổng cộng thêm

`SS.accept()` chạy sau `_rel` trên `title + page`. `must` đòi
`min(2, len(must))` từ; dính một từ `forbid` là loại; `FORBID_ALWAYS` (hoạt
hình, clipart, vector, logo, meme…) luôn cộng vào.

### Ghim: `_src_pin.json`

`{name, at, claim}`. `article_scene_layout()` đọc ghim trước khi chấm điểm:
cảnh bắt đầu ở `at` (±`PIN_SNAP` 0,6s) lấy tấm đã ghim.

- Ghim theo **giây**, không theo chỉ số cảnh.
- Chỉ ăn khi tấm đó chưa dùng (`use == 0`).
- `exact_need=True`: mỗi cảnh chỉ lấy một tấm.

### Cổng cuối: `image_relevance.py`

Chạy sau khi ảnh đã tải: vision model chấm 0–100 xem ảnh có minh hoạ đúng câu
lời đọc của cảnh đó không; `score >= REL_MIN` (60) mới vào kho.

- Gọi CLI `hermes -z "…" -t vision` (proxy không phục vụ tài khoản
  `openai-codex`). Đọc ảnh theo đường dẫn.
- Lô 6 ảnh (`IREL.BATCH`) — một lần gọi ~17s bất kể số ảnh.
- Cache theo `sha256(ảnh) + câu lời đọc`.
- Lỗi/JSON hỏng → `None` = chưa kiểm; `IREL.keep(None)` là `True`, và
  `auto_sources()` trả `vision: "off"` kèm `warn`.

### Ba vòng — nới cổng CHỮ, không nới cổng ẢNH

| vòng | câu tìm | `min_rel` | cổng chữ | vision |
|---|---|---|---|---|
| 1 | `q` | 0,15 / 0,25 | có | `REL_MIN` |
| 2 | `query_en` hoặc `subject` | 0,15 / 0,25 | bỏ | `REL_MIN` |
| 3 | `q` | 0,10 | bỏ | `REL_MIN` |

`seen_url` chặn hỏi lại cùng URL. `anchored()` chỉ cộng **phần còn thiếu** của
neo (so từng từ qua `norm()`).

### Cổng ảnh chỉ chạy trên nguồn NGOÀI

Media của chính bài ghi trong `_from_article.json` (`mark_from_article()`, đọc
bằng `from_article()`) không bị chấm, vẫn qua `LC.verdict` (dò logo). Thiếu file
thì chấm hết.

### Không tìm được → vẫn ô đỏ, không lấp

`scene_sources()` trả `missed` và log câu tìm. Ô đã qua vòng này mang
`strict_visual: True` và `automation_fill_scenes()` bỏ qua — chỉ đặt cờ khi
`IREL.available()`.

## Kênh xe / ô tô / giao thông — neo câu tìm

`scene_sourcer.py`: `DOM_*`, `domain_phrases()`, `visual_anchor()`,
`article_anchor()`; `webui.py`: `media_topic_ok()`, `DOMAIN_BONUS`. Tất cả cộng
thêm vào `_rel` / `accept()`.

1. `domain_phrases()` giữ cụm nhiều từ ("tai nạn", "cao tốc", "nồng độ cồn")
   như một đơn vị, đứng trước từ lẻ (`tai` nằm trong `STOP`).
2. `visual_anchor()` neo câu không có hình vào cảnh quay thật: phạt →
   `csgt xu ly vi pham giao thong`, đăng kiểm → `trung tam dang kiem xe`, tai
   nạn → `hien truong tai nan`.
3. `article_anchor()` — neo của cả bài (tên riêng đầu của tiêu đề), mọi câu tìm
   đều mang, kể cả câu AI đặt.
4. `has_domain()`: bài thuộc mảng thì kết quả phải dính ít nhất một từ mảng đó.
   Tiêu đề rỗng thì không chặn.

`DOMAIN_ANY` để nhận ra chủ đề, `DOMAIN_STRONG` để chặn ("wave", "vision",
"đèo" một mình quá mơ hồ).

## Ưu tiên video

`topic_videos()` + `grab_search_video()` (`webui.py`),
`video_queries()`/`article_video_queries()` (`scene_sourcer.py`), chạy ở bước
2a trước tìm ảnh. Lấy từ `found["videos"]` (DuckDuckGo `v.js`).

- Tin hiện trường cộng `camera hanh trinh` / `clip hien truong`; tin chính sách
  thì không.
- Ngân sách: `VIDEO_WANT` 3 clip, `VIDEO_TRY` 6 lượt, `VIDEO_GRAB_SEC` 120s đầu,
  `VIDEO_GRAB_MB` 160 MB, độ dài 8s–30 phút (thiếu `dur` vẫn thử).
- Đi qua `ytdlp_fetch()` để giữ bậc thang client YouTube.
- Không có clip không phải lỗi — log một dòng, tìm ảnh tiếp.
- Vai trò clip trong timeline: xem [`pipeline.md`](pipeline.md).
