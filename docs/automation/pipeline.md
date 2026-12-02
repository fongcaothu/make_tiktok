# Automation — pipeline tự động dựng timeline

Một pipeline cho **cả ba đường**: Lấy bài trên bàn dựng, chế độ tự động, Telegram
(Hermes qua `bin/make-tiktok-api build-url`). Cùng một bài đi đường nào cũng ra
cùng một timeline — `ArticleTimelineRouteTest` giữ điều đó.

## `build_article_timeline()` — thứ tự các bước

```
2.  article_scene_layout()        cắt cảnh theo câu lời đọc + gán MEDIA CỦA BÀI
2b. automation_expand_sources()   CHỈ khi còn thiếu — tìm source NGOÀI
    (2a. topic_videos(): tải clip thật, ưu tiên hình động)
3.  article_scene_layout()        ghép lại với source vừa tìm
4.  automation_scene_fill()       AI đặt hàng ảnh cho TỪNG ô đỏ
5.  automation_fill_scenes()      lấp nốt ô đỏ bằng ảnh đã có trong project
6.  automation_motions()          đặt chuyển động
7.  video_blocks()                video vào vai trò A / B / C / D
8.  automation_open_shot()        cảnh đầu ngồi vào dải gradient của hook
```

- Bàn dựng gọi một lần `/api/article-timeline`; tự động gọi
  `build_article_timeline(..., log_to=job)`; Telegram gọi
  `/api/automation/import-url`. `/api/article-layout` (chỉ bước 3, không ra
  mạng) vẫn còn cho các chỗ ghép lại.
- **Thẻ chữ đặt TRƯỚC khi gọi** (`autoTextFromMarks()` ở client): mép bắt đầu
  thẻ là mốc cắt ưu tiên.
- Không gọi `artMotions()` sau đó — server đã đặt chuyển động ở bước 6.
- `info` trả `reds` (trước), `filled` (thật sự lấp), `need` (còn lại). Đếm
  `filled` SAU khi lấp.
- Cảnh lấp ở bước 5 mang `visual_quality: "NEEDS_REVIEW"` + `filled: true`.
- **Dùng hết media CỦA BÀI trước**: ghép bằng media bài → đếm ô đỏ → trừ phần
  video bài sẽ phủ (`article_video_slots()`, ước lượng theo `MID_MAX_SHARE`)
  → còn thiếu mới ra ngoài tìm.
- Tiến độ do chính job phát: `run_import_url_job()` giữ automation lease và
  bơm `job["progress"]` mỗi 3s.

## Nhập bài trên bàn dựng — `finishDeck()`

Bấm **Áp dụng**: `retime()` (chỉ đổi độ dài) → `autoTextFromMarks()` (mọi đoạn
AI đánh dấu thành thẻ chữ, ghi `done` vào `_hints.json`) → `/api/article-timeline`
→ `drawAll()` + toast. Không có bước duyệt ✓/✕.

Không có `_voice_timeline.json` thì rơi về `cutScenesToText()`, và **chỉ khi
bước thẻ chữ thật sự tạo được thẻ** (`if (nTx)`) — không thì bài bị gộp còn
một cảnh.

**Bàn giao sớm**: server cắm mốc ngay sau `article_import()`:

| khoá job | nghĩa |
|---|---|
| `media_done` | media đã tải, client vào bàn dựng được, giọng đọc chạy tiếp ở track Giọng |
| `kept` | **cấm `don_job()` xoá folder** — Dừng lúc này chỉ là "thôi đọc giọng" |

- Bấm Áp dụng khi AI còn viết (`AIRUN`) thì đợi AI xong.
- Gán `jobId` chung **trước** khi đổi folder (`adoptArticleJob()`), không thì
  `reattachJob()` mở vòng `poll()` thứ hai.
- `'article-voice'` là nhãn của trang web (`jobKind()`), server vẫn là `'article'`.
- `poll()` lấy output theo `kind`, không lấy phần tử đầu.
- Vòng hỏi tiến độ có cờ `busy` và `miss` (6 nhịp hỏng liền mới bỏ).

## Cắt cảnh theo lời đọc — `voice_scene_cuts()`

Một cảnh = một ý trọn vẹn. Mốc ứng viên (`SCENE_PEN`):

| ưu tiên | mốc | phạt |
|---|---|---|
| 3 | ranh giới câu (`segments`) | 0 |
| 2 | mép bắt đầu thẻ chữ, hút về ranh giới thật trong `SCENE_SNAP` = 0,75s | 0,06 |
| 1 | ranh giới mệnh đề (`marks`) | 0,30 |
| 0 | mốc "chạy" rải 0,5s — bắt buộc, không thì đoạn dài không có đường cắt | 1,10 |

