# Automation — pipeline tự động dựng timeline

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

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

*(từ 2026-09-03)* Video **không còn đi qua cửa này nữa**. Nó có cửa riêng ở
bước 7 (`video_blocks()`), nơi timeline nhường chỗ cho video chứ không bắt
video vừa một ô đã chốt độ dài — xem mục "Video của bài vào timeline" bên dưới.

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

---

## Bộ nhận diện mặc định của cả ba đường: `Gear1news`

*(2026-09-05)* Lấy tin trên bàn dựng, tự động qua web UI, tự động qua Telegram —
cả ba đều lấy hook và vạch nguồn từ bộ **`Gear1news`**. Hai hằng số trong
`webui.py` chốt việc đó, **không đường nào được cắm tên bộ vào code nữa**:

| hằng số | quyết định |
|---|---|
| `HOOK_BO` | thẻ hook — và hiện là **mẫu hook duy nhất** được chào ra UI |
| `DEFAULT_BO` | vạch nguồn (`= HOOK_BO`, nhưng vẫn là hai câu hỏi khác nhau) |

Bàn dựng thì hỏi server chứ không tự đoán: `nguon_status()` trả thêm khoá
`default`, `app.js` đọc đúng khoá đó. Trước đây nó lấy **bộ đầu danh sách**, tức
phụ thuộc vào thứ tự chữ cái của tên thư mục — thêm một bộ tên `Abc` là vạch
nguồn đổi bộ mà không ai sửa gì.

`_plan.json` lưu từ trước mang id cũ (`khongsocho:`, `dieucay:news`, `news`):
`split_tpl()` kéo hết về bộ mới nên plan cũ vẫn dựng được, chỉ là ra hook mới.
`files/tests/test_brand_default.py` giữ cả ba điều trên.

Số đo của bộ này nằm ở [`../webui/overlays.md`](../webui/overlays.md).

## Một pipeline cho CẢ BA đường — `build_article_timeline()`

*(gộp 2026-09-03)*

Đường **Lấy bài** trên bàn dựng và **chế độ tự động** giờ chạy **cùng một hàm**:

```
2. automation_expand_sources()   tìm source theo chủ đề bài
3. article_scene_layout()        cắt cảnh theo câu lời đọc + gán ảnh
4. automation_scene_fill()       AI đặt hàng ảnh cho TỪNG ô đỏ
5. automation_fill_scenes()      lấp nốt ô đỏ bằng ảnh đã có trong project
6. automation_motions()          đặt chuyển động
7. video_blocks()                video của bài vào vai trò A / B / C / D
8. automation_open_shot()        cảnh đầu ngồi vào dải gradient của hook
```

### Cảnh mở đầu ngồi vào dải chuyển sắc — `automation_open_shot()`

*(2026-09-05)* Cảnh đầu nằm dưới thẻ hook. Để mặc định (`center`, 100%) thì ảnh
ngang nổi giữa khung, và **mép dưới của nó là một đường cắt nằm trơ** giữa vùng
còn trong suốt của thẻ hook — dưới đường đó là viền blur của chính nó. Đẩy ảnh
lên sát mép trên rồi phóng sao cho mép dưới rơi vào dải chuyển sắc thì đường đó
bị chính gradient nuốt mất.

Hai ràng buộc, và cả hai đều đo được:

| | luật | đo được |
|---|---|---|
| **chiều cao** | mép dưới `= W × scale ÷ tỉ_lệ`, nhắm vào **giữa dải** (alpha 50%) | 16:9 → 180,5% · 3:2 → 152,3% · 4:3 → 135,4%, mép dưới đều rơi `1096` |
| **chiều ngang** | `scale` luôn > 100 nên ảnh tràn ra hai bên, còn chỗ cho cú lia | tràn 21,8% (tỉ lệ 1,2) đến 80,5% (16:9) |

Số đo dải lấy từ `spec.json` (`hook.gradient`), **không cắm trong code** — nó là
đặc điểm của bản thiết kế, đo trên chính file nền: alpha ở hai mép trái/phải,
chỗ không khối hình nào che. Bộ `Gear1news` là `851 → 1342`.

Bốn chỗ phải để ý:

- **`pan_*` bỏ qua `align`/`scale`** — nó cắt kín khung nên không có viền để
  letterbox (xem `build_clip()` và `USES_FIT`). Mà `automation_motions()` lại
  ưu tiên đúng một cú pan cho cảnh 0. Để nguyên là vứt cả hai số vừa tính, nên
  cảnh đầu được đổi sang một kiểu dùng khung letterbox.
