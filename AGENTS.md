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
| **khoá OpenAI API** | nút **AI viết lại** bị khoá, phải tự sửa lời đọc | `/api/init` → `ai.ready` |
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

### Bàn dựng — timeline 7 layer

Xếp từ trên xuống đúng thứ tự chồng lớp của hình:

| layer | nội dung | thao tác |
|---|---|---|
| **Hook** | thẻ tiêu đề (vài giây đầu) + vạch nguồn (suốt video) — hai component chung một track | kéo dài, đổi chỗ, sửa chữ, đổi mẫu |
| **Chữ** | các thẻ chữ phủ lên hình | thêm/cắt/kéo/nhân đôi, sửa nội dung, kiểu chữ, hiệu ứng vào–ra |
| **B-roll** | ảnh chèn đè lên cảnh | như layer Chữ, thêm vị trí và cỡ trên khung |
| **Cảnh chính** | các cảnh ảnh/video nối tiếp nhau | kéo đổi vị trí, cắt, đổi độ dài, chọn chuyển động, căn khung |
| **Nền** | ảnh nền thay viền blur | đổi ảnh, xóa (về blur) |
| **Giọng** | đúng một file `voice.wav`; có thể cắt thành nhiều đoạn trên timeline | tạo mới sẽ thay toàn bộ voice cũ; cắt/kéo hai đầu, chỉnh volume |
| **Nhạc** | nhiều file nhạc, tự chia nhiều line con | như giọng; clip đầu tiên có thể tự bám độ dài video |

Chung cho mọi layer: bấm để chọn, hàng property hiện ngay bên dưới với chiều
cao và bố cục thống nhất; nút thao tác nằm cùng một chỗ.

### Thanh thư mục: toàn bộ thẻ phải bấm được

Thanh trên cùng chỉ cao một hàng (`.railbar` 48px): nhãn Thư mục, breadcrumb,
số project và danh sách folder/project cùng nằm ngang, cuộn kín đáo khi thiếu
chỗ. Cụm **Dán link / Lấy bài / + Tạo project** không nằm ở thanh này mà nằm
bên phải header **Bàn dựng**, để không tạo hàng nav thứ hai.

Workspace theo kiểu phẳng: `#p-deck` không có panel border/radius/nền riêng;
stage bỏ viền; header Bàn dựng, inspector và thanh xuất không có đường phân
cách. Nút cùng các ô nhập/select/textarea ở ngoài timeline không có border,
được phân biệt bằng các mảng graphite hơi lệch sắc độ và halo vàng mảnh khi
focus; nút hành động chính vẫn giữ nền đỏ. Timeline giữ nguyên toàn bộ khung,
vạch phân track và viền clip vì đó là mặt thao tác cần ranh giới rõ. Không áp
các rule phẳng vào `.tracks`/`.trk` và không thêm lại panel lồng nhau làm tốn
chiều cao.

Thanh thư mục nằm ngang có hai loại mục, phân biệt bằng hình thức:

| mục | một click |
|---|---|
| thẻ có chấm xanh | mở project vào Bàn dựng |
| chữ breadcrumb | đi vào thư mục thường |

Project chấm xanh là **điểm cuối**: một click mở timeline, nháy đúp cũng không
được duyệt vào folder con. `/api/ls` khi chính path là project phải trả
`dirs: []`; các folder `_broll`, `_text`, backup… là chi tiết nội bộ và không
xuất hiện trên thanh điều hướng. Breadcrumb vẫn giữ để quay ra folder cha.
Thẻ project đang active bị khóa thao tác mở lại: click hoặc Enter/Space lần nữa
không được gọi `select()` vì nạp lại plan sẽ làm mất `SEL`/`SELI`/`MULTI`,
playhead và inspector hiện tại. Việc này chỉ áp dụng cho thẻ trên thanh thư mục;
các luồng nội bộ cần reload sau khi thêm/xóa media vẫn được gọi `select(cur)`.
Nếu đi ra bằng breadcrumb rồi quay lại, WebUI phải khôi phục selection và
playhead theo từng project trong phiên hiện tại. Cache selection bằng loại layer
+ chỉ số clip; không giữ object trực tiếp vì `loadPlan()` tạo object mới. Khi
nạp xong phải nối lại `MULTI` thành tham chiếu tới clip mới rồi mới vẽ timeline,
preview và inspector.
Folder thường không có chấm, count hay khung card; nó hiện như `mac / Desktop`, nhưng vẫn có hitbox cao
32px và hover nền nhẹ. Không bắt folder thường phải nháy đúp: một click mà cố
`select()` nó như project sẽ làm người dùng
tưởng click không ăn.

Breadcrumb trong header là các nút cao tối thiểu 32px, và dấu `/` nằm trong
chính hitbox của cấp thư mục kế tiếp. Không tách `/` thành node đứng riêng —
node chữ cũ chỉ cao 16.5px và khoảng quanh dấu gạch là vùng chết. Riêng thẻ
project cao tối thiểu 42px, có viền/nền hover đủ rõ.

Click project phải phản hồi ngay bằng trạng thái `.loading` và spinner trong lúc
`/api/plan` đang dựng dữ liệu; không để thẻ trông như chưa nhận click. Đường đọc
metadata không được gọi `ffprobe` lặp lại cho cùng một file: `probe()` cache theo
đường dẫn + `mtime_ns` + kích thước file, còn kích thước ảnh tĩnh ưu tiên đọc
thẳng từ header PNG/JPEG/WebP/BMP. Chỉ rơi về `ffprobe` khi định dạng header chưa
được hỗ trợ; video vẫn dùng `ffprobe` như trước.

**Breadcrumb và workspace phải chỉ cùng một folder.** Mỗi lần `browse()` sang
folder khác phải `flushPlan()` project cũ rồi xoá `cur`, `curInfo`, `PLAN` và
các mảng layer, dừng preview, ẩn `#deckwrap`. Chỉ gọi `select(path)` khi folder
có `_plan.json` mang mã project hợp lệ; folder trống hay folder có media nhưng
không có file này đều chỉ là folder thường và không được load timeline.
`browse()` và `select()` dùng chung bộ đếm `NAVSEQ`, và phải bỏ mọi response cũ
về trễ — nếu không click nhanh qua vài folder có thể làm plan của project trước
sống lại dưới breadcrumb của folder sau.

### `_plan.json` nhận diện project

