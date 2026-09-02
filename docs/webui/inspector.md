# Web UI — bảng Thuộc tính, căn lề, icon, ô màu

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

### Bảng Thuộc tính: một dòng cho một điều khiển

Mỗi ô là **icon dẫn đường + giá trị**, không còn dòng nhãn riêng bên trên
(`ctl()` / `numCtl()` / `selCtl()` trong `webui.py`). Nhãn cũ tốn 13px cho mỗi ô
(9px chữ + 4px gap); bỏ đi thì một bảng mười ô lấy lại 130px — bằng một phần ba
chiều cao cả bảng. Đo được: cùng một cảnh, 318px → 261px, và mọi ô cao đúng
32px thay vì so le 32/45/48.

Nghĩa **không** mất đi vì ba lớp cùng nói:

- **giá trị tự nó đã đọc được** — "Phóng to dần", "16:9", "84%", "0,50 s"
- **`title=` trên cả ô** ghi đủ câu ("Cỡ cảnh — % so với khung")
- **`aria-label=` trên chính ô nhập** cho trình đọc màn hình

Ba chỗ phải để ý:

- **Selector phải đeo đủ `#p-deck .insp.compact`.** Bộ CSS cũ có
  `.insp>div{flex-direction:column}` và `#p-deck .insp.compact>div{height:auto}`
  — cả hai đều thắng một tên lớp trần. Viết `.ctl{display:flex;height:32px}` thì
  ô bị dựng thành **cột** và cao 48px. Đã sụp đúng như vậy lần đầu.

- **Ba nút cắt phải là `display:flex`, không được thừa `display:grid` của nút
  icon.** Hai thẻ `<i>` trong một grid một cột xếp thành **hai dòng** — `]` nằm
  trên `[` rồi bị cắt cụt, dấu cắt không còn đọc được là dấu cắt nữa.

- **Nửa bị vứt của dấu cắt phải NHÌN THẤY được**, chỉ mờ đi (`#5b636c`, không
  phải `#333d47`): trên nền `#1e2126` màu cũ gần như biến mất, ba nút trông
  giống ba ký tự khác nhau chứ không phải một dấu cắt có một nửa bị bỏ.

**Tiêu đề bảng là HAI TAB, không phải thẻ nhận diện clip.** Ở đó từng có
`selChip()` — thumbnail + loại + `3/11` + tên file của clip đang chọn. Đã bỏ
hẳn: ba trong bốn thứ đó đọc được ngay trên chính clip ở timeline (thumbnail,
số thứ tự, tên), nên nó chỉ nói lại một lần nữa thứ đang nhìn thấy — trong khi
hàng tiêu đề là **chỗ duy nhất còn trống** để đặt tab **Chuyển cảnh** (xem
chương riêng).

Bỏ nó thì bốn chỗ khai `const img = …` / `const name = …` chỉ để dựng thẻ đó
thành biến chết. Cẩn thận `drawHookTrack()`: nó cũng có một dòng
`const img = hookImgURL()` **cùng thụt lề** với dòng trong `drawInspector()`,
xoá nhầm là thumbnail của thẻ hook trên timeline biến mất mà không báo lỗi nào.

### Hai nhóm, một thứ tự — Cơ bản và Chuyển động

Cảnh chính, B-roll và Thẻ chữ dùng **chung một bố cục**: hai nhóm, và trong mỗi
nhóm là cùng một thứ tự. Tiêu đề nhóm vẽ bằng `grp()` — một dòng chữ 8.5px kéo
theo một vạch ngang, tốn 14px cho cả nhóm.

| nhóm | chứa gì |
|---|---|
| **Cơ bản** | hình dạng của clip trên khung: Cỡ · Bo góc · Cắt tỷ lệ · (chữ: Nội dung, Cỡ chữ, Màu, nút Kiểu chữ…) · (video: Điểm bắt đầu, Âm lượng tiếng gốc) |
| **Chuyển động** | clip đổi thế nào theo thời gian: (cảnh: Chuyển động) · Hiệu ứng vào · Hiệu ứng ra · Thời lượng hiệu ứng |