- **Chạy SAU `video_blocks()`.** Bước đó chèn video của bài lên đầu được, lúc ấy
  cảnh mở đầu không còn là cảnh mà `automation_motions()` đánh số 0.
- **Ảnh quá nhỏ thì KHÔNG động gì.** Kéo lên cho vừa dải sẽ phải phóng quá
  `MAX_UPSCALE`; ép xuống dưới ngưỡng đó thì mép dưới trồi lên trên dải, tức lộ
  đúng cái đường cắt định giấu. Thà để mặc định.
- **Ảnh dọc và ảnh gần vuông cũng để yên** (`OPEN_LANDSCAPE = 1.2`): chúng đã
  cao sẵn, ngồi vào dải là phải phóng đến mức mất nét.

Kiểm chứng bằng render thật (`files/tests/test_brand_default.py` giữ phần số):
ảnh 1800×1200, `scale 152,3` + `align top` → mép dưới ở **1097** trên khung xuất
ra, đúng con số tính trước; chạy `drift_l2r` thì mép đó đi trong khoảng
**1088–1119**, vẫn nằm gọn trong dải `851–1342`.

| | trước | giờ |
|---|---|---|
| bàn dựng | `expandWebArticleSources()` + `/api/article-layout` + `sceneSourceFill()` + `artMotions()` — **bốn** khối JS viết lại luật đã có bên Python | **một** lần gọi `/api/article-timeline` |
| tự động | `automation_*` gọi rời từng bước trong `run_import_job()` | `build_article_timeline(..., log_to=job)` |
| Telegram | **838 dòng** tự ráp pipeline qua endpoint rời (bản thứ ba) | **225 dòng**: một lần gọi `/api/automation/import-url` |
| bước 5 trên bàn dựng | **không chạy** — để ô đỏ | **chạy** như chế độ tự động |

Cảnh được lấp ở bước 5 mang `visual_quality: "NEEDS_REVIEW"` + `filled: true`
— **AGENTS.md §8** cấm để một asset không đủ bằng chứng đi qua như direct
match, nên lấp thì lấp nhưng phải để lại dấu.

Cùng một bài đi hai đường trước đây ra hai timeline khác nhau, và không có gì
tự báo — chỉ lộ ra ở bản render. `ArticleTimelineRouteTest` giữ đúng điều đó:
route của bàn dựng phải trả về **y hệt** kết quả gọi thẳng bằng Python.

**Bốn chỗ phải để ý:**

- **`/api/article-layout` vẫn còn và vẫn KHÔNG ra mạng.** Nó là bước 3 đơn lẻ,
  vẫn là đường mà các chỗ khác gọi tới (Telegram bổ sung source, ghép lại sau
  khi thêm ảnh tay). Chỉ `/api/article-timeline` mới chạy cả chuỗi.
- **Thẻ chữ phải đặt TRƯỚC khi gọi.** `autoTextFromMarks()` vẫn nằm ở client và
  vẫn chạy trước: mép bắt đầu của thẻ chữ là một mốc cắt được ưu tiên, server
  cần chúng để chia cảnh.
- **Không gọi `artMotions()` sau đó nữa.** Server đã đặt chuyển động ở bước 6;
  gọi lại là ghi đè đúng phần vừa đặt.
- **`filled` đếm SAU khi lấp, không phải số ô đỏ trước đó.** Pool của
  `automation_fill_scenes()` không có video, nên một project chỉ có video ngắn
  thì nó không lấp được ô nào — lấy số ô đỏ làm số "đã lấp" là dòng log nói
  dối. `info` trả về cả `reds` (trước), `filled` (thật sự lấp) và `need` (còn
  lại), và bàn dựng hiện đủ cả ba.

### Vòng tìm source THỨ HAI — theo từng cảnh còn đỏ

Bước 4 ở trên. Nó chạy **sau** khi đã chia cảnh và biết ô nào đỏ:
`red_scene_claims()` lấy lời đọc của đúng những ô đó → `scene_sources()` đặt
hàng AI và tìm từng cảnh → ghim `_src_pin.json` → ghép lại.

Chi tiết cách lập shot-list, cổng lọc `must`/`forbid` và cơ chế ghim:
[`sources-editing.md`](sources-editing.md), mục "Thiếu source thì tìm theo TỪNG
CẢNH".

**Hai chỗ phải để ý:**

- **`scene_claims` và `scenes` phải khớp chỉ số.** Chúng sinh ra trong cùng một
  vòng lặp của `article_scene_layout()`, nhưng `red_scene_claims()` vẫn kiểm
  lại độ dài: hai bên lệch nhau thì thứ im lặng nhất có thể xảy ra là **ghim
  ảnh vào sai cảnh**.
