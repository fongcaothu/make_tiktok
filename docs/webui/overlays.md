# Web UI — lớp phủ: hook, nguồn, b-roll, thẻ chữ

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

### Ảnh hook và ảnh nguồn

Hai lớp phủ PNG có alpha, sinh bởi `files/engine/tpl_render.py` theo số đo trong
`templates/<bộ>/spec.json`:

- **hook** — nền gradient + logo + tiêu đề, tự xuống dòng và thu nhỏ cho vừa
  ô, mờ dần 0.5s cuối rồi tắt (bộ cũ còn vẽ thêm ngày hôm nay)
- **nguồn** — vạch `Theo: <tên nguồn>` + logo, phủ suốt video, ghi thẳng ra
  `nguon.png` trong folder ngay khi gõ tên

Đổi thiết kế thì sửa `spec.json`, không sửa code.

**Từ 2026-09-05 kênh chỉ còn MỘT mẫu hook: `Gear1news`.** `HOOK_BO` trong
`webui.py` chốt điều đó — `hook_templates()` chỉ trả về đúng bộ ấy, và
`split_tpl()` kéo mọi id cũ (`khongsocho:`, `dieucay:news`, `news`) về nó, nên
`_plan.json` đã lưu từ trước vẫn chạy chứ không vỡ.

Vạch nguồn cũng chuyển sang `Gear1news` luôn (`DEFAULT_BO = HOOK_BO`), nhưng
**hai hằng số đó vẫn là hai việc khác nhau** — một bộ có thể chỉ có `hook` mà
không có `nguon`, đừng gộp lại. Hai bộ cũ (`khongsocho`, `dieucay`) ở lại trong
`templates/` để plan cũ còn đọc được.

**Vạch nguồn của `Gear1news` không có file nền.** Chữ giữ y nguyên số đo bản
`khongsocho` (Inter 38.95, lề trái 78, baseline 216, `Regular` + `ExtraBold`),
chỉ đổi chữ dẫn `Theo: ` → `Nguồn: `; phần hình là `logohead.png` dán riêng.
Vì vậy `tpl_render.py` có thêm `paste_logo()`: bộ cũ nướng logo sẵn trong file
nền, bộ này thì không có nền nào để nướng vào. Logo đặt ở `915,161` — mép phải
của nét chữ rơi đúng `1080−78 = 1002`, đối xứng với lề trái 78 của chữ, còn tâm
logo `201.5` thẳng hàng với tâm khối chữ HOA của vạch nguồn.

Số đo của `Gear1news`: ô chữ `860×248` ở `110,1158` (lề trái và phải đều 110,
cách mép trên khối nền 307, cách đáy khung 514 — `1158+248+514 = 1920`),
Montserrat ExtraBold 48/62, IN HOA, thu nhỏ tới 34px. Nền `bg_hook_g1.png` xuất
thẳng từ Figma, **đã có alpha sẵn**: trong suốt hoàn toàn tới `y=852` rồi đặc
dần xuống đáy — không phải gỡ nền `#1E1E1E` như bản `khongsocho` dưới đây.

**`khongsocho/hook-bg.png` xuất thẳng từ Figma**, không dựng lại bằng code được
— file thiết kế `STM7svv93QnvF4oPK7Lllc` ("Khong so cho"), trang
`template-tiktok`, frame `422:1596` (bản sạch) và `422:1564` (bản demo có chữ).
Vì vậy `make_bg.py` **không còn ghi đè nó** mà ghi ra `hook-bg-v1.png`; bản vẽ
tay cũ giữ ở đó để còn đối chiếu.

Hai chỗ phải để ý khi lấy ảnh nền mới từ Figma:

- **Bản export của Figma kèm nền canvas `#1E1E1E` đặc**, trong khi lớp hook bắt
  buộc phải trong suốt ở phần trên cho video hiện qua. Gỡ ra được vì alpha thật
  luôn ≥ ba cận dưới tính được: alpha nhỏ nhất còn cho màu gốc nằm trong
  `[0,255]`, alpha của gradient nền (đọc thẳng từ `get_design_context`), và
  cận đó tính lại trên nền gradient — nền gradient thì **đo trên hai mép
  trái/phải của chính bản export** (`x<20`, `x>1060` không có hình nào) chứ
  đừng tính lại theo công thức: model lệch 1–3/255 là đủ để đẻ ra alpha ở vùng
  đáng lẽ phải chính xác tuyệt đối. Lấy `max` của cả ba, rồi giải ngược màu từ
  chính pixel đã export — dán lại lên `#1E1E1E` phải ra đúng bản gốc (đo được
  sai lệch lớn nhất 1/255).

