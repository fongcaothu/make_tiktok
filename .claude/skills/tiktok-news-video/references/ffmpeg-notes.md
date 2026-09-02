# Bẫy ffmpeg trong dự án này

Mỗi mục dưới đây là một lỗi đã xảy ra thật, kèm cách phát hiện và cách né. Đọc
trước khi sửa `mix_and_export()` hoặc `build_clip()` trong `files/engine/make_tiktok.py`.

## Mục lục

- [Đừng trộn hình và tiếng trong một filter_complex](#1)
- [Input ảnh phủ phải dài bằng cả video](#2)
- [zoompan d=n làm đứng hình video](#3)
- [Cắt tiếng bằng -ss ở mức input](#4)
- [sidechaincompress tắt theo tín hiệu điều khiển](#5)
- [Đừng dùng loudnorm cho nhạc nền](#6)
- [Nền phải đứng yên, chỉ nguồn chuyển động](#7)
- [Ảnh phải là chuỗi frame mới fade được](#8)
- [Cách đo cho ra kết quả tin được](#9)

---

<a id="1"></a>
## Đừng trộn hình và tiếng trong một filter_complex

**Triệu chứng.** Người dùng báo "tiếng bật tắt". Đo ra: container khai 27.41s
nhưng media chứa 36.52s. 426 gói AAC dồn vào 9 mili-giây tại giây 9.088 — đúng
ranh giới cảnh đầu tiên. Từ điểm đó trở đi, đối chiếu với bản không có lớp phủ
thì lệch tới 6.9 dB.

**Nguyên nhân.** ffmpeg lập lịch nhánh hình và nhánh tiếng độc lập. Khi hình đi
qua chuỗi `overlay` còn tiếng đi qua `amix` + `apad`, hai bên tiêu thụ frame với
nhịp khác nhau; encoder tiếng chạy vượt rồi bị dồn cả cụm vào một điểm.

Tôi đã thử và **không** cách nào sau đây sửa được: bỏ `-t`, đặt
`apad=whole_dur`, thêm `aresample=async`, `asetpts` cuối chuỗi, bỏ `-loop`,
thêm `-t` cho input ảnh. Mọi nguồn tiếng đều lỗi, kể cả khi chỉ có mỗi nhạc.

**Cách né.** Hai lượt riêng:

```
lượt 1   trộn tiếng → WAV (pcm_s16le, -t total)
lượt 2   ghép overlay + -i WAV → mp4 (-c:a aac)
```

Đắt thêm một lượt ghi WAV tạm, nhưng dứt điểm cả lớp vấn đề. Xoá WAV trong
`finally` để lỗi giữa chừng không để lại rác.

<a id="2"></a>
## Input ảnh phủ phải dài bằng cả video

**Triệu chứng.** Render treo cứng: tiến trình ffmpeg 2 phút 40 giây ở **0% CPU**,
file đầu ra đứng nguyên 524.336 byte.

**Nguyên nhân.** `-loop 1 -framerate 30 -t 3.0 -i hook.png` hết ở giây 3 trong
khi luồng chính dài 27.41s, và ảnh nguồn (`-i nguon.png`) chỉ có một khung hình.
Hai `overlay` nối tiếp nhau, input phụ hết trước → hai nhánh chờ nhau, khoá chết.

**Cách né (bản cũ).** Mọi input ảnh phủ dùng `-loop 1 -framerate {FPS} -t {total}`.

### 2026-08-15 — đã nới lại, vì cách né trên quá đắt

Kéo mọi input tới hết video nghĩa là một lớp phủ hiện 3 giây vẫn phải sinh và
xử lý frame 1080×1920 RGBA cho cả 33 giây. Đo trên timeline thật: **3,95s cho
MỘT lớp**, và lượt encode cuối 11,83s trong khi chỉ mã hoá lại (không overlay)
mất 3,21s — tức overlay chiếm 73% bước tốn nhất của cả lần render.

Giờ `img_input()` kéo tới `at + dur` (giây lớp phủ tắt hẳn), và **mọi `overlay`
khai `eof_action=repeat:repeatlast=1`** (hằng `EOFR`) — frame cuối được lặp lại
nên không nhánh nào đợi. Đây vốn là mặc định của ffmpeg; khai ra vì cả cơ chế
dựa hẳn vào nó, và vì đúng chỗ này từng treo.

Kiểm lại đúng cái thế đã treo — video 20s, 4 lớp phủ nối tiếp (hook lệch giây 0,
vạch nguồn, b-roll ảnh có bo góc, b-roll video, thẻ chữ đầu và cuối), lớp sớm
nhất tắt ở giây 3,5: chạy sạch, không lần nào treo.

**Hai ràng buộc không được phá:**

1. `until` phải ≥ giây cuối cùng `enable=` còn bật. Ngắn hơn là lớp phủ đứng
   hình ở frame cuối thay vì chạy tiếp hiệu ứng ra.
2. Phải là một **chuỗi** frame. Một khung tĩnh thì `fade` không có gì để nội
   suy — đo trên nền xám đứng yên, hộp trắng đục: có chuỗi thì `255 → 126` qua
   cửa sổ fade, một khung thì đứng nguyên `253` (fade **im lặng** không chạy).
   Ngoại lệ duy nhất là vạch nguồn: phủ suốt video, không có `fade`.

<a id="3"></a>
## zoompan d=n làm đứng hình video

`d` là số frame **xuất ra** cho mỗi frame **vào**. Với ảnh tĩnh, `d=n` (một
frame kéo dài cả cảnh) là đúng. Với video, `d=n` lấy frame đầu tiên nhân ra suốt
cảnh — hình đứng im trong khi zoom vẫn chạy.

Video phải `d=1`. Kiểm bằng PSNR giữa hai frame cách xa nhau: đứng hình cho
~20 dB, chuyển động thật cho ~10-14 dB.

<a id="4"></a>
## Cắt tiếng bằng -ss ở mức input

`atrim=start=` trong đồ thị lọc làm tiếng cụt giữa chừng — mất khoảng 3 giây ở
cuối. `-ss` đặt **trước** `-i` thì tin được. `add_clips()` dựng mỗi clip thành
một input riêng rồi `adelay` về đúng chỗ trên timeline.

`atrim=duration=` thì không sao, chỉ `start=` mới hỏng.

<a id="5"></a>
## sidechaincompress tắt theo tín hiệu điều khiển

Bộ lọc dừng khi tín hiệu sidechain hết. Giọng đọc 10s thì nhạc cũng tắt ở giây
10 dù nhạc dài 20s. Phải `apad` nhánh sidechain:

```
[vn]asplit=2[vo][sc0];
[sc0]apad=whole_dur={total}[sc];
[mu][sc]sidechaincompress=threshold=0.1:ratio=3:attack=20:release=500[duck]
```

`ratio=9` từng dùng ban đầu nhấn chìm hẳn nhạc — đo được nhạc thấp hơn giọng
22 dB, coi như không nghe thấy. `ratio=3` cho khoảng 10 dB, nghe rõ mà không át
lời.

<a id="6"></a>
## Đừng dùng loudnorm cho nhạc nền

**Triệu chứng.** "Nhạc nền nhảy lung tung" dù người dùng không đụng vào.

**Nguyên nhân.** `loudnorm` chạy một lượt là bộ chuẩn hoá **động** — gain thay
đổi theo thời gian. So cùng file qua hai đường, cửa sổ 4 giây:

| giây | qua loudnorm | nhân hệ số cố định | chênh |
|---|---|---|---|
| 0–4 | −27.2 | −33.1 | **+5.9** |
| 8–12 | −26.7 | −26.6 | −0.1 |

Dao động 6 dB dồn vào đoạn đầu. Với giọng đọc thì hợp; với nhạc thì bóp mất dải
động của bài.

**Cách né.** Đo một lần bằng `ebur128` rồi nhân một hệ số cố định:

```python
lufs = integrated_lufs(music, clip.in, clip.dur)
gain = music_db + clamp(VOICE_LUFS - lufs, -20, +20)
# rồi chỉ còn: volume=<gain>
```

Vẫn giữ được cái lợi ban đầu (mọi bài về cùng mốc nên con số dB có nghĩa cố
định) mà bỏ hẳn phần gain chạy. Kẹp ±20 dB để file gần như im lặng không bị kéo
lên thành tiếng ồn.

<a id="7"></a>
## Nền phải đứng yên, chỉ nguồn chuyển động

Nếu `zoompan` chạy trên cả khung đã ghép thì nền zoom theo — sai ý đồ. Tách:

```
[nền]    scale + crop kín khung           ← không qua zoompan
[nguồn]  scale về đúng ô của nó (fw×fh)
         + zoompan trên riêng ô đó
[nền][nguồn] overlay
```

`fw×fh` tính trong Python bằng `fit_size()` từ kích thước thật của source.

Nhóm `pan_*` cắt full-bleed nên không có viền — ảnh nền và căn lề không áp dụng.
Code kiểm bằng tập `USES_FIT`.

<a id="8"></a>
## Ảnh phải là chuỗi frame mới fade được

`fade=t=out:alpha=1` cần nhiều frame để nội suy. Một khung hình tĩnh thì không
có gì để mờ dần. Dùng `-loop 1 -framerate {FPS}`, và vì input giờ có đồng hồ
trùng timeline nên mốc fade tính tuyệt đối (`st = at + dur - fade`), không cần
`setpts`.

<a id="9"></a>
## Cách đo cho ra kết quả tin được

Ba công cụ đã cho tôi kết quả **sai** và làm tôi đuổi theo bug không có thật:

- `ffmpeg -ss T -i file -af volumedetect` — báo im lặng giả
- trích ra WAV rồi cắt — lệch 3 giây (độ trễ `loudnorm`)
- `signalstats` trên ảnh PNG — `YAVG` vô nghĩa, từng làm tôi kết luận "hook
  không hiện" trong khi nó hiện rõ

Cái tin được:

| cần đo | dùng |
|---|---|
| đứt tiếng | `silencedetect=n=-45dB:d=0.3` |
| mức âm lượng theo thời gian | giải mã ra PCM rồi tự tính RMS theo cửa sổ |
| độ to tích hợp | `ebur128`, đọc dòng `I: … LUFS` |
| tiếng có bị dồn không | `ffprobe -select_streams a -show_entries packet=duration_time` |
| số mẫu thật | số gói × 1024 ÷ **sample_rate thật của luồng** |
| màu/vị trí trên frame | trích frame rồi đọc pixel bằng Pillow |

Lưu ý cái cuối bảng: đừng giả định 48000 Hz. Có file 44100, tính nhầm ra lệch 8%
và báo lỗi giả.

`scripts/check_video.py` đã gói sẵn phần lớn những phép này.
