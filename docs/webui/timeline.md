# Web UI — bàn dựng, timeline và kho source

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

### Bàn dựng — timeline 8 layer

Xếp từ trên xuống đúng thứ tự chồng lớp của hình:

| layer | nội dung | thao tác |
|---|---|---|
| **Hook** | thẻ tiêu đề (vài giây đầu) + vạch nguồn (suốt video) — hai component chung một track | kéo dài, đổi chỗ, sửa chữ, đổi mẫu |
| **Chữ** | các thẻ chữ phủ lên hình | thêm/cắt/kéo/nhân đôi, sửa nội dung, kiểu chữ, hiệu ứng vào–ra |
| **Remotion** | một composite trong suốt do Remotion dựng — xem chương riêng | khởi tạo, thêm clip con, kéo hai đầu |
| **B-roll** | ảnh chèn đè lên cảnh | như layer Chữ, thêm vị trí và cỡ trên khung |
| **Cảnh chính** | các cảnh ảnh/video nối tiếp nhau | kéo đổi vị trí, cắt, đổi độ dài, chọn chuyển động, căn khung |
| **Nền** | ảnh nền thay viền blur | đổi ảnh, xóa (về blur) |
| **Giọng** | giọng đọc | cắt nhiều clip, kéo hai đầu, chỉnh volume |
| **Nhạc** | nhạc nền | như giọng, thêm tự bám theo độ dài video |

Chung cho mọi layer: bấm để chọn, bảng **Thuộc tính** bên phải đổi theo, mọi ô
cao đúng 32px và nút thao tác nằm cùng một chỗ (xem hai mục "Bảng Thuộc tính"
và "Xóa nằm trên clip" bên dưới).


### Kho Source — cột trái, đối xứng với bảng Thuộc tính

Khung preview có hai cánh cùng khuôn `.sidepanel` (cùng viền, cùng bo góc, cùng
hàng tiêu đề 43px): **Source** bên trái, **Thuộc tính** bên phải.

Track Cảnh chính chỉ kể được "cảnh nào đang trên timeline". Câu còn lại —
"project này đang có những file gì" — trước đây không chỗ nào trả lời: một tấm
vừa tải về để dành, một tấm đã bỏ khỏi timeline nhưng còn nằm trong folder, đều
vô hình. Bảng này liệt kê đúng `curInfo.sources` (thứ `collect()` xếp vào nhóm
source), kèm số cảnh đang dùng từng file — file chưa dùng làm mờ đi.

**Lưới ô vuông, KHÔNG hiện tên file.** Tên source gần như luôn do máy đặt —
`paste-0814125442.png`, hoặc slug tiêu đề bài báo cắt cụt thành
`bao-thai-lan-so-sanh-tai…` — nên nó không nói được gì mà lại ăn hết bề ngang:
một hàng chỉ hiện được **một** file. Bỏ tên đi thì cùng bề ngang đó xếp được
**năm** ô, và thumbnail mới là thứ thật sự nhận ra file. Tên đầy đủ vẫn đọc được
ở `title=` của ô và `aria-label` của nút xoá.

Năm cột (bốn ở bản điện thoại) chứ không phải ba: một project thật hay có 20-30
file, ba cột là cuộn mãi không hết. Ô nhỏ đi thì **ba huy hiệu cũng phải nhỏ
theo** — 18-22px trên một ô 38px thì chúng che mất nửa tấm hình, tức che đúng
thứ duy nhất còn lại để nhận ra file.

Ba thứ tên file từng nói hộ, giờ mỗi thứ có một chỗ riêng trên ô:

| | |
|---|---|
| **loại file** | huy hiệu icon góc trên-trái (`srcIcon()`) — khung đầu của một video trông y hệt một tấm ảnh, không có huy hiệu này thì không phân biệt được bằng mắt |
| **số cảnh đang dùng** | huy hiệu số góc dưới-phải, chỉ hiện khi ≥ 1 |
| **chưa dùng** | cả ô mờ đi (`.unused`), sáng lại khi rê chuột |

`srcIcon()` phân bốn loại (`img` · `vid` · `mic` cho `voice*` · `music`) dù hôm
nay `collect()` chỉ xếp ảnh/video vào nhóm source — hai nhánh tiếng chưa bao giờ
chạy. Để đó thì `collect()` nhận thêm loại file là bảng không dán nhầm nhãn
"ảnh" lên một file mp3.

| thao tác | việc |
|---|---|
| bấm một ô | nối file đó thành **cảnh cuối** timeline (`appendSrc`) |
| **kéo một ô lên một clip** | **thay nguồn** của chính clip đó — xem mục dưới |
| kéo một ô ra chỗ trống của track | Cảnh chính: nối vào cuối · B-roll: clip mới đặt ngay tại chỗ thả |
| 🗑 góc trên-phải | bỏ file khỏi project — hỏi lại, xoá luôn mọi cảnh đang dùng nó |
| **Thêm file** | `<input type=file multiple>` — máy tính **và** điện thoại |
| nút 🔗 | mở popup `pickSrc()` (tìm theo chủ đề bài, link YouTube/TikTok, link bài báo, file có sẵn) |
| kéo thả từ Finder | thả thẳng vào bảng, nhiều file một lúc |
| Ctrl/⌘ V | dán ảnh hoặc link ảnh khi con trỏ đang ở trong bảng |
| ‹ ở tiêu đề | thu gọn còn một dải 42px, nhớ trong localStorage |