Trước đây mỗi loại clip xếp một kiểu — b-roll là Cỡ → Bo góc → Cắt tỷ lệ →
hiệu ứng, còn cảnh là Chuyển động → Cắt tỷ lệ → Cỡ → Bo góc → thời lượng →
hiệu ứng. Cùng một thuộc tính (Cỡ) nằm ở ô thứ nhất của clip này và ô thứ ba
của clip kia, nên bấm từ một cảnh sang một tấm b-roll là mắt phải đi tìm lại từ
đầu. Thêm một ô mới thì **chỉnh cả hai hàm** (`drawInspector` và
`drawOvInspector`) cho khớp, đừng chỉ sửa một bên.

**Cảnh chính đã bỏ hai ô** — cả hai đều là đường thứ hai tới cùng một việc:

| ô đã bỏ | làm việc đó ở đâu |
|---|---|
| **Nguồn cảnh** (select tên file) | xoá cảnh bằng ✕ rồi thêm cảnh mới từ nhãn track **Cảnh chính** |
| **Căn khung** (sát trên / giữa / sát dưới) | thanh **Căn lề** — cùng một mô hình với b-roll và thẻ chữ |

Ô "Nguồn cảnh" dài bằng cả hàng mà gần như không ai đổi nguồn của một cảnh đang
có; `s.align` vẫn còn trong plan và vẫn được engine đọc, chỉ là không sửa từ
bảng Thuộc tính nữa.

Tên chuyển động hiện ra là tiếng Việt (`MOTION_LBL`), giá trị gửi đi vẫn là khoá
của engine. Trước đây ô đó hiện thẳng `drift_l2r`, `pan_rl` — muốn biết hai cái
khác nhau chỗ nào thì phải thử từng cái.


### Căn lề và căn đều — `alignApply()`

Tám lệnh cho **cảnh chính, b-roll và thẻ chữ** — ba loại clip có toạ độ `x`/`y`
trên khung hình: sáu lệnh **căn lề** (trái / giữa ngang / phải · trên / giữa
dọc / dưới), rồi một vạch ngăn, rồi hai lệnh **căn đều** (ngang · dọc).

| chọn | mốc căn |
|---|---|
| 1 clip | **khung Preview** (0..100%) |
| ≥ 2 clip | **clip có diện tích lớn nhất** trong vùng chọn — chính nó đứng yên |

**Hàng này KHÔNG còn icon "mốc căn" đứng đầu.** Trước đây có một ô vuông rỗng
(`frame`) / một vòng ngắm (`target`) để báo đang căn vào khung hình hay vào clip
lớn nhất. Một cái khung rỗng không nói được nó là "mốc căn", mà câu đầy đủ thì
`title=` của **từng** nút đã có sẵn ("Căn trái — theo clip lớn nhất"). Đã bỏ cả
icon `target` (không còn chỗ nào dùng).

#### Căn đều: rải theo TÂM, và đòi ít nhất 3 clip

Căn lề đưa mọi clip về **cùng một mép**; căn đều thì ngược lại — không clip nào
về chung chỗ với clip nào, chỉ khoảng cách giữa chúng bằng nhau. Hai clip ngoài
cùng **đứng yên**: chúng là cái khung mà phần giữa được rải vào; động vào biên
thì một cú bấm có thể đẩy cả cụm ra khỏi khung.

Dưới **3 clip** (`DIST_MIN`) thì không có clip nào ở giữa để rải, bấm vào không
bao giờ đổi được gì — nên hai nút **mờ đi** và `title=` nói rõ lý do. `alignApply`
vẫn kiểm lại một lần nữa: nút mờ chỉ là lớp chặn của giao diện.

**Rải theo tâm, không theo khe hở giữa hai hộp.** Tâm chính là thứ `x`/`y` đang
neo (thẻ chữ neo theo tâm ô wrap, b-roll theo tâm ảnh, cảnh theo tâm hộp sau
crop), nên phép tính không phụ thuộc vào bề ngang/chiều cao — mà bề ngang của
thẻ chữ thì đọc từ ALPHA của một tấm PNG **có thể còn đang được vẽ lại** (xem
đoạn đẩy `el._bb` bên dưới). Rải theo khe hở sẽ trôi theo đúng cái số đo chưa
kịp cập nhật đó.

Mọi clip đều chồng lên nhau (khoảng rải < 0,1%) thì báo và không đụng gì — chia
cho một khoảng bằng 0 sẽ ném cả cụm về một điểm.

Cả căn lề lẫn căn đều đi qua **cùng một** `nudgeClip(k, c, d, vert)`. Hai đường
riêng thì cái này sửa mà cái kia quên — nhất là đoạn đẩy bản đồ cache của thẻ
chữ.

