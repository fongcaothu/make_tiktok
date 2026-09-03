# Auto Make Video — quy tắc vận hành

Dự án dựng video tin tức dọc 1080×1920, chạy local bằng Python chuẩn và ffmpeg.
Trong project này luôn trả lời người dùng bằng tiếng Việt.

## 1. Telegram — nhận link là chạy, không có cổng duyệt

*(đổi 2026-09-03. Trước đó mục này bắt Hermes nghiên cứu tin, chấm điểm, gửi đề
xuất và đợi người dùng gõ “duyệt”. Người dùng bỏ hẳn cổng đó: gửi link tức là
đã quyết định, hỏi lại một lần nữa chỉ làm chậm.)*

- Người dùng gửi link → Hermes nhắn **một câu ngắn** báo đã nhận và sẽ chạy,
  rồi gọi pipeline ngay. Không tóm tắt bài, không chấm điểm, không đề xuất góc
  triển khai, không hỏi xác nhận.
- Chỉ hỏi lại khi tin nhắn **không có link**, hoặc nhiều link mà không rõ làm
  cái nào.
- Nhận cả ba loại link — bài báo, Facebook, và video đối thủ (TikTok/YouTube) —
  và chỉ giao qua cầu nối độc lập:

```bash
/Users/m/Desktop/automakevideo/bin/make-tiktok-api build-url "<URL>"
```

- Đây đúng là pipeline mà công tắc **Tự động tạo video** trên Web UI chạy
  (`/api/automation/import-url`). Không có pipeline riêng cho Telegram.

- Chỉ kiểm tra bằng các lệnh `status`, `projects`, `jobs` hoặc `job <id>` của
  cùng cầu nối. Không gọi endpoint automation trực tiếp.
- Job `done` thì khoá `video` là đường dẫn MP4 — **gửi file đó cho người dùng là
  hết việc**. Không kiểm tra lại video, không chạy QA, không đối chiếu audit,
  không báo cáo số đo. Người dùng tự xem.
- Không tự động đăng TikTok. Pipeline chỉ tạo file video.

## 2. Sửa code và bảo mật

### 2.0 Hermes telebot — telebot DUY NHẤT, và KHÔNG được sửa code (khoá)

*(chốt 2026-09-03)* Không còn bot Telegram nào khác. `telegram_bot.py` và
`telegram_worker.py` đã bị xoá khỏi repo, LaunchAgent `com.make_tiktok.telegram`
đã gỡ và `disable`. Thêm lại một bot Telegram thứ hai là vi phạm mục này: hai
bot cùng long-poll một token thì Telegram trả 409 cho bên đến sau, và đó là
đúng thứ đã làm bot cũ chết âm thầm.

**Skill của Hermes nằm TRONG repository** *(chuyển 2026-09-03)*:
`.agents/skills/tu-dong-tao-video-tin/`. Trước đó nó sống ở
`~/.hermes/skills/make-tiktok-news-supervisor/` — ngoài git, không ai review,
và Hermes đã sửa nó 4 lần. Bản đó đã xoá. Nối lại trên một máy mới:

```bash
hermes skills trust /Users/m/Desktop/automakevideo
ln -s /Users/m/Desktop/automakevideo/.agents/skills/tu-dong-tao-video-tin \
      ~/.hermes/skills/tu-dong-tao-video-tin
```

`trust` cho skill chạy khi phiên mở trong repo; symlink cho nó chạy ở **mọi**
phiên, kể cả Telegram. Sửa skill = sửa file trong repo, qua một phiên làm việc
code — Hermes bị cấm tự sửa.

Hermes telebot chỉ có đúng ba việc, ngoài ra không được đụng vào gì khác:

1. Nhận link (báo / Facebook / video đối thủ) rồi chạy pipeline **Tự động tạo
   video** của hệ thống qua cầu nối ở mục 1 — chạy ngay, không hỏi lại.
2. Kiểm tra tiến trình bằng `status`, `projects`, `jobs`, `job <id>`.
3. Gửi file MP4 (khoá `video`) về Telegram. Hết nhiệm vụ ở đó.

Cấm Hermes telebot:

- sửa, thêm, xoá bất kỳ file nào trong repository — kể cả file test, tài liệu
  hay cấu hình;
- chạy `git commit` / `git push` / đổi nhánh;
- restart hay cấu hình lại `webui`, LaunchAgent, extension;
- gọi thẳng endpoint automation thay cho cầu nối ở mục 1;
- chạy QA sau render hoặc bình luận về chất lượng video — video xong là gửi.

Cần sửa code thì báo lại cho người dùng, người dùng sẽ mở một phiên làm việc
riêng. Hermes **không** tự chạy pipeline riêng: nó đi đúng một cửa
`/api/automation/import-url`, cùng cửa mà công tắc "Tự động tạo video" trên
Web UI dùng — một chỗ sửa, cả hai bên cùng đổi.

### 2.1 Phiên làm việc code

- Chỉ sửa trong repository `/Users/m/Desktop/automakevideo` khi người dùng yêu
  cầu rõ ràng.
- Sau khi sửa phải kiểm tra diff rồi chạy test phù hợp. Chỉ restart `webui` khi
  thay đổi thực sự cần restart.
