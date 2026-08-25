# make_tiktok — dựng video tin tức dọc 1080×1920

Công cụ tự dựng video TikTok từ một thư mục nguồn: ảnh/video + giọng đọc + nhạc
nền + hai lớp phủ thương hiệu. Có web UI dạng bàn dựng với timeline nhiều layer
kiểu CapCut.

Chạy hoàn toàn cục bộ, không cần Flask hay npm — chỉ Python chuẩn + ffmpeg.

---

## Chạy

```bash
python3 files/webui.py --port 8799
```

Mở `http://127.0.0.1:8799`. Cổng 8765 đã bị app khác của người dùng chiếm, đừng
dùng lại.

Tuỳ chọn dòng lệnh:

| cờ | mặc định | ý nghĩa |
|---|---|---|
| `--port` | 8799 | cổng web |
| `--start` | thư mục hiện tại | thư mục mở đầu trong trình duyệt file |
| `--outdir` | *(trống)* | thư mục xuất chung; để trống thì lưu ngay trong folder nguồn |
| `--musicdir` | `./Nhacnen` | kho nhạc nền dùng chung |
| `--api-key` | *(trống)* | khoá OpenAI API cho nút **AI viết lại**; trống thì đọc `OPENAI_API_KEY` rồi `~/.openai_key` |
| `--ai-model` | `gpt-5.5` | model dùng để viết lại |
| `--google-key` | *(trống)* | khoá Google Custom Search cho nút **Tìm thêm source**; trống thì đọc `GOOGLE_API_KEY` rồi `~/.google_cse` |
| `--google-cx` | *(trống)* | Search engine ID đi kèm `--google-key` |
| `--transcribe-model` | `gpt-4o-transcribe` | model nghe lời nói trong video Facebook |
| `--vision-model` | *(theo `--ai-model`)* | model đọc keyframe; phải nhận image input |
| `--facebook-cookies` | *(trống)* | `cookies.txt` cho bài Facebook cần đăng nhập |

Dựng thẳng bằng CLI (web UI gọi lại đúng lệnh này):

```bash
python3 files/make_tiktok.py "<folder>" --plan "<plan.json>" --out "<thư mục xuất>"
```

---

## Cần gì để chạy

### Bắt buộc

| thứ | phiên bản đang dùng | dùng để làm gì | kiểm |
|---|---|---|---|
| **Python 3** | 3.14.6 | chạy server + engine | `python3 -V` |
| **ffmpeg** | 8.1.2 | dựng video, trộn tiếng | `ffmpeg -version` |
| **ffprobe** | kèm ffmpeg | đọc độ dài, kích thước | `ffprobe -version` |
| **VieNeu-TTS v3 Turbo** | ONNX int8 | giọng đọc — xem mục riêng | `/api/init` → `tts.ready` |
| **Pillow** | 11.3.0 | vẽ ảnh hook, ảnh nguồn, thẻ chữ | xem mục dưới |

Không cần cài gói Python nào ngoài chuẩn — server dùng `http.server`, không
dùng Flask.

**Pillow nằm ở interpreter khác.** Python chạy server (3.14) *không* có Pillow.
Mọi việc vẽ ảnh gọi sang một Python khác qua `subprocess`.
`find_pillow_python()` dò theo thứ tự:

```
.vieneu-v3-turbo/src/.venv/bin/python   ← đang dùng cái này (Pillow 11.3.0)
sys.executable                          ← chốt chặn cuối
```

Venv của VieNeu nằm **ngay trong dự án** và sẵn có Pillow, nên ứng viên đầu
tiên cũng là ứng viên duy nhất cần tới. Không cái nào có Pillow thì `/api/init`
trả `hook.ready = false` và không tạo được ảnh hook/nguồn/thẻ chữ — phần còn
lại vẫn chạy.

### Tuỳ chọn — thiếu thì mất tính năng tương ứng

| thứ | thiếu thì mất gì | kiểm |
|---|---|---|
| **yt-dlp** (2026.07.04) | không tách được MP3 từ link YouTube/TikTok | `yt-dlp --version` |
| **swiftc** (Xcode CLT) | nút **Tách nền** của b-roll bị khoá | `/api/init` → `cutout.ready` |
| **khoá OpenAI API** | nút **AI viết lại** bị khoá, phải tự sửa lời đọc | `/api/init` → `ai.ready` |
| **khoá Google Custom Search** | popup "Tìm thêm source" chỉ ra link bài, không ra ảnh | `/api/init` → `search.engine` |
| **font** trong `templates/<bộ>/fonts/` | chữ rơi về Arial, sai nhận diện | xem `/api/init` → `nguon.missing` |
| **file nền** `hook-bg.png`, `nguon-bg.png` | chữ vẽ trên nền trong suốt | như trên |

UI tự khoá nút và ghi rõ lý do khi thiếu, không văng lỗi.

### Kết nối ra ngoài dự án

Từ **2026-08-14** dự án **tự chứa**, trừ mạng. Không còn móc nối nào tới
`~/Tiktok-news/` — engine giọng đọc, model, và cả Python có Pillow đều nằm
trong `.vieneu-v3-turbo/`.

**Mạng** chỉ cần khi tách nhạc/video từ link, nhập bài báo, và AI viết lại.
**Đọc giọng thì hoàn toàn offline.**

Bộ template cũng đã clone hẳn vào dự án (`templates/dieucay/`).

### Kiểm nhanh toàn bộ

```bash
curl -s http://127.0.0.1:8799/api/init | python3 -m json.tool | head -40
```

Đọc `tts.ready`, `tts.vieneu.ready`, `hook.ready`, `nguon.missing`, `ytdlp`,
`ai.ready`.

---

## Tính năng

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

### Ảnh hook và ảnh nguồn

Hai lớp phủ PNG có alpha, sinh bởi `files/tpl_render.py` theo số đo trong
`templates/<bộ>/spec.json`:

- **hook** — nền gradient + logo + ngày (tự lấy hôm nay) + tiêu đề, tự xuống
  dòng và thu nhỏ cho vừa ô, mờ dần 0.5s cuối rồi tắt
- **nguồn** — vạch `Theo: <tên nguồn>` + logo, phủ suốt video, ghi thẳng ra
  `nguon.png` trong folder ngay khi gõ tên

Đổi thiết kế thì sửa `spec.json`, không sửa code. Có hai bộ: `khongsocho`
(mặc định) và `dieucay` (3 mẫu).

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
  Montserrat SemiBold 48/52 là −4, nên ô Figma ở `1330` phải ghi `1326`. Ngày
  thì neo theo `baseline` nên không dính chuyện này.

### Layer B-roll và layer Chữ

Hai layer này là **một cơ chế duy nhất**: một tấm PNG có alpha, hiện trong một
khoảng thời gian, có hiệu ứng VÀO và RA. Khác nhau đúng một chỗ — lấy ảnh ở đâu:

| | ảnh lấy từ | cất ở |
|---|---|---|
| **B-roll** | file ảnh người dùng chọn | `<folder>/_broll/` |
| **Chữ** | `files/text_render.py` vẽ bằng Pillow | `<folder>/_text/` |

Cả hai thư mục đều bắt đầu bằng `_` nên `collect()` không quét tới — ảnh b-roll
không bị nhầm thành một cảnh của track Cảnh chính.

### Layer Remotion — composite trong suốt, engine nằm ở `remotion-v2/`

Track thứ tám, nằm giữa **Chữ** và **B-roll**. Nó không phải một lớp phủ như hai
layer kia mà là **cả một composition Remotion** (React) được render riêng thành
một WebM VP8 có alpha, rồi ghép vào đường ffmpeg cũ như một clip b-roll mang cờ
`alpha`.

| | |
|---|---|
| state | khoá `remotion` trong `_plan.json`; `normalize_remotion()` giữ **toàn bộ** thuộc tính của từng clip, không lọc khoá |
| engine | `remotion-v2/` — Remotion 4.0.516 + React 19, chạy bằng Node 22 |
| cầu nối | `files/remotion_bridge.py` → `remotion-v2/scripts/render-manifest.mjs` |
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
| `REMOTION_MOTIONS` trong `files/webui.py` | kiểm manifest gửi lên + đổ vào ô chọn (qua `/api/init`) |
| `remMotionAt()` trong `files/static/app.js` | vẽ **khung xem thử** |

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

### Tách nền b-roll — nút trong nhóm Cơ bản

Chọn một clip B-roll **là ảnh** → bảng Thuộc tính có nút **Tách nền**: giữ chủ
thể, bỏ hẳn phần nền phía sau. Bấm lần nữa (nút đã thành **Trả nền gốc**) là về
lại ảnh cũ. Chạy cho **cả vùng chọn** nhiều clip, đúng nếp của cắt / xoá / dán
thuộc tính (`selItems()`).

**Bộ tách nền là Vision của macOS**, gọi qua `files/cutout.swift` — đúng bộ mô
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