- **`y` của tiêu đề trong `spec.json` KHÔNG bằng `y` của ô chữ bên Figma.**
  Pillow neo dòng đầu theo ascent (anchor `la`), Figma căn khối chữ vào giữa ô
  `line-height` — lệch đúng `(line_height − (ascent + descent)) / 2`. Với
  Montserrat SemiBold 48/52 là −4, nên ô Figma ở `1330` phải ghi `1326`; với
  Montserrat ExtraBold 48/62 của `Gear1news` là **+1**, nên ô Figma ở `1158`
  ghi `1159`. Ngày thì neo theo `baseline` nên không dính chuyện này.

### Layer B-roll và layer Chữ

Hai layer này là **một cơ chế duy nhất**: một tấm PNG có alpha, hiện trong một
khoảng thời gian, có hiệu ứng VÀO và RA. Khác nhau đúng một chỗ — lấy ảnh ở đâu:

| | ảnh lấy từ | cất ở |
|---|---|---|
| **B-roll** | file ảnh người dùng chọn | `<folder>/_broll/` |
| **Chữ** | `files/engine/text_render.py` vẽ bằng Pillow | `<folder>/_text/` |

Cả hai thư mục đều bắt đầu bằng `_` nên `collect()` không quét tới — ảnh b-roll
không bị nhầm thành một cảnh của track Cảnh chính.


### Tách nền b-roll — nút trong nhóm Cơ bản

Chọn một clip B-roll **là ảnh** → bảng Thuộc tính có nút **Tách nền**: giữ chủ
thể, bỏ hẳn phần nền phía sau. Bấm lần nữa (nút đã thành **Trả nền gốc**) là về
lại ảnh cũ. Chạy cho **cả vùng chọn** nhiều clip, đúng nếp của cắt / xoá / dán
thuộc tính (`selItems()`).

**Bộ tách nền là Vision của macOS**, gọi qua `files/engine/cutout.swift` — đúng bộ mô
hình Preview dùng cho nút "Remove Background". Không tải model, không cần mạng,
không thêm một gói pip nào. Đo được **0,8 s** cho ảnh 1200×630 và giữ nguyên cả
hai người trong khung (`allInstances`, không phải chỉ chủ thể to nhất — ảnh tin
tức rất hay có hai ba người).

Không dùng `rembg`/u2net vì phải tải 176 MB model **và** kéo `onnxruntime` vào
đường chạy của server, trong khi máy đã có sẵn một bộ tốt hơn.

| | |
|---|---|
| viết bằng Swift | Python chạy server chỉ có thư viện chuẩn, còn venv VieNeu thì không có `pyobjc` — không đường nào chạm tới framework Vision từ Python |
| bản dịch nằm ở `~/Library/Caches/make_tiktok/bin/` | nó là thứ **sinh ra** từ `cutout.swift`, không phải thứ tải về như `.vieneu-v3-turbo/`. Tên mang cỡ + mtime của mã nguồn nên sửa `.swift` là lần chạy sau tự dịch lại |
| `/api/init` → `cutout.ready` | thiếu `swiftc` thì nút bị khoá và ghi rõ lý do, đúng nếp `tts.ready` / `ytdlp` |

Năm chỗ phải để ý:

- **Ảnh đã tách nền thì KHÔNG còn ô "Bo góc".** Bo góc bên engine làm bằng
  `alphamerge`, mà `alphamerge` **ghi đè cả kênh alpha** (xem `ov_chain()` bước
  2) — dán một mặt nạ chữ nhật bo góc lên tấm đã tách là **nền cũ hiện lại
  nguyên vẹn**. Tách nền xong `c.round` bị đặt về 0 và ô đó biến mất khỏi bảng;
  vì vậy `upd()` phải hỏi `if ($('ovRad'))` trước khi đọc, không thì bảng b-roll
  văng ngay khi sửa bất cứ ô nào khác.

- **File gốc giữ nguyên bên cạnh**, bản tách ghi ra `_broll/<tên>-tachnen.png`.
  "Trả nền gốc" chỉ là đổi lại `src` từ khoá `cut_of` của clip — không có bộ
  phục hồi nào cả. Tách lại tấm đó lần sau lấy ngay bản cũ trên đĩa: đo được
  **54 ms** so với ~1 s lần đầu.

- **Nhận ra "clip này đang dùng bản đã tách" bằng TÊN FILE, không bằng `cut_of`.**
  Tên file là thứ có thật trên đĩa; `cut_of` chỉ là một khoá trong plan mà plan
  cũ, plan chép tay hay clip nhân đôi đều có thể thiếu. Hằng số `CUT_SUF` bên JS
  phải trùng `CUTOUT_SUF` bên server.

