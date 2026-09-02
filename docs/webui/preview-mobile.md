# Web UI — khung xem thử, phóng to và bản điện thoại

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

### Bố cục điện thoại — dưới 700px

Một khối `@media(max-width:700px)` **đặt ở cuối `<style>`**, sau mọi media query
khác. Đặt trước khối `max-width:820px` thì `body{min-width:560px}` của khối đó
thắng và cả trang tràn ngang trên máy 375px — đã sụp đúng như vậy lần đầu.

Màn hình khoá đúng một `100dvh`, chia dọc làm ba:

| hàng | cao | chứa |
|---|---|---|
| 1 | 50% | Preview |
| 2 | `1fr` | Timeline |
| 3 | `auto` | bảng Thuộc tính, sát đáy |

Bốn điều phải để ý:

- **`.editor-top` thành `display:contents`.** Bảng Thuộc tính trong DOM là anh
  em của Preview và nằm **trên** timeline; không có cách nào khác đẩy nó xuống
  dưới timeline mà không đụng vào HTML. Ba con của `.editor-top` rơi thẳng vào
  lưới của `.deck` rồi xếp lại bằng `grid-row`.

- **Kho source bị ẩn hẳn**, đường vào là nút `#srcpop` (icon folder) cạnh nút
  Home trong `.previewtools`. `openSourceBox()` **di chuyển** node `#sourcecol`
  vào popup chứ không clone — clone thì mọi handler gắn trong `initSourceBox()`
  (bấm dòng, kéo thả, Thêm file) đều rơi mất. Vì vậy `closeModal()` gọi
  `srcRestore()` **trước** khi dọn ruột `#modalroot`, không thì cả bảng bị xoá
  hẳn và lần mở sau trống trơn.

- **Timeline mở sẵn mỗi Cảnh chính, sáu layer kia THU GỌN** — đúng cơ chế
  `.trk.compact` của bản desktop, dải 18px, bấm `⌄` là mở ra. **Không**
  `display:none`: ẩn hẳn thì không còn đường nào gọi layer ra, mà mở hết bảy
  layer trên một dải ~250px thì track nào cũng dưới 20px, không bấm trúng gì.

  Trạng thái này nằm ở một Set **riêng** (`MFOLD`), không dùng chung `FOLDED`:
  `FOLDED` ghi vào localStorage, dùng chung thì mở lại trên máy là bảy layer
  vẫn đang thu gọn theo cái đã bấm ở điện thoại. `foldSet()` chọn bộ nào theo
  `isPhone()`, nên **đường desktop không đổi một dòng nào**. `MFOLD` cố ý không
  ghi xuống đâu cả — nó là cách nhìn của một phiên trên màn hình hẹp.

- **Chỉ `.deckbar` cuộn ngang, không phải cả `.timeline-head`.** Cho cả hàng
  cuộn thì nút **Tạo clip** bị đẩy ra ngoài màn hình.

Bảng Thuộc tính đổi từ lưới hai cột sang **một hàng ngang cuộn được** — cách duy
nhất cho hết ~10 ô vào một dải cao 48px. Selector phải đeo đủ
`#p-deck .insp.compact` (cùng lý do với mục "Bảng Thuộc tính" bên dưới), và tiêu
đề nhóm (`.fgrouphd`) đổi từ một hàng tràn bề ngang thành một vạch ngăn dọc.

`--labw` xuống **148px**: đo được "Cảnh chính" 60px (chữ 9px) + dấu `+` 15px +
cụm hai nút 58px + đệm 12. Hẹp hơn là tên cụt thành "CẢNH CH…". `syncLabW()` đọc
lại số thật nên playhead vẫn khớp.

### Chạm → chuột: `initTouchDrag()`

Cả bàn dựng kéo bằng `onmousedown` + `mousemove`/`mouseup` trên `document`. Chạm
một ngón **không** sinh ra `mousemove` — trình duyệt chỉ sinh đúng một cú `click`
lúc nhấc tay. Nên trên điện thoại: thanh trắng không tua được, clip không kéo
được, và bốn tay nắm scale trên khung xem thử không làm gì cả.

`initTouchDrag()` dịch `touchstart/touchmove/touchend` thành `mousedown/mousemove/
mouseup` với đúng toạ độ. Không viết lại bằng Pointer Events: hàng chục handler
đang chạy tốt, mà đổi sang là **cả bản desktop phải kiểm lại**.

Bốn ràng buộc, thiếu cái nào cũng hỏng một thao tác khác:

| ràng buộc | thiếu thì |
|---|---|
| chỉ `isPhone()` và chỉ **một** ngón | hai ngón là cử chỉ zoom timeline |
| chỉ trên `DRAG_NOW` / `DRAG_HOLD` | chạm chỗ trống của track không cuộn timeline được nữa |
| `mousedown` bắn vào **đúng phần tử**, không phải `document` | `clipDrag()` đọc `e.currentTarget` để biết đang ở lane nào |
| chừa `CLICK_SEL` (nút, ✕, ô nhập) | `preventDefault()` ở `touchstart` nuốt mất cú click trình duyệt sinh sau đó |

**Hai nhóm, hai nếp — đây là chỗ quyết định cả cảm giác dùng:**

| nhóm | gồm | nếp |
|---|---|---|
| `DRAG_NOW` | thước Thời gian, tay nắm cắt, lớp phủ trên khung xem thử | kéo **ngay** khi chạm |
| `DRAG_HOLD` | thân clip | **giữ 220ms** mới kéo |

Thân clip phải giữ mới kéo vì vuốt để **cuộn timeline** là thao tác hay dùng
nhất trên điện thoại — kéo ngay thì lần vuốt nào cũng xê mất một clip đi chỗ
khác. Nhấc tay trước 220ms = một cú **chạm** = chỉ chọn clip (bắn `mousedown` +
`mouseup` liền nhau, đúng đường chọn của bản desktop). Nhúc ngón quá 9px trước
đó = đang cuộn, huỷ hẹn. Lúc đã bắt thì clip nổi lên (`.holding`) và máy rung
12ms — thiếu dấu hiệu đó thì 220ms im lặng giống hệt máy treo.

Kèm `touch-action:none` cho đúng nhóm `DRAG_NOW`: `preventDefault()` một mình
không đủ, iOS chốt hướng cuộn ngay từ `touchstart`. Thân clip thì **không** đặt
`none` — nó phải cuộn được.

Tay nắm khung chọn (`.ovbox b`) phóng từ **9px lên 22px** (và dịch offset về
−11px cho tâm vẫn nằm trên góc khung): 9px là cỡ của một con trỏ chuột, đầu ngón
tay không bao giờ trúng.

### Chụm / toả hai ngón để zoom timeline — `zoomAt()`

`setZoom(f)` neo vào **giữa khung**; chụm hai ngón thì phải neo vào **giữa hai
ngón**, nếu không thì chỗ đang nhìn trôi đi mất. `zoomAt(f, clientX)` đọc giây
đang nằm dưới điểm đó, đổi `PXS`, rồi đặt lại `scrollLeft` cho đúng giây ấy vẫn
ở nguyên chỗ.

Ba chỗ phải để ý:

- **Vẽ bằng `redrawTracks()`, không `drawAll()`.** Một cú chụm bắn ra hàng chục
  frame, mà `drawAll()` còn đồng bộ thẻ `<video>`/`<audio>` và vẽ lại kho
  source. `drawAll()` chạy đúng một lần lúc nhấc tay.
- **Gộp theo `requestAnimationFrame`.** `touchmove` bắn dày hơn nhịp vẽ của màn
  hình; không gộp thì mỗi frame vẽ lại timeline vài lần.
- **Ngón thứ hai chạm xuống là huỷ mọi thứ đang kéo** (`dropPend()` +
  `stopDrag()`), và cờ `hushed` giữ cho ngón còn lại sau khi nhả không bị hiểu
  thành một cú chạm mới.

Giới hạn vẫn là của bản desktop: `PXS` trong khoảng 2 → `zoomMax()` (khung luôn
còn nhìn thấy `ZOOM_SPAN` = 20 giây). Zoom **không** làm bẩn plan — `drawAll()`
không gọi `savePlanSoon()`, đúng như nút zoom của bản desktop.

### Cỡ chạm và những nút chỉ hiện khi rê chuột

Đầu ngón tay che một vùng ~9mm; dưới 36px là bấm trượt. Mọi con số dưới đây chỉ
**phóng to** một nút đã có — không nút nào đổi chỗ, đổi hình hay đổi việc, để ai
quen bản máy vẫn tìm đúng chỗ.

| | desktop | mobile |
|---|---|---|
| nút phát | 30px | **40px** |
| nút thanh công cụ timeline | 32px | **38px** |
| ô trong bảng Thuộc tính (`.ctl` **và** `<input>` bên trong) | 32 / 30px | **38px** |
| nút cắt / căn lề | 28px | **36px** |
| mắt · khoá · thu gọn | 19px | **26px** |
| dấu ✕ trên clip | 19px | **26px** |
| tay nắm khung chọn | 9px | **22px** |
| nút trong popup | 34px | **44px** |

Hai chỗ phải đeo `!important` mới thắng được bộ CSS cũ: `.stagecol>.pvctl button`
(nút phát) và `.ctl` (phải nâng **cả vỏ lẫn ruột** — nâng mỗi vỏ thì `<input>`
bên trong vẫn 30px và vùng bấm thật không to ra).