Nút **+ Tạo project** (và đường nhập bài tạo project mới) phải tạo đồng thời
folder và `_plan.json`. Bốn khoá căn cước phải nằm đầu file, trước dữ liệu
timeline:

```json
{"app":"make_tiktok","project_id":"<uuid hex>","version":1,"created_at":"<ISO-8601>","scenes":[]}
```

`project_id` phải parse được bằng UUID và `app` phải đúng `make_tiktok`. Chỉ tên
file `.json`, `_plan.json` không có mã, hoặc một JSON tuỳ ý không có hai dấu
này đều không phải project. `save_plan()` luôn giữ bốn khoá căn cước ở đầu file
khi autosave. `/api/ls` dùng đúng luật này cho chấm xanh; `/api/folder`,
`/api/plan` và `/api/plan-save` cũng phải từ chối folder không có mã project để
không thể load/lưu timeline bằng cách gọi endpoint trực tiếp.

Không được tạo project lồng project. Nút **+ Tạo project** luôn mở popup bắt
buộc chọn folder cha, không tạo ngay ở vị trí hiện tại. Popup cho duyệt bằng
breadcrumb; khi vị trí đang chọn nằm bên trong bất kỳ ancestor nào có
`_plan.json` mang mã project, nút **Tạo project tại đây** bị khoá và hướng dẫn
quay ra folder cha. Request `/api/project-new` gửi `parent` đã chọn; server phải
dùng `inside_project(parent)` để từ chối cả trường hợp gọi API trực tiếp hoặc
đang ở folder con sâu bên trong project. Project mới được tạo trong chính root
folder không phải project người dùng chọn, không còn ép mọi project ra Desktop.

**Ngoại lệ cho domain public qua Cloudflare:** proxy gắn header
`X-Public-WebUI: 1`. Ở chế độ này thanh `.rail` bị ẩn hoàn toàn, nút **+ Tạo
project** không mở popup chọn nơi lưu mà luôn tạo trong `~/Desktop`, và server
bỏ qua `parent` do client gửi để API trực tiếp cũng không đổi được vị trí đó.
Sau khi tạo/mở project, URL có dạng `/<tên-folder>`; tải lại URL này phải tìm
đúng project cùng tên trên Desktop và mở thẳng timeline. Local
`http://127.0.0.1:8799` vẫn giữ rail và popup chọn folder cha như trước.

**Không chỗ nào trên bàn dựng gõ được thời gian, kể cả ô chỉ để xem.** Không
còn "Đặt tại (giây)", "Dài (giây)", ô "Phạm vi" khoá kiểu `13.5 → 16.5s`, ô
"Dài" khoá của cảnh, lẫn ô **tổng** trên thanh công cụ — tất cả đều đọc và sửa
thẳng trên timeline. Giữ thêm ô số chỉ tổ đẩy những ô thật sự cần (hiệu ứng,
kiểu chữ) tràn ra ngoài màn hình.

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

Ô **"Cắt từ"** của cảnh video và nút **"Hết clip"** đã bỏ khỏi property để
giữ hàng gọn. Điểm cắt nguồn vẫn nằm trong `in` của clip và được đổi bằng ba
nút cắt tại thanh trắng; plan cũ đã có `in` vẫn được giữ nguyên.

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
- **chữ nguồn** nằm trong bản chụp hoàn tác giống chữ Hook; khi đổi chữ/mẫu,
  state vào `_plan.json` đồng thời PNG thật được ghi ngay vào folder project

Chưa có làm lại (redo): `Shift+Ctrl+Z` để nguyên cho trình duyệt.

### Xóa nằm trên clip, đổi nguồn nằm ở nhãn track

Hàng property **không có nút Xóa nào**, và cũng không có nút đổi nguồn. Hai việc
đó ở hai chỗ cố định:

| việc | chỗ |
|---|---|
| bỏ một clip | dấu **✕** trên chính clip đó ở timeline |
| thêm / đổi nguồn của layer | bấm thẳng vào **nhãn track** bên trái |

Bấm nhãn track: **Nguồn** → popup thêm ảnh/video hoặc tải từ link, **Giọng** →
tạo lại giọng đọc, **Nhạc** → đổi bài, **Chữ** → thêm ngay một thẻ chữ,
**B-roll** → chọn ảnh để thêm, **Nền** → chọn ảnh nền. Chọn một clip để chỉnh
thì bấm vào chính clip trên timeline, không qua nhãn.

**Nháy đúp chuột trái vào clip** Cảnh chính / B-roll / Chữ / Giọng / Nhạc sẽ
cắt đôi ngay tại vị trí con trỏ. Thao tác này chỉ cắt clip vừa bấm, không cắt
cả vùng chọn nhiều; điểm cắt vẫn phải cách mỗi đầu ít nhất `MIN_SEG`.

Đổi hoặc thêm nguồn của layer bằng cách bấm nhãn track bên trái. Với Cảnh
chính, cũng có thể kéo một file từ Kho source rồi thả thẳng lên clip cần thay.

Kết quả là thanh công cụ của mọi layer chỉ còn đúng những việc **không** làm
được bằng cách khác:

| layer | thanh công cụ |
|---|---|
| Cảnh, B-roll, Chữ | `[` `][` `]` `⧉` |
| Giọng, Nhạc | `[` `][` `]` |
| Nền | `Đổi ảnh` |
| Lớp nguồn, Hook | *(trống)* |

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

### Thanh trắng chỉ di chuyển trên thước Thời gian

Kéo ở vùng trống của track **chỉ quét chọn**, không tua. Đã từng cho tua luôn ở
đó, nhưng thế thì mỗi lần định quét chọn là thanh trắng giật một cái trước khi
kịp nhấc chuột lên — đoạn nhấc tay đó không tránh được, nên thao tác nào cũng
kéo theo một cú nhảy không ai muốn. Cũng vì vậy mà **thân track không còn
`onclick = seekAt`**: bấm suông ở chỗ trống giờ chỉ bỏ vùng chọn.

Muốn tua thì kéo trên **thước Thời gian** — chỗ duy nhất, và là chỗ đã có sẵn
hàm tua riêng từ đầu.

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
- **Giọng / Nhạc chưa dùng Ctrl+C/V**: thêm nguồn bằng nhãn track, còn cắt một
  nguồn thành nhiều đoạn dùng ba nút cắt; mọi clip vẫn mang `src` riêng.

`deckKey()` chặn sẵn khi tiêu điểm nằm trong ô nhập, nên Ctrl+C của người đang
bôi chữ trong ô "Nội dung" không bị cướp.