Tám chỗ phải để ý:

- **Chiều cao hàng phải KHAI RÕ — `aspect-ratio` trên ô vuông không đủ.** Đây là
  lỗi "nhiều source thì lưới vỡ" đã sụp thật: ô để `aspect-ratio:1` trong một cột
  `1fr` mà không đặt `grid-auto-rows`, nên trình duyệt đo hàng bằng **phần đóng
  góp nội dung** của ô — mà mọi thứ trong ô đều `position:absolute` hoặc
  `width:100%` nên đóng góp đó chỉ còn ~20px. Đo được: `grid-template-rows:
  20.33px` trong khi ô là `65×65`, tức **từ hàng thứ hai trở đi mỗi hàng đè lên
  hàng trên 39px**, và `scrollHeight` chỉ 276px cho 9 hàng. Một hàng thì không có
  gì để đâm vào, nên chỉ lộ ra khi project có nhiều file.

  Chữa bằng số cột **cố định** + chiều cao hàng tính thẳng từ bề ngang container
  (`calc((100cqw − 20px)/5)`) — ô vuông tuyệt đối, không còn phép đo nội dung nào.
  Dòng `grid-auto-rows:44px` đứng ngay trên là **dự phòng** cho trình duyệt không
  biết container query; phải viết số thẳng chứ đừng nhét `var()` vào cái
  `calc()` đó — có `var()` thì lỗi thành "invalid at computed-value time", giá
  trị rơi về `auto` chứ **không** lùi về dòng dự phòng, và lỗi chồng hàng quay lại.

- **`container-type:inline-size` phải đặt ở `.srcbody`, không phải `.srclist`.**
  Một phần tử không bao giờ là container của chính nó; đặt lên `.srclist` thì
  `100cqw` nhảy ra tận viewport — đo được `1280px`, ra ô `37.7 × 252`.

  Đo sau khi vá: 5 cột, ô `37.7 × 37.7` (panel 224px) và `51.6 × 51.6` (panel
  300px), **0 ô chồng nhau**, cuộn đúng (`scrollHeight` 251 > `clientHeight` 231).

- **Câu "Chưa có file nguồn nào" phải `grid-column:1/-1`.** `.srclist` là một
  grid, nên thẻ `.srcempty` rơi vào **một cột** và xuống dòng từng chữ một.

- **Nút 🗑 trong bản điện thoại cần `min-height:0`.** Kho source được *mượn* vào
  popup, nên nó ăn luật `.modal button{min-height:44px}` và ra một hình chữ nhật
  `30×44` đứng ở góc ô vuông. Cùng chỗ đó, `body.srcmodal .srclist{max-height:none}`
  gỡ trần 210px của khối ≤820px: trong popup nó chỉ hiện 3 hàng rồi để trống cả
  một mảng lớn phía dưới (đo được `clientHeight` 358 thay vì 210 sau khi gỡ).

- **Xoá source KHÔNG xoá hẳn** — `delete_sources()` chuyển file vào
  `_src_backup/`, đúng nếp của nhạc / giọng / nền. Server chỉ nhận **tên file
  trần** và chỉ những tên đang nằm trong `collect(folder)[3]`, nên không mượn
  được đường này để xoá `hook.png`, `voice.wav` hay một file ngoài folder.

- **Bỏ file rồi thì phải bỏ cả cảnh dùng nó.** Để cảnh trỏ tới một file không
  còn trên đĩa thì render chết đúng ở cảnh đó. (Lớp chặn thứ hai: `load_plan()`
  đã có sẵn `all(x["src"] in names …)` — plan lưu từ trước mà thiếu file thì rơi
  về `auto_plan()`, nhưng đó là mất thứ tự cảnh người dùng đã sắp, không phải
  đường muốn đi.)

- **`drawSourceBox()` chốt bằng chữ ký, không vẽ lại mỗi lần gọi.** Nó nằm
  trong cả `drawAll()` lẫn `redrawTracks()`, mà `redrawTracks()` chạy theo
  **từng frame chuột** trong lúc kéo clip — vẽ lại ở đó là tải lại từng tấm
  thumbnail, ảnh nhấp nháy suốt cả cú kéo. `SRCSIG` = danh sách tên + số lần
  dùng; kéo một clip không làm nó đổi.

- **Con trỏ trong kho source thì Ctrl+V luôn ra Cảnh chính.** `pasteTrk()` hỏi
  `MOUSESRC` trước: không thế thì đang chọn một clip b-roll mà dán ở đây lại ra
  b-roll. Cùng lý do, mọi đường nạp file của bảng truyền **thẳng** `.trk.src`
  cho `takeDropped()` thay vì để nó đoán theo vị trí chuột.

- **Cột này tự bắt lấy `dragover`/`drop` (`stopPropagation`).** Bộ xử lý chung
  của `#p-deck` báo trước chỗ thả bằng cách làm sáng **track** dưới con trỏ —
  thả vào bảng thì không track nào sáng, không biết file rơi vào đâu.

