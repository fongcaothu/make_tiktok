# Engine và preview — những chỗ đã sai, đừng lặp lại

Mỗi dòng là một lỗi đã mất nhiều giờ để tìm. Số liệu đo đầy đủ:
`.claude/skills/tiktok-news-video/references/ffmpeg-notes.md`.

## ffmpeg

- **Không trộn hình và tiếng trong một `-filter_complex`** — nhánh tiếng chạy
  vượt rồi bị dồn, lệch tới 6,9 dB. `mix_and_export()` chạy hai lượt: tiếng ra
  WAV trước, rồi ghép hình.
- **Input ảnh phủ kéo tới `at + dur`, không tới hết video** (`img_input()`).
  Không khoá chết vì `until` ≥ giây cuối `enable=` và mọi `overlay` khai
  `eof_action=repeat:repeatlast=1` (hằng `EOFR`). Vẫn phải là **chuỗi** frame,
  không phải một khung tĩnh (không thì `fade` không mờ dần) — trừ vạch nguồn.
- **`zoompan`**: ảnh tĩnh `d=n`, video phải `d=1` (không thì đứng hình).
- Cắt tiếng bằng `-ss` ở input, không `atrim=start=` trong đồ thị lọc.
- `sidechaincompress`: phải `apad` nhánh sidechain, không thì nhạc tắt khi giọng
  hết.
- Không `loudnorm` cho nhạc nền (gain động, nhạc nhảy) — dùng
  `integrated_lufs()` đo một lần rồi nhân hệ số cố định.
- Đo âm lượng chỉ tin `silencedetect` và `atrim` trong đồ thị lọc
  (`-ss … volumedetect` báo im lặng giả).
- Đừng thoát dấu phẩy trong `overlay=x='...'` — đã trong nháy đơn.

## Server

- **Trả lời POST mà bỏ dở body làm hỏng request KẾ TIẾP** (keep-alive lệch
  khung → trang HTML 400/501, JS báo `Unexpected token '<'`). `do_POST` chỉ là
  lớp bọc: `_Counted` đếm byte đã đọc, xong `post_route()` thì nuốt phần thừa;
  quá `DRAIN_MAX` (8 MB) thì đóng kết nối.
- **`api()` bên JS không gọi thẳng `r.json()`**: đọc `r.text()` rồi
  `JSON.parse`, hỏng thì báo mã HTTP. Thử lại **một lần, chỉ GET**.

## Timeline

- Cột nhãn track kẹp đủ `max-width:var(--labw)` + `min-width:0` +
  `overflow:hidden` (`flex-basis` một mình để nhãn dài nở ra → layer lệch x).
  `--labw` 180px desktop.
- `syncLabW()` chạy trong `drawAll()`, không chỉ `redrawTracks()`.
- Playhead: `translateY(scrollTop)` khi cuộn dọc; **ẩn** khi rơi vào vùng cột
  nhãn — `syncPh()` lo cả ba.
- Không sửa mảng trong lúc kéo: chốt toạ độ lúc bấm, thả mới `splice`.
- Thẻ `<audio>` nằm ngoài phần HTML bị vẽ lại. Playhead là đồng hồ gốc,
  `<audio>` bám theo.
- Sóng giọng là cửa sổ: bề ngang ảnh `= nguồn/clip`, đẩy trái `= −điểm cắt/clip`.

## Preview phải khớp render

- `zoompan(z, x=(iw−iw/z)·p)` ≡ CSS `transform: scale(z)` +
  `transform-origin: p%`. Sửa engine thì sửa cả `paintStage()`/`paintDeck()`.
- Nền đứng im: `zoompan` chạy trên ô source (`fit_size()`); `#pvbg` nằm
  **ngoài** `#pvzoom`.
- Hiệu ứng b-roll/chữ viết hai lần (`ov_expr()` + `OV_FX` + `OV_EASE` trong
  engine, `ovAt()` + `OV_FX` + `OV_EASE` trong `app.js`): độ mờ tuyến tính, vị
  trí theo đường cong × `k`. Cách kiểm: [`../webui/overlays.md`](../webui/overlays.md).
- Đo trong khung xem thử bằng `offsetWidth`/`offsetHeight`, không
  `getBoundingClientRect()` (đã nhân zoom). Tỉ lệ giữa hai số cùng đo bằng rect
  thì vẫn đúng.
- Đo lớp phủ trên `#pvov`, không `#stage` (viền 1px).
- Đừng duyệt `#pvov.children` — giữ mảng `ovEls`.
- Chiều cao khung chọn b-roll đo từ thẻ ảnh, không từ `naturalWidth` (= 0 khi
  chưa tải); đo không ra thì xoá cache.
- Khung chọn đổi loại clip thì dựng lại ruột (so `ui._kind` với `SELKIND`).
- Đo màu trên frame nén thì lấy màu thật ở tâm vùng (`#22aa66` → `(31,168,98)`).