- Không đọc, in, sao chép hoặc đưa credential, token, API key vào log hay câu
  trả lời. Không commit, push hoặc publish nếu chưa được yêu cầu.

## 3. Chạy dự án

```bash
python3 files/web/webui.py --port 8799
python3 files/engine/make_tiktok.py "<folder>" --plan "<plan.json>" --out "<outdir>"
```

- WebUI mặc định ở `http://127.0.0.1:8799`; không dùng cổng 8765.
- Thư mục dùng chung: `Nhacnen/`; template nằm trong `templates/`.
- `files/web/webui.py`: server và UI; `files/engine/make_tiktok.py`: engine render;
  `files/ingest/article.py`: parser bài báo; `files/engine/tpl_render.py`: Hook/Nguồn;
  `files/engine/text_render.py`: thẻ chữ.
- Bắt buộc: Python 3, ffmpeg/ffprobe, Pillow trong
  `.vieneu-v3-turbo/src/.venv/bin/python`, VieNeu-TTS v3 Turbo.
- Tùy chọn: yt-dlp cho link video/nhạc; Gemini cho viết lại bài; OpenAI cho
  transcription/vision video Facebook ít caption.

## 4. Project và `_plan.json`

- Project hợp lệ phải có `_plan.json` với bốn khóa đầu file:

```json
{"app":"make_tiktok","project_id":"<uuid hex>","version":1,"created_at":"<ISO-8601>","scenes":[]}
```

- `app` phải là `make_tiktok`; `project_id` phải parse được bằng UUID.
- Folder không có project identity không được load/lưu timeline qua WebUI API.
- Không tạo project lồng project. Local project mới dùng folder cha người dùng
  chọn; public Cloudflare (`X-Public-WebUI: 1`) luôn tạo trong `~/Desktop`.
- `/api/ls` chỉ đánh dấu project hợp lệ; không hiện các thư mục nội bộ bắt đầu
  bằng `_` như `_broll`, `_text`, backup.
- Đổi folder phải flush/autosave project cũ, dừng preview, xóa state cũ và loại
  response đến trễ. Folder thường chỉ browse; project hợp lệ mới mở timeline.
- `_plan.json` tự lưu sau chỉnh sửa; đóng tab phải cố gắng flush lần cuối.

## 5. Timeline hiện hành

- Layer theo thứ tự: Hook, Chữ, B-roll, Cảnh chính, Nền, Giọng, Nhạc.
- Không thêm ô nhập thời gian ở inspector. `at` và `dur` sửa trực tiếp trên
  timeline; tổng video luôn theo layer dài nhất.
- `FIT_MIN = 40s`, giới hạn zoom nhìn thấy `ZOOM_SPAN = 20s`; track tối thiểu
  rộng hết khung nhìn và scrollbar ngang bị ẩn nhưng vẫn cuộn được.
- Kéo clip đổi `at`; kéo hai đầu đổi `dur`; clip audio/video còn cập nhật `in`.
  Kéo ranh giới giữa cảnh giữ nguyên tổng; kéo cuối track Cảnh chính làm tổng
  dài ra.
- Cảnh video không vượt độ dài file nếu không có chủ đích lặp nguồn; mọi đường
  thay đổi `dur` và `in` phải giữ giới hạn file. Cảnh chính được phép rỗng; vùng
  rỗng render nền hoặc đen, không tự hồi sinh cảnh cũ.
- Trong một lane/line không được chồng clip. Lane của B-roll, Chữ, Giọng và
  Nhạc được tự mở khi cần và tự compact khi rỗng. Mảng overlay phải sắp theo
  `(lane, at)` cả ở UI lẫn engine.
- Bấm clip để chọn; Ctrl/⌘-click để chọn nhiều; kéo vùng trống để quét chọn;
  bấm vùng trống để bỏ chọn. Delete/Backspace xóa clip; Ctrl/⌘-C/V sao chép cả
  clip; Ctrl/⌘-Z hoàn tác. Chọn nhiều phải áp dụng cho cắt, xóa và dán thuộc tính.
- Dấu `✕` nằm trên clip đang chọn; nhãn track dùng để thêm/đổi nguồn. Nháy đúp
  clip để cắt tại playhead. Ba nút cắt dùng chung cho Cảnh, B-roll, Chữ, Giọng
  và Nhạc; điểm cắt phải cách hai đầu tối thiểu `MIN_SEG`.
- Thước Thời gian là nơi duy nhất để tua playhead. Vùng trống của track chỉ
  dùng chọn, không tự tua.
- Phím tắt chỉ hoạt động khi chuột ở `#p-deck`, không khi đang nhập text hoặc
  có popup. Space phát/dừng; Del/Backspace xóa; mũi tên dịch B-roll/Chữ.
- Chọn B-roll/Chữ trên preview để kéo vị trí; kéo góc để scale B-roll; lưu thay
  đổi vị trí/scale mà không dựng lại toàn bộ timeline.

## 6. Media, Hook/Nguồn và âm thanh

