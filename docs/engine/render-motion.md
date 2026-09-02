# Engine — cảnh, chuyển động và tốc độ render

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

### Cảnh

**Vạch giữa hai cảnh là một cú đổi chỗ cắt, không phải chỉ sửa cảnh bên trái.**
Kéo sang phải thì cảnh trái dài ra, cảnh phải ngắn đi đúng bấy nhiêu; tổng giữ
nguyên. Trước đây chỉ cảnh trái đổi còn cảnh phải giữ nguyên độ dài và bị đẩy
sang — nên chọn một cảnh rồi kéo đầu **bên trái** của nó thì độ dài chính nó
không nhúc nhích, hoá ra đang kéo cảnh bên cạnh. Hai cảnh nối tiếp nhau không có
khe hở, nên muốn "kéo được cả hai đầu của cảnh đang chọn" thì vạch bắt buộc phải
ăn vào cả hai bên.

Kẹp hai phía: mỗi bên không ngắn hơn `MIN_SEG`, và cảnh video không dài quá
`maxDur()`. Cảnh **đầu tiên** không có vạch bên trái nên chỉ kéo được đầu phải —
bên trái nó không có gì để nhường chỗ. Vạch **cuối** track vẫn kéo dài cảnh cuối
và làm tổng dài ra như cũ.

**Cảnh video không kéo dài quá độ dài file được** (`maxDur()` / `capDur()`).
Kéo quá thì engine buộc phải `-stream_loop` (xem `seek_in()` bên
`make_tiktok.py`), tức cảnh tự phát lại từ đầu — trên timeline nhìn là một cảnh
liền, xuất ra mới thấy nó lặp. Cảnh **ảnh** thì không giới hạn.

Chặn ở đủ sáu đường vào, thiếu một đường là lọt: `setDur()`, kéo vạch giữa hai
cảnh, kéo vạch cuối track, "Khớp giọng đọc" (nhân tỉ lệ mọi cảnh), đổi ô
"Cắt từ" (đẩy `in` lên thì phần còn lại ngắn đi), và lúc **nạp plan** — plan
lưu hồi chưa chặn có thể đang giữ cảnh dài hơn cả file.

Vạch của cảnh video đã dài hết file được làm mờ (`endmax`), giống dấu hiệu của
clip giọng / nhạc khi chạm đáy file — không thì kéo mãi không nhúc nhích mà
không hiểu tại sao.

- 10 kiểu chuyển động: `still`, `zoom_in/out`, `drift_l2r/r2l/up`,
  `pan_lr/rl/ud/du`
- căn khung: giữa / sát trên / sát dưới
- cắt video thành nhiều đoạn, kéo đổi vị trí bằng chuột (có vạch chỉ chỗ)
- nền đứng yên, chỉ ảnh nguồn chuyển động

#### Bốn kiểu lia (`pan_*`) chạy được với MỌI tỷ lệ ảnh

Khác sáu kiểu kia, `pan_*` **không** đi qua khung letterbox: nó cắt kín khung
rồi trượt, nên không có viền nào để lộ ra. Đó cũng là chỗ chúng từng hỏng.

Bản cũ chạy `scale=-2:1920` rồi `crop=1080:1920`. Ảnh **dọc** 1179×2556 sau
scale chỉ còn bề ngang 886px, `crop` đòi 1080 → ffmpeg báo `Invalid too big or
non positive size for width '1080'` và **giết cả bản render**, không ra file
nào. Để tránh, web UI khoá bốn kiểu này lại bằng `MENUS[src]` — mà ảnh dọc thì
cả bốn đều nằm ngoài menu, nên trên thực tế **không dùng được kiểu nào**: chọn
xong là `fixMotions()` bật ngược lại ngay trong cùng nhịp `redraw()`.

`pan_chain()` scale theo kiểu **phủ kín** một hộp đã cộng sẵn phần dư để trượt:

```
crop=w='min(iw,ih*4)':h='min(ih,iw*4)',            # PRECROP — xem dưới
scale={W*1.18}:{H}:force_original_aspect_ratio=increase:force_divisible_by=2,
crop={W}:{H}:x='(iw-ow)*(0.1+0.8*t/dur)':y=(ih-oh)/2
```

