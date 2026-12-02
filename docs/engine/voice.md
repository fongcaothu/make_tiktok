# Engine — giọng đọc VieNeu v3 Turbo và tiếng

## Tiếng

- TTS: VieNeu v3 Turbo, chạy trên máy, không mạng — engine **duy nhất**.
- Nhạc nền: file có sẵn hoặc tách MP3 từ link (xem
  [`../automation/sources-editing.md`](../automation/sources-editing.md)).
- Chuẩn hoá `-16 LUFS`, nhạc ducking khi có giọng; volume riêng giọng/nhạc.
- Trộn tiếng ra WAV trước rồi mới ghép hình (luật 1 của `CLAUDE.md`).
- Tên file xuất trùng thì thêm mốc giờ, không ghi đè.

## VieNeu

| | |
|---|---|
| chạy | ONNX int8 trên CPU |
| giọng | khai trong `voices_v3_turbo.json` |
| cài | `.vieneu-v3-turbo/` trong dự án |

Server (3.14, stdlib) **không** import VieNeu — gọi `files/engine/vieneu_tts.py`
bằng venv riêng qua `subprocess`. Venv đó cũng là chỗ lấy Pillow
(`PILLOW_PY`, `find_pillow_python()`).

```bash
.vieneu-v3-turbo/src/.venv/bin/python files/engine/vieneu_tts.py \
  --text "<nội dung>" --voice "<tên giọng>" --output <tmp>/vieneu_raw.wav
```

`tts_vieneu()` tự đặt `HF_HOME=.vieneu-v3-turbo/huggingface`,
`HF_HUB_OFFLINE=1` (thiếu thì mất mạng là treo), `XDG_CACHE_HOME=.vieneu-v3-turbo/cache`.
`speed` không truyền cho model — `polish_wav()` lo bằng `atempo`.

### Hậu kỳ riêng từng giọng — `VOICE_AF`

Bảng ở `files/web/voice_tone.py`, **dùng chung với repo `~/Desktop/Video Audio`**
(nó nạp theo đường dẫn `VIENEU_ROOT.parent/files/web/voice_tone.py`). Đổi tên
file / đổi `tone()` thì bên đó rơi về bản dự phòng — `tests/test_voice_tone.py`
bên đó bắt lệch. Mỗi giọng là `(pitch, eq)` tách rời.

`polish_wav()` là bước hậu kỳ **duy nhất**, một lượt ffmpeg: filter của giọng
rồi `atempo`.

| giọng | chuỗi |
|---|---|
| `Ngạn` | `BRIGHT_AF`: `highshelf=f=3500:g=3.5` · `aexciter=amount=1.1:drive=5:freq=7500` · `deesser=i=0.35` |
| `Giọng nữ thánh thót`, `Vivibe` | `HIGH_CLEAR_AF`: `asetrate=48000*1.04,aresample=48000,atempo=1/1.04` · `highpass=f=90` · `equalizer=f=250:g=-2` · `equalizer=f=3200:g=3.5` · `highshelf=f=6500:g=4` · `deesser=i=0.4` |

- Không áp `BRIGHT_AF` chung — giọng nữ bị gắt dải xì.
- `asetrate` dời formant: quá `×1.04` là giọng trẻ con. Muốn cao hơn cần công
  cụ giữ formant (`rubberband` / `praat-parselmouth`, chưa cài — ffmpeg ở
  `~/.local` không có `rubberband`). `asetrate` giả định VieNeu trả 48 kHz.
- `files/tests/test_voice_af.py` giữ bảng.
- **So phổ giữa hai lần sinh là vô nghĩa** (VieNeu lấy mẫu `top_k`). Đo filter
  thì so `vieneu_raw.wav` với `voice.wav` của **cùng một lần sinh**.
- So tên giọng qua `unicodedata.normalize("NFC", …)`.

### Giọng

`vieneu_profiles()` đọc `.vieneu-v3-turbo/src/src/vieneu/assets/voices_v3_turbo.json`,
gắn `engine`, `region`, `custom`; ô Giọng mẫu xếp bốn nhóm: clone · Bắc · Trung
· Nam.

- **Giọng chính: `vieneu:Giọng nữ thánh thót`.** Một hằng số quyết định:
  `LINK_TTS_PROFILE` (`webui.py`) = `MAIN_VOICE` (`app.js`).
- `Vivibe` là giọng clone (mẫu ở `.vieneu-v3-turbo/vivibe_ref.wav`), thêm bằng
  `Vieneu.add_voice()` rồi **gộp tay** vào JSON. Đừng gọi `save_voices()` (mất
  trường `custom`, `region`, `source`).
- Id luôn có tiền tố `vieneu:`; `resolve_profile()` gặp id lạ (bài cũ ghi
  `default`, `vbee:…`) thì rơi về giọng chính kèm log.
- `VOICE_CHARS_PER_SEC = 19.5` đo trên giọng cũ, chưa đo lại.

### `bin/vieneu-say` — dùng từ repo khác

Gọi thẳng `tts_vieneu()` (đúng giọng + `VOICE_AF`), không cần server, chạy được
bằng `/usr/bin/python3`.

```bash
bin/vieneu-say --text "..." --speed 1.2 --out voice.wav
bin/vieneu-say --list
```

Log ra stderr, dòng cuối stdout là đường dẫn. `VIENEU_CPU` chỉ khoá trong một
tiến trình — chạy lúc server đang đọc thì tranh CPU.

### Một bản đọc một lúc — `VIENEU_CPU`

| lớp | việc |
|---|---|
| khoá `VIENEU_CPU` | bản thứ hai xếp hàng |
| `/api/tts` | folder đã có job tts `queued`/`running` thì trả lại id đó (`joined: true`) |

Chờ khoá bằng `acquire(timeout=0.5)` trong vòng lặp, hỏi `job["cancel"]` mỗi
vòng.

### Tiến độ

Chỉ hai mốc: `Loading VieNeu` → 12%, `Saved to` → 90%. Popup Giọng chỉ hiện số
ký tự, không ước lượng thời gian.

Hướng làm tiếp: mở vòng lặp chunk của `Vieneu.infer()` trong `vieneu_tts.py`
(`normalize_to_chunks_v3_with_gaps(text, max_chars=256)` → `_infer_chunks` →
`join_audio_chunks`) để có mốc thật và mốc từng đoạn (`len(wav)/48000` +
`V3_GAP_SILENCE`: para 0,35 · sentence 0,18 · minor 0,04). Lưu ý: chunk là chữ
dạng **nói**; mốc phải chia cho `speed`; đừng hạ `max_chars`; không có mốc từng
chữ.

### File trong folder

```
voice.wav                     bản đang dùng
_voice_backup/_source.wav     bản gốc tốc độ 1.0
_voice_backup/_speed.json     {"speed": 1.2}
_voice_backup/voice_<mốc>.wav bản cũ
```

- Đổi tốc độ luôn dẫn xuất từ `_source.wav` (`set_voice_speed()`, `atempo`
  0,5–2,0).
- `install_voice()` là chỗ **duy nhất** ghi ba file trên.
- `to_wav()` vẫn dùng cho file tiếng người dùng tải lên.

### Không chạy được

`vieneu_status()` trả lý do lên UI: thiếu venv, thiếu `vieneu_tts.py`, thiếu
`voices_v3_turbo.json`, chưa có model trong `.vieneu-v3-turbo/huggingface`.

Vbee và OmniVoice đã gỡ hẳn — đừng dựng lại. Khoá `engine` trong profile vẫn để
cho JS.
