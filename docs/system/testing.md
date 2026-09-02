# Kiểm chứng — cách đo, cách thử

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

## Kiểm chứng

Dự án này không có test tự động. Có sẵn script kiểm một file đã render:

```bash
python3 .claude/skills/tiktok-news-video/scripts/check_video.py "<file.mp4>"
```

Cách kiểm thủ công đã dùng suốt quá trình phát triển:

- **Hình**: trích frame bằng `ffmpeg -ss`, đọc pixel bằng Pillow, so với mốc đã
  biết. Đừng tin `signalstats` cho ảnh PNG.
- **Tiếng**: `silencedetect`, hoặc giải mã ra PCM rồi tính RMS theo cửa sổ.
- **Đồng bộ hình/tiếng**: đối chiếu `duration_ts` của luồng với số mẫu thật
  (số gói × 1024 ÷ sample_rate **thật** của luồng, đừng giả định 48000).
- **Web UI**: chạy JS trong trình duyệt, đo `getBoundingClientRect()` và
  `getComputedStyle()` — đừng chỉ nhìn ảnh chụp màn hình.
- **JS nhúng trong `webui.py`**: bóc phần giữa `<script>…</script>` ra một file
  rồi bắt JavaScriptCore *phân tích* nó — máy này không có `node`:
  `osascript -l JavaScript` + `new Function(src)` (parse chứ không chạy). Nhớ
  thử một lỗi cú pháp cố ý trước để chắc là bộ kiểm thật sự bắt được: đọc file
  không thấy thì `NSString` trả `nil` và `new Function(undefined)` vẫn "OK".
- **Giọng đọc**: chạy server ở một cổng riêng (`--port 8791`, **đừng** dùng
  8799 của LaunchAgent) rồi bắn `POST /api/tts-preview` — đường này ghi vào
  `~/Library/Caches/make_tiktok/tts-preview/`, **không đụng folder nào của
  người dùng**, khác hẳn `/api/tts`. Hỏi `GET /api/job?id=…` tới khi
  `status: done`, rồi `ffprobe` file trả về từ `/api/tts-preview-audio`: phải
  ra `pcm_s16le`, 48000 Hz, mono. Xong thì xoá thư mục cache vừa tạo.

  Muốn kiểm nhánh xếp hàng / huỷ giữa chừng mà không phải chờ CPU thật thì
  thay `VIENEU_PY` + `VIENEU_RUNNER` bằng một script in ra đúng hai dòng
  `tts_vieneu()` bám vào (`Loading VieNeu`, `Saved to`) rồi ghi một wav bằng
  `ffmpeg -f lavfi -i sine`. Nhớ gán `W.ENGINE = W.load_engine(...)`:
  `probe_duration()` đi qua biến đó mà biến đó chỉ được gán trong `main()`.

- **Hai bộ vẽ Pillow sau khi đổi interpreter**: `hook.ready = true` chỉ nói
  "có tìm thấy python có Pillow", **không** nói là vẽ được. Phải render thật —
  `GET /api/hook-preview?text=…&template=khongsocho:` và
  `GET /api/text-preview?j=<style>` — rồi kiểm magic PNG, kích thước
  1080×1920, và **số pixel có alpha > 0** (ảnh trong suốt hoàn toàn vẫn là một
  PNG hợp lệ). Đo được sau khi chuyển sang Pillow 11.3.0 của venv VieNeu: hook
  43.6% pixel có alpha, thẻ chữ 1.0%, dấu tiếng Việt nguyên vẹn.

Khi test, **đừng đụng vào thư mục của người dùng** — không chỉ render mà **mọi
thao tác trên bàn dựng** đều ghi đè `_plan.json` (xem mục tự động lưu ở trên),
nên thêm một thẻ chữ để thử cũng đã sửa dự án của họ. Tạo thư mục tạm trong
project rồi xóa sau; buộc phải thử trên folder thật thì sao lưu `_plan.json` ra
chỗ khác trước và chép lại ngay sau khi xong.
