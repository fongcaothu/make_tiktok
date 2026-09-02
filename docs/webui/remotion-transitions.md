# Web UI — layer Remotion và Chuyển cảnh

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

### Layer Remotion — composite trong suốt, engine nằm ở `remotion-v2/`

Track thứ tám, nằm giữa **Chữ** và **B-roll**. Nó không phải một lớp phủ như hai
layer kia mà là **cả một composition Remotion** (React) được render riêng thành
một WebM VP8 có alpha, rồi ghép vào đường ffmpeg cũ như một clip b-roll mang cờ
`alpha`.

| | |
|---|---|
| state | khoá `remotion` trong `_plan.json`; `normalize_remotion()` giữ **toàn bộ** thuộc tính của từng clip, không lọc khoá |
| engine | `remotion-v2/` — Remotion 4.0.516 + React 19, chạy bằng Node 22 |
| cầu nối | `files/engine/remotion_bridge.py` → `remotion-v2/scripts/render-manifest.mjs` |
| composition | chỉ đăng ký đúng một cái cho bàn dựng: `ManifestVideo` (`src/Root.tsx` → `ManifestComposition.tsx`) |

**Clip Remotion dùng ĐÚNG bộ trường của B-roll và thẻ chữ** — `at`/`dur` (giây),
`lane`, `x`/`y`/`scale`/`round` (% khung), `anim_in`/`adur`. Nhờ vậy nó đi chung
gần hết đường code của hai layer kia: `drawClips`, `clipDrag`, lằn, khung chọn
trên khung xem thử, kéo/phóng, căn lề, cắt, nhân đôi, chép thuộc tính. Bảng
Thuộc tính cũng đúng bố cục ấy: nhóm **Cơ bản** (Cỡ · Bo góc · phần riêng theo
loại) rồi nhóm **Chuyển động**.

**Khác duy nhất là THƯ VIỆN HIỆU ỨNG**: 14 preset của Remotion thay cho 18 hiệu
ứng của V1. Không có ô toạ độ, z-index, opacity, rotate, ID hay "motion frames"
— chỗ đặt kéo trên khung xem thử, thời gian kéo trên timeline, thứ tự chồng lớp
là thứ tự lằn, y như mọi layer khác.

Bốn loại clip: `image` · `video` · `text` · `element`. **Không có `audio`** —
giọng đọc và nhạc đã có track riêng; thêm một đường tiếng thứ ba chỉ làm người
dùng phải nhớ nó nằm ở đâu. Plan cũ có clip `audio` thì `normalize_remotion()`
bỏ nó đi khi nạp.

**Quy đổi giây/% ↔ frame/pixel nằm ở ĐÚNG MỘT CHỖ: `remotion_manifest()`.** Bàn
dựng không bao giờ thấy frame, engine không bao giờ thấy %. Hộp gửi cho engine
neo theo **tâm** (`centered: true`), nên `ManifestComposition` chèn
`translate(-50%, -50%)` trước mọi phép khác; bỏ trống `style.height` nghĩa là tự
cao theo nội dung (thẻ chữ nhiều dòng). Plan cũ ghi frame + hộp pixel neo góc
trên-trái thì được đổi một lần lúc nạp — thiếu bước đó, mở lại project cũ là mọi
clip nhảy về giây 0 với độ dài 0.

**Node chỉ được đánh thức ở đúng một chỗ: `POST /api/remotion-init`.** Import
`remotion_bridge` là lazy ngay trong route đó và trong nhánh render có manifest;
`/api/init`, mở project và render ffmpeg thường không bao giờ chạm tới. Project
chưa khởi tạo layer thì đường đi giống hệt trước khi có tính năng này.

Ba chỗ phải để ý:

- **`-c:v libvpx` là bắt buộc.** WebM VP8 có alpha mang tag `alpha_mode=1`, nhưng
  decoder VP8 mặc định của ffmpeg chỉ nhả `yuv420p` và **mất sạch alpha**.
  `make_tiktok.py` thấy `alpha: True` thì ép decoder này.
- **Vị trí clip nằm ở `layer.style.x` / `style.y`, đơn vị PIXEL** của khung
  composition. Đặt `x`/`y` ở cấp ngoài cùng của layer thì `ManifestComposition`
  bỏ qua và clip dính góc trên-trái.