Đo được trên 4 thẻ chữ: neo dọc `12 · 26 · 33 · 88` → `12 · 37,3 · 62,7 · 88`,
hai thẻ ngoài cùng không nhúc nhích, và **bấm lần hai ra "Đã ở đúng vị trí"**.
Ngang cũng vậy: `18 · 24 · 30 · 82` → `18 · 39,3 · 60,7 · 82`.

#### Hai lỗi làm cả căn lề lẫn căn đều "bấm lại ra khác" — đã vá

Cả hai đều cùng một gốc: **nhiều clip cùng đổi trong một nhịp**, thứ mà hai hàm
dưới đây được viết cho một clip.

- **`ovStyleDirty()` từng là single-flight.** Nó giữ đúng *một* clip trong
  closure và `clearTimeout` mỗi lần gọi — đúng cho việc nó sinh ra (gộp 180ms
  khi kéo MỘT thẻ chữ), nhưng căn lề / căn đều gọi nó cho **từng** thẻ trong
  vùng chọn, nên mỗi lần gọi huỷ lần trước và **chỉ tấm PNG của clip cuối cùng
  được vẽ lại**. Các thẻ khác giữ nguyên ảnh cũ: toạ độ đã đổi trong plan mà
  trên màn hình không nhúc nhích.

  Nguy hơn là lần bấm kế tiếp: `_bb` của chúng đã được đẩy theo (xem
  `nudgeClip`) nên phép tính tưởng chúng ĐÃ di chuyển, trong khi pixel thì
  chưa — mỗi lần bấm vì vậy ra một kết quả khác. Giờ gom theo **tập**
  (`ovDirty`), một timer cho tất cả.

- **`TXWCACHE` từng lấy cả `x`/`y` làm khoá.** `textKey()` là
  `JSON.stringify(textStyle(c))`, mà `TEXT_DEF` có cả `x` lẫn `y` — nên **mỗi
  lần clip xê dịch là một lần cache miss**, và `textWrapW()` trả về **số tạm
  60** trong lúc chờ server. Với một thẻ chữ rộng ~10% thì hộp bị báo rộng gấp
  sáu, tức căn lề ngang tính trên một hộp sai hẳn.

  Bề ngang ô wrap **không phụ thuộc chỗ đặt** — Pillow xuống dòng ở 94% khung
  rồi thu ô lại bằng dòng dài nhất. Đo được: cùng một thẻ ở `x = 20 / 50 / 80`
  đều ra `w = 10,19`. Nên khoá cache là `textWKey()` = style **đã bỏ x/y**; vẫn
  gửi `textKey` (có x/y) lên server vì đó đúng là khoá của tấm PNG mà thẻ
  `<img>` xin ngay sau đó, một lần gọi làm ấm cả hai.

- **Chưa đo xong thì `clipFrame()` trả `null`, không trả hộp 60%.** Căn lề trên
  một hộp rộng gấp sáu ra kết quả sai mà không ai biết là sai. Trả `null` thì
  `alignApply()` báo "Chưa đo được khung của clip — thử lại sau một nhịp" và
  **không đụng gì**; chính lần gọi đó khởi động phép đo nên lần bấm sau là đúng.
  Đo sau khi vá: bấm căn trái ra bốn mép `43,73 · 43,70 · 43,72 · 43,75`, bấm
  lần hai ra "Đã ở đúng vị trí".

Cách làm: đọc hộp hiện tại của từng clip (`clipFrame()`, đúng cái hộp mà khung
chọn đang vẽ trên Preview), tính độ lệch, rồi **cộng độ lệch vào neo `x`/`y`**.
Làm qua độ lệch nên dùng được cho cả ba loại dù mỗi loại neo một kiểu: thẻ chữ
neo theo tâm ô wrap, b-roll neo theo tâm ảnh, cảnh neo theo tâm hộp sau crop.

Bốn chỗ phải để ý:

- **Hộp dọc của thẻ chữ đọc từ ALPHA của tấm PNG, mà tấm PNG chỉ được vẽ lại
  sau 180ms + một vòng lên server.** Không đẩy bản đồ cache (`el._bb`) theo thì
  lần căn lề kế tiếp vẫn tính trên hộp CŨ và clip trôi dần. Đã đo: căn dưới rồi
  căn trên liên tiếp ra `y = 95.6 → 78.9` thay vì về đúng mép. Tịnh tiến không
  đổi hình dạng nên đẩy thẳng hộp cũ đi là đúng, và `onload` của tấm PNG mới sẽ
  đo lại chính xác.

