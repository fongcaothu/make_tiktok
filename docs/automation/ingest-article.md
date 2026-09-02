# Automation — nhập bài báo (`files/ingest/article.py`)

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

## Nhập cả một bài báo từ link — files/ingest/article.py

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

Toàn bộ phần đọc bài nằm ở `files/ingest/article.py`, **chỉ dùng thư viện chuẩn**
(`urllib` + `html.parser`) — không bs4, không newspaper3k, và quan trọng nhất là
**không Pillow**, để chạy được bằng chính interpreter đang chạy `webui.py`
(3.14, không có gói ngoài nào). Chạy độc lập được:

```bash
python3 files/ingest/article.py "<link>"                  # chỉ đọc, in ra màn hình
python3 files/ingest/article.py "<link>" --json           # in JSON
python3 files/ingest/article.py "<link>" --out "<folder>" # tải ảnh + ghi content_data.txt
python3 files/ingest/article.py "<link>" --out "<folder>" --videos   # tải cả video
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

Chạy tay: `python3 files/ingest/article.py "<link>" --out "<folder>" --videos`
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

`ai_rewrite()` trong `webui.py` mặc định gọi Hermes CLI one-shot với provider
`openai-codex`. Nội dung bài được ghi vào file tạm bằng UTF-8, không đưa vào
argument của shell và không đưa OAuth token vào project. Lệnh chạy với
`--query-file`, `--oneshot`, `--toolsets skills`, `--max-turns 1` và
`--ignore-rules`; Hermes chỉ trả phần văn bản rewrite, không được chạm file hay
pipeline. Timeout là 300 giây và file tạm luôn bị xoá sau request.

Hermes CLI được tìm theo thứ tự `--hermes-bin`, `HERMES_BIN`, rồi
`~/.hermes/hermes-agent/venv/bin/hermes`. Provider rewrite mặc định là Hermes;
Gemini vẫn có thể chọn rõ ràng bằng `--rewrite-provider gemini`. Khoá OpenAI API
(`--api-key`/`OPENAI_API_KEY`/`~/.openai_key`) chỉ dành cho transcription/vision
Facebook, không phải cơ chế xác thực cho OpenAI subscription OAuth.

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