- **Server chỉ nhận file nằm ngay trong `_broll/` của chính folder đó.** Thiếu
  dòng so `src.parent != d` thì một `name` kiểu `../../anh.jpg` ghi được PNG ra
  ngoài dự án. Đã đo cả hai đường: `../..` và một file ở gốc folder đều bị chặn.

- **Ảnh không có chủ thể là chuyện thường, không phải lỗi máy.** `cutout.swift`
  trả **mã thoát 3** riêng cho trường hợp đó để server nói đúng câu "Không tìm
  thấy chủ thể nào trong ảnh này" thay vì một câu lỗi kỹ thuật. Chọn nhiều clip
  thì clip hỏng được nêu tên và **để nguyên**, những clip khác vẫn tách xong.

Kiểm chứng: render thật một clip có b-roll đã tách nền rồi trích frame — trong
hộp b-roll chỉ **28,7%** pixel khác màu nền cảnh, tức phần nền đã bỏ hẳn trong
video xuất ra chứ không phải chỉ đúng trên khung xem thử (`format=rgba` trong
`ov_chain()` giữ nguyên alpha).

### Kéo clip qua lại giữa Cảnh chính và B-roll

Cảnh chính và B-roll bản chất là một: **một tấm ảnh hiện trong một khoảng thời
gian**. Khác nhau ở *vai trò* — cảnh chính chiếm cả khung và nối tiếp nhau,
b-roll dán đè lên trên. Kéo clip lên/xuống track kia là **đổi hẳn vai trò**:

| chiều | bỏ | thêm | file chuyển |
|---|---|---|---|
| Cảnh chính → B-roll | `motion`, `align`, `in` | `x`, `y`, `scale`, `lane` | gốc folder → `_broll/` |
| B-roll → Cảnh chính | `x`, `y`, `scale`, `lane` | `motion`, `align`, `in` | `_broll/` → gốc folder |

Track đích sáng lên (`.dropok`) trong lúc kéo. Chỗ thả quyết định: sang b-roll
thì `at` = thời điểm dưới con trỏ, về cảnh chính thì chèn trước/sau cảnh đang ở
dưới con trỏ tuỳ gần mép nào hơn.

Ba chỗ phải để ý:

- **Video không thành b-roll được** — b-roll vẽ bằng overlay một tấm PNG. Báo
  và không làm gì.
- **Ngưỡng "đã bắt đầu kéo" phải đo cả hai trục.** `sceneDrag` cũ chỉ đo `dx`;
  kéo thẳng lên track B-roll thì `dx = 0` nên cả thao tác không bao giờ được
  tính là đang kéo.
- **`add_sources()` phải nhận lại file cũ nếu trùng tên và trùng nội dung**,
  giống `add_broll()` đã làm. Không thì kéo qua lại vài lần là đẻ ra
  `image-2_1.png`, `image-2_1_1.png`… Đã đo: kéo đi rồi kéo về, folder vẫn đúng
  3 file, nhãn vẫn `3/3 dùng`.

**Thao tác giống hệt nhau ở cả hai layer**: thêm nhiều clip, cắt tại thanh trắng
(`✂`), nhân đôi (`⧉`), kéo hai đầu để đổi độ dài, kéo cả clip để đổi chỗ, xóa.

### Lằn (lane) của B-roll và Chữ

Mỗi clip có `lane` (số nguyên, mặc định 0). Track cao `số lằn × chiều cao một
lằn` (`LANE_H`: b-roll 40px, chữ 36px), có vạch ngăn giữa các lằn, nhãn track
ghi "N clip · M lớp". Lằn 0 dưới cùng, lằn cao vẽ đè lên trên.

**Trong một lằn thì clip KHÔNG chồng nhau** — muốn hai clip cùng hiện một lúc
thì tách ra hai lằn, đó mới là chỗ để làm việc đó. Kéo ngang là trượt sát vào
hàng xóm rồi dừng; muốn vượt qua nó thì kéo xuống lằn khác, đi qua, rồi kéo lên.

| muốn gì | làm sao |
|---|---|
| đổi lằn | kéo clip lên/xuống trong track |
| tạo lằn mới | kéo clip xuống quá lằn cuối một bậc |
| bỏ lằn | kéo hết clip ra khỏi nó — `laneCompact()` tự dồn, không để lằn rỗng ở giữa |

Ba hàm giữ luật này, ở `webui.py`:

