---
name: tiktok-news-video
description: Dựng và sửa video tin tức dọc 1080×1920 bằng công cụ make_tiktok trong dự án này (files/engine/make_tiktok.py + files/web/webui.py). Dùng skill này bất cứ khi nào người dùng nhắc tới việc tạo/render clip từ một folder nguồn, chỉnh timeline, ảnh hook, lớp nguồn, ảnh nền, giọng đọc, nhạc nền, hoặc báo lỗi về video xuất ra (tiếng bật tắt, lệch tiếng, nền blur, cảnh đứng im, render treo) — kể cả khi họ không gọi tên công cụ. Cũng dùng khi cần sửa code trong files/<vai-tro>/*.py hoặc kiểm chứng một file mp4 đã render.
---

# Dựng video tin tức bằng make_tiktok

Công cụ này ghép một thư mục nguồn thành video dọc 1080×1920: ảnh/video làm
cảnh, giọng đọc, nhạc nền, cộng hai lớp phủ thương hiệu (thẻ hook đầu video,
vạch nguồn tin chạy suốt). Có web UI dạng bàn dựng với timeline nhiều layer.

Đọc `CLAUDE.md` ở gốc dự án trước — nó có quy ước tên file, cấu trúc, và danh
sách những lỗi đã mắc phải. Skill này bổ sung phần *quy trình* và *cách kiểm
chứng*.

## Ba đường vào việc

**Người dùng muốn dựng một video** → mở web UI, đừng dựng bằng CLI. Web UI giữ
timeline trong `_plan.json`, sinh ảnh hook/nguồn, và gọi lại chính engine.

```bash
python3 files/web/webui.py --port 8799
```

**Người dùng báo lỗi về video đã xuất** → chạy bộ kiểm trước khi đoán:

```bash
python3 .claude/skills/tiktok-news-video/scripts/check_video.py "<file.mp4>"
```

Nó bắt bốn loại lỗi đã từng xảy ra thật: số mẫu tiếng lệch độ dài khai báo, gói
tiếng bị dồn, đứt tiếng giữa chừng hoặc tiếng ngắn hơn hình, và biên độ âm lượng
dao động bất thường. Ra mã thoát 1 nếu có vấn đề. Chạy nó xong mới biết nên đào
hướng nào.

**Người dùng muốn sửa tính năng** → đọc `references/ffmpeg-notes.md` trước khi
động vào đồ thị lọc. Phần lớn bug trong dự án này không nằm ở logic Python mà ở
cách ffmpeg lập lịch.

## Thứ tự chồng lớp

Nắm cái này thì hiểu được phần lớn code:

```
vạch nguồn      phủ suốt video, trên cùng
thẻ hook        vài giây đầu, mờ dần rồi tắt
ảnh/video       cảnh, có chuyển động Ken Burns
ảnh nền         đứng yên, thay cho viền blur mặc định
```

Timeline trong web UI xếp đúng thứ tự đó từ trên xuống.

Hai lớp phủ là PNG có alpha, sinh bởi `files/engine/tpl_render.py` theo số đo trong
`templates/<bộ>/spec.json`. Sửa thiết kế thì sửa JSON, không sửa code.

## Kiểm chứng — đừng tin mắt thường

Dự án này không có test tự động, và vài lần tôi đã kết luận sai vì dùng nhầm
công cụ đo. Ba quy tắc:

**Ảnh: trích frame rồi đọc pixel.** `signalstats` cho ảnh PNG trả về `YAVG` vô
nghĩa — từng làm tôi kết luận "hook không hiện" trong khi nó hiện rõ.

```bash
ffmpeg -ss 3.5 -i out.mp4 -frames:v 1 f.png
# rồi đọc pixel bằng Pillow tại toạ độ đã biết
```

**Tiếng: chỉ tin `silencedetect` và `atrim` trong đồ thị lọc.**
`ffmpeg -ss T -i file -af volumedetect` báo im lặng giả. Trích ra WAV bị lệch 3
giây vì độ trễ của `loudnorm`.

**Đồng bộ hình/tiếng: so số mẫu thật với độ dài khai báo.** Container có thể
khai 27.41s trong khi media chứa 36.52s — trình phát nào cũng sai, mỗi cái sai
một kiểu. `check_video.py` làm sẵn phép này.

Với web UI thì đo `getBoundingClientRect()` và `getComputedStyle()` bằng
JavaScript trong trình duyệt. Ảnh chụp màn hình không đủ để khẳng định hai phần
tử có đè lên nhau hay không.

## Khi test, đừng render vào thư mục của người dùng

Mỗi lần render ghi đè `_plan.json`. Tôi đã làm hỏng timeline của người dùng hai
lần vì quên. Tạo thư mục tạm trong dự án, chép vài file nguồn vào, render ở đó,
rồi xoá.

Nếu buộc phải chạy trên thư mục thật, sao lưu `_plan.json` trước và khôi phục
sau — nhưng nhớ là plan có thể đã thay đổi do chính người dùng, nên đối chiếu
nội dung chứ đừng ghi đè mù.

## Tài liệu kèm theo

- `references/ffmpeg-notes.md` — chi tiết các bẫy trong đồ thị lọc và cách né.
  Đọc trước khi sửa `mix_and_export()` hoặc `build_clip()`.
- `scripts/check_video.py` — kiểm một file mp4 đã render.