- **Thang tiến độ**: Remotion chiếm 0..82% (5% dựng frame, 77% encode VP8 alpha),
  cảnh chính nối tiếp 82..90%, encode cuối 90..99%. Encode alpha là bước dài nhất
  — dồn nó vào một dải 4% thì thanh tiến độ đứng im ở 7% suốt hàng chục phút
  trong khi log vẫn chạy, đúng lỗi đã bị người dùng gọi tên.

#### Thư viện animation và 14 preset chuyển động

Ngoài `remotion` + `@remotion/cli`, workspace cài sẵn bộ thư viện animation:
`@remotion/animation-utils` (dựng chuỗi transform), `@remotion/transitions`,
`@remotion/motion-blur`, `@remotion/paths`, `@remotion/shapes`, `@remotion/noise`,
`@remotion/layout-utils`, `@remotion/lottie`. Hôm nay chỉ `animation-utils` nằm
trên đường chạy (`motion.ts`); phần còn lại để dựng composition mới mà không phải
cài thêm giữa chừng.

`motionStyle()` trong `remotion-v2/src/motion.ts` cho **14 preset**: `none` ·
`fade` · bốn hướng `slide-*` · `zoom-in/out` · rồi bốn preset dùng **`spring()`**
(`pop`, `bounce-up`, `rotate-in`, `flip-x`, `flip-y`) và `blur-in` (CSS `filter`).
Ô "Motion frames" quyết định độ dài cho **cả** nhánh spring — `spring()` được gọi
với `durationInFrames: span`, không thì ô đó vô nghĩa với một nửa số preset.

**Danh sách preset được khai ở BA nơi, và có hai lưới chắn giữ chúng khớp nhau:**

| nơi | vai trò |
|---|---|
| `remotion-v2/src/types.ts` (union `MotionName`) | bản khai **gốc** — engine chạy theo nó |
| `REMOTION_MOTIONS` trong `files/web/webui.py` | kiểm manifest gửi lên + đổ vào ô chọn (qua `/api/init`) |
| `remMotionAt()` trong `files/web/static/app.js` | vẽ **khung xem thử** |

- `test_remotion_workspace.py` đọc thẳng `types.ts` và so với `REMOTION_MOTIONS`
  (và với bảng nhãn `REMOTION_MOTION_LBL`). Lệch một preset là báo ngay.
- `remotion-v2/src/preview-parity.test.ts` **bóc `remMotionAt` ra khỏi `app.js`**
  bằng `new Function` rồi so với `motionStyle()` trên **mọi preset × 4 độ dài ×
  từng frame**. Đây là bài học của `OV_FX`: "xem thử một đằng, render một nẻo"
  không bao giờ phát ra lỗi, chỉ là một ngày nào đó người dùng nói nó không giống.

Ô chọn trên bàn dựng **không chép tay danh sách nữa** — `/api/init` đẩy thẳng
`REMOTION_MOTIONS` + nhãn tiếng Việt sang JS. Preset đang dùng mà không còn trong
danh sách vẫn được hiện ra, không thì mở một plan cũ là ô chọn lặng lẽ đổi chuyển
động của clip.

**Bảng spring trong `app.js` lấy từ chính `spring()` của Remotion, không tính
tay** — 193 mẫu theo `u = frame/span` cho mỗi giá trị `damping` đang dùng
(9 · 11 · 12 · 14), sinh ở fps 30. Ba chỗ phải để ý:

- `spring({durationInFrames: span})` đúng bằng đường cong tự nhiên bị kéo vào
  `span`: `natural(frame × measureSpring/span)`. Nhờ vậy một bảng theo `u` phủ
  được **mọi** độ dài, không phải một bảng cho mỗi `span`.
- **`spring()` của Remotion có các đoạn PHẲNG rộng ~0,08 frame** (nó nhớ kết quả
  theo một khoá làm tròn), nên tăng số mẫu lên cũng không khớp tuyệt đối được.
  Đo trên toàn bộ preset: lệch nhiều nhất **1,27px** (trên biên độ 140px của
  `bounce-up`), **0,21°** (trên 90° của `flip-*`), **0,001** hệ số scale, và
  **0** ở opacity. Trên khung xem thử rộng ~310px thì 1,27px thành 0,4px.
- Mọi độ dài **tính bằng pixel** trong transform đều phải quy về pixel của khung
  xem thử, **kể cả `perspective`**: để nguyên `1200px` trên một thẻ rộng ~310px
  thì cú lật trong preview phẳng hơn hẳn bản render. Nhân cả kích thước lẫn
  `perspective` cho cùng một hệ số thì phép chiếu là một phép đồng dạng — khớp
  chính xác, không phải xấp xỉ.