- **Vòng này chỉ chạy khi CÒN ô đỏ.** Nó tốn một lượt AI và một vòng ra mạng
  cho mỗi cảnh; bài đủ ảnh thì không được đụng tới.

---

## Telegram — chỉ có Hermes, và chỉ một nhiệm vụ

*(chốt 2026-09-03)*

**Trong repo không còn một file Telegram nào.** Bot/worker riêng
(`telegram_bot.py`, `telegram_worker.py`, plist LaunchAgent và ba file test của
chúng) đã bị xoá; Hermes telebot là đường duy nhất, và nó sống **ngoài** repo
(`~/.hermes`), gọi vào qua đúng một cầu nối:

```bash
bin/make-tiktok-api build-url "<URL báo / Facebook / TikTok / YouTube>"
bin/make-tiktok-api job <id>          # đợi tới status=done, đọc khoá `video`
```

Hermes được làm đúng ba việc, không hơn: **nhận link → gọi pipeline tự động →
gửi video về Telegram**. Nó không có pipeline riêng, không tự ghép timeline,
không tự tìm source. Luật đầy đủ ở `AGENTS.md` mục 1 và 2.0.

### Vì sao bỏ hẳn bot riêng

| | bot riêng (đã xoá) | Hermes |
|---|---|---|
| lõi điều khiển | ~40 dòng `handle()`, không AI | agent chạy provider `openai-codex` |
| nghiên cứu tin, cổng duyệt từng bài | không có | có (AGENTS.md mục 1) |
| pipeline | worker tự ráp lại bằng endpoint rời — **bản thứ ba** | gọi đúng `/api/automation/import-url` |
| trạng thái thực tế | `disabled` trong launchd từ 30/8, không chạy | đang chạy (`ai.hermes.gateway`) |

Hai bot cùng long-poll một token thì Telegram trả **409 Conflict** cho bên đến
sau — log bot cũ có đúng một lần như vậy ngày 29/8. Một bot là một luật, không
phải một tuỳ chọn.

### Server phải tự nói mình đang làm gì

Bot cũ tự thuật lại từng bước vì nó tự gọi từng endpoint. Hermes thì không —
nó chỉ thấy một job. Nên **tiến độ và tên bước phải do chính job phát ra**:
`run_import_url_job()` giữ automation lease và bơm `job["progress"]` vào đó mỗi
3 giây (xem mục "Một pipeline cho CẢ BA đường"). Đó là thứ vẽ ra hiệu ứng trên
thẻ project ngoài Home và mốc tooltip trong bàn dựng.

**Route `/api/tiktok/telegram-command` đã bỏ** cùng bot cũ — nó là nút duyệt
đăng TikTok gửi từ Telegram, mà Hermes theo luật mới không đăng bài. Cơ chế
`command_token` bên `tiktok_publisher.py` giữ nguyên, chỉ mất đường gọi từ
Telegram.

---

## Video của bài vào timeline — bốn vai trò A / B / C / D

*(thêm 2026-09-03 — `files/automation/video_planner.py`, `video_blocks()` +
`video_facts()` trong `webui.py`)*

Bài báo có video thì video được tải về, nằm trong kho Source, và **không bao
giờ lên hình**. Khảo sát tìm ra **12 chỗ** loại video; ba chỗ quyết định:

| chỗ | điều kiện |
|---|---|
| `article_scene_layout` | `m["dur"] >= c["dur"] - 0.05` — cảnh cắt theo câu lời đọc dài 3,4–6,5s, GIF-mp4 2-3s **không bao giờ** vừa |
| `automation_fill_scenes` | **mọi** file `VID_EXT` bị trừ khỏi pool lấp ô đỏ |
| `layout_media` + `probe_duration` | vân tay so **frame đầu** video với ảnh (poster bài báo thường trùng), và mọi lỗi ffprobe biến `dur` thành `0` — cả hai đều loại **im lặng** |

Gốc rễ: đường cũ **chọn video cho một ô đã chốt độ dài**, mà độ dài ô do lời
đọc quyết định. Bước 7 lật ngược: **phân tích video trước, gán vai trò, rồi
timeline nhường chỗ.**

### Bốn vai trò

| | là gì | ở đâu | tiếng |
|---|---|---|---|
| **A** | cảnh gây sốc, giữ chân người xem | **trước** lời đọc | **thật** — voice đợi hết A mới đọc |
| **B** | tư liệu minh hoạ, bám sát điều lời đọc đang kể | **trong** lúc đọc | **tắt hẳn** (−60 dB) |
| **C** | tư liệu cần **cả xem lẫn nghe** (lời khai, phỏng vấn) | **sau** khi đọc xong | **thật** |
| **D** | ảnh | phần còn lại | — |

