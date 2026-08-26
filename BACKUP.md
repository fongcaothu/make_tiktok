# Chuyển máy — copy gì, bỏ gì, cài lại gì

Đo ngày **2026-08-26** trên máy hiện tại.

Cả project nặng **3.5G**, nhưng chỉ **1.2G** là thứ không dựng lại được. 2.3G còn
lại là `node_modules` và venv Python — cài lại bằng một dòng lệnh.

**Ba thứ dễ mất nhất, đọc trước khi làm gì khác:**

1. **Repo git KHÔNG có remote.** Không có GitHub, không `clone` lại được. Mất
   `.git/` là mất toàn bộ lịch sử.
2. **Khoá API và credential Cloudflare nằm NGOÀI folder project** — copy cả
   folder project vẫn không lấy được chúng. Xem Phần 3.
3. **Nhiều folder media nằm trong `.gitignore`** (`Nhacnen/`, `Kho Meme Hài
   Hước/`, `meme sound/`, các `*.mp3` ở gốc) — git không giữ chúng, phải copy tay.

Tài liệu này giả định máy mới **giữ nguyên username `mac`** và đặt project đúng
chỗ `~/Desktop/automakevideo`. Nếu đổi, xem Phần 7.

---

## Phần 1 — Copy gì trong `~/Desktop/automakevideo` (1.2G)

| copy | cỡ | vì sao |
|---|---|---|
| `.git/` | 5.1M | **không có remote** — mất là mất sạch lịch sử |
| `files/` | 2.3M | toàn bộ engine + web UI + runner TTS |
| `templates/` | 3.4M | bộ nhận diện `khongsocho` và `dieucay` (font, ảnh nền, `spec.json`) |
| `google-source-ext/` | 20K | extension Cốc Cốc cho nút **Google** |
| `.claude/` `.agents/` | 60K | skill `tiktok-news-video` + `settings.local.json` |
| `CLAUDE.md` `AGENTS.md` `.gitignore` `BACKUP.md` | 480K | tài liệu |
| `remotion-v2/` **trừ** `node_modules/` | ~600K | `src/` `scripts/` `examples/` `package.json` `package-lock.json` `tsconfig.json` `remotion.config.ts` |
| `.vieneu-v3-turbo/huggingface/` | **312M** | model TTS + tokenizer — xem ghi chú dưới |
| `Nhacnen/` | 89M | kho nhạc nền (19 bài), **gitignore** |
| `Kho Meme Hài Hước/` | 778M | 186 clip, **gitignore** |
| `meme sound/` | 23M | 45 file, **gitignore** |
| `outtro-/` | 304K | **gitignore** |
| `*.mp3` ở gốc | 1.4M | giọng tham chiếu: `ngan.mp3`, `giong_nam_tintuc.mp3`, `nu_thanh_thot.mp3`, `giongnuthanhtho.mp3`, `nuthanhthot.mp3` — **gitignore** |
| `.env.telegram` | 215B | **token bot Telegram** — gitignore, mất là phải xin lại BotFather |

Bảy mục cuối đều nằm trong `.gitignore`, nên **copy `.git/` không cứu được
chúng**. Đây là chỗ dễ quên nhất.

### Vì sao copy model 312M mà không copy venv 1.1G

Hai thứ nghe giống nhau — "cài lại được, nhưng tải lâu" — nhưng khác nhau ở chỗ
**có gì dựng lại chính xác được không**:

- **venv** có `uv.lock` khoá đúng từng phiên bản gói, `uv sync` dựng lại y hệt.
  Chưa kể venv dùng **symlink tuyệt đối** trỏ vào
  `.vieneu-v3-turbo/python/cpython-3.12-…`, copy sang máy khác đường dẫn là gãy.
- **model** thì `tts_vieneu()` chạy với `HF_HUB_OFFLINE=1` — thiếu model là chết
  ngay chứ **không tự tải về**. Muốn tải phải bỏ cờ đó ra chạy một lần. Copy
  312M gọn hơn nhiều.

---

## Phần 2 — Bỏ qua, cài lại sau (2.3G)

| bỏ | cỡ | dựng lại bằng |
|---|---|---|
| `remotion-v2/node_modules/` | 1.0G | `cd remotion-v2 && npm install` |
| `.vieneu-v3-turbo/src/.venv/` | 1.1G | `uv sync` (xem Phần 5 bước 4) |
| `.vieneu-v3-turbo/python/` | 72M | `uv` tự tải CPython 3.12 |
| `.vieneu-v3-turbo/src/` (phần còn lại) | ~5M | `git clone https://github.com/pnnbao97/VieNeu-TTS.git` |
| `.vieneu-v3-turbo/output/` | 632K | file thử nghiệm |
| `automakevideo_backup_20260814-111506/` | 4.4M | bản backup tay ngày 14/8 — đã cũ hơn `.git` |
| `outputs/` `renders/` | 1.9M | video đã render |
| `files/__pycache__/`, `.DS_Store`, `.telegram-*.log/.err` | — | rác |

