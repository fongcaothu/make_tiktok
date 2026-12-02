# Bàn dựng — timeline và kho source

## Bảy layer

Xếp từ trên xuống đúng thứ tự chồng lớp của hình:

| layer | nội dung | thao tác |
|---|---|---|
| **Hook** | thẻ tiêu đề (vài giây đầu) + vạch nguồn (suốt video), chung một track | kéo dài, đổi chỗ, sửa chữ, đổi mẫu |
| **Chữ** | thẻ chữ phủ lên hình | thêm/cắt/kéo/nhân đôi, nội dung, kiểu chữ, hiệu ứng vào–ra |
| **B-roll** | ảnh/video chèn đè lên cảnh | như Chữ, thêm vị trí và cỡ |
| **Cảnh chính** | cảnh ảnh/video nối tiếp | kéo đổi chỗ, cắt, đổi độ dài, chuyển động, căn khung |
| **Nền** | ảnh nền thay viền blur | đổi ảnh, xoá (về blur) |
| **Giọng** | giọng đọc | cắt nhiều clip, kéo hai đầu, volume |
| **Nhạc** | nhạc nền | như Giọng, tự bám độ dài video |

Bấm để chọn, bảng Thuộc tính bên phải đổi theo (xem
[`inspector.md`](inspector.md)).

## Kho Source — cột trái

Liệt kê `curInfo.sources` (nhóm source của `collect()`), kèm số cảnh đang dùng.

- **Lưới ô vuông, không hiện tên file** (tên máy đặt, vô nghĩa). Tên đầy đủ ở
  `title=` và `aria-label` của nút xoá. 5 cột (4 trên điện thoại).
- Huy hiệu: loại file góc trên-trái (`srcIcon()`: `img`·`vid`·`mic`·`music`),
  số cảnh dùng góc dưới-phải (khi ≥1), ô chưa dùng mờ (`.unused`).

| thao tác | việc |
|---|---|
| bấm ô | nối thành cảnh cuối (`appendSrc`) |
| kéo ô lên một clip | đổi nguồn của clip đó (mục dưới) |
| kéo ô ra chỗ trống | Cảnh chính: nối cuối · B-roll: clip mới tại chỗ thả (`freeSlotAt`) |
| 🗑 | bỏ file khỏi project, hỏi lại, xoá luôn cảnh dùng nó |
| Thêm file | `<input type=file multiple>` |
| 🔗 | popup `pickSrc()` |
| kéo từ Finder / Ctrl+V | vào thẳng bảng |
| ‹ | thu gọn còn dải 42px (localStorage) |

Bẫy đã gặp:

- **Chiều cao hàng phải khai rõ.** `aspect-ratio:1` không đủ — hàng bị đo
  ~20px và chồng lên nhau. Dùng số cột cố định +
  `grid-auto-rows: calc((100cqw − 20px)/5)`, dòng `grid-auto-rows:44px` trước đó
  làm dự phòng. **Không** nhét `var()` vào `calc()` đó (lỗi computed-value rơi
  về `auto`, không lùi về dự phòng).
- `container-type:inline-size` đặt ở `.srcbody`, không ở `.srclist`.
- `.srcempty` cần `grid-column:1/-1`.
- Bản điện thoại (kho được mượn vào popup): nút 🗑 cần `min-height:0`;
  `body.srcmodal .srclist{max-height:none}`.
- Xoá source chuyển file vào `_src_backup/` (`delete_sources()`); server chỉ
  nhận tên trần đang nằm trong `collect(folder)[3]`. Bỏ file thì bỏ cả cảnh dùng
  nó.
- `drawSourceBox()` chốt bằng chữ ký `SRCSIG` (tên + số lần dùng) — không vẽ lại
  mỗi frame kéo.
- Con trỏ trong kho thì Ctrl+V ra Cảnh chính (`MOUSESRC`); các đường nạp file
  truyền thẳng `.trk.src` cho `takeDropped()`.
- Cột tự bắt `dragover`/`drop` (`stopPropagation`).
- Đổi bề ngang cột phải gọi `relayout()` (`syncLabW` → `fitZoom` →
  `redrawTracks` → `pvZoomClamp/Apply` → `buildOverlayEls` → `paintStage`).
- Bề ngang `--srcw` = `clamp(224px,18vw,300px)`. 821–1180px: cột 190px và bảng
  Thuộc tính tụt xuống; dưới 820px xếp dọc, kho source trên cùng.

### Kéo ô thả lên clip = đổi nguồn