Mỗi cảnh mang khoá `role`, nên cả clip đọc được thành **một công thức**, và
`build_article_timeline()` in nó ra log:

```
cong thuc: A D D B B D D C
```

### Ai quyết định vai trò

**Bộ hiểu nội dung nói trước.** `media_segment_cache()` mô tả từng đoạn video
bằng vision (ghi `_media/<sha>.json`); `video_planner.analyze_roles()` đưa mô
tả đó + tiêu đề + lời đọc cho AI và nhận về vai trò kèm đoạn nên lấy. Đường tự
động giờ bật `want["smart_match"] = True` để cache này thật sự được dựng — nếu
không thì không gì nói được một clip **đang cho thấy cái gì**.

**Suy đoán kỹ thuật là đường lui**, khi không có AI hoặc AI lỗi:

- **A** ← mật độ cắt cảnh cao nhất (`action()`) — đoạn bị cắt dày là đoạn động.
  Nói thẳng: đây **không** đo được "sốc", chỉ đo được "động".
- **C** ← clip **có tiếng nói** (`VU.has_speech`, ffmpeg cục bộ) — thứ cần nghe
  thì phải được nghe, mà trong lúc voice đọc thì không thể.
- **B** ← còn lại, đặt vào **dãy cảnh mà lời đọc đang nói đúng thứ nó cho
  thấy** (`claim_hits()` cộng điểm theo **từng cảnh**, không gộp tập hợp —
  gộp thì hai chỗ bằng điểm nhau và chỗ đặt rơi về dãy đầu tiên vừa).

### Video nào bị bỏ thẳng

*(chốt sau lần chạy thật đầu tiên, 2026-09-03)*

- **Ngắn hơn `VIDEO_MIN_USE` = 5s** → bỏ. Đo trên bài thật: kenh14 đính hai
  clip **2,6 giây** — đó là ảnh động, không phải tư liệu quay. Nhét vào được
  một cái chớp rồi trả lại ảnh tĩnh, xấu hơn là không có.
- **File GIF** (kể cả đã chuyển mp4: `0831-1-1.gif.mp4`) → bỏ, bất kể dài bao
  nhiêu. Nhận bằng `.gif` trong tên.

Video **dài hơn 5s nhưng vẫn ngắn hơn một cảnh** thì không bỏ: `split_one()`
cắt cảnh đó làm hai — phần đầu là video, phần dư vẫn là tấm ảnh cũ chạy tiếp,
với điều kiện phần dư ≥ `SPLIT_MIN_REST` (2,4s). Cái giá phải trả và đã được
chấp nhận: mốc cắt mới **không phải mốc câu**, tức phá nguyên tắc "một cảnh =
một ý trọn vẹn" của `voice_scene_cuts()`. Khi cắt, `scene_claims` được **nhân
đôi tại điểm cắt** — hai nửa thuộc cùng một câu lời đọc — nếu không thì mọi
chỉ số sau điểm cắt lệch một và ảnh bị ghim vào sai cảnh.

### Bốn chỗ phải để ý

- **Bước 7 chạy CUỐI CÙNG.** A/C là cảnh thêm vào hai đầu, B **thay tại chỗ**
  1-1 — không cái nào làm lệch chỉ số cảnh, nên `scene_claims`,
  `red_scene_claims()` và `automation_scene_fill()` không phải sửa một dòng.
  Chẻ cảnh giữa chừng thì hậu quả im lặng nhất là ghim ảnh vào sai cảnh.
- **Voice phải lùi lại `at = voice_at`.** Bỏ qua nó là voice đè lên hook —
  đúng lỗi đường video đối thủ đã mắc và đã sửa cùng ngày.
- **`"bo"` không được đọc thành `"B"`.** `"bo".upper()[:1] == "B"`: một clip
  quảng cáo bị AI loại từng được đặt vào giữa bài làm tư liệu. Vai trò so
  **nguyên chữ**, không cắt ký tự đầu.
- **`HOOK_MIN` 3s / `TAIL_MIN` 4s.** Còn ít hơn thế thì thôi: một hook 2 giây
  là một cái chớp mà vẫn ăn mất 2 giây đầu của người xem.

### Bất biến

`in + dur ≤ độ dài file` cho **mọi** cảnh video — vượt là engine `-stream_loop`
và video nhảy về đầu giữa chừng (`seek_in()`). Một helper kiểm điều này chạy
trong **mọi** bài kiểm của `test_video_planner.py` và `VideoStepTest`.

Video bị loại **luôn kèm lý do** trong `stat["video_skipped"]` và trong log —
"video không vào timeline" phải là một dòng log, không phải một bí ẩn.
