# Khung xem thử, phóng to, bản điện thoại

## Phóng to khung xem thử — Ctrl/⌘ + lăn chuột

Điểm dưới con trỏ đứng yên; Ctrl/⌘ + kéo để di chuyển; nhãn `%` bấm về 100%.
Chỉ là kính lúp — plan không đổi.

- Làm bằng `transform` trên `#stage`, không đổi `--pvw`.
- `PVW`/`PVH` đọc bằng **`offsetWidth`**, không `getBoundingClientRect()` (rect
  đã nhân zoom → biên độ hiệu ứng nhân hai lần). `clipFrame()` và
  `paintOvEdit()` đọc `offsetHeight`.
- `.stagecol` `overflow:hidden` qua class `.zoomed` (`pvZoomApply()`).

## Toàn màn hình

Nút góc dưới-phải (đối xứng dock Phát), Esc hoặc bấm lại để thoát.

- Đưa cả `.stagecol` vào fullscreen (giữ nút Phát, đồng hồ, nút thoát).
- Phóng bằng kích thước thật (`height:100%; width:auto`), **không** `scale`.
- `fullscreenchange` gọi `relayout()`.
- Nút mang vỏ `.previewtools`, không vỏ nút Phát.
- Browser nhúng của Claude Code không cho `requestFullscreen()` — kiểm bằng
  Chrome/Safari thật.

## Popup

- `openModal()` **không** đóng khi bấm nền mờ — chỉ nút Đóng/Huỷ và Esc.
- `MODAL_BUSY` khi có job chạy: Esc không đóng, nút Đóng thành Huỷ;
  `closeModal(force)` cho vòng tiến độ đóng khi job xong.
- Mọi vòng hỏi tiến độ mở đầu bằng
  `if (!$('<id thanh>')) { clearInterval(tick); return; }`.
- Huỷ xong popup vẫn mở, giữ chữ và ảnh đang tích.

## Bố cục điện thoại — dưới 700px

Khối `@media(max-width:700px)` **đặt cuối `<style>`** (sau khối 820px có
`body{min-width:560px}`). Màn hình khoá `100dvh`:

| hàng | cao | chứa |
|---|---|---|
| 1 | 50% | Preview |
| 2 | `1fr` | Timeline |
| 3 | `auto` | bảng Thuộc tính |

- `.editor-top` thành `display:contents`, ba con xếp bằng `grid-row`.
- Kho source ẩn, mở bằng `#srcpop`. `openSourceBox()` **di chuyển** node
  `#sourcecol` vào popup (không clone); `closeModal()` gọi `srcRestore()`
  **trước** khi dọn `#modalroot`.
- Chỉ Cảnh chính mở, sáu layer kia thu gọn (`.trk.compact`), trạng thái trong
  Set riêng `MFOLD` (không ghi localStorage); `foldSet()` chọn theo `isPhone()`.
- Chỉ `.deckbar` cuộn ngang.
- Bảng Thuộc tính thành một hàng ngang cuộn được; `.fgrouphd` thành vạch dọc.
- `--labw` 148px.

## Chạm → chuột: `initTouchDrag()`

Dịch `touchstart/move/end` thành `mousedown/move/up` đúng toạ độ (không viết lại
bằng Pointer Events).

| ràng buộc | thiếu thì |
|---|---|
| chỉ `isPhone()`, chỉ một ngón | hai ngón là zoom |
| chỉ trên `DRAG_NOW` / `DRAG_HOLD` | không cuộn timeline được |
| `mousedown` bắn vào đúng phần tử | `clipDrag()` đọc `e.currentTarget` |
| chừa `CLICK_SEL` | `preventDefault()` nuốt click |

| nhóm | gồm | nếp |
|---|---|---|
| `DRAG_NOW` | thước, tay nắm cắt, lớp phủ trên preview | kéo ngay, `touch-action:none` |
| `DRAG_HOLD` | thân clip | giữ 220ms mới kéo; nhúc > 9px là cuộn; bắt được thì `.holding` + rung 12ms |

## Chụm hai ngón — `zoomAt(f, clientX)`

Neo vào giữa hai ngón. Vẽ bằng `redrawTracks()` (gộp theo
`requestAnimationFrame`), `drawAll()` một lần lúc nhấc tay. Ngón thứ hai chạm là
huỷ kéo (`dropPend()` + `stopDrag()`), cờ `hushed`. Giới hạn `PXS` 2 →
`zoomMax()`. Zoom không làm bẩn plan.

## Cỡ chạm

| | desktop | mobile |
|---|---|---|
| nút phát | 30 | 40 |
| nút thanh timeline | 32 | 38 |
| ô Thuộc tính (`.ctl` và `<input>`) | 32/30 | 38 |
| nút cắt / căn lề | 28 | 36 |
| mắt · khoá · thu gọn, ✕ | 19 | 26 |
| tay nắm khung chọn | 9 | 22 |
| nút popup | 34 | 44 |

- `!important` cho `.stagecol>.pvctl button` và `.ctl`.
- Nút chỉ hiện khi rê chuột thành `opacity:1` (🗑 Home, 🗑 kho, mắt/khoá/thu gọn,
  `+`).
- Cố ý cắt: nút khoá khi đang tắt (đang khoá thì vẫn hiện); tay nắm của clip
  không chọn (`.grip{pointer-events:none}`); `+` trong track thu gọn.
- `#dragtag` nằm trên ngón tay (`clientY − 52`), ghim trong màn hình.
- Ô dán link ở Home tràn cả hàng.

## Khoá zoom trình duyệt

| lớp | chặn |
|---|---|
| `<meta viewport user-scalable=no>` | trình duyệt cũ (Safari iOS bỏ qua) |
| `html{touch-action:pan-x pan-y}` (trong media query) | chụm + nháy đúp |
| `gesturestart/change/end` → `preventDefault` | Safari cũ |

Thêm: chặn `touchmove` ≥ 2 ngón (`{passive:false}`), không chặn một ngón. Dùng
`pan-x pan-y`, không `manipulation`. `-webkit-text-size-adjust:100%`. Handler JS
đều hỏi `isPhone()`.