### Ba nút cắt

Cùng ký hiệu, cùng thứ tự ở mọi layer (`cutBtns()` + `bindCut()`). **Cả ba vẽ
cùng một hình `][`** — dấu cắt giữa clip — chỉ khác nhau ở nửa nào bị làm mờ:
nửa mờ là nửa sẽ bị vứt.

| nút | việc | giữ lại |
|---|---|---|
| `]` mờ + `[` sáng | bỏ phần **trước** thanh trắng | phải |
| cả hai sáng | cắt đôi | cả hai |
| `]` sáng + `[` mờ | bỏ phần **sau** thanh trắng | trái |

Trước đây hai nút xén dùng một ngoặc lẻ `[` và `]`: nhìn ra là dấu cắt nhưng
không biết bên nào còn lại — cùng một ngoặc `[` vừa có thể đọc là "cắt ở đây"
vừa là "bắt đầu từ đây".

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

- **Thẻ hook** có ✕ như clip khác. Xóa sẽ xóa thẳng file PNG,
  xóa cả hook ảo đang giữ trên UI và ghi `"hook": null` để lần mở/render sau
  không tự sinh lại từ `content_data.txt`.
- **✕ trên clip giọng/nhạc chỉ bỏ clip khỏi plan.** File nguồn vẫn nằm trong
  folder để dùng lại; engine chỉ render các clip có trong `voice[]`/`music[]`,
  nên track rỗng không tự phát tiếng dù file còn trên đĩa.

**Cảnh chính được phép rỗng.** Xóa/cắt/chuyển cảnh cuối sang B-roll đều hợp lệ;
plan `scenes: []` phải được lưu nguyên, không tự chạy `auto_plan()` để hồi sinh
cảnh khi mở lại. Render dùng ảnh Nền làm canvas, không có Nền thì dùng khung đen.

Preview cũng phải coi phần thời gian nằm sau cuối track Cảnh chính là vùng rỗng,
không được kẹp về cảnh cuối. Khi playhead đi vào vùng này, ảnh/video cảnh cũ
phải ẩn và video phải dừng; nếu không có ảnh Nền thì canvas là đen. B-roll và
Chữ đang có hiệu lực tại playhead vẫn tiếp tục vẽ trên canvas đó.

Nút **Tạo clip** chỉ có đúng một điều kiện: ít nhất một layer có nội dung
(Hook/Nguồn/Chữ/B-roll/Cảnh/Nền/Giọng/Nhạc). Nếu mọi layer đều trống thì khóa;
chỉ cần một layer có clip là render được. Nền/Nguồn đứng một mình dùng 5 giây.

**Thanh công tác của cảnh chỉ còn `✂` và `⧉`** — trùng đúng bộ của b-roll và thẻ
chữ. Hai nút `←` `→` đổi chỗ cảnh đã bỏ vì kéo thẳng trên timeline làm được
việc đó (kéo phải quá 4px mới tính, rê nhẹ hơn là click chọn). `⧉` chép **nguyên
cảnh** — cả `in`, `dur`, `align` — rồi chọn bản mới, hệt `dupOv` của hai layer
kia.

### Ảnh hook và ảnh nguồn

Hai lớp phủ PNG có alpha, sinh bởi `files/tpl_render.py` theo số đo trong
`templates/<bộ>/spec.json`:

- **hook** — nền gradient + logo + ngày (tự lấy hôm nay) + tiêu đề, tự xuống
  dòng và thu nhỏ cho vừa ô, mờ dần 0.5s cuối rồi tắt
- **nguồn** — vạch `Theo: <tên nguồn>` + logo, phủ suốt video

Nguồn và Hook dùng cùng một vòng đời: vừa tạo hoặc đổi chữ/mẫu trên timeline là
ghi ngay `hook*.png` / `nguon.png` vào folder project, đồng thời autosave khai
báo vào `_plan.json`. Tạo lại thì xóa thẳng mọi PNG Hook/Nguồn cũ trước khi ghi
bản mới; hai layer này không tạo backup nữa. `ensure_nguon()` / `ensure_hook()`
vẫn là chốt an toàn lúc render cho plan cũ chưa có PNG.

Đổi thiết kế thì sửa `spec.json`, không sửa code. Có hai bộ: `khongsocho`
(mặc định) và `dieucay` (3 mẫu).

### Layer B-roll và layer Chữ

Hai layer này là **một cơ chế duy nhất**: một tấm PNG có alpha, hiện trong một
khoảng thời gian, có hiệu ứng VÀO và RA. Khác nhau đúng một chỗ — lấy ảnh ở đâu:

| | ảnh lấy từ | cất ở |
|---|---|---|
| **B-roll** | file ảnh người dùng chọn | `<folder>/_broll/` |
| **Chữ** | `files/text_render.py` vẽ bằng Pillow | `<folder>/_text/` |

Cả hai thư mục đều bắt đầu bằng `_` nên `collect()` không quét tới — ảnh b-roll
không bị nhầm thành một cảnh của track Cảnh chính.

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

### Lằn (lane) của B-roll, Chữ, Giọng và Nhạc

Mỗi clip có `lane` (số nguyên, mặc định 0). Track cao `số lằn × chiều cao một
lằn` (`LANE_H`: b-roll 40px, chữ 36px, voice 44px, nhạc 32px), có vạch ngăn
giữa các lằn. B-roll/Chữ gọi chúng là **lớp** vì lằn cao vẽ đè lên hình ở lằn
thấp; Voice/Nhạc gọi là **line** và các clip chồng thời gian ở line khác nhau
được trộn để cùng phát.

**Trong một lằn thì clip KHÔNG chồng nhau** — muốn hai clip cùng hiện một lúc
thì tách ra hai lằn, đó mới là chỗ để làm việc đó. Kéo ngang được phép vượt qua
hàng xóm: clip rơi vào khe hợp lệ gần con trỏ nhất, trước hoặc sau hàng xóm,
nhưng lúc thả vẫn không tạo đoạn chồng nhau.

| muốn gì | làm sao |
|---|---|
| đổi lằn | kéo clip lên/xuống trong track |
| tạo lằn mới | kéo clip xuống quá lằn cuối một bậc |
| bỏ lằn | kéo hết clip ra khỏi nó — `laneCompact()` tự dồn, không để lằn rỗng ở giữa |