Cache ngoài project cũng **không cần**: `~/Library/Caches/make_tiktok/` (2.8M —
sprite xfade của thư viện Chuyển cảnh và bản dịch `cutout.swift`) tự sinh lại ở
lần chạy đầu.

---

## Phần 3 — Bốn thứ NGOÀI project, mất là hỏng

| copy | ở đâu | mất thì mất gì |
|---|---|---|
| khoá OpenAI | `~/.openai_key` (164B) | nút **AI viết lại**, phân tích video Facebook |
| credential Cloudflare | `~/.cloudflared/` — `cert.pem` + `79f90aff-833e-480f-a25e-45158bceb173.json` | tunnel `my-webui` → mất `webui.lulami.vn`, phải tạo tunnel mới và trỏ lại DNS |
| 4 LaunchAgent | `~/Library/LaunchAgents/` — `com.tiktok.webui.plist`, `com.tiktok.webui-proxy.plist`, `com.tiktok.webui-cloudflare.plist`, `com.make_tiktok.telegram.plist` | web UI, proxy xác thực, tunnel và bot Telegram không tự chạy nữa |
| cấu hình bot Telegram | `~/Library/Application Support/make_tiktok/.env.telegram` | token bot. `telegram_bot.py` và `telegram_worker.py` ở đó chỉ là **bản chép** của `files/` (trùng từng byte) nên không cần copy; `renders/` 135M ở đó cũng bỏ được |

Hai file plist của web UI cũng có bản trong repo (`files/launchagents/`), nhưng
`com.tiktok.webui.plist` và `com.make_tiktok.telegram.plist` thì **chỉ có ở
`~/Library/LaunchAgents/`** — đừng bỏ qua.

### Nên copy thêm

- **Các project video trên Desktop** (31M): `~/Desktop/dien-vien-kieu-thanh-…/`,
  `~/Desktop/dieucay-tv/`, `~/Desktop/2/`, `~/Desktop/nam_thanh_ref.wav` và hai
  mp3 giọng ở gốc Desktop. Đây là công việc thật, không phải mã nguồn.
- **Bộ nhớ Claude Code của project** (12 file):
  `~/.claude/projects/-Users-mac-Desktop-automakevideo/memory/`

### Không cần

- `~/Tiktok-news/` (2.5M) — công cụ cũ. Project đã tự chứa từ 14/8, không còn
  móc nối nào. LaunchAgent `com.tiktoknews.content-webui.plist` là của nó.
- `~/Desktop/music/` (111M) và `com.musictoolkit.server.plist` — dự án khác.

---

## Phần 4 — Lệnh copy

Cắm ổ ngoài rồi đổi `DEST` cho đúng tên ổ.

### Project

```bash
DEST="/Volumes/BACKUP/automakevideo"; mkdir -p "$DEST" && rsync -aH --info=progress2 \
  --exclude='node_modules/' \
  --exclude='.venv/' \
  --exclude='.vieneu-v3-turbo/python/' \
  --exclude='.vieneu-v3-turbo/src/' \
  --exclude='.vieneu-v3-turbo/output/' \
  --exclude='automakevideo_backup_*/' \
  --exclude='outputs/' \
  --exclude='renders/' \
  --exclude='__pycache__/' \
  --exclude='.DS_Store' \
  --exclude='.telegram-*.log' \
  --exclude='.telegram-*.err' \
  ~/Desktop/automakevideo/ "$DEST/"
```

Thêm `-n` vào để chạy thử trước — con số cuối phải quanh **1.2G**, không phải 3.5G.

### Ngoài project

```bash
DEST="/Volumes/BACKUP/ngoai-project"; mkdir -p "$DEST"/{home,launchagents,appsupport,claude-memory,desktop} && cp ~/.openai_key "$DEST/home/" && cp -R ~/.cloudflared "$DEST/home/" && cp ~/Library/LaunchAgents/com.tiktok.webui.plist ~/Library/LaunchAgents/com.tiktok.webui-proxy.plist ~/Library/LaunchAgents/com.tiktok.webui-cloudflare.plist ~/Library/LaunchAgents/com.make_tiktok.telegram.plist "$DEST/launchagents/" && cp ~/Library/Application\ Support/make_tiktok/.env.telegram "$DEST/appsupport/" && cp -R ~/.claude/projects/-Users-mac-Desktop-automakevideo/memory "$DEST/claude-memory/"
```

### Project video trên Desktop

```bash
DEST="/Volumes/BACKUP/ngoai-project/desktop"; rsync -aH --info=progress2 --exclude='.DS_Store' ~/Desktop/dien-vien-kieu-thanh-bi-khoi-to-trong-duong-day ~/Desktop/dieucay-tv ~/Desktop/2 ~/Desktop/nam_thanh_ref.wav ~/Desktop/giongnuthanhtho.mp3 ~/Desktop/nuthanhthot.mp3 "$DEST/"
```

---

## Phần 5 — Dựng lại trên máy mới, theo thứ tự

### 1. Công cụ nền

```bash
xcode-select --install
```