- `laneWindow(arr, c)` — khe trống đang **chứa** clip trên lằn của nó. Tính từ
  vị trí *hiện tại* chứ không từ vị trí muốn tới, nên kéo là trượt sát vào hàng
  xóm chứ không nhảy qua.
- `laneFree(arr, c, ln, at, dur)` — lằn đích còn chỗ không. Đổi lằn giữa lúc kéo
  chỉ được nhận khi chỗ đó trống; không thì ở lại lằn cũ.
- `laneFix(arr)` — gọi lúc nạp plan: plan cũ đều lằn 0, đẩy clip bị chồng xuống
  lằn trống gần nhất.

Trong `clipDrag()`, giới hạn trái/phải phải **tính lại mỗi frame** (`bounds()`),
không chốt một lần lúc bấm chuột: lằn đổi được ngay giữa lúc kéo, mà lằn mới có
hàng xóm khác. Và phải đổi lằn **trước** rồi mới kẹp theo thời gian, không thì
clip giật một cái rồi mới vào đúng chỗ.

Thêm clip mới thì `freeSlot()` đặt **ngay tại thanh trắng**, lằn nào trống ở đó
thì dùng lằn đó, hết lằn thì mở lằn mới. Bấm "+ thẻ chữ" ba lần liền là được ba
thẻ cùng thời điểm trên ba lằn.

**Thứ tự mảng CHÍNH LÀ thứ tự chồng lớp** — overlay sau đè lên overlay trước.
Nên mảng luôn sắp theo `(lane, at)` (`byLaneAt`, gọi trong `ovSort()` và sau mỗi
lần kéo), và `overlay_items()` bên `make_tiktok.py` **sắp lại lần nữa** theo
đúng khoá đó thay vì tin vào thứ tự mảng: plan cũ không có `lane`, và render
hàng loạt đọc thẳng `_plan.json` chứ không qua UI. Sửa một bên mà quên bên kia
thì xem thử một đằng, render một nẻo.

`lane` phải có trong `CLIP_KEYS` của `webui.py`, không thì `ensure_texts()` làm
rơi mất khi dựng plan cho engine và mọi thẻ chữ tụt về lằn 0.

**18 hiệu ứng**, chọn riêng cho VÀO và RA, chia hai nhóm trong ô chọn:

```
                                          k     đường cong
none        fade                          —     —
move_l2r    move_r2l    move_b2t    move_t2b    1.0   cubic   (chỉ trượt)
fade_l2r    fade_r2l    fade_b2t    fade_t2b    1.0   cubic   (mờ + trượt)
--- nhóm "Cho chữ / mạnh hơn" ---------------------------------------------
rise        buông xuống = drop            2.6   quint
slam_l2r    slam_r2l                      3.4   quint
back_b2t    back_t2b                      1.8   back
back_l2r    back_r2l                      1.4   back
```

Hướng luôn là **hướng di chuyển**: vào thì đi từ ngoài vào chỗ, ra thì đi từ chỗ
ra ngoài. Biên độ gốc: ngang 14% bề ngang khung, dọc 6% chiều cao khung, rồi
nhân hệ số `k` của từng hiệu ứng.

Nhóm thứ hai sinh ra cho **layer Chữ**: chữ là một khối nhỏ giữa khung nên trượt
14% gần như không nhìn ra, và nó cần một cú dừng dứt khoát để đọc được ngay.
Vẫn dùng được cho b-roll — chúng khác bộ gốc ở **độ mạnh**, không ở cơ chế.

Ba đường cong, tất cả tính trên `q` = độ lệch còn lại (1 = lệch hẳn, 0 = đúng chỗ):

| tên | công thức | cảm giác |
|---|---|---|
| `cubic` | `q³` | trôi vào rồi chậm dần |
| `quint` | `q⁵` | lao rất nhanh rồi đứng khựng |
| `back` | `2.70158·q³ − 1.70158·q²` | **vượt qua chỗ một chút rồi lùi về** — cú "nhún" |

`back` có đoạn **âm** ở giữa (nhỏ nhất ≈ −0.088 tại q = 0.5), đó chính là phần
vượt đà. Đo trên bản render thật (`back_b2t`, k = 1.8, ad = 0.6s): chữ vượt lên
quá vị trí cuối ~13px rồi lùi về — đúng con số `ovAt()` tính ra.

Bảng hiệu ứng khai **hai nơi và phải trùng nhau**: `OV_FX` + `OV_EASE` trong
`make_tiktok.py` (sinh biểu thức cho ffmpeg) và `OV_FX` + `OV_EASE` trong
`webui.py` (tính cho khung xem thử). Cách kiểm: cho `ov_expr()` sinh biểu thức,
đánh giá nó bằng Python ở vài mốc `t`, rồi so với `ovAt()` chạy trong trình
duyệt — đã đo lệch lớn nhất **2.1e-5** (do `ov_expr` làm tròn biên độ về 1 chữ
số thập phân), tức dưới 1/20 pixel.