**Nút chỉ hiện khi rê chuột thì trên điện thoại là không tồn tại.** Đã sửa bốn
chỗ: `🗑` xoá project ở Home, `🗑` xoá file trong kho source, cụm mắt/khoá/thu
gọn, và dấu `+` trên nhãn layer — tất cả `opacity:1` ở bản mobile.

Ba thứ **cố ý cắt bớt** trên điện thoại, mỗi thứ vì một lý do đo được:

| cắt gì | vì sao |
|---|---|
| nút **khoá layer** khi đang tắt | cột nhãn không đủ chỗ cho ba nút. Layer **đang khoá** thì nút vẫn hiện — không thì mở project có layer khoá là kẹt hẳn |
| tay nắm cắt của clip **không** được chọn (`.grip{pointer-events:none}`) | bật hết thì một track đầy clip là một hàng tay nắm sát nhau, chạm đâu cũng trúng, trong khi thao tác hay dùng nhất lại là *chọn* clip. Chọn trước, cắt sau — clip đang chọn có tay nắm rộng 28px |
| nút `+` trong track **đang thu gọn** | trong dải 18px nó chỉ cao 14px, không bấm trúng được. Đường đúng là mở layer ra (nút `⌄` 26px) rồi bấm nút đầy đủ bên trong |

Nhãn `#dragtag` trên điện thoại nằm **phía trên** ngón tay (`clientY − 52`) và
được ghim vào trong màn hình: đặt dưới như chuột thì chính bàn tay che mất nó,
mà đó là chỗ duy nhất còn hiện số giây.

Ô dán link ở Home tràn cả hàng, hai nút xuống hàng dưới (42px): ép chung một
hàng thì ô nhập còn ~150px, mà đó là chỗ **dán một URL dài**.

### Zoom bị khoá — ba lớp, không lớp nào một mình đủ

| lớp | chặn được gì | thiếu chỗ nào |
|---|---|---|
| `<meta viewport user-scalable=no>` | trình duyệt cũ | **Safari iOS bỏ qua từ bản 10** |
| CSS `html{touch-action:pan-x pan-y}` | chụm hai ngón + nháy đúp | iOS cũ chưa nghe |
| `gesturestart/change/end` → `preventDefault` | chụm hai ngón trên Safari cũ | chỉ Safari mới có |

Cộng thêm `touchmove` từ **hai ngón trở lên** bị chặn (`{passive:false}`, thiếu
cờ đó thì `preventDefault()` bị bỏ qua). **Một ngón thì không chặn** — đó là
cuộn timeline và vuốt bảng Thuộc tính; chặn luôn là không vuốt được gì nữa.

Dùng `pan-x pan-y` chứ **không** `manipulation`: `manipulation` chỉ bỏ nháy đúp,
chụm hai ngón vẫn phóng. Kèm `-webkit-text-size-adjust:100%` — xoay ngang mà
Safari tự nới cỡ chữ thì mọi số đo px của bàn dựng lệch theo.

Luật `touch-action` nằm **trong** media query và ba handler JS đều hỏi
`isPhone()` trước: laptop màn hình cảm ứng không được mất cú chụm hai ngón của
trình duyệt. Meta viewport thì máy để bàn vốn không đọc tới.

Phóng to *khung xem thử* (Ctrl/⌘ + lăn chuột) không dính gì tới đây: nó là
`transform` trên `#stage`, không phải zoom của trình duyệt.


### Phóng to khung xem thử — Ctrl/⌘ + lăn chuột

Con trỏ nằm trong vùng Preview, giữ Ctrl (hoặc ⌘) rồi lăn chuột: phóng to / thu
nhỏ, và **điểm đang ở dưới con trỏ đứng yên**. Giữ Ctrl/⌘ rồi kéo để di chuyển
trong khung đã phóng. Nhãn `%` ở góc trên-trái, bấm vào là về 100%.

Đây thuần tuý là kính lúp: không một giá trị nào trong plan đổi theo.

Ba chỗ phải để ý:

- **Phải làm bằng `transform` trên `#stage`, không phải đổi `--pvw`.** Đổi bề
  ngang thật thì cả cột bố cục lại, ảnh/video tải lại, và ở bố cục màn hình hẹp
  `.stage` còn bị **chiều cao** quyết định bề ngang chứ không ngược lại.

- **`PVW`/`PVH` phải đọc bằng `offsetWidth`, không phải
  `getBoundingClientRect()`.** Rect đã nhân mức phóng vào rồi, mà `PVW` lại được
  dùng để tính px **bên trong** chính cái đã phóng — lấy rect là biên độ trượt
  của hiệu ứng bị nhân hai lần. Cùng lý do, chiều cao b-roll trong `clipFrame()`
  và `paintOvEdit()` cũng đọc `offsetHeight`.