Chỉ `src` đổi; độ dài, chỗ đặt, lằn, chuyển động, hiệu ứng, chuyển cảnh giữ
nguyên.

| thả lên | việc |
|---|---|
| clip Cảnh chính | `swapScene()` |
| clip B-roll | `swapBroll()` — chép sang `_broll/` rồi đổi `src` |
| track khác | không làm gì, nhãn nói rõ |

- Video ngắn hơn clip → **từ chối**, không cắt clip (nhãn bám con trỏ báo số
  giây). B-roll đo độ dài **trước** khi chép file.
- Đổi `src` b-roll phải xoá `cut_of`.
- Clip dưới con trỏ tính bằng **toạ độ**, không `e.target` (`.grip` đè hai
  đầu). Lằn b-roll đọc theo class `.compact` giống `drawOvTrack()`.
- Chuyển động: video → `still`; ảnh giữ kiểu cũ, trừ khi cảnh cũ là video thì
  lấy `(MENUS[name] || ['still'])[0]`.
- Thumbnail `draggable="false"`. Cột source bỏ qua `dragover` của chính nó khi
  `SRCDRAG`.
- Dấu hiệu `.swaphot` trên clip đích (không dùng `::before`/`::after` — đã có
  việc).
- Điện thoại không có đường này; b-roll đổi ảnh bằng nháy đúp.

## Nhãn layer: mắt · khoá · thu gọn

Sau vạch ngăn với dấu `+` (thêm nguồn).

| nút | việc |
|---|---|
| 👁 | ẩn layer khỏi **cả** preview **lẫn** video xuất |
| 🔒 | chặn mọi thao tác trong layer |
| ⌄ | rút track còn dải 18px |

Mắt có ở mọi layer:

| tắt | render |
|---|---|
| `src` | `run_one()` gửi plan rỗng (sau `save_plan`) |
| `bg` | `--no-bg`, vẽ lại viền blur |
| `hook` | bỏ cả hook lẫn vạch nguồn |
| `broll` / `text` | mảng rỗng |
| `audio` | ghi rõ `voice: []`, `music: []` (thiếu khoá thì engine phát `voice.wav`) |

Mắt/khoá lưu trong `_plan.json` (`layers`); thu gọn lưu localStorage.

## Thời gian chỉ sửa trên timeline

Không có ô nhập giây nào, kể cả ô tổng. `planTotal()` luôn bằng `autoTotal()`
(layer dài nhất), `deckinfo` nói layer nào quyết định. Ô số duy nhất: **"Cắt từ"**
của cảnh video.

| kéo | kết quả |
|---|---|
| cả clip | đổi `at` |
| hai đầu | đổi `dur`; đầu clip tiếng đổi luôn `in` |
| vạch giữa hai cảnh | trái dài ra bao nhiêu phải ngắn đi bấy nhiêu |
| vạch cuối Cảnh chính | kéo dài cảnh cuối |

- "Vừa khung" luôn thấy ít nhất `FIT_MIN` = 40s. Bề ngang track tối thiểu bằng
  khung nhìn (`viewW()`), thước kẻ hết bề ngang.
- Zoom chặn ở `ZOOM_SPAN` = 20s. Thanh cuộn ngang giấu hẳn.

## Phím tắt

Chỉ khi chuột trong `#p-deck`, không gõ trong ô nhập, không có popup
(`deckKey()`).

| phím | việc |
|---|---|
| Space | phát / dừng (`preventDefault` ở `keydown`) |
| Ctrl/⌘ Z | hoàn tác |
| Del / Backspace | bỏ clip / vùng chọn |
| Ctrl/⌘ C · V | chép / dán cả clip |
| mũi tên | dịch b-roll / chữ 1% (Shift 0,25%) |

**Hoàn tác** chốt theo nhịp tự động lưu (700 ms). Không chụp chỗ đang chọn và
chữ nguồn (đã ghi `nguon.png`). Chưa có redo.

## Xoá trên clip, đổi nguồn ở nhãn track

- Bỏ clip: ✕ trên clip (`.blkdel`, chỉ hiện trên clip đang chọn). Hook không
  có ✕. ✕ trên clip giọng/nhạc cuối cùng gỡ hẳn file, có hỏi.
- Thêm/đổi nguồn layer: bấm nhãn track (Nguồn → `pickSrc()`, Giọng → tạo lại,
  Nhạc → đổi bài, Chữ → thêm thẻ, B-roll → chọn ảnh, Nền → chọn ảnh).
