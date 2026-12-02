# Auto Make Video — quy tắc vận hành

Dựng video tin tức dọc 1080×1920, chạy local bằng Python chuẩn và ffmpeg.
Luôn trả lời người dùng bằng tiếng Việt. Mục lục code + tài liệu: `CLAUDE.md`.

> Số mục được code và test trích dẫn (mục 1, 2.0, 7, 8) — đừng đánh số lại.

## 1. Telegram — nhận link là chạy

- Người dùng gửi link → nhắn **một câu ngắn** báo đã nhận, rồi gọi pipeline
  ngay. Không tóm tắt, không chấm điểm, không đề xuất, không hỏi xác nhận.
- Chỉ hỏi lại khi tin nhắn **không có link**, hoặc nhiều link mà không rõ cái nào.
- Nhận bài báo, Facebook, video đối thủ (TikTok/YouTube), và chỉ qua cầu nối:

```bash
/Users/m/Desktop/automakevideo/bin/make-tiktok-api build-url "<URL>"
```

- Đây đúng là pipeline của công tắc **Tự động tạo video** trên Web UI
  (`/api/automation/import-url`). Không có pipeline riêng cho Telegram.
- Theo dõi bằng `status`, `projects`, `jobs`, `job <id>` của cùng cầu nối.
- Job `done` → khoá `video` là đường dẫn MP4, **gửi file đó là hết việc**.
  Không kiểm lại, không QA, không báo số đo.
- Không tự động đăng TikTok.

## 2. Quyền hạn

### 2.0 Hermes telebot — bot DUY NHẤT, KHÔNG được sửa code

Không thêm bot Telegram thứ hai: hai bot long-poll cùng token thì Telegram trả
409 cho bên đến sau và bot chết âm thầm.

Skill của Hermes nằm trong repo: `.agents/skills/tu-dong-tao-video-tin/`. Nối
trên máy mới:

```bash
hermes skills trust /Users/m/Desktop/automakevideo
ln -s /Users/m/Desktop/automakevideo/.agents/skills/tu-dong-tao-video-tin \
      ~/.hermes/skills/tu-dong-tao-video-tin
```

Hermes chỉ làm ba việc: nhận link và chạy pipeline (mục 1), theo dõi job, gửi
MP4 về Telegram. Cấm Hermes:

- sửa / thêm / xoá bất kỳ file nào trong repo (kể cả test, tài liệu, cấu hình,
  và chính skill của nó);
- `git commit` / `push` / đổi nhánh;
- restart hay cấu hình lại `webui`, LaunchAgent, extension;
- gọi thẳng endpoint automation thay cho cầu nối;
- chạy QA hoặc bình luận chất lượng video.

Cần sửa code thì báo người dùng mở một phiên làm việc riêng.

### 2.1 Phiên làm việc code

- Chỉ sửa repo khi người dùng yêu cầu rõ. Sửa xong xem diff và chạy test phù hợp.
- Không đọc, in, sao chép credential / token / API key vào log hay câu trả lời.
- Không commit, push, publish nếu chưa được yêu cầu.

## 3. Chạy

Xem `CLAUDE.md` mục "Chạy". WebUI ở `http://127.0.0.1:8799`, **không dùng cổng
8765**. Nhạc nền dùng chung ở `Nhacnen/`, template ở `templates/`.

Bắt buộc: Python 3, ffmpeg/ffprobe, VieNeu-TTS v3 Turbo trong `.vieneu-v3-turbo/`.
Tuỳ chọn: yt-dlp (link video/nhạc), provider AI viết lại (Hermes / OpenAI /
Gemini), OpenAI cho transcription/vision video ít caption.

## 4. Project và `_plan.json`

- Project hợp lệ có `_plan.json` mở đầu bằng:

```json
{"app":"make_tiktok","project_id":"<uuid hex>","version":1,"created_at":"<ISO-8601>","scenes":[]}
```

- Folder không có định danh này không được load/lưu timeline qua API.
- Không tạo project lồng project. Public Cloudflare (`X-Public-WebUI: 1`) luôn
  tạo project trong `~/Desktop`.
- Đổi folder phải flush autosave project cũ, dừng preview, loại response trễ.
- Thư mục nội bộ bắt đầu bằng `_`: `_broll/`, `_text/`, `_bg_backup/`,
  `_music_backup/`, `_voice_backup/`. File phụ: `_voice_timeline.json`,
  `_hints.json`, `_visual_*.json`.

## 5. Timeline

Bảy layer theo thứ tự chồng: Hook, Chữ, B-roll, Cảnh chính, Nền, Giọng, Nhạc.
Chi tiết thao tác: `docs/webui/timeline.md`. Bất biến:

- `at` / `dur` sửa trực tiếp trên timeline, không có ô nhập thời gian; tổng
  video luôn theo layer dài nhất.
- Trong một lane không chồng clip; mảng overlay sắp theo `(lane, at)` ở cả UI
  lẫn engine.
- Cảnh video không vượt độ dài file. Cảnh chính được phép rỗng — vùng rỗng
  render nền/đen, không hồi sinh cảnh cũ.

## 6. Media và âm thanh

- `collect()` chỉ quét file trực tiếp trong folder. Tiền tố `hook*`, `nguon*`,
  `bg*`, `voice*`, `music*`; còn lại là source.
- Hook và Nguồn là PNG alpha do `tpl_render.py` vẽ; xoá Hook phải xoá PNG và
  ghi `hook: null`. B-roll nhận cả ảnh lẫn video.
- Giọng đọc duy nhất là VieNeu v3 Turbo local, chạy offline (`HF_HOME`,
  `HF_HUB_OFFLINE=1` trong project). Mỗi lúc một job VieNeu (`VIENEU_CPU`);
  job trùng folder thì join. Profile có tiền tố `vieneu:`.
- Giọng chuẩn hoá `-16 LUFS`, nhạc ducking khi có giọng.

## 7. AI viết lại bài

- Parser giữ tiêu đề, nguồn, nội dung, ảnh có provenance; loại quảng cáo,
  avatar, boilerplate.
- Output AI rỗng, bị cắt hoặc sai cụm số quan trọng phải **thành lỗi** — không
  bao giờ tự rơi về bài gốc để đọc. Chỗ thi hành: `automation_rewrite()` trong
  `webui.py`, gọi **trước** `new_project()` (lỗi bay ra sau khi đã tạo folder
  thì `don_job()` xoá sạch ảnh lẫn giọng đã dựng).
- Không lưu API key vào project.

## 8. Visual planning

- Tìm source theo từng entity/claim, giữ provenance, ưu tiên bài gốc / nguồn
  chính thức / báo chí đã xác minh.
- Chống lặp bằng hash + `visual_family`; không để cùng family ở hai cảnh liền
  nhau nếu còn source khác.
- Cảnh đầu: hero full-bleed, `motion=pan_lr`, `scale=100`, `align=center`.
- Ghi `_visual_manifest.json`, `_visual_storyboard.json`, `_visual_audit.json`.
  Asset thiếu bằng chứng đánh dấu `NEEDS_REVIEW` / `NEEDS_SOURCE`, không gọi là
  direct match.
- QA (`check_video.py`) là việc của phiên code, không phải của Hermes. Test
  trong thư mục tạm, không dùng folder của người dùng.
