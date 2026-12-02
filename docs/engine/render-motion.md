# Engine — cảnh, chuyển động, tốc độ render

## Cảnh

- Vạch giữa hai cảnh là cú đổi chỗ cắt: trái dài ra bao nhiêu phải ngắn đi bấy
  nhiêu. Mỗi bên ≥ `MIN_SEG`; cảnh đầu chỉ kéo được đầu phải; vạch cuối kéo dài
  cảnh cuối.
- **Cảnh video không dài quá file** (`maxDur()` / `capDur()`), không thì engine
  `-stream_loop` (`seek_in()`) và cảnh tự lặp. Chặn ở **cả sáu** đường:
  `setDur()`, vạch giữa, vạch cuối, "Khớp giọng đọc", ô "Cắt từ", lúc nạp plan.
  Vạch của cảnh video đã hết file làm mờ (`endmax`). Cảnh ảnh không giới hạn.
- 10 chuyển động: `still`, `zoom_in/out`, `drift_l2r/r2l/up`,
  `pan_lr/rl/ud/du`. Căn khung: giữa / trên / dưới. Nền đứng yên.

## `pan_*` chạy với mọi tỷ lệ ảnh

`pan_*` cắt kín khung rồi trượt (không letterbox). `pan_chain()`:

```
crop=w='min(iw,ih*4)':h='min(ih,iw*4)',            # PRECROP
scale={W*1.18}:{H}:force_original_aspect_ratio=increase:force_divisible_by=2,
crop={W}:{H}:x='(iw-ow)*(0.1+0.8*t/dur)':y=(ih-oh)/2
```

- `increase` bảo đảm phủ kín cả hai chiều (bản cũ `scale=-2:1920` +
  `crop=1080` chết với ảnh dọc). `PAN_OVER` = 1,18; chiều còn lại cắt giữa.
- `PRECROP` kẹp tỷ lệ trong `[1/4, 4]` (ảnh cực dẹt làm ffmpeg báo
  `Picture size invalid`).
- Ảnh ngang lia ngang ra đúng số cũ — render cũ không đổi.
- `MENUS[src]` chỉ còn nghĩa "kiểu nào **hợp**", `⚠` nghĩa là kém nét — không
  phải ràng buộc. `pan_upscale()` cùng công thức với `pan_box()`.
- Cảnh custom (Cỡ / Cắt tỷ lệ / Bo góc) dùng chung `pan_chain()` (bản cũ ép méo).

### Khung xem thử của pan

- `.pvmotion` mang đúng kích thước phủ bì `fw × fh` rồi **chỉ tịnh tiến** —
  không `scale(sx, sy)` hai trục (kéo méo ảnh), không `object-position` (đứng
  hình khi không dư chiều trượt). `panPlace()` tính kích thước, `cover` chỉ còn
  lo phần `PRECROP` / Cắt tỷ lệ.
- `panReset()` gọi ở **mọi** nhánh không pan (5 chỗ).
- `panPlace()` cần `naturalWidth`: frame đầu trả `null`, và `img.onload` /
  `vid.onloadedmetadata` phải gọi lại `paintStage(PVT)`.
- Lệch preview–engine chấp nhận được: < 0,5px trên khung 1080 (do
  `force_divisible_by=2`).

## Tốc độ render

Đo bằng cách bọc `run()` của engine và cộng thời gian theo nhóm lệnh ffmpeg —
đừng đoán. Đo trên **bài thật**, không tin số của fixture cũ.

### Chi phí bước cuối tỉ lệ với số lớp phủ KÍN KHUNG

Mô hình: ~7s sàn + ~4,4s mỗi lớp kín khung + ~0,24s mỗi lớp nhỏ (video 58s).
Nút thắt không phải encode mà là mỗi lớp kín khung phải `format=rgba`/`loop`/
`fade`/`overlay` khung 8,3 MB suốt timeline; chuỗi `overlay` gần như đơn luồng.
Lớp `bg` của preset `quote` là kín khung thật — giá của thiết kế.