- **Đổi bề ngang cột là phải đo lại cả bàn dựng** — `relayout()`, đúng hàm mà
  sự kiện `resize` của cửa sổ gọi: `syncLabW` → `fitZoom` → `redrawTracks` →
  `pvZoomClamp/Apply` → `buildOverlayEls` → `paintStage`. Thiếu thì playhead
  lệch khỏi clip và biên độ hiệu ứng trên preview tính sai.

Bề ngang là `--srcw` = `clamp(224px,18vw,300px)`, **không** để bằng 390px của
bảng Thuộc tính: hai cột cùng 390 thì từ 1050px trở xuống khung preview bị ép
dưới mức tối thiểu và cả hàng tràn ra ngoài màn hình. Ở 821–1180px cột co còn
190px; dưới 1180px bảng Thuộc tính tụt xuống tràn cả bề ngang; dưới 820px cả ba
xếp dọc và kho source nằm trên cùng.

#### Kéo một ô thả lên một clip = đổi nguồn của clip đó

Bấm một ô nối thêm một cảnh **mới**. Nhưng việc hay làm hơn là *"cảnh này dùng
nhầm ảnh, thay bằng tấm kia"* — mà trước đây làm việc đó phải đi hai bước phá
huỷ: xoá cảnh cũ (mất luôn độ dài đã chỉnh, mất chuyển động, mất chuyển cảnh),
nối cảnh mới vào cuối, rồi kéo ngược về chỗ.

Thả lên một clip thì **chỉ `src` đổi**. Độ dài, chỗ đặt trên timeline, lằn,
chuyển động, hiệu ứng, chuyển cảnh — giữ nguyên hết.

| thả lên | việc |
|---|---|
| một clip **Cảnh chính** | `swapScene()` — `dur` không đổi nên thứ tự và chỗ đặt của mọi cảnh khác không nhúc nhích |
| một clip **B-roll** | `swapBroll()` — chép file sang `_broll/` (đúng đường của `addBroll` / `sceneToBroll`) rồi đổi `src`; `at`/`dur`/`lane`/`scale`/`x`/`y`/hiệu ứng giữ nguyên |
| chỗ trống track Cảnh chính | `appendSrc()` như cũ |
| chỗ trống track B-roll | clip mới đặt **ngay tại chỗ thả** (`freeSlotAt`) |
| track khác / ngoài timeline | không làm gì, nhãn nói rõ chỗ thả hợp lệ |

Bảy chỗ phải để ý:

- **Video ngắn hơn clip thì TỪ CHỐI, không cắt ngắn clip lại.** `dur` vượt độ
  dài file làm engine `-stream_loop` (xem `seek_in()`), tức cảnh tự phát lại từ
  đầu giữa chừng; còn cắt ngắn clip thì phá đúng lời hứa "giữ nguyên độ dài".
  Cùng luật với `planSpread()`. Nhãn bám con trỏ nói trước con số cụ thể
  ("chỉ dài 2.0s — clip này cần 5.0s") nên biết ngay từ lúc còn đang kéo.

- **B-roll phải đo độ dài TRƯỚC khi chép file.** Từ chối sau khi chép thì để lại
  một file thừa trong `_broll/`. File trong kho và bản chép của nó là một, nên
  `VIDS[name]` chính là độ dài của bản sắp chép.

- **Đổi `src` của b-roll phải xoá `cut_of`.** Khoá đó trỏ tới bản gốc của một
  tấm **đã tách nền**; đổi ảnh rồi mà để lại thì nút "Trả nền gốc" trả về một
  tấm không còn liên quan gì.

- **Clip dưới con trỏ tính bằng TOẠ ĐỘ, không đọc `e.target`.** Tay nắm cắt
  (`.grip`, `z-index:5`) nằm đè lên hai đầu mỗi clip, nên rê vào đấy là
  `closest('.blk')` trả `null` trong khi mắt vẫn thấy rõ mình đang ở trên một
  clip. Lằn của b-roll đọc `18/n` hay `LANE_H.broll` theo **đúng** class
  `.compact` của `.trk` — cùng một nguồn với `drawOvTrack()`, không chép số.

- **Chuyển động sau khi thay.** Video → luôn `still` (nó tự có chuyển động rồi).
  Ảnh → **giữ nguyên kiểu người dùng đã chọn**, trừ khi cảnh đó vốn là video:
  lúc ấy `still` không phải lựa chọn của ai cả mà là hệ quả của việc nó là
  video, nên lấy `(MENUS[name] || ['still'])[0]`.

- **Thumbnail trong ô phải `draggable="false"`.** Ảnh và video là thứ kéo được
  sẵn của trình duyệt: để nguyên thì cú kéo bắt lấy **tấm ảnh** (kéo ra một URL
  ảnh) thay vì bắt lấy ô vuông, và `dataTransfer` không mang tên file.

- **Cột source phải thoát khỏi chính `dragover` của nó khi `SRCDRAG` đang bật.**
  File đang kéo đã nằm trong kho rồi; để nguyên thì thả ngược về đấy làm cả cột
  sáng lên kèm nhãn hứa "ảnh / video vào Cảnh chính".