Riêng B-roll nằm ngay trên Cảnh chính: khoảng cao bằng **một lằn B-roll** đầu
tiên bên dưới mép track được dành để mở lằn mới. Kéo sâu hơn khoảng đó mới đổi
vai trò B-roll → Cảnh chính. Nếu vừa qua mép đã coi là thả vào Cảnh thì B-roll
một lằn không bao giờ tạo được lằn thứ hai.

Ba hàm giữ luật này, ở `webui.py`:

- `laneWindow(arr, c)` — khe đang chứa clip, dùng khi kéo hai đầu để resize.
- `laneMoveAt(arr, c, lane, at, dur)` — xét mọi khe trên cùng lằn và chọn khe
  gần con trỏ nhất, nhờ vậy clip đi qua được hàng xóm mà không chồng lên nó.
- `laneFree(arr, c, ln, at, dur)` — lằn đích còn chỗ không. Đổi lằn giữa lúc kéo
  chỉ được nhận khi chỗ đó trống; không thì ở lại lằn cũ.
- `laneFix(arr)` — gọi lúc nạp plan: plan cũ đều lằn 0, đẩy clip bị chồng xuống
  lằn trống gần nhất.

Trong `clipDrag()`, giới hạn trái/phải phải **tính lại mỗi frame** (`bounds()`),
không chốt một lần lúc bấm chuột: lằn đổi được ngay giữa lúc kéo, mà lằn mới có
hàng xóm khác. Và phải đổi lằn **trước** rồi mới kẹp theo thời gian, không thì
clip giật một cái rồi mới vào đúng chỗ.

Thêm clip mới thì `freeSlot()` / `freeSlotAt()` đặt **ngay tại thanh trắng**,
lằn nào trống ở đó thì dùng lằn đó, hết lằn thì mở lằn mới. Luật này dùng cho
cả B-roll, Chữ, Voice và Nhạc; vì vậy thêm nhiều clip cùng thời điểm sẽ tự mở
các lằn/line con thay vì đẩy clip mới ra cuối timeline.

Preview audio phải tạo **một thẻ `<audio>` cho mỗi clip đang hoạt động**, không
phải một thẻ cho cả track. Hai clip Voice/Nhạc ở hai line cùng chồng thời gian
phải nghe đồng thời trên preview, đúng như `add_clips()` của engine trộn chúng
khi render.

**Thứ tự mảng CHÍNH LÀ thứ tự chồng lớp** — overlay sau đè lên overlay trước.
Nên mảng luôn sắp theo `(lane, at)` (`byLaneAt`, gọi trong `ovSort()` và sau mỗi
lần kéo), và `overlay_items()` bên `make_tiktok.py` **sắp lại lần nữa** theo
đúng khoá đó thay vì tin vào thứ tự mảng: plan cũ không có `lane`, và render
hàng loạt đọc thẳng `_plan.json` chứ không qua UI. Sửa một bên mà quên bên kia
thì xem thử một đằng, render một nẻo.

`lane` phải có trong `CLIP_KEYS` của `webui.py`, không thì `ensure_texts()` làm
rơi mất khi dựng plan cho engine và mọi thẻ chữ tụt về lằn 0.

**10 hiệu ứng**, chọn riêng cho VÀO và RA:

```
none        fade
move_l2r    move_r2l    move_b2t    move_t2b     (chỉ trượt)
fade_l2r    fade_r2l    fade_b2t    fade_t2b     (vừa mờ vừa trượt)
```

Hướng luôn là **hướng di chuyển**: vào thì đi từ ngoài vào chỗ, ra thì đi từ chỗ
ra ngoài. Biên độ trượt: ngang 14% bề ngang khung, dọc 6% chiều cao khung.

**Đặt vị trí chỉ có một cách: kéo thẳng trên khung xem thử** — hàng property
không có ô Ngang/Dọc, vì hai ô đó đẩy mấy ô hiệu ứng tràn ra ngoài màn hình mà
ai cũng dùng chuột để đặt vị trí. Muốn gõ số thì thẻ chữ có trong popup
**Kiểu chữ…**.

Bấm vào clip là thanh trắng tự nhảy vào giữa clip đó (không thấy thì không kéo
được), lớp phủ hiện khung nét đứt vàng:

| thao tác | tác dụng |
|---|---|
| kéo lớp phủ | đổi vị trí, hút về giữa khung trong phạm vi 1.2% |
| kéo góc vàng | phóng to/thu nhỏ b-roll (neo theo tâm) |
| phím mũi tên | dịch 1%, giữ Shift còn 0.25% |

Thẻ chữ là PNG kín khung nên khung nét đứt vẽ theo **vùng chữ thật**, đọc alpha
của chính tấm PNG bằng canvas — cùng gốc nên canvas không bị nhiễm. Kéo xong đợi
180 ms mới xin ảnh mới, không thì mỗi lần kéo bắn hàng chục request.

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

### Tiếng

- TTS bằng VieNeu v3 Turbo — chạy hẳn trên máy, không cần mạng
  → mục riêng bên dưới
- nhạc nền: chọn file có sẵn hoặc dán link YouTube/TikTok để tách MP3
  → mục riêng bên dưới
- chuẩn hoá độ to về `-16 LUFS`, nhạc tự hạ khi có giọng (ducking)
- volume riêng cho giọng và nhạc, nghe thử ngay trên trình duyệt