**Đừng thêm hiệu ứng phóng to / lộ dần vào bảng này.** Cả hai không làm được
bằng cơ chế hiện có: `scale` không đổi kích thước theo từng frame được (phải
`eval=frame`, mà đổi cỡ giữa chừng thì filter phía sau báo lỗi), `crop` chốt bề
ngang đầu ra ngay lúc khởi tạo nên không "lộ dần" được, còn `geq` thì tính từng
điểm ảnh trên tấm phủ 1080×1920 — quá chậm cho cả video.

**Đặt vị trí chỉ có một cách: kéo thẳng trên khung xem thử** — hàng property
không có ô Ngang/Dọc, vì hai ô đó đẩy mấy ô hiệu ứng tràn ra ngoài màn hình mà
ai cũng dùng chuột để đặt vị trí. Muốn gõ số thì thẻ chữ có trong popup
**Kiểu chữ…**.

Bấm vào clip là thanh trắng tự nhảy vào giữa clip đó (không thấy thì không kéo
được), lớp phủ hiện **khung nét liền màu trắng**:

| thao tác | tác dụng |
|---|---|
| kéo lớp phủ | đổi vị trí, hút về giữa khung trong phạm vi 1.2% |
| kéo góc | phóng to/thu nhỏ b-roll (neo theo tâm) |
| kéo hai cạnh bên (thẻ chữ) | đổi bề ngang wrap → chữ tự xuống dòng / gộp dòng |
| phím mũi tên | dịch 1%, giữ Shift còn 0.25% |

Khung từng là **nét đứt màu amber**. Nét đứt ở cỡ nhỏ trông như một viền rời
rạc chứ không ra một khung chọn, còn màu amber thì lẫn ngay vào nội dung — ảnh
tin tức gần như bao giờ cũng có mảng sáng hoặc chữ vàng. Trắng nét liền, kèm
một viền đen mờ bên ngoài (`box-shadow`), đọc được trên cả nền sáng lẫn nền tối.

Thẻ chữ là PNG kín khung nên khung chọn vẽ theo **vùng chữ thật**: chiều dọc đọc
alpha của chính tấm PNG bằng canvas (cùng gốc nên canvas không bị nhiễm), chiều
ngang lấy bề ngang ô wrap. Kéo xong đợi 180 ms mới xin ảnh mới, không thì mỗi
lần kéo bắn hàng chục request.


### Preset hiệu ứng động của thẻ chữ — một clip nở ra nhiều lớp

Ô **Preset** ở đầu nhóm **Chuyển động** của bảng Thuộc tính (chỉ thẻ chữ). Chọn
một preset thì clip đó không còn là *một* tấm PNG với *một* cặp hiệu ứng vào–ra
nữa, mà là **nhiều lớp phủ vào lệch nhịp nhau nhưng kết thúc cùng lúc**.

Hai preset, cả hai dựng theo file Figma của người dùng.

**`quote` — "Khối tím + vạch hồng"**, phủ kín khung:

| lớp | vẽ gì | vào bằng | trễ |
|---|---|---|---|
| `bg` | gradient tím phủ **kín 1080×1920**, đè lên mọi cảnh bên dưới | `fade_t2b` (mờ + trượt xuống) | 0 |
| `line` | vạch dọc `#FF5089`, rộng 8px, **cao đúng bằng khối chữ** | `move_t2b` (trượt xuống) | 0,6 |
| `text` | chính thẻ chữ | `move_l2r` (trượt từ trái vào) | 1,2 |

**`card` — "Thẻ trắng + icon"**, ngược lại: **không phủ khung mà tự co theo nội
dung**, đúng nếp `Hug` của Figma.

| lớp | vẽ gì | vào bằng | trễ |
|---|---|---|---|
| `bg` | thẻ trắng bo góc **30**, đệm 50 ngang / 30 dọc, khe icon–chữ 50 | `fade_r2l` (mờ + trượt từ phải sang) | 0 |
| `icon` | PNG trong `files/fx/`, 106×102, **luôn căn TRÊN-TRÁI** trong thẻ | `fade_b2t` (mờ + trượt lên) | 0,6 |
| `text` | Montserrat Bold 48 / dòng 55, đen, xuống dòng ở tối đa 677px | `fade_l2r` (mờ + trượt từ trái sang) | 1,2 |

