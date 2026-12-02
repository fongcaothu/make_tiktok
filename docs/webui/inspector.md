# Bảng Thuộc tính, căn lề, icon, ô màu

## Một dòng cho một điều khiển

Mỗi ô là icon + giá trị, không có dòng nhãn riêng (`ctl()` / `numCtl()` /
`selCtl()` trong `static/app.js`), mọi ô cao 32px. Nghĩa nằm ở: giá trị tự đọc được,
`title=` trên cả ô, `aria-label=` trên ô nhập.

- Selector phải đeo đủ `#p-deck .insp.compact` (CSS cũ `.insp>div` thắng tên lớp
  trần → ô thành cột 48px).
- Ba nút cắt là `display:flex`, không thừa `display:grid` của nút icon.
- Tiêu đề bảng là **hai tab** (Thuộc tính / Chuyển cảnh), không còn `selChip()`.
  Cẩn thận `drawHookTrack()` có dòng `const img = hookImgURL()` cùng thụt lề với
  `drawInspector()` — đừng xoá nhầm.

## Hai nhóm, một thứ tự

Cảnh chính, B-roll, Thẻ chữ dùng chung bố cục (`grp()` vẽ tiêu đề nhóm):

| nhóm | chứa |
|---|---|
| **Cơ bản** | Cỡ · Bo góc · Cắt tỷ lệ · (chữ: Nội dung, Cỡ chữ, Màu, Kiểu chữ…) · (video: Điểm bắt đầu, Âm lượng gốc) |
| **Chuyển động** | (cảnh: Chuyển động) · Hiệu ứng vào · Hiệu ứng ra · Thời lượng hiệu ứng |

Thêm ô thì sửa **cả** `drawInspector` lẫn `drawOvInspector`.

- Cảnh chính không có ô "Nguồn cảnh" (dùng ✕ + nhãn track) và "Căn khung" (dùng
  thanh Căn lề; `s.align` vẫn trong plan).
- Tên chuyển động hiện tiếng Việt (`MOTION_LBL`), giá trị gửi là khoá engine.

## Căn lề và căn đều — `alignApply()`

Sáu lệnh căn lề + hai lệnh căn đều cho cảnh chính, b-roll, thẻ chữ.

| chọn | mốc |
|---|---|
| 1 clip | khung Preview |
| ≥ 2 clip | clip diện tích lớn nhất (đứng yên); hoà thì `bigger()` phá bằng bề ngang rồi thứ tự chọn |

- Căn đều cần ≥ 3 clip (`DIST_MIN`), nút mờ khi thiếu. Rải theo **tâm**, hai
  clip ngoài cùng đứng yên. Khoảng rải < 0,1% thì báo, không đụng.
- Cả hai đi qua **một** `nudgeClip(k, c, d, vert)`: đọc hộp từ `clipFrame()`,
  cộng độ lệch vào neo `x`/`y`.
- Thẻ chữ: đẩy luôn `el._bb` theo (PNG vẽ lại sau 180ms + một vòng server).
- `ovStyleDirty()` gom theo **tập** (`ovDirty`), một timer — bản single-flight
  cũ chỉ vẽ lại clip cuối.
- Khoá cache bề ngang là `textWKey()` (style **bỏ x/y**); gửi `textKey` (có
  x/y) lên server để làm ấm cả cache PNG.
- Chưa đo xong thì `clipFrame()` trả `null` và `alignApply()` báo thử lại — không
  căn trên hộp tạm.
- Cảnh chính qua `sceneMakeCustom()` trước (như `ovDrag`).
- Không gọi `commitHist()` tay — `savePlanSoon()` gom 700ms.
- Thanh tự ẩn khi vùng chọn không có clip căn được.

## Icon

Inline SVG stroke (`ICO` + `ic()` trong `static/app.js`), không emoji. Icon tĩnh trong HTML khai
`data-ico="<tên>"`, `initIcons()` đổ ruột.

1. Nút chỉ có icon **bắt buộc** `title=` + `aria-label=`.
2. Nghĩa mơ hồ thì giữ chữ ("Vừa khung", "Tạo clip", "Folder"). Ba nút đầu thanh
   Timeline chỉ icon: `news`, `retime`, `fitvoice` — đừng dùng `refresh` cho
   "Tính lại timing".
3. Hai icon cạnh nhau phải phân biệt ở 15px (nhân đôi có dấu `+`).

Nút icon + chữ phải `display:inline-flex` (`.btnic` hoặc `button:has(>.ic)`).

## Ô chọn màu

`colorField(id, val, sw)` + `bindColor()` cho màu chữ, viền, nền. Hàng property
gọi `full = false` (chỉ ô màu nhỏ); popup Kiểu chữ có bảng 14 màu + ô hex
(`normHex()` nhận `#abc`, `abc`, `#AABBCC`; sai thì bỏ qua) + bảng màu hệ thống.

- `bindColor()` gọi **sau** vòng bind chung của popup.
- Đổi màu **không** qua `redraw()` (dựng lại hàng property, vứt popover đang
  mở) — dùng `redrawKeepInsp()`. `redraw()` = `drawInspector()` +
  `redrawKeepInsp()`.
- Chặn `mousedown` trong popover (trừ `input`) để giữ `:focus-within`. Test bằng
  `el.click()` không bắt được lỗi này.
- Popover `position:fixed` (`#insp` `overflow:hidden`), `placePop()` đặt toạ độ,
  tự lật khi hết chỗ.

## Thẻ chữ

Mặc định Montserrat Bold (`templates/khongsocho/fonts/Montserrat[wght].ttf`, font
biến thiên). Chỉnh: font, độ đậm, cỡ, màu, căn dòng, X/Y, bề ngang, giãn dòng,
viền, đổ bóng, nền (màu + độ đục + đệm + bo), IN HOA. Xem thử dùng **chính PNG
engine dùng** (`/api/text-preview`).