`increase` bảo đảm ảnh **luôn** phủ kín cả hai chiều nên `crop` không bao giờ
đòi một cạnh lớn hơn ảnh có. `PAN_OVER` = 1.18 là phần dư ở chiều đang trượt —
đúng con số b-roll vẫn dùng; biên độ thật là `0.8 × 0.18` = 14,4% bề ngang
khung. Chiều còn lại cắt **giữa** (`y=(ih-oh)/2`, không phải `y=0` như bản cũ:
giờ nó có thể cao hơn khung).

`PRECROP` chặn tỷ lệ cực đoan. Ảnh 4000×3 phải phóng 640 lần mới phủ kín chiều
cao → khung trung gian 2,5 triệu pixel bề ngang và ffmpeg báo `Picture size
invalid`. Cắt giữa cho tỷ lệ nằm trong `[1/4, 4]` trước thì mọi tỷ lệ đều qua
được, mà ảnh thật (0,3–3) không bị đụng tới. Đã thử 13 cỡ từ `1x1` tới `3x4000`:
không cỡ nào hỏng.

Ảnh **ngang** lia ngang thì công thức mới ra **đúng số cũ** (1920×1080 →
3414×1920 cả hai bản), nên không có bản render cũ nào đổi.

Bốn chỗ phải để ý:

- **`MENUS[src]` giờ chỉ còn nghĩa "kiểu nào HỢP với ảnh này"**, và `⚠` trong
  ô Chuyển động chỉ còn nghĩa **kém nét**. Đừng lấy nó làm ràng buộc — đó đúng
  là lỗi đã cắn lần thứ ba, xem mục "Luật cảnh đầu lia ngang" ở chương nhập bài.
  `pan_upscale()` là chỗ tính con số đó; nó phải cùng công thức với `pan_box()`.

- **Cảnh custom (có Cỡ / Cắt tỷ lệ / Bo góc) dùng CHUNG `pan_chain()`.** Bản cũ
  ở đó chạy `scale={fw*1.18}:{fh}` — tức **ép** ảnh vào đúng hai số đo, nên ảnh
  bị kéo méo khi tỷ lệ của nó khác tỷ lệ hộp. Đo trên một cảnh crop `1:1` scale
  60 của ảnh 16:9: khung render khớp công thức giữ tỷ lệ **30,2 dB**, khớp công
  thức ép cũ chỉ **13,9 dB**.

- **Không được scale hai trục khác nhau trên khung xem thử — nó KÉO MÉO ảnh.**
  Bản trước đặt `object-fit:cover` cho thẻ ảnh rồi dán
  `transform: scale(sx, sy)` lên `.pvmotion`, với `sx = fw/bw` và `sy = fh/bh`.
  Hai số đó gần như không bao giờ bằng nhau: đo trên ảnh 16:9 lia ngang ra
  `sx = 3,1585` còn `sy = 1,0000` — ảnh bị **kéo ngang hơn ba lần**. Bản render
  thì không hề méo (`force_original_aspect_ratio=increase` giữ đúng tỷ lệ), nên
  đây thuần tuý là lỗi của khung xem thử; kiểm chứng bằng một ảnh có hình tròn
  thật: engine cho ra `707 × 707`, tỷ lệ **1,0000**.

  Cách đúng: cho `.pvmotion` mang **đúng kích thước phủ bì `fw × fh`** rồi chỉ
  tịnh tiến, **không có phép phóng nào cả**. Hộp đó có đúng tỷ lệ nguồn
  (`fw/fh = ar`) nên `cover` trên nó chỉ còn là một phép cắt giữa — đúng việc
  `PRECROP` / `crop_box` làm bên engine — và không còn chỗ nào để lệch hai trục.
  Công thức `tx`/`ty` không phải sửa: chúng vốn đã tính cho một hộp `fw × fh`
  đặt giữa khung.

  **`panReset()` phải gọi ở MỌI nhánh không pan** (5 chỗ). Bỏ sót một chỗ thì
  chuyển từ một cảnh pan sang cảnh zoom là cảnh sau vẫn giữ nguyên cái hộp phủ
  bì của cảnh trước.

  Đo lại sau khi sửa: cả bốn kiểu `pan_*` đều ra `scaleX = scaleY = 1,0000`,
  hộp đúng tỷ lệ `1,7778`, và mép cắt so với engine lệch nhiều nhất **0,35 px**
  trên khung 1080 — phần dư đó là `force_divisible_by=2` của ffmpeg bo kích
  thước về số chẵn, không phải sai công thức.