**Bo góc là 30px CỐ ĐỊNH, không phải % cạnh.** Bản thiết kế khai 50, nhưng thẻ
thì cao thấp tuỳ số dòng chữ — cùng một bán kính trên một thẻ một dòng đọc ra
thành "viên thuốc" còn trên thẻ bốn dòng lại ra góc gần vuông, nhìn như bo góc
bị méo tuỳ thẻ. Đo trên ba cỡ thẻ (`162` · `176` · `450` px cao): bán kính
**không đổi**, và hai trục đối xứng khít nhau (`25/25` · `29/29` đọc từ alpha)
nên góc tròn đều chứ không bị kéo thành elip.

Thẻ tự co: bề ngang `= 50 + 106 + 50 + <bề ngang chữ> + 50`, chiều cao
`= 30 + max(102, <cao khối chữ>) + 30`, và `x`/`y` của clip là **tâm cả thẻ** —
nên kéo trên khung xem thử là kéo cả cụm. Đo được: 1 dòng → thẻ `888×162`
(icon cao hơn chữ nên nó quyết định chiều cao), 2 dòng → `916×176`, 4 dòng →
`880×450`; cả ba đều có tâm ngang đúng `540`, và icon luôn ở `cy + 30`.

**Icon là PNG dựng sẵn, không phải SVG.** Pillow không đọc SVG, mà kéo thêm
một bộ rasterize (`cairosvg`, ImageMagick) vào đường chạy của server là thêm
một phụ thuộc chỉ để vẽ một hình **không bao giờ đổi**. Đổi hình khác thì
rasterize lại một lần:

```bash
magick -background none -density 800 "<file>.svg" -depth 8 -strip files/fx/<tên>.png
```

Trễ tính theo **bội số của "Thời lượng hiệu ứng"**, không phải giây tuyệt đối —
kéo ô đó từ 0,5 xuống 0,3 là cả ba nhịp cùng nhanh lên, không phải hai lớp đầu
nhanh còn lớp sau vẫn đứng chờ. Clip ngắn hơn tổng nhịp thì độ trễ tự co lại
(`min(lag × ad, dur − 0,05)` bên JS, cùng công thức bên `ensure_texts()`).

**Engine không biết preset là gì.** `ensure_texts()` bên `webui.py` là chỗ một
clip nở ra ba mục trong plan, mỗi mục một tấm PNG và một `anim_in` riêng —
engine chỉ thấy ba lớp phủ text bình thường. `overlay_items()` vốn đã sắp theo
`(lane, at)` nên thứ tự chồng lớp ra đúng **nền → vạch → chữ** mà không cần
thêm khoá nào; chỗ duy nhất engine phải sửa là đọc `box` cho lớp ảnh hẹp (xem
gạch đầu dòng về bộ nhớ bên dưới).

Bảng khai nằm ở **`files/engine/text_render.py` (`FX`)** — cả phần vẽ (gradient, màu
vạch, bề ngang, khe hở) lẫn phần nhịp (`stage`). `webui.py` đọc lại bằng
`load_engine(TEXT_SCRIPT).FX` và đẩy nguyên sang JS qua `/api/init`, nên khung
xem thử và bản render **không thể lệch nhịp nhau** — đúng bài học của `OV_FX`
ở mục "18 hiệu ứng", chỉ khác là ở đây không có bản chép thứ hai để mà lệch.

Tám chỗ phải để ý:

- **`style` của preset được GHI THẲNG vào clip lúc chọn, không ép lúc vẽ.**
  Nhờ vậy cỡ chữ, màu, bề ngang ô wrap, chỗ đặt vẫn sửa được như một thẻ chữ
  thường sau đó; preset chỉ còn quyết định phần nền + vạch. Bỏ preset đi thì
  clip về một lớp nhưng **giữ nguyên kiểu chữ đang có** — đó đúng là thứ người
  dùng vừa nhìn thấy, kéo cả font lẫn cỡ chữ về mặc định là mất hết phần đã
  chỉnh tay.

- **`x = 52,5` chứ không phải 50, và đó là cách duy nhất giữ mọi phép đo cũ
  chạy đúng.** Ô chữ rộng 675px (`w = 62,5`), vạch 8px cách chữ 46px; cả cụm
  rộng 729px nên muốn nó nằm giữa khung thì mép trái phải ở `(1080−729)/2 =
  175,5`. Neo `x` **vẫn là tâm ô chữ** (`52,5% → 229,5..904,5`) và vạch tự vẽ
  sang trái nó. Cách kia — giấu một khoảng lệch 27px vào trong `x` — thì
  `clipFrame()`, căn lề, căn đều và kéo trên khung xem thử đều phải biết về nó.