- **Hoà diện tích phải phá được.** Hai thẻ chữ cùng kiểu khác bề ngang wrap rất
  dễ ra cùng một diện tích; `bigger()` phá hoà bằng bề ngang rồi đến thứ tự
  chọn, để cùng một vùng chọn luôn cho ra cùng một mốc.

- **Cảnh chính phải qua `sceneMakeCustom()` trước.** Đây đúng là đường mà kéo
  cảnh trên Preview đã đi (`ovDrag`), nên căn lề không mở thêm ngữ nghĩa render
  nào mới.

- **Không gọi `commitHist()` tay.** `savePlanSoon()` gom 700ms rồi mới chốt một
  bước — bấm căn lề vài lần liên tiếp vì vậy là **một** lần Ctrl+Z, đúng nhịp
  với thao tác kéo.

Thanh căn lề tự ẩn khi vùng chọn không có clip nào căn được (giọng, nhạc, hook,
lớp nguồn, nền).


### Icon: luật dùng

Vẽ bằng **inline SVG stroke** (`ICO` + `ic()` trong `webui.py`), không dùng ký
tự hay emoji: SVG ăn theo `currentColor` nên tự đúng màu ở mọi trạng thái, và
không phụ thuộc bộ emoji của máy — `⧉`, `♪`, `▶` mỗi máy render một cỡ khác
nhau, máy không có glyph thì ra ô vuông.

Ba luật:

1. **Icon không bao giờ đứng một mình.** Nút chỉ có icon **bắt buộc** có
   `title=` và `aria-label=`. Người dùng không đoán được nghĩa của một hình chưa
   từng gặp.
2. **Chỗ nào nghĩa còn mơ hồ thì giữ cả chữ.** "Vừa khung", "Tạo clip",
   "Folder" — không hình nào đoán ra được, icon ở đó chỉ để quét nhanh.

   Ba nút **"Từ bài báo…", "Tính lại timing", "Khớp giọng đọc"** thì đã bỏ chữ,
   chỉ còn icon 32×32. Chúng nằm cố định ở đầu thanh công cụ Timeline và đều là
   thao tác dùng một lần cho cả timeline, nên đọc lại tên đầy đủ ở mỗi lần nhìn
   là thừa; `title=` vẫn giữ nguyên cả câu và `aria-label=` giữ tên. Đổi lại thì
   **hình của chúng phải khác hẳn nhau**: tờ báo (`news`), ba khối bằng nhau
   dưới một vạch (`retime`), sóng tiếng có hai đầu chặn (`fitvoice`). Đừng quay
   lại dùng `refresh` cho "Tính lại timing" — nó trùng y hệt hai nút làm mới
   source ở góc trên.
3. **Hai icon cạnh nhau phải phân biệt được ở 15px.** "Nhân đôi" và "Chép thuộc
   tính" đều là *hai tờ giấy chồng nhau* nên trông y hệt nhau; nhân đôi đã thêm
   dấu `+` — nó tạo thêm một clip, còn chép chỉ lấy thuộc tính.

Nút nào có icon + chữ phải là `display:inline-flex` (`.btnic` hoặc
`button:has(>.ic)`), không thì SVG rơi xuống một dòng riêng và nút cao gấp đôi.

Icon tĩnh trong HTML khai bằng `data-ico="<tên>"`, `initIcons()` đổ ruột lúc
khởi động — một chỗ khai báo duy nhất, và markup giữ được độ đọc.


### Ô chọn màu

`colorField(id, val, sw)` + `bindColor()`, dùng cho **màu chữ** (hàng property),
**màu viền** và **màu nền** (popup Kiểu chữ).

**Hàng property gọi với `full = false`** — **chỉ một ô màu nhỏ**, không ô hex,
không lưới màu. Hàng đó là một dải ô nằm ngang: nhét lưới 14 ô vào thì đẩy cao
cả hàng, mà nhét ô hex vào thì nó đè lên ô "Hiệu ứng vào" bên cạnh. Cả hai thứ
đó vẫn tới được bằng **một cú bấm vào ô màu** — trình duyệt mở bảng chọn màu
của hệ điều hành, trong đó đã có sẵn vùng màu, thanh hue, ô Hex và lưới màu đã
lưu.