- **Khung xem thử KHÔNG dùng `object-position` được nữa.** Cách cũ là
  `object-fit:cover` + `object-position:{p}% 50%`, và nó đúng khít với engine
  (`%` của object-position chính là `(ảnh − khung) × p`) — nhưng **chỉ khi**
  cover còn dư ra ở chiều đang trượt. Ảnh dọc + lia ngang thì cover cho bề ngang
  đúng bằng khung, dư ra bằng 0, `object-position` không nhúc nhích một pixel:
  khung xem thử đứng hình trong khi bản render vẫn trượt. `panPlace()` vì vậy
  tính thẳng kích thước phủ bì rồi đặt bằng `transform` trên `.pvmotion`
  (`translate(...) scale(sx,sy)`), giữ `cover` lại chỉ để lo phần `PRECROP`
  và phần "Cắt tỷ lệ" cắt giữa hộ.

- **`panPlace()` cần `naturalWidth`, mà frame đầu tiên thì ảnh chưa tải xong.**
  Trả `null` ở đó và rơi về đường cũ cho đúng một frame là đủ — nhưng phải có
  `img.onload` / `vid.onloadedmetadata` gọi lại `paintStage(PVT)`, không thì
  cảnh đứng im cho tới lúc có thao tác khác.

Đo trên bản render thật (2 cảnh 4s, ảnh dọc 1179×2556 lia ngang + ảnh ngang
1920×1080 lia dọc — cả hai đều là trường hợp bản cũ chết):

| kiểm | kết quả |
|---|---|
| render | **0 lỗi**, ra file 8,000s |
| ảnh dọc + `pan_lr`, khung 0 | crop `x = 18`, tính tay `19,4` (crop bo về chẵn cho yuv420p) |
| ảnh ngang + `pan_ud`, nhịp trượt | `Δy = 138px / 60 khung`, tính tay `138,4` |
| khung xem thử vs engine | lệch `0,04–0,5px` trên khung 1080 |
| chọn `pan_ud` cho ảnh 16:9 (⚠) | vẫn chạy, log engine báo `phải phóng 2.1x -> hơi kém nét` |


## Tốc độ render — đo ở đâu, và ba thứ đã sửa

Đo trên M1 Pro (8 nhân), ffmpeg 8.1.2, một project 20s: 4 cảnh ảnh, hook lệch
giây 0, vạch nguồn, 2 b-roll (một ảnh có bo góc, một video) và 2 thẻ chữ.
**26,02s → 12,08s (2,15×)**, trung vị của 3 lượt chạy xen kẽ, và file xuất ra
còn *nhỏ hơn* một chút.

Cách đo: bọc `run()` của engine lại rồi cộng thời gian theo từng nhóm lệnh
ffmpeg. Đừng đoán theo cảm giác — trước khi đo thì cả ba giả thiết ban đầu đều
sai (xem bảng "đã thử và bỏ" bên dưới).

| bước | trước | sau |
|---|---|---|
| dựng cảnh (8 cảnh) | 7,45s tuần tự | 17,8s CPU dồn vào **~4,6s** thực |
| encode cuối | 13,07s | 5,15s |

**Con số "encode cuối chiếm 57,6%" ở trên đo trên một project 20s toàn ảnh với
ĐÚNG 3 lớp phủ.** Project thật thì khác hẳn — xem mục ngay dưới. Đo lại trên
một bài thật (58s, 9 cảnh, 7 thẻ chữ dùng preset `quote`) ra **92,7s**, trong
đó dựng cảnh ~26s (28%) còn bước cuối **60,8s (66%)**. Khi đổi cách đo thì
**đo lại trên bài thật, đừng tin lại con số của fixture cũ.**