- **Lớp nền và lớp vạch KHÔNG được là PNG kín khung — đã làm tab Chrome
  chết.** Mỗi tấm 1080×1920 là **8,3 MB bitmap** trong trình duyệt, mà khung
  xem thử giữ **mọi lớp của mọi thẻ chữ** cùng lúc. Project thật của người dùng
  có 5 thẻ chữ đều dùng preset → 15 thẻ `<img>` → **124 MB** (đo được), cộng 13
  thẻ `<video>` thumbnail, và tab báo *"Ôi, hỏng! Mã lỗi 5"* (hết bộ nhớ). Trước
  khi có preset chỉ là 5 tấm = 41 MB.

  Cả hai lớp đó đều **không cần** cả khung: gradient chỉ đổi theo trục dọc nên
  một dải `GRAD_W` = 2px kéo ngang ra là **đúng từng pixel**, còn vạch thì rộng
  đúng `line_w` = 8px. Sau khi vá: `2×1920` + `8×1920` + một tấm chữ kín khung
  = **8,4 MB** một thẻ chữ, tức 5 thẻ về lại **42 MB** — bằng mức trước khi có
  preset. Bản render đo lại ở 7 mốc: lệch nhiều nhất **1/255** ở màu nền (làm
  tròn khi nén), số pixel hồng của vạch trùng khít.

  Ảnh hẹp thì phải nói rõ đặt ở đâu: mỗi lớp mang thêm `box = [x, y, w, h]`
  (pixel khung 1080×1920) trong plan. `overlay_items()` bên engine đọc `box`
  và `dims_of()`, rồi `ov_chain()` **tự thêm một bước `scale`** vì nó đã so
  `(w, h)` với `src_wh` — không phải viết thêm gì. Thẻ chữ thường không có
  `box` và vẫn đi nguyên đường cũ (`0, 0, W, H`).

- **`box` là bản khai DUY NHẤT về chỗ đặt — JS không tính lại một con số
  nào.** Bản vá đầu tiên có một hàm `fxLineX()` bên JS chép lại công thức của
  `line_x()` bên Python; nó đúng, nhưng đến preset `card` thì hết đường: bố cục
  của thẻ phụ thuộc **số dòng chữ thật sự**, mà số dòng thì chỉ Pillow biết.
  Nên giờ mọi lớp trả `box` trong gói meta, `GET /api/text-fx?j=<style>` trả
  cả bộ trong **một** lần gọi (ba lần gọi riêng thì ba lớp nhảy vào chỗ lần
  lượt, nhìn như hình bị giật), và `FXBOX` cache theo đúng chữ ký tấm PNG —
  cùng cách giải với `textWrapW()`. Đo được: box server và `getBoundingClientRect()`
  của cả ba lớp trùng nhau **từng pixel** (`82/872,5/916/176` · `132/902,5/106/102`
  · `288/902,5/660/116`).

  `FXLAST` giữ bộ box gần nhất **của từng clip**: trong lúc chờ số mới, giữ chỗ
  cũ thay vì trả `null`. Trả `null` là cả ba lớp bung ra phủ kín khung rồi thu
  lại — kéo một thẻ chữ là nó chớp liên tục.

- **Khung chọn lấy box của lớp `sel`, nhưng box phủ kín khung thì phải rơi về
  đường đo alpha.** `card` khai `sel: "bg"` (thứ người dùng kéo là cả cái thẻ),
  `quote` khai `sel: "text"` — mà lớp chữ của `quote` **vẫn là tấm kín khung**,
  nên lấy thẳng box của nó ra thì khung chọn ôm cả màn hình và căn lề thành vô
  nghĩa. Đã sụp đúng như vậy: đổi từ `card` sang `quote` cho ra
  `{l:0, t:0, w:100, h:100}`. `clipFrame()` giờ chỉ dùng box khi nó **không**
  phủ kín khung. Đo lại: `quote` → `l 21,25 · w 62,5` (ôm sát chữ), `card` →
  `l 7,59 · w 84,81` (ôm cả thẻ), và căn giữa ngang cho `card` ra tâm đúng
  `50,00`.

- **`el._clip` của cả ba thẻ `<img>` trỏ tới clip THẬT.** Mọi chỗ khác trong
  bàn dựng tìm thẻ theo `el._clip === c` (`ovStyleDirty`, `syncOvEl`,
  `ovSelEl`, `syncOvFields`); đổi sang một clip ảo là ba lớp cùng rớt khỏi tầm
  ngắm của chúng. Clip ảo chỉ được dựng **trong `paintOverlays()`**
  (`fxPartClip()`), mỗi frame một lần — ba object nhỏ là không đáng kể, còn giữ
  sẵn thì phải đồng bộ lại mỗi lần kéo clip.