### `cbox` — cắt lớp phủ trong đồ thị lọc

`content_box()` (`text_render.py`) trả `cbox` = hộp bao alpha; `ensure_texts()`
đưa vào plan; `overlay_items()` thành `crop=` **trước** `loop`.

| khoá | nghĩa |
|---|---|
| `box` | tấm PNG **chính là** cỡ này (lớp `bg`/`line` của preset) |
| `cbox` | PNG kín khung, nội dung chỉ trong vùng này |

PNG trên đĩa vẫn kín khung nên preview không đổi. Hook và vạch nguồn: `png_cbox()`
(`webui.py`) ghi `hook.cbox`, `nguon.cbox` vào `_plan.json`, engine đọc bằng
`cbox_of()`.

- **Góc cắt phải là số chẵn** (overlay trộn ở yuv420) — `cbox_of()` từ chối góc
  lẻ.
- `box` luôn có mặt, bằng `(0, 0, W, H)` khi kín khung; điều kiện dùng `cbox` là
  *`box` bằng cả khung*, không phải *không có `box`*.
- Điều kiện thêm `scale` so với cỡ **sau** khi cắt.
- Bo góc thì không cắt (`round_mask()` theo `w×h`).
- Lệch ≤ 1px ở hiệu ứng vào của thẻ chữ là chấp nhận được (làm tròn đúng hơn).

So sánh: xuất đồ thị lọc ra `-c:v ffv1` rồi dùng `psnr` tìm khung lệch — đừng
so mp4 x264, đừng bốc vài mốc tay.

### Tiến độ — `run_progress()`

Encode cuối chạy `-progress pipe:1 -nostats` (tuỳ chọn toàn cục — chèn ngay sau
`ffmpeg`), in `    [encode NN%]`, `webui.py` đọc bằng `ENC_RE` trải ra
0,90–0,99. Phải có luồng riêng hút `stderr` (không thì khoá chết). Ba chuỗi
`print()` `[xong i/n] canh`, `| N canh`, `dang encode video cuoi` **không được
đổi** (`SCENE_RE`/`PLAN_RE` bám vào).

### Đã làm

1. **Dựng cảnh song song** — chọn chuyển động tuần tự (`choose_motion()` cần
   cảnh trước), rồi encode bằng `ThreadPoolExecutor`, `SCENE_JOBS = 4` (qua 2 là
   hết dốc; 8 làm web UI đói CPU).
2. **Lớp phủ chỉ kéo tới lúc nó tắt** — đọc `pitfalls.md` mục input ảnh phủ
   trước khi sửa.
3. **Encode cuối `veryfast`** thay `medium` (nhanh gấp đôi, VMAF −0,7, file nhỏ
   hơn).

### Đã thử và BỎ — đừng làm lại

| thử | vì sao bỏ |
|---|---|
| `h264_videotoolbox` | chậm hơn `veryfast`, VMAF thấp hơn — nghẽn ở giải mã + overlay |
| `-preset superfast` | nhanh 0,26s, file gần gấp đôi |
| `SCENE_JOBS = 8` | không nhanh hơn, đói CPU |
| trim luồng lớp phủ về `at+dur` | lợi ít hơn `cbox`, đụng chỗ ffmpeg từng khoá chết |
| vẽ nền blur một lần rồi `loop` | không lợi |
| bỏ `scale ×2` trước `zoompan` | lợi nhỏ, đổi độ nét mọi bản cũ |
| cắt sẵn PNG thẻ chữ trên đĩa | nhanh hơn `cbox` nhưng preview phải đọc `box` → rủi ro lệch |
| GStreamer / MLT / GPU overlay | không có `overlay_videotoolbox`; MLT/GStreamer gọi lại ffmpeg |

### Đo lại

- Đừng để file xuất trong folder nguồn (`collect()` nhặt làm cảnh).
- PSNR không làm trọng tài (một engine chạy hai lần đã lệch ~1 LSB). So **mẫu
  màu tại điểm và giây có nghĩa**.