Dấu hiệu trong lúc kéo: **`.swaphot` trên chính clip đích** (viền `--ice` 2px +
`brightness(1.3)`), khác hẳn `.trk.dropok` của đường kéo file từ Finder — ở đó
cả một layer sáng lên vì file rơi vào *layer*, còn ở đây chỉ đúng **một clip**
đổi. Không dùng `::before`/`::after` cho dấu hiệu này: cả hai đã có việc riêng
trên hai loại clip đó (`.blk::after` là lớp làm tối nền ảnh, `.brblk::before` /
`::after` là vệt sáng báo hiệu ứng vào/ra).

**Điện thoại không có đường này** — chạm một ngón không sinh ra kéo thả HTML5,
đúng bài học của thư viện Chuyển cảnh. Ở đó đường thay ảnh b-roll vẫn là nháy
đúp vào clip; cảnh chính thì chưa có.


### Cột nhãn layer: mắt · khoá · thu gọn

Mỗi nhãn track có một cụm ba nút ở mép phải, **sau một vạch ngăn** để không lẫn
với dấu `+` thêm nguồn nằm sát tên layer — hai bên làm hai việc khác hẳn nhau:
`+` đụng tới **nội dung** của layer, cụm kia đụng tới **trạng thái** của nó.

| nút | việc | khi nào hiện |
|---|---|---|
| 👁 mắt | ẩn layer khỏi **cả** khung xem thử **lẫn** video xuất ra | luôn hiện (mờ 55%, sáng lên khi rê chuột; đỏ khi đang tắt) |
| 🔒 khoá | chặn mọi thao tác trong layer — không chọn, kéo, cắt, xoá, thả file | khi rê chuột vào track, hoặc khi đang bật |
| ⌄ thu gọn | rút track còn một dải màu 18px | khi rê chuột vào track |

**Mắt có ở MỌI layer**, kể cả Cảnh chính và Nền. Hai layer đó từng bị loại ra
với lý do "tắt Cảnh chính thì video không còn hình" — nhưng đó đúng là việc
người dùng muốn làm khi dựng một clip chỉ có chữ trên nền đen, và tắt tạm để
nhìn rõ layer khác là thao tác hàng ngày. Cả hai đều có đường render tương ứng:

| layer tắt | render làm gì |
|---|---|
| `src` (Cảnh chính) | `run_one()` gửi **plan rỗng** cho engine (sau `save_plan`, nên `_plan.json` của người dùng không mất cảnh nào) |
| `bg` (Nền) | truyền `--no-bg`, engine bỏ ảnh `bg*` và vẽ lại viền blur |
| `hook` | bỏ cả thẻ hook lẫn vạch nguồn (chúng là hai component của một layer) |
| `broll` / `text` | mảng clip tương ứng thành rỗng |
| `audio` | ghi `voice: []` và `music: []` ra plan — **phải ghi rõ mảng rỗng**, thiếu khoá này thì engine rơi về chế độ CLI cũ và thấy `voice.wav` trong folder là phát |

Trạng thái mắt/khoá nằm trong `_plan.json` (`layers`), không phải localStorage
như "thu gọn": mở lại project mà layer đã tắt lại bật lên thì video xuất ra
khác hẳn cái vừa xem.

**Không chỗ nào trên bàn dựng gõ được thời gian, kể cả ô chỉ để xem.** Không
còn "Đặt tại (giây)", "Dài (giây)", ô "Phạm vi" khoá kiểu `13.5 → 16.5s`, ô
"Dài" khoá của cảnh, lẫn ô **tổng** trên thanh công cụ — tất cả đều đọc và sửa
thẳng trên timeline. Giữ thêm ô số chỉ tổ đẩy những ô thật sự cần (hiệu ứng,
kiểu chữ) tràn ra ngoài màn hình. Con số đang đổi hiện ở nhãn bám theo con trỏ
trong lúc kéo (`#dragtag`, xem mục Timeline bên dưới).

