# Lớp phủ: hook, nguồn, b-roll, thẻ chữ

## Hook và vạch nguồn

PNG alpha do `files/engine/tpl_render.py` vẽ theo `templates/<bộ>/spec.json`:

- **hook** — nền gradient + logo + tiêu đề, tự xuống dòng và thu nhỏ, mờ dần
  0,5s cuối.
- **nguồn** — vạch `Nguồn: <tên>` + logo, suốt video, ghi `nguon.png` ngay khi
  gõ.

Đổi thiết kế thì sửa `spec.json`, không sửa code.

- **Kênh chỉ còn một mẫu hook: `Gear1news`.** `HOOK_BO` chốt; `hook_templates()`
  chỉ trả bộ đó; `split_tpl()` kéo id cũ (`khongsocho:`, `dieucay:news`, `news`)
  về nó. `DEFAULT_BO = HOOK_BO` cho vạch nguồn — nhưng giữ **hai hằng số** (một
  bộ có thể chỉ có `hook`). Hai bộ cũ ở lại `templates/` cho plan cũ.
- Vạch nguồn `Gear1news` không có file nền: chữ Inter 38.95, lề trái 78,
  baseline 216; logo `logohead.png` dán riêng bằng `paste_logo()` ở `915,161`.
- Hook `Gear1news`: ô chữ `860×248` ở `110,1158`, Montserrat ExtraBold 48/62,
  IN HOA, thu nhỏ tới 34px. Nền `bg_hook_g1.png` xuất từ Figma đã có alpha.
- `khongsocho/hook-bg.png` xuất từ Figma; `make_bg.py` ghi ra `hook-bg-v1.png`,
  không đè nó.

Lấy nền mới từ Figma:

- Export kèm nền canvas `#1E1E1E` đặc → phải gỡ ra alpha: lấy `max` của ba cận
  dưới (alpha nhỏ nhất cho màu hợp lệ, alpha gradient từ
  `get_design_context`, cận tính lại trên nền gradient **đo ở hai mép
  trái/phải của bản export**), rồi giải ngược màu. Dán lại lên `#1E1E1E` phải ra
  bản gốc (sai ≤ 1/255).
- `y` tiêu đề trong `spec.json` ≠ `y` ô chữ Figma: Pillow neo theo ascent, Figma
  căn giữa line-height — lệch `(line_height − (ascent + descent)) / 2`
  (Montserrat ExtraBold 48/62: +1, nên Figma `1158` ghi `1159`).

## B-roll và Chữ — một cơ chế

Một PNG alpha hiện trong một khoảng thời gian, có hiệu ứng vào và ra.

| | ảnh từ | cất ở |
|---|---|---|
| B-roll | file người dùng chọn (ảnh hoặc video) | `_broll/` |
| Chữ | `text_render.py` vẽ bằng Pillow | `_text/` |

Thư mục `_` nên `collect()` không quét.

## Tách nền b-roll

Nút **Tách nền** / **Trả nền gốc** cho clip b-roll là ảnh, chạy cho cả vùng chọn.

- Dùng Vision của macOS qua `files/engine/cutout.swift` (`allInstances`), ~0,8s,
  không model, không mạng. Không dùng `rembg` (176 MB + onnxruntime).
- Bản dịch ở `~/Library/Caches/make_tiktok/bin/`, tên mang cỡ + mtime mã nguồn
  (sửa `.swift` thì tự dịch lại). `/api/init → cutout.ready`; thiếu `swiftc`
  thì nút khoá.
- Đã tách thì **không còn ô Bo góc** (`alphamerge` ghi đè alpha → nền hiện
  lại); `c.round = 0`, `upd()` hỏi `if ($('ovRad'))` trước.
- Bản tách ghi `_broll/<tên>-tachnen.png`, gốc giữ nguyên; Trả nền gốc đổi lại
  `src` từ `cut_of`. Nhận ra bản tách bằng **tên file** (`CUT_SUF` JS =
  `CUTOUT_SUF` server).