Preview trình duyệt luôn dành cố định **6 dB headroom**:
`volume = 10^((dB - 6) / 20)`. Vì `HTMLMediaElement.volume` bị kẹp ở 1, cách
nhân thẳng cũ làm 0 dB và +6 dB cùng bằng 1 nên nghe không khác. Với headroom
mới: −12 dB ≈ 0.126, 0 dB ≈ 0.501, +6 dB = 1.0; render ffmpeg vẫn áp dB thật
như trước. Đổi volume trong inspector phải gọi `savePlanSoon()` để F5 không mất.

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
`speed_wav()` (`atempo`). Giữ vậy để `_source.wav` luôn là bản tốc độ 1.0 —
xem "File sinh ra trong folder nguồn" bên dưới.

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
- **`speed_wav()` chạy SAU.** Mốc tính được là mốc *trước* `atempo`, phải chia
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
mốc thời gian ba tầng rồi trả về thêm `words` — mốc của **từng chữ trong bản
VIẾT**. `/api/voice-timeline` ghi ra `_voice_timeline.json` (có van tay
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

## Gợi ý biên tập — nút bóng đèn đầu thanh Timeline

Dò trong lời đọc những chỗ đáng nhấn — **số tiền, tỉ lệ, thông số, số lượng** —
rồi đề xuất một thẻ chữ **đúng giây con số đó được đọc lên**. Duyệt từng cái,
bấm Submit mới thành thẻ chữ thật.

**Không có gì chạy ngầm.** Không bấm nút thì không một request nào được gọi,
và `_plan.json` không bị đụng tới cho tới lúc Submit. Đo được: mở folder xong,
`HINTS = null`, 0 ghost trên timeline.

### Chạy độc lập với đường tạo giọng

Toàn bộ phân tích đọc **`voice.wav` đã có** + `VOICE_CONTENT`. Không sửa một
dòng nào của `tts_vieneu()`, không dùng API riêng tư của VieNeu.

Vì sao không lấy mốc ngay lúc sinh giọng — nghe thì hợp lý hơn, nhưng:

- Lúc sinh **chỉ biết độ dài từng CHUNK**, mà chunk dài 12–15 s
  (`max_chars=256` ≈ 3 câu, đo trên bài thật). Một thẻ gợi ý cần độ mịn 1–3 s.
  Nên tầng 2 và tầng 3 dưới đây **vẫn phải viết y nguyên** — lấy lúc sinh chỉ
  tiết kiệm được phần dễ nhất.
- `infer_stream()` là API công khai duy nhất trả từng phần, nhưng nó yield
  **sub-chunk mức frame**, dùng `normalize_to_chunks_v3` (bản không có `gaps`),
  và **không chèn khoảng lặng giữa các chunk** — dùng nó là đổi luôn file audio
  giao đi. Còn lại chỉ có `_infer_chunks()` + `_resolve_ref()`, đều riêng tư.
- Lấy lúc sinh chỉ có tác dụng với giọng tạo **sau** khi sửa. Mọi project đang
  có, và mọi `voice.wav` người dùng tự tải lên, đều không có mốc nào.

Đọc sau còn được thêm: **không phải chia cho `speed`** — file đã ở tốc độ cuối
nên mốc đo ra là mốc thật luôn.

### Ba tầng mốc thời gian

| tầng | cách lấy | độ mịn | chi phí |
|---|---|---|---|
| 1. chunk | mối nối là `np.zeros` do `join_audio_chunks()` chèn — im tuyệt đối | tới từng mẫu | 0 |
| 2. câu | khoảng lặng bên trong chunk | ~±0,1 s | 0 |
| 3. âm tiết | nội suy tuyến tính trong câu | ~±0,3 s | 0 |

### Nhịp phải tính LẠI sau mỗi lần hút — đừng dùng nhịp trung bình cả bài

Đây là lỗi đã làm cả tính năng "không khớp", và nó chỉ lộ ra trên bài dài.

Bản đầu ước lượng mốc kết thúc câu `i` bằng `dur × cum[i] / tổng_âm_tiết` — một
nhịp trung bình cho cả bài. Hỏng theo kiểu rất khó thấy:

- câu dày số đọc **chậm hơn hẳn** nhịp chung ("năm hai nghìn không trăm hai
  mươi sáu" là 9 âm tiết nhưng lâu bằng 13 âm tiết thường)
- mốc ước lượng vì vậy trôi dần — đo được **1,36 s** trên một bài 52 s
- trôi quá cửa sổ hút thì không hút được, mà sai lệch còn **dồn** sang các câu
  sau, càng về cuối càng lệch

Đo trên bài thật 408 s (68 câu, 189 khoảng lặng):

| | bản cũ | bản mới |
|---|---|---|
| câu hút đúng khoảng lặng | 65/68 | **68/68** |
| câu đặt sai mốc | 4 | **0** |
| lệch nhịp lớn nhất | **147 %** | 21 % |

Câu tệ nhất của bản cũ chỉ được **1,13 s cho 14 âm tiết** — 12,4 âm/s trong khi
nhịp chung là 5,02. Thẻ chữ đặt vào đó lệch hẳn khỏi chỗ được đọc.

Cách chữa: sau **mỗi** lần hút được, tính lại nhịp trên phần **còn lại** của
file (`số âm tiết còn lại / thời gian còn lại`). Sai số của một đoạn vì vậy
không bao giờ dồn sang đoạn sau. Cửa sổ hút cũng đổi từ một hằng số sang tỉ lệ
với độ dài đoạn (`span × 0.35`, kẹp trong 0,4–2,0 s) — đoạn càng dài thì sai số
tuyệt đối càng lớn.

**`ALIGN_ALG` phải tăng lên mỗi khi `sentence_times()` đổi cách tính.** Van tay
`voice_sig()` chỉ nhìn `voice.wav` và lời đọc — hai thứ đó đâu có đổi khi ta sửa
code, nên `_voice_timeline.json` và `_hints.json` đã lưu sẽ giữ mốc **cũ** mãi
mãi. Đã suýt để lọt đúng như vậy.

### Neo cứng từ mối nối chunk — `chunk_joins()`

Tính nhất quán bên trong (nhịp từng câu hợp lý) **không** chứng minh mốc khớp
với audio. Có một nguồn đối chứng thật: `join_audio_chunks()` chèn `np.zeros`
giữa hai chunk — im **tuyệt đối**, độ dài lấy từ một tập đóng
(`para` 0,35 · `sentence` 0,18 · `minor` 0,04). Khoảng nghỉ tự nhiên giữa hai
câu thì vẫn còn hơi thở ở quanh −40 dB.

Dò ở **−70 dB** nên tách được gần như chỉ còn mối nối: đo trên bài 408 s ra 51
khoảng cho 50 mối nối cần tìm. `chunk_joins()` chọn đúng `len(gaps)` khoảng
bằng quy hoạch động khớp **độ dài** — chữ ký này rất mạnh vì 0,18 khác hẳn
0,04.

Biết mối nối thứ `k` ứng với ranh giới câu nào (đếm số câu trong từng chunk)
nên chúng thành **neo cứng**: không được dịch, và mốc đoán nằm giữa hai neo
không được hút vượt qua neo. Quãng đường phải đoán rút từ cả bài xuống còn một
chunk (~8 s).

Đo đối chiếu với ground truth trên bài 408 s:

| | không neo cứng | có neo cứng |
|---|---|---|
| lệch trung vị | 0,067 s | **0,002 s** |
| lệch 90% | 0,196 s | **0,003 s** |
| lệch lớn nhất | **1,203 s** | **0,007 s** |
| mốc lệch > 0,5 s | 4/50 | **0** |

Bốn mốc lệch ~1 s của bản cũ là lỗi thật, không phải nhiễu đo — đã ghép đơn
điệu 50/50 để loại trừ khả năng bắt nhầm khoảng lặng.

Chi phí: thêm **một** lượt ffmpeg. Cả `build_timeline()` cho bài 408 s mất
0,43 s; lần sau đọc cache là 0,001 s.

Dò hỏng thì `chunk_joins()` trả rỗng, `hard` rỗng, và `sentence_times()` chạy
đúng như khi chưa có neo — **không có đường code thứ hai để hỏng**.

Tầng 3 rẻ bất ngờ vì **tiếng Việt đơn âm** — đếm âm tiết chính là
`len(s.split())`. Không ngôn ngữ nào khác cho không thứ này.

Đo trên bài thật (5 câu, 24,52 s, giọng Mai Anh): `silencedetect` tìm được 10
khoảng lặng, **cả 4 ranh giới câu đều hút đúng**, lệch so với ước lượng âm tiết
chỉ **−0,13 / −0,02 / +0,17 / −0,07 giây**. Sáu khoảng còn lại là chỗ ngắt ở
dấu phẩy, bị bỏ qua đúng như mong muốn.

`sentence_times()` hút có hai ràng buộc, thiếu cái nào cũng hỏng:

- **đơn điệu tăng** — mốc sau không được nhảy lui trước mốc trước
- **mỗi khoảng lặng chỉ dùng một lần** — không thì một khoảng lặng của dấu phẩy
  hút được hai mốc liên tiếp và câu ở giữa có độ dài âm

Cửa sổ hút rộng 1/4 độ dài câu trung bình. Rộng hơn thì bắt nhầm khoảng lặng
của dấu phẩy ở câu bên cạnh; hút không được thì giữ nguyên ước lượng.

### Bắt ứng viên trên BẢN VIẾT, không phải bản đọc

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

## Tách nhạc từ link — yt-dlp

Dán link YouTube/TikTok vào popup nhạc là tự tải và tách ra MP3 **thẳng vào
folder nguồn**, đặt tên `music_<tiêu đề>.mp3`.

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
| tiktok.com | `download` | TikTok quảng cáo có AAC trên vài định dạng HEVC nhưng **nhiều file chỉ có hình**. Bản `download` (có watermark) mới chắc chắn kèm tiếng. |
| còn lại | `ba/b` | lấy luồng tiếng tốt nhất, không có thì lấy cả bản gộp |

Kinh nghiệm này lấy từ `Studio_Mini_Setup/media_downloader.py` — đừng "đơn giản
hoá" về `ba/b` cho mọi nguồn, TikTok sẽ ra file câm.

### Sau khi tải

- tên file làm sạch ký tự cấm, cắt còn 100 ký tự, luôn có tiền tố `music_` để
  `collect()` nhận ra là nhạc nền
- file mới được giữ cạnh các file `music*` đang có; mỗi lần thêm sinh một clip
  mới, không thay bài đang dùng
- chạy nền theo job, UI có thanh tiến độ; `/api/job?id=…` để theo dõi

Thiếu `yt-dlp` thì `/api/init` trả `ytdlp: false`, nút **Tách MP3** tự khoá và
ghi chú đổi thành "chỉ chọn được file có sẵn". Phần chọn file nhạc có sẵn vẫn
chạy bình thường.

### Kéo thả file từ Finder

Thả vào bất cứ đâu trong panel Bàn dựng. Track dưới con trỏ sáng lên (`.dropok`)
để biết trước file rơi vào đâu.

| file | vào layer |
|---|---|
| tiếng tên `voice*` hoặc thả đúng line Giọng | thay voice cũ bằng `voice.wav` mới |
| tiếng còn lại | Nhạc |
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
`_tiktok`. Thả thêm nhạc tạo một nguồn/clip mới, không chuyển bài cũ đi.

Thả trượt ra ngoài panel thì trình duyệt mở file đó thay cả trang — chặn bằng
`dragover`/`drop` `preventDefault()` ở mức `document`.

### Tải video từ link vào layer Nguồn

Bấm nhãn **Nguồn** ra popup `pickSrc()` — hai đường trong một cửa: dán link
(`POST /api/src-url` → `video_from_url()`), hoặc chọn file có sẵn. Cùng một đường với nhạc nhưng giữ cả hình:

| nguồn | `-f` |
|---|---|
| tiktok.com | `download` — y hệt lý do bên nhạc: bản khác nhiều khi thiếu tiếng |
| còn lại | `bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b`, kèm `--merge-output-format mp4` |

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
| ảnh trong bài | các cảnh mới ở cuối track Cảnh chính |
| tiêu đề | chữ trên ảnh hook (`applyHook`) |
| tên báo | vạch `Theo: …` (`applyNguon`, lưu khai báo vào `_plan.json`) |
| thân bài | luôn ghi `[VOICE_CONTENT]` cuối cùng → popup Giọng đã điền sẵn |
| cấu hình giọng | `[VOICE_PROFILE]` + `[VOICE_SPEED]`, còn volume vào `voice_db` của `_plan.json` |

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

- **Vẫn phải lọc qua `MENUS[src]`.** `motion_menu()` bên engine chỉ cho lia
  ngang khi ảnh đủ rộng (`ar >= 0.90`) và đủ pixel; ảnh dọc không có `pan_lr`
  trong menu. Ép bừa một chuyển động ngoài menu là render ra ảnh bị phóng bể.
  Ảnh mở đầu là ảnh dọc thì rơi về đúng luật của cảnh sau.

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

### `JUNK` khớp chuỗi con, và nó cắn ba lần

`JUNK` là danh sách **chuỗi con** của class/id. Ba lần đã sụp:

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

### Bốn cái bẫy đã sụp và đã vá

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

### Nút "✨ AI viết lại" — OpenAI viết lại lời đọc

Nằm ngay dưới ô **Lời đọc** trong popup, căn phải. Bấm là gửi chữ đang có (kèm
tiêu đề và tên báo làm ngữ cảnh) sang `POST /api/article-rewrite`, model viết
lại rồi đè thẳng vào ô đó. Mất khoảng nửa phút.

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

### Nghe thử và tạo lại voice trong popup bài báo và popup timeline

Ngay dưới ô **Lời đọc** của cả hai popup có hai nút. Popup bài báo còn có cùng
hai control **Tốc độ đọc** và **Âm lượng đọc** như popup timeline; preset mỗi
lần mở là **Mai Anh (`vieneu:Mai Anh`) · 1.2× · +6 dB**:

- **Nghe thử** gọi `POST /api/tts-preview`, sinh WAV trong
  `~/Library/Caches/make_tiktok/tts-preview/`, rồi phát qua
  `GET /api/tts-preview-audio`. Nếu popup thuộc một project đang mở, endpoint
  xóa ngay voice cũ và làm rỗng track; project mới chưa được tạo thì không có
  gì để xóa. Preview vẫn nằm ngoài project cho đến lúc dùng. Riêng popup bài
  báo giữ id bản nghe thử cuối cùng; bấm **Áp dụng** sẽ copy đúng WAV đó thành
  `voice.wav` và ghi clip từ giây 0 vào layer Voice, không tổng hợp lại lần hai.
  `/api/tts-preview-use` phải từ chối khi cùng folder còn job Voice khác đang
  chạy, để job cũ không hoàn tất sau rồi ghi đè bản preview vừa chọn.
- Nếu chưa nghe thử, **Áp dụng** gửi `tts=true` cùng text/profile/speed/voice_db
  và tự tạo `voice.wav` trong chính job nhập bài. Không được kết job thành công
  chỉ với media nếu TTS đã được yêu cầu mà không sẵn sàng.
- **Tạo lại voice** gọi `POST /api/tts-replace`. Endpoint xóa **ngay** toàn bộ
  file `voice*`, xóa cả `_voice_backup`, ghi `voice: []` vào `_plan.json`, rồi
  mới khởi động job tạo `voice.wav` mới. Đây là luật chung của mọi đường tạo,
  preview, áp dụng preview và kéo thả voice — voice cũ không được archive.

Trong lúc job chạy, phần trăm nằm thẳng trên nút và class `.working` chạy
gradient `work-sweep` 4.8 giây một vòng. Hai nút khóa lẫn nhau để không mở hai
job từ cùng popup. Popup bài báo không còn checkbox **lưu lời đọc**: text cuối
trong textarea luôn được lưu để lần sau bấm nhãn Voice trên timeline sẽ thấy
đúng nội dung, đúng profile và đúng tốc độ vừa dùng.

Cả hai popup dùng đúng cùng luật hủy trong `bindVoiceFlow()`: bấm **Nghe thử**
luôn đọc giá trị textarea ngay tại thời điểm bấm; bất kỳ event `input` nào của
textarea (kể cả AI viết lại/hoàn tác gán chữ bằng code) phải gọi `/api/cancel`
cho preview đang chạy, bỏ polling cũ bằng sequence token, dừng audio và tua về
0. Đổi profile/tốc độ cũng hủy vì WAV cũ không còn khớp. Riêng **Tạo lại
voice** phải vẫn bấm được khi preview đang chạy; nó hủy preview hoặc dừng bản
đang phát trước, rồi mới gọi `/api/tts-replace`. Không được để thao tác sửa text
vô tình cắt polling của một job replace đã chạy — preview và replace có mode
riêng trong cache.

Hai popup bắt buộc gọi chung `bindVoiceFlow()`; không chép thêm một bản polling
riêng. Popup timeline truyền các id `votext/voprof/votry/vorevoice`, giữ nút
**Tạo voice** để thay voice hiện tại và giữ phần tốc độ/âm lượng, nhưng tuyệt đối
không có lưới ảnh/video hay control lấy media của popup bài báo.

Popup timeline có tốc độ `0.5–2×` và âm lượng giọng `−12…+6 dB`. Tốc độ nằm
trong chữ ký cache preview: sửa lời, đổi giọng hoặc đổi tốc độ sau khi nghe thử
phải trả nút cuối về **Tạo voice**. Khi preview hiện tại đã xong, nút đó đổi
thành **Sử dụng voice nghe thử** và gọi `/api/tts-preview-use` để copy đúng WAV
tạm vào folder rồi thêm clip Voice, không tổng hợp lại. Âm lượng không đổi WAV;
nó chỉnh preview tại chỗ, lưu thành `voice_db` trong `_plan.json`, và được gửi
vào render. `drawVoiceTrack()` phải hiện mức dB để tải lại trang vẫn kiểm được.
Popup bài báo dùng cùng quy tắc chữ ký: volume không làm đổi WAV nên chỉ đổi
mức phát tại chỗ và không hủy bản preview; khi Áp dụng, mức đó mới được ghi vào
plan. `loadPlan(true)` vẫn phải nạp `voice_db`, nếu không reset timing sau import
sẽ lấy state cũ trên trình duyệt ghi đè mức vừa submit.

Preset VieNeu đọc thẳng `region`, `gender`, `style` từ
`voices_v3_turbo.json`; nhãn có dạng `Minh Đức — Bắc · Nam · Tin tức`.
`vieneu_profiles()` sắp **Bắc → Trung → Nam**, và trong mỗi miền sắp
**Tin tức → Tự nhiên → Kể chuyện**. `voiceOptions()` tách ba optgroup miền;
nhóm Bắc ghi rõ “ưu tiên cho bản tin”. Không đoán vùng miền từ tên hoặc nghe
bằng tai khi metadata model đã khai sẵn.

Giọng người dùng clone bằng VieNeu mang `custom: true` và nằm trong optgroup
riêng **VieNeu — Giọng clone**. Không ép giọng clone vào Bắc/Trung/Nam khi file
mẫu không có metadata vùng miền; profile vẫn dùng `speaker_emb` + `codes` đã
enroll nên không cần giữ file WAV mẫu để tổng hợp những lần sau.

Optgroup **Giọng clone** chỉ hiện khi thật sự có giọng `custom` — `voiceOptions()`
lọc bỏ mọi nhóm rỗng, và khi chỉ còn đúng một nhóm thì bỏ luôn `<optgroup>`:
nhãn nhóm là thừa khi không có gì để phân biệt.

### Nội dung là của báo gốc

Popup có sẵn một dòng cảnh báo. Lấy về làm tư liệu để viết lại thì bình thường;
đọc nguyên văn lên TikTok là chuyện bản quyền — đó chính là việc nút **AI viết
lại** ở trên làm.

---

## Cấu trúc

| đường dẫn | vai trò |
|---|---|
| `files/webui.py` | server + toàn bộ web UI (HTML/CSS/JS nhúng trong một chuỗi) |
| `files/make_tiktok.py` | engine dựng video, chạy được độc lập |
| `files/tpl_render.py` | vẽ ảnh hook và ảnh nguồn bằng Pillow |
| `files/text_render.py` | vẽ thẻ chữ của layer Chữ bằng Pillow |
| `files/make_bg.py` | dựng file nền template (chỉ chạy tay khi cần) |
| `files/article.py` | đọc bài báo từ link: chữ + ảnh, chạy độc lập được |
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
| `_bg_backup/` `_music_backup/` | bản cũ của nền/nhạc bị thay; voice, Hook và Nguồn xóa thẳng, không backup |

Hai điều bắt buộc:

- Tên video xuất ra **phải chứa `_tiktok`**, nếu không lần render sau nó bị nhận
  nhầm thành source. `safe_stem()` trong `webui.py` tự thêm.
- Nền/nhạc bị thay thì chuyển vào `_*_backup/`; voice, Hook và Nguồn xóa thẳng.

Ba file `.json` nằm thẳng trong folder, đều **vô hình với engine** vì
`collect()` chỉ nhặt file có `ext in IMG_EXT | VID_EXT`:

| file | chứa gì | mất thì sao |
|---|---|---|
| `_plan.json` | timeline | mất cả bố cục — xem ngay dưới |
| `_voice_timeline.json` | mốc từng câu của giọng đọc | dẫn xuất được, phân tích lại là có |
| `_hints.json` | gợi ý biên tập + trạng thái ✓/✕ | mất công duyệt |

Hai file sau chỉ ra đời khi bấm nút **Gợi ý biên tập** — xem chương riêng.

`_plan.json` lưu timeline: `scenes[]` (src, dur, motion, in, align), `hook`,
`nguon`, `voice[]`, `voice_speed`, `music[]`, `music_auto`, `broll[]`, `text[]`. Mỗi clip
voice/nhạc có `src, at, in, dur, lane`; hai mảng b-roll/text cũng có `lane`.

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

- **Mọi input ảnh phủ phải dài bằng cả video** (`-loop 1 -t {total}`). Cắt ngắn
  thì input hết trước luồng chính, hai `overlay` nối tiếp chờ nhau và **treo
  cứng ở 0% CPU**. Dùng `enable=` để ẩn/hiện, không dùng độ dài.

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

- **Preview phải khớp render.** `zoompan(z, x=(iw−iw/z)·p)` tương đương CSS
  `transform: scale(z)` với `transform-origin: p%`. Sửa engine thì sửa cả
  `paintStage()`.

- **Ảnh nền đứng im, chỉ ảnh nguồn chuyển động.** `zoompan` chạy trên riêng ô
  của source (`fit_size()`), rồi mới dán lên nền tĩnh. Trong preview `#pvbg`
  phải nằm **ngoài** `#pvzoom`.

- **Video cảnh chính cũng phải có nền blur động trong Preview.** Khi không có
  ảnh Nền riêng, `#pvbgvid` dùng cùng nguồn và đồng bộ thời gian với `#pvvid`,
  luôn `muted`, `object-fit: cover` và nằm trong `.pvclip` để chỉ khung điều
  khiển được phép vượt ra ngoài Preview. Ảnh Nền riêng hoặc cảnh pan phủ kín
  khung thì ẩn lớp video blur này.

- **Không sửa mảng trong lúc kéo.** Kéo đổi vị trí cảnh: chốt toạ độ mốc một lần
  lúc bấm chuột, kéo chỉ vẽ vạch chỉ chỗ, thả mới `splice`.

- **Thẻ `<audio>` phải nằm ngoài phần HTML bị vẽ lại**, nếu không click bất kỳ
  đâu là nhạc tắt.

- **Playhead là đồng hồ gốc**, `<audio>` bám theo nó — không phải ngược lại.

- **Sóng giọng là cửa sổ, không phải ảnh co giãn.** Bề ngang ảnh
  `= nguồn/clip`, đẩy trái `= −điểm cắt/clip`.

- **Hiệu ứng b-roll/chữ viết hai lần, phải khớp nhau.** `ov_expr()` bên
  `make_tiktok.py` và `ovAt()` bên web UI là cùng một công thức: độ mờ **tuyến
  tính** (bộ lọc `fade` của ffmpeg chỉ nội suy tuyến tính, không có tùy chọn
  easing), vị trí **ease bậc 3** (`pow(1-p,3)` khi vào, `pow(p,3)` khi ra). Sửa
  một bên mà quên bên kia thì xem thử một đằng, render ra một nẻo.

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

- **Media và khung chọn Preview phải nằm ở hai lớp cắt khác nhau.** Media cảnh,
  b-roll, hook và nguồn nằm trong `.pvclip{overflow:hidden}`; `.pvedit` nằm
  ngoài lớp đó và `overflow:visible`. Nhờ vậy ảnh/video không rò khỏi canvas
  9:16 nhưng bốn tay nắm góc của cảnh/B-roll vẫn nhìn và kéo được khi scale
  lớn hơn Preview. Resize lấy tỷ lệ từ cả hai trục quanh tâm, không chỉ `dx`.

- **Thả một clip sau khi kéo/scale trên Preview không được gọi `redraw()`.**
  `x`/`y`/`scale`/`frame` không đổi hình học clip trên timeline; dựng lại toàn
  bộ track ở `mouseup` chỉ huỷ rồi tạo lại mọi thumbnail, làm cả layer nháy.
  `ovDrag()` cập nhật Preview ngay trong `mousemove`, lúc thả chỉ cần
  `savePlanSoon()` để chốt autosave và lịch sử hoàn tác.

- **Inspector clip dùng thumbnail như dấu nhận diện, không làm preview thứ
  hai.** Cảnh chính, B-roll, giọng và nhạc dùng thumbnail 20×20 trong dòng
  metadata; thẻ Chữ không có thumbnail. Mọi vùng cuộn trong workspace giấu
  scrollbar nhưng vẫn giữ `overflow:auto` để wheel/trackpad hoạt động; Home là
  ngoại lệ và được phép giữ scrollbar riêng.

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

Khi test, **đừng đụng vào thư mục của người dùng** — không chỉ render mà **mọi
thao tác trên bàn dựng** đều ghi đè `_plan.json` (xem mục tự động lưu ở trên),
nên thêm một thẻ chữ để thử cũng đã sửa dự án của họ. Tạo thư mục tạm trong
project rồi xóa sau; buộc phải thử trên folder thật thì sao lưu `_plan.json` ra
chỗ khác trước và chép lại ngay sau khi xong.