- `collect()` chỉ quét file trực tiếp trong folder nguồn. Tiền tố: `hook*`,
  `nguon*`, `bg*`, `voice*`, `music*`; file còn lại là source. Output phải có
  `_tiktok` trong tên để không bị nhận lại làm source.
- Hook và Nguồn là PNG alpha sinh bằng `tpl_render.py`, ghi ngay khi tạo/đổi
  chữ hoặc template. Xóa Hook phải xóa PNG và ghi `hook: null`.
- B-roll lưu trong `<project>/_broll/`; thẻ Chữ trong `<project>/_text/`.
  Ảnh nguồn có thể đổi vai trò với B-roll; video không được làm B-roll.
- Preview phải khớp render: nền đứng yên, source chuyển động; overlay dùng cùng
  công thức vị trí/opacity ở UI và engine. Audio tạo một thẻ `<audio>` cho mỗi
  clip đang hoạt động; playhead là đồng hồ gốc.
- Nguồn voice duy nhất là VieNeu v3 Turbo local. Lệnh tổng hợp dùng
  `files/engine/vieneu_tts.py` bằng Python trong `.vieneu-v3-turbo/`; giữ model offline
  với `HF_HOME`, `HF_HUB_OFFLINE=1`, `XDG_CACHE_HOME` trong project.
- Chỉ một job VieNeu chạy mỗi lúc (`VIENEU_CPU`). Job TTS trùng folder đang
  queued/running phải được join thay vì tạo job mới. Tốc độ dẫn xuất từ
  `_voice_backup/_source.wav`, không xử lý chồng lên `voice.wav` hiện tại.
- Profile voice phải có tiền tố `vieneu:`. Không đoán thời lượng đọc; popup chỉ
  hiển thị số ký tự. Preview và replace là hai mode riêng; đổi text/profile/
  speed phải hủy preview, còn volume chỉ đổi mức phát và lưu `voice_db`.
- Giọng chuẩn hóa về `-16 LUFS`; nhạc ducking khi có voice. Không trộn hình và
  tiếng trong cùng một filter graph; audio mix riêng trước khi ghép video.

## 7. Nhập và biên tập bài báo

- Việc nhập bài từ Telegram đi qua cầu nối approval ở mục 1.
- Parser giữ tiêu đề, nguồn, nội dung, ảnh có provenance và loại quảng cáo,
  avatar, ảnh lỗi, boilerplate. Không dùng nội dung bài gốc làm lời đọc cuối
  nếu chưa được viết lại phù hợp.
- Gemini là luồng **AI viết lại**. Output rỗng, bị cắt hoặc làm sai cụm số quan
  trọng phải thành lỗi; không tự rơi về bản bài gốc để đọc.
  Chỗ thi hành: `automation_rewrite()` trong `webui.py` — nó **ném lỗi**, và
  `run_import_url_job()` dừng ngay khi chưa cấu hình AI. Cả ba đường (bàn
  dựng, tự động, Telegram) đều đi qua đó. Lệnh gọi phải nằm **trước**
  `new_project()`: đã có lần lỗi rewrite bay ra khi folder đã tạo và
  `don_job()` xoá sạch cả ảnh lẫn giọng đã dựng (log bot 2026-08-29).
- Nội dung cuối trong textarea, profile và tốc độ phải được lưu để lần sau mở
  lại đúng trạng thái. Không lưu API key vào project.

## 8. Visual planning

Visual planner phải:

- tìm source theo từng entity/claim, giữ provenance và ưu tiên bài gốc, nguồn
  chính thức hoặc báo chí xác minh;
- loại byte/perceptual duplicate, dùng `visual_family`/hash để chống lặp ảnh;
- tránh cùng visual family ở hai cảnh liền nhau nếu còn source khác;
- cảnh đầu dùng hero phù hợp, full-bleed, `motion=pan_lr`, `scale=100`,
  `align=center`;
- ghi `_visual_manifest.json`, `_visual_storyboard.json`, `_visual_audit.json`;
  asset không đủ bằng chứng phải đánh dấu `NEEDS_REVIEW`/`NEEDS_SOURCE`, không
  tự gọi là direct match.

**Hermes KHÔNG chạy QA** *(bỏ 2026-09-03)*: video render xong là gửi cho người
dùng, không kiểm lại, không đối chiếu audit, không báo số đo.

QA vẫn còn nhưng là việc của **phiên làm việc code** (Claude Code) khi đang sửa
engine hoặc điều tra một bản render hỏng:

```bash
python3 .claude/skills/tiktok-news-video/scripts/check_video.py "<file.mp4>"
```

Test trên thư mục tạm trong project; không dùng folder người dùng để thử vì
WebUI autosave thay đổi vào `_plan.json`.

## 9. Cấu trúc file nguồn

- `_plan.json`: timeline và metadata project.
- `_voice_timeline.json`: mốc câu của voice.
- `_hints.json`: gợi ý biên tập và trạng thái duyệt.
- `_broll/`, `_text/`: asset overlay.
- `_bg_backup/`, `_music_backup/`, `_voice_backup/`: backup theo vòng đời nguồn.
- Video xuất phải nằm ngoài các thư mục nội bộ và có `_tiktok` trong tên.
