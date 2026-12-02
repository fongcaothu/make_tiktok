# Kiểm chứng — cách đo, cách thử

```bash
for t in files/tests/test_*.py; do python3 "$t"; done
node files/tests/test_timeline_frontend.cjs
python3 .claude/skills/tiktok-news-video/scripts/check_video.py "<file.mp4>"
```

**Đừng đụng thư mục của người dùng** — mọi thao tác trên bàn dựng ghi đè
`_plan.json`. Tạo thư mục tạm rồi xoá; buộc phải thử trên folder thật thì sao
lưu `_plan.json` trước và chép lại ngay sau.

## Đo thủ công

- **Hình**: trích frame bằng `ffmpeg -ss`, đọc pixel bằng Pillow, so mốc đã
  biết. Đừng tin `signalstats` cho PNG.
- **Tiếng**: `silencedetect`, hoặc giải mã PCM rồi tính RMS theo cửa sổ.
- **Đồng bộ hình/tiếng**: so `duration_ts` với số mẫu thật (số gói × 1024 ÷
  sample_rate **thật** của luồng, đừng giả định 48000).
- **Web UI**: chạy JS trong trình duyệt, đo `getBoundingClientRect()` /
  `getComputedStyle()` — đừng chỉ nhìn ảnh chụp.
- **Giọng đọc**: server ở cổng riêng (`--port 8791`), bắn
  `POST /api/tts-preview` (ghi vào `~/Library/Caches/make_tiktok/tts-preview/`,
  không đụng folder người dùng), hỏi `GET /api/job?id=…` tới `done`, `ffprobe`
  file từ `/api/tts-preview-audio`: phải `pcm_s16le`, 48000 Hz, mono. Xong xoá
  cache. Thử xếp hàng/huỷ mà không chờ CPU: thay `VIENEU_PY` + `VIENEU_RUNNER`
  bằng script in hai dòng `Loading VieNeu`, `Saved to` rồi ghi wav `lavfi sine`;
  nhớ gán `W.ENGINE = W.load_engine(...)`.
- **Bộ vẽ Pillow**: `hook.ready = true` chỉ nói "tìm thấy python có Pillow".
  Render thật `GET /api/hook-preview?text=…&template=Gear1news:` và
  `GET /api/text-preview?j=<style>`, kiểm magic PNG, 1080×1920, và **số pixel
  alpha > 0** (PNG trong suốt hoàn toàn vẫn hợp lệ).