### Chi phí của bước cuối tỉ lệ với SỐ LỚP PHỦ KÍN KHUNG

Bench riêng (video 58s, `ovtest.py`):

| số lớp | PNG kín khung | trim về `at+dur` | PNG cắt sẵn | **crop trong đồ thị lọc** |
|---|---|---|---|---|
| 0 | 7,23s | – | – | – |
| 4 | 20,44s | 12,29s | 7,79s | 8,47s |
| 12 | 53,28s | 30,86s | 11,35s | 14,87s |
| 22 | **103,05s** | 53,90s | 12,51s | **20,37s** |

Mô hình: **~7s sàn + ~4,36s mỗi lớp KÍN KHUNG + ~0,24s mỗi lớp nhỏ**. Áp vào
bài thật (9 lớp kín khung) ra 60–66s — đo được 60,8s, khớp.

Nút thắt **không phải encode** mà là mỗi lớp kín khung phải sinh, `format=rgba`,
`loop`, `fade` rồi `overlay` một khung **1080×1920 RGBA = 8,3 MB** cho *suốt*
timeline, kể cả những giây `enable=` đang tắt. Chuỗi `overlay` nối tiếp nhau nên
cả đồ thị gần như đơn luồng.

Một thẻ chữ dùng preset `quote` nở ra **ba** lớp, và **lớp `bg` là gradient phủ
kín khung thật** (PNG 2×1920 nhưng `box` bảo engine kéo nó ra `1080×1920`). Bảy
thẻ chữ = 7 lớp `bg` không cắt được — đó là giá của chính thiết kế preset, không
phải chỗ tối ưu được.

### `cbox` — cắt lớp phủ trong đồ thị lọc

`content_box()` (`text_render.py`) trả thêm khoá **`cbox`** = hộp bao alpha của
tấm PNG; `ensure_texts()` chuyển vào plan; `overlay_items()` đổi nó thành một
bước `crop=` **trước** `loop`. Từ đó `loop`/`fade`/`overlay` chỉ còn làm việc
trên vùng có chữ.

| khoá | nghĩa |
|---|---|
| `box` | *tấm PNG CHÍNH LÀ cỡ này* — lớp `bg`/`line` của preset |
| `cbox` | *tấm PNG kín khung, nội dung chỉ nằm trong vùng này* |

**Tấm PNG trên đĩa vẫn kín khung**, nên khung xem thử không phải đổi một dòng
nào — đó là lý do chọn cách này thay vì cắt sẵn PNG (12,51s so với 20,37s ở 22
lớp, nhưng cắt sẵn thì `paintOverlays()`, `textBBox()`, `clipFrame()` và căn lề
đều phải đọc `box`).

Hook và vạch nguồn cũng đi đường này, nhưng chúng là **file trên đĩa** mà engine
tìm qua `collect()` chứ không qua plan — nên `png_cbox()` bên `webui.py` đo bbox
rồi ghi vào `_plan.json` (`hook.cbox`, `nguon.cbox`), engine đọc bằng
`cbox_of()`. Vạch nguồn là lớp đáng nhất: nó phủ **suốt** video mà chữ thật chỉ
chiếm **2,6%** diện tích khung (hook thì 44%).

**Bốn chỗ phải để ý:**

- **GÓC CẮT PHẢI LÀ SỐ CHẴN, không chỉ bề ngang/chiều cao.** `overlay` trộn ở
  **yuv420** nên màu được lấy mẫu theo lưới 2×2; cắt từ một dòng lẻ là lưới lệch
  đi một và chữ ra khác hẳn bản cũ — đo được lệch tới **220/255 trên 57% số điểm
  ảnh trong ô chữ**. Đây là lỗi đã sụp thật: `t01` có `y = 421` (lẻ). Chẵn thì
  trùng khít từng điểm ảnh. `cbox_of()` **từ chối** mọi hộp có góc lẻ.
