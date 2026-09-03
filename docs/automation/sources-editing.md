# Automation — tìm source, gợi ý biên tập, nhạc nền

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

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
`[VOICE_CONTENT]`, sinh giọng bằng `files/engine/vieneu_tts.py` gọi trực tiếp, rồi gọi
`build_hints(folder)`. Đừng thử trên folder thật của người dùng — Submit ghi
vào `_plan.json` của họ.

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

---

## Thiếu source thì tìm theo TỪNG CẢNH, không theo số lượng

*(thêm 2026-09-03 — `files/automation/scene_sourcer.py` + `scene_sources()`
trong `webui.py`; chạy ở bước 4 của `build_article_timeline()`, dùng chung cho
cả chế độ tự động lẫn nút Lấy bài — xem [`pipeline.md`](pipeline.md))*

Vòng tìm source cũ (`expandWebArticleSources()` ở web, `automation_expand_sources()`
ở bridge) chạy theo **số lượng**: cắt lời đọc thành từng câu, lấy 14 chữ đầu
mỗi câu làm truy vấn, và **dừng khi đủ `target` tấm cho cả bài**. Ba chỗ hỏng
do chính cách đó:

| chỗ hỏng | vì sao |
|---|---|
| truy vấn không có danh từ hình ảnh | "Theo ghi nhận của phóng viên, đến chiều nay lực lượng…" là một câu văn, không phải một cảnh quay |
| đủ số lượng nhưng vẫn còn ô đỏ | vòng lặp không biết **cảnh nào** đang thiếu, chỉ biết tổng số ảnh |
| ảnh tải cho cảnh 7 rơi vào cảnh 3 | `scene_claim` chỉ được ghi làm chú thích, rồi bộ ghép khớp lại bằng từ trùng — mà ảnh báo gần như luôn không có `alt` |

Giờ có **vòng thứ hai**, chạy **sau** khi đã chia cảnh và biết ô nào đỏ:

```
article-layout  →  ô đỏ  →  shot-list (AI)  →  tìm từng cảnh  →  ghim  →  layout lại
```

### Shot-list: một câu lời đọc → một cảnh quay

`SS.plan_shots()` gọi **một lần** cho cả danh sách cảnh đỏ, qua đúng provider
đã cấu hình cho nút AI viết lại (`_rewrite_call` → Hermes/OpenAI hoặc Gemini).
Mỗi cảnh trả về:

| khoá | là gì |
|---|---|
| `subject` | chủ thể phải thấy trong khung |
| `query` / `query_en` | câu tìm ảnh, tối đa 12 từ, chỉ danh từ **nhìn thấy được** |
| `must` | 1–3 từ bắt buộc có trong tiêu đề ảnh |
| `forbid` | từ mà thấy là chắc chắn sai chủ đề |

**Ba điều bắt buộc đúng ở đây:**

1. **Không có AI thì vẫn phải chạy.** `fallback_shot()` rút từ khoá xác định
   từ chính câu lời đọc: tên riêng trước, rồi số, rồi từ nội dung — **giữ thứ
   tự trong câu** ("container lao xuống vực" là một cụm; đảo thứ tự là mất
   nghĩa). Nhờ vậy test chạy offline và máy chưa cấu hình AI không tệ hơn cũ.

2. **AI trả rác không được chặn pipeline.** `parse_shots()` bóc JSON ra khỏi
   ```json…```, cảnh nào model bỏ sót thì lấy fallback, câu trả lời không parse
   được thì **toàn bộ** rơi về fallback. Không có đường nào ném lỗi ra ngoài.

3. **Hermes phải được nói rõ là cần JSON.** `_hermes_call()` vốn chốt prompt
   bằng *"Chỉ trả về văn bản lời đọc cuối cùng"* — để nguyên dòng đó thì model
   trả văn xuôi và có AI cũng như không. Đó là lý do có `HERMES_WANT`.

### `must` / `forbid` là cổng lọc CỘNG THÊM

`auto_sources(..., shot=…)` chạy `SS.accept()` trên `title + page` của mỗi kết
quả, **sau** `_rel` chứ không thay nó — độ chính xác cũ không bị nới lỏng.
`must` đòi ít nhất `min(2, len(must))` từ (tiêu đề ảnh báo rất ngắn, đòi đủ cả
ba là loại sạch kết quả); `forbid` dính một từ là loại. `FORBID_ALWAYS` (hoạt
hình, clipart, vector, logo, meme…) luôn được cộng vào.

Đây là chỗ thay cho `media_topic_ok()` — hàm đó là một cái vá cứng đúng cho
`"asean cup"` và không mở rộng được sang bài khác.

### Ghim: `_src_pin.json`

Tìm được ảnh cho một cảnh thì ghi ghim `{name, at, claim}`. `article_scene_layout()`
đọc ghim **trước** khi chấm điểm: cảnh bắt đầu ở giây `at` (sai số `PIN_SNAP` =
0,6s) lấy thẳng tấm đã ghim.

- **Ghim theo GIÂY, không theo chỉ số cảnh.** Chỉ số đổi mỗi lần cắt lại
  timeline, còn mốc thời gian thì bám theo chính lời đọc.
- **Ghim chỉ ăn khi tấm đó chưa dùng lần nào** (`use == 0`) — ghim không bao
  giờ được trở thành đường làm lặp ảnh.
- **`exact_need=True`.** Mỗi cảnh gọi `auto_sources()` một lần và chỉ được lấy
  **một** tấm; để nguyên công thức cũ thì cảnh đầu tiên tiêu hết hạn ngạch của
  cả bài.

### Không tìm được thì vẫn là ô đỏ

Đúng luật 4 của `CLAUDE.md`. `scene_sources()` trả `missed`, log rõ từng cảnh
hỏng và câu tìm đã dùng — không nhét bừa một tấm "gần đúng".