- **`ovElOf(c)` trả về lớp `text`, không phải lớp đầu tiên.** Khung chọn, hộp
  alpha (`textBBox`) và mọi phép căn lề đều đo trên thẻ này. `.find()` trần trả
  về lớp `bg` — mà lớp đó **luôn là cả khung**, đo ra một hộp 100×100% và căn lề
  thành vô nghĩa. Đo sau khi vá: khung chọn ra `l 21,25 · w 62,5%`, trùng đúng
  bbox chữ đọc từ PNG (232..904 / 1080).

- **URL của lớp `bg` phải cắt gói giống hệt server** (`{fx, fxop, text}`).
  `render_text_png()` bỏ hết phần kiểu chữ cho lớp này vì gradient không dính gì
  tới chữ — hai bên cắt khác nhau thì mỗi lần gõ một chữ là một lần cache miss,
  và mọi thẻ chữ dùng chung một preset lại vẽ lại cùng một tấm gradient. Cùng lý
  do, `ovStyleDirty()` **bỏ qua** lớp `bg`.

- **Độ đục của nền là một ô riêng (`fxop`, mặc định 80%), không phải hằng số.**
  Bảng stop trong Figma khai 100% từ mốc 30% trở xuống, tức tím đặc che kín cảnh
  bên dưới — trong khi bản thiết kế thì vẫn nhìn rõ thành phố phía sau. Chênh
  lệch đó nằm ở độ đục của layer, thứ không đọc được từ ảnh chụp bảng màu, nên
  để người dùng chỉnh thay vì đoán một con số rồi chôn vào code.

Kiểm chứng — render thật rồi trích frame, và đo song song trên trình duyệt:

| mốc | bản render | khung xem thử |
|---|---|---|
| 0,5s (trước clip) | không lớp nào | cả ba `display:none` |
| 1,15s | nền đáy `(156,159,173)`, đỉnh khung không đổi | `bg` opacity 0,30 · dy −7,16px |
| 1,45s | vạch hồng hiện (1792 px) | `line` bắt đầu, dy −7,16px |
| 1,75s | chữ vào được 27.595/29.931 px | `text` dx −9,41px |
| 6,8s | — | cả ba cùng mờ 0,40 |
| 7,4s | sạch khung | cả ba `display:none` |

Số của khung xem thử suy ngược ra `PVH/PVW = 348/196 = 1,776` — đúng 1920/1080,
tức hai bên cùng một hệ quy chiếu. Màu nền đáy đo được `(55,42,90)` khớp phép
tính tay `(55,6 · 41,6 · 91,5)` trong sai số nén.

### Bề ngang thẻ chữ: `w = 0` là tự ôm chữ

Thẻ chữ mới tạo có `w: 0` — **ô wrap tự bằng đúng độ dài chữ**. `text_render.py`
xuống dòng ở 94% khung (`AUTO_MAX`) rồi thu ô lại bằng dòng dài nhất, và trả về
bề ngang đó trong gói JSON (`"w": 57.31`).

Nhờ vậy khung chọn trên khung xem thử **bằng đúng chữ** ngay từ lúc thêm, và kéo
hai tay nắm hai bên là chữ xuống dòng ngay chứ không phải kéo qua một khoảng
trống vô hình trước. Kéo tay nắm ghi một số cụ thể vào `w` (thoát chế độ tự
động); gõ `0` vào ô "Bề ngang (%)" trong popup **Kiểu chữ…** là quay lại tự động.

Bề ngang đó chỉ Pillow mới biết (phụ thuộc font, độ đậm, cỡ chữ), nên web UI hỏi
`GET /api/text-measure?j=<style>` — cùng cache với `/api/text-preview` ở server
(`TEXT_CACHE` giữ cả bytes lẫn meta) nên không vẽ lại ảnh lần hai. Kết quả cache
ở `TXWCACHE` theo đúng chữ ký của tấm PNG. Đo được: "Công ty của Musk bắt đầu
bán internet vệ tinh" → ô wrap 80.83%, hộp alpha đo trên trình duyệt 81.5% (sai
số 1/108 do textBBox lấy mẫu ở 108×192).

**Thẻ chữ cũ giữ nguyên `w = 84`.** Đổi mặc định của `TEXT_DEF` thành 0 sẽ đổi
chỗ xuống dòng của mọi thẻ chữ đã lưu, tức video cũ render lại ra khác — chỉ thẻ
**mới** mới vào chế độ tự động.
