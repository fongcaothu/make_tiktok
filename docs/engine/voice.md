# Engine — giọng đọc (VieNeu v3 Turbo) và tiếng

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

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
`files/engine/vieneu_tts.py` bằng interpreter của venv riêng qua `subprocess`, đúng
nếp cũ với OmniVoice.

Venv đó cũng là chỗ lấy **Pillow** (xem mục "Cần gì để chạy"), nên nó là móc
nối duy nhất còn lại giữa server và thế giới bên ngoài stdlib.

### Lệnh thật được chạy

```bash
.vieneu-v3-turbo/src/.venv/bin/python  files/engine/vieneu_tts.py \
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

Mở vòng lặp đó ra trong `files/engine/vieneu_tts.py` thì được **mốc thật**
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
| không thấy `files/engine/vieneu_tts.py` | file runner bị xoá |
| không thấy `voices_v3_turbo.json` | bộ giọng thiếu |
| chưa có model trong `.vieneu-v3-turbo/huggingface` | tải model về (một lần, cần mạng) |

### Đã gỡ Vbee và OmniVoice — 2026-08-14

Xoá hẳn khỏi `files/web/webui.py`, không phải ẩn đi:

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