- **`box` LUÔN có mặt**, và bằng `(0, 0, W, H)` khi tấm PNG kín khung. Nên điều
  kiện để dùng `cbox` là *`box` bằng cả khung*, không phải *không có `box`* —
  viết nhầm thành `else` thì nhánh `cbox` không bao giờ chạy (đã sụp đúng vậy,
  và triệu chứng là **render không nhanh lên chút nào** chứ không phải một lỗi).
- **Điều kiện thêm `scale` phải so với cỡ SAU khi cắt**, không phải cỡ gốc. Để
  nguyên `or it.get("crop")` là mỗi lớp ăn thêm một lượt swscale vô ích.
- **Bo góc thì không cắt**: `round_mask()` dựng mặt nạ theo `w×h`. Thẻ chữ không
  dùng bo góc nên hiện chưa đụng, nhưng đừng mở `cbox` cho b-roll mà quên chỗ này.

**Không đúng từng pixel với bản cũ — và đây là chỗ khác biệt duy nhất.** Đo trên
bài thật: đầu ra của đồ thị lọc lệch ở **59/1743 khung (3,4%)**, tất cả đều nằm
trong **hiệu ứng VÀO** của thẻ chữ, lệch **≤ 1 px** ngang. Lý do: `overlay` cắt
phần thập phân của cả biểu thức `x`, mà bản cũ tính `trunc(0 − a)` rồi nội dung
nằm lệch `+184` bên trong tấm ảnh, còn bản mới tính `trunc(184 − a)` — số âm cắt
lên, số dương cắt xuống. Bản mới **đúng hơn** (làm tròn đúng một lần trên vị trí
thật). Khung đứng yên, hook và vạch nguồn thì **trùng khít tuyệt đối**.

Đo cách nào cho tin được: **đừng so file mp4**. x264 lan sai lệch ra cả khung
(566/1743 khung "khác" nhưng chỉ 59 khung dưới 40 dB). Xuất đồ thị lọc ra
`-c:v ffv1` rồi so, và **dùng `psnr` để tìm khung nào lệch** thay vì bốc vài mốc
tay — mấy mốc đầu tiên tôi chọn đều rơi *ngay sau* lúc hiệu ứng chạy xong nên
báo "trùng khít" trong khi 59 khung khác đang lệch.

### Tiến độ của bước cuối — `run_progress()`

`run()` nuốt hết output ffmpeg nên thanh tiến độ đứng im ở 90% suốt bước dài
nhất. `run_progress()` chạy lệnh encode cuối với `-progress pipe:1 -nostats`,
in ra `    [encode NN%]`, và `webui.py` đọc bằng `ENC_RE` rồi trải ra 0,90–0,99.

Hai chỗ phải để ý: `-progress` là **tuỳ chọn toàn cục**, phải chèn ngay sau
`ffmpeg` chứ không nối vào cuối (sau tên file xuất là ffmpeg hiểu thành output
thứ hai). Và **phải có luồng riêng hút `stderr`** — ffmpeg lỗi thì ghi ra đó rất
nhiều, đọc hết `stdout` trước sẽ làm đầy pipe `stderr` và khoá chết cả hai bên.

Ba chuỗi `print()` cũ (`[xong i/n] canh`, `| N canh`, `dang encode video cuoi`)
**không được đổi** — `SCENE_RE`/`PLAN_RE` và cái chốt `encoding` vẫn bám vào chúng.

### 1. Dựng cảnh song song — `SCENE_JOBS`

Mỗi cảnh là một lệnh ffmpeg riêng ghi ra một file riêng, không cảnh nào đọc kết
quả của cảnh khác. Chỉ **chọn chuyển động** là phải tuần tự (`choose_motion()`
cần biết cảnh liền trước dùng gì), nên vòng lặp tách làm hai: chọn xong hết rồi
mới encode bằng `ThreadPoolExecutor`.