- **`.stagecol` phải `overflow:hidden` khi đang phóng.** Bố cục màn hình thấp có
  media query riêng cho `.stagecol` và nó ghi đè mất `overflow`, nên khung phóng
  to tràn ra đè lên cả bảng Thuộc tính và timeline. Đặt bằng class `.zoomed` do
  `pvZoomApply()` bật/tắt thì không media query nào với tới.

### Toàn màn hình — nút ở góc dưới-phải khung xem thử

Đối xứng với dock **Phát** ở góc dưới-trái (cùng `bottom`, cùng khoảng cách
mép). Bấm là cả khung xem thử chiếm hết màn hình; **Esc** hoặc bấm lại để
thoát, icon đổi giữa `full` ↔ `unfull`.

Bốn chỗ phải để ý:

- **Đưa cả `.stagecol` vào toàn màn hình, không phải riêng `#stage`.** Cột đó
  đang giữ nút Phát, đồng hồ, nhãn mức phóng và chính nút thoát; đưa mỗi
  `#stage` vào là chỉ còn khung hình trơ và **không còn nút nào để bấm** — lối
  ra duy nhất là Esc, thứ không có gì trên màn hình nói ra.

- **Phóng bằng KÍCH THƯỚC THẬT, không bằng `transform: scale`.** `.stage` khai
  `width: var(--pvw)` + `aspect-ratio`, nên chỉ cần thả chiều cao ra
  (`height:100%; width:auto`) là bề ngang tự tính đúng tỷ lệ. Dùng `scale` thì
  dính đúng cái bẫy đã ghi ở mục "Những chỗ đã sai": `PVW`/`PVH` đọc bằng
  `offsetWidth`, mà chúng lại được dùng để tính px **bên trong** chính cái vừa
  phóng — biên độ hiệu ứng bị nhân hai lần.

- **`fullscreenchange` phải gọi `relayout()`**, đúng hàm mà sự kiện `resize`
  của cửa sổ đi qua. Đo được ở 1440×900: khung 300×533 → **452×804** (tỷ lệ
  1,7778, đúng 1920/1080) và `PVW`/`PVH` đi theo. Thiếu bước này thì khung
  chọn, playhead và biên độ hiệu ứng vẫn tính trên bề ngang cũ.

- **Nút mang vỏ của `.previewtools` (vuông, nền chìm), không mang vỏ nút
  Phát.** Nút Phát là nút sáng duy nhất trên mặt Preview; thêm một nút sáng nữa
  ở góc đối diện thì hai cái đọc ra thành một cặp ngang hàng, trong khi một cái
  là lệnh phát còn cái kia chỉ đổi cách nhìn.

Không kiểm được trong khung Browser nhúng của Claude Code — iframe ở đó không
khai `allow="fullscreen"` nên `requestFullscreen()` trả `TypeError: Permissions
check failed`. Muốn kiểm thì mở `http://127.0.0.1:8799` bằng Chrome/Safari
thật, hoặc bóc các luật `:fullscreen` ra khỏi `document.styleSheets`, đổi
selector thành một class rồi áp tay lên `.stagecol` để đo bố cục.

### Popup không đóng khi bấm ra ngoài

`openModal()` **không** gắn `onclick` đóng lên nền mờ. Popup nhập bài giữ tiêu
đề, tên nguồn, lựa chọn ảnh và cả lời đọc đã sửa tay — một cú bấm trượt ra nền
là mất sạch, không hoàn tác được. Muốn đóng thì có nút **Đóng/Huỷ** và phím
**Esc**, cả hai đều là thao tác có chủ đích.

`MODAL_BUSY` khoá chặt hơn nữa **khi trong popup đang có job chạy**: lúc đó Esc
cũng không đóng, và nút Đóng được thay bằng nút **Huỷ**. Đóng giữa chừng thì
vòng hỏi tiến độ mất chỗ ghi (`$('abar')` thành `null`, ném lỗi mỗi 700 ms mãi
mãi) trong khi job vẫn chạy tiếp ở server, không ai tắt được nữa. `closeModal()`
nhận `force` để chính vòng đó đóng được khi job xong.

Mọi vòng hỏi tiến độ đều mở đầu bằng `if (!$('<id thanh tiến độ>')) {
clearInterval(tick); return; }` — F5 hay lỗi ở chỗ khác làm popup biến mất thì
dừng hẳn, không nổ lỗi liên tục.

**Huỷ xong popup vẫn mở**, giữ nguyên chữ và các ảnh đang tích, chỉ đổi dòng
trạng thái thành "Đã huỷ — không để lại file nào". Người dùng vừa sửa cả lời đọc
lẫn lựa chọn ảnh ở đó; huỷ một lần tải ảnh không phải là vứt hết công đó đi.