Bảng khai nằm ở **`files/text_render.py` (`FX`)** — cả phần vẽ (gradient, màu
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

### "Tính lại timing" chỉ đụng tới ĐỘ DÀI, không đụng tới danh sách cảnh

`retime()` chia đều lại độ dài cho **đúng những cảnh đang có trên timeline**.
Tổng đích là độ dài giọng đọc nếu có, không thì giữ nguyên tổng hiện tại. Cảnh
video không kéo quá `maxDur()` được, nên phần thừa của nó chia lại cho các cảnh
còn chỗ (vòng lặp tối đa 8 lượt).

Trước đây nút này gọi `loadPlan(true)` — tức dựng lại plan từ đầu bằng
`auto_plan()`. Mà `auto_plan()` gom **mọi** file ảnh/video trong folder: một cảnh
vừa xoá, một tấm chỉ để làm b-roll, một file vừa tải về để dành — tất cả đều bị
lôi ngược vào track Cảnh chính, và thứ tự cảnh người dùng đã sắp cũng mất. Một
nút chỉ nên đụng tới một con số thì không được đụng tới danh sách.

Đo được: folder 9 ảnh, timeline 8 cảnh, giọng 32.44s → sau khi bấm vẫn **8 cảnh**,
mỗi cảnh 4.06s, tổng 32.48s.

### Tiếng

- TTS bằng VieNeu v3 Turbo — chạy hẳn trên máy, không cần mạng
  → mục riêng bên dưới
- nhạc nền: chọn file có sẵn hoặc dán link YouTube/TikTok để tách MP3
  → mục riêng bên dưới
- chuẩn hoá độ to về `-16 LUFS`, nhạc tự hạ khi có giọng (ducking)
- volume riêng cho giọng và nhạc, nghe thử ngay trên trình duyệt

### Xem thử và xuất

- xem thử ngay trên trình duyệt, khớp đúng bản render: chuyển động, ảnh nền,
  căn khung, fade hook, cân bằng tiếng
- đặt tên file xuất; trùng tên thì tự thêm mốc giờ, không ghi đè

---

## VieNeu-TTS v3 Turbo — giọng đọc, chạy hẳn trên máy

Từ **2026-08-14** đây là engine giọng đọc **duy nhất**. Vbee (API trả tiền) và
OmniVoice (cục bộ, phụ thuộc `~/Tiktok-news/`) đã bị gỡ sạch khỏi code — xem
mục "Đã gỡ Vbee và OmniVoice" ở cuối chương này trước khi định dựng lại thứ gì
tương tự.

| | VieNeu v3 Turbo |
|---|---|
| chạy ở đâu | máy này, ONNX **int8 trên CPU** |
| phí | không |
| mạng | **không cần** |
| số giọng | 15, khai trong `voices_v3_turbo.json` |
| phụ thuộc ngoài dự án | **không có** |

Cài tách biệt ngay trong dự án tại `.vieneu-v3-turbo/`. Python chạy server
(3.14, chỉ stdlib) **không** import package này — mọi lần đọc đều gọi
`files/vieneu_tts.py` bằng interpreter của venv riêng qua `subprocess`, đúng
nếp cũ với OmniVoice.

Venv đó cũng là chỗ lấy **Pillow** (xem mục "Cần gì để chạy"), nên nó là móc
nối duy nhất còn lại giữa server và thế giới bên ngoài stdlib.

### Lệnh thật được chạy

```bash
.vieneu-v3-turbo/src/.venv/bin/python  files/vieneu_tts.py \
  --text   "<nội dung cần đọc>" \
  --voice  "<tên giọng>" \
  --output <tmp>/vieneu_raw.wav
```

Ba biến môi trường bắt buộc, `tts_vieneu()` tự đặt:

| biến | trị | vì sao |
|---|---|---|
| `HF_HOME` | `.vieneu-v3-turbo/huggingface` | model nằm trong dự án, không phải `~/.cache` |
| `HF_HUB_OFFLINE` | `1` | **không cho gọi ra mạng** — thiếu cờ này thì mất mạng là treo ở bước kiểm bản mới |
| `XDG_CACHE_HOME` | `.vieneu-v3-turbo/cache` | giữ mọi thứ trong dự án |

`speed` **không** truyền cho model: `tts_vieneu()` đọc xong mới chạy
`polish_wav()` (`atempo`). Giữ vậy để `_source.wav` luôn là bản tốc độ 1.0 —
xem "File sinh ra trong folder nguồn" bên dưới.

### Làm sáng giọng — chỉ giọng Ngạn

`polish_wav()` là bước hậu kỳ **duy nhất** sau khi VieNeu trả file, và nó gộp
cả hai việc vào **một** lượt ffmpeg: làm sáng rồi mới `atempo`. Gọi hai lượt
riêng là mã hoá WAV hai lần mà không được gì.

Ba khâu của `BRIGHT_AF`, bỏ khâu nào cũng hỏng một việc khác:

| khâu | việc |
|---|---|
| `highshelf=f=3500:g=3.5` | nâng đều từ 3,5 kHz lên — phần thân của độ sáng |
| `aexciter=amount=1.1:drive=5:freq=7500` | đẻ ra hài âm mới ở dải cao, thứ `highshelf` một mình không tạo được |
| `deesser=i=0.35` | siết lại đúng chỗ vừa boost, không thì `s` / `x` / `ch` gắt |

Đo trên **cùng một lần sinh** giọng Ngạn (raw so với bản đã xử lý): tâm phổ
`837 → 1073`, dải 4–10 kHz `−19,8 → −16,8 dB`, đỉnh `−4,16 → −3,93 dBFS` (còn
xa ngưỡng xén), độ dài **không đổi** (5,440s). Dải thấp gần như không bị đụng —
200–1000 Hz chỉ `+0,11 dB`, tức chất giọng giữ nguyên, chỉ mở phần trên ra.

**`BRIGHT_VOICES` chỉ có `"Ngạn"`, và đây không phải một bước hậu kỳ chung.**
Mỗi giọng một phổ khác nhau nên áp đều là hỏng: giọng nữ thánh thót có tâm phổ
`1830` (gấp đôi giọng nam) và cùng bộ filter đó đẩy **dải xì 5–9 kHz lên thêm
5,1 dB** ở giọng đó, so với 2,9 dB ở giọng nam — nghe gắt hẳn. Đã thử siết
`deesser` mạnh hơn để bù: **không được**, nó ăn luôn cả phần boost (dải 4–10 kHz
tụt về `−21,0 dB`, đúng bằng bản gốc, tức coi như không làm gì).

Hai chỗ phải để ý:

- **So phổ giữa HAI lần sinh khác nhau là vô nghĩa.** VieNeu v3 turbo là
  codec-LM tự hồi quy có lấy mẫu (`top_k`), nên cùng một câu cùng một giọng đọc
  hai lần cho ra hai phổ lệch nhau **nhiều hơn** cả hiệu ứng của bộ filter — đo
  được tâm phổ `1113` và `773` cho hai lần sinh cùng câu. Muốn đo bộ filter thì
  phải giữ lại `vieneu_raw.wav` của **chính lần sinh đó** rồi so với `voice.wav`
  bên cạnh nó; gọi thẳng `tts_vieneu()` trong một script là có cả hai file.
- **So tên giọng phải qua `unicodedata.normalize("NFC", ...)`.** `"Ngạn"` có
  dấu, mà chuỗi đi từ JSON / từ `content_data.txt` / từ URL không bảo đảm cùng
  một dạng chuẩn hoá — dạng NFD thì so bằng `==` trượt và giọng lặng lẽ không
  được làm sáng, không có lỗi nào để lần.

### Giọng

Đọc từ `.vieneu-v3-turbo/src/src/vieneu/assets/voices_v3_turbo.json`,
`vieneu_profiles()` gắn thêm `engine`, `region`, `custom`. Ô "Giọng mẫu" xếp
chúng vào bốn `<optgroup>`: Giọng clone · Miền Bắc · Miền Trung · Miền Nam.

**Id giọng luôn mang tiền tố `vieneu:`.** Không phải để phân biệt engine nữa —
chỉ còn một — mà để `content_data.txt` của bài cũ (ghi `VOICE_PROFILE=default`
hoặc `vbee:hn_female_...`) **không bao giờ** khớp nhầm một giọng đang có.
`resolve_profile()` thấy id lạ thì rơi về giọng dùng được đầu tiên kèm một
dòng log, chứ không báo "không có giọng nào" trong khi UI đang liệt kê 15
giọng.

### Một CPU, một bản đọc — `VIENEU_CPU`

Mỗi tiến trình nạp cả bộ model. Hai bản chạy cùng lúc thì tranh RAM/CPU và cả
hai cùng chậm. Hai lớp chặn, giữ nguyên từ thời OmniVoice vì bài học không đổi:

| lớp | việc |
|---|---|
| `VIENEU_CPU` (khoá) | bản thứ hai **xếp hàng** chờ |
| `/api/tts` | folder đó đã có job tts `queued`/`running` thì **trả lại đúng id đó** (`joined: true`) chứ không mở job mới |

Lớp thứ hai còn tránh chuyện tệ hơn: hai job cùng folder thì bản sau ghi đè
`voice.wav` của bản trước.

**Chờ khoá phải `acquire(timeout=0.5)` trong vòng lặp, không được `acquire()`
chay.** Lúc đang xếp hàng thì chưa có `proc` nào cho `/api/cancel` giết, không
hỏi `job["cancel"]` ở đó thì bấm Huỷ vô tác dụng.

### Thanh tiến độ mới chỉ có hai mốc — và đó là chỗ nên sửa tiếp

`tts_vieneu()` bám vào đúng hai dòng runner in ra: `Loading VieNeu` → 12%,
`Saved to` → 90%. Giữa hai mốc đó thanh đứng im.

Bộ luồng nhịp `gen_tick()` (đường cong tiệm cận `1 − e^(−1.6p)`) **đã bị xoá
cùng OmniVoice**. Đừng chép lại nó: VieNeu có đường ra tốt hơn hẳn, vì
`Vieneu.infer()` bên trong đã tự cắt bài thành chunk —

```python
chunks, gaps = normalize_to_chunks_v3_with_gaps(text, max_chars=256)
all_wavs     = self._infer_chunks(chunks, ...)   # MỘT waveform cho MỖI chunk
final_wav    = join_audio_chunks(all_wavs, 48000, silence_ps=gaps_to_silence(gaps))
```

Mở vòng lặp đó ra trong `files/vieneu_tts.py` thì được **mốc thật**
(`chunk 3/17`) thay cho ước lượng, và tiện thể lấy luôn **mốc thời gian từng
đoạn** cho phụ đề: độ dài đoạn `i` = `len(all_wavs[i]) / 48000`, khoảng lặng
giữa hai đoạn = `V3_GAP_SILENCE[gaps[i]]` (`para` 0.35s · `sentence` 0.18s ·
`minor` 0.04s). Chính xác tới từng mẫu, không cần ffprobe cũng không cần ML.

Bốn chỗ phải để ý nếu làm việc đó:

- **`chunks` là chữ ở dạng NÓI**, đã qua `normalizer.normalize_batch(...,
  punc_norm=True)` — `8/8` đã thành "ngày tám tháng tám". Rất hợp để gióng với
  audio, nhưng phụ đề hiện lên thì thường muốn dạng viết; giữ cả hai.
- **`polish_wav()` chạy SAU.** Mốc tính được là mốc *trước* `atempo`, phải chia
  cho `speed`. Quên là phụ đề trôi dần, mà đoạn đầu vẫn đúng nên rất khó lần.
- **Đừng hạ `max_chars` để lấy mốc mịn hơn.** Mỗi chunk được tổng hợp độc lập,
  cắt nhỏ ra là đổi ngữ điệu và thêm mối nối — tức đổi cả file audio giao đi,
  không phải chỉ đổi metadata.
- **Không có mốc từng CHỮ.** v3 turbo là codec-LM tự hồi quy (`decode_one_frame`,
  `max_new_frames`, `top_k`, `repetition_penalty`), không có duration predictor
  cũng không có ma trận alignment. Muốn mốc từng chữ thì phải forced-align
  riêng.

Popup Giọng vì vậy **không hiện ước lượng thời gian** nữa, chỉ hiện số ký tự:
chưa đo được hằng số của VieNeu trên máy này, mà đoán bừa một con số còn tệ hơn
không đoán — người dùng tin vào nó rồi tưởng máy treo khi thực tế lâu hơn.

### File sinh ra trong folder nguồn

```
voice.wav                     bản đang dùng
_voice_backup/_source.wav     bản gốc tốc độ 1.0
_voice_backup/_speed.json     {"speed": 1.2}
_voice_backup/voice_<mốc>.wav bản cũ mỗi lần tạo lại
```

**Đổi tốc độ luôn dẫn xuất từ `_source.wav`**, không phải từ `voice.wav` hiện
tại — nếu không, đổi 1.2 rồi đổi tiếp 1.2 nữa sẽ thành 1.44 và giọng méo dần.
`set_voice_speed()` chạy `atempo`, kẹp trong khoảng 0.5–2.0.

`install_voice()` là chỗ **duy nhất** ghi ba file trên. Thêm engine thứ hai sau
này thì gọi lại nó, đừng chép sang: engine nào quên ghi `_source.wav` thì đổi
tốc độ lần đầu là chồng lên bản đã đổi rồi.

### Vì sao có thể không chạy được

`vieneu_status()` trả lý do cụ thể, hiện thẳng lên UI:

| lý do | cách sửa |
|---|---|
| không thấy venv `.vieneu-v3-turbo/src/.venv/bin/python` | cài lại VieNeu vào đúng chỗ đó |
| không thấy `files/vieneu_tts.py` | file runner bị xoá |
| không thấy `voices_v3_turbo.json` | bộ giọng thiếu |
| chưa có model trong `.vieneu-v3-turbo/huggingface` | tải model về (một lần, cần mạng) |

### Đã gỡ Vbee và OmniVoice — 2026-08-14

Xoá hẳn khỏi `files/webui.py`, không phải ẩn đi:

| gỡ gì | mất theo |
|---|---|
| **Vbee** (365 dòng) | `tts_vbee` · `vbee_async` · `vbee_sync` · `vbee_split` · `vbee_voices` · `VBEE_FALLBACK` · route `/api/vbee-voices` · nút ↻ cạnh ô Giọng mẫu · bốn cờ `--vbee-*` · `~/.vbee_key` |
| **OmniVoice** (111 + ~100 dòng) | `tts_omni` · `gen_tick` · `omni_status` · `omni_profiles` · `find_studio` · `studio_path` · `load_studio_config` · `OMNI_GPU` · cờ `--studio` · hằng số `GEN_FIXED`/`GEN_PER_CHAR`/`ASR_SECS` · cờ JS `SHOW_OMNI_VOICES` |

Bốn thứ **cố ý giữ lại** dù chúng ra đời cùng hai engine đó:

- **`to_wav()`** — `place_file()` dùng khi người dùng tự tải lên một file tiếng
  không phải `.wav`. Nó nằm giữa khối Vbee nên rất dễ bị xoá theo; câu lỗi đã
  sửa cho khỏi nhắc Vbee.
- **`resolve_profile()`** — giờ mới là lúc nó cần nhất, vì mọi
  `content_data.txt` cũ đều đang ghi id giọng của engine đã gỡ.
- **`VIENEU_CPU`** và cách chờ khoá có `timeout` — bài học của `OMNI_GPU`, xem
  mục trên.
- **khoá `engine` trong mỗi profile** ở `/api/init`. Chỉ còn một engine nên nó
  thừa, nhưng bỏ đi là mọi chỗ đọc nó bên JS phải sửa theo — để lại thì thêm
  engine thứ hai sau này không phải đụng tới đâu cả.

Hai thứ **đã đổi tên** cho đúng việc chúng làm: `STUDIO_PY` → `PILLOW_PY`,
`find_studio_python()` → `find_pillow_python()`. Chúng chưa bao giờ là chuyện
của Studio — chỉ là "một python bất kỳ có Pillow".

Và `HOOKCFG` (khối `hook_image` trong `config.json` của Studio) đã bỏ: khoá duy
nhất từng đọc là `output_filename`, mà trị của nó đúng bằng giá trị dự phòng
`hook_5s.png` — bỏ đi không đổi hành vi một chút nào.

## Chọn vùng giọng đọc để tạo thẻ chữ — nút "Khớp giọng đọc" cũ

Bấm nút **Khớp giọng đọc** (icon sóng tiếng ở thanh Timeline) → hai **thanh chỉ
vàng** hiện ra, thanh trắng ẩn đi. Kéo hai thanh để quây một đoạn lời đọc; chỉ
đoạn đó phát được. Bấm **Submit** (nút vàng đè lên track Cảnh chính) thì đoạn
lời đọc giữa hai thanh thành **một thẻ chữ**.

Nút này trước đây "khớp giọng đọc" — nhân độ dài mọi cảnh cho `VTOTAL/planTotal`.
Việc đó đã có nút **Tính lại timing** làm tốt hơn (theo ranh giới câu, không đụng
danh sách cảnh), nên nút này để không. Nay tái dùng cho việc mới.

### Dùng lại `_voice_timeline.json`, không phân tích lại

`build_timeline()` là phần **dùng chung** tách ra từ `build_hints()`: nó dựng
mốc thời gian hai tầng (câu → mệnh đề) rồi trả về thêm `words` — mốc của
**từng chữ trong bản VIẾT** — và `marks`, mốc ranh giới mệnh đề. `/api/voice-timeline` ghi ra `_voice_timeline.json` (có van tay
`voice_sig`, khớp thì không tính lại).

Nhờ `words` mà **kéo thanh chỉ không gọi server lần nào** — web UI tự lọc chữ
nằm giữa hai mốc:

```js
words.filter(w => w.at >= a && w.at < b).map(w => w.w).join(' ')
```

Và vì `words` là bản **viết**, thẻ chữ ra `5.000 tỷ đồng`, `15%` — không phải
"năm nghìn tỷ đồng". Cùng lý do với bộ Gợi ý biên tập.

Đường này **không** đụng tới bộ bắt ứng viên (`raw_hints`): chọn vùng để tạo
chữ là việc riêng, không kéo theo phân tích số liệu.

### Bốn chỗ phải để ý

- **Thanh trắng ẩn khi đang chọn vùng** (`body.vsel-on .ph{display:none}`). Hai
  hệ quy chiếu cùng lúc thì không biết cái nào quyết định đoạn được phát. Thoát
  chế độ (Submit / Esc / bấm lại nút / đổi folder) thì thanh trắng hiện lại.

- **Phát chỉ trong vùng — kẹp `PVT`, không đụng `syncAudio`.** `tickPlayhead()`
  dừng ở `min(total, VSEL.b)` thay vì `total`; `pvPlay()` nhảy `PVT` về `VSEL.a`
  khi bấm Phát lúc thanh trắng đang ngoài vùng. Vì cả `syncAudio()` lẫn
  `paintStage()` đều bám theo `PVT`, kẹp một chỗ là đủ — không cần sửa gì trong
  đường phát tiếng.

- **Hai thanh vàng vẽ lại TRONG `syncPh()`.** Đó là cửa duy nhất mà zoom (đổi
  `PXS`), cuộn ngang (`scrollLeft`) và cuộn dọc (`scrollTop`) đều đi qua. Đặt
  `drawVsel()` ở đấy thì thanh vàng bám clip ở mọi thao tác, không phải nối dây
  vào từng sự kiện.

- **Nút Submit đọc `offsetTop` THẬT của track Cảnh chính**, không đặt toạ độ
  cứng: bảy track có thể đang thu gọn, đặt cứng là nút rơi ra ngoài track.

Kéo thanh chỉ **hút về ranh giới câu** trong phạm vi `VSEL_SNAP` = 0,28 s — đoạn
lời đọc gần như luôn muốn cắt trọn câu, mà gõ tay cho đúng từng phần trăm giây
thì không ai làm được. Ngoài phạm vi đó thì kéo tự do.

Vùng mặc định lúc mở = **câu đang nằm dưới thanh trắng**, để mở ra là đã có sẵn
một đoạn đủ nghĩa để nghe thử, không phải kéo từ số 0.

### Kiểm chứng

Đo đầu-cuối trên trình duyệt (3 câu, 13,42 s, giọng thật):

| kiểm | kết quả |
|---|---|
| bấm nút | hai thanh vàng, thanh trắng ẩn, vùng = câu 1 |
| `words` nạp | 45 chữ, một lần gọi `/api/voice-timeline` |
| chữ giữa hai thanh | "Sản lượng dự kiến đạt 1,2 triệu sản phẩm mỗi năm, tăng 15%…" — giữ chữ số |
| snap | `4.10 → 4.34` (hút), `6.00 → 6.00` (giữa câu, không hút) |
| kẹp phát | dừng đúng ở `VSEL.b` |
| Submit | thẻ chữ tại 4.34s dài 5.65s, thoát chế độ, thanh trắng hiện lại |

---

## Nhập bài xong là timeline đã có sẵn chữ — không hỏi lại

Bấm **Áp dụng** ở popup nhập bài, nếu bài có tạo voice thì timeline trả về đã
gồm luôn thẻ chữ, và track Cảnh chính đã được cắt lại theo chúng. Không còn
bước duyệt ghost ✓/✕ ở đường này — người dùng tự xoá thẻ nào không cần, nhanh
hơn bấm ✓ cho từng cái.

Ba việc chạy liền nhau trong `finishDeck()`, sau khi voice đã vào track:

| bước | hàm | việc |
|---|---|---|
| 1 | `retime()` | chia lại độ dài cảnh theo độ dài giọng — chỉ độ dài, không đụng danh sách |
| 2 | `autoTextFromMarks()` | gọi `/api/hints` (force) rồi đổ **mọi** đoạn AI đánh dấu thành thẻ chữ thật, đánh dấu `done` xuống `_hints.json` |
| 3 | `/api/article-layout` | cắt lại track Cảnh chính **theo ranh giới câu của lời đọc** rồi gán source — xem `voice_scene_cuts()` |
| 4 | `drawAll()` + toast | báo số thẻ đã đặt, số cảnh, số ô còn thiếu source |

**Bước 3 gộp cả cắt cảnh lẫn gán source vào một chỗ ở server**, vì chỉ server
mới có `_voice_timeline.json` — tức mới biết mỗi câu bắt đầu ở giây nào. Trước
đây đây là hai bước ở hai bên và cả hai đều mù về lời đọc; xem mục
"Cắt cảnh bám theo LỜI ĐỌC".

Bước 3 hỏng (không có timeline — giọng tự tải lên, hoặc phân tích lỗi) thì rơi
về `cutScenesToText()`, và nó **chỉ chạy khi bước 2 thật sự tạo được thẻ**
(`if (nTx)`). Bỏ điều kiện này là bài **không** có đoạn đánh dấu nào bị cắt còn
**đúng một cảnh** — mốc cắt chỉ còn `[0, total]` — tức một cú nhập bài xoá sạch
cách chia theo số ảnh của `auto_plan()`. `cutScenesToText()` tự kiểm `TX.length`
lần nữa.

### Bấm Áp dụng là VÀO BÀN DỰNG ngay, giọng đọc chạy tiếp ở đó

Job Nhập bài có hai chặng dài rất khác nhau: **tải media** (vài giây) rồi **đọc
giọng** (vài chục giây tới hơn một phút). Trước đây popup ngồi khoá suốt cả hai,
mà chặng sau thì trong popup không còn gì để xem — chỉ một thanh tiến độ.

Giờ server cắm một mốc **bàn giao** ngay sau khi `article_import()` xong:

| khoá của job | nghĩa |
|---|---|
| `media_done` | ảnh/video đã tải xong, `content_data.txt` đã ghi — client vào bàn dựng được rồi |
| `kept` | **cấm `don_job()` đụng vào folder nữa** |

`/api/job` và `/api/jobs` đều trả `media_done`. Client thấy nó thì đóng popup, mở
folder ra thành bàn dựng (`enterDeck()`), rồi để giọng đọc chạy tiếp với **đúng
clip chờ của track Giọng** — cùng `.voicegen` mà nút "Tạo lại voice" vẫn dùng.

**Bấm Áp dụng trong lúc AI còn đang viết thì ĐỢI nó xong đã.** `AIRUN` giữ lượt
viết lại đang chạy; đọc hai ô chữ trước khi nó xong là bài đi vào TTS ở bản
**chưa** viết lại, mà vài giây sau AI trả về cũng không còn chỗ nào nhận nữa.

Sáu chỗ phải để ý:

- **`kept` không phải chi tiết phụ.** `don_job()` vốn `rmtree` cả folder khi job
  tự tạo nó — đúng khi người dùng còn đang ngồi trong popup, nhưng **sai hẳn**
  khi họ đã nhìn thấy folder đó thành bàn dựng. Bấm Dừng lúc đang đọc giọng giờ
  chỉ có nghĩa "thôi không đọc nữa". Đo được: huỷ giữa chừng → ảnh,
  `content_data.txt`, `hook_5s.png`, `nguon.png` còn nguyên, không có `voice.wav`,
  timeline vẫn mở, toast nói rõ *"Đã dừng đọc giọng — ảnh và bài đã nhập vẫn còn."*

- **Phải gán `jobId` CHUNG trước khi đổi folder** (`adoptArticleJob()`).
  `select()` gọi `reattachJob()`, mà hàm đó thấy folder này còn job đang chạy thì
  **cướp lấy chính nó**: đặt `JOB_KIND` về `'article'` (dock đổi thành "đang tạo
  clip", clip chờ đứng im ở % cũ) và mở thêm **một vòng `poll()` thứ hai** trên
  cùng một id. Đã sụp đúng như vậy ở bản đầu. `reattachJob()` thoát ngay ở dòng
  đầu khi `jobId` đã có.

  Cùng lý do phải có một hàm ở tầng ngoài chứ không viết thẳng trong
  `openArticle()`: trong đó có một biến `jobId` **cùng tên** che mất biến chung,
  gán ở đó thì nút Dừng trên dock không có id nào để gọi `/api/cancel`.

- **`'article-voice'` là nhãn của TRANG WEB**, không phải `kind` của server (job
  Nhập bài ở server luôn là `'article'`). `jobKind()` đổi `article` + `media_done`
  thành nhãn đó, nên `isTtsJob()` nhận ra và mọi thứ của một lần tạo voice bình
  thường tự chạy: clip chờ, dòng "đang tạo voice", nút Dừng. Nhờ `jobKind()` nằm
  trong cả `poll()` lẫn `reattachJob()` mà F5 giữa chừng vẫn nối lại đúng.

- **`poll()` phải lấy output theo `kind`, không lấy phần tử đầu.** Job Nhập bài
  xếp voice **cuối** danh sách, sau ảnh và video; `outputs[0]` là một tấm ảnh.

- **Vòng hỏi tiến độ có cờ `busy`.** `enterDeck()` mất cả giây (đổi folder, nạp
  plan, vẽ hook/nguồn); không chặn thì nhịp 700 ms kế tiếp chạy chồng lên và có
  thể xử lý `status: done` trong lúc bàn dựng còn đang dựng dở. Kèm `miss`: một
  nhịp hỏi hỏng vì mạng chớp không đáng dừng cả vòng, sáu nhịp liền mới bỏ.

- **Vào bàn dựng sớm thì chưa biết giọng dài bao nhiêu**, nên độ dài cảnh lúc đó
  chỉ là cách chia mặc định của `auto_plan()`. Giọng xong thì `finishDeck()` chia
  lại bằng **`retime()`** — nó chỉ đụng tới độ dài, không đụng danh sách cảnh lẫn
  chuyển động `artMotions()` vừa đặt (`loadPlan(true)` lần hai sẽ xoá cả hai).
  Chỉ chạy khi bàn dựng còn trắng (`fresh`) và đã có cảnh.

Đo đầu-cuối trên một bài VnExpress thật (4 ảnh, giọng 88,75s):

| mốc | trạng thái |
|---|---|
| bấm Áp dụng lúc AI còn chạy | dòng trạng thái "đang chờ AI viết lại xong…" |
| ~17s | popup đóng, folder mở thành bàn dựng, **4 cảnh × 4s**, dock "đang tạo voice", clip chờ ở **38%**, `timer` vẫn `false` (không có vòng poll thứ hai) |
| ~47s | dock "đã tạo voice", clip chờ biến mất, VO 1 clip, `VTOTAL = 88,75` |
| plan cuối | 15 cảnh tổng **88,76s** (4 có ảnh · 11 ô đỏ), **7 thẻ chữ** |

### Cắt cảnh bám theo LỜI ĐỌC — `voice_scene_cuts()`

Đường nhập bài cắt track Cảnh chính bằng ranh giới **câu** của chính giọng đọc,
đọc từ `_voice_timeline.json`. Một cảnh = một ý trọn vẹn.

Trước đó nó đi qua hai luật, và **không luật nào biết người đọc đang nói tới
đâu**: `cutScenesToText()` cắt tại mọi mép thẻ chữ (cả mép mở lẫn mép đóng, sàn
chỉ `MIN_SEG` = 0,6s), rồi `article_scene_parts()` băm tiếp mọi cảnh > 6s thành
đoạn 3–5s đều tăm tắp. Đo lại trên một project thật của người dùng (83,37s, 16
câu, 6 thẻ chữ):

| | cách cũ | `voice_scene_cuts()` |
|---|---|---|
| số cảnh | 23 | **16** |
| dài trung bình | 3,62s | **5,21s** |
| vạch rơi vào một chỗ nghỉ thật | **3/22** | **14/15** |

Bảng mốc ứng viên mang độ ưu tiên, `SCENE_PEN` phạt theo loại:

| ưu tiên | là gì | phạt |
|---|---|---|
| 3 | ranh giới **câu** (`segments[].at` và `.at+.dur`) | 0 |
| 2 | mép **bắt đầu** của thẻ chữ, đã hút vào ranh giới thật gần nhất trong `SCENE_SNAP` = 0,75s | 0,06 |
| 1 | ranh giới **mệnh đề** (`marks`) | 0,30 |
| 0 | mốc "chạy" rải đều 0,5s | 1,10 |

Chọn cả dãy mốc **một lượt bằng quy hoạch động**, không tham lam từng mốc: một
mốc đẹp ở đầu dãy đẩy mấy mốc sau vào chỗ xấu. Chi phí một cảnh là
`SCENE_W · log(L/SCENE_TARGET)² + phạt`. Dùng `log` vì độ dài là một **tỉ số** —
dài gấp đôi và ngắn một nửa phải bị phạt bằng nhau; cùng hàm phạt với
`align_units()`.

Bốn chỗ phải để ý:

- **`SCENE_W` KHÔNG được để thấp.** Phạt theo loại mốc là một hằng số cho *mỗi*
  cảnh, nên nếu phần độ dài quá nhẹ thì cách rẻ nhất luôn là cắt **ít** cảnh
  nhất có thể — đo được, một bài 40s không có timeline ra 5 cảnh **8,0s** (đụng
  trần `SCENE_MAX`) thay vì 8 cảnh 5,0s. Ngưỡng để hai cảnh 4s thắng một cảnh 8s
  là `SCENE_PEN[0] / 0,2666` = 4,13. Lấy **4,5** vì nó nằm giữa một **vùng
  phẳng**: quét W từ 3,5 đến 5,0 trên bài thật đều ra đúng một kết quả. Hằng số
  nằm giữa vùng phẳng thì nó không phải là số đo khít đúng một bài.

- **Mốc "chạy" là bắt buộc.** Một đoạn lời đọc 20 giây không có dấu phẩy nào thì
  không có mốc thật nào để cắt, và không có nhánh này thì QHD không tìm ra đường
  đi — cả hàm rơi về một cảnh duy nhất.

- **`_voice_timeline.json` do người khác ghi, phải chịu được rác.** `scene_cands()`
  lọc qua `num()` cho mọi trường; một `at: "x"` hay `marks: [true]` từng ném
  `ValueError` ra giữa endpoint.

- **`textCuts()` / `cutScenesToText()` vẫn còn và vẫn là đường lui** — dùng khi
  không có timeline (giọng tự tải lên, hoặc phân tích hỏng). Nó vẫn cắt theo mép
  thẻ chữ, và mọi thứ ghi ở mục dưới vẫn đúng cho nó.

`article_scene_layout()` giờ **dựng lại cả dãy cảnh** từ mốc cắt chứ không băm
từng cảnh của plan cũ. Khoá `tr` (chuyển cảnh) chỉ được mang sang khi mốc mới
rơi đúng vào một biên cũ trong `SCENE_SAME` — một chuyển cảnh ở ranh giới hoàn
toàn khác là thứ không ai đặt. Ô nào không file nào vừa (chỉ còn video ngắn hơn
cảnh) thì thành **ô đỏ** chứ không nhét bừa: `dur` vượt độ dài file làm engine
`-stream_loop`.

#### Ảnh vừa dùng bị LOẠI HẲN chừng nào còn lựa chọn khác

Cùng hàm đó, chỗ gán media. Bản cũ chỉ trừ **0,7 điểm** cho tấm vừa dùng ở cảnh
trước và **0,08 mỗi lần đã dùng** — mà điểm khớp alt chạy từ 0 tới hơn 15, nên
một tấm "khớp nhất" giữ được chỗ của nó mãi. Đo được trên bài 83s: **13/16 cảnh
cùng một tấm, 10 lần lặp LIÊN TIẾP**. Một phóng sự ảnh không bao giờ để hai cảnh
liền nhau cùng một hình.

Hai chỗ sửa: tấm ở cảnh trước bị loại khỏi danh sách chừng nào còn lựa chọn
khác, và phạt theo số lần đã dùng (`USE_PEN` = 0,32) tính trên điểm **đã chuẩn
hoá** — điểm thô của mỗi cảnh một thang (tuỳ cảnh đó nói bao nhiêu từ khớp), nên
một hằng số trừ thẳng vào nó lúc thì quá nặng lúc thì vô nghĩa. Đo lại: **0 lần
lặp liên tiếp, dùng đủ 7/7 ảnh**, nhiều nhất 5 lần thay vì 13 — và alt vẫn ăn
đúng chỗ (một tấm gắn alt "Mitsubishi Triton" rơi đúng câu nói về Triton ở
42,89s).

**Ảnh bài báo gần như luôn KHÔNG có `alt`** — đo trên ba bài của VnExpress và
VietNamNet: 0/4 tấm có alt. Nên đường thật sự hay chạy là nhánh quay vòng theo
`use`/`order`, không phải nhánh khớp alt. Đừng chỉnh bộ khớp alt bằng dữ liệu
tự bịa: alt bịa ra thì tấm nào cũng khớp và mọi phép đo đều sai hướng.

### Cắt cảnh theo mép thẻ chữ — `textCuts()` *(đường lui)*

Mốc cắt mang **độ ưu tiên**, không phải chỉ một con số:

| ưu tiên | là gì |
|---|---|
| 2 | mép **bắt đầu** của một thẻ chữ — cảnh phải đổi đúng lúc thẻ hiện ra |
| 1 | mép kết thúc của thẻ |
| 0 | đầu / cuối timeline |

Hai mốc gần nhau hơn `MIN_SEG` (0,6s) thì không giữ được cả hai — một cảnh 0,2s
không ai nhìn thấy. **Bỏ cái ưu tiên thấp hơn, không bỏ cái đến sau.** Đây là chỗ
đã sai lần đầu: vứt theo thứ tự thời gian làm **4/7 thẻ mất mốc**, vì mép kết
thúc của thẻ trước hay rơi ngay cạnh mép bắt đầu của thẻ sau (hai thẻ ở hai lằn
còn chồng nhau vài phần trăm giây — đo được `9,90` và `9,85`).

Lỗi thứ hai cùng chỗ: dòng gộp đoạn cuối `if (total - cuts[last] < MIN_SEG)
cuts.pop()` **bắn cả khi mốc cuối đã bằng `total`** (hiệu bằng 0), nên nó ăn mất
một mốc thật. Phải kiểm `> 0.001` trước.

Đo lại sau khi sửa, trên bài 19,4s có 7 đoạn đánh dấu:

| | trước | sau |
|---|---|---|
| thẻ có cảnh bắt đầu đúng giây của nó | 3/7 | **7/7** |
| thẻ trùng cả độ dài | 3/7 | **4/7** |

**3/7 lệch độ dài là giới hạn thật, không phải lỗi còn sót.** Track Cảnh chính là
một dãy liên tục, còn thẻ chữ thì nằm trên nhiều lằn và **chồng nhau được**. Hai
thẻ chồng nhau thì không có cách nào cho cả hai cùng có một cảnh dài đúng bằng
mình. Ưu tiên giữ **mốc bắt đầu** vì đó là thứ nhìn ra được — cảnh đổi đúng lúc
chữ hiện lên; lệch 0,05–0,25s ở đuôi thì không.

### Ô "cần thêm source" — cảnh đỏ kẻ sọc

`auto_plan()` cũ chia độ dài giọng cho số ảnh đang có và **lặp lại ảnh** khi
thiếu; nhìn timeline không ra được là đang thiếu bao nhiêu tấm. Giờ mỗi file
dùng đúng một cảnh, thiếu bao nhiêu thì bấy nhiêu ô `{src: "", need: true}`.

| chỗ | phải chịu được `need` |
|---|---|
| `load_plan()` (server) | `x.get("need") or x.get("src") in names` — **thiếu dòng này thì mở lại folder là cả timeline bị vứt về `auto_plan()`**, mất sạch chỗ cắt theo thẻ chữ |
| `paintDeck()` | `deckBlank(D)` rồi `return` ngay. Đi tiếp là `srcURL('')` sinh một request ảnh hỏng **mỗi frame** |
| `fixMotions()` / `artMotions()` | bỏ qua, không gán chuyển động cho một cảnh chưa có ảnh |
| `/api/render` + `render()` bên JS | **chặn cả hai đầu**. Engine mở file theo `src`; để nó chết giữa chừng thì người dùng chỉ thấy một câu lỗi ffmpeg |

Ô vẽ bằng **kẻ sọc** chứ không tô đỏ đặc: một mảng đỏ đặc dài vài giây đọc ra
thành "lỗi", còn kẻ sọc đọc ra thành "chỗ này còn trống". Bấm vào ô là mở popup
đi tìm — đo lại quãng đường chuột trước (>4px thì đó là một cú kéo đổi chỗ, không
phải cú bấm).

**Video ngắn hơn ô thì bỏ qua, không nhét vào.** `dur` vượt độ dài file làm
`seek_in()` rơi về `-stream_loop -1`, tức cảnh tự phát lại từ đầu giữa chừng —
để ô trống còn hơn, vì ô trống nói rõ là còn thiếu.

### Nút Dàn trang tự động: rải đều mọi source ra cả timeline

Nút `#tlreset` (icon `retime`, đầu thanh Timeline) vẫn làm **hai việc**, nhưng
việc thứ nhất đã đổi hẳn:

| tình trạng | việc |
|---|---|
| **dàn lại còn đổi được cảnh nào** | `planSpread()` + `spreadSources()` — rải đều mọi ảnh/video của project ra cả timeline, **giữ nguyên chỗ cắt** |
| **đã đều rồi** | `retime()` — chia lại độ dài theo giọng đọc, đúng nếp cũ |

Bản cũ (`fillNeedFromPool()`) chỉ đụng vào **ô đỏ**, và với mỗi ô thì chọn
riêng lẻ "file ít dùng nhất". Nên một timeline 40 cảnh đang dùng **một tấm ảnh
duy nhất** thì bấm nút không đổi được gì: không ô nào là ô đỏ cả, mà nó cũng
không bao giờ động tới một cảnh đã có ảnh. Đó đúng là thứ người dùng chỉ ra.

Giờ nó xếp vòng: cảnh 1 lấy file 1, cảnh 2 lấy file 2… hết pool thì **quay lại
từ đầu**. Đo trên 12 cảnh cùng một ảnh, pool 5 ảnh + 1 video 5s: ra
`a0 a1 a2 a3 a4 clip a0 a1 a2 a3 a4 clip`, mỗi file đúng 2 lần, không hai cảnh
liền nhau nào trùng.

Bốn chỗ phải để ý:

- **GIỮ NGUYÊN file đang có khi nó vẫn đang ở mức dùng ít nhất.** Không có luật
  này thì một timeline người dùng tự xếp — mỗi cảnh một ảnh khác nhau, chỉ khác
  thứ tự vòng quay — sẽ bị xáo lại hết chỉ để ra một kết quả "đều" khác. Đo
  được: `a2 a4 a0 a1 a3` → `changed = 0`, tức bấm nút không đụng gì và rơi
  thẳng sang `retime()`.

- **Hai cảnh liền nhau không được cùng một file** — đó là chính cái người dùng
  nhìn thấy và gọi tên. Chỉ buông luật này khi không còn lựa chọn nào (pool một
  file).

- **`planSpread()` chỉ TÍNH, `spreadSources()` mới sửa.** Nút phải biết trước
  "có đổi được gì không" để chọn giữa hai việc; hỏi chính phép tính chứ đừng
  viết một điều kiện riêng ("có ô đỏ không", "có lặp không") — hai cái đó sẽ
  trôi khỏi nhau ngay lần sửa đầu tiên.

- **`artMotions(0, only)` chỉ đặt lại chuyển động cho cảnh VỪA ĐỔI file.** Hàm
  đó chọn **ngẫu nhiên**, nên gọi cho cả timeline là mỗi lần bấm nút chuyển động
  của mọi cảnh nhảy lung tung, kể cả cảnh người dùng vừa tự chọn kiểu. Cảnh đổi
  từ ảnh sang video thì về `still` như `swapScene()`.

Và **không dàn đều lại độ dài**. Chỗ cắt đã chia theo lời đọc rồi; dàn đều là
phá đúng cái vừa dựng xong. Đo được: cảnh 8s giữa 11 cảnh 4s vẫn đúng 8s sau
khi bấm.

Hai luật cũ giữ nguyên:

- **Video ngắn hơn cảnh thì bỏ qua cảnh đó** — `dur` vượt độ dài file làm engine
  `-stream_loop`. Đo được: clip 5,0s tự né cảnh 8,0s. Ô nào không file nào vừa
  thì **vẫn đỏ**, và toast nói rõ còn bao nhiêu ô cùng lý do.
- **Cố ý chấp nhận lặp ảnh**, thứ mà `voice_scene_cuts()` không bao giờ tự làm.
  Khác nhau ở chỗ ai quyết định: lúc nhập bài thì lặp ảnh là giấu đi việc đang
  thiếu source, còn đến lúc bấm nút này thì người dùng đã tìm không ra thêm — mà
  một ô đỏ thì **không render được**.

Nút này **không** dùng tới `alt`: ghép ảnh theo lời đọc là việc của đường tải
file về (xem "Ảnh mới tải về đi vào cảnh ĐANG LẶP"), còn đây là một cú rải đều
thuần tuý, bấm là đoán được ra kết quả gì.

`spreadVideoIn()` cho mỗi cảnh dùng lại một video lấy một đoạn khác nhau —
cùng việc với `spread_cuts()` bên engine, phải viết lại vì timeline này do UI
dựng chứ không qua `auto_plan()`. Hết clip thì quay lại đầu, y như engine.

### Popup tìm thêm source — `findSource(i, back)`

**Hai đường vào, và chúng muốn hai việc khác nhau:**

| vào từ | `i` | việc sau khi tải |
|---|---|---|
| bấm một **ô đỏ** trên track Cảnh chính | chỉ số ô đó | `fillNeed()` — ô đó là thứ duy nhất cần lấp |
| nút **Tìm source theo chủ đề bài** trong popup `pickSrc()` | `-1`, `back = true` | lấp hết ô đỏ, file nào còn dư thì **`appendSrc()` nối thành cảnh mới** |

Thiếu nhánh thứ hai thì bấm một ô trong lưới chỉ tải file về folder rồi thôi —
trên timeline không có gì đổi, vì phần lớn project **không có ô đỏ nào**. Còn
lấy nó làm luật chung thì bấm vào một ô đỏ rồi tải 5 tấm sẽ đẻ ra 4 cảnh không
ai xin.

`back = true` còn thêm nút **‹ Quay lại** ở góc trái footer, gọi thẳng
`pickSrc()`. Không `closeModal()` trước — `openModal()` vốn ghi đè ruột
`#modalroot` nên gọi thẳng thì không chớp một nhịp màn hình trống.

Popup **không tự đóng** ở đường thứ hai (chỉ đóng khi vừa lấp xong ô đỏ cuối
cùng): lưới là chỗ để chọn **nhiều** tấm, đóng sau mỗi lần bấm là phải mở lại
và tìm lại từ đầu.

Một chỗ nữa cùng đường này: **`pickSrc()` phải gọi `srcRestore()` ngay dòng
đầu.** Nút 🔗 gọi nó nằm **trong** `#sourcecol`, mà ở điện thoại cả cột đó đã bị
`openSourceBox()` *mượn* vào `#modalroot`; `openModal()` ghi đè chỗ đó, tức bấm
🔗 là **xoá hẳn bảng Source** cho tới lần tải lại trang. Đo được sau khi vá:
mở kho Source trên màn 375px → bấm 🔗 → `#sourcecol` vẫn sống và đã về lại
`.editor-top`.

Mở ra là **tìm luôn**, câu tìm mặc định do `search_query()` dựng từ tiêu đề bài
+ hai đoạn đã đánh dấu đầu tiên. Tiêu đề một mình hay ra trang chủ của chính tờ
báo đó; thêm hai cụm đã đánh dấu vào thì kết quả bám sát **sự kiện**.

Kết quả là một **lưới thumbnail ảnh + video**, không phải danh sách link — thứ
người dùng nhìn để chọn là tấm hình, không phải cái tên miền.

| bấm gì | việc |
|---|---|
| một ô **ảnh** | `/api/paste-url` đi hết **bậc thang ứng viên** (xem mục dưới) → `fillNeed()` lấp ô (+ nối cảnh mới nếu vào từ `pickSrc()`) |
| một ô **video** (có huy hiệu ▶ + độ dài) | `/api/src-url` → yt-dlp, hỏng thì bóc link mp4/m3u8 trong trang |
| một bài ở cuối popup | `/api/article-fetch` rồi hiện lưới ảnh **của bài đó**, tích sẵn |
| ô "dán thẳng link" | link ảnh hoặc link bài đều được |

Danh sách bài **tụt xuống cuối và chỉ hiện khi cả hai nhánh media đều rỗng** —
nó là đường lui, không phải kết quả chính.

#### Bấm một ô "lúc được lúc không" — ba gốc, đã vá cả ba

Đây là lỗi người dùng gọi tên. Nó không phải một lỗi mà là ba, và cả ba đều ẩn
sau đúng một dòng trạng thái chung *"không tải được ảnh nào"*.

- **Một tấm ảnh có NHIỀU địa chỉ, mà trước đây chỉ thử đúng một.** Link gốc
  trên CDN của báo là bản to nhất nên phải thử trước, nhưng cũng là bản dễ hỏng
  nhất: báo chặn hotlink (403), chỉ mục cũ trỏ tới file đã xoá (404), CDN trả
  về một trang HTML, hoặc timeout. `media_cands()` dựng một **bậc thang**: link
  gốc với ba kiểu referer (trang chứa ảnh · chính tên miền CDN · không referer)
  → proxy `external-content.duckduckgo.com` → **thumbnail đang hiện trong ô**.

  Đo trên 24 kết quả thật của một câu tìm: **19/24 → 24/24 tải được**, 5 tấm
  phải lui xuống thumbnail. Đúng 5 tấm đó là cái "lúc không".

  Ba chốt chặn để bậc thang không thành một cú treo máy: `MEDIA_BUDGET` = 40s
  cho cả bậc thang (TIMEOUT của `article.py` là 25s × 6 nấc = hơn hai phút);
  link trả **404/410 hay timeout thì bị đánh dấu chết**, không thử lại với
  referer khác (chỉ 401/403/429 mới là dấu hiệu chặn hotlink); và lỗi báo ra là
  lỗi của ứng viên **đầu tiên** — lỗi của bản dự phòng không giúp đoán nguyên
  nhân.

- **`/api/article-img` phải dùng CHUNG bậc thang đó.** Trước đây lưới thumbnail
  đi một đường (`fetch_bytes`) còn lúc bấm đi một đường khác — nên lưới bày ra
  cả những ô mà bấm vào thì hỏng. Chỉ khác một chỗ: đường xem trước gọi với
  `convert=False`, vì đổi AVIF→JPEG và GIF động→mp4 là việc của lúc **tải về**
  (engine không đọc được hai định dạng đó); làm ở đường xem trước thì một
  thumbnail GIF động trả về file mp4 và thẻ `<img>` không hiện được gì.

- **Bấm hai ô gần nhau thì cú sau tính trên PLAN cũ.** `afterAdd()` nạp lại
  `curInfo`/`PLAN` rồi gọi `fillNeed()`; mỗi cú bấm mở một chuỗi `await` riêng
  nên hai cú chồng nhau là lấp nhầm ô hoặc ghi đè mất kết quả cú trước. Giờ có
  `CHAIN`/`queue()` — một cú bấm chạy trọn vẹn rồi mới tới cú sau.

**Đừng "nâng cấp" thumbnail của Bing bằng `&w=1600&rs=1`.** Nó trả về đúng
1600×911 giữ nguyên tỷ lệ nên rất dễ tưởng là bản gốc — nhưng đo phương sai chi
tiết ở cùng bề ngang 900px: ảnh gốc **417,5**, thumbnail 474px **227,4**, bản
"1600" **239,2**. Tức nó chỉ là chính thumbnail được phóng to, không thêm một
chi tiết nào. Tệ hơn: `w = 1600` sẽ vượt ngưỡng 640 và **tắt mất** dòng cảnh
báo "chỉ lấy được bản thu nhỏ — có thể vỡ nét", đúng lúc cảnh báo đó cần nhất.

Mỗi ô mang trạng thái riêng (`.busy` · `.got` · `.bad` + một nhãn giữa ô). Một
dòng trạng thái chung ở trên không nói được ô **nào** — bấm bốn ô rồi thì không
biết cái nào vào được.

#### Video: yt-dlp không phải đường duy nhất nữa

`video_from_url()` hỏng ở yt-dlp thì lui về `ART.resolve_video()` +
`ART.grab_video()` — đúng đường `article.py` vẫn dùng cho video trong bài. Bao
Việt nhúng player qua iframe (`embed.vietnamnet.vn/v/<id>.html`) mà yt-dlp báo
`Unsupported URL`, trong khi HTML của chính trang embed đó có sẵn link mp4. Đo
được trên một link như vậy: yt-dlp `Unsupported URL` → bóc ra
`static-video.vnncdn.net/.../mvi-6667-2390.mp4` và tải được.

Vì vậy `/api/src-url` **không còn chặn khi máy thiếu yt-dlp** — chặn ở đó là
chặn cả những trang mà đường lui xử lý được.

Kèm theo, `grab_video()` nhánh mp4 thường đã đổi sang **tải theo dòng ra đĩa**
(`stream_to()`). Bản cũ `_open()` cả file vào RAM với trần `VID_MAX` = 300 MB:
gặp một clip VietNamNet **288 MB** thì server phình đúng bấy nhiêu, thanh tiến
độ đứng im ở 20% vài phút, và bấm Huỷ không ăn. Giờ có `on_prog` (đẩy vào
`job["progress"]`, dải 20→90) và `stop` (đọc `job["cancel"]`) — đo được: huỷ
giữa chừng dừng trong một nhịp và không để lại file dở nào.

Ba chỗ phải để ý:

- **Thumbnail PHẢI đi vòng qua `/api/article-img`.** Trỏ thẳng `<img src>` ra
  CDN thì trình duyệt không tải được **một tấm nào** (đo được 60/60 ô kẹt ở
  `complete: false`) — ảnh của Bing và CDN báo đòi `Referer`, mà trang này là
  `127.0.0.1`. Cùng bài học với lưới ảnh của popup nhập bài.

- **KHÔNG được đặt `loading="lazy"`.** Lưới nằm trong một khung cuộn riêng bên
  trong popup, ở đó bộ lazy của trình duyệt không bao giờ bật: đo được 60/60 ảnh
  kẹt `complete:false` trong khi cùng URL đó nạp bằng `new Image()` thì ra ngay
  (`nw = 474`). Đổi lại phải giới hạn **24 ảnh + 12 video** cho lưới nhẹ.

- **Popup phải `.modal.wide`** (980px). Khuôn 620px mặc định chỉ cho 3 cột, cuộn
  mãi mới hết 36 ô.

`fillNeed(names, from)` ưu tiên ô **vừa bấm** rồi mới đến các ô còn lại theo thứ
tự timeline. Phải nạp lại `MENUS`/`VIDS` **trước** khi lấp — nó hỏi `VIDS` để
biết một video có đủ dài cho ô đó không.

#### Ảnh mới tải về đi vào cảnh ĐANG LẶP, không nối vào cuối

Một bài báo chỉ cho 4–7 tấm ảnh mà timeline thì 30–40 cảnh, nên lấp hết ô đỏ
xong là cùng một tấm nằm ở hàng chục cảnh liền nhau. Trước đây tải thêm ảnh về
(từ popup tìm theo chủ đề, hay từ một link báo khác) chỉ **nối thành cảnh mới ở
cuối**: video dài thêm ra trong khi phần giữa vẫn lặp y nguyên.

`absorbSources(names, slot, append)` là đường chung của mọi lần thêm file, ba
bước theo đúng thứ tự:

| bước | hàm | việc |
|---|---|---|
| 1 | `fillNeed()` | lấp ô đỏ — ô "cần thêm source" không render được, phải xong trước |
| 2 | `fillDupScenes()` → `POST /api/fill-dup` | thay cảnh **đang lặp** |
| 3 | `appendSrc()` | còn thừa mới nối thành cảnh mới (chỉ khi `append`) |

Quyết định của bước 2 nằm ở **server** (`dup_fill()`), vì chỉ ở đó mới có hai
thứ cần: chú thích (`alt`) của tấm ảnh và mốc từng chữ của lời đọc. Nó **không
đụng gì tới đĩa và không ghi `_plan.json`** — chỉ trả về `[{i, src, why,
score}]`, trang web tự áp vào `PLAN` bằng đúng đường mà `swapScene()` đi (giữ
`dur`, đặt lại `motion` theo loại file, rồi `spreadVideoIn()`).

Hai đường chọn cảnh, theo đúng thứ tự:

- **`alt` khớp lời đọc của chính cảnh đó.** Ảnh chú thích "Huấn luyện viên Kim
  Sang-sik" rơi đúng vào cảnh đang đọc tên ông. Duyệt theo điểm giảm dần trên
  **cả bảng** (mọi cặp ảnh × cảnh) chứ không theo từng cảnh: một cảnh đứng
  trước không được quyền bắt lấy tấm ảnh mà cảnh khác khớp chặt hơn.
- **Không khớp chữ nào thì cắt vào chỗ lặp dày nhất** — file đang dùng nhiều
  lần nhất trước, rồi cắt vào **giữa** dãy dài nhất các cảnh liền nhau dùng nó.
  Cắt ở đầu dãy thì mấy cảnh còn lại vẫn dính liền nhau, mà một dãy liền nhau
  cùng một hình mới là thứ nhìn ra ngay. Đo trên 6 cảnh cùng một ảnh + 2 file
  mới: ra vị trí **2 và 4**, không phải 0 và 1.

Năm chỗ phải để ý:

- **Cảnh chỉ còn MỘT bản thì đòi điểm cao hơn hẳn** (`DUP_SOLO` 4,5 và 3 từ
  khoá, so với `DUP_MIN` 2,0 và 2 từ). Thay một cảnh đang lặp thì không mất gì;
  thay cảnh duy nhất của một tấm ảnh là làm **biến mất hẳn** tấm đó khỏi
  timeline, nên không được đổi bằng một lần trùng từ ngẫu nhiên. Nhưng vẫn phải
  đổi được — đó đúng là điều người dùng muốn: *"alt trùng khớp với nội dung
  voice trong clip thì thay luôn vào đoạn clip đó"*.

- **Ảnh đang nằm ở cảnh đó cũng được chấm điểm.** Nó cũng có chú thích, và nó
  có thể đã khớp sẵn; chỉ đổi khi tấm mới khớp **hơn hẳn**. Đổi ngang nhau chỉ
  làm mất một ảnh mà không được gì.

- **Đường "cắt vào chỗ lặp" CHỈ đụng vào bản sao.** Một cảnh không lặp mà alt
  cũng không nói lên điều gì thì không có lý do nào để thay nó.

- **Video ngắn hơn cảnh thì bỏ qua** — cùng luật với `fillNeed()` và
  `swapScene()`: `dur` vượt độ dài file làm engine `-stream_loop`.

- **Chưa có `voice.wav` thì chỉ còn đường thứ hai.** `timeline_load()` ném lỗi,
  bắt lấy rồi chạy tiếp với `words` rỗng — không phải lý do để bỏ cả việc dàn
  lại ảnh lặp.

#### Kho chú thích `_src_alt.json`

Tên file của một ảnh tải về gần như luôn do máy đặt (`paste-0814125442.png`, hay
slug tiêu đề cắt cụt), nên thứ duy nhất nói được "tấm này chụp gì" là **chú
thích đi kèm**: `alt` của thẻ `<img>` trong bài, hay `title` của kết quả tìm
kiếm. Nó chỉ sống trong một request rồi mất — `_src_alt.json` là chỗ giữ lại.

Ghi ở cả ba đường nạp file: `paste_url()` (popup tìm theo chủ đề, ảnh trong một
bài tìm được), `article_import()` (link bài phụ và cả lần nhập bài chính), và
`run_src_dl_job()` (video tải theo link). Trang web phải **gửi kèm khoá `alt`**
ở `/api/paste-url` và `/api/src-url`; quên là kho rỗng và bộ ghép rơi hết về
đường "cắt chỗ lặp".

Ba chỗ phải để ý:

- **Không nhét chú thích vào TÊN FILE** như `download_images()` vẫn làm. Tên bị
  cắt còn 48 ký tự, và đổi tên một file đã nằm trên timeline thì mọi cảnh đang
  trỏ tới nó đều hỏng.
- **Vẫn rơi về tên file khi kho không có gì** — ảnh nhập từ bài báo mang sẵn
  một phần slug của alt trong tên, nên project cũ (chưa có `_src_alt.json`) vẫn
  ghép được.
- **File bị xoá thì bỏ khỏi kho ngay lần ghi sau**, không thì nó phình mãi.

#### Hai bộ tìm kiếm, và ba đường đã thử rồi bỏ

| | cần gì | ra được gì |
|---|---|---|
| **DuckDuckGo `i.js` / `v.js`** | không cần khoá | **ảnh + video kèm thumbnail** — đo được một câu tìm ra 100 ảnh + 60 video, và `image` là ảnh **gốc trên CDN của chính tờ báo** (tải thật 46 KB từ vnecdn.net) |
| **Google Custom Search JSON API** | `<api-key>:<cx>` trong `~/.google_cse` (hoặc `--google-key/--google-cx`, hoặc `GOOGLE_API_KEY`/`GOOGLE_CSE_CX`) | ảnh, chính thức và ổn định hơn |

Hai endpoint media của DDG giấu sau một token **`vqd`** chỉ có trong trang HTML:
xin trang → bóc `vqd` → gọi `i.js` (ảnh) / `v.js` (video). `VQD_CACHE` giữ token
240 giây.

**Endpoint text (`html.duckduckgo.com`) bị chặn thường xuyên hơn hẳn** — gọi dày
là trả `202` kèm chữ `anomaly` và không có kết quả nào. Vì vậy nó **không được
nằm trên đường chính**: ảnh/video lấy từ `i.js`/`v.js`, còn danh sách bài chỉ
được gọi khi cả hai nhánh media đều rỗng.

**Ba đường đã đo thật và bỏ, đừng nghĩ lại:**

| thử gì | kết quả đo trên máy này |
|---|---|
| **Google News RSS** | 200 OK, nhưng `<link>` là token `CBMi…`; giải base64 ra chỉ là protobuf, **không lấy được URL bài** |
| **scrape `google.com/search`** | 200 OK, markup đã làm rối, bóc ra **0 kết quả** |
| **Bing** | 200 OK, bóc ra **0 kết quả** |

#### Nút **Google** — extension `google-source-ext/`

Đường thứ ba, tách hẳn khỏi hai bộ trên: trang web mở **hai tab Google** trong
chính trình duyệt của người dùng, một content script bóc kết quả rồi đẩy về
server. Nhờ đi bằng phiên đăng nhập thật nên không dính CAPTCHA như scrape từ
server (đo được: scrape thẳng `google.com/search` ra **0 kết quả**).

| mắt xích | file | việc |
|---|---|---|
| trang web | `goGoogle()` trong `webui.py` | mở `udm=2` (ảnh) + `udm=7` (video), rồi hỏi `/api/ext-job` |
| tab Google | `content.js` | bóc kết quả, `chrome.runtime.sendMessage` |
| service worker | `background.js` | POST `/api/ext-results`, đóng tab |
| trang web UI | `webui.js` | cắm `data-mtk-ext` lên `<html>` + ping server |

**Trình duyệt trên máy này là Cốc Cốc, không phải Chrome** — thư mục hồ sơ
`~/Library/Application Support/Google/Chrome` rỗng, còn `CocCoc/Browser` thì có
10 extension. Cốc Cốc là Chromium 150 nên MV3 chạy bình thường, chỉ khác trang
tiện ích: `coccoc://extensions` (`chrome://extensions` cũng vào được).

**Cài:** trang tiện ích → bật *Chế độ nhà phát triển* → **Tải tiện ích đã giải
nén** → chọn thư mục `google-source-ext/`. Sửa file trong đó xong **phải bấm nút
làm mới trên thẻ tiện ích** rồi tải lại trang bàn dựng — `launchctl kickstart`
chỉ nạp lại server, không đụng gì tới extension.

**Kiểm nhanh đã cài chưa** (không cần mở trang tiện ích):

```
python3 - <<'P'
import json, glob, os
for f in glob.glob(os.path.expanduser(
        "~/Library/Application Support/*/Browser/*/Secure Preferences")):
    d = json.load(open(f, encoding="utf-8"))
    for v in ((d.get("extensions") or {}).get("settings") or {}).values():
        if "google-source-ext" in str(v.get("path", "")):
            print("da cai:", v["path"], (v.get("manifest") or {}).get("version"))
P
```

Hoặc mở bàn dựng rồi gõ `document.documentElement.dataset.mtkExt` trong
Console — có số phiên bản là extension đang sống **ngay lúc đó**.

**Extension chỉ chạy trên đúng những origin khai trong `content_scripts`** —
hiện là `127.0.0.1`, `localhost` và `webui.lulami.vn`. Bàn dựng mở qua Cloudflare
(xem chương bố cục điện thoại) là một origin khác hẳn, thiếu nó thì nút Google
chết ở đó mà không có lý do nào đọc được. `extWhy()` bên JS giữ **cùng** danh
sách đó và nói thẳng "trang này đang mở qua &lt;origin&gt;" thay vì bảo người
dùng đi cài lại một thứ đã cài.

##### Sáu chỗ đã chết, và không chỗ nào phát ra một dòng lỗi

Đo trên Google tháng 8/2026. Ba lỗi đầu mỗi lỗi **tự nó** đủ làm cả tính năng
im lặng không làm gì:

- **Google VỨT mọi tham số query nó không biết.** `tbm=isch` bị đổi thành
  `udm=2` bằng một cú chuyển hướng, và cú đó xoá sạch `grab=1` với `gq` — hai
  thứ `content.js` dùng để nhận ra "tab này là tab đi bóc". Dòng thứ hai của
  file (`if (!isGrab) return`) vì vậy từ chối chính nó. Đo được: mở
  `...&grab=1&gq=...&tbm=isch` ra `?q=...&udm=2`, **không còn tham số nào**.

  Cách sống được là **đoạn `#hash`** — nó đi qua chuyển hướng nguyên vẹn (đo:
  `#mtk=ford%20ranger` còn y nguyên). Và gửi thẳng `udm=2`/`udm=7` để không có
  cú chuyển hướng nào nữa.

- **Markup kết quả ảnh đã đổi hẳn.** `a[href^="/imgres?"]`: **0/99 thẻ**.
  Neo mới là `div[data-attrid="images universal"][data-docid]`, và trang chứa
  ảnh đọc thẳng từ `data-lpage`.

- **URL ảnh GỐC không còn trong DOM** — trong thẻ chỉ có thumbnail dạng `data:`
  URI. Nó nằm trong JSON inline của trang, ngay sau chuỗi `data-docid`, dưới
  dạng hai cặp `["<url>",cao,rộng]`: cặp đầu là thumbnail gstatic, **cặp sau là
  ảnh gốc**. Phải chặn khoảng cách (`> 1200` ký tự thì bỏ) — một docid không có
  bảng ảnh sẽ "mượn" cặp của kết quả kế tiếp. Đo sau khi vá: **99/99** thẻ ra
  đủ URL gốc + trang + tiêu đề + kích thước, 0 trùng lặp.

- **Kết quả video không còn `g-inner-card` nào.** Không còn thẻ nào có tên đặt
  được, nên neo là `<h3>` tiêu đề rồi trèo lên tổ tiên đầu tiên **có thumbnail
  thật** (bỏ qua logo YouTube ở `fonts.gstatic.com` và các icon nhỏ). Đo: 10/10
  kết quả ra đủ tiêu đề + độ dài.

- **Thumbnail video là `data:` URI**, không phải link. Nên `cell()` phải dùng
  thẳng nó chứ đừng vòng qua `/api/article-img` (endpoint đó chỉ nhận
  http/https), và **không được** đưa nó vào `alts` của `/api/paste-url`. Server
  chấp nhận nhưng có trần `EXT_THUMB_MAX` = 96 KB — 20 video mỗi cái vài chục
  KB base64 thì gói phình rất nhanh.

- **Gộp kết quả hai tab từng nằm ở extension, và đó là một cú đua.**
  `background.js` đọc job hiện có rồi ghi đè cả hai khoá; hai tab xong gần như
  cùng lúc nên cả hai cùng đọc trước khi ai kịp ghi, và bản ghi sau **xoá sạch**
  kết quả của bản trước. Đo được: tab ảnh về trước, tab video về sau, cuối cùng
  còn **0 ảnh**. Giờ `ext_results()` gộp ở server và chỉ thay **khoá nào có mặt
  trong gói** — vì vậy `content.js` phải gửi *đúng* loại của mình, gửi cả hai
  (một cái rỗng) là hỏng y như cũ.

  Kèm theo: job có thêm trạng thái **`partial`** (mới một tab báo cáo). Trước
  đây tab đầu tiên về là `done` ngay, vòng hỏi của trang dừng lại, và **kết quả
  của tab còn lại không bao giờ được hiện**. `partial` quá `EXT_GRACE` = 25s thì
  server tự coi là xong — một tab dính CAPTCHA hay bị đóng tay thì nó sẽ không
  bao giờ báo cáo.

##### `ext.ready` KHÔNG được hỏi server

`ext_status()` trả lời dựa trên `EXT_LAST_SEEN` — một biến **trong bộ nhớ
server**, mà extension thì chỉ ping lúc `onInstalled` và `onStartup`. Server
khởi động lại thường xuyên hơn Chrome rất nhiều (LaunchAgent, `KeepAlive`, mỗi
lần sửa code là một lần `launchctl kickstart`), nên sau **mỗi** lần đó
`ext.ready` về `false` và nút Google bị khoá cho tới khi người dùng khởi động
lại cả Chrome.

Cách đúng là hỏi DOM: `webui.js` cắm `data-mtk-ext` lên `<html>` mỗi lần trang
bàn dựng mở, `extReady()` đọc thuộc tính đó. Đây là tình trạng **ngay lúc này**,
không nhớ gì cả. `EXTC` chỉ còn dùng để lấy **câu giải thích** khi thiếu.

#### Xếp theo "gần bài này nhất" — `rank_media()`

Chỉ hiện kết quả sát với bài đang làm. Hai tín hiệu **thật sự** dùng được:

1. **Trùng từ với câu tìm.** Đo được: tấm đúng sự kiện trùng **100%**, mọi tấm
   còn lại 8–55% ("Kinh nghiệm du lịch Vũng Tàu" 55%, "tai nạn Phú Yên" 36%).
   Tín hiệu mạnh nhất, và luôn có.
2. **Ngày** — nhưng **chỉ video mới có ngày thật** (`published`, ví dụ
   `2026-08-15T19:13:40`).

**`discovery_date` của ẢNH KHÔNG dùng làm bộ lọc được, và đây là chỗ suýt sai.**
Nó là ngày Bing lập chỉ mục, và nó **ngược dấu**: tấm đúng sự kiện (VnExpress,
đăng trong ngày) có `discovery_date = null` vì chưa kịp được lập chỉ mục, còn mấy
tấm lạc đề lại mang 2021 / 2023 / 2025. Đo trên 100 kết quả: **97 tấm đều "quá 30
ngày"** so với ngày bài, kể cả tấm duy nhất đúng sự kiện. Lọc thẳng theo nó là
vứt đúng cái cần giữ. Nó chỉ được dùng để **hạ điểm** một tấm vừa cũ vừa ít trùng
từ — và **không có năm lại là dấu hiệu tốt**, nên ô nào có năm thì hiện huy hiệu
đỏ để bỏ qua nhanh.

Ngày của bài lấy từ `[NGAY]` trong `content_data.txt` (ghi lúc nhập bài, từ
`datePublished` của trang); không có thì lấy mtime của chính file đó — đúng lúc
nhập bài, sai số một hai ngày.

Đo sau khi xếp lại, bài ngày 16/8:

| | trước | sau |
|---|---|---|
| ảnh đúng sự kiện | lẫn trong 24 tấm | **#0**, điểm 1.00, không năm |
| video đúng sự kiện | lẫn trong 12 | **#0**, điểm 1.90, đăng 15/8 |

## Gợi ý biên tập — nút bóng đèn đầu thanh Timeline

Đề xuất một thẻ chữ **đúng giây đoạn đó được đọc lên**. Duyệt từng cái, bấm
Submit mới thành thẻ chữ thật. Ứng viên đến từ **hai nguồn, và chỉ một nguồn
chạy mỗi lần** (xem chương "Đoạn AI đánh dấu" ngay dưới):

| nguồn | khi nào |
|---|---|
| **đoạn AI đánh dấu** (`[ ]` trong bản viết lại) | lời đọc có `VOICE_MARKS` |
| **regex bắt cụm số** (tiền · tỉ lệ · thông số · số lượng) | không có đánh dấu nào |

**Không có gì chạy ngầm.** Mở folder lên thì `peekHints()` chỉ **đọc file** —
`_hints.json` đã có thì ghost hiện lại ngay, chưa có thì hiện một hàng **hỏi**
ở cuối timeline ("Lời đọc có N đoạn AI đánh dấu — đưa lên timeline để duyệt?").
Không luợt ffmpeg nào chạy cho tới khi bấm, và `_plan.json` không bị đụng tới
cho tới lúc Submit. Bấm lướt qua chục folder vì vậy vẫn không tốn gì.

### Đoạn AI đánh dấu — `[ ]` trong bản viết lại

Nút **✨ AI viết lại** giờ trả về lời đọc **có dấu ngoặc vuông** bọc quanh
những đoạn đáng lên hình: điểm nhấn, thông tin quan trọng, thông số, mốc ngày
tháng, con số định lượng. Luật đặt trong `REWRITE_SYS`; đo trên một bài thật
602 ký tự: model đánh dấu **9 đoạn**, đoạn nào cũng là chuỗi con nguyên văn,
2–7 chữ, không lồng nhau, và không đoạn nào rơi vào câu đầu (thẻ hook đang che).

**Ngoặc KHÔNG BAO GIỜ được đi tiếp**: vào TTS thì VieNeu đọc chúng thành tiếng,
vào thẻ chữ thì chúng hiện lên video. Nên `content_data.txt` tách hai khoá:

| khoá | chứa gì |
|---|---|
| `VOICE_CONTENT` | lời đọc **sạch** — không còn một dấu ngoặc vuông nào |
| `VOICE_MARKS` | một dòng JSON `[{"a":đầu,"b":cuối,"t":"chữ"}]` |

Ở textarea thì ngược lại: **luôn hiện bản CÓ ngoặc** (`join_marks`). Người dùng
sửa chữ thì ngoặc đi theo chữ, không có bảng offset nào để lệch — offset chỉ
được **suy ra** mỗi lần lưu (`split_marks`) chứ không bao giờ được mang đi.

Bảy chỗ phải để ý:

- **`split_marks()` phải chạy ở MỌI cửa nhận chữ vào**, không phải chỉ một chỗ:
  `/api/tts`, `/api/tts-replace`, `/api/tts-preview`, và `/api/article-import`
  (tách ngay tại route vì `want["script"]` được **hai** hàm đọc —
  `article_import()` ghi file và `article_job()` đưa chữ cho TTS). Sót một cửa
  là lỗi chỉ hiện ra lúc **nghe file wav**, không có dòng log nào.

- **`save_script()` là chỗ DUY NHẤT ghi cặp `VOICE_CONTENT` + `VOICE_MARKS`.**
  Ghi riêng một khoá thì hai thứ lệch nhau: chữ mới mà mốc đánh dấu cũ. Và phải
  ghi `"[]"` khi không còn đánh dấu nào — `write_content_data()` bỏ qua trị
  falsy, nên gỡ hết ngoặc đi mà không ghi thì file vẫn giữ bộ cũ.

- **Trước đây KHÔNG đường TTS nào ghi lại `VOICE_CONTENT`.** Sửa lời đọc trong
  popup Giọng rồi tạo voice thì `content_data.txt` vẫn giữ bản cũ, và
  `build_timeline()` gióng **chữ cũ** vào **tiếng mới**. Giờ cả ba đường tạo
  voice (`/api/tts`, `/api/tts-replace`, promote bản nghe thử) đều ghi lại —
  đó là lần duy nhất ta biết chắc chữ này chính là chữ sắp nằm trong `voice.wav`.
  Vì vậy job nghe thử phải giữ `raw` (bản có ngoặc) trong chính job dict.

- **`_hints.json` cần van tay THỨ HAI (`msig`).** `voice_sig()` chỉ nhìn
  `voice.wav` + lời đọc, mà sửa riêng bộ đánh dấu thì cả hai đều không đổi —
  thiếu `msig` là gỡ/thêm một đoạn xong bấm nút vẫn ra đúng danh sách cũ.
  Đã đo: sửa một đoạn → `hints_load()` trả `None`, trả lại → khớp.

- **Có đánh dấu thì KHÔNG chạy `raw_hints()` nữa.** Hai đường cùng tìm trên một
  bản chữ sẽ ra hai thẻ đè lên nhau ở cùng một con số. Không có đánh dấu nào
  (giọng tự tải lên, chưa bấm AI viết lại, không có khoá OpenAI) thì rơi về
  đường regex y như cũ.

- **Độ dài thẻ KHÔNG cố định `HINT_DUR` nữa** — đoạn đánh dấu mang `dur` riêng,
  bằng đúng lúc nó được đọc lên (`mark_hints()`), nhưng **không bao giờ ngắn
  hơn thời gian đọc trên màn hình** (`MARK_READ_LAG` + số ký tự / `MARK_READ_CPS`).
  Hai lẽ: thẻ 23 ký tự mà chỉ hiện 1,4s thì không ai đọc kịp; và bộ gán mốc chỉ
  có khoảng lặng của chính file wav làm mốc — đo trên một bản 19s đọc liền mạch
  thì cả bài **chỉ có MỘT** khoảng lặng, nên ranh giới mệnh đề là một phép chia
  tỷ lệ và lệch vài phần mười giây là chuyện thường. Neo vào số ký tự thì một
  lần lệch như vậy không làm thẻ biến mất trước khi đọc xong.

- **`peekHints()` phải gọi lại sau MỌI đường tạo voice**, không chỉ lúc mở
  folder: `/api/tts` xong (trong `poll()`), promote bản nghe thử, và job nhập
  bài có tạo voice. Và `refreshAudioInfo()` phải đồng bộ `script` + `marks` —
  thiếu thì tạo voice xong hàng hỏi không hiện ra cho tới lần mở lại folder.

Đo đầu-cuối trên trình duyệt (bài 33,2s, 8 đoạn đánh dấu, giọng thật):

| kiểm | kết quả |
|---|---|
| `/api/folder` | `marks: 8`, `script` trả về **có** ngoặc |
| mở folder, chưa phân tích | hàng hỏi "8 đoạn AI đánh dấu · Để sau · Hiện 8 đoạn", 0 ghost |
| bấm "Hiện 8 đoạn" | 8 ghost trên track Chữ, xếp 2 hàng, tiêu đề ghi "AI đánh dấu · đọc ở giây … · thẻ dài …" |
| mốc | "3 con diều" ra 5,54s — tính tay theo âm tiết ra **5,54s** |
| nhận 2 + Submit | 2 thẻ chữ tại 1,81s (dài 1,83) và 12,06s (dài 2,04), `w: 0`, `anim_in: rise` |
| `/api/tts` với chữ có ngoặc | `VOICE_CONTENT` sạch, `VOICE_MARKS` 2 đoạn, wav 7,2s |
| mở lại folder | `cached: true`, ghost hiện lại ngay, trạng thái ✓ giữ nguyên |

### Chạy độc lập với đường tạo giọng

Toàn bộ phân tích đọc **`voice.wav` đã có** + `VOICE_CONTENT`. Không sửa một
dòng nào của `tts_vieneu()`, không dùng API riêng tư của VieNeu.

Vì sao không lấy mốc ngay lúc sinh giọng — nghe thì hợp lý hơn, nhưng:

- Lúc sinh **chỉ biết độ dài từng CHUNK**, mà chunk dài 12–15 s
  (`max_chars=256` ≈ 3 câu, đo trên bài thật). Một thẻ gợi ý cần độ mịn 1–3 s.
  Nên `align_units()` dưới đây **vẫn phải viết y nguyên** — lấy lúc sinh chỉ
  tiết kiệm được phần dễ nhất. Và mốc chunk hoá ra còn **không dùng được**:
  xem mục "Gán mốc" ở dưới, cả cơ chế nhận ra mối nối chunk đã bị bỏ.
- `infer_stream()` là API công khai duy nhất trả từng phần, nhưng nó yield
  **sub-chunk mức frame**, dùng `normalize_to_chunks_v3` (bản không có `gaps`),
  và **không chèn khoảng lặng giữa các chunk** — dùng nó là đổi luôn file audio
  giao đi. Còn lại chỉ có `_infer_chunks()` + `_resolve_ref()`, đều riêng tư.
- Lấy lúc sinh chỉ có tác dụng với giọng tạo **sau** khi sửa. Mọi project đang
  có, và mọi `voice.wav` người dùng tự tải lên, đều không có mốc nào.

Đọc sau còn được thêm: **không phải chia cho `speed`** — file đã ở tốc độ cuối
nên mốc đo ra là mốc thật luôn.

### Gán mốc: quy hoạch động toàn cục, hai tầng — `align_units()`

**Bản cũ dùng "neo cứng" từ mối nối chunk, và nó SAI.** Đây là lỗi đã làm cả
tính năng chọn vùng giọng đọc "chỗ khớp chỗ không", ghi lại đủ vì suýt nữa thì
tin tiếp.

`chunk_joins()` đi tìm mối nối giữa hai chunk bằng cách khớp **độ dài** khoảng
lặng với hằng số `GAP_SIL` (`para` 0,35 · `sentence` 0,18 · `minor` 0,04), tin
rằng mối nối là `np.zeros` nên im hơn hẳn hơi thở tự nhiên. Đo lại trên file
thật thì **cả hai giả định đều sai**:

| giả định | đo được trên bài 71 s |
|---|---|
| "ở −70 dB gần như chỉ còn mối nối" | **50 khoảng lặng** cho 8 mối nối cần tìm |
| "khoảng nghỉ tự nhiên hiếm khi rơi trúng 0,18" | hàng loạt khoảng dài **0,17–0,19 s** |
| "`np.zeros` phân biệt được" | bộ giải mã xuất **0 tuyệt đối** ở mọi chỗ lặng — **45 dãy zero** cho 8 mối nối |

Nên QHD cũ vơ khoảng ở giây **1,17** làm "mối nối chunk 0", rồi mốc đó được coi
là **neo cứng không được dịch**. Hậu quả đo được:

| câu | âm tiết | được cấp | nhịp |
|---|---|---|---|
| 0 | 39 | **1,26 s** | 31 âm/giây |
| 8 | 36 | **0,815 s** | 44 âm/giây |
| 3 | 21 | 9,77 s | 2,1 âm/giây |

**Neo sai còn tệ hơn không có neo** — đoạn nào tình cờ nằm giữa hai neo đúng
thì khớp, đoạn nào bị neo sai ghim thì lệch hẳn. Đúng là cái người dùng thấy.

Cách mới **không có neo cứng, không dùng hằng số nào của VieNeu, và không tin
vào chữ ký độ dài**. Nó chọn đồng thời **tất cả** ranh giới sao cho nhịp đọc
của mọi đơn vị bám sát nhịp trung bình cả bài:

```
cost(đơn vị) = ( log( (âm_tiết/thời_lượng) / nhịp_trung_bình ) )²
```

Log vì nhịp là một **tỉ số**: đọc nhanh gấp đôi và chậm gấp đôi phải bị phạt
bằng nhau. Chính hàm phạt này chặn được "39 âm tiết trong 1,26 s" — thứ mà cách
cũ không có gì để chặn. Kèm `RATE_LO/RATE_HI` cắt thẳng những nhánh vô lý.

Chi phí `O(U × M²)`: bài 71 s là 29 × 50², vài chục nghìn phép tính — không
đáng kể so với một lượt ffmpeg.

#### Hai tầng, và thứ tự này là phần quan trọng nhất

| tầng | làm gì |
|---|---|
| 1 | gán mốc cho từng **câu** trên cả bài |
| 2 | với **mỗi** câu, gán mốc cho các **mệnh đề** bên trong khoảng vừa chốt |

**Đừng gộp thành một tầng phẳng** (ném hết mệnh đề vào một lần QHD). Đã thử và
đo được nó kém hẳn:

| | một tầng | hai tầng |
|---|---|---|
| câu lệch > 30 % số âm tiết | 1/16 | **0/16** |
| nhịp đọc | 3,28 – 6,55 | **4,70 – 5,57** |

Lý do: càng nhiều đơn vị thì QHD càng có chỗ **bù trừ** — một mệnh đề bị kéo
dài ra đổi lấy mệnh đề sau ngắn đi, tổng cost vẫn thấp mà ranh giới **câu** thì
trôi hẳn đi. Chốt câu trước thì sai số của mệnh đề bị nhốt trong đúng câu đó.

Mệnh đề sinh ra là để **không phải nội suy đều trên cả một câu dài**: câu 36 âm
tiết có hai ba chỗ nghỉ thì chữ ở giữa lệch tới vài phần mười giây. Trong một
mệnh đề thì không còn chỗ nghỉ nào, chia đều ở đó mới đúng. `CLAUSE_MIN` = 3:
mệnh đề một hai chữ không có chỗ nghỉ thật để bám mà lại ăn mất một ứng viên
khoảng lặng của mệnh đề bên cạnh.

Tiếng Việt đơn âm nên đếm âm tiết chính là `len(s.split())` — không ngôn ngữ
nào khác cho không thứ này, và nó là thứ **duy nhất** cần biết để đổi số chữ ra
thời gian.

#### Cách đo mà không cần nghe

Nhịp đọc hợp lý **không** chứng minh mốc đúng. Bộ trọng tài độc lập: **đếm âm
tiết thật trong audio** bằng đỉnh năng lượng (tiếng Việt đơn âm nên mỗi âm tiết
là một bầu năng lượng), rồi so với số âm tiết đã biết của từng câu. Đo được 388
đỉnh cho 370 âm tiết — lệch 5 %, đủ tốt để làm trọng tài.

| | bản cũ | bản mới |
|---|---|---|
| lệch số âm tiết, trung vị | **82 %** | **4,6 %** |
| lệch lớn nhất | 168 % | 13,5 % |
| câu lệch > 30 % | **12/16** | **0/16** |
| nhịp đọc | 1,85 – 44,17 | 4,70 – 5,57 |

Phép thử thứ hai, độc lập hẳn với cách gán mốc: **dấu phẩy phải rơi vào chỗ
nghỉ thật**. Mốc mệnh đề cách chỗ nghỉ đo ở −35 dB: trung vị **0,020 s**, 90 %
dưới 0,037 s, lớn nhất 0,070 s.

Phép thử thứ ba là thứ người dùng thật sự làm — **chọn trọn một câu thì chữ ra
có đúng câu đó không**. Trên cả hai file: **0 chữ bị đếm hai lần, 0 chữ mồ
côi**, mỗi câu cho ra đúng phần chữ viết của nó.

Kiểm trên file thứ hai sinh mới bằng VieNeu (26 s, 5 câu, giọng khác) để chắc
không phải vừa khít đúng một file: trung vị 3,9 %, lớn nhất 10,5 %, 0/5 câu
lệch.

**`ALIGN_ALG` phải tăng lên mỗi khi cách tính đổi.** Vân tay `voice_sig()` chỉ
nhìn `voice.wav` và lời đọc — hai thứ đó đâu có đổi khi ta sửa code, nên
`_voice_timeline.json` và `_hints.json` đã lưu sẽ giữ mốc **cũ** mãi mãi. Đã
suýt để lọt đúng như vậy hai lần.

```
1  nhịp trung bình cả bài                          (đã bỏ)
2  tính lại nhịp sau mỗi lần hút                   (đã bỏ)
3  neo cứng từ mối nối chunk — SAI, xem trên        (đã bỏ)
4  QHD toàn cục theo nhịp, hai tầng — align_units()
```

Đổi thuật toán thì `_hints.json` cũ mất một phần trạng thái ✓/✕: `hints_run()`
chỉ mang được trạng thái sang khi gợi ý còn nguyên chữ **và** lệch không quá 1
giây, mà mốc vừa đổi hẳn.

#### Thanh chỉ vàng hút vào cả mốc mệnh đề

`vselSnap()` thử ranh giới **câu** trước, không trúng mới tới **mệnh đề**
(`marks`). Ưu tiên câu vì chọn trọn câu là thao tác hay dùng nhất, và **chỉ mốc
câu mới bảo đảm chữ ra trọn vẹn** — mốc mệnh đề chỉ giúp kéo tay rơi vào chỗ
nghỉ thật thay vì giữa một từ.

### Bắt ứng viên trên BẢN VIẾT, không phải bản đọc

*(Đường này giờ chỉ chạy khi lời đọc **không có** đoạn AI đánh dấu — xem chương
trên. Mọi thứ dưới đây vẫn nguyên và vẫn là đường dự phòng duy nhất khi không
có khoá OpenAI.)*

Bộ chuẩn hoá của VieNeu nuốt sạch mọi thứ đáng nhấn — đo được:

| viết | VieNeu đọc |
|---|---|
| `5.000 tỷ đồng` | năm nghìn tỷ đồng |
| `6,7 inch` | sáu phẩy bảy inch |
| `120 Hz` | một trăm hai mươi héc |
| `5000 mAh` | năm nghìn mi li am pe giờ |
| `15%` | mười lăm phần trăm |

Nó còn **viết thường hoá** toàn bộ. Nên bản đọc vô dụng cho cả hai việc: bắt
ứng viên (phải regex chữ số tiếng Việt) *và* hiện lên màn hình (thẻ phải là
`5.000 tỷ` mới đọc lướt được).

Vì vậy `raw_hints()` chạy trên **bản viết** bằng regex thuần — offline, miễn
phí, kiểm thử được, và **chạy được khi không có khoá OpenAI**. Rồi `map_w2s()`
gióng bản viết ↔ bản đọc bằng `difflib` để biết cụm đó rơi vào âm tiết nào.

**`autojunk=False` là BẮT BUỘC** khi gọi `SequenceMatcher`. Mặc định nó coi mọi
phần tử xuất hiện trên 1% trong dãy dài hơn 200 là "rác" và bỏ qua — mà tiếng
Việt thì `của`, `và`, `là`, `một` luôn vượt ngưỡng đó, gióng ra sai bét.

### Ba cái bẫy đã sụp khi làm bộ bắt

- **Bộ chuẩn hoá nhả ra thẻ `<en>…</en>`** cho từ tiếng Anh: `512 GB` thành
  `năm trăm mười hai <en>gigabyte</en>`. Để nguyên thì một thẻ bị đếm thành
  một âm tiết lạ và difflib trượt theo. `TAG_RE` bóc lấy ruột.
- **Mẫu `soluong` chỉ bắt được MỘT chữ sau số** → ra `4.500 lao` thay vì
  `4.500 lao động`. Phải cho phép hai chữ.
- **Giữ theo ĐỘ ƯU TIÊN, không theo thứ tự thời gian.** Hai ứng viên sát nhau
  thì giữ cái mạnh hơn (tiền > tỉ lệ > thông số > số lượng), chứ không phải
  giữ cái đến trước.

Giãn cách tối thiểu **bám theo độ dài bài** (`max(3, dur/12)`), không đặt cứng:
thẻ chữ sống ~3 s nên hai gợi ý sát nhau sẽ đè lên nhau, nhưng đặt cứng 6 s thì
một clip 24 s chỉ còn 3 gợi ý thay vì 5.

`DROP_RE` vứt những cụm CÓ chữ số nhưng không đáng nhấn: ngày tháng, giờ,
`năm 2028`, `quý 2`, `khoản 5`, `điều 12`. `STOP_NOUN` vứt `3 lần`, `2 cách`.
Và `soluong` chỉ nhận khi có từ hàng (nghìn/triệu/tỷ) **hoặc** số ≥ 100.

### Ngưỡng "số phải ≥ 100" từng làm sót gần một nửa

Bản đầu chặn `soluong` bằng độ lớn: phải có từ hàng (nghìn/triệu/tỷ) **hoặc**
số ≥ 100. Ý định là chặn "3 lần", "2 cách". Đo trên bài thật của người dùng thì
nó vứt sạch những con số **làm nên bản tin**:

| cụm | vì sao bị vứt |
|---|---|
| `21 chuyến bay` | 21 < 100 — mà đây là **tiêu đề bài** |
| `3 con diều` | 3 < 100 |
| `70 chuyến bay` | 70 < 100 |
| `13 phút` | "phút" nằm trong `STOP_NOUN` |

Trong tin tức Việt, **số nhỏ + danh từ đếm mới là tin chính**; số lớn thường là
tiền, mà tiền đã có mẫu riêng. Nên giờ chặn bằng **danh sách danh từ đo lường**
(`STOP_NOUN`), không bằng độ lớn. Chấm trên bộ câu thử 20 mục: **12/20 → 20/20**.

`giờ`/`phút`/`giây` **cố ý không** nằm trong `STOP_NOUN` — "chậm 13 phút",
"trong 45 giây" chính là con số đáng nhấn. Còn `ngày`/`tháng`/`năm`/`tuần`/
`quý` thì gần như luôn là bối cảnh.

### `{0,2}` trong f-string là một cái bẫy câm

Mẫu `soluong` lấy tối đa 3 chữ sau con số (đủ cho danh từ ghép ba tiếng như
"xe cứu hỏa"). Viết lượng từ trong `rf"..."` **phải nhân đôi ngoặc**:

```python
rf"...(?:\s+[a-zà-ỹ]+){{0,2}}"      # đúng
rf"...(?:\s+[a-zà-ỹ]+){0,2}"        # SAI — không báo lỗi, chỉ không khớp gì
```

Bản sai bị Python hiểu `{0,2}` là một trường thay thế, đánh giá `0,2` thành
tuple rồi chèn chuỗi `"(0, 2)"` vào regex. Mẫu vẫn biên dịch được, vẫn chạy,
chỉ là **không bao giờ khớp** — điểm tụt từ 20/20 về 12/20 mà không một dòng
lỗi nào. Có bộ câu thử mới bắt được.

`TAIL_STOP` cắt cụm tại **từ chức năng đầu tiên** chứ không gọt dần từ cuối:
lấy 3 chữ thì "21 chuyến bay bị ảnh" không gọt được bằng cách bỏ chữ cuối.
Không được thêm `bay` vào danh sách — nó là một nửa của danh từ ghép
"chuyến bay".

### Giãn cách để XẾP HÀNG, không phải để lọc bớt

Hai con số sai lầm cùng lúc ở bản đầu:

- `min_gap = max(3.0, dur / 12)` — **ngược**: bài càng dài giãn cách càng rộng
  nên càng ít gợi ý. Bài 2 phút thành giãn cách 10 giây.
- Giãn cách dùng để **loại** ứng viên. Nhưng giai đoạn duyệt thì người dùng cần
  **thấy hết** rồi tự bỏ — đo được trên bài 17s có 8 ứng viên: giãn cách 4,0s
  chỉ còn 4, 2,0s còn 6, mất cả "3 con diều" lẫn "tăng 15%".

Giờ `min_gap = 1.0` cố định, và `stackGhosts()` dồn ghost xuống **hàng dưới**
khi chúng đụng nhau. Bề ngang một ghost phụ thuộc độ dài chữ *và* mức zoom nên
phải đo `offsetWidth` **thật sau khi gắn vào DOM**, không tính trước được.

Track Chữ cao 36px nên chứa được 2 hàng 17px. Ở mức "Vừa khung" của một bài
ngắn thì vẫn còn chồng (đo được 4 chỗ ở `PXS = 17`); **một nấc zoom là hết**
(`PXS = 28` → 0 chỗ chồng). Đó là giới hạn của bề ngang khung, không phải của
thuật toán.

Hai thẻ đã nhận mà chồng thời gian cũng không sao — `freeSlotAt()` tự đẩy cái
sau xuống lằn dưới, dùng đúng cơ chế lằn có sẵn của layer Chữ.

### Hai file, hai vòng đời

| file | chứa gì | mất thì sao |
|---|---|---|
| `_voice_timeline.json` | mốc từng câu | dẫn xuất được — phân tích lại là có |
| `_hints.json` | ứng viên + **trạng thái ✓/✕** | mất công duyệt |

Gộp một là bấm "Phân tích lại" xoá luôn mọi cái ✓ đã bấm. `hints_run()` còn cố
giữ trạng thái cũ khi phân tích lại: gợi ý nào vẫn nguyên chữ và lệch không quá
1 giây thì mang theo trạng thái.

Cả hai đều **vô hình với engine** — `collect()` chỉ nhặt file có
`ext in IMG_EXT | VID_EXT` nên mọi `.json` đều bị bỏ qua, cùng lý do
`_plan.json` an toàn.

Van tay `voice_sig()` = (cỡ + mtime của `voice.wav`, hash lời đọc). Đổi một
trong hai là phải tính lại — bấm nút lần hai mà chưa đổi gì thì trả lại đúng
danh sách cũ kèm trạng thái (`cached: true`), không phân tích lại.

### Ghost trên track Chữ — vẽ TRONG `drawOvTrack()`

Gợi ý hiện thành clip mờ viền đứt, **ngay trên track Chữ, đúng chỗ nó sẽ nằm
nếu được nhận**. Bấm vào ra popover có ✓ / ✕; Submit gom một lần.

**`drawHintGhosts()` gọi ở cuối `drawOvTrack()` chứ không ở chỗ gọi hàm đó.**
`drawOvTrack` ghi đè `innerHTML` và nó được gọi từ **bốn** chỗ khác nhau
(`redrawTracks`, `toggleLayer`, `ovFocus`, `drawAll`). Đã sụp đúng như vậy: đặt
lời gọi trong `redrawTracks` thì mở rộng layer Chữ là ghost biến mất sạch — vì
`toggleLayer()` gọi thẳng `drawOvTrack(kind)`. Để trong ruột hàm thì mọi đường
gọi đều được, không sót chỗ nào.

Popover phải `position:fixed` — `#tracks` và mọi tổ cha đều `overflow:hidden`,
đặt `absolute` là bị xén ngang. Cùng bài học với ô chọn màu.

Hàng Submit (`#hintbar`) nằm **ngoài** `.tracks`: `.tracks` cuộn ngang, để
trong đó thì bấm Submit phải cuộn đi tìm nút.

### Submit gom một lần

Nhận ✓ vài cái rồi bấm một lần, chứ không ghi từng cái: **một** bước Ctrl+Z và
**một** lần `savePlanSoon()`. Clip sinh ra đi qua đúng đường thường —
`freeSlotAt()` nên không bao giờ đè lên thẻ chữ đang có, `w: 0` để ô wrap tự ôm
sát chữ, `anim_in: 'rise'`.

Đặt sớm hơn giây đọc **0,4 s** (`HINT_LEAD`): hiệu ứng vào mất ~`adur` để chạy
xong, để đúng `at` thì con số đã đọc qua rồi thẻ mới hiện đủ.

Gợi ý đã thành thẻ thật mang trạng thái `done` và **không vẽ ghost nữa** — để
lại là một cái bóng nằm đè đúng lên clip vừa tạo.

### Kiểm chứng

Đã đo đầu-cuối trên trình duyệt với một folder tạm (5 câu, 3 ảnh, giọng thật):

| kiểm | kết quả |
|---|---|
| trước khi bấm nút | `HINTS = null`, 0 ghost — không có gì chạy ngầm |
| bấm nút | 5 gợi ý, ghost đúng vị trí (đo `getBoundingClientRect`: ghost 563–579, track Chữ 562–599) |
| thu gọn / mở rộng layer Chữ | ghost 5 → 5 → 5, không mất |
| nhận 2 + Submit | 2 thẻ chữ tại 1,27 s và 5,14 s, PNG render 1080×1920 |
| F5 rồi bấm lại | `cached: true`, trạng thái `done/done/pending×3` giữ nguyên |
| thiếu `voice.wav` | "Chưa có voice.wav — tạo giọng đọc trước đã." |
| thiếu lời đọc | "Chưa có lời đọc trong content_data.txt." |

Tự dựng lại bộ đo: tạo folder tạm **trong project**, ghi `content_data.txt` có
`[VOICE_CONTENT]`, sinh giọng bằng `files/vieneu_tts.py` gọi trực tiếp, rồi gọi
`build_hints(folder)`. Đừng thử trên folder thật của người dùng — Submit ghi
vào `_plan.json` của họ.

---

## Nhập bài từ link Facebook — `files/facebook_import.py`

Dán link Facebook (bài đăng, video, reel, `fb.watch`) vào **cùng ô** đang dùng
cho bài báo — ô link trên thanh nav, hoặc ô trong popup **Từ bài báo…**. Kết
quả trả về mang **đúng khuôn của một bài báo**, nên popup, lưới ảnh, bước chọn
video và `article_import()` dùng lại nguyên vẹn, không có popup thứ hai.

### Vì sao KHÔNG ép `article.py` xử lý Facebook

`article.py` chấm điểm mật độ chữ để tìm thân bài. Trang Facebook trả về cho
một client chưa đăng nhập gần như không có chữ nào — chấm điểm trên đó ra rỗng.
Hai thứ lấy được chắc chắn là **thẻ `og:`** và thứ **yt-dlp** bóc ra từ
GraphQL, cả hai đều là đường hoàn toàn khác. Nên có adapter riêng.

### Bậc thang tăng dần — bước sau chỉ chạy khi bước trước KHÔNG đủ

```
caption đủ ────────────────────► AI viết lại. HẾT.
                                 không ffmpeg, không transcription, không vision
caption thiếu
   └─ tải video (MỘT lần) → tách audio 16 kHz mono → có tiếng nói không?
         có  → transcription → caption + transcript → AI viết. HẾT.
                                 KHÔNG đụng tới hình ảnh
         không/quá ít → ≤ 8 keyframe theo điểm đổi cảnh → vision (MỘT request)
                        → caption + transcript + mô tả hình → AI viết
```

Ba điều là **ràng buộc**, không phải tối ưu — chúng có bộ đếm trong test:

| | đo bằng |
|---|---|
| caption đủ ⇒ 0 lần ffmpeg / transcription / vision | `test_khong_tai_khong_nghe_khong_xem` |
| transcript đủ ⇒ 0 lần vision | `test_co_loi_noi_thi_khong_xem_hinh` |
| video tải đúng 1 lần cho cả phân tích lẫn nhập | `test_ap_dung_KHONG_tai_lai_video` |

### Ngưỡng — khai một chỗ, không rải magic number

| hằng số | trị | ở đâu |
|---|---|---|
| `FB_TEXT_MIN_CHARS` | 280 | `facebook_import.py` |
| `FB_TEXT_MIN_WORDS` | 45 | `facebook_import.py` |
| `FB_MAX_VIDEO_BYTES` | 300 MB | `facebook_import.py` |
| `FB_MAX_ANALYZE_VIDEOS` | 2 | `facebook_import.py` |
| `FB_TRANSCRIPT_MIN_CHARS` | 120 | `video_understand.py` |
| `FB_TRANSCRIPT_MIN_WORDS` | 20 | `video_understand.py` |
| `FB_MAX_KEYFRAMES` | 8 | `video_understand.py` |
| `FB_ANALYSIS_MAX_SECONDS` | 600 | `video_understand.py` |

**280/45 là ngưỡng của caption ĐÃ LÀM SẠCH, không phải caption thô.**
`clean_caption()` vứt dòng chỉ có hashtag, dòng chỉ có link, dòng chỉ là lời
kêu gọi tương tác ("Xem ngay", "Full clip", "Mời xem video") và dòng chỉ có
emoji. Đo trên caption thô thì `"Xem ngay 😱 #viral https://fb.me/x"` dài 38 ký
tự được tính là "có nội dung"; sạch rồi thì nó còn **0**.

**Ngưỡng transcript thấp hơn ngưỡng caption (120/20 so với 280/45)** vì lời nói
trong video có sức nặng khác một dòng caption: một câu 120 ký tự do chính nhân
vật nói ra là một bằng chứng, còn 120 ký tự caption thì thường mới là lời mời.

**`FB_ANALYSIS_MAX_SECONDS` khai ở `video_understand.py`, không phải
`facebook_import.py`.** Bản đầu khai ở adapter nhưng lại **dùng** trong
`understand_video()` — tức mọi lần phân tích thật đều ném `NameError`, và
không một bài kiểm nào bắt được cho tới khi có test chạy thật hàm đó. Một hằng
số, một chỗ khai; `facebook_import.py` import lại từ đó, chiều phụ thuộc một
hướng (`video_understand` không biết gì về Facebook).

### `caption_ok` quyết định TRƯỚC, không phải trong lúc chạy

`understand_video(..., caption_ok=True)` trả về ngay ở dòng đầu. Nhưng đường
thật thì `run_fb_analyze_job()` **không gọi nó** khi caption đủ — nó nhảy thẳng
tới bước viết. Giữ cả hai lớp vì lớp trong là thứ test đo được, còn lớp ngoài
là thứ tiết kiệm cả một vòng tải video.

### Gate im lặng dùng `silencedetect`, KHÔNG dùng `volumedetect`

`volumedetect` cho một con số trung bình cho cả file: một clip nhạc nền đều đều
ra "có tiếng", còn một câu nói ngắn giữa nền im ra "không". `silencedetect` cho
từng **đoạn**, trừ đi là ra phần còn tiếng — đúng thứ cần biết. Dưới
`FB_SPEECH_MIN_SECONDS` = 1,5 s thì bỏ hẳn transcription và đi thẳng sang
keyframe, không tốn một lần gọi API để nhận về chuỗi rỗng.

Đây cũng là luật đã ghi ở mục "Những chỗ đã sai → ffmpeg": đo âm lượng chỉ tin
`silencedetect`.

### Transcription lỗi ≠ transcript rỗng

`transcribe()` **ném** `AnalysisError` khi hỏng, không bao giờ trả chuỗi rỗng
như thể thành công. Người gọi phải phân biệt được "video không có lời nói" với
"gọi API thất bại" — hai cái đó dẫn tới hai bước tiếp theo khác nhau. Hỏng ở
bước này **không** dừng cả bậc thang: vẫn đi tiếp sang keyframe, và lý do lỗi
được ghi vào `errors`.

### Keyframe: chọn theo đổi cảnh, tối đa 8, và là file TẠM

`pick_times()` neo ba mốc chắc chắn — khung đầu **có nội dung** (bỏ 3% đầu, rất
nhiều clip mở bằng một khung đen hoặc logo), khung giữa, khung cuối — rồi lấp
thêm bằng điểm `select='gt(scene,0.30)'`, và **loại mốc cách nhau dưới `gap`**
(hai khung cách nhau 0,2 s gần như là một, gửi đi chỉ tốn tiền). Video không
cắt cảnh thì rải đều.

Cạnh dài về `FB_KEYFRAME_LONG_EDGE` = 768 — đủ để model đọc được chữ chạy trên
màn hình mà vẫn nhẹ. **Xoá ngay sau khi phân tích xong** (`finally` trong
`understand_video()`): chúng không bao giờ được làm cảnh, và rơi vào folder
project là `collect()` nhặt ngay.

**Một request cho TOÀN BỘ khung**, không phải một request mỗi khung: model cần
nhìn cả chuỗi mới nói được diễn biến theo thời gian.

### Vision phải trả JSON, và JSON hỏng thì KHÔNG lấy bừa

`parse_vision()` kiểm từng trường. Model trả về không phải JSON, hoặc trả về
`{}`, hoặc `observations` sai kiểu → ném `AnalysisError`. Lấy nguyên câu trả
lời làm kết quả là chuỗi đó đi thẳng vào gói bằng chứng rồi vào lời đọc.

Prompt dặn rõ: không đoán tên người, không đoán địa điểm, không đoán ngày giờ,
không đoán nguyên nhân; chữ trên màn hình thì chép **nguyên văn**; không đủ thì
`enough_context = false`.

### Gói bằng chứng, và `needs_review`

`fb_write_script()` gửi cho model một object JSON có cấu trúc —
`original_caption`, `audio_transcript`, `visual_observations`,
`on_screen_text`, `uncertainties`, `page_name`, `published_at`, `source_url` —
kèm `FB_SCRIPT_SYS` nói rõ **sức nặng khác nhau** của từng trường: caption và
transcript là bằng chứng chính, hình ảnh chỉ bổ sung điều nhìn thấy trực tiếp,
và `uncertainties` **không phải là dữ kiện**.

Model trả về `{script, hook, needs_review, missing}`. **`needs_review = true`
thì `script` bị đặt về rỗng ở server**, không phải chỉ gắn cờ: một bản do AI
đoán mà vẫn đi tiếp thì nó thành `VOICE_CONTENT` rồi vào TTS, và không ai đọc
lại trước khi render. Bàn dựng khi đó:

- hiện khối `.fbwarn` liệt kê `missing`
- ô Lời đọc để lại **caption gốc** — chữ thật duy nhất đang có
- `autoTts = false`: Áp dụng vẫn nhập ảnh/video và chữ, nhưng **không tự tạo
  Voice**. Người dùng sửa xong thì bấm "Nghe thử" / "Tạo lại voice" như thường

Prompt riêng chứ không dùng `REWRITE_SYS`: đầu vào ở đây là một **gói bằng
chứng nhiều nguồn**, không phải một bài đã viết sẵn. Ngược lại, nút **AI viết
lại** trong popup vẫn dùng `REWRITE_SYS` và đó là đúng — lúc đó đầu vào đã là
một bản lời đọc rồi.

`autoRewrite()` **không chạy** cho bài Facebook: lời đọc đã do chính bậc thang
viết ra, viết lại lần nữa trên chính bản đó là để AI diễn dịch lên trên một bản
đã diễn dịch, tức xa nguồn thêm một bước.

### Cache: vân tay là SHA-256 CỦA FILE, không phải URL

Staging nằm ở `~/Library/Caches/make_tiktok/facebook/<sha(url)>/v-<sha(id)>/`
— **không** nằm trong folder project, vì lúc phân tích thì project có thể chưa
ra đời (đường ô link trên thanh nav chỉ tạo folder lúc bấm Áp dụng).

`analysis.json` ở đó ghi `video_sha256` + `schema` + tên hai model. Lấy URL hay
post id làm vân tay là **sai**: Facebook thay video trong một bài là chuyện có
thật và URL thì không đổi. Đổi model cũng làm cache hết hạn — kết quả của hai
model khác nhau không so sánh được.

`fb_prune_cache()` giữ `FB_CACHE_KEEP` = 10 bài mới nhất. Mỗi bài giữ cả file
video (tới 300 MB) để lần nhập sau không phải tải lại; không dọn thì sau vài
chục bài là vài GB nằm trong `~/Library/Caches` mà không ai biết.

Sau khi nhập, hồ sơ được chép vào **`<project>/_facebook/`** — `source.json`,
`transcript.json`, `visual-summary.json`, `analysis.json`. Thư mục bắt đầu bằng
`_` nên `collect()` không quét tới. **Không ghi** khoá API, cookie,
`Authorization`, hay ảnh keyframe base64 vào đó (có test đo).

### Bảo mật và giới hạn

- **`fb_host_ok()` / `is_facebook_url()` so HOST ĐẦY ĐỦ**, không so chuỗi con:
  `"facebook.com" in host` cho `facebook.com.attacker.example` đi qua. Chỉ
  `http`/`https`. Có test cho cả `file://`, `javascript:`, `ftp:`.
- **URL video đi vào yt-dlp phải qua `fb_host_ok()` một lần nữa** ở cả
  `/api/facebook-analyze` lẫn `fb_take_video()` — `videos[]` đến từ trang web
  nên không được tin. Thiếu chốt này thì một gói tự chế sai được server đi tải
  bất kỳ URL nào.
- **Cookie chỉ đến từ `--facebook-cookies`.** Không bao giờ
  `--cookies-from-browser`; `--ignore-config` để một `~/.config/yt-dlp/config`
  không âm thầm đổi định dạng hay thư mục xuất. Sai đường dẫn thì báo **lúc mở
  cổng**, không đợi tới lúc dán link.
- Mọi subprocess truyền **argv list**, không `shell=True`.
- Không log cookie, khoá API, hay `Authorization`.
- `--max-filesize` và `--match-filter "duration < N"` chặn **trước** khi tải,
  không phải sau.

### Job, tiến độ, huỷ

`/api/facebook-analyze` chạy qua **JOBS** như mọi job khác. `/api/cancel` giết
được yt-dlp và ffmpeg vì cả hai đều được đẩy vào `job["proc"]`. Huỷ thì
`fb_clean_staging()` xoá thư mục staging của **chính job này** — và chỉ nó:
media đã bàn giao vào project là của người dùng rồi, đúng luật `kept` của
`don_job()`.

Lỗi ở bước **viết** thì phần đã phân tích được **giữ lại** trong `job["result"]`
(`per_video` + `evidence`): bắt người dùng tải lại video 200 MB chỉ vì API trả
429 là vô ích.

### Cấu hình

| thứ | cách đặt |
|---|---|
| khoá OpenAI | `--api-key`, rồi `OPENAI_API_KEY`, rồi `~/.openai_key` — y như cũ |
| model viết lời | `--ai-model` (mặc định `gpt-5.5`) |
| model nghe | `--transcribe-model` (mặc định `gpt-4o-transcribe`) |
| model xem hình | `--vision-model` — để trống thì dùng `--ai-model`, mà model đó **phải nhận image input** |
| cookie Facebook | `--facebook-cookies "<đường dẫn cookies.txt>"` (tuỳ chọn) |

Thiếu **yt-dlp** → `facebook.ready = false`, nút bị khoá và ghi rõ lý do.
Thiếu **khoá OpenAI** → `facebook.ai = false`: vẫn nhập được ảnh/video và
caption, chỉ bước AI bị khoá — không làm mất project.

### Hạn chế còn lại

- **Bài chỉ có ảnh**: yt-dlp không nhận, đường lui là đọc thẻ `og:` của trang.
  Facebook phục vụ chúng cho phần lớn bài **công khai** nhưng không bảo đảm, và
  `og:image` chỉ cho **một** ảnh chứ không cho cả album.
- **Bài riêng tư / cần đăng nhập / bị checkpoint**: chỉ chạy được khi có
  `--facebook-cookies` của một tài khoản có quyền xem.
- **Extractor Facebook của yt-dlp hay hỏng** khi Facebook đổi cấu trúc trang.
  `ytdlp_message()` đổi dòng lỗi thô thành câu tiếng Việt nói được phải làm gì,
  nhưng không sửa được chuyện đó — nâng yt-dlp lên bản mới.
- **Phân tích chạy TRƯỚC bước chọn media** (phải thế, vì lời đọc phải có sẵn
  lúc form hiện ra), nên bài nhiều video thì `FB_MAX_ANALYZE_VIDEOS` = 2 video
  đầu được nghe bất kể sau đó người dùng bỏ tích cái nào. Khối `.fbnote` nói
  thẳng con số đó ra.
- **Không có mốc từng chữ của transcript** — cùng lý do với VieNeu: muốn thế
  thì phải forced-align riêng.

### Kiểm chứng

```bash
python3 files/tests/test_facebook_import.py
python3 files/tests/test_facebook_webui.py
```

Cả hai chạy **không cần mạng, không cần khoá API, không đụng project nào**:
yt-dlp và OpenAI đều bị stub, `FB_CACHE` bị trỏ sang thư mục tạm ngay ở
`setUp`. Nhưng **ffmpeg thì dùng thật** — video mẫu 2-3 giây dựng bằng `lavfi`
— vì gate im lặng và bộ chọn khung hình là hai chỗ dễ sai nhất, mock chúng đi
thì bài kiểm chỉ còn kiểm chính cái mock.

Cách đo "không gọi vision": **bộ đếm**, không phải đọc log. `assertEqual(dem.vision, 0)`
là thứ duy nhất chứng minh được điều đó.

Muốn kiểm cả đường HTTP thì dựng server ở **một cổng riêng** (`--port 8791`,
đừng dùng 8799 của LaunchAgent), stub `FBI._run` / `FBI.download_video` /
`VU.understand_video` / `W._ai_call`, rồi bắn thẳng vào `/api/facebook-fetch`
và `/api/facebook-analyze`.

---

## Tách nhạc từ link — yt-dlp

Dán link YouTube/TikTok vào popup nhạc là tự tải và tách ra MP3 **vào kho nhạc**
(`MUSICDIR`, mặc định `Nhacnen/`), rồi folder nguồn giữ **một bản chép** tên
`music_<tiêu đề>.mp3`.

Bản gốc phải nằm ở kho chứ không phải chỉ trong folder dự án: bài tách hôm nay
là bài lần sau chọn lại được mà không phải tải lần nữa, và xoá folder dự án đi
cũng không mất bài. `lib_keep()` lo việc đó — **trùng tên mà trùng cỡ file thì
dùng lại bản đang có**, không thì tách lại đúng một bài vài lần là kho đầy những
bản `_1`, `_2` y hệt nhau.

### Lệnh thật được chạy

`music_from_url()` trong `webui.py`:

```bash
yt-dlp --no-playlist --newline --progress \
  --progress-template "download:%(progress._percent_str)s" \
  --retries 10 --fragment-retries 10 --extractor-retries 5 \
  --socket-timeout 30 --concurrent-fragments 4 \
  -f <định dạng> -x --audio-format mp3 --audio-quality 0 \
  -o "<tmp>/%(title).120B.%(ext)s" "<link>"
```

**Định dạng chọn theo tên miền** — đây là chi tiết quan trọng nhất:

| nguồn | `-f` | vì sao |
|---|---|---|
| tiktok.com | `ba/b/download` | TikTok chỉ phục vụ định dạng **đã ghép** (mỗi định dạng đều có cả hình lẫn tiếng), nên `ba` trượt và `b` mới là cái ăn — cứ để yt-dlp tự đi hết dãy |
| còn lại | `ba/b` | lấy luồng tiếng tốt nhất, không có thì lấy cả bản gộp |

**`download` KHÔNG được đứng đầu dãy** — xem mục ngay dưới, nó là bản có
watermark và rất nhiều clip không hề có nó.

### Sau khi tải

- tên file làm sạch ký tự cấm, cắt còn 100 ký tự; **trong kho để tên trần**, bản
  chép sang folder nguồn mới thêm tiền tố `music_` để `collect()` nhận ra là
  nhạc nền — nhờ vậy `music_name()` cắt tiền tố đi là ra đúng tên bài trong kho,
  và popup biết bài nào đang dùng
- bài cũ (nếu có) chuyển vào `_music_backup/`
- chạy nền theo job, UI có thanh tiến độ; `/api/job?id=…` để theo dõi

Thiếu `yt-dlp` thì `/api/init` trả `ytdlp: false`, nút **Tách MP3** tự khoá và
ghi chú đổi thành "chỉ chọn được file có sẵn". Phần chọn nhạc trong kho vẫn chạy
bình thường.

### Kho nhạc — popup có nghe thử

Nút **Hoặc chọn nhạc trong kho…** mở thẳng danh sách `MUSICDIR`, không mở trình
duyệt file nữa: nhạc nền bao giờ cũng lấy từ kho, bắt đi tìm lại đường dẫn mỗi
lần là thừa. Nút **Duyệt máy…** ở chân popup vẫn còn cho trường hợp lấy một file
nằm chỗ khác.

Mỗi dòng có nút ▶ nghe thử, độ dài bài, và nhãn **đang dùng** cho bài của folder
hiện tại (so `curInfo.music_name` với tên trong kho). Bấm thân dòng là chọn bài,
bấm ▶ thì `stopPropagation()` để không chọn nhầm.

Bốn chỗ phải để ý:

- **Nghe thử bằng đối tượng `Audio` rời, không phải thẻ `<audio>` trong popup.**
  Cùng lý do với thẻ `mplay` của bàn dựng: popup bị vẽ lại hay đóng lại là thẻ
  đó biến mất giữa chừng. Đối tượng rời thì `mlStop()` tắt được ở bất cứ đâu — và
  `closeModal()` **phải** gọi nó, không thì đóng popup xong bài vẫn kêu mà không
  còn nút nào để dừng.
- **Nhãn "đang dùng" phải là thẻ riêng, không được là `::after` của `.nm`.** `.nm`
  cắt chữ bằng `text-overflow`, mà tên bài tải từ TikTok thì dài — nhãn nằm trong
  đó bị cắt mất sạch (đã đo: không thấy nhãn đâu dù `curInfo.music_name` khớp).
- **Độ dài bài không đo ở `/api/init`.** `music_library_full()` (ffprobe từng
  file, có cache theo `(đường dẫn, mtime, cỡ)`) chỉ chạy ở `/api/music-lib`, tức
  lúc mở popup. Nhét vào init thì kho vài chục bài là cả trang chờ ffprobe.
- **Kho sắp theo mtime giảm dần**, bài vừa tách nằm trên cùng — đó là bài đang
  đi tìm.

### Kéo thả file từ Finder

Thả vào bất cứ đâu trong panel Bàn dựng. Track dưới con trỏ sáng lên (`.dropok`)
để biết trước file rơi vào đâu.

| file | vào layer |
|---|---|
| tiếng | Nhạc |
| video | Nguồn |
| ảnh | **B-roll** nếu thả đúng trên track B-roll, còn lại là Nguồn |

Đuôi file lấy từ `/api/init → exts`, mà `exts` đọc thẳng `ENGINE.IMG_EXT /
VID_EXT / AUD_EXT` — không chép tay danh sách sang JS, để hai bên không lệch.

**Trình duyệt không cho biết đường dẫn thật của file được kéo** (chặn vì bảo
mật), nên không dùng lại được `/api/add` (nhận đường dẫn): phải đẩy thẳng byte
lên `POST /api/upload?folder=…&name=…&to=src|broll|music`.

Hai chỗ dễ sai ở endpoint này:

- **Đọc body theo từng khúc 1 MB** (`_spool`), không `rfile.read(n)` một phát —
  video vài trăm MB thì server phình ra đúng bấy nhiêu RAM.
- **Lỗi validate vẫn phải nuốt hết body** (`_drain`) trước khi trả lời. Bỏ dở
  không đọc thì kết nối keep-alive lệch khung, request tiếp theo của trang đọc
  phải byte của file này.

Tên file vẫn qua `safe_src_stem()` như đường tải từ link, vì cùng một cái bẫy
`_tiktok`. Nhạc thay bài thì bài cũ vào `_music_backup/`.

Thả trượt ra ngoài panel thì trình duyệt mở file đó thay cả trang — chặn bằng
`dragover`/`drop` `preventDefault()` ở mức `document`.

### Dán ảnh từ web thẳng vào timeline — Ctrl/⌘ + V

Chép một tấm ảnh trên web rồi dán thẳng vào bàn dựng. **Chép ảnh không cho ra
một thứ mà cho ra bốn thứ khác hẳn nhau**, tuỳ trình duyệt và tuỳ trang — phải
lo đủ cả bốn:

| clipboard chứa gì | gặp ở đâu | đi đường nào |
|---|---|---|
| một file ảnh thật trong `dt.files` | Chrome "Copy Image" | `POST /api/upload` — đúng đường của kéo thả từ Finder |
| file **chỉ có ở `dt.items`**, `dt.files` rỗng | Safari, Firefox | như trên, sau khi nhặt bằng `getAsFile()` |
| một dòng URL ở `text/plain` | "Copy Image Address" | `POST /api/paste-url`, **server tải hộ** |
| **chỉ có `text/html`** kiểu `<img src="…">` | rất nhiều trang, và chép cả vùng chọn | moi `src`/`srcset` ra rồi đi tiếp như dòng trên |

**Kiểu thứ tư là kiểu hay gặp nhất của "chép ảnh trực tiếp từ website khác", và
nó từng rơi thẳng vào hư không.** Bộ đọc cũ nhìn `dt.files` rồi nhìn
`text/plain`; cả hai đều trượt nên handler `return` **im lặng** — bấm Ctrl+V mà
không có gì xảy ra, cũng không một dòng lỗi nào để lần. Vì vậy giờ: hễ đã nhận
ra clipboard **có** ảnh thì mọi nhánh hỏng đều phải `toast()`, kể cả nhánh chưa
mở project.

Hai chỗ nữa cùng gốc một lỗi — **thứ trình duyệt đưa ra không phải thứ engine
nhận**:

- **`image/tiff` (Safari) và `image/gif` không nằm trong `IMG_EXT`.** Đẩy thẳng
  lên là server trả "khong phai anh hay video". `toPngFile()` vẽ lại bằng canvas
  ra PNG trước khi gửi.
- **Đuôi file phải suy từ MIME, đừng tin tên file.** `image.jfif` (type
  `image/jpeg`) mà giữ nguyên đuôi là rơi đúng cái bẫy trên.
- **`data:image/...` nhúng thẳng trong HTML** thì không có gì cho server tải —
  `fetch()` ngay tại trình duyệt rồi đi đường upload.

Và web UI **có gửi `referer`** (gốc miền của chính tấm ảnh) cho
`/api/paste-url`. Endpoint nhận khoá này từ đầu nhưng phía JS bỏ trống, nên báo
nào chặn hotlink là 403 — cùng miền thì bộ lọc nào cũng cho qua.

Tải ở server chứ không ở trình duyệt vì hai lẽ: nhiều báo chặn hotlink theo
`Referer`, và `fetch` từ trang `127.0.0.1` sang miền khác thì CORS chặn đọc nội
dung. `paste_url()` đi lại **đúng bộ đọc ảnh của `article.py`** (`_open` →
`is_heif`/`to_jpeg` → `from_gif` → `ext_of`): hai cái bẫy AVIF và GIF động đã
làm hỏng cả bản render một lần rồi, xem mục "Lọc ảnh" ở trên.

Rơi vào layer nào: đang chọn clip B-roll, hoặc con trỏ đang ở trên track B-roll
thì vào **B-roll**; còn lại là một cảnh mới nối vào cuối **Cảnh chính** — đúng
luật của `dropTarget()` cho file kéo từ Finder.

Bốn chỗ phải để ý:

- **`e.target` của sự kiện `paste` có thể là chính `document`**, mà `document`
  không có `closest()`. Gọi thẳng `t.closest(...)` là ném `TypeError` và cả
  handler chết — hỏi `t.closest &&` trước.
- **`text/plain` chỉ nhận khi CẢ đoạn chữ là một link** (`IMG_URL_RE`). Moi link
  đầu tiên trong một đoạn văn ra rồi tải là dán một câu chữ cũng đẻ ra cảnh mới.
  Không có link thì mới đọc tới `text/html`.
- **Đang gõ trong ô nhập thì không cướp Ctrl+V**: handler thoát ngay khi tiêu
  điểm nằm trong `input`/`textarea`/`contenteditable`, hoặc khi có popup mở.
- **Ảnh dán từ clipboard gần như luôn tên `image.png`.** Đặt lại tên theo mốc
  giờ (`paste-MMDDHHMMSS.png`), không thì folder đẻ ra `image_1`, `image_1_1`…
  Tên vẫn qua `safe_src_stem()` như mọi đường nạp file khác.

`place_file()` được tách khỏi `save_upload()` để cả ba đường (kéo thả, dán ảnh,
dán link) dùng chung một quy ước đặt tên, một chỗ backup và một kiểu giá trị trả
về cho trang web.

### Tải video từ link vào layer Nguồn

Bấm nhãn **Nguồn** ra popup `pickSrc()` — hai đường trong một cửa: dán link
(`POST /api/src-url` → `video_from_url()`), hoặc chọn file có sẵn. Cùng một đường với nhạc nhưng giữ cả hình:

| nguồn | `-f` |
|---|---|
| tiktok.com | `b[acodec!=none]/bv*+ba/b` — bản sạch, **không** watermark |
| còn lại | `bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b`, kèm `--merge-output-format mp4` |

#### `download` là bản CÓ WATERMARK, và một dòng làm hỏng hai việc cùng lúc

Cả hai hàm từng để `-f download` đứng một mình cho TikTok, với lý do "bản khác
nhiều khi thiếu tiếng". Nó hỏng theo hai hướng ngược nhau:

- **Tải được thì dính watermark.** `download` chính là bản TikTok phát cho nút
  "Lưu video": logo TikTok nhảy qua nhảy lại cộng tên tài khoản đốt thẳng giữa
  khung. Không có bộ lọc nào gỡ ra được sau khi đã tải.
- **Phần lớn thì không tải được gì.** Định dạng đó chỉ tồn tại khi người đăng
  bật cho tải, mà rất nhiều clip tắt hẳn. `-f download` đứng một mình thì
  **không có dãy lui nào**, yt-dlp chết ngay ở bước chọn định dạng
  (`Requested format is not available`) và người dùng chỉ thấy `yt-dlp thoát
  với mã 1`.

Đo trên `tiktok.com/@samdiriviu/video/7477241209241472263`: `--list-formats` ra
**6 định dạng, không cái nào là `download`** — h264 540p ×2, bytevc1 540p ×2,
bytevc1 720p ×2, và **cả 6 đều có AAC**.

Lý do cũ vẫn giữ, nhưng chuyển thành **chốt chặn** thay vì lựa chọn đầu: tải
bản sạch trước, đo bằng `ENGINE.has_audio()`, chỉ clip nào thật sự câm tiếng
mới lui về `download`. Đổi lại: trường hợp thường ra file sạch, trường hợp hiếm
vẫn có tiếng.

Đo sau khi vá, qua đúng đường web UI (`/api/src-url`): ra `bytevc1_720p`,
720×1280, **hevc + aac 2 kênh**, 60,045s, và trích frame ở giây 30 thì **không
còn watermark lẫn tên tài khoản**. Đường nhạc cùng link ra mp3 44,1 kHz stereo
60,07s. Link YouTube không đổi gì.

**Câu lỗi phải giữ nguyên văn của yt-dlp.** `ytdlp_fetch()` bắt lấy dòng
`ERROR:` và `ytdlp_err()` trả chính nó; `yt-dlp thoát với mã 1` một mình không
nói được gì — chính nó là thứ người dùng nhìn thấy suốt lần lỗi này, mà đọc câu
đó thì không đoán ra nguyên nhân. Bộ cờ chung nằm ở `YTDLP_FLAGS` và vòng đọc
output ở `ytdlp_once()`, vì đường video còn phải chạy **lần hai** cho chốt chặn
trên (và đường YouTube tới **năm** lần, xem mục dưới) — chép tay bộ cờ thành
nhiều bản thì sửa một bản là quên những bản kia.

#### YouTube trả 403 cho MỘT SỐ video — đẩy lui qua client khác

Triệu chứng: dán một link YouTube vào popup **Thêm cảnh chính** ra
`unable to download video data: HTTP Error 403: Forbidden`, trong khi link
YouTube khác dán ngay sau đó lại tải bình thường. Không phải link hỏng, cũng
không phải máy thiếu yt-dlp — `--list-formats` trên đúng link đó vẫn liệt kê
đủ 21 định dạng.

Gốc: client mặc định của yt-dlp (`android_vr`) bóc được **danh sách** định
dạng nhưng URL luồng nó trả về bị YouTube từ chối ở một số video. Chạy lại
đúng link đó bằng client khác thì tải được ngay. Đo trên cùng một bản yt-dlp
(2026.07.04) trong cùng một phút:

| client | kết quả trên `qa2UcyWUkbk` |
|---|---|
| `android_vr` (mặc định) | **403** |
| `web_embedded` | **397+140** — 480p av01 + m4a, ghép mp4 ✓ |
| `mweb` | chỉ còn định dạng 18 (360p đã ghép) |
| `android` | SABR nên cũng về 18 |
| `tv` | `The page needs to be reloaded` |
| `ios` / `web_safari` | đòi PO Token / chỉ còn ảnh |

Vì vậy `YT_CLIENTS` xếp `web_embedded` đứng đầu — nó là client duy nhất giữ
được chất lượng, ba cái sau chỉ là dây lui.

Bốn chỗ phải để ý:

- **KHÔNG gộp thành một lần gọi `player_client=default,web_embedded,mweb`.**
  Đã thử: yt-dlp gộp định dạng của cả ba rồi khử trùng, nên nó **vẫn** chọn
  đúng URL của client mặc định và 403 y hệt. Phải chạy **lại**, mỗi lần một
  client.

- **Dọn thư mục tạm trước mỗi lần thử lại.** Lần 403 vừa rồi có thể đã tải
  xong nhánh hình rồi mới chết ở nhánh tiếng, để lại `<tên>.f397.mp4` — một
  file video **câm tiếng** mà lại sắp **trước** `<tên>.mp4` của lần chạy sau
  (`f` < `m`), nên `video_from_url()` sẽ nhặt đúng nó.

- **Chỉ thử lại với lỗi CÓ THỂ do client** (`YT_RETRY_RE`: 403, `unable to
  download`, `format is not available`, `needs to be reloaded`, PO token,
  SABR). Video riêng tư / đã xoá thì thử lại bao nhiêu lần cũng thế mà người
  dùng ngồi đợi bốn lượt vô ích — cùng bài học với bậc thang `media_cands()`.
  Đo được: link ID sai chạy đúng **1** lượt rồi báo lỗi.

- **Lỗi báo ra là lỗi của lượt CHẠY ĐẦU**, không phải của bản dự phòng cuối
  cùng — lỗi của bản dự phòng không giúp đoán nguyên nhân.

`ytdlp_once()` là phần chạy một lượt tách ra từ `ytdlp_fetch()` cũ; cả đường
**nhạc** lẫn đường **video** đều đi qua `ytdlp_fetch()` nên vá một chỗ là cả
hai cùng được. Đo đầu-cuối qua chính web UI trên link đã hỏng: `/api/src-url`
ra mp4 479,9s **av1 + aac**, `/api/music-url` ra mp3 479,84s.

**`safe_src_stem()` là phần không được bỏ.** Tên file tải về phải qua nó, vì hai
cái bẫy trong `collect()`:

- `"_tiktok"` trong tên khiến `collect()` tưởng đó là bản render của chính tool
  rồi **bỏ qua hẳn** — mà tiêu đề video TikTok dính chuỗi đó là chuyện thường
  ngày. Đổi thành `-tiktok`.
- tiền tố `hook`/`nguon`/`bg`/`voice`/`music` xếp file sang layer khác. Thêm
  tiền tố `src-`.

Tải xong thì `appendSrc()` nạp lại danh sách file + độ dài rồi **nối cảnh mới
vào cuối** timeline, không nạp lại cả folder — nạp lại là mất chỗ đặt của mấy
layer kia. Hàm này dùng chung với đường "thêm file có sẵn".

---

## Nhập cả một bài báo từ link — files/article.py

Nút **Từ bài báo…** ở đầu thanh công cụ bàn dựng. Một link cho ra **bốn** thứ
cùng lúc, nên nó không thuộc nhãn track nào cả:

| lấy được | đổ vào |
|---|---|
| ảnh **và video** trong bài | các cảnh mới ở cuối track Cảnh chính |
| tiêu đề | chữ trên ảnh hook (`applyHook`) |
| tên báo | vạch `Theo: …` (`applyNguon`, ghi thẳng `nguon.png`) |
| thân bài | `[VOICE_CONTENT]` của `content_data.txt` → popup Giọng đã điền sẵn |

### Mở đầu một bài: nút Tạo project + ô link trên thanh nav

Hai thứ nằm ở góc phải hàng **Thư mục**, dùng được ngay lúc chưa chọn folder nào:

| thao tác | việc |
|---|---|
| **+ Tạo project** | tạo folder rỗng ngoài **Desktop** rồi mở luôn — bàn dựng trắng |
| dán link vào ô rồi **Enter** / **Lấy bài** | đọc bài, tạo project theo tên bài, mở popup đã điền sẵn |

**Folder mới đặt thẳng ra Desktop**, không phải thư mục đang mở: mở web UI lên
là bấm được ngay, không phải đi tìm chỗ đặt trước. Máy không có `~/Desktop` thì
rơi về thư mục mở đầu (`--start`).

Tên folder lấy từ **tiêu đề bài** đã bỏ dấu (`ART.slugify`) — bấm nút tay thì
không có bài nên đặt `tin-<MMDD-HHMM>`. Trùng tên thì thêm `-1`, `-2`.

**Ô link đọc bài TRƯỚC rồi mới tạo folder**, không phải ngược lại: tên bài chính
là tên folder, chưa đọc thì chưa biết đặt tên gì. Đọc hỏng thì không có folder
rác nào sinh ra.

### Xoá project ở Home — vào Thùng rác, không xoá hẳn

Rê chuột lên một thẻ project là hiện nút 🗑 ở góc phải. Bấm là hỏi lại (kèm tên
project và số cảnh), đồng ý thì `/api/project-delete` → `trash_dir()` chuyển
**cả folder trên Desktop** vào `~/.Trash`.

Bốn chỗ phải để ý:

- **Không `rmtree`.** Trong folder đó là cả ngày làm việc — ảnh tải về, giọng
  đọc mất mấy phút GPU, bản render. Một cú bấm nhầm không được phép là không lấy
  lại được. Máy không có `~/.Trash` (không phải macOS) mới xoá hẳn.
- **Nút xoá KHÔNG được nằm trong `.homecard`.** Thẻ đó là một `<button>`, mà
  `<button>` lồng trong `<button>` thì trình duyệt tự tách ra — nút con nhảy hẳn
  ra ngoài thẻ. Vì vậy có thêm lớp bọc `.homeitem` và nút xoá chồng lên góc.
- **Chỉ folder con TRỰC TIẾP của Desktop và có mã project hợp lệ.** Cùng bộ kiểm
  với `/api/project-open`; thiếu nó thì một `name` kiểu `../..` xoá được thứ
  khác.
- **Public route không xoá được** (`is_public()` → 403), y như `/api/projects`.

**Và folder chỉ ra đời lúc bấm "Áp dụng", do chính JOB tạo** — không phải lúc mở
popup. `navFetch()` chỉ *ghi nhớ* tên dự kiến rồi truyền vào `openArticle(art,
pendName)`; `aok.onclick` gửi `{project: <tên>}` thay cho `{folder: cur}`, và
`/api/article-import` gọi `new_project()` ngay tại đó.

Đổi như vậy vì hai chuyện, cả hai đều để lại rác trên Desktop:

- Mở popup xem rồi **đóng lại không nhập** — trước đây folder đã được tạo từ
  trước, đóng popup là nó nằm lại, rỗng, mà người dùng không hề biết nó tồn tại.
- **Bấm Huỷ giữa chừng** — muốn xoá thì phải biết folder nào là của job. Để job
  tự tạo thì nó biết, và cờ `made` trong job nói rõ điều đó.

### Huỷ một job nhập bài thì dọn những gì — `don_job()`

Hai đường, tuỳ folder là của ai:

| folder | huỷ / lỗi thì làm gì |
|---|---|
| **do job tạo** (`made`) | `shutil.rmtree` cả folder |
| **có sẵn của người dùng** | chỉ xoá đúng những file job vừa tải (`job["saved"]`) |

Ba chi tiết không được bỏ:

- **Tải từng ảnh một**, không gọi `download_images()` cho cả danh sách: bấm Huỷ
  giữa chừng phải dừng ngay chứ không đợi tải hết 12 tấm. Vì vậy
  `download_images()` có tham số `start` — không thì tấm nào cũng đánh số `-01`
  rồi `free_path()` đẻ ra `-01_1`, `-01_2`…
- **Kiểm `cancel` một lần nữa TRƯỚC khi ghi `content_data.txt`.** Huỷ ở đó thì
  file của folder có sẵn còn nguyên, không bị đè một phần. Đã đo: huỷ giữa chừng
  trên folder có sẵn → `content_data.txt` do người dùng viết vẫn nguyên văn, 4
  ảnh tải dở bị vứt, `ghi-chú.txt` không bị đụng.
- **Xoá cả folder chứ không xoá từng file** khi `made`: còn `content_data.txt`
  hay `_article_backup/` là `rmdir()` thất bại, folder rỗng vẫn nằm lại Desktop.

Huỷ giữa lúc đọc giọng **không** ném `Cancelled` mà ném `RuntimeError` của
`run_tts` (`proc.terminate()` → mã thoát khác 0). Nên chỗ bắt lỗi phải hỏi
`job["cancel"]` trước — `fail()` làm đúng việc đó cho cả ba job tải/đọc, không
thì bấm Huỷ xong UI hiện "tải thất bại".

**Folder đang mở mà đã có bài thì hỏi lại** — có ảnh, giọng, hook hay lời đọc
rồi mà dán link mới vào là hiện hộp xác nhận: đồng ý thì nhập đè lên folder đó,
Huỷ thì tạo project mới cho bài này. Không hỏi thì một cú dán nhầm là bài mới
chồng lên công đang làm dở.

Popup mở ra từ ô nav **bỏ qua bước "Đọc bài"** (`openArticle(pre)` nhận bài đã
đọc sẵn) — vẫn là đúng popup đó, vẫn xem lại và bỏ tích ảnh được, chỉ khác là
không bắt đọc lại lần hai.

Nút **Từ bài báo…** dưới timeline vẫn còn, dùng khi đã ở sẵn trong một folder và
chỉ muốn thêm bài vào đó.

Toàn bộ phần đọc bài nằm ở `files/article.py`, **chỉ dùng thư viện chuẩn**
(`urllib` + `html.parser`) — không bs4, không newspaper3k, và quan trọng nhất là
**không Pillow**, để chạy được bằng chính interpreter đang chạy `webui.py`
(3.14, không có gói ngoài nào). Chạy độc lập được:

```bash
python3 files/article.py "<link>"                  # chỉ đọc, in ra màn hình
python3 files/article.py "<link>" --json           # in JSON
python3 files/article.py "<link>" --out "<folder>" # tải ảnh + ghi content_data.txt
python3 files/article.py "<link>" --out "<folder>" --videos   # tải cả video
```

### Hai bước, không gộp một

`POST /api/article-fetch` đọc bài (đồng bộ, ~2–3s) → popup hiện tiêu đề, tên
nguồn, **lưới ảnh có tích chọn** và ô lời đọc để sửa. `POST /api/article-import`
mới tải ảnh (chạy theo job, có thanh tiến độ).

Không gộp một bước vì **bộ lọc nào cũng còn sót ảnh minh hoạ của tin liên quan**,
và lời đọc thì bao giờ cũng phải sửa tay trước khi đưa vào TTS. Người dùng bỏ
tích một ô nhanh hơn xoá một file đã nằm trong folder.

### Chuyển động của cảnh nhập từ bài báo — luật riêng

Cảnh nhập từ link **không** dùng bộ tự chọn của engine (`pick_motion()`) mà đi
theo `artMotions(from)` bên web UI:

| cảnh | lấy chuyển động gì |
|---|---|
| **cảnh mở đầu** (chỉ khi bàn dựng còn trắng) | random giữa `pan_lr` và `pan_rl` |
| **mọi cảnh sau** | random mọi kiểu **trừ** `still`, `pan_lr`, `pan_rl` |

Để cảnh đầu là một cú lia ngang kéo người xem vào bài, cảnh ngay sau không bị
trùng với nó, và không cảnh nào đứng im.

Gọi ở hai chỗ, phủ hết hai đường nhập bài (nút **Từ bài báo…** và ô link trên
thanh nav — cả hai cùng đi qua một handler `$('aok').onclick`):

| tình huống | gọi |
|---|---|
| bàn dựng còn trắng | `loadPlan(true)` rồi `artMotions(0)` |
| đã có cảnh, chỉ nối thêm | `appendSrc(names)` rồi `artMotions(PLAN.length - names.length)` |

Ba chỗ phải để ý:

- **Vẫn lọc qua `MENUS[src]`, nhưng vì CHẤT LƯỢNG chứ không phải vì an toàn.**
  `motion_menu()` bên engine chỉ liệt kê lia ngang khi ảnh không phải phóng
  quá `MAX_UPSCALE`; ảnh dọc thì lia ngang cắt mất gần hết bề cao nên không
  nằm trong menu. Ảnh mở đầu là ảnh dọc thì rơi về đúng luật của cảnh sau.
  Đây là **giá trị ban đầu** máy tự đặt lúc nhập bài — người dùng vẫn chọn
  được mọi kiểu, xem mục "Bốn kiểu lia" bên dưới.

#### Luật "cảnh đầu lia ngang" là GIÁ TRỊ BAN ĐẦU, không phải bất biến

Đây là chỗ đã cắn hai lần, lần sau nặng hơn lần trước, và cả hai đều cùng một
gốc: một luật của **lúc nhập bài** bị đem đặt vào `redraw()` — nơi chạy sau
**mọi** thao tác.

- **Lần 1:** `enforceFirstSceneMotion()` ép cảnh 1 về lia ngang **vô điều
  kiện**. Người dùng đổi chuyển động cảnh đầu bằng tay là bị ghi đè ngay.
- **Lần 2 (bản "đã vá"):** đổi thành *chỉ sửa khi chuyển động đang sai* —
  nhưng "sai" lại được định nghĩa là **không phải `pan_lr`/`pan_rl`**:

  ```js
  const p = firstPan(s.src);
  if (p) { if (!PAN_H.includes(s.motion)) s.motion = p; return; }
  ```

  Nên với ảnh **ngang** (ảnh tin tức gần như luôn ngang) thì `p` khác null và
  mọi kiểu khác lia ngang đều bị bật lại. Ô "Chuyển động" của cảnh 1 liệt kê
  đủ 10 kiểu nhưng **chỉ 2 kiểu bấm được**: chọn xong là nó nhảy về `pan_lr`
  ngay trong `redraw()` cùng nhịp.

- **Lần 3:** bản vá của lần 2 bỏ được chuyện ép lia ngang, nhưng vẫn kẹp
  `motion` vào `MENUS[src]`. Mà `MENUS` là bảng "kiểu nào **hợp** với ảnh này",
  không phải "kiểu nào **chạy được**" — với ảnh dọc thì cả bốn kiểu lia đều
  không có trong menu, nên chọn kiểu nào trong số đó cũng bị bật ngược lại
  ngay trong cùng một nhịp `redraw()`. Đúng cái người dùng gọi là *"khoanh đỏ,
  không dùng được bất kỳ trường hợp nào, quá vô dụng"*.

Luật đúng: hàm chạy trong `redraw()` **chỉ được bảo đảm tính HỢP LỆ**, không
được ép kiểu nào và không được lấy sở thích làm ràng buộc. Sau khi `pan_chain()`
chạy được với mọi tỷ lệ (xem "Bốn kiểu lia" bên dưới), ràng buộc kỹ thuật chỉ
còn **một**: `motion` phải là một khoá engine biết. `fixMotions()` giờ chỉ kiểm
đúng chừng đó, và kiểm **mọi** cảnh chứ không riêng cảnh 1.

Còn "cảnh mở đầu là một cú lia ngang" vẫn nguyên vẹn — nó ở đúng chỗ của nó,
trong `artMotions()`, nơi **đặt giá trị ban đầu** lúc nhập bài.

**Kém nét thì phải nói ra.** `ispmo.onchange` so lại giá trị sau `redraw()`;
đổi thì `toast()` nói rõ (giờ chỉ còn là lưới chắn cho khoá lạ). Chọn một kiểu
mang dấu `⚠` — tức không có trong `MENUS[src]` — thì báo trước là ảnh sẽ phải
phóng to nên hơi kém nét, nhưng **vẫn chạy đúng kiểu vừa chọn**.

- **`MENUS` phải được nạp lại TRƯỚC khi gọi.** Cả `loadPlan()` lẫn
  `appendSrc()` đều xin lại `/api/plan` và gán `MENUS` trong chính hàm đó.
  Gọi `artMotions()` khi `MENUS` còn cũ thì `MENUS[s.src]` là `undefined`, rơi
  về `['still']`, và **mọi cảnh mới đều đứng im** — đúng thứ luật này sinh ra
  để tránh.

- **Nối thêm thì `from` phải bỏ qua cảnh cũ.** Truyền `0` là viết đè chuyển
  động của những cảnh người dùng đã tự chọn từ trước.

Đã đo trên 400 lần chạy với ảnh 16:9: cảnh đầu ra `pan_lr` 212 / `pan_rl` 188,
các cảnh sau chia đều 5 kiểu còn lại, không lần nào ra `still` hay lia ngang.

### Tìm thân bài: chấm điểm mật độ chữ

Không có cây DOM (HTMLParser không tự đóng thẻ, mà báo Việt dán `<p>` không đóng
là chuyện thường). `Grab` giữ một stack tự tha thứ: gặp thẻ đóng thì lùi đến thẻ
mở trùng tên gần nhất, không thấy thì bỏ qua.

`pick_body()` cộng số ký tự của mọi đoạn chữ cho từng tổ tiên, rồi lấy tổ tiên
**sâu nhất** còn giữ ≥85% điểm cao nhất. Lấy thẳng điểm cao nhất thì bao giờ
cũng ra `<body>`; đi sâu thêm một chút mới ra đúng khối thân bài mà chưa cắt mất
đoạn cuối.

`ld+json` (`articleBody`) được đọc song song và **thắng** nếu dài hơn 1.2 lần —
nhiều báo cho sẵn nguyên văn ở đó, chuẩn hơn mọi phỏng đoán.

### Bộ đọc HTML: `_skip` phải bám stack, không phải biến đếm

Hai lỗi từng làm **mất trắng cả bài** ở một số báo, cả hai đều ở chỗ đánh dấu
"đang ở trong thẻ không chứa chữ":

- **`suckhoedoisong.vn` không có `</head>`.** Đếm bằng biến thì `_skip` lên 1 rồi
  ở đó tới hết trang → 597 KB HTML ra **0 đoạn chữ**. Giờ `SKIP_TAGS` đếm bằng
  **stack**, và gặp `<body>` là `_unwind(0)` đóng hết thẻ treo — đúng như trình
  duyệt làm.
- **`baotintuc.vn` bọc cả `<body>` trong một `<form>`** (ASP.NET WebForms), mà
  `form` từng nằm trong `SKIP_TAGS` → cũng 0 đoạn. Đã bỏ `form` khỏi danh sách.

`RAW_TAGS` (`script`, `style`) vẫn đếm bằng biến — HTMLParser đọc chúng ở chế độ
CDATA nên thẻ đóng bao giờ cũng về đúng.

### `JUNK` khớp chuỗi con, và nó cắn bốn lần

`JUNK` là danh sách **chuỗi con** của class/id. Bốn lần đã sụp:

- **`layout-no-sidebar` chứa `sidebar`.** Znews đặt class đó cho chính thẻ
  `<body>` → mọi đoạn của trang đều "rác". `NEG_RE` xoá các cụm phủ định
  (`no-`, `not-`, `khong-`) trước khi so, và `junky()` **không bao giờ** coi
  `<html>`/`<body>` là rác.
- **`sidebar-1` là tên cột CHÍNH của VnExpress.** Cả bài bị coi là rác.
- **`article__header` của Tiền Phong chính là ô chứa sapo**, mà `JUNK` có
  `header`. Đã bỏ `header` trần, thay bằng `site-header`/`page-header`/
  `main-header`/`top-header`/`masthead`. `footer` và `nav` thì **giữ** — bỏ đi
  là masthead với giấy phép xuất bản tràn vào lời đọc (đo trên Tuổi Trẻ,
  Báo Chính phủ, Tin Tức, Nhân Dân).

Và khi bộ lọc quét sạch thì **buông từng bước, không buông một phát**. Trước đây
`if not good: good = g.blocks` — mất luôn cả lọc chú thích ảnh lẫn lọc tin liên
quan. Giờ bước 2 chỉ bỏ lọc theo class, vẫn giữ caption + teaser + embedded.

**Lần thứ tư cắn ở đường ẢNH, sau khi đường chữ đã vá xong.** Vòng lọc ảnh
trong `fetch_article()` soi `junky()` trên **cả** đường tổ tiên, tính từ
`<html>` xuống — mà `sidebar-1` của VnExpress nằm **trên** `root`, nên mọi ảnh
trong bài đều chết, bài chỉ còn đúng tấm `og:image`. Đường chữ không dính vì
`pick_body()` có bước buông bộ lọc, còn vòng ảnh thì không có đường lui nào.

Luật: **chỉ soi đoạn đường nằm TRONG `root`** (`path[path.index(root):]`). Thẻ
bao ngoài `root` là khung trang, tên class của nó không nói được gì về tấm ảnh;
class rác nằm **bên trong** thân bài (hộp tin liên quan) thì vẫn bắt được như
cũ. Đo trên 21 bài của 7 đầu báo: chỉ VnExpress đổi (1 → 5 và 1 → 3 ảnh), không
báo nào mất ảnh, không báo nào lọt thêm rác.

Cùng chỗ đó còn một lỗi nhỏ: **`<source srcset>` và `<img>` là hai lần đẩy của
cùng một tấm ảnh**, mà bản `<source>` vào trước và không bao giờ có `alt`. Chú
thích là thứ duy nhất nói cho người dùng biết tấm ảnh chụp gì (nó là `title=`
của ô ảnh trong popup), nên `push()` gặp URL trùng thì giữ bản đã nhận và
**điền nốt `alt` còn trống** thay vì bỏ qua thẳng.

### Lọc rác theo từng dòng — `strip_junk()`

Chạy sau khi đã ghép chữ, cho **cả** đường thân bài lẫn đường `ld+json` (đường
sau là chuỗi thô, không qua được bộ lọc theo cấu trúc):

| bắt gì | vì sao |
|---|---|
| `DROP_LINE` | đầu ô tin liên quan ("Tin liên quan", "Cùng chuyên mục"), lời mời đăng ký, ô "Tuổi Trẻ Sao". Vứt **cả dòng** chứ không cắt tới cuối — Eva nhét ô đó vào **giữa** bài |
| `HASH_LINE` | dòng chỉ gồm hashtag |
| `DATE_LINE` | "08/08/2026 21:11 GMT+7". Phải vứt **trước** khi gọt dấu toà soạn: ở VTV nó là đoạn đầu, đẩy dòng "VTV.vn - …" thật xuống đoạn hai |
| `STAMP` | dấu toà soạn đầu bài: `(Chinhphu.vn) -`, `VTV.vn -`, `TPO -`, `(Dân trí) -`. Chỉ gọt ở **đoạn đầu**, và chỉ khi cái dấu là tên miền có dấu chấm hoặc mã toà soạn đã biết — không thì "PSG - Aston Villa" cũng bị cắt |
| `URL_RE` | địa chỉ web và email. Dòng ngắn (≤ `URL_LINE_MAX` = 160) mà có URL thì vứt cả dòng (lời mời bấm link); dòng dài thì chỉ xoá URL, giữ chữ |
| `BYLINE` | chữ ký cuối bài: "PV", "TTO", "HOÀI THU", "Thanh Quý (theo Telegraph)". Đòi **mọi chữ** viết hoa nên tiểu mục thật ("Gắn đào tạo với yêu cầu thực tế") không dính |

**`CUT_FROM` cắt tới cuối bài — dùng phải dè.** Thêm "hướng dẫn tắt chặn quảng
cáo" vào đó làm 24h.com.vn tụt về 0 ký tự, vì báo đó để lời cảnh báo adblock ở
**đầu** bài. Chỉ để vào `CUT_FROM` những chuỗi chắc chắn nằm cuối bài.

### Sapo nằm NGOÀI khối thân bài

Lọc sạch tin liên quan xong thì `root` đi sâu đúng vào thân bài, và sapo (thẻ
`div` anh em, không phải con) rơi ra ngoài. Mà sapo là câu tóm tắt hay nhất để
mở đầu lời đọc. `sapo_blocks()` nhặt lại, với ba điều kiện — thiếu cái nào cũng
dính nhầm, đã đo trên bài thật:

- **ngoài `root`** — trong root thì đã có rồi
- **thẻ chứa nó giữ ≤ 2 đoạn**: VietnamPlus có `div.story__summary` là bản rút
  gọn của **cả bài** (31 đoạn, 5,7k ký tự), khớp chữ "summary" nhưng không phải sapo
- **đoạn ngắn (≤ `SAPO_MAX` = 600)**: VnEconomy đặt class `text-description` cho
  **đoạn văn thường**, cả bảy đoạn thân bài đều khớp chữ "description"

### Ba đầu báo từng không tải nổi

- **`laodong.vn`** trả về 177 byte JS đặt cookie rồi reload. `_open()` nhận ra
  trang quá ngắn có `document.cookie=`, đặt cookie rồi xin lại một lần. **Phải
  giải nén gzip trước khi tìm** — tìm trên byte còn nén thì không bao giờ khớp
  mà cũng không báo lỗi.
- **`vov.vn`** chặn đúng UA của Chrome (403) nhưng cho `curl` qua. Bị 403/429
  thì hỏi lại bằng `UA_FALLBACK`.
- **`cand.com.vn` đã dời sang `cand.vn`** — `BRAND` phải có cả hai. `nld.com.vn`
  và `plo.vn` giờ chuyển hướng về `tuoitre.vn`; tra `BRAND` theo URL **sau
  redirect** nên nhãn ra "Tuổi Trẻ", đúng với thực tế sáp nhập.

### Sáu cái bẫy đã sụp và đã vá

- **Ảnh thật không nằm ở `src`.** Báo Việt gần như đều lazy-load: `src` là ảnh
  1×1 hoặc base64, ảnh thật ở `data-src` / `data-original` / `srcset`.
  `pick_img_src()` dò theo thứ tự đó; đọc thiếu một khoá là cả bài chỉ ra mấy
  tấm placeholder. `<picture><source srcset>` cũng phải đọc — vài trang để ảnh
  thật ở đấy còn `<img>` bên trong chỉ là dự phòng.

- **Cùng một tấm ảnh phát ra ở nhiều cỡ crop.** Tuổi Trẻ trả về đúng một file
  dưới `zoom/1200_630/`, `zoom/1200_900/`, `zoom/1200_675/`, `zoom/100_100/` —
  bốn "ảnh khác nhau" nếu so nguyên URL. `img_key()` cắt đoạn cỡ của CDN
  (`CDN_SIZE`) rồi so tên file. Tên file ngắn (`photo.jpg`) thì phải so cả đường
  dẫn, không thì gộp nhầm hai ảnh khác nhau.

- **Thumbnail "tin liên quan" lọt vào giữa thân bài.** Lọc theo class thì mỗi
  báo một kiểu (VietNamNet nhét hẳn một `<article class="ck-cms-insert-news">`
  vào giữa bài). Luật chung ăn ở mọi báo: `teaser()` — cả khối nằm gọn trong một
  `<a>` trỏ sang **đường dẫn khác**.

  Nhưng `<a>` là **tổ tiên** chỉ là một trong hai thế nằm. Thế còn lại là
  `<h3><a>tít</a></h3>` — `<a>` nằm **bên trong** thẻ chữ, và Nhân Dân, Eva,
  Soha, Dân Trí đều dùng thế này; bỏ sót là cả danh sách tin liên quan đọc thẳng
  vào video (đo được: 29 dòng rác ở một bài Nhân Dân). Vì vậy mỗi đoạn chữ mang
  thêm `link` = **tỉ lệ ký tự nằm trong `<a>`**; ≥ `LINK_RATIO` (0.9) và link
  trỏ đi nơi khác thì vứt cả đoạn. Chữ trong thân bài vẫn có link, nhưng chỉ một
  phần nhỏ của đoạn nên không chạm ngưỡng.

- **Thẻ bài khác nhúng vào giữa bài** — `embedded()`. VOV nhét
  `<article class="inner-article">` vào trong `<article class="detail">`. Nhưng
  **lồng nhau thôi thì chưa đủ**: 24h.com.vn bọc chính thân bài của nó trong hai
  lớp `<article>`, lấy lồng nhau làm luật là bài mất sạch chữ (đã đo: 8134 → 0).
  Cái phân biệt là **lượng chữ** — thẻ nhúng chỉ giữ một tít + vài dòng sapo, nên
  điều kiện là lớp trong giữ < `EMBED_RATIO` (0.2) chữ của lớp ngoài.

- **Tiêu đề bài có thể phá tên file.** `ART.slugify()` cho ra ví dụ
  `nguon-cung-nha-o-...` — đúng tiền tố của lớp phủ Nguồn, `collect()` sẽ nhặt
  nó làm vạch `Theo:` thay vì một cảnh. Vì vậy tên vẫn phải đi qua
  `safe_src_stem()` như đường tải yt-dlp.

### Video trong bài — quét và tải

Popup có một hàng riêng **"Video trong bài"** dưới lưới ảnh, tích sẵn, bỏ tích
được. Tách khỏi lưới ảnh vì video **không xem trước bằng một thẻ `<img>`**
được: có cái là trang embed, có cái là HLS.

Đường đi ba chặng, `resolve_video()` thử theo thứ tự:

| gặp gì | làm gì |
|---|---|
| URL đã là `.mp4` / `.m3u8` | tải thẳng |
| trang embed (`<iframe src>`) | tải HTML của nó rồi moi link media trong đó |
| không ra gì | bỏ qua, ghi lý do vào log |

**Chặng giữa là chặng chính với báo Việt.** VietNamNet nhúng
`embed.vietnamnet.vn/v/<id>.html`, mà **`yt-dlp` không nhận URL đó**
(`Unsupported URL`) — trong khi HTML của chính trang embed có sẵn cả link mp4
lẫn `playlist.m3u8`. Ưu tiên mp4: một request là xong, HLS phải để ffmpeg ghép
segment (`-c copy`, không mã hoá lại).

Bốn chỗ phải để ý:

- **`_vid()` KHÔNG được kiểm `self._skip` như `_img()`.** Chính thẻ `<iframe>`
  nằm trong `SKIP_TAGS` (nó không chứa chữ của bài) — mà nó lại là chỗ hay
  chứa video nhất. Bỏ qua theo `_skip` là không bao giờ thấy video nào.
- **`<source>` trong `<video>` thường không có thuộc tính `type`.** Bộ đọc cũ
  chỉ loại `<source>` khi thấy `type` chứa "video", nên nguồn video lọt vào
  danh sách **ảnh**. Giờ hỏi stack xem có đang ở trong `<video>` không
  (`_invideo()`), không phụ thuộc vào `type` nữa.
- **`IFRAME_JUNK` là bắt buộc.** Mọi trang đều có iframe của Google Tag
  Manager, quảng cáo, nút Facebook. Không lọc thì bài nào cũng "có video".
  Đã đo: 2 bài Dân Trí không video → 0, không sót cái nào.
- **Chỉ lấy iframe nằm TRONG `root`** (khối thân bài). Ngoài khối đó gần như
  luôn là video của tin liên quan.

Tải thì dùng chung bộ đếm với ảnh (`start=len(saved)`) để một bài ra dãy file
đánh số liên tục, và **tải từng cái một** để bấm Huỷ là dừng ngay — y hệt lý do
bên ảnh, mà video còn nặng hơn nhiều nên càng phải thế.

`grab_video()` nhận `on_proc` để đẩy tiến trình ffmpeg vào `job["proc"]`:
`/api/cancel` chỉ giết được thứ nằm ở đó, không đưa ra thì ghép một playlist
dài xong bấm Huỷ vẫn phải ngồi chờ hết.

**Huỷ chỉ ăn GIỮA hai file, không cắt được giữa một lần tải.** `_open()` đọc
hết thân response mới trả về, nên bấm Huỷ lúc đang tải một video 30 MB thì vẫn
đợi nó xong rồi mới dừng — sau đó `don_job()` vứt luôn file vừa tải. Đã đo:
huỷ giữa chừng trên folder có sẵn → 4 file tải dở bị vứt sạch,
`content_data.txt` người dùng tự viết còn nguyên văn.

Chạy tay: `python3 files/article.py "<link>" --out "<folder>" --videos`
(không có cờ `--videos` thì chỉ tải ảnh, như cũ).

### Lọc chú thích ảnh — ba tầng

Chú thích ảnh **không phải nội dung bài**. Để lọt là giọng đọc chèn "Một cửa
hàng kinh doanh vàng của Bảo Tín Mạnh Hải, ảnh Bảo Tín Mạnh Hải" vào giữa câu
chuyện. `caption_block()` bắt theo ba tầng, tầng nào ăn cũng được:

**Tầng 1 — cấu trúc** (`CAP_TAGS`). Đã soi markup thật của 12 đầu báo, tất cả
đều bọc caption trong `<figure>`/`<figcaption>`:

| báo | markup |
|---|---|
| VnExpress | `figure.tplCaption > figcaption > p.Image` |
| Dân Trí | `figure.image > figcaption > p` |
| Thanh Niên | `figure.VCSortableInPreviewMode > figcaption.PhotoCMS_Caption > p` |
| VTC News | `figure.expNoEdit > figcaption > p.expEdit` |
| Báo Chính phủ | `figcaption.PhotoCMS_Caption > p` |
| VietNamNet | `figcaption` (chữ nằm thẳng trong thẻ, không bọc `<p>`) |

**Tầng 2 — class/id** (`CAP_CLASS`). Vài chỗ để credit ảnh **ra ngoài**
`figcaption`, thành một hộp riêng bên cạnh: Thanh Niên có `div.PhotoCMS_Author`
("ẢNH: T.N") và `div.VideoCMS_Caption` nằm ngoài `<figure>`.

**Tầng 3 — hình dạng câu chữ** (`CAP_HEAD` / `CAP_TAIL`), cho báo không đánh dấu
gì cả. Chỉ soi đoạn **ngắn** (≤ `CAP_MAX` = 350 ký tự): đoạn dài là văn bài thật,
dù giữa nó có chữ "Ảnh:". Bắt cả `Ảnh: X` ở đầu lẫn `… - Ảnh: QUANG ĐỊNH` ở cuối.

Hai chỗ phải để ý:

- **Lọc caption ngay trong `pick_body()`**, không đợi đến lúc ghép chữ. Bài
  nhiều ảnh thì cụm `<figure>` có thể tự gom đủ điểm để thành "tổ tiên sâu nhất
  còn giữ ≥85%" — thế là cả thân bài chỉ còn mấy dòng chú thích.
- **Lọc sạch mà ra rỗng thì trả lại bản chưa lọc.** Bài phóng sự ảnh cả bài chỉ
  là ảnh + chú thích; trả về rỗng thì người dùng không biết bài có gì.

Đường `ld+json` phải lọc **lại lần nữa** bằng tầng 3: nó là một chuỗi thô, không
đi qua được bộ lọc theo cấu trúc.

Đã đo trên **75 bài của 25 đầu báo**: không còn dòng nào chứa `Ảnh:` / `Nguồn:`
/ `Clip:` lọt vào lời đọc, không còn tít tin liên quan, hashtag, URL, chữ ký tác
giả hay chân trang toà soạn, và không đoạn văn thật nào bị cắt nhầm.

Script kiểm nằm ngoài repo (thư mục scratchpad của phiên làm việc) nhưng cách
làm thì đơn giản và nên lặp lại khi sửa bộ lọc: lấy 3 link bài mỗi báo từ RSS
hoặc trang chủ, chạy `fetch_article()` cho từng bài, rồi soi **đoạn đầu và đoạn
cuối** của mỗi bài. Rác gần như luôn bám ở hai đầu. Sửa xong một luật thì
**diff kết quả trước/sau theo từng đoạn** — nhìn con số tổng số ký tự là không
đủ, có lần một luật vừa dọn 29 dòng rác vừa ăn mất cái sapo.

### Lọc ảnh: quảng cáo, `avatar`, AVIF, ảnh bị cắt cỡ

Bốn chỗ đã sai, tìm ra bằng cách **tải thật 240 tấm ảnh của 75 bài rồi đo**:

- **`IMG_JUNK_RE` phải có nhóm quảng cáo.** `banner`, `quang-cao`, `/ads/`,
  `promo`, `sponsor` trước đây chỉ nằm trong `JUNK` — mà `JUNK` là danh sách
  class của **khối chữ**, không phải tên file ảnh. Kết quả:
  `banner_introduce_tto.png` của Tuổi Trẻ vào thẳng timeline làm một cảnh.

- **`avatar` chỉ chặn khi là đoạn đường dẫn (`/avatar/`).** Tuổi Trẻ, Kenh14,
  CafeF, Soha, VietnamBiz đều đặt tên **ảnh chính của bài** là
  `avatar<mốc-giờ>.jpg`. Chặn chết chuỗi "avatar" là vứt đúng tấm quan trọng
  nhất — VietnamBiz vứt xong còn **0 ảnh**. Avatar người dùng thật thì bé, đã có
  `IMG_MIN_PX` lọc.

- **AVIF.** Tiền Phong, VietnamPlus, Nhân Dân, 24h trả AVIF cho ảnh trong bài,
  và trả **bất kể** header `Accept` xin gì. Hai hậu quả: `img_size()` đọc ra
  `0x0` nên bộ lọc ảnh nhỏ mất tác dụng, và file được lưu ra `.jpg` trong khi
  ruột là AVIF. Đã thêm đọc hộp `ispe` của ISOBMFF vào `img_size()`, và
  **`to_jpeg()` đổi sang JPEG ngay lúc tải**.

  Không được lưu thẳng `.avif`: engine kéo một tấm ảnh thành cảnh bằng
  `-loop 1 -t <dur>`, mà `-loop` là tuỳ chọn của demuxer **image2** — AVIF đi
  vào demuxer `mov` nên ffmpeg báo `Option loop not found` và hỏng cả lần
  render. Vì vậy `.avif` **không** có trong `IMG_EXT` của `make_tiktok.py`.
  Đổi cũng phải qua **file tạm**, không pipe được: demuxer `mov` cần seek, đưa
  qua `pipe:0` thì ffmpeg báo "partial file".

- **GIF động là clip, không phải ảnh — và nó rơi qua hai cái lưới cùng lúc.**
  VietNamNet nhúng cảnh camera an ninh dưới dạng GIF động (đo được: 36 khung,
  3.01 giây, 480×251 và 405×270). Người dùng thấy nó chạy trong popup nên tích
  vào, rồi không thấy đâu cả. Hai chỗ giết nó:

  1. **`IMG_MIN_PX` = 400 đòi CẢ HAI chiều** — hai clip trên cao 251 và 270 nên
     bị vứt ngay lúc tải, trước khi ghi ra file. Vì vậy có `GIF_MIN_PX` = 240
     riêng cho GIF động, và đo ở **chiều lớn**: clip biên tập không bao giờ là
     icon, mà báo thì cắt clip rất dẹt.
  2. **`.gif` không nằm trong `IMG_EXT` lẫn `VID_EXT`** của `make_tiktok.py` nên
     `collect()` bỏ qua hẳn — file về tới folder mà không thành cảnh nào.

  Thêm `.gif` vào `IMG_EXT` **không cứu được**: engine kéo ảnh thành cảnh bằng
  `-loop 1 -t`, mà `-loop` là tuỳ chọn của demuxer image2 — GIF đi vào demuxer
  `gif` nên ffmpeg báo `Option loop not found`, đúng cái bẫy đã gặp với AVIF.

  Cách đúng là `from_gif()`: **đổi ngay lúc tải** — nhiều khung thì ra `.mp4`
  (thành cảnh video thật, giữ nguyên chuyển động), một khung thì ra `.jpg`.
  Bắt buộc `scale=trunc(iw/2)*2:trunc(ih/2)*2` vì `yuv420p` đòi bề ngang và
  chiều cao chẵn, mà GIF của báo thì 405×270 hay 481×251 đều có. Tiện thể nhẹ
  đi ~24 lần: 3.7 MB GIF thành 155 KB mp4.

  `artMotions()` bên web UI không phải sửa gì — nó đã có nhánh
  `if (VIDS[s.src]) s.motion = 'still'`, và cảnh video thì tự nó đã có chuyển
  động rồi.

- **Bản trong bài nhiều khi là bản đã cắt cỡ.** `full_size()` dựng lại đường dẫn
  bản gốc và **thử nó trước**:

  | báo | dạng | kết quả |
  |---|---|---|
  | vov.vn | `/styles/og_image/public/` (Drupal) | 600×315 → 1200×728 |
  | baotintuc | `cdnthumb…/ha_w/470/https@@$$media…` (gói cả URL gốc) | 470×306 → 1498×1052 |
  | vietnambiz | `?width=600&height=315` | 600×315 → 702×468 |
  | Tuổi Trẻ | `/zoom/1200_630/` | 1200×630 → 2560×1708 |

  Không có nó thì **cả ba bài vov.vn đều ra 0 ảnh** — 600×315 không qua nổi
  `IMG_MIN_PX`. Giữ lại tham số truy vấn khác (`?v=` của vov.vn vẫn cần).

### Tên báo lấy từ bảng, không tin `og:site_name`

`BRAND` tra theo tên miền và **thắng** thẻ meta, vì thẻ đó không đáng tin:
`nld.com.vn` khai `og:site_name = "TUOI TRE ONLINE"` (dùng chung CMS với Tuổi Trẻ
mà quên sửa), `soha.vn` khai thẳng `"https://soha.vn"`. Báo không có trong bảng
thì mới rơi về meta, rồi về tên miền.

Tra theo **URL sau khi redirect** chứ không phải URL người dùng dán — link
`nld.com.vn` hết hạn nhảy thẳng về `tuoitre.vn` là chuyện có thật.

### Bài nào vẫn ra ít chữ, và vì sao thì không sao

Đo trên 75 bài của 25 đầu báo: **72 bài ra nội dung**. Ba bài còn lại không phải
lỗi bộ đọc:

| bài | vì sao |
|---|---|
| `dantri.com.vn/dt360/...` | phóng sự ảnh — cả bài là ảnh + chú thích, chữ chỉ có sapo |
| `cand.vn/bao-in-ngay-...` | trang mục lục báo in, không phải một bài |
| bài dạng infographic | nội dung nằm trong tấm ảnh, không có văn bản |

Bài infographic ra ít chữ là **đúng** — 144 ký tự sapo của bài "Hình hài mạng
lưới metro TPHCM" là toàn bộ chữ trang đó có. Ảnh vẫn lấy được bình thường.

### Xem trước ảnh phải đi vòng qua server

`GET /api/article-img?u=…&ref=…` tải hộ rồi trả byte về. Không trỏ thẳng
`<img src>` ra CDN được: nhiều báo chặn hotlink theo `Referer`, mà trình duyệt
thì gửi `Referer` là `127.0.0.1`. Đi vòng qua server thì gửi đúng `Referer` của
chính bài báo — **y hệt lúc tải thật**, nên thấy được trên popup nghĩa là tải về
cũng được. Ảnh nào trình duyệt vẫn không tải nổi thì ô đó bị bỏ tích và khoá
(`.bad`), khỏi để người dùng đợi một vòng rồi mới nhận báo lỗi.

### Đo kích thước ảnh không cần Pillow

`img_size()` đọc header PNG / JPEG / WebP / GIF bằng tay. Cần nó vì interpreter
chạy webui không có Pillow, mà không biết kích thước thì không loại được icon và
logo lọt qua bộ lọc tên file (`IMG_MIN_PX` = 400).

### Ghi content_data.txt là merge, không phải ghi đè

`write_content_data()` chỉ thay những khoá được đưa vào, giữ nguyên phần còn
lại; bản cũ được chép sang `_article_backup/` trước. Người dùng có thể đã tự tay
sửa `VOICE_CONTENT` rồi, nhập bài mới mà xoá sạch file là mất hết công đó.

### Boilerplate cuối bài phải liệt kê tay

`CUT_FROM` là danh sách chuỗi kiểu "Chọn VnExpress làm nguồn ưu tiên", "Đăng ký
nhận bản tin". Không có cách chung nào nhận ra chúng: chúng nằm **ngay trong**
khối thân bài và dài bằng một đoạn văn thật. Thêm báo mới thì thêm một dòng vào
đó. `TAIL_JUNK` xử phần dễ hơn — dòng ngắn ở cuối kiểu tên tác giả, "Ảnh: …".

### AI viết lại chạy TỰ ĐỘNG ngay sau khi bấm "Lấy bài"

Đọc bài xong là `doRewrite()` viết lại **cả hai** ô — **tiêu đề hook** và **lời
đọc** — rồi đè thẳng vào form.

**Làm ở bước "Lấy bài", KHÔNG phải lúc bấm "Áp dụng".** Ở đây người dùng vẫn
nhìn thấy chữ, sửa được, và bấm **↩ bản gốc** để lấy lại nguyên văn bài. Viết
lại lúc Áp dụng thì chữ đi thẳng vào `content_data.txt` rồi vào TTS mà không ai
kịp đọc — đó đúng là lý do `rewriteScript()` để trống từ trước tới nay, và nó
vẫn để trống.

#### Hai ô sáng lên trong lúc AI viết, và nút **✨ AI viết lại** quay lại sau ↩

Bấm "Lấy bài" xong thì có 10-30 giây **không có gì báo là máy đang làm việc**
trên chính hai ô sắp đổi. Nên trong lúc `doRewrite()` chạy, `#atitle` và
`#atext` mang class `.aiload`: một vệt sáng chạy ngang (`@keyframes ai-scan`)
cộng viền xanh. Kèm `readOnly` — gõ vào đó là gõ vào thứ sắp bị đè lên.

Vẽ bằng `background-image` của **chính `<textarea>`**, không bằng một lớp phủ:
textarea không nhận `::before`/`::after`, mà bọc thêm một thẻ thì phải sửa cả
`.airow` lẫn chỗ tay nắm kéo cao ô.

Bấm **↩ bản gốc** thì nút **✨ AI viết lại** (`#airw`) hiện ra — đúng nút của
popup Giọng. Không có nó thì bản tự động đầu tiên viết không vừa ý là hết đường:
muốn có bản AI khác phải đọc lại cả bài từ link. Nút này cũng hiện khi **cả hai
lượt đều hỏng** — thử lại một lần nữa thường ăn, nhất là khi lỗi là đứt kết nối.

`doRewrite()` giữ lượt đang chạy ở **`AIRUN`** để hai chỗ dùng chung: bấm nút
lần nữa giữa chừng thì không mở lượt thứ hai, và bấm **Áp dụng** thì đợi nó xong
(xem chương "Bấm Áp dụng là VÀO BÀN DỰNG ngay").

Bốn chỗ phải để ý:

- **Hai lượt gọi chạy SONG SONG** (`Promise.allSettled`). Mỗi lượt 10-30 giây;
  chạy nối tiếp là người dùng ngồi chờ gấp đôi mà không được gì. Đo được: song
  song 8,8s + 9,1s cho một bài 2.700 ký tự.

- **`allSettled` chứ không `all`.** Một bên hỏng thì bên kia **vẫn được dùng** —
  bài quá dài làm lượt lời đọc bị cắt giữa chừng là chuyện có thật, mà tiêu đề
  thì gần như không bao giờ hỏng. Dòng trạng thái nói rõ bên nào hỏng vì sao.

- **Thử lại MỘT lần khi đứt kết nối.** Lượt gọi dài 10-60 giây nên `TypeError:
  Failed to fetch` (máy ngủ, đổi wifi, server vừa nạp lại) là chuyện thường.
  Lỗi của API (400, hết hạn mức) thì **không** thử lại — gọi lại cũng ra đúng thế.

- **`↩ bản gốc` trả về CẢ HAI ô**, và `AIPREV` giữ nguyên văn (chưa `trim`).
  Với bản tự động thì người dùng không bao giờ thấy chữ gốc trừ khi bấm nút này,
  nên nó quan trọng hơn hẳn hồi còn nút bấm tay.

#### `HOOK_SYS` — prompt riêng cho tiêu đề

Tiêu đề hook là bài toán **khác hẳn** lời đọc, nên không dùng chung
`REWRITE_SYS` được — dùng chung thì ra một đoạn văn. Nó chỉ một dòng, hiện
**IN HOA** trong ô 800×224 (4 dòng ở line-height 56, tự thu nhỏ tới 34px — xem
`templates/khongsocho/spec.json`), và người xem chỉ liếc chưa tới một giây.

Luật chính: đúng một dòng, 40-65 ký tự, vào thẳng chi tiết đắt nhất, bỏ mọi chữ
dẫn nhập ("Nhìn lại", "Toàn cảnh", "Mới đây", "Cận cảnh"), **giữ nguyên chữ số**.

`kind: "hook"` còn được **gọt lại ở server**: bỏ dấu ngoặc kép và chỉ lấy dòng
đầu — model thỉnh thoảng vẫn trả về kèm một dòng giải thích phía sau.

Thân bài được đưa kèm làm **ngữ cảnh** (1.200 ký tự đầu) để model chọn được chi
tiết đắt nhất, kèm câu dặn rõ "KHÔNG tóm tắt" — thiếu câu đó thì nó tóm cả bài.

Đo trên tiêu đề thật 102 ký tự ("Nhìn lại toàn cảnh chuyên án ma túy VN10…"),
gọi 3 lần: ra 44 / 48 / 47 ký tự, lần nào cũng một dòng, không ngoặc kép, không
chấm cuối, giữ nguyên `4`, `227`, và một lần lấy thêm `11 kg` từ thân bài.

### Endpoint `/api/article-rewrite`

Nhận `kind` = `script` (mặc định) hoặc `hook`. Bấm là gửi chữ đang có (kèm tiêu
đề và tên báo làm ngữ cảnh) sang `POST /api/article-rewrite`, model viết lại rồi
đè thẳng vào ô đó. Mất khoảng nửa phút.

`ai_rewrite()` trong `webui.py` gọi **thẳng bằng `urllib`, không dùng SDK
`openai`** — cùng lý do với `article.py`: interpreter chạy server là Python hệ
thống không có gói ngoài nào, mà LaunchAgent gọi đúng interpreter đó. Thêm một
phụ thuộc pip là phá cái bất biến "chỉ thư viện chuẩn" của cả dự án; đổi lại
chỉ mất ~30 dòng.

Dùng `/v1/chat/completions` chứ không phải `/v1/responses`: đây là dạng request
phổ biến nhất, đổi sang endpoint "OpenAI-compatible" khác chỉ cần sửa `API_URL`.
Thân request cố ý giữ **một mức tối thiểu — `model` + `messages`**, không gửi
`max_tokens`, `temperature` hay `reasoning_effort`: mỗi đời model lại nhận một
bộ tham số khác (mấy model suy luận trả 400 khi thấy `max_tokens` hoặc
`temperature`), bỏ trống hết thì endpoint nào cũng nuốt.

**Khoá API đọc theo ba đường**, đúng thứ tự: cờ `--api-key` → biến môi trường
`OPENAI_API_KEY` → file `~/.openai_key`. Có đường file là vì web UI chạy nền
bằng LaunchAgent, mà **launchd không kế thừa biến môi trường của shell** —
`export OPENAI_API_KEY` trong `.zshrc` không bao giờ tới được server. Cách gọn
nhất (khoá không lọt vào lịch sử lệnh):

```bash
pbpaste > ~/.openai_key && chmod 600 ~/.openai_key
```

Thiếu khoá thì `/api/init` trả `ai.ready = false`, nút tự khoá và ghi rõ lý do
ngay dưới ô chữ — y hệt nếp của `tts.ready` và `ytdlp`.

Bốn chỗ phải để ý:

- **Phải giữ bản trước khi viết lại.** Bấm nút là đè hẳn lên ô Lời đọc; không
  giữ thì viết ra một bản dở là mất luôn bài đã lấy về, muốn có lại phải đọc
  bài từ đầu. `AIPREV` giữ nguyên văn (chưa `trim`) và nút **↩ bản gốc** chỉ
  hiện sau lần viết lại đầu tiên.

- **Model từ chối vẫn là HTTP 200.** `message.content` rỗng còn lời từ chối nằm
  ở `message.refusal` — đọc thẳng `content` thì ra chuỗi rỗng không hiểu vì sao.
  Tương tự `finish_reason: "length"`: chữ có nhưng **bị cắt giữa chừng**, để lọt
  là một bản voice cụt đi thẳng vào TTS mà không ai đọc lại.

- **Sai tên model trả 404**, và câu 404 trần không nói ra điều đó. `api_err()`
  dịch riêng mã này thành "kiểm lại tên model" vì đây là lỗi hay gặp nhất.

- **Đừng bắt model viết số thành chữ.** Prompt từng có nguyên một khối luật
  đổi `5.000 tỷ đồng` → "năm nghìn tỷ đồng", `15%` → "mười lăm phần trăm",
  `8/8` → "ngày tám tháng tám". Đã bỏ hẳn ngày **2026-08-14** vì ba lẽ:

  | | |
  |---|---|
  | **thừa** | bộ chuẩn hoá của VieNeu đã làm đúng việc đó rồi — đo được, kể cả `5000 mAh` → "năm nghìn mi li am pe giờ" và `14h15` → "mười bốn giờ mười lăm phút" |
  | **giết bộ Gợi ý biên tập** | `raw_hints()` bắt ứng viên bằng regex **chữ số** trên bản viết |
  | **hỏng thẻ chữ** | thẻ phải hiện `5.000 tỷ` mới đọc lướt được |

  Đo trên cùng một bài: bản giữ chữ số cho **8 ứng viên**, bản viết thành chữ
  cho **0**.

  Vẫn giữ một luật nhỏ: chuẩn hoá tiếng lóng và viết tắt **nhưng không bỏ chữ
  số** — `50k` → `50 nghìn đồng`, `2tr` → `2 triệu đồng`. Kiểm bằng một lần
  gọi thật, model làm đúng cả hai vế.

- **Prompt còn bảo model bọc đoạn đáng lên hình trong `[ ]`** — xem chương
  "Đoạn AI đánh dấu". Chữ trả về từ `/api/article-rewrite` **giữ nguyên ngoặc**
  (nó đi thẳng vào textarea); khoá `marks` kèm theo chỉ để dòng trạng thái nói
  được "đã đánh dấu N đoạn".

- **Prompt (`REWRITE_SYS`) phải viết CÓ DẤU.** Nó là chữ gửi thẳng cho model,
  không phải comment — nếp "tiếng Việt không dấu" trong `webui.py` chỉ dành cho
  comment và log. Không dấu thì vừa mơ hồ ("trung lap" là *trung lập* hay *trùng
  lặp*?) vừa có thể khiến model bắt chước mà trả về lời đọc không dấu, mà chữ đó
  đi thẳng vào TTS.

- **Đừng bảo model "thu thập thêm thông tin".** Request không bật công cụ tìm
  kiếm nào, nên nó chỉ moi được từ trí nhớ huấn luyện — với tin vừa xảy ra thì
  đó là bịa.

- **Đừng thêm tham số tuỳ chọn vào thân request** trừ khi đã thử với đúng model
  đang dùng. `max_tokens`, `temperature`, `reasoning_effort` mỗi đời model nhận
  một kiểu; bỏ trống thì model tự dùng mặc định của nó và không bao giờ 400.

- **Hàng nút chỉ được cao một dòng.** Chữ trạng thái (`.airow .hint`) phải
  `nowrap` + cắt bằng `text-overflow`. Để nó xuống dòng thì một câu báo lỗi dài
  của API đẩy hàng cao thêm ~150px và nút tràn ra ngoài khung popup — đã
  đo. Chữ đầy đủ đọc ở thuộc tính `title`.

Chỗ chờ cũ `rewriteScript()` (viết lại **tự động** lúc bấm "Áp dụng") vẫn để
trống. Cố ý: làm ở đó thì người dùng không còn xem lại được chữ trước khi nó đi
thẳng vào `content_data.txt` và TTS. Muốn bật tự động thì gọi cùng endpoint đó
từ đây.

### Nội dung là của báo gốc

Popup có sẵn một dòng cảnh báo. Lấy về làm tư liệu để viết lại thì bình thường;
đọc nguyên văn lên TikTok là chuyện bản quyền — đó chính là việc nút **AI viết
lại** ở trên làm.

---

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

## CSS và JS nằm ở `files/static/`, không nhúng trong `webui.py` nữa

Từ **2026-08-21**, `PAGE` chỉ còn khung HTML (~18 KB) cộng hai dòng khai
`app.css` và `app.js`; hai file đó nằm ở `files/static/`. `webui.py` từ
**18.996 dòng xuống 6.727**, trang HTML từ **612 KB xuống 17,9 KB**.

Việc tách là **chép nguyên văn**, không sửa một dòng CSS/JS nào: bytes trình
duyệt nhận được sau khi tách dựng lại đúng **từng byte** bản cũ (đo bằng cách
ghép ngược ba file rồi so với bản `curl` trước đó). JS vẫn là **một thẻ
`<script>` cổ điển ở cuối `<body>`** — không phải `type="module"` — nên mọi
`function`/`const` top-level vẫn nằm ở phạm vi toàn cục dùng chung, đúng như
lúc còn nhúng.

| | Cache-Control | vì sao |
|---|---|---|
| trang HTML | `no-store` như cũ | nó là chỗ khai URL của hai file kia |
| `/static/*` | `public, max-age=31536000, immutable` | URL đã mang vân tay nội dung |

**Vân tay (`?v=<8 ký tự sha1>`) là thứ thay cho `no-store` của CSS/JS.** Nỗi lo
cũ ghi ở `send_html()` — trình duyệt giữ bản cũ rồi chạy code selection cũ
trong khi file trên đĩa đã đổi — không còn đường xảy ra: file đổi thì trang
HTML (vốn `no-store`) trỏ sang một URL khác hẳn.

Ba chỗ phải để ý:

- **Vân tay tính theo `(mtime_ns, cỡ file)` rồi mới hash**, nhớ ở `ASSET_SIG`.
  Nhờ vậy sửa `static/app.js` xong **chỉ cần F5, không phải nạp lại server** —
  khác hẳn code Python, vẫn phải `launchctl kickstart`.
- **`send_asset()` chỉ nhận tên trần nằm ngay trong `static/`** và chỉ đuôi
  `.css`/`.js`. Thiếu chốt đó thì `/static/%2e%2e%2fwebui.py` đọc được mã
  nguồn — đã thử cả hai kiểu `..`, đều trả 404.
- **Route `/static/` phải đứng trước cửa bắt-tất-cả của public** trong
  `do_GET`. Cửa đó biến mọi path một đoạn không có dấu chấm thành trang chủ;
  `/static/app.js` có dấu `/` nên hôm nay chưa lọt, nhưng đừng dựa vào đó.

Việc **tách tiếp JS thành nhiều module** (navigation, audio, drag/drop,
inspector) thì chưa làm, và nó là loại việc khác hẳn: 9.901 dòng kia có
**248 hàm top-level, 208 biến top-level** cùng một mớ lệnh nối dây rải rác,
mà dự án lại không có test tự động. Muốn làm thì cắt thành **nhiều thẻ
`<script>` cổ điển giữ nguyên thứ tự** (đừng đổi sang ES module — `const` và
`function` top-level tụt vào phạm vi module là hàng trăm chỗ gọi chéo chết
ngay), cắt từng nhóm một, mỗi nhóm mở lại bàn dựng kiểm một lượt.

## Cấu trúc

| đường dẫn | vai trò |
|---|---|
| `files/webui.py` | server + API + khung HTML của web UI — xem mục dưới |
| `files/static/app.css` · `app.js` | toàn bộ CSS và JS của bàn dựng |
| `files/make_tiktok.py` | engine dựng video, chạy được độc lập |
| `files/vieneu_tts.py` | runner giọng đọc — chạy bằng interpreter của venv VieNeu, không phải Python của server |
| `files/tpl_render.py` | vẽ ảnh hook và ảnh nguồn bằng Pillow |
| `files/text_render.py` | vẽ thẻ chữ của layer Chữ bằng Pillow |
| `files/remotion_bridge.py` | cầu nối sang engine Remotion — chỉ được import khi project khởi tạo layer |
| `remotion-v2/` | engine Remotion (React 19 + bộ thư viện animation), `npm install` một lần cho mỗi máy |
| `files/cutout.swift` | tách nền ảnh b-roll bằng Vision của macOS — tự biên dịch vào cache lần đầu dùng |
| `files/make_bg.py` | dựng file nền template (chỉ chạy tay khi cần) |
| `files/article.py` | đọc bài báo từ link: chữ + ảnh, chạy độc lập được |
| `files/facebook_import.py` | đọc bài đăng Facebook (caption, media, ngày, fanpage) — chạy độc lập được |
| `files/video_understand.py` | bậc thang hiểu video: tách tiếng → transcript → keyframe → vision |
| `files/tests/` | test chạy bằng `python3 <file>`, không cần mạng lẫn khoá API |
| `google-source-ext/` | extension Chrome cho nút **Google** ở popup Tìm source — xem chương riêng |
| `.vieneu-v3-turbo/` | VieNeu-TTS v3 Turbo: venv riêng, model, bộ giọng — **và Python có Pillow** |
| `templates/<bộ>/spec.json` | toạ độ, font, màu cho từng bộ nhận diện |
| `Nhacnen/` | kho nhạc nền dùng chung — mọi bài tách từ link đều lưu vào đây |
| `.claude/skills/tiktok-news-video/` | skill: quy trình + script kiểm video |

---

## Quy ước tên file trong thư mục nguồn

`collect()` trong `make_tiktok.py` phân loại **theo tiền tố tên file**:

| tiền tố | vai trò |
|---|---|
| `hook*` | thẻ tiêu đề, chỉ hiện vài giây đầu |
| `nguon*` | vạch "Theo: …" + logo, phủ suốt video |
| `bg*` | ảnh nền thay viền blur (tuỳ chọn) |
| `voice*` | giọng đọc |
| `music*` | nhạc nền |
| còn lại | source (ảnh/video) |

Thư mục con **không** được quét (`collect()` chỉ nhận file), nên đây là chỗ cất
mọi thứ không phải cảnh:

| thư mục | chứa gì |
|---|---|
| `_broll/` | ảnh của layer B-roll |
| `_text/` | PNG thẻ chữ, sinh lại mỗi lần render |
| `_hook_backup/` `_nguon_backup/` `_bg_backup/` `_music_backup/` `_voice_backup/` `_src_backup/` | bản cũ của file bị thay/xóa |
| `_facebook/` | hồ sơ phân tích bài Facebook — chỉ JSON, xem chương riêng |

Hai điều bắt buộc:

- Tên video xuất ra **phải chứa `_tiktok`**, nếu không lần render sau nó bị nhận
  nhầm thành source. `safe_stem()` trong `webui.py` tự thêm.
- File bị thay/xóa không xóa hẳn mà chuyển vào thư mục `_*_backup/` tương ứng.

Bốn file `.json` nằm thẳng trong folder, đều **vô hình với engine** vì
`collect()` chỉ nhặt file có `ext in IMG_EXT | VID_EXT`:

| file | chứa gì | mất thì sao |
|---|---|---|
| `_plan.json` | timeline | mất cả bố cục — xem ngay dưới |
| `_voice_timeline.json` | mốc từng câu của giọng đọc | dẫn xuất được, phân tích lại là có |
| `_hints.json` | gợi ý biên tập + trạng thái ✓/✕ | mất công duyệt |
| `_src_alt.json` | chú thích (`alt`) của từng file tải về | ảnh mới không còn ghép được với đúng đoạn lời đọc — xem chương "Kho chú thích" |

`content_data.txt` có thêm khoá `[VOICE_MARKS]` — một dòng JSON ghi những đoạn
AI đã đánh dấu để lên hình. Xem chương "Đoạn AI đánh dấu".

Hai file sau chỉ ra đời khi bấm nút **Gợi ý biên tập** — xem chương riêng.

Cảnh trong `scenes[]` có thể mang `need: true` và `src: ""` — ô "cần thêm
source" (xem chương riêng). Engine không render được ô đó; `/api/render` chặn.

`_plan.json` lưu timeline: `scenes[]` (src, dur, motion, in, align, và `tr` —
chuyển cảnh đi **vào** cảnh đó, xem chương "Chuyển cảnh"), `hook`,
`nguon`, `voice[]`, `music[]`, `music_auto`, `broll[]`, `text[]` (hai mảng cuối
mỗi clip có thêm `lane`), và `layers` — trạng thái mắt/khoá của từng layer
(`{"src": {"off": true}}`), xem mục "Cột nhãn layer".

**File này được ghi tự động, không phải chỉ lúc render.** Mỗi lần `redraw()`
chạy là web UI hẹn giờ 700 ms rồi POST `/api/plan-save`; đóng tab giữa chừng thì
`pagehide` bắn nốt bằng `navigator.sendBeacon`. Nhờ vậy tắt trình duyệt hay F5
xong mở lại folder vẫn còn nguyên b-roll, thẻ chữ, chỗ đặt clip.

Hai chỗ **cố ý không ghi**:

- chưa có cảnh nào (`PLAN` rỗng) — `load_plan()` coi plan rỗng là hỏng rồi tính
  lại từ đầu, ghi vào chỉ tổ xoá mất clip cũ
- chỉ mở folder lên xem (`drawAll()` không gọi `redraw()`) — bấm lướt qua chục
  folder không được đẻ ra chục file `_plan.json`

Đổi folder thì `select()` gọi `flushPlan()` **trước** khi đổi `cur`, nếu không
sửa đổi cuối cùng của folder cũ sẽ rơi mất.

---

## Những chỗ đã sai và lý do — đừng lặp lại

Đây là phần đắt nhất của tài liệu này. Mỗi dòng là một lỗi đã mất nhiều giờ để
tìm ra. Chi tiết đầy đủ kèm số liệu đo:
`.claude/skills/tiktok-news-video/references/ffmpeg-notes.md`

### ffmpeg

- **Không trộn hình và tiếng trong một `-filter_complex`.** ffmpeg lập lịch hai
  nhánh độc lập; nhánh tiếng chạy vượt rồi bị dồn — đo được 9.1s mẫu thừa nhồi
  vào 9ms giữa video, từ đó tiếng lệch khỏi hình tới 6.9 dB. `mix_and_export()`
  chạy **hai lượt**: trộn tiếng ra WAV trước, rồi mới ghép hình.

- **Input ảnh phủ kéo tới giây lớp phủ tắt hẳn (`at + dur`), không tới hết
  video** — `img_input()`. Luật cũ là "phải dài bằng cả video"; nó sinh ra từ
  một lần **treo cứng ở 0% CPU** (ffmpeg-notes #2) nhưng đắt hơn nhiều so với
  cái nó mua: mỗi lớp phủ là một chuỗi frame 1080×1920 RGBA phải scale +
  format + fade + overlay từng frame, nên một thẻ chữ hiện 3 giây vẫn trả tiền
  cho cả 33 giây — **đo được 3,95s cho MỘT lớp**, trên tổng 11,83s của cả lượt
  encode cuối.

  Cắt ngắn **không** làm chuỗi overlay khoá chết, vì hai điều kiện luôn giữ:
  `until` luôn ≥ giây cuối `enable=` còn bật, và mọi `overlay` đều khai
  `eof_action=repeat:repeatlast=1` (hằng `EOFR`) nên frame cuối được lặp lại,
  không nhánh nào phải đợi. Đã đo trên fixture đúng cái thế đã treo ngày xưa —
  video 20s, 4 lớp phủ nối tiếp, lớp sớm nhất tắt ở giây 3,5 — chạy sạch.

  **Vẫn phải là một CHUỖI frame, không được là một khung tĩnh.** Một khung thì
  `fade` không có gì để nội suy và lớp phủ **không mờ dần** — đo trên nền xám
  đứng yên: có chuỗi thì `255 → 126`, một khung thì đứng nguyên `253`. Ngoại lệ
  duy nhất là **vạch nguồn**: nó phủ suốt video và không có `fade` nào để mất.

- **`zoompan` với `d=n` làm đứng hình video.** `d` = số frame *xuất ra* cho mỗi
  frame *vào*. Ảnh tĩnh thì `d=n`, video phải `d=1`.

- **Cắt tiếng bằng `-ss` ở mức input**, không dùng `atrim=start=` trong đồ thị
  lọc — cái sau cắt cụt tiếng giữa chừng.

- **`sidechaincompress` tắt theo tín hiệu điều khiển.** Phải `apad` nhánh
  sidechain, nếu không nhạc tắt ngay khi giọng đọc hết.

- **Không dùng `loudnorm` cho nhạc nền.** Chạy một lượt là bộ chuẩn hoá *động*,
  gain chạy theo thời gian — đo được biên độ dao động 6 dB, nghe như nhạc nhảy.
  Thay bằng `integrated_lufs()` đo một lần rồi nhân một hệ số cố định.

- **Đo âm lượng chỉ tin `silencedetect` và `atrim` trong đồ thị lọc.**
  `ffmpeg -ss T -i file -af volumedetect` báo im lặng giả; trích ra WAV bị lệch
  3 giây (độ trễ của `loudnorm`).

### Web UI

- **Trả lời một POST mà bỏ dở body là hỏng REQUEST KẾ TIẾP, không phải request
  đó.** Keep-alive lệch khung: mấy byte body còn lại được đọc thành dòng đầu
  của request sau, Python không hiểu nên trả về một **trang HTML** 400/501 —
  và trang web nhận đúng trang đó làm kết quả cho một lời gọi `/api/…`. Triệu
  chứng là `Unexpected token '<', "<!DOCTYPE "... is not valid JSON` hiện ra ở
  chỗ lẽ ra là danh sách project trên Home, rồi lần sau bấm lại thì không còn —
  nên rất dễ tưởng là lỗi của `/api/projects`.

  Tái hiện được: POST một path không tồn tại kèm body JSON (route 404 không đọc
  body) rồi GET `/api/projects` trên **cùng một kết nối** → nhận
  `501 Unsupported method ('{"a":"b"…}GET')` kèm trang HTML.

  Vá từng route là sót: **mọi** route đều có đường trả lời sớm (thiếu yt-dlp,
  folder sai, job trùng, `tts_status()` chưa sẵn sàng, path không có). Nên
  `do_POST` giờ chỉ là lớp bọc — `_Counted` đếm số byte đã đọc, xong route thì
  nuốt nốt phần thừa; thừa quá `DRAIN_MAX` (8 MB) thì đóng kết nối chứ không
  ngồi nuốt vài trăm MB của một file vừa bị từ chối. Ruột cũ đổi tên thành
  `post_route()`. `_drain()` trong `/api/upload` giữ nguyên và không đá nhau:
  nó đọc qua đúng cái bộ đếm đó nên phần thừa còn 0.

- **`api()` bên JS không được gọi thẳng `r.json()`.** Server trả HTML thì người
  dùng chỉ nhận được `Unexpected token '<'` — câu đó không chỉ ra chỗ nào mà
  cũng không nói được phải làm gì. Đọc `r.text()` rồi tự `JSON.parse`, hỏng thì
  ném câu nói rõ mã HTTP và "server trả về một trang HTML". Kèm **thử lại đúng
  một lần, chỉ với GET**: kết nối vừa lệch khung thì Python đóng nó
  (`Connection: close`), nên lần gọi sau mở kết nối sạch. POST **không** được
  thử lại — nó có thể đã chạy xong ở server (tạo job, xoá voice) rồi mới hỏng
  ở đường về.

- **Cột nhãn track: `flex-basis` MỘT MÌNH không giữ nổi bề ngang.** Trong flex,
  `min-width` mặc định là `auto`, nên nhãn nào có nội dung rộng hơn `--labw`
  (CẢNH CHÍNH, B-ROLL) vẫn nở ra — đo được 172px ở track Cảnh chính trong khi
  các track khác 148px. Hậu quả: **mỗi layer bắt đầu ở một toạ độ x khác nhau**,
  clip của Cảnh chính lệch 24px so với thước Thời gian và so với playhead, mà
  nhìn thì chỉ thấy "timeline bị lệch" chứ không ra nguyên nhân. Phải kẹp đủ ba
  thứ: `max-width:var(--labw)` + `min-width:0` + `overflow:hidden`, rồi để tên
  layer tự cắt bằng `text-overflow`. Và `--labw` phải đủ rộng cho tên dài nhất
  cộng ba nút mắt/khoá/thu gọn — hiện là **180px**; hẹp hơn thì "CẢNH CHÍNH"
  cụt thành "CẢNH…".

- **`syncLabW()` phải chạy trong `drawAll()`, không chỉ trong `redrawTracks()`.**
  `LABW` là số JS đọc lại từ DOM; lần mở folder đầu tiên `drawAll()` không đi
  qua `redrawTracks()` nên `LABW` giữ nguyên giá trị khởi tạo. Lệch bao nhiêu
  giữa hằng số đó và `--labw` thật thì playhead lệch khỏi clip đúng bấy nhiêu
  (đo được 6px).

- **Playhead nằm trong mặt phẳng nội dung nên phải bù cả hai trục.** Cuộn dọc:
  `translateY(scrollTop)` để vạch luôn nối từ thước xuống hết phần đang nhìn.
  Cuộn ngang qua khỏi cột nhãn: `.ph` có `z-index` cao hơn cột nhãn sticky nên
  nó **vẽ đè lên tên layer** — một vạch trắng chạy dọc giữa chữ "CẢNH CHÍNH".
  Hạ `z-index` xuống dưới cột nhãn thì lại chui xuống dưới cả thước Thời gian
  (cả hàng đó là một stacking context riêng, `z-index:10`), nên cách dùng được
  là **ẩn hẳn vạch** khi nó rơi vào vùng cột nhãn — `syncPh()` lo cả ba việc.

- **Preview phải khớp render.** `zoompan(z, x=(iw−iw/z)·p)` tương đương CSS
  `transform: scale(z)` với `transform-origin: p%`. Sửa engine thì sửa cả
  `paintStage()`.

- **Ảnh nền đứng im, chỉ ảnh nguồn chuyển động.** `zoompan` chạy trên riêng ô
  của source (`fit_size()`), rồi mới dán lên nền tĩnh. Trong preview `#pvbg`
  phải nằm **ngoài** `#pvzoom`.

- **Không sửa mảng trong lúc kéo.** Kéo đổi vị trí cảnh: chốt toạ độ mốc một lần
  lúc bấm chuột, kéo chỉ vẽ vạch chỉ chỗ, thả mới `splice`.

- **Thẻ `<audio>` phải nằm ngoài phần HTML bị vẽ lại**, nếu không click bất kỳ
  đâu là nhạc tắt.

- **Playhead là đồng hồ gốc**, `<audio>` bám theo nó — không phải ngược lại.

- **Sóng giọng là cửa sổ, không phải ảnh co giãn.** Bề ngang ảnh
  `= nguồn/clip`, đẩy trái `= −điểm cắt/clip`.

- **Hiệu ứng b-roll/chữ viết hai lần, phải khớp nhau.** `ov_expr()` + `OV_FX` +
  `OV_EASE` bên `make_tiktok.py` và `ovAt()` + `OV_FX` + `OV_EASE` bên web UI là
  cùng một công thức: độ mờ **tuyến tính** (bộ lọc `fade` của ffmpeg chỉ nội suy
  tuyến tính, không có tùy chọn easing), vị trí đi theo đường cong khai trong
  `OV_FX` (`cubic` / `quint` / `back`) nhân hệ số biên độ `k`. Sửa một bên mà
  quên bên kia thì xem thử một đằng, render ra một nẻo — cách kiểm nằm ở mục
  "18 hiệu ứng" bên trên.

- **`getBoundingClientRect()` KHÔNG dùng được nữa cho những phép đo bên trong
  khung xem thử.** Khung có thể đang bị phóng to bằng Ctrl + lăn chuột
  (`transform: scale` trên `#stage`), mà rect thì đã nhân mức phóng vào rồi.
  Chỗ nào so với `PVW`/`PVH` — chiều cao b-roll trong `clipFrame()` và
  `paintOvEdit()`, kích thước gốc trong `buildOverlayEls()` — phải đọc
  `offsetWidth`/`offsetHeight`. Còn chỗ nào chỉ lấy **tỉ lệ** giữa hai số cùng
  đo bằng rect (kéo chuột: `(clientX − mốc) / rect.width`) thì vẫn đúng, vì mức
  phóng triệt tiêu ở cả tử lẫn mẫu.

- **Đo lớp phủ trên khung xem thử phải đo `#pvov`, đừng đo `#stage`.** `.stage`
  có viền 1px nên `getBoundingClientRect()` của nó rộng hơn vùng tọa độ thật
  2px — biên độ trượt lệch ~1% so với bản render.

- **Đừng duyệt `#pvov.children` để vẽ lớp phủ.** Trong đó còn khung chọn, dấu
  neo và vạch căn giữa — những thẻ không có `_clip`, duyệt trúng là văng ngay
  giữa lúc vẽ. Giữ riêng mảng `ovEls` các thẻ `<img>`.

- **Chiều cao khung chọn của b-roll phải đo từ thẻ ảnh, không tính từ
  `naturalWidth`.** Lúc ảnh chưa tải xong `naturalWidth = 0`, tính ra hộp vuông
  sai hoàn toàn — và vì kết quả bị cache nên nó giữ số sai cho tới khi bấm chỗ
  khác. Đo không ra thì xoá cache để lần sau vẽ lại.

- **Khung chọn dùng lại thì phải dựng lại cả ruột khi đổi loại clip.** B-roll
  có tay nắm góc để phóng, thẻ chữ thì không. Chỉ tạo một lần rồi tái sử dụng
  thì chọn chữ xong chọn b-roll là mất tay nắm, chiều ngược lại thì thừa một
  tay nắm không làm gì. So `ui._kind` với `SELKIND` trước khi vẽ.

- **Đo màu trên frame đã nén thì lấy màu THẬT ở tâm vùng, đừng lấy màu gốc của
  file.** `#22aa66` ra khỏi x264 thành `(31,168,98)`; để ngưỡng rộng cho khớp
  màu gốc là bắt luôn cả viền blur của cảnh, đo ra hộp cao gấp đôi và tưởng
  code sai vị trí.

- **Đừng thoát dấu phẩy trong biểu thức `overlay=x='...'`.** Cả chuỗi đã nằm
  trong nháy đơn, ffmpeg coi mọi ký tự trong đó là chữ thường; thêm `\,` lại
  thành lỗi cú pháp cho bộ tính biểu thức.

---

## Kiểm chứng

Dự án này không có test tự động. Có sẵn script kiểm một file đã render:

```bash
python3 .claude/skills/tiktok-news-video/scripts/check_video.py "<file.mp4>"
```

Cách kiểm thủ công đã dùng suốt quá trình phát triển:

- **Hình**: trích frame bằng `ffmpeg -ss`, đọc pixel bằng Pillow, so với mốc đã
  biết. Đừng tin `signalstats` cho ảnh PNG.
- **Tiếng**: `silencedetect`, hoặc giải mã ra PCM rồi tính RMS theo cửa sổ.
- **Đồng bộ hình/tiếng**: đối chiếu `duration_ts` của luồng với số mẫu thật
  (số gói × 1024 ÷ sample_rate **thật** của luồng, đừng giả định 48000).
- **Web UI**: chạy JS trong trình duyệt, đo `getBoundingClientRect()` và
  `getComputedStyle()` — đừng chỉ nhìn ảnh chụp màn hình.
- **JS nhúng trong `webui.py`**: bóc phần giữa `<script>…</script>` ra một file
  rồi bắt JavaScriptCore *phân tích* nó — máy này không có `node`:
  `osascript -l JavaScript` + `new Function(src)` (parse chứ không chạy). Nhớ
  thử một lỗi cú pháp cố ý trước để chắc là bộ kiểm thật sự bắt được: đọc file
  không thấy thì `NSString` trả `nil` và `new Function(undefined)` vẫn "OK".
- **Giọng đọc**: chạy server ở một cổng riêng (`--port 8791`, **đừng** dùng
  8799 của LaunchAgent) rồi bắn `POST /api/tts-preview` — đường này ghi vào
  `~/Library/Caches/make_tiktok/tts-preview/`, **không đụng folder nào của
  người dùng**, khác hẳn `/api/tts`. Hỏi `GET /api/job?id=…` tới khi
  `status: done`, rồi `ffprobe` file trả về từ `/api/tts-preview-audio`: phải
  ra `pcm_s16le`, 48000 Hz, mono. Xong thì xoá thư mục cache vừa tạo.

  Muốn kiểm nhánh xếp hàng / huỷ giữa chừng mà không phải chờ CPU thật thì
  thay `VIENEU_PY` + `VIENEU_RUNNER` bằng một script in ra đúng hai dòng
  `tts_vieneu()` bám vào (`Loading VieNeu`, `Saved to`) rồi ghi một wav bằng
  `ffmpeg -f lavfi -i sine`. Nhớ gán `W.ENGINE = W.load_engine(...)`:
  `probe_duration()` đi qua biến đó mà biến đó chỉ được gán trong `main()`.

- **Hai bộ vẽ Pillow sau khi đổi interpreter**: `hook.ready = true` chỉ nói
  "có tìm thấy python có Pillow", **không** nói là vẽ được. Phải render thật —
  `GET /api/hook-preview?text=…&template=khongsocho:` và
  `GET /api/text-preview?j=<style>` — rồi kiểm magic PNG, kích thước
  1080×1920, và **số pixel có alpha > 0** (ảnh trong suốt hoàn toàn vẫn là một
  PNG hợp lệ). Đo được sau khi chuyển sang Pillow 11.3.0 của venv VieNeu: hook
  43.6% pixel có alpha, thẻ chữ 1.0%, dấu tiếng Việt nguyên vẹn.

Khi test, **đừng đụng vào thư mục của người dùng** — không chỉ render mà **mọi
thao tác trên bàn dựng** đều ghi đè `_plan.json` (xem mục tự động lưu ở trên),
nên thêm một thẻ chữ để thử cũng đã sửa dự án của họ. Tạo thư mục tạm trong
project rồi xóa sau; buộc phải thử trên folder thật thì sao lưu `_plan.json` ra
chỗ khác trước và chép lại ngay sau khi xong.