`SCENE_JOBS = 4`. Đo trên 8 cảnh: 1 luồng 13,84s · 2 luồng 10,14s · 4 luồng
10,30s · 8 luồng 9,68s — **qua 2 là hết dốc**, vì một lệnh x264 đã tự ăn nhiều
nhân rồi. Lấy 4 chứ không lấy 8: chênh nhau trong sai số, mà 8 tiến trình ffmpeg
cùng lúc thì web UI đang phục vụ request khác bị đói CPU.

### 2. Lớp phủ chỉ kéo tới lúc nó tắt

Thứ đắt nhất của cả lần render, và là chỗ **ngược hẳn với luật cũ** — xem gạch
đầu dòng "Input ảnh phủ" trong mục "Những chỗ đã sai" trước khi sửa gì ở đây.

### 3. Encode cuối `medium` → `veryfast`

Đo trên timeline thật: 7,78s → 3,94s, VMAF 89,80 → 89,07, và file **nhỏ hơn**
(13,7 → 12,0 MB). Mất 0,73 VMAF — dưới ngưỡng nhìn ra được — để lấy lại gần một
nửa bước tốn nhất.

### Đã thử và BỎ — đừng làm lại

| thử gì | vì sao bỏ |
|---|---|
| **`h264_videotoolbox`** (encode phần cứng) | **chậm hơn** `veryfast`: 5,29s so với 3,94s, mà VMAF thấp hơn (88,31) ở cùng cỡ file. Lượt encode cuối nghẽn ở **giải mã + overlay**, không ở mã hoá — đo được chỉ 154% CPU. Phần cứng không cứu được thứ không phải nút thắt |
| **`-preset superfast`** | nhanh hơn `veryfast` đúng 0,26s nhưng file **phồng gần gấp đôi** (22,5 so với 12,0 MB) |
| **ép `SCENE_JOBS` lên 8** | xem trên |
| **trim luồng lớp phủ về `at+dur`** | chỉ 1,9× so với **5,1×** của `cbox`, mà đụng đúng chỗ ffmpeg **từng khoá chết** (ffmpeg-notes mục 2). Đã có `cbox` rồi thì phần lợi còn lại không đáng đổi lấy rủi ro đó |
| **vẽ nền blur một lần rồi `loop`** | **đo rồi, không lợi**: 2,32s → 2,37s. Nhánh `[fgs]` vẫn kéo đủ frame nên chẳng tiết kiệm được gì |
| **bỏ `scale ×2` trước `zoompan`** | chỉ 1,09s → 0,93s trên một cảnh, mà đổi độ nét của **mọi** bản render cũ |
| **cắt sẵn PNG thẻ chữ trên đĩa** | nhanh hơn `cbox` (12,51s so với 20,37s ở 22 lớp) nhưng bắt `paintOverlays()`, `textBBox()`, `clipFrame()` và căn lề phải đọc `box` — rủi ro lệch preview/render, đổi lấy 8s |
| **công cụ ngoài (GStreamer / MLT / GPU)** | `overlay_videotoolbox` **không tồn tại** — build này chỉ có `scale_vt`, `transpose_vt`, `yadif_videotoolbox`, nên ghép lớp bắt buộc ở CPU. GStreamer/MLT cũng gọi lại chính ffmpeg. Không có gì để thêm |

### Đo lại thì nhớ hai điều

- **Đừng để file xuất ra nằm trong folder nguồn.** `collect()` nhặt mọi
  `.mp4`/`.png` không có `_tiktok` trong tên làm **cảnh** — lần đo đầu tiên đã
  hỏng đúng như vậy: bench folder dính mấy file kết quả, 8 cảnh thành 18 và mọi
  con số vô nghĩa.
- **PSNR không dùng được làm trọng tài.** Chính một engine chạy **hai lần** đã
  lệch 455/600 khung ở mức ~1 LSB (PSNR 66–70 dB). Muốn biết một lớp phủ còn
  đúng không thì lấy **mẫu màu tại điểm và giây có nghĩa** rồi so hai bản trong
  sai số nén — lớp phủ hỏng lệch hàng chục đến hàng trăm, không phải 1.