Chọn cả dãy bằng **quy hoạch động**: chi phí cảnh
`SCENE_W · log(L/SCENE_TARGET)² + phạt`. **`SCENE_W` = 4,5**, nằm giữa vùng
phẳng 3,5–5,0; để thấp thì luôn cắt ít cảnh nhất (đụng trần `SCENE_MAX`).

- `_voice_timeline.json` phải chịu được rác — `scene_cands()` lọc mọi trường
  qua `num()`.
- `article_scene_layout()` dựng lại cả dãy cảnh; `tr` (chuyển cảnh) chỉ mang
  sang khi mốc mới trùng biên cũ trong `SCENE_SAME`.
- Gán ảnh: tấm ở cảnh trước bị **loại hẳn** khi còn lựa chọn khác; phạt
  `USE_PEN` = 0,32 trên điểm đã chuẩn hoá. Ảnh bài báo gần như không có `alt`
  — đừng chỉnh bộ khớp alt bằng alt tự bịa.
- Video không đi qua cửa này — có cửa riêng ở bước 7.

**Đường lui `textCuts()`** (không có timeline giọng): mốc ưu tiên 2 = mép bắt
đầu thẻ, 1 = mép kết thúc, 0 = đầu/cuối. Hai mốc gần hơn `MIN_SEG` (0,6s) thì
**bỏ cái ưu tiên thấp**, không bỏ cái đến sau. Gộp đoạn cuối phải kiểm
`> 0.001`. Thẻ chồng nhau thì không thể khớp cả độ dài — giữ mốc bắt đầu.

## Ô "cần thêm source" — `{src: "", need: true}`

Mỗi file dùng một cảnh; thiếu bao nhiêu thì bấy nhiêu ô kẻ sọc đỏ. Phải chịu
được `need` ở: `load_plan()` (không thì mở lại folder là timeline về
`auto_plan()`), `paintDeck()` (`deckBlank` rồi `return`), `fixMotions()` /
`artMotions()` (bỏ qua), `/api/render` + `render()` (chặn cả hai đầu).

**Video ngắn hơn ô thì bỏ qua** — `dur` vượt độ dài file làm engine
`-stream_loop`.

## Nút Dàn trang tự động `#tlreset`

- Còn đổi được cảnh nào → `planSpread()` (chỉ tính) + `spreadSources()` (sửa):
  xếp vòng mọi source ra cả timeline, **giữ nguyên chỗ cắt và độ dài**.
- Đã đều rồi → `retime()`.
- Giữ file đang có nếu nó vẫn ở mức dùng ít nhất; hai cảnh liền nhau không cùng
  file (trừ pool một file); `artMotions(0, only)` chỉ cho cảnh vừa đổi.
- Ở đây **cố ý chấp nhận lặp ảnh** (ô đỏ không render được). Không dùng `alt`.
- `spreadVideoIn()` cho mỗi cảnh dùng lại video một đoạn khác nhau.

## Popup tìm thêm source — `findSource(i, back)`

| vào từ | sau khi tải |
|---|---|
| bấm ô đỏ (`i` = chỉ số ô) | `fillNeed()` lấp ô đó |
| nút "Tìm source theo chủ đề bài" (`i = -1`, `back = true`) | lấp hết ô đỏ, dư thì `appendSrc()` |

- Mở ra là tìm luôn, câu tìm do `search_query()` dựng (tiêu đề + hai đoạn đánh
  dấu đầu). Kết quả là lưới **24 ảnh + 12 video**, popup `.modal.wide`.
- Thumbnail **phải** đi qua `/api/article-img` (CDN đòi Referer). **Không**
  `loading="lazy"` trong khung cuộn của popup.
- `pickSrc()` gọi `srcRestore()` ngay dòng đầu (điện thoại mượn `#sourcecol`).
- Mỗi ô có trạng thái riêng `.busy` / `.got` / `.bad`.
- Bấm nhiều ô xếp hàng qua `CHAIN`/`queue()`.

**Bậc thang tải ảnh — `media_cands()`**: link gốc với 3 kiểu referer → proxy
DuckDuckGo → thumbnail đang hiện. `MEDIA_BUDGET` = 40s; 404/410/timeout là
chết (chỉ 401/403/429 mới thử referer khác). `/api/article-img` dùng chung bậc
thang với `convert=False`. **Đừng "nâng cấp" thumbnail Bing bằng `&w=1600`** —
chỉ là phóng to, và tắt mất cảnh báo vỡ nét (ngưỡng 640).