- Server chỉ nhận file nằm ngay trong `_broll/` của folder đó (`src.parent != d`).
- Không có chủ thể → `cutout.swift` thoát mã 3, server báo câu rõ ràng; vùng
  chọn thì clip hỏng được nêu tên, clip khác vẫn tách.

## Kéo clip giữa Cảnh chính và B-roll

| chiều | bỏ | thêm | file |
|---|---|---|---|
| Cảnh chính → B-roll | `motion`, `align`, `in` | `x`, `y`, `scale`, `lane` | gốc → `_broll/` |
| B-roll → Cảnh chính | `x`, `y`, `scale`, `lane` | `motion`, `align`, `in` | `_broll/` → gốc |

- Sang b-roll: `at` = thời điểm dưới con trỏ; về cảnh chính: chèn trước/sau
  cảnh dưới con trỏ.
- Ngưỡng bắt đầu kéo đo **cả hai trục**.
- `add_sources()` nhận lại file cũ nếu trùng tên và nội dung (như
  `add_broll()`).

## Lằn (lane)

Mỗi clip có `lane` (mặc định 0). Track cao `số lằn × LANE_H` (b-roll 40px, chữ
36px). Lằn cao vẽ đè lên.

- **Trong một lằn clip không chồng nhau.** Kéo ngang trượt sát hàng xóm rồi
  dừng. Kéo dọc đổi lằn; quá lằn cuối một bậc là lằn mới; lằn rỗng tự dồn
  (`laneCompact()`).
- `laneWindow(arr, c)` — khe trống chứa clip (tính từ vị trí hiện tại).
  `laneFree(arr, c, ln, at, dur)` — lằn đích còn chỗ không. `laneFix(arr)` —
  lúc nạp plan, đẩy clip chồng sang lằn trống.
- `clipDrag()` tính lại `bounds()` mỗi frame, đổi lằn **trước** rồi mới kẹp
  thời gian.
- Clip mới: `freeSlot()` đặt tại thanh trắng, lằn trống đầu tiên.
- **Thứ tự mảng là thứ tự chồng lớp** — sắp theo `(lane, at)` (`byLaneAt`,
  `ovSort()`), và `overlay_items()` bên engine **sắp lại** theo đúng khoá đó.
- `lane` phải có trong `CLIP_KEYS` (không thì `ensure_texts()` làm rơi).

## 18 hiệu ứng vào / ra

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

Hướng là hướng di chuyển. Biên độ gốc: ngang 14% bề ngang, dọc 6% chiều cao,
nhân `k`. Đường cong trên `q` (1 = lệch hẳn, 0 = đúng chỗ): `cubic` = `q³`,
`quint` = `q⁵`, `back` = `2.70158·q³ − 1.70158·q²` (vượt đà, min ≈ −0,088).

**Khai hai nơi, phải trùng**: `OV_FX` + `OV_EASE` trong `make_tiktok.py` và
trong `static/app.js`. Kiểm: đánh giá `ov_expr()` bằng Python ở vài mốc `t` rồi so
với `ovAt()` trong trình duyệt (lệch phải < 1e-4).

**Đừng thêm phóng to / lộ dần**: `scale` không đổi cỡ theo frame được, `crop`
chốt bề ngang, `geq` quá chậm.

## Đặt vị trí — chỉ kéo trên khung xem thử

Không có ô Ngang/Dọc (thẻ chữ có trong popup Kiểu chữ…). Bấm clip → thanh
trắng nhảy vào giữa clip, khung chọn trắng nét liền + viền đen mờ.

| thao tác | tác dụng |
|---|---|
| kéo lớp phủ | đổi vị trí, hút về giữa trong 1,2% |
| kéo góc | đổi cỡ b-roll (neo tâm) |
| kéo hai cạnh (thẻ chữ) | đổi bề ngang wrap |
| mũi tên | 1%, Shift 0,25% |

Khung chọn thẻ chữ theo vùng chữ thật (alpha đọc bằng canvas, bề ngang ô wrap).
Kéo xong đợi 180 ms mới xin ảnh mới.

## Bề ngang thẻ chữ: `w = 0` tự ôm chữ