Riêng ô **tổng** còn một lý do nữa: nó ép mọi track vừa đúng một con số
(`fitTracksTo()` cũ), mà ép xong thì clip bị cắt ngắn hoặc xoá hàng loạt, rất
khó hiểu. Bỏ luôn cả `TOTALOVR` — `planTotal()` giờ **luôn** bằng `autoTotal()`,
tức layer dài nhất quyết định, và dòng `deckinfo` nói rõ là layer nào ("theo
nhạc" / "theo giọng" / "theo nguồn"…).

| kéo gì | ra kết quả gì |
|---|---|
| kéo cả clip (hook, chữ, b-roll, giọng, nhạc) | đổi `at` |
| kéo hai đầu clip | đổi `dur`; riêng đầu clip tiếng đổi luôn `in` |
| kéo vạch giữa hai cảnh | cảnh trái dài ra bao nhiêu thì cảnh phải ngắn đi bấy nhiêu, tổng không đổi |
| kéo vạch cuối track Cảnh chính | kéo dài cảnh cuối, tổng dài ra |

**"Vừa khung" luôn cho nhìn thấy ít nhất `FIT_MIN` = 40 giây.** Video ngắn hơn
thì giữ nguyên mức thu nhỏ này chứ không phóng to hết cỡ — clip thật thường
trên 60s, để nó tự nhảy về mức rất to ở video ngắn rồi lại phải thu nhỏ tay khi
video dài ra là đổi zoom liên tục. Video dài hơn 40s vẫn vừa hết khung như cũ.

Kèm theo đó, **bề ngang track tối thiểu là vừa hết khung nhìn** (`viewW()`), và
thước Thời gian kẻ vạch hết bề ngang đó chứ không dừng ở cuối video. Không thế
thì nửa khung bên phải trống trơn, không có mốc thời gian và cũng không kéo clip
ra đó được.

**Phóng to bị chặn ở `ZOOM_SPAN` = 20 giây**: zoom hết cỡ thì khung vẫn còn nhìn
thấy 20s, không zoom sâu hơn được nữa. Video ngắn hơn 20s vì vậy không bao giờ
tràn khung.

**Thanh cuộn ngang bị giấu hẳn** (`scrollbar-width:none` + `::-webkit-scrollbar`
0px). Cuộn vẫn còn — video dài hơn 20s mà zoom vào thì timeline vẫn dài hơn
khung — nhưng cuộn bằng lăn chuột / trackpad, và thanh trắng tự kéo khung theo
khi phát. Cái thanh xám nằm vắt ngang dưới đáy bảng là thứ chói mắt nhất khi
dựng, mà giữ nó lại cũng không thêm được gì.

Ô số **duy nhất còn giữ** là "Cắt từ" của cảnh video — nó chọn *đoạn nào của
file nguồn* được phát, mà vạch của track Nguồn chỉ đổi độ dài chứ không đổi
điểm cắt, nên không có cách kéo tương đương.

Giọng và nhạc **không cần** ô đó: kéo **đầu clip** trên timeline đã đẩy `in`
theo rồi (`clipDrag` mode `head`; chỉ b-roll / thẻ chữ mới bỏ qua vì ảnh tĩnh
không có điểm cắt). Kéo đầu clip giọng sang phải 5s cho ra `at 5 · in 5 · dur
−5` — đúng thứ ô số kia làm, cộng thêm việc dịch chỗ đặt.

**Phím tắt chỉ ăn khi chuột đang ở trong panel Bàn dựng** (`#p-deck`) — cổng
chung là `deckKey()`: không ăn khi con trỏ nằm ngoài, khi đang gõ trong ô nhập,
hay khi có popup.

| phím | việc |
|---|---|
| **phím cách** | phát / dừng khung xem thử |
| **Ctrl+Z** / **⌘Z** | hoàn tác một bước |
| **Del** / **Backspace** | bỏ clip đang chọn (hoặc cả vùng chọn nhiều) |
| **Ctrl/⌘ C** · **Ctrl/⌘ V** | chép / dán **cả clip** — cảnh chính, b-roll, thẻ chữ |
| **mũi tên** | dịch b-roll / thẻ chữ 1%, giữ Shift còn 0.25% |

Tiêu điểm đang ở một cái nút cũng vẫn phát được: `preventDefault()` từ `keydown`
chặn nếp mặc định của `<button>` (nó kích hoạt ở `keyup`), nếu không thì vừa bấm
"Vừa khung" xong nhấn phím cách là bấm lại chính nút đó.

**Hoàn tác bám đúng nhịp của tự động lưu**: hết một đợt sửa (700 ms không đụng
vào nữa) là chốt một bước, nên kéo một clip từ đầu tới cuối timeline là **một**
lần Ctrl+Z chứ không phải hàng chục bước theo từng frame chuột. Hai thứ **cố ý
không** vào bản chụp:

- **chỗ đang chọn** (`SEL`/`SELKIND`/`SELI`) — bấm sang clip khác cũng gọi
  `redraw()`, tính vào lịch sử thì Ctrl+Z chỉ nhảy con trỏ loanh quanh
- **chữ nguồn** — nó ghi thẳng ra `nguon.png` trên đĩa ngay lúc gõ, hoàn tác
  trên UI mà file không đổi thì bảng chữ một đằng, video một nẻo

Chưa có làm lại (redo): `Shift+Ctrl+Z` để nguyên cho trình duyệt.

### Xóa nằm trên clip, đổi nguồn nằm ở nhãn track

Hàng property **không có nút Xóa nào**, và cũng không có nút đổi nguồn. Hai việc
đó ở hai chỗ cố định:

| việc | chỗ |
|---|---|
| bỏ một clip | dấu **✕** trên chính clip đó ở timeline |
| thêm / đổi nguồn của layer | bấm thẳng vào **nhãn track** bên trái |

Bấm nhãn track: **Nguồn** → popup tìm source theo chủ đề bài / tải từ link /
chọn file có sẵn (`pickSrc()`, xem chương "Popup tìm thêm source"), **Giọng** →
tạo lại giọng đọc, **Nhạc** → đổi bài, **Chữ** → thêm ngay một thẻ chữ,
**B-roll** → chọn ảnh để thêm, **Nền** → chọn ảnh nền. Chọn một clip để chỉnh
thì bấm vào chính clip trên timeline, không qua nhãn.

Đổi nguồn của **một clip đang có** thì **nháy đúp vào clip** đó: b-roll ra
trình duyệt ảnh, giọng/nhạc ra popup của layer. Clip b-roll có `title="Nháy đúp
để đổi ảnh"` vì thao tác này không có nút nào chỉ ra.

Kết quả là thanh công cụ của mọi layer chỉ còn đúng những việc **không** làm
được bằng cách khác:

| layer | thanh công cụ |
|---|---|
| Cảnh, B-roll, Chữ | ba nút cắt · `⧉+` nhân đôi · `⧉` chép thuộc tính |
| Giọng, Nhạc | ba nút cắt |
| Nền | ↻ (đổi ảnh) |
| Lớp nguồn, Hook | *(trống)* |

**Hai cụm nút, hai chỗ — chia theo thứ chúng tác động lên:**

| cụm | tác động lên | nằm ở |
|---|---|---|
| `#alignbar` (căn lề + căn đều) | **chỗ đặt trên khung hình** | bảng Thuộc tính, cùng họ với Cỡ / Bo góc / Hiệu ứng |
| `#sceneacts` (cắt, nhân đôi, chép) | **dải thời gian** của clip | thanh công cụ Timeline, cạnh nút zoom và thước thời gian |

Đã thử để cả hai trong bảng Thuộc tính: cụm cắt nằm ở đó không đọc ra được nó
làm gì với timeline. Cả hai dùng chung một hình dạng cụm (`.tgrp` / `.acts`):
nền chìm `#1e2126`, nút 28px trong suốt, sáng lên khi rê chuột.

Hàng `.cliptools` **tự ẩn hẳn** (`.off`) khi không có gì căn lề được — không để
lại một dải trống cao 45px ở đầu bảng.


### Chọn nhiều clip

`MULTI` giữ **tham chiếu** tới clip chứ không giữ chỉ số — mảng bị `sort`/
`splice` suốt (`ovSort` sau mỗi lần kéo, splice khi cắt) nên chỉ số lệch ngay,
tham chiếu thì không. Chỉ số chỉ tra ra đúng lúc cần bằng `indexOf()`.

| thao tác | việc |
|---|---|
| Ctrl/⌘ + bấm clip | thêm/bớt khỏi vùng chọn (gom cả clip đang chọn vào trước) |
| kéo ở chỗ trống | quét một khung chọn, mọi clip chạm khung đều được chọn — **kể cả khác track** |
| bấm suông ở chỗ trống | bỏ vùng chọn |
| bấm thường vào clip | về chọn một clip |

`selItems()` trả về `MULTI` nếu có, không thì clip đang chọn — nên **cắt, xoá,
dán thuộc tính** đều tự chạy cho cả vùng chọn mà không phải viết hai đường.

Hai chỗ đã sụp và đã sửa:

- **Lằn THỜI GIAN cũng là một `.body`** nhưng nó đã có việc riêng là tua thanh
  trắng. Không loại trừ thì kéo trên đó vừa tua vừa vẽ khung, hỏng cả hai.
- **Cờ chặn cú click sau khi quét** phải tự xoá bằng `setTimeout(…, 0)`, không
  được đợi `seekAt()` xoá hộ: chỉ lằn Thời gian, Cảnh chính và Giọng mới có
  `seekAt`, quét ở track Chữ là cờ kẹt lại và nuốt mất lần bấm kế tiếp.

### Ba cách tua, và vì sao chúng không đạp lên nhau

| cử chỉ | việc |
|---|---|
| kéo trên **thước Thời gian** | tua liên tục — đường có sẵn từ đầu |
| kéo **đầu kim** (`.ph::before`) | tua liên tục, từ bất kỳ chỗ nào thanh trắng đang đứng |
| **bấm suông** ở chỗ trống của track | đặt thanh trắng vào đó + bỏ vùng chọn |
| **kéo** ở chỗ trống của track | quét chọn nhiều clip — *không* tua |

Chỗ trống của track phải chia đôi như vậy vì **kéo** ở đó mà tua luôn thì hỏng:
mỗi lần định quét chọn là thanh trắng giật một cái trước khi kịp nhấc chuột lên,
đoạn nhấc tay đó không tránh được. Nhưng một cú **bấm** thì không có đoạn đó —
`bandDrag()` chỉ dựng khung khi đã đi quá 4px, nên nhánh "chưa dựng khung" là
một cú bấm thuần tuý, gọi `seekAt()` ở đó không cướp mất cử chỉ nào. Muốn tua
liên tục thì kéo đầu kim.

**Đầu kim là tay nắm duy nhất trên chính thanh trắng.** Cả `.ph` là
`pointer-events:none` (nếu không thì một vạch dọc suốt bảng sẽ nuốt mọi cú bấm
vào clip nằm dưới nó), riêng `::before` là `auto` — nên `e.target.id === 'ph'`
chỉ đúng khi chạm **đúng** đầu kim. `phDrag()` uỷ quyền từ `#tracks` chứ không
gắn thẳng vào `$('ph')`: `redrawTracks()` dựng lại ruột của `#tracks` nên
handler gắn trực tiếp sẽ rơi mất sau lần vẽ đầu tiên.

**Đầu kim neo bằng `margin-left` px chẵn, đừng dùng `translate(-50%)`.** Bản cũ
viết `transform:translate(-50%,-1px)` chung với `rotate:45deg` — CSS áp thuộc
tính `rotate` **sau** `transform` và xoay quanh tâm **chưa dịch**, đo ra tâm
viên kim rơi vào `x = 2.88px` thay vì `1px` và `y = 0.46px` nên nửa trên bị
`#tracks` cắt mất, nhìn thành một tam giác lệch. Không còn phép xoay nào thì
không còn chỗ nào để lệch (đo lại: lệch **0.000px**).

### Chép / dán thuộc tính

Nút **Chép thuộc tính** hiện với clip Cảnh chính / B-roll / Chữ. Nút **Dán
thuộc tính** chỉ hiện khi đã chép **và** clip đang chọn cùng loại. Dán áp cho cả
vùng chọn nhiều.

| loại | chép gì |
|---|---|
| Cảnh chính | `motion`, `align` |
| B-roll | `scale`, `anim_in`, `anim_out`, `adur` — **không** `x`/`y` |
| Chữ | hiệu ứng + toàn bộ khoá kiểu chữ (`TEXT_DEF`) |

`NOT_PROP` lọc bỏ mọi khoá làm nên **danh tính** clip: `text`, `src`, `png`,
`at`, `dur`, `lane`, `in`. Quan trọng nhất là `text` — `TEXT_DEF` có khoá đó
(nội dung mặc định), quên lọc là dán xong chữ của clip kia đè lên chữ đang có.

`x`/`y` nằm trong danh sách loại trừ đó chứ không riêng b-roll: chỗ đặt của cả
thẻ chữ lẫn tấm b-roll đều phụ thuộc vào chính khung hình nó đang che, chép sang
clip khác là đè nhầm vào mặt người hoặc vào chữ.

### Chép / dán cả clip (Ctrl/⌘ C · V)

Khác chép thuộc tính: đây chép hẳn clip, dán ra clip mới — cơ chế y hệt nút
nhân đôi (`dupScene` / `dupOv`), chỉ khác là bản chép sống qua nhiều lần dán và
dán được cả một cụm.

- **Cảnh chính**: chèn ngay sau cảnh đang chọn, giữ nguyên thứ tự lúc chép.
- **B-roll / Chữ**: neo cụm vào thanh trắng nhưng **giữ nguyên khoảng cách giữa
  các clip** — chép hai thẻ cách nhau 4s rồi dán ra thì vẫn cách nhau 4s. Lằn
  lấy bằng `freeLaneAt()` nên không bao giờ dán chồng lên clip đang có.
- **Giọng / Nhạc không dán được**: một folder chỉ có một file tiếng, nhân bản
  chỉ tổ chồng tiếng lên nhau.

`deckKey()` chặn sẵn khi tiêu điểm nằm trong ô nhập, nên Ctrl+C của người đang
bôi chữ trong ô "Nội dung" không bị cướp.

### Ba nút cắt

Cùng ký hiệu, cùng thứ tự ở mọi layer (`cutBtns()` + `bindCut()`). **Cả ba vẽ
cùng một hình: hai khối clip bị một vạch cắt đôi** — chỉ khác nhau ở nửa nào bị
làm mờ, và nửa mờ là nửa sẽ bị vứt.

| nút | việc | giữ lại |
|---|---|---|
| khối trái mờ | bỏ phần **trước** thanh trắng | phải |
| cả hai khối đậm | cắt đôi | cả hai |
| khối phải mờ | bỏ phần **sau** thanh trắng | trái |

Hai đời trước của bộ icon này đều hỏng vì cùng một lý do — **ba nút phải khác
nhau ngay từ hình khối, không phải khác ở sắc độ của một chi tiết nhỏ**:

- Đời 1 dùng một ngoặc lẻ `[` và `]`: nhìn ra là dấu cắt nhưng không biết bên
  nào còn lại — cùng một ngoặc `[` vừa đọc được là "cắt ở đây" vừa là "bắt đầu
  từ đây".
- Đời 2 dùng cặp `][` với một nửa làm mờ. Hai ngoặc là nét mảnh, kề sát nhau
  (`letter-spacing:-3px`), lại chỉ khác nhau ở độ đậm của **một nửa** — ở 32px
  ba nút trông gần như y hệt, phải nhìn thật kỹ mới phân biệt được. Đây chính
  là chỗ người dùng chỉ ra là "lỗi giao diện".
- Đời 3 (hiện tại) là SVG: hai hình chữ nhật đặc, một vạch cắt ở giữa, nửa bị
  vứt để `opacity .28`. Khác nhau ngay từ mảng khối nên nhận ra được ở cỡ nhỏ.

Cùng bài học đó áp cho **`⧉` nhân đôi và `⧉` chép thuộc tính** — cả hai đều là
*hai tờ giấy chồng nhau*, phải thêm dấu `+` vào nút nhân đôi mới tách được.

`cutOne(k, c, mode)` lo **cả ba kiểu cắt và cả năm loại clip** trong một hàm;
`cutSel(mode)` gọi nó cho từng clip trong vùng chọn. Trước đây mỗi loại một hàm
riêng (`splitScene` / `splitOv` / `splitAudio` / `trimAt`) — sửa một chỗ là quên
ba chỗ. Khác nhau đúng một điểm — **điểm cắt trong file nguồn**:

- **cảnh video** và **clip giọng/nhạc** có `in`: bỏ phần trước thì `in += off`,
  không thì phần giữ lại phát lại từ đầu file trong khi độ dài đã ngắn đi
- **cảnh ảnh**, **b-roll**, **thẻ chữ** là ảnh tĩnh, không có `in` để đẩy

Cả ba nút đòi thanh trắng nằm trong clip và cách hai đầu ít nhất `MIN_SEG`
(0.6s) — sát mép quá thì báo và không đụng gì tới clip.

Dấu ✕ dùng chung một kiểu cho mọi track: `.blkdel` 19×19, đỏ, bo 5px, và
`.on>.blkdel{display:flex}` — nghĩa là **chỉ hiện trên clip đang chọn**, ở tất
cả các track. Selector này từng bó trong `.blk` nên chỉ track Nguồn được ăn; ✕
của b-roll và thẻ chữ rơi về kiểu `<button>` mặc định: to bằng nửa clip, màu
xám, hiện thường trực.

Hai ngoại lệ:

- **Thẻ hook** không có ✕ (`drawHookTrack()` gỡ đi) — hook là bắt buộc.
- **✕ trên clip giọng/nhạc cuối cùng** không chỉ bỏ clip mà gỡ hẳn file khỏi
  folder, có hỏi lại. Bỏ clip cuối nghĩa là bỏ cả hàng tiếng đó khỏi video; để
  lại một track có file mà không clip nào thì render ra vẫn có tiếng, người dùng
  không hiểu tại sao.

**Thanh công tác của cảnh chỉ còn `✂` và `⧉`** — trùng đúng bộ của b-roll và thẻ
chữ. Hai nút `←` `→` đổi chỗ cảnh đã bỏ vì kéo thẳng trên timeline làm được
việc đó (kéo phải quá 4px mới tính, rê nhẹ hơn là click chọn). `⧉` chép **nguyên
cảnh** — cả `in`, `dur`, `align` — rồi chọn bản mới, hệt `dupOv` của hai layer
kia.

### Timeline: nhìn ra clip nào đang chọn, kéo được ở đâu

Ba dấu hiệu, mỗi cái trả lời một câu hỏi khác nhau:

| dấu hiệu | trả lời |
|---|---|
| viền 2px + quầng sáng ngoài, clip nổi lên `z-index:6` | *clip nào đang chọn* |
| `.grip.selg` — chỉ hai vạch của clip đang chọn sáng lên | *kéo được ở đâu* |
| `#dragtag` bám theo con trỏ | *thả ra thì được gì* |

**Tay nắm phải im khi không dùng tới.** Trước đây mọi ranh giới đều vẽ một vạch
mờ 45% — hàng chục vạch xám giống hệt nhau khắp timeline, mà từng cái lại quá
nhạt để nhìn ra là "kéo được". Giờ: 22% khi không đụng tới, 45% khi rê chuột vào
track, và **100% + quầng sáng trên clip đang chọn**. `redrawSelection()` bật tắt
`.selg` trực tiếp chứ không vẽ lại track — đổi clip đang chọn là thao tác rất
thường xuyên, vẽ lại ở đó sẽ phá và tạo lại hết các `<video>` thumbnail.

Vạch của track **Cảnh chính** là *ranh giới giữa hai cảnh*, nên vạch `i` sáng
khi cảnh `i` **hoặc** cảnh `i-1` đang được chọn.

**`#dragtag` là chỗ duy nhất còn hiện số giây** — bàn dựng không có ô nhập thời
gian nào, nên con số đang đổi phải đọc được ngay ở chỗ đang nhìn là con trỏ:

| kéo gì | nhãn |
|---|---|
| cả clip (b-roll / chữ) | `Lớp 2 · 13.5s` |
| đầu clip | `Bắt đầu 5.0s · dài 8.2s` |
| đuôi clip | `Dài 8.2s` |
| vạch giữa hai cảnh | `Cảnh 3: 4.2s · Cảnh 4: 2.8s` — **cả hai số**, vì một cú kéo đổi cả hai |
| đổi chỗ cảnh | `Cảnh 4 → vị trí 3` |
| kéo sang track khác | `Thả lên: đổi thành B-roll` |
| thả file từ Finder | `B-roll — ảnh/video dán đè lên cảnh` |

Nó phải `position:fixed` và nằm **ngoài `<main>`**: mọi tổ cha của timeline đều
`overflow:hidden`. Và `dragover` **không** bắn `mousemove`, nên đường thả file
từ Finder phải tự đặt lại toạ độ của thẻ trong chính handler đó.

**Lằn đích sáng lên khi kéo dọc** (`.lanehl`, xanh lá nếu là lằn mới). Không có
nó thì đổi lằn là một thao tác hoàn toàn mù — clip nhảy sang hàng khác mà không
có gì báo trước. Phải vẽ **SAU** `drawOvTrack()` trong cùng một frame: hàm đó
ghi đè `innerHTML` nên một thẻ thêm trước sẽ bị vứt ngay frame kế tiếp.

**Track nhận file kéo từ Finder từng bỏ sót layer Audio.** Bộ lọc cũ là
`/\b(br|src|mus)\b/` nhưng track tiếng mang class `aud` (`mus` là class của
`.trk.mus` đã không còn) — kéo một file mp3 vào thì không track nào sáng lên.
Giờ so thẳng bằng `classList.contains` trên `['br','src','aud']`.