`makeTransform()` in `scale` ra **hai đối số** (`scale(1.2, 1.2)`); bản preview in
y hệt để bài kiểm parity so thẳng chuỗi, không phải chuẩn hoá trước.

#### Remotion Elements — 30 khối dựng sẵn lấy từ repo Remotion

`remotion-v2/src/elements/` chứa **30 element** của thư viện
[Remotion Elements](https://www.remotion.dev/elements): nền động, phụ đề theo
từng chữ, biểu đồ, lower third, bản đồ bay, khung YouTube, bút dạ vẽ tay…

**Chúng KHÔNG phải một gói npm.** Mỗi element là **đúng một file `.tsx`** nằm
trong repo `remotion-dev/remotion` (`packages/docs/elements/<nhóm>/<tên>/`), làm
ra để chép vào dự án rồi sửa. Trang web có nút "Install in Studio" nhưng nút đó
chỉ bắn file vào một Remotion Studio **đang chạy**; không có lệnh CLI nào lấy cả
bộ. Vì vậy có `scripts/sync-elements.mjs`:

```bash
cd remotion-v2
npm run elements:sync     # tải về + sinh lại registry
npm run elements:check    # chỉ báo file nào đã khác bản trên main
npm run studio            # mở Studio, thấy đủ 30 element + ManifestVideo
```

Bốn chỗ phải để ý:

- **Kích thước / fps / độ dài đọc từ `element-definitions.ts` của chính repo
  Remotion**, không đoán. Một element khai 640×200 mà đặt vào khung 1920×1080
  thì nó nằm lọt thỏm giữa một mảng đen. Script bóc luôn tên component từ dòng
  `import` trong file đó, rồi sinh `src/elements/registry.gen.ts`; `Root.tsx`
  chỉ `.map()` qua registry nên **thêm element mới không phải sửa `Root.tsx`**.
  Id của composition thay `/` bằng `-` (id không nhận dấu gạch chéo).

- **Dùng API cây git MỘT lần rồi tải qua `raw.githubusercontent`.** GitHub cho
  60 request/giờ với IP không đăng nhập; gọi API cho từng thư mục là hết hạn
  mức giữa chừng, còn `raw` thì không ăn vào hạn mức đó.

- **Bốn element nền vẽ bằng WebGL** (`@remotion/effects`: liquid-contours,
  paper-texture, notebook-paper, rotating-starburst). Chrome headless mặc định
  **không cấp được WebGL2 context** và render chết ngay ở frame đầu với
  `Failed to acquire WebGL2 context`. Vì vậy `remotion.config.ts` quay lại — và
  trong đó **chỉ có đúng một dòng** `Config.setChromiumOpenGlRenderer('angle')`.
  Mọi thứ khác (codec, image format, pixel format, ghi đè) vẫn do
  `scripts/render-manifest.mjs` truyền trên dòng lệnh, để một bản render không
  phụ thuộc vào việc file config có mặt hay không.

- **`maps/watercolor-map` tải ảnh nền từ `collection.cooperhewitt.org`** nên nó
  chết vì `delayRender()` hết giờ khi host đó chậm hoặc bị chặn. Đó là chuyện
  của chính element, không phải của bộ khung — các element khác không đụng tới.

Phụ thuộc kéo theo (đều pin đúng bản của core): `@remotion/captions` ·
`effects` · `google-fonts` · `layout-utils` · `media` · `rough-notation` ·
`sfx` · `shapes`, cộng `@turf/turf` và `maplibre-gl` cho hai element bản đồ.

**Thư viện element nằm ở tab thứ ba của bảng Thuộc tính.** Kéo một ô xuống track
Remotion là ra một clip ngay tại chỗ thả (lằn tính theo chiều dọc); bấm một ô thì
clip rơi vào thanh trắng — đường đó cũng là đường duy nhất trên điện thoại, vì
chạm một ngón **không** sinh ra kéo thả HTML5 (đúng bài học của thư viện Chuyển
cảnh). Độ dài mặc định lấy đúng độ dài tác giả element khai, không phải một con
số tròn: nhiều element kể một câu chuyện có mở đầu và kết.

Ô trong thư viện mang **ảnh xem trước thật** của element (`remotion.media` phục
vụ, `elements.json` giữ URL) — tên một mình không nói được nó trông thế nào.

**Khung xem thử hiện element bằng chính tấm ảnh đó, không chạy React.** Chỗ đặt,
cỡ, nhịp, hiệu ứng thì vẫn tính thật và khớp bản render; chỉ phần ruột của
element là một khung đứng yên. Bàn dựng không có cách nào chạy một composition
Remotion.

**Element chưa nhận prop.** 24/30 element viết cứng nội dung bên trong
(`React.FC` không tham số); 6 element còn lại (3 phụ đề, 2 bản đồ, spinning text
wheel) có sẵn props nhưng bàn dựng chưa đổ vào. Muốn sửa chữ trong một element
thì hôm nay phải mở `npm run studio` — phần lớn element dựng bằng
`Interactive.Div` nên chỉnh được bằng chuột. Cho element nhận prop nghĩa là
**fork từng file** (đổi hằng số trong đó thành prop), làm được nhưng là việc của
từng element một.


### Chuyển cảnh — tab thứ hai của bảng Thuộc tính

> **TAB NÀY ĐANG TẠM ẨN** (2026-08-14, người dùng thấy thư viện chưa dùng được).
> Bật lại: đổi `const TRTAB = false` trong `webui.py` thành `true` — **không gỡ
> gì khác**. Mọi thứ dưới đây vẫn nguyên và vẫn chạy:
>
> - engine vẫn đọc khoá `tr` trong `_plan.json` và vẫn render chuyển cảnh
> - khung xem thử chính vẫn vẽ chuyển cảnh của plan đã có
> - thẻ chuyển cảnh vẫn hiện trên timeline; bấm vào thì báo tab đang ẩn thay vì
>   im lặng không làm gì
>
> Nghĩa là một project đã đặt chuyển cảnh từ trước không mất gì trong lúc tab
> ẩn. Hai chỗ đổi theo cờ này: `deckTab()` không mở được pane đang ẩn, và
> `trPick()` trả về ngay — bấm suông vào vạch giữa hai cảnh trở lại không làm
> gì, đúng như trước khi có tính năng này. Còn một tab thì hàng tiêu đề vẽ lại
> thành dòng chữ "Thuộc tính" như cũ (`.ptabs.onetab`).

Hàng tiêu đề bảng Thuộc tính có hai tab: **Thuộc tính** và **Chuyển cảnh**. Tab
thứ hai là thư viện đầy đủ transition của `xfade`; kéo một ô thả vào **vạch giữa
hai cảnh chính** là đặt chuyển cảnh ở đó.

| thao tác | việc |
|---|---|
| kéo một ô thả xuống track Cảnh chính | đặt vào **ranh giới gần con trỏ nhất** |
| rê chuột vào một ô | hiện ảnh động của kiểu đó trong một thẻ nổi |
| bấm suông vào vạch giữa hai cảnh | chọn ranh giới đó, tab tự mở |
| bấm một ô khi đã chọn vạch | đặt vào vạch đang chọn |
| bấm thẻ trên timeline | chọn lại ranh giới đó để sửa |
| ô "Thời lượng" · nút 🗑 | đổi độ dài · bỏ chuyển cảnh |

#### Chuyển cảnh vẽ thẳng trên khung xem thử chính

Trong cửa sổ `[T, T+td]`, khung xem thử **chạy đúng chuyển cảnh** chứ không cắt
thẳng. Bấm vào một vạch hay đặt một chuyển cảnh thì `trFocus()` đẩy luôn thanh
trắng vào **giữa** cửa sổ — cửa sổ chỉ dài vài phần mười giây, đứng ngoài nó thì
bấm xong không thấy gì đổi và tưởng là nút không ăn.

`trFocus()` phải gọi `setTime()` **rồi `tickPlayhead()`**. `setTime()` một mình
chỉ đổi `PVT` và kéo tiếng theo, không vẽ lại khung — đường tua chuẩn
(`seekAt`) luôn là cặp hai hàm này. Thiếu hàm sau thì thanh trắng nhảy vào giữa
chuyển cảnh mà khung vẫn đứng hình cũ; đã sụp đúng như vậy.

**Hai tầng cảnh, một hàm vẽ.** `#pvclip` giờ có `#pvdeckA` và `#pvdeckB`, mỗi
tầng đủ bộ `pvbg` + `pvbgvid` + `pvzoom` + `pvmotion` + `pvimg` + `pvvid`. Tầng
A là tầng gốc và là tầng duy nhất khi không có chuyển cảnh; tầng B chỉ bật lên
trong cửa sổ và mang cảnh sắp tới.

Cả hai đi qua **cùng một** `paintDeck(D, i, u, bgOn, editable)` — tách ra từ
chính ruột `paintStage()` cũ, không viết lại. Chép thành hai bản thì hai bản sẽ
trôi khỏi nhau ngay lần sửa đầu tiên, mà `paintDeck()` là chỗ giữ toàn bộ phép
toán khớp với `zoompan` của engine.

Ba thứ **cố ý ở lại `paintStage()`**, không vào `paintDeck()` — chúng nói về
THỜI ĐIỂM, không phải về một tầng:

| | vì sao |
|---|---|
| class `.now` trên clip timeline | phải là cảnh playhead đang chạy qua (`sceneAt`), không phải cảnh của tầng A |
| `applyLevels()` | âm lượng tiếng gốc theo cảnh hiện tại, một lần cho cả khung |
| `paintOvEdit()` | khung chọn của lớp phủ, nằm ngoài cả hai tầng |

`u` của tầng A phải chia cho **`dur + td`**, không phải `dur`: cảnh trái được
engine dựng dài thêm `td` nên chuyển động của nó chạy trên cả đoạn nối dài.
Chia cho `dur` là suốt cửa sổ chuyển cảnh chuyển động chạy nhanh hơn bản render.

Tiếng gốc của cảnh **sắp tới** không nghe được trong cửa sổ (thẻ `<video>` của
tầng B là `muted`) — nhiều nhất là `td` giây, đổi lại không phải lo hai nguồn
tiếng chồng nhau.

#### Mặt nạ sinh từ chính ffmpeg — không có công thức CSS nào để chép sai

Chia hai đường:

| nhóm | cách vẽ | số kiểu |
|---|---|---|
| `slide*` `cover*` `reveal*` | `transform: translate` trên cả hai tầng (`TX_MOVE`) | 12 |
| còn lại | **mặt nạ alpha** cắt tầng B | 46 |

Mặt nạ **không viết tay**: `/api/xfade-mask` chạy chính `xfade` giữa một khung
**đen** và một khung **trắng**, kết quả đúng bằng profile alpha của kiểu đó, rồi
xếp `MASK_N` = 24 khung thành một sprite. Đặt nó lên tầng B bằng `mask-image` là
ra `mix(A, B, mask)` — đúng thứ `xfade` làm. Nhờ vậy **không có 46 công thức CSS
nào để chép sai** — đúng cái bẫy "xem thử một đằng render một nẻo" đã ghi ở mục
"18 hiệu ứng".

Nhóm trượt phải tách ra vì vẽ bằng mặt nạ thì chúng ra giống một cú lau: mặt nạ
chỉ nói *chỗ nào lộ ra*, không nói *cả tầng dịch đi đâu*.

Ba chỗ phải để ý:

- **`extractplanes=r` đòi RGB PHẲNG (`gbrp`).** Để `xfade` tự chọn định dạng
  thì ffmpeg báo `could not choose their formats` và không ra file nào. Và
  **không được đi qua `format=gray`**: phép đổi rgb→luma dùng dải giới hạn
  16..235, tức mặt nạ không bao giờ đóng kín lẫn mở hẳn. Đo trên bản hiện tại:
  `fade` cho alpha tâm khung `4 → 244` tuyến tính, `wipeleft` cho `0` rồi `253`.

- **`TRMASK_N` bên JS phải trùng `MASK_N` bên Python.** Khung hiện ra là
  `floor(p × N)`.

- **`PVW`/`PVH` đọc bằng `offsetWidth`**, nên `mask-size`/`mask-position` tính
  bằng px là toạ độ **chưa** nhân mức phóng của khung xem thử — cùng hệ quy
  chiếu với mọi phép đo khác bên trong `#stage`. Đây đúng là luật đã ghi ở mục
  "Những chỗ đã sai".

Kiểm chứng: render thật rồi so với khung xem thử ở cùng một mốc.
`slideleft` giữa hai cảnh 4s, `td` 0,5 — bản render đặt đường nối ở **giữa
khung** (x ≈ 540/1080) tại `t = 4,25`, còn khung xem thử dịch hai tầng
**±156,5px** trên tầng rộng 313px, cũng đúng 50%.

#### Thư viện: thẻ chữ, rê chuột mới hiện ảnh động

Mỗi ô là một **thẻ chữ** cao 30px. Rê chuột vào thì ảnh động hiện ra trong
**đúng một thẻ nổi** `#txhov` (`position:fixed` — `#txlist` và mọi tổ cha đều
cắt nội dung tràn ra, cùng bài học với ô chọn màu).

Bản trước cho mỗi ô một ảnh động chạy liên tục và người dùng nói thẳng là giật
máy: 58 sprite cùng chạy một lúc, mỗi ô cao 102px nên cả danh sách dài gấp ba.
Một thẻ nổi thì **một animation chạy tại một thời điểm**, và sprite chỉ được tải
về khi thật sự có người nhìn nó.

Ba chỗ phải để ý:

- **Gán lại `background-image` không đủ để chạy lại từ khung 0.** Phải
  `animation:'none'` → đọc `offsetWidth` → trả về `''`; không thì rê chuột dọc
  một hàng ô, ô nào cũng bắt đầu ở giữa chừng.
- **`drawTransPane()` phải gọi `trHover(null)` ngay đầu.** Vẽ lại danh sách giữa
  lúc đang rê chuột thì ô cũ bị vứt đi và `mouseleave` không bao giờ bắn — thẻ
  nổi dính lại giữa màn hình.
- **Điện thoại thoát hẳn khỏi đường này.** Một cú chạm vẫn bắn `mouseenter`
  nhưng **không bao giờ** bắn `mouseleave`. Ở đó đường xem trước là bấm để đặt
  luôn — `trFocus()` đưa thanh trắng vào giữa cửa sổ nên thấy ngay trên khung
  chính.

#### Ảnh động của một kiểu chuyển cảnh

Dựng bằng **chính bộ lọc `xfade`** (`xfade_strip()`), không phải một bản vẽ gần
đúng. Định dạng là **sprite sheet — 14 khung xếp ngang trong một ảnh tĩnh**, CSS
dịch từng bước bằng `animation: steps()`:

```css
@keyframes txsprite{ to{ background-position-x: calc(var(--w) * var(--n) * -1) } }
.txsp{ --n:14; background-size: calc(var(--w) * var(--n)) 100%;
       animation: txsprite var(--sp) steps(var(--n)) infinite }
```

**Đã làm bằng GIF trước rồi bỏ.** File sinh ra hoàn toàn hợp lệ (27 khung, có cả
khối `NETSCAPE2.0` lặp vô hạn) nhưng gặp trình duyệt không cho ảnh tự chạy thì ô
xem trước đứng im ở khung đầu — tức đúng cái lỗi nó sinh ra để chữa. Sprite chỉ
là một ảnh tĩnh bị dịch nên không còn phụ thuộc chính sách animation ảnh, lại
nhẹ hơn (8 KB so với 45 KB) và dừng/chạy/đổi nhịp được từ CSS.

Bốn chỗ phải để ý:

- **`--n` bên CSS phải trùng `PREV_N` bên `webui.py`.** Vì vậy `fps` truyền cho
  ffmpeg là `PREV_N / tổng_thời_lượng` chứ không phải một con số tròn — thừa hay
  thiếu một khung là vòng lặp giật một cái ở mối nối.

- **`--w` đi thẳng vào phép tính trong `@keyframes`**, nên đổi cỡ ô chỉ là đặt
  lại `--w`; bước dịch tự đổi theo.

- **Sinh sẵn cả bộ lúc khởi động server** (`warm_xfade()`, thread nền). Không có
  bước này thì lần đầu mở tab là một loạt request ảnh, mỗi cái đợi một lần
  ffmpeg và tất cả xếp hàng sau `XPREV_LOCK` — mà trình duyệt chỉ mở 6 kết nối
  một lúc nên các request API khác cũng kẹt theo. Đo được: 58 sprite trong **~3
  giây**, tổng **1,1 MB**, nằm trong `~/Library/Caches/make_tiktok/xfade/` nên
  chạy một lần cho cả đời máy và không đụng folder của người dùng.

- **Ghi ra file tạm rồi mới `replace()`.** Hai tab cùng mở thì không bao giờ có
  ai đọc phải một file đang viết dở.

Hai khung mẫu dựng bằng `gradients` + `drawgrid`: **`x0/y0/x1/y1` phải khai rõ**
— mặc định của `gradients` là ngẫu nhiên theo seed, bỏ trống thì mỗi lần sinh
lại ra một kiểu khác và rất hay ra một mảng gần như một màu phẳng. Lưới trắng là
thứ làm cho những kiểu **không đổi bố cục** — `pixelize`, `hblur`, `dissolve`,
`fadegrays` — nhìn ra được; làm mờ một tấm gradient trơn thì vẫn ra đúng tấm
gradient đó.

#### Chiều cao: `max-height` một mình KHÔNG cho ra thanh cuộn

`.sidepanel` là `overflow:hidden`. Đặt `max-height` cho `.txlist` thì hết chỗ là
cả danh sách bị panel xén ngang và thanh cuộn bên trong **không bao giờ bật** —
người dùng không xem được những kiểu nằm dưới. Phải cho chiều cao chạy hết chuỗi
`panel → pane → list` bằng flex (`min-height:0` ở từng mắt), rồi list mới biết
nó còn bao nhiêu chỗ. Đo sau khi sửa: `clientHeight` 411, `scrollHeight` 670.

Trên điện thoại tab này ăn ~290px ở hàng dưới. Chỗ đó lấy từ **preview**
(`body.txtab .deck{grid-template-rows:36% 1fr auto}`) chứ không lấy từ timeline:
đang ở tab này thì việc phải làm là *chạm vào vạch giữa hai cảnh*, mà timeline
còn 118px thì không cuộn tới nổi track Cảnh chính. Đo được: timeline 118 → 283px,
preview 406 → 292px.

**Danh sách transition đọc THẲNG từ ffmpeg trên máy**, không chép tay:
`xfade_names()` chạy `ffmpeg -h filter=xfade` rồi bóc mọi dòng `..FV` có mã
≥ 0 (bỏ `custom` — nó đòi một biểu thức riêng, không phải một kiểu chọn được).
Đo trên ffmpeg 8.1.2: **58 kiểu**. Bảng `TRANS_LBL` bên `webui.py` chỉ thêm hai
thứ ffmpeg không có — nhãn tiếng Việt và họ hình dạng để xếp nhóm; kiểu nào
ffmpeg trả về mà bảng chưa có nhãn thì vẫn hiện, rơi vào nhóm "Khác" với chính
tên ffmpeg. Nâng ffmpeg lên bản có thêm transition là UI tự có, không sửa gì.

#### Tổng độ dài video KHÔNG đổi vì có chuyển cảnh

Đây là ràng buộc quan trọng nhất của cả tính năng. `xfade` chồng hai clip lên
nhau `td` giây, tức bình thường tổng phải **ngắn đi** `td` — mà ngắn đi thì mọi
thứ khác lệch theo: lớp phủ b-roll / thẻ chữ neo theo giây tuyệt đối, giọng đọc,
nhạc, hook, và cả `planTotal()` bên web UI.

Cách giữ nguyên: **canh trái được dựng dài thêm đúng `td`**, và phần chồng lấp
ăn vào chính phần nối dài đó.

```
build_clip(src, d + pads[i], …)     pads[i] = td cua ranh gioi NGAY SAU canh i
xfade offset = acc - td             acc = do dai da ghep duoc
```

Nhờ vậy `(d₀+td) + d₁ − td = d₀ + d₁`. Đo trên bản render thật: 4 cảnh × 4s với
hai chuyển cảnh 0,5s và 0,7s ra **đúng 16,000s**, và cửa sổ chuyển cảnh nằm ở
`[T, T+td]` — tức ngay **sau** giây ranh giới, không phải giữa nó.

Khung xem thử chính vẽ đúng cửa sổ đó — xem mục ngay dưới.

#### Neo vào cảnh BÊN PHẢI, không phải một mảng theo chỉ số ranh giới

```json
"scenes": [ …, {"src": "02.png", "dur": 4, "tr": {"fx": "slideleft", "dur": 0.5}} ]
```

`tr` nghĩa là "chuyển cảnh đi **vào** cảnh này". Neo vào chính đối tượng cảnh
nên kéo đổi chỗ, cắt, xoá cảnh đều không làm chuyển cảnh trôi sang ranh giới
khác — đúng bài học của `MULTI` (giữ tham chiếu, không giữ chỉ số).

Bốn chỗ phải chủ động **bỏ** `tr`, thiếu chỗ nào là tự đẻ ra một chuyển cảnh
không ai đặt:

| chỗ | vì sao |
|---|---|
| `dupScene()` | bản sao nằm giữa bản gốc và cảnh sau — một ranh giới hoàn toàn mới |
| `cutOne()` nửa phải | chuyển cảnh là của ranh giới bên trái cảnh gốc, nửa trái vẫn đang giữ |
| `pasteClips()` | bản dán rơi vào ranh giới khác hẳn chỗ đã chép |
| `NOT_PROP` | dán thuộc tính sang clip khác — cùng cái bẫy với `text` |

#### `trFix()` phải nằm trong `drawSrcTrack()`

Không phải trong `redrawKeepInsp()`: track Cảnh chính còn được vẽ lại thẳng từ
các vòng kéo (`redrawTracks`) và từ `drawAll()` lúc mở folder. Để ở một chỗ trên
thì kéo vạch làm cảnh ngắn lại mà `tr.dur` không bị kẹp theo, và plan cũ nạp lên
vẫn giữ một kiểu ffmpeg không có thật. Nó dọn bốn thứ:

- cảnh **đầu tiên** không thể có chuyển cảnh đi vào — không có cảnh nào trước nó
- `fx` không có trong `xfade_names()` của máy này thì bỏ. **Chỉ lọc khi `TRC` đã
  nạp xong** — chưa nạp mà lọc thì cả timeline bị dọn sạch chuyển cảnh chỉ vì
  một vòng gọi `/api/init` còn đang chờ
- `dur` bị kẹp trong `[0,08 · 0,9×min(cảnh trái, cảnh phải)]`; hết chỗ thì bỏ hẳn
- `TRSEL` trỏ ra ngoài mảng thì thả ra

Engine kẹp **lần nữa** trong `scene_joins()` — plan cũ và plan chép tay vẫn nằm
trên đĩa, mà render hàng loạt đọc thẳng `_plan.json` chứ không qua UI.

#### Cảnh video phải còn dư vật liệu, không thì bỏ chuyển cảnh

Cảnh trái được dựng dài thêm `td`, mà `seek_in()` gặp `dur` vượt độ dài file thì
rơi về `-stream_loop -1` — tức cảnh **tự nhảy về đầu file** đúng lúc đang chuyển
cảnh. `scene_joins()` vì vậy còn kẹp thêm theo phần file còn thừa
(`duration_of − 0,05 − in − dur`); dư không đủ `TD_MIN` thì bỏ hẳn chuyển cảnh
và in một dòng cảnh báo. Đo được: file 3,2s dùng 2,8s → chuyển cảnh 0,6s tự rút
còn **0,35s**, tổng vẫn đúng 5,800s; dùng 3,15s → bỏ chuyển cảnh, tổng 6,17s.

#### `stitch()` gom đoạn, không xfade từng cặp

Ranh giới **không** có chuyển cảnh vẫn đi đường concat copy như cũ; chỉ những
ranh giới có chuyển cảnh mới phải qua `xfade`. `stitch()` gom các clip liền nhau
không có chuyển cảnh thành một đoạn, concat copy từng đoạn, rồi mới xfade các
đoạn với nhau. Timeline 20 cảnh có 2 chuyển cảnh vì vậy tốn **2** lần xfade chứ
không phải 19, và đường "không có chuyển cảnh nào" là đúng một dòng `concat()` y
hệt bản cũ.

Cờ CLI `--transition fade|whip` vẫn còn và vẫn chạy như cũ: không cảnh nào khai
`tr` thì nó áp cho **mọi** ranh giới.

#### Ba chỗ giao diện phải để ý

- **Cả track là vùng thả, không riêng cái vạch 13px.** `trNearest()` tính ranh
  giới gần con trỏ nhất; bắt người ta nhắm trúng một dải 13px bằng con trỏ chuột
  là thao tác hỏng ngay từ thiết kế. Trong lúc kéo, vạch nở ra 34px
  (`body.txdrag`) và vạch đích sáng lên, còn `#dragtag` nói rõ "cảnh 2 → 3".

- **`.txb` phải `z-index` > 6.** Đó là mức của một `.blk` đang được chọn; thấp
  hơn thì cảnh đang chọn đè lên đúng nửa thẻ, đọc ra một tên cụt ngang.

- **Ô "Thời lượng" phải nằm trong `<div class="insp compact">`.** Mọi luật cao
  32px của một ô điều khiển đều treo dưới selector `#p-deck .insp.compact` — một
  `<div>` trần thì ô bị dựng thành cột: icon một dòng, số một dòng, đơn vị một
  dòng nữa. Cùng cái bẫy đã ghi ở mục "Bảng Thuộc tính".

- **Trên điện thoại không có kéo thả HTML5.** Đường dùng được là *chọn vạch
  trước, bấm ô sau*. Mà luật mobile `.grip{pointer-events:none}` (chỉ vạch của
  cảnh **đang chọn** mới bấm được) làm việc đó thành ba bước. Vì vậy có
  `body.txtab`: đang mở tab Chuyển cảnh thì **mọi** vạch của track Cảnh chính
  đều bấm được và rộng 30px. Bàn phím desktop không đổi gì.
