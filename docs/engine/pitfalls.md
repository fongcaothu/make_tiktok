# Engine — những chỗ đã sai, đừng lặp lại

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

## Những chỗ đã sai và lý do — đừng lặp lại

Đây là phần đắt nhất của tài liệu này. Mỗi dòng là một lỗi đã mất nhiều giờ để
tìm ra. Chi tiết đầy đủ kèm số liệu đo:
`.claude/skills/tiktok-news-video/references/ffmpeg-notes.md`

### ffmpeg

- **Không trộn hình và tiếng trong một `-filter_complex`.** ffmpeg lập lịch hai
  nhánh độc lập; nhánh tiếng chạy vượt rồi bị dồn — đo được 9.1s mẫu thừa nhồi
  vào 9ms giữa video, từ đó tiếng lệch khỏi hình tới 6.9 dB. `mix_and_export()`
  chạy **hai lượt**: trộn tiếng ra WAV trước, rồi mới ghép hình.

- **Input ảnh phủ kéo tới giây lớp phủ tắt hẳn (`at + dur`), không tới hết
  video** — `img_input()`. Luật cũ là "phải dài bằng cả video"; nó sinh ra từ
  một lần **treo cứng ở 0% CPU** (ffmpeg-notes #2) nhưng đắt hơn nhiều so với
  cái nó mua: mỗi lớp phủ là một chuỗi frame 1080×1920 RGBA phải scale +
  format + fade + overlay từng frame, nên một thẻ chữ hiện 3 giây vẫn trả tiền
  cho cả 33 giây — **đo được 3,95s cho MỘT lớp**, trên tổng 11,83s của cả lượt
  encode cuối.

  Cắt ngắn **không** làm chuỗi overlay khoá chết, vì hai điều kiện luôn giữ:
  `until` luôn ≥ giây cuối `enable=` còn bật, và mọi `overlay` đều khai
  `eof_action=repeat:repeatlast=1` (hằng `EOFR`) nên frame cuối được lặp lại,
  không nhánh nào phải đợi. Đã đo trên fixture đúng cái thế đã treo ngày xưa —
  video 20s, 4 lớp phủ nối tiếp, lớp sớm nhất tắt ở giây 3,5 — chạy sạch.

  **Vẫn phải là một CHUỖI frame, không được là một khung tĩnh.** Một khung thì
  `fade` không có gì để nội suy và lớp phủ **không mờ dần** — đo trên nền xám
  đứng yên: có chuỗi thì `255 → 126`, một khung thì đứng nguyên `253`. Ngoại lệ
  duy nhất là **vạch nguồn**: nó phủ suốt video và không có `fade` nào để mất.

- **`zoompan` với `d=n` làm đứng hình video.** `d` = số frame *xuất ra* cho mỗi
  frame *vào*. Ảnh tĩnh thì `d=n`, video phải `d=1`.

- **Cắt tiếng bằng `-ss` ở mức input**, không dùng `atrim=start=` trong đồ thị
  lọc — cái sau cắt cụt tiếng giữa chừng.

- **`sidechaincompress` tắt theo tín hiệu điều khiển.** Phải `apad` nhánh
  sidechain, nếu không nhạc tắt ngay khi giọng đọc hết.

- **Không dùng `loudnorm` cho nhạc nền.** Chạy một lượt là bộ chuẩn hoá *động*,
  gain chạy theo thời gian — đo được biên độ dao động 6 dB, nghe như nhạc nhảy.
  Thay bằng `integrated_lufs()` đo một lần rồi nhân một hệ số cố định.

- **Đo âm lượng chỉ tin `silencedetect` và `atrim` trong đồ thị lọc.**
  `ffmpeg -ss T -i file -af volumedetect` báo im lặng giả; trích ra WAV bị lệch
  3 giây (độ trễ của `loudnorm`).

### Web UI

- **Trả lời một POST mà bỏ dở body là hỏng REQUEST KẾ TIẾP, không phải request
  đó.** Keep-alive lệch khung: mấy byte body còn lại được đọc thành dòng đầu
  của request sau, Python không hiểu nên trả về một **trang HTML** 400/501 —
  và trang web nhận đúng trang đó làm kết quả cho một lời gọi `/api/…`. Triệu
  chứng là `Unexpected token '<', "<!DOCTYPE "... is not valid JSON` hiện ra ở
  chỗ lẽ ra là danh sách project trên Home, rồi lần sau bấm lại thì không còn —
  nên rất dễ tưởng là lỗi của `/api/projects`.

  Tái hiện được: POST một path không tồn tại kèm body JSON (route 404 không đọc
  body) rồi GET `/api/projects` trên **cùng một kết nối** → nhận
  `501 Unsupported method ('{"a":"b"…}GET')` kèm trang HTML.

  Vá từng route là sót: **mọi** route đều có đường trả lời sớm (thiếu yt-dlp,
  folder sai, job trùng, `tts_status()` chưa sẵn sàng, path không có). Nên
  `do_POST` giờ chỉ là lớp bọc — `_Counted` đếm số byte đã đọc, xong route thì
  nuốt nốt phần thừa; thừa quá `DRAIN_MAX` (8 MB) thì đóng kết nối chứ không
  ngồi nuốt vài trăm MB của một file vừa bị từ chối. Ruột cũ đổi tên thành
  `post_route()`. `_drain()` trong `/api/upload` giữ nguyên và không đá nhau:
  nó đọc qua đúng cái bộ đếm đó nên phần thừa còn 0.

- **`api()` bên JS không được gọi thẳng `r.json()`.** Server trả HTML thì người
  dùng chỉ nhận được `Unexpected token '<'` — câu đó không chỉ ra chỗ nào mà
  cũng không nói được phải làm gì. Đọc `r.text()` rồi tự `JSON.parse`, hỏng thì
  ném câu nói rõ mã HTTP và "server trả về một trang HTML". Kèm **thử lại đúng
  một lần, chỉ với GET**: kết nối vừa lệch khung thì Python đóng nó
  (`Connection: close`), nên lần gọi sau mở kết nối sạch. POST **không** được
  thử lại — nó có thể đã chạy xong ở server (tạo job, xoá voice) rồi mới hỏng
  ở đường về.

- **Cột nhãn track: `flex-basis` MỘT MÌNH không giữ nổi bề ngang.** Trong flex,
  `min-width` mặc định là `auto`, nên nhãn nào có nội dung rộng hơn `--labw`
  (CẢNH CHÍNH, B-ROLL) vẫn nở ra — đo được 172px ở track Cảnh chính trong khi
  các track khác 148px. Hậu quả: **mỗi layer bắt đầu ở một toạ độ x khác nhau**,
  clip của Cảnh chính lệch 24px so với thước Thời gian và so với playhead, mà
  nhìn thì chỉ thấy "timeline bị lệch" chứ không ra nguyên nhân. Phải kẹp đủ ba
  thứ: `max-width:var(--labw)` + `min-width:0` + `overflow:hidden`, rồi để tên
  layer tự cắt bằng `text-overflow`. Và `--labw` phải đủ rộng cho tên dài nhất
  cộng ba nút mắt/khoá/thu gọn — hiện là **180px**; hẹp hơn thì "CẢNH CHÍNH"
  cụt thành "CẢNH…".

- **`syncLabW()` phải chạy trong `drawAll()`, không chỉ trong `redrawTracks()`.**
  `LABW` là số JS đọc lại từ DOM; lần mở folder đầu tiên `drawAll()` không đi
  qua `redrawTracks()` nên `LABW` giữ nguyên giá trị khởi tạo. Lệch bao nhiêu
  giữa hằng số đó và `--labw` thật thì playhead lệch khỏi clip đúng bấy nhiêu
  (đo được 6px).

- **Playhead nằm trong mặt phẳng nội dung nên phải bù cả hai trục.** Cuộn dọc:
  `translateY(scrollTop)` để vạch luôn nối từ thước xuống hết phần đang nhìn.
  Cuộn ngang qua khỏi cột nhãn: `.ph` có `z-index` cao hơn cột nhãn sticky nên
  nó **vẽ đè lên tên layer** — một vạch trắng chạy dọc giữa chữ "CẢNH CHÍNH".
  Hạ `z-index` xuống dưới cột nhãn thì lại chui xuống dưới cả thước Thời gian
  (cả hàng đó là một stacking context riêng, `z-index:10`), nên cách dùng được
  là **ẩn hẳn vạch** khi nó rơi vào vùng cột nhãn — `syncPh()` lo cả ba việc.

- **Preview phải khớp render.** `zoompan(z, x=(iw−iw/z)·p)` tương đương CSS
  `transform: scale(z)` với `transform-origin: p%`. Sửa engine thì sửa cả
  `paintStage()`.

- **Ảnh nền đứng im, chỉ ảnh nguồn chuyển động.** `zoompan` chạy trên riêng ô
  của source (`fit_size()`), rồi mới dán lên nền tĩnh. Trong preview `#pvbg`
  phải nằm **ngoài** `#pvzoom`.

- **Không sửa mảng trong lúc kéo.** Kéo đổi vị trí cảnh: chốt toạ độ mốc một lần
  lúc bấm chuột, kéo chỉ vẽ vạch chỉ chỗ, thả mới `splice`.

- **Thẻ `<audio>` phải nằm ngoài phần HTML bị vẽ lại**, nếu không click bất kỳ
  đâu là nhạc tắt.

- **Playhead là đồng hồ gốc**, `<audio>` bám theo nó — không phải ngược lại.

- **Sóng giọng là cửa sổ, không phải ảnh co giãn.** Bề ngang ảnh
  `= nguồn/clip`, đẩy trái `= −điểm cắt/clip`.

- **Hiệu ứng b-roll/chữ viết hai lần, phải khớp nhau.** `ov_expr()` + `OV_FX` +
  `OV_EASE` bên `make_tiktok.py` và `ovAt()` + `OV_FX` + `OV_EASE` bên web UI là
  cùng một công thức: độ mờ **tuyến tính** (bộ lọc `fade` của ffmpeg chỉ nội suy
  tuyến tính, không có tùy chọn easing), vị trí đi theo đường cong khai trong
  `OV_FX` (`cubic` / `quint` / `back`) nhân hệ số biên độ `k`. Sửa một bên mà
  quên bên kia thì xem thử một đằng, render ra một nẻo — cách kiểm nằm ở mục
  "18 hiệu ứng" bên trên.

- **`getBoundingClientRect()` KHÔNG dùng được nữa cho những phép đo bên trong
  khung xem thử.** Khung có thể đang bị phóng to bằng Ctrl + lăn chuột
  (`transform: scale` trên `#stage`), mà rect thì đã nhân mức phóng vào rồi.
  Chỗ nào so với `PVW`/`PVH` — chiều cao b-roll trong `clipFrame()` và
  `paintOvEdit()`, kích thước gốc trong `buildOverlayEls()` — phải đọc
  `offsetWidth`/`offsetHeight`. Còn chỗ nào chỉ lấy **tỉ lệ** giữa hai số cùng
  đo bằng rect (kéo chuột: `(clientX − mốc) / rect.width`) thì vẫn đúng, vì mức
  phóng triệt tiêu ở cả tử lẫn mẫu.

- **Đo lớp phủ trên khung xem thử phải đo `#pvov`, đừng đo `#stage`.** `.stage`
  có viền 1px nên `getBoundingClientRect()` của nó rộng hơn vùng tọa độ thật
  2px — biên độ trượt lệch ~1% so với bản render.

- **Đừng duyệt `#pvov.children` để vẽ lớp phủ.** Trong đó còn khung chọn, dấu
  neo và vạch căn giữa — những thẻ không có `_clip`, duyệt trúng là văng ngay
  giữa lúc vẽ. Giữ riêng mảng `ovEls` các thẻ `<img>`.

- **Chiều cao khung chọn của b-roll phải đo từ thẻ ảnh, không tính từ
  `naturalWidth`.** Lúc ảnh chưa tải xong `naturalWidth = 0`, tính ra hộp vuông
  sai hoàn toàn — và vì kết quả bị cache nên nó giữ số sai cho tới khi bấm chỗ
  khác. Đo không ra thì xoá cache để lần sau vẽ lại.

- **Khung chọn dùng lại thì phải dựng lại cả ruột khi đổi loại clip.** B-roll
  có tay nắm góc để phóng, thẻ chữ thì không. Chỉ tạo một lần rồi tái sử dụng
  thì chọn chữ xong chọn b-roll là mất tay nắm, chiều ngược lại thì thừa một
  tay nắm không làm gì. So `ui._kind` với `SELKIND` trước khi vẽ.

- **Đo màu trên frame đã nén thì lấy màu THẬT ở tâm vùng, đừng lấy màu gốc của
  file.** `#22aa66` ra khỏi x264 thành `(31,168,98)`; để ngưỡng rộng cho khớp
  màu gốc là bắt luôn cả viền blur của cảnh, đo ra hộp cao gấp đôi và tưởng
  code sai vị trí.

- **Đừng thoát dấu phẩy trong biểu thức `overlay=x='...'`.** Cả chuỗi đã nằm
  trong nháy đơn, ffmpeg coi mọi ký tự trong đó là chữ thường; thêm `\,` lại
  thành lỗi cú pháp cho bộ tính biểu thức.

---