**Video**: `video_from_url()` hỏng yt-dlp thì lui về `ART.resolve_video()` +
`grab_video()` (bóc mp4 từ trang embed). `/api/src-url` không chặn khi thiếu
yt-dlp. `grab_video()` tải theo dòng ra đĩa (`stream_to()`, có `on_prog` và
`stop`).

**Ảnh mới đi vào cảnh ĐANG LẶP** — `absorbSources(names, slot, append)`:
`fillNeed()` → `fillDupScenes()` (`POST /api/fill-dup`, quyết định ở
`dup_fill()`, không ghi đĩa) → `appendSrc()` nếu `append`.

- Ưu tiên `alt` khớp lời đọc của cảnh (duyệt cả bảng ảnh × cảnh); không khớp thì
  cắt vào **giữa** dãy lặp dài nhất.
- Cảnh chỉ còn một bản đòi điểm cao hơn (`DUP_SOLO` 4,5 / 3 từ, so với
  `DUP_MIN` 2,0 / 2 từ). Ảnh đang ở cảnh cũng được chấm. Đường "cắt chỗ lặp"
  chỉ đụng bản sao.

**Kho chú thích `_src_alt.json`**: ghi ở `paste_url()`, `article_import()`,
`run_src_dl_job()`; client phải gửi khoá `alt`. Không nhét chú thích vào tên
file. File bị xoá thì bỏ khỏi kho.

**Bộ tìm kiếm**: DuckDuckGo `i.js`/`v.js` (token `vqd`, `VQD_CACHE` 240s) là
đường chính; Google Custom Search nếu có khoá `~/.google_cse`. Endpoint text
`html.duckduckgo.com` hay bị chặn — chỉ gọi khi media rỗng. **Đã thử và bỏ**:
Google News RSS, scrape `google.com/search`, Bing (đều ra 0 kết quả dùng được).

**Xếp hạng `rank_media()`**: trùng từ với câu tìm là tín hiệu chính; ngày chỉ
tin được với video (`published`). `discovery_date` của ảnh **không** dùng để
lọc (ngược dấu) — chỉ hạ điểm, và ô có năm thì hiện huy hiệu đỏ.

### Nút Google — extension `google-source-ext/`

Mở hai tab Google (`udm=2` ảnh, `udm=7` video) trong trình duyệt của người dùng;
`content.js` bóc → `background.js` POST `/api/ext-results`.

- Trình duyệt máy này là **Cốc Cốc** (`coccoc://extensions`). Sửa extension xong
  phải bấm làm mới trên thẻ tiện ích; `launchctl kickstart` không đụng tới nó.
- Extension chỉ chạy trên origin khai trong `content_scripts` (`127.0.0.1`,
  `localhost`, `webui.lulami.vn`); `extWhy()` giữ cùng danh sách.
- Google vứt tham số query lạ → dùng `#hash` để đánh dấu tab bóc.
- Ảnh: neo `div[data-attrid="images universal"][data-docid]`; URL gốc nằm trong
  JSON inline sau `data-docid` (cặp thứ hai), chặn khoảng cách > 1200 ký tự.
- Video: neo `<h3>` rồi trèo lên tổ tiên có thumbnail thật; thumbnail là `data:`
  URI, trần `EXT_THUMB_MAX` = 96 KB.
- Gộp kết quả hai tab ở **server** (`ext_results()` chỉ thay khoá có trong gói);
  trạng thái `partial`, quá `EXT_GRACE` = 25s coi là xong.
- `extReady()` đọc `data-mtk-ext` trên `<html>`, **không** hỏi server
  (`EXT_LAST_SEEN` mất sau mỗi lần restart).

## Bộ nhận diện mặc định — `Gear1news`

`HOOK_BO` (mẫu hook duy nhất chào ra UI) và `DEFAULT_BO` (vạch nguồn) trong
`webui.py` quyết định cho cả ba đường. Bàn dựng đọc khoá `default` của
`nguon_status()`. Plan cũ mang id khác thì `split_tpl()` kéo về bộ mới.
Test: `test_brand_default.py`. Số đo bộ: `../webui/overlays.md`.

## Cảnh mở đầu — `automation_open_shot()`