- Đổi nguồn một clip: nháy đúp.

| layer | thanh công cụ |
|---|---|
| Cảnh, B-roll, Chữ | ba nút cắt · `⧉+` nhân đôi · `⧉` chép thuộc tính |
| Giọng, Nhạc | ba nút cắt |
| Nền | ↻ |
| Nguồn, Hook | trống |

`#alignbar` (chỗ đặt trên khung) nằm trong bảng Thuộc tính; `#sceneacts` (dải
thời gian) nằm trên thanh công cụ Timeline. `.cliptools` tự ẩn (`.off`) khi
không có gì căn.

## Chọn nhiều clip

`MULTI` giữ **tham chiếu**, không chỉ số (mảng bị sort/splice). `selItems()` trả
`MULTI` hoặc clip đang chọn — cắt, xoá, dán thuộc tính chạy cho cả vùng chọn.

| thao tác | việc |
|---|---|
| Ctrl/⌘ + bấm | thêm/bớt |
| kéo ở chỗ trống | khung chọn, kể cả khác track |
| bấm suông chỗ trống | đặt thanh trắng + bỏ vùng chọn |

- Lằn Thời gian loại khỏi quét chọn (nó dùng để tua).
- Cờ chặn click sau khi quét tự xoá bằng `setTimeout(…, 0)`.

## Tua

| cử chỉ | việc |
|---|---|
| kéo thước Thời gian | tua liên tục |
| kéo đầu kim (`.ph::before`) | tua liên tục |
| bấm chỗ trống | đặt thanh trắng |
| kéo chỗ trống | quét chọn, không tua (`bandDrag()` dựng khung sau 4px) |

- `.ph` là `pointer-events:none`, riêng `::before` là `auto`. `phDrag()` uỷ
  quyền từ `#tracks` (ruột bị dựng lại).
- Đầu kim neo bằng `margin-left` px chẵn, **không** `translate(-50%)` + `rotate`.

## Chép / dán thuộc tính

| loại | chép |
|---|---|
| Cảnh chính | `motion`, `align` |
| B-roll | `scale`, `anim_in`, `anim_out`, `adur` |
| Chữ | hiệu ứng + khoá kiểu chữ (`TEXT_DEF`) |

`NOT_PROP` loại khoá danh tính: `text`, `src`, `png`, `at`, `dur`, `lane`, `in`,
và `x`/`y`. Nút Dán chỉ hiện khi clip cùng loại.

## Chép / dán cả clip

Giống nhân đôi (`dupScene` / `dupOv`) nhưng bản chép sống qua nhiều lần dán.
Cảnh chính chèn sau cảnh đang chọn; B-roll/Chữ neo vào thanh trắng, giữ khoảng
cách giữa các clip, lằn qua `freeLaneAt()`. Giọng/Nhạc không dán.

## Ba nút cắt

SVG hai khối + vạch cắt, nửa bị vứt `opacity .28` (khác nhau từ mảng khối —
icon ngoặc `[` `][` cũ không phân biệt được). `⧉+` nhân đôi phải có dấu `+` để
khác `⧉` chép thuộc tính.

| nút | giữ lại |
|---|---|
| khối trái mờ | phải |
| cả hai đậm | cả hai |
| khối phải mờ | trái |

`cutOne(k, c, mode)` lo cả ba kiểu và năm loại clip; `cutSel(mode)` cho vùng
chọn. Cảnh video và clip tiếng có `in`: bỏ phần trước thì `in += off`. Thanh
trắng phải cách hai đầu ≥ `MIN_SEG` (0,6s).

## Dấu hiệu khi chọn / kéo

| dấu hiệu | trả lời |
|---|---|
| viền 2px + quầng, `z-index:6` | clip nào đang chọn |
| `.grip.selg` | kéo được ở đâu |
| `#dragtag` | thả ra được gì (chỗ duy nhất hiện số giây) |

- Tay nắm 22% / 45% khi rê track / 100% trên clip chọn. `redrawSelection()` bật
  tắt `.selg` trực tiếp, không vẽ lại track.
- Vạch Cảnh chính `i` sáng khi cảnh `i` hoặc `i-1` được chọn.
- `#dragtag` `position:fixed`, nằm ngoài `<main>`; đường thả file tự cập nhật
  toạ độ (`dragover` không bắn `mousemove`).
- `.lanehl` (lằn đích khi kéo dọc) vẽ **sau** `drawOvTrack()`.
- Track nhận file từ Finder: `classList.contains` trên `['br','src','aud']`.