Thẻ mới có `w: 0`: `text_render.py` xuống dòng ở 94% (`AUTO_MAX`), thu ô về dòng
dài nhất, trả `"w"` trong JSON. Web UI hỏi `GET /api/text-measure?j=<style>`
(cùng `TEXT_CACHE` với `/api/text-preview`), cache `TXWCACHE` theo chữ ký PNG.
Kéo tay nắm ghi số vào `w`; gõ `0` để quay lại tự động. Thẻ cũ giữ `w = 84` —
đổi `TEXT_DEF` là đổi render cũ.

## Preset hiệu ứng động của thẻ chữ

Ô **Preset** (nhóm Chuyển động, chỉ thẻ chữ): một clip nở thành nhiều lớp vào
lệch nhịp, ra cùng lúc.

**`quote`** — phủ kín khung:

| lớp | vẽ | vào | trễ |
|---|---|---|---|
| `bg` | gradient tím kín 1080×1920 | `fade_t2b` | 0 |
| `line` | vạch `#FF5089` 8px, cao bằng khối chữ | `move_t2b` | 0,6 |
| `text` | thẻ chữ | `move_l2r` | 1,2 |

**`card`** — tự co theo nội dung:

| lớp | vẽ | vào | trễ |
|---|---|---|---|
| `bg` | thẻ trắng bo **30px cố định**, đệm 50/30, khe icon–chữ 50 | `fade_r2l` | 0 |
| `icon` | PNG `files/engine/fx/`, 106×102, căn trên-trái | `fade_b2t` | 0,6 |
| `text` | Montserrat Bold 48/55, đen, wrap tối đa 677px | `fade_l2r` | 1,2 |

Thẻ: rộng `50 + 106 + 50 + <chữ> + 50`, cao `30 + max(102, <chữ>) + 30`; `x`/`y`
là tâm cả thẻ. Icon là PNG (Pillow không đọc SVG):

```bash
magick -background none -density 800 "<file>.svg" -depth 8 -strip files/engine/fx/<tên>.png
```

Luật:

- Trễ là **bội số của Thời lượng hiệu ứng**; clip ngắn thì
  `min(lag × ad, dur − 0,05)` (JS và `ensure_texts()` cùng công thức).
- **Engine không biết preset.** `ensure_texts()` nở clip thành nhiều mục plan,
  mỗi mục một PNG + `anim_in`. Bảng khai ở `text_render.py` (`FX`), `webui.py`
  đọc bằng `load_engine(TEXT_SCRIPT).FX` và đẩy sang JS qua `/api/init` — một
  nguồn duy nhất.
- `style` của preset ghi thẳng vào clip lúc chọn; bỏ preset vẫn giữ kiểu chữ.
- `quote`: `x = 52,5` (tâm ô chữ, vạch vẽ sang trái) để cụm 729px nằm giữa.
- **Lớp nền và vạch không được là PNG kín khung** — từng làm tab Chrome hết bộ
  nhớ (8,3 MB bitmap mỗi tấm). Gradient là dải `GRAD_W` = 2px, vạch rộng
  `line_w` = 8px, kèm `box = [x, y, w, h]` trong plan; `ov_chain()` tự `scale`.
- **`box` là bản khai duy nhất về chỗ đặt** — JS không tính lại.
  `GET /api/text-fx?j=<style>` trả cả bộ trong một lần gọi; `FXBOX` cache theo
  chữ ký PNG; `FXLAST` giữ box cũ trong lúc chờ (không trả `null`).
- Khung chọn lấy box của lớp `sel` (`card`: `bg`, `quote`: `text`), nhưng box
  phủ kín khung thì `clipFrame()` rơi về đo alpha.
- `el._clip` của mọi lớp `<img>` trỏ tới clip **thật**; clip ảo chỉ dựng trong
  `paintOverlays()` (`fxPartClip()`).
- `ovElOf(c)` trả lớp `text`, không phải lớp đầu.
- URL lớp `bg` cắt gói giống server (`{fx, fxop, text}`); `ovStyleDirty()` bỏ
  qua lớp `bg`.
- Độ đục nền là ô `fxop` (mặc định 80%).