Ba đường vào cùng một giá trị:

- **bảng 14 màu** bấm phát ăn ngay: trắng / đen / xám để đọc trên mọi nền, rồi
  tám màu nổi bật cho chữ cần nhấn
- **ô mã hex** dán được `#f0f0f0`. `normHex()` nhận cả `#abc`, `abc`, `#AABBCC`,
  có khoảng trắng thừa; mã sai thì bỏ qua chứ không ghi đè, rời ô là trả về mã
  thật đang dùng
- **bảng màu hệ thống** khi cần tỉa

Hai chỗ phải để ý:

- **`bindColor()` phải gọi SAU vòng bind chung của popup** (`querySelectorAll(
  'input,select')` gán `onchange` hàng loạt), không thì vòng đó ghi đè mất
  `onchange` của ô hex.
- **Đổi màu KHÔNG được đi qua `redraw()`.** Ô màu ở hàng property là một
  popover (`.cfmini` / `.cfpop`, mở bằng `:focus-within`), mà `redraw()` gọi
  `drawInspector()` dựng lại cả hàng — popover đang mở bị vứt giữa chừng. Hậu
  quả đủ ba tầng: bấm một ô màu là popover đóng luôn; gõ hex thì tiêu điểm
  không bắt lại được (thẻ mới nằm trong popover đang `display:none`, mà phần tử
  ẩn thì không nhận tiêu điểm — thành vòng chết); và bảng màu hệ điều hành chỉ
  ăn lần đổi đầu, vì `<input type=color>` cũ đã bị gỡ khỏi trang nên những lần
  rê tiếp theo không nối vào đâu.

  Vì vậy có `redrawKeepInsp()` — vẽ lại mọi thứ **trừ** hàng property — và
  `bindColor('ovColor', …)` dùng nó thay cho `upd`. `redraw()` giờ chỉ là
  `drawInspector()` + `redrawKeepInsp()`.

- **Phải chặn `mousedown` trong popover.** Popover ẩn/hiện theo
  `:focus-within`, mà bấm chuột thật vào một ô màu sẽ làm **nút mất tiêu điểm
  ngay ở `mousedown`** — popover biến mất giữa chừng, đến lúc `mouseup` thì dưới
  con trỏ không còn là ô màu nữa (`elementFromPoint` trả về thứ nằm dưới), nên
  cú bấm rơi xuống hàng "Tạo clip". Triệu chứng: chọn màu mà không thấy gì đổi.
  `pop.addEventListener('mousedown', e => { if (!e.target.closest('input'))
  e.preventDefault(); })` giữ tiêu điểm ở lại trên nút. **Chừa các ô nhập ra** —
  ô hex và ô màu hệ thống cần tiêu điểm thật (và bảng màu macOS cần cú click
  mặc định mới mở), chúng lại nằm trong `.cfmini` nên `:focus-within` vẫn đúng.

  Đây là loại lỗi mà gọi `el.click()` trong test **không bao giờ bắt được**:
  `.click()` bỏ qua `mousedown`/blur nên đường đi hoàn toàn khác chuột thật.

- **Popover phải `position:fixed`, không được `absolute`.** `#insp` (và cả
  `.panel`) đều `overflow:hidden`, nên popover đặt tuyệt đối bên trong bị xén
  ngang: đo được popover cao tới y=719 trong khi `#insp` dừng ở y=676 — nguyên
  lưới 14 ô màu (680–709) bị cắt sạch, chỉ còn ô hex. Đặt lên/xuống đều không
  cứu được vì `#insp` chỉ cao 106px. `fixed` thoát khỏi mọi tổ cắt; toạ độ do
  `placePop()` đặt lúc mở, tự lật lên trên khi dưới hết chỗ và bám theo khi
  cuộn.

Chữ mặc định **Montserrat Bold** (`templates/khongsocho/fonts/Montserrat[wght].ttf`,
font biến thiên nên đủ 9 độ đậm từ Thin tới Black). Chỉnh được: font, độ đậm, cỡ,
màu, căn dòng, vị trí X/Y, bề ngang (để tự xuống dòng), giãn dòng, viền chữ, đổ
bóng, nền sau chữ (màu + độ đục + đệm + bo góc), IN HOA.

Xem thử trên trình duyệt dùng **chính tấm PNG mà engine sẽ dùng** (`/api/text-preview`),
nên chữ trên bàn dựng không thể khác chữ trong video.