`swiftc` đến từ Xcode Command Line Tools — thiếu nó thì nút **Tách nền** của
b-roll bị khoá.

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

```bash
brew install ffmpeg yt-dlp node@22 python@3.14 cloudflared imagemagick
```

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

`uv` phải ra `~/.local/bin/uv` — LaunchAgent của web UI khai `PATH` bắt đầu bằng
đường dẫn đó.

### 2. Đặt project đúng chỗ

Chép folder đã backup về **đúng** `~/Desktop/automakevideo`. Cả 4 plist đều
hardcode đường dẫn này.

### 3. Remotion

```bash
cd ~/Desktop/automakevideo/remotion-v2 && npm install
```

### 4. VieNeu-TTS

```bash
cd ~/Desktop/automakevideo/.vieneu-v3-turbo && git clone https://github.com/pnnbao97/VieNeu-TTS.git src
```

```bash
cd ~/Desktop/automakevideo/.vieneu-v3-turbo/src && uv sync
```

Rồi chép `huggingface/` từ bản backup vào `~/Desktop/automakevideo/.vieneu-v3-turbo/huggingface`.

Kiểm venv có Pillow chưa (đây là interpreter **duy nhất** trong máy có Pillow, cả
việc vẽ ảnh hook / thẻ chữ đều gọi sang nó):

```bash
~/Desktop/automakevideo/.vieneu-v3-turbo/src/.venv/bin/python -c "import PIL; print(PIL.__version__)"
```

### 5. LaunchAgent

Chép 4 plist về `~/Library/LaunchAgents/` rồi nạp:

```bash
for p in com.tiktok.webui com.tiktok.webui-proxy com.tiktok.webui-cloudflare com.make_tiktok.telegram; do launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/$p.plist; done
```

Nhớ: sửa code Python trong `files/` xong phải nạp lại server mới thấy đổi
(`launchctl kickstart -k gui/$(id -u)/com.tiktok.webui`). Riêng `files/static/*`
thì chỉ cần F5.

Bot Telegram cần thêm: chép `telegram_bot.py`, `telegram_worker.py` từ `files/`
và `.env.telegram` đã backup vào `~/Library/Application Support/make_tiktok/`.

### 6. Extension Cốc Cốc (tuỳ chọn)

`coccoc://extensions` → bật **Chế độ nhà phát triển** → **Tải tiện ích đã giải
nén** → chọn `~/Desktop/automakevideo/google-source-ext/`.

Chỉ cần làm nếu muốn dùng nút **Google** ở popup Tìm source. *(Đo trên máy hiện
tại: extension này **chưa từng được cài** — nên bỏ qua cũng không mất gì so với
hôm nay.)*

### 7. Kiểm

```bash
curl -s http://127.0.0.1:8799/api/init | python3 -m json.tool | head -40
```

Đọc: `tts.ready`, `tts.vieneu.ready`, `hook.ready`, `nguon.missing`, `ytdlp`,
`ai.ready`, `cutout.ready`. Cái nào `false` thì chính nó nói ra lý do.

Rồi mở `http://127.0.0.1:8799`, tạo một project thử, render một clip 5 giây.

---

## Phần 6 — Phiên bản đang chạy (2026-08-26)

Để đối chiếu khi máy mới có gì đó cư xử khác.

| | |
|---|---|
| ffmpeg / ffprobe | 8.1.2 |
| yt-dlp | 2026.08.19 |
| node / npm | v22.23.2 / 10.9.8 |
| python3 (Homebrew, chạy server) | 3.14.7 |
| python trong venv VieNeu | 3.12.13, Pillow 11.3.0 |
| uv | 0.11.29 |
| cloudflared | 2026.7.3 |
| swiftc | Apple Swift 6.4 |
| Remotion | 4.0.516 |

Model TTS trong `huggingface/hub/`: `pnnbao-ump/VieNeu-TTS-v3-Turbo` và
`OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX`.

---

## Phần 7 — Nếu đổi username hoặc đường dẫn

Sáu chỗ hardcode `/Users/mac/Desktop/automakevideo`, phải sửa tay:

| chỗ | sửa gì |
|---|---|
| `~/Library/LaunchAgents/com.tiktok.webui.plist` | `ProgramArguments`, `WorkingDirectory`, `PATH`, `HOME`, `StandardOutPath` |
| `…com.tiktok.webui-proxy.plist` | `ProgramArguments`, `WorkingDirectory`, log |
| `…com.tiktok.webui-cloudflare.plist` | `HOME`, log |
| `…com.make_tiktok.telegram.plist` | `ProgramArguments`, `WorkingDirectory`, `TELEGRAM_ROOT`, log |
| `.vieneu-v3-turbo/src/.venv/pyvenv.cfg` | khoá `home =` |
| `.vieneu-v3-turbo/src/.venv/bin/python` | symlink tuyệt đối |

Hai chỗ cuối là lý do **đừng bao giờ copy `.venv/`** — cứ `uv sync` lại, nó tự
đặt đúng đường dẫn mới.