Đẩy cảnh đầu lên sát mép trên và phóng sao cho mép dưới rơi vào **giữa dải
gradient** của hook (alpha 50%). Số đo dải lấy từ `spec.json` (`hook.gradient`,
Gear1news = `851 → 1342`). 16:9 → `scale` 180,5% · 3:2 → 152,3% · 4:3 → 135,4%.

- Áp cho cả video (`motion: "still"` nằm trong `USES_FIT`); không đổi `motion`
  của video.
- `pan_*` bỏ qua `align`/`scale` → đổi cảnh đầu sang kiểu dùng letterbox.
- Chạy **sau** `video_blocks()`.
- Ảnh quá nhỏ (vượt `MAX_UPSCALE`) và ảnh dọc/gần vuông (`OPEN_LANDSCAPE` = 1.2)
  thì để yên.

## Vòng tìm thứ hai theo từng ô đỏ — bước 4

`red_scene_claims()` → `scene_sources()` → ghim `_src_pin.json` → ghép lại.
Chi tiết: [`sources-editing.md`](sources-editing.md).

- `scene_claims` và `scenes` phải khớp chỉ số (lệch là ghim sai cảnh).
- Chỉ chạy khi còn ô đỏ.
- Ô còn đỏ sau vòng này mang `strict_visual: True` và bước 5 **không lấp**
  (chỉ khi `IREL.available()`).

## Video vào timeline — vai trò A / B / C / D

`files/automation/video_planner.py` + `video_blocks()` / `video_facts()` trong
`webui.py`. Phân tích video trước, gán vai trò, rồi timeline nhường chỗ.

| | là gì | ở đâu | tiếng |
|---|---|---|---|
| **A** | cảnh giữ chân | trước lời đọc | thật — voice lùi lại `at = voice_at` |
| **B** | tư liệu minh hoạ | trong lúc đọc | tắt (−60 dB) |
| **C** | cần cả xem lẫn nghe (phỏng vấn) | sau khi đọc | thật |
| **D** | ảnh | phần còn lại | — |

Log in ra công thức, ví dụ `cong thuc: A D D B B D D C`.

- **Thứ tự nguồn** (`own_of` trong `plan_blocks()`, đọc `_from_article.json`):
  media của bài trước; clip ngoài **chỉ** được làm B; ảnh ngoài lấp ô đỏ còn lại.
- **Ai quyết định**: `media_segment_cache()` mô tả từng đoạn bằng vision
  (`_media/<sha>.json`, cần `want["smart_match"] = True`) →
  `video_planner.analyze_roles()`. Đường lui: A ← mật độ cắt cao nhất
  (`action()`), C ← có tiếng nói (`VU.has_speech`), B ← còn lại, đặt theo
  `claim_hits()` từng cảnh.
- **Bỏ thẳng**: ngắn hơn `VIDEO_MIN_USE` = 5s; file GIF (kể cả `.gif.mp4`).
  Dài hơn 5s mà ngắn hơn cảnh thì `split_one()` chẻ cảnh (phần dư ≥
  `SPLIT_MIN_REST` = 2,4s) và **nhân đôi `scene_claims` tại điểm cắt**.
- **Clip ngoài phải quay đúng chủ đề** — `clip_windows()`: quét một khung mỗi
  `CLIP_PROBE_STEP` = 15s (tối đa 10), lấy dải liên tiếp đạt `CLIP_REL_MIN` = 45
  dài nhất; mọi đường cắt kẹp qua `clamp_window()`. Không dải nào đạt
  `CLIP_WINDOW_MIN` = 8s thì loại. Khung `None` không phá dải.
- B xếp theo `(có segments, điểm bám bài)` — video của bài đi trước clip tải về.
- `MID_MAX_SHARE` = 0.45: một clip phủ tối đa 45% **toàn bộ** khoảng voice.
- Bước 7 chạy cuối: A/C thêm hai đầu, B thay tại chỗ 1-1 — không lệch chỉ số.
- Vai trò so **nguyên chữ** (`"bo"` không phải `"B"`).
- `HOOK_MIN` 3s / `TAIL_MIN` 4s.

**Bất biến**: `in + dur ≤ độ dài file` cho mọi cảnh video (helper kiểm trong
mọi bài của `test_video_planner.py` và `VideoStepTest`). Video bị loại luôn kèm
lý do trong `stat["video_skipped"]` và log.

## Telegram

Hermes telebot là đường duy nhất, sống ngoài repo, chỉ gọi
`bin/make-tiktok-api build-url` / `job <id>`. Luật: `AGENTS.md` mục 1 và 2.0.
